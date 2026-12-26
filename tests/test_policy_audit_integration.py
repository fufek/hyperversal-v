from __future__ import annotations

from hv5.architecture.audit import HashChainAuditLog
from hv5.architecture.contracts import NodeTrustState, OperationRequest, PolicyOutcome, ResourceBudget
from hv5.architecture.policy import ConstitutionalPolicyEngine, PolicyGrant


def test_policy_decision_is_written_to_hash_chain_audit_log(tmp_path):
    audit = HashChainAuditLog(tmp_path / "audit.jsonl")
    budget = ResourceBudget(
        cpu_seconds=10, memory_bytes=1024, wall_seconds=20,
        storage_bytes=2048, network_bytes=0, max_concurrency=1,
        max_child_tasks=0,
    )
    policy = ConstitutionalPolicyEngine(
        policy_version="p1",
        grants=(PolicyGrant("worker-1", "research.run", "local/", "bounded"),),
        resource_ceiling=budget,
        trust_state=NodeTrustState.TRUSTED_LIMITED,
        audit_sink=audit,
        now=lambda: 100,
    )
    request = OperationRequest(
        request_id="request-1", principal="worker-1", action="research.run",
        resource="local/experiment", requested_scope="bounded",
        policy_version="p1", budget=budget, expires_at=200,
        idempotency_key="idem-1",
    )
    decision = policy.evaluate(request)
    assert decision.outcome is PolicyOutcome.ALLOW
    assert audit.verify() == 1
