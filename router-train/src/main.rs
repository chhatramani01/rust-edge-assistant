//! Full forward/backward/Adam training in Rust; no Python ML framework.
use edge_router_core::{self as core, CLASSES, FEATURES, HIDDEN, LABELS};
use serde_json::{json, Value};
use std::{
    env, fs,
    io::{self, Write},
    path::{Path, PathBuf},
    time::Instant,
};
const W1: usize = FEATURES * HIDDEN;
const W2: usize = HIDDEN * CLASSES;
const B1: usize = W1 + W2;
const B2: usize = B1 + HIDDEN;
const N: usize = B2 + CLASSES;

#[derive(Clone)]
struct Example {
    x: Vec<(usize, f32)>,
    y: usize,
    text: String,
}
#[derive(Clone)]
struct Network {
    p: Vec<f32>,
}
struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        let mut x = self.0;
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        self.0 = x;
        x
    }
    fn uniform(&mut self) -> f32 {
        (self.next() >> 40) as f32 / 16_777_216.0
    }
    fn shuffle(&mut self, items: &mut [usize]) {
        for i in (1..items.len()).rev() {
            items.swap(i, self.next() as usize % (i + 1));
        }
    }
}
impl Network {
    fn new(rng: &mut Rng) -> Self {
        let mut p = vec![0.0; N];
        for v in &mut p[..W1] {
            *v = (rng.uniform() * 2.0 - 1.0) * (6.0 / FEATURES as f32).sqrt();
        }
        for v in &mut p[W1..B1] {
            *v = (rng.uniform() * 2.0 - 1.0) * (6.0 / HIDDEN as f32).sqrt();
        }
        p[B1..B2].fill(0.01);
        Self { p }
    }
    fn forward(&self, x: &[(usize, f32)], h: &mut [f32; HIDDEN], logits: &mut [f32; CLASSES]) {
        for (row, value) in h.iter_mut().enumerate() {
            let weights = &self.p[row * FEATURES..(row + 1) * FEATURES];
            let mut sum = self.p[B1 + row];
            for &(column, feature) in x {
                sum += weights[column] * feature;
            }
            *value = sum.max(0.0);
        }
        for (row, value) in logits.iter_mut().enumerate() {
            let weights = &self.p[W1 + row * HIDDEN..W1 + (row + 1) * HIDDEN];
            let mut sum = self.p[B2 + row];
            for (w, activation) in weights.iter().zip(h.iter()) {
                sum += w * activation;
            }
            *value = sum;
        }
    }
    fn gradient(&self, ex: &Example, grad: &mut [f32]) -> f32 {
        let mut h = [0.0; HIDDEN];
        let mut logits = [0.0; CLASSES];
        self.forward(&ex.x, &mut h, &mut logits);
        let probs = softmax(&logits);
        let loss = -probs[ex.y].max(1e-30).ln();
        let mut delta = probs;
        delta[ex.y] -= 1.0;
        let mut dh = [0.0; HIDDEN];
        for row in 0..CLASSES {
            grad[B2 + row] += delta[row];
            for col in 0..HIDDEN {
                grad[W1 + row * HIDDEN + col] += delta[row] * h[col];
                dh[col] += self.p[W1 + row * HIDDEN + col] * delta[row];
            }
        }
        for row in 0..HIDDEN {
            if h[row] <= 0.0 {
                continue;
            }
            grad[B1 + row] += dh[row];
            let weights = &mut grad[row * FEATURES..(row + 1) * FEATURES];
            for &(col, feature) in &ex.x {
                weights[col] += dh[row] * feature;
            }
        }
        loss
    }
    fn quantized(&self) -> Vec<u8> {
        let mut bytes = vec![0u8; core::MODEL_BYTES];
        bytes[..8].copy_from_slice(b"EDGRTR02");
        header_dimensions(&mut bytes);
        let mut scales = Vec::new();
        for (start, columns, rows) in [(0, FEATURES, HIDDEN), (W1, HIDDEN, CLASSES)] {
            for row in 0..rows {
                let offset = start + row * columns;
                let weights = &self.p[offset..offset + columns];
                let max = weights.iter().map(|w| w.abs()).fold(0.0f32, f32::max);
                let scale = if max > 0.0 { max / 127.0 } else { 1.0 };
                for (i, weight) in weights.iter().enumerate() {
                    bytes[16 + offset + i] =
                        (weight / scale).round().clamp(-127.0, 127.0) as i8 as u8;
                }
                scales.push(scale);
            }
        }
        for (i, value) in scales.iter().chain(self.p[B1..].iter()).enumerate() {
            let offset = 16 + W1 + W2 + i * 4;
            bytes[offset..offset + 4].copy_from_slice(&value.to_le_bytes());
        }
        bytes
    }
    fn float_bytes(&self) -> Vec<u8> {
        let mut bytes = vec![0u8; 16];
        bytes[..8].copy_from_slice(b"EDGRTF02");
        header_dimensions(&mut bytes);
        for value in &self.p {
            bytes.extend_from_slice(&value.to_le_bytes());
        }
        bytes
    }
}
fn header_dimensions(bytes: &mut [u8]) {
    for (i, value) in [FEATURES as u16, HIDDEN as u16, CLASSES as u16, 2u16]
        .iter()
        .enumerate()
    {
        bytes[8 + 2 * i..10 + 2 * i].copy_from_slice(&value.to_le_bytes());
    }
}
fn softmax(logits: &[f32; CLASSES]) -> [f32; CLASSES] {
    let max = logits.iter().copied().fold(f32::NEG_INFINITY, f32::max);
    let mut probs = [0.0; CLASSES];
    let mut sum = 0.0;
    for i in 0..CLASSES {
        probs[i] = (logits[i] - max).exp();
        sum += probs[i];
    }
    for p in &mut probs {
        *p /= sum;
    }
    probs
}
fn load(path: &Path) -> Vec<Example> {
    let input =
        fs::read_to_string(path).unwrap_or_else(|e| panic!("Cannot read {}: {e}", path.display()));
    input
        .lines()
        .filter(|line| !line.is_empty())
        .map(|line| {
            let (label, text) = line.split_once('\t').expect("TSV needs label<TAB>text");
            let y = label.parse::<usize>().unwrap_or_else(|_| {
                LABELS
                    .iter()
                    .position(|name| *name == label)
                    .expect("unknown label")
            });
            assert!(y < CLASSES);
            let mut dense = [0.0; FEATURES];
            core::featurize(text, &mut dense).expect("invalid training input");
            let x = dense
                .iter()
                .enumerate()
                .filter_map(|(i, &v)| if v != 0.0 { Some((i, v)) } else { None })
                .collect();
            Example {
                x,
                y,
                text: text.to_owned(),
            }
        })
        .collect()
}

