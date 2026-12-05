"""Package natural proposal candidates and blank annotation tasks for curation.

This is an expansion/replacement source pool, not approved training data. Empty
labels are NOT abstentions. No arbitrary score or student profile is invented.
"""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from app.schemas import DIMENSIONS
from jobs.finetune.pilot import ROOT, write_json, write_jsonl
from jobs.finetune.proposal_audit import shortcut_audit

DATA_CARD = """NATURAL PROPOSAL EXPANSION v4 -- CURATION POOL, NOT TRAINING DATA

162 source-authored candidates: 126 public GitHub problem/feature requests from
42 topic families, plus 36 existing YC company concepts sampled from nine tags.
The 972 six-dimension tasks are UNLABELED, not 972 abstentions or approved labels.
Proposed pool split: 678 train / 144 validation / 150 final-test tasks, grouped by
connected source/repository families before annotation. These are prospective
assignments; the pool has not been used to train, select or evaluate a model.

Open artifacts/Natural-Proposals-v4-Curation.xlsx: Start here, Proposals, Case
design, Annotation tasks and Evidence. Source wording is preserved separately
from the student adaptation. Do not present existing companies as novel student
inventions or historical success labels. Some issues are bugs/problem hypotheses,
not feature requests or standalone product proposals. Shortlisting is AI work,
not human semantic verification. A few short but concrete requests are retained.

The 289 selected source records are YC (unofficial yc-oss mirror), GitHub and
Stack Exchange. Related repositories, YC matches and Q&A search hits are CANDIDATE
context only; they are not proven direct competitors or supporting unmet needs.
Read the actual relevant text before assigning any label. Quotes are exact
bounded chunks of the saved sanitized source; full saved request text is capped
at 1,800 characters and may omit later detail. Follow original URLs as needed.
Dates/state/reuse terms and source attribution remain available in the register.
Open is not proof of unmet need; closed/answered is not proof of resolution.
Repository licenses do not automatically license user issue text.

WHY v3 IS NOT FROZEN
The source-only title-suffix lookup reproduces 115/144 (79.86%) of v3's final-test
labels, including 100% competition and differentiation. All 144 v3 abstentions
share its thin-proposal scenario. The user reports manually reviewing v3; the
corpus-design problem persists independently of that review. v3 and all older
artifacts are preserved byte-for-byte. This expansion does NOT inherit their
manual review, and its current absence of labels does NOT prove improved
generalization or a balanced score distribution.

BEFORE FINAL TRAINING FREEZE
1. Reject unsuitable candidates; write a bounded student implementation and real
   or explicitly stipulated profile, effort and data/deployment conditions.
2. Curate dimension-specific relevant evidence. Assign scores and reasons from
   the locked rubrics; do not manufacture high scores to fill bins. Include
   selective abstentions in detailed proposals when only one dimension lacks
   evidence, and genuine score contrasts that do not depend on wording alone.
3. Recompute grouping globally if mixing old/new pools. New-only assignments do
   not make concatenation with v3 safe: overlapping entities/sources must move
   together. Retain final-test independence from fitting and model selection.
4. Record actual annotations and independent final-test review. New profiles and
   labels require fresh review; do not convert blank fields to approval flags.
5. Re-audit evidence, consistency, low/middle/high coverage and selective
   abstention. Run title/style shortcuts and tokenizer checks on the FINAL
   labeled version, then freeze hashes and package it for one planned GPU run.

No new label accuracy, calibration, GPU training, model improvement or
training-readiness is claimed. The normal training/export loader rejects this
unlabeled pool. It cannot be used as reviewed JSONL without explicit conversion.

REPRODUCE (fresh output paths; requires network only for collection/supplement)
python -m jobs.finetune.proposal_collect
python -m jobs.finetune.proposal_yc
python -m jobs.finetune.proposal_pack
python -m scripts.proposal_handoff
python -m jobs.finetune.proposal_audit data/training/scorer-balanced-v3/annotations.jsonl
"""

