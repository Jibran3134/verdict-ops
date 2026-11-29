import json

import pytest
from fastapi.testclient import TestClient

from app import db
from app.annotations import seed
from app.main import create_app
from app.schemas import DIMENSIONS


@pytest.fixture
def clients(repo):
    app = create_app(repo, start_worker=False)
    with TestClient(app) as owner, TestClient(app) as peer, TestClient(app) as outsider:
        for client, email in [(owner, "labeler@example.test"), (peer, "reviewer@example.test"), (outsider, "outsider@example.test")]:
            assert client.post("/api/auth/register", json={"email": email, "password": "synthetic-test-password"}).status_code == 201
        yield owner, peer, outsider


def make_batch(owner, purpose="annotation"):
    response = owner.post("/api/annotations/batches", json={"purpose": purpose})
    assert response.status_code == 201
    batch = owner.get("/api/annotations/batches/" + response.json()["id"]).json()
    return batch


def case(owner, batch, split="train"):
    item = next(item for item in batch["cases"] if item["split"] == split)
    return owner.get("/api/annotations/cases/" + item["id"]).json()


def confirm(owner, item, hours=20):
    response = owner.put(f"/api/annotations/cases/{item['id']}/context", json={
        "revision": item["revision"], "idea": {**item["idea"], "estimated_hours": hours},
        "profile": item["profile"], "evidence_ids": [entry["evidence_id"] for entry in item["evidence"]], "confirmed": True,
    })
    assert response.status_code == 200, response.text
    return response.json()


def labels(item, numeric=False):
    return {dimension.value: {
        "decision": "score" if numeric else "abstain", "score": 2 if numeric else None,
        "confidence": 0.75 if numeric else 0,
        "evidence_ids": [item["evidence"][0]["evidence_id"]] if numeric else [],
        "reason": "Synthetic integration-test label. This is not project annotation or human evaluation data.",
    } for dimension in DIMENSIONS}


def save(owner, item, values=None):
    return owner.put(f"/api/annotations/cases/{item['id']}/labels", json={"revision": item["revision"], "labels": values or labels(item)})


def test_pilot_is_private_and_expansion_is_idempotent(clients):
    owner, peer, outsider = clients
    batch = make_batch(owner)
    assert len(batch["cases"]) == 12 and batch["stats"]["saved_labels"] == 0
    assert batch["stats"]["training_rows"] == batch["stats"]["reviewed_evaluation_rows"] == 0
    assert outsider.get("/api/annotations/batches").json() == []
    assert outsider.get("/api/annotations/batches/" + batch["id"]).status_code == 404
    assert outsider.get("/api/annotations/cases/" + batch["cases"][0]["id"]).status_code == 404
    assert owner.post(f"/api/annotations/batches/{batch['id']}/members", json={"email": "reviewer@example.test"}).status_code == 200
    assert peer.get("/api/annotations/batches/" + batch["id"]).status_code == 200
    assert peer.post(f"/api/annotations/batches/{batch['id']}/expand", json={}).status_code == 403
    for _ in range(2):
        assert owner.post(f"/api/annotations/batches/{batch['id']}/expand", json={}).status_code == 200
    expanded = owner.get("/api/annotations/batches/" + batch["id"]).json()
    assert len(expanded["cases"]) == 80


def test_context_citations_and_revision_conflicts_preserve_audit(repo, clients):
    owner, _, _ = clients
    item = case(owner, make_batch(owner))
    assert save(owner, item).status_code == 422
    old_revision = item["revision"]
    item = confirm(owner, item)
    assert save(owner, {**item, "revision": old_revision}).status_code == 409
    values = labels(item, numeric=True)
    values["risk"]["evidence_ids"] = ["invented#c0"]
    assert save(owner, item, values).status_code == 422
    response = save(owner, item, labels(item, numeric=True))
    assert response.status_code == 200, response.text
    audit = repo.many(db.annotation_audit, case_id=item["id"])
    assert audit[0]["data"]["before"]["context_confirmed"] is False
    assert audit[0]["data"]["after"]["context_confirmed"] is True
    assert audit[-1]["data"]["before"]["labels"] == {}
    assert len(audit[-1]["data"]["after"]["labels"]) == 6


def test_unknown_effort_requires_feasibility_abstention(clients):
    owner, _, _ = clients
    item = confirm(owner, case(owner, make_batch(owner)), hours=None)
    assert save(owner, item, labels(item, numeric=True)).status_code == 422
    assert save(owner, item).status_code == 200


def test_peer_review_export_and_reopening_invalidate_approval(repo, clients):
    owner, peer, _ = clients
    batch = make_batch(owner)
    owner.post(f"/api/annotations/batches/{batch['id']}/members", json={"email": "reviewer@example.test"})
    item = confirm(owner, case(owner, batch, "evaluation"))
    item = save(owner, item).json()
    body = {"revision": item["revision"], "confirmed": True, "notes": "Synthetic unit-test review only, not a real human evaluation."}
    assert owner.post(f"/api/annotations/cases/{item['id']}/review", json=body).status_code == 403
    assert owner.get(f"/api/annotations/batches/{batch['id']}/export").status_code == 422
    approved = peer.post(f"/api/annotations/cases/{item['id']}/review", json=body)
    assert approved.status_code == 200, approved.text
    item = approved.json()
    assert save(owner, item).status_code == 409
    response = owner.get(f"/api/annotations/batches/{batch['id']}/export")
    rows = [json.loads(line) for line in response.text.splitlines()]
    assert len(rows) == 6 and all(row["human_checked"] and row["reviewer"] != row["annotator"] for row in rows)
    assert owner.get(f"/api/annotations/batches/{batch['id']}/export?require_ready=true").status_code == 422
    response = owner.post(f"/api/annotations/cases/{item['id']}/reopen", json={"revision": item["revision"]})
    assert response.status_code == 200 and response.json()["labels"] == {} and response.json()["reviewer_id"] is None
    assert owner.get(f"/api/annotations/batches/{batch['id']}").json()["stats"]["reviewed_evaluation_rows"] == 0
    assert repo.many(db.annotation_audit, case_id=item["id"])[-1]["data"]["before"]["status"] == "reviewed"


def test_practice_annotations_cannot_be_exported(clients):
    owner, _, _ = clients
    batch = make_batch(owner, "practice")
    item = confirm(owner, case(owner, batch))
    assert save(owner, item).status_code == 200
    assert owner.get(f"/api/annotations/batches/{batch['id']}/export").status_code == 422
    stats = owner.get(f"/api/annotations/batches/{batch['id']}").json()["stats"]
    assert stats["saved_labels"] == 6 and stats["training_rows"] == 0


def test_seed_bank_keeps_profile_variants_in_the_same_split():
    cases = seed()["cases"]
    assert len(cases) == 80 and len({item["seed_id"] for item in cases}) == 80
    train = {item["group_id"] for item in cases if item["split"] == "train"}
    evaluation = {item["group_id"] for item in cases if item["split"] == "evaluation"}
    assert not train & evaluation
    assert sum(item["split"] == "train" for item in cases) * 6 == 408
    assert sum(item["split"] == "evaluation" for item in cases) * 6 == 72
    assert all(len(item["evidence"]) <= 6 and all(len(e["quote"]) <= 450 for e in item["evidence"]) for item in cases)
