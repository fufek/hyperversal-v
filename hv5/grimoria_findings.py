"""Structured research findings with explicit provenance and epistemic status.

This module deliberately does not infer claims from prose. Extraction from new
publications is a separate, reviewable step; only structured records enter the
relation engine. Domain-specific payloads are validated separately.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any
import json

from .grimoria_domain_evidence import (
    DOMAINS, EVIDENCE_KINDS, EVIDENCE_LEVELS, validate_domain_evidence,
)

SOURCE_CHANNELS = {"internal_memory", "external_discovery"}
SOURCE_STATUSES = {
    "discovered", "metadata_recorded", "retrieved", "access_restricted",
    "unavailable", "reviewed", "rejected",
}
FINDING_TYPES = {
    "literature_claim", "catalogue_claim", "visual_observation",
    "textual_observation", "experimental_result", "negative_result",
    "hypothesis", "method_description",
}
FINDING_STATUSES = {
    "unreviewed", "source_verified", "extracted", "corroborated",
    "contested", "rejected", "superseded",
}
POLARITIES = {"positive", "negative", "neutral", "unknown"}


@dataclass(frozen=True)
class ResearchSource:
    source_id: str
    title: str
    source_type: str
    locator: str
    channel: str
    status: str
    discovered_at: str
    accessed_at: str | None = None
    authors: tuple[str, ...] = ()
    publication_date: str | None = None
    doi: str | None = None
    repository: str | None = None
    content_sha256: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        for name in ("source_id", "title", "source_type", "locator", "discovered_at"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} must not be empty")
        if self.channel not in SOURCE_CHANNELS:
            raise ValueError(f"unknown source channel: {self.channel}")
        if self.status not in SOURCE_STATUSES:
            raise ValueError(f"unknown source status: {self.status}")
        if self.content_sha256 is not None:
            value = self.content_sha256.lower()
            if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ValueError("content_sha256 must be a 64-character SHA-256 hex digest")


@dataclass(frozen=True)
class ResearchFinding:
    finding_id: str
    claim: str
    finding_type: str
    status: str
    source_ids: tuple[str, ...]
    method: str
    scope_key: str
    assertion_key: str | None = None
    polarity: str = "unknown"
    depends_on: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    confidence_note: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    # Backward-compatible shared model extensions.
    domain: str = "general"
    evidence_kind: str = "source_claim"
    evidence_level: str = "unassessed"
    domain_evidence: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        for name in ("finding_id", "claim", "method", "scope_key"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} must not be empty")
        if self.finding_type not in FINDING_TYPES:
            raise ValueError(f"unknown finding_type: {self.finding_type}")
        if self.status not in FINDING_STATUSES:
            raise ValueError(f"unknown finding status: {self.status}")
        if self.polarity not in POLARITIES:
            raise ValueError(f"unknown polarity: {self.polarity}")
        if not self.source_ids:
            raise ValueError("a finding must cite at least one source")
        if self.assertion_key and self.polarity == "unknown":
            raise ValueError("assertion_key requires an explicit polarity")
        if self.evidence_level not in EVIDENCE_LEVELS:
            raise ValueError(f"unknown evidence_level: {self.evidence_level}")
        validate_domain_evidence(self.domain, self.evidence_kind, self.domain_evidence)


def finding_to_json(finding: ResearchFinding) -> str:
    finding.validate()
    return json.dumps(asdict(finding), ensure_ascii=False, sort_keys=True, indent=2)


def source_to_json(source: ResearchSource) -> str:
    source.validate()
    return json.dumps(asdict(source), ensure_ascii=False, sort_keys=True, indent=2)
