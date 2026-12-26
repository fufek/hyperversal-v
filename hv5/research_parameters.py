"""Traceable research parameters with a neutral laboratory symbol vocabulary.

The glyphs in this module are project notation, not historical or occult claims.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Mapping
import json

SYMBOLS: dict[str, str] = {
    "source": "⟡", "observation": "◉", "measurement": "⊙",
    "hypothesis": "△", "similarity": "≈", "difference": "≠",
    "relation": "↔", "inference": "∴", "assessment": "⚖",
    "refuted": "⊘", "uncertainty": "?", "provenance": "⌁",
    "chronology": "⧖", "synthesis": "⊕", "reproducible": "⟳",
    "limitation": "⚑",
}
STATUSES = {"observed", "measured", "hypothesis", "supported", "contradicted",
            "inconclusive", "not_testable", "synthetic_example"}

def _nonempty(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")

@dataclass(frozen=True)
class ResearchParameter:
    """One typed, traceable datum that can be passed to later experiments."""
    parameter_id: str
    name: str
    value: Any
    unit: str
    method: str
    source_ids: tuple[str, ...]
    parent_experiment: str
    status: str
    symbol: str
    confidence: float | None = None
    uncertainty: str = "unknown"
    reproducibility: str = "not_assessed"
    limitations: tuple[str, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("parameter_id", "name", "unit", "method", "parent_experiment", "symbol"):
            _nonempty(getattr(self, name), name)
        if self.status not in STATUSES:
            raise ValueError(f"status must be one of {sorted(STATUSES)}")
        if self.symbol not in SYMBOLS.values():
            raise ValueError("symbol must belong to the laboratory symbol vocabulary")
        if not isinstance(self.source_ids, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.source_ids):
            raise ValueError("source_ids must be a tuple of non-empty strings")
        if not isinstance(self.limitations, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.limitations):
            raise ValueError("limitations must be a tuple of non-empty strings")
        if self.confidence is not None:
            if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not isfinite(self.confidence) or not 0 <= self.confidence <= 1:
                raise ValueError("confidence must be a finite number in [0, 1]")
        if isinstance(self.value, float) and not isfinite(self.value):
            raise ValueError("numeric value must be finite")
        if self.reproducibility not in {"not_assessed", "reproduced", "not_reproduced", "partially_reproduced"}:
            raise ValueError("invalid reproducibility status")
        if not isinstance(self.uncertainty, str) or not self.uncertainty.strip():
            raise ValueError("uncertainty must be a non-empty string")

    def to_dict(self) -> dict[str, Any]:
        return {
            "parameter_id": self.parameter_id, "symbol": self.symbol,
            "name": self.name, "value": self.value, "unit": self.unit,
            "method": self.method, "source_ids": list(self.source_ids),
            "parent_experiment": self.parent_experiment, "status": self.status,
            "confidence": self.confidence, "uncertainty": self.uncertainty,
            "reproducibility": self.reproducibility,
            "limitations": list(self.limitations), "metadata": dict(self.metadata),
        }

class ParameterRegistry:
    """Append-only in-memory registry; export is deterministic and JSON-safe."""
    def __init__(self) -> None:
        self._parameters: dict[str, ResearchParameter] = {}

    def add(self, parameter: ResearchParameter) -> None:
        if parameter.parameter_id in self._parameters:
            raise ValueError(f"duplicate parameter_id: {parameter.parameter_id}")
        self._parameters[parameter.parameter_id] = parameter

    def get(self, parameter_id: str) -> ResearchParameter:
        try:
            return self._parameters[parameter_id]
        except KeyError as exc:
            raise KeyError(f"unknown parameter_id: {parameter_id}") from exc

    def export(self) -> dict[str, Any]:
        return {
            "schema": "hyperversal.research-parameters.v1",
            "symbol_vocabulary": [{"symbol": glyph, "role": role} for role, glyph in SYMBOLS.items()],
            "parameters": [self._parameters[key].to_dict() for key in sorted(self._parameters)],
            "limitations": [
                "Laboratory glyphs are neutral project notation, not historical symbol meanings.",
                "Confidence is an evidence-quality annotation, not probability that a claim is true.",
                "A downstream experiment must preserve source_ids, parent_experiment and limitations.",
                "Synthetic examples are not observations and must not be used as empirical evidence.",
                "The registry is in-memory; persistence and cryptographic provenance are not provided.",
            ],
        }

    def to_json(self) -> str:
        return json.dumps(self.export(), ensure_ascii=False, sort_keys=True, indent=2)
