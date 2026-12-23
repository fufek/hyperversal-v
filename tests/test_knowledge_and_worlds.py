import json

import pytest

from hv5.research.knowledge import validate_knowledge_record, write_knowledge_record
from hv5.research.alternative_worlds import compare_worlds, validate_world


def _record():
    return {
        "record_id": "K-001", "title": "Example observation", "claim": "A measured value was reported.",
        "domain": "physics", "epistemic_status": "observation",
        "source": {"kind": "dataset", "locator": "https://example.org/data", "accessed_at": "2026-12-23"},
        "limitations": ["One instrument and one observation campaign."], "confidence": 0.5,
    }


def _baseline():
    return {
        "scenario_id": "baseline-1", "title": "Reference model", "model_family": "toy-model",
        "interpretation": "baseline", "assumptions": {"g": 9.81, "dimensions": 3},
        "constraints": ["Parameters are declared, not inferred."], "predictions": [],
        "limitations": ["Illustrative model only."],
    }


def _alternative():
    return {
        "scenario_id": "alt-1", "title": "Changed parameter model", "model_family": "toy-model",
        "interpretation": "counterfactual", "baseline_id": "baseline-1",
        "assumptions": {"g": 4.0, "dimensions": 3},
        "constraints": [], "predictions": ["A model-specific prediction must be derived."],
        "limitations": ["Not evidence of another physical universe."],
    }


def test_knowledge_record_requires_source_and_scope():
    assert validate_knowledge_record(_record()) == []
    record = _record()
    record["source"]["locator"] = ""
    assert any("source.locator" in error for error in validate_knowledge_record(record))


def test_hypothesis_requires_limitations_and_confidence_is_bounded():
    record = _record()
    record["epistemic_status"] = "hypothesis"
    record["limitations"] = []
    record["confidence"] = 1.2
    errors = validate_knowledge_record(record)
    assert any("limitations" in error for error in errors)
    assert any("confidence" in error for error in errors)


def test_knowledge_archive_is_non_overwriting(tmp_path):
    path = tmp_path / "knowledge" / "record.json"
    write_knowledge_record(_record(), path)
    assert json.loads(path.read_text())["record_id"] == "K-001"
    with pytest.raises(FileExistsError):
        write_knowledge_record(_record(), path)


def test_world_scenario_requires_explicit_limits():
    assert validate_world(_baseline()) == []
    scenario = _alternative()
    scenario["limitations"] = []
    assert any("limitations" in error for error in validate_world(scenario))


def test_counterfactual_comparison_reports_only_assumption_differences():
    result = compare_worlds(_baseline(), _alternative())
    assert result["comparison_status"] == "assumption_diff_only"
    assert result["changed_parameter_count"] == 1
    assert result["parameter_differences"][0]["parameter"] == "dimensions"
    assert result["parameter_differences"][1]["changed"] is True
    assert "not evidence" in result["epistemic_boundary"]


def test_counterfactual_must_reference_exact_baseline():
    alternative = _alternative()
    alternative["baseline_id"] = "other"
    with pytest.raises(ValueError, match="baseline_id"):
        compare_worlds(_baseline(), alternative)
