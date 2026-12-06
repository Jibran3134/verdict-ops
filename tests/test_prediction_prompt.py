"""Final-test generation must never receive the gold assistant response."""

import json
from collections import Counter

import pytest

from jobs.finetune.pilot import ROOT
from jobs.finetune.predict import prediction_messages, select_examples
from jobs.finetune.proposal_pack import load


def test_all_reviewed_test_prompts_exclude_reference_answers():
    rows = load(ROOT / "data/training/scorer-natural-v4-reviewed/export/test.jsonl")
    assert len(rows) == 144
    for row in rows:
        prompt = prediction_messages(row)
        assert [message["role"] for message in prompt] == ["system", "user"]
        assert row["messages"][-1] not in prompt
        assert len(row["messages"]) == 3  # Source export remains intact.


def test_malformed_prompt_is_rejected_instead_of_guessing_the_reference_boundary():
    with pytest.raises(ValueError, match="reference"):
        prediction_messages({"messages": [{"role": "system"}, {"role": "assistant"}]})


def test_fixed_sixty_example_selection_is_shared_and_cannot_include_unknown_rows():
    rows = load(ROOT / "data/training/scorer-natural-v4-reviewed/export/test.jsonl")
    selection = json.loads((ROOT / "eval/scorer-comparison-v4.json").read_text(encoding="utf-8"))
    chosen = select_examples(rows, selection)
    assert len(chosen) == 60 and all(r["human_checked"] and r["split"] == "test" for r in chosen)
    assert set(Counter(r["dimension"] for r in chosen).values()) == {10}
    with pytest.raises(ValueError, match="outside"):
        select_examples(rows, {"example_ids": ["not-a-held-out-example"]})
    with pytest.raises(ValueError, match="Duplicate"):
        select_examples(rows, {"example_ids": [chosen[0]["example_id"]] * 2})
