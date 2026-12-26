"""Evidence-traceable symbolic graph composition for Grimoria.

The engine proposes new interpretive links by composing documented relations.
A generated idea is explicitly a hypothesis, never a recovered historical fact.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Callable, Literal


RelationKind = Literal["depicts", "associated_with", "transforms_into", "opposes",
                       "used_in", "derived_from", "interpreted_as", "co_occurs_with"]


@dataclass(frozen=True)
class SymbolNode:
    symbol_id: str
    label: str
    tradition: str
    source_id: str
    context: str


@dataclass(frozen=True)
class SymbolRelation:
    relation_id: str
    source_symbol: str
    target_symbol: str
    relation: RelationKind
    source_id: str
    passage_reference: str
    confidence: float
    note: str


@dataclass(frozen=True)
class SymbolicIdea:
    idea_id: str
    source_symbol: str
    target_symbol: str
    composed_relation: str
    derivation_relation_ids: tuple[str, str]
    source_ids: tuple[str, ...]
    hypothesis: str
    status: Literal["proposed"] = "proposed"


@dataclass(frozen=True)
class IdeaAssessment:
    novelty: float
    coherence: float
    testability: float
    rationale: str
    next_test: str


@dataclass(frozen=True)
class AssessedIdea:
    idea: SymbolicIdea
    assessment: IdeaAssessment
    exploratory_score: float
    interpretation: Literal["promising_for_review", "needs_revision", "insufficient_basis"]


class SymbolicGraph:
    """Small append-only symbol graph with explicit documentary provenance."""

    def __init__(self) -> None:
        self.symbols: dict[str, SymbolNode] = {}
        self.relations: dict[str, SymbolRelation] = {}

    def add_symbol(self, symbol: SymbolNode) -> None:
        if not isinstance(symbol, SymbolNode):
            raise ValueError("symbol must be a SymbolNode")
        fields = (symbol.symbol_id, symbol.label, symbol.tradition,
                  symbol.source_id, symbol.context)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("symbol fields must be non-empty strings")
        if symbol.symbol_id in self.symbols:
            raise ValueError("duplicate symbol_id")
        self.symbols[symbol.symbol_id] = symbol

    def add_relation(self, relation: SymbolRelation) -> None:
        if not isinstance(relation, SymbolRelation):
            raise ValueError("relation must be a SymbolRelation")
        fields = (relation.relation_id, relation.source_id,
                  relation.passage_reference, relation.note)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("relation provenance and note fields are required")
        if relation.relation_id in self.relations:
            raise ValueError("duplicate relation_id")
        if relation.source_symbol not in self.symbols or relation.target_symbol not in self.symbols:
            raise ValueError("relation endpoints must exist")
        if relation.source_symbol == relation.target_symbol:
            raise ValueError("self-relations are not supported")
        if relation.relation not in (
            "depicts", "associated_with", "transforms_into", "opposes", "used_in",
            "derived_from", "interpreted_as", "co_occurs_with"
        ):
            raise ValueError("unsupported relation kind")
        if (isinstance(relation.confidence, bool)
                or not isinstance(relation.confidence, (int, float))
                or not isfinite(relation.confidence)
                or not 0 <= relation.confidence <= 1):
            raise ValueError("confidence must be finite and between 0 and 1")
        self.relations[relation.relation_id] = relation

    def export(self) -> dict:
        return {
            "schema_version": "1.0",
            "kind": "grimoria-symbolic-graph",
            "symbols": [vars(item) for item in self.symbols.values()],
            "relations": [vars(item) for item in self.relations.values()],
            "limitations": [
                "Relations are human-reviewed documentary assertions, not universal meanings.",
                "Confidence is an input annotation, not a calibrated probability.",
                "Composed ideas are hypotheses and do not establish historical transmission or efficacy.",
            ],
        }


def _compose(first: SymbolRelation, second: SymbolRelation) -> str:
    """Name the proposed composition without pretending it is a source quotation."""
    if first.relation == second.relation:
        return f"composed_{first.relation}"
    return f"{first.relation}_then_{second.relation}"


def generate_symbolic_ideas(
    graph: SymbolicGraph, *, max_ideas: int = 100, minimum_confidence: float = 0.5
) -> tuple[SymbolicIdea, ...]:
    """Compose documented two-edge paths into bounded, traceable hypotheses."""
    if not isinstance(graph, SymbolicGraph):
        raise ValueError("graph must be a SymbolicGraph")
    if isinstance(max_ideas, bool) or not isinstance(max_ideas, int) or max_ideas < 1:
        raise ValueError("max_ideas must be a positive integer")
    if (isinstance(minimum_confidence, bool)
            or not isinstance(minimum_confidence, (int, float))
            or not isfinite(minimum_confidence)
            or not 0 <= minimum_confidence <= 1):
        raise ValueError("minimum_confidence must be between 0 and 1")

    relations = sorted(graph.relations.values(), key=lambda item: item.relation_id)
    outgoing: dict[str, list[SymbolRelation]] = {}
    existing_pairs = {(item.source_symbol, item.target_symbol) for item in relations}
    for item in relations:
        if item.confidence >= minimum_confidence:
            outgoing.setdefault(item.source_symbol, []).append(item)

    ideas = []
    seen = set()
    for first in relations:
        if first.confidence < minimum_confidence:
            continue
        for second in outgoing.get(first.target_symbol, []):
            if first.relation_id == second.relation_id:
                continue
            pair = (first.source_symbol, second.target_symbol)
            if pair[0] == pair[1] or pair in existing_pairs or pair in seen:
                continue
            seen.add(pair)
            left = graph.symbols[first.source_symbol]
            middle = graph.symbols[first.target_symbol]
            right = graph.symbols[second.target_symbol]
            relation_name = _compose(first, second)
            idea_id = f"idea:{first.relation_id}+{second.relation_id}"
            ideas.append(SymbolicIdea(
                idea_id=idea_id,
                source_symbol=first.source_symbol,
                target_symbol=second.target_symbol,
                composed_relation=relation_name,
                derivation_relation_ids=(first.relation_id, second.relation_id),
                source_ids=tuple(dict.fromkeys((first.source_id, second.source_id))),
                hypothesis=(
                    f"Explore whether {left.label} and {right.label} can be related "
                    f"through {middle.label}: {relation_name}. This is a new "
                    "interpretive hypothesis, not a historical attestation."
                ),
            ))
            if len(ideas) >= max_ideas:
                return tuple(ideas)
    return tuple(ideas)


Assessor = Callable[[SymbolicIdea], IdeaAssessment]


def assess_symbolic_idea(idea: SymbolicIdea, assessor: Assessor) -> AssessedIdea:
    """Apply a transparent human/research callback; score is triage, not truth."""
    if not isinstance(idea, SymbolicIdea) or not callable(assessor):
        raise ValueError("idea and callable assessor are required")
    result = assessor(idea)
    if not isinstance(result, IdeaAssessment):
        raise ValueError("assessor must return IdeaAssessment")
    scores = (result.novelty, result.coherence, result.testability)
    if any(isinstance(value, bool) or not isinstance(value, (int, float))
           or not isfinite(value) or not 0 <= value <= 1 for value in scores):
        raise ValueError("assessment scores must be finite values between 0 and 1")
    if not result.rationale.strip() or not result.next_test.strip():
        raise ValueError("assessment rationale and next_test are required")
    score = sum(scores) / 3
    if result.coherence >= 0.65 and result.testability >= 0.5:
        interpretation = "promising_for_review"
    elif result.coherence < 0.35 or result.testability < 0.25:
        interpretation = "insufficient_basis"
    else:
        interpretation = "needs_revision"
    return AssessedIdea(idea, result, score, interpretation)
