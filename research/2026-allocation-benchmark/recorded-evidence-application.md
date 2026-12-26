# Application of the allocation benchmark to recorded HYPERVERSAL evidence

## Source and provenance

This retrospective audit uses the archived GitHub Actions artifact:

- Workflow run: `51950373761`
- Artifact: `hyperversal-dialectical-run-51950373761-1`
- Artifact ID: `17911944342`
- Study seed: `20261226`
- Embedded evidence digest: `3c8fbd4cf8f237ae1f136ebf4cf330d9f83cba3ab6887f78adf664b0f3726216`

The artifact was downloaded from the run's artifact endpoint and its `experiment.json` was inspected. The archive is a single recorded run, not a multi-seed benchmark corpus.

## What the recorded Max-Cut data says

The run contains four weighted Erdős–Rényi graphs with 10 vertices each. The recorded mean relative gaps are:

| Method | Mean relative gap | Exact-optimum hits | Objective evaluations per instance |
|---|---:|---:|---:|
| Simulated annealing | 0.0222823 | 3 / 4 | 501 |
| Tabu search | 0.0000000 | 4 / 4 | 1,501 |

Tabu search has the lower observed gap on this fixed sample. However, it was given approximately three times as many objective evaluations per instance. The comparison is therefore not budget-matched and cannot establish that tabu search is more efficient or intrinsically superior.

The report itself records the limitations: four small graphs, one seed family, unequal iteration/evaluation budgets, and no representativeness claim. This dataset has no per-candidate learning curves at common intermediate budgets and no repeated independent seed runs. Consequently, it cannot populate the multi-rung score profiles required to compare Successive Halving fairly with equal allocation, weighted-prior selection, and random selection.

## What the recorded P vs NP exploratory data says

The run contains six pigeonhole instances (2 through 7 pigeons). The DPLL result matched the expected UNSAT classification on all six. This is one finite solver run. The archived records explicitly state that no proof certificates were emitted or independently checked in that run. It is not a measure of candidate research value, and it cannot be put on the same numerical scale as Max-Cut relative gaps.

Later development of an independent solver and bounded certificate checker is a separate implementation milestone; it does not retroactively turn this archived run into an independently replicated experiment.

## Decision: benchmark applicability

**No allocation method is declared the winner from the existing real HYPERVERSAL evidence.** The current archive does not contain the repeated, budget-matched candidate trajectories needed to test premature elimination or compare allocation policies fairly.

What can be concluded now:

1. The recorded Max-Cut result is suggestive but confounded by unequal evaluation budgets.
2. The recorded pigeonhole result confirms the expected finite classifications for those six instances, but is not a cross-track quality score.
3. Successive Halving's delayed-bloomer risk remains unmeasured on real HYPERVERSAL trajectories.
4. The synthetic delayed-bloomer fixture in the benchmark is a software regression test only, not empirical evidence.

## Preregistered data needed for a valid follow-up

Before any real compute is authorized, a future study should specify:

- at least several independent seeds per candidate and multiple problem families;
- common resource units (preferably objective evaluations or propagation counts, with wall time and memory reported separately);
- score trajectories at the same preregistered budget rungs for every candidate;
- repeated measurements or uncertainty estimates at each rung;
- a rule for treating timeouts, failures, and missing observations as inconclusive rather than silently dropping them;
- a delayed-bloomer audit: compare early elimination decisions against later full-budget outcomes;
- paired per-instance outcomes and uncertainty intervals;
- fixed candidate definitions, score normalization, and prior-ranking scores before inspecting outcomes.

The first practical Max-Cut replication should equalize objective-evaluation budgets between simulated annealing and tabu search, use multiple preregistered seeds and graph families, and retain per-instance curves. A separate SAT replication should compare independently checked certificates and resource trajectories; it must not be mixed into the Max-Cut score scale.

## Governance

This is a retrospective analysis of an existing archived artifact only. No new experiments were run, no additional compute was allocated, no production ranking weights or permissions were changed, and no PR was merged or deployed.
