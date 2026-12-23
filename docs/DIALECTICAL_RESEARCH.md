# Dialectical Research Engine

HYPERVERSAL's dialectical method structures disagreement as a testable research case. It does not decide which speaker is right by counting arguments, scoring rhetoric, or manufacturing a compromise.

## Workflow

1. State one precise proposition and its scope.
2. Record thesis and antithesis arguments separately, each with a claim, reasoning, and evidence references.
3. Attach traceable evidence metadata: source, method, and limitations.
4. Identify contradictions and discriminating predictions.
5. Define a falsification plan before interpreting outcomes.
6. Review evidence independently, preserve negative results, and update the conclusion.
7. Produce a synthesis only to the extent justified by the checked evidence. Outcomes may be supported, refuted, mixed, or unresolved.

## CLI

After installing the project:

```bash
hv5-dialectic path/to/case.json
hv5-dialectic path/to/case.json --output research/dialectics/case-result.json
```

The output maps arguments to evidence, identifies unsupported claims, and proposes verification steps. Output files are created exclusively; existing evidence is not overwritten.

## Input format

```json
{
  "proposition": "Method X is more accurate than method Y on benchmark Z.",
  "scope": "Benchmark Z version 1, fixed dataset and declared seeds.",
  "arguments": [
    {
      "argument_id": "T1",
      "side": "thesis",
      "claim": "X has lower error.",
      "reasoning": "The paired evaluation reports lower error.",
      "evidence_ids": ["E1"]
    },
    {
      "argument_id": "A1",
      "side": "antithesis",
      "claim": "The apparent gain does not generalize.",
      "reasoning": "The sample may be unrepresentative.",
      "evidence_ids": ["E2"]
    }
  ],
  "evidence": [
    {
      "evidence_id": "E1",
      "description": "Paired evaluation results",
      "source": "research/results/evaluation.json",
      "method": "pre-registered paired benchmark",
      "limitations": "One dataset"
    },
    {
      "evidence_id": "E2",
      "description": "Dataset coverage analysis",
      "source": "research/results/coverage.json",
      "method": "stratified coverage audit",
      "limitations": "Limited domain coverage"
    }
  ],
  "contradictions_to_test": ["Accuracy gain versus generalization"],
  "falsification_plan": ["Repeat on a held-out dataset"]
}
```

## Interpretation and limits

The current engine is a deterministic structure and provenance checker, not an LLM, theorem prover, source credibility oracle, or automated judge of scientific truth. It verifies that both sides exist and that referenced evidence is present. It does not independently fetch, authenticate, or assess evidence. A human or separately validated checker must review source quality, methods, inference validity, and results.

A dialectical synthesis is not automatically a midpoint. If one position fails a decisive test, the conclusion may reject it; if evidence is insufficient, the status remains unresolved. The software never upgrades an experiment to a theorem proof.
