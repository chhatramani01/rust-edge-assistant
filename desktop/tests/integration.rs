use edge_assistant_desktop::{
    tools::{calculate, plugin_url, validate, validate_url, Plugin},
    App, Config, Provider,
};
use serde_json::{json, Value};
use std::{
    collections::BTreeMap,
    fs,
    path::PathBuf,
    sync::{
        atomic::{AtomicU64, Ordering},
        Arc,
    },
    time::Duration,
};
use tiny_http::{Header, Response, Server};
static ID: AtomicU64 = AtomicU64::new(0);
struct Fixture {
    path: PathBuf,
    config: Config,
}
impl Fixture {
    fn new() -> Self {
        let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("target/test-fixtures")
            .join(format!(
                "{}-{}",
                std::process::id(),
                ID.fetch_add(1, Ordering::SeqCst)
            ));
        fs::create_dir_all(path.join("workspace")).unwrap();
        fs::create_dir_all(path.join("plugins")).unwrap();
        fs::write(
            path.join("workspace/notes.md"),
            "alpha project\nnext release: tiny router\n",
        )
        .unwrap();
        fs::write(
            path.join("workspace/.env"),
            "DO_NOT_READ=fake-fixture-value",
        )
        .unwrap();
        fs::write(path.join("outside.txt"), "outside").unwrap();
        let config = Config {
            workspace_root: fs::canonicalize(path.join("workspace")).unwrap(),
            plugins_dir: path.join("plugins"),
            state_file: path.join("state.json"),
            watch_interval_seconds: 0,
            router_model: path.join("absent.bin"),
            ..Config::default()
        };
        Self { path, config }
    }
    fn app(&self) -> App {
        App::new(self.config.clone()).unwrap()
    }
}
impl Drop for Fixture {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.path);
    }
}
#[test]
fn workspace_reads_searches_and_blocks_escape() {
    let f = Fixture::new();
    let a = f.app();
    assert!(a
        .execute_tool("workspace_read", &json!({"path":"notes.md"}), false)
        .unwrap()["data"]["content"]
        .as_str()
        .unwrap()
        .contains("alpha"));
    assert_eq!(
        a.execute_tool("workspace_search", &json!({"query":"tiny"}), false)
            .unwrap()["data"]["matches"]
            .as_array()
            .unwrap()
            .len(),
        1
    );
    let listing = a
        .execute_tool("workspace_list", &json!({}), false)
        .unwrap()
        .to_string();
    assert!(!listing.contains(".env"));
    for path in ["../outside.txt", ".env", "/etc/passwd"] {
        assert!(a
            .execute_tool("workspace_read", &json!({"path":path}), false)
            .is_err());
    }
    fs::write(f.path.join("workspace/large.txt"), vec![b'a'; 70000]).unwrap();
    assert!(a
        .execute_tool("workspace_read", &json!({"path":"large.txt"}), false)
        .is_err());
}
#[cfg(unix)]
#[test]
fn symlink_escape_is_blocked() {
    let f = Fixture::new();
    std::os::unix::fs::symlink(
        f.path.join("outside.txt"),
        f.path.join("workspace/link.txt"),
    )
    .unwrap();
    assert!(f
        .app()
        .execute_tool("workspace_read", &json!({"path":"link.txt"}), false)
        .is_err());
}

