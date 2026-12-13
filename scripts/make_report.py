#!/usr/bin/env python3
"""Render measured release metrics; requires matplotlib only for the figure."""
from pathlib import Path
import csv
import json

ROOT = Path(__file__).resolve().parent.parent
metrics = json.loads((ROOT / "runs/metrics.json").read_text())
firmware = json.loads((ROOT / "firmware/artifacts/build-manifest.json").read_text())
benchmark = json.loads((ROOT / "runs/host-benchmark.json").read_text())
stats = json.loads((ROOT / "data/stats.json").read_text())

def percentage(value):
    return f"{value * 100:.2f}%"

lines = ["# Evaluation and release verification", "", "Author: Chhatramani Yadav. Version 0.2.0. Date: 13 December 2026.", "",
"## What was trained", "",
"The newly trained model is a 25,212-parameter English intent classifier, with a 512-feature hashed input, 48-unit ReLU hidden layer and 12 output labels. It does not generate answers or tool arguments. The desktop uses a separately configured broader language model for those tasks. Training, backpropagation and evaluation are implemented in Rust.", "",
f"Training used {metrics['training_examples']:,} examples, batch size {metrics['batch_size']}, AdamW, seed {metrics['seed']}, and {metrics['epochs']} epochs. Checkpoint selection used the lowest validation cross entropy; epoch {metrics['selected_epoch']} was selected. Final training wall-clock time was {metrics['training_seconds']:.3f} seconds on this execution host. That is a host training observation, not an ESP32 training or speed claim.", "",
"The first run's final train-evaluation read overlapped a dataset export rewrite. Its weights were valid, but its train-evaluation denominator was incomplete. That report was replaced by a complete rerun after the dataset was stable. Both full training runs produced identical INT8 weight bytes; the published metrics have all 84,000 training rows. Subsequent dialogue-envelope normalization preserved every TSV byte, checked by SHA-256.", "",
"## Classification results", "", "| Split | Records | FP32 accuracy | INT8 accuracy | Nearest-centroid baseline | Quantization prediction changes |", "|---|---:|---:|---:|---:|---:|"]
for split in ["train", "validation", "test", "ood", "challenge"]:
    row = metrics["evaluations"][split]
    baseline = metrics["nearest_centroid_baseline"][split]
    lines.append(f"| {split} | {row['count']:,} | {percentage(row['float32_accuracy'])} | {percentage(row['int8_accuracy'])} | {percentage(baseline['accuracy'])} | {row['quantization_prediction_changes']} |")
lines += ["", "The baseline averages the same feature vectors by training label and predicts the nearest normalized centroid. No baseline or neural model is fitted on the evaluation sets. The ordinary test holds out entity combinations while sharing regular sentence families. OOD holds out complete sentence families but reuses familiar entities. The challenge contains 120 separately AI-authored prompts and is not an independently human-annotated benchmark.", "",
"![Intent accuracy across three evaluations](evaluation.png)", "",
"### Confidence and difficult categories", "",
"Softmax confidence is uncalibrated. At a 0.9 cutoff:", "", "| Split | Accepted | Coverage | Accuracy among accepted |", "|---|---:|---:|---:|"]
for split in ["test", "ood", "challenge"]:
    row = metrics["evaluations"][split]["thresholds"][1]
    lines.append(f"| {split} | {row['accepted']:,} | {percentage(row['coverage'])} | {percentage(row['accepted_accuracy'])} |")
lines += ["", "Filtering by confidence leaves some highly confident mistakes. The classifier therefore never authorizes an action. The challenge watch-check category scored 4/10; template-holdout watch-add accuracy was 71.5%. These weaknesses matter more for deployment than the regular synthetic test's 100% result.", "",
"Representative challenge errors (retained, not corrected by training on the challenge):", "", "| Request | Expected | Predicted | Score |", "|---|---|---|---:|"]
chosen = ["Look up dataset fixture-ember/exports without adding a watch.",
          "Did any of the datasets I already follow change?",
          "Replace the contents of projects/glade/images/notes.md.", "Open that file."]
with (ROOT / "runs/challenge-predictions.tsv").open() as handle:
    for row in csv.DictReader(handle, delimiter="\t"):
        if row["user_text"] in chosen:
            lines.append(f"| {row['user_text']} | `{row['expected']}` | `{row['predicted']}` | {float(row['confidence']):.4f} |")
