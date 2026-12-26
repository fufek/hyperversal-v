import math

import pytest

from hv5.algorithms.tabu_search import tabu_search
from hv5.analysis.dataset import analyze_records
from hv5.problems.knapsack import Knapsack
from hv5.problems.maxcut import MaxCut


@pytest.mark.parametrize("records", [[None], [1], ["not-a-record"]])
def test_dataset_rejects_non_mapping_rows_with_clear_error(records):
    with pytest.raises(ValueError, match="mapping/object"):
        analyze_records(records)


@pytest.mark.parametrize("weight", [float("nan"), float("inf"), float("-inf")])
def test_maxcut_rejects_non_finite_edge_weights(weight):
    with pytest.raises(ValueError, match="finite"):
        MaxCut(vertex_count=2, edges=((0, 1, weight),))


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_knapsack_rejects_non_finite_values(value):
    with pytest.raises(ValueError, match="finite"):
        Knapsack(weights=(1,), values=(value,), capacity=1)


def test_tabu_search_fallback_rejects_non_finite_objective():
    calls = 0

    def objective(candidate):
        nonlocal calls
        calls += 1
        # Initial score, first neighbour, second-step tabu neighbour, then
        # the fallback evaluation of that same neighbour.
        return float("nan") if calls == 4 else 0.0

    with pytest.raises(ValueError, match="finite"):
        tabu_search(objective, dimension=1, iterations=2, tenure=5,
                    initial_candidate=(0,))