#[test]
fn search_reports_omitted_directory_entries() {
    let f = Fixture::new();
    // More than the directory queue cap, but no files to reach the file-scan cap.
    for i in 0..1005 {
        fs::create_dir(f.path.join("workspace").join(format!("dir-{i}"))).unwrap();
    }
    let result = f
        .app()
        .execute_tool("workspace_search", &json!({"query":"missing"}), false)
        .unwrap();
    assert_eq!(result["data"]["truncated"], true);
    assert_eq!(result["data"]["limit_reached"], true);
    assert!(result["data"]["files_scanned"].as_u64().unwrap() < 500);
}
#[test]
fn argument_schema_and_network_policy_are_enforced() {
    let schema = json!({"type":"object","properties":{"name":{"type":"string","minLength":1,"maxLength":8}},"required":["name"],"additionalProperties":false});
    assert!(validate(&schema, &json!({"name":"okay"})).is_ok());
    for args in [
        json!({}),
        json!({"name":42}),
        json!({"name":""}),
        json!({"name":"long long long"}),
        json!({"name":"ok","extra":true}),
    ] {
        assert!(validate(&schema, &args).is_err());
    }
    let hosts = vec!["example.com".into(), "127.0.0.1".into()];
    assert!(validate_url("https://example.com/read", &hosts).is_ok());
    for url in [
        "http://example.com",
        "https://example.com:444",
        "https://127.0.0.1",
        "https://user:password@example.com",
        "https://example.com.evil.test",
        "https://evil.test",
    ] {
        assert!(validate_url(url, &hosts).is_err());
    }
}
fn post_plugin() -> Plugin {
    Plugin {
        name: "test_post".into(),
        description: "Fixture only".into(),
        method: "POST".into(),
        url: "https://example.com/api/{item}".into(),
        parameters: json!({"type":"object","properties":{"item":{"type":"string"}},"required":["item"],"additionalProperties":false}),
        headers_env: BTreeMap::new(),
    }
}
#[test]
fn plugin_url_arguments_are_encoded_and_post_approval_is_one_use() {
    let f = Fixture::new();
    let p = post_plugin();
    fs::write(
        f.path.join("plugins/test.json"),
        serde_json::to_vec(&p).unwrap(),
    )
    .unwrap();
    assert_eq!(
        plugin_url(&p, &json!({"item":"a/b?token=bad"})).unwrap(),
        "https://example.com/api/a%2Fb%3Ftoken%3Dbad"
    );
    let a = f.app();
    let pending = a
        .execute_tool("test_post", &json!({"item":"hello"}), false)
        .unwrap();
    assert_eq!(pending["approval_required"], true);
    let id = pending["approval_id"].as_str().unwrap();
    assert_eq!(a.approve(id, false).unwrap()["cancelled"], true);
    assert!(a.approve(id, true).is_err());
    let pending = a
        .execute_tool("test_post", &json!({"item":"hello"}), false)
        .unwrap();
    let id = pending["approval_id"].as_str().unwrap();
    assert!(a.approve(id, true).unwrap_err().contains("allowed_hosts"));
    assert!(a.approve(id, true).is_err());
}
#[test]
fn watches_persist_and_do_not_duplicate() {
    let f = Fixture::new();
    let a = f.app();
    a.add_watch("org/dataset").unwrap();
    a.add_watch("org/dataset").unwrap();
    assert_eq!(
        f.app().watch_state().unwrap()["watches"]
            .as_array()
            .unwrap()
            .len(),
        1
    );
    a.remove_watch("org/dataset").unwrap();
    assert!(f.app().watch_state().unwrap()["watches"]
        .as_array()
        .unwrap()
        .is_empty());
}
#[test]
fn no_provider_never_fabricates_broad_answers() {
    let f = Fixture::new();
    let a = f.app();
    assert_eq!(
        a.chat(&json!({"message":"What are today's headlines?"}))
            .unwrap()["mode"],
        "connection_needed"
    );
    assert_eq!(
        a.chat(&json!({"message":"/calc (12+8)*3"})).unwrap()["tool_trace"][0]["result"]["data"]
            ["result"],
        60.0
    );
    assert!(a.route_message("hello")["available"] == false);
}
#[test]
fn arithmetic_is_bounded_not_code() {
    assert_eq!(calculate("-2 + 3*(4.5-1)").unwrap(), 8.5);
    assert!(calculate("1/0").is_err());
    assert!(calculate("process.exit()").is_err());
    assert!(calculate(&"(".repeat(70)).is_err());
}
fn model_round_trip(kind: &str) {
    let f = Fixture::new();
    let server = Server::http("127.0.0.1:0").unwrap();
    let address = server.server_addr().to_ip().unwrap();
    let ollama = kind == "ollama";
    let worker = std::thread::spawn(move || {
        for round in 0..2 {
            let mut request = server
                .recv_timeout(Duration::from_secs(10))
                .unwrap()
                .expect("model request");
            assert_eq!(
                request.url(),
                if ollama {
                    "/api/chat"
                } else {
                    "/v1/chat/completions"
                }
            );
            let mut body = String::new();
            request.as_reader().read_to_string(&mut body).unwrap();
            let input: Value = serde_json::from_str(&body).unwrap();
            assert_eq!(input["stream"], false);
            assert!(input["tools"].as_array().unwrap().len() >= 8);
            let message = if round == 0 {
                json!({"role":"assistant","content":"","tool_calls":[{"id":"call_fixture","type":"function","function":{"name":"workspace_read","arguments":if ollama{json!({"path":"notes.md"})}else{json!("{\"path\":\"notes.md\"}")}}}]})
            } else {
                let last = input["messages"].as_array().unwrap().last().unwrap();
                assert_eq!(last["role"], "tool");
                assert!(last["content"].as_str().unwrap().contains("alpha project"));
                if ollama {
                    assert_eq!(last["tool_name"], "workspace_read");
                } else {
                    assert_eq!(last["tool_call_id"], "call_fixture");
                }
                json!({"role":"assistant","content":"The note describes the alpha project. Source: workspace:notes.md"})
            };
            let response = if ollama {
                json!({"message":message,"done":true})
            } else {
                json!({"choices":[{"message":message}]})
            };
            request
                .respond(
                    Response::from_string(response.to_string()).with_header(
                        Header::from_bytes("Content-Type", "application/json").unwrap(),
                    ),
                )
                .unwrap();
        }
    });
    let mut config = f.config.clone();
    config.provider = Some(Provider {
        kind: kind.into(),
        base_url: format!("http://{address}{}", if ollama { "" } else { "/v1" }),
        model: "mock-protocol-fixture".into(),
        api_key_env: None,
        timeout_seconds: 120,
    });
    let a = App::new(config).unwrap();
    let result = a
        .chat(&json!({"message":"Summarize the sample project note"}))
        .unwrap();
    assert_eq!(result["mode"], "model");
    assert_eq!(result["tool_trace"].as_array().unwrap().len(), 1);
    assert_eq!(result["sources"][0], "workspace:notes.md");
    worker.join().unwrap();
}
#[test]
fn ollama_tool_result_loop_is_real() {
    model_round_trip("ollama")
}
#[test]
fn openai_compatible_tool_result_loop_is_real() {
    model_round_trip("openai_compatible")
}
#[test]
fn http_api_rejects_cross_origin_and_accepts_local_json() {
    let f = Fixture::new();
    let server = Server::http("127.0.0.1:0").unwrap();
    let address = server.server_addr().to_ip().unwrap();
    let mut config = f.config.clone();
    config.listen = address.to_string();
    let app = Arc::new(App::new(config).unwrap());
    let worker = std::thread::spawn(move || {
        for _ in 0..4 {
            let request = server
                .recv_timeout(Duration::from_secs(10))
                .unwrap()
                .unwrap();
            edge_assistant_desktop::handle_request(request, &app);
        }
    });
    let base = format!("http://{address}");
    let status: Value = ureq::get(&format!("{base}/api/status"))
        .call()
        .unwrap()
        .into_json()
        .unwrap();
    assert_eq!(status["mode"], "tools_only");
    let blocked = ureq::post(&format!("{base}/api/tools/call"))
        .set("Origin", "https://evil.example")
        .send_json(json!({"name":"calculate","arguments":{"expression":"2+2"}}));
    assert!(matches!(blocked, Err(ureq::Error::Status(403, _))));
    let blocked_host = ureq::get(&format!("{base}/api/status"))
        .set("Host", "untrusted.example")
        .call();
    assert!(matches!(blocked_host, Err(ureq::Error::Status(403, _))));
    let good: Value = ureq::post(&format!("{base}/api/tools/call"))
        .send_json(json!({"name":"calculate","arguments":{"expression":"2+2"}}))
        .unwrap()
        .into_json()
        .unwrap();
    assert_eq!(good["data"]["result"], 4.0);
    worker.join().unwrap();
}
