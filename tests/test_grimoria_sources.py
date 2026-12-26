from pathlib import Path

import pytest

from hv5.grimoria_sources import (
    ManuscriptSourceCatalog,
    SourceResource,
    SymbolInterpretation,
    load_catalog_json,
)
from hv5.symbolic_data import SymbolicDataGraph


DATA = Path(__file__).parents[1] / "data" / "grimoria" / "source_catalog_seed.json"


def test_seed_catalog_contains_real_institutional_records_and_resources():
    catalog = load_catalog_json(DATA)
    assert set(catalog.sources) == {
        "bl-harley-2407", "bl-sloane-3667", "vkol-picatrix-mi119"
    }
    harley = catalog.sources["bl-harley-2407"]
    assert harley.shelfmark == "Harley MS 2407"
    assert harley.date_start_year == 1450
    assert any(resource.kind == "iiif_manifest" for resource in harley.resources)
    sloane = catalog.sources["bl-sloane-3667"]
    assert all(resource.kind != "digital_facsimile" for resource in sloane.resources)
    picatrix = catalog.sources["vkol-picatrix-mi119"]
    assert any(resource.kind == "digital_facsimile" for resource in picatrix.resources)


def test_catalog_preserves_three_contexts_for_mercury_without_forcing_one_meaning():
    catalog = load_catalog_json(DATA)
    records = {
        item.interpretation_id: item
        for item in catalog.interpretations.values()
    }
    poem = records["harley2407-f2v-mercury"]
    recipe = records["harley2407-f32r-mercuri"]
    note = records["harley2407-f51r-mercurio"]
    assert poem.folio_reference == "f. 2v"
    assert recipe.semantic_domain == "alchemical_material_context"
    assert note.semantic_domain == "alchemical_material_context"
    assert all(item.concept_id is None for item in records.values())
    assert all(item.status == "source_attested" for item in records.values())


def test_feature_conversion_is_unicode_normalized_and_explainable():
    catalog = load_catalog_json(DATA)
    vector = catalog.feature_vector("harley2407-f32r-mercuri")
    assert vector.normalized_form == "mercuri"
    assert vector.lexical_tokens == ("mercuri",)
    assert vector.source_id == "bl-harley-2407"
    assert vector.semantic_status == "source_attested"
    assert vector.concept_ids == ()


def test_similarity_is_a_transparent_retrieval_score_not_a_meaning_verdict():
    catalog = load_catalog_json(DATA)
    result = catalog.compare_interpretations(
        "harley2407-f32r-mercuri", "harley2407-f51r-mercurio"
    )
    assert 0 <= result.score <= 1
    assert result.components["context"] is not None
    assert result.components["concept"] is None
    assert sum(result.weights_used.values()) == pytest.approx(1.0)
    assert "not a semantic identity" in result.interpretation


def test_unresolved_interpretation_cannot_be_assigned_controlled_concept_id():
    with pytest.raises(ValueError, match="controlled concept"):
        SymbolInterpretation(
            interpretation_id="unresolved-1",
            source_id="bl-harley-2407",
            folio_reference="f. 1r",
            literal_form="☿",
            source_phrase="uncertain sign",
            attested_context="uncertain context",
            proposed_meaning="unresolved",
            semantic_domain="unknown",
            status="unresolved",
            evidence_resource_id="bl-harley-2407-catalog",
            concept_id="alchemy:mercury",
        )


def test_catalog_requires_https_and_source_bound_evidence_resource():
    with pytest.raises(ValueError, match="HTTPS"):
        SourceResource(
            "bad", "catalog", "Bad link", "http://example.org",
        )
    catalog = load_catalog_json(DATA)
    item = SymbolInterpretation(
        interpretation_id="bad-resource",
        source_id="bl-harley-2407",
        folio_reference="f. 1r",
        literal_form="x",
        source_phrase="x",
        attested_context="x",
        proposed_meaning="x",
        semantic_domain="unknown",
        status="unresolved",
        evidence_resource_id="resource-from-another-source",
    )
    with pytest.raises(ValueError, match="belong"):
        catalog.add_interpretation(item)


def test_catalog_rejects_duplicate_sources_and_interpretations():
    catalog = load_catalog_json(DATA)
    source = catalog.sources["bl-harley-2407"]
    with pytest.raises(ValueError, match="duplicate source_id"):
        catalog.add_source(source)
    interpretation = catalog.interpretations["harley2407-f2v-mercury"]
    with pytest.raises(ValueError, match="duplicate interpretation_id"):
        catalog.add_interpretation(interpretation)


def test_symbolic_graph_keeps_sources_and_interpretations_separate():
    catalog = load_catalog_json(DATA)
    graph = SymbolicDataGraph()
    catalog.to_symbolic_graph(graph, experiment_id="grimoria-source-seed")
    exported = graph.export()
    records = {item["record_id"]: item for item in exported["records"]}
    assert "manuscript-source:bl-harley-2407" in records
    meaning = records["symbol-interpretation:harley2407-f32r-mercuri"]
    assert meaning["role"] == "claim"
    assert meaning["epistemic_status"] == "source_attested"
    assert meaning["payload"]["concept_id"] is None
    assert len(exported["relations"]) == 3


def test_export_documents_rights_and_epistemic_limitations():
    catalog = load_catalog_json(DATA)
    exported = catalog.export()
    assert exported["schema"] == "grimoria.source-catalog.v1"
    assert len(exported["sources"]) == 3
    assert any("universal meaning" in item for item in exported["limitations"])
    assert all(
        resource["url"].startswith("https://")
        for source in exported["sources"]
        for resource in source["resources"]
    )


def test_numeric_vector_is_deterministic_one_hot_and_keeps_dates_separate():
    catalog = load_catalog_json(DATA)
    vocabulary = catalog.numeric_vocabulary()
    vector = catalog.numeric_vector("harley2407-f32r-mercuri", vocabulary=vocabulary)
    assert len(vector.values) == len(vector.vocabulary)
    assert set(vector.values).issubset({0.0, 1.0})
    assert vector.vocabulary_digest == catalog.numeric_vector(
        "harley2407-f32r-mercuri", vocabulary=vocabulary
    ).vocabulary_digest
    assert vector.date_start_year == pytest.approx(1450 / 3000)
    assert vector.date_end_year == pytest.approx(1499 / 3000)
    assert any(value == 1.0 for value in vector.values)


def test_numeric_vector_rejects_duplicate_or_malformed_vocabulary():
    catalog = load_catalog_json(DATA)
    with pytest.raises(ValueError, match="unique"):
        catalog.numeric_vector("harley2407-f32r-mercuri", vocabulary=("form:mercuri", "form:mercuri"))
    with pytest.raises(ValueError, match="tuple"):
        catalog.numeric_vector("harley2407-f32r-mercuri", vocabulary=["form:mercuri"])
