import asyncio

import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import create_app
from app.orchestrator import execute


def register(client, email="student@example.com"):
    return client.post("/api/auth/register", json={"email": email, "password": "secure-test-pass123"})


def payload(**changes):
    return {
        "title": "Python project assistant",
        "description": "A focused assistant for Python programming students.",
        "niche": "python",
        "estimated_hours": 30,
        **changes,
    }


@pytest.fixture
def client(repo):
    with TestClient(create_app(repo, start_worker=False)) as c:
        yield c


def test_auth_profile_and_logout(client):
    assert client.get("/api/profile").status_code == 401
    response = register(client)
    assert response.status_code == 201
    assert "HttpOnly" in response.headers["set-cookie"]
    p = client.get("/api/profile").json()
    assert p["available_hours"] == 60
    p = {k: v for k, v in p.items() if k not in ("available_hours", "version")}
    p["hours_per_week"] = 20
    assert client.put("/api/profile", json=p).json()["available_hours"] == 120
    assert register(client).status_code == 409
    client.post("/api/auth/logout")
    assert client.get("/api/profile").status_code == 401
    assert (
        client.post(
            "/api/auth/login", json={"email": "student@example.com", "password": "wrong-pass123"}
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/auth/login", json={"email": "student@example.com", "password": "secure-test-pass123"}
        ).status_code
        == 200
    )


def test_validation_no_evidence_abstains(client, repo):
    register(client)
    run_id = client.post("/api/validate", json=payload()).json()["run_id"]
    asyncio.run(execute(repo, run_id))
    result = client.get("/api/runs/" + run_id).json()
    assert result["status"] == "completed"
    assert result["result"]["verdict"] == "INSUFFICIENT_EVIDENCE"
    assert client.get("/api/ideas").json()[0]["version_count"] == 1
    trace = client.get(f"/api/runs/{run_id}/trace").json()
    assert any(t["agent"] == "verdict" for t in trace)


def test_clarification_and_resume(client, repo):
    register(client)
    run_id = client.post("/api/validate", json=payload(estimated_hours=None)).json()["run_id"]
    asyncio.run(execute(repo, run_id))
    assert client.get("/api/runs/" + run_id).json()["status"] == "waiting_answer"
    assert client.post(f"/api/runs/{run_id}/answer", json={"estimated_hours": 20}).status_code == 200
    asyncio.run(execute(repo, run_id))
    assert client.get("/api/runs/" + run_id).json()["status"] == "completed"
    assert client.post(f"/api/runs/{run_id}/answer", json={"estimated_hours": 20}).status_code == 409


def test_budget_pause_decline(client, repo):
    register(client)
    run_id = client.post("/api/validate", json=payload(max_steps=5)).json()["run_id"]
    # Force the next retrieval step over its cap.
    repo.change(db.runs, {"id": run_id}, steps=5)
    asyncio.run(execute(repo, run_id))
    assert client.get("/api/runs/" + run_id).json()["status"] == "waiting_approval"
    response = client.post(f"/api/runs/{run_id}/approve", json={"approved": False})
    assert response.json()["status"] == "cancelled"
    assert client.post(f"/api/runs/{run_id}/approve", json={"approved": True}).status_code == 409


def test_budget_approval_resumes(client, repo):
    register(client)
    run_id = client.post("/api/validate", json=payload(max_steps=5)).json()["run_id"]
    repo.change(db.runs, {"id": run_id}, steps=5)
    asyncio.run(execute(repo, run_id))
    client.post(f"/api/runs/{run_id}/approve", json={"approved": True})
    asyncio.run(execute(repo, run_id))
    assert client.get("/api/runs/" + run_id).json()["status"] == "completed"


def test_cross_user_access_is_blocked(client, repo):
    register(client)
    run = client.post("/api/validate", json=payload()).json()
    client.post("/api/auth/logout")
    register(client, "other@example.com")
    assert client.get("/api/runs/" + run["run_id"]).status_code == 404
    assert client.get(f"/api/runs/{run['run_id']}/trace").status_code == 404
    assert client.get(f"/api/ideas/{run['idea_id']}/versions").status_code == 404
    assert client.get(f"/api/compare?left={run['idea_id']}&right={run['idea_id']}").status_code == 404


def test_whatif_creates_version(client, repo):
    register(client)
    first = client.post("/api/validate", json=payload()).json()
    asyncio.run(execute(repo, first["run_id"]))
    second = client.post(f"/api/ideas/{first['idea_id']}/whatif", json=payload(estimated_hours=15)).json()
    assert second["version"] == 2
    assert second["idea_id"] == first["idea_id"]
    assert len(client.get(f"/api/ideas/{first['idea_id']}/versions").json()) == 2


def test_csrf_and_internal_guard(client):
    assert register(client).status_code == 201
    assert (
        client.post("/api/validate", json=payload(), headers={"Origin": "https://evil.test"}).status_code
        == 403
    )
    assert client.post("/verdict", json={}).status_code == 403
    assert client.post("/api/discover", json={"niche": "x" * 101}).status_code == 422


def test_sse_is_owned_and_replayable(client, repo):
    register(client)
    run_id = client.post("/api/validate", json=payload()).json()["run_id"]
    asyncio.run(execute(repo, run_id))
    response = client.get(f"/api/runs/{run_id}/events")
    assert response.status_code == 200
    assert "event: progress" in response.text and "event: status" in response.text
    assert '"run_cost_usd"' in response.text and '"run_status"' in response.text
    assert (
        client.get(f"/api/runs/{run_id}/events", headers={"Last-Event-ID": "not-a-number"}).status_code == 400
    )


def test_discover_sets_multi_stage_token_and_step_limits(client):
    register(client)
    run_id = client.post("/api/discover", json={"niche": "python tools", "budget_usd": 0.05}).json()["run_id"]
    run = client.get(f"/api/runs/{run_id}").json()
    assert run["limits"]["cost"] == 0.05
    assert run["limits"]["tokens"] == 80000
    assert run["limits"]["steps"] == 80
