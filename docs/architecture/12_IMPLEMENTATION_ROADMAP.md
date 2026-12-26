# HTA-1 Implementation Roadmap

## Stages

### A — Architecture baseline
Deliver architecture documents, ADRs, module contracts, threat model and acceptance matrix.
Exit: consistency review; no unresolved critical contradiction; owner approval.

### B — Executable contracts
Deliver versioned data models and JSON schemas for NodeManifest, NodeStatus, OperationRequest, PolicyDecision, SignedMessage, ResearchTask, ResearchArtifact, ResourceBudget and ApprovalRecord.
Exit: positive/negative schema tests, compatibility tests and deterministic serialization fixtures.

### C — Constitutional enforcement
Deliver local policy evaluator, explicit deny-by-default behavior, approval references, append-only audit interface and emergency stop.
Exit: tests demonstrate agents cannot self-escalate, self-approve, exceed quotas or bypass approval.

### D — Single-node runtime
Deliver lifecycle manager, sandboxed task runner, local resource accounting, durable queue and observability.
Exit: node boots STOPPED/QUARANTINED, passes conformance, accepts only approved bounded tasks and stops safely.

### E — Evidence memory
Deliver immutable content-addressed artifacts, provenance envelopes, digest verification, derived index and restore drill.
Exit: tamper detection, retrieval verification, reproducible export and backup restore.

### F — Two-node asynchronous network
Deliver signed envelopes, outbox/inbox, deduplication, store-and-forward and typed acknowledgments.
Exit: two nodes exchange artifacts with intermittent connectivity; duplicate/reordered messages are safe; invalid messages are quarantined.

### G — Controlled evolution
Deliver preregistration, isolated change workspace, test/evidence bundle, independent validation interface and draft PR generation.
Exit: complete proposal-to-review cycle; no autonomous merge/release/deploy.

### H — Distributed simulation
Deliver configurable node count, delay, partition, clock skew, coordinator loss, failure injection and reconciliation.
Exit: reproducible fault scenarios and documented recovery; no claim of real space-network capability.

### I — External pilot (separate authorization)
Only after security review, operational readiness, budget approval and explicit owner decision. Not authorized by HTA-1.

## Acceptance gates
Every stage requires requirements-to-test traceability, unit/integration results, security tests for new trust boundaries, resource ceilings and failure behavior, reproducible artifacts, documented limitations and owner review before privileged or external operation.

## Initial priority
Implement B and C before autonomous coordination. The system must first prove that contracts and safety boundaries work, then acquire additional autonomy.
