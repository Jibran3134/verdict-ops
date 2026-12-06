"""M2 repositories. SQLAlchemy Core keeps SQL out of route handlers."""

import hashlib
import json
import os
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (
    JSON,
    Column,
    Float,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    create_engine,
    delete,
    insert,
    select,
    text,
    update,
)
from sqlalchemy.exc import IntegrityError


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def uid(prefix: str) -> str:
    return prefix + "_" + secrets.token_hex(10)


metadata = MetaData()
users = Table(
    "users",
    metadata,
    Column("id", String, primary_key=True),
    Column("email", String, unique=True, nullable=False),
    Column("password_hash", Text),
    Column("created_at", String),
)
profiles = Table(
    "profiles",
    metadata,
    Column("user_id", String, primary_key=True),
    Column("data", JSON),
    Column("version", Integer, default=1),
)
sessions = Table(
    "sessions",
    metadata,
    Column("token_hash", String, primary_key=True),
    Column("user_id", String, nullable=False),
    Column("expires_at", Float),
)
ideas = Table(
    "ideas",
    metadata,
    Column("id", String, primary_key=True),
    Column("user_id", String, nullable=False, index=True),
    Column("title", String),
    Column("source", String),
    Column("created_at", String),
)
versions = Table(
    "idea_versions",
    metadata,
    Column("id", String, primary_key=True),
    Column("idea_id", String, nullable=False, index=True),
    Column("version", Integer),
    Column("data", JSON),
    Column("result", JSON),
    Column("created_at", String),
    UniqueConstraint("idea_id", "version"),
)
runs = Table(
    "runs",
    metadata,
    Column("id", String, primary_key=True),
    Column("user_id", String, nullable=False, index=True),
    Column("kind", String),
    Column("status", String, index=True),
    Column("data", JSON),
    Column("result", JSON),
    Column("error", Text),
    Column("steps", Integer, default=0),
    Column("tokens", Integer, default=0),
    Column("pages", Integer, default=0),
    Column("cost", Float, default=0),
    Column("reserved", Float, default=0),
    Column("created_at", String),
    Column("updated_at", String),
)
cards = Table(
    "cards",
    metadata,
    Column("id", String, primary_key=True),
    Column("canonical_url", String, unique=True, nullable=False),
    Column("content_hash", String, index=True),
    Column("data", JSON),
    Column("fetched_at", String),
)
events = Table(
    "trace_events",
    metadata,
    Column("seq", Integer, primary_key=True, autoincrement=True),
    Column("run_id", String, nullable=False, index=True),
    Column("data", JSON),
    Column("ts", String),
)
approvals = Table(
    "approvals",
    metadata,
    Column("id", String, primary_key=True),
    Column("run_id", String, index=True),
    Column("data", JSON),
    Column("created_at", String),
)
cache = Table(
    "cache",
    metadata,
    Column("key", String, primary_key=True),
    Column("data", JSON),
    Column("expires_at", Float),
)
schema_versions = Table("schema_versions", metadata, Column("version", Integer, primary_key=True))
reports = Table(
    "reports",
    metadata,
    Column("id", String, primary_key=True),
    Column("kind", String),
    Column("data", JSON),
    Column("created_at", String),
)
annotation_batches = Table(
    "annotation_batches", metadata,
    Column("id", String, primary_key=True), Column("owner_id", String, nullable=False, index=True),
    Column("name", String, nullable=False), Column("purpose", String, nullable=False), Column("created_at", String),
)
annotation_members = Table(
    "annotation_members", metadata,
    Column("batch_id", String, primary_key=True), Column("user_id", String, primary_key=True),
)
annotation_cases = Table(
    "annotation_cases", metadata,
    Column("id", String, primary_key=True), Column("batch_id", String, nullable=False, index=True),
    Column("seed_id", String, nullable=False), Column("position", Integer),
    Column("revision", Integer, nullable=False), Column("data", JSON, nullable=False),
    UniqueConstraint("batch_id", "seed_id"),
)
annotation_audit = Table(
    "annotation_audit", metadata,
    Column("id", String, primary_key=True), Column("batch_id", String, nullable=False, index=True),
    Column("case_id", String), Column("actor_id", String, nullable=False), Column("action", String),
    Column("revision", Integer), Column("data", JSON), Column("created_at", String),
)


