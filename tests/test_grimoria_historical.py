import pytest

from hv5.grimoria_knowledge import KnowledgeGraph
from hv5.grimoria_historical import (
    ManuscriptClaim, ManuscriptRecord, add_manuscript,
    claim_research_guidance, register_manuscript_claim, research_leads, validate_manuscript_claim,
)


def manuscript(**changes):
    values = dict(
        manuscript_id="ms-001",
        title="Liber de exemplis",
        attributed_author=None,
        approximate_date=None,
        language="Latin",
        tradition="early modern esoteric",
        repository=None,
        shelfmark=None,
        source_url=None,
        transcription="Incipit textus; explicit textus.",
        transcription_method="ocr",
        transcription_notes="Several readings uncertain.",
    )
    values.update(changes)
    return ManuscriptRecord(**values)


def test_manuscript_is_ingested_as_primary_source_with_provenance_metadata():
    graph = KnowledgeGraph()
    record = manuscript()
    source = add_manuscript(graph, record)
    assert source.source_id == "manuscript:ms-001"
    assert source.content == record.transcription
    metadata = graph.observations[source.source_id][1]
    assert "transcription_method" in metadata
    assert "uncertain" in metadata


def test_source_critical_research_leads_expose_missing_metadata():
    leads = research_leads(manuscript())
    focuses = {item.focus for item in leads}
    assert {"provenance", "dating", "authorship", "translation", "historical_context"} <= focuses


def test_claim_requires_passage_and_domain_specific_assessment():
    record = manuscript()
    claim = ManuscriptClaim(
        "c1", record.manuscript_id, "folio 2r",
        "The text reports a celestial correspondence.",
        "symbolic", "Interpretation requires comparison with contemporary sources.",
    )
    validate_manuscript_claim(record, claim)
    assert "critical editions" not in claim_research_guidance(claim)[0]


def test_supernatural_claim_is_not_automatically_promoted_to_fact():
    record = manuscript()
    claim = ManuscriptClaim(
        "c2", record.manuscript_id, "folio 3v",
        "The ritual produces an observable effect.",
        "supernatural", "No operational definition or independent replication yet.",
        "supported",
    )
    with pytest.raises(ValueError, match="independently reproducible"):
        validate_manuscript_claim(record, claim)


def test_empirical_and_procedural_claims_have_distinct_safety_and_test_standards():
    empirical = ManuscriptClaim("e", "ms-001", "p. 4", "A measurable claim",
                                "empirical", "Needs a controlled test.")
    procedural = ManuscriptClaim("p", "ms-001", "p. 5", "A historical recipe",
                                 "procedural", "Historical procedure only.")
    assert any("controls" in item for item in claim_research_guidance(empirical))
    assert any("hazard" in item for item in claim_research_guidance(procedural))


def test_duplicate_manuscript_id_is_rejected():
    graph = KnowledgeGraph()
    add_manuscript(graph, manuscript())
    with pytest.raises(ValueError, match="duplicate source_id"):
        add_manuscript(graph, manuscript())



def test_reviewed_manuscript_claim_is_registered_in_shared_knowledge_graph():
    graph = KnowledgeGraph()
    record = manuscript()
    add_manuscript(graph, record)
    claim = ManuscriptClaim(
        "c-historical", record.manuscript_id, "folio 1r",
        "The author attributes this practice to an earlier tradition.",
        "historical", "Requires comparison with dated independent sources.",
    )
    registered = register_manuscript_claim(graph, record, claim)
    assert registered.claim_id in graph.claims
    assert registered.source_ids == ("manuscript:ms-001",)
    assert graph.detect_gaps()[0].claim_id == "c-historical"


def test_claim_registration_requires_ingested_source_and_unassessed_state():
    graph = KnowledgeGraph()
    record = manuscript()
    claim = ManuscriptClaim(
        "c-historical", record.manuscript_id, "folio 1r",
        "A historical attribution.", "historical", "Check external sources.",
    )
    with pytest.raises(ValueError, match="must be ingested"):
        register_manuscript_claim(graph, record, claim)
    add_manuscript(graph, record)
    assessed = ManuscriptClaim(
        "c2", record.manuscript_id, "folio 1r", "A historical attribution.",
        "historical", "Check external sources.", "supported",
    )
    with pytest.raises(ValueError, match="must enter the graph as unassessed"):
        register_manuscript_claim(graph, record, assessed)
