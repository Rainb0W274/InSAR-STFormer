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


def compare(w):
    """Independently average seed losses before pairing the two methods."""
    z = w["stats"]
    methods = z["methods"]
    check(z["coverage"]["passed"] and len(methods) == 51 and len(z["primary"]) == 46
          and len(z["secondary"]) == 13, "Incomplete support or roster")
    mean = {}
    n = 0
    for name, data in methods.items():
        seeds = data["seeds"]
        expected = [43] if name == "hgb" else [None] if len(seeds) == 1 else [42, 123, 2026]
        check([s["seed"] for s in seeds] == expected, "Seed identifiers")
        n += len(seeds)
        for m in KEYS:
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
                check(abs(gain-scores[m]["gain"]) <= TOL and (gain > EPS) == scores[m]["win"],
                      "Inconsistent contrast")
                if family == "primary":
                    wins += gain > EPS
                    losses += gain < -EPS
        totals.append((mean["F.LM", m], wins, losses, 46-wins-losses))
    return totals


def build(run: Path | None):
    mode, roles = "bundled aggregates", list(PINS)
    if run:
        run = run.resolve(strict=True)
        sys.path.insert(0, str(ROOT))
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
</style><main><small>InSAR-STFormer / FIXED ARCHIVE / """ + html.escape(mode) + """</small>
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
