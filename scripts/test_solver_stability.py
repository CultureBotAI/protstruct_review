"""Synthetic regressions for the result-free #2154 protocol."""
import contextlib
import io
import json
import os
import sys
import unittest
from unittest.mock import patch

import numpy as np

from adhoc import solver_stability_2026_12_28 as check
import test_fixed_validation as fixtures
from test_fixed_population import artificial


def synthetic():
    cell, rows, factors = artificial()
    work = {h: f for h, (f, _, free) in rows.items() if not free}
    return check.prior.Inputs(None, cell, work, factors, [1.25, 4., 0.32, 24.])


class StabilityTests(unittest.TestCase):
    def test_known_work_solution_and_profile(self):
        inputs = synthetic()
        work = check.Work(inputs)
        k, unit = work.profile(inputs.original[1:])
        self.assertAlmostEqual(k, 1.25, places=12)
        np.testing.assert_allclose(k * unit, work.y, rtol=1e-14)
        np.testing.assert_array_equal(work.y, list(inputs.work.values()))
        np.testing.assert_array_equal(work.factors[1], [inputs.factors[h][0] for h in inputs.work])
        self.assertLess(work.objective((inputs.original[1:] - check.LOW) / (check.HIGH - check.LOW)), 1e-24)
        with patch.object(work, "predict", return_value=unit / 1000):
            self.assertEqual(work.profile(inputs.original[1:])[0], work.scale_cap)
        with patch.object(work, "predict", return_value=unit * 0):
            with self.assertRaisesRegex(ValueError, "Degenerate"):
                work.profile(inputs.original[1:])
        # Poison all free factors. Every solver must still reproduce the work-only curve.
        for h in inputs.factors.keys() - inputs.work.keys():
            inputs.factors[h] = (np.nan, np.nan)
        report = {"attempts": check.schedule()}
        check.run_fits(inputs, report, lambda: None)
        self.assertEqual(report["consensus"]["reasons"], [])
        self.assertLess(report["consensus"]["best_objective"], 1e-18)
        for row in report["attempts"]:
            np.testing.assert_allclose(row["fit_k_b_ks_bs"], inputs.original, rtol=1e-4, atol=1e-6)
            self.assertEqual(len(row["prediction_sha256"]), 64)
        seeds = {v[:2] for v in check.prior.VARIANTS.values()}
        self.assertTrue(seeds <= set(check.STARTS))
        self.assertEqual(len(set(check.STARTS)), 5)
        self.assertEqual(len(report["attempts"]), 20)

    def test_zero_mask_leaves_solvent_parameters_unidentified(self):
        inputs = synthetic()
        inputs.factors = {h: (atomic, 0j) for h, (atomic, _) in inputs.factors.items()}
        inputs.work = {h: 1.25 * np.exp(-inputs.cell.calculate_1_d2(h)) * abs(inputs.factors[h][0])
                       for h in inputs.work}
        report = {"attempts": check.schedule()}
        check.run_fits(inputs, report, lambda: None)
        self.assertFalse(report["consensus"]["reasons"])
        self.assertEqual(report["consensus"]["near_best_attempts"], list(range(20)))
        bs = [r["fit_k_b_ks_bs"][3] for r in report["attempts"]]
        self.assertGreater(max(bs) - min(bs), 10)

    def test_consensus_keeps_ties_and_checks_every_repeat_and_start(self):
        rows = check.schedule()
        predictions = []
        for i, row in enumerate(rows):
            # A flat parameter direction changes the endpoint without changing predictions.
            high = row["start_ks_bs"] == [0.6, 100.]
            row.update(status="ok", objective=0.3 if high else 0.2, fit_k_b_ks_bs=[1., 0., 0., i])
            predictions.append(np.array([0.5 if high else 1.]))

        def decide():
            return check.consensus(rows, predictions, 1., 0.2)

        self.assertEqual(decide()["reasons"], [])
        self.assertEqual(len(decide()["near_best_attempts"]), 16)
        # The extremes are within tolerance of attempt 0 individually, but not of each other.
        for i in (1, 11):
            predictions[i] += 0.9e-4
        for i in (3, 13):
            predictions[i] -= 0.9e-4
        self.assertIn("near-best work predictions disagree", decide()["reasons"])
        predictions[12] += 1e-5  # above-best repeat still matters
        self.assertIn("repeat 2/12", decide()["reasons"])
        for row in rows:
            if row["solver"] == "profile_lbfgsb" and row["start_ks_bs"] != [0.3, 40.]:
                row["objective"] = 0.21
        self.assertTrue(any("two near-best starts" in s for s in decide()["reasons"]))
        self.assertIn("best objective worse than the archived candidate",
                      check.consensus(rows, predictions, 1., 0.19)["reasons"])
        rows[0]["status"] = "failed"
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            decide()

    def test_nonconvergence_and_interrupt_preserve_slots(self):
        inputs = synthetic()
        report = {"attempts": check.schedule()}
        real = check.least_squares

        def exhausted(*args, **kwargs):
            result = real(*args, **kwargs)
            result.success, result.status, result.message = False, 0, "exhausted"
            return result

        with patch.object(check, "least_squares", exhausted), self.assertRaisesRegex(ValueError, "Incomplete"):
            check.run_fits(inputs, report, lambda: None)
        for row in report["attempts"]:
            self.assertIn("prediction_sha256", row)
            if row["solver"] == "joint_trf":
                self.assertEqual((row["status"], row["message"]), ("failed", "exhausted"))
            else:
                self.assertEqual(row["status"], "ok")
        report = {"attempts": check.schedule()}
        with patch.object(check, "fit", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            check.run_fits(inputs, report, lambda: None)
        self.assertEqual([r["status"] for r in report["attempts"]], ["failed"] + ["not_run"] * 19)


@unittest.skipUnless(sys.version_info[:2] == (3, 12), "Archived preflight requires Python 3.12")
class ReplayTests(unittest.TestCase):
    def setUp(self):
        fixture = self.fixture = fixtures.TestBundle()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.enterContext(patch.dict(os.environ, dict.fromkeys(check.THREADS, "1")))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def invoke(self, *mode, root="run"):
        return check.main([*mode, "--bundles", str(self.fixture.root), "--output", str(self.fixture.root / root)])

    def test_pinned_bundle_and_result_free_plan(self):
        f = self.fixture
        retained = f.root / "1SAR-c2"
        f.bundle.rename(retained)
        f.bundle = retained
        work_keys = f.bundle_fixture()
        env = check.context()
        # The prior fixture owns the synthetic MTZ and both upstream receipts.
        expected = {"versions": env["versions"], "candidate_sha256": check.prior.PINS["1SAR"],
                    "native_report_sha256": check.prior.candidate.PINS["1SAR"],
                    "driver_sha256": env["sha256"]["scripts/adhoc/fixed_validation_2026_12_26.py"],
                    "solver_module_sha256": env["sha256"]["scripts/adhoc/fixed_population_2026_12_25.py"]}
        check.prior.preflight("1SAR", f.root / "1SAR-c2", expected)
        old = f.data / "fixed_validation_2026-12-27/1SAR.json"
        old.parent.mkdir()
        check.prior.write_json(old, expected)
        pin = check.sha256(old.read_bytes()).hexdigest()
        self.enterContext(patch.dict(check.RECEIPTS, {"1SAR": pin}, clear=True))
        with patch.object(check, "run_fits", side_effect=AssertionError), \
                patch.object(check.prior.candidate, "predict", side_effect=AssertionError), \
                patch.object(check.prior, "mask_factors", side_effect=AssertionError):
            self.assertEqual(self.invoke("--plan"), 0)
        plan_path = f.root / "run/plan.json"
        original = plan_path.read_bytes()
        identity = json.loads(original)["cases"]["1SAR"]["inputs"]
        self.assertEqual(identity["work_order_sha256"], check.prior.audit.fingerprint(work_keys))
        self.assertNotIn("fit_k_b_ks_bs", original.decode())
        self.assertEqual(self.invoke("--plan"), 1)
        self.assertEqual(original, plan_path.read_bytes())
        self.assertEqual(self.invoke("--run", "1SAR"), 0)
        report_path = f.root / "run/1SAR/report.json"
        report = json.loads(report_path.read_bytes())
        self.assertEqual(report["inputs"], identity)
        self.assertEqual(report["consensus"]["reasons"], [])
        self.assertEqual(self.invoke("--run", "1SAR"), 1)
        self.assertEqual(report, json.loads(report_path.read_bytes()))
        # Corrupt one saved factor file after planning. No attempt may start.
        self.assertEqual(self.invoke("--plan", root="drift"), 0)
        path = f.root / "1SAR-c2/model-only/factors.json"
        path.write_bytes(path.read_bytes() + b" ")
        self.assertEqual(self.invoke("--run", "1SAR", root="drift"), 1)
        failed = json.loads((f.root / "drift/1SAR/report.json").read_bytes())
        self.assertEqual({r["status"] for r in failed["attempts"]}, {"not_run"})
        self.assertIn("Unexpected source bytes", failed["error"])
        # Rebuild both synthetic upstream receipts with different free amplitudes.
        # The new MTZ pin changes, while the complete work-fit evidence reproduces.
        f.bundle_fixture(free_change=123.)
        expected["candidate_sha256"] = check.prior.PINS["1SAR"]
        expected["native_report_sha256"] = check.prior.candidate.PINS["1SAR"]
        check.prior.preflight("1SAR", f.bundle, expected)
        check.prior.write_json(old, expected)
        check.RECEIPTS["1SAR"] = check.sha256(old.read_bytes()).hexdigest()
        self.assertEqual(self.invoke("--plan", root="free"), 0)
        self.assertEqual(self.invoke("--run", "1SAR", root="free"), 0)
        changed = json.loads((f.root / "free/1SAR/report.json").read_bytes())
        self.assertNotEqual(changed["inputs"]["artifacts"]["data.mtz"], identity["artifacts"]["data.mtz"])
        self.assertEqual(changed["attempts"], report["attempts"])
        self.assertEqual(changed["consensus"], report["consensus"])

    def test_case_order_and_launch_context(self):
        cases = []

        def preflight(case, bundles, versions):
            cases.append(case)
            return {"case": case}, synthetic()

        with patch.object(check, "preflight", preflight):
            self.assertEqual(self.invoke("--plan"), 0)
            self.assertEqual(cases, ["1SAR", "6QX0", "9TEU", "6LE5"])
            self.assertEqual(self.invoke("--run", "9TEU"), 1)
            with patch.dict(os.environ, {"PYTHONHASHSEED": "987"}):
                self.assertEqual(self.invoke("--run", "1SAR"), 1)
            self.assertEqual(self.invoke("--run", "6QX0"), 1)
            self.assertEqual(len(cases), 4)
            self.assertEqual(self.invoke("--plan", root="ordered"), 0)
            for case in check.RECEIPTS:
                self.assertEqual(self.invoke("--run", case, root="ordered"), 0)


if __name__ == "__main__":
    unittest.main()
