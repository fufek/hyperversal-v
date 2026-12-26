# Grimoria Visual Folio Lab

This experiment adds the first image-backed workflow for manuscript folios. It
connects the source catalog to IIIF canvases, human-created symbol regions,
W3C Web Annotations, and the shared symbolic research graph.

## Current pipeline

1. A manuscript must already exist in `ManuscriptSourceCatalog`.
2. Its catalog record must contain an `iiif_manifest` resource.
3. `parse_iiif_manifest` extracts canvas IDs, labels, dimensions, image
   resource IDs and IIIF Image API service IDs from IIIF Presentation 2 or 3
   JSON supplied by the caller.
4. `FolioImageRecord` binds a canvas to a specific shelfmark/source, resource
   and folio reference.
5. A human creates a `SymbolAnnotation` with pixel `xywh` coordinates,
   observed form, transcription, shape tags, annotator and review status.
6. `visual_vector` computes normalized region geometry, aspect ratio, area
   fraction, tags and a digest of the transcribed observed form.
7. `crop_url` constructs an IIIF Image API crop URL from the service ID and
   the manually annotated rectangle. It does not retrieve the image.
8. `iiif_web_annotation` exports a W3C Web Annotation with a
   `FragmentSelector` targeting the canvas region.
9. `to_symbolic_graph` links the image region to its manuscript source and,
   when supplied, to the catalog's contextual symbol interpretation.

## What the numerical visual features mean

For a canvas with width (W) and height (H), an annotation rectangle
((x,y,w,h)) becomes:

- (x/W): horizontal position;
- (y/H): vertical position;
- (w/W): relative width;
- (h/H): relative height;
- (w/h): rectangle aspect ratio;
- (wh/(WH)): fraction of the canvas occupied.

Shape tags (for example `circle`, `cross`, `ligature`) are controlled
human annotations, not automatically detected properties. The SHA-256 digest
identifies the observed-form text string; it is not an image fingerprint.

These features can help retrieve similarly placed or proportioned marks and
organize a manually curated visual corpus. They cannot establish that two
handwritten signs are the same glyph, have the same meaning, or share a
historical origin. A later computer-vision experiment must add image-derived
features separately, record its model/version and preprocessing, and compare
its output against human-reviewed annotations.

## IIIF support and boundaries

- Parses supplied IIIF Presentation API 2 and 3 manifest JSON.
- Retains canvas and image service identifiers and dimensions.
- Produces IIIF Image API region URLs and W3C Web Annotation JSON.
- Does not fetch remote manifests or images, download full-resolution files,
  verify checksums of remote bytes, perform OCR, detect glyphs, segment pages,
  or infer semantic meaning.
- Canvas-to-folio mapping is explicit and human-supplied; a canvas label is not
  silently treated as a verified folio number.
- Coordinates must be within the declared canvas dimensions.
- A linked interpretation must belong to the same manuscript and folio.
- Image rights and IIIF Image API terms must be checked with the holding
  institution.

## Integration example

```python
import json
from hv5.grimoria_sources import load_catalog_json
from hv5.grimoria_visual import (
    FolioAnnotationStore, FolioImageRecord, SymbolAnnotation,
    parse_iiif_manifest,
)
from hv5.symbolic_data import SymbolicDataGraph

catalog = load_catalog_json("data/grimoria/source_catalog_seed.json")
manifest = json.load(open("harley-2407-manifest.json", encoding="utf-8"))
canvases = parse_iiif_manifest(manifest)

# The researcher verifies which canvas corresponds to the folio.
canvas = next(c for c in canvases if c.label == "Folio 2 verso")
store = FolioAnnotationStore(catalog)
store.add_image(FolioImageRecord(
    image_record_id="harley2407-f2v",
    source_id="bl-harley-2407",
    resource_id="bl-harley-2407-iiif",
    manifest_url="https://institution.example/manifest.json",
    canvas=canvas,
    folio_reference="f. 2v",
))

# Coordinates below are illustrative and must be measured on the real canvas.
store.add_annotation(SymbolAnnotation(
    annotation_id="harley2407-f2v-mark-001",
    image_record_id="harley2407-f2v",
    interpretation_id=None,
    xywh=(100, 200, 300, 450),
    label="unidentified mark",
    observed_form="",
    transcription="",
    annotator="researcher-id",
    review_status="unreviewed",
    shape_tags=("unclassified",),
))

print(store.crop_url("harley2407-f2v-mark-001"))
graph = SymbolicDataGraph()
catalog.to_symbolic_graph(graph, experiment_id="folio-study-001")
store.to_symbolic_graph(graph, experiment_id="folio-study-001")
```

The example intentionally uses a placeholder institutional URL and illustrative
coordinates. It must not be mistaken for an already fetched or inspected folio.

## Validation

Tests cover IIIF Presentation 2/3 manifest parsing, duplicate/missing canvases,
source and resource binding, folio consistency, coordinate bounds, normalized
features, crop URL construction, W3C annotation export, and graph integration.
