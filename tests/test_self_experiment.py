import pytest

from hv5.architecture.self_experiment import (
    ExperimentEngine, ExperimentError, ExperimentPlan,
)


def plan(name="trial-1", threshold=0.1):
    return ExperimentPlan(name, "A new approach improves throughput",
                          "throughput", "maximize", threshold)


def test_successful_experiment_stages_verified_build(tmp_path):
    engine = ExperimentEngine(tmp_path / "runs.sqlite3")
    calls = []
    def experiment(p):
        calls.append("experiment")
        return {"baseline": {"throughput": 10}, "candidate": {"throughput": 10.5}}
    def build(p, result):
        calls.append("build")
        return b"isolated-build-artifact"
    report = engine.run_once(plan(), experiment, build, now=123)
    assert report.status == "build_staged"
    assert report.improvement == pytest.approx(0.5)
    assert calls == ["experiment", "build"]
    assert engine.verify_report("trial-1")
    assert engine.staged_artifact("trial-1") == b"isolated-build-artifact"


def test_failed_hypothesis_never_calls_builder(tmp_path):
    engine = ExperimentEngine(tmp_path / "runs.sqlite3")
    called = []
    report = engine.run_once(
        plan(threshold=1.0),
        lambda p: {"baseline": {"throughput": 10}, "candidate": {"throughput": 10.2}},
        lambda p, r: called.append(True) or b"should-not-exist",
        now=124,
    )
    assert report.status == "experiment_failed"
    assert report.artifact_sha256 is None
    assert called == []
    assert engine.staged_artifact("trial-1") is None


def test_minimize_metric_and_duplicate_id(tmp_path):
    engine = ExperimentEngine(tmp_path / "runs.sqlite3")
    p = ExperimentPlan("latency", "Reduce latency", "ms", "minimize", 2)
    result = engine.run_once(
        p,
        lambda _: {"baseline": {"ms": 20}, "candidate": {"ms": 17}},
        lambda *_: b"patch",
    )
    assert result.improvement == 3
    with pytest.raises(ExperimentError, match="already recorded"):
        engine.run_once(p, lambda _: {}, lambda *_: b"x")


def test_rejects_nonfinite_metrics(tmp_path):
    engine = ExperimentEngine(tmp_path / "runs.sqlite3")
    with pytest.raises(ExperimentError, match="finite"):
        engine.run_once(
            plan(),
            lambda _: {"baseline": {"throughput": float("nan")},
                       "candidate": {"throughput": 20}},
            lambda *_: b"x",
        )


def test_rejects_oversized_build(tmp_path):
    engine = ExperimentEngine(tmp_path / "runs.sqlite3")
    p = ExperimentPlan("large", "test limit", "score", max_artifact_bytes=2)
    with pytest.raises(ExperimentError, match="size limit"):
        engine.run_once(
            p,
            lambda _: {"baseline": {"score": 1}, "candidate": {"score": 2}},
            lambda *_: b"oversized",
        )
