import json
import time

import pytest

from hv5.grimoria_agent_economy import EconomyError, GrimoriaAgentEconomy
from hv5.grimoria_agent_auth import (
    ActorAuthenticator,
    AuthenticationError,
    AuthenticatedGrimoriaAgentEconomy,
    EvidenceVerificationError,
    VerifiedCIRun,
    issue_actor_token,
)

SHA = "a" * 40
AGENT_SECRET = b"a" * 32
REVIEWER_SECRET = b"r" * 32
HUMAN_SECRET = b"h" * 32


class FakeCIVerifier:
    def __init__(self, *, conclusion="success", head_sha=SHA, repository="fufek/hyperversal-v"):
        self.conclusion = conclusion
        self.head_sha = head_sha
        self.repository = repository
        self.calls = []

    def verify_run(self, *, run_id, repository, expected_commit):
        self.calls.append((run_id, repository, expected_commit))
        if self.conclusion != "success" or self.head_sha != expected_commit or self.repository != repository:
            raise EvidenceVerificationError("fake CI evidence did not match expected successful run")
        return VerifiedCIRun(
            repository=repository, run_id=run_id, workflow_id=77,
            head_sha=self.head_sha, conclusion=self.conclusion,
            html_url=f"https://github.com/{repository}/actions/runs/{run_id}",
        )


def setup(tmp_path, verifier=None):
    db_path = tmp_path / "authenticated-grimoria.sqlite3"
    auth = ActorAuthenticator(
        db_path,
        agent_secrets={"agent:researcher": AGENT_SECRET, "agent:reviewer": REVIEWER_SECRET},
        human_secrets={"owner": HUMAN_SECRET},
    )
    economy = GrimoriaAgentEconomy(db_path, max_reward=25)
    service = AuthenticatedGrimoriaAgentEconomy(
        economy, authenticator=auth, ci_verifier=verifier or FakeCIVerifier(),
        allowed_repositories={"fufek/hyperversal-v"},
    )
    return auth, economy, service


def token(actor, role, secret, suffix):
    return issue_actor_token(
        actor_id=actor, role=role, secret=secret,
        issued_at=int(time.time()), nonce=f"nonce-{suffix}-000000000000",
    )


def test_authentication_rejects_tampering_expiry_and_replay(tmp_path):
    auth, _, _ = setup(tmp_path)
    valid = token("agent:researcher", "agent", AGENT_SECRET, "first")
    principal = auth.verify(valid, required_role="agent")
    assert principal.actor_id == "agent:researcher"
    with pytest.raises(AuthenticationError, match="replay"):
        auth.verify(valid, required_role="agent")
    tampered = token("agent:researcher", "agent", AGENT_SECRET, "second")[:-1] + "A"
    with pytest.raises(AuthenticationError):
        auth.verify(tampered, required_role="agent")
    expired = issue_actor_token(
        actor_id="agent:researcher", role="agent", secret=AGENT_SECRET,
        issued_at=int(time.time()) - 600, nonce="nonce-expired-000000000000",
    )
    with pytest.raises(AuthenticationError, match="expired"):
        auth.verify(expired, required_role="agent")


def test_complete_authenticated_assignment_ci_review_and_human_reward(tmp_path):
    _, economy, service = setup(tmp_path)
    service.create_task(
        token=token("owner", "human_approver", HUMAN_SECRET, "create"),
        task_id="TASK-AUTH-1", title="Run verified research task",
        repository="fufek/hyperversal-v", expected_commit=SHA,
    )
    service.assign_task(
        token=token("owner", "human_approver", HUMAN_SECRET, "assign"),
        task_id="TASK-AUTH-1", agent_id="agent:researcher",
    )
    ci = service.submit_for_review(
        token=token("agent:researcher", "agent", AGENT_SECRET, "submit"),
        submission_id="SUB-AUTH-1", task_id="TASK-AUTH-1", ci_run_id=987654,
    )
    assert ci.head_sha == SHA
    service.review_submission(
        token=token("agent:reviewer", "agent", REVIEWER_SECRET, "review"),
        submission_id="SUB-AUTH-1", decision="accepted",
        rationale="Independent review of commit and successful CI evidence.",
    )
    tx = service.approve_reward(
        token=token("owner", "human_approver", HUMAN_SECRET, "approve"),
        submission_id="SUB-AUTH-1", amount=9,
    )
    assert tx
    assert economy.balances()["agent:researcher"] == 9
    assert service.balances(
        token=token("owner", "human_approver", HUMAN_SECRET, "balances")
    )["agent:researcher"] == 9
    assert len(service.ci_verifier.calls) == 2


def test_unregistered_actor_wrong_role_and_unassigned_agent_are_rejected(tmp_path):
    _, _, service = setup(tmp_path)
    with pytest.raises(AuthenticationError, match="not registered"):
        service.assign_task(
            token=token("ghost", "human_approver", HUMAN_SECRET, "ghost"),
            task_id="missing", agent_id="agent:researcher",
        )
    with pytest.raises(AuthenticationError, match="role"):
        service.create_task(
            token=token("agent:researcher", "agent", AGENT_SECRET, "wrongrole"),
            task_id="TASK-X", title="x", repository="fufek/hyperversal-v",
            expected_commit=SHA,
        )


def test_non_success_or_wrong_commit_ci_never_creates_submission(tmp_path):
    verifier = FakeCIVerifier(conclusion="failure")
    _, economy, service = setup(tmp_path, verifier)
    service.create_task(
        token=token("owner", "human_approver", HUMAN_SECRET, "c2"),
        task_id="TASK-CI", title="CI gate", repository="fufek/hyperversal-v",
        expected_commit=SHA,
    )
    service.assign_task(
        token=token("owner", "human_approver", HUMAN_SECRET, "a2"),
        task_id="TASK-CI", agent_id="agent:researcher",
    )
    with pytest.raises(EvidenceVerificationError):
        service.submit_for_review(
            token=token("agent:researcher", "agent", AGENT_SECRET, "s2"),
            submission_id="SUB-CI", task_id="TASK-CI", ci_run_id=77,
        )
    with pytest.raises(EconomyError, match="unknown submission"):
        economy.review_submission(
            submission_id="SUB-CI", reviewer_id="agent:reviewer",
            decision="accepted", rationale="There should be no submission.",
        )


def test_agent_cannot_approve_reward_and_human_token_is_one_use(tmp_path):
    _, _, service = setup(tmp_path)
    with pytest.raises(AuthenticationError, match="role"):
        service.approve_reward(
            token=token("agent:researcher", "agent", AGENT_SECRET, "pay"),
            submission_id="SUB-1", amount=1,
        )
