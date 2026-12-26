# Grimoria: symbolic dialogue and synthesis

## Goal
Create a shared, evidence-aware symbolic language through which independent
research lines can exchange interpretations, challenge one another, and propose
new concepts from historical symbol systems.

## Data model
- `SymbolRecord`: glyph, label, tradition, period, source, passage, literal
  description, role, and constructive values.
- `SymbolInterpretation`: researcher, contextual interpretation, confidence
  estimate, source links, limitations, and review state.
- `DialogueMessage`: typed messages between research lines (question, critique,
  interpretation, symbol record, synthesis proposal).
- `SymbolicConcept`: a hypothesis with explicit parent symbols, interpretations,
  synthesis rule, and unresolved research questions.

## Synthesis discipline
A new concept can be proposed only from at least two distinct symbols, each with
an interpretation accepted for study and linked to existing source records. At
least two source records are required by default. This is a conservative
provenance check, not proof that sources are historically independent.

The system preserves each symbol's tradition and period. Similarity does not
erase differences, and a new synthesis is never labelled an ancient rediscovery
without independent historical evidence. "Accepted for study" means eligible
for further research, not verified or endorsed.

## Communication
The in-memory commons supports typed, append-only messages and recipient inboxes.
This is a deterministic research protocol, not an autonomous agent network,
real-time service, or persistent cross-process message broker.

## Limitations and next experiments
- No automatic OCR, glyph recognition, translation, or archive retrieval.
- No semantic embedding or automatic similarity scoring yet.
- Confidence is a declared estimate, not a calibrated probability.
- No durable database or cross-process synchronization.
- The next validation step is a curated pilot corpus with multiple traditions,
  independent source references, and blinded interpretation comparison.
