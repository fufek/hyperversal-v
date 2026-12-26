# Research decision weight sensitivity

This module adds a deterministic local sensitivity analysis. It does not change the
production weights or selection behavior.

## Method

Given at least two candidates with scores in [0, 1] for every criterion:

1. Rank candidates using the supplied normalized baseline weights.
2. Report an equal-weight ranking as a transparent alternative scenario.
3. For each criterion, multiply its baseline weight by each declared relative
   perturbation in both directions.
4. Proportionally rescale all other weights so the vector still sums to one.
5. Record the full vector, ranking, and whether the top candidate changed.

The default perturbations are +/-10% and +/-20% per criterion, producing 20 scenarios
for five criteria. Ties use lexicographic candidate identifiers, matching the existing
decision engine convention.

## Interpretation

The top-candidate stability fraction is the share of these specific scenarios in which
the baseline winner remains first. It is not a probability, confidence interval, or
measure of scientific truth. It is conditional on the candidate set, score values,
baseline weights, and perturbation grid. It does not explore every possible vector on
the weight simplex or account for uncertainty in the scores themselves.

Safety, authorization, evidence integrity, and resource limits remain hard gates outside
this compensatory score. A candidate that fails a hard gate cannot be rescued by a high
weighted score.

## Example

```python
from hv5.research.weight_sensitivity import analyze_weight_sensitivity

result = analyze_weight_sensitivity(candidate_scores, weights)
print(result["baseline_ranking"])
print(result["top_candidate_stability_fraction"])
```

## Research basis

Recent MCDA literature emphasizes rank stability under weight variation and systematic
sensitivity analysis. See:
- O'Shea et al. (2026), *Weight stability intervals for multi-criteria decision analysis
  using the weighted sum model*: https://doi.org/10.1016/j.eswa.2025.128460
- Więckowski et al. (2026), *A robust framework for benchmarking MCDA methods*:
  https://doi.org/10.1016/j.asoc.2025.114335

This implementation is a deliberately small, auditable one-at-a-time analysis, not a
reproduction of either paper's full methodology.
