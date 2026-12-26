"""Controlled synthetic benchmark; no fixture claim is historical evidence."""
from hv5.grimoria_findings import ResearchFinding
from hv5.grimoria_relations import detect_relations


def _finding(fid, polarity, method, assertion, scope):
    return ResearchFinding(
        finding_id=fid,
        claim=f"Synthetic benchmark proposition for {fid}",
        finding_type="literature_claim",
        status="extracted",
        source_ids=(f"FIXTURE-SOURCE-{fid}",),
        method=method,
        scope_key=scope,
        assertion_key=assertion,
        polarity=polarity,
    )


def test_controlled_benchmark_agreement_contradiction_scope_and_abstention():
    cases = [
        (
            "agreement",
            "fixture:pair-A",
            "fixture:motif-X",
            [
                _finding("AGR-A", "positive", "catalogue_transcription", "fixture:motif-X", "fixture:pair-A"),
                _finding("AGR-B", "positive", "independent_image_review", "fixture:motif-X", "fixture:pair-A"),
            ],
        ),
        (
            "contradiction",
            "fixture:pair-B",
            "fixture:motif-Y",
            [
                _finding("CON-A", "positive", "catalogue_transcription", "fixture:motif-Y", "fixture:pair-B"),
                _finding("CON-B", "negative", "independent_image_review", "fixture:motif-Y", "fixture:pair-B"),
            ],
        ),
        (
            "scope_mismatch",
            "fixture:scope-A",
            "fixture:motif-Z",
            [
                _finding("SCP-A", "positive", "catalogue_transcription", "fixture:motif-Z", "fixture:scope-A"),
                _finding("SCP-B", "negative", "independent_image_review", "fixture:motif-Z", "fixture:scope-B"),
            ],
        ),
    ]
    for expected, _scope, _assertion, findings in cases:
        types = {relation.relation_type for relation in detect_relations(findings)}
        assert expected in types
        if expected == "scope_mismatch":
            assert "contradiction" not in types

    abstain = [
        _finding("ABS-A", "positive", "catalogue_review", None, "fixture:shared-topic-only"),
        _finding("ABS-B", "positive", "visual_note", None, "fixture:shared-topic-only"),
    ]
    assert detect_relations(abstain) == []


def test_same_assertion_and_scope_with_same_polarity_is_agreement_not_discovery():
    relations = detect_relations([
        _finding("AGR-C", "positive", "review", "fixture:assertion", "fixture:scope"),
        _finding("AGR-D", "positive", "review", "fixture:assertion", "fixture:scope"),
    ])
    assert [item.relation_type for item in relations] == ["agreement"]
    assert "truth" not in relations[0].rationale.lower()
