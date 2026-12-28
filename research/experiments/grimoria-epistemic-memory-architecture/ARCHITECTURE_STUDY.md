# Grimoria Epistemic Memory — architecture study

**Status:** exploratory design study; not an implementation specification or integration approval.  
**Branch:** `experiment/grimoria-epistemic-memory-architecture`  
**Scope:** conceptual model, research questions, invariants and evaluation plan.  
**Non-goals:** changing `main`, integrating with `ResearchMemory` or `AnnotationHistory`, migrating existing records, generating research problems, or asserting facts about an as-yet-unanalysed manuscript.

## 1. Research objective

Design a memory model that can preserve not only what Grimoria currently believes, but also:

- where each assertion came from;
- which source passages, images, observations or external references support or contradict it;
- whether a statement is directly observed, transcribed, attributed, inferred or hypothesised;
- how certain the system is, and why;
- what remains unknown or contested;
- when and why an earlier assertion was corrected;
- which later conclusions depend on a corrected assertion.

The governing principle is:

> A stored assertion is a traceable epistemic commitment, not an automatically established fact.

The system must be able to say “unknown”, “not yet checked”, “sources disagree” and “previously recorded in error” without silently converting any of these states into certainty.

## 2. Separate layers

The study proposes six conceptually separate layers. They may eventually share storage, but their semantics must not be collapsed.

1. **Source objects** — immutable or versioned source artefacts: manuscript images, scans, catalogue records, publications, datasets, web captures and files.
2. **Source locations** — precise places within an artefact: page/image region, folio, line, paragraph, image crop, timestamp, URL fragment or byte range. A location must identify the source version it refers to.
3. **Observations** — what an examiner or tool actually saw or extracted at a source location. Examples include a diplomatic transcription, visible mark description, OCR output or catalogue statement. Observations retain method, agent/tool and review status.
4. **Claims** — atomic propositions expressed in a way that can be assessed. A claim is not the same thing as its supporting observation.
5. **Evidence and arguments** — typed relations between observations/claims and the claim being assessed: supports, contradicts, qualifies, derives-from, contextualises or fails-to-address. Inferences record their premises and method.
6. **Epistemic assessments and history** — confidence/uncertainty, scope, status, adjudication, corrections and the event history that explains how the current view was reached.

A source is not an observation; an observation is not a claim; a claim is not a conclusion; and a conclusion is not ground truth.

## 3. Core record concepts

These are conceptual entities, not final database schemas.

| Entity | Required meaning |
|---|---|
| `SourceArtifact` | Stable identity plus source type, provenance, acquisition details, version/hash and access/licence constraints. |
| `SourceLocation` | Version-bound locator with coordinate/reference system and precision. |
| `Observation` | Recorded result, source location(s), method, agent/tool version, timestamp and review state. |
| `Claim` | Atomic proposition, language, scope, subject/predicate/object or equivalent structured form, and lifecycle state. |
| `EvidenceLink` | Typed, directional relation, target claim, source observation(s), rationale and relevance. |
| `Inference` | Derived claim, explicit premises, inference method/rule, assumptions and reproducibility information. |
| `Assessment` | Confidence or uncertainty assessment, assessor, rubric, date, scope and reasons. |
| `Dispute` | Competing claims/interpretations, points of agreement, unresolved questions and adjudication state. |
| `Correction` | New event that corrects, narrows, withdraws or supersedes an earlier assertion without erasing its history. |
| `EpistemicEvent` | Append-only record of creation, observation, assessment, challenge, adjudication, correction or retraction. |

IDs should be opaque and stable. Human-readable labels and source citations are attributes, not primary identity.

## 4. Claim states must not encode truth as a boolean

A first candidate lifecycle:

- `proposed` — recorded, not yet sufficiently examined;
- `under_review` — active evaluation;
- `supported` — evidence currently favours the claim under a stated scope;
- `contested` — material evidence or interpretations conflict;
- `underdetermined` — available evidence does not decide the issue;
- `rejected` — evidence or reasoning weighs against the claim;
- `withdrawn` — no longer maintained, with reason and history retained;
- `superseded` — replaced by a more precise or corrected claim.

These are workflow/epistemic statuses, not probabilities and not universal truth labels. A claim may be well-supported within a narrow scope and unsupported outside it. Status changes require a recorded event and rationale.

## 5. Provenance and evidence requirements

Every claim intended for research use should be traceable to one or more of:

- a direct observation with a source location;
- an explicitly cited external source;
- a derivation from other claims and observations;
- an explicitly labelled hypothesis or assumption.

Evidence links should record at least:

- direction and type of relation;
- exact source observation or premise identifiers;
- rationale, including relevant limitations;
- who/what created the link and when;
- whether it was independently reviewed.

