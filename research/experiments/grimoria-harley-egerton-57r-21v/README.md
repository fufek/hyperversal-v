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

The British Library IIIF manifest is:

`https://bl.digirati.io/iiif/ark:/81055/vdc_100057740056.0x000001`

The exact canvas `c/121` is labelled `f.57r`. Its canvas metadata advertises 4787 × 6363 px. The delivered `/full/max/` JPEG decodes to 3762 × 5000 px (3,280,267 bytes), SHA-256 `024636ac34ea3e1612c2c55c43b5ba8c68f8c11bdcea331bf731bc84a44cb754`. The canvas/delivered-JPEG discrepancy remains unresolved; the JPEG is not represented as a preservation master.

The JPEG has been visually inspected at full-page scale and enlarged regions. Preliminary report `VIS-HARLEY-2407-F57R-001` is stored at `data/grimoria/visual_inspections/harley-ms-2407-f57r.preliminary.json`. The diagram geometry and visible labels are recorded as preliminary visual observations. The proposed readings `Aer/Aër`, `Ignis`, `Terra`, and `Aqua` remain tentative and require independent palaeographical confirmation. No diplomatic transcription exists.

### Egerton MS 845 f.21v

The current British Library catalogue record reports **Digitised Content: No**. This does not prove that no internal surrogate exists, but it means the catalogue does not currently expose an online IIIF route for the manuscript.

Two image leads were found:

- The British Library itself published an image captioned as Egerton MS 845 f.21v in its 24 January 2017 blog post, [“Stars in Their Eyes: Art and Medieval Astronomy”](https://www.bl.uk/stories/blogs/posts/stars-in-their-eyes-art-and-medieval-astronomy). This is an institutional web reproduction; it has not been established as the preservation master or a full-resolution surrogate.
- [Picryl's f.21v derivative record](https://picryl.com/media/constellations-from-bl-eg-845-f-21v-ad2446) attributes the image to the British Library and points generically to Europeana. It is a discovery lead only, not an authenticated original file. The generic Europeana link does not identify a recoverable record identifier.

The British Library blog caption describes the image as a drawing of the moon and zodiac constellations, while Bentick discusses the same folio as an alchemical/astrological diagram. This difference in descriptive framing is retained as a source discrepancy; Grimoria does not silently reconcile it.

### Institutional enquiry

A Gmail draft has been prepared to ask the British Library whether a higher-resolution surrogate/preservation image for Egerton MS 845 f.21v exists, whether it can be supplied through IIIF or as a research image, and what rights/fees apply. The draft explicitly states that no chargeable imaging, order or paid service may be initiated without prior explicit approval. **The message has not been sent.**

## What Grimoria has not done

- Retrieved and verified an institutional image for Egerton f.21v.
- Authenticated the British Library blog reproduction as an original or full-resolution surrogate.
- Retrieved Egerton f.21v from an institutional original/master endpoint.
- Obtained independent palaeographical confirmation of the tentative Harley label readings.
- Performed a side-by-side comparison of verified institutional images.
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

An institutional enquiry about an Egerton f.21v surrogate was sent to the British Library on 2026-12-26; no reply had been received at the latest inbox check. A follow-up also asks whether a manuscript specialist can independently assess the tentative Harley f.57r readings. No paid imaging or other chargeable work was authorised.

The structured record is stored separately at `data/grimoria/comparisons/harley_2407_f57r__egerton_845_f21v.json`.