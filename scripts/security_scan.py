"""Use the pinned scanner against the image built by the delivery pipeline."""

import argparse
import json
import re
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{12,40}", args.tag):
        parser.error("--tag must be an immutable commit SHA")
    scanner = json.loads(Path("config/jenkins-images.json").read_text())["TRIVY_IMAGE"]
    output = Path("data/runtime/security-scan.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as report:
        result = subprocess.run([
            "docker", "run", "--rm", "--mount", "type=bind,source=/var/run/docker.sock,target=/var/run/docker.sock",
            "-v", "verdictops-trivy-cache:/root/.cache/trivy", scanner, "image", "--scanners", "vuln",
            "--severity", "CRITICAL", "--ignore-unfixed", "--exit-code", "1", "--format", "json",
            f"verdictops-gateway:{args.tag}",
        ], stdout=report)
    if result.returncode:
        raise SystemExit(result.returncode)
    print("Image gate passed: no fixable critical vulnerabilities; scanner report archived.")


if __name__ == "__main__":
    main()
