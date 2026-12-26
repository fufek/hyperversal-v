"""Deterministic, proposal-only planning for bounded research programs.

Completion is evidence-gated through a host-owned verifier. This module never
executes tasks, allocates resources, writes memory, or grants authorization.
"""
from __future__ import annotations

from collections import defaultdict
from math import isfinite
from typing import Any, Callable

from .cognitive_memory import EVENT_TYPES, verify_memory

class ResearchProgramError(ValueError):
    """Invalid research program or inconsistent evidence history."""

def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

def _positive_number(value: Any) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)\n            and isfinite(value) and value > 0)

def _validate_program(program: Any) -> dict[str, Any]:
    if not isinstance(program, dict):
        raise ResearchProgramError("program must be an object")
    if program.get("schema_version") != "1.0":
        raise ResearchProgramError("unsupported program schema_version")
    if not _nonempty(program.get("program_id")) or not _nonempty(program.get("goal")):
        raise ResearchProgramError("program_id and goal are required")
    questions = program.get("research_questions")
    tasks = program.get("tasks")
    budget = program.get("resource_budget")
    milestones = program.get("milestones", [])
    if not isinstance(questions, list) or not questions or len(questions) > 128:
        raise ResearchProgramError("research_questions must contain 1..128 items")
    if not isinstance(tasks, list) or not tasks or len(tasks) > 256:
        raise ResearchProgramError("tasks must contain 1..256 items")
    if not isinstance(budget, dict) or any(
        not _positive_number(budget.get(key))
        for key in ("max_compute_units", "max_wall_seconds", "max_cost_units")
    ):
        raise ResearchProgramError("resource_budget requires positive compute, wall-time, and cost ceilings")
    if not isinstance(milestones, list) or len(milestones) > 128:
        raise ResearchProgramError("milestones must be a list of at most 128 items")

    question_ids: set[str] = set()
    for question in questions:
        if not isinstance(question, dict) or not _nonempty(question.get("id")) or not _nonempty(question.get("text")):
            raise ResearchProgramError("each research question requires a unique id and text")
        if question["id"] in question_ids:
            raise ResearchProgramError("duplicate research question id")
        question_ids.add(question["id"])

    task_ids: set[str] = set()
    normalized_tasks: dict[str, dict[str, Any]] = {}
    for task in tasks:
        if not isinstance(task, dict) or not _nonempty(task.get("id")) or not _nonempty(task.get("title")):
            raise ResearchProgramError("each task requires a unique id and title")
        task_id = task["id"]
        if task_id in task_ids:
            raise ResearchProgramError("duplicate task id")
        task_ids.add(task_id)
        dependencies = task.get("depends_on", [])
        linked_questions = task.get("question_ids", [])
        criteria = task.get("completion_criteria")
        if not isinstance(dependencies, list) or any(not _nonempty(x) for x in dependencies):
            raise ResearchProgramError(f"task {task_id} depends_on must be a list of ids")
        if len(set(dependencies)) != len(dependencies) or task_id in dependencies:
            raise ResearchProgramError(f"task {task_id} has duplicate or self dependencies")
        if not isinstance(linked_questions, list) or not linked_questions or any(x not in question_ids for x in linked_questions):
            raise ResearchProgramError(f"task {task_id} must reference known research questions")
        if not isinstance(criteria, list) or not criteria:
            raise ResearchProgramError(f"task {task_id} requires completion_criteria")
        seen_criteria: set[str] = set()
        for criterion in criteria:
            if not isinstance(criterion, dict):
                raise ResearchProgramError(f"task {task_id} has malformed completion criterion")
            cid = criterion.get("id")
            event_type = criterion.get("event_type")
            entity_id = criterion.get("entity_id")
            if not _nonempty(cid) or cid in seen_criteria:
                raise ResearchProgramError(f"task {task_id} criteria require unique ids")
            if event_type not in EVENT_TYPES or not _nonempty(entity_id):
                raise ResearchProgramError(f"criterion {cid} requires a supported event_type and entity_id")
            if "outcome" in criterion and not _nonempty(criterion["outcome"]):
                raise ResearchProgramError(f"criterion {cid} outcome must be a non-empty string")
            seen_criteria.add(cid)
        normalized_tasks[task_id] = {
            "id": task_id, "title": task["title"],
            "depends_on": list(dependencies),
            "question_ids": list(linked_questions),
            "completion_criteria": [dict(item) for item in criteria],
        }

    for task_id, task in normalized_tasks.items():
        unknown = set(task["depends_on"]) - task_ids
        if unknown:
            raise ResearchProgramError(f"task {task_id} depends on unknown task(s): {sorted(unknown)}")

    milestone_ids: set[str] = set()
    for milestone in milestones:
        if not isinstance(milestone, dict) or not _nonempty(milestone.get("id")) or not _nonempty(milestone.get("title")):
            raise ResearchProgramError("each milestone requires an id and title")
        if milestone["id"] in milestone_ids:
            raise ResearchProgramError("duplicate milestone id")
        milestone_ids.add(milestone["id"])
        members = milestone.get("task_ids")
        if not isinstance(members, list) or not members or any(x not in task_ids for x in members):
            raise ResearchProgramError(f"milestone {milestone['id']} must reference known tasks")
        if len(set(members)) != len(members):
            raise ResearchProgramError(f"milestone {milestone['id']} contains duplicate tasks")

    return {
        "program_id": program["program_id"],
        "goal": program["goal"],
        "research_questions": [dict(q) for q in questions],
        "tasks": normalized_tasks,
        "resource_budget": dict(budget),
        "milestones": [dict(m) for m in milestones],
    }

