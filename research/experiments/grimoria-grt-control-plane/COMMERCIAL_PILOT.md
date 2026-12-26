# First commercial pilot: Python repository static review

Status: service concept and technical scope only. It is not yet advertised,
sold, or proven with a paying customer. The owner must approve the public offer,
price, customer terms and every external communication.

## Narrow service

**Pinned-commit Python static review with an evidence-backed report.**

A customer provides a GitHub repository and the exact commit to inspect. Grimoria
runs the allow-listed `python_static_review` handler against that commit and
produces a JSON report containing:
- repository and immutable commit identity;
- per-file SHA-256 digests;
- Python syntax parse failures;
- review leads for dynamic `eval/exec`, `os.system`, subprocess
  `shell=True`, bare `except`, and credential-shaped literals;
- line numbers and short explanations, with credential-shaped values redacted;
- explicit method and limitations.

The report is deterministic for the same commit and worker version. It does not
copy source code into the report and does not execute the customer's code.

## Acceptance and delivery

1. Agree the repository, exact commit, scope, price, delivery date and handling
   of private source code in writing.
2. Confirm permission to inspect the repository and clone it locally.
3. Pin the requested commit and run the static review.
4. Independently inspect every reported finding and record false positives or
   limitations.
5. Deliver the JSON report and a concise human-readable summary, including the
   commit SHA and report SHA-256.
6. Customer accepts or requests corrections under the agreed scope.
7. Payment is handled through a real invoicing/payment channel; GRT is not used
   as a substitute for money.

## Scope limits

- This is a lightweight static review, not a penetration test, full manual code
  review, security certification, compliance opinion, or guarantee that the
  repository is safe.
- AST and pattern rules can produce false positives and miss real defects.
- No code execution, dependency installation, network access, secret testing,
  or destructive operation is performed by the worker.
- No source code is uploaded to an external AI service.
- Private repository access and retention/deletion terms must be agreed before
  work begins.
- The initial automated report must receive human review before delivery.

## First pilot boundary

Start with one small public Python repository or a customer-authorized sample.
Limit the pilot to at most 100 tracked Python files and a pinned commit. Do not
promise turnaround or accept a payment amount until the actual runtime and manual
review time have been measured.

## Commercial readiness gates

- [ ] Worker CI passes on the current PR head.
- [ ] One end-to-end dry run is completed on a non-sensitive test repository.
- [ ] Human review checklist and customer-facing report template are complete.
- [ ] Owner approves the exact offer text, price, scope and payment channel.
- [ ] A real customer explicitly authorizes repository access and scope.
- [ ] First paid job is completed and accepted; only then measure unit economics.

## Current status

No customers, paid jobs, external revenue, published marketplace listing, or
payment integrations are configured. This document does not claim otherwise.
