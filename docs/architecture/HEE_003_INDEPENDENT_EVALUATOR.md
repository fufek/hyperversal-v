# HEE-003 — Independent candidate evaluator

**Status:** Prototype implementation; draft PR. This stage evaluates materialized JSON candidates only.

## Evaluation contract

The evaluator accepts a baseline, a materialized candidate, baseline-binding metadata, declared proposal paths, a host-owned evaluation policy and optional evidence bytes. It independently:
- recomputes canonical SHA-256 digests for the baseline and candidate;
- computes the structural diff rather than trusting proposal path declarations;
- checks declared paths against the actual diff and enforces the host-supplied mutable-path allowlist;
- enforces protected authority-field invariants, candidate-size and changed-path limits;
- evaluates preregistered criteria: `must_equal`, `must_not_change`, `max`, `min`, `exists`, and `absent`;
- optionally verifies supplied evidence bytes against a declared SHA-256 digest.

## Outcomes

- `ACCEPT`: all structural, policy, integrity and preregistered checks passed.
- `REJECT`: at least one substantive check failed.
- `INCONCLUSIVE`: required evidence was missing or did not match its declared digest, with no other decisive failure.

An ACCEPT is only a deterministic result under the supplied local policy and criteria. It is not owner approval, proof of scientific truth, proof of real-world safety, or authorization to inherit, merge, publish or deploy.

## Independence and trust boundaries

The evaluator does not import or call the HEE-002 variation engine. It does not accept proposal rationale or expected-effect claims as evidence. It recomputes differences and digests in a separate module. The host must construct the allowlist and preregistered criteria outside the proposal generator's control.

The evaluator is deterministic and rule-based; it is not an AI judge, formal verifier, cryptographic identity system or substitute for independent replication. Evidence digest verification establishes byte integrity relative to a supplied digest, not authorship or truth. A hash alone cannot establish that an artifact is a valid experiment or supports a claim.

Protected-field checks are defense in depth and do not replace the constitutional policy engine or operating-system enforcement.

## Deliberate exclusions

No candidate code execution, subprocess, network access, filesystem access, agent spawning, policy mutation, approval, inheritance, self-merge, release or deployment. HEE-003 returns a report only. HEE-004 will define the separate owner-approved inheritance boundary.

## Tests

Tests cover deterministic reports, independently computed diffs, stale baseline rejection, declared-path and allowlist enforcement, protected fields including nested values, preregistered criteria, evidence integrity, size limits and malformed policy definitions.
