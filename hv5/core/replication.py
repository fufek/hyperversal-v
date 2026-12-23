"""Create a controlled, verifiable source snapshot of a HYPERVERSAL instance.

Replication copies eligible project files only. It never copies Git history,
credentials, runtime state, caches, or executes the replica.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

EXCLUDED_DIRS = {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", ".hyperversal", "node_modules", "dist", "build", "replicas",
}
EXCLUDED_NAMES = {
    ".env", ".env.local", ".env.production", "id_rsa", "id_ed25519",
    "credentials.json", "secrets.json", "owner-token.sha256",
}
EXCLUDED_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".kdbx"}
ALLOWED_SUFFIXES = {
    ".py", ".toml", ".md", ".json", ".yaml", ".yml", ".txt", ".rst",
    ".svg", ".sh", ".sql", ".csv", ".xml", ".ini", ".cfg",
}


def _excluded(relative: Path) -> bool:
    parts = set(relative.parts)
    name = relative.name.casefold()
    return bool(parts & EXCLUDED_DIRS) or name in EXCLUDED_NAMES or name.startswith(".env") or relative.suffix.casefold() in EXCLUDED_SUFFIXES


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_replica(source: str | Path, destination: str | Path, *, source_commit: str = "unknown") -> dict[str, Any]:
    source_root = Path(source).resolve(strict=True)
    destination_root = Path(destination).resolve()
    if not source_root.is_dir():
        raise ValueError("source must be a directory")
    if destination_root == source_root or source_root in destination_root.parents:
        raise ValueError("destination must be outside the source tree")
    if destination_root.exists() and any(destination_root.iterdir()):
        raise FileExistsError("destination must not exist or must be empty")

    destination_root.mkdir(parents=True, exist_ok=True)
    files: list[dict[str, Any]] = []
    for current, dirs, filenames in os.walk(source_root, followlinks=False):
        current_path = Path(current)
        relative_dir = current_path.relative_to(source_root)
        dirs[:] = sorted(
            name for name in dirs
            if not _excluded(relative_dir / name)
            and not (current_path / name).is_symlink()
        )
        for filename in sorted(filenames):
            src = current_path / filename
            relative = src.relative_to(source_root)
            if _excluded(relative) or src.is_symlink() or src.suffix.casefold() not in ALLOWED_SUFFIXES:
                continue
            target = destination_root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, target)
            files.append({
                "path": relative.as_posix(),
                "size_bytes": target.stat().st_size,
                "sha256": _sha256(target),
            })

    files.sort(key=lambda item: item["path"])
    manifest: dict[str, Any] = {
        "schema_version": "1.0",
        "kind": "hyperversal-replica-manifest",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_commit": source_commit,
        "source_label": source_root.name,
        "replication_mode": "source_snapshot_only",
        "file_count": len(files),
        "files": files,
        "excluded": [
            "Git history and .git metadata",
            "credentials, environment files, private keys and owner control state",
            "virtual environments, caches, build outputs and runtime state",
            "symbolic links and files outside the declared source tree",
        ],
        "execution_policy": "replica is inert; no code, workflow, service or process is started",
    }
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    manifest["manifest_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    manifest_path = destination_root / "HYPERVERSAL_REPLICA_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                             encoding="utf-8")
    return manifest


def verify_replica(destination: str | Path) -> dict[str, Any]:
    root = Path(destination).resolve(strict=True)
    manifest_path = root / "HYPERVERSAL_REPLICA_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    for item in manifest.get("files", []):
        path = (root / item["path"]).resolve()
        if root not in path.parents:
            errors.append(f"path escapes replica root: {item['path']}")
            continue
        if not path.is_file():
            errors.append(f"missing file: {item['path']}")
        elif path.stat().st_size != item["size_bytes"] or _sha256(path) != item["sha256"]:
            errors.append(f"content mismatch: {item['path']}")
    recorded = manifest.get("manifest_sha256")
    unsigned = {key: value for key, value in manifest.items() if key != "manifest_sha256"}
    canonical = json.dumps(unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    actual = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if recorded != actual:
        errors.append("manifest digest mismatch")
    return {"verified": not errors, "file_count": len(manifest.get("files", [])),
            "errors": errors, "manifest_sha256": recorded}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create or verify an inert HYPERVERSAL source replica")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create")
    create.add_argument("--source", default=".")
    create.add_argument("--destination", required=True)
    create.add_argument("--source-commit", default="unknown")
    verify = sub.add_parser("verify")
    verify.add_argument("destination")
    args = parser.parse_args(argv)
    if args.command == "create":
        report = create_replica(args.source, args.destination, source_commit=args.source_commit)
    else:
        report = verify_replica(args.destination)
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False))
    return 0 if args.command == "create" or report["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
