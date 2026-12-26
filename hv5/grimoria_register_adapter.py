"""Loss-preserving adapter from Grimoria's legacy CSV evidence register.

The adapter never upgrades legacy epistemic statuses. It preserves each
original row verbatim in metadata and assigns conservative new-schema defaults.
"""
from __future__ import annotations

import csv
import io
from typing import Any

from .grimoria_findings import ResearchFinding, ResearchSource

_TYPE_MAP = {
    "catalogue_attestation": "catalogue_claim",
    "catalogue_and_secondary_claim": "literature_claim",
    "printed_witness": "literature_claim",
    "visual_inspection": "visual_observation",
    "visual_comparison": "visual_observation",
    "descriptive_observation": "visual_observation",
    "pigment_layout": "visual_observation",
    "textual_context": "textual_observation",
    "extraction_workflow": "method_description",
    "source_access": "method_description",
    "repository_enquiry": "method_description",
    "access_audit": "method_description",
    "legacy_catalogue_lead": "catalogue_claim",
    "public_derivative_lead": "catalogue_claim",
    "source_identifier_audit": "method_description",
    "source_access_audit": "method_description",
    "retrieval_artifact": "method_description",
    "correspondence_group": "catalogue_claim",
    "digital_image_lead": "catalogue_claim",
}


def _scope(row: dict[str, str]) -> str:
    manuscript = (row.get("manuscript") or "unspecified").strip()
    folio = (row.get("folio_or_page") or "unspecified").strip()
    return f"legacy-register:{manuscript}:{folio}"


def adapt_register_csv(
    csv_text: str, *, imported_at: str
) -> tuple[list[ResearchSource], list[ResearchFinding]]:
    """Convert CSV rows to typed records without mutating their legacy status."""
    if not imported_at.strip():
        raise ValueError("imported_at must not be empty")
    reader = csv.DictReader(io.StringIO(csv_text))
    required = {
        "record_id", "record_type", "manuscript", "folio_or_page",
        "statement", "status", "evidence_basis", "source_url",
        "confidence_note", "limitations",
    }
    if reader.fieldnames is None or not required.issubset(reader.fieldnames):
        raise ValueError("register CSV is missing required columns")

    sources: list[ResearchSource] = []
    findings: list[ResearchFinding] = []
    seen: set[str] = set()
    for line_number, raw in enumerate(reader, start=2):
        row = {key: (value or "") for key, value in raw.items()}
        record_id = row["record_id"].strip()
        if not record_id:
            raise ValueError(f"empty record_id on CSV line {line_number}")
        if record_id in seen:
            raise ValueError(f"duplicate record_id: {record_id}")
        seen.add(record_id)
        if not row["statement"].strip():
            raise ValueError(f"empty statement for {record_id}")

        source_id = f"SRC-{record_id}"
        locator = row["source_url"].strip() or f"grimoria-register:{record_id}"
        sources.append(ResearchSource(
            source_id=source_id,
            title=f"Legacy evidence-register entry {record_id}",
            source_type=row["evidence_basis"].strip() or "unspecified_legacy_evidence",
            locator=locator,
            channel="internal_memory",
            status="metadata_recorded",
            discovered_at=imported_at,
            metadata={
                "legacy_record_id": record_id,
                "legacy_status": row["status"],
                "legacy_record_type": row["record_type"],
                "legacy_source_url": row["source_url"],
            },
        ))
        finding_type = _TYPE_MAP.get(row["record_type"], "hypothesis")
        findings.append(ResearchFinding(
            finding_id=record_id,
            claim=row["statement"],
            finding_type=finding_type,
            status="unreviewed",
            source_ids=(source_id,),
            method=row["record_type"] or "unspecified_legacy_method",
            scope_key=_scope(row),
            polarity="unknown",
            limitations=tuple(
                part.strip() for part in row["limitations"].split(";") if part.strip()
            ),
            confidence_note=row["confidence_note"],
            metadata={
                "legacy_row": row,
                "legacy_status": row["status"],
                "legacy_record_type": row["record_type"],
                "legacy_scope": {
                    "manuscript": row["manuscript"],
                    "folio_or_page": row["folio_or_page"],
                },
                "imported_at": imported_at,
            },
        ))
    return sources, findings
