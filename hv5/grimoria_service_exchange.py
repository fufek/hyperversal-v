"""Internal GRT service exchange with escrow-backed research task offers.

This is a non-monetary service marketplace. It does not trade GRT for cash,
crypto, or external assets. Offers reserve existing GRT in an escrow account;
settlement transfers escrowed units to the accepted provider.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from hv5.grimoria_treasury import InternalTreasury, LedgerError


class ExchangeError(ValueError):
    """Raised when an exchange order transition is invalid."""


class GrimoriaServiceExchange:
    """Append-only order history with escrow-backed bounty offers."""

    def __init__(self, path: str | Path, *, max_reward: int = 100) -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.ledger = InternalTreasury(path, max_reward=max_reward)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS exchange_orders (
                    order_id TEXT PRIMARY KEY,
                    buyer_id TEXT NOT NULL,
                    provider_id TEXT,
                    task_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    bounty INTEGER NOT NULL CHECK(bounty > 0),
                    status TEXT NOT NULL CHECK(status IN
                        ('open', 'accepted', 'settled', 'cancelled')),
                    accepted_by TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS exchange_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id TEXT NOT NULL REFERENCES exchange_orders(order_id),
                    event_type TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS exchange_orders_status_idx
                    ON exchange_orders(status, created_at);
            """)
            for table in ("exchange_orders", "exchange_events"):
                for op in ("UPDATE", "DELETE"):
                    db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_{op.lower()}
                        BEFORE {op} ON {table} BEGIN
                          SELECT RAISE(ABORT, 'exchange history is append-only');
                        END""")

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
            db.execute(
                "INSERT INTO exchange_events(order_id,event_type,actor_id,details_json) "
                "VALUES(?,?,?,?)",
                (order_id, event, actor, json.dumps(details, sort_keys=True)),
            )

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
        # Reserve first. The deterministic idempotency key makes a retry safe
        # if the process stops between reservation and order insertion.
        try:
            self.ledger.transfer(
                from_agent=buyer_id, to_agent=self._escrow(order_id), amount=bounty,
                idempotency_key=f"exchange:{order_id}:reserve", task_id=task_id,
                memo=f"Escrow reserve for service offer {order_id}",
            )
        except LedgerError as exc:
            raise ExchangeError(str(exc)) from exc
        try:
            with self._connect() as db:
                db.execute(
                    """INSERT INTO exchange_orders
                    (order_id,buyer_id,task_id,title,description,bounty,status)
                    VALUES(?,?,?,?,?,?,'open')""",
                    (order_id,buyer_id,task_id,title,description,bounty),
                )
        except sqlite3.IntegrityError as exc:
            raise ExchangeError(f"order already exists: {order_id}") from exc
        self._event(order_id, "offer_created_and_funded", buyer_id, {"bounty": bounty})
        return self.get_order(order_id)

    def accept_offer(self, *, order_id: str, provider_id: str) -> dict[str, Any]:
        order_id = self._required(order_id, "order_id")
        provider_id = self._required(provider_id, "provider_id")
        with self._connect() as db:
            row = db.execute("SELECT * FROM exchange_orders WHERE order_id=?",
                             (order_id,)).fetchone()
            if row is None:
                raise ExchangeError(f"unknown order: {order_id}")
            if row["status"] != "open":
                raise ExchangeError("only open offers may be accepted")
            if provider_id == row["buyer_id"]:
                raise ExchangeError("buyer cannot accept its own offer")
            db.execute(
                "UPDATE exchange_orders SET status='accepted',provider_id=?,"
                "accepted_by=?,updated_at=CURRENT_TIMESTAMP WHERE order_id=?",
                (provider_id,provider_id,order_id),
            )
        self._event(order_id, "offer_accepted", provider_id, {})
        return self.get_order(order_id)

    def settle(self, *, order_id: str, approved_by: str) -> dict[str, Any]:
        order_id = self._required(order_id, "order_id")
        approved_by = self._required(approved_by, "approved_by")
        if not approved_by.startswith("human:"):
            raise ExchangeError("settlement requires explicit human confirmation")
        with self._connect() as db:
            row = db.execute("SELECT * FROM exchange_orders WHERE order_id=?",
                             (order_id,)).fetchone()
            if row is None:
                raise ExchangeError(f"unknown order: {order_id}")
            if row["status"] != "accepted":
                raise ExchangeError("only accepted offers may be settled")
            buyer, provider = row["buyer_id"], row["provider_id"]
            bounty, task = int(row["bounty"]), str(row["task_id"])
        try:
            self.ledger.transfer(
                from_agent=self._escrow(order_id), to_agent=provider, amount=bounty,
                idempotency_key=f"exchange:{order_id}:settle", task_id=task,
                memo=f"Approved service bounty for {order_id}",
                evidence_refs=[f"exchange-order:{order_id}"],
            )
        except LedgerError as exc:
            raise ExchangeError(str(exc)) from exc
        with self._connect() as db:
            db.execute(
                "UPDATE exchange_orders SET status='settled',updated_at=CURRENT_TIMESTAMP "
                "WHERE order_id=? AND status='accepted'", (order_id,),
            )
        self._event(order_id, "bounty_settled", approved_by,
                    {"provider_id": provider, "buyer_id": buyer, "amount": bounty})
        return self.get_order(order_id)

    def cancel(self, *, order_id: str, cancelled_by: str) -> dict[str, Any]:
        order_id = self._required(order_id, "order_id")
        cancelled_by = self._required(cancelled_by, "cancelled_by")
        with self._connect() as db:
            row = db.execute("SELECT * FROM exchange_orders WHERE order_id=?",
                             (order_id,)).fetchone()
            if row is None:
                raise ExchangeError(f"unknown order: {order_id}")
            if row["status"] != "open":
                raise ExchangeError("only unaccepted open offers may be cancelled")
            if cancelled_by != row["buyer_id"] and not cancelled_by.startswith("human:"):
                raise ExchangeError("only the buyer or a human operator may cancel")
            buyer, bounty, task = row["buyer_id"], int(row["bounty"]), str(row["task_id"])
        try:
            self.ledger.transfer(
                from_agent=self._escrow(order_id), to_agent=buyer, amount=bounty,
                idempotency_key=f"exchange:{order_id}:refund", task_id=task,
                memo=f"Refund cancelled service offer {order_id}",
            )
        except LedgerError as exc:
            raise ExchangeError(str(exc)) from exc
        with self._connect() as db:
            db.execute(
                "UPDATE exchange_orders SET status='cancelled',updated_at=CURRENT_TIMESTAMP "
                "WHERE order_id=? AND status='open'", (order_id,),
            )
        self._event(order_id, "offer_cancelled_and_refunded", cancelled_by, {"amount": bounty})
        return self.get_order(order_id)

    def get_order(self, order_id: str) -> dict[str, Any]:
        with self._connect() as db:
            row = db.execute("SELECT * FROM exchange_orders WHERE order_id=?",
                             (order_id,)).fetchone()
        if row is None:
            raise ExchangeError(f"unknown order: {order_id}")
        return dict(row)

    def order_book(self, *, status: str = "open") -> list[dict[str, Any]]:
        if status not in {"open", "accepted", "settled", "cancelled", "all"}:
            raise ExchangeError("invalid order-book status")
        with self._connect() as db:
            if status == "all":
                rows = db.execute("SELECT * FROM exchange_orders ORDER BY created_at,order_id").fetchall()
            else:
                rows = db.execute(
                    "SELECT * FROM exchange_orders WHERE status=? ORDER BY created_at,order_id",
                    (status,),
                ).fetchall()
        return [dict(row) for row in rows]

    def audit(self) -> dict[str, Any]:
        with self._connect() as db:
            counts = {s: int(db.execute(
                "SELECT COUNT(*) FROM exchange_orders WHERE status=?", (s,)
            ).fetchone()[0]) for s in ("open","accepted","settled","cancelled")}
            events = int(db.execute("SELECT COUNT(*) FROM exchange_events").fetchone()[0])
        return {"orders_by_status": counts, "events": events,
                "ledger": self.ledger.audit(),
                "market_type": "internal_research_services_only",
                "external_value": False}
