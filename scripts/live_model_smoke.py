#!/usr/bin/env python3
"""Optional real-provider integration smoke; does not train or benchmark an LLM.

Requires an installed llama-server and separately downloaded tool-capable GGUF.
The pinned verification run used the official Qwen3-0.6B-Q8_0 GGUF and llama.cpp
b12977. Both child processes and the HTTP client run in one network namespace.
No credentials are required; only original demo files and public APIs are used.
"""
import argparse
import json
import pathlib
import subprocess
import tempfile
import time
import urllib.request

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def request(url, body=None, timeout=300):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with OPENER.open(req, timeout=timeout) as response:
        return json.load(response)

def wait_ready(url, process):
    end = time.monotonic() + 30
    while time.monotonic() < end:
        if process.poll() is not None:
            raise RuntimeError(f"Child process exited with {process.returncode}")
        try:
            request(url, timeout=1)
            return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError(f"Server did not become ready: {url}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--desktop", required=True)
    parser.add_argument("--project", default=str(pathlib.Path(__file__).resolve().parent.parent))
    parser.add_argument("--output", default="runs/live-model-smoke.json")
    parser.add_argument("--proxy-env", default=None)
    parser.add_argument("--backend-id", default="Caller-supplied GGUF; provide --backend-id for provenance")
    parser.add_argument("--backend-revision", default=None)
    parser.add_argument("--quantization", default="unspecified")
    parser.add_argument("--server-version", default="caller-supplied llama-server")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--max-predict", type=int, default=512)
    parser.add_argument("--provider-timeout", type=int, default=120)
    parser.add_argument("--http-timeout", type=float, default=300)
    parser.add_argument("--cases", default="calculator,workspace_read,general_question,live_dataset,github_plugin,multiple_tools")
    args = parser.parse_args()
    if not (1 <= args.threads <= 64 and 1 <= args.max_predict <= 8192 and 1 <= args.provider_timeout <= 600 and 0 < args.http_timeout <= 3600):
        parser.error("Use bounded positive thread, token and timeout values")
    root = pathlib.Path(args.project).resolve()
    cases = [
        ("calculator", "Please use the calculate tool to work out (17 + 23) / 4 and tell me the result.", ["calculate"]),
        ("workspace_read", "Read notes.md from my workspace and tell me what it says.", ["workspace_read"]),
        ("general_question", "What is the difference between flash memory and SRAM? Give two concise sentences.", []),
        ("live_dataset", "Fetch metadata for the Hugging Face dataset roneneldan/TinyStories and report its current revision SHA.", ["dataset_info"]),
        ("github_plugin", "Use github_repo to retrieve information for rust-lang/rust and tell me its description.", ["github_repo"]),
        ("multiple_tools", "List my workspace, then read notes.md and summarize it.", ["workspace_list", "workspace_read"]),
    ]
    selected = set(args.cases.split(","))
    if selected - {case[0] for case in cases}:
        parser.error("Unknown case in --cases")
    skipped = [case[0] for case in cases if case[0] not in selected]
    cases = [case for case in cases if case[0] in selected]
    report = {"kind": "bounded integration smoke, not a general-quality benchmark",
              "backend": f"{args.server_version}, {args.backend_id}, {args.quantization}",
              "backend_model_revision": args.backend_revision,
              "threads": args.threads, "max_predict": args.max_predict, "provider_timeout_seconds": args.provider_timeout,
              "skipped_cases": skipped,
              "backend_is_separately_pretrained": True,
              "our_trained_model": "25,212-parameter router; not the generative backend",
              "cases": []}
    children = []
    with tempfile.TemporaryDirectory(prefix="edge-assistant-smoke-") as directory:
        temp = pathlib.Path(directory)
        config = json.loads((root / "desktop/config.json").read_text())
        config.update({"listen": "127.0.0.1:8767", "workspace_root": str(root / "desktop/demo-workspace"),
                       "plugins_dir": str(root / "desktop/plugins"), "state_file": str(temp / "state.json"),
                       "router_model": str(root / "models/router-int8.bin"), "watch_interval_seconds": 0,
                       "provider": {"kind": "openai_compatible", "base_url": "http://127.0.0.1:11435/v1",
                                    "model": "edge-assistant-backend-smoke", "api_key_env": None,
                                    "timeout_seconds": args.provider_timeout}})
        if args.proxy_env:
            config["https_proxy_env"] = args.proxy_env
        (temp / "config.json").write_text(json.dumps(config))
        with (temp / "server.log").open("w") as server_log, (temp / "desktop.log").open("w") as desktop_log:
            try:
                server = subprocess.Popen([str(pathlib.Path(args.server).resolve()), "--model", str(pathlib.Path(args.model).resolve()),
                    "--alias", "edge-assistant-backend-smoke", "--host", "127.0.0.1", "--port", "11435",
                    "--ctx-size", "8192", "--parallel", "1", "--threads", str(args.threads), "--threads-batch", str(args.threads),
                    "--n-predict", str(args.max_predict), "--temp", "0.7", "--top-p", "0.8", "--top-k", "20",
                    "--presence-penalty", "1.5", "--reasoning", "off", "--jinja", "--no-webui", "--no-agent",
                    "--no-ui-mcp-proxy", "--cors-origins", "localhost", "--seed", "20261213"],
                    stdout=server_log, stderr=server_log)
                children.append(server)
                wait_ready("http://127.0.0.1:11435/health", server)
                desktop = subprocess.Popen([str(pathlib.Path(args.desktop).resolve()), "--config", str(temp / "config.json")],
                                           stdout=desktop_log, stderr=desktop_log)
                children.append(desktop)
                wait_ready("http://127.0.0.1:8767/api/status", desktop)
                for name, prompt, expected in cases:
                    started = time.monotonic()
                    case = {"name": name, "prompt": prompt, "expected_tools": expected}
                    try:
                        response = request("http://127.0.0.1:8767/api/chat", {"message": prompt}, timeout=args.http_timeout)
                        trace = response.get("tool_trace", [])
                        successful = [entry.get("name") for entry in trace
                                      if "error" not in entry.get("result", {}) and "data" in entry.get("result", {})]
                        case.update({"response": response, "successful_tools": successful,
                                     "expected_tools_observed": all(tool in successful for tool in expected),
                                     "nonempty_model_answer": response.get("mode") == "model" and bool(response.get("answer", "").strip())})
                    except Exception as exc:
                        case.update({"error": str(exc), "expected_tools_observed": False, "nonempty_model_answer": False})
                    case["seconds"] = time.monotonic() - started
                    report["cases"].append(case)
                    print(json.dumps({"case": name, "tools": case.get("successful_tools", []),
                                      "completed": case["nonempty_model_answer"], "seconds": round(case["seconds"], 2)}), flush=True)
                    output = root / args.output
                    output.parent.mkdir(parents=True, exist_ok=True)
                    output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
            finally:
                for child in reversed(children):
                    child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        child.kill(); child.wait()
                if not report["cases"]:
                    print((temp / "desktop.log").read_text()[-4000:])
                    print((temp / "server.log").read_text()[-4000:])

if __name__ == "__main__":
    main()
