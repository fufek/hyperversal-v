# Grimoria GRT control plane (experimental)

This increment connects three experimental components: crash-recoverable escrow,
a read-only treasury dashboard, and a provenance/review gate for bounty settlement.
It remains an internal accounting prototype. GRT has no external monetary value.
No real issuance, cash conversion, blockchain transaction, or autonomous payout is enabled.

## 1. Escrow recovery and concurrency

`hv5.grimoria_service_exchange.GrimoriaServiceExchange` persists intent states before
ledger operations:

- `funding_pending` -> `open`
- `accepted` -> `settling` -> `settled`
- `open` -> `cancelling` -> `cancelled`

Ledger transfers use deterministic idempotency keys. If a process stops after the
ledger leg but before the order status update, calling `recover_pending()` replays
the same ledger request and completes the status transition without a second payment.
SQLite `BEGIN IMMEDIATE` serializes acceptance and state changes; order IDs cannot
be reused with different offer contents. The event table and ledger remain append-only.

This protects against ordinary process interruption and duplicate requests. It is
not a distributed consensus protocol; use one SQLite database on a local filesystem,
not a shared network filesystem.

## 2. Read-only dashboard

Run locally:

```bash
PYTHONPATH=. python -m hv5.grimoria_grt_dashboard ./data/grimoria/grt.sqlite3
```

Optional JSON export:

```bash
PYTHONPATH=. python -m hv5.grimoria_grt_dashboard ./data/grimoria/grt.sqlite3 \
  --history-limit 100 --output grt-dashboard.json
```

The snapshot contains internal issuance totals, agent and escrow balances, common
treasury balance, transaction history, open/accepted offers, and ledger audits.
It does not mutate balances or create accounts.

## 3. Reward evidence and independent review

`hv5.grimoria_reward_gate.GrimoriaRewardGate` compares a verified report manifest
with a GitHub Actions run metadata object. The caller must fetch that object from
the GitHub Actions REST API using an authenticated trusted integration. The gate
checks repository, run ID, workflow ID allowlist, completed/success conclusion,
push event, allow-listed branch, and exact commit SHA.

Before approval, the report bundle must already have passed
`deploy/grimoria/report_client.py` verification (manifest and file SHA-256,
path safety, size limits, repository binding). The gate stores the manifest and
report digests, run/commit provenance, agent, reviewer, decision, and rationale
in an append-only table. The reviewer must be a human actor distinct from the
performing agent. Rejected reviews cannot release escrow.

Settlement now requires a matching persisted approval record. Recovery of a
`settling` order also checks that an approved human review exists.

Important limitation: the current module validates a metadata object supplied by
its caller; it does not fetch GitHub itself or authenticate caller identity. The
production HTTP adapter must retrieve run metadata directly from GitHub, bind
the report artifact to that run, and derive human/agent identities from the
authenticated request context. Actor ID prefixes alone are not authentication.

## Tests

`tests/test_grimoria_service_exchange.py` covers:
- escrow funding and refund,
- review-gated settlement,
- rejection of bogus approvals and self-review,
- recovery after a simulated crash between durable intent and ledger settlement,
- concurrent acceptance (exactly one winner),
- append-only event history.

`tests/test_grimoria_grt_dashboard.py` checks dashboard values and read-only behavior.

All changes are on `experiment/grimoria-self-hosted-runtime` and remain in Draft PR
#131. No changes are made to `main`.
