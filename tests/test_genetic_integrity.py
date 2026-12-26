import pytest

from hv5.evolution.genetics import Gene, Genome, LineageLedger, reproduce


def parents():
    return (
        Genome("A", (Gene("protocol", "v1", True), Gene("method", "alpha"))),
        Genome("B", (Gene("protocol", "v1", True), Gene("method", "beta"),
                     Gene("new-insight", "observed"))),
    )


def test_child_inherits_both_parents_and_protected_gene():
    a, b = parents()
    child = reproduce(a, b, "C")
    assert child.parent_ids == ("A", "B")
    assert {gene.name for gene in child.genes} == {
        "protocol", "method", "new-insight"
    }
    assert next(g for g in child.genes if g.name == "protocol") == Gene(
        "protocol", "v1", True
    )


def test_mutations_are_explicit_and_cannot_change_protected_genes():
    a, b = parents()
    child = reproduce(a, b, "C", mutations={"method": "gamma"})
    assert next(g for g in child.genes if g.name == "method").value == "gamma"
    with pytest.raises(ValueError, match="protected"):
        reproduce(a, b, "D", mutations={"protocol": "v2"})


def test_conflicting_protected_genes_stop_reproduction():
    a = Genome("A", (Gene("protocol", "v1", True),))
    b = Genome("B", (Gene("protocol", "v2", True),))
    with pytest.raises(ValueError, match="conflict"):
        reproduce(a, b, "C")


def test_offspring_fingerprint_is_stable_and_changes_with_mutation():
    a, b = parents()
    child = reproduce(a, b, "C")
    same = reproduce(a, b, "C")
    changed = reproduce(a, b, "C", mutations={"method": "delta"})
    assert child.fingerprint == same.fingerprint
    assert len(child.fingerprint) == 64
    assert child.fingerprint != changed.fingerprint


def test_lineage_ledger_requires_registered_parents_and_prevents_replacement():
    a, b = parents()
    ledger = LineageLedger()
    with pytest.raises(ValueError, match="unknown parent"):
        ledger.register(reproduce(a, b, "C"))
    ledger.register(a)
    ledger.register(b)
    child = reproduce(a, b, "C")
    ledger.register(child)
    grandchild = reproduce(child, a, "D")
    ledger.register(grandchild)
    assert ledger.get("D").parent_ids == ("C", "A")
    assert len(ledger) == 4
    with pytest.raises(ValueError, match="already registered"):
        ledger.register(child)


def test_genome_rejects_duplicate_genes_and_bad_parent_ids():
    with pytest.raises(ValueError, match="unique"):
        Genome("A", (Gene("x", "1"), Gene("x", "2")))
    with pytest.raises(ValueError, match="parent_ids"):
        Genome("B", (), parent_ids=["A"])
