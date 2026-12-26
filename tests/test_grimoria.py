import json

import pytest

from hv5.grimoria import GrimoriaConfig, solve_graph


def test_grimoria_decomposes_graph_and_solves_components_exactly():
    result = solve_graph(
        6,
        ((0, 1, 2.0), (1, 2, 3.0), (0, 2, 1.0), (3, 4, 4.0)),
    )
    assert result.connected_components == 3
    assert result.optimality == "proven_optimal"
    assert result.cut_weight == 9.0
    assert result.components[2]["isolated"] is True
    assert result.partition[5] == 0


def test_grimoria_uses_heuristics_above_exact_component_limit():
    result = solve_graph(
        4, ((0, 1, 1), (1, 2, 1), (2, 3, 1), (3, 0, 1)),
        config=GrimoriaConfig(exact_component_limit=2, annealing_iterations=30,
                              tabu_iterations=10, seed=7),
    )
    assert result.optimality == "heuristic_not_proven"
    assert result.components[0]["method"] in {"tabu_after_annealing", "simulated_annealing"}
    assert result.cut_weight == 4.0


def test_grimoria_rejects_duplicate_edges_and_nonfinite_weights():
    with pytest.raises(ValueError, match="duplicate"):
        solve_graph(2, ((0, 1, 1), (1, 0, 2)))
    with pytest.raises(ValueError, match="finite"):
        solve_graph(2, ((0, 1, float("inf")),))


def test_grimoria_rejects_bad_endpoints_and_config():
    with pytest.raises(ValueError, match="endpoints"):
        solve_graph(2, ((0, 2, 1),))
    with pytest.raises(ValueError):
        GrimoriaConfig(exact_component_limit=-1)


def test_cli_input_contract_is_documented_by_json_shape(tmp_path):
    source = tmp_path / "graph.json"
    target = tmp_path / "result.json"
    source.write_text(json.dumps({"vertex_count": 3, "edges": [[0, 1, 2], [1, 2, 3], [0, 2, 1]]}))
    from hv5.grimoria import main
    assert main([str(source), "--output", str(target)]) == 0
    report = json.loads(target.read_text())
    assert report["optimality"] == "proven_optimal"
    assert report["cut_weight"] == 5.0
