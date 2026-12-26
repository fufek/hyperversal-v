# HYPERVERSAL Holiday Research Sprint — 23–24 December 2026

## Purpose

Turn the unified compute pipeline into a disciplined multi-track research workbench before the Christmas break. This sprint delivers runnable, bounded computational experiments and auditable reports where the mathematics and implementation are ready. It does **not** promise solutions to any Millennium Prize Problem.

## Team model

This is a proposed allocation of work, not a claim that human employees have been hired. The current implementation can be advanced with AI-assisted engineering, but domain experts must review mathematical assumptions and any claimed proof.

| Role | Responsibility | Required review |
|---|---|---|
| Research lead / integrator | Interfaces, manifests, reproducibility, cross-track reports | All tracks |
| Complexity & SAT researcher | P vs NP: SAT families, solver baselines, proof-checking roadmap | Complexity theorist |
| Analytic number theory researcher | Riemann: zero-data provenance, interval/certification requirements | Analytic number theorist |
| Numerical PDE researcher | Navier–Stokes: benchmark definitions, residual and energy diagnostics | PDE analyst |
| Algebraic geometry researcher | Hodge: exact rational examples, cycle/cohomology data contracts | Algebraic geometer |
| Arithmetic geometry researcher | BSD: curve metadata, exact point counts, rank/Selmer evidence boundaries | Number theorist |
| Mathematical physics researcher | Yang–Mills: lattice observables, finite-volume and spacing controls | Mathematical physicist |
| Verification engineer | Independent implementations, deterministic fixtures, artifact validation | Independent reviewer |

No role is represented as a real person or external collaborator until a person has explicitly agreed to participate.

## Sprint schedule

### 23 December — integration and runnable baseline

1. Verify the unified runner, analyzer, and current CI from the actual PR head.
2. Run the existing P vs NP SAT track and auxiliary Max-Cut benchmark with fixed seeds.
3. Produce a machine-readable track registry with explicit states: `implemented`, `experimental`, `not_implemented`, or `reference_solved`.
4. Add input/output contracts and scientific limitations for all six open problems.
5. Preserve raw inputs, environment metadata, seeds, dataset hashes, reports, and CI links.

### 24 December — first domain-specific prototypes

Prioritize small, exact, independently checkable finite experiments:

- **P vs NP:** SAT benchmark families, deterministic solver statistics, and a separate proof-certificate roadmap. Finite runs cannot settle P vs NP.
- **Riemann Hypothesis:** ingest only sourced zero datasets; define interval-arithmetic verification requirements. Numerical zeros do not prove all non-trivial zeros lie on the critical line.
- **Navier–Stokes:** small manufactured-solution or spectral benchmark with convergence, divergence, residual, and energy diagnostics. Numerical stability is not a regularity proof.
- **Hodge Conjecture:** exact rational toy examples with explicit varieties, cohomology/cycle representations, and dimension checks. Examples do not establish the general conjecture.
- **Birch–Swinnerton-Dyer:** exact elliptic-curve arithmetic on documented curves; record point counts and rank-related evidence without extrapolating to the conjecture.
- **Yang–Mills:** finite-lattice toy simulations with action/observable checks and finite-size metadata. A finite lattice does not establish a continuum mass gap.

Each track must be allowed to remain `not_implemented` if reliable data, mathematics, or a valid independent check is missing.

## Definition of done

A track is considered runnable only when it has:
- a documented mathematical problem and explicit scope;
- deterministic inputs and recorded seed/configuration;
- a domain-specific implementation (not generic placeholder numbers);
- tests against exact or independently checkable small cases;
- raw output plus a schema-versioned report;
- SHA-256 integrity metadata and software/environment version;
- an independent cross-check or a clearly stated absence of one;
- limitations that distinguish computational evidence from proof.

## Publication policy

- All work is committed to feature branches and proposed through pull requests.
- No automatic merge, release, or claim of theorem resolution.
- CI success means software tests passed; it is not mathematical validation.
- Never fabricate missing datasets, benchmark values, citations, or expert reviews.
- Keep generated artifacts bounded in runtime and size; long research jobs require explicit resource limits.

## External collaborators

To involve real colleagues, the project owner must invite and onboard them, agree on scope/compensation/credit, and grant repository access deliberately. Suggested first invitations: one specialist each for analytic number theory, PDE, algebraic geometry, arithmetic geometry, and mathematical physics, plus an independent verification engineer.
