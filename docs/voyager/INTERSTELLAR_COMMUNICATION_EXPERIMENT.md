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


## Expanded channel model

The `hv5.voyager.channel` module adds a reproducible stop-and-wait channel experiment:

- Caller-supplied bit-error rate (BER), frame overhead, retry budget and random seed.
- Per-frame corruption probability derived from the assumed independent bit-error model.
- Retransmission accounting and elapsed-time estimate including round-trip propagation.
- Exact reassembly only when all packets arrive.
- Explicit ideal-ACK assumptions: acknowledgements consume no modeled bits, have no processing delay and are never lost.

Example:

```python
from hv5.voyager.channel import ChannelProfile, simulate_noisy_channel
from hv5.voyager.interstellar_comms import LinkProfile

result = simulate_noisy_channel(
    b"HYPERVERSAL: hello from Earth",
    LinkProfile(
        spacecraft="Voyager 1",
        one_way_light_time_seconds=86400.0,
        bitrate_bps=160.0,
        max_payload_bytes=128,
    ),
    ChannelProfile(
        bit_error_rate=1e-7,  # hypothetical; not a measured Voyager BER
        frame_overhead_bytes=8,
        max_retries=3,
        random_seed=20261219,
    ),
)
```

The example values are illustrative scenario assumptions. In particular, BER is not an observed Voyager channel measurement, and 86,400 seconds is a rounded one-light-day reference, not a current ephemeris result. NASA reported that Voyager 1 reached one light-day from Earth on 2026-11-18. NASA's interstellar-science page describes science data return at 160 bit/s in real time and an average of 6–8 hours of DSN tracking per spacecraft per day. These facts motivate scenarios but do not establish a guaranteed continuous contact window or identical current operating parameters for every pass.

## Authoritative reference data and ephemeris

Use the JPL Horizons API for dated geometry rather than hard-coding a present-day distance or light time:

- Voyager 1 Horizons object ID: `-31`.
- Voyager 2 Horizons object ID: `-32`.
- Horizons trajectories are documented as available through 2049.
- API documentation: https://ssd-api.jpl.nasa.gov/doc/horizons.html
- Object/time-span reference: https://ssd.jpl.nasa.gov/horizons/news.html

Every imported ephemeris record should preserve the exact request parameters, UTC epoch, target ID, observer/center, time scale, units, raw response, retrieval timestamp and SHA-256 digest. Do not silently substitute a different time scale, observer center or output quantity. A live API fetcher should be a separate, opt-in data acquisition component; the deterministic simulator itself remains offline.

## Mission-specific facts used as model boundaries

- NASA's Voyager interstellar-science page states that science data are returned in real time at 160 bit/s and that the DSN provides an average of 6–8 hours of real-time tracking per spacecraft per day: https://science.nasa.gov/mission/voyager/interstellar-science/
- NASA reported Voyager 1's one-light-day milestone on 2026-11-18: https://science.nasa.gov/mission/voyager/voyager-1/voyager-1-what-is-a-light-day/
- NASA reported on 2026-12-22 that Voyager 1 science data transmission resumed on 2026-12-17 and the first science data reached the DSN on 2026-12-19: https://science.nasa.gov/blogs/voyager/2026/12/22/nasas-voyager-1-returns-science-data-to-earth-again/
- NASA's instrument overview gives additional historical/mission-context rates and frequency bands; these vary by operating mode and should not be collapsed into one universal bitrate: https://science.nasa.gov/mission/voyager/instruments/

The model must label each value as one of: `measured`, `officially_published_reference`, `scenario_assumption`, or `derived`. Do not label an illustrative BER, retry policy, contact window, or framing overhead as measured mission data.
