# HVCOM-003 — Durable local message queue and restart recovery

Status: draft implementation slice, stacked on HVCOM-002.

## Scope

Adds a SQLite-backed local queue for the existing MessageEnvelope type. This is a controlled single-host test implementation, not a network transport.

## Durability and recovery

- SQLite transactions and WAL mode are used for durable local storage.
- The database is configured with synchronous=FULL.
- A message is inserted atomically only after timestamp, payload digest, and host-provided signature checks.
- Pending messages survive destruction and reconstruction of the queue object.
- Recovery revalidates the envelope digest and host-provided signature.
- Expired messages are marked expired; invalid or no-longer-verifiable messages are quarantined.
- Message identifiers remain reserved after delivery, expiry, or quarantine, preventing replay through queue re-enqueue.
- Capacity is enforced transactionally across restarts.
- Acknowledgement changes state only after the receiving application has durably accepted the message.

## Delivery semantics

The queue provides at-least-once handoff semantics, not exactly-once delivery. If a sender transmits a message and crashes before persisting its acknowledgement, the message may be transmitted again after recovery. Receiving applications must deduplicate by message ID and make their own state changes idempotent.

## Security boundary

The signature verifier is injected by the host and must not be replaceable by an agent. The database file is created with restrictive permissions where supported and direct symlink paths are rejected. This is not a hardened storage boundary: parent-directory ownership, filesystem policy, backups, disk encryption, host compromise, symlink races, and multi-process deployment require separate host-level controls.

The database contains message payloads and signatures in plaintext. No key management, signature implementation, encryption at rest, remote replication, network protocol, peer discovery, clock synchronization, or cross-host consensus is included.

## Test coverage

Tests cover queue reconstruction/recovery, durable acknowledgement, duplicate rejection after restart, expiry, signature rejection and revocation, payload tampering quarantine, capacity across restart, retry after capacity rejection, and symlink path rejection.

Passing tests demonstrate only the tested local SQLite behavior. They do not prove power-loss behavior on every filesystem, multi-host reliability, exactly-once delivery, or production readiness.
