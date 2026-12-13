#![no_std]
#![no_main]

use core::fmt::Write;
use edge_router_core::{LABELS, Model, Workspace};
use esp_hal::{clock::CpuClock, main, usb::usb_serial_jtag::UsbSerialJtag};
use esp32s3_router::{Event, FrameError, LineReader, MAX_INPUT_BYTES};

static MODEL_BYTES: &[u8] = include_bytes!(concat!(
    env!("CARGO_MANIFEST_DIR"),
    "/../../models/router-int8.bin"
));

esp_bootloader_esp_idf::esp_app_desc!();

#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    loop {
        core::hint::spin_loop();
    }
}

fn thousandths(value: f32) -> u32 {
    (value.clamp(0.0, 1.0) * 1000.0 + 0.5) as u32
}

#[main]
fn main() -> ! {
    let peripherals = esp_hal::init(esp_hal::Config::default().with_cpu_clock(CpuClock::max()));
    // Native USB Serial/JTAG: D+ GPIO20, D- GPIO19. No USB OTG stack or heap.
    let mut serial = UsbSerialJtag::new(peripherals.USB_DEVICE);
    let model = match Model::from_bytes(MODEL_BYTES) {
        Ok(model) => model,
        Err(_) => {
            let _ = serial.write(b"{\"type\":\"fatal\",\"error\":\"invalid_model\"}\n");
            let _ = serial.flush_tx();
            loop {
                core::hint::spin_loop();
            }
        }
    };
    let mut workspace = Workspace::new();
    let mut reader = LineReader::new();
    let mut sequence = 0u32;

    loop {
        let byte = match serial.read_byte() {
            Ok(byte) => byte,
            Err(_) => {
                core::hint::spin_loop();
                continue;
            }
        };
        let event = reader.push(byte);
        if matches!(event, Event::Pending | Event::Empty) {
            continue;
        }
        sequence = sequence.wrapping_add(1);
        match event {
            Event::Error(error) => {
                let code = match error {
                    FrameError::TooLong => "input_too_long",
                    FrameError::InvalidAscii => "ascii_required",
                };
                let _ = writeln!(
                    serial,
                    "{{\"type\":\"error\",\"protocol\":1,\"sequence\":{sequence},\"error\":\"{code}\",\"max_bytes\":{MAX_INPUT_BYTES}}}"
                );
            }
            Event::Line(len) => {
                // LineReader accepts only ASCII; retain safe validation at this boundary.
                let text = core::str::from_utf8(reader.bytes(len)).unwrap_or("");
                match text {
                    ":info" => {
                        let _ = writeln!(
                            serial,
                            "{{\"type\":\"info\",\"protocol\":1,\"sequence\":{sequence},\"firmware\":\"0.2.0\",\"chip\":\"esp32s3\",\"model\":\"edge-router-int8-v2\",\"model_bytes\":{},\"max_bytes\":{MAX_INPUT_BYTES},\"classes\":{},\"advisory\":true}}",
                            MODEL_BYTES.len(),
                            LABELS.len()
                        );
                    }
                    ":ping" => {
                        let _ = writeln!(
                            serial,
                            "{{\"type\":\"pong\",\"protocol\":1,\"sequence\":{sequence}}}"
                        );
                    }
                    _ => match model.classify(text, &mut workspace) {
                        Ok(prediction) => {
                            let confidence = thousandths(prediction.confidence);
                            let margin = thousandths(prediction.margin);
                            let _ = writeln!(
                                serial,
                                "{{\"type\":\"route\",\"protocol\":1,\"sequence\":{sequence},\"class_id\":{},\"route\":\"{}\",\"confidence\":{}.{:03},\"margin\":{}.{:03},\"advisory\":true}}",
                                prediction.class_id,
                                LABELS[prediction.class_id],
                                confidence / 1000,
                                confidence % 1000,
                                margin / 1000,
                                margin % 1000
                            );
                        }
                        Err(_) => {
                            let _ = writeln!(
                                serial,
                                "{{\"type\":\"error\",\"protocol\":1,\"sequence\":{sequence},\"error\":\"model_input_rejected\"}}"
                            );
                        }
                    },
                }
            }
            Event::Pending | Event::Empty => {}
        }
        let _ = serial.flush_tx();
    }
}
