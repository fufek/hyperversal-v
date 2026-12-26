# HV-RESEARCH-004 — Preregistered matched-budget Max-Cut allocation study

**Status:** protocol only; not executed.  
**Parent:** HV-RESEARCH-003 / PR #81.  
**Decision authority:** owner approval is required before any experiment or resource allocation.

## 1. Research question

Under a fixed total objective-evaluation budget, which policy best identifies and preserves high-performing Max-Cut solver configurations?

Compare:
- Successive Halving (SH);
- equal allocation across all candidates;
- weighted-prior ranking, with prior scores frozen from a disjoint calibration set;
- seeded random candidate selection.

The study also measures whether a policy discards a candidate that would have performed materially better with a larger evaluation budget.

This is an algorithm-portfolio allocation study. It does not claim that any solver is universally best.

## 2. Hypotheses (directional, not assumed true)

- H1: SH may improve final selection quality over random selection when early scores predict later scores.
- H2: equal allocation may be more robust when early scores are noisy or candidate learning curves cross.
- H3: weighted-prior ranking may perform well only when calibration priors transfer to held-out graph families and seeds.
- H4: SH can prematurely eliminate delayed-bloomer candidates; the frequency and severity of this failure must be measured, not presumed negligible.

No method is designated the expected winner. All hypotheses may be rejected or remain inconclusive.

## 3. Graph families and instances

Confirmatory corpus:
- Erdős–Rényi G(n,p), with p = 4/(n-1), giving expected average degree approximately four;
- random 3-regular graphs (only even n);
- Barabási–Albert preferential-attachment graphs with m = 2.

Sizes: n in {40, 80, 160}.  
Graph-generation seeds: 20 fixed seeds per family and size, recorded in the machine-readable run manifest before execution.  
Calibration corpus: a disjoint set of 10 graph-generation seeds per family and size.  
Confirmatory corpus: a further disjoint set of 20 seeds per family and size.

The seed lists must be committed before execution. If graph-generation libraries or versions change, the graph edge lists and their SHA-256 digests become the authoritative immutable inputs. Duplicate graphs across splits must be detected and excluded before outcome inspection.

## 4. Candidate solver portfolio

Freeze exactly four implementations and their source digests before running:
1. simulated annealing;
2. tabu search;
3. greedy construction followed by 1-flip local improvement;
4. multi-start 1-flip local search.

Use common input graph representations and a common objective-evaluation counter. An objective evaluation is one complete evaluation of a candidate cut's cut-edge count. Count every evaluation, including initialization, restarts, rejected moves if they evaluate the objective, and tie-breaking evaluations. No method may receive uncounted objective calls.

All solvers must return a valid cut assignment. The primary score is cut edges divided by total graph edges (higher is better). Report raw cut size as well. Exact optimum is not required for the primary metric; where independently certified optimum values exist, report optimality gap as a secondary metric only.

Freeze hyperparameters on the calibration corpus. Do not tune on confirmatory outcomes.

## 5. Resource budget and rungs

One resource unit equals one objective evaluation. Wall-clock time, CPU time, and peak memory are secondary measurements and must be reported separately.

For four candidates and eta=2, use the following per-candidate Successive Halving rungs:
- rung 1: 250 objective evaluations per candidate;
- rung 2: 500 per surviving candidate;
- rung 3: 1,000 per surviving candidate.

Total SH budget: 4×250 + 2×500 + 1×1,000 = 3,000 objective evaluations per graph/solver-seed block.

Matched policies:
- equal allocation: 750 evaluations for each of four candidates (3,000 total); choose the highest observed score;
- weighted-prior ranking: select one candidate using priors frozen on the disjoint calibration corpus, then give it 3,000 evaluations;
- random selection: choose one candidate uniformly using a preregistered policy seed, then give it 3,000 evaluations.

All methods use the same graph instance and solver-seed block. SH and equal allocation must use the same deterministic tie-breaking rule (candidate ID ascending). Weighted priors and random policy seeds must be fixed before confirmatory results are inspected.

