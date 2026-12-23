# HYPERVERSAL Millennium Compute Pipeline

## What the batch currently does

Run the implemented exploratory studies from one command:

```bash
hv5-millennium-run --seed 2026 --pvsnp-max-pigeons 8 \
  --maxcut-vertices 10 --maxcut-instances 3 \
  --output research/results/millennium_compute_batch.json
```

The runner currently executes:
- P vs NP: deterministic DPLL on pigeonhole CNF instances.
- Max-Cut reference study: Simulated Annealing and Tabu Search compared with exact enumeration on small weighted random graphs.

The shared data analyzer computes descriptive summaries, correlations, anomaly flags, and a canonical dataset digest over the resulting numeric records.

## Honest coverage

The registry includes all six open Millennium problems. Four tracks (Riemann, Navier-Stokes, Hodge, BSD, Yang-Mills — five domains when Max-Cut is treated as an auxiliary benchmark rather than a Millennium problem) are explicitly marked `not_implemented` until a validated domain-specific adapter exists. The Poincare Conjecture is recorded as solved historical reference.

The Max-Cut study is an algorithm benchmark, not a Millennium Prize problem. It is included as a useful research workload, not counted among the six open tracks. The current executed Millennium track is P vs NP; the other five open tracks remain unimplemented.

## GitHub automation

The companion Actions workflow runs the batch on pushes to this feature branch and on manual dispatch. It stores the complete JSON report as a GitHub Actions artifact. The report records seed, timestamp, method outputs, data analysis, and limitations.

## Reproducibility and interpretation

Use the workflow's exact commit SHA, Python version, seed, and artifact digest to reproduce a run. A changed timestamp does not imply a changed numerical result. Keep raw experiment outputs immutable.

All results are exploratory. This pipeline does not claim to solve P vs NP or any other Millennium problem. The next engineering work is to implement and independently validate domain-specific adapters for Riemann, Navier-Stokes, Hodge, BSD, and Yang-Mills.
