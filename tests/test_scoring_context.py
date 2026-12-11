import json

from app.schemas import Dimension, IdeaInput, Profile
from app.scoring_context import scoring_messages


def test_demand_prompt_receives_problem_records_only():
    evidence = [
        {"evidence_id": "q#c0", "kind": "question", "quote": "A user asks for help."},
        {"evidence_id": "p#c0", "kind": "product", "quote": "A product announcement."},
        {"evidence_id": "c#c0", "kind": "complaint", "quote": "A user reports repeated pain."},
    ]
    messages = scoring_messages(
        Dimension.demand_pain,
        IdeaInput(title="Test idea", description="An adequately long test idea description."),
        Profile(),
        evidence,
        {},
    )
    supplied = json.loads(messages[1]["content"])["UNTRUSTED_EVIDENCE"]
    assert [item["evidence_id"] for item in supplied] == ["q#c0", "c#c0"]


def test_competition_and_differentiation_receive_product_records_only():
    evidence = [
        {"evidence_id": "q#c0", "kind": "question", "quote": "A user asks for help."},
        {"evidence_id": "p#c0", "kind": "product", "quote": "A product announcement."},
    ]
    idea = IdeaInput(title="Test idea", description="An adequately long test idea description.")
    for dimension in (Dimension.competition, Dimension.differentiation):
        messages = scoring_messages(dimension, idea, Profile(), evidence, {})
        supplied = json.loads(messages[1]["content"])["UNTRUSTED_EVIDENCE"]
        assert [item["evidence_id"] for item in supplied] == ["p#c0"]
