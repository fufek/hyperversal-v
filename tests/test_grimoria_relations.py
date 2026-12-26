from hv5.grimoria_findings import ResearchFinding
from hv5.grimoria_relations import detect_relations


def finding(fid, **overrides):
    values = dict(
        finding_id=fid, claim=f"Claim {fid}", finding_type="literature_claim",
        status="extracted", source_ids=(f"S-{fid}",), method="catalogue_review",
        scope_key="folio:16v", assertion_key="copying", polarity="positive",
    )
    values.update(overrides)
    return ResearchFinding(**values)


def test_detects_agreement_from_explicit_keys_only():
    relations = detect_relations([finding("F2"), finding("F1")])
    assert [r.relation_type for r in relations] == ["agreement"]


def test_detects_contradiction_only_for_same_assertion_and_scope():
    relations = detect_relations([
        finding("F1"), finding("F2", polarity="negative")
    ])
    assert len(relations) == 1
    assert relations[0].relation_type == "contradiction"


def test_different_scope_is_not_called_contradiction():
    relations = detect_relations([
        finding("F1"), finding("F2", polarity="negative", scope_key="folio:17r")
    ])
    assert "contradiction" not in {r.relation_type for r in relations}
    assert "scope_mismatch" in {r.relation_type for r in relations}


def test_method_difference_is_reported_without_claiming_conflict():
    relations = detect_relations([
        finding("F1"), finding("F2", method="visual_inspection")
    ])
    assert "method_difference" in {r.relation_type for r in relations}
    assert "contradiction" not in {r.relation_type for r in relations}


def test_explicit_dependency_and_gap_are_preserved():
    relations = detect_relations([
        finding("F1"),
        finding("F2", depends_on=("F1",), missing_evidence=("original image",)),
    ])
    types = {r.relation_type for r in relations}
    assert {"dependency", "gap"} <= types


def test_output_is_deterministic_and_rejects_duplicate_ids():
    records = [finding("F1"), finding("F2", method="visual_inspection")]
    assert detect_relations(records) == detect_relations(reversed(records))
    try:
        detect_relations([finding("F1"), finding("F1", claim="duplicate")])
    except ValueError as exc:
        assert "unique" in str(exc)
    else:
        raise AssertionError("duplicate IDs should fail")
