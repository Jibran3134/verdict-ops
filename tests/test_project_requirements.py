"""Enforce written PDF minimums without inventing review dates or named peer rules."""

import csv
import hashlib
import json

import pytest

from jobs.finetune.apply_reviews import apply_reviews
from jobs.finetune.dataset import validate_project_three_way
from jobs.finetune.pilot import ROOT, write_jsonl
from jobs.finetune.proposal_pack import load

DATA = ROOT / "data/training/scorer-natural-v4-reviewed"


def test_user_confirmed_review_passes_project_minimums_without_dates_or_fake_authors():
    rows = load(DATA / "annotations.jsonl")
    train, validation, test = validate_project_three_way(DATA / "annotations.jsonl")
    assert [len(train), len(validation), len(test)] == [672, 156, 144]
    assert all(row["human_checked"] == (row["split"] == "test") for row in rows)
    assert all(row["reviewed_at"] is None for row in rows)
    assert all(row["labeler"] == "Codex" for row in rows)
    assert all(row["checked_by"] == ["Jibran3134", "AlishbaNasir-eng"] for row in rows if row["split"] == "test")
    # Deliberately missing per-dimension anchors are visible, not fabricated.
    assert not any(r["dimension"] == "competition" and r["score"] == 5 for r in rows)
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    for name, digest in manifest["files"].items():
        assert hashlib.sha256((DATA / name).read_bytes()).hexdigest() == digest
    assert len(load(DATA / "export/test-labels.jsonl")) == 144


def test_project_gate_still_requires_sixty_hand_checks_and_all_numeric_levels(tmp_path):
    rows = load(DATA / "annotations.jsonl")
    checked = [r for r in rows if r["human_checked"]]
    for row in checked[59:]:
        row["human_checked"] = False
    path = tmp_path / "too-few-checks.jsonl"
    write_jsonl(path, rows)
    with pytest.raises(ValueError, match="60 hand-checked"):
        validate_project_three_way(path)
    rows = load(DATA / "annotations.jsonl")
    for row in rows:
        if row["split"] == "train" and row["score"] is not None:
            row["score"] = 2
    write_jsonl(path, rows)
    with pytest.raises(ValueError, match="all score levels"):
        validate_project_three_way(path)


def test_review_import_accepts_a_real_confirmation_without_optional_personal_fields():
    draft = ROOT / "data/training/scorer-natural-v4-draft"
    rows = load(draft / "annotations.jsonl")
    with (draft / "review.csv").open(encoding="utf-8", newline="") as stream:
        review = next(row for row in csv.DictReader(stream) if row["split"] == "test")
    review.update(context_confirmed="true", human_checked="true", annotator="", reviewer="")
    review.pop("reviewed_at")
    result = apply_reviews(rows, [review])
    row = next(r for r in result if r["example_id"] == review["example_id"])
    assert row["human_checked"] and row["reviewed_at"] is None
    assert row["annotator"] == "" and row["reviewer"] is None
