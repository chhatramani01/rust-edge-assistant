---
license: mit
language:
  - en
pipeline_tag: text-classification
tags:
  - rust
  - esp32
  - esp32-s3
  - embedded
  - intent-classification
  - tool-calling
  - synthetic-data
  - int8
datasets:
  - chhatramani/rust-assistant-tools-v2
inference: false
model-index:
  - name: Rust Edge Assistant Router v0.2.0
    results:
      - task:
          type: text-classification
          name: Intent classification
        dataset:
          type: chhatramani/rust-assistant-tools-v2
          name: Original assistant tools synthetic template holdout
          split: ood
        metrics:
          - type: accuracy
            name: INT8 intent accuracy
            value: 94.1833333333
---

# Rust Edge Personal Assistant — v0.2.0

**Author: Chhatramani Yadav · Release: 13 December 2026**

A working Rust desktop tool runtime, an original 120,000-example synthetic dataset,
and a **25,212-parameter intent classifier** trained from scratch in Rust and
embedded in linked ESP32-S3 firmware. The supplied Linux desktop executable can
read a selected workspace, retrieve allowed websites/APIs, run HTTP plugins,
and track Hugging Face dataset revisions. A separately configured larger language
model provides broad answers and chooses tool calls.

**The ESP32 model is a classifier, not a general-purpose generative LLM.** It
suggests one of twelve categories; it does not generate arguments, execute tools,
or answer arbitrary questions. This distinction is part of the architecture.
Tool validators and user approvals remain authoritative regardless of its score.

## Release contents

| Component | What is included |
|---|---|
| Desktop | Rust source, browser UI, Linux x86-64 executable, JSON configuration, tests |
| Tools | Workspace list/read/search, HTTPS fetch, dataset metadata, dataset watches, arithmetic |
| Plugins | Registered GET/POST HTTP functions with JSON argument schemas and environment-based auth |
| Model adapters | Ollama native chat and an OpenAI-compatible chat-completions endpoint |
| Edge model | INT8 and FP32 weights, allocation-free `no_std` inference, pure Rust trainer |
| Firmware | ESP32-S3 ELF, app binary, merged flash image, manifest, flash guide |
| Serial integration | USB line protocol and optional Python host bridge |
| Dataset | Compressed dialogues, routing TSVs, original fixtures, reproducible generator, dataset card |
| Evidence | Evaluation metrics/predictions, numerical tests, live API results, build/image validation |

The original generated source and model weights use MIT. Dataset records and
fixtures use CC0-1.0. Third-party libraries retain their own licenses; see
`THIRD_PARTY_NOTICES.md` and `third_party_licenses/`. Broader pretrained model
weights are not bundled or claimed as this project's training output.

## Architecture

```mermaid
flowchart TD
    U["Browser interface"] --> A["Rust desktop assistant"]
    E["ESP32-S3 intent router"] -->|"USB bridge: original request"| A
    A <-->|"Messages and tool results"| L["Configured local or remote LLM"]
    A -->|"Validate and execute"| T["Workspace, HTTP and plugin tools"]
    T --> W["Selected local workspace"]
    T --> H["Allowed websites and APIs"]
```

The desktop can operate without the ESP32. The ESP32 can classify text without
the desktop, using `--no-api` bridge mode or a serial terminal. Broad factual
answers and network tools run on the desktop side. This release uses USB; there
is no Wi-Fi firmware, speech pipeline, microphone UI, mobile APK, or native OS
installer. A browser UI is served locally by the Rust application.

## Start the desktop

After downloading the repository or extracting the release archive, run from
the project root:

```bash
cargo run --release --locked --manifest-path desktop/Cargo.toml -- --config desktop/config.json
```

Or use the included Linux x86-64 executable:

```bash
chmod +x bin/edge-assistant-linux-x86_64
./bin/edge-assistant-linux-x86_64 --config desktop/config.json
```

Open **http://127.0.0.1:8765**. The default configuration uses an included demo
workspace and no language-model provider. Commands work immediately:

```text
/list
/read notes.md
/search dataset
/calc (17 + 23) / 4
/dataset roneneldan/TinyStories
/watch roneneldan/TinyStories
/updates
/tool github_repo {"owner":"rust-lang","repo":"rust"}
```

Configure `workspace_root` in `desktop/config.json` to connect a real local
folder. Relative paths resolve against the configuration file's directory.
The app reads that chosen folder; it is not already installed on your computer.
Windows and macOS builds use the same Cargo command, but those desktop targets
were not built or executed during this release.

