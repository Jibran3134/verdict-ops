import json
from types import SimpleNamespace

import pytest

from scripts import security_scan


def test_model_image_scan_failure_stops_delivery_and_keeps_report(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config/jenkins-images.json").write_text(json.dumps({"TRIVY_IMAGE": "fixture-scanner"}))
    monkeypatch.setattr(security_scan, "IMAGE_ROLES", ["gateway", "model-runtime", "kb"])
    scanned = []

    def scan(command, stdout):
        scanned.append(command[-1])
        stdout.write('{"fixture":true}')
        return SimpleNamespace(returncode=1 if "model-runtime" in command[-1] else 0)

    monkeypatch.setattr(security_scan.subprocess, "run", scan)
    monkeypatch.setattr("sys.argv", ["scan", "--tag", "a" * 12])
    with pytest.raises(SystemExit) as error:
        security_scan.main()
    assert error.value.code == 1
    assert scanned == ["verdictops-gateway:" + "a" * 12, "verdictops-model-runtime:" + "a" * 12]
    assert (tmp_path / "data/runtime/security-scan-model-runtime.json").exists()
