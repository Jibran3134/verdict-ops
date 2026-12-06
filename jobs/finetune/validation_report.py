"""Summarize complete validation prompt pairs without changing the frozen test report."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from app.schemas import DimensionScore
from jobs.finetune.compare import measure
from jobs.finetune.validation_diagnosis import validation_rows


def summarize(rows, labels):
    variants = {}
    valid = {}
    for name in ("original", "clarified"):
        predictions = [r for r in rows if r["variant"] == name]
        if len(predictions) != len(labels) or {r["example_id"] for r in predictions} != set(labels):
            raise ValueError("Every selected validation case must appear once in both variants")
        valid[name] = {}
        for row in predictions:
            if measure([row], labels)["task_valid_rate"] == 1:
                valid[name][row["example_id"]] = DimensionScore.model_validate_json(row["output"])
        variants[name] = {**measure(predictions, labels),
            "unexpected_abstentions": sum(labels[i]["score"] is not None and p.score is None
                                           for i, p in valid[name].items()),
            "numeric_predictions_on_abstention_references": sum(labels[i]["score"] is None and p.score is not None
                                                               for i, p in valid[name].items())}
    if len(rows) != 2 * len(labels):
        raise ValueError("Unknown or extra prompt variant")
    paired = Counter()
    for identifier, gold in labels.items():
        def correct(name):
            p = valid[name].get(identifier)
            return p is not None and ((p.score is None and gold["score"] is None) or (
                p.score is not None and gold["score"] is not None and abs(p.score - gold["score"]) <= 1))
        a, b = correct("original"), correct("clarified")
        paired["both_correct" if a and b else "original_only" if a else "clarified_only" if b else "neither_correct"] += 1
    return {"variants": variants, "paired_within_one_or_correct_abstention": dict(paired)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("examples", type=Path)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--hosted", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.adapter and not args.hosted:
        parser.error("Supply at least one complete model prediction file")
    source = validation_rows([json.loads(s) for s in args.examples.read_text(encoding="utf-8").splitlines() if s])
    plan = json.loads(args.selection.read_text(encoding="utf-8"))
    if hashlib.sha256(args.examples.read_bytes()).hexdigest() != plan["examples_sha256"]:
        parser.error("Validation source differs from the frozen plan")
    ids = plan["example_ids"]
    if len(set(ids)) != len(ids) or not set(ids) <= {r["example_id"] for r in source}:
        parser.error("Invalid validation selection")
    labels = {r["example_id"]: {**json.loads(r["messages"][-1]["content"]),
        "evidence": json.loads(r["messages"][1]["content"])["UNTRUSTED_EVIDENCE"]}
        for r in source if r["example_id"] in ids}
    result = {"scope": "Stratified validation pilot; not an independent final-test result",
        "selection_sha256": hashlib.sha256(args.selection.read_bytes()).hexdigest(),
        "examples": len(labels), "numeric_references": sum(r["score"] is not None for r in labels.values()), "models": {}}
    for name, path in (("adapter", args.adapter), ("groq", args.hosted)):
        if path is None:
            continue
        rows = [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s]
        result["models"][name] = summarize(rows, labels)
        result["models"][name]["by_dimension"] = {
            d: summarize([r for r in rows if labels[r["example_id"]]["dimension"] == d],
                         {i: r for i, r in labels.items() if r["dimension"] == d})
            for d in sorted({r["dimension"] for r in labels.values()})}
    if args.output.exists():
        parser.error("Preserve existing validation reports; choose a fresh output")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"examples": len(labels), "models": {n: r["variants"] for n, r in result["models"].items()}}, indent=2))


if __name__ == "__main__":
    main()
