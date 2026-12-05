import asyncio
import json

import httpx
import pytest

from app import agents, db
from app.schemas import IdeaInput, Profile


def run_payload(repo):
    repo.add(
        db.runs,
        id="agent-test",
        user_id="u",
        steps=0,
        tokens=0,
        pages=0,
        cost=0,
        reserved=0,
        data={"limits": {"cost": 1, "steps": 50, "tokens": 100000, "pages": 10}},
    )
    repo.upsert_card(
        {
            "name": "A Python tool",
            "text": "Inspect Python tracebacks for debugging errors.",
            "url": "https://example.org/tool",
            "source": "fixture",
            "independent_key": "tool",
        }
    )
    from app.retrieval import search

    return {
        "run_id": "agent-test",
        "group": "demand",
        "idea": IdeaInput(
            title="Trace inspector", description="Inspect Python tracebacks for students.", estimated_hours=10
        ).model_dump(),
        "profile": Profile().model_dump(),
        "evidence": search(repo, "python")["evidence"],
    }


def test_invalid_json_retries_then_abstains(repo, monkeypatch):
    payload = run_payload(repo)
    monkeypatch.setenv("MODEL_MODE", "hosted")
    count = 0

    async def invalid(*args, **kwargs):
        nonlocal count
        count += 1
        return {"text": "NOT JSON", "model": "recorded-fixture"}

    monkeypatch.setattr(agents, "call", invalid)
    result = asyncio.run(agents.score_group(repo, payload))
    assert count == 2
    assert result["scores"][0]["score"] is None


@pytest.mark.parametrize("response", ["[]", "null", '"plain text"'])
def test_non_object_json_retries_and_abstains(repo, monkeypatch, response):
    payload = run_payload(repo)
    monkeypatch.setenv("MODEL_MODE", "hosted")
    calls = []

    async def recorded(*args, **kwargs):
        calls.append(1)
        return {"text": response, "model": "fixture"}

    monkeypatch.setattr(agents, "call", recorded)
    assert asyncio.run(agents.score_group(repo, payload))["scores"][0]["score"] is None
    assert len(calls) == 2


def test_tool_timeout_falls_back_without_invented_score(repo, monkeypatch):
    payload = run_payload(repo)
    monkeypatch.setenv("MODEL_MODE", "local")
    modes = []

    async def timeout(repo, role, path, body):
        modes.append(body["mode"])
        raise httpx.ReadTimeout("recorded timeout")

    monkeypatch.setattr(agents, "call", timeout)
    result = asyncio.run(agents.score_group(repo, payload))
    assert modes == ["local", "local", "hosted", "hosted"]
    assert result["scores"][0]["score"] is None


def test_unknown_citation_rejected(repo, monkeypatch):
    payload = run_payload(repo)
    monkeypatch.setenv("MODEL_MODE", "hosted")

    async def invalid(*args, **kwargs):
        return {
            "text": json.dumps(
                {
                    "scores": [
                        {
                            "dimension": "demand_pain",
                            "score": 4,
                            "confidence": 0.9,
                            "evidence_ids": ["invented#c0"],
                            "reason": "Unsupported",
                        }
                    ]
                }
            ),
            "model": "fixture",
        }

    monkeypatch.setattr(agents, "call", invalid)
    assert asyncio.run(agents.score_group(repo, payload))["scores"][0]["score"] is None


def test_recorded_response_is_accepted(repo, monkeypatch):
    payload = run_payload(repo)
    monkeypatch.setenv("MODEL_MODE", "hosted")

    async def recorded(*args, **kwargs):
        return {
            "text": json.dumps(
                {
                    "scores": [
                        {
                            "dimension": "demand_pain",
                            "score": 3,
                            "confidence": 0.7,
                            "evidence_ids": [payload["evidence"][0]["evidence_id"]],
                            "reason": "Recorded rubric assessment",
                        }
                    ]
                }
            ),
            "model": "fixture",
        }

    monkeypatch.setattr(agents, "call", recorded)
    assert asyncio.run(agents.score_group(repo, payload))["scores"][0]["score"] == 3
