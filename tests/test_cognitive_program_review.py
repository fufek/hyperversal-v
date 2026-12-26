import pytest

from hv5.research.cognitive_memory import append_memory_event
from hv5.research.cognitive_program import ResearchProgramError
from hv5.research.cognitive_program_review import review_research_program

def program():
    return {
        "schema_version": "1.0",
        "program_id": "review-1",
        "goal": "Review replicated solver evidence.",
        "research_questions": [{"id": "q1", "text": "Does the result hold?"}],
        "tasks": [
            {
                "id": "verify",
                "title": "Verify evidence",
                "depends_on": [],
                "question_ids": ["q1"],
                "completion_criteria": [
                    {"id": "c1", "event_type": "experiment_result", "entity_id": "verify", "outcome": "supports"}
                ],
            },
            {
                "id": "replicate",
                "title": "Independent replication",
                "depends_on": ["verify"],
                "question_ids": ["q1"],
                "completion_criteria": [
                    {"id": "c2", "event_type": "experiment_result", "entity_id": "replicate", "outcome": "supports"}
                ],
            },
        ],
        "milestones": [{"id": "m1", "title": "Evidence", "task_ids": ["verify", "replicate"]}],
        "resource_budget": {"max_compute_units": 100, "max_wall_seconds": 600, "max_cost_units": 5},
    }

def test_conflicting_verified_outcomes_are_flagged_not_voted(tmp_path):
    path = tmp_path / "memory.jsonl"
    for outcome, summary in [("supports", "first"), ("contradicts", "replication")]:
        append_memory_event(path, "experiment_result", {
            "entity_id": "verify", "outcome": outcome, "summary": summary,
        })
    result = review_research_program(program(), str(path), evidence_verifier=lambda event: True)
    task = result["tasks"][0]
    assert task["status"] == "conflicted"
    assert task["conflicts"][0]["verified_outcomes"] == ["contradicts", "supports"]
    assert result["next_action_proposal"]["action"] == "resolve_evidence_conflict"
    assert result["tasks"][1]["status"] == "blocked"
    assert result["governance"]["resolves_conflicts_automatically"] is False

def test_single_verified_outcome_contradicting_criterion_is_flagged(tmp_path):
    path = tmp_path / "memory.jsonl"
    append_memory_event(path, "experiment_result", {
        "entity_id": "verify", "outcome": "contradicts", "summary": "counter-evidence",
    })
    result = review_research_program(program(), str(path), evidence_verifier=lambda event: True)
    assert result["tasks"][0]["status"] == "conflicted"
    assert result["next_action_proposal"]["action"] == "resolve_evidence_conflict"

def test_unverified_conflicting_record_does_not_create_conflict(tmp_path):
    path = tmp_path / "memory.jsonl"
    append_memory_event(path, "experiment_result", {
        "entity_id": "verify", "outcome": "supports", "summary": "accepted",
    })
    append_memory_event(path, "experiment_result", {
        "entity_id": "verify", "outcome": "contradicts", "summary": "untrusted",
    })
    result = review_research_program(
        program(), str(path),
        evidence_verifier=lambda event: event["payload"]["outcome"] == "supports",
    )
    assert result["tasks"][0]["status"] == "completed"

def test_stale_evidence_is_proposed_for_refresh(tmp_path):
    path = tmp_path / "memory.jsonl"
    append_memory_event(path, "experiment_result", {
        "entity_id": "verify", "outcome": "supports", "summary": "old result",
    })
    for index in range(3):
        append_memory_event(path, "observation", {"entity_id": f"noise-{index}"})
    p = program()
    p["tasks"][0]["completion_criteria"][0]["max_age_events"] = 1
    result = review_research_program(p, str(path), evidence_verifier=lambda event: True)
    assert result["tasks"][0]["status"] == "stale"
    assert result["next_action_proposal"]["action"] == "refresh_evidence"

def test_partial_evidence_is_in_progress_and_downstream_blocked(tmp_path):
    path = tmp_path / "memory.jsonl"
    p = program()
    p["tasks"][0]["completion_criteria"].append({
        "id": "c1b", "event_type": "reflection", "entity_id": "verify",
    })
    append_memory_event(path, "experiment_result", {
        "entity_id": "verify", "outcome": "supports", "summary": "partial",
    })
    result = review_research_program(p, str(path), evidence_verifier=lambda event: True)
    assert result["tasks"][0]["status"] == "in_progress"
    assert result["tasks"][1]["status"] == "blocked"
    assert result["next_action_proposal"]["action"] == "complete_remaining_criteria"

def test_verifier_exception_fails_closed(tmp_path):
    path = tmp_path / "memory.jsonl"
    append_memory_event(path, "experiment_result", {
        "entity_id": "verify", "outcome": "supports", "summary": "record",
    })
    def broken(_event):
        raise RuntimeError("unavailable")
    result = review_research_program(program(), str(path), evidence_verifier=broken)
    assert result["tasks"][0]["status"] == "ready"
    assert result["verifier_error_count"] == 1

def test_rejects_invalid_freshness_limit_and_requires_host_verifier(tmp_path):
    p = program()
    p["tasks"][0]["completion_criteria"][0]["max_age_events"] = -1
    with pytest.raises(ResearchProgramError, match="max_age_events"):
        review_research_program(p, str(tmp_path / "m"), evidence_verifier=lambda event: True)
    with pytest.raises(ResearchProgramError, match="host-owned"):
        review_research_program(program(), str(tmp_path / "m"), evidence_verifier=None)
