# Grimoria manuscript comparison

This experiment compares symbol attestations across distinct manuscripts while
keeping lexical clues separate from semantic conclusions.

## Data model

Each `SymbolWitness` records:
- manuscript and source identifiers;
- the transcribed symbol label and a human-supplied description of its form;
- interpretation as stated or cautiously summarized from the passage;
- exact passage reference;
- language, declared tradition, approximate date, and cultural context.

`ManuscriptComparisonSet.compare` reports independent lexical-overlap signals
for labels, interpretations, and context, plus metadata differences. It always
marks the comparison `requires_human_review`. These simple token-overlap values
are explainable clues, not embeddings, translation, or semantic similarity.

A curator can record one of four judgments: same meaning, related meaning,
different meaning, or undetermined. The judgment requires a rationale and
source identifiers. A same-meaning judgment additionally requires an explicit
counterexample-review note to discourage premature equivalence.

## Research protocol

1. Transcribe each witness independently and cite its folio/page.
2. Keep the manuscript's own interpretation separate from modern commentary.
3. Compare language, date, tradition, genre, ritual/social setting, and nearby text.
4. Record alternative readings and counterexamples.
5. Only then record a human-reviewed semantic judgment.
6. Revisit judgments when new witnesses or better editions become available.

## Limits

This is not OCR, visual glyph recognition, automatic translation, or an archive
crawler. Similar shape descriptions and shared words do not establish common
origin or meaning. Historical transmission requires independent chronological
and documentary evidence. The software does not decide which culture's
interpretation is correct.
