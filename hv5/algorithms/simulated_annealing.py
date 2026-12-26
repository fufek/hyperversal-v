"""Seeded simulated annealing for finite binary maximization problems."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, Sequence


@dataclass(frozen=True)
class SearchResult:
    best_candidate: tuple[int, ...]
    best_objective: float
    iterations: int
    evaluations: int
    accepted_moves: int


def simulated_annealing(
    objective: Callable[[Sequence[int]], float],
    *,
    dimension: int,
    iterations: int = 2_000,
    seed: int = 0,
    initial_temperature: float = 2.0,
    final_temperature: float = 0.01,
    initial_candidate: Sequence[int] | None = None,
) -> SearchResult:
    """Maximize a deterministic binary objective with a geometric cooling schedule."""
    if dimension < 1:
        raise ValueError("dimension must be >= 1")
    if iterations < 1:
        raise ValueError("iterations must be >= 1")
    if not (math.isfinite(initial_temperature) and math.isfinite(final_temperature)
            and 0 < final_temperature <= initial_temperature):
        raise ValueError("temperatures must be finite and satisfy 0 < final <= initial")
    rng = random.Random(seed)
    current = (tuple(rng.randrange(2) for _ in range(dimension))
               if initial_candidate is None else tuple(initial_candidate))
    if len(current) != dimension or any(bit not in (0, 1) for bit in current):
        raise ValueError("initial_candidate must be a binary vector of the requested dimension")
    current_score = float(objective(current))
    if not math.isfinite(current_score):
        raise ValueError("objective must return a finite number")
    best, best_score = current, current_score
    accepted = 0
    evaluations = 1

    for step in range(iterations):
        candidate = list(current)
        index = rng.randrange(dimension)
        candidate[index] ^= 1
        proposal = tuple(candidate)
        score = float(objective(proposal))
        evaluations += 1
        if not math.isfinite(score):
            raise ValueError("objective must return a finite number")
        fraction = step / max(1, iterations - 1)
        temperature = initial_temperature * (final_temperature / initial_temperature) ** fraction
        delta = score - current_score
        if delta >= 0 or rng.random() < math.exp(delta / temperature):
            current, current_score = proposal, score
            accepted += 1
            if score > best_score:
                best, best_score = proposal, score

    return SearchResult(best, best_score, iterations, evaluations, accepted)
