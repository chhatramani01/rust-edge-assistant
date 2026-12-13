# Edge Assistant desktop · v0.2

A working Rust localhost application with a browser interface, real workspace tools, registered HTTP API plugins, model tool calling, and persistent Hugging Face dataset revision watches. It is a browser-based desktop app, not a native operating-system window. The edge model is an **intent classifier**, not the general-answer model.

## Run

From this directory, with a current stable Rust toolchain installed:

```sh
cargo run --release -- --config config.json
```

Open **http://127.0.0.1:8765** in a browser. The default configuration connects only the included `demo-workspace` and starts without a language-model provider. The app will not download a model or ask for credentials in chat.

Try these commands immediately:

```text
/list
/read notes.md
/search ESP32
/calc (240 * 0.15) + 18
/dataset roneneldan/TinyStories
/tool github_repo {"owner":"rust-lang","repo":"rust"}
/watch roneneldan/TinyStories
/updates
```

The UI also offers a file browser and search, JSON tool runner, plugin registry, dataset watch manager, and revision feed. Every tool response identifies its sources. It displays tool errors and POST approvals explicitly. Chat history exists only in the browser page memory; refreshing or clearing the page removes it.

## Connect your folder and model

Edit `workspace_root` in `config.json` to the directory you want the app to read. Paths in the configuration are resolved relative to the configuration file. Restart after changing the configuration or plugin manifests.

For broad question answering and automatic tool selection, run a separate tool-capable model server. Copy either example configuration and set the exact model installed on that server. A model name in an example does not install or verify that model.

### Ollama

`config.ollama.example.json` uses Ollama's native, non-streaming `/api/chat` protocol:

```json
"provider": {
  "kind": "ollama",
  "base_url": "http://127.0.0.1:11434",
  "model": "qwen3:4b",
  "api_key_env": null
}
```

The app sends tool schemas, processes actual returned `tool_calls`, executes permitted tools, and sends role `tool` results with `tool_name` back to the model. It allows a maximum of eight model/tool rounds, with at most eight tools in each round. Set provider.timeout_seconds to a value from 1 to 600 when a local model needs a different request timeout; omitted values default to 120 seconds. A provider model must support the declared tool-calling protocol; arbitrary text-only models are not interchangeable.

### OpenAI-compatible servers

`config.openai-compatible.example.json` targets a local server at `http://127.0.0.1:8080/v1`. For another compatible service, set its HTTPS base URL ending in `/v1`, exact model name, and, if needed, an environment-variable name:

```json
"provider": {
  "kind": "openai_compatible",
  "base_url": "https://your-provider.example/v1",
  "model": "your-tool-capable-model",
  "api_key_env": "ASSISTANT_MODEL_KEY"
}
```

The app posts to `/chat/completions`, accepts JSON-encoded function arguments, and preserves `tool_call_id` when supplying results. The configured environment variable supplies a Bearer credential. A remote model receives the messages and retrieved tool content required to answer; choose a local model if you want that traffic to stay on your machine. Neither example includes an API key.

Without a configured model, explicit commands and the tool runner work. Open-ended questions return `mode: connection_needed` rather than invented answers. When the provider is configured, connection errors are returned as errors; the UI does not claim it is healthy merely because it is configured. No claim is made that a general language model can answer every question correctly.

## HTTP plugins

Place a JSON file in the configured plugins directory and restart. The included `github_repo.json` reads live public repository metadata. A manifest has this format:

```json
{
  "name": "service_lookup",
  "description": "Read one item from my API",
  "method": "GET",
  "url": "https://your-api.example/items/{item_id}",
  "parameters": {
    "type": "object",
    "properties": {
      "item_id": {"type": "string", "minLength": 1, "maxLength": 80}
    },
    "required": ["item_id"],
    "additionalProperties": false
  },
  "headers_env": {"Authorization": "MY_SERVICE_AUTHORIZATION"}
}
```

Add the exact hostname `your-api.example` to `allowed_hosts`. The environment variable supplies the **complete header value**, such as `Bearer …`; do not put the credential in the manifest. Outgoing header values are never logged or returned by the app. Exact occurrences of these credential values in an echoed response body are redacted before returning it.

