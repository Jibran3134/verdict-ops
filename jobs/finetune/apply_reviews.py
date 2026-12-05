"""Apply explicitly entered spreadsheet reviews without inventing human checks."""

import argparse
import copy
import csv
import json
from pathlib import Path

from app.schemas import DimensionScore


def boolean(value):
    if value.strip().lower() not in ("true", "false"):
        raise ValueError("Review flags must explicitly say true or false")
    return value.strip().lower() == "true"


def apply_reviews(rows, reviews):
    updated = {row["example_id"]: copy.deepcopy(row) for row in rows}
    if len(updated) != len(rows):
        raise ValueError("Duplicate annotation IDs")
    seen = set()
    for review in reviews:
        identifier = review["example_id"]
        if identifier in seen or identifier not in updated:
            raise ValueError("Duplicate or unknown review ID")
        seen.add(identifier)
        row = updated[identifier]
        if any(review[field] != row[field] for field in ("group_id", "split", "dimension")):
            raise ValueError("Reviews cannot change group, split or dimension")
        row.update(
            score=None if not review["score"].strip() else float(review["score"]),
            confidence=float(review["confidence"]), reason=review["reason"].strip(),
            selected_evidence_ids=json.loads(review["selected_evidence_ids"]),
            context_confirmed=boolean(review["context_confirmed"]),
            human_checked=boolean(review["human_checked"]), annotator=review["annotator"].strip(),
            reviewer=review["reviewer"].strip() or None, reviewed_at=review["reviewed_at"].strip() or None,
        )
        if row["human_checked"] and (
            not row["context_confirmed"] or not row["annotator"] or not row["reviewer"]
            or row["reviewer"] == row["annotator"] or not row["reviewed_at"] or row["split"] not in ("evaluation", "test")
        ):
            raise ValueError("A checked evaluation row needs confirmed context, annotator, separate reviewer and date")
        if row["score"] is None and (row["confidence"] != 0 or row["selected_evidence_ids"]):
            raise ValueError("Abstention must have zero confidence and no citations")
        supplied = {e["evidence_id"] for e in row["evidence"]}
        if not set(row["selected_evidence_ids"]) <= supplied:
            raise ValueError("Review cites unknown evidence")
        DimensionScore(dimension=row["dimension"], score=row["score"], confidence=row["confidence"],
                       reason=row["reason"], evidence_ids=row["selected_evidence_ids"])
    return list(updated.values())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("annotations", type=Path)
    parser.add_argument("reviews", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output exists; preserve existing annotations by choosing a fresh output")
    rows = [json.loads(line) for line in args.annotations.read_text(encoding="utf-8").splitlines() if line.strip()]
    with args.reviews.open(encoding="utf-8-sig", newline="") as stream:
        updated = apply_reviews(rows, list(csv.DictReader(stream)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(row) + "\n" for row in updated), encoding="utf-8")
    print(json.dumps({"rows": len(updated), "human_checked": sum(row["human_checked"] for row in updated)}))


if __name__ == "__main__":
    main()
