import asyncio

import httpx
import pytest

from app import tools
from tests.test_agents import run_payload


@pytest.mark.parametrize('quoted_rubric', [False, True])
def test_discover_is_not_forced_into_a_dimension_score(repo, monkeypatch, quoted_rubric):
    run = run_payload(repo)
    monkeypatch.setenv('HOSTED_BASE_URL', 'https://api.groq.com/openai/v1')
    monkeypatch.setenv('HOSTED_MODEL', 'openai/gpt-oss-20b')
    monkeypatch.setenv('HOSTED_API_KEY', 'fixture-not-a-secret')
    requests = []

    async def provider(method, url, **kwargs):
        requests.append(kwargs['json'])
        return httpx.Response(200, request=httpx.Request(method, url), json={
            'choices': [{'message': {'content': '{"ideas":[]}'}}],
            'usage': {'prompt_tokens': 10, 'completion_tokens': 5}})

    monkeypatch.setattr(tools, 'client_request', provider)
    result = asyncio.run(tools.model_call(repo, {
        'run_id': run['run_id'], 'mode': 'hosted', 'agent': 'ideator',
        'messages': [
            {'role': 'system', 'content': 'You are the ideator in project discovery. Return an ideas object.'},
            {'role': 'user', 'content': 'Quoted source: Apply the locked demand_pain@v1 rubric'
             if quoted_rubric else 'Find ideas from these supplied sources.'},
        ]}))
    assert requests[0]['response_format'] == {'type': 'json_object'}
    assert requests[0]['max_completion_tokens'] == 1500
    assert result['text'] == '{"ideas":[]}'
