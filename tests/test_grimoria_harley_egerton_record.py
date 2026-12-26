import json
from pathlib import Path


RECORD_PATH = (
    Path(__file__).parents[1]
    / "data/grimoria/comparisons/harley_2407_f57r__egerton_845_f21v.json"
)


def test_harley_egerton_pair_is_attributed_not_independently_inspected():
    record = json.loads(RECORD_PATH.read_text(encoding="utf-8"))

    assert record["schema"] == "grimoria.cross_manuscript_transmission.v1"
    assert {item["folio_ref"] for item in record["folios"]} == {"57r", "21v"}
    assert len(record["illustration_witnesses"]) == 2
    assert all(
        item["annotation_status"] == "requires_image_inspection"
        for item in record["illustration_witnesses"]
    )

    comparison = record["comparisons"][0]
    assert comparison["comparison_id"] == "harley_57r__egerton_21v"
    assert comparison["status"] == "requires_image_inspection"
    assert comparison["visual_observations"] == []
    assert comparison["textual_observations"] == []
    assert comparison["layout_observations"] == []

    assessment = record["assessments"][0]
    assert assessment["hypothesis"] == "unresolved"
    assert assessment["status"] == "provisional"
    assert "bentick_exact_pair_h57r_e21v" in assessment["supporting_evidence_ids"]


def test_record_does_not_invent_image_assets_or_the_other_four_pairings():
    record = json.loads(RECORD_PATH.read_text(encoding="utf-8"))

    assert all(not witness["image_uri"] for witness in record["illustration_witnesses"])
    assert any("image bytes" in limit.lower() for limit in record["epistemic_limits"])
    bentick = next(
        item for item in record["evidence"]
        if item["evidence_id"] == "bentick_exact_pair_h57r_e21v"
    )
    assert any("remaining four pairings" in limit for limit in bentick["limitations"])


def test_access_audit_keeps_public_derivatives_distinct_from_original_assets():
    record = json.loads(RECORD_PATH.read_text(encoding="utf-8"))
    evidence = {item["evidence_id"]: item for item in record["evidence"]}

    assert evidence["bl_harley_iiif_full_coverage"]["status"] == (
        "institutional_iiif_access_available; target_canvas_not_yet_resolved"
    )
    assert evidence["bl_egerton_catalogue_no_digital_content"]["status"] == (
        "catalogue_reports_no_digitised_content"
    )
    assert evidence["bl_blog_egerton_f21v_reproduction"]["status"] == (
        "institutional_web_reproduction_found"
    )
    assert evidence["picryl_egerton_f21v_derivative_lead"]["status"] == (
        "derivative_discovery_lead_only"
    )

    assert all(not witness["image_uri"] for witness in record["illustration_witnesses"])
    assert record["comparisons"][0]["status"] == "requires_image_inspection"
    assert record["assessments"][0]["hypothesis"] == "unresolved"
