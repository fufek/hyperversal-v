# Development Status

Updated: 2026-12-23

## Repository foundation

- Initial package, problem contracts and documentation committed.
- Max-Cut and 0/1 Knapsack reference models added.
- Small-instance exact solvers added.
- Synchronous FIFO scheduler added.
- GitHub Actions Python CI workflow added.

## Evolution milestone

- Bounded integer-parameter evolutionary search added.
- Mutation, crossover, elitism and deterministic seeding implemented.
- Evaluation budget is global across the run and counts evaluator calls.
- Hypotheses are data records; generated source code is not executed.
- Unit tests added; their result must be confirmed by GitHub Actions.

## Not yet implemented

- Full experiment orchestrator and dataset split isolation
- Falsification/challenge pipeline
- Append-only research memory and run manifests
- Report generation and multi-problem benchmarking
- Distributed workers and self-building workflow

## Status policy

A feature is not marked validated until automated CI or a documented reproducible local test confirms it.
