"""Synthetic and retained-evidence regressions for the #2154 protocol."""
import contextlib
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from adhoc import publish_solver_stability_2026_12_28 as publisher
from adhoc import solver_stability_2026_12_28 as check
import test_fixed_validation as fixtures
from test_fixed_population import artificial


PUBLISHED = check.prior.DATA / "solver_stability_2026-12-28"
PUBLIC_PINS = {
    "plan": "dce7a676a186339b22fe2dc3e176f65bf670fb25b9ad064d0f6a5174b4fa7f00",
    "1SAR": "cabc47bfbb67afac121b6ccea8ce360dd5d68c40d4af38aeea6ef3a0e27079d8",
    "6QX0": "285d26d3bf5f2a91027a8832a4a09807437662bd156f911297c2e07d609e1e56",
    "9TEU": "c45c3a409fcc12386cc3a470e8b1b19b74a05c0998b6480f946f56e05e772989",
    "6LE5": "a5b057e54da9762d3848a2e04a952a31397b808caf42b6e9885130d980edbcdd",
}
PRIVATE_PLAN_PIN = "a2136ba34bfaf0a211972c2300f2edfa8683e7dabbf6fdd0b794984115c633f1"


class PublishedReceiptTests(unittest.TestCase):
    def test_plan_and_upstream_joins(self):
        self.assertEqual({p.name for p in PUBLISHED.iterdir()}, {f"{name}.json" for name in PUBLIC_PINS})
        records = {name: json.loads(check.prior.checked(PUBLISHED / f"{name}.json", pin))
                   for name, pin in PUBLIC_PINS.items()}
        plan = records.pop("plan")
        self.assertIsNone(plan["case"])
        self.assertEqual(plan["status"], "complete")
        self.assertEqual(list(plan["cases"]), list(records))
        self.assertEqual(plan["attempts"], check.schedule())
        sources = plan["context"]["sha256"]
        check.prior.checked(check.PLAN, sources[check.PLAN.relative_to(check.ROOT).as_posix()])
        self.assertEqual(sources["scripts/adhoc/solver_stability_2026_12_28.py"],
                         "d400ede0edc1254844339b5775f650532168e76a87bbe40fd5c456ff27cd1c44")
        for case, record in records.items():
            with self.subTest(case=case):
                self.assertEqual((record["case"], record["status"], record["plan_sha256"]),
                                 (case, "complete", PRIVATE_PLAN_PIN))
                self.assertEqual(record["context"], plan["context"])
                inputs = record["inputs"]
                self.assertEqual(plan["cases"][case], {"status": "checked", "inputs": inputs})
                self.assertEqual(inputs["validation_sha256"], check.RECEIPTS[case])
                data = check.prior.DATA
                old = json.loads(check.prior.checked(data / "fixed_validation_2026-12-27" / f"{case}.json",
                                                     inputs["validation_sha256"]))
                self.assertEqual(old["case"], case)
                for key in inputs.keys() - {"validation_sha256"}:
                    self.assertEqual(inputs[key], old[key], key)
                for directory, pin in (("fixed_population_2026-12-25", inputs["candidate_sha256"]),
                                       ("observed_reflections_2026-12-24", inputs["native_report_sha256"])):
                    upstream = json.loads(check.prior.checked(data / directory / f"{case}.json", pin))
                    self.assertEqual(upstream["pdb_id"], case)

    def test_reported_consensus_and_repeats(self):
        # Full-precision values underlying the December 28 results table.
        summaries = {
            "1SAR": (16, 0.1435022190606103, 1.2677018159091542e-08),
            "6QX0": (20, 0.039495832998759896, 2.3883758479629077e-08),
            "9TEU": (20, 0.041668085958540546, 1.0737243064344206e-08),
            "6LE5": (20, 0.09321201611060846, 1.8071959324830077e-07),
        }
        for case, expected in summaries.items():
            with self.subTest(case=case):
                record = json.loads((PUBLISHED / f"{case}.json").read_bytes())
                rows, summary = record["attempts"], record["consensus"]
                for row, slot in zip(rows, check.schedule(), strict=True):
                    self.assertEqual({key: row[key] for key in slot}, {**slot, "status": "ok"})
                    self.assertIs(row["solver_success"], True)
                    self.assertEqual(row["objective"], row["work_sse"] / record["work_norm"] / record["work_norm"])
                best = min(row["objective"] for row in rows)
                near = [i for i, r in enumerate(rows) if r["objective"] <= best + (1e-10 + 1e-7 * best)]
                self.assertEqual((summary["near_best_attempts"], summary["best_objective"]), (near, best))
                self.assertEqual((len(near), best, summary["max_prediction_distance"]), expected)
                self.assertEqual(summary["reasons"], [])
                for first, second in zip(rows[:10], rows[10:], strict=True):
                    self.assertEqual(first["prediction_sha256"], second["prediction_sha256"])
                    self.assertEqual(first["objective"], second["objective"])
                    self.assertEqual((second["repeat_objective_delta"], second["repeat_prediction_distance"]), (0, 0))


