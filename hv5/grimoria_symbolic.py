"""Symbolic dialogue and bounded synthesis for Grimoria.

Symbols are contextual cultural records, not universal constants or proof of
supernatural effects. Independent research lines exchange typed messages and
may propose new concepts while retaining source lineage and uncertainty.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Literal

from hv5.grimoria_knowledge import KnowledgeGraph


SymbolRole = Literal["principle", "process", "boundary", "relationship", "image", "unknown"]
ReviewStatus = Literal["unreviewed", "accepted_for_study", "rejected"]
MessageKind = Literal["symbol_record", "interpretation", "question", "critique", "synthesis_proposal"]


@dataclass(frozen=True)
class SymbolRecord:
    symbol_id: str
    glyph: str
    label: str
    tradition: str
    period: str
    source_id: str
    passage_reference: str
    literal_description: str
    role: SymbolRole
    constructive_values: tuple[str, ...] = ()


@dataclass(frozen=True)
class SymbolInterpretation:
    interpretation_id: str
    symbol_id: str
    researcher_id: str
    interpretation: str
    context: str
    confidence: float
    source_ids: tuple[str, ...]
    limitations: str
    review_status: ReviewStatus = "unreviewed"


@dataclass(frozen=True)
class DialogueMessage:
    message_id: str
    sender_id: str
    recipient_id: str
    kind: MessageKind
    subject_id: str
    body: str
    evidence_source_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class SymbolicConcept:
    concept_id: str
    name: str
    description: str
    parent_symbol_ids: tuple[str, ...]
    interpretation_ids: tuple[str, ...]
    synthesis_rule: str
    open_questions: tuple[str, ...]
    status: Literal["hypothesis", "under_review"] = "hypothesis"


class SymbolicCommons:
    """Append-only shared workspace for symbol records, dialogue and hypotheses."""

    def __init__(self, knowledge: KnowledgeGraph) -> None:
        if not isinstance(knowledge, KnowledgeGraph):
            raise ValueError("knowledge must be a KnowledgeGraph")
        self.knowledge = knowledge
        self.symbols: dict[str, SymbolRecord] = {}
        self.interpretations: dict[str, SymbolInterpretation] = {}
        self.messages: dict[str, DialogueMessage] = {}
        self.concepts: dict[str, SymbolicConcept] = {}

    def add_symbol(self, symbol: SymbolRecord) -> None:
        if not isinstance(symbol, SymbolRecord):
            raise ValueError("symbol must be a SymbolRecord")
        for field in ("symbol_id", "glyph", "label", "tradition", "period",
                      "source_id", "passage_reference", "literal_description"):
            value = getattr(symbol, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if symbol.symbol_id in self.symbols:
            raise ValueError("duplicate symbol_id")
        if symbol.source_id not in self.knowledge.sources:
            raise ValueError("symbol must reference an ingested source")
        if symbol.role not in ("principle", "process", "boundary", "relationship", "image", "unknown"):
            raise ValueError("invalid symbol role")
        if not isinstance(symbol.constructive_values, tuple) or any(
            not isinstance(value, str) or not value.strip()
            for value in symbol.constructive_values
        ):
            raise ValueError("constructive_values must be a tuple of non-empty strings")
        self.symbols[symbol.symbol_id] = symbol

    def add_interpretation(self, item: SymbolInterpretation) -> None:
        if not isinstance(item, SymbolInterpretation):
            raise ValueError("interpretation must be a SymbolInterpretation")
        if item.interpretation_id in self.interpretations:
            raise ValueError("duplicate interpretation_id")
        if item.symbol_id not in self.symbols:
            raise ValueError("interpretation references unknown symbol")
        for field in ("interpretation_id", "researcher_id", "interpretation", "context", "limitations"):
            value = getattr(item, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if isinstance(item.confidence, bool) or not isinstance(item.confidence, (int, float)):
            raise ValueError("confidence must be numeric")
        if not 0.0 <= item.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        if not isinstance(item.source_ids, tuple) or not item.source_ids:
            raise ValueError("interpretation requires source_ids")
        if len(set(item.source_ids)) != len(item.source_ids):
            raise ValueError("source_ids must be unique")
        if any(source_id not in self.knowledge.sources for source_id in item.source_ids):
            raise ValueError("interpretation references unknown source")
        if item.review_status not in ("unreviewed", "accepted_for_study", "rejected"):
            raise ValueError("invalid review status")
        self.interpretations[item.interpretation_id] = item

    def send(self, message: DialogueMessage) -> None:
        if not isinstance(message, DialogueMessage):
            raise ValueError("message must be a DialogueMessage")
        if message.message_id in self.messages:
            raise ValueError("duplicate message_id")
        for field in ("message_id", "sender_id", "recipient_id", "subject_id", "body"):
            value = getattr(message, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if message.sender_id == message.recipient_id:
            raise ValueError("sender and recipient must be different research lines")
        if message.kind not in (
            "symbol_record", "interpretation", "question", "critique", "synthesis_proposal"
        ):
            raise ValueError("invalid message kind")
        if not isinstance(message.evidence_source_ids, tuple):
            raise ValueError("evidence_source_ids must be a tuple")
        if any(source_id not in self.knowledge.sources for source_id in message.evidence_source_ids):
            raise ValueError("message references unknown evidence source")
        self.messages[message.message_id] = message

    def inbox(self, researcher_id: str) -> tuple[DialogueMessage, ...]:
        if not isinstance(researcher_id, str) or not researcher_id.strip():
            raise ValueError("researcher_id must be non-empty")
        return tuple(
            message for message in self.messages.values()
            if message.recipient_id == researcher_id
        )

    def propose_synthesis(
        self,
        *,
        concept_id: str,
        name: str,
        description: str,
        symbol_ids: tuple[str, ...],
        interpretation_ids: tuple[str, ...],
        synthesis_rule: str,
        open_questions: tuple[str, ...],
        minimum_independent_sources: int = 2,
    ) -> SymbolicConcept:
        """Create a reviewable hypothesis from distinct source traditions.

        The function never labels a synthesis as a rediscovered historical fact.
        It requires explicit source diversity and preserves all parent records.
        """
        if concept_id in self.concepts:
            raise ValueError("duplicate concept_id")
        for field, value in (("name", name), ("description", description),
                             ("synthesis_rule", synthesis_rule)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be non-empty")
        if not isinstance(symbol_ids, tuple) or len(symbol_ids) < 2:
            raise ValueError("synthesis requires at least two parent symbols")
        if len(set(symbol_ids)) != len(symbol_ids):
            raise ValueError("parent symbol IDs must be unique")
        if any(symbol_id not in self.symbols for symbol_id in symbol_ids):
            raise ValueError("synthesis references unknown symbol")
        if not isinstance(interpretation_ids, tuple) or not interpretation_ids:
            raise ValueError("synthesis requires reviewed interpretations")
        if len(set(interpretation_ids)) != len(interpretation_ids):
            raise ValueError("interpretation IDs must be unique")
        interpretations = []
        for interpretation_id in interpretation_ids:
            item = self.interpretations.get(interpretation_id)
            if item is None:
                raise ValueError("synthesis references unknown interpretation")
            if item.review_status != "accepted_for_study":
                raise ValueError("only interpretations accepted for study can be synthesized")
            if item.symbol_id not in symbol_ids:
                raise ValueError("interpretation does not belong to a parent symbol")
            interpretations.append(item)
        if {item.symbol_id for item in interpretations} != set(symbol_ids):
            raise ValueError("each parent symbol needs at least one reviewed interpretation")
        if (isinstance(minimum_independent_sources, bool)
                or not isinstance(minimum_independent_sources, int)
                or minimum_independent_sources < 2):
            raise ValueError("minimum_independent_sources must be an integer >= 2")
        source_ids = {source_id for item in interpretations for source_id in item.source_ids}
        if len(source_ids) < minimum_independent_sources:
            raise ValueError("insufficient independent source records")
        if not isinstance(open_questions, tuple) or not open_questions or any(
            not isinstance(question, str) or not question.strip()
            for question in open_questions
        ):
            raise ValueError("open_questions must contain at least one non-empty question")
        concept = SymbolicConcept(
            concept_id, name, description, symbol_ids, interpretation_ids,
            synthesis_rule, open_questions, "hypothesis",
        )
        self.concepts[concept_id] = concept
        return concept

    def export(self) -> dict:
        return {
            "schema_version": "1.0",
            "kind": "grimoria-symbolic-commons",
            "symbols": [vars(item) for item in self.symbols.values()],
            "interpretations": [vars(item) for item in self.interpretations.values()],
            "messages": [vars(item) for item in self.messages.values()],
            "concepts": [vars(item) for item in self.concepts.values()],
            "limitations": [
                "Symbol meanings are historically and culturally contextual, not universal constants.",
                "Confidence is a researcher's estimate, not a calibrated probability.",
                "Accepted for study does not mean proven true or endorsed as a practice.",
                "A synthesized concept is a new hypothesis, not proof of ancient origin or efficacy.",
                "Source records and message exchange are in-memory; durable synchronization is not implemented.",
            ],
        }
