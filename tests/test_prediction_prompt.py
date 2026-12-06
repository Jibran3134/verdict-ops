"""Final-test generation must never receive the gold assistant response."""

import pytest

from jobs.finetune.pilot import ROOT
from jobs.finetune.predict import prediction_messages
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
