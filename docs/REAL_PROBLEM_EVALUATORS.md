# Real Problem Evaluators

This branch adds three deterministic classical benchmark adapters.

## Supported families

- **Max-Cut:** seeded randomized multi-start local improvement. Parameters are
  \`(restarts, local_steps)\`; objective is weighted cut value (higher is better).
- **0/1 Knapsack:** seeded randomized value-density construction followed by
  pair-flip local improvement. Parameters are \`(restarts, local_steps)\`.
- **Parallel Tempering:** classical Metropolis replica exchange on a finite
  Ising model. Parameters are \`(replicas, sweeps)\`; the adapter maximizes
  negative Ising energy (equivalent to minimizing energy).

Parallel Tempering reports local-spin and replica-swap acceptance rates. It is
a classical algorithm and does not use quantum hardware.

## Run

\`\`\`bash
hv5-benchmark-evolve --problem maxcut --seed 42
hv5-benchmark-evolve --problem knapsack --seed 42
hv5-benchmark-evolve --problem parallel-tempering --seed 42
\`\`\`

Or use \`python -m hv5.benchmarks.runner\` with the same arguments. Each
invocation writes a JSON report below \`research/autonomy/benchmarks/runs/\`
and an immutable history record. The controller promotes a data-only parameter
profile only after a strictly positive improvement on a separate confirmation
seed and a deterministic quality gate. Search, confirmation, and quality-gate
seeds are recorded.

## Scope and scientific limitations

The CLI uses small built-in demonstration instances so CI runs without
downloading datasets. It does not claim generalization to unseen instances,
superiority over established solvers, quantum advantage, or reproduction of
the imported legacy paper results. A scientific study needs versioned datasets,
multiple held-out instances/seeds, resource and timeout limits, baseline
algorithms, and statistical comparisons. One seed or a demonstration instance
is not a publishable benchmark.

Profiles are configuration data, not generated source code. There is no
self-modifying code, automatic merge, release, or deployment.
