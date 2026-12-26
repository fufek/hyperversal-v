# Grimoria research record: Harley MS 2407 f.57r → Egerton MS 845 f.21v

**Record ID:** `harley_57r__egerton_21v`  
**Research status:** literature/catalogue attested; original-image retrieval pending  
**Project assessment:** unresolved  
**Relationship to other work:** independent comparison record; not part of the Harley f.16v–Ashmole p.350 migration or its asset-ingestion workflow.

## What is established by sources

1. The British Library catalogue groups Harley MS 2407 ff.55r–57r with Egerton MS 845 ff.21r–21v. This is a range-level catalogue correspondence; it must not be expanded into individual one-to-one folio pairs without further evidence.
2. Eoin Bentick explicitly discusses the planetary diagram on Harley f.57r as copied in Egerton f.21v. His broader published claim is that Egerton 845 reproduces five diagrams from Harley 2407.
3. Bentick discusses the Robert Freelove name-scroll and pigment/hand context in relation to the Egerton diagram. These remain attributed observations from the publication, not observations made by Grimoria.

## Image-access audit (2026-12-26)

### Harley MS 2407 f.57r

The British Library catalogue reports full digital coverage and links the manuscript's IIIF manifest:

`https://bl.digirati.io/iiif/ark:/81055/vdc_100057740056.0x000001`

The exact canvas for f.57r has not yet been resolved. No original bytes, dimensions or SHA-256 digest have been recorded for this folio. The IIIF manifest is an institutional retrieval route, not proof that the target canvas has already been downloaded and identified.

### Egerton MS 845 f.21v

The current British Library catalogue record reports **Digitised Content: No**. This does not prove that no internal surrogate exists, but it means the catalogue does not currently expose an online IIIF route for the manuscript.

Two image leads were found:

- The British Library itself published an image captioned as Egerton MS 845 f.21v in its 24 January 2017 blog post, [“Stars in Their Eyes: Art and Medieval Astronomy”](https://www.bl.uk/stories/blogs/posts/stars-in-their-eyes-art-and-medieval-astronomy). This is an institutional web reproduction; it has not been established as the preservation master or a full-resolution surrogate.
- [Picryl's f.21v derivative record](https://picryl.com/media/constellations-from-bl-eg-845-f-21v-ad2446) attributes the image to the British Library and points generically to Europeana. It is a discovery lead only, not an authenticated original file. The generic Europeana link does not identify a recoverable record identifier.

The British Library blog caption describes the image as a drawing of the moon and zodiac constellations, while Bentick discusses the same folio as an alchemical/astrological diagram. This difference in descriptive framing is retained as a source discrepancy; Grimoria does not silently reconcile it.

### Institutional enquiry

A Gmail draft has been prepared to ask the British Library whether a higher-resolution surrogate/preservation image for Egerton MS 845 f.21v exists, whether it can be supplied through IIIF or as a research image, and what rights/fees apply. The draft explicitly states that no chargeable imaging, order or paid service may be initiated without prior explicit approval. **The message has not been sent.**

## What Grimoria has not done

- Retrieved and verified the original image bytes for Harley f.57r or Egerton f.21v.
- Verified the Harley IIIF canvas-to-folio mapping for f.57r.
- Authenticated the British Library blog image as an original or full-resolution surrogate.
- Retrieved the Egerton image from an institutional original/master endpoint.
- Recorded original image dimensions, rights metadata or SHA-256 digests for either target folio.
- Performed an independent side-by-side visual inspection.
- Collated inscriptions, adjacent text, page layout, hands, pigments or codicological structure.
- Enumerated the other four individual diagram pairings in Bentick's five-diagram claim.

Accordingly, the machine-readable comparison has empty observation arrays and status `requires_image_inspection`. Both illustration witnesses also carry that status. The assessment is `unresolved`; Bentick's direct-copy interpretation is retained as a cited secondary claim, not promoted to a Grimoria finding.

## Next research steps

1. Resolve the Harley f.57r IIIF canvas and retrieve the exact institutional image bytes.
2. Obtain confirmation from the British Library about the Egerton f.21v surrogate and its provenance; do not approve fees without explicit authorisation.
3. Preserve original bytes, source URLs, rights metadata and newly computed SHA-256 digests.
4. Inspect and annotate each verified image independently before side-by-side comparison.
5. Compare distinctive details, diagram geometry, labels, errors/omissions, pigments and line work.
6. Collate adjacent text and page layout; record counter-evidence and alternative transmission hypotheses.
7. Only after this work, revise the comparison status and assessment with explicit evidence links.

The structured record is stored separately at `data/grimoria/comparisons/harley_2407_f57r__egerton_845_f21v.json`.