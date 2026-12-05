"""Authenticated team annotation with frozen evidence, revisions and an audit trail."""

import copy
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Literal

from fastapi import Depends, HTTPException
from fastapi.responses import Response
from pydantic import Field, model_validator
from sqlalchemy import insert, select, update
from sqlalchemy.exc import IntegrityError

from app import db, retrieval
from app.schemas import DIMENSIONS, Dimension, Evidence, IdeaInput, Profile, StrictModel

ROOT = Path(__file__).resolve().parent.parent


class NewBatch(StrictModel):
    name: str = Field(default="Scorer review pilot", min_length=3, max_length=100)
    purpose: Literal["annotation", "practice"] = "annotation"


class Revision(StrictModel):
    revision: int = Field(ge=1)


class Context(Revision):
    idea: IdeaInput
    profile: Profile
    evidence_ids: list[str] = Field(max_length=6)
    confirmed: bool


class Label(StrictModel):
    decision: Literal["score", "abstain"]
    score: float | None = Field(default=None, ge=0, le=5, strict=True)
    confidence: float = Field(ge=0, le=1, strict=True)
    evidence_ids: list[str] = Field(default_factory=list, max_length=6)
    reason: str = Field(min_length=20, max_length=2000)

    @model_validator(mode="after")
    def explicit_decision(self):
        if len(self.reason.strip()) < 20:
            raise ValueError("Explain the label in at least 20 non-padding characters")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("Duplicate evidence citations")
        if self.decision == "abstain":
            if self.score is not None or self.confidence != 0 or self.evidence_ids:
                raise ValueError("Abstention uses no numeric score, confidence zero and no citations")
        elif self.score is None or self.confidence <= 0 or not self.evidence_ids:
            raise ValueError("A score requires positive confidence and at least one evidence citation")
        return self


class Labels(Revision):
    labels: dict[Dimension, Label]


class Review(Revision):
    confirmed: bool
    notes: str = Field(min_length=10, max_length=2000)


class Invite(StrictModel):
    email: str = Field(min_length=5, max_length=254)


def seed():
    with gzip.open(ROOT / "data/snapshots/annotation-cases.json.gz", "rt", encoding="utf-8") as stream:
        return json.load(stream)


def case_view(row):
    return {"id": row["id"], "batch_id": row["batch_id"], "revision": row["revision"], **row["data"]}


def export_rows(cases, purpose):
    rows = []
    if purpose == "practice":
        return rows
    for case in cases:
        data = case["data"]
        if data["status"] not in ("labeled", "reviewed"):
            continue
        if data["split"] == "evaluation" and data["status"] != "reviewed":
            continue
        for dimension, label in data["labels"].items():
            rows.append({
                "annotation_schema_version": 1, "annotation_purpose": purpose,
                "example_id": f"{case['id']}:{case['revision']}:{dimension}", "idea_id": case["id"],
                "group_id": data["group_id"], "split": data["split"], "idea": data["idea"],
                "profile": data["profile"], "evidence": data["evidence"],
                "dimension": dimension, "score": label["score"], "confidence": label["confidence"],
                "selected_evidence_ids": label["evidence_ids"], "reason": label["reason"],
                "label_status": "labeled", "context_confirmed": data["context_confirmed"],
                "human_checked": data["status"] == "reviewed", "annotator": data["annotator_id"],
                "reviewer": data.get("reviewer_id"), "reviewed_at": data.get("reviewed_at"),
                "context_sha256": data["context_sha256"], "snapshot_sha256": data["snapshot_sha256"],
            })
    return rows


