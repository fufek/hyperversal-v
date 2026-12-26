"""Structural integrity tests for atomized manuscript observations and biology profile."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def test_harley_ashmole_observations_are_atomic_and_provenance_linked() -> None:
    data = _load("data/grimoria/cases/harley-016v_ashmole-1652-p350.atomic.json")
    assert data["schema"] == "grimoria.atomic_observation_set.v1"
    observations = data["observations"]
    ids = [item["id"] for item in observations]
    assert len(ids) == len(set(ids))
    known_sources = set(data["source_record_ids"])
    for item in observations:
        assert item["proposition"].strip()
        assert item["evidence_record_ids"]
        assert set(item["evidence_record_ids"]) <= known_sources
        assert item["status"]
        assert item["limitations"]
    hypotheses = [item for item in observations if item["category"] in {"transmission_hypothesis", "transmission_direction"}]
    assert hypotheses
    assert all(item["status"] != "human_visual_observation" for item in hypotheses)
    assert data["policy"]["assertion_key_policy"].startswith("No shared assertion keys")


def test_molecular_biology_profile_has_domain_specific_provenance_and_safeguards() -> None:
    data = _load("data/grimoria/domains/molecular_biology.v1.json")
    assert data["schema"] == "grimoria.domain_profile.v1"
    assert data["domain_id"] == "molecular_biology"
    assert data["status"] == "domain_foundation_only_no_curated_findings"
    assert {"nucleic_acid", "gene_or_genomic_region", "protein_or_peptide", "biological_sample"} <= {
        item["type"] for item in data["core_entities"]
    }
    assert "sample_or_dataset_id" in data["required_provenance_fields"]
    assert any("correlation" in item.lower() and "causation" in item.lower() for item in data["safeguards"])
    assert data["current_boundary"].startswith("This profile defines a data and evaluation contract only")
