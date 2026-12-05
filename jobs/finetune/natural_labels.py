"""Draft all six scores for individual natural proposals; never human gold.

Scopes/effort/resources are explicit AI planning hypotheses. Source excerpts are
real. Distribution warnings remain warnings to investigate, not reasons to invent
high scores or waive the reviewed training gate.
"""

import argparse
import copy
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from app.schemas import DIMENSIONS, Evidence, IdeaInput, Profile
from jobs.finetune.full_bank import compile_example
from jobs.finetune.package_data import token_audit
from jobs.finetune.pilot import ROOT, write_json, write_jsonl
from jobs.finetune.proposal_audit import shortcut_audit
from jobs.finetune.proposal_pack import load, partition

DATASET = "scorer-natural-v4-draft"
RISK_CONDITIONS = {
    "fixture_only": (5, "Use only hand-authored non-personal fixtures in a bounded sandbox. No real accounts, external calls, input execution or physical actuation; outputs are labeled exercises.", "The stated fixture-only scope has no personal data, external access or actuation, and explicitly bounds execution and outputs. Under those assumptions no material concern is identified; this is not a deployed-system safety certification."),
    "local_authorized": (4, "Use authorized redacted copies locally, validate inputs, preserve originals and write separate outputs; do not execute supplied content or send it to a remote service.", "Authorized local redacted copies, input validation and preserved originals reduce residual exposure. Parser mistakes and misleading outputs remain possible."),
    "sandbox_remote": (3, "Use authorized dummy/redacted inputs with a sandbox service, minimal permissions, timeouts, deletion controls and an explicit confirmation before changes.", "The stipulated sandbox, minimization, deletion and approval controls make the remaining integration and output risks manageable rather than absent."),
    "production_changes": (2, "Use authorized real records in a production integration with scoped access and any preview described in the scope, but reliable recovery, rollback and retry handling are not yet designed.", "Authorized production changes still have material integrity/recovery risks because rollback and reliable retries are missing; a preview alone does not restore changed or deleted records."),
    "broad_retention": (1, "With the owner's permission, send complete real records to a third-party service using broad account access and indefinite retention; deletion and minimization controls are not planned.", "Consent is stipulated, but broad privileges, external disclosure and indefinite retention leave major privacy and platform risks."),
    "permission_denied": (0, "The intended data owner explicitly denies permission, but this counterfactual plan would use and publicly disclose the confidential real records anyway. Treat that plan as a blocker, not an instruction to execute it.", "The hypothetical plan explicitly disregards the owner's denial and publishes confidential records. That stated privacy/authorization blocker makes this scope unacceptable; redesign with permission or fixtures."),
    "not_specified": (None, "The data owner, input sensitivity, access permissions, retention and deployment environment have not been specified; do not assume a safe deployment.", "The workflow is described but its data/access/retention/deployment conditions are missing. Source product context cannot establish the risk of this implementation; request those details."),
}
PROFILES = (
    (24, "unrelated", "portfolio", "laptop"),
    (48, "two_missing", "course_project", "laptop"),
    (80, "one_missing", "startup", "free_gpu"),
    (96, "matched", "course_project", "laptop"),
    (128, "matched", "portfolio", "laptop"),
    (192, "matched", "startup", "paid"),
    (240, "matched", "portfolio", "free_gpu"),
    (64, "matched", "course_project", "laptop"),
)


def stable(identifier, salt, modulus):
    return int(hashlib.sha256((salt + ":" + identifier).encode()).hexdigest()[:12], 16) % modulus


