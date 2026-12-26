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

## Expanded source collation: priority pair and five-diagram claim (2026-12-26)

### Harley 2407 f.16v / Sloane 1171 f.120r

The British Library Harley 2407 catalogue explicitly states that many of its diagrams are copied in Sloane MS 1171, including this folio pair. It describes Harley f.16v as a full-page drawing of a spirit, sun, man, woman and toad. It also records that Ashmole copied the Harley f.16v illustration into *Theatrum chemicum britannicum* (1652), p.350. Thus the research comparison has three witnesses to pursue:
- Harley 2407 f.16v (digitised; IIIF manifest below)
- Sloane 1171 f.120r (catalogue correspondence confirmed; digitised image not yet located)
- Ashmole 1652, p.350 (printed reproduction; secondary witness)

Harley IIIF manifest:
https://bl.digirati.io/iiif/ark:/81055/vdc_100057740056.0x000001

The Sloane catalogue search record confirms a sixteenth-century, 122-folio illustrated alchemical collection, but the catalogue results located in this audit do not expose an IIIF/digitised-content link. This is not proof that no surrogate exists elsewhere. Do not infer the image from the folio description or replace it with a different manuscript.

### Bentick's five Harley–Egerton diagrams: what is and is not enumerated

Bentick explicitly states that Egerton 845 copies five diagrams from Harley 2407 and that these are unique to the two manuscripts. He gives one precise diagram pair in the chapter text: **Harley 2407 f.57r → Egerton 845 f.21v**. His discussion describes the Egerton image's concentric planetary arrangement, the Robert Freelove name-scroll, green pigment, and the same hand as earlier diagrams. He also describes a man and woman in an alchemical flask with a toad, snake and eagle among the copied imagery.

The British Library catalogue independently gives only grouped ranges: Harley ff.55r–57r ↔ Egerton ff.21r–21v, and Harley ff.57v/68r ↔ Egerton ff.15v–16r. Those grouped ranges cannot be expanded into five exact one-to-one pairs without inspecting the folios. We therefore record one exact pair and the remaining candidate folio groups as **unresolved**, rather than fabricate a five-row mapping.

Candidate collation inventory:
1. Harley f.57r ↔ Egerton f.21v — exact pair stated by Bentick; high-priority visual/textual comparison.
2. Harley ff.55r–57r ↔ Egerton ff.21r–21v — catalogue-attested range; individual diagram mapping within this range remains to be verified.
3. Harley f.57v ↔ Egerton ff.15r–16r — candidate from catalogue grouped range; exact Egerton folio not yet established.
4. Harley f.68r ↔ Egerton ff.15r–16r — candidate from catalogue grouped range; exact Egerton folio not yet established.
5. Fifth diagram in Bentick's count — individual folio pairing not isolated from the accessible prose/catalogue evidence yet; must be identified from the manuscript images and full chapter context before assigning a pair.

This is a worklist, not a claim that items 2–5 are four confirmed independent pairs. The five-diagram count is Bentick's scholarly statement; only the f.57r/f.21v pairing is individually explicit in the text retrieved during this audit.

### Research implications

The first comparison should include the Ashmole printed witness as a control. For Harley/Sloane, catalogue correspondence is confirmed but visual comparison is blocked pending a verified Sloane image. For Harley/Egerton, the f.57r/f.21v case can be tested first, while the other pairings remain provisional. In all cases, compare distinctive shared errors/details, image-text adjacency, page layout, hands, pigment and codex structure; visual resemblance alone does not establish a copying direction.

## Current status
The schema and catalogue-attested seed correspondences are recorded. Target images have not yet been independently compared in this experiment. Catalogue evidence is not presented as a new discovery.


## Follow-up digitisation audit (2026-12-26)

### Sloane 1171: an adjacent folio is online, but not the target recto

A public derivative image record has now been located for **Sloane 1171 f.120v**:
https://picryl.com/media/drawing-from-bl-sloane-1171-f-120v-8a9a99

