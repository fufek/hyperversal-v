"""Independent-method cross-checking and hypothesis lineage.

Agreement is corroboration, never an automatic mathematical proof.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import hashlib
import json
import re
from typing import Iterable


class EvidenceStatus(str, Enum):
    EXPLORATORY = "exploratory"
    CANDIDATE = "candidate"
    INDEPENDENTLY_REPRODUCED = "independently_reproduced"
    PROOF_SUBMITTED = "proof_submitted"
    EXPERT_ACCEPTED = "expert_accepted"
    CONTRADICTED = "contradicted"


@dataclass(frozen=True)
class Hypothesis:
    hypothesis_id: str
    track: str
    statement: str
    parent_id: str | None = None
    version: int = 1

    def __post_init__(self):
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,79}", self.hypothesis_id):
            raise ValueError("hypothesis_id must be a 3-80 character lowercase slug")
        if not self.track or not self.statement.strip():
            raise ValueError("track and statement are required")
        if self.version < 1:
            raise ValueError("version must be >= 1")


@dataclass(frozen=True)
class ExperimentResult:
    hypothesis_id: str
    method_id: str
    method_family: str
    outcome: str
    artifact_sha256: str
    environment: str
    parameters: dict

    def __post_init__(self):
        for name in ("hypothesis_id", "method_id", "method_family", "outcome", "environment"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if not re.fullmatch(r"[0-9a-f]{64}", self.artifact_sha256):
            raise ValueError("artifact_sha256 must be a lowercase SHA-256 digest")


@dataclass(frozen=True)
class CrossCheck:
    hypothesis_id: str
    status: EvidenceStatus
    independent_methods: tuple[str, ...]
    outcomes: tuple[str, ...]
    note: str


def artifact_digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def cross_check(results: Iterable[ExperimentResult]) -> CrossCheck:
    rows = tuple(results)
    if not rows:
        raise ValueError("at least one result is required")
    hypothesis_ids = {row.hypothesis_id for row in rows}
    if len(hypothesis_ids) != 1:
        raise ValueError("all results must concern the same hypothesis")
    # A method family identifies a genuinely different methodological approach.
    # Re-running the same method under a new label does not count as independence.
    by_family: dict[str, set[str]] = {}
    for row in rows:
        by_family.setdefault(row.method_family, set()).add(row.outcome)
    independent = tuple(sorted(by_family))
    outcomes = tuple(sorted({row.outcome for row in rows}))
    if len(outcomes) > 1:
        return CrossCheck(next(iter(hypothesis_ids)), EvidenceStatus.CONTRADICTED,
                          independent, outcomes,
                          "Independent runs disagree; preserve both results and investigate. No winner is selected.")
    if len(independent) < 2:
        return CrossCheck(next(iter(hypothesis_ids)), EvidenceStatus.CANDIDATE,
                          independent, outcomes,
                          "Only one method family is represented; independent reproduction is not established.")
    return CrossCheck(next(iter(hypothesis_ids)), EvidenceStatus.INDEPENDENTLY_REPRODUCED,
                      independent, outcomes,
                      "Distinct method families agree. This is corroboration, not a proof of the mathematical claim.")


def derive_hypothesis(parent: Hypothesis, hypothesis_id: str, statement: str) -> Hypothesis:
    """Create a versioned child hypothesis without overwriting its parent."""
    return Hypothesis(
        hypothesis_id=hypothesis_id,
        track=parent.track,
        statement=statement,
        parent_id=parent.hypothesis_id,
        version=parent.version + 1,
    )


def write_cross_check(path, check: CrossCheck) -> None:
    """Write an auditable JSON record; callers should use a new path per run."""
    payload = asdict(check)
    payload["status"] = check.status.value
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
