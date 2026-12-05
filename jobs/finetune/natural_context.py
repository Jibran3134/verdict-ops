"""Fetch real comparison candidates through M5 for source-specific draft labels."""

import argparse
import asyncio
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from app.db import Repository
from app.tools import fetch
from jobs.finetune.pilot import ROOT, source_record, write_json, write_jsonl


async def collect(output):
    if output.exists():
        raise ValueError("Preserve existing comparison context")
    repo = Repository("sqlite:///" + str(ROOT / "data/runtime/natural-comparison-cache.sqlite"))
    repo.migrate()
    prior = os.environ.get("GITHUB_TOKEN")
    os.environ["GITHUB_TOKEN"] = subprocess.run(["gh", "auth", "token"], check=True, capture_output=True, text=True).stdout.strip()
    checkpoint = ROOT / "data/runtime/natural-comparison-checkpoint.json"
    state = json.loads(checkpoint.read_text(encoding="utf-8")) if checkpoint.exists() else {"cards": {}, "families": {}, "errors": []}
    try:
        for family, projects in json.loads(Path(__file__).with_name("natural_peers.json").read_text(encoding="utf-8"))["families"].items():
            if family in state["families"]:
                continue
            selected = []
            for project in projects:
                url = "https://api.github.com/repos/" + project
                try:
                    try:
                        response = await fetch(repo, url)
                    except httpx.HTTPStatusError as exc:
                        target = exc.response.headers.get("location", "")
                        if exc.response.status_code not in (301, 302) or urlsplit(target).hostname != "api.github.com" or not target.startswith("https://"):
                            raise
                        response = await fetch(repo, target)
                    item = response["data"]
                    card = source_record("github", item["full_name"], item["full_name"] + ": " + (item.get("description") or "")
                                         + "\nTopics: " + ", ".join(item.get("topics", [])), item["html_url"], url,
                                         "github-project:" + item["full_name"].lower(), "product",
                                         datetime.now(timezone.utc).isoformat(), license=(item.get("license") or {}).get("spdx_id", "unspecified"),
                                         archived=item.get("archived"), candidate_only=True)
                    card["text"] = card["text"][:450]
                    card["text_sha256"] = hashlib.sha256(card["text"].encode()).hexdigest()
                    state["cards"][card["id"]] = card
                    selected.append(card["id"])
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code != 404:
                        raise
                    state["errors"].append({"project": project, "status": 404})
            state["families"][family] = selected
            tmp = checkpoint.with_suffix(".tmp")
            write_json(tmp, state)
            tmp.replace(checkpoint)
            print(json.dumps({"family": family, "comparison_candidates": len(selected)}), flush=True)
        output.mkdir(parents=True)
        write_jsonl(output / "sources.jsonl", list(state["cards"].values()))
        write_json(output / "families.json", state["families"])
        write_json(output / "errors.json", state["errors"])
        write_json(output / "manifest.json", {"files": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir()) if p.is_file()}})
    finally:
        repo.engine.dispose()
        if prior is None:
            os.environ.pop("GITHUB_TOKEN", None)
        else:
            os.environ["GITHUB_TOKEN"] = prior


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data/snapshots/natural-scoring-context-v4")
    asyncio.run(collect(parser.parse_args().output))


if __name__ == "__main__":
    main()
