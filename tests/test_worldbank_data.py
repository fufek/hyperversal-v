import hashlib
import pytest
from hv5.data.worldbank import DataSourceError, _select_countries, fetch_world_bank, verify_data_report

SOURCE_BYTES = b'[{"page":1,"pages":1,"total":1},[{"countryiso3code":"POL","date":"2024","value":36600000,"country":{"value":"Poland"}}]]'

def check(report):
    return verify_data_report(report, source_bytes=SOURCE_BYTES)

def sample_report():
    return {"schema_version":"1.0","kind":"hv5-world-data-report",
      "source":{"provider":"World Bank","host":"api.worldbank.org",
        "url":"https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?format=json",
        "indicator":"SP.POP.TOTL","retrieved_at":"2026-12-23T00:00:00+00:00",
        "response_sha256":hashlib.sha256(SOURCE_BYTES).hexdigest(),"response_file":"sample.json.source.json"},
      "selection":{},"quality":{"record_count":1,"data_truth_independently_verified":False},
      "records":[{"country_code":"POL","year":2024,"value":36600000}],"limitations":[]}

def test_valid_report_passes():
    assert check(sample_report()) == []

def test_rejects_non_allowlisted_source():
    report=sample_report(); report["source"]["url"]="https://example.com/data"
    assert any("allowlist" in error for error in check(report))

def test_rejects_claim_of_truth_verification():
    report=sample_report(); report["quality"]["data_truth_independently_verified"]=True
    assert any("must not claim" in error for error in check(report))

def test_rejects_duplicate_country_year():
    report=sample_report(); report["records"].append(dict(report["records"][0])); report["quality"]["record_count"]=2
    assert any("duplicate" in error for error in check(report))

def test_rejects_non_finite_values():
    report=sample_report(); report["records"][0]["value"]=float("nan")
    assert any("non-finite" in error for error in check(report))

def test_rejects_wrong_record_count():
    report=sample_report(); report["quality"]["record_count"]=9
    assert any("record_count" in error for error in check(report))

def test_rejects_report_value_not_matching_archived_source():
    report=sample_report()
    report["records"][0]["value"]=1
    assert any("do not match" in error for error in check(report))

def test_rejects_mismatched_archived_source_bytes():
    assert any("does not match" in error for error in verify_data_report(sample_report(), source_bytes=b"tampered"))

def test_requires_archived_source_bytes():
    assert any("required" in error for error in verify_data_report(sample_report()))

def test_country_selection_rejects_bad_codes(monkeypatch):
    monkeypatch.setattr("hv5.data.worldbank.list_world_bank_countries", lambda timeout: [
      {"iso3":"POL","name":"Poland","region":"Europe & Central Asia","region_id":"ECS","income_level":""}])
    with pytest.raises(DataSourceError, match="unknown ISO-3"):
        _select_countries("ZZZ", None, 1)

def test_region_selection_returns_all_matching_countries(monkeypatch):
    monkeypatch.setattr("hv5.data.worldbank.list_world_bank_countries", lambda timeout: [
      {"iso3":"POL","name":"Poland","region":"Europe & Central Asia","region_id":"ECS","income_level":""},
      {"iso3":"DEU","name":"Germany","region":"Europe & Central Asia","region_id":"ECS","income_level":""},
      {"iso3":"JPN","name":"Japan","region":"East Asia & Pacific","region_id":"EAS","income_level":""}])
    _, selected = _select_countries("all", "ECS", 1)
    assert selected == ["DEU","POL"]

def test_fetch_rejects_bad_indicator():
    with pytest.raises(DataSourceError, match="indicator"):
        fetch_world_bank("bad indicator")
