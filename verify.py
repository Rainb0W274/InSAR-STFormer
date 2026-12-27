"""Offline integrity checks for a distribution or a completed run. Standard library only."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))


def check(base: Path, manifest: str) -> int:
    base = base.resolve(strict=True)
    index = base / manifest
    if not index.is_file() or index.resolve() != index:
        raise ValueError("Manifest missing or redirected")
    fields = json.loads(index.read_bytes())
    files = fields["files"]
    if not files or manifest in files:
        raise ValueError("Invalid inventory")
    for key, digest in files.items():
        if manifest == "complete.json" and (Path(key).name != key or ":" in key):
            raise ValueError("Invalid run filename")
        p = base / key
        if (not p.is_relative_to(base) or not p.is_file() or p.resolve() != p or
                p.relative_to(base).as_posix() != key or
                sha256(p.read_bytes()).hexdigest() != digest):
            raise ValueError(f"Missing or changed file {key}")
    if manifest == "complete.json":
        if {p.name for p in base.iterdir()} != {*files, manifest}:
            raise ValueError("Unexpected or incomplete run")
        from ci.receipts import audit
        audit(base, fields)
    return len(files)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--run", type=Path)
    args = p.parse_args()
    n = check(args.run, "complete.json") if args.run else check(Path(__file__).parent, "MANIFEST.json")
    print(f"Verified {n} files. Compare the archive digest with its trusted distribution record.")
