"""Check real-source draft provenance, isolation and GPU loss-mask safety."""

import json

import pytest

from app.schemas import DIMENSIONS, DimensionScore
from jobs.finetune.dataset import encode_training_example, validate_and_split
from jobs.finetune.package_data import ROOT, audit, build_rows, training_example


def test_prepared_bank_has_real_excerpts_disjoint_families_and_no_invented_review():
    rows, sources = build_rows()
    report = audit(rows, sources)
    assert report["rows"] == 624 and report["train_rows"] >= 300 and report["evaluation_rows"] >= 60
    assert report["human_checked_rows"] == 0 and report["family_overlap"] == []
    assert report["training_ready"] is False
    assert report["missing_numeric_anchors"]["feasibility"] == []
    by_idea = {}
    for row in rows:
        by_idea.setdefault(row["idea_id"], set()).add(row["dimension"])
        assert row["annotation_schema_version"] == 1 and row["context_confirmed"] is False
        assert row["label_origin"] == "ai_draft" and row["annotator"] == ""
        example = training_example(row)
        score = DimensionScore.model_validate_json(example["messages"][-1]["content"])
        assert score.dimension.value == row["dimension"]
        assert score.score == row["score"]
        assert score.evidence_ids == row["selected_evidence_ids"]
        context = json.loads(example["messages"][1]["content"])
        assert context["idea"]["estimated_hours"] > 0
        assert all(e["quote"] == sources[e["card_id"]]["text"][:450] for e in context["UNTRUSTED_EVIDENCE"])
    assert all(dims == {d.value for d in DIMENSIONS} for dims in by_idea.values())


def test_ai_draft_cannot_pass_the_human_training_gate(tmp_path):
    rows, _ = build_rows()
    path = tmp_path / "draft.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="context has not been confirmed"):
        validate_and_split(path)
    for row in rows:
        row["context_confirmed"] = True  # Synthetic test simulation only, never write into dataset artifacts.
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="60 hand-checked"):
        validate_and_split(path)


def test_dataset_package_has_exact_sums_and_valid_integrity_hashes():
    import hashlib
    import zipfile

    dataset = ROOT / "data/training/scorer-v2"
    manifest = json.loads((dataset / "manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["files"].items():
        assert hashlib.sha256((dataset / name).read_bytes()).hexdigest() == expected
    assert manifest["token_lengths"]["over_2048"] == 0
    assert manifest["token_lengths"]["min_answer_tokens"] > 0
    with zipfile.ZipFile(ROOT / "artifacts/gpu-training-bundle.zip") as archive:
        assert archive.testzip() is None
        names = archive.namelist()
        assert "data/training/scorer-v2/annotations.jsonl" in names
        assert "jobs/finetune/train.py" in names
        assert not any(".env" in name or ".secrets" in name or name.startswith("/") for name in names)


class RecordedTokenizer:
    pad_token_id = 0

    def apply_chat_template(self, messages, tokenize, add_generation_prompt, return_dict=None):
        assert tokenize
        assert return_dict is False  # Transformers 5 returns BatchEncoding by default.
        return [10, 11, 12] if add_generation_prompt else [10, 11, 12, 20, 21]


def test_loss_mask_preserves_every_answer_token_and_ignores_prompt_and_padding():
    result = encode_training_example({"idea_id": "fixture", "messages": [{}, {}, {}]}, RecordedTokenizer(), 8)
    assert result["input_ids"] == [10, 11, 12, 20, 21, 0, 0, 0]
    assert result["labels"] == [-100, -100, -100, 20, 21, -100, -100, -100]
    assert result["attention_mask"] == [1, 1, 1, 1, 1, 0, 0, 0]


def test_sequence_overflow_fails_instead_of_silently_truncating_supervision():
    with pytest.raises(ValueError, match="needs 5 tokens"):
        encode_training_example({"idea_id": "fixture", "messages": [{}, {}, {}]}, RecordedTokenizer(), 4)


def test_dynamic_padding_preserves_supervision_without_fixed_length_waste():
    row = {"idea_id": "fixture", "messages": [{}, {}, {}]}
    result = encode_training_example(row, RecordedTokenizer(), 8, pad_to_max_length=False)
    assert result["input_ids"] == [10, 11, 12, 20, 21]
    assert result["attention_mask"] == [1, 1, 1, 1, 1]
    assert result["labels"] == [-100, -100, -100, 20, 21]
    with pytest.raises(ValueError, match="needs 5 tokens"):
        encode_training_example(row, RecordedTokenizer(), 4, pad_to_max_length=False)


def test_unmodified_review_csv_roundtrip_never_creates_human_labels():
    import csv

    from jobs.finetune.apply_reviews import apply_reviews

    directory = ROOT / "data/training/scorer-v2"
    rows = [json.loads(line) for line in (directory / "annotations.jsonl").read_text(encoding="utf-8").splitlines()]
    with (directory / "review.csv").open(encoding="utf-8-sig", newline="") as stream:
        updated = apply_reviews(rows, list(csv.DictReader(stream)))
    assert updated == rows
    assert not any(row["human_checked"] or row["context_confirmed"] for row in updated)


def test_review_import_rejects_unconfirmed_context_and_changed_splits():
    import csv

    from jobs.finetune.apply_reviews import apply_reviews

    directory = ROOT / "data/training/scorer-v2"
    rows = [json.loads(line) for line in (directory / "annotations.jsonl").read_text(encoding="utf-8").splitlines()]
    with (directory / "review.csv").open(encoding="utf-8-sig", newline="") as stream:
        reviews = list(csv.DictReader(stream))
    example = next(row for row in reviews if row["split"] == "evaluation")
    with pytest.raises(ValueError, match="confirmed context"):
        apply_reviews(rows, [{**example, "human_checked": "true"}])
    with pytest.raises(ValueError, match="cannot change"):
        apply_reviews(rows, [{**example, "split": "train"}])
