# Global data ingestion and verification

## Purpose

The data adapter provides a reproducible way to select, retrieve, inspect, and archive public global data. The first implemented provider is the World Bank Open Data API. The provider registry is intentionally allowlisted; arbitrary URLs are not fetched.

## Commands

Install the project and run:

    python -m pip install -e .
    hv5-data countries
    hv5-data countries --region "Europe & Central Asia"
    hv5-data fetch --indicator SP.POP.TOTL --countries POL,DEU,JPN --from-year 2000 --to-year 2025 --output research/data/population-europe-asia.json
    hv5-data fetch --indicator NY.GDP.MKTP.CD --region "Latin America & Caribbean" --from-year 2010 --to-year 2025 --output research/data/latam-gdp.json
    hv5-data fetch --indicator SP.POP.TOTL --countries all --from-year 2020 --to-year 2025 --output research/data/world-population.json
    hv5-data verify research/data/population-europe-asia.json

The country selector accepts all or comma-separated ISO-3 codes. Region selection accepts the World Bank region name or region code and takes precedence over countries. Use hv5-data countries to inspect the available country and aggregate catalog.

## What is checked

- HTTPS host allowlist (api.worldbank.org); arbitrary URLs are rejected.
- JSON response structure and each observation's country code, year, and numeric value.
- Non-finite values, malformed records, duplicate country/year keys, and missing observations.
- Provenance: provider, exact request URL, indicator, retrieval timestamp, response SHA-256, API pagination metadata, selection, and year range.
- Saved report structure and consistency when hv5-data verify is run later.
- The exact source response is stored beside the report as REPORT_NAME.source.json; the verifier re-hashes those bytes and compares normalized observations with the report.
- Both the report and source-response file are created in exclusive mode; existing evidence is never silently overwritten. Keep the two files together when moving or archiving a report.

## Trust boundaries

A successful report means that the data came through the configured HTTPS source, its response digest and structure were recorded, and the supported quality checks passed. It does not mean that the measurements are objectively true, unbiased, current, or independently confirmed. This first adapter does not yet compare values with a second provider. Missing observations are retained as nulls and counted, not silently imputed.

World Bank aggregates may be returned when selecting all. Review indicator metadata, methodology, revisions, geographic coverage, and licensing/terms before using data in publications or high-stakes decisions.

## Next provider adapters

Additional providers should implement the same provenance envelope and quality contract, with explicit provider-specific allowlists and terms review. Candidate families include national statistics offices, UN Data, WHO, FAOSTAT, NOAA, and OpenStreetMap. They are not represented as implemented until their adapters and tests exist.
