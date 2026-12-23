# HYPERVERSAL Desktop (Rust)

> **EXPERIMENTAL RESEARCH PROTOTYPE — NOT A STABLE RELEASE.** HYPERVERSAL Desktop is an ongoing software and scientific experiment. The Qt/GTK interfaces, Rust integration, and experiment launcher are under active development; compatibility, performance, and results have not yet been independently validated across environments. Use only for evaluation and reproducible research, inspect the archived configuration and evidence, and do not rely on outputs as proof of a theorem or as production-grade conclusions. This branch is a public pull request, not a released or merged build.

Two native desktop frontends share one UI-independent Rust model:

- **Qt Quick**: `hyperversal-qt` (Rust + `qmetaobject` + QML).
- **GTK 4**: `hyperversal-gtk` (Rust + `gtk4`).
- **Shared core**: module catalogue and reproducible experiment launcher.

## Real experiment workflow

Both frontends now expose a **Run exact-reference study** action. It launches the existing HYPERVERSAL Max-Cut research implementation (`hv5.research.maxcut_study`) with an explicit vertex count, instance count and seed. The Python research engine generates weighted random graphs, computes exact optima by enumeration, and compares simulated annealing and tabu search.

Each run is archived in a unique directory under `research/desktop-experiments/` containing:
- `report.json`: per-instance data, algorithm scores, exact reference, gaps and summary.
- `experiment.json`: configuration, experiment ID, engine identifier and SHA-256 of the report.

The report's scope is finite-instance benchmarking only. Random graphs are not a representative sample of every Max-Cut problem, and the experiment does not establish universal algorithm superiority or prove a theorem.

The desktop launcher locates the project root from the current directory (or `HYPERVERSAL_ROOT`). It prefers `.venv/bin/hv5-maxcut-study`; if absent, it falls back to `python3 -m hv5.research.maxcut_study`. Install the project first so its Python dependencies and package imports are available.

## Requirements

- Rust stable (edition 2021), Cargo.
- Python 3.10+ and the HYPERVERSAL project installed in `.venv` (recommended).
- GTK: GTK 4 development headers and pkg-config.
- Qt: Qt 5 development packages including Qt Quick, Qt QML and qmake (qmetaobject 0.2 targets Qt 5).

Debian/Ubuntu:
```bash
sudo apt update
sudo apt install build-essential pkg-config python3-venv libgtk-4-dev qtbase5-dev qtdeclarative5-dev qtquickcontrols2-5-dev
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

Build and test:
```bash
cd desktop
cargo test --workspace
cargo check -p hyperversal-gtk
cargo check -p hyperversal-qt
```

Run either native application from the repository root:
```bash
cargo run --manifest-path desktop/Cargo.toml -p hyperversal-gtk
cargo run --manifest-path desktop/Cargo.toml -p hyperversal-qt
```

## Next engineering steps

The next iteration should make long-running studies responsive and their evidence easier to inspect. These are planned capabilities, not implemented features in this PR:

1. **Background execution:** run the research engine on a worker thread/process so neither native UI freezes; keep UI state changes on the GUI thread.
2. **Progress and cancellation:** emit structured progress events (current instance, algorithm/stage, completed/total) and support cooperative cancellation. A cancelled run must be marked explicitly and must never be presented as a complete result.
3. **Result visualisation:** add charts for per-instance cut values, exact-reference gaps, and aggregate distributions; always show the seed, configuration, instance count and exact-reference status alongside plots.
4. **Independent archive verification:** verify the archived report against its manifest/hash and semantic invariants using the repository verifier (or a dedicated Rust verifier), and display a clear verified/failed/incomplete status. Hash verification establishes integrity, not scientific truth or a theorem proof.

Suggested delivery order: background worker and typed event channel; progress/cancel lifecycle tests; archive verification and tamper tests; charts driven only by verified report data. Preserve unique, non-overwriting archives and the existing Python engine as the computational source of truth.

## Current limitations

The current GUI experiment call is synchronous; larger workloads may temporarily block the interface. Progress reporting, cancellation, charts and independent archive verification are roadmap items and are not implemented by this PR.
