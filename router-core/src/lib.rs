//! Tiny intent router. This is a classifier, not a generative language model.
//! Fixed-size feature extraction and INT8-storage/FP32-compute inference.
#![no_std]
#![forbid(unsafe_code)]

pub const FEATURES: usize = 512;
pub const HIDDEN: usize = 48;
pub const CLASSES: usize = 12;
pub const MAX_INPUT_BYTES: usize = 192;
pub const PARAMETER_COUNT: usize = FEATURES * HIDDEN + HIDDEN * CLASSES + HIDDEN + CLASSES;
pub const WEIGHTS: usize = FEATURES * HIDDEN + HIDDEN * CLASSES;
pub const MODEL_BYTES: usize = 16 + WEIGHTS + 8 * (HIDDEN + CLASSES);
pub const LABELS: [&str; CLASSES] = [
    "workspace_list",
    "workspace_read",
    "workspace_search",
    "website_fetch",
    "dataset_info",
    "watch_add",
    "watch_check",
    "plugin_call",
    "calculate",
    "general_qa",
    "clarify",
    "unsupported",
];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    BadLength,
    BadHeader,
    InvalidScale,
    InvalidBias,
    EmptyInput,
    InputTooLong,
    NonAscii,
}

#[derive(Clone, Copy, Debug)]
pub struct Prediction {
    pub class_id: usize,
    /// Softmax score, not a calibrated probability of correctness.
    pub confidence: f32,
    /// Difference between the two highest softmax scores.
    pub margin: f32,
}

pub struct Workspace {
    features: [f32; FEATURES],
    hidden: [f32; HIDDEN],
    logits: [f32; CLASSES],
}
impl Workspace {
    pub const fn new() -> Self {
        Self {
            features: [0.0; FEATURES],
            hidden: [0.0; HIDDEN],
            logits: [0.0; CLASSES],
        }
    }
}
impl Default for Workspace {
    fn default() -> Self {
        Self::new()
    }
}

/// Immutable zero-copy view over a validated model, suitable for flash storage.
pub struct Model<'a> {
    bytes: &'a [u8],
}
impl<'a> Model<'a> {
    pub fn from_bytes(bytes: &'a [u8]) -> Result<Self, Error> {
        if bytes.len() != MODEL_BYTES {
            return Err(Error::BadLength);
        }
        if &bytes[..8] != b"EDGRTR02"
            || u16::from_le_bytes([bytes[8], bytes[9]]) as usize != FEATURES
            || u16::from_le_bytes([bytes[10], bytes[11]]) as usize != HIDDEN
            || u16::from_le_bytes([bytes[12], bytes[13]]) as usize != CLASSES
            || u16::from_le_bytes([bytes[14], bytes[15]]) != 2
        {
            return Err(Error::BadHeader);
        }
        let model = Self { bytes };
        for row in 0..HIDDEN + CLASSES {
            let scale = model.scale(row);
            if !scale.is_finite() || scale <= 0.0 {
                return Err(Error::InvalidScale);
            }
            if !model.bias(row).is_finite() {
                return Err(Error::InvalidBias);
            }
        }
        Ok(model)
    }

    pub fn classify(&self, text: &str, work: &mut Workspace) -> Result<Prediction, Error> {
        featurize(text, &mut work.features)?;
        for row in 0..HIDDEN {
            let weights = &self.bytes[16 + row * FEATURES..16 + (row + 1) * FEATURES];
            let mut sum = 0.0;
            for (&weight, &feature) in weights.iter().zip(work.features.iter()) {
                sum += (weight as i8 as f32) * feature;
            }
            work.hidden[row] = (sum * self.scale(row) + self.bias(row)).max(0.0);
        }
        for row in 0..CLASSES {
            let offset = 16 + HIDDEN * FEATURES + row * HIDDEN;
            let mut sum = 0.0;
            for (&weight, &activation) in self.bytes[offset..offset + HIDDEN]
                .iter()
                .zip(work.hidden.iter())
            {
                sum += (weight as i8 as f32) * activation;
            }
            work.logits[row] = sum * self.scale(HIDDEN + row) + self.bias(HIDDEN + row);
        }
        Ok(prediction_from_logits(&work.logits))
    }