def statistics(cases, purpose):
    data = [case["data"] for case in cases]
    rows = export_rows(cases, purpose)
    train = [row for row in rows if row["split"] == "train"]
    evaluation = [row for row in rows if row["split"] == "evaluation"]
    return {
        "ideas": len(cases), "tasks": len(cases) * 6,
        "saved_labels": sum(len(case["labels"]) for case in data),
        "complete_ideas": sum(case["status"] in ("labeled", "reviewed") for case in data),
        "training_rows": len(train), "reviewed_evaluation_rows": len(evaluation),
        "train_target": 300, "evaluation_target": 60,
        "minimum_counts_met": len(train) >= 300 and len(evaluation) >= 60,
        "numeric_scores": len([row for row in rows if row["score"] is not None]),
        "abstentions": len([row for row in rows if row["score"] is None]),
        "score_distribution": dict(Counter("abstain" if row["score"] is None else str(row["score"]) for row in rows)),
        "needs_review": sum(case["split"] == "evaluation" and case["status"] == "labeled" for case in data),
    }


def register_routes(api, repo, current_user):
    base = "/api/annotations"

    def access(batch_id, user, owner=False):
        batch = repo.one(db.annotation_batches, id=batch_id)
        if not batch or not repo.one(db.annotation_members, batch_id=batch_id, user_id=user["id"]):
            raise HTTPException(404, "Annotation batch not found")
        if owner and batch["owner_id"] != user["id"]:
            raise HTTPException(403, "Only the batch owner can change membership or expand the pilot")
        return batch

    def get_case(case_id, user):
        row = repo.one(db.annotation_cases, id=case_id)
        if not row:
            raise HTTPException(404, "Annotation case not found")
        access(row["batch_id"], user)
        return row

    def commit(row, revision, data, user, action):
        with repo.engine.begin() as conn:
            result = conn.execute(update(db.annotation_cases).where(
                db.annotation_cases.c.id == row["id"], db.annotation_cases.c.revision == revision,
            ).values(data=data, revision=revision + 1))
            if result.rowcount != 1:
                raise HTTPException(409, "This case changed in another session. Reload before saving.")
            conn.execute(insert(db.annotation_audit).values(
                id=db.uid("audit"), batch_id=row["batch_id"], case_id=row["id"], actor_id=user["id"],
                action=action, revision=revision + 1, data={"before": row["data"], "after": data}, created_at=db.now(),
            ))
        return case_view(repo.one(db.annotation_cases, id=row["id"]))

    def add_cases(conn, batch_id, drafts):
        from sqlalchemy.dialects.postgresql import insert as pg_insert
        from sqlalchemy.dialects.sqlite import insert as sqlite_insert

        upsert = pg_insert if repo.engine.dialect.name == "postgresql" else sqlite_insert
        for position, draft in enumerate(drafts):
            data = {**draft, "status": "draft", "context_confirmed": False, "labels": {}, "annotator_id": None, "reviewer_id": None}
            conn.execute(upsert(db.annotation_cases).values(
                id=batch_id + "_" + draft["seed_id"], batch_id=batch_id, seed_id=draft["seed_id"],
                position=position, revision=1, data=data,
            ).on_conflict_do_nothing(index_elements=["batch_id", "seed_id"]))

    @api.get(base + "/batches")
    def batches(user: dict = Depends(current_user)):
        with repo.engine.connect() as conn:
            result = conn.execute(select(db.annotation_batches).join(
                db.annotation_members, db.annotation_batches.c.id == db.annotation_members.c.batch_id,
            ).where(db.annotation_members.c.user_id == user["id"]).order_by(db.annotation_batches.c.created_at.desc())).mappings()
            return [dict(row) for row in result]

    @api.post(base + "/batches", status_code=201)
    def create_batch(payload: NewBatch, user: dict = Depends(current_user)):
        if len(payload.name.strip()) < 3:
            raise HTTPException(422, "Enter a batch name with at least three non-padding characters")
        batch_id = db.uid("batch")
        drafts = seed()
        with repo.engine.begin() as conn:
            conn.execute(insert(db.annotation_batches).values(id=batch_id, owner_id=user["id"], name=payload.name.strip(), purpose=payload.purpose, created_at=db.now()))
            conn.execute(insert(db.annotation_members).values(batch_id=batch_id, user_id=user["id"]))
            add_cases(conn, batch_id, drafts["cases"][:drafts["pilot_size"]])
        return {"id": batch_id}

    @api.get(base + "/batches/{batch_id}")
    def batch_detail(batch_id: str, user: dict = Depends(current_user)):
        batch = access(batch_id, user)
        cases = sorted(repo.many(db.annotation_cases, batch_id=batch_id), key=lambda row: row["position"])
        members = [repo.one(db.users, id=row["user_id"]) for row in repo.many(db.annotation_members, batch_id=batch_id)]
        return {
            **batch, "cases": [{"id": row["id"], "title": row["data"]["idea"]["title"], "status": row["data"]["status"], "split": row["data"]["split"], "group_id": row["data"]["group_id"], "profile": row["data"]["profile"], "saved_labels": len(row["data"]["labels"])} for row in cases],
            "stats": statistics(cases, batch["purpose"]),
            "members": [{"id": member["id"], "email": member["email"]} for member in members if member],
            "rubrics": {dimension.value: json.loads((ROOT / "rubrics" / f"{dimension.value}.json").read_text()) for dimension in DIMENSIONS},
            "total_available": len(seed()["cases"]),
        }

    @api.post(base + "/batches/{batch_id}/members")
    def invite(batch_id: str, payload: Invite, user: dict = Depends(current_user)):
        access(batch_id, user, owner=True)
        member = repo.one(db.users, email=payload.email.strip().lower())
        if not member:
            raise HTTPException(404, "Your teammate must register an account before being added")
        if not repo.one(db.annotation_members, batch_id=batch_id, user_id=member["id"]):
            try:
                repo.add(db.annotation_members, batch_id=batch_id, user_id=member["id"])
            except IntegrityError:
                pass
        return {"ok": True}

    @api.post(base + "/batches/{batch_id}/expand")
    def expand(batch_id: str, user: dict = Depends(current_user)):
        access(batch_id, user, owner=True)
        with repo.engine.begin() as conn:
            add_cases(conn, batch_id, seed()["cases"])
        return {"ok": True}

    @api.get(base + "/cases/{case_id}")
    def case_detail(case_id: str, user: dict = Depends(current_user)):
        row = get_case(case_id, user)
        result = case_view(row)
        result["audit"] = [{key: event[key] for key in ("actor_id", "action", "revision", "created_at")} for event in sorted(repo.many(db.annotation_audit, case_id=case_id), key=lambda item: item["revision"])]
        return result

    @api.put(base + "/cases/{case_id}/context")
    def context(case_id: str, payload: Context, user: dict = Depends(current_user)):
        row = get_case(case_id, user)
        data = copy.deepcopy(row["data"])
        if data["labels"]:
            raise HTTPException(409, "Reopen the case before changing context; existing labels must be cleared")
        if not payload.confirmed:
            raise HTTPException(422, "Review and confirm the project scope, profile and source excerpts")
        if len(set(payload.evidence_ids)) != len(payload.evidence_ids):
            raise HTTPException(422, "Duplicate evidence selections")
        existing = {item["evidence_id"]: item for item in data["evidence"]}
        evidence = []
        for evidence_id in payload.evidence_ids:
            if evidence_id in existing:
                evidence.append(existing[evidence_id])
                continue
            try:
                card_id, index = evidence_id.rsplit("#c", 1)
                card = repo.one(db.cards, id=card_id)["data"]
                number = int(index)
                if number < 0:
                    raise ValueError()
                quote = retrieval.chunk(card["text"])[number][:450]
            except (TypeError, KeyError, ValueError, IndexError):
                raise HTTPException(422, "Evidence ID does not resolve to a real stored excerpt")
            evidence.append(Evidence(
                card_id=card_id, evidence_id=evidence_id, quote=quote, name=card["name"],
                source=card["source"], url=card["url"], independent_key=card["independent_key"],
                published_at=card.get("published_at"), fetched_at=card["fetched_at"],
                niche_tags=card.get("niche_tags", []), kind=card.get("kind", "product"),
            ).model_dump(mode="json"))
        data.update(idea=payload.idea.model_dump(), profile=payload.profile.model_dump(), evidence=evidence, context_confirmed=True)
        data["context_sha256"] = hashlib.sha256(json.dumps({key: data[key] for key in ("idea", "profile", "evidence")}, sort_keys=True).encode()).hexdigest()
        return commit(row, payload.revision, data, user, "context_confirmed")

    @api.put(base + "/cases/{case_id}/labels")
    def save_labels(case_id: str, payload: Labels, user: dict = Depends(current_user)):
        row = get_case(case_id, user)
        data = copy.deepcopy(row["data"])
        if not data["context_confirmed"]:
            raise HTTPException(422, "Confirm the project context before labeling")
        if data["status"] == "reviewed":
            raise HTTPException(409, "Reviewed labels are locked; reopen to revise them")
        supplied = {item["evidence_id"] for item in data["evidence"]}
        for dimension, label in payload.labels.items():
            if not set(label.evidence_ids) <= supplied:
                raise HTTPException(422, "Use only evidence supplied with this case")
            if label.score is not None and dimension == Dimension.feasibility and not data["idea"].get("estimated_hours"):
                raise HTTPException(422, "Enter an effort estimate before scoring feasibility, or abstain")
            if label.score is not None and dimension == Dimension.learning and not data["idea"].get("required_skills"):
                raise HTTPException(422, "Specify required project skills before scoring learning value, or abstain")
        data.update(labels={dimension.value: label.model_dump() for dimension, label in payload.labels.items()},
                    status="labeled" if len(payload.labels) == 6 else "draft", annotator_id=user["id"],
                    labeled_at=db.now(), reviewer_id=None, reviewed_at=None)
        return commit(row, payload.revision, data, user, "labels_saved")

    @api.post(base + "/cases/{case_id}/review")
    def review(case_id: str, payload: Review, user: dict = Depends(current_user)):
        row = get_case(case_id, user)
        data = copy.deepcopy(row["data"])
        if data["split"] != "evaluation" or data["status"] != "labeled":
            raise HTTPException(422, "Peer review applies to complete evaluation cases awaiting review")
        if data["annotator_id"] == user["id"]:
            raise HTTPException(403, "A different teammate must independently check these labels")
        if not payload.confirmed or len(payload.notes.strip()) < 10:
            raise HTTPException(422, "Confirm you checked all six labels and record your review notes")
        data.update(status="reviewed", reviewer_id=user["id"], reviewed_at=db.now(), review_notes=payload.notes.strip())
        return commit(row, payload.revision, data, user, "peer_reviewed")

    @api.post(base + "/cases/{case_id}/reopen")
    def reopen(case_id: str, payload: Revision, user: dict = Depends(current_user)):
        row = get_case(case_id, user)
        data = copy.deepcopy(row["data"])
        data.update(status="draft", context_confirmed=False, labels={}, annotator_id=None, reviewer_id=None, reviewed_at=None)
        return commit(row, payload.revision, data, user, "reopened_labels_cleared")

    @api.get(base + "/batches/{batch_id}/export")
    def export(batch_id: str, require_ready: bool = False, user: dict = Depends(current_user)):
        batch = access(batch_id, user)
        if batch["purpose"] == "practice":
            raise HTTPException(422, "Practice batches are excluded from training exports")
        cases = repo.many(db.annotation_cases, batch_id=batch_id)
        rows = export_rows(cases, batch["purpose"])
        if not rows:
            raise HTTPException(422, "No complete training cases or peer-reviewed evaluation cases are available")
        if require_ready and not statistics(cases, batch["purpose"])["minimum_counts_met"]:
            raise HTTPException(422, "Need at least 300 training rows and 60 peer-reviewed evaluation rows")
        payload = "\n".join(json.dumps(row) for row in sorted(rows, key=lambda row: row["example_id"])) + "\n"
        return Response(payload, media_type="application/x-ndjson", headers={"Content-Disposition": f'attachment; filename="{batch_id}-labels.jsonl"'})
