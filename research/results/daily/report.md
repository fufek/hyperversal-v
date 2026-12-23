# HYPERVERSAL — daily research report

- UTC date: 2026-12-23
- Run: 51405964309-1
- Source commit: 34cb428763affad9fdc0fc5e56d8292596d5589f701f9cf4026826981d00b9ff
- Reproducibility seed: 20261223
- Full pytest suite: PASSED
- Domain-adapter invariant tests: PASSED

## P vs NP — bounded DPLL / pigeonhole instances

- Instances: 7
- Expected UNSAT classifications matched: True
- No independently checked proof certificates are emitted.

## Max-Cut — comparison against exact optima

- Instances: 3

## Finite-domain adapter checks

- BSD finite-field point count: 8 (exact count on the selected curve over F_5)
- Hodge P1 x P1 intersection: 1 (exact test case)
- Navier–Stokes constant-field divergence L-infinity: 0.0
- Yang–Mills U(1) gauge invariance fixture: True
- Riemann certified zero verification: NOT IMPLEMENTED
- simulated_annealing: 3/3 exact-optimum hits; mean relative gap 0.000000
- tabu_search: 3/3 exact-optimum hits; mean relative gap 0.000000

## Integrity

- SHA-256 p_vs_np.json: 9fc4f53ea13dd52ed2df136ceef7ff0310153e888d6be3e826de1b3e0431223e
- SHA-256 maxcut.json: 31a5d09259c0ebcabfd05fc1f4bf4fba8abfe1764a3847550db9385a45f63595
- SHA-256 finite_domain_checks.json: c4e55d6eeb096e60dbbfa4e98c2797e09b6c65d794c2f811fdce2b968184c280

Finite experiments do not establish P vs NP or solve any Millennium problem.