    #[inline]
    fn scale(&self, row: usize) -> f32 {
        read_f32(self.bytes, 16 + WEIGHTS + row * 4)
    }
    #[inline]
    fn bias(&self, row: usize) -> f32 {
        read_f32(self.bytes, 16 + WEIGHTS + (HIDDEN + CLASSES + row) * 4)
    }
}

/// FNV-1a feature hashing with separate word and character-trigram namespaces.
/// Features are capped counts and L2 normalized. ASCII is deliberately explicit:
/// translating/handling longer or multilingual requests belongs to the desktop.
pub fn featurize(text: &str, out: &mut [f32; FEATURES]) -> Result<(), Error> {
    out.fill(0.0);
    if text.len() > MAX_INPUT_BYTES {
        return Err(Error::InputTooLong);
    }
    if !text.is_ascii() {
        return Err(Error::NonAscii);
    }
    let text = text.trim();
    if text.is_empty() {
        return Err(Error::EmptyInput);
    }
    let mut normalized = [0u8; MAX_INPUT_BYTES + 2];
    normalized[0] = b' ';
    let mut n = 1;
    let mut previous_space = true;
    for byte in text.bytes() {
        let lower = byte.to_ascii_lowercase();
        let ch = if lower.is_ascii_whitespace() {
            b' '
        } else {
            lower
        };
        if ch == b' ' && previous_space {
            continue;
        }
        normalized[n] = ch;
        n += 1;
        previous_space = ch == b' ';
    }
    normalized[n] = b' ';
    n += 1;
    for gram in normalized[..n].windows(3) {
        let index = hash(gram, 0x43) & (FEATURES - 1);
        out[index] = (out[index] + 1.0).min(3.0);
    }
    let mut start = 0;
    for end in 0..=n {
        if end == n || !normalized[end].is_ascii_alphanumeric() {
            if end > start {
                let index = hash(&normalized[start..end], 0x57) & (FEATURES - 1);
                out[index] = (out[index] + 2.0).min(4.0);
            }
            start = end + 1;
        }
    }
    let mut squared = 0.0;
    for &value in out.iter() {
        squared += value * value;
    }
    if squared > 0.0 {
        let norm = sqrt_positive(squared);
        for value in out.iter_mut() {
            *value /= norm;
        }
    }
    Ok(())
}

#[inline]
fn hash(bytes: &[u8], namespace: u32) -> usize {
    let mut h = 2_166_136_261u32 ^ namespace;
    for &b in bytes {
        h = (h ^ b as u32).wrapping_mul(16_777_619);
    }
    h as usize
}
#[inline]
fn read_f32(bytes: &[u8], offset: usize) -> f32 {
    f32::from_le_bytes([
        bytes[offset],
        bytes[offset + 1],
        bytes[offset + 2],
        bytes[offset + 3],
    ])
}
#[inline]
fn sqrt_positive(value: f32) -> f32 {
    // IEEE-754 exponent seed followed by four Newton iterations.
    let mut x = f32::from_bits((value.to_bits() >> 1) + 0x1fc0_0000);
    for _ in 0..4 {
        x = 0.5 * (x + value / x);
    }
    x
}

pub fn prediction_from_logits(logits: &[f32; CLASSES]) -> Prediction {
    let mut first = 0;
    for i in 1..CLASSES {
        if logits[i] > logits[first] {
            first = i;
        }
    }
    let mut sum = 0.0;
    let mut second = 0.0f32;
    for (i, &logit) in logits.iter().enumerate() {
        let p = exp_nonpositive(logit - logits[first]);
        sum += p;
        if i != first {
            second = second.max(p);
        }
    }
    Prediction {
        class_id: first,
        confidence: 1.0 / sum,
        margin: (1.0 - second) / sum,
    }
}

