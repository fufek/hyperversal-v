"""Append-only hash-chained memory for bounded cognitive research cycles."""
from __future__ import annotations
import hashlib, json, os
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0"
GENESIS_HASH = "0" * 64
EVENT_TYPES = {"observation","hypothesis","critique","experiment_proposal","experiment_result","reflection","decision","correction"}

class MemoryIntegrityError(ValueError):
    """Malformed, inconsistent, or tampered memory ledger."""

def canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise MemoryIntegrityError("memory values must be finite JSON data") from exc

def _digest(value: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()

def _validate_payload(event_type: str, payload: Any) -> dict[str, Any]:
    if event_type not in EVENT_TYPES:
        raise MemoryIntegrityError("unsupported memory event type")
    if not isinstance(payload, dict):
        raise MemoryIntegrityError("event payload must be a JSON object")
    copied = json.loads(canonical_json(payload))
    refs = copied.get("evidence_refs", [])
    if not isinstance(refs, list):
        raise MemoryIntegrityError("evidence_refs must be a list")
    for ref in refs:
        if not isinstance(ref, dict):
            raise MemoryIntegrityError("each evidence reference must be an object")
        digest = ref.get("sha256")
        if not isinstance(digest, str) or len(digest) != 64:
            raise MemoryIntegrityError("evidence reference requires a SHA-256 digest")
        try: int(digest, 16)
        except ValueError as exc:
            raise MemoryIntegrityError("evidence digest must be hexadecimal") from exc
    return copied

def _body(sequence: int, previous_hash: str, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {"schema_version": SCHEMA_VERSION, "sequence": sequence, "previous_hash": previous_hash, "event_type": event_type, "payload": payload}

def _safe_path(path: str | os.PathLike[str]) -> Path:
    target = Path(path)
    if target.is_symlink() or (target.parent.exists() and target.parent.is_symlink()):
        raise MemoryIntegrityError("memory path must not be a symlink")
    return target

def verify_memory(path: str | os.PathLike[str]) -> dict[str, Any]:
    target = _safe_path(path)
    if not target.exists():
        return {"valid": True, "event_count": 0, "head_hash": GENESIS_HASH, "events": []}
    events, previous_hash = [], GENESIS_HASH
    try:
        with target.open("rb") as stream:
            for sequence, line in enumerate(stream, start=1):
                if not line.endswith(b"\n"):
                    raise MemoryIntegrityError("ledger ends with an incomplete record")
                try: record = json.loads(line)
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise MemoryIntegrityError("ledger contains invalid JSON") from exc
                if not isinstance(record, dict):
                    raise MemoryIntegrityError("memory record must be an object")
                body = {key: record.get(key) for key in ("schema_version","sequence","previous_hash","event_type","payload")}
                if body["schema_version"] != SCHEMA_VERSION:
                    raise MemoryIntegrityError("unsupported memory schema version")
                if body["sequence"] != sequence:
                    raise MemoryIntegrityError("memory sequence gap or reordering")
                if body["previous_hash"] != previous_hash:
                    raise MemoryIntegrityError("memory hash-chain link mismatch")
                if _validate_payload(body["event_type"], body["payload"]) != body["payload"]:
                    raise MemoryIntegrityError("memory payload is not canonical JSON data")
                expected = _digest(body)
                if record.get("event_hash") != expected:
                    raise MemoryIntegrityError("memory event digest mismatch")
                if set(record) != set(body) | {"event_hash"}:
                    raise MemoryIntegrityError("memory record has unexpected fields")
                events.append(record)
                previous_hash = expected
    except OSError as exc:
        raise MemoryIntegrityError("could not read memory ledger") from exc
    return {"valid": True, "event_count": len(events), "head_hash": previous_hash, "events": events}

def append_memory_event(path: str | os.PathLike[str], event_type: str, payload: dict[str, Any], *, expected_head_hash: str | None = None) -> dict[str, Any]:
    """Append one event. Caller must serialize writers; optional head prevents stale updates."""
    target = _safe_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    state = verify_memory(target)
    head = state["head_hash"]
    if expected_head_hash is not None and expected_head_hash != head:
        raise MemoryIntegrityError("stale memory head; reload before appending")
    body = _body(state["event_count"] + 1, head, event_type, _validate_payload(event_type, payload))
    record = dict(body, event_hash=_digest(body))
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    if hasattr(os, "O_NOFOLLOW"): flags |= os.O_NOFOLLOW
    descriptor = os.open(target, flags, 0o600)
    try:
        with os.fdopen(descriptor, "ab", closefd=True) as stream:
            stream.write(canonical_json(record) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as exc:
        raise MemoryIntegrityError("could not append memory event") from exc
    return record

def recall_memory(path: str | os.PathLike[str], *, event_types: list[str] | None = None, entity_id: str | None = None) -> dict[str, Any]:
    """Verify full ledger, then return matching events chronologically."""
    state = verify_memory(path)
    if event_types is not None and (not isinstance(event_types, list) or any(x not in EVENT_TYPES for x in event_types)):
        raise MemoryIntegrityError("event_types contains an unsupported event type")
    matches = []
    for record in state["events"]:
        payload = record["payload"]
        if event_types is not None and record["event_type"] not in event_types: continue
        if entity_id is not None and payload.get("entity_id") != entity_id: continue
        matches.append(record)
    return {"valid": True, "head_hash": state["head_hash"], "event_count": state["event_count"], "matches": matches}
