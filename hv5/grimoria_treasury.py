"""Auditable internal-only Grimoria token ledger.

GRT has no external monetary value. The ledger is append-only and uses
balanced postings; agent balances may never become negative.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

ISSUANCE_ACCOUNT = "system:issuance"
TREASURY_ACCOUNT = "treasury:common"
SCHEMA_VERSION = "grimoria.internal_treasury.v1"


class LedgerError(ValueError):
    """Raised when a requested ledger operation violates policy."""


class IdempotencyConflict(LedgerError):
    """Raised when an idempotency key is reused for different content."""


class InternalTreasury:
    """SQLite-backed double-entry ledger for non-monetary internal GRT units."""

    def __init__(self, path: str | Path, *, max_reward: int = 100) -> None:
        self.path = str(path)
        self.max_reward = max_reward
        if max_reward < 1:
            raise ValueError("max_reward must be positive")
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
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
                CREATE TABLE IF NOT EXISTS transactions (
                    transaction_id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    transaction_type TEXT NOT NULL,
                    amount INTEGER NOT NULL CHECK(amount > 0),
                    task_id TEXT,
                    memo TEXT NOT NULL,
                    evidence_refs_json TEXT NOT NULL,
                    approved_by TEXT,
                    request_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS postings (
                    posting_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transaction_id TEXT NOT NULL REFERENCES transactions(transaction_id),
                    account_id TEXT NOT NULL,
                    delta INTEGER NOT NULL CHECK(delta != 0)
                );
                CREATE INDEX IF NOT EXISTS postings_account_idx
                    ON postings(account_id);
                CREATE INDEX IF NOT EXISTS transactions_task_reward_idx
                    ON transactions(task_id, transaction_type);
                CREATE TRIGGER IF NOT EXISTS transactions_no_update
                BEFORE UPDATE ON transactions BEGIN
                    SELECT RAISE(ABORT, 'ledger transactions are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS transactions_no_delete
                BEFORE DELETE ON transactions BEGIN
                    SELECT RAISE(ABORT, 'ledger transactions are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS postings_no_update
                BEFORE UPDATE ON postings BEGIN
                    SELECT RAISE(ABORT, 'ledger postings are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS postings_no_delete
                BEFORE DELETE ON postings BEGIN
                    SELECT RAISE(ABORT, 'ledger postings are append-only');
                END;
                """
            )

    @staticmethod
    def _validate_amount(amount: int) -> None:
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            raise LedgerError("amount must be a positive integer number of GRT")

    @staticmethod
    def _validate_account(account_id: str) -> None:
        if not isinstance(account_id, str) or not account_id.strip():
            raise LedgerError("account_id must be a non-empty string")
        if account_id in {ISSUANCE_ACCOUNT, TREASURY_ACCOUNT}:
            raise LedgerError("reserved system account cannot be used as an agent account")

    def _post(
        self, *, transaction_type: str, idempotency_key: str,
        amount: int, debit: str, credit: str, memo: str,
        task_id: str | None = None, evidence_refs: list[str] | None = None,
        approved_by: str | None = None,
    ) -> str:
        self._validate_amount(amount)
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise LedgerError("idempotency_key is required")
        refs = sorted(set(evidence_refs or []))
        payload: dict[str, Any] = {
            "transaction_type": transaction_type, "amount": amount,
            "debit": debit, "credit": credit, "memo": memo,
            "task_id": task_id, "evidence_refs": refs,
            "approved_by": approved_by,
        }
        request_hash = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        transaction_id = hashlib.sha256(idempotency_key.encode()).hexdigest()[:32]
        with self._connect() as db:
            existing = db.execute(
                "SELECT transaction_id, request_hash FROM transactions WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if existing:
                if existing["request_hash"] != request_hash:
                    raise IdempotencyConflict("idempotency key already used for different content")
                return str(existing["transaction_id"])
            if transaction_type == "reward_issuance":
                issued = db.execute(
                    """SELECT COALESCE(SUM(amount), 0) FROM transactions
                    WHERE task_id = ? AND transaction_type = 'reward_issuance'""",
                    (task_id,),
                ).fetchone()[0]
                if int(issued) + amount > self.max_reward:
                    raise LedgerError(
                        f"cumulative reward for task exceeds cap of {self.max_reward} GRT"
                    )
            if debit != ISSUANCE_ACCOUNT:
                row = db.execute(
                    "SELECT COALESCE(SUM(delta), 0) AS balance FROM postings WHERE account_id = ?",
                    (debit,),
                ).fetchone()
                if int(row["balance"]) < amount:
                    raise LedgerError(f"insufficient balance in {debit}")
            db.execute(
                """INSERT INTO transactions
                (transaction_id, idempotency_key, transaction_type, amount, task_id,
                 memo, evidence_refs_json, approved_by, request_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (transaction_id, idempotency_key, transaction_type, amount, task_id,
                 memo, json.dumps(refs), approved_by, request_hash),
            )
            db.executemany(
                "INSERT INTO postings(transaction_id, account_id, delta) VALUES (?, ?, ?)",
                [(transaction_id, debit, -amount), (transaction_id, credit, amount)],
            )
        return transaction_id

    def issue_reward(
        self, *, agent_id: str, amount: int, idempotency_key: str,
        task_id: str, evidence_refs: list[str], approved_by: str,
        quality_gate_passed: bool, memo: str = "Validated task reward",
    ) -> str:
        """Issue capped GRT only after independent, evidence-backed approval."""
        self._validate_account(agent_id)
        if not isinstance(task_id, str) or not task_id.strip() or not evidence_refs:
            raise LedgerError("reward requires a task_id and evidence references")
        if not isinstance(approved_by, str) or not approved_by.strip() or approved_by == agent_id:
            raise LedgerError("reward must be approved by an independent reviewer")
        if not quality_gate_passed:
            raise LedgerError("reward blocked: task quality gate has not passed")
        self._validate_amount(amount)
        if amount > self.max_reward:
            raise LedgerError(f"reward exceeds per-task cap of {self.max_reward} GRT")
        return self._post(
            transaction_type="reward_issuance", idempotency_key=idempotency_key,
            amount=amount, debit=ISSUANCE_ACCOUNT, credit=agent_id,
            memo=memo, task_id=task_id, evidence_refs=evidence_refs,
            approved_by=approved_by,
        )

    def transfer(
        self, *, from_agent: str, to_agent: str, amount: int,
        idempotency_key: str, task_id: str, memo: str,
        evidence_refs: list[str] | None = None,
    ) -> str:
        self._validate_account(from_agent)
        self._validate_account(to_agent)
        if from_agent == to_agent:
            raise LedgerError("self-transfer is not allowed")
        if not task_id.strip() or not memo.strip():
            raise LedgerError("agent transfers require task_id and purpose memo")
        return self._post(
            transaction_type="agent_transfer", idempotency_key=idempotency_key,
            amount=amount, debit=from_agent, credit=to_agent, memo=memo,
            task_id=task_id, evidence_refs=evidence_refs,
        )

    def contribute_to_treasury(
        self, *, from_agent: str, amount: int, idempotency_key: str,
        task_id: str, memo: str,
    ) -> str:
        self._validate_account(from_agent)
        if not task_id.strip() or not memo.strip():
            raise LedgerError("treasury contributions require task_id and purpose memo")
        return self._post(
            transaction_type="treasury_contribution", idempotency_key=idempotency_key,
            amount=amount, debit=from_agent, credit=TREASURY_ACCOUNT,
            memo=memo, task_id=task_id,
        )

    def balance(self, account_id: str) -> int:
        with self._connect() as db:
            row = db.execute(
                "SELECT COALESCE(SUM(delta), 0) AS balance FROM postings WHERE account_id = ?",
                (account_id,),
            ).fetchone()
        return int(row["balance"])

    def balances(self) -> dict[str, int]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT account_id, SUM(delta) AS balance FROM postings GROUP BY account_id"
            ).fetchall()
        return {str(row["account_id"]): int(row["balance"]) for row in rows}

    def audit(self) -> dict[str, Any]:
        with self._connect() as db:
            tx_count = int(db.execute("SELECT COUNT(*) FROM transactions").fetchone()[0])
            posting_count = int(db.execute("SELECT COUNT(*) FROM postings").fetchone()[0])
            unbalanced = db.execute(
                """SELECT transaction_id FROM postings GROUP BY transaction_id
                HAVING SUM(delta) != 0"""
            ).fetchall()
        return {
            "schema": SCHEMA_VERSION,
            "transactions": tx_count,
            "postings": posting_count,
            "unbalanced_transactions": [str(row[0]) for row in unbalanced],
            "external_value": False,
            "blockchain": False,
        }
