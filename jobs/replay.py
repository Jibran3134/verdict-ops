"""Offline deterministic replay of recorded verdict inputs; no live provider calls."""

import argparse
import json
from pathlib import Path

from app import db
from app.db import Repository
from app.schemas import VerdictInput
from app.verdict import decide


def replay(repo: Repository, run_id: str):
    row = repo.one(db.runs, id=run_id)
    if not row or not row.get("result") or "scores" not in row["result"]:
        raise ValueError("A completed Validate run is required")
    saved = row["result"]
    reproduced = decide(VerdictInput(scores=saved["scores"], gates=saved["gate_inputs"], goal=saved["goal"]))
    return {
        "run_id": run_id,
        "replayed_verdict": reproduced,
        "matches": all(
            reproduced.get(k) == saved.get(k) for k in ("verdict", "score", "confidence", "stability")
        ),
        "note": "Replays the deterministic decision using recorded scorer/tool outputs; makes no model calls.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = replay(Repository(), args.run_id)
    if args.output:
        args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
