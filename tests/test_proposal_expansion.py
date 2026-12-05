"""Natural source candidates must not masquerade as reviewed scoring examples."""

import hashlib
import json
import zipfile
from collections import Counter
from xml.etree import ElementTree

import pytest

from jobs.finetune.dataset import validate_three_way
from jobs.finetune.pilot import ROOT
from jobs.finetune.proposal_audit import shortcut_audit, title_key
from jobs.finetune.proposal_pack import load, partition, quote_context, select_requests

DATA = ROOT / "data/curation/natural-proposals-v4"
CORPUS = ROOT / "data/snapshots/proposal-research-v4"


def test_visible_title_shortcut_reproduces_original_bank_failure_without_metadata():
    rows = load(ROOT / "data/training/scorer-balanced-v3/annotations.jsonl")
    original = shortcut_audit(rows)
    stripped = [{k: r[k] for k in ("idea", "dimension", "label_status", "score", "split")} for r in rows]
    assert shortcut_audit(stripped) == original
    final = original["splits"]["test"]
    assert (final["correct"], final["rows"]) == (115, 144)
    assert final["dimensions"]["competition"]["exact_accuracy"] == 1
    assert final["dimensions"]["differentiation"]["exact_accuracy"] == 1
    changed = dict(stripped[0], idea={"title": "A completely different project"})
    assert title_key(changed) != title_key(stripped[0])


def test_selection_rejects_meta_and_credential_content_and_prefers_distinct_authors():
    cards = {
        "a": {"name": "Useful request", "text": "A meaningful description " * 12, "independent_key": "person1", "state": "open"},
        "b": {"name": "[Test] Please ignore", "text": "A meaningful description " * 12, "independent_key": "person2"},
        "c": {"name": "Unsafe log", "text": "ghp_" + "x" * 36, "independent_key": "person3"},
        "d": {"name": "Another workflow", "text": "A different meaningful requirement " * 10, "independent_key": "person2", "state": "open"},
    }
    chosen, rejected = select_requests({"proposal_ids": list(cards)}, cards)
    assert set(chosen) == {"a", "d"}
    assert {r["id"] for r in rejected} == {"b", "c"}


def test_connected_source_groups_are_deterministic_and_transitive():
    rows = [{"proposal_id": str(n), "family_id": "family" + str(n), "candidate_source_ids": [str(n)]} for n in range(40)]
    rows[0]["candidate_source_ids"].append("1")
    rows[1]["candidate_source_ids"].append("2")
    partition(rows)
    assert len({r["group_id"] for r in rows[:3]}) == 1
    assert len({r["split"] for r in rows[:3]}) == 1
    assignments = {r["proposal_id"]: r["split"] for r in rows}
    assert {r["proposal_id"]: r["split"] for r in partition(list(reversed(rows)))} == assignments


def test_natural_pool_has_provenance_and_blank_labels_are_not_abstentions():
    proposals, tasks = load(DATA / "proposals.jsonl"), load(DATA / "annotation-tasks.jsonl")
    assert len(proposals) >= 120 and len(tasks) == 6 * len(proposals)
    assert len({p["origin_source_id"] for p in proposals}) == len(proposals)
    assert {p["origin_kind"] for p in proposals} == {"public_issue_request", "existing_yc_product_concept"}
    assert all(p["profile"] is None and p["estimated_hours"] is None and not p["human_reviewed"] for p in proposals)
    assert all(t["label_status"] == "unlabeled" and t["score"] is None and t["confidence"] is None for t in tasks)
    assert all(not t["human_checked"] and not t["annotator"] for t in tasks)
    assert Counter(t["split"] for t in tasks)["train"] >= 300
    assert all(Counter(t["split"] for t in tasks)[s] >= 60 for s in ("validation", "test"))
    with pytest.raises(ValueError, match="unlabeled tasks"):
        validate_three_way(DATA / "annotation-tasks.jsonl")
    assert shortcut_audit(tasks)["splits"]["test"]["exact_accuracy"] is None


def test_all_context_chunks_match_saved_sources_and_no_split_leakage():
    proposals = load(DATA / "proposals.jsonl")
    cards = {c["id"]: c for c in load(DATA / "sources.jsonl")}
    for p in proposals:
        assert p["natural_text"] == cards[p["origin_source_id"]]["text"]
        for e in quote_context(p, cards):
            assert len(e["quote"]) <= 450
            assert e["quote"] == cards[e["card_id"]]["text"][e["quote_start"]:e["quote_start"] + 450]
    assert {s["source"] for s in cards.values()} == {"yc", "github", "stackexchange"}
    for a, b in (("train", "validation"), ("train", "test"), ("validation", "test")):
        assert not {i for p in proposals if p["split"] == a for i in p["candidate_source_ids"]} & {i for p in proposals if p["split"] == b for i in p["candidate_source_ids"]}
        assert not {p["group_id"] for p in proposals if p["split"] == a} & {p["group_id"] for p in proposals if p["split"] == b}


def test_artifact_hashes_and_workbook_are_safe_and_unlabeled():
    for folder in (DATA, CORPUS):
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
    audit = json.loads((DATA / "audit.json").read_text(encoding="utf-8"))
    assert audit["structural_blockers"] == [] and audit["training_ready"] is False
