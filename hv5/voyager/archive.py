"""Append-only JSONL archive with a verifiable SHA-256 hash chain."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

GENESIS = "0" * 64


def _canonical(record: dict[str, Any]) -> bytes:
    return json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


class VoyagerArchive:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, event: dict[str, Any]) -> str:
        if not isinstance(event, dict):
            raise TypeError("event must be a dictionary")
        previous = GENESIS
        if self.path.exists():
            verification = self.verify()
            if not verification["valid"]:
                raise ValueError(f"archive integrity failure at line {verification['line']}")
            previous = verification["last_hash"]
        envelope = {"previous_hash": previous, "event": event}
        digest = hashlib.sha256(_canonical(envelope)).hexdigest()
        row = {**envelope, "record_hash": digest}
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
            stream.flush()
        return digest

    def verify(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"valid": True, "records": 0, "last_hash": GENESIS, "line": None}
        previous = GENESIS
        count = 0
        with self.path.open("r", encoding="utf-8") as stream:
            for number, line in enumerate(stream, start=1):
                try:
                    row = json.loads(line)
                    envelope = {"previous_hash": row["previous_hash"], "event": row["event"]}
                    actual = hashlib.sha256(_canonical(envelope)).hexdigest()
                    if row["previous_hash"] != previous or row["record_hash"] != actual:
                        return {"valid": False, "records": count, "last_hash": previous, "line": number}
                except (ValueError, KeyError, TypeError):
                    return {"valid": False, "records": count, "last_hash": previous, "line": number}
                previous = actual
                count += 1
        return {"valid": True, "records": count, "last_hash": previous, "line": None}
