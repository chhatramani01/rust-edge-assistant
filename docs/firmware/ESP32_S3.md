# ESP32-S3 firmware v0.2

## What runs on the board

The board runs the trained `EDGRTR02` intent-router model with allocation-free
Rust inference. Each request produces one of 12 labels and numerical confidence
and margin values. The host receives this prediction and retains responsibility
for argument parsing, permissions, retrieval and answer generation. The
microcontroller does not contain an open-ended language model or a website
client in this release.

Model storage is 25,648 bytes. Its inference workspace is 2,288 bytes. Those
figures describe the model and its scratch workspace, not total firmware flash
or total live RAM. The firmware also needs its linked code/data, a 192-byte
request buffer, a call stack, interrupt context and USB peripheral state. The
release manifest and `sections.txt` report actual linked sizes. Hardware stack
high-water mark, power, inference latency and accuracy on real user phrasing
need separate on-device evaluation.

Weights use signed int8 storage with floating-point scales/biases; features,
activations and accumulation use f32. The release does not claim fully integer
arithmetic or a general generative language model on the MCU.

## Measured release artifacts

The following values come from the actual linked ELF and generated images in
`firmware/artifacts/build-manifest.json`:

| Item | Bytes | Interpretation |
| --- | ---: | --- |
| Trained model | 25,648 | Included byte-for-byte in both ELF and merged image |
| Application flash image | 84,736 | 8.08% of the configured 1 MiB app partition |
| Merged flash file | 150,272 | Bootloader, partition table, alignment and app |
| ELF with debugging symbols | 2,204,288 | Host/debug artifact; not the amount written to flash |
| IRAM vectors and code | 6,260 | Linked instructions/vectors loaded in internal RAM |
| DRAM data and BSS | 1,468 | Linked static data |
| Static RAM code/data total | 7,728 | Excludes runtime stack; alias/dummy sections are not added twice |
| Compiled `main` stack frame | 2,688 | From the Xtensa `entry a1, 0xa80` instruction; includes workspace/input state |
| Linker-reserved stack region | 334,032 | Available stack region, not measured stack consumption |

Nested function calls and interrupts add stack use beyond the `main` frame.
Only hardware measurement can establish the real high-water mark. No heap
allocator is linked. The 2,288-byte model workspace is already inside the
compiled main frame and must not be added to that frame a second time.

Independent `esptool 5.7.0 image-info` checks identify both the application and
bundled bootloader as ESP32-S3 images and report valid checksums and validation
SHA-256 hashes. The exact app appears at `0x10000` within the merged file, and
the partition table appears at `0x8000`. These are host-side image checks;
they do not establish that a particular physical board boots successfully.

The model SHA-256 is
`124ed354c726e344ba2fb0c3846b08d4234abfd3660ce761d0af43bf65b2b9f6`.
The merged-image SHA-256 is
`cf689394e20f274981e1acacc0d36ea55ca9ab647334f742a761d1e5b6dfb261`.

## Board configuration

| Item | This release |
| --- | --- |
| Chip | ESP32-S3, Xtensa LX7 |
| Rust target | `xtensa-esp32s3-none-elf` |
| Flash image configuration | 4 MiB, DIO, 40 MHz |
| Crystal | 40 MHz |
| PSRAM | Not enabled or required |
| CPU clock | esp-hal's maximum clock for ESP32-S3 |
| User transport | Native USB Serial/JTAG CDC-ACM |
| USB pins | GPIO20 D+, GPIO19 D- |
| App partition | `factory`, at `0x10000`, length `0x100000` |
| Partition table | `0x8000`, matching espflash 4.7.0's bundled bootloader |
| Merged image write offset | `0x0` |
| Physical testing | Not performed; no board was available |

An ESP32-S3 development board with suitable standard SPI flash and an exposed
native USB connector is the reference hardware. The board's USB-to-UART bridge
connector, when present, is a different connection: this firmware does not read
UART0. Use the native USB connector connected to GPIO19/GPIO20. Do not use those
pins for other peripherals. Board-specific modules with octal flash or different
memory wiring may require adjusted bootloader/image settings. This binary is
not compatible with an original ESP32, ESP32-C3, ESP32-S2 or other chip merely
because its product name contains “ESP32”.

Espressif documents native S3 USB Serial/JTAG as a fixed-function CDC-ACM and
JTAG peripheral, including the GPIO19/GPIO20 wiring and serial-port names:
[USB Serial/JTAG Controller Console](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-guides/usb-serial-jtag-console.html).

## Pinned development toolchain

The release was prepared with:

| Component | Version |
| --- | --- |
| espup installer | 0.19.0 |
| Espressif Rust toolchain | 1.100.0.0; rustc 1.100.0-nightly, commit `860c29730837cf4d09ed05567438603730388d2a` |
| Rust toolchain commit date | 2026-11-16 |
| Xtensa GCC | crosstool-NG `esp-16.1.0_20260609` |
| esp-generate template | 2.0.0 |
| esp-hal | 1.2.3, exact Cargo pin |
| esp-bootloader-esp-idf | 0.6.0, exact Cargo pin |
| espflash | 4.7.0 |

