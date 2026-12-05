"""Collect a bounded three-source pilot via M5 and compile reviewable AI draft rows.

No paid calls, human checks, production ingestion or changes to the old bank.
YC is obtained through yc-oss's explicitly unofficial public JSON mirror.
"""

import argparse
import asyncio
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

from app.db import Repository
from app.schemas import DIMENSIONS, Evidence, IdeaInput, Profile
from app.security import sanitize
from app.tools import fetch
from jobs.finetune.package_data import training_example
from jobs.ingest import plain

ROOT = Path(__file__).resolve().parents[2]
SPECS = Path(__file__).with_name("pilot_specs.json")
YC_URL = "https://yc-oss.github.io/api/tags/developer-tools.json"
SOURCES = {"yc", "github", "stackexchange"}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                    encoding="utf-8", newline="\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_record(source, name, text, url, request_url, key, kind, fetched_at, **metadata):
    cleaned, blocked = sanitize(plain(text))
    if len(cleaned.strip()) < 10:
        raise ValueError(f"Source has no usable public text: {url}")
    identifier = "pilot_" + hashlib.sha256(url.encode()).hexdigest()[:16]
    return {
        "id": identifier, "name": name, "text": cleaned, "source": source, "url": url,
        "request_url": request_url, "independent_key": key, "kind": kind,
        "fetched_at": fetched_at, "blocked_injections": blocked,
        "text_sha256": hashlib.sha256(cleaned.encode()).hexdigest(), **metadata,
    }


async def collect(output):
    """At most 31 bounded data requests: one YC list and three per idea."""
    if output.exists():
        raise ValueError("Output exists; choose a fresh directory to preserve the prior pilot")
    specs = json.loads(SPECS.read_text(encoding="utf-8"))
    (ROOT / "data/runtime").mkdir(parents=True, exist_ok=True)
    repo = Repository("sqlite:///" + str(ROOT / "data/runtime/yc-pilot-cache.sqlite"))
    repo.migrate()
    receipt, cards, cases = [], {}, []

    async def get(url):
        result = await fetch(repo, url)
        receipt.append({"url": url, "blocked_injections": result["blocked_injections"]})
        return result["data"]

    try:
        companies = {c["slug"]: c for c in await get(YC_URL)}
        for spec in specs["cases"]:
            records = []
            fetched_at = datetime.now(timezone.utc).isoformat()
            company = companies[spec["yc_slug"]]
            # YC and the company's repository describe the same entity, not independent demand.
            entity = "company:" + spec["yc_slug"]
            records.append(source_record(
                "yc", company["name"], company["one_liner"] + "\n" + company["long_description"],
                company["url"], YC_URL, entity, "product", fetched_at,
                provider="yc-oss/api (unofficial YC directory mirror)",
                batch=company.get("batch"), company_status=company.get("status"),
                license="Upstream YC content; public access is not a blanket redistribution/training license",
            ))
            endpoint = "https://api.github.com/repos/" + spec["github"]
            project = await get(endpoint)
            records.append(source_record(
                "github", project["full_name"], project["full_name"] + ": " + (project["description"] or "")
                + "\nTopics: " + ", ".join(project.get("topics", [])),
                project["html_url"], endpoint, entity, "product", fetched_at,
                license=(project.get("license") or {}).get("spdx_id", "unspecified"),
                license_note="Repository code license does not automatically license every user issue",
            ))
            issues_url = "https://api.github.com/search/issues?" + urlencode({
                "q": f"repo:{spec['github']} is:issue {spec['issue_query']} in:title",
                "sort": "comments", "order": "desc", "per_page": 2,
            })
            issues = await get(issues_url)
            for issue in issues.get("items", []):
                records.append(source_record(
                    "github", issue["title"], issue["title"] + "\n" + (issue.get("body") or ""),
                    issue["html_url"], issues_url, entity, "complaint", fetched_at,
                    published_at=issue["created_at"], license="User issue content; reuse terms need review",
                ))
            questions_url = "https://api.stackexchange.com/2.3/search/advanced?" + urlencode({
                "site": "stackoverflow", "q": spec["question"], "sort": "relevance",
                "order": "desc", "pagesize": 2, "filter": "withbody",
                **({"title": spec["question_title"]} if spec.get("question_title") else {}),
            })
            questions = await get(questions_url)
            if questions.get("backoff"):
                await asyncio.sleep(min(60, questions["backoff"]))
            for question in questions.get("items", []):
                records.append(source_record(
                    "stackexchange", plain(question["title"]),
                    question["title"] + "\n" + question.get("body", ""),
                    question["link"], questions_url, f"stackoverflow:{question['question_id']}",
                    "question", fetched_at, license=question.get("content_license", "unspecified"),
                    attribution=plain(question.get("owner", {}).get("display_name", "See original post")),
                    published_at=datetime.fromtimestamp(question["creation_date"], timezone.utc).isoformat(),
                ))
            if {r["source"] for r in records} != SOURCES:
                raise ValueError(f"Missing one of the three sources for {spec['id']}; revise the query")
            if not any(r["kind"] == "complaint" for r in records):
                raise ValueError(f"No GitHub issue found for {spec['id']}; revise its query")
            # Preserve only short public excerpts, not complete posts, account records or API responses.
            for record in records:
                record["text"] = record["text"][:450]
                record["text_sha256"] = hashlib.sha256(record["text"].encode()).hexdigest()
                cards[record["id"]] = record
            cases.append({**spec, "source_ids": [r["id"] for r in records]})
            print(json.dumps({"case": spec["id"], "sources": len(records)}), flush=True)
        output.mkdir(parents=True)
        write_jsonl(output / "sources.jsonl", list(cards.values()))
        write_json(output / "cases.json", cases)
        write_json(output / "collection.json", {
            "collected_at": datetime.now(timezone.utc).isoformat(), "requests": receipt,
            "specification_sha256": digest(SPECS), "requested_sources": sorted(SOURCES),
            "yc_provider": "https://github.com/yc-oss/api (unofficial)",
            "paid_model_calls": 0, "note": "M5 robots checks, pacing, sanitization and cache applied",
            "timestamp_note": "fetched_at is collection time; M5 may reuse cached responses up to six hours old",
        })
    finally:
        repo.engine.dispose()


