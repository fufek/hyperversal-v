# HVCOM-001 — simulated distributed communication fabric

## Goal

Provide a deterministic, bounded model for node-to-node message routing and
store-and-forward behavior during network partitions. This is a simulator, not
a production network stack.

## Included

- Explicit node registration and manually controlled undirected links.
- Deterministic breadth-first route selection.
- Message envelopes binding sender, recipient, ID, validity interval, payload
  digest, and signature bytes.
- Required host-owned signature-verification callback.
- In-memory queueing when no route exists and forwarding after a route returns.
- Duplicate message-ID rejection and expiry handling.
- Bounded payload (1 MiB) and pending queue (configurable).

## Safety and trust boundaries

- No sockets, network listeners, peer discovery, DNS, radio, optical links,
  hardware control, or external transmission.
- The verifier callback must be supplied by trusted host code. This module
  does not implement cryptography, key issuance, revocation, identity proof,
  or trust-domain enrollment.
- Replay tracking and pending messages are in-memory only; restart loses them.
  Production requires durable anti-replay state, authenticated time handling,
  key lifecycle, and externally anchored audit.
- This simulation does not establish physical independence of nodes or
  operators. Matching signatures do not establish truthful content.
- Message payloads are opaque bytes; they are not executed or interpreted.
- There is no automatic node creation, authority inheritance, self-replication,
  procurement, manufacturing, or deployment.

## Next stages

After this simulator is independently reviewed: durable outbox/inbox and
anti-replay persistence; authenticated peer enrollment; conflict-aware
synchronization of evidence archives; delay-tolerant scheduling; and only
later a separately reviewed transport adapter for controlled environments.
