"""Append-only, hash-chained local audit log prototype.

The hash chain detects edits/deletions relative to a trusted checkpoint. It is
not tamper-proof against an attacker able to rewrite the whole file and is not
a substitute for signed external anchoring or OS-level access controls.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
from pathlib import Path
from typing import Any

_GENESIS = "0" * 64


class AuditIntegrityError(ValueError):
    """Raised when an audit chain is malformed or has been modified."""


def _canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


class HashChainAuditLog:
    """Append-only JSONL audit log with sequence and previous-event linkage."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _read_events(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        events: list[dict[str, Any]] = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, 1):
                try:
                    event = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise AuditIntegrityError(f"invalid JSON at audit line {line_number}") from exc
                if not isinstance(event, dict):
                    raise AuditIntegrityError(f"audit line {line_number} is not an object")
                events.append(event)
        return events

    @staticmethod
    def _event_hash(event_without_hash: dict[str, Any]) -> str:
        return hashlib.sha256(_canonical(event_without_hash)).hexdigest()

    def verify(self) -> int:
        previous = _GENESIS
        events = self._read_events()
        for expected_sequence, event in enumerate(events, 1):
            supplied_hash = event.get("event_hash")
            payload = {key: value for key, value in event.items() if key != "event_hash"}
            if event.get("sequence") != expected_sequence:
                raise AuditIntegrityError(f"unexpected sequence at audit line {expected_sequence}")
            if event.get("previous_hash") != previous:
                raise AuditIntegrityError(f"broken previous_hash at audit line {expected_sequence}")
            calculated = self._event_hash(payload)
            if supplied_hash != calculated:
                raise AuditIntegrityError(f"event hash mismatch at audit line {expected_sequence}")
            previous = supplied_hash
        return len(events)

    def append(
        self,
        *,
        timestamp: int,
        actor: str,
        action: str,
        resource: str,
        outcome: str,
        policy_version: str,
        request_id: str,
    ) -> dict[str, Any]:
        fields = {
            "timestamp": timestamp,
            "actor": actor,
            "action": action,
            "resource": resource,
            "outcome": outcome,
            "policy_version": policy_version,
            "request_id": request_id,
        }
        if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp <= 0:
            raise ValueError("timestamp must be a positive Unix timestamp")
        if any(not isinstance(value, str) or not value.strip() for key, value in fields.items() if key != "timestamp"):
            raise ValueError("audit text fields must be non-empty strings")
        with self._lock:
            count = self.verify()
            previous = _GENESIS if count == 0 else self._read_events()[-1]["event_hash"]
            payload = {"sequence": count + 1, "previous_hash": previous, **fields}
            event = {**payload, "event_hash": self._event_hash(payload)}
            encoded = _canonical(event) + b"\\n"
            flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
            descriptor = os.open(self.path, flags, 0o600)
            try:
                view = memoryview(encoded)
                while view:
                    written = os.write(descriptor, view)
                    if written <= 0:
                        raise OSError("short write while appending audit event")
                    view = view[written:]
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
            return event
