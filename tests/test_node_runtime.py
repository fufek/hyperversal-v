from __future__ import annotations

import pytest

from hv5.architecture.audit import HashChainAuditLog
from hv5.architecture.contracts import (
    NodeManifest, NodeOperationalState, NodeTrustState, OperationRequest,
    PolicyOutcome, ResourceBudget,
)
from hv5.architecture.node_runtime import (
    NodeActivationError, NodeAuditError, NodeLifecycleController,
)
from hv5.architecture.policy import ConstitutionalPolicyEngine, PolicyGrant


class MemoryAudit:
    def __init__(self):
        self.events = []
        self.fail = False

    def append(self, **event):
        if self.fail:
            raise OSError("audit unavailable")
        self.events.append(event)
        return event


def budget(**changes):
    values = dict(cpu_seconds=10, memory_bytes=1024, wall_seconds=20,
                  storage_bytes=2048, network_bytes=0, max_concurrency=1,
                  max_child_tasks=0)
    values.update(changes)
    return ResourceBudget(**values)


def make_runtime(*, trust=NodeTrustState.TRUSTED_LIMITED, audit=None,
                 attestation=True, activation=True):
    ceiling = budget()
    manifest = NodeManifest(
        node_id="hv-node-001", node_type="research", software_version="0.4.0",
        protocol_version="1.0", public_key_fingerprint="a" * 64,
        capabilities=("bounded-research",), resource_ceiling=ceiling,
        policy_version="p1", trust_state=trust,
    )
    sink = audit or MemoryAudit()
    policy = ConstitutionalPolicyEngine(
        policy_version="p1",
        grants=(PolicyGrant("worker-1", "research.run", "local/", "bounded"),),
        resource_ceiling=ceiling,
        trust_state=trust,
        audit_sink=sink,
        now=lambda: 100,
    )
    runtime = NodeLifecycleController(
        manifest=manifest, policy=policy, audit_sink=sink,
        attestation_verifier=lambda item: attestation,
        activation_authorizer=lambda item: activation,
        now=lambda: 100,
    )
    return runtime, sink, ceiling


def request(ceiling, *, action="research.run"):
    return OperationRequest(
        request_id="request-1", principal="worker-1", action=action,
        resource="local/experiment", requested_scope="bounded",
        policy_version="p1", budget=ceiling, expires_at=200,
        idempotency_key="idem-1",
    )


def test_new_node_starts_stopped_and_admission_is_denied():
    runtime, sink, ceiling = make_runtime()
    assert runtime.snapshot().state is NodeOperationalState.STOPPED
    result = runtime.admit(request(ceiling))
    assert result.outcome is PolicyOutcome.DENY
    assert runtime.snapshot().rejected_operations == 1
    assert [event["action"] for event in sink.events] == ["node.operation.reject"]


@pytest.mark.parametrize("trust", [NodeTrustState.QUARANTINED, NodeTrustState.VERIFIED, NodeTrustState.REVOKED])
def test_untrusted_or_not_yet_admitted_node_cannot_start(trust):
    runtime, sink, _ = make_runtime(trust=trust)
    with pytest.raises(NodeActivationError):
        runtime.start()
    assert runtime.snapshot().state is NodeOperationalState.STOPPED
    assert sink.events[-1]["outcome"] == "DENY"


@pytest.mark.parametrize("attestation,activation", [(False, True), (True, False)])
def test_start_requires_host_attestation_and_explicit_authorization(attestation, activation):
    runtime, sink, _ = make_runtime(attestation=attestation, activation=activation)
    with pytest.raises(NodeActivationError):
        runtime.start()
    assert runtime.snapshot().state is NodeOperationalState.STOPPED
    assert sink.events[-1]["action"] == "node.start"
    assert sink.events[-1]["outcome"] == "DENY"


def test_audit_failure_prevents_start():
    sink = MemoryAudit()
    sink.fail = True
    runtime, _, _ = make_runtime(audit=sink)
    with pytest.raises(NodeAuditError):
        runtime.start()
    assert runtime.snapshot().state is NodeOperationalState.STOPPED


def test_start_admit_drain_and_stop_lifecycle():
    runtime, sink, ceiling = make_runtime()
    assert runtime.start().state is NodeOperationalState.READY
    assert runtime.admit(request(ceiling)).outcome is PolicyOutcome.ALLOW
    assert runtime.drain().state is NodeOperationalState.DRAINING
    assert runtime.admit(request(ceiling)).outcome is PolicyOutcome.DENY
    assert runtime.stop().state is NodeOperationalState.STOPPED
    assert [event["action"] for event in sink.events if event["actor"] == "host.lifecycle-controller"] == [
        "node.start", "node.drain", "node.operation.reject", "node.stop"
    ]


def test_degraded_and_failed_nodes_do_not_admit_work():
    runtime, sink, ceiling = make_runtime()
    runtime.start()
    assert runtime.mark_degraded("resource pressure").state is NodeOperationalState.DEGRADED
    assert runtime.admit(request(ceiling)).outcome is PolicyOutcome.DENY
    assert runtime.fail_closed("unexpected state").state is NodeOperationalState.FAILED
    assert runtime.admit(request(ceiling)).outcome is PolicyOutcome.DENY
    assert [event["action"] for event in sink.events if event["actor"] == "host.lifecycle-controller"] == [
        "node.start", "node.degraded", "node.operation.reject", "node.failed", "node.operation.reject"
    ]


def test_stop_is_local_fail_safe_even_if_audit_is_unavailable():
    sink = MemoryAudit()
    runtime, _, _ = make_runtime(audit=sink)
    runtime.start()
    sink.fail = True
    with pytest.raises(NodeAuditError):
        runtime.stop()
    assert runtime.snapshot().state is NodeOperationalState.STOPPED


def test_lifecycle_integrates_with_persistent_hash_chain_audit(tmp_path):
    audit = HashChainAuditLog(tmp_path / "node-audit.jsonl")
    runtime, _, ceiling = make_runtime(audit=audit)
    runtime.start()
    assert runtime.admit(request(ceiling)).outcome is PolicyOutcome.ALLOW
    runtime.stop()
    assert audit.verify() == 3
