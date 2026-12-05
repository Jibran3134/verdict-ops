"""Create annotation tasks from real cards. Empty labels are intentionally not training data."""

import argparse
import json
from pathlib import Path

from app.db import Repository, cards
from app.schemas import DIMENSIONS, Evidence, Profile


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, default=Path("data/runtime/annotation_tasks.jsonl"))
    p.add_argument("--ideas", type=int, default=80)
    args = p.parse_args()
    if args.output.exists():
        p.error("Output already exists. Choose another --output path to preserve any annotations.")
    repo = Repository()
    repo.migrate()
    rows = repo.many(cards)[: args.ideas]
    tasks = []
    for index, row in enumerate(rows):
        card = row["data"]
        scenario = index % 3
        profile = Profile(
            skills=["python"],
            hours_per_week=[5, 10, 20][scenario],
            weeks_available=[4, 6, 8][scenario],
            team_size=[1, 2, 2][scenario],
            goal=["course_project", "portfolio", "startup"][scenario],
        ).model_dump()
        idea = {"title": card["name"][:160], "description": card["text"][:700], "estimated_hours": None}
        for dimension in DIMENSIONS:
            tasks.append(
                {
                    "idea_id": card["id"],
                    "idea": idea,
                    "profile": profile,
                    "context_status": "Synthetic student constraints; refine project scope and effort before feasibility labels.",
                    "dimension": dimension.value,
                    "evidence": [
                        Evidence(
                            evidence_id=card["id"] + "#c0", card_id=card["id"], quote=card["text"][:450],
                            name=card["name"], source=card["source"], url=card["url"],
                            independent_key=card["independent_key"], fetched_at=card["fetched_at"],
                            published_at=card.get("published_at"), niche_tags=card.get("niche_tags", []),
                            kind=card.get("kind", "product"),
                        ).model_dump(mode="json")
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
