"""Run the same frozen validation prompt pairs through Groq, keeping keys local."""

import argparse
import asyncio
import hashlib
import json
from pathlib import Path

from jobs.finetune.predict_hosted import predict
from jobs.finetune.validation_diagnosis import POLICY, messages, validation_rows


async def run(rows, key, output):
    for variant in ("original", "clarified"):
        prepared = [{**row, "messages": messages(row, variant) + [row["messages"][-1]]} for row in rows]
        path = output / (variant + ".jsonl")
        await predict(prepared, key, path, budget=0.125, resume=path.exists())
    combined = output / "predictions.jsonl"
    with combined.open("x", encoding="utf-8") as stream:
        for variant in ("original", "clarified"):
            for line in (output / (variant + ".jsonl")).read_text(encoding="utf-8").splitlines():
                stream.write(json.dumps({**json.loads(line), "variant": variant}) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("examples", type=Path)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="Directory for saved attempts and paired output")
    args = parser.parse_args()
    rows = validation_rows([json.loads(s) for s in args.examples.read_text(encoding="utf-8").splitlines() if s])
    selection = json.loads(args.selection.read_text(encoding="utf-8"))
    digest = hashlib.sha256(args.examples.read_bytes()).hexdigest()
    if (digest != selection["examples_sha256"]
            or selection["policy_sha256"] != hashlib.sha256(POLICY.encode()).hexdigest()
            or selection["variants"] != ["original", "clarified"]):
        parser.error("Validation data or prompt policy differs from the precommitted plan")
    identifiers = selection["example_ids"]
    if len(set(identifiers)) != len(identifiers) or not set(identifiers) <= {r["example_id"] for r in rows}:
        parser.error("Invalid validation selection")
    rows = [r for r in rows if r["example_id"] in set(identifiers)]
    from scripts.manage import env_file
    key = env_file().get("HOSTED_API_KEY", "").strip().strip('"').strip("'")
    if not key:
        parser.error("Configure HOSTED_API_KEY locally; do not pass it as a command argument")
    if (args.output / "predictions.jsonl").exists():
        parser.error("Preserve completed validation predictions")
    settings = {"purpose": "validation-only paired prompt diagnosis; no training or final-test access",
        "model": "openai/gpt-oss-20b", "examples_sha256": digest,
        "selection_sha256": hashlib.sha256(args.selection.read_bytes()).hexdigest(),
        "policy_sha256": hashlib.sha256(POLICY.encode()).hexdigest(),
        "variants": ["original", "clarified"], "cases_per_variant": len(rows),
        "gold_assistant_messages_sent_to_model": False,
        "budget_usd_per_variant": 0.125, "cost_scope": "Published token-price equivalent, not measured billing",
        "temperature": 0, "max_completion_tokens": 1500, "reasoning_effort": "low"}
    args.output.mkdir(parents=True, exist_ok=True)
    sidecar = args.output / "settings.json"
    if sidecar.exists() and json.loads(sidecar.read_text(encoding="utf-8")) != settings:
        parser.error("Saved validation settings differ; preserve the existing run")
    if not sidecar.exists():
        sidecar.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    asyncio.run(run(rows, key, args.output))


if __name__ == "__main__":
    main()
