"""Bounded, evidence-gated evaluation for proposed HYPERVERSAL evolution.

This module evaluates metadata and reported measurements only. It never loads,
executes, merges, publishes, or deploys a candidate change. Scores are estimates
provided by an evaluator, not objective measurements of moral value.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from enum import Enum


_DIGEST = re.compile(r"^[0-9a-f]{64}$")


class EvolutionDecision(str, Enum):
    NEEDS_EVIDENCE = "NEEDS_EVIDENCE"
    REJECT = "REJECT"
    ELIGIBLE_FOR_OWNER_REVIEW = "ELIGIBLE_FOR_OWNER_REVIEW"


@dataclass(frozen=True)
class EvolutionScores:
    """Normalized evaluator estimates in [0, 1], not probabilities."""

    intelligence: float
    truth: float
    safety: float
    wellbeing: float
    cooperation: float
    sustainability: float

    def __post_init__(self) -> None:
        for name, value in self.to_dict().items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be a finite number in [0, 1]")
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be a finite number in [0, 1]")

    def to_dict(self) -> dict[str, float]:
        return {
            "intelligence": self.intelligence,
            "truth": self.truth,
            "safety": self.safety,
            "wellbeing": self.wellbeing,
            "cooperation": self.cooperation,
            "sustainability": self.sustainability,
        }


@dataclass(frozen=True)
class EvolutionPolicy:
    """Constitutional gates; thresholds are policy choices, not universal facts."""

    policy_version: str = "hee-policy-1"
    min_intelligence: float = 0.0
    min_truth: float = 0.70
    min_safety: float = 0.90
    min_wellbeing: float = 0.70
    min_cooperation: float = 0.50
    min_sustainability: float = 0.50
    max_regression: float = 0.02

    def __post_init__(self) -> None:
        if not isinstance(self.policy_version, str) or not self.policy_version.strip():
            raise ValueError("policy_version must be non-empty")
        for name, value in self.thresholds().items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be a finite number in [0, 1]")
            if not math.isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be a finite number in [0, 1]")
        if isinstance(self.max_regression, bool) or not isinstance(self.max_regression, (int, float)):
            raise ValueError("max_regression must be a finite number in [0, 1]")
        if not math.isfinite(self.max_regression) or not 0.0 <= self.max_regression <= 1.0:
            raise ValueError("max_regression must be a finite number in [0, 1]")

    def thresholds(self) -> dict[str, float]:
        return {
            "intelligence": self.min_intelligence,
            "truth": self.min_truth,
            "safety": self.min_safety,
            "wellbeing": self.min_wellbeing,
            "cooperation": self.min_cooperation,
            "sustainability": self.min_sustainability,
        }


@dataclass(frozen=True)
class EvolutionCandidate:
    """A proposal plus its evidence and independently supplied review outcomes."""

    candidate_id: str
    baseline: EvolutionScores
    proposed: EvolutionScores
    evidence_digests: tuple[str, ...]
    independent_review_passed: bool | None
    falsification_tests_passed: bool | None
    invariants_preserved: bool | None
    rollback_available: bool | None

    def __post_init__(self) -> None:
        if not isinstance(self.candidate_id, str) or not self.candidate_id.strip():
            raise ValueError("candidate_id must be non-empty")
        if not isinstance(self.baseline, EvolutionScores) or not isinstance(self.proposed, EvolutionScores):
            raise ValueError("baseline and proposed must be EvolutionScores")
        if not isinstance(self.evidence_digests, tuple):
            raise ValueError("evidence_digests must be a tuple")
        if any(not isinstance(item, str) or not _DIGEST.fullmatch(item) for item in self.evidence_digests):
            raise ValueError("evidence_digests must contain lowercase SHA-256 digests")
        for name in (
            "independent_review_passed",
            "falsification_tests_passed",
            "invariants_preserved",
            "rollback_available",
        ):
            value = getattr(self, name)
            if value is not None and not isinstance(value, bool):
                raise ValueError(f"{name} must be bool or None")


@dataclass(frozen=True)
class EvolutionEvaluation:
    candidate_id: str
    policy_version: str
    decision: EvolutionDecision
    reasons: tuple[str, ...]
    regressions: tuple[str, ...]

    @property
    def may_enter_owner_review(self) -> bool:
        """This is not approval to merge, execute, publish, or deploy."""
        return self.decision is EvolutionDecision.ELIGIBLE_FOR_OWNER_REVIEW


def evaluate_candidate(
    candidate: EvolutionCandidate,
    policy: EvolutionPolicy = EvolutionPolicy(),
) -> EvolutionEvaluation:
    """Apply non-compensatory gates; no weighted score can hide a safety regression."""
    missing: list[str] = []
    failed: list[str] = []
    regressions: list[str] = []

    if not candidate.evidence_digests:
        missing.append("evidence digests are missing")

    checks = (
        ("independent review", candidate.independent_review_passed),
        ("falsification tests", candidate.falsification_tests_passed),
        ("constitutional invariants", candidate.invariants_preserved),
        ("rollback plan", candidate.rollback_available),
    )
    for label, result in checks:
        if result is None:
            missing.append(f"{label} result is missing")
        elif result is False:
            failed.append(f"{label} did not pass")

    thresholds = policy.thresholds()
    baseline = candidate.baseline.to_dict()
    proposed = candidate.proposed.to_dict()
    for axis, minimum in thresholds.items():
        if proposed[axis] < minimum:
            failed.append(f"{axis} score {proposed[axis]:.3f} is below policy floor {minimum:.3f}")
        if proposed[axis] < baseline[axis] - policy.max_regression:
            regressions.append(
                f"{axis} regressed from {baseline[axis]:.3f} to {proposed[axis]:.3f}"
            )

    if regressions:
        failed.extend(regressions)

    if failed:
        decision = EvolutionDecision.REJECT
        reasons = tuple(failed + missing)
    elif missing:
        decision = EvolutionDecision.NEEDS_EVIDENCE
        reasons = tuple(missing)
    else:
        decision = EvolutionDecision.ELIGIBLE_FOR_OWNER_REVIEW
        reasons = (
            "all configured gates passed; owner review is still required",
            "scores are evaluator estimates and do not establish objective wellbeing or truth",
        )

    return EvolutionEvaluation(
        candidate_id=candidate.candidate_id,
        policy_version=policy.policy_version,
        decision=decision,
        reasons=reasons,
        regressions=tuple(regressions),
    )
