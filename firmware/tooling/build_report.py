#!/usr/bin/env python3
"""Record exact linked artifacts without making hardware execution claims."""

import argparse
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys


def command(*arguments):
    return subprocess.check_output(arguments, text=True).strip()


def digest(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--espflash", default="espflash")
    args = parser.parse_args()
    firmware = Path(__file__).resolve().parents[1]
    project = firmware.parent
    artifacts = firmware / "artifacts"
    elf = artifacts / "esp32s3-router.elf"
    size = command("xtensa-esp32s3-elf-size", "-A", str(elf))
    (artifacts / "sections.txt").write_text(size + "\n")
    sections = {}
    for line in size.splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[0].startswith("."):
            sections[fields[0]] = {"bytes": int(fields[1]), "address": int(fields[2])}
    symbols = command("xtensa-esp32s3-elf-nm", "-S", "--size-sort", str(elf))
    (artifacts / "symbols.txt").write_text(symbols + "\n")
    model_bytes = (project / "models/router-int8.bin").read_bytes()
    elf_contains_model = model_bytes in elf.read_bytes()
    merged = artifacts / "esp32s3-router-merged.bin"
    merged_contains_model = model_bytes in merged.read_bytes()
    if not elf_contains_model or not merged_contains_model:
        raise SystemExit("The trained model byte sequence was not found in both final artifacts.")
    app = artifacts / "esp32s3-router-app.bin"
    merged_bytes = merged.read_bytes()
    if merged_bytes[0x10000:] != app.read_bytes():
        raise SystemExit("Merged image does not contain the exact app at 0x10000.")
    if merged_bytes[0] != 0xe9 or merged_bytes[0x8000:0x8002] != b"\xaa\x50":
        raise SystemExit("Unexpected bootloader or partition-table placement.")
    iram_bytes = sum(sections.get(name, {}).get("bytes", 0) for name in (".vectors", ".rwtext", ".rwtext.wifi"))
    dram_bytes = sum(sections.get(name, {}).get("bytes", 0) for name in (".data", ".data.wifi", ".bss", ".noinit"))
    disassembly = command("xtensa-esp32s3-elf-objdump", "-d", "--disassemble=main", str(elf))
    entry = re.search(r"\bentry\s+a1,\s*(0x[0-9a-f]+)", disassembly)
    main_frame_bytes = int(entry.group(1), 16) if entry else None
    (artifacts / "main-disassembly.txt").write_text(disassembly + "\n")
    image_validation = {"esptool": "not_run", "reason": "Install esptool==5.7.0 for independent image validation."}
    if importlib.util.find_spec("esptool"):
        for name, path in (("application", app), ("bootloader", merged)):
            info = command(sys.executable, "-m", "esptool", "--chip", "esp32s3", "image-info", str(path))
            if "Chip ID: 9 (ESP32-S3)" not in info or info.count("(valid)") < 2:
                raise SystemExit(f"Independent esptool validation did not pass for {name}.")
            (artifacts / f"esptool-{name}-info.txt").write_text(info + "\n")
        image_validation = {"esptool": command(sys.executable, "-m", "esptool", "version"),
                            "application_checksum": "valid", "application_validation_sha256": "valid",
                            "bootloader_checksum": "valid", "bootloader_validation_sha256": "valid"}
    report = {
        "release": "0.2.0",
        "built_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "target": "xtensa-esp32s3-none-elf",
        "chip": "esp32s3",
        "board": "Reference configuration; physical board unspecified and not tested",
        "transport": "native USB Serial/JTAG (GPIO20 D+, GPIO19 D-)",
        "flash": {"mode": "dio", "frequency_mhz": 40, "configured_size_bytes": 4194304,
                  "merged_write_offset": "0x0", "partition_table_offset": "0x8000", "app_partition_offset": "0x10000",
                  "app_partition_bytes": 1048576, "xtal_frequency_mhz": 40},
        "toolchain": {
            "rust": command("rustc", "+esp", "--version", "--verbose"),
            "gcc": command("xtensa-esp32s3-elf-gcc", "--version").splitlines()[0],
            "espflash": command(args.espflash, "--version"),
            "espup_installer_version": "0.19.0",
            "esp_generate_template_version": "2.0.0",
            "esp_hal": "1.2.3", "esp_bootloader_esp_idf": "0.6.0",
        },
        "model": {**digest(project / "models/router-int8.bin"),
                  "format": "EDGRTR02", "classes": 12, "max_input_bytes": 192,
                  "workspace_bytes": 2288,
                  "identical_trained_bytes_embedded_in_elf": elf_contains_model,
                  "identical_trained_bytes_embedded_in_merged_bin": merged_contains_model},
        "artifacts": {path.name: digest(path) for path in sorted(artifacts.glob("*"))
                      if path.suffix in {".elf", ".bin", ".map"}},
        "elf_sections": sections,
        "ram_accounting": {"iram_vectors_and_code_bytes": iram_bytes,
                           "dram_data_bss_noinit_bytes": dram_bytes,
                           "static_ram_code_and_data_bytes": iram_bytes + dram_bytes,
                           "compiled_main_frame_bytes": main_frame_bytes,
                           "linker_reserved_stack_region_bytes": sections.get(".stack", {}).get("bytes", 0),
                           "dummy_sections_counted_twice": False,
                           "runtime_stack_high_water_bytes": None,
                           "note": "The main frame includes the model workspace and input state. Nested calls and interrupts add stack use. The .stack section reserves available space; it is not measured usage."},
        "independent_image_validation": image_validation,
        "ram_accounting_note": "Section sizes do not measure live stack high-water mark. Workspace and line-reader live on stack; no heap allocator is linked. Include stack and interrupts in hardware budgeting.",
        "validation": {"cross_compiled_and_linked": True, "image_generated": True,
                       "physical_flash_attempted": False, "physical_execution_tested": False,
                       "hardware_latency_measured": False, "hardware_stack_measured": False,
                       "merged_app_matches_at_0x10000": True,
                       "partition_table_verified_at_0x8000": True},
    }
    (artifacts / "build-manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"target": report["target"], "model_bytes": len(model_bytes),
                      "artifacts": report["artifacts"], "physical_execution_tested": False}, indent=2))


if __name__ == "__main__":
    main()