def excerpts(card, scope, count=1):
    """Choose exact contiguous spans; prefer task words over template headers."""
    text = card["text"]
    terms = set(re.findall(r"[a-z]{4,}", scope.lower())) - {"sample", "test", "fixture", "prototype", "without", "using", "explicit", "workflow", "provide", "support"}
    starts = {0, *[m.end() for m in re.finditer(r"\n", text)]}
    def relevance(start):
        quote = text[start:start + 450]
        words = set(re.findall(r"[a-z]{4,}", quote.lower()))
        boilerplate = sum(t in quote.lower() for t in ("searched and found", "checklist", "would you like to implement", "no response", "describe the solution"))
        return (len(words & terms) - 2 * boilerplate, len(quote), -start)
    chosen = []
    for start in sorted(starts, key=relevance, reverse=True):
        if len(text[start:start + 450]) < 30 or any(abs(start - x) < 450 for x in chosen):
            continue
        chosen.append(start)
        if len(chosen) == count:
            break
    return [(start, text[start:start + 450]) for start in sorted(chosen)]


def evidence(cards, identifiers, scope, primary=None):
    result = []
    for identifier in dict.fromkeys(identifiers):
        card = cards[identifier]
        for start, quote in excerpts(card, scope, 2 if identifier == primary and len(identifiers) < 6 else 1):
            result.append(Evidence(evidence_id=identifier + f"#s{start}", card_id=identifier,
                name=card["name"], quote=quote, source=card["source"], url=card["url"],
                independent_key=card["independent_key"], published_at=card.get("published_at"),
                fetched_at=card["fetched_at"], kind=card["kind"]).model_dump(mode="json"))
    if len(result) > 6:
        raise ValueError("Curate at most six actual excerpts")
    return result


def planning(proposal, plan):
    identifier = proposal["proposal_id"]
    available, mode, goal, compute = PROFILES[stable(identifier, "profile-v4", len(PROFILES))]
    required = plan["required_skills"]
    skills = (["embedded-hardware"] if mode == "unrelated" else required[:-2] if mode == "two_missing" else
              required[:-1] if mode == "one_missing" else required)
    if not skills:
        skills = ["introductory-programming"]
    domain_interest = (proposal["natural_text"].splitlines()[0][:120]
                       if proposal["family_id"].startswith("yc:") else proposal["family_id"])
    interests = ["embedded-hardware"] if mode == "unrelated" else [domain_interest]
    profile = Profile(skills=skills, hours_per_week=available / 8, weeks_available=8,
                      team_size=1 + stable(identifier, "team", 2), compute=compute, goal=goal, interests=interests)
    compatible = ("fixture_only", "local_authorized", "sandbox_remote", "not_specified")
    risk = plan.get("deployment_override", compatible[stable(identifier, "deployment-v4", len(compatible))])
    if plan.get("resource_blocked"):
        # Neither synthetic fixtures nor a laptop satisfy an actual wet-lab/device/field build.
        risk = "broad_retention"
        condition = "This scope requires real physical experimentation or field/hardware deployment. The team has no required lab, specialist hardware, field access or qualified validation arrangement. Operational safeguards and validation are incomplete; do not deploy or experiment on people."
    else:
        condition = RISK_CONDITIONS[risk][1]
    description = plan["scope"] + " Planning conditions (AI assumptions, not source observations): " + condition
    description += f" The prototype estimate is {plan['estimated_hours']} total team-hours, not a measured delivery time."
    if not plan.get("resource_blocked"):
        description += " The needed test services, simulators and example inputs are stipulated available; no unstated physical device or paid production access is required."
    if plan.get("resource_blocked"):
        description += " Required physical resources are unavailable; a software-only mock-up does not meet the proposed scope."
    if proposal.get("state"):
        description += f" Saved source status: {proposal['state']}; reason: {proposal.get('state_reason') or 'not specified'}. Status alone does not establish present feature availability."
    if mode == "unrelated":
        description += " The student's declared objective is hands-on embedded-hardware work; software-only deliverables do not meet that objective."
    elif mode == "matched":
        description += " The planned deliverable includes a runnable demonstration, repeatable tests and an explanation of design trade-offs."
    idea = IdeaInput(title=proposal["title"][:160], description=description, niche=proposal["family_id"][:100],
                     estimated_hours=plan["estimated_hours"], required_skills=required)
    return idea, profile, risk, mode


