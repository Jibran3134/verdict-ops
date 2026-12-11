import asyncio
import json

import pytest

from app import agents, db, scoring
from app.schemas import Dimension, DimensionScore, IdeaInput, Profile
from app.score_guard import ScoreContractError, validate_score_consistency
from tests.test_agents import run_payload


def score(dimension, evidence_ids, reason="Supported assessment", value=3):
    if isinstance(evidence_ids, str):
        evidence_ids = [evidence_ids]
    return DimensionScore(
        dimension=dimension,
        score=value,
        confidence=0.7,
        evidence_ids=evidence_ids,
        reason=reason,
    )


def test_demand_requires_problem_evidence(repo):
    payload = run_payload(repo)
    idea = IdeaInput.model_validate(payload["idea"])
    profile = Profile.model_validate(payload["profile"])
    product = next(e for e in payload["evidence"] if e["kind"] == "product")
    question = next(e for e in payload["evidence"] if e["kind"] == "question")

    with pytest.raises(ScoreContractError, match="demand_without_problem_evidence"):
        validate_score_consistency(score(Dimension.demand_pain, product["evidence_id"]),
                                   payload["evidence"], idea, profile)
    validate_score_consistency(score(Dimension.demand_pain, question["evidence_id"]),
                               payload["evidence"], idea, profile)


def test_market_dimensions_require_product_evidence(repo):
    payload = run_payload(repo)
    idea = IdeaInput.model_validate(payload["idea"])
    profile = Profile.model_validate(payload["profile"])
    question = next(e for e in payload["evidence"] if e["kind"] == "question")
    product = next(e for e in payload["evidence"] if e["kind"] == "product")

    with pytest.raises(ScoreContractError, match="market_score_without_product_evidence"):
        validate_score_consistency(score(Dimension.competition, question["evidence_id"]),
                                   payload["evidence"], idea, profile)
    with pytest.raises(ScoreContractError, match="competition_evidence_undercovered"):
        validate_score_consistency(score(Dimension.competition, product["evidence_id"]),
                                   payload["evidence"], idea, profile)
    product_ids = [e["evidence_id"] for e in payload["evidence"] if e["kind"] == "product"]
    validate_score_consistency(score(Dimension.competition, product_ids[:2]),
                               payload["evidence"], idea, profile)
    with pytest.raises(ScoreContractError, match="high_competition_score_undercovered"):
        validate_score_consistency(score(Dimension.competition, product_ids[:2], value=4),
                                   payload["evidence"], idea, profile)
    validate_score_consistency(score(Dimension.competition, product_ids[:3], value=4),
                               payload["evidence"], idea, profile)
    with pytest.raises(ScoreContractError, match="competition_reason_claims_none_but_score_is_lower"):
        validate_score_consistency(
            score(Dimension.competition, product_ids[:3], "No direct competitors were identified.", value=4),
            payload["evidence"], idea, profile,
        )


def test_numeric_score_cannot_say_evidence_is_inadequate(repo):
    payload = run_payload(repo)
    idea = IdeaInput.model_validate(payload["idea"])
    profile = Profile.model_validate(payload["profile"])
    question = next(e for e in payload["evidence"] if e["kind"] == "question")
    answer = score(Dimension.demand_pain, question["evidence_id"],
                   "The supplied evidence does not support a reliable score.")

    with pytest.raises(ScoreContractError, match="reason_says_evidence_is_inadequate"):
        validate_score_consistency(answer, payload["evidence"], idea, profile)


def test_customer_claim_requires_customer_language_in_cited_evidence(repo):
    payload = run_payload(repo)
    idea = IdeaInput.model_validate(payload["idea"])
    profile = Profile.model_validate(payload["profile"])
    product = next(e for e in payload["evidence"] if e["kind"] == "product")
    answer = score(Dimension.differentiation, product["evidence_id"],
                   "Multiple independent customers support the idea.", value=3)

    with pytest.raises(ScoreContractError, match="customer_claim_uncited"):
        validate_score_consistency(answer, payload["evidence"], idea, profile)


def test_risk_cannot_be_scored_when_reason_says_unassessed(repo):
    payload = run_payload(repo)
    idea = IdeaInput.model_validate(payload["idea"])
    profile = Profile.model_validate(payload["profile"])
    citation = payload["evidence"][0]["evidence_id"]
    answer = score(Dimension.risk, citation, "The explicit risk assessment is null.")

    with pytest.raises(ScoreContractError, match="risk_reason_says_unassessed"):
        validate_score_consistency(answer, payload["evidence"], idea, profile)


