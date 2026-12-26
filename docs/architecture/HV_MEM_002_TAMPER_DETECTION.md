# HV-MEM-002 — tamper-evident history and replica comparison

## Purpose

This slice adds deterministic integrity observations across archive checkpoints
and replica inventories. It reports anomalies; it does not infer malicious
intent, determine historical truth, or automatically repair or delete records.

## Checkpoint chain

A checkpoint binds a monotonically increasing sequence number, a verified
portable archive digest, a sorted inventory of object digests, and the digest
of the previous checkpoint. Canonical JSON plus SHA-256 produces a stable
checkpoint fingerprint.

The transition inspector can compare adjacent checkpoints and optionally
check a previous checkpoint fingerprint and expected sequence supplied by a
host-held trusted anchor. It reports:
- `ANCHOR_MISSING`, `TRUSTED_ANCHOR_MISMATCH`;
- `ROLLBACK_OR_REPLAY`, `SEQUENCE_GAP`, `SEQUENCE_MISMATCH`;
- `CHAIN_BREAK`;
- `OBJECTS_REMOVED` and `OBJECTS_ADDED`.

Added objects are informational. Removed objects, sequence anomalies, and
chain/anchor breaks are surfaced as findings; no content is erased.

## Replica comparison

Exact object inventories from independently identified replica labels are
compared. Outcomes are `INSUFFICIENT`, `CONVERGED`, or `DIVERGENT`.
A divergent inventory is preserved as a finding. There is deliberately no
majority vote, automatic winner, or assumption that matching replicas are
independent in ownership or source.

## Security boundaries

- A hash chain alone does not stop an attacker who can rewrite the entire
  chain. Rollback detection requires a trusted checkpoint retained outside the
  archive under separate control.
- Checkpoint fingerprints are not digital signatures. This slice does not
  authenticate node identity, source authorship, clocks, or operator
  independence.
- Inventory divergence detects missing/different object sets, not semantic
  edits that were repackaged as new objects with plausible metadata.
- No network, peer discovery, replication scheduler, key management,
  immutable remote anchor, automatic repair, quarantine, alert delivery, or
  content truth ranking is implemented.
- An anomaly is not proof of malicious manipulation. It can result from
  legitimate deletion, incomplete transfer, migration, or inconsistent
  snapshots and requires review.
- No content is executed, merged, published, or activated.

## Validation

Tests cover valid chained additions, removals, broken chains, rollback/replay,
external anchor mismatch, missing prior checkpoints, replica divergence,
insufficient replicas, and malformed inventory data.
