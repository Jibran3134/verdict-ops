"""M11. Pure deterministic rules. No model or network dependencies."""

import json
from pathlib import Path
from typing import Any

from app.schemas import DIMENSIONS, Dimension, VerdictInput, VerdictOutput

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "verdict.json"


def load_config() -> dict[str, Any]:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if not 0 <= config["T_no"] < config["T_go"] <= 100:
        raise ValueError("Invalid verdict thresholds")
    if not 0 <= config["floor"] <= 5 or not 0 <= config["minimum_confidence"] <= 1:
        raise ValueError("Invalid floor or confidence threshold")
    for weights in config["weights"].values():
        if len(weights) != 6 or min(weights) <= 0 or abs(sum(weights) - 100) > 1e-8:
            raise ValueError("Six positive weights must sum to 100")
    return config


def classify(scores: list[float], weights: list[float], config: dict) -> tuple[str, float]:
    total = sum(w * s for w, s in zip(weights, scores)) / 5
    if total < config["T_no"]:
        return "NO-GO", total
    if total >= config["T_go"] and min(scores[:5]) >= config["floor"]:
        return "GO", total
    return "PIVOT", total


def decide(payload: VerdictInput, config: dict | None = None, sensitivity: bool = True) -> dict:
    result = _decide(payload, config, sensitivity)
    return VerdictOutput.model_validate(result).model_dump(mode="json")