lines += ["", "Full confusion matrices, per-class accuracy, calibration diagnostics and every prediction are in `runs/metrics.json` and the `*-predictions.tsv` files. Data size and repeated templates constrain the conclusions; this is not evidence of general question answering or production-grade intent understanding.", "",
"## Size, memory, and hardware evidence", "", "| Measurement | Value | Evidence boundary |", "|---|---:|---|",
f"| INT8 model file | {metrics['int8_file_bytes']:,} bytes | Actual serialized file |",
f"| FP32 weights file | {metrics['float32_file_bytes']:,} bytes | Actual serialized file |",
f"| Fixed inference workspace | {metrics['workspace_bytes']:,} bytes | Rust type size; not whole runtime RAM |",
f"| Host classification average | {benchmark['host_microseconds_per_classification']:.2f} microseconds | {benchmark['iterations']:,} repetitions of one prompt on x86-64 |",
f"| ESP32-S3 app image | {firmware['artifacts']['esp32s3-router-app.bin']['bytes']:,} bytes | Linked and image-validated |",
f"| ESP32-S3 merged image | {firmware['artifacts']['esp32s3-router-merged.bin']['bytes']:,} bytes | Bootloader + table + app + layout |",
"| Static internal RAM sections | 7,728 bytes | 6,260 IRAM code/vectors + 1,468 DRAM data/BSS |",
"| Compiled main stack frame | 2,688 bytes | Includes workspace/input state; nested calls/interrupts add usage |", "",
"The core also cross-compiles as a library for `aarch64-linux-android` and `riscv32imc-unknown-none-elf`. Those builds are portability checks, not Android APKs or C3 firmware. The S3 release is a complete linked application. esptool independently verified bootloader/application checksums and validation hashes; exact embedded model bytes, the `0x8000` partition table and `0x10000` app placement were checked.", "",
"No physical ESP32 was attached, flashed or run. Board inference latency, power, stack high-water mark, USB reliability and boot behavior remain unmeasured. The linker-reserved stack region is available address space, not observed RAM consumption. See the firmware guide and build manifest for the exact reference board/flash assumptions.", "",
"## Desktop and dataset integration", "",
"The Rust desktop tests exercise real localhost HTTP for both native Ollama and compatible-chat tool loops using controlled mock model responses. Those checks validate message protocol and execution behavior, not a model's reasoning. Workspace traversal/symlink exclusions, argument schemas, one-use POST approval, persistent watches, malformed metadata isolation and search truncation reporting have regression coverage.", "",
"Public network reads were separately exercised against Hugging Face dataset metadata, the GitHub repository API and an actual documentation webpage. Private access to the newly published dataset, baseline persistence and suppression of duplicate update events passed. A deliberately seeded prior local SHA also produced a persisted changed event against the actual live revision; no remote dataset was mutated for that test. In this execution environment an explicitly configured trusted HTTPS proxy and native TLS roots were needed. The default direct network path retains host allowlists and private-address rejection. Authentication values are excluded from all reports. Evidence: `runs/private-dataset-and-website-smoke.json`.", "",
"All 120,120 dataset episodes passed fixture/schema checks and compressed-file readback. `datasets` 5.2.0 loaded all five JSONL splits without a custom Features schema, and all 98,107 decoded tool results were checked against replay messages. Flexible top-level arguments and result objects are canonical JSON strings for stable Arrow loading. These are deterministic fixture executions, not 98,107 live network calls. Full evidence: `data/datasets_load_check.json`.", "",
"The UI's JavaScript syntax and actual approval-state handler were tested. Browser layout/rendering was not visually verified because a usable headless browser was unavailable. Native Windows/macOS applications, Android packaging, notifications outside the app, Wi-Fi firmware and physical board behavior are not validated in this release.", "",
"## Real broader-model smoke tests", "",
"These small, deliberately retained observations are integration diagnostics, not a general benchmark or proof that the app answers every question. Separately pretrained backend weights are not included in the new router model or claimed as our training output.", ""]
for path in sorted((ROOT / "runs").glob("live-model-smoke-*.json")):
    report = json.loads(path.read_text())
    lines += [f"### {path.name}", "", f"Backend: {report.get('backend', report.get('model', 'See raw report'))}.", "",
              "| Case | Successful tools observed | Model answer returned | Seconds |", "|---|---|---|---:|"]
    for case in report.get("cases", []):
        lines.append(f"| {case.get('name', '?')} | {', '.join(case.get('successful_tools', [])) or 'none'} | {case.get('nonempty_model_answer', False)} | {case.get('seconds', 0):.2f} |")
    lines += ["", "A tool name appearing is not by itself a success: requested arguments, returned facts and final answers must also match. Consult the raw report and its assessment for semantic outcomes, attempted/skipped cases, and any changed generation limit.", ""]
