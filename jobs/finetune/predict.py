"""Generate real held-out predictions without ever sending the reference answer."""

import argparse
import hashlib
import json
import time
from pathlib import Path


def prediction_messages(row):
    messages = row["messages"]
    if len(messages) != 3 or [m["role"] for m in messages] != ["system", "user", "assistant"]:
        raise ValueError("Expected one system/user prompt and one held-out reference")
    return messages[:-1]


def select_examples(examples, selection):
    identifiers = selection["example_ids"]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("Duplicate comparison identifier")
    known = {row["example_id"] for row in examples}
    if not set(identifiers) <= known:
        raise ValueError("Comparison identifier is outside the fixed test set")
    return [row for row in examples if row["example_id"] in set(identifiers)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("examples", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--base", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--max-new-tokens", type=int, default=512)
    parser.add_argument("--selection", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output exists; preserve existing predictions")
    examples = [json.loads(line) for line in args.examples.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not examples or any(row.get("split") != "test" or not row.get("human_checked") for row in examples):
        parser.error("Use only the fixed hand-checked final-test export")
    if len({r["example_id"] for r in examples}) != len(examples):
        parser.error("Duplicate evaluation example")
    for row in examples:
        prediction_messages(row)
    if args.selection:
        selection = json.loads(args.selection.read_text(encoding="utf-8"))
        if selection["examples_sha256"] != hashlib.sha256(args.examples.read_bytes()).hexdigest():
            parser.error("Comparison selection belongs to different test data")
        examples = select_examples(examples, selection)
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    if not torch.cuda.is_available():
        parser.error("A GPU is required for this quantized comparison")
    tokenizer = AutoTokenizer.from_pretrained(args.base)
    tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.base, device_map="auto", dtype=torch.float16,
        attn_implementation="sdpa", quantization_config=BitsAndBytesConfig(load_in_4bit=True,
            bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True))
    if args.adapter:
        model = PeftModel.from_pretrained(model, str(args.adapter), is_trainable=False)
    model.eval()
    model.config.use_cache = True
    args.output.parent.mkdir(parents=True, exist_ok=True)
    settings = {"base": args.base, "adapter": str(args.adapter) if args.adapter else None,
        "examples": len(examples), "input_sha256": hashlib.sha256(args.examples.read_bytes()).hexdigest(),
        "selection_sha256": hashlib.sha256(args.selection.read_bytes()).hexdigest() if args.selection else None,
        "greedy": True, "repetition_penalty": 1.0, "max_new_tokens": args.max_new_tokens, "quantization": "NF4 double quantization / float16 compute",
        "gpu": torch.cuda.get_device_name(0), "base_revision": getattr(model.config, "_commit_hash", None),
        "latency_scope": "Tokenization, generation and decoding; excludes model load",
        "cost_scope": "No hosted API calls; GPU/account charges are not measured by cost_usd",
        "gold_assistant_messages_sent_to_model": False}
    args.output.with_suffix(".settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    with args.output.open("w", encoding="utf-8") as stream:
        for n, row in enumerate(examples):
            torch.cuda.synchronize()
            started = time.perf_counter()
            inputs = tokenizer.apply_chat_template(prediction_messages(row), tokenize=True,
                add_generation_prompt=True, return_dict=False, return_tensors="pt").to(model.device)
            with torch.inference_mode():
                outputs = model.generate(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                    max_new_tokens=args.max_new_tokens, do_sample=False, use_cache=True, repetition_penalty=1.0,
                    pad_token_id=tokenizer.eos_token_id)
            text = tokenizer.decode(outputs[0, inputs.shape[1]:], skip_special_tokens=True)
            torch.cuda.synchronize()
            elapsed = (time.perf_counter() - started) * 1000
            stream.write(json.dumps({"example_id": row["example_id"], "output": text,
                                     "latency_ms": elapsed, "cost_usd": 0}) + "\n")
            stream.flush()
            print(json.dumps({"completed": n + 1, "total": len(examples), "latency_ms": round(elapsed, 1)}), flush=True)


if __name__ == "__main__":
    main()
