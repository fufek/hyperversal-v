# Boundary-case review — cases 13–18

**Status:** conceptual review of six synthetic cases.  
**Decision:** the vocabulary can describe the six situations without major category collapse, but operational reasoning rules remain incomplete.  
**No manuscript findings:** all examples are invented.

## 1. Overall result

The six cases successfully expose distinctions that were only implicit in the earlier glossary and worked example:

- assertion identity versus proposition identity;
- examination event versus feature-level observations;
- rebuttal versus undercutting;
- assessment scope and rubric;
- local argument defeat versus conclusion-level reassessment;
- observed similarity versus competing source-lineage hypotheses.

The working vocabulary is therefore adequate for further conceptual testing. It is not yet a formal ontology, a decision procedure or a data schema.

## 2. Case-by-case review

### Case 13 — independent assertion versus copying
**Result: Pass with a qualification.**

The case distinguishes a proposition from individual assertion events and their evidence lineages. It correctly prevents a copied publication from being counted as an independent evidential root.

**Qualification:** two genuinely independent assertions do not automatically provide two independent confirmations. Both may rely on the same underlying record, common informant, dataset or institutional catalogue. Independence must be traced beyond the immediate publication and scoped to the particular evidence contribution.

### Case 14 — feature observations versus composite observation
**Result: Partial.**

The case correctly preserves one examination event and one underlying image while allowing feature-level descriptions. It avoids multiplying independent inspections by splitting a record.

**Unresolved:** the proposed split rule is provisional. Feature granularity is task-dependent: a feature may be independently located but only interpretable in its surrounding visual context. A composite description may contain several claims rather than one observation. The boundary between observation and interpretation needs more examples.

### Case 15 — rebuttal versus undercutting
**Result: Pass with a qualification.**

The case correctly distinguishes evidence for an incompatible conclusion from evidence that weakens a premise or inference link. It also correctly avoids treating an undercutter as proof of the alternative reading.

**Qualification:** one finding can play more than one role in different arguments. The role is not an intrinsic property of the evidence item; it is relative to a particular argument and inference. “Evidence role” must therefore be recorded with the argument context.

### Case 16 — different assessors and scopes
**Result: Partial.**

The case correctly preserves two assessments with different scopes and rubrics rather than forcing one status.

**Unresolved:** “early seventeenth century” is not semantically stable until the date interval, calendar convention and uncertainty treatment are explicit. Reviewer B's broader conclusion does not necessarily subsume A's narrower question. A synthesis needs a rule for whether two propositions are equivalent, overlapping, nested or incomparable.

### Case 17 — correction and surviving support
**Result: Pass with a qualification.**

The case correctly distinguishes:
- an argument losing one premise;
- a conclusion retaining a separate argument;
- a conclusion losing its only current support;
- lack of support versus evidence of falsity.

**Qualification:** the existence of a surviving argument is not enough to maintain a supported assessment. The argument must itself be reevaluated for validity, relevance, independence, scope and defeaters. No universal numerical threshold is justified.

### Case 18 — competing lineage hypotheses
**Result: Pass.**

The case correctly distinguishes observed textual similarities from inferred transmission history. It preserves H1 and H2 without forcing a directed copying edge or silently treating unknown lineage as independence.

**Qualification:** alternatives may not be exhaustive. A third hypothesis, shared later correction or contamination could emerge. The set of hypotheses must remain open to revision.

## 3. Cross-case semantic findings

### 3.1 Proposition and assertion
A useful provisional distinction is:
- **proposition:** the content that can be true or false (or otherwise assessable);
- **assertion:** an act by an agent/source presenting that proposition as the case.

“Claim” remains ambiguous. It may refer to a proposition under consideration, an attributed assertion, or both. Until the vocabulary is stabilised, documents should use “proposition” for content and “assertion” for the act, reserving “claim” only with an explicit sense.

### 3.2 Examination event and observation
An examination event is the act/process of inspecting a source. It may produce several observations and interpretations. One observation may describe several features, but splitting it must not create artificial independence. Feature decomposition is an analytical choice, not a claim that several independent examinations occurred.

