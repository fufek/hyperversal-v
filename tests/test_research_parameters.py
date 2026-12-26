import json
import pytest
from hv5.research_parameters import ParameterRegistry, ResearchParameter, SYMBOLS

def make_parameter(**overrides):
    values = dict(parameter_id="RP-0001", name="lexical_overlap", value=0.72,
        unit="jaccard_0_to_1", method="unicode token-set Jaccard overlap",
        source_ids=("MS-A", "MS-B"), parent_experiment="grimoria-manuscript-comparison",
        status="measured", symbol=SYMBOLS["similarity"], confidence=0.8,
        uncertainty="language normalization not performed", reproducibility="not_assessed",
        limitations=("lexical overlap is not semantic equivalence",),
        metadata={"language_pair": ["la", "en"]})
    values.update(overrides)
    return ResearchParameter(**values)

def test_parameter_serializes_symbol_and_provenance():
    data = make_parameter().to_dict()
    assert data["symbol"] == "≈"
    assert data["source_ids"] == ["MS-A", "MS-B"]
    assert data["parent_experiment"] == "grimoria-manuscript-comparison"

def test_registry_exports_symbol_legend_and_limitations():
    registry = ParameterRegistry()
    registry.add(make_parameter())
    exported = json.loads(registry.to_json())
    assert exported["schema"] == "hyperversal.research-parameters.v1"
    assert any(item["symbol"] == "≈" for item in exported["symbol_vocabulary"])
    assert exported["parameters"][0]["parameter_id"] == "RP-0001"
    assert exported["limitations"]

def test_registry_rejects_duplicate_ids():
    registry = ParameterRegistry()
    registry.add(make_parameter())
    with pytest.raises(ValueError, match="duplicate"):
        registry.add(make_parameter())

@pytest.mark.parametrize("confidence", [-0.1, 1.1, float("nan"), True])
def test_confidence_must_be_finite_and_bounded(confidence):
    with pytest.raises(ValueError):
        make_parameter(confidence=confidence)

def test_non_finite_measurement_is_rejected():
    with pytest.raises(ValueError, match="finite"):
        make_parameter(value=float("inf"))

def test_unknown_symbol_and_status_are_rejected():
    with pytest.raises(ValueError, match="symbol"):
        make_parameter(symbol="☠")
    with pytest.raises(ValueError, match="status"):
        make_parameter(status="fact")

def test_synthetic_example_must_be_explicit():
    p = make_parameter(status="synthetic_example", source_ids=(), confidence=None,
                       symbol=SYMBOLS["hypothesis"])
    assert p.status == "synthetic_example"
