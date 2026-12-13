# Edge router model and binary format

Version: 0.2.0. Author: Chhatramani Yadav.

## Task and computation

The input is an English/ASCII request of at most 192 bytes. The output is one of
12 intent labels with an uncalibrated softmax score and a top-two score margin.
The model never extracts arguments, generates text, retrieves facts, or executes
actions. Desktop requests outside its byte/ASCII limits continue through the
configured broader-model adapter.

The feature extractor trims outer whitespace, lowercases ASCII, collapses
whitespace, and adds space boundaries. It hashes character trigrams and
alphanumeric words into 512 buckets using FNV-1a with separate namespace seeds.
Character counts are capped at 3; word events add 2 with a cap of 4. Features
are L2-normalized. Collisions are intentional; there is no learned vocabulary.
Both training and inference call `edge_router_core::featurize`.

For input vector `x`, inference computes:

```text
h = ReLU(W1 x + b1)
z = W2 h + b2
p = softmax(z)
```

Shapes are `W1[48,512]`, `b1[48]`, `W2[12,48]`, and `b2[12]`. There are
24,576 + 48 + 576 + 12 = **25,212 parameters**. Matrix weights are row-major.
The custom Rust trainer implements the forward pass, cross-entropy derivative,
backpropagation, AdamW updates, validation selection, and evaluation on CPU.

## INT8 deployment file

`models/router-int8.bin` contains exactly **25,648 bytes**, all multibyte values
little-endian. It is a custom Rust format, not GGUF, ONNX or SafeTensors.
It cannot be loaded by `transformers.AutoModel` or flashed as boot firmware.

| Byte offset | Length | Meaning |
|---:|---:|---|
| 0 | 8 | ASCII magic `EDGRTR02` |
| 8 | 2 | Feature count `512`, unsigned 16-bit |
| 10 | 2 | Hidden size `48`, unsigned 16-bit |
| 12 | 2 | Class count `12`, unsigned 16-bit |
| 14 | 2 | Format version `2`, unsigned 16-bit |
| 16 | 24,576 | W1 signed INT8 weights |
| 24,592 | 576 | W2 signed INT8 weights |
| 25,168 | 240 | 48 W1 + 12 W2 row scales, FP32 |
| 25,408 | 240 | 48 hidden + 12 output biases, FP32 |

Each weight row has `scale = max(abs(row))/127`, with a scale of 1 for an
all-zero row. Quantization rounds `weight/scale` and clips it to [-127,127].
The evaluator sums signed INT8 weight values times FP32 activations, then applies
the row scale and FP32 bias. This saves weight storage; it is **not integer-only
inference** or an ESP SIMD-optimized kernel.

The parser checks exact size, header dimensions/version, positive finite scales,
and finite biases. It borrows the byte slice without allocation. Release SHA-256
checksums supply file integrity checking outside the parser.

## FP32 training checkpoint

`models/router-f32.bin` contains 16 header bytes with magic `EDGRTF02`, the same
dimensions/version fields, then 25,212 little-endian FP32 values in the order
W1, W2, b1, b2. Its size is **100,864 bytes**. The trainer saves the selected
validation checkpoint. Optimizer moment buffers are not included, so this file
is a weight checkpoint rather than a resumable optimizer state.

## Memory and API

`Workspace` contains 512 feature floats, 48 hidden floats and 12 logit floats:
**2,288 bytes**. Feature extraction also has a bounded local normalization
buffer; nested function frames, firmware I/O and interrupts add stack usage.
The ELF measurements therefore supplement rather than replace this workspace
number. No heap allocator, standard library, unsafe Rust, KV cache, or dynamic
token buffer is used by `router-core`.

```rust
use edge_router_core::{Model, Workspace, LABELS};

fn classify(bytes: &[u8], text: &str) {
    let model = Model::from_bytes(bytes).expect("valid router file");
    let mut workspace = Workspace::new();
    let prediction = model.classify(text, &mut workspace).expect("supported text");
    let label = LABELS[prediction.class_id];
    // Display or use the label as a non-authoritative suggestion.
    // Validate tool names, arguments and approvals separately.
    let _ = (label, prediction.confidence, prediction.margin);
}
```

The softmax implementation uses range reduction and a small polynomial for
nonpositive exponentials. Unit tests compare it to the host standard-library
implementation. Gradient tests independently compare analytical derivatives to
finite differences. Exported-model evaluation uses the actual `router-core`
parser and inference path.

## Reproducibility and scope

Training seed: 20261213. Batch size: 256. Epochs: 24. Initial learning rate:
0.003, linearly reduced by the documented trainer schedule. Adam coefficients:
0.9 and 0.999; epsilon 1e-8; decoupled weight decay 0.0001 on matrices.
Checkpoint selection uses validation cross entropy only. Test/OOD/challenge
prompts do not influence training or checkpoint selection.

Two complete runs with the same training TSVs produced identical quantized
model bytes in this environment. Cross-platform floating-point summation or
compiler differences may affect bitwise reproducibility; task metrics should
also be compared. Input TSV hashes and every evaluation prediction are retained
in `runs/`. The model's high scores on regular synthetic templates do not make
it a reliable semantic parser, particularly for negation or unfamiliar wording.
