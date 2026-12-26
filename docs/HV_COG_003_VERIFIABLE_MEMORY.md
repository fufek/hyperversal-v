# HV-COG-003 — Verifiable cognitive memory

Status: draft implementation slice, stacked on HV-COG-002.

## Purpose

Provide continuity across explicitly invoked cognitive cycles without treating stored statements as automatically true. The append-only local event ledger preserves observations, hypotheses, critiques, proposals, results, reflections, decisions, and corrections.

## Record model

Each JSONL record contains a schema version, monotonically increasing sequence, previous-record SHA-256, event type, JSON payload, and SHA-256 digest of the canonical record body. Evidence references may carry SHA-256 digests. Recall verifies the entire ledger before returning matching records.

The optional expected-head hash detects stale writers. It does not replace a multi-process lock. This implementation is single-writer; callers must serialize appends.

## Integrity and trust

- Changed, reordered, truncated, malformed, or unlinked records are rejected.
- Symlink ledger paths are rejected; files are created with restrictive mode where supported and O_NOFOLLOW is used where available.
- Hashes establish byte integrity relative to the chain, not authorship, identity, truth, completeness, or evidence independence.
- An attacker able to rewrite the whole ledger can recompute its hash chain. Production needs an externally protected checkpoint or signed anchor, authenticated writer identity, encryption policy, backup/replication, and multi-process coordination.
- No automatic conflict resolution occurs. Divergent copies remain separate until an explicit reconciliation process records their provenance.

## Governance

This module only stores and recalls data. It does not execute experiments, generate or execute source code, invoke providers, change policies or permissions, activate nodes, merge, publish, or deploy. A memory record is not an authorization. Corrections are appended as new events; history is not silently rewritten.

## Validation scope

Tests cover append/recall, provenance retention, tampering, truncated records, stale-writer detection, invalid event types, malformed evidence digests, and symlink rejection. This is a local prototype, not a hardened distributed memory service.
