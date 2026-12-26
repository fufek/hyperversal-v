import copy

import pytest

from hv5.research.cognitive_orchestrator import run_cognitive_cycle


def _payload():
    return {
        "schema_version": "1.0",
        "cycle_id": "cycle-001",
        "observation": {
            "id": "obs-001",
            "summary": "A bounded solver comparison produced differing outcomes.",
            "evidence": [{"id": "run-001", "sha256": "a" * 64}],
        },
        "hypotheses": [
            {
                "id": "h-secondary",
                "question": "Does the alternate solver reproduce the result?",
                "claim": "The alternate solver will agree on the frozen input.",
                "proposed_test": "Run an independent solver on the same hashed input.",
                "falsification_conditions": ["Any disagreement on the canonical input."],
                "evidence_refs": ["run-001"],
                "limitations": ["One finite instance does not establish general performance."],
                "scores": {
                    "knowledge_value": 0.9,
                    "falsifiability": 0.9,
                    "feasibility": 0.8,
                    "resource_efficiency": 0.7,
                },
            },
            {
                "id": "h-primary",
                "question": "Can the result be independently checked?",
                "claim": "A separate checker accepts a certificate.",
                "proposed_test": "Validate the certificate with an independent checker.",
                "falsification_conditions": ["The checker rejects the certificate."],
                "evidence_refs": ["run-001"],
                "limitations": ["The certificate format and checker require separate trust review."],
                "scores": {
                    "knowledge_value": 1.0,
                    "falsifiability": 1.0,
                    "feasibility": 0.7,
                    "resource_efficiency": 0.8,
                },
            },
        ],
    }


def test_cycle_is_deterministic_and_selects_highest_scoring_hypothesis():
    payload = _payload()
    first = run_cognitive_cycle(payload)
    second = run_cognitive_cycle(payload)
    assert first == second
    assert first["selected_hypothesis"]["hypothesis_id"] == "h-primary"
    assert first["cycle_digest_sha256"]


def test_unknown_evidence_reference_makes_hypothesis_inconclusive():
    payload = _payload()
    payload["hypotheses"][0]["evidence_refs"] = ["missing"]
    result = run_cognitive_cycle(payload)
    row = next(item for item in result["evaluations"] if item["hypothesis_id"] == "h-secondary")
    assert row["status"] == "INCONCLUSIVE"
    assert row["issues"] == ["unknown_evidence_references:missing"]


def test_missing_falsification_and_limitations_are_inconclusive():
    payload = _payload()
    payload["hypotheses"][0]["falsification_conditions"] = []
    payload["hypotheses"][0]["limitations"] = []
    result = run_cognitive_cycle(payload)
    row = next(item for item in result["evaluations"] if item["hypothesis_id"] == "h-secondary")
    assert "no_falsification_conditions" in row["issues"]
    assert "limitations_not_declared" in row["issues"]


def test_no_eligible_hypothesis_produces_questions_not_a_selection():
    payload = _payload()
    payload["hypotheses"][0]["evidence_refs"] = []
    payload["hypotheses"][1]["evidence_refs"] = ["unknown"]
    result = run_cognitive_cycle(payload)
    assert result["selected_hypothesis"] is None
    assert result["reflection"]["eligible_count"] == 0


def test_duplicate_ids_and_bad_scores_are_rejected():
    payload = _payload()
    payload["hypotheses"][1]["id"] = payload["hypotheses"][0]["id"]
    with pytest.raises(ValueError, match="unique"):
        run_cognitive_cycle(payload)
    payload = _payload()
    payload["hypotheses"][0]["scores"]["knowledge_value"] = True
    with pytest.raises(ValueError, match="between 0 and 1"):
        run_cognitive_cycle(payload)


def test_duplicate_evidence_and_bad_digest_are_rejected():
    payload = _payload()
    payload["observation"]["evidence"].append({"id": "run-001", "sha256": "b" * 64})
    with pytest.raises(ValueError, match="duplicate evidence"):
        run_cognitive_cycle(payload)
    payload = _payload()
    payload["observation"]["evidence"][0]["sha256"] = "not-a-digest"
    with pytest.raises(ValueError, match="SHA-256"):
        run_cognitive_cycle(payload)


def test_governance_is_explicitly_non_executing():
    result = run_cognitive_cycle(_payload())
    assert result["governance"]["executes_experiments"] is False
    assert result["governance"]["writes_source_code"] is False
    assert result["governance"]["merges_or_deploys"] is False


def test_input_is_not_mutated():
    payload = _payload()
    original = copy.deepcopy(payload)
    run_cognitive_cycle(payload)
    assert payload == original
