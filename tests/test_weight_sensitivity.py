import pytest

from hv5.research.weight_sensitivity import analyze_weight_sensitivity


WEIGHTS = {"knowledge": 0.30, "gap": 0.25, "falsifiability": 0.20, "feasibility": 0.15, "efficiency": 0.10}
SCORES = {
    "sat": {"knowledge": 1.0, "gap": 1.0, "falsifiability": 1.0, "feasibility": 0.70, "efficiency": 0.75},
    "maxcut": {"knowledge": 0.90, "gap": 0.90, "falsifiability": 0.95, "feasibility": 0.85, "efficiency": 0.80},
}


def test_sensitivity_is_deterministic_and_reports_baseline():
    first = analyze_weight_sensitivity(SCORES, WEIGHTS)
    second = analyze_weight_sensitivity(SCORES, WEIGHTS)
    assert first == second
    assert first["baseline_ranking"][0] == "sat"
    assert first["scenario_count"] == 20
    assert 0 <= first["top_candidate_stability_fraction"] <= 1


def test_every_perturbed_weight_vector_is_normalized():
    result = analyze_weight_sensitivity(SCORES, WEIGHTS)
    for scenario in result["scenarios"]:
        assert sum(scenario["weights"].values()) == pytest.approx(1.0)


def test_equal_weight_scenario_is_reported():
    result = analyze_weight_sensitivity(SCORES, WEIGHTS)
    assert result["equal_weight_ranking"] == ["sat", "maxcut"]
    assert result["equal_weight_top_candidate_changed"] is False


@pytest.mark.parametrize("weights", [{}, {"a": 0.0, "b": 1.0}, {"a": -1, "b": 2}, {"a": 1}])
def test_invalid_weights_are_rejected(weights):
    with pytest.raises(ValueError):
        analyze_weight_sensitivity({"x": {"a": 1, "b": 1}, "y": {"a": 0, "b": 0}}, weights)


def test_mismatched_or_invalid_candidate_scores_are_rejected():
    with pytest.raises(ValueError, match="exactly"):
        analyze_weight_sensitivity({"x": {"a": 1}, "y": {"a": 0}}, {"a": 0.5, "b": 0.5})
    with pytest.raises(ValueError, match="between 0 and 1"):
        analyze_weight_sensitivity({"x": {"a": 2, "b": 1}, "y": {"a": 0, "b": 0}}, {"a": 0.5, "b": 0.5})


def test_invalid_perturbations_are_rejected():
    with pytest.raises(ValueError):
        analyze_weight_sensitivity(SCORES, WEIGHTS, perturbations=(1.0,))
