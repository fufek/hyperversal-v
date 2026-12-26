"""Cross-manuscript symbol witness comparison for Grimoria.

This module compares reviewed textual attestations and contextual metadata. It
does not perform image recognition or decide semantic identity automatically.
Lexical overlap is reported as a transparent clue, never as semantic proof.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from itertools import combinations
from math import isfinite
from typing import Literal


CuratorDecision = Literal["same_meaning", "related_meaning", "different_meaning", "undetermined"]


@dataclass(frozen=True)
class SymbolWitness:
    witness_id: str
    manuscript_id: str
    symbol_label: str
    observed_form: str
    interpretation: str
    passage_reference: str
    source_id: str
    language: str
    tradition: str
    approximate_date: str
    cultural_context: str


@dataclass(frozen=True)
class WitnessComparison:
    left_witness_id: str
    right_witness_id: str
    label_similarity: float
    interpretation_overlap: float
    context_overlap: float
    shared_tradition: bool
    same_manuscript: bool
    signals: tuple[str, ...]
    review_status: Literal["requires_human_review"] = "requires_human_review"


@dataclass(frozen=True)
class CuratedInterpretation:
    comparison: WitnessComparison
    decision: CuratorDecision
    rationale: str
    supporting_source_ids: tuple[str, ...]
    counterexamples: tuple[str, ...]


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[^\W_]+", value.casefold(), flags=re.UNICODE))


def _overlap(left: str, right: str) -> float:
    a, b = _tokens(left), _tokens(right)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class ManuscriptComparisonSet:
    """Validated collection of symbol witnesses from distinct manuscripts."""

    def __init__(self) -> None:
        self.witnesses: dict[str, SymbolWitness] = {}

    def add_witness(self, witness: SymbolWitness) -> None:
        if not isinstance(witness, SymbolWitness):
            raise ValueError("witness must be a SymbolWitness")
        required = (
            witness.witness_id, witness.manuscript_id, witness.symbol_label,
            witness.observed_form, witness.interpretation, witness.passage_reference,
            witness.source_id, witness.language, witness.tradition,
            witness.approximate_date, witness.cultural_context,
        )
        if any(not isinstance(value, str) or not value.strip() for value in required):
            raise ValueError("all witness fields are required; use an explicit 'unknown' where needed")
        if witness.witness_id in self.witnesses:
            raise ValueError("duplicate witness_id")
        self.witnesses[witness.witness_id] = witness

    def compare(self, left_id: str, right_id: str) -> WitnessComparison:
        if left_id not in self.witnesses or right_id not in self.witnesses:
            raise ValueError("both witness IDs must exist")
        if left_id == right_id:
            raise ValueError("a witness cannot be compared with itself")
        left, right = self.witnesses[left_id], self.witnesses[right_id]
        if left.manuscript_id == right.manuscript_id:
            raise ValueError("cross-manuscript comparison requires distinct manuscripts")

        label_score = _overlap(left.symbol_label, right.symbol_label)
        interpretation_score = _overlap(left.interpretation, right.interpretation)
        context_score = _overlap(left.cultural_context, right.cultural_context)
        same_tradition = left.tradition.casefold() == right.tradition.casefold()
        signals = []
        if label_score:
            signals.append("lexical_label_overlap")
        if interpretation_score:
            signals.append("interpretation_word_overlap")
        if context_score:
            signals.append("context_word_overlap")
        if same_tradition:
            signals.append("same_declared_tradition")
        if left.language.casefold() != right.language.casefold():
            signals.append("different_languages")
        if left.approximate_date != right.approximate_date:
            signals.append("different_or_unaligned_date_metadata")
        if not signals:
            signals.append("no_simple_overlap_signal")
        return WitnessComparison(
            left_id, right_id, label_score, interpretation_score, context_score,
            same_tradition, False, tuple(signals),
        )

    def compare_all(self, *, max_pairs: int = 500) -> tuple[WitnessComparison, ...]:
        if isinstance(max_pairs, bool) or not isinstance(max_pairs, int) or max_pairs < 1:
            raise ValueError("max_pairs must be a positive integer")
        ids = sorted(self.witnesses)
        output = []
        for left_id, right_id in combinations(ids, 2):
            left, right = self.witnesses[left_id], self.witnesses[right_id]
            if left.manuscript_id == right.manuscript_id:
                continue
            output.append(self.compare(left_id, right_id))
            if len(output) >= max_pairs:
                break
        return tuple(output)

    def export(self) -> dict:
        return {
            "schema_version": "1.0",
            "kind": "grimoria-manuscript-comparisons",
            "witnesses": [vars(item) for item in self.witnesses.values()],
            "comparisons": [vars(item) for item in self.compare_all()],
            "limitations": [
                "Lexical overlap is not semantic equivalence.",
                "Observed form is a human transcription/description; no image recognition is performed.",
                "Dates and cultural labels are supplied metadata and may be uncertain.",
                "All cross-cultural semantic conclusions require source-critical human review.",
            ],
        }


def curate_comparison(
    comparison: WitnessComparison,
    *,
    decision: CuratorDecision,
    rationale: str,
    supporting_source_ids: tuple[str, ...],
    counterexamples: tuple[str, ...] = (),
) -> CuratedInterpretation:
    """Record a human-reviewed semantic judgment with its grounds and caveats."""
    if not isinstance(comparison, WitnessComparison):
        raise ValueError("comparison must be a WitnessComparison")
    if decision not in ("same_meaning", "related_meaning", "different_meaning", "undetermined"):
        raise ValueError("invalid curator decision")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("curator rationale is required")
    if not isinstance(supporting_source_ids, tuple) or not supporting_source_ids:
        raise ValueError("at least one supporting source ID is required")
    if any(not isinstance(item, str) or not item.strip() for item in supporting_source_ids):
        raise ValueError("supporting source IDs must be non-empty strings")
    if len(set(supporting_source_ids)) != len(supporting_source_ids):
        raise ValueError("supporting source IDs must be unique")
    if not isinstance(counterexamples, tuple) or any(
        not isinstance(item, str) or not item.strip() for item in counterexamples
    ):
        raise ValueError("counterexamples must be a tuple of non-empty strings")
    if decision == "same_meaning" and not counterexamples:
        raise ValueError("same_meaning requires an explicit counterexample review note")
    return CuratedInterpretation(
        comparison, decision, rationale, supporting_source_ids, counterexamples
    )
