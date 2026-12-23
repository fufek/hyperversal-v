# IRSA archive adapter

HYPERVERSAL sends synchronous ADQL queries to the official IRSA TAP service.

- Endpoint: https://irsa.ipac.caltech.edu/TAP/sync
- Documentation: https://irsa.ipac.caltech.edu/docs/program_interface/TAP.html
- Output: VOTable TABLEDATA rows serialized to JSON.
- Provenance: query, UTC retrieval time, record cap, and response SHA-256.

Usage:

    hv5-archive-irsa --adql "SELECT TOP 20 * FROM TAP_SCHEMA.tables" --max-records 20

Discover actual table and column names through TAP_SCHEMA. This connector searches archive metadata; it does not download observation files, access proprietary data, submit asynchronous jobs, calibrate measurements, or decode instrument formats. Binary VOTable responses are rejected explicitly.
