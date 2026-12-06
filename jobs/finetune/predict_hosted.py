"""Run the fixed held-out comparison through M5 with a bounded Groq budget."""

import argparse
import asyncio
import hashlib
import json
import os
import time
from pathlib import Path

from app.tools import client_request
from jobs.finetune.predict import prediction_messages, select_examples


async def predict(examples, key, output, *, budget=0.25):
    # Published GPT OSS 20B token prices: price equivalents, not an invoice.
    input_price, output_price, max_output = 0.17, 0.36, 1500
    charged = 0.0
    with output.open("x", encoding="utf-8") as stream:
        for number, row in enumerate(examples, 1):
            messages = prediction_messages(row)
            upper = len(json.dumps(messages).encode("utf-8")) + 256
            reservation = (upper * input_price + max_output * output_price) / 1e6
            for attempt in range(5):
                if charged + reservation > budget:
                    raise RuntimeError("Hosted comparison budget exhausted; preserve partial outputs")
                charged += reservation  # Keep charged on ambiguous network failure.
                started = time.perf_counter()
                response = await client_request("POST", "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": "Bearer " + key}, json={
                        "model": "openai/gpt-oss-20b", "messages": messages, "temperature": 0,
                        "max_completion_tokens": max_output, "reasoning_effort": "low",
                        "include_reasoning": False, "response_format": {"type": "json_object"}})
                latency = (time.perf_counter() - started) * 1000
                if response.status_code == 429:
                    charged -= reservation
                    if attempt == 4:
                        raise RuntimeError("Groq rate limit persists; partial predictions preserved")
                    try:
                        delay = float(response.headers.get("retry-after", "60"))
                    except ValueError:
                        delay = 60
                    print(json.dumps({"rate_limited": True, "retry_after_seconds": delay}), flush=True)
                    await asyncio.sleep(max(1, delay))
                    continue
                if response.status_code != 200:
                    raise RuntimeError(f"Groq returned HTTP {response.status_code}; response body withheld")
                result = response.json()
                usage = result.get("usage", {})
                actual = (usage.get("prompt_tokens", upper) * input_price
                          + usage.get("completion_tokens", max_output) * output_price) / 1e6
                charged += actual - reservation
                stream.write(json.dumps({"example_id": row["example_id"],
                    "output": result["choices"][0]["message"]["content"], "latency_ms": latency,
                    "cost_usd": actual, "usage": usage,
                    "finish_reason": result["choices"][0].get("finish_reason")}) + "\n")
                stream.flush()
                print(json.dumps({"completed": number, "total": len(examples),
                                  "price_equivalent_usd": round(charged, 6)}), flush=True)
                break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("examples", type=Path)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    from scripts.manage import env_file
    key = os.getenv("HOSTED_API_KEY") or env_file().get("HOSTED_API_KEY", "")
    key = key.strip().strip('"').strip("'")
    if not key:
        parser.error("Configure HOSTED_API_KEY locally; never pass it as a CLI argument")
    selection = json.loads(args.selection.read_text(encoding="utf-8"))
    digest = hashlib.sha256(args.examples.read_bytes()).hexdigest()
    if digest != selection["examples_sha256"]:
        parser.error("Selection belongs to a different test export")
    rows = [json.loads(line) for line in args.examples.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len({r["example_id"] for r in rows}) != len(rows):
        parser.error("Duplicate final-test example")
    if any(r.get("split") != "test" or not r.get("human_checked") for r in rows):
        parser.error("Use the fixed human-checked final test only")
    rows = select_examples(rows, selection)
    if args.output.exists():
        parser.error("Preserve existing predictions; select a fresh output")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.with_suffix(".settings.json").write_text(json.dumps({
        "model": "openai/gpt-oss-20b", "endpoint": "https://api.groq.com/openai/v1",
        "examples": len(rows), "examples_sha256": digest,
        "selection_sha256": hashlib.sha256(args.selection.read_bytes()).hexdigest(),
        "max_completion_tokens": 1500, "reasoning_effort": "low", "temperature": 0,
        "cost_scope": "Published token-price equivalent; credits and actual billing are not measured",
        "price_source": "https://console.groq.com/docs/models", "budget_usd": 0.25,
        "gold_assistant_messages_sent_to_model": False}, indent=2), encoding="utf-8")
    asyncio.run(predict(rows, key, args.output))


if __name__ == "__main__":
    main()
