# Grimoria: cross-manuscript transmission experiment

## Research question
Do selected alchemical illustrations and their accompanying texts in British Library Harley MS 2407, Egerton MS 845, and Sloane MS 1171 indicate direct copying, a shared earlier exemplar, or independent reuse of a visual convention?

This experiment combines image, text, page layout, codicology, chronology, and reader history. It does not infer transmission from a motif label or a single visual similarity score.

## Catalogue-attested starting correspondences

| Harley 2407 | Egerton 845 | Sloane 1171 |
|---|---|---|
| ff. 55r–57r | ff. 21r–21v | — |
| ff. 57v, 68r | ff. 15v–16r | f. 122r (Harley f.57v) |
| f. 16v | — | f. 120r |

These are leads transcribed from the British Library catalogue, not independent image matches produced by this project. Eoin Bentick's study reports that Egerton 845 reproduces five diagrams from Harley 2407 and discusses selection and recontextualisation of diagrams and gnomic poems.

## Competing hypotheses
1. **Direct copying** — distinctive details, errors, omissions, sequence, and page-level features support a direct exemplar relationship.
2. **Common ancestor** — shared distinctive features exist, but evidence does not support direct copying between the surviving witnesses.
3. **Independent reuse** — similarities are explained by a circulating motif or technical convention while local execution and context differ.
4. **Shared convention** — common iconographic grammar without enough evidence to reconstruct a specific path.
5. **Unresolved** — evidence is insufficient or contradictory.

A comparison can leave multiple hypotheses live. Assessments remain provisional and retain counter-evidence.

## Data model
`hv5.grimoria_transmission` stores manuscript records and qualified date notes; folio references and quire/layout notes; evidence records with source, locator, kind and limitations; illustration witnesses; separate visual, textual and layout observations; and explicit assessments with supporting and counter-evidence IDs.

The corpus is append-only in memory with deterministic JSON export. Every comparison must link to two known witnesses and known evidence. No similarity score is treated as probability.

## Protocol
### 1. Image witnesses
- Retrieve institutional catalogue records and IIIF manifests.
- Confirm canvas-to-folio mapping; do not infer folio labels from canvas order.
- Record image service, dimensions, rights, crop coordinates and source digest.
- Annotate manually before any computer-vision experiment.
- Compare composition, relative placement, orientation, figure count/order, distinctive details, omissions, corrections, pigments, line work and copying errors.

### 2. Textual collation
For illustrated and adjacent folios record incipit/explicit, language, headings, rubrics, captions, labels, word order, variants, omissions, additions, shared errors, and whether image-text pairing remains stable. Textual and visual similarity are separate evidence channels.

### 3. Page and codex structure
Record folio sequence, quire signatures, catchwords, ruling, dimensions, support, margins, blank spaces, image scale and placement, scribal hands, inks/pigments and later additions. Track whether material is excerpted, reordered or recontextualised. Unknown features stay unknown.

### 4. Evaluate hypotheses
Use a source-critical matrix, not a single score. Distinctive shared errors, unusual details, matching sequence and textual variants may support copying. Chronological incompatibility, independent adaptations, or a wider convention may weaken it. Record counterexamples and alternatives.

## Seed sources
- Harley 2407: https://searcharchives.bl.uk/catalog/040-002048238
- Egerton 845: https://searcharchives.bl.uk/catalog/032-001983909
- Sloane 1171 catalogue search: https://searcharchives.bl.uk/?q=Sloane%20MS%201171
- Eoin Bentick, “British Library, MS Harley 2407,” *Literatures of Alchemy in Medieval and Early Modern England* (online 17 Dec 2022): https://www.cambridge.org/core/books/abs/literatures-of-alchemy-in-medieval-and-early-modern-england/british-library-ms-harley-2407/F3DFA690B60F3D9D8C202CD9D15C3C3A

## Cautions
- Harley 2407 is a multi-layered codex: six booklets, predominantly two fifteenth-century scribes, with later hands and annotations.
- Egerton 845 includes material dated to the fifteenth and sixteenth centuries; its date range is composite.
- Sloane 1171 is catalogued as a sixteenth-century, 122-folio alchemical collection.
- Harley 2407 f.2v's numerical sequence is catalogued as a variant of the Josephus Problem, a mathematical puzzle, not evidence of an occult glyph.
- Catalogue correspondence is not a substitute for direct inspection of image files and folios.
- No claims about magical efficacy are made.

