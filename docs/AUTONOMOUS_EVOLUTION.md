# Guarded Autonomous Evolution

HYPERVERSAL V can autonomously search bounded, data-only configuration spaces,
independently confirm the winning candidate, and promote a better profile when
a required quality gate passes.

## Safety model

- The engine evolves integer parameter tuples, not Python source code.
- It never imports or executes generated code.
- Search uses a fixed random seed and a strict evaluator-call budget.
- Candidate quality is checked by a separate confirmation evaluator.
- Promotion requires an independent improvement threshold and, by default,
  a caller-supplied quality gate for regression, security, and domain checks.
- Rejected candidates are recorded in history; the active profile is not changed.
- Promotion changes a JSON configuration profile only. It does not deploy software,
  change the Git branch, publish a release, or merge a pull request.

## API

Use \`hv5.autonomy.controller.run_evolution_cycle\` with trusted evaluator
callables, a held-out confirmation evaluator, bounded parameters, and a
quality gate. The evaluator is application code maintained and reviewed by
the project; the system does not accept arbitrary evaluator source from a dataset.

The resulting history record is written under
\`research/autonomy/history/\`. A promoted profile is written under
\`research/autonomy/profiles/\`.

This is bounded self-optimization, not an unbounded claim of recursive
self-improvement or a guarantee that every new generation is better.
