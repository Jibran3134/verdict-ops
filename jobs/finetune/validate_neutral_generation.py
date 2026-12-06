"""Validate one explicit decoding correction with the existing adapter; no fitting."""

import argparse
import hashlib
import importlib.metadata
import json
import time
import traceback
import zipfile
from pathlib import Path


BASE = "Qwen/Qwen2.5-1.5B-Instruct"
REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
ADAPTER_SHA = "b2e7f985d64ae3a66d2243f6ddc62b76c1b3b3765a3dfa475651193bcb7cb4a5"


def selected_rows(bank, identifiers):
    if not bank or any(r.get("split") != "validation" for r in bank):
        raise ValueError("Validation data only; final test is forbidden")
    if len({r["example_id"] for r in bank}) != len(bank):
        raise ValueError("Duplicate source row")
    if len(set(identifiers)) != len(identifiers) or not set(identifiers) <= {r["example_id"] for r in bank}:
        raise ValueError("Invalid frozen selection")
    rows = [r for r in bank if r["example_id"] in set(identifiers)]
    if any([m["role"] for m in r["messages"]] != ["system", "user", "assistant"] for r in rows):
        raise ValueError("Malformed validation messages")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    source = root / "data/training/scorer-natural-v4-reviewed/export/validation.jsonl"
    plan_path = root / "eval/scorer-validation-diagnosis-v1.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if hashlib.sha256(source.read_bytes()).hexdigest() != plan["examples_sha256"]:
        parser.error("Validation data differs from the frozen selection")
    rows = selected_rows([json.loads(s) for s in source.read_text(encoding="utf-8").splitlines() if s], plan["example_ids"])
    adapter = root / "data/models/scorer-lora-run2"
    if hashlib.sha256((adapter / "adapter_model.safetensors").read_bytes()).hexdigest() != ADAPTER_SHA:
        parser.error("Adapter differs from the trained model")
    baseline = root / "data/runtime/validation-account-handoff-v1"
    baseline_settings = json.loads((baseline / "predictions.settings.json").read_text(encoding="utf-8"))
    if (baseline_settings["adapter_sha256"] != ADAPTER_SHA
            or baseline_settings["selection_sha256"] != hashlib.sha256(plan_path.read_bytes()).hexdigest()):
        parser.error("Saved baseline differs from this model or selection")
    original = [json.loads(s) for s in (baseline / "predictions.jsonl").read_text(encoding="utf-8").splitlines() if s]
    original = [r for r in original if r["variant"] == "original"]
    if len(original) != len(rows) or {r["example_id"] for r in original} != {r["example_id"] for r in rows}:
        parser.error("The complete original-prompt baseline must be preserved")
    folder = root / "data/runtime/scorer-neutral-generation-v1"
    if folder.exists():
        parser.error("Preserve an existing run; inspect its files before repeating")
    folder.mkdir(parents=True)
    started = time.perf_counter()
    completed = False
    count = 0
    stage = "loading inference dependencies"
    try:
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        if not torch.cuda.is_available():
            raise ValueError("Use the existing GPU runtime")
        tokenizer = AutoTokenizer.from_pretrained(BASE, revision=REVISION)
        tokenizer.pad_token = tokenizer.eos_token
        if not tokenizer.chat_template:
            raise ValueError("The pinned base tokenizer is missing its chat template")
        stage = "loading existing base and adapter"
        model = AutoModelForCausalLM.from_pretrained(BASE, revision=REVISION, device_map="auto",
            dtype=torch.float16, attn_implementation="sdpa",
            quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16))
        model = PeftModel.from_pretrained(model, str(adapter), is_trainable=False)
        model.eval()
        settings = {"purpose": "Validation-only decoding correction; no fitting or final-test access",
            "base": BASE, "base_revision": REVISION, "adapter_sha256": ADAPTER_SHA,
            "examples_sha256": plan["examples_sha256"],
            "selection_sha256": hashlib.sha256(plan_path.read_bytes()).hexdigest(),
            "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "prompt_variant": "original", "cases": len(rows), "repetition_penalty": 1.0,
            "inherited_generation_config": model.generation_config.to_dict(),
            "chat_template_sha256": hashlib.sha256(tokenizer.chat_template.encode()).hexdigest(),
            "max_new_tokens": 512, "do_sample": False, "use_cache": True,
            "gpu": torch.cuda.get_device_name(0), "gold_assistant_messages_sent_to_model": False,
            "cuda": torch.version.cuda,
            "versions": {n: importlib.metadata.version(n) for n in ("torch", "transformers", "peft", "bitsandbytes")},
            "baseline_attempt": "account-handoff-v1/original", "weight_fitting_performed": False,
            "cost_scope": "No hosted API calls; GPU/account charges unmeasured"}
        (folder / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
        with (folder / "predictions.jsonl").open("x", encoding="utf-8") as stream:
            for row in rows:
                stage = f"generating case {count + 1}"
                torch.cuda.synchronize()
                case_start = time.perf_counter()
                inputs = tokenizer.apply_chat_template(row["messages"][:-1], tokenize=True,
                    add_generation_prompt=True, return_dict=False, return_tensors="pt").to(model.device)
                with torch.inference_mode():
                    result = model.generate(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                        max_new_tokens=512, do_sample=False, use_cache=True, repetition_penalty=1.0,
                        pad_token_id=tokenizer.eos_token_id)
                output = tokenizer.decode(result[0, inputs.shape[1]:], skip_special_tokens=True)
                torch.cuda.synchronize()
                stream.write(json.dumps({"example_id": row["example_id"], "output": output,
                    "latency_ms": (time.perf_counter() - case_start) * 1000, "cost_usd": 0}) + "\n")
                stream.flush()
                count += 1
                print(json.dumps({"completed": count, "total": len(rows)}), flush=True)
        completed = True
        stage = "complete"
    except BaseException:
        (folder / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        raise
    finally:
        status = {"completed": completed, "completed_cases": count, "stage": stage,
            "elapsed_seconds": time.perf_counter() - started, "weight_fitting_performed": False,
            "adapter_sha256_after": hashlib.sha256((adapter / "adapter_model.safetensors").read_bytes()).hexdigest()}
        (folder / "status.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
        name = "scorer-neutral-generation-v1-results.zip"
        with zipfile.ZipFile(folder / name, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in folder.iterdir():
                if path.is_file() and path.name != name:
                    archive.write(path, path.name)


if __name__ == "__main__":
    main()
