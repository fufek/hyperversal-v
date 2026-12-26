import json

import pytest

from hv5.grimoria_findings import ResearchFinding
from hv5.grimoria_problem_generator import (
    candidates_to_json, generate_problem_candidates,
)


def finding(fid, polarity="positive", **overrides):
    values = dict(
        finding_id=fid, claim="Synthetic claim for unit testing only",
        finding_type="literature_claim", status="extracted",
        source_ids=(f"SRC-{fid}",), method="text_review", scope_key="scope-A",
        assertion_key="ASSERT-1", polarity=polarity,
        limitations=("Synthetic fixture; not research evidence.",),
        metadata={"synthetic_test_fixture": True},
    )
    values.update(overrides)
    return ResearchFinding(**values)


def test_contradiction_generates_traceable_candidate_not_discovery():
    a, b = finding("A"), finding("B", polarity="negative")
    candidates = generate_problem_candidates([a, b])
    assert len(candidates) == 1
    item = candidates[0]
    assert item.relation_type == "contradiction"
    assert item.finding_ids == ("A", "B")
    assert item.source_ids == ("SRC-A", "SRC-B")
    assert item.rule_id == "R-ASSERTION-POLARITY"
    assert item.novelty_status == "unassessed"
    assert item.epistemic_status == "candidate_not_discovery"
    assert item.falsification_criteria


def test_explicit_gap_in_single_finding_generates_candidate():
    a = finding("A", assertion_key=None, polarity="unknown",
                missing_evidence=("independent source verification",))
    item, = generate_problem_candidates([a])
    assert item.relation_type == "gap"
    assert item.source_ids == ("SRC-A",)


def test_no_explicit_relation_means_no_generated_candidate():
    a = finding("A", assertion_key=None, polarity="unknown")
    b = finding("B", assertion_key=None, polarity="unknown")
    assert generate_problem_candidates([a, b]) == []


def test_candidates_are_deterministic_and_keep_limitations():
    findings = [finding("A"), finding("B", polarity="negative")]
    first = candidates_to_json(generate_problem_candidates(findings))
    second = candidates_to_json(generate_problem_candidates(findings))
    assert first == second
    assert "Synthetic fixture" in first


def test_unknown_finding_reference_in_relation_is_rejected():
    from hv5.grimoria_relations import FindingRelation
    a = finding("A")
    relation = FindingRelation("R1", "contradiction", ("A", "MISSING"),
                               "RULE", "rationale", ("assertion_key",))
    with pytest.raises(ValueError, match="unknown findings"):
        generate_problem_candidates([a], [relation])
