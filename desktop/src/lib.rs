use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::{
    collections::HashMap,
    fs,
    io::Read,
    net::SocketAddr,
    path::{Path, PathBuf},
    sync::{atomic::AtomicU64, Arc, Mutex},
    time::{Duration, SystemTime, UNIX_EPOCH},
};
use tiny_http::{Header, Method, Response, Server};

pub mod provider;
pub mod tools;

pub type Result<T> = std::result::Result<T, String>;
pub const MAX_BODY: usize = 262_144;
pub fn now() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs()
}

#[derive(Clone, Serialize, Deserialize, Debug)]
#[serde(default, deny_unknown_fields)]
pub struct Config {
    pub listen: String,
    pub workspace_root: PathBuf,
    pub allowed_hosts: Vec<String>,
    pub provider: Option<Provider>,
    pub plugins_dir: PathBuf,
    pub state_file: PathBuf,
    pub watch_interval_seconds: u64,
    pub router_model: PathBuf,
    pub huggingface_token_env: Option<String>,
    pub https_proxy_env: Option<String>,
}
impl Default for Config {
    fn default() -> Self {
        Self {
            listen: "127.0.0.1:8765".into(),
            workspace_root: "demo-workspace".into(),
            allowed_hosts: vec![
                "huggingface.co".into(),
                "api.github.com".into(),
                "www.rust-lang.org".into(),
            ],
            provider: None,
            plugins_dir: "plugins".into(),
            state_file: "state.json".into(),
            watch_interval_seconds: 300,
            router_model: "../models/router-int8.bin".into(),
            huggingface_token_env: Some("HF_TOKEN".into()),
            https_proxy_env: None,
        }
    }
}
#[derive(Clone, Serialize, Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Provider {
    pub kind: String,
    pub base_url: String,
    pub model: String,
    #[serde(default)]
    pub api_key_env: Option<String>,
    #[serde(default = "default_provider_timeout")]
    pub timeout_seconds: u64,
}
fn default_provider_timeout() -> u64 {
    120
}
impl Config {
    pub fn load(path: &Path) -> Result<Self> {
        let bytes =
            fs::read(path).map_err(|e| format!("Cannot read config {}: {e}", path.display()))?;
        let mut cfg: Self =
            serde_json::from_slice(&bytes).map_err(|e| format!("Invalid config: {e}"))?;
        let dir = path.parent().unwrap_or(Path::new("."));
        for p in [
            &mut cfg.workspace_root,
            &mut cfg.plugins_dir,
            &mut cfg.state_file,
            &mut cfg.router_model,
        ] {
            if p.is_relative() {
                *p = dir.join(&*p);
            }
        }
        cfg.workspace_root = fs::canonicalize(&cfg.workspace_root)
            .map_err(|e| format!("Workspace is unavailable: {e}"))?;
        if !cfg.workspace_root.is_dir() {
            return Err("workspace_root must be a directory".into());
        }
        let listen: SocketAddr = cfg
            .listen
            .parse()
            .map_err(|_| "listen must be a loopback IP:port")?;
        if !listen.ip().is_loopback() {
            return Err("This local assistant must listen on a loopback address".into());
        }
        if let Some(p) = &cfg.provider {
            if !["ollama", "openai_compatible"].contains(&p.kind.as_str()) {
                return Err("provider.kind must be ollama or openai_compatible".into());
            }
            let u = url::Url::parse(&p.base_url).map_err(|_| "Invalid provider.base_url")?;
            let local = matches!(u.host_str(), Some("localhost" | "127.0.0.1" | "[::1]"));
            if u.scheme() != "https" && !(u.scheme() == "http" && local) {
                return Err("Provider requires HTTPS, except a localhost model server".into());
            }
            if !u.username().is_empty()
                || u.password().is_some()
                || u.query().is_some()
                || u.fragment().is_some()
            {
                return Err("Provider URL cannot contain credentials, query, or fragment".into());
            }
            if p.model.trim().is_empty() {
                return Err("provider.model is required".into());
            }
            if !(1..=600).contains(&p.timeout_seconds) {
                return Err("provider.timeout_seconds must be between 1 and 600".into());
            }
        }
        Ok(cfg)
    }
}

