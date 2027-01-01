"""Synthetic controls for the 26 December 2026 independent validation driver."""
import contextlib
import io
import json
import math
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import gemmi
import numpy as np

from adhoc import fixed_validation_2026_12_26 as check
from adhoc.fixed_fixture_diagnostics_2026_12_31 import checkpoint, redact
from test_fixed_population import artificial


def structure(group="P 1"):
    st = gemmi.read_pdb_string(
        "ATOM      1  CA  ALA A   1       1.500   2.250   3.000  0.50  0.00           C\nEND\n")
    st.cell = gemmi.UnitCell(12, 15, 18, 90, 90, 90)
    st.spacegroup_hm = group
    return st


def crystal(st):
    mtz = gemmi.Mtz(with_base=True)
    mtz.spacegroup = st.find_spacegroup()
    mtz.set_cell_for_all(st.cell)
    return mtz


class TestIndependentFactors(unittest.TestCase):
    def test_pins_name_the_committed_plan_and_dossier(self):
        plan = check.DATA.parent / "fixed_validation_plan_2026-12-26.md"
        check.checked(plan, check.PLAN_SHA256)
        self.assertEqual(set(check.PINS), set(check.candidate.PINS))
        for case, pin in check.PINS.items():
            receipt = check.checked(check.DATA / "fixed_population_2026-12-25" / f"{case}.json", pin)
            self.assertEqual(json.loads(receipt)["native_report_sha256"], check.candidate.PINS[case])

    def test_direct_complex_sum_uses_crystal_images_and_occupancy(self):
        # P 1 21 1 mates are (x,y,z) and (-x,y+1/2,-z).
        st = structure("P 1 21 1")
        check.check_crystal(st, crystal(st), 1)
        self.assertEqual(len(st.cell.images), 1)
        keys = [(1, 1, 2), (0, 1, 0)]
        carbon = gemmi.Element("C").it92
        h = keys[0]
        x, y, z = 1.5/12, 2.25/15, 3/18
        phases = [x+y+2*z, -x+y+0.5-2*z]
        expect = 0.5 * carbon.calculate_sf(st.cell.calculate_1_d2(h)/4) * sum(
            np.exp(2j * np.pi * p) for p in phases)
        values = check.atomic_factors(st, keys)
        np.testing.assert_allclose(values, [expect, 0j], atol=2e-6)
        self.assertGreater(abs(expect.imag), 0.1)
        self.assertGreater(check.relative_difference(values, np.conj(values)), 0.1)
        self.assertAlmostEqual(check.relative_difference(values, np.array(values)*2), 0.5)
        wrong = crystal(st)
        wrong.spacegroup = gemmi.SpaceGroup("P 1 2 1")  # Same rotations, different translations
        with self.assertRaisesRegex(ValueError, "symmetry"):
            check.check_crystal(st, wrong, 1)
        for cell in ((12.00001, 15, 18, 90, 90, 90), (12, 15, 18, 90, 90.00001, 90)):
            wrong = crystal(st)
            wrong.set_cell_for_all(gemmi.UnitCell(*cell))
            with self.assertRaisesRegex(ValueError, "cell parameters"):
                check.check_crystal(st, wrong, 1)
        st.add_model(st[0].clone())
        with self.assertRaisesRegex(ValueError, "Model count"):
            check.check_crystal(st, crystal(st), 1)

    def test_mask_transform_matches_positive_phase_volume_integral(self):
        st = structure("P 1 21 1")
        st.cell = gemmi.UnitCell(12, 15, 18, 90, 110, 90)
        keys = [(-1, 2, 1), (1, -2, -1), (0, 1, 0)]
        for spacing in (0.6, 0.4):
            values, meta = check.mask_factors(st, keys, spacing)
            # Independent discrete sum on the prescribed Gemmi mask includes
            # the voxel volume, signed HKL phase and screw-axis extinction.
            grid = gemmi.FloatGrid()
            grid.spacegroup = st.find_spacegroup()
            grid.set_unit_cell(st.cell)
            grid.set_size_from_spacing(spacing, gemmi.GridSizeRounding.Up)
            masker = gemmi.SolventMasker(gemmi.AtomicRadiiSet.Cctbx)
            masker.rprobe, masker.rshrink, masker.island_min_volume = 1.1, 0.9, 0.
            masker.put_mask_on_float_grid(grid, st[0])
            u, v, w = np.indices(grid.shape) / np.array(grid.shape)[:, None, None, None]
            expected = [np.sum(grid.array * np.exp(2j*np.pi*(h*u + k*v + l*w)))
                        * st.cell.volume / grid.point_count for h, k, l in keys]
            self.assertEqual(meta["shape"], grid.shape)
            self.assertEqual(grid.nv % 2, 0)
            # True interplane spacings in this oblique cell.
            reciprocal = st.cell.reciprocal().parameters[:3]
            np.testing.assert_allclose(meta["plane_spacing_angstrom"], 1/(np.array(reciprocal)*grid.shape))
            self.assertLessEqual(max(meta["plane_spacing_angstrom"]), spacing + 1e-12)
            np.testing.assert_allclose(values, expected, atol=2e-4)
            self.assertGreater(abs(expected[0].imag), 0.1)
            self.assertAlmostEqual(abs(expected[2]), 0., places=8)
        for h in (grid.nu, -grid.nu, grid.nu//2, -grid.nu//2):
            with self.assertRaisesRegex(ValueError, "unaliased"):
                check.grid_factors(grid, [(h, 0, 0)])

    def test_spacings_ties_floor_ranks_and_cutoff(self):
        cell = gemmi.UnitCell(192, 192, 192, 90, 90, 90)
        pairs = [(h, 0, 0) for h in range(1, 108)] + [(0, 1, 0)]
        selected = check.sample_work(cell, reversed(pairs))
        long = [(0, 1, 0)] + pairs[:64]
        short = pairs[64:-1]
        for group, ordered in (("short", short), ("long", long)):
            self.assertEqual(selected[group], [ordered[i*(len(ordered)-1)//31] for i in range(32)])
        cutoff = check.mask_cutoff(cell, {pairs[63]: (1j, 1j), pairs[64]: (1j, 0j)})
        self.assertEqual(cutoff["long"], {"count": 1, "nonzero": 1})
        self.assertIs(cutoff["all_short_zero"], True)
        self.assertIs(check.mask_cutoff(cell, {pairs[64]: (1j, 1e-15j)})["all_short_zero"], False)
        oblique = gemmi.UnitCell(12, 12, 12, 90, 90, 60)
        self.assertEqual(check.sample_work(oblique, [(4, 0, 0)]), {"long": [], "short": [(4, 0, 0)]})
        self.assertIsNone(check.relative_difference([], []))
        self.assertIsNone(check.relative_difference([1j], [0j]))
        with self.assertRaises(ValueError):
            check.relative_difference([np.nan], [1j])

    def test_constrained_fit_changes_synthetic_boundary_predictions(self):
        cell, rows, factors = artificial()
        # Data generated below the allowable bound force the optimum to its
        # edge. The reproduction target is the prior solver's constrained fit.
        for h, (fc, fm) in factors.items():
            s = cell.calculate_1_d2(h)/4
            f = 1.25 * math.exp(-4*s) * abs(fc + 0.32*math.exp(5*s)*fm)
            rows[h] = (f, 1., rows[h][2])
        original = check.candidate.evaluate(rows, factors, cell)["parameters"]
        work = {h: f for h, (f, _, free) in rows.items() if not free}
        inputs = check.Inputs(None, cell, work, factors, original)
        report = {"fits": {k: {} for k in check.VARIANTS}}
        check.fit_work(inputs, report, {}, lambda _: None)
        fits = report["fits"]
        self.assertTrue(all(f["status"] == "ok" for f in fits.values()))
        for name in ("original", "low_start", "high_start"):
            self.assertTrue(fits[name]["solvent_b_below_0_001"])
        bound = fits["positive_bound"]
        self.assertGreaterEqual(bound["fit_k_b_ks_bs"][3], 10.)
        self.assertGreater(bound["relative_work_prediction_change"],
                           max(fits[k]["relative_work_prediction_change"] for k in ("low_start", "high_start")))

    def test_empty_and_zero_norm_subsets(self):
        st = structure()
        inputs = check.Inputs(st, st.cell, {(1, 0, 0): 1.}, {(1, 0, 0): (0j, 0j)}, [])
        report = {"comparisons": {k: {} for k in check.COMPARISONS}}
        check.compare_factors(inputs, report, {}, lambda _: None)
        entries = report["comparisons"]
        self.assertEqual(entries["atomic_short"]["reason"], "empty_subset")
        self.assertEqual(entries["mask_long_0.6"]["reason"], "zero_saved_norm")
        inputs.work = {(10, 0, 0): 0.}
        inputs.factors = {(10, 0, 0): (1j, 0j)}
        with patch.object(check, "mask_factors", side_effect=AssertionError):
            check.compare_factors(inputs, report, {}, lambda _: None)


@unittest.skipUnless(sys.version_info[:2] == (3, 12), "The fixed procedure requires Python 3.12")
class TestBundle(unittest.TestCase):
    def setUp(self):
        scratch = Path(__file__).resolve().parents[1] / ".temp"
        scratch.mkdir(exist_ok=True)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=scratch)))
        self.data = self.root / "published"
        self.bundle = self.root / "synthetic-c2"
        (self.bundle / "model-only").mkdir(parents=True)
        self.native = self.data / "observed_reflections_2026-12-24" / "1SAR.json"
        self.published = self.data / "fixed_population_2026-12-25" / "1SAR.json"
        for path in (self.native, self.published):
            path.parent.mkdir(parents=True)
        self.enterContext(patch.object(check, "DATA", self.data))
        self.enterContext(patch.dict(check.PINS))
        self.enterContext(patch.dict(check.candidate.PINS))

    def bundle_fixture(self, free_change=0., cif=False):
        st = structure()
        st.cell = gemmi.UnitCell(75, 12, 12, 90, 90, 90)
        model = "model-only/model." + ("cif" if cif else "pdb")
        (self.bundle / model).write_text(st.make_mmcif_document().as_string() if cif else st.make_pdb_string())
        _, rows, factors = artificial()
        mtz = crystal(st)
        ds = mtz.add_dataset("synthetic")
        labels = ["F", "SIGF", "Free"]
        for label, kind in zip(labels, "FQI", strict=True):
            mtz.add_column(label, kind, dataset_id=ds.id)
        # Apply the saved mask cutoff before generating the observations. Keep
        # one zero work amplitude with zero factors. Use the scalar formula
        # independently of the driver's vectorized forward model.
        for h, (_, sigma, free) in rows.items():
            fc, fm = factors[h]
            if st.cell.calculate_d(h) < 3.:
                fm = 0j
            if h == (3, 0, 0):
                fc = fm = 0j
            factors[h] = (fc, fm)
            s = st.cell.calculate_1_d2(h) / 4
            f = 1.25 * math.exp(-4*s) * abs(fc + 0.32 * math.exp(-24*s) * fm)
            rows[h] = (f, sigma, free)
        # Reverse MTZ order and use free code zero.
        ordered = dict(reversed(list(rows.items())))
        table = [[*h, (f+free_change if free else f), sigma, int(not free)]
                 for h, (f, sigma, free) in ordered.items()]
        mtz.set_data(np.array(table, dtype=np.float32))
        mtz.update_reso()
        mtz_bytes = mtz.write_to_bytes()
        (self.bundle / "data.mtz").write_bytes(mtz_bytes)
        indices = "model-only/indices.json"
        saved = "model-only/factors.json"
        check.write_json(self.bundle / indices, list(ordered))
        factor_rows = []
        for h in ordered:
            fc, fm = factors[h]
            factor_rows.append([*h, fc.real, fc.imag, fm.real, fm.imag])
        check.write_json(self.bundle / saved, {"factors": factor_rows, "mask": [1.1, 0.9, 3.],
                         "atoms": 1, "cell": st.cell.parameters, "table": "wk1995", "operations": ["x,y,z"]})
        source_rows = check.audit.input_rows(mtz_bytes, labels, 0)
        result = check.candidate.evaluate(source_rows, {h: factors[h] for h in ordered}, st.cell)
        parts = {k: {n: v[n] for n in ("count", "hkl_sha256")} for k, v in result["metrics"].items()}
        artifacts = {n: check.audit.profiles.digest(self.bundle / n) for n in (model, indices, saved, "data.mtz")}
        check.write_json(self.native, {"pdb_id": "1SAR", "labels": labels, "free_value": 0,
                         "artifacts": {Path(k).name: artifacts[k] for k in (model, "data.mtz")},
                         "populations": {"input": parts}})
        pin = check.candidate.PINS["1SAR"] = check.audit.profiles.digest(self.native)["sha256"]
        self.receipt = {"pdb_id": "1SAR", "model_atoms": 1, "partitions": parts, "artifacts": artifacts,
                        "gemmi": check.gemmi.__version__, "numpy": np.__version__, "scipy": check.scipy.__version__,
                        "native_report_sha256": pin, "fit_k_b_ks_bs": result["parameters"]}
        self.publish()
        return [h for h in ordered if not rows[h][2]]

    def publish(self):
        check.write_json(self.published, self.receipt)
        (self.bundle / "candidate.json").write_bytes(self.published.read_bytes())
        check.PINS["1SAR"] = check.audit.profiles.digest(self.published)["sha256"]

    def invoke(self, output=None, expected=0, failure_stage=None):
        opts = ["--case", "1SAR", "--bundle", str(self.bundle)]
        if output:
            opts += ["--output", str(self.root / output)]
        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()) as stdout, contextlib.redirect_stderr(stderr):
            code = check.main(opts)
        self.assertNotIn(str(self.root), stdout.getvalue())
        report, info = checkpoint(self.root / output) if output else (None, {})
        if (code != expected or info.get("unreadable") or
                (failure_stage is not None and info.get("stage") != failure_stage)):
            msg = (f"{output}: exit={code} expected={expected} stage={info.get('stage')} "
                   f"expected_stage={failure_stage} failure={info.get('failure')} "
                   f"target={getattr(self, 'receipt', {}).get('fit_k_b_ks_bs')} "
                   f"original={info.get('original')} unreadable={info.get('unreadable')} "
                   f"stderr={stderr.getvalue().strip()}")
            self.fail(redact(msg, str(self.root)))
        return report

    def assert_work_objective(self, objective, start, s, fc, fm, amplitude):
        # Verify the inputs and subtraction exactly, using the prediction from
        # this call. A second forward evaluation can differ in the last bits.
        forward = check.candidate.predict
        expected = [np.copy(x) for x in (start, s, fc, fm)]
        work = amplitude.copy()
        predictions = []

        def capture(params, spacing, atomic, mask):
            for got, target in zip((params, spacing, atomic, mask), expected, strict=True):
                np.testing.assert_array_equal(got, target)
            values = forward(params, spacing, atomic, mask)
            predictions.append(values.copy())
            return values

        with patch.object(check.candidate, "predict", new=capture):
            residual = objective(start)
        self.assertEqual(len(predictions), 1)
        np.testing.assert_array_equal(residual, predictions[0] - work)

    def test_objective_check_rejects_incorrect_inputs_and_one_step_drift(self):
        start = [1., 0., 0.3, 40.]
        s = np.array([.05, .02])
        fc, fm = np.array([2j, 3j]), np.array([1j, -1j])
        work = np.array([0., 1.])

        def shifted(p):
            residual = check.candidate.predict(p, s, fc, fm) - work
            return np.nextafter(residual, np.inf)

        def wrong_mask(p):
            return check.candidate.predict(p, s, fc, -fm) - work

        for invalid in (shifted, wrong_mask):
            with self.assertRaisesRegex(AssertionError, "Arrays are not equal"):
                self.assert_work_objective(invalid, start, s, fc, fm, work)

    def test_default_only_preflights_and_fresh_outputs_are_deterministic(self):
        # Compare the data seen by the real fits before interpreting any
        # receipt drift. Record strides and alignment offsets, never addresses.
        fit = check.candidate.fit
        snapshots, layouts = [], []

        def observe(*arrays):
            snapshots.append([(a.dtype, a.shape, a.tobytes()) for a in arrays])
            layouts.append([(a.strides, a.ctypes.data % 64) for a in arrays])
            return fit(*arrays)

        def fit_context():
            same = snapshots[0] == snapshots[1] if len(snapshots) == 2 else "unavailable"
            return (f"same_fit_inputs={same} NumPy {np.__version__}, SciPy {check.scipy.__version__}, "
                    f"receipt and replay (strides, address modulo 64) {layouts}")

        with patch.object(check.candidate, "fit", new=observe):
            work = self.bundle_fixture(cif=True)
        self.assertEqual(len(snapshots), 1)
        # A directory in place of the private score file makes any read fail.
        (self.bundle / "private.json").mkdir()
        with patch.object(check, "atomic_factors", side_effect=AssertionError), \
                patch.object(check, "mask_factors", side_effect=AssertionError), \
                patch.object(check.candidate, "fit", side_effect=AssertionError), \
                patch.object(check, "least_squares", side_effect=AssertionError):
            self.invoke()
        with patch.object(check.candidate, "fit", wraps=observe) as original, \
                patch.object(check, "least_squares", wraps=check.least_squares) as alternates:
            try:
                report = self.invoke("first")
            except AssertionError as exc:
                self.fail(f"{exc} {fit_context()}")
        original.assert_called_once()
        amplitude, s, fc, fm = original.call_args.args
        context = fit_context()
        self.assertEqual(snapshots[0], snapshots[1], context)
        cell, _, factors = artificial()
        self.assertIn((3, 0, 0), work)
        self.assertEqual(amplitude[work.index((3, 0, 0))], 0.)
        factors[(3, 0, 0)] = (0j, 0j)
        expected = check.candidate.predict([1.25, 4., 0.32, 24.], s, fc, fm)
        np.testing.assert_array_equal(amplitude, expected.astype(np.float32))
        np.testing.assert_array_equal(s, [cell.calculate_1_d2(h)/4 for h in work])
        np.testing.assert_array_equal(fc, [factors[h][0] for h in work])
        np.testing.assert_array_equal(fm, [factors[h][1] if cell.calculate_d(h) >= 3. else 0j for h in work])
        starts = [(0.1, 5., 0.), (0.6, 100., 0.), (0.3, 40., 10.)]
        for call, (ks, bs, lower) in zip(alternates.call_args_list, starts, strict=True):
            objective, start = call.args
            self.assertEqual(start, [np.linalg.norm(amplitude)/np.linalg.norm(fc), 0., ks, bs])
            self.assertEqual(call.kwargs, {"bounds": ([0., -100., 0., lower], np.inf),
                                           "max_nfev": 200, "x_scale": "jac"})
            self.assert_work_objective(objective, start, s, fc, fm, amplitude)
        self.assertEqual(report, self.invoke("repeat"))
        self.assertEqual(report, self.invoke("first", expected=1))
        self.assertEqual(report["work_order_sha256"], check.audit.fingerprint(work))
        self.assertTrue(report["saved_mask_cutoff"]["all_short_zero"])
        self.assertEqual(report["fits"]["original"]["fit_k_b_ks_bs"], self.receipt["fit_k_b_ks_bs"], context)
        self.assertTrue(all(v["status"] == "ok" for v in report["fits"].values()))
        self.assertTrue(all(v["status"] == "ok" for v in report["comparisons"].values()))
        for text in (str(self.root), "sampled_factors", '"work_sum_squares"', '"r"', "private.json"):
            self.assertNotIn(text, json.dumps(report))
        self.bundle_fixture(free_change=100., cif=True)
        altered = self.invoke("free_changed")
        self.assertNotEqual(report["artifacts"]["data.mtz"], altered["artifacts"]["data.mtz"])
        for k in ("fits", "comparisons", "partitions", "work_order_sha256", "saved_mask_cutoff"):
            self.assertEqual(report[k], altered[k])

    def test_unexpected_baseline_failure_identifies_the_fit(self):
        self.bundle_fixture()
        self.receipt["fit_k_b_ks_bs"][0] += 1.
        self.publish()
        for output, expected, stage in (("unexpected", 0, None), ("wrong-stage", 1, "low_start")):
            with self.assertRaises(AssertionError) as caught:
                self.invoke(output, expected=expected, failure_stage=stage)
            text = str(caught.exception)
            report = json.loads((self.root / output / "report.json").read_bytes())
            fitted = report["fits"]["original"]["fit_k_b_ks_bs"]
            target = self.receipt["fit_k_b_ks_bs"]
            self.assertEqual(len(fitted), len(target))
            self.assertNotEqual(fitted, target)
            self.assertIn(f"stage=original expected_stage={stage} ", text)
            self.assertIn(f"target={target} original={fitted} ", text)
            self.assertNotIn(str(self.root), text)

        with patch.object(check, "mask_factors", side_effect=RuntimeError(str(self.root))):
            with self.assertRaisesRegex(AssertionError, "failure=<fixture>") as caught:
                self.invoke("mask_error")
        self.assertNotIn(str(self.root), str(caught.exception))

    def test_incomplete_checkpoints_preserve_available_diagnostics(self):
        self.bundle_fixture()
        with self.assertRaisesRegex(AssertionError, "stderr=Cannot create a fresh output") as caught:
            self.invoke("missing/out")
        self.assertNotIn(str(self.root), str(caught.exception))
        with patch.object(check, "main", return_value=1):
            self.assertRaisesRegex(AssertionError, "exit=1 expected=0", self.invoke)
        self.invoke("intact")
        (self.root / "intact" / "diagnostics.json").write_text("{")
        with self.assertRaisesRegex(AssertionError, "stage=finished .*JSONDecodeError") as caught:
            self.invoke("intact", expected=1)
        self.assertNotIn(str(self.root), str(caught.exception))
        # A real missing-file exception uses the quoted spelling of this path.
        self.root = self.root / 'café"\\probe'
        self.root.mkdir()
        self.bundle = self.bundle.rename(self.root / "bundle")
        (self.bundle / "candidate.json").rename(self.bundle / "moved.json")
        with self.assertRaisesRegex(AssertionError, "stderr=Preflight failed .*<fixture>") as caught:
            self.invoke()
        self.assertNotIn(str(self.root), str(caught.exception))
        self.assertNotIn(repr(str(self.root))[1:-1], str(caught.exception))

    def test_input_identity_order_and_membership_fail_before_computation(self):
        self.bundle_fixture()
        paths = [*self.receipt["artifacts"], "candidate.json"]
        for i, name in enumerate(paths):
            with self.subTest(name=name):
                path = self.bundle / name
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                report = self.invoke(f"identity-{i}", expected=1, failure_stage="preflight")
                self.assertEqual((report["status"], report["stage"]), ("failed", "preflight"))
                path.write_bytes(original)
        for name in ("indices", "factors"):
            path = self.bundle / "model-only" / (name + ".json")
            obj = json.loads(path.read_text())
            seq = obj if name == "indices" else obj["factors"]
            seq.reverse()
            check.write_json(path, obj)
            self.receipt["artifacts"]["model-only/" + path.name] = check.audit.profiles.digest(path)
            self.publish()
            self.assertEqual(self.invoke(name, expected=1, failure_stage="preflight")["stage"], "preflight")
            self.bundle_fixture()
        for part in ("work", "free"):
            self.receipt["partitions"][part]["hkl_sha256"] = "0"*64
            self.publish()
            self.assertEqual(self.invoke(part, expected=1, failure_stage="preflight")["stage"], "preflight")
            self.bundle_fixture()

    def test_baseline_and_execution_failures_preserve_completed_checks(self):
        self.bundle_fixture()
        self.receipt["fit_k_b_ks_bs"][0] += 1.
        self.publish()
        report = self.invoke("baseline", expected=1, failure_stage="original")
        self.assertEqual(report["stage"], "original")
        self.assertEqual(report["fits"]["original"]["status"], "failed")
        self.assertIs(report["fits"]["original"]["reproduces_candidate"], False)
        self.assertEqual(report["fits"]["low_start"]["status"], "not_run")
        self.assertTrue(all(v["status"] == "ok" for v in report["comparisons"].values()))
        with patch.object(check, "mask_factors", side_effect=RuntimeError(str(self.root))):
            failed = self.invoke("partial", expected=1, failure_stage="mask_long_0.6")
        self.assertEqual(failed["stage"], "mask_long_0.6")
        self.assertEqual(failed["comparisons"]["atomic_long"]["status"], "ok")
        self.assertEqual(failed["comparisons"]["mask_long_0.4"]["status"], "not_run")
        self.assertNotIn(str(self.root), json.dumps(failed))
        detail = json.loads((self.root / "partial" / "diagnostics.json").read_text())
        self.assertEqual(detail["failure"], str(self.root))
        self.assertIn("atomic_long", detail["sampled_factors"])

        self.bundle_fixture()
        exhausted = SimpleNamespace(x=np.array([1., 0., 0.1, 5.]), success=False, status=0,
                                    nfev=200, message="Evaluation limit reached")
        with patch.object(check, "least_squares", return_value=exhausted):
            failed = self.invoke("exhausted", expected=1, failure_stage="low_start")
        self.assertEqual(failed["fits"]["original"]["status"], "ok")
        self.assertEqual(failed["fits"]["low_start"]["status"], "failed")
        self.assertEqual(failed["fits"]["high_start"]["status"], "not_run")
        detail = json.loads((self.root / "exhausted" / "diagnostics.json").read_text())
        self.assertEqual(detail["work_fits"]["low_start"]["last_parameters"], exhausted.x.tolist())


if __name__ == "__main__":
    unittest.main()
