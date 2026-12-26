# Grimoria corpus comparison and chronology

This experiment restores missing historical research components on its own
branch and adds a bounded comparison layer across complete manuscript symbol
sets.

## Restored continuity

The branch restores the prior experimental modules and their tests:

- `hv5/grimoria.py`: weighted undirected Max-Cut graph solver.
- `hv5/grimoria_knowledge.py`: source/evidence knowledge graph.
- `hv5/grimoria_historical.py`: manuscript metadata, claims, and source-critical leads.
- `hv5/grimoria_symbols.py`: evidence-traceable two-edge symbolic hypothesis synthesis.

They are copied from their earlier experiment branches, not silently merged
through the unstable #109 ancestry. The existing manuscript comparison,
symbolic-data envelope, and historical-symbol adapter remain in place.

## New corpus layer

`ManuscriptCorpus` groups `SymbolWitness` records by manuscript and provides:

- a bounded deterministic comparison of whole manuscript symbol sets;
- candidate witness matches based on lexical overlap in human-supplied labels
  and descriptions, plus exact description matches;
- a chronology timeline using only explicit year, year-range, and Arabic
  century expressions;
- explicit conflict handling when witnesses from one manuscript carry
  inconsistent date metadata;
- export and storage of corpus comparisons in `SymbolicDataGraph`, retaining
  all witness and source links even when no candidate match is found.

## Chronology policy

Supported date forms include `1450`, `1450-1475`, `15th c.`, and
`late 16th century`. Unclear expressions such as `circa 1450` remain
unparsed rather than being assigned an invented numerical interval. Conflicting
date metadata is not averaged or silently resolved.

A non-overlapping date range can indicate only that one supplied date range is
earlier than another. It does not show influence, contact, common origin, or
transmission.

## Epistemic and technical limits

- Similarity is a retrieval signal, not semantic equivalence.
- Described forms are human input, not OCR or visual recognition.
- No translation, archive crawler, provenance authentication, or source-quality
  ranking is performed.
- Human curation and independent primary-source review remain necessary.
- Processing is bounded and in-memory; no autonomous or background research is
  performed.
