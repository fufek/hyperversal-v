"""Versioned, deterministic experiment manifest handling."""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from hv5 import __version__
from hv5.io.graphml import validate_graphml
from hv5.research.integrity import sha256_file

SCHEMA_VERSION = "1.0"
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")


def validate_manifest(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["Manifest must be a JSON object."]
    required = ("schema_version", "experiment_id", "created_at", "project_version",
                "algorithm", "dataset_path", "dataset_sha256", "parameters",
                "random_seed", "environment", "execution", "results", "provenance")
    for key in required:
        if key not in data:
            errors.append(f"Missing required field: {key}")
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"Unsupported schema_version: {data.get('schema_version')!r}")
    if "experiment_id" in data and (
        not isinstance(data["experiment_id"], str) or not _ID_RE.fullmatch(data["experiment_id"])
    ):
        errors.append("experiment_id must contain 1-100 safe filename characters.")
    if "dataset_sha256" in data and (
        not isinstance(data["dataset_sha256"], str)
        or not re.fullmatch(r"[0-9a-f]{64}", data["dataset_sha256"])
    ):
        errors.append("dataset_sha256 must be a lowercase 64-character SHA-256 hex digest.")
    for key in ("parameters", "environment", "execution", "results", "provenance"):
        if key in data and not isinstance(data[key], dict):
            errors.append(f"{key} must be a JSON object.")
    return errors


def create_manifest(
    dataset: str | Path,
    algorithm: str,
    seed: int,
    *,
    parameters: dict[str, Any] | None = None,
    results: dict[str, Any] | None = None,
    experiment_id: str | None = None,
    algorithm_version: str | None = None,
    provenance: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a manifest describing an input dataset and planned/completed run."""
    path = Path(dataset).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    graph = validate_graphml(path)
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "experiment_id": experiment_id or f"exp-{uuid.uuid4().hex[:12]}",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "project_version": __version__,
        "algorithm": algorithm,
        "algorithm_version": algorithm_version,
        "dataset_path": path.name,
        "dataset_sha256": sha256_file(path),
        "dataset_node_count": graph.node_count if graph.valid else None,
        "dataset_edge_count": graph.edge_count if graph.valid else None,
        "parameters": parameters or {},
        "random_seed": int(seed),
        "environment": {},
        "execution": {"status": "initialized"},
        "results": results or {},
        "provenance": provenance or {"dataset_validation": graph.to_dict()},
    }
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("; ".join(errors))
    return manifest


def write_manifest(manifest: dict[str, Any], destination: str | Path, *, overwrite: bool = False) -> Path:
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("; ".join(errors))
    path = Path(destination)
    if path.exists() and not overwrite:
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(manifest, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    path.write_text(payload, encoding="utf-8")
    return path


def read_manifest(source: str | Path) -> dict[str, Any]:
    data = json.loads(Path(source).read_text(encoding="utf-8"))
    errors = validate_manifest(data)
    if errors:
        raise ValueError("; ".join(errors))
    return data
