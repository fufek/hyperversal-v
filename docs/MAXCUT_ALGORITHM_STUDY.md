# HYPERVERSAL Max-Cut Algorithm Study

## Research question

How closely do two seeded classical metaheuristics approach exact weighted
Max-Cut optima on small random weighted graphs under fixed evaluation budgets?

## New algorithms

1. **Simulated annealing (SA):** one-bit neighbourhood moves, geometric
   temperature cooling, Metropolis acceptance for downhill moves, and
   best-so-far retention.
2. **Tabu search:** one-bit neighbourhood scan, bounded tabu tenure, and
   aspiration when a tabu move improves the global best.

Both maximize the same weighted cut objective. They accept an objective
callable, use an explicit seed, validate finite scores, and return the best
candidate plus evaluation counts.

## Experimental design

The study generator creates weighted Erdos-Renyi instances with fixed edge
probability 0.35. Each instance has an explicit seed and is solved exactly by
enumerating all binary partitions. SA and tabu search are run with independent
derived seeds. Quality is measured by absolute and relative optimality gap,
plus exact-optimum hit count. Evaluation counts are reported separately.

The default study uses five 14-vertex instances. The exact solver is capped at
20 vertices because its cost grows exponentially. The report intentionally
omits wall-clock runtime to keep the primary result reproducible across
machines; runtime studies should use a controlled runner and repeated trials.

## Run

\`\`\`bash
hv5-maxcut-study --vertices 14 --instances 5 --seed 2026
\`\`\`

The default output is
\`research/results/maxcut_exact_reference.json\`. To run a quick smoke study:

\`\`\`bash
hv5-maxcut-study --vertices 8 --instances 2 --seed 41 \\
  --annealing-iterations 100 --tabu-iterations 50 \\
  --output /tmp/maxcut-study.json
\`\`\`

## Interpretation and limitations

This is an initial controlled computational study, not a peer-reviewed result.
Small random graphs do not establish performance on industrial graphs. Exact
enumeration gives a trustworthy reference only within the configured size
limit. Neither algorithm is claimed to dominate the other or state-of-the-art
solvers. Every reported result is a classical computation; no quantum hardware
or quantum advantage is involved.
