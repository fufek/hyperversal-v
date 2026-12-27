"""Run one allow-listed Grimoria worker task locally without executing task code."""
from __future__ import annotations

import argparse
import json
import os

from hv5.grimoria_agent_auth import (
    ActorAuthenticator, AuthenticatedGrimoriaAgentEconomy,
    GitHubActionsEvidenceVerifier,
)
from hv5.grimoria_agent_economy import GrimoriaAgentEconomy
from hv5.grimoria_worker_runtime import GrimoriaWorkerRuntime


class _NoCI:
    def verify_run(self, **kwargs):
        raise RuntimeError("configure GRIMORIA_GITHUB_TOKEN and approved workflow IDs before submission")


def _service(database: str, token: str):
    authenticator = ActorAuthenticator.from_environment(database)
    allowed_repositories = set(json.loads(os.environ["GRIMORIA_ALLOWED_REPOSITORIES_JSON"]))
    workflow_config = json.loads(os.environ.get("GRIMORIA_ALLOWED_WORKFLOWS_JSON", "{}"))
    workflow_config = {repo: set(ids) for repo, ids in workflow_config.items()}
    if os.environ.get("GRIMORIA_GITHUB_TOKEN"):
        verifier = GitHubActionsEvidenceVerifier(
            token=os.environ["GRIMORIA_GITHUB_TOKEN"],
            allowed_workflows=workflow_config,
        )
    else:
        verifier = _NoCI()
    service = AuthenticatedGrimoriaAgentEconomy(
        GrimoriaAgentEconomy(database), authenticator=authenticator,
        ci_verifier=verifier, allowed_repositories=allowed_repositories,
    )
    return service, allowed_repositories


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--repository-path", required=True)
    parser.add_argument("--reports", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("inbox")
    run = sub.add_parser("run")
    run.add_argument("--task-id")
    submit = sub.add_parser("submit")
    submit.add_argument("--task-id", required=True)
    submit.add_argument("--submission-id", required=True)
    submit.add_argument("--ci-run-id", type=int, required=True)
    submit.add_argument("--report", required=True)
    args = parser.parse_args()

    agent_token = os.environ.get("GRIMORIA_AGENT_TOKEN", "")
    if not agent_token:
        parser.error("GRIMORIA_AGENT_TOKEN must contain a fresh one-use agent token")
    service, allowed = _service(args.database, agent_token)
    worker = GrimoriaWorkerRuntime(
        agent_service=service, agent_token=agent_token,
        repository_path=args.repository_path, report_directory=args.reports,
        allowed_repositories=allowed,
    )
    if args.command == "inbox":
        result = {"tasks": worker.inbox()}
    elif args.command == "run":
        result = worker.run_one(task_id=args.task_id)
    else:
        result = worker.submit_report(
            task_id=args.task_id, submission_id=args.submission_id,
            ci_run_id=args.ci_run_id, report_path=args.report,
            submission_token=agent_token,
        )
    print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
