"""Lay out the technical report with selectable vector plots and embedded fonts."""

from __future__ import annotations

import reportlab
import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Flowable, Paragraph, Table, TableStyle

W, H = A4
MARGIN = 47
WIDTH = W - 2 * MARGIN
INK, TEAL, MUTED = "#112E44", "#006F66", "#425A6C"
LABELS = ("Overview", "Context", "Observations", "Design", "Protocol",
          "Evaluation", "Primary contrasts", "Secondary contrasts", "Spatial error",
          "Loss accounting", "Interpretation", "Reconstruction", "Availability", "Sources")
FONT = {"Text": "Vera", "Head": "VeraBd", "Label": "Vera"}
WIDTHS = {"Development": [0.234, 0.477, 0.289],
          "Product": [0.238, 0.166, 0.219, 0.131, 0.132, 0.114],
          "Origin": [0.162, 0.122, 0.122, 0.134, 0.135, 0.135, 0.19],
          "Window": [0.192, 0.175, 0.175, 0.16, 0.135, 0.163]}


def paragraph(text: str, family: str, size: float, ink: str = INK,
              align: int = 0, line: float = 1.36) -> Paragraph:
    """Convert a line of the manuscript with optional HTTPS links to a PDF paragraph."""
    available = pdfmetrics.getFont(family).face.charWidths
    if any(ord(c) > 127 and ord(c) not in available for c in text):
        raise ValueError("A glyph is missing from the selected font")
    value = re.sub(r"\[([^]]+)\]\((https://[^)]+)\)",
                   r'<link href="\2" color="#006F66"><u>\1</u></link>', escape(text))
    style = ParagraphStyle("body", fontName=family, fontSize=size,
                           leading=size * line, textColor=colors.HexColor(ink),
                           alignment=align, splitLongWords=False)
    return Paragraph(value, style)


def grid(lines: list[str], scale: float) -> Table:
    """Build an alternating table. Reject inconsistent row widths and long tokens."""
    rows = [[v.strip() for v in row.strip("|").split("|")] for row in lines]
    del rows[1]
    weights = WIDTHS.get(rows[0][0].split()[0], [0.252, 0.16, 0.16, 0.214, 0.214])
    widths = [x * WIDTH for x in weights]
    body = []
    size = {6: 8.5, 7: 8.1}.get(len(weights), 8.95) * scale
    for i, row in enumerate(rows):
        line = []
        for j, (val, width) in enumerate(zip(row, widths, strict=True)):
            family = "Head" if not i or j == 0 else "Label"
            ink = "#ffffff" if not i else (TEAL if "F.LM" in row[0] else INK)
            obj = paragraph(val, family, size, ink, 0 if j == 0 or len(widths) == 3 else 2, 1.26)
            if obj.minWidth() > width - 9:
                raise ValueError(("table overflow", val))
            line.append(obj)
        body.append(line)
    table = Table(body, colWidths=widths)
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(INK)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#EAF3F4"), colors.white]),
        ("LINEBELOW", (0, -1), (-1, -1), 0.55, colors.HexColor("#98AFBC")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
        ("TOPPADDING", (0, 0), (-1, -1), 4.3 * scale),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.3 * scale),
    ]))
    return table


