import io
import json

import pytest

from hv5.grimoria_agent_http import create_app, build_service_from_environment
from hv5.grimoria_agent_auth import AuthenticationError


class StubService:
    def __init__(self):
        self.calls = []

    def balances(self, *, token):
        self.calls.append(("balances", token))
        if token != "human-token":
            raise AuthenticationError("bad token")
        return {"agent:one": 0}

    def assigned_tasks(self, *, token):
        self.calls.append(("assigned_tasks", token))
        if token != "agent-token":
            raise AuthenticationError("bad token")
        return [{"task_id": "TASK-1", "title": "Research"}]

    def create_task(self, **kwargs):
        self.calls.append(("create_task", kwargs))

    def assign_task(self, **kwargs):
        self.calls.append(("assign_task", kwargs))

    def submit_for_review(self, **kwargs):
        self.calls.append(("submit_for_review", kwargs))
        class CI:
            run_id = 55
            head_sha = "a" * 40
            conclusion = "success"
        return CI()

    def review_submission(self, **kwargs):
        self.calls.append(("review_submission", kwargs))

    def approve_reward(self, **kwargs):
        self.calls.append(("approve_reward", kwargs))
        return "TX-1"


def invoke(app, path, *, method="GET", token=None, payload=None):
    raw = json.dumps(payload or {}).encode()
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "CONTENT_LENGTH": str(len(raw)),
        "wsgi.input": io.BytesIO(raw),
    }
    if token:
        environ["HTTP_AUTHORIZATION"] = "Bearer " + token
    result = {}
    def start_response(status, headers):
        result["status"] = status
        result["headers"] = dict(headers)
    body = b"".join(app(environ, start_response))
    result["body"] = json.loads(body)
    return result


def test_http_health_is_public_and_balance_requires_authenticated_bearer():
    service = StubService()
    app = create_app(service)
    assert invoke(app, "/health")["status"] == "200 OK"
    assert invoke(app, "/v1/balances")["status"] == "401 Unauthorized"
    response = invoke(app, "/v1/balances", token="human-token")
    assert response["status"] == "200 OK"
    assert response["body"]["balances"] == {"agent:one": 0}
    assert response["headers"]["Cache-Control"] == "no-store"
    denied = invoke(app, "/v1/balances", token="bad-token")
    assert denied["status"] == "401 Unauthorized"
    assert denied["body"]["error"] == "actor authentication failed"
    inbox = invoke(app, "/v1/agents/me/tasks", token="agent-token")
    assert inbox["status"] == "200 OK"
    assert inbox["body"]["tasks"][0]["task_id"] == "TASK-1"


def test_http_task_assignment_submission_review_and_approval_routes():
    service = StubService()
    app = create_app(service)
    assert invoke(app, "/v1/tasks", method="POST", token="human-token", payload={
        "task_id": "TASK-1", "title": "Research", "repository": "fufek/hyperversal-v",
        "expected_commit": "a" * 40,
    })["status"] == "201 Created"
    assert invoke(app, "/v1/tasks/TASK-1/assign", method="POST", token="human-token", payload={
        "agent_id": "agent:one",
    })["status"] == "200 OK"
    submitted = invoke(app, "/v1/tasks/TASK-1/submissions", method="POST", token="agent-token", payload={
        "submission_id": "SUB-1", "ci_run_id": 55,
    })
    assert submitted["status"] == "201 Created"
    assert submitted["body"]["ci"] == "success"
    assert invoke(app, "/v1/submissions/SUB-1/review", method="POST", token="reviewer-token", payload={
        "decision": "accepted", "rationale": "Independent review",
    })["status"] == "200 OK"
    approved = invoke(app, "/v1/submissions/SUB-1/approve", method="POST", token="human-token", payload={
        "amount": 5,
    })
    assert approved["status"] == "201 Created"
    assert approved["body"]["transaction_id"] == "TX-1"
    assert [call[0] for call in service.calls] == [
        "create_task", "assign_task", "submit_for_review", "review_submission", "approve_reward"
    ]


def test_http_rejects_bad_json_oversized_body_and_unknown_routes():
    app = create_app(StubService())
    environ = {
        "REQUEST_METHOD": "POST", "PATH_INFO": "/v1/tasks",
        "CONTENT_LENGTH": "1", "wsgi.input": io.BytesIO(b"{"),
        "HTTP_AUTHORIZATION": "Bearer token",
    }
    result = {}
    body = b"".join(app(environ, lambda status, headers: result.update(status=status)))
    assert result["status"] == "400 Bad Request"
    assert json.loads(body)["error"] == "invalid JSON object"
    assert invoke(app, "/v1/unknown", method="POST", token="token")["status"] == "404 Not Found"
    huge = {
        "REQUEST_METHOD": "POST", "PATH_INFO": "/v1/tasks",
        "CONTENT_LENGTH": "20000", "wsgi.input": io.BytesIO(b"x" * 20000),
        "HTTP_AUTHORIZATION": "Bearer token",
    }
    result = {}
    body = b"".join(app(huge, lambda status, headers: result.update(status=status)))
    assert result["status"] == "413 Payload Too Large"


def test_runtime_requires_explicit_secrets_github_token_and_workflow_allowlist(monkeypatch, tmp_path):
    monkeypatch.setenv("GRIMORIA_AGENT_SECRETS_JSON", json.dumps({"agent:one": "YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE"}))
    monkeypatch.setenv("GRIMORIA_HUMAN_SECRETS_JSON", json.dumps({"owner": "aGhoaGhoaGhoaGhoaGhoaGhoaGhoaGhoaGhoaGhoaGho"}))
    monkeypatch.setenv("GRIMORIA_GITHUB_READ_TOKEN", "read-only-token")
    monkeypatch.setenv("GRIMORIA_ALLOWED_WORKFLOWS_JSON", json.dumps({"fufek/hyperversal-v": [123]}))
    monkeypatch.setenv("GRIMORIA_DATABASE_PATH", str(tmp_path / "grimoria.sqlite3"))
    service = build_service_from_environment()
    assert service.allowed_repositories == {"fufek/hyperversal-v"}
    assert service.ci_verifier.allowed_workflows == {"fufek/hyperversal-v": {123}}


def test_runtime_rejects_missing_configuration(monkeypatch):
    for name in (
        "GRIMORIA_AGENT_SECRETS_JSON", "GRIMORIA_HUMAN_SECRETS_JSON",
        "GRIMORIA_GITHUB_READ_TOKEN", "GRIMORIA_ALLOWED_WORKFLOWS_JSON",
        "GRIMORIA_DATABASE_PATH",
    ):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(RuntimeError, match="environment is incomplete"):
        build_service_from_environment()
