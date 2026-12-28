# Text–image relation annotation protocol

**Protocol:** `grimoria.text_image_annotation_protocol.v1`  
**Status:** experimental procedure for future human annotation; no real Sloane 1171 folio has been annotated under it.

## Purpose

This protocol governs how a researcher records a proposed relation between a bounded text unit and a bounded image region. It is designed to prevent page proximity, shared motifs, and vague references from being promoted into claims of illustration or historical dependence.

## Before annotation

1. Confirm manuscript identity, shelfmark, folio side and image/source identity independently.
2. Record the image asset identifier, source institution, access route, image dimensions if available, and checksum where the file can be lawfully retained.
3. Define text and image-region anchors. Do not silently normalize uncertain boundaries.
4. Assign stable node IDs. Do not create a text node that implies a transcription exists if only a locator is known.
5. Link every proposed relation to evidence records. A relation without traceable evidence is not admissible.

## Annotation sequence

Annotators should work independently before comparing interpretations.

1. **Layout pass:** record spatial observations only. Use `adjacent_to` only when both units are demonstrably on the same folio. Record relative placement in the node anchors or evidence record; do not infer function.
2. **Textual-reference pass:** transcribe the exact words that may refer to an image. Record line/column anchor and uncertainty. Use `refers_to` only if the wording identifies an image/diagram sufficiently to support that link. If multiple regions remain possible, use `uncertain` with `proposed_relation_type=refers_to` and `evidence_basis=ambiguous_reference`.
3. **Caption pass:** distinguish a caption's legibility from its referential scope. If it is clear which image and text unit the caption labels, it may support a proposed `illustrates` relation with `explicit_caption`. If scope or target is ambiguous, use `uncertain` with `ambiguous_caption`.
4. **Content-correspondence pass:** compare the image's depicted content with the text's actual content, not merely shared vocabulary or a broad theme. A proposed `illustrates` relation based on `independent_content_correspondence` is admissible only after human review.
5. **Motif pass:** record a shared motif only after human coding of both units and assign a controlled `motif_key`. Use `shared_motif`; do not infer illustration, common exemplar, copying, or transmission direction.
6. **Uncertainty pass:** list open questions and competing interpretations explicitly. Preserve a well-supported observation (for example, a shared motif) while keeping its provenance question unresolved.

## Evidence thresholds

| Proposed relation | Minimum admissible evidence | Insufficient on its own |
|---|---|---|
| `adjacent_to` | Verified same-folio layout evidence | Same manuscript, same quire, or nearby folio numbers |
| `refers_to` | Explicit textual wording that identifies the image/diagram | Generic mention of a figure, image, colour, or process |
| `illustrates` | Explicit caption with clear scope, or human-reviewed content correspondence | Proximity, same motif, shared vocabulary, or an ambiguous caption |
| `shared_motif` | Human-coded correspondence with a stable motif key | Broad resemblance asserted without a coding rationale |
| `uncertain` | Explicit statement of what is unresolved and why | A vague confidence score without an explanation |

## Independent review and disagreement

- Two annotators should record their first-pass classifications independently when feasible.
- They should preserve their original records; do not overwrite one annotator's judgment with the other's.
- A disagreement about target identity, caption scope, or relation type is recorded as `disputed` or `uncertain` until adjudicated.
- Adjudication must cite the evidence records consulted and explain why one interpretation was retained or why uncertainty remains.
- A reviewed classification is not automatically a historical conclusion. Review status describes the annotation process, not certainty about provenance.
- If only one annotator is available, mark the record as proposed and document that independent review has not occurred.

## Prohibited shortcuts

- Do not infer `illustrates` from `adjacent_to`.
- Do not infer common source or copying direction from `shared_motif`.
- Do not resolve an ambiguous textual reference by choosing the nearest image without evidence.
- Do not treat a legible caption as unambiguous if its scope is unclear.
- Do not use OCR, image similarity, or language-model output as an unreviewed substitute for direct inspection.
- Do not convert an empty field or absent image into evidence that a feature is absent.

## Required annotation record

For each relation, retain at minimum:

- relation ID and relation type;
- source and target node IDs, including direction;
- evidence record IDs and exact anchors;
- evidence basis;
- concise rationale;
- status and limitations;
- uncertainty note, proposed relation type and unresolved questions where applicable;
- motif key for `shared_motif`.

For each annotation session, also retain annotator pseudonymous IDs, date, image/source version, and protocol version in a separate session record. Do not put personal names or private contact information in the public research register.

## Synthetic boundary suite

The current fixture file `data/grimoria/benchmarks/text_image_relation_fixtures.json` contains synthetic cases only. It is not a training set, not a manuscript transcription, and not evidence about Sloane MS 1171. When real folios become available, create a separate reviewed annotation dataset with explicit source provenance; never relabel these fixtures as observations.
