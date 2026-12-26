"""Task-to-review-to-reward workflow for Grimoria's internal GRT economy.

This is a controlled pilot coordinator. GRT remains non-monetary and
human-approved; this module does not authenticate identities or run agents.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from hv5.grimoria_treasury import InternalTreasury, LedgerError


class EconomyError(ValueError):
    """Raised when an agent-economy workflow transition is invalid."""


class GrimoriaAgentEconomy:
    """Append-only task workflow bound to the internal GRT ledger."""

    def __init__(self, path: str | Path, *, max_reward: int = 100) -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.ledger = InternalTreasury(self.path, max_reward=max_reward)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS economy_tasks (
                    task_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS economy_assignments (
                    task_id TEXT PRIMARY KEY REFERENCES economy_tasks(task_id),
                    agent_id TEXT NOT NULL,
                    assigned_by TEXT NOT NULL,
                    assigned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS economy_submissions (
                    submission_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES economy_tasks(task_id),
                    agent_id TEXT NOT NULL,
                    evidence_refs_json TEXT NOT NULL,
                    submitted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS economy_submissions_task_idx
                    ON economy_submissions(task_id, submitted_at);
                CREATE TABLE IF NOT EXISTS economy_reviews (
                    submission_id TEXT PRIMARY KEY REFERENCES economy_submissions(submission_id),
                    reviewer_id TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('accepted', 'rejected')),
                    rationale TEXT NOT NULL,
                    reviewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS economy_reward_links (
                    submission_id TEXT PRIMARY KEY REFERENCES economy_submissions(submission_id),
                    transaction_id TEXT NOT NULL UNIQUE,
                    approved_by TEXT NOT NULL,
                    amount INTEGER NOT NULL CHECK(amount > 0),
                    issued_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            for table in (
                "economy_tasks", "economy_assignments", "economy_submissions",
                "economy_reviews", "economy_reward_links",
            ):
                for operation in ("UPDATE", "DELETE"):
                    trigger = f"{table}_no_{operation.lower()}"
                    db.execute(
                        f"""CREATE TRIGGER IF NOT EXISTS {trigger}
                        BEFORE {operation} ON {table} BEGIN
                            SELECT RAISE(ABORT, 'agent economy records are append-only');
                        END"""
                    )

    @staticmethod
    def _required(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise EconomyError(f"{field} is required")
        return value.strip()

    def create_task(self, *, task_id: str, title: str, created_by: str) -> None:
        task_id = self._required(task_id, "task_id")
        title = self._required(title, "title")
        created_by = self._required(created_by, "created_by")
        try:
            with self._connect() as db:
                db.execute(
                    "INSERT INTO economy_tasks(task_id, title, created_by) VALUES (?, ?, ?)",
                    (task_id, title, created_by),
                )
        except sqlite3.IntegrityError as exc:
            raise EconomyError(f"task already exists or violates task constraints: {task_id}") from exc

    def assign_task(self, *, task_id: str, agent_id: str, assigned_by: str) -> None:
        task_id = self._required(task_id, "task_id")
        agent_id = self._required(agent_id, "agent_id")
        assigned_by = self._required(assigned_by, "assigned_by")
        with self._connect() as db:
            if not db.execute("SELECT 1 FROM economy_tasks WHERE task_id = ?", (task_id,)).fetchone():
                raise EconomyError(f"unknown task: {task_id}")
            try:
                db.execute(
                    """INSERT INTO economy_assignments(task_id, agent_id, assigned_by)
                    VALUES (?, ?, ?)""",
                    (task_id, agent_id, assigned_by),
                )
            except sqlite3.IntegrityError as exc:
                raise EconomyError(f"task already assigned: {task_id}") from exc

    def submit_for_review(
        self, *, submission_id: str, task_id: str, agent_id: str,
        evidence_refs: list[str],
    ) -> None:
        submission_id = self._required(submission_id, "submission_id")
        task_id = self._required(task_id, "task_id")
        agent_id = self._required(agent_id, "agent_id")
        if not evidence_refs or any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
            raise EconomyError("submission requires non-empty evidence references")
        refs = sorted(set(ref.strip() for ref in evidence_refs))
        with self._connect() as db:
            assignment = db.execute(
                "SELECT agent_id FROM economy_assignments WHERE task_id = ?", (task_id,)
            ).fetchone()
            if assignment is None:
                raise EconomyError(f"task is not assigned: {task_id}")
            if assignment["agent_id"] != agent_id:
                raise EconomyError("only the assigned agent may submit this task")
            if db.execute(
                "SELECT 1 FROM economy_reward_links WHERE submission_id IN "
                "(SELECT submission_id FROM economy_submissions WHERE task_id = ?)",
                (task_id,),
            ).fetchone():
                raise EconomyError("task already has a rewarded submission")
            try:
                db.execute(
                    """INSERT INTO economy_submissions
                    (submission_id, task_id, agent_id, evidence_refs_json)
                    VALUES (?, ?, ?, ?)""",
                    (submission_id, task_id, agent_id, json.dumps(refs)),
                )
            except sqlite3.IntegrityError as exc:
                raise EconomyError(f"submission already exists: {submission_id}") from exc

    def review_submission(
        self, *, submission_id: str, reviewer_id: str,
        decision: str, rationale: str,
    ) -> None:
        submission_id = self._required(submission_id, "submission_id")
        reviewer_id = self._required(reviewer_id, "reviewer_id")
        rationale = self._required(rationale, "rationale")
        if decision not in {"accepted", "rejected"}:
            raise EconomyError("decision must be 'accepted' or 'rejected'")
        with self._connect() as db:
            submission = db.execute(
                "SELECT agent_id FROM economy_submissions WHERE submission_id = ?",
                (submission_id,),
            ).fetchone()
            if submission is None:
                raise EconomyError(f"unknown submission: {submission_id}")
            if submission["agent_id"] == reviewer_id:
                raise EconomyError("an agent cannot review its own submission")
            try:
                db.execute(
                    """INSERT INTO economy_reviews
                    (submission_id, reviewer_id, decision, rationale)
                    VALUES (?, ?, ?, ?)""",
                    (submission_id, reviewer_id, decision, rationale),
                )
            except sqlite3.IntegrityError as exc:
                raise EconomyError("submission has already been reviewed") from exc

    def approve_reward(
        self, *, submission_id: str, amount: int, approved_by: str,
    ) -> str:
        """Pay only an accepted submission, after explicit human authorization."""
        submission_id = self._required(submission_id, "submission_id")
        approved_by = self._required(approved_by, "approved_by")
        if not approved_by.startswith("human:"):
            raise EconomyError("GRT issuance requires an explicit human approver")
        with self._connect() as db:
            row = db.execute(
                """SELECT s.task_id, s.agent_id, s.evidence_refs_json,
                          r.decision, r.reviewer_id
                FROM economy_submissions AS s
                JOIN economy_reviews AS r USING(submission_id)
                WHERE s.submission_id = ?""",
                (submission_id,),
            ).fetchone()
            if row is None:
                raise EconomyError("submission must be reviewed before reward approval")
            if row["decision"] != "accepted":
                raise EconomyError("rejected submission cannot receive GRT")
            if row["agent_id"] == row["reviewer_id"]:
                raise EconomyError("self-review cannot authorize a reward")
            if db.execute(
                "SELECT 1 FROM economy_reward_links WHERE submission_id = ?",
                (submission_id,),
            ).fetchone():
                raise EconomyError("submission has already received a reward")
            evidence_refs = json.loads(row["evidence_refs_json"])
            evidence_refs.append(f"submission:{submission_id}")
            evidence_refs.append(f"review:{submission_id}")
        try:
            transaction_id = self.ledger.issue_reward(
                agent_id=str(row["agent_id"]),
                amount=amount,
                idempotency_key=f"grimoria-task-reward:{submission_id}",
                task_id=str(row["task_id"]),
                evidence_refs=evidence_refs,
                approved_by=approved_by,
                quality_gate_passed=True,
                memo=f"Human-approved reward for {row['task_id']}",
            )
        except LedgerError as exc:
            raise EconomyError(str(exc)) from exc
        with self._connect() as db:
            try:
                db.execute(
                    """INSERT INTO economy_reward_links
                    (submission_id, transaction_id, approved_by, amount)
                    VALUES (?, ?, ?, ?)""",
                    (submission_id, transaction_id, approved_by, amount),
                )
            except sqlite3.IntegrityError as exc:
                raise EconomyError("reward link already exists or conflicts") from exc
        return transaction_id

    def task_status(self, task_id: str) -> dict[str, Any]:
        with self._connect() as db:
            task = db.execute(
                "SELECT task_id, title, created_by FROM economy_tasks WHERE task_id = ?",
                (task_id,),
            ).fetchone()
            if task is None:
                raise EconomyError(f"unknown task: {task_id}")
            assignment = db.execute(
                "SELECT agent_id, assigned_by FROM economy_assignments WHERE task_id = ?",
                (task_id,),
            ).fetchone()
            submission = db.execute(
                """SELECT s.submission_id, s.agent_id, r.decision, r.reviewer_id,
                          rw.transaction_id, rw.amount
                FROM economy_submissions AS s
                LEFT JOIN economy_reviews AS r USING(submission_id)
                LEFT JOIN economy_reward_links AS rw USING(submission_id)
                WHERE s.task_id = ? ORDER BY s.rowid DESC LIMIT 1""",
                (task_id,),
            ).fetchone()
        status = "created"
        if assignment:
            status = "assigned"
        if submission:
            status = "submitted"
        if submission and submission["decision"]:
            status = str(submission["decision"])
        if submission and submission["transaction_id"]:
            status = "rewarded"
        return {
            "task_id": str(task["task_id"]),
            "title": str(task["title"]),
            "created_by": str(task["created_by"]),
            "agent_id": str(assignment["agent_id"]) if assignment else None,
            "submission_id": str(submission["submission_id"]) if submission else None,
            "reviewer_id": str(submission["reviewer_id"]) if submission and submission["reviewer_id"] else None,
            "status": status,
            "reward_transaction_id": str(submission["transaction_id"]) if submission and submission["transaction_id"] else None,
            "reward_amount": int(submission["amount"]) if submission and submission["amount"] else 0,
        }

    def balances(self) -> dict[str, int]:
        """Return current agent and treasury balances from the canonical ledger."""
        return self.ledger.balances()

    def audit(self) -> dict[str, Any]:
        with self._connect() as db:
            counts = {
                table: int(db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
                for table in (
                    "economy_tasks", "economy_assignments", "economy_submissions",
                    "economy_reviews", "economy_reward_links",
                )
            }
        return {"workflow_counts": counts, "ledger": self.ledger.audit()}
