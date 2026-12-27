"""Cross-check the run ledger against this checkout without reading provider files.

This verifies consistency, not authorship, execution or historical availability.
"""
from __future__ import annotations

from collections import Counter
import csv
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re

from insar_stformer import contract as c, meta
from insar_stformer.contract import need
import report

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = {"synthetic", "synthetic-cuda", "synthetic-gpu"}
STRICT = {"development", "replay"}
ARMS = ("off", "self", "near", "shuffle139", "shuffle274", "far", "coords_off",
        "coords_near", "selfkm.g25.1111", "selfkm.all.1111", "real.g25.1111", "Z")
HEX = re.compile("[0-9a-f]{64}")
COHORTS = {
    "ncp": [(1198, 1196), (1198, 1195), (1197, 1195), (1197, 1194),
            (1197, 1195), (1197, 1195), (1197, 1194), (1197, 1195)],
    "marand": [(1175, 1164), (1167, 1158), (1165, 1158),
               (1167, 1158), (1165, 1159), (1168, 1163)],
}


def environment(env: dict, mode: str) -> None:
    """Require a single compatible profile, lock and software inventory."""
    strict = mode in STRICT or mode == "synthetic-gpu"
    gpu = strict or mode.endswith("-cuda")
    torch = "2.5.1+cu121" if gpu else ("2.5.1" if env["system"] == "Darwin" else "2.5.1+cpu")
    versions = {"numpy": "2.4.4", "scipy": "1.17.1", "scikit-learn": "1.7.1",
                "h5py": "3.14.0", "rasterio": "1.4.3", "threadpoolctl": "3.6.0",
                "joblib": "1.5.3", "packaging": "26.2", "torch": torch}
    need(env["mode"] == mode and env["device"] == ("cuda" if gpu else "cpu")
         and env["profile"] == ("reference" if strict else "portable")
         and env["deterministic"] is True and env["versions"] == versions
         and env["python"] == "3.11.15" and env["threads"] == 2
         and env["cublas"] == ":4096:8" and env["matmul"] == "highest"
         and all(0 < p["num_threads"] <= 2 for p in env["pools"]), "Run environment mismatch")
    if gpu:
        need(env["system"] == "Windows" and env["architecture"] == "AMD64"
             and env["cuda"] == "12.1" and env["cudnn"] == 90100 and env["gpu"]
             and (not strict or env["gpu"] == "NVIDIA GeForce RTX 4080")
             and env["allocator_fraction"] == (.12 if strict else .5), "GPU profile mismatch")
    else:
        need(all(env[k] is None for k in ("gpu", "cudnn", "cuda", "allocator_fraction", "driver_api")),
             "Unexpected GPU metadata")
    runtime = [*ROOT.glob("insar_stformer/**/*.py"), ROOT/"run.py", ROOT/"uv.lock",
               ROOT/".python-version", ROOT/"pyproject.toml", ROOT/"insar_stformer/products.json",
               ROOT/"insar_stformer/protocol.json"]
    need(env["code"] == {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in runtime}, "Different software or lock")


def support(p: dict, role: str, origin: str, kind: str) -> dict:
    """Build the full receipt from the immutable native calendar, without arrays."""
    row, = [r for r in p["calendar"] if r["role"] == role and r["origin"] == origin]
    field = "x_" if kind == "history" else "y_"
    left, right = row[field+"left"], row[field+"right"]
    first, last = left[0], right[-1]
    gaps = p["name"] == "marand"
    return dict(source=p["name"], origin=origin, role=role, kind=kind, version=p["version"],
                first=first, last=last, ticks=row[field+"ticks"], core=p["core"],
                left=left, right=right, gap_first=first if gaps else None,
                gap_last=last-1 if gaps else None, support_from=p["dates"][first],
                support_to=p["dates"][last])


def direction(v: float) -> str:
    return "win" if v > c.EPS else "loss" if v < -c.EPS else "tie"


