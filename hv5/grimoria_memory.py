"""Durable, provenance-aware research memory for Grimoria."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from typing import Any

SCHEMA_VERSION = 1
SIDES = {"recto", "verso", "not_applicable", "unknown"}
ASSET_STATES = {"registered", "identity_unverified", "metadata_verified", "pixels_inspected", "rejected"}


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def _json(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise ValueError("metadata must be JSON serializable") from exc


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class AssetRecord:
    asset_id: str
    source_id: str
    sha256: str
    byte_length: int
    media_type: str
    original_uri: str
    repository: str
    shelfmark: str
    folio: str
    side: str
    retrieved_at: str
    rights: str
    verification_status: str
    width: int | None = None
    height: int | None = None
    metadata: dict[str, Any] | None = None


class ResearchMemory:
    """SQLite metadata ledger plus a SHA-256-addressed immutable object store."""

    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.objects = self.root / "objects" / "sha256"
        self.root.mkdir(parents=True, exist_ok=True)
        self.objects.mkdir(parents=True, exist_ok=True)
        self.database = self.root / "grimoria-memory.sqlite3"
        self._initialize()

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS schema_info (version INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS sources (
                    source_id TEXT PRIMARY KEY, title TEXT NOT NULL,
                    source_type TEXT NOT NULL, repository TEXT NOT NULL,
                    locator TEXT NOT NULL, accessed_at TEXT NOT NULL,
                    rights TEXT NOT NULL, metadata_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS assets (
                    asset_id TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL REFERENCES sources(source_id),
                    sha256 TEXT NOT NULL, byte_length INTEGER NOT NULL CHECK(byte_length >= 0),
                    media_type TEXT NOT NULL, original_uri TEXT NOT NULL,
                    repository TEXT NOT NULL, shelfmark TEXT NOT NULL, folio TEXT NOT NULL,
                    side TEXT NOT NULL, retrieved_at TEXT NOT NULL, rights TEXT NOT NULL,
                    verification_status TEXT NOT NULL, width INTEGER, height INTEGER,
                    metadata_json TEXT NOT NULL,
                    UNIQUE(source_id, sha256, folio, side)
                );
                CREATE TABLE IF NOT EXISTS transformations (
                    transformation_id TEXT PRIMARY KEY,
                    input_asset_id TEXT NOT NULL REFERENCES assets(asset_id),
                    output_asset_id TEXT NOT NULL REFERENCES assets(asset_id),
                    operation TEXT NOT NULL, parameters_json TEXT NOT NULL,
                    software TEXT NOT NULL, created_at TEXT NOT NULL,
                    CHECK(input_asset_id <> output_asset_id)
                );
                CREATE TABLE IF NOT EXISTS research_events (
                    event_id TEXT PRIMARY KEY, event_type TEXT NOT NULL,
                    entity_type TEXT NOT NULL, entity_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL, created_at TEXT NOT NULL,
                    supersedes_event_id TEXT REFERENCES research_events(event_id)
                );
                CREATE INDEX IF NOT EXISTS idx_assets_sha256 ON assets(sha256);
                CREATE INDEX IF NOT EXISTS idx_events_entity ON research_events(entity_type, entity_id);
                CREATE TRIGGER IF NOT EXISTS sources_no_update BEFORE UPDATE ON sources
                    BEGIN SELECT RAISE(ABORT, 'sources are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS sources_no_delete BEFORE DELETE ON sources
                    BEGIN SELECT RAISE(ABORT, 'sources are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS assets_no_update BEFORE UPDATE ON assets
                    BEGIN SELECT RAISE(ABORT, 'assets are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS assets_no_delete BEFORE DELETE ON assets
                    BEGIN SELECT RAISE(ABORT, 'assets are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS transformations_no_update BEFORE UPDATE ON transformations
                    BEGIN SELECT RAISE(ABORT, 'transformations are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS transformations_no_delete BEFORE DELETE ON transformations
                    BEGIN SELECT RAISE(ABORT, 'transformations are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON research_events
                    BEGIN SELECT RAISE(ABORT, 'research events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON research_events
                    BEGIN SELECT RAISE(ABORT, 'research events are append-only'); END;
            """)
            versions = db.execute("SELECT version FROM schema_info").fetchall()
            if not versions:
                db.execute("INSERT INTO schema_info(version) VALUES (?)", (SCHEMA_VERSION,))
            elif len(versions) != 1 or versions[0]["version"] != SCHEMA_VERSION:
                raise RuntimeError("unsupported or inconsistent research-memory schema version")

    def add_source(self, *, source_id: str, title: str, source_type: str,
                   repository: str, locator: str, accessed_at: str,
                   rights: str, metadata: dict[str, Any] | None = None) -> None:
        values = (
            _required(source_id, "source_id"), _required(title, "title"),
            _required(source_type, "source_type"), _required(repository, "repository"),
            _required(locator, "locator"), _required(accessed_at, "accessed_at"),
            _required(rights, "rights"), _json(metadata or {}),
        )
        with self._connect() as db:
            db.execute("INSERT INTO sources VALUES (?, ?, ?, ?, ?, ?, ?, ?)", values)

    def add_asset(self, *, asset_id: str, source_id: str, content: bytes,
                  media_type: str, original_uri: str, repository: str,
                  shelfmark: str, folio: str, side: str, retrieved_at: str,
                  rights: str, verification_status: str = "registered",
                  width: int | None = None, height: int | None = None,
                  metadata: dict[str, Any] | None = None) -> AssetRecord:
        _required(asset_id, "asset_id")
        _required(source_id, "source_id")
        if not isinstance(content, bytes):
            raise ValueError("content must be bytes")
        if side not in SIDES:
            raise ValueError(f"side must be one of {sorted(SIDES)}")
        if verification_status not in ASSET_STATES:
            raise ValueError("unknown verification_status")
        if width is not None and (type(width) is not int or width <= 0):
            raise ValueError("width must be a positive integer or None")
        if height is not None and (type(height) is not int or height <= 0):
            raise ValueError("height must be a positive integer or None")
        sha = hashlib.sha256(content).hexdigest()
        target = self.objects / sha[:2] / sha
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if target.read_bytes() != content:
                raise RuntimeError("content-address collision or corrupted object")
        else:
            fd, temporary = tempfile.mkstemp(dir=target.parent, prefix=".incoming-")
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(content)
                    stream.flush()
                    os.fsync(stream.fileno())
                try:
                    os.link(temporary, target)
                except FileExistsError:
                    if target.read_bytes() != content:
                        raise RuntimeError("content-address collision or corrupted object")
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
        record = AssetRecord(
            asset_id=asset_id, source_id=source_id, sha256=sha,
            byte_length=len(content), media_type=_required(media_type, "media_type"),
            original_uri=_required(original_uri, "original_uri"),
            repository=_required(repository, "repository"),
            shelfmark=_required(shelfmark, "shelfmark"),
            folio=_required(folio, "folio"), side=side,
            retrieved_at=_required(retrieved_at, "retrieved_at"),
            rights=_required(rights, "rights"), verification_status=verification_status,
            width=width, height=height, metadata=metadata or {},
        )
        with self._connect() as db:
            db.execute(
                "INSERT INTO assets VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (record.asset_id, record.source_id, record.sha256, record.byte_length,
                 record.media_type, record.original_uri, record.repository, record.shelfmark,
                 record.folio, record.side, record.retrieved_at, record.rights,
                 record.verification_status, record.width, record.height, _json(record.metadata)),
            )
        return record

    def add_transformation(self, *, transformation_id: str, input_asset_id: str,
                           output_asset_id: str, operation: str,
                           parameters: dict[str, Any], software: str, created_at: str) -> None:
        with self._connect() as db:
            db.execute(
                "INSERT INTO transformations VALUES (?, ?, ?, ?, ?, ?, ?)",
                (_required(transformation_id, "transformation_id"),
                 _required(input_asset_id, "input_asset_id"),
                 _required(output_asset_id, "output_asset_id"),
                 _required(operation, "operation"), _json(parameters),
                 _required(software, "software"), _required(created_at, "created_at")),
            )

    def append_event(self, *, event_id: str, event_type: str, entity_type: str,
                     entity_id: str, payload: dict[str, Any],
                     supersedes_event_id: str | None = None,
                     created_at: str | None = None) -> None:
        """Append an observation, hypothesis, review, or correction event."""
        with self._connect() as db:
            db.execute(
                "INSERT INTO research_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                (_required(event_id, "event_id"), _required(event_type, "event_type"),
                 _required(entity_type, "entity_type"), _required(entity_id, "entity_id"),
                 _json(payload), created_at or _utc_now(), supersedes_event_id),
            )

    def verify_assets(self) -> list[dict[str, str]]:
        failures: list[dict[str, str]] = []
        with self._connect() as db:
            rows = db.execute("SELECT asset_id, sha256, byte_length FROM assets ORDER BY asset_id")
            for row in rows:
                path = self.objects / row["sha256"][:2] / row["sha256"]
                if not path.is_file():
                    failures.append({"asset_id": row["asset_id"], "problem": "missing_blob"})
                    continue
                content = path.read_bytes()
                if len(content) != row["byte_length"]:
                    failures.append({"asset_id": row["asset_id"], "problem": "byte_length_mismatch"})
                elif hashlib.sha256(content).hexdigest() != row["sha256"]:
                    failures.append({"asset_id": row["asset_id"], "problem": "sha256_mismatch"})
        return failures

    def export_manifest(self) -> dict[str, Any]:
        """Export deterministic metadata; binary assets remain in the object store."""
        with self._connect() as db:
            result: dict[str, Any] = {"schema": "grimoria.research_memory.v1"}
            for table in ("sources", "assets", "transformations", "research_events"):
                result[table] = []
                ordering = "created_at, event_id" if table == "research_events" else "1"
                for row in db.execute(f"SELECT * FROM {table} ORDER BY {ordering}").fetchall():
                    item = dict(row)
                    for key in tuple(item):
                        if key.endswith("_json"):
                            item[key[:-5]] = json.loads(item.pop(key))
                    result[table].append(item)
            return result

    def to_json(self) -> str:
        return json.dumps(self.export_manifest(), ensure_ascii=False, sort_keys=True, indent=2)
