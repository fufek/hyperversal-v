"""Source-grounded manuscript catalog and contextual symbol interpretation.

The catalog stores bibliographic facts separately from symbol interpretations.
Normalization creates transparent text/context features for retrieval; it does
not convert a symbol into a universal or supernatural numeric value.
"""
from __future__ import annotations

import json
import re
import hashlib
import unicodedata
from dataclasses import asdict, dataclass
from math import isfinite
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from hv5.symbolic_data import SymbolicDataGraph, SymbolicRecord, SymbolicRelation


ResourceKind = Literal["catalog", "digital_facsimile", "iiif_manifest", "edition", "transcription", "scholarly_study"]
InterpretationStatus = Literal["source_attested", "scholarly_interpretation", "curator_hypothesis", "unresolved"]


@dataclass(frozen=True)
class SourceResource:
    resource_id: str
    kind: ResourceKind
    title: str
    url: str
    access: Literal["open", "restricted", "catalog_only", "unknown"] = "unknown"
    rights_note: str = "Rights must be checked at the source."
    description: str = ""

    def __post_init__(self) -> None:
        _required(self.resource_id, "resource_id")
        _required(self.title, "title")
        _https_url(self.url)
        if self.kind not in ("catalog", "digital_facsimile", "iiif_manifest", "edition", "transcription", "scholarly_study"):
            raise ValueError("invalid resource kind")
        if self.access not in ("open", "restricted", "catalog_only", "unknown"):
            raise ValueError("invalid access value")


@dataclass(frozen=True)
class ManuscriptSource:
    source_id: str
    repository: str
    shelfmark: str
    title: str
    languages: tuple[str, ...]
    date_description: str
    date_start_year: int | None
    date_end_year: int | None
    material: str
    scope_note: str
    resources: tuple[SourceResource, ...]
    metadata_status: Literal["catalog_verified", "provisional"] = "catalog_verified"

    def __post_init__(self) -> None:
        for key in ("source_id", "repository", "shelfmark", "title", "date_description", "material", "scope_note"):
            _required(getattr(self, key), key)
        if not isinstance(self.languages, tuple) or not self.languages or any(not isinstance(x, str) or not x.strip() for x in self.languages):
            raise ValueError("languages must be a non-empty tuple of strings")
        if not isinstance(self.resources, tuple) or not self.resources or any(not isinstance(x, SourceResource) for x in self.resources):
            raise ValueError("resources must be a non-empty tuple of SourceResource")
        if (self.date_start_year is None) != (self.date_end_year is None):
            raise ValueError("date bounds must both be present or both be absent")
        if self.date_start_year is not None:
            if isinstance(self.date_start_year, bool) or isinstance(self.date_end_year, bool):
                raise ValueError("date bounds must be integers")
            if self.date_start_year > self.date_end_year:
                raise ValueError("date_start_year must not exceed date_end_year")
        if self.metadata_status not in ("catalog_verified", "provisional"):
            raise ValueError("invalid metadata status")


@dataclass(frozen=True)
class SymbolInterpretation:
    interpretation_id: str
    source_id: str
    folio_reference: str
    literal_form: str
    source_phrase: str
    attested_context: str
    proposed_meaning: str
    semantic_domain: str
    status: InterpretationStatus
    evidence_resource_id: str
    concept_id: str | None = None
    confidence: float | None = None
    rationale: str = ""

    def __post_init__(self) -> None:
        for key in ("interpretation_id", "source_id", "folio_reference", "literal_form", "source_phrase", "attested_context", "proposed_meaning", "semantic_domain", "evidence_resource_id"):
            _required(getattr(self, key), key)
        if self.status not in ("source_attested", "scholarly_interpretation", "curator_hypothesis", "unresolved"):
            raise ValueError("invalid interpretation status")
        if self.concept_id is not None:
            _required(self.concept_id, "concept_id")
        if self.confidence is not None:
            if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not isfinite(self.confidence) or not 0 <= self.confidence <= 1:
                raise ValueError("confidence must be finite and between 0 and 1")
        if not isinstance(self.rationale, str):
            raise ValueError("rationale must be a string")
        if self.concept_id and self.status not in ("source_attested", "scholarly_interpretation"):
            raise ValueError("a controlled concept ID requires source-attested or scholarly status")


@dataclass(frozen=True)
class SymbolFeatureVector:
    interpretation_id: str
    normalized_form: str
    unicode_codepoints: tuple[str, ...]
    lexical_tokens: tuple[str, ...]
    context_tokens: tuple[str, ...]
    concept_ids: tuple[str, ...]
    date_start_year: int | None
    date_end_year: int | None
    source_id: str
    semantic_status: str


@dataclass(frozen=True)
class NumericSymbolVector:
    interpretation_id: str
    vocabulary_digest: str
    vocabulary: tuple[str, ...]
    values: tuple[float, ...]
    date_start_year: float | None
    date_end_year: float | None
    encoding_note: str = "one-hot lexical/context/concept features; dates are separate normalized metadata"


