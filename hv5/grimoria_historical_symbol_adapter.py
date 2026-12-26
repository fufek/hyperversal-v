"""Bridge historical symbol witnesses into the laboratory symbolic data graph.

Historical glyphs remain literal source observations. The envelope glyph (for
example ◉ or △) describes the record's role and is never substituted for the
historical sign itself. Similarity scores remain review signals, not meanings.
"""
from __future__ import annotations

from typing import Any

from hv5.grimoria_manuscript_comparison import (
    CuratedInterpretation,
    SymbolWitness,
    WitnessComparison,
)
from hv5.symbolic_data import SymbolicDataGraph, SymbolicRecord, SymbolicRelation


def _records(graph: SymbolicDataGraph) -> dict[str, dict[str, Any]]:
    return {item["record_id"]: item for item in graph.export()["records"]}


def _relations(graph: SymbolicDataGraph) -> dict[str, dict[str, Any]]:
    return {item["relation_id"]: item for item in graph.export()["relations"]}


def ingest_symbol_witness(
    graph: SymbolicDataGraph,
    witness: SymbolWitness,
    *,
    experiment_id: str,
) -> SymbolicRecord:
    """Add a source node and a human-described witness without semantic inference."""
    if not isinstance(graph, SymbolicDataGraph):
        raise ValueError("graph must be a SymbolicDataGraph")
    if not isinstance(witness, SymbolWitness):
        raise ValueError("witness must be a SymbolWitness")
    if not isinstance(experiment_id, str) or not experiment_id.strip():
        raise ValueError("experiment_id must be a non-empty string")

    record_id = f"historical-witness:{witness.witness_id}"
    source_record_id = f"historical-source:{witness.source_id}"
    existing = _records(graph)
    if record_id in existing:
        raise ValueError(f"duplicate historical witness: {witness.witness_id}")

    if source_record_id not in existing:
        graph.add_record(SymbolicRecord(
            record_id=source_record_id,
            role="source",
            payload={"source_id": witness.source_id, "manuscript_id": witness.manuscript_id},
            source_ids=(witness.source_id,),
            experiment_id=experiment_id,
            epistemic_status="source_reference",
            limitations=("Source identity is supplied metadata; this adapter does not verify the archive record.",),
        ))

    record = SymbolicRecord(
        record_id=record_id,
        role="observation",
        payload={
            "witness_id": witness.witness_id,
            "manuscript_id": witness.manuscript_id,
            "historical_glyph": witness.observed_form,
            "historical_label": witness.symbol_label,
            "transcribed_interpretation": witness.interpretation,
            "passage_reference": witness.passage_reference,
            "language": witness.language,
            "tradition": witness.tradition,
            "approximate_date": witness.approximate_date,
            "cultural_context": witness.cultural_context,
            "envelope_role_symbol": "◉",
        },
        source_ids=(witness.source_id,),
        experiment_id=experiment_id,
        epistemic_status="human_described_observation",
        limitations=(
            "historical_glyph preserves a human-supplied transcription or description, not an image recognition result.",
            "envelope_role_symbol labels the data record and is distinct from historical_glyph.",
            "The supplied interpretation is not verified by ingestion.",
        ),
    )
    graph.add_record(record)
    relation_id = f"witness-source:{witness.witness_id}"
    graph.add_relation(SymbolicRelation(
        relation_id, record_id, source_record_id, "derived_from",
        "Provenance link from a human-described witness to its declared source ID.",
    ))
    return record


def add_comparison_candidate(
    graph: SymbolicDataGraph,
    comparison: WitnessComparison,
    *,
    experiment_id: str,
) -> SymbolicRecord:
    """Store a bounded lexical/context comparison as a hypothesis for review."""
    if not isinstance(comparison, WitnessComparison):
        raise ValueError("comparison must be a WitnessComparison")
    records = _records(graph)
    left_id = f"historical-witness:{comparison.left_witness_id}"
    right_id = f"historical-witness:{comparison.right_witness_id}"
    if left_id not in records or right_id not in records:
        raise ValueError("both witness records must be ingested before comparison")
    candidate_id = f"historical-comparison:{comparison.left_witness_id}:{comparison.right_witness_id}"
    if candidate_id in records:
        raise ValueError(f"duplicate comparison candidate: {candidate_id}")

    left_sources = tuple(records[left_id]["source_ids"])
    right_sources = tuple(records[right_id]["source_ids"])
    source_ids = tuple(dict.fromkeys(left_sources + right_sources))
    candidate = SymbolicRecord(
        record_id=candidate_id,
        role="hypothesis",
        payload={
            "left_witness_id": comparison.left_witness_id,
            "right_witness_id": comparison.right_witness_id,
            "label_similarity": comparison.label_similarity,
            "interpretation_overlap": comparison.interpretation_overlap,
            "context_overlap": comparison.context_overlap,
            "shared_declared_tradition": comparison.shared_tradition,
            "signals": list(comparison.signals),
            "review_status": "requires_human_review",
        },
        source_ids=source_ids,
        experiment_id=experiment_id,
        epistemic_status="candidate_comparison_not_semantic_verdict",
        limitations=(
            "Lexical overlap and shared metadata do not establish equivalent meaning, common origin, or transmission.",
            "Every comparison requires source-critical human review.",
        ),
    )
    graph.add_record(candidate)
    for side, witness_record_id in (("left", left_id), ("right", right_id)):
        relation_id = f"comparison-input:{comparison.left_witness_id}:{comparison.right_witness_id}:{side}"
        graph.add_relation(SymbolicRelation(
            relation_id, candidate_id, witness_record_id, "derived_from",
            f"Comparison input ({side}); no semantic identity is asserted.",
        ))
    return candidate


def record_curated_interpretation(
    graph: SymbolicDataGraph,
    curated: CuratedInterpretation,
    *,
    experiment_id: str,
) -> SymbolicRecord:
    """Persist a curator's interpretation with source checks and counterexamples."""
    if not isinstance(curated, CuratedInterpretation):
        raise ValueError("curated must be a CuratedInterpretation")
    comparison = curated.comparison
    candidate_id = f"historical-comparison:{comparison.left_witness_id}:{comparison.right_witness_id}"
    records = _records(graph)
    if candidate_id not in records:
        raise ValueError("comparison candidate must be recorded before its curation")

    available_sources = set(records[candidate_id]["source_ids"])
    if not set(curated.supporting_source_ids).issubset(available_sources):
        raise ValueError("supporting sources must belong to the compared witness records")

    record_id = f"historical-curation:{comparison.left_witness_id}:{comparison.right_witness_id}"
    if record_id in records:
        raise ValueError(f"duplicate curated interpretation: {record_id}")
    record = SymbolicRecord(
        record_id=record_id,
        role="claim",
        payload={
            "decision": curated.decision,
            "rationale": curated.rationale,
            "supporting_source_ids": list(curated.supporting_source_ids),
            "counterexamples": list(curated.counterexamples),
            "comparison_candidate_id": candidate_id,
            "review_status": "human_curated_interpretation",
        },
        source_ids=curated.supporting_source_ids,
        experiment_id=experiment_id,
        epistemic_status="human_curated_interpretation_not_automatically_verified",
        limitations=(
            "A curator decision is a documented interpretation, not an automated fact.",
            "Counterexamples and supporting sources must be reviewed in their historical context.",
        ),
    )
    graph.add_record(record)
    graph.add_relation(SymbolicRelation(
        f"curation-basis:{comparison.left_witness_id}:{comparison.right_witness_id}",
        record_id, candidate_id, "derived_from",
        "Curated interpretation records the review of this comparison candidate.",
    ))
    return record
