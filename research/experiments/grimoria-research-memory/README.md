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

## Comparison with the existing transmission register

The existing `transmission_seed.json` and `transmission_register.csv` are
research-facing, human-readable source ledgers. They preserve catalogue
correspondences, secondary claims, visual observations, uncertainty, and
limitations, but they do not themselves provide a content-addressed binary
store or an append-only event history.

The new memory layer is complementary, not a replacement:

| Concern | Existing JSON/CSV | Research memory |
|---|---|---|
| Human-readable research claims | Strong | Stored as event payloads |
| Source and locator tracking | Present, sometimes row-level | Normalized source records plus event-level links |
| Binary object storage | External links and recorded hashes | SHA-256 object store for bytes actually imported |
| Corrections over time | Edited source files / Git history | Append-only correction events |
| Verification status | Free-text status fields | Explicit asset states plus preserved legacy status |
| Reproducible export | JSON/CSV files | Deterministic metadata manifest |

The old register remains the authority for the research statements during this
migration. The new layer records them as legacy assertions and preserves the
original file hashes, row contents, and status wording. It does not upgrade
catalogue claims into visual observations.

## Controlled migration

The migration command is deliberately dry-run by default:

```bash
python -m hv5.grimoria_migrate --plan-out /tmp/grimoria-migration-plan.json
```

To apply the metadata migration to a local store:

```bash
python -m hv5.grimoria_migrate --apply --store research-memory
```

The importer is idempotent: matching source/event IDs and payloads are skipped;
conflicting existing records stop the import instead of being overwritten.
It currently imports three source records and the full CSV evidence register.
It preserves legacy SHA-256 strings and their context as source/evidence
metadata. It intentionally imports **zero binary assets** because this
migration's inputs do not include the original image/PDF bytes. It creates no
placeholder files and does not claim that a legacy checksum has been freshly
recomputed.

Pilot statuses remain distinct:
- Harley MS 2407 f.16v: prior register says retrieved and visually inspected;
  the image digest and byte length are preserved as legacy-reported metadata.
- Ashmole 1652 p.350: prior register says printed page visually identified and
  compared with Harley; PDF and render digests are preserved separately.
- Sloane MS 1171 f.120r: source/enquiry record only; image not located, received,
  or inspected. The f.120v derivative remains a separate lead and is not used
  as a substitute.

The next migration iteration must import actual original bytes from verified
source URLs or retained artifacts, recompute their hashes locally, and compare
them with the recorded values before creating local binary asset records.
