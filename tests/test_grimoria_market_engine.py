import pytest

from hv5.grimoria_market_engine import GrimoriaMarketEngine, MarketEngineError
from hv5.grimoria_treasury import InternalTreasury


def funded(path, amount=100):
    ledger = InternalTreasury(path)
    ledger.issue_reward(agent_id="agent:buyer", amount=amount,
        idempotency_key="market-seed", task_id="SEED-MARKET",
        evidence_refs=["test:seed"], approved_by="human:test",
        quality_gate_passed=True)
    return ledger


def offer(engine, order_id, task_id, bounty=10):
    engine.exchange.create_offer(order_id=order_id, buyer_id="agent:buyer",
        task_id=task_id, title="Research task", description="Explicit research request",
        bounty=bounty)
    engine.publish_requirements(order_id=order_id,
        required_capabilities=["source-analysis"], min_bounty=5)


def test_plan_is_read_only_and_matches_explicit_capabilities(tmp_path):
    path = tmp_path / "market.sqlite"
    ledger = funded(path)
    engine = GrimoriaMarketEngine(path, heartbeat_ttl=120)
    offer(engine, "M-1", "T-1")
    engine.register_agent(agent_id="agent:alpha",
        capabilities=["source-analysis", "paleography"],
        min_bounty=5, max_concurrent=1, now=1000)
    before = ledger.audit()
    plan = engine.plan(now=1050)
    assert len(plan) == 1
    assert plan[0]["recommended_agent"] == "agent:alpha"
    assert engine.exchange.get_order("M-1")["status"] == "open"
    assert ledger.audit() == before


def test_expired_or_disabled_agents_are_not_matched(tmp_path):
    path = tmp_path / "market.sqlite"
    funded(path)
    engine = GrimoriaMarketEngine(path, heartbeat_ttl=60)
    offer(engine, "M-2", "T-2")
    engine.register_agent(agent_id="agent:stale", capabilities=["source-analysis"], now=100)
    engine.register_agent(agent_id="agent:disabled", capabilities=["source-analysis"],
                          enabled=False, now=100)
    assert engine.plan(now=200) == []


def test_dispatch_requires_explicit_opt_in_and_respects_capacity(tmp_path):
    path = tmp_path / "market.sqlite"
    funded(path)
    engine = GrimoriaMarketEngine(path, heartbeat_ttl=120)
    offer(engine, "M-3", "T-3")
    offer(engine, "M-4", "T-4")
    engine.register_agent(agent_id="agent:worker",
        capabilities=["source-analysis"], max_concurrent=1, now=1000)
    with pytest.raises(MarketEngineError, match="confirm_dispatch"):
        engine.dispatch(order_id="M-3", agent_id="agent:worker", now=1000)
    # A dry plan never reserves or accepts an order.
    assert engine.exchange.get_order("M-3")["status"] == "open"
    assert len(engine.plan(now=1000)) == 1
    result = engine.dispatch(order_id="M-3", agent_id="agent:worker",
                             confirm_dispatch=True, now=1000)
    assert result["status"] == "accepted"
    assert result["provider_id"] == "agent:worker"
    assert engine.plan(now=1000) == []
    assert engine.audit()["dispatch_events"] == 1


def test_best_candidate_is_deterministic_and_self_dealing_is_excluded(tmp_path):
    path = tmp_path / "market.sqlite"
    funded(path)
    engine = GrimoriaMarketEngine(path, heartbeat_ttl=120)
    offer(engine, "M-5", "T-5")
    engine.register_agent(agent_id="agent:buyer", capabilities=["source-analysis"], now=1000)
    engine.register_agent(agent_id="agent:zeta",
        capabilities=["source-analysis", "extra"], now=1000)
    engine.register_agent(agent_id="agent:alpha",
        capabilities=["source-analysis"], now=1000)
    assert engine.plan(now=1000)[0]["recommended_agent"] == "agent:alpha"


def test_registration_rejects_bad_capability_and_non_agent_namespace(tmp_path):
    path = tmp_path / "market.sqlite"
    funded(path)
    engine = GrimoriaMarketEngine(path)
    with pytest.raises(MarketEngineError):
        engine.register_agent(agent_id="human:operator", capabilities=["source-analysis"])
    with pytest.raises(MarketEngineError):
        engine.register_agent(agent_id="agent:bad", capabilities=[])


def test_concurrent_dispatches_cannot_overbook_one_agent_across_engine_instances(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    path = tmp_path / "market-concurrent.sqlite"
    funded(path)
    first = GrimoriaMarketEngine(path, heartbeat_ttl=120)
    second = GrimoriaMarketEngine(path, heartbeat_ttl=120)
    offer(first, "M-C1", "T-C1")
    offer(first, "M-C2", "T-C2")
    first.register_agent(agent_id="agent:single-slot",
        capabilities=["source-analysis"], max_concurrent=1, now=1000)

    def dispatch(engine, order_id):
        try:
            return engine.dispatch(order_id=order_id, agent_id="agent:single-slot",
                                   confirm_dispatch=True, now=1000)["order_id"]
        except MarketEngineError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda item: dispatch(*item), [
            (first, "M-C1"), (second, "M-C2")
        ]))
    assert sum(value is not None for value in results) == 1
    accepted = first.exchange.order_book(status="accepted")
    assert len(accepted) == 1
    assert accepted[0]["provider_id"] == "agent:single-slot"
