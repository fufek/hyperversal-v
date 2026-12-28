import json
from pathlib import Path


SEED = (
    Path(__file__).parents[1]
    / "data"
    / "grimoria"
    / "cases"
    / "sloane_1171.case-seed.json"
)


def _load():
    return json.loads(SEED.read_text(encoding="utf-8"))


def test_sloane_case_seed_has_unique_source_ids_and_resolvable_references():
    data = _load()
    source_ids = [item["source_id"] for item in data["sources"]]
    assert len(source_ids) == len(set(source_ids)), "duplicate source_id in source registry"
    known = set(source_ids)

    referenced = []
    for section in ("catalogue_attestations", "scholarly_leads", "external_catalogue_relations"):
        referenced.extend(item["source_id"] for item in data[section])

    assert set(referenced) <= known
    assert all(item.get("url", "").startswith("https://") for item in data["sources"])


def test_sloane_witness_leads_keep_scholarly_identification_separate_from_observation():
    data = _load()
    leads = {item["id"]: item for item in data["scholarly_leads"]}
    sloane = leads["SCH-TIM-1171-VERSE-B-FOLIOS-DETAIL"]
    assert sloane["folio_locators"] == ["f. 6r", "f. 14v", "TCD MS 389 ff. 101r–103v"]
    assert sloane["direct_collation_by_grimoria"] is False
    assert "not established" in sloane["scope"]

    tcd = leads["SCH-TIM-1171-TCD389-SOURCE-LEAD"]
    assert tcd["direct_collation_by_grimoria"] is False
    assert "not yet established" in tcd["scope"]


def test_sloane_case_seed_retains_access_and_inventory_nonclaims():
    data = _load()
    assert data["scope"]["contents_inventory_status"] == "not_reconstructed"
    assert any("not a contents inventory" in item for item in data["non_claims"])
    access = data["access_investigation"]
    assert access["no_images_acquired"] is True
    assert access["no_transcription_or_collation_performed"] is True
    assert access["no_fees_incurred"] is True
    assert all(item["paid_order_authorized"] is False for item in access["targets"])


def test_folio_record_template_is_explicitly_empty_and_not_an_observation():
    template_path = SEED.with_name("sloane_1171.folio-record-template.json")
    template = json.loads(template_path.read_text(encoding="utf-8"))
    assert template["schema"] == "grimoria.manuscript_folio_record.v1"
    assert template["record_status"] == "template_not_observation"
    assert template["folio"]["identity_status"] == "not_verified"
    assert template["access"]["image_status"] == "not_acquired"
    assert template["contents"]["status"] == "not_assessed"
    assert template["transcription"]["status"] == "not_started"
    assert template["contents"]["text_units"] == []
    assert template["contents"]["image_units"] == []
    assert any("not evidence of absence" in item for item in template["limitations"])


def test_image_access_enquiries_are_recorded_without_authorizing_paid_work():
    data = _load()
    enquiries = data["access_investigation"]["enquiries"]
    assert {item["institution"] for item in enquiries} == {
        "British Library", "Trinity College Dublin"
    }
    assert all(item["status"] == "sent_awaiting_response" for item in enquiries)
    assert all(item["paid_order_placed"] is False for item in enquiries)
    assert all(item["paid_work_authorized"] is False for item in enquiries)
    assert all(item["fees_incurred"] is False for item in enquiries)