SECRET = re.compile(r"(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)")
META = re.compile(r"\[test\]|please ignore|test issue|outreachy task submission|release checklist|backport|dependency updates", re.I)
BOILERPLATE = re.compile(r"^\s*(?:#+\s*|[-*]\s*\[[ xX]\]|<!--|-->|.*(?:feature request related to a problem|solution you'd like|alternatives you've considered|additional context|searched the issues|agree to follow).*)", re.I)


def load(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def substantive(text):
    return "\n".join(line for line in text.splitlines() if line.strip() and not BOILERPLATE.match(line)).strip()


def select_requests(family, cards, count=3):
    candidates, rejected = [], []
    for identifier in family["proposal_ids"]:
        card = cards[identifier]
        reason = ("Meta/test submission" if META.search(card["name"]) else
                  "Credential-like content excluded" if SECRET.search(card["text"]) else
                  "Too little non-template text" if len(substantive(card["text"])) < 100 else None)
        if reason:
            rejected.append({"id": identifier, "reason": reason})
        else:
            candidates.append(identifier)
    # Prefer substantive distinct authors and workflows, without optimizing any score.
    chosen = []
    while candidates and len(chosen) < count:
        def rank(identifier):
            c = cards[identifier]
            words = set(re.findall(r"[a-z]{3,}", c["name"].lower()))
            overlap = max((len(words & set(re.findall(r"[a-z]{3,}", cards[i]["name"].lower()))) /
                           max(1, len(words | set(re.findall(r"[a-z]{3,}", cards[i]["name"].lower()))))
                           for i in chosen), default=0)
            seen_author = c["independent_key"] in {cards[i]["independent_key"] for i in chosen}
            return (seen_author, overlap, c.get("state") != "open", -len(substantive(c["text"])), identifier)
        item = min(candidates, key=rank)
        chosen.append(item)
        candidates.remove(item)
    return chosen, rejected


def partition(proposals):
    """Keep connected repositories and repeated source cards in one split."""
    parent = {p["family_id"]: p["family_id"] for p in proposals}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    seen = {}
    for p in proposals:
        for source_id in p["candidate_source_ids"]:
            if source_id in seen:
                parent[find(p["family_id"])] = find(seen[source_id])
            seen[source_id] = p["family_id"]
    components = {}
    for p in proposals:
        components.setdefault(find(p["family_id"]), []).append(p)
    # Stable seeded order fixed before annotation. No labels enter allocation.
    ordered = sorted(components.values(), key=lambda group: hashlib.sha256(
        ("natural-proposal-v4:" + min(p["family_id"] for p in group)).encode()).hexdigest())
    target = max(10, round(len(proposals) * .15))
    assignment = {}
    remaining = list(ordered)
    for split in ("test", "validation"):
        total = 0
        while remaining and total < target:
            component = remaining.pop(0)
            for p in component:
                assignment[p["proposal_id"]] = split
            total += len(component)
    for component in remaining:
        for p in component:
            assignment[p["proposal_id"]] = "train"
    for p in proposals:
        p["split"] = assignment[p["proposal_id"]]
        # Component is the actual leakage group, not a misleading topic-only family.
        members = sorted(x for x in parent if find(x) == find(p["family_id"]))
        p["group_id"] = "natural-v4:" + hashlib.sha256("|".join(members).encode()).hexdigest()[:16]
    return proposals


def quote_context(proposal, cards):
    identifiers = proposal["candidate_source_ids"]
    result = []
    for identifier in identifiers:
        card = cards[identifier]
        # Two original request excerpts, then up to four contextual source cards.
        chunks = 2 if identifier == proposal["origin_source_id"] and card["kind"] == "proposal" else 1
        for n in range(chunks):
            start = n * 450
            quote = card["text"][start:start + 450]
            if quote:
                result.append({"evidence_id": identifier + f"#c{n}", "card_id": identifier,
                               "name": card["name"], "quote": quote, "quote_start": start,
                               "source": card["source"], "url": card["url"],
                               "independent_key": card["independent_key"], "kind": card["kind"],
                               "published_at": card.get("published_at"), "fetched_at": card["fetched_at"]})
    return result[:6]


def build(corpus, output):
    if output.exists():
        raise ValueError("Output exists; preserve earlier curation work")
    sources = {r["id"]: r for r in load(corpus / "sources.jsonl")}
    families = json.loads((corpus / "families.json").read_text(encoding="utf-8"))
    shortlist = json.loads(Path(__file__).with_name("proposal_choices.json").read_text(encoding="utf-8"))["choices"]
    proposals, exclusions, missing = [], [], []
    for family in families:
        chosen, rejected = select_requests(family, sources)
        if family["id"] in shortlist:
            chosen = shortlist[family["id"]]
            if not set(chosen) <= set(family["proposal_ids"]):
                raise ValueError("Explicit shortlist refers to an unknown family request")
            if any(SECRET.search(sources[i]["text"]) or META.search(sources[i]["name"]) for i in chosen):
                raise ValueError("Explicit shortlist includes unsafe/meta text")
            rejected = [r for r in rejected if r["id"] not in chosen]
        exclusions.extend(rejected)
        if len(chosen) < 3:
            missing.append({"family": family["id"], "selected": len(chosen), "reason": "Insufficient substantive natural requests; not padded"})
        for identifier in chosen:
            card = sources[identifier]
            context = list(dict.fromkeys([identifier, *[i for i in (family["repo_id"], family["adjacent_id"],
                family["yc_id"]) if i], *family["question_ids"][:1]]))
            proposals.append({"proposal_id": "request-" + identifier.removeprefix("pilot_"),
                              "family_id": family["id"], "title": card["name"],
                              "natural_text": card["text"], "origin_source_id": identifier,
                              "candidate_source_ids": context, "origin_kind": "public_issue_request",
                              "proposal_author": card.get("attribution"), "origin_url": card["url"],
                              "published_at": card.get("published_at"), "state": card.get("state"),
                              "state_reason": card.get("state_reason"),
                              "curation_status": "AI shortlist; semantic relevance and scope need review",
                              "profile": None, "estimated_hours": None,
                              "missing_inputs": ["student skills, time, goal, compute", "prototype scope and effort", "deployment/data safeguards"],
                              "human_reviewed": False})
    # YC concepts are existing public product descriptions, NOT invented startups
    # or a claim that the student created them. They are distinct from feature requests.
    for identifier in json.loads((corpus / "yc-concepts.json").read_text(encoding="utf-8")):
        card = sources[identifier]
        proposals.append({"proposal_id": "concept-" + identifier.removeprefix("pilot_"),
                          "family_id": "yc:" + identifier, "title": card["name"], "natural_text": card["text"],
                          "origin_source_id": identifier, "candidate_source_ids": [identifier],
                          "origin_kind": "existing_yc_product_concept", "proposal_author": card["name"],
                          "origin_url": card["url"], "published_at": card.get("published_at"),
                          "state": card.get("company_status"), "state_reason": None,
                          "curation_status": "Existing company concept; do not present as novel student invention",
                          "profile": None, "estimated_hours": None,
                          "missing_inputs": ["student adaptation and build scope", "student skills, time, goal, compute", "deployment/data safeguards", "independent problem evidence"],
                          "human_reviewed": False})
    partition(proposals)
    tasks = []
    for p in proposals:
        for dimension in DIMENSIONS:
            tasks.append({"example_id": p["proposal_id"] + ":" + dimension.value,
                          "proposal_id": p["proposal_id"], "idea_id": p["proposal_id"], "group_id": p["group_id"], "split": p["split"],
                          "dimension": dimension.value, "title": p["title"], "evidence": quote_context(p, sources),
                          "label_status": "unlabeled", "score": None, "confidence": None,
                          "reason": "", "selected_evidence_ids": [], "context_confirmed": False,
                          "human_checked": False, "annotator": "", "reviewer": None, "reviewed_at": None})
    audit = inspect(proposals, tasks, sources)
    audit["excluded_candidates"] = exclusions
    audit["source_shortfalls"] = missing
    audit["unselected_requests"] = sum(len(f["proposal_ids"]) for f in families) - sum(p["origin_kind"] == "public_issue_request" for p in proposals)
    audit["shortlist_origin"] = "Explicit AI selection of concrete workflows/problems after title inspection; not human semantic verification"
    output.mkdir(parents=True)
    write_jsonl(output / "proposals.jsonl", proposals)
    write_jsonl(output / "annotation-tasks.jsonl", tasks)
    selected_sources = {i for p in proposals for i in p["candidate_source_ids"]}
    write_jsonl(output / "sources.jsonl", [sources[i] for i in sorted(selected_sources)])
    write_json(output / "audit.json", audit)
    write_json(output / "prior-v3-shortcut-audit.json", shortcut_audit(load(ROOT / "data/training/scorer-balanced-v3/annotations.jsonl")))
    (output / "README.txt").write_text(DATA_CARD, encoding="utf-8", newline="\n")
    write_json(output / "manifest.json", {"training_ready": False, "files": {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir()) if p.is_file()}})
    return audit


