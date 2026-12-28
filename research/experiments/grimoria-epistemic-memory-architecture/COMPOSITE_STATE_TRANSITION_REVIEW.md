# Critical review — T0–T6 composite state-transition walkthrough

**Reviewed document:** `COMPOSITE_STATE_TRANSITION_WALKTHROUGH.md`  
**Status:** conceptual review of a synthetic trace, not an empirical manuscript assessment.

## Overall result

**Pass with qualifications as a synthetic state-transition trace. Not ready for formal data modelling.**

The walkthrough preserves earlier states, distinguishes raw captures from derived transformations, scopes source dependence to contributions, and limits reassessment to explicit dependency paths. It is materially stronger than a static composite scenario.

The review does not certify that the distinctions are sufficient for all research situations. Several transitions still depend on assumptions that need to remain visible.

## Transition-by-transition review

### T0 — baseline

**Pass with qualification.**

The baseline correctly distinguishes unknown independence from confirmed independence and preserves separate specialist rubrics.

**Qualification:** “the transcription records” is only as strong as the provenance and fidelity of the transcription. The trace treats it as an available source representation, not a direct observation of the original inscription. That distinction should remain explicit in any future empirical study.

### T1 — object identity

**Pass with qualification.**

The transfer ledger raises the identity hypothesis without forcing a merge. The walkthrough correctly prevents automatic transfer of dates and image associations.

**Qualification:** a distinctive clasp repair and shelf marks may themselves be copied between catalogue records. The scenario acknowledges possible catalogue copying, but the evidential independence and provenance of the ledger's entries should not be assumed beyond what the fictional description establishes.

### T2 — calendar correction

**Pass.**

The original expression is preserved, the conversion is superseded as the preferred interpretation, and the radiocarbon result is not silently changed.

**Qualification:** the palaeographer's assessment is not necessarily affected merely because it includes a date. It is affected only if the assessment's actual rationale or proposition depends on the corrected conversion. The walkthrough states this condition correctly; a future detailed trace should name the exact premise.

### T3 — full-page image

**Pass with qualification.**

The full-page view changes the interpretation without pretending that the crop pixels changed or that a wider view is an independent physical examination.

**Qualification:** the new image's claim to depict the same photographed page needs a provenance chain (capture/session, file identity, crop derivation). The scenario says this is documented, but does not spell out what establishes it. The conclusion should remain conditional on that provenance.

### T4 — channel misregistration

**Pass.**

The trace separates raw channel captures, registration transformation, derived comparison and downstream inference. It correctly avoids labelling all of Evidence E invalid.

**Qualification:** a registration defect may affect some regions or channels more than others. The current scenario says the displacement is sufficient to undermine the specific comparison; it does not justify discarding every possible use of every channel. The walkthrough appropriately limits the impact to the affected comparison.

### T5 — source dependence

**Pass with qualification.**

The copying relation is scoped to the attribution contribution; separate measurements are not automatically invalidated.

**Qualification:** independent measurement provenance does not automatically make those measurements relevant to the workshop attribution. The walkthrough preserves this distinction. “Independently collected” should remain limited to the documented procedure and not be generalized to all of PUB-2.

### T6 — targeted reassessment

**Pass with qualification.**

The reassessment ledger is useful and explicitly avoids global status cascades.

**Specific correction needed for interpretation:** the row “PUB-2 measurements — independently sourced within documented procedure” is justified only to the extent the measurement sheets and instrument notes are authentic and complete in this synthetic scenario. It does not establish independence from every possible shared method, calibration, instrument, or prior measurement. The row's qualification should be retained whenever summarized.

**Potential overstatement to avoid:** “the workshop attribution support is reduced to one known attribution lineage plus separate measurement evidence” must not imply the measurement evidence supports the workshop attribution. The final column correctly says relevance is not yet established; summaries must preserve that caveat.

## Cross-cutting findings

1. **Historical truth vs current justification:** the walkthrough correctly preserves T0 and later states. It should not describe earlier assessments as “wrong” solely because they were superseded; some were reasonable given the then-available evidence.
2. **Evidence identity vs evidence role:** one item may be relevant to multiple arguments, but each use needs a specific inferential role and scope.
3. **Unknown dependency vs independence:** the T0 state correctly treats missing lineage as unknown. This is a key invariant.
4. **Transformation provenance:** date conversion, crop creation and channel registration must each retain their inputs, method/version and assumptions.
5. **Conditional object identity:** claims must state whether they concern catalogue records, image sets, or a candidate physical object. The walkthrough says this, but does not yet enumerate every proposition in that form.
6. **No universal sufficiency rule:** the trace does not define a universal threshold for when surviving support is sufficient. That is appropriate at this stage; the threshold is claim- and discipline-dependent.

## Six-difficulty coverage

| Difficulty | Preserved through transitions? | Review |
|---|---|---|
| Uncertain object identity | T0–T1 and downstream conditions | Yes, with provenance qualification |
| Approximate dates/calendars | T0–T2–T6 | Yes |
| Context-dependent image feature | T0–T3 | Yes, with image provenance qualification |
| Evidence with different argument roles | T0, T3–T4 | Yes |
| Incompatible assessment standards | T0–T2–T6 | Yes |
| Later-discovered source dependence | T0–T5–T6 | Yes, with contribution scope preserved |

## Verdict and next step

The T0–T6 trace is **coherent enough to pass this synthetic test with qualifications**. It demonstrates selective reassessment and historical preservation. It does not close the conceptual study and does not authorise a formal schema.

The next useful step is to challenge the trace with adversarial questions about:
- whether every claim has an explicit referent and event target;
- whether any reassessment is propagated too far or not far enough;
- whether the measurement evidence is accidentally allowed to support the workshop attribution;
- whether source and image provenance are treated as stronger than the fictional evidence warrants;
- whether any earlier assessment is retrospectively judged using information unavailable at the time.

Do not proceed to schema design merely because this one synthetic trace passes.

## Boundary

All material in the walkthrough remains fictional. This review makes no statement about a real manuscript. Empirical inventory, text-origin study and image/text relationship analysis remain prerequisites before manuscript data is introduced into Grimoria. No schema, code, migration, existing-memory integration, research-problem generator or `main` change is authorised.
