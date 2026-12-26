"""Data-only, bounded variation proposals for HYPERVERSAL.

This module never evaluates or executes candidate code. A proposal is a
canonical JSON patch against a versioned baseline configuration.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Mapping

_SAFE_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
_ALLOWED_OPERATIONS = frozenset({"add", "replace", "remove"})


class VariationError(ValueError):
    """A variation proposal violates the data-only variation contract."""


def _validate_json(value: Any, *, depth: int = 0) -> None:
    if depth > 32:
        raise VariationError("configuration exceeds maximum nesting depth")
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise VariationError("non-finite numbers are not valid JSON values")
        return
    if isinstance(value, list):
        for item in value:
            _validate_json(item, depth=depth + 1)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str) or not key:
                raise VariationError("JSON object keys must be non-empty strings")
            if key in {"__proto__", "prototype", "constructor"}:
                raise VariationError("prototype-sensitive keys are forbidden")
            _validate_json(item, depth=depth + 1)
        return
    raise VariationError(f"unsupported JSON value type: {type(value).__name__}")


def _canonical(value: Any) -> bytes:
    _validate_json(value)
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise VariationError("value cannot be represented as canonical JSON") from exc


def configuration_digest(configuration: Mapping[str, Any]) -> str:
    if not isinstance(configuration, Mapping):
        raise VariationError("baseline configuration must be a mapping")
    return hashlib.sha256(_canonical(dict(configuration))).hexdigest()


@dataclass(frozen=True)
class VariationChange:
    operation: str
    path: str
    value: Any = None

    def __post_init__(self) -> None:
        if self.operation not in _ALLOWED_OPERATIONS:
            raise VariationError("operation must be add, replace, or remove")
        if not isinstance(self.path, str) or not self.path.startswith("/") or self.path == "/":
            raise VariationError("path must be a non-root JSON pointer")
        segments = self.path[1:].split("/")
        if any(not _SAFE_SEGMENT.fullmatch(segment) for segment in segments):
            raise VariationError("path contains an unsafe or unsupported segment")
        if self.operation == "remove" and self.value is not None:
            raise VariationError("remove operations cannot carry a value")
        if self.operation != "remove":
            _validate_json(self.value)


@dataclass(frozen=True)
class VariationProposal:
    proposal_id: str
    baseline_version: str
    baseline_digest: str
    changes: tuple[VariationChange, ...]
    rationale: str
    expected_effects: Mapping[str, Any]
    schema_version: str = "1.0"

    def __post_init__(self) -> None:
        for name in ("proposal_id", "baseline_version", "rationale"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise VariationError(f"{name} must be a non-empty string")
        if not re.fullmatch(r"[0-9a-f]{64}", self.baseline_digest):
            raise VariationError("baseline_digest must be a lowercase SHA-256 digest")
        if not isinstance(self.changes, tuple) or not self.changes:
            raise VariationError("a proposal must contain at least one change")
        if len(self.changes) > 32:
            raise VariationError("proposal exceeds the 32-change limit")
        if any(not isinstance(change, VariationChange) for change in self.changes):
            raise VariationError("changes must contain VariationChange records")
        paths = [change.path for change in self.changes]
        if len(paths) != len(set(paths)):
            raise VariationError("a proposal cannot modify the same path more than once")
        if not isinstance(self.expected_effects, Mapping):
            raise VariationError("expected_effects must be a mapping")
        _validate_json(dict(self.expected_effects))
        if self.schema_version != "1.0":
            raise VariationError("unsupported proposal schema version")

    def canonical_bytes(self) -> bytes:
        payload = {
            "proposal_id": self.proposal_id,
            "baseline_version": self.baseline_version,
            "baseline_digest": self.baseline_digest,
            "changes": [
                {"operation": item.operation, "path": item.path, **(
                    {} if item.operation == "remove" else {"value": item.value}
                )}
                for item in self.changes
            ],
            "rationale": self.rationale,
            "expected_effects": dict(self.expected_effects),
            "schema_version": self.schema_version,
        }
        return _canonical(payload)

    @property
    def proposal_digest(self) -> str:
        return hashlib.sha256(self.canonical_bytes()).hexdigest()


@dataclass(frozen=True)
class VariationComparison:
    baseline_digest: str
    candidate_digest: str
    changed_paths: tuple[str, ...]
    baseline_size_bytes: int
    candidate_size_bytes: int


def _parent_and_key(document: dict[str, Any], path: str) -> tuple[dict[str, Any], str]:
    segments = path[1:].split("/")
    current: Any = document
    for segment in segments[:-1]:
        if not isinstance(current, dict) or segment not in current:
            raise VariationError(f"path parent does not exist: {path}")
        current = current[segment]
    if not isinstance(current, dict):
        raise VariationError(f"path parent is not an object: {path}")
    return current, segments[-1]


def apply_proposal(
    baseline: Mapping[str, Any],
    *,
    baseline_version: str,
    proposal: VariationProposal,
) -> dict[str, Any]:
    """Apply data-only changes to a copy; reject stale or mismatched baselines."""
    if not isinstance(baseline_version, str) or not baseline_version.strip():
        raise VariationError("baseline_version must be non-empty")
    actual_digest = configuration_digest(baseline)
    if baseline_version != proposal.baseline_version or actual_digest != proposal.baseline_digest:
        raise VariationError("proposal baseline version or digest does not match")
    candidate = json.loads(_canonical(dict(baseline)).decode("utf-8"))
    for change in proposal.changes:
        parent, key = _parent_and_key(candidate, change.path)
        exists = key in parent
        if change.operation == "add":
            if exists:
                raise VariationError(f"add target already exists: {change.path}")
            parent[key] = json.loads(_canonical(change.value).decode("utf-8"))
        elif change.operation == "replace":
            if not exists:
                raise VariationError(f"replace target does not exist: {change.path}")
            parent[key] = json.loads(_canonical(change.value).decode("utf-8"))
        else:
            if not exists:
                raise VariationError(f"remove target does not exist: {change.path}")
            del parent[key]
    _validate_json(candidate)
    return candidate


def compare_variation(
    baseline: Mapping[str, Any],
    candidate: Mapping[str, Any],
    *,
    changed_paths: tuple[str, ...],
) -> VariationComparison:
    """Return structural metadata only; no quality or safety score is inferred."""
    baseline_bytes = _canonical(dict(baseline))
    candidate_bytes = _canonical(dict(candidate))
    return VariationComparison(
        baseline_digest=hashlib.sha256(baseline_bytes).hexdigest(),
        candidate_digest=hashlib.sha256(candidate_bytes).hexdigest(),
        changed_paths=tuple(changed_paths),
        baseline_size_bytes=len(baseline_bytes),
        candidate_size_bytes=len(candidate_bytes),
    )
