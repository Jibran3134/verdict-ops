"""Resolve maintained image tags to immutable digests before a release."""

import json
import subprocess
from pathlib import Path


def main():
    images = {
        "python": "python:3.12-slim",
        "node": "node:24-alpine",
        "nginx": "nginxinc/nginx-unprivileged:stable-alpine",
        "postgres": "pgvector/pgvector:pg17",
        "redis": "redis:7.4-alpine",
    }
    resolved = {}
    for name, image in images.items():
        result = subprocess.run(
            ["docker", "buildx", "imagetools", "inspect", image, "--format", "{{.Manifest.Digest}}"],
            check=True,
            capture_output=True,
            text=True,
        )
        digest = result.stdout.strip()
        if not digest.startswith("sha256:"):
            raise ValueError("Unexpected registry digest")
        resolved[name] = image + "@" + digest
        print(name + ": digest pinned")
    Path("config/base-images.json").write_text(json.dumps(resolved, indent=2))


if __name__ == "__main__":
    main()
