"""Create the curation workbook; blank scores are unannotated, never abstentions."""

import argparse
import hashlib
import json
from pathlib import Path

from openpyxl import Workbook

from jobs.finetune.pilot import ROOT, write_json
from jobs.finetune.proposal_pack import load
from scripts.full_bank_handoff import put, style


def build(data, target):
    if target.exists():
        raise ValueError("Workbook exists; preserve review edits")
    proposals = load(data / "proposals.jsonl")
    tasks = load(data / "annotation-tasks.jsonl")
    sources = load(data / "sources.jsonl")
    audit = json.loads((data / "audit.json").read_text(encoding="utf-8"))
    book = Workbook()
    start = book.active
    start.title = "Start here"
    for row in [
        ["Purpose", "Natural proposal expansion pool. This is NOT a frozen or training-ready labeled dataset."],
        ["Source facts", "Public GitHub requests and existing YC product descriptions; related product/Q&A records are candidates, not established competitors or supporting unmet needs."],
        ["Preservation", "The v3 bank and its workbook are unchanged. Its reported manual review does not automatically cover new proposals."],
        ["Step 1", "Read Proposals and the linked original source. Reject test/bug-only/irrelevant entries; choose an explicit bounded student adaptation. Preserve source wording separately."],
        ["Step 2", "Write the student profile and effort/safeguard assumptions in Case design. Those are new assumptions, not source observations. A real product request is not proof a student can implement it."],
        ["Step 3", "Assign the six rubric scores in Annotation tasks, with reasons and supplied evidence IDs. Blank UNLABELED scores are not abstentions; a deliberate abstention requires labeled status, confidence 0, no citations and a reason."],
        ["Step 4", "Keep linked source/repository groups in the assigned split. These assignments apply only to this expansion pool. Do not concatenate v3 without recomputing all family/source overlaps."],
        ["Step 5", "Have actual independent students annotate/check final-test cases. After labels exist, rerun score coverage, selective-abstention, title/style shortcut, evidence and token audits before freezing."],
        ["Do not force scores", "Do not manufacture competitor absence, widespread demand or arbitrary profiles merely to fill high/low score bins. Target additional evidence when a justified anchor is absent."],
        ["Current state", f"{len(proposals)} proposal candidates; {len(tasks)} blank dimension tasks; no new labels, human checks or model training claimed."],
        ["Uncertainty", "API search hits can be unrelated. Open does not prove unmet and closed does not prove solved. Company descriptions are self-reported and not success labels. Check source reuse terms."],
    ]:
        put(start, row)
    style(start, {"A": 24, "B": 125})
    sheet = book.create_sheet("Proposals")
    put(sheet, ["Proposal ID", "Split", "Connected group", "Topic family", "Source kind", "Natural title", "Natural source text", "Source URL", "Published", "State", "Source IDs", "Curation status"])
    for p in proposals:
        put(sheet, [p["proposal_id"], p["split"], p["group_id"], p["family_id"], p["origin_kind"], p["title"], p["natural_text"], p["origin_url"], p["published_at"], p["state"], json.dumps(p["candidate_source_ids"]), p["curation_status"]])
    style(sheet, {"A": 32, "B": 16, "C": 35, "D": 25, "E": 30, "F": 70, "G": 125, "H": 60, "I": 25, "J": 15, "K": 60, "L": 80})
    design = book.create_sheet("Case design")
    put(design, ["Proposal ID", "Split", "Keep/reject", "Bounded student title", "Student scope", "Required skills JSON", "Estimated team hours", "Profile JSON", "Data/deployment safeguards", "Assumption provenance", "Designer"])
    for p in proposals:
        put(design, [p["proposal_id"], p["split"], "pending", "", "", "", "", "", "", "", ""])
    style(design, {"A": 32, "B": 16, "C": 18, "D": 60, "E": 110, "F": 40, "G": 25, "H": 90, "I": 90, "J": 60, "K": 25})
    labels = book.create_sheet("Annotation tasks")
    put(labels, ["Example ID", "Proposal ID", "Split", "Dimension", "Label status", "Score", "Confidence", "Reason", "Selected evidence IDs JSON", "Context confirmed", "Annotator", "Independent reviewer", "Reviewed at"])
    evidence = book.create_sheet("Evidence")
    put(evidence, ["Proposal ID", "Evidence ID", "Source card", "Platform", "Title", "Exact excerpt", "Quote start", "URL", "Candidate-only warning"])
    seen = set()
    for t in tasks:
        put(labels, [t["example_id"], t["proposal_id"], t["split"], t["dimension"], "unlabeled", "", "", "", "[]", "false", "", "", ""])
        for e in t["evidence"]:
            key = (t["proposal_id"], e["evidence_id"])
            if key not in seen:
                seen.add(key)
                put(evidence, [t["proposal_id"], e["evidence_id"], e["card_id"], e["source"], e["name"], e["quote"], e["quote_start"], e["url"], "Related context needs semantic review; citation presence does not establish label correctness"])
    style(labels, {"A": 55, "B": 32, "C": 16, "D": 23, "E": 20, "F": 12, "G": 16, "H": 110, "I": 60, "J": 22, "K": 26, "L": 26, "M": 26})
    style(evidence, {"A": 32, "B": 32, "C": 30, "D": 22, "E": 70, "F": 110, "G": 16, "H": 60, "I": 90})
    register = book.create_sheet("Source register")
    put(register, ["Source ID", "Platform", "Type", "Name", "URL", "Attribution", "State/answered", "Terms", "Transport URL"])
    for s in sources:
        put(register, [s["id"], s["source"], s["kind"], s["name"], s["url"], s.get("attribution"), s.get("state", s.get("answered")), s.get("license"), s["request_url"]])
    style(register, {"A": 30, "B": 22, "C": 20, "D": 70, "E": 60, "F": 30, "G": 25, "H": 80, "I": 90})
    report = book.create_sheet("Audit")
    put(report, ["Metric", "Value"])
    for key, value in audit.items():
        put(report, [key, json.dumps(value, ensure_ascii=False)])
    style(report, {"A": 45, "B": 125})
    target.parent.mkdir(parents=True, exist_ok=True)
    book.save(target)
    book.close()
    manifest = json.loads((data / "manifest.json").read_text(encoding="utf-8"))
    manifest["workbook"] = {"path": target.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
    write_json(data / "manifest.json", manifest)
    print(json.dumps({"workbook": str(target), "proposals": len(proposals), "tasks": len(tasks), "labeled": 0}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/curation/natural-proposals-v4")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/Natural-Proposals-v4-Curation.xlsx")
    args = parser.parse_args()
    build(args.data.resolve(), args.output.resolve())


if __name__ == "__main__":
    main()
