# HV-RESEARCH-003 — Budget-matched allocation benchmark

## Purpose

This benchmark compares four allocation policies under the same total resource budget:

1. Successive Halving: evaluate all candidates cheaply, then promote the strongest.
2. Equal allocation: divide the total budget evenly across every candidate.
3. Weighted prior ranking: select the highest pre-existing prior score and allocate the full budget to it.
4. Random selection: select one candidate using a recorded deterministic seed and allocate the full budget to it.

An oracle upper bound is also reported for analysis only. It uses full-budget outcomes to identify the best candidate and is not an executable policy.

## Budget accounting

For n candidates, Successive Halving uses per-candidate rung allocations 1, 2, 4, ... and promotes ceil(n / eta) candidates after each rung. Total cost is the sum of active candidate count multiplied by the rung allocation. The other policies receive exactly this total budget.

For four candidates and eta=2:
- rung 1: 4 candidates × 1 unit = 4;
- rung 2: 2 candidates × 2 units = 4;
- rung 3: 1 candidate × 4 units = 4;
- total = 12 units.

Equal allocation therefore gives 3 units to each candidate; prior and random selection give 12 units to one candidate.

## Early-elimination diagnostic

The benchmark reports candidates eliminated by Successive Halving whose supplied score at the full total budget exceeds the selected finalist's score at its allocated budget. This is a warning diagnostic, not proof that the algorithm is generally biased. It is designed to expose delayed-bloomer profiles that look weak at early rungs but improve later.

## Data and interpretation

The function consumes caller-supplied score profiles at the required budgets. It does not generate live measurements or execute experiments. Synthetic fixtures are useful for validating accounting, deterministic behavior, and failure modes, but cannot establish empirical superiority.

For a real study, preregister candidate sets, score definitions, resource units, seeds, and evaluation conditions. Preserve all outcomes, including eliminated candidates, failures, and inconclusive runs. Repeat across independent seeds and problem families. Report per-instance results and uncertainty, not only aggregate winners.

The oracle upper bound is intentionally hindsight-based and must never be presented as a deployable strategy. Weighted prior ranking uses supplied prior scores, which must be fixed before observing the benchmark outcomes.

## Governance

The benchmark is analytical only. It does not start experiments, allocate real compute, modify the decision engine's weights, approve spending, inherit configuration, change permissions, merge, or deploy.
