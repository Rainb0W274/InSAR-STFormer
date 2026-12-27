"""Report all contrasts. Published outcomes are read only after scoring each stage."""
from __future__ import annotations

import csv
import io
import math
from collections import Counter

from . import contract as c, score
from .meta import PLAN_PIN, SOURCES, locked, need

REF_PINS = {"validation": "b46d3d58f9adef9eae1dc8632a8acd18e42e435a37115f78fb092fa391e88725",
            "test": "5b601ecc27afcb5bb86ca0d07e7e79fff2a2000e5e581c2a1587a6fe00031e14"}
TOL = 1e-9


def direction(x: float) -> str:
    return "win" if x > c.EPS else "loss" if x < -c.EPS else "tie"


def compare(actual, expected) -> dict:
    """Account for every field, including tiny differences crossing a decision boundary."""
    counts = Counter()
    worst = {"abs": 0., "where": None}
    mismatches = []

    def mismatch(key, kind):
        counts[kind] += 1
        if len(mismatches) < 10:
            mismatches.append([key, kind])

    def visit(a, b, key):
        if type(a) is not type(b):
            mismatch(key, "type")
        elif isinstance(b, dict):
            if a.keys() != b.keys():
                mismatch(key, "fields")
            for k in b:
                if k in a:
                    visit(a[k], b[k], key+"/"+k)
        elif isinstance(b, list):
            if len(a) != len(b):
                mismatch(key, "length")
            for i, (x, y) in enumerate(zip(a, b)):
                visit(x, y, key+"/"+str(i))
        elif isinstance(b, float):
            need(math.isfinite(a) and math.isfinite(b), "Invalid comparison")
            counts["floats"] += 1
            if abs(a-b) > worst["abs"]:
                worst.update(abs=abs(a-b), where=key)
            if abs(a-b) > TOL:
                mismatch(key, "outside_tolerance")
            if key.endswith("/gain"):
                counts["directions"] += 1
                if direction(a) != direction(b):
                    mismatch(key, "changed_direction")
        else:
            counts["exact_fields"] += 1
            if a != b:
                mismatch(key, "value")

    visit(actual, expected, "")
    return dict(matched=not mismatches, worst=worst, counts=dict(counts),
                first_differences=mismatches, tolerance=TOL)


def reference(rows, role: str) -> dict:
    ref = locked(f"reference/{role}.json", REF_PINS[role])
    need(ref["role"] == role and ref["protocol"] == PLAN_PIN, "Wrong comparison record")
    actual = [dict(source=w["source"], origin=w["origin"],
                   stats={k: v for k, v in w["stats"].items() if k != "status"}) for w in rows]
    report = compare(actual, ref["windows"])
    report.update(reference_sha256=REF_PINS[role], upstream_sha256=ref["upstream"])
    return report


def _csv(rows, columns):
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode("utf8")


def report(log, role: str, rows: list, mode: str) -> dict:
    """Separate software agreement, support and the strict scientific conjunction."""
    need(len(rows) == 4 and [w["source"] for w in rows] == list(SOURCES)*2,
         "Incomplete paired schedule")
    products, methods, contrasts = {}, [], []
    for source in SOURCES:
        pair = [w for w in rows if w["source"] == source]
        eligible = all([score._check_report(w["stats"], i) for i, w in enumerate(pair)])
        diffs = {ref: [] for ref in c.REFS}
        counts = Counter()
        for w in pair:
            z = w["stats"]
            where = dict(source=source, origin=w["origin"])
            for name, v in z["methods"].items():
                methods.append(dict(**where, method=name, runs=len(v["seeds"]), history=z["history"],
                                    n=z["n"], net_mm=v["net"], step_mm=v["step"], bias_mm=v["bias"]))
            for family in ("primary", "secondary"):
                for name, record in z[family].items():
                    if family == "primary":
                        a, b = c.CANDIDATE, name
                        diffs[b].append([record[m]["gain"] for m in c.M])
                    else:
                        a, b = score.SECOND[name]
                    for m in c.M:
                        gain = record[m]["gain"]
                        outcome = direction(gain)
                        if family == "primary":
                            counts[outcome] += 1
                        contrasts.append(dict(**where, family=family, candidate=a, reference=b,
                                              metric=m, gain_mm=gain, direction=outcome))
        products[source] = dict(eligible=eligible, conjunction=c.decision(diffs, eligible),
                                **{k: counts[k] for k in ("win", "loss", "tie")})
    rule = c.combine(*(products[s]["conjunction"] for s in SOURCES))
    status = dict(role=role, mode=mode, products=products, conjunction=rule,
                  history=sum(w["stats"]["history"] for w in rows),
                  scored=sum(w["stats"]["n"] for w in rows),
                  reference_replay=role == "test" and mode == "replay", new_blind_test=False)
    log.save(f"{role}-windows.json", rows)
    log.save(f"{role}-methods.csv", _csv(methods, [
        "source", "origin", "method", "runs", "history", "n", "net_mm", "step_mm", "bias_mm"]))
    log.save(f"{role}-contrasts.csv", _csv(contrasts, [
        "source", "origin", "family", "candidate", "reference", "metric", "gain_mm", "direction"]))
    log.save(f"{role}-decision.json", status)
    if mode != "synthetic":
        status["check"] = reference(rows, role)
        log.save(f"{role}-comparison.json", status["check"])
    return status
