"""Fail-closed local constitutional policy evaluator.

This evaluator is deliberately small. It does not implement cryptographic
signature verification or a persistent audit log; those are injected/hosted
outside the agent trust boundary in later stages.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, FrozenSet, Protocol

from .contracts import (
    ApprovalRecord,
    NodeTrustState,
    OperationRequest,
    PolicyDecision,
    PolicyOutcome,
    ResourceBudget,
)

class AuditSink(Protocol):
    def append(self, **event: Any) -> Any:
        """Durably append one policy decision event."""


PRIVILEGED_ACTIONS = frozenset({
    "repository.merge", "repository.release", "deployment.apply",
    "network.external_send", "identity.grant", "identity.revoke",
    "policy.amend", "replica.activate", "secrets.modify",
    "permissions.modify", "resource.ceiling.raise",
})


@dataclass(frozen=True)
class PolicyGrant:
    principal: str
    action: str
    resource_prefix: str
    requested_scope: str = "bounded"

    def __post_init__(self) -> None:
        if any(not value.strip() for value in (self.principal, self.action, self.resource_prefix, self.requested_scope)):
            raise ValueError("policy grant fields must be non-empty")

    def matches(self, request: OperationRequest) -> bool:
        return (
            request.principal == self.principal
            and request.action == self.action
            and request.resource.startswith(self.resource_prefix)
            and request.requested_scope == self.requested_scope
        )


class ConstitutionalPolicyEngine:
    """Evaluate requests against local policy; unknown operations are denied."""

    def __init__(
        self,
        *,
        policy_version: str,
        grants: tuple[PolicyGrant, ...] = (),
        resource_ceiling: ResourceBudget,
        trust_state: NodeTrustState = NodeTrustState.QUARANTINED,
        policy_fresh: bool = True,
        approval_verifier: Callable[[ApprovalRecord], bool] | None = None,
        audit_sink: AuditSink | None = None,
        now: Callable[[], int],
    ) -> None:
        if not policy_version.strip():
            raise ValueError("policy_version must be non-empty")
        self.policy_version = policy_version
        self.grants: FrozenSet[PolicyGrant] = frozenset(grants)
        self.resource_ceiling = resource_ceiling
        self.trust_state = trust_state
        self.policy_fresh = policy_fresh
        self.approval_verifier = approval_verifier
        self.audit_sink = audit_sink
        self.now = now

    def _evaluate_unlogged(self, request: OperationRequest) -> PolicyDecision:
        def deny(reason: str) -> PolicyDecision:
            return PolicyDecision(PolicyOutcome.DENY, reason, self.policy_version, request.request_id)

        if request.policy_version != self.policy_version:
            return deny("request policy version does not match local policy")
        if not self.policy_fresh and request.action in PRIVILEGED_ACTIONS:
            return deny("policy is stale; privileged actions fail closed")
        if self.trust_state in {NodeTrustState.QUARANTINED, NodeTrustState.REVOKED}:
            return deny("node trust state does not permit task execution")
        if request.expires_at <= self.now():
            return deny("operation request has expired")
        if not request.budget.fits_within(self.resource_ceiling):
            return deny("requested resource budget exceeds local ceiling")
        if not any(grant.matches(request) for grant in self.grants):
            return deny("no explicit local policy grant matches this operation")
        if request.action in PRIVILEGED_ACTIONS:
            approval = request.approval
            if approval is None:
                return deny("privileged action requires an owner approval record")
            if approval.approved_by == request.principal:
                return deny("proposer cannot approve its own privileged operation")
            if approval.action != request.action or approval.resource != request.resource:
                return deny("approval scope does not match requested action and resource")
            if approval.expires_at <= self.now():
                return deny("approval record has expired")
            try:
                verified = self.approval_verifier is not None and self.approval_verifier(approval)
            except Exception:
                verified = False
            if not verified:
                return deny("approval record could not be independently verified")
        return PolicyDecision(PolicyOutcome.ALLOW, "explicit local grant and all applicable controls passed", self.policy_version, request.request_id)


    def evaluate(self, request: OperationRequest) -> PolicyDecision:
        """Evaluate and durably audit; fail closed if the audit sink is absent or fails."""
        decision = self._evaluate_unlogged(request)
        if self.audit_sink is None:
            return PolicyDecision(
                PolicyOutcome.DENY,
                "audit sink unavailable; no operation may be authorized",
                self.policy_version,
                request.request_id,
            )
        try:
            self.audit_sink.append(
                timestamp=self.now(),
                actor=request.principal,
                action=request.action,
                resource=request.resource,
                outcome=decision.outcome.value,
                policy_version=self.policy_version,
                request_id=request.request_id,
            )
        except Exception:
            return PolicyDecision(
                PolicyOutcome.DENY,
                "durable audit append failed; operation denied",
                self.policy_version,
                request.request_id,
            )
        return decision
