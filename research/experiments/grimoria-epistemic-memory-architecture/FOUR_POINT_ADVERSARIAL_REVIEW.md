# Adversarial review — four remaining cautions in the T0–T6 trace

**Target:** `COMPOSITE_STATE_TRANSITION_WALKTHROUGH.md`  
**Scope:** four targeted failure modes; synthetic reasoning only.  
**Verdict:** pass with qualifications. The trace is useful, but several formulations need tighter boundaries before it can be treated as unambiguous terminology.

## 1. Claim referents: which object and which event?

### Adversarial challenge
Take the sentence “the inscription dates the volume to the revised interval”. It can conceal several distinct referents:
- the physical object provisionally linked to C-A and C-B;
- the page or inscription-bearing component;
- the act of composing the text;
- the act of copying the surviving inscription;
- the binding or repair event;
- a later catalogue assertion about one of those events.

If the identity hypothesis changes, a claim about a catalogue record must not silently migrate to a candidate physical object. If the date target changes from copying to composition, an apparently stable interval may now concern a different event.

### Finding
**Pass with qualification.** The walkthrough repeatedly warns against transferring claims across unresolved identity and event boundaries. However, it does not enumerate the referent and event target for every proposition in the T6 ledger. “Date claim”, “letter-reading conclusion”, “production-layer claim” and “workshop attribution” are still broad labels.

### Required discipline
For every consequential claim in a future worked trace, state in ordinary language:
1. the referent (catalogue record, image set, page, physical-object candidate, text witness, or another entity);
2. the event or property being asserted (composition, copying, binding, repair, manufacture, attribution, visible shape, etc.);
3. the relevant time/place/component scope;
4. whether the claim is unconditional or conditional on an identity hypothesis.

Do not force a permanent entity merge merely to make the prose convenient. A conditional phrase such as “if C-A and C-B concern the same volume…” is preferable to a false precision.

### Failure test
If changing the candidate identity or event target leaves the wording of a claim unchanged when its meaning should change, the referent/scope is underspecified.

## 2. Image provenance and transformation history

### Adversarial challenge
The walkthrough says the T3 full-page image has documented provenance to the same photographed page as the T0 crop. What exactly establishes this?
- Is the crop derived from the same master file?
- Is it a separate capture of the same page?
- Is the page association based on a filename, catalogue label, visible features, capture log, or independent examination?
- Were rotation, rescaling, sharpening, colour correction, stitching or compression applied?
- Is the T4 multispectral comparison derived from the same capture session and which exact channel files?
- Does the calibration record apply to the whole image, selected channels, or only the region used in the comparison?

A source label alone cannot prove image lineage. A hash can establish byte identity against a known file, but cannot prove that the file depicts the claimed page or that the capture itself was accurate.

### Finding
**Partial pass.** The trace correctly separates crop, full-page view, raw channels, registration and derived comparison. It does not yet specify enough provenance detail to audit the asserted relationships among those representations.

### Required discipline
Keep distinct:
- physical page/object association;
- capture event and device/session;
- original file identity and integrity;
- derivative relationship (crop, resize, stitch, colour transform, registration);
- processing method/version and parameters;
- interpretive observation made from a particular representation.

Do not use “authentic raw image” as shorthand for “accurate depiction”. File integrity, capture provenance and representational accuracy are different questions.

### Failure test
If the full-page image were discovered to be a separate capture, or the crop were found to be derived from a different master, would the T3 claim of contextual continuity still hold? The trace must answer by evaluating the actual provenance and visual correspondence, not by inheriting the old label.

## 3. Measurement independence versus workshop attribution

### Adversarial challenge
PUB-2's measurements are said to have been independently collected. Can that fact be used to support the workshop attribution?

Not without a separate argument. Independent collection establishes at most something about the provenance of the measurements. It does not establish:
- that the measurements are accurate;
- that the measured property discriminates between workshops;
- that the measurements concern the same candidate object;
- that the comparison set is appropriate;
- that the measurements support the particular attribution proposition.

The phrase “one known attribution lineage plus separate measurement evidence” risks being read as a combined support package even though relevance is explicitly unresolved.

### Finding
**Pass with an important qualification.** The text says measurement relevance is not established, but the T6 summary could still invite readers to treat it as residual support for the attribution.

