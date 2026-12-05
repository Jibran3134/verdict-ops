"""Build task-specific review sheets, a balanced 60-row gold queue and a guarded GPU bundle."""

import argparse
import csv
import hashlib
import json
import zipfile
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from jobs.finetune.pilot import ROOT, write_json
from jobs.finetune.full_bank import gold_queue


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(sheet, values):
    sheet.append(values)
    for cell in sheet[sheet.max_row]:
        if isinstance(cell.value, str):
            cell.data_type = "s"  # Never execute formulas from public text or user notes.
        cell.alignment = Alignment(vertical="top", wrap_text=True)


def style(sheet, widths):
    sheet.freeze_panes = "C2"
    sheet.auto_filter.ref = sheet.dimensions
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="203864")
    for column, width in widths.items():
        sheet.column_dimensions[column].width = width


def notebook():
    def cell(kind, value):
        return {"cell_type": kind, "metadata": {}, "source": value.splitlines(keepends=True),
                **({"outputs": [], "execution_count": None} if kind == "code" else {})}
    return {"nbformat": 4, "nbformat_minor": 5, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"}},
        "cells": [
            cell("markdown", "# VerdictOps scoring model\nEnable a GPU runtime. Unzip the bundle into `/content/verdictops`. Review labels before training: shipped files are AI drafts and intentionally fail the gate. Never set review flags just to run this notebook.\n"),
            cell("code", "%cd /content/verdictops\n!pip -q install -r requirements.txt -r requirements-ml.txt\n"),
            cell("markdown", "Upload a JSONL file containing your real reviewed annotations. It must retain train/validation/test families and have at least 60 independently checked test rows covering the score anchors. All contexts require actual review.\n"),
            cell("code", "from google.colab import files\nuploaded = files.upload()\nreviewed_path = next(iter(uploaded))\n"),
            cell("code", "from pathlib import Path\nfrom jobs.finetune.dataset import validate_three_way\ntrain, validation, final_test = validate_three_way(Path(reviewed_path))\nprint({'train': len(train), 'validation': len(validation), 'test_not_used_for_fitting': len(final_test)})\n"),
            cell("code", "import subprocess\nsubprocess.run(['python', '-m', 'jobs.finetune.train', reviewed_path, '--qlora', '--max-length', '3072', '--output', 'data/models/scorer-balanced-v3'], check=True)\n"),
            cell("markdown", "Record actual GPU, losses, settings, runtime and model artifact hashes. Compare base, fine-tuned and hosted predictions on the independently checked final-test labels only. Do not select checkpoints using final-test performance. The bundle contains no trained weights and no claimed accuracy results.\n"),
        ]}


