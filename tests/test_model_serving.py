import asyncio
import json

import pytest
import httpx
from fastapi import HTTPException

from app import agents, db, tools
from jobs.finetune import merge, serve
from tests.test_agents import run_payload


def answer(evidence_id="source#c0", **changes):
    return {"dimension": "demand_pain", "score": 3, "confidence": 0.7,
            "evidence_ids": [evidence_id], "features": {}, "reason": "Fixture evidence assessment",
            "rubric_version": "v1", "model": "fixture", **changes}


def test_busy_runtime_fails_fast_and_releases_after_generation_error(monkeypatch):
    payload = serve.Completion(model="fixture", messages=[])
    serve.generation_lock.acquire()
    try:
        with pytest.raises(HTTPException) as error:
            serve.completion(payload)
        assert error.value.status_code == 503
    finally:
        serve.generation_lock.release()

    def broken(payload):
        raise RuntimeError("fixture generation error")

    monkeypatch.setattr(serve, "generate_completion", broken)
    with pytest.raises(RuntimeError):
        serve.completion(payload)
    assert serve.generation_lock.acquire(blocking=False)
    serve.generation_lock.release()


@pytest.mark.parametrize("changes", [
    {"score": 6}, {"dimension": "risk"}, {"evidence_ids": ["invented#c0"]},
    {"score": None, "confidence": 0.7, "evidence_ids": []},
    {"score": None, "confidence": 0, "evidence_ids": ["source#c0"]},
    {"verdict": "GO"},
])
def test_score_endpoint_rejects_invalid_model_outputs(monkeypatch, changes):
    monkeypatch.setattr(serve, "completion", lambda payload: {
        "choices": [{"message": {"content": json.dumps(answer(**changes))}}], "usage": {}})
    with pytest.raises(HTTPException) as error:
        serve.score(serve.ScoreRequest(model="fixture", messages=[], dimension="demand_pain",
                                      evidence_ids=["source#c0"]))
    assert error.value.status_code == 502


def test_score_endpoint_accepts_supported_score_and_clean_abstention(monkeypatch):
    for result in [answer(), answer(score=None, confidence=0, evidence_ids=[])]:
        monkeypatch.setattr(serve, "completion", lambda payload: {
            "choices": [{"message": {"content": json.dumps(result)}}], "usage": {"prompt_tokens": 3}})
        assert serve.score(serve.ScoreRequest(model="fixture", messages=[], dimension="demand_pain",
                           evidence_ids=["source#c0"]))["score"]["score"] == result["score"]


@pytest.mark.parametrize("local_failure", ["malformed_abstention", "busy"])
def test_invalid_local_abstention_retries_then_uses_hosted(repo, monkeypatch, local_failure):
    payload = run_payload(repo)
    monkeypatch.setenv("MODEL_MODE", "local")
    modes = []
    prompts = []

    async def recorded(repo, role, path, body):
        modes.append(body["mode"])
        prompts.append(body["messages"])
        result = answer(payload["evidence"][0]["evidence_id"])
        if body["mode"] == "local":
            if local_failure == "busy":
                request = httpx.Request("POST", "http://model-runtime:8080/v1/chat/completions")
                raise httpx.HTTPStatusError("busy", request=request,
                                            response=httpx.Response(503, request=request))
            result.update(score=None, confidence=0.7, evidence_ids=[])
        return {"text": json.dumps(result), "model": body["mode"]}

    monkeypatch.setattr(agents, "call", recorded)
    result = asyncio.run(agents.score_group(repo, payload))
    assert modes == ["local", "local", "hosted"]
    assert result["scores"][0]["score"] == 3
    assert result["scores"][0]["model"] == "hosted"
    assert "OUTPUT CONTRACT" not in prompts[0][0]["content"]
    assert "dimension must be exactly 'demand_pain'" in prompts[-1][0]["content"]
    assert prompts[0][1] == prompts[-1][1]


def test_merge_rejects_wrong_weights_and_preserves_existing_output(tmp_path):
    adapter = tmp_path / "adapter"
    adapter.mkdir()
    (adapter / "adapter_config.json").write_text(json.dumps({"base_model_name_or_path": merge.BASE}))
    weights = adapter / "adapter_model.safetensors"
    weights.write_bytes(b"fixture")
    output = tmp_path / "merged"
    with pytest.raises(ValueError, match="SHA256"):
        merge.check_inputs(adapter, output, merge.ADAPTER_SHA256)
    assert merge.check_inputs(adapter, output, merge.sha256(weights)) == merge.sha256(weights)
    output.mkdir()
    with pytest.raises(ValueError, match="preserve"):
        merge.check_inputs(adapter, output, merge.sha256(weights))


