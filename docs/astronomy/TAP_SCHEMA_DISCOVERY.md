# TAP schema discovery for HYPERVERSAL

`hv5-archive-schema` inspects the standard `TAP_SCHEMA.tables` and
`TAP_SCHEMA.columns` metadata exposed by HEASARC, IRSA and ESO TAP services.

Example:

```bash
hv5-archive-schema --provider all --output results/archive-schemas.json
```

The operation records the exact metadata queries, returned table and column
metadata, units, UCDs, descriptions, per-archive errors and a SHA-256 manifest.

This is a discovery stage, not an autonomous science-query generator. It does
not guess observation tables, infer scientific equivalence, or execute science
queries. A reviewed query planner must inspect the discovered schema and
construct provider-specific ADQL only after checking column semantics, units,
UCDs and descriptions. Provider adapters must be present on the installed
branch; unavailable adapters are reported explicitly.

TAP_SCHEMA metadata can be incomplete or restricted. Table presence does not
prove coverage, data quality, calibration or scientific validity. No products
are downloaded or interpreted.
