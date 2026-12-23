"""World Bank data ingestion with provenance and quality verification.

Only the World Bank's public API is enabled by default. Source identity and data
integrity checks do not prove that the reported measurements are true.
"""
from __future__ import annotations
import argparse, hashlib, json, math, re, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

API_ROOT = "https://api.worldbank.org/v2"
ALLOWED_HOST = "api.worldbank.org"
USER_AGENT = "HYPERVERSAL-V-data-auditor/1.0"
MAX_RESPONSE_BYTES = 50_000_000
ISO3 = re.compile(r"^[A-Z]{3}$")
INDICATOR = re.compile(r"^[A-Z0-9._-]{2,40}$")

class DataSourceError(RuntimeError):
    """Raised when a source cannot be fetched or its response is invalid."""

class _AllowlistedRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urlparse(newurl)
        if target.scheme != "https" or target.hostname != ALLOWED_HOST:
            raise DataSourceError("refusing redirect outside the HTTPS source allowlist")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def _get_json(url: str, timeout: float = 30.0) -> tuple[Any, bytes]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
        raise DataSourceError("refusing non-allowlisted data source URL")
    request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    try:
        with urllib.request.build_opener(_AllowlistedRedirectHandler()).open(request, timeout=timeout) as response:
            if response.status != 200:
                raise DataSourceError(f"source returned HTTP {response.status}")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except (urllib.error.URLError, TimeoutError) as exc:
        raise DataSourceError(f"source request failed: {exc}") from exc
    if len(raw) > MAX_RESPONSE_BYTES:
        raise DataSourceError("source response exceeds the 50 MB safety limit")
    try:
        return json.loads(raw.decode("utf-8")), raw
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DataSourceError("source did not return valid UTF-8 JSON") from exc

def list_world_bank_countries(timeout: float = 30.0) -> list[dict[str, str]]:
    payload, _ = _get_json(f"{API_ROOT}/country?format=json&per_page=400", timeout)
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
        raise DataSourceError("unexpected World Bank country catalog schema")
    countries = []
    for row in payload[1]:
        if not isinstance(row, dict):
            continue
        iso3 = row.get("id")
        if not isinstance(iso3, str) or not ISO3.fullmatch(iso3):
            continue
        region = row.get("region") if isinstance(row.get("region"), dict) else {}
        income = row.get("incomeLevel") if isinstance(row.get("incomeLevel"), dict) else {}
        countries.append({"iso3": iso3, "name": str(row.get("name") or ""),
            "region": str(region.get("value") or ""), "region_id": str(region.get("id") or ""),
            "income_level": str(income.get("value") or "")})
    return sorted(countries, key=lambda item: (item["region"], item["name"]))

def _select_countries(countries: str, region: str | None, timeout: float) -> tuple[str, list[str]]:
    catalog = list_world_bank_countries(timeout)
    if region:
        normalized = region.strip().casefold()
        matches = [item["iso3"] for item in catalog if item["region"].casefold() == normalized or item["region_id"].casefold() == normalized]
        if not matches:
            known = sorted({item["region"] for item in catalog if item["region"]})
            raise DataSourceError(f"unknown region {region!r}; available regions: {', '.join(known)}")
        matches.sort()
        return ";".join(matches), matches
    if countries.strip().casefold() == "all":
        return "all", ["all"]
    requested = [part.strip().upper() for part in countries.split(",") if part.strip()]
    if not requested or any(not ISO3.fullmatch(code) for code in requested):
        raise DataSourceError("countries must be 'all' or comma-separated ISO-3 codes")
    known_codes = {item["iso3"] for item in catalog}
    unknown = sorted(set(requested) - known_codes)
    if unknown:
        raise DataSourceError(f"unknown ISO-3 country/aggregate code(s): {', '.join(unknown)}")
    return ";".join(requested), requested

