# ADR-003: Evidence-First Memory

- **Status:** Proposed
- **Date:** 2026-12-26
- **Decision owner:** Repository owner

## Context
Long-lived distributed knowledge must remain traceable and correctable without rewriting source evidence.

## Decision
Separate immutable content-addressed evidence from rebuildable derived knowledge indexes. Every claim links to source artifacts and validation level. Corrections append new records and preserve history.

## Consequences
Benefits: tampering is detectable; indexes can be rebuilt; contradictory claims retain provenance; replication is digest-verifiable.

Costs: storage and metadata overhead; migration and retention policies are necessary; hashes prove integrity relative to a digest, not truth.

## Alternatives rejected
A mutable shared knowledge base risks silent loss of provenance. Replicating only summaries is insufficient for independent verification.
