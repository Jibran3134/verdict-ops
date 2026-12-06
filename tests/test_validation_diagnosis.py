import json
from pathlib import Path

import pytest

from jobs.finetune.validation_diagnosis import choose, messages, validation_rows
from jobs.finetune.validation_report import summarize


ROOT = Path(__file__).resolve().parents[1]


def validation_export():
    return [json.loads(s) for s in (ROOT / "data/training/scorer-natural-v4-reviewed/export/validation.jsonl").read_text(encoding="utf-8").splitlines()]


def test_validation_selection_is_deterministic_and_covers_observed_score_anchors():
    rows = validation_export()
    chosen = choose(rows)
    assert chosen == choose(list(reversed(rows)))
    assert len(chosen) == 36 and len({r["example_id"] for r in chosen}) == 36
    for dimension in {r["dimension"] for r in rows}:
        def scores(group):
            return {json.loads(r["messages"][-1]["content"])["score"] for r in group if r["dimension"] == dimension}
        assert scores(chosen) == scores(rows)


def test_final_test_and_duplicate_rows_cannot_enter_validation_experiment():
    row = validation_export()[0]
    with pytest.raises(ValueError, match="final test"):
        validation_rows([{**row, "split": "test"}])
    with pytest.raises(ValueError, match="Duplicate"):
        validation_rows([row, row])


def test_contract_changes_only_system_instructions_and_never_sends_gold():
    row = validation_export()[0]
    original = json.dumps(row)
    baseline, treatment = messages(row, "original"), messages(row, "clarified")
    assert len(baseline) == len(treatment) == 2
    assert treatment[1] == baseline[1] == row["messages"][1]
    assert treatment[0]["content"].startswith(baseline[0]["content"])
    assert row["messages"][-1] not in treatment
    changed_gold = {**row, "messages": [*row["messages"][:-1], {"role": "assistant", "content": "DIFFERENT GOLD"}]}
    assert messages(changed_gold, "clarified") == treatment
    assert json.dumps(row) == original
    assert "never an array" in treatment[0]["content"]
    assert "Missing deployment conditions still require abstention" in treatment[0]["content"]


def test_paired_report_counts_new_false_scores_and_keeps_all_numeric_references():
    from app.schemas import DimensionScore
    labels = {"a": {"dimension": "risk", "score": 2, "evidence": [{"evidence_id": "fixture"}]},
              "b": {"dimension": "risk", "score": None, "evidence": [{"evidence_id": "fixture"}]}}
    def prediction(identifier, variant, score):
        value = DimensionScore(dimension="risk", score=score, confidence=0 if score is None else 0.5,
                               evidence_ids=[] if score is None else ["fixture"], reason="Unit-test fixture")
        return {"example_id": identifier, "variant": variant, "output": value.model_dump_json(),
                "latency_ms": 1, "cost_usd": 0}
    rows = [prediction("a", "original", None), prediction("a", "clarified", 2),
            prediction("b", "original", None), prediction("b", "clarified", 5)]
    result = summarize(rows, labels)
    assert result["variants"]["original"]["unexpected_abstentions"] == 1
    assert result["variants"]["clarified"]["within_one_point"] == 1
    assert result["variants"]["clarified"]["numeric_predictions_on_abstention_references"] == 1
    assert result["variants"]["clarified"]["abstention_agreement"] == 0
    assert result["paired_within_one_or_correct_abstention"] == {"original_only": 1, "clarified_only": 1}
    with pytest.raises(ValueError, match="once"):
        summarize(rows[:-1], labels)
    with pytest.raises(ValueError, match="once"):
        summarize(rows + [rows[0]], labels)


def test_account_continuation_notebook_is_clean_and_runs_inference_only():
    import hashlib
    path = ROOT / "artifacts/Continue-Scorer-Validation.ipynb"
    manifest = json.loads((ROOT / "artifacts/scorer-validation-diagnosis-v1/account-handoff.json").read_text())
    assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest["notebook_sha256"]
    notebook = json.loads(path.read_text(encoding="utf-8"))
    sources = []
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            assert cell["outputs"] == [] and cell["execution_count"] is None
            source = "".join(cell["source"])
            compile(source, "<continuation-notebook>", "exec")
            sources.append(source)
    code = "\n".join(sources)
    assert "jobs.finetune.validation_diagnosis" in code
    assert "jobs.finetune.train" not in code and "HOSTED_API_KEY" not in code
    assert "export/test.jsonl" not in code and "export/train.jsonl" not in code
    assert manifest["model_weights_in_private_bundle"] is True
    assert manifest["credentials_included"] is False
