"""Protect review boundaries and distinguish a valid pilot from a usable training set."""

import hashlib
import json
import shutil
import zipfile
from xml.etree import ElementTree

import pytest

from jobs.finetune.audit import analyze, curate, read_rows
from jobs.finetune.pilot import ROOT, write_jsonl

ORIGINAL = ROOT / "data/training/yc-pilot-v1"
AUDITED = ROOT / "data/training/yc-pilot-audited-v2"


def test_structurally_valid_pilot_is_rejected_for_counts_coverage_and_unchecked_labels():
    report = analyze(AUDITED)
    assert report["structural_errors"] == []
    assert report["training_ready"] is False
    assert report["training_shortfall"] == 252 and report["evaluation_capacity_shortfall"] == 48
    assert report["human_checked_evaluation_rows"] == 0
    assert report["minimum_expansion"]["additional_complete_cases"] == 50
    for dimension in ("competition", "differentiation", "risk"):
        assert report["coverage"]["train"][dimension]["missing_integer_anchors"] == list(range(6))
    assert report["coverage"]["train"]["learning"]["scores"] == {"3": 8}


def test_curation_uses_four_platform_balanced_excerpts_without_fabricating_review():
    originals = {r["example_id"]: r for r in read_rows(ORIGINAL / "annotations.jsonl")}
    plan = json.loads((AUDITED / "curation.json").read_text(encoding="utf-8"))["plan"]
    for row in read_rows(AUDITED / "annotations.jsonl"):
        assert len(row["evidence"]) == 4
        assert {e["source"] for e in row["evidence"]} == {"yc", "github", "stackexchange"}
        assert row["idea"] == originals[row["example_id"]]["idea"]
        assert row["score"] == originals[row["example_id"]]["score"]
        assert not row["human_checked"] and not row["context_confirmed"] and not row["annotator"]
        if row["dimension"] == "demand_pain":
            assert row["selected_evidence_ids"] == [i + "#c0" for i in plan[row["idea_id"]]["support"]]
    report = analyze(AUDITED)
    assert report["used_sources"] == 40 and report["registered_sources"] == 59
    assert report["source_verification"]["closed_issues"] == 17
    assert report["source_verification"]["answered_questions"] == 16


def test_audit_detects_unknown_citations_and_mismatching_chat_export(tmp_path):
    dataset = tmp_path / "corrupt"
    shutil.copytree(AUDITED, dataset)
    rows = read_rows(dataset / "annotations.jsonl")
    rows[0]["selected_evidence_ids"] = ["invented#c0"]
    write_jsonl(dataset / "annotations.jsonl", rows)
    report = analyze(dataset)
    assert any("unknown citations" in e for e in report["structural_errors"])
    assert any("Chat export" in e for e in report["structural_errors"])
    assert report["training_ready"] is False


def test_audit_detects_cross_split_idea_leakage(tmp_path):
    dataset = tmp_path / "leaked"
    shutil.copytree(AUDITED, dataset)
    rows = read_rows(dataset / "annotations.jsonl")
    rows[0]["split"] = "evaluation"
    write_jsonl(dataset / "annotations.jsonl", rows)
    report = analyze(dataset)
    assert "Idea family leakage" in report["structural_errors"]
    assert "Idea case leakage" in report["structural_errors"]


def test_ai_curation_cannot_overwrite_existing_outputs_or_student_review(tmp_path):
    verification = AUDITED / "source-verification.json"
    with pytest.raises(ValueError, match="Preserve existing"):
        curate(ORIGINAL, AUDITED, verification)
    source = tmp_path / "reviewed"
    shutil.copytree(ORIGINAL, source)
    rows = read_rows(source / "annotations.jsonl")
    rows[0]["context_confirmed"] = True
    rows[0]["annotator"] = "synthetic test fixture"
    write_jsonl(source / "annotations.jsonl", rows)
    output = tmp_path / "must-not-exist"
    with pytest.raises(ValueError, match="actual student review"):
        curate(source, output, verification)
    assert not output.exists()


def test_measured_token_audits_disclose_and_fix_original_overflow():
    original = json.loads((ROOT / "docs/validation/yc-pilot-original-audit.json").read_text(encoding="utf-8"))
    corrected = json.loads((AUDITED / "audit.json").read_text(encoding="utf-8"))
    assert original["tokens"]["over_2048"] == 54 and original["tokens"]["max_tokens"] == 2618
    assert original["tokens"]["recommended_max_length"] >= original["tokens"]["max_tokens"]
    assert corrected["tokens"]["over_2048"] == 0 and corrected["tokens"]["max_tokens"] == 1860
    assert corrected["tokens"]["tokenizer_sha256"] == original["tokens"]["tokenizer_sha256"]
    assert corrected["training_ready"] is False


def test_audited_artifacts_have_valid_hashes_and_no_executable_spreadsheet_formulas():
    manifest = json.loads((AUDITED / "manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["files"].items():
        assert hashlib.sha256((AUDITED / name).read_bytes()).hexdigest() == expected
    workbook = ROOT / manifest["workbook"]["path"]
    assert hashlib.sha256(workbook.read_bytes()).hexdigest() == manifest["workbook"]["sha256"]
    with zipfile.ZipFile(workbook) as archive:
        for name in archive.namelist():
            if name.startswith("xl/worksheets/") and name.endswith(".xml"):
                sheet = ElementTree.fromstring(archive.read(name))
                assert not sheet.findall(".//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}f")
