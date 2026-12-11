"""M3: persisted, resumable Discover/Validate state machines."""

import asyncio
import hashlib
import json
import os
from datetime import datetime, timezone

from app import db
from app.agents import call
from app.db import BudgetExceeded, Repository, now, uid
from app.schemas import GateInputs, IdeaInput, Profile
from app.scoring_context import SCORING_CONTEXT_VERSION
from app.verdict import load_config


def make_run(
    repo: Repository,
    user_id: str,
    kind: str,
    idea: IdeaInput,
    profile: Profile,
    profile_version: int,
    parent_idea_id: str | None = None,
) -> dict:
    run_id = uid("run")
    idea_id = parent_idea_id
    version = 1
    if kind == "validate":
        if idea_id:
            original = repo.one(db.ideas, id=idea_id, user_id=user_id)
            if not original:
                raise ValueError("Idea not found")
            version = max(v["version"] for v in repo.many(db.versions, idea_id=idea_id)) + 1
        else:
            idea_id = uid("idea")
            repo.add(db.ideas, id=idea_id, user_id=user_id, title=idea.title, source="own", created_at=now())
        repo.add(
            db.versions,
            id=uid("version"),
            idea_id=idea_id,
            version=version,
            data=idea.model_dump(),
            result=None,
            created_at=now(),
        )
    data = {
        "idea": idea.model_dump(),
        "profile": profile.model_dump(),
        "profile_version": profile_version,
        "idea_id": idea_id,
        "version": version,
        "stage": "intake",
        "limits": {
            "cost": idea.budget_usd,
            "steps": idea.max_steps,
            "tokens": idea.max_tokens,
            "pages": idea.max_pages,
        },
    }
    repo.add(
        db.runs,
        id=run_id,
        user_id=user_id,
        kind=kind,
        status="queued",
        data=data,
        result=None,
        error=None,
        created_at=now(),
        updated_at=now(),
        steps=0,
        tokens=0,
        pages=0,
        cost=0,
        reserved=0,
    )
    repo.trace(run_id, "orchestrator", "decision", decision="queued", output={"kind": kind})
    return {"run_id": run_id, "idea_id": idea_id, "version": version, "status": "queued"}


def checkpoint(repo: Repository, run_id: str, data: dict, stage: str):
    data["stage"] = stage
    repo.change(db.runs, {"id": run_id}, data=data, updated_at=now())


async def validation(
    repo: Repository, run_id: str, data: dict, idea: IdeaInput, profile: Profile, prefix: str = ""
) -> dict | None:
    if idea.estimated_hours is None:
        data["question"] = {
            "field": "estimated_hours",
            "prompt": "How many total team hours will the first version take?",
            "reason": "This determines the feasibility gate.",
        }
        checkpoint(repo, run_id, data, "clarification")
        repo.change(db.runs, {"id": run_id}, status="waiting_answer")
        repo.trace(run_id, "intake", "decision", decision="clarification_required", output=data["question"])
        return None
    if idea.deep_search and not data.get(prefix + "deep_search_done"):
        checkpoint(repo, run_id, data, "scouting")
        collected = await call(repo, "scouts", "/collect", {"run_id": run_id, "limit": 5})
        await call(repo, "kb", "/index", {})
        data[prefix + "deep_search_done"] = True
        data.pop(prefix + "retrieval", None)
        data.pop(prefix + "assessment", None)
        checkpoint(repo, run_id, data, "evidence")
        repo.trace(run_id, "scouts", "decision", decision="refreshed_public_evidence", output=collected)
    evidence_key = prefix + "retrieval"
    if evidence_key not in data:
        repo.reserve(run_id)
        retrieved = await call(repo, "kb", "/search", {"query": idea.niche or idea.title, "limit": 8})
        data[evidence_key] = retrieved
        checkpoint(repo, run_id, data, "evidence")
        repo.trace(
            run_id, "kb", "tool_call", tool="search_kb", input=idea.niche or idea.title, output=retrieved
        )
    retrieved = data[evidence_key]
    evidence = retrieved["evidence"]
    fingerprint = hashlib.sha256(
        json.dumps(
            {
                "idea": idea.model_dump(),
                "profile": profile.model_dump(),
                "profile_version": data["profile_version"],
                "rubric": "v1",
                "config": load_config(),
                "evidence": evidence,
                "model_mode": os.getenv("MODEL_MODE", "features"),
                "model": os.getenv("HOSTED_MODEL", ""),
                "local_model": os.getenv("LOCAL_MODEL_NAME", ""),
                "model_version": os.getenv("MODEL_VERSION", "v1"),
                "scoring_context_version": SCORING_CONTEXT_VERSION,
            },
            sort_keys=True,
        ).encode()
    ).hexdigest()
    cached = repo.cache_get("verdict:" + fingerprint)
    if cached is not None:
        repo.trace(run_id, "orchestrator", "decision", decision="verdict_cache_hit", cache_hit=True)
        return {**cached, "cache_hit": True}
    key = prefix + "assessment"
    if key not in data:
        checkpoint(repo, run_id, data, "scoring")
        data[key] = await call(
            repo,
            "validators",
            "/validate",
            {
                "run_id": run_id,
                "idea": idea.model_dump(),
                "profile": profile.model_dump(),
                "evidence": evidence,
            },
        )
        checkpoint(repo, run_id, data, "verdict")
    assessment = data[key]
    gates = GateInputs(
        independent_sources=len({e["independent_key"] for e in evidence}),
        platforms=len({e["source"] for e in evidence}),
        estimated_hours=idea.estimated_hours,
        available_hours=profile.available_hours,
        risk_blocker=assessment.get("risk_blocker"),
        duplicate_product=assessment.get("duplicate_product"),
        risk_assessed=assessment.get("risk_assessed", False),
        duplicate_assessed=assessment.get("duplicate_assessed", False),
    )
    verdict = await call(
        repo,
        "verdict",
        "/verdict",
        {"scores": assessment["scores"], "gates": gates.model_dump(), "goal": profile.goal},
    )
    verdict.update(
        evidence=evidence,
        retrieval_mode=retrieved["retrieval_mode"],
        cache_hit=False,
        gate_inputs=gates.model_dump(),
        goal=profile.goal,
        scoring_mode=os.getenv("MODEL_MODE", "features"),
    )
    verdict["versions"].update(
        profile=data["profile_version"],
        model=os.getenv("MODEL_VERSION", "v1"),
        evidence_snapshot=hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest(),
        input_fingerprint=fingerprint,
    )
    repo.trace(run_id, "verdict", "decision", decision="computed_verdict", output=verdict)
    repo.cache_set("verdict:" + fingerprint, verdict)
    return verdict


