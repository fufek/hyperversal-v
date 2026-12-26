import pytest

from hv5.grimoria_register_adapter import adapt_register_csv


HEADER = "record_id,record_type,manuscript,folio_or_page,statement,status,evidence_basis,source_url,confidence_note,limitations\n"


def test_adapter_preserves_legacy_status_and_provenance():
    text = HEADER + 'EV-1,visual_comparison,"Harley / Ashmole","16v / p.350","Parallel composition",human_visual_comparison_completed,Direct inspection,https://example.org/image,"Direction unresolved","No textual collation"\n'
    sources, findings = adapt_register_csv(text, imported_at="2026-12-26T00:00:00Z")
    assert len(sources) == len(findings) == 1
    assert sources[0].channel == "internal_memory"
    assert sources[0].status == "metadata_recorded"
    assert sources[0].metadata["legacy_status"] == "human_visual_comparison_completed"
    assert findings[0].status == "unreviewed"
    assert findings[0].metadata["legacy_status"] == "human_visual_comparison_completed"
    assert findings[0].source_ids == ("SRC-EV-1",)
    assert findings[0].metadata["legacy_row"]["source_url"] == "https://example.org/image"


def test_adapter_does_not_promote_catalogue_or_lead_statuses():
    text = HEADER + 'EV-1,catalogue_attestation,Harley,16v,"Catalogue claim",catalogue_attested,BL catalogue,https://example.org/catalogue,"","Not independently inspected"\n'
    _, findings = adapt_register_csv(text, imported_at="now")
    assert findings[0].finding_type == "catalogue_claim"
    assert findings[0].status == "unreviewed"
    assert findings[0].polarity == "unknown"


def test_adapter_rejects_duplicate_ids_and_empty_statement():
    duplicate = HEADER + 'EV-1,visual_inspection,Harley,16v,Claim,lead_only,BL,https://example.org,"",""\nEV-1,visual_inspection,Harley,16v,Claim,lead_only,BL,https://example.org,"",""\n'
    with pytest.raises(ValueError, match="duplicate"):
        adapt_register_csv(duplicate, imported_at="now")
    empty = HEADER + 'EV-1,visual_inspection,Harley,16v,,lead_only,BL,https://example.org,"",""\n'
    with pytest.raises(ValueError, match="empty statement"):
        adapt_register_csv(empty, imported_at="now")


def test_adapter_is_deterministic():
    text = HEADER + 'EV-1,visual_inspection,Harley,16v,Claim,lead_only,BL,https://example.org,"",""\n'
    a = adapt_register_csv(text, imported_at="now")
    b = adapt_register_csv(text, imported_at="now")
    assert a == b
