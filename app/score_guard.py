"""Deterministic checks for factual and citation consistency in model scores."""

import re

from app.schemas import Dimension


class ScoreContractError(ValueError):
    """A syntactically valid score conflicts with its evidence or supplied facts."""


_INADEQUATE_EVIDENCE = re.compile(
    r"\b(?:insufficient evidence|evidence is inadequate|missing critical information|"
    r"no concrete (?:evidence|context|example)|does not support|do not support|"
    r"cannot reliably|cannot distinguish|requires independent verification|"
    r"too brief for a reliable|assessment is incomplete|assessment is not complete|"
    r"assessment is not complete|not enough evidence)\b",
    re.IGNORECASE,
)
_HOURS_EXCEED = re.compile(
    r"\b(?P<estimate>\d+(?:\.\d+)?)\s*(?:total\s*)?hours?\b"
    r"[^.!?]{0,60}\b(?:exceeds?|is greater than|greater than|is more than|more than)\b"
    r"[^.!?]{0,30}\b(?:available\s+)?(?P<available>\d+(?:\.\d+)?)\s*hours?\b",
    re.IGNORECASE,
)
_RISK_UNASSESSED = re.compile(
    r"\b(?:assessment is null|assessment is incomplete|not assessed|human judgment|"
    r"human review required)\b",
    re.IGNORECASE,
)
_RISK_ABSENCE_IS_CLEARANCE = re.compile(
    r"\b(?:no evidence|no indication|nothing in the evidence)\b"
    r"[^.!?]{0,120}\b(?:risk|concern|blocker|issue|threat)s?\b|"
    r"\bposes? no (?:material )?risks?\b|\bno material (?:risk|concern|issue)s?\b",
    re.IGNORECASE,
)
_HOURS_BUDGET_MIX = re.compile(
    r"\b(?:budget|dollars?|usd)\b[^.!?]{0,50}\b\d+(?:\.\d+)?%\s*"
    r"(?:of\s+)?(?:the\s+)?(?:estimated\s+|available\s+)?hours?\b",
    re.IGNORECASE,
)
_CUSTOMER_CLAIM = re.compile(
    r"\b(?:multiple|many|independent)\s+customers?\b|"
    r"\bcustomers?\s+(?:support|validate|prefer|pay for|choose)\b",
    re.IGNORECASE,
)
_NO_DIRECT_COMPETITOR = re.compile(
    r"\bno\s+(?:clear\s+|strong\s+)?direct\s+competitors?\b|"
    r"\bno competitors? (?:are|were) (?:cited|identified|found)\b",
    re.IGNORECASE,
)


def validate_score_consistency(score, evidence: list[dict], idea, profile) -> None:
    """Reject numeric scores contradicted by their reason or lacking suitable citations.

    A rejected answer is retried by the caller and ultimately becomes an abstention if
    the scorer repeats it. This deliberately favors an explicit unknown over a
    persuasive sounding, internally inconsistent number.
    """
    if score.score is None:
        return

    if not score.evidence_ids:
        raise ScoreContractError("numeric_without_citations")

    by_id = {item["evidence_id"]: item for item in evidence}
    cited = [by_id[item] for item in score.evidence_ids]
    if score.dimension == Dimension.demand_pain and not any(
        item.get("kind") in ("question", "complaint") for item in cited
    ):
        raise ScoreContractError("demand_without_problem_evidence")
    if score.dimension in (Dimension.competition, Dimension.differentiation) and not any(
        item.get("kind") == "product" for item in cited
    ):
        raise ScoreContractError("market_score_without_product_evidence")

    products = [item for item in cited if item.get("kind") == "product"]
    independent_products = {item.get("independent_key") for item in products}
    product_platforms = {item.get("source") for item in products}
    if score.dimension == Dimension.competition:
        if len(independent_products) < 2:
            raise ScoreContractError("competition_evidence_undercovered")
        if score.score >= 4 and (len(independent_products) < 3 or len(product_platforms) < 2):
            raise ScoreContractError("high_competition_score_undercovered")
        if score.score >= 5 and (len(independent_products) < 5 or len(product_platforms) < 3):
            raise ScoreContractError("no_competitor_claim_undercovered")
    if score.dimension == Dimension.differentiation and score.score >= 4:
        if len(independent_products) < 3 or len(product_platforms) < 2:
            raise ScoreContractError("high_differentiation_score_undercovered")

    reason = score.reason or ""
    if (
        score.dimension == Dimension.competition
        and score.score < 5
        and _NO_DIRECT_COMPETITOR.search(reason)
    ):
        raise ScoreContractError("competition_reason_claims_none_but_score_is_lower")
    if _INADEQUATE_EVIDENCE.search(reason):
        raise ScoreContractError("reason_says_evidence_is_inadequate")
    if _CUSTOMER_CLAIM.search(reason) and not any(
        re.search(r"\bcustomers?\b", (item.get("quote") or ""), re.IGNORECASE) for item in cited
    ):
        raise ScoreContractError("customer_claim_uncited")

    if score.dimension == Dimension.risk and _RISK_UNASSESSED.search(reason):
        raise ScoreContractError("risk_reason_says_unassessed")
    if score.dimension == Dimension.risk and _RISK_ABSENCE_IS_CLEARANCE.search(reason):
        raise ScoreContractError("risk_absence_mistaken_for_clearance")

    if score.dimension == Dimension.feasibility and idea.estimated_hours is not None:
        if _HOURS_BUDGET_MIX.search(reason):
            raise ScoreContractError("feasibility_reason_mixes_budget_and_hours")
        for match in _HOURS_EXCEED.finditer(reason):
            estimate = float(match.group("estimate"))
            available = float(match.group("available"))
            if estimate <= available:
                raise ScoreContractError("feasibility_reason_has_false_hours_comparison")