### Connect a broader model for normal conversation

The example configurations in `desktop/` support two protocols:

```json
{
  "kind": "ollama",
  "base_url": "http://127.0.0.1:11434",
  "model": "qwen3:4b",
  "api_key_env": null,
  "timeout_seconds": 120
}
```

Or an OpenAI-compatible endpoint, with its API prefix in `base_url`:

```json
{
  "kind": "openai_compatible",
  "base_url": "https://your-provider.example/v1",
  "model": "your-tool-capable-model",
  "api_key_env": "ASSISTANT_API_KEY",
  "timeout_seconds": 120
}
```

Set credentials in the process environment, never in the manifest or messages.
Restart after changing the configuration. Sending workspace content to a remote
model happens only when that provider is configured and a requested tool returns
content. Choose a local provider when the content should stay on your machine.

Tool support and answer quality depend on the chosen model and server template.
The runtime implements the protocol; it cannot make a weak model choose correct
arguments or truthful answers. `runs/` retains real-backend smoke results,
including failures. See `docs/EVALUATION.md` for the actual tested boundaries.

In the real CPU smoke test, Qwen3-4B Q4_K_M produced the exact calculator call
and a correct flash-versus-SRAM answer, taking about 53 and 72 seconds respectively.
A workspace-answer attempt exceeded its 120-second model-request timeout. This
host generated roughly 1–1.4 tokens/second with that backend. The smaller 0.6B
backend made argument and factual errors. These are limited observations, not
proof of arbitrary-question reliability. `provider.timeout_seconds` accepts
1–600 seconds; a faster backend is useful for interactive answers. See
`runs/live-model-quality-assessment.md` for all scored and unscored cases.

### Websites, API plugins, and dataset updates

Add exact hostnames to `allowed_hosts` before using `/fetch`. Redirects are
rejected, so configure the final HTTPS URL. The HTTP tool retrieves source text
or JSON; it is not a general web search engine or JavaScript browser.

`desktop/plugins/github_repo.json` demonstrates a registered API plugin. Add a
JSON manifest with a function name, description, parameter schema, GET/POST
method, HTTPS URL template, and optional `headers_env` mapping, then restart.
Only registered tools and validated arguments execute. POST requests require
explicit one-use approval in the UI. The result is displayed and retained as
bounded, untrusted follow-up context; there is no automatic POST replay or
automatic resumption of the interrupted model round.

The dataset watch compares a repository's revision SHA. The first successful
check records a baseline; later SHA changes create update events. Watches persist
in `state.json` and check every 300 seconds by default while the app runs. This
does not download new datasets, retrain the model, or send email notifications.
Set `HF_TOKEN` in the app's environment to access your private repositories.
No token is included in this release.

See `desktop/README.md` for complete configuration, endpoints, plugin syntax,
supported schema features, bounds, and trusted-proxy configuration.

## Trained edge model

| Property | Value |
|---|---:|
| Hashed word/trigram input features | 512 |
| Hidden ReLU units | 48 |
| Output intents | 12 |
| Learned parameters | 25,212 |
| INT8 model file | 25,648 bytes |
| FP32 checkpoint file | 100,864 bytes |
| Fixed inference workspace | 2,288 bytes |
| Maximum classifier input | 192 ASCII bytes |

Weights are quantized per output row; scales, biases, and computation use FP32.
There is no allocator in the inference crate, no tokenizer vocabulary to load,
and no attention cache. Feature hashing and a small MLP suit constrained routing,
but lose word order and negation detail. Softmax scores are uncalibrated.

Intent order: `workspace_list`, `workspace_read`, `workspace_search`,
`website_fetch`, `dataset_info`, `watch_add`, `watch_check`, `plugin_call`,
`calculate`, `general_qa`, `clarify`, `unsupported`.

### Measured accuracy

| Evaluation set | Records | INT8 correct | INT8 accuracy |
|---|---:|---:|---:|
| Synthetic held-out entities | 12,000 | 12,000 | 100.00% |
| Withheld sentence-template families | 12,000 | 11,302 | 94.18% |
| Separately AI-authored challenge | 120 | 102 | 85.00% |

These are synthetic, application-specific tests. The 100% result does not
establish real-world language understanding. On the challenge set, watch-check
requests scored only 4/10, and some errors had high confidence. For example,
“Replace the contents of projects/glade/images/notes.md.” was wrongly routed as
`workspace_read`; the runtime still has no workspace write tool. The test and
challenge sets were excluded from checkpoint selection. All predictions and
confusion matrices are retained in `runs/`.

