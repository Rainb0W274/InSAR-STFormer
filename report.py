"""Recalculate the study tables from aggregate seeds. No package imports or ML required."""
from __future__ import annotations

import argparse
from decimal import Decimal, getcontext
import hashlib
import html
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from insar_stformer import contract
PINS = {"validation": "b46d3d58f9adef9eae1dc8632a8acd18e42e435a37115f78fb092fa391e88725",
        "test": "5b601ecc27afcb5bb86ca0d07e7e79fff2a2000e5e581c2a1587a6fe00031e14"}
EPS, TOL = Decimal("1e-10"), Decimal("1e-9")
getcontext().prec = 42
KEYS = ("net", "step")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def load(path: Path, pin: str):
    check(path.is_file() and path.resolve() == path, "Missing or redirected evidence")
    raw = path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == pin, "Changed evidence")
    return json.loads(raw, parse_float=Decimal)


def direction(value):
    return int(value > EPS) - int(value < -EPS)


def components(data):
    """Validate the per-seed spatial identities and their aggregates."""
    keys = ("region", "between", "within", "mse")
    for row in [*data["seeds"], data]:
        check(all(row[k] >= 0 for k in keys)
              and abs(sum(row[k] for k in keys[:3]) - row["mse"]) <= TOL
              and len(row["cumulative"]) == 4 and all(q >= 0 for q in row["cumulative"])
              and abs(row["cumulative"][-1] - row["net"]) <= TOL,
              "Invalid spatial or cumulative components")
    for k in keys:
        check(abs(sum(s[k] for s in data["seeds"])/len(data["seeds"]) - data[k]) <= TOL,
              "Spatial mean drift")
    for seed in data["seeds"]:
        check(abs(seed["bias"]**2 - seed["region"]) <= TOL, "Seed bias mismatch")
    for j, q in enumerate(data["cumulative"]):
        check(abs(sum(s["cumulative"][j] for s in data["seeds"])/len(data["seeds"]) - q)
              <= TOL, "Cumulative mean drift")


def paired(detail, left, right):
    """Broadcast singleton baselines exactly as in the frozen comparisons."""
    count = max(len(left), len(right))
    gains = [right[i % len(right)] - left[i % len(left)] for i in range(count)]
    check(len(detail["seeds"]) == count and len(detail["signs"]) == count
          and all(abs(x-y) <= TOL and direction(x) == direction(y) == sign
                  for x,y,sign in zip(gains, detail["seeds"], detail["signs"], strict=True))
          and abs(min(gains) - detail["minimum"]) <= TOL
          and abs(max(gains) - detail["maximum"]) <= TOL
          and Decimal(detail["low"]).is_finite() and Decimal(detail["high"]).is_finite()
          and detail["low"] <= detail["high"], "Invalid seed or interval evidence")


def factorial(z):
    """Check both paths through the two by two component substitutions."""
    check(set(z.get("factorial", {})) == {"D", "F"}, "Missing decomposition")
    for head in ("D", "F"):
        for m in KEYS:
            a,b,d,e = (z["methods"][head+"."+tag][m] for tag in ("L","LM","LC","G"))
            between, within = [a-b, d-e], [a-d, b-e]
            row = z["factorial"][head][m]
            check(abs(row["total"] - (a-e)) <= TOL
                  and abs(row["interaction"] - (between[1]-between[0])) <= TOL,
                  "Invalid factorial totals")
            for i,(k,values) in enumerate((("between",between), ("within",within))):
                check(abs(row["shares"][i]-sum(values)/2) <= TOL
                      and all(abs(x-y) <= TOL for x,y in zip(row[k], values, strict=True)),
                      "Invalid factorial path")


