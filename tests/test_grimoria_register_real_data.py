from pathlib import Path

from hv5.grimoria_register_adapter import adapt_register_csv
from hv5.grimoria_relations import detect_relations


def test_repository_evidence_register_converts_without_status_promotion():
    path = Path(__file__).parents[1] / "data" / "grimoria" / "transmission_register.csv"
    sources, findings = adapt_register_csv(
        path.read_text(encoding="utf-8"),
        imported_at="2026-12-26T00:00:00Z",
    )
    assert len(sources) == len(findings) > 0
    assert len({item.finding_id for item in findings}) == len(findings)
    assert all(item.status == "unreviewed" for item in findings)
    assert all(item.channel == "internal_memory" for item in sources)
    assert all(item.status == "metadata_recorded" for item in sources)
    assert all(item.source_ids == (f"SRC-{item.finding_id}",) for item in findings)
    # Legacy states remain byte-for-byte represented as strings in metadata.
    by_id = {item.finding_id: item for item in findings}
    assert by_id["EV-HAR-ASH-350-COLLATION"].metadata["legacy_status"] == "human_visual_comparison_completed"
    assert by_id["EV-HAR-EGE-057R"].metadata["legacy_status"] == "published_claim_pending_recheck"
    assert by_id["EV-SLO-BL-ENQUIRY-SENT"].metadata["legacy_status"] == "awaiting_reply"
    # No semantic assertion keys are guessed from the natural-language statements.
    assert all(item.assertion_key is None for item in findings)
    # Current register does not encode explicit relation keys; no relations are fabricated.
    assert detect_relations(findings) == []
