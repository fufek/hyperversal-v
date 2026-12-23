# How Voyager 1 and Voyager 2 work — operational systems guide

**Status:** research note for the HYPERVERSAL offline simulator  
**Evidence rule:** distinguish documented design facts, dated operational reports, derived quantities and scenario assumptions. A design description is not proof that every subsystem remains available today.

## 1. System in one picture

A Voyager communication session is a coordinated operation across two segments:

- **Space segment:** spacecraft antenna and radio-frequency subsystem, command/telemetry modulation and detection, onboard computers, data handling, attitude control, power system and science instruments.
- **Ground segment:** NASA/JPL mission operations, Deep Space Network (DSN) antennas and radio equipment, tracking/telemetry/command processing, data delivery to the project team.

The spacecraft does not broadcast like a local radio station. Its high-gain antenna concentrates a very weak radio signal into a narrow beam and must remain accurately pointed toward Earth. The ground station must know where and when to point, acquire the carrier, track it and decode the telemetry.

## 2. Spacecraft subsystems and their jobs

### Command Computer Subsystem (CCS)
The CCS provides command sequencing and control functions. NASA's spacecraft overview describes command decoding, fault detection/corrective routines, antenna-pointing information and spacecraft sequencing information. In simplified terms: it interprets authorized ground instructions and coordinates onboard activities.

### Flight Data Subsystem (FDS)
The FDS handles spacecraft data and timing functions. NASA's FAQ describes its role in keeping spacecraft time and providing frequency references; mission descriptions also identify it as a key part of collecting/formatting science and engineering data for telemetry. Do not model it as a modern general-purpose computer or assume arbitrary software can be uploaded.

### Attitude and Articulation Control Subsystem (AACS)
AACS controls spacecraft orientation and keeps the high-gain antenna pointed toward Earth. It also controls attitude maneuvers and scan-platform positioning. Pointing is a communications dependency: a functioning transmitter is not enough if the antenna is not correctly oriented.

### Radio-frequency and modulation/demodulation subsystems
The radio-frequency subsystem receives uplink signals and generates downlink carriers. The modulation/demodulation subsystem extracts command data from the received signal and prepares telemetry for transmission. JPL's Voyager telecom design reference describes redundant components and selectable operating modes; some capabilities in the original design have since been lost or retired.

### Antennas
Each spacecraft has a 3.7-metre high-gain antenna (HGA) and a low-gain antenna (LGA). The HGA provides the narrow, high-gain path used for long-distance communications. The LGA offers a wider but much less capable link and is not an interchangeable way to preserve the normal distant downlink rate.

### Power: radioisotope thermoelectric generators
Three RTGs provide electrical power by converting heat from radioactive decay into electricity. Available electrical power declines over time. Mission operators therefore manage a shrinking power budget and have turned off instruments or heaters to preserve essential functions. This means link availability and science payload status are time-dependent, not fixed properties of the original spacecraft design.

## 3. Uplink: Earth to spacecraft

1. Mission operators prepare and validate a command sequence using mission-approved procedures.
2. The command data is delivered to the DSN station and configured for the planned pass.
3. The station generates the radio-frequency uplink and transmits it through its antenna.
4. Voyager receives the S-band uplink, detects/demodulates the command signal and routes decoded command data to onboard command handling.
5. The spacecraft executes commands according to its onboard logic and operating state.

NASA's spacecraft overview lists a 16-bit/s S-band command rate. That is a documented reference rate, not an invitation to generate or transmit commands. HYPERVERSAL must never attempt to contact the DSN or encode mission commands for transmission.

## 4. Downlink: spacecraft to Earth

1. Instruments and engineering subsystems produce science and health/status data.
2. Onboard data handling formats the data for telemetry.
3. The radio system modulates the downlink carrier and amplifies it.
4. The HGA directs the signal toward Earth.
5. A DSN antenna receives the weak signal; station equipment tracks, demodulates and decodes it.
6. Telemetry is transferred through the ground network to mission systems for engineering review, storage and scientific analysis.

NASA's published overview describes X-band as the primary science/engineering downlink and lists 160 bit/s as a normal telemetry reference, with higher rates for particular playback modes. The same page also describes S-band engineering telemetry. These rates refer to different channels and modes: never collapse them into one universal Voyager bitrate. Current operations can differ from original design capabilities.

## 5. What the DSN contributes

The DSN is not merely a large antenna. It provides:
- scheduled ground-station coverage and antenna pointing;
- uplink generation and command transmission;
- downlink carrier acquisition and tracking;
- ranging and Doppler observations used by navigation teams;
- telemetry decoding and delivery to mission operations;
- monitoring of ground-system performance.

A contact window is a scheduled and geometrically feasible opportunity, not a guarantee of uninterrupted data flow. Availability depends on station scheduling, spacecraft visibility, antenna pointing, link margin, spacecraft configuration and mission priorities.

## 6. Why the link is difficult