class Repository:
    def __init__(self, url: str | None = None):
        url = url or os.getenv("DATABASE_URL", "sqlite:///./data/runtime/verdictops.db")
        if url.startswith("sqlite:///") and ":memory:" not in url:
            Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
        kwargs = (
            {"connect_args": {"check_same_thread": False, "timeout": 30}} if url.startswith("sqlite") else {}
        )
        self.engine = create_engine(url, pool_pre_ping=True, **kwargs)
        self.redis = None
        if os.getenv("REDIS_URL"):
            import redis

            self.redis = redis.Redis.from_url(
                os.environ["REDIS_URL"], socket_connect_timeout=0.3, socket_timeout=0.3, decode_responses=True
            )

    def migrate(self):
        from app.embeddings import embeddings

        assert embeddings.metadata is metadata
        with self.engine.begin() as conn:
            if self.engine.dialect.name == "postgresql":
                conn.execute(text("SELECT pg_advisory_xact_lock(4032001)"))
            metadata.create_all(conn)
            if conn.execute(select(schema_versions)).first() is None:
                conn.execute(insert(schema_versions).values(version=1))

    def one(self, table, **filters):
        with self.engine.connect() as conn:
            row = conn.execute(select(table).filter_by(**filters)).mappings().first()
            return dict(row) if row else None

    def many(self, table, **filters):
        with self.engine.connect() as conn:
            return [dict(r) for r in conn.execute(select(table).filter_by(**filters)).mappings()]

    def add(self, table, **values):
        with self.engine.begin() as conn:
            conn.execute(insert(table).values(**values))

    def change(self, table, filters: dict, **values):
        with self.engine.begin() as conn:
            return conn.execute(update(table).filter_by(**filters).values(**values)).rowcount

    def remove(self, table, **filters):
        with self.engine.begin() as conn:
            conn.execute(delete(table).filter_by(**filters))

    def cache_get(self, key: str):
        if self.redis:
            try:
                value = self.redis.get(key)
                if value is not None:
                    return json.loads(value)
            except Exception:
                pass  # Cache outage does not make the source-of-truth database unavailable.
        row = self.one(cache, key=key)
        return row["data"] if row and row["expires_at"] > time.time() else None

    def cache_set(self, key: str, value, ttl: int = 3600):
        if self.redis:
            try:
                self.redis.setex(key, ttl, json.dumps(value))
                return
            except Exception:
                pass
        dialect = self.engine.dialect.name
        if dialect == "postgresql":
            from sqlalchemy.dialects.postgresql import insert as upsert
        else:
            from sqlalchemy.dialects.sqlite import insert as upsert
        with self.engine.begin() as conn:
            statement = upsert(cache).values(key=key, data=value, expires_at=time.time() + ttl)
            conn.execute(
                statement.on_conflict_do_update(
                    index_elements=["key"],
                    set_={"data": statement.excluded.data, "expires_at": statement.excluded.expires_at},
                )
            )

    def cache_delete(self, key: str):
        if self.redis:
            try:
                self.redis.delete(key)
            except Exception:
                pass
        self.remove(cache, key=key)

    def trace(self, run_id: str, agent: str, kind: str, **fields):
        ts = now()
        data = {
            "run_id": run_id,
            "agent": agent,
            "kind": kind,
            "ts": ts,
            "parent_step": fields.pop("parent_step", None),
            "tokens_in": 0,
            "tokens_out": 0,
            "cost_usd": 0,
            "latency_ms": 0,
            "retries": 0,
            "cache_hit": False,
            "error": None,
            **fields,
        }
        with self.engine.begin() as conn:
            inserted = conn.execute(insert(events).values(run_id=run_id, data=data, ts=ts))
            data["step_id"] = inserted.inserted_primary_key[0]
            conn.execute(update(events).where(events.c.seq == data["step_id"]).values(data=data))
        print(json.dumps(data, ensure_ascii=True), flush=True)

    def upsert_card(self, card: dict) -> bool:
        from urllib.parse import urlsplit, urlunsplit

        raw = str(card["url"])
        parts = urlsplit(raw)
        # Preserve query strings: HN item IDs and Stack Exchange links may depend on them.
        canonical = urlunsplit(
            (parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), parts.query, "")
        )
        digest = hashlib.sha256(card["text"].encode()).hexdigest()
        key = "card_" + hashlib.sha256(canonical.encode()).hexdigest()[:16]
        payload = {**card, "id": key, "url": canonical, "fetched_at": card.get("fetched_at") or now()}
        values = dict(
            canonical_url=canonical, content_hash=digest, data=payload, fetched_at=payload["fetched_at"]
        )
        existing = self.one(cards, id=key)
        if existing:
            self.change(cards, {"id": key}, **values)
            return False
        # Exact syndicated text is one evidence card, not another independent source.
        if self.one(cards, content_hash=digest):
            return False
        try:
            self.add(cards, id=key, **values)
            return True
        except IntegrityError:
            return False

    def reserve(self, run_id: str, dollars: float = 0, tokens: int = 0, pages: int = 0):
        row = self.one(runs, id=run_id)
        if not row:
            raise ValueError("Unknown run")
        limits = row["data"]["limits"]
        with self.engine.begin() as conn:
            query = (
                update(runs)
                .where(
                    runs.c.id == run_id,
                    runs.c.steps + 1 <= limits["steps"],
                    runs.c.tokens + tokens <= limits["tokens"],
                    runs.c.pages + pages <= limits["pages"],
                    runs.c.cost + runs.c.reserved + dollars <= limits["cost"] + 1e-10,
                )
                .values(
                    steps=runs.c.steps + 1,
                    tokens=runs.c.tokens + tokens,
                    pages=runs.c.pages + pages,
                    reserved=runs.c.reserved + dollars,
                )
            )
            if conn.execute(query).rowcount != 1:
                raise BudgetExceeded("Next step exceeds approved cost, token, page, or step limit")

    def settle(self, run_id: str, reserved: float, actual: float,
               reserved_tokens: int = 0, actual_tokens: int | None = None):
        if actual > reserved + 1e-9:
            raise ValueError("Actual cost exceeded reservation")
        refund = 0
        if actual_tokens is not None:
            if not 0 <= actual_tokens <= reserved_tokens:
                raise ValueError("Actual tokens exceeded reservation")
            refund = reserved_tokens - actual_tokens
        with self.engine.begin() as conn:
            conn.execute(
                update(runs)
                .where(runs.c.id == run_id)
                .values(reserved=runs.c.reserved - reserved, cost=runs.c.cost + actual,
                        tokens=runs.c.tokens - refund)
            )


class BudgetExceeded(Exception):
    pass
