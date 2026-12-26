import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from hv5.grimoria_service_exchange import ExchangeError, GrimoriaServiceExchange
from hv5.grimoria_reward_gate import GrimoriaRewardGate, RewardGateError
from hv5.grimoria_treasury import InternalTreasury


REPO = "fufek/hyperversal-v"
RUN = {"repository": REPO, "id": 701, "workflow_id": 88, "status": "completed",
       "conclusion": "success", "event": "push", "head_branch": "experiment/grimoria-self-hosted-runtime",
       "head_sha": "a" * 64}
MANIFEST = {"schema": "grimoria.report.v1", "repository": REPO, "run_id": 701,
            "workflow_id": 88, "commit_sha": "a" * 64, "conclusion": "success",
            "files": {"report.json": "b" * 64}}


def funded(tmp_path):
    path = tmp_path / "exchange.sqlite3"
    ledger = InternalTreasury(path)
    ledger.issue_reward(agent_id="agent:buyer", amount=60, idempotency_key="seed",
                        task_id="SEED-1", evidence_refs=["fixture:seed"],
                        approved_by="human:owner", quality_gate_passed=True)
    return path


def approved_gate(path, order_id):
    gate = GrimoriaRewardGate(path, repository=REPO, allowed_workflow_ids={88},
                              allowed_branches={"experiment/grimoria-self-hosted-runtime"})
    approval = gate.review(order_id=order_id, manifest=MANIFEST,
        manifest_sha256="c" * 64, report_sha256="d" * 64,
        run_metadata=RUN, agent_id="agent:reviewer", reviewer_id="human:independent",
        decision="approved", rationale="Evidence and independent review passed.")
    return gate, approval


def test_offer_reserves_funds_and_review_gated_settlement_pays_provider(tmp_path):
    path = funded(tmp_path)
    market = GrimoriaServiceExchange(path)
    market.create_offer(order_id="ORD-1", buyer_id="agent:buyer", task_id="TASK-1",
        title="Review dataset", description="Independent review", bounty=25)
    assert market.ledger.balance("agent:buyer") == 35
    assert market.ledger.balance("escrow:exchange:ORD-1") == 25
    market.accept_offer(order_id="ORD-1", provider_id="agent:reviewer")
    gate, approval = approved_gate(path, "ORD-1")
    with pytest.raises(ExchangeError):
        market.settle(order_id="ORD-1", approved_by="human:independent", approval_id="bogus")
    with pytest.raises(RewardGateError):
        gate.settle(order_id="ORD-1", approval_id=approval, approved_by="human:other")
    settled = gate.settle(order_id="ORD-1", approval_id=approval, approved_by="human:independent")
    assert settled["status"] == "settled"
    assert market.ledger.balance("agent:reviewer") == 25
    assert market.ledger.balance("escrow:exchange:ORD-1") == 0
    assert market.ledger.audit()["unbalanced_transactions"] == []


def test_cancel_refunds_reserved_bounty(tmp_path):
    path = funded(tmp_path)
    market = GrimoriaServiceExchange(path)
    market.create_offer(order_id="ORD-2", buyer_id="agent:buyer", task_id="TASK-2",
        title="Transcribe source", description="Transcription task", bounty=15)
    cancelled = market.cancel(order_id="ORD-2", cancelled_by="agent:buyer")
    assert cancelled["status"] == "cancelled"
    assert market.ledger.balance("agent:buyer") == 60
    assert market.ledger.balance("escrow:exchange:ORD-2") == 0


def test_insufficient_funds_self_accept_and_duplicate_accept_are_rejected(tmp_path):
    path = funded(tmp_path)
    market = GrimoriaServiceExchange(path)
    with pytest.raises(ExchangeError):
        market.create_offer(order_id="ORD-X", buyer_id="agent:buyer", task_id="TASK-X",
            title="Too costly", description="No funds", bounty=1000)
    market.create_offer(order_id="ORD-3", buyer_id="agent:buyer", task_id="TASK-3",
        title="Review", description="Review", bounty=10)
    with pytest.raises(ExchangeError):
        market.accept_offer(order_id="ORD-3", provider_id="agent:buyer")
    market.accept_offer(order_id="ORD-3", provider_id="agent:provider")
    with pytest.raises(ExchangeError):
        market.accept_offer(order_id="ORD-3", provider_id="agent:other")