def tables(base: Path, role: str, rows: list, mode: str) -> dict:
    """Recompute counts, strict decisions and both CSVs from the recorded windows."""
    products, methods, contrasts = {}, [], []
    for s in meta.SOURCES:
        counts = Counter()
        for row in (r for r in rows if r["source"] == s):
            z = row["stats"]
            keys = [s, row["origin"]]
            for name, data in z["methods"].items():
                methods.append([*keys, name, len(data["seeds"]), z["history"], z["n"],
                                data["net"], data["step"], data["bias"]])
            for family in ("primary", "secondary"):
                for tag, detail in z[family].items():
                    a, b = (c.CANDIDATE, tag) if family == "primary" else tag.split(" vs ")
                    for m in c.M:
                        v = detail[m]["gain"]
                        label = direction(v)
                        if family == "primary":
                            counts[label] += 1
                        contrasts.append([*keys, family, a, b, m, v, label])
        need(sum(counts.values()) == 184, "Incomplete primary results")
        products[s] = dict(eligible=True, conjunction="pass" if counts["win"] == 184 else "fail",
                           **{k: counts[k] for k in ("win", "tie", "loss")})
    for name, cols, expected in [
        ("methods", "source,origin,method,runs,history,n,net_mm,step_mm,bias_mm", methods),
        ("contrasts", "source,origin,family,candidate,reference,metric,gain_mm,direction", contrasts),
    ]:
        with (base/f"{role}-{name}.csv").open(encoding="utf8", newline="") as f:
            reader = csv.reader(f)
            need(next(reader, []) == cols.split(",") and
                 sorted(reader) == sorted([list(map(str, row)) for row in expected]),
                 "CSV disagrees with window scores")
    return dict(role=role, mode=mode, products=products,
                conjunction=c.combine(*(products[s]["conjunction"] for s in meta.SOURCES)),
                history=sum(w["stats"]["history"] for w in rows),
                scored=sum(w["stats"]["n"] for w in rows),
                reference_replay=role == "test" and mode == "replay", new_blind_test=False)


def reference(rows: list, role: str, record: dict, strict: bool) -> None:
    """Check agreement independently of the run's own 'matched' flag."""
    ref = meta.locked("reference/"+role+".json", report.PINS[role])
    counts = Counter()
    matched, worst = True, 0.0

    def visit(a, b, key):
        nonlocal matched, worst
        need(type(a) is type(b), "Changed reference type")
        if isinstance(b, dict):
            need(a.keys() == b.keys(), "Reference fields")
            for k in b:
                visit(a[k], b[k], k)
        elif isinstance(b, list):
            for x, y in zip(a, b, strict=True):
                visit(x, y, key)
        elif isinstance(b, float):
            need(math.isfinite(a), "Non-finite comparison")
            counts["floats"] += 1
            worst = max(worst, abs(a-b))
            matched &= abs(a-b) <= 1e-9
            if key == "gain":
                counts["directions"] += 1
                matched &= direction(a) == direction(b)
        else:
            counts["exact_fields"] += 1
            matched &= a == b

    actual = [{**r, "stats": {k: v for k, v in r["stats"].items() if k != "status"}} for r in rows]
    visit(actual, ref["windows"], "")
    need(record["reference_sha256"] == report.PINS[role] and record["upstream_sha256"] == ref["upstream"]
         and record["tolerance"] == 1e-9 and record["matched"] is matched
         and bool(record["first_differences"]) != matched and (matched or not strict)
         and record["worst"]["abs"] == worst and counts["directions"] == 472
         and all(record["counts"][k] == v for k, v in counts.items()), "Reference comparison differs")


