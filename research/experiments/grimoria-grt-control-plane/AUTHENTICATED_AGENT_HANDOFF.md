# Authenticated agent handoff from the internal market

The first market planner is now connected to the authenticated task inbox through
`hv5.grimoria_market_agent_bridge.GrimoriaMarketAgentBridge`.

## Handoff sequence

1. A buyer creates and funds an internal exchange offer.
2. The operator publishes explicit capability requirements for that offer.
3. A registered agent declares matching capabilities and sends a fresh heartbeat.
4. The bridge chooses the deterministic market recommendation.
5. The bridge verifies a one-use `human_approver` token.
6. It verifies that the offer's `task_id` already exists in the authenticated
   task economy and has an immutable allow-listed repository and full commit SHA.
7. It accepts the exchange offer and assigns that task to the same authenticated
   agent identity.
8. The agent can retrieve the task only through its authenticated inbox.
9. The agent must submit the result with a successful GitHub Actions run bound
   to the exact expected commit; an independent agent reviews it; a human
   approver separately approves any reward.

The bridge supports retry after an order has been accepted but before task
assignment completes: a retry recognizes the same accepted provider and can
complete the assignment with a fresh one-use human token. It rejects a task
already assigned to a different agent.

## In-process use

```python
from hv5.grimoria_market_agent_bridge import GrimoriaMarketAgentBridge

bridge = GrimoriaMarketAgentBridge(market_engine, authenticated_agent_service)
result = bridge.dispatch_offer(
    order_id="ORDER-001",
    human_token=one_use_human_approver_token,
)
print(result)
```

The token must be minted by the human approver's own credential holder and
must not be placed in source control, logs, or task artifacts.

## Boundaries

This is an authenticated assignment bridge, not an autonomous worker runtime.
It makes work visible in the selected agent's inbox; it does not execute the
agent's research or prove the worker is online. A worker must still run and
claim its own authenticated task, produce evidence, and submit a GitHub Actions
run. The bridge does not mint GRT, settle escrow, approve the result, or make
external payments.

The local market capability registry remains an operator-managed scheduling
hint. Authentication is enforced by the separate authenticated agent service
before the task is exposed or submitted. Do not expose the market registry or
CLI as a public remote API.
