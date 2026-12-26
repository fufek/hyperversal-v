"""Authenticated agent identities and evidence-gated GRT workflow.

Secrets are supplied by the deployment environment and are never persisted.
Each action token is one-use, short-lived, and HMAC-SHA256 signed. This is a
controlled service boundary, not a claim that arbitrary Python callers are
sandboxed from the process or its environment.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import sqlite3
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol


class AuthenticationError(ValueError):
    """Raised when an actor credential is missing, invalid, expired or replayed."""


class EvidenceVerificationError(ValueError):
    """Raised when a GitHub Actions run cannot prove the required CI result."""


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    actor_id: str
    role: str
    issued_at: int
    nonce: str


@dataclass(frozen=True)
class VerifiedCIRun:
    repository: str
    run_id: int
    workflow_id: int
    head_sha: str
    conclusion: str
    html_url: str


class CIRunVerifier(Protocol):
    def verify_run(self, *, run_id: int, repository: str, expected_commit: str) -> VerifiedCIRun:
        ...


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def issue_actor_token(
    *, actor_id: str, role: str, secret: bytes, issued_at: int | None = None,
    nonce: str,
) -> str:
    """Create one short-lived action token in the agent/human client.

    The caller must hold only its own secret. Never expose the verifier's full
    secret registry to an agent process.
    """
    if len(secret) < 32:
        raise AuthenticationError("actor secret must contain at least 32 bytes")
    if not actor_id.strip() or not role.strip() or not nonce.strip():
        raise AuthenticationError("actor_id, role and nonce are required")
    payload = {
        "actor_id": actor_id,
        "role": role,
        "issued_at": int(time.time()) if issued_at is None else int(issued_at),
        "nonce": nonce,
    }
    encoded = _b64encode(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())
    signature = hmac.new(secret, encoded.encode("ascii"), hashlib.sha256).digest()
    return encoded + "." + _b64encode(signature)


class ActorAuthenticator:
    """Verify per-actor HMAC credentials and persist one-use nonce claims."""

    def __init__(
        self, database: str | Path, *, agent_secrets: dict[str, bytes],
        human_secrets: dict[str, bytes], max_age_seconds: int = 300,
        clock=time.time,
    ) -> None:
        self.database = str(database)
        self.agent_secrets = dict(agent_secrets)
        self.human_secrets = dict(human_secrets)
        self.max_age_seconds = max_age_seconds
        self.clock = clock
        if max_age_seconds < 1:
            raise ValueError("max_age_seconds must be positive")
        for actor_id, secret in {**self.agent_secrets, **self.human_secrets}.items():
            if not actor_id.strip() or not isinstance(secret, bytes) or len(secret) < 32:
                raise AuthenticationError("each actor needs a non-empty ID and a 32-byte secret")
        if set(self.agent_secrets) & set(self.human_secrets):
            raise AuthenticationError("an actor ID cannot have both agent and human roles")
        if self.database != ":memory:":
            Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS authenticated_nonces (
                    actor_id TEXT NOT NULL,
                    nonce TEXT NOT NULL,
                    issued_at INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    consumed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY(actor_id, nonce)
                )"""
            )
            for operation in ("UPDATE", "DELETE"):
                db.execute(
                    f"""CREATE TRIGGER IF NOT EXISTS authenticated_nonces_no_{operation.lower()}
                    BEFORE {operation} ON authenticated_nonces BEGIN
                        SELECT RAISE(ABORT, 'authentication nonce history is append-only');
                    END"""
                )

    @classmethod
    def from_environment(
        cls, database: str | Path, *,
        agent_env: str = "GRIMORIA_AGENT_SECRETS_JSON",
        human_env: str = "GRIMORIA_HUMAN_SECRETS_JSON",
        max_age_seconds: int = 300,
    ) -> "ActorAuthenticator":
        """Load base64url-encoded per-actor secrets from deployment env vars."""
        try:
            raw_agents = json.loads(os.environ[agent_env])
            raw_humans = json.loads(os.environ[human_env])
            if not isinstance(raw_agents, dict) or not isinstance(raw_humans, dict):
                raise TypeError("secret registries must be JSON objects")
            agents = {str(actor): _b64decode(secret) for actor, secret in raw_agents.items()}
            humans = {str(actor): _b64decode(secret) for actor, secret in raw_humans.items()}
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise AuthenticationError("actor secret environment variables are missing or invalid") from exc
        return cls(
            database, agent_secrets=agents, human_secrets=humans,
            max_age_seconds=max_age_seconds,
        )

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def knows_agent(self, actor_id: str) -> bool:
        return actor_id in self.agent_secrets

    def verify(self, token: str, *, required_role: str) -> AuthenticatedPrincipal:
        if not isinstance(token, str) or token.count(".") != 1:
            raise AuthenticationError("malformed actor token")
        encoded, signature_text = token.split(".", 1)
        try:
            payload = json.loads(_b64decode(encoded))
            actor_id = payload["actor_id"]
            role = payload["role"]
            issued_at = payload["issued_at"]
            nonce = payload["nonce"]
            signature = _b64decode(signature_text)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            raise AuthenticationError("malformed actor token payload") from exc
        if not all(isinstance(v, str) and v for v in (actor_id, role, nonce)):
            raise AuthenticationError("actor token fields are invalid")
        if isinstance(issued_at, bool) or not isinstance(issued_at, int):
            raise AuthenticationError("token timestamp must be an integer")
        if role != required_role:
            raise AuthenticationError(f"token role {role!r} cannot perform {required_role!r} action")
        secrets = self.agent_secrets if role == "agent" else self.human_secrets if role == "human_approver" else {}
        secret = secrets.get(actor_id)
        if secret is None:
            raise AuthenticationError("actor is not registered for this role")
        expected = hmac.new(secret, encoded.encode("ascii"), hashlib.sha256).digest()
        if not hmac.compare_digest(signature, expected):
            raise AuthenticationError("invalid actor token signature")
        now = int(self.clock())
        if issued_at > now + 30 or now - issued_at > self.max_age_seconds:
            raise AuthenticationError("actor token has expired or is not yet valid")
        if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", nonce):
            raise AuthenticationError("nonce must be 16-128 URL-safe characters")
        try:
            with self._connect() as db:
                db.execute(
                    "INSERT INTO authenticated_nonces(actor_id, nonce, issued_at, role) VALUES (?, ?, ?, ?)",
                    (actor_id, nonce, issued_at, role),
                )
        except sqlite3.IntegrityError as exc:
            raise AuthenticationError("actor token replay detected") from exc
        return AuthenticatedPrincipal(actor_id, role, issued_at, nonce)


