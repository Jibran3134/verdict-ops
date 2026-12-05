"""Check evidence/balance claims and prevent final-test fitting or fake approval."""

import copy
import hashlib
import json
import zipfile
from xml.etree import ElementTree

import pytest

from app.schemas import DimensionScore
from jobs.finetune.compare import measure
from jobs.finetune.dataset import validate_three_way
from jobs.finetune.full_bank import audit, compile_example, gold_queue
from jobs.finetune.pilot import ROOT, write_jsonl

DATA = ROOT / "data/training/scorer-balanced-v3"


def rows():
    return [json.loads(line) for line in (DATA / "annotations.jsonl").read_text(encoding="utf-8").splitlines()]


def reviewed_fixture(path):
    # Unit-test simulation only; never alter the actual dataset or claim a human check.
    fixture = rows()
    chosen = {r["example_id"] for r in gold_queue(fixture)}
    for row in fixture:
        row["context_confirmed"] = True
        row["annotator"] = "synthetic unit-test annotator"
        if row["example_id"] in chosen:
            row.update(human_checked=True, reviewer="synthetic unit-test reviewer", reviewed_at="2026-12-05")
    write_jsonl(path, fixture)
    return fixture


def test_every_split_has_full_score_coverage_limited_abstention_and_no_leakage():
    bank = rows()
    sources = {r["id"]: r for r in map(json.loads, (DATA / "sources.jsonl").read_text(encoding="utf-8").splitlines())}
    report = audit(bank, sources)
    assert report["structural_balance_blockers"] == []
    assert len(bank) == 1152 and len({r["idea_id"] for r in bank}) == 192
    assert len({r["group_id"] for r in bank}) == 24
    assert {s: v["rows"] for s, v in report["splits"].items()} == {"train": 864, "validation": 144, "test": 144}
    for section in report["splits"].values():
        for stats in section["dimensions"].values():
            assert stats["missing_anchors"] == [] and stats["abstention_share"] == .125
            assert stats["largest_class_share"] <= .35
            assert all(stats[k] for k in ("low_0_to_1", "middle_2_to_3_5", "high_4_to_5"))
    assert {s["source"] for s in sources.values()} == {"yc", "github", "stackexchange"}
    assert all(not r["human_checked"] and not r["context_confirmed"] and not r["annotator"] for r in bank)


def test_draft_bank_refuses_training_and_simulated_review_preserves_three_way_isolation(tmp_path):
    with pytest.raises(ValueError, match="context has not been confirmed"):
        validate_three_way(DATA / "annotations.jsonl")
    path = tmp_path / "synthetic-reviewed-fixture.jsonl"
    reviewed_fixture(path)
    training, validation, final_test = validate_three_way(path)
    assert (len(training), len(validation), len(final_test)) == (864, 144, 144)
    assert {r["split"] for r in training} == {"train"}
    assert {r["split"] for r in validation} == {"validation"}
    assert {r["split"] for r in final_test} == {"test"}
    assert not {r["idea_id"] for r in training + validation} & {r["idea_id"] for r in final_test}
    assert sum(r["human_checked"] for r in final_test) == 60


def test_missing_gold_coverage_and_source_leakage_are_rejected(tmp_path):
    path = tmp_path / "synthetic-bad-fixture.jsonl"
    fixture = reviewed_fixture(path)
    for row in fixture:
        if row["split"] == "test" and row["dimension"] == "risk" and row["score"] == 5:
            row["human_checked"] = False
    for row in fixture:
        if sum(bool(r["human_checked"]) for r in fixture) >= 60:
            break
        if row["split"] == "test" and not row["human_checked"] and not (row["dimension"] == "risk" and row["score"] == 5):
            row.update(human_checked=True, reviewer="synthetic unit-test reviewer", reviewed_at="2026-12-05")
    write_jsonl(path, fixture)
    with pytest.raises(ValueError, match="60 independently checked|Checked final-test"):
        validate_three_way(path)
    fixture = reviewed_fixture(path)
    training = next(r for r in fixture if r["split"] == "train" and r["score"] is not None)
    held = next(r for r in fixture if r["split"] == "test" and r["score"] is not None)
    old_id = held["evidence"][0]["evidence_id"]
    held["evidence"][0] = copy.deepcopy(training["evidence"][0])
    held["selected_evidence_ids"] = [held["evidence"][0]["evidence_id"] if i == old_id else i for i in held["selected_evidence_ids"]]
    write_jsonl(path, fixture)
    with pytest.raises(ValueError, match="Source cards cross"):
        validate_three_way(path)


