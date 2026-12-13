#!/usr/bin/env python3
"""Reconstruct the exact v0.2.0 ZIP from its verified GitHub archive parts."""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    directory = Path(__file__).resolve().parent
    metadata = json.loads((directory / "parts.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=directory / metadata["archive"])
    output = parser.parse_args().output.resolve()
    if output.exists():
        if output.stat().st_size == metadata["bytes"] and digest(output) == metadata["sha256"]:
            print(f"Already verified: {output}")
            return
        raise SystemExit(f"Output already exists with different contents: {output}")
    for part in metadata["parts"]:
        if Path(part["name"]).name != part["name"]:
            raise SystemExit("Invalid part filename")
        path = directory / part["name"]
        if not path.is_file() or path.stat().st_size != part["bytes"] or digest(path) != part["sha256"]:
            raise SystemExit(f"Missing or corrupt archive part: {path.name}")
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=output.name + ".", dir=output.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "wb") as assembled:
            for part in metadata["parts"]:
                with (directory / part["name"]).open("rb") as source:
                    for block in iter(lambda: source.read(1024 * 1024), b""):
                        assembled.write(block)
        if temporary.stat().st_size != metadata["bytes"] or digest(temporary) != metadata["sha256"]:
            raise SystemExit("Assembled archive failed verification")
        if output.exists():
            raise SystemExit(f"Output appeared during reconstruction: {output}")
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Created and verified: {output}")
    print(f"SHA256: {metadata['sha256']}")


if __name__ == "__main__":
    main()
