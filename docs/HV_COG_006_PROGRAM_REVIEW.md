# HV-COG-006 — Evidence conflict review and adaptive program replanning

Status: draft implementation slice, stacked on HV-COG-005.

## Purpose

HV-COG-006 reviews a multi-stage program against the current verified memory ledger. It identifies incompatible evidence, stale criteria, partial completion, dependency blocks, and proposes a next review action.

## Review model

- Re-validate the program and its dependency graph.
- Verify the memory ledger before reading events.
- Pass matching records through a required host-owned evidence verifier.
- Treat verifier exceptions and rejected records as untrusted; they cannot satisfy criteria.
- Detect incompatible verified outcomes for the same criterion entity and event type.
- Never resolve disagreement by recency, majority vote, or a hidden confidence score.
- Support optional `max_age_events` on a completion criterion. This compares the event sequence with the current ledger head; it is a deterministic freshness heuristic, not wall-clock age.
- Report task states: ready, in_progress, completed, blocked, stale, or conflicted.
- Keep dependent tasks blocked until all prerequisites are completed.
- Propose a next action: resolve conflict, refresh evidence, complete remaining criteria, review a ready task, or seek independent review after all declared tasks are complete.

## Conflict semantics

A task criterion is conflicted when the host verifier accepts more than one distinct non-empty outcome for the same event type and entity. All accepted event hashes and outcome labels are retained in the report. The planner does not decide which result is correct. Resolution requires a separately reviewed process that records new evidence and rationale; this module does not write or rewrite memory.

## Governance

This module is analysis and proposal only. It cannot run tasks, call providers, change memory, allocate resources, modify source code, change permissions, activate nodes, merge, release, or deploy. It sets execution and resource-allocation authorization to false. Owner approval remains required for any execution or resource use.

The verifier must be a trusted host-side component that agents cannot replace. A verifier's acceptance is not a proof of scientific truth.

## Limitations

Freshness is based on ledger sequence count, not time. This module does not provide causal reasoning, statistical evidence synthesis, cryptographic authorship, external checkpointing, or distributed memory synchronization. It does not infer that a newer result supersedes an older one. Conflicting records remain visible until independently resolved.
