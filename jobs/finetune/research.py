"""Collect bounded, source-attributed research for the full scoring bank via M5."""

import argparse
import asyncio
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

from app.db import Repository
from app.tools import fetch
from jobs.finetune.pilot import ROOT, YC_URL, source_record, write_json, write_jsonl

SPECS = Path(__file__).with_name("corpus_specs.json")


def person_key(platform, owner, fallback):
    identifier = str(owner or fallback)
    return platform + ":author:" + hashlib.sha256(identifier.encode()).hexdigest()[:20]


async def collect(output):
    if output.exists():
        raise ValueError("Preserve existing corpus; choose a new output directory")
    checkpoint = ROOT / "data/runtime/full-corpus-research.json"
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    spec_hash = hashlib.sha256(SPECS.read_bytes()).hexdigest()
    state = json.loads(checkpoint.read_text(encoding="utf-8")) if checkpoint.exists() else {
        "specification_sha256": spec_hash, "sources": {}, "families": [], "requests": [],
    }
    if state["specification_sha256"] != spec_hash:
        raise ValueError("Research specification changed; preserve the checkpoint under a different name")
    # The selected account's token stays in process memory, never shell arguments or output.
    auth = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True)
    os.environ["GITHUB_TOKEN"] = auth.stdout.strip()
    repo = Repository("sqlite:///" + str(ROOT / "data/runtime/full-corpus-cache.sqlite"))
    repo.migrate()

    async def get(url):
        if len(state["requests"]) >= 240:
            raise ValueError("Offline research request cap reached; inspect the checkpoint")
        result = await fetch(repo, url)
        state["requests"].append({"url": url, "blocked_injections": result["blocked_injections"]})
        if "/search/" in url and "api.github.com" in url:
            await asyncio.sleep(2.1)
        return result["data"]

    def add(source, name, text, url, request_url, key, kind, **metadata):
        record = source_record(source, name, text, url, request_url, key, kind,
                               datetime.now(timezone.utc).isoformat(), **metadata)
        record["text"] = record["text"][:450]
        record["text_sha256"] = hashlib.sha256(record["text"].encode()).hexdigest()
        state["sources"][record["id"]] = record
        return record["id"]

    try:
        companies = {c["slug"]: c for c in await get(YC_URL)}
        for spec in json.loads(SPECS.read_text(encoding="utf-8"))["families"]:
            if any(f["id"] == spec["id"] for f in state["families"]):
                continue
            company = companies[spec["yc_slug"]]
            entity = "company:" + spec["id"]
            ids = []
            ids.append(add("yc", company["name"], company["one_liner"] + "\n" + company["long_description"],
                           company["url"], YC_URL, entity, "product", provider="yc-oss/api (unofficial)",
                           company_status=company.get("status"), license="Upstream YC terms; usage review pending"))
            endpoint = "https://api.github.com/repos/" + spec["repo"]
            project = await get(endpoint)

            def add_project(item, request, key):
                return add("github", item["full_name"], item["full_name"] + ": " + (item.get("description") or "")
                           + "\nTopics: " + ", ".join(item.get("topics", [])), item["html_url"], request,
                           key, "product", license=(item.get("license") or {}).get("spdx_id", "unspecified"),
                           archived=item.get("archived", False), stars=item.get("stargazers_count"),
                           note="Repository license is not a blanket license for user issue text")

            ids.append(add_project(project, endpoint, entity))
            competitor_url = "https://api.github.com/search/repositories?" + urlencode({
                "q": spec["repository_query"] + " in:name,description archived:false stars:>30",
                "per_page": 5, "sort": "stars",
            })
            competitors = await get(competitor_url)
            rivals = []
            for item in competitors.get("items", []):
                if item["full_name"].lower() != spec["repo"].lower():
                    rivals.append(add_project(item, competitor_url, "github-project:" + item["full_name"].lower()))
            ids.extend(rivals)
            issue_query = f"repo:{spec['repo']} is:issue {spec['issue_term']} in:title"
            issues_url = "https://api.github.com/search/issues?" + urlencode({"q": issue_query, "per_page": 12,
                                                                           "sort": "updated", "order": "desc"})
            issues = await get(issues_url)
            issue_ids = []
            for issue in issues.get("items", []):
                issue_ids.append(add(
                    "github", issue["title"], issue["title"] + "\n" + (issue.get("body") or ""),
                    issue["html_url"], issues_url, person_key("github", issue.get("user", {}).get("login"), issue["html_url"]),
                    "complaint", published_at=issue["created_at"], updated_at=issue.get("updated_at"),
                    state=issue.get("state"), state_reason=issue.get("state_reason"),
                    license="User-authored issue; reuse review pending", attribution=issue.get("user", {}).get("login"),
                ))
            ids.extend(issue_ids)
            comment_ids = []
            for issue in [i for i in issues.get("items", []) if i.get("state") == "closed"][:2]:
                comments_url = issue["comments_url"] + "?per_page=8"
                for comment in await get(comments_url):
                    body = comment.get("body") or ""
                    if any(term in body.lower() for term in ("already", "not a bug", "expected", "not needed", "by design", "supported")):
                        comment_ids.append(add(
                            "github", "Discussion: " + issue["title"], body, comment["html_url"], comments_url,
                            person_key("github", comment.get("user", {}).get("login"), comment["html_url"]),
                            "response", published_at=comment["created_at"],
                            license="User-authored comment; reuse review pending", attribution=comment.get("user", {}).get("login"),
                        ))
            ids.extend(comment_ids)
            questions_url = "https://api.stackexchange.com/2.3/search/advanced?" + urlencode({
                "site": "stackoverflow", "q": spec["question"], "sort": "relevance", "pagesize": 6,
                "filter": "withbody",
            })
            questions = await get(questions_url)
            if questions.get("backoff"):
                await asyncio.sleep(min(60, questions["backoff"]))
            question_ids = []
            for question in questions.get("items", []):
                question_ids.append(add(
                    "stackexchange", question["title"], question["title"] + "\n" + question.get("body", ""),
                    question["link"], questions_url,
                    person_key("stackexchange", question.get("owner", {}).get("user_id"), question["question_id"]),
                    "question", published_at=datetime.fromtimestamp(question["creation_date"], timezone.utc).isoformat(),
                    answered=question.get("is_answered"), accepted_answer=bool(question.get("accepted_answer_id")),
                    license=question.get("content_license", "unspecified"),
                    attribution=question.get("owner", {}).get("display_name", "See original post"),
                ))
            ids.extend(question_ids)
            trend = {}
            trend_ids = []
            for year in (2025, 2026):
                query = issue_query + f" created:{year}-01-01..{year}-12-04"
                request = "https://api.github.com/search/issues?" + urlencode({"q": query, "per_page": 1})
                data = await get(request)
                trend[str(year)] = {"total_count": data["total_count"], "incomplete_results": data.get("incomplete_results", False)}
                trend_ids.append(add(
                    "github", f"{spec['repo']} matched issue count {year}",
                    json.dumps({"query": query, **trend[str(year)]}), request, request,
                    entity, "measurement", license="GitHub search response metadata",
                ))
            ids.extend(trend_ids)
            family = {**spec, "source_ids": list(dict.fromkeys(ids)), "yc_id": ids[0], "repo_id": ids[1],
                      "competitor_ids": rivals, "issue_ids": issue_ids, "question_ids": question_ids,
                      "response_ids": comment_ids, "trend_ids": trend_ids, "trend": trend,
                      "competitor_search": {"query": spec["repository_query"], "total_count": competitors.get("total_count"),
                                            "incomplete_results": competitors.get("incomplete_results")}}
            state["families"].append(family)
            temporary = checkpoint.with_suffix(".tmp")
            write_json(temporary, state)
            temporary.replace(checkpoint)
            print(json.dumps({"family": spec["id"], "sources": len(family["source_ids"]),
                              "rivals": len(rivals), "questions": len(question_ids), "trend": trend}), flush=True)
        output.mkdir(parents=True)
        write_jsonl(output / "sources.jsonl", list(state["sources"].values()))
        write_json(output / "families.json", state["families"])
        write_json(output / "collection.json", {k: v for k, v in state.items() if k not in ("sources", "families")})
    finally:
        repo.engine.dispose()
        os.environ.pop("GITHUB_TOKEN", None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data/snapshots/yc-research-v1")
    args = parser.parse_args()
    asyncio.run(collect(args.output))


if __name__ == "__main__":
    main()
