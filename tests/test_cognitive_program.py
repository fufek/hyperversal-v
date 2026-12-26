import pytest

from hv5.research.cognitive_memory import append_memory_event
from hv5.research.cognitive_program import ResearchProgramError, plan_research_program

def sample_program():
    return {
        "schema_version": "1.0",
        "program_id": "program-1",
        "goal": "Independently assess the bounded solver result.",
        "research_questions": [
            {"id": "q1", "text": "Does the independent checker accept the certificate?"},
            {"id": "q2", "text": "Can the result be reproduced?"},
        ],
        "tasks": [
            {
                "id": "verify",
                "title": "Verify the proof artifact",
                "depends_on": [],
                "question_ids": ["q1"],
                "completion_criteria": [
                    {"id": "c1", "event_type": "experiment_result", "entity_id": "verify", "outcome": "supports"}
                ],
            },
            {
                "id": "replicate",
                "title": "Run an independent replication",
                "depends_on": ["verify"],
                "question_ids": ["q2"],
                "completion_criteria": [
                    {"id": "c2", "event_type": "experiment_result", "entity_id": "replicate", "outcome": "supports"}
                ],
            },
            {
                "id": "review",
                "title": "Review alternative explanations",
                "depends_on": ["verify"],
                "question_ids": ["q1", "q2"],
                "completion_criteria": [
                    {"id": "c3", "event_type": "reflection", "entity_id": "review"}
                ],
            },
        ],
        "milestones": [
            {"id": "m1", "title": "Evidence verification", "task_ids": ["verify", "replicate"]},
        ],
        "resource_budget": {
            "max_compute_units": 1000,
            "max_wall_seconds": 3600,
            "max_cost_units": 25,
        },
    }

def test_orders_tasks_and_proposes_first_eligible_without_execution(tmp_path):
    result = plan_research_program(sample_program(), str(tmp_path / "memory.jsonl"), evidence_verifier=lambda event: True)
    assert result["task_order"] == ["verify", "replicate", "review"]
    assert result["tasks"][0]["status"] == "ready"
    assert result["tasks"][1]["status"] == "blocked"
    assert result["next_task_proposal"]["task_id"] == "verify"
    assert result["governance"]["execution_authorized"] is False
    assert result["governance"]["resource_allocation_authorized"] is False

def test_completion_requires_matching_event_and_host_verification(tmp_path):
    path = tmp_path / "memory.jsonl"
    append_memory_event(path, "experiment_result", {
        "entity_id": "verify", "outcome": "supports", "summary": "certificate checked",
        "evidence_refs": [{"id": "cert-1", "sha256": "a" * 64}],
    })
    program = sample_program()
    result = plan_research_program(program, str(path), evidence_verifier=lambda event: True)
    assert result["tasks"][0]["status"] == "completed"
    assert result["tasks"][1]["status"] == "ready"
    assert result["next_task_proposal"]["task_id"] == "replicate"

def test_unverified_or_wrong_outcome_event_does_not_complete_task(tmp_path):
    path = tmp_path / "memory.jsonl"
    append_memory_event(path, "experiment_result", {
        "entity_id": "verify", "outcome": "inconclusive", "summary": "not enough evidence",
    })
    result = plan_research_program(sample_program(), str(path), evidence_verifier=lambda event: True)
    assert result["tasks"][0]["status"] == "ready"
    result = plan_research_program(sample_program(), str(path), evidence_verifier=lambda event: False)
    assert result["tasks"][0]["status"] == "ready"

def test_partial_criteria_produce_in_progress_and_verifier_errors_fail_closed(tmp_path):
    program = sample_program()
    program["tasks"][0]["completion_criteria"].append({
        "id": "c1b", "event_type": "reflection", "entity_id": "verify",
    })
    path = tmp_path / "memory.jsonl"
    append_memory_event(path, "experiment_result", {
        "entity_id": "verify", "outcome": "supports", "summary": "verified",
    })
    result = plan_research_program(program, str(path), evidence_verifier=lambda event: True)
    assert result["tasks"][0]["status"] == "in_progress"
    result = plan_research_program(program, str(path), evidence_verifier=lambda event: (_ for _ in ()).throw(RuntimeError()))
    assert result["tasks"][0]["status"] == "ready"

def test_rejects_cycles_unknown_dependencies_and_invalid_budgets(tmp_path):
    program = sample_program()
    program["tasks"][0]["depends_on"] = ["replicate"]
    with pytest.raises(ResearchProgramError, match="cycle"):
        plan_research_program(program, str(tmp_path / "m1"), evidence_verifier=lambda event: True)
    program = sample_program()
    program["tasks"][0]["depends_on"] = ["missing"]
    with pytest.raises(ResearchProgramError, match="unknown"):
        plan_research_program(program, str(tmp_path / "m2"), evidence_verifier=lambda event: True)
    program = sample_program()
    program["resource_budget"]["max_cost_units"] = 0
    with pytest.raises(ResearchProgramError, match="resource_budget"):
        plan_research_program(program, str(tmp_path / "m3"), evidence_verifier=lambda event: True)

def test_rejects_unknown_question_and_duplicate_criteria(tmp_path):
    program = sample_program()
    program["tasks"][0]["question_ids"] = ["missing"]
    with pytest.raises(ResearchProgramError, match="known research questions"):
        plan_research_program(program, str(tmp_path / "m1"), evidence_verifier=lambda event: True)
    program = sample_program()
    program["tasks"][0]["completion_criteria"].append(dict(program["tasks"][0]["completion_criteria"][0]))
    with pytest.raises(ResearchProgramError, match="unique ids"):
        plan_research_program(program, str(tmp_path / "m2"), evidence_verifier=lambda event: True)

def test_requires_host_verifier(tmp_path):
    with pytest.raises(ResearchProgramError, match="host-owned"):
        plan_research_program(sample_program(), str(tmp_path / "memory"), evidence_verifier=None)
