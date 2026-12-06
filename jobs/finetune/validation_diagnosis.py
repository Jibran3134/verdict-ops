"""A validation-only paired prompt experiment; never fits weights or uses final test."""

import argparse
import hashlib
import json
import time
from pathlib import Path

from jobs.finetune.predict import prediction_messages


POLICY = (
    "Output only the JSON object with the eight listed fields, without Markdown or extra fields. "
    "The dimension must be exactly {dimension}. "
    "score is a number from 0 to 5 or null; confidence is a number from 0 to 1; "
    "evidence_ids is an array of supplied ID strings; features is an object mapping names to numbers "
    "(use {{}} if none), never an array. reason is a string; rubric_version is 'v1'; model is 'scorer'. "
    "A non-null score requires at least one relevant supplied evidence ID. An abstention requires "
    "score:null, confidence:0 and evidence_ids:[]. Explain the specific missing information. "
    "Apply the original anchors; do not invent observations to avoid abstention. "
    "The stated scope, student profile, effort, resource and deployment conditions are task assumptions, "
    "not verified external facts. Evaluate the bounded proposal under these explicit conditions. "
    "Citations identify the supplied technical context; do not claim they independently verify those assumptions. "
    "For competition, relevant named alternatives can support limited competitive room without an exhaustive "
    "market survey. Related products alone do not prove direct clones. Sparse coverage cannot justify "
    "few/no competitors or high competitive room. "
    "For risk, assess the stated deployment and safeguards conditionally; do not demand a production "
    "safety certification for a bounded hypothetical prototype. Missing deployment conditions still require "
    "abstention. Do not infer a safeguard that was not stated. "
    "Default zero relevance metadata is not a verified judgment that an excerpt is irrelevant; "
    "assess the excerpt's content. The reason must agree with the emitted score or abstention."
)


def validation_rows(rows):
    if not rows or any(r.get("split") != "validation" for r in rows):
        raise ValueError("This experiment accepts validation rows only; final test is forbidden")
    if len({r["example_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate validation example")
    for row in rows:
        prediction_messages(row)
    return rows


def choose(rows, per_dimension=6):
    """Cover observed validation labels, then fill by a deterministic ID hash."""
    validation_rows(rows)
    selected = []
    for dimension in sorted({r["dimension"] for r in rows}):
        group = sorted((r for r in rows if r["dimension"] == dimension),
                       key=lambda r: hashlib.sha256(r["example_id"].encode()).hexdigest())
        anchors = {}
        for row in group:
            score = json.loads(row["messages"][-1]["content"])["score"]
            anchors.setdefault(score, row)
        if len(anchors) > per_dimension:
            raise ValueError("Selection budget cannot cover observed validation anchors")
        chosen = list(anchors.values())
        chosen += [r for r in group if r not in chosen][:max(0, per_dimension - len(chosen))]
        selected.extend(chosen)
    return sorted(selected, key=lambda r: r["example_id"])


def messages(row, variant):
    prompt = [dict(m) for m in prediction_messages(row)]
    if variant == "clarified":
        prompt[0]["content"] += "\nOUTPUT AND EVIDENCE CONTRACT: " + POLICY.format(
            dimension=json.dumps(row["dimension"]))
    elif variant != "original":
        raise ValueError("Unknown prompt variant")
    return prompt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("examples", type=Path)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = validation_rows([json.loads(s) for s in args.examples.read_text(encoding="utf-8").splitlines() if s])
    selection = json.loads(args.selection.read_text(encoding="utf-8"))
    if hashlib.sha256(args.examples.read_bytes()).hexdigest() != selection["examples_sha256"]:
        parser.error("Validation data does not match the precommitted selection")
    if (selection["policy_sha256"] != hashlib.sha256(POLICY.encode()).hexdigest()
            or selection["variants"] != ["original", "clarified"]):
        parser.error("Prompt contract differs from the precommitted experiment")
    identifiers = selection["example_ids"]
    if len(set(identifiers)) != len(identifiers) or not set(identifiers) <= {r["example_id"] for r in rows}:
        parser.error("Invalid validation selection")
    rows = [r for r in rows if r["example_id"] in set(identifiers)]
    if args.output.exists():
        parser.error("Preserve previous outputs; choose a fresh path")
    import torch
    from peft import PeftModel
    from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig

    if not torch.cuda.is_available():
        parser.error("This quantized validation experiment requires a GPU")
    base = "Qwen/Qwen2.5-1.5B-Instruct"
    tokenizer = AutoTokenizer.from_pretrained(base)
    tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(base, device_map="auto", dtype=torch.float16,
        attn_implementation="sdpa", quantization_config=BitsAndBytesConfig(load_in_4bit=True,
            bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16))
    model = PeftModel.from_pretrained(model, str(args.adapter), is_trainable=False)
    model.eval()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.with_suffix(".settings.json").write_text(json.dumps({
        "purpose": "validation-only paired diagnosis; no weight fitting or final-test predictions",
        "examples_sha256": selection["examples_sha256"],
        "selection_sha256": hashlib.sha256(args.selection.read_bytes()).hexdigest(),
        "policy_sha256": hashlib.sha256(POLICY.encode()).hexdigest(),
        "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "adapter_sha256": hashlib.sha256((args.adapter / "adapter_model.safetensors").read_bytes()).hexdigest(),
        "adapter": str(args.adapter), "base": base, "variants": ["original", "clarified"],
        "cases_per_variant": len(rows), "max_new_tokens": 512, "do_sample": False,
        "gpu": torch.cuda.get_device_name(0), "gold_assistant_messages_sent_to_model": False,
        "cost_scope": "No hosted API calls; GPU charges unmeasured"}, indent=2), encoding="utf-8")
    with args.output.open("x", encoding="utf-8") as stream:
        for i, row in enumerate(rows):
            for variant in ("original", "clarified"):
                torch.cuda.synchronize()
                start = time.perf_counter()
                inputs = tokenizer.apply_chat_template(messages(row, variant), tokenize=True,
                    add_generation_prompt=True, return_dict=False, return_tensors="pt").to(model.device)
                with torch.inference_mode():
                    result = model.generate(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                        max_new_tokens=512, do_sample=False, use_cache=True, pad_token_id=tokenizer.eos_token_id)
                output = tokenizer.decode(result[0, inputs.shape[1]:], skip_special_tokens=True)
                torch.cuda.synchronize()
                stream.write(json.dumps({"example_id": row["example_id"], "variant": variant,
                    "output": output, "latency_ms": (time.perf_counter() - start) * 1000, "cost_usd": 0}) + "\n")
                stream.flush()
                print(json.dumps({"completed_pairs": i, "variant": variant, "total_pairs": len(rows)}), flush=True)


if __name__ == "__main__":
    main()
