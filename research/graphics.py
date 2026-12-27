"""Vector figures for the published tables. Render the same geometry in SVG and PDF."""
from __future__ import annotations

from html import escape
from pathlib import Path

INK, GREY, TEAL, RED = "#142f42", "#475e6e", "#00695d", "#aa3921"
PALE, PEACH, GRID = "#d4efe7", "#f9e0d5", "#dce4e7"
PAPER = "#f4f7f8"
WIDTH = 500
OBS = "NCP uses vertical estimates from ascending data. Marand uses descending line of sight (LOS)."


class Chart:
    """A neutral coordinate space in points, measured from the top left."""
    def __init__(self, title: str, description: str, height: float):
        self.title, self.description, self.height = title, description, height
        self.parts = []
        self.rect(0, 0, WIDTH, height, "#ffffff")

    def rect(self, x, y, width, height, color):
        if min(x, y, width, height) < 0 or x+width > WIDTH+.01 or y+height > self.height+.01:
            raise ValueError("Outside chart")
        self.parts.append(("rect", x, y, width, height, color))

    def text(self, x, y, value, size=8, color=INK, bold=False, align="start"):
        self.parts.append(("text", x, y, str(value), size, color, bold, align))

    def svg(self, path: Path, credit: str) -> None:
        """Write a self-contained chart. No external stylesheet or font calls."""
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {self.height}" '
               f'width="{WIDTH*2}" height="{self.height*2}" role="img" aria-labelledby="title desc">',
               f'<title id="title">{escape(self.title)}</title>',
               f'<desc id="desc">{escape(self.description)}</desc>',
               f'<metadata>{credit} / InSAR-STFormer 1.0.0 / CC BY 4.0 / https://creativecommons.org/licenses/by/4.0/</metadata>',
               '<g font-family="DejaVu Sans, Verdana, Arial, sans-serif">']
        for kind, *item in self.parts:
            if kind == "rect":
                x, y, w, h, color = item
                out.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" '
                           f'fill="{color}"/>')
            else:
                x, y, val, size, color, bold, align = item
                out.append(f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" '
                           f'font-weight="{700 if bold else 400}" text-anchor="{align}">'
                           f'{escape(val)}</text>')
        out.append("</g></svg>")
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write("\n".join(out)+"\n")

    def draw(self, canvas) -> None:
        """Draw selectable vector labels into the supplied ReportLab canvas."""
        from reportlab.lib.colors import HexColor
        for kind, *item in self.parts:
            if kind == "rect":
                x, y, w, h, color = item
                canvas.setFillColor(HexColor(color))
                canvas.rect(x, self.height-y-h, w, h, fill=1, stroke=0)
            else:
                x, y, val, size, color, bold, align = item
                canvas.setFillColor(HexColor(color))
                canvas.setFont("Head" if bold else "Label", size)
                draw = {"start": canvas.drawString, "middle": canvas.drawCentredString,
                        "end": canvas.drawRightString}[align]
                draw(x, self.height-y, val)


def names(windows: list) -> list[str]:
    return [("NCP" if w["source"] == "ncp" else "Marand")+" "+w["origin"][:4]
            for w in windows]


