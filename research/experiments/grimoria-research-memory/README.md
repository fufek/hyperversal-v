# Grimoria: durable research memory

## Goal

Establish a durable, auditable foundation before building automated symbol
recognition. The first implementation stores source records, immutable
content-addressed assets, transformation lineage, and append-only research
events. It records what is known, unknown, corrected, and superseded without
rewriting historical observations.

## Scope of this experiment

- SQLite metadata ledger with a versioned schema.
- SHA-256-addressed binary object store under `objects/sha256/`.
- Source records with institutional identity, locator, access date, and rights.
- Asset records with manuscript shelfmark, exact folio side, retrieval time,
  media type, dimensions, rights, verification state, and digest.
- Transformation records linking derived assets to their inputs and recording
  operation, parameters, software, and timestamp.
- Append-only research events for observations, hypotheses, reviews, and
  corrections. Corrections point to earlier events instead of replacing them.
- Deterministic metadata manifest export and blob integrity verification.

## Epistemic rules

1. A successful download is not proof of manuscript identity or visual inspection.
2. `registered`, `identity_unverified`, `metadata_verified`, and
   `pixels_inspected` are distinct states.
3. Unknown folio side, date, rights, or dimensions must remain explicitly
   unknown; do not infer missing metadata.
4. Similarity observations do not automatically create transmission hypotheses.
5. Corrections append a new event and may reference the superseded event.
6. Asset bytes are immutable and addressed by SHA-256. Crops, normalized images,
   OCR, and other derivatives must be separately registered and linked through
   transformation records.
7. This store preserves evidence and history; it does not certify historical
   truth or provide autonomous learning.

## Pilot collection

The first real-world collection should include:

- British Library, Harley MS 2407, f.16v: previously downloaded and visually
  inspected; original source digest is documented in the transmission study.
- Ashmole, *Theatrum chemicum britannicum* (1652), p.350: page image and PDF
  provenance are documented in the transmission study.
- British Library, Sloane MS 1171, f.120r: source/request record only until the
  actual recto image is obtained and verified. Do not substitute f.120v.

The existing transmission experiment remains the authoritative source for
historical claims and image-inspection status. This memory experiment does not
reclassify or silently import unverified material.

## Storage layout

```text
research-memory/
  grimoria-memory.sqlite3
  objects/
    sha256/
      ab/
        ab...       # immutable binary content
```

The SQLite database is the metadata ledger. Binary assets are stored by digest.
A metadata manifest can be exported for review or backup. Backups must include
both the database and object store; a manifest alone does not contain images.

## Validation

Run:

```bash
python -m pytest tests/test_grimoria_memory.py
python -m pytest
```

Tests cover content addressing, integrity checks, append-only records, correction
history, foreign-key enforcement, strict folio-side/dimension validation, and
deterministic export.

## Known limitations and next work

- No remote object storage, replication, backup scheduler, or access-control layer.
- No image decoding, file-signature validation, IIIF ingestion, OCR, or computer
  vision in this stage.
- SQLite is suitable for a local single-writer research store; multi-user
  concurrent workflows need a separately designed service/storage layer.
- The first version does not yet migrate the existing JSON/CSV transmission
  ledger automatically. Import must be explicit, source-preserving, and tested.
- Schema migration tooling and a recovery/backup verification command are
  required before treating this as production archival infrastructure.

This is an experimental durable research store, not a preservation guarantee.
