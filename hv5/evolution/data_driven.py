"""Bounded, evidence-driven collaboration between research projects.

Evidence and proposals are data. The proposer and validator are explicit trusted
callbacks; this module never executes generated source or grants repository access.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Mapping

from .meta_project import ExchangePacket, ResearchProject


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    project_id: str
    observation: str
    outcome: str
    confidence: float
    source_digest: str

    def __post_init__(self) -> None:
        for field_name in ("evidence_id", "project_id", "observation", "outcome", "source_digest"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)):
            raise ValueError("confidence must be a finite number in [0, 1]")
        if not math.isfinite(float(self.confidence)) or not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be a finite number in [0, 1]")


@dataclass(frozen=True)
class DataDrivenConfig:
    max_children: int = 8
    minimum_confidence: float = 0.5
    minimum_improvement: float = 0.0

    def __post_init__(self) -> None:
        if isinstance(self.max_children, bool) or not isinstance(self.max_children, int) or self.max_children < 1:
            raise ValueError("max_children must be a positive integer")
        for name, value in (("minimum_confidence", self.minimum_confidence),
                            ("minimum_improvement", self.minimum_improvement)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                raise ValueError(f"{name} must be finite")
        if not 0 <= self.minimum_confidence <= 1:
            raise ValueError("minimum_confidence must be in [0, 1]")
        if self.minimum_improvement < 0:
            raise ValueError("minimum_improvement must be >= 0")


@dataclass(frozen=True)
class DataDrivenOutcome:
    child_id: str
    parent_ids: tuple[str, str]
    evidence_ids: tuple[str, ...]
    candidate: ResearchProject | None
    accepted: bool
    reason: str
    baseline_score: float


Proposer = Callable[[ExchangePacket, ExchangePacket, tuple[EvidenceRecord, ...]], ResearchProject]
Validator = Callable[[ResearchProject, tuple[EvidenceRecord, ...]], float]


def evolve_from_data(
    projects: Mapping[str, ResearchProject],
    evidence: tuple[EvidenceRecord, ...],
    pairings: tuple[tuple[str, str, str], ...],
    proposer: Proposer,
    validator: Validator,
    *,
    config: DataDrivenConfig = DataDrivenConfig(),
) -> tuple[DataDrivenOutcome, ...]:
    """Propose a bounded generation using evidence associated with its parents.

    Pairings are explicit and deterministic. Every proposal sees only evidence
    for its two parents that meets the confidence threshold. A candidate is
    retained only if an independent validator beats the stronger parent.
    Rejected outcomes are returned too, preserving an audit trail.
    """
    if not isinstance(projects, Mapping) or not projects:
        raise ValueError("projects must be a non-empty mapping")
    if any(not isinstance(key, str) or not isinstance(value, ResearchProject)
           or key != value.project_id for key, value in projects.items()):
        raise ValueError("projects must map project IDs to matching ResearchProject values")
    if not isinstance(evidence, tuple) or any(not isinstance(item, EvidenceRecord) for item in evidence):
        raise ValueError("evidence must be a tuple of EvidenceRecord values")
    if len({item.evidence_id for item in evidence}) != len(evidence):
        raise ValueError("evidence IDs must be unique")
    if not isinstance(pairings, tuple) or not pairings:
        raise ValueError("pairings must be a non-empty tuple")
    if len(pairings) > config.max_children:
        raise ValueError("pairings exceed max_children budget")
    if not callable(proposer) or not callable(validator):
        raise ValueError("proposer and validator must be callable")

    outcomes: list[DataDrivenOutcome] = []
    child_ids: set[str] = set()
    for pairing in pairings:
        if not isinstance(pairing, tuple) or len(pairing) != 3:
            raise ValueError("each pairing must be (left_id, right_id, child_id)")
        left_id, right_id, child_id = pairing
        if left_id not in projects or right_id not in projects:
            raise ValueError("all parents must exist in projects")
        if left_id == right_id:
            raise ValueError("parents must be distinct")
        if not isinstance(child_id, str) or not child_id.strip() or child_id in projects or child_id in child_ids:
            raise ValueError("child IDs must be new and unique")
        child_ids.add(child_id)
        left, right = projects[left_id], projects[right_id]
        selected = tuple(
            item for item in evidence
            if item.project_id in (left_id, right_id)
            and item.confidence >= config.minimum_confidence
        )
        left_packet = ExchangePacket(left_id, right_id, left.objective, left.findings)
        right_packet = ExchangePacket(right_id, left_id, right.objective, right.findings)
        candidate = proposer(left_packet, right_packet, selected)
        if not isinstance(candidate, ResearchProject):
            raise ValueError("proposer must return a ResearchProject")
        expected_parents = (left_id, right_id)
        if candidate.project_id != child_id or candidate.parent_ids != expected_parents:
            raise ValueError("candidate ID and ordered parent_ids must match the pairing")
        score = validator(candidate, selected)
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(float(score)):
            raise ValueError("validator must return a finite numeric score")
        baseline = max(float(left.score), float(right.score))
        accepted = float(score) > baseline + config.minimum_improvement
        scored = ResearchProject(
            project_id=candidate.project_id,
            objective=candidate.objective,
            findings=candidate.findings,
            score=float(score),
            parent_ids=candidate.parent_ids,
        )
        outcomes.append(DataDrivenOutcome(
            child_id=child_id,
            parent_ids=expected_parents,
            evidence_ids=tuple(item.evidence_id for item in selected),
            candidate=scored if accepted else None,
            accepted=accepted,
            reason="validated improvement" if accepted else "did not beat parent baseline",
            baseline_score=baseline,
        ))
    return tuple(outcomes)
