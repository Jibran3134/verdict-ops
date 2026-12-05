"""M13 exports durable SQL events to a trace volume as complete JSONL snapshots."""

import asyncio
import json
import os
import re
import secrets
from pathlib import Path

from sqlalchemy import select

from app import db
from app.db import Repository


async def export_traces(repo: Repository):
    directory = Path(os.getenv("TRACE_DIR", "data/runtime/traces"))
    directory.mkdir(parents=True, exist_ok=True)
    cursor = 0
    while True:
        with repo.engine.connect() as conn:
            recent = [
                dict(row)
                for row in conn.execute(select(db.events).where(db.events.c.seq > cursor)).mappings()
            ]
        changed = {row["run_id"] for row in recent if re.fullmatch(r"run_[0-9a-f]{20}", row["run_id"])}
        for run_id in changed:
            records = sorted(repo.many(db.events, run_id=run_id), key=lambda row: row["seq"])
            target = directory / (run_id + ".jsonl")
            temporary = directory / (run_id + "." + secrets.token_hex(6) + ".tmp")
            temporary.write_text(
                "\n".join(json.dumps(row["data"]) for row in records) + "\n", encoding="utf-8"
            )
            temporary.replace(target)
        if recent:
            cursor = max(row["seq"] for row in recent)
        await asyncio.sleep(5)
