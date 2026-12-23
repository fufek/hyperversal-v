# Roadmap

## v0.3 — Universal Research Core

- [x] Shared problem/evaluation contract
- [x] Max-Cut and 0/1 Knapsack reference models
- [x] Small-instance exact solvers
- [x] FIFO scheduler with a strict global budget
- [x] Unit tests for current foundation
- [ ] Evolutionary hypothesis population
- [ ] Train/validation/test/challenge orchestration
- [ ] Falsification workflow
- [ ] Append-only research memory
- [ ] Reproducibility manifest and report generation

## v0.4 — Meta-learning

Learn which bounded hypothesis families work well for which problem characteristics. Preserve independent test data.

## v0.5 — Multi-agent research

Separate hypothesis generation, experimentation and falsification roles. Agents exchange structured records rather than arbitrary executable code.

## v0.6 — Distributed research

Dispatch immutable experiment specifications to Hyperversal towers. Add worker identity, leases, timeouts and result verification.

## v0.7–v0.9 — Controlled self-building

Generate candidate modules in isolated workspaces, run static checks and tests, benchmark against baselines, and open pull requests. Require human approval for production merges and deployment.

## v1.0 — Autonomous research loop

The system may autonomously plan and execute bounded research/build/test cycles. Production changes remain governed by explicit policy, review and rollback.
