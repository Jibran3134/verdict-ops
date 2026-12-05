"""Replace noisy repository search hits with explicitly inspected comparison candidates."""

import asyncio
import json
import os
import subprocess
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx

from app.db import Repository
from app.tools import fetch
from jobs.finetune.pilot import ROOT, source_record, write_json, write_jsonl


async def main():
    source = ROOT / "data/snapshots/yc-research-v1"
    output = ROOT / "data/snapshots/yc-research-v2"
    if output.exists():
        raise ValueError("Preserve prior research")
    families = json.loads((source / "families.json").read_text(encoding="utf-8"))
    cards = {r["id"]: r for r in map(json.loads, (source / "sources.jsonl").read_text(encoding="utf-8").splitlines())}
    by_project = {r["name"].lower(): r["id"] for r in cards.values() if r["source"] == "github" and r["kind"] == "product"}
    peers = json.loads((ROOT / "jobs/finetune/research_peers.json").read_text(encoding="utf-8"))
    repo = Repository("sqlite:///" + str(ROOT / "data/runtime/full-corpus-cache.sqlite"))
    auth = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True)
    os.environ["GITHUB_TOKEN"] = auth.stdout.strip()
    requests = []
    try:
        for family in families:
            selected = []
            for project in peers[family["id"]]:
                if project.lower() not in by_project:
                    url = "https://api.github.com/repos/" + project
                    try:
                        item = (await fetch(repo, url))["data"]
                    except httpx.HTTPStatusError as exc:
                        target = exc.response.headers.get("Location", "")
                        if exc.response.status_code not in (301, 302) or urlsplit(target).hostname != "api.github.com" or urlsplit(target).scheme != "https":
                            raise
                        requests.append(url)
                        url = target
                        item = (await fetch(repo, url))["data"]
                    requests.append(url)
                    record = source_record(
                        "github", item["full_name"], item["full_name"] + ": " + (item.get("description") or "")
                        + "\nTopics: " + ", ".join(item.get("topics", [])), item["html_url"], url,
                        "github-project:" + item["full_name"].lower(), "product",
                        datetime.now(timezone.utc).isoformat(),
                        license=(item.get("license") or {}).get("spdx_id", "unspecified"),
                        stars=item.get("stargazers_count"), archived=item.get("archived"),
                    )
                    record["text"] = record["text"][:450]
                    cards[record["id"]] = record
                    by_project[project.lower()] = record["id"]
                selected.append(by_project[project.lower()])
            family["competitor_ids"] = selected
            family["comparison_note"] = "AI-selected related products; direct/adjacent fit and market completeness require human review"
            family["source_ids"] = list(dict.fromkeys([
                family["yc_id"], family["repo_id"], *selected, *family["issue_ids"],
                *family["question_ids"], *family["response_ids"], *family["trend_ids"],
            ]))
            print(json.dumps({"family": family["id"], "comparison_candidates": len(selected)}), flush=True)
        used = {identifier for f in families for identifier in f["source_ids"]}
        output.mkdir(parents=True)
        write_jsonl(output / "sources.jsonl", [cards[k] for k in sorted(used)])
        write_json(output / "families.json", families)
        write_json(output / "curation.json", {"requests": requests, "origin": source.as_posix(),
                                              "note": "Removed irrelevant search hits; no source quotations or reviews invented"})
    finally:
        repo.engine.dispose()
        os.environ.pop("GITHUB_TOKEN", None)


if __name__ == "__main__":
    asyncio.run(main())
