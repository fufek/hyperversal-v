# Architecture

## Design principle

Problem-specific engines implement a small deterministic contract. The research coordinator should treat hypotheses as validated data/configuration, not executable source code.

## Current foundation

- `Problem`: evaluates a candidate and provides an exact solver for bounded instances.
- `Evaluation`: objective, feasibility and structured details.
- `BudgetScheduler`: FIFO execution of trusted callables with a global submission budget.

## Planned layers

1. **Evolution** — bounded, allow-listed hypothesis representations; selection, mutation and crossover.
2. **Research orchestration** — deterministic data splits and per-problem evaluation budgets.
3. **Falsification** — challenge instances and exact references for small inputs.
4. **Memory** — append-only JSONL records with unique run identifiers.
5. **Self-builder** — proposes changes and works only in isolated branches/workspaces. It must not deploy production changes without human approval.

## Important limitations

The current exact solvers are exponential and intended only for small instances. The current scheduler is synchronous and counts submitted evaluations; it is not a distributed worker queue.


## Autonomous module decomposition

The repository-wide component inventory, module contracts, dependency direction, workstream boundaries, acceptance gates, and implementation sequence are maintained in [MODULE_AUTONOMY_MAP.md](MODULE_AUTONOMY_MAP.md). Update that map whenever a module or public interface changes.