URL placeholders receive percent-encoded argument values. GET arguments not used in placeholders become query parameters. POST sends the arguments as a JSON request body. A POST tool call first creates a five-minute, one-use pending approval with the exact destination and arguments. The UI's approval button invokes `/api/approvals`; models cannot approve a call, and a caller-supplied `approved` field is not accepted. Approval is bound to the stored request and cannot change its arguments. Cancelling or attempting it consumes the approval. After an approved request finishes, its result appears in the tool trace. The UI appends up to 3,500 characters of the tool name, arguments, sources, and result to the in-memory conversation history, explicitly labelled as untrusted approved-tool data. A subsequent question can use this context. The model loop is not automatically resumed, and the POST is never automatically repeated; long results may be truncated in follow-up context.

This version supports HTTP GET and POST plugins. It does not execute arbitrary shell commands, Python, JavaScript, native libraries, or unregistered tool names.

### Supported schema subset

Manifests use an enforced JSON Schema subset: `type` (`object`, `string`, `integer`, `number`, `boolean`, `array`), `properties`, `required`, `additionalProperties: false`, `enum`, `minLength`, `maxLength`, `minimum`, `maximum`, `items`, and `maxItems`. `title`, `description`, and `default` are accepted annotations; defaults are not inserted. Unknown argument keys are always rejected. Unsupported schema keywords fail at startup so an unsupported constraint cannot silently appear to be enforced. Maximum nesting is eight. Unspecified string and array limits are 4,096 characters and 100 items.

## Live websites and dataset watches

`website_fetch` reads text or JSON from an exact allowlisted HTTPS host. JavaScript is not executed, HTML is converted to simple text, and redirects are rejected. Add a source's final URL and hostname to the configuration if it redirects. This is a bounded fetch tool; it does not supply an unrestricted web-search engine or browser login session.

`dataset_info` calls the Hugging Face dataset metadata API and returns the repository revision SHA, modification time, tags, download metadata, and up to 100 repository file entries. It does not download all dataset rows, retrain the model, or modify the remote dataset. By default it optionally reads `HF_TOKEN` from the environment for private repositories you can access. Missing `HF_TOKEN` is fine for public repositories. To change or disable this, set `huggingface_token_env` to another environment-variable name or `null`. Credentials are sent only by the dataset metadata tool to `huggingface.co`; a generic website fetch never inherits them.

Watches persist in `state.json`. The first successful check records a baseline SHA; later different SHAs create change events. The newest 100 events are retained. The scheduler runs in the desktop process every 300 seconds by default (minimum effective interval 30 seconds). Set `watch_interval_seconds` to `0` to disable background checks. Updates stop when the process stops; there is no operating-system background-service installation or push notification service in this version. There can be at most 50 watched repositories. Failed checks record an error without fabricating an update.

### Explicit proxy configuration

Direct requests reject IP-literal URLs and private, loopback, multicast, link-local, and other excluded DNS destinations. The resolver validates the actual addresses used for the connection. Proxies are **not** picked up automatically.

For an environment that requires an HTTPS proxy, set `"https_proxy_env": "HTTPS_PROXY"`. The named environment variable contains the proxy URL, and the configured proxy resolves destination hosts. In that explicit mode, the operator trusts the proxy's destination-network policy; the app still enforces HTTPS, exact destination hostnames, response caps, and redirect rejection. Local model endpoints always remain direct. This mode is useful in controlled corporate or sandbox networks where direct DNS is unavailable. Do not configure an untrusted proxy.

## Optional tiny router integration

The default router path is `../models/router-int8.bin`. If a model file is present, the app validates it and exposes the same `edge-router-core` classifier used by the firmware at `/api/route`. Its prediction also appears as the `route` field in chat responses.

Routing is advisory. It never fills required tool arguments, permits an action, chooses an unregistered endpoint, or produces an answer. Input longer than 192 bytes or containing non-ASCII text skips this classifier and remains usable by desktop chat. A softmax score is not a calibrated probability of correctness.

