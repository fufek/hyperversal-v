# HYPERVERSAL Desktop (Rust)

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

The current GUI experiment call is synchronous; larger workloads may temporarily block the interface. A subsequent iteration should move execution to a worker thread and stream progress/cancellation while preserving the same archive contract.
