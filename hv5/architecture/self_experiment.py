"""HV-RESEARCH-005: evidence-gated experiment and build loop.

The host supplies isolated experiment and build callbacks. This module never
executes generated source, modifies the live checkout, or deploys artifacts.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


class ExperimentError(RuntimeError):
    pass


@dataclass(frozen=True)
class ExperimentPlan:
    experiment_id: str
    hypothesis: str
    metric: str
    direction: str = "maximize"
    min_improvement: float = 0.0
    max_artifact_bytes: int = 5_000_000

    def __post_init__(self):
        if not self.experiment_id or len(self.experiment_id) > 120:
            raise ValueError("invalid experiment_id")
        if not self.hypothesis.strip() or len(self.hypothesis) > 4000:
            raise ValueError("invalid hypothesis")
        if not self.metric or len(self.metric) > 120:
            raise ValueError("invalid metric")
        if self.direction not in {"maximize", "minimize"}:
            raise ValueError("direction must be maximize or minimize")
        if isinstance(self.min_improvement, bool) or self.min_improvement < 0:
            raise ValueError("min_improvement must be non-negative")
        if not 1 <= self.max_artifact_bytes <= 50_000_000:
            raise ValueError("invalid artifact limit")


@dataclass(frozen=True)
class ExperimentReport:
    experiment_id: str
    status: str
    baseline: float
    candidate: float
    improvement: float
    artifact_sha256: str | None
    artifact_bytes: int
    report_sha256: str


class ExperimentEngine:
    """Runs one host-isolated experiment and stages a build only on evidence."""

    def __init__(self, database: str | Path):
        self.database = Path(database)
        if self.database.is_symlink() or not self.database.parent.is_dir():
            raise ExperimentError("database must be a regular path in an existing directory")
        with sqlite3.connect(self.database) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("""CREATE TABLE IF NOT EXISTS experiment_runs (
                experiment_id TEXT PRIMARY KEY, status TEXT NOT NULL,
                report BLOB NOT NULL, report_sha256 TEXT NOT NULL,
                artifact BLOB, created_at INTEGER NOT NULL
            )""")
        self.database.chmod(0o600)

    def run_once(
        self,
        plan: ExperimentPlan,
        experiment: Callable[[ExperimentPlan], dict],
        build: Callable[[ExperimentPlan, dict], bytes],
        *,
        now: int | None = None,
    ) -> ExperimentReport:
        if not callable(experiment) or not callable(build):
            raise ExperimentError("host experiment and build callbacks are required")
        created = int(time.time()) if now is None else now
        if isinstance(created, bool) or not isinstance(created, int) or created < 0:
            raise ExperimentError("invalid timestamp")
        with sqlite3.connect(self.database) as db:
            if db.execute("SELECT 1 FROM experiment_runs WHERE experiment_id=?",
                          (plan.experiment_id,)).fetchone():
                raise ExperimentError("experiment_id already recorded")

        # Callback contract: run in a disposable sandbox with CPU, memory,
        # filesystem, process and wall-clock limits; never pass production secrets.
        try:
            result = experiment(plan)
            if not isinstance(result, dict):
                raise ExperimentError("experiment must return a result object")
            baseline = result["baseline"][plan.metric]
            candidate = result["candidate"][plan.metric]
            for value in (baseline, candidate):
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ExperimentError("metric values must be numeric")
                if not float("-inf") < value < float("inf"):
                    raise ExperimentError("metric values must be finite")
            improvement = (candidate - baseline if plan.direction == "maximize"
                           else baseline - candidate)
            passed = improvement >= plan.min_improvement
            artifact = None
            if passed:
                artifact = build(plan, result)
                if not isinstance(artifact, bytes):
                    raise ExperimentError("builder must return bytes")
                if not artifact or len(artifact) > plan.max_artifact_bytes:
                    raise ExperimentError("build artifact is empty or exceeds size limit")
            status = "build_staged" if passed else "experiment_failed"
        except ExperimentError:
            raise
        except Exception as exc:
            raise ExperimentError("experiment or build callback failed") from exc

        artifact_hash = hashlib.sha256(artifact).hexdigest() if artifact is not None else None
        payload = {
            "schema": "hv-experiment-report/v1",
            "experiment_id": plan.experiment_id,
            "hypothesis": plan.hypothesis,
            "metric": plan.metric,
            "direction": plan.direction,
            "baseline": float(baseline),
            "candidate": float(candidate),
            "improvement": float(improvement),
            "minimum_improvement": float(plan.min_improvement),
            "status": status,
            "artifact_sha256": artifact_hash,
            "artifact_bytes": len(artifact) if artifact is not None else 0,
            "created_at": created,
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("utf-8")
        report_hash = hashlib.sha256(encoded).hexdigest()
        try:
            with sqlite3.connect(self.database) as db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("INSERT INTO experiment_runs VALUES(?,?,?,?,?,?)",
                           (plan.experiment_id, status, encoded, report_hash, artifact, created))
        except sqlite3.IntegrityError as exc:
            raise ExperimentError("experiment_id already recorded") from exc
        return ExperimentReport(plan.experiment_id, status, float(baseline),
                                float(candidate), float(improvement), artifact_hash,
                                len(artifact) if artifact is not None else 0, report_hash)

    def verify_report(self, experiment_id: str) -> bool:
        with sqlite3.connect(self.database) as db:
            row = db.execute("SELECT report,report_sha256,artifact FROM experiment_runs "
                             "WHERE experiment_id=?", (experiment_id,)).fetchone()
        if row is None:
            return False
        report, expected, artifact = row
        if hashlib.sha256(report).hexdigest() != expected:
            return False
        data = json.loads(report)
        if data["artifact_sha256"] is None:
            return artifact is None
        return (artifact is not None and
                hashlib.sha256(artifact).hexdigest() == data["artifact_sha256"])

    def staged_artifact(self, experiment_id: str) -> bytes | None:
        """Retrieve a verified staged artifact; never applies it to a live system."""
        if not self.verify_report(experiment_id):
            raise ExperimentError("experiment evidence or artifact failed verification")
        with sqlite3.connect(self.database) as db:
            row = db.execute("SELECT artifact FROM experiment_runs WHERE experiment_id=?",
                             (experiment_id,)).fetchone()
        return row[0]
