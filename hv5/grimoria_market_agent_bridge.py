"""Bridge internal-market dispatch into the authenticated agent task inbox.

A human approver authorizes each dispatch with a one-use HMAC token. The
selected agent must exist in the authenticated service's credential registry,
and the exchange task must have an immutable repository/commit expectation.
This bridge assigns work; it does not execute the agent or pay the bounty.
"""
from __future__ import annotations

import re
from typing import Any

from hv5.grimoria_agent_auth import AuthenticationError
from hv5.grimoria_market_engine import GrimoriaMarketEngine, MarketEngineError


class MarketAgentBridgeError(ValueError):
    """Market dispatch could not be safely linked to an authenticated task."""


class GrimoriaMarketAgentBridge:
    def __init__(self, engine: GrimoriaMarketEngine, agent_service: Any) -> None:
        self.engine = engine
        self.agent_service = agent_service

    def dispatch_offer(self, *, order_id: str, human_token: str,
                       now: int | None = None) -> dict[str, Any]:
        order = self.engine.exchange.get_order(order_id)
        if order["status"] not in ("open", "accepted"):
            raise MarketAgentBridgeError("offer must be open or already accepted by the same agent")
        task_id = str(order["task_id"])
        try:
            task = self.agent_service.economy.task_status(task_id)
        except Exception as exc:
            raise MarketAgentBridgeError("offer must reference an existing authenticated agent task") from exc

        with self.agent_service.economy._connect() as db:
            expectation = db.execute(
                "SELECT repository,expected_commit FROM economy_task_expectations WHERE task_id=?",
                (task_id,),
            ).fetchone()
        if expectation is None:
            raise MarketAgentBridgeError("task has no immutable repository and commit expectation")
        repository = str(expectation["repository"])
        commit = str(expectation["expected_commit"])
        if repository not in self.agent_service.allowed_repositories:
            raise MarketAgentBridgeError("task repository is not allow-listed")
        if not re.fullmatch(r"[0-9a-f]{40,64}", commit):
            raise MarketAgentBridgeError("task commit expectation is not a full Git object SHA")

        try:
            principal = self.agent_service.authenticator.verify(
                human_token, required_role="human_approver"
            )
        except AuthenticationError:
            raise
        if task["agent_id"] and task["agent_id"] != order["provider_id"]:
            raise MarketAgentBridgeError("task is already assigned to a different agent")

        if order["status"] == "open":
            plan = next((p for p in self.engine.plan(now=now) if p["order_id"] == order_id), None)
            if plan is None or plan["recommended_agent"] not in self.agent_service.authenticator.agent_secrets:
                raise MarketAgentBridgeError("no eligible authenticated agent is available")
            order = self.engine.dispatch(
                order_id=order_id, agent_id=plan["recommended_agent"],
                confirm_dispatch=True, now=now,
            )
        elif order["provider_id"] not in self.agent_service.authenticator.agent_secrets:
            raise MarketAgentBridgeError("accepted provider is not an authenticated agent")

        agent_id = str(order["provider_id"])
        if task["agent_id"] is None:
            # Token identity is verified once here; the in-process trusted bridge
            # uses that principal to create the assignment without replaying token.
            self.agent_service.economy.assign_task(
                task_id=task_id, agent_id=agent_id,
                assigned_by=f"human:{principal.actor_id}",
            )
        elif task["agent_id"] != agent_id:
            raise MarketAgentBridgeError("market provider and authenticated task assignment differ")

        inbox = self.agent_service.economy.task_status(task_id)
        return {
            "order_id": order_id,
            "order_status": order["status"],
            "task_id": task_id,
            "agent_id": agent_id,
            "task_status": inbox["status"],
            "repository": repository,
            "expected_commit": commit,
            "next_step": "authenticated_agent_can_fetch_its_task_inbox",
            "payout": "blocked_until_verified_submission_independent_review_and_human_approval",
        }
