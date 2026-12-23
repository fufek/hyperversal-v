import importlib
from types import SimpleNamespace

import pytest

from hv5.astronomy import unified_search as search


def test_normalization_preserves_raw_metadata():
    wrapped = search._normalise_row({
        "obs_id": "abc", "s_ra": 12.5, "s_dec": -3.0,
        "instrument_name": "CAM", "custom_column": "kept",
    })
    assert wrapped["normalized"] == {
        "obs_id": "abc", "ra": 12.5, "dec": -3.0, "instrument": "CAM"
    }
    assert wrapped["raw"]["custom_column"] == "kept"


def test_dispatch_isolates_provider_failures(monkeypatch):
    def fake_import(name, package=None):
        if name == ".mast":
            return SimpleNamespace(search_cone=lambda *a, **k: {
                "results": [{"obs_id": "m1", "s_ra": 1.0}]
            })
        if name == ".noirlab":
            raise RuntimeError("archive temporarily unavailable")
        raise AssertionError(name)

    monkeypatch.setattr(search.importlib, "import_module", fake_import)
    report = search.federated_search(
        providers=("mast", "noirlab"), ra=1.0, dec=2.0, object_name="M31"
    )
    assert report["archives"]["mast"]["status"] == "success"
    assert report["archives"]["noirlab"]["status"] == "error"
    assert report["record_count"] == 1
    assert report["results"][0]["normalized"]["ra"] == 1.0
    assert len(report["manifest_sha256"]) == 64


def test_provider_specific_capabilities_are_explicit():
    report = search.federated_search(providers=("mast", "heasarc"), object_name="M31")
    assert report["archives"]["mast"]["status"] == "not_queried"
    assert report["archives"]["heasarc"]["status"] == "not_queried"


def test_tap_query_is_forwarded_without_rewriting(monkeypatch):
    adql = "SELECT TOP 5 * FROM TAP_SCHEMA.tables"
    calls = []

    def fake_import(name, package=None):
        assert name == ".heasarc"
        return SimpleNamespace(search=lambda query, **kwargs: (
            calls.append((query, kwargs)) or {"results": []}
        ))

    monkeypatch.setattr(search.importlib, "import_module", fake_import)
    report = search.federated_search(
        providers=("heasarc",), tap_adql={"heasarc": adql}
    )
    assert calls == [(adql, {"max_records": 100, "timeout": 60})]
    assert report["archives"]["heasarc"]["status"] == "success"


@pytest.mark.parametrize("kwargs", [
    {"ra": 361, "dec": 0}, {"ra": 1, "dec": -91},
    {"ra": 1}, {"radius": 0}, {"limit": 10001}, {"timeout": 0},
])
def test_invalid_search_parameters_are_rejected(kwargs):
    with pytest.raises(ValueError):
        search.federated_search(providers=("mast",), **kwargs)
