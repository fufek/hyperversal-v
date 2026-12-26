"""Symbolic Akashic chronicle: data-only, content-addressed research records."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Literal

from .archive_sync import SyncError, _digest


@dataclass(frozen=True)
class ResearchRecord:
    """A claim with provenance; no automatic truth promotion."""
    title: str
    claim: str
    status: Literal["hypothesis", "observed", "replicated", "retracted"]
    sources: tuple[str, ...]
    evidence_digests: tuple[str, ...]

    def __post_init__(self):
        if not isinstance(self.title, str) or not self.title.strip() or len(self.title) > 500:
            raise ValueError("invalid title")
        if not isinstance(self.claim, str) or not self.claim.strip() or len(self.claim) > 10000:
            raise ValueError("invalid claim")
        if self.status not in {"hypothesis", "observed", "replicated", "retracted"}:
            raise ValueError("invalid status")
        if not isinstance(self.sources, tuple) or not self.sources or any(
            not isinstance(s, str) or not s.strip() or len(s) > 2000 for s in self.sources
        ):
            raise ValueError("explicit sources required")
        if not isinstance(self.evidence_digests, tuple):
            raise ValueError("evidence must be immutable")
        for d in self.evidence_digests:
            if not isinstance(d, str) or len(d) != 64 or any(c not in "0123456789abcdef" for c in d):
                raise ValueError("invalid evidence digest")
        if self.status in {"observed", "replicated"} and not self.evidence_digests:
            raise ValueError("empirical status requires evidence")


def encode_record(record: ResearchRecord) -> tuple[str, bytes]:
    """Return digest and canonical UTF-8 bytes for inclusion in an archive."""
    if not isinstance(record, ResearchRecord):
        raise ValueError("research record required")
    payload = json.dumps({
        "type": "akashic-research-record/v1", "title": record.title,
        "claim": record.claim, "status": record.status,
        "sources": list(record.sources), "evidence_digests": list(record.evidence_digests),
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest(), payload