## Planned next tests
1. Retrieve and inspect target folio images from institutional sources.
2. Establish precise canvas-to-folio mapping and source digests.
3. Build paired visual annotations for each correspondence.
4. Collate adjacent text and page layout.
5. Add chronology, scribal hands, quire structure and reader history.
6. Compare transmission hypotheses and publish negative as well as positive findings.

## Interim source audit: priority pair and digitisation access (2026-12-26)

### Priority pair: Harley 2407 f.16v / Sloane 1171 f.120r

The Harley catalogue explicitly describes f.16v as a full-page alchemical drawing of a spirit, sun, man, woman and toad, and explicitly pairs it with Sloane 1171 f.120r. The same catalogue record provides a IIIF viewer/manifest for Harley 2407:
https://bl.digirati.io/iiif/ark:/81055/vdc_100057740056.0x000001

The Sloane 1171 catalogue entry confirms a sixteenth-century paper codex of 122 folios, illustrated with figures. The catalogue search result and parent Sloane hierarchy record located in this audit did not expose a digitised-content/IIIF link for Sloane 1171. This is an access finding, not proof that no digital surrogate exists elsewhere. No direct image comparison can be claimed until a trustworthy image of f.120r is obtained and its folio identity verified.

**Immediate protocol for this pair**
1. Resolve Harley manifest canvas for f.16v; preserve manifest URL, canvas ID, dimensions, image service, image digest and rights metadata.
2. Seek a Sloane 1171 f.120r surrogate through the British Library item record / IIIF services or a separately documented institutional source. Do not guess a manifest identifier.
3. Once both images are available, annotate independently before side-by-side comparison: figures, gestures, orientation, container/background, line order, labels, colours, omissions, corrections and page margins.
4. Collate text on the facing/adjacent folios and record whether the diagram is integrated into the same textual sequence in both codices.
5. Keep the catalogue's asserted correspondence as a separate evidence item from the project's own observations.

### Additional control witness: Ashmole's 1652 printed reproduction

The British Library catalogue's provenance note states that Elias Ashmole copied the illustration from Harley 2407 f.16v into *Theatrum chemicum britannicum* (1652), p.350. This gives us a third, later witness for the priority image: Harley f.16v → Ashmole 1652 p.350, alongside the catalogue-attested Harley f.16v ↔ Sloane f.120r correspondence. The printed reproduction can help distinguish features already present in Harley from later reinterpretation or reproduction changes. It is not a substitute for the Sloane image and does not by itself establish the route by which Sloane acquired its version.

### Bentick's Harley–Egerton transmission claim

Bentick states that Egerton 845 copies five diagrams from Harley 2407 and that these diagrams are unique to the two manuscripts; he discusses Robert Freelove's selection and recontextualisation of diagrams and gnomic poems. One concrete example discussed in the chapter is the diagram on Harley 2407 f.57r copied to Egerton 845 f.21v. Bentick notes the green pigment on Freelove's name-scroll and its relation to the mercury circle in the Egerton diagram, and identifies the same hand in earlier diagrams. This is a published scholarly interpretation to test, not an independent finding of this experiment.

The British Library catalogue supplies broader correspondence groups: Harley ff.55r–57r with Egerton ff.21r–21v, and Harley ff.57v/68r with Egerton ff.15v–16r. These grouped folio references are not by themselves a one-to-one inventory of all five diagrams. The exact five witnesses and their folio-level pairings must be collated from Bentick's chapter and the manuscript images before the project assigns five individual comparison IDs.

Bentick source (chapter; see discussion around printed pp.107–110):
https://www.cambridge.org/core/books/abs/literatures-of-alchemy-in-medieval-and-early-modern-england/british-library-ms-harley-2407/F3DFA690B60F3D9D8C202CD9D15C3C3A

### Evidence state after this audit

- **Catalogue attestation:** Harley f.16v ↔ Sloane f.120r.
- **Catalogue description:** Harley f.16v is a full-page drawing with spirit, sun, man, woman and toad.
- **Published secondary claim:** Egerton 845 copies five diagrams from Harley 2407; Bentick discusses Freelove's selection and recontextualisation.
- **Not yet independently verified:** Sloane f.120r image; direct visual comparison; exact full five-diagram mapping; text/page-layout collation across each pair.
- **No conclusion yet:** direct copying versus common exemplar versus independent reuse for the Sloane pair. Bentick's published case for the Egerton copies remains attributed to Bentick pending our own collation.

## Current status
The schema and catalogue-attested seed correspondences are recorded. Target images have not yet been independently compared in this experiment. Catalogue evidence is not presented as a new discovery.
