"""Deterministic candidate research-problem generation from explicit relations.

This module emits reviewable prompts, not discoveries or conclusions. It does
not search literature, infer claims from prose, or assess novelty.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
from typing import Iterable
import json

from .grimoria_findings import ResearchFinding, ResearchSource
from .grimoria_relations import FindingRelation, detect_relations


@dataclass(frozen=True)
class ResearchProblemCandidate:
    candidate_id: str
    question: str
    trigger_relation_id: str
    relation_type: str
    finding_ids: tuple[str, ...]
    source_ids: tuple[str, ...]
    source_channels: tuple[str, ...]
    rule_id: str
    rationale: str
    testability: tuple[str, ...]
    falsification_criteria: tuple[str, ...]
    alternative_explanations: tuple[str, ...]
    limitations: tuple[str, ...]
    novelty_status: str = "unassessed"
    epistemic_status: str = "candidate_not_discovery"


_TEMPLATES = {
    "agreement": (
        "Are these agreeing reports independent corroborations, or do they share an upstream source?",
        ("Trace source genealogy and methods.", "Check whether the reports rely on independent observations."),
        ("The reports are shown to derive from the same upstream source or transcription."),
        ("Agreement is not proof of truth or source independence.",),
    ),
    "contradiction": (
        "What explains the opposing reported results for the same explicitly identified claim and scope?",
        ("Re-extract the cited passages or measurements.", "Compare methods, dates, controls and source context."),
        ("A source correction or coding correction removes the apparent polarity difference."),
        ("A structured contradiction does not disprove either source.",),
    ),
    "scope_mismatch": (
        "Does the reported relationship persist across the distinct scopes recorded for this claim?",
        ("Define the scope variables that differ.", "Collect comparable observations in both scopes."),
        ("A controlled comparison finds the relationship is confined to one scope."),
        ("Different scopes are not contradictory evidence by themselves.",),
    ),
    "method_difference": (
        "Does the declared methodological difference account for variation in these otherwise comparable findings?",
        ("Reconstruct both methods and their measurement assumptions.", "Compare using a pre-registered common protocol where feasible."),
        ("A controlled method comparison finds no material method-dependent difference."),
        ("Different methods do not necessarily imply incompatible results.",),
    ),
    "dependency": (
        "Is the declared dependency between these findings supported by independently traceable evidence?",
        ("Inspect the cited dependency chain.", "Seek independent source or data lineage evidence."),
        ("Source or data lineage shows no dependency, or the declared link is corrected."),
        ("The input relation records a declared dependency, not a verified one.",),
    ),
    "gap": (
        "What evidence would resolve the explicitly recorded missing-evidence item?",
        ("Specify the missing evidence and a retrieval or observation protocol.", "Record access restrictions and failed retrieval attempts."),
        ("The specified evidence is retrieved and reviewed, or the gap is shown to be inapplicable."),
        ("A declared gap does not prove that the evidence does not exist.",),
    ),
}


def generate_problem_candidates(
    findings: Iterable[ResearchFinding],
    sources: Iterable[ResearchSource],
    relations: Iterable[FindingRelation] | None = None,
) -> list[ResearchProblemCandidate]:
    records = list(findings)
    for finding in records:
        finding.validate()
    by_id = {finding.finding_id: finding for finding in records}
    if len(by_id) != len(records):
        raise ValueError("finding_id values must be unique")

    source_records = list(sources)
    for source in source_records:
        source.validate()
    source_by_id = {source.source_id: source for source in source_records}
    if len(source_by_id) != len(source_records):
        raise ValueError("source_id values must be unique")

    detected = list(relations) if relations is not None else detect_relations(records)
    output = []
    for relation in sorted(detected, key=lambda item: item.relation_id):
        if relation.relation_type not in _TEMPLATES:
            continue
        missing_ids = sorted(set(relation.finding_ids) - set(by_id))
        if missing_ids:
            raise ValueError(f"relation references unknown findings: {', '.join(missing_ids)}")
        selected = [by_id[fid] for fid in relation.finding_ids]
        ineligible_findings = sorted(
            item.finding_id for item in selected
            if item.status not in {"source_verified", "extracted", "corroborated", "contested"}
        )
        if ineligible_findings:
            raise ValueError(f"candidate findings are not reviewed: {', '.join(ineligible_findings)}")
        source_ids = tuple(sorted({sid for item in selected for sid in item.source_ids}))
        absent_sources = sorted(set(source_ids) - set(source_by_id))
        if absent_sources:
            raise ValueError(f"candidate sources are not registered: {', '.join(absent_sources)}")
        unreviewed = sorted(sid for sid in source_ids if source_by_id[sid].status != "reviewed")
        if unreviewed:
            raise ValueError(f"candidate sources are not reviewed: {', '.join(unreviewed)}")
        source_channels = tuple(sorted({source_by_id[sid].channel for sid in source_ids}))
        question, tests, falsifiers, safeguards = _TEMPLATES[relation.relation_type]
        identity = "|".join((relation.relation_id, *relation.finding_ids, *source_ids))
        candidate_id = "RPC-" + sha256(identity.encode("utf-8")).hexdigest()[:16]
        limitations = tuple(sorted({
            *relation.limitations,
            *(limitation for item in selected for limitation in item.limitations),
        }))
        output.append(ResearchProblemCandidate(
            candidate_id=candidate_id,
            question=question,
            trigger_relation_id=relation.relation_id,
            relation_type=relation.relation_type,
            finding_ids=tuple(relation.finding_ids),
            source_ids=source_ids,
            source_channels=source_channels,
            rule_id=relation.rule_id,
            rationale=relation.rationale,
            testability=tests,
            falsification_criteria=falsifiers,
            alternative_explanations=safeguards,
            limitations=limitations,
        ))
    return output


def candidates_to_json(candidates: Iterable[ResearchProblemCandidate]) -> str:
    return json.dumps(
        [asdict(item) for item in sorted(candidates, key=lambda value: value.candidate_id)],
        ensure_ascii=False, sort_keys=True, indent=2,
    )
