"""Package verified weights outside Git and install the offline Kubernetes scorer."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

from jobs.finetune.import_model import verify
from jobs.finetune.merge import ADAPTER_SHA256, REVISION
from scripts.manage import ROOT, ROLES, env_file, kubectl, run


def activate():
    kubectl("-n", "idea-validator", "exec", "deployment/tools", "--", "python", "-c",
            "import urllib.request; print(urllib.request.urlopen('http://model-runtime:8080/ready', timeout=10).read().decode())")
    values = {key: value.strip().strip('\"').strip("'") for key, value in env_file().items()}
    if not values.get("HOSTED_API_KEY") or not values.get("HOSTED_MODEL"):
        raise ValueError("Configure the required hosted fallback locally before activation")
    # Pass only the selected fallback settings, never the whole local .env.
    patch = {"stringData": {"HOSTED_API_KEY": values["HOSTED_API_KEY"], "HOSTED_MODEL": values["HOSTED_MODEL"]}}
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ROOT / ".secrets", suffix=".json",
                                     delete=False) as stream:
        json.dump(patch, stream)
        patch_path = Path(stream.name)
    try:
        kubectl("-n", "idea-validator", "patch", "secret", "app-secrets", "--type=merge", "--patch-file", str(patch_path))
    finally:
        patch_path.unlink()
    config = {"MODEL_MODE": "local", "LOCAL_MODEL_URL": "http://model-runtime:8080/v1",
              "LOCAL_MODEL_NAME": "scorer-natural-v4", "MODEL_VERSION": "scorer-natural-v4-reviewed-serving-v3",
              "IDEATION_MODEL_MODE": "hosted", "HOSTED_BASE_URL": values.get("HOSTED_BASE_URL", "https://api.groq.com/openai/v1"),
              "TOKEN_PRICE_INPUT_PER_MILLION": values.get("TOKEN_PRICE_INPUT_PER_MILLION", "0.17"),
              "TOKEN_PRICE_OUTPUT_PER_MILLION": values.get("TOKEN_PRICE_OUTPUT_PER_MILLION", "0.36")}
    kubectl("-n", "idea-validator", "patch", "configmap", "app-config", "--type=merge", "-p", json.dumps({"data": config}))
    for role in ROLES:
        if role != "ui":
            kubectl("-n", "idea-validator", "rollout", "restart", "deployment/" + role)
    for role in ROLES:
        if role != "ui":
            kubectl("-n", "idea-validator", "rollout", "status", "deployment/" + role, "--timeout=600s")
    print("Application uses the local scorer with hosted fallback; verify the final workflow and traces.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "activate"], default="install", nargs="?")
    parser.add_argument("--model", type=Path, default=ROOT / "data/models/scorer-natural-v4-merged")
    parser.add_argument("--tag", help="Verified source commit SHA")
    args = parser.parse_args()
    if args.action == "activate":
        activate()
        return
    if not args.tag:
        parser.error("Installation requires --tag")
    if not 12 <= len(args.tag) <= 40 or any(c not in "0123456789abcdef" for c in args.tag):
        parser.error("Use an immutable source commit SHA")
    reviewed = verify(args.model)
    if reviewed.get("adapter_sha256") != ADAPTER_SHA256 or reviewed.get("base_revision") != REVISION:
        raise ValueError("Model does not match the verified reviewed training run")
    manifest_bytes = (args.model / "serving-manifest.json").read_bytes()
    importer_bytes = (ROOT / "jobs/finetune/import_model.py").read_bytes()
    model_tag = hashlib.sha256(manifest_bytes + importer_bytes).hexdigest()[:12]
    context = ROOT / "data/runtime" / ("scorer-weight-context-" + model_tag)
    if not context.exists():
        (context / "payload").mkdir(parents=True)
        manifest = json.loads(manifest_bytes)
        for name in [*manifest["files"], "serving-manifest.json"]:
            source, destination = args.model / name, context / "payload" / name
            try:
                os.link(source, destination)
            except OSError:
                shutil.copyfile(source, destination)
        shutil.copyfile(ROOT / "jobs/finetune/import_model.py", context / "import_model.py")
    verify(context / "payload")
    # Auth is passed via stdin into an ignored, task-specific Docker config.
    auth = ROOT / ".secrets/scorer-registry-auth"
    auth.mkdir(exist_ok=True)
    password = (ROOT / ".secrets/jenkins/registry-password").read_text().strip()
    run(["docker", "--config", str(auth), "login", "localhost:5055", "-u", "verdictops", "--password-stdin"],
        input=password, text=True, capture_output=True)
    weights = f"localhost:5055/verdictops-scorer-weights:{model_tag}"
    runtime = f"localhost:5055/verdictops-model-runtime:{args.tag}"
    run(["docker", "build", "-f", str(ROOT / "services/model-runtime/weights.Dockerfile"),
         "-t", weights, str(context)])
    run(["docker", "build", "-f", "services/model-runtime/Dockerfile", "-t", runtime,
         "-t", f"verdictops-model-runtime:{args.tag}", "."])
    # Apply the same vulnerability gate before initial model publication.
    run([sys.executable, "-m", "scripts.security_scan", "--tag", args.tag, "--role", "model-runtime"])
    for image in (weights, runtime):
        run(["docker", "--config", str(auth), "push", "--quiet", image])
    text = (ROOT / "k8s/model-runtime.yaml").read_text().replace("MODEL_TAG", model_tag).replace("CODE_TAG", args.tag)
    objects = list(yaml.safe_load_all(text))
    importer = next(o for o in objects if o["kind"] == "Job")
    # Import Jobs have immutable pod templates; include the resource revision.
    import_revision = hashlib.sha256(yaml.safe_dump(importer["spec"]).encode()).hexdigest()[:8]
    importer["metadata"]["name"] += "-" + model_tag + "-" + import_revision
    for obj in objects:
        if obj["kind"] in ("PersistentVolumeClaim", "Job"):
            kubectl("apply", "-f", "-", input=yaml.safe_dump(obj), text=True)
    kubectl("-n", "idea-validator", "wait", "--for=condition=complete", "job/" + importer["metadata"]["name"],
            "--timeout=900s")
    # Free the measured 6-GiB standalone model before loading it in the cluster.
    running = subprocess.run(["docker", "ps", "-q", "--filter", "name=^/verdictops-scorer-bounded-v4$"],
                             capture_output=True, text=True, check=True)
    if running.stdout.strip():
        run(["docker", "stop", "--timeout", "10", "verdictops-scorer-bounded-v4"])
    for obj in objects:
        if obj["kind"] not in ("PersistentVolumeClaim", "Job"):
            kubectl("apply", "-f", "-", input=yaml.safe_dump(obj), text=True)
    kubectl("-n", "idea-validator", "rollout", "status", "deployment/model-runtime", "--timeout=600s")
    output = ROOT / "data/runtime/scorer-kubernetes-install.json"
    output.write_text(json.dumps({"source_tag": args.tag, "weight_image": weights, "runtime_image": runtime,
                                 "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                                 "status": "runtime_ready; application activation not yet performed"}, indent=2))
    print("Offline model ready. Verify M5 scoring before changing application mode.")


if __name__ == "__main__":
    main()
