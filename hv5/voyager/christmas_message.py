"""Offline Christmas message experiment for Voyager 1 and Voyager 2.

This module prepares and simulates a payload. It never transmits RF, contacts
the DSN, or creates spacecraft commands. All non-live parameters carry
explicit provenance labels.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json

from .interstellar_comms import LinkProfile, simulate_transmission


MESSAGE = (
    "MERRY CHRISTMAS, VOYAGER 1 & 2\n"
    "From Earth, with hope and curiosity.\n"
    "Wherever your journey takes you, may the light of discovery travel with you.\n"
    "WESOŁYCH ŚWIĄT!\n"
    "A message from humanity — and HYPERVERSAL.\n"
)
PAYLOAD = MESSAGE.encode("utf-8")
PAYLOAD_SHA256 = hashlib.sha256(PAYLOAD).hexdigest()

NASA_REALTIME_SCIENCE_RATE_BPS = 160.0
NASA_RATE_SOURCE = (
    "https://science.nasa.gov/mission/voyager/interstellar-science/"
)

# Voyager 1 reached one light-day on 2026-11-18. This is a dated reference
# scenario, not a claim about the exact light time at experiment execution.
VOYAGER_1_REFERENCE_LIGHT_TIME_SECONDS = 86_400.0
VOYAGER_1_LIGHT_TIME_SOURCE = (
    "https://www.nasa.gov/news-release/"
    "nasas-voyager-1-makes-history-reaching-one-light-day-from-earth/"
)

# A deliberately synthetic comparison input. It is NOT a Voyager 2 ephemeris.
VOYAGER_2_SCENARIO_LIGHT_TIME_SECONDS = 64_800.0


def run_christmas_experiment() -> dict:
    """Return separate, auditable offline simulations for the two probes."""
    created_at = datetime.now(timezone.utc).isoformat()
    scenarios = [
        {
            "spacecraft": "Voyager 1",
            "light_time_seconds": VOYAGER_1_REFERENCE_LIGHT_TIME_SECONDS,
            "light_time_provenance": "officially_published_reference",
            "light_time_note": (
                "24-hour one-light-day milestone dated 2026-11-18; "
                "rounded reference, not a live 2026-12-23 ephemeris."
            ),
            "light_time_source": VOYAGER_1_LIGHT_TIME_SOURCE,
        },
        {
            "spacecraft": "Voyager 2",
            "light_time_seconds": VOYAGER_2_SCENARIO_LIGHT_TIME_SECONDS,
            "light_time_provenance": "scenario_assumption",
            "light_time_note": (
                "Synthetic 18-hour comparison input only; not measured, "
                "not derived from Horizons, and not a current spacecraft value."
            ),
            "light_time_source": None,
        },
    ]

    results = []
    for scenario in scenarios:
        profile = LinkProfile(
            spacecraft=scenario["spacecraft"],
            one_way_light_time_seconds=scenario["light_time_seconds"],
            bitrate_bps=NASA_REALTIME_SCIENCE_RATE_BPS,
            max_payload_bytes=128,
        )
        simulation = simulate_transmission(PAYLOAD, profile)
        results.append({
            **scenario,
            "bitrate_bps": NASA_REALTIME_SCIENCE_RATE_BPS,
            "bitrate_provenance": "officially_published_reference",
            "bitrate_note": (
                "NASA-published real-time science-data rate; used here as "
                "a reference scenario, not proof of a currently available "
                "uplink rate or a guaranteed mode for this payload."
            ),
            "bitrate_source": NASA_RATE_SOURCE,
            "simulation": simulation,
        })

    return {
        "experiment_id": "CHRISTMAS_MESSAGE_2026",
        "created_at_utc": created_at,
        "status": "SIMULATED_ONLY_NOT_TRANSMITTED",
        "payload_text": MESSAGE,
        "payload_encoding": "UTF-8",
        "payload_bytes": len(PAYLOAD),
        "payload_sha256": PAYLOAD_SHA256,
        "packet_payload_limit_bytes": 128,
        "spacecraft_runs": results,
        "safety_boundary": (
            "No RF transmission, DSN connection, NASA/JPL access, "
            "spacecraft command, or claim of receipt occurred."
        ),
        "global_limitations": [
            "The 160 bit/s value is a published science-data reference, not an authorized uplink rate.",
            "Voyager 1 light time is a dated rounded reference, not a live ephemeris.",
            "Voyager 2 light time is a synthetic scenario assumption.",
            "No modulation, coding, contact scheduling, antenna pointing, noise, or flight software is modeled.",
            "Serialization and propagation values are idealized lower-bound estimates.",
        ],
    }


def report_json() -> str:
    return json.dumps(run_christmas_experiment(), indent=2, sort_keys=True)


if __name__ == "__main__":
    print(report_json())
