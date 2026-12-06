import json
from pathlib import Path

import pytest

from jobs.finetune.validation_diagnosis import choose, messages, validation_rows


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
