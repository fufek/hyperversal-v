"""Operator CLI for Grimoria's internal market planner.

Agent registration and heartbeat are local declarations, not cryptographic
authentication. Dispatch only assigns an existing funded offer; it does not
execute a worker, approve a review, or release escrow.
"""
from __future__ import annotations

import argparse
import json

from hv5.grimoria_market_engine import GrimoriaMarketEngine


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, help="Path to Grimoria SQLite ledger")
    sub = parser.add_subparsers(dest="command", required=True)

    register = sub.add_parser("register-agent")
    register.add_argument("--agent-id", required=True)
    register.add_argument("--capabilities", required=True, help="Comma-separated explicit capability labels")
    register.add_argument("--min-bounty", type=int, default=0)
    register.add_argument("--max-concurrent", type=int, default=1)

    heartbeat = sub.add_parser("heartbeat")
    heartbeat.add_argument("--agent-id", required=True)

    requirements = sub.add_parser("set-requirements")
    requirements.add_argument("--order-id", required=True)
    requirements.add_argument("--capabilities", required=True)
    requirements.add_argument("--min-bounty", type=int, default=0)

    plan = sub.add_parser("plan")
    plan.add_argument("--now", type=int)

    dispatch = sub.add_parser("dispatch")
    dispatch.add_argument("--order-id", required=True)
    dispatch.add_argument("--agent-id", required=True)
    dispatch.add_argument("--confirm", action="store_true",
                          help="Required: accept and assign this open offer")

    sub.add_parser("audit")
    args = parser.parse_args()
    engine = GrimoriaMarketEngine(args.database)

    if args.command == "register-agent":
        engine.register_agent(agent_id=args.agent_id,
            capabilities=args.capabilities.split(","),
            min_bounty=args.min_bounty, max_concurrent=args.max_concurrent)
        result = {"registered": args.agent_id, "warning": "local registry; identity is not authenticated"}
    elif args.command == "heartbeat":
        engine.heartbeat(agent_id=args.agent_id)
        result = {"heartbeat_updated": args.agent_id}
    elif args.command == "set-requirements":
        engine.publish_requirements(order_id=args.order_id,
            required_capabilities=args.capabilities.split(","),
            min_bounty=args.min_bounty)
        result = {"requirements_saved": args.order_id}
    elif args.command == "plan":
        result = {"mode": "read_only_plan", "matches": engine.plan(now=args.now)}
    elif args.command == "dispatch":
        result = engine.dispatch(order_id=args.order_id, agent_id=args.agent_id,
                                 confirm_dispatch=args.confirm)
    else:
        result = engine.audit()
    print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