Reproduce the data and training from the project root:

```bash
python3 scripts/generate_dataset.py --out data
cargo test --locked --manifest-path router-core/Cargo.toml
cargo test --locked --manifest-path router-train/Cargo.toml
cargo run --release --locked --manifest-path router-train/Cargo.toml -- train --data data --out models --runs runs --epochs 24 --seed 20261213
cargo run --release --locked --manifest-path router-train/Cargo.toml -- predict --model models/router-int8.bin --text "read notes.md"
```

Training uses AdamW, batch size 256, 84,000 training examples, and lowest
validation cross entropy for checkpoint selection. The final run selected epoch
24. Exact host wall-clock time and measurement details are in `runs/metrics.json`.
Training is on a computer; only inference is intended for the microcontroller.

## Dataset

[Rust Assistant Tools v2](https://huggingface.co/datasets/chhatramani/rust-assistant-tools-v2)
contains 84,000 train, 12,000 validation, 12,000 test and 12,000 template-holdout
episodes, plus 120 challenge examples. They are original deterministic synthetic
compositions from 288 regular and 96 withheld sentence families. All websites,
API results, repositories, workspace contents, and revision values are fictional.

The full conversations are a protocol demonstration and a starting point for
future broader-model fine-tuning; this release trains only the router's intent
labels. It does not fine-tune or pretrain the separate desktop LLM. General-answer
examples cover only 32 short concepts. Read `data/DATA_CARD.md` for provenance,
split methodology, fixture validation, field encoding, counts, and limitations.

## ESP32-S3 flashing

The included image targets an **ESP32-S3 with standard SPI flash of at least
4 MiB**, DIO 40 MHz flash, 40 MHz crystal, and native USB Serial/JTAG on GPIO20
(D+) and GPIO19 (D-). PSRAM is not required or used. It is not an image for
ESP32-C3, original ESP32, ESP32-S2, or every module with different flash wiring.

The release includes a real linked ELF and bootloader/partition/app image, not
only model weights. Its format, checksums, embedded weights, and flash offsets
were verified. **No physical ESP32 was flashed or run here.** Check the board
guide and choose its actual serial port before flashing.

```bash
espflash write-bin --chip esp32s3 --port /dev/ttyACM0 0x0 firmware/artifacts/esp32s3-router-merged.bin
```

This writes the new firmware image over the selected board's firmware. The
merged file starts at `0x0`, its partition table is at `0x8000`, and its factory
application begins at `0x10000`. Do not flash `models/router-int8.bin` alone.

Start the desktop, then connect the optional serial bridge:

```bash
python3 -m pip install -r firmware/bridge/requirements.txt
python3 firmware/bridge/serial_bridge.py --port /dev/ttyACM0
```

The bridge sends original text to the board, displays the suggested intent,
and forwards the original text to the desktop `/api/chat`. It never converts a
classifier prediction directly into an authorized action. See
`docs/firmware/ESP32_S3.md` for boot mode, native USB requirements, other OS port
names, rebuilding, serial commands, and the physical smoke-test procedure.

## Verification and remaining work

The release includes numerical gradient checks, parser/bounds tests, workspace
containment tests, plugin argument/approval tests, actual localhost provider
protocol tests, live public API reads, full synthetic-data validation, and
independent ESP image inspection. `docs/EVALUATION.md` distinguishes these from
actual model quality and hardware tests.

Before a production deployment, collect consented real user requests, review
intent and argument annotations, expand multilingual/ambiguous examples, evaluate
the chosen broad model, and measure the actual board's latency, memory peak,
power, USB reconnect behavior, and long-running stability. These are unmeasured
parts of this prototype, not completed benchmarks.

## Research and references

- [The Rust on ESP Book](https://docs.espressif.com/projects/rust/book/) — official toolchain and hardware guidance.
- [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling) — native tool-result loop protocol.
- [llama.cpp server](https://github.com/ggml-org/llama.cpp/tree/master/tools/server) — local compatible endpoint used for empirical smoke tests.
- [APIGen paper](https://arxiv.org/abs/2406.18518) — format, execution, and semantic verification as a dataset design reference. We implement deterministic format/fixture checks, not APIGen's full semantic verification pipeline.
- [Hugging Face dataset cards](https://huggingface.co/docs/hub/datasets-cards) — documentation and metadata format.

This v0.2 release complements the earlier tiny character language-model
experiment at [rust-edge-lm-26k-v1](https://huggingface.co/chhatramani/rust-edge-lm-26k-v1).
The earlier release and dataset are retained separately.
