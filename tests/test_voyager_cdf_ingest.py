import hashlib
import sys
import types
from dataclasses import dataclass

import pytest

from hv5.voyager.cdf_ingest import ingest_cdf


@dataclass
class FakeInfo:
    zVariables: list
    rVariables: list


@dataclass
class FakeVarInfo:
    Data_Type_Description: str
    Last_Rec: int


class FakeCDF:
    def __init__(self, path, validate=False):
        assert validate is True

    def cdf_info(self):
        return FakeInfo(["Epoch", "wave_power"], [])

    def globalattsget(self):
        return {"Logical_source": ["voyager1.pws"], "Data_version": ["2.0"]}

    def varget(self, name, **kwargs):
        if name == "Epoch":
            return [1, 2, 3][:kwargs.get("endrec", 2) + 1]
        return [[0.1, 0.2], [0.3, 0.4], [0.5, 0.6]][:kwargs.get("endrec", 2) + 1]

    def varattsget(self, name):
        return {"UNITS": "nT" if name == "wave_power" else "ns"}

    def varinq(self, name):
        return FakeVarInfo("CDF_TIME_TT2000" if name == "Epoch" else "CDF_FLOAT", 2)


def install_fake_cdflib(monkeypatch):
    monkeypatch.setitem(sys.modules, "cdflib", types.SimpleNamespace(CDF=FakeCDF))


def test_cdf_ingest_preserves_provenance_units_and_values(tmp_path, monkeypatch):
    install_fake_cdflib(monkeypatch)
    path = tmp_path / "sample.cdf"
    path.write_bytes(b"synthetic-cdf-fixture")
    result = ingest_cdf(
        path, source_url="https://pds.nasa.gov/example.cdf",
        retrieved_at="2026-12-23T12:00:00Z", license_note="PDS archive terms",
        dataset_id="voyager1.pws.wf/test", variables=["Epoch", "wave_power"],
    )
    assert result["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert result["global_attributes"]["Logical_source"] == ["voyager1.pws"]
    assert result["variables"]["wave_power"]["attributes"]["UNITS"] == "nT"
    assert result["variables"]["wave_power"]["values"][2] == [0.5, 0.6]
    assert result["variables"]["Epoch"]["inquiry"]["Data_Type_Description"] == "CDF_TIME_TT2000"


def test_cdf_ingest_explicit_record_limit_and_variable_selection(tmp_path, monkeypatch):
    install_fake_cdflib(monkeypatch)
    path = tmp_path / "sample.cdf"
    path.write_bytes(b"fixture")
    result = ingest_cdf(
        path, source_url="https://pds.nasa.gov/example.cdf",
        retrieved_at="2026-12-23T12:00:00Z", license_note="PDS terms",
        dataset_id="voyager-test", max_records=2, variables=["Epoch"],
    )
    assert result["selected_variables"] == ["Epoch"]
    assert result["variables"]["Epoch"]["values"] == [1, 2]
    assert result["variables"]["Epoch"]["truncated_to_max_records"] is True


def test_cdf_ingest_rejects_unknown_variable(tmp_path, monkeypatch):
    install_fake_cdflib(monkeypatch)
    path = tmp_path / "sample.cdf"
    path.write_bytes(b"fixture")
    with pytest.raises(ValueError, match="unknown CDF variable"):
        ingest_cdf(
            path, source_url="https://pds.nasa.gov/example.cdf",
            retrieved_at="now", license_note="terms", dataset_id="x",
            variables=["not_a_variable"],
        )


def test_cdf_ingest_requires_explicit_provenance(tmp_path):
    path = tmp_path / "sample.cdf"
    path.write_bytes(b"fixture")
    with pytest.raises(ValueError):
        ingest_cdf(
            path, source_url="file:///tmp/sample.cdf", retrieved_at="now",
            license_note="terms", dataset_id="x",
        )
