"""Verify registry-packaged weights and initialize a model PVC without network access."""

import hashlib
import json
import shutil
from pathlib import Path


def verify(folder):
    manifest = json.loads((folder / "serving-manifest.json").read_text())
    if manifest.get("status") != "completed" or not manifest.get("files"):
        raise ValueError("Incomplete model package")
    for name, expected in manifest["files"].items():
        if Path(name).name != name or name in (".", ".."):
            raise ValueError("Invalid model filename")
        path = folder / name
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        if path.stat().st_size != expected["bytes"] or digest.hexdigest() != expected["sha256"]:
            raise ValueError(f"Model file failed verification: {name}")
    return manifest


def initialize(source, volume):
    manifest = verify(source)
    destination = volume / "scorer"
    if destination.exists():
        if verify(destination) != manifest:
            raise ValueError("Existing PVC contains a different model; preserve it")
        return
    staging = volume / "scorer-importing"
    if staging.exists():
        raise ValueError("Partial import exists; preserve it for inspection")
    staging.mkdir()
    for name in [*manifest["files"], "serving-manifest.json"]:
        shutil.copyfile(source / name, staging / name)
    verify(staging)
    staging.rename(destination)


if __name__ == "__main__":
    initialize(Path("/payload"), Path("/models"))
    print("Verified model PVC ready")
