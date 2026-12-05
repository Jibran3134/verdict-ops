"""Make a human-readable Excel copy without changing training or review data."""

import argparse
import csv
import json
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/training/scorer-v2"
NAMES = {
    "demand_pain": "Demand / problem", "competition": "Competition",
    "differentiation": "Differentiation", "feasibility": "Feasibility",
    "risk": "Risk", "learning": "Learning value",
}
BLUE = "203864"


def text(cell, value):
    cell.value = value
    if isinstance(value, str):
        cell.data_type = "s"  # Public content remains text, including any formula-looking strings.
    cell.alignment = Alignment(vertical="top", wrap_text=True)


def band(sheet, row, label):
    sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
    cell = sheet.cell(row, 1)
    text(cell, label)
    cell.fill = PatternFill("solid", fgColor=BLUE)
    cell.font = Font(color="FFFFFF", bold=True, size=12)
    sheet.row_dimensions[row].height = 28


def detail(sheet, row, label, value, height=32):
    text(sheet.cell(row, 1), label)
    sheet.cell(row, 1).font = Font(bold=True)
    sheet.merge_cells(start_row=row, start_column=2, end_row=row, end_column=6)
    text(sheet.cell(row, 2), value)
    sheet.row_dimensions[row].height = height


def build_workbook(data=DATA, target=ROOT / "artifacts/Dataset-Readable.xlsx"):
    rows = [json.loads(line) for line in (data / "annotations.jsonl").read_text(encoding="utf-8").splitlines()]
    cases = {}
    for row in rows:
        cases.setdefault(row["idea_id"], []).append(row)
    book = Workbook()
    start = book.active
    start.title = "Start here"
    for column in "ABCDEF":
        start.column_dimensions[column].width = 20
    band(start, 1, "VerdictOps dataset - readable review copy")
    instructions = [
        ("What is here?", f"{len(rows)} draft scores for {len(cases)} project/profile cases. Each case has six scores."),
        ("Open this next", "Go to Case index and click an idea title. Each case has a readable page showing its profile, idea, evidence, scores and reasons."),
        ("Important", "All labels are AI drafts. No human review is claimed. Effort estimates and student profiles are hypothetical planning scenarios."),
        ("What does a score mean?", "Scores run from 0 to 5; higher is better. For competition, higher means less competition. For risk, higher means lower risk."),
        ("Why does it say ABSTAIN?", "The evidence does not support a numeric judgment. ABSTAIN is different from a score of zero."),
        ("How do I review a case?", "Read the idea and profile, read each evidence excerpt, then check whether each score and explanation follows from that information. Correct weak or unsupported judgments."),
        ("Why repeat an idea?", "Related cases vary student skills, available hours or proposed scope. Compare them to check whether feasibility changes sensibly."),
        ("Training versus held-out", "Training teaches the model. Held-out cases measure it afterwards. Keep all variants in their existing family and split."),
        ("Where do I record edits?", "Use Review export. It matches review.csv. Save only that sheet as UTF-8 CSV, then use jobs.finetune.apply_reviews as documented in the training guide. Edits on case pages are reading notes only and are not imported."),
        ("Review fields", "context_confirmed means you actually inspected the idea/profile/evidence. human_checked means a real held-out check happened. Record annotator, a different reviewer, and reviewed_at only after that work."),
        ("Dataset limitation", "Some score ranges are absent and many judgments abstain. Extra evidence is required before claiming complete rubric coverage. At least 60 genuine held-out human checks remain required."),
    ]
    for index, (label, value) in enumerate(instructions, 3):
        detail(start, index, label, value, 56)

    index_sheet = book.create_sheet("Case index")
    headers = ["Case", "Click idea to open", "Split", "Family", "Student skills", "Available team hours",
               "Estimated team hours", *NAMES.values()]
    index_sheet.append(headers)
    index_sheet.freeze_panes = "C2"
    for col, width in enumerate([10, 40, 16, 25, 25, 18, 18, 18, 18, 18, 18, 18, 18], 1):
        index_sheet.column_dimensions[get_column_letter(col)].width = width

    for number, (identifier, labels) in enumerate(cases.items(), 1):
        first = labels[0]
        idea, profile = first["idea"], first["profile"]
        scores = {row["dimension"]: row["score"] if row["score"] is not None else "ABSTAIN" for row in labels}
        sheet = book.create_sheet(f"Case {number:03d}")
        sheet.sheet_view.showGridLines = False
        for col, width in enumerate([23, 12, 14, 24, 24, 24], 1):
            sheet.column_dimensions[get_column_letter(col)].width = width
        text(sheet.cell(1, 1), "Back to case index")
        sheet.cell(1, 1).hyperlink = "#'Case index'!A1"
        sheet.cell(1, 1).style = "Hyperlink"
        band(sheet, 3, f"Case {number:03d}: {idea['title']}")
        detail(sheet, 4, "Training role", "TRAINING" if first["split"] == "train" else "HELD-OUT EVALUATION")
        detail(sheet, 5, "Idea / scope", idea["description"], 105)
        detail(sheet, 6, "Student skills", ", ".join(profile["skills"]))
        detail(sheet, 7, "Available team hours", f"{profile['hours_per_week']} hours/week × {profile['weeks_available']} weeks = "
               f"{profile['hours_per_week'] * profile['weeks_available']} total team hours. Do not multiply by team size.", 42)
        detail(sheet, 8, "Estimated effort", f"{idea['estimated_hours']} total team hours (AI planning assumption)")
        detail(sheet, 9, "Goal / compute / team", f"{profile['goal'].replace('_', ' ')} / {profile['compute']} / {profile['team_size']} members")
        detail(sheet, 10, "Required skills", ", ".join(idea["required_skills"]))
        detail(sheet, 11, "Review status", "AI DRAFT - not human checked; context not yet confirmed")
        band(sheet, 13, "1. Read the source evidence")
        line = 14
        for evidence in first["evidence"]:
            detail(sheet, line, evidence["source"], evidence["name"], 38)
            detail(sheet, line + 1, "Exact excerpt", evidence["quote"], 110)
            detail(sheet, line + 2, "Open source", evidence["url"], 32)
            sheet.cell(line + 2, 2).hyperlink = evidence["url"]
            sheet.cell(line + 2, 2).font = Font(color="0563C1", underline="single")
            detail(sheet, line + 3, "Citation ID", evidence["evidence_id"], 25)
            line += 5
        band(sheet, line, "2. Review the six proposed scores (higher is better)")
        line += 1
        sheet.merge_cells(start_row=line, start_column=4, end_row=line, end_column=6)
        for col, value in ((1, "Dimension"), (2, "Score / 5"), (3, "Confidence"), (4, "AI explanation - check against the evidence")):
            text(sheet.cell(line, col), value)
            sheet.cell(line, col).font = Font(bold=True)
        sheet.row_dimensions[line].height = 32
        for row in labels:
            line += 1
            sheet.merge_cells(start_row=line, start_column=4, end_row=line, end_column=6)
            for col, value in ((1, NAMES[row["dimension"]]), (2, scores[row["dimension"]]),
                               (3, row["confidence"]), (4, row["reason"])):
                text(sheet.cell(line, col), value)
            sheet.row_dimensions[line].height = 145
            if row["score"] is None:
                sheet.cell(line, 2).fill = PatternFill("solid", fgColor="FFF2CC")
        detail(sheet, line + 2, "Case identifier", identifier)
        detail(sheet, line + 3, "Family", first["group_id"])
        sheet.freeze_panes = "B5"
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.orientation = "portrait"
        sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        index_sheet.append([number, idea["title"], first["split"], first["group_id"], ", ".join(profile["skills"]),
                            profile["hours_per_week"] * profile["weeks_available"], idea["estimated_hours"],
                            *[scores[dimension] for dimension in NAMES]])
        link = index_sheet.cell(number + 1, 2)
        link.hyperlink = f"#'{sheet.title}'!A1"
        link.style = "Hyperlink"

    index_sheet.auto_filter.ref = index_sheet.dimensions
    for cell in index_sheet[1]:
        cell.fill = PatternFill("solid", fgColor=BLUE)
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(wrap_text=True)
    index_sheet.row_dimensions[1].height = 40

    review = book.create_sheet("Review export", 2)
    with (data / "review.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.reader(stream):
            review.append(row)
    for row in review:
        for cell in row:
            if isinstance(cell.value, str):
                cell.data_type = "s"
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    review.freeze_panes = "E2"
    review.auto_filter.ref = review.dimensions
    for col in range(1, review.max_column + 1):
        review.column_dimensions[get_column_letter(col)].width = 24
    review.column_dimensions["G"].width = 90
    for cell in review[1]:
        cell.fill = PatternFill("solid", fgColor=BLUE)
        cell.font = Font(color="FFFFFF", bold=True)
    for row in range(2, review.max_row + 1):
        review.row_dimensions[row].height = 100

    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError("Existing readable workbook preserved; choose another destination before regenerating")
    book.save(target)
    saved = load_workbook(target, read_only=True)
    assert saved["Case index"].max_row == len(cases) + 1
    assert saved["Review export"].max_row == len(rows) + 1
    assert len(saved.sheetnames) == len(cases) + 3
    print(json.dumps({"workbook": str(target), "cases": len(cases), "labels": len(rows),
                      "human_checks_added": 0, "source_data_changed": False}))
    saved.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/Dataset-Readable.xlsx")
    args = parser.parse_args()
    build_workbook(args.data, args.output)


if __name__ == "__main__":
    main()
