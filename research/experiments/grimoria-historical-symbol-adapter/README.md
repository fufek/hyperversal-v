# Grimoria historical-symbol adapter

## Purpose

This experiment connects manually described manuscript symbol witnesses to the
general laboratory symbolic-data graph. It keeps two symbol systems separate:

- **Historical glyph**: the literal transcription or human description supplied
  for a manuscript witness (for example `☽ with three dots`).
- **Envelope role symbol**: the graph's label for the kind of record, such as
  `◉` for an observation, `△` for a comparison hypothesis, or `⚖` for a
  curator-recorded claim.

The envelope glyph never replaces, normalizes, or interprets the historical
glyph.

## Data flow

1. `ingest_symbol_witness` creates a source reference and an observation node,
   preserving manuscript, folio, language, tradition, date, context, supplied
   interpretation, and source ID.
2. `add_comparison_candidate` stores lexical/context comparison metrics as a
   hypothesis with `requires_human_review`.
3. `record_curated_interpretation` stores a curator's decision, rationale,
   counterexamples, and supporting source IDs. Supporting IDs must belong to
   the two compared witnesses.

## Safeguards and limits

- No OCR, image recognition, automatic translation, or archive retrieval.
- Similarity scores do not establish semantic identity, origin, or transmission.
- A curator decision is traceable interpretation, not automatic verification.
- Provenance IDs and metadata are supplied by the caller and are not externally
  authenticated by this in-memory graph.
- The graph remains in-memory; this adapter does not add durable storage,
  digital signatures, or independent replication.