def fetch_world_bank(indicator: str, *, countries: str = "all", region: str | None = None,
                     start_year: int = 2000, end_year: int = 2025, timeout: float = 30.0) -> dict[str, Any]:
    if not INDICATOR.fullmatch(indicator):
        raise DataSourceError("invalid World Bank indicator identifier")
    if not (1800 <= start_year <= end_year <= datetime.now(timezone.utc).year + 1):
        raise DataSourceError("year range is invalid")
    selected, selected_codes = _select_countries(countries, region, timeout)
    encoded = urllib.parse.quote(selected, safe=";,")
    url = f"{API_ROOT}/country/{encoded}/indicator/{urllib.parse.quote(indicator, safe='')}"
    url += "?" + urllib.parse.urlencode({"format": "json", "per_page": 20000, "date": f"{start_year}:{end_year}"})
    payload, raw = _get_json(url, timeout)
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[0], dict) or not isinstance(payload[1], list):
        raise DataSourceError("unexpected World Bank indicator response schema")
    metadata, observations = payload[0], payload[1]
    records, seen, duplicate_keys = [], set(), []
    null_count = invalid_count = 0
    for row in observations:
        if not isinstance(row, dict):
            invalid_count += 1
            continue
        country = row.get("country") if isinstance(row.get("country"), dict) else {}
        code, year, value = row.get("countryiso3code"), row.get("date"), row.get("value")
        if not isinstance(code, str) or not ISO3.fullmatch(code) or not isinstance(year, str) or not re.fullmatch(r"\d{4}", year):
            invalid_count += 1
            continue
        key = (code, year)
        if key in seen:
            duplicate_keys.append(f"{code}:{year}")
        seen.add(key)
        if value is None:
            null_count += 1
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            invalid_count += 1
            continue
        records.append({"country_code": code, "country_name": str(country.get("value") or ""), "year": int(year), "value": value})
    records.sort(key=lambda item: (item["country_code"], item["year"]))
    checks = [
        {"name": "source_https_allowlist", "status": "passed", "detail": ALLOWED_HOST},
        {"name": "response_json_schema", "status": "passed", "detail": "World Bank API envelope and observations parsed"},
        {"name": "record_structure", "status": "passed" if invalid_count == 0 else "failed", "detail": f"{invalid_count} malformed/non-finite records"},
        {"name": "duplicate_country_year", "status": "passed" if not duplicate_keys else "warning", "detail": f"{len(duplicate_keys)} duplicate keys"},
        {"name": "missing_values", "status": "warning" if null_count else "passed", "detail": f"{null_count} null observations"},
        {"name": "source_attribution", "status": "passed", "detail": "source URL, indicator, retrieval time and response digest recorded"},
    ]
    report = {
        "schema_version": "1.0", "kind": "hv5-world-data-report",
        "source": {"provider": "World Bank", "host": ALLOWED_HOST, "url": url, "indicator": indicator,
            "indicator_name": indicator,
            "response_body": raw.decode("utf-8"),
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "response_sha256": hashlib.sha256(raw).hexdigest(),
            "api_pagination": {"page": metadata.get("page"), "pages": metadata.get("pages"), "total": metadata.get("total")}},
        "selection": {"countries_requested": countries, "region_requested": region,
            "resolved_country_codes": selected_codes, "start_year": start_year, "end_year": end_year},
        "quality": {"record_count": len(records), "null_value_count": null_count, "invalid_record_count": invalid_count,
            "duplicate_country_year_keys": duplicate_keys, "checks": checks, "source_identity_verified": True,
            "data_truth_independently_verified": False, "assessment": "source_and_integrity_checked_not_independently_truth_verified"},
        "records": records,
        "limitations": [
            "The source host and response integrity are recorded; this does not prove that source measurements are true.",
            "No independent second-source comparison is performed by this adapter.",
            "World Bank country and regional aggregates may appear in the all-country selection.",
            "Indicator definitions, revisions, coverage and missingness must be reviewed before scientific use."]}
    errors = verify_data_report(report, source_bytes=raw)
    if errors:
        raise DataSourceError("generated report failed self-verification: " + "; ".join(errors))
    return report