def compare(w):
    """Independently average seed losses before pairing the two methods."""
    z = w["stats"]
    methods = z["methods"]
    cov = z["coverage"]
    h, n, blocks = (z[k] for k in ("history", "n", "blocks"))
    b25, smallest = cov["blocks25"], cov["smallest_history_block"]
    check(all(type(k) is int for k in (h, n, blocks, b25, smallest))
          and 500 <= n <= h and 4 <= b25 <= blocks and 9 <= smallest <= h
          and b25 * 25 + blocks - b25 <= n and smallest * blocks <= h
          and cov == dict(history=h, n=n, blocks=blocks, blocks25=b25,
                          smallest_history_block=smallest, passed=True, reasons=[])
          and cov["passed"] is True, "Inconsistent coverage counts")
    check(set(methods) == set(contract.OUTPUTS) and set(z["primary"]) == set(contract.REFS)
          and set(z["secondary"]) == {f"{a} vs {b}" for a,b in contract.SECOND},
          "Incomplete roster")
    mean = {}
    n = 0
    for name, data in methods.items():
        seeds = data["seeds"]
        expected = [43] if name == "hgb" else [None] if name in contract.ONE else [42, 123, 2026]
        check([s["seed"] for s in seeds] == expected, "Seed identifiers")
        n += len(seeds)
        components(data)
        for row in [*seeds, data]:
            check(len(row["by_step"]) == 4 and all(x >= 0 for x in row["by_step"])
                  and abs(sum(row["by_step"]) - 4 * row["step"]) <= TOL,
                  "Step MAE inconsistent with four intervals")
        for i, value in enumerate(data["by_step"]):
            check(abs(sum(s["by_step"][i] for s in seeds)/len(seeds) - value) <= TOL,
                  "Interval means disagree with seeds")
        check(abs(sum(s["bias"] for s in seeds)/len(seeds) - data["bias"]) <= TOL,
              "Bias disagrees with seeds")
        for m in KEYS:
            check(data[m+"_seeds"] == [s[m] for s in seeds], "Wrong seed loss vector")
            values = [Decimal(s[m]) for s in seeds]
            check(all(v.is_finite() and v >= 0 for v in values), "Invalid loss")
            value = sum(values)/len(values)
            check(abs(value-data[m]) <= TOL, "Mean disagrees with seeds")
            mean[name, m] = value
    check(n == 99, "Missing seed summaries")
    totals = []
    for m in KEYS:
        wins = losses = 0
        for family in ("primary", "secondary"):
            for name, scores in z[family].items():
                a, b = ("F.LM", name) if family == "primary" else name.split(" vs ")
                gain = mean[b, m] - mean[a, m]
                check(abs(gain-scores[m]["gain"]) <= TOL
                      and direction(gain) == direction(scores[m]["gain"])
                      and (gain > EPS) is scores[m]["win"]
                      and 0 <= scores[m]["block_wins"] <= blocks,
                      "Inconsistent contrast")
                paired(scores[m], methods[a][m+"_seeds"], methods[b][m+"_seeds"])
                if family == "secondary" and a == "F.LM" and b in z["primary"]:
                    check(z["primary"][b][m] == scores[m], "Duplicate contrast disagreement")
                if family == "primary":
                    wins += gain > EPS
                    losses += gain < -EPS
        totals.append((mean["F.LM", m], wins, losses, 46-wins-losses))
    factorial(z)
    return totals


