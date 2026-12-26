# P vs NP: initial research plan

## Question

Does every problem whose proposed solution can be verified in polynomial time also admit a polynomial-time algorithm? The P vs NP question concerns asymptotic worst-case complexity over all input sizes, not whether a particular solver handles a selected benchmark quickly.

## Why SAT

SAT is NP-complete. A polynomial-time algorithm for general SAT would imply P = NP; a proof that SAT requires superpolynomial resources in a sufficiently general computational model could contribute to P != NP. Neither conclusion follows from finite benchmark measurements.

## Initial computational work

- Generate pigeonhole-principle CNF formulas PHP(n): n pigeons must be assigned to n-1 holes, with at most one pigeon per hole.
- Solve small instances with a transparent DPLL implementation using unit propagation, pure-literal elimination, and deterministic branching.
- Record SAT/UNSAT, decisions, propagations, conflicts, clause/literal counts, and deterministic configuration.
- Preserve exact CNF inputs and JSON reports for reproducibility.

PHP(n) is unsatisfiable for every n >= 2. A finite sequence of solver runs does not establish an asymptotic lower bound. DPLL runtime depends on branching and implementation and is not a proof-complexity lower bound.

## Next mathematical directions

1. Add proof-producing resolution/DPLL traces and an independent checker.
2. Study resolution proof size and width on PHP families; state the proof system explicitly.
3. Compare branching heuristics under identical formula and resource budgets.
4. Formalize small lemmas and proof-checker soundness in Lean or Coq before extending claims.
5. Seek independent review from complexity theorists.

## Non-claims

No result in this workbench solves P vs NP, proves P != NP, proves P = NP, or establishes a general lower bound for SAT. The implementation is a research instrument and teaching reference.