Negative evidence must be represented carefully. “Not found in the inspected region” is not equivalent to “does not exist”. The inspected scope, method, resolution and search coverage must be recorded.

Absence of evidence, evidence of absence, failed retrieval and unexamined material are distinct states.

## 6. Uncertainty is multidimensional

A single confidence number is inadequate. The model should distinguish, where applicable:

- source authenticity/provenance uncertainty;
- source readability or legibility;
- transcription uncertainty;
- identification/attribution uncertainty;
- interpretation uncertainty;
- inference/model uncertainty;
- completeness and coverage uncertainty;
- temporal or contextual uncertainty.

A numeric score may be added only with a documented rubric, calibration evidence and clear semantics. Do not invent precise probabilities from qualitative judgement. Preserve assessor disagreement rather than averaging it away.

## 7. Time and correction semantics

At minimum, distinguish:

- **event time** — when the observation or event is claimed to have occurred;
- **recorded time** — when Grimoria recorded it;
- **validity interval** — the period or context to which the claim applies, if known.

Corrections are new events. They must identify the affected record, state what changed and why, cite the evidence or review that motivated the correction, and preserve the previous version. Downstream inferences must be discoverable as depending on a corrected or withdrawn premise.

A correction must not silently rewrite the evidence record. If the evidence itself was mis-transcribed, preserve both the original observation and the corrected observation, linked by an explicit correction relation.

## 8. Manuscript-specific gate — deliberately not crossed

Before applying this model to a particular manuscript, a separate source study must establish:

1. what physical/digital source objects are available and their provenance;
2. how images, folios, pages, crops and any numbering systems correspond;
3. what text is actually present, with transcription method and uncertainty;
4. which portions are printed, handwritten, annotated, damaged, missing or ambiguous;
5. what relationships exist between text, image, layout and material features;
6. which catalogue descriptions or external attributions are independent evidence and which repeat one another.

Until that work is complete, the architecture must not assume manuscript contents, language, authorship, date, textual origin, image meaning or correspondence between image and text. No research-problem generator is in scope.

## 9. Candidate invariants

1. No research claim without provenance or an explicit `hypothesis/assumption` label.
2. No inference without recorded premises and method.
3. No source location without a source-artifact version.
4. No correction by destructive overwrite.
5. No uncertainty reduction without a recorded reason/evidence event.
6. Conflicting evidence remains visible; it is not silently discarded.
7. A failed or unavailable source retrieval is not evidence for the underlying claim.
8. The system can reconstruct what it asserted at a prior event boundary.
9. Every derived claim can be traversed backwards to its premises and source locations.
10. The system distinguishes “not examined” from “examined and not found”.
11. Tool-generated output is attributed to the tool/model version and parameters; it is not silently treated as a human-verified observation.
12. The model preserves provenance and uncertainty through export, summarisation and downstream analysis.

These invariants need adversarial examples and acceptance tests before implementation.

## 10. Open research questions

- What is the smallest useful atomic claim representation across textual, visual, bibliographic and historical research?
- How should multiple independent sources, copied sources and circular citation chains be represented?
- How should a source's own claims be represented without endorsing them?
- How should confidence be assessed and calibrated without false precision?
- How should multilingual/transcription variants and competing readings coexist?
- How should image regions and text spans be linked while preserving coordinate/version changes?
- How are derived claims invalidated or re-evaluated after a premise is corrected?
- What does independent adjudication mean operationally, and how are conflicts of interest recorded?
- Which data should be public, private or redacted, and how can provenance survive redaction?
- What minimal event history is needed for reproducibility without creating an unmanageable data model?

## 11. Proposed study sequence

1. **Conceptual review:** refine terminology and distinguish source, observation, claim, evidence, inference and assessment.
2. **Worked synthetic cases:** test the model on deliberately small, invented examples, including contradictory sources, uncertain transcription, OCR error, a correction and a failed retrieval. Synthetic cases must not be presented as manuscript findings.
3. **Epistemic failure analysis:** attempt provenance laundering, circular sourcing, false certainty, loss of negative evidence, stale inference and silent correction.
4. **Manuscript source study:** separately establish the actual source inventory and text/image relationships before mapping manuscript material into this model.
5. **Architecture decision:** only after review, decide whether to prototype a schema/event model. No integration or migration is implied by this study.

## 12. Current decision

This document opens an architecture study only. It does not declare the model complete, select a database schema, change existing Grimoria memory, or authorise implementation.

The next review should challenge the conceptual distinctions and invariants using synthetic cases. The manuscript itself remains an empirical subject to be examined, not a set of facts to be filled into this design by assumption.
