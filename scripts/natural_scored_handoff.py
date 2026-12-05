"""Write a separate, fully scored review workbook; preserve the user's curation file."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from openpyxl import Workbook

from app.schemas import DIMENSIONS, Profile
from jobs.finetune.pilot import ROOT, write_json
from jobs.finetune.proposal_pack import load
from scripts.full_bank_handoff import put, style


def review_queue(rows):
    result = []
    for dimension in DIMENSIONS:
        options = [r for r in rows if r["split"] == "test" and r["dimension"] == dimension.value]
        chosen = []
        for score in sorted({r["score"] for r in options}, key=lambda x: -1 if x is None else x):
            chosen.append(min((r for r in options if r["score"] == score), key=lambda r: r["example_id"]))
        while len(chosen) < min(10, len(options)):
            groups = Counter(r["group_id"] for r in chosen)
            chosen.append(min((r for r in options if r["example_id"] not in {x["example_id"] for x in chosen}),
                              key=lambda r: (groups[r["group_id"]], r["example_id"])))
        result.extend(chosen)
    return result


def build(data, target):
    if target.exists():
        raise ValueError("Workbook exists; preserve the reviewer's edits")
    rows, cases, sources = (load(data / name) for name in ("annotations.jsonl", "cases.jsonl", "sources.jsonl"))
    audit = json.loads((data / "audit.json").read_text(encoding="utf-8"))
    book = Workbook()
    start = book.active
    start.title = "Start here"
    notes = [
        ("Status", "All 972 dimension labels are AI drafts for your verification. Human approval fields remain pending. No training has run."),
        ("Where to start", "Cases gives one row per proposal with all six scores, complete student scope, profile, effort and deployment assumptions. Labels explains each score. Evidence contains the exact task-specific source excerpts."),
        ("Facts versus assumptions", "Public quotations and source status are saved facts. Student adaptations, skills, hours, goal, compute, available test resources and deployment conditions are explicit AI hypotheses. Check them before approving the score."),
        ("Risk direction", "Higher is better: risk 0 means an explicit blocker; 5 means no material concern under the bounded stated conditions. An unknown risk is ABSTAIN, not 0."),
        ("Editing", "Edit Review export, then save ONLY that sheet as UTF-8 CSV. Use jobs.finetune.apply_reviews with this bank's annotations.jsonl and a fresh output path. Edit copied case JSONL if changing scope/profile; the CSV score importer does not change inputs."),
        ("Independent checks", "The final-test queue suggests 30 rows per student with the other independently reviewing. Suggested names are assignments, NOT completed annotations. Record actual reviewer/date only after the work."),
        ("Distribution limits", "Audit lists missing anchors and dominant classes honestly. These remain blockers for the current strict training gate even after manual review. High demand/growth or no-competitor labels are not invented to fill bins."),
        ("Competition", "Related tools and exact direct competitors differ. Scores are provisional case-level judgments; no broad market-share, exhaustive coverage or competitor-absence claim is made."),
        ("Historical evidence", "Closed/completed reports are historical motivation, not proof the requested feature remains absent. Inactive/acquired company cards cannot establish current competitor strength."),
        ("Final test", "Groups were recomputed across ALL sources used by this draft, including new comparison sources. Do not concatenate older banks without regrouping. Final test must not guide checkpoint selection or fitting."),
        ("Token audit", f"Measured maximum {audit['tokens']['max_tokens']} tokens. Use a training sequence budget of at least {audit['tokens']['recommended_max_length']} after final review and rerun the audit if inputs change. No answer is truncated."),
        ("Preserved", "Your edited Natural-Proposals-v4-Curation.xlsx and all earlier banks/workbooks are untouched. This separate file has the new AI scores."),
    ]
    for row in notes:
        put(start, row)
    style(start, {"A": 28, "B": 130})
    by_id = {c["proposal_id"]: c for c in cases}
    lookup = {(r["idea_id"], r["dimension"]): r for r in rows}
    overview = book.create_sheet("Cases")
    put(overview, ["Proposal ID", "Split", "Title", *[d.value for d in DIMENSIONS], "Bounded student scope and assumptions", "Profile JSON", "Available team hours", "Estimated team hours", "Risk condition", "Original source text", "Original URL"])
    for case in cases:
        put(overview, [case["proposal_id"], case["split"], case["title"],
            *[lookup[(case["proposal_id"], d.value)]["score"] if lookup[(case["proposal_id"], d.value)]["score"] is not None else "ABSTAIN" for d in DIMENSIONS],
            case["idea"]["description"], json.dumps(case["profile"]), Profile.model_validate(case["profile"]).available_hours,
            case["idea"]["estimated_hours"], case["risk_assumption"], case["natural_text"], case["origin_url"]])
    style(overview, {"A": 32, "B": 16, "C": 70, **{c: 20 for c in "DEFGHI"}, "J": 130, "K": 90, "L": 25, "M": 25, "N": 30, "O": 120, "P": 70})
    labels = book.create_sheet("Labels")
    put(labels, ["Example ID", "Split", "Dimension", "Score", "Confidence (uncalibrated)", "Reason", "Selected citation IDs", "Evidence row", "Scope/profile row"])
    evidence = book.create_sheet("Evidence")
    put(evidence, ["Example ID", "Evidence ID", "Card ID", "Platform", "Title", "Exact excerpt", "URL", "Source status", "Independent key"])
    for row in rows:
        first = evidence.max_row + 1
        for e in row["evidence"]:
            source = next(s for s in sources if s["id"] == e["card_id"])
            put(evidence, [row["example_id"], e["evidence_id"], e["card_id"], e["source"], e["name"], e["quote"], e["url"],
                source.get("state", source.get("company_status")), e["independent_key"]])
        put(labels, [row["example_id"], row["split"], row["dimension"], row["score"] if row["score"] is not None else "ABSTAIN",
            row["confidence"], row["reason"], json.dumps(row["selected_evidence_ids"]), first, list(by_id).index(row["idea_id"]) + 2])
        labels.cell(labels.max_row, 8).hyperlink = f"#'Evidence'!A{first}"
        labels.cell(labels.max_row, 9).hyperlink = f"#'Cases'!A{list(by_id).index(row['idea_id']) + 2}"
    style(labels, {"A": 58, "B": 16, "C": 23, "D": 16, "E": 26, "F": 135, "G": 75, "H": 22, "I": 24})
    style(evidence, {"A": 58, "B": 34, "C": 30, "D": 23, "E": 70, "F": 120, "G": 70, "H": 22, "I": 45})
    review = book.create_sheet("Review export")
    fields = ["example_id", "group_id", "split", "dimension", "score", "confidence", "reason", "selected_evidence_ids", "context_confirmed", "human_checked", "annotator", "reviewer", "reviewed_at"]
    put(review, fields)
    for row in rows:
        put(review, [json.dumps(row[f]) if f == "selected_evidence_ids" else str(row[f]).lower() if isinstance(row[f], bool) else row[f] for f in fields])
    style(review, {"A": 58, "B": 40, "C": 18, "D": 24, "E": 16, "F": 18, "G": 130, "H": 75, **{c: 24 for c in "IJKLM"}})
    queue = book.create_sheet("Final test queue")
    put(queue, ["Example ID", "Dimension", "Draft score", "Suggested annotator only", "Suggested independent reviewer only", "Status"])
    for i, row in enumerate(review_queue(rows)):
        put(queue, [row["example_id"], row["dimension"], row["score"] if row["score"] is not None else "ABSTAIN",
            "Alishba" if i % 2 == 0 else "Jibran", "Jibran" if i % 2 == 0 else "Alishba", "PENDING; not a completed human check"])
    style(queue, {"A": 58, "B": 25, "C": 18, "D": 34, "E": 42, "F": 70})
    report = book.create_sheet("Audit")
    put(report, ["Split", "Dimension", "Score counts", "Missing anchors", "Abstention share", "Largest class"])
    for split, section in audit["splits"].items():
        for dim, stats in section["dimensions"].items():
            put(report, [split, dim, json.dumps(stats["counts"]), json.dumps(stats["missing_anchors"]), stats["abstention_share"], stats["largest_class_share"]])
    style(report, {"A": 18, "B": 24, "C": 100, "D": 35, "E": 25, "F": 25})
    register = book.create_sheet("Source register")
    put(register, ["ID", "Platform", "Title", "URL", "Attribution", "License/terms", "Fetched", "Original kind"])
    for s in sources:
        put(register, [s["id"], s["source"], s["name"], s["url"], s.get("attribution"), s.get("license"), s["fetched_at"], s.get("original_kind", s["kind"])])
    style(register, {"A": 30, "B": 24, "C": 75, "D": 75, "E": 35, "F": 85, "G": 30, "H": 25})
    target.parent.mkdir(parents=True, exist_ok=True)
    book.save(target)
    book.close()
    manifest = json.loads((data / "manifest.json").read_text(encoding="utf-8"))
    manifest["workbook"] = {"path": target.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
    write_json(data / "manifest.json", manifest)
    print(json.dumps({"workbook": str(target), "rows": len(rows), "cases": len(cases), "independent_review_assignments": len(review_queue(rows)), "human_checked": 0}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/training/scorer-natural-v4-draft")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/Natural-Proposals-v4-Scored-Review.xlsx")
    args = parser.parse_args()
    build(args.data.resolve(), args.output.resolve())


if __name__ == "__main__":
    main()