class PublicationTests(unittest.TestCase):
    def setUp(self):
        scratch = check.ROOT / ".temp"
        scratch.mkdir(exist_ok=True)
        self.source = Path(self.enterContext(tempfile.TemporaryDirectory(dir=scratch)))
        self.output = self.source / "portable"
        self.records = {name: json.loads((PUBLISHED / f"{name}.json").read_bytes()) for name in PUBLIC_PINS}
        for record in self.records.values():
            record["context"]["executable"] = "/srv/study checkout/.venv/bin/python"
        for case in publisher.CASES:
            (self.source / case).mkdir()

    def write_private_receipts(self):
        plan = self.source / "plan.json"
        check.prior.write_json(plan, self.records["plan"])
        pin = sha256(plan.read_bytes()).hexdigest()
        for case in publisher.CASES:
            record = {**self.records[case], "plan_sha256": pin}
            check.prior.write_json(self.source / case / "report.json", record)
        return pin

    def test_five_byte_preserving_exports(self):
        pin = self.write_private_receipts()
        with contextlib.redirect_stdout(io.StringIO()) as stdout:
            publisher.publish(self.source, self.output)
        self.assertEqual({p.name for p in self.output.iterdir()}, {f"{name}.json" for name in PUBLIC_PINS})
        hashes = []
        for name in PUBLIC_PINS:
            private = self.source / ("plan.json" if name == "plan" else f"{name}/report.json")
            hashes.append(f"{sha256(private.read_bytes()).hexdigest()} {name}.json")
            published = (PUBLISHED / f"{name}.json").read_bytes()
            self.assertEqual((self.output / f"{name}.json").read_bytes(),
                             published.replace(PRIVATE_PLAN_PIN.encode(), pin.encode()))
        self.assertEqual(stdout.getvalue().splitlines(), hashes)

    def test_reject_invalid_identity_or_environment_before_export(self):
        plan, last = self.records["plan"], self.records["6LE5"]
        cases = plan["cases"]
        for target, changes, error in (
            (plan, {"case": "1SAR"}, "null case"),
            (plan, {"cases": {c: cases[c] for c in cases if c != "1SAR"}}, "checked cases"),
            (cases["1SAR"], {"status": "not_run"}, "checked cases"),
            (last, {"case": "1SAR"}, "case or plan mismatch"),
            (last, {"inputs": self.records["1SAR"]["inputs"]}, "case or plan mismatch"),
            (plan["context"]["launch"], {"PATH": "/home/runner/bin:/usr/bin:/bin"}, "launch environment"),
            (plan["context"]["threads"], {"OMP_NUM_THREADS": "2"}, "launch environment"),
            (plan["context"], {"executable": "checkout/.venv/bin/python"}, "interpreter"),
            (last["context"]["launch"], {"PATH": "/home/runner/bin"}, "inconsistent receipt"),
            (last, {"note": "loaded from /srv/study checkout/model"}, "local path"),
            (last, {"note": "loaded from /home/runner/model"}, "local path"),
        ):
            with self.subTest(changes=changes), patch.dict(target, changes):
                self.write_private_receipts()
                with self.assertRaisesRegex(ValueError, error):
                    publisher.publish(self.source, self.output)
                self.assertFalse(self.output.exists())

    def test_ambiguous_raw_case_identity(self):
        self.write_private_receipts()
        case = self.source / "6LE5/report.json"
        case.write_bytes(case.read_bytes().replace(b'"case": "6LE5"', b'"case": "1SAR", "case": "6LE5"'))
        with self.assertRaisesRegex(ValueError, "duplicate receipt field"):
            publisher.publish(self.source, self.output)
        self.assertFalse(self.output.exists())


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

    def test_context_through_symlinked_checkout(self):
        expected = check.context()["sha256"]
        alias = self.fixture.root / "checkout"
        alias.symlink_to(check.ROOT, target_is_directory=True)
        for module in (check, check.prior, check.prior.candidate, check.prior.audit, check.prior.audit.profiles):
            source = alias / Path(module.__file__).resolve().relative_to(check.ROOT)
            self.enterContext(patch.object(module, "__file__", str(source)))
        self.assertEqual(check.context()["sha256"], expected)

    def test_pinned_bundle_and_result_free_plan(self):
        # Keep the entire failing attempt and consensus diff in CI (#2209).
        self.maxDiff = None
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
        def run_with_inputs(root):
            # Observe the real Work object before either solver starts (#2208).
            build = check.Work
            captured = []

            def observe(inputs):
                work = build(inputs)
                arrays = (work.y, *work.factors)
                captured.append((list(inputs.work), [(a.dtype, a.shape, a.tobytes()) for a in arrays]))
                return work

            with patch.object(check, "Work", new=observe):
                self.assertEqual(self.invoke("--run", "1SAR", root=root), 0)
            (keys, values), = captured
            self.assertEqual(keys, work_keys)
            return values

        original_work = run_with_inputs("run")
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
        changed_work = run_with_inputs("free")
        for name, before, after in zip(("amplitudes", "spacings", "atomic", "mask"),
                                       original_work, changed_work, strict=True):
            self.assertEqual(before, after, f"work input changed: {name}")
        changed = json.loads((f.root / "free/1SAR/report.json").read_bytes())
        self.assertNotEqual(changed["inputs"]["artifacts"]["data.mtz"], identity["artifacts"]["data.mtz"])
        self.assertEqual(len(report["attempts"]), len(check.schedule()))
        self.assertEqual(len(changed["attempts"]), len(report["attempts"]))
        for index, (before, after) in enumerate(zip(report["attempts"], changed["attempts"], strict=True)):
            with self.subTest(attempt=index, solver=before["solver"]):
                self.assertEqual(before, after)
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
