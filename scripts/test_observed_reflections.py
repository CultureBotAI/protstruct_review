"""Offline replay and rejection checks for the #1047/#1048 development observations."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

import gemmi

from adhoc import observed_reflections_2026_12_24 as audit

DATA = audit.profiles.DATA
REPORT = DATA / "observed_reflections_2026-12-24"
PINS = {
    "1SAR": "22d8ee1d0b3233e9067df5b436cfda7ecf844bb1f67d192fb9740bf871edac14",
    "6QX0": "68e69120926696f5c70757d06a6de79dbf47294571b1af3260f8332cc18eac19",
    "9TEU": "dc15a11816eac457f4716f6cec5031ef81e582a0ff6edf395d239aa9116d70f3",
    "6LE5": "85bd4ee2f5f59c8fddf6c3f2947793ed23412c496cc4d3a994571d78d774829a"
}
EXPECTED = {
    # eligible work and free, lost on extraction, lost work and free at first fit
    "1SAR": (6505, 723, 11, 0, 0),
    "6QX0": (23094, 1206, 0, 13, 0),
    "9TEU": (75787, 3828, 0, 5, 0),
    "6LE5": (54709, 2802, 0, 106, 1),
}


def read(case):
    return json.loads(audit.profiles.checked(REPORT / (case + ".json"), PINS[case]))


def fixture():
    rows = {(0, 0, 1): (2., 1., False), (0, 0, 2): (0., 1., False),
            (0, 0, 3): (4., 1., True), (0, 0, 4): (3., 1., True)}
    values = [[*k, *r] for k, r in rows.items()]
    trace = {"arguments": ["model"], "source_sha256": audit.MODULES["mmtbx/model_vs_data.py"],
             "second_block": False, "scattering": "wk1995", "free_value": 1,
             "stages": {stage: deepcopy(values) for stage in audit.STAGES}}
    return rows, trace, gemmi.UnitCell(10, 10, 10, 90, 90, 90)


class TestObservedReflections(unittest.TestCase):
    def test_four_reports(self):
        self.assertEqual(set(EXPECTED), set(PINS))
        self.assertEqual({p.name for p in REPORT.iterdir()}, {c + ".json" for c in PINS})
        for case, (work, free, zeros, out_w, out_f) in EXPECTED.items():
            with self.subTest(case=case):
                row = read(case)
                name = row["profile"]
                path = DATA / "native_profiles_2026-12-23" / name
                profile = json.loads(audit.profiles.checked(path, audit.INPUTS[name]))
                self.assertEqual(row["pdb_id"], case)
                self.assertEqual(profile["pdb_id"], case)
                self.assertEqual(row["profile_sha256"], audit.INPUTS[name])
                self.assertEqual(row["tier"], profile["tier"])
                self.assertEqual(row["routing_angstrom"], profile["d_min_angstrom"])
                self.assertEqual(row["free_value"], 0 if case == "9TEU" else 1)
                self.assertEqual(row["phenix"], audit.toolchain.PHENIX_VERSION)
                self.assertEqual(row["model_vs_data_sha256"], audit.MODULES["mmtbx/model_vs_data.py"])
                self.assertIs(row["comparison_authorized"], False)
                model = "model.pdb" if case in ("9TEU", "1SAR") else "model.cif"
                for field in (model, "data.mtz"):
                    self.assertEqual(row["artifacts"][field], profile["artifacts"][field])
                self.assertEqual(len(row["artifacts"]), 8)
                for info in row["artifacts"].values():
                    self.assertGreater(info["bytes"], 0)
                    self.assertRegex(info["sha256"], "^[a-f0-9]{64}$")
                labels = row["labels"]
                self.assertEqual(profile["command_arguments"],
                                 audit.profiles.dry_args(model[-3:], labels, row["free_value"]))
                self.assertEqual(row["phenix_args"], audit.native_args(model, labels))
                pop = row["populations"]
                self.assertEqual(row["gemmi_args"], audit.gemmi_args(model, pop["input"]["minimum_angstrom"]))
                self.assertIn("--scale-to=work.mtz:F:SIGF", row["gemmi_args"])
                self.assertIs(pop["preserves_input_partitions"], False)
                self.assertIs(pop["second_block"], False)
                self.assertEqual(pop["input"]["work"]["zero_f"], zeros)
                self.assertEqual(pop["input"]["free"]["zero_f"], 0)
                self.assertEqual(pop["input"]["work"]["count"], work)
                self.assertEqual(pop["input"]["free"]["count"], free)
                prev = pop["input"]
                if case in ("6LE5", "6QX0"):
                    source = DATA / "tier_controls_2026-12-23" / (case + ".json")
                    projection = json.loads(audit.profiles.checked(source, audit.profiles.PINS[case]))["projection"]
                    self.assertEqual(prev["free"]["hkl_sha256"], projection["free_hkls_sha256"])
                for stage, losses in zip(audit.STAGES, [(zeros, 0), (out_w, out_f), (0, 0)], strict=True):
                    current = pop[stage]
                    self.assertEqual(current["tier"], row["tier"])
                    self.assertEqual(current["minimum_angstrom"], pop["input"]["minimum_angstrom"])
                    self.assertEqual(current["rows"], current["work"]["count"] + current["free"]["count"])
                    self.assertGreater(current["scale_from_previous"], 0)
                    for part, count in zip(audit.PARTS, losses, strict=True):
                        dropped = current["removed_since_previous"][part]
                        self.assertEqual(len(dropped), count)
                        self.assertEqual(len(set(map(audit.key, dropped))), count)
                        self.assertEqual(prev[part]["count"] - current[part]["count"], count)
                        self.assertEqual(prev[part]["hkl_sha256"] == current[part]["hkl_sha256"], not count)
                    prev = current
                coverage = row["gemmi_coverage"]
                self.assertIs(coverage["covers_input"], True)
                self.assertEqual(coverage["missing"], {"work": [], "free": []})
                self.assertEqual(coverage["calculated"] - coverage["outside_eligible"], work + free)
                self.assertEqual(coverage["log_points"], work - zeros)
                self.assertEqual(coverage["positive_work_amplitudes"], work - zeros)
        self.assertEqual(read("6LE5")["populations"]["first"]["removed_since_previous"]["free"],
                         [[-3, 11, 5]])

    def test_1sar_from_pinned_mtz(self):
        meta, files, rows = audit.prepare("1SAR", Path("."))
        record = read("1SAR")
        self.assertEqual({k: record[k] for k in meta}, meta)
        trace_path = DATA / "phenix_reporting_pilot_2026_12_09/reflection-row-trace.json"
        trace = json.loads(audit.profiles.checked(
            trace_path, "a82b913c150ac30b8b0fd6b4e13f5b9e682a4af590a5a5584348a3ba43007603"))
        zeros = sorted(list(k) for k, (f, _, free) in rows.items() if f == 0 and not free)
        self.assertEqual(zeros, sorted(trace["eligible_zero_amplitude_hkls"]))
        pop = record["populations"]
        self.assertEqual(pop["extracted"]["removed_since_previous"]["work"], zeros)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "data.mtz"
            path.write_bytes(files["data.mtz"])
            mtz = gemmi.read_mtz_file(str(path))
            self.assertEqual(audit.population(rows, mtz.cell), pop["input"])
            projected = Path(d) / "work.mtz"
            self.assertEqual(audit.scale_projection(mtz, rows, projected), record["work_projection_sha256"])
            work = gemmi.read_mtz_file(str(projected))
            free = next(k for k, r in rows.items() if r[2])
            work.array[0, :3] = free
            with self.assertRaisesRegex(ValueError, "Scale input"):
                audit.check_projection(mtz, rows, work)
            for stage in audit.STAGES:
                rows = {k: r for k, r in rows.items() if r[0] != 0}
                expected = audit.population(rows, mtz.cell)
                for part in audit.PARTS:
                    self.assertEqual(expected[part], pop[stage][part])
                if stage == "extracted":
                    self.assertEqual(expected["observations_sha256"], pop[stage]["observations_sha256"])

    def test_reject_index_and_measurement_drift(self):
        rows, trace, cell = fixture()
        records = trace["stages"]["first"]
        for field, value in [(0, 5), (1, 0.0), (3, 3.), (4, 0.), (4, float("nan")), (5, 0), (5, True)]:
            altered = deepcopy(records)
            altered[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit.check_stage(altered, rows, allow_scale=True)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            audit.check_stage([records[0], *records[:-1]], rows)
        for field, value in [("scattering", "other"), ("free_value", True), ("free_value", 0),
                             ("source_sha256", "0" * 64), ("arguments", [])]:
            with self.assertRaises(ValueError):
                audit.compare(rows, trace | {field: value}, cell, ["model"], 1)

    def test_common_scale_and_second_block(self):
        rows, trace, cell = fixture()
        stages = trace["stages"]
        hkls = list(rows)
        audit.require_input_domain(rows, stages, hkls)
        for name in ("first", "returned"):
            for row in stages[name]:
                row[3] *= 2
                row[4] *= 2
        result = audit.compare(rows, trace, cell, ["model"], 1)
        self.assertEqual(result["first"]["scale_from_previous"], 2)
        self.assertIs(result["preserves_input_partitions"], True)
        stages["returned"].pop()
        with self.assertRaisesRegex(ValueError, "second block"):
            audit.compare(rows, trace, cell, ["model"], 1)
        trace["second_block"] = True
        result = audit.compare(rows, trace, cell, ["model"], 1)
        self.assertEqual(result["returned"]["removed_since_previous"]["free"], [[0, 0, 4]])
        with self.assertRaisesRegex(ValueError, "work/free"):
            audit.require_input_domain(rows, stages, hkls)
        log = "  flag value: 1\n  Number of Miller indices: 4\n  Number of F-obs outliers: 0\n  Number of F-obs outliers: 1\n"
        audit.check_log(log, result, 1)
        for wrong in ("", log + log, log.replace("outliers: 1", "outliers: 0")):
            with self.assertRaises(ValueError):
                audit.check_log(wrong, result, 1)

    def test_calculated_coverage(self):
        rows, trace, _ = fixture()
        hkls = list(rows)
        bad = hkls[:-1] + [(1, 1, 1)]
        result = audit.fc_coverage(rows, bad, [1.] * 4)
        self.assertEqual(result["missing"]["free"], [[0, 0, 4]])
        self.assertIs(result["covers_input"], False)
        with self.assertRaises(ValueError):
            audit.require_input_domain(rows, trace["stages"], bad)
        with self.assertRaises(ValueError):
            audit.fc_coverage(rows, hkls + hkls, [1.] * 8)
        with self.assertRaises(ValueError):
            audit.fc_coverage(rows, hkls, [1., 2., 3., float("nan")])
        for text in ("", "Calculating scale factors using 3 points..."):
            with self.assertRaisesRegex(ValueError, "scale count"):
                audit.scaling_points(rows, text)


if __name__ == "__main__":
    unittest.main()
