from collections import defaultdict

from app import db
from app.db import Repository


def summary(repo: Repository, user_id: str):
    rows = repo.many(db.runs, user_id=user_id)
    trace = [event["data"] for run in rows for event in repo.many(db.events, run_id=run["id"])]
    durations = defaultdict(list)
    for event in trace:
        if event.get("latency_ms", 0) > 0:
            durations[event["agent"]].append(event["latency_ms"])
    return {
        "runs": len(rows),
        "completed": sum(r["status"] == "completed" for r in rows),
        "cost_usd": sum(r["cost"] for r in rows),
        "cost_per_completed_run": sum(r["cost"] for r in rows)
        / max(1, sum(r["status"] == "completed" for r in rows)),
        "tokens_reserved": sum(r["tokens"] for r in rows),
        "cache_hits": sum(bool(t.get("cache_hit")) for t in trace),
        "fallbacks": sum(t.get("decision") == "retry_or_fallback" for t in trace),
        "blocked_injections": sum(t.get("blocked_injections", 0) for t in trace),
        "approvals": sum(len(repo.many(db.approvals, run_id=r["id"])) for r in rows),
        "agent_latency_ms": {name: sum(values) / len(values) for name, values in durations.items()},
        "recent_runs": [
            {"id": r["id"], "status": r["status"], "cost": r["cost"], "created_at": r["created_at"]}
            for r in sorted(rows, key=lambda r: r["created_at"])[-20:]
        ],
    }
