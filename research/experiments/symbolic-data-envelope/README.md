# ⌁ Symbolic Data Envelope

## Goal
Extend the parameter vocabulary into a common symbolic envelope for heterogeneous research data: sources, observations, measurements, hypotheses, claims, inferences, results, limitations, and explicit relations between them.

## Encoding
Every record has a stable ID, role glyph, payload, source IDs, parent experiment, epistemic status, and limitations. Relations have their own stable ID, endpoints, relation label, and relation glyph.

| Record role | Glyph |
|---|---|
| source | ⟡ |
| observation | ◉ |
| measurement | ⊙ |
| hypothesis | △ |
| claim / assessment | ⚖ |
| inference | ∴ |
| result / synthesis | ⊕ |
| limitation | ⚑ |

| Relation | Glyph |
|---|---|
| derived_from | ⌁ |
| supports | ⊕ |
| contradicts | ⊘ |
| resembles | ≈ |
| differs_from | ≠ |
| related_to | ↔ |
| precedes | ⧖ |

## Adapter
`SymbolicDataGraph.add_parameter` wraps a `ResearchParameter` while preserving its original status, sources, parent experiment, and limitations. Measured values use ⊙; observations use ◉; hypotheses use △. Other statuses are represented as results (⊕), not silently promoted to measurements.

## Boundaries
This is a neutral data notation, not a claim about historical symbol meanings or supernatural effects. Relation labels are recorded assertions, not independently verified facts. The graph is append-only in-memory; persistent storage, signatures, source verification, and adapters for every historical manuscript object remain future work.

## Tests
Tests cover parameter wrapping, epistemic-status preservation, endpoint validation, duplicate IDs, invalid roles/relations, JSON export, and limitations.
