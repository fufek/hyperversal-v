# Genetic integrity across project generations

## Goal

Every project may produce descendants, but reproduction must not silently
corrupt the project's verified methodological identity or erase ancestry.

## Implemented safeguards

- Immutable `Genome` and `Gene` records.
- Two-parent ancestry is explicit and ordered.
- All genes from either parent are retained; shared conflicting unprotected
  genes use a deterministic child-specific inheritance choice.
- Protected genes are inherited unchanged. A conflict between protected values
  stops reproduction for human/research review.
- Mutations are explicit and may target only existing, unprotected genes.
- A SHA-256 fingerprint makes the exact genome metadata reproducibly identifiable.
- `LineageLedger` is append-only in memory, rejects unknown parents and prevents
  replacing an existing project ID. Register parents before descendants.
- `reproduce_generation` creates a validated batch of descendants. A parent can
  appear in multiple pairings and create multiple children; the complete batch is
  checked before registration, so a bad pairing does not leave a partial generation.

## Important limits

This is a software-level integrity mechanism, not biological genetics and not
proof that a research method is scientifically correct. A protected gene is
only as trustworthy as the evidence and review process that designated it.
The ledger is currently in-memory; durable lineage storage and signatures are
future work. The module handles metadata only and does not execute generated code.

## Generation protocol

Register initial projects, let each project participate in one or more pairings,
and create a branching generation with `reproduce_generation`. Validate scientific
results independently before treating any child as a successful research result.
Registered descendants can participate in later generations. Keep rejected
candidates and their fingerprints in experiment reports.
