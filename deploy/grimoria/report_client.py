"""Minimal Grimoria report bundle verifier; standard library only."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sqlite3

SCHEMA = "grimoria.report.v1"
MAX_FILE = 16 * 1024 * 1024
MAX_MANIFEST = 64 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(bundle, expected_repo):
    root = Path(bundle)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("unsafe bundle")
    manifest_path = root / "manifest.json"
    if manifest_path.is_symlink() or manifest_path.stat().st_size > MAX_MANIFEST:
        raise ValueError("unsafe manifest")
    raw = manifest_path.read_bytes()
    m = json.loads(raw)
    if m["schema"] != SCHEMA or m["repository"] != expected_repo:
        raise ValueError("unexpected schema or repository")
    if not isinstance(m["run_id"], int) or m["run_id"] < 1:
        raise ValueError("invalid run ID")
    if not isinstance(m["workflow_id"], int) or m["workflow_id"] < 1:
        raise ValueError("invalid workflow ID")
    sha = m["commit_sha"]
    # Git repositories may use either SHA-1 (40 hex) or SHA-256 (64 hex).
    if not isinstance(sha, str) or len(sha) not in (40, 64) or any(
        c not in "0123456789abcdef" for c in sha
    ):
        raise ValueError("invalid commit SHA")
    if m["conclusion"] != "success":
        raise ValueError("unsuccessful workflow")
    files = m["files"]
    if not isinstance(files, dict) or not files or len(files) > 100 or "manifest.json" in files:
        raise ValueError("empty file list")
    if set(p.name for p in root.iterdir()) != {"manifest.json", *files}:
        raise ValueError("unexpected or missing files")
    checked = {}
    for name, expected in files.items():
        p = PurePosixPath(name)
        if p.name != name or name in (".", "..") or "\\" in name:
            raise ValueError("unsafe file name")
        if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
            raise ValueError("invalid checksum")
        path = root / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_FILE:
            raise ValueError("unsafe file")
        data = path.read_bytes()
        if digest(data) != expected:
            raise ValueError("checksum mismatch")
        checked[name] = data
    return m, digest(raw), checked


def record(db, m, manifest_hash):
    with sqlite3.connect(db) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS receipts (
            repository TEXT NOT NULL, run_id INTEGER NOT NULL,
            workflow_id INTEGER NOT NULL, commit_sha TEXT NOT NULL,
            manifest_hash TEXT NOT NULL, review_status TEXT NOT NULL DEFAULT 'pending',
            imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(repository, run_id))""")
        old = con.execute("SELECT manifest_hash FROM receipts WHERE repository=? AND run_id=?",
                          (m["repository"], m["run_id"])).fetchone()
        if old:
            if old[0] != manifest_hash:
                raise ValueError("conflicting receipt")
            return False
        con.execute("INSERT INTO receipts(repository,run_id,workflow_id,commit_sha,manifest_hash) VALUES(?,?,?,?,?)",
                    (m["repository"], m["run_id"], m["workflow_id"], m["commit_sha"], manifest_hash))
        return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle")
    parser.add_argument("--repository", required=True)
    parser.add_argument("--database", required=True)
    args = parser.parse_args()
    m, h, files = verify(args.bundle, args.repository)
    fresh = record(args.database, m, h)
    print(json.dumps({"repository": m["repository"], "run_id": m["run_id"],
                      "commit_sha": m["commit_sha"], "files": sorted(files),
                      "new_receipt": fresh, "review_status": "pending"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
