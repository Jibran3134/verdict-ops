"""Measure saved model predictions against reviewed labels; never invent comparison numbers."""

import argparse
import json
import statistics
from pathlib import Path

from app.schemas import DimensionScore


def measure(predictions: list[dict], labels: dict[str, dict]):
    errors, latencies, costs = [], [], []
    valid, attempted = 0, len(predictions)
    parseable = 0
    citation_total, citation_real = 0, 0
    numeric_references = sum(labels[row["example_id"]]["score"] is not None for row in predictions)
    abstention_references = attempted - numeric_references
    abstention_matches = 0
    dimension_matches, task_valid = 0, 0
    for row in predictions:
        gold = labels[row["example_id"]]
        try:
            json.loads(row["output"])
            parseable += 1
        except (ValueError, TypeError):
            pass
        try:
            if row.get("api_error"):
                raise ValueError("Provider did not complete this prediction successfully")
            score = DimensionScore.model_validate_json(row["output"])
            valid += 1
            if gold.get("dimension") and score.dimension.value != gold["dimension"]:
                raise ValueError("Prediction is for the wrong dimension")
            dimension_matches += 1
            if score.score is None and (score.confidence != 0 or score.evidence_ids):
                raise ValueError("Malformed abstention")
            allowed = {e["evidence_id"] for e in gold["evidence"]}
            citation_total += len(score.evidence_ids)
            citation_real += sum(evidence_id in allowed for evidence_id in score.evidence_ids)
            if not set(score.evidence_ids) <= allowed:
                raise ValueError("Prediction cites evidence outside its supplied context")
            task_valid += 1
            if gold["score"] is None:
                abstention_matches += score.score is None
            elif score.score is not None:
                errors.append(abs(score.score - gold["score"]))
        except (ValueError, KeyError):
            pass
        if row["latency_ms"] is not None:
            latencies.append(row["latency_ms"])
        costs.append(row["cost_usd"])
    return {
        "examples": attempted,
        "scored_examples": len(errors),
        "mae": statistics.mean(errors) if errors else None,
        "within_one_point": sum(e <= 1 for e in errors) / numeric_references if numeric_references else None,
        "numeric_score_coverage": len(errors) / numeric_references if numeric_references else None,
        "abstention_agreement": abstention_matches / abstention_references if abstention_references else None,
        "valid_json_rate": valid / attempted if attempted else None,
        "schema_valid_rate": valid / attempted if attempted else None,
        "parseable_json_rate": parseable / attempted if attempted else None,
        "api_error_rate": sum(bool(r.get("api_error")) for r in predictions) / attempted if attempted else None,
        "dimension_match_rate": dimension_matches / attempted if attempted else None,
        "task_valid_rate": task_valid / attempted if attempted else None,
        "real_evidence_rate": citation_real / citation_total if citation_total else None,
        "mean_latency_ms": statistics.mean(latencies) if latencies else None,
        "latency_measured_examples": len(latencies),
        "mean_cost_usd": statistics.mean(costs) if costs else None,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("labels", type=Path)
    p.add_argument("predictions", nargs=3, type=Path, help="Base, fine-tuned, hosted prediction JSONL files")
    p.add_argument("--output", type=Path, default=Path("data/runtime/model-comparison.json"))
    p.add_argument("--selection", type=Path, help="Use the same frozen comparison subset as inference")
    args = p.parse_args()
    labels = {r["example_id"]: r for r in (json.loads(line) for line in args.labels.read_text(encoding="utf-8").splitlines())}
    if not labels or any(not r.get("human_checked") for r in labels.values()):
        raise SystemExit("Comparison requires held-out human-checked labels")
    if any(r.get("split") == "validation" for r in labels.values()):
        raise SystemExit("Final comparison must not use validation labels")
    if args.selection:
        selection = json.loads(args.selection.read_text(encoding="utf-8"))
        identifiers = selection["example_ids"]
        if len(set(identifiers)) != len(identifiers) or not set(identifiers) <= set(labels):
            raise SystemExit("Comparison selection contains duplicate or unknown labels")
        labels = {identifier: labels[identifier] for identifier in identifiers}
    results = {}
    expected = set(labels)
    for name, path in zip(("base", "fine_tuned", "hosted"), args.predictions):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if {r["example_id"] for r in rows} != expected or len(rows) != len(expected):
            raise SystemExit("All models must be compared on the same examples exactly once")
        results[name] = measure(rows, labels)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise SystemExit("Preserve existing comparison results; choose a fresh output path")
    args.output.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
