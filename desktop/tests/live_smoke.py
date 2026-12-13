#!/usr/bin/env python3
"""Run a built local server, exercise real read-only APIs, and record evidence.

Use --proxy-env HTTPS_PROXY only in a network with a trusted required proxy.
No credentials are read or supplied by this test. Public metadata only.
"""
import argparse
import json
import pathlib
import subprocess
import time
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument("--proxy-env")
parser.add_argument("--binary", default="target/debug/edge-assistant-desktop")
args = parser.parse_args()
root = pathlib.Path(__file__).resolve().parents[1]
target = root / "target"
target.mkdir(exist_ok=True)
config = json.loads((root / "config.json").read_text())
config.update({
    "workspace_root": str(root / "demo-workspace"),
    "plugins_dir": str(root / "plugins"),
    "state_file": str(target / "live-watch-state.json"),
    "router_model": str(root.parent / "models/router-int8.bin"),
    "watch_interval_seconds": 0,
    "https_proxy_env": args.proxy_env,
    "huggingface_token_env": None,
    "listen": "127.0.0.1:18765",
})
config_path = target / "live-config.json"
config_path.write_text(json.dumps(config))
base = "http://127.0.0.1:18765"
records = []


def call(path, data=None):
    request = urllib.request.Request(
        base + path,
        data=None if data is None else json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


with (target / "live-server.log").open("w") as log:
    process = subprocess.Popen(
        [str(root / args.binary), "--config", str(config_path)],
        stdout=log, stderr=log,
    )
    try:
        for _ in range(50):
            try:
                status = call("/api/status")
                break
            except Exception:
                time.sleep(0.1)
        else:
            raise RuntimeError("The test server did not start; inspect target/live-server.log")
        for name, arguments in [
            ("workspace_list", {}),
            ("workspace_search", {"query": "ESP32"}),
            ("dataset_info", {"repo_id": "roneneldan/TinyStories"}),
            ("github_repo", {"owner": "rust-lang", "repo": "rust"}),
        ]:
            started = time.monotonic()
            try:
                result = call("/api/tools/call", {"name": name, "arguments": arguments})
                records.append({
                    "tool": name, "ok": True,
                    "elapsed_seconds": round(time.monotonic() - started, 3),
                    "sources": result.get("sources", []),
                    "summary": {
                        "sha": result.get("data", {}).get("sha"),
                        "name": result.get("data", {}).get("full_name"),
                    },
                })
            except Exception as error:
                detail = error.read().decode() if hasattr(error, "read") else str(error)
                records.append({"tool": name, "ok": False, "error": detail})
        assert call("/api/chat", {"message": "/calc (20+10)*4"})["tool_trace"][0]["result"]["data"]["result"] == 120
        assert call("/api/chat", {"message": "Explain quantum computing"})["mode"] == "connection_needed"
        route = call("/api/route", {"message": "list my workspace files"})
        records.append({"tool": "edge_router", "ok": bool(route["available"]), "result": route})
    finally:
        process.terminate()
        process.wait(timeout=10)

evidence = {
    "checked_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "proxy_mode": bool(args.proxy_env),
    "uses_credentials": False,
    "checks": records,
}
(root / "LIVE_CHECKS.json").write_text(json.dumps(evidence, indent=2) + "\n")
print(json.dumps(evidence, indent=2))
