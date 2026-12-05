"""Read-only corpus diagnostics: count coverage is not generalization evidence."""

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


def title_key(row):
    """Use only visible title words; no scenario IDs, profiles, evidence or labels."""
    return row["dimension"], tuple(re.findall(r"[a-z0-9]+", row["idea"]["title"].lower())[-2:])


def shortcut_audit(rows):
    votes, fallback = defaultdict(Counter), defaultdict(Counter)
    for row in rows:
        if row["split"] == "train" and row.get("label_status") == "labeled":
            votes[title_key(row)][row["score"]] += 1
            fallback[row["dimension"]][row["score"]] += 1
    by_key = {key: count.most_common(1)[0][0] for key, count in votes.items()}
    default = {key: count.most_common(1)[0][0] for key, count in fallback.items()}
    report = {}
    for split in ("validation", "test"):
        items = [r for r in rows if r["split"] == split and r.get("label_status") == "labeled"]
        dimensions = {}
        for dimension in sorted({r["dimension"] for r in items}):
            group = [r for r in items if r["dimension"] == dimension]
            correct = sum(by_key.get(title_key(r), default.get(dimension)) == r["score"] for r in group)
            covered = sum(title_key(r) in by_key for r in group)
            dimensions[dimension] = {"rows": len(group), "correct": correct,
                                     "exact_accuracy": correct / len(group),
                                     "seen_title_suffix_share": covered / len(group)}
        report[split] = {"rows": len(items), "correct": sum(d["correct"] for d in dimensions.values()),
                         "dimensions": dimensions}
        report[split]["exact_accuracy"] = report[split]["correct"] / len(items) if items else None
    return {"method": "Train majority label by dimension and last two title words; unseen suffix uses dimension majority. Includes abstentions as a class. No model training.",
            "splits": report,
            "warning": "High accuracy reveals shortcut risk; low accuracy does not establish generalization or correct labels."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annotations", type=Path)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.annotations.read_text(encoding="utf-8").splitlines() if line.strip()]
    print(json.dumps(shortcut_audit(rows), indent=2))


if __name__ == "__main__":
    main()
