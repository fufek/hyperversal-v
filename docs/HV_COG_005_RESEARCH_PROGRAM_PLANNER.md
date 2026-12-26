# HV-COG-005 — Bounded multi-stage research program planner

Status: draft implementation slice, stacked on HV-COG-004.

## Purpose

HV-COG-005 represents a research effort as a bounded program rather than a single next-step proposal. A program contains a goal, research questions, dependent tasks, explicit completion criteria, milestones, and resource ceilings.

## Planning behavior

1. Validate the program schema and all referenced question/task identifiers.
2. Reject unknown dependencies, duplicate identifiers, and cyclic task graphs.
3. Produce a deterministic topological order with lexical tie-breaking.
4. Verify the existing cognitive memory ledger before reading events.
5. Match completion criteria against explicit event type, entity identifier, and optional outcome.
6. Ask a required host-owned evidence verifier to accept each matching event. Missing, false, or raising verifiers do not satisfy criteria.
7. Mark tasks as blocked, ready, in progress, or completed. A dependent task is blocked until every dependency is completed.
8. Derive milestone status and propose the first eligible task in deterministic order.
9. Return budget ceilings and governance flags without reserving or spending resources.

## Evidence semantics

A task is complete only when all its declared criteria have matching ledger events accepted by the host verifier. The planner does not interpret narrative claims as proof. The verifier must be constructed and controlled outside agent processes; agents must not be able to replace it or alter its trust policy.

A host-verified event is still not equivalent to scientific truth. Its meaning is limited to the verifier's own documented checks and trust boundary. Evidence hashes in the ledger establish integrity relative to recorded digests, not authorship or truth.

## Governance

The module is proposal-only:
- no experiment execution or external provider calls;
- no resource allocation or reservation;
- no memory writes;
- no source-code changes, permission changes, replica activation, merge, release, or deployment;
- execution and resource use require separate owner approval, a frozen protocol, and explicit budget authorization.

The budget fields are ceilings supplied by the program author, not actual cost estimates, reservations, or proof that a task fits a live resource pool.

## Limitations

This slice does not generate research questions or hypotheses, discover sources, estimate task durations, optimize schedules, perform causal inference, or synchronize memory across nodes. It relies on the existing local single-writer memory ledger. No external protected checkpoint, cryptographic identity, distributed consensus, or multi-writer coordination is implemented.

The deterministic order is a transparent dependency order, not an empirically optimal research schedule. A later stage may add risk/impact prioritization only after preregistered evaluation against simple baselines.
