from types import SimpleNamespace
import hashlib

import pytest

from hv5.architecture.distributed_evidence import (
    DistributedEvidenceError,
    PeerEvaluationEnvelope,
    compare_peer_evaluations,
    envelope_signing_bytes,
)


BASE = "a" * 64
CANDIDATE = "b" * 64


def report(outcome="ACCEPT", *, changed_paths=("/setting",), passed=True):
    return SimpleNamespace(
        outcome=outcome,
        evaluator_version="hee-003/1",
        baseline_digest=BASE,
        candidate_digest=CANDIDATE,
        changed_paths=changed_paths,
        checks=(SimpleNamespace(check_id="criterion-1", passed=passed, detail="local detail"),),
        evidence_digest=None,
    )


def envelope(node, domain, *, outcome="ACCEPT", nonce=None, issued_at=990, passed=True):
    return PeerEvaluationEnvelope(
        node_id=node,
        trust_domain=domain,
        protocol_version="HEE-005/1",
        request_id="request-1",
        nonce=nonce or f"nonce-{node}",
        issued_at=issued_at,
        report=report(outcome, passed=passed),
        signature=b"host-verified-signature",
    )


def verify(envelope, payload):
    return bool(payload) and envelope.signature == b"host-verified-signature"


def compare(items, **kwargs):
    return compare_peer_evaluations(
        tuple(items),
        trusted_nodes={"node-a": "org-a", "node-b": "org-b", "node-c": "org-a"},
        signature_verifier=verify,
        expected_request_id="request-1",
        expected_baseline_digest=BASE,
        expected_candidate_digest=CANDIDATE,
        now=1000,
        **kwargs,
    )


def test_independent_matching_accept_reports_converge_without_authorizing_inheritance():
    result = compare([envelope("node-a", "org-a"), envelope("node-b", "org-b")])
    assert result.status == "CONVERGED_ACCEPT"
    assert result.participating_nodes == ("node-a", "node-b")
    assert result.independent_domains == ("org-a", "org-b")
    assert len(result.evidence_digest) == 64
    assert not hasattr(result, "approved")


def test_matching_reject_reports_converge_as_reject():
    result = compare([
        envelope("node-a", "org-a", outcome="REJECT"),
        envelope("node-b", "org-b", outcome="REJECT"),
    ])
    assert result.status == "CONVERGED_REJECT"


def test_different_outcomes_are_divergent_not_majority_approved():
    result = compare([
        envelope("node-a", "org-a", outcome="ACCEPT"),
        envelope("node-b", "org-b", outcome="REJECT"),
        envelope("node-c", "org-a", outcome="ACCEPT"),
    ])
    assert result.status == "DIVERGENT"
    assert any("disagree" in reason for reason in result.reasons)


def test_same_trust_domain_is_not_independent_replication():
    result = compare([
        envelope("node-a", "org-a"),
        envelope("node-c", "org-a"),
    ])
    assert result.status == "INSUFFICIENT"
    assert "insufficient independent trust domains" in result.reasons


def test_too_few_nodes_is_insufficient():
    result = compare([envelope("node-a", "org-a")])
    assert result.status == "INSUFFICIENT"


def test_semantic_disagreement_is_detected_even_when_outcomes_match():
    result = compare([
        envelope("node-a", "org-a"),
        envelope("node-b", "org-b", passed=False),
    ])
    assert result.status == "DIVERGENT"
    assert "peer evaluation semantics disagree" in result.reasons


@pytest.mark.parametrize("bad", [
    envelope("node-a", "org-a", issued_at=-3000),
    envelope("node-a", "org-a", issued_at=1001),
])
def test_rejects_stale_or_future_envelopes(bad):
    with pytest.raises(DistributedEvidenceError, match="expired or from the future"):
        compare([bad, envelope("node-b", "org-b")])


def test_rejects_unenrolled_or_wrong_domain_peer():
    with pytest.raises(DistributedEvidenceError, match="not enrolled"):
        compare([envelope("node-a", "rogue"), envelope("node-b", "org-b")])


def test_rejects_bad_signature():
    bad = PeerEvaluationEnvelope(
        **{**envelope("node-a", "org-a").__dict__, "signature": b"forged"}
    )
    with pytest.raises(DistributedEvidenceError, match="could not be verified"):
        compare([bad, envelope("node-b", "org-b")])


def test_rejects_duplicate_node_and_nonce():
    first = envelope("node-a", "org-a")
    with pytest.raises(DistributedEvidenceError, match="duplicate peer node_id"):
        compare([first, first])


def test_rejects_protocol_and_request_mismatch():
    item = envelope("node-a", "org-a")
    bad = PeerEvaluationEnvelope(
        **{**item.__dict__, "protocol_version": "HEE-004/1"}
    )
    with pytest.raises(DistributedEvidenceError, match="protocol version"):
        compare([bad, envelope("node-b", "org-b")])


def test_rejects_wrong_candidate_digest():
    item = envelope("node-a", "org-a")
    bad_report = SimpleNamespace(**{**report().__dict__, "candidate_digest": "c" * 64})
    bad = PeerEvaluationEnvelope(**{**item.__dict__, "report": bad_report})
    with pytest.raises(DistributedEvidenceError, match="candidate digest mismatch"):
        compare([bad, envelope("node-b", "org-b")])


def test_signing_bytes_are_deterministic():
    item = envelope("node-a", "org-a")
    assert envelope_signing_bytes(item) == envelope_signing_bytes(item)
