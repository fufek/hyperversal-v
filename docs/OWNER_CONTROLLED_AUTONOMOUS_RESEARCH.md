# Owner-Controlled Autonomous Research

**Status: design contract; implementation is not yet complete.** This document defines acceptance requirements for the next HYPERVERSAL autonomy layer. It must not be interpreted as evidence that a running desktop STOP control, private conversation ingestion, or autonomous model training already exists.

## Governing principle

HYPERVERSAL may autonomously investigate within a bounded permission set, but it must never grant itself additional authority, weaken owner controls, publish private material, or prevent the owner from stopping it.

The repository and local runtime are separate trust boundaries. A private GitHub repository protects source visibility; it does not by itself secure a desktop process, local archives, model provider, or credentials.

## 1. Autonomous research and learning

The system may, within explicitly granted local permissions:
- analyze owner-provided conversations and prior research archives;
- generate research questions, competing hypotheses, and cross-disciplinary connections;
- retrieve public sources through explicitly configured adapters;
- preserve source locators, retrieval timestamps, source snapshots where licensing permits, hashes, extracted claims, and limitations;
- design falsifiable experiments, run bounded simulations, and retain positive, negative, failed, and inconclusive outcomes;
- propose updates to its knowledge index and model configuration.

Every derived claim must retain links to source evidence and epistemic status. Retrieval, indexing, fine-tuning, and scientific validation are distinct operations. Reading a source is not model training; a changed model must have a version, dataset manifest, evaluation suite, regression results, and rollback path. No unsupported claim may be promoted to established fact.

## 2. Human consultation

When evidence is insufficient, sources conflict, a decision exceeds the granted policy, or a run reaches a defined uncertainty/resource boundary, create a durable consultation request containing:
- the exact unresolved question and context;
- what was attempted and archived attempt identifiers;
- competing explanations and evidence for/against each;
- missing data or decisions required;
- recommended next steps, risks, and the consequence of taking no action.

The request enters a waiting_for_owner state. The system must not silently guess, broaden its permissions, or continue a blocked action. Owner answers are appended to the audit trail and become inputs only within the approved scope.

## 3. Owner-controlled STOP

The desktop application must expose a prominent, directly accessible STOP control. The runtime must also expose an owner-authenticated local control interface so stopping does not depend on a working research UI.

STOP is a durable, highest-priority control state. On activation it must:
1. atomically persist STOPPED before acknowledging success;
2. prevent scheduling and starting any new research, ingestion, training, publication, or update task;
3. signal running jobs to cancel cooperatively and terminate managed child processes after a bounded grace period;
4. block model/index updates and all outbound publication;
5. preserve completed artifacts and write an interruption record for incomplete work;
6. remain latched across application restart and machine reboot.

A task must check the control state before starting and at defined checkpoints. Long-running child processes must be supervised. A UI-only flag or a cancellation request that can be ignored is not an acceptable STOP implementation.

Resume is possible only through an explicit owner-authenticated action. Restarting the application, a scheduled workflow, or a worker must never clear STOP. If the control service is unavailable or its state cannot be verified, the system fails closed: no new work starts.

The STOP control must be tested against queued jobs, active subprocesses, interrupted writes, restart/reboot, simultaneous scheduling, and publication races. The owner must be able to stop even when network access is unavailable.

## 4. Permission separation and private/public boundary

Use separate identities, credentials, storage roots, and interfaces for:
- **Private owner workspace:** conversations, private hypotheses, local archives, credentials, and unapproved discoveries.
- **Research runtime:** only the read/compute permissions explicitly granted by the owner; no repository administration or permission-management authority.
- **Public knowledge service/model:** public sources and only individually approved, sanitized exports. It receives no direct access to private workspace paths, secrets, or conversation history.

Public export is a separate, owner-approved action with a preview, exact manifest, redaction check, and audit event. Autonomous internal learning does not imply consent to publish. The public model cannot write to the private ledger or control plane.

## 5. Authority invariants

- Only the owner may change permissions, resume after STOP, approve publication, or authorize privileged configuration changes.
- Research components cannot edit their own permission policy or control credentials.
- No worker, plugin, scheduled job, model, or pull request can override STOP.
- CI and pull requests may propose code; they do not merge themselves into protected branches.
- Least privilege, explicit resource budgets, network allowlists, and auditable actions are mandatory.
- Owner control must not rely solely on a GitHub account or an internet connection.

## 6. Required states and audit events

Minimum lifecycle states: QUEUED, RUNNING, WAITING_FOR_OWNER, CANCEL_REQUESTED, STOPPED, COMPLETED, FAILED, INCOMPLETE.

Every transition records a UTC timestamp, actor, previous/new state, task ID, reason, policy version, and relevant artifact hashes. Logs are append-only; incomplete results must never be presented as completed findings.

## 7. Delivery gates

Implementation is staged and must not be advertised as complete until independently tested:
1. **Control kernel:** durable STOP latch, owner-authenticated resume, fail-closed startup, audit log.
2. **Scheduler/process supervision:** admission checks, cooperative cancellation, bounded child-process termination, race tests.
3. **Desktop controls:** visible STOP state, status, pending consultations, and owner-only resume.
4. **Private knowledge ingestion:** explicit local opt-in, data minimization, provenance, deletion/retention controls.
5. **Consultation queue:** durable question records and owner response workflow.
6. **Public exchange:** allowlisted public-only inputs plus owner-approved export; no private data path.
7. **Learning/evaluation:** versioned knowledge/model updates, benchmark suite, regression gate, rollback.

A stage is complete only when code, tests, documentation, and CI evidence exist. Until then, this document is a target specification, not an implemented safety guarantee.