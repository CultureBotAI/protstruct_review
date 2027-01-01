"""Regression checks for the separate fixed-population candidate, #2112."""
from copy import deepcopy
import json
import math
import unittest
from unittest.mock import patch

import gemmi
import numpy as np

from adhoc import fixed_population_2026_12_25 as candidate
from adhoc import observed_reflections_2026_12_24 as audit

PINS = {
    "1SAR": "e00eecdcbb0fba793edb45ab5b442250177d6aa58b1621daf80e3aa3bbe60a6c",
    "6QX0": "63779cdde19276ea4fce0b9e91398fbe9d8fde9bbfcff79b80415d5c69d7a114",
    "9TEU": "21f24c4d79813c651debc661e18589de86d58d87930cf991a8568682c808d6d7",
    "6LE5": "ae66f92085d8ee4804a0f1042edadc6cdd9b3f7b392080ebce0831403e0d0f44"
}


def artificial():
    cell = gemmi.UnitCell(75, 75, 75, 90, 90, 90)
    rows, factors = {}, {}
    for h in range(1, 46):
        idx = (h, 0, 0)
        atomic = complex(5 + h % 3, 3 - h % 4)
        solvent = complex(3 - h % 7, h % 5 - 2)
        s = (h / 150) ** 2
        f = 1.25 * math.exp(-4*s) * abs(atomic + 0.32 * math.exp(-24*s) * solvent)
        rows[idx] = f, 1., h % 8 == 0
        factors[idx] = atomic, solvent
    return cell, rows, factors


