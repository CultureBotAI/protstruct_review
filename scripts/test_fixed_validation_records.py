"""Verify published #2112 development checks against the plan and candidate, 2026-12-27."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

import numpy as np

from adhoc import fixed_validation_2026_12_26 as validation

REPORTS = {
    "1SAR": "9095ff601ba665430f530d4701b0d44b150d18f5b413584fba469cd60dd72d5f",
    "6QX0": "7ee0d417368eb07a9cc1d2ea7038b26d58d2590f0f4121917f7ad1f12d7bf8e6",
    "9TEU": "1f501bd5c63d5037bd07ff5137467b7bbc5beef3d035d81b69a712a29a621b28",
    "6LE5": "73f2acf9a7cb8dd4984066f5bcab85fcd9dbeeb8c63fbc8d1aa578c6c5c78f89",
}


def digest(module):
    return sha256(Path(module.__file__).read_bytes()).hexdigest()


class TestValidationReceipts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reports = {
            case: json.loads(validation.checked(
                validation.DATA / "fixed_validation_2026-12-27" / f"{case}.json", pin))
            for case, pin in REPORTS.items()
        }

    def test_input_join_and_full_work_fit(self):
        self.assertEqual(REPORTS.keys(), validation.PINS.keys())
        validation.checked(validation.DATA.parent / "fixed_validation_plan_2026-12-26.md",
                           validation.PLAN_SHA256)
        for case, report in self.reports.items():
            with self.subTest(case=case):
                self.assertEqual((report["case"], report["status"], report["stage"]),
                                 (case, "complete", "finished"))
                self.assertEqual(report["plan_sha256"], validation.PLAN_SHA256)
                self.assertEqual(report["driver_sha256"], digest(validation))
                self.assertEqual(report["solver_module_sha256"], digest(validation.candidate))
                self.assertEqual(report["candidate_sha256"], validation.PINS[case])
                saved = json.loads(validation.checked(
                    validation.DATA / "fixed_population_2026-12-25" / f"{case}.json",
                    validation.PINS[case]))
                self.assertEqual(report["native_report_sha256"], saved["native_report_sha256"])
                self.assertEqual(report["partitions"], saved["partitions"])
                self.assertEqual(report["artifacts"], {k: v for k, v in saved["artifacts"].items()
                                                      if k != "private.json"})
                variants = report["fits"]
                self.assertEqual(set(variants), set(validation.VARIANTS))
                for name, (scale, b, bound) in validation.VARIANTS.items():
                    row = variants[name]
                    self.assertEqual(row["status"], "ok")
                    self.assertEqual(row["start_ks_bs"], [scale, b])
                    self.assertEqual(row["lower_bs"], bound)
                    self.assertGreaterEqual(row["fit_k_b_ks_bs"][3], bound)
                self.assertIs(variants["original"]["reproduces_candidate"], True)
                np.testing.assert_allclose(variants["original"]["fit_k_b_ks_bs"],
                                           saved["fit_k_b_ks_bs"], rtol=1e-6, atol=1e-6)

    def test_discrepancies_on_identical_long_spacing_keys(self):
        for case, report in self.reports.items():
            with self.subTest(case=case):
                values = report["comparisons"]
                self.assertEqual(set(values), set(validation.COMPARISONS))
                ref = values["atomic_long"]
                for key in ("atomic_long", "mask_long_0.6", "mask_long_0.4"):
                    row = values[key]
                    self.assertEqual((row["count"], row["status"]), (32, "ok"))
                    self.assertEqual(row["hkl_sha256"], ref["hkl_sha256"])
                self.assertLess(values["mask_long_0.6"]["relative_difference"], ref["relative_difference"])
                self.assertGreater(values["mask_long_0.4"]["relative_difference"], ref["relative_difference"])
                cutoff = report["saved_mask_cutoff"]
                self.assertEqual(cutoff["long"]["count"] + cutoff["short"]["count"],
                                 sum(p["count"] for p in report["partitions"].values()))
                self.assertEqual(cutoff["short"]["nonzero"], 0)
                short = values["atomic_short"]
                if case == "6LE5":
                    self.assertEqual(cutoff["short"]["count"], 0)
                    self.assertEqual((short["count"], short["status"]), (0, "unavailable"))
                    self.assertIsNone(short["relative_difference"])
                else:
                    self.assertEqual((short["count"], short["status"]), (32, "ok"))
                    self.assertIs(cutoff["all_short_zero"], True)

    def test_starting_value_counterexample(self):
        for case, report in self.reports.items():
            fits = report["fits"]
            high = fits["high_start"]
            if case != "1SAR":
                self.assertLess(high["relative_work_prediction_change"], 1e-5)
                continue
            for name in ("original", "low_start"):
                self.assertLess(fits[name]["fit_k_b_ks_bs"][3], 0.001)
            self.assertAlmostEqual(high["fit_k_b_ks_bs"][3], 16.38, places=2)
            bound = fits["positive_bound"]
            self.assertAlmostEqual(high["relative_work_prediction_change"] * 100, 10.68, places=2)
            self.assertAlmostEqual(bound["relative_work_prediction_change"] * 100, 1.69, places=2)
            self.assertAlmostEqual((high["work_sum_squares_ratio"] - 1) * 100, 6.12, places=2)
            self.assertAlmostEqual((bound["work_sum_squares_ratio"] - 1) * 100, 0.75, places=2)


if __name__ == "__main__":
    unittest.main()
