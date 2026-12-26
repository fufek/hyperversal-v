import pytest

from hv5.grimoria_corpus import (
    ManuscriptCorpus,
    parse_approximate_date,
    store_corpus_comparison,
)
from hv5.grimoria_manuscript_comparison import SymbolWitness
from hv5.grimoria_historical_symbol_adapter import ingest_symbol_witness
from hv5.symbolic_data import SymbolicDataGraph


def witness(wid, mid, source, label, form, date):
    return SymbolWitness(
        witness_id=wid,
        manuscript_id=mid,
        symbol_label=label,
        observed_form=form,
        interpretation="recorded correspondence in the passage",
        passage_reference="folio 2r",
        source_id=source,
        language="Latin",
        tradition="alchemical",
        approximate_date=date,
        cultural_context="planetary and material symbolism",
    )


def sample_corpus():
    corpus = ManuscriptCorpus()
    corpus.add_witness(witness("a1", "ms-a", "src-a", "lunar mark", "☽ with three dots", "15th c."))
    corpus.add_witness(witness("a2", "ms-a", "src-a", "solar mark", "☉", "15th c."))
    corpus.add_witness(witness("b1", "ms-b", "src-b", "lunar mark", "☽ with three dots", "late 16th c."))
    corpus.add_witness(witness("b2", "ms-b", "src-b", "mercurial mark", "☿", "late 16th c."))
    return corpus


def test_parse_explicit_year_range_and_century_without_inventing_dates():
    assert parse_approximate_date("1450-1475").earliest_year == 1450
    century = parse_approximate_date("17th c.")
    assert (century.earliest_year, century.latest_year) == (1601, 1700)
    late = parse_approximate_date("late 16th century")
    assert (late.earliest_year, late.latest_year) == (1551, 1600)
    assert parse_approximate_date("circa 1450").status == "unparsed"
    assert parse_approximate_date("date unknown").status == "unparsed"


def test_timeline_orders_only_parseable_metadata_and_preserves_conflicts():
    corpus = sample_corpus()
    corpus.add_witness(witness("c1", "ms-c", "src-c", "unknown mark", "unclear form", "unknown"))
    timeline = corpus.timeline()
    assert [item.manuscript_id for item in timeline] == ["ms-a", "ms-b", "ms-c"]
    assert timeline[0].date_status == "parsed"
    assert timeline[-1].date_status == "unparsed"

    conflict = ManuscriptCorpus()
    conflict.add_witness(witness("x1", "ms-x", "src-x", "mark", "x", "15th c."))
    conflict.add_witness(witness("x2", "ms-x", "src-x", "mark", "x", "17th c."))
    entry = conflict.timeline()[0]
    assert entry.date_status == "conflicting_metadata"
    assert entry.earliest_year is None


def test_corpus_comparison_produces_retrieval_candidates_not_semantic_verdicts():
    comparison = sample_corpus().compare_manuscripts("ms-a", "ms-b")
    assert comparison.left_witness_count == 2
    assert comparison.right_witness_count == 2
    assert comparison.left_witness_ids == ("a1", "a2")
    assert comparison.right_witness_ids == ("b1", "b2")
    assert comparison.candidate_matches[0].exact_form_match is True
    assert comparison.candidate_matches[0].review_status == "requires_human_review"
    assert comparison.chronology_relation == "left_before_right"
    assert "not influence" in comparison.chronology_note


def test_unparseable_and_overlapping_dates_do_not_create_order():
    corpus = ManuscriptCorpus()
    corpus.add_witness(witness("a", "a", "sa", "same mark", "circle", "c. 1450"))
    corpus.add_witness(witness("b", "b", "sb", "same mark", "circle", "1450-1475"))
    assert corpus.compare_manuscripts("a", "b").chronology_relation == "unknown"

    overlapping = ManuscriptCorpus()
    overlapping.add_witness(witness("a", "a", "sa", "same mark", "circle", "15th c."))
    overlapping.add_witness(witness("b", "b", "sb", "same mark", "circle", "1450-1550"))
    assert overlapping.compare_manuscripts("a", "b").chronology_relation == "date_ranges_overlap"


def test_comparison_is_bounded_and_deterministic():
    corpus = ManuscriptCorpus()
    for i in range(5):
        corpus.add_witness(witness(f"w{i}", f"ms{i}", f"src{i}", "shared label", f"glyph {i}", "16th c."))
    assert len(corpus.compare_all(max_manuscript_pairs=3)) == 3
    assert corpus.compare_all(max_manuscript_pairs=3) == corpus.compare_all(max_manuscript_pairs=3)
    assert len(corpus.compare_manuscripts("ms0", "ms1", max_candidate_matches=1).candidate_matches) == 1


def test_comparison_rejects_self_unknown_and_invalid_bounds():
    corpus = sample_corpus()
    with pytest.raises(ValueError, match="itself"):
        corpus.compare_manuscripts("ms-a", "ms-a")
    with pytest.raises(ValueError, match="both manuscript"):
        corpus.compare_manuscripts("ms-a", "missing")
    with pytest.raises(ValueError, match="positive"):
        corpus.compare_all(max_manuscript_pairs=0)
    with pytest.raises(ValueError, match="positive"):
        corpus.compare_manuscripts("ms-a", "ms-b", max_candidate_matches=0)


def test_corpus_comparison_is_stored_with_all_input_witnesses_and_sources():
    corpus = sample_corpus()
    comparison = corpus.compare_manuscripts("ms-a", "ms-b")
    graph = SymbolicDataGraph()
    for item in corpus.witnesses.values():
        ingest_symbol_witness(graph, item, experiment_id="corpus-test")
    stored = store_corpus_comparison(graph, comparison, experiment_id="corpus-test")
    assert stored.symbol == "△"
    assert stored.source_ids == ("src-a", "src-b")
    assert len(stored.payload["left_witness_ids"]) == 2
    assert len(graph.export()["relations"]) == 8


def test_no_match_comparison_still_preserves_all_source_witnesses():
    corpus = ManuscriptCorpus()
    corpus.add_witness(witness("a", "ms-a", "src-a", "solar", "sun disk", "15th c."))
    corpus.add_witness(witness("b", "ms-b", "src-b", "herbal", "leaf", "16th c."))
    comparison = corpus.compare_manuscripts("ms-a", "ms-b")
    assert comparison.candidate_matches == ()
    graph = SymbolicDataGraph()
    for item in corpus.witnesses.values():
        ingest_symbol_witness(graph, item, experiment_id="corpus-test")
    stored = store_corpus_comparison(graph, comparison, experiment_id="corpus-test")
    assert stored.source_ids == ("src-a", "src-b")
    assert len(stored.payload["left_witness_ids"]) == 1


def test_storage_requires_all_witness_records_and_rejects_duplicates():
    corpus = sample_corpus()
    comparison = corpus.compare_manuscripts("ms-a", "ms-b")
    graph = SymbolicDataGraph()
    with pytest.raises(ValueError, match="ingested first"):
        store_corpus_comparison(graph, comparison, experiment_id="corpus-test")
    for item in corpus.witnesses.values():
        ingest_symbol_witness(graph, item, experiment_id="corpus-test")
    store_corpus_comparison(graph, comparison, experiment_id="corpus-test")
    with pytest.raises(ValueError, match="duplicate"):
        store_corpus_comparison(graph, comparison, experiment_id="corpus-test")


def test_export_contains_timeline_and_epistemic_limitations():
    exported = sample_corpus().export()
    assert exported["schema"] == "grimoria.manuscript-corpus.v1"
    assert len(exported["timeline"]) == 2
    assert any("not semantic equivalence" in item for item in exported["limitations"])
