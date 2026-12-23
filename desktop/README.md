# HYPERVERSAL Desktop (Rust)

Two native desktop frontends share one UI-independent Rust model:

- **Qt Quick** frontend: `hyperversal-qt` (Rust + `qmetaobject` + QML).
- **GTK 4** frontend: `hyperversal-gtk` (Rust + `gtk4`).
- **Shared core**: module catalogue and dashboard snapshot in `core`.

This is the first functional desktop shell. It displays the current desktop module catalogue and status snapshot. It does not yet execute Python research jobs, fetch data, or invoke GitHub actions; those integrations are planned follow-up work.

## Requirements

- Rust stable (edition 2021), Cargo.
- GTK build: GTK 4 development headers and pkg-config.
- Qt build: Qt 5 development packages including Qt Quick, Qt QML and qmake (the qmetaobject 0.2 binding targets Qt 5).
- Linux desktop session for running the graphical windows.

Debian/Ubuntu packages:

```bash
sudo apt update
sudo apt install build-essential pkg-config libgtk-4-dev qtbase5-dev qtdeclarative5-dev qtquickcontrols2-5-dev
```

## Build, test and run

From the repository root:

```bash
cd desktop
cargo test --workspace
cargo run -p hyperversal-gtk
cargo run -p hyperversal-qt
```

The two frontends are separate native executables. Run them in separate commands; each opens its own desktop window.

## Scope and next integration steps

The shared core is intentionally independent of GTK and Qt. Future work can add typed adapters to the existing Python CLI (`hv5-modules`, `hv5-data`, `hv5-verify`) without coupling research logic to a GUI toolkit. The current module states are descriptive UI metadata, not claims that every research module is implemented.