#[derive(Clone, Serialize, Deserialize, Debug)]
pub struct Watch {
    pub repo_id: String,
    pub last_sha: Option<String>,
    pub checked_at: Option<u64>,
    pub last_error: Option<String>,
}
#[derive(Clone, Serialize, Deserialize, Debug)]
pub struct Event {
    pub repo_id: String,
    pub previous_sha: Option<String>,
    pub sha: String,
    pub changed: bool,
    pub checked_at: u64,
}
#[derive(Default, Serialize, Deserialize)]
pub struct State {
    pub watches: Vec<Watch>,
    pub events: Vec<Event>,
}
#[derive(Clone)]
pub struct Pending {
    pub name: String,
    pub arguments: Value,
    pub expires_at: u64,
}
pub struct App {
    pub config: Config,
    pub plugins: Vec<tools::Plugin>,
    pub state: Mutex<State>,
    pub pending: Mutex<HashMap<String, Pending>>,
    pub sequence: AtomicU64,
    pub http: ureq::Agent,
    pub check_lock: Mutex<()>,
    pub router_bytes: Option<Vec<u8>>,
}
impl App {
    pub fn new(config: Config) -> Result<Self> {
        let mut model_http = ureq::AgentBuilder::new()
            .timeout(Duration::from_secs(
                config
                    .provider
                    .as_ref()
                    .map(|p| p.timeout_seconds.clamp(1, 600))
                    .unwrap_or(120),
            ))
            .redirects(0);
        if config
            .provider
            .as_ref()
            .is_some_and(|p| p.base_url.starts_with("https://"))
        {
            if let Some(key) = &config.https_proxy_env {
                let proxy = std::env::var(key).map_err(|_| {
                    format!("Configured proxy environment variable {key} is missing")
                })?;
                model_http = model_http
                    .proxy(ureq::Proxy::new(&proxy).map_err(|_| "Invalid configured HTTPS proxy")?);
            }
        }
        let router_bytes = if config.router_model.exists() {
            let bytes = fs::read(&config.router_model).map_err(|_| "Cannot read router model")?;
            edge_router_core::Model::from_bytes(&bytes)
                .map_err(|e| format!("Invalid router model: {e:?}"))?;
            Some(bytes)
        } else {
            None
        };
        let plugins = tools::load_plugins(&config.plugins_dir)?;
        let state = if config.state_file.exists() {
            serde_json::from_slice(&fs::read(&config.state_file).map_err(|e| e.to_string())?)
                .map_err(|e| format!("Invalid watch state: {e}"))?
        } else {
            State::default()
        };
        Ok(Self {
            config,
            plugins,
            state: Mutex::new(state),
            pending: Mutex::new(HashMap::new()),
            sequence: AtomicU64::new(1),
            http: model_http.build(),
            check_lock: Mutex::new(()),
            router_bytes,
        })
    }
    fn save_state(&self, state: &State) -> Result<()> {
        let parent = self.config.state_file.parent().unwrap_or(Path::new("."));
        fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        let temp = self.config.state_file.with_extension("json.tmp");
        fs::write(
            &temp,
            serde_json::to_vec_pretty(state).map_err(|e| e.to_string())?,
        )
        .map_err(|e| e.to_string())?;
        fs::rename(temp, &self.config.state_file)
            .map_err(|e| format!("Cannot persist watches: {e}"))
    }
    pub fn add_watch(&self, repo: &str) -> Result<Value> {
        tools::valid_repo(repo)?;
        let mut state = self.state.lock().map_err(|_| "State unavailable")?;
        if !state.watches.iter().any(|w| w.repo_id == repo) {
            if state.watches.len() >= 50 {
                return Err("At most 50 dataset watches are supported".into());
            }
            state.watches.push(Watch {
                repo_id: repo.into(),
                last_sha: None,
                checked_at: None,
                last_error: None,
            });
            self.save_state(&state)?;
        }
        Ok(json!({"watches":state.watches, "events":state.events}))
    }
    pub fn remove_watch(&self, repo: &str) -> Result<Value> {
        let mut state = self.state.lock().map_err(|_| "State unavailable")?;
        state.watches.retain(|w| w.repo_id != repo);
        self.save_state(&state)?;
        Ok(json!({"watches":state.watches,"events":state.events}))
    }
    pub fn check_updates(&self) -> Result<Value> {
        self.check_updates_using(|repo| {
            self.execute_tool("dataset_info", &json!({"repo_id":repo}), false)
        })
    }
    fn check_updates_using(&self, mut fetch: impl FnMut(&str) -> Result<Value>) -> Result<Value> {
        let _check = self.check_lock.lock().map_err(|_| "Check unavailable")?;
        let repos: Vec<String> = self
            .state
            .lock()
            .map_err(|_| "State unavailable")?
            .watches
            .iter()
            .map(|w| w.repo_id.clone())
            .collect();
        for repo in repos {
            let fetched = fetch(&repo).and_then(|result| tools::dataset_sha(&result));
            let mut state = self.state.lock().map_err(|_| "State unavailable")?;
            if let Some(index) = state.watches.iter().position(|w| w.repo_id == repo) {
                let stamp = now();
                state.watches[index].checked_at = Some(stamp);
                match fetched {
                    Ok(sha) => {
                        let previous = state.watches[index].last_sha.clone();
                        let changed = previous.as_ref().is_some_and(|p| p != &sha);
                        if previous.is_none() || changed {
                            state.events.insert(
                                0,
                                Event {
                                    repo_id: repo.clone(),
                                    previous_sha: previous,
                                    sha: sha.clone(),
                                    changed,
                                    checked_at: stamp,
                                },
                            );
                            state.events.truncate(100);
                        }
                        state.watches[index].last_sha = Some(sha);
                        state.watches[index].last_error = None;
                    }
                    Err(error) => state.watches[index].last_error = Some(error),
                }
                self.save_state(&state)?;
            }
        }
        self.watch_state()
    }
    pub fn watch_state(&self) -> Result<Value> {
        let s = self.state.lock().map_err(|_| "State unavailable")?;
        Ok(json!({"watches":s.watches,"events":s.events}))
    }
    pub fn status(&self) -> Value {
        let provider = self.config.provider.as_ref().map(|p| json!({"kind":p.kind,"model":p.model,"base_url":p.base_url,"timeout_seconds":p.timeout_seconds,"credential_configured":p.api_key_env.as_ref().map(|k| std::env::var(k).is_ok()).unwrap_or(true)}));
        json!({"version":env!("CARGO_PKG_VERSION"),"workspace_root":self.config.workspace_root,"provider":provider,"mode":if provider.is_some(){"model_and_tools"}else{"tools_only"},"router":{"loaded":self.router_bytes.is_some(),"advisory":true,"max_input_bytes":edge_router_core::MAX_INPUT_BYTES},"allowed_hosts":self.config.allowed_hosts,"plugins":self.plugins.iter().map(|p|json!({"name":p.name,"description":p.description,"method":p.method,"requires_approval":p.method=="POST"})).collect::<Vec<_>>(),"watch_interval_seconds":self.config.watch_interval_seconds,"limits":{"model_rounds":8,"workspace_file_bytes":65536,"http_response_bytes":MAX_BODY}})
    }
    pub fn route_message(&self, text: &str) -> Value {
        let Some(bytes) = &self.router_bytes else {
            return json!({"available":false,"advisory":true,"reason":"Router model is not installed"});
        };
        let model = match edge_router_core::Model::from_bytes(bytes) {
            Ok(m) => m,
            Err(_) => {
                return json!({"available":false,"advisory":true,"reason":"Invalid router model"})
            }
        };
        match model.classify(text, &mut edge_router_core::Workspace::new()) {
            Ok(p) => {
                json!({"available":true,"advisory":true,"class_id":p.class_id,"route":edge_router_core::LABELS[p.class_id],"confidence":p.confidence,"margin":p.margin})
            }
            Err(reason) => {
                json!({"available":false,"advisory":true,"reason":format!("Router skipped: {reason:?}; desktop chat remains available")})
            }
        }
    }
    pub fn approve(&self, id: &str, approve: bool) -> Result<Value> {
        let pending = self
            .pending
            .lock()
            .map_err(|_| "Approvals unavailable")?
            .remove(id)
            .ok_or("Approval expired or already used")?;
        if !approve {
            return Ok(json!({"cancelled":true}));
        }
        if pending.expires_at < now() {
            return Err("Approval expired".into());
        }
        self.execute_tool(&pending.name, &pending.arguments, true)
    }
}

