import asyncio

from fastapi.testclient import TestClient

from app import db
from app.main import create_app
from app.orchestrator import execute
from jobs import ingest


async def _no_sleep():
    pass


def test_three_sources_are_idempotent_and_report_drift(repo, monkeypatch):
    async def recorded(repo, role, path, payload):
        if role == "ingestion":
            return {"added": repo.upsert_card(payload)}
        url = payload["url"]
        if "showstories" in url:
            return {"data": [42]}
        if "/item/42" in url:
            return {
                "data": {
                    "title": "Show HN: Python debugger",
                    "text": "Inspect Python debugging traces.",
                    "url": "https://example.org/debug",
                    "time": 1700000000,
                }
            }
        if "github" in url:
            return {
                "data": {
                    "items": [
                        {
                            "full_name": "example/debugger",
                            "description": "A Python tracing tool",
                            "topics": ["python"],
                            "html_url": "https://github.com/example/debugger",
                            "created_at": "2026-01-01",
                        }
                    ]
                }
            }
        return {
            "data": {
                "items": [
                    {
                        "title": "How to inspect Python exceptions?",
                        "body": "<p>How can I inspect a Python traceback?</p>",
                        "question_id": 42,
                        "link": "https://stackoverflow.com/questions/42/test",
                        "creation_date": 1700000000,
                    }
                ],
                "has_more": False,
            }
        }

    monkeypatch.setattr(ingest, "call", recorded)
    monkeypatch.setattr(ingest.asyncio, "sleep", lambda _: _no_sleep())
    for source in ("hackernews", "github", "stackexchange"):
        first = asyncio.run(ingest.ingest(repo, source, 1))
        assert first["added"] == 1 and not first["errors"]
        second = asyncio.run(ingest.ingest(repo, source, 1))
        assert second["added"] == 0 and not second["errors"]
    assert len(repo.many(db.cards)) == 3
    assert len(repo.many(db.reports, kind="drift")) == 6


def test_deep_search_waits_before_page_budget_is_exceeded(repo, monkeypatch):
    from app import orchestrator

    original = orchestrator.call

    async def recorded(repo, role, path, body):
        if role == "scouts":
            repo.reserve(body["run_id"], pages=1)
            return {"sources": []}
        return await original(repo, role, path, body)

    monkeypatch.setattr(orchestrator, "call", recorded)
    with TestClient(create_app(repo, start_worker=False)) as client:
        client.post(
            "/api/auth/register", json={"email": "deep@example.com", "password": "secure-test-pass123"}
        )
        run_id = client.post(
            "/api/validate",
            json={
                "title": "Python helper",
                "description": "Help students inspect Python exceptions.",
                "estimated_hours": 20,
                "deep_search": True,
                "max_pages": 0,
            },
        ).json()["run_id"]
        asyncio.run(execute(repo, run_id))
        row = repo.one(db.runs, id=run_id)
        assert row["status"] == "waiting_approval" and row["pages"] == 0
        client.post(f"/api/runs/{run_id}/approve", json={"approved": True})
        asyncio.run(execute(repo, run_id))
        assert client.get("/api/runs/" + run_id).json()["status"] == "completed"
