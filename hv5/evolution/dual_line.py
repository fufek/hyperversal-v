"""Experimental dual-line evolution with evidence-gated branching.

Each root line has its own search and confirmation evaluator. Descendants
inherit those evaluators, start from the parent's best hypothesis, and are
created only after an independently confirmed improvement. This module evolves
hypothesis data only; it never executes generated source code.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

from hv5.evolution.engine import EvolutionConfig, EvolutionResult, Hypothesis, evolve


Evaluator = Callable[[Hypothesis], float]


@dataclass(frozen=True)
class DualLineConfig:
    evolution: EvolutionConfig = EvolutionConfig()
    max_generations: int = 3
    max_lines: int = 8
    minimum_improvement: float = 0.0

    def __post_init__(self) -> None:
        if self.max_generations < 1:
            raise ValueError("max_generations must be >= 1")
        if self.max_lines < 2:
            raise ValueError("max_lines must be >= 2")
        if not math.isfinite(self.minimum_improvement) or self.minimum_improvement < 0:
            raise ValueError("minimum_improvement must be finite and >= 0")


@dataclass(frozen=True)
class EvolutionLine:
    line_id: str
    parent_id: str | None
    generation: int
    seed: int
    best: Hypothesis
    search_fitness: float
    confirmed_fitness: float
    evaluations: int
    accepted: bool


@dataclass(frozen=True)
class DualLineResult:
    lines: tuple[EvolutionLine, ...]
    roots: tuple[str, str]

    @property
    def descendants(self) -> tuple[EvolutionLine, ...]:
        return tuple(line for line in self.lines if line.parent_id is not None)


@dataclass(frozen=True)
class _LineRuntime:
    line: EvolutionLine
    search: Evaluator
    confirm: Evaluator


def _finite_score(evaluator: Evaluator, hypothesis: Hypothesis, label: str) -> float:
    score = float(evaluator(hypothesis))
    if not math.isfinite(score):
        raise ValueError(f"{label} evaluator returned a non-finite score")
    return score


def evolve_dual_lines(
    evaluator_a: Evaluator,
    confirmation_a: Evaluator,
    evaluator_b: Evaluator,
    confirmation_b: Evaluator,
    *,
    family: str,
    bounds: tuple[tuple[int, int], ...],
    initial_a: Hypothesis,
    initial_b: Hypothesis,
    seed: int = 0,
    config: DualLineConfig = DualLineConfig(),
) -> DualLineResult:
    """Run two independent roots and branch only on confirmed improvement.

    Higher scores are better. Each root and its descendants use their own
    evaluator pair. A child starts with its parent's best hypothesis and a
    deterministic, distinct seed. The global line cap includes both roots.
    """
    if initial_a.family != family or initial_b.family != family:
        raise ValueError("initial hypotheses must match family")
    if len(initial_a.parameters) != len(bounds) or len(initial_b.parameters) != len(bounds):
        raise ValueError("initial hypotheses must match parameter dimensions")
    for hypothesis in (initial_a, initial_b):
        if any(not low <= value <= high for value, (low, high) in zip(hypothesis.parameters, bounds)):
            raise ValueError("initial hypothesis parameters must lie within bounds")

    roots = (
        ("A", initial_a, evaluator_a, confirmation_a, seed + 101),
        ("B", initial_b, evaluator_b, confirmation_b, seed + 202),
    )
    if config.max_lines < 2:
        raise ValueError("max_lines must allow both root lines")

    completed: list[_LineRuntime] = []
    frontier: list[_LineRuntime] = []
    for line_id, initial, search_fn, confirm_fn, line_seed in roots:
        baseline = _finite_score(confirm_fn, initial, "confirmation")
        search_result = evolve(
            search_fn, family=family, bounds=bounds, config=config.evolution,
            seed=line_seed, initial_hypotheses=(initial,),
        )
        confirmed = _finite_score(confirm_fn, search_result.best, "confirmation")
        accepted = confirmed > baseline + config.minimum_improvement
        line = EvolutionLine(
            line_id=line_id, parent_id=None, generation=0, seed=line_seed,
            best=search_result.best, search_fitness=search_result.best_fitness,
            confirmed_fitness=confirmed, evaluations=search_result.evaluations,
            accepted=accepted,
        )
        runtime = _LineRuntime(line, search_fn, confirm_fn)
        completed.append(runtime)
        if accepted:
            frontier.append(runtime)

    next_id = 1
    for generation in range(1, config.max_generations):
        if len(completed) >= config.max_lines or not frontier:
            break
        next_frontier: list[_LineRuntime] = []
        for parent in frontier:
            if len(completed) >= config.max_lines:
                break
            child_seed = seed + 1000 + generation * 100 + next_id
            baseline = parent.line.confirmed_fitness
            search_result: EvolutionResult = evolve(
                parent.search, family=family, bounds=bounds,
                config=config.evolution, seed=child_seed,
                initial_hypotheses=(parent.line.best,),
            )
            confirmed = _finite_score(parent.confirm, search_result.best, "confirmation")
            accepted = confirmed > baseline + config.minimum_improvement
            child = EvolutionLine(
                line_id=f"{parent.line.line_id}.{next_id}",
                parent_id=parent.line.line_id, generation=generation,
                seed=child_seed, best=search_result.best,
                search_fitness=search_result.best_fitness,
                confirmed_fitness=confirmed, evaluations=search_result.evaluations,
                accepted=accepted,
            )
            runtime = _LineRuntime(child, parent.search, parent.confirm)
            completed.append(runtime)
            next_id += 1
            if accepted:
                next_frontier.append(runtime)
        frontier = next_frontier

    return DualLineResult(
        lines=tuple(runtime.line for runtime in completed),
        roots=("A", "B"),
    )
