# HYPERVERSAL Research Decision Engine

## Purpose

The decision engine converts a prior dialectical experiment report into a ranked,
reviewable proposal for the next bounded experiment. Version 1 is deliberately
deterministic and policy-based. It does not execute the selected experiment, modify
source code, create pull requests, merge, deploy, or contact external systems.

## Run

After installing the project:

```bash
hv5-research-decide --input research/dialectics/experiment.json \
  --output research/plans/next-experiment.json
```

The output path uses exclusive creation. Existing evidence/plans are not overwritten.
The input must contain `dialectical_analyses` and a 64-character
`evidence_digest_sha256`.

## Selection policy

Candidates are scored on a transparent 0..1 heuristic scale:

| Criterion | Weight |
|---|---:|
| Knowledge value | 0.30 |
| Evidence gap | 0.25 |
| Falsifiability | 0.20 |
| Feasibility | 0.15 |
| Resource efficiency | 0.10 |

The weighted sum ranks candidates. Ties are broken by candidate identifier.
Scores are policy judgments, not probabilities, calibrated predictions, or scientific
measurements. The selected candidate includes its component scores, rationale,
method, explicit falsification conditions, and limitations. Alternatives are retained.

## Version 1 candidates

1. **Independent bounded SAT verification:** compare DPLL with an independent solver
   and independently validate UNSAT certificates. Disagreement, timeout, or rejected
   certificates count as falsifying or inconclusive evidence, never as silent success.
2. **Preregistered Max-Cut replication:** repeat paired comparisons over declared
   seeds and graph families using matched objective-evaluation budgets, retaining
   per-instance data and uncertainty summaries.

When both tracks exist, independent SAT verification ranks first because the current
report explicitly lacks independent solver and certificate validation. Max-Cut
multi-seed work remains a recorded alternative.

## Evidence and safety

- The plan records the source report's digest, seed, track, and observed outcomes.
- The selector rejects missing or malformed evidence metadata and unsupported tracks.
- Negative, tied, timeout, and inconclusive outcomes must be preserved.
- Finite SAT results do not resolve P versus NP.
- Finite Max-Cut samples do not establish universal algorithm superiority.
- A reviewer must approve the preregistered plan and resource budget before execution.
- Execution, code changes, PR creation, merge, and deployment remain separate actions
  requiring their own authorization and controls.

## Scope limitations

Version 1 uses a small, explicitly authored candidate set and fixed heuristic scores.
It does not discover arbitrary research topics, inspect the entire repository, estimate
statistical power, or learn calibrated utility weights. Those capabilities require
separate validated components and evaluation against held-out decision cases.


## Evidence integrity check

Before ranking, the selector requires the embedded `experiments` object and matching
track keys in `dialectical_analyses`. It recomputes the canonical SHA-256 digest of the
embedded experiment object and rejects missing, malformed, or mismatched digests. This
detects accidental or post-hoc changes to the embedded experiment payload. It does not
authenticate who produced the report, prove that the experiment was run as described,
or independently validate scientific correctness.
