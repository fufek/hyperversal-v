# ESO archive adapter

HYPERVERSAL sends synchronous ADQL queries to the official ESO TAP service.

- Endpoint: https://archive.eso.org/tap_obs/sync
- Documentation: https://www.eso.org/cms/eso-data/programmatic-access.html
- Output: VOTable TABLEDATA rows serialized to JSON.
- Provenance: query, UTC retrieval time, record cap, and response SHA-256.

Usage:

    hv5-archive-eso --adql "SELECT TOP 20 * FROM TAP_SCHEMA.tables" --max-records 20

Discover actual table and column names through TAP_SCHEMA. This connector searches archive metadata; it does not download observation files, access proprietary data, submit asynchronous jobs, calibrate measurements, or decode instrument formats. Binary VOTable responses are rejected explicitly.
