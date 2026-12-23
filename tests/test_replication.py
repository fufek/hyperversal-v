import json

import pytest

from hv5.core.replication import create_replica, verify_replica


def test_replica_copies_source_and_verifies_hashes(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "module.py").write_text("VALUE = 42\n")
    (source / "README.md").write_text("# Lab\n")
    (source / ".env").write_text("SECRET=do-not-copy\n")
    (source / "private.pem").write_text("private-key")
    (source / ".git").mkdir()
    (source / ".git" / "config").write_text("private git state")
    destination = tmp_path / "replica"

    manifest = create_replica(source, destination, source_commit="abc123")
    assert manifest["file_count"] == 2
    assert (destination / "module.py").read_text() == "VALUE = 42\n"
    assert not (destination / ".env").exists()
    assert not (destination / "private.pem").exists()
    assert not (destination / ".git").exists()
    assert verify_replica(destination)["verified"] is True


def test_tampering_is_detected(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "data.json").write_text('{"x":1}')
    destination = tmp_path / "replica"
    create_replica(source, destination)
    (destination / "data.json").write_text('{"x":2}')
    result = verify_replica(destination)
    assert result["verified"] is False
    assert any("content mismatch" in error for error in result["errors"])


def test_replica_must_be_outside_source_tree(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    with pytest.raises(ValueError):
        create_replica(source, source / "replica")


def test_nonempty_destination_is_not_overwritten(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    destination = tmp_path / "replica"
    destination.mkdir()
    (destination / "keep.txt").write_text("keep")
    with pytest.raises(FileExistsError):
        create_replica(source, destination)
