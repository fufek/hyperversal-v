"""Conservative candidate-conflict detection for research records.

Outputs review leads, never scientific verdicts or automatic truth changes.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from itertools import combinations
from typing import Iterable


@dataclass(frozen=True)
class ConflictCandidate:
    left_digest: str
    right_digest: str
    similarity: float
    reason: str


_NEGATIONS = {"not", "no", "never", "without", "neither", "nor", "nie", "brak", "bez"}
_STOP = {"the", "and", "for", "with", "from", "that", "this", "are", "was", "were", "has", "have", "does", "into", "their", "these", "those", "or", "of", "in", "on", "a", "an", "to", "is"}


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9ąćęłńóśźż]+", text.lower())
            if (len(w) > 2 and w not in _STOP) or w in _NEGATIONS}


def _load(records: Iterable[tuple[str, bytes]]):
    loaded = []
    for digest, payload in records:
        import hashlib
        if not isinstance(payload, bytes) or hashlib.sha256(payload).hexdigest() != digest:
            raise ValueError("record digest mismatch")
        item = json.loads(payload.decode("utf-8"))
        if item.get("type") != "akashic-research-record/v1":
            continue
        if not isinstance(item.get("title"), str) or not isinstance(item.get("claim"), str):
            raise ValueError("malformed research record")
        loaded.append((digest, item))
    return loaded


def find_conflicts(records: Iterable[tuple[str, bytes]], *, min_similarity: float = 0.35) -> tuple[ConflictCandidate, ...]:
    """Find overlapping claims with opposite negation signals for human review."""
    if isinstance(min_similarity, bool) or not isinstance(min_similarity, (int, float)) or not 0.0 <= min_similarity <= 1.0:
        raise ValueError("invalid similarity threshold")
    loaded = _load(records)
    candidates = []
    for (d1, a), (d2, b) in combinations(loaded, 2):
        ta, tb = _tokens(a["claim"]), _tokens(b["claim"])
        union = ta | tb
        similarity = len(ta & tb) / len(union) if union else 0.0
        if similarity < min_similarity:
            continue
        na, nb = bool(ta & _NEGATIONS), bool(tb & _NEGATIONS)
        if na != nb:
            candidates.append(ConflictCandidate(d1, d2, round(similarity, 4),
                                                 "overlapping claims with differing negation signals; human review required"))
    return tuple(sorted(candidates, key=lambda c: (c.left_digest, c.right_digest)))
