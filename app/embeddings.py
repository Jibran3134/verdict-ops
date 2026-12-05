"""Optional local ONNX semantic embeddings. Artifacts are downloaded at image build, never runtime."""

import hashlib
import os
from functools import lru_cache

from sqlalchemy import JSON, Column, String, Table, select

from app.db import Repository, cards, metadata

embeddings = Table(
    "card_embeddings",
    metadata,
    Column("key", String, primary_key=True),
    Column("model", String),
    Column("vector", JSON),
)


@lru_cache(maxsize=1)
def model():
    from fastembed import TextEmbedding

    return TextEmbedding(
        model_name=os.environ["SEMANTIC_MODEL"], cache_dir="/models", local_files_only=True, threads=2
    )


def enabled():
    return bool(os.getenv("SEMANTIC_MODEL"))


def key(text: str):
    return hashlib.sha256((os.getenv("SEMANTIC_MODEL", "") + ":" + text).encode()).hexdigest()


def index(repo: Repository):
    from app.retrieval import chunk

    name = os.environ["SEMANTIC_MODEL"]
    existing = {r["key"] for r in repo.many(embeddings, model=name)}
    pending = {}
    for row in repo.many(cards):
        card = row["data"]
        for text in chunk(card["text"]):
            combined = card["name"] + " " + text
            digest = key(combined)
            if digest not in existing:
                pending[digest] = combined
    entries = list(pending.items())
    if entries:
        vectors = model().passage_embed([text for _, text in entries], batch_size=16)
        for (digest, _), vector in zip(entries, vectors):
            if repo.engine.dialect.name == "postgresql":
                from sqlalchemy.dialects.postgresql import insert
            else:
                from sqlalchemy.dialects.sqlite import insert
            with repo.engine.begin() as conn:
                conn.execute(
                    insert(embeddings)
                    .values(key=digest, model=name, vector=vector.tolist())
                    .on_conflict_do_nothing(index_elements=["key"])
                )
    return len(entries)


def vectors(repo: Repository, query: str):
    name = os.environ["SEMANTIC_MODEL"]
    with repo.engine.connect() as conn:
        rows = conn.execute(select(embeddings).where(embeddings.c.model == name)).mappings()
        stored = {row["key"]: row["vector"] for row in rows}
    qvec = next(model().query_embed(query)).tolist()
    return qvec, stored