class GitHubActionsEvidenceVerifier:
    """Verify completed successful Actions runs against an exact repo and commit."""

    def __init__(
        self, *, token: str, allowed_workflows: dict[str, set[int]],
        api_base: str = "https://api.github.com", timeout: int = 15,
        opener=urllib.request.urlopen,
    ) -> None:
        if not token:
            raise EvidenceVerificationError("GitHub API token is required")
        self.token = token
        self.allowed_workflows = {repo: set(ids) for repo, ids in allowed_workflows.items()}
        self.api_base = api_base.rstrip("/")
        self.timeout = timeout
        self.opener = opener

    def verify_run(self, *, run_id: int, repository: str, expected_commit: str) -> VerifiedCIRun:
        if repository not in self.allowed_workflows:
            raise EvidenceVerificationError("repository is not allow-listed for CI rewards")
        if isinstance(run_id, bool) or not isinstance(run_id, int) or run_id < 1:
            raise EvidenceVerificationError("run_id must be a positive integer")
        if not re.fullmatch(r"[0-9a-f]{40,64}", expected_commit):
            raise EvidenceVerificationError("expected commit must be a full Git object SHA")
        request = urllib.request.Request(
            f"{self.api_base}/repos/{repository}/actions/runs/{run_id}",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "Grimoria-GRT-evidence-verifier",
            },
        )
        try:
            with self.opener(request, timeout=self.timeout) as response:
                data = json.loads(response.read())
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise EvidenceVerificationError(f"could not verify GitHub Actions run: {exc}") from exc
        if data.get("id") != run_id:
            raise EvidenceVerificationError("GitHub API response run ID does not match request")
        if data.get("event") != "push":
            raise EvidenceVerificationError("only repository push CI runs can authorize GRT rewards")
        head_repo = (data.get("head_repository") or {}).get("full_name")
        if head_repo != repository:
            raise EvidenceVerificationError("CI head commit did not originate from the allow-listed repository")
        run_repo = (data.get("repository") or {}).get("full_name")
        workflow_id = data.get("workflow_id")
        if run_repo != repository:
            raise EvidenceVerificationError("CI run belongs to a different repository")
        if workflow_id not in self.allowed_workflows[repository]:
            raise EvidenceVerificationError("CI workflow is not approved for GRT rewards")
        if data.get("status") != "completed" or data.get("conclusion") != "success":
            raise EvidenceVerificationError("CI run has not completed successfully")
        if data.get("head_sha") != expected_commit:
            raise EvidenceVerificationError("CI run head SHA does not match the task commit")
        return VerifiedCIRun(
            repository=repository, run_id=run_id, workflow_id=int(workflow_id),
            head_sha=expected_commit, conclusion="success",
            html_url=str(data.get("html_url") or ""),
        )


