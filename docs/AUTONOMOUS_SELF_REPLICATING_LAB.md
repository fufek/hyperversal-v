# HYPERVERSAL — Autonomous and Reproducibly Replicable Laboratory

## Objective

HYPERVERSAL is intended to become a continuously improvable research laboratory:
it can propose questions, select registered research operations, execute bounded
experiments, preserve evidence, evaluate outcomes, and prepare new reproducible
instances of its own software.

"Autonomous" means bounded operation under an explicit policy. It does not mean
unrestricted authority, consciousness, independent ownership, or permission to
publish, spend money, acquire infrastructure, or alter protected branches.

"Self-replicating" means creating verifiable, inert source replicas from an
identified project state. It does not mean self-propagation, persistence,
concealment, privilege escalation, credential copying, or execution on other
systems.

## Current implementation in this workstream

### Bounded autonomous runtime

`hv5.autonomy.runtime.AutonomousResearchRuntime`:
- accepts only task types registered by trusted application code;
- requires caller-supplied owner-authorization and STOP checks;
- bounds tasks, elapsed time and declared cost units per run;
- records completed and failed tasks in an append-only JSONL event stream;
- hash-chains events to make modifications detectable;
- retains unexecuted tasks when STOP, authorization or budgets block admission.

The runtime does not execute generated code, install modules, spawn agents,
schedule itself, or run distributed workers. STOP and time limits are checked
between tasks; an already-running handler is not forcibly preempted.

### Controlled replication

`hv5.core.replication`:
- copies eligible source files to a new destination outside the source tree;
- excludes Git history, credentials, private keys, environment files, owner
  control state, caches, virtual environments and symlinks;
- records source commit label, file sizes and SHA-256 digests;
- verifies copied files and the manifest;
- does not execute, install, publish or transmit the replica.

Example:

```bash
hv5-replicate create --source . --destination ../hyperversal-replica \
  --source-commit <reviewed-commit-sha>
hv5-replicate verify ../hyperversal-replica
```

The replica is inert until its owner explicitly reviews and starts it.

## Intended research cycle

1. Observe: collect permitted, provenance-bearing source material.
2. Ask: generate research questions and competing hypotheses.
3. Plan: select registered modules and declare measurable acceptance criteria.
4. Gate: check STOP, owner authorization, dependency status and resource budgets.
5. Execute: run only reviewed application handlers in a bounded environment.
6. Verify: test outputs, provenance, integrity and reproducibility independently.
7. Learn: record what changed, what failed, uncertainty and unresolved questions.
8. Replicate: prepare an inert source replica with a manifest and verification report.
9. Review: owner decides whether to promote modules, integrate branches or publish.

A failed, inconclusive or negative result is a valid research outcome. Repeating
the same computation is not independent replication. Hash integrity is not
scientific truth.

## Replication maturity levels

- R0 — documented architecture.
- R1 — local inert source snapshot with file hashes (implemented here).
- R2 — clean-environment installation and deterministic smoke tests.
- R3 — isolated replica startup after explicit owner authorization.
- R4 — owner-approved synchronization of reviewed updates between instances.
- R5 — multi-instance research coordination with independent evidence review.

This PR implements R1 only. It does not claim that a second HYPERVERSAL instance
has been installed, launched, synchronized or independently validated.

## Security and owner sovereignty

- The owner retains control of credentials, STOP, permissions, infrastructure,
  network access, publication, branch protection and merges.
- No self-merge to `main`; no automatic external deployment.
- No replication of secrets, owner tokens, Git credentials or private runtime state.
- No code produced by a research task is executed without a separate reviewed
  implementation and security process.
- Resource budgets are hard admission limits for this runtime, not a global
  operating-system sandbox.
- Network calls and external archive access must be explicitly configured and
  recorded; this module does not silently acquire network access.
- Every replica is inert by default and requires a human operator to inspect it.

## Roadmap

1. Integrate the owner STOP control into every scheduler and CLI entry point.
2. Add a sandboxed worker process with OS-enforced CPU, memory, filesystem and
   network restrictions plus process-level cancellation.
3. Add a clean-room replication test in CI using a temporary environment.
4. Connect research planning to registered domain modules and evidence schemas.
5. Add an owner-reviewed update proposal mechanism; never auto-merge or auto-publish.
6. Build a Research Hub view of run state, replication lineage, evidence and STOP.

Until these steps are implemented and tested, the architecture must be described
as experimental and partial.
