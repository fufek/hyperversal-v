import pytest

from hv5.grimoria_symbols import (
    IdeaAssessment, SymbolNode, SymbolRelation, SymbolicGraph,
    assess_symbolic_idea, generate_symbolic_ideas,
)


def sample_graph():
    graph = SymbolicGraph()
    for symbol_id, label in (("sun", "Sun"), ("gold", "Gold"), ("crown", "Crown")):
        graph.add_symbol(SymbolNode(symbol_id, label, "test tradition", f"src-{symbol_id}",
                                    "reviewed context"))
    graph.add_relation(SymbolRelation("r1", "sun", "gold", "associated_with",
                                      "manuscript-a", "folio 2r", 0.9, "explicit gloss"))
    graph.add_relation(SymbolRelation("r2", "gold", "crown", "used_in",
                                      "manuscript-b", "folio 8v", 0.8, "catalogued motif"))
    return graph


def test_composes_two_documented_edges_with_full_provenance():
    ideas = generate_symbolic_ideas(sample_graph())
    assert len(ideas) == 1
    idea = ideas[0]
    assert idea.derivation_relation_ids == ("r1", "r2")
    assert idea.source_ids == ("manuscript-a", "manuscript-b")
    assert idea.status == "proposed"
    assert "not a historical attestation" in idea.hypothesis


def test_does_not_infer_when_edge_is_below_confidence_threshold():
    graph = sample_graph()
    ideas = generate_symbolic_ideas(graph, minimum_confidence=0.85)
    assert ideas == ()


def test_does_not_duplicate_existing_direct_relation_or_cycles():
    graph = sample_graph()
    graph.add_relation(SymbolRelation("r3", "sun", "crown", "depicts",
                                      "manuscript-c", "folio 1", 1.0, "direct depiction"))
    assert generate_symbolic_ideas(graph) == ()


def test_generation_is_bounded_and_deterministic():
    graph = sample_graph()
    assert generate_symbolic_ideas(graph, max_ideas=1) == generate_symbolic_ideas(graph, max_ideas=1)


def test_invalid_confidence_and_unknown_endpoints_are_rejected():
    graph = sample_graph()
    with pytest.raises(ValueError, match="confidence"):
        graph.add_relation(SymbolRelation("bad", "sun", "crown", "depicts",
                                          "src", "p. 1", float("nan"), "note"))
    with pytest.raises(ValueError, match="endpoints"):
        graph.add_relation(SymbolRelation("bad2", "missing", "crown", "depicts",
                                          "src", "p. 1", 0.5, "note"))


def test_assessment_is_triage_not_truth_and_requires_rationale():
    idea = generate_symbolic_ideas(sample_graph())[0]
    result = assess_symbolic_idea(
        idea, lambda _: IdeaAssessment(0.8, 0.9, 0.7, "coherent cross-source lead", "compare a third witness")
    )
    assert result.interpretation == "promising_for_review"
    assert result.exploratory_score == pytest.approx(0.8)


def test_assessment_rejects_boolean_score_and_empty_next_test():
    idea = generate_symbolic_ideas(sample_graph())[0]
    with pytest.raises(ValueError, match="scores"):
        assess_symbolic_idea(
            idea, lambda _: IdeaAssessment(True, 0.9, 0.7, "rationale", "test")
        )
    with pytest.raises(ValueError, match="next_test"):
        assess_symbolic_idea(
            idea, lambda _: IdeaAssessment(0.8, 0.9, 0.7, "rationale", "")
        )