The firmware source and `Cargo.lock` pin the application dependencies. USB HAL
APIs are enabled through the upstream `unstable` feature; the version pin is
intentional. Upstream `main` examples may have different APIs. See the
[official esp-hal repository](https://github.com/esp-rs/esp-hal) and the
[v1.2.3 source tag](https://github.com/esp-rs/esp-hal/tree/esp-hal-v1.2.3).

The generator's initial esp-hal 1.2.2 pin was updated to 1.2.3 because the
upstream patch fixes ESP32-S3 startup literal placement: the RAM section switch
and its literals must appear in the same assembly block. Without that fix this
toolchain reported an `l32r: literal placed after use` link error in
`__pre_init`. The release uses the unmodified 1.2.3 crate and normal GCC linker.

Install Rust through rustup first. On Linux/macOS, install the tooling and S3
toolchain as follows:

```bash
cargo install espup --version 0.19.0 --locked
cargo install espflash --version 4.7.0 --locked
python3 -m pip install esptool==5.7.0
espup install --targets esp32s3 --toolchain-version 1.100.0.0 \
  --crosstool-toolchain-version 16.1.0_20260609
. "$HOME/export-esp.sh"
rustc +esp --version
xtensa-esp32s3-elf-gcc --version
```

Do not add espup's `--std` option for this no_std project: it omits the GCC
toolchain required by this build. Espup also provides official precompiled
installer binaries. Its installation/environment guidance is in
[espup's README](https://github.com/esp-rs/espup) and the
[Rust on ESP toolchain chapter](https://docs.espressif.com/projects/rust/book/getting-started/toolchain.html).

The project began from this official generator command; regeneration is not
required to build the checked-in source:

```bash
esp-generate --headless --skip-update-check -o esp32s3 -o unstable-hal \
  --toolchain esp --output-path firmware esp32s3-router
```

Generator syntax is documented in the
[official esp-generate repository](https://github.com/esp-rs/esp-generate).

## Rebuild the release

From the project root:

```bash
./firmware/build.sh
```

The script validates the model's format/length, builds with `cargo +esp build
--release --locked`, copies the ELF/map and uses espflash to create a merged
image. It then checks that the exact `models/router-int8.bin` byte sequence is
embedded in both the ELF and merged image, records SHA-256 values and records
section sizes. It does not flash a device.

To override local tool locations without changing the repository:

```bash
ESPUP_EXPORT_FILE=/path/to/export-esp.sh \
ESPFLASH_BIN=/path/to/espflash ./firmware/build.sh
```

The essential image command, run in `firmware/esp32s3-router`, is:

```bash
espflash save-image --chip esp32s3 --flash-size 4mb --flash-mode dio \
  --flash-freq 40mhz --xtal-freq 40mhz --partition-table partitions.csv \
  --partition-table-offset 0x8000 \
  --merge --skip-padding ../artifacts/esp32s3-router.elf \
  ../artifacts/esp32s3-router-merged.bin
```

The merged image includes the bootloader and partition table. `--skip-padding`
leaves unused trailing flash space out of the file; it does not change the base
flash offset. The checked-in partition table only defines a factory app. There
is no over-the-air updater or persistent user data partition in this release.

The table offset is explicitly pinned to `0x8000`, the ESP-IDF default used by
the bundled S3 bootloader. A CSV containing only an app at `0x10000` otherwise
causes espflash 4.7.0 to infer `0xf000` from its first partition; that inferred
offset does not match this bootloader. The build script therefore always passes
`--partition-table-offset 0x8000` and checks its location in the merged bytes.
Sources: [Espressif partition-table documentation](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/partition-tables.html),
[espflash 4.7.0 image generator](https://github.com/esp-rs/espflash/blob/v4.7.0/espflash/src/image_format/idf.rs),
and [bundled bootloader build configuration](https://github.com/esp-rs/espflash/blob/v4.7.0/espflash/resources/bootloaders/manifest.yaml).

## Flash an actual board

Flashing replaces the board's bootloader, partition table and application in
the affected regions. Choose the port belonging to the intended S3 board and
check the module's flash wiring against the configuration above.

With espflash 4.7.0 installed, write the merged file at **0x0**:

```bash
espflash write-bin --chip esp32s3 --port /dev/ttyACM0 \
  0x0 firmware/artifacts/esp32s3-router-merged.bin
```

Alternatively, flash the ELF using the same partition/image settings:

```bash
espflash flash --chip esp32s3 --port /dev/ttyACM0 \
  --flash-size 4mb --flash-mode dio --flash-freq 40mhz \
  --partition-table firmware/esp32s3-router/partitions.csv --partition-table-offset 0x8000 \
  firmware/artifacts/esp32s3-router.elf
```

On Windows substitute a port such as `COM5`; on macOS use the actual `/dev/cu.*`
device. Native USB serial is normally `/dev/ttyACM*` on Linux. `espflash
list-ports` can list available ports. If the board fails to enter the ROM
bootloader automatically, follow that board's BOOT/RESET procedure. Do not
change eFuses to run this firmware. Espflash's official commands are described
in [its repository](https://github.com/esp-rs/espflash); run `espflash flash
--help` and `espflash write-bin --help` for the pinned executable's exact options.

## Serial wire protocol

The application sends no startup banner. The host begins with `:info` or
`:ping`; ROM boot logs, if present, precede the application protocol. There
must be only one serial client connected to the port at a time. Close the flash
monitor before starting the bridge.

Requests are a single ASCII line, at most 192 bytes before CR/LF. Printable
ASCII and horizontal tabs are accepted. CR, LF and CRLF terminate a line. Empty
lines are ignored. Non-ASCII/control bytes or an overlong line invalidate the
entire line; it is discarded through the next terminator, then parsing recovers.
No request is silently truncated. The bridge applies the same checks.

`sequence` increments for every nonempty complete request or rejected line and
wraps as an unsigned 32-bit value. Each reply is one JSON line. Raw user text is
not echoed. The following examples show the response shape; numerical model
outputs vary with the request and trained weights:

```text
:info
```

```json
{"type":"info","protocol":1,"sequence":1,"firmware":"0.2.0","chip":"esp32s3","model":"edge-router-int8-v2","model_bytes":25648,"max_bytes":192,"classes":12,"advisory":true}
```

```text
list files in my workspace
```

```json
{"type":"route","protocol":1,"sequence":2,"class_id":0,"route":"workspace_list","confidence":0.950,"margin":0.880,"advisory":true}
```

Confidence and margin are rounded to three decimal places for transport. They
are model scores, not guarantees or permission grants. Class labels are:

| ID | Label |
| --- | --- |
| 0 | `workspace_list` |
| 1 | `workspace_read` |
| 2 | `workspace_search` |
| 3 | `website_fetch` |
| 4 | `dataset_info` |
| 5 | `watch_add` |
| 6 | `watch_check` |
| 7 | `plugin_call` |
| 8 | `calculate` |
| 9 | `general_qa` |
| 10 | `clarify` |
| 11 | `unsupported` |

`:ping` returns a `pong` message. Rejected frames return an `error` with
`input_too_long` or `ascii_required`; model input validation errors return
`model_input_rejected`. A failed model load returns `fatal/invalid_model` and
stops processing. The firmware's panic handler stops execution; no recovery or
watchdog-based service guarantee is claimed.

The USB writes are blocking. An unresponsive host can stall output; send one
request and wait for its response before sending the next. No high-throughput
streaming or concurrent-client behavior is promised. The busy-polling main loop
is a simple reference implementation, not a low-power design.

## Desktop bridge and hardware check

Start the desktop Rust server first. Then:

```bash
python3 -m pip install -r firmware/bridge/requirements.txt
python3 firmware/bridge/serial_bridge.py --port /dev/ttyACM0
```

Enter a request at `you>`. The helper prints the S3 classification and sends
the original user request to `http://127.0.0.1:8765/api/chat`, where the desktop
assistant parses arguments and applies tool policy. It cannot grant pending
approvals and does not infer tool arguments from a class ID. `--verbose` shows
the desktop sources/tool trace. `--no-api` performs only board classification.
Use `:quit` or Ctrl-D to exit. Non-ASCII or longer requests should be entered
directly in the desktop UI.

The bridge's desktop HTTP timeout defaults to **300 seconds**. A single
`/api/chat` request can include several model/tool rounds, so its response can
take longer than the provider's timeout for one model round. Slow local CPU
models may need a larger bridge timeout, for example:

```bash
python3 firmware/bridge/serial_bridge.py --port /dev/ttyACM0 --api-timeout 900
```

`--api-timeout` accepts any positive finite number of seconds and is passed to
the HTTP client. It controls HTTP I/O waiting; it does not change provider
timeouts or authorize additional tool actions. `--serial-timeout` remains
separate, with a 10-second default.

After flashing, run the physical protocol checks explicitly:

```bash
python3 firmware/bridge/serial_bridge.py --port /dev/ttyACM0 --smoke-test
```

This checks info/ping, overlength rejection, invalid-ASCII rejection and
subsequent recovery to a valid route response. It does not test general model
accuracy, memory peak, power or inference latency. The release build did not
run this physical test because no board was connected.

Host-side verification can be rerun without hardware:

```bash
cd firmware/esp32s3-router
cargo +stable test --lib --target x86_64-unknown-linux-gnu --locked
cd ../bridge
python3 -m unittest -v test_serial_bridge.py
```

Host line-framing and bridge tests exercise bounds, invalid-input recovery,
fragmented serial replies and routing validation. They do not establish that
the USB peripheral, bootloader and board wiring work together on physical
hardware. That remains the final board-validation step.