### 3.3 Argument-relative evidential roles
Rebuttal and undercutting are relations between evidence and a particular argument/conclusion structure. The same item can rebut one argument, undercut another, and be irrelevant to a third.

### 3.4 Assessment comparison
Assessments should not be compared until their proposition identity, scope, units, date conventions, evidence boundary and rubric are aligned. If these cannot be aligned, the assessments may be complementary or incomparable rather than contradictory.

### 3.5 Correction propagation
Corrections should trigger review of dependency paths, not automatic cascades of epistemic statuses. The affected arguments are identified first; each is reassessed; then each proposition is reassessed using the surviving argument set and defeaters.

### 3.6 Uncertain provenance
A source-lineage hypothesis is an inference supported by observations, not a raw fact. Competing hypotheses and missing evidence must remain visible. Unknown dependence is neither proven dependence nor proven independence.

## 4. Updated decision table

| Case | Result | Main reason |
|---|---|---|
| 13 | Pass with qualification | Assertion and proposition are distinguished; common antecedents still need tracing. |
| 14 | Partial | Observation granularity and composite descriptions need a sharper rule. |
| 15 | Pass with qualification | Rebuttal/undercutting are argument-relative; one item can have multiple roles. |
| 16 | Partial | Proposition equivalence and scope comparison need explicit semantics. |
| 17 | Pass with qualification | Correction impact is local; surviving arguments still require reassessment. |
| 18 | Pass | Competing provenance hypotheses can remain unresolved. |

**Count:** 4 pass with qualification, 2 partial, 0 full failures.

## 5. What can be treated as provisional vocabulary

The following distinctions are sufficiently stable for continued research:
1. proposition vs assertion;
2. source artefact vs source statement;
3. examination event vs observation vs interpretation;
4. evidence item vs argument;
5. rebutting vs undercutting role, relative to an argument;
6. assessment vs workflow state;
7. correction vs adjudication;
8. source similarity vs lineage hypothesis;
9. material, procedural and interpretive independence;
10. absence of support vs evidence of falsity.

These are provisional conceptual commitments, not field definitions for a database.

## 6. Remaining blockers before formal modelling

1. **Claim terminology:** settle whether “claim” is a proposition, an assertion, or a proposition under active assessment.
2. **Observation granularity:** specify when feature decomposition is justified and how composite observations preserve context.
3. **Proposition identity and comparison:** define when two differently worded propositions are identical, overlapping, nested, incompatible or incomparable.
4. **Temporal semantics:** handle approximate intervals, calendars, event identity and different date targets.
5. **Argument structure:** define premises, assumptions, inference links, rebutters, undercutters and defeaters without pretending to have a universal logic.
6. **Assessment pluralism:** compare assessors with different rubrics and evidence scopes without forcing a single status.
7. **Correction propagation:** specify how corrections mark affected arguments for review while preserving earlier assessments.
8. **Lineage alternatives:** preserve non-exhaustive competing hypotheses and uncertainty about shared ancestors/intermediaries.
9. **Evidence dependence:** trace shared data, common informants, calibration, derivative images and hidden intermediaries.
10. **Adjudication standards:** define authority, procedure, scope, reopening and appeal without treating adjudication as truth.

## 7. Recommended next step

Do not begin schema design yet. Run a focused semantic pass on three unresolved clusters:

- proposition identity and scope comparison (including approximate dates and different referents);
- observation granularity and evidence identity (including multiple reviewers of one image);
- argument revision and defeaters (including a correction that removes a premise but leaves an argument partially intact).

For each cluster, write a minimal pair of examples where changing one fact must change the representation or assessment. Record unresolved choices rather than silently selecting one.

## 8. Manuscript and repository boundaries

These cases are entirely synthetic. They do not establish the content, textual origins, dating, authorship, provenance or image/text relationships of any actual manuscript.

The separate empirical manuscript study remains a prerequisite before mapping real manuscript evidence into Grimoria. It must first establish what the source material contains, where its texts originate and how images relate to text, using inspectable source evidence.

This review authorises no formal schema, implementation, migration, existing-memory integration, research-problem generator or change to `main`. PR #154 remains Draft; PRs #149 and #153 remain open and unmerged.
