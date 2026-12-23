# Integrated Research Cycle

The `hv5-integrated-research` command composes existing HYPERVERSAL components into one bounded, owner-gated run:

- module registry inventory (declarative metadata, not proof all units execute);
- provenance-aware knowledge record validation;
- research questions, evidence gaps, and proposed search queries;
- dialectical analysis of competing hypotheses;
- six philosophical adversarial review lenses;
- optional comparison of a baseline and counterfactual assumption set;
- optional bounded Max-Cut and pigeonhole SAT experiments;
- append-only run directory with report and SHA-256 manifest.

## Owner control

A valid initialized control plane is required. New control planes start stopped:

```bash
hv5-control init
# Save the one-time token in a secure password manager.
export HV5_OWNER_TOKEN='...'
hv5-control resume
```

Run a planning/review cycle:

```bash
hv5-integrated-research request.json
```

Run the bounded finite experiments only when explicitly requested:

```bash
hv5-integrated-research request.json --run-experiments
```

Stop and inspect:

```bash
hv5-control stop
hv5-control status
```

The scheduler and integrated cycle check the durable STOP latch at admission and stage boundaries. This first integrated version does not yet preempt an experiment already executing inside the same process, supervise arbitrary child processes, or provide a desktop STOP button. Do not treat STOP as full process isolation until those controls are implemented and tested.

## Request format

```json
{
  "topic": "A measurable research question",
  "domain": "interdisciplinary",
  "knowledge_records": [],
  "candidate_hypotheses": [
    "Hypothesis A with a testable prediction",
    "Competing hypothesis B with a testable prediction"
  ],
  "world_scenarios": null,
  "experiment_config": {
    "track": "all",
    "seed": 20261223,
    "maxcut_vertices": 10,
    "maxcut_instances": 4,
    "annealing_iterations": 500,
    "tabu_iterations": 150,
    "min_pigeons": 2,
    "max_pigeons": 7
  }
}
```

A knowledge record must satisfy the schema in `hv5.research.knowledge`, including source locator, access time, epistemic status, and limitations. Use `world_scenarios` only as a two-element [baseline, alternative] array.

## Scientific and privacy boundaries

- Proposed web queries are not executed searches; no source is fabricated.
- Input source fields are validated, but truth and source contents are not independently checked by this cycle.
- Candidate hypotheses remain unverified; dialectical and philosophical layers do not choose a winner.
- Counterfactual comparison reports assumption differences, not evidence for another physical universe.
- Bounded experiments are finite computational studies, not proofs of Millennium problems.
- Reports remain local. The command does not publish private knowledge or send conversations to a public model.
- Each cycle uses a unique output directory; prior reports are never overwritten.
