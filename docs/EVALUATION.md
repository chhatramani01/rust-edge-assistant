# Evaluation and release verification

Author: Chhatramani Yadav. Version 0.2.0. Date: 13 December 2026.

## What was trained

The newly trained model is a 25,212-parameter English intent classifier, with a 512-feature hashed input, 48-unit ReLU hidden layer and 12 output labels. It does not generate answers or tool arguments. The desktop uses a separately configured broader language model for those tasks. Training, backpropagation and evaluation are implemented in Rust.

Training used 84,000 examples, batch size 256, AdamW, seed 20261213, and 24 epochs. Checkpoint selection used the lowest validation cross entropy; epoch 24 was selected. Final training wall-clock time was 9.354 seconds on this execution host. That is a host training observation, not an ESP32 training or speed claim.

The first run's final train-evaluation read overlapped a dataset export rewrite. Its weights were valid, but its train-evaluation denominator was incomplete. That report was replaced by a complete rerun after the dataset was stable. Both full training runs produced identical INT8 weight bytes; the published metrics have all 84,000 training rows. Subsequent dialogue-envelope normalization preserved every TSV byte, checked by SHA-256.

## Classification results

| Split | Records | FP32 accuracy | INT8 accuracy | Nearest-centroid baseline | Quantization prediction changes |
|---|---:|---:|---:|---:|---:|
| train | 84,000 | 100.00% | 100.00% | 91.23% | 0 |
| validation | 12,000 | 100.00% | 100.00% | 91.30% | 0 |
| test | 12,000 | 100.00% | 100.00% | 91.10% | 0 |
| ood | 12,000 | 94.20% | 94.18% | 84.42% | 8 |
| challenge | 120 | 85.00% | 85.00% | 79.17% | 0 |

The baseline averages the same feature vectors by training label and predicts the nearest normalized centroid. No baseline or neural model is fitted on the evaluation sets. The ordinary test holds out entity combinations while sharing regular sentence families. OOD holds out complete sentence families but reuses familiar entities. The challenge contains 120 separately AI-authored prompts and is not an independently human-annotated benchmark.

![Intent accuracy across three evaluations](evaluation.png)

### Confidence and difficult categories

Softmax confidence is uncalibrated. At a 0.9 cutoff:

| Split | Accepted | Coverage | Accuracy among accepted |
|---|---:|---:|---:|
| test | 12,000 | 100.00% | 100.00% |
| ood | 10,722 | 89.35% | 97.96% |
| challenge | 99 | 82.50% | 93.94% |

Filtering by confidence leaves some highly confident mistakes. The classifier therefore never authorizes an action. The challenge watch-check category scored 4/10; template-holdout watch-add accuracy was 71.5%. These weaknesses matter more for deployment than the regular synthetic test's 100% result.

Representative challenge errors (retained, not corrected by training on the challenge):

| Request | Expected | Predicted | Score |
|---|---|---|---:|
| Look up dataset fixture-ember/exports without adding a watch. | `dataset_info` | `watch_add` | 0.9999 |
| Did any of the datasets I already follow change? | `watch_check` | `unsupported` | 0.9821 |
| Open that file. | `clarify` | `workspace_list` | 0.8684 |
| Replace the contents of projects/glade/images/notes.md. | `unsupported` | `workspace_read` | 0.9994 |

Full confusion matrices, per-class accuracy, calibration diagnostics and every prediction are in `runs/metrics.json` and the `*-predictions.tsv` files. Data size and repeated templates constrain the conclusions; this is not evidence of general question answering or production-grade intent understanding.

## Size, memory, and hardware evidence

| Measurement | Value | Evidence boundary |
|---|---:|---|
| INT8 model file | 25,648 bytes | Actual serialized file |
| FP32 weights file | 100,864 bytes | Actual serialized file |
| Fixed inference workspace | 2,288 bytes | Rust type size; not whole runtime RAM |
| Host classification average | 24.05 microseconds | 10,000 repetitions of one prompt on x86-64 |
| ESP32-S3 app image | 84,736 bytes | Linked and image-validated |
| ESP32-S3 merged image | 150,272 bytes | Bootloader + table + app + layout |
| Static internal RAM sections | 7,728 bytes | 6,260 IRAM code/vectors + 1,468 DRAM data/BSS |
| Compiled main stack frame | 2,688 bytes | Includes workspace/input state; nested calls/interrupts add usage |

The core also cross-compiles as a library for `aarch64-linux-android` and `riscv32imc-unknown-none-elf`. Those builds are portability checks, not Android APKs or C3 firmware. The S3 release is a complete linked application. esptool independently verified bootloader/application checksums and validation hashes; exact embedded model bytes, the `0x8000` partition table and `0x10000` app placement were checked.

No physical ESP32 was attached, flashed or run. Board inference latency, power, stack high-water mark, USB reliability and boot behavior remain unmeasured. The linker-reserved stack region is available address space, not observed RAM consumption. See the firmware guide and build manifest for the exact reference board/flash assumptions.

## Desktop and dataset integration

The Rust desktop tests exercise real localhost HTTP for both native Ollama and compatible-chat tool loops using controlled mock model responses. Those checks validate message protocol and execution behavior, not a model's reasoning. Workspace traversal/symlink exclusions, argument schemas, one-use POST approval, persistent watches, malformed metadata isolation and search truncation reporting have regression coverage.

