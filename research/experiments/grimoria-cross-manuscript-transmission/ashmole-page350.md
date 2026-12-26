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
- The correct printed p.350 image has not yet been visually verified in this experiment.
- No Harley–Ashmole visual comparison has yet been completed.
- The Sloane f.120r image remains a separate unresolved requirement.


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

This confirms the identity of Ashmole's printed witness page. It does **not** yet establish a direct visual match with Harley f.16v: that comparison requires the actual Harley f.16v image to be retrieved, opened and compared. The catalogue's statement that Ashmole copied Harley f.16v remains a separately attributed institutional provenance statement.

### Harley f.16v retrieval extension

The Python CI extraction job was extended to fetch Harley MS 2407 f.16v from the already verified British Library IIIF manifest and include it in the same artifact with a SHA-256 checksum. The first attempt failed because the manifest uses IIIF Presentation 3 (`items[].items[].body`), while the script initially expected Presentation 2 (`sequences[].canvases[].images[].resource`). The script has now been updated to support both structures. The corrected retrieval run is pending; no Harley image comparison is claimed yet.
