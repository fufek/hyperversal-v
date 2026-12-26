import pytest

from hv5.architecture.variation import (
    VariationChange, VariationError, VariationProposal,
    apply_proposal, compare_variation, configuration_digest,
)


def proposal(baseline, changes):
    return VariationProposal(
        proposal_id="proposal-001",
        baseline_version="v1",
        baseline_digest=configuration_digest(baseline),
        changes=tuple(changes),
        rationale="bounded test variation",
        expected_effects={"hypothesis": "lower resource use"},
    )


def test_apply_data_only_proposal_and_compare():
    baseline = {"strategy": {"iterations": 10}, "limits": {"cpu": 5}}
    item = proposal(baseline, [
        VariationChange("replace", "/strategy/iterations", 8),
        VariationChange("add", "/strategy/mode", "conservative"),
    ])
    candidate = apply_proposal(baseline, baseline_version="v1", proposal=item)
    comparison = compare_variation(
        baseline, candidate,
        changed_paths=tuple(change.path for change in item.changes),
    )
    assert candidate == {
        "strategy": {"iterations": 8, "mode": "conservative"},
        "limits": {"cpu": 5},
    }
    assert baseline["strategy"]["iterations"] == 10
    assert comparison.baseline_digest == configuration_digest(baseline)
    assert comparison.candidate_digest == configuration_digest(candidate)
    assert comparison.changed_paths == ("/strategy/iterations", "/strategy/mode")
    assert item.proposal_digest


def test_reject_stale_baseline_version_or_digest():
    baseline = {"x": 1}
    item = proposal(baseline, [VariationChange("replace", "/x", 2)])
    with pytest.raises(VariationError):
        apply_proposal(baseline, baseline_version="v2", proposal=item)
    with pytest.raises(VariationError):
        apply_proposal({"x": 3}, baseline_version="v1", proposal=item)


@pytest.mark.parametrize("operation,path,value", [
    ("add", "/x", 2),
    ("replace", "/missing", 2),
    ("remove", "/missing", None),
])
def test_reject_invalid_target_semantics(operation, path, value):
    baseline = {"x": 1}
    item = proposal(baseline, [VariationChange(operation, path, value)])
    with pytest.raises(VariationError):
        apply_proposal(baseline, baseline_version="v1", proposal=item)


def test_remove_existing_key():
    baseline = {"x": 1, "y": 2}
    item = proposal(baseline, [VariationChange("remove", "/x")])
    assert apply_proposal(baseline, baseline_version="v1", proposal=item) == {"y": 2}


@pytest.mark.parametrize("path", ["/", "/x/y", "/../x", "/x~1y", "/__proto__"])
def test_reject_unsafe_or_unsupported_paths(path):
    with pytest.raises(VariationError):
        VariationChange("replace", path, 1)


def test_reject_code_like_and_non_json_values():
    with pytest.raises(VariationError):
        VariationChange("replace", "/x", object())
    with pytest.raises(VariationError):
        VariationChange("replace", "/x", float("nan"))


def test_reject_duplicate_paths_and_oversized_proposal():
    baseline = {"x": 1}
    with pytest.raises(VariationError):
        proposal(baseline, [
            VariationChange("replace", "/x", 2),
            VariationChange("replace", "/x", 3),
        ])
    with pytest.raises(VariationError):
        proposal(baseline, [VariationChange("add", f"/k{i}", i) for i in range(33)])


def test_proposal_serialization_is_deterministic():
    baseline = {"b": 2, "a": 1}
    item = proposal(baseline, [VariationChange("replace", "/a", 9)])
    assert item.canonical_bytes() == item.canonical_bytes()
    assert len(item.proposal_digest) == 64
