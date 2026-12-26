import math

import pytest

from hv5.evolution.meta_project import ResearchProject, collaborate_projects


def roots():
    return (
        ResearchProject("A", "improve search", ("finding-a",), 1.0),
        ResearchProject("B", "verify search", ("finding-b",), 1.5),
    )


def test_two_projects_exchange_findings_and_create_third_project():
    left, right = roots()
    observed = {}

    def synthesize(left_packet, right_packet):
        observed["packets"] = (left_packet, right_packet)
        return ResearchProject(
            "C", "joint objective", ("combined-finding",), 0.0,
            parent_ids=("A", "B"),
        )

    result = collaborate_projects(left, right, synthesize, lambda project: 2.0)

    assert result.accepted
    assert result.candidate.project_id == "C"
    assert result.candidate.parent_ids == ("A", "B")
    assert result.left_packet.recipient_id == "B"
    assert result.right_packet.recipient_id == "A"
    assert observed["packets"][0].findings == ("finding-a",)
    assert observed["packets"][1].findings == ("finding-b",)
    assert result.candidate.score == 2.0


def test_candidate_is_not_accepted_without_improvement():
    left, right = roots()
    candidate = ResearchProject("C", "joint", ("x",), 0.0, ("A", "B"))
    result = collaborate_projects(left, right, lambda *_: candidate, lambda _: 1.5)
    assert not result.accepted
    assert result.baseline_score == 1.5


def test_rejected_candidate_can_be_improved_and_used_in_next_round():
    left, right = roots()
    first_candidate = ResearchProject("C", "joint", ("weak",), 0.0, ("A", "B"))
    rejected = collaborate_projects(
        left, right, lambda *_: first_candidate, lambda _: 1.4
    )
    assert not rejected.accepted

    stronger_candidate = ResearchProject(
        "C2", "refined joint", ("validated",), 0.0, ("A", "B")
    )
    accepted = collaborate_projects(
        left, right, lambda *_: stronger_candidate, lambda _: 2.25
    )
    assert accepted.accepted


@pytest.mark.parametrize("bad_score", [float("nan"), float("inf"), float("-inf"), True])
def test_validator_rejects_non_finite_or_boolean_scores(bad_score):
    left, right = roots()
    candidate = ResearchProject("C", "joint", ("x",), 0.0, ("A", "B"))
    with pytest.raises(ValueError, match="finite"):
        collaborate_projects(left, right, lambda *_: candidate, lambda _: bad_score)


def test_synthesizer_must_preserve_both_parent_ids_in_order():
    left, right = roots()
    malformed = ResearchProject("C", "joint", ("x",), 0.0, ("B", "A"))
    with pytest.raises(ValueError, match="parent_ids"):
        collaborate_projects(left, right, lambda *_: malformed, lambda _: 2.0)


def test_projects_cannot_collaborate_with_themselves():
    left, _ = roots()
    with pytest.raises(ValueError, match="distinct"):
        collaborate_projects(left, left, lambda *_: None, lambda _: 2.0)


def test_project_metadata_rejects_invalid_values():
    with pytest.raises(ValueError, match="project_id"):
        ResearchProject("", "objective", (), 0.0)
    with pytest.raises(ValueError, match="score"):
        ResearchProject("X", "objective", (), math.nan)
