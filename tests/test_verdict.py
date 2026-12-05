import pytest
from pydantic import ValidationError

from app.schemas import Dimension, DimensionScore, Objection
from app.verdict import classify, decide, load_config


def test_deterministic(verdict_input):
    assert decide(verdict_input) == decide(verdict_input)
    assert decide(verdict_input)["score"] == 80
    assert verdict_input.scores[0].score == 4


@pytest.mark.parametrize("sources,platforms", [(2, 3), (3, 1), (0, 0)])
def test_evidence_gate_first(verdict_input, sources, platforms):
    verdict_input.gates.independent_sources = sources
    verdict_input.gates.platforms = platforms
    verdict_input.gates.risk_blocker = "Blocked"
    result = decide(verdict_input)
    assert result["verdict"] == "INSUFFICIENT_EVIDENCE"
    assert result["score"] is None
    assert result["gates"]["risk"]["status"] == "not_checked"


def test_feasibility_gate(verdict_input):
    verdict_input.gates.estimated_hours = 100
    result = decide(verdict_input)
    assert result["verdict"] == "NO-GO"
    assert "20 hours" in result["reason"]


def test_exact_available_hours_pass(verdict_input):
    verdict_input.gates.estimated_hours = 80
    assert decide(verdict_input)["gates"]["feasibility"]["status"] == "pass"


def test_unknown_effort_abstains(verdict_input):
    verdict_input.gates.estimated_hours = None
    assert decide(verdict_input)["verdict"] == "INSUFFICIENT_EVIDENCE"


def test_risk_gate(verdict_input):
    verdict_input.gates.risk_blocker = "Unsafe medical claims"
    assert decide(verdict_input)["verdict"] == "NO-GO"


def test_unknown_risk_abstains(verdict_input):
    verdict_input.gates.risk_assessed = False
    assert decide(verdict_input)["verdict"] == "INSUFFICIENT_EVIDENCE"


@pytest.mark.parametrize("score,expected", [(2.99, "NO-GO"), (3, "GO")])
def test_duplicate_gate_boundary(verdict_input, score, expected):
    verdict_input.gates.duplicate_product = "Existing product"
    verdict_input.scores[2].score = score
    assert decide(verdict_input)["verdict"] == expected


@pytest.mark.parametrize("value,expected", [(3.5, "GO"), (3.499, "PIVOT"), (2.5, "PIVOT"), (2.499, "NO-GO")])
def test_threshold_edges(verdict_input, value, expected):
    for score in verdict_input.scores:
        score.score = value
    assert decide(verdict_input)["verdict"] == expected


def test_floor_breach(verdict_input):
    for s in verdict_input.scores:
        s.score = 5
    verdict_input.scores[0].score = 1.49
    assert decide(verdict_input)["verdict"] == "PIVOT"
    verdict_input.scores[0].score = 1.5
    assert decide(verdict_input)["verdict"] == "GO"


def test_learning_has_no_floor(verdict_input):
    for s in verdict_input.scores:
        s.score = 5
    verdict_input.scores[5].score = 0
    assert decide(verdict_input)["verdict"] == "GO"


def test_confidence_and_missing_dimensions(verdict_input):
    for s in verdict_input.scores:
        s.confidence = 0.1
    assert decide(verdict_input)["verdict"] == "INSUFFICIENT_EVIDENCE"
    verdict_input.scores.pop()
    assert "missing" in decide(verdict_input)["reason"]


def test_objection_cap_and_unsupported_objection(verdict_input):
    verdict_input.objections = [
        Objection(
            dimension=Dimension.demand_pain, claim="Evidence", evidence_ids=["test_card#c0"], accepted=True
        )
        for _ in range(5)
    ]
    result = decide(verdict_input)
    assert result["scores"][0]["score"] == 3
    assert result["scores"][0]["confidence"] == pytest.approx(0.6)
    assert verdict_input.scores[0].score == 4
    for o in verdict_input.objections:
        o.accepted = False
    assert decide(verdict_input)["scores"][0]["score"] == 4


def test_pdf_worked_example(verdict_input):
    for s, value in zip(verdict_input.scores, [3.5, 2, 3, 4, 3.5, 4.5]):
        s.score = value
    result = decide(verdict_input)
    assert result["score"] == 70.5
    assert result["verdict"] == "GO"
    assert result["stability"] == "BORDERLINE"
    assert result["sensitivity"]["runs"] == 14
    changed = [c for c in result["sensitivity"]["changes"] if c["parameter"] == "weight:feasibility"]
    assert any(c["change"] == "-20%" and c["score"] == pytest.approx(69.9, abs=0.05) for c in changed)


def test_whatif_changes_reach_go(verdict_input):
    for s in verdict_input.scores:
        s.score = 2
    result = decide(verdict_input)
    targets = result["what_would_make_go"]
    assert targets
    for change in targets:
        next(s for s in verdict_input.scores if s.dimension.value == change["dimension"]).score = change["to"]
    assert decide(verdict_input)["verdict"] == "GO"


def test_invalid_score_or_missing_evidence_rejected():
    with pytest.raises(ValidationError):
        DimensionScore(dimension="risk", score=4, reason="No proof")
    with pytest.raises(ValidationError):
        DimensionScore(dimension="risk", score=6, evidence_ids=["id"], reason="Out of bounds")


def test_sensitivity_rechecks_duplicate_gate(verdict_input):
    for score in verdict_input.scores:
        score.score = 5
    verdict_input.scores[2].score = 3
    verdict_input.scores[2].confidence = 0.6
    verdict_input.gates.duplicate_product = "Existing clone"
    result = decide(verdict_input)
    assert result["verdict"] == "GO"
    assert any(
        c["parameter"] == "score:differentiation" and c["verdict"] == "NO-GO"
        for c in result["sensitivity"]["changes"]
    )


def test_config_weights():
    cfg = load_config()
    assert all(sum(w) == 100 for w in cfg["weights"].values())
    assert classify([5] * 6, cfg["weights"]["startup"], cfg) == ("GO", 100)
