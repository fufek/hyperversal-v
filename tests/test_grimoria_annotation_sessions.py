import pytest

from hv5.grimoria_annotation_sessions import (
    IndependentAnnotation,
    IndependentAnnotationSession,
    AdjudicationEvent,
    AdjudicationLedger,
    FieldAdjudication,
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


def disputed_session():
    session = IndependentAnnotationSession(
        "SESSION-SYNTHETIC-01",
        "FIXTURE-PAGE-01",
        "synthetic_test_material_not_manuscript_evidence",
    )
    session.add_annotation(annotation("RESEARCHER-A"))
    session.add_annotation(annotation(
        "RESEARCHER-B",
        caption_interpretation="Caption scope remains unclear.",
        caption_target_node_id=None,
        reference_interpretation="The phrase may point to either diagram.",
        reference_target_node_id=None,
        proposed_relation_type="uncertain",
        evidence_basis="ambiguous_reference",
        uncertainty_note="Two possible image referents remain.",
        evidence_ids=("FIXTURE-CAPTION-01", "FIXTURE-TEXT-01", "FIXTURE-LAYOUT-01"),
    ))
    return session


def adjudication_event(**overrides):
    values = dict(
        event_id="ADJ-001",
        session_id="SESSION-SYNTHETIC-01",
        material_id="FIXTURE-PAGE-01",
        adjudicator_id="REVIEWER-C",
        considered_annotation_ids=("ANN-RESEARCHER-A", "ANN-RESEARCHER-B"),
        evidence_ids=("FIXTURE-CAPTION-01", "FIXTURE-TEXT-01", "FIXTURE-LAYOUT-01"),
        outcome="disagreement_remains_unresolved",
        selected_annotation_ids=(),
        field_decisions=(),
        rationale="The supplied synthetic evidence does not establish caption scope or a unique referent.",
        limitations=("Synthetic fixture only.",),
    )
    values.update(overrides)
    return AdjudicationEvent(**values)


def test_adjudication_appends_reasoned_unresolved_decision_without_mutating_annotations():
    session = disputed_session()
    before = session.export()["annotations"]
    ledger = AdjudicationLedger(session)
    ledger.append(adjudication_event())

    exported = ledger.export()
    assert exported["original_annotations"] == before
    assert exported["original_annotations_mutated"] is False
    assert exported["append_only"] is True
    assert exported["latest_adjudication_event_id"] == "ADJ-001"
    assert exported["adjudication_events"][0]["outcome"] == "disagreement_remains_unresolved"
    assert exported["adjudication_events"][0]["rationale"].startswith("The supplied")
    assert len(session.export()["annotations"]) == 2


def test_adjudication_can_support_one_original_reading_but_keeps_both():
    session = disputed_session()
    ledger = AdjudicationLedger(session)
    ledger.append(adjudication_event(
        outcome="supports_one_or_more_original_readings",
        selected_annotation_ids=("ANN-RESEARCHER-A",),
        rationale="The explicit caption anchor is judged to identify IMG-01 in this synthetic exercise.",
    ))
    exported = ledger.export()
    assert len(exported["original_annotations"]) == 2
    assert exported["adjudication_events"][0]["selected_annotation_ids"] == (
        "ANN-RESEARCHER-A",
    )


def test_partial_adjudication_resolves_only_named_fields():
    session = disputed_session()
    ledger = AdjudicationLedger(session)
    decision = FieldAdjudication(
        field="caption_target_node_id",
        outcome="remains_unresolved",
        selected_value=None,
        rationale="Caption placement does not determine its scope.",
        evidence_ids=("FIXTURE-CAPTION-01", "FIXTURE-LAYOUT-01"),
    )
    ledger.append(adjudication_event(
        outcome="partial_field_resolution",
        field_decisions=(decision,),
        rationale="Only the caption target remains open; other disputed fields require separate review.",
    ))
    result = ledger.export()["adjudication_events"][0]
    assert result["field_decisions"][0]["field"] == "caption_target_node_id"
    assert result["field_decisions"][0]["outcome"] == "remains_unresolved"


def test_adjudication_rejects_unknown_annotations_and_unregistered_evidence():
    session = disputed_session()
    ledger = AdjudicationLedger(session)
    with pytest.raises(ValueError, match="unknown annotation"):
        ledger.append(adjudication_event(
            considered_annotation_ids=("ANN-RESEARCHER-A", "ANN-MISSING")
        ))
    with pytest.raises(ValueError, match="evidence not present"):
        ledger.append(adjudication_event(evidence_ids=("UNSEEN-EVIDENCE",)))


def test_adjudication_requires_two_annotations_and_selected_ids_must_be_considered():
    session = disputed_session()
    ledger = AdjudicationLedger(session)
    with pytest.raises(ValueError, match="at least two"):
        ledger.append(adjudication_event(
            considered_annotation_ids=("ANN-RESEARCHER-A",)
        ))
    with pytest.raises(ValueError, match="among those considered"):
        ledger.append(adjudication_event(
            outcome="supports_one_or_more_original_readings",
            selected_annotation_ids=("ANN-OTHER",),
        ))


def test_adjudication_events_are_append_only_and_corrections_supersede_latest():
    session = disputed_session()
    ledger = AdjudicationLedger(session)
    ledger.append(adjudication_event())
    corrected = adjudication_event(
        event_id="ADJ-002",
        outcome="supports_one_or_more_original_readings",
        selected_annotation_ids=("ANN-RESEARCHER-A",),
        rationale="A later review considered an additional close inspection of the synthetic caption.",
        supersedes_event_id="ADJ-001",
    )
    ledger.append(corrected)
    exported = ledger.export()
    assert [item["event_id"] for item in exported["adjudication_events"]] == [
        "ADJ-001", "ADJ-002"
    ]
    assert exported["latest_adjudication_event_id"] == "ADJ-002"
    assert exported["adjudication_events"][0]["outcome"] == "disagreement_remains_unresolved"


def test_adjudication_cannot_supersede_non_latest_or_duplicate_event():
    session = disputed_session()
    ledger = AdjudicationLedger(session)
    ledger.append(adjudication_event())
    ledger.append(adjudication_event(
        event_id="ADJ-002", supersedes_event_id="ADJ-001"
    ))
    with pytest.raises(ValueError, match="latest event"):
        ledger.append(adjudication_event(
            event_id="ADJ-003", supersedes_event_id="ADJ-001"
        ))
    with pytest.raises(ValueError, match="duplicate adjudication"):
        ledger.append(adjudication_event(
            event_id="ADJ-002", supersedes_event_id="ADJ-002"
        ))


def test_adjudicator_must_be_distinct_from_first_pass_annotators():
    session = disputed_session()
    ledger = AdjudicationLedger(session)
    with pytest.raises(ValueError, match="independent reviewer"):
        ledger.append(adjudication_event(adjudicator_id="RESEARCHER-A"))


def test_field_adjudication_cannot_select_a_value_absent_from_both_readings():
    session = disputed_session()
    ledger = AdjudicationLedger(session)
    decision = FieldAdjudication(
        field="caption_target_node_id",
        outcome="supports_annotation_value",
        selected_value="IMG-99",
        rationale="Invalid synthetic selection for validation test.",
        evidence_ids=("FIXTURE-CAPTION-01",),
    )
    with pytest.raises(ValueError, match="not present in the considered annotations"):
        ledger.append(adjudication_event(
            outcome="partial_field_resolution",
            field_decisions=(decision,),
            rationale="Validation case.",
        ))


def test_field_adjudication_may_record_a_new_reading_without_rewriting_annotations():
    session = disputed_session()
    ledger = AdjudicationLedger(session)
    decision = FieldAdjudication(
        field="caption_target_node_id",
        outcome="supports_new_reading",
        selected_value="IMG-01-and-IMG-02",
        rationale="For this synthetic fixture, the caption may label the composite pair.",
        evidence_ids=("FIXTURE-CAPTION-01", "FIXTURE-LAYOUT-01"),
    )
    ledger.append(adjudication_event(
        outcome="partial_field_resolution",
        field_decisions=(decision,),
        rationale="A third, explicitly new interpretation is recorded for one field.",
    ))
    assert len(ledger.export()["original_annotations"]) == 2
    assert ledger.export()["adjudication_events"][0]["field_decisions"][0]["selected_value"] == "IMG-01-and-IMG-02"
