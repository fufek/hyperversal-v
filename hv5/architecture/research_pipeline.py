"""HV-RESEARCH-004: scheduled, durable research ingestion pipeline.

The host owns scheduling and HTTP transport. This module performs one bounded
cycle, persists immutable records and exposes a content inventory for sync.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable
from urllib.parse import urlsplit

from .akashic_chronicle import ResearchRecord, encode_record
from .research_sources import ResearchQuery, search_source


class ResearchPipelineError(RuntimeError):
    pass


@dataclass(frozen=True)
class PipelinePolicy:
    interval_seconds: int = 86400
    max_records_per_source: int = 25
    max_response_bytes: int = 2_000_000
    sources: tuple[str, ...] = ("arxiv", "crossref", "openalex")

    def __post_init__(self):
        if type(self.interval_seconds) is not int or self.interval_seconds < 60:
            raise ValueError("interval_seconds must be >= 60")
        if type(self.max_records_per_source) is not int or not 1 <= self.max_records_per_source <= 100:
            raise ValueError("max_records_per_source must be 1..100")
        if type(self.max_response_bytes) is not int or not 1024 <= self.max_response_bytes <= 10_000_000:
            raise ValueError("max_response_bytes must be 1024..10000000")
        if not self.sources or len(set(self.sources)) != len(self.sources) or any(
            s not in {"arxiv", "crossref", "openalex"} for s in self.sources
        ):
            raise ValueError("unsupported or duplicate source")


@dataclass(frozen=True)
class CycleReport:
    started_at: int
    finished_at: int
    fetched: int
    inserted: int
    duplicates: int
    failed_sources: tuple[str, ...]
    next_run_at: int


def _identity(source_urls: Iterable[str]) -> str:
    """Stable identity: DOI first, otherwise canonical source URL."""
    urls = sorted(set(source_urls))
    for url in urls:
        path = urlsplit(url).path
        if urlsplit(url).hostname == "doi.org":
            doi = path.lstrip("/").lower()
            if doi:
                return "doi:" + doi
    if not urls:
        raise ValueError("record requires source URL")
    return "url:" + urls[0].rstrip("/").lower()


class ResearchPipeline:
    """SQLite-backed chronicle intake; no implicit network or background thread."""

    def __init__(self, path: str | Path, *, policy: PipelinePolicy = PipelinePolicy()):
        self.path = Path(path)
        self.policy = policy
        if not self.path.parent.exists() or not self.path.parent.is_dir() or self.path.is_symlink():
            raise ResearchPipelineError("database parent must exist and path must not be a symlink")
        try:
            with closing(self._connect()) as db:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("PRAGMA synchronous=FULL")
                db.executescript("""
                    CREATE TABLE IF NOT EXISTS research_records (
                        digest TEXT PRIMARY KEY,
                        identity TEXT NOT NULL UNIQUE,
                        payload BLOB NOT NULL,
                        first_seen_at INTEGER NOT NULL,
                        source TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS research_schedule (
                        singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                        next_run_at INTEGER NOT NULL,
                        last_run_at INTEGER
                    );
                    INSERT OR IGNORE INTO research_schedule(singleton,next_run_at,last_run_at)
                    VALUES(1,0,NULL);
                """)
            self.path.chmod(0o600)
        except (OSError, sqlite3.Error) as exc:
            raise ResearchPipelineError("could not initialize research store") from exc

    def _connect(self):
        if self.path.is_symlink():
            raise ResearchPipelineError("database path must not be a symlink")
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.execute("PRAGMA busy_timeout=10000")
        db.execute("PRAGMA synchronous=FULL")
        return db

    @property
    def next_run_at(self) -> int:
        with closing(self._connect()) as db:
            return db.execute("SELECT next_run_at FROM research_schedule WHERE singleton=1").fetchone()[0]

    def run_once(self, query: str, fetch: Callable[[str, int], bytes], *, now: int | None = None,
                 force: bool = False) -> CycleReport:
        """Run one due cycle; caller provides safe bounded HTTPS transport.

        Transport must enforce TLS, redirect host allowlisting, DNS/IP restrictions,
        connect/read timeouts, response streaming limits and rate limits.
        """
        if not isinstance(query, str) or not query.strip() or len(query) > 300:
            raise ResearchPipelineError("invalid research query")
        if not callable(fetch):
            raise ResearchPipelineError("host transport callback required")
        started = int(time.time()) if now is None else now
        if isinstance(started, bool) or not isinstance(started, int) or started < 0:
            raise ResearchPipelineError("invalid cycle timestamp")
        with closing(self._connect()) as db:
            due = db.execute("SELECT next_run_at FROM research_schedule WHERE singleton=1").fetchone()[0]
        if not force and started < due:
            raise ResearchPipelineError("research cycle is not due")

        fetched = inserted = duplicates = 0
        failed = []
        staged = []
        rq = ResearchQuery(query, self.policy.max_records_per_source)
        for source in self.policy.sources:
            try:
                items = search_source(source, rq, fetch, max_bytes=self.policy.max_response_bytes)
                fetched += len(items)
                for item in items:
                    record = ResearchRecord(
                        title=item["title"], claim=item["claim"], status="hypothesis",
                        sources=(item["sources"][0],), evidence_digests=(),
                    )
                    digest, payload = encode_record(record)
                    staged.append((digest, payload, _identity(record.sources), source))
            except Exception:
                # A failed source is isolated; successful sources can still commit.
                failed.append(source)

        try:
            with closing(self._connect()) as db:
                db.execute("BEGIN IMMEDIATE")
                for digest, payload, identity, source in staged:
                    existing = db.execute(
                        "SELECT digest,payload FROM research_records WHERE identity=?", (identity,)
                    ).fetchone()
                    if existing:
                        if existing[1] != payload and existing[0] != digest:
                            # Same DOI/URL with changed metadata: preserve old evidence;
                            # report duplicate for owner review instead of overwriting.
                            duplicates += 1
                        else:
                            duplicates += 1
                        continue
                    db.execute(
                        "INSERT INTO research_records(digest,identity,payload,first_seen_at,source) VALUES(?,?,?,?,?)",
                        (digest, identity, payload, started, source),
                    )
                    inserted += 1
                next_at = started + self.policy.interval_seconds
                db.execute(
                    "UPDATE research_schedule SET next_run_at=?,last_run_at=? WHERE singleton=1",
                    (next_at, started),
                )
                db.execute("COMMIT")
            return CycleReport(started, int(time.time()), fetched, inserted, duplicates,
                               tuple(failed), next_at)
        except (OSError, sqlite3.Error) as exc:
            raise ResearchPipelineError("research cycle persistence failed") from exc

    def inventory(self) -> tuple[tuple[str, bytes], ...]:
        """Return verified immutable records for incremental archive sync."""
        try:
            with closing(self._connect()) as db:
                rows = db.execute("SELECT digest,payload FROM research_records ORDER BY digest").fetchall()
            result = []
            for digest, payload in rows:
                payload = bytes(payload)
                if hashlib.sha256(payload).hexdigest() != digest:
                    raise ResearchPipelineError("chronicle record integrity failure")
                result.append((digest, payload))
            return tuple(result)
        except (OSError, sqlite3.Error) as exc:
            raise ResearchPipelineError("could not read chronicle inventory") from exc

    def export_inventory_digests(self) -> tuple[str, ...]:
        return tuple(digest for digest, _ in self.inventory())
