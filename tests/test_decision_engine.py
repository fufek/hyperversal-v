import pytest

from hv5.research.decision_engine import plan_next_research


def _report(tracks=("maxcut", "pvsnp")):
    return {
        "study": "test study",
        "track": "all",
        "seed": 20261226,
        "evidence_digest_sha256": "a" * 64,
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
    assert plan["source_experiment"]["evidence_digest_sha256"] == "a" * 64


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
    with pytest.raises(ValueError, match="dialectical_analyses"):
        plan_next_research({})
    with pytest.raises(ValueError, match="digest"):
        plan_next_research({
            "evidence_digest_sha256": "bad",
            "dialectical_analyses": {"maxcut": {}},
        })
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
