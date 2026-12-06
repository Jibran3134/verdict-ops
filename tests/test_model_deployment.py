import json
from pathlib import Path

from scripts import model_runtime


def test_activation_keeps_credentials_out_of_arguments_and_preserves_other_secrets(tmp_path, monkeypatch):
    (tmp_path / ".secrets").mkdir()
    monkeypatch.setattr(model_runtime, "ROOT", tmp_path)
    monkeypatch.setattr(model_runtime, "ROLES", ["tools"])
    monkeypatch.setattr(model_runtime, "env_file", lambda: {
        "HOSTED_API_KEY": "fixture-private-key", "HOSTED_MODEL": "openai/gpt-oss-20b",
        "POSTGRES_PASSWORD": "unrelated-password"})
    calls, patches = [], []

    def kube(*args, **kwargs):
        calls.append(args)
        if "--patch-file" in args:
            patches.append(json.loads(Path(args[-1]).read_text()))

    monkeypatch.setattr(model_runtime, "kubectl", kube)
    model_runtime.activate()
    assert patches == [{"stringData": {"HOSTED_API_KEY": "fixture-private-key", "HOSTED_MODEL": "openai/gpt-oss-20b"}}]
    assert all("fixture-private-key" not in str(call) and "unrelated-password" not in str(call) for call in calls)
    assert not list((tmp_path / ".secrets").iterdir())
