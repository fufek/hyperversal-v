"""IIIF folio records and source-linked manuscript image annotations.

This module stores image provenance and human-reviewed regions. It does not
download images, perform OCR, or infer glyph semantics from pixels.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any
from urllib.parse import urlparse

from hv5.grimoria_sources import ManuscriptSourceCatalog, _required
from hv5.symbolic_data import SymbolicDataGraph, SymbolicRecord, SymbolicRelation


def _https(value: str, field: str) -> None:
    _required(value, field)
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"{field} must be an absolute HTTPS URL")


def _label(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for candidate in value.values():
            if isinstance(candidate, list) and candidate and isinstance(candidate[0], str):
                return candidate[0]
            if isinstance(candidate, str):
                return candidate
    return ""


def _service_id(service: Any) -> str | None:
    if isinstance(service, dict):
        return service.get("id") or service.get("@id")
    if isinstance(service, list):
        for item in service:
            found = _service_id(item)
            if found:
                return found
    return None


@dataclass(frozen=True)
class IIIFCanvas:
    canvas_id: str
    label: str
    width: int
    height: int
    image_service_id: str | None
    image_resource_id: str | None = None

    def __post_init__(self) -> None:
        _required(self.canvas_id, "canvas_id")
        _required(self.label, "label")
        for key in ("width", "height"):
            value = getattr(self, key)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{key} must be a positive integer")
        if self.image_service_id is not None:
            _https(self.image_service_id, "image_service_id")
        if self.image_resource_id is not None:
            _https(self.image_resource_id, "image_resource_id")


@dataclass(frozen=True)
class FolioImageRecord:
    image_record_id: str
    source_id: str
    resource_id: str
    manifest_url: str
    canvas: IIIFCanvas
    folio_reference: str
    transcription_reference: str | None = None
    rights_note: str = "Check the holding institution's image rights before reuse."

    def __post_init__(self) -> None:
        for key in ("image_record_id", "source_id", "resource_id", "folio_reference", "rights_note"):
            _required(getattr(self, key), key)
        _https(self.manifest_url, "manifest_url")
        if self.transcription_reference is not None:
            _required(self.transcription_reference, "transcription_reference")


@dataclass(frozen=True)
class SymbolAnnotation:
    annotation_id: str
    image_record_id: str
    interpretation_id: str | None
    xywh: tuple[int, int, int, int]
    label: str
    observed_form: str
    transcription: str
    annotator: str
    review_status: str
    shape_tags: tuple[str, ...] = ()
    note: str = ""

    def __post_init__(self) -> None:
        for key in ("annotation_id", "image_record_id", "label", "observed_form", "annotator", "review_status"):
            _required(getattr(self, key), key)
        if self.interpretation_id is not None:
            _required(self.interpretation_id, "interpretation_id")
        if not isinstance(self.xywh, tuple) or len(self.xywh) != 4:
            raise ValueError("xywh must be a four-integer tuple")
        if any(isinstance(v, bool) or not isinstance(v, int) for v in self.xywh):
            raise ValueError("xywh coordinates must be integers")
        if self.xywh[0] < 0 or self.xywh[1] < 0 or self.xywh[2] <= 0 or self.xywh[3] <= 0:
            raise ValueError("xywh must have non-negative origin and positive size")
        if not isinstance(self.transcription, str) or not isinstance(self.note, str):
            raise ValueError("transcription and note must be strings")
        if self.review_status not in ("unreviewed", "human_reviewed", "disputed", "rejected"):
            raise ValueError("invalid review_status")
        if not isinstance(self.shape_tags, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.shape_tags):
            raise ValueError("shape_tags must be a tuple of non-empty strings")


@dataclass(frozen=True)
class VisualFeatureVector:
    annotation_id: str
    canvas_id: str
    normalized_xywh: tuple[float, float, float, float]
    aspect_ratio: float
    area_fraction: float
    shape_tags: tuple[str, ...]
    observed_form_digest: str
    feature_schema: str = "grimoria.visual-features.v1"


def parse_iiif_manifest(payload: dict[str, Any]) -> tuple[IIIFCanvas, ...]:
    """Extract canvas and painting-resource metadata from IIIF Presentation 2 or 3 JSON."""
    if not isinstance(payload, dict):
        raise ValueError("IIIF manifest must be a JSON object")
    context = payload.get("@context", payload.get("context", ""))
    version3 = "presentation/3" in str(context) or "presentation/3" in json.dumps(context)
    canvases: list[IIIFCanvas] = []

    if version3:
        items = payload.get("items", [])
        for canvas in items:
            if canvas.get("type") != "Canvas":
                continue
            image_service = None
            image_resource = None
            for page in canvas.get("items", []):
                for annotation in page.get("items", []):
                    body = annotation.get("body", {})
                    bodies = body if isinstance(body, list) else [body]
                    for item in bodies:
                        if not isinstance(item, dict):
                            continue
                        image_resource = item.get("id") or image_resource
                        image_service = _service_id(item.get("service")) or image_service
            canvas_id = canvas.get("id")
            label = _label(canvas.get("label")) or str(canvas_id)
            if canvas_id and canvas.get("width") and canvas.get("height"):
                canvases.append(IIIFCanvas(
                    canvas_id=canvas_id, label=label,
                    width=canvas["width"], height=canvas["height"],
                    image_service_id=image_service, image_resource_id=image_resource,
                ))
    else:
        sequences = payload.get("sequences", [])
        for sequence in sequences:
            for canvas in sequence.get("canvases", []):
                image_service = None
                image_resource = None
                for image in canvas.get("images", []):
                    resource = image.get("resource", {})
                    image_resource = resource.get("@id") or resource.get("id") or image_resource
                    image_service = _service_id(resource.get("service")) or image_service
                canvas_id = canvas.get("@id") or canvas.get("id")
                label = _label(canvas.get("label")) or str(canvas_id)
                if canvas_id and canvas.get("width") and canvas.get("height"):
                    canvases.append(IIIFCanvas(
                        canvas_id=canvas_id, label=label,
                        width=canvas["width"], height=canvas["height"],
                        image_service_id=image_service, image_resource_id=image_resource,
                    ))
    if not canvases:
        raise ValueError("no valid IIIF canvases found")
    ids = [canvas.canvas_id for canvas in canvases]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate IIIF canvas IDs")
    return tuple(canvases)


class FolioAnnotationStore:
    """Append-only image record and human annotation registry."""

    def __init__(self, catalog: ManuscriptSourceCatalog) -> None:
        if not isinstance(catalog, ManuscriptSourceCatalog):
            raise ValueError("catalog must be a ManuscriptSourceCatalog")
        self.catalog = catalog
        self.images: dict[str, FolioImageRecord] = {}
        self.annotations: dict[str, SymbolAnnotation] = {}

    def add_image(self, image: FolioImageRecord) -> None:
        if not isinstance(image, FolioImageRecord):
            raise ValueError("image must be a FolioImageRecord")
        if image.image_record_id in self.images:
            raise ValueError(f"duplicate image_record_id: {image.image_record_id}")
        source = self.catalog.sources.get(image.source_id)
        if source is None:
            raise ValueError("image source must exist in the manuscript catalog")
        resource = next((x for x in source.resources if x.resource_id == image.resource_id), None)
        if resource is None or resource.kind != "iiif_manifest":
            raise ValueError("resource_id must identify an IIIF manifest in the source catalog")
        self.images[image.image_record_id] = image

    def add_annotation(self, annotation: SymbolAnnotation) -> None:
        if not isinstance(annotation, SymbolAnnotation):
            raise ValueError("annotation must be a SymbolAnnotation")
        if annotation.annotation_id in self.annotations:
            raise ValueError(f"duplicate annotation_id: {annotation.annotation_id}")
        image = self.images.get(annotation.image_record_id)
        if image is None:
            raise ValueError("annotation image must already exist")
        x, y, width, height = annotation.xywh
        if x + width > image.canvas.width or y + height > image.canvas.height:
            raise ValueError("annotation region exceeds canvas dimensions")
        if annotation.interpretation_id is not None:
            interpretation = self.catalog.interpretations.get(annotation.interpretation_id)
            if interpretation is None:
                raise ValueError("linked interpretation must exist in the source catalog")
            if interpretation.source_id != image.source_id:
                raise ValueError("linked interpretation must belong to the same manuscript source")
            if interpretation.folio_reference != image.folio_reference:
                raise ValueError("linked interpretation must refer to the same folio")
        self.annotations[annotation.annotation_id] = annotation

    def visual_vector(self, annotation_id: str) -> VisualFeatureVector:
        annotation = self.annotations[annotation_id]
        image = self.images[annotation.image_record_id]
        x, y, width, height = annotation.xywh
        canvas_area = image.canvas.width * image.canvas.height
        observed_digest = hashlib.sha256(annotation.observed_form.encode("utf-8")).hexdigest()
        return VisualFeatureVector(
            annotation_id=annotation.annotation_id,
            canvas_id=image.canvas.canvas_id,
            normalized_xywh=(
                x / image.canvas.width, y / image.canvas.height,
                width / image.canvas.width, height / image.canvas.height,
            ),
            aspect_ratio=width / height,
            area_fraction=(width * height) / canvas_area,
            shape_tags=tuple(sorted(set(tag.casefold() for tag in annotation.shape_tags))),
            observed_form_digest=observed_digest,
        )

    def crop_url(self, annotation_id: str) -> str:
        """Return the IIIF Image API URL for the annotated crop; does not fetch it."""
        annotation = self.annotations[annotation_id]
        image = self.images[annotation.image_record_id]
        service = image.canvas.image_service_id
        if service is None:
            raise ValueError("this canvas has no IIIF Image API service")
        x, y, width, height = annotation.xywh
        return f"{service.rstrip('/')}/{x},{y},{width},{height}/full/0/default.jpg"

    def iiif_web_annotation(self, annotation_id: str) -> dict[str, Any]:
        annotation = self.annotations[annotation_id]
        image = self.images[annotation.image_record_id]
        x, y, width, height = annotation.xywh
        body = {
            "type": "TextualBody",
            "purpose": "commenting",
            "value": json.dumps({
                "annotation_id": annotation.annotation_id,
                "interpretation_id": annotation.interpretation_id,
                "label": annotation.label,
                "observed_form": annotation.observed_form,
                "transcription": annotation.transcription,
                "annotator": annotation.annotator,
                "review_status": annotation.review_status,
                "shape_tags": list(annotation.shape_tags),
                "note": annotation.note,
            }, ensure_ascii=False, sort_keys=True),
            "format": "application/json",
        }
        return {
            "@context": "http://www.w3.org/ns/anno.jsonld",
            "id": f"urn:grimoria:annotation:{annotation.annotation_id}",
            "type": "Annotation",
            "motivation": "commenting",
            "body": body,
            "target": {
                "source": image.canvas.canvas_id,
                "selector": {
                    "type": "FragmentSelector",
                    "conformsTo": "http://www.w3.org/TR/media-frags/",
                    "value": f"xywh=pixel:{x},{y},{width},{height}",
                },
            },
        }

    def to_symbolic_graph(self, graph: SymbolicDataGraph, *, experiment_id: str) -> None:
        if not isinstance(graph, SymbolicDataGraph):
            raise ValueError("graph must be a SymbolicDataGraph")
        _required(experiment_id, "experiment_id")
        existing = {item["record_id"] for item in graph.export()["records"]}
        for image in sorted(self.images.values(), key=lambda x: x.image_record_id):
            record_id = f"folio-image:{image.image_record_id}"
            if record_id not in existing:
                graph.add_record(SymbolicRecord(
                    record_id=record_id, role="source",
                    payload=asdict(image), source_ids=(image.source_id,),
                    experiment_id=experiment_id, epistemic_status="iiif_metadata",
                    limitations=("Image bytes are referenced, not downloaded or authenticated by this module.", image.rights_note),
                ))
                existing.add(record_id)
        for annotation in sorted(self.annotations.values(), key=lambda x: x.annotation_id):
            record_id = f"folio-annotation:{annotation.annotation_id}"
            if record_id in existing:
                continue
            image = self.images[annotation.image_record_id]
            graph.add_record(SymbolicRecord(
                record_id=record_id,
                role="observation" if annotation.review_status == "human_reviewed" else "hypothesis",
                payload={
                    "annotation": asdict(annotation),
                    "visual_features": asdict(self.visual_vector(annotation.annotation_id)),
                    "iiif_annotation": self.iiif_web_annotation(annotation.annotation_id),
                },
                source_ids=(image.source_id,),
                experiment_id=experiment_id,
                epistemic_status=annotation.review_status,
                limitations=("Region coordinates are human-provided; visual features are geometric descriptors, not glyph recognition or semantic proof.",),
            ))
            graph.add_relation(SymbolicRelation(
                relation_id=f"annotation-image:{annotation.annotation_id}",
                source_record_id=record_id,
                target_record_id=f"folio-image:{image.image_record_id}",
                relation="derived_from",
                note=f"Canvas {image.canvas.canvas_id}; folio {image.folio_reference}.",
            ))
            if annotation.interpretation_id:
                graph.add_relation(SymbolicRelation(
                    relation_id=f"annotation-meaning:{annotation.annotation_id}",
                    source_record_id=record_id,
                    target_record_id=f"symbol-interpretation:{annotation.interpretation_id}",
                    relation="related_to",
                    note="Human-curated link; not an automated semantic conclusion.",
                ))
            existing.add(record_id)

    def export(self) -> dict[str, Any]:
        return {
            "schema": "grimoria.folio-annotations.v1",
            "images": [
                {**asdict(image), "canvas": asdict(image.canvas)}
                for image in sorted(self.images.values(), key=lambda x: x.image_record_id)
            ],
            "annotations": [
                {
                    **asdict(annotation),
                    "visual_features": asdict(self.visual_vector(annotation.annotation_id)),
                    "iiif_web_annotation": self.iiif_web_annotation(annotation.annotation_id),
                }
                for annotation in sorted(self.annotations.values(), key=lambda x: x.annotation_id)
            ],
            "limitations": [
                "No network retrieval or image-byte verification is performed.",
                "No OCR, computer vision, glyph detection, or automatic semantic recognition is performed.",
                "Annotations are manually supplied; review status is explicit.",
                "XYWH geometry and shape tags are not a full visual embedding and do not establish meaning.",
                "Image rights and IIIF service terms must be checked with the holding institution.",
            ],
        }
