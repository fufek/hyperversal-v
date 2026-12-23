"""Guarded evolutionary optimization of configuration profiles.

This controller evolves data-only integer parameter profiles. It never writes,
imports, executes, or replaces Python source code. Promotion is a separate,
audited step gated by independent confirmation and a caller-supplied quality gate.
"""
from __future__ import annotations

import json
import math
import os
import re
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Sequence

from hv5.evolution.engine import EvolutionConfig, Hypothesis, evolve

_SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


@dataclass(frozen=True)
class PromotionPolicy:
    minimum_improvement: float = 0.0
    require_quality_gate: bool = True

    def __post_init__(self) -> None:
        if not math.isfinite(self.minimum_improvement) or self.minimum_improvement < 0:
            raise ValueError("minimum_improvement must be finite and >= 0")


@dataclass(frozen=True)
class AutonomyResult:
    profile_name: str
    baseline_parameters: tuple[int, ...]
    candidate_parameters: tuple[int, ...]
    search_fitness: float
    baseline_confirmation: float
    candidate_confirmation: float
    promoted: bool
    reason: str
    evaluations: int
    generations_completed: int
    seed: int
    created_at: str

    def to_dict(self) -> dict:
        return asdict(self)


def _safe_profile_name(value: str) -> str:
    if not _SAFE_NAME.fullmatch(value):
        raise ValueError("profile_name must be a safe 1-80 character identifier")
    return value


def _atomic_json(path: Path, payload: dict, *, overwrite: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        raise FileExistsError(path)
    fd, temp_name = tempfile.mkstemp(prefix=".hv5-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists() and not overwrite:
            raise FileExistsError(path)
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def run_evolution_cycle(
    evaluator: Callable[[Hypothesis], float],
    confirmation_evaluator: Callable[[Hypothesis], float],
    *,
    profile_name: str,
    family: str,
    baseline: Sequence[int],
    bounds: Sequence[tuple[int, int]],
    seed: int = 0,
    evolution_config: EvolutionConfig = EvolutionConfig(),
    promotion_policy: PromotionPolicy = PromotionPolicy(),
    quality_gate: Callable[[Hypothesis], bool] | None = None,
    output_dir: str | Path = "research/autonomy",
) -> AutonomyResult:
    """Search, independently confirm, and optionally promote a data-only profile.

    Both evaluators must be trusted application callables. The confirmation
    evaluator should use held-out seeds/data and the same metric semantics.
    The quality gate should run required regression/security checks and return
    True only when all checks pass. No code is generated or executed.
    """
    name = _safe_profile_name(profile_name)
    baseline_tuple = tuple(int(value) for value in baseline)
    bounds_tuple = tuple((int(low), int(high)) for low, high in bounds)
    if len(baseline_tuple) != len(bounds_tuple) or not bounds_tuple:
        raise ValueError("baseline and bounds must have the same non-zero length")
    for value, (low, high) in zip(baseline_tuple, bounds_tuple):
        if low > high or not low <= value <= high:
            raise ValueError("baseline values must lie inside valid parameter bounds")
    if promotion_policy.require_quality_gate and quality_gate is None:
        raise ValueError("a quality_gate is required by the promotion policy")

    baseline_hypothesis = Hypothesis(family, baseline_tuple)
    baseline_search = float(evaluator(baseline_hypothesis))
    if not math.isfinite(baseline_search):
        raise ValueError("baseline evaluator returned a non-finite score")

    search = evolve(
        evaluator,
        family=family,
        bounds=bounds_tuple,
        config=evolution_config,
        seed=seed,
    )
    baseline_confirm = float(confirmation_evaluator(baseline_hypothesis))
    candidate_confirm = float(confirmation_evaluator(search.best))
    if not math.isfinite(baseline_confirm) or not math.isfinite(candidate_confirm):
        raise ValueError("confirmation evaluator returned a non-finite score")

    gate_passed = bool(quality_gate(search.best)) if quality_gate is not None else False
    improvement = candidate_confirm - baseline_confirm
    promoted = improvement > promotion_policy.minimum_improvement and (
        gate_passed or not promotion_policy.require_quality_gate
    )
    if improvement <= promotion_policy.minimum_improvement:
        reason = "candidate_failed_independent_improvement_threshold"
    elif not gate_passed and promotion_policy.require_quality_gate:
        reason = "candidate_failed_quality_gate"
    else:
        reason = "candidate_promoted"

    result = AutonomyResult(
        profile_name=name,
        baseline_parameters=baseline_tuple,
        candidate_parameters=search.best.parameters,
        search_fitness=search.best_fitness,
        baseline_confirmation=baseline_confirm,
        candidate_confirmation=candidate_confirm,
        promoted=promoted,
        reason=reason,
        evaluations=search.evaluations,
        generations_completed=search.generations_completed,
        seed=seed,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    root = Path(output_dir)
    history_path = root / "history" / f"{name}-{seed}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')}.json"
    active_path = root / "profiles" / f"{name}.json"
    if promoted and active_path.exists():
        try:
            active_profile = json.loads(active_path.read_text(encoding="utf-8"))
            active_fitness = float(active_profile["fitness"])
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            promoted = False
            reason = "existing_active_profile_is_invalid"
        else:
            if not math.isfinite(active_fitness) or candidate_confirm <= active_fitness:
                promoted = False
                reason = "candidate_not_better_than_active_profile"
        result = AutonomyResult(
            profile_name=result.profile_name,
            baseline_parameters=result.baseline_parameters,
            candidate_parameters=result.candidate_parameters,
            search_fitness=result.search_fitness,
            baseline_confirmation=result.baseline_confirmation,
            candidate_confirmation=result.candidate_confirmation,
            promoted=promoted,
            reason=reason,
            evaluations=result.evaluations,
            generations_completed=result.generations_completed,
            seed=result.seed,
            created_at=result.created_at,
        )
    _atomic_json(history_path, result.to_dict(), overwrite=False)
    if promoted:
        profile_payload = {
            "schema_version": "1.0",
            "profile_name": name,
            "family": family,
            "parameters": list(search.best.parameters),
            "fitness": candidate_confirm,
            "baseline_fitness": baseline_confirm,
            "improvement": improvement,
            "seed": seed,
            "promoted_at": result.created_at,
            "promotion_reason": reason,
            "history_file": str(history_path.relative_to(root)),
        }
        _atomic_json(active_path, profile_payload, overwrite=True)
    return result
