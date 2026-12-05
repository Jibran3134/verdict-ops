"""M6: stable citations, lexical+vector fusion, filters, and deterministic reranking."""

import hashlib
import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache

from app.db import Repository, cards
from app.schemas import Evidence

STOP = set("a an the and or of to for in on with is are by from as at this that it you your i".split())


@lru_cache(maxsize=16000)
def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9][a-z0-9+#.-]*", text.lower()) if w not in STOP and len(w) > 1]


@lru_cache(maxsize=16000)
def lexical_vector(text: str, size: int = 256) -> list[float]:
    """Portable lexical fallback, explicitly NOT a semantic embedding model."""
    result = [0.0] * size
    for word, count in Counter(words(text)).items():
        digest = hashlib.sha256(word.encode()).digest()
        index = int.from_bytes(digest[:4]) % size
        result[index] += (1 if digest[4] % 2 else -1) * (1 + math.log(count))
    norm = math.sqrt(sum(v * v for v in result)) or 1
    return [v / norm for v in result]


def chunk(text: str, size: int = 1100, overlap: int = 160) -> list[str]:
    return [text[i : i + size] for i in range(0, len(text), size - overlap)] or [text]


def search(
    repo: Repository,
    query: str,
    limit: int = 8,
    source: str | None = None,
    niche: str | None = None,
    since: str | None = None,
    kind: str | None = None,
) -> dict:
    from app import embeddings

    records = repo.many(cards)
    semantic = embeddings.enabled()
    fingerprint = hashlib.sha256(
        json.dumps(
            {
                "query": query,
                "limit": limit,
                "source": source,
                "niche": niche,
                "since": since,
                "kind": kind,
                "semantic": semantic,
                "version": "retrieval-v1",
                "cards": sorted((r["id"], r["content_hash"], r["fetched_at"]) for r in records),
            },
            sort_keys=True,
        ).encode()
    ).hexdigest()
    cached = repo.cache_get("retrieval:" + fingerprint)
    if cached is not None:
        return {**cached, "cache_hit": True}
    query_terms = words(query)
    qvec = lexical_vector(query)
    semantic_q, stored = embeddings.vectors(repo, query) if semantic else ([], {})
    candidates = []
    for row in records:
        card = row["data"]
        if kind and card.get("kind", "product") != kind:
            continue
        if source and card["source"] != source:
            continue
        if niche and not any(niche.lower() in tag.lower() for tag in card.get("niche_tags", [])):
            continue
        if since and (not card.get("published_at") or card["published_at"] < since):
            continue
        for i, text in enumerate(chunk(card["text"])):
            terms = Counter(words(card["name"] + " " + text))
            lexical = sum(min(3, terms[t]) for t in set(query_terms)) / max(1, len(set(query_terms)))
            combined = card["name"] + " " + text
            semantic_vec = stored.get(embeddings.key(combined))
            if lexical <= 0 and not semantic_vec:
                continue
            if semantic_vec:
                cosine = sum(a * b for a, b in zip(semantic_q, semantic_vec))
                if lexical <= 0 and cosine < 0.55:
                    continue
            else:
                vec = lexical_vector(combined)
                cosine = sum(a * b for a, b in zip(qvec, vec))
            candidates.append({"card": card, "chunk": i, "text": text, "lexical": lexical, "vector": cosine})
    ranked_lex = sorted(candidates, key=lambda x: (-x["lexical"], x["card"]["id"], x["chunk"]))
    ranked_vec = sorted(candidates, key=lambda x: (-x["vector"], x["card"]["id"], x["chunk"]))
    for rank, candidate in enumerate(ranked_lex):
        candidate["fusion"] = 1 / (60 + rank + 1)
    for rank, candidate in enumerate(ranked_vec):
        candidate["fusion"] += 1 / (60 + rank + 1)
        # Rerank with exact title coverage and phrase match; stable and cheap.
        title_overlap = len(set(query_terms) & set(words(candidate["card"]["name"])))
        phrase = 0.005 if query.lower() in candidate["text"].lower() else 0
        candidate["rerank"] = candidate["fusion"] + title_overlap * 0.001 + phrase
    ranked = sorted(candidates, key=lambda x: (-x["rerank"], x["card"]["id"], x["chunk"]))
    selected, seen = [], set()
    for item in ranked:
        card = item["card"]
        if card["id"] in seen:
            continue
        seen.add(card["id"])
        selected.append(
            Evidence(
                evidence_id=f"{card['id']}#c{item['chunk']}",
                card_id=card["id"],
                name=card["name"],
                quote=item["text"],
                source=card["source"],
                url=card["url"],
                independent_key=card["independent_key"],
                published_at=card.get("published_at"),
                fetched_at=card["fetched_at"],
                niche_tags=card.get("niche_tags", []),
                relevance=round(item["rerank"], 6),
                kind=card.get("kind", "product"),
            ).model_dump(mode="json")
        )
        if len(selected) >= limit:
            break
    result = {
        "evidence": selected,
        "retrieval_mode": "hybrid-semantic" if semantic else "lexical-vector-fusion",
        "semantic_embeddings": semantic,
        "total_cards": len(records),
    }
    repo.cache_set("retrieval:" + fingerprint, result, 300)
    return {**result, "cache_hit": False}


def check_claim(repo: Repository, claim: str, evidence_ids: list[str]) -> dict:
    quotes = []
    invalid = []
    for evidence_id in evidence_ids:
        try:
            card_id, number = evidence_id.rsplit("#c", 1)
            row = repo.one(cards, id=card_id)
            chunks = chunk(row["data"]["text"]) if row else []
            quote = chunks[int(number)] if int(number) >= 0 else None
            if quote:
                quotes.append(quote)
            else:
                invalid.append(evidence_id)
        except (ValueError, IndexError):
            invalid.append(evidence_id)

    # Conservative extractive verifier: actual matching excerpt is support; word overlap is not proof.
    def normalize(value):
        return " ".join(value.lower().split())

    supported = bool(claim.strip()) and not invalid and any(normalize(claim) in normalize(q) for q in quotes)
    return {
        "supported": supported,
        "invalid_ids": invalid,
        "reason": "Claim matches an evidence excerpt"
        if supported
        else "No exact supporting excerpt; claim removed pending stronger evidence",
    }


def trends(repo: Repository) -> dict:
    niches: dict[str, dict] = {}
    sources = Counter()
    fresh = 0
    today = datetime.now(timezone.utc)
    for row in repo.many(cards):
        c = row["data"]
        sources[c["source"]] += 1
        try:
            fresh += (today - datetime.fromisoformat(c["fetched_at"])).days <= 30
        except ValueError:
            pass
        for tag in c.get("niche_tags", ["general"]):
            n = niches.setdefault(
                tag, {"name": tag, "size": 0, "monthly": {}, "evidence_ids": [], "gaps": []}
            )
            n["size"] += 1
            n["evidence_ids"].append(c["id"] + "#c0")
            if c.get("published_at"):
                month = c["published_at"][:7]
                n["monthly"][month] = n["monthly"].get(month, 0) + 1
            if c.get("kind") in ("question", "complaint") and len(n["gaps"]) < 5:
                n["gaps"].append({"text": c["name"], "evidence_id": c["id"] + "#c0"})
    for n in niches.values():
        monthly = sorted(n["monthly"].items())
        n["trend"] = "insufficient_history"
        n["trend_slope"] = None
        if len(monthly) >= 3:
            start, end = monthly[0][0], monthly[-1][0]
            span = (int(end[:4]) - int(start[:4])) * 12 + int(end[5:7]) - int(start[5:7])
            if span > 0:
                slope = (monthly[-1][1] - monthly[0][1]) / span
                n["trend_slope"] = slope
                n["trend"] = "rising" if slope > 0.5 else "flat" if slope >= -0.5 else "declining"
        # Saturation requires competitor analysis, not merely a high mention count.
    return {
        "niches": sorted(niches.values(), key=lambda x: -x["size"]),
        "source_counts": dict(sources),
        "fresh_cards": fresh,
        "total_cards": sum(sources.values()),
    }
