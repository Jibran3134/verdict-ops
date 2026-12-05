import asyncio
from urllib.parse import parse_qs, urlsplit

from app import db, orchestrator, retrieval
from app.schemas import IdeaInput, Profile
from jobs import ingest


def add_card(repo, index, kind="product"):
    repo.upsert_card({
        "name": f"Cooking {index}", "text": f"Cooking ingredient substitutions and recipe planning. {kind} {index}",
        "url": f"https://example.org/{kind}/{index}", "source": "fixture",
        "independent_key": f"{kind}:{index}", "kind": kind,
    })


def start(repo, **kwargs):
    return orchestrator.make_run(
        repo, "fixture-user", "discover",
        IdeaInput(title="Discover", description="Find cooking opportunities", niche="Cooking", **kwargs),
        Profile(), 1,
    )["run_id"]


def test_question_retrieval_prevents_product_crowding(repo):
    for i in range(20):
        add_card(repo, i)
    add_card(repo, 30, "question")
    assert all(e["kind"] == "product" for e in retrieval.search(repo, "cooking", limit=12)["evidence"])
    run_id = start(repo)
    asyncio.run(orchestrator.execute(repo, run_id))
    result = repo.one(db.runs, id=run_id)
    assert result["status"] == "completed"
    assert len(result["result"]["ideas"]) == 1
    assert result["result"]["collection"] is None


def test_uncovered_discovery_collects_questions_and_respects_budget(repo, monkeypatch):
    add_card(repo, 1)
    original = orchestrator.call
    fetched = []

    async def recorded(repo, role, path, payload):
        if role == "scouts":
            assert payload["query"] == "Cooking" and payload["sources"] == ["stackexchange"]
            repo.reserve(payload["run_id"], pages=1)
            fetched.append(payload)
            add_card(repo, 2, "question")
            return {"sources": [{"source": "stackexchange", "added": 1, "errors": []}]}
        return await original(repo, role, path, payload)

    monkeypatch.setattr(orchestrator, "call", recorded)
    run_id = start(repo, max_pages=0)
    asyncio.run(orchestrator.execute(repo, run_id))
    row = repo.one(db.runs, id=run_id)
    assert row["status"] == "waiting_approval" and not fetched
    row["data"]["limits"]["pages"] = 1
    repo.change(db.runs, {"id": run_id}, data=row["data"], status="queued")
    asyncio.run(orchestrator.execute(repo, run_id))
    row = repo.one(db.runs, id=run_id)
    assert row["status"] == "completed" and len(fetched) == 1
    assert len(row["result"]["ideas"]) == 1 and row["pages"] == 1


def test_no_public_questions_returns_explicit_empty_reason(repo, monkeypatch):
    original = orchestrator.call

    async def recorded(repo, role, path, payload):
        if role == "scouts":
            return {"sources": [{"source": "stackexchange", "added": 0, "errors": []}]}
        return await original(repo, role, path, payload)

    monkeypatch.setattr(orchestrator, "call", recorded)
    run_id = start(repo)
    asyncio.run(orchestrator.execute(repo, run_id))
    result = repo.one(db.runs, id=run_id)["result"]
    assert result["ideas"] == [] and "No relevant question" in result["empty_reason"]


def test_cooking_search_uses_relevant_community_and_preserves_attribution(repo, monkeypatch):
    fetched = []

    async def recorded(repo, role, path, payload):
        if role == "ingestion":
            return {"added": repo.upsert_card(payload)}
        fetched.append(payload["url"])
        return {"data": {"items": [{
            "title": "Cooking ingredient substitutions", "body": "<p>How can I substitute ingredients?</p>",
            "question_id": 42, "link": "https://cooking.stackexchange.com/questions/42/example",
            "content_license": "CC BY-SA 4.0", "creation_date": 1700000000,
        }], "has_more": False}}

    monkeypatch.setattr(ingest, "call", recorded)
    result = asyncio.run(ingest.ingest(repo, "stackexchange", 12, query="Cooking"))
    assert result["added"] == 1 and result["errors"] == []
    url = urlsplit(fetched[0])
    assert url.path == "/2.3/search/advanced"
    assert parse_qs(url.query)["site"] == ["cooking"]
    assert parse_qs(url.query)["q"] == ["Cooking"]
    card = repo.many(db.cards)[0]["data"]
    assert card["independent_key"] == "cooking:42" and card["kind"] == "question"
    assert "CC BY-SA 4.0" in card["text"] and "Source: cooking" in card["text"]
