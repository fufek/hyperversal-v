# Independent review — composite six-difficulty case

**Status:** adversarial conceptual review of `COMPOSITE_SIX_DIFFICULTIES.md`.  
**Decision:** evaluate whether the scenario keeps six uncertainties distinct while allowing their dependencies to interact.  
**Evidence boundary:** synthetic case only; no empirical manuscript claims.

## 1. Review method

The review asks:
1. Are all six difficulties genuinely present in one coherent scenario?
2. Are their scopes and evidence bases distinguishable?
3. Does the scenario accidentally assume the answer to an unresolved question?
4. Are later discoveries propagated only along justified dependency paths?
5. Can a reader identify what remains unknown without reducing everything to a single uncertainty label?

## 2. Findings

### 2.1 Object identity

**Result: Pass with qualification.**

The case distinguishes catalogue labels, physical objects and image sets. It correctly refuses to treat catalogue association as proof that two image sets depict the same volume.

**Remaining ambiguity:** the scenario should not let the phrase “the Grey Codex” silently become a stable entity identifier. Until identity is resolved, claims must be scoped to a catalogue description, a particular image set, or a conditional candidate object. The scenario states this principle, but a future worked trace should demonstrate it claim by claim.

### 2.2 Date expressions and calendars

**Result: Pass with qualification.**

The case preserves the original regnal/feast expression and separates it from the Gregorian conversion. It also distinguishes a radiocarbon range from a calendar-derived interval.

**Remaining ambiguity:** the radiocarbon report's dated material, calibration curve, reservoir effects and relation to the proposed event are not specified. This is acceptable for a stress test only if the conclusion remains “not yet comparable”; no combined date estimate may be inferred from the scenario as written.

### 2.3 Context-dependent image feature

**Result: Pass.**

The case distinguishes a visible region, an image crop, the full-page context and an interpretation of the mark. It correctly allows a region to be localised while its meaning remains context-dependent.

**Remaining ambiguity:** image version provenance and processing history are not fully described. The scenario must not treat IMG-A, its crop and the multispectral comparison as interchangeable representations. The current text flags this distinction, but a detailed trace would need exact parent-child and transformation provenance.

### 2.4 Evidence with multiple argumentative roles

**Result: Pass with qualification.**

Evidence E is explicitly assigned different roles in two arguments, and the scenario separates raw channel captures from registration and comparison.

**Remaining ambiguity:** the wording “E may rebut” is conditional on the wider image actually showing continuity with the border; that observation is not yet established in the initial state. The initial state should therefore record a possible role, not an active rebuttal. Similarly, a registration defect undercuts a particular comparison only if the affected channels are required by the inference.

### 2.5 Incompatible assessment standards

**Result: Pass.**

The case avoids treating palaeographic and conservation assessments as scores on one scale. It allows them to be complementary without pretending they are directly comparable.

**Remaining ambiguity:** each assessment must be attached to a precise proposition. “Compatible with the proposed period” is too broad unless the dated event, object candidate and interval are named. The case recognises this but does not yet supply the final proposition definitions.

### 2.6 Later-discovered source dependency

**Result: Pass with qualification.**

The case correctly scopes the copying relation to the attribution contribution in PUB-2 while leaving independently obtained measurements potentially independent. It preserves the earlier assessment as history and calls for targeted reassessment.

**Remaining ambiguity:** the notebook must establish the actual copying path and the provenance of the measurements. Until then, “appear to have been made independently” remains a hypothesis, not a finding. Dependence may also be partial or contested.

## 3. Cross-cutting issues

The scenario does not collapse the six uncertainties into one status, but it exposes four further requirements:

1. **Conditional referents:** claims about an unresolved object identity must explicitly state whether they concern a record, an image set, a candidate physical object, or a conditional identity hypothesis.
2. **Transformation provenance:** date conversion, image cropping, image registration and catalogue paraphrase are transformations or interpretations with their own inputs and assumptions.
3. **Argument state versus evidence state:** an evidence item can remain valid while a comparison or inference using it becomes unreliable. Corrections must target the affected layer.
4. **Temporal reassessment:** the discovery of new evidence changes what is justified now, but does not erase what an earlier researcher knew or reasonably concluded at the earlier time.

## 4. Interaction test

| Interaction | Required handling | Review result |
|---|---|---|
| Uncertain object identity × date | Do not transfer a date from one candidate object to another without an identity argument. | Pass with qualification |
| Date conversion × specialist assessments | Assessments must name the event and preserve calendar assumptions. | Pass with qualification |
| Image context × argument roles | A crop may support one premise while omitting context that undercuts it. | Pass |
| Image registration × raw evidence | Preserve captured channels; qualify or reject only derived comparisons/inferences affected by misregistration. | Pass |
| Source dependence × assessments | Remove duplicated independence from the affected support path, then reassess; do not infer falsity. | Pass |
| Object identity × source dependence | A publication may describe a catalogue record without establishing identity of the physical object. | Pass with qualification |

## 5. Verdict

**The composite case is coherent enough to serve as a stronger conceptual test, but it does not close the research phase.**

The six uncertainties can be kept distinct in prose. However, the case still needs a fully worked state-by-state trace before any claim of unambiguous representation is justified. In particular:
- define the referent of each claim at each stage;
- keep the initial state separate from later discoveries;
- label conditional argument roles as conditional;
- do not combine date evidence whose target event and uncertainty model are not aligned;
- distinguish confirmed copying from hypothesised measurement independence.

The next useful test is not a schema. It is a **state-transition walkthrough** of this same scenario:
- T0: initial evidence and provisional assessments;
- T1: identity evidence arrives;
- T2: calendar assumption is corrected;
- T3: full-page image changes the interpretation of the mark;
- T4: registration defect is discovered;
- T5: source dependency is confirmed;
- T6: targeted reassessment records what changed and what did not.

At every transition, preserve both the prior assessment and the new assessment, and state why each affected or unaffected argument is treated that way.

## 6. Manuscript and repository boundary

All entities, texts, dates, images, assessments and publications in the scenario are fictional. Nothing in this review is a finding about a real manuscript.

The empirical manuscript study remains a prerequisite before any actual manuscript data is introduced into Grimoria.

No schema, implementation, migration, existing-memory integration, research-problem generator or `main`-branch change is authorised by this review.