def verify_data_report(report: Any, source_bytes: bytes | None = None) -> list[str]:
    errors = []
    if not isinstance(report, dict):
        return ["report must be a JSON object"]
    if report.get("schema_version") != "1.0" or report.get("kind") != "hv5-world-data-report":
        errors.append("unsupported data report schema or kind")
    source = report.get("source")
    if not isinstance(source, dict):
        errors.append("source metadata must be an object")
    else:
        url = source.get("url")
        parsed = urllib.parse.urlparse(url) if isinstance(url, str) else None
        if parsed is None or parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
            errors.append("source URL is not on the HTTPS allowlist")
        if not isinstance(source.get("response_sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", source["response_sha256"]):
            errors.append("response_sha256 must be a SHA-256 hex digest")
        if source.get("provider") != "World Bank" or not isinstance(source.get("indicator"), str):
            errors.append("provider or indicator metadata is missing")
        if source_bytes is None:
            errors.append("original source response bytes are required to verify the response digest")
        elif isinstance(source.get("response_sha256"), str) and hashlib.sha256(source_bytes).hexdigest() != source["response_sha256"]:
            errors.append("source response SHA-256 does not match the archived source bytes")
    quality = report.get("quality")
    records = report.get("records")
    if not isinstance(quality, dict):
        errors.append("quality metadata must be an object")
    else:
        if quality.get("data_truth_independently_verified") is not False:
            errors.append("this adapter must not claim independent truth verification")
        if not isinstance(records, list) or quality.get("record_count") != len(records):
            errors.append("record_count does not match records array")
    if not isinstance(records, list):
        errors.append("records must be an array")
        return errors
    if source_bytes is not None:
        try:
            def reject_constant(token: str) -> None:
                raise ValueError(f"non-standard JSON constant: {token}")
            original = json.loads(source_bytes.decode("utf-8"), parse_constant=reject_constant)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            errors.append(f"archived source response is not strict JSON: {exc}")
            original = None
        if not isinstance(original, list) or len(original) < 2 or not isinstance(original[1], list):
            errors.append("archived source response has an unexpected World Bank schema")
        else:
            source_rows = []
            for item in original[1]:
                if not isinstance(item, dict):
                    continue
                code, date, value = item.get("countryiso3code"), item.get("date"), item.get("value")
                if isinstance(code, str) and ISO3.fullmatch(code) and isinstance(date, str) and re.fullmatch(r"\d{4}", date):
                    if value is None or (not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(float(value))):
                        source_rows.append((code, int(date), value))
            report_rows = [(row.get("country_code"), row.get("year"), row.get("value"))
                           for row in records if isinstance(row, dict)]
            source_rows.sort(key=lambda item: (str(item[0]), str(item[1])))
            report_rows.sort(key=lambda item: (str(item[0]), str(item[1])))
            if source_rows != report_rows:
                errors.append("reported observations do not match the archived source response")
    seen = set()
    for index, row in enumerate(records):
        if not isinstance(row, dict):
            errors.append(f"records[{index}] must be an object")
            continue
        code, year, value = row.get("country_code"), row.get("year"), row.get("value")
        if not isinstance(code, str) or not ISO3.fullmatch(code):
            errors.append(f"records[{index}] has invalid country_code")
        if isinstance(year, bool) or not isinstance(year, int) or not 1800 <= year <= 2200:
            errors.append(f"records[{index}] has invalid year")
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value))):
            errors.append(f"records[{index}] has invalid/non-finite value")
        if isinstance(code, str) and isinstance(year, int):
            key = (code, year)
            if key in seen:
                errors.append(f"duplicate country/year record: {code}/{year}")
            seen.add(key)
    return errors

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch and verify globally selectable public World Bank data.")
    sub = parser.add_subparsers(dest="command", required=True)
    country_parser = sub.add_parser("countries", help="list countries and regions")
    country_parser.add_argument("--region")
    fetch_parser = sub.add_parser("fetch", help="fetch a World Bank indicator")
    fetch_parser.add_argument("--indicator", required=True)
    fetch_parser.add_argument("--countries", default="all")
    fetch_parser.add_argument("--region")
    fetch_parser.add_argument("--from-year", type=int, default=2000)
    fetch_parser.add_argument("--to-year", type=int, default=datetime.now(timezone.utc).year)
    fetch_parser.add_argument("--output", required=True)
    verify_parser = sub.add_parser("verify", help="verify a saved data report")
    verify_parser.add_argument("report")
    args = parser.parse_args(argv)
    try:
        if args.command == "countries":
            catalog = list_world_bank_countries()
            if args.region:
                needle = args.region.casefold()
                catalog = [row for row in catalog if needle in row["region"].casefold() or needle == row["region_id"].casefold()]
            print(json.dumps(catalog, ensure_ascii=False, indent=2))
            return 0
        if args.command == "fetch":
            report = fetch_world_bank(args.indicator, countries=args.countries, region=args.region,
                start_year=args.from_year, end_year=args.to_year)
            destination = Path(args.output)
            destination.parent.mkdir(parents=True, exist_ok=True)
            source_body = report["source"].pop("response_body").encode("utf-8")
            source_path = destination.with_name(destination.name + ".source.json")
            with source_path.open("xb") as source_handle:
                source_handle.write(source_body)
            report["source"]["response_file"] = source_path.name
            with destination.open("x", encoding="utf-8") as handle:
                json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
                handle.write("\n")
            print(json.dumps({"written": str(destination), "records": report["quality"]["record_count"],
                "assessment": report["quality"]["assessment"]}, ensure_ascii=False))
            return 0
        report_path = Path(args.report)
        report = json.loads(report_path.read_text(encoding="utf-8"))
        source_name = report.get("source", {}).get("response_file") if isinstance(report.get("source"), dict) else None
        if not isinstance(source_name, str) or Path(source_name).name != source_name:
            source_bytes = None
        else:
            source_bytes = (report_path.parent / source_name).read_bytes()
        errors = verify_data_report(report, source_bytes=source_bytes)
        print(json.dumps({"verified": not errors, "errors": errors}, ensure_ascii=False, indent=2))
        return 0 if not errors else 2
    except (DataSourceError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"hv5-data: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
