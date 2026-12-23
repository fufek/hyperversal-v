from hv5.problems.knapsack import Knapsack
from hv5.problems.maxcut import MaxCut


def test_maxcut_exact_solver():
    problem = MaxCut(3, ((0, 1, 1.0), (1, 2, 2.0), (0, 2, 1.5)))
    candidate, result = problem.exact_solve()
    assert len(candidate) == 3
    assert result.feasible
    assert result.objective == 3.5


def test_knapsack_exact_solver():
    problem = Knapsack((2, 3, 4), (3.0, 4.0, 5.0), 5)
    candidate, result = problem.exact_solve()
    assert candidate in ((1, 1, 0), (0, 0, 1))
    assert result.feasible
    assert result.objective == 7.0


def test_knapsack_rejects_over_capacity():
    result = Knapsack((5,), (10.0,), 2).evaluate((1,))
    assert not result.feasible


def test_maxcut_rejects_invalid_candidate():
    result = MaxCut(2, ((0, 1, 1.0),)).evaluate((0,))
    assert not result.feasible
