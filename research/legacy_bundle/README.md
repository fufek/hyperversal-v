# Legacy HV5 research bundle

Imported from the user-provided `hv5_research_bundle.zip`.

## Contents

- `quantum_comparison.json`: summary of four reported Ising/QUBO benchmark cases.
- `chimera/ising_quantum_report.json`
- `sherrington_kirkpatrick/ising_quantum_report.json`
- `triangular_frustrated/ising_quantum_report.json`
- `number_partitioning/ising_quantum_report.json`

## Provenance and limitations

These files are preserved as legacy research artifacts. Their scores and runtimes are reported values from the supplied archive; they have **not** been independently reproduced or validated by the current HYPERVERSAL V test suite.

The archive references GraphML inputs under `data/` (for example, `data/cli_chimera.graphml`), but those GraphML files are not included in the ZIP. Consequently, the reported graph sizes and benchmark values cannot be fully reconstructed from this bundle alone.

The accompanying PDF describes a "D-Wave Chimera QPU" benchmark, but the supplied artifacts do not establish that a physical D-Wave QPU was used. Treat this as a model/topology label, not evidence of hardware execution or quantum advantage.

The LaTeX source also contains an unescaped ampersand in its title (`Quantum & Complex Networks`), which produces a LaTeX error in the included build log. The PDF exists, but the source should be corrected before treating the report as reproducibly buildable.

## Integration policy

These artifacts are kept separate from the runtime engine. They may be used later as fixtures for report parsing, benchmark visualization, and reproducibility tooling after the missing inputs, algorithms, seeds, and environment details are recovered.
