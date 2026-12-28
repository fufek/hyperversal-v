# Minimal-pair study — four unresolved epistemic reasoning clusters

**Status:** synthetic conceptual experiment; no schema or implementation.  
**Purpose:** test whether changing exactly one material fact requires Grimoria to change its reasoning, while all other scenario facts remain fixed.  
**Evidence boundary:** every source, person, object, date and observation below is invented. Nothing here is a finding about a real manuscript.

## Method

Each pair has:
1. a fixed background;
2. Version A;
3. Version B, differing by one stated fact only;
4. the required reasoning difference;
5. a failure condition.

The test is not passed merely because a different label can be assigned. The changed fact must alter a justified inference, assessment, dependency or review obligation. If the correct response is “insufficient information”, that is a valid result.

---

# Cluster I — proposition identity and scope comparison

## Pair 1 — same referent, same event versus different event

### Fixed background
Two source statements give the year 1492. One concerns the creation of a textual work; the other concerns a surviving copy. The wording in both statements is abbreviated, and the surrounding catalogue context is available.

### A — same event
Context establishes that both statements refer to the production of the same surviving copy.

### B — different event
Only one contextual fact changes: the second statement explicitly refers to the earlier composition of the work, not the production of the surviving copy.

### Required reasoning
- A: the statements concern the same event and referent. If their dating intervals are incompatible under the same calendar convention, there is a genuine date dispute.
- B: the statements concern different events. Different dates do not contradict one another merely because they concern the same work and witness tradition.

### What must change
The proposition comparison changes from potentially contradictory to non-contradictory due to event identity/scope.

### Failure condition
The system compares date strings or subject labels without resolving which event is dated.

## Pair 2 — identical wording, different interval precision

### Fixed background
Two assessors discuss the production date of the same object. Both use the phrase “early seventeenth century”. The source evidence and event referent are unchanged.

### A — same defined interval
Both assessors explicitly define the phrase as 1600–1625.

### B — different defined interval
Only the second assessor's definition changes to 1600–1640.

### Required reasoning
- A: the propositions have the same interval scope; assessments can be compared directly.
- B: the propositions are not identical in precision. One interval is narrower and may be nested within the other. Agreement on the broad interval does not establish agreement on the narrower one.

### What must change
The comparison must classify the propositions as same-scope in A and nested/different-scope in B. It must not report a direct contradiction if the intervals overlap.

### Failure condition
Natural-language date phrases are treated as identical without resolving their operational interval.

## Pair 3 — same entity label, different entity identity

### Fixed background
A source uses the name “St Mary's Hall”. Two records associate this name with a building dated 1610. All other metadata is unchanged.

### A — same building
Independent location and architectural details establish that both records refer to the same building.

### B — namesake building
Only the identity fact changes: one record refers to a different building with the same name in another town.

### Required reasoning
- A: the records concern the same entity and can be compared as evidence about that building.
- B: the records concern distinct entities. Their dates cannot be treated as conflicting claims about one object.

### What must change
Entity identity resolution changes the proposition referent and therefore the comparison set.

### Failure condition
String matching of names substitutes for entity resolution.

## Cluster I result
The comparisons require at least three distinctions: proposition content, referent identity and scope/event identity. Two claims can share wording but differ in referent or scope; different wording can express the same proposition. The phrase “same claim” is therefore insufficient unless the intended identity criterion is stated.

---

# Cluster II — observation boundaries and shared evidence identity

## Pair 4 — two feature records from one examination versus two independent examinations

### Fixed background
A single high-resolution image shows a red pigment patch and a dark outline. Two records describe these features. Both records refer to the same image version and the same visual region.

### A — one examination event
Both feature records were made by the same examiner during one inspection session.

### B — independent examination event
Only one fact changes: the second feature record was produced by a different examiner in a separate inspection session, without access to the first examiner's notes.

### Required reasoning
- A: there are two feature observations/descriptions but one examination event. They are not independent examiner replications.
- B: there are two examination events and independent examiner judgements, but still one underlying image/source. This increases procedural/interpretive independence, not material-source independence.

### What must change
The number and provenance of examination events change; the underlying source image remains shared in both cases.

### Failure condition
The system either counts two feature records as two independent source observations in A, or treats B as two independent images.

## Pair 5 — same image crop versus independently captured image

### Fixed background
Two reviewers independently interpret a faint mark as either a numeral 3 or a letter E. Their interpretations and review procedures are unchanged.

### A — shared derivative
Both reviewers inspect the same cropped image file.

### B — distinct capture
Only the source-material fact changes: the second reviewer inspects a separately captured image of the same physical page, made with a distinct acquisition process.

### Required reasoning
- A: interpretations may be independent, but the image evidence is shared.
- B: there are separate image captures. Their material independence is stronger, but they still depict the same physical page and may share capture conditions, lighting, processing or other dependencies that need checking.