def test_groq_fallback_request_uses_recorded_reasoning_settings(repo, monkeypatch):
    payload = run_payload(repo)
    monkeypatch.setenv("HOSTED_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setenv("HOSTED_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setenv("HOSTED_API_KEY", "fixture-not-a-secret")
    requests = []

    async def recorded(method, url, **kwargs):
        requests.append(kwargs)
        return httpx.Response(200, request=httpx.Request(method, url), json={
            "choices": [{"message": {"content": "{}"}}],
            "usage": {"prompt_tokens": 2, "completion_tokens": 3}})

    monkeypatch.setattr(tools, "client_request", recorded)
    result = asyncio.run(tools.model_call(repo, {"run_id": payload["run_id"], "mode": "hosted",
                                               "messages": [{"role": "user", "content": "Fixture"}],
                                               "dimension": "demand_pain"}))
    assert result["model"] == "openai/gpt-oss-20b"
    assert requests[0]["json"]["max_completion_tokens"] == 1500
    assert requests[0]["json"]["reasoning_effort"] == "low"
    assert requests[0]["json"]["response_format"]["json_schema"]["strict"] is True
    assert requests[0]["json"]["response_format"]["json_schema"]["schema"]["properties"]["dimension"]["enum"]
    assert "max_tokens" not in requests[0]["json"]


def test_local_inference_counts_tokens_without_hosted_api_charges(monkeypatch):
    reserved, settled, traces = [], [], []

    class Ledger:
        def reserve(self, run_id, **kwargs):
            reserved.append(kwargs)

        def settle(self, run_id, reservation, actual, **kwargs):
            settled.append(actual)

        def trace(self, *args, **kwargs):
            traces.append(kwargs)

    async def recorded(method, url, **kwargs):
        return httpx.Response(200, request=httpx.Request(method, url), json={
            "choices": [{"message": {"content": "{}"}}],
            "usage": {"prompt_tokens": 902, "completion_tokens": 70}})

    monkeypatch.setattr(tools, "client_request", recorded)
    asyncio.run(tools.model_call(Ledger(), {"run_id": "local-fixture", "mode": "local",
                                         "messages": [{"role": "user", "content": "Fixture"}]}))
    assert reserved[0]["dollars"] == 0
    assert reserved[0]["tokens"] > 0
    assert settled == [0]
    assert traces[0]["cost_usd"] == 0
    assert traces[0]["tokens_in"] == 902 and traces[0]["tokens_out"] == 70


def test_busy_local_admission_refunds_unprocessed_tokens(repo, monkeypatch):
    payload = run_payload(repo)

    async def busy(method, url, **kwargs):
        request = httpx.Request(method, url)
        return httpx.Response(503, request=request)

    monkeypatch.setattr(tools, "client_request", busy)
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(tools.model_call(repo, {"run_id": payload["run_id"], "mode": "local",
                                           "messages": [{"role": "user", "content": "Fixture"}]}))
    row = repo.one(db.runs, id=payload["run_id"])
    assert row["tokens"] == 0 and row["cost"] == 0 and row["reserved"] == 0


def test_provider_failure_trace_redacts_key_and_keeps_unknown_usage(repo, monkeypatch):
    payload = run_payload(repo)
    monkeypatch.setenv("HOSTED_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setenv("HOSTED_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setenv("HOSTED_API_KEY", "fixture-sensitive-key")

    async def rejected(method, url, **kwargs):
        return httpx.Response(400, request=httpx.Request(method, url), json={"error": {
            "code": "json_validate_failed", "message": "fixture-sensitive-key rejected JSON"}})

    monkeypatch.setattr(tools, "client_request", rejected)
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(tools.model_call(repo, {"run_id": payload["run_id"], "mode": "hosted",
                                           "messages": [{"role": "user", "content": "Fixture"}]}))
    event = next(e["data"] for e in repo.many(db.events) if e["data"]["kind"] == "llm_error")
    assert event["status_code"] == 400 and event["provider_code"] == "json_validate_failed"
    assert "fixture-sensitive-key" not in event["message"]
    assert repo.one(db.runs, id=payload["run_id"])["tokens"] > 0


@pytest.mark.parametrize("persistent,delay", [(False,3),(False,36),(True,3)])
def test_hosted_quota_wait_is_bounded_and_rejections_are_not_spend(repo, monkeypatch, persistent, delay):
    payload = run_payload(repo)
    monkeypatch.setenv("HOSTED_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setenv("HOSTED_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setenv("HOSTED_API_KEY", "fixture")
    calls, waits = [], []

    async def provider(method, url, **kwargs):
        calls.append(1)
        request = httpx.Request(method, url)
        if persistent or len(calls) == 1:
            return httpx.Response(429, request=request, headers={"retry-after": str(delay)},
                                  json={"error": {"code": "rate_limit_exceeded"}})
        return httpx.Response(200, request=request, json={"choices": [{"message": {"content": "{}"}}],
                              "usage": {"prompt_tokens": 8, "completion_tokens": 2}})

    async def sleep(delay):
        waits.append(delay)

    monkeypatch.setattr(tools, "client_request", provider)
    monkeypatch.setattr(tools.asyncio, "sleep", sleep)
    command = tools.model_call(repo, {"run_id": payload["run_id"], "mode": "hosted",
                                    "messages": [{"role": "user", "content": "Fixture"}]})
    if persistent:
        with pytest.raises(httpx.HTTPStatusError):
            asyncio.run(command)
    else:
        assert asyncio.run(command)["text"] == "{}"
    assert len(calls) == (3 if persistent else 2)
    assert waits == [delay + 0.5] * (2 if persistent else 1)
    row = repo.one(db.runs, id=payload["run_id"])
    assert row["tokens"] == (0 if persistent else 10)
    if persistent:
        assert row["cost"] == 0 and row["reserved"] == 0


@pytest.mark.parametrize("delays,success", [([41, 8.6775], True), ([36, 36], False), ([540], False)])
def test_hosted_backoff_handles_revised_wait_without_unbounded_or_daily_sleep(repo, monkeypatch, delays, success):
    payload = run_payload(repo)
    monkeypatch.setenv("HOSTED_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setenv("HOSTED_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setenv("HOSTED_API_KEY", "fixture")
    calls, waits = [], []

    async def provider(method, url, **kwargs):
        calls.append(1)
        request = httpx.Request(method, url)
        if len(calls) <= len(delays):
            return httpx.Response(429, request=request, headers={"retry-after": str(delays[len(calls) - 1])},
                                  json={"error": {"code": "rate_limit_exceeded"}})
        return httpx.Response(200, request=request, json={"choices": [{"message": {"content": "{}"}}],
                              "usage": {"prompt_tokens": 8, "completion_tokens": 2}})

    async def sleep(delay):
        waits.append(delay)

    monkeypatch.setattr(tools, "client_request", provider)
    monkeypatch.setattr(tools.asyncio, "sleep", sleep)
    command = tools.model_call(repo, {"run_id": payload["run_id"], "mode": "hosted",
                                    "messages": [{"role": "user", "content": "Fixture"}]})
    if success:
        assert asyncio.run(command)["text"] == "{}"
        assert waits == [41.5, 9.1775] and len(calls) == 3
    else:
        with pytest.raises(httpx.HTTPStatusError):
            asyncio.run(command)
        assert waits == ([36.5] if delays[0] == 36 else [])
    assert sum(waits) <= 60
    row = repo.one(db.runs, id=payload["run_id"])
    assert row["tokens"] == (10 if success else 0)
    assert row["reserved"] == 0


@pytest.mark.parametrize("role,path,minimum", [("scorer", "/score", 560),
                                                ("validators", "/validate", 600)])
def test_distributed_call_outlives_nested_retry_budget(monkeypatch, role, path, minimum):
    timeouts = []

    class Client:
        def __init__(self, **kwargs):
            timeouts.append(kwargs["timeout"])

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, **kwargs):
            return httpx.Response(200, request=httpx.Request("POST", url), json={"fixture": True})

    monkeypatch.setenv("SERVICE_MODE", "distributed")
    monkeypatch.setenv("INTERNAL_TOKEN", "fixture")
    monkeypatch.setattr(agents.httpx, "AsyncClient", Client)
    assert asyncio.run(agents.call(None, role, path, {})) == {"fixture": True}
    assert timeouts[0] > minimum