def _decide(payload: VerdictInput, config: dict | None = None, sensitivity: bool = True) -> dict:
    cfg = config or load_config()
    mapping = {s.dimension: s.model_copy(deep=True) for s in payload.scores}
    applied = {d: 0 for d in DIMENSIONS}
    for objection in payload.objections:
        dimension_score = mapping.get(objection.dimension)
        if (
            objection.accepted
            and objection.evidence_ids
            and dimension_score
            and dimension_score.score is not None
        ):
            if applied[objection.dimension] < 2:
                dimension_score.score = max(0, dimension_score.score - 0.5)
                dimension_score.confidence = max(0, dimension_score.confidence - 0.1)
                applied[objection.dimension] += 1
    weights = list(cfg["weights"][payload.goal])
    g = payload.gates
    gates: dict[str, dict] = {}
    result: dict = {
        "verdict": "INSUFFICIENT_EVIDENCE",
        "stability": "STABLE",
        "score": None,
        "confidence": 0,
        "gates": gates,
        "scores": [mapping[d].model_dump(mode="json") for d in DIMENSIONS if d in mapping],
        "weights": dict(zip([d.value for d in DIMENSIONS], weights)),
        "thresholds": {k: cfg[k] for k in ("T_go", "T_no", "floor")},
        "versions": {"engine": cfg["version"], "rubrics": "v1"},
        "sensitivity": {"runs": 0, "flipped": 0, "changes": []},
        "what_would_make_go": [],
        "blocking_requirements": [],
        "reason": "",
    }

    def stop(verdict: str, reason: str) -> dict:
        result.update(verdict=verdict, reason=reason)
        result["blocking_requirements"] = [reason]
        for name in ("evidence", "feasibility", "risk", "duplicate"):
            gates.setdefault(name, {"status": "not_checked", "reason": "Earlier gate stopped evaluation"})
        return result

    enough = g.independent_sources >= 3 and g.platforms >= 2
    gates["evidence"] = {
        "status": "pass" if enough else "fail",
        "reason": f"{g.independent_sources} independent sources across {g.platforms} platforms",
    }
    if not enough:
        return stop(
            "INSUFFICIENT_EVIDENCE", "Need at least 3 independent sources across at least 2 platforms."
        )
    if g.estimated_hours is None:
        gates["feasibility"] = {"status": "unknown", "reason": "Build effort has not been estimated"}
        return stop("INSUFFICIENT_EVIDENCE", "Provide an estimated build effort to assess feasibility.")
    fits = g.estimated_hours <= g.available_hours
    gates["feasibility"] = {
        "status": "pass" if fits else "fail",
        "reason": f"{g.estimated_hours:g} estimated / {g.available_hours:g} available team hours",
    }
    if not fits:
        return stop(
            "NO-GO",
            f"Build effort exceeds available time by {g.estimated_hours - g.available_hours:g} hours.",
        )
    if g.risk_blocker:
        gates["risk"] = {"status": "fail", "reason": g.risk_blocker}
        return stop("NO-GO", f"Risk blocker: {g.risk_blocker}")
    gates["risk"] = {
        "status": "pass" if g.risk_assessed else "unknown",
        "reason": "No blocker identified" if g.risk_assessed else "Risk assessment incomplete",
    }
    if not g.risk_assessed:
        return stop(
            "INSUFFICIENT_EVIDENCE", "Risk assessment is incomplete; absence of a finding is not clearance."
        )
    diff = mapping.get(Dimension.differentiation)
    duplicate_pass = not g.duplicate_product or (
        diff is not None and diff.score is not None and diff.score >= 3
    )
    gates["duplicate"] = {
        "status": ("pass" if duplicate_pass else "fail") if g.duplicate_assessed else "unknown",
        "reason": g.duplicate_product or "No same-user clone identified in retrieved evidence",
    }
    if not g.duplicate_assessed:
        return stop("INSUFFICIENT_EVIDENCE", "Competitor assessment is incomplete.")
    if not duplicate_pass:
        return stop(
            "NO-GO", f"Same-user duplicate: {g.duplicate_product}; differentiation must be at least 3."
        )
    missing = [d.value for d in DIMENSIONS if d not in mapping or mapping[d].score is None]
    if missing:
        return stop("INSUFFICIENT_EVIDENCE", f"Scorers abstained or are missing: {', '.join(missing)}.")
    values = [float(mapping[d].score) for d in DIMENSIONS]  # type: ignore[arg-type]
    confidences = [mapping[d].confidence for d in DIMENSIONS]
    confidence = 0.7 * sum(confidences) / 6 + 0.3 * min(1, g.independent_sources / 5)
    result["confidence"] = round(confidence, 6)
    if confidence < cfg["minimum_confidence"]:
        return stop("INSUFFICIENT_EVIDENCE", "Overall confidence is below the minimum threshold.")
    verdict, total = classify(values, weights, cfg)
    weakest = min(range(6), key=lambda i: (values[i], i))
    result.update(
        verdict=verdict,
        score=round(total, 6),
        weakest_dimension=DIMENSIONS[weakest].value,
        reason="All gates passed; weighted rubric score applied."
        if verdict == "GO"
        else f"Weakest dimension: {DIMENSIONS[weakest].value}.",
    )
    if sensitivity:
        changes = []
        for i in range(6):
            for sign in (-1, 1):
                perturbed = weights.copy()
                delta = weights[i] * 0.2 * sign
                perturbed[i] += delta
                for j in range(6):
                    if j != i:
                        perturbed[j] -= delta * weights[j] / (100 - weights[i])
                other, score = classify(values, perturbed, cfg)
                if other != verdict:
                    changes.append(
                        {
                            "parameter": f"weight:{DIMENSIONS[i].value}",
                            "change": f"{sign * 20:+d}%",
                            "verdict": other,
                            "score": round(score, 4),
                        }
                    )
        least = min(range(6), key=lambda i: (confidences[i], i))
        for sign in (-1, 1):
            altered = values.copy()
            altered[least] = max(0, min(5, altered[least] + sign))
            other, score = classify(altered, weights, cfg)
            if g.duplicate_product and altered[2] < 3:
                other = "NO-GO"
            if other != verdict:
                changes.append(
                    {
                        "parameter": f"score:{DIMENSIONS[least].value}",
                        "change": f"{sign:+d}",
                        "verdict": other,
                        "score": round(score, 4),
                    }
                )
        result["sensitivity"] = {"runs": 14, "flipped": len(changes), "changes": changes}
        result["stability"] = "BORDERLINE" if changes else "STABLE"
    # Minimal total score increase, on a 0.1-point grid, satisfying floors first.
    target = values.copy()
    for i in range(5):
        target[i] = max(target[i], cfg["floor"])
    for i in sorted(range(6), key=lambda i: (-weights[i], i)):
        _, current = classify(target, weights, cfg)
        needed = max(0.0, (cfg["T_go"] - current) * 5 / weights[i])
        if needed > 0:
            import math

            target[i] = min(5, target[i] + math.ceil((needed - 1e-9) * 10) / 10)
    if verdict != "GO" and classify(target, weights, cfg)[0] == "GO":
        result["what_would_make_go"] = [
            {
                "dimension": DIMENSIONS[i].value,
                "from": values[i],
                "to": round(target[i], 3),
                "change": "Change the idea and provide new evidence; target scores are hypothetical, not guarantees.",
            }
            for i in range(6)
            if target[i] > values[i] + 1e-9
        ]
    return result
