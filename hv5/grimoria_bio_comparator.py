"""Conservative comparison rules for molecular-biology expression findings.

This module classifies comparability; it does not establish biological truth.
It never infers relationships from claim prose or gene symbols alone.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .grimoria_findings import ResearchFinding


@dataclass(frozen=True)
class BiologyComparison:
    relation: str
    comparable: bool
    rationale: tuple[str, ...]
    differing_fields: tuple[str, ...] = ()


_EXPERIMENTAL = {"experimental_observation", "negative_result"}
_DIRECTIONS = {"up", "down", "no_change"}


def _payload(finding: ResearchFinding) -> dict[str, Any]:
    finding.validate()
    if finding.domain != "molecular_biology":
        raise ValueError("both findings must belong to molecular_biology")
    return finding.domain_evidence


def compare_expression_findings(left: ResearchFinding, right: ResearchFinding) -> BiologyComparison:
    """Compare two expression records using explicit context and assay fields.

    Results are candidate relations only. Agreement/contradiction candidates
    refer to reported direction, not proof.
    """
    a, b = _payload(left), _payload(right)
    kinds = {left.evidence_kind, right.evidence_kind}

    if "computational_prediction" in kinds and kinds & _EXPERIMENTAL:
        return BiologyComparison(
            "prediction_vs_experiment", False,
            ("A computational prediction and an experimental result are different evidence kinds.",),
        )
    if not kinds <= _EXPERIMENTAL:
        return BiologyComparison(
            "evidence_kind_mismatch", False,
            ("The pair is not two experimental expression findings.",),
        )

    required = ("target_id", "organism", "tissue", "condition", "assay",
                "normalization", "reference_version", "effect_direction")
    missing = tuple(
        f"{side}.{field}" for side, payload in (("left", a), ("right", b))
        for field in required if payload.get(field) in (None, "")
    )
    if missing:
        return BiologyComparison(
            "insufficient_context", False,
            ("Required expression-comparison fields are missing; the comparator abstains.",),
            missing,
        )

    scope_fields = ("target_id", "organism", "tissue", "condition")
    scope_diffs = tuple(field for field in scope_fields if a[field] != b[field])
    if scope_diffs:
        return BiologyComparison(
            "scope_mismatch", False,
            ("The records concern different biological targets or experimental contexts.",),
            scope_diffs,
        )

    method_diffs = tuple(field for field in ("assay",) if a[field] != b[field])
    if method_diffs:
        return BiologyComparison(
            "method_difference", False,
            ("Different assay methods are not directly pooled by this comparator.",),
            method_diffs,
        )

    technical_diffs = tuple(
        field for field in ("normalization", "reference_version") if a[field] != b[field]
    )
    if technical_diffs:
        return BiologyComparison(
            "measurement_incompatibility", False,
            ("Normalization or reference versions differ; expression directions are not compared.",),
            technical_diffs,
        )

    da, db = a["effect_direction"], b["effect_direction"]
    if da not in _DIRECTIONS or db not in _DIRECTIONS:
        return BiologyComparison(
            "insufficient_effect", False,
            ("Effect direction must be up, down, or no_change; no inference is made.",),
        )
    if left.evidence_kind == "negative_result" or right.evidence_kind == "negative_result":
        return BiologyComparison(
            "negative_result_requires_detection_context", False,
            ("A negative result requires explicit detection-limit interpretation before directional comparison.",),
        )
    if da == db:
        return BiologyComparison(
            "agreement_candidate", True,
            ("Target, organism, tissue, condition, assay, normalization and reference match.",
             "Reported effect directions agree; this is not a truth or replication claim."),
        )
    return BiologyComparison(
        "contradiction_candidate", True,
        ("Target, organism, tissue, condition, assay, normalization and reference match.",
         "Reported effect directions differ; inspect uncertainty, controls and study quality."),
    )