def build(run: Path | None):
    mode, roles = "bundled aggregates", list(PINS)
    if run:
        run = run.resolve(strict=True)
        import verify
        verify.check(run, "complete.json")
        rec = json.loads((run/"complete.json").read_bytes())
        mode = rec["mode"]
        check(mode in ("synthetic", "synthetic-gpu", "synthetic-cuda", "portable",
                       "portable-cuda", "development", "replay"),
              "Unknown run mode")
        if mode in ("portable", "portable-cuda", "development"):
            roles = ["validation"]
    plan = load(ROOT/"insar_stformer/protocol.json",
                "2043474c5c4f7240510b7e0258ed02f18195076d0de27f5d1475541f3c2b6906")
    primary = plan["primary"]
    roster = set(primary["controls_43"]+primary["controls_other"])
    expected = roster | {"F.LM"} | set(plan["secondary"]["extra"])
    pairs = {f"{a} vs {b}" for a,b in plan["secondary"]["comparisons"]}
    body = []
    print(mode)
    for role in roles:
        if run:
            name = role+"-windows.json"
            windows = load(run/name, rec["files"][name])
        else:
            windows = load(ROOT/"insar_stformer/reference"/(role+".json"), PINS[role])["windows"]
        calendar = {s: [r[1] for r in plan["datasets"][s]["calendar"] if r[0] == role]
                    for s in ("ncp", "marand")}
        check([(w["source"], w["origin"]) for w in windows] ==
              [(s, calendar[s][j]) for j in range(2) for s in calendar], "Calendar mismatch")
        rows, wins, losses = [], 0, 0
        for w in windows:
            z = w["stats"]
            check(set(z["methods"]) == expected and set(z["primary"]) == roster and
                  set(z["secondary"]) == pairs, "Roster mismatch")
            cells = compare(w)
            source = "NCP" if w["source"] == "ncp" else "Marand"
            for metric, (err, win, loss, tie) in zip(("Net", "Step"), cells):
                wins += win
                losses += loss
                print(source, w["origin"], metric, f"{err:.6f}", win, loss, tie)
                rows.append(f'<tr><td>{source}</td><td>{w["origin"]}</td><td>{z["n"]:,} / '
                            f'{z["history"]:,}</td><td>{metric}</td><td>{err:.4f}</td>'
                            f'<td><div class="bar"><i style="flex:{win}"></i>'
                            f'<b style="flex:{loss}"></b><em style="flex:{tie}"></em></div></td>'
                            f'<td>{win} / {loss} / {tie}</td></tr>')
        title = "Development · 开发期" if role == "validation" else "Later origins · 已见后期"
        summary = f"{wins} wins · {losses} losses · {368-wins-losses} ties"
        print(role, summary)
        body.append(f'<h2>{title}</h2><strong>{summary}</strong>'
                    '<div class="scroll"><table><thead><tr><th>Region</th><th>Origin</th>'
                    '<th>Scored / history</th><th>Metric</th><th>F.LM mm</th>'
                    '<th>46 controls</th><th>W / L / T</th></tr></thead>'
                    f'<tbody>{"".join(rows)}</tbody></table></div>')
    return html_page(mode, "".join(body))


def html_page(mode, body):
    scope = "ARTIFICIAL INPUTS" if mode.startswith("synthetic") else "FIXED ARCHIVE"
    return """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>InSAR-STFormer | Paired forecast errors</title><style>
body{max-width:1020px;margin:4vw auto;padding:0 4vw;color:#163047;background:#faf9f6;
font:16px/1.55 system-ui,sans-serif}h1{line-height:1.15;font-size:clamp(1.8rem,4vw,3.1rem)}
h2{margin:2rem 0 0}strong{font-size:1.2em}p{max-width:79ch}
.scroll{overflow:auto}table{width:100%;font-size:.9rem;font-variant-numeric:tabular-nums;
border-collapse:collapse;white-space:nowrap;margin:1rem 0}th,td{text-align:right;padding:.55em}
th{background:#14334b;color:white}td:first-child,th:first-child{text-align:left}
tr:nth-child(even){border-bottom:1px solid #c8d3d5}tr:nth-child(4n+1),tr:nth-child(4n+2){background:white}
.bar{display:flex;min-width:120px;height:12px;background:#d7dce1}
i{background:#007767}b{background:#ba472b}em{background:#a4acb7}
@media print{body{margin:auto;padding:0;font-size:12px}table{font-size:11px}*{print-color-adjust:exact}}
</style><main><small>InSAR-STFormer / """ + scope + " / " + html.escape(mode) + """</small>
<h1>How often did F.LM reduce forecast error?</h1>
<p>Each bar compares the same 46 controls at a single origin. Teal shows wins,
rust shows losses and grey shows ties. The rule requires all 368 wins per stage.
Secondary comparisons cannot change that decision.</p>
<p>绿色为改善，橙色为失利，灰色为平局。净量与分段误差分别报告。合成演练不构成实测证据。</p>
""" + body + """<p>Net uses the absolute error of the 360-day sum. Step averages the four
90-day absolute errors. Seed losses are averaged before comparison. Margin 1e−10 mm.
NCP represents vertical estimates. Marand measures line of sight.
Sites recur and time windows overlap. The counts are descriptive.</p>
<p>This page is recomputed from seed summaries. It does not establish a new blind test,
verify raw data processing or prove spatial transfer.</p></main></html>"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, help="completed directory, default is the bundled tables")
    parser.add_argument("--html", type=Path, help="new HTML file outside the run")
    args = parser.parse_args()
    page = build(args.run)
    if args.html:
        check(args.html.suffix.lower() == ".html" and
              (not args.run or not args.html.resolve().is_relative_to(args.run.resolve())),
              "Choose a new HTML file outside the recorded run")
        with args.html.open("x", encoding="utf8", newline="\n") as f:
            f.write(page+"\n")
