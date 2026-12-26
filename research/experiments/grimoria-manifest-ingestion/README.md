# Grimoria: Harley MS 2407 manifest ingestion pilot

## Source status (2026-12-26)

The British Library catalogue record for **Harley MS 2407** is publicly
discoverable and identifies digitised content through the BL IIIF viewer.
The catalogue describes the manuscript as second half of the 15th century
and records a Middle English poem on Mercury at **f. 2v**. This establishes
the textual location and availability of a digitised item; it does not
identify a particular glyph on the page.

- Catalogue record:
  https://searcharchives.bl.uk/catalog/040-002048238
- IIIF viewer:
  https://iiif.bl.uk/uv/#?manifest=https://bl.digirati.io/iiif/ark:/81055/vdc_100057740056.0x000001
- Manifest URL:
  https://bl.digirati.io/iiif/ark:/81055/vdc_100057740056.0x000001

The manifest endpoint could not be retrieved in the current research session:
the direct manifest URL was inaccessible through the available page retrieval
path, and a direct network attempt from the execution environment failed at DNS
resolution. The viewer shell loaded, but its embedded manifest data was not
exposed. Consequently, no canvas ID, dimensions, image service, or folio image
has been independently verified here.

## New bounded retrieval helper

`hv5.grimoria_manifest.fetch_iiif_manifest(url)` now provides a reproducible
way to attempt retrieval from an environment with network access. It:

- requires HTTPS and rejects URL credentials;
- uses a timeout and a configurable maximum response size;
- checks that the final URL remains HTTPS;
- decodes UTF-8 JSON and validates the canvas list with the existing IIIF
  Presentation 2/3 parser;
- returns the requested/final URLs, byte count, SHA-256 digest, parsed payload,
  and canvas metadata.

It does not download image bytes, inspect pixels, or decide which canvas is
folio 2v. Network failures are surfaced to the caller rather than hidden.
The helper is tested with mocked responses; CI tests do not claim that the
British Library endpoint was reached.

## Evidence boundary and next experiment

Verified from the institutional catalogue: shelfmark, broad dating, digitised
content link, and the catalogue's description of a Mercury poem at f. 2v.

Not yet verified: manifest JSON, Presentation API version, canvas inventory,
canvas-to-folio mapping, image dimensions/service, and the appearance of any
Mercury glyph or symbol on the page.

After running the retrieval helper, a researcher must inspect the actual
canvas image and document the evidence used to map it to f. 2v. Only then may
a human-reviewed annotation be added with measured pixel coordinates. No
illustrative test coordinates or catalog wording may be represented as an
image observation.
