"""Offline regression checks for the development input audit (#1047, #1048)."""

from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

from adhoc import control_crosscheck_2026_12_22 as audit

REPORT = Path(__file__).resolve().parents[1] / "ref/research/data/control_crosscheck_2026-12-22.json"
DIGEST = "3b00a17e28abae71d7e5448db8b74f9179e244ef1f6d5793a91dd473cef09994"


class TestCrossCheck(unittest.TestCase):
    def test_all_rows_against_ledger(self):
        raw = REPORT.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), DIGEST)
        result = json.loads(raw)
        self.assertEqual(result["ledger_sha256"], audit.PIN)
        self.assertEqual(result["summary"], audit.summarize(result["controls"]))
        self.assertEqual(len(result["controls"]), 22)
        for record, (old, files) in zip(result["controls"], audit.inputs(None), strict=True):
            with self.subTest(control=old["pdb_id"]):
                for key in ("pdb_id", "enrollment_d_min_angstrom", "mtz_identity"):
                    self.assertEqual(record[key], old[key])
                for role in ("cif", "model", "mtz"):
                    self.assertEqual(record["input_sha256"][role], files[role]["observed_sha256"])
                for key in ("profile_selected", "flag_roles_assigned", "execution_ready"):
                    self.assertIs(record[key], False)
                atom = record["atoms"]
                self.assertEqual(atom["all_heavy"]["rows"], sum(
                    atom[k]["rows"] for k in ("primary", "secondary", "unresolved")))
                self.assertEqual(atom["unresolved"], audit.membership(atom["unresolved_keys"]))
                self.assertEqual(atom["stage3_projection"] == "refused", bool(atom["stage3_refusal"]))
                self.assertEqual(atom["entities"]["water"]["all"]["rows"],
                                 old["coordinate_records"]["populations"]["water_heavy"]["rows"])
                for scope in ("all", "primary"):
                    self.assertEqual(sum(v[scope]["rows"] for v in atom["entities"].values()),
                                     atom["all_heavy" if scope == "all" else scope]["rows"])
                obs = record["reflections"]
                self.assertLessEqual(obs["max_relative_d_error"], 1e-6)
                self.assertEqual(obs["rows"], sum(part["rows"] for part in obs["by_code"]))
                for part, raw in zip(obs["by_code"], old["reflections"], strict=True):
                    self.assertEqual(part["raw_code"], raw["raw_code"])
                    self.assertEqual(part["rows"], raw["buckets"]["positive_f"]["rows"])
                    self.assertEqual(part["compatible_with_u01_counts_if_free"],
                                     audit.count_compatible(part["rows"], obs["rows"]))

    def test_boundary_disagreements_are_not_pooled_away(self):
        result = json.loads(REPORT.read_bytes())
        groups = result["summary"]["groups"]
        self.assertEqual(groups["water_boundary_discrepancy"], ["5XS6", "5R32"])
        self.assertEqual(groups["unresolved"], ["6Q01", "3ZOJ"])
        self.assertEqual(groups["primary_differs"], ["9YGW"])
        self.assertEqual(len(groups["stage3_complete_primary"]), 16)
        self.assertEqual(len(groups["neither_code_meets_u01_counts"]), 8)
        model = next(c for c in result["controls"] if c["pdb_id"] == "9YGW")
        atoms = model["atoms"]
        self.assertEqual(len(atoms["pdb_only_primary"]), 9)
        self.assertEqual(len(atoms["cif_only_primary"]), 9)
        self.assertEqual({tuple(a["key"][1:5]) for a in atoms["alternate_choices"]},
                         {("A", 90, "", "GLU")})
        self.assertEqual({a["pdb_occupancy"] for a in atoms["alternate_choices"]}, {0.5})
        self.assertEqual({a["cif_occupancy"] for a in atoms["alternate_choices"]}, {0.496, 0.504})

    def test_u01_inclusive_fraction_and_minimum_counts(self):
        for count, expected in [(89, False), (90, True), (210, True), (211, False)]:
            self.assertEqual(audit.count_compatible(count, 2000), expected)
        self.assertFalse(audit.count_compatible(49, 1049))
        self.assertFalse(audit.count_compatible(50, 1049))
        self.assertTrue(audit.count_compatible(50, 1050))

    def test_angle_dependent_spacing(self):
        hkl = np.array([[1, 0, 0], [-1, 1, 0], [0, 0, 2]])
        values = audit.spacings(hkl, [10, 10, 12, 90, 90, 120])
        np.testing.assert_allclose(values, [5 * np.sqrt(3), 5 * np.sqrt(3), 6])
        with self.assertRaises(ValueError):
            audit.spacings(np.zeros((1, 3)), [10, 10, 10, 90, 90, 90])
        with self.assertRaises(ValueError):
            audit.raw_table(b"not an MTZ")

    def test_reflection_selection_order_and_same_count_swap(self):
        import gemmi

        table = gemmi.Mtz(with_base=True)
        table.spacegroup = gemmi.find_spacegroup_by_name("P 1")
        table.set_cell_for_all(gemmi.UnitCell(10, 10, 10, 90, 90, 90))
        dataset = table.add_dataset("fixture")
        for label, kind in (("R-free-flags", "I"), ("FOBS", "F"), ("SIGFOBS", "Q")):
            table.add_column(label, kind, dataset_id=dataset.id)
        rows = np.array([[1, 0, 0, 0, 2, 1], [2, 0, 0, 1, 4, 1],
                         [0, 3, 0, 1, 6, 1], [0, 0, 4, 0, 8, 0],
                         [0, 0, 5, 1, np.nan, 1]], dtype=np.float32)
        parent = {"reflections": audit.ledger.groups(rows[:, :3], rows[:, 4], rows[:, 5], rows[:, 3])}

        def calculate(values):
            table.set_data(np.ascontiguousarray(values))
            return audit.range_evidence(table.write_to_bytes(), parent)

        original = calculate(rows)
        self.assertEqual(original["rows"], 3)
        self.assertEqual(original["limiting_hkl"], [0, 3, 0])
        self.assertAlmostEqual(original["minimum_spacing_angstrom"], 10 / 3)
        reversed_rows = calculate(rows[::-1])
        self.assertNotEqual(original["source_order_sha256"], reversed_rows["source_order_sha256"])
        swapped = rows.copy()
        swapped[0, 3], swapped[1, 3] = 1, 0
        with self.assertRaisesRegex(ValueError, "membership"):
            calculate(swapped)

    def test_conformer_precision_and_ambiguity(self):
        pos = (1, "A", 90, "", "GLU", "C")
        a, b, c = [pos + (alt,) for alt in "ABC"]
        self.assertEqual(audit.select({a: (0.496,), b: (0.504,)}), ({b}, set(), 0))
        self.assertEqual(audit.select({b: (0.5,), a: (0.5,)}), ({a}, set(), 1))
        self.assertEqual(audit.select({a: (0.2,), b: (0.4,), c: (0.4,)}), (set(), {a, b, c}, 0))
        self.assertNotEqual(audit.membership([a]), audit.membership([b]))

    def test_full_coordinate_path_and_refusal(self):
        model = (b"ATOM      1  CA AALA A   1       1.000   2.000   3.000  0.50 10.00           C  \n"
                 b"ATOM      2  CA BALA A   1       1.100   2.000   3.000  0.50 10.00           C  \nEND\n")
        cif = b"""data_TEST
_entity.id 1
_entity.type polymer
loop_
_atom_site.pdbx_PDB_model_num
_atom_site.auth_asym_id
_atom_site.auth_seq_id
_atom_site.pdbx_PDB_ins_code
_atom_site.auth_comp_id
_atom_site.auth_atom_id
_atom_site.label_alt_id
_atom_site.type_symbol
_atom_site.occupancy
_atom_site.label_entity_id
1 A 1 ? ALA CA A C 0.496 1
1 A 1 ? ALA CA B C 0.504 1
"""
        parent = {"pdb_id": "TEST", "model_sha256": sha256(model).hexdigest(),
                  "coordinate_records": audit.ledger.atoms(model)}
        result = audit.atom_evidence(model, cif, parent)
        self.assertEqual(result["stage3_projection"], "matched")
        self.assertEqual(result["tie_a_groups"], 1)
        self.assertEqual(result["cif_tie_a_groups"], 0)
        self.assertEqual(result["pdb_only_primary"][0][-1], "A")
        self.assertEqual(result["cif_only_primary"][0][-1], "B")
        with self.assertRaises(ValueError):
            audit.atom_evidence(model, cif.replace(b"ALA CA B", b"ALA CA C"), parent)
        with self.assertRaises(ValueError):
            audit.atom_evidence(model, cif.replace(b"ALA CA B", b"ALA CA A"), parent)
        with patch("phenix_stage3_evaluators.build_heavy_atom_population_projection",
                   side_effect=ValueError("Unrelated failure")):
            with self.assertRaisesRegex(ValueError, "Unrelated failure"):
                audit.atom_evidence(model, cif, parent)


if __name__ == "__main__":
    unittest.main()
