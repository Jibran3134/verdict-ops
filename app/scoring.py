"""Atomic M10 dimension scoring; M9 groups these calls into four validation agents."""

import asyncio
import json
import os

import httpx

from app.db import BudgetExceeded, Repository
from app.score_guard import ScoreContractError, retry_guidance, validate_score_consistency
from app.schemas import DimensionScore, IdeaInput, Profile

async def score_dimensions(repo: Repository, payload: dict) -> dict:
    from app.agents import GROUPS, call, feature_scores

    group = payload["group"]
    if group not in GROUPS:
        raise ValueError("Unknown scorer group")
    idea = IdeaInput.model_validate(payload["idea"])
    profile = Profile.model_validate(payload["profile"])
    evidence, run_id = payload["evidence"], payload["run_id"]
    mode = os.getenv("MODEL_MODE", "features")
    if mode == "features":
        repo.reserve(run_id)
        return feature_scores(group, idea, profile, evidence)
    computed = {
        s["dimension"]: s["features"] for s in feature_scores(group, idea, profile, evidence)["scores"]
    }
    scores, gate_assessments = [], []
    for dimension in GROUPS[group]:
        from app.scoring_context import scoring_messages

        messages = scoring_messages(dimension, idea, profile, evidence, computed[dimension.value])
        answer = None
        for current_mode in [mode] + (["hosted"] if mode == "local" else []):
            provider_messages = messages
            if current_mode == "hosted":
                # Keep adapter prompts unchanged. Hosted fallback needs explicit
                # field types and the exact requested dimension, not an alias.
                provider_messages = [dict(message) for message in messages]
                provider_messages[0]["content"] += (
                    f" OUTPUT CONTRACT: dimension must be exactly '{dimension.value}'. "
                    "Return only a JSON object. features must be an object (use {}), never an array. "
                    "Every non-null score MUST cite at least one supplied evidence_id in evidence_ids "
                    "(never return a numeric score with evidence_ids:[]). "
                    "For abstention use score:null, confidence:0, evidence_ids:[]. "
                    "Use only supplied evidence IDs and rubric_version:'v1'. "
                    "Questions demonstrate problems, not direct competing products. "
                    "Do not invent market coverage or competitor absence."
                )
            for attempt in range(2):
                try:
                    response = await call(
                        repo,
                        "tools",
                        "/model",
                        {"run_id": run_id, "mode": current_mode, "messages": provider_messages,
                         "max_tokens": 650, "dimension": dimension.value},
                    )
                    parsed = json.loads(response["text"])
                    if not isinstance(parsed, dict):
                        raise ValueError("Expected a dimension-score JSON object")
                    assessment = parsed.pop("assessment", None) or {}
                    if not isinstance(assessment, dict):
                        raise ValueError("Assessment must be an object")
                    for field in ("risk_blocker", "duplicate_product", "claim"):
                        if assessment.get(field) is not None and not isinstance(assessment[field], str):
                            raise ValueError("Assessment findings must be text")
                    # Accept the same single-score contract used in fine-tuning data.
                    # A one-item envelope is accepted for OpenAI-compatible provider adapters.
                    if "scores" in parsed:
                        if len(parsed["scores"]) != 1:
                            raise ValueError("Expected one dimension score")
                        parsed = parsed["scores"][0]
                    score = DimensionScore.model_validate(parsed)
                    if score.rubric_version != "v1":
                        raise ValueError("Scorer used an unregistered rubric version")
                    if score.dimension != dimension or not set(score.evidence_ids) <= {
                        e["evidence_id"] for e in evidence
                    }:
                        raise ValueError("Wrong dimension or unknown evidence IDs")
                    if score.score is None and (score.confidence != 0 or score.evidence_ids):
                        raise ValueError("Abstention must have zero confidence and no citations")
                    validate_score_consistency(score, evidence, idea, profile)
                    score.model = response["model"]
                    score.features = computed[dimension.value]
                    if assessment.get("risk_blocker") or assessment.get("duplicate_product"):
                        verified = await call(
                            repo,
                            "critic",
                            "/check",
                            {"claim": assessment.get("claim", ""), "evidence_ids": score.evidence_ids},
                        )
                        if not verified["supported"]:
                            assessment = {}
                    answer = score.model_dump(mode="json")
                    gate_assessments.append(assessment)
                    break
                except BudgetExceeded:
                    raise
                except (ValueError, KeyError, TypeError, httpx.HTTPError) as exc:
                    repo.trace(
                        run_id,
                        group + "_scorer",
                        "decision",
                        decision="retry_or_fallback",
                        model=current_mode,
                        retries=attempt,
                        error=type(exc).__name__,
                    )
                    if attempt == 0 and isinstance(exc, ScoreContractError):
                        provider_messages = [
                            *provider_messages,
                            {"role": "system", "content": retry_guidance(exc)},
                        ]
                    await asyncio.sleep(0)
            if answer is not None:
                break
        scores.append(
            answer
            or DimensionScore(
                dimension=dimension, reason="Model unavailable, unsupported, or invalid after retry/fallback."
            ).model_dump(mode="json")
        )
    assessed = all(s["score"] is not None for s in scores)
    return {
        "scores": scores,
        "mode": mode,
        "risk_assessed": group == "risk" and assessed,
        "duplicate_assessed": group == "competition" and assessed,
        "risk_blocker": next((g["risk_blocker"] for g in gate_assessments if g.get("risk_blocker")), None),
        "duplicate_product": next(
            (g["duplicate_product"] for g in gate_assessments if g.get("duplicate_product")), None
        ),
    }
