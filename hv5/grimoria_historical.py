"""Historical and esoteric manuscript research layer for Grimoria.

This module treats grimoires as primary historical sources. It separates
transcription, interpretation, historical assertions, and empirically testable
claims. It does not presume supernatural efficacy or turn hazardous recipes
into operational instructions.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Literal

from hv5.grimoria_knowledge import Claim, KnowledgeGraph, SourceRecord


ClaimDomain = Literal[
    "historical", "textual", "symbolic", "empirical", "supernatural", "procedural"
]
AssessmentStatus = Literal[
    "unassessed", "supported", "contradicted", "mixed", "inconclusive", "not_testable"
]


@dataclass(frozen=True)
class ManuscriptRecord:
    manuscript_id: str
    title: str
    attributed_author: str | None
    approximate_date: str | None
    language: str
    tradition: str | None
    repository: str | None
    shelfmark: str | None
    source_url: str | None
    transcription: str
    transcription_method: Literal["published_transcription", "human_transcription", "ocr", "unknown"]
    transcription_notes: str = ""


@dataclass(frozen=True)
class ManuscriptClaim:
    claim_id: str
    manuscript_id: str
    passage_reference: str
    claim_text: str
    domain: ClaimDomain
    testability_note: str
    assessment_status: AssessmentStatus = "unassessed"


@dataclass(frozen=True)
class ResearchLead:
    lead_id: str
    manuscript_id: str
    focus: Literal[
        "provenance", "dating", "authorship", "translation",
        "symbol_interpretation", "historical_context", "empirical_test"
    ]
    question: str
    required_evidence: tuple[str, ...]


def add_manuscript(graph: KnowledgeGraph, record: ManuscriptRecord) -> SourceRecord:
    """Register a manuscript transcription as a source, retaining provenance."""
    if not isinstance(graph, KnowledgeGraph):
        raise ValueError("graph must be a KnowledgeGraph")
    if not isinstance(record, ManuscriptRecord):
        raise ValueError("record must be a ManuscriptRecord")
    for field in ("manuscript_id", "title", "language", "transcription"):
        value = getattr(record, field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
    if record.transcription_method not in (
        "published_transcription", "human_transcription", "ocr", "unknown"
    ):
        raise ValueError("invalid transcription_method")
    source_id = f"manuscript:{record.manuscript_id}"
    content = record.transcription
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    source = SourceRecord(
        source_id=source_id,
        name=record.title,
        media_type="application/vnd.hyperversal.manuscript-transcription+text",
        digest_sha256=digest,
        content=content,
    )
    graph.add_source(source)
    graph.observations[source_id] = (
        source_id,
        "METADATA " + repr({
            "attributed_author": record.attributed_author,
            "approximate_date": record.approximate_date,
            "language": record.language,
            "tradition": record.tradition,
            "repository": record.repository,
            "shelfmark": record.shelfmark,
            "source_url": record.source_url,
            "transcription_method": record.transcription_method,
            "transcription_notes": record.transcription_notes,
        }) + "\\nTRANSCRIPTION\\n" + content,
    )
    return source


def validate_manuscript_claim(
    record: ManuscriptRecord, claim: ManuscriptClaim
) -> None:
    if claim.manuscript_id != record.manuscript_id:
        raise ValueError("claim manuscript_id does not match manuscript")
    if not claim.claim_id.strip() or not claim.claim_text.strip():
        raise ValueError("claim ID and text must be non-empty")
    if not claim.passage_reference.strip() or not claim.testability_note.strip():
        raise ValueError("passage reference and testability note are required")
    if claim.domain not in (
        "historical", "textual", "symbolic", "empirical", "supernatural", "procedural"
    ):
        raise ValueError("unknown claim domain")
    if claim.assessment_status not in (
        "unassessed", "supported", "contradicted", "mixed", "inconclusive", "not_testable"
    ):
        raise ValueError("unknown assessment status")
    if claim.domain == "supernatural" and claim.assessment_status == "supported":
        raise ValueError(
            "supernatural efficacy cannot be marked supported without an explicit "
            "operational definition and independently reproducible evidence"
        )



def register_manuscript_claim(
    graph: KnowledgeGraph, record: ManuscriptRecord, claim: ManuscriptClaim
) -> Claim:
    """Attach a reviewed manuscript claim to the shared Grimoria knowledge graph."""
    validate_manuscript_claim(record, claim)
    source_id = f"manuscript:{record.manuscript_id}"
    if source_id not in graph.sources:
        raise ValueError("manuscript must be ingested before registering claims")
    if claim.assessment_status != "unassessed":
        raise ValueError(
            "initial manuscript claims must enter the graph as unassessed; "
            "assessments require linked evidence records"
        )
    graph_claim = Claim(
        claim_id=claim.claim_id,
        text=f"[{claim.domain}; {claim.passage_reference}] {claim.claim_text}",
        source_ids=(source_id,),
    )
    graph.add_claim(graph_claim)
    return graph_claim


def research_leads(record: ManuscriptRecord) -> tuple[ResearchLead, ...]:
    """Produce baseline source-critical questions, not factual conclusions."""
    leads = []
    if not record.repository or not record.shelfmark or not record.source_url:
        leads.append(ResearchLead(
            f"{record.manuscript_id}:provenance", record.manuscript_id, "provenance",
            "Can the physical or catalogued source be independently located and verified?",
            ("catalogue record", "repository identifier", "shelfmark or stable source URL"),
        ))
    if not record.approximate_date:
        leads.append(ResearchLead(
            f"{record.manuscript_id}:dating", record.manuscript_id, "dating",
            "What is the defensible date range, and what evidence supports it?",
            ("codicological or bibliographic evidence", "dated references", "expert assessment"),
        ))
    if record.transcription_method in ("ocr", "unknown"):
        leads.append(ResearchLead(
            f"{record.manuscript_id}:transcription", record.manuscript_id, "translation",
            "Which parts of the transcription require comparison with the source image?",
            ("source image", "independent transcription", "uncertain-reading annotations"),
        ))
    if not record.attributed_author:
        leads.append(ResearchLead(
            f"{record.manuscript_id}:authorship", record.manuscript_id, "authorship",
            "Is authorship known, attributed, pseudonymous, or unresolved?",
            ("manuscript attribution", "historical catalogue", "independent scholarship"),
        ))
    leads.append(ResearchLead(
        f"{record.manuscript_id}:context", record.manuscript_id, "historical_context",
        "Which historical traditions, languages, and neighboring texts illuminate this work?",
        ("dated parallel sources", "specialist scholarship", "translation comparison"),
    ))
    return tuple(leads)


def claim_research_guidance(claim: ManuscriptClaim) -> tuple[str, ...]:
    """Return appropriate evidence standards for a declared claim domain."""
    guidance = {
        "historical": (
            "Compare independent dated primary sources.",
            "Check provenance, chronology, and transmission history.",
        ),
        "textual": (
            "Compare manuscript witnesses and critical editions.",
            "Record uncertain readings and translation alternatives.",
        ),
        "symbolic": (
            "Compare symbols in the relevant historical tradition.",
            "Keep interpretation distinct from the manuscript's literal wording.",
        ),
        "empirical": (
            "Define measurable outcomes before testing.",
            "Use controls, preregistered methods, and independent replication.",
            "Assess safety and legal constraints before any physical experiment.",
        ),
        "supernatural": (
            "Record the claim as a historical belief or reported experience.",
            "If testable, define observable outcomes and falsifiable predictions.",
            "Do not infer efficacy from symbolism, testimony, or historical popularity.",
        ),
        "procedural": (
            "Study the procedure as historical evidence before attempting reproduction.",
            "Screen for toxic, corrosive, flammable, biological, and other hazards.",
            "Do not operationalize hazardous instructions without qualified safety review.",
        ),
    }
    return guidance[claim.domain]
