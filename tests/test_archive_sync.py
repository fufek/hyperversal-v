from dataclasses import replace
from hashlib import sha256

import pytest

from hv5.architecture.archive_sync import SyncError, plan_sync, apply_delta
from hv5.architecture.akashic_chronicle import ResearchRecord, encode_record
from hv5.architecture.portable_memory import build_portable_archive


def digest(data):
    return sha256(data).hexdigest()


def test_only_missing_objects_and_no_mutation():
    a, b = b"old", b"new"
    existing = {digest(a): a}
    source = build_portable_archive({digest(a): a, digest(b): b})
    delta = plan_sync(source, existing, max_objects=2, max_bytes=100)
    assert delta.missing == ((digest(b), b),)
    result = apply_delta(existing, delta)
    assert result == {digest(a): a, digest(b): b}
    assert existing == {digest(a): a}
    assert plan_sync(source, result, max_objects=0, max_bytes=0).missing == ()


def test_tampering_stale_state_and_limits():
    a, b = b"a", b"b"
    source = build_portable_archive({digest(a): a, digest(b): b})
    with pytest.raises(SyncError):
        plan_sync(source, (), max_objects=1, max_bytes=100)
    with pytest.raises(SyncError):
        plan_sync(source, (), max_objects=2, max_bytes=1)
    delta = plan_sync(source, (), max_objects=2, max_bytes=100)
    with pytest.raises(SyncError):
        apply_delta({}, replace(delta, missing=((digest(a), b),)))
    with pytest.raises(SyncError):
        apply_delta({digest(a): a}, delta)
    with pytest.raises(SyncError):
        apply_delta({digest(a): b}, delta)


def test_chronicle_is_content_addressed_and_syncable():
    record = ResearchRecord("Example", "Testable claim", "hypothesis",
                            ("doi:example",), ())
    d, payload = encode_record(record)
    assert encode_record(record) == (d, payload)
    source = build_portable_archive({d: payload})
    delta = plan_sync(source, (), max_objects=1, max_bytes=10000)
    assert apply_delta({}, delta) == {d: payload}
    with pytest.raises(ValueError):
        ResearchRecord("x", "claim", "observed", ("source",), ())
    with pytest.raises(ValueError):
        ResearchRecord("x", "claim", "hypothesis", (), ())