@dataclass(frozen=True)
class SimilarityBreakdown:
    left_id: str
    right_id: str
    score: float
    components: dict[str, float | None]
    weights_used: dict[str, float]
    interpretation: str = "retrieval score only; not a semantic identity judgment"


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _https_url(value: str) -> None:
    _required(value, "url")
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("resource URL must be an absolute HTTPS URL")


def _tokens(value: str) -> tuple[str, ...]:
    return tuple(sorted(set(re.findall(r"[^\W_]+", value.casefold(), flags=re.UNICODE))))


class ManuscriptSourceCatalog:
    """Append-only, locally curated index of externally verifiable manuscript records."""

    def __init__(self) -> None:
        self.sources: dict[str, ManuscriptSource] = {}
        self.interpretations: dict[str, SymbolInterpretation] = {}

    def add_source(self, source: ManuscriptSource) -> None:
        if not isinstance(source, ManuscriptSource):
            raise ValueError("source must be a ManuscriptSource")
        if source.source_id in self.sources:
            raise ValueError(f"duplicate source_id: {source.source_id}")
        self.sources[source.source_id] = source

    def add_interpretation(self, interpretation: SymbolInterpretation) -> None:
        if not isinstance(interpretation, SymbolInterpretation):
            raise ValueError("interpretation must be a SymbolInterpretation")
        if interpretation.interpretation_id in self.interpretations:
            raise ValueError(f"duplicate interpretation_id: {interpretation.interpretation_id}")
        if interpretation.source_id not in self.sources:
            raise ValueError("interpretation source must exist in the catalog")
        source = self.sources[interpretation.source_id]
        resource_ids = {item.resource_id for item in source.resources}
        if interpretation.evidence_resource_id not in resource_ids:
            raise ValueError("evidence resource must belong to the cited manuscript record")
        self.interpretations[interpretation.interpretation_id] = interpretation

    def feature_vector(self, interpretation_id: str) -> SymbolFeatureVector:
        item = self.interpretations[interpretation_id]
        source = self.sources[item.source_id]
        normalized = unicodedata.normalize("NFC", item.literal_form)
        codepoints = tuple(f"U+{ord(char):04X}" for char in normalized)
        # Concept IDs are included only for source-attested or scholarly interpretations.
        concepts = (item.concept_id,) if item.concept_id and item.status in ("source_attested", "scholarly_interpretation") else ()
        return SymbolFeatureVector(
            item.interpretation_id,
            normalized,
            codepoints,
            _tokens(normalized),
            _tokens(item.attested_context + " " + item.source_phrase),
            concepts,
            source.date_start_year,
            source.date_end_year,
            item.source_id,
            item.status,
        )

    def numeric_vocabulary(self) -> tuple[str, ...]:
        """Build a deterministic, corpus-specific vocabulary for interpretable vectors."""
        features: set[str] = set()
        for interpretation_id in sorted(self.interpretations):
            vector = self.feature_vector(interpretation_id)
            features.update(f"form:{token}" for token in vector.lexical_tokens)
            features.update(f"context:{token}" for token in vector.context_tokens)
            features.update(f"concept:{concept}" for concept in vector.concept_ids)
        return tuple(sorted(features))

    def numeric_vector(
        self, interpretation_id: str, *, vocabulary: tuple[str, ...] | None = None
    ) -> NumericSymbolVector:
        """Encode a symbol as an auditable one-hot vector; no hidden semantic scalar."""
        features = self.feature_vector(interpretation_id)
        vocabulary = self.numeric_vocabulary() if vocabulary is None else vocabulary
        if not isinstance(vocabulary, tuple) or any(not isinstance(x, str) or not x for x in vocabulary):
            raise ValueError("vocabulary must be a tuple of non-empty feature names")
        if len(set(vocabulary)) != len(vocabulary):
            raise ValueError("vocabulary features must be unique")
        active = (
            {f"form:{token}" for token in features.lexical_tokens}
            | {f"context:{token}" for token in features.context_tokens}
            | {f"concept:{concept}" for concept in features.concept_ids}
        )
        values = tuple(1.0 if feature in active else 0.0 for feature in vocabulary)
        digest = hashlib.sha256("\\n".join(vocabulary).encode("utf-8")).hexdigest()
        date_start = features.date_start_year / 3000.0 if features.date_start_year is not None else None
        date_end = features.date_end_year / 3000.0 if features.date_end_year is not None else None
        return NumericSymbolVector(
            interpretation_id, digest, vocabulary, values, date_start, date_end
        )

    def compare_interpretations(self, left_id: str, right_id: str) -> SimilarityBreakdown:
        left, right = self.feature_vector(left_id), self.feature_vector(right_id)
        if left_id == right_id:
            raise ValueError("an interpretation cannot be compared with itself")

        def jaccard(a: tuple[str, ...], b: tuple[str, ...]) -> float | None:
            if not a or not b:
                return None
            aa, bb = set(a), set(b)
            return len(aa & bb) / len(aa | bb)

        form = jaccard(left.lexical_tokens, right.lexical_tokens)
        context = jaccard(left.context_tokens, right.context_tokens)
        concept = jaccard(left.concept_ids, right.concept_ids)
        chronology: float | None = None
        if None not in (left.date_start_year, left.date_end_year, right.date_start_year, right.date_end_year):
            lspan = (left.date_start_year, left.date_end_year)
            rspan = (right.date_start_year, right.date_end_year)
            overlap = max(0, min(lspan[1], rspan[1]) - max(lspan[0], rspan[0]) + 1)
            union = max(lspan[1], rspan[1]) - min(lspan[0], rspan[0]) + 1
            chronology = overlap / union

        raw = {"form": form, "context": context, "concept": concept, "chronology": chronology}
        defaults = {"form": 0.20, "context": 0.40, "concept": 0.30, "chronology": 0.10}
        available = {key: value for key, value in raw.items() if value is not None}
        total_weight = sum(defaults[key] for key in available)
        if not available or total_weight <= 0:
            score = 0.0
            used = {}
        else:
            used = {key: defaults[key] / total_weight for key in available}
            score = sum(float(available[key]) * used[key] for key in available)
        return SimilarityBreakdown(left_id, right_id, score, raw, used)

    def export(self) -> dict:
        return {
            "schema": "grimoria.source-catalog.v1",
            "sources": [
                {
                    **{k: v for k, v in asdict(source).items() if k != "resources"},
                    "resources": [asdict(resource) for resource in source.resources],
                }
                for source in sorted(self.sources.values(), key=lambda x: x.source_id)
            ],
            "interpretations": [asdict(x) for x in sorted(self.interpretations.values(), key=lambda x: x.interpretation_id)],
            "limitations": [
                "Catalog entries are curated metadata transcribed from the cited institutional or scholarly record; they are not a live archive synchronization.",
                "A catalog record does not imply that every folio is digitized or that a full transcription is available.",
                "A source-attested phrase does not automatically identify the exact visual glyph or its universal meaning.",
                "Unicode normalization preserves text representation, not manuscript ductus, ink, layout, or image geometry.",
                "Similarity scores are transparent retrieval aids, not probabilities, semantic proofs, or measures of occult or physical force.",
                "Concept IDs are assigned only to source-attested or scholarly interpretations; unresolved meanings remain unnormalized.",
            ],
        }

    def to_symbolic_graph(self, graph: SymbolicDataGraph, *, experiment_id: str) -> None:
        if not isinstance(graph, SymbolicDataGraph):
            raise ValueError("graph must be a SymbolicDataGraph")
        _required(experiment_id, "experiment_id")
        for source in sorted(self.sources.values(), key=lambda x: x.source_id):
            record_id = f"manuscript-source:{source.source_id}"
            if record_id in {x["record_id"] for x in graph.export()["records"]}:
                continue
            graph.add_record(SymbolicRecord(
                record_id=record_id,
                role="source",
                payload={
                    "repository": source.repository,
                    "shelfmark": source.shelfmark,
                    "title": source.title,
                    "languages": list(source.languages),
                    "date_description": source.date_description,
                    "date_start_year": source.date_start_year,
                    "date_end_year": source.date_end_year,
                    "material": source.material,
                    "scope_note": source.scope_note,
                    "resources": [asdict(x) for x in source.resources],
                },
                source_ids=(source.source_id,),
                experiment_id=experiment_id,
                epistemic_status=source.metadata_status,
                limitations=("Metadata remains linked to external catalog records; digital availability is resource-specific.",),
            ))
        for item in sorted(self.interpretations.values(), key=lambda x: x.interpretation_id):
            record_id = f"symbol-interpretation:{item.interpretation_id}"
            if record_id in {x["record_id"] for x in graph.export()["records"]}:
                continue
            role = "claim" if item.status in ("source_attested", "scholarly_interpretation") else "hypothesis"
            graph.add_record(SymbolicRecord(
                record_id=record_id,
                role=role,
                payload=asdict(item),
                source_ids=(item.source_id,),
                experiment_id=experiment_id,
                epistemic_status=item.status,
                limitations=("Meaning is contextual to the cited folio and source phrase; no universal symbol mapping is asserted.",),
            ))
            graph.add_relation(SymbolicRelation(
                f"symbol-source:{item.interpretation_id}",
                record_id,
                f"manuscript-source:{item.source_id}",
                "derived_from",
                f"Interpretation evidence resource: {item.evidence_resource_id}; folio {item.folio_reference}.",
            ))


def load_catalog_json(path: str | Path) -> ManuscriptSourceCatalog:
    """Load a checked-in, human-curated catalog JSON file."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    catalog = ManuscriptSourceCatalog()
    for raw in payload["sources"]:
        resources = tuple(SourceResource(**item) for item in raw.pop("resources"))
        raw["languages"] = tuple(raw["languages"])
        catalog.add_source(ManuscriptSource(**raw, resources=resources))
    for raw in payload.get("interpretations", []):
        catalog.add_interpretation(SymbolInterpretation(**raw))
    return catalog