def inspect(proposals, tasks, cards):
    blockers = []
    if len({p["proposal_id"] for p in proposals}) != len(proposals):
        blockers.append("Duplicate natural proposal")
    for a, b in (("train", "validation"), ("train", "test"), ("validation", "test")):
        for field in ("group_id", "origin_source_id"):
            if {p[field] for p in proposals if p["split"] == a} & {p[field] for p in proposals if p["split"] == b}:
                blockers.append(f"{field} crosses {a}/{b}")
        if {i for p in proposals if p["split"] == a for i in p["candidate_source_ids"]} & {i for p in proposals if p["split"] == b for i in p["candidate_source_ids"]}:
            blockers.append(f"Candidate source crosses {a}/{b}")
    for task in tasks:
        if len(task["evidence"]) > 6:
            blockers.append("Too many excerpts")
        for e in task["evidence"]:
            if e["quote"] != cards[e["card_id"]]["text"][e["quote_start"]:e["quote_start"] + 450]:
                blockers.append("Excerpt mismatch")
        if task["label_status"] != "unlabeled" or task["human_checked"] or task["score"] is not None:
            blockers.append("Invented label or review")
    return {"natural_proposals": len(proposals), "annotation_tasks": len(tasks),
            "origin_kinds": dict(Counter(p["origin_kind"] for p in proposals)),
            "topic_families": len({p["family_id"] for p in proposals}),
            "connected_leakage_groups": len({p["group_id"] for p in proposals}),
            "split_proposals": dict(Counter(p["split"] for p in proposals)),
            "split_tasks": dict(Counter(t["split"] for t in tasks)),
            "selected_source_platforms": dict(Counter(cards[i]["source"] for i in {i for p in proposals for i in p["candidate_source_ids"]})),
            "structural_blockers": sorted(set(blockers)), "training_ready": False,
            "unlabeled_rows_are_not_abstentions": True, "new_human_review_claimed": False,
            "freeze_blockers": ["Natural candidates require semantic curation and a bounded student scope/profile",
                                "All new dimension labels require evidence-backed annotation; no score distribution is yet established",
                                "Do not append to v3 without regrouping all overlapping families/sources",
                                "Independent final-test labels, shortcut and contextual consistency audits required",
                                "YC/related repositories/Q&A are candidate context, not proven direct competitors or unmet need",
                                "Source reuse terms and attribution require review"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=ROOT / "data/snapshots/proposal-research-v4")
    parser.add_argument("--output", type=Path, default=ROOT / "data/curation/natural-proposals-v4")
    args = parser.parse_args()
    print(json.dumps(build(args.corpus, args.output), indent=2))


if __name__ == "__main__":
    main()
