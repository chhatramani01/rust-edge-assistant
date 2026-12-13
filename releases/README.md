# Complete v0.2.0 release archive

The application source, complete dataset, trained models, desktop executable,
ESP32-S3 firmware, documentation, and evaluation evidence are already present
as ordinary files elsewhere in this repository. You can build or use the
project directly from a normal Git clone.

This directory also preserves the original complete release ZIP. The GitHub
upload connection has a 16 MiB request limit, and base64 encoding made the
15,690,598-byte ZIP exceed that limit. The ZIP is therefore stored losslessly
as two `.part` files. These are real archive bytes, not Git LFS pointers.

## Reconstruct the ZIP

From the repository root, run:

```sh
python releases/join-release.py
```

Python 3.8 or newer is sufficient; no additional packages are required.
The script verifies both parts, combines them in order, and verifies the
complete archive before writing `releases/rust-edge-assistant-v0.2.0.zip`.
Use `--output /path/to/release.zip` to choose a different destination.

On Linux or macOS, you can also use:

```sh
cd releases
cat rust-edge-assistant-v0.2.0.zip.part01 rust-edge-assistant-v0.2.0.zip.part02 > rust-edge-assistant-v0.2.0.zip
sha256sum -c SHA256SUMS
```

`parts.json` records the exact part sizes and SHA-256 values. `SHA256SUMS`
records the checksum of the reconstructed original archive:

```text
9465be42e02a5d07af3b940b28438f9bb8d4ccf1bfb89af0111c1e94b3498f32
```

The reconstructed ZIP is byte-for-byte identical to the v0.2.0 release
published on Hugging Face. Its contents preserve that release; these
GitHub-specific archive reconstruction files are provided alongside it.
