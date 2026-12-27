import pytest

from hv5.grimoria_text_image_relations import (
    ManuscriptContentNode,
    TextImageRelation,
    TextImageRelationRegistry,
)


def nodes():
    registry = TextImageRelationRegistry()
    registry.add_node(ManuscriptContentNode(
        "TXT-1", "text_unit", "FIXTURE-MSS-A", "f. 1r", "column-1-lines-1-4",
        "Synthetic text unit; not a manuscript transcription.",
    ))
    registry.add_node(ManuscriptContentNode(
        "IMG-1", "image_region", "FIXTURE-MSS-A", "f. 1r", "xywh:100,100,300,400",
        "Synthetic image region; not an observed manuscript image.",
    ))
    registry.add_node(ManuscriptContentNode(
        "TXT-2", "text_unit", "FIXTURE-MSS-A", "f. 2v", "column-1-lines-1-3",
    ))
    return registry


def relation(kind, **overrides):
    values = dict(
        relation_id=f"REL-{kind}",
        relation_type=kind,
        source_node_id="IMG-1",
        target_node_id="TXT-1",
        evidence_ids=("FIXTURE-EVIDENCE-1",),
        evidence_basis="explicit_caption",
        rationale="Synthetic test fixture only.",
        status="proposed",
        limitations=("Not a historical claim.",),
    )
    values.update(overrides)
    return TextImageRelation(**values)


def test_adjacent_to_records_layout_without_claiming_illustration():
    registry = nodes()
    registry.add_relation(relation(
        "adjacent_to", evidence_basis="page_layout",
    ))
    exported = registry.export()
    assert exported["relations"][0]["relation_type"] == "adjacent_to"
    assert "does not imply illustration" in exported["limitations"][1]


def test_refers_to_has_text_to_image_direction_and_explicit_reference():
    registry = nodes()
    registry.add_relation(relation(
        "refers_to", source_node_id="TXT-1", target_node_id="IMG-1",
        evidence_basis="explicit_textual_reference",
    ))
    assert registry.export()["relations"][0]["source_node_id"] == "TXT-1"


def test_illustrates_requires_direct_evidence_not_proximity_or_motif():
    registry = nodes()
    with pytest.raises(ValueError, match="direct textual or reviewed content evidence"):
        registry.add_relation(relation(
            "illustrates", evidence_basis="page_layout",
        ))
    with pytest.raises(ValueError, match="direct textual or reviewed content evidence"):
        registry.add_relation(relation(
            "illustrates", evidence_basis="human_coded_motif",
        ))


def test_unreviewed_content_correspondence_cannot_be_asserted_as_illustration():
    registry = nodes()
    with pytest.raises(ValueError, match="human_reviewed"):
        registry.add_relation(relation(
            "illustrates",
            evidence_basis="independent_content_correspondence",
            status="proposed",
        ))
    registry.add_relation(relation(
        "illustrates",
        evidence_basis="independent_content_correspondence",
        status="human_reviewed",
    ))


def test_shared_motif_is_not_an_illustration_claim():
    registry = nodes()
    registry.add_relation(relation(
        "shared_motif",
        evidence_basis="human_coded_motif",
        motif_key="fixture:solar-disc",
    ))
    assert registry.export()["relations"][0]["relation_type"] == "shared_motif"
    with pytest.raises(ValueError, match="motif_key"):
        relation("shared_motif", evidence_basis="human_coded_motif")


def test_uncertain_relation_preserves_reason_and_optional_candidate():
    registry = nodes()
    registry.add_relation(relation(
        "uncertain",
        evidence_basis="ambiguous_layout",
        uncertainty_note="Synthetic example: image-text connection cannot be resolved.",
        proposed_relation_type="illustrates",
    ))
    item = registry.export()["relations"][0]
    assert item["relation_type"] == "uncertain"
    assert item["proposed_relation_type"] == "illustrates"


def test_adjacency_requires_same_folio_and_layout_evidence():
    registry = nodes()
    with pytest.raises(ValueError, match="same folio"):
        registry.add_relation(relation(
            "adjacent_to", target_node_id="TXT-2", evidence_basis="page_layout",
        ))
    with pytest.raises(ValueError, match="page_layout"):
        registry.add_relation(relation("adjacent_to"))


def test_relation_endpoints_must_exist_and_share_manuscript():
    registry = nodes()
    with pytest.raises(ValueError, match="endpoints must exist"):
        registry.add_relation(relation("illustrates", target_node_id="MISSING"))
    registry.add_node(ManuscriptContentNode(
        "TXT-OTHER", "text_unit", "FIXTURE-MSS-B", "f. 1r", "line-1",
    ))
    with pytest.raises(ValueError, match="across manuscripts"):
        registry.add_relation(relation("illustrates", target_node_id="TXT-OTHER"))


