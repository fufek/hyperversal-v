"""Weighted Max-Cut problem and exact solver for small graphs."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
import math
from typing import Sequence

from hv5.core.contracts import Evaluation


@dataclass(frozen=True)
class MaxCut:
    vertex_count: int
    edges: tuple[tuple[int, int, float], ...]
    name: str = "max_cut"

    def __post_init__(self) -> None:
        if self.vertex_count < 0:
            raise ValueError("vertex_count must be >= 0")
        for u, v, weight in self.edges:
            if not (0 <= u < self.vertex_count and 0 <= v < self.vertex_count):
                raise ValueError("edge endpoint outside graph")
            if u == v:
                raise ValueError("self-loops are not supported")
            if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(float(weight)) or weight < 0:
                raise ValueError("edge weights must be finite non-negative numbers")

    def evaluate(self, candidate: Sequence[int]) -> Evaluation:
        if len(candidate) != self.vertex_count or any(bit not in (0, 1) for bit in candidate):
            return Evaluation(0.0, False, {"reason": "candidate must be a binary partition of all vertices"})
        score = sum(weight for u, v, weight in self.edges if candidate[u] != candidate[v])
        return Evaluation(float(score), True, {"cut_weight": float(score)})

    def exact_solve(self, max_vertices: int = 22) -> tuple[tuple[int, ...], Evaluation]:
        if self.vertex_count > max_vertices:
            raise ValueError(f"exact solver limited to {max_vertices} vertices")
        best = tuple(0 for _ in range(self.vertex_count))
        best_eval = self.evaluate(best)
        for candidate in product((0, 1), repeat=self.vertex_count):
            result = self.evaluate(candidate)
            if result.objective > best_eval.objective:
                best, best_eval = candidate, result
        return best, best_eval