def test_risk_absence_of_evidence_is_not_clearance(repo):
    payload = run_payload(repo)
    idea = IdeaInput.model_validate(payload["idea"])
    profile = Profile.model_validate(payload["profile"])
    citation = payload["evidence"][0]["evidence_id"]
    answer = score(
        Dimension.risk,
        citation,
        "No evidence of legal or safety blockers, privacy concerns, or platform dependencies; "
        "the idea poses no material risk.",
        value=5,
    )

    with pytest.raises(ScoreContractError, match="risk_absence_mistaken_for_clearance"):
        validate_score_consistency(answer, payload["evidence"], idea, profile)


def test_feasibility_rejects_false_hours_comparison_but_accepts_correct_one(repo):
    payload = run_payload(repo)
    idea = IdeaInput.model_validate({**payload["idea"], "estimated_hours": 48})
    profile = Profile.model_validate(payload["profile"])
    citation = payload["evidence"][0]["evidence_id"]
    bad = score(Dimension.feasibility, citation,
                "The estimate of 48 hours exceeds the available 60 hours.")
    good = score(Dimension.feasibility, citation,
                 "The estimate of 48 hours is within the available 60 hours.")

    with pytest.raises(ScoreContractError, match="feasibility_reason_has_false_hours_comparison"):
        validate_score_consistency(bad, payload["evidence"], idea, profile)
    validate_score_consistency(good, payload["evidence"], idea, profile)


def test_feasibility_rejects_budget_to_hours_unit_comparison(repo):
    payload = run_payload(repo)
    idea = IdeaInput.model_validate({**payload["idea"], "estimated_hours": 48})
    profile = Profile.model_validate(payload["profile"])
    citation = payload["evidence"][0]["evidence_id"]
    answer = score(Dimension.feasibility, citation,
                   "The budget only covers 5% of the estimated hours.")

    with pytest.raises(ScoreContractError, match="feasibility_reason_mixes_budget_and_hours"):
        validate_score_consistency(answer, payload["evidence"], idea, profile)


def test_scoring_retries_false_feasibility_claim_with_fixed_guidance(repo, monkeypatch):
    payload = run_payload(repo)
    payload["idea"]["estimated_hours"] = 48
    monkeypatch.setenv("MODEL_MODE", "hosted")
    messages = []
    citation = payload["evidence"][0]["evidence_id"]

    async def recorded(repo, role, path, body):
        messages.append(body["messages"])
        dimension = body["dimension"]
        reason = (
            "The estimate of 48 hours exceeds the available 60 hours."
            if dimension == Dimension.feasibility.value and len(messages) == 1
            else "Supported assessment from the supplied inputs."
        )
        return {
            "text": json.dumps({
                "dimension": dimension,
                "score": 3,
                "confidence": 0.7,
                "evidence_ids": [citation],
                "reason": reason,
                "rubric_version": "v1",
                "features": {},
            }),
            "model": "fixture",
        }

    monkeypatch.setattr(agents, "call", recorded)
    result = asyncio.run(scoring.score_dimensions(repo, {**payload, "group": "feasibility"}))
    assert [row["dimension"] for row in result["scores"]] == ["feasibility", "learning"]
    assert result["scores"][0]["score"] == 3
    assert len(messages) == 3
    assert "Recheck estimated_hours against available_hours" in messages[1][-1]["content"]


def test_run_payload_contains_distinct_problem_and_product_evidence(repo):
    payload = run_payload(repo)
    assert {e["kind"] for e in payload["evidence"]} >= {"question", "product"}


def test_scoring_context_version_invalidates_cached_group_scores(repo, monkeypatch):
    payload = run_payload(repo)
    monkeypatch.setenv("MODEL_MODE", "local")
    calls = 0

    async def recorded(repo, role, path, body):
        nonlocal calls
        calls += 1
        return {
            "scores": [
                {
                    "dimension": dimension.value,
                    "score": 3,
                    "confidence": 0.7,
                    "evidence_ids": [payload["evidence"][0]["evidence_id"]],
                    "reason": "Fixture score",
                }
                for dimension in agents.GROUPS[body["group"]]
            ],
            "risk_assessed": body["group"] == "risk",
            "duplicate_assessed": body["group"] == "competition",
        }

    monkeypatch.setattr(agents, "call", recorded)
    asyncio.run(agents.validate_scores(repo, payload))
    assert calls == 4
    asyncio.run(agents.validate_scores(repo, payload))
    assert calls == 4
    monkeypatch.setattr(agents, "SCORING_CONTEXT_VERSION", "evidence-aligned-guard-v5")
    asyncio.run(agents.validate_scores(repo, payload))
    assert calls == 8
