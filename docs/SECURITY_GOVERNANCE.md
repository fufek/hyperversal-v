# HYPERVERSAL V — Security and Governance

**Status:** Project policy. Apply to contributors, local tooling, scheduled jobs, and future agent/replica implementations.

## 1. Authority

The repository owner and explicitly authorized maintainers control:
- merge and branch policy;
- secrets, tokens, and connected accounts;
- workflow permissions;
- releases, deployments, and publication;
- paid compute and external services;
- external communications and any real-world operation.

Technical automation does not acquire authority merely because it can create a branch, run a job, or propose a change.

## 2. Least privilege

- Default to read-only repository permissions.
- Grant contents:write or pull-requests:write only to the workflow that needs to create an evidence branch/PR.
- Do not grant administration, secrets-management, deployment, or release permissions to research jobs.
- Pin dependencies/actions to immutable versions or reviewed commit SHAs where practical.
- Treat artifacts, external data, issue text, and generated content as untrusted input.
- Never print secrets or include them in committed files.

## 3. Safe autonomy boundary

Allowed within declared budgets:
- run approved tests and bounded experiments;
- read public/authorized data sources;
- generate structured hypotheses and candidate configurations;
- create isolated work branches and reviewable pull requests;
- preserve immutable logs and artifacts.

Not allowed without explicit owner authorization:
- self-merge or bypass required review;
- change branch protection, default branch, repository visibility, or access control;
- create or rotate credentials;
- publish releases, deploy services, or change production systems;
- spend money or provision external infrastructure;
- send external messages or operate physical systems;
- execute untrusted generated source code with privileged credentials.

## 4. STOP and fail-closed behavior

STOP must halt new work and prevent promotion/integration. On STOP:
1. do not start new experiments or replication jobs;
2. preserve logs and partial outputs without presenting them as complete;
3. cancel active work where the configured platform permits safe cancellation;
4. do not delete evidence;
5. require owner authorization before resuming.

Fail closed on malformed manifests, unknown module IDs, unsafe paths, symlinks where prohibited, digest mismatch, missing required evidence, budget overflow, and unknown permission state.

## 5. Data and provenance

- Record source, retrieval timestamp, exact request or query, source commit, and content hashes where applicable.
- Keep raw source responses alongside normalized data when the adapter contract requires it.
- Treat missing values as missing; do not silently impute them.
- Respect provider terms, licenses, privacy rules, and rate limits.
- Do not infer scientific truth from transport integrity or schema validation.

## 6. Generated code and self-improvement

The current evolutionary mechanism operates on bounded data-only representations. It must not import or execute arbitrary candidate source. Any future code-modification sandbox must:
- have no production credentials;
- have restricted network and filesystem access;
- run under CPU, memory, and time limits;
- use disposable workspaces;
- execute tests and static checks;
- produce a diff and provenance record;
- submit changes for human review;
- be unable to merge or deploy.

## 7. Replication and lineage

A future replica must:
- use a pinned source commit and dependency manifest;
- verify source and artifact digests;
- record parent instance, creation time, configuration, and purpose;
- start STOPPED or quarantined;
- receive no inherited secrets or privileges by default;
- require explicit authorization to join a shared network or execute workloads;
- never recursively spawn replicas without a bounded, owner-approved policy.

A replica is a software instance, not a new person or an independent legal actor.

## 8. Scientific integrity

Preserve failed, negative, tied, and inconclusive results. Distinguish execution, test success, reproduction, independent replication, certificate checking, and proof. No model or workflow may claim consciousness, independent agency, a mathematical proof, or a real-world action without evidence.

## 9. Review checklist

Before approving a change, verify:
- permissions are minimal and explicit;
- no secrets or unsafe external endpoints are introduced;
- inputs and outputs are validated;
- time, compute, and output budgets are bounded;
- evidence is append-only or non-overwriting;
- tests cover negative and boundary cases;
- documentation matches actual behavior;
- owner approval is present for privileged or irreversible actions.