def test_recovery_replays_settlement_after_crash_without_double_payment(tmp_path):
    path = funded(tmp_path)
    market = GrimoriaServiceExchange(path)
    market.create_offer(order_id="ORD-5", buyer_id="agent:buyer", task_id="TASK-5",
        title="Review", description="Review", bounty=12)
    market.accept_offer(order_id="ORD-5", provider_id="agent:reviewer")
    gate, approval = approved_gate(path, "ORD-5")
    # Simulate process death after the durable state transition, before ledger transfer.
    with sqlite3.connect(path) as db:
        db.execute("UPDATE exchange_orders SET status='settling' WHERE order_id='ORD-5'")
    assert market.recover_pending(order_id="ORD-5")["settled"] == 1
    assert market.recover_pending(order_id="ORD-5")["settled"] == 0
    assert market.ledger.balance("agent:reviewer") == 12
    assert market.get_order("ORD-5")["status"] == "settled"


def test_concurrent_acceptance_has_exactly_one_winner(tmp_path):
    path = funded(tmp_path)
    market = GrimoriaServiceExchange(path)
    market.create_offer(order_id="ORD-6", buyer_id="agent:buyer", task_id="TASK-6",
        title="Concurrent review", description="One provider only", bounty=10)
    def accept(i):
        try:
            return market.accept_offer(order_id="ORD-6", provider_id=f"agent:p{i}")["provider_id"]
        except ExchangeError:
            return None
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(accept, range(8)))
    winners = [x for x in results if x]
    assert len(winners) == 1
    assert market.get_order("ORD-6")["provider_id"] == winners[0]


def test_reward_gate_rejects_untrusted_runs_and_self_review(tmp_path):
    path = funded(tmp_path)
    market = GrimoriaServiceExchange(path)
    market.create_offer(order_id="ORD-7", buyer_id="agent:buyer", task_id="TASK-7",
        title="Review", description="Review", bounty=5)
    market.accept_offer(order_id="ORD-7", provider_id="agent:reviewer")
    gate = GrimoriaRewardGate(path, repository=REPO, allowed_workflow_ids={88},
        allowed_branches={"experiment/grimoria-self-hosted-runtime"})
    bad = dict(RUN, conclusion="failure")
    with pytest.raises(RewardGateError):
        gate.review(order_id="ORD-7", manifest=MANIFEST, manifest_sha256="c"*64,
            report_sha256="d"*64, run_metadata=bad, agent_id="agent:reviewer",
            reviewer_id="human:independent", decision="approved", rationale="failed run")
    with pytest.raises(RewardGateError):
        gate.review(order_id="ORD-7", manifest=MANIFEST, manifest_sha256="c"*64,
            report_sha256="d"*64, run_metadata=RUN, agent_id="agent:reviewer",
            reviewer_id="agent:reviewer", decision="approved", rationale="self review")
    assert market.ledger.balance("agent:reviewer") == 0


def test_order_events_are_append_only_and_orders_cannot_be_deleted(tmp_path):
    path = funded(tmp_path)
    market = GrimoriaServiceExchange(path)
    market.create_offer(order_id="ORD-4", buyer_id="agent:buyer", task_id="TASK-4",
        title="Review", description="Review", bounty=5)
    with pytest.raises(sqlite3.IntegrityError, match="cannot be deleted"):
        with market._connect() as db:
            db.execute("DELETE FROM exchange_orders")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        with market._connect() as db:
            db.execute("UPDATE exchange_events SET actor_id='tampered'")