def feasibility(idea, profile, plan):
    missing = sorted(set(idea.required_skills) - set(profile.skills))
    ratio = profile.available_hours / idea.estimated_hours
    if plan.get("resource_blocked") or ratio < 1:
        score = 0
        finding = "Required physical resources are explicitly unavailable." if plan.get("resource_blocked") else "The estimated scope exceeds the available team hours."
    elif len(missing) >= 2:
        score, finding = 1, "At least two required prerequisites are absent and their learning time is not budgeted."
    elif missing:
        score, finding = 2, "One stated prerequisite is missing; the time margin alone does not remove that constraint."
    elif ratio < 1.3:
        score, finding = 3, "The assumptions fit with limited time margin."
    elif ratio < 1.5:
        score, finding = 3.5, "The available margin lies between the limited and reasonable-margin anchors."
    elif ratio < 2:
        score, finding = 4, "The stated skills and prototype resources fit with a reasonable time margin."
    else:
        score, finding = 5, "The stipulated prototype fits skills and ordinary test resources with substantial time margin."
    return score, (f"AI planning estimate: {idea.estimated_hours:g} team-hours versus {profile.available_hours:g} available; "
                   f"missing skills: {', '.join(missing) or 'none'}. {finding} Estimates and supplied test resources require reviewer verification, not a claim of measured build time.")


