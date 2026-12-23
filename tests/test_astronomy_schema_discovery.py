from types import SimpleNamespace

import pytest

from hv5.astronomy import schema_discovery as discovery


def test_discovery_joins_table_and_column_metadata(monkeypatch):
    calls = []

    def search(query, **kwargs):
        calls.append(query)
        if "TAP_SCHEMA.tables" in query:
            return {"provider": "https://tap.example/sync", "results": [
                {"schema_name": "public", "table_name": "observations",
                 "table_type": "table", "description": "Observation metadata"}
            ]}
        return {"results": [
            {"table_name": "observations", "column_name": "s_ra", "datatype": "double",
             "unit": "deg", "ucd": "pos.eq.ra", "description": "Right ascension"}
        ]}

    monkeypatch.setattr(discovery, "_adapter", lambda provider: SimpleNamespace(search=search))
    report = discovery.discover_provider_schema("heasarc")
    assert len(calls) == 2
    assert report["table_count"] == 1
    assert report["catalog"][0]["science_search_hints"]
    assert report["catalog"][0]["columns"][0]["unit"] == "deg"
    assert len(report["manifest_sha256"]) == 64


def test_discovery_isolates_provider_failures(monkeypatch):
    def adapter(provider):
        if provider == "irsa":
            raise RuntimeError("offline")
        return SimpleNamespace(search=lambda query, **kwargs: {"results": []})

    monkeypatch.setattr(discovery, "_adapter", adapter)
    report = discovery.discover_schemas(("heasarc", "irsa"))
    assert report["archives"]["heasarc"]["status"] == "success"
    assert report["archives"]["irsa"]["status"] == "error"


def test_invalid_provider_and_limits_are_rejected():
    with pytest.raises(ValueError):
        discovery.discover_schemas(("mast",))
    with pytest.raises(ValueError):
        discovery.discover_provider_schema("heasarc", max_records=0)
