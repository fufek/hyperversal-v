import hashlib
import json
import sqlite3
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from hv5.grimoria_worker_runtime import GrimoriaWorkerRuntime, WorkerError


class FakeService:
    def __init__(self, task, database=None):
        self.task = task
        def connect():
            db = sqlite3.connect(database)
            db.row_factory = sqlite3.Row
            return db
        self.economy = SimpleNamespace(_connect=connect)
        self.submissions = []

    def assigned_tasks(self, *, token):
        assert token == "one-use-agent-token"
        return [self.task]

    def submit_for_review(self, **kwargs):
        self.submissions.append(kwargs)
        return SimpleNamespace(run_id=kwargs["ci_run_id"], html_url="https://github.com/example/run")


def git(path, *args):
    return subprocess.run(["git", "-C", str(path), *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode().strip()


def repository(tmp_path):
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "-b", "main")
    git(path, "config", "user.email", "worker@example.invalid")
    git(path, "config", "user.name", "Grimoria Worker Test")
    (path / "README.md").write_text("# Test repo\nTODO: document this.\n", encoding="utf-8")
    (path / "module.py").write_text("value = 7\n", encoding="utf-8")
    git(path, "add", "README.md", "module.py")
    git(path, "commit", "-m", "worker fixture")
    commit = git(path, "rev-parse", "HEAD")
    git(path, "remote", "add", "origin", "https://github.com/fufek/hyperversal-v.git")
    return path, commit


def task(commit, instructions='{"action":"repository_snapshot"}'):
    return {
        "task_id": "TASK-WORKER-01",
        "title": "Pinned repository snapshot",
        "instructions": instructions,
        "repository": "fufek/hyperversal-v",
        "expected_commit": commit,
    }


def runtime(tmp_path, task_data, service=None):
    repo, _ = repository(tmp_path)
    service = service or FakeService(task_data)
    worker = GrimoriaWorkerRuntime(
        agent_service=service, agent_token="one-use-agent-token",
        repository_path=repo, report_directory=tmp_path / "reports",
        allowed_repositories={"fufek/hyperversal-v"},
    )
    return worker, repo, service


def test_worker_creates_hash_only_report_for_exact_pinned_commit(tmp_path):
    repo, commit = repository(tmp_path)
    task_data = task(commit)
    service = FakeService(task_data)
    worker = GrimoriaWorkerRuntime(
        agent_service=service, agent_token="one-use-agent-token",
        repository_path=repo, report_directory=tmp_path / "reports",
        allowed_repositories={"fufek/hyperversal-v"},
    )
    result = worker.run_one(task_id=task_data["task_id"])
    report_path = Path(result["report_path"])
    raw = report_path.read_bytes()
    report = json.loads(raw)
    assert result["report_sha256"] == hashlib.sha256(raw).hexdigest()
    assert report["source"]["commit"] == commit
    assert report["summary"]["files_analyzed"] == 2
    assert report["summary"]["markers"]["TODO"] == 1
    assert "TODO: document this" not in raw.decode()
    assert result["status"] == "report_created_pending_ci_and_review"
    summary_path = Path(result["summary_path"])
    summary = summary_path.read_text(encoding="utf-8")
    assert result["summary_sha256"] == hashlib.sha256(summary.encode("utf-8")).hexdigest()
    assert "Ograniczenia" in summary


def test_worker_refuses_wrong_commit_and_dirty_tree(tmp_path):
    repo, commit = repository(tmp_path)
    task_data = task("0" * 40)
    service = FakeService(task_data)
    worker = GrimoriaWorkerRuntime(
        agent_service=service, agent_token="one-use-agent-token",
        repository_path=repo, report_directory=tmp_path / "reports",
        allowed_repositories={"fufek/hyperversal-v"},
    )
    with pytest.raises(WorkerError, match="exact commit"):
        worker.run_one()
    task_data["expected_commit"] = commit
    (repo / "README.md").write_text("modified\n", encoding="utf-8")
    with pytest.raises(WorkerError, match="working tree"):
        worker.run_one()


def test_worker_never_executes_arbitrary_task_instructions(tmp_path):
    repo, commit = repository(tmp_path)
    marker = tmp_path / "should-not-exist"
    spec = json.dumps({"action": "shell", "command": f"touch {marker}"})
    task_data = task(commit, spec)
    worker = GrimoriaWorkerRuntime(
        agent_service=FakeService(task_data), agent_token="one-use-agent-token",
        repository_path=repo, report_directory=tmp_path / "reports",
        allowed_repositories={"fufek/hyperversal-v"},
    )
    with pytest.raises(WorkerError, match="unsupported fields|unsupported worker action"):
        worker.run_one()
    assert not marker.exists()


def test_report_submission_binds_digest_to_exact_task_and_ci(tmp_path):
    repo, commit = repository(tmp_path)
    db_path = tmp_path / "economy.sqlite"
    with sqlite3.connect(db_path) as db:
        db.execute("""CREATE TABLE economy_task_expectations (
            task_id TEXT PRIMARY KEY, repository TEXT NOT NULL, expected_commit TEXT NOT NULL
        )""")
        db.execute("INSERT INTO economy_task_expectations VALUES(?,?,?)",
                   ("TASK-WORKER-01", "fufek/hyperversal-v", commit))
    task_data = task(commit)
    service = FakeService(task_data, db_path)
    worker = GrimoriaWorkerRuntime(
        agent_service=service, agent_token="one-use-agent-token",
        repository_path=repo, report_directory=tmp_path / "reports",
        allowed_repositories={"fufek/hyperversal-v"},
    )
    result = worker.run_one()
    submitted = worker.submit_report(
        task_id="TASK-WORKER-01", submission_id="SUB-WORKER-01",
        ci_run_id=12345, report_path=result["report_path"],
        submission_token="fresh-one-use-token",
    )
    assert submitted["status"] == "submitted_for_independent_review"
    assert service.submissions[0]["report_sha256"] == result["report_sha256"]
    assert service.submissions[0]["summary_sha256"] == result["summary_sha256"]


def test_report_submission_rejects_tampered_or_wrong_source_report(tmp_path):
    repo, commit = repository(tmp_path)
    db_path = tmp_path / "economy.sqlite"
    with sqlite3.connect(db_path) as db:
        db.execute("CREATE TABLE economy_task_expectations (task_id TEXT PRIMARY KEY, repository TEXT, expected_commit TEXT)")
        db.execute("INSERT INTO economy_task_expectations VALUES(?,?,?)",
                   ("TASK-WORKER-01", "fufek/hyperversal-v", commit))
    task_data = task(commit)
    service = FakeService(task_data, db_path)
    worker = GrimoriaWorkerRuntime(
        agent_service=service, agent_token="one-use-agent-token",
        repository_path=repo, report_directory=tmp_path / "reports",
        allowed_repositories={"fufek/hyperversal-v"},
    )
    result = worker.run_one()
    path = Path(result["report_path"])
    report = json.loads(path.read_text())
    report["source"]["commit"] = "f" * 40
    path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(WorkerError, match="does not match"):
        worker.submit_report(task_id="TASK-WORKER-01", submission_id="SUB-2",
            ci_run_id=123, report_path=path, submission_token="fresh")
    assert service.submissions == []


def test_python_static_review_reports_risky_patterns_without_executing_code(tmp_path):
    path = tmp_path / "static-repo"
    path.mkdir()
    git(path, "init", "-b", "main")
    git(path, "config", "user.email", "worker@example.invalid")
    git(path, "config", "user.name", "Grimoria Worker Test")
    source = (
        "import subprocess\n"
        "def inspect(value):\n"
        "    try:\n"
        "        eval(value)\n"
        "    except:\n"
        "        pass\n"
        "    subprocess.run('echo unsafe', shell=True)\n"
        "TOKEN = 'ghp_abcdefghijklmnopqrstuvwxyz1234567890'\n"
    )
    (path / "review.py").write_text(source, encoding="utf-8")
    git(path, "add", "review.py")
    git(path, "commit", "-m", "static review fixture")
    commit = git(path, "rev-parse", "HEAD")
    git(path, "remote", "add", "origin", "git@github.com:fufek/hyperversal-v.git")
    task_data = task(commit, '{"action":"python_static_review"}')
    worker = GrimoriaWorkerRuntime(
        agent_service=FakeService(task_data), agent_token="one-use-agent-token",
        repository_path=path, report_directory=tmp_path / "reports",
        allowed_repositories={"fufek/hyperversal-v"},
    )
    result = worker.run_one()
    report = json.loads(Path(result["report_path"]).read_text())
    rules = {finding["rule"] for finding in report["findings"]}
    assert {"dynamic_code_execution", "bare_except", "subprocess_shell_true",
            "credential_like_literal"}.issubset(rules)
    assert "ghp_abcdefghijklmnopqrstuvwxyz1234567890" not in Path(result["report_path"]).read_text()
    assert report["method"] == "python_ast_static_review_no_code_execution"


def test_markdown_report_escapes_untrusted_task_and_finding_text():
    report = {
        "task": {"task_id": "TASK-1", "title": "Title\n## Injected heading"},
        "source": {"repository": "fufek/hyperversal-v", "commit": "a" * 40},
        "method": "python_ast_static_review_no_code_execution",
        "summary": {"files_analyzed": 1},
        "findings": [{
            "severity": "review",
            "rule": "`\n## forged",
            "path": "src/a|b.py\n| injected row",
            "line": 7,
            "message": "message\n| forged | row |",
        }],
        "limitations": ["limitation\n- injected item"],
    }
    rendered = GrimoriaWorkerRuntime._render_markdown(report)
    assert "\n## Injected heading" not in rendered
    assert "\n## forged" not in rendered
    assert "&#124;" in rendered
    assert "&#96;" in rendered
    assert "injected row" in rendered
    assert "\n| forged | row |" not in rendered
    assert "\n- injected item" not in rendered
