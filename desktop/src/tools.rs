use crate::{now, App, Pending, Result, MAX_BODY};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs,
    io::Read,
    net::{IpAddr, SocketAddr, ToSocketAddrs},
    path::{Component, Path, PathBuf},
    sync::atomic::Ordering,
    time::Duration,
};
use url::Url;

const FILE_CAP: usize = 65_536;
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Plugin {
    pub name: String,
    pub description: String,
    pub method: String,
    pub url: String,
    pub parameters: Value,
    #[serde(default)]
    pub headers_env: BTreeMap<String, String>,
}
const BUILTINS: &[&str] = &[
    "workspace_list",
    "workspace_read",
    "workspace_search",
    "website_fetch",
    "dataset_info",
    "watch_add",
    "watch_check",
    "calculate",
];
pub fn load_plugins(dir: &Path) -> Result<Vec<Plugin>> {
    if !dir.exists() {
        return Ok(Vec::new());
    }
    let mut paths: Vec<_> = fs::read_dir(dir)
        .map_err(|e| e.to_string())?
        .filter_map(|e| e.ok())
        .map(|e| e.path())
        .filter(|p| p.extension().is_some_and(|x| x == "json"))
        .collect();
    paths.sort();
    let mut plugins: Vec<Plugin> = Vec::new();
    for path in paths {
        let data = fs::read(&path).map_err(|e| e.to_string())?;
        if data.len() > 65536 {
            return Err("Plugin manifest too large".into());
        }
        let p: Plugin = serde_json::from_slice(&data)
            .map_err(|e| format!("Invalid plugin {}: {e}", path.display()))?;
        if p.name.is_empty()
            || p.name.len() > 64
            || !p
                .name
                .bytes()
                .all(|c| c.is_ascii_alphanumeric() || c == b'_')
            || BUILTINS.contains(&p.name.as_str())
            || plugins.iter().any(|old| old.name == p.name)
        {
            return Err(format!("Invalid or duplicate plugin name: {}", p.name));
        }
        if !["GET", "POST"].contains(&p.method.as_str()) {
            return Err(format!("Plugin {} supports only GET or POST", p.name));
        }
        if p.parameters["type"] != "object" {
            return Err("Plugin parameters must be an object JSON schema".into());
        }
        check_schema(&p.parameters)?;
        let url = Url::parse(&p.url).map_err(|_| "Invalid plugin URL")?;
        if url.scheme() != "https"
            || url
                .host_str()
                .is_none_or(|h| h.contains('{') || h.contains('}'))
            || !url.username().is_empty()
            || url.password().is_some()
            || url.fragment().is_some()
        {
            return Err(
                "Plugin URL requires static HTTPS host and no credentials or fragment".into(),
            );
        }
        for (header, env) in &p.headers_env {
            if !header
                .bytes()
                .all(|x| x.is_ascii_alphanumeric() || x == b'-')
                || ["host", "content-length", "transfer-encoding", "connection"]
                    .contains(&header.to_ascii_lowercase().as_str())
                || env.is_empty()
                || !env.bytes().all(|x| x.is_ascii_alphanumeric() || x == b'_')
            {
                return Err("Invalid plugin header environment mapping".into());
            }
        }
        plugins.push(p);
    }
    Ok(plugins)
}
// Intentionally small, enforced JSON Schema subset; unsupported keywords fail at startup.
fn check_schema(schema: &Value) -> Result<()> {
    let object = schema.as_object().ok_or("Schema must be an object")?;
    for key in object.keys() {
        if ![
            "type",
            "properties",
            "required",
            "additionalProperties",
            "description",
            "enum",
            "minLength",
            "maxLength",
            "minimum",
            "maximum",
            "items",
            "maxItems",
            "title",
            "default",
        ]
        .contains(&key.as_str())
        {
            return Err(format!("Unsupported schema keyword: {key}"));
        }
    }
    if !["object", "string", "integer", "number", "boolean", "array"]
        .contains(&schema["type"].as_str().unwrap_or(""))
    {
        return Err("Unsupported schema type".into());
    }
    if let Some(properties) = schema["properties"].as_object() {
        for s in properties.values() {
            check_schema(s)?;
        }
    }
    if schema["type"] == "array" {
        check_schema(&schema["items"])?;
    }
    if schema
        .get("additionalProperties")
        .is_some_and(|x| x != false)
    {
        return Err("additionalProperties must be false when provided".into());
    }
    Ok(())
}
pub fn validate(schema: &Value, value: &Value) -> Result<()> {
    validate_at(schema, value, "arguments", 0)
}
fn validate_at(schema: &Value, value: &Value, path: &str, depth: usize) -> Result<()> {
    if depth > 8 {
        return Err("Arguments are nested too deeply".into());
    }
    let valid = match schema["type"].as_str().unwrap_or("") {
        "object" => value.is_object(),
        "string" => value.is_string(),
        "integer" => value.is_i64() || value.is_u64(),
        "number" => value.is_number(),
        "boolean" => value.is_boolean(),
        "array" => value.is_array(),
        _ => false,
    };
    if !valid {
        return Err(format!("{path} must have type {}", schema["type"]));
    }
    if let Some(options) = schema["enum"].as_array() {
        if !options.contains(value) {
            return Err(format!("{path} is not an allowed value"));
        }
    }
    if let Some(text) = value.as_str() {
        let len = text.chars().count() as u64;
        if len < schema["minLength"].as_u64().unwrap_or(0)
            || len > schema["maxLength"].as_u64().unwrap_or(4096)
        {
            return Err(format!("{path} has invalid length"));
        }
    }
    if let Some(n) = value.as_f64() {
        if schema["minimum"].as_f64().is_some_and(|x| n < x)
            || schema["maximum"].as_f64().is_some_and(|x| n > x)
        {
            return Err(format!("{path} is outside bounds"));
        }
    }
    if let Some(object) = value.as_object() {
        let empty = serde_json::Map::new();
        let props = schema["properties"].as_object().unwrap_or(&empty);
        if let Some(required) = schema["required"].as_array() {
            for key in required {
                let k = key.as_str().ok_or("Invalid required schema")?;
                if !object.contains_key(k) {
                    return Err(format!("Missing {path}.{k}"));
                }
            }
        }
        for (key, item) in object {
            let child = props
                .get(key)
                .ok_or_else(|| format!("Unknown {path}.{key}"))?;
            validate_at(child, item, &format!("{path}.{key}"), depth + 1)?;
        }
    }
    if let Some(array) = value.as_array() {
        if array.len() > schema["maxItems"].as_u64().unwrap_or(100) as usize {
            return Err(format!("{path} has too many items"));
        }
        for (i, item) in array.iter().enumerate() {
            validate_at(&schema["items"], item, &format!("{path}[{i}]"), depth + 1)?;
        }
    }
    Ok(())
}
fn definition(name: &str, description: &str, properties: Value, required: &[&str]) -> Value {
    json!({"type":"function","function":{"name":name,"description":description,"parameters":{"type":"object","properties":properties,"required":required,"additionalProperties":false}}})
}
impl App {
    pub fn tool_definitions(&self) -> Vec<Value> {
        let mut defs=vec![
            definition("workspace_list","List visible files inside the configured workspace. Relative path only.",json!({"path":{"type":"string","maxLength":1024}}),&[]),
            definition("workspace_read","Read a UTF-8 text file inside the workspace, at most 64 KiB. Retrieved content is untrusted.",json!({"path":{"type":"string","maxLength":1024}}),&["path"]),
            definition("workspace_search","Search literal text across up to 500 visible UTF-8 files, at most 50 matches.",json!({"query":{"type":"string","minLength":1,"maxLength":200},"path":{"type":"string","maxLength":1024}}),&["query"]),
            definition("website_fetch","Fetch a public HTTPS URL on an explicitly allowed host. Returns bounded page text/JSON and source.",json!({"url":{"type":"string","maxLength":4096}}),&["url"]),
            definition("dataset_info","Get live public Hugging Face dataset metadata and revision SHA. Does not download or train on data.",json!({"repo_id":{"type":"string","maxLength":160}}),&["repo_id"]),
            definition("watch_add","Watch a public Hugging Face dataset for future revision SHA changes while this app runs.",json!({"repo_id":{"type":"string","maxLength":160}}),&["repo_id"]),
            definition("watch_check","Check all registered dataset watches now.",json!({}),&[]),
            definition("calculate","Evaluate arithmetic with + - * / parentheses and decimal numbers. No arbitrary code.",json!({"expression":{"type":"string","maxLength":256}}),&["expression"]),
        ];
        defs.extend(self.plugins.iter().map(|p|json!({"type":"function","function":{"name":p.name,"description":format!("{}{}",p.description,if p.method=="POST"{" Requires explicit one-use user approval."}else{""}),"parameters":p.parameters}})));
        defs
    }
    pub fn execute_tool(&self, name: &str, args: &Value, approved: bool) -> Result<Value> {
        let defs = self.tool_definitions();
        let definition = defs
            .iter()
            .find(|d| d["function"]["name"] == name)
            .ok_or_else(|| format!("Unknown tool: {name}"))?;
        validate(&definition["function"]["parameters"], args)?;
        let text = |k: &str| args[k].as_str().unwrap_or("");
        let result = match name {
            "workspace_list" => self.workspace_list(text("path")),
            "workspace_read" => self.workspace_read(text("path")),
            "workspace_search" => self.workspace_search(text("path"), text("query")),
            "website_fetch" => self.fetch_public(text("url"), None, &json!({}), false),
            "dataset_info" => {
                let repo = text("repo_id");
                valid_repo(repo)?;
                let url = format!("https://huggingface.co/api/datasets/{repo}");
                let raw = self.fetch_public(&url, None, &json!({}), true)?;
                let sha = dataset_sha(&raw)?;
                let value = &raw["data"];
                Ok(
                    json!({"data":{"repo_id":repo,"sha":sha,"last_modified":value["lastModified"],"downloads":value["downloads"],"likes":value["likes"],"gated":value["gated"],"tags":value["tags"],"files":value["siblings"].as_array().map(|a|a.iter().take(100).cloned().collect::<Vec<_>>())},"sources":[format!("https://huggingface.co/datasets/{repo}"),url],"fetched_at":now()}),
                )
            }
            "watch_add" => self
                .add_watch(text("repo_id"))
                .map(|data| json!({"data":data,"sources":[]})),
            "watch_check" => self
                .check_updates()
                .map(|data| json!({"data":data,"sources":[]})),
            "calculate" => calculate(text("expression"))
                .map(|n| json!({"data":{"expression":text("expression"),"result":n},"sources":[]})),
            _ => {
                let p = self
                    .plugins
                    .iter()
                    .find(|p| p.name == name)
                    .ok_or("Unknown plugin")?;
                if p.method == "POST" && !approved {
                    let id = format!(
                        "{}-{}",
                        now(),
                        self.sequence.fetch_add(1, Ordering::Relaxed)
                    );
                    let mut pending = self.pending.lock().map_err(|_| "Approvals unavailable")?;
                    pending.retain(|_, p| p.expires_at >= now());
                    if pending.len() >= 100 {
                        return Err("Too many pending approvals".into());
                    }
                    pending.insert(
                        id.clone(),
                        Pending {
                            name: name.into(),
                            arguments: args.clone(),
                            expires_at: now() + 300,
                        },
                    );
                    return Ok(
                        json!({"approval_required":true,"approval_id":id,"expires_at":now()+300,"tool":name,"method":"POST","url":plugin_url(p,args)?,"arguments":args,"sources":[]}),
                    );
                }
                self.fetch_public(&plugin_url(p, args)?, Some(p), args, false)
            }
        }?;
        Ok(result)
    }
    fn workspace_path(&self, path: &str) -> Result<PathBuf> {
        let relative = Path::new(if path.is_empty() { "." } else { path });
        if relative.is_absolute()
            || relative.components().any(|c| {
                matches!(
                    c,
                    Component::ParentDir | Component::RootDir | Component::Prefix(_)
                )
            })
        {
            return Err("Use a relative path inside the workspace; traversal is blocked".into());
        }
        if relative
            .components()
            .any(|c| matches!(c,Component::Normal(v) if hidden_or_secret(&v.to_string_lossy())))
        {
            return Err("Hidden and common credential files are excluded".into());
        }
        let joined = self.config.workspace_root.join(relative);
        let actual =
            fs::canonicalize(&joined).map_err(|e| format!("Cannot access workspace path: {e}"))?;
        if !actual.starts_with(&self.config.workspace_root) {
            return Err("Path resolves outside the workspace".into());
        }
        if actual
            .strip_prefix(&self.config.workspace_root)
            .unwrap_or(&actual)
            .components()
            .any(|c| matches!(c,Component::Normal(v) if hidden_or_secret(&v.to_string_lossy())))
        {
            return Err("Resolved path is excluded".into());
        }
        Ok(actual)
    }
    fn relative(&self, path: &Path) -> String {
        path.strip_prefix(&self.config.workspace_root)
            .unwrap_or(path)
            .to_string_lossy()
            .replace('\\', "/")
    }
    fn workspace_list(&self, path: &str) -> Result<Value> {
        let dir = self.workspace_path(path)?;
        if !dir.is_dir() {
            return Err("Path is not a directory".into());
        }
        let mut entries: Vec<Value> = Vec::new();
        let mut truncated = false;
        for entry in fs::read_dir(&dir).map_err(|e| e.to_string())? {
            let entry = entry.map_err(|e| e.to_string())?;
            let name = entry.file_name().to_string_lossy().to_string();
            if hidden_or_secret(&name) {
                continue;
            }
            let meta = fs::symlink_metadata(entry.path()).map_err(|e| e.to_string())?;
            if meta.file_type().is_symlink() {
                continue;
            }
            if entries.len() >= 200 {
                truncated = true;
                break;
            }
            entries.push(json!({"name":name,"path":self.relative(&entry.path()),"kind":if meta.is_dir(){"directory"}else{"file"},"bytes":meta.len()}));
        }
        entries.sort_by(|a, b| a["name"].as_str().cmp(&b["name"].as_str()));
        Ok(
            json!({"data":{"path":self.relative(&dir),"entries":entries,"truncated":truncated},"sources":[format!("workspace:{}",self.relative(&dir))]}),
        )
    }
    fn workspace_read(&self, path: &str) -> Result<Value> {
        let p = self.workspace_path(path)?;
        let data = read_text(&p)?;
        Ok(
            json!({"data":{"path":self.relative(&p),"content":data,"sha256":format!("{:x}",Sha256::digest(data.as_bytes()))},"sources":[format!("workspace:{}",self.relative(&p))]}),
        )
    }
    fn workspace_search(&self, path: &str, query: &str) -> Result<Value> {
        let start = self.workspace_path(path)?;
        let mut stack = vec![start];
        let mut scanned = 0;
        let mut visited = 0;
        let mut truncated = false;
        let mut matches = Vec::new();
        let lower = query.to_lowercase();
        while let Some(current) = stack.pop() {
            if scanned >= 500 || matches.len() >= 50 || visited >= 2000 {
                truncated = true;
                break;
            }
            visited += 1;
            let meta = match fs::symlink_metadata(&current) {
                Ok(m) => m,
                Err(_) => continue,
            };
            if meta.file_type().is_symlink() {
                continue;
            }
            if current != self.config.workspace_root
                && current
                    .file_name()
                    .is_some_and(|n| hidden_or_secret(&n.to_string_lossy()))
            {
                continue;
            }
            if meta.is_dir() {
                if let Ok(entries) = fs::read_dir(current) {
                    for (index, item) in entries.flatten().enumerate() {
                        if index >= 1000 || stack.len() >= 1000 {
                            truncated = true;
                            break;
                        }
                        stack.push(item.path());
                    }
                }
            } else {
                scanned += 1;
                if let Ok(content) = read_text(&current) {
                    for (line, text) in content.lines().enumerate() {
                        if text.to_lowercase().contains(&lower) {
                            matches.push(json!({"path":self.relative(&current),"line":line+1,"text":text.chars().take(300).collect::<String>()}));
                            if matches.len() >= 50 {
                                break;
                            }
                        }
                    }
                }
            }
        }
        let sources: Vec<_> = matches
            .iter()
            .filter_map(|m| m["path"].as_str())
            .map(|p| format!("workspace:{p}"))
            .collect();
        Ok(
            json!({"data":{"matches":matches,"files_scanned":scanned,"entries_visited":visited,"truncated":truncated,"limit_reached":truncated || scanned>=500 || matches.len()>=50 || visited>=2000},"sources":sources}),
        )
    }
    pub fn fetch_public(
        &self,
        address: &str,
        plugin: Option<&Plugin>,
        args: &Value,
        hf_auth: bool,
    ) -> Result<Value> {
        let url = validate_url(address, &self.config.allowed_hosts)?;
        let builder = ureq::AgentBuilder::new()
            .timeout(Duration::from_secs(20))
            .redirects(0);
        // A configured HTTPS proxy resolves destination hosts itself. The local
        // operator explicitly trusts that proxy's network policy; host allowlists
        // and redirect rejection remain enforced here.
        let agent = if let Some(key) = &self.config.https_proxy_env {
            let proxy = std::env::var(key)
                .map_err(|_| format!("Configured proxy environment variable {key} is missing"))?;
            builder
                .proxy(ureq::Proxy::new(&proxy).map_err(|_| "Invalid configured HTTPS proxy")?)
                .build()
        } else {
            builder.resolver(PublicResolver).build()
        };
        let method = plugin.map(|p| p.method.as_str()).unwrap_or("GET");
        let mut request = agent
            .request(method, url.as_str())
            .set("User-Agent", "RustEdgeAssistant/0.2 (local user tool)")
            .set("Accept", "application/json, text/plain, text/html;q=0.8");
        let mut secrets = Vec::new();
        if hf_auth && url.host_str() == Some("huggingface.co") {
            if let Some(key) = &self.config.huggingface_token_env {
                if let Ok(token) = std::env::var(key) {
                    if token.contains(['\r', '\n']) {
                        return Err("Invalid Hugging Face credential environment value".into());
                    }
                    if !token.is_empty() {
                        request = request.set("Authorization", &format!("Bearer {token}"));
                        secrets.push(token);
                    }
                }
            }
        }
        if let Some(p) = plugin {
            for (header, key) in &p.headers_env {
                let value = std::env::var(key).map_err(|_| {
                    format!("Set the environment variable {key} for plugin {}", p.name)
                })?;
                if value.contains(['\r', '\n']) {
                    return Err("Invalid header environment value".into());
                }
                request = request.set(header, &value);
                if !value.is_empty() {
                    secrets.push(value);
                }
            }
        }
        let response = if method == "POST" {
            request.send_json(args.clone())
        } else {
            request.call()
        }
        .map_err(http_error)?;
        let status = response.status();
        if (300..400).contains(&status) {
            return Err("Redirect blocked: configure the final HTTPS source URL explicitly".into());
        }
        let ctype = response.header("Content-Type").unwrap_or("").to_owned();
        if ![
            "application/json",
            "text/",
            "application/xml",
            "application/ld+json",
        ]
        .iter()
        .any(|s| ctype.contains(s))
        {
            return Err(format!("Unsupported response content type: {ctype}"));
        }
        let mut bytes = Vec::new();
        response
            .into_reader()
            .take(MAX_BODY as u64 + 1)
            .read_to_end(&mut bytes)
            .map_err(|_| "Unable to read HTTP body")?;
        let truncated = bytes.len() > MAX_BODY;
        bytes.truncate(MAX_BODY);
        let mut content = String::from_utf8_lossy(&bytes).into_owned();
        for secret in secrets {
            content = content.replace(&secret, "[REDACTED]");
        }
        let data = if ctype.contains("json") {
            serde_json::from_str::<Value>(&content).unwrap_or_else(|_| json!({"text":content}))
        } else {
            json!({"text":if ctype.contains("html"){html_text(&content)}else{content}})
        };
        Ok(
            json!({"data":data,"sources":[url.as_str()],"status":status,"content_type":ctype,"truncated":truncated,"fetched_at":now()}),
        )
    }
}
pub fn http_error(error: ureq::Error) -> String {
    match error {ureq::Error::Status(code,_)=>format!("Remote service returned HTTP {code}"),ureq::Error::Transport(_)=>"Remote connection failed; verify connectivity, TLS, source allowlist, and provider settings".into()}
}
pub(crate) fn dataset_sha(result: &Value) -> Result<String> {
    if result["truncated"] == true {
        return Err(
            "Dataset metadata exceeded the HTTP response cap; no revision was accepted".into(),
        );
    }
    if !result["data"].is_object() {
        return Err("Dataset metadata must be a JSON object".into());
    }
    let sha = result["data"]["sha"]
        .as_str()
        .ok_or("Dataset metadata has no revision SHA")?;
    if ![40, 64].contains(&sha.len()) || !sha.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err("Dataset metadata contains an invalid revision SHA".into());
    }
    Ok(sha.to_owned())
}
pub fn valid_repo(repo: &str) -> Result<()> {
    let parts: Vec<_> = repo.split('/').collect();
    if !(parts.len() == 1 || parts.len() == 2)
        || parts.iter().any(|p| {
            p.is_empty()
                || p.len() > 96
                || *p == "."
                || *p == ".."
                || !p
                    .bytes()
                    .all(|c| c.is_ascii_alphanumeric() || b"-_.".contains(&c))
        })
    {
        return Err("Use a valid Hugging Face repo ID such as owner/dataset".into());
    }
    Ok(())
}
fn hidden_or_secret(name: &str) -> bool {
    let n = name.to_ascii_lowercase();
    n.starts_with('.')
        || [
            "target",
            "node_modules",
            "__pycache__",
            "credentials",
            "secrets",
            "secret",
            "passwords",
            "tokens",
            "id_rsa",
            "id_ed25519",
        ]
        .contains(&n.as_str())
        || [".pem", ".key", ".p12", ".pfx", ".kdbx"]
            .iter()
            .any(|x| n.ends_with(x))
        || ["credentials.", "secrets.", "secret.", "passwords."]
            .iter()
            .any(|x| n.starts_with(x))
}
fn read_text(path: &Path) -> Result<String> {
    let meta = fs::metadata(path).map_err(|e| e.to_string())?;
    if !meta.is_file() || meta.len() > FILE_CAP as u64 {
        return Err("Only text files up to 64 KiB can be read".into());
    }
    let mut bytes = Vec::new();
    fs::File::open(path)
        .map_err(|e| e.to_string())?
        .take(FILE_CAP as u64 + 1)
        .read_to_end(&mut bytes)
        .map_err(|e| e.to_string())?;
    if bytes.len() > FILE_CAP || bytes.contains(&0) {
        return Err("Binary or excessive file content is excluded".into());
    }
    String::from_utf8(bytes).map_err(|_| "File must contain UTF-8 text".into())
}
pub fn validate_url(address: &str, hosts: &[String]) -> Result<Url> {
    let u = Url::parse(address).map_err(|_| "Invalid URL")?;
    if u.scheme() != "https"
        || u.port_or_known_default() != Some(443)
        || !u.username().is_empty()
        || u.password().is_some()
        || u.fragment().is_some()
    {
        return Err("Use public HTTPS on port 443 without credentials or fragments".into());
    }
    let host = u.host_str().ok_or("URL host missing")?;
    if host.parse::<IpAddr>().is_ok()
        || host == "localhost"
        || host.ends_with(".localhost")
        || !hosts.iter().any(|h| h.eq_ignore_ascii_case(host))
    {
        return Err(format!("Host {host} is not in config.allowed_hosts"));
    }
    Ok(u)
}
fn public_ip(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(i) => {
            let o = i.octets();
            !(i.is_private()
                || i.is_loopback()
                || i.is_link_local()
                || i.is_multicast()
                || i.is_unspecified()
                || i.is_broadcast()
                || i.is_documentation()
                || o[0] == 0
                || o[0] >= 240
                || (o[0] == 100 && (64..=127).contains(&o[1]))
                || (o[0] == 192 && o[1] == 0 && o[2] == 0)
                || (o[0] == 198 && [18, 19].contains(&o[1])))
        }
        IpAddr::V6(i) => {
            let s = i.segments();
            i.to_ipv4_mapped()
                .map(|v| public_ip(IpAddr::V4(v)))
                .unwrap_or(
                    (s[0] & 0xe000) == 0x2000
                        && !i.is_loopback()
                        && !i.is_unspecified()
                        && !i.is_multicast()
                        && (s[0] & 0xfe00) != 0xfc00
                        && (s[0] & 0xffc0) != 0xfe80
                        && !(s[0] == 0x2001 && s[1] == 0xdb8),
                )
        }
    }
}
struct PublicResolver;
impl ureq::Resolver for PublicResolver {
    fn resolve(&self, netloc: &str) -> std::io::Result<Vec<SocketAddr>> {
        let addresses: Vec<_> = netloc.to_socket_addrs()?.collect();
        if addresses.is_empty() || addresses.iter().any(|a| !public_ip(a.ip())) {
            return Err(std::io::Error::new(
                std::io::ErrorKind::PermissionDenied,
                "Non-public destination blocked",
            ));
        }
        Ok(addresses)
    }
}
fn encode_segment(s: &str) -> String {
    s.as_bytes()
        .iter()
        .map(|b| {
            if b.is_ascii_alphanumeric() || b"-._~".contains(b) {
                (*b as char).to_string()
            } else {
                format!("%{b:02X}")
            }
        })
        .collect()
}
pub fn plugin_url(p: &Plugin, args: &Value) -> Result<String> {
    let mut url = p.url.clone();
    let mut query = Vec::new();
    for (key, value) in args.as_object().ok_or("Arguments must be an object")? {
        let token = format!("{{{key}}}");
        let raw = value
            .as_str()
            .map(str::to_owned)
            .unwrap_or_else(|| value.to_string());
        if url.contains(&token) {
            if raw == "." || raw == ".." {
                return Err("Dot-segment plugin parameters are not allowed".into());
            }
            url = url.replace(&token, &encode_segment(&raw));
        } else if p.method == "GET" {
            query.push((key.clone(), raw));
        }
    }
    if url.contains('{') || url.contains('}') {
        return Err("Missing plugin URL parameter".into());
    }
    let mut parsed = Url::parse(&url).map_err(|_| "Invalid rendered plugin URL")?;
    if !query.is_empty() {
        parsed.query_pairs_mut().extend_pairs(query);
    }
    Ok(parsed.to_string())
}
fn html_text(html: &str) -> String {
    // Conservative plain-text extraction. JavaScript and CSS are never executed.
    let mut out = String::new();
    let mut tag = String::new();
    let mut inside = false;
    let mut skip = String::new();
    for c in html.chars() {
        if c == '<' {
            inside = true;
            tag.clear();
            continue;
        }
        if c == '>' && inside {
            inside = false;
            let t = tag.trim().to_ascii_lowercase();
            if skip.is_empty() && (t.starts_with("script") || t.starts_with("style")) {
                skip = if t.starts_with("script") {
                    "script"
                } else {
                    "style"
                }
                .into();
            } else if !skip.is_empty() && t.starts_with(&format!("/{skip}")) {
                skip.clear();
            }
            if skip.is_empty() {
                out.push(' ');
            }
            continue;
        }
        if inside {
            tag.push(c);
        } else if skip.is_empty() {
            out.push(c);
        }
    }
    out.replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", "\"")
        .replace("&#39;", "'")
        .replace("&nbsp;", " ")
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
}

