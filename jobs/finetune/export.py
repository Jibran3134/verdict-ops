"""Export reviewed annotation rows into the exact GPU chat contract."""

import argparse
import json
from pathlib import Path

from jobs.finetune.dataset import validate_and_split, validate_project_three_way


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output exists; choose a fresh output to preserve prior exports")
    held_out_path = Path(__file__).resolve().parents[2] / "eval/verdict_labels.json"
    held_out = json.loads(held_out_path.read_text(encoding="utf-8"))
    forbidden = {row[key] for row in held_out for key in ("idea_id", "group_id") if key in row}
    original = [json.loads(line) for line in args.dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    three_way = any(row.get("split") in ("validation", "test") for row in original)
    try:
        if three_way:
            train, validation, evaluation = validate_project_three_way(args.dataset, forbidden)
        else:
            train, evaluation = validate_and_split(args.dataset, forbidden)
    except ValueError as exc:
        parser.exit(1, f"Dataset is not training-ready: {exc}\n")
    args.output.mkdir(parents=True)
    outputs = (("train.jsonl", train), ("validation.jsonl", validation), ("test.jsonl", evaluation)) if three_way else (
        ("train.jsonl", train), ("evaluation.jsonl", evaluation))
    for name, rows in outputs:
        (args.output / name).write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    evaluation_ids = {row["idea_id"] for row in evaluation}
    gold = [{**row, "example_id": row.get("example_id", f"{row['idea_id']}:{row['dimension']}")}
            for row in original if row["idea_id"] in evaluation_ids and row.get("human_checked")]
    (args.output / ("test-labels.jsonl" if three_way else "evaluation-labels.jsonl")).write_text(
        "".join(json.dumps(row) + "\n" for row in gold), encoding="utf-8",
    )
    print(json.dumps({"training_rows": len(train), "evaluation_rows": len(evaluation),
                      "human_checked_evaluation_rows": sum(row["human_checked"] for row in evaluation)}, indent=2))


if __name__ == "__main__":
    main()