The benchmark must reject runs whose actual counted evaluations exceed the assigned budget. Early stopping is permitted only for solver failure or a preregistered validity condition; unused budget must be recorded and not silently reassigned.

## 6. Outcome measurements

Primary outcome:
- final selected candidate's normalized cut score at the policy's allocated evaluation budget.

Secondary outcomes:
- raw cut size;
- objective evaluations consumed and unused;
- wall-clock time and peak memory;
- selection regret against the best candidate under a separately measured full-budget audit;
- selection stability across graph families, sizes, and seeds;
- failure and invalid-output rates.

Report paired per-instance differences, family/size strata, medians and means, and uncertainty intervals. Do not collapse all graph families into a single leaderboard without showing stratified results.

## 7. Premature-elimination audit

Do not infer that a candidate was bad merely because it lost at an early rung.

For each confirmatory graph/solver-seed block, run a separate shadow audit in which all four candidates receive the same full 3,000-evaluation budget. This audit is additional measurement, reported separately from the policy budget comparison; it is not charged to one policy selectively.

A candidate is a **materially missed strong candidate** when:
- the policy eliminated or did not select it; and
- its full-budget normalized cut score exceeds the selected candidate's full-budget score by at least 0.01 (one percentage point of all graph edges).

Report:
- count and proportion of blocks with at least one materially missed candidate;
- candidate-specific elimination frequency;
- score margin lost;
- family/size breakdown;
- early-rung score versus full-budget rank correlation.

Also report sensitivity at margins 0.005 and 0.02 as secondary diagnostics. These thresholds must not be changed after viewing confirmatory outcomes.

## 8. Replication and statistical handling

Use at least three solver seeds per graph instance, with seed derivation fixed in the manifest. The same solver seed schedule is applied to every candidate and policy where applicable.

The graph instance is the pairing unit. Preserve all raw trajectories and failures. Summaries must account for repeated solver seeds within each graph; do not treat correlated runs on the same graph as independent graph samples.

Use paired bootstrap intervals resampling graph instances within each graph-family/size stratum. Publish the resampling seed and number of resamples in advance (10,000). If assumptions or sample size make an interval unreliable, report that limitation rather than implying certainty.

No optional stopping, post-hoc hyperparameter tuning, candidate replacement, seed substitution, or metric switching is allowed in the confirmatory phase. Any deviation must be logged with rationale and treated as exploratory.

## 9. Data and provenance requirements

Each record must include:
- protocol version and code commit;
- solver source digest and configuration;
- graph family, n, graph seed, edge-list digest;
- solver seed and allocation-policy seed;
- candidate ID and policy;
- rung and cumulative objective-evaluation count;
- cut size, normalized score, validity status;
- elapsed time, peak memory where available;
- termination reason and error details;
- prior score and calibration provenance where relevant.

Store raw per-evaluation or per-rung trajectories, not only final summaries. Hash the raw records and the final report. Preserve failed, incomplete, and inconclusive runs.

## 10. Decision rules

No policy becomes the default based on a single aggregate score. A recommendation requires:
- successful protocol and integrity checks;
- acceptable validity/failure rate;
- paired results across all prespecified families and sizes;
- uncertainty intervals and premature-elimination diagnostics;
- no material safety, resource-accounting, or reproducibility violation.

If policies trade off average score and missed-strong-candidate rate, report the trade-off; do not hide it in a composite score. If evidence is weak or inconsistent, retain the current policy and mark the comparison inconclusive.

## 11. Execution gate and governance

This document is a preregistration proposal, not authorization to run.

Before any execution, the owner must explicitly approve:
- the frozen source commits and seed manifests;
- the compute budget and maximum runtime;
- the execution environment and resource ceilings;
- the exact confirmatory and shadow-audit run plan.

Until then:
- no experiments are launched;
- no compute budget is allocated;
- no production ranking weights or permissions change;
- no candidate is automatically promoted, inherited, merged, or deployed.

**Core invariant:** evolution of research capability must not imply evolution of authority.
