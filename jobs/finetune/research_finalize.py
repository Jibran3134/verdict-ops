"""Tighten noisy Q&A queries before using the research corpus in scoring examples."""

import asyncio
import hashlib
import json
from datetime import datetime, timezone
from urllib.parse import urlencode

from app.db import Repository
from app.tools import fetch
from jobs.finetune.pilot import ROOT, source_record, write_json, write_jsonl
from jobs.finetune.research import person_key

QUERIES = {
    "posthog": ("analytics", "event"), "helicone": ("openai", "usage"),
    "firecrawl": ("python", "html to markdown"), "continue": ("code completion", "completion"),
    "reflex": ("python", "reactive"), "growthbook": ("feature flag", "feature flag"),
    "langfuse": ("langchain", "trace"), "wasp": ("javascript", "authentication"),
}


async def main():
    source, output = ROOT / "data/snapshots/yc-research-v2", ROOT / "data/snapshots/yc-research-v3"
    if output.exists():
        raise ValueError("Preserve existing corpus")
    families = json.loads((source / "families.json").read_text(encoding="utf-8"))
    cards = {r["id"]: r for r in map(json.loads, (source / "sources.jsonl").read_text(encoding="utf-8").splitlines())}
    repo = Repository("sqlite:///" + str(ROOT / "data/runtime/full-corpus-cache.sqlite"))
    corrections = []
    try:
        for family in families:
            if family["id"] not in QUERIES:
                continue
            query, title = QUERIES[family["id"]]
            url = "https://api.stackexchange.com/2.3/search/advanced?" + urlencode({
                "site": "stackoverflow", "q": query, "title": title, "sort": "relevance",
                "filter": "withbody", "pagesize": 6,
            })
            data = (await fetch(repo, url))["data"]
            if data.get("backoff"):
                await asyncio.sleep(min(60, data["backoff"]))
            ids = []
            for item in data.get("items", []):
                # Definition-only questions are context, not strong problem reports.
                if item["title"].lower().startswith(("what is ", "what are ")):
                    continue
                card = source_record(
                    "stackexchange", item["title"], item["title"] + "\n" + item.get("body", ""),
                    item["link"], url, person_key("stackexchange", item.get("owner", {}).get("user_id"), item["question_id"]),
                    "question", datetime.now(timezone.utc).isoformat(),
                    published_at=datetime.fromtimestamp(item["creation_date"], timezone.utc).isoformat(),
                    answered=item.get("is_answered"), accepted_answer=bool(item.get("accepted_answer_id")),
                    license=item.get("content_license", "unspecified"),
                    attribution=item.get("owner", {}).get("display_name", "See original post"),
                )
                card["text"] = card["text"][:450]
                card["text_sha256"] = hashlib.sha256(card["text"].encode()).hexdigest()
                cards[card["id"]] = card
                ids.append(card["id"])
            if ids:
                corrections.append({"family": family["id"], "old_ids": family["question_ids"], "new_ids": ids, "query_url": url})
                family["question_ids"] = ids
            family["source_ids"] = list(dict.fromkeys([family["yc_id"], family["repo_id"], *family["competitor_ids"],
                *family["issue_ids"], *family["question_ids"], *family["response_ids"], *family["trend_ids"]]))
            print(json.dumps({"family": family["id"], "questions": [cards[i]["name"] for i in family["question_ids"]]}), flush=True)
        output.mkdir(parents=True)
        used = {i for f in families for i in f["source_ids"]}
        for identifier in used:
            cards[identifier]["text_sha256"] = hashlib.sha256(cards[identifier]["text"].encode()).hexdigest()
        write_jsonl(output / "sources.jsonl", [cards[i] for i in sorted(used)])
        write_json(output / "families.json", families)
        write_json(output / "curation.json", {"corrections": corrections, "origin": source.as_posix(),
                                              "note": "Targeted public queries and definition/noise removal; no human review claimed"})
    finally:
        repo.engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
