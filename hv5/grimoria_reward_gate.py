"""Evidence and independent-review gate for GRT reward settlement.

The caller must obtain run_metadata from the GitHub Actions REST API using a
trusted, authenticated connector. This module validates the returned fields
against the downloaded report manifest and a locally configured workflow allowlist.
It does not itself make network requests or authenticate GitHub.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

from hv5.grimoria_service_exchange import GrimoriaServiceExchange, ExchangeError


class RewardGateError(ValueError):
    """Reward evidence or review failed validation."""


class GrimoriaRewardGate:
    def __init__(self, database: str | Path, *, repository: str,
                 allowed_workflow_ids: set[int], allowed_branches: set[str]) -> None:
        self.database = str(database)
        self.repository = repository
        self.allowed_workflow_ids = set(allowed_workflow_ids)
        self.allowed_branches = set(allowed_branches)
        if not repository or not self.allowed_workflow_ids or not self.allowed_branches:
            raise ValueError("repository, workflow allowlist and branch allowlist are required")
        self.exchange = GrimoriaServiceExchange(database)
        with sqlite3.connect(self.database) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS reward_approvals (
                    approval_id TEXT PRIMARY KEY, order_id TEXT NOT NULL,
                    repository TEXT NOT NULL, run_id INTEGER NOT NULL,
                    workflow_id INTEGER NOT NULL, commit_sha TEXT NOT NULL,
                    manifest_sha256 TEXT NOT NULL, report_sha256 TEXT NOT NULL,
                    agent_id TEXT NOT NULL, reviewer_id TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('approved','rejected')),
                    rationale TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(repository,run_id,order_id)
                );
                CREATE TRIGGER IF NOT EXISTS reward_approvals_no_update
                  BEFORE UPDATE ON reward_approvals BEGIN
                    SELECT RAISE(ABORT, 'reward approvals are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS reward_approvals_no_delete
                  BEFORE DELETE ON reward_approvals BEGIN
                    SELECT RAISE(ABORT, 'reward approvals are append-only');
                END;
            """)

    @staticmethod
    def _sha(value: str, field: str) -> str:
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise RewardGateError(f"{field} must be a lowercase SHA-256 digest")
        return value

    def _validate_provenance(self, manifest: dict[str, Any],
                             run: dict[str, Any]) -> None:
        if manifest.get("schema") != "grimoria.report.v1":
            raise RewardGateError("unsupported report schema")
        if manifest.get("repository") != self.repository or run.get("repository") != self.repository:
            raise RewardGateError("repository mismatch")
        if run.get("status") != "completed" or run.get("conclusion") != "success":
            raise RewardGateError("GitHub Actions run must be completed successfully")
        if run.get("event") != "push":
            raise RewardGateError("only push-triggered workflow runs are eligible")
        workflow_id = run.get("workflow_id")
        if isinstance(workflow_id, bool) or workflow_id not in self.allowed_workflow_ids:
            raise RewardGateError("workflow ID is not allow-listed")
        if run.get("head_branch") not in self.allowed_branches:
            raise RewardGateError("branch is not allow-listed")
        run_id = run.get("id")
        if isinstance(run_id, bool) or not isinstance(run_id, int) or run_id < 1:
            raise RewardGateError("invalid GitHub Actions run ID")
        if manifest.get("run_id") != run_id or manifest.get("workflow_id") != workflow_id:
            raise RewardGateError("manifest run/workflow ID does not match GitHub")
        sha = run.get("head_sha")
        if not isinstance(sha, str) or len(sha) not in (40, 64) or any(c not in "0123456789abcdef" for c in sha):
            raise RewardGateError("invalid GitHub head commit SHA")
        if manifest.get("commit_sha") != sha or manifest.get("conclusion") != "success":
            raise RewardGateError("manifest commit or conclusion does not match GitHub")
        if not isinstance(manifest.get("files"), dict) or not manifest["files"]:
            raise RewardGateError("manifest contains no evidence files")

    def review(self, *, order_id: str, manifest: dict[str, Any],
               manifest_sha256: str, report_sha256: str,
               run_metadata: dict[str, Any], agent_id: str,
               reviewer_id: str, decision: str, rationale: str) -> str:
        manifest_sha256 = self._sha(manifest_sha256, "manifest_sha256")
        report_sha256 = self._sha(report_sha256, "report_sha256")
        if decision not in ("approved", "rejected"):
            raise RewardGateError("decision must be approved or rejected")
        if not rationale.strip():
            raise RewardGateError("review rationale is required")
        if not reviewer_id.startswith("human:") or reviewer_id == agent_id:
            raise RewardGateError("independent human reviewer required")
        order = self.exchange.get_order(order_id)
        if order["status"] != "accepted":
            raise RewardGateError("reward review requires an accepted exchange order")
        if order["provider_id"] != agent_id:
            raise RewardGateError("reviewed agent is not the accepted provider")
        self._validate_provenance(manifest, run_metadata)
        run_id = int(run_metadata["id"])
        workflow_id = int(run_metadata["workflow_id"])
        material = f"{self.repository}:{run_id}:{order_id}:{manifest_sha256}:{report_sha256}:{reviewer_id}:{decision}"
        approval_id = hashlib.sha256(material.encode()).hexdigest()
        with sqlite3.connect(self.database) as db:
            try:
                db.execute(
                    """INSERT INTO reward_approvals
                    (approval_id,order_id,repository,run_id,workflow_id,commit_sha,
                     manifest_sha256,report_sha256,agent_id,reviewer_id,decision,rationale)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (approval_id, order_id, self.repository, run_id, workflow_id,
                     manifest["commit_sha"], manifest_sha256, report_sha256,
                     agent_id, reviewer_id, decision, rationale),
                )
            except sqlite3.IntegrityError:
                old = db.execute("SELECT approval_id FROM reward_approvals WHERE repository=? AND run_id=? AND order_id=?",
                                 (self.repository, run_id, order_id)).fetchone()
                if not old or old[0] != approval_id:
                    raise RewardGateError("conflicting or duplicate reward review")
        return approval_id

    def settle(self, *, order_id: str, approval_id: str,
               approved_by: str) -> dict[str, Any]:
        with sqlite3.connect(self.database) as db:
            row = db.execute(
                "SELECT decision,reviewer_id,order_id FROM reward_approvals WHERE approval_id=?",
                (approval_id,),
            ).fetchone()
        if not row or row[0] != "approved" or row[2] != order_id:
            raise RewardGateError("no matching approved evidence review; settlement blocked")
        if approved_by != row[1]:
            raise RewardGateError("settlement approver must be the independent reviewer")
        return self.exchange.settle(order_id=order_id, approved_by=approved_by,
                                    approval_id=approval_id)
