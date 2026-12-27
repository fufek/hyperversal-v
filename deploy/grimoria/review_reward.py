"""Record an evidence review against live GitHub Actions run metadata.

The report bundle must be extracted from the named artifact belonging to the
specified run, then verified locally before this command is invoked.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from deploy.grimoria.report_client import verify
from hv5.grimoria_github_actions import GitHubActionsClient
from hv5.grimoria_reward_gate import GrimoriaRewardGate


def report_digest(files: dict[str, bytes]) -> str:
    digest = hashlib.sha256()
    for name in sorted(files):
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(files[name]).digest())
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, help="Extracted bundle from the named run artifact")
    parser.add_argument("--repository", required=True)
    parser.add_argument("--run-id", type=int, required=True)
    parser.add_argument("--artifact-name", default="grimoria-synthetic-report")
    parser.add_argument("--database", required=True)
    parser.add_argument("--order-id", required=True)
    parser.add_argument("--agent-id", required=True)
    parser.add_argument("--reviewer-id", required=True)
    parser.add_argument("--decision", choices=("approved", "rejected"), required=True)
    parser.add_argument("--rationale", required=True)
    parser.add_argument("--workflow-ids", required=True,
                        help="Comma-separated allow-listed numeric GitHub workflow IDs")
    parser.add_argument("--branches", required=True,
                        help="Comma-separated allow-listed branch names")
    args = parser.parse_args()

    manifest, manifest_hash, files = verify(args.bundle, args.repository)
    client = GitHubActionsClient()
    verified = client.verified_run(args.repository, args.run_id,
                                   artifact_name=args.artifact_name)
    run = verified["run"]
    if not verified["artifact"]:
        raise SystemExit("The named unexpired artifact is not attached to this run.")
    workflow_ids = {int(value) for value in args.workflow_ids.split(",") if value.strip()}
    branches = {value.strip() for value in args.branches.split(",") if value.strip()}
    gate = GrimoriaRewardGate(args.database, repository=args.repository,
                              allowed_workflow_ids=workflow_ids,
                              allowed_branches=branches)
    approval_id = gate.review(
        order_id=args.order_id, manifest=manifest,
        manifest_sha256=manifest_hash, report_sha256=report_digest(files),
        run_metadata=run, agent_id=args.agent_id,
        reviewer_id=args.reviewer_id, decision=args.decision,
        rationale=args.rationale,
    )
    print(json.dumps({
        "approval_id": approval_id, "decision": args.decision,
        "run_id": run["id"], "workflow_id": run["workflow_id"],
        "commit_sha": run["head_sha"], "artifact_id": verified["artifact"]["id"],
        "artifact_name": verified["artifact"]["name"],
        "reviewer_id": args.reviewer_id,
        "settlement": "blocked_until_separate_human_settlement_confirmation",
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
