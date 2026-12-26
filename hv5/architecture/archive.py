"""HV-MEM-001: append-only, provenance-aware civilizational archive primitives.

The archive stores exact supplied bytes and canonical manifests by SHA-256.
It does not fetch URLs, authenticate historical truth, enforce access control,
or replicate data across machines.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Protocol

from .audit import HashChainAuditLog
from .evidence import ImmutableEvidenceStore

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_SCHEMA = "HV-MEM-001/1"


class ArchiveError(ValueError):
    """Invalid archive metadata or record."""


class ArchiveIntegrityError(ArchiveError):
    """Stored archive content or manifest failed integrity verification."""


class AuditWriter(Protocol):
    def append(
        self, *, timestamp: int, actor: str, action: str, resource: str,
        outcome: str, policy_version: str, request_id: str,
    ) -> dict[str, Any]: ...


@dataclass(frozen=True)
class ArchiveReceipt:
    record_digest: str
    content_digest: str
    schema_version: str
    supersedes: str | None


@dataclass(frozen=True)
class ArchivedItem:
    record_digest: str
    content_digest: str
    metadata: dict[str, Any]
    content: bytes


def _canonical(value: dict[str, Any]) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ArchiveError("archive metadata must be canonical JSON data") from exc


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _required_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ArchiveError(f"{field} must be a non-empty string")
    return value.strip()


def _validate_digest(value: str | None, field: str) -> None:
    if value is not None and (not isinstance(value, str) or not _DIGEST.fullmatch(value)):
        raise ArchiveError(f"{field} must be a lowercase SHA-256 digest")


class CivilizationalArchive:
    """Append-only archive over injected content-addressed storage and audit."""

    def __init__(
        self,
        *,
        store: ImmutableEvidenceStore,
        audit: AuditWriter,
        actor: str,
        policy_version: str = _SCHEMA,
    ) -> None:
        if not callable(getattr(store, "put", None)) or not callable(getattr(store, "get", None)):
            raise ArchiveError("a host-provided content-addressed store is required")
        if not callable(getattr(audit, "append", None)):
            raise ArchiveError("a host-provided durable audit writer is required")
        self._store = store
        self._audit = audit
        self._actor = _required_text(actor, "actor")
        self._policy_version = _required_text(policy_version, "policy_version")

    def archive(
        self,
        content: bytes,
        *,
        title: str,
        creators: tuple[str, ...],
        source_reference: str,
        captured_at: int,
        media_type: str,
        language: str,
        rights_statement: str,
        provenance: tuple[str, ...] = (),
        supersedes: str | None = None,
        request_id: str,
    ) -> ArchiveReceipt:
        """Store exact bytes and a new manifest; never overwrites an earlier record.

        source_reference is descriptive provenance, not a fetched or authenticated URL.
        Superseding a record creates a new linked manifest and preserves the old one.
        """
        if not isinstance(content, bytes):
            raise ArchiveError("content must be exact source bytes")
        title = _required_text(title, "title")
        source_reference = _required_text(source_reference, "source_reference")
        media_type = _required_text(media_type, "media_type")
        language = _required_text(language, "language")
        rights_statement = _required_text(rights_statement, "rights_statement")
        request_id = _required_text(request_id, "request_id")
        if not isinstance(creators, tuple) or not creators or not all(
            isinstance(item, str) and item.strip() for item in creators
        ):
            raise ArchiveError("creators must be a non-empty tuple of names or credited entities")
        if not isinstance(provenance, tuple) or not all(
            isinstance(item, str) and item.strip() for item in provenance
        ):
            raise ArchiveError("provenance must be a tuple of non-empty text entries")
        if isinstance(captured_at, bool) or not isinstance(captured_at, int) or captured_at <= 0:
            raise ArchiveError("captured_at must be a positive Unix timestamp")
        _validate_digest(supersedes, "supersedes")
        if supersedes is not None:
            try:
                previous_manifest = self._store.get(supersedes)
            except (FileNotFoundError, OSError, ValueError) as exc:
                raise ArchiveError("superseded archive record does not exist") from exc
            if _sha256(previous_manifest) != supersedes:
                raise ArchiveIntegrityError("superseded manifest digest mismatch")
            try:
                previous = json.loads(previous_manifest)
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ArchiveIntegrityError("superseded manifest is malformed") from exc
            if previous.get("schema_version") != _SCHEMA:
                raise ArchiveError("superseded record uses an unsupported schema")

        content_digest = self._store.put(content)
        manifest = {
            "schema_version": _SCHEMA,
            "title": title,
            "creators": list(creators),
            "source_reference": source_reference,
            "captured_at": captured_at,
            "media_type": media_type,
            "language": language,
            "rights_statement": rights_statement,
            "provenance": list(provenance),
            "content_digest": content_digest,
            "content_size": len(content),
            "supersedes": supersedes,
        }
        manifest_bytes = _canonical(manifest)
        record_digest = self._store.put(manifest_bytes)
        try:
            self._audit.append(
                timestamp=captured_at,
                actor=self._actor,
                action="memory.archive.create",
                resource=record_digest,
                outcome="ALLOW",
                policy_version=self._policy_version,
                request_id=request_id,
            )
        except Exception as exc:
            # Content-addressed blobs may remain as unindexed evidence; no receipt
            # is issued unless the durable audit append succeeds.
            raise ArchiveError("durable audit append failed; archive receipt withheld") from exc
        return ArchiveReceipt(
            record_digest=record_digest,
            content_digest=content_digest,
            schema_version=_SCHEMA,
            supersedes=supersedes,
        )

    def retrieve(self, record_digest: str) -> ArchivedItem:
        """Retrieve and verify both manifest and original bytes by content address."""
        _validate_digest(record_digest, "record_digest")
        try:
            manifest_bytes = self._store.get(record_digest)
        except (FileNotFoundError, OSError, ValueError) as exc:
            raise ArchiveError("archive record not found") from exc
        if _sha256(manifest_bytes) != record_digest:
            raise ArchiveIntegrityError("manifest digest verification failed")
        try:
            manifest = json.loads(manifest_bytes)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ArchiveIntegrityError("archive manifest is malformed") from exc
        if not isinstance(manifest, dict) or manifest.get("schema_version") != _SCHEMA:
            raise ArchiveIntegrityError("unsupported archive manifest schema")
        content_digest = manifest.get("content_digest")
        _validate_digest(content_digest, "content_digest")
        try:
            content = self._store.get(content_digest)
        except (FileNotFoundError, OSError, ValueError) as exc:
            raise ArchiveIntegrityError("archived source bytes are missing") from exc
        if _sha256(content) != content_digest:
            raise ArchiveIntegrityError("source content digest verification failed")
        if manifest.get("content_size") != len(content):
            raise ArchiveIntegrityError("source content size does not match manifest")
        return ArchivedItem(
            record_digest=record_digest,
            content_digest=content_digest,
            metadata=manifest,
            content=content,
        )
