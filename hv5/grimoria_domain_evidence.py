"""Domain-specific evidence payload validation for ResearchFinding records.

The common finding model owns provenance and epistemic status. These validators
check domain payload shape without interpreting scientific truth.
"""
from __future__ import annotations

from typing import Any

DOMAINS = {"general", "manuscript_studies", "molecular_biology"}
EVIDENCE_KINDS = {
    "source_claim",
    "catalogue_claim",
    "literature_claim",
    "database_annotation",
    "human_observation",
    "experimental_observation",
    "computational_prediction",
    "negative_result",
    "hypothesis",
    "method_description",
}
EVIDENCE_LEVELS = {
    "unassessed",
    "reported_by_source",
    "single_observation",
    "orthogonally_validated",
    "independently_replicated",
    "systematic_synthesis",
}


def _require(payload: dict[str, Any], fields: tuple[str, ...], domain: str) -> None:
    missing = [name for name in fields if payload.get(name) in (None, "", [], {})]
    if missing:
        raise ValueError(f"{domain} evidence missing required fields: {', '.join(missing)}")


def validate_domain_evidence(domain: str, evidence_kind: str, payload: dict[str, Any]) -> None:
    if domain not in DOMAINS:
        raise ValueError(f"unknown research domain: {domain}")
    if evidence_kind not in EVIDENCE_KINDS:
        raise ValueError(f"unknown evidence_kind: {evidence_kind}")
    if not isinstance(payload, dict):
        raise ValueError("domain_evidence must be a dictionary")

    if domain == "manuscript_studies" and evidence_kind in {
        "human_observation", "catalogue_claim", "literature_claim"
    }:
        _require(payload, ("witness_id", "locator", "feature_type"), domain)
        digest = payload.get("image_sha256")
        if digest is not None and (
            len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest.lower())
        ):
            raise ValueError("image_sha256 must be a 64-character SHA-256 hex digest")

    if domain == "molecular_biology" and evidence_kind in {
        "experimental_observation", "negative_result"
    }:
        _require(
            payload,
            ("target_id", "organism", "sample_or_dataset_id", "assay",
             "condition", "replicate_type", "replicate_count", "controls"),
            domain,
        )
        if payload["replicate_type"] not in {"biological", "technical", "not_applicable"}:
            raise ValueError("replicate_type must be biological, technical, or not_applicable")
        if not isinstance(payload["replicate_count"], int) or payload["replicate_count"] < 0:
            raise ValueError("replicate_count must be a non-negative integer")
        if not isinstance(payload["controls"], list):
            raise ValueError("controls must be a list")
        if evidence_kind == "negative_result" and not payload.get("detection_limit"):
            raise ValueError("negative_result requires detection_limit")

    if domain == "molecular_biology" and evidence_kind == "computational_prediction":
        _require(payload, ("target_id", "organism", "algorithm", "algorithm_version", "reference_version"), domain)
