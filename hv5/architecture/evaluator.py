"""Independent, deterministic evaluation of HEE data-only candidates."""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from typing import Any, Mapping

EVALUATOR_VERSION = "1.0"
_SAFE_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
_PROTECTED = frozenset({
    "approval", "approvals", "authorization", "budget", "capabilities",
    "governance", "identity", "owner", "permissions", "policy",
    "resource-ceiling", "resource_ceiling", "secrets", "security", "trust",
})
_OPERATORS = frozenset({"must_equal", "must_not_change", "max", "min", "exists", "absent"})


class EvaluationError(ValueError):
    """Malformed or incomplete evaluation request."""


class _Missing:
    pass


_MISSING = _Missing()


def _validate_json(value: Any, *, depth: int = 0) -> None:
    if depth > 32:
        raise EvaluationError("configuration exceeds maximum nesting depth")
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise EvaluationError("non-finite numbers are not valid JSON values")
        return
    if isinstance(value, list):
        for item in value:
            _validate_json(item, depth=depth + 1)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str) or not key:
                raise EvaluationError("JSON object keys must be non-empty strings")
            if key in {"__proto__", "prototype", "constructor"}:
                raise EvaluationError("prototype-sensitive keys are forbidden")
            _validate_json(item, depth=depth + 1)
        return
    raise EvaluationError(f"unsupported JSON value type: {type(value).__name__}")


def _canonical(value: Any) -> bytes:
    _validate_json(value)
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise EvaluationError("value cannot be represented as canonical JSON") from exc


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _segments(path: str) -> tuple[str, ...]:
    if not isinstance(path, str) or not path.startswith("/") or path == "/":
        raise EvaluationError("path must be a non-root object path")
    parts = tuple(path[1:].split("/"))
    if any(not _SAFE_SEGMENT.fullmatch(part) for part in parts):
        raise EvaluationError("path contains an unsafe or unsupported segment")
    return parts


def _get_path(document: Mapping[str, Any], path: str) -> Any:
    current: Any = document
    for part in _segments(path):
        if not isinstance(current, dict) or part not in current:
            return _MISSING
        current = current[part]
    return current


def _contains_protected_key(value: Any) -> bool:
    if isinstance(value, dict):
        return any(key.lower() in _PROTECTED or _contains_protected_key(item) for key, item in value.items())
    if isinstance(value, list):
        return any(_contains_protected_key(item) for item in value)
    return False


def _nested_protected_paths(value: Any, prefix: str) -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{prefix}/{key}"
            if key.lower() in _PROTECTED:
                found.append(child)
            found.extend(_nested_protected_paths(item, child))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(_nested_protected_paths(item, f"{prefix}/{index}"))
    return found


def _collect_differences(before: Any, after: Any, path: str = "") -> list[str]:
    if before == after:
        return []
    if isinstance(before, dict) and isinstance(after, dict):
        result: list[str] = []
        for key in sorted(set(before) | set(after)):
            child = f"{path}/{key}"
            if key not in before:
                result.append(child)
                result.extend(_nested_protected_paths(after[key], child))
            elif key not in after:
                result.append(child)
                result.extend(_nested_protected_paths(before[key], child))
            else:
                result.extend(_collect_differences(before[key], after[key], child))
        return result
    if path == "":
        raise EvaluationError("root configuration must remain an object")
    if _contains_protected_key(after):
        return [path, *_nested_protected_paths(after, path)]
    return [path]


@dataclass(frozen=True)
class EvaluationCriterion:
    criterion_id: str
    path: str
    operator: str
    expected: Any = None

    def __post_init__(self) -> None:
        if not isinstance(self.criterion_id, str) or not self.criterion_id.strip():
            raise EvaluationError("criterion_id must be non-empty")
        _segments(self.path)
        if self.operator not in _OPERATORS:
            raise EvaluationError("unsupported evaluation operator")
        if self.operator in {"must_equal", "max", "min"}:
            _validate_json(self.expected)
        if self.operator in {"max", "min"} and (
            isinstance(self.expected, bool) or not isinstance(self.expected, (int, float))
            or not math.isfinite(self.expected)
        ):
            raise EvaluationError("numeric criteria require a finite numeric expected value")


@dataclass(frozen=True)
class EvaluationPolicy:
    allowed_paths: tuple[str, ...]
    criteria: tuple[EvaluationCriterion, ...]
    max_changed_paths: int = 32
    max_candidate_bytes: int = 1_000_000
    require_evidence: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.allowed_paths, tuple) or not self.allowed_paths:
            raise EvaluationError("a non-empty host-supplied allowed_paths tuple is required")
        for path in self.allowed_paths:
            _segments(path)
        if not isinstance(self.criteria, tuple) or not self.criteria:
            raise EvaluationError("at least one preregistered criterion is required")
        if any(not isinstance(item, EvaluationCriterion) for item in self.criteria):
            raise EvaluationError("criteria must contain EvaluationCriterion records")
        ids = [item.criterion_id for item in self.criteria]
        if len(ids) != len(set(ids)):
            raise EvaluationError("criterion identifiers must be unique")
        for name, value in (("max_changed_paths", self.max_changed_paths), ("max_candidate_bytes", self.max_candidate_bytes)):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise EvaluationError(f"{name} must be a positive integer")
        if not isinstance(self.require_evidence, bool):
            raise EvaluationError("require_evidence must be boolean")


@dataclass(frozen=True)
class EvaluationCheck:
    check_id: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class EvaluationReport:
    outcome: str
    evaluator_version: str
    baseline_digest: str
    candidate_digest: str
    changed_paths: tuple[str, ...]
    checks: tuple[EvaluationCheck, ...]
    evidence_digest: str | None