class AuthenticatedGrimoriaAgentEconomy:
    """Authenticated service facade; never accept actor IDs as caller identity."""

    def __init__(
        self, economy: Any, *, authenticator: ActorAuthenticator,
        ci_verifier: CIRunVerifier, allowed_repositories: set[str],
    ) -> None:
        self.economy = economy
        self.authenticator = authenticator
        self.ci_verifier = ci_verifier
        self.allowed_repositories = set(allowed_repositories)
        with self.economy._connect() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS economy_task_expectations (
                    task_id TEXT PRIMARY KEY REFERENCES economy_tasks(task_id),
                    repository TEXT NOT NULL,
                    expected_commit TEXT NOT NULL,
                    instructions TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            columns = {row["name"] for row in db.execute("PRAGMA table_info(economy_task_expectations)")}
            if "instructions" not in columns:
                db.execute("ALTER TABLE economy_task_expectations ADD COLUMN instructions TEXT NOT NULL DEFAULT ''")
            for operation in ("UPDATE", "DELETE"):
                db.execute(
                    f"""CREATE TRIGGER IF NOT EXISTS economy_task_expectations_no_{operation.lower()}
                    BEFORE {operation} ON economy_task_expectations BEGIN
                        SELECT RAISE(ABORT, 'task expectations are append-only');
                    END"""
                )

    def create_task(
        self, *, token: str, task_id: str, title: str,
        repository: str, expected_commit: str, instructions: str = "",
    ) -> None:
        principal = self.authenticator.verify(token, required_role="human_approver")
        if repository not in self.allowed_repositories:
            raise EvidenceVerificationError("repository is not allow-listed")
        if not re.fullmatch(r"[0-9a-f]{40,64}", expected_commit):
            raise EvidenceVerificationError("expected commit must be a full Git object SHA")
        task_id = self.economy._required(task_id, "task_id")
        title = self.economy._required(title, "title")
        if not isinstance(instructions, str) or len(instructions) > 20_000:
            raise EvidenceVerificationError("task instructions must be text of at most 20000 characters")
        try:
            with self.economy._connect() as db:
                db.execute(
                    "INSERT INTO economy_tasks(task_id, title, created_by) VALUES (?, ?, ?)",
                    (task_id, title, f"human:{principal.actor_id}"),
                )
                db.execute(
                    """INSERT INTO economy_task_expectations
                    (task_id, repository, expected_commit, instructions)
                    VALUES (?, ?, ?, ?)""",
                    (task_id, repository, expected_commit, instructions),
                )
        except sqlite3.IntegrityError as exc:
            raise EvidenceVerificationError("task ID already exists or task constraints failed") from exc

    def assigned_tasks(self, *, token: str) -> list[dict[str, str]]:
        """List only tasks assigned to the authenticated agent."""
        principal = self.authenticator.verify(token, required_role="agent")
        with self.economy._connect() as db:
            rows = db.execute(
                """SELECT t.task_id, t.title, e.instructions, e.repository, e.expected_commit
                FROM economy_tasks AS t
                JOIN economy_assignments AS a USING(task_id)
                JOIN economy_task_expectations AS e USING(task_id)
                WHERE a.agent_id = ?
                ORDER BY t.created_at, t.task_id""",
                (principal.actor_id,),
            ).fetchall()
        return [
            {
                "task_id": str(row["task_id"]),
                "title": str(row["title"]),
                "instructions": str(row["instructions"]),
                "repository": str(row["repository"]),
                "expected_commit": str(row["expected_commit"]),
            }
            for row in rows
        ]

    def assign_task(self, *, token: str, task_id: str, agent_id: str) -> None:
        principal = self.authenticator.verify(token, required_role="human_approver")
        if not self.authenticator.knows_agent(agent_id):
            raise AuthenticationError("task target is not a registered agent identity")
        self.economy.assign_task(
            task_id=task_id, agent_id=agent_id, assigned_by=f"human:{principal.actor_id}"
        )

    def submit_for_review(
        self, *, token: str, submission_id: str, task_id: str, ci_run_id: int,
        report_sha256: str | None = None, summary_sha256: str | None = None,
    ) -> VerifiedCIRun:
        principal = self.authenticator.verify(token, required_role="agent")
        if report_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", report_sha256):
            raise EvidenceVerificationError("report_sha256 must be a lowercase SHA-256 digest")
        if summary_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", summary_sha256):
            raise EvidenceVerificationError("summary_sha256 must be a lowercase SHA-256 digest")
        with self.economy._connect() as db:
            assignment = db.execute(
                "SELECT agent_id FROM economy_assignments WHERE task_id = ?", (task_id,)
            ).fetchone()
            expected = db.execute(
                "SELECT repository, expected_commit, instructions FROM economy_task_expectations WHERE task_id = ?",
                (task_id,),
            ).fetchone()
        if assignment is None or assignment["agent_id"] != principal.actor_id:
            raise AuthenticationError("authenticated agent is not assigned to this task")
        if expected is None:
            raise EvidenceVerificationError("task has no immutable repository/commit expectation")
        try:
            worker_spec = json.loads(str(expected["instructions"] or ""))
        except (TypeError, ValueError, json.JSONDecodeError):
            worker_spec = None
        if isinstance(worker_spec, dict) and worker_spec.get("action") in {
            "repository_snapshot", "python_static_review"
        } and (report_sha256 is None or summary_sha256 is None):
            raise EvidenceVerificationError("worker tasks require both JSON report and Markdown summary digests")
        ci = self.ci_verifier.verify_run(
            run_id=ci_run_id, repository=str(expected["repository"]),
            expected_commit=str(expected["expected_commit"]),
        )
        self.economy.submit_for_review(
            submission_id=submission_id, task_id=task_id, agent_id=principal.actor_id,
            evidence_refs=[
                f"commit:{ci.head_sha}",
                f"github-actions:{ci.repository}/runs/{ci.run_id}",
                f"workflow:{ci.workflow_id}",
                *([f"report-sha256:{report_sha256}"] if report_sha256 else []),
                *([f"summary-sha256:{summary_sha256}"] if summary_sha256 else []),
            ],
        )
        return ci

    def review_submission(
        self, *, token: str, submission_id: str, decision: str, rationale: str,
    ) -> None:
        principal = self.authenticator.verify(token, required_role="agent")
        self.economy.review_submission(
            submission_id=submission_id, reviewer_id=principal.actor_id,
            decision=decision, rationale=rationale,
        )

    def approve_reward(
        self, *, token: str, submission_id: str, amount: int,
    ) -> str:
        principal = self.authenticator.verify(token, required_role="human_approver")
        with self.economy._connect() as db:
            row = db.execute(
                """SELECT s.task_id FROM economy_submissions AS s
                JOIN economy_reviews AS r USING(submission_id)
                WHERE s.submission_id = ? AND r.decision = 'accepted'""",
                (submission_id,),
            ).fetchone()
            if row is None:
                raise EvidenceVerificationError("only an independently accepted submission can be rewarded")
            expected = db.execute(
                "SELECT repository, expected_commit FROM economy_task_expectations WHERE task_id = ?",
                (row["task_id"],),
            ).fetchone()
            submission = db.execute(
                "SELECT evidence_refs_json FROM economy_submissions WHERE submission_id = ?",
                (submission_id,),
            ).fetchone()
        if expected is None or submission is None:
            raise EvidenceVerificationError("task expectation or submission evidence is missing")
        refs = json.loads(submission["evidence_refs_json"])
        run_ref = next((ref for ref in refs if ref.startswith("github-actions:")), None)
        if run_ref is None:
            raise EvidenceVerificationError("submission has no verified GitHub Actions run")
        match = re.fullmatch(r"github-actions:(.+)/runs/(\d+)", run_ref)
        if not match:
            raise EvidenceVerificationError("stored GitHub Actions evidence reference is malformed")
        ci = self.ci_verifier.verify_run(
            run_id=int(match.group(2)), repository=str(expected["repository"]),
            expected_commit=str(expected["expected_commit"]),
        )
        return self.economy.approve_reward(
            submission_id=submission_id, amount=amount,
            approved_by=f"human:{principal.actor_id}",
        )

    def balances(self, *, token: str) -> dict[str, int]:
        principal = self.authenticator.verify(token, required_role="human_approver")
        if principal.role != "human_approver":
            raise AuthenticationError("only an authenticated human approver can view all balances")
        return self.economy.balances()
