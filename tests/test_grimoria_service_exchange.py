import sqlite3

import pytest

from hv5.grimoria_service_exchange import ExchangeError, GrimoriaServiceExchange
from hv5.grimoria_treasury import InternalTreasury


def funded(tmp_path):
    path = tmp_path / "exchange.sqlite3"
    ledger = InternalTreasury(path)
    ledger.issue_reward(agent_id="agent:buyer", amount=60, idempotency_key="seed",
                        task_id="SEED-1", evidence_refs=["fixture:seed"],
                        approved_by="human:owner", quality_gate_passed=True)
    return path


def test_offer_reserves_funds_and_settlement_pays_provider(tmp_path):
    path = funded(tmp_path)
    market = GrimoriaServiceExchange(path)
    order = market.create_offer(order_id="ORD-1", buyer_id="agent:buyer",
        task_id="TASK-1", title="Review dataset", description="Independent review",
        bounty=25)
    assert order["status"] == "open"
    assert market.ledger.balance("agent:buyer") == 35
    assert market.ledger.balance("escrow:exchange:ORD-1") == 25
    market.accept_offer(order_id="ORD-1", provider_id="agent:reviewer")
    with pytest.raises(ExchangeError):
        market.settle(order_id="ORD-1", approved_by="agent:buyer")
    settled = market.settle(order_id="ORD-1", approved_by="human:owner")
    assert settled["status"] == "settled"
    assert market.ledger.balance("agent:reviewer") == 25
    assert market.ledger.balance("escrow:exchange:ORD-1") == 0
    assert market.ledger.audit()["unbalanced_transactions"] == []
    assert market.audit()["orders_by_status"]["settled"] == 1


def test_cancel_refunds_reserved_bounty(tmp_path):
    path = funded(tmp_path)
    market = GrimoriaServiceExchange(path)
    market.create_offer(order_id="ORD-2", buyer_id="agent:buyer",
        task_id="TASK-2", title="Transcribe source", description="Transcription task",
        bounty=15)
    cancelled = market.cancel(order_id="ORD-2", cancelled_by="agent:buyer")
    assert cancelled["status"] == "cancelled"
    assert market.ledger.balance("agent:buyer") == 60
    assert market.ledger.balance("escrow:exchange:ORD-2") == 0


def test_insufficient_funds_self_accept_and_duplicate_accept_are_rejected(tmp_path):
    path = funded(tmp_path)
    market = GrimoriaServiceExchange(path)
    with pytest.raises(ExchangeError):
        market.create_offer(order_id="ORD-X", buyer_id="agent:buyer",
            task_id="TASK-X", title="Too costly", description="No funds",
            bounty=1000)
    market.create_offer(order_id="ORD-3", buyer_id="agent:buyer",
        task_id="TASK-3", title="Review", description="Review",
        bounty=10)
    with pytest.raises(ExchangeError):
        market.accept_offer(order_id="ORD-3", provider_id="agent:buyer")
    market.accept_offer(order_id="ORD-3", provider_id="agent:provider")
    with pytest.raises(ExchangeError):
        market.accept_offer(order_id="ORD-3", provider_id="agent:other")


def test_order_events_are_append_only_and_orders_cannot_be_deleted(tmp_path):
    path = funded(tmp_path)
    market = GrimoriaServiceExchange(path)
    market.create_offer(order_id="ORD-4", buyer_id="agent:buyer",
        task_id="TASK-4", title="Review", description="Review",
        bounty=5)
    with pytest.raises(sqlite3.IntegrityError, match="cannot be deleted"):
        with market._connect() as db:
            db.execute("DELETE FROM exchange_orders")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        with market._connect() as db:
            db.execute("UPDATE exchange_events SET actor_id='tampered'")
