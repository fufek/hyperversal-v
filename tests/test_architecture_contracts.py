from __future__ import annotations

import hashlib

import pytest

from hv5.architecture.contracts import (
    ApprovalRecord, NodeManifest, NodeOperationalState, NodeTrustState,
    OperationRequest, PolicyOutcome, ResearchArtifact, ResourceBudget,
)
from hv5.architecture.policy import ConstitutionalPolicyEngine, PolicyGrant


class MemoryAuditSink:
    def __init__(self):
        self.events = []

    def append(self, **event):
        self.events.append(event)
        return event


def budget(**overrides):
    values = dict(cpu_seconds=60, memory_bytes=1024, wall_seconds=120,
                  storage_bytes=4096, network_bytes=2048, max_concurrency=2,
                  max_child_tasks=0)
    values.update(overrides)
    return ResourceBudget(**values)


def test_new_node_defaults_to_stopped_and_quarantined():
    node = NodeManifest(
        node_id="node-alpha", node_type="research", software_version="0.1.0",
        protocol_version="1.0", public_key_fingerprint="a" * 64,
        capabilities=("research.execute",), resource_ceiling=budget(), policy_version="1",
    )
    assert node.operational_state is NodeOperationalState.STOPPED
    assert node.trust_state is NodeTrustState.QUARANTINED


def test_existing_node_manifest_can_report_approved_runtime_state():
    node = NodeManifest(
        node_id="node-alpha", node_type="research", software_version="0.1.0",
        protocol_version="1.0", public_key_fingerprint="a" * 64,
        capabilities=(), resource_ceiling=budget(), policy_version="1",
        operational_state=NodeOperationalState.READY,
        trust_state=NodeTrustState.TRUSTED_LIMITED,
    )
    assert node.operational_state is NodeOperationalState.READY


def test_resource_budget_rejects_bool_and_negative_values():
    with pytest.raises(ValueError):
        budget(cpu_seconds=True)
    with pytest.raises(ValueError):
        budget(network_bytes=-1)


def test_resource_budget_comparison_includes_every_dimension():
    assert budget().fits_within(budget(cpu_seconds=120))
    assert not budget(network_bytes=2049).fits_within(budget())


def test_artifact_digest_and_canonical_metadata_are_stable():
    artifact = ResearchArtifact("test", "text/plain", "node-alpha", "0.1.0", b"evidence")
    assert artifact.sha256 == hashlib.sha256(b"evidence").hexdigest()
    assert b'"content_sha256"' in artifact.canonical_metadata()


def make_request(action="research.run", approval=None, **changes):
    values = dict(request_id="req-1", principal="agent-a", action=action,
                  resource="lab/experiment-1", requested_scope="bounded",
                  policy_version="p1", budget=budget(), expires_at=2000,
                  idempotency_key="idem-1", approval=approval)
    values.update(changes)
    return OperationRequest(**values)


def engine(**changes):
    values = dict(policy_version="p1", grants=(PolicyGrant("agent-a", "research.run", "lab/"),),
                  resource_ceiling=budget(), trust_state=NodeTrustState.TRUSTED_LIMITED,
                  policy_fresh=True, audit_sink=MemoryAuditSink(), now=lambda: 1000)
    values.update(changes)
    return ConstitutionalPolicyEngine(**values)


def test_policy_allows_explicit_bounded_local_grant():
    decision = engine().evaluate(make_request())
    assert decision.outcome is PolicyOutcome.ALLOW


def test_policy_denies_unknown_operation_by_default():
    assert engine().evaluate(make_request(action="unknown.execute")).outcome is PolicyOutcome.DENY


def test_policy_denies_quarantined_or_revoked_nodes():
    for state in (NodeTrustState.QUARANTINED, NodeTrustState.REVOKED):
        assert engine(trust_state=state).evaluate(make_request()).outcome is PolicyOutcome.DENY


def test_policy_denies_stale_policy_for_privileged_action():
    request = make_request(action="repository.merge")
    policy = engine(policy_fresh=False, grants=(PolicyGrant("agent-a", "repository.merge", "lab/", "bounded"),))
    assert policy.evaluate(request).outcome is PolicyOutcome.DENY


def test_privileged_action_requires_verified_non_self_approval():
    approval = ApprovalRecord("approval-1", "req-1", "owner", "repository.merge", "lab/experiment-1", 1900)
    request = make_request(action="repository.merge", approval=approval)
    grants = (PolicyGrant("agent-a", "repository.merge", "lab/"),)
    assert engine(grants=grants).evaluate(request).outcome is PolicyOutcome.DENY
    assert engine(grants=grants, approval_verifier=lambda item: True).evaluate(request).outcome is PolicyOutcome.ALLOW
    self_approval = ApprovalRecord("approval-2", "req-1", "agent-a", "repository.merge", "lab/experiment-1", 1900)
    assert engine(grants=grants, approval_verifier=lambda item: True).evaluate(
        make_request(action="repository.merge", approval=self_approval)
    ).outcome is PolicyOutcome.DENY


def test_approval_scope_and_expiry_are_checked():
    approval = ApprovalRecord("approval-1", "req-1", "owner", "repository.merge", "other/resource", 1900)
    grants = (PolicyGrant("agent-a", "repository.merge", "lab/"),)
    assert engine(grants=grants, approval_verifier=lambda item: True).evaluate(
        make_request(action="repository.merge", approval=approval)
    ).outcome is PolicyOutcome.DENY
    expired = ApprovalRecord("approval-2", "req-1", "owner", "repository.merge", "lab/experiment-1", 999)
    assert engine(grants=grants, approval_verifier=lambda item: True).evaluate(
        make_request(action="repository.merge", approval=expired)
    ).outcome is PolicyOutcome.DENY


def test_policy_denies_budget_overrun_and_expired_request():
    assert engine().evaluate(make_request(budget=budget(cpu_seconds=61))).outcome is PolicyOutcome.DENY
    assert engine().evaluate(make_request(expires_at=999)).outcome is PolicyOutcome.DENY



def test_policy_fails_closed_when_audit_sink_is_missing():
    policy = engine(audit_sink=None)
    decision = policy.evaluate(make_request())
    assert decision.outcome is PolicyOutcome.DENY
    assert "audit sink unavailable" in decision.reason


def test_policy_audits_allowed_and_denied_decisions():
    sink = MemoryAuditSink()
    policy = engine(audit_sink=sink)
    allowed = policy.evaluate(make_request())
    denied = policy.evaluate(make_request(action="unknown.execute"))
    assert allowed.outcome is PolicyOutcome.ALLOW
    assert denied.outcome is PolicyOutcome.DENY
    assert [event["outcome"] for event in sink.events] == ["ALLOW", "DENY"]


def test_policy_fails_closed_when_audit_append_raises():
    class BrokenAuditSink:
        def append(self, **event):
            raise OSError("disk full")

    decision = engine(audit_sink=BrokenAuditSink()).evaluate(make_request())
    assert decision.outcome is PolicyOutcome.DENY
    assert "audit append failed" in decision.reason