Picryl identifies the source as the British Library and the originating item as *Collectanea de Lapide Philosophiae*. This demonstrates that at least one image from the manuscript has circulated through Europeana-linked public image aggregation. It does **not** provide f.120r. The requested f.120r remains unlocated and cannot be replaced by f.120v. Treat Picryl as a discovery pointer; before using its image as research evidence, record the underlying Europeana/BL identifier, image provenance, file digest, and reuse conditions.

Other indexed Sloane 1171 image records include ff.19v–20, f.101, ff.100v–101 and f.122. These confirm a broader set of digitised image derivatives, but do not establish availability of f.120r:
- https://picryl.com/media/ink-drawing-from-bl-sloane-1171-ff-19v-20-222dea
- https://picryl.com/media/image-from-bl-sloane-1171-f-101-d3f522
- https://picryl.com/media/sun-and-dragon-from-bl-sloane-1171-ff-100v-101-f55f4d

The current British Library catalogue/search records still do not expose a manuscript-level IIIF link for Sloane 1171. A direct request to the British Library remains the reliable next step for f.120r if no institutional image endpoint can be recovered from the Europeana metadata.

### Ashmole 1652: digitised copies of the printed book exist

The full 1652 *Theatrum chemicum britannicum* is available as a digitised book through the Library of Congress (520 page images) and Internet Archive; Science History Institute also provides a digitised collection with selected high-resolution images:
- Library of Congress: https://www.loc.gov/item/15004720/
- Internet Archive: https://archive.org/details/theatrumchemicum00ashm
- Science History Institute: https://digital.sciencehistory.org/works/hq37vp21f

The British Library catalogue explicitly identifies the Harley f.16v reproduction at p.350. The next verification step is to resolve the correct scan page in the full digitised copy, inspect the printed image, and record its image/page identifier. Availability of the book scan is confirmed; visual collation of p.350 against Harley f.16v has not yet been performed.

### Bentick's five-diagram statement: chapter text and evidence boundary

The full chapter text is accessible in a digitised PDF:
https://www.w.rexresearch1.com/AlchemyArchives/BentickLiteraturesAlchemy.pdf

In the chapter's discussion around printed pp.107–110, Bentick explicitly states that Egerton 845 copies five diagrams from Harley 2407. He individually describes the planetary diagram copied from Harley f.57r to Egerton f.21v, including the Freelove name-scroll and pigment/hand observations. He also describes a separate flask image with a man and woman, toad, snake and eagle. The text available in this passage does not provide a complete numbered list of all five folio pairs. The catalogue's grouped folio ranges also do not yield a safe one-to-one mapping. Therefore the exact five-pair inventory remains open; no missing pairs are to be inferred.

### Updated access status

- Sloane f.120r: **not located**.
- Sloane f.120v: public derivative image record located; adjacent folio only.
- Other Sloane 1171 images: several derivative image records located; not substitutes for f.120r.
- Ashmole p.350: full-book digital scans located; exact page image still to be resolved and visually checked.
- Harley f.16v: IIIF manifest known; prior workflow downloaded and validated a preview, but this experiment has not yet made a documented side-by-side image assessment.
- Bentick five diagrams: five-copy claim confirmed as his published statement; one exact Harley/Egerton pair independently isolated from the text; full five-pair map still unresolved.

### British Library route if f.120r remains unavailable

The Library's digitisation guidance asks for the shelfmark, title and exact folio side; it explicitly distinguishes recto (r) from verso (v). For this request the specification should be:

- Shelfmark: **Sloane MS 1171**
- Title: *Collectanea de Lapide Philosophiae* (catalogue title/description)
- Required side: **f.120r only** (recto/front); optionally request f.120v as context/control
- Preferred deliverable: digital image for research/reference; request colour photography if colour/pigment comparison is intended.
- Ask whether an existing surrogate or image file exists before commissioning new photography.

Important service limitation: the British Library states that scans are only supplied from surrogate copies; for original manuscripts, expert photography may be required. The exact service, permissions and costs should be confirmed with the Library before ordering. Official guidance:
https://www.bl.uk/services/digitisation
https://www.bl.uk/terms/imaging-services

The Library's current digitisation guidance states that standard imaging orders are processed within 30 working days after payment, subject to acceptance and item restrictions. This is a service estimate, not a confirmed quote or order.

