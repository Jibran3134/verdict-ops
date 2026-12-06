"""Roll out immutable images; restore the exact prior image references on failure."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

from scripts.manage import ROLES


def kubectl(*args, **kwargs):
    return subprocess.run(["kubectl", "-n", "idea-validator", *args], check=True, **kwargs)


def release(registry, tag, url):
    if not re.fullmatch(r"[a-zA-Z0-9.:/-]+", registry) or not re.fullmatch(r"[a-f0-9]{12,40}", tag):
        raise ValueError("Use a registry hostname/path and an immutable commit SHA")
    previous = {}
    optional = kubectl("get", "deployment/model-runtime", "--ignore-not-found", "-o", "name",
                       capture_output=True, text=True).stdout.strip()
    roles = [*ROLES, *(["model-runtime"] if optional else [])]
    for role in roles:
        obj = json.loads(kubectl("get", f"deployment/{role}", "-o", "json", capture_output=True, text=True).stdout)
        previous[role] = next(c["image"] for c in obj["spec"]["template"]["spec"]["containers"] if c["name"] == role)
    changed = []
    receipt = {"tag": tag, "registry": registry, "previous_images": previous, "status": "deploying"}
    output = Path("data/runtime/release.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        for role in roles:
            image = f"{registry.rstrip('/')}/verdictops-{role}:{tag}"
            kubectl("set", "image", f"deployment/{role}", f"{role}={image}")
            changed.append(role)
        for role in changed:
            kubectl("rollout", "status", f"deployment/{role}",
                    "--timeout=600s" if role in ("kb", "model-runtime") else "--timeout=240s")
        subprocess.run([sys.executable, "-m", "scripts.smoke", "--url", url], check=True)
        objects = list(yaml.safe_load_all(Path("k8s/jobs.yaml").read_text(encoding="utf-8")))
        for obj in objects:
            if obj and obj["kind"] == "CronJob":
                for container in obj["spec"]["jobTemplate"]["spec"]["template"]["spec"]["containers"]:
                    role = "scouts" if container["name"] == "ingest" else "ingestion"
                    container["image"] = f"{registry.rstrip('/')}/verdictops-{role}:{tag}"
                obj["spec"]["jobTemplate"]["spec"]["template"]["spec"]["imagePullSecrets"] = [{"name": "verdictops-registry"}]
                kubectl("apply", "-f", "-", input=yaml.safe_dump(obj), text=True)
        receipt["status"] = "deployed_and_smoke_passed"
    except (subprocess.CalledProcessError, OSError) as exc:
        receipt.update(status="failed", error=str(exc), rollback_errors=[])
        for role in changed:
            try:
                kubectl("set", "image", f"deployment/{role}", f"{role}={previous[role]}")
                kubectl("rollout", "status", f"deployment/{role}", "--timeout=240s")
            except (subprocess.CalledProcessError, OSError) as rollback_error:
                receipt["rollback_errors"].append(str(rollback_error))
        receipt["status"] = "rollback_failed" if receipt["rollback_errors"] else "rolled_back"
        raise
    finally:
        output.write_text(json.dumps(receipt, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--url", required=True)
    args = parser.parse_args()
    release(args.registry, args.tag, args.url)


if __name__ == "__main__":
    main()