def test_relation_direction_and_ids_are_validated():
    registry = nodes()
    with pytest.raises(ValueError, match="text_unit -> image_region"):
        registry.add_relation(relation(
            "refers_to", source_node_id="IMG-1", target_node_id="TXT-1",
            evidence_basis="explicit_textual_reference",
        ))
    registry.add_relation(relation("illustrates"))
    with pytest.raises(ValueError, match="duplicate relation_id"):
        registry.add_relation(relation("illustrates"))

def test_explicit_textual_reference_is_not_itself_an_illustration_claim():
    registry = nodes()
    with pytest.raises(ValueError, match="direct textual or reviewed content evidence"):
        registry.add_relation(relation(
            "illustrates", evidence_basis="explicit_textual_reference",
        ))


def test_shared_motif_can_compare_across_manuscripts_but_other_relations_cannot():
    registry = nodes()
    registry.add_node(ManuscriptContentNode(
        "TXT-OTHER", "text_unit", "FIXTURE-MSS-B", "f. 9v", "line-1",
    ))
    registry.add_relation(relation(
        "shared_motif", target_node_id="TXT-OTHER",
        evidence_basis="human_coded_motif", motif_key="fixture:solar-disc",
    ))
    with pytest.raises(ValueError, match="only shared_motif"):
        registry.add_relation(relation(
            "illustrates", target_node_id="TXT-OTHER",
            evidence_basis="explicit_caption",
        ))

def test_synthetic_fixture_file_is_explicit_and_covers_all_five_relation_types():
    import json
    from pathlib import Path

    fixture_path = (
        Path(__file__).parents[1]
        / "data"
        / "grimoria"
        / "benchmarks"
        / "text_image_relation_fixtures.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["fixture_status"] == "synthetic_test_data_not_manuscript_evidence"
    assert {item["relation_type"] for item in fixture["cases"]} == {
        "adjacent_to", "illustrates", "refers_to", "shared_motif", "uncertain"
    }
    assert all(item["case_id"].startswith("FIXTURE-") for item in fixture["cases"])


def test_vague_textual_mention_with_multiple_possible_diagrams_stays_uncertain():
    registry = nodes()
    registry.add_node(ManuscriptContentNode(
        "IMG-2", "image_region", "FIXTURE-MSS-A", "f. 1r", "xywh:500,100,250,300",
        "Second synthetic diagram; also a possible referent.",
    ))
    registry.add_relation(relation(
        "uncertain",
        evidence_basis="ambiguous_reference",
        uncertainty_note=(
            "Synthetic text mentions a figure, but two image regions could be the referent."
        ),
        proposed_relation_type="refers_to",
        limitations=("The wording does not uniquely identify either diagram.",),
    ))
    item = registry.export()["relations"][0]
    assert item["relation_type"] == "uncertain"
    assert item["proposed_relation_type"] == "refers_to"
    assert "two image regions" in item["uncertainty_note"]


def test_shared_motif_can_be_recorded_while_source_provenance_remains_open():
    registry = nodes()
    registry.add_relation(relation(
        "shared_motif",
        evidence_basis="human_coded_motif",
        motif_key="fixture:solar-disc",
        unresolved_questions=(
            "Do the text and image derive from a common exemplar?",
            "Could the motif have entered independently through a wider tradition?",
        ),
        limitations=(
            "Motif correspondence does not establish common source or direction of dependence.",
        ),
    ))
    item = registry.export()["relations"][0]
    assert item["relation_type"] == "shared_motif"
    assert len(item["unresolved_questions"]) == 2


def test_ambiguous_caption_does_not_force_an_illustrates_relation():
    registry = nodes()
    registry.add_relation(relation(
        "uncertain",
        evidence_basis="ambiguous_caption",
        uncertainty_note=(
            "Synthetic caption is legible but its grammatical scope could cover either adjacent text unit."
        ),
        proposed_relation_type="illustrates",
    ))
    item = registry.export()["relations"][0]
    assert item["relation_type"] == "uncertain"
    assert item["proposed_relation_type"] == "illustrates"
    with pytest.raises(ValueError, match="uncertainty evidence basis"):
        relation(
            "uncertain",
            evidence_basis="explicit_caption",
            uncertainty_note="Caption scope remains ambiguous.",
        )


def test_uncertainty_is_not_lost_when_exporting_registry():
    registry = nodes()
    registry.add_relation(relation(
        "uncertain",
        evidence_basis="competing_interpretations",
        uncertainty_note="Two readings remain possible.",
        proposed_relation_type="illustrates",
        unresolved_questions=("Which reading is supported by the page layout?",),
    ))
    exported = registry.export()
    assert exported["relations"][0]["uncertainty_note"] == "Two readings remain possible."
    assert exported["relations"][0]["unresolved_questions"] == (
        "Which reading is supported by the page layout?",
    )
