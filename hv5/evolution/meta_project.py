"""Bounded collaboration between research projects.

Projects exchange immutable findings and may propose a third project.
This module handles research metadata only: it never executes generated code,
creates repositories, or grants projects autonomous write access.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class ResearchProject:
    project_id: str
    objective: str
    findings: tuple[str, ...]
    score: float
    parent_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.project_id, str) or not self.project_id.strip():
            raise ValueError("project_id must be a non-empty string")
        if not isinstance(self.objective, str) or not self.objective.strip():
            raise ValueError("objective must be a non-empty string")
        if not isinstance(self.findings, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.findings
        ):
            raise ValueError("findings must be a tuple of non-empty strings")
        if isinstance(self.score, bool) or not isinstance(self.score, (int, float)):
            raise ValueError("score must be a finite number")
        if not math.isfinite(float(self.score)):
            raise ValueError("score must be a finite number")
        if len(set(self.parent_ids)) != len(self.parent_ids):
            raise ValueError("parent_ids must be unique")
        if self.project_id in self.parent_ids:
            raise ValueError("a project cannot be its own parent")


@dataclass(frozen=True)
class ExchangePacket:
    sender_id: str
    recipient_id: str
    objective: str
    findings: tuple[str, ...]


@dataclass(frozen=True)
class CollaborationResult:
    left_packet: ExchangePacket
    right_packet: ExchangePacket
    candidate: ResearchProject
    accepted: bool
    baseline_score: float


Synthesizer = Callable[[ExchangePacket, ExchangePacket], ResearchProject]
Validator = Callable[[ResearchProject], float]


def collaborate_projects(
    left: ResearchProject,
    right: ResearchProject,
    synthesizer: Synthesizer,
    validator: Validator,
    *,
    minimum_improvement: float = 0.0,
) -> CollaborationResult:
    """Exchange findings and validate a proposed child project.

    A child is accepted only when its independently supplied validator score
    exceeds the stronger parent's score by minimum_improvement. Callbacks are
    trusted application code; generated project content is treated as data.
    """
    if left.project_id == right.project_id:
        raise ValueError("collaborating projects must have distinct IDs")
    if isinstance(minimum_improvement, bool) or not isinstance(
        minimum_improvement, (int, float)
    ) or not math.isfinite(float(minimum_improvement)) or minimum_improvement < 0:
        raise ValueError("minimum_improvement must be finite and >= 0")

    left_packet = ExchangePacket(
        sender_id=left.project_id,
        recipient_id=right.project_id,
        objective=left.objective,
        findings=left.findings,
    )
    right_packet = ExchangePacket(
        sender_id=right.project_id,
        recipient_id=left.project_id,
        objective=right.objective,
        findings=right.findings,
    )
    candidate = synthesizer(left_packet, right_packet)
    if not isinstance(candidate, ResearchProject):
        raise ValueError("synthesizer must return a ResearchProject")
    expected_parents = (left.project_id, right.project_id)
    if candidate.parent_ids != expected_parents:
        raise ValueError("candidate parent_ids must preserve both contributors in order")
    if candidate.project_id in expected_parents:
        raise ValueError("candidate must have a new project ID")

    score = validator(candidate)
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ValueError("validator must return a finite numeric score")
    if not math.isfinite(float(score)):
        raise ValueError("validator must return a finite numeric score")
    baseline = max(float(left.score), float(right.score))
    accepted = float(score) > baseline + float(minimum_improvement)
    scored_candidate = ResearchProject(
        project_id=candidate.project_id,
        objective=candidate.objective,
        findings=candidate.findings,
        score=float(score),
        parent_ids=candidate.parent_ids,
    )
    return CollaborationResult(
        left_packet=left_packet,
        right_packet=right_packet,
        candidate=scored_candidate,
        accepted=accepted,
        baseline_score=baseline,
    )
