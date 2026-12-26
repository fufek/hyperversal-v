# Independent SAT cross-check and UNSAT certificates

## Purpose

This module adds a second exact SAT implementation for bounded research checks. It is
algorithmically distinct from the existing solver: it uses shortest-clause branching
and does not perform pure-literal elimination. It returns a satisfying assignment or,
for UNSAT, a binary decision-tree certificate.

## Certificate format

A certificate is a recursive JSON-compatible tree:

- `{"kind":"conflict"}` is a leaf. The verifier accepts it only when unit propagation
  under the current branch assignment produces a contradiction.
- `{"kind":"branch","variable":N,"false":...,"true":...}` splits on an unassigned
  variable present in the residual formula. Both branches must independently verify.

The checker replays unit propagation and validates both branches. It does not trust
solver statistics or the solver's branching heuristic. Altered, missing, or
incomplete branches are rejected.

## Scope and trust

This is a small, auditable proof format for this repository's bounded DPLL experiments,
not a standardized DRAT/LRAT/FRAT proof format and not a substitute for an established
formally verified checker. Solver and checker are separate code paths in the same
module, so they are not independent implementations in the strongest assurance sense.
A future hardening step should move the checker to a separately maintained package and
cross-check certificates with a third-party SAT proof checker.

A verified finite pigeonhole instance confirms only that particular encoded CNF is
UNSAT. It does not prove P != NP, a general lower bound, or any asymptotic statement.


## Integration with the bounded P-vs-NP study

The study now runs both implementations for pigeonhole instances with 2 through 6
pigeons. Each of those records includes the independent solver result, decision-tree
certificate, verification status, and SHA-256 digest of the certificate. The default
7-pigeon instance remains a primary-solver-only check in this version to keep the
certificate-producing search bounded. The CLI fails if any required certificate fails
verification. Use a smaller range for quick validation:

```bash
hv5-pvsnp-study --min-pigeons 2 --max-pigeons 6 --output research/results/pvsnp-crosscheck.json
```

The report preserves the complete certificate tree for audit and later rechecking.
