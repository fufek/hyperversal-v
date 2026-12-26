# Grimoria agent economy — controlled task and reward workflow

**Status:** experimental pilot; not autonomous.  
**Currency:** internal GRT only; no external monetary value or blockchain.

## Implemented workflow

1. A human or trusted coordinator creates a task.
2. A coordinator assigns it to one stable agent ID.
3. The assigned agent submits a versioned submission with evidence references.
4. A different agent or reviewer records an explicit accept/reject decision and rationale.
5. A human approver explicitly authorizes GRT issuance for an accepted submission.
6. The system links the ledger transaction to the submission and exposes task status and balances.

## Safety and research integrity

- No initial balances or automatic stipends. Balances start at zero.
- Only the assigned agent may submit.
- Self-review is rejected.
- Rejected or unreviewed submissions cannot be paid.
- GRT issuance requires a human approver, a recorded accepted review, and evidence references.
- The ledger enforces the cumulative per-task reward cap, double-entry accounting, idempotency, and append-only transaction history.
- Task, assignment, submission, review, and reward-link records are append-only.
- No agent can mint tokens, approve its own work, or withdraw from the common treasury.
- Candidate discoveries and output volume are not reward criteria.
- GRT balances are accounting metadata, not scientific quality scores.

## Important integration boundary

The current library accepts stable actor IDs as parameters; it does not authenticate them. A production adapter must derive actor identity from authenticated execution context and bind evidence references to verified GitHub commits, CI runs, and reviewed artifacts. The `human:` prefix is a pilot policy convention, not an authentication mechanism.

This pilot has no scheduler, autonomous task market, bidding, background agents, or automatic reward approval. It does not create a persistent live treasury instance or issue any real balances by itself.

## Acceptance tests

- Complete assignment → submission → independent review → human-approved reward.
- Reject unassigned submissions and duplicate assignments.
- Reject self-review, agent-authorized issuance, and rejected/unreviewed submissions.
- Enforce per-task caps and prevent duplicate rewards.
- Verify balances, ledger balance, and append-only workflow records.
