import json
import subprocess

import pytest

from scripts import release


@pytest.mark.parametrize("has_model", [False, True])
def test_failed_smoke_restores_exact_previous_images(tmp_path, monkeypatch, has_model):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(release, "ROLES", ["gateway", "kb"])
    commands = []
    previous = {"gateway": "old-registry/gateway:abc", "kb": "old-registry/kb:def"}
    if has_model:
        previous["model-runtime"] = "old-registry/model-runtime:123"

    def kube(*args, **kwargs):
        commands.append(args)
        if args[:2] == ("get", "deployment/model-runtime") and "--ignore-not-found" in args:
            return subprocess.CompletedProcess(args, 0, "deployment.apps/model-runtime" if has_model else "")
        if args[0] == "get":
            role = args[1].split("/")[1]
            return subprocess.CompletedProcess(args, 0, json.dumps({
                "spec": {"template": {"spec": {"containers": [{"name": role, "image": previous[role]}]}}}
            }))
        return subprocess.CompletedProcess(args, 0)

    def failed_smoke(*args, **kwargs):
        raise subprocess.CalledProcessError(1, args[0])

    monkeypatch.setattr(release, "kubectl", kube)
    monkeypatch.setattr(release.subprocess, "run", failed_smoke)
    with pytest.raises(subprocess.CalledProcessError):
        release.release("localhost:5055", "a" * 12, "http://test")
    for role, image in previous.items():
        assert ("set", "image", f"deployment/{role}", f"{role}={image}") in commands
    receipt = json.loads((tmp_path / "data/runtime/release.json").read_text())
    assert receipt["status"] == "rolled_back" and receipt["rollback_errors"] == []


def test_release_rejects_mutable_tags_before_contacting_cluster():
    with pytest.raises(ValueError, match="immutable"):
        release.release("localhost:5055", "latest", "http://test")


def test_quality_gate_failure_still_saves_report(repo, tmp_path, monkeypatch):
    from app import db
    from jobs import evaluate

    repo.upsert_card({
        "name": "Cooking planner", "text": "Cooking ingredient substitution and recipe planning.",
        "url": "https://example.org/fixture", "source": "fixture", "independent_key": "fixture:1",
    })
    card_id = repo.many(db.cards)[0]["id"]
    folder = tmp_path / "eval"
    folder.mkdir()
    (folder / "retrieval_queries.json").write_text(json.dumps([
        {"query": "cooking", "relevant_card_ids": [card_id, "missing-fixture"]}
    ]))
    (folder / "retrieval_baseline.json").write_text('{"minimum_recall_at_5": 0.25}')
    (folder / "verdict_labels.json").write_text('[]')
    monkeypatch.setattr(evaluate, "ROOT", tmp_path)
    monkeypatch.setattr(evaluate, "Repository", lambda: repo)
    output = tmp_path / "report.json"
    monkeypatch.setattr("sys.argv", ["evaluate", "--gate", "--minimum-recall", "1.0", "--output", str(output)])
    with pytest.raises(SystemExit, match="below"):
        evaluate.main()
    report = json.loads(output.read_text())
    assert report["retrieval"]["recall_at_k"] == 0.5
    assert report["minimum_recall_at_5"] == 1.0
    assert report["verdicts"]["status"] == "awaiting_human_labels"
