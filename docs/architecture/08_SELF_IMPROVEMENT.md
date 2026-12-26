# HTA-1 Controlled Self-Improvement

## Objective
Improve research methods, algorithms, models, interfaces and operational efficiency through falsifiable experiments while preventing unreviewed privilege changes or uncontrolled execution.

## Change pipeline
1. Detect a measurable limitation.
2. Record a proposal with baseline, expected benefit and possible regressions.
3. Preregister metrics, datasets, seeds and resource budgets.
4. Create an isolated workspace/branch.
5. Implement the smallest bounded change.
6. Run unit, integration, security and regression tests.
7. Run independent validation appropriate to the claim.
8. Compare against baseline and report uncertainty and failures.
9. Produce a signed evidence bundle and draft change request.
10. Obtain explicit owner approval for merge/release/deployment.
11. Monitor approved release and retain rollback artifacts.

## Separation of duties
The proposer cannot approve its own change. Test execution, evidence verification and approval are distinct roles. Independent validation should use a separate implementation or toolchain where feasible.

## Prohibited actions
Evolution cannot merge its own PR, alter protected branches or branch rules, publish releases, deploy, modify secrets or permissions, change constitutional policy, create/activate replicas, expand budgets or conceal failed tests.

## Evaluation
Every proposal includes a falsifiable hypothesis, baseline, preregistered metrics, resource ceiling, stopping conditions, failure analysis and reproducibility instructions. Negative and inconclusive results are reported. A single finite sample cannot establish general improvement.

## Rollback
Each accepted release has a known previous version, migration compatibility notes, health criteria and rollback/containment procedure. Data migrations must be reversible or have a tested recovery path.

Automated proposal generation and sandboxed testing may be allowed by policy. Privileged integration and external effects remain owner-controlled.
