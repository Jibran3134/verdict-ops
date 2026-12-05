"""Validate draft scores, causal assumptions and actual evidence, without fake reviews."""

import csv
import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

import pytest

from app.schemas import DIMENSIONS, DimensionScore, IdeaInput, Profile
from jobs.finetune.apply_reviews import apply_reviews
from jobs.finetune.dataset import validate_three_way
from jobs.finetune.full_bank import compile_example
from jobs.finetune.natural_labels import build
from jobs.finetune.pilot import ROOT
from jobs.finetune.proposal_pack import SECRET, load

DATA = ROOT / "data/training/scorer-natural-v4-draft"


def test_all_natural_proposals_have_complete_explicit_draft_scores_and_inputs():
    rows = load(DATA / "annotations.jsonl")
    assert len(rows) == 972 and len({r["idea_id"] for r in rows}) == 162
    for idea_id in {r["idea_id"] for r in rows}:
        group = [r for r in rows if r["idea_id"] == idea_id]
        assert {r["dimension"] for r in group} == {d.value for d in DIMENSIONS}
        assert len({json.dumps(r["idea"], sort_keys=True) for r in group}) == 1
        assert len({json.dumps(r["profile"], sort_keys=True) for r in group}) == 1
    for row in rows:
        IdeaInput.model_validate(row["idea"])
        Profile.model_validate(row["profile"])
        assert not any(value.startswith("yc:pilot_") for value in row["profile"]["interests"])
        DimensionScore(dimension=row["dimension"], score=row["score"], confidence=row["confidence"],
                       evidence_ids=row["selected_evidence_ids"], reason=row["reason"])
        assert row["label_status"] == "labeled" and row["assumption_provenance"].startswith("AI")
        assert "AI assumptions, not source observations" in row["idea"]["description"]
        assert not row["context_confirmed"] and not row["human_checked"] and not row["annotator"]
        assert not row["reviewer"] and not row["reviewed_at"]
    with pytest.raises(ValueError, match="context has not been confirmed"):
        validate_three_way(DATA / "annotations.jsonl")


def test_selective_abstentions_have_valid_outputs_and_do_not_dominate():
    rows = load(DATA / "annotations.jsonl")
    assert sum(r["score"] is None for r in rows) == 75
    assert sum(r["score"] is None for r in rows) / len(rows) < .10
    for row in rows:
        if row["score"] is None:
            assert row["confidence"] == 0 and row["selected_evidence_ids"] == []
            assert any(r["idea_id"] == row["idea_id"] and r["score"] is not None for r in rows)
        else:
            assert row["selected_evidence_ids"]
            assert set(row["selected_evidence_ids"]) <= {e["evidence_id"] for e in row["evidence"]}
    for dim in ("feasibility", "risk", "learning"):
        assert set(range(6)) <= {r["score"] for r in rows if r["dimension"] == dim}


def test_declared_resource_and_authorization_blockers_are_not_overridden_by_time():
    rows = load(DATA / "annotations.jsonl")
    physical = [r for r in rows if r["resource_blocked"]]
    assert len({r["idea_id"] for r in physical}) == 9
    assert all(r["score"] == 0 for r in physical if r["dimension"] == "feasibility")
    assert all(r["score"] == 1 for r in physical if r["dimension"] in ("risk", "learning"))
    denied = [r for r in rows if r["risk_assumption"] == "permission_denied"]
    assert len({r["idea_id"] for r in denied}) == 2
    assert all("explicitly denies permission" in r["idea"]["description"] for r in denied)
    assert all(r["score"] == 0 for r in denied if r["dimension"] == "risk")
    assert all(r["score"] == 1 for r in denied if r["dimension"] == "learning")


