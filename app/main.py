import asyncio
import json
import os
import re
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.exc import OperationalError

from app import agents, db, retrieval, tools
from app.db import BudgetExceeded, Repository, now, uid
from app.orchestrator import make_run, worker
from app.schemas import CardInput, IdeaInput, Profile, StrictModel, VerdictInput
from app.security import RateLimiter, password_hash, token_hash, verify_password
from app.verdict import decide

ROOT = Path(__file__).resolve().parent.parent


class Credentials(StrictModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=10, max_length=128)


class Answer(StrictModel):
    estimated_hours: float = Field(gt=0, le=100000)


class Approval(StrictModel):
    approved: bool


class Challenge(StrictModel):
    claim: str = Field(min_length=1, max_length=3000)
    evidence_ids: list[str] = Field(min_length=1, max_length=20)
    version: int | None = Field(default=None, ge=1)


class Discover(StrictModel):
    niche: str = Field(min_length=3, max_length=100)
    estimated_hours: float | None = Field(default=None, gt=0, le=100000)
    budget_usd: float = Field(default=0.05, ge=0, le=10)


def run_view(row: dict) -> dict:
    return {
        "run_id": row["id"],
        "status": row["status"],
        "kind": row["kind"],
        "stage": row["data"]["stage"],
        "result": row["result"],
        "error": row["error"],
        "cost_usd": row["cost"],
        "reserved_usd": row["reserved"],
        "tokens": row["tokens"],
        "steps": row["steps"],
        "pages": row["pages"],
        "limits": row["data"]["limits"],
        "question": row["data"].get("question"),
        "approval_request": row["data"].get("approval_request"),
    }


