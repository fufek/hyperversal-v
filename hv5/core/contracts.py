"""Stable contracts shared by pluggable research problem engines."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, Sequence


@dataclass(frozen=True)
class Evaluation:
    objective: float
    feasible: bool
    details: dict[str, Any]


class Problem(Protocol):
    """A problem implementation must evaluate candidate data deterministically."""

    name: str

    def evaluate(self, candidate: Sequence[int]) -> Evaluation: ...

    def exact_solve(self) -> tuple[tuple[int, ...], Evaluation]: ...