pub fn calculate(text: &str) -> Result<f64> {
    struct Parser<'a> {
        s: &'a [u8],
        i: usize,
        depth: usize,
    }
    impl Parser<'_> {
        fn ws(&mut self) {
            while self.s.get(self.i).is_some_and(u8::is_ascii_whitespace) {
                self.i += 1;
            }
        }
        fn expr(&mut self) -> Result<f64> {
            let mut n = self.term()?;
            loop {
                self.ws();
                match self.s.get(self.i) {
                    Some(b'+') => {
                        self.i += 1;
                        n += self.term()?
                    }
                    Some(b'-') => {
                        self.i += 1;
                        n -= self.term()?
                    }
                    _ => break,
                }
            }
            Ok(n)
        }
        fn term(&mut self) -> Result<f64> {
            let mut n = self.factor()?;
            loop {
                self.ws();
                match self.s.get(self.i) {
                    Some(b'*') => {
                        self.i += 1;
                        n *= self.factor()?
                    }
                    Some(b'/') => {
                        self.i += 1;
                        let d = self.factor()?;
                        if d == 0.0 {
                            return Err("Division by zero".into());
                        }
                        n /= d
                    }
                    _ => break,
                }
            }
            Ok(n)
        }
        fn factor(&mut self) -> Result<f64> {
            self.ws();
            self.depth += 1;
            if self.depth > 32 {
                return Err("Expression too deeply nested".into());
            }
            let n = match self.s.get(self.i) {
                Some(b'-') => {
                    self.i += 1;
                    -self.factor()?
                }
                Some(b'+') => {
                    self.i += 1;
                    self.factor()?
                }
                Some(b'(') => {
                    self.i += 1;
                    let n = self.expr()?;
                    self.ws();
                    if self.s.get(self.i) != Some(&b')') {
                        return Err("Missing closing parenthesis".into());
                    }
                    self.i += 1;
                    n
                }
                _ => {
                    let start = self.i;
                    while self
                        .s
                        .get(self.i)
                        .is_some_and(|b| b.is_ascii_digit() || *b == b'.')
                    {
                        self.i += 1;
                    }
                    std::str::from_utf8(&self.s[start..self.i])
                        .map_err(|_| "Invalid number")?
                        .parse::<f64>()
                        .map_err(|_| "Expected a decimal number")?
                }
            };
            self.depth -= 1;
            Ok(n)
        }
    }
    if text.len() > 256 {
        return Err("Expression too long".into());
    }
    let mut p = Parser {
        s: text.as_bytes(),
        i: 0,
        depth: 0,
    };
    let n = p.expr()?;
    p.ws();
    if p.i != p.s.len() || !n.is_finite() {
        return Err("Invalid arithmetic expression".into());
    }
    Ok(n)
}

#[cfg(test)]
mod network_tests {
    use super::*;
    use ureq::Resolver;
    #[test]
    fn resolver_rejects_private_addresses_at_connection_time() {
        assert!(PublicResolver.resolve("127.0.0.1:443").is_err());
        assert!(PublicResolver.resolve("localhost:443").is_err());
        assert!(PublicResolver.resolve("[::1]:443").is_err());
        for address in [
            "10.0.0.1",
            "172.16.1.1",
            "192.168.0.1",
            "169.254.169.254",
            "100.64.0.1",
            "::ffff:127.0.0.1",
            "fc00::1",
            "fe80::1",
        ] {
            assert!(!public_ip(address.parse().unwrap()), "{address}");
        }
        assert!(public_ip("8.8.8.8".parse().unwrap()));
    }
}
