"""Bounded autonomous task runtime with explicit authorization and audit events.

Only application callables registered by trusted code can execute. Proposals
and generated source text are never imported or executed by this runtime.
"""
from __future__ import annotations

import hashlib
import json
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


class AutonomyError(RuntimeError):
    """Base error for autonomous runtime policy failures."""


@dataclass(frozen=True)
class ResearchTask:
    task_id: str
    handler: Callable[[dict[str, Any]], dict[str, Any]]
    payload: dict[str, Any]
    cost_units: int = 1


class AutonomousResearchRuntime:
    """Single-process, bounded task runner.

    The caller must supply live owner authorization and STOP callbacks. Limits
    are enforced between tasks; a running Python callable cannot be preempted.
    """

    def __init__(
        self,
        *,
        audit_path: str | Path,
        owner_authorized: Callable[[], bool],
        stop_requested: Callable[[], bool],
        max_tasks_per_run: int = 10,
        max_seconds_per_run: int = 300,
        max_cost_units_per_run: int = 100,
    ) -> None:
        if not 1 <= max_tasks_per_run <= 100:
            raise ValueError("max_tasks_per_run must be between 1 and 100")
        if not 1 <= max_seconds_per_run <= 3600:
            raise ValueError("max_seconds_per_run must be between 1 and 3600")
        if not 1 <= max_cost_units_per_run <= 10000:
            raise ValueError("max_cost_units_per_run must be between 1 and 10000")
        self.audit_path = Path(audit_path)
        self.owner_authorized = owner_authorized
        self.stop_requested = stop_requested
        self.max_tasks = max_tasks_per_run
        self.max_seconds = max_seconds_per_run
        self.max_cost = max_cost_units_per_run
        self._handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}
        self._queue: deque[ResearchTask] = deque()

    def register(self, task_type: str, handler: Callable[[dict[str, Any]], dict[str, Any]]) -> None:
        if not task_type or task_type in self._handlers or not callable(handler):
            raise ValueError("task type must be unique and handler must be callable")
        self._handlers[task_type] = handler

    def propose(self, task_id: str, task_type: str, payload: dict[str, Any], *, cost_units: int = 1) -> None:
        if not task_id or any(t.task_id == task_id for t in self._queue):
            raise ValueError("task_id must be non-empty and unique in the pending queue")
        if task_type not in self._handlers:
            raise ValueError("only pre-registered trusted task types may be queued")
        if not isinstance(payload, dict) or not 1 <= cost_units <= self.max_cost:
            raise ValueError("payload must be an object and cost_units must fit the run budget")
        # Validate serializability before accepting a task into the queue.
        json.dumps(payload, sort_keys=True, allow_nan=False)
        self._queue.append(ResearchTask(task_id, self._handlers[task_type], payload, cost_units))

    def _audit(self, event: dict[str, Any], previous_hash: str) -> str:
        record = {**event, "previous_hash": previous_hash}
        canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        record["event_sha256"] = digest
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        with self.audit_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n")
            stream.flush()
        return digest

    def run(self) -> dict[str, Any]:
        started = time.monotonic()
        previous_hash = "0" * 64
        completed: list[dict[str, Any]] = []
        spent = 0
        stop_reason = "queue_empty"
        admitted = 0

        while self._queue and admitted < self.max_tasks:
            if self.stop_requested():
                stop_reason = "owner_stop"
                break
            if not self.owner_authorized():
                stop_reason = "owner_authorization_missing"
                break
            if time.monotonic() - started >= self.max_seconds:
                stop_reason = "time_budget_exhausted"
                break

            task = self._queue[0]
            if spent + task.cost_units > self.max_cost:
                stop_reason = "cost_budget_exhausted"
                break
            self._queue.popleft()
            admitted += 1
            spent += task.cost_units
            event: dict[str, Any] = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "task_id": task.task_id,
                "status": "failed",
                "cost_units": task.cost_units,
            }
            try:
                # Check immediately before invoking trusted application code.
                if self.stop_requested():
                    self._queue.appendleft(task)
                    admitted -= 1
                    spent -= task.cost_units
                    stop_reason = "owner_stop"
                    break
                if not self.owner_authorized():
                    self._queue.appendleft(task)
                    admitted -= 1
                    spent -= task.cost_units
                    stop_reason = "owner_authorization_missing"
                    break
                result = task.handler(dict(task.payload))
                if not isinstance(result, dict):
                    raise TypeError("registered task handler must return a JSON object")
                json.dumps(result, sort_keys=True, allow_nan=False)
                event.update({"status": "completed", "result": result})
            except Exception as exc:
                event.update({"status": "failed", "error_type": type(exc).__name__, "error": str(exc)})
            previous_hash = self._audit(event, previous_hash)
            completed.append(event)

        if stop_reason == "queue_empty" and self._queue:
            stop_reason = "task_budget_exhausted"
        return {
            "schema_version": "1.0",
            "kind": "bounded-autonomous-research-run",
            "status": "completed" if all(x["status"] == "completed" for x in completed) else "partial",
            "tasks_admitted": admitted,
            "tasks_remaining": len(self._queue),
            "cost_units_spent": spent,
            "elapsed_seconds": round(time.monotonic() - started, 6),
            "stop_reason": stop_reason,
            "events": completed,
            "audit_head_sha256": previous_hash,
            "limitations": [
                "STOP and time budgets are checked between tasks; an in-flight callable is not preempted.",
                "Only trusted, pre-registered Python handlers execute; generated code is never executed.",
                "This is a single-process runner, not a distributed agent network.",
                "Audit hash chaining detects edits but does not prove event truth or prevent deletion of the entire log.",
            ],
        }
