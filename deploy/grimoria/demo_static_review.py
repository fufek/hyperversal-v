"""Generate a real, bounded static-review demo for this checked-out commit.

The inbox adapter is a local fixture; repository contents and findings are real.
No repository code is executed and no authenticated task is submitted.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from hv5.grimoria_worker_runtime import GrimoriaWorkerRuntime


class DemoInbox:
    def __init__(self, task: dict[str, str]) -> None:
        self.task = task

    def assigned_tasks(self, *, token: str) -> list[dict[str, str]]:
        if token != "local-demo-only":
            raise ValueError("unexpected demo token")
        return [self.task]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--max-files", type=int, default=5000)
    args = parser.parse_args()

    repository = os.environ["GITHUB_REPOSITORY"]
    commit = os.environ["GITHUB_SHA"]
    task = {
        "task_id": "DEMO-SELF-REVIEW",
        "title": "Public repository Python static review demonstration",
        "instructions": json.dumps({
            "action": "python_static_review",
            "max_files": args.max_files,
        }),
        "repository": repository,
        "expected_commit": commit,
    }
    worker = GrimoriaWorkerRuntime(
        agent_service=DemoInbox(task),
        agent_token="local-demo-only",
        repository_path=Path.cwd(),
        report_directory=Path(args.output_dir),
        allowed_repositories={repository},
    )
    result = worker.run_one(task_id=task["task_id"])
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
