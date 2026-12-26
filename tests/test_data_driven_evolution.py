import pytest

from hv5.evolution.data_driven import (
    DataDrivenConfig, EvidenceRecord, evolve_from_data,
)
from hv5.evolution.meta_project import ResearchProject


def setup_projects():
    return {
        "A": ResearchProject("A", "improve solver", ("fast",), 0.6),
        "B": ResearchProject("B", "verify solver", ("robust",), 0.7),
    }


def evidence():
    return (
        EvidenceRecord("ev-a", "A", "runtime measured", "baseline", 0.9, "sha-a"),
        EvidenceRecord("ev-b", "B", "counterexample found", "failure", 0.8, "sha-b"),
        EvidenceRecord("ev-low", "A", "weak signal", "uncertain", 0.2, "sha-c"),
    )


def test_data_drives_proposal_and_only_validated_improvement_is_retained():
    seen = []

    def proposer(left, right, records):
        seen.extend(record.evidence_id for record in records)
        return ResearchProject("C", "combined solver", ("fast", "robust"), 0.0, ("A", "B"))

    result = evolve_from_data(
        setup_projects(), evidence(), (("A", "B", "C"),), proposer,
        lambda candidate, records: 0.9,
    )
    assert result[0].accepted
    assert result[0].candidate.score == 0.9
    assert result[0].evidence_ids == ("ev-a", "ev-b")
    assert seen == ["ev-a", "ev-b"]


def test_rejected_candidate_is_recorded_but_not_retained():
    result = evolve_from_data(
        setup_projects(), evidence(), (("A", "B", "C"),),
        lambda l, r, records: ResearchProject("C", "child", ("x",), 0, ("A", "B")),
        lambda candidate, records: 0.7,
    )
    assert not result[0].accepted
    assert result[0].candidate is None
    assert result[0].reason == "did not beat parent baseline"


def test_generation_budget_and_duplicate_children_are_enforced():
    proposer = lambda l, r, records: ResearchProject("C", "child", ("x",), 0, ("A", "B"))
    validator = lambda candidate, records: 1.0
    with pytest.raises(ValueError, match="budget"):
        evolve_from_data(setup_projects(), evidence(),
                         (("A", "B", "C"), ("B", "A", "D")),
                         proposer, validator, config=DataDrivenConfig(max_children=1))
    with pytest.raises(ValueError, match="unique"):
        evolve_from_data(setup_projects(), evidence(),
                         (("A", "B", "C"), ("B", "A", "C")),
                         proposer, validator)


def test_invalid_or_weak_evidence_is_rejected_or_filtered():
    with pytest.raises(ValueError, match="confidence"):
        EvidenceRecord("bad", "A", "obs", "outcome", 1.1, "digest")
    received = []
    evolve_from_data(
        setup_projects(), evidence(), (("A", "B", "C"),),
        lambda l, r, records: (received.extend(records) or
            ResearchProject("C", "child", ("x",), 0, ("A", "B"))),
        lambda candidate, records: 0.8,
    )
    assert all(item.confidence >= 0.5 for item in received)


def test_candidate_must_preserve_exact_parent_lineage():
    with pytest.raises(ValueError, match="parent_ids"):
        evolve_from_data(
            setup_projects(), evidence(), (("A", "B", "C"),),
            lambda l, r, records: ResearchProject("C", "child", ("x",), 0, ("B", "A")),
            lambda candidate, records: 1.0,
        )
