# Critical review — Grimoria epistemic memory synthetic casebook

**Review status:** conceptual audit completed; architecture is not yet ready for a formal data model.  
**Reviewed artefacts:** `ARCHITECTURE_STUDY.md` and `SYNTHETIC_CASEBOOK.md`.  
**Scope:** semantic sufficiency of the eight synthetic cases and candidate invariants. All examples remain fictional.  
**No implementation, migration, manuscript assertion or integration is authorised by this review.**

## 1. Executive finding

The proposed separation of source artefacts, source locations, observations, claims, evidence/arguments and epistemic history is a sound starting distinction. The eight cases expose several important failure modes and the current concepts can represent them at a high level.

However, the model is not yet semantically closed. Several cases can be described in prose but cannot yet be represented unambiguously or evaluated consistently. In particular:

1. **Claim scope and identity are underspecified.** Two claims that look contradictory may concern different objects, dates, meanings, populations, editions or levels of precision.
2. **Evidence is too close to a simple typed edge.** Real support and contradiction often depend on a bundle of premises, assumptions, source dependencies, scope and inference rules. A single `supports` edge can overstate what the evidence establishes.
3. **Source provenance and source dependence need a graph of their own.** Citation, copying, translation, common-source dependence, editorial intervention and independent corroboration are different relations.
4. **Workflow state and epistemic status are mixed.** “Under review” describes process; “contested” or “underdetermined” describes an assessment. They should not occupy one mutually exclusive lifecycle.
5. **Corrections and downstream reassessment need explicit dependency semantics.** A correction does not always invalidate a conclusion; sometimes it narrows its scope, weakens one argument, or leaves independent support intact.
6. **Uncertainty dimensions need typed subjects and propagation rules.** Source authenticity uncertainty is not interchangeable with uncertainty about a reading or interpretation.
7. **Observations need reproducible method and coverage records.** This is essential for OCR, image examination, negative search results and model-generated suggestions.
8. **Versioned locations and image/text alignments need stable coordinate and transformation semantics.**

These are conceptual gaps, not evidence that the whole approach is wrong. They should be resolved with further worked cases before schema design.

## 2. Case-by-case verdict

Verdicts: **Pass** = current concepts represent the essential distinction; **Partial** = representable only with important missing semantics; **Fail** = a central requirement cannot yet be represented reliably.

| Case | Verdict | What works | Missing or ambiguous |
|---|---|---|---|
| 1. Two sources disagree | Partial | Separate source assertions, claims and dispute are present. | Claim scope, precision, object identity, dating method and argument structure are not formalised. “1480” and “1520” may not be logically exclusive if they refer to different production stages or date ranges. |
| 2. OCR correction | Partial | Tool output, human review and non-destructive correction are distinguished. | Need token/region alignment, alternative readings, confidence at character/span level, review method, and rules for when a correction supersedes versus merely annotates an earlier reading. |
| 3. Circular citation | Partial | A directed source-dependency graph can expose cycles. | Citation, paraphrase, copying, shared source, translation and independent corroboration are different edge types. Cycle detection alone does not establish source independence or dependence strength. |
| 4. Not found vs absent | Partial | Search coverage and narrow negative claims are required. | A search run needs an explicit coverage manifest, index/version, normalisation/query semantics, exclusions, failure states and recall limitations. “Not found” must be tied to the exact search procedure. |
| 5. Derived claim loses premise | Partial | Inference premises and dependency links are present. | No defined re-evaluation policy: premise correction may invalidate, weaken, narrow or leave the conclusion unchanged. Need argument-level support and impact analysis, not automatic cascading withdrawal. |
| 6. Model output as observation | Partial | Tool attribution and unverified status are mentioned. | Need distinguish raw model output, model interpretation, human observation and human endorsement. Prompt/input/model versions, transformations and review actions need separate provenance. |
| 7. Image/text relation unknown | Partial | Spatial and semantic relations are distinguished conceptually. | Need versioned geometric regions, coordinate frames, transforms between image derivatives, relation direction/type and evidence for semantic alignment. |
| 8. Derivative source | Partial | Source dependency and reassessment are included. | Need provenance lineage beyond verbatim copying: editions, translations, excerpts, shared exemplars, editorial changes and partial dependence. “Independent” must be justified relative to a specific claim and evidential question. |