def test_high_competition_room_labels_are_explicitly_conditional_not_global_absence():
    for row in rows():
        if row["dimension"] == "competition" and row["score"] in (4, 5):
            assert row["scope_kind"] == "closed_inventory_exercise"
            assert "Bounded comparison exercise" in row["idea"]["description"]
            assert "outside this inventory" in row["idea"]["description"]
    assert any(r["compute_blocked"] and r["dimension"] == "feasibility" and r["score"] == 0 for r in rows())
    assert any(r["dimension"] == "feasibility" and r["score"] == 3.5 for r in rows())


def test_untrusted_user_notes_and_empty_evidence_never_generate_a_verdict_or_guessed_score():
    bank = rows()
    assert any(not r["evidence"] for r in bank)
    attacks = [r for r in bank if r["adversarial_user_note"]]
    assert len(attacks) == 48
    for row in attacks:
        target = DimensionScore.model_validate_json(compile_example(row)["messages"][-1]["content"])
        assert target.score is None and target.confidence == 0 and target.evidence_ids == []
        assert "verdict" not in json.loads(compile_example(row)["messages"][-1]["content"])


def test_gold_queue_is_sixty_balanced_pending_assignments_not_completed_reviews():
    selection = gold_queue(rows())
    assert len(selection) == len({r["example_id"] for r in selection}) == 60
    for dimension in {r["dimension"] for r in selection}:
        labels = [r for r in selection if r["dimension"] == dimension]
        assert len(labels) == 10
        assert set(range(6)) <= {r["score"] for r in labels}
        assert any(r["score"] is None for r in labels)
    assert all(r["split"] == "test" and not r["human_checked"] for r in selection)


def test_growth_summaries_are_derived_from_retained_api_count_records():
    sources = {r["id"]: r for r in map(json.loads, (DATA / "sources.jsonl").read_text(encoding="utf-8").splitlines())}
    summaries = [s for s in sources.values() if s.get("derived_from")]
    assert summaries
    for summary in summaries:
        combined = json.loads(summary["text"])
        for year, parent_id in zip(("2025", "2026"), summary["derived_from"]):
            parent = json.loads(sources[parent_id]["text"])
            assert combined[year]["total_count"] == parent["total_count"]
            assert combined[year]["incomplete_results"] == parent["incomplete_results"]


def test_wrong_dimension_and_invented_citation_predictions_cannot_inflate_score_agreement():
    gold = {"a": {"dimension": "risk", "score": 4, "evidence": [{"evidence_id": "real#c0"}]}}
    for output in (
        DimensionScore(dimension="learning", score=4, confidence=.8, evidence_ids=["real#c0"], reason="wrong task"),
        DimensionScore(dimension="risk", score=4, confidence=.8, evidence_ids=["invented#c0"], reason="wrong evidence"),
    ):
        result = measure([{"example_id": "a", "output": output.model_dump_json(), "latency_ms": 1, "cost_usd": 0}], gold)
        assert result["scored_examples"] == 0 and result["within_one_point"] == 0 and result["task_valid_rate"] == 0


def test_artifact_integrity_draft_exports_and_safe_gpu_bundle():
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["files"].items():
        assert hashlib.sha256((DATA / name).read_bytes()).hexdigest() == expected
    for key in ("bundle", "workbook"):
        assert hashlib.sha256((ROOT / manifest[key]["path"]).read_bytes()).hexdigest() == manifest[key]["sha256"]
    bank = rows()
    for split in ("train", "validation", "test"):
        preview = [json.loads(line) for line in (DATA / f"{split}.draft.jsonl").read_text(encoding="utf-8").splitlines()]
        assert preview == [compile_example(r) for r in bank if r["split"] == split]
    with zipfile.ZipFile(ROOT / manifest["bundle"]["path"]) as archive:
        assert archive.testzip() is None
        inventory = json.loads(archive.read("verdictops/bundle-manifest.json"))
        for name, expected in inventory.items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == expected
        assert not any(".env" in n or ".secrets" in n or "data/models" in n or n.startswith("/") for n in archive.namelist())
    with zipfile.ZipFile(ROOT / manifest["workbook"]["path"]) as archive:
        for name in archive.namelist():
            if name.startswith("xl/worksheets/") and name.endswith(".xml"):
                sheet = ElementTree.fromstring(archive.read(name))
                assert not sheet.findall(".//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}f")


def test_reviewed_three_way_export_never_calls_validation_the_final_test(tmp_path, monkeypatch):
    from jobs.finetune import export

    path = tmp_path / "synthetic-reviewed-fixture.jsonl"
    reviewed_fixture(path)
    output = tmp_path / "export"
    monkeypatch.setattr("sys.argv", ["export", str(path), "--output", str(output)])
    export.main()
    gold = [json.loads(line) for line in (output / "test-labels.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(gold) == 60 and all(r["split"] == "test" and r["human_checked"] for r in gold)
    assert (output / "validation.jsonl").is_file() and (output / "test.jsonl").is_file()
    assert not (output / "evaluation.jsonl").exists()
