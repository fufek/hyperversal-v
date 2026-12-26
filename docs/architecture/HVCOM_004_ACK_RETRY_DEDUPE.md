# HVCOM-004 — Authenticated acknowledgements, retry, and receiver deduplication

Status: draft implementation slice, stacked on HVCOM-003.

## Sender queue

The durable queue schema advances to version 2 with per-message attempt count, next-attempt timestamp, last-attempt timestamp, and a dead-letter registry. claim_due atomically records an attempt before returning the message. Retry delay is exponential and bounded by caller-supplied base and maximum delays. A caller-supplied maximum attempt count moves exhausted messages to dead-letter review; they are not silently deleted or retried forever.

A crash after a claim can delay the next attempt, but the message remains durable. The scheduler does not perform network I/O.

## Recipient acknowledgement

A receipt binds message ID, recipient identity, payload SHA-256, and acknowledgement timestamp. The sender accepts it only after a host-owned acknowledgement verifier validates the recipient signature and all fields match the queued message. Repeated valid acknowledgements are idempotent.

The legacy local acknowledge(message_id) method remains for existing controlled tests and local administrative use; it is not suitable as a network-facing acknowledgement endpoint. Network-facing integrations must use acknowledge_receipt.

## Durable receiver deduplication

The receiver verifies the sender envelope, writes the message to a local SQLite inbox, commits the write, and only then asks a host-owned signer to issue a receipt. Repeated delivery of the same ID and same sender/recipient/digest returns duplicate and does not create another inbox row. Reuse of an ID with different identity or digest is rejected.

The receiver stores payloads but deliberately does not execute application side effects. An application consumer must make its own processing idempotent and coordinate any side effect with its durable processed-state record. This slice does not claim exactly-once business effects.

## Failure behavior and limits

- No route or lost acknowledgement may cause redelivery; receiver deduplication prevents duplicate inbox records.
- Invalid signatures, mismatched receipts, and message-ID collisions fail closed.
- Retry exhaustion moves a message to dead-letter review.
- The host owns all signing and verification callbacks.
- SQLite is local single-host storage; no sockets, network transport, key management, encryption at rest, distributed locks, or multi-host guarantees are added.
- The caller supplies time and retry policy. Production scheduling requires trusted clocks and a host-controlled scheduler.
- A valid receipt proves possession of the host-managed recipient signing key under the verifier trust policy; it does not prove downstream application work completed unless durable inbox commit defines acceptance.

## Validation

Tests cover receiver restart and duplicate delivery, message-ID collision, invalid signatures, authenticated and mismatched receipts, bounded exponential retries, retry exhaustion, dead-letter persistence, and acknowledgement stopping further retries.