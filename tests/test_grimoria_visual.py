import json
from pathlib import Path

import pytest

from hv5.grimoria_sources import load_catalog_json
from hv5.grimoria_visual import (
    FolioAnnotationStore,
    FolioImageRecord,
    IIIFCanvas,
    SymbolAnnotation,
    parse_iiif_manifest,
)
from hv5.symbolic_data import SymbolicDataGraph


DATA = Path(__file__).parents[1] / "data" / "grimoria" / "source_catalog_seed.json"


def _catalog():
    return load_catalog_json(DATA)


def _image(catalog, folio="f. 2v"):
    return FolioImageRecord(
        image_record_id="harley2407-f2v-image",
        source_id="bl-harley-2407",
        resource_id="bl-harley-2407-iiif",
        manifest_url="https://example.org/manifest.json",
        canvas=IIIFCanvas(
            canvas_id="https://example.org/canvas/2v",
            label="Folio 2 verso",
            width=4000,
            height=6000,
            image_service_id="https://example.org/iiif/2v",
            image_resource_id="https://example.org/iiif/2v/full/max/0/default.jpg",
        ),
        folio_reference=folio,
    )


def _annotation():
    return SymbolAnnotation(
        annotation_id="harley2407-f2v-mercury-mark",
        image_record_id="harley2407-f2v-image",
        interpretation_id="harley2407-f2v-mercury",
        xywh=(100, 200, 300, 450),
        label="Mercury-related mark",
        observed_form="☿",
        transcription="Mercury",
        annotator="researcher-1",
        review_status="human_reviewed",
        shape_tags=("circle", "cross", "hand-drawn"),
        note="Illustrative human annotation; inspect folio before asserting glyph identity.",
    )


def test_parse_iiif_presentation_3_canvas_and_image_service():
    manifest = {
        "@context": "http://iiif.io/api/presentation/3/context.json",
        "type": "Manifest",
        "items": [{
            "id": "https://example.org/canvas/1",
            "type": "Canvas",
            "label": {"en": ["Folio 2 verso"]},
            "width": 4000,
            "height": 6000,
            "items": [{
                "type": "AnnotationPage",
                "items": [{
                    "type": "Annotation",
                    "motivation": "painting",
                    "body": {
                        "id": "https://example.org/image/full",
                        "type": "Image",
                        "service": [{"id": "https://example.org/iiif/image", "type": "ImageService3"}],
                    },
                }],
            }],
        }],
    }
    canvases = parse_iiif_manifest(manifest)
    assert len(canvases) == 1
    assert canvases[0].label == "Folio 2 verso"
    assert canvases[0].image_service_id == "https://example.org/iiif/image"
    assert canvases[0].width == 4000


def test_parse_iiif_presentation_2_canvas_and_service():
    manifest = {
        "@context": "http://iiif.io/api/presentation/2/context.json",
        "sequences": [{
            "canvases": [{
                "@id": "https://example.org/canvas/2",
                "label": "Folio 3 recto",
                "width": 3000,
                "height": 5000,
                "images": [{
                    "resource": {
                        "@id": "https://example.org/image.jpg",
                        "service": {"@id": "https://example.org/iiif/service"},
                    }
                }],
            }]
        }],
    }
    canvases = parse_iiif_manifest(manifest)
    assert canvases[0].label == "Folio 3 recto"
    assert canvases[0].image_resource_id == "https://example.org/image.jpg"
    assert canvases[0].image_service_id == "https://example.org/iiif/service"


def test_rejects_manifest_without_canvas_and_duplicate_canvas_ids():
    with pytest.raises(ValueError, match="no valid IIIF canvases"):
        parse_iiif_manifest({"items": []})
    duplicate = {
        "sequences": [{
            "canvases": [
                {"@id": "https://example.org/c", "label": "1", "width": 1, "height": 1},
                {"@id": "https://example.org/c", "label": "2", "width": 1, "height": 1},
            ]
        }]
    }
    with pytest.raises(ValueError, match="duplicate"):
        parse_iiif_manifest(duplicate)


def test_image_record_must_reference_catalogued_iiif_resource():
    catalog = _catalog()
    store = FolioAnnotationStore(catalog)
    store.add_image(_image(catalog))
    bad = FolioImageRecord(
        image_record_id="bad",
        source_id="bl-harley-2407",
        resource_id="bl-harley-2407-catalog",
        manifest_url="https://example.org/manifest.json",
        canvas=IIIFCanvas("https://example.org/c", "Folio", 100, 100, None),
        folio_reference="f. 2v",
    )
    with pytest.raises(ValueError, match="IIIF manifest"):
        store.add_image(bad)


def test_annotation_bounds_and_folio_link_are_checked():
    catalog = _catalog()
    store = FolioAnnotationStore(catalog)
    store.add_image(_image(catalog))
    store.add_annotation(_annotation())
    outside = SymbolAnnotation(
        annotation_id="outside",
        image_record_id="harley2407-f2v-image",
        interpretation_id=None,
        xywh=(3900, 5900, 200, 200),
        label="outside",
        observed_form="?",
        transcription="",
        annotator="researcher",
        review_status="unreviewed",
    )
    with pytest.raises(ValueError, match="exceeds canvas"):
        store.add_annotation(outside)


