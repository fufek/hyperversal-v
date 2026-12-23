import hashlib
import unittest

from hv5.voyager.christmas_message import (
    MESSAGE,
    PAYLOAD,
    PAYLOAD_SHA256,
    run_christmas_experiment,
)


class ChristmasMessageExperimentTests(unittest.TestCase):
    def test_payload_digest_and_utf8_round_trip(self):
        self.assertEqual(PAYLOAD.decode("utf-8"), MESSAGE)
        self.assertEqual(hashlib.sha256(PAYLOAD).hexdigest(), PAYLOAD_SHA256)

    def test_two_separate_simulations_are_complete(self):
        result = run_christmas_experiment()
        self.assertEqual(result["experiment_id"], "CHRISTMAS_MESSAGE_2026")
        self.assertEqual(result["status"], "SIMULATED_ONLY_NOT_TRANSMITTED")
        self.assertEqual(len(result["spacecraft_runs"]), 2)
        for run in result["spacecraft_runs"]:
            simulation = run["simulation"]
            self.assertEqual(simulation["payload_sha256"], PAYLOAD_SHA256)
            self.assertEqual(simulation["spacecraft"], run["spacecraft"])
            self.assertTrue(simulation["packet_count"] >= 1)
            self.assertGreater(simulation["earliest_last_bit_arrival_seconds"], 0)

    def test_voyager_2_light_time_is_explicitly_synthetic(self):
        result = run_christmas_experiment()
        voyager_2 = next(
            run for run in result["spacecraft_runs"]
            if run["spacecraft"] == "Voyager 2"
        )
        self.assertEqual(
            voyager_2["light_time_provenance"], "scenario_assumption"
        )
        self.assertIn("not measured", voyager_2["light_time_note"])

    def test_no_transmission_is_claimed(self):
        result = run_christmas_experiment()
        self.assertIn("No RF transmission", result["safety_boundary"])


if __name__ == "__main__":
    unittest.main()
