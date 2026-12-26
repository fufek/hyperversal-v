# HV-MEM-001 — Portable, verifiable memory archives

## Purpose

This implementation slice introduces a small, portable archive format for
preserving byte records independently of a running HYPERVERSAL node. It is a
local serialization and verification primitive, not a distributed memory
network or a claim that archived statements are true.

## Format v1

An archive is a deterministic ZIP container with:

- `manifest.json` as its first entry;
- one `objects/<sha256>` entry per immutable byte object;
- a canonical UTF-8 JSON manifest containing the format identifier, version,
  sorted object digests, and exact byte lengths.

ZIP timestamps and permissions are fixed to make equivalent inputs produce
identical archive bytes in the same supported Python implementation. Objects
are stored without compression. SHA-256 is recomputed both when building and
when verifying. The verifier rejects noncanonical manifests, duplicate names,
unexpected paths, unsorted or duplicate digests, size mismatches, and altered
object bytes.

The default verifier limits are 10,000 objects and 512 MiB of total object
content. Callers may lower these limits. The manifest is limited to 4 MiB.

## API

- `build_portable_archive(mapping)` creates an archive from
  `sha256_hex -> bytes`.
- `verify_portable_archive(bytes)` validates structure and every object,
  returning a report including the archive digest.
- `load_portable_archive(bytes)` returns verified objects in memory and does
  not write to disk.

A caller can place verified objects into an existing
`ImmutableEvidenceStore` after verification. Such writes are not transactional:
a storage failure may leave a subset of objects stored. No automatic import
into live memory is performed.

## Trust and safety boundaries

- A matching digest proves byte integrity relative to that digest; it does not
  prove authorship, source independence, completeness, accuracy, or truth.
- The archive has no digital signatures, identity directory, encryption,
  access control, external timestamp authority, or trusted publisher metadata.
- Archive digest is a convenient fingerprint, not a signed authenticity claim.
- This format preserves bytes, not semantic interpretation or a single
  authoritative historical narrative.
- Conflicting records are not ranked, discarded, or silently reconciled.
- There is no network transport, peer discovery, replication scheduler,
  quorum, consensus, automatic synchronization, or authority escalation.
- Import is a caller-controlled operation; verification alone does not grant
  approval to publish, inherit, activate, or execute content.
- Limits reduce accidental resource exhaustion but do not constitute a
  comprehensive hostile-archive sandbox.

## Validation

Tests cover deterministic output, empty and populated archives, round-trip
loading, digest mismatch, object tampering, unsafe paths, noncanonical
manifests, and caller-supplied size/count limits. CI results are recorded in
the pull request after the workflow completes.
