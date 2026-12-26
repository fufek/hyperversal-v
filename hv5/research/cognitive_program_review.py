"""Evidence conflict review and proposal-only adaptive research replanning."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable

from .cognitive_memory import verify_memory
from .cognitive_program import ResearchProgramError, _topological_order, _validate_program

def review_research_program(
    program: dict[str, Any],
    memory_path: str,
    *,
    evidence_verifier: Callable[[dict[str, Any]], bool],
) -> dict[str, Any]:
    """Review all matching verified events and propose a safe next action.

    Conflicting verified outcomes are surfaced, never settled by recency or
    majority vote. Optional max_age_events criteria bound evidence freshness
    relative to the current ledger head sequence.
    """
    if not callable(evidence_verifier):
        raise ResearchProgramError("a host-owned evidence_verifier is required")
    validated = _validate_program(program)
    tasks = validated["tasks"]
    for task_id, task in tasks.items():
        for criterion in task["completion_criteria"]:
            max_age = criterion.get("max_age_events")
            if max_age is not None and (
                isinstance(max_age, bool) or not isinstance(max_age, int) or max_age < 0
            ):
                raise ResearchProgramError(
                    f"criterion {criterion['id']} max_age_events must be a non-negative integer"
                )

    state = verify_memory(memory_path)
    events = state["events"]
    head_sequence = state["event_count"]
    verified_by_key: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    verifier_errors = 0

    for event in events:
        key = (event["event_type"], event["payload"].get("entity_id"))
        if not isinstance(key[1], str):
            continue
        try:
            accepted = evidence_verifier(dict(event))
        except Exception:
            accepted = False
            verifier_errors += 1
        if accepted is True:
            verified_by_key[key].append(event)

    task_reports: dict[str, dict[str, Any]] = {}
    order = _topological_order(tasks)
    for task_id in order:
        task = tasks[task_id]
        criteria_reports = []
        task_conflicts = []
        task_stale = []
        for criterion in task["completion_criteria"]:
            matching = verified_by_key.get(
                (criterion["event_type"], criterion["entity_id"]), []
            )
            outcomes = sorted({
                event["payload"]["outcome"]
                for event in matching
                if isinstance(event["payload"].get("outcome"), str)
                and event["payload"]["outcome"]
            })
            expected_outcome = criterion.get("outcome")
            conflicting = len(outcomes) > 1 or (
                expected_outcome is not None
                and any(outcome != expected_outcome for outcome in outcomes)
            )
            if conflicting:
                conflict = {
                    "criterion_id": criterion["id"],
                    "entity_id": criterion["entity_id"],
                    "event_type": criterion["event_type"],
                    "verified_outcomes": outcomes,
                    "event_hashes": [event["event_hash"] for event in matching],
                }
                task_conflicts.append(conflict)

            if "outcome" in criterion:
                expected_events = [
                    event for event in matching
                    if event["payload"].get("outcome") == criterion["outcome"]
                ]
            else:
                expected_events = matching

            max_age = criterion.get("max_age_events")
            fresh_events = [
                event for event in expected_events
                if max_age is None or head_sequence - event["sequence"] <= max_age
            ]
            stale = bool(expected_events) and not fresh_events and max_age is not None
            if stale:
                task_stale.append(criterion["id"])

            satisfied = bool(fresh_events) and not conflicting
            criteria_reports.append({
                "criterion_id": criterion["id"],
                "satisfied": satisfied,
                "conflicted": conflicting,
                "stale": stale,
                "verified_event_hashes": [event["event_hash"] for event in fresh_events],
                "verified_outcomes": outcomes,
            })

        dependencies = task["depends_on"]
        dependencies_complete = all(
            task_reports[dependency]["status"] == "completed"
            for dependency in dependencies
        )
        satisfied_count = sum(item["satisfied"] for item in criteria_reports)
        if task_conflicts:
            status = "conflicted"
        elif not dependencies_complete:
            status = "blocked"
        elif task_stale:
            status = "stale"
        elif satisfied_count == len(criteria_reports):
            status = "completed"
        elif satisfied_count:
            status = "in_progress"
        else:
            status = "ready"

        blocking = [
            {"task_id": dependency, "status": task_reports[dependency]["status"]}
            for dependency in dependencies
            if task_reports[dependency]["status"] != "completed"
        ]
        task_reports[task_id] = {
            "task_id": task_id,
            "title": task["title"],
            "status": status,
            "depends_on": dependencies,
            "blocking_dependencies": blocking,
            "criteria": criteria_reports,
            "conflicts": task_conflicts,
            "stale_criteria": task_stale,
            "satisfied_criteria": satisfied_count,
            "total_criteria": len(criteria_reports),
        }

    priority = {"conflicted": 0, "stale": 1, "in_progress": 2, "ready": 3}
    candidates = [
        task_reports[task_id] for task_id in order
        if task_reports[task_id]["status"] in priority
    ]
    candidates.sort(key=lambda item: (priority[item["status"]], order.index(item["task_id"])))
    next_task = candidates[0] if candidates else None

    milestones = []
    for milestone in validated["milestones"]:
        members = [task_reports[task_id] for task_id in milestone["task_ids"]]
        statuses = [item["status"] for item in members]
        if "conflicted" in statuses:
            status = "conflicted"
        elif "stale" in statuses:
            status = "stale"
        elif all(value == "completed" for value in statuses):
            status = "completed"
        elif all(value == "blocked" for value in statuses):
            status = "blocked"
        else:
            status = "in_progress"
        milestones.append({
            "milestone_id": milestone["id"],
            "title": milestone["title"],
            "status": status,
            "task_ids": milestone["task_ids"],
        })

    if next_task is None:
        recommendation = {
            "action": "independent_review",
            "reason": "all declared tasks meet their verified criteria; seek independent review before claiming program success",
        }
    elif next_task["status"] == "conflicted":
        recommendation = {
            "action": "resolve_evidence_conflict",
            "task_id": next_task["task_id"],
            "reason": "verified records contain incompatible outcomes; do not select a winner automatically",
        }
    elif next_task["status"] == "stale":
        recommendation = {
            "action": "refresh_evidence",
            "task_id": next_task["task_id"],
            "reason": "the matching evidence exceeds its declared event-age limit",
        }
    elif next_task["status"] == "in_progress":
        recommendation = {
            "action": "complete_remaining_criteria",
            "task_id": next_task["task_id"],
            "reason": "some but not all declared criteria have verified evidence",
        }
    else:
        recommendation = {
            "action": "review_ready_task",
            "task_id": next_task["task_id"],
            "reason": "this is the first eligible task in deterministic dependency order",
        }

    return {
        "schema_version": "1.0",
        "program_id": validated["program_id"],
        "memory_head_hash": state["head_hash"],
        "memory_event_count": head_sequence,
        "task_order": order,
        "tasks": [task_reports[task_id] for task_id in order],
        "milestones": milestones,
        "conflict_count": sum(len(item["conflicts"]) for item in task_reports.values()),
        "verifier_error_count": verifier_errors,
        "next_action_proposal": recommendation,
        "governance": {
            "executes_tasks": False,
            "changes_memory": False,
            "resolves_conflicts_automatically": False,
            "allocates_resources": False,
            "execution_authorized": False,
            "resource_allocation_authorized": False,
            "owner_approval_required": True,
        },
        "limitations": [
            "Contradictory verified outcomes are reported, not reconciled by recency or majority vote.",
            "Event-age freshness is a ledger-sequence heuristic, not wall-clock age.",
            "The host verifier must be controlled outside agent processes.",
            "Accepted evidence does not establish scientific truth or independent replication.",
            "The local memory ledger still has no distributed synchronization or externally protected checkpoint.",
        ],
    }
