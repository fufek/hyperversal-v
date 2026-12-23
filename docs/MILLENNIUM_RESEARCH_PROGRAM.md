# HYPERVERSAL Millennium Problems Research Program

## Purpose and standards

This repository can support computational mathematics, formalization, counterexample search, and reproducible experiments. Computation alone cannot settle a universal mathematical statement. A claim of solving a Millennium Prize Problem requires a complete proof meeting the standards of the relevant mathematical community and independent expert scrutiny.

The Clay Mathematics Institute lists seven Millennium Prize Problems. The Poincare Conjecture was solved by Grigori Perelman; the other six remain open as of this program's preparation. This document is a research plan, not a claim that HYPERVERSAL has solved any of them.

## Six open tracks

| Problem | Computationally useful research | What computation cannot establish by itself |
|---|---|---|
| P vs NP | SAT/UNSAT benchmarks, proof complexity, lower-bound experiments, proof certificates | A general polynomial-time algorithm or superpolynomial lower bound for all relevant machines |
| Riemann Hypothesis | High-precision zero computation, interval arithmetic, explicit formula experiments | Non-vanishing/zero-location for every nontrivial zero |
| Navier-Stokes | Verified numerical PDE experiments, regularity criteria, energy estimates | Global smoothness or a genuine singularity theorem |
| Hodge Conjecture | Examples of algebraic cycles, cohomology computations, exact arithmetic | The universal algebraicity assertion |
| Birch-Swinnerton-Dyer | Elliptic-curve arithmetic, rank/Selmer computations, analytic checks | The conjectural equality for all elliptic curves |
| Yang-Mills mass gap | Lattice gauge simulations, rigorous inequalities, constructive-QFT formalization | Existence of the continuum quantum theory and a positive mass gap |

## Priority order

1. **P vs NP / proof complexity**: start with transparent SAT encodings, exact solvers, proof logs, and known hard families. This is a tractable engineering entry point, not a shortcut to a solution.
2. **Riemann Hypothesis**: build a separate interval-certified numerical track; never treat floating-point zero scans as proof.
3. **Navier-Stokes**: build verified PDE test cases and energy-budget diagnostics before attempting theorem-level claims.
4. **BSD, Hodge, Yang-Mills**: develop domain-specific exact-arithmetic and formalization tracks with subject-matter review.

## Research protocol

Every experiment must record: source commit, algorithm/version, input-generation method, exact parameters, random seeds, arithmetic precision, software environment, output hashes, and known limitations. Separate conjecture, heuristic, numerical evidence, lemma, and theorem. A theorem requires a proof artifact and independent review; benchmark success is not a theorem.

## First implementation

The initial P vs NP workbench includes a small transparent DPLL SAT solver, a pigeonhole-principle CNF generator, and deterministic experiment reports. These are educational and diagnostic tools for proof-complexity experiments. They do not prove P != NP, P = NP, or a lower bound for general algorithms.
