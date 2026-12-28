#!/usr/bin/env python3
"""Download and inventory one Faithful Transcriptions archive from Zenodo.

Uses only the Python standard library. The archive is verified but never
extracted. A JSON manifest records the remote provenance and local hashes.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

DEFAULT_RECORD_ID = "5582483"
DEFAULT_FILENAME = "SBB_PK_Hdschr25.zip"
USER_AGENT = "Grimoria-research-inventory/1.0"
CHUNK_SIZE = 1024 * 1024


def request_json(url: str) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read()
    value = json.loads(payload.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Zenodo API returned a non-object JSON response")
    return value


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_checksum(value: str | None) -> tuple[str | None, str | None]:
    if not value:
        return None, None
    if ":" not in value:
        raise ValueError(f"Unrecognized Zenodo checksum format: {value!r}")
    algorithm, expected = value.split(":", 1)
    algorithm = algorithm.lower()
    if algorithm not in {"md5", "sha256"}:
        raise ValueError(f"Unsupported Zenodo checksum algorithm: {algorithm}")
    if not re.fullmatch(r"[0-9a-fA-F]+", expected):
        raise ValueError("Zenodo checksum contains invalid characters")
    return algorithm, expected.lower()


def download(url: str, destination: Path, expected_size: int | None,
             checksum_algorithm: str | None, expected_checksum: str | None
             ) -> tuple[int, str, str | None]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        prefix=destination.name + ".", suffix=".part", dir=destination.parent
    )
    temporary = Path(temporary_name)
    sha256 = hashlib.sha256()
    md5 = hashlib.md5(usedforsecurity=False)
    size = 0

    try:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=90) as response, os.fdopen(fd, "wb") as out:
            while True:
                chunk = response.read(CHUNK_SIZE)
                if not chunk:
                    break
                out.write(chunk)
                size += len(chunk)
                sha256.update(chunk)
                md5.update(chunk)
            out.flush()
            os.fsync(out.fileno())

        if expected_size is not None and size != expected_size:
            raise ValueError(
                f"Size mismatch: downloaded {size}, Zenodo reports {expected_size}"
            )

        actual_by_algorithm = {
            "sha256": sha256.hexdigest(),
            "md5": md5.hexdigest(),
        }
        actual_expected = (
            actual_by_algorithm[checksum_algorithm]
            if checksum_algorithm else None
        )
        if expected_checksum and actual_expected != expected_checksum:
            raise ValueError(
                f"{checksum_algorithm} mismatch: expected {expected_checksum}, "
                f"got {actual_expected}"
            )

        os.replace(temporary, destination)
        return size, actual_by_algorithm["sha256"], actual_expected
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        temporary.unlink(missing_ok=True)
        raise


def inspect_zip(path: Path) -> dict[str, Any]:
    if not zipfile.is_zipfile(path):
        raise ValueError("Downloaded file is not a valid ZIP archive")

    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(f"ZIP CRC check failed for member: {bad_member}")

        names = [item.filename for item in members]
        unsafe_names = [
            name for name in names
            if name.startswith(("/", "\\"))
            or re.match(r"^[A-Za-z]:", name)
            or ".." in Path(name.replace("\\", "/")).parts
        ]
        return {
            "zip_crc_test": "passed",
            "member_count": len(members),
            "members": [
                {
                    "path": item.filename,
                    "uncompressed_size": item.file_size,
                    "compressed_size": item.compress_size,
                    "is_directory": item.is_dir(),
                }
                for item in members
            ],
            "contains_suspicious_paths": bool(unsafe_names),
            "suspicious_paths": unsafe_names,
            "extracted": False,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record-id", default=DEFAULT_RECORD_ID)
    parser.add_argument("--filename", default=DEFAULT_FILENAME)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path.home() / "faithful_transcriptions",
    )
    args = parser.parse_args()

    if "/" in args.filename or "\\" in args.filename or args.filename in {"", ".", ".."}:
        parser.error("--filename must be a plain filename, not a path")

    record_url = f"https://zenodo.org/api/records/{args.record_id}"
    print(f"Reading Zenodo record: {record_url}")
    record = request_json(record_url)

    files = record.get("files")
    if not isinstance(files, list):
        raise ValueError("Zenodo record has no usable files list")

    entry = next(
        (item for item in files
         if isinstance(item, dict) and item.get("key") == args.filename),
        None,
    )
    if entry is None:
        available = [
            item.get("key") for item in files
            if isinstance(item, dict) and item.get("key")
        ]
        raise ValueError(
            f"{args.filename!r} not found in record. Available files: {available}"
        )

    links = entry.get("links") or {}
    download_url = links.get("self") or links.get("download")
    if not isinstance(download_url, str) or not download_url.startswith("https://"):
        raise ValueError("Zenodo did not provide a valid HTTPS download URL")

    expected_size = entry.get("size")
    if not isinstance(expected_size, int) or expected_size < 0:
        expected_size = None

    checksum_algorithm, expected_checksum = parse_checksum(entry.get("checksum"))
    output_dir = args.output_dir.expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / args.filename

    print(f"Downloading: {args.filename}")
    size, sha256, actual_expected = download(
        download_url, destination, expected_size,
        checksum_algorithm, expected_checksum
    )
    archive_report = inspect_zip(destination)

    metadata = record.get("metadata") or {}
    license_info = metadata.get("license")
    retrieved_at = dt.datetime.now(dt.timezone.utc).isoformat()

    manifest = {
        "inventory_protocol": "grimoria-artifact-inventory-v1",
        "retrieved_at_utc": retrieved_at,
        "source": {
            "repository": "Zenodo",
            "record_id": args.record_id,
            "record_url": f"https://zenodo.org/records/{args.record_id}",
            "api_url": record_url,
            "record_doi": metadata.get("doi"),
            "record_version": metadata.get("version"),
            "download_url": download_url,
        },
        "artifact": {
            "filename": args.filename,
            "local_path": str(destination),
            "size_bytes": size,
            "zenodo_size_bytes": expected_size,
            "sha256": sha256,
            "zenodo_checksum_algorithm": checksum_algorithm,
            "zenodo_checksum_expected": expected_checksum,
            "zenodo_checksum_actual": actual_expected,
            "zenodo_checksum_match": (
                actual_expected == expected_checksum
                if expected_checksum else None
            ),
        },
        "record_level_license": license_info,
        "license_scope_warning": (
            "This is the license metadata attached to the Zenodo record. "
            "It must not be assumed to license separately hosted manuscript "
            "images or IIIF resources; inspect rights at each image provider."
        ),
        "archive_inspection": archive_report,
    }

    manifest_path = output_dir / f"{args.filename}.inventory.json"
    temporary_manifest = manifest_path.with_suffix(manifest_path.suffix + ".tmp")
    temporary_manifest.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    with temporary_manifest.open("rb") as stream:
        os.fsync(stream.fileno())
    os.replace(temporary_manifest, manifest_path)

    print("\nInventory result")
    print(f"File: {destination}")
    print(f"Size: {size} bytes")
    print(f"SHA-256: {sha256}")
    if expected_checksum:
        print(
            f"Zenodo {checksum_algorithm}: {actual_expected} "
            f"({'MATCH' if actual_expected == expected_checksum else 'MISMATCH'})"
        )
    print(f"ZIP CRC: {archive_report['zip_crc_test']}")
    print(f"Members: {archive_report['member_count']}")
    print(f"Manifest: {manifest_path}")
    print("Archive was inspected but not extracted.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (urllib.error.URLError, TimeoutError, OSError, ValueError,
            json.JSONDecodeError, zipfile.BadZipFile) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