class TestFixedCandidate(unittest.TestCase):
    def test_exact_artificial_recovery_and_holdouts(self):
        cell, rows, factors = artificial()
        held = [(1, 0, 0), (7, 0, 0)]
        # Check the solver boundary before interpreting any drift (#2206).
        # Compute the expected work arrays independently of the partition helper.
        keys = [h for h in rows if not rows[h][2] and h not in held]
        self.assertEqual(len(keys), 38)
        work = np.array([rows[h][0] for h in keys])
        spacing = np.array([cell.calculate_1_d2(h) / 4 for h in keys])
        atomic = np.array([factors[h][0] for h in keys])
        mask = np.array([factors[h][1] for h in keys])
        fit = candidate.fit

        def checked_evaluation(label, inputs, expected_work):
            fitted = []

            def observe(amplitude, s, fc, fm):
                for name, actual, expected in (
                    ("work", amplitude, expected_work), ("spacing", s, spacing),
                    ("atomic", fc, atomic), ("mask", fm, mask),
                ):
                    where = f"{label} fit input {name}"
                    self.assertEqual(actual.shape, expected.shape, where)
                    self.assertEqual(actual.dtype, expected.dtype, where)
                    self.assertEqual(actual.tobytes(), expected.tobytes(), where)
                params = fit(amplitude, s, fc, fm)
                fitted.append(params.copy())
                return params

            with patch.object(candidate, "fit", new=observe):
                result = candidate.evaluate(inputs, factors, cell, held)
            self.assertEqual(fitted, [result["parameters"]], f"{label} fit count or output")
            return result

        a = checked_evaluation("original", rows, work)
        np.testing.assert_allclose(a["parameters"], [1.25, 4., 0.32, 24.], rtol=1e-6)
        for group, size in (("work", 38), ("free", 5), ("sleep", 2)):
            self.assertEqual(a["metrics"][group]["count"], size)
            self.assertLess(a["metrics"][group]["r"], 1e-8)
        changed = {k: (f + 50 if free or k in held else f, s, free)
                   for k, (f, s, free) in rows.items()}
        b = checked_evaluation("perturbed", changed, work)
        repeat = checked_evaluation("unchanged repeat", rows, work)
        for label, result in (("unchanged repeat", repeat), ("perturbed", b)):
            for field in ("parameters", "predictions_sha256"):
                with self.subTest(evaluation=label, field=field):
                    self.assertEqual(a[field], result[field], "identical work inputs at fit entry")
            with self.subTest(evaluation=label, field="work metrics"):
                self.assertEqual(a["metrics"]["work"], result["metrics"]["work"])
        for group in ("free", "sleep"):
            self.assertGreater(b["metrics"][group]["r"], 0.5)
            self.assertEqual(b["metrics"][group]["hkl_sha256"], a["metrics"][group]["hkl_sha256"])
        changed[2, 0, 0] = (0., 1., False)
        changed_work = work.copy()
        changed_work[keys.index((2, 0, 0))] = 0.
        c = checked_evaluation("changed work", changed, changed_work)
        self.assertNotEqual(c["parameters"], a["parameters"])
        self.assertEqual(c["metrics"]["work"]["hkl_sha256"], a["metrics"]["work"]["hkl_sha256"])

    def test_bad_roles_and_denominators(self):
        cell, rows, factors = artificial()
        for invalid in [[(8, 0, 0)], [(1, 0, 0)] * 2, [(999, 0, 0)], [(True, 0, 0)]]:
            with self.assertRaises(ValueError):
                candidate.evaluate(rows, factors, cell, invalid)
        zero_free = {k: (0. if free else f, s, free) for k, (f, s, free) in rows.items()}
        with self.assertRaisesRegex(ValueError, "denominator"):
            candidate.evaluate(zero_free, factors, cell)
        with self.assertRaisesRegex(ValueError, "Degenerate"):
            candidate.evaluate(rows, {k: (0j, 1j) for k in rows}, cell)
        with self.assertRaisesRegex(ValueError, "coverage"):
            candidate.evaluate(rows, dict(reversed(list(factors.items()))), cell)

    def test_factors_and_crystal_setting(self):
        cell, rows, factors = artificial()
        source = gemmi.Mtz(with_base=True)
        source.spacegroup = gemmi.SpaceGroup("P 1")
        source.set_cell_for_all(cell)
        data = {"atoms": 42, "table": "wk1995", "mask": [1.1, 0.9, 3.0],
                "cell": list(cell.parameters), "operations": ["x,y,z"],
                "factors": [[*k, a.real, a.imag, b.real, b.imag] for k, (a, b) in factors.items()]}
        self.assertEqual(candidate.checked_factors(rows, data, source, 42), factors)
        for k, v in [("operations", ["x,y,z", "-x,-y,-z"]), ("cell", [75]*6),
                     ("atoms", 41), ("table", "other"), ("mask", [1.1, 0.9, 0.])]:
            with self.assertRaisesRegex(ValueError, "mismatch"):
                candidate.checked_factors(rows, data | {k: v}, source, 42)
        for j, v in [(0, 2), (0, 77), (3, float("nan"))]:
            changed = deepcopy(data)
            changed["factors"][0][j] = v
            with self.assertRaises(ValueError):
                candidate.checked_factors(rows, changed, source, 42)

    def test_saved_runs(self):
        self.assertEqual(set(PINS), set(candidate.PINS))
        data = audit.profiles.DATA
        for case in PINS:
            with self.subTest(case=case):
                current = data / "fixed_population_2026-12-25" / (case + ".json")
                old = data / "observed_reflections_2026-12-24" / (case + ".json")
                report = json.loads(audit.profiles.checked(current, PINS[case]))
                previous = json.loads(audit.profiles.checked(old, candidate.PINS[case]))
                self.assertEqual(report["pdb_id"], case)
                self.assertEqual(report["native_report_sha256"], candidate.PINS[case])
                self.assertEqual(report["scattering"], "wk1995")
                self.assertEqual(report["mask"], [1.1, 0.9, 3.0])
                self.assertTrue(all(math.isfinite(p) for p in report["fit_k_b_ks_bs"]))
                for flag in ("free_amplitude_challenge_passed", "scalar_crosscheck_passed"):
                    self.assertIs(report[flag], True)
                for flag in ("registered_channel", "sleep_partition", "study_authorized"):
                    self.assertIs(report[flag], False)
                model, = [n for n in previous["artifacts"] if n.startswith("model.")]
                self.assertEqual(report["artifacts"]["model-only/" + model], previous["artifacts"][model])
                self.assertEqual(report["artifacts"]["data.mtz"], previous["artifacts"]["data.mtz"])
                for part in audit.PARTS:
                    inputs = previous["populations"]["input"][part]
                    for k in ("hkl_sha256", "count"):
                        self.assertEqual(report["partitions"][part][k], inputs[k])
                    remaining = previous["populations"]["returned"][part]["count"]
                    self.assertEqual(report["native_exclusions_included"][part], inputs["count"] - remaining)
                if case == "1SAR":
                    meta, _, rows = audit.prepare(case, data)
                    result = {"metrics": report["partitions"]}
                    verified = candidate.summarize(meta["pdb_id"], rows, previous, result)
                    self.assertEqual(verified["native_exclusions_included"], {"work": 11, "free": 0})
                    previous["populations"]["extracted"]["removed_since_previous"]["work"].pop()
                    with self.assertRaisesRegex(ValueError, "replay"):
                        candidate.summarize(case, rows, previous, result)


if __name__ == "__main__":
    unittest.main()
