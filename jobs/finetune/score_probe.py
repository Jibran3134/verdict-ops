"""Validation-only score probability and loss probe; no fitting or generation."""

import argparse
import hashlib
import inspect
import json
import re
import statistics
import time
import traceback
import zipfile
from pathlib import Path


BASE = "Qwen/Qwen2.5-1.5B-Instruct"
REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
ADAPTER_SHA = "b2e7f985d64ae3a66d2243f6ddc62b76c1b3b3765a3dfa475651193bcb7cb4a5"


SAVED_CHAT_TEMPLATE = '{%- if tools %}\n    {{- \'<|im_start|>system\\n\' }}\n    {%- if messages[0][\'role\'] == \'system\' %}\n        {{- messages[0][\'content\'] }}\n    {%- else %}\n        {{- \'You are Qwen, created by Alibaba Cloud. You are a helpful assistant.\' }}\n    {%- endif %}\n    {{- "\\n\\n# Tools\\n\\nYou may call one or more functions to assist with the user query.\\n\\nYou are provided with function signatures within <tools></tools> XML tags:\\n<tools>" }}\n    {%- for tool in tools %}\n        {{- "\\n" }}\n        {{- tool | tojson }}\n    {%- endfor %}\n    {{- "\\n</tools>\\n\\nFor each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\\n<tool_call>\\n{\\"name\\": <function-name>, \\"arguments\\": <args-json-object>}\\n</tool_call><|im_end|>\\n" }}\n{%- else %}\n    {%- if messages[0][\'role\'] == \'system\' %}\n        {{- \'<|im_start|>system\\n\' + messages[0][\'content\'] + \'<|im_end|>\\n\' }}\n    {%- else %}\n        {{- \'<|im_start|>system\\nYou are Qwen, created by Alibaba Cloud. You are a helpful assistant.<|im_end|>\\n\' }}\n    {%- endif %}\n{%- endif %}\n{%- for message in messages %}\n    {%- if (message.role == "user") or (message.role == "system" and not loop.first) or (message.role == "assistant" and not message.tool_calls) %}\n        {{- \'<|im_start|>\' + message.role + \'\\n\' + message.content + \'<|im_end|>\' + \'\\n\' }}\n    {%- elif message.role == "assistant" %}\n        {{- \'<|im_start|>\' + message.role }}\n        {%- if message.content %}\n            {{- \'\\n\' + message.content }}\n        {%- endif %}\n        {%- for tool_call in message.tool_calls %}\n            {%- if tool_call.function is defined %}\n                {%- set tool_call = tool_call.function %}\n            {%- endif %}\n            {{- \'\\n<tool_call>\\n{"name": "\' }}\n            {{- tool_call.name }}\n            {{- \'", "arguments": \' }}\n            {{- tool_call.arguments | tojson }}\n            {{- \'}\\n</tool_call>\' }}\n        {%- endfor %}\n        {{- \'<|im_end|>\\n\' }}\n    {%- elif message.role == "tool" %}\n        {%- if (loop.index0 == 0) or (messages[loop.index0 - 1].role != "tool") %}\n            {{- \'<|im_start|>user\' }}\n        {%- endif %}\n        {{- \'\\n<tool_response>\\n\' }}\n        {{- message.content }}\n        {{- \'\\n</tool_response>\' }}\n        {%- if loop.last or (messages[loop.index0 + 1].role != "tool") %}\n            {{- \'<|im_end|>\\n\' }}\n        {%- endif %}\n    {%- endif %}\n{%- endfor %}\n{%- if add_generation_prompt %}\n    {{- \'<|im_start|>assistant\\n\' }}\n{%- endif %}\n'
SAVED_CHAT_TEMPLATE_SHA = 'cd8e9439f0570856fd70470bf8889ebd8b5d1107207f67a5efb46e342330527f'

def ensure_chat_template(tokenizer):
    """The original training template is required even in a minimal restore bundle."""
    if not getattr(tokenizer, "chat_template", None):
        tokenizer.chat_template = SAVED_CHAT_TEMPLATE
    if hashlib.sha256(tokenizer.chat_template.encode()).hexdigest() != SAVED_CHAT_TEMPLATE_SHA:
        raise ValueError("Tokenizer chat template differs from the saved training template")


