"""Offline identity and partition checks for the control census."""

from hashlib import sha256
import json
from pathlib import Path
import unittest

import numpy as np

from adhoc import control_population_ledger_2026_12_20 as ledger

REPORT = Path(__file__).resolve().parents[1] / "ref/research/data/control_population_ledger_2026-12-20.json"


class TestControlLedger(unittest.TestCase):
    def test_pinned_control_joins_and_conservation(self):
        self.assertEqual(sha256(REPORT.read_bytes()).hexdigest(),
                         "68cb6df36d7339ed875512468c97c98f20413a3241d074e8eee1698f8a07e81b")
        report = json.loads(REPORT.read_bytes())
        self.assertEqual(report["source_sha256"], ledger.PIN)
        self.assertEqual(report["totals"], ledger.summarize(report["controls"]))
        self.assertEqual(report["totals"]["below_0.90"], 11)
        self.assertEqual(report["totals"]["models_with_altloc"], 22)
        for (base, _), row in zip(ledger.inputs(), report["controls"], strict=True):
            self.assertEqual(row["model_sha256"], base["model_sha256"])
            self.assertEqual(row["mtz_sha256"], base["observed_mtz_sha256"])
            self.assertEqual(row["pdb_id"], base["pdb_id"])
            self.assertEqual(row["mtz_identity"], "enrollment_exact" if base["matches_enrollment"]
                             else base["latest_matching_record"])
            self.assertIs(row["execution_ready"], False)
            for role in ("free_value", "assigned_partition", "restraint_binding", "profile_selection"):
                self.assertIsNone(row[role])
            record = row["coordinate_records"]
            census = record["populations"]
            self.assertEqual(sum(c["rows"] for c in census.values()), record["records"])
            self.assertEqual(sum(record["other_heavy_by_resname"].values()), census["het_other_heavy"]["rows"])
            for raw, part in zip(base["raw_groups"], row["reflections"], strict=True):
                self.assertEqual(part["raw_code"], raw["raw_code"])
                cells = part["buckets"]
                self.assertEqual(sum(g["rows"] for g in cells.values()), raw["rows"])
                self.assertEqual(raw["rows"] - cells["nonfinite_pair"]["rows"], raw["finite_f_and_sigma"])
                if cells["finite_nonpositive_sigma"]["rows"]:
                    self.assertEqual((row["pdb_id"], part["raw_code"]), ("8QXQ", 1))
        self.assertEqual(report["totals"]["finite_nonpositive_sigma"], 2)

    def test_buckets_and_membership(self):
        xyz = np.array([[i, -i, 1] for i in range(6)])
        f = np.array([1, 2, 0, -1, 1, np.nan])
        sigma = np.array([1, 1, 1, 1, 0, 1])
        flags = np.array([0, 1, 0, 1, 0, 1])
        result = ledger.groups(xyz, f, sigma, flags)
        self.assertEqual([g["rows"] for g in result[0]["buckets"].values()], [0, 1, 0, 1, 1])
        self.assertEqual([g["rows"] for g in result[1]["buckets"].values()], [1, 0, 1, 0, 1])
        self.assertEqual(result, ledger.groups(xyz[::-1], f[::-1], sigma[::-1], flags[::-1]))
        self.assertNotEqual(result, ledger.groups(xyz + 1, f, sigma, flags))
        with self.assertRaises(ValueError):
            ledger.groups(xyz, f, sigma, flags + 1)

    def test_model_records(self):
        atom = b"ATOM      1  CA AALA A   1".ljust(76) + b" C"
        water = b"HETATM    2  O   HOH A   2".ljust(76) + b" O"
        tensor = b"ANISOU" + atom[6:]
        parsed = ledger.atoms(b"\n".join([atom, tensor, water]))["populations"]
        self.assertEqual(parsed["atom_heavy"]["altloc"], 1)
        self.assertEqual(parsed["atom_heavy"]["anisou"], 1)
        self.assertEqual(parsed["water_heavy"]["rows"], 1)
        for bad in ([atom, atom], [water, tensor], [atom, tensor, tensor], [atom[:76]]):
            with self.assertRaises(ValueError):
                ledger.atoms(b"\n".join(bad))

    def test_wrong_pair_refused_before_reading_mtz(self):
        base, row = next(ledger.inputs("4M7G"))
        with self.assertRaisesRegex(ValueError, "substitution"):
            ledger.recheck(base, row, {"model": b"wrong", "mtz": b"wrong"})


if __name__ == "__main__":
    unittest.main()
