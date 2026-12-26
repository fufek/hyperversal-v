import sqlite3

import pytest

from hv5.grimoria_agent_economy import EconomyError, GrimoriaAgentEconomy


def economy(tmp_path, *, cap=40):
    return GrimoriaAgentEconomy(tmp_path / "grimoria-economy.sqlite3", max_reward=cap)


def prepared_task(book):
    book.create_task(task_id="TASK-001", title="Verify source comparison", created_by="human:owner")
    book.assign_task(task_id="TASK-001", agent_id="agent:researcher", assigned_by="human:owner")
    book.submit_for_review(
        submission_id="SUB-001", task_id="TASK-001", agent_id="agent:researcher",
        evidence_refs=["commit:abc123", "ci:run-987", "report:VIS-001"],
    )


def test_task_assignment_submission_review_and_human_approved_reward(tmp_path):
    book = economy(tmp_path)
    prepared_task(book)
    book.review_submission(
        submission_id="SUB-001", reviewer_id="agent:reviewer",
        decision="accepted", rationale="Evidence and tests checked.",
    )
    transaction_id = book.approve_reward(
        submission_id="SUB-001", amount=12, approved_by="human:owner",
    )
    assert transaction_id
    assert book.task_status("TASK-001")["status"] == "rewarded"
    assert book.task_status("TASK-001")["reward_amount"] == 12
    assert book.balances()["agent:researcher"] == 12
    assert book.audit()["ledger"]["unbalanced_transactions"] == []


def test_rejected_or_unreviewed_submission_cannot_be_paid(tmp_path):
    book = economy(tmp_path)
    prepared_task(book)
    with pytest.raises(EconomyError, match="reviewed"):
        book.approve_reward(submission_id="SUB-001", amount=5, approved_by="human:owner")
    book.review_submission(
        submission_id="SUB-001", reviewer_id="agent:reviewer",
        decision="rejected", rationale="Evidence insufficient.",
    )
    with pytest.raises(EconomyError, match="rejected"):
        book.approve_reward(submission_id="SUB-001", amount=5, approved_by="human:owner")
    assert book.balances() == {}


def test_self_review_and_agent_approved_issuance_are_rejected(tmp_path):
    book = economy(tmp_path)
    prepared_task(book)
    with pytest.raises(EconomyError, match="cannot review its own"):
        book.review_submission(
            submission_id="SUB-001", reviewer_id="agent:researcher",
            decision="accepted", rationale="Self review.",
        )
    book.review_submission(
        submission_id="SUB-001", reviewer_id="agent:reviewer",
        decision="accepted", rationale="Independent review.",
    )
    with pytest.raises(EconomyError, match="human approver"):
        book.approve_reward(submission_id="SUB-001", amount=5, approved_by="agent:reviewer")
    assert book.balances() == {}


def test_only_assigned_agent_can_submit_and_task_is_assigned_once(tmp_path):
    book = economy(tmp_path)
    book.create_task(task_id="TASK-001", title="Task", created_by="human:owner")
    book.assign_task(task_id="TASK-001", agent_id="agent:a", assigned_by="human:owner")
    with pytest.raises(EconomyError, match="only the assigned"):
        book.submit_for_review(
            submission_id="SUB-X", task_id="TASK-001", agent_id="agent:b",
            evidence_refs=["report:1"],
        )
    with pytest.raises(EconomyError, match="already assigned"):
        book.assign_task(task_id="TASK-001", agent_id="agent:b", assigned_by="human:owner")


def test_reward_cap_and_duplicate_reward_are_enforced(tmp_path):
    book = economy(tmp_path, cap=10)
    prepared_task(book)
    book.review_submission(
        submission_id="SUB-001", reviewer_id="agent:reviewer",
        decision="accepted", rationale="Accepted.",
    )
    with pytest.raises(EconomyError, match="exceeds"):
        book.approve_reward(submission_id="SUB-001", amount=11, approved_by="human:owner")
    book.approve_reward(submission_id="SUB-001", amount=10, approved_by="human:owner")
    with pytest.raises(EconomyError, match="already received"):
        book.approve_reward(submission_id="SUB-001", amount=1, approved_by="human:owner")
    assert book.balances()["agent:researcher"] == 10


def test_task_and_review_records_are_append_only(tmp_path):
    book = economy(tmp_path)
    prepared_task(book)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        with book._connect() as db:
            db.execute("UPDATE economy_tasks SET title = 'changed'")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        with book._connect() as db:
            db.execute("DELETE FROM economy_submissions")