def _topological_order(tasks: dict[str, dict[str, Any]]) -> list[str]:
    indegree = {task_id: len(task["depends_on"]) for task_id, task in tasks.items()}
    children: dict[str, list[str]] = defaultdict(list)
    for task_id, task in tasks.items():
        for dependency in task["depends_on"]:
            children[dependency].append(task_id)
    ready = sorted(task_id for task_id, degree in indegree.items() if degree == 0)
    order: list[str] = []
    while ready:
        current = ready.pop(0)
        order.append(current)
        for child in sorted(children[current]):
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
                ready.sort()
    if len(order) != len(tasks):
        raise ResearchProgramError("task dependency graph contains a cycle")
    return order

def plan_research_program(
    program: dict[str, Any],
    memory_path: str,
    *,
    evidence_verifier: Callable[[dict[str, Any]], bool],
) -> dict[str, Any]:
    """Evaluate a program against verified memory and propose the next task.

    evidence_verifier must be a trusted host-owned function. It is called only
    for matching ledger events; absent or failing verification never completes
    a criterion. The function is not a user/agent-provided policy extension.
    """
    if not callable(evidence_verifier):
        raise ResearchProgramError("a host-owned evidence_verifier is required")
    validated = _validate_program(program)
    state = verify_memory(memory_path)
    order = _topological_order(validated["tasks"])
    events = state["events"]

    task_states: dict[str, dict[str, Any]] = {}
    for task_id in order:
        task = validated["tasks"][task_id]
        criterion_results = []
        for criterion in task["completion_criteria"]:
            matched = []
            for event in events:
                payload = event["payload"]
                if event["event_type"] != criterion["event_type"]:
                    continue
                if payload.get("entity_id") != criterion["entity_id"]:
                    continue
                if "outcome" in criterion and payload.get("outcome") != criterion["outcome"]:
                    continue
                try:
                    trusted = evidence_verifier(dict(event))
                except Exception:
                    trusted = False
                if trusted is True:
                    matched.append(event["event_hash"])
            criterion_results.append({
                "criterion_id": criterion["id"],
                "satisfied": bool(matched),
                "verified_event_hashes": matched,
            })

        dependencies = task["depends_on"]
        dependencies_complete = all(
            task_states[dependency]["status"] == "completed"
            for dependency in dependencies
        )
        satisfied_count = sum(item["satisfied"] for item in criterion_results)
        if not dependencies_complete:
            status = "blocked"
        elif satisfied_count == len(criterion_results):
            status = "completed"
        elif satisfied_count:
            status = "in_progress"
        else:
            status = "ready"
        task_states[task_id] = {
            "task_id": task_id,
            "title": task["title"],
            "status": status,
            "depends_on": dependencies,
            "question_ids": task["question_ids"],
            "criteria": criterion_results,
            "satisfied_criteria": satisfied_count,
            "total_criteria": len(criterion_results),
        }

    next_candidates = [
        task_states[task_id] for task_id in order
        if task_states[task_id]["status"] in {"in_progress", "ready"}
    ]
    next_task = next_candidates[0] if next_candidates else None

    milestone_states = []
    for milestone in validated["milestones"]:
        statuses = [task_states[task_id]["status"] for task_id in milestone["task_ids"]]
        status = "completed" if all(x == "completed" for x in statuses) else (
            "blocked" if all(x == "blocked" for x in statuses) else "in_progress"
        )
        milestone_states.append({
            "milestone_id": milestone["id"],
            "title": milestone["title"],
            "status": status,
            "task_ids": milestone["task_ids"],
        })

    return {
        "schema_version": "1.0",
        "program_id": validated["program_id"],
        "goal": validated["goal"],
        "memory_head_hash": state["head_hash"],
        "memory_event_count": state["event_count"],
        "task_order": order,
        "tasks": [task_states[task_id] for task_id in order],
        "milestones": milestone_states,
        "next_task_proposal": None if next_task is None else {
            "task_id": next_task["task_id"],
            "title": next_task["title"],
            "reason": "first eligible task in deterministic topological order; verified completion criteria and dependencies were checked",
        },
        "resource_budget_ceiling": validated["resource_budget"],
        "governance": {
            "executes_tasks": False,
            "allocates_resources": False,
            "changes_memory": False,
            "changes_source_code": False,
            "authorizes_itself": False,
            "execution_authorized": False,
            "resource_allocation_authorized": False,
            "owner_approval_required": True,
        },
        "limitations": [
            "Evidence verification is delegated to a trusted host-owned verifier.",
            "A verified ledger event establishes only that the host verifier accepted that event under its own policy; it does not prove scientific truth.",
            "This planner does not synchronize memory across nodes or provide an externally protected checkpoint.",
            "Budget values are ceilings in a proposal, not reservations or actual resource measurements.",
        ],
    }