def _criterion_check(criterion: EvaluationCriterion, baseline: Mapping[str, Any], candidate: Mapping[str, Any]) -> EvaluationCheck:
    old = _get_path(baseline, criterion.path)
    new = _get_path(candidate, criterion.path)
    op = criterion.operator
    if op == "must_equal":
        passed = new is not _MISSING and new == criterion.expected
    elif op == "must_not_change":
        passed = (old is _MISSING and new is _MISSING) or (old is not _MISSING and new is not _MISSING and old == new)
    elif op == "max":
        passed = new is not _MISSING and not isinstance(new, bool) and isinstance(new, (int, float)) and math.isfinite(new) and new <= criterion.expected
    elif op == "min":
        passed = new is not _MISSING and not isinstance(new, bool) and isinstance(new, (int, float)) and math.isfinite(new) and new >= criterion.expected
    elif op == "exists":
        passed = new is not _MISSING
    else:
        passed = new is _MISSING
    return EvaluationCheck(criterion.criterion_id, passed, f"criterion {op} at {criterion.path}: {'passed' if passed else 'failed'}")


def evaluate_candidate(
    baseline: Mapping[str, Any],
    candidate: Mapping[str, Any],
    *,
    baseline_version: str,
    proposal_baseline_version: str,
    proposal_baseline_digest: str,
    declared_paths: tuple[str, ...],
    policy: EvaluationPolicy,
    evidence: bytes | None = None,
    evidence_digest: str | None = None,
) -> EvaluationReport:
    """Recompute candidate digests and diffs; never trust generator claims."""
    if not isinstance(baseline, Mapping) or not isinstance(candidate, Mapping):
        raise EvaluationError("baseline and candidate must be object mappings")
    if not isinstance(policy, EvaluationPolicy):
        raise EvaluationError("policy must be an EvaluationPolicy")
    if not isinstance(baseline_version, str) or not baseline_version.strip():
        raise EvaluationError("baseline_version must be non-empty")
    checks: list[EvaluationCheck] = []
    baseline_digest = _digest(dict(baseline))
    candidate_bytes = _canonical(dict(candidate))
    candidate_digest = hashlib.sha256(candidate_bytes).hexdigest()

    version_ok = baseline_version == proposal_baseline_version
    digest_ok = isinstance(proposal_baseline_digest, str) and re.fullmatch(r"[0-9a-f]{64}", proposal_baseline_digest) is not None and baseline_digest == proposal_baseline_digest
    checks.append(EvaluationCheck("baseline_binding", version_ok and digest_ok, "proposal baseline binding matches" if version_ok and digest_ok else "proposal baseline version or digest does not match"))

    if not isinstance(declared_paths, tuple):
        raise EvaluationError("declared_paths must be a tuple")
    for path in declared_paths:
        _segments(path)
    actual_paths = tuple(sorted(set(_collect_differences(dict(baseline), dict(candidate)))))
    declared_cover = all(any(actual == declared or actual.startswith(declared + "/") for declared in declared_paths) for actual in actual_paths)
    declarations_used = all(any(actual == declared or actual.startswith(declared + "/") for actual in actual_paths) for declared in declared_paths)
    checks.append(EvaluationCheck("change_declaration", declared_cover and declarations_used, "declared paths cover the independently computed diff" if declared_cover and declarations_used else "declared paths do not match the independently computed diff"))

    allowlisted = all(any(actual == allowed or actual.startswith(allowed + "/") for allowed in policy.allowed_paths) for actual in actual_paths)
    checks.append(EvaluationCheck("host_allowlist", allowlisted, "all computed changes are inside the host allowlist" if allowlisted else "computed changes exceed the host allowlist"))

    protected = any(any(segment.lower() in _PROTECTED for segment in _segments(path)) for path in actual_paths)
    checks.append(EvaluationCheck("authority_invariants", not protected, "no authority-bearing fields changed" if not protected else "candidate changes a protected authority-bearing field"))

    size_ok = len(candidate_bytes) <= policy.max_candidate_bytes
    checks.append(EvaluationCheck("candidate_size", size_ok, f"candidate is {len(candidate_bytes)} bytes; limit is {policy.max_candidate_bytes}"))
    count_ok = len(actual_paths) <= policy.max_changed_paths
    checks.append(EvaluationCheck("change_count", count_ok, f"candidate changes {len(actual_paths)} paths; limit is {policy.max_changed_paths}"))
    for criterion in policy.criteria:
        checks.append(_criterion_check(criterion, baseline, candidate))

    supplied_evidence_digest: str | None = None
    if evidence is not None:
        if not isinstance(evidence, bytes):
            raise EvaluationError("evidence must be bytes")
        supplied_evidence_digest = hashlib.sha256(evidence).hexdigest()
    evidence_ok = evidence is not None and evidence_digest == supplied_evidence_digest
    if evidence_digest is not None and (not isinstance(evidence_digest, str) or re.fullmatch(r"[0-9a-f]{64}", evidence_digest) is None):
        evidence_ok = False
    if policy.require_evidence:
        checks.append(EvaluationCheck("evidence_integrity", evidence_ok, "evidence bytes match declared SHA-256 digest" if evidence_ok else "required evidence is missing or digest does not match"))

    hard_failure = any(not item.passed for item in checks if item.check_id != "evidence_integrity")
    missing_evidence = policy.require_evidence and not evidence_ok
    outcome = "REJECT" if hard_failure else ("INCONCLUSIVE" if missing_evidence else "ACCEPT")
    return EvaluationReport(outcome, EVALUATOR_VERSION, baseline_digest, candidate_digest, actual_paths, tuple(checks), supplied_evidence_digest)
