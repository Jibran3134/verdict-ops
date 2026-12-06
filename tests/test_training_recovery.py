"""Recovery must not silently switch datasets or use an incomplete checkpoint."""

import hashlib
import json

import pytest

from jobs.finetune.train import verify_resume_dataset


def test_recovery_is_tied_to_frozen_data_and_complete_training_state(tmp_path):
    dataset = tmp_path / "annotations.jsonl"
    dataset.write_text("frozen reviewed data", encoding="utf-8")
    output = tmp_path / "run"
    checkpoint = output / "checkpoint-20"
    checkpoint.mkdir(parents=True)
    (output / "run-metadata.json").write_text(json.dumps({"dataset_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest()}))
    for name in ("trainer_state.json", "adapter_model.safetensors", "optimizer.pt", "scheduler.pt"):
        (checkpoint / name).write_text("test fixture, not real weights", encoding="utf-8")
    verify_resume_dataset(dataset, checkpoint, output)
    dataset.write_text("different data", encoding="utf-8")
    with pytest.raises(ValueError, match="different dataset"):
        verify_resume_dataset(dataset, checkpoint, output)
    with pytest.raises(ValueError, match="belong"):
        verify_resume_dataset(dataset, checkpoint, tmp_path / "other-output")
    dataset.write_text("frozen reviewed data", encoding="utf-8")
    (checkpoint / "optimizer.pt").unlink()
    with pytest.raises(ValueError, match="incomplete"):
        verify_resume_dataset(dataset, checkpoint, output)
