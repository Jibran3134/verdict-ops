"""Import genuinely completed student retrieval review; never creates human entries."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--user-confirmed", action="store_true")
    args = parser.parse_args()
    if not args.user_confirmed:
        parser.error("Require actual user confirmation, not an inferred human-review flag")
    original = args.workbook.read_bytes()
    workbook = load_workbook(args.workbook, read_only=True, data_only=True)
    cards = {card["id"] for card in json.loads(gzip.decompress(
        (ROOT / "data/snapshots/public-cards.json.gz").read_bytes()))}
    reviewed = []
    for row in workbook["Queries"].iter_rows(min_row=2, values_only=True):
        if not any(value is not None for value in row):
            continue
        query = str(row[3] or "").strip()
        decision = str(row[4] or "").strip()
        if not query or decision not in ("Accept suggested IDs", "Correct IDs"):
            raise ValueError(f"Student query/relevance decision missing at row {row[0]}")
        raw = row[2] if decision == "Accept suggested IDs" else row[5]
        ids = [value.strip() for value in str(raw or "").replace("\n", ",").split(",") if value.strip()]
        if not ids or not set(ids) <= cards:
            raise ValueError(f"Unknown or missing relevant card IDs at row {row[0]}")
        reviewed.append({"query": query, "relevant_card_ids": ids,
                         "label_status": "Student-written query and relevance review; completion confirmed by user"})
    workbook.close()
    if len(reviewed) < 20 or len({q["query"].casefold() for q in reviewed}) != len(reviewed):
        raise ValueError("Require at least 20 distinct student queries")
    destination = ROOT / "eval/retrieval_queries.json"
    backup = ROOT / "eval/retrieval_queries.ai-draft-v1.json"
    if not backup.exists():
        if not all(q.get("label_status", "").startswith("AI-authored") for q in json.loads(destination.read_text())):
            raise ValueError("Original AI draft cannot be identified safely")
        backup.write_bytes(destination.read_bytes())
    destination.write_text(json.dumps(reviewed, indent=2) + "\n", encoding="utf-8")
    assert args.workbook.read_bytes() == original
    receipt = {"queries": len(reviewed), "user_confirmation": "Workbook completed",
               "workbook_sha256": hashlib.sha256(original).hexdigest(),
               "export_sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
               "scope": "Retrieval evaluation only; scorer data and weights unchanged",
               "review_identity": "User confirmation; no individual authorship or review dates invented"}
    (ROOT / "artifacts/retrieval-review-acceptance.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(f"Imported {len(reviewed)} student queries; original AI draft and workbook preserved")


if __name__ == "__main__":
    main()
