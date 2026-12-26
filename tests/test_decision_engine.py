import hashlib
import json

import hashlib
import json

import pytest

from hv5.research.decision_engine import plan_next_research


def _report(tracks=("maxcut", "pvsnp")):
    experiments = {name: {"fixture": name, "records": [1, 2]} for name in tracks}
    digest = hashlib.sha256(
        json.dumps(experiments, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return {
        "study": "test study",
        "track": "all",
        "seed": 20261226,
        "experiments": experiments,
        "evidence_digest_sha256": digest,
        "dialectical_analyses": {
            name: {"observed_empirical_outcome": f"{name}_observed"}
            for name in tracks
        },
    }


def test_selects_independent_sat_verification_when_both_gaps_exist():
    plan = plan_next_research(_report())
    selected = plan["selected_candidate"]
    assert selected["id"] == "pvsnp_independent_solver_and_certificates"
    assert selected["falsification_conditions"]
    assert selected["method"]
    assert plan["source_experiment"]["evidence_digest_sha256"] == _report()["evidence_digest_sha256"]


def test_maxcut_only_report_selects_multiseed_study():
    plan = plan_next_research(_report(("maxcut",)))
    assert plan["selected_candidate"]["id"] == "maxcut_preregistered_multiseed"
    assert plan["alternatives"] == []


def test_pvsnp_only_report_selects_independent_verification():
    plan = plan_next_research(_report(("pvsnp",)))
    assert plan["selected_candidate"]["track"] == "pvsnp"


def test_decision_is_deterministic():
    report = _report()
    assert plan_next_research(report) == plan_next_research(report)


def test_invalid_or_unrecognized_evidence_is_rejected():
    with pytest.raises(ValueError, match="embedded experiments"):
        plan_next_research({})
    bad_digest = _report()
    bad_digest["evidence_digest_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="does not match"):
        plan_next_research(bad_digest)
    mismatched_tracks = _report()
    mismatched_tracks["dialectical_analyses"].pop("pvsnp")
    with pytest.raises(ValueError, match="tracks must match"):
        plan_next_research(mismatched_tracks)
    with pytest.raises(ValueError, match="no supported"):
        plan_next_research(_report(("unknown",)))


def test_proposal_cannot_execute_or_promote_itself():
    plan = plan_next_research(_report())
    assert plan["decision_type"] == "human_review_required_research_proposal"
    assert plan["governance"] == {
        "executes_experiment": False,
        "modifies_source_code": False,
        "opens_pull_request": False,
        "may_merge_or_deploy": False,
        "owner_approval_required": True,
    }



def test_decision_engine_accepts_real_bounded_dialectical_report():
    from hv5.research.dialectical_experiments import run_dialectical_experiments

    report = run_dialectical_experiments(
        track="all", seed=9, maxcut_vertices=5, maxcut_instances=1,
        annealing_iterations=8, tabu_iterations=4, min_pigeons=2, max_pigeons=3,
    )
    plan = plan_next_research(report)
    assert plan["selected_candidate"]["id"] == "pvsnp_independent_solver_and_certificates"
    assert plan["source_experiment"]["evidence_digest_sha256"] == report["evidence_digest_sha256"]



def test_decision_engine_accepts_real_bounded_dialectical_report():
    from hv5.research.dialectical_experiments import run_dialectical_experiments

    report = run_dialectical_experiments(
        track="all", seed=9, maxcut_vertices=5, maxcut_instances=1,
        annealing_iterations=8, tabu_iterations=4, min_pigeons=2, max_pigeons=3,
    )
    plan = plan_next_research(report)
    assert plan["selected_candidate"]["id"] == "pvsnp_independent_solver_and_certificates"
    assert plan["source_experiment"]["evidence_digest_sha256"] == report["evidence_digest_sha256"]
