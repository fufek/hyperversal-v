import pytest

from hv5.grimoria_findings import ResearchFinding, ResearchSource, finding_to_json


def sample_finding(**overrides):
    values = dict(
        finding_id="F1", claim="A documented claim", finding_type="literature_claim",
        status="extracted", source_ids=("S1",), method="textual_review",
        scope_key="folio:16v", assertion_key="copying", polarity="positive",
    )
    values.update(overrides)
    return ResearchFinding(**values)


def test_finding_requires_provenance():
    with pytest.raises(ValueError, match="at least one source"):
        sample_finding(source_ids=()).validate()


def test_assertion_key_requires_explicit_polarity():
    with pytest.raises(ValueError, match="explicit polarity"):
        sample_finding(polarity="unknown").validate()


def test_finding_json_is_stable_and_keeps_limitations():
    finding = sample_finding(limitations=("Direction is not established.",))
    first = finding_to_json(finding)
    assert first == finding_to_json(finding)
    assert "Direction is not established." in first


def test_source_keeps_external_discovery_separate_from_verification():
    source = ResearchSource(
        source_id="S-NEW", title="New article", source_type="article",
        locator="https://example.org/article", channel="external_discovery",
        status="discovered", discovered_at="2026-12-26T00:00:00Z",
    )
    source.validate()
    assert source.status == "discovered"


def test_invalid_sha256_is_rejected():
    source = ResearchSource(
        source_id="S", title="T", source_type="article", locator="https://example.org",
        channel="external_discovery", status="discovered", discovered_at="now",
        content_sha256="not-a-hash",
    )
    with pytest.raises(ValueError, match="SHA-256"):
        source.validate()


def test_legacy_finding_defaults_to_backward_compatible_general_domain():
    finding = sample_finding(assertion_key=None)
    finding.validate()
    assert finding.domain == "general"
    assert finding.evidence_kind == "source_claim"
    assert finding.evidence_level == "unassessed"


def test_molecular_experimental_expression_finding_requires_sample_context():
    finding = sample_finding(
        assertion_key=None,
        finding_type="experimental_result",
        domain="molecular_biology",
        evidence_kind="experimental_observation",
        evidence_level="single_observation",
        domain_evidence={
            "target_id": "ENSG00000141510",
            "organism": "Homo sapiens",
            "sample_or_dataset_id": "GSE-EXAMPLE-001",
            "assay": "RNA-seq",
            "condition": "treated",
            "replicate_type": "biological",
            "replicate_count": 3,
            "controls": ["untreated_control"],
            "effect_direction": "up",
            "normalization": "TPM",
            "reference_version": "GRCh38",
        },
    )
    finding.validate()


def test_molecular_prediction_is_not_experimental_observation():
    finding = sample_finding(
        assertion_key=None,
        domain="molecular_biology",
        evidence_kind="computational_prediction",
        domain_evidence={
            "target_id": "ENSG00000141510",
            "organism": "Homo sapiens",
            "algorithm": "ExamplePredictor",
            "algorithm_version": "1.0",
            "reference_version": "GRCh38",
        },
    )
    finding.validate()
    assert finding.evidence_kind == "computational_prediction"


def test_molecular_negative_result_requires_detection_limit():
    finding = sample_finding(
        assertion_key=None,
        domain="molecular_biology",
        evidence_kind="negative_result",
        domain_evidence={
            "target_id": "ENSG00000141510",
            "organism": "Homo sapiens",
            "sample_or_dataset_id": "SAMPLE-NEG-1",
            "assay": "qPCR",
            "condition": "baseline",
            "replicate_type": "biological",
            "replicate_count": 3,
            "controls": ["positive_control"],
        },
    )
    with pytest.raises(ValueError, match="detection_limit"):
        finding.validate()


def test_manuscript_observation_requires_witness_and_locator():
    finding = sample_finding(
        assertion_key=None,
        domain="manuscript_studies",
        evidence_kind="human_observation",
        domain_evidence={"witness_id": "Harley-MS-2407", "locator": "f.16v", "feature_type": "composition"},
    )
    finding.validate()
