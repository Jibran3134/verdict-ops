import argparse
import secrets
import time

import httpx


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
        response = client.post(
            "/api/validate",
            json={
                "title": "Python learning assistant",
                "description": "A focused tool to explain Python generators and common debugging problems.",
                "niche": "python generators",
                "estimated_hours": 20,
            },
        )
        response.raise_for_status()
        run_id = response.json()["run_id"]
        for _ in range(90):
            state = client.get("/api/runs/" + run_id)
            state.raise_for_status()
            result = state.json()
            if result["status"] in ("completed", "failed", "waiting_approval", "waiting_answer"):
                break
            time.sleep(1)
        assert result["status"] == "completed", result
        assert result["result"]["verdict"] in ("GO", "PIVOT", "NO-GO", "INSUFFICIENT_EVIDENCE")
        assert client.get("/api/runs/" + run_id + "/trace").json()
        print(f"PASS: UI, authentication, profile, distributed validation, verdict, trace. Run: {run_id}")


if __name__ == "__main__":
    main()
