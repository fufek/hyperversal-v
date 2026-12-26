"""Deterministic tabu search for finite binary maximization problems."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, Sequence


@dataclass(frozen=True)
class TabuSearchResult:
    best_candidate: tuple[int, ...]
    best_objective: float
    iterations: int
    evaluations: int
    tenure: int


def tabu_search(
    objective: Callable[[Sequence[int]], float],
    *,
    dimension: int,
    iterations: int = 500,
    tenure: int = 7,
    seed: int = 0,
    initial_candidate: Sequence[int] | None = None,
) -> TabuSearchResult:
    """Explore one-bit neighbours, using tabu tenure and global-best aspiration."""
    if dimension < 1:
        raise ValueError("dimension must be >= 1")
    if iterations < 1:
        raise ValueError("iterations must be >= 1")
    if tenure < 1:
        raise ValueError("tenure must be >= 1")
    rng = random.Random(seed)
    current = (tuple(rng.randrange(2) for _ in range(dimension))
               if initial_candidate is None else tuple(initial_candidate))
    if len(current) != dimension or any(bit not in (0, 1) for bit in current):
        raise ValueError("initial_candidate must be a binary vector of the requested dimension")
    current_score = float(objective(current))
    if not math.isfinite(current_score):
        raise ValueError("objective must return a finite number")
    best, best_score = current, current_score
    tabu_until: dict[int, int] = {}
    evaluations = 1

    for step in range(iterations):
        choices: list[tuple[float, int, tuple[int, ...]]] = []
        for index in range(dimension):
            candidate = list(current)
            candidate[index] ^= 1
            proposal = tuple(candidate)
            score = float(objective(proposal))
            evaluations += 1
            if not math.isfinite(score):
                raise ValueError("objective must return a finite number")
            is_tabu = tabu_until.get(index, -1) > step
            if not is_tabu or score > best_score:
                choices.append((score, index, proposal))
        if not choices:
            # Expired moves are always reachable; this is a defensive fallback.
            for index in range(dimension):
                candidate = list(current)
                candidate[index] ^= 1
                proposal = tuple(candidate)
                score = float(objective(proposal))
                evaluations += 1
                if not math.isfinite(score):
                    raise ValueError("objective must return a finite number")
                choices.append((score, index, proposal))
        score, move, proposal = max(choices, key=lambda item: (item[0], -item[1]))
        tabu_until[move] = step + tenure + 1
        current, current_score = proposal, score
        if score > best_score:
            best, best_score = proposal, score

    return TabuSearchResult(best, best_score, iterations, evaluations, tenure)
