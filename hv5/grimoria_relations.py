"""Deterministic, explainable relations between structured research findings.

Relations require explicit comparable identifiers. The engine does not infer
semantic similarity, truth, or historical dependence from prose.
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
    """Return stable relations only where explicit fields justify comparison."""
    records = sorted(findings, key=lambda item: item.finding_id)
    for record in records:
        record.validate()
    if len({item.finding_id for item in records}) != len(records):
        raise ValueError("finding_id values must be unique")

    output: list[FindingRelation] = []

    # A gap is a property of one finding and must be detected even in a
    # one-record dataset (not only as a side effect of pairwise comparison).
    for record in records:
        if record.missing_evidence:
            output.append(FindingRelation(
                _relation_id("gap", (record.finding_id,), "R-MISSING-EVIDENCE"),
                "gap", (record.finding_id,), "R-MISSING-EVIDENCE",
                f"{record.finding_id} explicitly lists evidence that is still missing.",
                ("missing_evidence",),
                ("A declared evidence gap is not proof that the evidence does not exist.",),
            ))

    for left, right in combinations(records, 2):
        ids = tuple(sorted((left.finding_id, right.finding_id)))
        same_assertion = bool(left.assertion_key and left.assertion_key == right.assertion_key)
        same_scope = left.scope_key == right.scope_key

        if same_assertion and same_scope:
            if (
                left.polarity in {"positive", "negative"}
                and right.polarity in {"positive", "negative"}
                and left.polarity != right.polarity
            ):
                output.append(FindingRelation(
                    _relation_id("contradiction", ids, "R-ASSERTION-POLARITY"),
                    "contradiction", ids, "R-ASSERTION-POLARITY",
                    "Same explicit assertion and scope have opposite polarities.",
                    ("assertion_key", "scope_key", "polarity"),
                    ("Structured conflict only; neither source is thereby disproved.",),
                ))
            elif left.polarity == right.polarity and left.polarity in {"positive", "negative"}:
                output.append(FindingRelation(
                    _relation_id("agreement", ids, "R-ASSERTION-POLARITY"),
                    "agreement", ids, "R-ASSERTION-POLARITY",
                    "Same explicit assertion, scope and polarity.",
                    ("assertion_key", "scope_key", "polarity"),
                    ("Agreement does not establish truth or source independence.",),
                ))
            if left.method != right.method:
                output.append(FindingRelation(
                    _relation_id("method_difference", ids, "R-METHOD-DIFF"),
                    "method_difference", ids, "R-METHOD-DIFF",
                    "Comparable findings for the same assertion and scope declare different methods.",
                    ("assertion_key", "scope_key", "method"),
                    ("Different methods do not necessarily produce incompatible results.",),
                ))
        elif same_assertion and not same_scope:
            output.append(FindingRelation(
                _relation_id("scope_mismatch", ids, "R-SCOPE-DIFF"),
                "scope_mismatch", ids, "R-SCOPE-DIFF",
                "Same explicit assertion is recorded for different scopes.",
                ("assertion_key", "scope_key"),
                ("Do not classify this alone as a contradiction.",),
            ))

        for parent, child in ((left, right), (right, left)):
            if parent.finding_id in child.depends_on:
                output.append(FindingRelation(
                    _relation_id("dependency", (parent.finding_id, child.finding_id), "R-EXPLICIT-DEPENDENCY"),
                    "dependency", (parent.finding_id, child.finding_id),
                    "R-EXPLICIT-DEPENDENCY",
                    f"{child.finding_id} explicitly declares dependence on {parent.finding_id}.",
                    ("depends_on",),
                    ("Declared dependency; not independently verified.",),
                ))

    unique = {item.relation_id: item for item in output}
    return [unique[key] for key in sorted(unique)]


def relations_to_json(relations: Iterable[FindingRelation]) -> str:
    return json.dumps(
        [asdict(item) for item in sorted(relations, key=lambda value: value.relation_id)],
        ensure_ascii=False, sort_keys=True, indent=2,
    )
