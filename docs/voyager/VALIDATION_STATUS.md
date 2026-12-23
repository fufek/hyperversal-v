# Voyager simulator validation status

This file separates implementation from evidence. Update it only from actual local or CI output.

| Area | Implemented in branch | Evidence required |
|---|---:|---|
| Virtual-time FIFO link | Yes | Unit tests and CI |
| Configurable bandwidth and propagation delay | Yes | Unit tests and CI |
| Seeded packet loss | Yes | Repeatability test and CI |
| Outage-window scheduling | Yes | Boundary tests and CI |
| Append-only JSONL hash-chain archive | Yes | Integrity/tamper tests and CI |
| CLI simulation and archive verification | Yes | Subprocess smoke test and CI |
| Public NASA/PDS telemetry ingestion | No | Separate parser, provenance and licensing review |
| Real telemetry decoding | No | Dataset-specific specification and validation |
| Radio/antenna/trajectory physics | No | Validated model and independent review |
| Flight software or spacecraft command interface | Intentionally absent | Out of scope for this prototype |

A green CI run demonstrates that the tested software passed the defined automated checks in that environment. It does not establish NASA/JPL approval, flight readiness, physical fidelity of the simplified link model, or scientific validity of any future analysis.
