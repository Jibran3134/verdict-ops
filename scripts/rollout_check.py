"""Verify a failed rollout keeps the old replica available, then undo it."""

import json
import secrets
import subprocess
from pathlib import Path

from scripts.manage import kubeconfig, kubectl


def deployment():
    response = kubectl(
        "get", "deployment/verdict", "-n", "idea-validator", "-o", "json", capture_output=True, text=True
    )
    return json.loads(response.stdout)


def main():
    before = deployment()
    original = before["spec"]["template"]["spec"]["containers"][0]["image"]
    if before.get("status", {}).get("availableReplicas", 0) < 1:
        raise SystemExit("A healthy verdict deployment is required before testing rollback")
    invalid = "127.0.0.1:9/rollback-check:" + secrets.token_hex(5)
    changed = False
    report = {"deployment": "verdict", "original_image": original, "trial_image": invalid}
    try:
        kubectl("set", "image", "deployment/verdict", "verdict=" + invalid, "-n", "idea-validator")
        changed = True
        failed = subprocess.run(
            [
                "kubectl",
                "--kubeconfig",
                kubeconfig(),
                "rollout",
                "status",
                "deployment/verdict",
                "-n",
                "idea-validator",
                "--timeout=20s",
            ],
            capture_output=True,
            text=True,
        )
        report["failed_rollout_detected"] = failed.returncode != 0
        report["available_during_failed_rollout"] = deployment().get("status", {}).get("availableReplicas", 0)
        if not report["failed_rollout_detected"] or report["available_during_failed_rollout"] < 1:
            raise AssertionError("Failed rollout did not preserve a healthy old replica")
    finally:
        if changed:
            kubectl("rollout", "undo", "deployment/verdict", "-n", "idea-validator")
            kubectl("rollout", "status", "deployment/verdict", "-n", "idea-validator", "--timeout=120s")
    after = deployment()
    report["restored_image"] = after["spec"]["template"]["spec"]["containers"][0]["image"]
    report["rollback_verified"] = (
        report["restored_image"] == original and after.get("status", {}).get("availableReplicas", 0) >= 1
    )
    assert report["rollback_verified"]
    path = Path("docs/validation/rollback.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
