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
                    "idea": {"title": "Synthetic unit-test idea", "description": "Synthetic project context for unit tests only.", "estimated_hours": 20},
                    "profile": Profile().model_dump(),
                    "dimension": dimension.value,
                    "evidence": [{"evidence_id": f"fixture-{i}#c0", "card_id": f"fixture-{i}", "name": "Unit test fixture", "quote": "Synthetic unit-test evidence", "source": "fixture", "url": "https://example.org/fixture", "independent_key": f"fixture:{i}", "fetched_at": "2026-01-01"}],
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


def test_parseable_json_does_not_count_as_schema_valid_score():
    report = measure([{"example_id": "a", "output": '{"features": []}',
                       "latency_ms": 1, "cost_usd": 0}], {"a": {"score": 3, "evidence": []}})
    assert report["parseable_json_rate"] == 1
    assert report["schema_valid_rate"] == report["valid_json_rate"] == 0
    assert report["within_one_point"] == report["numeric_score_coverage"] == 0


def test_training_preserves_chosen_citations_and_runtime_input_contract(repo, tmp_path):
    path = tmp_path / "labels.jsonl"
    rows = labeled_fixture(path)
    second = {**rows[0]["evidence"][0], "evidence_id": "extra-fixture#c0", "card_id": "extra-fixture", "independent_key": "extra-fixture"}
    rows[0]["evidence"].append(second)
    rows[0]["selected_evidence_ids"] = [second["evidence_id"]]
    path.write_text("\n".join(json.dumps(row) for row in rows))
    train, evaluation = validate_and_split(path)
    item = next(row for row in train + evaluation if row["idea_id"] == "fixture-0" and json.loads(row["messages"][-1]["content"])["dimension"] == rows[0]["dimension"])
    assert json.loads(item["messages"][-1]["content"])["evidence_ids"] == [second["evidence_id"]]
    prompt = json.loads(item["messages"][1]["content"])
    assert "UNTRUSTED_EVIDENCE" in prompt and "computed_features" in prompt
    assert "RUBRIC:" in item["messages"][0]["content"]


def test_profile_variants_cannot_leak_across_split_groups(repo, tmp_path):
    path = tmp_path / "labels.jsonl"
    rows = labeled_fixture(path)
    rows[0].update(group_id="shared-family", split="train")
    rows[6].update(group_id="shared-family", split="evaluation")
    path.write_text("\n".join(json.dumps(row) for row in rows))
    with pytest.raises(ValueError, match="family"):
        validate_and_split(path)


def test_duplicate_examples_cannot_inflate_training_count(repo, tmp_path):
    path = tmp_path / "labels.jsonl"
    rows = labeled_fixture(path)
    rows.append(rows[0])
    path.write_text("\n".join(json.dumps(row) for row in rows))
    with pytest.raises(ValueError, match="Duplicate"):
        validate_and_split(path)


def test_reviewed_export_retains_comparison_ids_and_only_checked_gold(repo, tmp_path, monkeypatch):
    from jobs.finetune import export

    path = tmp_path / "synthetic-labels.jsonl"
    rows = labeled_fixture(path)
    target = tmp_path / "export"
    monkeypatch.setattr("sys.argv", ["export", str(path), "--output", str(target)])
    export.main()
    evaluation = [json.loads(line) for line in (target / "evaluation.jsonl").read_text().splitlines()]
    gold = [json.loads(line) for line in (target / "evaluation-labels.jsonl").read_text().splitlines()]
    assert len(gold) == sum(bool(row["human_checked"]) for row in rows) == 60
    assert all(row["human_checked"] and row["evidence"] for row in gold)
    assert {row["example_id"] for row in gold} <= {row["example_id"] for row in evaluation}