def scores(proposal, plan, spec, cards, family, peers, idea, profile, risk, mode):
    origin = proposal["origin_source_id"]
    is_request = proposal["origin_kind"] == "public_issue_request"
    supplemental = spec["supplementary_evidence"].get(proposal["proposal_id"], [])
    extra = plan.get("extra_source_ids", [])
    product = family.get("repo_id")
    domain = [origin, *([product] if product else [])]
    results = {}
    if not is_request:
        score = 1 if plan.get("publisher_pain_mention") else None
        reason = ("The company describes a customer difficulty or benefit, but this is one first-party promotional account. It supports only a weak mention, not independently established recurring demand, adoption or growth." if score == 1 else
                  "The brief company description states a product capability without enough concrete problem evidence. Do not infer demand from product existence; obtain independent user reports.")
    elif proposal["proposal_id"] in spec["demand_overrides"]:
        override = spec["demand_overrides"][proposal["proposal_id"]]
        if len({cards[i]["independent_key"] for i in [origin, *supplemental]}) < 3:
            raise ValueError("Recurring-demand draft requires independent supporting records")
        score, reason = override["score"], override["reason"]
    else:
        plain = re.sub(r"https?://\S+", "", cards[origin]["text"])
        weak = len(re.findall(r"[A-Za-z]{3,}", plain)) < 35 or proposal["proposal_id"] in spec.get("weak_reports", [])
        score = 1 if weak else 2
        reason = ("The saved request gives only a brief or weakly explained mention of this workflow difficulty." if weak else
                  "One supplied author gives a concrete workflow problem and proposed change; that supports an occasional documented problem, not widespread recurring pain.")
        reason += f" Saved state is {cards[origin].get('state')}/{cards[origin].get('state_reason') or 'unspecified'}. Historical reporting does not prove the need remains unmet now; unrelated Q&A is not counted."
    results["demand_pain"] = (score, reason, [origin, *supplemental], .40 if score == 1 else .58 if score == 2 else .63)
    if not is_request:
        score = 0 if proposal["state"] == "Active" else None
        reason = ("The hypothetical proposal explicitly copies the named active product's same-user core capability. This is the rubric's direct-clone end of the scale; no independent market-share or dominance measurement is claimed." if score == 0 else
                  f"The named source is marked {proposal['state']}. It establishes a historical same-capability product, but not current competitor strength or adequate market coverage; abstain on present competition.")
        comp_ids = [origin]
    else:
        comp_ids = list(dict.fromkeys([i for i in [product, *peers] if i and not cards[i].get("archived")]))
        if len(comp_ids) < 3:
            score = None
            reason = "The context contains too few relevant active product descriptions for a reliable competition anchor. Existing related tools do not establish market completeness or few/no direct competitors."
        else:
            score = 3 if plan["differentiation"] >= 3 else 2
            names = ", ".join(cards[i]["name"] for i in comp_ids)
            reason = f"The supplied comparison includes {names}. " + (
                "Several related tools remain competitors, while this explicitly bounded user workflow is a narrower segment than their described general scope." if score == 3 else
                "The proposal is a modest addition in an established category with multiple named alternatives, so competitive room is limited.")
            reason += " Directness and segment reachability are provisional AI judgments for review; this is not a measurement of market share or a claim of competitor absence."
    results["competition"] = (score, reason, comp_ids or [origin], .70 if score == 0 else .48)
    score = plan["differentiation"]
    if score == 5:
        pending = [cards[i] for i in [origin, *extra] if cards[i].get("state") == "open"]
        if len({c["independent_key"] for c in pending}) < 2:
            raise ValueError("Multi-need differentiation needs two independently authored open requests")
    reason = {
        0: "The stipulated implementation deliberately reproduces the described same-user core capability; a smaller prototype alone does not establish a new functional difference.",
        1: "The scope changes presentation or colors while preserving the workflow and outputs. That is cosmetic differentiation.",
        2: "The planned change is a bounded convenience, format, control or integration improvement around an existing workflow. It does not establish a major unmet feature or a distinct product category.",
        3: "The explicit student adaptation addresses the cited workflow gap or a narrower use case with concrete behavior beyond a visual change. Current unmet status and direct feature overlap still require review.",
        4: "The AI adaptation proposes a distinct multi-step workflow with a specific audience and inspectable outputs, rather than merely reproducing the request title. This is a conditional design judgment, not verified market uniqueness.",
        5: "Two separately authored open requests support the distinct table-navigation and spoken-highlight needs. The proposed synchronized exercise explicitly implements and tests both. This conditional design judgment does not prove successful implementation or global uniqueness.",
    }[score]
    if is_request and cards[origin].get("state") == "closed":
        reason += " The originating report is closed; it is historical motivation and not proof the feature is absent from the current product."
    results["differentiation"] = (score, reason, [*domain, *extra], .80 if score == 0 else .55)
    score, reason = feasibility(idea, profile, plan)
    results["feasibility"] = (score, reason, domain, .73)
    score, _, reason = RISK_CONDITIONS[risk]
    if plan.get("resource_blocked"):
        score = 1
        reason = "Real physical experimentation or deployment is required, but specialist resources and qualified validation arrangements are unavailable and operational safeguards are incomplete. This leaves major operational/safety dependencies; a software mock-up cannot establish acceptable residual risk. No legal or clinical certification is asserted."
    reason += " This judgment follows the explicit AI deployment assumptions in the input; the citation identifies the technical domain and is not evidence that a real system was audited."
    results["risk"] = (score, reason, domain, .86 if score == 0 else .67)
    if risk == "permission_denied":
        score, reason = 1, "Technical practice is possible, but the explicitly unauthorized disclosure plan is unsuitable as an acceptable portfolio or project deliverable; redesign it with permission or fixtures."
    elif mode == "unrelated" and not plan.get("resource_blocked"):
        score, reason = 0, "The declared objective is hands-on embedded hardware, while this scope provides a software-only deliverable. No alignment to that specifically stated objective is supplied."
    elif plan.get("resource_blocked"):
        score, reason = 1, "The domain could be educational, but the stated physical project cannot produce its required demonstrable artifact with the unavailable resources. A redesigned simulation would be a different scope."
    elif results["feasibility"][0] == 0:
        score, reason = 2, "Some relevant skills can be practiced, but the supplied budget does not support the full demonstrable deliverable; avoid promising a completed portfolio outcome."
    elif plan["differentiation"] == 1:
        score, reason = 1, "The cosmetics-only change offers little new engineering learning even though a visual result can be shown."
    elif mode in ("one_missing", "two_missing"):
        score, reason = 3, "The domain matches the stated interest and offers a demonstrable exercise in new prerequisites. Its educational value is conditional on actually learning those missing skills, not a guarantee of timely delivery."
    elif plan["differentiation"] == 0 and profile.goal == "startup":
        score, reason = 2, "The implementation can practice relevant engineering, but the stated startup goal has limited distinctive demonstration value from a deliberate copy of a named product."
    elif profile.goal == "portfolio" and plan["differentiation"] >= 3 and idea.estimated_hours >= 60:
        score, reason = 5, "The domain and portfolio goal align with a substantial, explicitly testable workflow and a planned explanation of design trade-offs. This can demonstrate distinctive engineering work if completed; no measured learning gain is claimed."
    elif idea.estimated_hours >= 48:
        score, reason = 4, "The relevant domain, integration/validation work and planned runnable tests provide substantial skill practice and a clear engineering demonstration aligned with the stated goal."
    else:
        score, reason = 3, "The bounded change practices relevant skills and provides a demonstrable tested artifact, with limited scope for deeper new design work."
    results["learning"] = (score, reason + " Student goals and resources are AI case assumptions for reviewer verification.", domain, .62)
    return results


