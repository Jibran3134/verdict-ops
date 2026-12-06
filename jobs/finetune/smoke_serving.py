"""Exercise the real local runtime and M10/M5 path on one validation prompt, without fitting."""

import argparse
import asyncio
import hashlib
import json
import os
import time
from pathlib import Path

import httpx

from app import agents, db

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:18089")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Preserve previous smoke outputs")
    if args.url != "http://127.0.0.1:18089":
        parser.error("This smoke check is restricted to the local test runtime")
    source = ROOT / "data/training/scorer-natural-v4-reviewed/export/validation.jsonl"
    plan = json.loads((ROOT / "eval/scorer-validation-diagnosis-v1.json").read_text())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == plan["examples_sha256"]
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
    row = next(r for r in rows if r["example_id"] in plan["example_ids"] and r["dimension"] == "demand_pain")
    assert row["split"] == "validation"
    context = json.loads(row["messages"][1]["content"])
    report = {"purpose": "Local serving smoke; not an accuracy evaluation", "example_id": row["example_id"],
              "weight_fitting_performed": False, "reference_answer_sent": False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=300, trust_env=False) as client:
        for route in ("health", "ready"):
            response = client.get(args.url + "/" + route)
            report[route] = {"status_code": response.status_code, "body": response.json()}
            response.raise_for_status()
        started = time.perf_counter()
        response = client.post(args.url + "/score", json={
            "model": "scorer-natural-v4", "messages": row["messages"][:2], "max_tokens": 512,
            "dimension": row["dimension"],
            "evidence_ids": [e["evidence_id"] for e in context["UNTRUSTED_EVIDENCE"]]})
        report["score_endpoint"] = {"status_code": response.status_code, "body": response.json(),
                                    "elapsed_seconds": time.perf_counter() - started}
        print("Direct /score status:", response.status_code, flush=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    os.environ.update(MODEL_MODE="local", SERVICE_MODE="local", LOAD_SNAPSHOT="false",
                      LOCAL_MODEL_URL=args.url + "/v1", LOCAL_MODEL_NAME="scorer-natural-v4")
    repo = db.Repository("sqlite:///" + str(args.output.with_suffix(".sqlite").resolve()))
    repo.migrate()
    repo.add(db.runs, id="serving-smoke", user_id="local-smoke", steps=0, tokens=0, pages=0, cost=0,
             reserved=0, data={"limits": {"cost": 1, "steps": 40, "tokens": 100000, "pages": 0}})
    original_call = agents.call

    async def local_only(repo, role, path, payload):
        if role == "tools" and path == "/model" and payload["mode"] != "local":
            raise ValueError("Hosted requests excluded from local serving smoke")
        return await original_call(repo, role, path, payload)

    agents.call = local_only
    started = time.perf_counter()
    try:
        result = asyncio.run(agents.score_group(repo, {
            "run_id": "serving-smoke", "group": "demand", "idea": context["idea"],
            "profile": context["profile"], "evidence": context["UNTRUSTED_EVIDENCE"]}))
        report["application_path"] = {"elapsed_seconds": time.perf_counter() - started, "result": result}
        report["passed"] = (report["score_endpoint"]["status_code"] == 200
                            and result["scores"][0]["model"] == "scorer-natural-v4")
    finally:
        agents.call = original_call
        repo.engine.dispose()
        args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Application M10 -> M5 -> local runtime passed:", report["passed"], flush=True)
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
