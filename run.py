"""Offline by default. One entry point for acquisition and full forecast replay."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Set these before importing any numerical library, including in spawned workers.
sys.dont_write_bytecode = True
os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "LOKY_MAX_CPU_COUNT"):
    os.environ[key] = "2"
sys.path.insert(0, str(Path(__file__).resolve().parent))


def main() -> None:
    """No mode accepts arbitrary dates, rectangles, checkpoints, models or URLs."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("mode", nargs="?", default="synthetic",
                        choices=("synthetic", "synthetic-gpu", "synthetic-cuda", "sources",
                                 "development", "replay", "portable", "portable-cuda"))
    parser.add_argument("--data", type=Path, help="source mirror, defaults to ./downloads")
    parser.add_argument("--download", action="store_true", help="obtain missing pinned originals")
    parser.add_argument("--out", type=Path, help="new directory only, defaults to a unique run")
    args = parser.parse_args()
    if args.mode.startswith("synthetic") and (args.download or args.data is not None):
        parser.error("synthetic runs cannot use real inputs")
    if args.mode == "sources":
        if args.out is not None:
            parser.error("sources only verifies or downloads the specified files")
        from insar_stformer.fetch import acquire
        acquire(args.data or Path("downloads"), args.download)
        return
    from insar_stformer.workflow import execute
    execute(args.mode, args.out, args.data or Path("downloads"), args.download)


if __name__ == "__main__":
    main()
