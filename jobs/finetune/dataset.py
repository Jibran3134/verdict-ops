import hashlib
import json
from pathlib import Path

from app.schemas import DimensionScore, Profile


def validate_and_split(path: Path, verdict_idea_ids: set[str] | None = None):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    forbidden = verdict_idea_ids or set()
    train, test = [], []
    dimensions = set()
    checked = 0
    reviewed_ids = {r["idea_id"] for r in rows if r.get("human_checked")}
    for row in rows:
        if row["idea_id"] in forbidden:
            raise ValueError("Verdict evaluation ideas must never enter scoring training/evaluation data")
        if row.get("label_status") != "labeled" or "score" not in row or not row.get("reason", "").strip():
            raise ValueError("Dataset contains unlabeled tasks")
        profile = Profile.model_validate(row.get("profile"))
        if row["score"] is None and row.get("confidence") != 0:
            raise ValueError("An explicitly labeled abstention must have confidence zero")
        score = DimensionScore(
            dimension=row["dimension"],
            score=row["score"],
            confidence=row["confidence"],
            evidence_ids=[e["evidence_id"] for e in row["evidence"]] if row["score"] is not None else [],
            reason=row["reason"],
        )
        if row.get("human_checked") and not row.get("annotator"):
            raise ValueError("Hand-checked rows must name their annotator")
        checked += bool(row.get("human_checked"))
        dimensions.add(row["dimension"])
        output = {
            "idea_id": row["idea_id"],
            "human_checked": row.get("human_checked", False),
            "messages": [
                {
                    "role": "system",
                    "content": f"Apply {row['dimension']}@v1. Score 0..5, higher is better. Return evidence-backed score JSON only.",
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {"idea": row["idea"], "profile": profile.model_dump(), "evidence": row["evidence"]}
                    ),
                },
                {"role": "assistant", "content": score.model_dump_json()},
            ],
        }
        # Human-reviewed ideas are reserved for evaluation as a group, never split by dimension row.
        is_test = (
            row["idea_id"] in reviewed_ids
            or int(hashlib.sha256(row["idea_id"].encode()).hexdigest()[:8], 16) % 5 == 0
        )
        (test if is_test else train).append(output)
    if len(rows) < 300 or checked < 60 or len(dimensions) != 6:
        raise ValueError("Need 300 labeled examples, 60 hand-checked examples, and all six dimensions")
    if not train or not test:
        raise ValueError("Need disjoint train and test ideas")
    if len(train) < 300:
        raise ValueError(
            "Need at least 300 training examples after holding evaluation ideas out; label more ideas"
        )
    assert not {r["idea_id"] for r in train} & {r["idea_id"] for r in test}
    return train, test
