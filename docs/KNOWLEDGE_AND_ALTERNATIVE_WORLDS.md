# Global Knowledge and Alternative-World Research Architecture

**Status: experimental architecture and first software contracts. Not a claim that HYPERVERSAL contains all human knowledge or can discover unknown laws autonomously.**

## Mission

HYPERVERSAL should continuously collect accessible scientific knowledge, preserve where each claim came from, compare competing explanations, generate testable hypotheses, and investigate both the observed world and carefully specified counterfactual models.

The system must be open to possibilities beyond current consensus without treating imagination, mathematical consistency, or model output as empirical discovery.

## Epistemic layers

Every item must remain distinguishable as:
- observation or measurement;
- published result;
- model or interpretation;
- hypothesis;
- review;
- negative or inconclusive result.

Each record carries source locator, access time, domain, limitations and optional confidence metadata. Confidence is metadata, not a calibrated probability unless a future calibration study demonstrates that interpretation.

## Alternative worlds and counterfactuals

A world scenario is a declared model family plus explicit assumptions, constraints, predictions and limitations. A counterfactual must identify its baseline. The first implementation compares assumptions only. It does not claim that a scenario is physically possible, stable, observable, or instantiated.

Future model adapters must specify equations, units, parameter domains, numerical methods, validation fixtures and predictions that distinguish alternatives. Physical possibility requires compatibility with applicable theory and evidence; empirical claims require observations or experiments.

## Research tracks

| Unit | Track | Initial status |
|---|---|---|
| A32 | Physics discovery | backlog |
| A33 | Biology discovery | backlog |
| A34 | Global knowledge ledger and graph foundation | experimental |
| A35 | Alternative-world model registry | experimental |
| A36 | Counterfactual reasoning | backlog |
| A37 | Hypothesis generation and falsification design | backlog |
| A38 | Cross-disciplinary discovery | backlog |
| A39 | Evidence/reality adjudication | backlog |

These tracks are dependent research contracts, not eight completed autonomous scientists. A32/A33 require domain-specific data, model adapters, units, validation and independent domain review before claiming discovery capability.

## Implemented first contracts

- `hv5-knowledge-validate RECORD.json` validates a provenance-aware knowledge record. `write_knowledge_record` writes to a new path only; it never overwrites prior evidence.
- `hv5-world-compare BASELINE.json ALTERNATIVE.json` validates two declared scenarios and emits a transparent parameter diff. The alternative must name the exact baseline.
- Automated checks validate structure and boundaries, not source truth, completeness of the global literature, causal claims or physical plausibility.

## Long-term knowledge acquisition

A production knowledge pipeline should use licensed/open sources and provider-specific adapters; record exact source identifiers, versions, retrieval timestamps, hashes, licenses and transformations; deduplicate without erasing source identities; preserve conflicting results; and support retractions/corrections as append-only events. Search coverage must be measured and described, never advertised as literally all available knowledge.

## Discovery cycle

1. Retrieve and provenance-check sources.
2. Extract claims while retaining source passages and context.
3. Map agreements, disagreements, assumptions and missing evidence.
4. Generate competing hypotheses and explicit predictions.
5. Pre-register discriminating tests and rejection criteria.
6. Run bounded simulations or authorized experiments.
7. Verify artifacts and seek independent replication.
8. Update the knowledge graph while preserving prior states and negative results.

Philosophy can expose assumptions and improve question design. Mathematics formalizes models. Computation explores consequences. Experiments and observations constrain claims. Human domain review remains necessary.

## Non-negotiable boundaries

- Never fabricate citations, observations, experiments or source coverage.
- Never collapse hypothesis, model, measurement and established result into one status.
- Never call an alternative-world scenario a discovered universe.
- Never equate a hash, passing unit test or internally consistent simulation with scientific truth.
- Keep unknown, contradicted, inconclusive and not-yet-tested as valid outcomes.
- Preserve disagreements rather than averaging them into false consensus.
- Do not claim a theory is falsified unless its stated scope and test conditions justify that conclusion.

## Next engineering stages

1. Add licensed source adapters and a queryable graph store with provenance-preserving entity/claim/evidence edges.
2. Add physics and biology domain schemas, units and curated validation datasets.
3. Build hypothesis generation with explicit evidence gaps, competing hypotheses and preregistered predictions.
4. Add model-specific counterfactual simulators with numerical verification and sensitivity analysis.
5. Evaluate whether philosophical/adversarial review improves error detection using blinded, preregistered human-rated benchmark cases.
6. Require independent replication and domain review before promoting discoveries.


## First autonomous research loop (A37)

The initial loop accepts a research topic, domain, sourced knowledge records and optional competing candidate hypotheses. It deterministically generates open research questions from missing evidence and stated limitations, proposes primary-source/review/replication search queries, and records an event log plus input SHA-256. Each plan is explicitly \`planned_not_executed\`; proposed queries are not represented as searches that actually happened. Candidate hypotheses remain \`unverified\` and require measurable predictions and predeclared rejection criteria. Plans are written with exclusive creation so previous attempts are preserved.

CLI: \`hv5-research-plan REQUEST.json --output research/attempts/ATTEMPT.json\`.

Next stages: connect approved source providers to execute searches and archive exact responses; extract claims with source spans; update a queryable provenance graph; compare evidence and contradictions; design discriminating tests; archive results and independent replications. Never report a source as read or an experiment as run unless the corresponding artifact exists.
