# HV-MEM-001 — Civilizational archive

**Status:** Local prototype, draft PR. No production deployment.

## Goal

Preserve exact source bytes with explicit provenance, rights metadata, content-addressed integrity checks and append-only correction history. A source is never silently overwritten: a corrected transcription or later edition is a new record linked with `supersedes`.

## Record model

Each manifest records:
- title and credited creators;
- descriptive source reference (not fetched or authenticated by this module);
- capture timestamp;
- media type and language;
- rights statement;
- provenance notes;
- SHA-256 of exact source bytes and byte length;
- optional digest of the earlier record it supersedes.

The manifest and payload are stored separately in the existing local content-addressed evidence store. Retrieval verifies both digests and the payload size. An audit event must be appended successfully before an archive receipt is issued.

## Preservation principles

1. Preserve original bytes; do not normalize, rewrite, or silently replace them.
2. Keep corrections, translations, interpretations and later editions as separate linked records.
3. Record provenance and rights status; never infer public-domain status from age or availability.
4. Distinguish source evidence from commentary, interpretation and generated summaries.
5. Replicate archives across independently administered locations in a later distributed-storage stage; verify checksums after transfer.
6. Maintain exportable, documented formats and periodic restore tests.

## Important limits

- This slice is local-only; it does not fetch URLs, scan books, replicate across nodes, guarantee long-term storage, encrypt data, enforce access controls, or establish legal rights.
- SHA-256 verifies byte integrity relative to a digest, not authenticity, authorship, historical accuracy or truth.
- The audit log is hash-chained but local; an attacker able to rewrite the whole log can recompute it absent an externally anchored checkpoint.
- A failed audit append can leave unreferenced content-addressed blobs; no receipt is returned.
- No deletion, retention, privacy, copyright or takedown workflow is implemented. Production archives must define lawful retention, access restrictions, privacy review and rights-holder processes before ingesting sensitive or protected material.
- Source references are metadata only. The module does not access the network.
- A single local copy is not a resilient civilizational archive.

## Next slices

- HV-MEM-002: export/import bundles with signed manifests and verification.
- HV-MEM-003: independent replicas, repair and anti-entropy checks.
- HV-MEM-004: source comparison, provenance graphs and correction/supersession views.
- HV-MEM-005: privacy, access, retention and rights-aware governance.
