# Grimoria transmission data

This directory keeps the manuscript-transmission evidence in both machine-readable and human-readable forms.

## Files

| File | Purpose | Intended reader |
|---|---|---|
| `transmission_seed.json` | Structured seed data: manuscripts, folio correspondences, source references, access state, limitations | Programs and researchers |
| `transmission_register.csv` | One evidence/access record per row, with source URL and limitations | Spreadsheet users and researchers |
| `transmission-data-dictionary.md` | Field definitions, status vocabulary and update rules | Contributors |

The experiment README is the narrative research log:
`research/experiments/grimoria-cross-manuscript-transmission/README.md`.

## Rules for recording evidence

1. Every assertion gets a stable `record_id` and an evidence type.
2. Keep the exact manuscript shelfmark and folio side (`r` or `v`).
3. Store the source URL and locator. Do not write a claim without its source.
4. Distinguish catalogue attestation, published scholarly claim, direct visual observation, textual collation, and inference.
5. Keep missing, inaccessible and not-yet-reviewed separate from negative evidence.
6. Never promote a catalogue correspondence to an independently observed match.
7. Never infer direct copying from motif similarity alone.
8. Preserve contradictory observations and counter-evidence; do not overwrite earlier records.
9. When a record changes, update JSON and CSV together and explain the change in the experiment README.
10. Images must have a separate asset record with source, rights, dimensions, SHA-256 digest and folio verification before they are treated as inspected evidence.

## Current evidence state

- Harley 2407 f.16v ↔ Sloane 1171 f.120r: catalogue attested; target Sloane image not located.
- Sloane 1171 f.120v: public derivative image lead only; not a substitute.
- Ashmole 1652 p.350: reproduction attested by British Library; a reproducible extraction workflow is being added; visual inspection pending.
- Harley 2407 f.57r ↔ Egerton 845 f.21v: exact pair discussed by Bentick; independent collation pending.
- Remaining Harley–Egerton correspondences: grouped folio ranges only; exact one-to-one mapping unresolved.

No direct visual comparison or direction-of-copying conclusion is currently established.
