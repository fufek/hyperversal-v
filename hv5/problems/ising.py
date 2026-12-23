"""Finite Ising instances used by classical optimization algorithms."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class IsingModel:
    """Ising energy E(s)=sum_i h_i*s_i + sum_(i,j) J_ij*s_i*s_j."""

    fields: tuple[float, ...]
    couplings: tuple[tuple[int, int, float], ...]
    name: str = "ising"

    def __post_init__(self) -> None:
        if not self.fields:
            raise ValueError("an Ising model must contain at least one spin")
        if any(not math.isfinite(value) for value in self.fields):
            raise ValueError("local fields must be finite")
        seen: set[tuple[int, int]] = set()
        for i, j, coupling in self.couplings:
            if not (0 <= i < len(self.fields) and 0 <= j < len(self.fields)):
                raise ValueError("coupling endpoint outside model")
            if i == j:
                raise ValueError("self-couplings are not supported")
            if not math.isfinite(coupling):
                raise ValueError("couplings must be finite")
            edge = (min(i, j), max(i, j))
            if edge in seen:
                raise ValueError("duplicate coupling")
            seen.add(edge)

    @property
    def spin_count(self) -> int:
        return len(self.fields)

    def energy(self, spins: Sequence[int]) -> float:
        if len(spins) != self.spin_count or any(s not in (-1, 1) for s in spins):
            raise ValueError("spins must contain exactly one -1/+1 value per variable")
        value = sum(h * s for h, s in zip(self.fields, spins))
        value += sum(j * spins[i] * spins[k] for i, k, j in self.couplings)
        return float(value)
