"""Append-only independent annotation sessions and disagreement reports.

This module stores curator-authored readings of the same synthetic or real
material. It detects field-level differences; it never chooses a winner or
manufactures consensus.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


RELATION_TYPES = {"illustrates", "refers_to", "adjacent_to", "shared_motif", "uncertain"}
EVIDENCE_BASES = {
    "page_layout", "explicit_textual_reference", "explicit_caption",
    "independent_content_correspondence", "human_coded_motif",
    "insufficient_evidence", "ambiguous_layout", "ambiguous_reference",
    "ambiguous_caption", "competing_interpretations",
}


def _required(value: Any, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


@dataclass(frozen=True)
class IndependentAnnotation:
    annotation_id: str
    session_id: str
    annotator_id: str
    material_id: str
    text_node_id: str
    image_node_id: str
    caption_interpretation: str
    caption_target_node_id: str | None
    reference_interpretation: str
    reference_target_node_id: str | None
    proposed_relation_type: str
    evidence_basis: str
    evidence_ids: tuple[str, ...]
    rationale: str
    uncertainty_note: str | None = None

    def __post_init__(self) -> None:
        for field in (
            "annotation_id", "session_id", "annotator_id", "material_id",
            "text_node_id", "image_node_id", "caption_interpretation",
            "reference_interpretation", "proposed_relation_type",
            "evidence_basis", "rationale",
        ):
            _required(getattr(self, field), field)
        if self.proposed_relation_type not in RELATION_TYPES:
            raise ValueError("unsupported proposed_relation_type")
        if self.evidence_basis not in EVIDENCE_BASES:
            raise ValueError("unsupported evidence_basis")
        if not isinstance(self.evidence_ids, tuple) or not self.evidence_ids:
            raise ValueError("evidence_ids must be a non-empty tuple")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence_ids must be unique")
        for item in self.evidence_ids:
            _required(item, "evidence_id")
        if self.caption_target_node_id is not None:
            _required(self.caption_target_node_id, "caption_target_node_id")
        if self.reference_target_node_id is not None:
            _required(self.reference_target_node_id, "reference_target_node_id")
        if self.uncertainty_note is not None:
            _required(self.uncertainty_note, "uncertainty_note")
        if self.proposed_relation_type == "uncertain" and self.uncertainty_note is None:
            raise ValueError("uncertain annotation requires uncertainty_note")


class IndependentAnnotationSession:
    """Append-only session; duplicate IDs and mixed materials are rejected."""

    COMPARISON_FIELDS = (
        "caption_interpretation",
        "caption_target_node_id",
        "reference_interpretation",
        "reference_target_node_id",
        "proposed_relation_type",
        "evidence_basis",
    )

    def __init__(self, session_id: str, material_id: str, material_status: str) -> None:
        _required(session_id, "session_id")
        _required(material_id, "material_id")
        _required(material_status, "material_status")
        self.session_id = session_id
        self.material_id = material_id
        self.material_status = material_status
        self._annotations: list[IndependentAnnotation] = []
        self._annotation_ids: set[str] = set()

    def add_annotation(self, annotation: IndependentAnnotation) -> None:
        if not isinstance(annotation, IndependentAnnotation):
            raise ValueError("annotation must be an IndependentAnnotation")
        if annotation.session_id != self.session_id:
            raise ValueError("annotation belongs to a different session")
        if annotation.material_id != self.material_id:
            raise ValueError("annotation belongs to different source material")
        if annotation.annotation_id in self._annotation_ids:
            raise ValueError(f"duplicate annotation_id: {annotation.annotation_id}")
        if any(item.annotator_id == annotation.annotator_id for item in self._annotations):
            raise ValueError("each annotator may submit only one independent first-pass annotation")
        self._annotations.append(annotation)
        self._annotation_ids.add(annotation.annotation_id)

    def disagreement_report(self) -> dict[str, Any]:
        annotations = sorted(self._annotations, key=lambda item: item.annotator_id)
        if len(annotations) < 2:
            status = "insufficient_independent_annotations"
            differences: list[dict[str, Any]] = []
        else:
            status = "no_field_difference_detected"
            differences = []
            for field in self.COMPARISON_FIELDS:
                values = [
                    {"annotator_id": item.annotator_id, "value": getattr(item, field)}
                    for item in annotations
                ]
                distinct = {repr(entry["value"]) for entry in values}
                if len(distinct) > 1:
                    status = "disagreement_detected"
                    differences.append({
                        "field": field,
                        "values_by_annotator": values,
                        "resolution": "unresolved_no_automatic_winner",
                    })
        return {
            "schema": "grimoria.annotation_disagreement_report.v1",
            "session_id": self.session_id,
            "material_id": self.material_id,
            "material_status": self.material_status,
            "annotation_count": len(annotations),
            "annotator_ids": [item.annotator_id for item in annotations],
            "annotations": [asdict(item) for item in annotations],
            "comparison_fields": list(self.COMPARISON_FIELDS),
            "status": status,
            "disagreements": differences,
            "consensus": None,
            "resolution_status": (
                "not_started" if len(annotations) < 2
                else "unresolved" if differences
                else "no_difference_detected_not_equivalent_to_historical_truth"
            ),
            "limitations": [
                "The report compares only the explicitly listed annotation fields.",
                "No annotation is preferred, averaged, overwritten, or converted into consensus.",
                "No field difference does not prove that either interpretation is historically correct.",
                "Annotator identifiers are pseudonymous labels for the synthetic exercise.",
                "The report is a record of annotation differences, not evidence about a real manuscript.",
            ],
        }

    def export(self) -> dict[str, Any]:
        return {
            "schema": "grimoria.independent_annotation_session.v1",
            "session_id": self.session_id,
            "material_id": self.material_id,
            "material_status": self.material_status,
            "annotations": [
                asdict(item) for item in sorted(
                    self._annotations, key=lambda item: item.annotation_id
                )
            ],
            "disagreement_report": self.disagreement_report(),
        }


@dataclass(frozen=True)
class FieldAdjudication:
    """One explicit decision about one disputed field."""
    field: str
    outcome: str
    selected_value: Any
    rationale: str
    evidence_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        _required(self.field, "field")
        if self.field not in IndependentAnnotationSession.COMPARISON_FIELDS:
            raise ValueError("field is not part of the declared disagreement comparison")
        if self.outcome not in {
            "supports_annotation_value", "supports_new_reading", "remains_unresolved"
        }:
            raise ValueError("unsupported field adjudication outcome")
        _required(self.rationale, "field adjudication rationale")
        if not isinstance(self.evidence_ids, tuple) or not self.evidence_ids:
            raise ValueError("field adjudication requires evidence_ids")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("field adjudication evidence_ids must be unique")
        for item in self.evidence_ids:
            _required(item, "field adjudication evidence_id")
        if self.outcome == "remains_unresolved" and self.selected_value is not None:
            raise ValueError("unresolved field cannot select a value")


@dataclass(frozen=True)
class AdjudicationEvent:
    """An immutable adjudication event; corrections are new linked events."""
    event_id: str
    session_id: str
    material_id: str
    adjudicator_id: str
    considered_annotation_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    outcome: str
    selected_annotation_ids: tuple[str, ...]
    field_decisions: tuple[FieldAdjudication, ...]
    rationale: str
    limitations: tuple[str, ...]
    supersedes_event_id: str | None = None

    def __post_init__(self) -> None:
        for field in (
            "event_id", "session_id", "material_id", "adjudicator_id",
            "outcome", "rationale",
        ):
            _required(getattr(self, field), field)
        if self.outcome not in {
            "supports_one_or_more_original_readings",
            "partial_field_resolution",
            "disagreement_remains_unresolved",
            "both_original_readings_rejected",
        }:
            raise ValueError("unsupported adjudication outcome")
        for field in ("considered_annotation_ids", "evidence_ids", "selected_annotation_ids", "limitations"):
            value = getattr(self, field)
            if not isinstance(value, tuple):
                raise ValueError(f"{field} must be a tuple")
            if field in {"considered_annotation_ids", "evidence_ids"} and not value:
                raise ValueError(f"{field} must not be empty")
            if len(set(value)) != len(value):
                raise ValueError(f"{field} must contain unique values")
            for item in value:
                _required(item, field[:-1])
        if not isinstance(self.field_decisions, tuple):
            raise ValueError("field_decisions must be a tuple")
        if self.outcome == "disagreement_remains_unresolved" and self.selected_annotation_ids:
            raise ValueError("unresolved adjudication cannot select an annotation")
        if self.outcome == "supports_one_or_more_original_readings" and not self.selected_annotation_ids:
            raise ValueError("supporting original readings requires selected_annotation_ids")
        if self.outcome == "both_original_readings_rejected" and self.selected_annotation_ids:
            raise ValueError("rejection of both readings cannot select an original annotation")
        if self.outcome == "partial_field_resolution" and not self.field_decisions:
            raise ValueError("partial resolution requires field_decisions")
        if self.supersedes_event_id is not None:
            _required(self.supersedes_event_id, "supersedes_event_id")


class AdjudicationLedger:
    """Append-only adjudication log attached to an independent annotation session."""

    def __init__(self, session: IndependentAnnotationSession) -> None:
        if not isinstance(session, IndependentAnnotationSession):
            raise ValueError("session must be an IndependentAnnotationSession")
        self._session = session
        self._events: list[AdjudicationEvent] = []
        self._event_ids: set[str] = set()

    @property
    def events(self) -> tuple[AdjudicationEvent, ...]:
        return tuple(self._events)

    def append(self, event: AdjudicationEvent) -> None:
        if not isinstance(event, AdjudicationEvent):
            raise ValueError("event must be an AdjudicationEvent")
        if event.event_id in self._event_ids:
            raise ValueError(f"duplicate adjudication event_id: {event.event_id}")
        if event.session_id != self._session.session_id:
            raise ValueError("adjudication belongs to a different session")
        if event.material_id != self._session.material_id:
            raise ValueError("adjudication belongs to different source material")
        known_annotations = {item.annotation_id for item in self._session._annotations}
        if not set(event.considered_annotation_ids).issubset(known_annotations):
            raise ValueError("adjudication cites unknown annotation IDs")
        if len(event.considered_annotation_ids) < 2:
            raise ValueError("adjudication requires at least two considered annotations")
        considered = [
            item for item in self._session._annotations
            if item.annotation_id in event.considered_annotation_ids
        ]
        if event.adjudicator_id in {item.annotator_id for item in considered}:
            raise ValueError("adjudication must be performed by an independent reviewer")
        if not set(event.selected_annotation_ids).issubset(set(event.considered_annotation_ids)):
            raise ValueError("selected annotations must be among those considered")
        known_evidence = {
            evidence_id
            for item in self._session._annotations
            for evidence_id in item.evidence_ids
        }
        if not set(event.evidence_ids).issubset(known_evidence):
            raise ValueError("adjudication cites evidence not present in the session annotations")
        for decision in event.field_decisions:
            if not set(decision.evidence_ids).issubset(known_evidence):
                raise ValueError("field adjudication cites evidence not present in the session annotations")
            if decision.outcome == "supports_annotation_value":
                considered_values = {
                    repr(getattr(item, decision.field)) for item in considered
                }
                if repr(decision.selected_value) not in considered_values:
                    raise ValueError("field decision selects a value not present in the considered annotations")
        if event.supersedes_event_id is None:
            if self._events:
                raise ValueError("later adjudication must explicitly supersede the latest event")
        else:
            if not self._events or event.supersedes_event_id != self._events[-1].event_id:
                raise ValueError("adjudication may supersede only the latest event in this ledger")
        self._events.append(event)
        self._event_ids.add(event.event_id)

    def export(self) -> dict[str, Any]:
        return {
            "schema": "grimoria.adjudication_ledger.v1",
            "session_id": self._session.session_id,
            "material_id": self._session.material_id,
            "original_annotations": [
                asdict(item) for item in self._session._annotations
            ],
            "adjudication_events": [
                asdict(event) for event in self._events
            ],
            "latest_adjudication_event_id": (
                self._events[-1].event_id if self._events else None
            ),
            "original_annotations_mutated": False,
            "append_only": True,
            "limitations": [
                "Adjudication records a reviewer's reasoned assessment; it does not establish historical truth.",
                "Evidence references are limited to evidence IDs supplied in the independent annotations.",
                "A later correction must be appended as a new event that supersedes the latest event.",
                "This in-memory ledger does not itself provide durable storage, cryptographic tamper evidence, or access control.",
            ],
        }