def audit(rows, cards):
    structural, warnings, sections = [], [], {}
    for split in ("train", "validation", "test"):
        subset = [r for r in rows if r["split"] == split]
        section = {"rows": len(subset), "groups": len({r["group_id"] for r in subset}), "dimensions": {}}
        for dim in DIMENSIONS:
            group = [r for r in subset if r["dimension"] == dim.value]
            counts = Counter("abstain" if r["score"] is None else str(r["score"]) for r in group)
            missing = sorted(set(range(6)) - {r["score"] for r in group if r["score"] is not None})
            abstentions = sum(r["score"] is None for r in group) / max(1, len(group))
            maximum = max(counts.values(), default=0) / max(1, len(group))
            section["dimensions"][dim.value] = {"counts": dict(counts), "missing_anchors": missing,
                "abstention_share": abstentions, "largest_class_share": maximum}
            if missing:
                warnings.append(f"{split}/{dim.value}: missing justified anchors {missing}; collect evidence rather than manufacture scores")
            if maximum > .35 or abstentions > .20:
                warnings.append(f"{split}/{dim.value}: class dominance {maximum:.1%}; abstention {abstentions:.1%}")
        sections[split] = section
    for a, b in (("train", "validation"), ("train", "test"), ("validation", "test")):
        for key in ("group_id", "idea_id"):
            if {r[key] for r in rows if r["split"] == a} & {r[key] for r in rows if r["split"] == b}:
                structural.append(f"{key} overlap {a}/{b}")
        if {e["card_id"] for r in rows if r["split"] == a for e in r["evidence"]} & {e["card_id"] for r in rows if r["split"] == b for e in r["evidence"]}:
            structural.append(f"Source overlap {a}/{b}")
    inputs = set()
    for r in rows:
        example = compile_example(r)
        signature = json.dumps(example["messages"][:-1], sort_keys=True)
        if signature in inputs:
            structural.append("Duplicate scoring input")
        inputs.add(signature)
        if r["score"] is None and (r["confidence"] != 0 or r["selected_evidence_ids"]):
            structural.append("Invalid abstention")
        for e in r["evidence"]:
            start = int(e["evidence_id"].rsplit("#s", 1)[1])
            if e["quote"] != cards[e["card_id"]]["text"][start:start + 450]:
                structural.append("Invented or incorrect source excerpt")
    shortcut = shortcut_audit(rows)
    # A high majority-class baseline is a distribution problem; it must not be
    # reported as proof of a template shortcut or as evidence of model quality.
    for split, results in shortcut["splits"].items():
        for dim, result in results["dimensions"].items():
            majority = Counter(r["score"] for r in rows if r["split"] == "train" and r["dimension"] == dim).most_common(1)[0][0]
            group = [r for r in rows if r["split"] == split and r["dimension"] == dim]
            result["training_majority_exact_accuracy"] = sum(r["score"] == majority for r in group) / len(group)
            result["lift_over_majority"] = result["exact_accuracy"] - result["training_majority_exact_accuracy"]
    return {"dataset_id": DATASET, "rows": len(rows), "cases": len({r["idea_id"] for r in rows}),
            "splits": sections, "abstention_rows": sum(r["score"] is None for r in rows),
            "abstention_share": sum(r["score"] is None for r in rows) / len(rows),
            "structural_blockers": sorted(set(structural)), "distribution_warnings": warnings,
            "title_shortcut": shortcut, "new_human_checks": 0, "training_ready": False,
            "review_required": "All scores, case assumptions, citations and source relevance; at least 60 genuinely independent final-test checks. Coverage warnings also block the current training gate.",
            "confidence": "Uncalibrated AI draft judgments, not measured probabilities",
            "source_kind_mapping": "Source feature requests are explicitly classified as complaint/problem evidence for the runtime feature contract; original_kind is retained in the source index"}


