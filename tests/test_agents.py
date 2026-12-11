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
    repo.upsert_card(
        {
            "name": "A Python traceback dashboard",
            "text": "A hosted dashboard that groups Python tracebacks and reports exceptions for software teams.",
            "url": "https://github.com/example/traceback-dashboard",
            "source": "github",
            "independent_key": "github:example/traceback-dashboard",
            "kind": "product",
        }
    )
    repo.upsert_card(
        {
            "name": "Python exception aggregation",
            "text": "A hosted product aggregates Python traceback events and displays application errors for teams.",
            "url": "https://news.ycombinator.com/item?id=123456",
            "source": "hackernews",
            "independent_key": "exception-monitor.example",
            "kind": "product",
        }
    )
    repo.upsert_card(
        {
            "name": "A Python traceback question",
            "text": "A developer cannot diagnose a Python traceback and asks how to find the error in a stack trace.",
            "url": "https://stackoverflow.com/questions/123456/python-traceback-test",
            "source": "stackexchange",
            "independent_key": "stackoverflow:123456",
            "kind": "question",
        }
    )
    from app.retrieval import search

    evidence = [
        *search(repo, "python traceback", kind="question")["evidence"],
        *search(repo, "python traceback", kind="product")["evidence"],
    ]
    return {
        "run_id": "agent-test",
        "group": "demand",
        "idea": IdeaInput(
            title="Trace inspector", description="Inspect Python tracebacks for students.", estimated_hours=10
        ).model_dump(),
        "profile": Profile().model_dump(),
        "evidence": evidence,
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


def test_validate_scores_serializes_local_groups_without_self_contention(repo, monkeypatch):
    payload = run_payload(repo)
    monkeypatch.setenv("MODEL_MODE", "local")
    in_flight = 0
    max_in_flight = 0

    async def sequential_scorer(repo, role, path, body):
        nonlocal in_flight, max_in_flight
        in_flight += 1
        max_in_flight = max(max_in_flight, in_flight)
        await asyncio.sleep(0.01)
        in_flight -= 1
        return {
            "scores": [
                {
                    "dimension": d.value,
                    "score": 3,
                    "confidence": 0.7,
                    "evidence_ids": [payload["evidence"][0]["evidence_id"]],
                    "reason": "Recorded local score",
                }
                for d in agents.GROUPS[body["group"]]
            ],
            "risk_assessed": body["group"] == "risk",
            "duplicate_assessed": body["group"] == "competition",
        }

    monkeypatch.setattr(agents, "call", sequential_scorer)
    result = asyncio.run(agents.validate_scores(repo, payload))
    assert max_in_flight == 1
    assert len(result["scores"]) == 6


def test_hosted_missing_evidence_retry_receives_citation_feedback(repo, monkeypatch):
    payload = run_payload(repo)
    monkeypatch.setenv("MODEL_MODE", "hosted")
    prompts = []

    async def recorded(repo, role, path, body):
        prompts.append(body["messages"])
        if len(prompts) == 1:
            return {
                "text": json.dumps(
                    {
                        "dimension": "demand_pain",
                        "score": 4,
                        "confidence": 0.9,
                        "evidence_ids": [],
                        "features": {},
                        "reason": "Unsupported missing citation",
                        "rubric_version": "v1",
                        "model": "fixture",
                    }
                ),
                "model": "fixture",
            }
        return {
            "text": json.dumps(
                {
                    "dimension": "demand_pain",
                    "score": 4,
                    "confidence": 0.9,
                    "evidence_ids": [payload["evidence"][0]["evidence_id"]],
                    "features": {},
                    "reason": "Supported with citation",
                    "rubric_version": "v1",
                    "model": "fixture",
                }
            ),
            "model": "fixture",
        }

    monkeypatch.setattr(agents, "call", recorded)
    result = asyncio.run(agents.score_group(repo, payload))
    assert len(prompts) == 2
    assert "cite at least one supplied evidence_id" in prompts[0][0]["content"].lower()
    assert "cite at least one supplied evidence_id" in prompts[1][-1]["content"].lower()
    assert result["scores"][0]["score"] == 4
