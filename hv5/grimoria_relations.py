"""Deterministic, explainable relations between structured research findings.

No semantic/NLP inference is performed. Relations are emitted only when
explicit keys and fields support them. The engine never asserts historical
dependence or truth of a claim.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from itertools import combinations
from typing import Iterable
import json

from .grimoria_findings import ResearchFinding


@dataclass(frozen=True)
class FindingRelation:
    relation_id: str
    relation_type: str
    finding_ids: tuple[str, ...]
    rule_id: str
    rationale: str
    evidence_fields: tuple[str, ...]
    limitations: tuple[str, ...] = ()


def _relation_id(kind: str, ids: tuple[str, ...], rule: str) -> str:
    return f"{kind}:{rule}:" + ":".join(sorted(ids))


def detect_relations(findings: Iterable[ResearchFinding]) -> list[FindingRelation]:
    """Return stable, deterministic relations from explicit structured fields."""
    records = sorted(findings, key=lambda item: item.finding_id)
    for record in records:
        record.validate()
    if len({item.finding_id for item in records}) != len(records):
        raise ValueError("finding_id values must be unique")

    output: list[FindingRelation] = []
    for left, right in combinations(records, 2):
        ids = tuple(sorted((left.finding_id, right.finding_id)))

        # Same explicit proposition, same scope, opposite explicit polarity.
        if (
            left.assertion_key
            and left.assertion_key == right.assertion_key
            and left.scope_key == right.scope_key
            and left.polarity in {"positive", "negative"}
            and right.polarity in {"positive", "negative"}
            and left.polarity != right.polarity
        ):
            output.append(FindingRelation(
                _relation_id("contradiction", ids, "R-ASSERTION-POLARITY"),
                "contradiction", ids, "R-ASSERTION-POLARITY",
                "The records share an explicit assertion_key and scope_key but state opposite polarities.",
                ("assertion_key", "scope_key", "polarity"),
                ("This is a structured-record conflict, not proof that either source is wrong.",),
            ))
        elif (
            left.assertion_key
            and left.assertion_key == right.assertion_key
            and left.scope_key == right.scope_key
            and left.polarity == right.polarity
            and left.polarity in {"positive", "negative"}
        ):
            output.append(FindingRelation(
                _relation_id("agreement", ids, "R-ASSERTION-POLARITY"),
                "agreement", ids, "R-ASSERTION-POLARITY",
                "The records share an explicit assertion_key, scope_key and polarity.",
                ("assertion_key", "scope_key", "polarity"),
                ("Agreement does not establish source independence or truth.",),
            ))

        if left.scope_key != right.scope_key and left.assertion_key and left.assertion_key == right.assertion_key:
            output.append(FindingRelation(
                _relation_id("scope_mismatch", ids, "R-SCOPE-DIFF"),
                "scope_mismatch", ids, "R-SCOPE-DIFF",
                "The records refer to the same explicit assertion_key but use different scope_key values.",
                ("assertion_key", "scope_key"),
                ("Do not classify this alone as a contradiction.",),
            ))

        if left.method != right.method:
            output.append(FindingRelation(
                _relation_id("method_difference", ids, "R-METHOD-DIFF"),
                "method_difference", ids, "R-METHOD-DIFF",
                "The records declare different methods.",
                ("method",),
                ("Different methods do not necessarily produce incompatible results.",),
            ))

        for parent, child in ((left, right), (right, left)):
            if parent.finding_id in child.depends_on:
                output.append(FindingRelation(
                    _relation_id("dependency", (parent.finding_id, child.finding_id), "R-EXPLICIT-DEPENDENCY"),
                    "dependency", (parent.finding_id, child.finding_id),
                    "R-EXPLICIT-DEPENDENCY",
                    f"{child.finding_id} explicitly declares dependence on {parent.finding_id}.",
                    ("depends_on",),
                    ("This records a declared dependency; it does not independently verify it.",),
                ))

        for record in (left, right):
            if record.missing_evidence:
                output.append(FindingRelation(
                    _relation_id("gap", (record.finding_id,), "R-MISSING-EVIDENCE"),
                    "gap", (record.finding_id,), "R-MISSING-EVIDENCE",
                    f"{record.finding_id} explicitly lists evidence that is still missing.",
                    ("missing_evidence",),
                    ("A declared evidence gap is not proof that the evidence does not exist.",),
                ))

    # Stable deduplication (e.g. repeated one-record gap emitted in pair loop).
    unique = {item.relation_id: item for item in output}
    return [unique[key] for key in sorted(unique)]


def relations_to_json(relations: Iterable[FindingRelation]) -> str:
    return json.dumps(
        [asdict(item) for item in sorted(relations, key=lambda value: value.relation_id)],
        ensure_ascii=False, sort_keys=True, indent=2,
    )
