"""Safe, non-overwriting experiment archive operations."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from hv5.io.graphml import validate_graphml
from hv5.research.integrity import verify_dataset
from hv5.research.manifest import create_manifest, read_manifest, write_manifest

_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")


def _safe_id(experiment_id: str) -> str:
    if not _ID_RE.fullmatch(experiment_id) or experiment_id in {".", ".."}:
        raise ValueError("Invalid experiment_id.")
    return experiment_id


def initialize_experiment(
    dataset: str | Path,
    algorithm: str,
    seed: int,
    archive_root: str | Path = "research/experiments",
    *,
    parameters: dict | None = None,
    experiment_id: str | None = None,
) -> Path:
    source = Path(dataset).resolve(strict=True)
    report = validate_graphml(source)
    if not report.valid:
        raise ValueError("Dataset failed GraphML validation: " + "; ".join(report.errors))
    manifest = create_manifest(source, algorithm, seed, parameters=parameters,
                               experiment_id=experiment_id)
    exp_id = _safe_id(manifest["experiment_id"])
    root = Path(archive_root).resolve()
    target = root / exp_id
    if target.exists():
        raise FileExistsError(target)
    target.mkdir(parents=True)
    try:
        for name in ("input", "results", "reports", "logs"):
            (target / name).mkdir()
        copied = target / "input" / source.name
        shutil.copy2(source, copied)
        manifest["dataset_path"] = f"input/{source.name}"
        write_manifest(manifest, target / "manifest.json")
        (target / "reports" / "summary.json").write_text(
            json.dumps({"experiment_id": exp_id, "status": "initialized",
                        "dataset": source.name, "validation": report.to_dict()},
                       indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except Exception:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return target


def verify_experiment(experiment_id: str, archive_root: str | Path = "research/experiments") -> dict:
    exp_id = _safe_id(experiment_id)
    root = Path(archive_root).resolve()
    target = root / exp_id
    manifest = read_manifest(target / "manifest.json")
    dataset = (target / manifest["dataset_path"]).resolve()
    if target not in dataset.parents:
        raise ValueError("Manifest dataset_path escapes the experiment archive.")
    integrity = verify_dataset(dataset, manifest["dataset_sha256"])
    graph = validate_graphml(dataset) if integrity["valid"] else None
    graph_report = graph.to_dict() if graph else None
    valid = integrity["valid"] and graph is not None and graph.valid
    return {"valid": valid, "experiment_id": exp_id, "integrity": integrity,
            "graph_validation": graph_report}


def list_experiments(archive_root: str | Path = "research/experiments") -> list[dict]:
    root = Path(archive_root)
    if not root.exists():
        return []
    items = []
    for manifest_path in sorted(root.glob("*/manifest.json")):
        try:
            manifest = read_manifest(manifest_path)
            items.append({"experiment_id": manifest["experiment_id"],
                          "algorithm": manifest["algorithm"],
                          "created_at": manifest["created_at"],
                          "status": manifest["execution"].get("status", "unknown")})
        except (OSError, ValueError, json.JSONDecodeError):
            items.append({"experiment_id": manifest_path.parent.name, "status": "invalid"})
    return items


def read_experiment_manifest(experiment_id: str, archive_root: str | Path = "research/experiments") -> dict:
    """Read an experiment manifest after validating its archive identifier."""
    exp_id = _safe_id(experiment_id)
    root = Path(archive_root).resolve()
    target = (root / exp_id).resolve()
    if target.parent != root:
        raise ValueError("Experiment directory escapes the archive root.")
    return read_manifest(target / "manifest.json")
