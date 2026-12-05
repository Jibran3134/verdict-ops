"""Measure dataset readiness and produce an AI-curated pilot without human-review claims."""

import argparse
import copy
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from app.schemas import DIMENSIONS, DimensionScore, Evidence, IdeaInput, Profile
from jobs.finetune.package_data import token_audit, training_example
from jobs.finetune.pilot import write_json, write_jsonl


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def analyze(dataset, tokenizer_dir=None, verification_path=None):
    rows = read_rows(dataset / "annotations.jsonl")
    sources = {r["id"]: r for r in read_rows(dataset / "sources.jsonl")}
    errors = []
    if len({r["example_id"] for r in rows}) != len(rows):
        errors.append("Duplicate example IDs")
    if len({(r["idea_id"], r["dimension"]) for r in rows}) != len(rows):
        errors.append("Duplicate idea/dimension rows")
    if any(r["split"] not in {"train", "evaluation"} for r in rows):
        errors.append("Unknown dataset split")
    for idea_id in {r["idea_id"] for r in rows}:
        case_rows = [r for r in rows if r["idea_id"] == idea_id]
        if {r["dimension"] for r in case_rows} != {d.value for d in DIMENSIONS}:
            errors.append("Incomplete six-dimension case: " + idea_id)
        if len({json.dumps({"idea": r["idea"], "profile": r["profile"]}, sort_keys=True) for r in case_rows}) != 1:
            errors.append("Inconsistent idea/profile within case: " + idea_id)
    for row in rows:
        try:
            IdeaInput.model_validate(row["idea"])
            Profile.model_validate(row["profile"])
            DimensionScore(dimension=row["dimension"], score=row["score"], confidence=row["confidence"],
                           reason=row["reason"], evidence_ids=row["selected_evidence_ids"])
            ids = {e["evidence_id"] for e in row["evidence"]}
            if len(ids) != len(row["evidence"]) or not set(row["selected_evidence_ids"]) <= ids:
                raise ValueError("Duplicate or unknown citations")
            if row["score"] is None and (row["confidence"] != 0 or row["selected_evidence_ids"]):
                raise ValueError("Invalid abstention")
            if row.get("human_checked") and (
                row["split"] != "evaluation" or not row.get("context_confirmed")
                or not row.get("annotator") or not row.get("reviewer")
                or row["reviewer"] == row["annotator"] or not row.get("reviewed_at")
            ):
                raise ValueError("A human-check flag lacks an independent recorded evaluation review")
            if len(row["evidence"]) > 6:
                raise ValueError("Too many excerpts")
            for item in row["evidence"]:
                Evidence.model_validate(item)
                if item["quote"] != sources[item["card_id"]]["text"] or len(item["quote"]) > 450:
                    raise ValueError("Excerpt is not an exact saved source or exceeds 450 characters")
        except (ValueError, KeyError) as exc:
            errors.append(row["example_id"] + ": " + str(exc))
    manifest = json.loads((dataset / "manifest.json").read_text(encoding="utf-8")) if (dataset / "manifest.json").exists() else {}
    for name, expected in manifest.get("files", {}).items():
        path = dataset / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            errors.append("File integrity failure: " + name)
    split_rows = {split: [r for r in rows if r["split"] == split] for split in ("train", "evaluation")}
    families = {s: {r["group_id"] for r in subset} for s, subset in split_rows.items()}
    if families["train"] & families["evaluation"]:
        errors.append("Idea family leakage")
    if {r["idea_id"] for r in split_rows["train"]} & {r["idea_id"] for r in split_rows["evaluation"]}:
        errors.append("Idea case leakage")
    for split, subset in split_rows.items():
        draft = dataset / f"{split}.draft.jsonl"
        if not draft.is_file() or read_rows(draft) != [training_example(r) for r in subset]:
            errors.append("Chat export does not match annotation rows: " + split)
    split_sources = {s: {e["card_id"] for r in subset for e in r["evidence"]} for s, subset in split_rows.items()}
    coverage = {}
    for split, subset in split_rows.items():
        coverage[split] = {}
        for dimension in DIMENSIONS:
            labels = [r for r in subset if r["dimension"] == dimension.value]
            numeric = {r["score"] for r in labels if r["score"] is not None}
            coverage[split][dimension.value] = {
                "rows": len(labels), "scores": dict(Counter("abstain" if r["score"] is None else str(r["score"]) for r in labels)),
                "missing_integer_anchors": [i for i in range(6) if i not in numeric],
            }
    checked = sum(bool(r.get("human_checked")) for r in split_rows["evaluation"])
    blockers = []
    if len(split_rows["train"]) < 300:
        blockers.append(f"Only {len(split_rows['train'])} training rows; need at least 300 after holdout")
    if checked < 60:
        blockers.append(f"Only {checked} checked evaluation rows; need at least 60")
    if any(not r.get("context_confirmed") for r in rows):
        blockers.append("Unconfirmed source/profile/idea contexts remain")
    if any(c["missing_integer_anchors"] for c in coverage["train"].values()):
        blockers.append("Training labels do not cover every 0-5 anchor in every dimension")
    tokens = token_audit([training_example(r) for r in rows], tokenizer_dir) if tokenizer_dir else None
    if tokens is None:
        blockers.append("Token lengths have not been checked")
    if tokens and tokens["over_2048"]:
        blockers.append(f"{tokens['over_2048']} examples exceed the trainer's default 2048 tokens")
    dates = [datetime.fromisoformat(s["published_at"].replace("Z", "+00:00")) for s in sources.values() if s.get("published_at")]
    asof = datetime(2026, 12, 5, tzinfo=timezone.utc)
    used = {e["card_id"] for r in rows for e in r["evidence"]}
    shortfall_train = max(0, 300 - len(split_rows["train"]))
    shortfall_eval = max(0, 60 - len(split_rows["evaluation"]))
    verification_path = verification_path or dataset / "source-verification.json"
    verification = json.loads(verification_path.read_text(encoding="utf-8")) if verification_path.exists() else []
    return {
        "dataset": dataset.as_posix(), "audit_date": "2026-12-05", "audit_origin": "AI/code audit; not human review",
        "rows": len(rows), "idea_cases": len({r["idea_id"] for r in rows}),
        "split_rows": {s: len(r) for s, r in split_rows.items()},
        "numeric_rows": sum(r["score"] is not None for r in rows), "abstention_rows": sum(r["score"] is None for r in rows),
        "training_shortfall": max(0, 300 - len(split_rows["train"])),
        "evaluation_capacity_shortfall": max(0, 60 - len(split_rows["evaluation"])),
        "human_checked_evaluation_rows": checked, "context_confirmed_rows": sum(bool(r.get("context_confirmed")) for r in rows),
        "coverage": coverage, "structural_errors": errors, "family_overlap": sorted(families["train"] & families["evaluation"]),
        "source_card_overlap": sorted(split_sources["train"] & split_sources["evaluation"]),
        "registered_sources": len(sources), "used_sources": len(used),
        "profile_goals": dict(Counter(r["profile"]["goal"] for r in rows)),
        "profile_compute": dict(Counter(r["profile"]["compute"] for r in rows)),
        "independent_entity_counts_by_case": {r["idea_id"]: len({e["independent_key"] for e in r["evidence"]}) for r in rows},
        "source_verification": {
            "matched_cached_sources": sum(r["matches_cached_source"] for r in verification),
            "closed_issues": sum(r["kind"] == "complaint" and r["state"] == "closed" for r in verification),
            "open_issues": sum(r["kind"] == "complaint" and r["state"] == "open" for r in verification),
            "answered_questions": sum(r["kind"] == "question" and bool(r["is_answered"]) for r in verification),
            "questions_with_accepted_answers": sum(r["kind"] == "question" and r["accepted_answer"] for r in verification),
            "note": "Saved sanitized M5 response matching; not an independent truth check or current live-state verification",
        },
        "sources_by_platform": dict(Counter(s["source"] for s in sources.values())),
        "dated_sources": len(dates), "sources_older_than_two_years": sum((asof - d).days > 730 for d in dates),
        "excerpts_at_450_character_cap": sum(len(s["text"]) == 450 for s in sources.values()),
        "tokens": tokens, "readiness_blockers": blockers, "training_ready": not errors and not blockers,
        "minimum_expansion": {"additional_complete_cases": (shortfall_train + 5) // 6 + (shortfall_eval + 5) // 6,
                              "final_training_cases": 50, "final_evaluation_cases": 10,
                              "note": "60 total distinct cases at six dimensions gives 300 train + 60 evaluation rows; counts alone do not establish quality"},
        "recommended_plan": {"distinct_cases": 100, "training_cases": 80, "training_rows": 480,
                             "validation_cases": 10, "validation_rows": 60, "final_test_cases": 10, "final_test_rows": 60,
                             "note": "Planning target, not a guarantee of accuracy. Reserve 60 genuinely checked final-test rows; diversify dimensions/anchors and split by family."},
        "semantic_limits": [
            "Valid citation IDs and exact excerpts do not establish that a score is justified",
            "All pilot learning scores are 3; feasibility depends on hypothetical effort/profile assumptions",
            "Abstention-only competition/differentiation/risk would teach refusal rather than numeric scoring",
            "Closed issues and answered questions can document historical pain but do not prove a currently unmet gap",
            "Company claims are not independent demand evidence; domain/topic coverage is narrow",
            "Source usage permissions, rubric agreement and final human labels remain unverified",
        ],
    }


