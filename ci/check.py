"""Audit the supplied aggregates or a completed artificial CPU run, using only Python."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import report
import verify

SOURCES = ("ncp", "marand")
ROLES = ("validation", "test")
ARMS = ("off", "self", "near", "shuffle139", "shuffle274", "far", "coords_off",
        "coords_near", "selfkm.g25.1111", "selfkm.all.1111", "real.g25.1111", "Z")
HEX = re.compile("[0-9a-f]{64}")


def need(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def check_tables(run: Path | None) -> None:
    """Recalculate all contrasts with the standalone Decimal reader, without ML imports."""
    with redirect_stdout(StringIO()):
        page = report.build(run)
    need(page.count('class="bar"') == 16, "Incomplete eight-origin report")
    if run is None:
        for wins, losses in [(318, 50), (222, 146)]:
            need(f"{wins} wins · {losses} losses · 0 ties" in page, "Historical totals changed")
    print("Checked two stages, 792 seed summaries and 944 contrasts.")


def check_run(run: Path, *, allow_synthetic_cuda: bool = False) -> None:
    """Check a completed synthetic run or raise on missing or inconsistent evidence.

    The optional Python-only flag permits both artificial CUDA variants for local
    device comparisons. All real-data modes are excluded regardless of this flag.
    """
    run = run.resolve(strict=True)

    def read(name: str) -> dict:
        path = run/name
        need(path.resolve() == path and path.is_file(), "Unexpected file")
        return json.loads(path.read_bytes())

    manifest = read("complete.json")
    mode = manifest["mode"]
    devices = {"synthetic": "cpu"}
    if allow_synthetic_cuda is True:
        devices.update({"synthetic-gpu": "cuda", "synthetic-cuda": "cuda"})
    need(mode in devices and manifest["new_blind_test"] is False
         and set(manifest["results"]) == set(ROLES), "Unexpected or incomplete synthetic run")
    verify.check(run, "complete.json")
    env = read("environment.json")
    need(read("sources.json") == {"synthetic": True} and env["device"] == devices[mode]
         and env["mode"] == mode and env["deterministic"] is True,
         "Invalid synthetic run identity")
    runtime = [*ROOT.glob("insar_stformer/**/*.py"), ROOT/"run.py", ROOT/"uv.lock",
               ROOT/".python-version", ROOT/"pyproject.toml", ROOT/"insar_stformer/products.json",
               ROOT/"insar_stformer/protocol.json"]
    need(env["code"] == {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
                         for p in runtime}, "Different software or lock")
    plan = json.loads((ROOT/"insar_stformer/protocol.json").read_bytes())
    events = sorted(run.glob("[0-9]*.json"))
    sequence = iter(enumerate(events, start=1))

    def event(kind: str, /, **expected) -> dict:
        number, path = next(sequence, (0, None))
        need(path is not None, "Missing event")
        need(path.name == f"{number:03d}-{kind}.json", "Event missing or reordered")
        row = read(path.name)
        need(row["action"] == kind and all(row[k] == v for k, v in expected.items()),
             "Unexpected event identity")
        return row

    def origins(source: str, role: str) -> list[str]:
        return [t for r, t, *_ in plan["datasets"][source]["calendar"] if r == role]

    def receive(kind: str, **window) -> dict:
        req = event("request")["support"]
        need(req["kind"] == kind and all(req[k] == v for k, v in window.items())
             and req["version"] == "synthetic415-"+window["source"]+"-v1"
             and req["core"] == [3, 38, 4, 39], "Unexpected synthetic support")
        result = event("received", kind=kind, **window)
        pins = result["array_sha256"]
        fields = {"ids", "supervision", "y"} if kind == "label" else {
            "ids", "rows", "cols", "lon", "lat", "group", "x"}
        need(set(pins) == fields and all(HEX.fullmatch(p) for p in pins.values())
             and pins["ids"] == result["ids"], "Missing input fingerprints")
        return result

    for source in SOURCES:
        for t in origins(source, "train"):
            window = dict(source=source, role="train", origin=t)
            history = receive("history", **window)
            labels = receive("label", **window)
            need(history["ids"] == labels["ids"] and history["n"] == labels["n"],
                 "Wrong training cohort")
        event("fitted", source=source, fits=36, steps=96)
        losses = read(source+"-losses.json")
        need(set(losses) == {f"{arm}.{seed}" for arm in ARMS for seed in (42, 123, 2026)}
             and all(len(v) == 96 and all(math.isfinite(x) for x in v)
                     for v in losses.values()), "Unexpected fitting budget")

    for role in ROLES:
        windows = [dict(source=s, role=role, origin=origins(s, role)[j])
                   for j in range(2) for s in SOURCES]
        seals = []
        for window in windows:
            h = receive("history", **window)
            seal = event("sealed", **window, ids=h["ids"], n=h["n"], methods=51, runs=99,
                         group=h["array_sha256"]["group"])
            need(HEX.fullmatch(seal["matrix_sha256"]), "Missing forecast digest")
            seals.append({k: seal[k] for k in ("ids", "n", "group", "methods", "runs",
                                              "matrix_sha256")})
        event("joint", role=role, matrices=seals)
        for window, seal in zip(windows, seals, strict=True):
            labels = receive("label", **window)
            need(labels["ids"] == seal["ids"] and labels["n"] == seal["n"],
                 "Wrong scoring cohort")
            event("scored", **window, n=labels["observed"])
        decision = read(role+"-decision.json")
        need(decision == manifest["results"][role] and decision["mode"] == "synthetic"
             and decision["role"] == role and decision["reference_replay"] is False
             and decision["new_blind_test"] is False and "check" not in decision
             and role+"-comparison.json" not in manifest["files"], "Synthetic scoring identity")
        event("audit", role=role, matched=None, conjunction=decision["conjunction"])
    need(len(events) == 78 and next(sequence, None) is None, "Unexpected trailing events")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--run", type=Path, help="completed synthetic CPU run from this checkout")
    args = cli.parse_args()
    if args.run is not None:
        check_run(args.run)
        print("Checked 6,912 loss values, 28 artificial input receipts and eight forecast seals.")
    check_tables(args.run)
