"""Offline guards for #1047/#1048 control receipts, 2026-12-19.

Check pinned input joins, raw group semantics and claims without the local cache.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest

from adhoc import development_control_readouts_2026_12_19 as audit

try:
    import numpy as np
except ImportError:
    np = None


class ControlRecords(unittest.TestCase):
    def setUp(self):
        self.src = audit.sources()
        self.inputs = self.src["inventory"]["controls"]

    def test_all_inputs_and_partitions(self):
        raw = audit.checked(audit.OUT / "readouts.json",
                            "d9a0c2924c4e01d754a478e2bed0dd9d58ff108371f4d8e44e9295bf546abd15")
        result = json.loads(raw)
        self.assertEqual(result["readiness"], self.src["inventory"]["readiness"])
        self.assertFalse(result["readiness"]["execution_authorized"])
        self.assertEqual(result["counts"], {"enrollment_exact": 7, "round6_post_migration": 3,
                                            "round7_post_write": 1, "round8_post_write": 11})
        self.assertEqual(len(self.inputs), 22)
        records = result["controls"]
        self.assertEqual(len({r["pdb_id"] for r in records}), 22)
        for row, record in zip(self.inputs, records, strict=True):
            with self.subTest(case=row["pdb_id"]):
                for key, value in audit.identify(row, self.src).items():
                    self.assertEqual(record[key], value)
                self.assertIsNone(record["free_value"])
                self.assertIsNone(record["work_free_sleep_partition"])
                self.assertIsNone(record["shared_restraint_binding"])
                self.assertFalse(record["execution_ready"])
                self.assertEqual(record["evaluator_results"], [])
                groups = record["raw_groups"]
                self.assertEqual([g["raw_code"] for g in groups], [0, 1])
                self.assertEqual(sum(g["rows"] for g in groups), record["raw_rows"])
                self.assertEqual(record["unique_hkls"], record["raw_rows"])
                for g in groups:
                    self.assertRegex(g["hkl_multiset_sha256"], "^[0-9a-f]{64}$")
                    self.assertLessEqual(g["finite_f_and_sigma"], g["rows"])
                selected = record["selected_columns"]
                self.assertEqual([(c["label"], c["type"]) for c in selected],
                                 [("FOBS", "F"), ("SIGFOBS", "Q"), ("R-free-flags", "I")])
                self.assertEqual(len({c["dataset_id"] for c in selected}), 1)
        self.assertEqual(sum(r["raw_rows"] for r in records), 4594166)
        self.assertEqual(sum(g["finite_f_and_sigma"] for r in records for g in r["raw_groups"]), 4123572)

    def test_wrong_subject_role_or_selection(self):
        for mutation in ("model", "mtz", "labels", "duplicate"):
            row = copy.deepcopy(self.inputs[0])
            if mutation == "labels":
                row["recorded_array_selection"]["free_flag"] += "-1"
            elif mutation == "duplicate":
                row["files"].append(row["files"][0])
            else:
                other = {f["role"]: f for f in self.inputs[1]["files"]}
                item = next(f for f in row["files"] if f["role"] == mutation)
                item["observed_sha256"] = other[mutation]["observed_sha256"]
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                audit.identify(row, self.src)

    def test_disconnected_pre_write_or_duplicate_event(self):
        for case in ("8R5K", "7R2H", "duplicate"):
            src = copy.deepcopy(self.src)
            if case == "8R5K":
                src["remediation"]["h4_8r5k_authorized_write"]["pre_write_store_hash"] = "0" * 64
            else:
                events = src["patch"]["i2_authorized_writes"]["events"]
                _, event = audit.unique(events, "7R2H")
                if case == "duplicate":
                    events.append(event)
                else:
                    event["pre_write_hash"] = "0" * 64
            _, row = audit.unique(self.inputs, "8R5K" if case == "8R5K" else "7R2H")
            with self.subTest(case=case), self.assertRaises(ValueError):
                audit.identify(row, src)

    def test_cache_bytes_must_match_even_under_expected_name(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root).resolve() / "4m7g.mtz"
            path.write_bytes(b"replaced")
            with self.assertRaisesRegex(ValueError, "Unverified input"):
                audit.checked(path, self.inputs[0]["files"][1]["observed_sha256"])


@unittest.skipIf(np is None, "NumPy required for synthetic column tests")
class RawGroups(unittest.TestCase):
    selection = {"obs": ["FOBS", "SIGFOBS"], "free_flag": "R-free-flags"}

    def setUp(self):
        labels = ("H", "K", "L", "FOBS", "SIGFOBS", "R-free-flags")
        self.table = SimpleNamespace(
            columns=[SimpleNamespace(label=label, type=kind, dataset_id=1)
                     for label, kind in zip(labels, "HHHFQI", strict=True)],
            array=np.array([[1, 0, 0, 0, 1, 0], [-1, 2, 3, np.nan, 1, 0],
                            [1, 0, 0, 1, 1, 1], [0, 1, 1, 1, 1, np.nan]], dtype=float),
        )

    def test_membership_preserves_negative_indices_duplicates_missing_flags_and_zero_f(self):
        result = audit.populations(self.table, self.selection)
        self.assertEqual((result["unique_hkls"], result["raw_rows"]), (3, 4))
        first, other, missing = result["raw_groups"]
        self.assertEqual([first["raw_code"], other["raw_code"], missing["raw_code"]], [0, 1, None])
        self.assertEqual((first["rows"], first["finite_f_and_sigma"], first["zero_f"]), (2, 1, 1))
        expected = hashlib.sha256(struct.pack("<6i", -1, 2, 3, 1, 0, 0)).hexdigest()
        self.assertEqual(first["hkl_multiset_sha256"], expected)
        self.table.array = self.table.array[::-1]
        self.assertEqual(audit.populations(self.table, self.selection), result)
        self.table.array[-1, 0] = 2
        changed = audit.populations(self.table, self.selection)["raw_groups"][0]
        self.assertEqual(changed["rows"], first["rows"])
        self.assertNotEqual(changed["hkl_multiset_sha256"], expected)

    def test_ambiguous_labels_and_wrong_types(self):
        self.table.columns.append(self.table.columns[-1])
        with self.assertRaises(ValueError):
            audit.populations(self.table, self.selection)
        self.table.columns.pop()
        self.table.columns[-1].type = "F"
        with self.assertRaises(ValueError):
            audit.populations(self.table, self.selection)

    def test_noninteger_indices_or_flags(self):
        for col in (0, 5):
            table = copy.deepcopy(self.table)
            table.array[0, col] = 1.5
            with self.assertRaises(ValueError):
                audit.populations(table, self.selection)


if __name__ == "__main__":
    unittest.main()
