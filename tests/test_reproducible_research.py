import hashlib

import pytest

from hv5.io.graphml import validate_graphml
from hv5.research.archive import initialize_experiment, verify_experiment
from hv5.research.integrity import sha256_file
from hv5.research.manifest import create_manifest, read_manifest, validate_manifest, write_manifest


def graph_text(edges=""):
    return ('<?xml version="1.0"?>'
            '<graphml><key id="w" for="edge" attr.name="weight" attr.type="double"/>'
            '<graph edgedefault="undirected"><node id="a"/><node id="b"/>'
            f'{edges}</graph></graphml>')


def test_graphml_valid_and_ising(tmp_path):
    p = tmp_path / "g.graphml"
    p.write_text(graph_text('<edge source="a" target="b"><data key="w">1</data></edge>'))
    result = validate_graphml(p, ising_weights=True)
    assert result.valid and result.node_count == 2 and result.edge_count == 1


def test_legacy_undeclared_key_compatibility(tmp_path):
    p = tmp_path / "legacy.graphml"
    p.write_text('<graphml><graph edgedefault="undirected"><node id="a"/><node id="b"/>'
                 '<edge source="a" target="b"><data key="w">-1</data></edge></graph></graphml>')
    result = validate_graphml(p, ising_weights=True)
    assert result.valid and result.warnings


def test_invalid_weight_and_missing_node(tmp_path):
    p = tmp_path / "bad.graphml"
    p.write_text(graph_text('<edge source="a" target="missing"><data key="w">NaN</data></edge>'))
    result = validate_graphml(p, ising_weights=True)
    assert not result.valid
    assert any("missing target" in error for error in result.errors)
    assert any("invalid numeric" in error for error in result.errors)


def test_duplicate_node_and_edge(tmp_path):
    p = tmp_path / "duplicate.graphml"
    p.write_text('<graphml><graph edgedefault="undirected"><node id="a"/><node id="a"/>'
                 '<node id="b"/><edge source="a" target="b"/><edge source="b" target="a"/>'
                 '</graph></graphml>')
    result = validate_graphml(p)
    assert not result.valid
    assert any("Duplicate node" in e for e in result.errors)
    assert any("Duplicate edge" in e for e in result.errors)


def test_malformed_xml(tmp_path):
    p = tmp_path / "broken.graphml"
    p.write_text("<graphml><graph>")
    assert not validate_graphml(p).valid


def test_sha256_exact_bytes(tmp_path):
    p = tmp_path / "data.bin"
    p.write_bytes(b"hyperversal")
    assert sha256_file(p) == hashlib.sha256(b"hyperversal").hexdigest()


def test_manifest_roundtrip_and_validation(tmp_path):
    p = tmp_path / "g.graphml"
    p.write_text(graph_text('<edge source="a" target="b"><data key="w">1</data></edge>'))
    manifest = create_manifest(p, "parallel-tempering", 42, experiment_id="test-001")
    assert validate_manifest(manifest) == []
    target = write_manifest(manifest, tmp_path / "manifest.json")
    assert read_manifest(target)["random_seed"] == 42
    with pytest.raises(FileExistsError):
        write_manifest(manifest, target)


def test_manifest_rejects_bad_hash():
    invalid = {"schema_version": "1.0", "experiment_id": "ok", "created_at": "now",
               "project_version": "x", "algorithm": "x", "dataset_path": "x",
               "dataset_sha256": "bad", "parameters": {}, "random_seed": 1,
               "environment": {}, "execution": {}, "results": {}, "provenance": {}}
    assert any("SHA-256" in e for e in validate_manifest(invalid))


def test_archive_init_and_verify_then_detect_tamper(tmp_path):
    dataset = tmp_path / "source.graphml"
    dataset.write_text(graph_text('<edge source="a" target="b"><data key="w">1</data></edge>'))
    archive = initialize_experiment(dataset, "demo", 7, tmp_path / "archive", experiment_id="archive-001")
    assert verify_experiment("archive-001", tmp_path / "archive")["valid"]
    (archive / "input" / dataset.name).write_text("changed")
    assert not verify_experiment("archive-001", tmp_path / "archive")["valid"]


def test_archive_does_not_overwrite(tmp_path):
    dataset = tmp_path / "source.graphml"
    dataset.write_text(graph_text())
    initialize_experiment(dataset, "demo", 1, tmp_path / "archive", experiment_id="fixed")
    with pytest.raises(FileExistsError):
        initialize_experiment(dataset, "demo", 1, tmp_path / "archive", experiment_id="fixed")


def test_chimera_sized_graph_counts_72_nodes_192_edges(tmp_path):
    nodes = "".join(f'<node id="n{i}"/>' for i in range(72))
    pairs = [(i, j) for i in range(72) for j in range(i + 1, 72)][:192]
    edges = "".join(f'<edge source="n{i}" target="n{j}"><data key="w">1</data></edge>'
                    for i, j in pairs)
    p = tmp_path / "chimera-sized.graphml"
    p.write_text('<graphml><key id="w" for="edge" attr.name="weight" attr.type="double"/>'
                 '<graph edgedefault="undirected">' + nodes + edges + '</graph></graphml>')
    result = validate_graphml(p, ising_weights=True)
    assert result.valid
    assert (result.node_count, result.edge_count) == (72, 192)


def test_strict_mode_rejects_undeclared_data_key(tmp_path):
    p = tmp_path / "legacy.graphml"
    p.write_text('<graphml><graph edgedefault="undirected"><node id="a"/><node id="b"/>'
                 '<edge source="a" target="b"><data key="w">1</data></edge></graph></graphml>')
    result = validate_graphml(p, allow_undeclared_keys=False)
    assert not result.valid


def test_cli_graph_and_experiment_commands(tmp_path, capsys):
    from hv5.__main__ import main

    dataset = tmp_path / "input.graphml"
    dataset.write_text(graph_text('<edge source="a" target="b"><data key="w">1</data></edge>'))
    assert main(["validate-graph", str(dataset)]) == 0
    assert '"node_count": 2' in capsys.readouterr().out
    root = tmp_path / "archive"
    assert main(["experiment", "init", "--dataset", str(dataset), "--algorithm", "demo",
                 "--seed", "9", "--id", "cli-test", "--archive-root", str(root)]) == 0
    capsys.readouterr()
    assert main(["experiment", "verify", "cli-test", "--archive-root", str(root)]) == 0
    assert '"valid": true' in capsys.readouterr().out
    assert main(["experiment", "show", "../escape", "--archive-root", str(root)]) == 2


def test_manifest_rejects_path_traversal_id(tmp_path):
    p = tmp_path / "input.graphml"
    p.write_text(graph_text())
    with pytest.raises(ValueError):
        create_manifest(p, "demo", 1, experiment_id="../outside")
