import pytest

from hv5.grimoria_findings import ResearchFinding
from hv5.grimoria_bio_comparator import compare_expression_findings


def expression(fid, **changes):
    payload = {
        "target_id": "ENSG00000141510",
        "organism": "Homo sapiens",
        "sample_or_dataset_id": f"DATA-{fid}",
        "tissue": "liver",
        "assay": "RNA-seq",
        "condition": "drug_A_24h",
        "normalization": "DESeq2_size_factors",
        "reference_version": "GRCh38",
        "replicate_type": "biological",
        "replicate_count": 3,
        "controls": ["vehicle"],
        "effect_direction": "up",
    }
    payload.update(changes)
    return ResearchFinding(
        finding_id=fid, claim="Synthetic test fixture only", finding_type="experimental_result",
        status="extracted", source_ids=(f"SRC-{fid}",), method="RNA-seq",
        scope_key="synthetic:test", domain="molecular_biology",
        evidence_kind="experimental_observation", evidence_level="single_observation",
        domain_evidence=payload, metadata={"synthetic_test_fixture": True},
    )


def prediction():
    return ResearchFinding(
        finding_id="PRED", claim="Synthetic prediction fixture", finding_type="hypothesis",
        status="unreviewed", source_ids=("SRC-PRED",), method="ExamplePredictor",
        scope_key="synthetic:test", domain="molecular_biology",
        evidence_kind="computational_prediction", evidence_level="unassessed",
        domain_evidence={"target_id": "ENSG00000141510", "organism": "Homo sapiens",
                         "algorithm": "ExamplePredictor", "algorithm_version": "1.0",
                         "reference_version": "GRCh38"},
        metadata={"synthetic_test_fixture": True},
    )


def test_two_synthetic_results_same_gene_and_conditions_are_directionally_comparable():
    result = compare_expression_findings(expression("A"), expression("B"))
    assert result.relation == "agreement_candidate"
    assert result.comparable is True
    assert "not a truth" in " ".join(result.rationale)


def test_computational_prediction_is_not_compared_as_experimental_result():
    result = compare_expression_findings(expression("A"), prediction())
    assert result.relation == "prediction_vs_experiment"
    assert result.comparable is False


def test_same_gene_in_different_conditions_is_scope_mismatch():
    result = compare_expression_findings(expression("A"), expression("B", condition="hypoxia"))
    assert result.relation == "scope_mismatch"
    assert result.differing_fields == ("condition",)


def test_different_assays_are_not_pooled():
    result = compare_expression_findings(expression("A"), expression("B", assay="qPCR"))
    assert result.relation == "method_difference"
    assert result.comparable is False


def test_different_normalization_or_reference_abstains():
    result = compare_expression_findings(expression("A"), expression("B", normalization="TPM"))
    assert result.relation == "measurement_incompatibility"


def test_missing_tissue_causes_abstention():
    result = compare_expression_findings(expression("A"), expression("B", tissue=""))
    assert result.relation == "insufficient_context"
    assert "right.tissue" in result.differing_fields


def test_opposite_directions_are_only_a_contradiction_candidate():
    result = compare_expression_findings(expression("A"), expression("B", effect_direction="down"))
    assert result.relation == "contradiction_candidate"
    assert result.comparable is True


def test_synthetic_fixtures_are_test_only_and_not_registered_as_science():
    a = expression("A")
    b = expression("B")
    assert a.metadata["synthetic_test_fixture"] is True
    assert b.metadata["synthetic_test_fixture"] is True
    assert a.source_ids == ("SRC-A",) and b.source_ids == ("SRC-B",)
    # Test fixtures live only in this test module; no dataset/register ingestion occurs.