**Overall:** 0 full passes, 8 partial. This is not a failure of the casebook. It demonstrates that the cases are useful precisely because they reveal where the architecture remains underspecified.

## 3. Cross-cutting design corrections required

### 3.1 Separate process state from epistemic assessment

The current claim lifecycle combines at least two axes:

- **Work state:** proposed, queued, under review, reviewed, awaiting adjudication.
- **Epistemic assessment:** supported, contested, underdetermined, rejected, withdrawn, superseded.

A claim can be under review while currently supported; a claim can be contested and awaiting adjudication; a claim can be reviewed but underdetermined. These are not mutually exclusive values of one field.

**Required design change:** represent workflow state and epistemic assessment separately. The assessment should be attributable to an assessor, time, scope, evidence set and rubric. A claim itself should not be permanently “true” or “false” because one assessment changed.

### 3.2 Make claim scope explicit

A claim must say what it is about and under what interpretation and conditions. At minimum, the conceptual model must address:

- subject/entity identity and identity uncertainty;
- predicate/relationship;
- object/value, including ranges and alternatives;
- temporal and spatial scope;
- source or edition scope;
- qualifiers, modality and negation;
- precision and granularity;
- language and interpretation where relevant.

Contradiction is not a property of two strings. It is a relation between propositions after scope and meaning have been compared. A contradiction may be direct, partial, conditional or apparent.

**Required design change:** define claim identity and scope semantics before choosing a storage representation.

### 3.3 Represent arguments, not just evidence edges

An item of evidence rarely supports a conclusion in isolation. It may support one premise, qualify another, or become relevant only when combined with assumptions and a method.

**Required design change:** distinguish:
- an observation or source statement;
- an evidence assessment about its relevance/reliability;
- an argument or inference bundle with premises and assumptions;
- the conclusion assessed by that argument;
- objections/defeaters that attack a premise, inference rule or applicability.

Support and contradiction should be explainable, scoped and attributable. Avoid treating a bare `supports` relation as proof.

### 3.4 Model provenance and dependence as a typed graph

A source can cite, copy, translate, abridge, edit, reproduce, derive from, or share an exemplar with another source. These relations can be partial and uncertain.

**Required design change:** distinguish:
- source-to-source lineage;
- citation relations;
- observation-to-source location;
- evidence-to-claim relations;
- claim-to-claim derivation.

Independence is not a permanent property of a source pair. Two sources may be independent for one claim and dependent for another, depending on the evidential content being compared.

### 3.5 Separate observation, interpretation and endorsement

A tool can produce an output; a person can observe marks in an image; a person can interpret those marks; another reviewer can endorse or reject that interpretation. These are different events.

**Required design change:** preserve raw tool output, human observation, interpretive claim and review/adjudication as distinct records. Record transformations between raw input and output, including model/tool version and relevant parameters. Never relabel a model output as a human observation.

### 3.6 Make uncertainty typed, scoped and attributable

The uncertainty dimensions listed in the architecture are useful, but they lack an explicit subject and propagation model.

**Required design change:** every uncertainty assessment must identify:
- what exactly is uncertain (source, location, observation, transcription span, entity identity, claim, inference, or coverage);
- dimension/type;
- assessor and method/rubric;
- scope and time;
- rationale and evidence;
- whether the assessment is qualitative or quantitative.

Do not automatically propagate a numeric confidence score through an inference graph. Propagation requires a justified method and explicit assumptions. Disagreement between assessors must remain queryable.

### 3.7 Define correction and impact semantics

Corrections can have different meanings:
- correction of a transcription;
- correction of source identity or provenance;
- narrowing of claim scope;
- withdrawal of an unsupported claim;
- replacement by a competing interpretation;
- correction of a tool or processing error.

**Required design change:** correction events must specify their target and correction type, preserve the prior record, identify the reason/evidence, and trigger an impact assessment of dependent arguments. Dependent conclusions should be marked for review, not blindly deleted or automatically rejected. The result of reassessment must itself be recorded.

### 3.8 Treat search and coverage as first-class research activity