def test_annotation_rejects_interpretation_from_other_folio_or_manuscript():
    catalog = _catalog()
    store = FolioAnnotationStore(catalog)
    store.add_image(_image(catalog))
    wrong_folio = SymbolAnnotation(
        annotation_id="wrong-folio",
        image_record_id="harley2407-f2v-image",
        interpretation_id="harley2407-f32r-mercuri",
        xywh=(1, 1, 10, 10),
        label="wrong folio",
        observed_form="☿",
        transcription="mercuri",
        annotator="researcher",
        review_status="unreviewed",
    )
    with pytest.raises(ValueError, match="same folio"):
        store.add_annotation(wrong_folio)


def test_visual_features_are_normalized_and_geometry_only():
    store = FolioAnnotationStore(_catalog())
    store.add_image(_image(_catalog()))
    store.add_annotation(_annotation())
    vector = store.visual_vector("harley2407-f2v-mercury-mark")
    assert vector.normalized_xywh == pytest.approx((0.025, 1 / 30, 0.075, 0.075))
    assert vector.aspect_ratio == pytest.approx(2 / 3)
    assert vector.area_fraction == pytest.approx((300 * 450) / (4000 * 6000))
    assert vector.shape_tags == ("circle", "cross", "hand-drawn")
    assert len(vector.observed_form_digest) == 64


def test_exports_w3c_web_annotation_with_pixel_region_and_context():
    store = FolioAnnotationStore(_catalog())
    store.add_image(_image(_catalog()))
    store.add_annotation(_annotation())
    exported = store.iiif_web_annotation("harley2407-f2v-mercury-mark")
    assert exported["type"] == "Annotation"
    assert exported["target"]["source"] == "https://example.org/canvas/2v"
    assert exported["target"]["selector"]["value"] == "xywh=pixel:100,200,300,450"
    body = json.loads(exported["body"]["value"])
    assert body["interpretation_id"] == "harley2407-f2v-mercury"
    assert body["review_status"] == "human_reviewed"


def test_symbolic_graph_preserves_image_annotation_and_interpretation_links():
    catalog = _catalog()
    graph = SymbolicDataGraph()
    catalog.to_symbolic_graph(graph, experiment_id="visual-folio-test")
    store = FolioAnnotationStore(catalog)
    store.add_image(_image(catalog))
    store.add_annotation(_annotation())
    store.to_symbolic_graph(graph, experiment_id="visual-folio-test")
    exported = graph.export()
    records = {record["record_id"]: record for record in exported["records"]}
    assert "folio-image:harley2407-f2v-image" in records
    annotation = records["folio-annotation:harley2407-f2v-mercury-mark"]
    assert annotation["role"] == "observation"
    assert annotation["payload"]["annotation"]["interpretation_id"] == "harley2407-f2v-mercury"
    relations = {relation["relation_id"] for relation in exported["relations"]}
    assert "annotation-image:harley2407-f2v-mercury-mark" in relations
    assert "annotation-meaning:harley2407-f2v-mercury-mark" in relations


def test_export_states_no_automatic_vision_and_preserves_rights_note():
    catalog = _catalog()
    store = FolioAnnotationStore(catalog)
    image = _image(catalog)
    store.add_image(image)
    store.add_annotation(_annotation())
    exported = store.export()
    assert exported["schema"] == "grimoria.folio-annotations.v1"
    assert any("No OCR" in note for note in exported["limitations"])
    assert exported["images"][0]["rights_note"] == image.rights_note


def test_iiif_crop_url_is_derived_from_human_annotation_without_fetching():
    store = FolioAnnotationStore(_catalog())
    store.add_image(_image(_catalog()))
    store.add_annotation(_annotation())
    assert store.crop_url("harley2407-f2v-mercury-mark") == (
        "https://example.org/iiif/2v/100,200,300,450/full/0/default.jpg"
    )


def test_crop_url_requires_iiif_image_service():
    catalog = _catalog()
    store = FolioAnnotationStore(catalog)
    image = FolioImageRecord(
        image_record_id="no-service",
        source_id="bl-harley-2407",
        resource_id="bl-harley-2407-iiif",
        manifest_url="https://example.org/manifest.json",
        canvas=IIIFCanvas("https://example.org/canvas/no-service", "Folio", 100, 100, None),
        folio_reference="f. 2v",
    )
    store.add_image(image)
    annotation = SymbolAnnotation(
        annotation_id="no-service-annotation",
        image_record_id="no-service",
        interpretation_id=None,
        xywh=(1, 1, 10, 10),
        label="mark",
        observed_form="?",
        transcription="",
        annotator="researcher",
        review_status="unreviewed",
    )
    store.add_annotation(annotation)
    with pytest.raises(ValueError, match="no IIIF Image API service"):
        store.crop_url(annotation.annotation_id)
