import argparse
import json
import secrets
import time
from pathlib import Path

import httpx

from app.schemas import VerdictOutput


def wait_for_run(client, run_id, timeout_seconds):
    deadline = time.monotonic() + timeout_seconds
    result = None
    while time.monotonic() < deadline:
        state = client.get('/api/runs/' + run_id)
        state.raise_for_status()
        result = state.json()
        if result['status'] == 'completed':
            return result
        if result['status'] not in ('queued', 'running'):
            raise RuntimeError(f'Smoke run did not complete: {result}')
        time.sleep(2)
    raise TimeoutError(f'Smoke run exceeded {timeout_seconds}s: {result}')


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://localhost:8088")
    args = p.parse_args()
    with httpx.Client(base_url=args.url, timeout=60, trust_env=False) as client:
        page = client.get("/")
        page.raise_for_status()
        assert "VerdictOps" in page.text
        response = client.post(
            "/api/auth/register",
            json={
                "email": f"smoke-{secrets.token_hex(4)}@example.test",
                "password": secrets.token_urlsafe(24),
            },
        )
        response.raise_for_status()
        profile = client.get("/api/profile")
        profile.raise_for_status()
        system = client.get('/api/system')
        system.raise_for_status()
        mode = system.json()['model_mode']
        # A CPU model workflow previously completed in ~368s and used ~46k tokens.
        # Keep a finite cap and fail on any actual failure or approval pause.
        model_backed = mode != 'features'
        started = time.monotonic()
        response = client.post(
            "/api/validate",
            json={
                "title": "Python learning assistant",
                "description": "A focused tool to explain Python generators and common debugging problems.",
                "niche": "python generators",
                "estimated_hours": 20,
                "max_tokens": 100000 if model_backed else 16000,
                "max_steps": 100 if model_backed else 40,
            },
        )
        response.raise_for_status()
        run_id = response.json()["run_id"]
        output = Path('data/runtime/smoke.json')
        output.parent.mkdir(parents=True, exist_ok=True)
        receipt = {'run_id': run_id, 'model_mode': mode, 'status': 'started'}
        output.write_text(json.dumps(receipt, indent=2))
        try:
            result = wait_for_run(client, run_id, 1200 if model_backed else 90)
            verdict = VerdictOutput.model_validate(result['result'])
            assert len(verdict.scores) == 6, 'Expected all six dimension assessments'
            trace = client.get('/api/runs/' + run_id + '/trace')
            trace.raise_for_status()
            assert trace.json(), 'Missing workflow trace'
            receipt.update(status='passed', result=result, trace_events=len(trace.json()))
        except (RuntimeError, TimeoutError, ValueError, AssertionError, httpx.HTTPError) as exc:
            receipt.update(status='failed', error=str(exc))
            raise
        finally:
            receipt['elapsed_seconds'] = time.monotonic() - started
            output.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
        print(f"PASS: UI, authentication, profile, distributed validation, verdict, trace. Run: {run_id}")


if __name__ == "__main__":
    main()
