"""0/1 Knapsack problem and exact solver for small instances."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
import math
from typing import Sequence

from hv5.core.contracts import Evaluation


@dataclass(frozen=True)
class Knapsack:
    weights: tuple[int, ...]
    values: tuple[float, ...]
    capacity: int
    name: str = "knapsack_01"

    def __post_init__(self) -> None:
        if len(self.weights) != len(self.values):
            raise ValueError("weights and values must have equal length")
        if self.capacity < 0 or any(weight < 0 for weight in self.weights):
            raise ValueError("capacity and weights must be non-negative")
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or value < 0 for value in self.values):
            raise ValueError("values must be finite non-negative numbers")

    def evaluate(self, candidate: Sequence[int]) -> Evaluation:
        if len(candidate) != len(self.weights) or any(bit not in (0, 1) for bit in candidate):
            return Evaluation(0.0, False, {"reason": "candidate must contain one binary choice per item"})
        total_weight = sum(w for w, bit in zip(self.weights, candidate) if bit)
        total_value = sum(v for v, bit in zip(self.values, candidate) if bit)
        feasible = total_weight <= self.capacity
        return Evaluation(float(total_value if feasible else 0.0), feasible, {
            "total_weight": total_weight,
            "total_value": float(total_value),
            "capacity": self.capacity,
        })

    def exact_solve(self, max_items: int = 24) -> tuple[tuple[int, ...], Evaluation]:
        if len(self.weights) > max_items:
            raise ValueError(f"exact solver limited to {max_items} items")
        best = tuple(0 for _ in self.weights)
        best_eval = self.evaluate(best)
        for candidate in product((0, 1), repeat=len(self.weights)):
            result = self.evaluate(candidate)
            if result.feasible and result.objective > best_eval.objective:
                best, best_eval = candidate, result
        return best, best_eval
