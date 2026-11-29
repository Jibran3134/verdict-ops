"""Run bounded ingestion and evaluate the actual cluster KB; archive genuine reports."""

import argparse
import copy
import json
import re
import time
from pathlib import Path

import yaml

from scripts.release import kubectl


def image(role):
    obj = json.loads(kubectl("get", f"deployment/{role}", "-o", "json", capture_output=True, text=True).stdout)
    return obj["spec"]["template"]["spec"]["containers"][0]["image"]


def execute_job(name, spec):
    spec.update(ttlSecondsAfterFinished=86400, activeDeadlineSeconds=900, backoffLimit=0)
    spec["template"]["spec"]["imagePullSecrets"] = [{"name": "verdictops-registry"}]
    obj = {"apiVersion": "batch/v1", "kind": "Job", "metadata": {"name": name}, "spec": spec}
    kubectl("create", "-f", "-", input=yaml.safe_dump(obj), text=True)
    deadline = time.monotonic() + 930
    success = False
    while time.monotonic() < deadline:
        status = json.loads(kubectl("get", f"job/{name}", "-o", "json", capture_output=True, text=True).stdout)["status"]
        if status.get("succeeded"):
            success = True
            break
        if any(c["type"] == "Failed" and c["status"] == "True" for c in status.get("conditions", [])):
            break
        time.sleep(3)
    log = kubectl("logs", f"job/{name}", capture_output=True, text=True).stdout
    path = Path(f"data/runtime/{name}.log")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(log, encoding="utf-8")
    if not success:
        raise RuntimeError(f"{name} failed; inspect its archived log")
    return log


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+", args.build):
        parser.error("--build must be a numeric Jenkins build number")
    objects = list(yaml.safe_load_all(Path("k8s/jobs.yaml").read_text(encoding="utf-8")))
    source = next(obj for obj in objects if obj["kind"] == "CronJob")
    ingestion = copy.deepcopy(source["spec"]["jobTemplate"]["spec"])
    ingestion["template"]["spec"]["containers"][0].update(
        image=image("scouts"), command=["python", "-m", "jobs.ingest", "--source", "all", "--limit", "10"]
    )
    log = execute_job("nightly-ingest-" + args.build, ingestion)
    collected = []
    for line in log.splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if "source" in entry and "examined" in entry:
            collected.append(entry)
    if len(collected) != 3 or any(entry["errors"] for entry in collected):
        raise RuntimeError("A public source failed; inspect the archived ingestion report")
    evaluation = copy.deepcopy(next(obj for obj in objects if obj["kind"] == "Job")["spec"])
    evaluation["template"]["spec"]["containers"][0].update(
        image=image("ingestion"), command=["python", "-m", "jobs.evaluate", "--gate", "--remote-kb", "--print-report"]
    )
    log = execute_job("nightly-evaluation-" + args.build, evaluation)
    report = next(json.loads(line.split("=", 1)[1]) for line in log.splitlines() if line.startswith("VERDICTOPS_EVALUATION_JSON="))
    report["ingestion"] = [{k: v for k, v in entry.items() if k != "drift"} for entry in collected]
    Path("data/runtime/nightly-evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"backend": report["backend"], "recall_at_5": report["retrieval"]["recall_at_k"], "sources": len(collected)}))


if __name__ == "__main__":
    main()
