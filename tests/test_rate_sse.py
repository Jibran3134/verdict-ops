import asyncio
import json

from fastapi.testclient import TestClient

from app.main import create_app
from app.orchestrator import execute


def test_rate_limits_are_scoped_to_signed_in_users(repo, monkeypatch):
    monkeypatch.setenv("API_RATE_LIMIT", "2")
    with TestClient(create_app(repo, start_worker=False)) as client:
        for email in ("first@example.com", "second@example.com"):
            assert (
                client.post(
                    "/api/auth/register", json={"email": email, "password": "secure-test-pass123"}
                ).status_code
                == 201
            )
            assert client.get("/api/profile").status_code == 200
            assert client.get("/api/profile").status_code == 200
            denied = client.get("/api/profile")
            assert denied.status_code == 429 and denied.headers["retry-after"]
            assert denied.json()["detail"] == "Rate limit exceeded"
            assert client.post("/api/auth/logout").status_code == 200


def test_terminal_event_contains_the_completed_result(repo):
    with TestClient(create_app(repo, start_worker=False)) as client:
        client.post(
            "/api/auth/register", json={"email": "stream@example.com", "password": "secure-test-pass123"}
        )
        created = client.post(
            "/api/validate",
            json={
                "title": "A Python helper",
                "description": "Help students inspect Python error tracebacks.",
                "estimated_hours": 10,
            },
        ).json()
        asyncio.run(execute(repo, created["run_id"]))
        response = client.get(f"/api/runs/{created['run_id']}/events")
        event = next(block for block in response.text.split("\n\n") if "event: status" in block)
        notification = json.loads(next(line[6:] for line in event.splitlines() if line.startswith("data: ")))
        assert notification["run"]["run_id"] == created["run_id"]
        assert notification["run"]["result"]["verdict"] == "INSUFFICIENT_EVIDENCE"
        assert notification["run"]["pages"] == 0
