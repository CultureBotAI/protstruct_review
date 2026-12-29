"""Focused offline checks for DQ01–03 dictionary attribution and proposed U04 settings."""
from itertools import combinations
import unittest

import gemmi

from adhoc import development_profile_choices_2026_12_27 as choices
from adhoc import restraint_qualification_2026_12_27 as check


def loop(category, columns, rows):
    return ("loop_\n" + "".join(f"_{category}.{name}\n" for name in columns.split())
            + "".join(" ".join(row) + "\n" for row in rows))


def covalent_table(kind, rows):
    lines = [f"{'Bond' if kind == 'bond' else 'Bond angle'} | covalent geometry | restraints: {len(rows)}",
             "Sorted by residual:"]
    for ch, names, ideal in rows:
        for i, name in enumerate(names):
            lines.append(f'{kind if i == 0 else " "} pdb=" {name:<3} SO4 {ch}  97 "')
        lines.extend(["  ideal model delta sigma weight residual", f"  {ideal} 0 0 0.02 0 0"])
    return "\n".join(lines) + "\n\n"


class TestRestraintQualification(unittest.TestCase):
    def test_conformer_projected_monomers_and_positive_bond_proxies(self):
        raw = ("data_demo\n" + loop("chem_comp_atom", "atom_id type_symbol",
                                   [("N", "N"), ("CA", "C"), ("CB", "C"), ("H", "H")])
               + loop("chem_comp_bond", "atom_id_1 atom_id_2", [("N", "CA"), ("CA", "CB"), ("N", "H")])
               + loop("chem_comp_plane_atom", "atom_id", [("CB",), ("H",)]))
        library = {"ALA": gemmi.cif.read_string(raw).sole_block()}
        site = ("A", 1, "", "ALA")
        sites = {site: {"": {"CA"}, "A": {"N", "CB"}, "B": {"N"}}}
        warning = {"chain": "A", "conformer": "B", "peptide_residues": 1,
                   "reported_counts": {"bonds": 1, "planarities": 1}}
        ca = (*site, "CA", "")
        bonds = {(ca, (*site, atom, alt)): (1.46, 0.02) for atom, alt in [("N", "A"), ("N", "B"), ("CB", "A")]}
        sulfate = ("A", 1, "", "SO4")
        bonds[(*sulfate, "O1", ""), (*sulfate, "S", "")] = (1.48, 0.02)
        details, summary = check.missing_terms(sites, [warning], library, bonds)
        self.assertEqual([r["site"] for r in details], [[*site, "B"]])
        self.assertEqual(details[0]["terms"]["bonds"], [("CA", "CB")])
        self.assertEqual(summary["non_H_terms_with_missing_atoms"], {"A/A": {}, "A/B": warning["reported_counts"]})
        self.assertEqual(summary["unmodified_template_bonds_in_geo"], 3)
        self.assertEqual(summary["same_residue_bonds_in_geo"], 3)
        self.assertEqual(summary["additional_same_residue_bonds"], [])
        with self.assertRaisesRegex(ValueError, "Missing peptide warning context"):
            check.missing_terms(sites, [], library, bonds)
        for changed in ({"conformer": "C"}, {"conformer": ""}, {"chain": "C"}, {"conformer": "A"}):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "Unexpected peptide warning context"):
                check.missing_terms(sites, [warning, warning | changed], library, bonds)
        with self.assertRaisesRegex(ValueError, "residue population"):
            check.missing_terms(sites, [warning | {"peptide_residues": 2}], library, bonds)
        with self.assertRaisesRegex(ValueError, "non-H monomer terms"):
            check.missing_terms(sites, [warning | {"reported_counts": {"bonds": 2}}], library, bonds)
        del bonds[ca, (*site, "CB", "A")]
        with self.assertRaisesRegex(ValueError, "Missing covalent proxy"):
            check.missing_terms(sites, [warning], library, bonds)

    def test_terminal_coo_accounts_for_exact_extra_same_residue_bond(self):
        monomer = ("data_ARG\n" + loop("chem_comp_atom", "atom_id type_symbol", [("N", "N"), ("C", "C"), ("O", "O")])
                   + loop("chem_comp_bond", "atom_id_1 atom_id_2", [("C", "O")]))
        fields = "mod_id function atom_id_1 atom_id_2 new_value_dist new_value_dist_esd"
        mod = "data_mod_COO\n" + loop("chem_mod_bond", fields, [("COO", "add", "C", "OXT", "1.231", "0.020")])
        library = {"ARG": gemmi.cif.read_string(monomer).sole_block()}
        modification = gemmi.cif.read_string(mod).sole_block()
        site = ("A", 132, "", "ARG")
        sites = {site: {"": {"N", "C", "O", "OXT"}}}
        c, o, oxt = ((*site, name, "") for name in ("C", "O", "OXT"))
        backbone = {(c, o): (1.231, 0.02), (("A", 131, "", "ALA", "C", ""), (*site, "N", "")): (1.33, 0.02)}
        terminal = {(c, oxt): (1.231, 0.02)}
        _, census = check.missing_terms(sites, [], library, backbone | terminal)
        self.assertEqual(census["unmodified_template_bonds_in_geo"], 1)
        self.assertEqual(census["same_residue_bonds_in_geo"], 2)
        check.check_terminal_coo(census["additional_same_residue_bonds"], modification)
        for replacement in ({}, {(o, oxt): (1.231, 0.02)}, {(c, oxt): (1.24, 0.02)}, {(c, oxt): (1.231, 0.03)}):
            with self.subTest(replacement=replacement):
                _, census = check.missing_terms(sites, [], library, backbone | replacement)
                with self.assertRaisesRegex(ValueError, "Additional 9TEU same-residue bond"):
                    check.check_terminal_coo(census["additional_same_residue_bonds"], modification)

    def test_annotation_substitution_with_same_counts(self):
        fields = "auth_asym_id auth_seq_id PDB_ins_code auth_comp_id auth_atom_id label_alt_id"
        fields += " PDB_model_num polymer_flag occupancy_flag"
        raw = "data_test\n" + loop("pdbx_unobs_or_zero_occ_atoms", fields, ["A 126 ? LYS CG ? 1 Y 1".split()])
        site = ("A", 126, "", "LYS")
        rows = [{"site": [*site, ""], "missing": ["CG"]}]
        sites = {site: {"": check.BACKBONE_CB}}
        check.check_truncations(raw, sites, rows)
        for modified in (raw.replace("126", "127"), raw.replace(" CG ", " NZ ")):
            with self.assertRaisesRegex(ValueError, "missing atom identities"):
                check.check_truncations(modified, sites, rows)

    def test_sulfate_geometry_keys_ideals_and_sigmas(self):
        cif = "data_SO4\n"
        geo = ""
        oxygens = ["O1", "O2", "O3", "O4"]
        for kind, term, names in [("bond", "dist", [("S", o) for o in oxygens]),
                                  ("angle", "angle", [(i, "S", j) for i, j in combinations(oxygens, 2)])]:
            ids = " ".join(f"atom_id_{i+1}" for i in range(len(names[0])))
            rows = [(*atoms, str(i + 1), "0.02") for i, atoms in enumerate(names)]
            cif += loop("chem_comp_" + kind, f"{ids} value_{term} value_{term}_esd", rows)
            geo += covalent_table(kind, [(ch, atoms[::-1], i + 1) for ch in "AB" for i, atoms in enumerate(names)])
        lib = {"SO4": gemmi.cif.read_string(cif).sole_block()}
        check.sulfate(geo, lib)
        for altered in (geo.replace('SO4 B  97', 'SO4 B  98'), geo.replace('  1 0 0', '  2 0 0', 1),
                        geo.replace(' 0.02 ', ' 0.03 ', 1)):
            with self.assertRaisesRegex(ValueError, "Sulfate bond"):
                check.sulfate(altered, lib)
        with self.assertRaisesRegex(ValueError, "Incomplete covalent"):
            check.sulfate(geo.replace('restraints: 12', 'restraints: 11'), lib)

    def test_water_symmetry_and_occupancies(self):
        model = "data_water\n" + loop("atom_site", "auth_asym_id auth_seq_id auth_comp_id auth_atom_id label_alt_id occupancy",
                                     [("A", n, "HOH", "O", ".", "0.50") for n in ("395", "408")])
        geo = ('nonbonded pdb=" O   HOH A 395 "\n   pdb=" O   HOH A 408 "\n   model vdw sym.op.\n'
               '   0.391 3.040 y+1/2,-x-1/2,z+1/4')
        check.check_water(geo, geo, model)
        for changed in (geo.replace("408", "395"), geo.replace("z+1/4", "z-1/4"), geo.replace("0.391", "0.390")):
            with self.assertRaisesRegex(ValueError, "symmetry operator"):
                check.check_water(geo, changed, model)
        with self.assertRaisesRegex(ValueError, "occupancies"):
            check.check_water(geo, geo, model.replace("0.50", "1.00"))

    def test_proposed_factorial_assignments(self):
        for case, size in [("9TEU", 16), ("6QX0", 16), ("1SAR", 16), ("6LE5", 8)]:
            plan = choices.factorial(case)
            self.assertEqual(plan["status"], "unselected_alternatives_for_scientific_review")
            self.assertEqual(len(plan["proposed_factorial"]), size)
            for cell, programs in plan["proposed_factorial"].items():
                with self.subTest(case=case, cell=cell):
                    refine, prep = programs["refine"], programs["ready_set"]
                    riding = "__H_riding__" in cell
                    self.assertEqual(bool(prep), riding)
                    if riding:
                        self.assertIn("ready_set.actions.ligands = False", prep)
                        self.assertIn("ready_set.actions.hydrogens = True", prep)
                    for path, _ in choices.CIFS[case]:
                        self.assertIn(f'data_manager.restraint_files = "{path}"', refine)
                        self.assertEqual(f'ready_set.input.cif_file_name = "{path}"' in prep, riding)
                    for flag in ("optimize_xyz_weight", "optimize_adp_weight", "force_optimize_weights"):
                        self.assertIn(f"refinement.target_weights.{flag} = {cell.endswith('wt_opt')}", refine)
                    if case == "6LE5":
                        self.assertIn("refinement.main.ordered_solvent = False", refine)
                        self.assertEqual(sum(key.startswith("refinement.refine.adp.tls =") for key in refine), 8)
                    if case == "6QX0" and "level_b" in cell:
                        self.assertIn('refinement.refine.adp.individual.isotropic = "water or element Cl or element H or element D"', refine)

    def test_weight_flags_and_default_scales(self):
        entries = ["optimize_xyz_weight = True", "optimize_adp_weight = True", "force_optimize_weights = False",
                   "fix_wxc = None", "fix_wxu = None", "wxc_scale = 0.5", "wxu_scale = 1", "r_free_only = False"]
        eff = "  target_weights {\n" + "".join("    " + s + "\n" for s in reversed(entries)) + "  }\n"
        self.assertFalse(check.initial_weights(eff, "fixed")["force_optimize_weights"])
        for changed in (eff.replace("weight = True", "weight = False"), eff.replace("fix_wxu = None", "fix_wxu = 1"),
                        eff.replace("wxc_scale = 0.5", "wxc_scale = 1")):
            with self.assertRaises(ValueError):
                check.initial_weights(changed, "fixed")

    def test_water_boundary_pair(self):
        result = choices.water_pair()
        self.assertEqual(result["status"], "unselected_alternatives_for_scientific_review")
        self.assertEqual(result["arm_id"], "Arm 3b-refine-only")
        pair = result["proposed_fixed"]
        self.assertEqual(set(pair), {"isotropic", "anisotropic"})
        for mode, plan in pair.items():
            source = plan["routing_source"]
            self.assertEqual(source["derived_routing"]["refinement_input_model_sha256"], result["input_sha256"]["model"])
            self.assertEqual(source["entity_memberships"]["water"]["rows"], 398)
            self.assertEqual(source["derived_routing"][mode], 398)
            self.assertEqual(source["derived_routing"]["both"] + source["derived_routing"]["neither"], 0)
            self.assertIn(f"refinement.ordered_solvent.new_solvent = {mode}", plan["refine"])
            iso = source["derived_routing"]["adp_isotropic_selection"]
            self.assertEqual("water" in iso, mode == "isotropic")
            self.assertEqual(source["derived_routing"]["adp_anisotropic_selection"], f"not ({iso})")
            self.assertEqual(plan["ready_set"], [])


if __name__ == "__main__":
    unittest.main()
