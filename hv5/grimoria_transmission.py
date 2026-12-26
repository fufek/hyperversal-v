"""Cross-manuscript transmission research with explicit evidence provenance."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import json


class EvidenceKind(str, Enum):
    CATALOG_ATTESTATION = "catalog_attestation"
    VISUAL_OBSERVATION = "visual_observation"
    TEXTUAL_VARIANT = "textual_variant"
    CODICOLOGICAL_FEATURE = "codicological_feature"
    HISTORICAL_DOCUMENT = "historical_document"
    NEGATIVE_EVIDENCE = "negative_evidence"


class TransmissionHypothesis(str, Enum):
    DIRECT_COPY = "direct_copy"
    COMMON_ANCESTOR = "common_ancestor"
    INDEPENDENT_REUSE = "independent_reuse"
    SHARED_CONVENTION = "shared_convention"
    UNRESOLVED = "unresolved"


class ReviewStatus(str, Enum):
    UNREVIEWED = "unreviewed"
    REQUIRES_IMAGE_INSPECTION = "requires_image_inspection"
    REQUIRES_TEXTUAL_COLLATION = "requires_textual_collation"
    REVIEWED = "reviewed"


def _required(*values: str) -> None:
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError("required text fields must be non-empty strings")


def _optional_text(value: str, field_name: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")


def _text_tuple(value: tuple[str, ...], field_name: str) -> None:
    if not isinstance(value, tuple):
        raise ValueError(f"{field_name} must be a tuple")
    if any(not isinstance(item, str) or not item.strip() for item in value):
        raise ValueError(f"{field_name} must contain only non-empty strings")


@dataclass(frozen=True)
class Manuscript:
    manuscript_id: str
    shelfmark: str
    repository: str
    date_note: str
    date_basis: str
    description: str

    def __post_init__(self):
        _required(
            self.manuscript_id, self.shelfmark, self.repository,
            self.date_note, self.date_basis, self.description,
        )


@dataclass(frozen=True)
class Folio:
    folio_id: str
    manuscript_id: str
    folio_ref: str
    sequence_index: int | None = None
    quire_note: str = "unknown"
    layout_note: str = "not yet examined"

    def __post_init__(self):
        _required(self.folio_id, self.manuscript_id, self.folio_ref)
        _optional_text(self.quire_note, "quire_note")
        _optional_text(self.layout_note, "layout_note")
        if self.sequence_index is not None and (
            isinstance(self.sequence_index, bool)
            or not isinstance(self.sequence_index, int)
            or self.sequence_index < 0
        ):
            raise ValueError("sequence_index must be a non-negative integer or None")


@dataclass(frozen=True)
class EvidenceItem:
    evidence_id: str
    kind: EvidenceKind
    source_ref: str
    statement: str
    status: str = "reported"
    locator: str = ""
    limitations: tuple[str, ...] = ()

    def __post_init__(self):
        _required(self.evidence_id, self.source_ref, self.statement, self.status)
        _optional_text(self.locator, "locator")
        if not isinstance(self.kind, EvidenceKind):
            raise ValueError("kind must be an EvidenceKind")
        _text_tuple(self.limitations, "limitations")


@dataclass(frozen=True)
class IllustrationWitness:
    witness_id: str
    folio_id: str
    motif_label: str
    description: str
    image_uri: str = ""
    annotation_status: ReviewStatus = ReviewStatus.UNREVIEWED

    def __post_init__(self):
        _required(self.witness_id, self.folio_id, self.motif_label, self.description)
        _optional_text(self.image_uri, "image_uri")
        if not isinstance(self.annotation_status, ReviewStatus):
            raise ValueError("annotation_status must be a ReviewStatus")


@dataclass(frozen=True)
class Comparison:
    comparison_id: str
    left_witness_id: str
    right_witness_id: str
    visual_observations: tuple[str, ...] = ()
    textual_observations: tuple[str, ...] = ()
    layout_observations: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()
    status: ReviewStatus = ReviewStatus.UNREVIEWED

    def __post_init__(self):
        _required(self.comparison_id, self.left_witness_id, self.right_witness_id)
        if self.left_witness_id == self.right_witness_id:
            raise ValueError("comparison requires distinct witnesses")
        for name in (
            "visual_observations", "textual_observations",
            "layout_observations", "evidence_ids",
        ):
            _text_tuple(getattr(self, name), name)
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence_ids must not contain duplicates")
        if not isinstance(self.status, ReviewStatus):
            raise ValueError("status must be a ReviewStatus")


@dataclass(frozen=True)
class TransmissionAssessment:
    assessment_id: str
    comparison_id: str
    hypothesis: TransmissionHypothesis
    rationale: str
    supporting_evidence_ids: tuple[str, ...] = ()
    counter_evidence_ids: tuple[str, ...] = ()
    alternatives_considered: tuple[str, ...] = ()
    status: str = "provisional"

    def __post_init__(self):
        _required(self.assessment_id, self.comparison_id, self.rationale, self.status)
        if not isinstance(self.hypothesis, TransmissionHypothesis):
            raise ValueError("hypothesis must be a TransmissionHypothesis")
        for name in (
            "supporting_evidence_ids", "counter_evidence_ids",
            "alternatives_considered",
        ):
            _text_tuple(getattr(self, name), name)
        all_evidence_ids = self.supporting_evidence_ids + self.counter_evidence_ids
        if len(set(all_evidence_ids)) != len(all_evidence_ids):
            raise ValueError("assessment evidence IDs must be unique across both sides")


class TransmissionCorpus:
    """Append-only in-memory corpus; cross-links and record types are validated."""

    def __init__(self):
        self.manuscripts = {}
        self.folios = {}
        self.evidence = {}
        self.witnesses = {}
        self.comparisons = {}
        self.assessments = {}

    @staticmethod
    def _insert(store, key, value):
        _required(key)
        if key in store:
            raise ValueError(f"duplicate id: {key}")
        store[key] = value

    @staticmethod
    def _expect(item, expected_type):
        if not isinstance(item, expected_type):
            raise TypeError(f"expected {expected_type.__name__}")

    def add_manuscript(self, item):
        self._expect(item, Manuscript)
        self._insert(self.manuscripts, item.manuscript_id, item)

    def add_folio(self, item):
        self._expect(item, Folio)
        if item.manuscript_id not in self.manuscripts:
            raise ValueError("unknown manuscript")
        self._insert(self.folios, item.folio_id, item)

    def add_evidence(self, item):
        self._expect(item, EvidenceItem)
        self._insert(self.evidence, item.evidence_id, item)

    def add_witness(self, item):
        self._expect(item, IllustrationWitness)
        if item.folio_id not in self.folios:
            raise ValueError("unknown folio")
        self._insert(self.witnesses, item.witness_id, item)

    def add_comparison(self, item):
        self._expect(item, Comparison)
        if (
            item.left_witness_id not in self.witnesses
            or item.right_witness_id not in self.witnesses
        ):
            raise ValueError("unknown illustration witness")
        if any(eid not in self.evidence for eid in item.evidence_ids):
            raise ValueError("comparison references unknown evidence")
        self._insert(self.comparisons, item.comparison_id, item)

    def add_assessment(self, item):
        self._expect(item, TransmissionAssessment)
        if item.comparison_id not in self.comparisons:
            raise ValueError("unknown comparison")
        evidence_ids = item.supporting_evidence_ids + item.counter_evidence_ids
        if any(eid not in self.evidence for eid in evidence_ids):
            raise ValueError("assessment references unknown evidence")
        self._insert(self.assessments, item.assessment_id, item)

    def export(self):
        def encode(value):
            if isinstance(value, Enum):
                return value.value
            if isinstance(value, tuple):
                return [encode(item) for item in value]
            if isinstance(value, list):
                return [encode(item) for item in value]
            if isinstance(value, dict):
                return {key: encode(item) for key, item in value.items()}
            return value

        def rows(store):
            return [encode(asdict(store[key])) for key in sorted(store)]

        return {
            "schema": "grimoria.cross_manuscript_transmission.v1",
            "manuscripts": rows(self.manuscripts),
            "folios": rows(self.folios),
            "evidence": rows(self.evidence),
            "illustration_witnesses": rows(self.witnesses),
            "comparisons": rows(self.comparisons),
            "assessments": rows(self.assessments),
            "epistemic_limits": [
                "Catalogue correspondences are attestations, not independent visual inspection.",
                "Visual resemblance alone cannot establish direct copying or a common exemplar.",
                "Transmission assessments are provisional and cite supporting and counter-evidence.",
                "Unknown dates, folio order, quire structure and missing witnesses remain unknown.",
                "No aggregate similarity score is treated as probability or proof.",
            ],
        }

    def to_json(self):
        return json.dumps(self.export(), ensure_ascii=False, sort_keys=True, indent=2)
