import json

import pytest

from hv5.research.dialectical_experiments import run_dialectical_experiments


def test_maxcut_dialectical_track_records_both_hypotheses_and_outcome():
    report = run_dialectical_experiments(
        track="maxcut", seed=17, maxcut_vertices=6, maxcut_instances=2,
        annealing_iterations=20, tabu_iterations=10,
    )
    analysis = report["dialectical_analyses"]["maxcut"]
    case = analysis["dialectical_case"]
    assert {row["side"] for row in case["thesis_antithesis"]} == {"thesis", "antithesis"}
    assert analysis["observed_empirical_outcome"] in {
        "simulated_annealing_lower_mean_gap", "tabu_search_lower_mean_gap", "equal_mean_gap"
    }
    assert len(report["evidence_digest_sha256"]) == 64
    assert "universal algorithm superiority" in analysis["interpretation"]


def test_pvsnp_dialectical_track_keeps_finite_scope_explicit():
    report = run_dialectical_experiments(track="pvsnp", min_pigeons=2, max_pigeons=4)
    analysis = report["dialectical_analyses"]["pvsnp"]
    assert analysis["instances_tested"] == 3
    assert analysis["all_expectations_matched"] is True
    assert "not evidence of P != NP" in analysis["interpretation"]
    assert {row["side"] for row in analysis["dialectical_case"]["thesis_antithesis"]} == {"thesis", "antithesis"}


def test_unknown_track_is_rejected():
    with pytest.raises(ValueError, match="track"):
        run_dialectical_experiments(track="everything")


def test_combined_track_runs_both_lines():
    report = run_dialectical_experiments(
        track="all", maxcut_vertices=5, maxcut_instances=1,
        annealing_iterations=10, tabu_iterations=5, min_pigeons=2, max_pigeons=3,
    )
    assert set(report["experiments"]) == {"maxcut", "pvsnp"}
    assert set(report["dialectical_analyses"]) == {"maxcut", "pvsnp"}