def audit(base: Path, manifest: dict) -> None:
    """Bind each event and decision to a closed set of manifest members."""
    mode = manifest["mode"]
    need(mode in SYNTHETIC | STRICT | {"portable", "portable-cuda"}
         and manifest["new_blind_test"] is False, "Unsupported run")
    artificial = mode in SYNTHETIC
    roles = ["validation", "test"] if artificial or mode == "replay" else ["validation"]
    need(set(manifest["results"]) == set(roles), "Stage inventory")
    files = set(manifest["files"])
    consumed = set()

    def read(filename):
        need(filename in files, f"Missing receipt {filename}")
        consumed.add(filename)
        return json.loads((base/filename).read_bytes())

    env = read("environment.json")
    environment(env, mode)
    started, finished = map(datetime.fromisoformat, (env["started"], manifest["finished"]))
    need(started <= finished and 0 < manifest["seconds"] < math.inf, "Invalid duration")
    sources = read("sources.json")
    products = {s: meta.entry(s, artificial) for s in meta.SOURCES}
    if artificial:
        need(sources == {"synthetic": True}, "Artificial identity")
    else:
        need(set(sources) == set(products), "Source inventory")
        for s, p in products.items():
            name = meta.FILENAMES[s]
            spec = {k: p["inputs"][name][k] for k in ("url", "bytes", "sha256", "md5")}
            need(sources[s] in [dict(**spec, name=name, acquisition=a)
                                for a in ("verified-local", "downloaded")], "Source mismatch")
    number, previous = 0, started

    def event(kind_name, **expected):
        nonlocal number, previous
        number += 1
        row = read(f"{number:03d}-{kind_name}.json")
        when = datetime.fromisoformat(row["time"])
        need(previous <= when <= finished, "Event outside run or reversed clock")
        previous = when
        need(row["action"] == kind_name and all(row[k] == v for k, v in expected.items()),
             f"Inconsistent event {number}")
        return row

    def receive(kind, source, origin, role):
        p = products[source]
        event("request", support=support(p, role, origin, kind))
        row = event("received", kind=kind, source=source, origin=origin, role=role)
        r, stop, col, end = p["core"]
        n, obs = row["n"], row["observed"]
        need(type(n) is int and 0 < n <= (stop-r)*(end-col) and HEX.fullmatch(row["ids"])
             and (obs is None if kind == "history" else type(obs) is int and 0 < obs <= n),
             "Invalid received population")
        if artificial:
            index = next(i for i,r in enumerate(p["calendar"]) if r["origin"] == origin)
            histories, scored = COHORTS[source][index]
            need(n == histories and (kind == "history" or obs == scored),
                 "Artificial population mismatch")
            pins = row["array_sha256"]
            fields = {"ids", "supervision", "y"} if kind == "label" else {
                "ids", "rows", "cols", "lon", "lat", "group", "x"}
            need(set(pins) == fields and all(HEX.fullmatch(p) for p in pins.values())
                 and pins["ids"] == row["ids"], "Artificial array fingerprints")
        else:
            need("array_sha256" not in row, "Mixed input identities")
        return row

    def dates(s, role):
        return [r["origin"] for r in products[s]["calendar"] if r["role"] == role]

    for s in meta.SOURCES:
        for t in dates(s, "train"):
            h = receive("history", s, t, "train")
            lab = receive("label", s, t, "train")
            need(h["ids"] == lab["ids"] and h["n"] == lab["n"], "Training cohort mismatch")
        fit = event("fitted", source=s, fits=36, steps=96)
        losses = read(s+"-losses.json")
        need(HEX.fullmatch(fit["state"]) and 0 <= fit["fit_seconds"] <= manifest["seconds"] and
             set(losses) == {f"{a}.{seed}" for a in ARMS for seed in (42, 123, 2026)}
             and all(len(v) == 96 and all(math.isfinite(x) and x >= 0 for x in v)
                     for v in losses.values()), "Training inventory")

    for role in roles:
        windows = [(s, dates(s, role)[j]) for j in range(2) for s in meta.SOURCES]
        seals = []
        for s, t in windows:
            h = receive("history", s, t, role)
            seal = event("sealed", source=s, origin=t, role=role, ids=h["ids"], n=h["n"],
                         methods=51, runs=99)
            need(HEX.fullmatch(seal["matrix_sha256"]) and HEX.fullmatch(seal["group"])
                 and (not artificial or h["array_sha256"]["group"] == seal["group"]),
                 "Forecast seal mismatch")
            seals.append({k: seal[k] for k in ("ids","n","group","methods","runs","matrix_sha256")})
        event("joint", role=role, matrices=seals)
        rows = read(role+"-windows.json")
        need([(r["source"], r["origin"]) for r in rows] == windows, "Window calendar")
        for (s, t), seal, row in zip(windows, seals, rows, strict=True):
            labels = receive("label", s, t, role)
            stats = row["stats"]
            if artificial:
                need(stats["blocks"] == stats["coverage"]["blocks25"] == 4
                     and stats["coverage"]["smallest_history_block"] == 100,
                     "Artificial grid block counts")
            need(labels["ids"] == seal["ids"] and labels["n"] == seal["n"] == stats["history"]
                 and stats["n"] == labels["observed"] and stats["status"] == "replay_arithmetic",
                 "Window vs scoring population")
            event("scored", source=s, origin=t, role=role, n=stats["n"])
        for row in json.loads((base/(role+"-windows.json")).read_bytes(), parse_float=report.Decimal):
            report.compare(row)
        for name in ("methods", "contrasts"):
            path = f"{role}-{name}.csv"
            need(path in files, "Missing output table")
            consumed.add(path)
        decision = tables(base, role, rows, "synthetic" if artificial else mode)
        need(read(role+"-decision.json") == decision, "Recomputed decision mismatch")
        matched = None
        if not artificial:
            check = read(role+"-comparison.json")
            reference(rows, role, check, mode in STRICT)
            decision["check"] = check
            matched = check["matched"]
        need(manifest["results"][role] == decision, "Final decision mismatch")
        event("audit", role=role, matched=matched, conjunction=decision["conjunction"])
    need(files == consumed, "Unexpected run files")
