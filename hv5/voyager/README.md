# HYPERVERSAL–VOYAGER quick start

This package is a **ground-side research simulator**. It does not communicate with Voyager, encode commands, or connect to NASA/JPL systems.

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

## Change the model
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
python -m pytest tests/test_voyager_simulator.py -q
```

## Interpretation
- Transmission duration is payload bits divided by configured bit rate.
- Propagation delay is added after transmission.
- The link is a single FIFO channel.
- Outage windows are expressed as intervals on the virtual-time axis.
- Packet loss is simulated independently per packet using a seeded pseudo-random generator.
- This initial version does not implement retransmission, radio modulation, antenna geometry, Doppler, real telemetry decoding, or flight-computer constraints.
- SHA-256 hash chaining detects accidental or unauthorized edits to archived records; it does not prove that the archived event is scientifically true.
