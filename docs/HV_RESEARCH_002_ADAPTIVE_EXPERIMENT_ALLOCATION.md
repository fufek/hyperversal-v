# HV-RESEARCH-002 — Adaptive Experiment Allocation

## Purpose

This module implements a deterministic Successive Halving selector for research
candidates evaluated at increasing resource budgets. It complements the weighted
Research Decision Engine: the decision engine ranks proposals, while this algorithm
supports staged allocation among a declared candidate set.

## Operation

- The first rung contains all candidate identifiers and preregistered comparable scores.
- The algorithm ranks candidates by score, descending, with lexical ID tie-breaking.
- At each non-final rung it promotes the top ceil(n / eta), retaining at least one.
- Later rungs must contain exactly the promoted candidates.
- The final rung identifies the selected candidate.

Budgets are explicit, positive, strictly increasing integers. They may represent
predeclared units such as samples, iterations, or compute units, but must be comparable
within a study. The algorithm consumes rung results; it does not execute experiments,
allocate real resources, or interact with external systems.

## Scientific safeguards

- Define the score rubric and budget schedule before observing results.
- Use comparable evaluation conditions across candidates at each rung.
- Preserve all scores, including eliminated candidates and failed/inconclusive runs.
- Do not use this selector where early low-budget scores are not predictive of later
  performance without first validating that assumption.
- Report the full ranking and elimination history, not only the winner.
- Send finalists to independent replication and evidence review.
- Keep authorization, safety, evidence integrity, and resource limits as hard gates
  outside the score.
- A selected candidate is a research priority, not proof, owner approval, or permission
  to spend resources, inherit changes, or deploy.

## Limitations

Successive Halving can prematurely eliminate candidates whose performance improves only
at larger budgets. Score noise, incomparable tasks, and poorly chosen rungs can distort
the ranking. This implementation does not model uncertainty or correct for noisy scores;
future work should evaluate repeated seeds, confidence-aware promotion, and comparison
against random search and fixed-budget baselines.

## Example

```python
from hv5.research.successive_halving import successive_halving

result = successive_halving(
    [
        {"hypothesis_a": 0.8, "hypothesis_b": 0.6, "hypothesis_c": 0.4},
        {"hypothesis_a": 0.7, "hypothesis_b": 0.9},
    ],
    budgets=[10, 50],
    eta=2,
)
```
