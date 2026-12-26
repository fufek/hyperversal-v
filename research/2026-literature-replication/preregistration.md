# Preregistration draft: three bounded replication experiments

Status: **not yet frozen; not executed**. This document is a proposal. Before any run, commit this file and the exact code/data manifests, record a UTC freeze timestamp, and prohibit silent changes. A change to hypotheses, endpoints, inclusion criteria, seeds, or budgets requires a versioned amendment before observing outcomes.

## Experiment 1 — Independent reproduction of a scientific-agent benchmark task

**Question.** Can HYPERVERSAL reproduce a selected, executable computational finding from a published scientific-agent benchmark without access to hidden target outputs during execution?

**Candidate source.** ScienceAgentBench (ICLR 2025; arXiv:2410.05080) or one task from ResearchClawBench (arXiv:2606.07591). Select one task only after checking data/code licenses, availability, task dependencies, and whether the original paper's expected output is independently checkable. Record the chosen task ID and all hashes in a protocol amendment before the agent sees the task.

**Hypothesis.** Under a pinned environment and documented input data, HYPERVERSAL can execute the task and meet the paper-specific primary endpoint on at least 2 of 3 independently initialized runs.

**Design.**
- Use a clean, isolated workspace per run.
- Pin source commit, dependencies, container/runtime, dataset version, and resource cap.
- Use three independent seeds; do not tune prompts or code against the hidden expected output.
- Preserve the full action trace, generated code, stdout/stderr, exit status, outputs and resource use.
- Score against a task-specific rubric written before execution; where possible, use a deterministic numerical comparison instead of an LLM judge.
- A human reviewer adjudicates ambiguous scientific equivalence without seeing run identity.

**Primary endpoint.** Fraction of the three runs satisfying all task-specific mandatory criteria. Secondary endpoints: runtime, compute/token cost if available, number of interventions, artifact completeness, and between-run variance.

**Falsification / failure.** The hypothesis is not supported if fewer than 2/3 runs satisfy the primary rubric, if the result requires unregistered manual intervention, or if the expected result can only be matched by post-hoc changes. Missing licensed data or inaccessible dependencies yields **inconclusive**, not success.

## Experiment 2 — External SAT certificate verification

**Question.** Can HYPERVERSAL's bounded pigeonhole UNSAT experiments emit a standard proof artifact accepted by an external checker?

**Hypothesis.** For every preregistered pigeonhole CNF instance in the bounded set, the solver's UNSAT claim is accepted by an external checker; for SAT instances, the emitted assignment independently satisfies every clause.

**Design.**
- Freeze exact DIMACS CNF bytes and SHA-256 for each instance.
- Test pigeonhole sizes 2 through 6 (or a smaller range if resource caps require an amendment before execution).
- Retain the current internal decision-tree certificate as an additional artifact, not as a substitute for a standard proof.
- Evaluate a standard proof pipeline supported by the selected solver/checker pair. Preferred candidates: LRAT/LPR checked with cake_lpr, or DRAT transformed to GRAT and checked by the actual GRAT checker. Choose one supported path after a compatibility spike and freeze it in an amendment.
- Record solver version, checker version, proof format, command line, return code, checker stdout/stderr, formula digest and proof digest.
- The checker must be a separate executable/toolchain; a second function in the same Python module is not external verification.

**Primary endpoint.** 100% of UNSAT claims in the frozen bounded set accepted by the external checker, and 100% of SAT witnesses independently validated against the original CNF.

**Falsification / failure.** Any rejected/missing proof, invalid SAT witness, digest mismatch, or checker crash fails the corresponding instance. A solver's “UNSAT” text without accepted certificate is not a verified UNSAT result. Do not infer anything about P vs NP.

## Experiment 3 — Matched-budget, multi-seed Max-Cut benchmark

**Question.** How does the current HYPERVERSAL Max-Cut heuristic compare with transparent classical baselines on a fixed public instance set under matched computational budgets?

**Hypothesis.** The current heuristic will be competitive with at least one simple baseline on a preregistered subset; no universal superiority hypothesis is made.

**Design.**
- Candidate instance pool: public MQLib / G-set instances and the MaxCutBench suite. Freeze exact file bytes, licenses, and checksums; report any unavailable or incompatible instances.
- Select a stratified subset of 30 instances before running solvers, stratified by size and density. If fewer than 30 are legally or technically usable, freeze the actual set before execution.
- Compare HYPERVERSAL's current implementation with at least: greedy/local search, multi-start local search, and a documented tabu-search baseline. Include MaxCutBench algorithms only when their implementations and licenses can be run reproducibly.
- Use 20 preregistered seeds per instance and solver. Same CPU host, one process/core per run unless all solvers are configured equivalently; no concurrent jobs that interfere with timing.
- Primary budget: fixed wall-clock cap per instance based on a pilot on a disjoint calibration set; the cap and host specification must be frozen before scored runs. Record actual wall-clock and CPU time.
- Verify every returned cut value independently from the graph and assignment.
- Report all seeds, medians, means, standard deviations, best/worst values, anytime curves where supported, and paired per-instance differences with confidence intervals.
- Do not select only the best seed. No cross-paper runtime comparison is treated as controlled evidence.

**Primary endpoint.** Per-instance best-known cut gap and median cut value at the fixed time budget; aggregate paired difference across the frozen instances. Secondary endpoints: time-to-target, feasibility, variance and scaling with graph size.

**Falsification / failure.** The hypothesis is not supported if the preregistered aggregate comparison does not meet the declared threshold against the selected baseline. Any unfair budget, missing seed, changed instance, or implementation mismatch is reported as a deviation and excluded only under a predeclared rule. A heuristic result is not called optimal without an independent optimality certificate or exact proof.

## Global reporting rules

- Publish failed and incomplete runs alongside successful ones.
- Distinguish confirmatory endpoints from exploratory analyses.
- No post-hoc endpoint substitution.
- Preserve source and artifact hashes; hash integrity is not scientific validation.
- Report all protocol deviations.
- The owner must approve compute spend and any external service use before execution.
