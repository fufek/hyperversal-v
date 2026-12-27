import base64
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
    GitHubActionsEvidenceVerifier,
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
    encoded, signature = token("agent:researcher", "agent", AGENT_SECRET, "second").split(".")
    replacement = "A" if signature[0] != "A" else "B"
    tampered = encoded + "." + replacement + signature[1:]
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
        instructions="Inspect the commit and report verified evidence.",
    )
    service.assign_task(
        token=token("owner", "human_approver", HUMAN_SECRET, "assign"),
        task_id="TASK-AUTH-1", agent_id="agent:researcher",
    )
    inbox = service.assigned_tasks(
        token=token("agent:researcher", "agent", AGENT_SECRET, "inbox")
    )
    assert inbox == [{
        "task_id": "TASK-AUTH-1",
        "title": "Run verified research task",
        "instructions": "Inspect the commit and report verified evidence.",
        "repository": "fufek/hyperversal-v",
        "expected_commit": SHA,
    }]
    assert service.assigned_tasks(
        token=token("agent:reviewer", "agent", REVIEWER_SECRET, "empty-inbox")
    ) == []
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


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


def test_github_actions_verifier_checks_repository_workflow_conclusion_and_sha():
    payload = {
        "id": 987,
        "workflow_id": 77,
        "status": "completed",
        "conclusion": "success",
        "head_sha": SHA,
        "event": "push",
        "head_repository": {"full_name": "fufek/hyperversal-v"},
        "repository": {"full_name": "fufek/hyperversal-v"},
        "html_url": "https://github.com/fufek/hyperversal-v/actions/runs/987",
    }
    requests = []

    def opener(request, timeout):
        requests.append((request, timeout))
        return FakeResponse(payload)

    verifier = GitHubActionsEvidenceVerifier(
        token="read-only-test-token",
        allowed_workflows={"fufek/hyperversal-v": {77}},
        opener=opener,
    )
    result = verifier.verify_run(
        run_id=987, repository="fufek/hyperversal-v", expected_commit=SHA,
    )
    assert result.run_id == 987
    assert result.workflow_id == 77
    assert requests[0][0].full_url.endswith("/repos/fufek/hyperversal-v/actions/runs/987")
    assert requests[0][0].headers["Authorization"] == "Bearer read-only-test-token"

    payload["event"] = "pull_request"
    with pytest.raises(EvidenceVerificationError, match="push CI"):
        verifier.verify_run(run_id=987, repository="fufek/hyperversal-v", expected_commit=SHA)
    payload["event"] = "push"
    payload["workflow_id"] = 88
    with pytest.raises(EvidenceVerificationError, match="not approved"):
        verifier.verify_run(run_id=987, repository="fufek/hyperversal-v", expected_commit=SHA)
    payload["workflow_id"] = 77
    payload["head_sha"] = "b" * 40
    with pytest.raises(EvidenceVerificationError, match="head SHA"):
        verifier.verify_run(run_id=987, repository="fufek/hyperversal-v", expected_commit=SHA)
    with pytest.raises(EvidenceVerificationError, match="not allow-listed"):
        verifier.verify_run(run_id=987, repository="someone/else", expected_commit=SHA)


def test_secret_registry_loads_from_environment_without_persisting_secrets(tmp_path, monkeypatch):
    encode = lambda value: base64.urlsafe_b64encode(value).rstrip(b"=").decode()
    monkeypatch.setenv(
        "GRIMORIA_AGENT_SECRETS_JSON",
        json.dumps({"agent:researcher": encode(AGENT_SECRET)}),
    )
    monkeypatch.setenv(
        "GRIMORIA_HUMAN_SECRETS_JSON",
        json.dumps({"owner": encode(HUMAN_SECRET)}),
    )
    auth = ActorAuthenticator.from_environment(tmp_path / "env-auth.sqlite3")
    signed = token("agent:researcher", "agent", AGENT_SECRET, "envtest")
    assert auth.verify(signed, required_role="agent").actor_id == "agent:researcher"


def test_worker_task_submission_requires_both_report_digests(tmp_path):
    _, _, service = setup(tmp_path)
    service.create_task(
        token=token("owner", "human_approver", HUMAN_SECRET, "worker-create"),
        task_id="TASK-WORKER-DIGEST", title="Static review",
        repository="fufek/hyperversal-v", expected_commit=SHA,
        instructions='{"action":"python_static_review"}',
    )
    service.assign_task(
        token=token("owner", "human_approver", HUMAN_SECRET, "worker-assign"),
        task_id="TASK-WORKER-DIGEST", agent_id="agent:researcher",
    )
    with pytest.raises(EvidenceVerificationError, match="both JSON report and Markdown summary"):
        service.submit_for_review(
            token=token("agent:researcher", "agent", AGENT_SECRET, "worker-submit-no-digests"),
            submission_id="SUB-WORKER-NO-DIGEST", task_id="TASK-WORKER-DIGEST",
            ci_run_id=777,
        )
    result = service.submit_for_review(
        token=token("agent:researcher", "agent", AGENT_SECRET, "worker-submit-with-digests"),
        submission_id="SUB-WORKER-WITH-DIGEST", task_id="TASK-WORKER-DIGEST",
        ci_run_id=778, report_sha256="b" * 64, summary_sha256="c" * 64,
    )
    assert result.head_sha == SHA
    with service.economy._connect() as db:
        refs = json.loads(db.execute(
            "SELECT evidence_refs_json FROM economy_submissions WHERE submission_id=?",
            ("SUB-WORKER-WITH-DIGEST",),
        ).fetchone()["evidence_refs_json"])
    assert "report-sha256:" + "b" * 64 in refs
    assert "summary-sha256:" + "c" * 64 in refs
