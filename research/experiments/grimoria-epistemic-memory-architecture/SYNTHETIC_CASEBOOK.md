# Grimoria Epistemic Memory — synthetic casebook

**Status:** design pressure-test; all examples below are invented. They are not manuscript findings or claims about any real source.

This casebook tests whether the proposed architecture can preserve provenance, uncertainty, disagreement and correction without turning stored statements into facts.

## Case 1 — Two sources disagree

### Scenario
A fictional catalogue record says an item was produced in 1480. A fictional scholarly article argues for 1520 and cites a different set of observations.

### Required representation
- Two distinct source artefacts and version-bound locations.
- Two source observations that faithfully record what each source says.
- Separate claims about the date, each attributed to its source.
- Evidence links and arguments that identify the observations each interpretation relies on.
- A dispute linking the competing claims, with unresolved points visible.

### Acceptance criteria
- The catalogue's date is not silently stored as Grimoria's own conclusion.
- The two source claims remain independently traceable.
- The system can report that the date is contested without averaging the dates or choosing one by source prestige alone.

## Case 2 — OCR error followed by correction

### Scenario
A fictional OCR run reads a word as “north”. A human reviewer inspects the image and records “month” as the better reading, while noting that the first letter remains unclear.

### Required representation
- Original image artefact and exact region.
- OCR observation with engine/version/settings and output.
- Human review observation with reviewer, region and rationale.
- A correction event linking the new reading to the earlier OCR observation.
- A transcription claim whose status and uncertainty reflect the remaining ambiguity.

### Acceptance criteria
- The original OCR output is retained as historical evidence of what the tool produced.
- The human correction does not overwrite the OCR observation.
- The revised reading is not represented as certain if the image remains ambiguous.
- Any downstream inference using “north” can be found and flagged for reassessment.

## Case 3 — Circular citation

### Scenario
Three fictional publications cite one another for an attribution. None provides an independent primary source.

### Required representation
- Each publication is a separate source artefact.
- Each attribution statement is an observation about what that publication asserts.
- Citation edges form a directed graph.
- The apparent support chain is marked as dependent/circular rather than three independent confirmations.

### Acceptance criteria
- A query for independent support does not count the three repetitions as three independent sources.
- The system can identify the cycle and expose the absence of an independent evidential root.
- The attribution remains unresolved or qualified unless other evidence is added.

## Case 4 — “Not found” versus “does not exist”

### Scenario
A researcher searches one digitised volume using a particular OCR engine and does not find a phrase. The volume has damaged pages and incomplete OCR coverage.

### Required representation
- Search observation with volume version, pages/regions covered, query, tool/version and settings.
- Coverage/quality limitations.
- A narrow claim: “the phrase was not located by this search in the covered OCR text”.
- No broad claim that the phrase is absent from the physical volume or corpus.

### Acceptance criteria
- Failed retrieval is distinct from a negative observation.
- Unsearched and unreadable regions remain explicitly unknown.
- The system refuses to generalise beyond the recorded search scope without additional evidence.

## Case 5 — A derived claim loses a premise

### Scenario
A fictional conclusion is inferred from claims A and B. Claim B is later withdrawn because its source was misidentified.

### Required representation
- Inference record with explicit premise IDs, method and assumptions.
- Correction/withdrawal event for B.
- Dependency edge from the conclusion to B.
- Reassessment event for the conclusion.

### Acceptance criteria
- The conclusion is not silently deleted.
- It is marked for reassessment or downgraded according to an explicit policy.
- Historical queries can still reconstruct why it was previously accepted.
- The current view does not continue to present it as fully supported by a withdrawn premise.

## Case 6 — A tool output is mistaken for an observation

### Scenario
A language model proposes that a faint image depicts a plant. No human reviewer has inspected the region and the model provides no reliable visual evidence.

### Required representation
- Tool output attributed to model/version, prompt or parameters where retained, input image version and timestamp.
- Status marked as an unverified suggestion or hypothesis.
- No direct-observation record claiming that the image depicts a plant.
- A review task or explicit unresolved state.

### Acceptance criteria
- The model's statement is not laundered into a human observation.
- The system can distinguish “model suggested X” from “examiner observed X”.
- Summaries preserve that distinction.

## Case 7 — Image and text may be related, but the relation is unknown

### Scenario
A fictional page contains a paragraph and an illustration in the same layout region. Their proximity suggests a relationship, but there is no evidence that the text describes the illustration.

### Required representation
- Source artefact version and separate text/image source locations.
- Independent observations for text and image.
- A tentative relation hypothesis with explicit rationale and uncertainty.
- No asserted semantic relation until evidence supports it.

### Acceptance criteria
- Co-location is not automatically converted into “illustration depicts the text”.
- Spatial/layout relation and semantic relation are distinct relation types.
- Later evidence can strengthen, weaken or reject the hypothesis without erasing its history.

## Case 8 — A source is later found to be a derivative copy

### Scenario
A source initially treated as independent is found to reproduce another publication verbatim.

### Required representation
- Both source artefacts and the discovery observation.
- A dependency/derivation relation between sources with confidence and rationale.
- Reassessment of evidence links that previously counted both as independent.
- Event history preserving the earlier assessment and its correction.

### Acceptance criteria
- Evidence independence is reassessed, not assumed from the number of citations.
- Conclusions relying on false independence are discoverable.
- The correction changes current support assessment but does not erase the earlier reasoning.

## Cross-case failure probes

The architecture should fail these probes if it:

1. collapses source statements and Grimoria claims into one record;
2. stores confidence without assessor, rubric, scope or rationale;
3. overwrites a corrected observation;
4. counts circular or derivative sources as independent;
5. treats failed retrieval as evidence of absence;
6. loses the premise chain for an inference;
7. treats model output as human-verified observation;
8. infers semantic image/text correspondence from page proximity alone;
9. cannot reconstruct a prior epistemic state;
10. hides unresolved disagreement behind a single summary answer.

## Current assessment

These cases expose the minimum semantic distinctions the design must preserve. They do not prove that the proposed model is sufficient. The next review should identify missing entity types, ambiguous relation semantics, and lifecycle rules that cannot be represented cleanly. Only after that review should the study consider a formal schema or prototype.
