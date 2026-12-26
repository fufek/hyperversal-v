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
        action = spec.get("action")
        if action not in {"repository_snapshot", "python_static_review"}:
            raise WorkerError("unsupported worker action; arbitrary commands are never executed")
        max_files = spec.get("max_files", MAX_FILES)
        if isinstance(max_files, bool) or not isinstance(max_files, int) or not 1 <= max_files <= MAX_FILES:
            raise WorkerError("max_files must be between 1 and 5000")

        report = (self._repository_snapshot(task, max_files=max_files)
                  if action == "repository_snapshot"
                  else self._python_static_review(task, max_files=max_files))
        payload = json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8")
        if len(payload) > MAX_REPORT_BYTES:
            raise WorkerError("report exceeds maximum permitted size")
        digest = hashlib.sha256(payload).hexdigest()
        self.report_directory.mkdir(parents=True, exist_ok=True)
        if self.report_directory.is_symlink():
            raise WorkerError("report directory cannot be a symlink")
        safe_id = re.sub(r"[^A-Za-z0-9_.-]", "_", task["task_id"])[:100]
        destination = self.report_directory / f"{safe_id}.{digest[:12]}.json"
        summary_path = destination.with_suffix(".md")
        if destination.exists() or summary_path.exists():
            raise WorkerError("refusing to overwrite an existing report")
        summary_payload = self._render_markdown(report).encode("utf-8")
        if len(summary_payload) > MAX_REPORT_BYTES:
            raise WorkerError("human-readable summary exceeds maximum permitted size")
        summary_digest = hashlib.sha256(summary_payload).hexdigest()
        self._write_atomic(destination, payload)
        self._write_atomic(summary_path, summary_payload)
        return {
            "task_id": task["task_id"],
            "repository": repository, "commit": head, "report_path": str(destination),
            "report_sha256": digest, "summary_path": str(summary_path),
            "summary_sha256": summary_digest,
            "files_analyzed": report["summary"]["files_analyzed"],
            "status": "report_created_pending_ci_and_review",
            "next_step": "run the approved CI workflow on the pinned commit, then submit report digest for review",
        }

    @staticmethod
    def _write_atomic(destination: Path, payload: bytes) -> None:
        fd, temporary = tempfile.mkstemp(prefix=".grimoria-", suffix=".tmp", dir=destination.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    @staticmethod
    def _render_markdown(report: dict[str, Any]) -> str:
        def cell(value: Any) -> str:
            # Treat repository/task-derived text as untrusted Markdown input.
            text = re.sub(r"[\\r\\n\\t\\x00-\\x1f\\x7f]+", " ", str(value))
            return (text.replace("&", "&amp;").replace("|", "&#124;")
                    .replace("`", "&#96;").replace("<", "&lt;").replace(">", "&gt;"))

        task = report["task"]
        source = report["source"]
        summary = report["summary"]
        lines = [
            "# Grimoria — raport z przeglądu",
            "",
            f"- Zadanie: {cell(task['task_id'])} — {cell(task['title'])}",
            f"- Repozytorium: {cell(source['repository'])}",
            f"- Commit: `{cell(source['commit'])}`",
            f"- Metoda: `{cell(report['method'])}`",
            "",
            "## Podsumowanie",
            "",
        ]
        for key, value in summary.items():
            lines.append(f"- **{cell(key)}:** {json.dumps(value, ensure_ascii=False, sort_keys=True)}")
        findings = report.get("findings", [])
        if findings:
            lines.extend(["", "## Ustalenia", "", "| Ważność | Reguła | Lokalizacja | Opis |",
                          "|---|---|---|---|"])
            for item in findings:
                path = cell(item.get("path", ""))
                message = cell(item.get("message", ""))
                lines.append(
                    f"| {cell(item.get('severity', 'review'))} | `{cell(item.get('rule', ''))}` | "
                    f"`{path}:{cell(item.get('line', '?'))}` | {message} |"
                )
        else:
            lines.extend(["", "Brak ustaleń według włączonych reguł. Nie oznacza to braku błędów ani podatności."])
        lines.extend(["", "## Ograniczenia", ""])
        lines.extend(f"- {cell(item)}" for item in report.get("limitations", []))
        lines.extend([
            "",
            "Raport wygenerowany deterministycznie dla wskazanego commita. "
            "Ustalenia automatyczne wymagają interpretacji człowieka.",
            "",
        ])
        return "\n".join(lines)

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
        summary_path = path.with_suffix(".md")
        if summary_path.is_symlink() or not summary_path.is_file():
            raise WorkerError("human-readable summary companion is missing or unsafe")
        summary_raw = summary_path.read_bytes()
        if len(summary_raw) > MAX_REPORT_BYTES:
            raise WorkerError("human-readable summary exceeds maximum permitted size")
        summary_digest = hashlib.sha256(summary_raw).hexdigest()
        ci = self.agent_service.submit_for_review(
            token=submission_token, submission_id=submission_id,
            task_id=task_id, ci_run_id=ci_run_id,
            report_sha256=digest, summary_sha256=summary_digest,
        )
        return {
            "task_id": task_id, "submission_id": submission_id,
            "report_sha256": digest, "summary_sha256": summary_digest,
            "ci_run_id": ci.run_id,
            "ci_url": ci.html_url, "status": "submitted_for_independent_review",
        }

    def _python_static_review(self, task: dict[str, str], *, max_files: int) -> dict[str, Any]:
        import ast

        commit = task["expected_commit"]
        raw_tree = _git(self.repository_path, "ls-tree", "-r", "-z", commit,
                        max_output=2 * 1024 * 1024)
        entries: list[tuple[str, str]] = []
        for record in raw_tree.split(b"\0"):
            if not record:
                continue
            try:
                metadata, raw_path = record.split(b"\t", 1)
                mode, object_type, object_id = metadata.decode("ascii").split(" ")
                path = raw_path.decode("utf-8")
            except (ValueError, UnicodeDecodeError) as exc:
                raise WorkerError("Git tree contains an unsupported entry") from exc
            if object_type != "blob":
                continue
            if mode not in {"100644", "100755"}:
                raise WorkerError("symlinks and special Git entries are not inspected")
            if path.endswith(".py"):
                entries.append((path, object_id))
            if len(entries) > max_files:
                raise WorkerError("Python file count exceeds this task's limit")

        if entries:
            request = b"".join((oid + "\n").encode("ascii") for _, oid in entries)
            try:
                result = subprocess.run(
                    ["git", "-C", str(self.repository_path), "cat-file", "--batch"],
                    input=request, check=True, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, timeout=60,
                )
            except (OSError, subprocess.SubprocessError) as exc:
                raise WorkerError("could not read pinned Python source blobs") from exc
            if len(result.stdout) > MAX_TOTAL_BYTES + len(entries) * 128:
                raise WorkerError("Python source exceeds total byte limit")
            raw = result.stdout
        else:
            raw = b""
        offset = 0
        total = 0
        findings: list[dict[str, Any]] = []
        file_reports: list[dict[str, Any]] = []
        secret_patterns = (
            re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
            re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
            re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
            re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
        )
        for path, oid in entries:
            newline = raw.find(b"\n", offset)
            if newline < 0:
                raise WorkerError("truncated git cat-file response")
            header = raw[offset:newline].decode("ascii", "replace").split()
            if len(header) != 3 or header[0] != oid or header[1] != "blob":
                raise WorkerError("git returned an unexpected Python blob identity")
            size = int(header[2])
            begin, end = newline + 1, newline + 1 + size
            if size > MAX_BLOB_BYTES or total + size > MAX_TOTAL_BYTES or end >= len(raw) or raw[end:end + 1] != b"\n":
                raise WorkerError("Python source exceeds blob/total limits or is truncated")
            blob = raw[begin:end]
            offset = end + 1
            total += size
            text = blob.decode("utf-8", "replace")
            file_findings = []
            for line_number, line in enumerate(text.splitlines(), 1):
                if any(pattern.search(line) for pattern in secret_patterns):
                    item = {"path": path, "line": line_number, "rule": "credential_like_literal",
                            "severity": "review", "message": "Possible credential-shaped literal; value intentionally omitted."}
                    findings.append(item)
                    file_findings.append(item)
            try:
                tree = ast.parse(text, filename=path)
            except SyntaxError as exc:
                item = {"path": path, "line": int(exc.lineno or 1), "rule": "python_syntax_error",
                        "severity": "high", "message": "Python source could not be parsed."}
                findings.append(item)
                file_findings.append(item)
                file_reports.append({"path": path, "sha256": hashlib.sha256(blob).hexdigest(),
                                     "syntax_valid": False, "findings": len(file_findings)})
                continue
            for node in ast.walk(tree):
                rule = None
                message = None
                severity = "review"
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                        rule, message = "dynamic_code_execution", "Dynamic code execution call requires manual review."
                    elif isinstance(node.func, ast.Attribute) and node.func.attr == "system" and isinstance(node.func.value, ast.Name) and node.func.value.id == "os":
                        rule, message = "os_system_call", "OS shell invocation requires manual review."
                    elif isinstance(node.func, ast.Attribute) and node.func.attr in {"run", "call", "Popen"} and isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess":
                        if any(keyword.arg == "shell" and isinstance(keyword.value, ast.Constant) and keyword.value.value is True for keyword in node.keywords):
                            rule, message = "subprocess_shell_true", "Subprocess call enables shell=True."
                elif isinstance(node, ast.ExceptHandler) and node.type is None:
                    rule, message = "bare_except", "Bare except handler can conceal unrelated failures."
                if rule:
                    item = {"path": path, "line": int(getattr(node, "lineno", 1)),
                            "rule": rule, "severity": severity, "message": message}
                    findings.append(item)
                    file_findings.append(item)
            file_reports.append({"path": path, "sha256": hashlib.sha256(blob).hexdigest(),
                                 "syntax_valid": True, "findings": len(file_findings)})
        if offset != len(raw):
            raise WorkerError("unexpected trailing data from git cat-file")
        return {
            "schema": "grimoria.worker_report.v1",
            "task": {"task_id": task["task_id"], "title": task["title"]},
            "source": {"repository": task["repository"], "commit": commit},
            "method": "python_ast_static_review_no_code_execution",
            "summary": {
                "files_analyzed": len(file_reports), "python_bytes": total,
                "syntax_errors": sum(not item["syntax_valid"] for item in file_reports),
                "findings_by_rule": dict(sorted(Counter(item["rule"] for item in findings).items())),
                "finding_count": len(findings),
            },
            "files": file_reports,
            "findings": findings,
            "limitations": [
                "Static heuristics only; no code was executed.",
                "A finding is a review lead, not proof of exploitability or a vulnerability.",
                "Absence of findings does not establish security or correctness.",
                "Credential-shaped literals are flagged without reproducing their values.",
                "Only tracked Python files in the exact pinned commit were inspected.",
            ],
        }

    def _repository_snapshot(self, task: dict[str, str], *, max_files: int) -> dict[str, Any]:
        commit = task["expected_commit"]
        raw_tree = _git(self.repository_path, "ls-tree", "-r", "-z", commit,
                        max_output=2 * 1024 * 1024)
        entries: list[tuple[str, str]] = []
        for record in raw_tree.split(b"\0"):
            if not record:
                continue
            try:
                metadata, raw_path = record.split(b"\t", 1)
                mode, object_type, object_id = metadata.decode("ascii").split(" ")
                path = raw_path.decode("utf-8")
            except (ValueError, UnicodeDecodeError) as exc:
                raise WorkerError("Git tree contains an unsupported entry") from exc
            if object_type != "blob":
                continue
            if mode not in {"100644", "100755"}:
                raise WorkerError("symlinks and special Git entries are not inspected")
            if not path or path.startswith("/") or ".." in Path(path).parts:
                raise WorkerError("unsafe path in Git tree")
            entries.append((path, object_id))
            if len(entries) > max_files:
                raise WorkerError("commit contains more files than this task permits")

        if entries:
            request = b"".join((object_id + "\n").encode("ascii") for _, object_id in entries)
            try:
                result = subprocess.run(
                    ["git", "-C", str(self.repository_path), "cat-file", "--batch"],
                    input=request, check=True, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, timeout=60,
                )
            except (OSError, subprocess.SubprocessError) as exc:
                raise WorkerError("could not read pinned Git blobs") from exc
            if len(result.stdout) > MAX_TOTAL_BYTES + len(entries) * 128:
                raise WorkerError("repository snapshot exceeds total byte limit")
            stream = memoryview(result.stdout)
        else:
            stream = memoryview(b"")
        extensions: Counter[str] = Counter()
        markers: Counter[str] = Counter()
        files = []
        total = 0
        offset = 0
        for path, object_id in entries:
            newline = result.stdout.find(b"\n", offset)
            if newline < 0:
                raise WorkerError("truncated git cat-file response")
            header = result.stdout[offset:newline].decode("ascii", "replace").split()
            if len(header) != 3 or header[0] != object_id or header[1] != "blob":
                raise WorkerError("git returned an unexpected blob identity")
            try:
                size = int(header[2])
            except ValueError as exc:
                raise WorkerError("git returned an invalid blob size") from exc
            if size < 0 or size > MAX_BLOB_BYTES or total + size > MAX_TOTAL_BYTES:
                raise WorkerError("repository snapshot exceeds blob or total byte limit")
            begin, end = newline + 1, newline + 1 + size
            if end >= len(result.stdout) or result.stdout[end:end + 1] != b"\n":
                raise WorkerError("truncated git blob data")
            blob = bytes(stream[begin:end])
            total += size
            suffix = Path(path).suffix.lower() or "[no-extension]"
            extensions[suffix] += 1
            text = blob.decode("utf-8", "ignore")
            for marker in ("TODO", "FIXME", "XXX"):
                markers[marker] += len(re.findall(rf"\b{marker}\b", text))
            files.append({
                "path": path, "bytes": size,
                "sha256": hashlib.sha256(blob).hexdigest(),
                "extension": suffix,
            })
            offset = end + 1
        if offset != len(result.stdout):
            raise WorkerError("unexpected trailing data from git cat-file")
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
