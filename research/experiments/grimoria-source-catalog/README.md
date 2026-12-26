# Grimoria source catalog and semantic codex

This experiment adds a small, curated catalog of institutional manuscript
records and a context-sensitive interpretation layer. It is a seed catalog,
not an archive crawler or a claim that every listed manuscript is fully
digitized.

## Seed records

1. **British Library, Harley MS 2407** — second half of the 15th century;
   Middle English and Latin. The institutional catalog supplies folio-level
   descriptions, provenance, physical details, bibliography and a IIIF
   manifest. The record describes a Mercury poem at f. 2v, a recipe title
   containing *mercuri* at f. 32r, and a Latin alchemical note containing
   *mercurio* at f. 51r.
2. **British Library, Sloane MS 3667** — catalog date range 14th–18th
   centuries, multilingual alchemical and chemical contents. The current
   record does not list a digital facsimile; the catalog is recorded without
   pretending the manuscript is digitized.
3. **Olomouc Research Library, M I 119 (Picatrix)** — Latin, paper, first
   half of the 16th century. The Manuscripta record links to a Manuscriptorium
   digital copy.

Every record distinguishes institutional catalog, digital facsimile, IIIF
manifest, edition, and transcription resources. Access and rights notes are
resource-specific; an open catalog does not imply unrestricted image reuse.

## How a symbol is interpreted

A symbol interpretation stores:

- the literal form or transcribed lexeme;
- manuscript and folio reference;
- a short source-attested phrase;
- the context recorded by the catalog or edition;
- a proposed meaning and semantic domain;
- interpretation status and evidence resource;
- optional controlled concept ID and confidence.

The initial Harley 2407 examples intentionally do **not** assign one universal
meaning to Mercury. The catalog describes a poem on Mercury at f. 2v, a recipe
title containing *mercuri* at f. 32r, and an alchemical note containing
*mercurio* at f. 51r. These are three source contexts. The first is not
automatically a metal; the latter two are not automatically identical to a
modern chemical substance. Inspection of the folios and scholarly editions is
needed before a controlled concept is assigned.

## How symbols are converted for computation

The converter performs reproducible, inspectable operations:

1. Unicode NFC normalization of the transcribed form;
2. preservation of Unicode code points;
3. tokenization of the literal form and the cited context;
4. optional controlled concept IDs, only for source-attested or scholarly
   interpretations;
5. optional overlap of manuscript date ranges.

The comparison score uses default weights: form 0.20, context 0.40, controlled
concept 0.30, chronology 0.10. Missing dimensions are omitted and remaining
weights are renormalized. The component values and actual weights are returned
so a researcher can audit the score.

For numerical experiments, `numeric_vocabulary()` builds a deterministic
corpus-specific vocabulary and `numeric_vector()` produces a one-hot vector
for lexical, context, and source-backed concept features. The vocabulary has a
SHA-256 digest so runs can record exactly which dimensions were used. Date
bounds are emitted separately as normalized year metadata, not mixed into
symbol identity. This supports transparent clustering and retrieval experiments
without inventing a universal numeric value for a glyph. A vector from one
vocabulary version must not be compared with a different vocabulary version.

This is a **retrieval score**, not a probability that two signs mean the same
thing. Unicode code points do not capture handwritten shape, stroke order,
colour, layout or image geometry. The next visual-analysis stage would need
image regions and IIIF canvas coordinates, human-verified annotations, and
image features kept separate from linguistic meaning.

## What this does not claim

- No universal occult, energetic, or numerological value is assigned.
- No symbol meaning is inferred from shape alone.
- No live synchronization with library APIs, OCR, translation, or image
  recognition is performed.
- No chemical or ritual procedure is operationalized.
- Catalog metadata, manuscript readings, scholarly interpretations, and
  hypotheses remain distinct evidence classes.
- The initial three records are a verifiable starting corpus, not a
  representative sample of all alchemical or magical manuscripts.

## Sources

- British Library, Harley MS 2407:
  https://searcharchives.bl.uk/catalog/040-002048238
- British Library IIIF manifest for Harley MS 2407:
  https://bl.digirati.io/iiif/ark:/81055/vdc_100057740056.0x000001
- British Library, Sloane MS 3667:
  https://searcharchives.bl.uk/catalog/040-002116057
- Manuscripta, Olomouc Research Library, M I 119:
  https://manuscripta.cz/manuscript/VKOL_M_I_119/
- Manuscriptorium digital copy of M I 119:
  https://www.manuscriptorium.com/hub/catalog/default/detail/single/manuscriptorium%7CAIPDIG-VKO___M_I_119_____1U24RFB-cs?lang=en
- e-codices TEI-P5 metadata guidance:
  https://www.e-codices.ch/en/about/metadata
