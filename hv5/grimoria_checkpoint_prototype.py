"""Synthetic prototype for independently stored annotation-history checkpoints.

The checkpoint store is deliberately separate from ResearchMemory. This module
does not migrate or modify any existing research-memory database.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
from typing import Any


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


@dataclass(frozen=True)
class ChainHead:
    session_id: str
    event_count: int
    last_event_id: str
    head_hash: str

    def __post_init__(self) -> None:
        if not self.session_id:
            raise ValueError("session_id must be non-empty")
        if self.event_count < 1:
            raise ValueError("event_count must be positive")
        if not self.last_event_id or not self.head_hash:
            raise ValueError("last_event_id and head_hash must be non-empty")


@dataclass(frozen=True)
class Checkpoint:
    checkpoint_id: str
    sequence: int
    head: ChainHead
    previous_checkpoint_hash: str | None
    checkpoint_hash: str


def _checkpoint_hash(checkpoint_id: str, sequence: int, head: ChainHead,
                     previous_checkpoint_hash: str | None) -> str:
    payload = {
        "checkpoint_id": checkpoint_id,
        "sequence": sequence,
        "head": asdict(head),
        "previous_checkpoint_hash": previous_checkpoint_hash,
    }
    return hashlib.sha256(_canonical(payload)).hexdigest()


class FileCheckpointStore:
    """Append-only JSONL checkpoint prototype stored outside the DB directory.

    This is an operational separation, not a cryptographic trust boundary:
    anyone able to rewrite both the database and this file can rewrite history.
    """

    def __init__(self, path: str | os.PathLike[str]):
        self.path = Path(path)

    def append(self, head: ChainHead, *, checkpoint_id: str) -> Checkpoint:
        if not checkpoint_id:
            raise ValueError("checkpoint_id must be non-empty")
        records = self._read_all()
        session_records = [r for r in records if r["head"]["session_id"] == head.session_id]
        previous = session_records[-1] if session_records else None
        sequence = previous["sequence"] + 1 if previous else 1
        previous_hash = previous["checkpoint_hash"] if previous else None
        digest = _checkpoint_hash(checkpoint_id, sequence, head, previous_hash)
        record = {
            "checkpoint_id": checkpoint_id,
            "sequence": sequence,
            "head": asdict(head),
            "previous_checkpoint_hash": previous_hash,
            "checkpoint_hash": digest,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(_canonical(record).decode("utf-8") + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        return Checkpoint(
            checkpoint_id=checkpoint_id,
            sequence=sequence,
            head=head,
            previous_checkpoint_hash=previous_hash,
            checkpoint_hash=digest,
        )

    def latest(self, session_id: str) -> Checkpoint | None:
        records = [r for r in self._read_all() if r["head"]["session_id"] == session_id]
        if not records:
            return None
        self._verify_checkpoint_log(records)
        record = records[-1]
        return Checkpoint(
            checkpoint_id=record["checkpoint_id"],
            sequence=record["sequence"],
            head=ChainHead(**record["head"]),
            previous_checkpoint_hash=record["previous_checkpoint_hash"],
            checkpoint_hash=record["checkpoint_hash"],
        )

    def _read_all(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        records = []
        with self.path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"invalid checkpoint JSON at line {line_number}") from exc
                required = {
                    "checkpoint_id", "sequence", "head",
                    "previous_checkpoint_hash", "checkpoint_hash",
                }
                if set(record) != required:
                    raise ValueError(f"invalid checkpoint fields at line {line_number}")
                records.append(record)
        return records

    @staticmethod
    def _verify_checkpoint_log(records: list[dict[str, Any]]) -> None:
        previous_hash = None
        for expected_sequence, record in enumerate(records, start=1):
            head = ChainHead(**record["head"])
            expected_hash = _checkpoint_hash(
                record["checkpoint_id"], record["sequence"], head,
                record["previous_checkpoint_hash"],
            )
            if record["sequence"] != expected_sequence:
                raise ValueError("checkpoint sequence gap or reordering detected")
            if record["previous_checkpoint_hash"] != previous_hash:
                raise ValueError("checkpoint predecessor mismatch")
            if record["checkpoint_hash"] != expected_hash:
                raise ValueError("checkpoint hash mismatch")
            previous_hash = record["checkpoint_hash"]


def verify_chain_head(current: ChainHead, store: FileCheckpointStore) -> dict[str, Any]:
    """Compare the live event-chain head with its independently stored anchor."""
    checkpoint = store.latest(current.session_id)
    if checkpoint is None:
        return {
            "valid": False,
            "status": "checkpoint_missing",
            "reason": "No external checkpoint exists for this session.",
        }
    expected = checkpoint.head
    mismatches = []
    if current.event_count != expected.event_count:
        mismatches.append("event_count_mismatch")
    if current.last_event_id != expected.last_event_id:
        mismatches.append("last_event_id_mismatch")
    if current.head_hash != expected.head_hash:
        mismatches.append("head_hash_mismatch")
    if mismatches:
        return {
            "valid": False,
            "status": "chain_head_mismatch",
            "mismatches": mismatches,
            "checkpoint_id": checkpoint.checkpoint_id,
            "checkpoint_sequence": checkpoint.sequence,
        }
    return {
        "valid": True,
        "status": "anchored",
        "checkpoint_id": checkpoint.checkpoint_id,
        "checkpoint_sequence": checkpoint.sequence,
    }
