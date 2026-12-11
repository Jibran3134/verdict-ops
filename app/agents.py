"""M7-M10/M12 roles. Every role is independently callable in distributed mode."""

import asyncio
import hashlib
import json
import os
import time
from pathlib import Path

import httpx

from app import retrieval, tools
from app.db import BudgetExceeded, Repository, cards
from app.schemas import Dimension, DimensionScore, IdeaInput, Profile
from app.scoring_context import SCORING_CONTEXT_VERSION

ROOT = Path(__file__).resolve().parent.parent
GROUPS = {
    "demand": [Dimension.demand_pain],
    "competition": [Dimension.competition, Dimension.differentiation],
    "feasibility": [Dimension.feasibility, Dimension.learning],
    "risk": [Dimension.risk],
}


async def call(repo: Repository, role: str, path: str, payload: dict):
    if os.getenv("SERVICE_MODE", "local") == "distributed":
        url = os.getenv(role.upper() + "_URL", f"http://{role}:8000")
        # A scorer group can run two dimensions, each with two local attempts
        # (200s) and two hosted attempts (including bounded quota backoff). Its caller must outlive that
        # bounded retry/fallback work; the validator waits for all four groups.
        timeout = 1500 if role == "scorer" and path == "/score" else 120
        if role == "tools" and path == "/model":
            timeout = 240
        if role == "ideation" and path == "/generate":
            timeout = 900
        if role == "validators" and path == "/validate":
            timeout = 1560
        async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
            response = await client.post(
                url + path, json=payload, headers={"X-Internal-Token": os.environ["INTERNAL_TOKEN"]}
            )
            if response.status_code == 402:
                raise BudgetExceeded(response.json().get("detail", "Budget exceeded"))
            response.raise_for_status()
            return response.json()
    if role == "kb":
        if path == "/status":
            from app import embeddings

            return {"semantic_embeddings": embeddings.enabled(), "total_cards": len(repo.many(cards))}
        if path == "/index":
            from app import embeddings

            return {"indexed": embeddings.index(repo) if embeddings.enabled() else 0}
        return retrieval.search(repo, **payload)
    if role == "ingestion":
        from app.schemas import CardInput

        return {"added": repo.upsert_card(CardInput.model_validate(payload).model_dump(mode="json"))}
    if role == "scouts":
        from jobs.ingest import ingest

        results = []
        for source in payload.get("sources", ["hackernews", "github", "stackexchange"]):
            results.append(
                await ingest(
                    repo, source, min(20, payload.get("limit", 5)), payload.get("run_id"), payload.get("query")
                )
            )
        return {"sources": results}
    if role == "agentops":
        if path == "/drift":
            from app import db
            from jobs.evaluate import drift_report

            history = sorted(repo.many(db.reports, kind="drift"), key=lambda row: row["created_at"])
            return {
                "latest": history[-1]["data"] if history else drift_report(repo),
                "recorded_reports": len(history),
            }
        from app.agentops import summary

        return summary(repo, **payload)
    if role == "analyst":
        return retrieval.trends(repo)
    if role == "tools":
        if path == "/model":
            return await tools.model_call(repo, payload)
        return await tools.fetch(repo, **payload)
    if role == "scorer":
        return await score_group(repo, payload)
    if role == "validators":
        return await validate_scores(repo, payload)
    if role == "critic":
        return retrieval.check_claim(repo, **payload)
    if role == "ideation":
        return await ideate(repo, payload)
    if role == "verdict":
        from app.schemas import VerdictInput
        from app.verdict import decide

        return decide(VerdictInput.model_validate(payload))
    raise ValueError(f"Unknown service role {role}")


def feature_scores(group: str, idea: IdeaInput, profile: Profile, evidence: list[dict]) -> dict:
    """Transparent bootstrap baseline. Never represents itself as a fine-tuned model."""
    ids = [e["evidence_id"] for e in evidence[:6]]
    sources = len({e["independent_key"] for e in evidence})
    products = [e for e in evidence if e.get("kind") == "product"]
    pains = [e for e in evidence if e.get("kind") in ("question", "complaint")]
    skill_overlap = len({s.lower() for s in idea.required_skills} & {s.lower() for s in profile.skills})
    values = {
        Dimension.demand_pain: min(4, 1 + len(pains) * 0.5),
        Dimension.competition: max(0.5, 4 - len(products) * 0.4),
        Dimension.differentiation: None,
        Dimension.feasibility: min(5, 5 * profile.available_hours / max(1, (idea.estimated_hours or 0) * 1.4))
        if idea.estimated_hours
        else None,
        Dimension.risk: None,
        Dimension.learning: min(4, 2 + skill_overlap * 0.5) if idea.required_skills else None,
    }
    results = []
    for dimension in GROUPS[group]:
        score = values[dimension] if ids else None
        results.append(
            DimensionScore(
                dimension=dimension,
                score=round(score, 2) if score is not None else None,
                confidence=0.55 if score is not None else 0,
                evidence_ids=ids if score is not None else [],
                features={
                    "independent_sources": sources,
                    "products": len(products),
                    "pain_items": len(pains),
                },
                reason="Computed baseline from retrieved metadata and user profile; uncalibrated."
                if score is not None
                else "This dimension requires a configured model assessment; baseline abstains.",
            ).model_dump(mode="json")
        )
    return {
        "scores": results,
        "risk_assessed": False,
        "duplicate_assessed": False,
        "risk_blocker": None,
        "duplicate_product": None,
        "mode": "features",
    }


