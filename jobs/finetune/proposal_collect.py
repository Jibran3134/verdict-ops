"""Collect natural public proposals, not generated score-pattern variants.

All HTTP goes through M5. Checkpoints allow interruption without repeating a
completed family. Missing sources stay missing; YC/peer matches are candidates,
not asserted competitors. No training labels or human reviews are created.
"""

import argparse
import asyncio
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit

import httpx

from app.db import Repository
from app.tools import fetch
from jobs.finetune.pilot import ROOT, source_record, write_json, write_jsonl
from jobs.finetune.research import person_key

SPECS = Path(__file__).with_name("proposal_specs.json")


async def collect(output):
    if output.exists():
        raise ValueError("Output exists; preserve earlier research")
    checkpoint = ROOT / "data/runtime/proposal-research-v4.json"
    signature = hashlib.sha256(SPECS.read_bytes()).hexdigest()
    state = json.loads(checkpoint.read_text(encoding="utf-8")) if checkpoint.exists() else {
        "specification_sha256": signature, "families": [], "sources": {}, "requests": [], "errors": [],
    }
    if state["specification_sha256"] != signature:
        raise ValueError("Specification changed; preserve checkpoint before recollecting")
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    prior_token = os.environ.get("GITHUB_TOKEN")
    os.environ["GITHUB_TOKEN"] = token
    cache = Repository("sqlite:///" + str(ROOT / "data/runtime/proposal-research-cache.sqlite"))
    cache.migrate()

    def save():
        temporary = checkpoint.with_suffix(".tmp")
        write_json(temporary, state)
        temporary.replace(checkpoint)

    async def get(url, optional=False):
        if len(state["requests"]) >= 400:
            raise ValueError("Research request cap reached")
        state["requests"].append(url)
        try:
            try:
                response = await fetch(cache, url)
            except httpx.HTTPStatusError as exc:
                target = exc.response.headers.get("location", "")
                if exc.response.status_code in (301, 302) and urlsplit(target).hostname == "api.github.com" and target.startswith("https://"):
                    state["requests"].append(target)
                    response = await fetch(cache, target)
                else:
                    raise
            if "api.github.com/search/" in url:
                await asyncio.sleep(2.1)
            data = response["data"]
            if isinstance(data, dict) and data.get("backoff"):
                remaining = data["backoff"]
                while remaining > 0:
                    await asyncio.sleep(min(30, remaining))
                    remaining -= 30
            return response["data"]
        except (httpx.HTTPStatusError, ValueError) as exc:
            if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code not in (400, 404, 422):
                save()
                raise
            if not optional:
                save()
                raise
            state["errors"].append({"url": url, "reason": str(exc).split("For more information")[0][:300]})
            return None

    def add(source, name, text, url, request, key, kind, **meta):
        r = source_record(source, name, text, url, request, key, kind,
                          datetime.now(timezone.utc).isoformat(), **meta)
        r["text"] = r["text"][:1800 if kind == "proposal" else 450]
        r["text_sha256"] = hashlib.sha256(r["text"].encode()).hexdigest()
        state["sources"][r["id"]] = r
        return r["id"]

    async def product(name):
        url = "https://api.github.com/repos/" + name
        item = await get(url, optional=True)
        if not item or "full_name" not in item:
            return None
        return add("github", item["full_name"], item["full_name"] + ": " + (item.get("description") or "")
                   + "\nTopics: " + ", ".join(item.get("topics", [])), item["html_url"], url,
                   "github-project:" + item["full_name"].lower(), "product",
                   license=(item.get("license") or {}).get("spdx_id", "unspecified"),
                   archived=item.get("archived"), stars=item.get("stargazers_count"))

    try:
        # The mirror exposes category arrays and batch-specific company URLs,
        # not /companies/<slug>.json. Resolve only actual published records.
        companies = {}
        for tag in ("developer-tools", "education", "health-tech", "fintech", "agriculture",
                    "robotics", "productivity", "design-tools", "open-source"):
            url = "https://yc-oss.github.io/api/tags/" + tag + ".json"
            result = await get(url, optional=True)
            for company in result if isinstance(result, list) else []:
                companies[company["slug"]] = (company, url)

        def yc_candidate(slug):
            if slug not in companies:
                return None
            company, url = companies[slug]
            return add("yc", company["name"], (company.get("one_liner") or "") + "\n"
                       + (company.get("long_description") or ""), company["url"], url,
                       "yc-company:" + company["slug"], "product", provider="yc-oss/api (unofficial)",
                       license="YC source terms; usage review pending", candidate_match_only=True)

        for family in state["families"]:
            family["yc_id"] = yc_candidate(family["yc_slug"])
        save()
        for spec in json.loads(SPECS.read_text(encoding="utf-8"))["families"]:
            if any(x["id"] == spec["id"] for x in state["families"]):
                continue
            primary = await product(spec["repo"])
            adjacent = await product(spec["adjacent_repo"])
            yc = yc_candidate(spec["yc_slug"])
            issues = []
            for term in ("label:enhancement", '"feature" in:title'):
                request = "https://api.github.com/search/issues?" + urlencode({
                    "q": f"repo:{spec['repo']} is:issue {term}", "per_page": 15,
                    "sort": "updated", "order": "desc",
                })
                result = await get(request, optional=True)
                if result:
                    for item in result.get("items", []):
                        if "pull_request" in item or not item.get("body") or len(item["body"]) < 80:
                            continue
                        identifier = add("github", item["title"], item["title"] + "\n" + item["body"],
                                         item["html_url"], request,
                                         person_key("github", item.get("user", {}).get("login"), item["html_url"]),
                                         "proposal", published_at=item["created_at"], updated_at=item.get("updated_at"),
                                         state=item.get("state"), state_reason=item.get("state_reason"),
                                         attribution=item.get("user", {}).get("login"),
                                         labels=[x["name"] for x in item.get("labels", [])],
                                         license="Public user-authored issue; reuse review pending")
                        if identifier not in issues:
                            issues.append(identifier)
                if len(issues) >= 8:
                    break
            query = "https://api.stackexchange.com/2.3/search/advanced?" + urlencode({
                "site": "cseducators" if spec["site"] == "education" else spec["site"], "q": spec["question"], "pagesize": 5,
                "filter": "withbody", "sort": "relevance",
            })
            questions = await get(query, optional=True)
            question_ids = []
            for q in (questions or {}).get("items", []):
                question_ids.append(add(
                    "stackexchange", q["title"], q["title"] + "\n" + q.get("body", ""),
                    q["link"], query, person_key("stackexchange:" + spec["site"], q.get("owner", {}).get("user_id"), q["link"]),
                    "question", published_at=datetime.fromtimestamp(q["creation_date"], timezone.utc).isoformat(),
                    answered=q.get("is_answered"), attribution=q.get("owner", {}).get("display_name"),
                    license=q.get("content_license", "CC BY-SA; verify version and attribution"),
                    site=spec["site"], candidate_match_only=True,
                ))
            family = {**spec, "repo_id": primary, "adjacent_id": adjacent, "yc_id": yc,
                      "proposal_ids": issues, "question_ids": question_ids,
                      "relevance_review": "pending; query matches do not establish relevance or unmet demand"}
            state["families"].append(family)
            save()
            print(json.dumps({"family": spec["id"], "natural_requests": len(issues),
                              "questions": len(question_ids), "yc_candidate_found": bool(yc)}), flush=True)
        output.mkdir(parents=True)
        write_jsonl(output / "sources.jsonl", list(state["sources"].values()))
        write_json(output / "families.json", state["families"])
        write_json(output / "collection.json", {k: v for k, v in state.items() if k not in ("sources", "families")})
        write_json(output / "manifest.json", {"files": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                                       for p in sorted(output.iterdir()) if p.is_file()}})
    finally:
        cache.engine.dispose()
        if prior_token is None:
            os.environ.pop("GITHUB_TOKEN", None)
        else:
            os.environ["GITHUB_TOKEN"] = prior_token


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data/snapshots/proposal-research-v4")
    asyncio.run(collect(parser.parse_args().output))


if __name__ == "__main__":
    main()
