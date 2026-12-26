import pytest
from hv5.research.cognitive_continuity import ContinuityError, run_continuity_cycle
from hv5.research.cognitive_memory import append_memory_event, verify_memory

def report(cycle_id="c2"):
    return {
        "cycle_id": cycle_id,
        "cycle_digest_sha256": "d" * 64,
        "observation": {"id": "obs-2", "summary": "new observation"},
        "evaluations": [
            {"hypothesis_id": "h1", "question": "Does the solver agree?", "claim": "agreement", "status": "ELIGIBLE_FOR_REVIEW"},
            {"hypothesis_id": "h2", "question": "Does the bound hold?", "claim": "bound", "status": "INCONCLUSIVE"},
        ],
    }

def test_reads_history_and_identifies_unresolved_questions(tmp_path):
    path = tmp_path / "memory.jsonl"
    append_memory_event(path, "hypothesis", {"entity_id":"h1","cycle_id":"c1","claim":"agreement"})
    append_memory_event(path, "experiment_result", {"entity_id":"h1","cycle_id":"c1","outcome":"supports","summary":"prior replication"})
    result = run_continuity_cycle(path, report())
    assert result["comparisons"][0]["previous_outcome"] == "supports"
    assert result["unresolved_questions"] == [
        {"hypothesis_id":"h1","question":"Does the solver agree?","reason":"no_result_recorded"},
        {"hypothesis_id":"h2","question":"Does the bound hold?","reason":"no_result_recorded"},
    ]
    assert result["next_plan"]["execution_authorized"] is False
    assert verify_memory(path)["event_count"] == result["memory_event_count"]

def test_result_comparison_and_stance_change_requires_reason(tmp_path):
    path = tmp_path / "memory.jsonl"
    append_memory_event(path, "hypothesis", {"entity_id":"h1","claim":"claim"})
    append_memory_event(path, "experiment_result", {"entity_id":"h1","outcome":"supports","summary":"old"})
    with pytest.raises(ContinuityError, match="requires an explicit change reason"):
        run_continuity_cycle(path, report(), experiment_results=[
            {"hypothesis_id":"h1","outcome":"contradicts","summary":"new evidence"}
        ])
    result = run_continuity_cycle(
        path, report("c3"),
        experiment_results=[{"hypothesis_id":"h1","outcome":"contradicts","summary":"new evidence"}],
        change_reasons={"h1":"Independent replication contradicted the earlier result."},
    )
    assert result["stance_changes"][0]["previous_outcome"] == "supports"
    assert result["stance_changes"][0]["new_outcome"] == "contradicts"
    assert result["stance_changes"][0]["reason"]

def test_inconclusive_result_remains_unresolved(tmp_path):
    path = tmp_path / "memory.jsonl"
    result = run_continuity_cycle(path, report(), experiment_results=[
        {"hypothesis_id":"h1","outcome":"inconclusive","summary":"insufficient power"}
    ])
    assert result["unresolved_questions"][0]["reason"] == "result_inconclusive"

def test_duplicate_cycle_and_unknown_result_rejected(tmp_path):
    path = tmp_path / "memory.jsonl"
    run_continuity_cycle(path, report())
    with pytest.raises(ContinuityError, match="already exists"):
        run_continuity_cycle(path, report())
    with pytest.raises(ContinuityError, match="unknown hypothesis"):
        run_continuity_cycle(tmp_path / "other.jsonl", report("c3"), experiment_results=[
            {"hypothesis_id":"unknown","outcome":"supports","summary":"x"}
        ])

def test_nonempty_reason_is_required_only_for_changed_stance(tmp_path):
    path = tmp_path / "memory.jsonl"
    append_memory_event(path, "experiment_result", {"entity_id":"h1","outcome":"supports","summary":"old"})
    with pytest.raises(ContinuityError, match="non-empty reasons"):
        run_continuity_cycle(path, report(), change_reasons={"h1":" "})
