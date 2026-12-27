"""Crash-recoverable escrow-backed internal GRT service exchange.

This market trades research services only; GRT has no external monetary value.
Every financial step uses deterministic ledger idempotency keys. State transitions
are persisted before ledger operations and can be replayed by recover_pending().
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from hv5.grimoria_treasury import InternalTreasury, LedgerError


class ExchangeError(ValueError):
    """Invalid exchange operation or inconsistent recovery state."""


class GrimoriaServiceExchange:
    """SQLite order book with recoverable escrow operations and append-only events."""

    ACTIVE_PENDING = {"funding_pending", "settling", "cancelling"}

    def __init__(self, path: str | Path, *, max_reward: int = 100) -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.ledger = InternalTreasury(path, max_reward=max_reward)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=30000")
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS exchange_orders (
                    order_id TEXT PRIMARY KEY, buyer_id TEXT NOT NULL,
                    provider_id TEXT, task_id TEXT NOT NULL, title TEXT NOT NULL,
                    description TEXT NOT NULL, bounty INTEGER NOT NULL CHECK(bounty > 0),
                    status TEXT NOT NULL CHECK(status IN
                      ('funding_pending','open','accepted','settling','settled','cancelling','cancelled')),
                    accepted_by TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS exchange_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id TEXT NOT NULL REFERENCES exchange_orders(order_id),
                    event_type TEXT NOT NULL, actor_id TEXT NOT NULL,
                    details_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS exchange_orders_status_idx
                  ON exchange_orders(status, created_at);
                CREATE TRIGGER IF NOT EXISTS exchange_orders_no_delete
                  BEFORE DELETE ON exchange_orders BEGIN
                    SELECT RAISE(ABORT, 'exchange orders cannot be deleted');
                  END;
                CREATE TRIGGER IF NOT EXISTS exchange_events_no_update
                  BEFORE UPDATE ON exchange_events BEGIN
                    SELECT RAISE(ABORT, 'exchange events are append-only');
                  END;
                CREATE TRIGGER IF NOT EXISTS exchange_events_no_delete
                  BEFORE DELETE ON exchange_events BEGIN
                    SELECT RAISE(ABORT, 'exchange events are append-only');
                  END;
            """)

    @staticmethod
    def _required(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ExchangeError(f"{field} is required")
        return value.strip()

    @staticmethod
    def _escrow(order_id: str) -> str:
        return f"escrow:exchange:{order_id}"

    def _event(self, order_id: str, event: str, actor: str,
               details: dict[str, Any]) -> None:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "INSERT INTO exchange_events(order_id,event_type,actor_id,details_json) VALUES(?,?,?,?)",
                (order_id, event, actor, json.dumps(details, sort_keys=True)),
            )
            db.commit()

    def create_offer(self, *, order_id: str, buyer_id: str, task_id: str,
                     title: str, description: str, bounty: int) -> dict[str, Any]:
        order_id = self._required(order_id, "order_id")
        buyer_id = self._required(buyer_id, "buyer_id")
        task_id = self._required(task_id, "task_id")
        title = self._required(title, "title")
        description = self._required(description, "description")
        if buyer_id.startswith(("system:", "treasury:", "escrow:")):
            raise ExchangeError("buyer must be an agent account")
        if isinstance(bounty, bool) or not isinstance(bounty, int) or bounty <= 0:
            raise ExchangeError("bounty must be a positive integer GRT amount")

        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM exchange_orders WHERE order_id=?", (order_id,)).fetchone()
            if row:
                same = (row["buyer_id"], row["task_id"], row["title"], row["description"], row["bounty"]) == (
                    buyer_id, task_id, title, description, bounty)
                if not same:
                    raise ExchangeError(f"order ID reused with different content: {order_id}")
                db.commit()
                self.recover_pending(order_id=order_id)
                return self.get_order(order_id)
            db.execute(
                """INSERT INTO exchange_orders
                (order_id,buyer_id,task_id,title,description,bounty,status)
                VALUES(?,?,?,?,?,?,'funding_pending')""",
                (order_id, buyer_id, task_id, title, description, bounty),
            )
            db.execute(
                "INSERT INTO exchange_events(order_id,event_type,actor_id,details_json) VALUES(?,?,?,?)",
                (order_id, "offer_funding_started", buyer_id, json.dumps({"bounty": bounty})),
            )
            db.commit()
        except Exception:
            if db.in_transaction:
                db.rollback()
            raise
        finally:
            db.close()
        self.recover_pending(order_id=order_id)
        return self.get_order(order_id)

    def accept_offer(self, *, order_id: str, provider_id: str) -> dict[str, Any]:
        order_id = self._required(order_id, "order_id")
        provider_id = self._required(provider_id, "provider_id")
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM exchange_orders WHERE order_id=?", (order_id,)).fetchone()
            if row is None:
                raise ExchangeError(f"unknown order: {order_id}")
            if row["status"] != "open":
                raise ExchangeError("only open offers may be accepted")
            if provider_id == row["buyer_id"] or provider_id.startswith(("system:", "treasury:", "escrow:")):
                raise ExchangeError("provider must be a different agent account")
            db.execute(
                "UPDATE exchange_orders SET status='accepted',provider_id=?,accepted_by=?,updated_at=CURRENT_TIMESTAMP WHERE order_id=?",
                (provider_id, provider_id, order_id),
            )
            db.execute(
                "INSERT INTO exchange_events(order_id,event_type,actor_id,details_json) VALUES(?,?,?, '{}')",
                (order_id, "offer_accepted", provider_id),
            )
            db.commit()
        except Exception:
            if db.in_transaction:
                db.rollback()
            raise
        finally:
            db.close()
        return self.get_order(order_id)

    def settle(self, *, order_id: str, approved_by: str, approval_id: str) -> dict[str, Any]:
        order_id = self._required(order_id, "order_id")
        approved_by = self._required(approved_by, "approved_by")
        if not approved_by.startswith("human:") or not approval_id:
            raise ExchangeError("settlement requires an approved independent reward review")
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM exchange_orders WHERE order_id=?", (order_id,)).fetchone()
            if row is None:
                raise ExchangeError(f"unknown order: {order_id}")
            try:
                approval = db.execute(
                    "SELECT decision,reviewer_id,order_id FROM reward_approvals WHERE approval_id=?",
                    (approval_id,),
                ).fetchone()
            except sqlite3.OperationalError as exc:
                raise ExchangeError("reward review gate is not configured") from exc
            if not approval or approval["decision"] != "approved" or approval["reviewer_id"] != approved_by or approval["order_id"] != order_id:
                raise ExchangeError("matching independent reward approval not found")
            if row["status"] == "settled":
                db.commit()
                return self.get_order(order_id)
            if row["status"] not in ("accepted", "settling"):
                raise ExchangeError("only accepted offers may be settled")
            if row["status"] == "accepted":
                db.execute("UPDATE exchange_orders SET status='settling',updated_at=CURRENT_TIMESTAMP WHERE order_id=?",
                           (order_id,))
                db.execute(
                    "INSERT INTO exchange_events(order_id,event_type,actor_id,details_json) VALUES(?,?,?, '{}')",
                    (order_id, "settlement_started", approved_by),
                )
            db.commit()
        except Exception:
            if db.in_transaction:
                db.rollback()
            raise
        finally:
            db.close()
        self.recover_pending(order_id=order_id, actor=approved_by)
        return self.get_order(order_id)

    def cancel(self, *, order_id: str, cancelled_by: str) -> dict[str, Any]:
        order_id = self._required(order_id, "order_id")
        cancelled_by = self._required(cancelled_by, "cancelled_by")
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM exchange_orders WHERE order_id=?", (order_id,)).fetchone()
            if row is None:
                raise ExchangeError(f"unknown order: {order_id}")
            if row["status"] != "open":
                raise ExchangeError("only unaccepted open offers may be cancelled")
            if cancelled_by != row["buyer_id"] and not cancelled_by.startswith("human:"):
                raise ExchangeError("only the buyer or a human operator may cancel")
            db.execute("UPDATE exchange_orders SET status='cancelling',updated_at=CURRENT_TIMESTAMP WHERE order_id=?",
                       (order_id,))
            db.execute(
                "INSERT INTO exchange_events(order_id,event_type,actor_id,details_json) VALUES(?,?,?, '{}')",
                (order_id, "refund_started", cancelled_by),
            )
            db.commit()
        except Exception:
            if db.in_transaction:
                db.rollback()
            raise
        finally:
            db.close()
        self.recover_pending(order_id=order_id, actor=cancelled_by)
        return self.get_order(order_id)

    def recover_pending(self, *, order_id: str | None = None,
                        actor: str = "system:recovery") -> dict[str, int]:
        """Replay idempotent ledger legs and complete persisted pending transitions."""
        with self._connect() as db:
            if order_id:
                rows = db.execute("SELECT * FROM exchange_orders WHERE order_id=?", (order_id,)).fetchall()
            else:
                rows = db.execute(
                    "SELECT * FROM exchange_orders WHERE status IN ('funding_pending','settling','cancelling') ORDER BY created_at,order_id"
                ).fetchall()
        counts = {"funded": 0, "settled": 0, "refunded": 0}
        for row in rows:
            oid, buyer, provider = row["order_id"], row["buyer_id"], row["provider_id"]
            amount, task, status = int(row["bounty"]), row["task_id"], row["status"]
            try:
                if status == "funding_pending":
                    self.ledger.transfer(from_agent=buyer, to_agent=self._escrow(oid), amount=amount,
                        idempotency_key=f"exchange:{oid}:reserve", task_id=task,
                        memo=f"Escrow reserve for service offer {oid}")
                    target, event, bucket = "open", "offer_funded", "funded"
                elif status == "settling":
                    if not provider:
                        raise ExchangeError("settling order has no provider")
                    with self._connect() as approval_db:
                        approval = approval_db.execute(
                            "SELECT decision,reviewer_id FROM reward_approvals WHERE order_id=? AND decision='approved' ORDER BY created_at DESC LIMIT 1",
                            (oid,),
                        ).fetchone()
                    if not approval or not approval["reviewer_id"].startswith("human:"):
                        raise ExchangeError(f"recovery blocked for {oid}: independent approved review missing")
                    self.ledger.transfer(from_agent=self._escrow(oid), to_agent=provider, amount=amount,
                        idempotency_key=f"exchange:{oid}:settle", task_id=task,
                        memo=f"Approved service bounty for {oid}",
                        evidence_refs=[f"exchange-order:{oid}"])
                    target, event, bucket = "settled", "bounty_settled", "settled"
                elif status == "cancelling":
                    self.ledger.transfer(from_agent=self._escrow(oid), to_agent=buyer, amount=amount,
                        idempotency_key=f"exchange:{oid}:refund", task_id=task,
                        memo=f"Refund cancelled service offer {oid}")
                    target, event, bucket = "cancelled", "offer_refunded", "refunded"
                else:
                    continue
            except LedgerError as exc:
                raise ExchangeError(f"recovery blocked for {oid}: {exc}") from exc
            db = self._connect()
            try:
                db.execute("BEGIN IMMEDIATE")
                current = db.execute("SELECT status FROM exchange_orders WHERE order_id=?", (oid,)).fetchone()
                if current and current["status"] == status:
                    db.execute("UPDATE exchange_orders SET status=?,updated_at=CURRENT_TIMESTAMP WHERE order_id=?",
                               (target, oid))
                    db.execute(
                        "INSERT INTO exchange_events(order_id,event_type,actor_id,details_json) VALUES(?,?,?,?)",
                        (oid, event, actor, json.dumps({"amount": amount}, sort_keys=True)),
                    )
                    db.commit()
                    counts[bucket] += 1
                else:
                    db.rollback()
            except Exception:
                if db.in_transaction:
                    db.rollback()
                raise
            finally:
                db.close()
        return counts

    def get_order(self, order_id: str) -> dict[str, Any]:
        with self._connect() as db:
            row = db.execute("SELECT * FROM exchange_orders WHERE order_id=?", (order_id,)).fetchone()
        if row is None:
            raise ExchangeError(f"unknown order: {order_id}")
        return dict(row)

    def order_book(self, *, status: str = "open") -> list[dict[str, Any]]:
        allowed = {"funding_pending", "open", "accepted", "settling", "settled", "cancelling", "cancelled", "all"}
        if status not in allowed:
            raise ExchangeError("invalid order-book status")
        with self._connect() as db:
            sql = "SELECT * FROM exchange_orders ORDER BY created_at,order_id" if status == "all" else (
                "SELECT * FROM exchange_orders WHERE status=? ORDER BY created_at,order_id")
            rows = db.execute(sql, () if status == "all" else (status,)).fetchall()
        return [dict(row) for row in rows]

    def audit(self) -> dict[str, Any]:
        with self._connect() as db:
            counts = {s: int(db.execute("SELECT COUNT(*) FROM exchange_orders WHERE status=?", (s,)).fetchone()[0])
                      for s in ("funding_pending", "open", "accepted", "settling", "settled", "cancelling", "cancelled")}
            events = int(db.execute("SELECT COUNT(*) FROM exchange_events").fetchone()[0])
        return {"orders_by_status": counts, "events": events, "ledger": self.ledger.audit(),
                "market_type": "internal_research_services_only", "external_value": False}