A negative search result is meaningful only relative to the actual material and procedure examined.

**Required design change:** represent search/examination activity with a coverage manifest: source version, regions/pages included and excluded, index or derivative version, query and normalisation, tool/version/settings, failures, unreadable areas and known limitations. Distinguish:
- not attempted;
- attempted but failed;
- completed with partial coverage;
- completed with stated coverage and no hit;
- positive hit requiring review.

### 3.9 Make locations and alignments version-aware

A crop or coordinate on one image derivative may not map exactly to another. Page numbering, foliation and scan order can conflict.

**Required design change:** locations need coordinate frame, source derivative/version, region geometry and precision. Alignments between image regions, text spans, layout blocks and physical folios should be explicit, versioned relations with method and uncertainty. Spatial co-location must not imply semantic correspondence.

## 4. Additional adversarial cases needed

The original eight cases should be retained. Add at least these four before schema design:

### Case 9 — Apparent contradiction caused by scope
Two sources give different dates, but one refers to the original composition and the other to a later copy or binding. The model must avoid declaring a contradiction before entity and temporal scope are resolved.

### Case 10 — One observation, several interpretations
A damaged character sequence admits two plausible readings. Both readings share the same image evidence. The model must preserve alternatives and show that the evidence is not independent merely because it is linked to two claims.

### Case 11 — Partial source dependence
Two publications are independent for one detail but the second copies a passage from the first for another. The model must represent claim-specific dependence rather than assigning a global “independent/dependent” label.

### Case 12 — Correction with surviving independent support
A claim loses one supporting premise, but a separate independent observation still supports it. The model must trigger reassessment without automatically withdrawing the conclusion.

## 5. Revised candidate invariants

Retain the original twelve invariants and add:

13. Workflow state and epistemic assessment are separate dimensions.
14. Every claim has explicit scope; contradiction is assessed against proposition meaning and scope, not string inequality.
15. Evidence relevance and reliability are assessed separately from the conclusion it is used to support.
16. Every inference records its argument structure, premises, assumptions, method and potential defeaters.
17. Source lineage and evidential dependence are typed, potentially partial and claim-relative.
18. Tool output, human observation, interpretation and endorsement remain distinct.
19. Every uncertainty assessment names its subject, dimension, assessor, method, scope and rationale.
20. Corrections trigger recorded impact assessment; they do not silently cascade into automatic deletion or rejection.
21. Search conclusions retain a reproducible coverage manifest and explicit failure/partial-coverage state.
22. Image/text alignments are versioned, coordinate-aware and do not infer semantic relations from spatial proximity alone.
23. Alternative readings and competing interpretations can coexist without being flattened into a single preferred value.
24. Summaries and exports preserve qualifications, disagreement, provenance and uncertainty rather than only the current preferred claim.

## 6. Decision gates before formal modelling

Do not begin a formal schema or implementation until:

1. The four additional adversarial cases (9–12) have been worked through.
2. The distinction between workflow state, claim assessment and dispute/adjudication is settled.
3. Claim scope and contradiction semantics are defined with examples.
4. Argument bundles and defeaters are distinguished from simple evidence links.
5. Source lineage and claim-relative dependence have explicit relation semantics.
6. Correction impact analysis is demonstrated without automatic invalidation.
7. Observation/tool-output/interpretation/endorsement boundaries are tested.
8. Search coverage and image/text alignment have reproducible conceptual models.
9. Each case can be reconstructed at a past event boundary without losing the source versions and assessment context.

Passing these gates would justify a formal conceptual model, not immediate integration or migration.

## 7. Final review verdict

**Not ready for formal data modelling yet.**

The six-layer architecture is a useful conceptual scaffold, and the eight cases show that it can express the broad categories of epistemic work. But the semantics of claims, scope, arguments, dependence, uncertainty and correction are not yet sufficiently defined to produce a reliable schema without encoding ambiguity into the database.

Recommended next activity: extend the synthetic casebook with cases 9–12, then revise the conceptual vocabulary and decision gates. Keep the manuscript source study separate and empirical. No manuscript-specific claims, research-problem generation, existing-memory integration, migration or `main` changes are part of this review.


## 8. Review of added cases 9–12

