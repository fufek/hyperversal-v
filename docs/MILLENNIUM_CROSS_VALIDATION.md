# Millennium research: cross-validation protocol

## One program, six open problems

The registry tracks the six currently open Clay Millennium Prize Problems and the Poincare Conjecture, whose solved status is recorded separately. Each domain gets its own mathematical standards, exact data formats, and specialist review. Shared infrastructure must not erase domain-specific proof requirements.

## Result lifecycle

1. **Exploratory** — a numerical or symbolic observation.
2. **Candidate** — a result from one method family.
3. **Independently reproduced** — at least two genuinely distinct method families agree on the same recorded outcome.
4. **Proof submitted** — a complete proof artifact has been prepared for expert review.
5. **Expert accepted** — a result has survived independent mathematical scrutiny.
6. **Contradicted** — independent methods disagree; retain both artifacts and investigate.

The current cross-check helper emits candidate, independently reproduced, or contradicted. It deliberately cannot promote an experiment to proof-submitted or expert-accepted.

## Independence

Different random seeds, parameter settings, or renamed executables do not make a method independent. Record a method family describing the mathematical/numerical approach. Independence is a substantive research judgment and must be reviewed; the software's family labels are metadata, not an oracle.

## New hypotheses

A refined or newly discovered hypothesis receives a new ID, a parent ID, and an incremented version. Never overwrite the earlier hypothesis or its results. This preserves the history of failed ideas and allows later researchers to re-run each branch of reasoning.

## Required experiment record

Every result should preserve:
- problem track and hypothesis ID;
- method ID and method family;
- exact input/data hashes;
- source commit and software version;
- parameters, seeds, precision, and environment;
- raw output and its SHA-256;
- independent checker output;
- limitations and interpretation.

## Critical limits

Agreement between two computations is evidence, not proof. Floating-point calculations must not be described as certified interval results. Finite examples cannot prove a universal theorem. For a Millennium Prize claim, the proof must be complete, mathematically sound, and independently reviewed by experts. HYPERVERSAL must never label a problem solved merely because a benchmark passed.