assessment_path = ROOT / "runs/live-model-quality-assessment.json"
if assessment_path.exists():
    assessment = json.loads(assessment_path.read_text())
    lines += ["### Manual assessment of the 4B checks", "", "| Case | Outcome | Evidence |", "|---|---|---|"]
    for outcome in assessment["outcomes"]:
        lines.append(f"| {outcome['case']} | {outcome['outcome']} | {outcome['evidence']} |")
    lines += ["", assessment["conclusion"], "", "Full assessment: `runs/live-model-quality-assessment.md`. The tested desktop request timeout is now configurable from 1 to 600 seconds, with a 120-second default. This does not change backend speed or guarantee completion.", ""]
lines += ["The 0.6B run failed important semantic checks: it dropped `/4` from the requested calculation, refused to use a workspace read tool, misspelled a dataset owner, called SRAM nonvolatile, and claimed file content after merely listing it. Its GitHub description answer was consistent with the fetched result. These failures justify keeping the runtime independent of the tiny model and evaluating a more capable desktop backend.", "",
"## Reproduce and interpret", "",
"`scripts/generate_dataset.py` rebuilds original data; `router-train` fits and evaluates the intent model; `firmware/build.sh` rebuilds images with the pinned ESP toolchain; `desktop/tests/` covers the app; and `scripts/live_model_smoke.py` can exercise an independently installed compatible backend. Exact commands are in the root and component READMEs.", "",
"The practical release outcome is a functioning local tool runtime plus a very small embedded router. Real-user language coverage, exact argument quality, answer faithfulness and actual board behavior require further evaluation. These limitations are retained in the model and dataset cards rather than hidden by the synthetic test accuracy.", ""]
(ROOT / "docs/EVALUATION.md").write_text("\n".join(lines))

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig, ax = plt.subplots(figsize=(9.8, 5.5), dpi=180)
    splits = ["test", "ood", "challenge"]
    x = np.arange(3)
    width = 0.23
    bars = [
        ("Nearest centroid", [metrics["nearest_centroid_baseline"][s]["accuracy"]*100 for s in splits], "#a4b6c5"),
        ("FP32 router", [metrics["evaluations"][s]["float32_accuracy"]*100 for s in splits], "#5178a8"),
        ("INT8 router", [metrics["evaluations"][s]["int8_accuracy"]*100 for s in splits], "#157c78"),
    ]
    for i, (label, values, color) in enumerate(bars):
        drawn = ax.bar(x+(i-1)*width, values, width=width, label=label, color=color)
        ax.bar_label(drawn, labels=[f"{v:.1f}" for v in values], fontsize=9, padding=3)
    ax.set_ylim(0, 112)
    ax.set_yticks([0,20,40,60,80,100])
    ax.set_ylabel("Intent accuracy (%)")
    ax.set_xticks(x, ["Held-out entities\nn = 12,000", "Withheld templates\nn = 12,000", "AI-authored challenge\nn = 120"])
    fig.suptitle("Tiny Rust router: measured intent classification", x=0.09, y=0.97, ha="left", fontsize=16, fontweight="bold")
    ax.spines[["top","right"]].set_visible(False)
    ax.yaxis.grid(True, alpha=0.16)
    ax.set_axisbelow(True)
    ax.legend(loc="lower left", frameon=False, ncol=3, bbox_to_anchor=(0,1.02), fontsize=10)
    fig.text(0.09,0.02,"Synthetic application-specific tests. No claim of general QA or physical ESP32 performance.",fontsize=9,color="#475569")
    fig.subplots_adjust(left=0.09,right=0.98,bottom=0.19,top=0.81)
    fig.savefig(ROOT / "docs/evaluation.png")
    fig.savefig(ROOT / "docs/evaluation.pdf")
    plt.close(fig)
except ImportError:
    print("Markdown report written; install matplotlib for the figure.")
print("Wrote docs/EVALUATION.md")