def build_rows(cases, cards):
    rows = []
    judgments = json.loads(Path(__file__).with_name("pilot_judgments.json").read_text(encoding="utf-8"))
    for index, case in enumerate(cases):
        # Hypothetical scenarios, never implied to be either student's actual availability.
        skills = ["python"] if index % 3 == 0 else ["python", "javascript", "json", "sql"]
        profile = Profile(skills=skills, hours_per_week=[5, 8, 12, 16, 20][index % 5],
                          weeks_available=4, team_size=2, goal="course_project")
        idea = IdeaInput(
            title=case["title"], description=case["scope"] +
            f" AI planning assumption: {case['hours']} total team-hours, not a measured estimate.",
            niche=case["id"], estimated_hours=case["hours"], required_skills=case["skills"],
        )
        evidence = [Evidence(
            evidence_id=identifier + "#c0", card_id=identifier, name=cards[identifier]["name"],
            quote=cards[identifier]["text"], source=cards[identifier]["source"],
            url=cards[identifier]["url"], independent_key=cards[identifier]["independent_key"],
            fetched_at=cards[identifier]["fetched_at"], published_at=cards[identifier].get("published_at"),
            niche_tags=[case["id"]], kind=cards[identifier]["kind"],
        ).model_dump(mode="json") for identifier in case["source_ids"]]
        for dimension in DIMENSIONS:
            # Source retrieval alone cannot establish market size, safety or a novel feature gap.
            score, confidence, citations = None, 0, []
            reasons = {
                "demand_pain": "The collected questions and issue excerpts are candidate problem signals. "
                "Their relevance to this exact proposed workflow and independent recurring demand need human "
                "inspection; company marketing and issue counts alone do not justify a numeric demand label.",
                "competition": "YC and GitHub document an adjacent product from the same company. They "
                "are one entity, not two independent competitors. This small bundle cannot establish market "
                "crowding or a reachable segment; review feature overlap before assigning a score.",
                "differentiation": "The proposed scope is narrower and local, but these short excerpts do "
                "not prove competitors lack its features. Abstain until a specific unmet gap is supported.",
                "risk": "The proposed read-only/local safeguards reduce some exposure, but technical issue "
                "excerpts are not a security, legal or privacy assessment. Review residual risks and use "
                "permissions; lack of a reported blocker is not proof of safety.",
            }
            if dimension.value == "demand_pain":
                judgment = judgments[case["id"]]
                score, confidence, reason = judgment["score"], 0.45, judgment["reason"]
                citations = [e["evidence_id"] for e in evidence if e["kind"] in ("question", "complaint")]
            elif dimension.value == "feasibility":
                missing = set(idea.required_skills) - set(profile.skills)
                ratio = profile.available_hours / idea.estimated_hours
                score = 0 if ratio < 1 else 2 if missing else 5 if ratio >= 2 else 4 if ratio >= 1.4 else 3
                confidence = 0.5
                citations = [e["evidence_id"] for e in evidence if e["source"] == "github"][:1]
                reason = (f"AI planning scenario: {idea.estimated_hours:g} estimated team-hours versus "
                          f"{profile.available_hours:g} available; missing skills: {', '.join(sorted(missing)) or 'none'}. "
                          "The source identifies the technical domain, not the build effort. Score is conditional "
                          "on the hypothetical scope/profile and must be reviewed; available hours are team totals.")
            elif dimension.value == "learning":
                score, confidence = 3, 0.5
                citations = [e["evidence_id"] for e in evidence if e["source"] == "github"][:1]
                reason = ("The proposed scoped artifact practices " + ", ".join(idea.required_skills) +
                          " and can demonstrate input validation, tests and a local interface for a course project. "
                          "This is an AI judgment about a hypothetical profile, not measured learning or evidence "
                          "of exceptional portfolio value; a student must check goal alignment.")
            else:
                reason = reasons[dimension.value]
            rows.append({
                "example_id": case["id"] + ":" + dimension.value, "idea_id": case["id"],
                "group_id": "yc-pilot:" + case["yc_slug"], "split": case["split"],
                "idea": idea.model_dump(), "profile": profile.model_dump(), "evidence": evidence,
                "dimension": dimension.value, "score": score, "confidence": confidence, "reason": reason,
                "selected_evidence_ids": citations, "label_status": "labeled", "label_origin": "ai_draft",
                "labeler": "Codex", "annotation_schema_version": 1, "annotation_purpose": "training",
                "label_version": 1, "human_checked": False, "annotator": "", "reviewer": None,
                "reviewed_at": None, "context_confirmed": False, "context_status": "unreviewed",
            })
    return rows


