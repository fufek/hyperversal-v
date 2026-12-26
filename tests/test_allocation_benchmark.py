import pytest

from hv5.research.allocation_benchmark import compare_allocation_strategies


@pytest.fixture
def delayed_bloomer_profiles():
    return {
        "alpha": {1: 0.90, 2: 0.85, 3: 0.80, 4: 0.88, 12: 0.90},
        "beta": {1: 0.80, 2: 0.80, 3: 0.82, 4: 0.84, 12: 0.91},
        "gamma": {1: 0.70, 2: 0.72, 3: 0.90, 4: 0.93, 12: 0.99},
        "delta": {1: 0.10, 2: 0.20, 3: 0.20, 4: 0.30, 12: 0.40},
    }


def test_methods_share_same_total_budget_and_detect_delayed_bloomer(delayed_bloomer_profiles):
    result = compare_allocation_strategies(
        delayed_bloomer_profiles,
        {"alpha": 0.9, "beta": 0.8, "gamma": 0.7, "delta": 0.1},
        seed=7,
    )
    assert result["total_budget"] == 12
    assert result["methods"]["successive_halving"]["total_budget"] == 12
    assert result["methods"]["equal_allocation"]["total_budget"] == 12
    assert result["methods"]["weighted_prior_ranking"]["total_budget"] == 12
    assert result["methods"]["random_selection"]["total_budget"] == 12
    assert result["methods"]["successive_halving"]["selected_candidate"] == "alpha"
    assert result["methods"]["equal_allocation"]["selected_candidate"] == "gamma"
    assert result["successive_halving_premature_elimination_warning"]["eliminated_candidates_that_outscore_finalist_at_full_budget"] == ["beta", "gamma"]


def test_output_is_deterministic(delayed_bloomer_profiles):
    priors = {"alpha": 0.9, "beta": 0.8, "gamma": 0.7, "delta": 0.1}
    first = compare_allocation_strategies(delayed_bloomer_profiles, priors, seed=19)
    second = compare_allocation_strategies(delayed_bloomer_profiles, priors, seed=19)
    assert first == second


@pytest.mark.parametrize(
    "profiles,priors",
    [
        ({"only": {1: 0.5}}, {"only": 0.5}),
        ({"a": {1: 0.5}, "b": {1: 0.4}}, {"a": 0.5, "b": 0.4}),
        ({"a": {1: 0.5, 2: 0.5}, "b": {1: 0.4, 2: 0.4}}, {"a": 0.5}),
    ],
)
def test_invalid_or_incomplete_inputs_are_rejected(profiles, priors):
    with pytest.raises(ValueError):
        compare_allocation_strategies(profiles, priors)


def test_invalid_scores_are_rejected():
    profiles = {
        "a": {1: 0.5, 2: 0.5, 3: 0.5, 4: 0.5, 12: 0.5},
        "b": {1: 0.4, 2: 0.4, 3: 0.4, 4: 0.4, 12: 1.5},
    }
    with pytest.raises(ValueError):
        compare_allocation_strategies(profiles, {"a": 0.5, "b": 0.4})