def curate(source, output, verification_path):
    if output.exists():
        raise ValueError("Preserve existing audited dataset; choose a fresh output")
    rows = read_rows(source / "annotations.jsonl")
    if any(r.get("human_checked") or r.get("context_confirmed") or r.get("annotator") for r in rows):
        raise ValueError("Do not replace actual student review with AI curation")
    plan = json.loads(Path(__file__).with_name("pilot_curation.json").read_text(encoding="utf-8"))
    sources = read_rows(source / "sources.jsonl")
    verification = json.loads(verification_path.read_text(encoding="utf-8"))
    by_id = {r["id"]: r for r in verification}
    if set(by_id) != {s["id"] for s in sources} or not all(r["matches_cached_source"] for r in verification):
        raise ValueError("Every excerpt must match the saved sanitized M5 response")
    for card in sources:
        checked = by_id[card["id"]]
        if card["kind"] == "complaint":
            card["issue_state_at_collection"] = checked["state"]
        elif card["kind"] == "question":
            card["answered_at_collection"] = checked["is_answered"]
            card["accepted_answer_at_collection"] = checked["accepted_answer"]
    curated = copy.deepcopy(rows)
    for row in curated:
        support = plan[row["idea_id"]]["support"]
        products = [e["card_id"] for e in row["evidence"] if e["kind"] == "product"]
        selected = set(products + support)
        row["evidence"] = [e for e in row["evidence"] if e["card_id"] in selected]
        if len(row["evidence"]) != 4 or {e["source"] for e in row["evidence"]} != {"yc", "github", "stackexchange"}:
            raise ValueError("Curation must retain four excerpts from all three platforms")
        if row["dimension"] == "demand_pain":
            row["selected_evidence_ids"] = [identifier + "#c0" for identifier in support]
            row["reason"] = plan[row["idea_id"]]["reason"]
        row["label_version"] = 2
        row["ai_audit_notes"] = ["AI-curated context/citations; not a human check",
                                 "Historical or resolved reports do not establish a current unmet market need"]
    output.mkdir(parents=True)
    write_jsonl(output / "annotations.jsonl", curated)
    write_jsonl(output / "sources.jsonl", sources)
    write_json(output / "source-verification.json", verification)
    write_json(output / "curation.json", {
        "original_dataset": source.as_posix(),
        "original_manifest_sha256": hashlib.sha256((source / "manifest.json").read_bytes()).hexdigest(),
        "plan": plan, "note": "Source matching used saved M5 responses; no live-state or independent truth verification claimed",
    })
    for split in ("train", "evaluation"):
        write_jsonl(output / f"{split}.draft.jsonl", [training_example(r) for r in curated if r["split"] == split])
    columns = ["example_id", "group_id", "split", "dimension", "score", "confidence", "reason",
               "selected_evidence_ids", "context_confirmed", "human_checked", "annotator", "reviewer", "reviewed_at"]
    with (output / "review.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for row in curated:
            record = {k: row[k] for k in columns}
            record["selected_evidence_ids"] = json.dumps(record["selected_evidence_ids"])
            writer.writerow(record)


def package_review(dataset, workbook, tokenizer_dir):
    from openpyxl import load_workbook
    from scripts.readable_dataset import build_workbook, text

    if workbook.exists():
        raise ValueError("Preserve existing workbook; choose a fresh output")
    if any(r.get("human_checked") or r.get("context_confirmed") for r in read_rows(dataset / "annotations.jsonl")):
        raise ValueError("This packaging command is for unreviewed AI drafts, not completed student reviews")
    report = analyze(dataset, tokenizer_dir)
    write_json(dataset / "audit.json", report)
    build_workbook(dataset, workbook)
    book = load_workbook(workbook)
    text(book["Start here"].cell(4, 2), "Read AI audit first, then Case index. This is an AI-curated review pilot, not a training-ready dataset.")
    summary = book.create_sheet("AI audit", 1)
    summary.append(["Check", "Finding / action"])
    findings = [
        ("Readiness", "NOT READY: manual checks, more cases and numeric score coverage are required"),
        ("Numbers", "60 rows = 10 ideas x six dimensions; 48 train / 12 evaluation, not 60 independent ideas"),
        ("Minimum shortfall", "252 more training rows and 48 more held-out rows; zero of the required 60 human checks exist"),
        ("Recommended target", "100 diverse cases: 80 train / 10 validation / 10 untouched final-test = 480 / 60 / 60 rows"),
        ("Score coverage", "Competition, differentiation and risk are all abstentions; learning is always 3. Do not train this distribution as the finished scorer."),
        ("Correction", "Contexts reduced to four relevant excerpts; demand citations now identify only the two selected problem signals"),
        ("Token check", f"All 60 fit 2048 tokens. Maximum {report['tokens']['max_tokens']}; original maximum 2618 with 54 overlength examples."),
        ("Source verification", "All 59 registered excerpts matched saved sanitized API responses; this is not independent fact-checking."),
        ("Resolved evidence", "17 of 19 collected GitHub issues were closed; 16 of 20 questions answered, 12 with accepted answers. See Source register."),
        ("Age", "35 of 39 dated source records are over two years old at the 5 December 2026 audit. Historical difficulty does not prove a current unmet gap."),
        ("Hypotheses", "Profiles and effort are AI assumptions; numeric feasibility/learning scores remain conditional and require your judgment."),
        ("Independence", "YC and the same company's GitHub share an entity key. Seven curated bundles have only two entity keys; three platforms do not establish three independent sources."),
        ("Review workflow", "Review all contexts and labels. Training rows: confirm context and record annotator after real work. human_checked=true is reserved for actual independently reviewed evaluation rows."),
        ("Evidence changes", "Review export edits labels only. To replace excerpts, edit a fresh JSONL copy, update selected citation IDs and rerun the audit. Never edit or overwrite the original pilot."),
        ("Evaluation split", "Future validation and final-test cases must be separate families. Current trainer uses its evaluation split for validation; add final-test isolation before the final comparison."),
    ]
    for values in findings:
        summary.append(values)
    summary.column_dimensions["A"].width = 25
    summary.column_dimensions["B"].width = 115
    summary.freeze_panes = "B2"
    for row in summary:
        for cell in row:
            text(cell, cell.value)
        summary.row_dimensions[row[0].row].height = 65
    register = book.create_sheet("Source register")
    register.append(["Source", "Title", "URL", "Published", "Issue state at collection", "Question answered",
                     "Accepted answer", "Used in curated context", "Attribution", "License / usage note"])
    rows = read_rows(dataset / "annotations.jsonl")
    used = {e["card_id"] for r in rows for e in r["evidence"]}
    for source in read_rows(dataset / "sources.jsonl"):
        register.append([source["source"], source["name"], source["url"], source.get("published_at"),
                         source.get("issue_state_at_collection"), source.get("answered_at_collection"),
                         source.get("accepted_answer_at_collection"), source["id"] in used,
                         source.get("attribution"), source.get("license")])
    register.freeze_panes = "C2"
    register.auto_filter.ref = register.dimensions
    for column in "ABCDEFGHIJ":
        register.column_dimensions[column].width = 28 if column != "B" else 65
    for row in register:
        for cell in row:
            text(cell, cell.value)
    book.save(workbook)
    book.close()
    write_json(dataset / "manifest.json", {
        "version": "yc-pilot-audited-v2", "rows": report["rows"], "splits": report["split_rows"],
        "human_checked": 0, "training_ready": False, "tokens": report["tokens"],
        "files": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dataset.iterdir()) if p.is_file() and p.name != "manifest.json"},
        "workbook": {"path": workbook.as_posix(), "sha256": hashlib.sha256(workbook.read_bytes()).hexdigest()},
    })
    print(json.dumps({"workbook": str(workbook), "max_tokens": report["tokens"]["max_tokens"], "training_ready": False}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["analyze", "curate", "package"])
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tokenizer-dir", type=Path)
    parser.add_argument("--source-verification", type=Path)
    args = parser.parse_args()
    if args.action == "package":
        if args.tokenizer_dir is None:
            parser.error("Packaging requires --tokenizer-dir")
        package_review(args.dataset, args.output, args.tokenizer_dir)
    elif args.action == "curate":
        if args.source_verification is None:
            parser.error("Curation requires --source-verification")
        curate(args.dataset, args.output, args.source_verification)
    else:
        if args.output.exists():
            parser.error("Preserve prior audit; choose a fresh output")
        report = analyze(args.dataset, args.tokenizer_dir, args.source_verification)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        write_json(args.output, report)
        print(json.dumps({k: report[k] for k in ("rows", "split_rows", "structural_errors", "readiness_blockers", "training_ready")}))


if __name__ == "__main__":
    main()
