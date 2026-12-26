# ⊕ Symbolic Research Parameters

## Purpose
This experiment introduces a common, traceable data unit for HYPERVERSAL V and Grimoria. Later experiments can consume parameter records without losing source, method, epistemic status, uncertainty, reproducibility state, or known limitations.

## Laboratory glyph vocabulary
These glyphs are **new neutral notation for this project**. They do not assert historical, religious, magical, alchemical, or universal meanings.

| Glyph | Field role |
|---|---|
| ⟡ | source / provenance |
| ◉ | observation |
| ⊙ | measurement |
| △ | hypothesis |
| ≈ | similarity signal |
| ≠ | difference signal |
| ↔ | relation |
| ∴ | inference |
| ⚖ | assessment |
| ⊘ | refuted claim |
| ? | uncertainty |
| ⌁ | provenance chain |
| ⧖ | chronology |
| ⊕ | synthesis |
| ⟳ | reproducibility |
| ⚑ | limitation |

## Record contract
Every ResearchParameter includes a stable ID, name, value and unit; method and source IDs; parent experiment; epistemic status; laboratory symbol; optional confidence annotation; uncertainty, reproducibility state, limitations and metadata.

ParameterRegistry is append-only within a process and exports deterministic JSON with a schema version and symbol legend.

## Illustrative record (synthetic, not measured)
```json
{
  "parameter_id": "RP-EXAMPLE-001",
  "symbol": "≈",
  "name": "lexical_overlap",
  "value": 0.72,
  "unit": "jaccard_0_to_1",
  "method": "unicode token-set Jaccard overlap",
  "source_ids": ["MS-A", "MS-B"],
  "parent_experiment": "grimoria-manuscript-comparison",
  "status": "synthetic_example",
  "confidence": null,
  "uncertainty": "language normalization not performed",
  "reproducibility": "not_assessed",
  "limitations": ["lexical overlap is not semantic equivalence"]
}
```
The value 0.72 is only a format demonstration, not a result from a manuscript or a completed experiment.

## Epistemic safeguards
- Confidence is not the probability that a claim is true.
- Similarity is not identity, shared origin, transmission, or semantic equivalence.
- supported and contradicted are review states, not automatic conclusions.
- Synthetic examples are explicitly labelled and must not be used as empirical evidence.
- Downstream experiments must preserve source IDs, parent experiment, uncertainty, and limitations.
- The registry is currently in-memory; durable storage, signatures, and cryptographic chain-of-custody are future work.

## Validation
Tests cover serialization, symbolic vocabulary, provenance retention, duplicate rejection, finite numeric values, confidence bounds, and invalid symbols/statuses. CI results must be checked on the Draft PR before treating this experiment as validated.
