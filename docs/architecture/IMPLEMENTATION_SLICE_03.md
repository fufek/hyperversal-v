# HTA-1 Implementation Slice 03

**Status:** Policy authorization is now coupled to a host-provided durable audit sink.

## Included
- The policy engine records both ALLOW and DENY decisions.
- No operation is authorized when no audit sink is configured.
- If durable audit append raises an error (for example, storage unavailable), the decision fails closed to DENY.
- Approval verifier and audit sink are injected dependencies and must be owned outside agent-controlled code.
- Unit tests cover missing sink, denied/allowed event recording, audit failure, and integration with the local hash-chain audit log.

## Security boundary
This establishes a fail-closed software contract, not a proof that the supplied sink is durable or trustworthy. Production wiring must construct the audit sink in the trusted host/runtime boundary and prevent agents from replacing it. The current hash-chain file log remains local and does not provide external tamper-proof anchoring or multi-process locking.

## Next
Add versioned JSON schemas and conformance fixtures; then implement a minimal single-node lifecycle manager that starts quarantined, validates policy and resource ceilings, and only admits tasks through this policy interface.
