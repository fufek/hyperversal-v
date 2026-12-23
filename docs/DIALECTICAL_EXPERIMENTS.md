# Dialectical experiment orchestration

The dialectical experiment runner connects the structured A30 argument/evidence model
to two existing bounded research tracks.

## Run

```bash
hv5-dialectic-experiment --track all --seed 20261223 \
  --maxcut-vertices 10 --maxcut-instances 4 \
  --min-pigeons 2 --max-pigeons 7 \
  --output research/dialectics/experiment.json
```

Choose `--track maxcut` or `--track pvsnp` to run one line only. Output files use
exclusive creation so an existing evidence record is never overwritten.

## Max-Cut dialectical question

The runner compares simulated annealing and tabu search on the same seeded weighted
random graph instances against exact enumeration. It records both empirical hypotheses,
the observed mean-relative-gap outcome, the configuration and the full per-instance
report. A tie is a valid outcome. Different iteration budgets and the limited random
graph family are explicit limitations. This cannot establish universal superiority.

## P vs NP dialectical question

The runner tests whether the existing DPLL implementation matches the expected UNSAT
classification on bounded pigeonhole formulas. The antithesis is a disagreement on at
least one tested instance. This is a finite implementation check only. It is not a
complexity lower bound, does not distinguish P from NP, and currently emits no
independently checked UNSAT proof certificates.

## Evidence and interpretation policy

The output embeds the original experiment reports, structured thesis/antithesis cases,
falsification plans and a SHA-256 digest of the embedded experiment data. The digest
detects later byte-level changes only; it does not authenticate sources or establish
scientific truth. Preserve failed, tied and inconclusive results. Independent solver
cross-checks, proof-certificate validation, broader graph families and preregistered
multi-seed comparisons are planned next steps.

The runner does not select a winner by rhetoric or number of arguments. It reports
only the result justified by the declared finite experiment and keeps wider claims
unresolved.
