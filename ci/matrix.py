"""Audit three CPU synthetic runs, then report every pair without tuning a threshold."""
from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import compare
from ci.check import need

IMAGES = {"ubuntu-24.04": ("Linux", "x86_64"), "windows-2025": ("Windows", "AMD64"),
          "macos-15": ("Darwin", "arm64")}


def matrix(base: Path) -> dict:
    """Return differences only after all three isolated runs pass the receipt audit."""
    profiles, pairs = {}, {}
    for image, identity in IMAGES.items():
        profile = compare.observations(base/("artificial-"+image))
        env = profile["identity"]
        need((env["system"], env["architecture"]) == identity
             and env["mode"] == "synthetic" and env["device"] == "cpu", "Wrong CPU platform")
        profiles[image] = profile
    need(len({p["digest"] for p in profiles.values()}) == 3, "Reused run")
    for a, b in combinations(IMAGES, 2):
        result = compare.compare(profiles[a], profiles[b])
        need(result["identical_input_arrays"] == 140 and result["losses"]["count"] == 6912,
             "Incomplete experiment")
        rows = result["stages"].values()
        gains = [row[key] for row in rows for key in ("primary_mm", "secondary_mm")]
        need(sum(v["count"] for v in gains) == 944, "Incomplete paired contrasts")
        flips = sum(v["direction_changes"] for v in gains)
        worst = max(row["mae_mm"]["max_abs"] for row in rows)
        print(f"{a} / {b} | 140 matching input arrays | max MAE delta {worst:.12g} mm | "
              f"{flips}/944 changed directions | {result['same_matrix_digests']}/8 identical seals")
        pairs[a+"_"+b] = result
    return pairs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with args.out.open("x", encoding="utf8") as f:
        json.dump(matrix(args.artifacts), f, indent=2, allow_nan=False)