def build(data, workbook, bundle):
    if workbook.exists() or bundle.exists():
        raise ValueError("Preserve existing handoff; choose new output paths")
    rows = read_rows(data / "annotations.jsonl")
    sources = read_rows(data / "sources.jsonl")
    report = json.loads((data / "audit.json").read_text(encoding="utf-8"))
    if report["structural_balance_blockers"]:
        raise ValueError("Fix structural or balance blockers before packaging")
    mandatory = gold_queue(rows)
    with (data / "final-test-review-plan.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["example_id", "dimension", "draft_score", "suggested_annotator", "suggested_independent_reviewer", "status"])
        writer.writeheader()
        for i, row in enumerate(mandatory):
            pair = ("Jibran3134", "AlishbaNasir-eng") if i % 2 == 0 else ("AlishbaNasir-eng", "Jibran3134")
            writer.writerow({"example_id": row["example_id"], "dimension": row["dimension"], "draft_score": row["score"],
                             "suggested_annotator": pair[0], "suggested_independent_reviewer": pair[1], "status": "PENDING; not a completed review"})
    write_json(data / "train_colab.ipynb", notebook())
    book = Workbook()
    start = book.active
    start.title = "Start here"
    notes = [
        ("What this is", "1,152 AI draft dimension rows; 192 hypothetical proposal/profile cases across 24 real research families. This is not 192 independent startups or observed success labels."),
        ("Split", "864 training rows / 144 validation rows / 144 final-test rows. Related variants remain in one research family and split; no source card crosses splits."),
        ("Evidence versus assumptions", "Public excerpts and API count observations are real. Project scopes, student profiles, effort, confidence and score judgments are AI-authored assumptions requiring human checking."),
        ("Balance", "Every dimension in each split covers integer scores 0-5. Abstention share is 12.5%; no class exceeds the measured cap. Coverage sheet shows the actual counts, not just intended quotas."),
        ("Conditional competition cases", "Competition scores 4/5 use an explicit closed candidate-inventory exercise. They are not claims that no competitor exists globally. Reject or revise these labels if the stated comparison rule is inappropriate."),
        ("Where to read", "Cases describes the proposal and profile. Labels links to the exact task-specific Evidence rows. Different dimensions of one case can have DIFFERENT evidence; inspect the correct row."),
        ("Where to edit", "Edit Review export only, then export that sheet as UTF-8 CSV. Case/Labels pages are read-only explanations. The importer writes a fresh JSONL file; it never approves labels automatically."),
        ("Gold queue", "Final test queue selects 60 rows with all six dimensions, low/middle/high/abstention and fractional coverage. Suggested names are assignments, not completed annotator/reviewer fields."),
        ("Actual reviews", "Confirm contexts and record the actual annotator for train/validation. For at least 60 final-test rows, a different person must independently check labels and record reviewer/date. No flags are prefilled."),
        ("Not training-ready yet", "Counts/balance do not replace human checks or prove accuracy. All shipped review fields are pending. The GPU trainer refuses these unreviewed drafts."),
        ("Token budget", f"Measured maximum: {report['tokens']['max_tokens']} Qwen tokens. Use --max-length 3072; 2048 would reject 48 scoring rows. Targets are never silently truncated."),
        ("Known limits", "Counterfactual templates recur across families; family holdout does not establish natural-language/style generalization. Human-check final-test wording and report realistic evaluation limits. Source permission/relevance review is pending."),
        ("Historical reports", "Open/closed and answered status reflect saved responses. Closed does not necessarily mean fixed; answered does not necessarily mean resolved. Do not infer current unmet demand from old reports alone."),
        ("No fabricated results", "No human review, GPU training, model improvement or grading compliance is claimed by this package."),
    ]
    for label, note in notes:
        put(start, [label, note])
        start.row_dimensions[start.max_row].height = 70
    start.column_dimensions["A"].width = 30
    start.column_dimensions["B"].width = 120
    coverage = book.create_sheet("Coverage")
    put(coverage, ["Split", "Dimension", "0", "1", "2", "3", "3.5", "4", "5", "Abstain", "Abstention share", "Largest class share"])
    for split, section in report["splits"].items():
        for dimension, stats in section["dimensions"].items():
            put(coverage, [split, dimension, *[stats["counts"].get(str(s), 0) for s in (0, 1, 2, 3, 3.5, 4, 5)],
                           stats["counts"].get("abstain", 0), stats["abstention_share"], stats["largest_class_share"]])
    style(coverage, {"A": 16, "B": 23, **{c: 14 for c in "CDEFGHIJKL"}})
    cases = book.create_sheet("Cases")
    put(cases, ["Idea ID", "Split", "Family", "Title", "Proposal and stipulated scope", "Student profile", "Available team hours", "Assumed effort", "Scenario provenance"])
    by_case = {}
    for row in rows:
        by_case.setdefault(row["idea_id"], row)
    for row in by_case.values():
        put(cases, [row["idea_id"], row["split"], row["group_id"], row["idea"]["title"], row["idea"]["description"],
                    json.dumps(row["profile"]), row["profile"]["hours_per_week"] * row["profile"]["weeks_available"],
                    row["idea"]["estimated_hours"], "AI-authored counterfactual, not observed outcome"])
        cases.row_dimensions[cases.max_row].height = 220
    style(cases, {"A": 28, "B": 14, "C": 28, "D": 35, "E": 110, "F": 60, "G": 20, "H": 20, "I": 40})
    labels = book.create_sheet("Labels")
    put(labels, ["Example ID", "Split", "Dimension", "Draft score", "Draft confidence", "AI reason", "Scope type", "Selected citation IDs", "Evidence starts at"])
    evidence_sheet = book.create_sheet("Evidence")
    put(evidence_sheet, ["Example ID", "Source", "Title", "Exact excerpt", "Source URL", "Citation ID", "Selected for score"])
    label_lines = {}
    for row in rows:
        first_evidence = evidence_sheet.max_row + 1
        for item in row["evidence"]:
            put(evidence_sheet, [row["example_id"], item["source"], item["name"], item["quote"], item["url"],
                                 item["evidence_id"], item["evidence_id"] in row["selected_evidence_ids"]])
            evidence_sheet.cell(evidence_sheet.max_row, 5).hyperlink = item["url"]
            evidence_sheet.row_dimensions[evidence_sheet.max_row].height = 125
        put(labels, [row["example_id"], row["split"], row["dimension"], "ABSTAIN" if row["score"] is None else row["score"],
                     row["confidence"], row["reason"], row["scope_kind"], json.dumps(row["selected_evidence_ids"]),
                     "No evidence" if not row["evidence"] else "Open exact context"])
        if row["evidence"]:
            labels.cell(labels.max_row, 9).hyperlink = f"#'Evidence'!A{first_evidence}"
        label_lines[row["example_id"]] = labels.max_row
        labels.row_dimensions[labels.max_row].height = 150
    style(labels, {"A": 42, "B": 15, "C": 22, "D": 16, "E": 18, "F": 110, "G": 35, "H": 50, "I": 25})
    style(evidence_sheet, {"A": 42, "B": 18, "C": 55, "D": 90, "E": 55, "F": 40, "G": 20})
    review = book.create_sheet("Review export")
    with (data / "review.csv").open(encoding="utf-8", newline="") as stream:
        for record in csv.reader(stream):
            put(review, record)
    style(review, {"A": 42, "B": 30, "C": 15, "D": 22, "E": 14, "F": 16, "G": 110,
                   "H": 55, "I": 24, "J": 22, "K": 22, "L": 22, "M": 24})
    queue = book.create_sheet("Final test queue")
    put(queue, ["Example ID", "Dimension", "Draft score", "Suggested annotator", "Suggested independent reviewer", "Status", "Read context"])
    for i, row in enumerate(mandatory):
        pair = ("Jibran3134", "AlishbaNasir-eng") if i % 2 == 0 else ("AlishbaNasir-eng", "Jibran3134")
        put(queue, [row["example_id"], row["dimension"], "ABSTAIN" if row["score"] is None else row["score"],
                    *pair, "PENDING", "Open label and evidence"])
        queue.cell(queue.max_row, 7).hyperlink = f"#'Labels'!A{label_lines[row['example_id']]}"
    style(queue, {"A": 42, "B": 25, "C": 18, "D": 24, "E": 30, "F": 20, "G": 30})
    register = book.create_sheet("Source register")
    put(register, ["ID", "Platform", "Type", "Title", "URL", "Published", "State / answered", "Attribution", "License / provenance"])
    for source in sources:
        put(register, [source["id"], source["source"], source["kind"], source["name"], source["url"], source.get("published_at"),
                       source.get("state", source.get("answered")), source.get("attribution"), source.get("license", source.get("provenance"))])
    style(register, {"A": 28, "B": 20, "C": 20, "D": 65, "E": 60, "F": 28, "G": 20, "H": 25, "I": 70})
    workbook.parent.mkdir(parents=True, exist_ok=True)
    book.save(workbook)
    book.close()
    saved = load_workbook(workbook, read_only=True)
    assert saved["Review export"].max_row == len(rows) + 1 and saved["Final test queue"].max_row == 61
    saved.close()
    # Include only named sources/code, never local environments, credentials, caches or model weights.
    inputs = [*data.iterdir(), *sorted((ROOT / "app").glob("*.py")), *sorted((ROOT / "rubrics").glob("*.json")),
              *sorted((ROOT / "config").glob("*.json")), *sorted((ROOT / "jobs/finetune").glob("*.py")),
              ROOT / "jobs/__init__.py", ROOT / "jobs/ingest.py", ROOT / "eval/verdict_labels.json",
              ROOT / "requirements.txt", ROOT / "requirements-ml.txt"]
    bundle.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as archive:
        inventory = {}
        for path in inputs:
            if path.is_file() and path.name != "manifest.json":
                name = "verdictops/" + path.relative_to(ROOT).as_posix()
                archive.write(path, name)
                inventory[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        archive.writestr("verdictops/bundle-manifest.json", json.dumps(inventory, indent=2))
    manifest = json.loads((data / "manifest.json").read_text(encoding="utf-8"))
    manifest["files"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(data.iterdir()) if p.is_file() and p.name != "manifest.json"}
    manifest["workbook"] = {"path": workbook.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(workbook.read_bytes()).hexdigest()}
    manifest["bundle"] = {"path": bundle.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(bundle.read_bytes()).hexdigest()}
    manifest["mandatory_test_review_rows"] = 60
    write_json(data / "manifest.json", manifest)
    print(json.dumps({"workbook": str(workbook), "bundle": str(bundle), "rows": len(rows), "gold_review_queue": 60, "human_checks": 0}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/training/scorer-balanced-v3")
    parser.add_argument("--workbook", type=Path, default=ROOT / "artifacts/Scorer-Balanced-v3-Review.xlsx")
    parser.add_argument("--bundle", type=Path, default=ROOT / "artifacts/scorer-balanced-v3-gpu.zip")
    args = parser.parse_args()
    build(args.data.resolve(), args.workbook.resolve(), args.bundle.resolve())


if __name__ == "__main__":
    main()
