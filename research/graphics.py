"""Vector figures for the published tables. Render the same geometry in SVG and PDF."""
from __future__ import annotations

from html import escape
from pathlib import Path

INK, GREY, TEAL, RED = "#142f42", "#475e6e", "#00695d", "#aa3921"
PALE, PEACH, GRID = "#d4efe7", "#f9e0d5", "#dce4e7"
PAPER = "#f4f7f8"
WIDTH = 500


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
               f'<metadata>{credit} / InSAR-STFormer 0.19.0 / CC BY 4.0 / https://creativecommons.org/licenses/by/4.0/</metadata>',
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
                  "Development net MAEs at each origin, grouped by block correction.", 197)
    chart.text(1, 12, "DEVELOPMENT   /   NET MAE IN MM", 9, INK, True)
    chart.text(499, 12, "Lower is better", 8, GREY, align="end")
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
                  int(bottom)+31)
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
    return chart


def errors(windows: list) -> Chart:
    chart = Chart("Forecast bias and net squared error",
                  "Each bar shows the regional, between-block and within-block percentages "
                  "of one forecast's mean squared error. Values at right give raw components.", 278)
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
    chart.text(1, 271, "Bias and MAE in mm. Raw MSE terms in mm². Each stacked bar sums to 100%.",
               8, GREY)
    return chart


def gains(windows: list) -> Chart:
    chart = Chart("When local gains vanish", "Changing the within-block forecast from F.G to F.LM "
                  "reduces the within-block squared error at every origin. Net MAE improves twice.", 216)
    chart.text(0, 14, "WHEN LOCAL GAINS VANISH", 11.3, INK, True)
    chart.text(499, 14, "F.G minus F.LM    /    four later origins", 8.6, GREY, False, "end")
    chart.text(0, 33, "Both methods keep the same regional mean and between-block forecast on all histories.",
               8.6, GREY)
    chart.text(1, 60, "Origin", 9.1, INK, True)
    chart.text(97, 60, "Within-block MSE gain, mm²", 9.1, INK, True)
    chart.text(302, 60, "Net MAE gain, mm", 9.1, INK, True)
    for i, (name, w) in enumerate(zip(names(windows), windows, strict=True)):
        y = 68+i*27
        chart.rect(0, y, WIDTH, 25.5, PAPER if not i%2 else "#eaf0f3")
        chart.text(4, y+16, name, 8.7, INK, True)
        z = w["stats"]["methods"]
        local = float(z["F.G"]["within"]-z["F.LM"]["within"])
        net = float(z["F.G"]["net"]-z["F.LM"]["net"])
        chart.rect(98, y+7, local*9.8, 11, TEAL)
        chart.text(268, y+16, f"{local:+.3f}", 8.7, TEAL, True, "end")
        chart.rect(324.5, y+2, .7, 21, "#738897")
        chart.rect(325+min(net*425, 0), y+7, abs(net*425), 11, TEAL if net>0 else RED)
        chart.text(495, y+16, f"{net:+.6f}", 8.7, TEAL if net>0 else RED, True, "end")
    chart.text(1, 192, "Positive gains favor F.LM. Bars use separate linear scales. The tiny NCP 2024 net gain",
               8.3, GREY)
    chart.text(1, 205, "is below visual resolution. Extra digits describe arithmetic. Instrument precision may be much lower.",
               8.3, GREY)
    return chart
