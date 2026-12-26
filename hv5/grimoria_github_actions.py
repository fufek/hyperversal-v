"""Read-only authenticated GitHub Actions metadata client (stdlib only).

The caller supplies a GitHub token with Actions read access. Tokens are never
written to disk or included in exceptions/log output. This module retrieves the
run and artifact metadata directly from api.github.com.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any


class GitHubActionsError(RuntimeError):
    """GitHub Actions metadata could not be authenticated or verified."""


class GitHubActionsClient:
    API = "https://api.github.com"

    def __init__(self, token: str | None = None, *, timeout: float = 15.0) -> None:
        self.token = token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not self.token:
            raise GitHubActionsError("set GH_TOKEN or GITHUB_TOKEN with Actions read permission")
        if timeout <= 0 or timeout > 60:
            raise ValueError("timeout must be in (0, 60]")
        self.timeout = timeout

    def _get(self, path: str) -> dict[str, Any]:
        if not path.startswith("/repos/") or ".." in path:
            raise GitHubActionsError("invalid GitHub API path")
        request = urllib.request.Request(
            self.API + path,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": "Bearer " + self.token,
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "Grimoria-Research-Client",
            },
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                if response.status != 200:
                    raise GitHubActionsError("GitHub API returned a non-success status")
                payload = response.read(2 * 1024 * 1024 + 1)
        except urllib.error.HTTPError as exc:
            raise GitHubActionsError(f"GitHub API request failed with HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError) as exc:
            raise GitHubActionsError(f"GitHub API request failed: {type(exc).__name__}") from None
        if len(payload) > 2 * 1024 * 1024:
            raise GitHubActionsError("GitHub API response exceeded size limit")
        try:
            result = json.loads(payload)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise GitHubActionsError("GitHub API returned invalid JSON") from None
        if not isinstance(result, dict):
            raise GitHubActionsError("GitHub API returned unexpected data")
        return result

    def run_metadata(self, repository: str, run_id: int) -> dict[str, Any]:
        if not isinstance(repository, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository) or ".." in repository:
            raise GitHubActionsError("repository must be an owner/name slug")
        if isinstance(run_id, bool) or not isinstance(run_id, int) or run_id < 1:
            raise GitHubActionsError("positive run ID is required")
        data = self._get(f"/repos/{repository}/actions/runs/{run_id}")
        return {
            "repository": data.get("repository", {}).get("full_name"),
            "id": data.get("id"),
            "workflow_id": data.get("workflow_id"),
            "status": data.get("status"),
            "conclusion": data.get("conclusion"),
            "event": data.get("event"),
            "head_branch": data.get("head_branch"),
            "head_sha": data.get("head_sha"),
            "run_attempt": data.get("run_attempt"),
            "html_url": data.get("html_url"),
            "created_at": data.get("created_at"),
            "updated_at": data.get("updated_at"),
        }

    def run_artifacts(self, repository: str, run_id: int) -> list[dict[str, Any]]:
        if not isinstance(repository, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository) or ".." in repository:
            raise GitHubActionsError("repository must be an owner/name slug")
        if isinstance(run_id, bool) or not isinstance(run_id, int) or run_id < 1:
            raise GitHubActionsError("positive run ID is required")
        data = self._get(f"/repos/{repository}/actions/runs/{run_id}/artifacts")
        artifacts = data.get("artifacts")
        if not isinstance(artifacts, list):
            raise GitHubActionsError("GitHub returned an invalid artifact list")
        return [{
            "id": item.get("id"), "name": item.get("name"),
            "size_in_bytes": item.get("size_in_bytes"),
            "expired": item.get("expired"), "created_at": item.get("created_at"),
            "expires_at": item.get("expires_at"),
        } for item in artifacts]

    def verified_run(self, repository: str, run_id: int, *,
                     artifact_name: str | None = None) -> dict[str, Any]:
        run = self.run_metadata(repository, run_id)
        if run["repository"] != repository or run["id"] != run_id:
            raise GitHubActionsError("GitHub run identity mismatch")
        artifacts = self.run_artifacts(repository, run_id)
        if artifact_name:
            matches = [a for a in artifacts if a["name"] == artifact_name and not a["expired"]]
            if len(matches) != 1:
                raise GitHubActionsError("expected exactly one unexpired report artifact for this run")
            artifact = matches[0]
        else:
            artifact = None
        return {"run": run, "artifact": artifact, "artifacts": artifacts}
