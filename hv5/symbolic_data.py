"""Symbolic envelopes for transporting heterogeneous laboratory data.

Symbols encode record roles and relations. They do not encode truth or occult force.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any
import json

from hv5.research_parameters import ResearchParameter, SYMBOLS

ROLE_SYMBOLS = {
    "source": SYMBOLS["source"],
    "observation": SYMBOLS["observation"],
    "measurement": SYMBOLS["measurement"],
    "hypothesis": SYMBOLS["hypothesis"],
    "claim": SYMBOLS["assessment"],
    "inference": SYMBOLS["inference"],
    "result": SYMBOLS["synthesis"],
    "limitation": SYMBOLS["limitation"],
}
RELATION_SYMBOLS = {
    "derived_from": "⌁",
    "supports": "⊕",
    "contradicts": "⊘",
    "resembles": "≈",
    "differs_from": "≠",
    "related_to": "↔",
    "precedes": "⧖",
}

@dataclass(frozen=True)
class SymbolicRecord:
    record_id: str
    role: str
    payload: Any
    source_ids: tuple[str, ...]
    experiment_id: str
    epistemic_status: str
    limitations: tuple[str, ...] = ()

    def __post_init__(self):
        for field_name in ("record_id", "role", "experiment_id", "epistemic_status"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if self.role not in ROLE_SYMBOLS:
            raise ValueError(f"unknown symbolic role: {self.role}")
        if not isinstance(self.source_ids, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.source_ids):
            raise ValueError("source_ids must be a tuple of non-empty strings")
        if not isinstance(self.limitations, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.limitations):
            raise ValueError("limitations must be a tuple of non-empty strings")

    @property
    def symbol(self) -> str:
        return ROLE_SYMBOLS[self.role]

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id, "symbol": self.symbol, "role": self.role,
            "payload": self.payload, "source_ids": list(self.source_ids),
            "experiment_id": self.experiment_id, "epistemic_status": self.epistemic_status,
            "limitations": list(self.limitations),
        }

@dataclass(frozen=True)
class SymbolicRelation:
    relation_id: str
    source_record_id: str
    target_record_id: str
    relation: str
    note: str = ""

    def __post_init__(self):
        for field_name in ("relation_id", "source_record_id", "target_record_id", "relation"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if self.relation not in RELATION_SYMBOLS:
            raise ValueError(f"unknown relation: {self.relation}")
        if self.source_record_id == self.target_record_id:
            raise ValueError("self-relations are not allowed")
        if not isinstance(self.note, str):
            raise ValueError("note must be a string")

    @property
    def symbol(self) -> str:
        return RELATION_SYMBOLS[self.relation]

    def to_dict(self) -> dict[str, str]:
        return {
            "relation_id": self.relation_id, "symbol": self.symbol,
            "source_record_id": self.source_record_id,
            "target_record_id": self.target_record_id,
            "relation": self.relation, "note": self.note,
        }

class SymbolicDataGraph:
    """Append-only in-memory graph for all laboratory record types."""
    def __init__(self) -> None:
        self._records: dict[str, SymbolicRecord] = {}
        self._relations: dict[str, SymbolicRelation] = {}

    def add_record(self, record: SymbolicRecord) -> None:
        if record.record_id in self._records:
            raise ValueError(f"duplicate record_id: {record.record_id}")
        self._records[record.record_id] = record

    def add_parameter(self, parameter: ResearchParameter) -> SymbolicRecord:
        record = SymbolicRecord(
            record_id=parameter.parameter_id,
            role="measurement" if parameter.status == "measured" else
                 "observation" if parameter.status == "observed" else
                 "hypothesis" if parameter.status == "hypothesis" else "result",
            payload=parameter.to_dict(),
            source_ids=parameter.source_ids,
            experiment_id=parameter.parent_experiment,
            epistemic_status=parameter.status,
            limitations=parameter.limitations,
        )
        self.add_record(record)
        return record

    def add_relation(self, relation: SymbolicRelation) -> None:
        if relation.relation_id in self._relations:
            raise ValueError(f"duplicate relation_id: {relation.relation_id}")
        if relation.source_record_id not in self._records or relation.target_record_id not in self._records:
            raise ValueError("relation endpoints must already exist")
        self._relations[relation.relation_id] = relation

    def export(self) -> dict[str, Any]:
        return {
            "schema": "hyperversal.symbolic-data-graph.v1",
            "role_symbols": [{"role": role, "symbol": glyph} for role, glyph in ROLE_SYMBOLS.items()],
            "relation_symbols": [{"relation": role, "symbol": glyph} for role, glyph in RELATION_SYMBOLS.items()],
            "records": [self._records[key].to_dict() for key in sorted(self._records)],
            "relations": [self._relations[key].to_dict() for key in sorted(self._relations)],
            "limitations": [
                "Symbols are laboratory labels, not proof of meaning, truth, causation, or historical transmission.",
                "Payloads retain their original epistemic status and limitations.",
                "Graph storage is in-memory and does not provide durable provenance or digital signatures.",
                "Relation labels are recorded assertions; they are not independently verified by this graph.",
            ],
        }

    def to_json(self) -> str:
        return json.dumps(self.export(), ensure_ascii=False, sort_keys=True, indent=2)