#[derive(Default)]
struct Scores {
    count: usize,
    correct: usize,
    loss: f64,
}
fn quick_eval(network: &Network, examples: &[Example]) -> Scores {
    let mut scores = Scores::default();
    for ex in examples {
        let mut h = [0.0; HIDDEN];
        let mut logits = [0.0; CLASSES];
        network.forward(&ex.x, &mut h, &mut logits);
        let probs = softmax(&logits);
        let pred = core::prediction_from_logits(&logits);
        scores.count += 1;
        scores.correct += usize::from(pred.class_id == ex.y);
        scores.loss -= probs[ex.y].max(1e-30).ln() as f64;
    }
    scores
}
fn full_eval(network: &Network, quant: &[u8], examples: &[Example], path: &Path) -> Value {
    let model = core::Model::from_bytes(quant).unwrap();
    let mut work = core::Workspace::new();
    let mut confusion = [[0u32; CLASSES]; CLASSES];
    let mut float_correct = 0;
    let mut int8_correct = 0;
    let mut disagreements = 0;
    let mut accepted = [0usize; 2];
    let mut accepted_correct = [0usize; 2];
    let mut bins_n = [0usize; 10];
    let mut bins_correct = [0usize; 10];
    let mut bins_conf = [0.0f64; 10];
    let mut float_loss = 0.0;
    let mut output = fs::File::create(path).unwrap();
    writeln!(
        output,
        "expected\tpredicted\tconfidence\tmargin\tfloat_predicted\tuser_text"
    )
    .unwrap();
    for ex in examples {
        let mut h = [0.0; HIDDEN];
        let mut logits = [0.0; CLASSES];
        network.forward(&ex.x, &mut h, &mut logits);
        let fp = core::prediction_from_logits(&logits);
        float_loss -= softmax(&logits)[ex.y].max(1e-30).ln() as f64;
        let p = model.classify(&ex.text, &mut work).unwrap();
        let correct = p.class_id == ex.y;
        int8_correct += usize::from(correct);
        float_correct += usize::from(fp.class_id == ex.y);
        disagreements += usize::from(p.class_id != fp.class_id);
        confusion[ex.y][p.class_id] += 1;
        for (i, cutoff) in [0.8, 0.9].iter().enumerate() {
            if p.confidence >= *cutoff {
                accepted[i] += 1;
                accepted_correct[i] += usize::from(correct);
            }
        }
        let bin = ((p.confidence * 10.0) as usize).min(9);
        bins_n[bin] += 1;
        bins_conf[bin] += p.confidence as f64;
        bins_correct[bin] += usize::from(correct);
        writeln!(
            output,
            "{}\t{}\t{:.6}\t{:.6}\t{}\t{}",
            LABELS[ex.y], LABELS[p.class_id], p.confidence, p.margin, LABELS[fp.class_id], ex.text
        )
        .unwrap();
    }
    let count = examples.len();
    let mut ece = 0.0;
    for i in 0..10 {
        if bins_n[i] > 0 {
            ece += (bins_conf[i] - bins_correct[i] as f64).abs() / count as f64;
        }
    }
    let per_class: Vec<Value> = (0..CLASSES).map(|c| {
        let total: u32 = confusion[c].iter().sum();
        json!({"label":LABELS[c],"count":total,"correct":confusion[c][c],"accuracy":confusion[c][c] as f64/total.max(1) as f64})
    }).collect();
    json!({"count":count,"float32_correct":float_correct,"int8_correct":int8_correct,
      "float32_accuracy":float_correct as f64/count as f64,"int8_accuracy":int8_correct as f64/count as f64,
      "float32_cross_entropy":float_loss/count as f64,"quantization_prediction_changes":disagreements,
      "uncalibrated_softmax_ece_10_bins":ece,"per_class":per_class,"confusion_matrix":confusion,
      "thresholds":[{"threshold":0.8,"accepted":accepted[0],"accepted_correct":accepted_correct[0],"coverage":accepted[0] as f64/count as f64,"accepted_accuracy":accepted_correct[0] as f64/accepted[0].max(1) as f64},
      {"threshold":0.9,"accepted":accepted[1],"accepted_correct":accepted_correct[1],"coverage":accepted[1] as f64/count as f64,"accepted_accuracy":accepted_correct[1] as f64/accepted[1].max(1) as f64}]})
}
fn centroids(train: &[Example]) -> Vec<Vec<f32>> {
    let mut centers = vec![vec![0.0; FEATURES]; CLASSES];
    for ex in train {
        for &(i, v) in &ex.x {
            centers[ex.y][i] += v;
        }
    }
    for row in &mut centers {
        let norm = row.iter().map(|v| v * v).sum::<f32>().sqrt().max(1e-10);
        for v in row {
            *v /= norm;
        }
    }
    centers
}
fn baseline(centers: &[Vec<f32>], rows: &[Example]) -> Value {
    let correct = rows
        .iter()
        .filter(|ex| {
            let scores: Vec<f32> = centers
                .iter()
                .map(|center| ex.x.iter().map(|&(i, v)| center[i] * v).sum())
                .collect();
            let best = (0..CLASSES)
                .max_by(|a, b| scores[*a].total_cmp(&scores[*b]))
                .unwrap();
            best == ex.y
        })
        .count();
    json!({"correct":correct,"count":rows.len(),"accuracy":correct as f64/rows.len() as f64})
}
fn option(args: &[String], name: &str, default: &str) -> String {
    args.windows(2)
        .find(|a| a[0] == name)
        .map(|a| a[1].clone())
        .unwrap_or_else(|| default.to_owned())
}
fn train(args: &[String]) {
    let data = PathBuf::from(option(args, "--data", "data"));
    let output = PathBuf::from(option(args, "--out", "models"));
    let runs = PathBuf::from(option(args, "--runs", "runs"));
    let epochs: usize = option(args, "--epochs", "24").parse().unwrap();
    let seed: u64 = option(args, "--seed", "20261213").parse().unwrap();
    fs::create_dir_all(&output).unwrap();
    fs::create_dir_all(&runs).unwrap();
    let train = load(&data.join("train.tsv"));
    let validation = load(&data.join("validation.tsv"));
    let mut rng = Rng(seed);
    let mut network = Network::new(&mut rng);
    let mut best = network.clone();
    let mut m = vec![0.0f32; N];
    let mut v = vec![0.0f32; N];
    let mut grad = vec![0.0f32; N];
    let mut order: Vec<usize> = (0..train.len()).collect();
    let mut step = 0;
    let mut best_loss = f64::INFINITY;
    let mut best_epoch = 0;
    let started = Instant::now();
    let mut history = Vec::<Value>::new();
    let batch_size = 256;
    println!(
        "Training {N} parameters on {} rows, {} validation; {} epochs",
        train.len(),
        validation.len(),
        epochs
    );
    for epoch in 1..=epochs {
        let epoch_start = Instant::now();
        rng.shuffle(&mut order);
        let mut total_loss = 0.0f64;
        // Decay by elapsed epoch; validation selects checkpoint, never test/OOD/challenge.
        let lr = 0.003 * (0.2 + 0.8 * (1.0 - (epoch - 1) as f32 / epochs as f32));
        for batch in order.chunks(batch_size) {
            grad.fill(0.0);
            for &index in batch {
                total_loss += network.gradient(&train[index], &mut grad) as f64;
            }
            step += 1;
            let bc1 = 1.0 - 0.9f32.powi(step);
            let bc2 = 1.0 - 0.999f32.powi(step);
            for i in 0..N {
                let g = grad[i] / batch.len() as f32;
                m[i] = 0.9 * m[i] + 0.1 * g;
                v[i] = 0.999 * v[i] + 0.001 * g * g;
                let decay = if i < B1 { 0.0001 * network.p[i] } else { 0.0 };
                network.p[i] -= lr * (m[i] / bc1 / ((v[i] / bc2).sqrt() + 1e-8) + decay);
            }
        }
        let val = quick_eval(&network, &validation);
        let loss = val.loss / val.count as f64;
        if loss < best_loss {
            best_loss = loss;
            best_epoch = epoch;
            best = network.clone();
        }
        let seconds = epoch_start.elapsed().as_secs_f64();
        println!("epoch {epoch:02} train_loss {:.5} val_loss {loss:.5} val_acc {:.4} elapsed {seconds:.2}s",total_loss/train.len() as f64,val.correct as f64/val.count as f64);
        io::stdout().flush().unwrap();
        history.push(json!({"epoch":epoch,"learning_rate":lr,"train_loss":total_loss/train.len() as f64,"validation_loss":loss,"validation_accuracy":val.correct as f64/val.count as f64,"seconds":seconds}));
        // Persist recovery checkpoints during the run.
        fs::write(output.join("router-f32.bin"), best.float_bytes()).unwrap();
    }
    let training_seconds = started.elapsed().as_secs_f64();
    let quant = best.quantized();
    fs::write(output.join("router-int8.bin"), &quant).unwrap();
    fs::write(output.join("router-f32.bin"), best.float_bytes()).unwrap();
    let center = centroids(&train);
    let mut evaluations = serde_json::Map::new();
    let mut baselines = serde_json::Map::new();
    for split in ["train", "validation", "test", "ood", "challenge"] {
        let rows = load(&data.join(format!("{split}.tsv")));
        let metrics = full_eval(
            &best,
            &quant,
            &rows,
            &runs.join(format!("{split}-predictions.tsv")),
        );
        println!(
            "{split}: int8 accuracy {:.4}, float {:.4}",
            metrics["int8_accuracy"].as_f64().unwrap(),
            metrics["float32_accuracy"].as_f64().unwrap()
        );
        evaluations.insert(split.to_owned(), metrics);
        baselines.insert(split.to_owned(), baseline(&center, &rows));
    }
    let metrics = json!({"version":"0.2.0","seed":seed,"epochs":epochs,"selected_epoch":best_epoch,
      "selection":"lowest validation cross entropy","training_examples":train.len(),"training_seconds":training_seconds,
      "parameters":N,"int8_file_bytes":quant.len(),"float32_file_bytes":best.float_bytes().len(),
      "workspace_bytes":std::mem::size_of::<core::Workspace>(),"optimizer":"AdamW","batch_size":batch_size,"weight_decay":0.0001,
      "architecture":{"features":FEATURES,"hidden":HIDDEN,"classes":CLASSES,"activation":"ReLU","feature_extractor":"FNV1a word + character trigram capped counts, L2 normalized"},
      "labels":LABELS,"evaluations":evaluations,"nearest_centroid_baseline":baselines,
      "notes":["Synthetic template data is not evidence of open-domain generalization.","Challenge prompts are AI-authored, not independent human evaluation.","Softmax scores are uncalibrated and never grant tool authorization.","INT8 weight storage with floating-point arithmetic; no integer-only kernel.","Training and evaluation run on host CPU, not ESP32."]});
    fs::write(
        runs.join("metrics.json"),
        serde_json::to_string_pretty(&metrics).unwrap(),
    )
    .unwrap();
    fs::write(
        runs.join("training-history.json"),
        serde_json::to_string_pretty(&history).unwrap(),
    )
    .unwrap();
    fs::write(
        output.join("labels.json"),
        serde_json::to_string_pretty(&LABELS).unwrap(),
    )
    .unwrap();
    println!(
        "Best epoch {best_epoch}; training {training_seconds:.2}s; model {} bytes",
        quant.len()
    );
}
fn predict(args: &[String]) {
    let path = option(args, "--model", "models/router-int8.bin");
    let text = option(args, "--text", "read notes.txt");
    let bytes = fs::read(path).unwrap();
    let model = core::Model::from_bytes(&bytes).unwrap();
    let mut work = core::Workspace::new();
    match model.classify(&text, &mut work) {
        Ok(p) => println!(
            "{}",
            json!({"text":text,"class_id":p.class_id,"intent":LABELS[p.class_id],"confidence":p.confidence,"margin":p.margin})
        ),
        Err(e) => {
            eprintln!("Input rejected: {e:?}");
            std::process::exit(2);
        }
    }
}
fn bench(args: &[String]) {
    let path = option(args, "--model", "models/router-int8.bin");
    let bytes = fs::read(path).unwrap();
    let model = core::Model::from_bytes(&bytes).unwrap();
    let mut work = core::Workspace::new();
    let iterations = 10_000;
    let start = Instant::now();
    for _ in 0..iterations {
        std::hint::black_box(
            model
                .classify(
                    std::hint::black_box("show files in my workspace"),
                    &mut work,
                )
                .unwrap(),
        );
    }
    println!(
        "{}",
        json!({"iterations":iterations,"host_microseconds_per_classification":start.elapsed().as_secs_f64()*1e6/iterations as f64,"target":env::consts::ARCH,"workspace_bytes":std::mem::size_of::<core::Workspace>(),"note":"Host benchmark; not ESP32 latency."})
    );
}
fn main() {
    let args: Vec<String> = env::args().collect();
    match args.get(1).map(|s|s.as_str()).unwrap_or("help") {
        "train" => train(&args), "predict" => predict(&args), "bench" => bench(&args),
        _ => eprintln!("edge-router-train train [--data data --out models --runs runs --epochs 24 --seed 20261213]\nedge-router-train predict --model models/router-int8.bin --text 'read notes.txt'\nedge-router-train bench --model models/router-int8.bin"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn analytical_gradients_match_finite_difference() {
        let mut rng = Rng(77);
        let mut network = Network::new(&mut rng);
        network.p[B1..B2].fill(0.5); // Keep ReLUs away from their nondifferentiable boundary.
        let ex = Example {
            x: vec![(3, 0.6), (11, 0.8)],
            y: 4,
            text: "test".into(),
        };
        let mut analytic = vec![0.0; N];
        network.gradient(&ex, &mut analytic);
        for index in [
            3,
            11,
            FEATURES + 3,
            W1,
            W1 + HIDDEN * 4 + 7,
            B1,
            B1 + 10,
            B2,
            B2 + 4,
        ] {
            let original = network.p[index];
            let epsilon = 0.001;
            network.p[index] = original + epsilon;
            let plus = network.gradient(&ex, &mut vec![0.0; N]);
            network.p[index] = original - epsilon;
            let minus = network.gradient(&ex, &mut vec![0.0; N]);
            network.p[index] = original;
            let numerical = (plus - minus) / (2.0 * epsilon);
            assert!(
                (numerical - analytic[index]).abs() < 0.002,
                "index {index}: numeric {numerical}, analytic {}",
                analytic[index]
            );
        }
    }
    #[test]
    fn exported_model_runs_same_feature_pipeline() {
        let mut rng = Rng(79);
        let network = Network::new(&mut rng);
        let bytes = network.quantized();
        let model = core::Model::from_bytes(&bytes).unwrap();
        let p = model
            .classify("read notes.txt", &mut core::Workspace::new())
            .unwrap();
        assert!(p.confidence.is_finite() && p.confidence >= 1.0 / 12.0);
        assert_eq!(bytes.len(), 25648);
    }
}
