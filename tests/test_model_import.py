import hashlib
import json

import pytest

from jobs.finetune.import_model import initialize, verify


def package(path, raw=b"trained-weights"):
    path.mkdir()
    (path / "model.safetensors").write_bytes(raw)
    (path / "serving-manifest.json").write_text(json.dumps({"status": "completed", "files": {
        "model.safetensors": {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}}}))


def test_import_is_verified_and_repeatable_without_overwriting(tmp_path):
    source, volume = tmp_path / "payload", tmp_path / "volume"
    package(source)
    volume.mkdir()
    initialize(source, volume)
    initialize(source, volume)
    assert verify(source) == verify(volume / "scorer")
    other = tmp_path / "other"
    package(other, b"different-weights")
    with pytest.raises(ValueError, match="different model"):
        initialize(other, volume)
    assert (volume / "scorer/model.safetensors").read_bytes() == b"trained-weights"


def test_corrupt_source_never_populates_pvc(tmp_path):
    source, volume = tmp_path / "payload", tmp_path / "volume"
    package(source)
    (source / "model.safetensors").write_bytes(b"corrupt")
    volume.mkdir()
    with pytest.raises(ValueError, match="verification"):
        initialize(source, volume)
    assert not list(volume.iterdir())


def test_partial_import_is_preserved_for_inspection(tmp_path):
    source, volume = tmp_path / "payload", tmp_path / "volume"
    package(source)
    (volume / "scorer-importing").mkdir(parents=True)
    with pytest.raises(ValueError, match="Partial import"):
        initialize(source, volume)
