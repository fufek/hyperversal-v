# Grimoria symbolic graph synthesis

This experiment extends historical manuscript ingestion with an evidence-traceable
symbol graph. Human-reviewed symbols and relations can be composed into new
interpretive hypotheses.

## Model

- **SymbolNode** records a symbol label, tradition, source identifier, and context.
- **SymbolRelation** records a directed relation, documentary source, passage,
  reviewer confidence annotation, and note.
- **generate_symbolic_ideas** composes two-edge paths (A → B → C) into a
  proposed A-to-C idea, retaining both relation IDs and source IDs.
- **assess_symbolic_idea** delegates review to a caller-supplied assessor and
  records novelty, coherence, testability, rationale, and a next test.

## Research discipline

Generated ideas are hypotheses, not rediscovered historical facts. The engine
does not infer a universal meaning from visual resemblance, merge traditions
without recording context, establish historical transmission, or claim
supernatural efficacy. Confidence is an uncalibrated reviewer annotation.
Assessment scores are triage aids, not truth probabilities. A promising idea
should be checked against additional independent witnesses, alternative
interpretations, and explicit counterexamples.

The graph is in-memory and this module does not perform OCR, image recognition,
archive search, automatic translation, or autonomous research. Inputs are
reviewed records. No generated code is executed.

## Example

A documented relation Sun → Gold and a separate documented relation Gold →
Crown can produce a hypothesis connecting Sun and Crown through Gold. The
hypothesis retains both source passages and is explicitly labelled proposed.
A reviewer can then ask whether the proposed relation appears in a third
manuscript, whether another interpretation fits better, and what evidence
would refute it.