The desktop app itself does not run on an ESP32. The separate firmware and serial bridge in this project handle the board-side classifier and transport.

## Local API

All endpoints return JSON except `/`, which serves the embedded browser UI. The server binds only to a loopback address. API callers must use the configured Host (`127.0.0.1:8765` or `localhost:8765` by default). POST and DELETE require `Content-Type: application/json`. Browser requests with another Origin are rejected. There is no remote multi-user authentication layer; do not expose or reverse-proxy this local service to the Internet.

| Method | Endpoint | Request / function |
| --- | --- | --- |
| GET | `/api/status` | Configuration summary without credential values |
| GET | `/api/tools` | Built-in and plugin function schemas |
| POST | `/api/chat` | `{"message":"…","history":[{"role":"user","content":"…"}]}` |
| POST | `/api/route` | `{"message":"list my files"}`; advisory tiny model prediction |
| POST | `/api/tools/call` | `{"name":"workspace_read","arguments":{"path":"notes.md"}}` |
| POST | `/api/approvals` | `{"approval_id":"…","approve":true}` or `false` |
| GET | `/api/watches` | Stored watches and revision events |
| POST | `/api/watches` | `{"repo_id":"owner/dataset"}` |
| DELETE | `/api/watches` | `{"repo_id":"owner/dataset"}` |
| POST | `/api/check-updates` | `{}`; refresh all watched dataset revisions |

```sh
curl http://127.0.0.1:8765/api/tools/call \
  -H 'Content-Type: application/json' \
  -d '{"name":"workspace_read","arguments":{"path":"notes.md"}}'
```

A chat response contains `answer`, `mode`, `tool_trace`, `sources`, and `route`. The trace contains exact tool names, validated arguments, and results. The model context receives at most 24,000 characters of each tool result. Up to 12 prior user/assistant messages, each capped at 4,000 characters, are accepted from the client; client-supplied system/tool roles are ignored.

## Bounds and limitations

- Workspace tools are read-only, use canonical containment checks, reject absolute paths and `..`, and exclude hidden paths plus common credential names/extensions. Exclusion is not a universal secret detector; choose a workspace whose ordinary text is appropriate for your selected provider.
- Reads require a UTF-8 file no larger than 64 KiB. Directory listings show at most 200 entries. Search scans at most 500 files and 2,000 entries with a bounded directory queue, returning at most 50 matching lines. Symlink directory traversal is skipped. Avoid concurrently replacing workspace paths while a read is in progress; this is not an adversarial multi-user filesystem sandbox.
- HTTP responses are capped at 256 KiB. Requests use a 20-second network timeout (model calls: configurable, 120 seconds by default, maximum 600 seconds); the network library's resolver may follow OS DNS timing. Truncated remote JSON is returned as bounded text. HTML extraction is intentionally basic.
- The default source allowlist contains `huggingface.co`, `api.github.com`, and `www.rust-lang.org`. It is not a promise that every page on those domains is accessible or every API allows unauthenticated access.
- The calculator parses only decimal arithmetic and parentheses. It does not evaluate program code.
- The UI uses text rendering, not remote HTML or model-generated HTML. Tool data is labelled as untrusted in the model's system context. This reduces instruction confusion but is not a guarantee that a model will never be misled.

## Verification

```sh
cargo test
cargo build --release
```

The integration suite checks workspace reads/search, hidden-file exclusion, size bounds, traversal and symlink escape rejection, schema types/unknown keys, URL policy, URL argument encoding, one-use POST approval, watch persistence, real localhost HTTP requests and cross-origin rejection, arithmetic parsing, no-provider behavior, and actual two-round HTTP tool-result exchanges against deterministic mock Ollama and OpenAI-compatible servers. A mock protocol test verifies this client's behavior; it is not a quality evaluation of a pretrained language model. `LIVE_CHECKS.json` records the separate live-source smoke checks performed during this build.

Implementation references: [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling), [ureq 2.12.1](https://docs.rs/ureq/2.12.1/ureq/), [tiny_http](https://docs.rs/tiny_http/0.12.0/tiny_http/), [Hugging Face Hub API](https://huggingface.co/docs/hub/api).
