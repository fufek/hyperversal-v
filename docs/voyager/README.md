# HYPERVERSAL–VOYAGER: ground-side research profile

**Status:** concept and software requirements proposal. Not flight software. Not approved by NASA/JPL. No commands have been sent to either spacecraft.

## Mission concept
Create a HYPERVERSAL profile for studying Voyager mission data and engineering history under extreme constraints: very low data rates, long communication delays, limited onboard resources, intermittent contact, strict command safety, and long-lived scientific archives.

The first deliverable is a **ground-side research and emulation environment**. It can ingest public mission data and documents, preserve source provenance, model delayed/limited links, and test store-and-forward research workflows. It does not run on Voyager and does not control either spacecraft.

## Why this is relevant
NASA reports that Voyager science data is returned at approximately 160 bits per second. Voyager 1 is now more than one light-day from Earth, so a command/response exchange takes roughly two days. The spacecraft have extremely limited legacy computing resources and power budgets. These constraints make them valuable case studies for resilient, low-bandwidth, long-duration computing.

NASA sources:
- [Voyager mission status and instrument table](https://science.nasa.gov/mission/voyager/where-are-voyager-1-and-voyager-2-now/)
- [Voyager interstellar science and data rate](https://science.nasa.gov/mission/voyager/interstellar-science/)
- [Voyager FAQ: onboard computers and memory](https://science.nasa.gov/mission/voyager/frequently-asked-questions/)
- [Voyager 1 science data restored, 22 December 2026](https://science.nasa.gov/blogs/voyager/2026/12/22/nasas-voyager-1-returns-science-data-to-earth-again/)

## Core design principles
1. Ground-side first: all initial software runs on ordinary computers and public datasets.
2. Read-only by default: ingest and analyze; never generate or transmit spacecraft commands.
3. Delay tolerant: model latency, interrupted links, small packets, retries, checksums, and store-and-forward queues.
4. Resource bounded: configurable CPU, memory, storage, energy, and bandwidth budgets.
5. Fault tolerant: crash-safe archives, resumable processing, duplicate detection, and integrity checks.
6. Evidence preserving: each result stores source URL, retrieval time, source checksum where possible, parser version, parameters, and software commit.
7. No false flight claims: a successful emulator test is not a flight qualification or NASA approval.

## Initial modules
- voyager_ingest: import public mission documentation and datasets with provenance.
- voyager_link: simulate bandwidth, latency, outages, and packet loss.
- voyager_archive: append-only, checksummed store for telemetry samples and analysis reports.
- voyager_budget: enforce configurable resource limits.
- voyager_analysis: offline analysis of public science data, beginning with documented samples.
- voyager_replay: deterministic replay of a recorded dataset and its processing steps.
- voyager_safety: hard separation between analysis tools and any hypothetical command-generation interface. The initial implementation contains no command uplink.

## Acceptance criteria for a first ground-side prototype
- Import one public dataset with source and license metadata.
- Validate schema, units, timestamps, and missing values.
- Replay the same input deterministically.
- Simulate 160 bit/s throughput and approximately one-day one-way latency as configurable test conditions, not universal constants.
- Demonstrate interruption, restart, duplicate packet handling, and archive integrity.
- Produce a report distinguishing measured data from simulated link conditions.
- Include tests for resource limits and malformed input.
- Keep all spacecraft-command functionality absent.

## What this profile cannot do
- It cannot be uploaded to Voyager as-is.
- It cannot replace NASA/JPL flight software or ground operations.
- It cannot infer permission to communicate with, command, or modify a spacecraft.
- It cannot promise useful onboard computation within Voyager's legacy architecture.
- It cannot claim flight readiness, mission endorsement, or NASA/JPL collaboration.

Any future flight-software discussion would require mission-owner authorization, authoritative interface documentation, hardware-in-the-loop validation, formal safety review, and a separately approved engineering process. This proposal does not initiate that process.

## Roadmap
1. Public-data inventory and provenance rules.
2. Ground-side ingestion and deterministic replay.
3. Delay-tolerant link emulator.
4. Resource-budget and fault-injection tests.
5. Independent review of the prototype and its claims.
6. Only after those gates: consider whether a research proposal to the relevant mission institutions is warranted.
