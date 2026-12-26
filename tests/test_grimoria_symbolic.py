import pytest

from hv5.grimoria_knowledge import KnowledgeGraph, SourceRecord
from hv5.grimoria_symbolic import (
    DialogueMessage, SymbolInterpretation, SymbolRecord, SymbolicCommons,
)


def make_commons():
    graph = KnowledgeGraph()
    for source_id, name, content in (
        ("src-a", "Manuscript A", "water as renewal"),
        ("src-b", "Manuscript B", "seed as renewal"),
        ("src-c", "Independent study", "comparative context"),
    ):
        import hashlib
        graph.add_source(SourceRecord(
            source_id, name, "text/plain",
            hashlib.sha256(content.encode()).hexdigest(), content,
        ))
    return SymbolicCommons(graph)


def add_two_symbols(commons):
    commons.add_symbol(SymbolRecord(
        "water", "∿", "Water", "Tradition A", "early modern",
        "src-a", "folio 1r", "A wavy line described as water",
        "process", ("renewal", "continuity"),
    ))
    commons.add_symbol(SymbolRecord(
        "seed", "✧", "Seed", "Tradition B", "medieval",
        "src-b", "folio 4v", "A small star-like mark described as a seed",
        "principle", ("potential", "growth"),
    ))


def test_symbol_requires_a_real_source_and_preserves_cultural_context():
    commons = make_commons()
    with pytest.raises(ValueError, match="ingested source"):
        commons.add_symbol(SymbolRecord(
            "missing", "x", "Unknown", "Tradition X", "unknown",
            "absent", "p. 1", "description", "unknown",
        ))
    add_two_symbols(commons)
    assert commons.symbols["water"].tradition == "Tradition A"
    assert commons.symbols["seed"].tradition == "Tradition B"


def test_research_lines_exchange_typed_messages_and_read_inbox():
    commons = make_commons()
    add_two_symbols(commons)
    commons.send(DialogueMessage(
        "m1", "archive-line", "symbol-line", "question", "water",
        "Which dated sources support this interpretation?", ("src-a",),
    ))
    commons.send(DialogueMessage(
        "m2", "symbol-line", "archive-line", "critique", "water",
        "The current reading may be specific to this manuscript.", ("src-b",),
    ))
    assert [message.message_id for message in commons.inbox("symbol-line")] == ["m1"]
    assert [message.message_id for message in commons.inbox("archive-line")] == ["m2"]


def test_synthesis_requires_reviewed_interpretations_from_multiple_sources():
    commons = make_commons()
    add_two_symbols(commons)
    commons.add_interpretation(SymbolInterpretation(
        "i-water", "water", "line-a", "Renewal after a cycle",
        "In this manuscript, not universal", 0.7, ("src-a", "src-c"),
        "Single tradition; translation uncertain", "accepted_for_study",
    ))
    commons.add_interpretation(SymbolInterpretation(
        "i-seed", "seed", "line-b", "Potential becoming growth",
        "In this manuscript, not universal", 0.6, ("src-b",),
        "Symbol identification is tentative", "accepted_for_study",
    ))
    concept = commons.propose_synthesis(
        concept_id="new-cycle",
        name="Renewal through potential",
        description="A proposed concept linking cyclical renewal with latent growth.",
        symbol_ids=("water", "seed"),
        interpretation_ids=("i-water", "i-seed"),
        synthesis_rule="Compare a process motif with a potential/growth motif.",
        open_questions=("Does this relation recur in independent dated sources?",),
    )
    assert concept.status == "hypothesis"
    assert set(concept.parent_symbol_ids) == {"water", "seed"}


def test_unreviewed_interpretation_cannot_be_used_to_create_concept():
    commons = make_commons()
    add_two_symbols(commons)
    for symbol_id, source_id in (("water", "src-a"), ("seed", "src-b")):
        commons.add_interpretation(SymbolInterpretation(
            f"i-{symbol_id}", symbol_id, "line", "A tentative meaning",
            "local context", 0.4, (source_id,), "Needs review",
        ))
    with pytest.raises(ValueError, match="accepted for study"):
        commons.propose_synthesis(
            concept_id="blocked", name="No", description="No",
            symbol_ids=("water", "seed"),
            interpretation_ids=("i-water", "i-seed"),
            synthesis_rule="Combine", open_questions=("Verify?",),
        )


def test_synthesis_rejects_single_source_and_duplicate_parent_symbols():
    commons = make_commons()
    add_two_symbols(commons)
    commons.add_interpretation(SymbolInterpretation(
        "i-water", "water", "line-a", "Meaning A", "context", 0.8,
        ("src-a",), "Limit", "accepted_for_study",
    ))
    commons.add_interpretation(SymbolInterpretation(
        "i-seed", "seed", "line-b", "Meaning B", "context", 0.8,
        ("src-a",), "Limit", "accepted_for_study",
    ))
    with pytest.raises(ValueError, match="unique"):
        commons.propose_synthesis(
            concept_id="dup", name="X", description="X",
            symbol_ids=("water", "water"),
            interpretation_ids=("i-water", "i-seed"),
            synthesis_rule="Combine", open_questions=("Verify?",),
        )
    with pytest.raises(ValueError, match="insufficient independent"):
        commons.propose_synthesis(
            concept_id="single-source", name="X", description="X",
            symbol_ids=("water", "seed"),
            interpretation_ids=("i-water", "i-seed"),
            synthesis_rule="Combine", open_questions=("Verify?",),
        )


def test_export_states_epistemic_limitations():
    commons = make_commons()
    exported = commons.export()
    assert exported["kind"] == "grimoria-symbolic-commons"
    assert any("not universal" in item for item in exported["limitations"])
