# HYPERVERSAL V

Universal, reproducible research engine. This repository starts with the v0.3 foundation: typed problem contracts, bounded FIFO scheduling, small-instance exact solvers, and tests. It is **not yet a complete autonomous self-building system**.

## Current status

- [x] Repository foundation and project layout
- [x] Max-Cut and 0/1 Knapsack reference problem models
- [x] Deterministic exact solvers for small instances
- [x] FIFO evaluation scheduler with a global budget
- [ ] Evolutionary hypothesis engine
- [ ] Train/validation/test/challenge orchestration
- [ ] Append-only research memory and run manifests
- [ ] Sandboxed module builder and pull-request workflow

## Requirements

Python 3.10+. The core uses only the Python standard library. Install development tools:

```bash
python -m pip install -e ".[dev]"
pytest
python -m hv5
```

## Safety model

Research candidates are data/configuration, not executable generated code. The scheduler executes only registered Python callables supplied by trusted application code. Future self-building features must use isolated workspaces, resource limits, tests, and human approval before production changes.

## Architecture

- `hv5.core`: shared contracts and experiment scheduling
- `hv5.problems`: optimization problem models and exact reference solvers
- `tests`: deterministic unit tests
- `docs`: architecture and engineering roadmap

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/ROADMAP.md](docs/ROADMAP.md).
