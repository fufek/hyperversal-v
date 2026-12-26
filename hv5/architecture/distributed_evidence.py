"""HEE-005: deterministic comparison of independently evaluated node evidence.

This module consumes already-delivered envelopes. It does not provide transport,
consensus, trust enrollment, activation, or authority delegation.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Callable, Mapping

from .inheritance import evaluation_report_digest

_PROTOCOL = "HEE-005/1"
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_ALLOWED_OUTCOMES = frozenset({"ACCEPT", "REJECT", "INCONCLUSIVE"})


class DistributedEvidenceError(ValueError):
    """Invalid or unverifiable distributed evidence."""


@dataclass(frozen=True)
class PeerEvaluationEnvelope:
    node_id: str
    trust_domain: str
    protocol_version: str
    request_id: str
    nonce: str
    issued_at: int
    report: Any
    signature: bytes


@dataclass(frozen=True)
class NodeEvidenceResult:
    node_id: str
    trust_domain: str
    report_digest: str
    outcome: str


@dataclass(frozen=True)
class DistributedEvaluation:
    status: str
    request_id: str
    baseline_digest: str
    candidate_digest: str
    evaluator_version: str
    participating_nodes: tuple[str, ...]
    independent_domains: tuple[str, ...]
    results: tuple[NodeEvidenceResult, ...]
    reasons: tuple[str, ...]
    evidence_digest: str


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise DistributedEvidenceError("evidence envelope is not canonical JSON") from exc


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _report_semantics(report: Any) -> dict[str, Any]:
    try:
        payload = {
            "outcome": report.outcome,
            "evaluator_version": report.evaluator_version,
            "baseline_digest": report.baseline_digest,
            "candidate_digest": report.candidate_digest,
            "changed_paths": list(report.changed_paths),
            "checks": [
                {"check_id": item.check_id, "passed": item.passed}
                for item in report.checks
            ],
            "evidence_digest": report.evidence_digest,
        }
    except (AttributeError, TypeError) as exc:
        raise DistributedEvidenceError("peer report has an unsupported structure") from exc
    if payload["outcome"] not in _ALLOWED_OUTCOMES:
        raise DistributedEvidenceError("peer report has an unknown outcome")
    for field in ("baseline_digest", "candidate_digest"):
        if not isinstance(payload[field], str) or not _DIGEST.fullmatch(payload[field]):
            raise DistributedEvidenceError(f"peer report {field} is not a SHA-256 digest")
    if not isinstance(payload["evaluator_version"], str) or not payload["evaluator_version"]:
        raise DistributedEvidenceError("peer report evaluator_version is missing")
    if not isinstance(payload["changed_paths"], list) or not all(
        isinstance(path, str) and path for path in payload["changed_paths"]
    ):
        raise DistributedEvidenceError("peer report changed_paths is malformed")
    if len(set(payload["changed_paths"])) != len(payload["changed_paths"]):
        raise DistributedEvidenceError("peer report changed_paths contains duplicates")
    check_ids = [item["check_id"] for item in payload["checks"]]
    if not all(isinstance(item["check_id"], str) and item["check_id"] for item in payload["checks"]):
        raise DistributedEvidenceError("peer report check identifiers are malformed")
    if not all(isinstance(item["passed"], bool) for item in payload["checks"]):
        raise DistributedEvidenceError("peer report check results must be boolean")
    if len(set(check_ids)) != len(check_ids):
        raise DistributedEvidenceError("peer report contains duplicate check identifiers")
    if payload["evidence_digest"] is not None and (
        not isinstance(payload["evidence_digest"], str)
        or not _DIGEST.fullmatch(payload["evidence_digest"])
    ):
        raise DistributedEvidenceError("peer report evidence_digest is malformed")
    return payload


def envelope_signing_bytes(envelope: PeerEvaluationEnvelope) -> bytes:
    """Canonical bytes a host-side verifier must authenticate."""
    report = _report_semantics(envelope.report)
    return _canonical({
        "protocol_version": envelope.protocol_version,
        "node_id": envelope.node_id,
        "trust_domain": envelope.trust_domain,
        "request_id": envelope.request_id,
        "nonce": envelope.nonce,
        "issued_at": envelope.issued_at,
        "report": report,
    })


def compare_peer_evaluations(
    envelopes: tuple[PeerEvaluationEnvelope, ...],
    *,
    trusted_nodes: Mapping[str, str],
    signature_verifier: Callable[[PeerEvaluationEnvelope, bytes], bool],
    expected_request_id: str,
    expected_baseline_digest: str,
    expected_candidate_digest: str,
    minimum_nodes: int = 2,
    minimum_independent_domains: int = 2,
    now: int,
    max_age_seconds: int = 3600,
) -> DistributedEvaluation:
    """Compare signed peer reports without turning agreement into authorization.

    trusted_nodes maps host-enrolled node IDs to trust-domain IDs. Enrollment,
    signature verification, nonce persistence and transport are host duties.
    """
    if not isinstance(trusted_nodes, Mapping):
        raise DistributedEvidenceError("trusted_nodes must be a host-owned mapping")
    if not callable(signature_verifier):
        raise DistributedEvidenceError("a host-owned signature verifier is required")
    if not isinstance(envelopes, tuple):
        raise DistributedEvidenceError("envelopes must be an immutable tuple")
    if isinstance(now, bool) or not isinstance(now, int) or now <= 0:
        raise DistributedEvidenceError("now must be a positive Unix timestamp")
    if isinstance(max_age_seconds, bool) or not isinstance(max_age_seconds, int) or max_age_seconds <= 0:
        raise DistributedEvidenceError("max_age_seconds must be positive")
    if isinstance(minimum_nodes, bool) or not isinstance(minimum_nodes, int) or minimum_nodes < 1:
        raise DistributedEvidenceError("minimum_nodes must be at least one")
    if isinstance(minimum_independent_domains, bool) or not isinstance(minimum_independent_domains, int) or minimum_independent_domains < 1:
        raise DistributedEvidenceError("minimum_independent_domains must be at least one")
    for value, name in ((expected_baseline_digest, "expected_baseline_digest"),
                        (expected_candidate_digest, "expected_candidate_digest")):
        if not isinstance(value, str) or not _DIGEST.fullmatch(value):
            raise DistributedEvidenceError(f"{name} must be a lowercase SHA-256 digest")
    if not isinstance(expected_request_id, str) or not expected_request_id:
        raise DistributedEvidenceError("expected_request_id is required")

    seen_nodes: set[str] = set()
    seen_nonces: set[tuple[str, str]] = set()
    accepted: list[tuple[PeerEvaluationEnvelope, dict[str, Any], str]] = []
    for envelope in envelopes:
        if not isinstance(envelope, PeerEvaluationEnvelope):
            raise DistributedEvidenceError("all peer entries must be typed envelopes")
        if not all(isinstance(value, str) and value for value in (
            envelope.node_id, envelope.trust_domain, envelope.protocol_version,
            envelope.request_id, envelope.nonce,
        )):
            raise DistributedEvidenceError("peer identity, protocol, request and nonce fields are required")
        if envelope.protocol_version != _PROTOCOL:
            raise DistributedEvidenceError("unsupported peer evidence protocol version")
        if envelope.request_id != expected_request_id:
            raise DistributedEvidenceError("peer request_id does not match this comparison")
        if envelope.node_id in seen_nodes:
            raise DistributedEvidenceError("duplicate peer node_id")
        seen_nodes.add(envelope.node_id)
        nonce_key = (envelope.node_id, envelope.nonce)
        if nonce_key in seen_nonces:
            raise DistributedEvidenceError("duplicate peer nonce")
        seen_nonces.add(nonce_key)
        if trusted_nodes.get(envelope.node_id) != envelope.trust_domain:
            raise DistributedEvidenceError("peer is not enrolled in the claimed host trust domain")
        if isinstance(envelope.issued_at, bool) or not isinstance(envelope.issued_at, int):
            raise DistributedEvidenceError("peer issued_at must be a Unix timestamp")
        age = now - envelope.issued_at
        if age < 0 or age > max_age_seconds:
            raise DistributedEvidenceError("peer evidence is expired or from the future")
        if not isinstance(envelope.signature, bytes) or not envelope.signature:
            raise DistributedEvidenceError("peer signature is missing")
        semantics = _report_semantics(envelope.report)
        if semantics["baseline_digest"] != expected_baseline_digest:
            raise DistributedEvidenceError("peer baseline digest mismatch")
        if semantics["candidate_digest"] != expected_candidate_digest:
            raise DistributedEvidenceError("peer candidate digest mismatch")
        try:
            signing_bytes = envelope_signing_bytes(envelope)
            verified = signature_verifier(envelope, signing_bytes)
        except Exception:
            verified = False
        if not verified:
            raise DistributedEvidenceError("peer signature could not be verified")
        accepted.append((envelope, semantics, evaluation_report_digest(envelope.report)))

    accepted.sort(key=lambda item: item[0].node_id)
    nodes = tuple(item[0].node_id for item in accepted)
    domains = tuple(sorted({item[0].trust_domain for item in accepted}))
    reasons: list[str] = []
    if len(nodes) < minimum_nodes:
        reasons.append("insufficient independently enrolled nodes")
    if len(domains) < minimum_independent_domains:
        reasons.append("insufficient independent trust domains")

    semantics_set = {
        _sha256(_canonical(item[1])) for item in accepted
    }
    outcomes = {item[1]["outcome"] for item in accepted}
    if len(semantics_set) > 1:
        reasons.append("peer evaluation semantics disagree")
    if len(outcomes) > 1:
        reasons.append("peer evaluation outcomes disagree")

    if reasons:
        status = "INSUFFICIENT" if any("insufficient" in reason for reason in reasons) else "DIVERGENT"
    elif outcomes == {"ACCEPT"}:
        status = "CONVERGED_ACCEPT"
    elif outcomes == {"REJECT"}:
        status = "CONVERGED_REJECT"
    else:
        status = "CONVERGED_INCONCLUSIVE"

    results = tuple(
        NodeEvidenceResult(
            node_id=item[0].node_id,
            trust_domain=item[0].trust_domain,
            report_digest=item[2],
            outcome=item[1]["outcome"],
        )
        for item in accepted
    )
    common = accepted[0][1] if accepted else {
        "baseline_digest": expected_baseline_digest,
        "candidate_digest": expected_candidate_digest,
        "evaluator_version": "unknown",
    }
    digest_payload = {
        "protocol": _PROTOCOL,
        "request_id": expected_request_id,
        "baseline_digest": expected_baseline_digest,
        "candidate_digest": expected_candidate_digest,
        "status": status,
        "nodes": [
            {"node_id": item.node_id, "trust_domain": item.trust_domain,
             "report_digest": item.report_digest, "outcome": item.outcome}
            for item in results
        ],
        "reasons": reasons,
    }
    return DistributedEvaluation(
        status=status,
        request_id=expected_request_id,
        baseline_digest=expected_baseline_digest,
        candidate_digest=expected_candidate_digest,
        evaluator_version=common["evaluator_version"],
        participating_nodes=nodes,
        independent_domains=domains,
        results=results,
        reasons=tuple(reasons),
        evidence_digest=_sha256(_canonical(digest_payload)),
    )
