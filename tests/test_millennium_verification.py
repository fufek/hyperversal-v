import pytest

from hv5.research.millennium.registry import TRACKS, get_track
from hv5.research.millennium.verification import (
    EvidenceStatus, ExperimentResult, Hypothesis, artifact_digest,
    cross_check, derive_hypothesis,
)


def result(method, family, outcome="supports"):
    return ExperimentResult(
        hypothesis_id="rh-test-001",
        method_id=method,
        method_family=family,
        outcome=outcome,
        artifact_sha256=artifact_digest(method.encode()),
        environment="python-test",
        parameters={"precision": 100},
    )


def test_registry_contains_six_open_tracks_and_solved_poincare():
    assert len(TRACKS) == 7
    assert sum(track.status == "open" for track in TRACKS) == 6
    assert get_track("poincare").status == "solved"


def test_single_method_is_only_candidate():
    check = cross_check([result("dpll-a", "dpll")])
    assert check.status is EvidenceStatus.CANDIDATE


def test_distinct_methods_agree_but_do_not_prove():
    check = cross_check([result("solver-a", "resolution"), result("solver-b", "cdcl")])
    assert check.status is EvidenceStatus.INDEPENDENTLY_REPRODUCED
    assert "not a proof" in check.note


def test_disagreement_is_preserved_as_contradiction():
    check = cross_check([result("method-a", "interval"), result("method-b", "floating", "rejects")])
    assert check.status is EvidenceStatus.CONTRADICTED
    assert len(check.outcomes) == 2


def test_same_family_does_not_count_as_independent():
    check = cross_check([result("run-1", "same-algorithm"), result("run-2", "same-algorithm")])
    assert check.status is EvidenceStatus.CANDIDATE


def test_mixed_hypotheses_rejected():
    with pytest.raises(ValueError):
        cross_check([result("a", "family-a"), ExperimentResult(
            "other-claim", "b", "family-b", "supports", artifact_digest(b"b"), "env", {})])


def test_hypothesis_lineage_is_append_only():
    root = Hypothesis("rh-main-001", "riemann", "A testable auxiliary conjecture")
    child = derive_hypothesis(root, "rh-main-002", "A refined auxiliary conjecture")
    assert child.parent_id == root.hypothesis_id
    assert child.version == 2
    assert root.version == 1


def test_bad_artifact_digest_rejected():
    with pytest.raises(ValueError):
        ExperimentResult("h", "m", "f", "yes", "not-a-hash", "env", {})
