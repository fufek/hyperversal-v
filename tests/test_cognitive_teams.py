import pytest

from hv5.research.cognitive_program import ResearchProgramError
from hv5.research.cognitive_teams import coordinate_research_teams

def assessment(team, domain, outcome="supports", lineage=None):
    lineage = lineage or f"lineage-{team}"
    return {
        "team_id": team,
        "independence_domain": domain,
        "claim_id": "claim-1",
        "outcome": outcome,
        "evidence": [{
            "evidence_id": f"evidence-{team}",
            "sha256": (team.encode().hex() * 64)[:64].ljust(64, "0"),
            "source_id": f"source-{team}",
            "lineage_id": lineage,
        }],
    }

def coordinate(items, verifier=lambda item: True):
    return coordinate_research_teams(
        program_id="program-1",
        task_id="task-1",
        assessments=items,
        evidence_verifier=verifier,
    )

def test_independent_domains_with_distinct_lineage_converge_without_claiming_truth():
    result = coordinate([
        assessment("team-a", "lab-a"),
        assessment("team-b", "lab-b"),
    ])
    assert result["overall_status"] == "CONVERGED_SUPPORT"
    assert result["claim_reports"][0]["independent_domain_count"] == 2
    assert result["governance"]["execution_authorized"] is False

def test_same_lineage_across_domains_is_not_independent_replication():
    result = coordinate([
        assessment("team-a", "lab-a", lineage="shared-paper"),
        assessment("team-b", "lab-b", lineage="shared-paper"),
    ])
    assert result["overall_status"] == "CORRELATED_EVIDENCE"
    assert result["claim_reports"][0]["lineage_overlaps"]

def test_divergence_is_reported_without_majority_vote():
    result = coordinate([
        assessment("team-a", "lab-a", "supports"),
        assessment("team-b", "lab-b", "contradicts"),
        assessment("team-c", "lab-c", "supports"),
    ])
    assert result["overall_status"] == "DIVERGENT"
    assert result["claim_reports"][0]["outcomes"] == ["contradicts", "supports"]
    assert "No majority vote" in result["resolution"]

def test_insufficient_domains_and_inconclusive_convergence():
    one = coordinate([assessment("team-a", "lab-a")])
    assert one["overall_status"] == "INSUFFICIENT_INDEPENDENT_DOMAINS"
    inconclusive = coordinate([
        assessment("team-a", "lab-a", "inconclusive"),
        assessment("team-b", "lab-b", "inconclusive"),
    ])
    assert inconclusive["overall_status"] == "CONVERGED_INCONCLUSIVE"

def test_rejected_assessment_does_not_contribute_to_result():
    result = coordinate(
        [assessment("team-a", "lab-a"), assessment("team-b", "lab-b")],
        verifier=lambda item: item["team_id"] == "team-a",
    )
    assert result["accepted_assessment_count"] == 1
    assert result["overall_status"] == "INSUFFICIENT_INDEPENDENT_DOMAINS"
    assert result["rejected_assessments"][0]["team_id"] == "team-b"

def test_verifier_exception_fails_closed():
    def broken(_item):
        raise RuntimeError("unavailable")
    result = coordinate([assessment("team-a", "lab-a")], verifier=broken)
    assert result["accepted_assessment_count"] == 0
    assert result["verifier_error_count"] == 1
    assert result["overall_status"] == "INSUFFICIENT_VERIFIED_ASSESSMENTS"

def test_rejects_duplicate_team_and_malformed_evidence():
    with pytest.raises(ResearchProgramError, match="duplicate team_id"):
        coordinate([assessment("team-a", "lab-a"), assessment("team-a", "lab-b")])
    bad = assessment("team-a", "lab-a")
    bad["evidence"][0]["sha256"] = "xyz"
    with pytest.raises(ResearchProgramError, match="SHA-256"):
        coordinate([bad])

def test_rejects_non_string_outcome_without_type_error():
    bad = assessment("team-a", "lab-a")
    bad["outcome"] = ["supports"]
    with pytest.raises(ResearchProgramError, match="unsupported outcome"):
        coordinate([bad])

def test_requires_host_verifier_and_minimum_two_domains():
    with pytest.raises(ResearchProgramError, match="host-owned"):
        coordinate_research_teams(
            program_id="p", task_id="t", assessments=[assessment("a", "x")],
            evidence_verifier=None,
        )
    with pytest.raises(ResearchProgramError, match=">= 2"):
        coordinate_research_teams(
            program_id="p", task_id="t", assessments=[assessment("a", "x")],
            evidence_verifier=lambda item: True, min_independent_domains=1,
        )
