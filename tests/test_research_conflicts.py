import pytest

from hv5.architecture.akashic_chronicle import ResearchRecord, encode_record
from hv5.architecture.research_conflicts import find_conflicts


def record(claim):
    return encode_record(ResearchRecord("Study", claim, "hypothesis",
                                        ("https://example.org/paper",), ()))


def test_flags_opposite_negation_as_review_candidate():
    a, b = record("Treatment improves recovery in patients"), record("Treatment does not improve recovery in patients")
    result = find_conflicts((a, b), min_similarity=0.3)
    assert len(result) == 1
    assert "review" in result[0].reason


def test_no_candidate_for_same_polarity_or_unrelated_claims():
    a, b = record("Treatment improves recovery in patients"), record("Treatment improves recovery in patients")
    c = record("Astronomy studies distant galaxies")
    assert find_conflicts((a, b)) == ()
    assert find_conflicts((a, c)) == ()


def test_rejects_tampered_record_and_bad_threshold():
    digest, payload = record("A finding")
    with pytest.raises(ValueError):
        find_conflicts(((digest, payload + b"x"),))
    with pytest.raises(ValueError):
        find_conflicts((), min_similarity=2)
