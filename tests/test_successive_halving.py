import pytest

from hv5.research.successive_halving import successive_halving


def test_successive_halving_promotes_top_candidates_across_rungs():
    result = successive_halving(
        [
            {"alpha": 0.9, "beta": 0.8, "gamma": 0.2, "delta": 0.1},
            {"alpha": 0.7, "beta": 0.95},
            {"beta": 0.85},
        ],
        [10, 30, 90],
        eta=2,
    )
    assert result["rounds"][0]["promoted"] == ["alpha", "beta"]
    assert result["rounds"][0]["eliminated"] == ["gamma", "delta"]
    assert result["rounds"][1]["promoted"] == ["beta"]
    assert result["selected_candidate"] == "beta"
    assert result["finalists"] == ["beta"]


def test_ties_are_deterministic_by_candidate_identifier():
    result = successive_halving(
        [{"zeta": 0.5, "alpha": 0.5, "beta": 0.1}, {"alpha": 0.6, "zeta": 0.6}],
        [1, 2],
    )
    assert result["rounds"][0]["promoted"] == ["alpha", "zeta"]
    assert result["selected_candidate"] == "alpha"


@pytest.mark.parametrize(
    "scores,budgets,kwargs",
    [
        ([{"a": 0.5}], [1], {}),
        ([{"a": 0.5, "b": 0.2}], [2, 1], {}),
        ([{"a": 0.5, "b": 0.2}, {"a": 0.6}], [1, 2], {"eta": 1}),
        ([{"a": 0.5, "b": 0.2}, {"a": 1.2}], [1, 2], {}),
        ([{"a": 0.5, "b": 0.2}, {"b": 0.6}], [1, 2], {}),
        ([{"a": True, "b": 0.2}, {"a": 0.6}], [1, 2], {}),
    ],
)
def test_invalid_inputs_are_rejected(scores, budgets, kwargs):
    with pytest.raises(ValueError):
        successive_halving(scores, budgets, **kwargs)


def test_eta_rounding_keeps_at_least_one_candidate():
    result = successive_halving(
        [{"a": 0.9, "b": 0.8, "c": 0.7}, {"a": 0.5}],
        [5, 20],
        eta=3,
    )
    assert result["rounds"][0]["promoted"] == ["a"]
    assert result["selected_candidate"] == "a"
