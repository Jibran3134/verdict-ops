import sys
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from jobs.finetune import serve
from jobs.finetune.validate_neutral_generation import selected_rows


def test_runtime_scoring_overrides_inherited_repetition_penalty(monkeypatch):
    calls = []
    class Batch(dict):
        def to(self, device):
            return self
    class Generated:
        shape = (1, 4)
        def __getitem__(self, index):
            return [1, 2, 3, 4]
    class Model:
        device = "cpu"
        generation_config = SimpleNamespace(repetition_penalty=1.1)
        def generate(self, **kwargs):
            calls.append(kwargs.get("repetition_penalty", self.generation_config.repetition_penalty))
            return Generated()
    tokenizer = SimpleNamespace(eos_token_id=9,
        apply_chat_template=lambda *a, **k: Batch(input_ids=SimpleNamespace(shape=(1, 2))),
        decode=lambda *a, **k: '{"score":null}')
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(inference_mode=nullcontext))
    monkeypatch.setattr(serve, "model", Model())
    monkeypatch.setattr(serve, "tokenizer", tokenizer)
    response = serve.completion(serve.Completion(model="fixture", messages=[{"role": "user", "content": "fixture"}]))
    assert calls == [1.0]
    assert response["usage"] == {"prompt_tokens": 2, "completion_tokens": 2}


def test_neutral_generation_cannot_select_test_or_unknown_cases():
    row = {"example_id": "fixture", "split": "validation", "messages": [
        {"role": "system"}, {"role": "user"}, {"role": "assistant"}]}
    assert selected_rows([row], ["fixture"]) == [row]
    with pytest.raises(ValueError, match="final test"):
        selected_rows([{**row, "split": "test"}], ["fixture"])
    with pytest.raises(ValueError, match="selection"):
        selected_rows([row], ["unknown"])
