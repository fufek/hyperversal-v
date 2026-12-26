# HTA-1 Network and Delay-Tolerant Protocol

## Goals
Support asynchronous collaboration across intermittent, slow and partitioned links. Nodes need not share a wall clock, remain online or reach a global consensus service.

## Message envelope
Required logical fields: schema_version; message_id; message_type; source_node_id; destination or routing scope; created_at and optional expires_at; key_id; correlation_id; idempotency_key; payload_digest; signature; payload.

The signature covers a canonical serialization of all security-relevant envelope fields and the payload digest. Payloads are separately validated against versioned schemas. Cryptographic algorithm choices require a dedicated implementation decision before production use.

## Delivery semantics
Initial target: at-least-once delivery with deduplication and idempotent handlers. Exactly-once delivery is not assumed. Sender retains an outbox record until durable acknowledgment or expiry policy resolves it.

Message states: CREATED, SIGNED, QUEUED, IN_TRANSIT, RECEIVED, VALIDATED, ACCEPTED, REJECTED, QUARANTINED, EXPIRED. RECEIVED confirms transport only; it does not mean the requested operation was authorized or executed.

## Store-and-forward
Relays may persist encrypted envelopes and forward when links become available. Relays cannot alter signed content. Queue limits, expiry, retry backoff and priority classes are explicit and resource-bounded.

## Receipt checks
1. Enforce size and parser limits.
2. Verify signature and key status.
3. Check schema and supported protocol version.
4. Check expiry, replay/deduplication and destination.
5. Validate payload digest.
6. Quarantine unknown message types.
7. Treat action requests as proposals requiring local policy evaluation.
8. Record acceptance/rejection and audit reference.

## Clock and replay
Wall-clock timestamps are advisory when clock uncertainty is high. Use nonces, idempotency keys, bounded validity windows where possible and monotonic local sequence numbers. High-risk authorization must not rely solely on a remote timestamp.

## Partition behavior
During a partition, nodes continue only locally authorized tasks within existing budgets. They may create immutable artifacts and queue messages. They may not infer privileges, accept stale trust roots for privileged actions or claim global consensus. Conflicting knowledge updates remain concurrent versions for reconciliation.

## Future transport
The protocol is transport-agnostic. Local IPC, LAN, internet relays and hypothetical deep-space transports are separate adapters. Interplanetary/interstellar use is a future research horizon, not a current capability.
