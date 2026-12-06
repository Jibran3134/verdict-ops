import asyncio
import json

from jobs.finetune import predict_hosted


def test_hosted_predictor_strips_gold_and_preserves_invalid_output(tmp_path, monkeypatch):
    calls = []

    async def request(method, url, **kwargs):
        calls.append(kwargs["json"])
        class Response:
            status_code = 200
            def json(self):
                return {"choices": [{"message": {"content": "invalid JSON"}, "finish_reason": "length"}],
                        "usage": {"prompt_tokens": 100, "completion_tokens": 20}}
        return Response()

    monkeypatch.setattr(predict_hosted, "client_request", request)
    output = tmp_path / "hosted.jsonl"
    row = {"example_id": "example:demand_pain", "messages": [
        {"role": "system", "content": "rubric"}, {"role": "user", "content": "proposal"},
        {"role": "assistant", "content": "SECRET GOLD"}]}
    asyncio.run(predict_hosted.predict([row], "fake-key", output))
    assert "SECRET GOLD" not in json.dumps(calls)
    saved = json.loads(output.read_text())
    assert saved["output"] == "invalid JSON" and saved["finish_reason"] == "length"
    assert saved["cost_usd"] == (100 * 0.17 + 20 * 0.36) / 1e6
    assert calls[0]["response_format"]["type"] == "json_schema"
    assert calls[0]["response_format"]["json_schema"]["strict"] is True


def test_hosted_budget_stops_before_request(tmp_path, monkeypatch):
    import pytest
    row = {"example_id": "example:demand_pain", "messages": [
        {"role": "system", "content": "rubric"}, {"role": "user", "content": "proposal"},
        {"role": "assistant", "content": "gold"}]}
    with pytest.raises(RuntimeError, match="budget exhausted"):
        asyncio.run(predict_hosted.predict([row], "fake-key", tmp_path / "out.jsonl", budget=0))


def test_provider_failure_is_saved_and_resume_does_not_retry_it(tmp_path, monkeypatch):
    calls = []
    async def request(method, url, **kwargs):
        calls.append(kwargs)
        class Response:
            status_code = 400
            def json(self):
                return {"error": {"code": "json_validate_failed", "failed_generation": "broken"}}
        return Response()
    monkeypatch.setattr(predict_hosted, "client_request", request)
    row = {"example_id": "example:demand_pain", "messages": [
        {"role": "system", "content": "rubric"}, {"role": "user", "content": "proposal"},
        {"role": "assistant", "content": "gold"}]}
    output = tmp_path / "failed.jsonl"
    asyncio.run(predict_hosted.predict([row], "fake-key", output))
    asyncio.run(predict_hosted.predict([row], "fake-key", output, resume=True))
    saved = json.loads(output.read_text())
    assert len(calls) == 1 and saved["api_error"]["http_status"] == 400
    assert saved["output"] == "broken" and saved["cost_estimated"]
