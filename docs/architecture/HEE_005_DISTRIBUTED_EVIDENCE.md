# HEE-005 — Distributed evidence comparison

**Status:** Prototype protocol and deterministic comparison function. Draft PR only.

## Purpose

HEE-005 compares already-delivered evaluation envelopes from separately enrolled nodes. It records whether the nodes independently report matching or divergent HEE-003 evaluation semantics for the exact same baseline and candidate digests.

## Protocol v1

Each envelope binds:
- protocol version;
- host-enrolled node ID and trust-domain ID;
- request ID and nonce;
- issue timestamp;
- HEE-003 report semantics;
- host-verifiable signature over canonical envelope bytes.

The host supplies the trusted node-to-domain registry and signature verifier. The function checks protocol version, request binding, replay duplicates within the submitted batch, age/future timestamps, exact candidate/baseline digests, and signature verification. Node and trust-domain IDs are not accepted merely because a peer self-asserts them.

## Outcomes

- `CONVERGED_ACCEPT`: all accepted reports meet minimum node/domain thresholds and their evaluation semantics match with ACCEPT outcomes.
- `CONVERGED_REJECT`: same conditions, with REJECT outcomes.
- `CONVERGED_INCONCLUSIVE`: same conditions, with INCONCLUSIVE outcomes.
- `DIVERGENT`: peer report semantics or outcomes disagree.
- `INSUFFICIENT`: minimum node count or independent trust-domain count is not met.

No majority vote overrides disagreement. A matching result is evidence of protocol-level agreement only; it is not scientific truth, owner approval, permission to inherit, consensus authority, or permission to activate a candidate.

## Distributed-systems boundary

This module does not implement network transport, peer discovery, identity enrollment, key management, persistent anti-replay storage, clock synchronization, consensus, quorum-based authority, replication scheduling, resource allocation, node activation, or live configuration updates. The nonce check is batch-local; production deployment requires host-owned durable replay protection and a defined key-rotation/revocation lifecycle.

The prototype assumes a host-supplied trusted registry. A compromised or incorrectly enrolled trust domain can undermine independence; organizational independence is an input to governance, not something inferred from cryptography.

## Safety

No agent can enroll nodes, change trust domains, replace the signature verifier, or alter the required thresholds from inside this module. The function is read-only with respect to node authority and returns a report, never an approval token.

## Tests

Tests cover convergent ACCEPT/REJECT results, disagreement, minimum independent domains, minimum node count, stale/future evidence, enrollment mismatch, signatures, duplicate nodes, protocol mismatch, candidate binding, and deterministic signing bytes.