The main engineering constraints include:

- **Free-space path loss:** received power falls dramatically with distance.
- **Antenna pointing:** the HGA beam is narrow; pointing errors reduce received signal.
- **Low data rate and limited power:** the spacecraft has a finite electrical budget and very long propagation delay.
- **Doppler and frequency stability:** relative motion shifts the received carrier; stable references and tracking are important.
- **Noise and link margin:** receiver sensitivity, bandwidth, coding and signal-to-noise ratio affect whether bits can be recovered.
- **Finite ground contact:** DSN antennas are shared across missions and passes are scheduled.
- **Ageing hardware and changing configuration:** redundancy, failed components and power-saving decisions mean the two probes must not be assumed identical in their present operational state.

This guide intentionally does not invent a current Voyager bit-error rate, coding configuration, live link margin or contact schedule. Those require dated authoritative operational data.

## 7. What HYPERVERSAL should model

| Mission concept | Offline model component | Required provenance |
|---|---|---|
| Earth-spacecraft distance | dated one-way light time | JPL Horizons request, epoch, observer, units |
| Uplink/downlink rate | directional link profile | NASA/JPL source and mode/date |
| Contact opportunity | pass-window scheduler | published schedule or clearly labelled synthetic window |
| HGA pointing | pointing availability factor | sourced geometry/assumption; no fake precision |
| Noise and decoding | channel error/coding experiment | measured values if available; otherwise scenario assumptions |
| Onboard data handling | telemetry framing/packetization | documented format or explicitly synthetic format |
| Power constraints | time-varying power budget | dated mission source; no extrapolated certainty |
| Operations | state machine and event log | documented states; simulator-only transitions |

### Required labels on every parameter

Use exactly one provenance class:
- `measured` — an observation from a documented measurement;
- `officially_published_reference` — a value stated in an authoritative source;
- `derived` — calculated from preserved source inputs and a documented formula;
- `scenario_assumption` — selected for an experiment, not claimed as mission fact.

Every run should preserve UTC epoch, source URL, retrieval time, raw input or immutable snapshot, units, configuration, software commit and SHA-256 digest. If a value is unknown, record it as unknown rather than silently filling it.

## 8. Voyager 1 and Voyager 2 are separate cases

The probes were designed as twins, but their current hardware health, operational history, receiver configuration, available instruments, power budget and link geometry must be represented separately. The simulator should use separate dated profiles and must not copy a Voyager 1 parameter into Voyager 2 (or vice versa) without evidence that it applies to both.

For ephemeris work, JPL Horizons identifies Voyager 1 as `-31` and Voyager 2 as `-32`. Preserve the exact Horizons query parameters and response with each scenario.

## 9. Explicit HYPERVERSAL safety boundary

This repository is a ground-side educational/research simulator. It has no DSN connection, spacecraft credentials, command authority or NASA/JPL authorization. It must not:
- transmit RF signals or attempt to access mission systems;
- generate operational command sequences;
- impersonate NASA/JPL systems or claim a spacecraft received a payload;
- infer a live contact window or spacecraft state from a simplified simulation;
- present illustrative BER, retries, coding or link budgets as measured Voyager data.

All experiments are offline and reproducible. Any real mission interaction belongs exclusively to NASA/JPL-authorized personnel and procedures.

## 10. References

1. NASA, [Voyager spacecraft](https://science.nasa.gov/mission/voyager/spacecraft/) — spacecraft subsystems, antenna, bands, reference data rates and RTGs.
2. NASA, [Voyager instruments](https://science.nasa.gov/mission/voyager/instruments/) — instrument status and spacecraft subsystem overview.
3. NASA, [Frequently asked questions](https://science.nasa.gov/mission/voyager/frequently-asked-questions/) — onboard timing and data-system context.
4. NASA, [Chapter 10: Telecom](https://science.nasa.gov/learn/basics-of-space-flight/chapter10-1/) — uplink/downlink, antenna gain and radio-link fundamentals.
5. NASA, [Chapter 18: Deep Space Network](https://science.nasa.gov/learn/basics-of-space-flight/chapter18-1/) — navigation, telemetry and command data types.
6. NASA, [Deep Space Network data flow](https://science.nasa.gov/learn/basics-of-space-flight/chapter18-3/) — ground-station processing and data delivery.
7. JPL DESCANSO, [Voyager Telecommunications System Design](https://descanso.jpl.nasa.gov/DPSummary/Descanso4--Voyager_new.pdf) — detailed historical design reference. It documents original design and historical operating modes; it is not a statement that every original capability remains available today.
8. JPL, [Horizons API documentation](https://ssd-api.jpl.nasa.gov/doc/horizons.html) — dated geometry and reproducible ephemeris requests.

---
*This document is an engineering orientation guide, not an operational handbook. For a simulation, cite and version every parameter; for real operations, defer to mission-approved NASA/JPL documentation and personnel.*
