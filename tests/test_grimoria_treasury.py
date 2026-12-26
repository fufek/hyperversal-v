import sqlite3

import pytest

from hv5.grimoria_treasury import (
    IdempotencyConflict, InternalTreasury, LedgerError, TREASURY_ACCOUNT,
)


def ledger(tmp_path, *, cap=50):
    return InternalTreasury(tmp_path / "grimoria-grt.sqlite3", max_reward=cap)


def reward(book, *, agent="agent:a", amount=10, key="reward-1", reviewer="human:owner",
           passed=True, refs=None, task_id="TASK-17"):
    return book.issue_reward(
        agent_id=agent, amount=amount, idempotency_key=key, task_id=task_id,
        evidence_refs=refs or ["commit:abc123", "tests:run-77"],
        approved_by=reviewer, quality_gate_passed=passed,
    )


def test_reward_requires_evidence_independent_review_and_passed_gate(tmp_path):
    book = ledger(tmp_path)
    with pytest.raises(LedgerError):
        book.issue_reward(agent_id="agent:a", amount=5, idempotency_key="x",
                          task_id="TASK-1", evidence_refs=[], approved_by="human",
                          quality_gate_passed=True)
    with pytest.raises(LedgerError):
        reward(book, reviewer="agent:a", key="self")
    with pytest.raises(LedgerError):
        reward(book, passed=False, key="failed")
    assert book.balance("agent:a") == 0


def test_reward_cap_and_integer_amounts(tmp_path):
    book = ledger(tmp_path, cap=20)
    with pytest.raises(LedgerError):
        reward(book, amount=21)
    with pytest.raises(LedgerError):
        reward(book, amount=True, key="bool")
    assert book.balance("agent:a") == 0


def test_cumulative_reward_for_one_task_cannot_exceed_cap(tmp_path):
    book = ledger(tmp_path, cap=20)
    reward(book, amount=15, key="part-1")
    with pytest.raises(LedgerError, match="cumulative reward"):
        reward(book, amount=6, key="part-2")
    assert book.balance("agent:a") == 15


def test_transfer_and_treasury_contribution_are_double_entry(tmp_path):
    book = ledger(tmp_path)
    reward(book)
    book.transfer(from_agent="agent:a", to_agent="agent:b", amount=4,
                  idempotency_key="transfer-1", task_id="TASK-18",
                  memo="Independent review support")
    book.contribute_to_treasury(from_agent="agent:b", amount=2,
                                idempotency_key="contribution-1", task_id="TASK-19",
                                memo="Voluntary common pool contribution")
    assert book.balance("agent:a") == 6
    assert book.balance("agent:b") == 2
    assert book.balance(TREASURY_ACCOUNT) == 2
    assert book.audit()["unbalanced_transactions"] == []


def test_insufficient_balance_and_self_transfer_are_rejected(tmp_path):
    book = ledger(tmp_path)
    with pytest.raises(LedgerError):
        book.transfer(from_agent="agent:a", to_agent="agent:b", amount=1,
                      idempotency_key="empty", task_id="TASK-1", memo="work")
    reward(book)
    with pytest.raises(LedgerError):
        book.transfer(from_agent="agent:a", to_agent="agent:a", amount=1,
                      idempotency_key="self", task_id="TASK-1", memo="self")
    assert book.balance("agent:a") == 10


def test_idempotency_returns_original_and_rejects_changed_replay(tmp_path):
    book = ledger(tmp_path)
    first = reward(book)
    second = reward(book)
    assert first == second
    assert book.balance("agent:a") == 10
    with pytest.raises(IdempotencyConflict):
        reward(book, amount=11)
    assert book.balance("agent:a") == 10


def test_ledger_is_append_only(tmp_path):
    book = ledger(tmp_path)
    reward(book)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        with book._connect() as db:
            db.execute("UPDATE transactions SET memo = 'rewritten'")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        with book._connect() as db:
            db.execute("DELETE FROM postings")
    assert book.audit()["transactions"] == 1


def test_agent_accounts_cannot_be_negative_and_issuance_is_auditable(tmp_path):
    book = ledger(tmp_path)
    reward(book, amount=7)
    assert book.balance("agent:a") == 7
    assert book.balance("system:issuance") == -7
    audit = book.audit()
    assert audit["transactions"] == 1
    assert audit["postings"] == 2
    assert audit["external_value"] is False
    assert audit["blockchain"] is False
