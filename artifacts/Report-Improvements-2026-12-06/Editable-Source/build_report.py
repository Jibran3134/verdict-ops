"""Build the evidence-based report and captioned screenshot appendix.

Install requirements-report.txt, then run python -m scripts.build_report.
Source prose is editable in docs/report-source.json; no experimental results are invented.
"""

import json
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab import __version__
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
STYLES = getSampleStyleSheet()
STYLES.add(ParagraphStyle(name="ReportBody", fontSize=10, leading=14, spaceAfter=9))
STYLES.add(ParagraphStyle(name="Evidence", fontSize=8, leading=11, textColor=colors.HexColor("#475569")))
STYLES.add(ParagraphStyle(name="Cell", fontSize=8.5, leading=12))


def paragraph(text, style="ReportBody"):
    return Paragraph(escape(text), STYLES[style])


def footer(canvas, document, date=""):
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#475569"))
    canvas.drawString(36, 22, "VerdictOps | Evidence-based report | " + date)
    canvas.drawRightString(document.pagesize[0] - 36, 22, str(document.page))


def architecture():
    drawing = Drawing(510, 190)
    boxes = [
        (0, 140, "M1 UI / API", "M2 profiles + SQL / Redis"),
        (175, 140, "M3 orchestrator", "persisted workflows"),
        (350, 140, "M13 AgenticOps", "traces / budgets / drift"),
        (0, 70, "M4 scouts -> M5 tools", "public sources / models"),
        (175, 70, "M6 / M6i / M7", "ingest / retrieve / trends"),
        (350, 70, "M8 ideation + M12 critic", "bounded model debate"),
        (175, 0, "M9 / M10 scoring", "four parallel groups"),
        (350, 0, "M11 verdict engine", "gates / weights / what-if"),
    ]
    for x, y, label, detail in boxes:
        drawing.add(Rect(x, y, 160, 45, fillColor=colors.HexColor("#eef2ff"),
                         strokeColor=colors.HexColor("#6366f1")))
        drawing.add(String(x + 6, y + 28, label, fontSize=9, fontName="Helvetica-Bold"))
        drawing.add(String(x + 6, y + 12, detail, fontSize=8))
    for x1, y1, x2, y2 in [(160, 162, 175, 162), (335, 162, 350, 162),
                           (80, 140, 80, 115), (160, 92, 175, 92), (335, 92, 350, 92),
                           (255, 70, 255, 45), (430, 70, 430, 45), (335, 22, 350, 22)]:
        drawing.add(Line(x1, y1, x2, y2, strokeColor=colors.HexColor("#64748b")))
    return drawing


def main():
    source = json.loads((ROOT / "docs/report-source.json").read_text(encoding="utf-8"))
    def dated_footer(canvas, document):
        footer(canvas, document, source["date"])

    story = []
    for index, page in enumerate(source["pages"]):
        if index:
            story.append(PageBreak())
        else:
            story.extend([paragraph(source["title"], "Title"), paragraph(source["subtitle"], "Heading2"),
                          paragraph(source["date"], "Evidence"), Spacer(1, 10)])
        story.append(paragraph(page["title"], "Heading1"))
        if page.get("diagram"):
            story.extend([architecture(), Spacer(1, 12)])
        story.extend(paragraph(text) for text in page["paragraphs"])
        tables = ([page["table"]] if page.get("table") else []) + page.get("tables", [])
        for data in tables:
            if data.get("title"):
                story.append(paragraph(data["title"], "Heading3"))
            rows = [[paragraph(str(value), "Cell") for value in row]
                    for row in [data["headers"], *data["rows"]]]
            table = Table(rows, hAlign="LEFT", repeatRows=1)
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0e7ff")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ]))
            story.extend([table, Spacer(1, 12)])
        story.extend(paragraph(text) for text in page.get("after", []))
        story.append(paragraph("Repository evidence: " + page["references"], "Evidence"))
    report = ROOT / "docs/report.pdf"
    SimpleDocTemplate(str(report), pagesize=A4, rightMargin=36, leftMargin=36,
                      topMargin=30, bottomMargin=36, title="VerdictOps project report",
                      author="VerdictOps - AI-assisted draft; student review pending").build(
                          story, onFirstPage=dated_footer, onLaterPages=dated_footer)
    appendix = []
    captions = (ROOT / "docs/screenshots/README.md").read_text(encoding="utf-8")
    for filename, caption in re.findall(r"\| \[[^\]]+\]\(([^)]+\.png)\) \| (.*?) \|", captions):
        if "screenshot_files" in source and filename not in source["screenshot_files"]:
            continue
        if appendix:
            appendix.append(PageBreak())
        path = ROOT / "docs/screenshots" / filename
        picture = Image(str(path))
        picture._restrictSize(750, 390)
        appendix.append(KeepTogether([
            paragraph(filename + " - " + caption, "Heading2"),
            paragraph("Recorded evidence; dates, scope and limitations are in the caption and linked receipts."
                      " Historical baseline and excluded-practice captures do not establish final model quality.",
                      "Evidence"),
            Spacer(1, 10), picture,
        ]))
    appendix_path = ROOT / "docs/screenshot-appendix.pdf"
    SimpleDocTemplate(str(appendix_path), pagesize=landscape(A4), leftMargin=36, rightMargin=36,
                      topMargin=30, bottomMargin=36, title="VerdictOps screenshot evidence").build(
                          appendix, onFirstPage=dated_footer, onLaterPages=dated_footer)
    print(json.dumps({"report": str(report), "appendix": str(appendix_path),
                      "source_sections": len(source["pages"]), "reportlab": __version__}, indent=2))


if __name__ == "__main__":
    main()