async def execute(repo: Repository, run_id: str):
    # Conditional update gives one orchestrator replica ownership of a queued run.
    if not repo.change(db.runs, {"id": run_id, "status": "queued"}, status="running", updated_at=now()):
        return
    row = repo.one(db.runs, id=run_id)
    data = row["data"]
    idea, profile = IdeaInput.model_validate(data["idea"]), Profile.model_validate(data["profile"])
    try:
        repo.trace(run_id, "orchestrator", "decision", decision="started", stage=data["stage"])
        if row["kind"] == "discover":
            if "candidates" not in data:
                retrieved = await call(
                    repo, "kb", "/search", {"query": idea.niche or idea.description, "limit": 12}
                )
                # Product-heavy rankings must not crowd out the question evidence needed by ideation.
                query = idea.niche or idea.description
                gaps = await call(repo, "kb", "/search", {"query": query, "limit": 6, "kind": "question"})
                if not gaps["evidence"]:
                    if "discover_collection" not in data:
                        repo.trace(run_id, "orchestrator", "decision", decision="searching_topic_questions")
                        data["discover_collection"] = await call(
                            repo, "scouts", "/collect",
                            {"sources": ["stackexchange"], "query": query, "limit": 12, "run_id": run_id},
                        )
                        checkpoint(repo, run_id, data, "topic_questions_collected")
                    gaps = await call(
                        repo, "kb", "/search", {"query": query, "limit": 6, "kind": "question"}
                    )
                combined = {e["evidence_id"]: e for e in gaps["evidence"] + retrieved["evidence"]}
                retrieved["evidence"] = list(combined.values())
                await call(repo, "analyst", "/trends", {})
                proposed = await call(
                    repo,
                    "ideation",
                    "/generate",
                    {
                        "evidence": retrieved["evidence"],
                        "profile": profile.model_dump(),
                        "run_id": run_id,
                        "niche": idea.niche,
                    },
                )
                data["candidates"] = proposed["candidates"]
                data["discover_retrieval"] = retrieved
                data["discover_note"] = proposed["note"]
                data["discover_debate"] = {k: v for k, v in proposed.items() if k != "candidates"}
                checkpoint(repo, run_id, data, "validating_candidates")
            results = []
            for i, candidate in enumerate(data["candidates"]):
                candidate_idea = IdeaInput(
                    title=candidate["title"],
                    description=candidate["description"],
                    niche=candidate["niche"],
                    estimated_hours=idea.estimated_hours,
                    required_skills=candidate["required_skills"],
                )
                if candidate_idea.estimated_hours is None:
                    retrieved_evidence = data.get("discover_retrieval", {}).get("evidence", [])
                    pending_gates = GateInputs(
                        independent_sources=len({e["independent_key"] for e in retrieved_evidence}),
                        platforms=len({e["source"] for e in retrieved_evidence}),
                        estimated_hours=None,
                        available_hours=profile.available_hours,
                    )
                    pending = await call(
                        repo,
                        "verdict",
                        "/verdict",
                        {"scores": [], "gates": pending_gates.model_dump(), "goal": profile.goal},
                    )
                    pending.update(
                        evidence=retrieved_evidence,
                        scoring_mode=os.getenv("MODEL_MODE", "features"),
                        gate_inputs=pending_gates.model_dump(),
                        goal=profile.goal,
                    )
                    results.append(
                        {
                            **candidate,
                            **pending,
                        }
                    )
                    continue
                checked = await validation(
                    repo, run_id, data, candidate_idea, profile, prefix=f"candidate_{i}_"
                )
                results.append({**candidate, **(checked or {})})
            for index, candidate_result in enumerate(results):
                generated_id = "idea_" + hashlib.sha256(f"{run_id}:{index}".encode()).hexdigest()[:20]
                candidate_result.update(idea_id=generated_id, version=1)
                if not repo.one(db.ideas, id=generated_id):
                    repo.add(
                        db.ideas,
                        id=generated_id,
                        user_id=row["user_id"],
                        title=candidate_result["title"],
                        source="generated",
                        created_at=now(),
                    )
                    generated_input = IdeaInput(
                        title=candidate_result["title"],
                        description=candidate_result["description"],
                        niche=candidate_result["niche"],
                        estimated_hours=idea.estimated_hours,
                        required_skills=candidate_result["required_skills"],
                    ).model_dump()
                    repo.add(
                        db.versions,
                        id=generated_id + "_v1",
                        idea_id=generated_id,
                        version=1,
                        data=generated_input,
                        result=candidate_result,
                        created_at=now(),
                    )
            results.sort(key=lambda x: (x.get("verdict") == "GO", x.get("score") or -1), reverse=True)
            result = {
                "ideas": results, "note": data["discover_note"],
                "debate_rounds": data.get("discover_debate", {}).get("rounds", 1),
                "debate": data.get("discover_debate", {}),
                "searched_niche": idea.niche,
                "collection": data.get("discover_collection"),
                "empty_reason": (
                    data["discover_note"] if data.get("discover_retrieval", {}).get("evidence") and
                    data.get("discover_debate", {}).get("mode") in ("model", "features_fallback") else
                    "No relevant question or complaint evidence was found for this topic, even after a public "
                    "question search. The current collection mainly covers developer tools. Try a more specific "
                    "problem (for example, cooking ingredient substitutions), or explore a covered topic."
                ) if not results else None,
            }
        else:
            result = await validation(repo, run_id, data, idea, profile)
            if result is None:
                return
            result.update(idea_id=data["idea_id"], version=data["version"])
            version_row = repo.one(db.versions, idea_id=data["idea_id"], version=data["version"])
            repo.change(db.versions, {"id": version_row["id"]}, result=result)
        checkpoint(repo, run_id, data, "complete")
        repo.change(db.runs, {"id": run_id}, status="completed", result=result, updated_at=now())
        repo.trace(run_id, "orchestrator", "decision", decision="completed")
    except BudgetExceeded as exc:
        data["approval_request"] = {
            "reason": str(exc),
            "current_limits": data["limits"],
            "proposed_limits": {
                "cost": min(10, max(0.02, data["limits"]["cost"] * 2)),
                "tokens": min(100000, data["limits"]["tokens"] * 2),
                "steps": min(200, data["limits"]["steps"] * 2),
                "pages": min(200, max(1, data["limits"]["pages"] * 2)),
            },
        }
        checkpoint(repo, run_id, data, "approval")
        repo.change(db.runs, {"id": run_id}, status="waiting_approval")
        repo.trace(
            run_id, "orchestrator", "decision", decision="budget_pause", output=data["approval_request"]
        )
    except asyncio.CancelledError:
        repo.change(db.runs, {"id": run_id}, status="queued", updated_at=now())
        raise
    except Exception as exc:
        # Do not leak provider headers or secrets to browser error messages.
        repo.change(
            db.runs,
            {"id": run_id},
            status="failed",
            error=f"{type(exc).__name__}: workflow step failed",
            updated_at=now(),
        )
        repo.trace(run_id, "orchestrator", "decision", decision="failed", error=type(exc).__name__)


async def worker(repo: Repository):
    while True:
        for stale in repo.many(db.runs, status="running"):
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(stale["updated_at"])).total_seconds()
            if age > 900:
                recovered = repo.change(
                    db.runs,
                    {"id": stale["id"], "status": "running", "updated_at": stale["updated_at"]},
                    status="queued",
                    updated_at=now(),
                )
                if recovered:
                    if stale["reserved"] > 0:
                        repo.settle(stale["id"], stale["reserved"], stale["reserved"])
                    repo.trace(
                        stale["id"],
                        "orchestrator",
                        "decision",
                        decision="recovered_stale_run",
                        note="Unknown in-flight provider charges conservatively retained; completed checkpoints reused.",
                    )
        queued = repo.many(db.runs, status="queued")
        if queued:
            # Bounded run concurrency. Each run independently parallelises its scorers.
            await asyncio.gather(*(execute(repo, r["id"]) for r in queued[:2]))
        await asyncio.sleep(0.5)
