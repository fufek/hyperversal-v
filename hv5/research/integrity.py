"""Dataset hashing and experiment input integrity checks."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any


def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    """Return SHA-256 of the exact file bytes."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_dataset(path: str | Path, expected_sha256: str) -> dict[str, Any]:
    """Compare a dataset's current bytes with a manifest hash."""
    file_path = Path(path)
    if not file_path.is_file():
        return {"valid": False, "exists": False, "actual_sha256": None,
                "expected_sha256": expected_sha256, "error": "Dataset file is missing."}
    actual = sha256_file(file_path)
    return {"valid": actual == expected_sha256, "exists": True,
            "actual_sha256": actual, "expected_sha256": expected_sha256,
            "error": None if actual == expected_sha256 else "Dataset SHA-256 mismatch."}
