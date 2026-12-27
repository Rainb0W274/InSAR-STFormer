"""Compare two complete synthetic runs. No data reader, tensor library or model import."""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/"ci"))
from check import check_run, check_tables, need

ROLES = ("validation", "test")
EPS = 1e-10


def read(path: Path) -> dict:
    return json.loads(path.read_bytes())


def direction(v: float) -> int:
    need(math.isfinite(v), "Non-finite gain")
    return int(v > EPS) - int(v < -EPS)


def observations(run: Path) -> dict:
    """Recheck the runtime and the synthetic histories, targets and missingness."""
    with contextlib.redirect_stdout(io.StringIO()):
        check_run(run, allow_synthetic_cuda=True)
        check_tables(run)
    env = read(run/"environment.json")
    identity = {k: env[k] for k in ("mode", "architecture", "system", "python", "versions",
                                    "device", "gpu", "cuda", "cudnn", "driver_api", "threads")}
    inputs = {}
    for file in sorted(run.glob("*-received.json")):
        d = read(file)
        key = "/".join(d[k] for k in ("role", "source", "origin", "kind"))
        need(key not in inputs, "Duplicate receipt")
        inputs[key] = d["array_sha256"]
    seals = {f"{d['source']}/{d['origin']}": d["matrix_sha256"]
             for d in (read(p) for p in run.glob("*-sealed.json"))}
    need(len(inputs) == 28 and len(seals) == 8, "Incomplete forecast or input evidence")
    losses = {}
    for s in ("ncp", "marand"):
        for arm, seq in read(run/(s+"-losses.json")).items():
            for i, val in enumerate(seq, start=1):
                losses[f"{s}/{arm}/{i}"] = float(val)
    return dict(identity=identity, inputs=inputs, seals=seals, losses=losses,
                digest=hashlib.sha256((run/"complete.json").read_bytes()).hexdigest(),
                code=env["code"], windows={r: read(run/(r+"-windows.json")) for r in ROLES})


def delta(left: dict, right: dict, *, directions: bool = False) -> dict:
    """Diagnose magnitude and decision changes separately, even within tolerance."""
    need(left and left.keys() == right.keys(), "Different metric sets")
    worst = 0.
    where = None
    changes, flips = 0, []
    for k in sorted(left):
        a, b = left[k], right[k]
        d = abs(a-b)
        need(math.isfinite(d), "Invalid value")
        if d > worst:
            worst, where = d, k
        changes += a != b
        if directions and direction(a) != direction(b):
            flips.append(dict(key=k, left=a, right=b))
    result = dict(count=len(left), changed=changes, max_abs=worst, location=where)
    if directions:
        result.update(direction_changes=len(flips), changes=flips)
    return result


def metrics(rows: list[dict]) -> dict:
    """One key per method MAE and contrast, with the origin explicit."""
    out = {k: {} for k in ("mae_mm", "primary_mm", "secondary_mm")}
    for row in rows:
        z = row["stats"]
        label = row["source"]+"/"+row["origin"]+"/"
        for metric in ("net", "step"):
            for name, values in z["methods"].items():
                out["mae_mm"][label+name+"/"+metric] = values[metric]
            for family in ("primary", "secondary"):
                for name, values in z[family].items():
                    v = values[metric]
                    need((direction(v["gain"]) == 1) == v["win"], "Inconsistent paired gain")
                    out[family+"_mm"][label+name+"/"+metric] = v["gain"]
    need([len(v) for v in out.values()] == [408, 368, 104], "Incomplete scores")
    return out


def compare(a: dict, b: dict) -> dict:
    """Only identical source, input and cohort digests permit a numerical comparison."""
    need(a["code"] == b["code"], "Different source or lock")
    need(a["inputs"].keys() == b["inputs"].keys(), "Mismatched windows")
    changed = [k+"/"+field for k, v in a["inputs"].items()
               for field in sorted(set(v) | set(b["inputs"][k]))
               if v.get(field) != b["inputs"][k].get(field)]
    need(not changed, f"Input drift. First affected field {changed[:1]}")
    need(a["seals"].keys() == b["seals"].keys(), "Different forecast origins")
    stages = {}
    for role in ROLES:
        x, y = metrics(a["windows"][role]), metrics(b["windows"][role])
        stages[role] = {k: delta(x[k], y[k], directions=k != "mae_mm") for k in x}
    return dict(scope="synthetic_only", new_blind_test=False, reference_certification=False,
                profiles=[v["identity"] for v in (a, b)], complete=[v["digest"] for v in (a,b)],
                identical_input_requests=len(a["inputs"]),
                identical_input_arrays=sum(map(len, a["inputs"].values())),
                same_matrix_digests=sum(v == b["seals"][k] for k, v in a["seals"].items()),
                total_seals=len(a["seals"]), losses=delta(a["losses"], b["losses"]), stages=stages)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--out", type=Path, help="write a new JSON file outside both runs")
    args = parser.parse_args()
    left, right = (p.resolve(strict=True) for p in (args.left, args.right))
    need(left != right, "Supply two distinct runs")
    result = compare(observations(left), observations(right))
    if args.out:
        target = args.out.absolute()
        need(target.suffix == ".json" and target.resolve() == target and
             not any(target.is_relative_to(p) for p in (left, right)), "Unsafe report path")
        with target.open("x", encoding="utf8", newline="\n") as f:
            json.dump(result, f, indent=2, sort_keys=True, allow_nan=False)
            f.write("\n")
    print("Synthetic only. Matched inputs", result["identical_input_arrays"])
    print("Matching forecast groups", result["same_matrix_digests"], "of", result["total_seals"])
    print("Maximum absolute training loss change", result["losses"]["max_abs"])
    for stage, summary in result["stages"].items():
        print(stage, "max method MAE difference (mm)", summary["mae_mm"]["max_abs"],
              "primary direction changes", summary["primary_mm"]["direction_changes"],
              "secondary direction changes", summary["secondary_mm"]["direction_changes"])


if __name__ == "__main__":
    main()
