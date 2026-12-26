# HV-COG-004 — Memory-aware cognitive continuity

Status: draft implementation slice, stacked on HV-COG-003.

## Cycle behavior

1. Verify and recall the existing memory ledger.
2. Index prior hypotheses and recorded experiment outcomes.
3. Compare current hypothesis IDs and supplied outcomes with prior outcomes.
4. Identify hypotheses with no result or an inconclusive result as unresolved.
5. Require an explicit reason when a new terminal outcome changes a previously recorded terminal outcome.
6. Append the new observation, hypotheses, supplied results, stance-change reflections, and a final cycle reflection.
7. Emit a next-research-plan proposal with execution_authorized=false.

The controller consumes an already prepared cognitive report. It does not generate hypotheses, call providers, retrieve evidence, or execute experiments. Experiment results must be supplied by an authorized external process and are treated as recorded claims, not verified truth.

## Memory semantics

History is append-only. A changed position is recorded as a new reflection containing the previous outcome, new outcome, and reason; earlier records are retained. The cycle ID prevents accidental duplicate application. Each append uses the expected prior head hash, but this remains a single-writer design and is not a transactional multi-process database.

## Unresolved work

A hypothesis with no result remains unresolved. An inconclusive result also remains unresolved. Only supports/contradicts are terminal for this bookkeeping layer; neither outcome establishes truth. Missing, stale, or contradictory evidence should lead to further review, not automatic resolution.

## Governance

The next plan is a proposal only. The module cannot authorize itself, run an experiment, change code, alter permissions, activate nodes, merge, publish, or deploy. Execution requires owner approval, a frozen protocol, explicit resource budget, and evidence/environment provenance.

## Limitations

This is not distributed synchronization, causal reasoning, a probabilistic belief system, or a proof engine. It does not authenticate evidence or authorship. Local hash-chain limitations from HV-COG-003 remain: whole-ledger rewrites can be re-hashed, and external anchoring, signatures, replication, encryption, and multi-writer coordination are future work.