def create_app(repo: Repository | None = None, start_worker: bool = True) -> FastAPI:
    repo = repo or Repository()
    role = os.getenv("SERVICE_ROLE", "all")
    limiter = RateLimiter(limit=int(os.getenv("API_RATE_LIMIT", "300")))
    auth_limiter = RateLimiter(limit=int(os.getenv("AUTH_RATE_LIMIT", "30")))

    @asynccontextmanager
    async def lifespan(app):
        if role != "verdict":
            for attempt in range(30):
                try:
                    repo.migrate()
                    break
                except OperationalError:
                    if attempt == 29:
                        raise
                    await asyncio.sleep(2)
        else:
            from app.verdict import load_config

            load_config()
        if role in ("all", "kb") and os.getenv("LOAD_SNAPSHOT", "true") == "true":
            from jobs.snapshot import restore

            restore(repo, only_if_empty=True)
        if role in ("all", "kb"):
            from app import embeddings

            if embeddings.enabled():
                embeddings.index(repo)
        task = asyncio.create_task(worker(repo)) if start_worker and role in ("all", "orchestrator") else None
        exporter = None
        if role in ("all", "agentops") and os.getenv("TRACE_DIR"):
            from app.trace_export import export_traces

            exporter = asyncio.create_task(export_traces(repo))
        yield
        if task:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        if exporter:
            exporter.cancel()
            try:
                await exporter
            except asyncio.CancelledError:
                pass

    api = FastAPI(title=f"VerdictOps · {role}", version="0.1.0", lifespan=lifespan)
    api.state.repo = repo

    @api.middleware("http")
    async def controls(request: Request, next_handler):
        if request.method in ("POST", "PUT", "DELETE", "PATCH"):
            origin = request.headers.get("origin")
            allowed = os.getenv("PUBLIC_ORIGIN", "")
            expected = str(request.base_url).rstrip("/")
            if origin and origin.rstrip("/") not in (expected, allowed):
                return Response("Cross-origin mutation refused", status_code=403)
            if int(request.headers.get("content-length", "0")) > 100000:
                return Response("Request too large", status_code=413)
        if request.url.path.startswith("/api") and role in ("all", "gateway", "profile"):
            try:
                address = request.client.host if request.client else "unknown"
                if request.url.path in ("/api/auth/register", "/api/auth/login"):
                    auth_limiter.check(address)
                if request.url.path != "/api/auth/logout":
                    token = request.cookies.get("verdictops_session", "")
                    session = repo.one(db.sessions, token_hash=token_hash(token)) if token else None
                    key = (
                        "user:" + session["user_id"]
                        if session and session["expires_at"] > time.time()
                        else "ip:" + address
                    )
                    limiter.check(key)
            except HTTPException as exc:
                return Response(
                    json.dumps({"detail": exc.detail}),
                    status_code=exc.status_code,
                    headers=exc.headers,
                    media_type="application/json",
                )
        # M1 gateway forwards account/profile operations to M2 in distributed deployment.
        if role == "gateway" and request.url.path.startswith(("/api/auth", "/api/profile")):
            async with httpx.AsyncClient(timeout=20, trust_env=False) as client:
                forwarded = await client.request(
                    request.method,
                    os.getenv("PROFILE_URL", "http://profile:8000") + request.url.path,
                    content=await request.body(),
                    headers={
                        k: v for k, v in request.headers.items() if k.lower() in ("cookie", "content-type")
                    },
                )
            response = Response(
                forwarded.content,
                status_code=forwarded.status_code,
                media_type=forwarded.headers.get("content-type"),
            )
            for value in forwarded.headers.get_list("set-cookie"):
                response.headers.append("set-cookie", value)
        else:
            response = await next_handler(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'"
        )
        return response

    @api.exception_handler(BudgetExceeded)
    async def budget_error(request, exc):
        return Response(json.dumps({"detail": str(exc)}), status_code=402, media_type="application/json")

    @api.get("/health")
    def health():
        return {"status": "ok", "role": role}

    @api.exception_handler(tools.SourcePolicyError)
    async def source_policy_error(request, exc):
        return Response(json.dumps({"detail": str(exc)}), status_code=403, media_type="application/json")

    @api.exception_handler(httpx.HTTPError)
    async def upstream_error(request, exc):
        return Response(
            json.dumps({"detail": "Upstream service request failed", "error": type(exc).__name__}),
            status_code=502,
            media_type="application/json",
        )

    @api.get("/ready")
    def ready():
        if role == "verdict":
            return {"status": "ready", "dependency": "pure rules engine"}
        try:
            repo.one(db.schema_versions, version=1)
            return {"status": "ready"}
        except Exception:
            raise HTTPException(503, "Database unavailable")

    def current_user(request: Request):
        session = repo.one(db.sessions, token_hash=token_hash(request.cookies.get("verdictops_session", "")))
        if not session or session["expires_at"] <= time.time():
            raise HTTPException(401, "Please sign in")
        user = repo.one(db.users, id=session["user_id"])
        if not user:
            raise HTTPException(401, "Session user no longer exists")
        return user

    User = Annotated[dict, Depends(current_user)]
    if role in ("all", "gateway"):
        from app.annotations import register_routes

        register_routes(api, repo, current_user)

    def own_run(run_id: str, user: dict):
        run = repo.one(db.runs, id=run_id, user_id=user["id"])
        if not run:
            raise HTTPException(404, "Run not found")
        return run

    def own_idea(idea_id: str, user: dict):
        idea = repo.one(db.ideas, id=idea_id, user_id=user["id"])
        if not idea:
            raise HTTPException(404, "Idea not found")
        return idea

    def profile_for(user: dict):
        row = repo.one(db.profiles, user_id=user["id"])
        return Profile.model_validate(row["data"]), row["version"]

    def establish_session(response: Response, user_id: str):
        token = secrets.token_urlsafe(40)
        repo.add(db.sessions, token_hash=token_hash(token), user_id=user_id, expires_at=time.time() + 86400)
        response.set_cookie(
            "verdictops_session",
            token,
            httponly=True,
            samesite="strict",
            max_age=86400,
            secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        )

    if role in ("all", "gateway", "profile"):

        @api.post("/api/auth/register", status_code=201)
        def register(payload: Credentials, response: Response):
            email = payload.email.strip().lower()
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
                raise HTTPException(422, "Enter a valid email address")
            user_id = uid("user")
            try:
                repo.add(
                    db.users,
                    id=user_id,
                    email=email,
                    password_hash=password_hash(payload.password),
                    created_at=now(),
                )
                repo.add(db.profiles, user_id=user_id, data=Profile().model_dump(), version=1)
            except IntegrityError:
                raise HTTPException(409, "An account with that email already exists")
            establish_session(response, user_id)
            return {"id": user_id, "email": email}

        @api.post("/api/auth/login")
        def login(payload: Credentials, response: Response):
            user = repo.one(db.users, email=payload.email.strip().lower())
            if not user or not verify_password(payload.password, user["password_hash"]):
                raise HTTPException(401, "Invalid email or password")
            establish_session(response, user["id"])
            return {"id": user["id"], "email": user["email"]}

        @api.post("/api/auth/logout")
        def logout(request: Request, response: Response):
            repo.remove(db.sessions, token_hash=token_hash(request.cookies.get("verdictops_session", "")))
            response.delete_cookie("verdictops_session")
            return {"ok": True}

        @api.get("/api/auth/me")
        def me(user: User):
            return {"id": user["id"], "email": user["email"]}

        @api.get("/api/profile")
        def get_profile(user: User):
            profile, version = profile_for(user)
            return {**profile.model_dump(), "version": version, "available_hours": profile.available_hours}

        @api.put("/api/profile")
        def put_profile(payload: Profile, user: User):
            _, version = profile_for(user)
            repo.change(db.profiles, {"user_id": user["id"]}, data=payload.model_dump(), version=version + 1)
            return {
                **payload.model_dump(),
                "version": version + 1,
                "available_hours": payload.available_hours,
            }

    if role in ("all", "gateway"):

        @api.get("/api/system")
        async def system(user: User):
            stats = retrieval.trends(repo)
            kb_status = await agents.call(repo, "kb", "/status", {})
            return {
                "name": "VerdictOps",
                "model_mode": os.getenv("MODEL_MODE", "features"),
                "model_configured": bool(os.getenv("HOSTED_MODEL") and os.getenv("HOSTED_API_KEY")),
                "semantic_embeddings": kb_status["semantic_embeddings"],
                "source_counts": stats["source_counts"],
                "total_cards": stats["total_cards"],
                "deployment": os.getenv("SERVICE_MODE", "local"),
            }

        @api.post("/api/validate", status_code=202)
        def validate(payload: IdeaInput, user: User):
            profile, version = profile_for(user)
            if payload.parent_idea_id:
                own_idea(payload.parent_idea_id, user)
            try:
                return make_run(
                    repo, user["id"], "validate", payload, profile, version, payload.parent_idea_id
                )
            except IntegrityError:
                raise HTTPException(409, "Another version was created concurrently; retry")

        @api.post("/api/discover", status_code=202)
        def discover(payload: Discover, user: User):
            profile, version = profile_for(user)
            idea = IdeaInput(
                title="Discover " + payload.niche[:140],
                description="Find evidence-backed project opportunities in " + payload.niche,
                niche=payload.niche,
                budget_usd=payload.budget_usd,
                estimated_hours=payload.estimated_hours,
                max_steps=80,
                max_tokens=80000,
            )
            return make_run(repo, user["id"], "discover", idea, profile, version)

        @api.get("/api/runs/{run_id}")
        def run_status(run_id: str, user: User):
            row = own_run(run_id, user)
            return run_view(row)

        @api.get("/api/runs/{run_id}/events")
        async def live_events(run_id: str, request: Request, user: User):
            own_run(run_id, user)
            try:
                cursor = int(request.headers.get("last-event-id", "0"))
            except ValueError:
                raise HTTPException(400, "Invalid Last-Event-ID")

            async def stream():
                nonlocal cursor
                for _ in range(600):
                    if await request.is_disconnected():
                        return
                    items = sorted(repo.many(db.events, run_id=run_id), key=lambda x: x["seq"])
                    snapshot = own_run(run_id, user)
                    for event in items:
                        if event["seq"] > cursor:
                            cursor = event["seq"]
                            progress = {
                                **event["data"],
                                "run_status": snapshot["status"],
                                "run_cost_usd": snapshot["cost"],
                                "run_reserved_usd": snapshot["reserved"],
                                "run_steps": snapshot["steps"],
                                "run_tokens": snapshot["tokens"],
                                "run_pages": snapshot["pages"],
                            }
                            yield f"id: {cursor}\nevent: progress\ndata: {json.dumps(progress)}\n\n"
                    row = own_run(run_id, user)
                    if row["status"] in (
                        "completed",
                        "failed",
                        "cancelled",
                        "waiting_answer",
                        "waiting_approval",
                    ):
                        yield f"event: status\ndata: {json.dumps({'status': row['status'], 'run': run_view(row)})}\n\n"
                        return
                    yield ": heartbeat\n\n"
                    await asyncio.sleep(0.7)

            return StreamingResponse(
                stream(),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )

        @api.post("/api/runs/{run_id}/answer")
        def answer(run_id: str, payload: Answer, user: User):
            row = own_run(run_id, user)
            if row["status"] != "waiting_answer":
                raise HTTPException(409, "Run is not waiting for an answer")
            data = row["data"]
            data["idea"]["estimated_hours"] = payload.estimated_hours
            data.pop("question", None)
            repo.change(
                db.runs,
                {"id": run_id, "status": "waiting_answer"},
                data=data,
                status="queued",
                updated_at=now(),
            )
            version = repo.one(db.versions, idea_id=data["idea_id"], version=data["version"])
            if version:
                repo.change(db.versions, {"id": version["id"]}, data=data["idea"])
            return {"status": "queued"}

        @api.post("/api/runs/{run_id}/approve")
        def approve(run_id: str, payload: Approval, user: User):
            row = own_run(run_id, user)
            if row["status"] != "waiting_approval":
                raise HTTPException(409, "Run is not waiting for approval")
            data = row["data"]
            decision = data["approval_request"]
            if payload.approved:
                data["limits"] = decision["proposed_limits"]
            data.pop("approval_request", None)
            status = "queued" if payload.approved else "cancelled"
            changed = repo.change(
                db.runs,
                {"id": run_id, "status": "waiting_approval"},
                data=data,
                status=status,
                updated_at=now(),
            )
            if not changed:
                raise HTTPException(409, "Approval already processed")
            repo.add(
                db.approvals,
                id=uid("approval"),
                run_id=run_id,
                data={"approved": payload.approved, "request": decision},
                created_at=now(),
            )
            return {"status": status}

        @api.get("/api/ideas")
        def history(user: User):
            result = []
            for idea in repo.many(db.ideas, user_id=user["id"]):
                history = sorted(repo.many(db.versions, idea_id=idea["id"]), key=lambda x: -x["version"])
                result.append(
                    {**idea, "latest": history[0] if history else None, "version_count": len(history)}
                )
            return sorted(result, key=lambda x: x["created_at"], reverse=True)

        @api.get("/api/ideas/{idea_id}/versions")
        def idea_versions(idea_id: str, user: User):
            own_idea(idea_id, user)
            return sorted(repo.many(db.versions, idea_id=idea_id), key=lambda x: -x["version"])

        @api.post("/api/ideas/{idea_id}/whatif", status_code=202)
        def whatif(idea_id: str, payload: IdeaInput, user: User):
            own_idea(idea_id, user)
            profile, version = profile_for(user)
            try:
                return make_run(repo, user["id"], "validate", payload, profile, version, idea_id)
            except IntegrityError:
                raise HTTPException(409, "Concurrent idea update; retry")

        @api.post("/api/ideas/{idea_id}/challenge")
        async def challenge(idea_id: str, payload: Challenge, user: User):
            own_idea(idea_id, user)
            history = repo.many(db.versions, idea_id=idea_id)
            selected = [v for v in history if payload.version is None or v["version"] == payload.version]
            if not selected:
                raise HTTPException(404, "Version not found")
            version = max(selected, key=lambda v: v["version"])
            result = version["result"]
            if not result:
                raise HTTPException(409, "Version has no completed verdict")
            valid = {e["evidence_id"] for e in result.get("evidence", [])}
            if not set(payload.evidence_ids) <= valid:
                raise HTTPException(422, "Challenge must cite this verdict's evidence")
            checked = await agents.call(
                repo, "critic", "/check", {"claim": payload.claim, "evidence_ids": payload.evidence_ids}
            )
            fingerprint = result.get("versions", {}).get("input_fingerprint")
            if fingerprint:
                repo.cache_delete("verdict:" + fingerprint)
            result.setdefault("challenges", []).append(
                {**payload.model_dump(), **checked, "created_at": now()}
            )
            if not checked["supported"]:
                affected = []
                for score in result.get("scores", []):
                    if payload.claim.strip().lower() in score["reason"].lower():
                        score.update(
                            score=None,
                            confidence=0,
                            evidence_ids=[],
                            reason="Claim removed after evidence challenge; reassessment required.",
                        )
                        affected.append(score["dimension"])
                if affected and result.get("gate_inputs"):
                    updated = decide(
                        VerdictInput(
                            scores=result["scores"], gates=result["gate_inputs"], goal=result["goal"]
                        )
                    )
                    updated["versions"].update(result.get("versions", {}))
                    result.update(updated)
                result.setdefault("removed_claims", []).append(payload.claim)
            repo.change(db.versions, {"id": version["id"]}, result=result)
            for linked_run in repo.many(db.runs, user_id=user["id"]):
                linked = linked_run.get("result") or {}
                if linked.get("idea_id") == idea_id and linked.get("version") == version["version"]:
                    repo.change(db.runs, {"id": linked_run["id"]}, result=result)
                    repo.trace(
                        linked_run["id"],
                        "critic",
                        "decision",
                        decision="claim_defended" if checked["supported"] else "claim_removed",
                        output=checked,
                    )
            return {
                **checked,
                "action": "defended" if checked["supported"] else "removed",
                "version": version["version"],
                "result": result,
            }

        @api.get("/api/compare")
        def compare(left: str, right: str, user: User):
            compared = []
            for idea_id in (left, right):
                idea = own_idea(idea_id, user)
                completed = [v for v in repo.many(db.versions, idea_id=idea_id) if v["result"]]
                if not completed:
                    raise HTTPException(409, "Both ideas need a completed verdict")
                latest = max(completed, key=lambda x: x["version"])
                compared.append({"idea": idea, "version": latest["version"], "result": latest["result"]})
            return {"ideas": compared}

        @api.get("/api/kb/search")
        async def kb_search(
            q: str, user: User, source: str | None = None, niche: str | None = None, since: str | None = None
        ):
            return await agents.call(
                repo,
                "kb",
                "/search",
                {"query": q[:300], "limit": 10, "source": source, "niche": niche, "since": since},
            )

        @api.get("/api/niches")
        async def niches(user: User):
            return await agents.call(repo, "analyst", "/trends", {})

        @api.get("/api/metrics")
        async def metrics(user: User):
            return await agents.call(repo, "agentops", "/summary", {"user_id": user["id"]})

        @api.get("/api/drift")
        async def drift(user: User):
            return await agents.call(repo, "agentops", "/drift", {})

        @api.get("/api/runs/{run_id}/trace")
        def trace(run_id: str, user: User):
            own_run(run_id, user)
            return [e["data"] for e in sorted(repo.many(db.events, run_id=run_id), key=lambda x: x["seq"])]

    def internal(request: Request):
        token = os.getenv("INTERNAL_TOKEN", "")
        if not token or not secrets.compare_digest(request.headers.get("X-Internal-Token", ""), token):
            raise HTTPException(403, "Internal service authentication required")

    guard = [Depends(internal)]
    if role in ("all", "tools"):

        @api.post("/fetch", dependencies=guard)
        async def fetch(payload: dict):
            return await tools.fetch(repo, **payload)

        @api.post("/model", dependencies=guard)
        async def model(payload: dict):
            return await tools.model_call(repo, payload)

    if role in ("all", "kb"):

        @api.post("/index", dependencies=guard)
        def reindex(payload: dict):
            from app import embeddings

            return {"indexed": embeddings.index(repo) if embeddings.enabled() else 0}

        @api.post("/status", dependencies=guard)
        def kb_status(payload: dict):
            from app import embeddings

            return {"semantic_embeddings": embeddings.enabled(), "total_cards": len(repo.many(db.cards))}

        @api.post("/search", dependencies=guard)
        def search(payload: dict):
            return retrieval.search(repo, **payload)

    if role in ("all", "analyst"):

        @api.post("/trends", dependencies=guard)
        def trends(payload: dict):
            return retrieval.trends(repo)

    if role in ("all", "ingestion"):

        @api.post("/ingest", dependencies=guard)
        def ingest_card(payload: CardInput):
            return {"added": repo.upsert_card(payload.model_dump(mode="json"))}

    if role in ("all", "scouts"):

        @api.post("/collect", dependencies=guard)
        async def collect(payload: dict):
            from jobs.ingest import ingest

            results = []
            for source in payload.get("sources", ["hackernews", "github", "stackexchange"]):
                results.append(
                    await ingest(
                        repo, source, min(20, payload.get("limit", 5)), payload.get("run_id"), payload.get("query")
                    )
                )
            return {"sources": results}

    if role in ("all", "scorer"):

        @api.post("/score", dependencies=guard)
        async def score(payload: dict):
            return await agents.score_group(repo, payload)

    if role in ("all", "validators"):

        @api.post("/validate", dependencies=guard)
        async def validators(payload: dict):
            return await agents.validate_scores(repo, payload)

    if role in ("all", "ideation"):

        @api.post("/generate", dependencies=guard)
        async def generate(payload: dict):
            return await agents.ideate(repo, payload)

    if role in ("all", "verdict"):

        @api.post("/verdict", dependencies=guard)
        @api.post("/whatif", dependencies=guard)
        def verdict(payload: VerdictInput):
            return decide(payload)

    if role in ("all", "critic"):

        @api.post("/check", dependencies=guard)
        def check(payload: dict):
            return retrieval.check_claim(repo, **payload)

    if role in ("all", "agentops"):

        @api.post("/drift", dependencies=guard)
        def ops_drift(payload: dict):
            from jobs.evaluate import drift_report

            history = sorted(repo.many(db.reports, kind="drift"), key=lambda row: row["created_at"])
            return {
                "latest": history[-1]["data"] if history else drift_report(repo),
                "recorded_reports": len(history),
            }

        @api.post("/summary", dependencies=guard)
        def ops_summary(payload: dict):
            from app.agentops import summary

            return summary(repo, **payload)

        @api.get("/metrics", dependencies=guard)
        def service_metrics():
            return {"role": role, "runs": len(repo.many(db.runs))}

        @api.post("/trace", dependencies=guard)
        def record_trace(payload: dict):
            repo.trace(**payload)
            return {"ok": True}

    build = ROOT / "ui" / "dist"
    if role in ("all", "gateway") and build.exists():
        api.mount("/assets", StaticFiles(directory=build / "assets"), name="assets")

        @api.get("/")
        def index():
            return FileResponse(build / "index.html")

    return api


app = create_app()
