"""M13 retrieval/verdict evaluation and data-drift report. No generated human labels."""

import argparse
import json
from collections import Counter
from pathlib import Path

from app import db, retrieval
from app.db import Repository, now
from app.schemas import VerdictInput
from app.verdict import decide

ROOT = Path(__file__).resolve().parent.parent


def retrieval_evaluation(repo: Repository, queries: list[dict], k: int = 5, search=None) -> dict:
    hits, reciprocal, recalls = [], [], []
    details = []
    for item in queries:
        result = (search or retrieval.search)(repo, item["query"], limit=k)
        retrieved = [e["card_id"] for e in result["evidence"]]
        expected = set(item["relevant_card_ids"])
        ranks = [i + 1 for i, key in enumerate(retrieved) if key in expected]
        hits.append(bool(ranks))
        reciprocal.append(1 / min(ranks) if ranks else 0)
        recalls.append(len(set(retrieved) & expected) / len(expected) if expected else 0)
        details.append({"query": item["query"], "retrieved": retrieved, "hit": bool(ranks)})
    count = max(1, len(queries))
    return {
        "queries": len(queries),
        "k": k,
        "hit_at_k": sum(hits) / count,
        "recall_at_k": sum(recalls) / count,
        "mrr": sum(reciprocal) / count,
        "details": details,
    }


def verdict_evaluation(cases: list[dict], config: dict | None = None):
    labels = ["GO", "PIVOT", "NO-GO", "INSUFFICIENT_EVIDENCE"]
    matrix = {label: {prediction: 0 for prediction in labels} for label in labels}
    for case in cases:
        actual = decide(VerdictInput.model_validate(case["input"]), config)["verdict"]
        matrix[case["human_verdict"]][actual] += 1
    total = max(1, len(cases))
    return {
        "cases": len(cases),
        "confusion_matrix": matrix,
        "agreement": sum(matrix[label][label] for label in labels) / total,
        "unsafe_go_count": matrix["NO-GO"]["GO"],
    }


def drift_report(repo: Repository, previous: dict | None = None):
    coverage = retrieval.trends(repo)
    counts = Counter()
    for row in repo.many(db.runs):
        result = row.get("result") or {}
        if result.get("verdict"):
            counts[result["verdict"]] += 1
        for idea in result.get("ideas", []):
            counts[idea.get("verdict", "unknown")] += 1
    total = sum(counts.values()) or 1
    distribution = {key: value / total for key, value in counts.items()}
    previous_distribution = (previous or {}).get("verdict_distribution", {})
    shift = (
        sum(
            abs(distribution.get(key, 0) - previous_distribution.get(key, 0))
            for key in set(distribution) | set(previous_distribution)
        )
        / 2
        if previous
        else None
    )
    return {
        "ts": now(),
        "total_cards": coverage["total_cards"],
        "source_counts": coverage["source_counts"],
        "fresh_cards": coverage["fresh_cards"],
        "niche_coverage": {n["name"]: n["size"] for n in coverage["niches"]},
        "verdict_distribution": distribution,
        "distribution_total_variation": shift,
        "baseline_available": previous is not None,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate", action="store_true")
    parser.add_argument("--minimum-recall", type=float)
    parser.add_argument("--remote-kb", action="store_true")
    parser.add_argument("--print-report", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("data/runtime/evaluation.json"))
    args = parser.parse_args()
    if args.minimum_recall is not None and not 0 <= args.minimum_recall <= 1:
        parser.error("--minimum-recall must be between 0 and 1")
    repo = Repository()
    repo.migrate()
    from jobs.snapshot import restore

    restore(repo, only_if_empty=True)
    queries = json.loads((ROOT / "eval/retrieval_queries.json").read_text(encoding="utf-8"))
    def remote_search(repo, query, limit):
        import os

        import httpx

        response = httpx.post(
            os.getenv("KB_URL", "http://kb:8000") + "/search", json={"query": query, "limit": limit},
            headers={"X-Internal-Token": os.environ["INTERNAL_TOKEN"]}, timeout=120, trust_env=False,
        )
        response.raise_for_status()
        return response.json()

    report = {
        "backend": "live-kb" if args.remote_kb else "local-lexical",
        "retrieval": retrieval_evaluation(repo, queries, search=remote_search if args.remote_kb else None),
        "drift": drift_report(repo),
    }
    cases_path = ROOT / "eval/verdict_labels.json"
    if cases_path.exists():
        cases = json.loads(cases_path.read_text(encoding="utf-8"))
        report["verdicts"] = verdict_evaluation(cases) if cases else {"status": "awaiting_human_labels"}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "retrieval": {k: v for k, v in report["retrieval"].items() if k != "details"},
                "drift": report["drift"],
            },
            indent=2,
        )
    )
    baseline = json.loads((ROOT / "eval/retrieval_baseline.json").read_text(encoding="utf-8"))
    minimum = args.minimum_recall if args.minimum_recall is not None else baseline["minimum_recall_at_5"]
    report["minimum_recall_at_5"] = minimum
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if args.print_report:
        print("VERDICTOPS_EVALUATION_JSON=" + json.dumps(report))
    if args.gate and report["retrieval"]["recall_at_k"] < minimum:
        raise SystemExit("Retrieval quality fell below the stored baseline")


if __name__ == "__main__":
    main()
