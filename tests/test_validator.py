import unittest
from metriq_harvest.validator import compute_metriq_score, validate_submission


class TestMetriqHarvest(unittest.TestCase):
    def test_valid_gym_passes(self):
        payload = {
            "app_version": "0.6.0",
            "job_type": "WIT",
            "params": {"num_qubits": 7, "shots": 4096},
            "platform": {
                "provider": "local",
                "device": "aer_simulator",
                "device_metadata": {"num_qubits": 31, "simulator": True},
            },
            "results": {
                "expectation_value": {"value": 0.9963, "uncertainty": 0.00067}
            },
        }
        r = validate_submission(payload, [0.994, 0.995, 0.997], 0.85)
        self.assertTrue(r.passed)
        self.assertEqual(len(r.issues), 0)

    def test_missing_provenance_fails(self):
        payload = {
            "benchmark_name": "RB",
            "metric_name": "epg",
            "value": 0.004,
            "provenance": {"provider": "ionq"},
        }
        r = validate_submission(payload)
        self.assertFalse(r.passed)

    def test_drift_warning(self):
        payload = {
            "app_version": "0.6.0",
            "job_type": "CLOPS",
            "params": {"shots": 2048},
            "platform": {
                "provider": "ibm",
                "device": "ibm_fez",
                "device_metadata": {"num_qubits": 156},
            },
            "results": {"clops": {"value": 450.0, "uncertainty": 12.0}},
        }
        r = validate_submission(payload, [2400.0, 2450.0, 2390.0, 2420.0])
        self.assertTrue(any(i.code == "MH102" for i in r.issues))

    def test_score_direction(self):
        self.assertEqual(compute_metriq_score(0.9, 0.5, "higher-is-better"), 180.0)
        self.assertEqual(compute_metriq_score(0.002, 0.004, "lower-is-better"), 200.0)


if __name__ == "__main__":
    unittest.main()
