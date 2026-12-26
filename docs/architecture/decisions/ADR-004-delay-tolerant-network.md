# ADR-004: Delay-Tolerant Asynchronous Network

- **Status:** Proposed
- **Date:** 2026-12-26
- **Decision owner:** Repository owner

## Context
Nodes may be intermittently connected or separated by delays too large for synchronous coordination. Messages can be duplicated, reordered or delayed.

## Decision
Use signed versioned envelopes, durable outbox/inbox queues, store-and-forward relays, at-least-once delivery with deduplication, and local policy enforcement. A receipt acknowledgment never authorizes the payload action.

## Consequences
Benefits: intermittent-link tolerance; preserved message provenance; local autonomy and later reconciliation.

Costs: duplicate handling and idempotency are mandatory; freshness and revocation are difficult during partitions; not all data types can use eventual consistency.

## Alternatives rejected
Synchronous RPC as the only model assumes continuous connectivity. Exactly-once delivery is not supportable end-to-end without stronger application-level assumptions.
