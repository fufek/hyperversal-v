import json
import pytest
from hv5.research_parameters import ResearchParameter, SYMBOLS
from hv5.symbolic_data import SymbolicDataGraph, SymbolicRecord, SymbolicRelation

def parameter(status="measured"):
    return ResearchParameter(
        parameter_id="P-1", name="overlap", value=0.4, unit="ratio",
        method="token overlap", source_ids=("S-1",), parent_experiment="exp-1",
        status=status, symbol=SYMBOLS["similarity"], limitations=("lexical only",)
    )

def test_parameter_is_wrapped_with_symbol_and_status():
    graph = SymbolicDataGraph()
    record = graph.add_parameter(parameter())
    assert record.symbol == "⊙"
    assert record.epistemic_status == "measured"
    assert record.source_ids == ("S-1",)

def test_hypothesis_is_not_serialized_as_measurement():
    graph = SymbolicDataGraph()
    record = graph.add_parameter(parameter("hypothesis"))
    assert record.symbol == "△"
    assert record.epistemic_status == "hypothesis"

def test_relation_requires_existing_endpoints_and_has_symbol():
    graph = SymbolicDataGraph()
    graph.add_record(SymbolicRecord("A", "source", {}, ("src-a",), "exp", "observed"))
    graph.add_record(SymbolicRecord("B", "claim", {}, ("src-b",), "exp", "unassessed"))
    relation = SymbolicRelation("R1", "A", "B", "derived_from")
    graph.add_relation(relation)
    assert relation.symbol == "⌁"
    assert graph.export()["relations"][0]["relation"] == "derived_from"

def test_unknown_endpoint_and_duplicate_ids_rejected():
    graph = SymbolicDataGraph()
    graph.add_record(SymbolicRecord("A", "source", {}, (), "exp", "observed"))
    with pytest.raises(ValueError, match="endpoints"):
        graph.add_relation(SymbolicRelation("R", "A", "missing", "supports"))
    with pytest.raises(ValueError, match="duplicate"):
        graph.add_record(SymbolicRecord("A", "source", {}, (), "exp", "observed"))

def test_invalid_role_relation_and_self_loop_rejected():
    with pytest.raises(ValueError, match="role"):
        SymbolicRecord("X", "magic", {}, (), "exp", "unknown")
    with pytest.raises(ValueError, match="self"):
        SymbolicRelation("R", "X", "X", "related_to")

def test_export_is_json_and_carries_limitations():
    graph = SymbolicDataGraph()
    graph.add_parameter(parameter())
    data = json.loads(graph.to_json())
    assert data["schema"] == "hyperversal.symbolic-data-graph.v1"
    assert data["records"][0]["symbol"] == "⊙"
    assert data["limitations"]
