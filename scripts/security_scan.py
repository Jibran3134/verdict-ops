"""Use the pinned scanner against the image built by the delivery pipeline."""

import argparse
import json
import re
import subprocess
from pathlib import Path

from scripts.manage import IMAGE_ROLES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True)
    parser.add_argument("--role", choices=IMAGE_ROLES, help="Scan one newly provisioned image; delivery scans all")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{12,40}", args.tag):
        parser.error("--tag must be an immutable commit SHA")
    scanner = json.loads(Path("config/jenkins-images.json").read_text())["TRIVY_IMAGE"]
    for role in [args.role] if args.role else IMAGE_ROLES:
        name = "security-scan.json" if role == "gateway" else f"security-scan-{role}.json"
        output = Path("data/runtime") / name
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", encoding="utf-8") as report:
            result = subprocess.run([
                "docker", "run", "--rm", "--mount", "type=bind,source=/var/run/docker.sock,target=/var/run/docker.sock",
                "-v", "verdictops-trivy-cache:/root/.cache/trivy", scanner, "image", "--scanners", "vuln",
                "--severity", "CRITICAL", "--ignore-unfixed", "--exit-code", "1", "--format", "json",
                f"verdictops-{role}:{args.tag}",
            ], stdout=report)
        if result.returncode:
            raise SystemExit(result.returncode)
        print(f"Image gate passed: {role}; report archived.")


if __name__ == "__main__":
    main()
