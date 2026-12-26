# Transmission data dictionary

## CSV: `transmission_register.csv`

| Column | Meaning |
|---|---|
| `record_id` | Stable, unique evidence record identifier |
| `record_type` | Kind of record: catalogue attestation, image lead, published claim, grouped correspondence, access request, etc. |
| `manuscript` | Exact shelfmark or named printed witness |
| `folio_or_page` | Exact folio side or printed page; ranges remain ranges |
| `statement` | Short, source-attributed statement |
| `status` | Epistemic/access state; not a confidence score |
| `evidence_basis` | Institution, publication, or source class |
| `source_url` | Direct source or record URL |
| `confidence_note` | Why this status is assigned |
| `limitations` | What the record does not establish |

## JSON: `transmission_seed.json`

| Key | Meaning |
|---|---|
| `schema` | Versioned schema identifier |
| `status` | Overall epistemic status of this seed |
| `manuscripts[]` | Shelfmarks, repositories and date notes |
| `correspondences[]` | Catalogue-attested or otherwise sourced folio relationships |
| `references[]` | Bibliographic and institutional source links |
| `limitations[]` | Global caveats |
| `priority_pair` | Harley f.16v / Sloane f.120r access and research status |
| `bentick_transmission_claim` | Attributed secondary claim about five Harley–Egerton diagrams |
| `additional_witnesses[]` | Later reproductions, such as Ashmole 1652 p.350 |

## Controlled vocabulary

### Evidence status
- `catalogue_attested`: explicitly stated by an institutional catalogue.
- `published_claim_pending_recheck`: attributed to a scholarly publication; not independently replicated in this project.
- `lead_only`: a discovery pointer, not a verified target image.
- `available`: source access is confirmed, but not necessarily inspected.
- `not_located`: search did not locate the target; this is not proof of non-existence.
- `not_ordered`: access request prepared but not submitted.
- `visual_observation`: use only after a human has inspected the actual image and recorded its identity.
- `textual_collation`: use only after the actual passages have been compared and variants recorded.
- `inference_provisional`: interpretation derived from explicit evidence, with alternatives and counter-evidence retained.

### Folio notation
- `r` = recto (front side)
- `v` = verso (back side)
- Do not silently normalize or omit the side designation.
- A range such as `55r-57r` is a catalogue grouping, not a one-to-one pairing.

## Update protocol

- CSV is a flat evidence ledger; JSON is the structured corpus seed.
- If the same claim appears in both, keep the same record ID and source.
- New image assets must include a sidecar record with original URL, repository, shelfmark, folio, dimensions, format, SHA-256, retrieval date, rights statement and verification status.
- A generated thumbnail or crop never replaces the preserved source file.
- Never store an image as visually inspected solely because a download succeeded.
