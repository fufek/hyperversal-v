# Research Decision Engine — weight calibration note

Status: proposal for review; no production weights changed.

## Executive finding

The current policy weights are:

| Criterion | Weight |
|---|---:|
| Knowledge value | 0.30 |
| Evidence gap | 0.25 |
| Falsifiability | 0.20 |
| Feasibility | 0.15 |
| Resource efficiency | 0.10 |

The two candidate templates currently embedded in `hv5/research/decision_engine.py` produce:

| Candidate | Weighted score |
|---|---:|
| Independent SAT solver and certificate verification | 0.9300 |
| Preregistered multi-seed Max-Cut comparison | 0.8925 |

The margin is 0.0375. This is a deterministic result from the current hand-authored criterion scores and policy weights. It is **not** an empirically learned optimum, a probability, or evidence that the first project is scientifically superior.

The available research evidence is insufficient to estimate statistically optimal weights: the previous Max-Cut observation was a single seeded finite sample, the SAT work is bounded to small encoded instances, and the repository does not yet contain a sufficiently broad set of completed, independently replicated research decisions with observed downstream outcomes.

## Recommendation

1. **Do not silently replace the current weights.** Retain 30/25/20/15/10 as a versioned provisional baseline until a calibration dataset exists.
2. **Treat safety and governance as hard constraints, not compensable score terms.** A candidate that violates authorization, data-integrity, safety, or resource-budget requirements must be rejected or held for review regardless of its weighted score.
3. **Report score contributions and ranking margin.** A close ranking must be labelled sensitive rather than presented as a confident winner.
4. **Add sensitivity analysis before calling weights optimized.** Recalculate rankings under equal weights, one-at-a-time perturbations (for example ±10% and ±20%, renormalized), and plausible weight ranges. Record every rank reversal and the smallest perturbation that changes the top candidate.
5. **Validate against outcomes.** For each completed proposal, record preregistered objectives, actual resource use, reproducibility, independent replication outcome, evidence quality, and whether the experiment materially reduced uncertainty. Do not tune and evaluate on the same decisions.
6. **Keep owner review.** Weight updates are policy changes requiring explicit review, versioning, a changelog, and regression tests.

## Calibration dataset required

For each historical decision, preserve:
- the candidate set and immutable candidate specifications;
- criterion definitions, scoring rubric, raw scores, scorer identity/role, and uncertainty;
- policy version and exact weights used at decision time;
- selected candidate, alternatives, and score margin;
- preregistered expected outcomes and resource budget;
- observed outcomes, actual resource use, failed/inconclusive runs, and independent replication status;
- later assessment of whether the decision produced useful, reliable knowledge.

A dataset with only successful experiments would introduce survivorship bias. Failed, inconclusive, abandoned, and resource-exhausted experiments must also be retained.

## Suggested next calibration method

Use a transparent two-stage process:

- First, hard-gate candidates on authorization, safety, evidence integrity, and feasibility minima.
- Then compare eligible candidates using a normalized multi-criteria score. Keep the current weights as the baseline and evaluate a declared set of alternative weight vectors. Prefer rankings that remain stable across plausible vectors; if rankings change, report the ambiguity instead of manufacturing a single confident answer.

Once enough independently assessed historical decisions exist, compare candidate weight sets on held-out decisions using preregistered outcome measures. Any learned or revised weights should be accompanied by uncertainty intervals and sensitivity results.

## Scope and limitations

This note does not modify `_WEIGHTS`, execute experiments, authorize spending, alter permissions, or change the selection policy. The candidate scores are currently template-level judgments, not empirical measurements. Criterion scales and scoring rubrics must be defined consistently before numerical weight comparisons can be interpreted.

## References

- A taxonomy of MCDA methods explains the distinction between subjective and data-derived weighting and discusses uncertain weights: https://pmc.ncbi.nlm.nih.gov/articles/PMC7970504/
- A pilot study compares weighting elicitation methods and notes the lack of a universal gold standard: https://pmc.ncbi.nlm.nih.gov/articles/PMC4406027/
- A 2026 study highlights the value of sensitivity analysis and the risk of rankings changing under modest weight changes: https://www.sciencedirect.com/science/article/pii/S266618882600016X
- A 2026 benchmark framework focuses on sensitivity and stability of MCDA methods: https://www.sciencedirect.com/science/article/pii/S1568494625016485
