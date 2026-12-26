# HV-COG-002 — Host-controlled hypothesis and critique providers

Status: draft implementation slice, stacked on HV-COG-001.

## Purpose

Add explicit provider boundaries so the cognitive orchestrator can later be connected to a host-selected hypothesis generator and a separate adversarial critic. A provider may eventually use a language model, but this repository module does not call any model, network, or external service.

## Contract

- `HypothesisGenerator.generate_hypotheses(observation, context)` returns JSON-compatible candidate hypotheses.
- `IndependentCritic.critique_hypotheses(observation, hypotheses)` returns exactly one structured critique per candidate.
- The generator and critic must be distinct provider instances.
- Generator output is untrusted and must pass the HV-COG-001 schema and evidence-reference checks.
- Critiques must identify the target hypothesis and include a challenge, counterexamples, alternative explanations, and missing evidence.
- Critiques remain untrusted claims; they are not silently converted into facts or approvals.
- Provider exceptions and malformed outputs fail the cycle closed.

## Security boundary

Provider instances are injected by the host. This module does not instantiate them, grant them tools, retrieve sources, execute experiments, write project state, or manage credentials. A production host must isolate providers, restrict network/filesystem/tool permissions, record provider/model versions, enforce time and token budgets, and prevent a provider from replacing the other provider or the policy.

Separate instances do not prove intellectual independence. If both adapters use the same model, prompt, source corpus, or runtime, their errors may be correlated. Independent replication requires separate evidence and a demonstrably independent review path.

## Non-goals

No claim of autonomous background thought, consciousness, self-learning, scientific correctness, or permission to act. The output remains a proposal for human review.