def layout(page: str, scale: float, charts: dict) -> tuple[list, float]:
    """Return positioned page objects and remaining page height in points."""
    objects, y = [], H - 61

    def add(obj, gap: float = 8, callout: bool = False) -> None:
        nonlocal y
        width, height = obj.wrap(WIDTH - (24 if callout else 0), H)
        if callout:
            y -= 9
        y -= height
        objects.append((obj, (W - width) / 2, y, height, callout))
        y -= (gap + (9 if callout else 0)) * scale

    for block in page.strip().split("\n\n"):
        if block.startswith("> Author"):
            add(paragraph(block[2:], "Head", 10.6 * scale, TEAL), 12)
        elif block.startswith("# "):
            add(paragraph(block[2:], "Head", 22.3 * scale, line=1.18), 18)
        elif block.startswith("## "):
            add(paragraph(block[3:], "Head", 16.6 * scale, line=1.18), 13)
        elif block.startswith("### "):
            y -= 4
            add(paragraph(block[4:], "Head", 11.7 * scale, TEAL, line=1.25), 6)
        elif block.startswith("|"):
            add(grid(block.splitlines(), scale), 9)
        elif block.startswith("!["):
            caption, ref = block[2:-1].split("](")
            if not re.fullmatch(r"figures/\w+\.svg", ref):
                raise ValueError(ref)
            add(VectorChart(charts[Path(ref).stem]), 4)
            add(paragraph(caption, "Label", 9.2 * scale, MUTED), 13)
        elif block.startswith("Table "):
            add(paragraph(block, "Label", 9.0 * scale, MUTED), 13)
        elif block.startswith("> "):
            add(paragraph(block[2:], "Head", 9.5 * scale, TEAL, line=1.35), 12, True)
        elif block.startswith("["):
            add(paragraph(block, "Text", 9.7 * scale, line=1.28), 8)
        else:
            add(paragraph(block, "Text", 10.3 * scale, line=1.40), 9)
    return objects, y - 44


class VectorChart(Flowable):
    """Use the source figure primitives, preserving vector shapes in the PDF."""
    def __init__(self, graph):
        super().__init__()
        self.graph, self.width, self.height = graph, 500, graph.height

    def draw(self):
        self.graph.draw(self.canv)


def render(source: str, author: str, charts: dict, path: Path) -> None:
    """Produce a fresh PDF with embedded Bitstream Vera from the plotting environment."""
    for family, suffix in FONT.items():
        font = Path(reportlab.__file__).parent / "fonts" / (suffix+".ttf")
        pdfmetrics.registerFont(TTFont(family, str(font)))
    pages = source.split("<!-- page -->")
    output = io.BytesIO()
    pdf = Canvas(output, pagesize=A4, pageCompression=1, invariant=1)
    pdf.setTitle(source.splitlines()[0].strip("# "))
    pdf.setAuthor(author)
    pdf.setCreator("InSAR-STFormer 1.0.0 / research")
    pdf.setDateFormatter(lambda *_: "D:20261227")
    pdf.setSubject("Retrospective temporal evaluation of InSAR displacement forecasts")
    for number, (page, label) in enumerate(zip(pages, LABELS, strict=True), 1):
        for k in range(104, 82, -1):
            items, remaining = layout(page, k / 100, charts)
            if remaining >= 0:
                break
        else:
            raise ValueError((label, "shorten page", remaining))
        print(number, label, k, round(remaining))
        anchor = f"section{number}"
        pdf.bookmarkPage(anchor)
        pdf.addOutlineEntry(label, anchor)
        pdf.setFillColor(colors.HexColor(TEAL))
        pdf.setFont("Head", 8.6)
        pdf.drawString(MARGIN, H - 32, "InSAR-STFormer    /    InSAR forecasting")
        pdf.setFont("Label", 8.4)
        pdf.drawRightString(W - MARGIN, H - 32, label.upper())
        pdf.setStrokeColor(colors.HexColor("#9BB4C1"))
        pdf.setLineWidth(0.5)
        pdf.line(MARGIN, H - 42, W - MARGIN, H - 42)
        pdf.line(MARGIN, 39, W - MARGIN, 39)
        pdf.setFillColor(colors.HexColor(MUTED))
        pdf.drawString(MARGIN, 23, "TECHNICAL REPORT     /     27 DEC 2026     /     1.0.0")
        pdf.drawRightString(W - MARGIN, 23, f"{number:02d}   /   {len(pages)}")
        for obj, x, y, height, callout in items:
            if callout:
                pdf.setFillColor(colors.HexColor("#E6F5F1"))
                pdf.rect(MARGIN, y - 8, WIDTH, height + 17, fill=1, stroke=0)
                pdf.setFillColor(colors.HexColor(TEAL))
                pdf.rect(MARGIN, y - 8, 2.6, height + 17, fill=1, stroke=0)
            obj.drawOn(pdf, x, y)
        pdf.showPage()
    pdf.save()
    with path.open("xb") as handle:
        handle.write(output.getvalue())
