"""Memory-aware continuity layer for explicitly invoked cognitive cycles.

The controller recalls prior events, compares supplied results, records changes
of stance, and emits a proposal-only next plan. It never runs experiments.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .cognitive_memory import (
    MemoryIntegrityError, append_memory_event, verify_memory,
)

_ALLOWED_OUTCOMES = {"supports", "contradicts", "inconclusive"}
_TERMINAL_OUTCOMES = {"supports", "contradicts"}


class ContinuityError(ValueError):
    """Invalid or inconsistent continuity-cycle input."""


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _event_index(events: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    index: dict[str, list[dict[str, Any]]] = {}
    for event in events:
        entity_id = event["payload"].get("entity_id")
        if isinstance(entity_id, str):
            index.setdefault(entity_id, []).append(event)
    return index


def _validate_results(results: Any, hypothesis_ids: set[str]) -> list[dict[str, Any]]:
    if results is None:
        return []
    if not isinstance(results, list):
        raise ContinuityError("experiment_results must be a list")
    validated = []
    seen: set[str] = set()
    for item in results:
        if not isinstance(item, dict):
            raise ContinuityError("each experiment result must be an object")
        hypothesis_id = item.get("hypothesis_id")
        outcome = item.get("outcome")
        if hypothesis_id not in hypothesis_ids:
            raise ContinuityError("result references an unknown hypothesis")
        if hypothesis_id in seen:
            raise ContinuityError("duplicate result for a hypothesis in one cycle")
        if outcome not in _ALLOWED_OUTCOMES:
            raise ContinuityError("result outcome must be supports, contradicts, or inconclusive")
        if not _nonempty(item.get("summary")):
            raise ContinuityError("each result requires a non-empty summary")
        evidence_refs = item.get("evidence_refs", [])
        if not isinstance(evidence_refs, list):
            raise ContinuityError("result evidence_refs must be a list")
        for ref in evidence_refs:
            if not isinstance(ref, dict) or not _nonempty(ref.get("id")):
                raise ContinuityError("each result evidence reference requires an id")
            digest = ref.get("sha256")
            if not isinstance(digest, str) or len(digest) != 64:
                raise ContinuityError("each result evidence reference requires a SHA-256 digest")
            try:
                int(digest, 16)
            except ValueError as exc:
                raise ContinuityError("result evidence digest must be hexadecimal") from exc
        validated.append({
            "hypothesis_id": hypothesis_id,
            "outcome": outcome,
            "summary": item["summary"],
            "evidence_refs": evidence_refs,
            "limitations": item.get("limitations", []),
        })
        seen.add(hypothesis_id)
    return validated


def run_continuity_cycle(
    memory_path: str | Path,
    cycle_report: dict[str, Any],
    *,
    experiment_results: list[dict[str, Any]] | None = None,
    change_reasons: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Recall, compare, append and propose next work; no experiment is executed."""
    if not isinstance(cycle_report, dict):
        raise ContinuityError("cycle_report must be an object")
    cycle_id = cycle_report.get("cycle_id")
    if not _nonempty(cycle_id):
        raise ContinuityError("cycle_report requires a cycle_id")
    observation = cycle_report.get("observation")
    evaluations = cycle_report.get("evaluations")
    if not isinstance(observation, dict) or not _nonempty(observation.get("id")):
        raise ContinuityError("cycle_report requires an observation id")
    if not isinstance(evaluations, list) or not evaluations:
        raise ContinuityError("cycle_report requires hypothesis evaluations")
    hypothesis_ids: set[str] = set()
    for evaluation in evaluations:
        if not isinstance(evaluation, dict) or not _nonempty(evaluation.get("hypothesis_id")):
            raise ContinuityError("each evaluation requires a hypothesis_id")
        if evaluation["hypothesis_id"] in hypothesis_ids:
            raise ContinuityError("duplicate hypothesis evaluation")
        hypothesis_ids.add(evaluation["hypothesis_id"])
    results = _validate_results(experiment_results, hypothesis_ids)
    reasons = change_reasons or {}
    if not isinstance(reasons, dict) or any(
        key not in hypothesis_ids or not _nonempty(value)
        for key, value in reasons.items()
    ):
        raise ContinuityError("change_reasons must map known hypothesis ids to non-empty reasons")

    state = verify_memory(memory_path)
    events = state["events"]
    if any(
        event["event_type"] == "reflection"
        and event["payload"].get("cycle_id") == cycle_id
        for event in events
    ):
        raise ContinuityError("cycle_id already exists in memory; use a new cycle id")
    by_entity = _event_index(events)

    previous_outcomes: dict[str, str] = {}
    previous_claims: dict[str, dict[str, Any]] = {}
    for hypothesis_id in hypothesis_ids:
        history = by_entity.get(hypothesis_id, [])
        for event in history:
            if event["event_type"] == "hypothesis":
                previous_claims[hypothesis_id] = event["payload"]
            elif event["event_type"] == "experiment_result":
                previous_outcomes[hypothesis_id] = event["payload"]["outcome"]

    changes = []
    unresolved = []
    comparisons = []
    result_by_id = {item["hypothesis_id"]: item for item in results}
    for evaluation in evaluations:
        hypothesis_id = evaluation["hypothesis_id"]
        old = previous_outcomes.get(hypothesis_id)
        new = result_by_id.get(hypothesis_id, {}).get("outcome")
        if old and new and old != new:
            if hypothesis_id not in reasons:
                raise ContinuityError(
                    f"stance change for {hypothesis_id} requires an explicit change reason"
                )
            changes.append({
                "hypothesis_id": hypothesis_id,
                "previous_outcome": old,
                "new_outcome": new,
                "reason": reasons[hypothesis_id],
            })
        comparisons.append({
            "hypothesis_id": hypothesis_id,
            "previous_outcome": old,
            "current_outcome": new,
            "changed": bool(old and new and old != new),
            "previously_recorded": hypothesis_id in previous_claims or old is not None,
        })
        if new not in _TERMINAL_OUTCOMES:
            unresolved.append({
                "hypothesis_id": hypothesis_id,
                "question": evaluation.get("question", hypothesis_id),
                "reason": (
                    "no_result_recorded" if new is None
                    else "result_inconclusive"
                ),
            })

    head = state["head_hash"]
    def append(event_type: str, payload: dict[str, Any]) -> None:
        nonlocal head
        record = append_memory_event(
            memory_path, event_type, payload, expected_head_hash=head
        )
        head = record["event_hash"]

    append("observation", {
        "entity_id": observation["id"],
        "cycle_id": cycle_id,
        "summary": observation.get("summary", ""),
        "source_cycle_digest": cycle_report.get("cycle_digest_sha256"),
    })
    for evaluation in evaluations:
        hypothesis_id = evaluation["hypothesis_id"]
        append("hypothesis", {
            "entity_id": hypothesis_id,
            "cycle_id": cycle_id,
            "question": evaluation.get("question", ""),
            "claim": evaluation.get("claim", ""),
            "status": evaluation.get("status", "INCONCLUSIVE"),
            "source_cycle_digest": cycle_report.get("cycle_digest_sha256"),
        })
    for result in results:
        append("experiment_result", {
            "entity_id": result["hypothesis_id"],
            "cycle_id": cycle_id,
            **result,
        })
    for change in changes:
        append("reflection", {
            "entity_id": change["hypothesis_id"],
            "cycle_id": cycle_id,
            "stance_change": True,
            **change,
        })

    next_questions = [
        item["question"] for item in unresolved
    ]
    if not next_questions:
        next_questions = [
            "Czy wyniki zostały niezależnie odtworzone?",
            "Jakie alternatywne wyjaśnienia pozostają możliwe?",
        ]
    next_plan = {
        "plan_id": f"{cycle_id}:next",
        "basis_cycle_id": cycle_id,
        "priority_hypotheses": [item["hypothesis_id"] for item in unresolved],
        "questions": next_questions,
        "required_before_execution": [
            "owner approval",
            "frozen experiment protocol",
            "explicit resource budget",
            "evidence and environment provenance",
        ],
        "execution_authorized": False,
    }
    reflection_payload = {
        "entity_id": f"cycle:{cycle_id}",
        "cycle_id": cycle_id,
        "unresolved_questions": unresolved,
        "comparisons": comparisons,
        "stance_changes": changes,
        "next_plan": next_plan,
        "interpretation": (
            "Memory continuity is bookkeeping over recorded claims and results; "
            "it does not establish scientific truth or independent replication."
        ),
    }
    append("reflection", reflection_payload)
    return {
        "cycle_id": cycle_id,
        "prior_event_count": len(events),
        "memory_event_count": len(events) + len(evaluations) + len(results) + 2 + len(changes),
        "memory_head_hash": head,
        "comparisons": comparisons,
        "unresolved_questions": unresolved,
        "stance_changes": changes,
        "next_plan": next_plan,
        "governance": {
            "reads_prior_memory": True,
            "compares_prior_results": True,
            "records_reflection": True,
            "executes_experiments": False,
            "authorizes_itself": False,
            "owner_approval_required": True,
        },
    }
