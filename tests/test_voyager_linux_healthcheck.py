import runpy
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "deploy" / "voyager-linux" / "healthcheck.py"

class HealthcheckTests(unittest.TestCase):
    def test_report_is_offline_and_ground_only(self):
        module = runpy.run_path(str(MODULE))
        report = module["report"]()
        self.assertFalse(report["network_required"])
        self.assertFalse(report["flight_software"])
        self.assertTrue(report["package_present"])
        self.assertTrue(report["python"])

if __name__ == "__main__":
    unittest.main()