def test_stronger_claims_require_actual_independent_evidence_and_do_not_invent_growth():
    rows = load(DATA / "annotations.jsonl")
    cards = {r["id"]: r for r in load(DATA / "sources.jsonl")}
    high_pain = [r for r in rows if r["dimension"] == "demand_pain" and r["score"] == 4]
    assert len(high_pain) == 2
    for row in high_pain:
        assert len({e["independent_key"] for e in row["evidence"]}) >= 3
        assert {e["source"] for e in row["evidence"]} >= {"github", "stackexchange"}
    high_diff = [r for r in rows if r["dimension"] == "differentiation" and r["score"] == 5]
    assert len(high_diff) == 1
    for row in high_diff:
        authors = {cards[e["card_id"]]["independent_key"] for e in row["evidence"] if cards[e["card_id"]].get("state") == "open"}
        assert len(authors) >= 2
    assert not any(r["dimension"] == "demand_pain" and r["score"] == 5 for r in rows)
    assert not any(r["dimension"] == "competition" and r["score"] in (4, 5) for r in rows)


def test_source_chunks_leakage_token_budget_and_chat_previews_are_consistent():
    rows = load(DATA / "annotations.jsonl")
    cards = {r["id"]: r for r in load(DATA / "sources.jsonl")}
    for card in cards.values():
        assert not SECRET.search(card["text"])
    for row in rows:
        for e in row["evidence"]:
            start = int(e["evidence_id"].rsplit("#s", 1)[1])
            assert e["quote"] == cards[e["card_id"]]["text"][start:start + 450]
            assert len(e["quote"]) <= 450
        assert len(row["evidence"]) <= 6
    for a, b in (("train", "validation"), ("train", "test"), ("validation", "test")):
        assert not {r["group_id"] for r in rows if r["split"] == a} & {r["group_id"] for r in rows if r["split"] == b}
        assert not {e["card_id"] for r in rows if r["split"] == a for e in r["evidence"]} & {e["card_id"] for r in rows if r["split"] == b for e in r["evidence"]}
    for split in ("train", "validation", "test"):
        assert load(DATA / f"{split}.draft.jsonl") == [compile_example(r) for r in rows if r["split"] == split]
    audit = json.loads((DATA / "audit.json").read_text(encoding="utf-8"))
    assert audit["tokens"]["examples"] == len(rows)
    assert audit["tokens"]["max_tokens"] <= 2560
    assert audit["structural_blockers"] == [] and audit["distribution_warnings"]
    assert audit["training_ready"] is False and audit["new_human_checks"] == 0
    final = audit["title_shortcut"]["splits"]["test"]
    assert all(d["seen_title_suffix_share"] == 0 and d["lift_over_majority"] == 0 for d in final["dimensions"].values())


def test_review_csv_can_correct_a_score_without_fabricating_approval():
    rows = load(DATA / "annotations.jsonl")
    with (DATA / "review.csv").open(encoding="utf-8", newline="") as stream:
        reviews = list(csv.DictReader(stream))
    assert len(reviews) == 972
    review = dict(reviews[0], score="2", confidence="0.5", reason="Synthetic unit-test correction only; no human approval claimed.")
    corrected = apply_reviews(rows, [review])
    assert corrected[0]["score"] == 2 and corrected[0]["reason"].startswith("Synthetic unit-test")
    assert all(not r["human_checked"] and not r["context_confirmed"] for r in corrected)


def test_source_and_workbook_hashes_are_valid_and_workbook_contains_no_formulas():
    for folder in (DATA, ROOT / "data/snapshots/natural-scoring-context-v4"):
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        for name, digest in manifest["files"].items():
            assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    path = ROOT / manifest["workbook"]["path"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest["workbook"]["sha256"]
    with zipfile.ZipFile(path) as book:
        namespace = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        for name in book.namelist():
            if name.startswith("xl/worksheets/") and name.endswith(".xml"):
                assert not ElementTree.fromstring(book.read(name)).findall(".//s:f", namespace)
    assert Counter(r["split"] for r in load(DATA / "annotations.jsonl")) == {"train": 672, "validation": 156, "test": 144}


def test_build_preserves_existing_outputs(tmp_path):
    output = tmp_path / "existing"
    output.mkdir()
    marker = output / "reviewer-work.txt"
    marker.write_text("preserve this review", encoding="utf-8")
    with pytest.raises(ValueError, match="Preserve existing"):
        build(output, Path("not-used"))
    assert marker.read_text(encoding="utf-8") == "preserve this review"
