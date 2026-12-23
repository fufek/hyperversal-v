# HYPERVERSAL — daily research report

- UTC date: 2026-12-23
- Run: 51405600667-1
- Source commit: c429926a68a09ed0a0508b505b907ff0c9a891e220a2317becfdcf4f8f5139e4
- Reproducibility seed: 20261223
- Full pytest suite: PASSED
- Domain-adapter invariant tests: PASSED

## P vs NP — bounded DPLL / pigeonhole instances

- Instances: 7
- Expected UNSAT classifications matched: True
- No independently checked proof certificates are emitted.

## Max-Cut — comparison against exact optima

- Instances: 3
- simulated_annealing: 3/3 exact-optimum hits; mean relative gap 0.000000
- tabu_search: 3/3 exact-optimum hits; mean relative gap 0.000000

## Integrity

- SHA-256 p_vs_np.json: 9fc4f53ea13dd52ed2df136ceef7ff0310153e888d6be3e826de1b3e0431223e
- SHA-256 maxcut.json: 31a5d09259c0ebcabfd05fc1f4bf4fba8abfe1764a3847550db9385a45f63595

Finite experiments do not establish P vs NP or solve any Millennium problem.
