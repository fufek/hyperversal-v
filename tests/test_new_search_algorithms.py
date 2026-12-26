import json
import pytest

from hv5.algorithms.simulated_annealing import simulated_annealing
from hv5.algorithms.tabu_search import tabu_search
from hv5.problems.maxcut import MaxCut
from hv5.research.maxcut_study import run_study


def test_simulated_annealing_is_deterministic_and_returns_feasible_maxcut():
    problem = MaxCut(6, ((0, 1, 1.0), (1, 2, 2.0), (2, 3, 1.5), (3, 4, 1.0), (4, 5, 2.0), (0, 5, 1.0)))
    objective = lambda candidate: problem.evaluate(candidate).objective
    first = simulated_annealing(objective, dimension=6, iterations=250, seed=9)
    second = simulated_annealing(objective, dimension=6, iterations=250, seed=9)
    assert first == second
    assert problem.evaluate(first.best_candidate).feasible
    assert first.best_objective <= problem.exact_solve()[1].objective
    assert first.evaluations == 251


def test_tabu_search_is_deterministic_and_returns_feasible_maxcut():
    problem = MaxCut(6, ((0, 1, 1.0), (1, 2, 2.0), (2, 3, 1.5), (3, 4, 1.0), (4, 5, 2.0), (0, 5, 1.0)))
    objective = lambda candidate: problem.evaluate(candidate).objective
    first = tabu_search(objective, dimension=6, iterations=80, tenure=4, seed=17)
    second = tabu_search(objective, dimension=6, iterations=80, tenure=4, seed=17)
    assert first == second
    assert problem.evaluate(first.best_candidate).feasible
    assert first.best_objective <= problem.exact_solve()[1].objective
    assert first.evaluations >= 1 + 80 * 6


@pytest.mark.parametrize("kwargs", [
    {"dimension": 0}, {"dimension": 3, "iterations": 0},
    {"dimension": 3, "initial_temperature": 0},
])
def test_simulated_annealing_rejects_invalid_configuration(kwargs):
    with pytest.raises(ValueError):
        simulated_annealing(lambda candidate: 0.0, **kwargs)


@pytest.mark.parametrize("kwargs", [
    {"dimension": 0}, {"dimension": 3, "iterations": 0},
    {"dimension": 3, "tenure": 0},
])
def test_tabu_search_rejects_invalid_configuration(kwargs):
    with pytest.raises(ValueError):
        tabu_search(lambda candidate: 0.0, **kwargs)


def test_exact_reference_study_is_reproducible_and_reports_gaps():
    first = run_study(vertex_count=8, instances=2, seed=41, annealing_iterations=80, tabu_iterations=40)
    second = run_study(vertex_count=8, instances=2, seed=41, annealing_iterations=80, tabu_iterations=40)
    assert first == second
    assert len(first["records"]) == 2
    for row in first["records"]:
        for algorithm in row["algorithms"].values():
            assert algorithm["absolute_gap"] >= 0
            assert algorithm["relative_gap"] >= 0
