# Critical review of the six counterexample studies

**Status:** conceptual adversarial review of `COUNTEREXAMPLES_SIX_DIFFICULTIES.md`.  
**Decision:** all six counterexample groups expose genuine limitations in simplistic representations; none supports formal schema design yet.  
**Evidence boundary:** synthetic scenarios only.

## 1. Review method

For each group, this review asks:
- does the counterexample actually challenge the tempting rule?
- is the changed fact isolated enough to identify the reasoning change?
- does the required conclusion follow, or does the example overstate it?
- what alternative explanation or missing evidence remains?
- does the case preserve uncertainty rather than replacing it with a new unsupported certainty?

## 2. Findings

### 2.1 Uncertain object identity
**Result: Pass with qualification.**

The examples correctly show that different labels can identify one object, a reused label can refer to different objects, and missing transfer evidence can leave identity unresolved.

**Qualification:** an identity hypothesis is not itself a claim about a fixed entity alone; it may be a relation between descriptions or records across time. When identity is uncertain, downstream claims should be conditional or refer to candidate referents. A later merge/split must preserve earlier assertions about how the object was identified at that time.

### 2.2 Approximate dates and calendars
**Result: Pass with qualification.**

The cases correctly show that calendar conversion and year-start conventions are substantive assumptions, not display formatting. They also show that overlapping approximate intervals do not guarantee equivalent evidence.

**Qualification:** dates need not always be reducible to numeric intervals. Some sources express liturgical, regnal, seasonal or event-relative dates. Conversion may be impossible or only partially constrained. The model must preserve the original expression and the conversion argument separately.

### 2.3 Context-dependent image features
**Result: Pass.**

The examples correctly distinguish a localised pixel region from an independently interpretable observation. They also show that different crops can create apparent disagreement by hiding relevant context.

**Qualification:** “whole image” is not always the right context boundary. Relevant context may be a line, page layout, facing page, binding structure, spectral channel or comparison image. Context must be justified by the interpretive question, not assumed to be the entire image.

### 2.4 Evidence with multiple argumentative roles
**Result: Pass with qualification.**

The cases correctly show that evidence roles are argument-relative and can be mixed. A calibration defect may undercut a comparison without proving an alternative reading.

**Qualification:** distinguish the validity of the raw observation from the validity of a derived comparison. A misregistered channel does not necessarily invalidate the captured channel data; it invalidates particular spatial comparisons or inferences. The argument should identify the exact transformation or link affected.

### 2.5 Incompatible assessment standards
**Result: Pass.**

The examples correctly reject averaging or translating discipline-specific outcomes without a justified bridge. They also distinguish assessments of handwriting from assessments of the whole codex.

**Qualification:** standards may be partially commensurable for a narrower shared question even if their overall purposes differ. Comparability should be established proposition by proposition, not declared globally impossible.

### 2.6 Dependencies discovered later
**Result: Pass with qualification.**

The examples correctly show that a newly discovered intermediary can make one contribution derivative while leaving a separate measurement independent. They also preserve prior assessments as historical records while requiring reassessment.

**Qualification:** discovering a copying relation does not prove that the copied assertion is false; it changes the number and provenance of independent support paths. The original source may still be reliable. The dependence itself can also be uncertain or contested.

## 3. Cross-cutting issues

1. **Identity is temporal and evidential.** A record's current entity assignment must not erase the historical assignment or uncertainty that existed when an assessment was made.
2. **Normalisation is an inference.** Calendar conversion, image registration, transcription expansion and entity reconciliation should preserve source expressions and the reasoning used to normalise them.
3. **Context is question-relative.** The relevant visual or documentary context must be stated, not silently inherited from a crop or file boundary.
4. **Evidence roles are relational.** The same evidence may play different roles in different arguments; the role is not a permanent property of the evidence item.
5. **Comparability is local.** Two rubrics may be incomparable for a broad question but partly comparable for a narrower proposition.
6. **Dependence affects support paths, not truth directly.** Derivation changes independence and provenance; it does not by itself falsify the repeated statement.
7. **New information creates review obligations, not predetermined outcomes.** A correction or dependency discovery should trigger reassessment of affected arguments, not an automatic change of conclusion.
8. **Unknown must remain typed.** Unknown identity, unknown lineage, unavailable evidence and unexamined context are different epistemic gaps.

## 4. Decision table

| Difficulty | Result | Main surviving caveat |
|---|---|---|
| Object identity | Pass with qualification | Identity can be uncertain, temporal and relation-based. |
| Dates/calendars | Pass with qualification | Some date expressions are not reducible to numeric intervals. |
| Image context | Pass | Context is question-relative, not always the whole image. |
| Argument-relative evidence roles | Pass with qualification | Separate raw observation from transformed comparison/inference. |
| Incompatible standards | Pass | Partial comparability may exist for narrower propositions. |
| Later-discovered dependence | Pass with qualification | Dependence changes support independence, not truth by itself. |

## 5. Updated conceptual principles

The six provisional principles survive, but should be sharpened:

- Preserve alternative identity and lineage hypotheses; retain historical entity assignments and assessments.
- Preserve original date expressions, calendar conventions and conversion arguments; do not silently normalise.
- Record the context required for interpretation, which may extend beyond a local crop but need not be the whole image.
- Attach evidential roles to argument premises/inference links and distinguish raw observations from derived comparisons.
- Compare assessments only for propositions with aligned scope; use an explicit bridge for cross-disciplinary synthesis.
- When dependence is discovered, revise provenance and support independence, then reassess affected arguments; do not infer falsity or cascade statuses automatically.

## 6. Verdict

The counterexamples improve the conceptual framework by showing that uncertainty, context, scoped relations and revision are fundamental, not peripheral.

**Decision: continue conceptual research; do not design a formal schema.**

The next worthwhile step is to test whether these principles can describe one scenario with several simultaneous uncertainties without collapsing them: uncertain object identity, non-convertible date expression, context-dependent image interpretation, mixed argument roles, incompatible assessments and a later-discovered source dependency. The exercise should explicitly allow “cannot currently determine” as an outcome.

## 7. Manuscript and repository boundaries

All cases are synthetic. They establish no facts about a real manuscript, its contents, textual origins, dates, provenance or image/text relationships.

The separate empirical manuscript study remains a prerequisite before any real manuscript content is mapped into Grimoria.

No schema, implementation, migration, existing-memory integration, research-problem generator or change to `main` is authorised.
