# HEE-004 — Controlled inheritance staging

**Status:** Prototype implementation; draft PR. This stage stores an approved candidate as immutable data. It does not activate or apply it to a live configuration.

## Required gates

1. Candidate and baseline are canonicalized as strict JSON objects; SHA-256 digests are recomputed locally.
2. The supplied HEE-003 report must say `ACCEPT` and its baseline/candidate digests must match the exact bytes being staged.
3. A host-owned evaluation verifier must independently re-run or otherwise validate the HEE-003 report. The proposal generator cannot supply or replace this verifier.
4. An `InheritanceApproval` must bind the owner identity, action, exact baseline digest, exact candidate digest, exact evaluation-report digest and expiry.
5. A host-owned approval verifier must authenticate the approval. This module does not implement signatures or identity authentication.
6. A durable audit append must succeed before the evidence store is written.
7. Candidate bytes are written to a content-addressed store; the returned digest is checked.
8. A final audit event records successful staging.

Any failed gate denies staging. If the final audit append fails after the content write, the bytes may remain as an unreferenced immutable object; no activation occurs and the function does not return success.

## Approval semantics

The required action is `evolution.inherit.stage`. The approver must equal the configured owner ID, and the approval is cryptographically/externally verified by an injected trusted callback. Self-approval by the proposal generator is not accepted as owner authorization.

## What ACCEPT and STAGED mean

HEE-003 `ACCEPT` means the supplied deterministic evaluator criteria passed. HEE-004 `STAGED` means the exact candidate bytes were stored and the audit log recorded the operation. Neither means the candidate is scientifically true, safe in every environment, active, merged, deployed, or authorized for further resource/permission changes.

## Rollback and activation boundary

The live baseline remains authoritative. HEE-004 writes only a content-addressed candidate object and returns a staging record; it does not change a live configuration pointer. Abandoning a stage leaves the baseline unchanged. Activation, pointer switching, rollback orchestration, process restart, node rollout and distributed propagation are explicitly out of scope and require a later separately approved stage.

## Trust and durability limits

The approval verifier, evaluation verifier, evidence store and audit sink must be constructed and controlled outside agent processes. The local evidence store and hash-chain audit implementation are prototype primitives: the hash chain is not externally anchored and the local audit file is not hardened for multi-process writers. SHA-256 proves byte identity, not authorship or truth.

## Tests

Tests cover exact digest binding, owner identity, approval expiry and verifier failure, independent evaluation verification, non-ACCEPT reports, mandatory pre-write audit, content-addressed storage, storage failures and final audit failures.
