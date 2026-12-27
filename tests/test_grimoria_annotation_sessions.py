import pytest

from hv5.grimoria_annotation_sessions import (
    IndependentAnnotation,
    IndependentAnnotationSession,
)


def annotation(annotator_id, **overrides):
    values = dict(
        annotation_id=f"ANN-{annotator_id}",
        session_id="SESSION-SYNTHETIC-01",
        annotator_id=annotator_id,
        material_id="FIXTURE-PAGE-01",
        text_node_id="TXT-01",
        image_node_id="IMG-01",
        caption_interpretation="The caption labels the adjacent diagram.",
        caption_target_node_id="IMG-01",
        reference_interpretation="The phrase 'this figure' points to the adjacent diagram.",
        reference_target_node_id="IMG-01",
        proposed_relation_type="illustrates",
        evidence_basis="explicit_caption",
        evidence_ids=("FIXTURE-CAPTION-01", "FIXTURE-TEXT-01"),
        rationale="Synthetic first-pass reading.",
    )
    values.update(overrides)
    return IndependentAnnotation(**values)


def test_two_independent_readings_are_retained_without_forced_consensus():
    session = IndependentAnnotationSession(
        "SESSION-SYNTHETIC-01",
        "FIXTURE-PAGE-01",
        "synthetic_test_material_not_manuscript_evidence",
    )
    first = annotation("RESEARCHER-A")
    second = annotation(
        "RESEARCHER-B",
        caption_interpretation="The caption labels the process paragraph, not the adjacent diagram.",
        caption_target_node_id=None,
        reference_interpretation="The phrase 'this figure' is generic and does not identify a unique image.",
        reference_target_node_id=None,
        proposed_relation_type="uncertain",
        evidence_basis="ambiguous_reference",
        uncertainty_note="Two diagrams could be the referent and the caption scope is unclear.",
        rationale="Alternative synthetic first-pass reading.",
        evidence_ids=("FIXTURE-CAPTION-01", "FIXTURE-TEXT-01", "FIXTURE-LAYOUT-01"),
    )
    session.add_annotation(first)
    session.add_annotation(second)

    exported = session.export()
    report = exported["disagreement_report"]
    assert len(exported["annotations"]) == 2
    assert {item["annotator_id"] for item in exported["annotations"]} == {
        "RESEARCHER-A", "RESEARCHER-B"
    }
    assert report["status"] == "disagreement_detected"
    assert report["consensus"] is None
    assert report["resolution_status"] == "unresolved"
    fields = {item["field"] for item in report["disagreements"]}
    assert {
        "caption_interpretation", "caption_target_node_id",
        "reference_interpretation", "reference_target_node_id",
        "proposed_relation_type", "evidence_basis",
    } == fields


def test_disagreement_report_points_to_exact_fields_and_keeps_each_reading():
    session = IndependentAnnotationSession(
        "SESSION-SYNTHETIC-01",
        "FIXTURE-PAGE-01",
        "synthetic_test_material_not_manuscript_evidence",
    )
    session.add_annotation(annotation("A"))
    session.add_annotation(annotation(
        "B",
        caption_target_node_id=None,
        caption_interpretation="Caption scope unresolved.",
        evidence_basis="ambiguous_caption",
        proposed_relation_type="uncertain",
        uncertainty_note="The caption could refer to either adjacent region.",
    ))
    report = session.disagreement_report()
    by_field = {item["field"]: item for item in report["disagreements"]}
    assert by_field["caption_target_node_id"]["values_by_annotator"] == [
        {"annotator_id": "A", "value": "IMG-01"},
        {"annotator_id": "B", "value": None},
    ]
    assert all(
        item["resolution"] == "unresolved_no_automatic_winner"
        for item in report["disagreements"]
    )


def test_one_annotation_is_not_misreported_as_agreement():
    session = IndependentAnnotationSession(
        "SESSION-SYNTHETIC-01",
        "FIXTURE-PAGE-01",
        "synthetic_test_material_not_manuscript_evidence",
    )
    session.add_annotation(annotation("A"))
    report = session.disagreement_report()
    assert report["status"] == "insufficient_independent_annotations"
    assert report["consensus"] is None
    assert report["resolution_status"] == "not_started"


def test_session_rejects_duplicate_annotator_and_duplicate_annotation_ids():
    session = IndependentAnnotationSession(
        "SESSION-SYNTHETIC-01",
        "FIXTURE-PAGE-01",
        "synthetic_test_material_not_manuscript_evidence",
    )
    session.add_annotation(annotation("A"))
    with pytest.raises(ValueError, match="only one independent"):
        session.add_annotation(annotation(
            "A", annotation_id="ANN-A-SECOND"
        ))
    with pytest.raises(ValueError, match="duplicate annotation_id"):
        # A fresh session permits the first ID, then rejects its reuse.
        other = IndependentAnnotationSession(
            "SESSION-SYNTHETIC-01", "FIXTURE-PAGE-01",
            "synthetic_test_material_not_manuscript_evidence",
        )
        other.add_annotation(annotation("A"))
        other.add_annotation(annotation("B", annotation_id="ANN-A"))
    # The original session still retains only its first submitted record.
    assert len(session.export()["annotations"]) == 1


def test_annotations_from_different_material_or_session_are_rejected():
    session = IndependentAnnotationSession(
        "SESSION-SYNTHETIC-01",
        "FIXTURE-PAGE-01",
        "synthetic_test_material_not_manuscript_evidence",
    )
    with pytest.raises(ValueError, match="different source material"):
        session.add_annotation(annotation("A", material_id="REAL-SLOANE-1171"))
    with pytest.raises(ValueError, match="different session"):
        session.add_annotation(annotation("A", session_id="OTHER-SESSION"))


def test_uncertain_annotation_requires_an_explicit_note():
    with pytest.raises(ValueError, match="requires uncertainty_note"):
        annotation(
            "A", proposed_relation_type="uncertain",
            evidence_basis="ambiguous_reference",
        )


def test_session_does_not_mutate_or_replace_an_existing_annotation():
    session = IndependentAnnotationSession(
        "SESSION-SYNTHETIC-01",
        "FIXTURE-PAGE-01",
        "synthetic_test_material_not_manuscript_evidence",
    )
    original = annotation("A")
    session.add_annotation(original)
    session.add_annotation(annotation(
        "B",
        proposed_relation_type="uncertain",
        evidence_basis="ambiguous_reference",
        uncertainty_note="Synthetic alternative remains unresolved.",
    ))
    exported = session.export()
    stored = {item["annotator_id"]: item for item in exported["annotations"]}
    assert stored["A"]["proposed_relation_type"] == "illustrates"
    assert stored["B"]["proposed_relation_type"] == "uncertain"


def test_fixture_file_declares_two_conflicting_synthetic_first_pass_readings():
    import json
    from pathlib import Path

    fixture_path = (
        Path(__file__).parents[1]
        / "data"
        / "grimoria"
        / "benchmarks"
        / "independent_annotation_disagreement_fixture.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["fixture_status"] == "synthetic_test_material_not_manuscript_evidence"
    assert len(fixture["independent_annotations"]) == 2
    first, second = fixture["independent_annotations"]
    assert first["annotator_id"] != second["annotator_id"]
    assert first["caption_target_node_id"] != second["caption_target_node_id"]
    assert first["reference_target_node_id"] != second["reference_target_node_id"]
    assert fixture["expected_outcome"]["consensus"] is None
    assert fixture["expected_outcome"]["resolution_status"] == "unresolved"
