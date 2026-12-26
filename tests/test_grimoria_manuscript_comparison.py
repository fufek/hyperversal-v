import pytest

from hv5.grimoria_manuscript_comparison import (
    ManuscriptComparisonSet, SymbolWitness, curate_comparison,
)


def witness(witness_id, manuscript_id, **overrides):
    values = dict(
        witness_id=witness_id,
        manuscript_id=manuscript_id,
        symbol_label="solar wheel",
        observed_form="circular mark with four spokes",
        interpretation="renewal seasonal cycle and authority",
        passage_reference="folio 3r",
        source_id=f"source-{manuscript_id}",
        language="Latin",
        tradition="medieval European",
        approximate_date="15th century",
        cultural_context="calendar agriculture royal authority",
    )
    values.update(overrides)
    return SymbolWitness(**values)


def test_comparison_reports_separate_transparent_signals_not_semantic_verdict():
    items = ManuscriptComparisonSet()
    items.add_witness(witness("w1", "m1"))
    items.add_witness(witness("w2", "m2", language="Greek",
                              tradition="Byzantine", interpretation="renewal seasonal cycle"))
    result = items.compare("w1", "w2")
    assert result.label_similarity == 1.0
    assert result.interpretation_overlap > 0
    assert result.shared_tradition is False
    assert result.review_status == "requires_human_review"
    assert "different_languages" in result.signals


def test_same_manuscript_and_self_comparisons_are_not_cross_witnesses():
    items = ManuscriptComparisonSet()
    items.add_witness(witness("w1", "m1"))
    items.add_witness(witness("w2", "m1"))
    with pytest.raises(ValueError, match="itself"):
        items.compare("w1", "w1")
    with pytest.raises(ValueError, match="distinct manuscripts"):
        items.compare("w1", "w2")


def test_unknown_metadata_must_be_explicit_and_duplicate_ids_rejected():
    items = ManuscriptComparisonSet()
    with pytest.raises(ValueError, match="all witness fields"):
        items.add_witness(witness("w1", "m1", approximate_date=""))
    items.add_witness(witness("w1", "m1"))
    with pytest.raises(ValueError, match="duplicate"):
        items.add_witness(witness("w1", "m2"))


def test_compare_all_skips_same_manuscript_and_is_bounded():
    items = ManuscriptComparisonSet()
    items.add_witness(witness("a", "m1"))
    items.add_witness(witness("b", "m1"))
    items.add_witness(witness("c", "m2"))
    items.add_witness(witness("d", "m3"))
    assert len(items.compare_all(max_pairs=1)) == 1


def test_human_curator_can_record_semantic_shift_with_counterevidence():
    items = ManuscriptComparisonSet()
    items.add_witness(witness("w1", "m1"))
    items.add_witness(witness("w2", "m2", interpretation="mourning death passage"))
    comparison = items.compare("w1", "w2")
    curated = curate_comparison(
        comparison, decision="different_meaning",
        rationale="The surrounding passages place the motif in different rites.",
        supporting_source_ids=("source-m1", "source-m2"),
        counterexamples=("A later commentary may reuse the earlier meaning.",),
    )
    assert curated.decision == "different_meaning"
    assert len(curated.supporting_source_ids) == 2


def test_same_meaning_requires_counterexample_review_and_rationale():
    items = ManuscriptComparisonSet()
    items.add_witness(witness("w1", "m1"))
    items.add_witness(witness("w2", "m2"))
    comparison = items.compare("w1", "w2")
    with pytest.raises(ValueError, match="counterexample"):
        curate_comparison(comparison, decision="same_meaning", rationale="Looks alike.",
                          supporting_source_ids=("source-m1",))
    with pytest.raises(ValueError, match="rationale"):
        curate_comparison(comparison, decision="undetermined", rationale=" ",
                          supporting_source_ids=("source-m1",))


def test_export_discloses_limits():
    items = ManuscriptComparisonSet()
    items.add_witness(witness("w1", "m1"))
    items.add_witness(witness("w2", "m2"))
    report = items.export()
    assert report["kind"] == "grimoria-manuscript-comparisons"
    assert "Lexical overlap is not semantic equivalence." in report["limitations"]
