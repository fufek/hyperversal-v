from hv5.grimoria_findings import ResearchFinding
from hv5.grimoria_relations import detect_relations


def _fixture(case, item):
    return ResearchFinding(
        finding_id=item["finding_id"],
        claim=item["claim"],
        finding_type="literature_claim",
        status="extracted",
        source_ids=tuple(item["source_ids"]),
        method=item["method"],
        scope_key=item.get("scope_key", case["scope_key"]),
        assertion_key=case["assertion_key"],
        polarity=item["polarity"],
    )


def test_controlled_benchmark_agreement_contradiction_scope_and_abstention():
    agreement = {
        "scope_key": "fixture:manuscript-pair-A",
        "assertion_key": "fixture:contains-motif-X",
        "items": [
            ("AGR-A", "positive", "catalogue_transcription"),
            ("AGR-B", "positive", "independent_image_review"),
        ],
    }
    # Keep the executable fixtures small and explicit; their claims are
    # synthetic test propositions, not historical assertions.
    cases = [
        ("agreement", "fixture:pair-A", "fixture:motif-X",
         [("AGR-A", "positive", "catalogue_transcription"), ("AGR-B", "positive", "independent_image_review")]),
        ("contradiction", "fixture:pair-B", "fixture:motif-Y",
         [("CON-A", "positive", "catalogue_transcription"), ("CON-B", "negative", "independent_image_review")]),
        ("scope_mismatch", "fixture:scope-A", "fixture:motif-Z",
         [("SCP-A", "positive", "catalogue_transcription"), ("SCP-B", "negative", "independent_image_review")]),
    ]
    for expected, scope, assertion, rows in cases:
        findings = [
            ResearchFinding(
                finding_id=fid,
                claim=f"Synthetic benchmark proposition for {fid}",
                finding_type="literature_claim",
                status="extracted",
                source_ids=(f"FIXTURE-SOURCE-{fid}",),
                method=method,
                scope_key=("fixture:scope-B" if fid == "SCP-B" else scope),
                assertion_key=assertion,
                polarity=polarity,
            )
            for fid, polarity, method in rows
        ]
        types = {relation.relation_type for relation in detect_relations(findings)}
        assert expected in types
        if expected == "scope_mismatch":
            assert "contradiction" not in types

    abstain = [
        ResearchFinding(
            finding_id=fid,
            claim="Same topic only; proposition not normalized",
            finding_type="catalogue_claim",
            status="extracted",
            source_ids=(f"FIXTURE-SOURCE-{fid}",),
            method="catalogue_review",
            scope_key="fixture:shared-topic-only",
            assertion_key=None,
            polarity="positive",
        )
        for fid in ("ABS-A", "ABS-B")
    ]
    assert detect_relations(abstain) == []


def test_same_assertion_and_scope_with_same_polarity_is_agreement_not_discovery():
    findings = [
        ResearchFinding(
            finding_id=fid, claim="Synthetic fixture claim", finding_type="literature_claim",
            status="extracted", source_ids=(f"S-{fid}",), method="review",
            scope_key="fixture:scope", assertion_key="fixture:assertion", polarity="positive",
        )
        for fid in ("A", "B")
    ]
    relations = detect_relations(findings)
    assert [item.relation_type for item in relations] == ["agreement"]
    assert "truth" not in relations[0].rationale.lower()
