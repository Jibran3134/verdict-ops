"""Scheduled/on-demand M4+M6i. Public metadata only; owner/account data is discarded."""

import argparse
import asyncio
import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

from app.agents import call
from app.db import BudgetExceeded, Repository, cards, reports, uid, now
from app.schemas import CardInput


def plain(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", text or "")).strip()


def date(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat() if timestamp else None


def tags(text):
    groups = {
        "developer-tools": ["code", "developer", "git", "program", "debug", "api", "python"],
        "education": ["learn", "student", "teach", "course", "education"],
        "productivity": ["task", "note", "schedule", "workflow", "productivity"],
        "ai-tools": ["llm", "model", "agent", "ai ", "machine learning"],
        "data-tools": ["data", "database", "sql", "analytics"],
    }
    lower = text.lower()
    return [name for name, keys in groups.items() if any(key in lower for key in keys)] or ["general"]


def question_site(query: str) -> str:
    """Route known non-programming interests to the appropriate public Q&A community."""
    terms = set(re.findall(r"[a-z]+", query.lower()))
    for site, topics in {
        "cooking": {"cooking", "recipe", "recipes", "food", "baking", "kitchen"},
        "fitness": {"fitness", "workout", "exercise"},
        "gardening": {"gardening", "garden", "plants"},
        "travel": {"travel", "tourism"},
        "photo": {"photography", "camera"},
    }.items():
        if terms & topics:
            return site
    return "stackoverflow"


async def ingest(
    repo: Repository, source: str, limit: int = 100, run_id: str | None = None, query: str | None = None
) -> dict:
    added, examined, errors = 0, 0, []

    async def get(url):
        response = await call(repo, "tools", "/fetch", {"url": url, "run_id": run_id, "fresh": bool(run_id)})
        return response["data"]

    async def store(card):
        nonlocal added, examined
        checked = CardInput.model_validate(card).model_dump(mode="json")
        result = await call(repo, "ingestion", "/ingest", checked)
        added += result["added"]
        examined += 1

    try:
        if source == "hackernews":
            ids = await get("https://hacker-news.firebaseio.com/v0/showstories.json")
            for item_id in ids[:limit]:
                try:
                    item = await get(f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json")
                    if not item or item.get("deleted") or item.get("dead"):
                        continue
                    title, body = item.get("title", ""), plain(item.get("text", ""))
                    linked = item.get("url", "")
                    text = title + "\n" + (body or f"Public Show HN submission. Linked product: {linked}")
                    # Same product across platforms gets the same independence key.
                    independent = (
                        re.sub(r"^https?://(?:www\.)?", "", linked).split("/")[0]
                        if linked
                        else f"hn:{item_id}"
                    )
                    await store(
                        dict(
                            name=title,
                            text=text,
                            source=source,
                            url=f"https://news.ycombinator.com/item?id={item_id}",
                            independent_key=independent,
                            niche_tags=tags(text),
                            published_at=date(item.get("time")),
                            kind="product",
                        )
                    )
                except BudgetExceeded:
                    raise
                except Exception as exc:
                    errors.append(str(exc)[:200])
        elif source == "github":
            for page in range(1, min(10, (limit + 99) // 100) + 1):
                params = urlencode(
                    {"q": "stars:>100 archived:false", "sort": "updated", "per_page": 100, "page": page}
                )
                result = await get("https://api.github.com/search/repositories?" + params)
                for item in result.get("items", []):
                    if examined >= limit:
                        break
                    text = (
                        item["full_name"]
                        + ": "
                        + (item.get("description") or "Public open-source repository.")
                    )
                    topics = item.get("topics", [])
                    text += "\nTopics: " + ", ".join(topics)
                    await store(
                        dict(
                            name=item["full_name"],
                            text=text,
                            source=source,
                            url=item["html_url"],
                            independent_key="github:" + item["full_name"].lower(),
                            niche_tags=tags(text),
                            published_at=item.get("created_at"),
                            kind="product",
                        )
                    )
                if not result.get("items"):
                    break
                await asyncio.sleep(2)
        elif source == "stackexchange":
            site = question_site(query) if query else "stackoverflow"
            for page in range(1, (limit + 99) // 100 + 1):
                params = urlencode(
                    {
                        "site": site,
                        "order": "desc",
                        "sort": "relevance" if query else "votes",
                        "pagesize": min(100, limit),
                        "page": page,
                        "filter": "withbody",
                        **({"q": query} if query else {"tagged": "python"}),
                    }
                )
                endpoint = "search/advanced" if query else "questions"
                result = await get("https://api.stackexchange.com/2.3/" + endpoint + "?" + params)
                if result.get("backoff"):
                    await asyncio.sleep(min(60, result["backoff"]))
                for item in result.get("items", []):
                    if examined >= limit:
                        break
                    text = plain(item["title"] + "\n" + item.get("body", ""))[:12000]
                    # Public Q&A excerpts retain source attribution and license notice.
                    text += f"\nSource: {site}. License: " + item.get("content_license", "CC BY-SA")
                    await store(
                        dict(
                            name=plain(item["title"]),
                            text=text,
                            source=source,
                            url=item["link"],
                            independent_key=site + ":" + str(item["question_id"]),
                            niche_tags=tags(text) + ([query.lower()] if query else []),
                            published_at=date(item.get("creation_date")),
                            kind="question",
                        )
                    )
                if not result.get("has_more") or result.get("quota_remaining", 1) <= 0:
                    break
        else:
            raise ValueError("Supported sources: hackernews, github, stackexchange")
    except BudgetExceeded:
        raise
    except Exception as exc:
        errors.append(f"{type(exc).__name__}: {str(exc)[:250]}")
    from jobs.evaluate import drift_report

    previous = sorted(repo.many(reports, kind="drift"), key=lambda row: row["created_at"])
    report = drift_report(repo, previous[-1]["data"] if previous else None)
    repo.add(reports, id=uid("report"), kind="drift", data=report, created_at=now())
    return {"source": source, "added": added, "examined": examined, "errors": errors[:10], "drift": report}


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=["hackernews", "github", "stackexchange", "all"], default="all")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--snapshot", default="data/runtime/cards.snapshot.json")
    args = parser.parse_args()
    repo = Repository()
    repo.migrate()
    sources = ["hackernews", "github", "stackexchange"] if args.source == "all" else [args.source]
    for source in sources:
        result = await ingest(repo, source, max(1, min(1000, args.limit)))
        print(json.dumps(result), flush=True)
    await call(repo, "kb", "/index", {})
    Path(args.snapshot).parent.mkdir(parents=True, exist_ok=True)
    Path(args.snapshot).write_text(
        json.dumps([r["data"] for r in repo.many(cards)], indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    asyncio.run(main())
