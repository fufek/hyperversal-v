"""Typed, evidence-linked relations between manuscript text and image units.

This module validates curator-proposed relations. It does not infer relations
from proximity, visual similarity, OCR, or shared vocabulary.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


NODE_TYPES = {"text_unit", "image_region"}
RELATION_TYPES = {"illustrates", "adjacent_to", "refers_to", "shared_motif", "uncertain"}
RELATION_STATUSES = {"proposed", "human_reviewed", "disputed", "rejected"}
EVIDENCE_BASES = {
    "page_layout",
    "explicit_textual_reference",
    "explicit_caption",
    "independent_content_correspondence",
    "human_coded_motif",
    "insufficient_evidence",
    "ambiguous_layout",
    "ambiguous_reference",
    "ambiguous_caption",
    "competing_interpretations",
}


def _required(value: Any, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


@dataclass(frozen=True)
class ManuscriptContentNode:
    node_id: str
    node_type: str
    manuscript_id: str
    folio_locator: str
    anchor: str
    description: str = ""

    def __post_init__(self) -> None:
        for field in ("node_id", "manuscript_id", "folio_locator", "anchor"):
            _required(getattr(self, field), field)
        if self.node_type not in NODE_TYPES:
            raise ValueError(f"node_type must be one of {sorted(NODE_TYPES)}")
        if not isinstance(self.description, str):
            raise ValueError("description must be a string")


@dataclass(frozen=True)
class TextImageRelation:
    relation_id: str
    relation_type: str
    source_node_id: str
    target_node_id: str
    evidence_ids: tuple[str, ...]
    evidence_basis: str
    rationale: str
    status: str = "proposed"
    limitations: tuple[str, ...] = ()
    motif_key: str | None = None
    uncertainty_note: str | None = None
    proposed_relation_type: str | None = None
    unresolved_questions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field in (
            "relation_id", "source_node_id", "target_node_id",
            "evidence_basis", "rationale",
        ):
            _required(getattr(self, field), field)
        if self.relation_type not in RELATION_TYPES:
            raise ValueError(f"unsupported relation_type: {self.relation_type}")
        if self.status not in RELATION_STATUSES:
            raise ValueError(f"unsupported relation status: {self.status}")
        if self.evidence_basis not in EVIDENCE_BASES:
            raise ValueError(f"unsupported evidence_basis: {self.evidence_basis}")
        if not isinstance(self.evidence_ids, tuple) or not self.evidence_ids:
            raise ValueError("evidence_ids must be a non-empty tuple")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence_ids must be unique")
        for evidence_id in self.evidence_ids:
            _required(evidence_id, "evidence_id")
        if not isinstance(self.limitations, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.limitations
        ):
            raise ValueError("limitations must be a tuple of non-empty strings")
        if self.motif_key is not None:
            _required(self.motif_key, "motif_key")
        if not isinstance(self.unresolved_questions, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.unresolved_questions
        ):
            raise ValueError("unresolved_questions must be a tuple of non-empty strings")
        if self.uncertainty_note is not None:
            _required(self.uncertainty_note, "uncertainty_note")
        if self.proposed_relation_type is not None:
            if self.proposed_relation_type not in RELATION_TYPES - {"uncertain"}:
                raise ValueError("proposed_relation_type must name a non-uncertain relation")

        if self.relation_type == "uncertain":
            if self.uncertainty_note is None:
                raise ValueError("uncertain relations require uncertainty_note")
            if self.evidence_basis not in {
                "insufficient_evidence", "ambiguous_layout",
                "ambiguous_reference", "ambiguous_caption", "competing_interpretations",
            }:
                raise ValueError("uncertain relation requires an uncertainty evidence basis")
        else:
            if self.uncertainty_note is not None or self.proposed_relation_type is not None:
                raise ValueError("uncertainty fields are reserved for uncertain relations")

        if self.relation_type == "adjacent_to" and self.evidence_basis != "page_layout":
            raise ValueError("adjacent_to requires page_layout evidence")
        if self.relation_type == "refers_to" and self.evidence_basis != "explicit_textual_reference":
            raise ValueError("refers_to requires explicit_textual_reference evidence")
        if self.relation_type == "illustrates":
            if self.evidence_basis not in {
                "explicit_caption", "independent_content_correspondence",
            }:
                raise ValueError("illustrates requires direct textual or reviewed content evidence")
            if (
                self.evidence_basis == "independent_content_correspondence"
                and self.status != "human_reviewed"
            ):
                raise ValueError(
                    "independent content correspondence must be human_reviewed before illustrates is asserted"
                )
        if self.relation_type == "shared_motif":
            if self.evidence_basis != "human_coded_motif" or self.motif_key is None:
                raise ValueError("shared_motif requires human_coded_motif evidence and motif_key")
        elif self.motif_key is not None:
            raise ValueError("motif_key is only valid for shared_motif")


class TextImageRelationRegistry:
    """Small deterministic registry; no relation detection or semantic inference."""

    def __init__(self) -> None:
        self.nodes: dict[str, ManuscriptContentNode] = {}
        self.relations: dict[str, TextImageRelation] = {}

    def add_node(self, node: ManuscriptContentNode) -> None:
        if not isinstance(node, ManuscriptContentNode):
            raise ValueError("node must be a ManuscriptContentNode")
        if node.node_id in self.nodes:
            raise ValueError(f"duplicate node_id: {node.node_id}")
        self.nodes[node.node_id] = node

    def add_relation(self, relation: TextImageRelation) -> None:
        if not isinstance(relation, TextImageRelation):
            raise ValueError("relation must be a TextImageRelation")
        if relation.relation_id in self.relations:
            raise ValueError(f"duplicate relation_id: {relation.relation_id}")
        source = self.nodes.get(relation.source_node_id)
        target = self.nodes.get(relation.target_node_id)
        if source is None or target is None:
            raise ValueError("both relation endpoints must exist")
        if source.manuscript_id != target.manuscript_id and relation.relation_type != "shared_motif":
            raise ValueError("only shared_motif may compare nodes across manuscripts")
        if relation.relation_type == "adjacent_to":
            if source.folio_locator != target.folio_locator:
                raise ValueError("adjacent_to endpoints must be on the same folio")
            if {source.node_type, target.node_type} != {"text_unit", "image_region"}:
                raise ValueError("adjacent_to requires one text_unit and one image_region")
        elif relation.relation_type == "refers_to":
            if source.node_type != "text_unit" or target.node_type != "image_region":
                raise ValueError("refers_to direction must be text_unit -> image_region")
        elif relation.relation_type in {"illustrates", "shared_motif"}:
            if source.node_type != "image_region" or target.node_type != "text_unit":
                raise ValueError(f"{relation.relation_type} direction must be image_region -> text_unit")
        elif relation.relation_type == "uncertain":
            if source.node_type == target.node_type:
                raise ValueError("uncertain text-image relation requires one node of each type")
        self.relations[relation.relation_id] = relation

    def export(self) -> dict[str, Any]:
        return {
            "schema": "grimoria.text_image_relations.v1",
            "nodes": [
                asdict(self.nodes[key]) for key in sorted(self.nodes)
            ],
            "relations": [
                asdict(self.relations[key]) for key in sorted(self.relations)
            ],
            "limitations": [
                "Relations are curator-proposed records, not automatically detected facts.",
                "adjacent_to records layout only and does not imply illustration or reference.",
                "shared_motif records a human-coded motif comparison, not direct textual-image dependence or common-source proof.",
                "unresolved_questions can preserve open provenance questions without discarding an observed relation.",
                "illustrates requires explicit caption evidence or human-reviewed content correspondence.",
                "uncertain preserves unresolved relations without forcing a classification.",
                "No OCR, computer vision, semantic similarity, or historical transmission inference is performed.",
            ],
        }
