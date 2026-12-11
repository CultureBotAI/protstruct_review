#!/usr/bin/env python3
"""Owned static fixtures for the one-subject reporting-pilot qualification."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock
import zipfile


HELPER = Path(__file__).resolve().parent / "adhoc/qualify_phenix_reporting_pilot_2026_12_08.py"
SPEC = importlib.util.spec_from_file_location("reporting_pilot_qualification", HELPER)
assert SPEC is not None and SPEC.loader is not None
qualification = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(qualification)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def pdb_atom(serial: int, name: str, residue: str, number: int, element: str,
             occupancy: float = 1.0) -> str:
    record = "HETATM" if residue == "SO4" else "ATOM"
    return (f"{record:<6}{serial:5d} {name:>4s} {residue:3s} A{number:4d}    "
            f"{float(serial):8.3f}{0.0:8.3f}{0.0:8.3f}{occupancy:6.2f}{20.0:6.2f}"
            f"          {element:>2s}  \n")


def cif_component(residue: str, atoms: list[tuple[str, str]]) -> bytes:
    header = f"data_comp_{residue}\nloop_\n_chem_comp_atom.atom_id\n_chem_comp_atom.type_symbol\n"
    return (header + "".join(f"'{name}' {element}\n" for name, element in atoms)).encode("ascii")


def zip_bytes(model: bytes, data: bytes) -> bytes:
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for role, raw in (("starting_model", model), ("original_data", data)):
            info = zipfile.ZipInfo(qualification.INPUTS[role]["member"])
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, raw)
    return stream.getvalue()


class StaticQualificationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="protstruct-pilot-static-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.repo = self.root / "repo"
        self.prefix = self.root / "phenix"
        self.repo.mkdir()
        self.prefix.mkdir()
        self.cryst1 = "CRYST1   64.897   78.323   38.792  90.00  90.00  90.00 P 21 21 21\n"
        self.model = (self.cryst1 + pdb_atom(1, "N", "ALA", 1, "N")
                      + pdb_atom(2, "CA", "ALA", 1, "C", 0.3)
                      + pdb_atom(3, "OXT", "ALA", 1, "O")
                      + "".join(pdb_atom(index, name, "SO4", 2, element)
                                for index, (name, element) in enumerate(
                                    [("S", "S"), ("O1", "O"), ("O2", "O"),
                                     ("O3", "O"), ("O4", "O")], 4))).encode("ascii")
        self.data = b"owned fake MTZ bytes: not a scientific dataset\n"
        archive = zip_bytes(self.model, self.data)
        self.archive_path = self.repo / qualification.ARCHIVE
        self.archive_path.parent.mkdir(parents=True)
        self.archive_path.write_bytes(archive)
        self.inputs = copy.deepcopy(qualification.INPUTS)
        for role, raw in (("starting_model", self.model), ("original_data", self.data)):
            self.inputs[role].update(sha256=digest(raw), bytes=len(raw))
        self.source_pins = {}
        for index, relative in enumerate(qualification.SOURCE_ANCHORS):
            raw = f"owned non-executable source fixture {index}\n".encode("ascii")
            path = self.prefix / qualification.SITE_PACKAGES / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            self.source_pins[relative] = digest(raw)
        self.library_paths = {}
        for residue, atoms in {
            "ALA": [("N", "N"), ("CA", "C")],
            "SO4": [("S", "S"), ("O1", "O"), ("O2", "O"), ("O3", "O"), ("O4", "O")],
        }.items():
            path = (self.prefix / qualification.SITE_PACKAGES / "chem_data/geostd"
                    / residue[0].lower() / f"data_{residue}.cif")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(cif_component(residue, atoms))
            self.library_paths[residue] = path
        identity = {"sha256": digest(self.data), "bytes": len(self.data)}
        self.prior = {
            "schema_version": 1,
            "artifact_identities": {
                "archive": {"sha256": digest(archive), "bytes": len(archive)},
                "original": dict(identity), "retained_original_copy": dict(identity),
            },
            "complete_raw_maps_equal": True,
            "historical_projected_ledger": {"complete_fresh_projected_ledger_equal": True},
            "original_observation": {
                "mtz_sha256": digest(self.data),
                "crystallographic_context": {
                    "cell_a_b_c_alpha_beta_gamma": ["64.897", "78.323", "38.792", "9E+1", "9E+1", "9E+1"],
                    "symmetry": {
                        "space_group_number": 19, "space_group_symbol": "P212121",
                        "lattice": "P", "point_group": "222", "operator_count": 4,
                        "primitive_operator_count": 4,
                        "operators_xyz": ["x,y,z", "-x+1/2,-y,z+1/2",
                                          "x+1/2,-y+1/2,-z", "-x,y+1/2,-z+1/2"],
                    },
                    "resolution_limits_inverse_a2": ["0.0004", "0.25"],
                },
                "counts": {"fixture_only": True},
                "layout": {"fixture_only": True},
                "observed_finite_flag_values": [0, 1],
                "partitions": {"fixture_only": True},
                "canonical_raw_map_sha256": "a" * 64,
                "source_order_raw_rows_sha256": "b" * 64,
            },
        }
        self.prior_path = self.repo / qualification.QUALIFICATION
        self.prior_path.parent.mkdir(parents=True)
        prior_bytes = json.dumps(self.prior).encode("utf-8")
        self.prior_path.write_bytes(prior_bytes)
        patcher = mock.patch.multiple(
            qualification, ARCHIVE_SHA256=digest(archive), INPUTS=self.inputs,
            QUALIFICATION_SHA256=digest(prior_bytes), SOURCE_ANCHORS=self.source_pins,
            EXPECTED_RESIDUES=frozenset(("ALA", "SO4")),
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def report(self) -> dict:
        with mock.patch("subprocess.Popen", side_effect=AssertionError("No process allowed")):
            return qualification.qualify(self.prefix, self.repo)

    def write_prior(self) -> None:
        raw = json.dumps(self.prior).encode("utf-8")
        self.prior_path.write_bytes(raw)
        qualification.QUALIFICATION_SHA256 = digest(raw)

    def reseal_owned_inputs(self) -> None:
        """Keep fixed-input/prior pins coherent so context negatives reach the join."""
        archive = zip_bytes(self.model, self.data)
        self.archive_path.write_bytes(archive)
        qualification.ARCHIVE_SHA256 = digest(archive)
        self.inputs["starting_model"].update(sha256=digest(self.model), bytes=len(self.model))
        self.prior["artifact_identities"]["archive"].update(sha256=digest(archive), bytes=len(archive))
        self.write_prior()

    def test_complete_static_positive_keeps_runtime_and_study_unavailable(self) -> None:
        report = self.report()
        self.assertEqual(report["inventory"]["coordinate_records"], 8)
        self.assertEqual(report["inventory"]["hydrogen_deuterium_keys"], [])
        self.assertEqual(report["inventory"]["water_keys"], [])
        self.assertEqual(report["atoms"][1]["occupancy"], 0.3)
        context = report["model_data_context"]
        self.assertIs(context["matched"], True)
        self.assertEqual(context["status"], "exact_fixed_input_context_match")
        self.assertEqual(context["pdb_cryst1"]["raw_line"], self.cryst1.removesuffix("\n"))
        self.assertEqual(context["pdb_cryst1"]["line_number"], 1)
        self.assertEqual(context["pdb_cryst1"]["cell_fields_raw"],
                         ["   64.897", "   78.323", "   38.792", "  90.00", "  90.00", "  90.00"])
        self.assertEqual(context["pdb_cryst1"]["space_group_field_raw"], "P 21 21 21")
        self.assertEqual(context["pdb_cryst1"]["cell_decimal_values"][3:], ["90.00"] * 3)
        self.assertEqual(context["mtz_crystallographic_context"],
                         self.prior["original_observation"]["crystallographic_context"])
        self.assertEqual(context["mtz_crystallographic_context"]["cell_a_b_c_alpha_beta_gamma"][3:],
                         ["9E+1"] * 3)
        self.assertEqual(context["cell_comparison"], "exact_Decimal_numeric_equality_no_tolerance")
        self.assertEqual(context["cell_values_equal"], [True] * 6)
        self.assertEqual(context["symbol_correspondence"], {"pdb": "P 21 21 21", "mtz": "P212121", "number": 19})
        self.assertIs(context["general_setting_or_operator_equivalence_evaluated"], False)
        self.assertEqual(context["model_input"], self.inputs["starting_model"])
        self.assertEqual(context["data_input"], self.inputs["original_data"])
        self.assertEqual(context["prior_qualification"], {
            "path": qualification.QUALIFICATION.as_posix(),
            "sha256": digest(self.prior_path.read_bytes()), "bytes": len(self.prior_path.read_bytes()),
        })
        self.assertEqual(len(report["installed_source"]), 8)
        self.assertTrue(report["before_after_identities_equal"])
        self.assertEqual(report["helper"]["sha256"], digest(HELPER.read_bytes()))
        ala, sulfate = report["chemistry"]
        self.assertEqual(ala["input_names_absent_from_component"], ["OXT"])
        self.assertIsNone(ala["terminal_modifications_and_links_applied"])
        self.assertEqual(sulfate["input_names_absent_from_component"], [])
        self.assertEqual(sulfate["runtime_restraint_assignment"], "unavailable_not_executed")
        self.assertEqual(report["operational_timeout_seconds"], 1800)
        self.assertIsNone(report["expected_runtime_seconds"])
        self.assertIsNone(report["measured_build"])
        for field in ("native_execution_performed", "native_launch_allowed", "development_frozen",
                      "held_out_enrolled", "frozen_result_free", "execution_authorized",
                      "outcomes_included"):
            self.assertIs(report[field], False)
        self.assertIsNone(report["selected_identifier"])
        self.assertEqual(report["pass_criterion_bindings"], [])
        self.assertEqual(report["actual_outcomes"], [])
        self.assertEqual(report["refmac_followup"], "held")
        self.assertNotIn(str(self.prefix), json.dumps(report))

    def test_archive_and_prior_byte_changes_are_refused(self) -> None:
        for path in (self.archive_path, self.prior_path):
            with self.subTest(path=path.name):
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                with self.assertRaisesRegex(qualification.QualificationError, "hash mismatch"):
                    self.report()
                path.write_bytes(original)

    def test_model_data_context_mismatch_is_refused_after_coherent_resealing(self) -> None:
        self.assertTrue(self.report()["before_after_identities_equal"])
        pristine_model = self.model
        pristine_prior = copy.deepcopy(self.prior)
        cases = (
            "model_cell", "model_space_group", "model_context_missing", "model_context_duplicate",
            "mtz_context_missing", "mtz_cell", "mtz_space_group_symbol", "mtz_space_group_number",
        )
        for case in cases:
            with self.subTest(case=case):
                self.model = pristine_model
                self.prior = copy.deepcopy(pristine_prior)
                if case == "model_cell":
                    self.model = self.model.replace(b"64.897", b"64.898", 1)
                elif case == "model_space_group":
                    self.model = self.model.replace(b"P 21 21 21", b"P 21 21 2 ", 1)
                elif case == "model_context_missing":
                    self.model = self.model.removeprefix(self.cryst1.encode("ascii"))
                elif case == "model_context_duplicate":
                    self.model = self.cryst1.encode("ascii") + self.model
                elif case == "mtz_context_missing":
                    self.prior["original_observation"].pop("crystallographic_context")
                elif case == "mtz_cell":
                    self.prior["original_observation"]["crystallographic_context"]["cell_a_b_c_alpha_beta_gamma"][0] = "64.898"
                elif case == "mtz_space_group_symbol":
                    self.prior["original_observation"]["crystallographic_context"]["symmetry"]["space_group_symbol"] = "P21212"
                elif case == "mtz_space_group_number":
                    self.prior["original_observation"]["crystallographic_context"]["symmetry"]["space_group_number"] = 18
                self.reseal_owned_inputs()
                with self.assertRaises(qualification.QualificationError):
                    self.report()

    def test_wrong_original_role_and_incomplete_qualification_are_refused(self) -> None:
        cases = (
            lambda: self.prior["artifact_identities"]["original"].update(sha256="0" * 64),
            lambda: self.prior["artifact_identities"]["retained_original_copy"].update(bytes=0),
            lambda: self.prior.update(complete_raw_maps_equal=False),
            lambda: self.prior["historical_projected_ledger"].update(
                complete_fresh_projected_ledger_equal=False),
        )
        pristine = copy.deepcopy(self.prior)
        for mutate in cases:
            with self.subTest(mutation=mutate):
                self.prior = copy.deepcopy(pristine)
                mutate()
                self.write_prior()
                with self.assertRaises(qualification.QualificationError):
                    self.report()

    def test_each_pinned_source_change_is_refused(self) -> None:
        for relative in self.source_pins:
            with self.subTest(source=relative):
                path = self.prefix / qualification.SITE_PACKAGES / relative
                original = path.read_bytes()
                path.write_bytes(original + b"changed\n")
                with self.assertRaisesRegex(qualification.QualificationError, "Pinned source hash mismatch"):
                    self.report()
                path.write_bytes(original)

    def test_source_missing_or_symlink_escape_is_refused(self) -> None:
        relative = next(iter(self.source_pins))
        path = self.prefix / qualification.SITE_PACKAGES / relative
        original = path.read_bytes()
        path.unlink()
        with self.assertRaisesRegex(qualification.QualificationError, "unavailable or outside"):
            self.report()
        outside = self.root / "outside-source"
        outside.write_bytes(original)
        path.symlink_to(outside)
        with self.assertRaisesRegex(qualification.QualificationError, "unavailable or outside"):
            self.report()

    def test_missing_chemistry_or_sulfate_atom_is_refused(self) -> None:
        path = self.library_paths["SO4"]
        original = path.read_bytes()
        path.unlink()
        with self.assertRaises(qualification.QualificationError):
            self.report()
        path.write_bytes(cif_component("SO4", [("S", "S"), ("O1", "O")]))
        with self.assertRaisesRegex(qualification.QualificationError, "SO4 input atom names"):
            self.report()
        path.write_bytes(original)
        self.assertEqual(self.report()["chemistry"][1]["input_names_absent_from_component"], [])

    def test_wrong_or_duplicate_component_atom_loop_is_refused(self) -> None:
        for raw in (cif_component("OTHER", [("S", "S")]),
                    cif_component("SO4", [("S", "S"), ("S", "S")])):
            with self.subTest(raw=raw):
                self.library_paths["SO4"].write_bytes(raw)
                with self.assertRaises(qualification.QualificationError):
                    self.report()

    def test_bad_pdb_inventory_is_refused_without_native_selection_claim(self) -> None:
        duplicate_atom = next(line for line in self.model.splitlines(keepends=True) if line.startswith(b"ATOM  "))
        for raw in (b"ATOM  short\n", self.model + duplicate_atom,
                    self.model.replace(b"ALA", b"UNK"), self.model.replace(b"  1.00", b"   nan", 1),
                    self.model + b"\xff"):
            with self.subTest(raw=raw[:30]):
                with self.assertRaises(qualification.QualificationError):
                    qualification._atoms(raw)

    def test_quoted_cif_names_are_compared_as_logical_strings(self) -> None:
        names = qualification._library_atoms(cif_component("SO4", [("S", "S"), ("O1", "O")]), "SO4")
        self.assertEqual(names, {"S": "S", "O1": "O"})

    def test_source_changed_during_whole_inspection_is_refused(self) -> None:
        original_reader = qualification._read_file
        source_path = self.prefix / qualification.SITE_PACKAGES / next(iter(self.source_pins))
        reads = 0

        def changing_reader(path: Path, root: Path):
            nonlocal reads
            if path == source_path:
                reads += 1
                if reads == 2:
                    source_path.write_bytes(source_path.read_bytes() + b"late change\n")
            return original_reader(path, root)

        with mock.patch.object(qualification, "_read_file", side_effect=changing_reader):
            with self.assertRaisesRegex(qualification.QualificationError, "changed during qualification"):
                self.report()

    def test_output_is_exclusive_and_refusal_leaves_no_accepted_output(self) -> None:
        output = self.root / "qualification.json"
        original_qualify = qualification.qualify
        with mock.patch.object(qualification, "qualify", wraps=lambda prefix: original_qualify(prefix, self.repo)):
            self.assertEqual(qualification.main(["--phenix-prefix", str(self.prefix), "--output", str(output)]), 0)
        original = output.read_bytes()
        self.assertEqual(qualification.main(["--phenix-prefix", str(self.prefix), "--output", str(output)]), 2)
        self.assertEqual(output.read_bytes(), original)
        failed_output = self.root / "refused.json"
        with mock.patch.object(qualification, "qualify", side_effect=qualification.QualificationError("owned refusal")):
            self.assertEqual(qualification.main(["--phenix-prefix", str(self.prefix), "--output", str(failed_output)]), 2)
        self.assertFalse(failed_output.exists())


if __name__ == "__main__":
    unittest.main()
