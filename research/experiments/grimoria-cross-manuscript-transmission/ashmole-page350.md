# Ashmole 1652, p.350 — extraction and comparison record

## Research target

British Library's Harley 2407 catalogue states that Elias Ashmole copied the illustration from Harley MS 2407 f.16v into *Theatrum chemicum britannicum* (1652), p.350. The same catalogue identifies Harley f.16v as a full-page alchemical drawing of a spirit, sun, man, woman and toad.

Primary source records:
- Harley 2407 catalogue: https://searcharchives.bl.uk/catalog/040-002048238
- Library of Congress digitised edition: https://www.loc.gov/item/15004720/
- LOC page sequence: https://www.loc.gov/resource/rbc.2017gen04720/?sp=350
- Internet Archive viewer at page position 350: https://archive.org/details/theatrumchemicum00ashm/page/350/mode/2up
- Internet Archive item: https://archive.org/details/theatrumchemicum00ashm
- Science History Institute digitised collection: https://digital.sciencehistory.org/works/hq37vp21f

## Important pagination distinction

The printed page number, PDF page index, LOC image sequence number, and Internet Archive BookReader page position are not necessarily identical. Do not treat sp=350, PDF page 350, or BookReader /page/350/ as proof that the displayed image is printed p.350 until the printed folio/page number and content are visually verified.

The catalogue says the f.16v illustration was copied on p.350. The contents of the printed volume place *Spiritus, Anima, Corpus* at p.350, which is a useful text-layer locator. This is a candidate locator, not a visual identification.

## Automated extraction workflow

Workflow: .github/workflows/grimoria-ashmole-page350.yml

It:
1. queries Internet Archive metadata for the digitised 1652 item;
2. selects an available PDF and downloads it;
3. calculates SHA-256;
4. searches the PDF text layer for Spiritus, Anima, Corpus and printed page number 350;
5. renders candidate pages as PNG;
6. uploads source PDF, candidate renders and a JSON report as a GitHub Actions artifact retained for 90 days.

The workflow is a locator and retrieval aid. It does not declare any candidate to be the Harley f.16v illustration. A researcher must inspect the printed page number, image content, captions and surrounding text.

## Manual comparison protocol

Once the correct printed page is verified:
- preserve the full PDF and page render;
- record SHA-256 for both source PDF and extracted image;
- record the PDF page index and printed page number separately;
- compare the Ashmole engraving with Harley f.16v: figure count, placement, orientation, labels, frame, linework, omissions, additions and print-specific transformations;
- note whether the printed witness is a faithful reproduction, a re-engraving, or a modified composition;
- do not infer Sloane's source or copying direction from Harley–Ashmole alone.

## Current status

- Full digitised copies are located at LOC and Internet Archive.
- The correct printed p.350 image has been retrieved and visually verified (printed page 350 = PDF page 374, zero-based index 373).
- Harley f.16v was also retrieved from the BL IIIF manifest and directly compared with Ashmole p.350; observations and differences are documented below.
- The Sloane f.120r image remains a separate unresolved requirement; it was not substituted by f.120v.


## Workflow execution note

The first extraction workflow run (51998700572) failed before the download step: checkout attempted to fetch the event's earlier commit SHA after the branch had advanced, and GitHub no longer resolved that SHA as a remote ref. No PDF was downloaded and no candidate page was rendered in that run.

The workflow was corrected to checkout the current branch name (`github.ref_name`) instead of the event SHA. A subsequent run is required to validate this correction and the PDF extraction. The failed run is retained in the audit history and is not counted as a test of the extraction logic.


## Verified retrieval result (2026-12-26)

A successful GitHub Actions run retrieved the Internet Archive PDF:
- Workflow run: https://github.com/fufek/hyperversal-v/actions/runs/51999238333
- Artifact: https://api.github.com/repos/fufek/hyperversal-v/actions/artifacts/17931836286
- Artifact name: `grimoria-ashmole-page350` (retention until 2027-03-26)
- Source file: `theatrumchemicum00ashm.pdf`
- PDF SHA-256: `adb6c34a25a277dc7810724ad6eadc5e6dfd9994bc658528228f7d2233fdb1d6`
- PDF contains 524 pages.
- The printed page 350 is PDF page 374 (zero-based index 373).
- Rendered page PNG SHA-256: `24dd8b8d1d90acb0125514200914c1f32d87c2eec5d4287330a533e492069d87`.

