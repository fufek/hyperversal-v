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
