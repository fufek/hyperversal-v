import hashlib
import json
import pytest

from hv5.architecture.research_intake import IntakePolicy, collect, ingest_json, stage


def test_intake_deduplicates_and_stages():
    p = IntakePolicy(("example.org",))
    raw = json.dumps([{"title":"Paper","claim":"Candidate finding","sources":["https://example.org/paper"]}]*2).encode()
    records = ingest_json("https://example.org/feed", raw, p)
    assert len(records) == 1
    result = stage({}, records)
    digest, payload = records[0]
    assert hashlib.sha256(payload).hexdigest() == digest
    assert json.loads(payload)["status"] == "hypothesis"
    assert stage(result, records) == result


@pytest.mark.parametrize("url", ["http://example.org/feed", "https://evil.org/feed", "https://example.org@evil.org/feed", "https://example.org:8443/feed"])
def test_rejects_unauthorized_url(url):
    with pytest.raises(ValueError):
        collect(url, IntakePolicy(("example.org",)), lambda *_: b"[]")


def test_limits_and_corruption():
    p = IntakePolicy(("example.org",), max_response_bytes=3, max_records=1)
    with pytest.raises(ValueError):
        ingest_json("https://example.org", b"1234", p)
    with pytest.raises(ValueError):
        stage({"0"*64:b"bad"}, ())