The project cannot place this order on the user's behalf. Until an image is supplied or a trustworthy existing image is found, the comparison remains blocked.


## Readable data formats and Ashmole extraction

All research assertions are now kept in parallel formats:
- `data/grimoria/transmission_seed.json` — structured source data and access state.
- `data/grimoria/transmission_register.csv` — flat evidence ledger suitable for spreadsheets.
- `data/grimoria/transmission-data-dictionary.md` — field meanings and controlled vocabulary.
- `data/grimoria/README.md` — update and provenance rules.
- `ashmole-page350.md` — focused extraction and comparison protocol.

The CSV and JSON must be updated together. Every row has a stable ID, source URL, evidence status and limitation. Recto/verso notation is preserved exactly. Missing images, access leads and actual inspected images are different states.

A new GitHub Actions workflow, `.github/workflows/grimoria-ashmole-page350.yml`, retrieves the Internet Archive PDF, computes SHA-256, searches its text layer for the p.350 locator (*Spiritus, Anima, Corpus*) and renders candidate pages. It uploads the original PDF, candidate page images and a readable JSON report. The workflow has been added but has not yet been confirmed as run. A text match is only a locator; it cannot establish that the image is the Harley f.16v reproduction.

Useful page-level source links:
- LOC image sequence position 350: https://www.loc.gov/resource/rbc.2017gen04720/?sp=350
- Internet Archive BookReader page position 350: https://archive.org/details/theatrumchemicum00ashm/page/350/mode/2up
- Printed p.350 contents locator (*Spiritus, Anima, Corpus*): https://theemeraldtablet.com/books/ashmole-theatrum-chemicum-1652/

The printed page number, PDF page index and image sequence positions must be recorded separately and visually reconciled. No visual collation is claimed until the candidate image is inspected.


### Extraction workflow execution history

The first Ashmole extraction run (`51998700572`) failed during repository checkout, before setup, download or PDF processing. The log shows that checkout attempted to fetch the earlier event commit SHA after the branch had advanced; GitHub returned “couldn't find remote ref”. No source PDF or candidate image was produced. The workflow now checks out the current branch name (`github.ref_name`) to avoid pinning a superseded event SHA. A new run is required; extraction and image identification remain unverified.


### Ashmole p.350: retrieval and visual verification

The 1652 volume was successfully downloaded in GitHub Actions and the candidate page was rendered:
- Run: https://github.com/fufek/hyperversal-v/actions/runs/51999238333
- Artifact: https://api.github.com/repos/fufek/hyperversal-v/actions/artifacts/17931836286
- PDF SHA-256: `adb6c34a25a277dc7810724ad6eadc5e6dfd9994bc658528228f7d2233fdb1d6`
- Printed page 350 is PDF page 374 (zero-based index 373).
- Rendered image SHA-256: `24dd8b8d1d90acb0125514200914c1f32d87c2eec5d4287330a533e492069d87`.

The page was visually opened. The printed number 350 and plinth inscription “Spiritus, Anima, Corpus” are visible. The drawing is a vertical symmetrical composition with a cloud-borne head, a second radiant face, paired winged creatures, two human figures near the lower centre and the inscribed plinth. The OCR/text layer did not recognize the Latin inscription; it was confirmed visually. Thus the printed witness page is identified, not merely inferred from the contents locator.

This is not yet a direct Harley–Ashmole collation. The catalogue's copying statement is an institutional attestation; a direct comparison requires the Harley f.16v image itself.

A first automated attempt to retrieve Harley f.16v failed because the British Library manifest is IIIF Presentation 3, not Presentation 2. The retrieval script now supports both IIIF structures and the corrected run is pending. Until the Harley image is retrieved and inspected, the cross-witness comparison remains open.


### Direct Harley f.16v — Ashmole p.350 visual collation

Both original image files were retrieved, opened and compared side by side:
- Harley f.16v: British Library IIIF canvas c/40; SHA-256 `5e3bd8d1000cc2c1dce264e3ad0edd22429427f37db6fc9e88d1fd4fbdd45c79`.
- Ashmole p.350: PDF page 374 (zero-based 373); source PDF SHA-256 `adb6c34a25a277dc7810724ad6eadc5e6dfd9994bc658528228f7d2233fdb1d6`; rendered PNG SHA-256 `24dd8b8d1d90acb0125514200914c1f32d87c2eec5d4287330a533e492069d87`.
- CI retrieval and artifact: https://github.com/fufek/hyperversal-v/actions/runs/51999486726 (artifact 17932555345).

