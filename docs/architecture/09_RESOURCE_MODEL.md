# HTA-1 Resource and Admission Model

## Resource dimensions
Every task and node declares ceilings for CPU time/cores; memory; GPU/accelerator time and memory; wall-clock runtime; storage and artifact size; network bytes and message rate; concurrency and child-task count; energy where measurable; and financial spend where applicable.

## Admission
A task is admitted only if authenticated principal, policy, task schema, resource budget and current local capacity pass validation. The node enforces limits outside the agent process. Requests above the local ceiling are rejected or deferred, never silently transformed into a different task.

## Budgets
Budgets are explicit, scoped, expiring and non-transferable by default. Regional coordinators may propose allocations but cannot raise a node's locally approved ceiling. Unused budget is not authority to spawn more work.

## Scheduling
Use priority classes with starvation prevention, deadline awareness and local fairness. During partitions, local schedules remain valid within signed budgets. Global optimization is advisory and cannot override local safety or operator constraints.

## Observability
Record requested, admitted, consumed and released resources, including measurement method and uncertainty. Alert on repeated near-limit behavior and stop work on hard quota breaches.

## Safe defaults
Unknown resource dimensions receive conservative limits. No unbounded recursion, task fan-out, retry loops, storage growth or background execution.
