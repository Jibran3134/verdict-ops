"""Create annotation tasks from real cards. Empty labels are intentionally not training data."""

import argparse
import json
from pathlib import Path

from app.db import Repository, cards
from app.schemas import DIMENSIONS


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, default=Path("data/runtime/annotation_tasks.jsonl"))
    p.add_argument("--ideas", type=int, default=60)
    args = p.parse_args()
    repo = Repository()
    repo.migrate()
    rows = repo.many(cards)[: args.ideas]
    tasks = []
    for row in rows:
        card = row["data"]
        for dimension in DIMENSIONS:
            tasks.append(
                {
                    "idea_id": card["id"],
                    "idea": card["name"],
                    "dimension": dimension.value,
                    "evidence": [
                        {"evidence_id": card["id"] + "#c0", "quote": card["text"][:1100], "url": card["url"]}
                    ],
                    "score": None,
                    "confidence": None,
                    "reason": "",
                    "human_checked": False,
                    "annotator": "",
                    "label_status": "unlabeled",
                    "split": "unassigned",
                }
            )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(json.dumps(t) for t in tasks) + "\n", encoding="utf-8")
    print(f"Created {len(tasks)} unlabeled tasks. These do not count as completed training examples.")


if __name__ == "__main__":
    main()
