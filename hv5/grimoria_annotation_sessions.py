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
