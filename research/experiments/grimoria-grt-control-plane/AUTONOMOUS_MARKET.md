# Grimoria autonomous internal market — first controlled milestone

Status: experimental market planner and controlled dispatch. This is not yet a
self-running research workforce and does not create external revenue.

## What is implemented

`hv5.grimoria_market_engine.GrimoriaMarketEngine`:
- stores explicit agent capability declarations, minimum bounty, concurrency
  limits, enabled state and heartbeat timestamps;
- stores explicit capability requirements for each already-funded open offer;
- excludes disabled agents, expired/future heartbeats, the buyer, agents below
  the bounty floor, agents missing required capabilities and agents at capacity;
- ranks matches deterministically by current load, capability specificity and
  agent ID;
- plans multiple offers without over-allocating one agent's declared capacity;
- keeps planning read-only;
- dispatches only after an explicit `confirm_dispatch=True` and only to the
  current top-ranked eligible candidate; concurrent dispatches are serialized
  across threads in the local process to prevent overbooking.
- records append-only dispatch audit events.

The operator CLI is `deploy/grimoria/market_engine.py`.

## Local use

Register an agent declaration (this is not cryptographic identity verification):

```bash
PYTHONPATH=. python deploy/grimoria/market_engine.py --database ./data/grimoria/grt.sqlite3 \
  register-agent --agent-id agent:research-01 \
  --capabilities source-analysis,paleography --min-bounty 5 --max-concurrent 1
```

Set a fresh heartbeat when a worker is actually available:

```bash
PYTHONPATH=. python deploy/grimoria/market_engine.py --database ./data/grimoria/grt.sqlite3 \
  heartbeat --agent-id agent:research-01
```

Attach explicit requirements to an existing funded open exchange offer:

```bash
PYTHONPATH=. python deploy/grimoria/market_engine.py --database ./data/grimoria/grt.sqlite3 \
  set-requirements --order-id ORDER-001 --capabilities source-analysis --min-bounty 5
```

Inspect recommendations without changing the order book:

```bash
PYTHONPATH=. python deploy/grimoria/market_engine.py --database ./data/grimoria/grt.sqlite3 plan
```

Dispatch is an explicit action, not the default:

```bash
PYTHONPATH=. python deploy/grimoria/market_engine.py --database ./data/grimoria/grt.sqlite3 \
  dispatch --order-id ORDER-001 --agent-id agent:research-01 --confirm
```

## Current boundaries

- No actual agent worker/execution adapter is connected. Dispatch changes an
  open offer to accepted for the selected agent; it does not run code or prove
  the agent can complete the work.
- Agent IDs and heartbeats in this first local registry are declarations, not
  authenticated identities. Do not expose this CLI or registry as a remote API.
  The authenticated-agent adapter must be connected before unattended dispatch.
- The planner does not invent tasks or capability tags. Offers and requirements
  must be explicitly published.
- The planner does not set prices, mint GRT, approve reports, settle escrow,
  or transfer external money.
- An accepted offer still requires real evidence, live GitHub Actions provenance,
  independent human review and the existing reward gate before settlement.
- GRT is an internal non-monetary accounting unit. External revenue requires
  paying customers and an actual service/payment channel; internal matching
  volume is not revenue.

## Test coverage

The market engine tests cover explicit capability matching, stale/disabled
heartbeat exclusion, deterministic ranking, buyer self-dealing exclusion,
read-only planning, explicit dispatch confirmation and concurrency capacity.


Operational constraint: use one scheduler process per SQLite database. The
thread lock coordinates threads and engine instances inside that process; it is
not a distributed or cross-process lock. Multi-process or network-filesystem
scheduling is not supported by this prototype.
