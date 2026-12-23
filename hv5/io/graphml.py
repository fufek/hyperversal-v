"""GraphML parsing and validation without third-party dependencies.""" 
from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class GraphValidation:
    valid: bool
    node_count: int
    edge_count: int
    directed: bool
    weight_statistics: dict[str, float | int | None] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def validate_graphml(
    source: str | Path,
    *,
    ising_weights: bool = False,
    allow_undeclared_keys: bool = True,
) -> GraphValidation:
    """Validate a GraphML file path and return a structured report.

    The standard-library XML parser does not resolve external entities. The
    compatibility mode accepts historical files that use data keys without
    declaring their GraphML <key> metadata.
    """
    path = Path(source)
    warnings: list[str] = []
    errors: list[str] = []
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as exc:
        return GraphValidation(False, 0, 0, False, warnings=warnings,
                               errors=[f"Unable to parse GraphML: {exc}"])

    if _local(root.tag) != "graphml":
        return GraphValidation(False, 0, 0, False,
                               errors=["Root element must be graphml."])

    declared: dict[str, dict[str, str]] = {}
    for key in root:
        if _local(key.tag) != "key":
            continue
        key_id = key.attrib.get("id")
        if not key_id:
            errors.append("GraphML key declaration is missing its id.")
            continue
        if key_id in declared:
            errors.append(f"Duplicate GraphML key declaration: {key_id}")
        declared[key_id] = {
            "name": key.attrib.get("attr.name", key_id),
            "type": key.attrib.get("attr.type", "string"),
        }

    graphs = [el for el in root if _local(el.tag) == "graph"]
    if len(graphs) != 1:
        errors.append(f"Expected exactly one graph element; found {len(graphs)}.")
        graph = graphs[0] if graphs else None
    else:
        graph = graphs[0]

    if graph is None:
        return GraphValidation(False, 0, 0, False, warnings=warnings, errors=errors)

    directed = graph.attrib.get("edgedefault", "undirected") == "directed"
    if graph.attrib.get("edgedefault", "undirected") not in {"directed", "undirected"}:
        errors.append("Graph edgedefault must be 'directed' or 'undirected'.")

    nodes: set[str] = set()
    for node in graph:
        if _local(node.tag) != "node":
            continue
        node_id = node.attrib.get("id")
        if not node_id:
            errors.append("Node is missing an id.")
        elif node_id in nodes:
            errors.append(f"Duplicate node id: {node_id}")
        else:
            nodes.add(node_id)

    seen_edges: set[tuple[str, str]] = set()
    weights: list[float] = []
    edge_count = 0
    for edge in graph:
        if _local(edge.tag) != "edge":
            continue
        edge_count += 1
        src, dst = edge.attrib.get("source"), edge.attrib.get("target")
        if not src or not dst:
            errors.append(f"Edge {edge_count} is missing source or target.")
            continue
        if src not in nodes:
            errors.append(f"Edge {edge_count} references missing source node: {src}")
        if dst not in nodes:
            errors.append(f"Edge {edge_count} references missing target node: {dst}")
        pair = (src, dst) if directed or src <= dst else (dst, src)
        if pair in seen_edges:
            errors.append(f"Duplicate edge detected: {pair[0]} -> {pair[1]}")
        seen_edges.add(pair)

        data_values: dict[str, str] = {}
        for data in edge:
            if _local(data.tag) != "data":
                continue
            key_id = data.attrib.get("key")
            if not key_id:
                errors.append(f"Edge {edge_count} contains data without a key id.")
                continue
            if key_id not in declared:
                if allow_undeclared_keys:
                    warnings.append(f"Undeclared GraphML key '{key_id}' used; accepted in compatibility mode.")
                    attr_name = key_id
                else:
                    errors.append(f"Undeclared GraphML key: {key_id}")
                    attr_name = key_id
            else:
                attr_name = declared[key_id]["name"]
            data_values[attr_name] = (data.text or "").strip()

        if "weight" in data_values or "w" in data_values:
            raw = data_values.get("weight", data_values.get("w", ""))
            try:
                value = float(raw)
                if not math.isfinite(value):
                    raise ValueError("non-finite")
                weights.append(value)
                if ising_weights and value not in (-1.0, 1.0):
                    errors.append(f"Ising edge weight must be -1 or +1; got {raw!r}.")
            except ValueError:
                errors.append(f"Edge {edge_count} has invalid numeric weight: {raw!r}.")

    stats: dict[str, float | int | None] = {
        "count": len(weights),
        "min": min(weights) if weights else None,
        "max": max(weights) if weights else None,
        "mean": sum(weights) / len(weights) if weights else None,
    }
    return GraphValidation(not errors, len(nodes), edge_count, directed,
                           stats, list(dict.fromkeys(warnings)), errors)


def graph_info(source: str | Path) -> dict[str, Any]:
    """Return the standard validation report for a graph."""
    return validate_graphml(source).to_dict()
