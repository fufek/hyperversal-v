# HVCOM-002 — Mesh resilience test matrix

Status: test-only extension, stacked on HVCOM-001.

## Scope

This slice extends the in-memory mesh simulator tests. It does not add transport code or change production behavior.

## Scenarios

- Multi-hop route recovery after a middle link is restored.
- Queue capacity enforcement and retry after a capacity rejection.
- Replay rejection while a message is still pending.
- Deterministic breadth-first route selection and lexical neighbor tie-breaking.
- Rejection of unregistered recipients before queueing.
- Expiry of queued messages before a route becomes available.

The existing HVCOM-001 tests also cover basic shortest-path routing, partition queueing, later forwarding, persistent partition behavior, invalid signatures, payload digest mismatch, future/expired messages, expired pending messages, and invalid link endpoints.

## Interpretation

Passing these tests demonstrates the behavior of a deterministic, in-memory simulator under the tested cases. It does not demonstrate real network transport, cryptographic signature security, durable queues, process restart recovery, multi-host operation, hostile network resilience, or planet-scale communication.

The signature verifier remains a host-provided callback. The test signature is a fixture, not cryptography.