The four additional cases were added to the casebook and examined against the current conceptual vocabulary. They improve the test set, but they do not close the design gaps.

| Case | Verdict | What the case demonstrates | Remaining ambiguity |
|---|---|---|---|
| 9. Apparent contradiction caused by scope | Partial | Different dates can refer to composition, copying, binding or another event; proposition comparison must resolve referent and temporal scope first. | No settled rule yet for entity/event identity, date intervals, uncertain referents, granularity or when two propositions count as contradictory. |
| 10. One observation, several interpretations | Partial | One image observation may support multiple alternative readings; linking the same observation to two claims must not duplicate the evidence. | Need a distinction between raw observation, segmented features, reading hypotheses, contextual arguments and adjudication. No agreed rule for how shared evidence is counted or compared across alternatives. |
| 11. Partial source dependence | Partial | A publication can be independent for measurements but derivative for an attribution passage. | Need content-level lineage and claim-relative dependence semantics, including uncertain copying, shared exemplars and mixed editorial provenance. |
| 12. Correction with surviving independent support | Partial | Correction should invalidate or challenge only the affected argument path, then trigger reassessment of the conclusion using remaining arguments. | No defined argument evaluation policy, defeater semantics, threshold for retaining support, or treatment of arguments whose premises are only partly affected. |

**Result for cases 9–12:** 0 full passes, 4 partial. Combined with cases 1–8: 0 full passes, 12 partial.

This is a conceptual review, not an executable conformance test. The cases show what a future model must be able to explain; they do not demonstrate that a particular record design or algorithm already does so.

## 9. What is now clearer — and what is not

### Clarified by the added cases

- Contradiction must be evaluated between propositions with resolved or explicitly uncertain referents and scopes, not by comparing displayed values.
- One observation can be shared by multiple competing interpretations; evidence identity must not be multiplied by the number of claims it is linked to.
- Source independence is not a global property of two publications. Dependence may be local to a passage, observation or evidential issue.
- A correction should propagate through explicit argument dependencies. It should not automatically erase a conclusion that has other surviving support.

### Still unresolved

1. **Proposition semantics:** how subjects, events, identity, time intervals, qualifiers, modality, negation and precision are represented and compared.
2. **Argument calculus:** what counts as a premise, assumption, inference rule, rebuttal, undercutter or defeater, and how competing arguments affect an assessment.
3. **Evidence dependence:** how shared observations and partial source lineage affect independence assessments without inventing numerical weights.
4. **Correction impact:** how to distinguish invalidated premise, weakened argument, surviving argument and conclusion requiring reassessment; no universal automatic status transition is justified yet.
5. **Alternative interpretations:** how mutually exclusive readings coexist, how shared observations are reused, and what an adjudication actually resolves.
6. **Assessment pluralism:** how multiple assessors, rubrics and scopes coexist without one global status hiding disagreement.
7. **Reconstruction:** what event boundary must include to reproduce the exact source versions, observations, arguments and assessments available at that time.

## 10. Updated decision

The original request to extend the casebook with cases 9–12 has been carried out. The cases are now described with scenarios, required representations, acceptance criteria and design pressures.

**The decision gate for formal modelling is still not passed.** The extra cases sharpen the vocabulary but expose unresolved semantics rather than proving the architecture complete. In particular, claim scope, argument structure, claim-relative source dependence and correction impact still need a consistent conceptual treatment.

Recommended next activity is a focused terminology and reasoning study, not a schema:
- define a small glossary with non-overlapping meanings for source statement, observation, proposition/claim, evidence item, argument, assessment, dispute, correction and adjudication;
- work through one fully traced synthetic example that combines cases 9, 10 and 12 (scope ambiguity, competing readings and a correction with surviving support);
- work through one source-lineage example that combines cases 3, 8 and 11 (citation cycle, derivative source and partial dependence);
- record disagreements and unresolved choices explicitly instead of prematurely selecting one representation.

No manuscript facts should be inferred from these synthetic examples. The manuscript source study remains a separate empirical prerequisite: establish the actual source inventory, text origins and image/text relations before applying this architecture to manuscript content. No research-problem generator, formal schema, implementation, existing-memory integration, migration or `main` change is authorised by this review.
