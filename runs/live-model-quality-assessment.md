# Optional 4B backend smoke assessment

This was a small integration check, not a model benchmark. The backend was the **separately pretrained** official `Qwen/Qwen3-4B-GGUF` **Q4_K_M** model, running on CPU with llama.cpp b12977, six threads, an 8,192-token context, and reasoning disabled. It is distinct from this project's trained ESP32 intent router. No paid inference API or credentials were used. The pretrained weights are outside the release project.

## Observed outcomes

| Case | Result | Evidence |
| --- | --- | --- |
| Calculator | Passed, about 53 seconds | The tool received exactly `(17 + 23) / 4`, returned `10.0`, and the answer reported `10.0`. |
| Workspace read | Failed by timeout, about 154 seconds | The result-answer generation exceeded the 120-second per-model-request limit after about 118 tokens. No final answer or intermediate tool trace was returned by the API error. Exact arguments are therefore unscored. |
| Flash versus SRAM | Passed, about 72 seconds | The model correctly described flash as nonvolatile and SRAM as volatile, in two sentences. It also correctly distinguished persistent storage from faster temporary access. |
| Multiple tools | Interrupted, unscored | The optional run was stopped after general QA to bound test time. A completed model-directed list/read workflow is not claimed. |
| Live dataset and GitHub plugin | Not tested with the 4B backend | The tools separately passed live public HTTP checks. Those checks do not establish this backend's argument-selection quality. |

The initial calculator attempt used a 512-token generation cap and the former 60-second timeout. The bounded follow-up used a 128-token cap and a 120-second timeout. All attempts and failures were preserved. Sampling was temperature 0.7, top-p 0.8, top-k 20, presence penalty 1.5, and seed 20261213.

The observed generation rate was approximately 1–1.4 tokens per second on this execution host. The desktop now accepts `provider.timeout_seconds` from 1 through 600; omitted values default to 120. The field preserves compatibility with older configuration files. All 13 Rust tests passed again and the release binary was rebuilt. A faster model host or an explicitly longer timeout may be necessary for longer responses.

The 4B model corrected the calculator and SRAM mistakes observed in the preserved 0.6B smoke, but the workspace timeout is a material runtime failure. These few examples do not establish reliable answers to arbitrary questions. The 0.6B failures remain in their original report.

## Provenance

- Model source: https://huggingface.co/Qwen/Qwen3-4B-GGUF
- Revision: `bc640142c66e1fdd12af0bd68f40445458f3869b`
- File: `Qwen3-4B-Q4_K_M.gguf`, 2,497,280,256 bytes
- Verified SHA-256: `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5`
- First attempt: `live-model-smoke-qwen3-4b-q4-k-m.json`
- Bounded follow-up: `live-model-smoke-qwen3-4b-q4-k-m-bounded.json`
- Timeout evidence: `live-model-smoke-qwen3-4b-q4-k-m-bounded-server.log`
- Structured assessment: `live-model-quality-assessment.json`