**Shared structure:** upper cloud register, upper anthropomorphic head/figure, radiant face below, paired winged/serpent-like flank creatures, vertical axis and pedestal.

**Differences:** Harley is coloured with yellow/ochre and red marks; Ashmole is monochrome. Harley's lower centre is dominated by a single body/figure with descending red strokes and a small lower creature-like form. Ashmole has two human figures facing/embracing between the flanking creatures. Ashmole's plinth inscription is legible as “Spiritus, Anima, Corpus”; the red writing on Harley's plinth is not yet fully transcribed. Ashmole places the engraving above printed verse beginning “Schal yow tel wyth hert mode”; Harley's image is a manuscript folio with marginal notes.

**Interim assessment:** this is a substantial compositional parallel with transformations, consistent with a derivative/reworked relationship and compatible with the British Library catalogue's copying statement. It does not independently establish direction of copying or rule out an intermediate exemplar. Textual collation remains pending; pigment correspondence cannot be tested directly against the monochrome print. No Sloane image was used.

The structured JSON and CSV ledgers contain the image hashes, artifact references, observations, differences and limitations. The dedicated record is `ashmole-page350.md`.


### New Sloane 1171 access lead: legacy illuminated-manuscript record

The Sloane Lab overview says the British Library Catalogue of Illuminated Manuscripts contains images and basic data for most Sloane Renaissance manuscripts and gives this specific legacy pointer for Sloane MS 1171:
https://www.bl.uk/catalogues/illuminatedmanuscripts/record.asp?MSID=1217

This is a stronger discovery lead than the generic catalogue search, but it does not yet prove that the endpoint resolves today or that f.120r is among the available images. A GitHub Actions probe was added to capture the legacy record HTML, outbound image links and any Wayback CDX snapshots. The first run failed before making the request because the job omitted the `requests` dependency; that workflow defect has been fixed. The corrected probe run is pending. Until the record is inspected, the f.120r status remains `not_located`.


### Sloane legacy record probe result

The legacy British Library URL cited by Sloane Lab was tested from GitHub Actions:
- Requested: `https://www.bl.uk/catalogues/illuminatedmanuscripts/record.asp?MSID=1217`
- HTTP response: 200, but redirected to `https://www.bl.uk/collection?MSID=1217`.
- Final page title: “British Library collections - The British Library”.
- The page contains no Sloane 1171 identifier and no f.120r/f.120v reference.
- Internet Archive CDX query returned an empty result (`[]`) for the exact legacy URL.
- Probe run: https://github.com/fufek/hyperversal-v/actions/runs/51999799544
- Audit artifact: https://api.github.com/repos/fufek/hyperversal-v/actions/artifacts/17931687322

Conclusion: the specific legacy MSID=1217 pointer is now a dead end; it no longer resolves to the old manuscript record, and no archived capture was found by this CDX query. This does **not** prove that no surrogate or other digitised copy exists elsewhere. The next practical route is a direct British Library query for an existing surrogate, image access, or digitisation of Sloane MS 1171 f.120r (recto), with f.120v requested as context only.


A ready-to-review, **unsent** British Library request is stored at `sloane-f120r-image-request.md`. It asks first whether a surrogate already exists, then about ordering colour imaging of f.120r and optional f.120v, with fees and rights. No request or paid order has been submitted.


### Further Sloane 1171 image-index leads (recto still missing)

A broader search found a cluster of Picryl/GetArchive derivative records attributed to British Library Sloane MS 1171:
- f.120v: https://picryl.com/media/drawing-from-bl-sloane-1171-f-120v-8a9a99 (also mirrored at https://jenikirbyhistory.getarchive.net/amp/media/drawing-from-bl-sloane-1171-f-120v-8a9a99).
- ff.19v–20: https://picryl.com/media/ink-drawing-from-bl-sloane-1171-ff-19v-20-222dea. This page is accessible and its related-items list links Sloane 1171 f.122 and f.120v.
- ff.100v–101: https://picryl.com/amp/media/sun-and-dragon-from-bl-sloane-1171-ff-100v-101-f55f4d (listed in search index; page could not be opened in this audit).
- f.122: https://picryl.com/media/drawing-from-bl-sloane-1171-f-122-ffa79c (linked as a related item from the ff.19v–20 page).

