"""Small deterministic FIFO scheduler with a strict global evaluation budget."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Callable, Generic, TypeVar\n\nfrom hv5.core.control import OwnerControl

T = TypeVar("T")


@dataclass(frozen=True)
class ScheduledResult(Generic[T]):
    task_id: str
    value: T


class BudgetExceeded(RuntimeError):
    """Raised when attempting to submit work after the budget is exhausted."""


class BudgetScheduler:
    """Executes trusted callables in FIFO order, counting each task once.

    The budget is global to this scheduler instance. Tasks are executed only
    when run_next() is called; no background workers or generated code run.
    """

    def __init__(self, evaluation_budget: int, *, control: OwnerControl | None = None) -> None:
        if evaluation_budget < 0:
            raise ValueError("evaluation_budget must be >= 0")
        self.evaluation_budget = evaluation_budget\n        self.control = control
        self.submitted = 0
        self.completed = 0
        self._queue: deque[tuple[str, Callable[[], object]]] = deque()

    @property
    def remaining(self) -> int:
        return self.evaluation_budget - self.submitted

    def submit(self, task_id: str, task: Callable[[], T]) -> None:
        if self.remaining <= 0:
            raise BudgetExceeded("global evaluation budget exhausted")
        if any(existing_id == task_id for existing_id, _ in self._queue):
            raise ValueError(f"duplicate queued task_id: {task_id}")
        self._queue.append((task_id, task))
        self.submitted += 1

    def run_next(self) -> ScheduledResult[object] | None:
        if not self._queue:
            return None
        task_id, task = self._queue.popleft()
        value = task()
        self.completed += 1
        return ScheduledResult(task_id=task_id, value=value)

    def run_all(self) -> list[ScheduledResult[object]]:
        results: list[ScheduledResult[object]] = []
        while self._queue:
            result = self.run_next()
            assert result is not None
            results.append(result)
        return results
