# Research decisions for the edge personal assistant

Author: Chhatramani Yadav. Research and implementation date: 13 December 2026.

## What Rust can do here

Rust can implement both neural-network training on a workstation and
allocation-free inference on a microcontroller. This release implements its
small network directly, which makes the parameter count, binary layout, feature
extraction and memory bounds inspectable. A production desktop language-model
stack can also use an existing Rust tensor framework, but a different programming
language does not remove a model's weight, activation, context, or compute costs.

The selected two-part design separates constrained routing from broad language
generation. The ESP32-S3 handles a 25 KB intent model and serial protocol. A
desktop process owns the selected workspace, credentials, allowed APIs and
broader language-model connection. This permits a useful prototype within the
board's constraints without claiming that a 25 KB classifier can answer general
questions.

## Hardware and toolchain

Espressif's official documentation distinguishes RISC-V devices such as ESP32-C3
from Xtensa devices such as ESP32-S3. The latter currently use Espressif's Rust
compiler fork and linker tools installed through `espup`. A library cross-build
for a RISC-V target would not establish that an S3 application links or boots.

Primary source: [The Rust on ESP Book: toolchain installation](https://docs.espressif.com/projects/rust/book/getting-started/toolchain.html).

We therefore compiled a complete S3 application, linked it, generated an image
with a bootloader and partition table, inspected it independently with esptool,
and checked exact model bytes within it. `firmware/artifacts/build-manifest.json`
records the toolchain and hashes. Physical board execution remains a separate,
uncompleted step. The chosen reference configuration requires no PSRAM.

Primary tooling: [espup](https://github.com/esp-rs/espup),
[esp-hal](https://github.com/esp-rs/esp-hal), and
[espflash](https://github.com/esp-rs/espflash).

## Actual tool calling

Ollama's native protocol sends function schemas alongside messages, receives
assistant tool calls, executes application functions, appends tool results and
requests another model response. An OpenAI-compatible server uses a related but
distinct tool-call/result envelope. This release has separate adapters for those
protocols, including retained assistant tool-call messages and an eight-round
limit. The model never receives direct shell or unrestricted filesystem access.

Primary source: [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling)
and [Ollama compatibility documentation](https://docs.ollama.com/api/openai-compatibility).

For empirical desktop checks we use a separately pretrained Qwen model through
the compatible endpoint in llama.cpp. That model is a test backend, not a model
trained by this project, and its weights are excluded from the release. The
smallest tested backend made mistakes in both tool arguments and factual answers;
the reports preserve those failures. Protocol correctness and language-model
quality are different measurements.

Primary source: [llama.cpp server](https://github.com/ggml-org/llama.cpp/tree/master/tools/server).
Actual prompts, tool traces and answers: `runs/live-model-smoke-*.json`.

## Dataset strategy

APIGen describes a hierarchy of format checking, executing functions, and
semantic verification for generated function-calling data. We use that as a
design reference for a smaller, inspectable dataset process. Our generator checks
format/schema, executes deterministic original fixtures, and reopens the exported
data. It does not implement an independent model-based semantic judge or a
human annotation program.

Primary research: [APIGen: Automated Pipeline for Generating Verifiable and Diverse Function-Calling Datasets](https://arxiv.org/abs/2406.18518).

We chose original synthetic fixtures so that no external gated corpus, private
workspace contents, or unclear redistribution terms enter the release. Every
website response and repository revision in the data is fictional. The data
is released under CC0-1.0 with reproducible templates, fixtures, hashes and a
dataset card. This is 120,000 generated episodes, not 120,000 independent human
conversations or a broad knowledge corpus.

Primary documentation reference: [Hugging Face dataset cards](https://huggingface.co/docs/hub/datasets-cards).

The router learns labels from the TSV views. The richer chat views are retained
for protocol demonstrations and future training experiments. This release does
not fine-tune the broader desktop model. In-domain entity splits, withheld
sentence-template families and a separately AI-authored challenge set expose
different weaknesses. Challenge prompts are not independent human evaluation.

## Why a tiny MLP router

A character recurrent language model can demonstrate tiny text generation, as
the earlier v0.1 release does. The new requested application needs reliable
boundaries around tool execution, so a bounded classifier is a better defined
embedded objective for this iteration. Hashed features avoid a vocabulary file;
a 48-unit hidden layer keeps the state small; per-row INT8 storage reduces flash
space. The cost is weak compositional understanding and no generated arguments.

This is an engineering choice supported by the measured size and tests, not a
claim that MLPs are generally better language models. A larger recurrent or
transformer router, richer embeddings, multilingual data, or dedicated argument
extractors can be compared later on real usage data and actual board budgets.

## Next experiments that would change the conclusion

1. Collect consented real requests and independently annotate intent, tool name,
   arguments, missing parameters and expected results. Keep users/sessions split.
2. Add Nepali and mixed Nepali-English examples, then compare byte-level and
   subword feature choices. Current embedded data/model support ASCII only.
3. Measure real-board latency, peak stack, power and USB reconnect behavior.
4. Evaluate the selected desktop model on argument exact match, successful
   execution, answer faithfulness, multi-step completion and approval handling.
5. Expand website/search plugins only with explicit host/credential configuration
   and measurable source-grounded answering quality.

More synthetic rows alone do not settle any of those questions. The release
provides a functioning foundation and concrete evidence, while leaving those
claims unmade.
