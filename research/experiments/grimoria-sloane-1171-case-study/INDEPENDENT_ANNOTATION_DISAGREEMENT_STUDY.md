# Independent annotation disagreement study

**Schema:** `grimoria.independent_annotation_session.v1`  
**Status:** synthetic software-method test; not manuscript evidence.

## Research question

Can Grimoria retain two independent first-pass readings of the same page when the annotators disagree about caption scope and the referent of a textual pointer, identify the exact fields in conflict, and leave the disagreement unresolved rather than selecting a preferred reading?

## Synthetic page

The fixture `data/grimoria/benchmarks/independent_annotation_disagreement_fixture.json` defines one fictional page:

- a text block containing: “As shown in this figure, the work passes from the first state to the second.”
- an upper circular diagram (`IMG-01`);
- a second diagram below it (`IMG-02`);
- a short caption placed between the image regions: “The work is shown here.”

The placement and wording are deliberately underdetermined. The fixture contains two plausible but incompatible first-pass readings.

## Independent readings

### Researcher A

- Interprets the caption as labelling `IMG-01`.
- Interprets “this figure” as the nearest diagram, `IMG-01`.
- Proposes `illustrates`, based on an explicit-caption reading.

### Researcher B

- Does not assign the caption to either image region.
- Treats “this figure” as ambiguous between `IMG-01` and `IMG-02`.
- Records the relation as `uncertain`, with an ambiguous-reference basis and an explicit uncertainty note.

These are deliberately synthetic interpretations. Neither is presented as correct.

## Expected machine behaviour

The session model in `hv5/grimoria_annotation_sessions.py`:

1. accepts one immutable first-pass annotation per pseudonymous annotator;
2. requires both annotations to refer to the same session and material;
3. retains the full original records and evidence IDs;
4. compares only declared fields;
5. lists each differing field with the value supplied by each annotator;
6. marks every difference `unresolved_no_automatic_winner`;
7. sets `consensus` to `null` and `resolution_status` to `unresolved`.

The model does not average confidence, rank annotators, overwrite earlier records, infer a correct caption scope, or create a compromise relation. A report with only one annotator is labelled `insufficient_independent_annotations`, not agreement.

## Disagreement dimensions

The fixture expects differences in:

- `caption_interpretation`;
- `caption_target_node_id`;
- `reference_interpretation`;
- `reference_target_node_id`;
- `proposed_relation_type`;
- `evidence_basis`.

The report should identify those fields exactly and show both annotators' values. It should not collapse the different interpretations into a single `uncertain` record: each researcher's first-pass judgment remains separately inspectable.

## Limits

This tests the data model's ability to preserve disagreement. It does **not** show that either reading is paleographically, codicologically or historically correct. It does not test real human annotators, inter-rater reliability, or the interpretation of any real manuscript. It is not evidence about Sloane MS 1171.

A later adjudication layer, if developed, must be a separate append-only event that cites the evidence consulted and explains its reasoning. It must not mutate or delete the original annotations. No adjudication or consensus mechanism is implemented in this study.

## Test coverage

`tests/test_grimoria_annotation_sessions.py` checks:

- retention of two incompatible readings;
- exact field-level disagreement output;
- no forced consensus;
- one annotator is not reported as agreement;
- duplicate annotator and annotation IDs are rejected;
- cross-session and cross-material records are rejected;
- uncertainty requires an explicit note;
- adding a second annotation does not mutate the first.

The fixture is synthetic test data only and must never be imported into the manuscript evidence register.
