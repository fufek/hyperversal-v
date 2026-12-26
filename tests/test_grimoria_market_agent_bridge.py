import time

from hv5.grimoria_agent_auth import (
    ActorAuthenticator, AuthenticatedGrimoriaAgentEconomy, issue_actor_token,
)
from hv5.grimoria_agent_economy import GrimoriaAgentEconomy
from hv5.grimoria_market_engine import GrimoriaMarketEngine
from hv5.grimoria_market_agent_bridge import GrimoriaMarketAgentBridge
from hv5.grimoria_treasury import InternalTreasury


class FakeCI:
    def verify_run(self, *, run_id, repository, expected_commit):
        raise AssertionError("CI is checked only after the agent submits evidence")


def token(actor, role, secret, suffix):
    return issue_actor_token(actor_id=actor, role=role, secret=secret,
        nonce=f"nonce-{suffix}-000000000000")


def test_market_dispatch_assigns_offer_to_authenticated_agent_inbox(tmp_path):
    path = tmp_path / "bridge.sqlite"
    InternalTreasury(path).issue_reward(
        agent_id="agent:buyer", amount=40, idempotency_key="bridge-seed",
        task_id="SEED", evidence_refs=["test:seed"], approved_by="human:test",
        quality_gate_passed=True,
    )
    auth = ActorAuthenticator(path,
        agent_secrets={"agent:worker": b"a" * 32},
        human_secrets={"owner": b"h" * 32})
    economy = GrimoriaAgentEconomy(path)
    service = AuthenticatedGrimoriaAgentEconomy(
        economy, authenticator=auth, ci_verifier=FakeCI(),
        allowed_repositories={"fufek/hyperversal-v"})
    service.create_task(
        token=token("owner", "human_approver", b"h" * 32, "create"),
        task_id="TASK-BRIDGE", title="Verify source record",
        repository="fufek/hyperversal-v", expected_commit="a" * 40,
        instructions="Inspect the exact commit and report evidence.",
    )
    engine = GrimoriaMarketEngine(path)
    engine.exchange.create_offer(
        order_id="ORDER-BRIDGE", buyer_id="agent:buyer", task_id="TASK-BRIDGE",
        title="Verify source record", description="Research service", bounty=10)
    engine.publish_requirements(order_id="ORDER-BRIDGE",
        required_capabilities=["source-analysis"], min_bounty=5)
    engine.register_agent(agent_id="agent:worker",
        capabilities=["source-analysis"], now=int(time.time()))

    bridge = GrimoriaMarketAgentBridge(engine, service)
    result = bridge.dispatch_offer(
        order_id="ORDER-BRIDGE",
        human_token=token("owner", "human_approver", b"h" * 32, "dispatch"),
    )
    assert result["order_status"] == "accepted"
    assert result["agent_id"] == "agent:worker"
    assert result["task_status"] == "assigned"
    inbox = service.assigned_tasks(
        token=token("agent:worker", "agent", b"a" * 32, "inbox"))
    assert inbox[0]["task_id"] == "TASK-BRIDGE"
    assert inbox[0]["expected_commit"] == "a" * 40