/// Portable exp approximation for nonpositive softmax arguments.
#[inline]
fn exp_nonpositive(x: f32) -> f32 {
    if x <= -80.0 {
        return 0.0;
    }
    let n = (x * core::f32::consts::LOG2_E) as i32;
    let r = x - n as f32 * core::f32::consts::LN_2;
    let polynomial = 1.0
        + r * (1.0
            + r * (0.5
                + r * (1.0 / 6.0
                    + r * (1.0 / 24.0
                        + r * (1.0 / 120.0
                            + r * (1.0 / 720.0 + r * (1.0 / 5040.0 + r * (1.0 / 40320.0))))))));
    let power_of_two = f32::from_bits(((n + 127) as u32) << 23);
    polynomial * power_of_two
}

#[cfg(test)]
extern crate std;
#[cfg(test)]
mod tests {
    use super::*;
    use std::vec;

    fn fixture() -> std::vec::Vec<u8> {
        let mut bytes = vec![0; MODEL_BYTES];
        bytes[..8].copy_from_slice(b"EDGRTR02");
        for (i, value) in [FEATURES as u16, HIDDEN as u16, CLASSES as u16, 2]
            .iter()
            .enumerate()
        {
            bytes[8 + i * 2..10 + i * 2].copy_from_slice(&value.to_le_bytes());
        }
        for row in 0..HIDDEN + CLASSES {
            let offset = 16 + WEIGHTS + row * 4;
            bytes[offset..offset + 4].copy_from_slice(&0.01f32.to_le_bytes());
        }
        bytes
    }
    #[test]
    fn parsing_rejects_malformed_models() {
        let mut bytes = fixture();
        assert!(Model::from_bytes(&bytes).is_ok());
        assert!(matches!(
            Model::from_bytes(&bytes[..100]),
            Err(Error::BadLength)
        ));
        bytes[0] = 0;
        assert!(matches!(Model::from_bytes(&bytes), Err(Error::BadHeader)));
        bytes[0] = b'E';
        bytes[16 + WEIGHTS..20 + WEIGHTS].copy_from_slice(&f32::NAN.to_le_bytes());
        assert!(matches!(
            Model::from_bytes(&bytes),
            Err(Error::InvalidScale)
        ));
    }
    #[test]
    fn feature_norm_case_and_bounds() {
        let mut a = [0.0; FEATURES];
        let mut b = [0.0; FEATURES];
        featurize("  Read  NOTES.txt ", &mut a).unwrap();
        featurize("read notes.txt", &mut b).unwrap();
        assert_eq!(a, b);
        let norm: f32 = a.iter().map(|v| v * v).sum();
        assert!((norm - 1.0).abs() < 1e-5);
        assert_eq!(featurize(" ", &mut a), Err(Error::EmptyInput));
        assert_eq!(featurize("नेपाली", &mut a), Err(Error::NonAscii));
        assert_eq!(
            featurize(&"a".repeat(193), &mut a),
            Err(Error::InputTooLong)
        );
        featurize(&"a".repeat(192), &mut a).unwrap();
    }
    #[test]
    fn portable_math_matches_reference() {
        for i in 0..8000 {
            let x = -(i as f32) / 100.0;
            assert!((exp_nonpositive(x) - x.exp()).abs() < 1e-6);
        }
        for i in 1..2000 {
            let x = i as f32;
            assert!((sqrt_positive(x) - x.sqrt()).abs() < 1e-4);
        }
    }
    #[test]
    fn uniform_model_and_workspace_size() {
        let bytes = fixture();
        let model = Model::from_bytes(&bytes).unwrap();
        let p = model
            .classify("read notes.txt", &mut Workspace::new())
            .unwrap();
        assert!((p.confidence - 1.0 / 12.0).abs() < 1e-6);
        assert_eq!(p.margin, 0.0);
        assert_eq!(core::mem::size_of::<Workspace>(), 2288);
        assert_eq!(MODEL_BYTES, 25648);
        assert_eq!(PARAMETER_COUNT, 25212);
    }
}