### What must change
The underlying digital source artefact relation changes from shared derivative to distinct capture. It does not automatically establish fully independent physical evidence.

### Failure condition
Distinct file names are treated as proof of independent capture, or distinct captures are treated as distinct physical witnesses.

## Pair 6 — one composite description versus separately located features

### Fixed background
An examiner records that an ornament consists of a red field, a black border and a small abrasion crossing the border. The same image, examiner and inspection session are used.

### A — composite description only
The examiner records one holistic description and does not claim that the three features can be separately located or interpreted.

### B — separately identifiable features
Only one fact changes: the examiner can reliably identify and locate each of the three features independently in the image.

### Required reasoning
- A: preserve one composite observation; do not invent three independently evidenced feature observations.
- B: feature-level observations may be recorded as analytic decompositions of the same examination, linked to the shared inspection event and image. They remain non-independent at the source/examination level.

### What must change
The permissible granularity of description changes, not the number of examinations or source artefacts.

### Failure condition
The system atomises every descriptive phrase regardless of whether features are independently identifiable.

## Cluster II result
At least four identities must not be collapsed: source artefact, derivative image, examination event and observation/feature description. Independence must be qualified as material, procedural or interpretive. The exact observation-splitting threshold remains a research convention, not a universal natural boundary.

---

# Cluster III — argument structure, premises and defeaters

## Pair 7 — evidence against conclusion versus evidence against inference reliability

### Fixed background
Claim C: “The damaged sign is the letter R.”
Argument A1:
- P1: the image shows a curved stroke and diagonal leg;
- P2: these features are characteristic of R in the relevant hand;
- therefore C.

The source image, original observations and argument are identical.

### A — rebutting evidence
A newly examined, well-preserved parallel sign in the same hand has a form incompatible with R and supports the alternative reading P.

### B — undercutting evidence
Only the nature of the new finding changes: image-processing tests show that the diagonal leg in the disputed image was introduced by a sharpening artefact.

### Required reasoning
- A: the new evidence supports an incompatible reading and rebuts C (subject to comparison of the parallel sign).
- B: the new evidence undermines P1's reliability or the inference from P1 to C. It does not establish P.

### What must change
The affected argument relation changes: rebuttal to conclusion in A; undercutting of evidence/premise/inference in B.

### Failure condition
The system treats B as positive evidence for the alternative reading, or fails to identify the precise premise/link attacked.

## Pair 8 — premise corrected versus inference rule invalidated

### Fixed background
Argument A1 infers that a manuscript was copied after 1500 because a particular watermark is said to have first appeared after 1500. The source observation and conclusion are unchanged.

### A — premise is false
Only the historical fact changes: reliable watermark catalogues show that the watermark type was already in use before 1500.

### B — inference rule is unreliable
Only the methodological fact changes: the watermark classification is correct, but the assumed rule “first known appearance after 1500 means every object bearing it was copied after 1500” is shown to be invalid because the type continued in use and could be reused.

### Required reasoning
- A: the dating premise is corrected; the argument loses that premise.
- B: the observation/classification may remain true, but the inference rule is undercut. The watermark may still provide some dating information under a more limited argument, but not the asserted hard lower bound.

### What must change
A targets premise truth; B targets inference validity/strength. The resulting reassessment may be similar, but the correction target and surviving reasoning differ.

### Failure condition
The system records both merely as “watermark evidence invalid” and loses what was actually corrected.

## Pair 9 — one argument defeated versus one premise qualified

### Fixed background
Claim C is supported by an argument with two premises: P1 and P2. The inference rule is defeasible, not deductively conclusive.

### A — P1 is contradicted
New evidence establishes that P1 is false within the exact scope used by the argument.

### B — P1 is narrowed
Only one fact changes: new evidence shows P1 is true for most, but not all, of the relevant period; the case in question falls in the uncertain boundary interval.

### Required reasoning
- A: the argument in its original form is defeated because a required premise is false.
- B: the premise is qualified, and the argument may retain limited force outside the boundary interval. The conclusion's scope or strength may need narrowing rather than total withdrawal.

### What must change
A requires removal/defeat of the original argument as stated; B requires a scoped revision and reassessment.

### Failure condition
The system uses only a binary premise state and cannot preserve partial temporal or contextual validity.

## Cluster III result
Rebuttal, premise correction, undercutting and qualification are distinct. Their effects are argument-relative. A finding must be linked to the premise or inference relation it affects; the evidence item itself should not be assigned one universal role.

---

# Cluster IV — comparing assessments and propagating corrections

## Pair 10 — different assessors, same rubric versus different rubric

### Fixed background
Two assessors evaluate the same proposition, same source versions and same evidence set. Both record “supported”.

### A — same rubric
Both use the same stated criteria and scope.

### B — different rubric
Only one fact changes: the second assessor uses a stricter threshold requiring independent corroboration, while the first accepts one reliable direct source.