### Required discipline
Keep two argument paths separate:
- **Attribution path:** PUB-1's attribution assertion; PUB-2's copied attribution contribution; no second independent attribution witness.
- **Measurement path:** PUB-2's measurement records; independent collection within the documented procedure; accuracy, comparability and relevance to attribution remain separate open questions.

Only create a bridge argument between the paths if a stated method explains why the measured features bear on the workshop proposition. Until then, do not list measurements as support for attribution, even with a caveat.

### Failure test
Remove the workshop-attribution proposition from the case. If the measurements still stand as independently collected observations, their evidential identity should remain intact. Restore the attribution proposition: unless a justified bridge argument exists, the measurements must not change its support assessment.

## 4. Retrospective judgement and time-indexed knowledge

### Adversarial challenge
At T0, the researchers had not found the transfer ledger, calendar correction, full-page image, registration defect or notebook. At T6, the new evidence changes the current assessment. Does the account imply that the T0 researchers were careless or that their provisional assessments were already unjustified?

That would be hindsight bias. A later correction does not by itself show that an earlier conclusion was irrational given the evidence and standards available then.

The opposite error is also possible: preserving a historical assessment must not freeze it as currently justified after its basis has been defeated.

### Finding
**Pass with qualification.** The walkthrough preserves earlier states, but does not explicitly assess what was reasonably knowable at each time or distinguish:
- what the researcher knew;
- what was available but not yet found;
- what was not reasonably accessible;
- what standard of care or method applied at that time;
- what the current reviewer knows retrospectively.

### Required discipline
At each state, distinguish:
1. the evidence actually available to the researcher;
2. evidence reasonably discoverable under the stated search process;
3. the assumptions and method used;
4. the conclusion then warranted;
5. the current conclusion after later evidence.

A later correction should update current justification and record its impact. It should not automatically reclassify the earlier assessment as negligent or false. Such a judgement would require a separate argument about the earlier researcher's duties, access and method.

### Failure test
At T6, reconstruct the T0 view without using T1–T5 evidence. If the T0 assessment cannot be explained using only the T0 information, the trace has leaked hindsight into the historical state.

## 5. Cross-cutting interaction tests

| Adversarial change | What must be reconsidered | What must not change automatically |
|---|---|---|
| C-A/C-B later shown to be different objects | Claims transferring page, date or image properties across records | The original catalogue assertions and their historical provenance |
| Full-page image is a separate capture | Image-to-page linkage and whether it truly contextualises the crop | The crop's pixel content and the fact that the earlier reader saw that crop |
| Registration defect affects only one channel/region | Only derived comparisons and arguments using affected data | Unaffected channels/regions and raw file integrity |
| PUB-2 measurements prove accurate but not diagnostic of workshop | Measurement reliability may improve | Workshop attribution support |
| Notebook proves copying but its date/provenance is uncertain | Strength and timing of the dependency claim | The fact that PUB-2 contains the same attribution wording |
| New evidence was available at T0 but omitted from the search | Assessment of search adequacy at T0 | Automatic conclusion that the T0 substantive claim was false |

## 6. Verdict

The T0–T6 trace **passes the four-point adversarial review with qualifications**. It has not collapsed referents, image transformations, measurement independence or historical assessments into one generic uncertainty. However, it has not yet demonstrated complete claim-by-claim precision.

The most important tightening is to keep the measurement and attribution paths entirely separate until a bridge argument exists. The second is to make image lineage auditable rather than relying on labels such as “same photographed page”. The third is to make claim referents and dated events explicit. The fourth is to assess each historical state using only information available at that state.

## 7. Recommended next step

Do not design a schema yet. Add one compact adversarial amendment to the same synthetic case:
- split the PUB-2 measurement path from the workshop-attribution path;
- introduce one alternative image-provenance hypothesis;
- write three consequential claims with explicit referent and event scope;
- reconstruct the T0 assessment without T1–T5 knowledge.

Then review whether these amendments change any T6 conclusions. If they do, record the exact affected dependency; if they do not, explain why.

## 8. Boundary

All examples remain fictional. This review says nothing about a real manuscript. Actual manuscript content, text origins, image provenance and image/text relations must be established empirically before any manuscript information is represented in Grimoria.

No schema, implementation, migration, existing-memory integration, research-problem generator or `main` change is authorised.
