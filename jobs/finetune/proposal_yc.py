"""Add diverse existing YC product concepts from the mirror's real category arrays."""

import argparse
import asyncio
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from app.db import Repository
from app.tools import fetch
from jobs.finetune.pilot import ROOT, source_record, write_json, write_jsonl
from jobs.finetune.proposal_pack import SECRET

TAGS = ("developer-tools", "education", "health-tech", "fintech", "agriculture",
        "robotics", "productivity", "design-tools", "open-source")


async def supplement(corpus):
    target = corpus / "yc-concepts.json"
    if target.exists():
        raise ValueError("YC concept selection already exists; preserve the frozen corpus")
    cards = {r["id"]: r for r in map(json.loads, (corpus / "sources.jsonl").read_text(encoding="utf-8").splitlines())}
    repo = Repository("sqlite:///" + str(ROOT / "data/runtime/proposal-research-cache.sqlite"))
    selected, seen, categories = [], set(), {}
    try:
        for tag in TAGS:
            url = "https://yc-oss.github.io/api/tags/" + tag + ".json"
            response = await fetch(repo, url)
            companies = sorted(response["data"], key=lambda c: hashlib.sha256(
                ("natural-concept-v4:" + c["slug"]).encode()).hexdigest())
            count = 0
            for company in companies:
                if company["slug"] in seen or not (company.get("one_liner") or "").strip():
                    continue
                seen.add(company["slug"])
                card = source_record(
                    "yc", company["name"], company["one_liner"] + "\n" + (company.get("long_description") or ""),
                    company["url"], url, "yc-company:" + company["slug"], "product",
                    datetime.now(timezone.utc).isoformat(), provider="yc-oss/api (unofficial)",
                    license="YC source terms; usage review pending", company_status=company.get("status"),
                    directory_category=tag, industry=company.get("industry"),
                    provenance="Existing company concept, not an observed student proposal or success label",
                )
                card["text"] = card["text"][:450]
                card["text_sha256"] = hashlib.sha256(card["text"].encode()).hexdigest()
                if card["id"] not in cards:
                    cards[card["id"]] = card
                selected.append(card["id"])
                count += 1
                if count == 4:
                    break
            categories[tag] = count
        excluded = {i for i, c in cards.items() if SECRET.search(c["text"])}
        if excluded:
            families = json.loads((corpus / "families.json").read_text(encoding="utf-8"))
            for family in families:
                for field in ("proposal_ids", "question_ids"):
                    family[field] = [i for i in family[field] if i not in excluded]
                for field in ("repo_id", "adjacent_id", "yc_id"):
                    if family[field] in excluded:
                        family[field] = None
            write_json(corpus / "families.json", families)
        write_json(corpus / "excluded-sensitive.json", {"excluded_ids": sorted(excluded), "reason": "Credential-like content excluded without storing it in the published corpus"})
        cards = {i: c for i, c in cards.items() if i not in excluded}
        selected = [i for i in selected if i not in excluded]
        write_jsonl(corpus / "sources.jsonl", list(cards.values()))
        write_json(target, selected)
        write_json(corpus / "yc-selection.json", {"categories": categories, "method": "Stable source-only hash sampling; no score optimization", "source": "yc-oss unofficial mirror", "human_reviewed": False})
        write_json(corpus / "manifest.json", {"files": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                                       for p in sorted(corpus.iterdir()) if p.is_file() and p.name != "manifest.json"}})
        print(json.dumps({"yc_concepts": len(selected), "categories": categories}))
    finally:
        repo.engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=ROOT / "data/snapshots/proposal-research-v4")
    asyncio.run(supplement(parser.parse_args().corpus))


if __name__ == "__main__":
    main()