fn header(name: &str, value: &str) -> Header {
    Header::from_bytes(name, value).expect("static valid header")
}
fn respond(request: tiny_http::Request, status: u16, body: String, content_type: &str) {
    let response = Response::from_string(body).with_status_code(status)
        .with_header(header("Content-Type", content_type))
        .with_header(header("X-Content-Type-Options", "nosniff"))
        .with_header(header("Cache-Control", "no-store"))
        .with_header(header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'"));
    let _ = request.respond(response);
}
pub fn handle_request(mut request: tiny_http::Request, app: &App) {
    let path = request.url().split('?').next().unwrap_or("").to_owned();
    // The localhost service accepts only its own Host and browser Origin. No CORS credentials.
    let host = request
        .headers()
        .iter()
        .find(|h| h.field.equiv("Host"))
        .map(|h| h.value.as_str())
        .unwrap_or("");
    let port = app.config.listen.rsplit(':').next().unwrap_or("8765");
    let accepted_host = [app.config.listen.clone(), format!("localhost:{port}")];
    if !accepted_host.iter().any(|h| h == host) {
        respond(
            request,
            403,
            json!({"error":"Untrusted Host"}).to_string(),
            "application/json",
        );
        return;
    }
    let origin = request
        .headers()
        .iter()
        .find(|h| h.field.equiv("Origin"))
        .map(|h| h.value.as_str());
    if origin.is_some_and(|o| !accepted_host.iter().any(|h| format!("http://{h}") == o)) {
        respond(
            request,
            403,
            json!({"error":"Cross-origin requests are disabled"}).to_string(),
            "application/json",
        );
        return;
    }
    if request.method() == &Method::Get && path == "/" {
        respond(
            request,
            200,
            include_str!("../web/index.html").into(),
            "text/html; charset=utf-8",
        );
        return;
    }
    let method = request.method().as_str().to_owned();
    let mut body = String::new();
    if method == "POST" || method == "DELETE" {
        if !request.headers().iter().any(|h| {
            h.field.equiv("Content-Type") && h.value.as_str().starts_with("application/json")
        }) {
            respond(
                request,
                415,
                json!({"error":"Use application/json"}).to_string(),
                "application/json",
            );
            return;
        }
        if request
            .as_reader()
            .take(MAX_BODY as u64 + 1)
            .read_to_string(&mut body)
            .is_err()
            || body.len() > MAX_BODY
        {
            respond(
                request,
                413,
                json!({"error":"Invalid or excessive request body"}).to_string(),
                "application/json",
            );
            return;
        }
    }
    let input: Value = if body.is_empty() {
        json!({})
    } else {
        match serde_json::from_str(&body) {
            Ok(v) => v,
            Err(_) => {
                respond(
                    request,
                    400,
                    json!({"error":"Invalid JSON"}).to_string(),
                    "application/json",
                );
                return;
            }
        }
    };
    let result = match (method.as_str(), path.as_str()) {
        ("GET", "/api/status") => Ok(app.status()),
        ("GET", "/api/tools") => Ok(json!({"tools":app.tool_definitions()})),
        ("GET", "/api/watches") => app.watch_state(),
        ("POST", "/api/chat") => app.chat(&input),
        ("POST", "/api/route") => Ok(app.route_message(input["message"].as_str().unwrap_or(""))),
        ("POST", "/api/tools/call") => app.execute_tool(
            input["name"].as_str().unwrap_or(""),
            input.get("arguments").unwrap_or(&json!({})),
            false,
        ),
        ("POST", "/api/approvals") => app.approve(
            input["approval_id"].as_str().unwrap_or(""),
            input["approve"].as_bool().unwrap_or(false),
        ),
        ("POST", "/api/watches") => app.add_watch(input["repo_id"].as_str().unwrap_or("")),
        ("DELETE", "/api/watches") => app.remove_watch(input["repo_id"].as_str().unwrap_or("")),
        ("POST", "/api/check-updates") => app.check_updates(),
        _ => {
            respond(
                request,
                404,
                json!({"error":"Unknown endpoint"}).to_string(),
                "application/json",
            );
            return;
        }
    };
    match result {
        Ok(mut data) => {
            if path == "/api/chat" {
                data["route"] = app.route_message(input["message"].as_str().unwrap_or(""));
            }
            respond(request, 200, data.to_string(), "application/json")
        }
        Err(error) => respond(
            request,
            400,
            json!({"error":error}).to_string(),
            "application/json",
        ),
    }
}

pub fn run() -> Result<()> {
    let mut args = std::env::args().skip(1);
    let config_path = match args.next().as_deref() {
        Some("--config") => PathBuf::from(args.next().ok_or("--config requires a path")?),
        Some("--help") | Some("-h") => {
            println!("edge-assistant-desktop [--config config.json]\nOpen http://127.0.0.1:8765. Configure workspace, optional model provider, allowed hosts and plugins in JSON.");
            return Ok(());
        }
        Some(other) => return Err(format!("Unknown argument {other}")),
        None => PathBuf::from("config.json"),
    };
    let app = Arc::new(App::new(Config::load(&config_path)?)?);
    let server = Server::http(&app.config.listen)
        .map_err(|e| format!("Cannot start localhost server: {e}"))?;
    println!(
        "Edge Assistant v{} — http://{}",
        env!("CARGO_PKG_VERSION"),
        app.config.listen
    );
    println!(
        "Workspace: {} | provider: {}",
        app.config.workspace_root.display(),
        app.config
            .provider
            .as_ref()
            .map(|p| p.kind.as_str())
            .unwrap_or("disabled (direct tools available)")
    );
    if app.config.watch_interval_seconds > 0 {
        let worker = app.clone();
        std::thread::spawn(move || loop {
            std::thread::sleep(Duration::from_secs(
                worker.config.watch_interval_seconds.max(30),
            ));
            let _ = worker.check_updates();
        });
    }
    for request in server.incoming_requests() {
        let worker = app.clone();
        std::thread::spawn(move || handle_request(request, &worker));
    }
    Ok(())
}

#[cfg(test)]
mod watch_tests {
    use super::*;
    #[test]
    fn invalid_dataset_metadata_is_recorded_and_other_watches_continue() {
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("target/watch-regression");
        fs::create_dir_all(&root).unwrap();
        let config = Config {
            workspace_root: fs::canonicalize(&root).unwrap(),
            state_file: root.join("state.json"),
            plugins_dir: root.join("no-plugins"),
            router_model: root.join("absent.bin"),
            ..Config::default()
        };
        let _ = fs::remove_file(&config.state_file);
        let app = App::new(config).unwrap();
        app.add_watch("test/invalid").unwrap();
        app.add_watch("test/valid").unwrap();
        for invalid in [
            json!({"data":{"text":"{truncated"},"truncated":true}),
            json!({"data":{"text":"not JSON"}}),
            json!({"data":{"sha":""}}),
        ] {
            let result = app
                .check_updates_using(|repo| {
                    Ok(if repo == "test/invalid" {
                        invalid.clone()
                    } else {
                        json!({"data":{"sha":"a".repeat(40)}})
                    })
                })
                .unwrap();
            assert!(result["watches"][0]["last_error"].as_str().is_some());
            assert!(result["watches"][0]["checked_at"].as_u64().is_some());
            assert_eq!(result["watches"][1]["last_sha"], "a".repeat(40));
            assert!(result["watches"][1]["last_error"].is_null());
            assert_eq!(result["events"].as_array().unwrap().len(), 1);
        }
        let _ = fs::remove_dir_all(root);
    }
}