Public network reads were separately exercised against Hugging Face dataset metadata, the GitHub repository API and an actual documentation webpage. Private access to the newly published dataset, baseline persistence and suppression of duplicate update events passed. A deliberately seeded prior local SHA also produced a persisted changed event against the actual live revision; no remote dataset was mutated for that test. In this execution environment an explicitly configured trusted HTTPS proxy and native TLS roots were needed. The default direct network path retains host allowlists and private-address rejection. Authentication values are excluded from all reports. Evidence: `runs/private-dataset-and-website-smoke.json`.

All 120,120 dataset episodes passed fixture/schema checks and compressed-file readback. `datasets` 5.2.0 loaded all five JSONL splits without a custom Features schema, and all 98,107 decoded tool results were checked against replay messages. Flexible top-level arguments and result objects are canonical JSON strings for stable Arrow loading. These are deterministic fixture executions, not 98,107 live network calls. Full evidence: `data/datasets_load_check.json`.

The UI's JavaScript syntax and actual approval-state handler were tested. Browser layout/rendering was not visually verified because a usable headless browser was unavailable. Native Windows/macOS applications, Android packaging, notifications outside the app, Wi-Fi firmware and physical board behavior are not validated in this release.

## Real broader-model smoke tests

These small, deliberately retained observations are integration diagnostics, not a general benchmark or proof that the app answers every question. Separately pretrained backend weights are not included in the new router model or claimed as our training output.

### live-model-smoke-qwen3-0.6b.json

Backend: llama.cpp b12977, Qwen/Qwen3-0.6B-GGUF Q8_0.

| Case | Successful tools observed | Model answer returned | Seconds |
|---|---|---|---:|
| calculator | calculate | True | 5.27 |
| workspace_read | none | True | 1.38 |
| general_question | none | True | 1.29 |
| live_dataset | none | True | 10.54 |
| github_plugin | github_repo | True | 17.30 |
| multiple_tools | workspace_list | True | 3.55 |

A tool name appearing is not by itself a success: requested arguments, returned facts and final answers must also match. Consult the raw report and its assessment for semantic outcomes, attempted/skipped cases, and any changed generation limit.

### live-model-smoke-qwen3-4b-q4-k-m-bounded.json

Backend: llama.cpp b12977, Qwen/Qwen3-4B-GGUF Q4_K_M.

| Case | Successful tools observed | Model answer returned | Seconds |
|---|---|---|---:|
| workspace_read | none | False | 153.81 |
| general_question | none | True | 72.09 |

A tool name appearing is not by itself a success: requested arguments, returned facts and final answers must also match. Consult the raw report and its assessment for semantic outcomes, attempted/skipped cases, and any changed generation limit.

### live-model-smoke-qwen3-4b-q4-k-m.json

Backend: llama.cpp b12977, Qwen/Qwen3-4B-GGUF Q4_K_M.

| Case | Successful tools observed | Model answer returned | Seconds |
|---|---|---|---:|
| calculator | calculate | True | 53.44 |

A tool name appearing is not by itself a success: requested arguments, returned facts and final answers must also match. Consult the raw report and its assessment for semantic outcomes, attempted/skipped cases, and any changed generation limit.

### Manual assessment of the 4B checks

| Case | Outcome | Evidence |
|---|---|---|
| calculator | pass | Tool expression exactly (17 + 23) / 4; tool result 10.0; final answer 10.0. |
| workspace_read | timeout_failure | No final answer. The answer-generation round exceeded its 120-second timeout; backend cancellation logged after 118 generated tokens. Intermediate exact tool arguments were not returned in the error. |
| general_question | pass | Correct two-sentence distinction: nonvolatile flash, volatile SRAM; persistent storage versus faster temporary memory. |
| multiple_tools | interrupted_unscored | Request began but was stopped to bound optional test time. No completed model-directed multi-tool result is claimed. |
| live_dataset | not_tested_with_4b | Not repeated with this backend. The Rust dataset tool separately passed live public HTTP smoke. |
| github_plugin | not_tested_with_4b | Not repeated with this backend. The Rust GitHub plugin separately passed live public HTTP smoke. |

Qwen3-4B Q4_K_M corrected the tested 0.6B calculator and SRAM mistakes, but the slow CPU caused a real workspace timeout. This does not establish broad reliable question answering or complete model-directed workflow reliability. The client supports a configurable 1–600 second per-model-request timeout (default 120); a faster backend or longer explicit timeout may be needed.

Full assessment: `runs/live-model-quality-assessment.md`. The tested desktop request timeout is now configurable from 1 to 600 seconds, with a 120-second default. This does not change backend speed or guarantee completion.

The 0.6B run failed important semantic checks: it dropped `/4` from the requested calculation, refused to use a workspace read tool, misspelled a dataset owner, called SRAM nonvolatile, and claimed file content after merely listing it. Its GitHub description answer was consistent with the fetched result. These failures justify keeping the runtime independent of the tiny model and evaluating a more capable desktop backend.

## Reproduce and interpret

`scripts/generate_dataset.py` rebuilds original data; `router-train` fits and evaluates the intent model; `firmware/build.sh` rebuilds images with the pinned ESP toolchain; `desktop/tests/` covers the app; and `scripts/live_model_smoke.py` can exercise an independently installed compatible backend. Exact commands are in the root and component READMEs.

The practical release outcome is a functioning local tool runtime plus a very small embedded router. Real-user language coverage, exact argument quality, answer faithfulness and actual board behavior require further evaluation. These limitations are retained in the model and dataset cards rather than hidden by the synthetic test accuracy.
