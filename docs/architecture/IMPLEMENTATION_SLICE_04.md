# HTA-1 Implementation Slice 04 — HV-NODE-001

**Status:** First single-node lifecycle controller implemented as a local prototype.

## Contract
- A new runtime is constructed only from a STOPPED manifest.
- QUARANTINED, VERIFIED, and REVOKED nodes cannot start. Only TRUSTED_LIMITED or TRUSTED nodes are eligible.
- Start requires both a host-owned attestation verifier and an explicit host activation authorizer.
- Policy trust state must match the node manifest trust state.
- Start is refused if the activation audit event cannot be durably appended.
- Task admission is possible only in READY and delegates to the constitutional policy engine.
- DRAINING, DEGRADED, FAILED, and STOPPED states reject new tasks.
- Stop, drain, degradation and failure move locally to a non-admitting state before audit append. If audit storage is unavailable, the safe local state is retained and an error is surfaced.

## Deliberate non-goals
This slice does not spawn processes, execute agent-provided code, create network listeners, activate replicas, validate real cryptographic attestations, or enforce OS-level CPU/memory limits. The injected host services are interfaces; production implementations must live outside the agent trust boundary. The node public-key fingerprint is metadata here, not a verified identity.

## Test coverage
Covers quarantined startup, host authorization, audit failure, lifecycle transitions, task admission, fail-safe stop, and integration with the persistent local hash-chain audit log.

## Next
Build the sandbox executor contract and resource-enforcement adapter. Start with a no-op/dry-run executor and explicit capability allowlist; do not execute arbitrary agent code until OS-level isolation and resource enforcement have independent tests.