def span_indices(offsets, start, end, supervised_start):
    return [i - supervised_start for i, (a, b) in enumerate(offsets)
            if i >= supervised_start and b > start and a < end]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    source = root / "data/training/scorer-natural-v4-reviewed/export/validation.jsonl"
    plan_path = root / "eval/scorer-validation-diagnosis-v1.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if hashlib.sha256(source.read_bytes()).hexdigest() != plan["examples_sha256"]:
        parser.error("Validation source differs from the frozen plan")
    bank = [json.loads(s) for s in source.read_text(encoding="utf-8").splitlines() if s]
    if any(r.get("split") != "validation" for r in bank):
        parser.error("Only validation data is allowed; final test is forbidden")
    identifiers = plan["example_ids"]
    if len(set(identifiers)) != len(identifiers) or not set(identifiers) <= {r["example_id"] for r in bank}:
        parser.error("Invalid validation selection")
    rows = [r for r in bank if r["example_id"] in set(identifiers)]
    adapter = root / "data/models/scorer-lora-run2"
    if hashlib.sha256((adapter / "adapter_model.safetensors").read_bytes()).hexdigest() != ADAPTER_SHA:
        parser.error("Adapter differs from the saved trained model")
    folder = root / "data/runtime/score-decision-probe-v2"
    if folder.exists():
        parser.error("Preserve existing probe output; do not repeat this run blindly")

    import torch
    import torch.nn.functional as functional
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    if not torch.cuda.is_available():
        parser.error("Use the existing GPU runtime")
    started = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(str(adapter), use_fast=True)
    ensure_chat_template(tokenizer)
    tokenizer.pad_token = tokenizer.eos_token
    base = AutoModelForCausalLM.from_pretrained(BASE, revision=REVISION, device_map="auto",
        dtype=torch.float16, attn_implementation="sdpa",
        quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16))
    model = PeftModel.from_pretrained(base, str(adapter), is_trainable=False)
    model.eval()
    supports_keep = "logits_to_keep" in inspect.signature(model.get_base_model().forward).parameters
    candidates = {str(i): tokenizer.encode(str(i), add_special_tokens=False) for i in range(6)}
    candidates["null"] = tokenizer.encode("null", add_special_tokens=False)
    if any(len(ids) != 1 for ids in candidates.values()):
        raise ValueError("This tokenizer needs a different candidate-probability method")
    candidate_ids = {name: ids[0] for name, ids in candidates.items()}

    def forward(ids, keep):
        tensor = torch.tensor([ids], dtype=torch.long, device=model.device)
        kwargs = {"logits_to_keep": keep} if supports_keep else {}
        with torch.inference_mode():
            result = model(input_ids=tensor, attention_mask=torch.ones_like(tensor),
                           use_cache=False, **kwargs)
        return result.logits[0, -keep:, :]

    folder.mkdir(parents=True)
    settings = {"purpose": "Validation-only diagnostic; no fitting, generation, calibration or activation",
        "base": BASE, "base_revision": REVISION, "adapter_sha256": ADAPTER_SHA,
        "examples_sha256": plan["examples_sha256"],
        "selection_sha256": hashlib.sha256(plan_path.read_bytes()).hexdigest(),
        "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "chat_template_sha256": SAVED_CHAT_TEMPLATE_SHA,
        "cases": len(rows), "gpu": torch.cuda.get_device_name(0), "logits_to_keep_supported": supports_keep,
        "score_probability_method": "Next-token probabilities after known dimension/score JSON prefix; no reference score/reason in this forward pass",
        "probability_limitation": "Digit-token probabilities are not probabilities of complete numeric sequences",
        "reference_answers_used_for_teacher_forced_validation_loss": True,
        "reference_scores_used_in_decision_prefix": False, "weight_fitting_performed": False,
        "loss_scope": "Assistant JSON and chat end markers; prompt tokens excluded"}
    (folder / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    records = []
    completed = False
    stage = "starting"
    try:
        with (folder / "cases.jsonl").open("x", encoding="utf-8") as stream:
            for number, row in enumerate(rows, 1):
                stage = f"case {number}: formatting original prompt"
                messages = row["messages"]
                if [m["role"] for m in messages] != ["system", "user", "assistant"]:
                    raise ValueError("Malformed validation chat")
                prompt_text = tokenizer.apply_chat_template(messages[:-1], tokenize=False, add_generation_prompt=True)
                # This known-format prefix contains only the requested dimension, never a gold value.
                prefix = '{"dimension":' + json.dumps(row["dimension"]) + ',"score":'
                prefix_ids = tokenizer.encode(prompt_text + prefix, add_special_tokens=False)
                stage = f"case {number}: score probability forward pass"
                logits = forward(prefix_ids, 1)[-1].float()
                probabilities = torch.softmax(logits, dim=-1)
                probs = {name: float(probabilities[token].item()) for name, token in candidate_ids.items()}
                full_vocab_mode = tokenizer.decode([int(logits.argmax().item())])
                del logits, probabilities

                # Separate teacher-forced evaluation uses references, but never fits model weights.
                full_text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=False)
                stage = f"case {number}: reference tokenization and alignment"
                full_ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=False, return_dict=False)
                prompt_ids = tokenizer.apply_chat_template(messages[:-1], tokenize=True, add_generation_prompt=True, return_dict=False)
                if not full_text.startswith(prompt_text) or full_ids[:len(prompt_ids)] != prompt_ids:
                    raise ValueError("Assistant boundary does not match training")
                encoded = tokenizer(full_text, add_special_tokens=False, return_offsets_mapping=True)
                if encoded["input_ids"] != full_ids:
                    raise ValueError("Offset tokenization differs from the training template")
                target_count = len(full_ids) - len(prompt_ids)
                stage = f"case {number}: teacher-forced loss forward pass"
                logits = forward(full_ids, target_count + 1)[:-1].float()
                targets = torch.tensor(full_ids[len(prompt_ids):], device=logits.device)
                losses = functional.cross_entropy(logits, targets, reduction="none").detach().cpu()
                target = messages[-1]["content"]
                stage = f"case {number}: reference field loss aggregation"
                if full_text[len(prompt_text):len(prompt_text) + len(target)] != target:
                    raise ValueError("Reference offsets are not aligned")
                score_span = re.search(r'"score"\s*:\s*(null|-?\d+(?:\.\d+)?)', target)
                reason_span = re.search(r'"reason"\s*:\s*("(?:\\.|[^"\\])*")', target)
                if score_span is None or reason_span is None:
                    raise ValueError("Missing reference score or reason")
                def indices(match):
                    a, b = match.span(1)
                    return span_indices(encoded["offset_mapping"], len(prompt_text) + a,
                                        len(prompt_text) + b, len(prompt_ids))
                score_indices, reason_indices = indices(score_span), indices(reason_span)
                if not score_indices or not reason_indices:
                    raise ValueError("Reference field has no supervised tokens")
                gold = json.loads(target)["score"]
                numeric_mass = sum(probs[str(i)] for i in range(6))
                record = {"example_id": row["example_id"], "dimension": row["dimension"], "reference_score": gold,
                    "next_token_probabilities": probs, "numeric_digit_mass": numeric_mass,
                    "other_token_mass": max(0, 1 - numeric_mass - probs["null"]),
                    "full_vocabulary_mode_token": full_vocab_mode,
                    "mode_among_candidate_tokens": max(probs, key=probs.get),
                    "numeric_conditional_mode": int(max((str(i) for i in range(6)), key=probs.get)),
                    "supervised_tokens": target_count, "teacher_forced_loss": float(losses.mean()),
                    "score_tokens": len(score_indices), "score_loss_sum": float(losses[score_indices].sum()),
                    "reason_tokens": len(reason_indices), "reason_loss_sum": float(losses[reason_indices].sum())}
                records.append(record)
                stream.write(json.dumps(record) + "\n")
                stream.flush()
                print(json.dumps({"completed": number, "total": len(rows)}), flush=True)
                del logits, losses, targets
        numeric = [r for r in records if r["reference_score"] is not None]
        summary = {"completed_cases": len(records),
            "candidate_mode_null_cases": sum(r["mode_among_candidate_tokens"] == "null" for r in records),
            "numeric_mass_above_null_cases": sum(r["numeric_digit_mass"] > r["next_token_probabilities"]["null"] for r in records),
            "mean_teacher_forced_loss": statistics.mean(r["teacher_forced_loss"] for r in records),
            "pooled_score_token_loss": sum(r["score_loss_sum"] for r in records) / sum(r["score_tokens"] for r in records),
            "pooled_reason_token_loss": sum(r["reason_loss_sum"] for r in records) / sum(r["reason_tokens"] for r in records),
            "numeric_conditional_mode_within_one_diagnostic": sum(abs(r["numeric_conditional_mode"] - r["reference_score"]) <= 1 for r in numeric) / len(numeric),
            "diagnostic_limitation": "Conditional numeric metric ignores abstention and response validity; it is not model accuracy or a validated decoder"}
        (folder / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        completed = True
        stage = "complete"
    except BaseException:
        (folder / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        raise
    finally:
        status = {"completed": completed, "completed_cases": len(records),
                  "stage": stage,
                  "elapsed_seconds": time.perf_counter() - started, "weight_fitting_performed": False,
                  "adapter_sha256_after": hashlib.sha256((adapter / "adapter_model.safetensors").read_bytes()).hexdigest()}
        (folder / "status.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
        archive_name = "scorer-score-decision-probe-v2-results.zip"
        with zipfile.ZipFile(folder / archive_name, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in folder.iterdir():
                if path.is_file() and path.name != archive_name:
                    archive.write(path, path.name)
    print("Probe complete. Download the probe results ZIP; weights and production settings were not changed.")


if __name__ == "__main__":
    main()