This establishes that public derivative records for several Sloane 1171 folios are indexed outside the current BL catalogue interface. It does **not** establish that the exact f.120r recto is available. The f.120v record is explicitly verso and is not substituted. No Sloane 120r image has been downloaded, identified or visually inspected.

Next technical lead: trace the underlying Europeana source record or original BL media identifier behind the Picryl/GetArchive derivative, then enumerate images associated with that same source object to test whether a separate f.120r asset exists. These third-party metadata pages are discovery leads, not primary evidence of manuscript contents.


### GetArchive access check (2026-12-26): f.120v record confirmed; f.120r still absent

A fresh public web lookup recovered the GetArchive/Picryl record for **Sloane MS 1171 f.120v**. The accessible Picryl record explicitly titles the asset “Drawing from BL Sloane 1171, f. 120v”, identifies the source as the British Library, and describes it as an image from *Collectanea de Lapide Philosophiae*. The GetArchive search index exposes download-size variants, including an original listed as 1024 × 1500 pixels. This is metadata about the derivative asset, not proof that this project has downloaded or inspected its pixel file.

The Picryl page's image link resolves to a GetArchive cache thumbnail URL, but the image endpoint could not be retrieved by the current download path. The alternate GetArchive page URL also could not be opened directly in the current web client. Therefore:
- f.120v: **record and dimensions listed; pixel file not retrieved or inspected in this check**.
- f.120r: **no matching GetArchive/Picryl record found in the targeted search**.
- Underlying Europeana record identifier: **not exposed**; Picryl displays only a generic Europeana link.
- No Sloane image hash or visual annotation is added.

Sources checked:
- Picryl record: https://picryl.com/media/drawing-from-bl-sloane-1171-f-120v-8a9a99
- GetArchive mirror: https://jenikirbyhistory.getarchive.net/amp/media/drawing-from-bl-sloane-1171-f-120v-8a9a99
- Alternate GetArchive mirror: https://garystockbridge617.getarchive.net/media/drawing-from-bl-sloane-1171-f-120v-8a9a99

The decision rule remains unchanged: do not mark a folio as image-compared until the actual file is downloaded, its recto/verso identity is verified from reliable provenance, its file signature and dimensions are checked, and its pixels are inspected. f.120v is not a substitute for f.120r. The three-witness comparison remains blocked pending the actual Sloane f.120r image.


## Implementation validation hardening (2026-12-26)

A follow-up validation pass adds stricter runtime checks to the research data model:

- Folio sequence indices must be actual non-negative integers (booleans and floats are rejected).
- Optional text fields must remain strings.
- Evidence limitations, comparison observations, and evidence references must be tuples of non-empty strings.
- Enum-valued fields must use their declared enum types.
- Corpus insertion methods reject records of the wrong dataclass type before dereferencing fields.
- Assessment evidence references are checked against the corpus; duplicate evidence IDs across support/counter lists are rejected to avoid accidental double-counting.
- JSON export intentionally serializes tuples as JSON arrays. Tests assert the exported JSON shape, not the in-memory tuple representation.

Regression tests cover these cases. This hardening validates structure and references; it does not validate the historical truth of a claim, image identity, or a transmission hypothesis.

## British Library enquiry status correction (2026-12-26)

The Sloane f.120r enquiry **was sent**, not merely drafted. Gmail sent-message record confirms delivery submission to `customer@bl.uk` on 2026-12-26 at 19:59:50 UTC, message ID `1a2b3f0280015f8e`, subject “Sloane MS 1171, f.120r — image availability and imaging enquiry”. The message asks for an existing surrogate/stable URL or imaging route and explicitly says not to begin paid work without approval. Status is now **awaiting reply**; no paid imaging order was placed.
