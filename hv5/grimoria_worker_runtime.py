"""Local, allow-listed Grimoria worker runtime.

Workers do not execute task instructions as shell commands or Python. Each task
selects a built-in deterministic handler through a strict JSON instruction
document. The initial handler inventories a pinned Git commit and records
content hashes and bounded source metrics; it never uploads repository content.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any


class WorkerError(ValueError):
    """Task cannot be executed safely by this worker."""


MAX_FILES = 5000
MAX_TOTAL_BYTES = 20 * 1024 * 1024
MAX_BLOB_BYTES = 2 * 1024 * 1024
MAX_REPORT_BYTES = 2 * 1024 * 1024


def _git(repo_path: Path, *args: str, max_output: int = 4 * 1024 * 1024) -> bytes:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_path), *args],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise WorkerError(f"git operation failed: {args[0]}") from exc
    if len(result.stdout) > max_output:
        raise WorkerError("git output exceeds worker safety limit")
    return result.stdout


def _canonical_remote(value: str) -> str:
    value = value.strip()
    if value.startswith("git@github.com:"):
        value = "https://github.com/" + value[len("git@github.com:"):]
    if value.startswith("ssh://git@github.com/"):
        value = "https://github.com/" + value[len("ssh://git@github.com/"):]
    value = re.sub(r"^https://[^/@]+@github\.com/", "https://github.com/", value)
    value = value.removesuffix(".git").rstrip("/")
    match = re.fullmatch(r"https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", value)
    if not match:
        raise WorkerError("origin must be a GitHub repository URL")
    return match.group(1).lower()


class GrimoriaWorkerRuntime:
    def __init__(self, *, agent_service: Any, agent_token: str,
                 repository_path: str | Path, report_directory: str | Path,
                 allowed_repositories: set[str]) -> None:
        self.agent_service = agent_service
        self.agent_token = agent_token
        self.repository_path = Path(repository_path).resolve()
        raw_report_directory = Path(report_directory).expanduser().absolute()
        if raw_report_directory.is_symlink():
            raise WorkerError("report directory cannot be a symlink")
        self.report_directory = raw_report_directory.resolve()
        self.allowed_repositories = {r.lower() for r in allowed_repositories}
        if not self.repository_path.is_dir():
            raise WorkerError("repository_path must be an existing directory")
        if not self.allowed_repositories:
            raise WorkerError("at least one repository must be allow-listed")

    def inbox(self) -> list[dict[str, str]]:
        return self.agent_service.assigned_tasks(token=self.agent_token)

    def run_one(self, *, task_id: str | None = None) -> dict[str, Any]:
        tasks = self.inbox()
        if task_id is not None:
            tasks = [task for task in tasks if task["task_id"] == task_id]
        if not tasks:
            raise WorkerError("no matching assigned task in authenticated inbox")
        if len(tasks) != 1:
            raise WorkerError("select one task explicitly; worker never guesses")
        task = tasks[0]
        repository = task["repository"].lower()
        if repository not in self.allowed_repositories:
            raise WorkerError("task repository is not in the worker allow-list")
        if not re.fullmatch(r"[0-9a-f]{40,64}", task["expected_commit"]):
            raise WorkerError("task does not pin a full Git commit SHA")
        remote = _canonical_remote(_git(self.repository_path, "remote", "get-url", "origin").decode().strip())
        if remote != repository:
            raise WorkerError("local repository origin does not match the assigned task")
        head = _git(self.repository_path, "rev-parse", "HEAD").decode().strip()
        if head != task["expected_commit"]:
            raise WorkerError("local HEAD is not the exact commit pinned by the task")
        dirty = _git(self.repository_path, "status", "--porcelain", "--untracked-files=no").decode()
        if dirty.strip():
            raise WorkerError("tracked working tree is modified; refusing non-reproducible execution")

        try:
            spec = json.loads(task["instructions"])
        except (TypeError, json.JSONDecodeError) as exc:
            raise WorkerError("task instructions must be a JSON worker specification") from exc
        if not isinstance(spec, dict) or set(spec) - {"action", "max_files"}:
            raise WorkerError("worker specification contains unsupported fields")
        if spec.get("action") != "repository_snapshot":
            raise WorkerError("unsupported worker action; arbitrary commands are never executed")
        max_files = spec.get("max_files", MAX_FILES)
        if isinstance(max_files, bool) or not isinstance(max_files, int) or not 1 <= max_files <= MAX_FILES:
            raise WorkerError("max_files must be between 1 and 5000")

        report = self._repository_snapshot(task, max_files=max_files)
        payload = json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8")
        if len(payload) > MAX_REPORT_BYTES:
            raise WorkerError("report exceeds maximum permitted size")
        digest = hashlib.sha256(payload).hexdigest()
        self.report_directory.mkdir(parents=True, exist_ok=True)
        if self.report_directory.is_symlink():
            raise WorkerError("report directory cannot be a symlink")
        safe_id = re.sub(r"[^A-Za-z0-9_.-]", "_", task["task_id"])[:100]
        destination = self.report_directory / f"{safe_id}.{digest[:12]}.json"
        if destination.exists():
            raise WorkerError("refusing to overwrite an existing report")
        fd, temporary = tempfile.mkstemp(prefix=".grimoria-", suffix=".tmp", dir=self.report_directory)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        return {
            "task_id": task["task_id"], "agent_id": self._agent_id_from_token_context(),
            "repository": repository, "commit": head, "report_path": str(destination),
            "report_sha256": digest, "files_analyzed": report["summary"]["files_analyzed"],
            "status": "report_created_pending_ci_and_review",
            "next_step": "run the approved CI workflow on the pinned commit, then submit report digest for review",
        }

    def submit_report(self, *, task_id: str, submission_id: str,
                      ci_run_id: int, report_path: str | Path,
                      submission_token: str) -> dict[str, Any]:
        path = Path(report_path).expanduser()
        if path.is_symlink() or not path.is_file():
            raise WorkerError("report must be a regular, non-symlink file")
        raw = path.read_bytes()
        if len(raw) > MAX_REPORT_BYTES:
            raise WorkerError("report exceeds maximum permitted size")
        digest = hashlib.sha256(raw).hexdigest()
        try:
            report = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise WorkerError("report is not valid UTF-8 JSON") from exc
        if not isinstance(report, dict) or report.get("schema") != "grimoria.worker_report.v1":
            raise WorkerError("report schema is not recognized")
        if (report.get("task") or {}).get("task_id") != task_id:
            raise WorkerError("report belongs to a different task")
        with self.agent_service.economy._connect() as db:
            expected = db.execute(
                "SELECT repository,expected_commit FROM economy_task_expectations WHERE task_id=?",
                (task_id,),
            ).fetchone()
        if expected is None:
            raise WorkerError("task has no immutable repository/commit expectation")
        source = report.get("source") or {}
        if source.get("repository") != expected["repository"] or source.get("commit") != expected["expected_commit"]:
            raise WorkerError("report source does not match the immutable task expectation")
        ci = self.agent_service.submit_for_review(
            token=submission_token, submission_id=submission_id,
            task_id=task_id, ci_run_id=ci_run_id, report_sha256=digest,
        )
        return {
            "task_id": task_id, "submission_id": submission_id,
            "report_sha256": digest, "ci_run_id": ci.run_id,
            "ci_url": ci.html_url, "status": "submitted_for_independent_review",
        }

    def _agent_id_from_token_context(self) -> str:
        # The authenticated inbox call has already verified the token. The
        # service intentionally does not expose identity through caller input.
        # Report omits actor identity rather than decoding an untrusted token.
        return "authenticated_agent"

    def _repository_snapshot(self, task: dict[str, str], *, max_files: int) -> dict[str, Any]:
        commit = task["expected_commit"]
        listing = _git(self.repository_path, "ls-tree", "-r", "--name-only", commit,
                       max_output=2 * 1024 * 1024).decode("utf-8", "replace").splitlines()
        if len(listing) > max_files:
            raise WorkerError("commit contains more files than this task permits")
        extensions: Counter[str] = Counter()
        markers: Counter[str] = Counter()
        files = []
        total = 0
        for path in sorted(listing):
            if not path or path.startswith("/") or ".." in Path(path).parts:
                raise WorkerError("unsafe path in Git tree")
            blob = _git(self.repository_path, "show", f"{commit}:{path}",
                        max_output=MAX_BLOB_BYTES)
            total += len(blob)
            if total > MAX_TOTAL_BYTES:
                raise WorkerError("repository snapshot exceeds total byte limit")
            suffix = Path(path).suffix.lower() or "[no-extension]"
            extensions[suffix] += 1
            text = blob.decode("utf-8", "ignore")
            for marker in ("TODO", "FIXME", "XXX"):
                markers[marker] += len(re.findall(rf"\b{marker}\b", text))
            files.append({
                "path": path, "bytes": len(blob),
                "sha256": hashlib.sha256(blob).hexdigest(),
                "extension": suffix,
            })
        return {
            "schema": "grimoria.worker_report.v1",
            "task": {"task_id": task["task_id"], "title": task["title"]},
            "source": {"repository": task["repository"], "commit": commit},
            "method": "git_tree_blob_hash_inventory_and_bounded_text_marker_scan",
            "summary": {
                "files_analyzed": len(files), "total_bytes": total,
                "extensions": dict(sorted(extensions.items())),
                "markers": dict(sorted(markers.items())),
            },
            "files": files,
            "limitations": [
                "No source code was executed.",
                "No repository file contents were copied into the report.",
                "Marker counts are lexical indicators, not quality findings.",
                "This report does not establish correctness, security, or research validity.",
            ],
        }
