from pathlib import Path
import asyncio
import time

import pytest
import httpx
from protego import Protego

from app import tools, db
from app.tools import USER_AGENT


@pytest.mark.parametrize(
    "path,allowed",
    [
        ("/v0/showstories.json", True),
        ("/v0/item/42.json?print=pretty", True),
        ("/v0/item/42.html", False),
        ("/private", False),
    ],
)
def test_official_api_wildcards_and_end_anchors(path, allowed):
    rules = (Path(__file__).parent / "fixtures/firebase-robots.txt").read_text()
    assert Protego.parse(rules).can_fetch("https://hacker-news.firebaseio.com" + path, USER_AGENT) == allowed


def test_explicit_refresh_fetches_once_per_budgeted_run(repo, monkeypatch):
    url = "https://api.github.com/test-refresh"
    monkeypatch.setattr(
        tools, "_robots", {"api.github.com": (time.time(), Protego.parse("User-agent: *\nAllow: /"))}
    )
    monkeypatch.setattr(tools, "_locks", {})
    monkeypatch.setattr(tools, "_last", {})
    outbound = []

    async def recorded(method, url, **kwargs):
        outbound.append(url)
        return httpx.Response(200, json={"generation": len(outbound)}, request=httpx.Request(method, url))

    async def no_sleep(seconds):
        pass

    monkeypatch.setattr(tools, "client_request", recorded)
    monkeypatch.setattr(tools.asyncio, "sleep", no_sleep)
    for run_id in ("refresh-one", "refresh-two"):
        repo.add(
            db.runs,
            id=run_id,
            user_id="fixture",
            steps=0,
            tokens=0,
            pages=0,
            cost=0,
            reserved=0,
            data={"limits": {"steps": 10, "tokens": 1000, "pages": 5, "cost": 1}},
        )

    async def exercise():
        first = await tools.fetch(repo, url, "refresh-one", fresh=True)
        repeated = await tools.fetch(repo, url, "refresh-one", fresh=True)
        second = await tools.fetch(repo, url, "refresh-two", fresh=True)
        return first, repeated, second

    first, repeated, second = asyncio.run(exercise())
    assert first["data"] == repeated["data"] == {"generation": 1}
    assert second["data"] == {"generation": 2}
    assert len(outbound) == 2
    assert repo.one(db.runs, id="refresh-one")["pages"] == 1
