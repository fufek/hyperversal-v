# HTA-1 Civilizational Memory Architecture

## Objectives
Preserve evidence and provenance across software versions, node failures and long time horizons. Separate original records from interpretations so knowledge can evolve without rewriting history.

## Two logical stores

### Immutable Evidence Store (IES)
Stores original experiment inputs, outputs, logs, source snapshots, certificates, signatures, manifests and validation reports. Artifacts are addressed by cryptographic digest. Corrections create new linked artifacts.

### Derived Knowledge Index (DKI)
Stores searchable metadata, relationships, summaries, embeddings, hypotheses and current interpretations. It is rebuildable from evidence and versioned transformation pipelines. Every claim links to supporting evidence and transformation versions.

## Artifact envelope
Each artifact records artifact ID and schema version; content digest and algorithm; artifact type and media type; creator node and software version; creation time and clock uncertainty where relevant; source/input digests; experiment/preregistration reference; validation and replication records; provenance/signature references; retention and sensitivity classification.

## Evidence confidence levels
- **E0 — Unverified:** observation or claim without completed validation.
- **E1 — Locally reproduced:** repeated in the declared local environment.
- **E2 — Independently implemented:** separate implementation or toolchain agrees.
- **E3 — Externally verified:** independent external reviewer, toolchain or institution verifies the stated claim.

Levels are claim-specific, not universal scores. A certificate proves only what its checker and assumptions establish.

## Replication and reconciliation
Replicas verify digests and signatures before storing. Missing artifacts are requested by digest. Conflicting metadata is retained as versioned claims; original evidence is never overwritten. Retention, privacy, deletion and legal obligations require explicit policy and may constrain replication.

## Integrity and availability
Use periodic digest manifests, redundant storage, backup/restore tests and independent retrieval checks. Hashes detect modification relative to a digest but do not establish truth, authorship or availability.

## Lifecycle
Capture → validate schema → verify integrity → attach provenance → store immutable artifact → index derived view → link claims to evidence → periodically revalidate tools and formats.

Long-term preservation requires schema migration plans, readable export formats and periodic restore drills.