def design(windows: list) -> Chart:
    chart = Chart("Four ways of preserving the regional mean",
                  "Development net MAEs at each origin, grouped by block correction.", 211)
    chart.text(1, 12, "DEVELOPMENT   /   NET MAE IN mm", 9, INK, True)
    chart.text(499, 12, "Columns give the within-block source", 8, GREY, align="end")
    for i, name in enumerate(["Block-centered training", "Region-centered training"]):
        chart.text(191+206*i, 34, name, 9.2, INK, True, "middle")
    for i, label in enumerate([("Retain", "block means"), ("Correct", "block means")]):
        y = 42+76*i
        chart.text(2, y+31, label[0], 9, INK, True)
        chart.text(2, y+44, label[1], 9, INK, True)
        for j, method in enumerate((("F.L", "F.LC"), ("F.LM", "F.G"))[i]):
            x = 90 + 206*j
            chosen = method == "F.LM"
            chart.rect(x, y, 202, 72, PALE if chosen else PAPER)
            chart.text(x+9, y+16, method, 10.5, TEAL if chosen else INK, True)
            if chosen:
                chart.text(x+193, y+16, "FROZEN CANDIDATE", 7.7, TEAL, True, "end")
            for k, (label, w) in enumerate(zip(names(windows), windows, strict=True)):
                dx, dy = x+9+100*(k//2), y+36+22*(k%2)
                chart.text(dx, dy, label, 7.2, GREY)
                chart.text(dx+84, dy, f'{w["stats"]["methods"][method]["net"]:.3f}',
                           8.8, INK, True, "end")
    chart.text(1, 205, OBS, 7.7, GREY)
    return chart


def signed(value) -> str:
    """Preserve the sign when a very small number cannot fit in the cell."""
    if abs(value) < .001 and value:
        return f"{value:+.5f}"
    return f"{value:+.3f}"


def contrasts(windows: list, pairs: list, family: str) -> Chart:
    """All signed gains. Hue indicates direction only. No clipping of extreme values."""
    primary = family == "primary"
    ht = 11.8 if primary else 14.6
    first = 55
    bottom = first+len(pairs)*ht
    chart = Chart("Primary differences" if primary else "Secondary differences",
                  "Gain in mm is the reference error minus the candidate error. Positive favors "
                  "the candidate. Exact decimal values are available in the comparison table.",
                  int(bottom)+43)
    label = "F.LM  /  PRIMARY CONTROLS" if primary else "SECONDARY PAIRS"
    chart.text(1, 10, label, 8.5, INK, True)
    chart.text(499, 10, "Gain in mm   |   positive favors "+("F.LM" if primary else "the first method"),
               8, GREY, False, "end")
    left = 101 if primary else 108
    col = (WIDTH-left)/8
    chart.rect(0, 18, WIDTH, 35, INK)
    chart.text(5, 42, "Reference" if primary else "First  /  Reference", 8, "#ffffff", True)
    for i, region in enumerate(names(windows)):
        x = left+2*i*col
        chart.text(x+col, 31.5, region, 8.4, "#ffffff", True, "middle")
        for j, metric in enumerate(["Net", "Step"]):
            chart.text(x+col*(j+.5), 45, metric, 7.5, "#e6f5f1", False, "middle")
    count = [0]*8
    for i, (a, b) in enumerate(pairs):
        y = first+i*ht
        label = b if primary else a+" / "+b
        chart.rect(0, y, left-1, ht-.5, PAPER if i%2 == 0 else "#edf1f4")
        chart.text(4, y+ht*.71, label, 7.6 if primary else 7.7, INK)
        for k, w in enumerate(windows):
            scores = w["stats"][family][b if primary else f"{a} vs {b}"]
            for j, metric in enumerate(("net", "step")):
                idx = 2*k+j
                entry = scores[metric]
                gain = entry["gain"]
                tie = abs(gain) <= 1e-10
                win = entry["win"]
                count[idx] += win
                fill = GRID if tie else PALE if win else PEACH
                ink = GREY if tie else TEAL if win else RED
                x = left+idx*col
                chart.rect(x, y, col-(1.6 if j else .45), ht-.5, fill)
                chart.text(x+col/2-.5, y+ht*.71, signed(gain), 7.35 if primary else 7.7,
                           ink, False, "middle")
    chart.text(4, bottom+11, "Wins", 8, INK, True)
    for i, n in enumerate(count):
        chart.text(left+(i+.5)*col, bottom+11, n, 8, INK, True, "middle")
    chart.text(4, bottom+25, "Magnitudes below 0.001 mm use five decimal places. Decisions use unrounded gains.",
               7.6, GREY)
    chart.text(4, bottom+37, OBS, 7.5, GREY)
    return chart


def errors(windows: list) -> Chart:
    chart = Chart("Forecast bias and net squared error",
                  "Each bar shows the regional, between-block and within-block percentages "
                  "of one forecast's mean squared error. Values at right give raw components.", 294)
    colors = ("#364e70", "#d3814b", "#128578")
    chart.text(0, 12, "SQUARED ERROR   /   SHARE OF EACH TOTAL", 8.4, INK, True)
    for j, name in enumerate(("Regional", "Between", "Within")):
        x = 262+81*j
        chart.rect(x, 4, 8, 8, colors[j])
        chart.text(x+12, 11, name, 8, GREY)
    chart.rect(0, 20, 500, 19, INK)
    for x, label in zip([3, 102, 147, 192, 268, 385, 440, 495],
                        ["Origin", "Model", "Bias", "MAE", "MSE, share", "Region", "Between", "Within"]):
        chart.text(x, 32.5, label, 7.9, "#ffffff", True,
                   "start" if x == 3 else "middle" if x == 268 else "end")
    for i, (name, w) in enumerate(zip(names(windows), windows, strict=True)):
        y = 41+54*i
        chart.rect(0, y, WIDTH, 52.5, PAPER if i%2 == 0 else "#ebf0f3")
        chart.text(3, y+12, name, 7.8, INK, True)
        for j, (method, label) in enumerate([("ridge", "D"), ("res_self", "F"), ("F.LM", "F.LM")]):
            d = w["stats"]["methods"][method]
            yy = y+12+j*17
            components = [d[k] for k in ("region", "between", "within")]
            x = 201
            for color, component in zip(colors, components, strict=True):
                width = 129*float(component/d["mse"])
                chart.rect(x, yy-7.5, width, 8.3, color)
                x += width
            data = [label, f'{d["bias"]:+.2f}', f'{d["net"]:.2f}', *[f"{v:.2f}" for v in components]]
            for x, val in zip([102,147,192,385,440,495], data, strict=True):
                chart.text(x, yy, val, 7.7, TEAL if j == 2 else INK, j == 2, "end")
    chart.text(1, 271, "Bias (forecast minus product) and MAE in mm. MSE terms in mm². Bars sum to 100%.",
               8, GREY)
    chart.text(1, 286, OBS, 7.7, GREY)
    return chart


def gains(rows: list) -> Chart:
    """Show within and full squared losses at the same scale, then absolute loss."""
    desc = ("F.G minus F.LM at four later origins. Both squared errors fell in all four. "
            "Net MAE fell twice. Only the NCP 2023 block resampling range excludes zero. ")
    desc += " ".join(f"{label} MAE gain {r['net_gain_mm']:+.6f} mm."
                     for label, r in zip(names(rows), rows, strict=True))
    chart = Chart("A local gain can disappear under absolute loss", desc, 267)
    chart.text(1, 13, "FOUR LATER FORECASTS", 10, INK, True)
    chart.text(499, 13, "F.G minus F.LM    /    positive favors F.LM", 8.3, GREY, False, "end")
    chart.rect(0, 23, 500, 36, INK)
    for x, line1, line2 in ((5, "Forecast", "origin"), (81, "Within blocks", "MSE gain, mm²"),
                            (176, "Scored sites", "MSE gain, mm²"),
                            (275, "Scored sites", "Net MAE gain, mm")):
        chart.text(x, 37, line1, 8.6, "#ffffff", True)
        chart.text(x, 51, line2, 8, "#dcecee")
    chart.text(493, 51, "Estimate", 8, "#dcecee", False, "end")
    x0, scale = 331, 280
    for i, (label, row) in enumerate(zip(names(rows), rows, strict=True)):
        y = 62 + 35*i
        chart.rect(0, y, WIDTH, 33.4, PAPER if not i % 2 else "#eaf0f3")
        chart.text(5, y+14, label, 8.1, INK, True)
        chart.text(5, y+26, "Vertical" if row["source"] == "ncp" else "LOS", 7.5, GREY)
        for x, field in [(81, "within_gain_mm2"), (176, "total_gain_mm2")]:
            v = float(row[field])
            if not 0 <= v <= 12:
                raise ValueError("MSE gain outside common chart limits")
            chart.rect(x, y+7, 78, 5, GRID)
            chart.rect(x, y+7, 6.5*v, 5, TEAL)
            chart.text(x, y+26, f"{v:+.4f}", 8.5, INK, True)
        lo, hi, net = (float(row[k]) for k in ("low_mm", "high_mm", "net_gain_mm"))
        if not -.2 <= min(lo, net) <= max(hi, net) <= .3:
            raise ValueError("MAE gain outside chart limits")
        col = TEAL if net > 0 else RED
        left, right = x0+scale*lo, x0+scale*hi
        chart.rect(x0-.4, y, .8, 33.4, "#788f99")
        chart.rect(left, y+16, right-left, 1.4, INK)
        for endpoint in (left, right):
            chart.rect(endpoint-.55, y+12, 1.1, 9, INK)
        chart.rect(x0+scale*net-2.8, y+13.9, 5.6, 5.6, col)
        chart.text(494, y+20, f"{net:+.6f}", 8.8, col, True, "end")
    for x in (81, 176):
        chart.text(x, 212, "0", 7.6, GREY)
        chart.text(x+78, 212, "12", 7.6, GREY, align="end")
    for tick in (-.2, 0, .3):
        chart.text(x0+scale*tick, 212, f"{tick:+.1f}" if tick else "0", 7.6, GREY, align="middle")
    chart.text(1, 231, "Squares show mean gains over seeds. Lines span the 2.5th to 97.5th percentiles of paired", 8.2, GREY)
    chart.text(1, 243, "spatial block resamples. Two ranges are narrower than the marker. Digits show arithmetic only.", 8.2, GREY)
    chart.text(1, 260, OBS, 7.7, INK, True)
    return chart


def bias(rows: list) -> Chart:
    """Reconstruct sample means using the archived zero control as a signed reference."""
    desc = "Mean net displacement at scored sites. "
    desc += " ".join(f"{label} product {r['observed_mean_mm']:+.3f} mm, "
                     f"forecast {r['candidate_mean_mm']:+.3f} mm."
                     for label, r in zip(names(rows), rows, strict=True))
    chart = Chart("Observed and forecast change at the same sites", desc, 207)
    chart.text(0, 11, "MEAN 360-DAY CHANGE   /   mm", 9.3, INK, True)
    for x, col, label in ((296, INK, "Product"), (383, TEAL, "F.LM forecast")):
        chart.rect(x, 4, 7, 7, col)
        if col == TEAL:
            chart.rect(x+1.8, 5.8, 3.4, 3.4, "#ffffff")
        chart.text(x+11, 11, label, 8.2, col, True)
    chart.rect(0, 20, WIDTH, 21, INK)
    chart.text(5, 34, "Origin", 8.1, "#ffffff", True)
    for x, label in ((375, "Product"), (436, "F.LM"), (495, "Bias")):
        chart.text(x, 34, label, 8.2, "#ffffff", True, "end")
    x0, scale = 222, 2.65
    for tick in (-50, -25, 0, 25):
        chart.text(x0+tick*scale, 34, str(tick), 8, "#ffffff", False, "middle")
    for i, (label, row) in enumerate(zip(names(rows), rows, strict=True)):
        y = 43+29*i
        obs, pred, diff = (float(row[k]) for k in
                           ("observed_mean_mm", "candidate_mean_mm", "candidate_bias_mm"))
        if not -50 <= min(obs, pred) <= max(obs, pred) <= 30:
            raise ValueError("Sample mean outside displacement scale")
        chart.rect(0, y, WIDTH, 27.5, PAPER if i < 2 else "#e8f1f4")
        chart.text(5, y+17, label, 8, INK, True)
        for tick in (-50, -25, 0, 25):
            chart.rect(x0+tick*scale-.4, y, .8, 27.5, "#879caa" if not tick else GRID)
        start, finish = x0+scale*obs, x0+scale*pred
        chart.rect(min(start, finish), y+13, abs(finish-start), 1.6, "#869ba7")
        chart.rect(start-3, y+10.8, 6, 6, INK)
        chart.rect(finish-3.7, y+10.1, 7.4, 7.4, TEAL)
        chart.rect(finish-1.8, y+12, 3.6, 3.6, "#ffffff")
        for x, v, color in ((375, obs, INK), (436, pred, TEAL), (495, diff, INK)):
            chart.text(x, y+17, f"{v:+.3f}", 8.2, color, x == 495, "end")
    chart.text(0, 172, OBS, 7.7, INK, True)
    chart.text(0, 187, "Bias is forecast minus product mean before rounding. Each point has equal weight within an origin.", 8, GREY)
    chart.text(0, 199, "NCP downward is negative. LOS shortening is assumed positive. Means use scored sites only.", 8, GREY)
    return chart
