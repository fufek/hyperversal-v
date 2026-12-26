# Data-driven project evolution

## Purpose
This experiment adds a bounded evidence-to-proposal cycle to the multi-project
research prototype. Projects exchange findings, receive relevant observations
from both parent lines, propose a child, and submit it to a separate validator.

## Current behavior
- Evidence records carry an ID, owning project, observation, outcome, confidence,
  and caller-supplied source digest.
- Only evidence meeting the configured confidence threshold is passed to the proposer.
- Pairings and the maximum number of children are explicit and bounded.
- Every proposal must preserve both parent IDs in order.
- A candidate is retained in the outcome only when the validator score exceeds
  the stronger parent's score by the configured margin.
- Rejected candidates remain represented by an outcome and reason, but are not
  returned as accepted projects.

## Boundaries and open research questions
This is a deterministic orchestration primitive, not an always-running agent.
The proposer and validator are application-supplied callbacks; the module does
not fetch external data, execute generated code, write to GitHub, or schedule
itself. Confidence is supplied by the caller and is not a calibrated probability.
A source digest is a reference string, not a signature or proof of authenticity.
The pairings are explicit for now; automatic complementary-project matching,
durable evidence storage, independent evaluator replication, and real-data
benchmarks remain future experiments.

Do not treat a higher score as scientific truth: compare against held-out data,
repeat seeds, record compute budgets, and preserve failed as well as successful
outcomes.
