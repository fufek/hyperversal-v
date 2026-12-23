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


## One-command Fish Shell runner

From the repository root, with Fish 3.4+ and Python 3.10+ installed:

    fish scripts/hv5-data.fish setup
    fish scripts/hv5-data.fish wizard

The interactive wizard prompts for:
1. all World Bank countries/aggregates, one World Bank region, or selected ISO-3 country codes;
2. the indicator code (default \`SP.POP.TOTL\`);
3. the start and end years;
4. the output report path.

It then downloads the observations and immediately verifies the report against its archived original source response. For automation, use:

    fish scripts/hv5-data.fish run --indicator NY.GDP.MKTP.CD --region "Europe & Central Asia" --from-year 2010 --to-year 2025 --output research/data/europe-gdp.json

The runner creates a local \`.venv\` and installs the repository in editable mode. It uses only Python's standard library for data retrieval and verification. Existing report/source files are not overwritten; choose a new output name for each run. Run \`fish scripts/hv5-data.fish help\` for all commands.
