# Append-only adjudication protocol

**Schema:** grimoria.adjudication_ledger.v1  
**Status:** experimental procedure tested with synthetic material; not a historical finding.

## Purpose

Adjudication is a separate review event applied after independent first-pass annotations. It records a reasoned assessment without editing, replacing, deleting or merging the original annotations.

An adjudicator may:

- support one or more original readings;
- resolve only selected fields while leaving other differences open;
- record a new interpretation not proposed by either annotator;
- leave the disagreement unresolved;
- reject both original readings while explaining why.

The event is not a declaration of historical truth. It is a traceable scholarly judgment relative to the evidence reviewed.

## Required event content

Every event records:

- unique event ID, session ID and material ID;
- pseudonymous adjudicator ID;
- IDs of at least two considered annotations;
- evidence IDs consulted;
- explicit outcome and selected annotation IDs, if any;
- field-level decisions where appropriate;
- rationale and limitations;
- supersedes_event_id for any later correction.

The adjudicator must be distinct from the first-pass annotators in the considered set. Evidence IDs must already occur in the session's submitted annotations. This is a conservative first implementation: new evidence must first be added to the session evidence record before it can be cited by an adjudication.

## Outcomes

| Outcome | Meaning |
|---|---|
| supports_one_or_more_original_readings | One or more considered annotations are judged better supported. |
| partial_field_resolution | Specific fields are assessed individually; unresolved fields remain open. |
| disagreement_remains_unresolved | Available evidence does not justify preferring a reading. |
| both_original_readings_rejected | Neither original reading is retained as adequate; the rationale must explain why. |

Field decisions use one of:

- supports_annotation_value: selected value must occur in a considered annotation;
- supports_new_reading: an explicit new value is recorded with its own rationale;
- remains_unresolved: selected value must be null.

## Append-only correction

An event already appended cannot be edited or deleted through the ledger API. A correction is a new event with a new ID and supersedes_event_id pointing to the latest event. Earlier events remain in the exported sequence. The ledger rejects duplicate IDs, unknown annotation IDs, unregistered evidence IDs, non-independent adjudicators, and attempts to supersede an event other than the latest one.

The current implementation is an in-memory model. It does not yet provide durable database storage, cryptographic tamper evidence, access control, signatures, or concurrent-write protection. Append-only is therefore a behavioural guarantee of this model, not yet a production-grade immutable archive.

## Synthetic test case

The file data/grimoria/benchmarks/adjudication_event_fixture.json records an example in which a reviewer leaves both caption scope and textual-reference target unresolved. It is illustrative fixture data only; it is not an adjudication actually performed by a human and is not evidence about Sloane MS 1171.

Tests in tests/test_grimoria_annotation_sessions.py cover retained first-pass records, unresolved and supporting outcomes, partial field decisions, evidence and annotation validation, reviewer independence, duplicate events, and superseding corrections.
