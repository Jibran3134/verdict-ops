"""The GPU handoff contains approved source/data, not credentials or fake results."""

import hashlib
import json
import zipfile

from jobs.finetune.pilot import ROOT


def test_colab_bundle_and_unexecuted_notebook_have_valid_hashes_and_no_weights():
    artifact = ROOT / "artifacts/scorer-reviewed-colab.zip"
    manifest = json.loads(artifact.with_suffix(".manifest.json").read_text(encoding="utf-8"))
    assert hashlib.sha256(artifact.read_bytes()).hexdigest() == manifest["bundle_sha256"]
    notebook = ROOT / "artifacts/Train-Reviewed-Scorer-Colab.ipynb"
    assert hashlib.sha256(notebook.read_bytes()).hexdigest() == manifest["notebook_sha256"]
    cells = json.loads(notebook.read_text(encoding="utf-8"))["cells"]
    assert all(c["outputs"] == [] and c["execution_count"] is None for c in cells if c["cell_type"] == "code")
    with zipfile.ZipFile(artifact) as archive:
        inventory = json.loads(archive.read("bundle-manifest.json"))
        for name, digest in inventory.items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest
            assert not name.startswith("/") and ".." not in name.split("/")
            assert not any(term in name for term in (".env", ".secrets", "data/models", "colab-requests", ".safetensors"))
        assert "jobs/finetune/predict.py" in inventory and "requirements-colab.txt" in inventory
        assert "data/training/scorer-natural-v4-reviewed/annotations.jsonl" in inventory