def compile_dataset(output):
    for name in ("annotations.jsonl", "manifest.json", "review.csv"):
        if (output / name).exists():
            raise ValueError("Compiled output exists; preserve prior labels and choose a fresh directory")
    cards = {c["id"]: c for c in map(json.loads, (output / "sources.jsonl").read_text(encoding="utf-8").splitlines())}
    cases = json.loads((output / "cases.json").read_text(encoding="utf-8"))
    rows = build_rows(cases, cards)
    write_jsonl(output / "annotations.jsonl", rows)
    for split in ("train", "evaluation"):
        write_jsonl(output / f"{split}.draft.jsonl", [training_example(r) for r in rows if r["split"] == split])
    columns = ["example_id", "group_id", "split", "dimension", "score", "confidence", "reason",
               "selected_evidence_ids", "context_confirmed", "human_checked", "annotator", "reviewer", "reviewed_at"]
    with (output / "review.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            review = {k: row[k] for k in columns}
            review["selected_evidence_ids"] = json.dumps(review["selected_evidence_ids"])
            writer.writerow(review)
    write_json(output / "manifest.json", {
        "cases": len(cases), "rows": len(rows), "splits": dict(Counter(r["split"] for r in rows)),
        "sources": dict(Counter(c["source"] for c in cards.values())),
        "human_checked": 0, "context_confirmed": 0, "training_ready": False,
        "abstention_rows": sum(r["score"] is None for r in rows),
        "missing_numeric_anchors": {d.value: [i for i in range(6) if i not in
                                    {r["score"] for r in rows if r["dimension"] == d.value}] for d in DIMENSIONS},
        "files": {p.name: digest(p) for p in sorted(output.iterdir()) if p.is_file()},
        "limitations": [
            "10-case pilot only: not 300 training rows or 60 checked evaluation rows",
            "30 competition/differentiation/risk rows abstain; all numeric drafts need human review",
            "Profiles, scopes and effort estimates are explicitly hypothetical AI planning assumptions",
            "YC directory content comes from yc-oss's unofficial mirror; no official API is claimed",
            "Short excerpts may omit relevant detail; inspect original links and correct context",
            "Three platforms do not mean three independent sources: YC and company GitHub share an entity key",
            "Public access does not establish all training/redistribution rights; source usage review pending",
            "Keep separate from old HN bank; check family and source overlap before any combined training",
        ],
    })
    print(json.dumps({"rows": len(rows), "cases": len(cases), "output": str(output)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["collect", "compile"])
    parser.add_argument("--output", type=Path, default=ROOT / "data/training/yc-pilot-v1")
    args = parser.parse_args()
    if args.action == "collect":
        asyncio.run(collect(args.output))
    else:
        compile_dataset(args.output)


if __name__ == "__main__":
    main()