def retry_guidance(error: ScoreContractError) -> str:
    """Return fixed, trusted guidance for a rejected score; never echo model text."""
    guidance = {
        "numeric_without_citations": (
            "The previous numeric score had no citations. Cite supplied evidence IDs that support it, "
            "or abstain with score:null, confidence:0, evidence_ids:[]."
        ),
        "demand_without_problem_evidence": (
            "Demand must cite question or complaint evidence. Product announcements do not establish pain. "
            "If no supplied problem evidence supports a score, abstain."
        ),
        "market_score_without_product_evidence": (
            "Competition and differentiation must cite at least one supplied product record. "
            "Questions establish problems, not competing products. Otherwise abstain."
        ),
        "competition_evidence_undercovered": (
            "A competition score needs at least two independent product records. If the supplied evidence "
            "does not provide them, abstain."
        ),
        "high_competition_score_undercovered": (
            "A competition score of 4 or 5 needs at least three independent product records across two "
            "platforms. Do not infer few competitors from a narrow sample; otherwise abstain."
        ),
        "no_competitor_claim_undercovered": (
            "A score of 5 requires at least five independent product records across three platforms and "
            "adequate coverage of the stated niche. Otherwise abstain."
        ),
        "competition_reason_claims_none_but_score_is_lower": (
            "Your reason says no direct competitor was identified, which conflicts with a score below 5. "
            "Only use 5 when at least five product records across three platforms adequately cover the "
            "niche; otherwise abstain."
        ),
        "high_differentiation_score_undercovered": (
            "A differentiation score of 4 or 5 needs at least three independent product records across "
            "two platforms to compare against. Otherwise abstain."
        ),
        "customer_claim_uncited": (
            "Do not claim that customers support, validate, or prefer the idea unless the cited excerpts "
            "explicitly identify customers. Remove the claim or abstain."
        ),
        "reason_says_evidence_is_inadequate": (
            "Your reason states that evidence is inadequate. A numeric score conflicts with that reason; "
            "abstain with score:null, confidence:0, evidence_ids:[]."
        ),
        "risk_reason_says_unassessed": (
            "An unassessed risk cannot receive a numeric score. Assess the supplied evidence explicitly "
            "or abstain with score:null, confidence:0, evidence_ids:[]."
        ),
        "risk_absence_mistaken_for_clearance": (
            "Absence of risk evidence is not evidence of no risk. Assess identified risks and mitigations "
            "from the supplied idea and relevant citations, or abstain with score:null, confidence:0, "
            "evidence_ids:[]."
        ),
        "feasibility_reason_has_false_hours_comparison": (
            "Recheck estimated_hours against available_hours in computed_features. Do not state that an "
            "estimate is greater than the available hours unless the supplied numbers confirm it. "
            "If you cannot assess feasibility, abstain."
        ),
        "feasibility_reason_mixes_budget_and_hours": (
            "Do not compare dollars or budget percentages directly with hours. Assess the supplied time, "
            "skills, and compute separately."
        ),
    }
    return guidance[error.args[0]]
