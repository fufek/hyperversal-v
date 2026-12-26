import pytest

from hv5.grimoria_manuscript_comparison import (
    CuratedInterpretation,
    ManuscriptComparisonSet,
    SymbolWitness,
    curate_comparison,
)
from hv5.grimoria_historical_symbol_adapter import (
    add_comparison_candidate,
    ingest_symbol_witness,
    record_curated_interpretation,
)
from hv5.symbolic_data import SymbolicDataGraph


def witness(witness_id, manuscript_id, source_id, observed_form, interpretation):
    return SymbolWitness(
        witness_id=witness_id,
        manuscript_id=manuscript_id,
        symbol_label="lunar mark",
        observed_form=observed_form,
        interpretation=interpretation,
        passage_reference="folio 4r",
        source_id=source_id,
        language="Latin",
        tradition="alchemical",
        approximate_date="17th c.",
        cultural_context="planetary correspondences and ritual symbolism",
    )


def test_historical_glyph_is_preserved_separately_from_envelope_symbol():
    graph = SymbolicDataGraph()
    record = ingest_symbol_witness(
        graph, witness("w1", "m1", "src1", "☽ with three dots", "lunar correspondence"),
        experiment_id="grimoria-symbol-test",
    )
    data = record.to_dict()
    assert data["symbol"] == "◉"
    assert data["payload"]["historical_glyph"] == "☽ with three dots"
    assert data["payload"]["envelope_role_symbol"] == "◉"
    assert data["symbol"] != data["payload"]["historical_glyph"]


def test_source_node_and_provenance_relation_are_created():
    graph = SymbolicDataGraph()
    ingest_symbol_witness(
        graph, witness("w1", "m1", "src1", "☿", "mercurial symbol"),
        experiment_id="exp",
    )
    exported = graph.export()
    assert "historical-source:src1" in {r["record_id"] for r in exported["records"]}
    assert exported["relations"][0]["relation"] == "derived_from"


def test_comparison_is_stored_as_hypothesis_not_fact():
    graph = SymbolicDataGraph()
    a = witness("w1", "m1", "src1", "☽", "lunar correspondence")
    b = witness("w2", "m2", "src2", "☽", "lunar correspondence")
    ingest_symbol_witness(graph, a, experiment_id="exp")
    ingest_symbol_witness(graph, b, experiment_id="exp")
    comparison_set = ManuscriptComparisonSet()
    comparison_set.add_witness(a)
    comparison_set.add_witness(b)
    comparison = comparison_set.compare("w1", "w2")
    candidate = add_comparison_candidate(graph, comparison, experiment_id="exp")
    assert candidate.symbol == "△"
    assert candidate.epistemic_status == "candidate_comparison_not_semantic_verdict"
    assert candidate.payload["review_status"] == "requires_human_review"


def test_curated_interpretation_requires_existing_candidate_and_linked_sources():
    graph = SymbolicDataGraph()
    a = witness("w1", "m1", "src1", "☽", "lunar correspondence")
    b = witness("w2", "m2", "src2", "☽", "lunar correspondence")
    ingest_symbol_witness(graph, a, experiment_id="exp")
    ingest_symbol_witness(graph, b, experiment_id="exp")
    comparison_set = ManuscriptComparisonSet()
    comparison_set.add_witness(a)
    comparison_set.add_witness(b)
    comparison = comparison_set.compare("w1", "w2")
    curated = curate_comparison(
        comparison, decision="related_meaning", rationale="The passages share a contextual motif.",
        supporting_source_ids=("src1",), counterexamples=("Different ritual function in witness two.",),
    )
    with pytest.raises(ValueError, match="candidate"):
        record_curated_interpretation(graph, curated, experiment_id="exp")
    add_comparison_candidate(graph, comparison, experiment_id="exp")
    result = record_curated_interpretation(graph, curated, experiment_id="exp")
    assert result.symbol == "⚖"
    assert result.payload["decision"] == "related_meaning"
    assert result.source_ids == ("src1",)


def test_curator_cannot_attach_unrelated_source_id():
    graph = SymbolicDataGraph()
    a = witness("w1", "m1", "src1", "☽", "lunar correspondence")
    b = witness("w2", "m2", "src2", "☽", "lunar correspondence")
    ingest_symbol_witness(graph, a, experiment_id="exp")
    ingest_symbol_witness(graph, b, experiment_id="exp")
    comparisons = ManuscriptComparisonSet()
    comparisons.add_witness(a)
    comparisons.add_witness(b)
    comparison = comparisons.compare("w1", "w2")
    add_comparison_candidate(graph, comparison, experiment_id="exp")
    curated = CuratedInterpretation(
        comparison, "related_meaning", "curated review", ("external-source",), ()
    )
    with pytest.raises(ValueError, match="supporting sources"):
        record_curated_interpretation(graph, curated, experiment_id="exp")


def test_duplicate_witness_and_missing_comparison_inputs_rejected():
    graph = SymbolicDataGraph()
    a = witness("w1", "m1", "src1", "☽", "lunar correspondence")
    from hv5.grimoria_manuscript_comparison import WitnessComparison
    missing = WitnessComparison(
        "w1", "w2", 0.0, 0.0, 0.0, False, False, ("no_simple_overlap_signal",)
    )
    with pytest.raises(ValueError, match="both witness"):
        add_comparison_candidate(graph, missing, experiment_id="exp")
    ingest_symbol_witness(graph, a, experiment_id="exp")
    with pytest.raises(ValueError, match="duplicate"):
        ingest_symbol_witness(graph, a, experiment_id="exp")
