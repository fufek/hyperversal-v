import json
from unittest.mock import patch

import pytest

from hv5.grimoria_github_actions import GitHubActionsClient, GitHubActionsError


class Response:
    status = 200
    def __init__(self, value):
        self.value = json.dumps(value).encode()
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self, limit):
        return self.value


def test_run_metadata_is_fetched_and_normalized_from_github_api():
    payload = {
        "repository": {"full_name": "fufek/hyperversal-v"},
        "id": 123, "workflow_id": 45, "status": "completed",
        "conclusion": "success", "event": "push",
        "head_branch": "experiment/grimoria-self-hosted-runtime",
        "head_sha": "a" * 40, "run_attempt": 1,
    }
    with patch("urllib.request.urlopen", return_value=Response(payload)) as mocked:
        client = GitHubActionsClient("test-token")
        result = client.run_metadata("fufek/hyperversal-v", 123)
    assert result["id"] == 123
    assert result["workflow_id"] == 45
    request = mocked.call_args.args[0]
    assert request.get_header("Authorization") == "Bearer test-token"
    assert "actions/runs/123" in request.full_url


def test_artifact_must_belong_to_requested_run_and_be_unexpired():
    run = {"repository": "fufek/hyperversal-v", "id": 123, "workflow_id": 45,
           "status": "completed", "conclusion": "success", "event": "push",
           "head_branch": "experiment/grimoria-self-hosted-runtime", "head_sha": "b"*40}
    artifacts = {"artifacts": [{"id": 7, "name": "report", "expired": False}]}
    with patch.object(GitHubActionsClient, "run_metadata", return_value=run), \
         patch.object(GitHubActionsClient, "run_artifacts", return_value=[
             {"id": 7, "name": "report", "expired": False}]):
        result = GitHubActionsClient("token").verified_run(
            "fufek/hyperversal-v", 123, artifact_name="report")
    assert result["artifact"]["id"] == 7


def test_missing_token_fails_closed(monkeypatch):
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    with pytest.raises(GitHubActionsError, match="GH_TOKEN"):
        GitHubActionsClient()
