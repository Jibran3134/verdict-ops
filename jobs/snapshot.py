"""Offline snapshot import, preserving provenance and never manufacturing cards."""

import argparse
import gzip
import json
from pathlib import Path

from app.db import Repository, cards

DEFAULT = Path(__file__).resolve().parent.parent / "data/snapshots/public-cards.json.gz"


def restore(repo: Repository, path: Path = DEFAULT, only_if_empty: bool = False) -> int:
    if only_if_empty and repo.many(cards):
        return 0
    if not path.exists():
        return 0
    with gzip.open(path, "rt", encoding="utf-8") as f:
        rows = json.load(f)
    return sum(repo.upsert_card(row) for row in rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, default=DEFAULT)
    args = parser.parse_args()
    repo = Repository()
    repo.migrate()
    print(json.dumps({"added": restore(repo, args.path)}))
