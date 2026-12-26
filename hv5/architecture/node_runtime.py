"""Fail-closed lifecycle controller for one local HYPERVERSAL node.

This module manages admission state only. It does not spawn processes, execute
agent code, open network listeners, or activate replicas.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any, Callable, Protocol

from .contracts import (
    NodeManifest,
    NodeOperationalState,
    NodeTrustState,
    OperationRequest,
    PolicyDecision,
    PolicyOutcome,
)
from .policy import ConstitutionalPolicyEngine


class RuntimeAuditSink(Protocol):
    def append(self, **event: Any) -> Any:
        """Durably append one lifecycle event."""


class NodeActivationError(RuntimeError):
    """Node activation was refused or could not be durably recorded."""


class NodeAuditError(RuntimeError):
    """A lifecycle audit event could not be durably recorded."""


@dataclass(frozen=True)
class NodeRuntimeSnapshot:
    node_id: str
    state: NodeOperationalState
    trust_state: NodeTrustState
    accepted_operations: int
    rejected_operations: int


class NodeLifecycleController:
    """Host-owned state machine; agents must not control its injected services."""

    _STARTABLE_TRUST = frozenset({
        NodeTrustState.TRUSTED_LIMITED,
        NodeTrustState.TRUSTED,
    })

    def __init__(
        self,
        *,
        manifest: NodeManifest,
        policy: ConstitutionalPolicyEngine,
        audit_sink: RuntimeAuditSink,
        attestation_verifier: Callable[[NodeManifest], bool],
        activation_authorizer: Callable[[NodeManifest], bool],
        now: Callable[[], int],
    ) -> None:
        if manifest.operational_state is not NodeOperationalState.STOPPED:
            raise ValueError("new runtime must be constructed from a STOPPED manifest")
        if audit_sink is None or attestation_verifier is None or activation_authorizer is None:
            raise ValueError("host audit, attestation and activation services are mandatory")
        self.manifest = manifest
        self.policy = policy
        self.audit_sink = audit_sink
        self.attestation_verifier = attestation_verifier
        self.activation_authorizer = activation_authorizer
        self.now = now
        self._state = NodeOperationalState.STOPPED
        self._accepted = 0
        self._rejected = 0
        self._event_sequence = 0
        self._lock = threading.RLock()

    def snapshot(self) -> NodeRuntimeSnapshot:
        with self._lock:
            return NodeRuntimeSnapshot(
                node_id=self.manifest.node_id,
                state=self._state,
                trust_state=self.manifest.trust_state,
                accepted_operations=self._accepted,
                rejected_operations=self._rejected,
            )

    def _audit(self, action: str, outcome: str, reason: str) -> None:
        self._event_sequence += 1
        self.audit_sink.append(
            timestamp=self.now(),
            actor="host.lifecycle-controller",
            action=action,
            resource=f"node/{self.manifest.node_id}",
            outcome=outcome,
            policy_version=self.manifest.policy_version,
            request_id=f"node:{self.manifest.node_id}:{self._event_sequence}",
        )

    def start(self) -> NodeRuntimeSnapshot:
        """Activate only after independent host checks and durable audit."""
        with self._lock:
            if self._state is not NodeOperationalState.STOPPED:
                raise NodeActivationError("node must be STOPPED before start")
            if self.manifest.trust_state not in self._STARTABLE_TRUST:
                self._audit("node.start", "DENY", "quarantined or unverified node cannot start")
                raise NodeActivationError("quarantined or unverified node cannot start")
            if self.policy.trust_state is not self.manifest.trust_state:
                self._audit("node.start", "DENY", "policy trust state does not match node manifest")
                raise NodeActivationError("policy trust state does not match node manifest")
            try:
                if not self.attestation_verifier(self.manifest):
                    self._audit("node.start", "DENY", "host attestation verification failed")
                    raise NodeActivationError("host attestation verification failed")
                if not self.activation_authorizer(self.manifest):
                    self._audit("node.start", "DENY", "explicit host activation authorization missing")
                    raise NodeActivationError("explicit host activation authorization missing")
            except NodeActivationError:
                raise
            except Exception as exc:
                try:
                    self._audit("node.start", "DENY", "host verification service failed")
                except Exception as audit_exc:
                    raise NodeAuditError("host verification and denial audit both failed") from audit_exc
                raise NodeActivationError("host verification service failed") from exc
            try:
                self._audit("node.start", "ALLOW", "host checks passed; activation recorded")
            except Exception as exc:
                raise NodeAuditError("activation audit failed; node remains STOPPED") from exc
            self._state = NodeOperationalState.READY
            return self.snapshot()

    def admit(self, request: OperationRequest) -> PolicyDecision:
        """Admit a bounded operation; execution is delegated to a future sandbox."""
        with self._lock:
            if self._state is not NodeOperationalState.READY:
                self._rejected += 1
                try:
                    self._audit("node.operation.reject", "DENY", "node is not READY; task execution is not admitted")
                except Exception as exc:
                    raise NodeAuditError("rejected operation could not be durably audited") from exc
                return PolicyDecision(
                    PolicyOutcome.DENY,
                    "node is not READY; task execution is not admitted",
                    self.manifest.policy_version,
                    request.request_id,
                )
            decision = self.policy.evaluate(request)
            if decision.outcome is PolicyOutcome.ALLOW:
                self._accepted += 1
            else:
                self._rejected += 1
            return decision

    def drain(self) -> NodeRuntimeSnapshot:
        with self._lock:
            if self._state not in {NodeOperationalState.READY, NodeOperationalState.DEGRADED}:
                raise RuntimeError("only READY or DEGRADED nodes can enter DRAINING")
            # Move to the safer state before attempting audit. If storage fails,
            # the node remains non-admitting rather than continuing to accept work.
            self._state = NodeOperationalState.DRAINING
            try:
                self._audit("node.drain", "ALLOW", "node stopped admitting new tasks")
            except Exception as exc:
                raise NodeAuditError("drain entered locally but audit append failed") from exc
            return self.snapshot()

    def stop(self) -> NodeRuntimeSnapshot:
        with self._lock:
            if self._state is NodeOperationalState.STOPPED:
                return self.snapshot()
            # Shutdown is a safety action: stop admission even if audit is down.
            self._state = NodeOperationalState.STOPPED
            try:
                self._audit("node.stop", "ALLOW", "node stopped; task admission disabled")
            except Exception as exc:
                raise NodeAuditError("node is STOPPED but shutdown audit append failed") from exc
            return self.snapshot()

    def mark_degraded(self, reason: str) -> NodeRuntimeSnapshot:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("degradation reason must be non-empty")
        with self._lock:
            if self._state is not NodeOperationalState.READY:
                raise RuntimeError("only READY nodes can become DEGRADED")
            self._state = NodeOperationalState.DEGRADED
            try:
                self._audit("node.degraded", "WARN", reason)
            except Exception as exc:
                # DEGRADED remains non-admitting even if its audit write fails.
                raise NodeAuditError("node degraded locally but audit append failed") from exc
            return self.snapshot()

    def fail_closed(self, reason: str) -> NodeRuntimeSnapshot:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("failure reason must be non-empty")
        with self._lock:
            self._state = NodeOperationalState.FAILED
            try:
                self._audit("node.failed", "DENY", reason)
            except Exception as exc:
                raise NodeAuditError("node FAILED locally but failure audit append failed") from exc
            return self.snapshot()