### Direct visual identification

The rendered page was opened and visually inspected. The scan visibly carries printed page number **350** at upper left. The illustration's plinth is inscribed **“Spiritus, Anima, Corpus.”** The composition is vertically arranged and broadly symmetrical: a cloud-borne upper head, a second radiant/solar face, paired winged creatures, two human figures near the lower centre, and a labelled plinth. The page is followed by verse beginning with the Three Kings passage.

The text-layer OCR did **not** recognize the Latin inscription; the locator found the page by the printed number 350. The inscription was confirmed from the rendered image, not inferred from OCR. The page identity is therefore visually verified as printed p.350.

This confirms the identity of Ashmole's printed witness page. The actual Harley f.16v image was subsequently retrieved, opened and directly compared; see the comparison section below. The catalogue's statement that Ashmole copied Harley f.16v remains a separately attributed institutional provenance statement, while the visual comparison itself does not prove direction of copying.

### Harley f.16v retrieval extension

The Python CI extraction job was extended to fetch Harley MS 2407 f.16v from the already verified British Library IIIF manifest and include it in the same artifact with a SHA-256 checksum. The first attempt failed because the manifest uses IIIF Presentation 3 (`items[].items[].body`), while the script initially expected Presentation 2 (`sequences[].canvases[].images[].resource`). The script has now been updated to support both structures. The corrected retrieval succeeded; the actual Harley image is recorded below with its canvas identifier, checksum and visual comparison.


## Direct visual comparison: Harley f.16v and Ashmole p.350

The actual Harley f.16v image was retrieved from the British Library IIIF Presentation 3 manifest and visually opened. It was compared side-by-side with the verified Ashmole p.350 render.

Harley source:
- IIIF manifest: https://bl.digirati.io/iiif/ark:/81055/vdc_100057740056.0x000001
- Canvas: `https://bl.digirati.io/images/ark:/81055/vdc_100057740058.0x000028/canvas/c/40`
- Image: `https://bl.digirati.io/images/ark:/81055/vdc_100057740058.0x000028/full/1800,/0/default.jpg`
- Image SHA-256: `5e3bd8d1000cc2c1dce264e3ad0edd22429427f37db6fc9e88d1fd4fbdd45c79`
- 977,183 bytes; JPEG; artifact run 51999486726, artifact 17932555345.

Ashmole:
- PDF SHA-256: `adb6c34a25a277dc7810724ad6eadc5e6dfd9994bc658528228f7d2233fdb1d6`
- Printed p.350 = PDF page 374 (zero-based index 373).
- Rendered page SHA-256: `24dd8b8d1d90acb0125514200914c1f32d87c2eec5d4287330a533e492069d87`.

### Shared visual structure

Both images show:
- an upper cloud register;
- an anthropomorphic head/figure in the upper part;
- a radiant or solar face below it;
- paired winged/serpent-like creatures flanking the centre;
- a strong vertical axis and a pedestal/plinth at the bottom.

### Differences and transformations

- Harley is a coloured manuscript drawing with yellow/ochre washes and red annotations or flame-like strokes; Ashmole is a monochrome printed engraving.
- Harley's lower central area is dominated by a single body/figure with red descending strokes and a small lower creature-like form. Ashmole instead presents two human figures facing or embracing between the flank creatures.
- Ashmole's plinth inscription is clearly “Spiritus, Anima, Corpus”. Harley has red writing on its plinth, but its exact reading has not been established here.
- Ashmole integrates the engraving into a printed page above verse beginning “Schal yow tel wyth hert mode”. Harley presents the drawing as a manuscript folio with marginal notes.

### Interim assessment

The two witnesses share a distinctive compositional skeleton and several corresponding visual elements, but the lower central group and graphic treatment are substantially transformed. This is consistent with a derivative or reworked relationship and is compatible with the British Library catalogue's statement that Ashmole copied Harley f.16v. Visual similarity alone does not establish copying direction or exclude an intermediate model.

Textual collation remains pending: Harley's marginal and plinth writing has not been fully transcribed, and the adjacent verses have not been compared line by line. Pigment correspondence cannot be tested directly because Ashmole's witness is a monochrome engraving. No Sloane image was used or substituted.
