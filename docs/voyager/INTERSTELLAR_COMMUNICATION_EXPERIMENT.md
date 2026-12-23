# HYPERVERSAL — Interstellar Communication Experiment

## Purpose

This work package develops an auditable, offline model of message preparation for hypothetical communications involving Voyager 1 and Voyager 2. It is a ground-side software experiment, not a connection to either spacecraft.

## What is implemented in this branch

- Deterministic byte packetization with sequence numbers.
- Per-packet SHA-256 integrity checks and payload reassembly.
- Explicit link profiles for spacecraft label, one-way light time, bitrate and maximum payload size.
- A simple idealized serialization-plus-propagation time estimate.
- Unit tests for round-trip integrity, corruption, missing packets and invalid parameters.

Example Python:

```python
from hv5.voyager.interstellar_comms import LinkProfile, report_json

profile = LinkProfile(
    spacecraft="Voyager 1",
    one_way_light_time_seconds=light_time_seconds,
    bitrate_bps=bitrate_bps,
    max_payload_bytes=128,
)
print(report_json(b"HYPERVERSAL: hello from Earth", profile))
```

Define `light_time_seconds` and `bitrate_bps` before constructing the profile, using explicitly sourced values for a dated scenario. The simulator intentionally does not embed stale or guessed spacecraft distance, light time or radio rate.

## Two independent experiment profiles

Create separate run manifests for Voyager 1 and Voyager 2. Each manifest must record:
- UTC scenario time and source of the one-way light-time estimate;
- source and applicability of the bitrate and framing assumptions;
- payload bytes and SHA-256 digest;
- packet size and packet count;
- software commit, Python version and configuration hash;
- calculated serialization and propagation times;
- explicit statement that no signal was transmitted.

## Physical and operational boundary

Voyager communication is a mission operation conducted by NASA/JPL using the Deep Space Network. HYPERVERSAL has no DSN access, spacecraft command authority, NASA/JPL credentials or authorization to transmit. This package cannot address messages to private individuals through a spacecraft.

Any real mission contact, command sequence, uplink or downlink experiment would require NASA/JPL authorization, mission-approved procedures and qualified operators. This repository must not attempt to access mission systems or impersonate them.

The model is deliberately incomplete. It does not simulate the full radio link: no modulation, channel coding, framing overhead, antenna gain, pointing, Doppler, noise, bit errors, retransmission, command validation, spacecraft flight software or DSN scheduling. Its time estimate is an idealized lower-bound model under caller-supplied assumptions, not a prediction of actual delivery.

## Proposed follow-up stages

1. Add dated, cited public ephemeris/light-time inputs and provenance validation.
2. Add mission-document-backed link profiles with versioned assumptions.
3. Add framing/error-control models only where authoritative public documentation supports them.
4. Add a comparison runner producing separate Voyager 1 and Voyager 2 manifests.
5. Publish a technical inquiry to NASA/JPL through an official public contact route, clearly requesting review and not claiming mission participation.
6. Keep any real transmission entirely outside this software until explicit mission authorization exists.

## Acceptance criteria

- Packet round-trip is byte-exact.
- Corrupt or missing packets are detected.
- All link parameters are explicit and validated.
- Every output includes the input digest, parameters and limitations.
- Tests make clear that this is a simulation, not a live spacecraft connection.
- No credentials, mission endpoints or command transmission functionality are included.

## Dated mission research — 2026-12-23

Official NASA reporting provides an unusually meaningful date connection for this project:

- NASA reported on 2026-12-22 that the Voyager 1 team commanded science-instrument data transmission to resume on 2026-12-17 and that the first science data reached the Deep Space Network on 2026-12-19.
- NASA reported on 2026-11-19 that Voyager 1 reached one light-day from Earth on 2026-11-18. A one-way radio travel time of about 24 hours therefore applies to that dated milestone, not as a timeless constant.
- NASA describes the Deep Space Network as the system used to command, track and monitor distant spacecraft. This is mission infrastructure, not a public message relay.
- NASA's SCaN public contact page lists scan@nasa.gov for general questions and comments. This is an appropriate channel for an inquiry about educational/outreach guidance, not a route to request unauthorized spacecraft transmission.

Sources:
- https://science.nasa.gov/blogs/voyager/2026/12/22/nasas-voyager-1-returns-science-data-to-earth-again/
- https://www.nasa.gov/news-release/nasas-voyager-1-makes-history-reaching-one-light-day-from-earth/
- https://www.nasa.gov/communicating-with-missions/dsn/
- https://www.nasa.gov/directorates/somd/space-communications-navigation-program/contact-scan/

The date 2026-12-19 is personally significant to the project contributor as their name day. The coincidence with the first science-data arrival is recorded as a personal project motivation only; it is not evidence that the spacecraft received a personal message.