async def score_group(repo: Repository, payload: dict) -> dict:
    from app.scoring import score_dimensions

    return await score_dimensions(repo, payload)


async def validate_scores(repo: Repository, payload: dict) -> dict:
    async def worker(group):
        fingerprint = hashlib.sha256(
            json.dumps(
                {
                    **payload,
                    "group": group,
                    "model_mode": os.getenv("MODEL_MODE", "features"),
                    "model_version": os.getenv("MODEL_VERSION", "v1"),
                    "scoring_context_version": SCORING_CONTEXT_VERSION,
                    "hosted_model": os.getenv("HOSTED_MODEL", ""),
                    "local_model": os.getenv("LOCAL_MODEL_NAME", ""),
                    "rubrics": {
                        d.value: (ROOT / "rubrics" / f"{d.value}.json").read_text(encoding="utf-8")
                        for d in GROUPS[group]
                    },
                },
                sort_keys=True,
            ).encode()
        ).hexdigest()
        key = "scorer-step:" + fingerprint
        saved = repo.cache_get(key)
        if saved is not None:
            repo.trace(
                payload["run_id"], group + "_scorer", "decision", decision="checkpoint_reused", cache_hit=True
            )
            return saved
        repo.trace(payload["run_id"], group + "_scorer", "decision", decision="started")
        started = time.perf_counter()
        result = await call(repo, "scorer", "/score", {**payload, "group": group})
        repo.cache_set(key, result)
        repo.trace(
            payload["run_id"],
            group + "_scorer",
            "decision",
            decision="completed",
            output=result,
            latency_ms=round((time.perf_counter() - started) * 1000),
        )
        return result

    if os.getenv("MODEL_MODE", "features") == "features":
        results = await asyncio.gather(*(worker(g) for g in GROUPS), return_exceptions=True)
        # gather waits for all siblings before a budget pause: no calls continue behind the approval prompt.
        budget_errors = [r for r in results if isinstance(r, BudgetExceeded)]
        if budget_errors:
            raise budget_errors[0]
    else:
        # Local CPU inference handles one generation at a time and hosted fallback
        # shares tight provider TPM limits; serialize groups to avoid self-inflicted 503/429 bursts.
        results = []
        for group in GROUPS:
            try:
                results.append(await worker(group))
            except BudgetExceeded:
                raise
            except Exception as exc:
                results.append(exc)
    scores, assessment = [], {}
    for group, result in zip(GROUPS, results):
        if isinstance(result, BaseException):
            repo.trace(
                payload["run_id"], group + "_scorer", "decision", error=str(result), decision="abstained"
            )
            scores.extend(
                DimensionScore(dimension=d, reason="Scorer failed; no invented score.").model_dump(
                    mode="json"
                )
                for d in GROUPS[group]
            )
            continue
        scores.extend(result["scores"])
        if group == "risk":
            assessment.update(
                risk_assessed=result.get("risk_assessed", False), risk_blocker=result.get("risk_blocker")
            )
        if group == "competition":
            assessment.update(
                duplicate_assessed=result.get("duplicate_assessed", False),
                duplicate_product=result.get("duplicate_product"),
            )
    return {"scores": scores, **assessment}


async def ideate(repo: Repository, payload: dict) -> dict:
    """Keep the offline baseline explicit; configured models use a bounded debate."""
    if os.getenv("MODEL_MODE", "features") != "features":
        from app.discovery import debate

        return await debate(repo, payload)
    evidence = payload["evidence"]
    profile = Profile.model_validate(payload["profile"])
    run_id = payload["run_id"]
    candidates, dropped = [], []
    gaps = [e for e in evidence if e.get("kind") in ("question", "complaint")]
    repo.trace(run_id, "gap_analyst", "decision", decision="identified_gaps", count=len(gaps))
    for gap in gaps[:3]:
        title = "Focused tool: " + gap["name"][:95]
        candidate = {
            "title": title,
            "description": f"Build a small, focused tool for the problem described in {gap['name']}. "
            f"Evidence excerpt: {gap['quote'][:350]}. Start with one workflow for one user group.",
            "niche": payload.get("niche", ""),
            "estimated_hours": None,
            "required_skills": profile.skills[:2],
            "gap_evidence_ids": [gap["evidence_id"]],
            "needs_effort_estimate": True,
        }
        # Skeptic may defeat a candidate only with supporting evidence, never assertion alone.
        duplicates = [
            e
            for e in evidence
            if e["kind"] == "product"
            and len(set(retrieval.words(gap["name"])) & set(retrieval.words(e["name"]))) >= 4
        ]
        objection = (
            {"claim": duplicates[0]["quote"][:150], "evidence_ids": [duplicates[0]["evidence_id"]]}
            if duplicates
            else None
        )
        if objection:
            checked = await call(repo, "critic", "/check", objection)
            repo.trace(run_id, "skeptic", "decision", decision="objection", output={**objection, **checked})
            # Overlap alone does not establish feature equivalence: mark for review, do not pretend a defeat.
            candidate["skeptic_note"] = "Related product found; differentiation needs assessment."
        repo.trace(run_id, "ideator", "decision", decision="proposed", output=candidate)
        candidates.append(candidate)
    return {
        "candidates": candidates,
        "dropped": dropped,
        "rounds": 1,
        "note": "Candidates require an effort estimate before a final verdict; no gaps means no invented ideas.",
    }
