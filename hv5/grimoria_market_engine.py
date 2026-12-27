"""Deterministic internal market planner and controlled dispatch for Grimoria.

This module matches explicitly declared order requirements to registered agent
capabilities. Planning is read-only. Dispatch requires an explicit opt-in and
only assigns an offer; it does not execute code or approve/pay the worker.
Agent IDs in this local registry are identifiers, not authenticated identities.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

from hv5.grimoria_service_exchange import ExchangeError, GrimoriaServiceExchange


class MarketEngineError(ValueError):
    """Invalid market registration, planning, or dispatch operation."""


_DISPATCH_LOCKS = {}
_DISPATCH_LOCKS_GUARD = threading.Lock()


class GrimoriaMarketEngine:
    def __init__(self, database: str | Path, *, heartbeat_ttl: int = 300) -> None:
        if isinstance(heartbeat_ttl, bool) or not isinstance(heartbeat_ttl, int) or heartbeat_ttl < 30:
            raise ValueError("heartbeat_ttl must be at least 30 seconds")
        self.database = str(database)
        self.heartbeat_ttl = heartbeat_ttl
        if self.database != ":memory:":
            Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self.exchange = GrimoriaServiceExchange(self.database)
        with _DISPATCH_LOCKS_GUARD:
            self._dispatch_lock = _DISPATCH_LOCKS.setdefault(self.database, threading.RLock())
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=30000")
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS market_agents (
                    agent_id TEXT PRIMARY KEY,
                    capabilities_json TEXT NOT NULL,
                    min_bounty INTEGER NOT NULL CHECK(min_bounty >= 0),
                    max_concurrent INTEGER NOT NULL CHECK(max_concurrent > 0),
                    enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),
                    heartbeat_at INTEGER NOT NULL,
                    registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS market_order_requirements (
                    order_id TEXT PRIMARY KEY REFERENCES exchange_orders(order_id),
                    required_capabilities_json TEXT NOT NULL,
                    min_bounty INTEGER NOT NULL CHECK(min_bounty >= 0),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS market_dispatch_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    event_type TEXT NOT NULL CHECK(event_type IN ('planned','dispatched','dispatch_rejected')),
                    details_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TRIGGER IF NOT EXISTS market_dispatch_no_update
                  BEFORE UPDATE ON market_dispatch_events BEGIN
                    SELECT RAISE(ABORT, 'market dispatch events are append-only');
                  END;
                CREATE TRIGGER IF NOT EXISTS market_dispatch_no_delete
                  BEFORE DELETE ON market_dispatch_events BEGIN
                    SELECT RAISE(ABORT, 'market dispatch events are append-only');
                  END;
            """)

    @staticmethod
    def _text(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise MarketEngineError(f"{field} is required")
        return value.strip()

    @staticmethod
    def _capabilities(values: list[str]) -> list[str]:
        if not isinstance(values, list) or not values:
            raise MarketEngineError("at least one explicit capability is required")
        clean = sorted({v.strip().lower() for v in values if isinstance(v, str) and v.strip()})
        if len(clean) != len(values) or any(len(v) > 64 for v in clean):
            raise MarketEngineError("capabilities must be unique non-empty strings of at most 64 chars")
        return clean

    def register_agent(self, *, agent_id: str, capabilities: list[str],
                       min_bounty: int = 0, max_concurrent: int = 1,
                       enabled: bool = True, now: int | None = None) -> None:
        agent_id = self._text(agent_id, "agent_id")
        if not agent_id.startswith("agent:"):
            raise MarketEngineError("agent IDs must use the agent: namespace")
        caps = self._capabilities(capabilities)
        if isinstance(min_bounty, bool) or not isinstance(min_bounty, int) or min_bounty < 0:
            raise MarketEngineError("min_bounty must be a non-negative integer")
        if isinstance(max_concurrent, bool) or not isinstance(max_concurrent, int) or max_concurrent < 1:
            raise MarketEngineError("max_concurrent must be a positive integer")
        if not isinstance(enabled, bool):
            raise MarketEngineError("enabled must be boolean")
        stamp = int(time.time()) if now is None else now
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""INSERT INTO market_agents
                (agent_id,capabilities_json,min_bounty,max_concurrent,enabled,heartbeat_at)
                VALUES(?,?,?,?,?,?)
                ON CONFLICT(agent_id) DO UPDATE SET
                  capabilities_json=excluded.capabilities_json,
                  min_bounty=excluded.min_bounty,
                  max_concurrent=excluded.max_concurrent,
                  enabled=excluded.enabled,
                  heartbeat_at=excluded.heartbeat_at""",
                (agent_id, json.dumps(caps), min_bounty, max_concurrent, int(enabled), stamp))
            db.commit()

    def heartbeat(self, *, agent_id: str, now: int | None = None) -> None:
        agent_id = self._text(agent_id, "agent_id")
        stamp = int(time.time()) if now is None else now
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            cur = db.execute("UPDATE market_agents SET heartbeat_at=? WHERE agent_id=? AND enabled=1",
                             (stamp, agent_id))
            if cur.rowcount != 1:
                db.rollback()
                raise MarketEngineError("agent is unknown or disabled")
            db.commit()

    def set_enabled(self, *, agent_id: str, enabled: bool) -> None:
        if not isinstance(enabled, bool):
            raise MarketEngineError("enabled must be boolean")
        with self._connect() as db:
            cur = db.execute("UPDATE market_agents SET enabled=? WHERE agent_id=?",
                             (int(enabled), agent_id))
            if cur.rowcount != 1:
                raise MarketEngineError("unknown agent")

    def publish_requirements(self, *, order_id: str,
                             required_capabilities: list[str],
                             min_bounty: int = 0) -> None:
        order_id = self._text(order_id, "order_id")
        caps = self._capabilities(required_capabilities)
        if isinstance(min_bounty, bool) or not isinstance(min_bounty, int) or min_bounty < 0:
            raise MarketEngineError("min_bounty must be a non-negative integer")
        order = self.exchange.get_order(order_id)
        if order["status"] != "open":
            raise MarketEngineError("requirements can only be published for an open offer")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""INSERT INTO market_order_requirements
                (order_id,required_capabilities_json,min_bounty) VALUES(?,?,?)
                ON CONFLICT(order_id) DO UPDATE SET
                  required_capabilities_json=excluded.required_capabilities_json,
                  min_bounty=excluded.min_bounty""",
                (order_id, json.dumps(caps), min_bounty))
            db.commit()

    def plan(self, *, now: int | None = None) -> list[dict[str, Any]]:
        """Return deterministic ranked matches; does not accept or modify offers."""
        stamp = int(time.time()) if now is None else now
        agents = self._agents(stamp)
        load = self._active_load()
        planned_load = dict(load)
        plans: list[dict[str, Any]] = []
        for order in self.exchange.order_book(status="open"):
            req = self._requirements(order["order_id"])
            if req is None:
                continue
            needed = set(req["required_capabilities"])
            bounty = int(order["bounty"])
            if bounty < int(req["min_bounty"]):
                continue
            candidates = []
            for agent in agents:
                aid = agent["agent_id"]
                if aid == order["buyer_id"]:
                    continue
                active = planned_load.get(aid, 0)
                if active >= agent["max_concurrent"]:
                    continue
                if bounty < agent["min_bounty"] or not needed.issubset(agent["capabilities"]):
                    continue
                # Fewer excess capabilities and lower current load rank first.
                excess = len(agent["capabilities"] - needed)
                candidates.append((active, excess, aid, agent))
            candidates.sort(key=lambda item: (item[0], item[1], item[2]))
            if candidates:
                active, excess, _, winner = candidates[0]
                planned_load[winner["agent_id"]] = active + 1
                plans.append({
                    "order_id": order["order_id"], "task_id": order["task_id"],
                    "buyer_id": order["buyer_id"], "bounty": bounty,
                    "required_capabilities": sorted(needed),
                    "recommended_agent": winner["agent_id"],
                    "agent_active_load": active,
                    "agent_capacity": winner["max_concurrent"],
                    "ranking": "least_load_then_capability_specificity_then_agent_id",
                })
        return plans

    def dispatch(self, *, order_id: str, agent_id: str,
                 confirm_dispatch: bool = False, now: int | None = None) -> dict[str, Any]:
        """Accept one matching offer only after explicit caller opt-in."""
        with self._dispatch_lock:
            return self._dispatch_locked(
                order_id=order_id, agent_id=agent_id,
                confirm_dispatch=confirm_dispatch, now=now,
            )

    def _dispatch_locked(self, *, order_id: str, agent_id: str,
                         confirm_dispatch: bool, now: int | None) -> dict[str, Any]:
        if confirm_dispatch is not True:
            raise MarketEngineError("dispatch requires confirm_dispatch=True")
        plan = next((p for p in self.plan(now=now) if p["order_id"] == order_id), None)
        if plan is None or plan["recommended_agent"] != agent_id:
            raise MarketEngineError("agent is not the current eligible top-ranked candidate")
        try:
            result = self.exchange.accept_offer(order_id=order_id, provider_id=agent_id)
        except ExchangeError as exc:
            self._event(order_id, agent_id, "dispatch_rejected", {"reason": str(exc)})
            raise MarketEngineError(str(exc)) from exc
        self._event(order_id, agent_id, "dispatched", {
            "bounty": plan["bounty"], "required_capabilities": plan["required_capabilities"]
        })
        return result

    def _agents(self, now: int) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM market_agents WHERE enabled=1 ORDER BY agent_id").fetchall()
        result = []
        for row in rows:
            age = now - int(row["heartbeat_at"])
            if age < 0 or age > self.heartbeat_ttl:
                continue
            result.append({
                "agent_id": row["agent_id"],
                "capabilities": set(json.loads(row["capabilities_json"])),
                "min_bounty": int(row["min_bounty"]),
                "max_concurrent": int(row["max_concurrent"]),
            })
        return result

    def _active_load(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for order in self.exchange.order_book(status="accepted"):
            aid = order["provider_id"]
            counts[aid] = counts.get(aid, 0) + 1
        return counts

    def _requirements(self, order_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM market_order_requirements WHERE order_id=?",
                             (order_id,)).fetchone()
        if row is None:
            return None
        return {"required_capabilities": json.loads(row["required_capabilities_json"]),
                "min_bounty": int(row["min_bounty"])}

    def _event(self, order_id: str, agent_id: str, event_type: str,
               details: dict[str, Any]) -> None:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""INSERT INTO market_dispatch_events
                (order_id,agent_id,event_type,details_json) VALUES(?,?,?,?)""",
                (order_id, agent_id, event_type, json.dumps(details, sort_keys=True)))
            db.commit()

    def audit(self) -> dict[str, Any]:
        with self._connect() as db:
            agents = int(db.execute("SELECT COUNT(*) FROM market_agents").fetchone()[0])
            enabled = int(db.execute("SELECT COUNT(*) FROM market_agents WHERE enabled=1").fetchone()[0])
            requirements = int(db.execute("SELECT COUNT(*) FROM market_order_requirements").fetchone()[0])
            events = int(db.execute("SELECT COUNT(*) FROM market_dispatch_events").fetchone()[0])
        return {
            "registered_agents": agents, "enabled_agents": enabled,
            "orders_with_requirements": requirements, "dispatch_events": events,
            "heartbeat_ttl_seconds": self.heartbeat_ttl,
            "execution_enabled": False,
            "identity_authentication": False,
            "external_value": False,
        }
