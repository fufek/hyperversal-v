# HYPERVERSAL federated astronomy archive search

## Purpose

`hv5-archive-search` coordinates the independently maintained archive adapters
for HEASARC, IRSA, ESO, NASA MAST and NSF NOIRLab. It records each provider's
result or failure independently and creates a single provenance-bearing JSON
report.

## Examples

Search MAST observations within a 0.2-degree cone around an ICRS coordinate:

```bash
hv5-archive-search --provider mast --ra 10.6847 --dec 41.2690 \
  --radius 0.2 --output results/m31-mast.json
```

Search NOIRLab metadata for an object-name substring:

```bash
hv5-archive-search --provider noirlab --object M31 \
  --output results/m31-noirlab.json
```

Query TAP archives only after inspecting their published schema. Supply an
explicit query separately for each archive; the dispatcher never guesses table
or column names:

```bash
hv5-archive-search --provider heasarc --provider irsa \
  --adql 'heasarc=SELECT TOP 20 * FROM TAP_SCHEMA.tables' \
  --adql 'irsa=SELECT TOP 20 * FROM TAP_SCHEMA.tables' \
  --output results/tap-schema-discovery.json
```

The example is schema discovery, not a science-observation query. Review each
archive's TAP documentation and returned schema before constructing a
science query.

## Current query capabilities

| Archive | Supported through dispatcher | Important constraint |
|---|---|---|
| MAST | ICRS cone search | No product downloads |
| NOIRLab | Metadata substring search | Optional `noirlab` dependency |
| HEASARC | Explicit ADQL | Inspect TAP_SCHEMA; no guessed tables |
| IRSA | Explicit ADQL | Inspect TAP_SCHEMA; no guessed tables |
| ESO | Explicit ADQL | Inspect TAP_SCHEMA; no guessed tables |

Provider modules are loaded lazily. Until the corresponding adapter pull
requests are integrated into the foundation branch, a provider may be reported
as unavailable rather than silently omitted.

## Evidence and interpretation

Each successful provider response is retained under `archives`, including
the original provider report and raw result columns. The top-level `results`
array adds a small common-field view (`obs_id`, target, coordinates,
instrument, times, product type and access URL) while retaining the complete
raw row. Provider errors are isolated and included in the report.

The manifest SHA-256 detects changes to the serialized report content before
the digest field is added. It does **not** prove that an archive's records are
true, calibrated, complete, or scientifically comparable.

This is metadata federation, not a scientific data harmonization pipeline.
It does not download product files, decode FITS/CDF, calibrate measurements,
convert units, resolve object names to coordinates, or deduplicate observations
across archives. Similar-looking fields may have different semantics or units;
the raw metadata must be consulted before scientific use.

Live archive connectivity is not asserted by the unit tests. Network-dependent
smoke tests should be opt-in and must record endpoint, query, retrieval time,
response digest and any provider-side warnings.
