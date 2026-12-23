# HYPERVERSAL–VOYAGER quick start

This package is a **ground-side research toolset**. It does not communicate with Voyager, encode commands, or connect to NASA/JPL systems.

## Requirements
- Python 3.10 or newer
- pip
- pytest for development tests

## Install from a checkout
```bash
python -m pip install -e ".[dev]"
```

## Run the included demonstration
From the repository root:

```bash
hv5-voyager simulate examples/voyager/demo-payload.txt --archive voyager-demo.jsonl
hv5-voyager verify voyager-demo.jsonl
```

The default profile simulates a 160 bit/s link and 86,400 seconds of one-way propagation delay. These are configurable model inputs, not a live connection measurement. The simulator uses virtual time; it does not wait a day.

## Ingest a local public CSV dataset
First obtain a dataset from an authoritative source and check its access terms. Then record the real source URL, retrieval time, license/usage note and a stable dataset identifier:

```bash
hv5-voyager ingest-csv measurements.csv \
  --source-url "https://data.example.org/dataset.csv" \
  --retrieved-at "2026-12-23T12:00:00Z" \
  --license-note "Record the actual dataset license and attribution" \
  --dataset-id "provider-dataset-version" \
  --archive voyager-research.jsonl
hv5-voyager verify voyager-research.jsonl
```

Replace the example URL, timestamp, license and identifier with verified metadata. The ingestion command reads a local file; it does not download the URL. It records the file SHA-256, byte count, columns, row count, provenance and a descriptive summary of columns that contain only finite numeric values. It does not infer scientific units, decode Voyager telemetry formats, or establish that a dataset is authentic.

## Change the link model
```bash
hv5-voyager simulate examples/voyager/demo-payload.txt \
  --bandwidth-bps 160 \
  --one-way-delay-s 86400 \
  --packet-bytes 64 \
  --loss 0.02 \
  --seed 7 \
  --archive voyager-demo.jsonl
```

The seed makes packet-loss decisions repeatable for the same configuration. A nonzero loss probability can produce an incomplete transfer; the CLI exits with status 2 in that case.

## Python API
```python
from hv5.voyager.link import LinkConfig, LinkEmulator
from hv5.voyager.archive import VoyagerArchive

config = LinkConfig(bandwidth_bps=160, one_way_delay_s=86_400)
result = LinkEmulator(config).transfer(b"example science payload")
print(result.complete, result.completed_at_s)

archive = VoyagerArchive("voyager.jsonl")
archive.append({"kind": "simulation", "complete": result.complete})
print(archive.verify())
```

## Run tests
```bash
python -m pytest tests/test_voyager_simulator.py tests/test_voyager_cli.py tests/test_voyager_ingest.py -q
```

## Interpretation and limitations
- Transmission duration is payload bits divided by configured bit rate.
- Propagation delay is added after transmission.
- The link is a single FIFO channel.
- Outage windows are expressed as intervals on the virtual-time axis.
- Packet loss is simulated independently per packet using a seeded pseudo-random generator.
- The CSV importer is a provenance-aware local-file ingestion foundation, not a Voyager telemetry decoder.
- This version does not implement retransmission, radio modulation, antenna geometry, Doppler, real telemetry decoding, or flight-computer constraints.
- SHA-256 hash chaining detects changes to archived records; it does not prove that the archived event is scientifically true.
