#![no_std]

/// Input matches the trained router's maximum ASCII byte length.
pub const MAX_INPUT_BYTES: usize = 192;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum FrameError {
    TooLong,
    InvalidAscii,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Event {
    Pending,
    Empty,
    Line(usize),
    Error(FrameError),
}

/// Bounded ASCII line decoder. An invalid line is discarded in full.
///
/// CR, LF and CRLF are accepted. A completed line remains in `bytes()` until
/// the next input byte. This avoids a second input buffer or any allocation.
pub struct LineReader {
    bytes: [u8; MAX_INPUT_BYTES],
    len: usize,
    error: Option<FrameError>,
    completed: bool,
    after_cr: bool,
}

impl Default for LineReader {
    fn default() -> Self {
        Self::new()
    }
}

impl LineReader {
    pub const fn new() -> Self {
        Self {
            bytes: [0; MAX_INPUT_BYTES],
            len: 0,
            error: None,
            completed: false,
            after_cr: false,
        }
    }

    pub fn bytes(&self, len: usize) -> &[u8] {
        &self.bytes[..len.min(self.len)]
    }

    pub fn push(&mut self, byte: u8) -> Event {
        if self.completed {
            self.len = 0;
            self.error = None;
            self.completed = false;
        }
        if byte == b'\n' && self.after_cr {
            self.after_cr = false;
            return Event::Pending;
        }
        self.after_cr = byte == b'\r';
        if byte == b'\n' || byte == b'\r' {
            self.completed = true;
            return match self.error {
                Some(error) => Event::Error(error),
                None if self.len == 0 => Event::Empty,
                None => Event::Line(self.len),
            };
        }
        if self.error.is_some() {
            return Event::Pending;
        }
        if !(byte == b'\t' || (b' '..=b'~').contains(&byte)) {
            self.error = Some(FrameError::InvalidAscii);
        } else if self.len == MAX_INPUT_BYTES {
            self.error = Some(FrameError::TooLong);
        } else {
            self.bytes[self.len] = byte;
            self.len += 1;
        }
        Event::Pending
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_limit_is_one_complete_line() {
        let mut reader = LineReader::new();
        for _ in 0..MAX_INPUT_BYTES {
            assert_eq!(reader.push(b'x'), Event::Pending);
        }
        assert_eq!(reader.push(b'\n'), Event::Line(MAX_INPUT_BYTES));
        assert_eq!(reader.bytes(MAX_INPUT_BYTES), &[b'x'; MAX_INPUT_BYTES]);
    }

    #[test]
    fn oversized_line_cannot_execute_its_valid_prefix_or_suffix() {
        let mut reader = LineReader::new();
        for _ in 0..MAX_INPUT_BYTES + 10 {
            reader.push(b'x');
        }
        assert_eq!(reader.push(b'\n'), Event::Error(FrameError::TooLong));
        reader.push(b'o');
        reader.push(b'k');
        assert_eq!(reader.push(b'\n'), Event::Line(2));
        assert_eq!(reader.bytes(2), b"ok");
    }

    #[test]
    fn invalid_ascii_line_is_rejected_and_next_line_recovers() {
        let mut reader = LineReader::new();
        reader.push(b'o');
        reader.push(0xc3);
        reader.push(0xa9);
        assert_eq!(reader.push(b'\r'), Event::Error(FrameError::InvalidAscii));
        assert_eq!(reader.push(b'\n'), Event::Pending);
        reader.push(b'k');
        assert_eq!(reader.push(b'\n'), Event::Line(1));
        assert_eq!(reader.bytes(1), b"k");
    }

    #[test]
    fn crlf_yields_one_event_and_control_bytes_are_not_silently_removed() {
        let mut reader = LineReader::new();
        reader.push(b'a');
        assert_eq!(reader.push(b'\r'), Event::Line(1));
        assert_eq!(reader.push(b'\n'), Event::Pending);
        assert_eq!(reader.push(b'\n'), Event::Empty);
        reader.push(0);
        assert_eq!(reader.push(b'\n'), Event::Error(FrameError::InvalidAscii));
    }
}
