"""Auditable inheritance primitives for research-project generations.

Genomes are immutable metadata. This module never executes gene values or
generated code. Protected genes cannot be mutated; conflicting protected
values from two parents stop reproduction rather than silently discarding one.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class Gene:
    name: str
    value: str
    protected: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("gene name must be a non-empty string")
        if not isinstance(self.value, str) or not self.value.strip():
            raise ValueError("gene value must be a non-empty string")
        if not isinstance(self.protected, bool):
            raise ValueError("gene protected flag must be boolean")


@dataclass(frozen=True)
class Genome:
    project_id: str
    genes: tuple[Gene, ...]
    parent_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.project_id, str) or not self.project_id.strip():
            raise ValueError("project_id must be a non-empty string")
        if not isinstance(self.genes, tuple) or any(
            not isinstance(gene, Gene) for gene in self.genes
        ):
            raise ValueError("genes must be a tuple of Gene values")
        names = [gene.name for gene in self.genes]
        if len(names) != len(set(names)):
            raise ValueError("gene names must be unique")
        if not isinstance(self.parent_ids, tuple) or any(
            not isinstance(parent, str) or not parent.strip()
            for parent in self.parent_ids
        ):
            raise ValueError("parent_ids must be a tuple of non-empty strings")
        if len(self.parent_ids) != len(set(self.parent_ids)):
            raise ValueError("parent_ids must be unique")
        if self.project_id in self.parent_ids:
            raise ValueError("genome cannot be its own parent")

    @property
    def fingerprint(self) -> str:
        payload = {
            "project_id": self.project_id,
            "parent_ids": list(self.parent_ids),
            "genes": [
                {"name": gene.name, "value": gene.value, "protected": gene.protected}
                for gene in sorted(self.genes, key=lambda item: item.name)
            ],
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()


def reproduce(
    left: Genome,
    right: Genome,
    child_id: str,
    *,
    mutations: Mapping[str, str] | None = None,
) -> Genome:
    """Create an immutable child with auditable two-parent inheritance.

    Shared unprotected genes with differing values use a deterministic,
    child-specific choice. New genes from either parent are retained. Mutations
    are explicit and restricted to existing, unprotected genes.
    """
    if left.project_id == right.project_id:
        raise ValueError("parents must have distinct project IDs")
    if not isinstance(child_id, str) or not child_id.strip():
        raise ValueError("child_id must be a non-empty string")
    if child_id in (left.project_id, right.project_id):
        raise ValueError("child ID must be new")
    if mutations is not None and not isinstance(mutations, Mapping):
        raise ValueError("mutations must be a mapping of gene names to values")

    left_genes = {gene.name: gene for gene in left.genes}
    right_genes = {gene.name: gene for gene in right.genes}
    offspring: list[Gene] = []
    for name in sorted(left_genes.keys() | right_genes.keys()):
        a, b = left_genes.get(name), right_genes.get(name)
        if a is None:
            inherited = b
        elif b is None:
            inherited = a
        elif a.protected or b.protected:
            if a.value != b.value:
                raise ValueError(f"protected gene conflict: {name}")
            inherited = Gene(name, a.value, True)
        elif a.value == b.value:
            inherited = Gene(name, a.value, False)
        else:
            selector = hashlib.sha256(f"{child_id}:{name}".encode()).digest()[0]
            inherited = a if selector % 2 == 0 else b
        offspring.append(inherited)

    for name, value in (mutations or {}).items():
        if name not in {gene.name for gene in offspring}:
            raise ValueError(f"mutation targets unknown gene: {name}")
        current = next(gene for gene in offspring if gene.name == name)
        if current.protected:
            raise ValueError(f"protected gene cannot mutate: {name}")
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"mutation for {name} must be a non-empty string")
        offspring = [
            Gene(gene.name, value, False) if gene.name == name else gene
            for gene in offspring
        ]

    return Genome(
        project_id=child_id,
        genes=tuple(offspring),
        parent_ids=(left.project_id, right.project_id),
    )


def reproduce_generation(
    ledger: "LineageLedger",
    pairings: tuple[tuple[str, str, str], ...],
    *,
    mutations_by_child: Mapping[str, Mapping[str, str]] | None = None,
) -> tuple[Genome, ...]:
    """Create and register a batch of descendants from registered parents.

    A project may appear in multiple pairings and therefore create multiple
    descendants. The full batch is validated before any child is registered,
    preventing partial generation commits on ordinary validation failures.
    """
    if not isinstance(ledger, LineageLedger):
        raise ValueError("ledger must be a LineageLedger")
    if not isinstance(pairings, tuple) or not pairings:
        raise ValueError("pairings must be a non-empty tuple")
    if mutations_by_child is not None and not isinstance(mutations_by_child, Mapping):
        raise ValueError("mutations_by_child must be a mapping")

    child_ids: list[str] = []
    children: list[Genome] = []
    for pairing in pairings:
        if not isinstance(pairing, tuple) or len(pairing) != 3:
            raise ValueError("each pairing must be (left_id, right_id, child_id)")
        left_id, right_id, child_id = pairing
        if not ledger.contains(left_id) or not ledger.contains(right_id):
            raise ValueError("all parents must already be registered")
        if child_id in child_ids or ledger.contains(child_id):
            raise ValueError(f"duplicate or existing child ID: {child_id}")
        child_ids.append(child_id)
        mutations = (mutations_by_child or {}).get(child_id)
        children.append(reproduce(
            ledger.get(left_id), ledger.get(right_id), child_id,
            mutations=mutations,
        ))

    # All children are constructed and validated before the ledger is changed.
    for child in children:
        ledger.register(child)
    return tuple(children)


class LineageLedger:
    """Append-only in-memory ancestry ledger; persist snapshots externally."""

    def __init__(self) -> None:
        self._genomes: dict[str, Genome] = {}

    def register(self, genome: Genome) -> None:
        if not isinstance(genome, Genome):
            raise ValueError("only Genome instances can be registered")
        if genome.project_id in self._genomes:
            raise ValueError(f"project already registered: {genome.project_id}")
        missing = [parent for parent in genome.parent_ids if parent not in self._genomes]
        if missing:
            raise ValueError(f"unknown parent(s): {', '.join(missing)}")
        self._genomes[genome.project_id] = genome

    def contains(self, project_id: str) -> bool:
        return project_id in self._genomes

    def get(self, project_id: str) -> Genome:
        return self._genomes[project_id]

    def __len__(self) -> int:
        return len(self._genomes)
