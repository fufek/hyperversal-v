# Grimoria Internal Treasury (GRT) — experimental specification

**Status:** implementation experiment; internal accounting only.  
**Currency:** GRT (Grimoria Research Tokens).  
**External monetary value:** none. **Blockchain:** none. **External wallets or transfers:** none.

## Two coupled subsystems

1. **Token ledger:** records issuance, agent-to-agent transfers, and voluntary contributions to the common treasury.
2. **Agent economy:** defines task eligibility, evidence, independent review, reward caps, and collaboration purposes. The ledger executes approved accounting events; it does not decide whether research is true.

## Non-negotiable controls

- GRT is a non-monetary internal accounting unit. No exchange rate, redemption, sale, purchase, or external transfer exists.
- Initial balances are zero. No agent can mint tokens or approve its own reward.
- Issuance requires a task identifier, evidence references, a passed quality gate, and an independent reviewer.
- Per-task issuance is capped. Caps are policy controls, not a measure of scientific importance.
- Agent transfers require a task identifier and purpose. Self-transfer and negative balances are rejected.
- The common treasury receives voluntary contributions. No withdrawal or external payout API exists.
- Transactions use idempotency keys and balanced debit/credit postings.
- The ledger is append-only. Corrections must be represented by new compensating entries in a future, separately reviewed extension; historical rows are never edited.
- Reward quantity is not a proxy for truth, novelty, or scientific merit. Candidate discoveries, unsupported claims, output volume, and self-reported effort are not reward evidence.
- Keep performance evaluation separate from token balance to reduce gaming and collusion incentives.
- Every reward should reference verifiable work such as a commit, test run, reviewed report, or evidence record. Human approval remains mandatory in this first phase.

## Initial account model

- system:issuance: balancing account for explicitly approved issuance; it may be negative and is not spendable.
- treasury:common: shared pool; no withdrawals are implemented.
- agent:<stable-id>: agent account; balance must never be negative.

## Implemented first slice

hv5/grimoria_treasury.py provides SQLite-backed double-entry postings, idempotent reward issuance, agent transfers, voluntary treasury contributions, per-task reward caps, evidence and reviewer gates, immutable transaction/posting triggers, balances, and an audit summary.

This is a ledger primitive, not yet an autonomous market or scheduler. It does not assign tasks, assess scientific quality, create agents, or autonomously approve rewards. The reviewer/quality-gate inputs are explicit caller attestations; production integration must bind them to trusted task and CI records before any unattended operation.

## Acceptance tests

- Reject rewards without evidence, an independent reviewer, or a passed quality gate.
- Reject rewards above the configured cap and non-integer amounts.
- Reject self-transfers, insufficient funds, and invalid accounts.
- Ensure transfers and contributions are balanced and idempotent.
- Reject mutation/deletion of historical transactions and postings.
- Preserve zero external value and no blockchain/external payment interfaces.

## Deferred

- Automated task marketplace and agent bidding.
- Multi-party escrow or task budgets.
- Compensating entries and dispute workflow.
- Policy versioning and trusted reviewer identities.
- Binding evidence references to verified GitHub commits and CI runs.
- Any external monetary or crypto integration (not authorized).
