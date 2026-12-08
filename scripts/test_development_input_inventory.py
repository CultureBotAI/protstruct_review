#!/usr/bin/env python3
"""Bounded DQ01 availability/hash fixtures; no scientific tools or downloads."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
HELPER = REPO / "scripts/adhoc/development_input_inventory_2026_12_08.py"
spec = importlib.util.spec_from_file_location("development_input_inventory", HELPER)
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)


def fixture_row() -> tuple[dict, dict[str, bytes]]:
    values = {role: ("owned " + role + " fixture\n").encode()
              for role in inventory.CACHE_SUFFIXES}
    return ({"pdb_id": "4M7G", "source_pointer": "/entries/0",
             "input_hashes": {role: inventory.digest(raw) for role, raw in values.items()},
             "array_selection": {"obs": ["FOBS", "SIGFOBS"], "free_flag": "R-free-flags"}}, values)


class DevelopmentInventoryTests(unittest.TestCase):
    def test_absent_cache_all_named_inputs_remain_visible(self):
        row, _ = fixture_row()
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary).resolve() / "missing"
            output = inventory.inventory_controls([row], cache)
            self.assertEqual(len(output), 1)
            self.assertEqual(len(output[0]["files"]), 4)
            self.assertEqual({item["status"] for item in output[0]["files"]}, {"missing"})
            self.assertFalse(cache.exists())
            self.assertIsNone(output[0]["observed_array_selection"])
            self.assertIsNone(output[0]["free_value"])
            self.assertFalse(output[0]["execution_ready_input_bundle"])

    def test_matching_ignored_files_do_not_imply_reflection_or_ligand_semantics(self):
        row, values = fixture_row()
        expected = copy.deepcopy(row)
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary).resolve() / ".ignored-cache"
            cache.mkdir()
            (cache / ".gitignore").write_text("*\n")
            for role, suffix in inventory.CACHE_SUFFIXES.items():
                (cache / ("4m7g" + suffix)).write_bytes(values[role])
            output = inventory.inventory_controls([row], cache)[0]
            self.assertEqual({item["status"] for item in output["files"]}, {"byte_match"})
            self.assertEqual(row, expected)
            self.assertEqual(output["recorded_array_selection"], row["array_selection"])
            self.assertIsNone(output["valid_flag_values"])
            self.assertEqual(output["shared_ligand_restraints"], "unavailable_no_retained_binding")
            cif = next(item for item in output["files"] if item["role"] == "cif")
            self.assertEqual(cif["semantic_role"], "deposited_structural_mmcif_not_ligand_restraint_cif")
            self.assertFalse(output["execution_ready_input_bundle"])

    def test_wrong_hash_named_file_is_not_replaced_by_other_matching_file(self):
        row, values = fixture_row()
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary).resolve()
            wrong = b"different current bytes\n"
            (cache / "4m7g.pdb").write_bytes(wrong)
            (cache / "alternate.pdb").write_bytes(values["model"])
            output = inventory.inventory_controls([row], cache)[0]
            model = output["files"][0]
            self.assertEqual(model["status"], "hash_mismatch")
            self.assertEqual(model["observed_sha256"], inventory.digest(wrong))
            self.assertEqual(model["path"], "CACHE_ROOT/4m7g.pdb")
            self.assertEqual((cache / "4m7g.pdb").read_bytes(), wrong)

    def test_symlink_inputs_are_visible_but_not_followed(self):
        row, values = fixture_row()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            cache = root / "cache"
            cache.mkdir()
            target = root / "valuable.pdb"
            target.write_bytes(values["model"])
            (cache / "4m7g.pdb").symlink_to(target)
            output = inventory.inventory_controls([row], cache)[0]
            self.assertEqual(output["files"][0]["status"], "symlink_not_followed")
            alias = root / "cache-alias"
            alias.symlink_to(cache, target_is_directory=True)
            output = inventory.inventory_controls([row], alias)[0]
            self.assertEqual({item["status"] for item in output["files"]}, {"not_checked"})
            self.assertEqual(target.read_bytes(), values["model"])

    def test_actual_retained_roles_and_all_accessions_without_native_execution(self):
        source_paths = [REPO / path for path in inventory.SOURCE_PINS]
        development = json.loads((REPO / inventory.DEV_PATH).read_text())
        source_paths.extend([REPO / development["onesar_exclusion"]["artifact_archive"]["archive_path"],
                             REPO / "data/pdb_mtz/1sar_deposited.pdb"])
        before = {str(path): inventory.digest(path.read_bytes()) for path in source_paths}
        with tempfile.TemporaryDirectory() as temporary, \
                mock.patch("subprocess.run", side_effect=AssertionError("no command execution")), \
                mock.patch("subprocess.Popen", side_effect=AssertionError("no process execution")), \
                mock.patch("socket.create_connection", side_effect=AssertionError("no network")):
            result = inventory.build_inventory(REPO, Path(temporary).resolve() / "missing")
        self.assertEqual(len(result["excluded_accessions"]), 23)
        self.assertEqual(result["counts"]["control_accessions"], 22)
        self.assertEqual(result["counts"]["control_file_statuses"], {"missing": 88})
        self.assertFalse(result["cache_scope"]["ignore_rules_applied"])
        self.assertEqual(result["cache_scope"]["other_locations"], "not_searched")
        self.assertEqual(result["onesar"]["archive"]["status"], "byte_match")
        subjects = {row["subject_id"]: row for row in result["onesar"]["subjects"]}
        self.assertEqual(len(subjects), 6)
        self.assertEqual({row["status"] for row in subjects.values()}, {"byte_match"})
        self.assertEqual(subjects["starting_model"]["role"], "principal_starting_model")
        self.assertEqual(subjects["packaged_round4_final_model"]["role"], "packaged_round4_refinement_output")
        self.assertEqual(subjects["retained_round5_model"]["role"], "retained_round5_intermediate_coordinate_model")
        self.assertEqual(subjects["retained_round6_model"]["role"], "retained_round6_intermediate_coordinate_model")
        self.assertEqual(subjects["original_input_mtz"]["role"], "original_input_reflection_mtz")
        self.assertEqual(subjects["deposited_reference_model"]["role"], "deposited_reference_only")
        self.assertNotEqual(subjects["starting_model"]["observed_sha256"],
                            subjects["deposited_reference_model"]["observed_sha256"])
        self.assertEqual(result["onesar"]["observed_round7_status"], "absent_from_verified_archive")
        self.assertFalse(result["onesar"]["extracted_to_disk"])
        self.assertEqual(result["readiness"], inventory.READINESS)
        self.assertEqual({str(path): inventory.digest(path.read_bytes()) for path in source_paths}, before)

    def test_pinned_source_mutation_refuses_and_output_never_overwrites(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            path = root / inventory.DEV_PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(b"{}\n")
            output = root / "new-inventory"
            with self.assertRaisesRegex(ValueError, "pinned source unavailable or changed"):
                inventory.write_inventory(root, root / "missing", output)
            failure = (output / "failure.json").read_bytes()
            with self.assertRaisesRegex(ValueError, "output already exists"):
                inventory.write_inventory(root, root / "missing", output)
            self.assertEqual((output / "failure.json").read_bytes(), failure)
            self.assertEqual(path.read_bytes(), b"{}\n")
            with self.assertRaisesRegex(ValueError, "parent traversal"):
                inventory.write_inventory(root, root / "missing", root / ".." / "outside")


if __name__ == "__main__":
    unittest.main()
