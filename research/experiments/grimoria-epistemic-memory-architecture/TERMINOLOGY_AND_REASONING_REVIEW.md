# Terminology and reasoning review — results and remaining ambiguities

**Status:** review of the working glossary, combined synthetic case and source-dependence study.  
**Decision:** terminology is more precise, but not yet sufficiently closed for formal data modelling.  
**Evidence basis:** invented scenarios only; no claims about real manuscripts or historical sources.

## 1. Review scope

Reviewed:
- `WORKING_GLOSSARY.md`
- `COMBINED_SYNTHETIC_CASE.md`
- `SOURCE_DEPENDENCE_STUDY.md`

The review asks whether the terms are used consistently across the documents, whether the combined example can be reasoned through without silently changing meanings, and whether source dependence is treated at an appropriate level of granularity.

## 2. What is now sufficiently distinguished for continued conceptual work

The documents consistently distinguish:

1. **Source artefact** from **source statement**: an artefact is the object; a statement is content presented by that object.
2. **Source statement** from **observation**: recording what a catalogue says is not the same as independently examining the underlying object.
3. **Observation** from **interpretation/claim**: a damaged sequence can be observed while its complete reading remains uncertain.
4. **Evidence item** from **argument**: evidence is used by a reasoned structure; a bare citation or support edge is not a complete argument.
5. **Claim** from **assessment**: the proposition remains distinct from an assessor's time- and scope-bound judgement.
6. **Workflow state** from **epistemic assessment**: review progress and evidential status are separate.
7. **Correction** from **adjudication**: correcting a premise or provenance relation does not itself settle every affected dispute.
8. **Publication-level dependence** from **contribution-level dependence**: one publication can be derivative for one claim and independent for another.
9. **Shared evidence** from **independent interpretation**: two reviewers can independently interpret the same underlying image without creating two independent images.

These distinctions are stable enough to use in further worked examples. They do not yet define a formal ontology.

## 3. Combined-case reasoning audit

### 3.1 Dates and scope

The example correctly separates composition from copy production. It avoids declaring contradiction based only on different dates.

**Still open:** “around 1470” and “around 1510” need explicit dating conventions and uncertainty ranges. The scenario assumes the provenance review correctly identifies what Catalogue A dates. In a real study, that review would itself require source evidence and independent assessment.

### 3.2 Alternative readings

The example correctly represents “maria” and “maris” as competing readings over one source region and one shared visual basis.

**Still open:** the example has not specified a transcription convention, character segmentation policy or threshold for deciding whether the readings are mutually exclusive. It also does not determine how contextual linguistic evidence should be weighed against visual evidence. Those choices must remain explicit rather than hidden in a single confidence value.

### 3.3 Partial source dependence

The example correctly distinguishes B's copied transcription from its independently repeated measurement.

**Still open:** the independence of B-O2 is conditional on the measurement really being performed from the source image, rather than copied from an unacknowledged measurement or shared dataset. The scenario states this caveat but does not yet test how evidence of measurement provenance would be established.

### 3.4 Correction impact

The example correctly removes the false independent-support premise from AR1 while preserving AR3 unless its own provenance is challenged.

**Still open:** no general rule has been established for whether a surviving argument is sufficient to maintain a conclusion. The answer depends on the claim, inference method, argument quality, defeaters and applicable research standard. The system should record reassessment rather than calculate a universal automatic status.

### 3.5 Adjudication

The example correctly treats date-scope resolution, transcription uncertainty and measurement assessment as separate outcomes.

**Still open:** adjudicator authority, independence, review procedure, appeal/reopening and standards for closure remain undefined.

## 4. Source-dependence audit

The four networks demonstrate that at least three different notions of independence must remain separate:

- **material independence:** whether underlying source material is distinct or shared;
- **procedural independence:** whether an observation or measurement was independently performed;
- **interpretive independence:** whether a judgement was independently reached.

A fourth useful distinction is **transmission independence**: whether the content derives from a common ancestor, intermediary or prior publication.

These dimensions can diverge. Two researchers may independently interpret one shared photograph (interpretive independence, but not material independence). Two publications may use different physical sources but copy the same attribution (material independence, but not independence of that attribution). A measurement may be performed independently while its calibration or dataset is shared.

The current glossary and source-dependence study support these distinctions, but the terms need to be applied to a specific evidence contribution and claim. A whole publication should not receive one permanent independence label.

## 5. Terminology issues still requiring resolution

1. **Claim vs proposition:** the glossary leaves open whether a proposition is content and a claim is an agent's assertion of it. This matters when several agents assert the same proposition independently.
2. **Observation granularity:** one visual inspection can yield multiple observations about separate strokes, or one composite observation about the whole region. A principled split rule is not yet defined.
3. **Evidence identity:** the same observation may support multiple claims; the same source statement may be transcribed by multiple reviewers. The model must distinguish the underlying evidence from each examination event.
4. **Argument identity and revision:** when one premise changes, is the argument revised, replaced or retained as a historical argument plus a new one? The history must preserve what reasoning was actually used at each time.
5. **Defeaters:** rebutting evidence and undercutting evidence are not interchangeable. The vocabulary needs worked examples before formalisation.
6. **Assessment pluralism:** multiple assessors may use different rubrics or scopes. A single “current status” could hide disagreement.
7. **Adjudication scope:** an adjudication resolves a question under a procedure and evidence boundary, not all related claims.
8. **Source-lineage uncertainty:** direct copying, common ancestry and parallel use of a shared dataset can be hard to distinguish. The model must preserve alternative lineage hypotheses.
9. **Dependence impact:** there is no universal quantitative rule for reducing evidential weight when sources are partially dependent. Do not invent one.

## 6. Verdict by exercise

| Exercise | Result | Decision |
|---|---|---|
| Working glossary | Useful and mostly internally consistent; several terms still open. | Continue refining; do not freeze as normative vocabulary. |
| Combined synthetic case | Reasoning is coherent at narrative level and preserves key distinctions. | Passes as a teaching/test case, not as proof of formal representability. |
| Source-dependence study | Shows why publication-wide independent/dependent labels are inadequate. | Core principle accepted for further study; operational assessment remains open. |

## 7. Decision gate

**Not ready for formal data modelling.**

The next useful step is not to add more entity names. It is to settle the remaining reasoning semantics with small counterexamples:

1. same proposition asserted independently by two agents versus one assertion copied by the second;
2. one observation split into multiple features versus one composite observation;
3. rebutting evidence versus undercutting evidence;
4. two assessors with different scopes and rubrics;
5. a correction that changes an argument but not the conclusion, versus one that removes its only support;
6. two competing source-lineage hypotheses that cannot yet be distinguished.

For each, state what is known, what is inferred, what remains unknown, and what would change the assessment.

## 8. Manuscript boundary and project limits

No synthetic example establishes the content, origin, dating, authorship, language or image/text relationship of a real manuscript.

The separate empirical manuscript study remains a prerequisite before mapping any manuscript content into an epistemic model. That study must establish the actual source inventory, text origins, image versions/locations and evidence for image/text relations.

This review authorises no formal schema, implementation, migration, existing-memory integration, research-problem generator, key deployment or change to `main`. PR #154 remains Draft. PRs #149 and #153 remain separate and unmerged.
