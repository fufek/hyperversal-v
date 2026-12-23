# P vs NP workbench: initial reproducible experiment

## Experiment

We encode the pigeonhole principle PHP(n) as CNF: n pigeons, n-1 holes, every pigeon in at least one hole, and no hole contains more than one pigeon. Each formula is unsatisfiable by the pigeonhole principle.

A transparent deterministic DPLL solver is included with unit propagation, pure-literal elimination, and maximum-occurrence branching. The study records formula size and solver decisions, propagations, and conflicts.

## Run

```bash
hv5-pvsnp-study --min-pigeons 2 --max-pigeons 7
```

The report is written to `research/results/p_vs_np_pigeonhole_dpll.json`.

## Meaning

This is a sanity-checked computational baseline for a known UNSAT family. It is not a proof of P != NP, not a lower bound for general SAT algorithms, and not a proof-complexity theorem. The DPLL solver does not emit independently checkable proof certificates yet. The next research milestone is a proof-producing solver plus a small independent certificate checker, followed by resolution size/width experiments.
