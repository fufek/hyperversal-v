# HYPERVERSAL — daily research report

- UTC date: 2026-12-25
- Run: 51779109841-1
- Source commit: cad05ecbefde9a655898896bc8fe2470ddb40a4bb401ec563d9aa90edd518d09
- Reproducibility seed: 20261225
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
- SHA-256 maxcut.json: 093dafc66f4ba5038c650790dc0e0b355176d1d8637206ebf75d921f4aa3671d
- SHA-256 finite_domain_checks.json: c4e55d6eeb096e60dbbfa4e98c2797e09b6c65d794c2f811fdce2b968184c280

Finite experiments do not establish P vs NP or solve any Millennium problem.
