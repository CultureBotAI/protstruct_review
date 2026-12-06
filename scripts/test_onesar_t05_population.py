"""Owned hermetic population evidence and immutable archive regressions (#1006).

No scientific executable is imported or run. The archive check reads one existing
ZIP member in memory; all other materials are explicitly synthetic fixture bytes.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import unittest
import zipfile

import onesar_t05_population as population


REPO = Path(__file__).resolve().parent.parent
ARCHIVE = REPO / "data/coscientists/openscientist/cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip"


def pdb_atom(serial, name, element, *, residue=1, resname="ALA", chain="A",
             occupancy=1.0, altloc="", icode="", record="ATOM"):
    return (f"{record:<6}{serial:5d} {name:4s}{altloc:1s}{resname:3s} {chain:1s}"
            f"{residue:4d}{icode:1s}   {float(serial):8.3f}{0.0:8.3f}{0.0:8.3f}"
            f"{occupancy:6.2f}{20.0:6.2f}          {element:>2s}  \n")


def key(name, *, chain="A", residue=1, resname="ALA", altloc="", icode=""):
    return [1, chain, residue, icode, resname, name.strip(), altloc]


def label(name, *, chain="A", residue=1, resname="ALA", altloc="", icode=""):
    return f" {chain:1s}{residue:4d}{icode or ' '}{resname} {name:4s}{altloc or ' '}"


def contact(source=None, target=None, kind="bo", min_gap="-0.5", gap="-0.5"):
    return (":".join(["", "1->2", kind, source or label(" N  "),
                      target or label(" H  "), min_gap, gap,
                      "1", "2", "3", "0.5", "0.1", "N", "H",
                      "1", "2", "3", "20", "20"]) + "\n").encode()


class PopulationTests(unittest.TestCase):
    def setUp(self):
        rows = [
            pdb_atom(1, " N  ", "N"), pdb_atom(2, " H  ", "H"),
            pdb_atom(3, " SG ", "S", chain="B", residue=72, resname="CYS", occupancy=.30),
            pdb_atom(4, " O  ", "O", resname="HOH", residue=20, record="HETATM"),
            pdb_atom(5, " CA ", "C", altloc="A", occupancy=.5),
            pdb_atom(6, " CA ", "C", altloc="B", occupancy=.5),
            pdb_atom(7, " CA ", "C", icode="A"), pdb_atom(8, " D  ", "D"),
            pdb_atom(9, " ZN ", "ZN", occupancy=0, resname="ZN", record="HETATM"),
            pdb_atom(10, " C33", "C", occupancy=.33),
            pdb_atom(11, " C01", "C", occupancy=.01),
            pdb_atom(12, " O  ", "O", resname="WAT", residue=21, record="HETATM"),
        ]
        self.pdb = "".join(rows).encode()
        self.all_keys = [key(" N  "), key(" H  "),
                         key(" SG ", chain="B", residue=72, resname="CYS"),
                         key(" O  ", resname="HOH", residue=20),
                         key(" CA ", altloc="A"), key(" CA ", altloc="B"),
                         key(" CA ", icode="A"), key(" D  "),
                         key(" ZN ", resname="ZN"), key(" C33"), key(" C01"),
                         key(" O  ", resname="WAT", residue=21)]
        self.pair = sorted([key(" N  "), key(" H  ")])

    def arguments(self, producer=population.LEGACY):
        phenix = producer == population.PHENIX
        selector = "ogt1" if phenix else "ogt33"
        argv = ["probe", "-u", "-q", "-mc", "-het", "-once"]
        if phenix:
            argv.append("-NOVDWOUT")
        argv += [selector + " not water", selector, "-" if phenix else "prepared.pdb"]
        args = {
            "producer": producer, "original_pdb": self.pdb, "prepared_pdb": self.pdb,
            "contact_argv": argv, "contacts": contact(), "synthetic": True,
            "source_artifacts": {
                role: {"source_id": "owned_synthetic/" + role, "data": role.encode()}
                for role in population.ARTIFACT_ROLES
            },
            "preparation": {"argv": ["reduce", "-build", "original.pdb"],
                            "hydrogen_regime": "owned_synthetic_electron_cloud",
                            "flip_policy": "owned_synthetic_build_flips_enabled"},
        }
        if phenix:
            args["count_argv"] = ["probe", "-q", "-mc", "-het", "-dumpatominfo",
                                  selector + " not water", "-"]
            args["count_output"] = b"atoms selected: 9\n"
        return args

    def with_report(self, args):
        args = copy.deepcopy(args)
        initial = population.build_population_record(**args)
        phenix = args["producer"] == population.PHENIX
        excluded = {8, 10} if phenix else {2, 8, 9, 10}
        target = [k for i, k in enumerate(self.all_keys) if i not in excluded]
        source = [k for i, k in enumerate(self.all_keys) if i not in excluded | {3}]
        denominator = source if phenix else [k for i, k in enumerate(self.all_keys) if i != 3]
        report = {
            "schema": population.LEDGER_SCHEMA, "binding_sha256": initial["binding_sha256"],
            "origin": "owned_synthetic_fixture", "source_keys": source,
            "target_keys": target, "denominator_keys": denominator,
            "numerator_pairs": [self.pair],
        }
        args["selection_report"] = json.dumps(report).encode()
        return args

    def test_immutable_archive_and_actual_low_occupancy_atom(self):
        raw = ARCHIVE.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054")
        with zipfile.ZipFile(ARCHIVE) as archive:
            model = archive.read("data/1sar.pdb")
        self.assertEqual(hashlib.sha256(model).hexdigest(),
                         "6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4")
        atom = key("SG", chain="B", residue=72, resname="CYS")
        ogt1 = population.source_occupancy_partition(model, 1)
        ogt33 = population.source_occupancy_partition(model, 33)
        self.assertIn(atom, ogt1["passing_keys"])
        self.assertIn(atom, ogt33["excluded_keys"])
        self.assertEqual(ogt1["status"], "source_prediction_only_not_native_membership")

    def test_strict_predicates_preserve_water_hydrogens_altlocs_and_insertion_codes(self):
        pred = population.source_occupancy_partition(self.pdb, 33)
        self.assertIn(key("C01"), population.source_occupancy_partition(self.pdb, 1)["excluded_keys"])
        for selected in (key("H"), key("D"), key("CA", altloc="A"),
                         key("CA", altloc="B"), key("CA", icode="A"),
                         key("O", resname="HOH", residue=20)):
            self.assertIn(selected, pred["passing_keys"])
        record = population.build_population_record(**self.arguments())
        self.assertEqual(record["legacy_denominator_count"], 11)
        for selected in (key("C01"), key("SG", chain="B", residue=72, resname="CYS"),
                         key("O", resname="WAT", residue=21)):
            self.assertIn(selected, record["legacy_denominator_keys"])

    def test_1875_binary32_occupancy_storage_accepts_point33_for_ogt33(self):
        # Probe stores readOccupancy as float before comparing with the double
        # selector expression. Decimal0.33 therefore becomes a value above0.33;
        # this is a source arithmetic prediction, never native membership proof.
        pred = population.source_occupancy_partition(self.pdb, 33)
        self.assertIn(key("C33"), pred["passing_keys"])
        self.assertNotIn(key("C33"), pred["excluded_keys"])
        exact_half = population.source_occupancy_partition(self.pdb, 50)
        self.assertIn(key("CA", altloc="A"), exact_half["excluded_keys"])
        self.assertIn(key("CA", altloc="B"), exact_half["excluded_keys"])
        args = self.with_report(self.arguments())
        report = json.loads(args["selection_report"])
        report["source_keys"].append(key("C33"))
        report["target_keys"].append(key("C33"))
        args["selection_report"] = json.dumps(report).encode()
        accepted = population.build_population_record(**args)
        self.assertIn(key("C33"), accepted["reported_population"]["source_keys"])

    def test_1874_same_cardinality_denominator_cannot_substitute_zero_occupancy(self):
        args = self.with_report(self.arguments(population.PHENIX))
        report = json.loads(args["selection_report"])
        before_count = len(report["denominator_keys"])
        report["denominator_keys"][0] = key("ZN", resname="ZN")
        self.assertEqual(len(report["denominator_keys"]), before_count)
        self.assertNotIn(key("ZN", resname="ZN"), report["source_keys"])
        args["selection_report"] = json.dumps(report).encode()
        with self.assertRaisesRegex(ValueError, "denominator"):
            population.build_population_record(**args)
        # A passing-occupancy atom still cannot replace a source-selection key:
        # the count operation and source operation bind the same selector/input.
        report["denominator_keys"][0] = key("O", resname="HOH", residue=20)
        args["selection_report"] = json.dumps(report).encode()
        with self.assertRaisesRegex(ValueError, "same-selector source population"):
            population.build_population_record(**args)

    def test_complete_synthetic_reports_and_independent_difference_channels(self):
        legacy = self.with_report(self.arguments())
        phenix = self.with_report(self.arguments(population.PHENIX))
        left, right = [population.build_population_record(**a) for a in (legacy, phenix)]
        self.assertEqual(left["reported_population"]["numerator_pairs"], [self.pair])
        self.assertEqual(right["probe_reported_denominator_count"], 9)
        comparison = population.compare_population_evidence(legacy, phenix)
        self.assertTrue(comparison["hydrogen_inventory_equal"])
        self.assertTrue(comparison["preparation_declarations_equal"])
        self.assertFalse(comparison["recorded_contact_selection_equal"])
        self.assertFalse(comparison["recorded_denominator_population_equal"])
        self.assertFalse(comparison["contact_definitions_equal"])
        self.assertFalse(comparison["counting_only_causation_established"])
        self.assertFalse(comparison["scientific_comparison_supported"])
        for record in (left, right):
            self.assertFalse(record["native_membership_completeness_established"])
            self.assertFalse(record["native_execution_verified"])
            self.assertFalse(record["preparation_execution_verified"])
            self.assertEqual(record["pass_criterion_bindings"], [])
        same = population.compare_population_evidence(legacy, legacy)
        self.assertTrue(same["recorded_denominator_population_equal"])
        self.assertFalse(same["scientific_comparison_supported"])

    def test_1879_source_selection_must_be_a_subset_of_target_selection(self):
        for producer in (population.LEGACY, population.PHENIX):
            with self.subTest(producer=producer):
                args = self.with_report(self.arguments(producer))
                accepted = population.build_population_record(**args)
                self.assertEqual(accepted["reported_population"]["numerator_pairs"], [self.pair])
                report = json.loads(args["selection_report"])
                self.assertLess({tuple(k) for k in report["source_keys"]},
                                {tuple(k) for k in report["target_keys"]})
                self.assertNotIn(key("O", resname="HOH", residue=20), report["source_keys"])
                self.assertIn(key("O", resname="HOH", residue=20), report["target_keys"])
                report["target_keys"].remove(key("N"))
                # N is still a valid source and H a valid target for the only
                # raw contact; endpoint checks cannot catch this contradiction.
                self.assertIn(key("N"), report["source_keys"])
                self.assertIn(key("H"), report["target_keys"])
                self.assertNotIn(key("N"), report["target_keys"])
                self.assertEqual(report["numerator_pairs"], [self.pair])
                args["selection_report"] = json.dumps(report).encode()
                with self.assertRaisesRegex(ValueError, "(?i)source.*target|target.*source"):
                    population.build_population_record(**args)

    def test_1880_blank_chain_with_nonblank_segid_is_explicitly_refused(self):
        for segid in (b"ABCD", b"A   ", b"   A", b"\t   "):
            model = b"".join(
                row[:21] + b" " + row[22:72] + segid + row[76:]
                for row in self.pdb.splitlines(keepends=True)
            )
            with self.subTest(segid=segid, entry="parser"):
                with self.assertRaisesRegex(ValueError, "(?i)segid"):
                    population._atoms(model)
            for producer in (population.LEGACY, population.PHENIX):
                for model_field in ("original_pdb", "prepared_pdb"):
                    with self.subTest(segid=segid, producer=producer, model_field=model_field):
                        args = self.arguments(producer)
                        args[model_field] = model
                        # Refusal must come from the unsupported layout, before
                        # any contact identity or reported-membership check.
                        args["contacts"] = None
                        with self.assertRaisesRegex(ValueError, "(?i)segid"):
                            population.build_population_record(**args)

    def test_1880_supported_chain_and_segid_layouts_keep_matching_contact_identity(self):
        for chain, segid in (("", b"    "), ("A", b"    "), ("A", b"ABCD")):
            with self.subTest(chain=chain, segid=segid):
                model = b"".join(
                    row[:21] + f"{chain:1s}".encode() + row[22:72] + segid + row[76:]
                    for row in self.pdb.splitlines(keepends=True)
                )
                atoms = population._atoms(model)
                self.assertEqual(atoms[0]["key"], key("N", chain=chain))
                self.assertEqual(atoms[0]["probe_label"], label(" N  ", chain=chain))
                for producer in (population.LEGACY, population.PHENIX):
                    with self.subTest(producer=producer):
                        args = self.arguments(producer)
                        args["original_pdb"] = args["prepared_pdb"] = model
                        args["contacts"] = contact(source=label(" N  ", chain=chain),
                                                   target=label(" H  ", chain=chain))
                        record = population.build_population_record(**args)
                        self.assertEqual(record["raw_contact_numerator_pairs"],
                                         [sorted([key("N", chain=chain), key("H", chain=chain)])])
                        self.assertFalse(record["native_membership_completeness_established"])
                        self.assertFalse(record["scientific_comparison_supported"])

    def test_1881_pdb_numeric_fields_refuse_exponents_underscores_and_malformed_tokens(self):
        for field, start, end in (("x", 30, 38), ("y", 38, 46), ("z", 46, 54),
                                  ("occupancy", 54, 60), ("b", 60, 66)):
            for token in (b"1e-2", b"1_0.00", b"1..0", b"1.0x", b"1 0", b"+", b""):
                rows = self.pdb.splitlines(keepends=True)
                value = token.rjust(end - start)
                rows[0] = rows[0][:start] + value + rows[0][end:]
                model = b"".join(rows)
                with self.subTest(field=field, token=value, entry="parser"):
                    with self.assertRaises(ValueError):
                        population._atoms(model)
                for producer in (population.LEGACY, population.PHENIX):
                    with self.subTest(field=field, token=value, producer=producer):
                        args = self.arguments(producer)
                        # Keep the original occupancy maximum and supported
                        # argv route fixed while testing prepared PDB syntax.
                        args["prepared_pdb"] = model
                        with self.assertRaises(ValueError):
                            population.build_population_record(**args)

    def test_1881_ordinary_signed_fixed_decimal_fields_remain_supported(self):
        rows = self.pdb.splitlines(keepends=True)
        for start, end, value in ((30, 38, b"  -1.125"), (38, 46, b"  +2.250"),
                                  (46, 54, b"  -0.000"), (54, 60, b" +1.00"),
                                  (60, 66, b" +2.50")):
            rows[0] = rows[0][:start] + value + rows[0][end:]
        model = b"".join(rows)
        atom = population._atoms(model)[0]
        self.assertEqual(atom["xyz"], [-1.125, 2.25, 0.0])
        self.assertEqual(atom["occupancy"], 1.0)
        self.assertEqual(atom["b"], 2.5)
        for producer in (population.LEGACY, population.PHENIX):
            with self.subTest(producer=producer):
                args = self.arguments(producer)
                args["original_pdb"] = args["prepared_pdb"] = model
                record = population.build_population_record(**args)
                self.assertEqual(record["raw_contact_numerator_pairs"], [self.pair])
                self.assertIn(key("N"), record["occupancy_prediction"]["passing_keys"])
                self.assertFalse(record["native_membership_completeness_established"])

    def test_1881_residue_and_model_integer_fields_refuse_underscores(self):
        for field in ("residue", "model"):
            if field == "residue":
                rows = self.pdb.splitlines(keepends=True)
                rows[0] = rows[0][:22] + b" 1_0" + rows[0][26:]
                model = b"".join(rows)
            else:
                model = b"MODEL      1_0\n" + self.pdb + b"ENDMDL\n"
            with self.subTest(field=field, entry="parser"):
                with self.assertRaises(ValueError):
                    population._atoms(model)
            for producer in (population.LEGACY, population.PHENIX):
                with self.subTest(field=field, producer=producer):
                    args = self.arguments(producer)
                    args["prepared_pdb"] = model
                    # No contact label can mask the integer grammar defect.
                    args["contacts"] = None
                    with self.assertRaises(ValueError):
                        population.build_population_record(**args)

    def test_1883_residue_fields_refuse_plus_and_noncanonical_spaces(self):
        for token in (b"  +1", b"1   ", b" 1  ", b"-1  ", b"1  0", b"-  1"):
            rows = self.pdb.splitlines(keepends=True)
            rows[0] = rows[0][:22] + token + rows[0][26:]
            model = b"".join(rows)
            with self.subTest(token=token, entry="parser"):
                with self.assertRaises(ValueError):
                    population._atoms(model)
            for producer in (population.LEGACY, population.PHENIX):
                with self.subTest(token=token, producer=producer):
                    args = self.arguments(producer)
                    args["prepared_pdb"] = model
                    # Exercise residue grammar without a contact-label mismatch.
                    args["contacts"] = None
                    with self.assertRaises(ValueError):
                        population.build_population_record(**args)

    def test_1884_model_header_refuses_nonblank_reserved_padding(self):
        model = b"MODEL " + b"2   " + b"   1" + b"\n" + self.pdb + b"ENDMDL\n"
        with self.subTest(entry="parser"):
            with self.assertRaisesRegex(ValueError, "(?i)model.*padding|padding.*model"):
                population._atoms(model)
        for producer in (population.LEGACY, population.PHENIX):
            for model_field in ("original_pdb", "prepared_pdb"):
                with self.subTest(producer=producer, model_field=model_field):
                    args = self.arguments(producer)
                    args[model_field] = model
                    args["contacts"] = None
                    with self.assertRaisesRegex(ValueError, "(?i)model.*padding|padding.*model"):
                        population.build_population_record(**args)

    def test_1881_signed_decimal_integer_identities_remain_supported(self):
        for field, token, expected in (("residue", b"  -1", -1),
                                       ("residue", b"   1", 1),
                                       ("model", b"   1", 1),
                                       ("model", b"  +1", 1)):
            with self.subTest(field=field, token=token):
                if field == "residue":
                    rows = self.pdb.splitlines(keepends=True)
                    rows[0] = rows[0][:22] + token + rows[0][26:]
                    model = b"".join(rows)
                else:
                    model = b"MODEL     " + token + b"\n" + self.pdb + b"ENDMDL\n"
                atom = population._atoms(model)[0]
                self.assertEqual(atom["key"][2 if field == "residue" else 0], expected)
                for producer in (population.LEGACY, population.PHENIX):
                    with self.subTest(producer=producer):
                        args = self.arguments(producer)
                        args["original_pdb"] = args["prepared_pdb"] = model
                        args["contacts"] = None
                        record = population.build_population_record(**args)
                        self.assertEqual(record["selection_status"], "unavailable_selected_membership")
                        self.assertFalse(record["native_membership_completeness_established"])

    def test_1877_hydrogen_inventory_ignores_record_order_but_keeps_atom_properties(self):
        left = self.with_report(self.arguments())
        reordered = self.arguments()
        reordered["prepared_pdb"] = b"".join(reversed(self.pdb.splitlines(keepends=True)))
        right = self.with_report(reordered)
        left_record = population.build_population_record(**left)
        right_record = population.build_population_record(**right)
        self.assertNotEqual(left_record["binding"]["prepared_model"]["sha256"],
                            right_record["binding"]["prepared_model"]["sha256"])
        comparison = population.compare_population_evidence(left, right)
        self.assertTrue(comparison["hydrogen_inventory_equal"])
        self.assertFalse(comparison["counting_only_causation_established"])
        self.assertFalse(comparison["scientific_comparison_supported"])
        for field, start, end, value in (("x", 30, 38, b"   9.125"),
                                         ("occupancy", 54, 60, b"  0.80"),
                                         ("b", 60, 66, b" 21.00")):
            with self.subTest(field=field):
                rows = self.pdb.splitlines(keepends=True)
                index = next(i for i, line in enumerate(rows) if line[12:16] == b" H  ")
                rows[index] = rows[index][:start] + value + rows[index][end:]
                changed = self.arguments()
                changed["prepared_pdb"] = b"".join(rows)
                changed = self.with_report(changed)
                self.assertFalse(population.compare_population_evidence(
                    left, changed)["hydrogen_inventory_equal"])

    def test_missing_or_count_only_evidence_cannot_support_population_comparison(self):
        for producer in (population.LEGACY, population.PHENIX):
            args = self.arguments(producer)
            record = population.build_population_record(**args)
            self.assertEqual(record["selection_status"], "unavailable_selected_membership")
            self.assertIsNone(record["reported_population"])
            with self.assertRaisesRegex(ValueError, "selected membership"):
                population.compare_population_evidence(args, args)
            args["contacts"] = None
            self.assertIsNone(population.build_population_record(**args)["raw_contact_numerator_pairs"])
        args = self.with_report(self.arguments(population.PHENIX))
        args["count_argv"] = args["count_output"] = None
        with self.assertRaises(ValueError):
            population.build_population_record(**args)

    def test_changed_bound_material_and_metadata_are_rejected(self):
        base = self.with_report(self.arguments())
        for field, replacement in (
            ("contacts", contact(gap="-0.6")),
            ("prepared_pdb", self.pdb.replace(b" 20.00", b" 21.00", 1)),
            ("original_pdb", self.pdb + b"REMARK changed identity\n"),
        ):
            with self.subTest(field=field):
                args = copy.deepcopy(base)
                args[field] = replacement
                with self.assertRaisesRegex(ValueError, "binding changed"):
                    population.build_population_record(**args)
        for role in population.ARTIFACT_ROLES:
            args = copy.deepcopy(base)
            args["source_artifacts"][role]["data"] += b"changed"
            with self.assertRaisesRegex(ValueError, "binding changed"):
                population.build_population_record(**args)
        args = copy.deepcopy(base)
        args["contact_argv"][0] = "other-probe"
        with self.assertRaisesRegex(ValueError, "binding changed"):
            population.build_population_record(**args)
        args = copy.deepcopy(base)
        args["preparation"]["flip_policy"] = "different"
        with self.assertRaisesRegex(ValueError, "binding changed"):
            population.build_population_record(**args)

    def test_selection_key_numerator_and_denominator_mismatch_refusals(self):
        base = self.with_report(self.arguments())
        for field, change in (
            ("source_keys", lambda xs: xs + [xs[0]]),
            ("source_keys", lambda xs: xs + [key("SG", chain="B", residue=72, resname="CYS")]),
            ("target_keys", lambda xs: xs + [key("UNKNOWN")]),
            ("source_keys", lambda xs: [k for k in xs if k != key("N")]),
            ("denominator_keys", lambda xs: xs[:-1]),
            ("numerator_pairs", lambda xs: []),
        ):
            with self.subTest(field=field):
                args = copy.deepcopy(base)
                report = json.loads(args["selection_report"])
                report[field] = change(report[field])
                args["selection_report"] = json.dumps(report).encode()
                with self.assertRaises(ValueError):
                    population.build_population_record(**args)
        args = self.with_report(self.arguments(population.PHENIX))
        report = json.loads(args["selection_report"])
        report["denominator_keys"].pop()
        args["selection_report"] = json.dumps(report).encode()
        with self.assertRaisesRegex(ValueError, "count mismatch"):
            population.build_population_record(**args)

    def test_raw_contact_rules_remain_distinct(self):
        legacy, phenix = self.arguments(), self.arguments(population.PHENIX)
        for args in (legacy, phenix):
            args["contacts"] = contact(min_gap="-0.5", gap="-0.2")
        self.assertEqual(population.build_population_record(**legacy)["raw_contact_numerator_pairs"], [self.pair])
        self.assertEqual(population.build_population_record(**phenix)["raw_contact_numerator_pairs"], [])
        legacy["contacts"] = contact(kind="wo")
        phenix["contacts"] = contact(kind="wo")
        self.assertEqual(population.build_population_record(**legacy)["raw_contact_numerator_pairs"], [self.pair])
        self.assertEqual(population.build_population_record(**phenix)["raw_contact_numerator_pairs"], [])
        # Reverse direction ends the first PHENIX adjacent group; the separate hb
        # group removes its unordered clash. Legacy does not subtract H bonds.
        both = contact() + contact(source=label(" H  "), target=label(" N  "), kind="hb")
        legacy["contacts"] = phenix["contacts"] = both
        self.assertEqual(population.build_population_record(**legacy)["raw_contact_numerator_pairs"], [self.pair])
        self.assertEqual(population.build_population_record(**phenix)["raw_contact_numerator_pairs"], [])

    def test_selector_comes_from_original_not_prepared_maximum(self):
        args = self.arguments(population.PHENIX)
        args["prepared_pdb"] = self.pdb.replace(b"  1.00", b"  2.00")
        record = population.build_population_record(**args)
        self.assertEqual(record["occupancy_prediction"]["selector"], "ogt1")
        args["contact_argv"][-3:-1] = ["ogt2 not water", "ogt2"]
        with self.assertRaisesRegex(ValueError, "producer route"):
            population.build_population_record(**args)

    def test_unsupported_or_ambiguous_material_is_refused(self):
        for model in (self.pdb + self.pdb.splitlines(keepends=True)[0],
                      b"MODEL        1\n" + self.pdb + b"ENDMDL\nMODEL        2\nENDMDL\n",
                      self.pdb.replace(b"  1.00", b"   nan", 1)):
            args = self.arguments()
            args["prepared_pdb"] = model
            with self.assertRaises(ValueError):
                population.build_population_record(**args)
        for raw in (b"unknown output\n", contact(source="foreign"), contact(gap="nan")):
            args = self.arguments()
            args["contacts"] = raw
            with self.assertRaises(ValueError):
                population.build_population_record(**args)
        args = self.with_report(self.arguments())
        report = json.loads(args["selection_report"])
        report["native_execution_verified"] = True
        args["selection_report"] = json.dumps(report).encode()
        with self.assertRaisesRegex(ValueError, "Unknown or missing"):
            population.build_population_record(**args)
        for raw in (b'{"schema":1,"schema":2}', b'{"schema":NaN}'):
            args["selection_report"] = raw
            with self.assertRaises(ValueError):
                population.build_population_record(**args)


if __name__ == "__main__":
    unittest.main()
