# Review of the minimal-pair study

**Status:** independent conceptual consistency check of `MINIMAL_PAIR_STUDY.md`.  
**Decision:** useful stress test; not a formal reasoning calculus and not ready for schema design.  
**No empirical manuscript claims.**

## 1. Method check

The study contains thirteen minimal pairs across the four requested clusters. For each pair, the review checked whether:
- the background remains fixed;
- one material fact changes between A and B;
- the required reasoning difference follows from that fact;
- the conclusion is not stronger than the evidence in the scenario;
- a failure condition is stated.

## 2. Pair-by-pair review

| Pair | Cluster | Review result | Main qualification |
|---|---|---|---|
| 1. Same/different event | Proposition identity | Pass | A contradiction also requires incompatible date intervals and matching calendar conventions; the pair states this condition. |
| 2. Date interval precision | Proposition scope | Pass | Nested intervals are not automatically equivalent propositions; the comparison must preserve precision. |
| 3. Entity identity | Proposition referent | Pass | Identity evidence itself needs provenance; names alone are insufficient. |
| 4. One/two examinations | Observation identity | Pass | Separate examiners are not automatically independent if they share notes or prior interpretations; the scenario excludes access to the first notes. |
| 5. Shared/distinct capture | Evidence identity | Pass with qualification | A distinct capture is not necessarily independent of the same physical page, lighting setup or processing pipeline. |
| 6. Composite/features | Observation granularity | Partial | “Can be independently located” is not a sufficient universal split rule; interpretive context may still be inseparable. |
| 7. Rebuttal/undercutting | Argument roles | Pass | A finding's role is relative to an argument and can be mixed; this is stated. |
| 8. False premise/invalid inference | Argument structure | Pass | A corrected premise may leave a weaker probabilistic argument; it need not make all use of the evidence worthless. |
| 9. Contradicted/qualified premise | Argument scope | Pass with qualification | A defeasible argument may retain partial force in both variants; the conclusion scope must be revisited. |
| 10. Same/different rubric | Assessment comparison | Pass | Same rubric does not guarantee same judgement; it only makes comparison more direct. |
| 11. Surviving argument adequacy | Correction impact | Pass | “Sufficient” is defined by a claim-specific stated standard, not a universal threshold. |
| 12. Dependent/unrelated claim | Correction propagation | Pass | Dependencies may be indirect; absence of a recorded edge is not proof of no dependency. |
| 13. Same/different proposition scope | Assessment identity | Pass | Event identity and referent resolution precede status comparison. |

## 3. Main findings

### 3.1 Proposition comparison
The study correctly demonstrates that wording and status labels cannot establish proposition identity. At minimum, the comparison must resolve subject/referent, event or predicate, temporal scope, precision and relevant qualifiers.

### 3.2 Evidence identity
The study usefully separates source artefact, derivative representation, examination event and observation. It also correctly avoids treating a new image file as proof of a new physical witness.

### 3.3 Argument structure
The study distinguishes evidence that supports an incompatible conclusion from evidence that weakens a premise or inference link. It also shows why the correction target must be explicit.

### 3.4 Assessments and corrections
The study correctly avoids automatic aggregation of assessors and automatic propagation of epistemic statuses. The affected arguments should be identified and reassessed before the proposition is reassessed.

## 4. Important caveats

1. **Independence is not binary.** Distinct examiners, captures or publications may still share sources, methods, calibration, informants or institutional data.
2. **No universal logic is implied.** Rebuttal, undercutting, qualification and defeasible inference are conceptual distinctions; the study does not prescribe one formal calculus.
3. **No universal support threshold is implied.** Sufficiency depends on the claim, discipline, evidence type and explicit assessment standard.
4. **No edge absence inference.** An unrecorded dependency does not establish independence.
5. **No automatic conclusion cascade.** A correction identifies a review obligation; it does not predetermine the new assessment.
6. **Minimal pair does not mean trivial case.** Some pairs expose hidden assumptions that themselves need evidence, such as event identity, independent capture or the validity of a watermark rule.

## 5. Verdict

The thirteen pairs are coherent enough to serve as a reusable conceptual test suite. They establish provisional principles but leave the hardest operational semantics open.

**Decision: continue conceptual review; do not begin formal data modelling.**

The next useful challenge is to introduce counterexamples where:
- subject identity is uncertain;
- date intervals are approximate or use different calendar systems;
- one visual feature cannot be interpreted outside its whole image context;
- the same evidence both rebuts one argument and undercuts another;
- assessors use incompatible standards that cannot be translated;
- a correction reveals a dependency that was previously unknown.

## 6. Manuscript and repository boundaries

All cases are synthetic. They do not establish manuscript contents, text origins, dating, provenance or image/text relationships.

The separate empirical manuscript study remains a prerequisite. No schema, code, migration, existing-memory integration, research-problem generator, or change to `main` is authorised by this study.