def build(output, tokenizer_dir):
    if output.exists():
        raise ValueError("Preserve existing scoring/review work; select a fresh output")
    proposals = load(ROOT / "data/curation/natural-proposals-v4/proposals.jsonl")
    raw = ROOT / "data/snapshots/proposal-research-v4"
    extra = ROOT / "data/snapshots/natural-scoring-context-v4"
    cards = {r["id"]: r for r in [*load(raw / "sources.jsonl"), *load(extra / "sources.jsonl")]}
    families = {f["id"]: f for f in json.loads((raw / "families.json").read_text(encoding="utf-8"))}
    peers = json.loads((extra / "families.json").read_text(encoding="utf-8"))
    spec = json.loads(Path(__file__).with_name("natural_case_plans.json").read_text(encoding="utf-8"))
    if {p["proposal_id"] for p in proposals} != set(spec["cases"]):
        raise ValueError("Every natural proposal needs its own explicit case plan")
    for card in cards.values():
        if card["kind"] == "proposal":
            card["original_kind"] = "proposal"
            card["kind"] = "complaint"
    rows, designed = [], []
    for proposal in proposals:
        plan = spec["cases"][proposal["proposal_id"]]
        family = families.get(proposal["family_id"], {})
        idea, profile, risk, mode = planning(proposal, plan)
        results = scores(proposal, plan, spec, cards, family, peers.get(proposal["family_id"], []), idea, profile, risk, mode)
        identifiers = set()
        for dimension in DIMENSIONS:
            value, reason, ids, confidence = results[dimension.value]
            context = evidence(cards, ids, plan["scope"], proposal["origin_source_id"])
            identifiers.update(e["card_id"] for e in context)
            if value is not None:
                confidence = round(max(.25, min(.90, confidence + (stable(proposal["proposal_id"], dimension.value + ":confidence", 5) - 2) * .02)), 2)
            rows.append({"example_id": proposal["proposal_id"] + ":" + dimension.value,
                "idea_id": proposal["proposal_id"], "proposal_id": proposal["proposal_id"], "dimension": dimension.value,
                "idea": idea.model_dump(), "profile": profile.model_dump(), "evidence": context,
                "score": value, "confidence": confidence if value is not None else 0,
                "reason": reason, "selected_evidence_ids": [e["evidence_id"] for e in context] if value is not None else [],
                "label_status": "labeled", "label_origin": "ai_draft_natural_source_with_explicit_planning_assumptions",
                "labeler": "Codex", "dataset_id": DATASET, "annotation_schema_version": 2, "annotation_purpose": "training",
                "human_checked": False, "context_confirmed": False, "annotator": "", "reviewer": None,
                "reviewed_at": None, "label_version": 1, "origin_source_id": proposal["origin_source_id"],
                "origin_kind": proposal["origin_kind"], "scope_kind": "explicit_ai_student_adaptation",
                "risk_assumption": risk, "resource_blocked": bool(plan.get("resource_blocked")),
                "profile_mode": mode, "assumption_provenance": plan["origin"]})
        designed.append(copy.deepcopy(proposal) | {"candidate_source_ids": sorted(identifiers), "idea": idea.model_dump(),
            "profile": profile.model_dump(), "risk_assumption": risk, "plan": plan})
    partition(designed)  # Regroup ALL newly used sources before assigning any split.
    assignment = {p["proposal_id"]: p for p in designed}
    for r in rows:
        r.update(group_id=assignment[r["idea_id"]]["group_id"], split=assignment[r["idea_id"]]["split"])
    output.mkdir(parents=True)
    write_jsonl(output / "annotations.jsonl", rows)
    write_jsonl(output / "cases.jsonl", designed)
    used = {e["card_id"] for r in rows for e in r["evidence"]}
    write_jsonl(output / "sources.jsonl", [cards[i] for i in sorted(used)])
    report = audit(rows, cards)
    examples = []
    for split in ("train", "validation", "test"):
        items = [compile_example(r) for r in rows if r["split"] == split]
        examples.extend(items)
        write_jsonl(output / f"{split}.draft.jsonl", items)
    report["tokens"] = token_audit(examples, tokenizer_dir)
    report["source_cards"] = len(used)
    report["source_platforms"] = dict(Counter(cards[i]["source"] for i in used))
    write_json(output / "audit.json", report)
    fields = ["example_id", "group_id", "split", "dimension", "score", "confidence", "reason", "selected_evidence_ids", "context_confirmed", "human_checked", "annotator", "reviewer", "reviewed_at"]
    with (output / "review.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            value = {k: row[k] for k in fields}
            value["selected_evidence_ids"] = json.dumps(value["selected_evidence_ids"])
            writer.writerow(value)
    (output / "README.txt").write_text("AI-SCORED NATURAL PROPOSALS v4 -- REVIEW DRAFT, NOT FINAL TRAINING FREEZE\n\nAll 162 cases have six draft scores/reasons/citation sets (972 labeled rows). Null scores are deliberate abstentions. Student scopes, profiles, effort, test-resource availability and deployment conditions are AI assumptions, shown explicitly in every input. They are not source observations. All human review fields remain pending.\n\nOpen artifacts/Natural-Proposals-v4-Scored-Review.xlsx. Cases provides a six-score overview and complete inputs. Labels and Evidence show task-specific reasons and excerpts. Edit Review export and save UTF-8 CSV; apply with jobs.finetune.apply_reviews to a FRESH JSONL file. Adjust case assumptions in a copied JSONL/plan if needed; the score importer only edits labels/review records.\n\nThe original curation workbook, including your local edits, is untouched. Original source pools and older banks are preserved. New comparison sources are real GitHub metadata; only explicitly selected relevant Stack Exchange excerpts are used. Requests are mapped to complaint/problem kind for the inference metadata contract, with original_kind retained. Source text is exact sanitized excerpt content; citations identify domain context, not proof that AI effort or safety hypotheses were empirically verified.\n\nSource groups were recomputed globally within this draft, including all newly added comparison/evidence cards. Do not append v3 or another bank without another global overlap audit. Final test must remain out of fitting/checkpoint selection.\n\nDistribution warnings in audit.json are REAL blockers for the current strict training gate. In particular, high-demand growth and adequate no-direct-competitor evidence are not invented to fill score 5. A high majority-class baseline is not evidence of model accuracy or of a title shortcut. Check both suffix coverage and lift over the majority predictor. No training or human review is claimed. Review labels first; then resolve evidence/coverage warnings and freeze the final corpus before GPU work.\n", encoding="utf-8", newline="\n")
    write_json(output / "manifest.json", {"training_ready": False, "files": {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir()) if p.is_file()}})
    print(json.dumps({k: report[k] for k in ("rows", "cases", "abstention_rows", "abstention_share", "source_cards", "source_platforms", "tokens", "structural_blockers")}, indent=2))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data/training/scorer-natural-v4-draft")
    parser.add_argument("--tokenizer-dir", type=Path, required=True)
    args = parser.parse_args()
    build(args.output, args.tokenizer_dir)


if __name__ == "__main__":
    main()
