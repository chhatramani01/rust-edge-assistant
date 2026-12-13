# ESP32-S3 router firmware

This is the microcontroller part of the v0.2 personal assistant. It runs the
trained 12-class intent router locally in Rust, accepts a bounded ASCII request
over native USB Serial/JTAG, and returns JSON containing the route, confidence
and margin. Workspace access, plugins, website requests and general answers run
in the companion desktop assistant.

The release includes a linked Xtensa ELF and a merged flash image. Build and
image generation are checked on the development host. No physical ESP32 board
was connected, flashed or measured during this release.

Read [the complete board, build, flash and protocol guide](../docs/firmware/ESP32_S3.md)
before flashing. This release is for **ESP32-S3**, with a reference configuration
of 4 MiB DIO flash at 40 MHz, a 40 MHz crystal, and native USB connected to GPIO20
(D+) / GPIO19 (D-). PSRAM is not used. Other ESP32 chips require different
firmware; module-specific flash wiring can also require a different image.

## Files

- `esp32s3-router/`: Rust no_std firmware source and pinned Cargo lockfile.
- `artifacts/esp32s3-router.elf`: linked application, with symbols.
- `artifacts/esp32s3-router-merged.bin`: bootloader, partition table and app,
  written at **0x0**.
- `artifacts/build-manifest.json`: exact hashes, versions, image settings,
  model identity and measured section sizes.
- `bridge/serial_bridge.py`: optional serial-to-desktop host helper.
- `build.sh`: compile and regenerate the release artifacts.

## Build

After installing the pinned Espressif toolchain described in the guide:

```bash
./firmware/build.sh
```

If espup generated its export file somewhere else:

```bash
ESPUP_EXPORT_FILE=/path/to/export-esp.sh ./firmware/build.sh
```

The script embeds `models/router-int8.bin` and verifies that identical model
bytes appear in the resulting ELF and merged image. It never flashes a device.

## Connect to the desktop assistant

Start the desktop application on `http://127.0.0.1:8765` and connect the flashed
board's native USB port. Then run:

```bash
python3 -m pip install -r firmware/bridge/requirements.txt
python3 firmware/bridge/serial_bridge.py --port /dev/ttyACM0
```

Use the port shown by your operating system; on Windows this may be `COM5`.
The helper submits the original text to `/api/chat` after showing the board's
prediction. Predictions never grant tool permissions. The helper cannot approve
pending actions; review those in the desktop UI.

The desktop API timeout defaults to 300 seconds. One HTTP request may cover
multiple model/tool rounds; for a slow CPU backend, use a larger positive
finite value such as `--api-timeout 900`. The separate serial timeout defaults
to 10 seconds.

To classify without using the desktop API:

```bash
python3 firmware/bridge/serial_bridge.py --port /dev/ttyACM0 --no-api
```
