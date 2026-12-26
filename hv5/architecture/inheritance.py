"""Owner-approved, audited staging of verified data-only candidates.

This module never activates a candidate or changes a live configuration pointer.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Protocol

_ACTION = "evolution.inherit.stage"
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_PROTECTED = frozenset({
    "approval", "approvals", "authorization", "budget", "capabilities",
    "governance", "identity", "owner", "permissions", "policy",
    "resource-ceiling", "resource_ceiling", "secrets", "security", "trust",
})


class InheritanceError(ValueError):
    """A candidate cannot be staged for controlled inheritance."""


class EvidenceStageStore(Protocol):
    def put(self, content: bytes) -> str:
        """Store bytes by content digest and return the digest."""


class InheritanceAuditSink(Protocol):
    def append(self, **event: Any) -> Any:
        """Durably append an inheritance decision."""


@dataclass(frozen=True)
class InheritanceApproval:
    approval_id: str
    request_id: str
    approved_by: str
    action: str
    baseline_digest: str
    candidate_digest: str
    evaluation_report_digest: str
    expires_at: int

    def __post_init__(self) -> None:
        for name in ("approval_id", "request_id", "approved_by", "action"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise InheritanceError(f"{name} must be a non-empty string")
        for name in ("baseline_digest", "candidate_digest", "evaluation_report_digest"):
            if not isinstance(getattr(self, name), str) or not _DIGEST.fullmatch(getattr(self, name)):
                raise InheritanceError(f"{name} must be a lowercase SHA-256 digest")
        if isinstance(self.expires_at, bool) or not isinstance(self.expires_at, int) or self.expires_at <= 0:
            raise InheritanceError("expires_at must be a positive Unix timestamp")


@dataclass(frozen=True)
class InheritanceStage:
    stage_id: str
    request_id: str
    baseline_digest: str
    candidate_digest: str
    evaluation_report_digest: str
    approval_id: str
    approved_by: str
    staged_at: int
    storage_digest: str


def _validate_json(value: Any, *, depth: int = 0) -> None:
    if depth > 32:
        raise InheritanceError("candidate exceeds maximum JSON nesting depth")
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise InheritanceError("non-finite numbers are not valid JSON")
        return
    if isinstance(value, list):
        for item in value:
            _validate_json(item, depth=depth + 1)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str) or not key:
                raise InheritanceError("JSON object keys must be non-empty strings")
            if key in {"__proto__", "prototype", "constructor"}:
                raise InheritanceError("prototype-sensitive keys are forbidden")
            _validate_json(item, depth=depth + 1)
        return
    raise InheritanceError(f"unsupported JSON value type: {type(value).__name__}")


def _canonical(value: Any) -> bytes:
    _validate_json(value)
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise InheritanceError("configuration cannot be represented as canonical JSON") from exc


def _digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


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
        found: list[str] = []
        for key in sorted(set(before) | set(after)):
            child = f"{path}/{key}"
            if key not in before:
                found.append(child)
                found.extend(_nested_protected_paths(after[key], child))
            elif key not in after:
                found.append(child)
                found.extend(_nested_protected_paths(before[key], child))
            else:
                found.extend(_collect_differences(before[key], after[key], child))
        return found
    if not path:
        raise InheritanceError("root configuration must remain an object")
    return [path, *_nested_protected_paths(after, path)]


def evaluation_report_digest(report: Any) -> str:
    """Canonical digest for the immutable HEE-003 report data."""
    try:
        payload = {
            "outcome": report.outcome,
            "evaluator_version": report.evaluator_version,
            "baseline_digest": report.baseline_digest,
            "candidate_digest": report.candidate_digest,
            "changed_paths": list(report.changed_paths),
            "checks": [
                {"check_id": item.check_id, "passed": item.passed, "detail": item.detail}
                for item in report.checks
            ],
            "evidence_digest": report.evidence_digest,
        }
    except (AttributeError, TypeError) as exc:
        raise InheritanceError("evaluation report has an unsupported structure") from exc
    return _digest(_canonical(payload))


def stage_inheritance(
    baseline: Mapping[str, Any],
    candidate: Mapping[str, Any],
    *,
    owner_id: str,
    approval: InheritanceApproval,
    evaluation_report: Any,
    approval_verifier: Callable[[InheritanceApproval], bool],
    evaluation_verifier: Callable[[Any, Mapping[str, Any], Mapping[str, Any]], bool],
    evidence_store: EvidenceStageStore,
    audit_sink: InheritanceAuditSink,
    now: Callable[[], int],
) -> InheritanceStage:
    """Stage a candidate only after independently verified evaluation and owner approval.

    Verifier callbacks, storage and audit implementations must be host-owned,
    configured outside agent processes, and unavailable for replacement by
    the proposal generator. This function never activates the staged content.
    """
    if not isinstance(owner_id, str) or not owner_id.strip():
        raise InheritanceError("owner_id must be non-empty")
    if not callable(approval_verifier) or not callable(evaluation_verifier):
        raise InheritanceError("trusted approval and evaluation verifiers are required")
    if evidence_store is None or audit_sink is None or not callable(now):
        raise InheritanceError("trusted evidence store, audit sink and clock are required")
    if not isinstance(baseline, Mapping) or not isinstance(candidate, Mapping):
        raise InheritanceError("baseline and candidate must be JSON objects")

    baseline_bytes = _canonical(dict(baseline))
    candidate_bytes = _canonical(dict(candidate))
    baseline_digest = _digest(baseline_bytes)
    candidate_digest = _digest(candidate_bytes)
    report_digest = evaluation_report_digest(evaluation_report)
    timestamp = now()
    if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp <= 0:
        raise InheritanceError("host clock must return a positive Unix timestamp")

    def record(outcome: str, reason: str) -> None:
        audit_sink.append(
            timestamp=timestamp,
            actor=approval.approved_by if isinstance(approval, InheritanceApproval) else "unknown",
            action=_ACTION,
            resource=candidate_digest,
            outcome=outcome,
            policy_version="HEE-004",
            request_id=approval.request_id if isinstance(approval, InheritanceApproval) else "invalid-approval",
        )

    def deny(reason: str) -> None:
        try:
            record("DENY", reason)
        except Exception as exc:
            raise InheritanceError(f"{reason}; durable denial audit failed") from exc
        raise InheritanceError(reason)

    if not isinstance(approval, InheritanceApproval):
        deny("a typed owner approval record is required")
    if approval.approved_by != owner_id:
        deny("approval was not issued by the configured owner")
    if approval.action != _ACTION:
        deny("approval action does not match controlled inheritance staging")
    if approval.baseline_digest != baseline_digest or approval.candidate_digest != candidate_digest:
        deny("approval is not bound to these exact baseline and candidate bytes")
    if approval.evaluation_report_digest != report_digest:
        deny("approval is not bound to this exact evaluation report")
    if approval.expires_at <= timestamp:
        deny("owner approval has expired")
    if getattr(evaluation_report, "outcome", None) != "ACCEPT":
        deny("only an ACCEPT evaluation report may be staged")
    if getattr(evaluation_report, "baseline_digest", None) != baseline_digest:
        deny("evaluation report baseline digest does not match")
    if getattr(evaluation_report, "candidate_digest", None) != candidate_digest:
        deny("evaluation report candidate digest does not match")
    actual_paths = tuple(sorted(set(_collect_differences(dict(baseline), dict(candidate)))))
    if getattr(evaluation_report, "changed_paths", None) != actual_paths:
        deny("evaluation report change list does not match independently computed candidate diff")
    if any(any(segment.lower() in _PROTECTED for segment in path.split("/") if segment)
           for path in actual_paths):
        deny("candidate changes a protected authority-bearing field")
    try:
        approved = approval_verifier(approval)
    except Exception:
        approved = False
    if not approved:
        deny("owner approval signature or authorization could not be verified")
    try:
        independently_verified = evaluation_verifier(evaluation_report, baseline, candidate)
    except Exception:
        independently_verified = False
    if not independently_verified:
        deny("HEE-003 evaluation could not be independently re-verified")

    try:
        record("AUTHORIZED", "owner approval and independent evaluation verified; staging may proceed")
    except Exception as exc:
        raise InheritanceError("durable authorization audit failed; candidate was not staged") from exc

    try:
        stored_digest = evidence_store.put(candidate_bytes)
    except Exception as exc:
        try:
            record("STORAGE_FAILED", "content-addressed staging write failed")
        except Exception:
            pass
        raise InheritanceError("candidate staging write failed") from exc
    if stored_digest != candidate_digest:
        try:
            record("STORAGE_INTEGRITY_FAILED", "evidence store returned an unexpected content digest")
        except Exception:
            pass
        raise InheritanceError("evidence store returned a digest that does not match candidate bytes")

    try:
        record("STAGED", "owner-approved candidate stored as immutable data; live configuration unchanged")
    except Exception as exc:
        raise InheritanceError("staged bytes exist but final audit append failed; no activation occurred") from exc

    return InheritanceStage(
        stage_id=f"hee004:{approval.request_id}:{candidate_digest[:16]}",
        request_id=approval.request_id,
        baseline_digest=baseline_digest,
        candidate_digest=candidate_digest,
        evaluation_report_digest=report_digest,
        approval_id=approval.approval_id,
        approved_by=approval.approved_by,
        staged_at=timestamp,
        storage_digest=stored_digest,
    )
