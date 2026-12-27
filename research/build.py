"""Derive the chart data and MAE checks from the two frozen aggregate archives."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from decimal import Decimal, getcontext
from pathlib import Path
from xml.sax.saxutils import escape

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(ROOT))
import graphics
import report as audit_report

getcontext().prec = 42
PINS = {
    "protocol.json": "2043474c5c4f7240510b7e0258ed02f18195076d0de27f5d1475541f3c2b6906",
    "reference/validation.json": "b46d3d58f9adef9eae1dc8632a8acd18e42e435a37115f78fb092fa391e88725",
    "reference/test.json": "5b601ecc27afcb5bb86ca0d07e7e79fff2a2000e5e581c2a1587a6fe00031e14",
}
EPS = Decimal("1e-10")
TOL = Decimal("1e-9")


def need(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def read(name: str) -> dict:
    """Accept the three known aggregate inputs only, independent of training code."""
    path = ROOT/"insar_stformer"/name
    need(path.is_file() and path.resolve() == path, "Missing or redirected input")
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == PINS[name], "Changed aggregate input")
    return json.loads(raw, parse_float=Decimal)


def write(path: Path, body: str) -> None:
    with path.open("x", encoding="utf8", newline="\n") as f:
        f.write(body)


def csv_file(path: Path, rows: list[dict]) -> None:
    with path.open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def mean(rows: list[dict], k: str) -> Decimal:
    return sum(Decimal(r[k]) for r in rows)/len(rows)


def decompose(w: dict) -> tuple[list[dict], dict]:
    """Calculate the two nonnegative remainders in mm per run before averaging."""
    stats = w["stats"]
    output, groups = [], {}
    for name, d in stats["methods"].items():
        parts = []
        for r in d["seeds"]:
            a, b, p = (Decimal(r[k]) for k in ("net", "bias", "step"))
            values = dict(net_mm=a, step_mm=p, bias_mm=b, abs_bias_mm=abs(b),
                          four_step_mm=4*p, R_mm=a-abs(b), T_mm=4*p-a)
            need(min(values["R_mm"], values["T_mm"]) >= -TOL, "Triangle inequality failed")
            need(abs(sum(r[k] for k in ("region","between","within"))-r["mse"]) <= TOL,
                 "MSE decomposition failed")
            parts.append(values)
            output.append(dict(source=w["source"], origin=w["origin"],
                               method=name, seed=r["seed"], **values))
        groups[name] = {k: mean(parts, k) for k in parts[0]}
        for m in ("net", "step"):
            need(abs(groups[name][m+"_mm"]-d[m]) <= TOL, "Seed average changed")
    need(len(output) == 99 and len(groups) == 51, "Method inventory")
    return output, groups


def check_window(w: dict, schedule: dict) -> tuple[list, list, list]:
    """Independently recompute the 118 paired directions per origin from seed summaries."""
    audit_report.compare(w)
    records, groups = decompose(w)
    pairs, cells = [], []
    z = w["stats"]
    need(z["coverage"]["passed"], "Incomplete support")
    for family, controls in schedule.items():
        for candidate, reference in controls:
            tag = reference if family == "primary" else f"{candidate} vs {reference}"
            stats = z[family][tag]
            context = dict(source=w["source"], origin=w["origin"], family=family,
                           candidate=candidate, reference=reference)
            delta = {k: groups[reference][k]-groups[candidate][k] for k in groups[candidate]}
            for metric in ("net", "step"):
                gain = delta[metric+"_mm"]
                state = stats[metric]
                need(abs(gain-state["gain"]) <= TOL and (gain > EPS) == state["win"],
                     "Contrast drift")
                direction = "win" if gain > EPS else "loss" if gain < -EPS else "tie"
                cells.append(dict(**context, metric=metric, gain_mm=state["gain"],
                                  direction=direction, block_wins=state["block_wins"],
                                  blocks=z["blocks"], low_mm=state["low"], high_mm=state["high"]))
            need(abs(delta["net_mm"]-delta["abs_bias_mm"]-delta["R_mm"]) < TOL and
                 abs(delta["net_mm"]-delta["four_step_mm"]+delta["T_mm"]) < TOL,
                 "MAE accounting failed")
            pairs.append(dict(**context, net_gain_mm=delta["net_mm"],
                              four_step_gain_mm=delta["four_step_mm"],
                              abs_bias_gain_mm=delta["abs_bias_mm"],
                              R_difference_mm=delta["R_mm"], T_difference_mm=delta["T_mm"]))
    return records, pairs, cells


def matched(w: dict) -> dict:
    """Account for changes in spatial support and loss separately, on the scored set."""
    stats = w["stats"]
    methods = stats["methods"]
    left, right = (methods[k] for k in ("F.G", "F.LM"))
    keys = ("region", "between", "within", "mse", "net", "bias")
    for method in (left, right):
        need([s["seed"] for s in method["seeds"]] == [42, 123, 2026], "Seed order")
        for k in keys:
            need(abs(mean(method["seeds"], k)-method[k]) <= TOL, "Matched mean")
    deltas = []
    for a, b in zip(left["seeds"], right["seeds"], strict=True):
        d = {k: a[k]-b[k] for k in keys}
        need(abs(d["region"]+d["between"]+d["within"]-d["mse"]) <= TOL,
             "Matched squared-error identity")
        deltas.append(d)
    change = {k: mean(deltas, k) for k in keys}
    contrast = stats["primary"]["F.G"]["net"]
    need(abs(change["net"]-contrast["gain"]) <= TOL and
         0 <= contrast["block_wins"] <= stats["blocks"] and
         contrast["low"] <= contrast["high"], "Paired comparison")
    obs = -methods["zero"]["bias"]
    need(abs(obs+mean(methods["zero"]["seeds"], "bias")) <= TOL, "Zero control")
    row = dict(source=w["source"], origin=w["origin"], history=stats["history"],
               scored=stats["n"], reference="F.G", candidate="F.LM",
               observed_mean_mm=obs, candidate_mean_mm=obs+right["bias"],
               candidate_bias_mm=right["bias"], region_gain_mm2=change["region"],
               between_gain_mm2=change["between"], within_gain_mm2=change["within"],
               total_gain_mm2=change["mse"], net_gain_mm=change["net"],
               low_mm=contrast["low"], high_mm=contrast["high"],
               block_wins=contrast["block_wins"], blocks=stats["blocks"])
    for seed, delta in zip((42, 123, 2026), deltas, strict=True):
        for name, key in (("within_mm2", "within"), ("total_mm2", "mse"), ("net_mm", "net")):
            row[f"gain_{seed}_{name}"] = delta[key]
    return row


def collect() -> tuple[dict, dict]:
    """Draw from the original summaries and a checked four-row diagnostic."""
    spec = read("protocol.json")
    p = spec["primary"]
    roster = {"primary": [(p["candidate"], b) for b in p["controls_43"]+p["controls_other"]],
              "secondary": spec["secondary"]["comparisons"]}
    data = {}
    tables = {"runs.csv": [], "pairs.csv": [], "contrasts.csv": []}
    for role, expected in [("validation", 318), ("test", 222)]:
        archive = read(f"reference/{role}.json")
        need(archive["protocol"] == PINS["protocol.json"] and archive["role"] == role,
             "Wrong archive or role")
        windows = sorted(archive["windows"], key=lambda v: (v["source"] != "ncp", v["origin"]))
        expected_order = [(s, row[1]) for s in ("ncp","marand")
                          for row in spec["datasets"][s]["calendar"] if row[0] == role]
        need([(w["source"], w["origin"]) for w in windows] == expected_order, "Wrong time support")
        data[role] = windows
        rows = []
        for window in windows:
            runs, pairs, cells = check_window(window, roster)
            rows.extend(cells)
            if role == "test":
                tables["runs.csv"].extend(runs)
                tables["pairs.csv"].extend(pairs)
        primary = [r for r in rows if r["family"] == "primary"]
        need(len(rows) == 472 and len(primary) == 368 and
             sum(r["direction"] == "win" for r in primary) == expected and
             not any(r["direction"] == "tie" for r in primary), "Decision changed")
        tables["contrasts.csv"].extend(dict(role=role, **r) for r in rows)
    later = data["test"]
    diag = [matched(w) for w in later]
    tables["matched.csv"] = diag
    charts = {"01_design": graphics.design(data["validation"]),
              "02_primary": graphics.contrasts(later, roster["primary"], "primary"),
              "03_secondary": graphics.contrasts(later, roster["secondary"], "secondary"),
              "04_errors": graphics.errors(later), "overview": graphics.gains(diag),
              "bias": graphics.bias(diag)}
    return charts, tables


def author_text(path: str, tag: str, change: str | None) -> tuple[str, str]:
    """Use the credit printed in the editable text, or substitute a requested author."""
    lines = (BASE/path).read_text(encoding="utf8").splitlines()
    need(lines[2].startswith(tag), "Missing report credit")
    author = change or lines[2][len(tag):]
    need(0 < len(author) <= 100 and author.isprintable()
         and not any(c in author for c in "<>\\[]*_|`"), "Invalid display name")
    lines[2] = tag+author
    return "\n".join(lines)+"\n", author


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory outside source")
    parser.add_argument("--pdf", action="store_true", help="also use the optional PDF environment")
    parser.add_argument("--author", help="English report credit")
    parser.add_argument("--author-zh", help="Chinese summary credit")
    args = parser.parse_args()
    need(bool(args.author) == bool(args.author_zh), "Supply both credits together")
    out = args.out.resolve()
    need(not out.is_relative_to(ROOT), "Write outside the package")
    report, author = author_text("report.md", "> Author   /   ", args.author)
    chinese, _ = author_text("SUMMARY.zh.md", "署名　", args.author_zh)
    charts, tables = collect()
    out.mkdir(parents=True, exist_ok=False)
    (out/"figures").mkdir()
    (out/"tables").mkdir()
    write(out/"report.md", report)
    write(out/"SUMMARY.zh.md", chinese)
    for key, chart in charts.items():
        chart.svg(out/"figures"/(key+".svg"), escape(author))
    for key, rows in tables.items():
        csv_file(out/"tables"/key, rows)
    if args.pdf:
        import typeset
        typeset.render(report, author, charts, out/"report.pdf")
    print("Checked 944 contrasts, 396 later runs and 236 later net pairs. "
          "Wrote six SVGs and four tables including the four matched comparisons.")


if __name__ == "__main__":
    main()
