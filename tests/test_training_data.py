import json

import pytest

from app.schemas import DIMENSIONS, Profile, DimensionScore
from jobs.finetune.dataset import validate_and_split
from jobs.finetune.compare import measure


def labeled_fixture(path):
    rows = []
    for i in range(120):
        for dimension in DIMENSIONS:
            rows.append(
                {
                    "idea_id": f"fixture-{i}",
                    "idea": {"title": "Synthetic unit-test idea"},
                    "profile": Profile().model_dump(),
                    "dimension": dimension.value,
                    "evidence": [{"evidence_id": f"fixture-{i}#c0", "quote": "Synthetic unit-test evidence"}],
                    "score": i % 6,
                    "confidence": 0.8,
                    "reason": "Synthetic test label, not project evaluation data.",
                    "human_checked": i < 10,
                    "annotator": "test-fixture" if i < 10 else "",
                    "label_status": "labeled",
                }
            )
    path.write_text("\n".join(json.dumps(row) for row in rows))
    return rows


def test_training_keeps_profiles_and_human_reviewed_ideas_out(repo, tmp_path):
    path = tmp_path / "labels.jsonl"
    labeled_fixture(path)
    train, test = validate_and_split(path)
    assert len(train) >= 300
    assert sum(row["human_checked"] for row in test) >= 60
    assert not any(row["human_checked"] for row in train)
    assert not {r["idea_id"] for r in train} & {r["idea_id"] for r in test}
    assert "profile" in json.loads(train[0]["messages"][1]["content"])
    with pytest.raises(ValueError, match="Verdict evaluation"):
        validate_and_split(path, {"fixture-0"})


def test_unlabeled_tasks_are_not_treated_as_abstention_labels(repo, tmp_path):
    path = tmp_path / "labels.jsonl"
    rows = labeled_fixture(path)
    rows[0].update(score=None, confidence=0, label_status="unlabeled")
    path.write_text("\n".join(json.dumps(row) for row in rows))
    with pytest.raises(ValueError, match="unlabeled"):
        validate_and_split(path)


def test_comparison_reports_abstention_and_failed_numeric_output():
    output = DimensionScore(dimension="risk", reason="Insufficient test evidence").model_dump_json()
    report = measure(
        [
            {"example_id": "a", "output": output, "latency_ms": 1, "cost_usd": 0},
            {"example_id": "b", "output": "invalid JSON", "latency_ms": 1, "cost_usd": 0},
        ],
        {"a": {"score": None, "evidence": []}, "b": {"score": 4, "evidence": []}},
    )
    assert report["abstention_agreement"] == 1
    assert report["within_one_point"] == 0
    assert report["numeric_score_coverage"] == 0
