from hv5.grimoria_grt_dashboard import snapshot
from hv5.grimoria_service_exchange import GrimoriaServiceExchange
from hv5.grimoria_treasury import InternalTreasury, TREASURY_ACCOUNT


def test_dashboard_reports_balances_orders_and_history_read_only(tmp_path):
    path = tmp_path / "dashboard.sqlite3"
    ledger = InternalTreasury(path)
    ledger.issue_reward(agent_id="agent:buyer", amount=40, idempotency_key="seed",
        task_id="SEED", evidence_refs=["test:fixture"], approved_by="human:owner",
        quality_gate_passed=True)
    market = GrimoriaServiceExchange(path)
    market.create_offer(order_id="DASH-1", buyer_id="agent:buyer", task_id="TASK-1",
        title="Research", description="Research service", bounty=10)
    before = ledger.audit()
    view = snapshot(path)
    assert view["unit"] == "internal_GRT"
    assert view["external_value"] is False
    assert view["agent_balances"]["agent:buyer"] == 30
    assert view["escrow_balances"]["escrow:exchange:DASH-1"] == 10
    assert view["open_orders"][0]["order_id"] == "DASH-1"
    assert len(view["transactions"]) == 2
    assert snapshot(path)["ledger_audit"] == before


def test_dashboard_history_limit_is_bounded(tmp_path):
    path = tmp_path / "dashboard.sqlite3"
    InternalTreasury(path)
    import pytest
    with pytest.raises(ValueError):
        snapshot(path, history_limit=0)