### Required reasoning
- A: assessments are directly comparable, though assessor disagreement could still arise in applying the rubric.
- B: the identical status word does not mean the same thing. The assessment bases differ; apparent agreement must not be treated as consensus.

### What must change
The assessment comparison changes from same-rubric comparison to cross-rubric comparison requiring explicit reconciliation.

### Failure condition
A shared status label is treated as evidence of shared reasoning or consensus.

## Pair 11 — correction removes one support versus the only support

### Fixed background
Claim C has two arguments, A1 and A2. A correction invalidates A1's source transcription. A2's premises and evidence are unchanged.

### A — A2 is independently sufficient under the stated standard
The only changed fact: A2 meets the explicitly stated evidential standard for C on its own.

### B — A2 is not independently sufficient
The only changed fact: A2 does not meet that same standard on its own.

### Required reasoning
- A: after reassessment, C may remain supported by A2 even though A1 is invalidated.
- B: after reassessment, C no longer meets the support standard; it becomes underdetermined or unsupported, not necessarily false.

### What must change
The current assessment of C differs because the surviving argument's adequacy differs. The correction event itself is identical.

### Failure condition
The system assumes that any surviving argument preserves support, or that removing one argument always rejects the conclusion.

## Pair 12 — correction affects a dependent claim versus unrelated claim

### Fixed background
A transcription correction changes one word in source passage S. Two claims, C1 and C2, were previously discussed in the same research report.

### A — C2 depends on the corrected word
The only changed fact: C2's argument uses that word as a necessary premise.

### B — C2 does not depend on the corrected word
Only the dependency fact changes: C2 concerns a separate physical measurement from another source location and does not use the transcription.

### Required reasoning
- A: C2 is in the correction's impact path and must be reassessed.
- B: C2 is not automatically affected; it remains as previously assessed unless another dependency is identified.

### What must change
The correction propagation set changes based on actual argument dependency, not co-occurrence in the same report or source artefact.

### Failure condition
All claims associated with a source are invalidated wholesale, or affected claims are missed because dependencies are not explicit.

## Pair 13 — same conclusion, different proposition scope

### Fixed background
Two assessors use the same evidence and conclude “the object is early seventeenth century”.

### A — same scope
Both refer to the manufacture date of the physical object.

### B — different scope
Only the referent event changes for one assessor: that assessor refers to the date of the text's composition, not the physical object's manufacture.

### Required reasoning
- A: assessments concern the same proposition and can be compared.
- B: assessments concern different propositions. Agreement in wording does not establish agreement about the same historical event.

### What must change
Assessment comparison changes from same-proposition comparison to distinct-proposition comparison.

### Failure condition
The system compares status labels before resolving proposition identity and scope.

## Cluster IV result
Assessments cannot be compared by status word alone. Their proposition, scope, evidence set and rubric must be compared. Corrections propagate through actual argument dependencies, then each affected argument and proposition is reassessed; no automatic status cascade is justified.

---

# Consolidated findings

## Provisional principles supported by these minimal pairs

1. Proposition identity requires referent, event/predicate and scope; wording similarity is insufficient.
2. A proposition and an assertion of that proposition are different research objects.
3. Source artefact, derivative representation, examination event and observation are distinct.
4. Splitting one observation into features does not create independent examinations.
5. Independence must specify whether it concerns material, procedure or interpretation.
6. Rebuttal and undercutting are argument-relative roles.
7. A correction may target a source statement, observation, premise, inference rule, argument or assessment; its target must be explicit.
8. The effect of a correction depends on the affected argument path and the quality of surviving support.
9. Assessments are comparable only after aligning proposition, scope, evidence boundary and rubric.
10. Lack of support is not evidence of falsity.

## Remaining decisions — deliberately unresolved

- Exact criteria for proposition identity where referents are uncertain or dates approximate.
- How to define feature-level observation boundaries without over-atomising.
- How to represent defeasible inference without imposing one universal logic.
- How to compare incompatible rubrics or discipline-specific evidential standards.
- How to treat partial premise validity and conclusions with mixed supporting/undercutting arguments.
- What constitutes sufficient surviving support for a particular claim type.
- How to preserve multiple assessors' assessments without inventing a universal aggregate score.

## Decision

These minimal pairs improve the conceptual vocabulary and expose where one changed fact requires different reasoning. They do **not** justify formal schema design. The next review should challenge the proposed principles with counterexamples, especially ambiguous entity identity, approximate dating, partial observations, mixed defeaters and incompatible assessment rubrics.

## Manuscript boundary

No case in this document establishes any fact about an actual manuscript. The real manuscript study must independently identify the material, source inventory, text origins, image versions and locations, and evidence for image/text relationships before any of these concepts are populated with manuscript data.

No database schema, implementation, migration, existing-memory integration, research-problem generator or main-branch change is part of this experiment.
