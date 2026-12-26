from dataclasses import replace
from hashlib import sha256

import pytest

from hv5.architecture.archive_replication import (
    QuarantinedReplica, ReplicaError, ReplicaPolicy, prepare_replicas, verify_replica,
)
from hv5.architecture.portable_memory import build_portable_archive


def archive():
    data = b"immutable evidence"
    return build_portable_archive({sha256(data).hexdigest(): data})


def policy(**changes):
    values = dict(source_id="A", authorized_targets=frozenset({"B", "C"}),
                  max_replicas=2, max_archive_bytes=100000)
    values.update(changes)
    return ReplicaPolicy(**values)


def test_quarantine_and_integrity():
    source = archive()
    replicas = prepare_replicas(source, policy(), ("B", "C"))
    assert [r.target_id for r in replicas] == ["B", "C"]
    assert all(r.state == "QUARANTINED" and verify_replica(r) for r in replicas)
    assert all(r.payload == source for r in replicas)
    assert not verify_replica(replace(replicas[0], payload=b"corrupt"))
    assert not verify_replica(replace(replicas[0], archive_digest="0" * 64))
    assert not verify_replica(replace(replicas[0], state="ACTIVE"))


@pytest.mark.parametrize("targets", [("D",), ("B", "B"), ("A",)])
def test_reject_unauthorized_or_duplicate(targets):
    with pytest.raises(ReplicaError):
        prepare_replicas(archive(), policy(), targets)


def test_limits_and_corrupt_source():
    with pytest.raises(ReplicaError):
        prepare_replicas(archive(), policy(max_replicas=1), ("B", "C"))
    with pytest.raises(ReplicaError):
        prepare_replicas(archive(), policy(max_archive_bytes=1), ("B",))
    with pytest.raises(ReplicaError):
        prepare_replicas(b"bad", policy(), ("B",))


def test_empty_target_list_is_noop():
    assert prepare_replicas(archive(), policy(), ()) == ()


def test_policy_is_immutable_and_bounded():
    with pytest.raises(ReplicaError):
        policy(max_replicas=0)
    with pytest.raises(ReplicaError):
        policy(authorized_targets=frozenset({"A"}))
    with pytest.raises(ReplicaError):
        policy(authorized_targets={"B"})
