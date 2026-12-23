import json
import pytest
from hv5.algorithms.parallel_tempering import parallel_tempering
from hv5.benchmarks.adapters import KnapsackAdapter, MaxCutAdapter, ParallelTemperingAdapter
from hv5.benchmarks.runner import run_benchmark
from hv5.problems.ising import IsingModel
from hv5.problems.knapsack import Knapsack
from hv5.problems.maxcut import MaxCut

def test_parallel_tempering_is_seed_reproducible():
    model = IsingModel((0.0, 0.0, 0.0), ((0, 1, -1.0), (1, 2, -1.0), (0, 2, 0.7)))
    first = parallel_tempering(model, replicas=4, sweeps=40, seed=13)
    second = parallel_tempering(model, replicas=4, sweeps=40, seed=13)
    assert first == second
    assert model.energy(first.best_spins) == pytest.approx(first.best_energy)
    assert 0.0 <= first.local_acceptance_rate <= 1.0
    assert 0.0 <= first.swap_acceptance_rate <= 1.0

def test_parallel_tempering_rejects_bad_configuration():
    model = IsingModel((0.0, 0.0), ((0, 1, -1.0),))
    with pytest.raises(ValueError): parallel_tempering(model, replicas=1)
    with pytest.raises(ValueError): parallel_tempering(model, sweeps=0)

@pytest.mark.parametrize("adapter,parameters", [
    (MaxCutAdapter(MaxCut(3, ((0, 1, 1.0), (1, 2, 1.0), (0, 2, 1.0)))), (3, 30)),
    (KnapsackAdapter(Knapsack((2, 3, 4), (3.0, 4.0, 5.0), 5)), (3, 30)),
    (ParallelTemperingAdapter(IsingModel((0.0, 0.0, 0.0), ((0, 1, -1.0), (1, 2, 0.8)))), (4, 30)),
])
def test_adapters_are_deterministic_and_pass_gate(adapter, parameters):
    assert adapter.evaluate(parameters, 77) == adapter.evaluate(parameters, 77)
    assert adapter.quality_gate(parameters, 77)

@pytest.mark.parametrize("problem", ["maxcut", "knapsack", "parallel-tempering"])
def test_benchmark_evolution_writes_auditable_report(problem, tmp_path):
    report = run_benchmark(problem, seed=9, output_dir=tmp_path,
        population_size=4, generations=2, evaluation_budget=12)
    assert report["kind"] == "real-problem-benchmark-evolution"
    assert report["problem"] == problem
    assert report["result"]["evaluations"] <= 12
    assert report["confirmation_seed"] == 10009
    assert report["quality_gate_seed"] == 20009
    saved = json.loads((tmp_path / "runs" / f"{problem}-9.json").read_text())
    assert saved == json.loads(json.dumps(report))
