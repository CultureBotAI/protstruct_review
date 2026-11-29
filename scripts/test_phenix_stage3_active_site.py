#!/usr/bin/env python3
"""Bounded hermetic unit tests for the Stage 3 active-site parent atom inventory foundation (U11 / D5a)."""

from __future__ import annotations

import copy
from fractions import Fraction
import importlib
from pathlib import Path
import struct
import sys
from typing import Any
import unittest

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from checkmymetal_local import CANONICAL as CHECKMYMETAL_CANONICAL  # noqa: E402
from phenix_stage3_contracts import (  # noqa: E402
    REGISTRATION_STATUS,
    canonical_json_bytes,
    canonical_json_sha256,
    sha256_bytes,
    stamp_result_free_receipt,
)
import phenix_stage3_active_site as active_site_mod  # noqa: E402
from phenix_stage3_active_site import (  # noqa: E402
    ACTIVE_SITE_LOCAL_GEOMETRY_RECEIPT_SCHEMA,
    ACTIVE_SITE_RESULT_FREE_REGISTRY_RECEIPT_SCHEMA,
    ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
    ACTIVE_SITE_SELECTION_RECEIPT_SCHEMA,
    ACTIVE_SITE_SUPPLIED_IMAGE_POPULATION_GEOMETRY_RECEIPT_SCHEMA,
    ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_RECEIPT_SCHEMA,
    ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_SCHEMA,
    ACTIVE_SITE_SYMMETRY_CONTEXT_RECEIPT_SCHEMA,
    ACTIVE_SITE_SYMMETRY_CONTEXT_SCHEMA,
    ACTIVE_SITE_TARGET_METADATA_RECEIPT_SCHEMA,
    ACTIVE_SITE_TARGET_METADATA_SCHEMA,
    ANOMALOUS_STATUS_AVAILABLE,
    ANOMALOUS_STATUS_UNAVAILABLE,
    BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
    BINARY64_DISPLAY_OVERFLOW_REASON,
    BINARY64_DISPLAY_STATUS_AVAILABLE,
    BINARY64_DISPLAY_STATUS_OVERFLOW,
    B_SHELL_STATUS_EMPTY,
    B_SHELL_STATUS_POPULATED,
    B_SHELL_STATUS_ZERO_DENOMINATOR,
    CANONICAL_METAL_ELEMENTS,
    CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE,
    CLASSIFICATION_STATUS_RESOLVED,
    CLASSIFICATION_STATUS_UNRESOLVED,
    COVERAGE_GAP_INCOMPLETE_IMAGE_RECEPTOR_BACKBONE,
    COVERAGE_GAP_INCOMPLETE_IMAGE_RESIDUE_HEAVY_CENTROID,
    COVERAGE_GAP_UNVERIFIED_10A_RECEPTOR_FRAME_SYMMETRY,
    GEMMI_OP_DEN,
    GEMMI_VERSION_PIN,
    INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
    INVENTORY_CLASSIFICATION_RECEIPT_SCHEMA,
    INVENTORY_COMPLETENESS_UNASSESSED,
    INVENTORY_COMPLETENESS_VERIFIED_PDB,
    INVENTORY_SOURCE_MODE_SOURCE_ATTESTED,
    INVENTORY_SOURCE_MODE_VERIFIED_PDB,
    LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY,
    LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES,
    LOCAL_GEOMETRY_STATUS_COVERAGE_GAP,
    LOCAL_GEOMETRY_STATUS_DERIVED,
    MAP_RADIUS_BRANCH_AT_OR_ABOVE_2A,
    MAP_RADIUS_BRANCH_BELOW_2A,
    METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED,
    METAL_ANCHOR_CONFORMER_STATUS_ELIGIBLE,
    METAL_ANCHOR_CONFORMER_STATUS_EXCLUDED_SECONDARY_U07,
    METAL_PROFILE_STATUS_CANONICAL,
    METAL_PROFILE_STATUS_UNSUPPORTED,
    METAL_SITE_GEOMETRY_STATUS_DERIVED,
    METAL_SITE_GEOMETRY_STATUS_UNAVAILABLE_SECONDARY_ANCHOR,
    PARENT_ATOM_INVENTORY_SCHEMA,
    PARSER_CONVENTION_SHA256,
    PDB_RECORD_CATEGORY_ATOM,
    PDB_RECORD_CATEGORY_NONWATER_HETATM,
    PDB_RECORD_CATEGORY_WATER_HETATM,
    POPULATION_COORDINATE_SOURCE_ASU_PARENT,
    POPULATION_COORDINATE_SOURCE_SUPPLIED_IMAGE,
    POPULATION_IMAGE_EXCLUSION_OUTSIDE_5A_CUTOFF,
    RECORD_CATEGORY_SCOPE_PROXY,
    RECEPTOR_FRAME_STATUS_COINCIDENT_RANK_0,
    RECEPTOR_FRAME_STATUS_COLLINEAR_RANK_1,
    RECEPTOR_FRAME_STATUS_INSUFFICIENT_COUNT,
    RECEPTOR_FRAME_STATUS_NOT_APPLICABLE_NO_LIGAND,
    RECEPTOR_FRAME_STATUS_USABLE,
    REGISTRY_STATUS_RESULT_FREE_RECORDED,
    SELECTION_STATUS_RESOLVED,
    SELECTION_STATUS_UNRESOLVED,
    STANDALONE_LIGAND_STATUS_UNASSESSED,
    SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
    SUPPLIED_SYMMETRY_IMAGES_COORDINATE_AUTHORITY,
    SUPPLIED_SYMMETRY_IMAGES_STATUS_VALIDATED,
    SUPPORTED_SYMMETRY_COORDINATE_SETTINGS,
    SYMMETRY_BASIS_CONVENTION_STANDARD,
    SYMMETRY_CONTEXT_ARITHMETIC_MODEL,
    SYMMETRY_CONTEXT_STATUS_VALIDATED,
    SYMMETRY_COORDINATE_SETTING_STANDARD,
    SYMMETRY_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
    SYMMETRY_IMAGE_TRANSFORM_SEQUENCE_ID,
    SYMMETRY_ORIGIN_CONVENTION_STANDARD,
    U11_FIXED_SELECTION_PARAMETERS,
    U11_PARENT_INVENTORY_POLICY_SHA256,
    U11_UNRESOLVED_CONVENTION_SLOTS,
    build_active_site_result_free_registry,
    build_active_site_supplied_symmetry_images_document,
    build_active_site_symmetry_context_document,
    build_source_attested_atom_inventory_record,
    classify_parent_atom_inventory,
    derive_active_site_local_geometry,
    derive_active_site_result_free_registry,
    derive_active_site_supplied_image_population_geometry,
    derive_active_site_supplied_symmetry_images,
    derive_parent_atom_inventory_from_pdb_bytes,
    derive_symmetry_image_cartesian_coordinates,
    ieee754_binary32_as_float,
    ieee754_binary64,
    validate_active_site_result_free_registry_contract,
    validate_active_site_selection_contract,
    validate_active_site_supplied_image_population_geometry_contract,
    validate_active_site_supplied_symmetry_images_contract,
    validate_active_site_symmetry_context_contract,
    validate_active_site_target_metadata_contract,
    validate_atom_identity_key,
    validate_atom_identity_selector,
    validate_inventory_atom_record,
    validate_residue_identity_selector,
    verify_active_site_local_geometry_record,
    verify_active_site_result_free_registry_record,
    verify_active_site_supplied_image_population_geometry_record,
    verify_active_site_supplied_symmetry_images_record,
    verify_active_site_symmetry_context_record,
    verify_parent_atom_inventory_record,
    verify_supplied_atom_inventory_against_parent_pdb,
)


def _pdb_line(
    *,
    record_type: str,
    serial: int,
    atom_name: str,
    altloc: str = "",
    resname: str,
    chain_id: str = "A",
    resseq: int,
    icode: str = "",
    x: float,
    y: float,
    z: float,
    occupancy: float = 1.00,
    b_iso: float = 20.00,
    element: str,
) -> str:
    """Format an exact 78-column PDB ATOM/HETATM coordinate card."""
    if len(atom_name) < 4 and len(element.strip()) == 1:
        atom_col = f" {atom_name:<3s}"
    else:
        atom_col = f"{atom_name:<4s}"[:4]
    alt_col = altloc if altloc else " "
    chain_col = chain_id if chain_id else " "
    icode_col = icode if icode else " "
    return (
        f"{record_type:<6s}"
        f"{serial:>5d}"
        f" "
        f"{atom_col}"
        f"{alt_col:1s}"
        f"{resname:>3s}"
        f" "
        f"{chain_col:1s}"
        f"{resseq:>4d}"
        f"{icode_col:1s}"
        f"   "
        f"{x:8.3f}"
        f"{y:8.3f}"
        f"{z:8.3f}"
        f"{occupancy:6.2f}"
        f"{b_iso:6.2f}"
        f"          "
        f"{element:>2s}"
    )


def _build_positive_12_atom_pdb_bytes() -> bytes:
    """Build an owned 12-atom PDB (5 ALA + TER serial 6 + 6 LIG + 1 ZN) with non-exact binary32 B/occupancy."""
    lines = [
        _pdb_line(
            record_type="ATOM",
            serial=1,
            atom_name="N",
            resname="ALA",
            chain_id="A",
            resseq=10,
            x=1.250,
            y=2.500,
            z=3.750,
            occupancy=1.00,
            b_iso=43.65,
            element="N",
        ),
        _pdb_line(
            record_type="ATOM",
            serial=2,
            atom_name="CA",
            resname="ALA",
            chain_id="A",
            resseq=10,
            x=2.350,
            y=2.500,
            z=3.750,
            occupancy=1.00,
            b_iso=66.66,
            element="C",
        ),
        _pdb_line(
            record_type="ATOM",
            serial=3,
            atom_name="C",
            resname="ALA",
            chain_id="A",
            resseq=10,
            x=3.100,
            y=3.800,
            z=3.750,
            occupancy=1.00,
            b_iso=100.01,
            element="C",
        ),
        _pdb_line(
            record_type="ATOM",
            serial=4,
            atom_name="O",
            resname="ALA",
            chain_id="A",
            resseq=10,
            x=2.600,
            y=4.900,
            z=3.750,
            occupancy=0.55,
            b_iso=400.12,
            element="O",
        ),
        _pdb_line(
            record_type="ATOM",
            serial=5,
            atom_name="CB",
            resname="ALA",
            chain_id="A",
            resseq=10,
            x=2.950,
            y=1.400,
            z=2.850,
            occupancy=0.45,
            b_iso=24.30,
            element="C",
        ),
        "TER       6      ALA A  10",
        _pdb_line(
            record_type="HETATM",
            serial=7,
            atom_name="C1",
            resname="LIG",
            chain_id="A",
            resseq=101,
            x=10.100,
            y=11.200,
            z=12.300,
            occupancy=0.85,
            b_iso=43.65,
            element="C",
        ),
        _pdb_line(
            record_type="HETATM",
            serial=8,
            atom_name="C2",
            resname="LIG",
            chain_id="A",
            resseq=101,
            x=11.500,
            y=11.200,
            z=12.300,
            occupancy=0.85,
            b_iso=66.66,
            element="C",
        ),
        _pdb_line(
            record_type="HETATM",
            serial=9,
            atom_name="C3",
            resname="LIG",
            chain_id="A",
            resseq=101,
            x=12.200,
            y=12.400,
            z=12.300,
            occupancy=0.85,
            b_iso=100.01,
            element="C",
        ),
        _pdb_line(
            record_type="HETATM",
            serial=10,
            atom_name="N4",
            resname="LIG",
            chain_id="A",
            resseq=101,
            x=11.500,
            y=13.600,
            z=12.300,
            occupancy=0.85,
            b_iso=400.12,
            element="N",
        ),
        _pdb_line(
            record_type="HETATM",
            serial=11,
            atom_name="O5",
            resname="LIG",
            chain_id="A",
            resseq=101,
            x=10.100,
            y=13.600,
            z=12.300,
            occupancy=0.85,
            b_iso=31.15,
            element="O",
        ),
        _pdb_line(
            record_type="HETATM",
            serial=12,
            atom_name="S6",
            resname="LIG",
            chain_id="A",
            resseq=101,
            x=9.400,
            y=12.400,
            z=12.300,
            occupancy=0.85,
            b_iso=29.95,
            element="S",
        ),
        _pdb_line(
            record_type="HETATM",
            serial=13,
            atom_name="ZN",
            resname="ZN",
            chain_id="A",
            resseq=201,
            x=5.000,
            y=5.000,
            z=5.000,
            occupancy=1.00,
            b_iso=43.65,
            element="ZN",
        ),
        "END",
    ]
    return ("\n".join(lines) + "\n").encode("ascii")


def _build_polymer_mse_pdb_bytes() -> bytes:
    """Build an owned SEQRES/MODRES ALA-MSE-ALA PDB with in-chain HETATM MSE and no internal TER."""
    lines = [
        "SEQRES   1 A    3  ALA MSE ALA",
        "MODRES 0000 MSE A    2  MET  SELENOMETHIONINE",
        "ATOM      1   CA ALA A   1       1.000   2.000   3.000  1.00 20.00           C",
        "HETATM    2    N MSE A   2       1.000   2.000   3.000  1.00 20.00           N",
        "HETATM    3   CA MSE A   2       1.000   2.000   3.000  1.00 20.00           C",
        "HETATM    4    C MSE A   2       1.000   2.000   3.000  1.00 20.00           C",
        "HETATM    5    O MSE A   2       1.000   2.000   3.000  1.00 20.00           O",
        "HETATM    6   CB MSE A   2       1.000   2.000   3.000  1.00 20.00           C",
        "HETATM    7   CG MSE A   2       1.000   2.000   3.000  1.00 20.00           C",
        "HETATM    8   SE MSE A   2       1.000   2.000   3.000  1.00 20.00          Se",
        "HETATM    9   CE MSE A   2       1.000   2.000   3.000  1.00 20.00           C",
        "ATOM     10   CA ALA A   3       1.000   2.000   3.000  1.00 20.00           C",
        "TER",
        "END",
    ]
    return ("\n".join(lines) + "\n").encode("ascii")


def _rehash_truncated_inventory_record(
    base_record: dict[str, Any],
    *,
    kept_atoms: list[dict[str, Any]],
) -> dict[str, Any]:
    """Recompute population summaries and canonical inventory_sha256 over a truncated atom list."""
    mutated = copy.deepcopy(base_record)
    mutated.pop("inventory_sha256", None)
    summary = active_site_mod._summarize_inventory_populations(kept_atoms)
    mutated.update(summary)
    mutated["atoms"] = copy.deepcopy(kept_atoms)
    stamped = stamp_result_free_receipt(mutated)
    stamped["inventory_sha256"] = canonical_json_sha256(stamped)
    return stamp_result_free_receipt(stamped)


class TestStage3ActiveSiteInventoryFoundation(unittest.TestCase):
    """Hermetic tests for the Stage 3 parent-bound atom inventory foundation."""

    def test_direct_sibling_import_without_repo_root_on_sys_path(self) -> None:
        repo_root = str(_SCRIPTS_DIR.parent)
        scripts_dir = str(_SCRIPTS_DIR)
        saved_sys_path = list(sys.path)
        saved_scripts_pkg = sys.modules.get("scripts")
        saved_scripts_contracts = sys.modules.get("scripts.phenix_stage3_contracts")
        try:
            sys.path[:] = [
                p for p in sys.path if str(Path(p).resolve()) != repo_root
            ]
            if scripts_dir not in sys.path:
                sys.path.insert(0, scripts_dir)
            sys.modules.pop("scripts", None)
            sys.modules.pop("scripts.phenix_stage3_contracts", None)
            reloaded = importlib.reload(active_site_mod)
            self.assertEqual(
                reloaded.PARENT_ATOM_INVENTORY_SCHEMA,
                PARENT_ATOM_INVENTORY_SCHEMA,
            )
            self.assertEqual(
                reloaded.PARSER_CONVENTION_ID,
                "gemmi_pdb_strict_line_ieee754_record_proxy_v3",
            )
        finally:
            sys.path[:] = saved_sys_path
            if saved_scripts_pkg is not None:
                sys.modules["scripts"] = saved_scripts_pkg
            if saved_scripts_contracts is not None:
                sys.modules["scripts.phenix_stage3_contracts"] = saved_scripts_contracts

    def test_positive_12_atom_pdb_non_exact_binary32_b_and_occupancy_retains_raw_values(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        expected_parent_sha = sha256_bytes(pdb_bytes)

        for raw_val in (43.65, 66.66, 100.01, 400.12, 0.55, 0.45, 0.85):
            f32_val = struct.unpack("<f", struct.pack("<f", raw_val))[0]
            self.assertNotEqual(f32_val, raw_val)
            self.assertEqual(ieee754_binary32_as_float(raw_val), f32_val)
            self.assertEqual(ieee754_binary64(raw_val), raw_val)

        inventory = derive_parent_atom_inventory_from_pdb_bytes(
            pdb_bytes,
            model_format="pdb",
            expected_parent_model_sha256=expected_parent_sha,
            expected_policy_contract_sha256=U11_PARENT_INVENTORY_POLICY_SHA256,
            expected_parser_convention_sha256=PARSER_CONVENTION_SHA256,
        )

        self.assertEqual(inventory["schema"], PARENT_ATOM_INVENTORY_SCHEMA)
        self.assertEqual(inventory["parent_model_sha256"], expected_parent_sha)
        self.assertEqual(
            inventory["inventory_source_mode"], INVENTORY_SOURCE_MODE_VERIFIED_PDB
        )
        self.assertEqual(
            inventory["inventory_completeness_status"],
            INVENTORY_COMPLETENESS_VERIFIED_PDB,
        )
        self.assertTrue(inventory["parent_bytes_verified"])
        self.assertFalse(inventory["completeness_claim_prohibited"])
        self.assertEqual(
            inventory["record_category_scope"], RECORD_CATEGORY_SCOPE_PROXY
        )
        self.assertEqual(
            inventory["biological_classification_status"],
            BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
        )
        self.assertFalse(inventory["biological_coverage_verified"])
        self.assertFalse(inventory["prefreeze_ready"])
        self.assertEqual(inventory["atom_count"], 12)
        self.assertEqual(inventory["heavy_atom_count"], 12)
        self.assertEqual(inventory["hydrogen_or_deuterium_atom_count"], 0)
        self.assertEqual(inventory["atom_record_residue_count"], 1)
        self.assertEqual(inventory["water_hetatm_residue_count"], 0)
        self.assertEqual(inventory["nonwater_hetatm_residue_count"], 2)
        self.assertEqual(inventory["modeled_metal_atom_count"], 1)

        self.assertEqual(inventory["registration_status"], REGISTRATION_STATUS)
        self.assertFalse(inventory["held_out_enrolled"])
        self.assertFalse(inventory["frozen_result_free"])
        self.assertFalse(inventory["execution_authorized"])
        self.assertFalse(inventory["outcomes_included"])
        self.assertIsNone(inventory["selected_identifier"])

        atoms_by_name = {
            (a["resname"], a["atom_name"]): a for a in inventory["atoms"]
        }
        self.assertEqual(atoms_by_name[("ALA", "N")]["b_iso"], 43.65)
        self.assertEqual(
            atoms_by_name[("ALA", "N")]["pdb_record_category"],
            PDB_RECORD_CATEGORY_ATOM,
        )
        self.assertIsNone(
            atoms_by_name[("ALA", "N")]["biological_polymer_membership"]
        )
        self.assertNotIn("is_polymer", atoms_by_name[("ALA", "N")])
        self.assertNotIn("residue_class", atoms_by_name[("ALA", "N")])
        self.assertEqual(atoms_by_name[("ALA", "CA")]["b_iso"], 66.66)
        self.assertEqual(atoms_by_name[("ALA", "C")]["b_iso"], 100.01)
        self.assertEqual(atoms_by_name[("ALA", "O")]["b_iso"], 400.12)
        self.assertEqual(atoms_by_name[("ALA", "O")]["occupancy"], 0.55)
        self.assertEqual(atoms_by_name[("ALA", "CB")]["occupancy"], 0.45)
        self.assertEqual(atoms_by_name[("LIG", "C1")]["occupancy"], 0.85)
        self.assertEqual(
            atoms_by_name[("LIG", "C1")]["pdb_record_category"],
            PDB_RECORD_CATEGORY_NONWATER_HETATM,
        )
        self.assertEqual(atoms_by_name[("ZN", "ZN")]["b_iso"], 43.65)
        self.assertEqual(inventory["modeled_metal_atoms"][0]["b_iso"], 43.65)
        self.assertEqual(inventory["modeled_metal_atoms"][0]["element"], "Zn")

        verified = verify_parent_atom_inventory_record(
            inventory,
            parent_model_bytes=pdb_bytes,
            require_parent_bytes_verified=True,
        )
        self.assertEqual(verified, inventory)

        replayed_from_mapping = verify_supplied_atom_inventory_against_parent_pdb(
            inventory,
            parent_model_bytes=pdb_bytes,
            expected_parent_model_sha256=expected_parent_sha,
        )
        self.assertEqual(replayed_from_mapping, inventory)

        replayed_from_sequence = verify_supplied_atom_inventory_against_parent_pdb(
            inventory["atoms"],
            parent_model_bytes=pdb_bytes,
            expected_parent_model_sha256=expected_parent_sha,
        )
        self.assertEqual(replayed_from_sequence, inventory)

    def test_seqres_modres_mse_in_chain_hetatm_retained_with_unassessed_biological_classification(
        self,
    ) -> None:
        mse_pdb_bytes = _build_polymer_mse_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(mse_pdb_bytes)

        self.assertEqual(inv["atom_count"], 10)
        self.assertEqual(inv["heavy_atom_count"], 10)
        self.assertEqual(inv["atom_record_residue_count"], 2)
        self.assertEqual(inv["water_hetatm_residue_count"], 0)
        self.assertEqual(inv["nonwater_hetatm_residue_count"], 1)
        self.assertEqual(
            inv["record_category_scope"], RECORD_CATEGORY_SCOPE_PROXY
        )
        self.assertEqual(
            inv["biological_classification_status"],
            BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
        )
        self.assertFalse(inv["biological_coverage_verified"])
        self.assertFalse(inv["prefreeze_ready"])

        mse_atoms = [a for a in inv["atoms"] if a["resname"] == "MSE"]
        self.assertEqual(len(mse_atoms), 8)
        for atom in mse_atoms:
            self.assertEqual(atom["record_type"], "HETATM")
            self.assertEqual(
                atom["pdb_record_category"], PDB_RECORD_CATEGORY_NONWATER_HETATM
            )
            self.assertEqual(
                atom["biological_classification_status"],
                BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
            )
            self.assertIsNone(atom["biological_polymer_membership"])
            self.assertNotIn("is_polymer", atom)
            self.assertNotIn("residue_class", atom)

        se_atoms = [a for a in mse_atoms if a["atom_name"] == "SE"]
        self.assertEqual(len(se_atoms), 1)
        self.assertEqual(se_atoms[0]["element"], "Se")
        self.assertFalse(se_atoms[0]["is_metal"])
        self.assertFalse(se_atoms[0]["is_hydrogen"])

        self.assertEqual(len(inv["nonwater_hetatm_residues"]), 1)
        mse_res_summary = inv["nonwater_hetatm_residues"][0]
        self.assertEqual(mse_res_summary["resname"], "MSE")
        self.assertEqual(mse_res_summary["unique_heavy_atom_count"], 8)
        self.assertEqual(
            mse_res_summary["pdb_record_category"],
            PDB_RECORD_CATEGORY_NONWATER_HETATM,
        )
        self.assertEqual(
            mse_res_summary["biological_classification_status"],
            BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
        )
        self.assertIsNone(mse_res_summary["biological_polymer_membership"])
        self.assertEqual(
            mse_res_summary["standalone_ligand_status"],
            STANDALONE_LIGAND_STATUS_UNASSESSED,
        )

    def test_multiple_models_blank_keys_icodes_altlocs_h_d_two_metals_same_name_distinct_identity(
        self,
    ) -> None:
        lines = [
            "MODEL        1",
            _pdb_line(
                record_type="ATOM",
                serial=1,
                atom_name="CA",
                altloc="A",
                resname="GLY",
                chain_id="",
                resseq=1,
                icode="A",
                x=0.000,
                y=0.000,
                z=0.000,
                occupancy=0.60,
                b_iso=43.65,
                element="C",
            ),
            _pdb_line(
                record_type="ATOM",
                serial=2,
                atom_name="CA",
                altloc="B",
                resname="GLY",
                chain_id="",
                resseq=1,
                icode="A",
                x=0.150,
                y=0.000,
                z=0.000,
                occupancy=0.40,
                b_iso=66.66,
                element="C",
            ),
            _pdb_line(
                record_type="ATOM",
                serial=3,
                atom_name="HA2",
                altloc="",
                resname="GLY",
                chain_id="",
                resseq=1,
                icode="A",
                x=0.900,
                y=0.400,
                z=0.000,
                occupancy=1.00,
                b_iso=20.00,
                element="H",
            ),
            _pdb_line(
                record_type="ATOM",
                serial=4,
                atom_name="DA3",
                altloc="",
                resname="GLY",
                chain_id="",
                resseq=1,
                icode="A",
                x=0.900,
                y=-0.400,
                z=0.000,
                occupancy=1.00,
                b_iso=20.00,
                element="D",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=5,
                atom_name="ZN",
                altloc="",
                resname="ZN",
                chain_id="A",
                resseq=301,
                icode="",
                x=4.000,
                y=4.000,
                z=4.000,
                occupancy=1.00,
                b_iso=100.01,
                element="ZN",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=6,
                atom_name="ZN",
                altloc="",
                resname="ZN",
                chain_id="A",
                resseq=302,
                icode="",
                x=8.000,
                y=8.000,
                z=8.000,
                occupancy=1.00,
                b_iso=400.12,
                element="ZN",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=7,
                atom_name="O",
                altloc="",
                resname="HOH",
                chain_id="A",
                resseq=401,
                icode="",
                x=6.000,
                y=6.000,
                z=6.000,
                occupancy=1.00,
                b_iso=30.00,
                element="O",
            ),
            "ENDMDL",
            "MODEL        2",
            _pdb_line(
                record_type="ATOM",
                serial=8,
                atom_name="CA",
                altloc="",
                resname="GLY",
                chain_id="B",
                resseq=1,
                icode="",
                x=1.000,
                y=1.000,
                z=1.000,
                occupancy=1.00,
                b_iso=22.50,
                element="C",
            ),
            "ENDMDL",
            "END",
        ]
        pdb_bytes = ("\n".join(lines) + "\n").encode("ascii")
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)

        self.assertEqual(inv["model_numbers"], [1, 2])
        self.assertEqual(inv["atom_count"], 8)
        self.assertEqual(inv["heavy_atom_count"], 6)
        self.assertEqual(inv["hydrogen_or_deuterium_atom_count"], 2)
        self.assertEqual(inv["atom_record_residue_count"], 2)
        self.assertEqual(inv["water_hetatm_residue_count"], 1)
        self.assertEqual(inv["nonwater_hetatm_residue_count"], 2)
        self.assertEqual(inv["modeled_metal_atom_count"], 2)
        self.assertEqual(
            inv["altloc_summary"],
            {
                "has_alternate_conformers": True,
                "observed_nonblank_altlocs": ["A", "B"],
                "altloc_residue_count": 1,
            },
        )

        water_atoms = [a for a in inv["atoms"] if a["resname"] == "HOH"]
        self.assertEqual(len(water_atoms), 1)
        self.assertEqual(
            water_atoms[0]["pdb_record_category"],
            PDB_RECORD_CATEGORY_WATER_HETATM,
        )

        elements = {(a["atom_name"], a["element"], a["is_hydrogen"]) for a in inv["atoms"]}
        self.assertIn(("HA2", "H", True), elements)
        self.assertIn(("DA3", "D", True), elements)

        metal_keys = [
            tuple(m["atom_identity_key"]) for m in inv["modeled_metal_atoms"]
        ]
        self.assertEqual(
            metal_keys,
            [
                (1, "A", 301, "", "ZN", "ZN", ""),
                (1, "A", 302, "", "ZN", "ZN", ""),
            ],
        )

    def test_whole_ligand_and_whole_metal_deletion_rejected_even_when_rehashed(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        full_inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)

        no_ligand_atoms = [
            a for a in full_inv["atoms"] if a["resname"] != "LIG"
        ]
        self.assertEqual(len(no_ligand_atoms), 6)
        rehashed_no_ligand = _rehash_truncated_inventory_record(
            full_inv,
            kept_atoms=no_ligand_atoms,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"missing_atom_count=6.*LIG",
        ):
            verify_supplied_atom_inventory_against_parent_pdb(
                rehashed_no_ligand,
                parent_model_bytes=pdb_bytes,
            )
        with self.assertRaisesRegex(
            ValueError,
            r"inventory_sha256 mismatch",
        ):
            verify_parent_atom_inventory_record(
                rehashed_no_ligand,
                parent_model_bytes=pdb_bytes,
                require_parent_bytes_verified=True,
            )

        no_metal_atoms = [
            a for a in full_inv["atoms"] if a["resname"] != "ZN"
        ]
        self.assertEqual(len(no_metal_atoms), 11)
        rehashed_no_metal = _rehash_truncated_inventory_record(
            full_inv,
            kept_atoms=no_metal_atoms,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"missing_atom_count=1.*ZN",
        ):
            verify_supplied_atom_inventory_against_parent_pdb(
                rehashed_no_metal,
                parent_model_bytes=pdb_bytes,
            )

    def test_changed_atom_sub_micro_mutation_and_redundant_coordinates_mismatch_rejected(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        full_inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)

        mutated_atoms = copy.deepcopy(full_inv["atoms"])
        orig_b = mutated_atoms[0]["b_iso"]
        self.assertEqual(mutated_atoms[0]["atom_name"], "C")
        self.assertEqual(orig_b, 100.01)
        mutated_atoms[0]["b_iso"] = orig_b + 1e-9

        with self.assertRaisesRegex(ValueError, r"Atom attribute mismatch"):
            verify_supplied_atom_inventory_against_parent_pdb(
                mutated_atoms,
                parent_model_bytes=pdb_bytes,
            )

        rehashed_mutated = _rehash_truncated_inventory_record(
            full_inv,
            kept_atoms=mutated_atoms,
        )
        with self.assertRaisesRegex(ValueError, r"Atom attribute mismatch"):
            verify_supplied_atom_inventory_against_parent_pdb(
                rehashed_mutated,
                parent_model_bytes=pdb_bytes,
            )

        bad_coord_atom = copy.deepcopy(full_inv["atoms"][0])
        bad_coord_atom["coordinates"] = [
            bad_coord_atom["x"] + 1e-9,
            bad_coord_atom["y"],
            bad_coord_atom["z"],
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"coordinates .* disagrees with x/y/z .* under exact IEEE-754 binary64 equality",
        ):
            validate_inventory_atom_record(bad_coord_atom)

    def test_duplicate_key_missing_element_nonfinite_and_unsupported_formats_rejected(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        full_inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)

        for unsupported_fmt in ("mmcif", "cif", "mmjson", "mtz"):
            with self.assertRaisesRegex(
                ValueError, r"only 'pdb' is supported"
            ):
                derive_parent_atom_inventory_from_pdb_bytes(
                    pdb_bytes, model_format=unsupported_fmt
                )

        mmcif_bytes = (
            b"data_test\nloop_\n_atom_site.id\n_atom_site.Cartn_x\n1 1.0\n"
        )
        with self.assertRaisesRegex(ValueError, r"mmCIF/CIF syntax"):
            derive_parent_atom_inventory_from_pdb_bytes(
                mmcif_bytes, model_format="pdb"
            )

        dup_line = _pdb_line(
            record_type="ATOM",
            serial=1,
            atom_name="N",
            resname="ALA",
            chain_id="A",
            resseq=10,
            x=1.0,
            y=2.0,
            z=3.0,
            occupancy=1.0,
            b_iso=20.0,
            element="N",
        )
        dup_pdb = (dup_line + "\n" + dup_line + "\nEND\n").encode("ascii")
        with self.assertRaisesRegex(
            ValueError, r"Duplicate/colliding atom identity"
        ):
            derive_parent_atom_inventory_from_pdb_bytes(dup_pdb)

        missing_elem_pdb = (dup_line[:76] + "  \nEND\n").encode("ascii")
        with self.assertRaisesRegex(
            ValueError, r"missing explicit PDB element symbol"
        ):
            derive_parent_atom_inventory_from_pdb_bytes(missing_elem_pdb)

        for ter_card in ("TER", "TER       2      ALA A   1"):
            discontinuous_chain_pdb = (
                _pdb_line(
                    record_type="ATOM",
                    serial=1,
                    atom_name="CA",
                    resname="ALA",
                    chain_id="A",
                    resseq=1,
                    x=1.0,
                    y=1.0,
                    z=1.0,
                    element="C",
                )
                + f"\n{ter_card}\n"
                + _pdb_line(
                    record_type="ATOM",
                    serial=3,
                    atom_name="CA",
                    resname="ALA",
                    chain_id="A",
                    resseq=2,
                    x=4.0,
                    y=1.0,
                    z=1.0,
                    element="C",
                )
                + "\nEND\n"
            ).encode("ascii")
            with self.assertRaisesRegex(
                ValueError, r"Duplicate polymer/ATOM chain part"
            ):
                derive_parent_atom_inventory_from_pdb_bytes(
                    discontinuous_chain_pdb
                )

        reappearing_chain_pdb = (
            _pdb_line(
                record_type="ATOM",
                serial=1,
                atom_name="CA",
                resname="ALA",
                chain_id="A",
                resseq=1,
                x=1.0,
                y=1.0,
                z=1.0,
                element="C",
            )
            + "\nTER       2      ALA A   1\n"
            + _pdb_line(
                record_type="ATOM",
                serial=3,
                atom_name="CA",
                resname="ALA",
                chain_id="B",
                resseq=1,
                x=4.0,
                y=1.0,
                z=1.0,
                element="C",
            )
            + "\nTER\n"
            + _pdb_line(
                record_type="HETATM",
                serial=4,
                atom_name="ZN",
                resname="ZN",
                chain_id="A",
                resseq=101,
                x=5.0,
                y=5.0,
                z=5.0,
                element="ZN",
            )
            + "\nEND\n"
        ).encode("ascii")
        with self.assertRaisesRegex(
            ValueError, r"Discontinuous duplicate chain_id"
        ):
            derive_parent_atom_inventory_from_pdb_bytes(reappearing_chain_pdb)

        valid_two_chain_ter_pdb = (
            _pdb_line(
                record_type="ATOM",
                serial=1,
                atom_name="CA",
                resname="ALA",
                chain_id="A",
                resseq=1,
                x=1.0,
                y=1.0,
                z=1.0,
                element="C",
            )
            + "\nTER       2      ALA A   1\n"
            + _pdb_line(
                record_type="ATOM",
                serial=3,
                atom_name="CA",
                resname="GLY",
                chain_id="B",
                resseq=1,
                x=4.0,
                y=1.0,
                z=1.0,
                element="C",
            )
            + "\nTER\n"
            + _pdb_line(
                record_type="HETATM",
                serial=4,
                atom_name="ZN",
                resname="ZN",
                chain_id="B",
                resseq=201,
                x=6.0,
                y=6.0,
                z=6.0,
                element="ZN",
            )
            + "\nEND\n"
        ).encode("ascii")
        valid_two_chain_inv = derive_parent_atom_inventory_from_pdb_bytes(
            valid_two_chain_ter_pdb
        )
        self.assertEqual(valid_two_chain_inv["atom_count"], 3)
        self.assertEqual(valid_two_chain_inv["atom_record_residue_count"], 2)
        self.assertEqual(valid_two_chain_inv["modeled_metal_atom_count"], 1)

        for bad_num in (float("nan"), float("inf"), float("-inf"), True):
            bad_atom = copy.deepcopy(full_inv["atoms"][0])
            bad_atom["b_iso"] = bad_num
            with self.assertRaises(ValueError):
                validate_inventory_atom_record(bad_atom)

    def test_claimed_verified_without_parent_bytes_and_source_attested_completeness_guard(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        full_inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)

        with self.assertRaisesRegex(
            ValueError,
            r"Cannot verify a 'verified_from_parent_pdb_bytes' claim without supplying parent_model_bytes",
        ):
            verify_parent_atom_inventory_record(
                full_inv,
                parent_model_bytes=None,
                require_parent_bytes_verified=True,
            )

        downgraded = verify_parent_atom_inventory_record(
            full_inv,
            parent_model_bytes=None,
            require_parent_bytes_verified=False,
        )
        self.assertEqual(
            downgraded["inventory_source_mode"],
            INVENTORY_SOURCE_MODE_SOURCE_ATTESTED,
        )
        self.assertEqual(
            downgraded["inventory_completeness_status"],
            INVENTORY_COMPLETENESS_UNASSESSED,
        )
        self.assertFalse(downgraded["parent_bytes_verified"])
        self.assertTrue(downgraded["completeness_claim_prohibited"])
        self.assertEqual(
            downgraded["biological_classification_status"],
            BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
        )
        self.assertFalse(downgraded["biological_coverage_verified"])
        self.assertFalse(downgraded["prefreeze_ready"])

        attested = build_source_attested_atom_inventory_record(
            full_inv["atoms"],
            parent_model_sha256=full_inv["parent_model_sha256"],
            model_format="pdb",
            attestation_note="Caller-supplied atom list without raw PDB bytes.",
        )
        self.assertEqual(
            attested["inventory_completeness_status"],
            INVENTORY_COMPLETENESS_UNASSESSED,
        )
        self.assertFalse(attested["parent_bytes_verified"])
        self.assertTrue(attested["completeness_claim_prohibited"])
        self.assertEqual(
            attested["biological_classification_status"],
            BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
        )
        self.assertFalse(attested["biological_coverage_verified"])
        self.assertFalse(attested["prefreeze_ready"])

        with self.assertRaisesRegex(
            ValueError, r"source_attested_unassessed"
        ):
            verify_parent_atom_inventory_record(
                attested,
                parent_model_bytes=None,
                require_parent_bytes_verified=True,
            )

    def test_forged_status_provider_and_biological_claims_rejected_across_all_admission_surfaces(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        full_inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        clean_atom = copy.deepcopy(full_inv["atoms"][0])

        self.assertEqual(
            validate_inventory_atom_record(clean_atom),
            clean_atom,
        )

        forged_patches: list[dict[str, Any]] = [
            {"execution_authorized": True},
            {"frozen_result_free": True},
            {"held_out_enrolled": True},
            {"outcomes_included": True},
            {"sequence_fold_dedup_verified": True},
            {"registration_status": "frozen_result_free"},
            {"selected_identifier": "phenix-agent-v1"},
            {"selected_provider": "anthropic"},
            {"selected_model": "claude"},
            {"is_polymer": False},
            {"is_polymer": True},
            {"residue_class": "nonwater_heterogen"},
            {"residue_class": "polymer"},
            {"is_ligand": True},
            {"is_standalone_ligand": True},
            {"biological_role": "polymer"},
            {"biological_polymer_membership": False},
            {"biological_polymer_membership": True},
            {"biological_classification_status": "polymer"},
            {"standalone_ligand_status": "standalone_ligand"},
            {"record_category_scope": "biological_fact"},
            {"biological_coverage_verified": True},
            {"prefreeze_ready": True},
            {"nested_meta": {"execution_authorized": True}},
            {"nested_meta": [{"selected_identifier": "forged-id"}]},
            {"nested_meta": {"is_polymer": False}},
            {"nested_meta": [{"biological_coverage_verified": True}]},
        ]

        for patch in forged_patches:
            forged_atom = copy.deepcopy(clean_atom)
            forged_atom.update(copy.deepcopy(patch))

            with self.assertRaises(ValueError):
                validate_atom_identity_key(forged_atom)

            with self.assertRaises(ValueError):
                validate_inventory_atom_record(forged_atom)

            forged_atom_list = copy.deepcopy(full_inv["atoms"])
            forged_atom_list[0].update(copy.deepcopy(patch))

            with self.assertRaises(ValueError):
                build_source_attested_atom_inventory_record(
                    forged_atom_list,
                    parent_model_sha256=full_inv["parent_model_sha256"],
                    model_format="pdb",
                    attestation_note="Forged status test.",
                )

            with self.assertRaises(ValueError):
                verify_supplied_atom_inventory_against_parent_pdb(
                    forged_atom_list,
                    parent_model_bytes=pdb_bytes,
                )

            forged_inv_map = copy.deepcopy(full_inv)
            forged_inv_map["atoms"] = forged_atom_list
            with self.assertRaises(ValueError):
                verify_supplied_atom_inventory_against_parent_pdb(
                    forged_inv_map,
                    parent_model_bytes=pdb_bytes,
                )

            with self.assertRaises(ValueError):
                verify_parent_atom_inventory_record(
                    forged_inv_map,
                    parent_model_bytes=pdb_bytes,
                )

    def test_input_immutability(self) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        full_inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)

        atom_in = copy.deepcopy(full_inv["atoms"][0])
        atom_snapshot = copy.deepcopy(atom_in)
        _ = validate_atom_identity_key(atom_in)
        _ = validate_inventory_atom_record(atom_in)
        self.assertEqual(atom_in, atom_snapshot)

        atoms_seq_in = copy.deepcopy(full_inv["atoms"])
        atoms_seq_snapshot = copy.deepcopy(atoms_seq_in)
        _ = build_source_attested_atom_inventory_record(
            atoms_seq_in,
            parent_model_sha256=full_inv["parent_model_sha256"],
            model_format="pdb",
            attestation_note="Immutability test.",
        )
        _ = verify_supplied_atom_inventory_against_parent_pdb(
            atoms_seq_in,
            parent_model_bytes=pdb_bytes,
        )
        self.assertEqual(atoms_seq_in, atoms_seq_snapshot)

        inv_map_in = copy.deepcopy(full_inv)
        inv_map_snapshot = copy.deepcopy(inv_map_in)
        _ = verify_parent_atom_inventory_record(
            inv_map_in,
            parent_model_bytes=pdb_bytes,
        )
        _ = verify_supplied_atom_inventory_against_parent_pdb(
            inv_map_in,
            parent_model_bytes=pdb_bytes,
        )
        self.assertEqual(inv_map_in, inv_map_snapshot)


def _build_classification_and_metals_pdb_bytes() -> bytes:
    """Build an owned synthetic PDB covering polymer, MSE, 6-heavy ligand, 5-heavy+2H, buffer, cryo, water, and metals."""
    lines: list[str] = [
        # Polymer residue ALA 10 (N, CA, C, O)
        _pdb_line(
            record_type="ATOM",
            serial=1,
            atom_name="N",
            resname="ALA",
            chain_id="A",
            resseq=10,
            x=1.0,
            y=1.0,
            z=1.0,
            occupancy=1.0,
            b_iso=20.0,
            element="N",
        ),
        _pdb_line(
            record_type="ATOM",
            serial=2,
            atom_name="CA",
            resname="ALA",
            chain_id="A",
            resseq=10,
            x=2.0,
            y=1.0,
            z=1.0,
            occupancy=1.0,
            b_iso=20.0,
            element="C",
        ),
        # In-chain modified polymer HETATM MSE 11 (CA, SE)
        _pdb_line(
            record_type="HETATM",
            serial=3,
            atom_name="CA",
            resname="MSE",
            chain_id="A",
            resseq=11,
            x=3.0,
            y=1.0,
            z=1.0,
            occupancy=1.0,
            b_iso=21.0,
            element="C",
        ),
        _pdb_line(
            record_type="HETATM",
            serial=4,
            atom_name="SE",
            resname="MSE",
            chain_id="A",
            resseq=11,
            x=3.5,
            y=1.5,
            z=1.0,
            occupancy=1.0,
            b_iso=21.0,
            element="SE",
        ),
        # Polymer residue GLY 12
        _pdb_line(
            record_type="ATOM",
            serial=5,
            atom_name="CA",
            resname="GLY",
            chain_id="A",
            resseq=12,
            x=4.0,
            y=1.0,
            z=1.0,
            occupancy=1.0,
            b_iso=22.0,
            element="C",
        ),
        "TER       6      GLY A  12",
    ]
    serial = 7
    # Standalone ligand LIG 101 with 6 unique non-H heavy atoms + 1 H atom
    for idx, (aname, elem) in enumerate(
        (
            ("C1", "C"),
            ("C2", "C"),
            ("C3", "C"),
            ("N4", "N"),
            ("O5", "O"),
            ("S6", "S"),
            ("H1", "H"),
        ),
        start=1,
    ):
        lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name=aname,
                resname="LIG",
                chain_id="A",
                resseq=101,
                x=10.0 + idx,
                y=10.0,
                z=10.0,
                occupancy=1.0,
                b_iso=25.0,
                element=elem,
            )
        )
        serial += 1

    # Small heterogen SM5 102 with 5 unique non-H heavy atoms + 2 H atoms (total 7 atoms, heavy = 5)
    for idx, (aname, elem) in enumerate(
        (
            ("C1", "C"),
            ("C2", "C"),
            ("C3", "C"),
            ("N4", "N"),
            ("O5", "O"),
            ("H1", "H"),
            ("H2", "H"),
        ),
        start=1,
    ):
        lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name=aname,
                resname="SM5",
                chain_id="A",
                resseq=102,
                x=20.0 + idx,
                y=20.0,
                z=20.0,
                occupancy=1.0,
                b_iso=26.0,
                element=elem,
            )
        )
        serial += 1

    # Crystallization buffer TRS 103 with 8 unique heavy atoms
    for idx in range(1, 9):
        lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name=f"C{idx}",
                resname="TRS",
                chain_id="A",
                resseq=103,
                x=30.0 + idx,
                y=30.0,
                z=30.0,
                occupancy=1.0,
                b_iso=28.0,
                element="C",
            )
        )
        serial += 1

    # Cryoprotectant GOL 104 with 6 unique heavy atoms
    for idx, (aname, elem) in enumerate(
        (
            ("C1", "C"),
            ("O1", "O"),
            ("C2", "C"),
            ("O2", "O"),
            ("C3", "C"),
            ("O3", "O"),
        ),
        start=1,
    ):
        lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name=aname,
                resname="GOL",
                chain_id="A",
                resseq=104,
                x=40.0 + idx,
                y=40.0,
                z=40.0,
                occupancy=1.0,
                b_iso=29.0,
                element=elem,
            )
        )
        serial += 1

    # Duplicate ZN sites (ZN 201 and ZN 202) + remaining 6 canonical CheckMyMetal elements + unsupported CU 209 and CO 210
    metal_specs = (
        (201, "ZN", "ZN", "ZN"),
        (202, "ZN", "ZN", "ZN"),
        (203, "CA", "CA", "CA"),
        (204, "MG", "MG", "MG"),
        (205, "NA", "NA", "NA"),
        (206, "K", "K", "K"),
        (207, "MN", "MN", "MN"),
        (208, "FE", "FE", "FE"),
        (209, "CU", "CU", "CU"),
        (210, "CO", "CO", "CO"),
    )
    for resseq, resname, aname, elem in metal_specs:
        lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name=aname,
                resname=resname,
                chain_id="A",
                resseq=resseq,
                x=50.0 + (resseq - 200),
                y=50.0,
                z=50.0,
                occupancy=1.0,
                b_iso=30.0,
                element=elem,
            )
        )
        serial += 1

    # Water HOH 301
    lines.append(
        _pdb_line(
            record_type="HETATM",
            serial=serial,
            atom_name="O",
            resname="HOH",
            chain_id="A",
            resseq=301,
            x=60.0,
            y=60.0,
            z=60.0,
            occupancy=1.0,
            b_iso=35.0,
            element="O",
        )
    )
    lines.append("END")
    return ("\n".join(lines) + "\n").encode("ascii")


def _build_positive_12_atom_annotation_doc(
    inventory_record: dict[str, Any],
    *,
    target_id: str = "SYNTH_T01",
) -> dict[str, Any]:
    return {
        "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
        "contract_version": "1.0.0",
        "target_id": target_id,
        "parent_model_sha256": inventory_record["parent_model_sha256"],
        "inventory_sha256": inventory_record["inventory_sha256"],
        "review_citation": "Synthetic reviewed annotation fixture for Task 2002.",
        "synthetic_example_only": True,
        "polymer_attestation_citation": (
            "Reviewed synthetic chain A ALA 10 polymer attestation."
        ),
        "attested_polymer_residue_keys": [
            [1, "A", 10, "", "ALA"],
        ],
        "residue_annotations": [
            {
                "residue_key": [1, "A", 101, "", "LIG"],
                "classification": "standalone_ligand",
                "declared_unique_heavy_atom_count": 6,
                "expected_included": True,
                "atom_identity_keys": [
                    [1, "A", 101, "", "LIG", "C1", ""],
                    [1, "A", 101, "", "LIG", "C2", ""],
                    [1, "A", 101, "", "LIG", "C3", ""],
                    [1, "A", 101, "", "LIG", "N4", ""],
                    [1, "A", 101, "", "LIG", "O5", ""],
                    [1, "A", 101, "", "LIG", "S6", ""],
                ],
            },
            {
                "residue_key": [1, "A", 201, "", "ZN"],
                "classification": "metal_site",
                "declared_unique_heavy_atom_count": 1,
                "atom_identity_keys": [
                    [1, "A", 201, "", "ZN", "ZN", ""],
                ],
            },
        ],
    }


def _build_resolved_conventions() -> dict[str, str]:
    return {
        "ligand_centroid_convention": "unweighted_unique_heavy_atoms",
        "receptor_residue_distance_mode": "any_heavy_atom_within_cutoff",
        "distance_boundary_operator": "<=",
        "solvent_and_other_hetatm_eligibility_policy": "exclude_water_and_other_hetatm",
        "symmetry_mate_inclusion_policy": "asu_only",
        "altloc_conformer_selection_policy": (
            "retain_all_altlocs_with_u07_occ_max_tie_a_projection"
        ),
        "flexible_terminal_tail_policy": "reviewed_explicit_residue_selection",
        "catalytic_and_hetatm_classification_authority": (
            "reviewed_annotation_evidence_bound"
        ),
    }


def _build_positive_selection_doc(
    inventory_record: dict[str, Any],
    classification_record: dict[str, Any],
    *,
    target_id: str = "SYNTH_T01",
    parent_dataset_id: str = "SYNTH_T01_DS01",
    parent_mtz_sha256: str = "b" * 64,
    flexible_terminal_tail_residues: list[list[Any]] | None = None,
) -> dict[str, Any]:
    return {
        "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
        "contract_version": "1.0.0",
        "target_id": target_id,
        "parent_model_sha256": inventory_record["parent_model_sha256"],
        "inventory_sha256": inventory_record["inventory_sha256"],
        "annotation_document_sha256": classification_record[
            "annotation_document_sha256"
        ],
        "classification_contract_sha256": classification_record[
            "classification_contract_sha256"
        ],
        "parent_dataset_id": parent_dataset_id,
        "parent_mtz_sha256": parent_mtz_sha256,
        "synthetic_example_convention_only": True,
        "user_selected_for_future_trials": False,
        "u11_fixed_parameters": copy.deepcopy(U11_FIXED_SELECTION_PARAMETERS),
        "conventions": _build_resolved_conventions(),
        "flexible_terminal_tail_residues": (
            []
            if flexible_terminal_tail_residues is None
            else copy.deepcopy(flexible_terminal_tail_residues)
        ),
        "selected_ligand_residue_keys": [
            [1, "A", 101, "", "LIG"],
        ],
        "selected_metal_atom_keys": [
            [1, "A", 201, "", "ZN", "ZN", ""],
        ],
        "explicit_atom_selectors": [
            [1, "A", 10, "", "ALA", "CA", ""],
            [1, "A", 101, "", "LIG", "C1", ""],
            [1, "A", 201, "", "ZN", "ZN", ""],
        ],
    }


def _build_positive_target_metadata_doc(
    inventory_record: dict[str, Any],
    *,
    target_id: str = "SYNTH_T01",
    parent_dataset_id: str = "SYNTH_T01_DS01",
    parent_mtz_sha256: str = "b" * 64,
    d_min: float = 1.6,
    anomalous_status: str = ANOMALOUS_STATUS_AVAILABLE,
) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "schema": ACTIVE_SITE_TARGET_METADATA_SCHEMA,
        "contract_version": "1.0.0",
        "target_id": target_id,
        "parent_model_sha256": inventory_record["parent_model_sha256"],
        "inventory_sha256": inventory_record["inventory_sha256"],
        "parent_dataset_id": parent_dataset_id,
        "parent_mtz_sha256": parent_mtz_sha256,
        "d_min": d_min,
        "dataset_d_min": d_min,
        "model_header_d_min": d_min,
        "anomalous_status": anomalous_status,
    }
    if anomalous_status == ANOMALOUS_STATUS_AVAILABLE:
        doc["wavelength_a"] = 0.9792
        doc["anomalous_array_evidence"] = {
            "target_id": target_id,
            "dataset_id": parent_dataset_id,
            "mtz_sha256": parent_mtz_sha256,
            "anomalous_column_labels": ["I(+)", "SIGI(+)", "I(-)", "SIGI(-)"],
            "anomalous_evidence_sha256": "c" * 64,
        }
    else:
        doc["wavelength_a"] = 0.9792
        doc["unavailable_reason"] = (
            "Merged amplitudes F/SIGF only; Friedel Bijvoet pair arrays absent in parent MTZ."
        )
    return doc


class TestStage3ActiveSiteSelectionAndMetadataContracts(unittest.TestCase):
    """Hermetic unit tests for Task 2002 classification, selection, and target metadata contracts."""

    def _assert_result_free_invariants(self, receipt: dict[str, Any]) -> None:
        self.assertEqual(receipt["registration_status"], REGISTRATION_STATUS)
        self.assertFalse(receipt["held_out_enrolled"])
        self.assertFalse(receipt["frozen_result_free"])
        self.assertFalse(receipt["execution_authorized"])
        self.assertFalse(receipt["outcomes_included"])
        self.assertIsNone(receipt["selected_identifier"])
        self.assertFalse(receipt["prefreeze_ready"])

    def test_positive_fully_pinned_synthetic_classification_selection_and_metadata_contracts(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)

        ann_doc = _build_positive_12_atom_annotation_doc(inv)
        ann_bytes = canonical_json_bytes(ann_doc)
        ann_sha = sha256_bytes(ann_bytes)

        cls_rec = classify_parent_atom_inventory(
            inv,
            ann_bytes,
            parent_model_bytes=pdb_bytes,
            expected_annotation_document_sha256=ann_sha,
            expected_target_id="SYNTH_T01",
            expected_parent_model_sha256=inv["parent_model_sha256"],
            expected_inventory_sha256=inv["inventory_sha256"],
        )
        self._assert_result_free_invariants(cls_rec)
        self.assertEqual(cls_rec["schema"], INVENTORY_CLASSIFICATION_RECEIPT_SCHEMA)
        self.assertEqual(
            cls_rec["classification_status"], CLASSIFICATION_STATUS_RESOLVED
        )
        self.assertTrue(cls_rec["all_nonwater_hetatm_classified"])
        self.assertEqual(
            cls_rec["classification_authority_scope"],
            CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE,
        )
        self.assertFalse(cls_rec["biological_truth_independently_verified"])
        self.assertEqual(cls_rec["selected_ligand_count"], 1)
        self.assertEqual(
            cls_rec["selected_ligand_residues"][0]["residue_identity_key"],
            [1, "A", 101, "", "LIG"],
        )
        self.assertEqual(cls_rec["modeled_metal_site_count"], 1)
        self.assertEqual(
            cls_rec["modeled_metal_sites"][0]["atom_identity_key"],
            [1, "A", 201, "", "ZN", "ZN", ""],
        )
        self.assertEqual(
            cls_rec["modeled_metal_sites"][0]["profile_status"],
            METAL_PROFILE_STATUS_CANONICAL,
        )

        # Verify mapping input produces identical classification_contract_sha256.
        cls_from_map = classify_parent_atom_inventory(
            inv,
            ann_doc,
            parent_model_bytes=pdb_bytes,
            expected_annotation_document_sha256=ann_sha,
            expected_classification_contract_sha256=cls_rec[
                "classification_contract_sha256"
            ],
        )
        self.assertEqual(cls_from_map, cls_rec)

        # Positive selection contract with explicit empty tail [] and with polymer tail [1, "A", 10, "", "ALA"].
        for tail_list in ([], [[1, "A", 10, "", "ALA"]]):
            sel_doc = _build_positive_selection_doc(
                inv,
                cls_rec,
                flexible_terminal_tail_residues=tail_list,
            )
            sel_bytes = canonical_json_bytes(sel_doc)
            sel_sha = sha256_bytes(sel_bytes)

            sel_rec = validate_active_site_selection_contract(
                sel_bytes,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_bytes,
                parent_model_bytes=pdb_bytes,
                require_resolved=True,
                expected_selection_document_sha256=sel_sha,
                expected_classification_contract_sha256=cls_rec[
                    "classification_contract_sha256"
                ],
                expected_annotation_document_sha256=ann_sha,
                expected_target_id="SYNTH_T01",
                expected_parent_model_sha256=inv["parent_model_sha256"],
                expected_inventory_sha256=inv["inventory_sha256"],
                expected_parent_dataset_id="SYNTH_T01_DS01",
                expected_parent_mtz_sha256="b" * 64,
            )
            self._assert_result_free_invariants(sel_rec)
            self.assertEqual(sel_rec["schema"], ACTIVE_SITE_SELECTION_RECEIPT_SCHEMA)
            self.assertEqual(sel_rec["selection_status"], SELECTION_STATUS_RESOLVED)
            self.assertTrue(sel_rec["selection_complete"])
            self.assertTrue(sel_rec["all_conventions_resolved"])
            self.assertTrue(sel_rec["synthetic_example_convention_only"])
            self.assertFalse(sel_rec["user_selected_for_future_trials"])
            self.assertEqual(sel_rec["unresolved_conventions"], [])
            self.assertEqual(sel_rec["unresolved_convention_reasons"], {})
            self.assertEqual(
                sel_rec["flexible_terminal_tail_residues"],
                tail_list,
            )
            self.assertEqual(
                sel_rec["selected_ligand_residue_keys"],
                [[1, "A", 101, "", "LIG"]],
            )
            self.assertEqual(
                sel_rec["selected_metal_atom_keys"],
                [[1, "A", 201, "", "ZN", "ZN", ""]],
            )

            # Verify mapping input with expected_selection_contract_sha256 matches exactly.
            sel_from_map = validate_active_site_selection_contract(
                sel_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
                require_resolved=True,
                expected_selection_document_sha256=sel_sha,
                expected_selection_contract_sha256=sel_rec[
                    "selection_contract_sha256"
                ],
            )
            self.assertEqual(sel_from_map, sel_rec)

            # Positive target metadata contract bound to inventory + selection_contract_record.
            meta_doc = _build_positive_target_metadata_doc(inv, d_min=1.6)
            meta_bytes = canonical_json_bytes(meta_doc)
            meta_sha = sha256_bytes(meta_bytes)

            meta_rec = validate_active_site_target_metadata_contract(
                meta_bytes,
                inventory_record=inv,
                selection_contract_record=sel_rec,
                expected_target_metadata_sha256=meta_sha,
                expected_target_id="SYNTH_T01",
                expected_parent_model_sha256=inv["parent_model_sha256"],
                expected_inventory_sha256=inv["inventory_sha256"],
                expected_parent_dataset_id="SYNTH_T01_DS01",
                expected_parent_mtz_sha256="b" * 64,
                expected_d_min=1.6,
            )
            self._assert_result_free_invariants(meta_rec)
            self.assertEqual(
                meta_rec["schema"], ACTIVE_SITE_TARGET_METADATA_RECEIPT_SCHEMA
            )
            self.assertEqual(
                meta_rec["metadata_archive_verification_status"],
                METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED,
            )
            self.assertFalse(meta_rec["archive_truth_verified"])
            self.assertFalse(meta_rec["maps_computed"])
            self.assertFalse(meta_rec["anomalous_peaks_computed"])
            self.assertEqual(meta_rec["d_min"], 1.6)
            self.assertEqual(
                meta_rec["map_radius_branch"], MAP_RADIUS_BRANCH_BELOW_2A
            )
            self.assertEqual(meta_rec["atomic_map_limiting_radius_a"], 1.5)
            self.assertEqual(
                meta_rec["required_map_types"], ["2mFo-DFc", "mFo-DFc"]
            )
            self.assertEqual(
                meta_rec["anomalous_status"], ANOMALOUS_STATUS_AVAILABLE
            )

    def test_classification_fixtures_mse_heavy_counts_water_buffer_cryo_catalytic_and_metals(
        self,
    ) -> None:
        # 1. ALA-MSE-ALA fixture: modified polymer residue vs unannotated unresolved
        mse_pdb = _build_polymer_mse_pdb_bytes()
        mse_inv = derive_parent_atom_inventory_from_pdb_bytes(mse_pdb)

        unannotated_mse_doc = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_MSE",
            "parent_model_sha256": mse_inv["parent_model_sha256"],
            "inventory_sha256": mse_inv["inventory_sha256"],
            "review_citation": "MSE left unannotated to verify unresolved status.",
            "synthetic_example_only": True,
            "polymer_attestation_citation": (
                "Reviewed synthetic ALA 1 and ALA 3 polymer attestation."
            ),
            "attested_polymer_residue_keys": [
                [1, "A", 1, "", "ALA"],
                [1, "A", 3, "", "ALA"],
            ],
            "residue_annotations": [],
        }
        unres_mse_cls = classify_parent_atom_inventory(
            mse_inv,
            unannotated_mse_doc,
            parent_model_bytes=mse_pdb,
        )
        self.assertEqual(
            unres_mse_cls["classification_status"], CLASSIFICATION_STATUS_UNRESOLVED
        )
        self.assertTrue(unres_mse_cls["all_atom_records_classified"])
        self.assertFalse(unres_mse_cls["all_nonwater_hetatm_classified"])
        self.assertEqual(unres_mse_cls["unresolved_hetatm_count"], 1)

        annotated_mse_doc = copy.deepcopy(unannotated_mse_doc)
        annotated_mse_doc["residue_annotations"] = [
            {
                "residue_key": [1, "A", 2, "", "MSE"],
                "classification": "polymer_modified_residue",
                "declared_unique_heavy_atom_count": 8,
                "evidence_note": "In-chain selenomethionine per SEQRES/MODRES.",
            }
        ]
        res_mse_cls = classify_parent_atom_inventory(
            mse_inv,
            annotated_mse_doc,
            parent_model_bytes=mse_pdb,
        )
        self.assertEqual(
            res_mse_cls["classification_status"], CLASSIFICATION_STATUS_RESOLVED
        )
        self.assertEqual(res_mse_cls["polymer_residue_count"], 3)
        self.assertIn(
            [1, "A", 2, "", "MSE"], res_mse_cls["polymer_residue_keys"]
        )
        self.assertEqual(
            res_mse_cls["modified_polymer_hetatm_residue_keys"],
            [[1, "A", 2, "", "MSE"]],
        )
        self.assertEqual(res_mse_cls["selected_ligand_count"], 0)

        # 2. Comprehensive heterogen & metal fixture:
        # 6-heavy ligand, 5-heavy+2H heterogen, buffer (excluded vs catalytic override),
        # cryoprotectant (excluded vs catalytic override), duplicate ZN, 7 canonical metals,
        # and unsupported CU/CO metals.
        comp_pdb = _build_classification_and_metals_pdb_bytes()
        comp_inv = derive_parent_atom_inventory_from_pdb_bytes(comp_pdb)

        base_ann_doc: dict[str, Any] = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_COMP",
            "parent_model_sha256": comp_inv["parent_model_sha256"],
            "inventory_sha256": comp_inv["inventory_sha256"],
            "review_citation": "Reviewed synthetic multi-heterogen classification fixture.",
            "synthetic_example_only": True,
            "polymer_attestation_citation": (
                "Reviewed synthetic chain A ALA 10 and GLY 12 polymer attestation."
            ),
            "attested_polymer_residue_keys": [
                [1, "A", 10, "", "ALA"],
                [1, "A", 12, "", "GLY"],
            ],
            "residue_annotations": [
                {
                    "residue_key": [1, "A", 11, "", "MSE"],
                    "classification": "polymer_modified_residue",
                    "declared_unique_heavy_atom_count": 2,
                    "evidence_note": "Modified polymer residue in chain A.",
                },
                {
                    "residue_key": [1, "A", 101, "", "LIG"],
                    "classification": "standalone_ligand",
                    "declared_unique_heavy_atom_count": 6,
                    "expected_included": True,
                },
                {
                    "residue_key": [1, "A", 102, "", "SM5"],
                    "classification": "small_heterogen_below_6_heavy_atoms",
                    "declared_unique_heavy_atom_count": 5,
                },
                {
                    "residue_key": [1, "A", 103, "", "TRS"],
                    "classification": "crystallization_buffer",
                    "declared_unique_heavy_atom_count": 8,
                    "catalytic_override": False,
                },
                {
                    "residue_key": [1, "A", 104, "", "GOL"],
                    "classification": "cryoprotectant",
                    "declared_unique_heavy_atom_count": 6,
                    "catalytic_override": False,
                },
            ],
        }
        comp_cls = classify_parent_atom_inventory(
            comp_inv,
            base_ann_doc,
            parent_model_bytes=comp_pdb,
        )
        self.assertEqual(
            comp_cls["classification_status"], CLASSIFICATION_STATUS_RESOLVED
        )
        self.assertEqual(comp_cls["water_hetatm_residue_count"], 1)
        self.assertEqual(
            comp_cls["water_exclusion_reason"],
            "water_solvent_excluded_by_u11",
        )
        # Only LIG 101 is selected when TRS 103 and GOL 104 have catalytic_override=False.
        self.assertEqual(comp_cls["selected_ligand_count"], 1)
        self.assertEqual(
            comp_cls["selected_ligand_residues"][0]["residue_identity_key"],
            [1, "A", 101, "", "LIG"],
        )
        self.assertEqual(
            comp_cls["selected_ligand_residues"][0]["unique_heavy_atom_count"], 6
        )

        excluded_by_res = {
            tuple(r["residue_identity_key"]): r
            for r in comp_cls["excluded_nonwater_hetatm_residues"]
        }
        self.assertEqual(
            excluded_by_res[(1, "A", 102, "", "SM5")]["ligand_selection_status"],
            "excluded_below_6_heavy_atoms",
        )
        self.assertEqual(
            excluded_by_res[(1, "A", 102, "", "SM5")]["unique_heavy_atom_count"],
            5,
        )
        self.assertEqual(
            excluded_by_res[(1, "A", 103, "", "TRS")]["ligand_selection_status"],
            "excluded_crystallization_buffer",
        )
        self.assertEqual(
            excluded_by_res[(1, "A", 104, "", "GOL")]["ligand_selection_status"],
            "excluded_cryoprotectant",
        )

        # Verify all 10 modeled metal sites (2 duplicate ZN + 6 other canonical + Cu + Co)
        self.assertEqual(comp_cls["modeled_metal_site_count"], 10)
        self.assertEqual(
            set(CANONICAL_METAL_ELEMENTS),
            {"Ca", "Fe", "K", "Mg", "Mn", "Na", "Zn"},
        )
        metal_sites_by_resseq = {
            m["atom_identity_key"][2]: m for m in comp_cls["modeled_metal_sites"]
        }
        # Both ZN 201 and ZN 202 are retained with distinct identities
        self.assertIn(201, metal_sites_by_resseq)
        self.assertIn(202, metal_sites_by_resseq)
        self.assertNotEqual(
            metal_sites_by_resseq[201]["atom_identity_key"],
            metal_sites_by_resseq[202]["atom_identity_key"],
        )
        for resseq in range(201, 209):
            ms = metal_sites_by_resseq[resseq]
            elem = ms["element"]
            self.assertTrue(ms["canonical_element_supported"])
            self.assertEqual(ms["profile_status"], METAL_PROFILE_STATUS_CANONICAL)
            self.assertEqual(
                ms["canonical_profile"], CHECKMYMETAL_CANONICAL[elem]
            )
            self.assertEqual(ms["inner_sphere_cutoff_a"], 3.20)
        for unsupported_resseq, unsupported_elem in ((209, "Cu"), (210, "Co")):
            ms = metal_sites_by_resseq[unsupported_resseq]
            self.assertEqual(ms["element"], unsupported_elem)
            self.assertFalse(ms["canonical_element_supported"])
            self.assertEqual(
                ms["profile_status"], METAL_PROFILE_STATUS_UNSUPPORTED
            )
            self.assertIsNone(ms["canonical_profile"])

        # Catalytic override with both citation and sha256 includes TRS 103 and GOL 104.
        cat_ann_doc = copy.deepcopy(base_ann_doc)
        for entry in cat_ann_doc["residue_annotations"]:
            if entry["residue_key"][4] in ("TRS", "GOL"):
                entry["catalytic_override"] = True
                entry["catalytic_evidence_citation"] = (
                    "Active-site catalytic role documented in synthetic benchmark card."
                )
                entry["catalytic_evidence_sha256"] = "d" * 64
        cat_cls = classify_parent_atom_inventory(
            comp_inv,
            cat_ann_doc,
            parent_model_bytes=comp_pdb,
        )
        self.assertEqual(cat_cls["selected_ligand_count"], 3)
        selected_names = [
            r["residue_identity_key"][4]
            for r in cat_cls["selected_ligand_residues"]
        ]
        self.assertEqual(selected_names, ["LIG", "TRS", "GOL"])
        for r in cat_cls["selected_ligand_residues"]:
            if r["residue_identity_key"][4] in ("TRS", "GOL"):
                self.assertEqual(
                    r["catalytic_authority_scope"],
                    CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE,
                )

        # Catalytic override without proof fails closed.
        for missing_field in (
            "catalytic_evidence_citation",
            "catalytic_evidence_sha256",
        ):
            bad_cat_doc = copy.deepcopy(cat_ann_doc)
            for entry in bad_cat_doc["residue_annotations"]:
                if entry["residue_key"][4] == "TRS":
                    entry.pop(missing_field)
            with self.assertRaisesRegex(ValueError, missing_field):
                classify_parent_atom_inventory(
                    comp_inv,
                    bad_cat_doc,
                    parent_model_bytes=comp_pdb,
                )

        # 5-heavy-atom heterogen claiming expected_included=True fails closed.
        bad_5heavy_doc = copy.deepcopy(base_ann_doc)
        for entry in bad_5heavy_doc["residue_annotations"]:
            if entry["residue_key"][4] == "SM5":
                entry["classification"] = "standalone_ligand"
                entry["expected_included"] = True
        with self.assertRaisesRegex(ValueError, "unique_heavy_atom_count=5"):
            classify_parent_atom_inventory(
                comp_inv,
                bad_5heavy_doc,
                parent_model_bytes=comp_pdb,
            )

        # Water or standard ATOM residue in residue_annotations fails closed.
        bad_water_doc = copy.deepcopy(base_ann_doc)
        bad_water_doc["residue_annotations"].append(
            {
                "residue_key": [1, "A", 301, "", "HOH"],
                "classification": "standalone_ligand",
            }
        )
        with self.assertRaisesRegex(ValueError, "Water residue"):
            classify_parent_atom_inventory(
                comp_inv,
                bad_water_doc,
                parent_model_bytes=comp_pdb,
            )

        bad_atom_doc = copy.deepcopy(base_ann_doc)
        bad_atom_doc["residue_annotations"].append(
            {
                "residue_key": [1, "A", 10, "", "ALA"],
                "classification": "standalone_ligand",
                "evidence_note": "Contradicts attested polymer list.",
            }
        )
        with self.assertRaisesRegex(
            ValueError, "contradicts attested_polymer_residue_keys"
        ):
            classify_parent_atom_inventory(
                comp_inv,
                bad_atom_doc,
                parent_model_bytes=comp_pdb,
            )

    def test_unresolved_missing_and_unsupported_conventions_stay_blocked_and_fail_when_required(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = _build_positive_12_atom_annotation_doc(inv)
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )

        self.assertEqual(len(U11_UNRESOLVED_CONVENTION_SLOTS), 8)

        # 1. Missing convention slot -> selection_status="unresolved_blocked", selection_complete=False,
        # selected_ligand_residue_keys=None (never an empty complete selection).
        missing_slot_doc = _build_positive_selection_doc(inv, cls_rec)
        missing_slot_doc["conventions"].pop("ligand_centroid_convention")
        missing_rec = validate_active_site_selection_contract(
            missing_slot_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
            require_resolved=False,
        )
        self._assert_result_free_invariants(missing_rec)
        self.assertEqual(
            missing_rec["selection_status"], SELECTION_STATUS_UNRESOLVED
        )
        self.assertFalse(missing_rec["selection_complete"])
        self.assertFalse(missing_rec["all_conventions_resolved"])
        self.assertIn(
            "ligand_centroid_convention", missing_rec["unresolved_conventions"]
        )
        self.assertIsNone(missing_rec["selected_ligand_residue_keys"])
        self.assertIsNone(missing_rec["selected_metal_atom_keys"])

        with self.assertRaisesRegex(
            ValueError, "Active-site selection contract is unresolved"
        ):
            validate_active_site_selection_contract(
                missing_slot_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
                require_resolved=True,
            )

        # 2. Explicit "unresolved" convention with reason stays unresolved_blocked;
        # without reason raises ValueError.
        explicit_unres_doc = _build_positive_selection_doc(inv, cls_rec)
        explicit_unres_doc["conventions"]["receptor_residue_distance_mode"] = (
            "unresolved"
        )
        with self.assertRaisesRegex(
            ValueError, "unresolved_convention_reasons"
        ):
            validate_active_site_selection_contract(
                explicit_unres_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
            )

        explicit_unres_doc["unresolved_convention_reasons"] = {
            "receptor_residue_distance_mode": (
                "Awaiting pre-freeze user selection between any-heavy vs CA distance."
            )
        }
        explicit_unres_rec = validate_active_site_selection_contract(
            explicit_unres_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
        )
        self.assertEqual(
            explicit_unres_rec["selection_status"], SELECTION_STATUS_UNRESOLVED
        )
        self.assertFalse(explicit_unres_rec["selection_complete"])
        self.assertEqual(
            explicit_unres_rec["unresolved_conventions"],
            ["receptor_residue_distance_mode"],
        )

        # 3. Unsupported convention policy string stays unresolved_blocked (never silently resolved),
        # and claiming status='resolved' or selection_complete=True fails closed.
        unsupported_pol_doc = _build_positive_selection_doc(inv, cls_rec)
        unsupported_pol_doc["conventions"]["ligand_centroid_convention"] = (
            "mass_weighted_all_atoms_unsupported_v99"
        )
        unsupported_rec = validate_active_site_selection_contract(
            unsupported_pol_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
        )
        self.assertEqual(
            unsupported_rec["selection_status"], SELECTION_STATUS_UNRESOLVED
        )
        self.assertFalse(unsupported_rec["selection_complete"])
        self.assertEqual(
            unsupported_rec["conventions"]["ligand_centroid_convention"][
                "requested_unsupported_policy"
            ],
            "mass_weighted_all_atoms_unsupported_v99",
        )

        claiming_complete_doc = copy.deepcopy(unsupported_pol_doc)
        claiming_complete_doc["selection_complete"] = True
        with self.assertRaisesRegex(ValueError, "selection_complete"):
            validate_active_site_selection_contract(
                claiming_complete_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
            )

        # 4. Contradictory convention binding (supported policy + unresolved_reason) fails closed.
        contradictory_conv_doc = _build_positive_selection_doc(inv, cls_rec)
        contradictory_conv_doc["unresolved_convention_reasons"] = {
            "ligand_centroid_convention": "Should not be present when resolved."
        }
        with self.assertRaisesRegex(ValueError, "binds supported policy"):
            validate_active_site_selection_contract(
                contradictory_conv_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
            )

        # 5. Concrete convention binding with synthetic_example_convention_only=False fails closed.
        non_synth_doc = _build_positive_selection_doc(inv, cls_rec)
        non_synth_doc["synthetic_example_convention_only"] = False
        with self.assertRaisesRegex(
            ValueError, "synthetic_example_convention_only=True"
        ):
            validate_active_site_selection_contract(
                non_synth_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
            )

    def test_unknown_stale_and_partial_residue_atom_and_tail_selectors_fail_closed(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = _build_positive_12_atom_annotation_doc(inv)
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )

        # Partial selector helpers reject incomplete keys (first-match-by-resname is forbidden).
        with self.assertRaisesRegex(ValueError, "5-element"):
            validate_residue_identity_selector(["A", 101, "LIG"])
        with self.assertRaisesRegex(ValueError, "model_num"):
            validate_residue_identity_selector(
                {"chain_id": "A", "resseq": 101, "icode": "", "resname": "LIG"}
            )
        with self.assertRaisesRegex(ValueError, "7-element"):
            validate_atom_identity_selector([1, "A", 101, "", "LIG", "C1"])
        with self.assertRaisesRegex(ValueError, "altloc"):
            validate_atom_identity_selector(
                {
                    "model_num": 1,
                    "chain_id": "A",
                    "resseq": 101,
                    "icode": "",
                    "resname": "LIG",
                    "atom_name": "C1",
                }
            )

        # Unknown/stale tail residue fails closed.
        stale_tail_doc = _build_positive_selection_doc(
            inv,
            cls_rec,
            flexible_terminal_tail_residues=[[1, "A", 999, "", "ALA"]],
        )
        with self.assertRaisesRegex(
            ValueError, "unknown/stale residue .* not present in parent atom inventory"
        ):
            validate_active_site_selection_contract(
                stale_tail_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
            )

        # Non-polymer tail residue (e.g. LIG 101) fails closed.
        nonpoly_tail_doc = _build_positive_selection_doc(
            inv,
            cls_rec,
            flexible_terminal_tail_residues=[[1, "A", 101, "", "LIG"]],
        )
        with self.assertRaisesRegex(
            ValueError, "not a classified polymer residue"
        ):
            validate_active_site_selection_contract(
                nonpoly_tail_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
            )

        # Unknown/stale explicit atom selector fails closed.
        stale_atom_doc = _build_positive_selection_doc(inv, cls_rec)
        stale_atom_doc["explicit_atom_selectors"] = [
            [1, "A", 101, "", "LIG", "C99", ""]
        ]
        with self.assertRaisesRegex(
            ValueError, "unknown/stale atom .* not present in parent atom inventory"
        ):
            validate_active_site_selection_contract(
                stale_atom_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
            )

        # Unknown/stale residue in annotation_document fails closed.
        stale_ann_doc = copy.deepcopy(ann_doc)
        stale_ann_doc["residue_annotations"].append(
            {
                "residue_key": [1, "A", 888, "", "BOG"],
                "classification": "standalone_ligand",
            }
        )
        with self.assertRaisesRegex(
            ValueError, "unknown/stale residue .* not present"
        ):
            classify_parent_atom_inventory(
                inv, stale_ann_doc, parent_model_bytes=pdb_bytes
            )

    def test_modified_or_rehashed_documents_fail_against_unchanged_external_sha256_pins(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)

        ann_doc = _build_positive_12_atom_annotation_doc(inv)
        ann_sha = canonical_json_sha256(ann_doc)
        cls_rec = classify_parent_atom_inventory(
            inv,
            ann_doc,
            parent_model_bytes=pdb_bytes,
            expected_annotation_document_sha256=ann_sha,
        )
        cls_sha = cls_rec["classification_contract_sha256"]

        # Mutate annotation document and verify external pin rejects it even when internally consistent.
        tampered_ann = copy.deepcopy(ann_doc)
        tampered_ann["review_citation"] = "Tampered citation string."
        with self.assertRaisesRegex(
            ValueError, "expected_annotation_document_sha256 mismatch"
        ):
            classify_parent_atom_inventory(
                inv,
                tampered_ann,
                parent_model_bytes=pdb_bytes,
                expected_annotation_document_sha256=ann_sha,
            )
        with self.assertRaisesRegex(
            ValueError, "expected_classification_contract_sha256 mismatch"
        ):
            classify_parent_atom_inventory(
                inv,
                tampered_ann,
                parent_model_bytes=pdb_bytes,
                expected_classification_contract_sha256=cls_sha,
            )

        # Selection contract rejects modified/rehashed selection document against unchanged external pin.
        sel_doc = _build_positive_selection_doc(inv, cls_rec)
        sel_sha = canonical_json_sha256(sel_doc)
        sel_rec = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
            expected_selection_document_sha256=sel_sha,
        )
        sel_contract_sha = sel_rec["selection_contract_sha256"]

        tampered_sel = copy.deepcopy(sel_doc)
        tampered_sel["conventions"]["distance_boundary_operator"] = "<"
        with self.assertRaisesRegex(
            ValueError, "expected_selection_document_sha256 mismatch"
        ):
            validate_active_site_selection_contract(
                tampered_sel,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
                expected_selection_document_sha256=sel_sha,
            )
        with self.assertRaisesRegex(
            ValueError, "expected_selection_contract_sha256 mismatch"
        ):
            validate_active_site_selection_contract(
                tampered_sel,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
                expected_selection_contract_sha256=sel_contract_sha,
            )

        # Target metadata contract rejects modified/rehashed metadata against unchanged external pin.
        meta_doc = _build_positive_target_metadata_doc(inv, d_min=1.6)
        meta_sha = canonical_json_sha256(meta_doc)
        meta_rec = validate_active_site_target_metadata_contract(
            meta_doc,
            inventory_record=inv,
            selection_contract_record=sel_rec,
            expected_target_metadata_sha256=meta_sha,
        )
        meta_contract_sha = meta_rec["target_metadata_contract_sha256"]

        tampered_meta = copy.deepcopy(meta_doc)
        tampered_meta["wavelength_a"] = 1.5418
        with self.assertRaisesRegex(
            ValueError, "expected_target_metadata_sha256 mismatch"
        ):
            validate_active_site_target_metadata_contract(
                tampered_meta,
                inventory_record=inv,
                selection_contract_record=sel_rec,
                expected_target_metadata_sha256=meta_sha,
            )
        with self.assertRaisesRegex(
            ValueError, "expected_target_metadata_contract_sha256 mismatch"
        ):
            validate_active_site_target_metadata_contract(
                tampered_meta,
                inventory_record=inv,
                selection_contract_record=sel_rec,
                expected_target_metadata_contract_sha256=meta_contract_sha,
            )

    def test_selection_contract_source_replay_and_forged_receipt_defenses(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = _build_positive_12_atom_annotation_doc(inv)
        ann_bytes = canonical_json_bytes(ann_doc)
        ann_sha = sha256_bytes(ann_bytes)
        cls_rec = classify_parent_atom_inventory(
            inv,
            ann_bytes,
            parent_model_bytes=pdb_bytes,
            expected_annotation_document_sha256=ann_sha,
        )

        def _rehash_cls(mutated_cls: dict[str, Any]) -> dict[str, Any]:
            without_sha = {
                k: v
                for k, v in mutated_cls.items()
                if k != "classification_contract_sha256"
            }
            stamped = stamp_result_free_receipt(without_sha)
            stamped["classification_contract_sha256"] = canonical_json_sha256(
                stamped
            )
            return stamp_result_free_receipt(stamped)

        # 1. Honest annotation source replay (with annotation_document alone and with matching classification_record).
        sel_doc = _build_positive_selection_doc(inv, cls_rec)
        honest_from_ann_only = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            annotation_document=ann_bytes,
            parent_model_bytes=pdb_bytes,
            require_resolved=True,
            expected_annotation_document_sha256=ann_sha,
            expected_classification_contract_sha256=cls_rec[
                "classification_contract_sha256"
            ],
        )
        honest_with_cls = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=ann_bytes,
            parent_model_bytes=pdb_bytes,
            require_resolved=True,
            expected_annotation_document_sha256=ann_sha,
            expected_classification_contract_sha256=cls_rec[
                "classification_contract_sha256"
            ],
        )
        self.assertEqual(honest_from_ann_only, honest_with_cls)
        self.assertEqual(
            honest_with_cls["selection_status"], SELECTION_STATUS_RESOLVED
        )
        self.assertTrue(honest_with_cls["selection_complete"])
        self.assertEqual(
            honest_with_cls["selected_ligand_residue_keys"],
            [[1, "A", 101, "", "LIG"]],
        )
        self.assertEqual(
            honest_with_cls["selected_metal_atom_keys"],
            [[1, "A", 201, "", "ZN", "ZN", ""]],
        )

        # 2. Receipt-only path (annotation_document=None) on an untouched classification_record:
        # remains unresolved_blocked, sets selected_ligand_residue_keys/selected_metal_atom_keys=None,
        # and fails closed when require_resolved=True.
        receipt_only_rec = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=None,
            parent_model_bytes=pdb_bytes,
            require_resolved=False,
        )
        self._assert_result_free_invariants(receipt_only_rec)
        self.assertEqual(
            receipt_only_rec["selection_status"], SELECTION_STATUS_UNRESOLVED
        )
        self.assertFalse(receipt_only_rec["selection_complete"])
        self.assertFalse(receipt_only_rec["all_conventions_resolved"])
        self.assertEqual(
            receipt_only_rec["classification_status"],
            CLASSIFICATION_STATUS_UNRESOLVED,
        )
        self.assertIn(
            "catalytic_and_hetatm_classification_authority",
            receipt_only_rec["unresolved_conventions"],
        )
        self.assertIsNone(receipt_only_rec["selected_ligand_residue_keys"])
        self.assertIsNone(receipt_only_rec["selected_metal_atom_keys"])

        with self.assertRaisesRegex(
            ValueError,
            "Active-site selection contract is unresolved.*annotation_source_replayed=False",
        ):
            validate_active_site_selection_contract(
                sel_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=None,
                parent_model_bytes=pdb_bytes,
                require_resolved=True,
            )

        # 3. Rehashed whole-ligand + whole-metal omission in classification_record:
        # fails closed in both receipt-only and source-replay paths even when sel_doc omits optional selector lists.
        omitted_lig_and_metal_cls = copy.deepcopy(cls_rec)
        omitted_lig_and_metal_cls["nonwater_hetatm_classifications"] = []
        omitted_lig_and_metal_cls["selected_ligand_residues"] = []
        omitted_lig_and_metal_cls["selected_ligand_count"] = 0
        omitted_lig_and_metal_cls["modeled_metal_sites"] = []
        omitted_lig_and_metal_cls["modeled_metal_site_count"] = 0
        omitted_lig_and_metal_cls = _rehash_cls(omitted_lig_and_metal_cls)

        omitted_sel_doc = _build_positive_selection_doc(
            inv, omitted_lig_and_metal_cls
        )
        omitted_sel_doc.pop("selected_ligand_residue_keys", None)
        omitted_sel_doc.pop("selected_metal_atom_keys", None)

        for replay_ann in (None, ann_bytes):
            with self.assertRaisesRegex(
                ValueError,
                "modeled_metal_sites disagrees with verified parent inventory",
            ):
                validate_active_site_selection_contract(
                    omitted_sel_doc,
                    inventory_record=inv,
                    classification_record=omitted_lig_and_metal_cls,
                    annotation_document=replay_ann,
                    parent_model_bytes=pdb_bytes,
                    require_resolved=False,
                )

        # Rehashed selected_ligand_residues omission alone (keeping classification rows and metal sites intact) also fails closed.
        omitted_lig_only_cls = copy.deepcopy(cls_rec)
        omitted_lig_only_cls["selected_ligand_residues"] = []
        omitted_lig_only_cls["selected_ligand_count"] = 0
        omitted_lig_only_cls = _rehash_cls(omitted_lig_only_cls)
        omitted_lig_sel_doc = _build_positive_selection_doc(
            inv, omitted_lig_only_cls
        )
        omitted_lig_sel_doc.pop("selected_ligand_residue_keys", None)
        for replay_ann in (None, ann_bytes):
            with self.assertRaisesRegex(
                ValueError,
                "selected_ligand_residues disagrees with nonwater_hetatm_classifications",
            ):
                validate_active_site_selection_contract(
                    omitted_lig_sel_doc,
                    inventory_record=inv,
                    classification_record=omitted_lig_only_cls,
                    annotation_document=replay_ann,
                    parent_model_bytes=pdb_bytes,
                    require_resolved=False,
                )

        # Isolated whole-ligand omission (#1487): remove LIG 101's full classification row
        # and selected row/count while retaining every metal (modeled_metal_sites and ZN 201 row)
        # and other residue rows/counts, rehash, omit optional selector lists, and verify
        # both receipt-only and original-annotation replay reject at the parent coverage check.
        omitted_whole_lig_cls = copy.deepcopy(cls_rec)
        omitted_whole_lig_cls["nonwater_hetatm_classifications"] = [
            row
            for row in omitted_whole_lig_cls["nonwater_hetatm_classifications"]
            if row["residue_identity_key"] != [1, "A", 101, "", "LIG"]
        ]
        omitted_whole_lig_cls["selected_ligand_residues"] = []
        omitted_whole_lig_cls["selected_ligand_count"] = 0
        omitted_whole_lig_cls = _rehash_cls(omitted_whole_lig_cls)
        omitted_whole_lig_sel_doc = _build_positive_selection_doc(
            inv, omitted_whole_lig_cls
        )
        omitted_whole_lig_sel_doc.pop("selected_ligand_residue_keys", None)
        omitted_whole_lig_sel_doc.pop("selected_metal_atom_keys", None)
        for replay_ann in (None, ann_bytes):
            with self.assertRaisesRegex(
                ValueError,
                "nonwater_hetatm_classifications keys .* do not match verified parent inventory non-water HETATM residues",
            ):
                validate_active_site_selection_contract(
                    omitted_whole_lig_sel_doc,
                    inventory_record=inv,
                    classification_record=omitted_whole_lig_cls,
                    annotation_document=replay_ann,
                    parent_model_bytes=pdb_bytes,
                    require_resolved=False,
                )

        # 4. Fabricated non-parent selectors in classification_record (ligand, metal, and polymer)
        # fail closed even when sel_doc omits optional selector lists.
        fab_lig_cls = copy.deepcopy(cls_rec)
        fab_lig_entry = copy.deepcopy(
            fab_lig_cls["selected_ligand_residues"][0]
        )
        fab_lig_entry["residue_identity_key"] = [1, "Z", 999, "", "FAK"]
        fab_lig_cls["selected_ligand_residues"] = [fab_lig_entry]
        fab_lig_cls["nonwater_hetatm_classifications"][0] = fab_lig_entry
        fab_lig_cls = _rehash_cls(fab_lig_cls)
        fab_lig_sel_doc = _build_positive_selection_doc(inv, fab_lig_cls)
        fab_lig_sel_doc.pop("selected_ligand_residue_keys", None)
        with self.assertRaisesRegex(
            ValueError,
            "unknown/stale residue .* not present in parent atom inventory",
        ):
            validate_active_site_selection_contract(
                fab_lig_sel_doc,
                inventory_record=inv,
                classification_record=fab_lig_cls,
                annotation_document=None,
                parent_model_bytes=pdb_bytes,
                require_resolved=False,
            )

        fab_metal_cls = copy.deepcopy(cls_rec)
        fab_metal_entry = copy.deepcopy(fab_metal_cls["modeled_metal_sites"][0])
        fab_metal_entry["atom_identity_key"] = [
            1,
            "Z",
            998,
            "",
            "ZN",
            "ZN",
            "",
        ]
        fab_metal_entry["residue_identity_key"] = [1, "Z", 998, "", "ZN"]
        fab_metal_cls["modeled_metal_sites"] = [fab_metal_entry]
        fab_metal_cls = _rehash_cls(fab_metal_cls)
        fab_metal_sel_doc = _build_positive_selection_doc(inv, fab_metal_cls)
        fab_metal_sel_doc.pop("selected_metal_atom_keys", None)
        with self.assertRaisesRegex(
            ValueError,
            "unknown/stale atom .* not present in parent atom inventory",
        ):
            validate_active_site_selection_contract(
                fab_metal_sel_doc,
                inventory_record=inv,
                classification_record=fab_metal_cls,
                annotation_document=None,
                parent_model_bytes=pdb_bytes,
                require_resolved=False,
            )

        fab_poly_cls = copy.deepcopy(cls_rec)
        fab_poly_cls["polymer_residue_keys"].append([1, "Z", 997, "", "ALA"])
        fab_poly_cls["polymer_residue_count"] = len(
            fab_poly_cls["polymer_residue_keys"]
        )
        fab_poly_cls = _rehash_cls(fab_poly_cls)
        fab_poly_sel_doc = _build_positive_selection_doc(inv, fab_poly_cls)
        with self.assertRaisesRegex(
            ValueError,
            "unknown/stale residue .* not present in parent atom inventory",
        ):
            validate_active_site_selection_contract(
                fab_poly_sel_doc,
                inventory_record=inv,
                classification_record=fab_poly_cls,
                annotation_document=None,
                parent_model_bytes=pdb_bytes,
                require_resolved=False,
            )

        # 5. Unchanged original annotation_document_sha256 with altered receipt
        # (reclassifying LIG 101 as excluded crystallization_buffer so selected_ligand_residues=[]):
        # - In receipt-only path (even with expected_annotation_document_sha256=ann_sha and
        #   expected_classification_contract_sha256=forged_cls_sha), remains unresolved_blocked
        #   and fails require_resolved=True.
        # - In annotation source replay path with the original annotation_bytes, the exact same
        #   forged receipt is rejected by full derived-receipt comparison.
        forged_reclassified_cls = copy.deepcopy(cls_rec)
        self.assertEqual(
            forged_reclassified_cls["annotation_document_sha256"], ann_sha
        )
        lig_cls_entry = copy.deepcopy(
            forged_reclassified_cls["nonwater_hetatm_classifications"][0]
        )
        lig_cls_entry["classification"] = "crystallization_buffer"
        lig_cls_entry["catalytic_override"] = False
        lig_cls_entry["ligand_selection_status"] = (
            "excluded_crystallization_buffer"
        )
        lig_cls_entry["exclusion_reason"] = (
            "crystallization_buffer_excluded_without_catalytic_override"
        )
        forged_reclassified_cls["nonwater_hetatm_classifications"][0] = (
            lig_cls_entry
        )
        forged_reclassified_cls["selected_ligand_residues"] = []
        forged_reclassified_cls["selected_ligand_count"] = 0
        forged_reclassified_cls["excluded_nonwater_hetatm_residues"] = [
            lig_cls_entry
        ]
        forged_reclassified_cls["excluded_nonwater_hetatm_count"] = 1
        forged_reclassified_cls = _rehash_cls(forged_reclassified_cls)
        forged_cls_sha = forged_reclassified_cls[
            "classification_contract_sha256"
        ]

        forged_sel_doc = _build_positive_selection_doc(
            inv, forged_reclassified_cls
        )
        forged_sel_doc["selected_ligand_residue_keys"] = []

        forged_receipt_only = validate_active_site_selection_contract(
            forged_sel_doc,
            inventory_record=inv,
            classification_record=forged_reclassified_cls,
            annotation_document=None,
            parent_model_bytes=pdb_bytes,
            require_resolved=False,
            expected_annotation_document_sha256=ann_sha,
            expected_classification_contract_sha256=forged_cls_sha,
        )
        self.assertEqual(
            forged_receipt_only["selection_status"], SELECTION_STATUS_UNRESOLVED
        )
        self.assertFalse(forged_receipt_only["selection_complete"])
        self.assertIsNone(forged_receipt_only["selected_ligand_residue_keys"])
        self.assertIsNone(forged_receipt_only["selected_metal_atom_keys"])

        with self.assertRaisesRegex(
            ValueError,
            "Active-site selection contract is unresolved.*annotation_source_replayed=False",
        ):
            validate_active_site_selection_contract(
                forged_sel_doc,
                inventory_record=inv,
                classification_record=forged_reclassified_cls,
                annotation_document=None,
                parent_model_bytes=pdb_bytes,
                require_resolved=True,
                expected_annotation_document_sha256=ann_sha,
                expected_classification_contract_sha256=forged_cls_sha,
            )

        # 6. Exact same forged receipt rejected when replayed against original annotation_document bytes.
        with self.assertRaisesRegex(
            ValueError,
            "Supplied classification_record disagrees with recomputed annotation_document classification",
        ):
            validate_active_site_selection_contract(
                forged_sel_doc,
                inventory_record=inv,
                classification_record=forged_reclassified_cls,
                annotation_document=ann_bytes,
                parent_model_bytes=pdb_bytes,
                require_resolved=False,
                expected_annotation_document_sha256=ann_sha,
            )

    def test_target_metadata_binding_resolution_contradictions_map_radius_switch_and_anomalous_rules(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = _build_positive_12_atom_annotation_doc(inv)
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )
        sel_doc = _build_positive_selection_doc(inv, cls_rec)
        sel_rec = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
            require_resolved=True,
        )

        # 1. Different target/dataset/model/MTZ with identical numeric d_min=1.6 fails closed.
        wrong_target_meta = _build_positive_target_metadata_doc(
            inv, target_id="OTHER_TARGET_SAME_DMIN", d_min=1.6
        )
        with self.assertRaisesRegex(ValueError, "target_id"):
            validate_active_site_target_metadata_contract(
                wrong_target_meta,
                inventory_record=inv,
                selection_contract_record=sel_rec,
            )

        wrong_dataset_meta = _build_positive_target_metadata_doc(
            inv, parent_dataset_id="OTHER_DATASET_SAME_DMIN", d_min=1.6
        )
        with self.assertRaisesRegex(ValueError, "parent_dataset_id"):
            validate_active_site_target_metadata_contract(
                wrong_dataset_meta,
                inventory_record=inv,
                selection_contract_record=sel_rec,
            )

        wrong_mtz_meta = _build_positive_target_metadata_doc(
            inv, parent_mtz_sha256="e" * 64, d_min=1.6
        )
        with self.assertRaisesRegex(ValueError, "parent_mtz_sha256"):
            validate_active_site_target_metadata_contract(
                wrong_mtz_meta,
                inventory_record=inv,
                selection_contract_record=sel_rec,
            )

        wrong_model_meta = _build_positive_target_metadata_doc(inv, d_min=1.6)
        wrong_model_meta["parent_model_sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "parent_model_sha256"):
            validate_active_site_target_metadata_contract(
                wrong_model_meta,
                inventory_record=inv,
                selection_contract_record=sel_rec,
            )

        # 2. Metadata d_min=2.4 vs caller expected_d_min=1.6 or internal dataset_d_min=1.6 fails closed.
        meta_24 = _build_positive_target_metadata_doc(inv, d_min=2.4)
        with self.assertRaisesRegex(
            ValueError, "contradicts caller/dataset expected_d_min"
        ):
            validate_active_site_target_metadata_contract(
                meta_24,
                inventory_record=inv,
                selection_contract_record=sel_rec,
                expected_d_min=1.6,
            )

        contradictory_internal_dmin = _build_positive_target_metadata_doc(
            inv, d_min=2.4
        )
        contradictory_internal_dmin["dataset_d_min"] = 1.6
        with self.assertRaisesRegex(
            ValueError, "Contradictory resolution in target_metadata_document"
        ):
            validate_active_site_target_metadata_contract(
                contradictory_internal_dmin,
                inventory_record=inv,
                selection_contract_record=sel_rec,
            )

        # 3. 2.0 A map-radius switch:
        # < 2.0 A -> 1.5 A fixed; >= 2.0 A -> 0.75 * d_min (at 2.0 A equals 1.5 A; at 2.4 A equals 1.8 A).
        for d_val, exp_branch, exp_radius in (
            (1.6, MAP_RADIUS_BRANCH_BELOW_2A, 1.5),
            (1.999999, MAP_RADIUS_BRANCH_BELOW_2A, 1.5),
            (2.0, MAP_RADIUS_BRANCH_AT_OR_ABOVE_2A, 1.5),
            (2.4, MAP_RADIUS_BRANCH_AT_OR_ABOVE_2A, 1.8),
        ):
            m_doc = _build_positive_target_metadata_doc(inv, d_min=d_val)
            m_rec = validate_active_site_target_metadata_contract(
                m_doc,
                inventory_record=inv,
                selection_contract_record=sel_rec,
                expected_d_min=d_val,
            )
            self.assertEqual(m_rec["map_radius_branch"], exp_branch)
            self.assertAlmostEqual(
                m_rec["atomic_map_limiting_radius_a"], exp_radius, places=12
            )

        bad_radius_claim = _build_positive_target_metadata_doc(inv, d_min=2.4)
        bad_radius_claim["atomic_map_limiting_radius_a"] = 1.5
        with self.assertRaisesRegex(
            ValueError, "contradicts derived U11 radius"
        ):
            validate_active_site_target_metadata_contract(
                bad_radius_claim,
                inventory_record=inv,
                selection_contract_record=sel_rec,
            )

        # 4. Wavelength alone cannot establish anomalous_status="available";
        # "unavailable" requires unavailable_reason and forbids anomalous_array_evidence.
        wavelength_only_avail = _build_positive_target_metadata_doc(
            inv, d_min=1.6, anomalous_status=ANOMALOUS_STATUS_AVAILABLE
        )
        wavelength_only_avail.pop("anomalous_array_evidence")
        with self.assertRaisesRegex(
            ValueError, "wavelength_a alone is insufficient"
        ):
            validate_active_site_target_metadata_contract(
                wavelength_only_avail,
                inventory_record=inv,
                selection_contract_record=sel_rec,
            )

        unavail_doc = _build_positive_target_metadata_doc(
            inv, d_min=1.6, anomalous_status=ANOMALOUS_STATUS_UNAVAILABLE
        )
        unavail_rec = validate_active_site_target_metadata_contract(
            unavail_doc,
            inventory_record=inv,
            selection_contract_record=sel_rec,
        )
        self.assertEqual(
            unavail_rec["anomalous_status"], ANOMALOUS_STATUS_UNAVAILABLE
        )
        self.assertIsNone(unavail_rec["anomalous_array_evidence"])
        self.assertIsNotNone(unavail_rec["unavailable_reason"])

        unavail_no_reason = copy.deepcopy(unavail_doc)
        unavail_no_reason.pop("unavailable_reason")
        with self.assertRaisesRegex(ValueError, "unavailable_reason"):
            validate_active_site_target_metadata_contract(
                unavail_no_reason,
                inventory_record=inv,
                selection_contract_record=sel_rec,
            )

    def test_task_2002_validators_do_not_mutate_caller_inputs(self) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = _build_positive_12_atom_annotation_doc(inv)
        inv_snap = copy.deepcopy(inv)
        ann_snap = copy.deepcopy(ann_doc)

        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )
        self.assertEqual(inv, inv_snap)
        self.assertEqual(ann_doc, ann_snap)

        cls_snap = copy.deepcopy(cls_rec)
        sel_doc = _build_positive_selection_doc(inv, cls_rec)
        sel_snap = copy.deepcopy(sel_doc)
        sel_rec = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
            require_resolved=True,
        )
        self.assertEqual(cls_rec, cls_snap)
        self.assertEqual(ann_doc, ann_snap)
        self.assertEqual(sel_doc, sel_snap)

        sel_rec_snap = copy.deepcopy(sel_rec)
        meta_doc = _build_positive_target_metadata_doc(inv, d_min=2.0)
        meta_snap = copy.deepcopy(meta_doc)
        _ = validate_active_site_target_metadata_contract(
            meta_doc,
            inventory_record=inv,
            selection_contract_record=sel_rec,
        )
        self.assertEqual(sel_rec, sel_rec_snap)
        self.assertEqual(meta_doc, meta_snap)

    def test_issue_1488_multiatom_metal_complexes_and_monoatomic_metal_site_restriction(
        self,
    ) -> None:
        lines = [
            _pdb_line(
                record_type="ATOM",
                serial=1,
                atom_name="N",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=1.0,
                y=1.0,
                z=1.0,
                occupancy=1.0,
                b_iso=20.0,
                element="N",
            ),
            _pdb_line(
                record_type="ATOM",
                serial=2,
                atom_name="CA",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=2.0,
                y=1.0,
                z=1.0,
                occupancy=1.0,
                b_iso=20.0,
                element="C",
            ),
            "TER       3      ALA A  10",
        ]
        serial = 4
        # 6-heavy-atom metal-bearing complex HEM 301 (1 FE + 5 C/N/O atoms)
        for idx, (aname, elem) in enumerate(
            (
                ("FE", "FE"),
                ("C1", "C"),
                ("C2", "C"),
                ("C3", "C"),
                ("N1", "N"),
                ("O1", "O"),
            ),
            start=1,
        ):
            lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name=aname,
                    resname="HEM",
                    chain_id="A",
                    resseq=301,
                    x=10.0 + idx,
                    y=10.0,
                    z=10.0,
                    occupancy=1.0,
                    b_iso=22.0,
                    element=elem,
                )
            )
            serial += 1

        # 5-heavy-atom metal-bearing complex FES 302 (2 FE + 2 S + 1 C)
        for idx, (aname, elem) in enumerate(
            (
                ("FE1", "FE"),
                ("FE2", "FE"),
                ("S1", "S"),
                ("S2", "S"),
                ("C1", "C"),
            ),
            start=1,
        ):
            lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name=aname,
                    resname="FES",
                    chain_id="A",
                    resseq=302,
                    x=20.0 + idx,
                    y=20.0,
                    z=20.0,
                    occupancy=1.0,
                    b_iso=24.0,
                    element=elem,
                )
            )
            serial += 1

        # 6-heavy-atom metal-bearing complex with unsupported metal COB 303 (1 CO + 5 C)
        for idx, (aname, elem) in enumerate(
            (
                ("CO", "CO"),
                ("C1", "C"),
                ("C2", "C"),
                ("C3", "C"),
                ("C4", "C"),
                ("C5", "C"),
            ),
            start=1,
        ):
            lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name=aname,
                    resname="COB",
                    chain_id="A",
                    resseq=303,
                    x=30.0 + idx,
                    y=30.0,
                    z=30.0,
                    occupancy=1.0,
                    b_iso=26.0,
                    element=elem,
                )
            )
            serial += 1

        # Monoatomic metal ZN 401
        lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name="ZN",
                resname="ZN",
                chain_id="A",
                resseq=401,
                x=40.0,
                y=40.0,
                z=40.0,
                occupancy=1.0,
                b_iso=28.0,
                element="ZN",
            )
        )
        lines.append("END")
        pdb_bytes = ("\n".join(lines) + "\n").encode("ascii")
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)

        valid_ann: dict[str, Any] = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_1488",
            "parent_model_sha256": inv["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "review_citation": "Synthetic multi-atom metal complex test fixture.",
            "synthetic_example_only": True,
            "polymer_attestation_citation": "Attested ALA 10 polymer residue.",
            "attested_polymer_residue_keys": [[1, "A", 10, "", "ALA"]],
            "residue_annotations": [
                {
                    "residue_key": [1, "A", 301, "", "HEM"],
                    "classification": "standalone_ligand",
                    "declared_unique_heavy_atom_count": 6,
                    "expected_included": True,
                },
                {
                    "residue_key": [1, "A", 302, "", "FES"],
                    "classification": "small_heterogen_below_6_heavy_atoms",
                    "declared_unique_heavy_atom_count": 5,
                    "expected_included": False,
                },
                {
                    "residue_key": [1, "A", 303, "", "COB"],
                    "classification": "crystallization_buffer",
                    "declared_unique_heavy_atom_count": 6,
                    "catalytic_override": False,
                },
                {
                    "residue_key": [1, "A", 401, "", "ZN"],
                    "classification": "metal_site",
                    "declared_unique_heavy_atom_count": 1,
                },
            ],
        }

        # 1. Annotating a 6-heavy-atom or 5-heavy-atom metal-bearing complex as "metal_site" fails closed.
        for bad_res_key in (
            [1, "A", 301, "", "HEM"],
            [1, "A", 302, "", "FES"],
        ):
            bad_metal_site_ann = copy.deepcopy(valid_ann)
            for entry in bad_metal_site_ann["residue_annotations"]:
                if entry["residue_key"] == bad_res_key:
                    entry["classification"] = "metal_site"
                    entry.pop("expected_included", None)
            with self.assertRaisesRegex(
                ValueError, "monoatomic metal residue"
            ):
                classify_parent_atom_inventory(
                    inv, bad_metal_site_ann, parent_model_bytes=pdb_bytes
                )

        # 2. Annotating 5-heavy-atom metal-bearing complex FES 302 as "standalone_ligand" fails closed.
        bad_5heavy_complex_ann = copy.deepcopy(valid_ann)
        for entry in bad_5heavy_complex_ann["residue_annotations"]:
            if entry["residue_key"] == [1, "A", 302, "", "FES"]:
                entry["classification"] = "standalone_ligand"
                entry["expected_included"] = True
        with self.assertRaisesRegex(ValueError, "unique_heavy_atom_count=5"):
            classify_parent_atom_inventory(
                inv, bad_5heavy_complex_ann, parent_model_bytes=pdb_bytes
            )

        # 3. Valid classification retains HEM 301 in selected_ligand_residues, excludes FES 302 and COB 303
        # from selected_ligand_residues, and retains all 5 modeled metal atoms across all complexes in modeled_metal_sites.
        cls_rec = classify_parent_atom_inventory(
            inv, valid_ann, parent_model_bytes=pdb_bytes
        )
        self.assertEqual(
            cls_rec["classification_status"], CLASSIFICATION_STATUS_RESOLVED
        )
        self.assertEqual(cls_rec["selected_ligand_count"], 1)
        self.assertEqual(
            cls_rec["selected_ligand_residues"][0]["residue_identity_key"],
            [1, "A", 301, "", "HEM"],
        )
        self.assertEqual(cls_rec["modeled_metal_site_count"], 5)
        expected_metal_atom_keys = [
            [1, "A", 301, "", "HEM", "FE", ""],
            [1, "A", 302, "", "FES", "FE1", ""],
            [1, "A", 302, "", "FES", "FE2", ""],
            [1, "A", 303, "", "COB", "CO", ""],
            [1, "A", 401, "", "ZN", "ZN", ""],
        ]
        self.assertEqual(
            [m["atom_identity_key"] for m in cls_rec["modeled_metal_sites"]],
            expected_metal_atom_keys,
        )
        cob_metal = [
            m
            for m in cls_rec["modeled_metal_sites"]
            if m["residue_identity_key"] == [1, "A", 303, "", "COB"]
        ][0]
        self.assertFalse(cob_metal["canonical_element_supported"])
        self.assertEqual(
            cob_metal["profile_status"], METAL_PROFILE_STATUS_UNSUPPORTED
        )

        sel_doc = _build_positive_selection_doc(
            inv, cls_rec, target_id="SYNTH_1488"
        )
        sel_doc["selected_ligand_residue_keys"] = [[1, "A", 301, "", "HEM"]]
        sel_doc["selected_metal_atom_keys"] = expected_metal_atom_keys
        sel_doc["explicit_atom_selectors"] = [
            [1, "A", 10, "", "ALA", "CA", ""],
            [1, "A", 301, "", "HEM", "FE", ""],
            [1, "A", 401, "", "ZN", "ZN", ""],
        ]
        sel_rec = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=valid_ann,
            parent_model_bytes=pdb_bytes,
            require_resolved=True,
        )
        self.assertEqual(
            sel_rec["selection_status"], SELECTION_STATUS_RESOLVED
        )
        self.assertEqual(
            sel_rec["selected_ligand_residue_keys"],
            [[1, "A", 301, "", "HEM"]],
        )
        self.assertEqual(
            sel_rec["selected_metal_atom_keys"], expected_metal_atom_keys
        )

        # 4. Catalytic override on COB 303 includes it in selected_ligand_residues while keeping its CO in modeled_metal_sites.
        cat_ann = copy.deepcopy(valid_ann)
        for entry in cat_ann["residue_annotations"]:
            if entry["residue_key"] == [1, "A", 303, "", "COB"]:
                entry["catalytic_override"] = True
                entry["catalytic_evidence_citation"] = (
                    "Catalytic cobalt cofactor complex."
                )
                entry["catalytic_evidence_sha256"] = "e" * 64
        cat_cls = classify_parent_atom_inventory(
            inv, cat_ann, parent_model_bytes=pdb_bytes
        )
        self.assertEqual(cat_cls["selected_ligand_count"], 2)
        self.assertEqual(
            [
                r["residue_identity_key"]
                for r in cat_cls["selected_ligand_residues"]
            ],
            [[1, "A", 301, "", "HEM"], [1, "A", 303, "", "COB"]],
        )
        self.assertEqual(cat_cls["modeled_metal_site_count"], 5)

    def test_issue_1482_raw_atom_marker_requires_explicit_attribution_and_supports_nonpolymer_atom_records(
        self,
    ) -> None:
        def _build_six_carbon_lig_bytes(record_type: str) -> bytes:
            lines = []
            for idx in range(1, 7):
                lines.append(
                    _pdb_line(
                        record_type=record_type,
                        serial=idx,
                        atom_name=f"C{idx}",
                        resname="LIG",
                        chain_id="A",
                        resseq=101,
                        x=float(idx),
                        y=1.0,
                        z=1.0,
                        occupancy=1.0,
                        b_iso=20.0,
                        element="C",
                    )
                )
            lines.append("END")
            return ("\n".join(lines) + "\n").encode("ascii")

        atom_lig_bytes = _build_six_carbon_lig_bytes("ATOM")
        het_lig_bytes = _build_six_carbon_lig_bytes("HETATM")
        atom_inv = derive_parent_atom_inventory_from_pdb_bytes(atom_lig_bytes)
        het_inv = derive_parent_atom_inventory_from_pdb_bytes(het_lig_bytes)

        # 1. Neither ATOM-marked nor HETATM-marked 6-carbon LIG resolves biological membership from raw record marker alone.
        unannotated_atom_doc = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_1482_ATOM",
            "parent_model_sha256": atom_inv["parent_model_sha256"],
            "inventory_sha256": atom_inv["inventory_sha256"],
            "review_citation": "Unannotated ATOM LIG fixture.",
            "synthetic_example_only": True,
            "residue_annotations": [],
        }
        unannotated_het_doc = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_1482_HET",
            "parent_model_sha256": het_inv["parent_model_sha256"],
            "inventory_sha256": het_inv["inventory_sha256"],
            "review_citation": "Unannotated HETATM LIG fixture.",
            "synthetic_example_only": True,
            "residue_annotations": [],
        }
        atom_unres_cls = classify_parent_atom_inventory(
            atom_inv, unannotated_atom_doc, parent_model_bytes=atom_lig_bytes
        )
        het_unres_cls = classify_parent_atom_inventory(
            het_inv, unannotated_het_doc, parent_model_bytes=het_lig_bytes
        )
        self.assertEqual(
            atom_unres_cls["classification_status"],
            CLASSIFICATION_STATUS_UNRESOLVED,
        )
        self.assertEqual(
            het_unres_cls["classification_status"],
            CLASSIFICATION_STATUS_UNRESOLVED,
        )
        self.assertEqual(atom_unres_cls["raw_atom_record_residue_count"], 1)
        self.assertEqual(
            atom_unres_cls["raw_atom_record_residue_keys"],
            [[1, "A", 101, "", "LIG"]],
        )
        self.assertEqual(atom_unres_cls["polymer_residue_keys"], [])
        self.assertEqual(atom_unres_cls["polymer_residue_count"], 0)
        self.assertIsNone(
            atom_unres_cls["atom_record_classifications"][0][
                "biological_polymer_membership"
            ]
        )
        self.assertFalse(atom_unres_cls["all_atom_records_classified"])
        self.assertTrue(atom_unres_cls["all_nonwater_hetatm_classified"])
        self.assertFalse(atom_unres_cls["all_nonwater_residues_classified"])
        self.assertEqual(atom_unres_cls["unresolved_atom_record_count"], 1)
        self.assertEqual(atom_unres_cls["unresolved_hetatm_count"], 0)
        self.assertEqual(atom_unres_cls["unresolved_residue_count"], 1)

        # Selection contract on unannotated ATOM LIG stays unresolved_blocked, fails require_resolved=True,
        # and reports unresolved ATOM-record residues (not HETATM-only coverage).
        unres_atom_sel_doc = _build_positive_selection_doc(
            atom_inv, atom_unres_cls, target_id="SYNTH_1482_ATOM"
        )
        unres_atom_sel_doc.pop("selected_ligand_residue_keys", None)
        unres_atom_sel_doc.pop("selected_metal_atom_keys", None)
        unres_atom_sel_doc["explicit_atom_selectors"] = [
            [1, "A", 101, "", "LIG", "C1", ""]
        ]
        unres_atom_sel_rec = validate_active_site_selection_contract(
            unres_atom_sel_doc,
            inventory_record=atom_inv,
            classification_record=atom_unres_cls,
            annotation_document=unannotated_atom_doc,
            parent_model_bytes=atom_lig_bytes,
            require_resolved=False,
        )
        self.assertEqual(
            unres_atom_sel_rec["selection_status"], SELECTION_STATUS_UNRESOLVED
        )
        self.assertFalse(unres_atom_sel_rec["selection_complete"])
        self.assertIn(
            "unresolved ATOM-record residues (1)",
            unres_atom_sel_rec["unresolved_convention_reasons"][
                "catalytic_and_hetatm_classification_authority"
            ],
        )
        with self.assertRaisesRegex(
            ValueError, "Active-site selection contract is unresolved"
        ):
            validate_active_site_selection_contract(
                unres_atom_sel_doc,
                inventory_record=atom_inv,
                classification_record=atom_unres_cls,
                annotation_document=unannotated_atom_doc,
                parent_model_bytes=atom_lig_bytes,
                require_resolved=True,
            )

        # 2. Evidence-backed non-polymer classification of ATOM-coded LIG as standalone_ligand resolves cleanly.
        nonpoly_atom_doc = copy.deepcopy(unannotated_atom_doc)
        nonpoly_atom_doc["residue_annotations"] = [
            {
                "residue_key": [1, "A", 101, "", "LIG"],
                "classification": "standalone_ligand",
                "declared_unique_heavy_atom_count": 6,
                "expected_included": True,
                "evidence_note": (
                    "Author mis-wrote non-polymer ligand LIG 101 with ATOM record markers."
                ),
            }
        ]
        nonpoly_atom_cls = classify_parent_atom_inventory(
            atom_inv, nonpoly_atom_doc, parent_model_bytes=atom_lig_bytes
        )
        self.assertEqual(
            nonpoly_atom_cls["classification_status"],
            CLASSIFICATION_STATUS_RESOLVED,
        )
        self.assertEqual(nonpoly_atom_cls["polymer_residue_keys"], [])
        self.assertEqual(nonpoly_atom_cls["polymer_residue_count"], 0)
        self.assertEqual(
            nonpoly_atom_cls["nonpolymer_atom_record_residue_keys"],
            [[1, "A", 101, "", "LIG"]],
        )
        self.assertEqual(nonpoly_atom_cls["selected_ligand_count"], 1)
        self.assertEqual(
            nonpoly_atom_cls["selected_ligand_residues"][0][
                "residue_identity_key"
            ],
            [1, "A", 101, "", "LIG"],
        )

        resolved_atom_lig_sel_doc = _build_positive_selection_doc(
            atom_inv, nonpoly_atom_cls, target_id="SYNTH_1482_ATOM"
        )
        resolved_atom_lig_sel_doc["selected_ligand_residue_keys"] = [
            [1, "A", 101, "", "LIG"]
        ]
        resolved_atom_lig_sel_doc["selected_metal_atom_keys"] = []
        resolved_atom_lig_sel_doc["explicit_atom_selectors"] = [
            [1, "A", 101, "", "LIG", "C1", ""]
        ]
        resolved_atom_lig_sel_rec = validate_active_site_selection_contract(
            resolved_atom_lig_sel_doc,
            inventory_record=atom_inv,
            classification_record=nonpoly_atom_cls,
            annotation_document=nonpoly_atom_doc,
            parent_model_bytes=atom_lig_bytes,
            require_resolved=True,
        )
        self.assertEqual(
            resolved_atom_lig_sel_rec["selection_status"],
            SELECTION_STATUS_RESOLVED,
        )
        self.assertEqual(
            resolved_atom_lig_sel_rec["selected_ligand_residue_keys"],
            [[1, "A", 101, "", "LIG"]],
        )

        # 3. Missing evidence_note on ATOM-coded annotation fails closed; wrong/stale attested_polymer_residue_keys fails closed.
        missing_note_doc = copy.deepcopy(nonpoly_atom_doc)
        missing_note_doc["residue_annotations"][0].pop("evidence_note")
        with self.assertRaisesRegex(
            ValueError, "evidence_note must be a non-empty string"
        ):
            classify_parent_atom_inventory(
                atom_inv, missing_note_doc, parent_model_bytes=atom_lig_bytes
            )

        missing_poly_cit_doc = copy.deepcopy(unannotated_atom_doc)
        missing_poly_cit_doc["attested_polymer_residue_keys"] = [
            [1, "A", 101, "", "LIG"]
        ]
        with self.assertRaisesRegex(
            ValueError, "polymer_attestation_citation"
        ):
            classify_parent_atom_inventory(
                atom_inv,
                missing_poly_cit_doc,
                parent_model_bytes=atom_lig_bytes,
            )

        stale_poly_key_doc = copy.deepcopy(unannotated_atom_doc)
        stale_poly_key_doc["polymer_attestation_citation"] = "Test citation."
        stale_poly_key_doc["attested_polymer_residue_keys"] = [
            [1, "A", 999, "", "ALA"]
        ]
        with self.assertRaisesRegex(
            ValueError, "unknown/stale residue .* not present"
        ):
            classify_parent_atom_inventory(
                atom_inv, stale_poly_key_doc, parent_model_bytes=atom_lig_bytes
            )

        het_in_poly_key_doc = copy.deepcopy(unannotated_het_doc)
        het_in_poly_key_doc["polymer_attestation_citation"] = "Test citation."
        het_in_poly_key_doc["attested_polymer_residue_keys"] = [
            [1, "A", 101, "", "LIG"]
        ]
        with self.assertRaisesRegex(
            ValueError, "not an ATOM-record residue"
        ):
            classify_parent_atom_inventory(
                het_inv, het_in_poly_key_doc, parent_model_bytes=het_lig_bytes
            )

        # 4. Citation-scope binding (#1482 addendum): polymer_attestation_citation fallback
        # applies only to members of attested_polymer_residue_keys; an explicit polymer_residue
        # annotation outside attested_polymer_residue_keys cannot borrow another residue's citation.
        two_atom_pdb = (
            "\n".join(
                [
                    _pdb_line(
                        record_type="ATOM",
                        serial=1,
                        atom_name="CA",
                        resname="ALA",
                        chain_id="A",
                        resseq=1,
                        x=1.0,
                        y=1.0,
                        z=1.0,
                        occupancy=1.0,
                        b_iso=20.0,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=2,
                        atom_name="CA",
                        resname="ALA",
                        chain_id="A",
                        resseq=2,
                        x=2.0,
                        y=1.0,
                        z=1.0,
                        occupancy=1.0,
                        b_iso=20.0,
                        element="C",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        two_atom_inv = derive_parent_atom_inventory_from_pdb_bytes(two_atom_pdb)

        borrowed_cit_doc: dict[str, Any] = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_1482_TWO_ATOM",
            "parent_model_sha256": two_atom_inv["parent_model_sha256"],
            "inventory_sha256": two_atom_inv["inventory_sha256"],
            "review_citation": "Top-level review citation.",
            "synthetic_example_only": True,
            "polymer_attestation_citation": "Attested ALA 1 only.",
            "attested_polymer_residue_keys": [[1, "A", 1, "", "ALA"]],
            "residue_annotations": [
                {
                    "residue_key": [1, "A", 2, "", "ALA"],
                    "classification": "polymer_residue",
                }
            ],
        }
        with self.assertRaisesRegex(
            ValueError, "evidence_note must be a non-empty string"
        ):
            classify_parent_atom_inventory(
                two_atom_inv, borrowed_cit_doc, parent_model_bytes=two_atom_pdb
            )

        own_evidence_doc = copy.deepcopy(borrowed_cit_doc)
        own_evidence_doc["residue_annotations"] = [
            {
                "residue_key": [1, "A", 1, "", "ALA"],
                "classification": "polymer_residue",
            },
            {
                "residue_key": [1, "A", 2, "", "ALA"],
                "classification": "polymer_residue",
                "evidence_note": "Explicit per-residue polymer evidence for ALA 2.",
            },
        ]
        own_evidence_cls = classify_parent_atom_inventory(
            two_atom_inv, own_evidence_doc, parent_model_bytes=two_atom_pdb
        )
        self.assertEqual(
            own_evidence_cls["classification_status"],
            CLASSIFICATION_STATUS_RESOLVED,
        )
        self.assertEqual(
            own_evidence_cls["polymer_residue_keys"],
            [[1, "A", 1, "", "ALA"], [1, "A", 2, "", "ALA"]],
        )
        self.assertEqual(
            own_evidence_cls["atom_record_classifications"][0]["evidence_note"],
            "Attested ALA 1 only.",
        )
        self.assertEqual(
            own_evidence_cls["atom_record_classifications"][1]["evidence_note"],
            "Explicit per-residue polymer evidence for ALA 2.",
        )

    def test_issue_1491_explicit_unresolved_monoatomic_metal_preserved_in_annotation_and_receipt_replay(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = _build_positive_12_atom_annotation_doc(inv)
        for entry in ann_doc["residue_annotations"]:
            if entry["residue_key"] == [1, "A", 201, "", "ZN"]:
                entry["classification"] = "unresolved"
                entry["unresolved_reason"] = (
                    "Awaiting anomalous difference peak confirmation for ZN 201."
                )

        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )
        self.assertEqual(
            cls_rec["classification_status"], CLASSIFICATION_STATUS_UNRESOLVED
        )
        self.assertEqual(cls_rec["unresolved_hetatm_count"], 1)
        self.assertEqual(cls_rec["modeled_metal_site_count"], 1)

        sel_doc = _build_positive_selection_doc(inv, cls_rec)
        sel_doc.pop("selected_ligand_residue_keys", None)
        sel_doc.pop("selected_metal_atom_keys", None)

        # Both annotation-only and annotation + unchanged-receipt paths preserve explicit uncertainty
        # without raising a spurious integrity error, and both reject require_resolved=True.
        from_ann_only = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=None,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
            require_resolved=False,
        )
        from_ann_and_cls = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
            require_resolved=False,
        )
        from_cls_only = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=None,
            parent_model_bytes=pdb_bytes,
            require_resolved=False,
        )
        self.assertEqual(from_ann_only, from_ann_and_cls)
        for rec in (from_ann_only, from_ann_and_cls, from_cls_only):
            self.assertEqual(
                rec["selection_status"], SELECTION_STATUS_UNRESOLVED
            )
            self.assertFalse(rec["selection_complete"])
            self.assertIsNone(rec["selected_ligand_residue_keys"])
            self.assertIsNone(rec["selected_metal_atom_keys"])

        for pass_cls in (None, cls_rec):
            with self.assertRaisesRegex(
                ValueError, "Active-site selection contract is unresolved"
            ):
                validate_active_site_selection_contract(
                    sel_doc,
                    inventory_record=inv,
                    classification_record=pass_cls,
                    annotation_document=ann_doc,
                    parent_model_bytes=pdb_bytes,
                    require_resolved=True,
                )

    def test_issue_1489_source_document_own_digest_rejection_and_external_expected_digests(
        self,
    ) -> None:
        pdb_bytes = _build_positive_12_atom_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)

        ann_doc = _build_positive_12_atom_annotation_doc(inv)
        ann_map_sha = canonical_json_sha256(ann_doc)
        ann_raw_bytes = canonical_json_bytes(ann_doc) + b"\n"
        ann_raw_sha = sha256_bytes(ann_raw_bytes)
        self.assertNotEqual(ann_map_sha, ann_raw_sha)

        # 1. Positive Mapping vs raw bytes carrier identity and external expected source/contract digests.
        cls_from_map = classify_parent_atom_inventory(
            inv,
            ann_doc,
            parent_model_bytes=pdb_bytes,
            expected_annotation_document_sha256=ann_map_sha,
        )
        cls_from_raw = classify_parent_atom_inventory(
            inv,
            ann_raw_bytes,
            parent_model_bytes=pdb_bytes,
            expected_annotation_document_sha256=ann_raw_sha,
        )
        self.assertEqual(
            cls_from_map["annotation_document_sha256"], ann_map_sha
        )
        self.assertEqual(
            cls_from_raw["annotation_document_sha256"], ann_raw_sha
        )
        cls_map_contract_sha = canonical_json_sha256(
            {
                k: v
                for k, v in cls_from_map.items()
                if k != "classification_contract_sha256"
            }
        )
        cls_raw_contract_sha = canonical_json_sha256(
            {
                k: v
                for k, v in cls_from_raw.items()
                if k != "classification_contract_sha256"
            }
        )
        self.assertEqual(
            cls_from_map["classification_contract_sha256"],
            cls_map_contract_sha,
        )
        self.assertEqual(
            cls_from_raw["classification_contract_sha256"],
            cls_raw_contract_sha,
        )
        self.assertNotEqual(cls_map_contract_sha, cls_raw_contract_sha)
        self.assertNotEqual(cls_map_contract_sha, ann_map_sha)
        self.assertNotEqual(cls_raw_contract_sha, ann_raw_sha)

        # Re-verify with both external source and contract expected digests.
        self.assertEqual(
            classify_parent_atom_inventory(
                inv,
                ann_doc,
                parent_model_bytes=pdb_bytes,
                expected_annotation_document_sha256=ann_map_sha,
                expected_classification_contract_sha256=cls_map_contract_sha,
            ),
            cls_from_map,
        )
        self.assertEqual(
            classify_parent_atom_inventory(
                inv,
                ann_raw_bytes,
                parent_model_bytes=pdb_bytes,
                expected_annotation_document_sha256=ann_raw_sha,
                expected_classification_contract_sha256=cls_raw_contract_sha,
            ),
            cls_from_raw,
        )

        # Wrong external source/contract hashes reject (including swapping raw-byte vs Mapping hashes).
        with self.assertRaisesRegex(
            ValueError, "expected_annotation_document_sha256 mismatch"
        ):
            classify_parent_atom_inventory(
                inv,
                ann_raw_bytes,
                parent_model_bytes=pdb_bytes,
                expected_annotation_document_sha256=ann_map_sha,
            )
        for carrier, src_sha, wrong_contract_sha in (
            (ann_doc, ann_map_sha, cls_raw_contract_sha),
            (ann_raw_bytes, ann_raw_sha, cls_map_contract_sha),
            (ann_doc, ann_map_sha, "0" * 64),
        ):
            with self.assertRaisesRegex(
                ValueError, "expected_classification_contract_sha256 mismatch"
            ):
                classify_parent_atom_inventory(
                    inv,
                    carrier,
                    parent_model_bytes=pdb_bytes,
                    expected_annotation_document_sha256=src_sha,
                    expected_classification_contract_sha256=wrong_contract_sha,
                )

        # 2. Both Mapping and bytes reject contradictory and matching embedded own-digest claims
        # across annotation, selection, and target metadata documents.
        for own_field, matching_val in (
            ("annotation_document_sha256", ann_map_sha),
            (
                "classification_contract_sha256",
                cls_from_map["classification_contract_sha256"],
            ),
        ):
            for bad_val in ("0" * 64, matching_val):
                embedded_ann = copy.deepcopy(ann_doc)
                embedded_ann[own_field] = bad_val
                for carrier in (
                    embedded_ann,
                    canonical_json_bytes(embedded_ann),
                ):
                    with self.assertRaisesRegex(
                        ValueError,
                        f"annotation_document.{own_field} is reserved for returned classification receipts",
                    ):
                        classify_parent_atom_inventory(
                            inv, carrier, parent_model_bytes=pdb_bytes
                        )

        sel_doc = _build_positive_selection_doc(inv, cls_from_map)
        sel_map_sha = canonical_json_sha256(sel_doc)
        sel_raw_bytes = canonical_json_bytes(sel_doc) + b"\n"
        sel_raw_sha = sha256_bytes(sel_raw_bytes)
        self.assertNotEqual(sel_map_sha, sel_raw_sha)

        sel_from_map = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_from_map,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
            require_resolved=True,
            expected_selection_document_sha256=sel_map_sha,
        )
        sel_from_raw = validate_active_site_selection_contract(
            sel_raw_bytes,
            inventory_record=inv,
            classification_record=cls_from_map,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
            require_resolved=True,
            expected_selection_document_sha256=sel_raw_sha,
        )
        self.assertEqual(
            sel_from_map["selection_document_sha256"], sel_map_sha
        )
        self.assertEqual(
            sel_from_raw["selection_document_sha256"], sel_raw_sha
        )
        sel_map_contract_sha = canonical_json_sha256(
            {
                k: v
                for k, v in sel_from_map.items()
                if k != "selection_contract_sha256"
            }
        )
        sel_raw_contract_sha = canonical_json_sha256(
            {
                k: v
                for k, v in sel_from_raw.items()
                if k != "selection_contract_sha256"
            }
        )
        self.assertEqual(
            sel_from_map["selection_contract_sha256"], sel_map_contract_sha
        )
        self.assertEqual(
            sel_from_raw["selection_contract_sha256"], sel_raw_contract_sha
        )
        self.assertNotEqual(sel_map_contract_sha, sel_raw_contract_sha)
        self.assertNotEqual(sel_map_contract_sha, sel_map_sha)
        self.assertNotEqual(sel_raw_contract_sha, sel_raw_sha)

        # Re-verify selection contract with both external source and contract expected digests for both carriers.
        self.assertEqual(
            validate_active_site_selection_contract(
                sel_doc,
                inventory_record=inv,
                classification_record=cls_from_map,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
                require_resolved=True,
                expected_selection_document_sha256=sel_map_sha,
                expected_selection_contract_sha256=sel_map_contract_sha,
            ),
            sel_from_map,
        )
        self.assertEqual(
            validate_active_site_selection_contract(
                sel_raw_bytes,
                inventory_record=inv,
                classification_record=cls_from_map,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
                require_resolved=True,
                expected_selection_document_sha256=sel_raw_sha,
                expected_selection_contract_sha256=sel_raw_contract_sha,
            ),
            sel_from_raw,
        )

        # Wrong or swapped external selection source/contract pins reject.
        with self.assertRaisesRegex(
            ValueError, "expected_selection_document_sha256 mismatch"
        ):
            validate_active_site_selection_contract(
                sel_raw_bytes,
                inventory_record=inv,
                classification_record=cls_from_map,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
                require_resolved=True,
                expected_selection_document_sha256=sel_map_sha,
            )
        for carrier, src_sha, wrong_contract_sha in (
            (sel_doc, sel_map_sha, sel_raw_contract_sha),
            (sel_raw_bytes, sel_raw_sha, sel_map_contract_sha),
            (sel_doc, sel_map_sha, "0" * 64),
        ):
            with self.assertRaisesRegex(
                ValueError, "expected_selection_contract_sha256 mismatch"
            ):
                validate_active_site_selection_contract(
                    carrier,
                    inventory_record=inv,
                    classification_record=cls_from_map,
                    annotation_document=ann_doc,
                    parent_model_bytes=pdb_bytes,
                    require_resolved=True,
                    expected_selection_document_sha256=src_sha,
                    expected_selection_contract_sha256=wrong_contract_sha,
                )

        # Legitimate cross-document dependency pins inside selection_document work cleanly.
        self.assertEqual(
            sel_from_map["annotation_document_sha256"], ann_map_sha
        )
        self.assertEqual(
            sel_from_map["classification_contract_sha256"],
            cls_from_map["classification_contract_sha256"],
        )

        for own_field, matching_val in (
            ("selection_document_sha256", sel_map_sha),
            (
                "selection_contract_sha256",
                sel_from_map["selection_contract_sha256"],
            ),
        ):
            for bad_val in ("0" * 64, matching_val):
                embedded_sel = copy.deepcopy(sel_doc)
                embedded_sel[own_field] = bad_val
                for carrier in (
                    embedded_sel,
                    canonical_json_bytes(embedded_sel),
                ):
                    with self.assertRaisesRegex(
                        ValueError,
                        f"selection_document.{own_field} is reserved for returned selection contract receipts",
                    ):
                        validate_active_site_selection_contract(
                            carrier,
                            inventory_record=inv,
                            classification_record=cls_from_map,
                            annotation_document=ann_doc,
                            parent_model_bytes=pdb_bytes,
                        )

        meta_doc = _build_positive_target_metadata_doc(inv, d_min=1.6)
        meta_map_sha = canonical_json_sha256(meta_doc)
        meta_raw_bytes = canonical_json_bytes(meta_doc) + b"\n"
        meta_raw_sha = sha256_bytes(meta_raw_bytes)
        self.assertNotEqual(meta_map_sha, meta_raw_sha)

        meta_from_map = validate_active_site_target_metadata_contract(
            meta_doc,
            inventory_record=inv,
            selection_contract_record=sel_from_map,
            expected_target_metadata_sha256=meta_map_sha,
        )
        meta_from_raw = validate_active_site_target_metadata_contract(
            meta_raw_bytes,
            inventory_record=inv,
            selection_contract_record=sel_from_map,
            expected_target_metadata_sha256=meta_raw_sha,
        )
        self.assertEqual(
            meta_from_map["target_metadata_sha256"], meta_map_sha
        )
        self.assertEqual(
            meta_from_raw["target_metadata_sha256"], meta_raw_sha
        )
        meta_map_contract_sha = canonical_json_sha256(
            {
                k: v
                for k, v in meta_from_map.items()
                if k != "target_metadata_contract_sha256"
            }
        )
        meta_raw_contract_sha = canonical_json_sha256(
            {
                k: v
                for k, v in meta_from_raw.items()
                if k != "target_metadata_contract_sha256"
            }
        )
        self.assertEqual(
            meta_from_map["target_metadata_contract_sha256"],
            meta_map_contract_sha,
        )
        self.assertEqual(
            meta_from_raw["target_metadata_contract_sha256"],
            meta_raw_contract_sha,
        )
        self.assertNotEqual(meta_map_contract_sha, meta_raw_contract_sha)
        self.assertNotEqual(meta_map_contract_sha, meta_map_sha)
        self.assertNotEqual(meta_raw_contract_sha, meta_raw_sha)

        # Re-verify target metadata contract with both external source and contract expected digests for both carriers.
        self.assertEqual(
            validate_active_site_target_metadata_contract(
                meta_doc,
                inventory_record=inv,
                selection_contract_record=sel_from_map,
                expected_target_metadata_sha256=meta_map_sha,
                expected_target_metadata_contract_sha256=meta_map_contract_sha,
            ),
            meta_from_map,
        )
        self.assertEqual(
            validate_active_site_target_metadata_contract(
                meta_raw_bytes,
                inventory_record=inv,
                selection_contract_record=sel_from_map,
                expected_target_metadata_sha256=meta_raw_sha,
                expected_target_metadata_contract_sha256=meta_raw_contract_sha,
            ),
            meta_from_raw,
        )

        # Wrong or swapped external target metadata source/contract pins reject.
        with self.assertRaisesRegex(
            ValueError, "expected_target_metadata_sha256 mismatch"
        ):
            validate_active_site_target_metadata_contract(
                meta_raw_bytes,
                inventory_record=inv,
                selection_contract_record=sel_from_map,
                expected_target_metadata_sha256=meta_map_sha,
            )
        for carrier, src_sha, wrong_contract_sha in (
            (meta_doc, meta_map_sha, meta_raw_contract_sha),
            (meta_raw_bytes, meta_raw_sha, meta_map_contract_sha),
            (meta_doc, meta_map_sha, "0" * 64),
        ):
            with self.assertRaisesRegex(
                ValueError,
                "expected_target_metadata_contract_sha256 mismatch",
            ):
                validate_active_site_target_metadata_contract(
                    carrier,
                    inventory_record=inv,
                    selection_contract_record=sel_from_map,
                    expected_target_metadata_sha256=src_sha,
                    expected_target_metadata_contract_sha256=wrong_contract_sha,
                )

        for own_field, matching_val in (
            ("target_metadata_sha256", meta_map_sha),
            (
                "target_metadata_contract_sha256",
                meta_from_map["target_metadata_contract_sha256"],
            ),
        ):
            for bad_val in ("0" * 64, matching_val):
                embedded_meta = copy.deepcopy(meta_doc)
                embedded_meta[own_field] = bad_val
                for carrier in (
                    embedded_meta,
                    canonical_json_bytes(embedded_meta),
                ):
                    with self.assertRaisesRegex(
                        ValueError,
                        f"target_metadata_document.{own_field} is reserved for returned target metadata receipts",
                    ):
                        validate_active_site_target_metadata_contract(
                            carrier,
                            inventory_record=inv,
                            selection_contract_record=sel_from_map,
                        )


def _build_local_geometry_boundary_fixture_pdb_bytes() -> bytes:
    """Hand-computable ASU geometry fixture with exact inside, boundary, and outside cutoffs.

    Coordinate layout:
    - Ligand LIG 101 (6 heavy atoms symmetric around origin (0, 0, 0) + 1 H + 1 D):
      * C1=(-1, 0, 0), C2=(1, 0, 0), C3=(0, -1, 0), N4=(0, 1, 0), O5=(0, 0, -1), S6=(0, 0, 1)
      * Unweighted unique heavy-atom centroid is exactly (0.0, 0.0, 0.0).
      * H1=(0.5, 0.0, 0.0) and D1=(0.0, 0.5, 0.0) must be excluded everywhere.
    - Polymer ALA 10 (receptor backbone inside 10.0 A + pocket/B-shell atoms around +x from C2=(1,0,0)):
      * N=(0.0, 6.0, 0.0) (d_centroid=6.0, d_lig_min=5.0 from N4)
      * CA=(1.0, 6.0, 0.0) (d_centroid=sqrt(37), d_lig_min=5.0 from C2/N4)
      * C=(0.0, 7.0, 0.0) (d_centroid=7.0, d_lig_min=6.0 from N4) -> noncollinear planar 3-point frame (rank 2)
      * CB=(4.5, 0.0, 0.0) -> d_lig_min = 4.5 - 1.0 = 3.5 A (< 4.0 A: inside pocket and B-shell; occ=0.50, b=20.0)
      * OG=(5.0, 0.0, 0.0) -> d_lig_min = 5.0 - 1.0 = 4.0 A (== 4.0 A: exact boundary for pocket and B-shell; occ=0.25, b=40.0)
      * SG=(5.5, 0.0, 0.0) -> d_lig_min = 5.5 - 1.0 = 4.5 A (> 4.0 A: outside pocket and B-shell; occ=1.00, b=60.0)
      * H=(2.0, 0.0, 0.0) and D=(2.5, 0.0, 0.0) -> d_lig_min = 1.0 and 1.5 A (< 4.0 A, but H/D excluded)
    - Polymer GLY 11 (exact 10.0 A boundary from ligand centroid (0, 0, 0)):
      * N=(0.0, 10.0, 0.0), CA=(0.0, 10.0, 0.0) Wait: make N=(0.0, -10.0, 0.0), CA=(0.0, -10.5, 0.0), C=(1.0, -10.5, 0.0)
        so minimum heavy-atom distance to centroid (0, 0, 0) is exactly 10.0 A (at N=(0.0, -10.0, 0.0)).
    - Polymer VAL 12 (outside 10.0 A from ligand centroid (0, 0, 0)):
      * N=(0.0, -10.5, 0.0), CA=(0.0, -11.0, 0.0), C=(1.0, -11.0, 0.0) -> min distance to centroid is 10.5 A (> 10.0 A).
    - Metal ZN 201 at (0.0, 50.0, 0.0) and coordinating polymer HIS 20 (outside 10.0 A from ligand):
      * HIS 20 N=(0.0, 60.0, 0.0), CA=(1.0, 60.0, 0.0), C=(0.0, 61.0, 0.0)
      * HIS 20 ND1=(3.0, 50.0, 0.0) -> d_zn = 3.00 A (< 3.20 A: inside metal sphere)
      * HIS 20 NE2=(3.2, 50.0, 0.0) -> d_zn = 3.20 A (== 3.20 A: exact boundary of metal sphere)
      * HIS 20 CE1=(3.5, 50.0, 0.0) -> d_zn = 3.50 A (> 3.20 A: outside metal sphere)
      * HIS 20 HD1=(1.5, 50.0, 0.0) and DD2=(2.0, 50.0, 0.0) -> < 3.20 A, but H/D excluded
    """
    lines: list[str] = []
    serial = 1

    # Polymer ALA 10
    ala10_atoms = (
        ("N", 0.0, 6.0, 0.0, 1.00, 15.0, "N"),
        ("CA", 1.0, 6.0, 0.0, 1.00, 16.0, "C"),
        ("C", 0.0, 7.0, 0.0, 1.00, 17.0, "C"),
        ("CB", 4.5, 0.0, 0.0, 0.50, 20.0, "C"),
        ("OG", 5.0, 0.0, 0.0, 0.25, 40.0, "O"),
        ("SG", 5.5, 0.0, 0.0, 1.00, 60.0, "S"),
        ("H", 2.0, 0.0, 0.0, 1.00, 10.0, "H"),
        ("D", 2.5, 0.0, 0.0, 1.00, 10.0, "D"),
    )
    for aname, x, y, z, occ, b_iso, elem in ala10_atoms:
        lines.append(
            _pdb_line(
                record_type="ATOM",
                serial=serial,
                atom_name=aname,
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=x,
                y=y,
                z=z,
                occupancy=occ,
                b_iso=b_iso,
                element=elem,
            )
        )
        serial += 1

    # Polymer GLY 11 (exact 10.0 A boundary via N at (0.0, -10.0, 0.0))
    gly11_atoms = (
        ("N", 0.0, -10.0, 0.0, 1.00, 18.0, "N"),
        ("CA", 0.0, -10.5, 0.0, 1.00, 18.0, "C"),
        ("C", 1.0, -10.5, 0.0, 1.00, 18.0, "C"),
        ("H", 0.0, -9.0, 0.0, 1.00, 18.0, "H"),
    )
    for aname, x, y, z, occ, b_iso, elem in gly11_atoms:
        lines.append(
            _pdb_line(
                record_type="ATOM",
                serial=serial,
                atom_name=aname,
                resname="GLY",
                chain_id="A",
                resseq=11,
                x=x,
                y=y,
                z=z,
                occupancy=occ,
                b_iso=b_iso,
                element=elem,
            )
        )
        serial += 1

    # Polymer VAL 12 (outside 10.0 A boundary: closest heavy atom N is at 10.5 A, but H is at 9.5 A)
    val12_atoms = (
        ("N", 0.0, -10.5, 0.0, 1.00, 19.0, "N"),
        ("CA", 0.0, -11.0, 0.0, 1.00, 19.0, "C"),
        ("C", 1.0, -11.0, 0.0, 1.00, 19.0, "C"),
        ("H", 0.0, -9.5, 0.0, 1.00, 19.0, "H"),
        ("D", 0.0, -9.2, 0.0, 1.00, 19.0, "D"),
    )
    for aname, x, y, z, occ, b_iso, elem in val12_atoms:
        lines.append(
            _pdb_line(
                record_type="ATOM",
                serial=serial,
                atom_name=aname,
                resname="VAL",
                chain_id="A",
                resseq=12,
                x=x,
                y=y,
                z=z,
                occupancy=occ,
                b_iso=b_iso,
                element=elem,
            )
        )
        serial += 1

    # Polymer HIS 20 near ZN 201 at (0.0, 50.0, 0.0)
    his20_atoms = (
        ("N", 0.0, 60.0, 0.0, 1.00, 22.0, "N"),
        ("CA", 1.0, 60.0, 0.0, 1.00, 22.0, "C"),
        ("C", 0.0, 61.0, 0.0, 1.00, 22.0, "C"),
        ("ND1", 3.0, 50.0, 0.0, 1.00, 22.0, "N"),
        ("NE2", 3.2, 50.0, 0.0, 1.00, 22.0, "N"),
        ("CE1", 3.5, 50.0, 0.0, 1.00, 22.0, "C"),
        ("HD1", 1.5, 50.0, 0.0, 1.00, 22.0, "H"),
        ("DD2", 2.0, 50.0, 0.0, 1.00, 22.0, "D"),
    )
    for aname, x, y, z, occ, b_iso, elem in his20_atoms:
        lines.append(
            _pdb_line(
                record_type="ATOM",
                serial=serial,
                atom_name=aname,
                resname="HIS",
                chain_id="A",
                resseq=20,
                x=x,
                y=y,
                z=z,
                occupancy=occ,
                b_iso=b_iso,
                element=elem,
            )
        )
        serial += 1

    # Ligand LIG 101 centered at (0.0, 0.0, 0.0)
    lig101_atoms = (
        ("C1", -1.0, 0.0, 0.0, 1.00, 25.0, "C"),
        ("C2", 1.0, 0.0, 0.0, 1.00, 25.0, "C"),
        ("C3", 0.0, -1.0, 0.0, 1.00, 25.0, "C"),
        ("N4", 0.0, 1.0, 0.0, 1.00, 25.0, "N"),
        ("O5", 0.0, 0.0, -1.0, 1.00, 25.0, "O"),
        ("S6", 0.0, 0.0, 1.0, 1.00, 25.0, "S"),
        ("H1", 0.5, 0.0, 0.0, 1.00, 25.0, "H"),
        ("D1", 0.0, 0.5, 0.0, 1.00, 25.0, "D"),
    )
    for aname, x, y, z, occ, b_iso, elem in lig101_atoms:
        lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name=aname,
                resname="LIG",
                chain_id="A",
                resseq=101,
                x=x,
                y=y,
                z=z,
                occupancy=occ,
                b_iso=b_iso,
                element=elem,
            )
        )
        serial += 1

    # Metal ZN 201 at (0.0, 50.0, 0.0)
    lines.append(
        _pdb_line(
            record_type="HETATM",
            serial=serial,
            atom_name="ZN",
            resname="ZN",
            chain_id="A",
            resseq=201,
            x=0.0,
            y=50.0,
            z=0.0,
            occupancy=1.00,
            b_iso=18.0,
            element="ZN",
        )
    )
    lines.append("END")
    return ("\n".join(lines) + "\n").encode("ascii")


def _build_local_geometry_boundary_annotation_doc(
    inventory_record: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
        "contract_version": "1.0.0",
        "target_id": "SYNTH_GEOM_01",
        "parent_model_sha256": inventory_record["parent_model_sha256"],
        "inventory_sha256": inventory_record["inventory_sha256"],
        "review_citation": "Reviewed synthetic local geometry boundary fixture.",
        "synthetic_example_only": True,
        "polymer_attestation_citation": (
            "Reviewed synthetic chain A polymer residues ALA 10, GLY 11, VAL 12, HIS 20."
        ),
        "attested_polymer_residue_keys": [
            [1, "A", 10, "", "ALA"],
            [1, "A", 11, "", "GLY"],
            [1, "A", 12, "", "VAL"],
            [1, "A", 20, "", "HIS"],
        ],
        "residue_annotations": [
            {
                "residue_key": [1, "A", 101, "", "LIG"],
                "classification": "standalone_ligand",
                "declared_unique_heavy_atom_count": 6,
                "expected_included": True,
            },
            {
                "residue_key": [1, "A", 201, "", "ZN"],
                "classification": "metal_site",
                "declared_unique_heavy_atom_count": 1,
            },
        ],
    }


class TestStage3ActiveSiteLocalGeometry(unittest.TestCase):
    """Hermetic unit tests for Task 2003 ASU active-site local geometry derivation and replay."""

    def _assert_result_free_invariants(self, receipt: dict[str, Any]) -> None:
        self.assertEqual(receipt["registration_status"], REGISTRATION_STATUS)
        self.assertFalse(receipt["held_out_enrolled"])
        self.assertFalse(receipt["frozen_result_free"])
        self.assertFalse(receipt["execution_authorized"])
        self.assertFalse(receipt["outcomes_included"])
        self.assertIsNone(receipt["selected_identifier"])
        self.assertFalse(receipt["prefreeze_ready"])

    def test_hand_computable_cutoffs_boundary_operators_and_h_d_exclusion(
        self,
    ) -> None:
        pdb_bytes = _build_local_geometry_boundary_fixture_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = _build_local_geometry_boundary_annotation_doc(inv)
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )

        for op_token, expect_boundary_included in (
            ("<=", True),
            ("le", True),
            ("<", False),
            ("lt", False),
        ):
            sel_doc = _build_positive_selection_doc(
                inv,
                cls_rec,
                target_id="SYNTH_GEOM_01",
            )
            sel_doc["conventions"]["distance_boundary_operator"] = op_token
            sel_rec = validate_active_site_selection_contract(
                sel_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=pdb_bytes,
            )

            geom = derive_active_site_local_geometry(
                parent_model_bytes=pdb_bytes,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                selection_contract_record=sel_rec,
                expected_target_id="SYNTH_GEOM_01",
                expected_parent_model_sha256=inv["parent_model_sha256"],
                expected_inventory_sha256=inv["inventory_sha256"],
                expected_annotation_document_sha256=cls_rec[
                    "annotation_document_sha256"
                ],
                expected_classification_contract_sha256=cls_rec[
                    "classification_contract_sha256"
                ],
                expected_selection_document_sha256=sel_rec[
                    "selection_document_sha256"
                ],
                expected_selection_contract_sha256=sel_rec[
                    "selection_contract_sha256"
                ],
            )
            self._assert_result_free_invariants(geom)
            self.assertEqual(
                geom["schema"], ACTIVE_SITE_LOCAL_GEOMETRY_RECEIPT_SCHEMA
            )
            self.assertEqual(
                geom["local_geometry_status"], LOCAL_GEOMETRY_STATUS_DERIVED
            )
            self.assertEqual(
                geom["membership_coordinate_scope"],
                LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY,
            )
            self.assertFalse(geom["symmetry_expansion_applied"])
            self.assertFalse(geom["u11_symmetry_expansion_complete"])
            self.assertFalse(geom["pose_rmsd_computed"])
            self.assertFalse(geom["ligand_fit_performed"])
            self.assertFalse(geom["maps_computed"])
            self.assertFalse(geom["anomalous_peaks_computed"])
            self.assertTrue(geom["all_receptor_frames_usable"])
            self.assertEqual(geom["coverage_gaps"], [])

            # 1. 3.20 A metal inner coordination sphere and 4.0 A binding pocket around ZN 201:
            # ND1 at 3.0 A (< 3.20 A) is always included; NE2 at 3.20 A (== 3.20 A) only under <=/le;
            # CE1 at 3.50 A (> 3.20 A, < 4.0 A) is always excluded from the 3.20 A inner sphere
            # but always included in the 4.0 A metal binding_pocket_4a;
            # HD1 and DD2 (< 3.20 A) are always excluded from both.
            self.assertEqual(geom["modeled_metal_site_count"], 1)
            self.assertEqual(geom["eligible_modeled_metal_site_count"], 1)
            self.assertEqual(geom["excluded_nonprimary_metal_site_count"], 0)
            self.assertEqual(len(geom["modeled_metal_site_geometries"]), 1)
            ms = geom["modeled_metal_site_geometries"][0]
            self.assertEqual(
                ms["metal_atom_key"],
                [1, "A", 201, "", "ZN", "ZN", ""],
            )
            self.assertTrue(ms["u07_primary_conformer_member"])
            self.assertTrue(ms["anchor_conformer_eligible"])
            self.assertEqual(
                ms["anchor_conformer_status"],
                METAL_ANCHOR_CONFORMER_STATUS_ELIGIBLE,
            )
            self.assertIsNone(ms["anchor_exclusion_reason"])
            self.assertEqual(
                ms["site_geometry_status"], METAL_SITE_GEOMETRY_STATUS_DERIVED
            )
            self.assertEqual(
                ms["inner_sphere_status"], METAL_SITE_GEOMETRY_STATUS_DERIVED
            )
            self.assertEqual(
                ms["binding_pocket_4a_status"],
                METAL_SITE_GEOMETRY_STATUS_DERIVED,
            )
            self.assertEqual(ms["cutoff_a"], 3.20)
            excluded_hd_metal = [
                e
                for e in ms["excluded_atoms"]
                if e["exclusion_reason"] == "excluded_hydrogen_or_deuterium"
            ]
            self.assertGreaterEqual(len(excluded_hd_metal), 2)
            expected_metal_members = (
                [
                    [1, "A", 20, "", "HIS", "ND1", ""],
                    [1, "A", 20, "", "HIS", "NE2", ""],
                ]
                if expect_boundary_included
                else [
                    [1, "A", 20, "", "HIS", "ND1", ""],
                ]
            )
            self.assertEqual(ms["member_atom_keys"], expected_metal_members)
            self.assertEqual(
                ms["member_atom_count"], 2 if expect_boundary_included else 1
            )
            self.assertEqual(ms["member_atoms"][0]["distance_a"], 3.0)
            if expect_boundary_included:
                self.assertEqual(ms["member_atoms"][1]["distance_a"], 3.2)

            mpocket = ms["binding_pocket_4a"]
            self.assertEqual(
                mpocket["metal_atom_key"],
                [1, "A", 201, "", "ZN", "ZN", ""],
            )
            self.assertEqual(mpocket["cutoff_a"], 4.0)
            self.assertEqual(
                mpocket["pocket_status"], METAL_SITE_GEOMETRY_STATUS_DERIVED
            )
            self.assertEqual(
                mpocket["membership_coordinate_scope"],
                LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_ONLY,
            )
            self.assertEqual(
                mpocket["member_atom_keys"],
                [
                    [1, "A", 20, "", "HIS", "CE1", ""],
                    [1, "A", 20, "", "HIS", "ND1", ""],
                    [1, "A", 20, "", "HIS", "NE2", ""],
                ],
            )
            self.assertEqual(mpocket["member_atom_count"], 3)
            self.assertEqual(
                mpocket["member_residue_keys"],
                [[1, "A", 20, "", "HIS"]],
            )
            self.assertEqual(
                [a["distance_a"] for a in mpocket["member_atoms"]],
                [3.5, 3.0, 3.2],
            )
            excluded_hd_mpocket = [
                e
                for e in mpocket["excluded_atoms"]
                if e["exclusion_reason"] == "excluded_hydrogen_or_deuterium"
            ]
            self.assertGreaterEqual(len(excluded_hd_mpocket), 2)

            # 2. 4.0 A binding pocket around LIG 101:
            # ALA 10 CB at 3.5 A (< 4.0 A) always included; ALA 10 OG at 4.0 A (== 4.0 A) only under <=/le;
            # ALA 10 SG at 4.5 A (> 4.0 A) always excluded; H and D at 1.0/1.5 A always excluded.
            self.assertEqual(geom["selected_ligand_count"], 1)
            self.assertEqual(len(geom["ligand_site_geometries"]), 1)
            lig_geom = geom["ligand_site_geometries"][0]
            self.assertEqual(
                lig_geom["ligand_residue_key"],
                [1, "A", 101, "", "LIG"],
            )
            self.assertEqual(lig_geom["unique_heavy_atom_count"], 6)
            pocket = lig_geom["binding_pocket_4a"]
            self.assertEqual(
                pocket["ligand_residue_key"],
                [1, "A", 101, "", "LIG"],
            )
            self.assertEqual(len(pocket["anchor_atom_keys"]), 6)
            self.assertEqual(pocket["cutoff_a"], 4.0)
            expected_pocket_atoms = (
                [
                    [1, "A", 10, "", "ALA", "CB", ""],
                    [1, "A", 10, "", "ALA", "OG", ""],
                ]
                if expect_boundary_included
                else [
                    [1, "A", 10, "", "ALA", "CB", ""],
                ]
            )
            self.assertEqual(pocket["member_atom_keys"], expected_pocket_atoms)
            self.assertEqual(
                pocket["member_residue_keys"],
                [[1, "A", 10, "", "ALA"]],
            )
            self.assertEqual(pocket["member_atoms"][0]["distance_a"], 3.5)
            self.assertEqual(
                pocket["member_atoms"][0]["closest_anchor_atom_key"],
                [1, "A", 101, "", "LIG", "C2", ""],
            )
            if expect_boundary_included:
                self.assertEqual(pocket["member_atoms"][1]["distance_a"], 4.0)

            # 3. 4.0 A local B-factor neighbor shell around LIG 101:
            # CB has occ=0.50, b=20.0 (occ*b=10.0); OG has occ=0.25, b=40.0 (occ*b=10.0).
            b_shell = lig_geom["local_b_factor_shell_4a"]
            self.assertEqual(
                b_shell["member_atom_keys"], expected_pocket_atoms
            )
            self.assertEqual(b_shell["shell_status"], B_SHELL_STATUS_POPULATED)
            self.assertFalse(b_shell["shell_empty"])
            self.assertFalse(b_shell["zero_occupancy_denominator"])
            if expect_boundary_included:
                self.assertEqual(b_shell["member_atom_count"], 2)
                self.assertEqual(b_shell["occupancy_denominator"], 0.75)
                self.assertEqual(
                    b_shell["occupancy_weighted_b_numerator"], 20.0
                )
            else:
                self.assertEqual(b_shell["member_atom_count"], 1)
                self.assertEqual(b_shell["occupancy_denominator"], 0.5)
                self.assertEqual(
                    b_shell["occupancy_weighted_b_numerator"], 10.0
                )

            # 4. 10.0 A receptor selection & Kabsch alignment frame around LIG 101:
            # Ligand centroid is exactly (0.0, 0.0, 0.0).
            # ALA 10 has min heavy-atom distance sqrt(4.5^2)=4.5 A (< 10.0 A) -> always selected.
            # GLY 11 has min heavy-atom distance 10.0 A at N=(0.0, -10.0, 0.0) (despite H at 9.0 A!) -> only under <=/le.
            # VAL 12 has min heavy-atom distance 10.5 A (despite H/D at 9.5/9.2 A!) -> always excluded.
            frame = lig_geom["receptor_kabsch_frame_10a"]
            self.assertEqual(
                frame["ligand_centroid_xyz"], [0.0, 0.0, 0.0]
            )
            expected_receptor_residues = (
                [
                    [1, "A", 10, "", "ALA"],
                    [1, "A", 11, "", "GLY"],
                ]
                if expect_boundary_included
                else [
                    [1, "A", 10, "", "ALA"],
                ]
            )
            self.assertEqual(
                frame["selected_receptor_residue_keys"],
                expected_receptor_residues,
            )
            self.assertEqual(
                frame["frame_atom_count"],
                6 if expect_boundary_included else 3,
            )
            self.assertEqual(frame["coordinate_matrix_rank"], 2)
            self.assertTrue(frame["frame_usable"])
            self.assertEqual(
                frame["frame_status"], RECEPTOR_FRAME_STATUS_USABLE
            )

            # Verify replay verification passes for both mapping and raw JSON bytes.
            verified_map = verify_active_site_local_geometry_record(
                geom,
                parent_model_bytes=pdb_bytes,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                selection_contract_record=sel_rec,
                expected_local_geometry_contract_sha256=geom[
                    "local_geometry_contract_sha256"
                ],
                expected_u07_conformer_projection_sha256=geom[
                    "u07_conformer_projection_sha256"
                ],
            )
            self.assertEqual(verified_map, geom)
            verified_bytes = verify_active_site_local_geometry_record(
                canonical_json_bytes(geom),
                parent_model_bytes=pdb_bytes,
                annotation_document=canonical_json_bytes(ann_doc),
                selection_document=canonical_json_bytes(sel_doc),
                expected_local_geometry_contract_sha256=geom[
                    "local_geometry_contract_sha256"
                ],
            )
            self.assertEqual(verified_bytes, geom)

    def test_two_stage_10a_receptor_selection_modes_tail_and_ligand_exclusion_and_centroids(
        self,
    ) -> None:
        # Build fixture where:
        # - ALA 10 has N=(0,6,0), CA=(1,6,0), C=(0,7,0) (all within 10 A of (0,0,0)).
        # - LEU 11 has N=(0,11,0), CA=(0,12,0), C=(1,12,0) (all > 10 A) and sidechain CD1=(0,8,0) (8 A <= 10 A);
        #   heavy centroid of LEU 11 is (0.25, 10.75, 0.0) (distance > 10.0 A).
        # - GLY 12 is at (0,2,0), (1,2,0), (0,3,0) (2..3 A from centroid) and marked as flexible_terminal_tail_residues.
        # - LIG 101 has heavy atoms named N, CA, C, O5, S6, C6 around (0,0,0) with varying occupancies.
        lines: list[str] = []
        serial = 1
        for resname, resseq, atoms in (
            (
                "ALA",
                10,
                (
                    ("N", 0.0, 6.0, 0.0, 1.0, 15.0, "N"),
                    ("CA", 1.0, 6.0, 0.0, 1.0, 15.0, "C"),
                    ("C", 0.0, 7.0, 0.0, 1.0, 15.0, "C"),
                ),
            ),
            (
                "LEU",
                11,
                (
                    ("N", 0.0, 11.0, 0.0, 1.0, 16.0, "N"),
                    ("CA", 0.0, 12.0, 0.0, 1.0, 16.0, "C"),
                    ("C", 1.0, 12.0, 0.0, 1.0, 16.0, "C"),
                    ("CD1", 0.0, 8.0, 0.0, 1.0, 16.0, "C"),
                ),
            ),
            (
                "GLY",
                12,
                (
                    ("N", 0.0, 2.0, 0.0, 1.0, 17.0, "N"),
                    ("CA", 1.0, 2.0, 0.0, 1.0, 17.0, "C"),
                    ("C", 0.0, 3.0, 0.0, 1.0, 17.0, "C"),
                ),
            ),
        ):
            for aname, x, y, z, occ, b_iso, elem in atoms:
                lines.append(
                    _pdb_line(
                        record_type="ATOM",
                        serial=serial,
                        atom_name=aname,
                        resname=resname,
                        chain_id="A",
                        resseq=resseq,
                        x=x,
                        y=y,
                        z=z,
                        occupancy=occ,
                        b_iso=b_iso,
                        element=elem,
                    )
                )
                serial += 1

        # Ligand LIG 101 with atom names N, CA, C, O5, S6, C6:
        # Unweighted centroid = (0.0, 0.0, 0.0).
        # Occupancy-weighted centroid has +x bias because C=(1,0,0) has occ=1.0 while N=(-1,0,0) has occ=0.5.
        lig_atoms = (
            ("N", -1.0, 0.0, 0.0, 0.5, 20.0, "N"),
            ("CA", 0.0, -1.0, 0.0, 0.5, 20.0, "C"),
            ("C", 1.0, 0.0, 0.0, 1.0, 20.0, "C"),
            ("O5", 0.0, 1.0, 0.0, 0.5, 20.0, "O"),
            ("S6", 0.0, 0.0, -1.0, 0.5, 20.0, "S"),
            ("C6", 0.0, 0.0, 1.0, 0.5, 20.0, "C"),
        )
        for aname, x, y, z, occ, b_iso, elem in lig_atoms:
            lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name=aname,
                    resname="LIG",
                    chain_id="A",
                    resseq=101,
                    x=x,
                    y=y,
                    z=z,
                    occupancy=occ,
                    b_iso=b_iso,
                    element=elem,
                )
            )
            serial += 1
        lines.append("END")
        pdb_bytes = ("\n".join(lines) + "\n").encode("ascii")

        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_STAGE2",
            "parent_model_sha256": inv["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "review_citation": "Two-stage receptor selection test fixture.",
            "synthetic_example_only": True,
            "polymer_attestation_citation": "Polymer chain A residues 10-12.",
            "attested_polymer_residue_keys": [
                [1, "A", 10, "", "ALA"],
                [1, "A", 11, "", "LEU"],
                [1, "A", 12, "", "GLY"],
            ],
            "residue_annotations": [
                {
                    "residue_key": [1, "A", 101, "", "LIG"],
                    "classification": "standalone_ligand",
                    "declared_unique_heavy_atom_count": 6,
                    "expected_included": True,
                }
            ],
        }
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )

        base_sel_doc = {
            "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_STAGE2",
            "parent_model_sha256": inv["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "annotation_document_sha256": cls_rec["annotation_document_sha256"],
            "classification_contract_sha256": cls_rec[
                "classification_contract_sha256"
            ],
            "parent_dataset_id": "SYNTH_STAGE2_DS01",
            "parent_mtz_sha256": "b" * 64,
            "synthetic_example_convention_only": True,
            "user_selected_for_future_trials": False,
            "u11_fixed_parameters": copy.deepcopy(U11_FIXED_SELECTION_PARAMETERS),
            "conventions": _build_resolved_conventions(),
            "flexible_terminal_tail_residues": [[1, "A", 12, "", "GLY"]],
            "selected_ligand_residue_keys": [[1, "A", 101, "", "LIG"]],
            "selected_metal_atom_keys": [],
        }

        # Mode 1: any_heavy_atom_within_cutoff selects LEU 11 via CD1 at 8.0 A,
        # and then collects LEU 11's N, CA, C backbone atoms even though they are at 11..12.04 A!
        # Meanwhile GLY 12 (flexible tail at 2.0 A) and LIG 101 (own N, CA, C) are excluded.
        geom_any_heavy = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=base_sel_doc,
        )
        frame_any = geom_any_heavy["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(frame_any["ligand_centroid_xyz"], [0.0, 0.0, 0.0])
        self.assertEqual(
            frame_any["flexible_terminal_tail_residues"],
            [[1, "A", 12, "", "GLY"]],
        )
        excl_by_res = {
            tuple(r["residue_identity_key"]): r["exclusion_reason"]
            for r in frame_any["excluded_receptor_residues"]
        }
        self.assertEqual(
            excl_by_res[(1, "A", 12, "", "GLY")],
            "excluded_flexible_terminal_tail_residue",
        )
        self.assertEqual(
            excl_by_res[(1, "A", 101, "", "LIG")],
            "excluded_self_ligand_residue",
        )
        self.assertEqual(
            frame_any["selected_receptor_residue_keys"],
            [
                [1, "A", 10, "", "ALA"],
                [1, "A", 11, "", "LEU"],
            ],
        )
        self.assertEqual(
            frame_any["frame_atom_keys"],
            [
                [1, "A", 10, "", "ALA", "C", ""],
                [1, "A", 10, "", "ALA", "CA", ""],
                [1, "A", 10, "", "ALA", "N", ""],
                [1, "A", 11, "", "LEU", "C", ""],
                [1, "A", 11, "", "LEU", "CA", ""],
                [1, "A", 11, "", "LEU", "N", ""],
            ],
        )

        # Modes 2, 3, 4: residue_ca_within_cutoff, any_backbone_n_ca_c_within_cutoff,
        # and residue_heavy_centroid_within_cutoff all exclude LEU 11 because its CA (12.0 A),
        # N/CA/C (min 11.0 A), and heavy centroid (10.753 A) are outside 10.0 A.
        for mode in (
            "residue_ca_within_cutoff",
            "any_backbone_n_ca_c_within_cutoff",
            "residue_heavy_centroid_within_cutoff",
        ):
            mode_sel_doc = copy.deepcopy(base_sel_doc)
            mode_sel_doc["conventions"]["receptor_residue_distance_mode"] = mode
            geom_mode = derive_active_site_local_geometry(
                parent_model_bytes=pdb_bytes,
                annotation_document=ann_doc,
                selection_document=mode_sel_doc,
            )
            frame_mode = geom_mode["ligand_site_geometries"][0][
                "receptor_kabsch_frame_10a"
            ]
            self.assertEqual(
                frame_mode["selected_receptor_residue_keys"],
                [[1, "A", 10, "", "ALA"]],
            )
            self.assertEqual(
                frame_mode["frame_atom_keys"],
                [
                    [1, "A", 10, "", "ALA", "C", ""],
                    [1, "A", 10, "", "ALA", "CA", ""],
                    [1, "A", 10, "", "ALA", "N", ""],
                ],
            )

        # Occupancy-weighted ligand centroid convention shifts centroid to (+0.5 / 3.5, 0.0, 0.0).
        occ_sel_doc = copy.deepcopy(base_sel_doc)
        occ_sel_doc["conventions"]["ligand_centroid_convention"] = (
            "occupancy_weighted_heavy_atoms"
        )
        geom_occ = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=occ_sel_doc,
        )
        frame_occ = geom_occ["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertAlmostEqual(
            frame_occ["ligand_centroid_xyz"][0], 0.5 / 3.5, places=15
        )
        self.assertEqual(frame_occ["ligand_centroid_xyz"][1], 0.0)
        self.assertEqual(frame_occ["ligand_centroid_xyz"][2], 0.0)

    def test_kabsch_frame_exact_rank_2_positive_vs_rank_1_rank_0_and_under_3_points_coverage_gaps(
        self,
    ) -> None:
        def _run_frame_case(
            ala10_atoms: tuple[tuple[str, float, float, float, str], ...],
            *,
            extra_ala11_atoms: tuple[tuple[str, float, float, float, str], ...] = (),
            require_usable: bool = False,
        ) -> tuple[dict[str, Any], bytes, dict[str, Any], dict[str, Any]]:
            lines: list[str] = []
            serial = 1
            for aname, x, y, z, elem in ala10_atoms:
                lines.append(
                    _pdb_line(
                        record_type="ATOM",
                        serial=serial,
                        atom_name=aname,
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=x,
                        y=y,
                        z=z,
                        occupancy=1.0,
                        b_iso=20.0,
                        element=elem,
                    )
                )
                serial += 1
            for aname, x, y, z, elem in extra_ala11_atoms:
                lines.append(
                    _pdb_line(
                        record_type="ATOM",
                        serial=serial,
                        atom_name=aname,
                        resname="ALA",
                        chain_id="A",
                        resseq=11,
                        x=x,
                        y=y,
                        z=z,
                        occupancy=1.0,
                        b_iso=20.0,
                        element=elem,
                    )
                )
                serial += 1
            for aname, x, y, z, elem in (
                ("C1", -1.0, 0.0, 0.0, "C"),
                ("C2", 1.0, 0.0, 0.0, "C"),
                ("C3", 0.0, -1.0, 0.0, "C"),
                ("N4", 0.0, 1.0, 0.0, "N"),
                ("O5", 0.0, 0.0, -1.0, "O"),
                ("S6", 0.0, 0.0, 1.0, "S"),
            ):
                lines.append(
                    _pdb_line(
                        record_type="HETATM",
                        serial=serial,
                        atom_name=aname,
                        resname="LIG",
                        chain_id="A",
                        resseq=101,
                        x=x,
                        y=y,
                        z=z,
                        occupancy=1.0,
                        b_iso=20.0,
                        element=elem,
                    )
                )
                serial += 1
            lines.append("END")
            pdb_b = ("\n".join(lines) + "\n").encode("ascii")
            inv_r = derive_parent_atom_inventory_from_pdb_bytes(pdb_b)
            attested = [[1, "A", 10, "", "ALA"]]
            if extra_ala11_atoms:
                attested.append([1, "A", 11, "", "ALA"])
            ann_d = {
                "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": "SYNTH_RANK",
                "parent_model_sha256": inv_r["parent_model_sha256"],
                "inventory_sha256": inv_r["inventory_sha256"],
                "review_citation": "Kabsch frame rank test fixture.",
                "synthetic_example_only": True,
                "polymer_attestation_citation": "Polymer chain A.",
                "attested_polymer_residue_keys": attested,
                "residue_annotations": [
                    {
                        "residue_key": [1, "A", 101, "", "LIG"],
                        "classification": "standalone_ligand",
                        "declared_unique_heavy_atom_count": 6,
                        "expected_included": True,
                    }
                ],
            }
            cls_r = classify_parent_atom_inventory(
                inv_r, ann_d, parent_model_bytes=pdb_b
            )
            sel_d = {
                "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": "SYNTH_RANK",
                "parent_model_sha256": inv_r["parent_model_sha256"],
                "inventory_sha256": inv_r["inventory_sha256"],
                "annotation_document_sha256": cls_r[
                    "annotation_document_sha256"
                ],
                "classification_contract_sha256": cls_r[
                    "classification_contract_sha256"
                ],
                "parent_dataset_id": "SYNTH_RANK_DS01",
                "parent_mtz_sha256": "b" * 64,
                "synthetic_example_convention_only": True,
                "user_selected_for_future_trials": False,
                "u11_fixed_parameters": copy.deepcopy(
                    U11_FIXED_SELECTION_PARAMETERS
                ),
                "conventions": _build_resolved_conventions(),
                "flexible_terminal_tail_residues": [],
                "selected_ligand_residue_keys": [[1, "A", 101, "", "LIG"]],
                "selected_metal_atom_keys": [],
            }
            geom_r = derive_active_site_local_geometry(
                parent_model_bytes=pdb_b,
                annotation_document=ann_d,
                selection_document=sel_d,
                require_usable_frames=require_usable,
            )
            return geom_r, pdb_b, ann_d, sel_d

        # 1. Rank-2 positive: 3 noncollinear points in z=0 plane -> usable!
        geom_r2, _, _, _ = _run_frame_case(
            (
                ("N", 0.0, 6.0, 0.0, "N"),
                ("CA", 1.0, 6.0, 0.0, "C"),
                ("C", 0.0, 7.0, 0.0, "C"),
            ),
            require_usable=True,
        )
        f_r2 = geom_r2["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_r2["frame_atom_count"], 3)
        self.assertEqual(f_r2["coordinate_matrix_rank"], 2)
        self.assertTrue(f_r2["frame_usable"])
        self.assertEqual(f_r2["frame_status"], RECEPTOR_FRAME_STATUS_USABLE)
        self.assertIsNone(f_r2["coverage_gap_reason"])
        self.assertEqual(
            geom_r2["local_geometry_status"], LOCAL_GEOMETRY_STATUS_DERIVED
        )

        # 2. Rank-3 positive: noncoplanar points across two residues -> usable!
        geom_r3, _, _, _ = _run_frame_case(
            (
                ("N", 0.0, 6.0, 0.0, "N"),
                ("CA", 1.0, 6.0, 0.0, "C"),
                ("C", 0.0, 7.0, 0.0, "C"),
            ),
            extra_ala11_atoms=(
                ("N", 0.0, 6.0, 2.0, "N"),
                ("CA", 1.0, 6.0, 2.0, "C"),
                ("C", 0.0, 7.0, 2.0, "C"),
            ),
            require_usable=True,
        )
        f_r3 = geom_r3["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_r3["frame_atom_count"], 6)
        self.assertEqual(f_r3["coordinate_matrix_rank"], 3)
        self.assertTrue(f_r3["frame_usable"])
        self.assertEqual(f_r3["frame_status"], RECEPTOR_FRAME_STATUS_USABLE)

        # 3. Rank-1 negative: 3 collinear points along y=6, z=0 -> unusable coverage gap!
        collinear_atoms = (
            ("N", 0.0, 6.0, 0.0, "N"),
            ("CA", 1.0, 6.0, 0.0, "C"),
            ("C", 2.0, 6.0, 0.0, "C"),
        )
        with self.assertRaisesRegex(
            ValueError,
            "Active-site receptor Kabsch alignment frame is unusable",
        ):
            _run_frame_case(collinear_atoms, require_usable=True)
        geom_r1, pdb_r1, ann_r1, sel_r1 = _run_frame_case(
            collinear_atoms, require_usable=False
        )
        f_r1 = geom_r1["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_r1["frame_atom_count"], 3)
        self.assertEqual(f_r1["coordinate_matrix_rank"], 1)
        self.assertFalse(f_r1["frame_usable"])
        self.assertEqual(
            f_r1["frame_status"], RECEPTOR_FRAME_STATUS_COLLINEAR_RANK_1
        )
        self.assertEqual(
            geom_r1["local_geometry_status"], LOCAL_GEOMETRY_STATUS_COVERAGE_GAP
        )
        self.assertFalse(geom_r1["all_receptor_frames_usable"])
        self.assertEqual(len(geom_r1["coverage_gaps"]), 1)
        self.assertEqual(
            geom_r1["coverage_gaps"][0]["frame_status"],
            RECEPTOR_FRAME_STATUS_COLLINEAR_RANK_1,
        )
        verify_active_site_local_geometry_record(
            geom_r1,
            parent_model_bytes=pdb_r1,
            annotation_document=ann_r1,
            selection_document=sel_r1,
            require_usable_frames=False,
        )
        with self.assertRaisesRegex(
            ValueError,
            "Active-site receptor Kabsch alignment frame is unusable",
        ):
            verify_active_site_local_geometry_record(
                geom_r1,
                parent_model_bytes=pdb_r1,
                annotation_document=ann_r1,
                selection_document=sel_r1,
                require_usable_frames=True,
            )

        # 4. Insufficient count (< 3 backbone N/CA/C atoms: only N and CA modeled on ALA 10):
        two_point_atoms = (
            ("N", 0.0, 6.0, 0.0, "N"),
            ("CA", 1.0, 6.0, 0.0, "C"),
        )
        with self.assertRaisesRegex(
            ValueError,
            "Active-site receptor Kabsch alignment frame is unusable",
        ):
            _run_frame_case(two_point_atoms, require_usable=True)
        geom_2pt, _, _, _ = _run_frame_case(
            two_point_atoms, require_usable=False
        )
        f_2pt = geom_2pt["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_2pt["frame_atom_count"], 2)
        self.assertEqual(f_2pt["coordinate_matrix_rank"], 1)
        self.assertFalse(f_2pt["frame_usable"])
        self.assertEqual(
            f_2pt["frame_status"], RECEPTOR_FRAME_STATUS_INSUFFICIENT_COUNT
        )
        self.assertEqual(
            geom_2pt["local_geometry_status"],
            LOCAL_GEOMETRY_STATUS_COVERAGE_GAP,
        )

        # 5. Zero receptor atoms within 10.0 A (ALA 10 at y=25.0 A):
        far_atoms = (
            ("N", 0.0, 25.0, 0.0, "N"),
            ("CA", 1.0, 25.0, 0.0, "C"),
            ("C", 0.0, 26.0, 0.0, "C"),
        )
        geom_0pt, _, _, _ = _run_frame_case(far_atoms, require_usable=False)
        f_0pt = geom_0pt["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_0pt["frame_atom_count"], 0)
        self.assertEqual(f_0pt["coordinate_matrix_rank"], 0)
        self.assertFalse(f_0pt["frame_usable"])
        self.assertEqual(
            f_0pt["frame_status"], RECEPTOR_FRAME_STATUS_INSUFFICIENT_COUNT
        )

        # 6. Rank-0 coincident >= 3 points:
        coincident_atoms = (
            ("N", 0.0, 6.0, 0.0, "N"),
            ("CA", 0.0, 6.0, 0.0, "C"),
            ("C", 0.0, 6.0, 0.0, "C"),
        )
        geom_r0, _, _, _ = _run_frame_case(
            coincident_atoms, require_usable=False
        )
        f_r0 = geom_r0["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_r0["frame_atom_count"], 3)
        self.assertEqual(f_r0["coordinate_matrix_rank"], 0)
        self.assertFalse(f_r0["frame_usable"])
        self.assertEqual(
            f_r0["frame_status"], RECEPTOR_FRAME_STATUS_COINCIDENT_RANK_0
        )

    def test_b_factor_shell_empty_zero_denominator_and_evidence_1832_water_075_policy(
        self,
    ) -> None:
        # Build fixture where ALA 10 N/CA/C are at y=6..7 A (inside 10.0 A receptor frame, outside 4.0 A B-shell),
        # HOH 301 O is at (3.5, 0.0, 0.0) (d_lig_min = 2.5 A <= 4.0 A) with occupancy=0.75, b_iso=24.0,
        # and non-water heterogen SM5 102 (5 heavy atoms) has C1 at (0.0, 3.5, 0.0) (d_lig_min = 2.5 A) with occ=0.50, b_iso=30.0.
        lines: list[str] = []
        serial = 1
        for aname, x, y, z, elem in (
            ("N", 0.0, 6.0, 0.0, "N"),
            ("CA", 1.0, 6.0, 0.0, "C"),
            ("C", 0.0, 7.0, 0.0, "C"),
        ):
            lines.append(
                _pdb_line(
                    record_type="ATOM",
                    serial=serial,
                    atom_name=aname,
                    resname="ALA",
                    chain_id="A",
                    resseq=10,
                    x=x,
                    y=y,
                    z=z,
                    occupancy=1.0,
                    b_iso=18.0,
                    element=elem,
                )
            )
            serial += 1
        for aname, x, y, z, elem in (
            ("C1", -1.0, 0.0, 0.0, "C"),
            ("C2", 1.0, 0.0, 0.0, "C"),
            ("C3", 0.0, -1.0, 0.0, "C"),
            ("N4", 0.0, 1.0, 0.0, "N"),
            ("O5", 0.0, 0.0, -1.0, "O"),
            ("S6", 0.0, 0.0, 1.0, "S"),
        ):
            lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name=aname,
                    resname="LIG",
                    chain_id="A",
                    resseq=101,
                    x=x,
                    y=y,
                    z=z,
                    occupancy=1.0,
                    b_iso=20.0,
                    element=elem,
                )
            )
            serial += 1
        # 5-heavy-atom heterogen SM5 102 (C1 within 4.0 A of LIG 101; C2..O5 outside 4.0 A)
        for aname, x, y, z, occ, b_iso, elem in (
            ("C1", 0.0, 3.5, 0.0, 0.50, 30.0, "C"),
            ("C2", 0.0, 20.0, 0.0, 1.00, 30.0, "C"),
            ("C3", 1.0, 20.0, 0.0, 1.00, 30.0, "C"),
            ("N4", 2.0, 20.0, 0.0, 1.00, 30.0, "N"),
            ("O5", 3.0, 20.0, 0.0, 1.00, 30.0, "O"),
        ):
            lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name=aname,
                    resname="SM5",
                    chain_id="A",
                    resseq=102,
                    x=x,
                    y=y,
                    z=z,
                    occupancy=occ,
                    b_iso=b_iso,
                    element=elem,
                )
            )
            serial += 1
        # Water HOH 301 with occupancy = 0.75 at (3.5, 0.0, 0.0) -> d_lig_min = 2.5 A
        lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name="O",
                resname="HOH",
                chain_id="A",
                resseq=301,
                x=3.5,
                y=0.0,
                z=0.0,
                occupancy=0.75,
                b_iso=24.0,
                element="O",
            )
        )
        lines.append("END")
        pdb_bytes = ("\n".join(lines) + "\n").encode("ascii")

        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_BSHELL",
            "parent_model_sha256": inv["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "review_citation": "Evidence 1832 water 0.75 B-shell test fixture.",
            "synthetic_example_only": True,
            "polymer_attestation_citation": "Polymer ALA 10.",
            "attested_polymer_residue_keys": [[1, "A", 10, "", "ALA"]],
            "residue_annotations": [
                {
                    "residue_key": [1, "A", 101, "", "LIG"],
                    "classification": "standalone_ligand",
                    "declared_unique_heavy_atom_count": 6,
                    "expected_included": True,
                },
                {
                    "residue_key": [1, "A", 102, "", "SM5"],
                    "classification": "small_heterogen_below_6_heavy_atoms",
                    "declared_unique_heavy_atom_count": 5,
                },
            ],
        }
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )
        base_sel_doc = {
            "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_BSHELL",
            "parent_model_sha256": inv["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "annotation_document_sha256": cls_rec["annotation_document_sha256"],
            "classification_contract_sha256": cls_rec[
                "classification_contract_sha256"
            ],
            "parent_dataset_id": "SYNTH_BSHELL_DS01",
            "parent_mtz_sha256": "b" * 64,
            "synthetic_example_convention_only": True,
            "user_selected_for_future_trials": False,
            "u11_fixed_parameters": copy.deepcopy(U11_FIXED_SELECTION_PARAMETERS),
            "conventions": _build_resolved_conventions(),
            "flexible_terminal_tail_residues": [],
            "selected_ligand_residue_keys": [[1, "A", 101, "", "LIG"]],
            "selected_metal_atom_keys": [],
        }

        # Policy 1: exclude_water_and_other_hetatm -> empty shell (0 members, denominator 0.0)
        geom_excl = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=base_sel_doc,
        )
        b_excl = geom_excl["ligand_site_geometries"][0][
            "local_b_factor_shell_4a"
        ]
        self.assertEqual(b_excl["member_atom_count"], 0)
        self.assertTrue(b_excl["shell_empty"])
        self.assertTrue(b_excl["zero_occupancy_denominator"])
        self.assertEqual(b_excl["occupancy_denominator"], 0.0)
        self.assertEqual(b_excl["occupancy_weighted_b_numerator"], 0.0)
        self.assertEqual(b_excl["shell_status"], B_SHELL_STATUS_EMPTY)

        # Policy 2: include_water_exclude_other_hetatm -> HOH 301 (occ=0.75) included, SM5 excluded!
        sel_water = copy.deepcopy(base_sel_doc)
        sel_water["conventions"][
            "solvent_and_other_hetatm_eligibility_policy"
        ] = "include_water_exclude_other_hetatm"
        geom_water = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=sel_water,
        )
        b_water = geom_water["ligand_site_geometries"][0][
            "local_b_factor_shell_4a"
        ]
        self.assertEqual(b_water["member_atom_count"], 1)
        self.assertEqual(
            b_water["member_atom_keys"],
            [[1, "A", 301, "", "HOH", "O", ""]],
        )
        self.assertFalse(b_water["shell_empty"])
        self.assertFalse(b_water["zero_occupancy_denominator"])
        self.assertEqual(b_water["occupancy_denominator"], 0.75)
        self.assertEqual(b_water["occupancy_weighted_b_numerator"], 18.0)
        self.assertEqual(b_water["shell_status"], B_SHELL_STATUS_POPULATED)

        # Policy 3: include_water_and_other_hetatm -> both HOH 301 (0.75) and SM5 102 C1 (0.50) included -> 1.25
        sel_all_het = copy.deepcopy(base_sel_doc)
        sel_all_het["conventions"][
            "solvent_and_other_hetatm_eligibility_policy"
        ] = "include_water_and_other_hetatm"
        geom_all_het = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=sel_all_het,
        )
        b_all_het = geom_all_het["ligand_site_geometries"][0][
            "local_b_factor_shell_4a"
        ]
        self.assertEqual(b_all_het["member_atom_count"], 2)
        self.assertEqual(b_all_het["occupancy_denominator"], 1.25)
        self.assertEqual(b_all_het["occupancy_weighted_b_numerator"], 33.0)

        # Zero-occupancy-denominator shell (non-empty shell where member has occupancy == 0.00):
        lines_zero_occ = list(lines[:-1])
        lines_zero_occ.insert(
            3,
            _pdb_line(
                record_type="ATOM",
                serial=99,
                atom_name="CB",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=3.0,
                y=0.0,
                z=0.0,
                occupancy=0.00,
                b_iso=25.0,
                element="C",
            ),
        )
        lines_zero_occ.append("END")
        pdb_zero_occ = ("\n".join(lines_zero_occ) + "\n").encode("ascii")
        inv_zero = derive_parent_atom_inventory_from_pdb_bytes(pdb_zero_occ)
        ann_zero = copy.deepcopy(ann_doc)
        ann_zero["parent_model_sha256"] = inv_zero["parent_model_sha256"]
        ann_zero["inventory_sha256"] = inv_zero["inventory_sha256"]
        cls_zero = classify_parent_atom_inventory(
            inv_zero, ann_zero, parent_model_bytes=pdb_zero_occ
        )
        sel_zero = copy.deepcopy(base_sel_doc)
        sel_zero["parent_model_sha256"] = inv_zero["parent_model_sha256"]
        sel_zero["inventory_sha256"] = inv_zero["inventory_sha256"]
        sel_zero["annotation_document_sha256"] = cls_zero[
            "annotation_document_sha256"
        ]
        sel_zero["classification_contract_sha256"] = cls_zero[
            "classification_contract_sha256"
        ]
        geom_zero = derive_active_site_local_geometry(
            parent_model_bytes=pdb_zero_occ,
            annotation_document=ann_zero,
            selection_document=sel_zero,
        )
        b_zero = geom_zero["ligand_site_geometries"][0][
            "local_b_factor_shell_4a"
        ]
        self.assertEqual(b_zero["member_atom_count"], 1)
        self.assertFalse(b_zero["shell_empty"])
        self.assertTrue(b_zero["zero_occupancy_denominator"])
        self.assertEqual(b_zero["occupancy_denominator"], 0.0)
        self.assertEqual(b_zero["occupancy_weighted_b_numerator"], 0.0)
        self.assertEqual(
            b_zero["shell_status"], B_SHELL_STATUS_ZERO_DENOMINATOR
        )

    def test_same_name_metal_sites_and_u07_conformer_projection_separation(
        self,
    ) -> None:
        # Build fixture with:
        # - Two distinct ZN sites: ZN 201 at (0, 50, 0) coordinated by HIS 20 ND1 at (2.1, 50, 0)
        #   and ZN 202 at (0, -50, 0) coordinated by CYS 21 SG at (2.3, -50, 0).
        # - ALA 10 with N, CA, C at y=6..7 A and disordered CB (altloc A occ=0.50 at d=2.0 A, altloc B occ=0.50 at d=2.5 A)
        #   and disordered CG (altloc A occ=0.30 at d=3.0 A, altloc B occ=0.70 at d=3.5 A).
        lines: list[str] = []
        serial = 1
        ala10_atoms = (
            ("N", "", 0.0, 6.0, 0.0, 1.00, 15.0, "N"),
            ("CA", "", 1.0, 6.0, 0.0, 1.00, 15.0, "C"),
            ("C", "", 0.0, 7.0, 0.0, 1.00, 15.0, "C"),
            ("CB", "A", 3.0, 0.0, 0.0, 0.50, 20.0, "C"),
            ("CB", "B", 3.5, 0.0, 0.0, 0.50, 22.0, "C"),
            ("CG", "A", 4.0, 0.0, 0.0, 0.30, 24.0, "C"),
            ("CG", "B", 4.5, 0.0, 0.0, 0.70, 26.0, "C"),
        )
        for aname, altloc, x, y, z, occ, b_iso, elem in ala10_atoms:
            lines.append(
                _pdb_line(
                    record_type="ATOM",
                    serial=serial,
                    atom_name=aname,
                    altloc=altloc,
                    resname="ALA",
                    chain_id="A",
                    resseq=10,
                    x=x,
                    y=y,
                    z=z,
                    occupancy=occ,
                    b_iso=b_iso,
                    element=elem,
                )
            )
            serial += 1
        for resname, resseq, y_base, coord_atom, coord_x, coord_elem in (
            ("HIS", 20, 50.0, "ND1", 2.1, "N"),
            ("CYS", 21, -50.0, "SG", 2.3, "S"),
        ):
            for aname, x, y, z, elem in (
                ("N", 0.0, y_base + 5.0, 0.0, "N"),
                ("CA", 1.0, y_base + 5.0, 0.0, "C"),
                ("C", 0.0, y_base + 6.0, 0.0, "C"),
                (coord_atom, coord_x, y_base, 0.0, coord_elem),
            ):
                lines.append(
                    _pdb_line(
                        record_type="ATOM",
                        serial=serial,
                        atom_name=aname,
                        resname=resname,
                        chain_id="A",
                        resseq=resseq,
                        x=x,
                        y=y,
                        z=z,
                        occupancy=1.0,
                        b_iso=18.0,
                        element=elem,
                    )
                )
                serial += 1
        for aname, x, y, z, elem in (
            ("C1", -1.0, 0.0, 0.0, "C"),
            ("C2", 1.0, 0.0, 0.0, "C"),
            ("C3", 0.0, -1.0, 0.0, "C"),
            ("N4", 0.0, 1.0, 0.0, "N"),
            ("O5", 0.0, 0.0, -1.0, "O"),
            ("S6", 0.0, 0.0, 1.0, "S"),
        ):
            lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name=aname,
                    resname="LIG",
                    chain_id="A",
                    resseq=101,
                    x=x,
                    y=y,
                    z=z,
                    occupancy=1.0,
                    b_iso=20.0,
                    element=elem,
                )
            )
            serial += 1
        for resseq, y_pos in ((201, 50.0), (202, -50.0)):
            lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name="ZN",
                    resname="ZN",
                    chain_id="A",
                    resseq=resseq,
                    x=0.0,
                    y=y_pos,
                    z=0.0,
                    occupancy=1.0,
                    b_iso=19.0,
                    element="ZN",
                )
            )
            serial += 1
        lines.append("END")
        pdb_bytes = ("\n".join(lines) + "\n").encode("ascii")

        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_U07_ZN",
            "parent_model_sha256": inv["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "review_citation": "Same-name ZN and U07 conformer projection fixture.",
            "synthetic_example_only": True,
            "polymer_attestation_citation": "Polymer chain A.",
            "attested_polymer_residue_keys": [
                [1, "A", 10, "", "ALA"],
                [1, "A", 20, "", "HIS"],
                [1, "A", 21, "", "CYS"],
            ],
            "residue_annotations": [
                {
                    "residue_key": [1, "A", 101, "", "LIG"],
                    "classification": "standalone_ligand",
                    "declared_unique_heavy_atom_count": 6,
                    "expected_included": True,
                },
                {
                    "residue_key": [1, "A", 201, "", "ZN"],
                    "classification": "metal_site",
                    "declared_unique_heavy_atom_count": 1,
                },
                {
                    "residue_key": [1, "A", 202, "", "ZN"],
                    "classification": "metal_site",
                    "declared_unique_heavy_atom_count": 1,
                },
            ],
        }
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )
        sel_all_alt = {
            "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_U07_ZN",
            "parent_model_sha256": inv["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "annotation_document_sha256": cls_rec["annotation_document_sha256"],
            "classification_contract_sha256": cls_rec[
                "classification_contract_sha256"
            ],
            "parent_dataset_id": "SYNTH_U07_ZN_DS01",
            "parent_mtz_sha256": "b" * 64,
            "synthetic_example_convention_only": True,
            "user_selected_for_future_trials": False,
            "u11_fixed_parameters": copy.deepcopy(U11_FIXED_SELECTION_PARAMETERS),
            "conventions": _build_resolved_conventions(),
            "flexible_terminal_tail_residues": [],
            "selected_ligand_residue_keys": [[1, "A", 101, "", "LIG"]],
            "selected_metal_atom_keys": [
                [1, "A", 201, "", "ZN", "ZN", ""],
                [1, "A", 202, "", "ZN", "ZN", ""],
            ],
        }

        geom_all_alt = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=sel_all_alt,
        )
        # Both ZN 201 and ZN 202 remain distinct with independent coordination spheres:
        self.assertEqual(geom_all_alt["modeled_metal_site_count"], 2)
        sp_201, sp_202 = geom_all_alt["modeled_metal_site_geometries"]
        self.assertEqual(
            sp_201["metal_atom_key"],
            [1, "A", 201, "", "ZN", "ZN", ""],
        )
        self.assertEqual(
            sp_201["member_atom_keys"],
            [[1, "A", 20, "", "HIS", "ND1", ""]],
        )
        self.assertEqual(sp_201["member_atoms"][0]["distance_a"], 2.1)
        self.assertEqual(
            sp_201["binding_pocket_4a"]["member_atom_keys"],
            [[1, "A", 20, "", "HIS", "ND1", ""]],
        )
        self.assertEqual(
            sp_202["metal_atom_key"],
            [1, "A", 202, "", "ZN", "ZN", ""],
        )
        self.assertEqual(
            sp_202["member_atom_keys"],
            [[1, "A", 21, "", "CYS", "SG", ""]],
        )
        self.assertEqual(sp_202["member_atoms"][0]["distance_a"], 2.3)
        self.assertEqual(
            sp_202["binding_pocket_4a"]["member_atom_keys"],
            [[1, "A", 21, "", "CYS", "SG", ""]],
        )

        # U07 conformer projection is pinned separately from the full verified inventory:
        self.assertNotEqual(
            geom_all_alt["u07_conformer_projection_sha256"],
            geom_all_alt["inventory_sha256"],
        )
        u07_proj = geom_all_alt["u07_conformer_projection"]
        self.assertEqual(u07_proj["full_inventory_atom_count"], 23)
        self.assertEqual(u07_proj["u07_primary_conformer_atom_count"], 21)
        self.assertEqual(u07_proj["u07_secondary_altloc_atom_count"], 2)
        self.assertEqual(u07_proj["disordered_group_count"], 2)
        decisions_by_atom = {
            d["atom_identity_without_altloc"][5]: d
            for d in u07_proj["disordered_group_decisions"]
        }
        # CB (occ 0.50 vs 0.50) tie breaks to 'A':
        self.assertEqual(decisions_by_atom["CB"]["selected_altloc"], "A")
        self.assertEqual(
            decisions_by_atom["CB"]["selection_reason"],
            "equal_max_occupancy_tie_broken_to_altloc_a",
        )
        # CG (occ 0.30 vs 0.70) selects unique max occupancy 'B':
        self.assertEqual(decisions_by_atom["CG"]["selected_altloc"], "B")
        self.assertEqual(
            decisions_by_atom["CG"]["selection_reason"],
            "unique_max_occupancy",
        )

        # Under retain_all_altlocs_with_u07_occ_max_tie_a_projection, all 4 altloc atoms are in the 4.0 A pocket:
        self.assertEqual(
            geom_all_alt["active_atom_inventory_scope"],
            "full_verified_inventory_all_altlocs",
        )
        self.assertEqual(u07_proj["active_conformer_atom_count"], 23)
        self.assertEqual(
            geom_all_alt["ligand_site_geometries"][0]["binding_pocket_4a"][
                "member_atom_keys"
            ],
            [
                [1, "A", 10, "", "ALA", "CB", "A"],
                [1, "A", 10, "", "ALA", "CB", "B"],
                [1, "A", 10, "", "ALA", "CG", "A"],
                [1, "A", 10, "", "ALA", "CG", "B"],
            ],
        )

        # Under u07_occ_max_tie_a_primary_only, only CB altloc A and CG altloc B participate in active geometry:
        sel_u07_only = copy.deepcopy(sel_all_alt)
        sel_u07_only["conventions"]["altloc_conformer_selection_policy"] = (
            "u07_occ_max_tie_a_primary_only"
        )
        geom_u07_only = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=sel_u07_only,
        )
        self.assertEqual(
            geom_u07_only["active_atom_inventory_scope"],
            "u07_occ_max_tie_a_primary_conformer_projection",
        )
        self.assertEqual(
            geom_u07_only["u07_conformer_projection"][
                "active_conformer_atom_count"
            ],
            21,
        )
        self.assertEqual(
            geom_u07_only["u07_conformer_projection_sha256"],
            geom_all_alt["u07_conformer_projection_sha256"],
        )
        self.assertEqual(
            geom_u07_only["ligand_site_geometries"][0]["binding_pocket_4a"][
                "member_atom_keys"
            ],
            [
                [1, "A", 10, "", "ALA", "CB", "A"],
                [1, "A", 10, "", "ALA", "CG", "B"],
            ],
        )

    def test_geometry_source_replay_boundary_authoring_guards_and_tamper_resistance(
        self,
    ) -> None:
        pdb_bytes = _build_local_geometry_boundary_fixture_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = _build_local_geometry_boundary_annotation_doc(inv)
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )
        sel_doc = _build_positive_selection_doc(
            inv, cls_rec, target_id="SYNTH_GEOM_01"
        )
        sel_rec = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
        )
        geom = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            selection_contract_record=sel_rec,
        )

        # Positive verification succeeds on both mapping and raw JSON bytes:
        verified_from_bytes = verify_active_site_local_geometry_record(
            canonical_json_bytes(geom),
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=sel_doc,
            expected_u07_conformer_projection_sha256=geom[
                "u07_conformer_projection_sha256"
            ],
            expected_local_geometry_contract_sha256=geom[
                "local_geometry_contract_sha256"
            ],
        )
        self.assertEqual(verified_from_bytes, geom)

        # 1. Missing source inputs (receipt-only calls) fail closed on both derive and verify.
        for bad_kwargs, expected_msg in (
            (
                {
                    "parent_model_bytes": None,
                    "annotation_document": ann_doc,
                    "selection_document": sel_doc,
                    "inventory_record": inv,
                    "classification_record": cls_rec,
                    "selection_contract_record": sel_rec,
                },
                "requires raw parent_model_bytes",
            ),
            (
                {
                    "parent_model_bytes": pdb_bytes,
                    "annotation_document": None,
                    "selection_document": sel_doc,
                    "inventory_record": inv,
                    "classification_record": cls_rec,
                    "selection_contract_record": sel_rec,
                },
                "requires annotation_document",
            ),
            (
                {
                    "parent_model_bytes": pdb_bytes,
                    "annotation_document": ann_doc,
                    "selection_document": None,
                    "inventory_record": inv,
                    "classification_record": cls_rec,
                    "selection_contract_record": sel_rec,
                },
                "requires selection_document",
            ),
        ):
            with self.assertRaisesRegex(ValueError, expected_msg):
                derive_active_site_local_geometry(**bad_kwargs)
            with self.assertRaisesRegex(ValueError, expected_msg):
                verify_active_site_local_geometry_record(geom, **bad_kwargs)

        # 2. Mismatched optional receipts fail closed.
        other_pdb = _build_positive_12_atom_pdb_bytes()
        other_inv = derive_parent_atom_inventory_from_pdb_bytes(other_pdb)
        with self.assertRaisesRegex(ValueError, "parent_model_sha256 mismatch"):
            derive_active_site_local_geometry(
                parent_model_bytes=pdb_bytes,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                inventory_record=other_inv,
            )

        tampered_sel_rec = copy.deepcopy(sel_rec)
        tampered_sel_rec["parent_dataset_id"] = "TAMPERED_DS"
        with self.assertRaisesRegex(
            ValueError,
            "Supplied selection_contract_record disagrees with recomputed",
        ):
            derive_active_site_local_geometry(
                parent_model_bytes=pdb_bytes,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                selection_contract_record=tampered_sel_rec,
            )

        # 3. Symmetry-expansion policy fails closed in ASU-only Slice 2 derivation.
        symexp_sel_doc = copy.deepcopy(sel_doc)
        symexp_sel_doc["conventions"]["symmetry_mate_inclusion_policy"] = (
            "include_symexp_within_5.0A"
        )
        with self.assertRaisesRegex(
            ValueError, "evaluates ASU-only coordinates"
        ):
            derive_active_site_local_geometry(
                parent_model_bytes=pdb_bytes,
                annotation_document=ann_doc,
                selection_document=symexp_sel_doc,
            )

        # 4. Authoring documents embedding derived-geometry fields or symmetry-expansion flags fail closed.
        for forbidden_key, forbidden_val in (
            ("modeled_metal_site_geometries", []),
            ("metal_coordination_spheres", []),
            ("ligand_site_geometries", []),
            ("ligand_binding_pockets", []),
            ("ligand_b_factor_shells", []),
            ("ligand_receptor_frames", []),
            ("local_geometry_contract_sha256", "0" * 64),
            ("local_geometry_sha256", "0" * 64),
            ("u07_conformer_projection_sha256", "0" * 64),
            ("u11_symmetry_expansion_complete", True),
            ("symmetry_expansion_applied", True),
            ("membership_coordinate_scope", "symmetry_expanded"),
        ):
            bad_ann = copy.deepcopy(ann_doc)
            bad_ann[forbidden_key] = forbidden_val
            with self.assertRaises(ValueError):
                classify_parent_atom_inventory(
                    inv, bad_ann, parent_model_bytes=pdb_bytes
                )
            bad_sel = copy.deepcopy(sel_doc)
            bad_sel[forbidden_key] = forbidden_val
            with self.assertRaises(ValueError):
                validate_active_site_selection_contract(
                    bad_sel,
                    inventory_record=inv,
                    classification_record=cls_rec,
                    annotation_document=ann_doc,
                    parent_model_bytes=pdb_bytes,
                )

        # 5. Altered or rehashed member lists, distances, frame ranks, denominators, or hashes fail verify.
        def _rehash_geom(mutated: dict[str, Any]) -> dict[str, Any]:
            body = copy.deepcopy(mutated)
            body.pop("local_geometry_contract_sha256", None)
            mutated["local_geometry_contract_sha256"] = canonical_json_sha256(
                body
            )
            return mutated

        tamper_mutations = []

        # a) Alter metal coordination member list and rehash
        m_metal = copy.deepcopy(geom)
        m_metal["modeled_metal_site_geometries"][0]["member_atom_keys"].pop()
        m_metal["modeled_metal_site_geometries"][0]["member_atoms"].pop()
        m_metal["modeled_metal_site_geometries"][0]["member_atom_count"] = 0
        tamper_mutations.append(_rehash_geom(m_metal))

        # b) Alter pocket distance and rehash
        m_dist = copy.deepcopy(geom)
        m_dist["ligand_site_geometries"][0]["binding_pocket_4a"][
            "member_atoms"
        ][0]["distance_a"] = 3.125
        tamper_mutations.append(_rehash_geom(m_dist))

        # c) Alter B-shell occupancy denominator and rehash
        m_denom = copy.deepcopy(geom)
        m_denom["ligand_site_geometries"][0]["local_b_factor_shell_4a"][
            "occupancy_denominator"
        ] = 0.5
        tamper_mutations.append(_rehash_geom(m_denom))

        # d) Alter Kabsch frame coordinate_matrix_rank and rehash
        self.assertEqual(
            geom["ligand_site_geometries"][0]["receptor_kabsch_frame_10a"][
                "coordinate_matrix_rank"
            ],
            2,
        )
        m_rank = copy.deepcopy(geom)
        m_rank["ligand_site_geometries"][0]["receptor_kabsch_frame_10a"][
            "coordinate_matrix_rank"
        ] = 1
        tamper_mutations.append(_rehash_geom(m_rank))

        # e) Alter u07_conformer_projection_sha256 and rehash
        m_u07 = copy.deepcopy(geom)
        m_u07["u07_conformer_projection_sha256"] = "f" * 64
        tamper_mutations.append(_rehash_geom(m_u07))

        self.assertEqual(len(tamper_mutations), 5)
        positive_body = {
            k: v
            for k, v in geom.items()
            if k != "local_geometry_contract_sha256"
        }
        for mutated_rec in tamper_mutations:
            self.assertNotEqual(mutated_rec, geom)
            mutated_body = {
                k: v
                for k, v in mutated_rec.items()
                if k != "local_geometry_contract_sha256"
            }
            self.assertNotEqual(mutated_body, positive_body)
            self.assertEqual(
                mutated_rec["local_geometry_contract_sha256"],
                canonical_json_sha256(mutated_body),
            )
            self.assertNotEqual(
                mutated_rec["local_geometry_contract_sha256"],
                geom["local_geometry_contract_sha256"],
            )
            with self.assertRaisesRegex(
                ValueError,
                "Supplied local_geometry_record disagrees with recomputed active-site local geometry",
            ):
                verify_active_site_local_geometry_record(
                    mutated_rec,
                    parent_model_bytes=pdb_bytes,
                    annotation_document=ann_doc,
                    selection_document=sel_doc,
                )

    def test_geometry_order_independence_and_input_immutability(self) -> None:
        pdb_bytes = _build_local_geometry_boundary_fixture_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = _build_local_geometry_boundary_annotation_doc(inv)
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )
        sel_doc = _build_positive_selection_doc(
            inv, cls_rec, target_id="SYNTH_GEOM_01"
        )
        sel_doc["flexible_terminal_tail_residues"] = [
            [1, "A", 11, "", "GLY"],
            [1, "A", 12, "", "VAL"],
        ]

        ann_snapshot = copy.deepcopy(ann_doc)
        sel_snapshot = copy.deepcopy(sel_doc)

        geom_canonical = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=sel_doc,
        )
        self.assertEqual(ann_doc, ann_snapshot)
        self.assertEqual(sel_doc, sel_snapshot)

        # Permute order of attested_polymer_residue_keys, residue_annotations, and flexible_terminal_tail_residues:
        permuted_ann = copy.deepcopy(ann_doc)
        permuted_ann["attested_polymer_residue_keys"] = list(
            reversed(permuted_ann["attested_polymer_residue_keys"])
        )
        permuted_ann["residue_annotations"] = list(
            reversed(permuted_ann["residue_annotations"])
        )
        permuted_cls = classify_parent_atom_inventory(
            inv, permuted_ann, parent_model_bytes=pdb_bytes
        )
        permuted_sel = copy.deepcopy(sel_doc)
        permuted_sel["annotation_document_sha256"] = permuted_cls[
            "annotation_document_sha256"
        ]
        permuted_sel["classification_contract_sha256"] = permuted_cls[
            "classification_contract_sha256"
        ]
        permuted_sel["flexible_terminal_tail_residues"] = list(
            reversed(permuted_sel["flexible_terminal_tail_residues"])
        )
        self.assertEqual(
            permuted_sel["flexible_terminal_tail_residues"],
            [
                [1, "A", 12, "", "VAL"],
                [1, "A", 11, "", "GLY"],
            ],
        )

        geom_permuted_docs = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=permuted_ann,
            selection_document=permuted_sel,
        )
        self.assertNotEqual(
            geom_permuted_docs["annotation_document_sha256"],
            geom_canonical["annotation_document_sha256"],
        )
        self.assertNotEqual(
            geom_permuted_docs["selection_document_sha256"],
            geom_canonical["selection_document_sha256"],
        )
        self.assertEqual(
            geom_permuted_docs["parent_model_sha256"],
            geom_canonical["parent_model_sha256"],
        )
        self.assertEqual(
            geom_permuted_docs["inventory_sha256"],
            geom_canonical["inventory_sha256"],
        )
        self.assertEqual(
            geom_permuted_docs["modeled_metal_site_geometries"],
            geom_canonical["modeled_metal_site_geometries"],
        )
        self.assertEqual(
            geom_permuted_docs["ligand_site_geometries"],
            geom_canonical["ligand_site_geometries"],
        )
        self.assertEqual(
            geom_permuted_docs["u07_conformer_projection"],
            geom_canonical["u07_conformer_projection"],
        )
        self.assertEqual(
            geom_permuted_docs["u07_conformer_projection_sha256"],
            geom_canonical["u07_conformer_projection_sha256"],
        )

        # Also reverse the ATOM and HETATM record ordering in the PDB file itself (renumbering serial 1..N)
        # and verify all derived geometry member lists, distances, frame ranks, denominators, and U07 projections are identical!
        raw_lines = pdb_bytes.decode("ascii").splitlines()
        atom_only = [line for line in raw_lines if line.startswith("ATOM  ")]
        hetatm_only = [line for line in raw_lines if line.startswith("HETATM")]
        reordered_records = list(reversed(atom_only)) + list(
            reversed(hetatm_only)
        )
        renumbered_lines = [
            f"{rec[:6]}{idx:5d}{rec[11:]}"
            for idx, rec in enumerate(reordered_records, start=1)
        ] + ["END"]
        reversed_pdb_bytes = ("\n".join(renumbered_lines) + "\n").encode(
            "ascii"
        )
        self.assertNotEqual(reversed_pdb_bytes, pdb_bytes)
        rev_inv = derive_parent_atom_inventory_from_pdb_bytes(
            reversed_pdb_bytes
        )
        rev_ann = _build_local_geometry_boundary_annotation_doc(rev_inv)
        rev_cls = classify_parent_atom_inventory(
            rev_inv, rev_ann, parent_model_bytes=reversed_pdb_bytes
        )
        rev_sel = _build_positive_selection_doc(
            rev_inv, rev_cls, target_id="SYNTH_GEOM_01"
        )
        rev_sel["flexible_terminal_tail_residues"] = [
            [1, "A", 11, "", "GLY"],
            [1, "A", 12, "", "VAL"],
        ]
        geom_rev_pdb = derive_active_site_local_geometry(
            parent_model_bytes=reversed_pdb_bytes,
            annotation_document=rev_ann,
            selection_document=rev_sel,
        )
        self.assertNotEqual(
            geom_rev_pdb["parent_model_sha256"],
            geom_canonical["parent_model_sha256"],
        )
        self.assertNotEqual(
            geom_rev_pdb["inventory_sha256"],
            geom_canonical["inventory_sha256"],
        )
        self.assertNotEqual(
            geom_rev_pdb["local_geometry_contract_sha256"],
            geom_canonical["local_geometry_contract_sha256"],
        )
        for key in (
            "modeled_metal_site_geometries",
            "ligand_site_geometries",
            "u07_conformer_projection",
            "u07_conformer_projection_sha256",
        ):
            self.assertEqual(geom_rev_pdb[key], geom_canonical[key])

    def test_u07_conformer_tie_rule_and_non_hydrogen_projection_scope(
        self,
    ) -> None:
        # 1. Verify non-H U07 projection scope on the boundary fixture with H and D atoms:
        pdb_bytes = _build_local_geometry_boundary_fixture_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = _build_local_geometry_boundary_annotation_doc(inv)
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )
        sel_doc = _build_positive_selection_doc(
            inv, cls_rec, target_id="SYNTH_GEOM_01"
        )
        geom = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=sel_doc,
        )
        u07_proj = geom["u07_conformer_projection"]
        self.assertEqual(
            u07_proj["population_scope"], "non_hydrogen_heavy_atoms_only"
        )
        self.assertTrue(u07_proj["excludes_hydrogen_and_deuterium"])
        self.assertEqual(geom["u07_projection_status"], "resolved")
        self.assertTrue(geom["u07_projection_complete"])
        self.assertEqual(geom["u07_audit_gaps"], [])
        expected_hd_set = {
            (1, "A", 10, "", "ALA", "H", ""),
            (1, "A", 10, "", "ALA", "D", ""),
            (1, "A", 11, "", "GLY", "H", ""),
            (1, "A", 12, "", "VAL", "H", ""),
            (1, "A", 12, "", "VAL", "D", ""),
            (1, "A", 20, "", "HIS", "HD1", ""),
            (1, "A", 20, "", "HIS", "DD2", ""),
            (1, "A", 101, "", "LIG", "H1", ""),
            (1, "A", 101, "", "LIG", "D1", ""),
        }
        self.assertEqual(u07_proj["full_inventory_atom_count"], 34)
        self.assertEqual(
            u07_proj["excluded_hydrogen_or_deuterium_atom_count"], 9
        )
        self.assertEqual(u07_proj["full_inventory_heavy_atom_count"], 25)
        self.assertEqual(u07_proj["u07_primary_conformer_atom_count"], 25)
        self.assertEqual(
            u07_proj["resolved_primary_conformer_atom_count"], 25
        )
        self.assertEqual(u07_proj["u07_secondary_altloc_atom_count"], 0)
        self.assertEqual(u07_proj["active_conformer_atom_count"], 25)
        self.assertEqual(
            {
                tuple(k)
                for k in u07_proj["excluded_hydrogen_or_deuterium_atom_keys"]
            },
            expected_hd_set,
        )
        for heavy_list_name in (
            "full_inventory_heavy_atom_keys",
            "u07_primary_conformer_atom_keys",
            "resolved_primary_conformer_atom_keys",
            "u07_secondary_altloc_atom_keys",
            "active_conformer_atom_keys",
        ):
            self.assertTrue(
                {tuple(k) for k in u07_proj[heavy_list_name]}.isdisjoint(
                    expected_hd_set
                )
            )
            for ak in u07_proj[heavy_list_name]:
                self.assertNotIn(tuple(ak), expected_hd_set)

        # 2. Verify that an equal-max-occupancy B/C tie on an excluded H/D atom is recorded in
        # excluded_hydrogen_unresolved_tie_groups and u07_audit_gaps without failing non-H
        # u07_occ_max_tie_a_primary_only derivation or polluting non-H U07 conformer lists.
        raw_lines = pdb_bytes.decode("ascii").splitlines()
        h_tie_lines = (
            list(raw_lines[:8])
            + [
                _pdb_line(
                    record_type="ATOM",
                    serial=901,
                    atom_name="HB1",
                    altloc="B",
                    resname="ALA",
                    chain_id="A",
                    resseq=10,
                    x=2.2,
                    y=0.0,
                    z=0.0,
                    occupancy=0.50,
                    b_iso=20.0,
                    element="H",
                ),
                _pdb_line(
                    record_type="ATOM",
                    serial=902,
                    atom_name="HB1",
                    altloc="C",
                    resname="ALA",
                    chain_id="A",
                    resseq=10,
                    x=2.3,
                    y=0.0,
                    z=0.0,
                    occupancy=0.50,
                    b_iso=20.0,
                    element="H",
                ),
            ]
            + list(raw_lines[8:])
        )
        pdb_h_tie = ("\n".join(h_tie_lines) + "\n").encode("ascii")
        inv_h_tie = derive_parent_atom_inventory_from_pdb_bytes(pdb_h_tie)
        ann_h_tie = _build_local_geometry_boundary_annotation_doc(inv_h_tie)
        cls_h_tie = classify_parent_atom_inventory(
            inv_h_tie, ann_h_tie, parent_model_bytes=pdb_h_tie
        )
        sel_h_tie = _build_positive_selection_doc(
            inv_h_tie, cls_h_tie, target_id="SYNTH_GEOM_01"
        )
        sel_h_tie["conventions"]["altloc_conformer_selection_policy"] = (
            "u07_occ_max_tie_a_primary_only"
        )
        geom_h_tie = derive_active_site_local_geometry(
            parent_model_bytes=pdb_h_tie,
            annotation_document=ann_h_tie,
            selection_document=sel_h_tie,
        )
        self.assertTrue(geom_h_tie["u07_projection_complete"])
        self.assertEqual(geom_h_tie["u07_projection_status"], "resolved")
        u07_h_tie = geom_h_tie["u07_conformer_projection"]
        expected_h_tie_hd_set = expected_hd_set | {
            (1, "A", 10, "", "ALA", "HB1", "B"),
            (1, "A", 10, "", "ALA", "HB1", "C"),
        }
        self.assertEqual(u07_h_tie["full_inventory_atom_count"], 36)
        self.assertEqual(
            u07_h_tie["excluded_hydrogen_or_deuterium_atom_count"], 11
        )
        self.assertEqual(u07_h_tie["full_inventory_heavy_atom_count"], 25)
        self.assertEqual(u07_h_tie["u07_primary_conformer_atom_count"], 25)
        self.assertEqual(
            u07_h_tie["resolved_primary_conformer_atom_count"], 25
        )
        self.assertEqual(u07_h_tie["u07_secondary_altloc_atom_count"], 0)
        self.assertEqual(u07_h_tie["active_conformer_atom_count"], 25)
        self.assertEqual(
            {
                tuple(k)
                for k in u07_h_tie["excluded_hydrogen_or_deuterium_atom_keys"]
            },
            expected_h_tie_hd_set,
        )
        for heavy_list_name in (
            "full_inventory_heavy_atom_keys",
            "u07_primary_conformer_atom_keys",
            "resolved_primary_conformer_atom_keys",
            "u07_secondary_altloc_atom_keys",
            "active_conformer_atom_keys",
        ):
            self.assertTrue(
                {tuple(k) for k in u07_h_tie[heavy_list_name]}.isdisjoint(
                    expected_h_tie_hd_set
                )
            )
            for ak in u07_h_tie[heavy_list_name]:
                self.assertNotIn(tuple(ak), expected_h_tie_hd_set)
        self.assertEqual(u07_h_tie["unresolved_tie_count"], 0)
        self.assertEqual(
            u07_h_tie["excluded_hydrogen_unresolved_tie_count"], 1
        )
        self.assertEqual(
            u07_h_tie["excluded_hydrogen_unresolved_tie_groups"][0][
                "atom_identity_without_altloc"
            ],
            [1, "A", 10, "", "ALA", "HB1"],
        )
        self.assertIsNone(
            u07_h_tie["excluded_hydrogen_unresolved_tie_groups"][0][
                "selected_altloc"
            ]
        )
        self.assertEqual(len(geom_h_tie["u07_audit_gaps"]), 1)
        self.assertEqual(
            geom_h_tie["u07_audit_gaps"][0]["gap_type"],
            "unresolved_excluded_hydrogen_conformer_tie",
        )

        # 3. Verify non-H conformer group resolution across:
        #    (a) unique maximum occupancy ('B'=0.35 vs 'C'=0.65 -> selects 'C'),
        #    (b) authorized 'A' tie ('A'=0.50 vs 'B'=0.50 -> selects 'A'),
        #    (c) 'B'/'C' equal-max-occupancy tie without 'A' ('B'=0.50 vs 'C'=0.50, and 'A'=0.20 vs 'B'=0.40 vs 'C'=0.40 -> unresolved),
        #    (d) blank '' / 'B' equal-max-occupancy tie without 'A' (''=0.50 vs 'B'=0.50 -> unresolved).
        def _build_tie_fixture(
            ala10_extra_atoms: tuple[
                tuple[str, str, float, float, float, float, float, str], ...
            ],
            *,
            lig_c1_candidates: tuple[tuple[str, float, float], ...] = (
                ("", -1.0, 1.0),
            ),
        ) -> tuple[bytes, dict[str, Any], dict[str, Any]]:
            lines: list[str] = []
            serial = 1
            base_ala10 = [
                ("N", "", 0.0, 6.0, 0.0, 1.0, 15.0, "N"),
                ("CA", "", 1.0, 6.0, 0.0, 1.0, 15.0, "C"),
                ("C", "", 0.0, 7.0, 0.0, 1.0, 15.0, "C"),
            ] + list(ala10_extra_atoms)
            for aname, alt, x, y, z, occ, b_iso, elem in base_ala10:
                lines.append(
                    _pdb_line(
                        record_type="ATOM",
                        serial=serial,
                        atom_name=aname,
                        altloc=alt,
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=x,
                        y=y,
                        z=z,
                        occupancy=occ,
                        b_iso=b_iso,
                        element=elem,
                    )
                )
                serial += 1
            for alt, x_c1, occ_c1 in lig_c1_candidates:
                lines.append(
                    _pdb_line(
                        record_type="HETATM",
                        serial=serial,
                        atom_name="C1",
                        altloc=alt,
                        resname="LIG",
                        chain_id="A",
                        resseq=101,
                        x=x_c1,
                        y=0.0,
                        z=0.0,
                        occupancy=occ_c1,
                        b_iso=20.0,
                        element="C",
                    )
                )
                serial += 1
            for aname, x, y, z, elem in (
                ("C2", 1.0, 0.0, 0.0, "C"),
                ("C3", 0.0, -1.0, 0.0, "C"),
                ("N4", 0.0, 1.0, 0.0, "N"),
                ("O5", 0.0, 0.0, -1.0, "O"),
                ("S6", 0.0, 0.0, 1.0, "S"),
            ):
                lines.append(
                    _pdb_line(
                        record_type="HETATM",
                        serial=serial,
                        atom_name=aname,
                        resname="LIG",
                        chain_id="A",
                        resseq=101,
                        x=x,
                        y=y,
                        z=z,
                        occupancy=1.0,
                        b_iso=20.0,
                        element=elem,
                    )
                )
                serial += 1
            lines.append("END")
            p_bytes = ("\n".join(lines) + "\n").encode("ascii")
            inv_t = derive_parent_atom_inventory_from_pdb_bytes(p_bytes)
            ann_t = {
                "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": "SYNTH_U07_TIE",
                "parent_model_sha256": inv_t["parent_model_sha256"],
                "inventory_sha256": inv_t["inventory_sha256"],
                "review_citation": "U07 conformer tie test fixture.",
                "synthetic_example_only": True,
                "polymer_attestation_citation": "Polymer ALA 10.",
                "attested_polymer_residue_keys": [[1, "A", 10, "", "ALA"]],
                "residue_annotations": [
                    {
                        "residue_key": [1, "A", 101, "", "LIG"],
                        "classification": "standalone_ligand",
                        "declared_unique_heavy_atom_count": 6,
                        "expected_included": True,
                    }
                ],
            }
            cls_t = classify_parent_atom_inventory(
                inv_t, ann_t, parent_model_bytes=p_bytes
            )
            sel_t = {
                "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": "SYNTH_U07_TIE",
                "parent_model_sha256": inv_t["parent_model_sha256"],
                "inventory_sha256": inv_t["inventory_sha256"],
                "annotation_document_sha256": cls_t[
                    "annotation_document_sha256"
                ],
                "classification_contract_sha256": cls_t[
                    "classification_contract_sha256"
                ],
                "parent_dataset_id": "SYNTH_U07_TIE_DS01",
                "parent_mtz_sha256": "b" * 64,
                "synthetic_example_convention_only": True,
                "user_selected_for_future_trials": False,
                "u11_fixed_parameters": copy.deepcopy(
                    U11_FIXED_SELECTION_PARAMETERS
                ),
                "conventions": _build_resolved_conventions(),
                "flexible_terminal_tail_residues": [],
                "selected_ligand_residue_keys": [[1, "A", 101, "", "LIG"]],
                "selected_metal_atom_keys": [],
            }
            return p_bytes, ann_t, sel_t

        # Case A: B/C equal-max-occupancy tie (0.50/0.50 on CB), A/B/C where B and C tie at max (0.20/0.40/0.40 on CG),
        # and blank/B equal-max-occupancy tie (0.50/0.50 on CD), plus resolved A/B tie (0.50/0.50 on CE) and unique max ('B'=0.35, 'C'=0.65 on NZ).
        pdb_ties, ann_ties, sel_ties = _build_tie_fixture(
            (
                ("CB", "B", 3.0, 0.0, 0.0, 0.50, 20.0, "C"),
                ("CB", "C", 3.2, 0.0, 0.0, 0.50, 22.0, "C"),
                ("CG", "A", 3.3, 0.0, 0.0, 0.20, 20.0, "C"),
                ("CG", "B", 3.4, 0.0, 0.0, 0.40, 21.0, "C"),
                ("CG", "C", 3.5, 0.0, 0.0, 0.40, 22.0, "C"),
                ("CD", "", 3.6, 0.0, 0.0, 0.50, 20.0, "C"),
                ("CD", "B", 3.7, 0.0, 0.0, 0.50, 22.0, "C"),
                ("CE", "A", 3.8, 0.0, 0.0, 0.50, 20.0, "C"),
                ("CE", "B", 3.9, 0.0, 0.0, 0.50, 22.0, "C"),
                ("NZ", "B", 2.8, 0.0, 0.0, 0.35, 19.0, "N"),
                ("NZ", "C", 2.9, 0.0, 0.0, 0.65, 21.0, "N"),
            )
        )

        # Under retain_all_altlocs_with_u07_occ_max_tie_a_projection, full-altloc geometry succeeds
        # and explicitly marks the U07 primary projection as incomplete / unresolved_tie:
        geom_ties_all = derive_active_site_local_geometry(
            parent_model_bytes=pdb_ties,
            annotation_document=ann_ties,
            selection_document=sel_ties,
        )
        self.assertEqual(geom_ties_all["u07_projection_status"], "unresolved_tie")
        self.assertFalse(geom_ties_all["u07_projection_complete"])
        u07_ties = geom_ties_all["u07_conformer_projection"]
        self.assertEqual(u07_ties["u07_projection_status"], "unresolved_tie")
        self.assertFalse(u07_ties["u07_projection_complete"])
        self.assertIsNone(u07_ties["u07_primary_conformer_atom_keys"])
        self.assertIsNone(u07_ties["u07_primary_conformer_atom_count"])
        self.assertEqual(u07_ties["unresolved_tie_count"], 3)
        self.assertEqual(u07_ties["unresolved_tie_atom_count"], 7)
        self.assertEqual(len(geom_ties_all["u07_audit_gaps"]), 3)

        decisions_by_name = {
            d["atom_identity_without_altloc"][5]: d
            for d in u07_ties["disordered_group_decisions"]
        }
        for unresolved_name, expected_tied_altlocs in (
            ("CB", ["B", "C"]),
            ("CG", ["B", "C"]),
            ("CD", ["", "B"]),
        ):
            dec = decisions_by_name[unresolved_name]
            self.assertEqual(dec["resolution_status"], "unresolved_tie")
            self.assertFalse(dec["tie_resolved"])
            self.assertIsNone(dec["selected_altloc"])
            self.assertIsNone(dec["selected_atom_identity_key"])
            self.assertEqual(
                dec["tied_max_occupancy_altlocs"], expected_tied_altlocs
            )
            self.assertEqual(
                dec["selection_reason"],
                "unresolved_equal_max_occupancy_tie_without_altloc_a",
            )

        self.assertEqual(decisions_by_name["CE"]["resolution_status"], "resolved")
        self.assertTrue(decisions_by_name["CE"]["tie_resolved"])
        self.assertEqual(decisions_by_name["CE"]["selected_altloc"], "A")
        self.assertEqual(
            decisions_by_name["CE"]["selection_reason"],
            "equal_max_occupancy_tie_broken_to_altloc_a",
        )
        self.assertEqual(decisions_by_name["NZ"]["resolution_status"], "resolved")
        self.assertTrue(decisions_by_name["NZ"]["tie_resolved"])
        self.assertEqual(decisions_by_name["NZ"]["selected_altloc"], "C")
        self.assertEqual(
            decisions_by_name["NZ"]["selection_reason"],
            "unique_max_occupancy",
        )

        # Replay verification succeeds on the retain-all-altlocs receipt with unresolved U07 ties:
        verified_ties_all = verify_active_site_local_geometry_record(
            geom_ties_all,
            parent_model_bytes=pdb_ties,
            annotation_document=ann_ties,
            selection_document=sel_ties,
        )
        self.assertEqual(verified_ties_all, geom_ties_all)

        # Requesting u07_occ_max_tie_a_primary_only fails closed on the unresolved non-H ties:
        sel_ties_primary = copy.deepcopy(sel_ties)
        sel_ties_primary["conventions"]["altloc_conformer_selection_policy"] = (
            "u07_occ_max_tie_a_primary_only"
        )
        with self.assertRaisesRegex(
            ValueError,
            "Cannot derive active-site local geometry under altloc_conformer_selection_policy='u07_occ_max_tie_a_primary_only'",
        ):
            derive_active_site_local_geometry(
                parent_model_bytes=pdb_ties,
                annotation_document=ann_ties,
                selection_document=sel_ties_primary,
            )

        # Case B: Unresolved B/C tie on the selected ligand's own C1 atom fails closed under
        # primary-dependent unweighted_unique_heavy_atoms centroid even when retain_all_altlocs is used,
        # but succeeds under occupancy_weighted_heavy_atoms centroid with explicit u07_audit_gaps!
        pdb_lig_tie, ann_lig_tie, sel_lig_tie = _build_tie_fixture(
            (),
            lig_c1_candidates=(("B", -1.0, 0.50), ("C", -1.2, 0.50)),
        )
        with self.assertRaisesRegex(
            ValueError,
            "Selected ligand .* has unresolved U07 heavy-atom conformer tie",
        ):
            derive_active_site_local_geometry(
                parent_model_bytes=pdb_lig_tie,
                annotation_document=ann_lig_tie,
                selection_document=sel_lig_tie,
            )
        sel_lig_occ = copy.deepcopy(sel_lig_tie)
        sel_lig_occ["conventions"]["ligand_centroid_convention"] = (
            "occupancy_weighted_heavy_atoms"
        )
        geom_lig_occ = derive_active_site_local_geometry(
            parent_model_bytes=pdb_lig_tie,
            annotation_document=ann_lig_tie,
            selection_document=sel_lig_occ,
        )
        self.assertFalse(geom_lig_occ["u07_projection_complete"])
        self.assertEqual(geom_lig_occ["u07_projection_status"], "unresolved_tie")
        self.assertIsNone(
            geom_lig_occ["u07_conformer_projection"][
                "u07_primary_conformer_atom_keys"
            ]
        )
        self.assertEqual(len(geom_lig_occ["u07_audit_gaps"]), 1)

    def test_strict_selection_contract_record_type_and_canonical_json_comparison(
        self,
    ) -> None:
        pdb_bytes = _build_local_geometry_boundary_fixture_pdb_bytes()
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann_doc = _build_local_geometry_boundary_annotation_doc(inv)
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=pdb_bytes
        )
        sel_doc = _build_positive_selection_doc(
            inv, cls_rec, target_id="SYNTH_GEOM_01"
        )
        sel_rec = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=ann_doc,
            parent_model_bytes=pdb_bytes,
        )
        geom = derive_active_site_local_geometry(
            parent_model_bytes=pdb_bytes,
            annotation_document=ann_doc,
            selection_document=sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            selection_contract_record=sel_rec,
        )

        def _rehash_sel(rec: dict[str, Any]) -> dict[str, Any]:
            rehashed = copy.deepcopy(rec)
            without_sha = {
                k: v
                for k, v in rehashed.items()
                if k != "selection_contract_sha256"
            }
            rehashed["selection_contract_sha256"] = canonical_json_sha256(
                without_sha
            )
            return rehashed

        # Mutate top-level bools (True -> 1, False -> 0) and nested model_num (1 -> True)
        # in selection_contract_record; both un-rehashed and rehashed forms must fail closed
        # in both derive_active_site_local_geometry and verify_active_site_local_geometry_record.
        bool_int_mutations: list[dict[str, Any]] = []
        for top_key, replacement_val in (
            ("selection_complete", 1),
            ("all_conventions_resolved", 1),
            ("parent_bytes_verified", 1),
            ("synthetic_example_convention_only", 1),
            ("user_selected_for_future_trials", 0),
        ):
            m_unrehashed = copy.deepcopy(sel_rec)
            self.assertIsInstance(m_unrehashed[top_key], bool)
            m_unrehashed[top_key] = replacement_val
            bool_int_mutations.append(m_unrehashed)
            bool_int_mutations.append(_rehash_sel(m_unrehashed))

        # Nested model_num 1 -> True in selected_ligand_residue_keys and selected_metal_atom_keys:
        m_nested_lig = copy.deepcopy(sel_rec)
        m_nested_lig["selected_ligand_residue_keys"][0][0] = True
        bool_int_mutations.append(m_nested_lig)
        bool_int_mutations.append(_rehash_sel(m_nested_lig))

        m_nested_metal = copy.deepcopy(sel_rec)
        m_nested_metal["selected_metal_atom_keys"][0][0] = True
        bool_int_mutations.append(m_nested_metal)
        bool_int_mutations.append(_rehash_sel(m_nested_metal))

        for bad_sel_rec in bool_int_mutations:
            with self.assertRaises(ValueError):
                derive_active_site_local_geometry(
                    parent_model_bytes=pdb_bytes,
                    annotation_document=ann_doc,
                    selection_document=sel_doc,
                    selection_contract_record=bad_sel_rec,
                )
            with self.assertRaises(ValueError):
                verify_active_site_local_geometry_record(
                    geom,
                    parent_model_bytes=pdb_bytes,
                    annotation_document=ann_doc,
                    selection_document=sel_doc,
                    selection_contract_record=bad_sel_rec,
                )

    def test_exact_binary64_rational_rank_all_pairs_diameter_and_numerical_scope_disclosure(
        self,
    ) -> None:
        def _build_and_derive_frame(
            ala10_atoms: tuple[tuple[str, float, float, float, str], ...],
            *,
            extra_ala11_atoms: tuple[tuple[str, float, float, float, str], ...] = (),
            require_usable: bool = False,
        ) -> tuple[dict[str, Any], bytes, dict[str, Any], dict[str, Any]]:
            lines: list[str] = []
            serial = 1
            for aname, x, y, z, elem in ala10_atoms:
                lines.append(
                    _pdb_line(
                        record_type="ATOM",
                        serial=serial,
                        atom_name=aname,
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=x,
                        y=y,
                        z=z,
                        occupancy=1.0,
                        b_iso=20.0,
                        element=elem,
                    )
                )
                serial += 1
            for aname, x, y, z, elem in extra_ala11_atoms:
                lines.append(
                    _pdb_line(
                        record_type="ATOM",
                        serial=serial,
                        atom_name=aname,
                        resname="ALA",
                        chain_id="A",
                        resseq=11,
                        x=x,
                        y=y,
                        z=z,
                        occupancy=1.0,
                        b_iso=20.0,
                        element=elem,
                    )
                )
                serial += 1
            for aname, x, y, z, elem in (
                ("C1", -1.0, 0.0, 0.0, "C"),
                ("C2", 1.0, 0.0, 0.0, "C"),
                ("C3", 0.0, -1.0, 0.0, "C"),
                ("N4", 0.0, 1.0, 0.0, "N"),
                ("O5", 0.0, 0.0, -1.0, "O"),
                ("S6", 0.0, 0.0, 1.0, "S"),
            ):
                lines.append(
                    _pdb_line(
                        record_type="HETATM",
                        serial=serial,
                        atom_name=aname,
                        resname="LIG",
                        chain_id="A",
                        resseq=101,
                        x=x,
                        y=y,
                        z=z,
                        occupancy=1.0,
                        b_iso=20.0,
                        element=elem,
                    )
                )
                serial += 1
            lines.append("END")
            pdb_b = ("\n".join(lines) + "\n").encode("ascii")
            inv_r = derive_parent_atom_inventory_from_pdb_bytes(pdb_b)
            attested = [[1, "A", 10, "", "ALA"]]
            if extra_ala11_atoms:
                attested.append([1, "A", 11, "", "ALA"])
            ann_d = {
                "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": "SYNTH_EXACT_RANK",
                "parent_model_sha256": inv_r["parent_model_sha256"],
                "inventory_sha256": inv_r["inventory_sha256"],
                "review_citation": "Exact rational binary64 rank and all-pairs diameter test fixture.",
                "synthetic_example_only": True,
                "polymer_attestation_citation": "Polymer chain A.",
                "attested_polymer_residue_keys": attested,
                "residue_annotations": [
                    {
                        "residue_key": [1, "A", 101, "", "LIG"],
                        "classification": "standalone_ligand",
                        "declared_unique_heavy_atom_count": 6,
                        "expected_included": True,
                    }
                ],
            }
            cls_r = classify_parent_atom_inventory(
                inv_r, ann_d, parent_model_bytes=pdb_b
            )
            sel_d = {
                "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": "SYNTH_EXACT_RANK",
                "parent_model_sha256": inv_r["parent_model_sha256"],
                "inventory_sha256": inv_r["inventory_sha256"],
                "annotation_document_sha256": cls_r[
                    "annotation_document_sha256"
                ],
                "classification_contract_sha256": cls_r[
                    "classification_contract_sha256"
                ],
                "parent_dataset_id": "SYNTH_EXACT_RANK_DS01",
                "parent_mtz_sha256": "b" * 64,
                "synthetic_example_convention_only": True,
                "user_selected_for_future_trials": False,
                "u11_fixed_parameters": copy.deepcopy(
                    U11_FIXED_SELECTION_PARAMETERS
                ),
                "conventions": _build_resolved_conventions(),
                "flexible_terminal_tail_residues": [],
                "selected_ligand_residue_keys": [[1, "A", 101, "", "LIG"]],
                "selected_metal_atom_keys": [],
            }
            geom_r = derive_active_site_local_geometry(
                parent_model_bytes=pdb_b,
                annotation_document=ann_d,
                selection_document=sel_d,
                require_usable_frames=require_usable,
            )
            return geom_r, pdb_b, ann_d, sel_d

        # 1. Counterexample #1495 (and #1503 independent arithmetic check):
        # C=(0.0,0.0,0.0), CA=(0.3,0.3,0.9), N=(0.9,0.9,2.7).
        # In float64 arithmetic, (0.3 * 2.7) and (0.9 * 0.9) both round to 0.81 (repr == "0.81") and cancel to 0.0,
        # but in exact IEEE-754 binary64 rational coordinates (Fraction.from_float), 3 * Fraction.from_float(0.3) != Fraction.from_float(0.9),
        # so the 3 points have exact affine rank 2 and a strictly positive exact rational cross-product witness.
        self.assertEqual(repr(ieee754_binary64(0.3 * 2.7)), "0.81")
        self.assertEqual(repr(ieee754_binary64(0.9 * 0.9)), "0.81")
        self.assertEqual(ieee754_binary64(0.3 * 2.7 - 0.9 * 0.9), 0.0)
        f03 = Fraction.from_float(0.3)
        f09 = Fraction.from_float(0.9)
        f27 = Fraction.from_float(2.7)
        self.assertEqual(f03, Fraction(5404319552844595, 18014398509481984))
        self.assertEqual(f09, Fraction(8106479329266893, 9007199254740992))
        self.assertEqual(f27, Fraction(6079859496950170, 2251799813685248))
        # Independent exact cross product b1 x v_ca where b1 = N - C = (f09, f09, f27) and v_ca = CA - C = (f03, f03, f09):
        cx_expected = f09 * f09 - f27 * f03
        cy_expected = f27 * f03 - f09 * f09
        cz_expected = Fraction(0, 1)
        cross_norm_sq_expected = (
            cx_expected * cx_expected
            + cy_expected * cy_expected
            + cz_expected * cz_expected
        )
        self.assertEqual(
            cx_expected,
            Fraction(
                1351079888211149,
                81129638414606681695789005144064,
            ),
        )
        self.assertEqual(
            cy_expected,
            Fraction(
                -1351079888211149,
                81129638414606681695789005144064,
            ),
        )
        self.assertEqual(
            cross_norm_sq_expected,
            Fraction(
                1825416864328650878587207900201,
                3291009114642412084309938365114701009965471731267159726697218048,
            ),
        )

        geom_c1495, pdb_c1495, ann_c1495, sel_c1495 = _build_and_derive_frame(
            (
                ("C", 0.0, 0.0, 0.0, "C"),
                ("CA", 0.3, 0.3, 0.9, "C"),
                ("N", 0.9, 0.9, 2.7, "N"),
            ),
            require_usable=True,
        )
        frame_c1495 = geom_c1495["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(
            frame_c1495["rank_numerical_domain"],
            "exact_rational_over_ieee754_binary64_coordinates",
        )
        self.assertEqual(
            frame_c1495["frame_usability_scope"],
            "count_at_least_3_and_exact_affine_rank_at_least_2_only_numerical_conditioning_and_kabsch_fit_not_assessed",
        )
        self.assertEqual(frame_c1495["coordinate_matrix_rank"], 2)
        self.assertTrue(frame_c1495["frame_usable"])
        self.assertEqual(
            frame_c1495["frame_status"], RECEPTOR_FRAME_STATUS_USABLE
        )
        self.assertEqual(
            frame_c1495["rank_basis_origin_atom_key"],
            [1, "A", 10, "", "ALA", "C", ""],
        )
        self.assertEqual(
            frame_c1495["rank_1_witness_atom_keys"],
            [
                [1, "A", 10, "", "ALA", "C", ""],
                [1, "A", 10, "", "ALA", "N", ""],
            ],
        )
        self.assertEqual(
            frame_c1495["rank_2_witness_atom_keys"],
            [
                [1, "A", 10, "", "ALA", "C", ""],
                [1, "A", 10, "", "ALA", "N", ""],
                [1, "A", 10, "", "ALA", "CA", ""],
            ],
        )
        self.assertEqual(
            frame_c1495["rank_2_witness_cross_product_exact_rational_xyz"],
            [
                "1351079888211149/81129638414606681695789005144064",
                "-1351079888211149/81129638414606681695789005144064",
                "0",
            ],
        )
        self.assertEqual(
            frame_c1495["rank_2_witness_cross_product_norm_sq_exact_rational"],
            "1825416864328650878587207900201/3291009114642412084309938365114701009965471731267159726697218048",
        )
        self.assertGreater(
            frame_c1495[
                "rank_2_witness_cross_product_norm_sq_binary64_display_a4"
            ],
            0.0,
        )
        self.assertEqual(
            frame_c1495[
                "rank_2_witness_cross_product_norm_sq_binary64_display_a4"
            ],
            float(cross_norm_sq_expected),
        )
        for status_key, reason_key in (
            (
                "max_pairwise_distance_sq_binary64_display_status",
                "max_pairwise_distance_sq_binary64_display_unavailable_reason",
            ),
            (
                "rank_1_witness_vector_norm_sq_binary64_display_status",
                "rank_1_witness_vector_norm_sq_binary64_display_unavailable_reason",
            ),
            (
                "rank_2_witness_cross_product_norm_sq_binary64_display_status",
                "rank_2_witness_cross_product_norm_sq_binary64_display_unavailable_reason",
            ),
            (
                "rank_3_witness_scalar_triple_product_abs_binary64_display_status",
                "rank_3_witness_scalar_triple_product_abs_binary64_display_unavailable_reason",
            ),
        ):
            self.assertEqual(
                frame_c1495[status_key], BINARY64_DISPLAY_STATUS_AVAILABLE
            )
            self.assertIsNone(frame_c1495[reason_key])
        self.assertIsNone(frame_c1495["rank_3_witness_atom_keys"])
        self.assertEqual(
            frame_c1495[
                "rank_3_witness_scalar_triple_product_abs_exact_rational"
            ],
            "0",
        )
        verify_active_site_local_geometry_record(
            geom_c1495,
            parent_model_bytes=pdb_c1495,
            annotation_document=ann_c1495,
            selection_document=sel_c1495,
            require_usable_frames=True,
        )

        # Contrast with dyadic scaling C=(0,0,0), CA=(0.3,0.3,0.9), N=(0.6,0.6,1.8), which IS genuinely collinear in binary64:
        geom_dyadic, _, _, _ = _build_and_derive_frame(
            (
                ("C", 0.0, 0.0, 0.0, "C"),
                ("CA", 0.3, 0.3, 0.9, "C"),
                ("N", 0.6, 0.6, 1.8, "N"),
            ),
            require_usable=False,
        )
        f_dyadic = geom_dyadic["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_dyadic["coordinate_matrix_rank"], 1)
        self.assertFalse(f_dyadic["frame_usable"])
        self.assertEqual(
            f_dyadic["frame_status"], RECEPTOR_FRAME_STATUS_COLLINEAR_RANK_1
        )
        self.assertIsNone(f_dyadic["rank_2_witness_atom_keys"])
        self.assertEqual(
            f_dyadic["rank_2_witness_cross_product_norm_sq_exact_rational"],
            "0",
        )

        # 2. Counterexample #1493: all-pairs squared distance maximum vs origin-relative distance:
        # (a) Collinear C=(0,0,6), CA=(1,0,6), N=(-1,0,6) has all-pairs max squared distance 4.0 (CA to N), not 1.0 (from C):
        geom_c1493, _, _, _ = _build_and_derive_frame(
            (
                ("C", 0.0, 0.0, 6.0, "C"),
                ("CA", 1.0, 0.0, 6.0, "C"),
                ("N", -1.0, 0.0, 6.0, "N"),
            ),
            require_usable=False,
        )
        f_c1493 = geom_c1493["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_c1493["coordinate_matrix_rank"], 1)
        self.assertEqual(f_c1493["max_pairwise_distance_sq_a2"], 4.0)
        self.assertEqual(
            f_c1493["max_pairwise_distance_sq_exact_rational"], "4"
        )
        self.assertEqual(
            f_c1493["max_pairwise_distance_witness_atom_keys"],
            [
                [1, "A", 10, "", "ALA", "CA", ""],
                [1, "A", 10, "", "ALA", "N", ""],
            ],
        )
        self.assertEqual(
            f_c1493["rank_1_witness_vector_norm_sq_exact_rational"], "1"
        )

        # (b) Rank-2 right triangle C=(0,6,0), CA=(1,6,0), N=(0,7,0) where hypotenuse is CA-N (d^2 = 2.0) and legs from C are 1.0:
        geom_tri, _, _, _ = _build_and_derive_frame(
            (
                ("C", 0.0, 6.0, 0.0, "C"),
                ("CA", 1.0, 6.0, 0.0, "C"),
                ("N", 0.0, 7.0, 0.0, "N"),
            ),
            require_usable=True,
        )
        f_tri = geom_tri["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_tri["coordinate_matrix_rank"], 2)
        self.assertEqual(f_tri["max_pairwise_distance_sq_a2"], 2.0)
        self.assertEqual(f_tri["max_pairwise_distance_sq_exact_rational"], "2")
        self.assertEqual(
            f_tri["max_pairwise_distance_witness_atom_keys"],
            [
                [1, "A", 10, "", "ALA", "CA", ""],
                [1, "A", 10, "", "ALA", "N", ""],
            ],
        )

        # (c) Rank-3 noncoplanar case where max pairwise distance squared is between ALA 11 CA=(-2,6,0) and ALA 11 N=(2,6,0) (d^2 = 16.0):
        geom_r3_diam, _, _, _ = _build_and_derive_frame(
            (
                ("C", 0.0, 6.0, 0.0, "C"),
                ("CA", 1.0, 6.0, 0.0, "C"),
                ("N", 0.0, 7.0, 0.0, "N"),
            ),
            extra_ala11_atoms=(
                ("C", 0.0, 6.0, 2.0, "C"),
                ("CA", -2.0, 6.0, 0.0, "C"),
                ("N", 2.0, 6.0, 0.0, "N"),
            ),
            require_usable=True,
        )
        f_r3_diam = geom_r3_diam["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_r3_diam["coordinate_matrix_rank"], 3)
        self.assertEqual(f_r3_diam["max_pairwise_distance_sq_a2"], 16.0)
        self.assertEqual(
            f_r3_diam["max_pairwise_distance_sq_exact_rational"], "16"
        )
        self.assertEqual(
            f_r3_diam["max_pairwise_distance_witness_atom_keys"],
            [
                [1, "A", 11, "", "ALA", "CA", ""],
                [1, "A", 11, "", "ALA", "N", ""],
            ],
        )
        self.assertEqual(len(f_r3_diam["rank_3_witness_atom_keys"]), 4)
        self.assertNotEqual(
            f_r3_diam[
                "rank_3_witness_scalar_triple_product_abs_exact_rational"
            ],
            "0",
        )
        self.assertGreater(
            f_r3_diam[
                "rank_3_witness_scalar_triple_product_abs_binary64_display_a3"
            ],
            0.0,
        )

        # (d) Degenerate coincident rank-0 case:
        geom_deg0, _, _, _ = _build_and_derive_frame(
            (
                ("C", 0.0, 6.0, 0.0, "C"),
                ("CA", 0.0, 6.0, 0.0, "C"),
                ("N", 0.0, 6.0, 0.0, "N"),
            ),
            require_usable=False,
        )
        f_deg0 = geom_deg0["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_deg0["coordinate_matrix_rank"], 0)
        self.assertEqual(f_deg0["max_pairwise_distance_sq_a2"], 0.0)
        self.assertEqual(
            f_deg0["max_pairwise_distance_sq_exact_rational"], "0"
        )
        self.assertIsNone(f_deg0["max_pairwise_distance_witness_atom_keys"])

        # 3. Numerical scope disclosure on top-level receipt and all site geometry blocks:
        pdb_b_full = _build_local_geometry_boundary_fixture_pdb_bytes()
        inv_full = derive_parent_atom_inventory_from_pdb_bytes(pdb_b_full)
        ann_full = _build_local_geometry_boundary_annotation_doc(inv_full)
        cls_full = classify_parent_atom_inventory(
            inv_full, ann_full, parent_model_bytes=pdb_b_full
        )
        sel_full = _build_positive_selection_doc(
            inv_full, cls_full, target_id="SYNTH_GEOM_01"
        )
        geom_full = derive_active_site_local_geometry(
            parent_model_bytes=pdb_b_full,
            annotation_document=ann_full,
            selection_document=sel_full,
        )
        self.assertEqual(
            geom_full["distance_membership_arithmetic_model"],
            "ieee754_binary64_subtract_square_sum_sqrt_vs_binary64_cutoff",
        )
        self.assertFalse(geom_full["exact_source_decimal_geometry_predicate"])
        self.assertEqual(
            geom_full["kabsch_frame_rank_numerical_domain"],
            "exact_rational_over_ieee754_binary64_coordinates",
        )
        self.assertEqual(
            geom_full["kabsch_frame_usability_scope"],
            "count_at_least_3_and_exact_affine_rank_at_least_2_only_numerical_conditioning_and_kabsch_fit_not_assessed",
        )
        for sub_block in (
            geom_full["modeled_metal_site_geometries"][0],
            geom_full["ligand_site_geometries"][0]["binding_pocket_4a"],
            geom_full["ligand_site_geometries"][0]["local_b_factor_shell_4a"],
            geom_full["ligand_site_geometries"][0]["receptor_kabsch_frame_10a"],
        ):
            self.assertEqual(
                sub_block["distance_membership_arithmetic_model"],
                "ieee754_binary64_subtract_square_sum_sqrt_vs_binary64_cutoff",
            )
            self.assertFalse(
                sub_block["exact_source_decimal_geometry_predicate"]
            )

        # Forging exact_source_decimal_geometry_predicate=True fails closed:
        forged_exact_dec = copy.deepcopy(geom_full)
        forged_exact_dec["exact_source_decimal_geometry_predicate"] = True
        with self.assertRaisesRegex(
            ValueError, "exact_source_decimal_geometry_predicate"
        ):
            verify_active_site_local_geometry_record(
                forged_exact_dec,
                parent_model_bytes=pdb_b_full,
                annotation_document=ann_full,
                selection_document=sel_full,
            )

        # 4. Counterexample #1502: admitted extreme binary64 coordinates through the full public
        # raw-parent -> inventory -> classification -> selection -> derive -> verify route where
        # exact rational diagnostic magnitudes exceed the finite IEEE-754 binary64 range (~1.7977e308).
        def _raw_coord_pdb_line(
            *,
            record_type: str,
            serial: int,
            atom_name: str,
            resname: str,
            chain_id: str,
            resseq: int,
            x_col: str,
            y_col: str,
            z_col: str,
            element: str,
        ) -> str:
            if len(atom_name) < 4 and len(element.strip()) == 1:
                atom_col = f" {atom_name:<3s}"
            else:
                atom_col = f"{atom_name:<4s}"[:4]
            return (
                f"{record_type:<6s}"
                f"{serial:>5d}"
                f" "
                f"{atom_col}"
                f" "
                f"{resname:>3s}"
                f" "
                f"{chain_id:1s}"
                f"{resseq:>4d}"
                f" "
                f"   "
                f"{x_col:>8s}"
                f"{y_col:>8s}"
                f"{z_col:>8s}"
                f"{1.00:6.2f}"
                f"{20.00:6.2f}"
                f"          "
                f"{element:>2s}"
            )

        def _build_and_derive_raw_coord_frame(
            ala10_raw_atoms: tuple[tuple[str, str, str, str, str], ...],
            *,
            extra_ala11_raw_atoms: tuple[
                tuple[str, str, str, str, str], ...
            ] = (),
            require_usable: bool = False,
        ) -> tuple[dict[str, Any], bytes, dict[str, Any], dict[str, Any]]:
            lines_raw: list[str] = []
            ser = 1
            for aname, x_s, y_s, z_s, elem in ala10_raw_atoms:
                lines_raw.append(
                    _raw_coord_pdb_line(
                        record_type="ATOM",
                        serial=ser,
                        atom_name=aname,
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x_col=x_s,
                        y_col=y_s,
                        z_col=z_s,
                        element=elem,
                    )
                )
                ser += 1
            for aname, x_s, y_s, z_s, elem in extra_ala11_raw_atoms:
                lines_raw.append(
                    _raw_coord_pdb_line(
                        record_type="ATOM",
                        serial=ser,
                        atom_name=aname,
                        resname="ALA",
                        chain_id="A",
                        resseq=11,
                        x_col=x_s,
                        y_col=y_s,
                        z_col=z_s,
                        element=elem,
                    )
                )
                ser += 1
            for aname, x, y, z, elem in (
                ("C1", -1.0, 0.0, 0.0, "C"),
                ("C2", 1.0, 0.0, 0.0, "C"),
                ("C3", 0.0, -1.0, 0.0, "C"),
                ("N4", 0.0, 1.0, 0.0, "N"),
                ("O5", 0.0, 0.0, -1.0, "O"),
                ("S6", 0.0, 0.0, 1.0, "S"),
            ):
                lines_raw.append(
                    _pdb_line(
                        record_type="HETATM",
                        serial=ser,
                        atom_name=aname,
                        resname="LIG",
                        chain_id="A",
                        resseq=101,
                        x=x,
                        y=y,
                        z=z,
                        occupancy=1.0,
                        b_iso=20.0,
                        element=elem,
                    )
                )
                ser += 1
            lines_raw.append("END")
            raw_pdb_b = ("\n".join(lines_raw) + "\n").encode("ascii")
            inv_raw = derive_parent_atom_inventory_from_pdb_bytes(raw_pdb_b)
            attested_raw = [[1, "A", 10, "", "ALA"]]
            if extra_ala11_raw_atoms:
                attested_raw.append([1, "A", 11, "", "ALA"])
            ann_raw = {
                "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": "SYNTH_EXACT_RANK_OVERFLOW",
                "parent_model_sha256": inv_raw["parent_model_sha256"],
                "inventory_sha256": inv_raw["inventory_sha256"],
                "review_citation": "Exact rational binary64 display overflow test fixture (#1502).",
                "synthetic_example_only": True,
                "polymer_attestation_citation": "Polymer chain A.",
                "attested_polymer_residue_keys": attested_raw,
                "residue_annotations": [
                    {
                        "residue_key": [1, "A", 101, "", "LIG"],
                        "classification": "standalone_ligand",
                        "declared_unique_heavy_atom_count": 6,
                        "expected_included": True,
                    }
                ],
            }
            cls_raw = classify_parent_atom_inventory(
                inv_raw, ann_raw, parent_model_bytes=raw_pdb_b
            )
            sel_raw = {
                "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": "SYNTH_EXACT_RANK_OVERFLOW",
                "parent_model_sha256": inv_raw["parent_model_sha256"],
                "inventory_sha256": inv_raw["inventory_sha256"],
                "annotation_document_sha256": cls_raw[
                    "annotation_document_sha256"
                ],
                "classification_contract_sha256": cls_raw[
                    "classification_contract_sha256"
                ],
                "parent_dataset_id": "SYNTH_EXACT_RANK_OVERFLOW_DS01",
                "parent_mtz_sha256": "b" * 64,
                "synthetic_example_convention_only": True,
                "user_selected_for_future_trials": False,
                "u11_fixed_parameters": copy.deepcopy(
                    U11_FIXED_SELECTION_PARAMETERS
                ),
                "conventions": _build_resolved_conventions(),
                "flexible_terminal_tail_residues": [],
                "selected_ligand_residue_keys": [[1, "A", 101, "", "LIG"]],
                "selected_metal_atom_keys": [],
            }
            sel_rec_raw = validate_active_site_selection_contract(
                sel_raw,
                inventory_record=inv_raw,
                classification_record=cls_raw,
                annotation_document=ann_raw,
                parent_model_bytes=raw_pdb_b,
            )
            geom_raw = derive_active_site_local_geometry(
                parent_model_bytes=raw_pdb_b,
                annotation_document=ann_raw,
                selection_document=sel_raw,
                inventory_record=inv_raw,
                classification_record=cls_raw,
                selection_contract_record=sel_rec_raw,
                require_usable_frames=require_usable,
            )
            verified_raw = verify_active_site_local_geometry_record(
                geom_raw,
                parent_model_bytes=raw_pdb_b,
                annotation_document=ann_raw,
                selection_document=sel_raw,
                inventory_record=inv_raw,
                classification_record=cls_raw,
                selection_contract_record=sel_rec_raw,
                require_usable_frames=require_usable,
            )
            self.assertEqual(verified_raw, geom_raw)
            return geom_raw, raw_pdb_b, ann_raw, sel_raw

        # (a) Primary #1502 counterexample: N=(1e154,0,0), CA=(-1e154,0,0), C=(0,0,0).
        # Individual ligand-anchor distances (~1e154, squared ~1e308 < 1.7977e308) and origin-relative
        # displacements from C=(0,0,0) are finite in binary64, whereas all-pairs squared distance
        # between CA and N is ~4e308 > sys.float_info.max.
        q154 = Fraction.from_float(ieee754_binary64(float("1e154")))
        self.assertEqual(q154.denominator, 1)
        exact_pair_sq_1502 = 4 * q154 * q154
        with self.assertRaises(OverflowError):
            float(exact_pair_sq_1502)

        geom_1502, pdb_1502, ann_1502, sel_1502 = (
            _build_and_derive_raw_coord_frame(
                (
                    ("N", "1e154", "0", "0", "N"),
                    ("CA", "-1e154", "0", "0", "C"),
                    ("C", "0", "0", "0", "C"),
                ),
                require_usable=False,
            )
        )
        f_1502 = geom_1502["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_1502["coordinate_matrix_rank"], 1)
        self.assertFalse(f_1502["frame_usable"])
        self.assertEqual(
            f_1502["frame_status"], RECEPTOR_FRAME_STATUS_COLLINEAR_RANK_1
        )
        self.assertIsNone(f_1502["max_pairwise_distance_sq_a2"])
        self.assertEqual(
            f_1502["max_pairwise_distance_sq_binary64_display_status"],
            BINARY64_DISPLAY_STATUS_OVERFLOW,
        )
        self.assertEqual(
            f_1502[
                "max_pairwise_distance_sq_binary64_display_unavailable_reason"
            ],
            BINARY64_DISPLAY_OVERFLOW_REASON,
        )
        self.assertEqual(
            f_1502["max_pairwise_distance_sq_exact_rational"],
            str(exact_pair_sq_1502.numerator),
        )
        self.assertEqual(
            f_1502["max_pairwise_distance_witness_atom_keys"],
            [
                [1, "A", 10, "", "ALA", "CA", ""],
                [1, "A", 10, "", "ALA", "N", ""],
            ],
        )
        self.assertEqual(
            f_1502["rank_1_witness_vector_norm_sq_exact_rational"],
            str((q154 * q154).numerator),
        )
        self.assertEqual(
            f_1502["rank_1_witness_vector_norm_sq_binary64_display_a2"],
            ieee754_binary64(float(q154 * q154)),
        )
        self.assertEqual(
            f_1502["rank_1_witness_vector_norm_sq_binary64_display_status"],
            BINARY64_DISPLAY_STATUS_AVAILABLE,
        )
        self.assertIsNone(
            f_1502[
                "rank_1_witness_vector_norm_sq_binary64_display_unavailable_reason"
            ]
        )

        # (b) Origin C=(-1e154,0,0), CA=(0,0,0), N=(1e154,0,0) overflows BOTH max_pairwise_distance_sq_a2
        # and rank_1_witness_vector_norm_sq_binary64_display_a2:
        geom_1502_b1, _, _, _ = _build_and_derive_raw_coord_frame(
            (
                ("C", "-1e154", "0", "0", "C"),
                ("CA", "0", "0", "0", "C"),
                ("N", "1e154", "0", "0", "N"),
            ),
            require_usable=False,
        )
        f_1502_b1 = geom_1502_b1["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_1502_b1["coordinate_matrix_rank"], 1)
        self.assertIsNone(f_1502_b1["max_pairwise_distance_sq_a2"])
        self.assertIsNone(
            f_1502_b1["rank_1_witness_vector_norm_sq_binary64_display_a2"]
        )
        self.assertEqual(
            f_1502_b1["rank_1_witness_vector_norm_sq_binary64_display_status"],
            BINARY64_DISPLAY_STATUS_OVERFLOW,
        )
        self.assertEqual(
            f_1502_b1[
                "rank_1_witness_vector_norm_sq_binary64_display_unavailable_reason"
            ],
            BINARY64_DISPLAY_OVERFLOW_REASON,
        )
        self.assertEqual(
            f_1502_b1["rank_1_witness_vector_norm_sq_exact_rational"],
            str(exact_pair_sq_1502.numerator),
        )

        # (c) Rank-2 usable frame C=(0,0,0), CA=(1e80,0,0), N=(0,1e80,0) where pairwise distances
        # are finite in binary64 (~2e160) while rank_2_witness_cross_product_norm_sq_binary64_display_a4 (~1e320) overflows:
        q80 = Fraction.from_float(ieee754_binary64(float("1e80")))
        self.assertEqual(q80.denominator, 1)
        geom_r2_ovf, _, _, _ = _build_and_derive_raw_coord_frame(
            (
                ("C", "0", "0", "0", "C"),
                ("CA", "1e80", "0", "0", "C"),
                ("N", "0", "1e80", "0", "N"),
            ),
            require_usable=True,
        )
        f_r2_ovf = geom_r2_ovf["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_r2_ovf["coordinate_matrix_rank"], 2)
        self.assertTrue(f_r2_ovf["frame_usable"])
        self.assertEqual(
            f_r2_ovf["max_pairwise_distance_sq_a2"],
            ieee754_binary64(float(2 * q80 * q80)),
        )
        self.assertEqual(
            f_r2_ovf["max_pairwise_distance_sq_binary64_display_status"],
            BINARY64_DISPLAY_STATUS_AVAILABLE,
        )
        self.assertEqual(
            f_r2_ovf["rank_2_witness_cross_product_norm_sq_exact_rational"],
            str((q80**4).numerator),
        )
        self.assertIsNone(
            f_r2_ovf["rank_2_witness_cross_product_norm_sq_binary64_display_a4"]
        )
        self.assertEqual(
            f_r2_ovf[
                "rank_2_witness_cross_product_norm_sq_binary64_display_status"
            ],
            BINARY64_DISPLAY_STATUS_OVERFLOW,
        )
        self.assertEqual(
            f_r2_ovf[
                "rank_2_witness_cross_product_norm_sq_binary64_display_unavailable_reason"
            ],
            BINARY64_DISPLAY_OVERFLOW_REASON,
        )

        # (d) Rank-3 usable frame where pairwise distances are finite in binary64 (~2e210) while
        # rank_3_witness_scalar_triple_product_abs_binary64_display_a3 (~1e315) overflows:
        q105 = Fraction.from_float(ieee754_binary64(float("1e105")))
        self.assertEqual(q105.denominator, 1)
        geom_r3_ovf, _, _, _ = _build_and_derive_raw_coord_frame(
            (
                ("C", "0", "0", "0", "C"),
                ("CA", "1e105", "0", "0", "C"),
                ("N", "0", "1e105", "0", "N"),
            ),
            extra_ala11_raw_atoms=(
                ("C", "0", "0", "0", "C"),
                ("CA", "0", "0", "1e105", "C"),
                ("N", "1", "0", "0", "N"),
            ),
            require_usable=True,
        )
        f_r3_ovf = geom_r3_ovf["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(f_r3_ovf["coordinate_matrix_rank"], 3)
        self.assertTrue(f_r3_ovf["frame_usable"])
        self.assertEqual(
            f_r3_ovf["max_pairwise_distance_sq_a2"],
            ieee754_binary64(float(2 * q105 * q105)),
        )
        self.assertEqual(
            f_r3_ovf[
                "rank_3_witness_scalar_triple_product_abs_exact_rational"
            ],
            str((q105**3).numerator),
        )
        self.assertIsNone(
            f_r3_ovf[
                "rank_3_witness_scalar_triple_product_abs_binary64_display_a3"
            ]
        )
        self.assertEqual(
            f_r3_ovf[
                "rank_3_witness_scalar_triple_product_abs_binary64_display_status"
            ],
            BINARY64_DISPLAY_STATUS_OVERFLOW,
        )
        self.assertEqual(
            f_r3_ovf[
                "rank_3_witness_scalar_triple_product_abs_binary64_display_unavailable_reason"
            ],
            BINARY64_DISPLAY_OVERFLOW_REASON,
        )

        # (e) Tampering with overflow display value, status, or reason (even when rehashed) fails closed:
        for tam_field, tam_val in (
            ("max_pairwise_distance_sq_a2", 0.0),
            (
                "max_pairwise_distance_sq_binary64_display_status",
                BINARY64_DISPLAY_STATUS_AVAILABLE,
            ),
            (
                "max_pairwise_distance_sq_binary64_display_unavailable_reason",
                None,
            ),
        ):
            tam_rec = copy.deepcopy(geom_1502)
            tam_rec["ligand_site_geometries"][0]["receptor_kabsch_frame_10a"][
                tam_field
            ] = tam_val
            tam_without_sha = {
                k: v
                for k, v in tam_rec.items()
                if k != "local_geometry_contract_sha256"
            }
            tam_rec["local_geometry_contract_sha256"] = canonical_json_sha256(
                stamp_result_free_receipt(tam_without_sha)
            )
            with self.assertRaisesRegex(
                ValueError,
                "Supplied local_geometry_record disagrees with recomputed active-site local geometry",
            ):
                verify_active_site_local_geometry_record(
                    tam_rec,
                    parent_model_bytes=pdb_1502,
                    annotation_document=ann_1502,
                    selection_document=sel_1502,
                )

    def test_metal_binding_pocket_4a_metal_only_coverage_and_nonprimary_metal_anchor_exclusion(
        self,
    ) -> None:
        # Part A (#1496): 4.0 A binding pocket around modeled metal sites, exact 4.0 A boundary (<, lt vs <=, le),
        # H/D exclusion, declared solvent/other-hetatm policy, empty metal pocket, same-name metals,
        # metal-only target (selected_ligand_count == 0) coverage gap, and self-rehashed metal-pocket tampering.
        lines: list[str] = []
        serial = 1
        # Polymer HIS 20 around ZN 201 at (0, 50, 0):
        # - N=(0, 55, 0), CA=(1, 55, 0), C=(0, 56, 0) (distances 5.0..6.0 A, outside 4.0 A pocket)
        # - ND1=(3.0, 50, 0) -> d=3.0 A (< 3.20 A and < 4.0 A)
        # - NE2=(3.2, 50, 0) -> d=3.2 A (== 3.20 A, < 4.0 A)
        # - CE1=(3.5, 50, 0) -> d=3.5 A (> 3.20 A, < 4.0 A: in 4.0 A pocket but NOT 3.20 A sphere!)
        # - CD2=(4.0, 50, 0) -> d=4.0 A (== 4.0 A: in 4.0 A pocket only under <= / le)
        # - CG=(4.5, 50, 0)  -> d=4.5 A (> 4.0 A: excluded from both)
        # - HD1=(1.5, 50, 0), DD2=(2.0, 50, 0) -> H/D excluded from both
        for aname, x, y, z, elem in (
            ("N", 0.0, 55.0, 0.0, "N"),
            ("CA", 1.0, 55.0, 0.0, "C"),
            ("C", 0.0, 56.0, 0.0, "C"),
            ("ND1", 3.0, 50.0, 0.0, "N"),
            ("NE2", 3.2, 50.0, 0.0, "N"),
            ("CE1", 3.5, 50.0, 0.0, "C"),
            ("CD2", 4.0, 50.0, 0.0, "C"),
            ("CG", 4.5, 50.0, 0.0, "C"),
            ("HD1", 1.5, 50.0, 0.0, "H"),
            ("DD2", 2.0, 50.0, 0.0, "D"),
        ):
            lines.append(
                _pdb_line(
                    record_type="ATOM",
                    serial=serial,
                    atom_name=aname,
                    resname="HIS",
                    chain_id="A",
                    resseq=20,
                    x=x,
                    y=y,
                    z=z,
                    occupancy=1.0,
                    b_iso=18.0,
                    element=elem,
                )
            )
            serial += 1

        # Water HOH 301 at (0.0, 53.8, 0.0) -> d=3.8 A from ZN 201 (> 3.20 A, < 4.0 A)
        lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name="O",
                resname="HOH",
                chain_id="A",
                resseq=301,
                x=0.0,
                y=53.8,
                z=0.0,
                occupancy=0.80,
                b_iso=25.0,
                element="O",
            )
        )
        serial += 1

        # Small heterogen SM5 102 (5 heavy atoms) with C1 at (0.0, 46.4, 0.0) -> d=3.6 A from ZN 201
        for aname, x, y, z, elem in (
            ("C1", 0.0, 46.4, 0.0, "C"),
            ("C2", 0.0, 20.0, 0.0, "C"),
            ("C3", 1.0, 20.0, 0.0, "C"),
            ("N4", 2.0, 20.0, 0.0, "N"),
            ("O5", 3.0, 20.0, 0.0, "O"),
        ):
            lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name=aname,
                    resname="SM5",
                    chain_id="A",
                    resseq=102,
                    x=x,
                    y=y,
                    z=z,
                    occupancy=1.0,
                    b_iso=22.0,
                    element=elem,
                )
            )
            serial += 1

        # ZN 201 at (0, 50, 0) and isolated same-element ZN 202 at (0, -80, 0) (empty 3.20 A sphere and empty 4.0 A pocket)
        for resseq, y_pos in ((201, 50.0), (202, -80.0)):
            lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name="ZN",
                    resname="ZN",
                    chain_id="A",
                    resseq=resseq,
                    x=0.0,
                    y=y_pos,
                    z=0.0,
                    occupancy=1.0,
                    b_iso=19.0,
                    element="ZN",
                )
            )
            serial += 1
        lines.append("END")
        pdb_metal_only = ("\n".join(lines) + "\n").encode("ascii")

        inv_mo = derive_parent_atom_inventory_from_pdb_bytes(pdb_metal_only)
        ann_mo = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_METAL_ONLY_1496",
            "parent_model_sha256": inv_mo["parent_model_sha256"],
            "inventory_sha256": inv_mo["inventory_sha256"],
            "review_citation": "Metal-only 4.0 A binding pocket and boundary fixture (#1496).",
            "synthetic_example_only": True,
            "polymer_attestation_citation": "Polymer HIS 20.",
            "attested_polymer_residue_keys": [[1, "A", 20, "", "HIS"]],
            "residue_annotations": [
                {
                    "residue_key": [1, "A", 102, "", "SM5"],
                    "classification": "small_heterogen_below_6_heavy_atoms",
                    "declared_unique_heavy_atom_count": 5,
                },
                {
                    "residue_key": [1, "A", 201, "", "ZN"],
                    "classification": "metal_site",
                    "declared_unique_heavy_atom_count": 1,
                },
                {
                    "residue_key": [1, "A", 202, "", "ZN"],
                    "classification": "metal_site",
                    "declared_unique_heavy_atom_count": 1,
                },
            ],
        }
        cls_mo = classify_parent_atom_inventory(
            inv_mo, ann_mo, parent_model_bytes=pdb_metal_only
        )
        base_sel_mo = {
            "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": "SYNTH_METAL_ONLY_1496",
            "parent_model_sha256": inv_mo["parent_model_sha256"],
            "inventory_sha256": inv_mo["inventory_sha256"],
            "annotation_document_sha256": cls_mo["annotation_document_sha256"],
            "classification_contract_sha256": cls_mo[
                "classification_contract_sha256"
            ],
            "parent_dataset_id": "SYNTH_METAL_ONLY_1496_DS01",
            "parent_mtz_sha256": "b" * 64,
            "synthetic_example_convention_only": True,
            "user_selected_for_future_trials": False,
            "u11_fixed_parameters": copy.deepcopy(U11_FIXED_SELECTION_PARAMETERS),
            "conventions": _build_resolved_conventions(),
            "flexible_terminal_tail_residues": [],
            "selected_ligand_residue_keys": [],
            "selected_metal_atom_keys": [
                [1, "A", 201, "", "ZN", "ZN", ""],
                [1, "A", 202, "", "ZN", "ZN", ""],
            ],
        }

        # Metal-only target has no ligand Kabsch frame -> require_usable_frames=True fails closed!
        with self.assertRaisesRegex(
            ValueError,
            "no_selected_ligand_for_receptor_kabsch_frame",
        ):
            derive_active_site_local_geometry(
                parent_model_bytes=pdb_metal_only,
                annotation_document=ann_mo,
                selection_document=base_sel_mo,
                require_usable_frames=True,
            )

        for op_token, expect_boundary in (
            ("<", False),
            ("lt", False),
            ("<=", True),
            ("le", True),
        ):
            sel_op = copy.deepcopy(base_sel_mo)
            sel_op["conventions"]["distance_boundary_operator"] = op_token
            geom_op = derive_active_site_local_geometry(
                parent_model_bytes=pdb_metal_only,
                annotation_document=ann_mo,
                selection_document=sel_op,
                require_usable_frames=False,
            )
            self.assertEqual(geom_op["selected_ligand_count"], 0)
            self.assertEqual(geom_op["ligand_site_geometries"], [])
            self.assertEqual(geom_op["modeled_metal_site_count"], 2)
            self.assertEqual(geom_op["eligible_modeled_metal_site_count"], 2)
            self.assertEqual(geom_op["excluded_nonprimary_metal_site_count"], 0)
            self.assertFalse(geom_op["all_receptor_frames_usable"])
            self.assertEqual(
                geom_op["local_geometry_status"],
                LOCAL_GEOMETRY_STATUS_COVERAGE_GAP,
            )
            self.assertEqual(len(geom_op["coverage_gaps"]), 1)
            self.assertEqual(
                geom_op["coverage_gaps"][0]["gap_type"],
                "no_selected_ligand_for_receptor_kabsch_frame",
            )
            self.assertEqual(
                geom_op["coverage_gaps"][0]["frame_status"],
                RECEPTOR_FRAME_STATUS_NOT_APPLICABLE_NO_LIGAND,
            )

            m201, m202 = geom_op["modeled_metal_site_geometries"]
            # ZN 201 3.20 A inner sphere: ND1 (3.0) always; NE2 (3.2) only under <=/le; CE1 (3.5) never!
            expected_sphere_201 = (
                [
                    [1, "A", 20, "", "HIS", "ND1", ""],
                    [1, "A", 20, "", "HIS", "NE2", ""],
                ]
                if expect_boundary
                else [[1, "A", 20, "", "HIS", "ND1", ""]]
            )
            self.assertEqual(m201["member_atom_keys"], expected_sphere_201)

            # ZN 201 4.0 A binding pocket: CE1 (3.5), ND1 (3.0), NE2 (3.2) always; CD2 (4.0) only under <=/le!
            mp201 = m201["binding_pocket_4a"]
            self.assertEqual(mp201["cutoff_a"], 4.0)
            self.assertEqual(
                mp201["declared_distance_boundary_operator"], op_token
            )
            expected_pocket_201 = (
                [
                    [1, "A", 20, "", "HIS", "CD2", ""],
                    [1, "A", 20, "", "HIS", "CE1", ""],
                    [1, "A", 20, "", "HIS", "ND1", ""],
                    [1, "A", 20, "", "HIS", "NE2", ""],
                ]
                if expect_boundary
                else [
                    [1, "A", 20, "", "HIS", "CE1", ""],
                    [1, "A", 20, "", "HIS", "ND1", ""],
                    [1, "A", 20, "", "HIS", "NE2", ""],
                ]
            )
            self.assertEqual(mp201["member_atom_keys"], expected_pocket_201)
            self.assertEqual(
                mp201["member_atom_count"], 4 if expect_boundary else 3
            )
            self.assertEqual(
                mp201["member_residue_keys"], [[1, "A", 20, "", "HIS"]]
            )
            excl_reasons_201 = {
                tuple(e["atom_identity_key"]): e["exclusion_reason"]
                for e in mp201["excluded_atoms"]
            }
            self.assertEqual(
                excl_reasons_201[(1, "A", 20, "", "HIS", "HD1", "")],
                "excluded_hydrogen_or_deuterium",
            )
            self.assertEqual(
                excl_reasons_201[(1, "A", 20, "", "HIS", "DD2", "")],
                "excluded_hydrogen_or_deuterium",
            )
            self.assertEqual(
                excl_reasons_201[(1, "A", 20, "", "HIS", "CG", "")],
                "excluded_outside_cutoff",
            )
            if not expect_boundary:
                self.assertEqual(
                    excl_reasons_201[(1, "A", 20, "", "HIS", "CD2", "")],
                    "excluded_at_exact_cutoff_under_strict_lt_operator",
                )

            # ZN 202 at (0, -80, 0) has empty 3.20 A sphere and empty 4.0 A pocket:
            self.assertEqual(m202["member_atom_count"], 0)
            self.assertEqual(m202["member_atom_keys"], [])
            self.assertEqual(m202["binding_pocket_4a"]["member_atom_count"], 0)
            self.assertEqual(m202["binding_pocket_4a"]["member_atom_keys"], [])
            self.assertEqual(
                m202["binding_pocket_4a"]["member_residue_count"], 0
            )
            self.assertEqual(
                m202["binding_pocket_4a"]["member_residue_keys"], []
            )

            verified_mo = verify_active_site_local_geometry_record(
                geom_op,
                parent_model_bytes=pdb_metal_only,
                annotation_document=ann_mo,
                selection_document=sel_op,
                require_usable_frames=False,
            )
            self.assertEqual(verified_mo, geom_op)
            with self.assertRaisesRegex(
                ValueError,
                "no_selected_ligand_for_receptor_kabsch_frame",
            ):
                verify_active_site_local_geometry_record(
                    geom_op,
                    parent_model_bytes=pdb_metal_only,
                    annotation_document=ann_mo,
                    selection_document=sel_op,
                    require_usable_frames=True,
                )

        # Declared solvent_and_other_hetatm_eligibility_policy on metal 4.0 A pocket:
        sel_inc_water = copy.deepcopy(base_sel_mo)
        sel_inc_water["conventions"][
            "solvent_and_other_hetatm_eligibility_policy"
        ] = "include_water_exclude_other_hetatm"
        geom_inc_water = derive_active_site_local_geometry(
            parent_model_bytes=pdb_metal_only,
            annotation_document=ann_mo,
            selection_document=sel_inc_water,
        )
        self.assertEqual(
            geom_inc_water["modeled_metal_site_geometries"][0][
                "binding_pocket_4a"
            ]["member_atom_keys"],
            [
                [1, "A", 20, "", "HIS", "CD2", ""],
                [1, "A", 20, "", "HIS", "CE1", ""],
                [1, "A", 20, "", "HIS", "ND1", ""],
                [1, "A", 20, "", "HIS", "NE2", ""],
                [1, "A", 301, "", "HOH", "O", ""],
            ],
        )

        sel_inc_all = copy.deepcopy(base_sel_mo)
        sel_inc_all["conventions"][
            "solvent_and_other_hetatm_eligibility_policy"
        ] = "include_water_and_other_hetatm"
        geom_inc_all = derive_active_site_local_geometry(
            parent_model_bytes=pdb_metal_only,
            annotation_document=ann_mo,
            selection_document=sel_inc_all,
        )
        self.assertEqual(
            geom_inc_all["modeled_metal_site_geometries"][0][
                "binding_pocket_4a"
            ]["member_atom_keys"],
            [
                [1, "A", 20, "", "HIS", "CD2", ""],
                [1, "A", 20, "", "HIS", "CE1", ""],
                [1, "A", 20, "", "HIS", "ND1", ""],
                [1, "A", 20, "", "HIS", "NE2", ""],
                [1, "A", 102, "", "SM5", "C1", ""],
                [1, "A", 301, "", "HOH", "O", ""],
            ],
        )

        # Self-rehashed altered or omitted metal binding_pocket_4a fails closed:
        for mutate_fn in (
            lambda r: r["modeled_metal_site_geometries"][0][
                "binding_pocket_4a"
            ].update({"member_atom_count": 99}),
            lambda r: r["modeled_metal_site_geometries"][0].pop(
                "binding_pocket_4a", None
            ),
        ):
            tam_mp = copy.deepcopy(geom_inc_all)
            mutate_fn(tam_mp)
            tam_mp_no_sha = {
                k: v
                for k, v in tam_mp.items()
                if k != "local_geometry_contract_sha256"
            }
            tam_mp["local_geometry_contract_sha256"] = canonical_json_sha256(
                stamp_result_free_receipt(tam_mp_no_sha)
            )
            with self.assertRaisesRegex(
                ValueError,
                "Supplied local_geometry_record disagrees with recomputed active-site local geometry",
            ):
                verify_active_site_local_geometry_record(
                    tam_mp,
                    parent_model_bytes=pdb_metal_only,
                    annotation_document=ann_mo,
                    selection_document=sel_inc_all,
                )

        # Part B (#1505): Owned synthetic disordered-metal fixture with unequal occupancy (0.60 / 0.40)
        # and equal-max-occupancy A/B tie (0.50 / 0.50) under u07_occ_max_tie_a_primary_only
        # vs retain_all_altlocs_with_u07_occ_max_tie_a_projection.
        def _build_disordered_metal_fixture(
            occ_a: float, occ_b: float
        ) -> tuple[bytes, dict[str, Any], dict[str, Any]]:
            pdb_lines = [
                _pdb_line(
                    record_type="ATOM",
                    serial=1,
                    atom_name="N",
                    resname="ASP",
                    chain_id="A",
                    resseq=10,
                    x=0.0,
                    y=0.0,
                    z=0.0,
                    occupancy=1.0,
                    b_iso=10.0,
                    element="N",
                ),
                _pdb_line(
                    record_type="ATOM",
                    serial=2,
                    atom_name="CA",
                    resname="ASP",
                    chain_id="A",
                    resseq=10,
                    x=1.0,
                    y=0.0,
                    z=0.0,
                    occupancy=1.0,
                    b_iso=10.0,
                    element="C",
                ),
                _pdb_line(
                    record_type="ATOM",
                    serial=3,
                    atom_name="C",
                    resname="ASP",
                    chain_id="A",
                    resseq=10,
                    x=0.0,
                    y=1.0,
                    z=0.0,
                    occupancy=1.0,
                    b_iso=10.0,
                    element="C",
                ),
                _pdb_line(
                    record_type="ATOM",
                    serial=4,
                    atom_name="OD1",
                    resname="ASP",
                    chain_id="A",
                    resseq=10,
                    x=0.0,
                    y=0.0,
                    z=2.0,
                    occupancy=1.0,
                    b_iso=10.0,
                    element="O",
                ),
                # Water HOH 90 at (0.0, 2.0, 2.0) in owned synthetic fixture:
                _pdb_line(
                    record_type="HETATM",
                    serial=5,
                    atom_name="O",
                    resname="HOH",
                    chain_id="A",
                    resseq=90,
                    x=0.0,
                    y=2.0,
                    z=2.0,
                    occupancy=0.75,
                    b_iso=20.0,
                    element="O",
                ),
                # Disordered CA 98 with altloc A at (0.0, 2.0, 3.2) and altloc B at (0.0, 2.0, 3.4):
                _pdb_line(
                    record_type="HETATM",
                    serial=6,
                    atom_name="CA",
                    altloc="A",
                    resname="CA",
                    chain_id="A",
                    resseq=98,
                    x=0.0,
                    y=2.0,
                    z=3.2,
                    occupancy=occ_a,
                    b_iso=12.0,
                    element="CA",
                ),
                _pdb_line(
                    record_type="HETATM",
                    serial=7,
                    atom_name="CA",
                    altloc="B",
                    resname="CA",
                    chain_id="A",
                    resseq=98,
                    x=0.0,
                    y=2.0,
                    z=3.4,
                    occupancy=occ_b,
                    b_iso=12.0,
                    element="CA",
                ),
                # Distinct modeled metal site CU 99 (single conformer) at (2.0, 0.0, 2.0):
                _pdb_line(
                    record_type="HETATM",
                    serial=8,
                    atom_name="CU",
                    resname="CU",
                    chain_id="A",
                    resseq=99,
                    x=2.0,
                    y=0.0,
                    z=2.0,
                    occupancy=1.0,
                    b_iso=12.0,
                    element="CU",
                ),
            ]
            for idx in range(6):
                pdb_lines.append(
                    _pdb_line(
                        record_type="HETATM",
                        serial=9 + idx,
                        atom_name=f"C{idx + 1}",
                        resname="LIG",
                        chain_id="A",
                        resseq=101,
                        x=float(idx),
                        y=2.0,
                        z=0.0,
                        occupancy=1.0,
                        b_iso=15.0,
                        element="C",
                    )
                )
            pdb_lines.append("END")
            raw_pdb = ("\n".join(pdb_lines) + "\n").encode("ascii")
            inv_d = derive_parent_atom_inventory_from_pdb_bytes(raw_pdb)
            ann_d = {
                "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": "SYNTH_METAL_ALTLOC_1505",
                "parent_model_sha256": inv_d["parent_model_sha256"],
                "inventory_sha256": inv_d["inventory_sha256"],
                "review_citation": "Disordered metal anchor primary-only test fixture (#1505).",
                "synthetic_example_only": True,
                "polymer_attestation_citation": "Polymer ASP 10.",
                "attested_polymer_residue_keys": [[1, "A", 10, "", "ASP"]],
                "residue_annotations": [
                    {
                        "residue_key": [1, "A", 98, "", "CA"],
                        "classification": "metal_site",
                        "declared_unique_heavy_atom_count": 1,
                    },
                    {
                        "residue_key": [1, "A", 99, "", "CU"],
                        "classification": "metal_site",
                        "declared_unique_heavy_atom_count": 1,
                    },
                    {
                        "residue_key": [1, "A", 101, "", "LIG"],
                        "classification": "standalone_ligand",
                        "declared_unique_heavy_atom_count": 6,
                        "expected_included": True,
                    },
                ],
            }
            cls_d = classify_parent_atom_inventory(
                inv_d, ann_d, parent_model_bytes=raw_pdb
            )
            sel_d = {
                "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": "SYNTH_METAL_ALTLOC_1505",
                "parent_model_sha256": inv_d["parent_model_sha256"],
                "inventory_sha256": inv_d["inventory_sha256"],
                "annotation_document_sha256": cls_d[
                    "annotation_document_sha256"
                ],
                "classification_contract_sha256": cls_d[
                    "classification_contract_sha256"
                ],
                "parent_dataset_id": "SYNTH_METAL_ALTLOC_1505_DS01",
                "parent_mtz_sha256": "b" * 64,
                "synthetic_example_convention_only": True,
                "user_selected_for_future_trials": False,
                "u11_fixed_parameters": copy.deepcopy(
                    U11_FIXED_SELECTION_PARAMETERS
                ),
                "conventions": _build_resolved_conventions(),
                "flexible_terminal_tail_residues": [],
                "selected_ligand_residue_keys": [[1, "A", 101, "", "LIG"]],
                "selected_metal_atom_keys": [
                    [1, "A", 98, "", "CA", "CA", "A"],
                    [1, "A", 98, "", "CA", "CA", "B"],
                    [1, "A", 99, "", "CU", "CU", ""],
                ],
            }
            return raw_pdb, ann_d, sel_d

        for occ_a, occ_b, expected_reason in (
            (0.60, 0.40, "unique_max_occupancy"),
            (0.50, 0.50, "equal_max_occupancy_tie_broken_to_altloc_a"),
        ):
            raw_pdb, ann_d, sel_retain = _build_disordered_metal_fixture(
                occ_a, occ_b
            )
            sel_primary = copy.deepcopy(sel_retain)
            sel_primary["conventions"]["altloc_conformer_selection_policy"] = (
                "u07_occ_max_tie_a_primary_only"
            )
            sel_primary["conventions"][
                "solvent_and_other_hetatm_eligibility_policy"
            ] = "include_water_and_other_hetatm"
            geom_primary = derive_active_site_local_geometry(
                parent_model_bytes=raw_pdb,
                annotation_document=ann_d,
                selection_document=sel_primary,
                require_usable_frames=True,
            )
            # Inventory and audit preserve all 3 modeled metal sites, with 2 eligible and 1 excluded non-primary:
            self.assertEqual(geom_primary["modeled_metal_site_count"], 3)
            self.assertEqual(
                geom_primary["eligible_modeled_metal_site_count"], 2
            )
            self.assertEqual(
                geom_primary["excluded_nonprimary_metal_site_count"], 1
            )
            u07_dec = geom_primary["u07_conformer_projection"][
                "disordered_group_decisions"
            ]
            self.assertEqual(len(u07_dec), 1)
            self.assertEqual(u07_dec[0]["selected_altloc"], "A")
            self.assertEqual(u07_dec[0]["selection_reason"], expected_reason)

            ca_a, ca_b, cu_site = geom_primary["modeled_metal_site_geometries"]
            # Primary CA 98 altloc A at (0.0, 2.0, 3.2) under include_water_and_other_hetatm has active 3.20 A sphere (4 members) and active 4.0 A pocket (9 members):
            self.assertEqual(
                ca_a["metal_atom_key"], [1, "A", 98, "", "CA", "CA", "A"]
            )
            self.assertTrue(ca_a["u07_primary_conformer_member"])
            self.assertTrue(ca_a["anchor_conformer_eligible"])
            self.assertEqual(
                ca_a["anchor_conformer_status"],
                METAL_ANCHOR_CONFORMER_STATUS_ELIGIBLE,
            )
            self.assertIsNone(ca_a["anchor_exclusion_reason"])
            self.assertEqual(
                ca_a["site_geometry_status"], METAL_SITE_GEOMETRY_STATUS_DERIVED
            )
            self.assertEqual(ca_a["member_atom_count"], 4)
            self.assertEqual(
                ca_a["member_atom_keys"],
                [
                    [1, "A", 10, "", "ASP", "OD1", ""],
                    [1, "A", 90, "", "HOH", "O", ""],
                    [1, "A", 99, "", "CU", "CU", ""],
                    [1, "A", 101, "", "LIG", "C1", ""],
                ],
            )
            self.assertEqual(
                ca_a["binding_pocket_4a"]["pocket_status"],
                METAL_SITE_GEOMETRY_STATUS_DERIVED,
            )
            self.assertEqual(ca_a["binding_pocket_4a"]["member_atom_count"], 9)
            self.assertEqual(
                ca_a["binding_pocket_4a"]["member_atom_keys"],
                [
                    [1, "A", 10, "", "ASP", "C", ""],
                    [1, "A", 10, "", "ASP", "CA", ""],
                    [1, "A", 10, "", "ASP", "N", ""],
                    [1, "A", 10, "", "ASP", "OD1", ""],
                    [1, "A", 90, "", "HOH", "O", ""],
                    [1, "A", 99, "", "CU", "CU", ""],
                    [1, "A", 101, "", "LIG", "C1", ""],
                    [1, "A", 101, "", "LIG", "C2", ""],
                    [1, "A", 101, "", "LIG", "C3", ""],
                ],
            )

            # Secondary CA 98 altloc B is explicitly excluded/unavailable under u07_occ_max_tie_a_primary_only
            # and never emits an active sphere or pocket counting primary A as its neighbor:
            self.assertEqual(
                ca_b["metal_atom_key"], [1, "A", 98, "", "CA", "CA", "B"]
            )
            self.assertFalse(ca_b["u07_primary_conformer_member"])
            self.assertFalse(ca_b["anchor_conformer_eligible"])
            self.assertEqual(
                ca_b["anchor_conformer_status"],
                METAL_ANCHOR_CONFORMER_STATUS_EXCLUDED_SECONDARY_U07,
            )
            self.assertEqual(
                ca_b["anchor_exclusion_reason"],
                "excluded_secondary_altloc_by_u07_occ_max_tie_a",
            )
            self.assertEqual(
                ca_b["site_geometry_status"],
                METAL_SITE_GEOMETRY_STATUS_UNAVAILABLE_SECONDARY_ANCHOR,
            )
            self.assertEqual(
                ca_b["inner_sphere_status"],
                METAL_SITE_GEOMETRY_STATUS_UNAVAILABLE_SECONDARY_ANCHOR,
            )
            self.assertEqual(
                ca_b["binding_pocket_4a_status"],
                METAL_SITE_GEOMETRY_STATUS_UNAVAILABLE_SECONDARY_ANCHOR,
            )
            self.assertIsNone(ca_b["member_atom_count"])
            self.assertIsNone(ca_b["member_atom_keys"])
            self.assertIsNone(ca_b["member_residue_count"])
            self.assertIsNone(ca_b["member_residue_keys"])
            self.assertIsNone(ca_b["member_atoms"])
            self.assertIsNone(ca_b["excluded_atoms"])
            self.assertEqual(
                ca_b["binding_pocket_4a"]["pocket_status"],
                METAL_SITE_GEOMETRY_STATUS_UNAVAILABLE_SECONDARY_ANCHOR,
            )
            self.assertFalse(
                ca_b["binding_pocket_4a"]["anchor_conformer_eligible"]
            )
            self.assertIsNone(ca_b["binding_pocket_4a"]["member_atom_count"])
            self.assertIsNone(ca_b["binding_pocket_4a"]["member_atom_keys"])
            self.assertIsNone(ca_b["binding_pocket_4a"]["member_atoms"])
            self.assertIsNone(ca_b["binding_pocket_4a"]["excluded_atoms"])

            # Distinct modeled site CU 99 at (2.0, 0.0, 2.0) remains eligible and active:
            self.assertEqual(
                cu_site["metal_atom_key"], [1, "A", 99, "", "CU", "CU", ""]
            )
            self.assertTrue(cu_site["u07_primary_conformer_member"])
            self.assertTrue(cu_site["anchor_conformer_eligible"])
            self.assertEqual(
                cu_site["site_geometry_status"],
                METAL_SITE_GEOMETRY_STATUS_DERIVED,
            )
            self.assertEqual(cu_site["member_atom_count"], 9)
            self.assertEqual(
                cu_site["member_atom_keys"],
                [
                    [1, "A", 10, "", "ASP", "C", ""],
                    [1, "A", 10, "", "ASP", "CA", ""],
                    [1, "A", 10, "", "ASP", "N", ""],
                    [1, "A", 10, "", "ASP", "OD1", ""],
                    [1, "A", 90, "", "HOH", "O", ""],
                    [1, "A", 98, "", "CA", "CA", "A"],
                    [1, "A", 101, "", "LIG", "C2", ""],
                    [1, "A", 101, "", "LIG", "C3", ""],
                    [1, "A", 101, "", "LIG", "C4", ""],
                ],
            )
            self.assertEqual(
                cu_site["binding_pocket_4a"]["member_atom_count"], 11
            )
            self.assertEqual(
                cu_site["binding_pocket_4a"]["member_atom_keys"],
                [
                    [1, "A", 10, "", "ASP", "C", ""],
                    [1, "A", 10, "", "ASP", "CA", ""],
                    [1, "A", 10, "", "ASP", "N", ""],
                    [1, "A", 10, "", "ASP", "OD1", ""],
                    [1, "A", 90, "", "HOH", "O", ""],
                    [1, "A", 98, "", "CA", "CA", "A"],
                    [1, "A", 101, "", "LIG", "C1", ""],
                    [1, "A", 101, "", "LIG", "C2", ""],
                    [1, "A", 101, "", "LIG", "C3", ""],
                    [1, "A", 101, "", "LIG", "C4", ""],
                    [1, "A", 101, "", "LIG", "C5", ""],
                ],
            )

            # Under retain_all_altlocs_with_u07_occ_max_tie_a_projection, all 3 anchors are eligible:
            geom_retain = derive_active_site_local_geometry(
                parent_model_bytes=raw_pdb,
                annotation_document=ann_d,
                selection_document=sel_retain,
                require_usable_frames=True,
            )
            self.assertEqual(
                geom_retain["eligible_modeled_metal_site_count"], 3
            )
            self.assertEqual(
                geom_retain["excluded_nonprimary_metal_site_count"], 0
            )
            ret_ca_a, ret_ca_b, ret_cu = geom_retain[
                "modeled_metal_site_geometries"
            ]
            self.assertTrue(ret_ca_a["anchor_conformer_eligible"])
            self.assertTrue(ret_ca_b["anchor_conformer_eligible"])
            self.assertFalse(ret_ca_b["u07_primary_conformer_member"])
            self.assertEqual(
                ret_ca_b["site_geometry_status"],
                METAL_SITE_GEOMETRY_STATUS_DERIVED,
            )
            self.assertIsNotNone(ret_ca_b["member_atom_count"])
            self.assertTrue(ret_cu["anchor_conformer_eligible"])

            # Source replay and self-rehashed availability/member tampering fail closed:
            verify_active_site_local_geometry_record(
                geom_primary,
                parent_model_bytes=raw_pdb,
                annotation_document=ann_d,
                selection_document=sel_primary,
                require_usable_frames=True,
            )
            for tam_fn in (
                lambda r: r["modeled_metal_site_geometries"][1].update(
                    {
                        "anchor_conformer_eligible": True,
                        "site_geometry_status": METAL_SITE_GEOMETRY_STATUS_DERIVED,
                        "member_atom_count": 5,
                        "member_atom_keys": [
                            [1, "A", 98, "", "CA", "CA", "A"]
                        ],
                    }
                ),
                lambda r: r["modeled_metal_site_geometries"][0].update(
                    {
                        "anchor_conformer_eligible": False,
                        "site_geometry_status": METAL_SITE_GEOMETRY_STATUS_UNAVAILABLE_SECONDARY_ANCHOR,
                        "member_atom_count": None,
                    }
                ),
            ):
                tam_p = copy.deepcopy(geom_primary)
                tam_fn(tam_p)
                tam_p_no_sha = {
                    k: v
                    for k, v in tam_p.items()
                    if k != "local_geometry_contract_sha256"
                }
                tam_p["local_geometry_contract_sha256"] = canonical_json_sha256(
                    stamp_result_free_receipt(tam_p_no_sha)
                )
                with self.assertRaisesRegex(
                    ValueError,
                    "Supplied local_geometry_record disagrees with recomputed active-site local geometry",
                ):
                    verify_active_site_local_geometry_record(
                        tam_p,
                        parent_model_bytes=raw_pdb,
                        annotation_document=ann_d,
                        selection_document=sel_primary,
                    )


class TestStage3ActiveSiteSymmetryContextContract(unittest.TestCase):
    """Hermetic unit tests for Task 2425 source-bound crystallographic symmetry context contract."""

    def _build_symmetry_context_fixture_bundle(
        self,
        *,
        pdb_bytes: bytes | None = None,
        unit_cell: list[float] | dict[str, float] | None = None,
        space_group_symbol: str = "P 21 21 21",
        space_group_operations: list[str] | None = None,
        coordinate_setting: str = SYMMETRY_COORDINATE_SETTING_STANDARD,
        symmetry_mate_inclusion_policy: str = "include_symexp_within_5.0A",
    ) -> tuple[
        bytes,
        dict[str, Any],
        dict[str, Any],
        dict[str, Any],
        dict[str, Any],
        dict[str, Any],
        dict[str, Any],
        dict[str, Any],
        dict[str, Any],
    ]:
        raw_pdb = (
            _build_positive_12_atom_pdb_bytes()
            if pdb_bytes is None
            else pdb_bytes
        )
        inv = derive_parent_atom_inventory_from_pdb_bytes(raw_pdb)
        ann_doc = _build_positive_12_atom_annotation_doc(inv)
        cls_rec = classify_parent_atom_inventory(
            inv, ann_doc, parent_model_bytes=raw_pdb
        )
        sel_doc = _build_positive_selection_doc(inv, cls_rec)
        sel_doc["conventions"]["symmetry_mate_inclusion_policy"] = (
            symmetry_mate_inclusion_policy
        )
        sel_rec = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            annotation_document=ann_doc,
            parent_model_bytes=raw_pdb,
            require_resolved=True,
            expected_parent_dataset_id="SYNTH_T01_DS01",
            expected_parent_mtz_sha256="b" * 64,
        )
        meta_doc = _build_positive_target_metadata_doc(inv, d_min=1.6)
        meta_rec = validate_active_site_target_metadata_contract(
            meta_doc,
            inventory_record=inv,
            selection_contract_record=sel_rec,
        )
        effective_cell: list[float] | dict[str, float] = (
            [20.0, 30.0, 40.0, 90.0, 90.0, 90.0]
            if unit_cell is None
            else unit_cell
        )
        sym_doc = build_active_site_symmetry_context_document(
            target_id="SYNTH_T01",
            parent_model_sha256=inv["parent_model_sha256"],
            inventory_sha256=inv["inventory_sha256"],
            annotation_document_sha256=cls_rec["annotation_document_sha256"],
            classification_contract_sha256=cls_rec[
                "classification_contract_sha256"
            ],
            selection_document_sha256=sel_rec["selection_document_sha256"],
            selection_contract_sha256=sel_rec["selection_contract_sha256"],
            target_metadata_sha256=meta_rec["target_metadata_sha256"],
            target_metadata_contract_sha256=meta_rec[
                "target_metadata_contract_sha256"
            ],
            parent_dataset_id=meta_rec["parent_dataset_id"],
            parent_mtz_sha256=meta_rec["parent_mtz_sha256"],
            unit_cell=effective_cell,
            space_group_symbol=space_group_symbol,
            space_group_operations=space_group_operations,
            coordinate_setting=coordinate_setting,
        )
        return (
            raw_pdb,
            inv,
            ann_doc,
            cls_rec,
            sel_doc,
            sel_rec,
            meta_doc,
            meta_rec,
            sym_doc,
        )

    def _assert_symmetry_context_result_free_invariants(
        self, receipt: dict[str, Any]
    ) -> None:
        self.assertEqual(receipt["registration_status"], REGISTRATION_STATUS)
        self.assertIs(receipt["held_out_enrolled"], False)
        self.assertIs(receipt["frozen_result_free"], False)
        self.assertIs(receipt["execution_authorized"], False)
        self.assertIs(receipt["outcomes_included"], False)
        self.assertIsNone(receipt["selected_identifier"])
        self.assertIs(receipt["prefreeze_ready"], False)
        self.assertIs(receipt["user_selected_for_future_trials"], False)
        self.assertIs(receipt["biological_truth_independently_verified"], False)
        self.assertIs(receipt["archive_truth_verified"], False)
        self.assertIs(
            receipt["exact_source_decimal_geometry_predicate"], False
        )
        self.assertIs(receipt["default_scientific_tolerance_selected"], False)
        self.assertIs(receipt["symmetry_expansion_applied"], False)
        self.assertIs(receipt["u11_symmetry_expansion_complete"], False)
        self.assertIs(receipt["special_position_merging_applied"], False)
        self.assertIs(receipt["pose_rmsd_computed"], False)
        self.assertIs(receipt["ligand_fit_performed"], False)
        self.assertIs(receipt["maps_computed"], False)
        self.assertIs(receipt["anomalous_peaks_computed"], False)
        self.assertEqual(
            receipt["metadata_archive_verification_status"],
            METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED,
        )
        self.assertEqual(
            receipt["classification_authority_scope"],
            CLASSIFICATION_AUTHORITY_SCOPE_RETAINED_EVIDENCE,
        )
        self.assertEqual(
            receipt["symmetry_expansion_completeness_status"],
            SYMMETRY_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
        )

    def test_positive_orthogonal_symmetry_context_builder_validator_and_replay(
        self,
    ) -> None:
        (
            raw_pdb,
            inv,
            ann_doc,
            cls_rec,
            sel_doc,
            sel_rec,
            meta_doc,
            meta_rec,
            sym_doc,
        ) = self._build_symmetry_context_fixture_bundle()

        sym_bytes = canonical_json_bytes(sym_doc)
        sym_sha = sha256_bytes(sym_bytes)
        self.assertEqual(sym_doc["schema"], ACTIVE_SITE_SYMMETRY_CONTEXT_SCHEMA)
        self.assertEqual(
            SUPPORTED_SYMMETRY_COORDINATE_SETTINGS,
            (SYMMETRY_COORDINATE_SETTING_STANDARD,),
        )

        sym_rec = validate_active_site_symmetry_context_contract(
            sym_bytes,
            parent_model_bytes=raw_pdb,
            annotation_document=canonical_json_bytes(ann_doc),
            selection_document=canonical_json_bytes(sel_doc),
            target_metadata_document=canonical_json_bytes(meta_doc),
            inventory_record=inv,
            classification_record=cls_rec,
            selection_contract_record=sel_rec,
            target_metadata_contract_record=meta_rec,
            expected_parent_model_sha256=inv["parent_model_sha256"],
            expected_inventory_sha256=inv["inventory_sha256"],
            expected_annotation_document_sha256=cls_rec[
                "annotation_document_sha256"
            ],
            expected_classification_contract_sha256=cls_rec[
                "classification_contract_sha256"
            ],
            expected_selection_document_sha256=sel_rec[
                "selection_document_sha256"
            ],
            expected_selection_contract_sha256=sel_rec[
                "selection_contract_sha256"
            ],
            expected_target_metadata_sha256=meta_rec[
                "target_metadata_sha256"
            ],
            expected_target_metadata_contract_sha256=meta_rec[
                "target_metadata_contract_sha256"
            ],
            expected_symmetry_context_sha256=sym_sha,
            expected_target_id="SYNTH_T01",
            expected_parent_dataset_id="SYNTH_T01_DS01",
            expected_parent_mtz_sha256="b" * 64,
        )
        self._assert_symmetry_context_result_free_invariants(sym_rec)
        self.assertEqual(
            sym_rec["schema"], ACTIVE_SITE_SYMMETRY_CONTEXT_RECEIPT_SCHEMA
        )
        self.assertIn(
            sym_rec["coordinate_setting"],
            SUPPORTED_SYMMETRY_COORDINATE_SETTINGS,
        )
        self.assertEqual(
            sym_rec["symmetry_context_status"],
            SYMMETRY_CONTEXT_STATUS_VALIDATED,
        )
        self.assertIs(sym_rec["symmetry_context_verified"], True)
        self.assertIs(sym_rec["parent_bytes_verified"], True)
        self.assertEqual(
            sym_rec["inventory_completeness_status"],
            INVENTORY_COMPLETENESS_VERIFIED_PDB,
        )
        self.assertEqual(sym_rec["target_id"], "SYNTH_T01")
        self.assertEqual(sym_rec["model_num"], 1)
        self.assertEqual(sym_rec["parent_dataset_id"], "SYNTH_T01_DS01")
        self.assertEqual(sym_rec["parent_mtz_sha256"], "b" * 64)
        self.assertEqual(
            sym_rec["symmetry_mate_inclusion_policy"],
            "include_symexp_within_5.0A",
        )
        self.assertEqual(
            sym_rec["unit_cell"],
            {
                "a": 20.0,
                "b": 30.0,
                "c": 40.0,
                "alpha": 90.0,
                "beta": 90.0,
                "gamma": 90.0,
            },
        )
        self.assertEqual(
            sym_rec["cell_a_b_c_alpha_beta_gamma"],
            [20.0, 30.0, 40.0, 90.0, 90.0, 90.0],
        )
        self.assertEqual(sym_rec["unit_cell_volume"], 24000.0)
        self.assertEqual(
            sym_rec["orthogonalization_matrix_rows"],
            [
                [20.0, 0.0, 0.0],
                [0.0, 30.0, 0.0],
                [0.0, 0.0, 40.0],
            ],
        )
        self.assertEqual(
            sym_rec["fractionalization_matrix_rows"],
            [
                [0.05, 0.0, 0.0],
                [0.0, ieee754_binary64(1.0 / 30.0), 0.0],
                [0.0, 0.0, 0.025],
            ],
        )
        self.assertEqual(sym_rec["space_group_symbol"], "P 21 21 21")
        self.assertEqual(sym_rec["space_group_hm"], "P 21 21 21")
        self.assertEqual(sym_rec["space_group_xhm"], "P 21 21 21")
        self.assertEqual(sym_rec["space_group_number"], 19)
        self.assertEqual(sym_rec["crystal_system"], "orthorhombic")
        self.assertEqual(sym_rec["point_group_hm"], "222")
        self.assertEqual(sym_rec["centering_type"], "P")
        self.assertIs(sym_rec["is_reference_setting"], True)
        self.assertEqual(
            sym_rec["coordinate_setting"],
            SYMMETRY_COORDINATE_SETTING_STANDARD,
        )
        self.assertEqual(
            sym_rec["basis_convention"], SYMMETRY_BASIS_CONVENTION_STANDARD
        )
        self.assertEqual(
            sym_rec["origin_convention"], SYMMETRY_ORIGIN_CONVENTION_STANDARD
        )
        self.assertEqual(sym_rec["origin_shift_fractional"], [0, 0, 0])
        self.assertEqual(sym_rec["change_of_hand_or_basis_op"], "x,y,z")
        self.assertEqual(
            sym_rec["unit_cell_metric_compatibility_tolerance_eps"], 0.0
        )
        self.assertIs(sym_rec["pdb_cryst1_present"], False)
        self.assertIsNone(sym_rec["pdb_cryst1_matches_context"])
        self.assertEqual(sym_rec["num_space_group_operations"], 4)
        self.assertEqual(sym_rec["num_primitive_operations"], 4)
        self.assertEqual(
            sym_rec["space_group_operations"],
            [
                "x,y,z",
                "-x+1/2,-y,z+1/2",
                "x+1/2,-y+1/2,-z",
                "-x,y+1/2,-z+1/2",
            ],
        )
        self.assertEqual(len(sym_rec["canonical_operations_detail"]), 4)
        self.assertEqual(
            sym_rec["canonical_operations_detail"][1],
            {
                "operation_index": 1,
                "triplet": "-x+1/2,-y,z+1/2",
                "rot": [
                    [-24, 0, 0],
                    [0, -24, 0],
                    [0, 0, 24],
                ],
                "tran": [12, 0, 12],
                "den": GEMMI_OP_DEN,
            },
        )
        self.assertEqual(
            sym_rec["transform_arithmetic_model"],
            SYMMETRY_CONTEXT_ARITHMETIC_MODEL,
        )
        self.assertEqual(
            sym_rec["transform_dependency_pin"],
            {
                "library": "gemmi",
                "version": GEMMI_VERSION_PIN,
                "op_den": GEMMI_OP_DEN,
            },
        )

        # Mapping input without precomputed intermediate receipts produces byte-identical receipt.
        sym_rec_from_map = validate_active_site_symmetry_context_contract(
            sym_doc,
            parent_model_bytes=raw_pdb,
            annotation_document=ann_doc,
            selection_document=sel_doc,
            target_metadata_document=meta_doc,
            expected_symmetry_context_sha256=sym_sha,
            expected_symmetry_context_contract_sha256=sym_rec[
                "symmetry_context_contract_sha256"
            ],
        )
        self.assertEqual(sym_rec_from_map, sym_rec)

        # Replay verification succeeds on both Mapping and canonical JSON bytes.
        verified_map = verify_active_site_symmetry_context_record(
            sym_rec,
            parent_model_bytes=raw_pdb,
            annotation_document=ann_doc,
            selection_document=sel_doc,
            target_metadata_document=meta_doc,
            symmetry_context_document=sym_doc,
            inventory_record=inv,
            classification_record=cls_rec,
            selection_contract_record=sel_rec,
            target_metadata_contract_record=meta_rec,
            expected_symmetry_context_sha256=sym_sha,
            expected_symmetry_context_contract_sha256=sym_rec[
                "symmetry_context_contract_sha256"
            ],
        )
        self.assertEqual(verified_map, sym_rec)

        verified_bytes = verify_active_site_symmetry_context_record(
            canonical_json_bytes(sym_rec),
            parent_model_bytes=raw_pdb,
            annotation_document=canonical_json_bytes(ann_doc),
            selection_document=canonical_json_bytes(sel_doc),
            target_metadata_document=canonical_json_bytes(meta_doc),
            symmetry_context_document=sym_bytes,
        )
        self.assertEqual(verified_bytes, sym_rec)

        # Positive CRYST1 cross-check when parent PDB carries a matching CRYST1 card.
        cryst1_card = (
            "CRYST1   20.000   30.000   40.000  90.00  90.00  90.00 P 21 21 21    4\n"
        )
        pdb_with_cryst1 = cryst1_card.encode("ascii") + raw_pdb
        (
            _,
            inv_c,
            ann_c,
            cls_c,
            sel_c,
            sel_rec_c,
            meta_c,
            meta_rec_c,
            sym_doc_c,
        ) = self._build_symmetry_context_fixture_bundle(
            pdb_bytes=pdb_with_cryst1,
            unit_cell={
                "a": 20.0,
                "b": 30.0,
                "c": 40.0,
                "alpha": 90.0,
                "beta": 90.0,
                "gamma": 90.0,
            },
        )
        sym_rec_c = validate_active_site_symmetry_context_contract(
            sym_doc_c,
            parent_model_bytes=pdb_with_cryst1,
            annotation_document=ann_c,
            selection_document=sel_c,
            target_metadata_document=meta_c,
            inventory_record=inv_c,
            classification_record=cls_c,
            selection_contract_record=sel_rec_c,
            target_metadata_contract_record=meta_rec_c,
        )
        self.assertIs(sym_rec_c["pdb_cryst1_present"], True)
        self.assertIs(sym_rec_c["pdb_cryst1_matches_context"], True)

        # Valid non-orthogonal reference-setting symmetry contexts (triclinic P 1,
        # monoclinic unique-b P 1 21 1 / P 21, hexagonal P 6) pass zero-tolerance
        # reference-setting metric constraints and exact symbolic metric-tensor invariance
        # with complete source replay.
        for (
            nonorth_sg,
            nonorth_cell,
            expected_cs,
            expected_sg_num,
            expected_ops,
        ) in (
            (
                "P 1",
                [10.0, 12.0, 14.0, 60.0, 70.0, 80.0],
                "triclinic",
                1,
                ["x,y,z"],
            ),
            (
                "P 1 21 1",
                [10.0, 12.0, 14.0, 90.0, 100.0, 90.0],
                "monoclinic",
                4,
                ["x,y,z", "-x,y+1/2,-z"],
            ),
            (
                "P 21",
                [10.0, 12.0, 14.0, 90.0, 100.0, 90.0],
                "monoclinic",
                4,
                ["x,y,z", "-x,y+1/2,-z"],
            ),
            (
                "P 6",
                [10.0, 10.0, 14.0, 90.0, 90.0, 120.0],
                "hexagonal",
                168,
                [
                    "x,y,z",
                    "x-y,x,z",
                    "-y,x-y,z",
                    "-x,-y,z",
                    "-x+y,-x,z",
                    "y,-x+y,z",
                ],
            ),
        ):
            (
                _,
                inv_no,
                ann_no,
                cls_no,
                sel_no,
                sel_rec_no,
                meta_no,
                meta_rec_no,
                sym_doc_no,
            ) = self._build_symmetry_context_fixture_bundle(
                unit_cell=nonorth_cell,
                space_group_symbol=nonorth_sg,
            )
            sym_rec_no = validate_active_site_symmetry_context_contract(
                sym_doc_no,
                parent_model_bytes=raw_pdb,
                annotation_document=ann_no,
                selection_document=sel_no,
                target_metadata_document=meta_no,
                inventory_record=inv_no,
                classification_record=cls_no,
                selection_contract_record=sel_rec_no,
                target_metadata_contract_record=meta_rec_no,
            )
            self._assert_symmetry_context_result_free_invariants(sym_rec_no)
            self.assertEqual(sym_rec_no["crystal_system"], expected_cs)
            self.assertEqual(sym_rec_no["space_group_number"], expected_sg_num)
            self.assertEqual(sym_rec_no["space_group_operations"], expected_ops)
            self.assertEqual(
                sym_rec_no["cell_a_b_c_alpha_beta_gamma"], nonorth_cell
            )
            self.assertIs(sym_rec_no["is_reference_setting"], True)
            self.assertEqual(
                sym_rec_no["unit_cell_metric_compatibility_tolerance_eps"], 0.0
            )
            replayed_no = verify_active_site_symmetry_context_record(
                canonical_json_bytes(sym_rec_no),
                parent_model_bytes=raw_pdb,
                annotation_document=canonical_json_bytes(ann_no),
                selection_document=canonical_json_bytes(sel_no),
                target_metadata_document=canonical_json_bytes(meta_no),
                symmetry_context_document=canonical_json_bytes(sym_doc_no),
                inventory_record=inv_no,
                classification_record=cls_no,
                selection_contract_record=sel_rec_no,
                target_metadata_contract_record=meta_rec_no,
            )
            self.assertEqual(replayed_no, sym_rec_no)

    def test_negative_changed_cell_operation_setting_and_unsupported_frame(
        self,
    ) -> None:
        (
            raw_pdb,
            inv,
            ann_doc,
            cls_rec,
            sel_doc,
            sel_rec,
            meta_doc,
            meta_rec,
            sym_doc,
        ) = self._build_symmetry_context_fixture_bundle()

        def _validate(mut_sym_doc: dict[str, Any], *, pdb: bytes = raw_pdb) -> dict[str, Any]:
            return validate_active_site_symmetry_context_contract(
                mut_sym_doc,
                parent_model_bytes=pdb,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
            )

        # 1. Invalid unit-cell lengths and angles, and contradictory unit_cell vs cell_a_b_c_alpha_beta_gamma.
        bad_len = copy.deepcopy(sym_doc)
        bad_len["unit_cell"]["a"] = 0.0
        bad_len["cell_a_b_c_alpha_beta_gamma"][0] = 0.0
        with self.assertRaisesRegex(ValueError, "unit_cell\\.a"):
            _validate(bad_len)

        bad_angle = copy.deepcopy(sym_doc)
        bad_angle["unit_cell"]["alpha"] = 180.0
        bad_angle["cell_a_b_c_alpha_beta_gamma"][3] = 180.0
        with self.assertRaisesRegex(
            ValueError, "must be in \\(0, 180\\) degrees"
        ):
            _validate(bad_angle)

        bad_trihedral = copy.deepcopy(sym_doc)
        bad_trihedral["space_group_symbol"] = "P 1"
        bad_trihedral["space_group_operations"] = ["x,y,z"]
        bad_trihedral["unit_cell"] = {
            "a": 20.0,
            "b": 30.0,
            "c": 40.0,
            "alpha": 120.0,
            "beta": 120.0,
            "gamma": 120.0,
        }
        bad_trihedral["cell_a_b_c_alpha_beta_gamma"] = [
            20.0,
            30.0,
            40.0,
            120.0,
            120.0,
            120.0,
        ]
        with self.assertRaisesRegex(
            ValueError, "crystallographic trihedral angle inequalities"
        ):
            _validate(bad_trihedral)

        contradictory_cell = copy.deepcopy(sym_doc)
        contradictory_cell["cell_a_b_c_alpha_beta_gamma"][0] = 21.0
        with self.assertRaisesRegex(ValueError, "Contradictory unit cell"):
            _validate(contradictory_cell)

        # 2. Zero-tolerance metric compatibility: gamma=90.0005 in orthorhombic P 21 21 21
        # (within Gemmi's default eps=0.001, but rejected under eps=0.0).
        tiny_angle_drift = copy.deepcopy(sym_doc)
        tiny_angle_drift["unit_cell"]["gamma"] = 90.0005
        tiny_angle_drift["cell_a_b_c_alpha_beta_gamma"][5] = 90.0005
        with self.assertRaisesRegex(
            ValueError, "violates exact orthorhombic metric constraints"
        ):
            _validate(tiny_angle_drift)

        tetragonal_drift = copy.deepcopy(sym_doc)
        tetragonal_drift["space_group_symbol"] = "P 4"
        tetragonal_drift["space_group_operations"] = [
            "x,y,z",
            "-y,x,z",
            "-x,-y,z",
            "y,-x,z",
        ]
        with self.assertRaisesRegex(
            ValueError, "violates exact tetragonal metric constraints"
        ):
            _validate(tetragonal_drift)

        # Genuine incompatible non-orthogonal / higher-symmetry metric negatives with valid
        # canonical operation order and complete source replay.
        valid_p21_bundle = self._build_symmetry_context_fixture_bundle(
            unit_cell=[10.0, 12.0, 14.0, 90.0, 100.0, 90.0],
            space_group_symbol="P 1 21 1",
        )
        valid_p21_rec = validate_active_site_symmetry_context_contract(
            valid_p21_bundle[8],
            parent_model_bytes=raw_pdb,
            annotation_document=ann_doc,
            selection_document=sel_doc,
            target_metadata_document=meta_doc,
        )
        for bad_sg, bad_cell, expected_metric_err in (
            (
                "P 1 21 1",
                [10.0, 12.0, 14.0, 90.0005, 100.0, 90.0],
                "violates exact monoclinic reference-setting metric constraints",
            ),
            (
                "P 1 21 1",
                [10.0, 12.0, 14.0, 100.0, 90.0, 90.0],
                "violates exact monoclinic reference-setting metric constraints",
            ),
            (
                "P 6",
                [10.0, 12.0, 14.0, 90.0, 90.0, 120.0],
                "violates exact hexagonal reference-setting metric constraints",
            ),
            (
                "P 6",
                [10.0, 10.0, 14.0, 90.0, 90.0, 90.0],
                "violates exact hexagonal reference-setting metric constraints",
            ),
            (
                "P 2 3",
                [10.0, 10.0, 14.0, 90.0, 90.0, 90.0],
                "violates exact cubic metric constraints",
            ),
        ):
            incompat_doc = self._build_symmetry_context_fixture_bundle(
                unit_cell=bad_cell,
                space_group_symbol=bad_sg,
            )[8]
            with self.assertRaisesRegex(ValueError, expected_metric_err):
                _validate(incompat_doc)
            with self.assertRaisesRegex(ValueError, expected_metric_err):
                verify_active_site_symmetry_context_record(
                    valid_p21_rec,
                    parent_model_bytes=raw_pdb,
                    annotation_document=ann_doc,
                    selection_document=sel_doc,
                    target_metadata_document=meta_doc,
                    symmetry_context_document=incompat_doc,
                )

        # 3. Arbitrary parseable operations, missing/duplicate/reordered/non-canonical operations.
        arbitrary_op_p1 = copy.deepcopy(sym_doc)
        arbitrary_op_p1["space_group_symbol"] = "P 1"
        arbitrary_op_p1["space_group_operations"] = ["x,y,z", "-x,-y,-z"]
        with self.assertRaisesRegex(
            ValueError,
            "do not belong to resolved space group 'P 1'",
        ):
            _validate(arbitrary_op_p1)

        arbitrary_op_p212121 = copy.deepcopy(sym_doc)
        arbitrary_op_p212121["space_group_operations"] = [
            "x,y,z",
            "-x+1/2,-y,z+1/2",
            "-x,y+1/2,-z+1/2",
            "x+1/3,-y+1/2,-z",
        ]
        with self.assertRaisesRegex(
            ValueError,
            "do not belong to resolved space group 'P 21 21 21'",
        ):
            _validate(arbitrary_op_p212121)

        missing_op = copy.deepcopy(sym_doc)
        missing_op["space_group_operations"] = [
            "x,y,z",
            "-x+1/2,-y,z+1/2",
            "-x,y+1/2,-z+1/2",
        ]
        with self.assertRaisesRegex(ValueError, "incomplete for resolved space group"):
            _validate(missing_op)

        missing_identity = copy.deepcopy(sym_doc)
        missing_identity["space_group_operations"] = [
            "-x+1/2,-y,z+1/2",
            "-x,y+1/2,-z+1/2",
            "x+1/2,-y+1/2,-z",
        ]
        with self.assertRaisesRegex(ValueError, "missing the identity operation"):
            _validate(missing_identity)

        duplicate_op = copy.deepcopy(sym_doc)
        duplicate_op["space_group_operations"] = [
            "x,y,z",
            "-x+1/2,-y,z+1/2",
            "-x+1/2,-y,z+1/2",
            "x+1/2,-y+1/2,-z",
        ]
        with self.assertRaisesRegex(ValueError, "Duplicate symmetry operation"):
            _validate(duplicate_op)

        reordered_ops = copy.deepcopy(sym_doc)
        reordered_ops["space_group_operations"] = [
            "x,y,z",
            "-x,y+1/2,-z+1/2",
            "-x+1/2,-y,z+1/2",
            "x+1/2,-y+1/2,-z",
        ]
        with self.assertRaisesRegex(
            ValueError, "must match the canonical Gemmi space-group operation order"
        ):
            _validate(reordered_ops)

        noncanonical_syntax = copy.deepcopy(sym_doc)
        noncanonical_syntax["space_group_operations"][1] = "1/2-x,-y,1/2+z"
        with self.assertRaisesRegex(
            ValueError, "Non-canonical symmetry operation syntax"
        ):
            _validate(noncanonical_syntax)

        embedded_lattice_shift = copy.deepcopy(sym_doc)
        embedded_lattice_shift["space_group_operations"][0] = "x+1,y,z"
        with self.assertRaisesRegex(
            ValueError, "Non-canonical translation component"
        ):
            _validate(embedded_lattice_shift)

        # 4. Unsupported coordinate setting, non-reference space-group setting, origin shift, or basis change.
        for non_ref_symbol in ("P 2 21 21", "P n n n :1", "R 3 :R", "B 1 1 2"):
            non_ref_doc = copy.deepcopy(sym_doc)
            non_ref_doc["space_group_symbol"] = non_ref_symbol
            with self.assertRaisesRegex(
                ValueError, "Unsupported non-reference space-group setting"
            ):
                _validate(non_ref_doc)

        bad_coord_setting = copy.deepcopy(sym_doc)
        bad_coord_setting["coordinate_setting"] = "custom_nonstandard_setting"
        with self.assertRaisesRegex(
            ValueError, "Unsupported symmetry_context_document\\.coordinate_setting"
        ):
            _validate(bad_coord_setting)

        bad_basis_conv = copy.deepcopy(sym_doc)
        bad_basis_conv["basis_convention"] = "c_along_x_nonstandard"
        with self.assertRaisesRegex(
            ValueError, "Unsupported symmetry_context_document\\.basis_convention"
        ):
            _validate(bad_basis_conv)

        bad_origin_conv = copy.deepcopy(sym_doc)
        bad_origin_conv["origin_convention"] = "origin_choice_1_inversion_off_origin"
        with self.assertRaisesRegex(
            ValueError, "Unsupported symmetry_context_document\\.origin_convention"
        ):
            _validate(bad_origin_conv)

        bad_origin_shift = copy.deepcopy(sym_doc)
        bad_origin_shift["origin_shift_fractional"] = [1, 0, 0]
        with self.assertRaisesRegex(
            ValueError, "Unsupported non-zero symmetry_context_document\\.origin_shift_fractional"
        ):
            _validate(bad_origin_shift)

        bad_basis_op = copy.deepcopy(sym_doc)
        bad_basis_op["change_of_hand_or_basis_op"] = "-x,y,-z"
        with self.assertRaisesRegex(
            ValueError, "Unsupported symmetry_context_document\\.change_of_hand_or_basis_op"
        ):
            _validate(bad_basis_op)

        # 5. Raw PDB CRYST1 mismatch and unsupported ORIGX1 / SCALE1 cards.
        cryst1_cell_mismatch_pdb = (
            b"CRYST1   21.000   30.000   40.000  90.00  90.00  90.00 P 21 21 21    4\n"
            + raw_pdb
        )
        (
            _,
            _,
            ann_cm,
            _,
            sel_cm,
            _,
            meta_cm,
            _,
            sym_cm,
        ) = self._build_symmetry_context_fixture_bundle(
            pdb_bytes=cryst1_cell_mismatch_pdb
        )
        with self.assertRaisesRegex(
            ValueError, "PDB CRYST1 unit cell .* disagrees"
        ):
            validate_active_site_symmetry_context_contract(
                sym_cm,
                parent_model_bytes=cryst1_cell_mismatch_pdb,
                annotation_document=ann_cm,
                selection_document=sel_cm,
                target_metadata_document=meta_cm,
            )

        cryst1_sg_mismatch_pdb = (
            b"CRYST1   20.000   30.000   40.000  90.00  90.00  90.00 P 21 21 2     4\n"
            + raw_pdb
        )
        (
            _,
            _,
            ann_sm,
            _,
            sel_sm,
            _,
            meta_sm,
            _,
            sym_sm,
        ) = self._build_symmetry_context_fixture_bundle(
            pdb_bytes=cryst1_sg_mismatch_pdb
        )
        with self.assertRaisesRegex(
            ValueError, "PDB CRYST1 space group .* disagrees"
        ):
            validate_active_site_symmetry_context_contract(
                sym_sm,
                parent_model_bytes=cryst1_sg_mismatch_pdb,
                annotation_document=ann_sm,
                selection_document=sel_sm,
                target_metadata_document=meta_sm,
            )

        for unsupported_header_line, expected_err in (
            (
                b"ORIGX1      1.000000  0.000000  0.000000        0.00000\n",
                "PDB ORIGXn card",
            ),
            (
                b"SCALE1      0.050000  0.000000  0.000000        0.00000\n",
                "PDB SCALEn card",
            ),
        ):
            pdb_with_card = unsupported_header_line + raw_pdb
            (
                _,
                _,
                ann_u,
                _,
                sel_u,
                _,
                meta_u,
                _,
                sym_u,
            ) = self._build_symmetry_context_fixture_bundle(
                pdb_bytes=pdb_with_card
            )
            with self.assertRaisesRegex(ValueError, expected_err):
                validate_active_site_symmetry_context_contract(
                    sym_u,
                    parent_model_bytes=pdb_with_card,
                    annotation_document=ann_u,
                    selection_document=sel_u,
                    target_metadata_document=meta_u,
                )

    def test_negative_wrong_target_model_metadata_dataset_mtz_and_source_joins(
        self,
    ) -> None:
        (
            raw_pdb,
            inv,
            ann_doc,
            cls_rec,
            sel_doc,
            sel_rec,
            meta_doc,
            meta_rec,
            sym_doc,
        ) = self._build_symmetry_context_fixture_bundle()

        # 1. Missing raw sources or source-attested inventory rejected.
        with self.assertRaisesRegex(
            ValueError, "requires raw parent_model_bytes"
        ):
            validate_active_site_symmetry_context_contract(
                sym_doc,
                parent_model_bytes="not_bytes",  # type: ignore[arg-type]
                annotation_document=ann_doc,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
            )
        for missing_arg in (
            {"annotation_document": None},
            {"selection_document": None},
            {"target_metadata_document": None},
            {"symmetry_context_document": None},
        ):
            kwargs: dict[str, Any] = {
                "symmetry_context_document": sym_doc,
                "parent_model_bytes": raw_pdb,
                "annotation_document": ann_doc,
                "selection_document": sel_doc,
                "target_metadata_document": meta_doc,
            }
            kwargs.update(missing_arg)
            with self.assertRaisesRegex(ValueError, "requires"):
                validate_active_site_symmetry_context_contract(**kwargs)

        attested_inv = build_source_attested_atom_inventory_record(
            inv["atoms"],
            parent_model_sha256=inv["parent_model_sha256"],
            model_format="pdb",
            attestation_note="Attested without parsing raw PDB bytes.",
        )
        with self.assertRaisesRegex(
            ValueError, "source_attested_unassessed"
        ):
            validate_active_site_symmetry_context_contract(
                sym_doc,
                parent_model_bytes=raw_pdb,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
                inventory_record=attested_inv,
            )

        # 2. Wrong model_num on symmetry_context_document.
        wrong_model_doc = copy.deepcopy(sym_doc)
        wrong_model_doc["model_num"] = 2
        with self.assertRaisesRegex(
            ValueError, "symmetry_context_document\\.model_num \\(2\\) disagrees"
        ):
            validate_active_site_symmetry_context_contract(
                wrong_model_doc,
                parent_model_bytes=raw_pdb,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
            )

        # 3. Wrong target_id, contract_version, dataset_id, MTZ SHA, or upstream contract digest pins.
        for pin_field, bad_val, err_pat in (
            ("target_id", "OTHER_T99", "target_id"),
            ("contract_version", "2.0.0", "contract_version"),
            ("parent_model_sha256", "1" * 64, "parent_model_sha256"),
            ("inventory_sha256", "2" * 64, "inventory_sha256"),
            (
                "annotation_document_sha256",
                "3" * 64,
                "annotation_document_sha256",
            ),
            (
                "classification_contract_sha256",
                "4" * 64,
                "classification_contract_sha256",
            ),
            (
                "selection_document_sha256",
                "5" * 64,
                "selection_document_sha256",
            ),
            (
                "selection_contract_sha256",
                "6" * 64,
                "selection_contract_sha256",
            ),
            ("target_metadata_sha256", "7" * 64, "target_metadata_sha256"),
            (
                "target_metadata_contract_sha256",
                "8" * 64,
                "target_metadata_contract_sha256",
            ),
            ("parent_dataset_id", "WRONG_DS", "parent_dataset_id"),
            ("parent_mtz_sha256", "9" * 64, "parent_mtz_sha256"),
        ):
            bad_pin_doc = copy.deepcopy(sym_doc)
            bad_pin_doc[pin_field] = bad_val
            with self.assertRaisesRegex(ValueError, err_pat):
                validate_active_site_symmetry_context_contract(
                    bad_pin_doc,
                    parent_model_bytes=raw_pdb,
                    annotation_document=ann_doc,
                    selection_document=sel_doc,
                    target_metadata_document=meta_doc,
                )

        # 4. Selection document omitting parent_dataset_id or parent_mtz_sha256 is rejected
        # because validate_active_site_symmetry_context_contract binds metadata dataset/MTZ pins
        # through selection expected_parent_dataset_id / expected_parent_mtz_sha256.
        for omitted_sel_key in ("parent_dataset_id", "parent_mtz_sha256"):
            sel_missing_ds = copy.deepcopy(sel_doc)
            sel_missing_ds.pop(omitted_sel_key)
            with self.assertRaisesRegex(
                ValueError, f"selection_document\\.{omitted_sel_key} mismatch"
            ):
                validate_active_site_symmetry_context_contract(
                    sym_doc,
                    parent_model_bytes=raw_pdb,
                    annotation_document=ann_doc,
                    selection_document=sel_missing_ds,
                    target_metadata_document=meta_doc,
                )

    def test_negative_strict_numeric_boolean_self_rehash_and_false_readiness_tamper(
        self,
    ) -> None:
        (
            raw_pdb,
            inv,
            ann_doc,
            cls_rec,
            sel_doc,
            sel_rec,
            meta_doc,
            meta_rec,
            sym_doc,
        ) = self._build_symmetry_context_fixture_bundle()

        sym_rec = validate_active_site_symmetry_context_contract(
            sym_doc,
            parent_model_bytes=raw_pdb,
            annotation_document=ann_doc,
            selection_document=sel_doc,
            target_metadata_document=meta_doc,
        )

        # 1. Strict numeric and boolean validation on symmetry_context_document.
        bool_cell_doc = copy.deepcopy(sym_doc)
        bool_cell_doc["unit_cell"]["a"] = True
        with self.assertRaisesRegex(ValueError, "unit_cell\\.a"):
            validate_active_site_symmetry_context_contract(
                bool_cell_doc,
                parent_model_bytes=raw_pdb,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
            )

        bool_model_doc = copy.deepcopy(sym_doc)
        bool_model_doc["model_num"] = True
        with self.assertRaisesRegex(ValueError, "model_num"):
            validate_active_site_symmetry_context_contract(
                bool_model_doc,
                parent_model_bytes=raw_pdb,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
            )

        int_bool_doc = copy.deepcopy(sym_doc)
        int_bool_doc["synthetic_example_convention_only"] = 1
        with self.assertRaisesRegex(
            ValueError, "synthetic_example_convention_only"
        ):
            validate_active_site_symmetry_context_contract(
                int_bool_doc,
                parent_model_bytes=raw_pdb,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
            )

        nan_cell_doc = copy.deepcopy(sym_doc)
        nan_cell_doc["unit_cell"]["a"] = float("nan")
        with self.assertRaisesRegex(ValueError, "non-finite"):
            validate_active_site_symmetry_context_contract(
                nan_cell_doc,
                parent_model_bytes=raw_pdb,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
            )

        # 2. Embedded own-digest or derived-geometry keys in authoring document rejected.
        for forbidden_key, forbidden_val in (
            ("symmetry_context_sha256", "a" * 64),
            ("symmetry_context_contract_sha256", "b" * 64),
            ("modeled_metal_site_geometries", []),
            ("unknown_extra_key", "unsupported"),
        ):
            bad_doc = copy.deepcopy(sym_doc)
            bad_doc[forbidden_key] = forbidden_val
            with self.assertRaisesRegex(ValueError, forbidden_key):
                validate_active_site_symmetry_context_contract(
                    bad_doc,
                    parent_model_bytes=raw_pdb,
                    annotation_document=ann_doc,
                    selection_document=sel_doc,
                    target_metadata_document=meta_doc,
                )

        # 3. Forged readiness / completeness / archive-truth claims rejected on authoring document.
        for forged_flag in (
            "prefreeze_ready",
            "biological_truth_independently_verified",
            "archive_truth_verified",
            "user_selected_for_future_trials",
            "maps_computed",
            "anomalous_peaks_computed",
            "u11_symmetry_expansion_complete",
            "symmetry_expansion_applied",
            "pose_rmsd_computed",
            "ligand_fit_performed",
            "exact_source_decimal_geometry_predicate",
            "default_scientific_tolerance_selected",
            "special_position_merging_applied",
            "symmetry_context_verified",
            "parent_bytes_verified",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
        ):
            forged_doc = copy.deepcopy(sym_doc)
            forged_doc[forged_flag] = True
            with self.assertRaisesRegex(ValueError, forged_flag):
                validate_active_site_symmetry_context_contract(
                    forged_doc,
                    parent_model_bytes=raw_pdb,
                    annotation_document=ann_doc,
                    selection_document=sel_doc,
                    target_metadata_document=meta_doc,
                )

        # 4. Self-rehashed receipt tampering on verify_active_site_symmetry_context_record fails closed.
        for tamper_fn, expected_err in (
            (
                lambda r: r["unit_cell"].__setitem__("a", 25.0),
                "disagrees with recomputed symmetry context",
            ),
            (
                lambda r: r.__setitem__("space_group_operations", ["x,y,z"]),
                "disagrees with recomputed symmetry context",
            ),
            (
                lambda r: r.__setitem__("parent_dataset_id", "TAMPERED_DS"),
                "disagrees with recomputed symmetry context",
            ),
            (
                lambda r: r.__setitem__("prefreeze_ready", True),
                "prefreeze_ready",
            ),
            (
                lambda r: r.__setitem__(
                    "u11_symmetry_expansion_complete", True
                ),
                "u11_symmetry_expansion_complete",
            ),
            (
                lambda r: r.__setitem__("archive_truth_verified", True),
                "archive_truth_verified",
            ),
        ):
            tampered_rec = copy.deepcopy(sym_rec)
            tamper_fn(tampered_rec)
            without_sha = {
                k: v
                for k, v in tampered_rec.items()
                if k != "symmetry_context_contract_sha256"
            }
            tampered_rec["symmetry_context_contract_sha256"] = (
                canonical_json_sha256(without_sha)
            )
            with self.assertRaisesRegex(ValueError, expected_err):
                verify_active_site_symmetry_context_record(
                    tampered_rec,
                    parent_model_bytes=raw_pdb,
                    annotation_document=ann_doc,
                    selection_document=sel_doc,
                    target_metadata_document=meta_doc,
                    symmetry_context_document=sym_doc,
                )

        # 5. Mutating symmetry_context_document against a previously valid receipt fails replay verification.
        mutated_sym_doc = copy.deepcopy(sym_doc)
        mutated_sym_doc["unit_cell"]["c"] = 42.0
        mutated_sym_doc["cell_a_b_c_alpha_beta_gamma"][2] = 42.0
        with self.assertRaisesRegex(
            ValueError, "disagrees with recomputed symmetry context"
        ):
            verify_active_site_symmetry_context_record(
                sym_rec,
                parent_model_bytes=raw_pdb,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
                symmetry_context_document=mutated_sym_doc,
            )

        # 6. Optional inventory_record integrity (Issue 1494 sibling):
        # First sorted atom (ALA 10 C, serial 3) has x == 0.0. Clean positive passes
        # shared verifier, context validator, and context replay; stale-hash and rehashed
        # type/signbit mutations (False, 0, -0.0) fail closed across all three routes.
        pdb_zero_x = raw_pdb.replace(
            b"ATOM      3  C   ALA A  10       3.100",
            b"ATOM      3  C   ALA A  10       0.000",
            1,
        )
        (
            _,
            inv_zero,
            ann_zero,
            cls_zero,
            sel_zero,
            sel_rec_zero,
            meta_zero,
            meta_rec_zero,
            sym_doc_zero,
        ) = self._build_symmetry_context_fixture_bundle(pdb_bytes=pdb_zero_x)
        self.assertEqual(inv_zero["atoms"][0]["atom_name"], "C")
        self.assertIs(type(inv_zero["atoms"][0]["x"]), float)
        self.assertEqual(inv_zero["atoms"][0]["x"], 0.0)

        verified_inv_zero = verify_parent_atom_inventory_record(
            inv_zero,
            parent_model_bytes=pdb_zero_x,
            require_parent_bytes_verified=True,
        )
        self.assertEqual(verified_inv_zero, inv_zero)

        sym_rec_zero = validate_active_site_symmetry_context_contract(
            sym_doc_zero,
            parent_model_bytes=pdb_zero_x,
            annotation_document=ann_zero,
            selection_document=sel_zero,
            target_metadata_document=meta_zero,
            inventory_record=inv_zero,
            classification_record=cls_zero,
            selection_contract_record=sel_rec_zero,
            target_metadata_contract_record=meta_rec_zero,
        )
        replayed_zero = verify_active_site_symmetry_context_record(
            sym_rec_zero,
            parent_model_bytes=pdb_zero_x,
            annotation_document=ann_zero,
            selection_document=sel_zero,
            target_metadata_document=meta_zero,
            symmetry_context_document=sym_doc_zero,
            inventory_record=inv_zero,
            classification_record=cls_zero,
            selection_contract_record=sel_rec_zero,
            target_metadata_contract_record=meta_rec_zero,
        )
        self.assertEqual(replayed_zero, sym_rec_zero)

        for bad_zero_val in (False, 0, -0.0):
            for mutate_coordinates_too in (False, True):
                stale_inv = copy.deepcopy(inv_zero)
                stale_inv["atoms"][0]["x"] = bad_zero_val
                if mutate_coordinates_too:
                    stale_inv["atoms"][0]["coordinates"][0] = bad_zero_val

                # Stale-hash rejection across shared verifier, context validator, and context replay.
                with self.assertRaisesRegex(
                    ValueError, "inventory_sha256|inventory_record"
                ):
                    verify_parent_atom_inventory_record(
                        stale_inv,
                        parent_model_bytes=pdb_zero_x,
                        require_parent_bytes_verified=True,
                    )
                with self.assertRaisesRegex(
                    ValueError, "inventory_sha256|inventory_record"
                ):
                    validate_active_site_symmetry_context_contract(
                        sym_doc_zero,
                        parent_model_bytes=pdb_zero_x,
                        annotation_document=ann_zero,
                        selection_document=sel_zero,
                        target_metadata_document=meta_zero,
                        inventory_record=stale_inv,
                    )
                with self.assertRaisesRegex(
                    ValueError, "inventory_sha256|inventory_record"
                ):
                    verify_active_site_symmetry_context_record(
                        sym_rec_zero,
                        parent_model_bytes=pdb_zero_x,
                        annotation_document=ann_zero,
                        selection_document=sel_zero,
                        target_metadata_document=meta_zero,
                        symmetry_context_document=sym_doc_zero,
                        inventory_record=stale_inv,
                    )

                # Rehashed payload rejection across shared verifier, context validator, and context replay.
                rehashed_inv = copy.deepcopy(stale_inv)
                without_inv_sha = {
                    k: v
                    for k, v in rehashed_inv.items()
                    if k != "inventory_sha256"
                }
                rehashed_inv["inventory_sha256"] = canonical_json_sha256(
                    stamp_result_free_receipt(without_inv_sha)
                )
                with self.assertRaisesRegex(
                    ValueError, "inventory_sha256|inventory_record"
                ):
                    verify_parent_atom_inventory_record(
                        rehashed_inv,
                        parent_model_bytes=pdb_zero_x,
                        require_parent_bytes_verified=True,
                    )
                for sym_doc_candidate in (
                    sym_doc_zero,
                    {
                        **copy.deepcopy(sym_doc_zero),
                        "inventory_sha256": rehashed_inv["inventory_sha256"],
                    },
                ):
                    with self.assertRaisesRegex(
                        ValueError, "inventory_sha256|inventory_record"
                    ):
                        validate_active_site_symmetry_context_contract(
                            sym_doc_candidate,
                            parent_model_bytes=pdb_zero_x,
                            annotation_document=ann_zero,
                            selection_document=sel_zero,
                            target_metadata_document=meta_zero,
                            inventory_record=rehashed_inv,
                        )
                    with self.assertRaisesRegex(
                        ValueError, "inventory_sha256|inventory_record"
                    ):
                        verify_active_site_symmetry_context_record(
                            sym_rec_zero,
                            parent_model_bytes=pdb_zero_x,
                            annotation_document=ann_zero,
                            selection_document=sel_zero,
                            target_metadata_document=meta_zero,
                            symmetry_context_document=sym_doc_candidate,
                            inventory_record=rehashed_inv,
                        )


class TestTask2426SuppliedSymmetryImagesContract(unittest.TestCase):
    """Task 2426, Task 2489 & Task 2511: supplied-image transforms, provenance, and filed fixes."""

    def _build_hand_computable_p21_stack(
        self,
        *,
        image_requests: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Build a byte-backed orthorhombic-cell P 1 21 1 stack with exact binary fractions."""
        target_id = "SYNTH_2426_P21"
        dataset_id = "SYNTH_DS_2426_P21"
        mtz_sha = "b" * 64
        cryst1_line = (
            "CRYST1    8.000   16.000   32.000  90.00  90.00  90.00 P 1 21 1      2"
        )
        lines = [
            cryst1_line,
            _pdb_line(
                record_type="ATOM",
                serial=1,
                atom_name="N",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=1.000,
                y=2.000,
                z=4.000,
                occupancy=1.00,
                b_iso=12.50,
                element="N",
            ),
            _pdb_line(
                record_type="ATOM",
                serial=2,
                atom_name="CA",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=2.000,
                y=4.000,
                z=8.000,
                occupancy=1.00,
                b_iso=13.00,
                element="C",
            ),
            "TER       3      ALA A  10",
            _pdb_line(
                record_type="HETATM",
                serial=4,
                atom_name="C1",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=3.000,
                y=6.000,
                z=12.000,
                occupancy=0.75,
                b_iso=18.25,
                element="C",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=5,
                atom_name="ZN",
                resname="ZN",
                chain_id="A",
                resseq=301,
                x=4.000,
                y=8.000,
                z=16.000,
                occupancy=0.50,
                b_iso=22.00,
                element="ZN",
            ),
            "END",
        ]
        pdb_bytes = ("\n".join(lines) + "\n").encode("ascii")
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann: dict[str, Any] = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": target_id,
            "parent_model_sha256": inv["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "review_citation": (
                "Synthetic reviewed annotation fixture for Task 2426 P 21 images."
            ),
            "synthetic_example_only": True,
            "polymer_attestation_citation": (
                "Reviewed synthetic chain A ALA 10 polymer attestation."
            ),
            "attested_polymer_residue_keys": [
                [1, "A", 10, "", "ALA"],
            ],
            "residue_annotations": [
                {
                    "residue_key": [1, "A", 201, "", "LIG"],
                    "classification": "small_heterogen_below_6_heavy_atoms",
                    "declared_unique_heavy_atom_count": 1,
                    "atom_identity_keys": [
                        [1, "A", 201, "", "LIG", "C1", ""],
                    ],
                },
                {
                    "residue_key": [1, "A", 301, "", "ZN"],
                    "classification": "metal_site",
                    "declared_unique_heavy_atom_count": 1,
                    "atom_identity_keys": [
                        [1, "A", 301, "", "ZN", "ZN", ""],
                    ],
                },
            ],
        }
        cls = classify_parent_atom_inventory(
            inv,
            ann,
            parent_model_bytes=pdb_bytes,
            require_parent_bytes_verified=True,
        )
        conventions = _build_resolved_conventions()
        conventions["symmetry_mate_inclusion_policy"] = (
            "include_symexp_within_5.0A"
        )
        sel_doc: dict[str, Any] = {
            "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": target_id,
            "parent_model_sha256": inv["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "annotation_document_sha256": cls["annotation_document_sha256"],
            "classification_contract_sha256": cls[
                "classification_contract_sha256"
            ],
            "parent_dataset_id": dataset_id,
            "parent_mtz_sha256": mtz_sha,
            "synthetic_example_convention_only": True,
            "user_selected_for_future_trials": False,
            "u11_fixed_parameters": copy.deepcopy(
                U11_FIXED_SELECTION_PARAMETERS
            ),
            "conventions": conventions,
            "flexible_terminal_tail_residues": [],
            "selected_ligand_residue_keys": [],
            "selected_metal_atom_keys": [
                [1, "A", 301, "", "ZN", "ZN", ""],
            ],
            "explicit_atom_selectors": [
                [1, "A", 10, "", "ALA", "N", ""],
                [1, "A", 10, "", "ALA", "CA", ""],
                [1, "A", 201, "", "LIG", "C1", ""],
                [1, "A", 301, "", "ZN", "ZN", ""],
            ],
        }
        sel_rec = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls,
            annotation_document=ann,
            parent_model_bytes=pdb_bytes,
            require_resolved=True,
            expected_parent_dataset_id=dataset_id,
            expected_parent_mtz_sha256=mtz_sha,
        )
        meta_doc = _build_positive_target_metadata_doc(
            inv,
            target_id=target_id,
            parent_dataset_id=dataset_id,
            parent_mtz_sha256=mtz_sha,
            d_min=1.75,
        )
        meta_rec = validate_active_site_target_metadata_contract(
            meta_doc,
            inventory_record=inv,
            selection_contract_record=sel_rec,
        )
        sym_doc = build_active_site_symmetry_context_document(
            target_id=target_id,
            parent_model_sha256=inv["parent_model_sha256"],
            inventory_sha256=inv["inventory_sha256"],
            annotation_document_sha256=cls["annotation_document_sha256"],
            classification_contract_sha256=cls[
                "classification_contract_sha256"
            ],
            selection_document_sha256=sel_rec["selection_document_sha256"],
            selection_contract_sha256=sel_rec["selection_contract_sha256"],
            target_metadata_sha256=meta_rec["target_metadata_sha256"],
            target_metadata_contract_sha256=meta_rec[
                "target_metadata_contract_sha256"
            ],
            parent_dataset_id=dataset_id,
            parent_mtz_sha256=mtz_sha,
            unit_cell=[8.0, 16.0, 32.0, 90.0, 90.0, 90.0],
            space_group_symbol="P 1 21 1",
            space_group_operations=["x,y,z", "-x,y+1/2,-z"],
            coordinate_setting=SYMMETRY_COORDINATE_SETTING_STANDARD,
            synthetic_example_convention_only=True,
        )
        sym_rec = validate_active_site_symmetry_context_contract(
            sym_doc,
            parent_model_bytes=pdb_bytes,
            annotation_document=ann,
            selection_document=sel_doc,
            target_metadata_document=meta_doc,
            inventory_record=inv,
            classification_record=cls,
            selection_contract_record=sel_rec,
            target_metadata_contract_record=meta_rec,
        )
        sup_doc = build_active_site_supplied_symmetry_images_document(
            target_id=target_id,
            parent_model_sha256=inv["parent_model_sha256"],
            inventory_sha256=inv["inventory_sha256"],
            annotation_document_sha256=cls["annotation_document_sha256"],
            classification_contract_sha256=cls[
                "classification_contract_sha256"
            ],
            selection_document_sha256=sel_rec["selection_document_sha256"],
            selection_contract_sha256=sel_rec["selection_contract_sha256"],
            target_metadata_sha256=meta_rec["target_metadata_sha256"],
            target_metadata_contract_sha256=meta_rec[
                "target_metadata_contract_sha256"
            ],
            symmetry_context_sha256=sym_rec["symmetry_context_sha256"],
            symmetry_context_contract_sha256=sym_rec[
                "symmetry_context_contract_sha256"
            ],
            parent_dataset_id=dataset_id,
            parent_mtz_sha256=mtz_sha,
            image_requests=image_requests,
            synthetic_example_convention_only=True,
        )
        return {
            "pdb_bytes": pdb_bytes,
            "inv": inv,
            "ann": ann,
            "cls": cls,
            "sel_doc": sel_doc,
            "sel_rec": sel_rec,
            "meta_doc": meta_doc,
            "meta_rec": meta_rec,
            "sym_doc": sym_doc,
            "sym_rec": sym_rec,
            "sup_doc": sup_doc,
        }

    def test_positive_hand_computable_translation_and_nonidentity_operation_transforms(
        self,
    ) -> None:
        """Hand-computable translation and non-identity symmetry transforms preserve parent provenance."""
        # Cell: (8, 16, 32, 90, 90, 90), P 1 21 1 operations: #0 "x,y,z", #1 "-x,y+1/2,-z"
        # Parent atom ALA A 10 N at Cartesian (1.0, 2.0, 4.0) -> fractional (0.125, 0.125, 0.125):
        # 1) Identity "x,y,z" + [0, 0, 0]: frac (0.125, 0.125, 0.125) -> Cart (1.0, 2.0, 4.0)
        # 2) Op "-x,y+1/2,-z" + [0, 0, 0]: frac (-0.125, 0.625, -0.125) -> Cart (-1.0, 10.0, -4.0) (no wrapping)
        # 3) Op "-x,y+1/2,-z" + [1, -1, 2]: frac (0.875, -0.375, 1.875) -> Cart (7.0, -6.0, 60.0)
        # 4) Identity "x,y,z" + [1, -1, 2]: frac (1.125, -0.875, 2.125) -> Cart (9.0, -14.0, 68.0)
        # 5) Small heterogen LIG A 201 C1 at (3.0, 6.0, 12.0) -> frac (0.375, 0.375, 0.375)
        #    under "-x,y+1/2,-z" + [0, -1, 1] -> frac (-0.375, -0.125, 0.625) -> Cart (-3.0, -2.0, 20.0)
        # 6) Metal ZN A 301 ZN at (4.0, 8.0, 16.0) -> frac (0.5, 0.5, 0.5)
        #    under "-x,y+1/2,-z" + [1, 0, 1] -> frac (0.5, 1.0, 0.5) -> Cart (4.0, 16.0, 16.0)
        direct_identity = derive_symmetry_image_cartesian_coordinates(
            (1.0, 2.0, 4.0),
            unit_cell=(8.0, 16.0, 32.0, 90.0, 90.0, 90.0),
            symmetry_operation="x,y,z",
            lattice_translation=(0, 0, 0),
        )
        self.assertEqual(
            direct_identity["parent_cartesian_coordinates"],
            [1.0, 2.0, 4.0],
        )
        self.assertEqual(
            direct_identity["parent_fractional_coordinates"],
            [0.125, 0.125, 0.125],
        )
        self.assertEqual(
            direct_identity["operation_fractional_coordinates"],
            [0.125, 0.125, 0.125],
        )
        self.assertEqual(
            direct_identity["translated_fractional_coordinates"],
            [0.125, 0.125, 0.125],
        )
        self.assertEqual(
            direct_identity["coordinates"],
            [1.0, 2.0, 4.0],
        )
        self.assertEqual(direct_identity["x"], 1.0)
        self.assertEqual(direct_identity["y"], 2.0)
        self.assertEqual(direct_identity["z"], 4.0)

        direct_p21 = derive_symmetry_image_cartesian_coordinates(
            (1.0, 2.0, 4.0),
            unit_cell=(8.0, 16.0, 32.0, 90.0, 90.0, 90.0),
            symmetry_operation="-x,y+1/2,-z",
            lattice_translation=(1, -1, 2),
        )
        self.assertEqual(
            direct_p21["parent_cartesian_coordinates"],
            [1.0, 2.0, 4.0],
        )
        self.assertEqual(
            direct_p21["parent_fractional_coordinates"],
            [0.125, 0.125, 0.125],
        )
        self.assertEqual(
            direct_p21["operation_fractional_coordinates"],
            [-0.125, 0.625, -0.125],
        )
        self.assertEqual(
            direct_p21["translated_fractional_coordinates"],
            [0.875, -0.375, 1.875],
        )
        self.assertEqual(
            direct_p21["coordinates"],
            [7.0, -6.0, 60.0],
        )
        self.assertEqual(direct_p21["x"], 7.0)
        self.assertEqual(direct_p21["y"], -6.0)
        self.assertEqual(direct_p21["z"], 60.0)

        requests = [
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "x,y,z",
                "operation_index": 0,
                "lattice_translation": [0, 0, 0],
            },
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "-x,y+1/2,-z",
                "operation_index": 1,
                "lattice_translation": [0, 0, 0],
            },
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "-x,y+1/2,-z",
                "operation_index": 1,
                "lattice_translation": [1, -1, 2],
            },
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "x,y,z",
                "operation_index": 0,
                "lattice_translation": [1, -1, 2],
            },
            {
                "parent_atom_identity_key": [
                    1,
                    "A",
                    201,
                    "",
                    "LIG",
                    "C1",
                    "",
                ],
                "symmetry_operation": "-x,y+1/2,-z",
                "operation_index": 1,
                "lattice_translation": [0, -1, 1],
            },
            {
                "parent_atom_identity_key": [
                    1,
                    "A",
                    301,
                    "",
                    "ZN",
                    "ZN",
                    "",
                ],
                "symmetry_operation": "-x,y+1/2,-z",
                "operation_index": 1,
                "lattice_translation": [1, 0, 1],
            },
        ]
        stack = self._build_hand_computable_p21_stack(image_requests=requests)
        inv_before = copy.deepcopy(stack["inv"])

        self.assertEqual(
            stack["sup_doc"]["schema"],
            ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_SCHEMA,
        )
        sup_rec = derive_active_site_supplied_symmetry_images(
            stack["sup_doc"],
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
        )
        sup_rec_via_validator = (
            validate_active_site_supplied_symmetry_images_contract(
                stack["sup_doc"],
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
            )
        )
        self.assertEqual(sup_rec, sup_rec_via_validator)
        self.assertEqual(stack["inv"], inv_before)

        self.assertEqual(
            sup_rec["schema"],
            ACTIVE_SITE_SUPPLIED_SYMMETRY_IMAGES_RECEIPT_SCHEMA,
        )
        self.assertEqual(
            sup_rec["supplied_image_transform_status"],
            SUPPLIED_SYMMETRY_IMAGES_STATUS_VALIDATED,
        )
        self.assertEqual(
            sup_rec["coordinate_authority"],
            SUPPLIED_SYMMETRY_IMAGES_COORDINATE_AUTHORITY,
        )
        self.assertEqual(
            sup_rec["transform_sequence_id"],
            SYMMETRY_IMAGE_TRANSFORM_SEQUENCE_ID,
        )
        self.assertEqual(
            sup_rec["transform_arithmetic_model"],
            SYMMETRY_CONTEXT_ARITHMETIC_MODEL,
        )
        self.assertIs(sup_rec["parent_bytes_verified"], True)
        self.assertIs(sup_rec["parent_inventory_verified"], True)
        self.assertIs(sup_rec["parent_inventory_unmodified"], True)
        self.assertIs(sup_rec["appended_to_parent_inventory"], False)
        self.assertIs(sup_rec["supplied_image_transforms_verified"], True)
        self.assertEqual(
            sup_rec["expansion_completeness_status"],
            SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
        )
        self.assertEqual(
            sup_rec["symmetry_expansion_completeness_status"],
            SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
        )
        self.assertIs(sup_rec["u11_symmetry_expansion_complete"], False)
        self.assertIs(sup_rec["all_5a_symmetry_images_supplied_verified"], False)
        self.assertIs(sup_rec["symmetry_expansion_completeness_verified"], False)
        self.assertIs(sup_rec["symmetry_expansion_applied"], False)
        self.assertIs(sup_rec["special_position_merging_applied"], False)
        self.assertIs(sup_rec["prefreeze_ready"], False)
        self.assertIsNone(sup_rec["selected_identifier"])
        self.assertEqual(sup_rec["supplied_image_count"], 6)
        self.assertEqual(sup_rec["distinct_parent_atom_count"], 3)

        expected_ctx_contract_sha = stack["sym_rec"][
            "symmetry_context_contract_sha256"
        ]
        by_image_key: dict[
            tuple[tuple[Any, ...], str, tuple[int, int, int]], dict[str, Any]
        ] = {}
        for entry in sup_rec["supplied_images"]:
            self.assertEqual(
                entry["canonical_image_key"],
                [
                    expected_ctx_contract_sha,
                    entry["parent_atom_identity_key"],
                    entry["symmetry_operation"],
                    entry["lattice_translation"],
                ],
            )
            self.assertEqual(
                entry["image_identity_key"],
                {
                    "symmetry_context_contract_sha256": expected_ctx_contract_sha,
                    "parent_atom_identity_key": entry[
                        "parent_atom_identity_key"
                    ],
                    "symmetry_operation": entry["symmetry_operation"],
                    "operation_index": entry["operation_index"],
                    "lattice_translation": entry["lattice_translation"],
                },
            )
            self.assertNotEqual(
                entry["image_identity_key"],
                entry["parent_atom_identity_key"],
            )
            self.assertNotEqual(
                entry["canonical_image_key"],
                entry["parent_atom_identity_key"],
            )
            self.assertIs(entry["appended_to_parent_inventory"], False)
            lookup_key = (
                tuple(entry["parent_atom_identity_key"]),
                entry["symmetry_operation"],
                tuple(entry["lattice_translation"]),
            )
            by_image_key[lookup_key] = entry
        self.assertEqual(len(by_image_key), 6)

        ala_n_key = (1, "A", 10, "", "ALA", "N", "")
        img_id_0 = by_image_key[(ala_n_key, "x,y,z", (0, 0, 0))]
        self.assertEqual(img_id_0["operation_index"], 0)
        self.assertEqual(
            img_id_0["parent_cartesian_coordinates"], [1.0, 2.0, 4.0]
        )
        self.assertEqual(
            img_id_0["parent_fractional_coordinates"], [0.125, 0.125, 0.125]
        )
        self.assertEqual(
            img_id_0["operation_fractional_coordinates"], [0.125, 0.125, 0.125]
        )
        self.assertEqual(
            img_id_0["translated_fractional_coordinates"],
            [0.125, 0.125, 0.125],
        )
        self.assertEqual(img_id_0["coordinates"], [1.0, 2.0, 4.0])
        self.assertEqual(img_id_0["x"], 1.0)
        self.assertEqual(img_id_0["y"], 2.0)
        self.assertEqual(img_id_0["z"], 4.0)
        self.assertIs(img_id_0["is_identity_operation"], True)
        self.assertIs(img_id_0["is_zero_lattice_translation"], True)
        self.assertIs(img_id_0["is_asu_identity_transform"], True)
        self.assertEqual(
            img_id_0["pdb_record_category"], PDB_RECORD_CATEGORY_ATOM
        )
        self.assertEqual(
            img_id_0["residue_classification"], "polymer_residue"
        )
        self.assertIs(img_id_0["biological_polymer_membership"], True)
        self.assertEqual(
            img_id_0["ligand_selection_status"], "excluded_polymer_residue"
        )

        img_op1_0 = by_image_key[(ala_n_key, "-x,y+1/2,-z", (0, 0, 0))]
        self.assertEqual(img_op1_0["operation_index"], 1)
        self.assertEqual(
            img_op1_0["operation_fractional_coordinates"],
            [-0.125, 0.625, -0.125],
        )
        self.assertEqual(
            img_op1_0["translated_fractional_coordinates"],
            [-0.125, 0.625, -0.125],
        )
        self.assertEqual(img_op1_0["coordinates"], [-1.0, 10.0, -4.0])
        self.assertIs(img_op1_0["is_identity_operation"], False)
        self.assertIs(img_op1_0["is_zero_lattice_translation"], True)
        self.assertIs(img_op1_0["is_asu_identity_transform"], False)

        img_op1_shift = by_image_key[(ala_n_key, "-x,y+1/2,-z", (1, -1, 2))]
        self.assertEqual(
            img_op1_shift["translated_fractional_coordinates"],
            [0.875, -0.375, 1.875],
        )
        self.assertEqual(img_op1_shift["coordinates"], [7.0, -6.0, 60.0])
        self.assertIs(img_op1_shift["is_identity_operation"], False)
        self.assertIs(img_op1_shift["is_zero_lattice_translation"], False)
        self.assertIs(img_op1_shift["is_asu_identity_transform"], False)

        img_id_shift = by_image_key[(ala_n_key, "x,y,z", (1, -1, 2))]
        self.assertEqual(
            img_id_shift["translated_fractional_coordinates"],
            [1.125, -0.875, 2.125],
        )
        self.assertEqual(img_id_shift["coordinates"], [9.0, -14.0, 68.0])
        self.assertIs(img_id_shift["is_identity_operation"], True)
        self.assertIs(img_id_shift["is_zero_lattice_translation"], False)
        self.assertIs(img_id_shift["is_asu_identity_transform"], False)

        lig_c1_key = (1, "A", 201, "", "LIG", "C1", "")
        img_lig = by_image_key[(lig_c1_key, "-x,y+1/2,-z", (0, -1, 1))]
        self.assertEqual(
            img_lig["parent_cartesian_coordinates"], [3.0, 6.0, 12.0]
        )
        self.assertEqual(
            img_lig["parent_fractional_coordinates"], [0.375, 0.375, 0.375]
        )
        self.assertEqual(
            img_lig["operation_fractional_coordinates"],
            [-0.375, 0.875, -0.375],
        )
        self.assertEqual(
            img_lig["translated_fractional_coordinates"],
            [-0.375, -0.125, 0.625],
        )
        self.assertEqual(img_lig["coordinates"], [-3.0, -2.0, 20.0])
        self.assertEqual(img_lig["element"], "C")
        self.assertIs(img_lig["is_hydrogen"], False)
        self.assertIs(img_lig["is_metal"], False)
        self.assertEqual(img_lig["occupancy"], 0.75)
        self.assertEqual(img_lig["b_iso"], 18.25)
        self.assertEqual(img_lig["record_type"], "HETATM")
        self.assertIs(img_lig["is_water"], False)
        self.assertEqual(
            img_lig["pdb_record_category"],
            PDB_RECORD_CATEGORY_NONWATER_HETATM,
        )
        self.assertEqual(
            img_lig["residue_classification"],
            "small_heterogen_below_6_heavy_atoms",
        )
        self.assertIs(img_lig["biological_polymer_membership"], False)
        self.assertEqual(
            img_lig["ligand_selection_status"],
            "excluded_below_6_heavy_atoms",
        )

        zn_key = (1, "A", 301, "", "ZN", "ZN", "")
        img_zn = by_image_key[(zn_key, "-x,y+1/2,-z", (1, 0, 1))]
        self.assertEqual(
            img_zn["parent_cartesian_coordinates"], [4.0, 8.0, 16.0]
        )
        self.assertEqual(
            img_zn["parent_fractional_coordinates"], [0.5, 0.5, 0.5]
        )
        self.assertEqual(
            img_zn["operation_fractional_coordinates"], [-0.5, 1.0, -0.5]
        )
        self.assertEqual(
            img_zn["translated_fractional_coordinates"], [0.5, 1.0, 0.5]
        )
        self.assertEqual(img_zn["coordinates"], [4.0, 16.0, 16.0])
        self.assertEqual(img_zn["element"], "Zn")
        self.assertEqual(
            img_zn["parent_atom_identity_key"],
            [1, "A", 301, "", "ZN", "ZN", ""],
        )
        self.assertIs(img_zn["is_metal"], True)
        self.assertIs(img_zn["is_hydrogen"], False)
        self.assertEqual(img_zn["occupancy"], 0.5)
        self.assertEqual(img_zn["b_iso"], 22.0)
        self.assertEqual(img_zn["record_type"], "HETATM")
        self.assertIs(img_zn["is_water"], False)
        self.assertEqual(
            img_zn["pdb_record_category"],
            PDB_RECORD_CATEGORY_NONWATER_HETATM,
        )
        self.assertEqual(img_zn["residue_classification"], "metal_site")
        self.assertIs(img_zn["biological_polymer_membership"], False)
        self.assertEqual(
            img_zn["ligand_selection_status"],
            "retained_in_modeled_metal_sites",
        )

        verified = verify_active_site_supplied_symmetry_images_record(
            sup_rec,
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
            supplied_images_document=stack["sup_doc"],
            inventory_record=stack["inv"],
            classification_record=stack["cls"],
            selection_contract_record=stack["sel_rec"],
            target_metadata_contract_record=stack["meta_rec"],
            symmetry_context_record=stack["sym_rec"],
        )
        self.assertEqual(verified, sup_rec)
        verified_bytes = verify_active_site_supplied_symmetry_images_record(
            canonical_json_bytes(sup_rec),
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=canonical_json_bytes(stack["ann"]),
            selection_document=canonical_json_bytes(stack["sel_doc"]),
            target_metadata_document=canonical_json_bytes(stack["meta_doc"]),
            symmetry_context_document=canonical_json_bytes(stack["sym_doc"]),
            supplied_images_document=canonical_json_bytes(stack["sup_doc"]),
        )
        self.assertEqual(verified_bytes, sup_rec)

    def test_empty_and_truncated_supplied_image_lists_remain_completeness_unassessed(
        self,
    ) -> None:
        """Empty and truncated supplied-image lists verify parent inventory without claiming U11 completeness."""
        empty_stack = self._build_hand_computable_p21_stack(image_requests=[])
        empty_rec = derive_active_site_supplied_symmetry_images(
            empty_stack["sup_doc"],
            parent_model_bytes=empty_stack["pdb_bytes"],
            annotation_document=empty_stack["ann"],
            selection_document=empty_stack["sel_doc"],
            target_metadata_document=empty_stack["meta_doc"],
            symmetry_context_document=empty_stack["sym_doc"],
        )
        self.assertEqual(empty_rec["supplied_image_count"], 0)
        self.assertEqual(empty_rec["distinct_parent_atom_count"], 0)
        self.assertEqual(empty_rec["supplied_images"], [])
        self.assertIs(empty_rec["parent_inventory_verified"], True)
        self.assertIs(empty_rec["supplied_image_transforms_verified"], True)
        self.assertEqual(
            empty_rec["expansion_completeness_status"],
            SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
        )
        self.assertEqual(
            empty_rec["symmetry_expansion_completeness_status"],
            SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
        )
        self.assertIs(empty_rec["u11_symmetry_expansion_complete"], False)
        self.assertIs(
            empty_rec["all_5a_symmetry_images_supplied_verified"], False
        )
        self.assertIs(
            empty_rec["symmetry_expansion_completeness_verified"], False
        )
        self.assertIs(empty_rec["symmetry_expansion_applied"], False)
        self.assertIs(empty_rec["prefreeze_ready"], False)

        truncated_stack = self._build_hand_computable_p21_stack(
            image_requests=[
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "lattice_translation": [0, 0, 0],
                }
            ]
        )
        truncated_rec = derive_active_site_supplied_symmetry_images(
            truncated_stack["sup_doc"],
            parent_model_bytes=truncated_stack["pdb_bytes"],
            annotation_document=truncated_stack["ann"],
            selection_document=truncated_stack["sel_doc"],
            target_metadata_document=truncated_stack["meta_doc"],
            symmetry_context_document=truncated_stack["sym_doc"],
        )
        self.assertEqual(truncated_rec["supplied_image_count"], 1)
        self.assertEqual(truncated_rec["distinct_parent_atom_count"], 1)
        self.assertIs(truncated_rec["parent_inventory_verified"], True)
        self.assertIs(truncated_rec["supplied_image_transforms_verified"], True)
        self.assertEqual(
            truncated_rec["expansion_completeness_status"],
            SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
        )
        self.assertEqual(
            truncated_rec["symmetry_expansion_completeness_status"],
            SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
        )
        self.assertIs(truncated_rec["u11_symmetry_expansion_complete"], False)
        self.assertIs(
            truncated_rec["all_5a_symmetry_images_supplied_verified"], False
        )
        self.assertIs(
            truncated_rec["symmetry_expansion_completeness_verified"], False
        )
        self.assertIs(truncated_rec["symmetry_expansion_applied"], False)
        self.assertIs(truncated_rec["prefreeze_ready"], False)

    def test_negative_filed_alias_carrier_and_domain_counterexamples(
        self,
    ) -> None:
        """Issues #1517/#1518 and domain negatives fail closed on builder, validator, and replay routes."""
        stack = self._build_hand_computable_p21_stack(
            image_requests=[
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "lattice_translation": [0, 0, 0],
                }
            ]
        )
        base_sup = stack["sup_doc"]

        def _assert_builder_and_validator_reject(
            bad_req: dict[str, Any], pattern: str
        ) -> None:
            with self.assertRaisesRegex(ValueError, pattern):
                build_active_site_supplied_symmetry_images_document(
                    target_id="SYNTH_2426_P21",
                    parent_model_sha256=stack["inv"]["parent_model_sha256"],
                    inventory_sha256=stack["inv"]["inventory_sha256"],
                    annotation_document_sha256=stack["cls"][
                        "annotation_document_sha256"
                    ],
                    classification_contract_sha256=stack["cls"][
                        "classification_contract_sha256"
                    ],
                    selection_document_sha256=stack["sel_rec"][
                        "selection_document_sha256"
                    ],
                    selection_contract_sha256=stack["sel_rec"][
                        "selection_contract_sha256"
                    ],
                    target_metadata_sha256=stack["meta_rec"][
                        "target_metadata_sha256"
                    ],
                    target_metadata_contract_sha256=stack["meta_rec"][
                        "target_metadata_contract_sha256"
                    ],
                    symmetry_context_sha256=stack["sym_rec"][
                        "symmetry_context_sha256"
                    ],
                    symmetry_context_contract_sha256=stack["sym_rec"][
                        "symmetry_context_contract_sha256"
                    ],
                    parent_dataset_id="SYNTH_DS_2426_P21",
                    parent_mtz_sha256="b" * 64,
                    image_requests=[bad_req],
                )
            bad_doc = copy.deepcopy(base_sup)
            bad_doc["image_requests"] = [bad_req]
            with self.assertRaisesRegex(ValueError, pattern):
                validate_active_site_supplied_symmetry_images_contract(
                    bad_doc,
                    parent_model_bytes=stack["pdb_bytes"],
                    annotation_document=stack["ann"],
                    selection_document=stack["sel_doc"],
                    target_metadata_document=stack["meta_doc"],
                    symmetry_context_document=stack["sym_doc"],
                )

        # Issue #1517: contradictory or malformed aliases must be rejected on BOTH builder and validator.
        _assert_builder_and_validator_reject(
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "parent_atom_key": [1, "A", 10, "", "ALA", "CA", ""],
                "symmetry_operation": "x,y,z",
                "lattice_translation": [0, 0, 0],
            },
            "Contradictory parent_atom_identity_key",
        )
        _assert_builder_and_validator_reject(
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "parent_atom_key": "not-a-7-tuple",
                "symmetry_operation": "x,y,z",
                "lattice_translation": [0, 0, 0],
            },
            "parent_atom_key",
        )
        _assert_builder_and_validator_reject(
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "x,y,z",
                "operation_xyz": "-x,y+1/2,-z",
                "lattice_translation": [0, 0, 0],
            },
            "Contradictory symmetry_operation",
        )
        _assert_builder_and_validator_reject(
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "x,y,z",
                "operation_xyz": 123,
                "lattice_translation": [0, 0, 0],
            },
            "operation_xyz",
        )
        _assert_builder_and_validator_reject(
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "x,y,z",
                "lattice_translation": [0, 0, 0],
                "lattice_shift": [1, 0, 0],
            },
            "Contradictory lattice_translation",
        )
        _assert_builder_and_validator_reject(
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "x,y,z",
                "lattice_translation": [0, 0, 0],
                "lattice_shift": [True, 0, 0],
            },
            "lattice_shift",
        )
        _assert_builder_and_validator_reject(
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "x,y,z",
                "lattice_translation": [0, 0, 0],
                "operation_index": True,
            },
            "operation_index",
        )

        # Issue #1518: both image_requests and supplied_image_requests carriers must be independently validated.
        for bad_carrier in ({}, "", None, 42):
            doc_bad_alt = copy.deepcopy(base_sup)
            doc_bad_alt["image_requests"] = []
            doc_bad_alt["supplied_image_requests"] = bad_carrier
            with self.assertRaisesRegex(
                ValueError, "supplied_image_requests must be a sequence"
            ):
                validate_active_site_supplied_symmetry_images_contract(
                    doc_bad_alt,
                    parent_model_bytes=stack["pdb_bytes"],
                    annotation_document=stack["ann"],
                    selection_document=stack["sel_doc"],
                    target_metadata_document=stack["meta_doc"],
                    symmetry_context_document=stack["sym_doc"],
                )
            doc_bad_primary = copy.deepcopy(base_sup)
            doc_bad_primary["image_requests"] = bad_carrier
            doc_bad_primary["supplied_image_requests"] = []
            with self.assertRaisesRegex(
                ValueError, "image_requests must be a sequence"
            ):
                validate_active_site_supplied_symmetry_images_contract(
                    doc_bad_primary,
                    parent_model_bytes=stack["pdb_bytes"],
                    annotation_document=stack["ann"],
                    selection_document=stack["sel_doc"],
                    target_metadata_document=stack["meta_doc"],
                    symmetry_context_document=stack["sym_doc"],
                )

        # Issue #1518: non-empty supplied_image_requests with bool/float substitution or contradictory item.
        doc_bool_alt = copy.deepcopy(base_sup)
        doc_bool_alt["supplied_image_requests"] = [
            {
                "parent_atom_identity_key": [
                    True,
                    "A",
                    10,
                    "",
                    "ALA",
                    "N",
                    "",
                ],
                "symmetry_operation": "-x,y+1/2,-z",
                "lattice_translation": [False, 0, 0],
            }
        ]
        with self.assertRaisesRegex(
            ValueError, "supplied_image_requests\\[0\\]"
        ):
            validate_active_site_supplied_symmetry_images_contract(
                doc_bool_alt,
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
            )

        doc_mismatch_alt = copy.deepcopy(base_sup)
        doc_mismatch_alt["supplied_image_requests"] = [
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "-x,y+1/2,-z",
                "lattice_translation": [1, 0, 0],
            }
        ]
        with self.assertRaisesRegex(
            ValueError,
            "Contradictory image_requests vs supplied_image_requests",
        ):
            validate_active_site_supplied_symmetry_images_contract(
                doc_mismatch_alt,
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
            )

        # Domain negatives: non-member op, non-canonical syntax, embedded lattice shift, wrong op index.
        for bad_op, pattern in (
            ("-x,-y,-z", "does not belong to verified space group"),
            ("-x,1/2+y,-z", "must equal canonical Gemmi triplet"),
            ("x+1,y,z", "embedded lattice shift"),
        ):
            bad_doc = copy.deepcopy(base_sup)
            bad_doc["image_requests"] = [
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": bad_op,
                    "lattice_translation": [0, 0, 0],
                }
            ]
            with self.assertRaisesRegex(ValueError, pattern):
                validate_active_site_supplied_symmetry_images_contract(
                    bad_doc,
                    parent_model_bytes=stack["pdb_bytes"],
                    annotation_document=stack["ann"],
                    selection_document=stack["sel_doc"],
                    target_metadata_document=stack["meta_doc"],
                    symmetry_context_document=stack["sym_doc"],
                )

        bad_op_idx_doc = copy.deepcopy(base_sup)
        bad_op_idx_doc["image_requests"] = [
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "-x,y+1/2,-z",
                "operation_index": 0,
                "lattice_translation": [0, 0, 0],
            }
        ]
        with self.assertRaisesRegex(
            ValueError,
            "operation_index=0 disagrees with canonical operation_index=1",
        ):
            validate_active_site_supplied_symmetry_images_contract(
                bad_op_idx_doc,
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
            )

        # Missing parent atom 7-key, wrong model_num, duplicate image requests, and equivalent operation aliases.
        missing_parent_doc = copy.deepcopy(base_sup)
        missing_parent_doc["image_requests"] = [
            {
                "parent_atom_identity_key": [
                    1,
                    "A",
                    999,
                    "",
                    "ALA",
                    "N",
                    "",
                ],
                "symmetry_operation": "x,y,z",
                "lattice_translation": [0, 0, 0],
            }
        ]
        with self.assertRaisesRegex(
            ValueError, "references unknown/wrong parent atom"
        ):
            validate_active_site_supplied_symmetry_images_contract(
                missing_parent_doc,
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
            )

        wrong_model_parent_doc = copy.deepcopy(base_sup)
        wrong_model_parent_doc["image_requests"] = [
            {
                "parent_atom_identity_key": [
                    2,
                    "A",
                    10,
                    "",
                    "ALA",
                    "N",
                    "",
                ],
                "symmetry_operation": "x,y,z",
                "lattice_translation": [0, 0, 0],
            }
        ]
        with self.assertRaisesRegex(ValueError, "wrong model_num=2"):
            validate_active_site_supplied_symmetry_images_contract(
                wrong_model_parent_doc,
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
            )

        for dup_requests in (
            [
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "lattice_translation": [0, 0, 0],
                },
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "lattice_translation": [0, 0, 0],
                },
            ],
            [
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "x,y,z",
                    "lattice_translation": [1, 0, 0],
                },
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "x+1,y,z",
                    "lattice_translation": [0, 0, 0],
                },
            ],
            [
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "x+1,y,z",
                    "lattice_translation": [0, 0, 0],
                },
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "x,y,z",
                    "lattice_translation": [1, 0, 0],
                },
            ],
        ):
            dup_doc = copy.deepcopy(base_sup)
            dup_doc["image_requests"] = dup_requests
            with self.assertRaisesRegex(
                ValueError, "Duplicate canonical symmetry image identity"
            ):
                validate_active_site_supplied_symmetry_images_contract(
                    dup_doc,
                    parent_model_bytes=stack["pdb_bytes"],
                    annotation_document=stack["ann"],
                    selection_document=stack["sel_doc"],
                    target_metadata_document=stack["meta_doc"],
                    symmetry_context_document=stack["sym_doc"],
                )

        for forbidden_key, forbidden_val in (
            ("x", 1.0),
            ("coordinates", [1.0, 2.0, 4.0]),
            ("xyz", [1.0, 2.0, 4.0]),
            ("derived_coordinates", [1.0, 2.0, 4.0]),
            ("fractional_coordinates", [0.125, 0.125, 0.125]),
            ("occupancy", 1.0),
            ("b_iso", 12.5),
            ("element", "N"),
            ("residue_classification", "polymer_residue"),
        ):
            _assert_builder_and_validator_reject(
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "x,y,z",
                    "lattice_translation": [0, 0, 0],
                    forbidden_key: forbidden_val,
                },
                "cannot supply authoritative coordinate or provenance field",
            )

    def test_negative_source_replay_self_rehash_and_false_readiness_tamper(
        self,
    ) -> None:
        """Self-rehashed receipt tampering and forged readiness/completeness flags fail closed."""
        stack = self._build_hand_computable_p21_stack(
            image_requests=[
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "lattice_translation": [0, 0, 0],
                }
            ]
        )
        sup_rec = derive_active_site_supplied_symmetry_images(
            stack["sup_doc"],
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
        )

        def _rehash_supplied_images_receipt(
            mutated: dict[str, Any],
        ) -> dict[str, Any]:
            rehashed = copy.deepcopy(mutated)
            without_sha = {
                k: v
                for k, v in rehashed.items()
                if k != "supplied_images_contract_sha256"
            }
            rehashed["supplied_images_contract_sha256"] = (
                canonical_json_sha256(stamp_result_free_receipt(without_sha))
            )
            return rehashed

        # Un-rehashed receipt tamper fails digest check immediately.
        unrehashed_tamper = copy.deepcopy(sup_rec)
        unrehashed_tamper["supplied_images"][0]["x"] = -2.0
        with self.assertRaisesRegex(
            ValueError, "supplied_images_contract_sha256 mismatch"
        ):
            verify_active_site_supplied_symmetry_images_record(
                unrehashed_tamper,
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
            )

        # Rehashed receipt tampering on derived coordinates or parent provenance must fail replay.
        coord_tamper = copy.deepcopy(sup_rec)
        coord_tamper["supplied_images"][0]["x"] = -2.0
        coord_tamper["supplied_images"][0]["coordinates"][0] = -2.0
        with self.assertRaisesRegex(
            ValueError,
            "Supplied supplied_images_record disagrees with recomputed supplied symmetry images",
        ):
            verify_active_site_supplied_symmetry_images_record(
                _rehash_supplied_images_receipt(coord_tamper),
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
            )

        b_iso_tamper = copy.deepcopy(sup_rec)
        b_iso_tamper["supplied_images"][0]["b_iso"] = 99.0
        with self.assertRaisesRegex(
            ValueError,
            "Supplied supplied_images_record disagrees with recomputed supplied symmetry images",
        ):
            verify_active_site_supplied_symmetry_images_record(
                _rehash_supplied_images_receipt(b_iso_tamper),
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
            )

        for forged_flag in (
            "u11_symmetry_expansion_complete",
            "all_5a_symmetry_images_supplied_verified",
            "symmetry_expansion_completeness_verified",
            "symmetry_expansion_applied",
            "prefreeze_ready",
            "archive_truth_verified",
            "appended_to_parent_inventory",
            "special_position_merging_applied",
        ):
            forged_doc = copy.deepcopy(stack["sup_doc"])
            forged_doc[forged_flag] = True
            with self.assertRaisesRegex(ValueError, forged_flag):
                validate_active_site_supplied_symmetry_images_contract(
                    forged_doc,
                    parent_model_bytes=stack["pdb_bytes"],
                    annotation_document=stack["ann"],
                    selection_document=stack["sel_doc"],
                    target_metadata_document=stack["meta_doc"],
                    symmetry_context_document=stack["sym_doc"],
                )
            forged_rec = copy.deepcopy(sup_rec)
            forged_rec[forged_flag] = True
            with self.assertRaisesRegex(ValueError, forged_flag):
                verify_active_site_supplied_symmetry_images_record(
                    _rehash_supplied_images_receipt(forged_rec),
                    parent_model_bytes=stack["pdb_bytes"],
                    annotation_document=stack["ann"],
                    selection_document=stack["sel_doc"],
                    target_metadata_document=stack["meta_doc"],
                    symmetry_context_document=stack["sym_doc"],
                    supplied_images_document=stack["sup_doc"],
                )

        # Source-replay mismatches on parent_model_bytes, supplied_images_document, symmetry_context_record, and inventory_record.
        with self.assertRaisesRegex(ValueError, "parent_model_sha256"):
            verify_active_site_supplied_symmetry_images_record(
                sup_rec,
                parent_model_bytes=stack["pdb_bytes"] + b"\n",
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
            )

        mutated_sup_doc = copy.deepcopy(stack["sup_doc"])
        mutated_sup_doc["image_requests"][0]["lattice_translation"] = [1, 0, 0]
        with self.assertRaisesRegex(
            ValueError,
            "Supplied supplied_images_record disagrees with recomputed supplied symmetry images",
        ):
            verify_active_site_supplied_symmetry_images_record(
                sup_rec,
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=mutated_sup_doc,
            )

        stale_sym_rec = copy.deepcopy(stack["sym_rec"])
        stale_sym_rec["unit_cell"]["a"] = 10.0
        stale_sym_rec["cell_a_b_c_alpha_beta_gamma"][0] = 10.0
        without_sym_sha = {
            k: v
            for k, v in stale_sym_rec.items()
            if k != "symmetry_context_contract_sha256"
        }
        stale_sym_rec["symmetry_context_contract_sha256"] = (
            canonical_json_sha256(stamp_result_free_receipt(without_sym_sha))
        )
        with self.assertRaisesRegex(
            ValueError,
            "Supplied symmetry_context_record disagrees with recomputed symmetry context",
        ):
            verify_active_site_supplied_symmetry_images_record(
                sup_rec,
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
                symmetry_context_record=stale_sym_rec,
            )

        rehashed_trunc_inv = _rehash_truncated_inventory_record(
            stack["inv"], kept_atoms=stack["inv"]["atoms"][:-1]
        )
        with self.assertRaisesRegex(
            ValueError, "inventory_sha256|inventory_record"
        ):
            verify_active_site_supplied_symmetry_images_record(
                sup_rec,
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
                inventory_record=rehashed_trunc_inv,
            )


class TestTask2320SymmetryPopulationAndRegistryContract(unittest.TestCase):
    """Task 2320: Supplied-image population geometry and result-free active-site registry."""

    def _build_hand_computable_population_stack(
        self,
        *,
        image_requests: list[dict[str, Any]],
        receptor_residue_distance_mode: str = "residue_heavy_centroid_within_cutoff",
        symmetry_mate_inclusion_policy: str = "include_symexp_within_5.0A",
    ) -> dict[str, Any]:
        """Build a byte-backed P 1 21 1 stack with fixed ASU metal + 6-atom ligand + 4-atom polymer ALA."""
        target_id = "SYNTH_2320_POP"
        dataset_id = "SYNTH_DS_2320_POP"
        mtz_sha = "c" * 64
        cryst1_line = (
            "CRYST1    8.000   16.000   32.000  90.00  90.00  90.00 P 1 21 1      2"
        )
        lines = [
            cryst1_line,
            _pdb_line(
                record_type="ATOM",
                serial=1,
                atom_name="N",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=1.000,
                y=2.000,
                z=4.000,
                occupancy=1.00,
                b_iso=12.00,
                element="N",
            ),
            _pdb_line(
                record_type="ATOM",
                serial=2,
                atom_name="CA",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=2.000,
                y=2.000,
                z=4.000,
                occupancy=1.00,
                b_iso=14.00,
                element="C",
            ),
            _pdb_line(
                record_type="ATOM",
                serial=3,
                atom_name="C",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=1.000,
                y=3.000,
                z=4.000,
                occupancy=1.00,
                b_iso=16.00,
                element="C",
            ),
            _pdb_line(
                record_type="ATOM",
                serial=4,
                atom_name="O",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=2.000,
                y=4.000,
                z=4.000,
                occupancy=0.50,
                b_iso=20.00,
                element="O",
            ),
            "TER       5      ALA A  10",
            _pdb_line(
                record_type="HETATM",
                serial=6,
                atom_name="C1",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=-1.000,
                y=10.000,
                z=0.000,
                occupancy=1.00,
                b_iso=18.00,
                element="C",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=7,
                atom_name="C2",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=1.000,
                y=10.000,
                z=0.000,
                occupancy=1.00,
                b_iso=18.00,
                element="C",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=8,
                atom_name="C3",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=0.000,
                y=9.000,
                z=0.000,
                occupancy=1.00,
                b_iso=18.00,
                element="C",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=9,
                atom_name="N4",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=0.000,
                y=11.000,
                z=0.000,
                occupancy=1.00,
                b_iso=18.00,
                element="N",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=10,
                atom_name="O5",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=0.000,
                y=10.000,
                z=-1.000,
                occupancy=1.00,
                b_iso=18.00,
                element="O",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=11,
                atom_name="S6",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=0.000,
                y=10.000,
                z=1.000,
                occupancy=1.00,
                b_iso=18.00,
                element="S",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=12,
                atom_name="ZN",
                resname="ZN",
                chain_id="A",
                resseq=301,
                x=3.000,
                y=10.000,
                z=-4.000,
                occupancy=1.00,
                b_iso=22.00,
                element="ZN",
            ),
            "END",
        ]
        pdb_bytes = ("\n".join(lines) + "\n").encode("ascii")
        inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
        ann: dict[str, Any] = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": target_id,
            "parent_model_sha256": inv["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "review_citation": (
                "Synthetic reviewed annotation fixture for Task 2320 population geometry."
            ),
            "synthetic_example_only": True,
            "polymer_attestation_citation": (
                "Reviewed synthetic chain A ALA 10 polymer attestation."
            ),
            "attested_polymer_residue_keys": [
                [1, "A", 10, "", "ALA"],
            ],
            "residue_annotations": [
                {
                    "residue_key": [1, "A", 201, "", "LIG"],
                    "classification": "standalone_ligand",
                    "declared_unique_heavy_atom_count": 6,
                    "expected_included": True,
                },
                {
                    "residue_key": [1, "A", 301, "", "ZN"],
                    "classification": "metal_site",
                    "declared_unique_heavy_atom_count": 1,
                    "atom_identity_keys": [
                        [1, "A", 301, "", "ZN", "ZN", ""],
                    ],
                },
            ],
        }
        cls = classify_parent_atom_inventory(
            inv,
            ann,
            parent_model_bytes=pdb_bytes,
            require_parent_bytes_verified=True,
        )
        conventions = _build_resolved_conventions()
        conventions["symmetry_mate_inclusion_policy"] = (
            symmetry_mate_inclusion_policy
        )
        conventions["receptor_residue_distance_mode"] = (
            receptor_residue_distance_mode
        )
        sel_doc: dict[str, Any] = {
            "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": target_id,
            "parent_model_sha256": inv["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "annotation_document_sha256": cls["annotation_document_sha256"],
            "classification_contract_sha256": cls[
                "classification_contract_sha256"
            ],
            "parent_dataset_id": dataset_id,
            "parent_mtz_sha256": mtz_sha,
            "synthetic_example_convention_only": True,
            "user_selected_for_future_trials": False,
            "u11_fixed_parameters": copy.deepcopy(
                U11_FIXED_SELECTION_PARAMETERS
            ),
            "conventions": conventions,
            "flexible_terminal_tail_residues": [],
            "selected_ligand_residue_keys": [
                [1, "A", 201, "", "LIG"],
            ],
            "selected_metal_atom_keys": [
                [1, "A", 301, "", "ZN", "ZN", ""],
            ],
        }
        sel_rec = validate_active_site_selection_contract(
            sel_doc,
            inventory_record=inv,
            classification_record=cls,
            annotation_document=ann,
            parent_model_bytes=pdb_bytes,
            require_resolved=True,
            expected_parent_dataset_id=dataset_id,
            expected_parent_mtz_sha256=mtz_sha,
        )
        meta_doc = _build_positive_target_metadata_doc(
            inv,
            target_id=target_id,
            parent_dataset_id=dataset_id,
            parent_mtz_sha256=mtz_sha,
            d_min=1.75,
        )
        meta_rec = validate_active_site_target_metadata_contract(
            meta_doc,
            inventory_record=inv,
            selection_contract_record=sel_rec,
        )
        sym_doc = build_active_site_symmetry_context_document(
            target_id=target_id,
            parent_model_sha256=inv["parent_model_sha256"],
            inventory_sha256=inv["inventory_sha256"],
            annotation_document_sha256=cls["annotation_document_sha256"],
            classification_contract_sha256=cls[
                "classification_contract_sha256"
            ],
            selection_document_sha256=sel_rec["selection_document_sha256"],
            selection_contract_sha256=sel_rec["selection_contract_sha256"],
            target_metadata_sha256=meta_rec["target_metadata_sha256"],
            target_metadata_contract_sha256=meta_rec[
                "target_metadata_contract_sha256"
            ],
            parent_dataset_id=dataset_id,
            parent_mtz_sha256=mtz_sha,
            unit_cell=[8.0, 16.0, 32.0, 90.0, 90.0, 90.0],
            space_group_symbol="P 1 21 1",
            space_group_operations=["x,y,z", "-x,y+1/2,-z"],
            coordinate_setting=SYMMETRY_COORDINATE_SETTING_STANDARD,
            synthetic_example_convention_only=True,
        )
        sym_rec = validate_active_site_symmetry_context_contract(
            sym_doc,
            parent_model_bytes=pdb_bytes,
            annotation_document=ann,
            selection_document=sel_doc,
            target_metadata_document=meta_doc,
            inventory_record=inv,
            classification_record=cls,
            selection_contract_record=sel_rec,
            target_metadata_contract_record=meta_rec,
        )
        sup_doc = build_active_site_supplied_symmetry_images_document(
            target_id=target_id,
            parent_model_sha256=inv["parent_model_sha256"],
            inventory_sha256=inv["inventory_sha256"],
            annotation_document_sha256=cls["annotation_document_sha256"],
            classification_contract_sha256=cls[
                "classification_contract_sha256"
            ],
            selection_document_sha256=sel_rec["selection_document_sha256"],
            selection_contract_sha256=sel_rec["selection_contract_sha256"],
            target_metadata_sha256=meta_rec["target_metadata_sha256"],
            target_metadata_contract_sha256=meta_rec[
                "target_metadata_contract_sha256"
            ],
            symmetry_context_sha256=sym_rec["symmetry_context_sha256"],
            symmetry_context_contract_sha256=sym_rec[
                "symmetry_context_contract_sha256"
            ],
            parent_dataset_id=dataset_id,
            parent_mtz_sha256=mtz_sha,
            image_requests=image_requests,
            synthetic_example_convention_only=True,
        )
        sup_rec = derive_active_site_supplied_symmetry_images(
            sup_doc,
            parent_model_bytes=pdb_bytes,
            annotation_document=ann,
            selection_document=sel_doc,
            target_metadata_document=meta_doc,
            symmetry_context_document=sym_doc,
        )
        return {
            "pdb_bytes": pdb_bytes,
            "inv": inv,
            "ann": ann,
            "cls": cls,
            "sel_doc": sel_doc,
            "sel_rec": sel_rec,
            "meta_doc": meta_doc,
            "meta_rec": meta_rec,
            "sym_doc": sym_doc,
            "sym_rec": sym_rec,
            "sup_doc": sup_doc,
            "sup_rec": sup_rec,
        }

    def test_positive_hand_computable_supplied_images_change_sphere_pocket_and_b_shells(
        self,
    ) -> None:
        """Hand-computable supplied images change 3.20 A sphere, 4.0 A pocket, and 4.0/5.0 A B-shell memberships/denominators."""
        empty_stack = self._build_hand_computable_population_stack(
            image_requests=[]
        )
        empty_pop = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=empty_stack["pdb_bytes"],
            annotation_document=empty_stack["ann"],
            selection_document=empty_stack["sel_doc"],
            target_metadata_document=empty_stack["meta_doc"],
            symmetry_context_document=empty_stack["sym_doc"],
            supplied_images_document=empty_stack["sup_doc"],
        )
        empty_m = empty_pop["modeled_metal_site_geometries"][0]
        empty_l = empty_pop["ligand_site_geometries"][0]
        self.assertEqual(empty_m["member_atom_count"], 0)
        self.assertEqual(empty_m["binding_pocket_4a"]["member_atom_count"], 0)
        self.assertEqual(
            empty_m["local_b_factor_shell_4a"]["member_atom_count"], 0
        )
        self.assertEqual(
            empty_m["local_b_factor_shell_4a"]["occupancy_denominator"], 0.0
        )
        self.assertEqual(
            empty_m["local_b_factor_shell_4a"]["shell_status"],
            B_SHELL_STATUS_EMPTY,
        )
        # In the 5.0 A metal B-shell, ASU LIG atoms C2 (sqrt(20) A) and O5 (sqrt(18) A) are within 5.0 A.
        self.assertEqual(
            empty_m["local_b_factor_shell_5a"]["member_atom_count"], 2
        )
        self.assertEqual(
            empty_m["local_b_factor_shell_5a"]["asu_member_atom_count"], 2
        )
        self.assertEqual(
            empty_m["local_b_factor_shell_5a"][
                "supplied_image_member_atom_count"
            ],
            0,
        )
        self.assertEqual(
            empty_m["local_b_factor_shell_5a"]["occupancy_denominator"], 2.0
        )
        self.assertEqual(empty_l["binding_pocket_4a"]["member_atom_count"], 0)
        self.assertEqual(
            empty_l["local_b_factor_shell_4a"]["member_atom_count"], 0
        )
        self.assertEqual(
            empty_l["local_b_factor_shell_4a"]["occupancy_denominator"], 0.0
        )

        # Now supply 3 hand-computable images of ALA A 10 across 2 distinct translations:
        # 1) ALA A 10 N (1, 2, 4, occ=1.0, b=12.0) under "-x,y+1/2,-z" + [0, 0, 0] -> (-1.0, 10.0, -4.0):
        #    - distance to ZN (3, 10, -4) = 4.0 A (outside 3.20 A sphere, inside 4.0 A pocket & 4.0/5.0 A B-shells)
        #    - distance to LIG O5 (0, 10, -1) = sqrt(10) A <= 4.0 A (inside LIG 4.0 A pocket & 4.0/5.0 A B-shells)
        # 2) ALA A 10 CA (2, 2, 4, occ=1.0, b=14.0) under "-x,y+1/2,-z" + [1, 0, 0] -> (6.0, 10.0, -4.0):
        #    - distance to ZN (3, 10, -4) = 3.0 A (inside 3.20 A sphere, 4.0 A pocket, and 4.0/5.0 A B-shells)
        # 3) ALA A 10 O (2, 4, 4, occ=0.5, b=20.0) under "-x,y+1/2,-z" + [1, 0, 0] -> (6.0, 12.0, -4.0):
        #    - distance to ZN (3, 10, -4) = sqrt(13) = 3.605551275463989 A (outside 3.20 A sphere, inside 4.0 A pocket & B-shells)
        image_requests = [
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "N", ""],
                "symmetry_operation": "-x,y+1/2,-z",
                "operation_index": 1,
                "lattice_translation": [0, 0, 0],
            },
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "CA", ""],
                "symmetry_operation": "-x,y+1/2,-z",
                "operation_index": 1,
                "lattice_translation": [1, 0, 0],
            },
            {
                "parent_atom_identity_key": [1, "A", 10, "", "ALA", "O", ""],
                "symmetry_operation": "-x,y+1/2,-z",
                "operation_index": 1,
                "lattice_translation": [1, 0, 0],
            },
        ]
        stack = self._build_hand_computable_population_stack(
            image_requests=image_requests
        )
        inv_before = copy.deepcopy(stack["inv"])

        pop_rec = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
            supplied_images_document=stack["sup_doc"],
            inventory_record=stack["inv"],
            classification_record=stack["cls"],
            selection_contract_record=stack["sel_rec"],
            target_metadata_contract_record=stack["meta_rec"],
            symmetry_context_record=stack["sym_rec"],
            supplied_images_record=stack["sup_rec"],
        )
        pop_via_validator = (
            validate_active_site_supplied_image_population_geometry_contract(
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
            )
        )
        self.assertEqual(pop_rec, pop_via_validator)
        self.assertEqual(stack["inv"], inv_before)
        self.assertEqual(len(stack["inv"]["atoms"]), 11)

        verified_pop = verify_active_site_supplied_image_population_geometry_record(
            pop_rec,
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
            supplied_images_document=stack["sup_doc"],
        )
        self.assertEqual(verified_pop, pop_rec)

        self.assertEqual(
            pop_rec["schema"],
            ACTIVE_SITE_SUPPLIED_IMAGE_POPULATION_GEOMETRY_RECEIPT_SCHEMA,
        )
        self.assertEqual(
            pop_rec["membership_coordinate_scope"],
            LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES,
        )
        self.assertIs(pop_rec["supplied_symmetry_images_evaluated"], True)
        self.assertIs(pop_rec["parent_inventory_unmodified"], True)
        self.assertIs(pop_rec["appended_to_parent_inventory"], False)
        self.assertEqual(pop_rec["asu_parent_atom_count"], 11)
        self.assertEqual(pop_rec["supplied_image_count"], 3)
        self.assertEqual(pop_rec["combined_population_atom_count"], 14)

        sym_sha = stack["sym_rec"]["symmetry_context_contract_sha256"]
        m_geom = pop_rec["modeled_metal_site_geometries"][0]
        self.assertEqual(
            m_geom["anchor_coordinate_source"],
            POPULATION_COORDINATE_SOURCE_ASU_PARENT,
        )
        self.assertIs(m_geom["anchor_is_symmetry_image"], False)
        self.assertEqual(m_geom["anchor_coordinates_xyz"], [3.0, 10.0, -4.0])

        # 3.20 A metal inner sphere: 1 image member (ALA A 10 CA under [1, 0, 0] at 3.0 A)
        self.assertEqual(m_geom["member_atom_count"], 1)
        self.assertEqual(m_geom["asu_member_atom_count"], 0)
        self.assertEqual(m_geom["supplied_image_member_atom_count"], 1)
        self.assertEqual(m_geom["member_residue_count"], 1)
        self.assertEqual(
            m_geom["member_residue_keys"],
            [[sym_sha, [1, "A", 10, "", "ALA"], "-x,y+1/2,-z", [1, 0, 0]]],
        )
        sphere_member = m_geom["member_atoms"][0]
        self.assertEqual(
            sphere_member["coordinate_source"],
            POPULATION_COORDINATE_SOURCE_SUPPLIED_IMAGE,
        )
        self.assertIs(sphere_member["is_symmetry_image"], True)
        self.assertEqual(
            sphere_member["parent_atom_identity_key"],
            [1, "A", 10, "", "ALA", "CA", ""],
        )
        self.assertEqual(
            sphere_member["canonical_image_key"],
            [
                sym_sha,
                [1, "A", 10, "", "ALA", "CA", ""],
                "-x,y+1/2,-z",
                [1, 0, 0],
            ],
        )
        self.assertEqual(sphere_member["distance_a"], 3.0)
        self.assertEqual(
            sphere_member["closest_anchor_atom_key"],
            [1, "A", 301, "", "ZN", "ZN", ""],
        )
        self.assertEqual(
            sphere_member["closest_anchor"]["anchor_coordinate_source"],
            POPULATION_COORDINATE_SOURCE_ASU_PARENT,
        )
        self.assertIsNone(
            sphere_member["closest_anchor"]["anchor_image_identity_key"]
        )

        # 4.0 A metal binding pocket: 3 image members across 2 distinct transforms of ALA A 10
        m_pocket = m_geom["binding_pocket_4a"]
        self.assertEqual(m_pocket["member_atom_count"], 3)
        self.assertEqual(m_pocket["asu_member_atom_count"], 0)
        self.assertEqual(m_pocket["supplied_image_member_atom_count"], 3)
        self.assertEqual(m_pocket["member_residue_count"], 2)
        self.assertEqual(m_pocket["distinct_parent_residue_count"], 1)
        self.assertEqual(
            m_pocket["distinct_parent_residue_keys"],
            [[1, "A", 10, "", "ALA"]],
        )
        self.assertEqual(
            m_pocket["member_residue_keys"],
            [
                [sym_sha, [1, "A", 10, "", "ALA"], "-x,y+1/2,-z", [0, 0, 0]],
                [sym_sha, [1, "A", 10, "", "ALA"], "-x,y+1/2,-z", [1, 0, 0]],
            ],
        )

        # 4.0 A metal B-shell: occ_denom = 1.0 + 1.0 + 0.5 = 2.5, weighted_b_num = 12 + 14 + 10 = 36.0, mean = 14.4
        m_b4 = m_geom["local_b_factor_shell_4a"]
        self.assertEqual(m_b4["shell_status"], B_SHELL_STATUS_POPULATED)
        self.assertEqual(m_b4["member_atom_count"], 3)
        self.assertEqual(m_b4["member_residue_count"], 2)
        self.assertEqual(m_b4["occupancy_denominator"], 2.5)
        self.assertEqual(m_b4["occupancy_weighted_b_numerator"], 36.0)
        self.assertEqual(m_b4["occupancy_weighted_mean_b_iso"], 14.4)

        # 5.0 A metal B-shell: 2 ASU LIG atoms (occ=2.0, b_num=36.0) + 3 image atoms (occ=2.5, b_num=36.0)
        m_b5 = m_geom["local_b_factor_shell_5a"]
        self.assertEqual(m_b5["member_atom_count"], 5)
        self.assertEqual(m_b5["asu_member_atom_count"], 2)
        self.assertEqual(m_b5["supplied_image_member_atom_count"], 3)
        self.assertEqual(m_b5["member_residue_count"], 3)
        self.assertEqual(m_b5["distinct_parent_residue_count"], 2)
        self.assertEqual(m_b5["occupancy_denominator"], 4.5)
        self.assertEqual(m_b5["occupancy_weighted_b_numerator"], 72.0)
        self.assertEqual(m_b5["occupancy_weighted_mean_b_iso"], 16.0)

        # Ligand 4.0 A pocket and 4.0 A B-shell: 1 image member (ALA A 10 N under [0, 0, 0] at sqrt(10) A to O5)
        l_geom = pop_rec["ligand_site_geometries"][0]
        l_pocket = l_geom["binding_pocket_4a"]
        l_b4 = l_geom["local_b_factor_shell_4a"]
        self.assertEqual(l_pocket["member_atom_count"], 1)
        self.assertEqual(l_pocket["asu_member_atom_count"], 0)
        self.assertEqual(l_pocket["supplied_image_member_atom_count"], 1)
        self.assertEqual(
            l_pocket["member_atoms"][0]["closest_anchor_atom_key"],
            [1, "A", 201, "", "LIG", "O5", ""],
        )
        self.assertEqual(l_b4["shell_status"], B_SHELL_STATUS_POPULATED)
        self.assertEqual(l_b4["occupancy_denominator"], 1.0)
        self.assertEqual(l_b4["occupancy_weighted_b_numerator"], 12.0)
        self.assertEqual(l_b4["occupancy_weighted_mean_b_iso"], 12.0)

    def test_positive_sparse_5a_images_coverage_gaps_and_complete_image_residue_in_scope_frame(
        self,
    ) -> None:
        """Sparse 5.0 A supplied images surface explicit whole-residue centroid and 10.0 A frame coverage gaps."""
        # 1. Sparse partial image residue under residue_heavy_centroid_within_cutoff:
        #    Supplying only N of ALA A 10 under "-x,y+1/2,-z" + [0, 0, 0] leaves CA, C, O missing.
        sparse_stack = self._build_hand_computable_population_stack(
            image_requests=[
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "operation_index": 1,
                    "lattice_translation": [0, 0, 0],
                }
            ],
            receptor_residue_distance_mode="residue_heavy_centroid_within_cutoff",
        )
        sparse_pop = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=sparse_stack["pdb_bytes"],
            annotation_document=sparse_stack["ann"],
            selection_document=sparse_stack["sel_doc"],
            target_metadata_document=sparse_stack["meta_doc"],
            symmetry_context_document=sparse_stack["sym_doc"],
            supplied_images_document=sparse_stack["sup_doc"],
        )
        self.assertEqual(
            sparse_pop["local_geometry_status"],
            LOCAL_GEOMETRY_STATUS_COVERAGE_GAP,
        )
        self.assertIs(sparse_pop["all_receptor_frames_usable"], False)
        self.assertIs(
            sparse_pop["in_scope_receptor_frames_count_and_rank_usable"], True
        )
        self.assertIs(
            sparse_pop["receptor_frame_10a_symmetry_coverage_complete"], False
        )
        self.assertIs(
            sparse_pop["whole_residue_centroid_coverage_complete"], False
        )
        gap_types = {g["gap_type"] for g in sparse_pop["coverage_gaps"]}
        self.assertIn(
            COVERAGE_GAP_INCOMPLETE_IMAGE_RESIDUE_HEAVY_CENTROID, gap_types
        )
        self.assertIn(
            COVERAGE_GAP_UNVERIFIED_10A_RECEPTOR_FRAME_SYMMETRY, gap_types
        )
        with self.assertRaisesRegex(
            ValueError,
            "Active-site receptor Kabsch alignment frame is unusable",
        ):
            derive_active_site_supplied_image_population_geometry(
                parent_model_bytes=sparse_stack["pdb_bytes"],
                annotation_document=sparse_stack["ann"],
                selection_document=sparse_stack["sel_doc"],
                target_metadata_document=sparse_stack["meta_doc"],
                symmetry_context_document=sparse_stack["sym_doc"],
                supplied_images_document=sparse_stack["sup_doc"],
                require_usable_frames=True,
            )

        # 2. Sparse partial backbone under any_heavy_atom_within_cutoff:
        #    Supplying only N of ALA A 10 within 10.0 A under any_heavy_atom_within_cutoff
        #    triggers COVERAGE_GAP_INCOMPLETE_IMAGE_RECEPTOR_BACKBONE because CA and C are missing.
        backbone_gap_stack = self._build_hand_computable_population_stack(
            image_requests=[
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "operation_index": 1,
                    "lattice_translation": [0, 0, 0],
                }
            ],
            receptor_residue_distance_mode="any_heavy_atom_within_cutoff",
        )
        backbone_gap_pop = (
            derive_active_site_supplied_image_population_geometry(
                parent_model_bytes=backbone_gap_stack["pdb_bytes"],
                annotation_document=backbone_gap_stack["ann"],
                selection_document=backbone_gap_stack["sel_doc"],
                target_metadata_document=backbone_gap_stack["meta_doc"],
                symmetry_context_document=backbone_gap_stack["sym_doc"],
                supplied_images_document=backbone_gap_stack["sup_doc"],
            )
        )
        bb_gap_types = {
            g["gap_type"] for g in backbone_gap_pop["coverage_gaps"]
        }
        self.assertIn(
            COVERAGE_GAP_INCOMPLETE_IMAGE_RECEPTOR_BACKBONE, bb_gap_types
        )

        # 3. Complete 4-atom supplied image residue (N, CA, C, O under "-x,y+1/2,-z" + [0, 0, 0]):
        #    Whole-residue centroid of the image is (-1.5, 10.75, -4.0), distance to LIG centroid (0, 10, 0)
        #    is sqrt(2.25 + 0.5625 + 16.0) = sqrt(18.8125) <= 10.0 A.
        #    All 3 image backbone atoms (N, CA, C) join the 3 ASU backbone atoms -> 6 frame atoms, rank 3!
        #    Yet 10.0 A symmetry coverage and u11_symmetry_expansion_complete remain False.
        full_res_stack = self._build_hand_computable_population_stack(
            image_requests=[
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        aname,
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "operation_index": 1,
                    "lattice_translation": [0, 0, 0],
                }
                for aname in ("N", "CA", "C", "O")
            ],
            receptor_residue_distance_mode="residue_heavy_centroid_within_cutoff",
        )
        full_res_pop = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=full_res_stack["pdb_bytes"],
            annotation_document=full_res_stack["ann"],
            selection_document=full_res_stack["sel_doc"],
            target_metadata_document=full_res_stack["meta_doc"],
            symmetry_context_document=full_res_stack["sym_doc"],
            supplied_images_document=full_res_stack["sup_doc"],
        )
        self.assertIs(
            full_res_pop["whole_residue_centroid_coverage_complete"], True
        )
        frame_full = full_res_pop["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(frame_full["selected_receptor_residue_count"], 2)
        self.assertEqual(frame_full["frame_atom_count"], 6)
        self.assertEqual(frame_full["coordinate_matrix_rank"], 3)
        self.assertIs(
            frame_full["in_scope_frame_count_and_rank_usable"], True
        )
        self.assertIs(
            frame_full["receptor_frame_10a_symmetry_coverage_complete"], False
        )
        self.assertIs(frame_full["frame_usable"], False)
        self.assertIs(full_res_pop["all_receptor_frames_usable"], False)
        self.assertIs(full_res_pop["u11_symmetry_expansion_complete"], False)
        self.assertIs(full_res_pop["prefreeze_ready"], False)
        self.assertIsNone(full_res_pop["selected_identifier"])

    def test_positive_result_free_registry_assembly_and_seven_status_dimensions(
        self,
    ) -> None:
        """Result-free registry retains all source/contract pins and separately reports all 7 status dimensions."""
        stack = self._build_hand_computable_population_stack(
            image_requests=[
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "operation_index": 1,
                    "lattice_translation": [0, 0, 0],
                },
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "CA",
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "operation_index": 1,
                    "lattice_translation": [1, 0, 0],
                },
            ]
        )
        pop_rec = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
            supplied_images_document=stack["sup_doc"],
        )
        reg = derive_active_site_result_free_registry(
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
            supplied_images_document=stack["sup_doc"],
            inventory_record=stack["inv"],
            classification_record=stack["cls"],
            selection_contract_record=stack["sel_rec"],
            target_metadata_contract_record=stack["meta_rec"],
            symmetry_context_record=stack["sym_rec"],
            supplied_images_record=stack["sup_rec"],
            population_geometry_record=pop_rec,
        )
        reg_via_builder = build_active_site_result_free_registry(
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
            supplied_images_document=stack["sup_doc"],
        )
        reg_via_validator = validate_active_site_result_free_registry_contract(
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
            supplied_images_document=stack["sup_doc"],
        )
        self.assertEqual(reg, reg_via_builder)
        self.assertEqual(reg, reg_via_validator)

        verified_reg = verify_active_site_result_free_registry_record(
            reg,
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
            supplied_images_document=stack["sup_doc"],
            population_geometry_record=pop_rec,
        )
        self.assertEqual(verified_reg, reg)

        self.assertEqual(
            reg["schema"], ACTIVE_SITE_RESULT_FREE_REGISTRY_RECEIPT_SCHEMA
        )
        self.assertEqual(
            reg["registry_status"], REGISTRY_STATUS_RESULT_FREE_RECORDED
        )
        pins = reg["source_and_contract_pins"]
        self.assertEqual(
            pins["parent_model_sha256"], stack["inv"]["parent_model_sha256"]
        )
        self.assertEqual(
            pins["inventory_sha256"], stack["inv"]["inventory_sha256"]
        )
        self.assertEqual(
            pins["annotation_document_sha256"],
            stack["cls"]["annotation_document_sha256"],
        )
        self.assertEqual(
            pins["classification_contract_sha256"],
            stack["cls"]["classification_contract_sha256"],
        )
        self.assertEqual(
            pins["selection_document_sha256"],
            stack["sel_rec"]["selection_document_sha256"],
        )
        self.assertEqual(
            pins["selection_contract_sha256"],
            stack["sel_rec"]["selection_contract_sha256"],
        )
        self.assertEqual(
            pins["target_metadata_sha256"],
            stack["meta_rec"]["target_metadata_sha256"],
        )
        self.assertEqual(
            pins["target_metadata_contract_sha256"],
            stack["meta_rec"]["target_metadata_contract_sha256"],
        )
        self.assertEqual(
            pins["symmetry_context_sha256"],
            stack["sym_rec"]["symmetry_context_sha256"],
        )
        self.assertEqual(
            pins["symmetry_context_contract_sha256"],
            stack["sym_rec"]["symmetry_context_contract_sha256"],
        )
        self.assertEqual(
            pins["supplied_images_document_sha256"],
            stack["sup_rec"]["supplied_images_document_sha256"],
        )
        self.assertEqual(
            pins["supplied_images_contract_sha256"],
            stack["sup_rec"]["supplied_images_contract_sha256"],
        )
        self.assertEqual(
            pins["local_geometry_contract_sha256"],
            pop_rec["local_geometry_contract_sha256"],
        )

        reports = reg["component_status_reports"]
        self.assertEqual(
            set(reports.keys()),
            {
                "parent_inventory_completeness",
                "selection_resolution",
                "metadata_provenance",
                "image_transform_validity",
                "expansion_completeness",
                "local_geometry_status",
                "frame_usability",
            },
        )
        self.assertEqual(
            reports["parent_inventory_completeness"][
                "inventory_completeness_status"
            ],
            INVENTORY_COMPLETENESS_VERIFIED_PDB,
        )
        self.assertIs(
            reports["parent_inventory_completeness"]["parent_bytes_verified"],
            True,
        )
        self.assertIs(
            reports["parent_inventory_completeness"][
                "appended_to_parent_inventory"
            ],
            False,
        )
        self.assertEqual(
            reports["selection_resolution"]["selection_status"],
            SELECTION_STATUS_RESOLVED,
        )
        self.assertIs(
            reports["selection_resolution"]["all_conventions_resolved"], True
        )
        self.assertEqual(
            reports["metadata_provenance"][
                "metadata_archive_verification_status"
            ],
            METADATA_ARCHIVE_VERIFICATION_STATUS_UNASSESSED,
        )
        self.assertIs(
            reports["metadata_provenance"]["archive_truth_verified"], False
        )
        self.assertEqual(
            reports["image_transform_validity"][
                "supplied_image_transform_status"
            ],
            SUPPLIED_SYMMETRY_IMAGES_STATUS_VALIDATED,
        )
        self.assertIs(
            reports["image_transform_validity"][
                "supplied_image_transforms_verified"
            ],
            True,
        )
        self.assertEqual(
            reports["expansion_completeness"]["expansion_completeness_status"],
            SUPPLIED_IMAGES_EXPANSION_COMPLETENESS_STATUS_UNASSESSED,
        )
        self.assertIs(
            reports["expansion_completeness"][
                "u11_symmetry_expansion_complete"
            ],
            False,
        )
        self.assertEqual(
            reports["local_geometry_status"]["local_geometry_status"],
            LOCAL_GEOMETRY_STATUS_COVERAGE_GAP,
        )
        self.assertIs(
            reports["frame_usability"]["all_receptor_frames_usable"], False
        )

        # Also verify ASU-only registry path retains false readiness flags and null provider.
        asu_stack = self._build_hand_computable_population_stack(
            image_requests=[],
            symmetry_mate_inclusion_policy="asu_only",
        )
        asu_geom = derive_active_site_local_geometry(
            parent_model_bytes=asu_stack["pdb_bytes"],
            annotation_document=asu_stack["ann"],
            selection_document=asu_stack["sel_doc"],
        )
        self.assertEqual(asu_geom["selected_ligand_count"], 1)
        self.assertNotIn("selected_ligand_site_count", asu_geom)
        asu_reg = derive_active_site_result_free_registry(
            parent_model_bytes=asu_stack["pdb_bytes"],
            annotation_document=asu_stack["ann"],
            selection_document=asu_stack["sel_doc"],
            target_metadata_document=asu_stack["meta_doc"],
            symmetry_context_document=asu_stack["sym_doc"],
            symmetry_context_record=asu_stack["sym_rec"],
            local_geometry_record=asu_geom,
        )
        verified_asu_reg = verify_active_site_result_free_registry_record(
            asu_reg,
            parent_model_bytes=asu_stack["pdb_bytes"],
            annotation_document=asu_stack["ann"],
            selection_document=asu_stack["sel_doc"],
            target_metadata_document=asu_stack["meta_doc"],
            symmetry_context_document=asu_stack["sym_doc"],
            symmetry_context_record=asu_stack["sym_rec"],
            local_geometry_record=asu_geom,
        )
        self.assertEqual(verified_asu_reg, asu_reg)
        self.assertEqual(
            asu_reg["local_geometry_status"], LOCAL_GEOMETRY_STATUS_DERIVED
        )
        self.assertIs(asu_reg["all_receptor_frames_usable"], True)
        self.assertEqual(asu_reg["selected_ligand_site_count"], 1)
        self.assertEqual(
            asu_reg["component_status_reports"]["local_geometry_status"][
                "selected_ligand_site_count"
            ],
            1,
        )
        for rec in (pop_rec, reg, asu_reg):
            self.assertEqual(rec["registration_status"], REGISTRATION_STATUS)
            self.assertIs(rec["held_out_enrolled"], False)
            self.assertIs(rec["frozen_result_free"], False)
            self.assertIs(rec["execution_authorized"], False)
            self.assertIs(rec["outcomes_included"], False)
            self.assertIsNone(rec["selected_identifier"])
            self.assertIs(rec["prefreeze_ready"], False)
            self.assertIs(rec["u11_symmetry_expansion_complete"], False)

    def test_task2569_asu_registry_producer_count_model2_multimodel_and_expected_pins(
        self,
    ) -> None:
        """Task 2569: ASU producer count contract (1521), MODEL 2 & multi-model handling (1523), and expected pins (1524)."""
        # 1. Single MODEL 2 ASU registry without optional symmetry context retains model_num == 2
        #    and consumes actual ASU geometry selected_ligand_count without any adapter.
        target_id_m2 = "SYNTH_2569_MODEL2"
        dataset_id_m2 = "SYNTH_DS_2569_MODEL2"
        mtz_sha_m2 = "e" * 64
        lines_m2 = [
            "CRYST1    8.000   16.000   32.000  90.00  90.00  90.00 P 1 21 1      2",
            "MODEL        2",
            _pdb_line(
                record_type="ATOM",
                serial=1,
                atom_name="N",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=1.000,
                y=2.000,
                z=4.000,
                occupancy=1.00,
                b_iso=12.00,
                element="N",
            ),
            _pdb_line(
                record_type="ATOM",
                serial=2,
                atom_name="CA",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=2.000,
                y=2.000,
                z=4.000,
                occupancy=1.00,
                b_iso=14.00,
                element="C",
            ),
            _pdb_line(
                record_type="ATOM",
                serial=3,
                atom_name="C",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=1.000,
                y=3.000,
                z=4.000,
                occupancy=1.00,
                b_iso=16.00,
                element="C",
            ),
            _pdb_line(
                record_type="ATOM",
                serial=4,
                atom_name="O",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=2.000,
                y=4.000,
                z=4.000,
                occupancy=0.50,
                b_iso=20.00,
                element="O",
            ),
            "TER       5      ALA A  10",
            _pdb_line(
                record_type="HETATM",
                serial=6,
                atom_name="C1",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=-1.000,
                y=10.000,
                z=0.000,
                occupancy=1.00,
                b_iso=18.00,
                element="C",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=7,
                atom_name="C2",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=1.000,
                y=10.000,
                z=0.000,
                occupancy=1.00,
                b_iso=18.00,
                element="C",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=8,
                atom_name="C3",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=0.000,
                y=9.000,
                z=0.000,
                occupancy=1.00,
                b_iso=18.00,
                element="C",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=9,
                atom_name="N4",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=0.000,
                y=11.000,
                z=0.000,
                occupancy=1.00,
                b_iso=18.00,
                element="N",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=10,
                atom_name="O5",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=0.000,
                y=10.000,
                z=-1.000,
                occupancy=1.00,
                b_iso=18.00,
                element="O",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=11,
                atom_name="S6",
                resname="LIG",
                chain_id="A",
                resseq=201,
                x=0.000,
                y=10.000,
                z=1.000,
                occupancy=1.00,
                b_iso=18.00,
                element="S",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=12,
                atom_name="ZN",
                resname="ZN",
                chain_id="A",
                resseq=301,
                x=3.000,
                y=10.000,
                z=-4.000,
                occupancy=1.00,
                b_iso=22.00,
                element="ZN",
            ),
            "ENDMDL",
            "END",
        ]
        pdb_m2 = ("\n".join(lines_m2) + "\n").encode("ascii")
        inv_m2 = derive_parent_atom_inventory_from_pdb_bytes(pdb_m2)
        self.assertEqual(inv_m2["model_numbers"], [2])

        ann_m2: dict[str, Any] = {
            "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": target_id_m2,
            "parent_model_sha256": inv_m2["parent_model_sha256"],
            "inventory_sha256": inv_m2["inventory_sha256"],
            "review_citation": "MODEL 2 ASU registry fixture.",
            "synthetic_example_only": True,
            "polymer_attestation_citation": "Chain A ALA 10 in MODEL 2.",
            "attested_polymer_residue_keys": [[2, "A", 10, "", "ALA"]],
            "residue_annotations": [
                {
                    "residue_key": [2, "A", 201, "", "LIG"],
                    "classification": "standalone_ligand",
                    "declared_unique_heavy_atom_count": 6,
                    "expected_included": True,
                },
                {
                    "residue_key": [2, "A", 301, "", "ZN"],
                    "classification": "metal_site",
                    "declared_unique_heavy_atom_count": 1,
                    "atom_identity_keys": [[2, "A", 301, "", "ZN", "ZN", ""]],
                },
            ],
        }
        cls_m2 = classify_parent_atom_inventory(
            inv_m2,
            ann_m2,
            parent_model_bytes=pdb_m2,
            require_parent_bytes_verified=True,
        )
        conv_asu = _build_resolved_conventions()
        conv_asu["symmetry_mate_inclusion_policy"] = "asu_only"
        sel_m2: dict[str, Any] = {
            "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
            "contract_version": "1.0.0",
            "target_id": target_id_m2,
            "parent_model_sha256": inv_m2["parent_model_sha256"],
            "inventory_sha256": inv_m2["inventory_sha256"],
            "annotation_document_sha256": cls_m2["annotation_document_sha256"],
            "classification_contract_sha256": cls_m2[
                "classification_contract_sha256"
            ],
            "parent_dataset_id": dataset_id_m2,
            "parent_mtz_sha256": mtz_sha_m2,
            "synthetic_example_convention_only": True,
            "user_selected_for_future_trials": False,
            "u11_fixed_parameters": copy.deepcopy(
                U11_FIXED_SELECTION_PARAMETERS
            ),
            "conventions": conv_asu,
            "flexible_terminal_tail_residues": [],
            "selected_ligand_residue_keys": [[2, "A", 201, "", "LIG"]],
            "selected_metal_atom_keys": [[2, "A", 301, "", "ZN", "ZN", ""]],
        }
        meta_m2 = _build_positive_target_metadata_doc(
            inv_m2,
            target_id=target_id_m2,
            parent_dataset_id=dataset_id_m2,
            parent_mtz_sha256=mtz_sha_m2,
            d_min=1.75,
        )
        geom_m2 = derive_active_site_local_geometry(
            parent_model_bytes=pdb_m2,
            annotation_document=ann_m2,
            selection_document=sel_m2,
        )
        geom_m2_sha_before = geom_m2["local_geometry_contract_sha256"]
        self.assertEqual(geom_m2["selected_ligand_count"], 1)
        self.assertNotIn("selected_ligand_site_count", geom_m2)

        reg_m2 = derive_active_site_result_free_registry(
            parent_model_bytes=pdb_m2,
            annotation_document=ann_m2,
            selection_document=sel_m2,
            target_metadata_document=meta_m2,
            local_geometry_record=geom_m2,
        )
        self.assertEqual(
            geom_m2["local_geometry_contract_sha256"], geom_m2_sha_before
        )
        self.assertEqual(reg_m2["model_num"], 2)
        self.assertEqual(reg_m2["selected_ligand_site_count"], 1)
        self.assertEqual(
            reg_m2["component_status_reports"]["local_geometry_status"][
                "selected_ligand_site_count"
            ],
            1,
        )
        self.assertIsNone(reg_m2["symmetry_context_sha256"])
        self.assertIsNone(reg_m2["symmetry_context_contract_sha256"])
        self.assertIsNone(reg_m2["supplied_images_document_sha256"])
        self.assertIsNone(reg_m2["supplied_images_contract_sha256"])
        self.assertIs(reg_m2["prefreeze_ready"], False)
        self.assertIs(reg_m2["u11_symmetry_expansion_complete"], False)
        self.assertIsNone(reg_m2["selected_identifier"])

        verified_reg_m2 = verify_active_site_result_free_registry_record(
            reg_m2,
            parent_model_bytes=pdb_m2,
            annotation_document=ann_m2,
            selection_document=sel_m2,
            target_metadata_document=meta_m2,
            local_geometry_record=geom_m2,
        )
        self.assertEqual(verified_reg_m2, reg_m2)

        # 2. Multi-model PDB (MODEL 1 + MODEL 2):
        #    Existing ASU geometry behavior is preserved, while registry rejects multi-model ambiguity
        #    rather than silently picking model 1 or dropping model 2.
        lines_multi = [
            "CRYST1    8.000   16.000   32.000  90.00  90.00  90.00 P 1 21 1      2",
            "MODEL        1",
            _pdb_line(
                record_type="ATOM",
                serial=1,
                atom_name="N",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=1.000,
                y=2.000,
                z=4.000,
                occupancy=1.00,
                b_iso=12.00,
                element="N",
            ),
            "ENDMDL",
            *lines_m2[1:],
        ]
        pdb_multi = ("\n".join(lines_multi) + "\n").encode("ascii")
        inv_multi = derive_parent_atom_inventory_from_pdb_bytes(pdb_multi)
        self.assertEqual(inv_multi["model_numbers"], [1, 2])
        ann_multi = copy.deepcopy(ann_m2)
        ann_multi["parent_model_sha256"] = inv_multi["parent_model_sha256"]
        ann_multi["inventory_sha256"] = inv_multi["inventory_sha256"]
        ann_multi["attested_polymer_residue_keys"] = [
            [1, "A", 10, "", "ALA"],
            [2, "A", 10, "", "ALA"],
        ]
        cls_multi = classify_parent_atom_inventory(
            inv_multi,
            ann_multi,
            parent_model_bytes=pdb_multi,
            require_parent_bytes_verified=True,
        )
        sel_multi = copy.deepcopy(sel_m2)
        sel_multi["parent_model_sha256"] = inv_multi["parent_model_sha256"]
        sel_multi["inventory_sha256"] = inv_multi["inventory_sha256"]
        sel_multi["annotation_document_sha256"] = cls_multi[
            "annotation_document_sha256"
        ]
        sel_multi["classification_contract_sha256"] = cls_multi[
            "classification_contract_sha256"
        ]
        meta_multi = _build_positive_target_metadata_doc(
            inv_multi,
            target_id=target_id_m2,
            parent_dataset_id=dataset_id_m2,
            parent_mtz_sha256=mtz_sha_m2,
            d_min=1.75,
        )
        geom_multi = derive_active_site_local_geometry(
            parent_model_bytes=pdb_multi,
            annotation_document=ann_multi,
            selection_document=sel_multi,
        )
        self.assertEqual(geom_multi["selected_ligand_count"], 1)
        for reg_fn in (
            derive_active_site_result_free_registry,
            build_active_site_result_free_registry,
            validate_active_site_result_free_registry_contract,
        ):
            with self.assertRaisesRegex(
                ValueError,
                r"requires a single-model parent PDB inventory.*model_numbers=\[1, 2\]",
            ):
                reg_fn(
                    parent_model_bytes=pdb_multi,
                    annotation_document=ann_multi,
                    selection_document=sel_multi,
                    target_metadata_document=meta_multi,
                )

        # 3. Absent-source expected pins (all 4 pins, both valid 64-hex and malformed values)
        #    rejected across derive, build, validate, and verify.
        for pin_kwarg in (
            "expected_symmetry_context_sha256",
            "expected_symmetry_context_contract_sha256",
            "expected_supplied_images_document_sha256",
            "expected_supplied_images_contract_sha256",
        ):
            for bad_pin_val in ("a" * 64, "not-a-valid-sha256", ""):
                for reg_fn in (
                    derive_active_site_result_free_registry,
                    build_active_site_result_free_registry,
                    validate_active_site_result_free_registry_contract,
                ):
                    with self.assertRaisesRegex(ValueError, pin_kwarg):
                        reg_fn(
                            parent_model_bytes=pdb_m2,
                            annotation_document=ann_m2,
                            selection_document=sel_m2,
                            target_metadata_document=meta_m2,
                            **{pin_kwarg: bad_pin_val},
                        )
                with self.assertRaisesRegex(ValueError, pin_kwarg):
                    verify_active_site_result_free_registry_record(
                        reg_m2,
                        parent_model_bytes=pdb_m2,
                        annotation_document=ann_m2,
                        selection_document=sel_m2,
                        target_metadata_document=meta_m2,
                        **{pin_kwarg: bad_pin_val},
                    )

        # 4. With sources present (ASU + symmetry context, and expanded + supplied images),
        #    matching expected pins succeed and mismatched/malformed pins fail.
        asu_ctx_stack = self._build_hand_computable_population_stack(
            image_requests=[],
            symmetry_mate_inclusion_policy="asu_only",
        )
        asu_ctx_reg = derive_active_site_result_free_registry(
            parent_model_bytes=asu_ctx_stack["pdb_bytes"],
            annotation_document=asu_ctx_stack["ann"],
            selection_document=asu_ctx_stack["sel_doc"],
            target_metadata_document=asu_ctx_stack["meta_doc"],
            symmetry_context_document=asu_ctx_stack["sym_doc"],
            expected_symmetry_context_sha256=asu_ctx_stack["sym_rec"][
                "symmetry_context_sha256"
            ],
            expected_symmetry_context_contract_sha256=asu_ctx_stack["sym_rec"][
                "symmetry_context_contract_sha256"
            ],
        )
        verify_active_site_result_free_registry_record(
            asu_ctx_reg,
            parent_model_bytes=asu_ctx_stack["pdb_bytes"],
            annotation_document=asu_ctx_stack["ann"],
            selection_document=asu_ctx_stack["sel_doc"],
            target_metadata_document=asu_ctx_stack["meta_doc"],
            symmetry_context_document=asu_ctx_stack["sym_doc"],
            expected_symmetry_context_sha256=asu_ctx_stack["sym_rec"][
                "symmetry_context_sha256"
            ],
            expected_symmetry_context_contract_sha256=asu_ctx_stack["sym_rec"][
                "symmetry_context_contract_sha256"
            ],
        )
        for asu_ctx_pin in (
            "expected_symmetry_context_sha256",
            "expected_symmetry_context_contract_sha256",
        ):
            for asu_fn in (
                derive_active_site_result_free_registry,
                build_active_site_result_free_registry,
                validate_active_site_result_free_registry_contract,
            ):
                with self.assertRaisesRegex(
                    ValueError, f"{asu_ctx_pin} mismatch"
                ):
                    asu_fn(
                        parent_model_bytes=asu_ctx_stack["pdb_bytes"],
                        annotation_document=asu_ctx_stack["ann"],
                        selection_document=asu_ctx_stack["sel_doc"],
                        target_metadata_document=asu_ctx_stack["meta_doc"],
                        symmetry_context_document=asu_ctx_stack["sym_doc"],
                        **{asu_ctx_pin: "d" * 64},
                    )
            with self.assertRaisesRegex(
                ValueError, f"{asu_ctx_pin} mismatch"
            ):
                verify_active_site_result_free_registry_record(
                    asu_ctx_reg,
                    parent_model_bytes=asu_ctx_stack["pdb_bytes"],
                    annotation_document=asu_ctx_stack["ann"],
                    selection_document=asu_ctx_stack["sel_doc"],
                    target_metadata_document=asu_ctx_stack["meta_doc"],
                    symmetry_context_document=asu_ctx_stack["sym_doc"],
                    **{asu_ctx_pin: "d" * 64},
                )
        for absent_img_pin in (
            "expected_supplied_images_document_sha256",
            "expected_supplied_images_contract_sha256",
        ):
            for bad_val in ("b" * 64, "malformed-sha"):
                with self.assertRaisesRegex(ValueError, absent_img_pin):
                    derive_active_site_result_free_registry(
                        parent_model_bytes=asu_ctx_stack["pdb_bytes"],
                        annotation_document=asu_ctx_stack["ann"],
                        selection_document=asu_ctx_stack["sel_doc"],
                        target_metadata_document=asu_ctx_stack["meta_doc"],
                        symmetry_context_document=asu_ctx_stack["sym_doc"],
                        **{absent_img_pin: bad_val},
                    )
                with self.assertRaisesRegex(ValueError, absent_img_pin):
                    verify_active_site_result_free_registry_record(
                        asu_ctx_reg,
                        parent_model_bytes=asu_ctx_stack["pdb_bytes"],
                        annotation_document=asu_ctx_stack["ann"],
                        selection_document=asu_ctx_stack["sel_doc"],
                        target_metadata_document=asu_ctx_stack["meta_doc"],
                        symmetry_context_document=asu_ctx_stack["sym_doc"],
                        **{absent_img_pin: bad_val},
                    )

        exp_stack = self._build_hand_computable_population_stack(
            image_requests=[
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "CA",
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "operation_index": 1,
                    "lattice_translation": [1, 0, 0],
                }
            ]
        )
        exp_reg = derive_active_site_result_free_registry(
            parent_model_bytes=exp_stack["pdb_bytes"],
            annotation_document=exp_stack["ann"],
            selection_document=exp_stack["sel_doc"],
            target_metadata_document=exp_stack["meta_doc"],
            symmetry_context_document=exp_stack["sym_doc"],
            supplied_images_document=exp_stack["sup_doc"],
            expected_symmetry_context_sha256=exp_stack["sym_rec"][
                "symmetry_context_sha256"
            ],
            expected_symmetry_context_contract_sha256=exp_stack["sym_rec"][
                "symmetry_context_contract_sha256"
            ],
            expected_supplied_images_document_sha256=exp_stack["sup_rec"][
                "supplied_images_document_sha256"
            ],
            expected_supplied_images_contract_sha256=exp_stack["sup_rec"][
                "supplied_images_contract_sha256"
            ],
        )
        verify_active_site_result_free_registry_record(
            exp_reg,
            parent_model_bytes=exp_stack["pdb_bytes"],
            annotation_document=exp_stack["ann"],
            selection_document=exp_stack["sel_doc"],
            target_metadata_document=exp_stack["meta_doc"],
            symmetry_context_document=exp_stack["sym_doc"],
            supplied_images_document=exp_stack["sup_doc"],
            expected_symmetry_context_sha256=exp_stack["sym_rec"][
                "symmetry_context_sha256"
            ],
            expected_symmetry_context_contract_sha256=exp_stack["sym_rec"][
                "symmetry_context_contract_sha256"
            ],
            expected_supplied_images_document_sha256=exp_stack["sup_rec"][
                "supplied_images_document_sha256"
            ],
            expected_supplied_images_contract_sha256=exp_stack["sup_rec"][
                "supplied_images_contract_sha256"
            ],
        )
        for sourced_pin in (
            "expected_symmetry_context_sha256",
            "expected_symmetry_context_contract_sha256",
            "expected_supplied_images_document_sha256",
            "expected_supplied_images_contract_sha256",
        ):
            for bad_sourced_val in ("f" * 64, "invalid-sha"):
                with self.assertRaisesRegex(ValueError, sourced_pin):
                    derive_active_site_result_free_registry(
                        parent_model_bytes=exp_stack["pdb_bytes"],
                        annotation_document=exp_stack["ann"],
                        selection_document=exp_stack["sel_doc"],
                        target_metadata_document=exp_stack["meta_doc"],
                        symmetry_context_document=exp_stack["sym_doc"],
                        supplied_images_document=exp_stack["sup_doc"],
                        **{sourced_pin: bad_sourced_val},
                    )
                with self.assertRaisesRegex(ValueError, sourced_pin):
                    verify_active_site_result_free_registry_record(
                        exp_reg,
                        parent_model_bytes=exp_stack["pdb_bytes"],
                        annotation_document=exp_stack["ann"],
                        selection_document=exp_stack["sel_doc"],
                        target_metadata_document=exp_stack["meta_doc"],
                        symmetry_context_document=exp_stack["sym_doc"],
                        supplied_images_document=exp_stack["sup_doc"],
                        **{sourced_pin: bad_sourced_val},
                    )

    def test_negative_source_control_joins_identity_collision_and_rehashed_tamper_replay(
        self,
    ) -> None:
        """Altered geometry, coverage, reasons, pins, members, identity collisions, and ASU-to-expanded relabeling fail closed."""
        stack = self._build_hand_computable_population_stack(
            image_requests=[
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "CA",
                        "",
                    ],
                    "symmetry_operation": "-x,y+1/2,-z",
                    "operation_index": 1,
                    "lattice_translation": [1, 0, 0],
                }
            ]
        )
        pop_rec = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
            supplied_images_document=stack["sup_doc"],
        )
        reg_rec = derive_active_site_result_free_registry(
            parent_model_bytes=stack["pdb_bytes"],
            annotation_document=stack["ann"],
            selection_document=stack["sel_doc"],
            target_metadata_document=stack["meta_doc"],
            symmetry_context_document=stack["sym_doc"],
            supplied_images_document=stack["sup_doc"],
        )

        # 1. Identity-transform ("x,y,z", [0, 0, 0]) in supplied_images_document collides with base ASU atom.
        id_collision_stack = self._build_hand_computable_population_stack(
            image_requests=[
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "ALA",
                        "N",
                        "",
                    ],
                    "symmetry_operation": "x,y,z",
                    "operation_index": 0,
                    "lattice_translation": [0, 0, 0],
                }
            ]
        )
        with self.assertRaisesRegex(
            ValueError, "uses the ASU identity transform"
        ):
            derive_active_site_supplied_image_population_geometry(
                parent_model_bytes=id_collision_stack["pdb_bytes"],
                annotation_document=id_collision_stack["ann"],
                selection_document=id_collision_stack["sel_doc"],
                target_metadata_document=id_collision_stack["meta_doc"],
                symmetry_context_document=id_collision_stack["sym_doc"],
                supplied_images_document=id_collision_stack["sup_doc"],
            )

        # 2. Selection document missing or mismatching metadata dataset_id / mtz_sha256 is rejected via expected pins.
        sel_missing_ds = copy.deepcopy(stack["sel_doc"])
        del sel_missing_ds["parent_dataset_id"]
        with self.assertRaisesRegex(ValueError, "parent_dataset_id"):
            derive_active_site_supplied_image_population_geometry(
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=sel_missing_ds,
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
            )
        sel_missing_mtz = copy.deepcopy(stack["sel_doc"])
        del sel_missing_mtz["parent_mtz_sha256"]
        with self.assertRaisesRegex(ValueError, "parent_mtz_sha256"):
            derive_active_site_result_free_registry(
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=sel_missing_mtz,
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
            )

        # 3. Rehashed ASU-to-expanded relabeling attack:
        #    Take an ASU-only local geometry receipt, relabel its schema, coordinate scope,
        #    conventions, and SHA pins to claim supplied-image population geometry, and rehash it.
        asu_stack = self._build_hand_computable_population_stack(
            image_requests=[],
            symmetry_mate_inclusion_policy="asu_only",
        )
        asu_geom = derive_active_site_local_geometry(
            parent_model_bytes=asu_stack["pdb_bytes"],
            annotation_document=asu_stack["ann"],
            selection_document=asu_stack["sel_doc"],
        )
        relabeled_asu = copy.deepcopy(asu_geom)
        relabeled_asu["schema"] = (
            ACTIVE_SITE_SUPPLIED_IMAGE_POPULATION_GEOMETRY_RECEIPT_SCHEMA
        )
        relabeled_asu["membership_coordinate_scope"] = (
            LOCAL_GEOMETRY_COORDINATE_SCOPE_ASU_PLUS_SUPPLIED_IMAGES
        )
        relabeled_asu["supplied_symmetry_images_evaluated"] = True
        relabeled_asu["all_receptor_frames_usable"] = False
        relabeled_asu["receptor_frame_10a_symmetry_coverage_complete"] = False
        relabeled_asu["ligand_site_geometries"][0]["receptor_kabsch_frame_10a"][
            "frame_usable"
        ] = False
        relabeled_asu["selection_document_sha256"] = stack["sel_rec"][
            "selection_document_sha256"
        ]
        relabeled_asu["selection_contract_sha256"] = stack["sel_rec"][
            "selection_contract_sha256"
        ]
        without_relabeled_sha = {
            k: v
            for k, v in relabeled_asu.items()
            if k != "local_geometry_contract_sha256"
        }
        relabeled_asu["local_geometry_contract_sha256"] = canonical_json_sha256(
            stamp_result_free_receipt(without_relabeled_sha)
        )
        with self.assertRaisesRegex(
            ValueError,
            "disagrees with recomputed supplied-image population geometry",
        ):
            verify_active_site_supplied_image_population_geometry_record(
                relabeled_asu,
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
            )
        with self.assertRaisesRegex(
            ValueError,
            "disagrees with recomputed supplied-image population geometry|ASU-to-expanded relabeling",
        ):
            derive_active_site_result_free_registry(
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
                population_geometry_record=relabeled_asu,
            )

        def _rehash_pop(mutated: dict[str, Any]) -> dict[str, Any]:
            rehashed = copy.deepcopy(mutated)
            without_sha = {
                k: v
                for k, v in rehashed.items()
                if k != "local_geometry_contract_sha256"
            }
            rehashed["local_geometry_contract_sha256"] = canonical_json_sha256(
                stamp_result_free_receipt(without_sha)
            )
            return rehashed

        def _rehash_reg(mutated: dict[str, Any]) -> dict[str, Any]:
            rehashed = copy.deepcopy(mutated)
            without_sha = {
                k: v
                for k, v in rehashed.items()
                if k != "registry_contract_sha256"
            }
            rehashed["registry_contract_sha256"] = canonical_json_sha256(
                stamp_result_free_receipt(without_sha)
            )
            return rehashed

        # 4. Rehashed tampering on geometry distance, B-shell denominator, coverage gaps, exclusion reasons,
        #    source pins, and members in both population_geometry_record and registry_record.
        pop_dist_tamper = copy.deepcopy(pop_rec)
        pop_dist_tamper["modeled_metal_site_geometries"][0]["member_atoms"][0][
            "distance_a"
        ] = 2.5
        with self.assertRaisesRegex(
            ValueError,
            "Supplied population_geometry_record disagrees with recomputed",
        ):
            verify_active_site_supplied_image_population_geometry_record(
                _rehash_pop(pop_dist_tamper),
                parent_model_bytes=stack["pdb_bytes"],
                annotation_document=stack["ann"],
                selection_document=stack["sel_doc"],
                target_metadata_document=stack["meta_doc"],
                symmetry_context_document=stack["sym_doc"],
                supplied_images_document=stack["sup_doc"],
            )

        reg_denom_tamper = copy.deepcopy(reg_rec)
        reg_denom_tamper["modeled_metal_site_geometries"][0][
            "local_b_factor_shell_4a"
        ]["occupancy_denominator"] = 9.0
        reg_var_reason_tamper = copy.deepcopy(reg_rec)
        reg_var_reason_tamper["modeled_metal_site_geometries"][0][
            "excluded_atoms"
        ][0]["exclusion_reason"] = "excluded_water_by_solvent_and_other_hetatm_policy"
        reg_gap_tamper = copy.deepcopy(reg_rec)
        reg_gap_tamper["coverage_gaps"] = []
        reg_gap_tamper["coverage_gap_count"] = 0
        reg_pin_tamper = copy.deepcopy(reg_rec)
        reg_pin_tamper["supplied_images_contract_sha256"] = "d" * 64
        reg_member_tamper = copy.deepcopy(reg_rec)
        reg_member_tamper["modeled_metal_site_geometries"][0][
            "member_atoms"
        ] = []
        reg_member_tamper["modeled_metal_site_geometries"][0][
            "member_atom_count"
        ] = 0

        for tampered_reg in (
            reg_denom_tamper,
            reg_var_reason_tamper,
            reg_gap_tamper,
            reg_pin_tamper,
            reg_member_tamper,
        ):
            with self.assertRaisesRegex(
                ValueError,
                "Supplied registry_record disagrees with recomputed",
            ):
                verify_active_site_result_free_registry_record(
                    _rehash_reg(tampered_reg),
                    parent_model_bytes=stack["pdb_bytes"],
                    annotation_document=stack["ann"],
                    selection_document=stack["sel_doc"],
                    target_metadata_document=stack["meta_doc"],
                    symmetry_context_document=stack["sym_doc"],
                    supplied_images_document=stack["sup_doc"],
                )

        # 5. Forged True readiness / completeness / frame-usability flags fail closed even when rehashed.
        for forged_flag in (
            "u11_symmetry_expansion_complete",
            "all_5a_symmetry_images_supplied_verified",
            "symmetry_expansion_completeness_verified",
            "symmetry_expansion_applied",
            "prefreeze_ready",
            "archive_truth_verified",
            "appended_to_parent_inventory",
            "receptor_frame_10a_symmetry_coverage_complete",
            "all_receptor_frames_usable",
        ):
            forged_pop = copy.deepcopy(pop_rec)
            forged_pop[forged_flag] = True
            with self.assertRaisesRegex(ValueError, forged_flag):
                verify_active_site_supplied_image_population_geometry_record(
                    _rehash_pop(forged_pop),
                    parent_model_bytes=stack["pdb_bytes"],
                    annotation_document=stack["ann"],
                    selection_document=stack["sel_doc"],
                    target_metadata_document=stack["meta_doc"],
                    symmetry_context_document=stack["sym_doc"],
                    supplied_images_document=stack["sup_doc"],
                )
            forged_reg = copy.deepcopy(reg_rec)
            forged_reg[forged_flag] = True
            with self.assertRaisesRegex(ValueError, forged_flag):
                verify_active_site_result_free_registry_record(
                    _rehash_reg(forged_reg),
                    parent_model_bytes=stack["pdb_bytes"],
                    annotation_document=stack["ann"],
                    selection_document=stack["sel_doc"],
                    target_metadata_document=stack["meta_doc"],
                    symmetry_context_document=stack["sym_doc"],
                    supplied_images_document=stack["sup_doc"],
                )

    def test_task2570_five_angstrom_population_eligibility_boundary_and_operand_scope(
        self,
    ) -> None:
        """Task 2570 (issue 1522): enforce 5.0 A population eligibility, boundary operator, and operand scope."""

        def _build_gly_outside_or_boundary_stack(
            *,
            zn_x: float,
            distance_boundary_operator: str = "<=",
            receptor_residue_distance_mode: str = "residue_heavy_centroid_within_cutoff",
        ) -> dict[str, Any]:
            target_id = "SYNTH_2570_5A_POP"
            dataset_id = "SYNTH_DS_2570_5A_POP"
            mtz_sha = "7" * 64
            lines = [
                "CRYST1    8.000   16.000   32.000  90.00  90.00  90.00 P 1 21 1      2",
                _pdb_line(
                    record_type="ATOM",
                    serial=1,
                    atom_name="N",
                    resname="GLY",
                    chain_id="A",
                    resseq=10,
                    x=-2.000,
                    y=0.000,
                    z=0.000,
                    occupancy=1.00,
                    b_iso=12.00,
                    element="N",
                ),
                _pdb_line(
                    record_type="ATOM",
                    serial=2,
                    atom_name="CA",
                    resname="GLY",
                    chain_id="A",
                    resseq=10,
                    x=-1.000,
                    y=1.000,
                    z=0.000,
                    occupancy=1.00,
                    b_iso=14.00,
                    element="C",
                ),
                _pdb_line(
                    record_type="ATOM",
                    serial=3,
                    atom_name="C",
                    resname="GLY",
                    chain_id="A",
                    resseq=10,
                    x=0.000,
                    y=0.000,
                    z=1.000,
                    occupancy=1.00,
                    b_iso=16.00,
                    element="C",
                ),
                "TER       4      GLY A  10",
                _pdb_line(
                    record_type="HETATM",
                    serial=5,
                    atom_name="C1",
                    resname="LIG",
                    chain_id="A",
                    resseq=201,
                    x=-0.250,
                    y=0.000,
                    z=0.000,
                    occupancy=1.00,
                    b_iso=18.00,
                    element="C",
                ),
                _pdb_line(
                    record_type="HETATM",
                    serial=6,
                    atom_name="C2",
                    resname="LIG",
                    chain_id="A",
                    resseq=201,
                    x=0.250,
                    y=0.000,
                    z=0.000,
                    occupancy=1.00,
                    b_iso=18.00,
                    element="C",
                ),
                _pdb_line(
                    record_type="HETATM",
                    serial=7,
                    atom_name="C3",
                    resname="LIG",
                    chain_id="A",
                    resseq=201,
                    x=0.000,
                    y=-0.250,
                    z=0.000,
                    occupancy=1.00,
                    b_iso=18.00,
                    element="C",
                ),
                _pdb_line(
                    record_type="HETATM",
                    serial=8,
                    atom_name="N4",
                    resname="LIG",
                    chain_id="A",
                    resseq=201,
                    x=0.000,
                    y=0.250,
                    z=0.000,
                    occupancy=1.00,
                    b_iso=18.00,
                    element="N",
                ),
                _pdb_line(
                    record_type="HETATM",
                    serial=9,
                    atom_name="O5",
                    resname="LIG",
                    chain_id="A",
                    resseq=201,
                    x=0.000,
                    y=0.000,
                    z=-0.250,
                    occupancy=1.00,
                    b_iso=18.00,
                    element="O",
                ),
                _pdb_line(
                    record_type="HETATM",
                    serial=10,
                    atom_name="S6",
                    resname="LIG",
                    chain_id="A",
                    resseq=201,
                    x=0.000,
                    y=0.000,
                    z=0.250,
                    occupancy=1.00,
                    b_iso=18.00,
                    element="S",
                ),
                _pdb_line(
                    record_type="HETATM",
                    serial=11,
                    atom_name="ZN",
                    resname="ZN",
                    chain_id="A",
                    resseq=301,
                    x=zn_x,
                    y=0.000,
                    z=0.000,
                    occupancy=1.00,
                    b_iso=22.00,
                    element="ZN",
                ),
                "END",
            ]
            pdb_bytes = ("\n".join(lines) + "\n").encode("ascii")
            inv = derive_parent_atom_inventory_from_pdb_bytes(pdb_bytes)
            ann: dict[str, Any] = {
                "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": target_id,
                "parent_model_sha256": inv["parent_model_sha256"],
                "inventory_sha256": inv["inventory_sha256"],
                "review_citation": "Task 2570 5.0 A population eligibility fixture.",
                "synthetic_example_only": True,
                "polymer_attestation_citation": "Chain A GLY 10 polymer attestation.",
                "attested_polymer_residue_keys": [[1, "A", 10, "", "GLY"]],
                "residue_annotations": [
                    {
                        "residue_key": [1, "A", 201, "", "LIG"],
                        "classification": "standalone_ligand",
                        "declared_unique_heavy_atom_count": 6,
                        "expected_included": True,
                    },
                    {
                        "residue_key": [1, "A", 301, "", "ZN"],
                        "classification": "metal_site",
                        "declared_unique_heavy_atom_count": 1,
                        "atom_identity_keys": [
                            [1, "A", 301, "", "ZN", "ZN", ""]
                        ],
                    },
                ],
            }
            cls = classify_parent_atom_inventory(
                inv,
                ann,
                parent_model_bytes=pdb_bytes,
                require_parent_bytes_verified=True,
            )
            conv = _build_resolved_conventions()
            conv["symmetry_mate_inclusion_policy"] = (
                "include_symexp_within_5.0A"
            )
            conv["distance_boundary_operator"] = distance_boundary_operator
            conv["receptor_residue_distance_mode"] = (
                receptor_residue_distance_mode
            )
            sel_doc: dict[str, Any] = {
                "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
                "contract_version": "1.0.0",
                "target_id": target_id,
                "parent_model_sha256": inv["parent_model_sha256"],
                "inventory_sha256": inv["inventory_sha256"],
                "annotation_document_sha256": cls["annotation_document_sha256"],
                "classification_contract_sha256": cls[
                    "classification_contract_sha256"
                ],
                "parent_dataset_id": dataset_id,
                "parent_mtz_sha256": mtz_sha,
                "synthetic_example_convention_only": True,
                "user_selected_for_future_trials": False,
                "u11_fixed_parameters": copy.deepcopy(
                    U11_FIXED_SELECTION_PARAMETERS
                ),
                "conventions": conv,
                "flexible_terminal_tail_residues": [],
                "selected_ligand_residue_keys": [[1, "A", 201, "", "LIG"]],
                "selected_metal_atom_keys": [
                    [1, "A", 301, "", "ZN", "ZN", ""]
                ],
            }
            sel_rec = validate_active_site_selection_contract(
                sel_doc,
                inventory_record=inv,
                classification_record=cls,
                annotation_document=ann,
                parent_model_bytes=pdb_bytes,
                require_resolved=True,
                expected_parent_dataset_id=dataset_id,
                expected_parent_mtz_sha256=mtz_sha,
            )
            meta_doc = _build_positive_target_metadata_doc(
                inv,
                target_id=target_id,
                parent_dataset_id=dataset_id,
                parent_mtz_sha256=mtz_sha,
                d_min=1.75,
            )
            meta_rec = validate_active_site_target_metadata_contract(
                meta_doc,
                inventory_record=inv,
                selection_contract_record=sel_rec,
            )
            sym_doc = build_active_site_symmetry_context_document(
                target_id=target_id,
                parent_model_sha256=inv["parent_model_sha256"],
                inventory_sha256=inv["inventory_sha256"],
                annotation_document_sha256=cls["annotation_document_sha256"],
                classification_contract_sha256=cls[
                    "classification_contract_sha256"
                ],
                selection_document_sha256=sel_rec["selection_document_sha256"],
                selection_contract_sha256=sel_rec["selection_contract_sha256"],
                target_metadata_sha256=meta_rec["target_metadata_sha256"],
                target_metadata_contract_sha256=meta_rec[
                    "target_metadata_contract_sha256"
                ],
                parent_dataset_id=dataset_id,
                parent_mtz_sha256=mtz_sha,
                unit_cell=[8.0, 16.0, 32.0, 90.0, 90.0, 90.0],
                space_group_symbol="P 1 21 1",
                space_group_operations=["x,y,z", "-x,y+1/2,-z"],
                coordinate_setting=SYMMETRY_COORDINATE_SETTING_STANDARD,
                synthetic_example_convention_only=True,
            )
            sym_rec = validate_active_site_symmetry_context_contract(
                sym_doc,
                parent_model_bytes=pdb_bytes,
                annotation_document=ann,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
                inventory_record=inv,
                classification_record=cls,
                selection_contract_record=sel_rec,
                target_metadata_contract_record=meta_rec,
            )
            # Supply complete GLY A 10 image under "x,y,z" + [1, 0, 0] -> (6, 0, 0), (7, 1, 0), (8, 0, 1)
            image_requests = [
                {
                    "parent_atom_identity_key": [
                        1,
                        "A",
                        10,
                        "",
                        "GLY",
                        aname,
                        "",
                    ],
                    "symmetry_operation": "x,y,z",
                    "operation_index": 0,
                    "lattice_translation": [1, 0, 0],
                }
                for aname in ("N", "CA", "C")
            ]
            sup_doc = build_active_site_supplied_symmetry_images_document(
                target_id=target_id,
                parent_model_sha256=inv["parent_model_sha256"],
                inventory_sha256=inv["inventory_sha256"],
                annotation_document_sha256=cls["annotation_document_sha256"],
                classification_contract_sha256=cls[
                    "classification_contract_sha256"
                ],
                selection_document_sha256=sel_rec["selection_document_sha256"],
                selection_contract_sha256=sel_rec["selection_contract_sha256"],
                target_metadata_sha256=meta_rec["target_metadata_sha256"],
                target_metadata_contract_sha256=meta_rec[
                    "target_metadata_contract_sha256"
                ],
                symmetry_context_sha256=sym_rec["symmetry_context_sha256"],
                symmetry_context_contract_sha256=sym_rec[
                    "symmetry_context_contract_sha256"
                ],
                parent_dataset_id=dataset_id,
                parent_mtz_sha256=mtz_sha,
                image_requests=image_requests,
                synthetic_example_convention_only=True,
            )
            sup_rec = derive_active_site_supplied_symmetry_images(
                sup_doc,
                parent_model_bytes=pdb_bytes,
                annotation_document=ann,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
                symmetry_context_document=sym_doc,
            )
            return {
                "pdb_bytes": pdb_bytes,
                "inv": inv,
                "ann": ann,
                "cls": cls,
                "sel_doc": sel_doc,
                "sel_rec": sel_rec,
                "meta_doc": meta_doc,
                "meta_rec": meta_rec,
                "sym_doc": sym_doc,
                "sym_rec": sym_rec,
                "sup_doc": sup_doc,
                "sup_rec": sup_rec,
            }

        # 1. All-outside-5.0 A / inside-10.0 A polymer image rejection (PRIMARY2566 counterexample):
        #    ZN at (-4, 0, 0), LIG atoms within 0.25 A of (0, 0, 0), and GLY A 10 image at
        #    (6, 0, 0), (7, 1, 0), (8, 0, 1) where every image atom is >= 5.75 A from fixed ASU site atoms
        #    yet within 10.0 A of the ligand centroid (0, 0, 0).
        for dist_mode in (
            "residue_heavy_centroid_within_cutoff",
            "any_heavy_atom_within_cutoff",
            "any_backbone_n_ca_c_within_cutoff",
            "residue_ca_within_cutoff",
        ):
            out_stack = _build_gly_outside_or_boundary_stack(
                zn_x=-4.0,
                distance_boundary_operator="<=",
                receptor_residue_distance_mode=dist_mode,
            )
            out_pop = derive_active_site_supplied_image_population_geometry(
                parent_model_bytes=out_stack["pdb_bytes"],
                annotation_document=out_stack["ann"],
                selection_document=out_stack["sel_doc"],
                target_metadata_document=out_stack["meta_doc"],
                symmetry_context_document=out_stack["sym_doc"],
                supplied_images_document=out_stack["sup_doc"],
            )
            out_reg = derive_active_site_result_free_registry(
                parent_model_bytes=out_stack["pdb_bytes"],
                annotation_document=out_stack["ann"],
                selection_document=out_stack["sel_doc"],
                target_metadata_document=out_stack["meta_doc"],
                symmetry_context_document=out_stack["sym_doc"],
                supplied_images_document=out_stack["sup_doc"],
                population_geometry_record=out_pop,
            )
            self.assertEqual(out_pop["supplied_image_count"], 3)
            self.assertEqual(out_pop["admitted_supplied_image_count"], 0)
            self.assertEqual(out_pop["excluded_supplied_image_count"], 3)
            self.assertEqual(out_pop["asu_parent_atom_count"], 10)
            self.assertEqual(out_pop["combined_population_atom_count"], 10)
            self.assertEqual(out_pop["admitted_supplied_image_keys"], [])
            self.assertEqual(len(out_pop["excluded_supplied_image_keys"]), 3)
            self.assertEqual(
                len(out_pop["excluded_supplied_images_outside_5a"]), 3
            )

            excl_by_name = {
                e["parent_atom_identity_key"][5]: e
                for e in out_pop["excluded_supplied_images_outside_5a"]
            }
            self.assertEqual(
                excl_by_name["N"]["coordinates_xyz"], [6.0, 0.0, 0.0]
            )
            self.assertEqual(
                excl_by_name["N"]["min_active_site_distance_a"], 5.75
            )
            self.assertEqual(
                excl_by_name["N"]["closest_active_site_anchor_atom_key"],
                [1, "A", 201, "", "LIG", "C2", ""],
            )
            self.assertEqual(
                excl_by_name["N"]["distance_cutoff_exclusion_reason"],
                "excluded_outside_cutoff",
            )
            self.assertEqual(
                excl_by_name["N"]["exclusion_reason"],
                POPULATION_IMAGE_EXCLUSION_OUTSIDE_5A_CUTOFF,
            )
            for aname in ("N", "CA", "C"):
                self.assertGreaterEqual(
                    excl_by_name[aname]["min_active_site_distance_a"], 5.75
                )

            comp_summary = out_pop[
                "supplied_image_residue_completeness_summary"
            ][0]
            self.assertIs(comp_summary["admitted_to_5a_population"], False)
            self.assertEqual(comp_summary["supplied_atom_count"], 3)
            self.assertEqual(comp_summary["admitted_5a_atom_count"], 0)
            self.assertEqual(comp_summary["excluded_outside_5a_atom_count"], 3)
            self.assertEqual(
                comp_summary["supplied_active_heavy_atom_count"], 3
            )
            self.assertEqual(
                comp_summary["admitted_5a_active_heavy_atom_count"], 0
            )
            self.assertEqual(
                comp_summary["supplied_active_backbone_atom_count"], 3
            )
            self.assertEqual(
                comp_summary["admitted_5a_active_backbone_atom_count"], 0
            )
            self.assertEqual(
                comp_summary["operand_scope"],
                "excluded_all_atoms_outside_5a_selected_population",
            )
            self.assertIs(
                comp_summary["heavy_atoms_complete_for_centroid"], False
            )
            self.assertIs(
                comp_summary["backbone_atoms_complete_for_kabsch_frame"], False
            )

            frame_out = out_pop["ligand_site_geometries"][0][
                "receptor_kabsch_frame_10a"
            ]
            sym_sha = out_stack["sym_rec"]["symmetry_context_contract_sha256"]
            self.assertEqual(frame_out["selected_receptor_residue_count"], 1)
            self.assertEqual(
                frame_out["selected_receptor_residue_keys"],
                [[sym_sha, [1, "A", 10, "", "GLY"], "x,y,z", [0, 0, 0]]],
            )
            self.assertEqual(frame_out["frame_atom_count"], 3)
            self.assertTrue(
                all(
                    not fa["is_symmetry_image"]
                    for fa in frame_out["frame_atoms"]
                )
            )
            img_excl_res = [
                er
                for er in frame_out["excluded_receptor_residues"]
                if er["is_symmetry_image"]
            ]
            self.assertEqual(len(img_excl_res), 1)
            self.assertEqual(
                img_excl_res[0]["population_residue_key"],
                [sym_sha, [1, "A", 10, "", "GLY"], "x,y,z", [1, 0, 0]],
            )
            self.assertEqual(
                img_excl_res[0]["exclusion_reason"],
                POPULATION_IMAGE_EXCLUSION_OUTSIDE_5A_CUTOFF,
            )
            self.assertEqual(
                img_excl_res[0]["operand_scope"],
                "excluded_all_atoms_outside_5a_selected_population",
            )

            self.assertEqual(out_reg["admitted_supplied_image_count"], 0)
            self.assertEqual(out_reg["excluded_supplied_image_count"], 3)
            self.assertEqual(
                out_reg["excluded_supplied_images_outside_5a"],
                out_pop["excluded_supplied_images_outside_5a"],
            )
            self.assertEqual(
                out_reg["supplied_image_residue_completeness_summary"][0][
                    "supplied_active_backbone_atom_count"
                ],
                3,
            )
            self.assertEqual(
                out_reg["supplied_image_residue_completeness_summary"][0][
                    "admitted_5a_active_backbone_atom_count"
                ],
                0,
            )
            verify_active_site_supplied_image_population_geometry_record(
                out_pop,
                parent_model_bytes=out_stack["pdb_bytes"],
                annotation_document=out_stack["ann"],
                selection_document=out_stack["sel_doc"],
                target_metadata_document=out_stack["meta_doc"],
                symmetry_context_document=out_stack["sym_doc"],
                supplied_images_document=out_stack["sup_doc"],
            )
            verify_active_site_result_free_registry_record(
                out_reg,
                parent_model_bytes=out_stack["pdb_bytes"],
                annotation_document=out_stack["ann"],
                selection_document=out_stack["sel_doc"],
                target_metadata_document=out_stack["meta_doc"],
                symmetry_context_document=out_stack["sym_doc"],
                supplied_images_document=out_stack["sup_doc"],
                population_geometry_record=out_pop,
            )

        # 2. Exact 5.0 A boundary behavior ("<=" vs "<") and straddling residue:
        #    Place ZN at (1.0, 0.0, 0.0) so GLY A 10 image N at (6.0, 0.0, 0.0) is at exact distance 5.0 A,
        #    while image CA at (7.0, 1.0, 0.0) is at sqrt(37) A > 5.0 A and image C at (8.0, 0.0, 1.0) is at sqrt(50) A > 5.0 A.
        le_stack = _build_gly_outside_or_boundary_stack(
            zn_x=1.0,
            distance_boundary_operator="<=",
            receptor_residue_distance_mode="residue_heavy_centroid_within_cutoff",
        )
        le_pop = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=le_stack["pdb_bytes"],
            annotation_document=le_stack["ann"],
            selection_document=le_stack["sel_doc"],
            target_metadata_document=le_stack["meta_doc"],
            symmetry_context_document=le_stack["sym_doc"],
            supplied_images_document=le_stack["sup_doc"],
        )
        self.assertEqual(le_pop["supplied_image_count"], 3)
        self.assertEqual(le_pop["admitted_supplied_image_count"], 1)
        self.assertEqual(le_pop["excluded_supplied_image_count"], 2)
        self.assertEqual(le_pop["combined_population_atom_count"], 11)
        le_b5 = le_pop["modeled_metal_site_geometries"][0][
            "local_b_factor_shell_5a"
        ]
        self.assertEqual(le_b5["supplied_image_member_atom_count"], 1)
        le_comp = le_pop["supplied_image_residue_completeness_summary"][0]
        self.assertIs(le_comp["admitted_to_5a_population"], True)
        self.assertEqual(le_comp["supplied_atom_count"], 3)
        self.assertEqual(le_comp["admitted_5a_atom_count"], 1)
        self.assertEqual(le_comp["excluded_outside_5a_atom_count"], 2)
        self.assertEqual(le_comp["supplied_active_heavy_atom_count"], 3)
        self.assertEqual(le_comp["admitted_5a_active_heavy_atom_count"], 1)
        self.assertEqual(le_comp["supplied_active_backbone_atom_count"], 3)
        self.assertEqual(le_comp["admitted_5a_active_backbone_atom_count"], 1)
        self.assertEqual(
            le_comp["operand_scope"],
            "incomplete_sparse_subset_within_5a_selected_population",
        )
        self.assertIs(le_comp["heavy_atoms_complete_for_centroid"], False)
        self.assertIs(le_comp["backbone_atoms_complete_for_kabsch_frame"], False)
        self.assertIs(
            le_pop["whole_residue_centroid_coverage_complete"], False
        )
        le_frame = le_pop["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(le_frame["selected_receptor_residue_count"], 1)
        le_img_excl = [
            er
            for er in le_frame["excluded_receptor_residues"]
            if er["is_symmetry_image"]
        ][0]
        self.assertEqual(
            le_img_excl["exclusion_reason"],
            "excluded_incomplete_image_residue_heavy_centroid_operand",
        )
        self.assertEqual(
            le_img_excl["operand_scope"],
            "incomplete_sparse_subset_within_5a_selected_population",
        )

        # Under "<", the exact 5.0 A image N is excluded with excluded_at_exact_cutoff_under_strict_lt_operator.
        lt_stack = _build_gly_outside_or_boundary_stack(
            zn_x=1.0,
            distance_boundary_operator="<",
            receptor_residue_distance_mode="residue_heavy_centroid_within_cutoff",
        )
        lt_pop = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=lt_stack["pdb_bytes"],
            annotation_document=lt_stack["ann"],
            selection_document=lt_stack["sel_doc"],
            target_metadata_document=lt_stack["meta_doc"],
            symmetry_context_document=lt_stack["sym_doc"],
            supplied_images_document=lt_stack["sup_doc"],
        )
        self.assertEqual(lt_pop["admitted_supplied_image_count"], 0)
        self.assertEqual(lt_pop["excluded_supplied_image_count"], 3)
        self.assertEqual(lt_pop["combined_population_atom_count"], 10)
        lt_b5 = lt_pop["modeled_metal_site_geometries"][0][
            "local_b_factor_shell_5a"
        ]
        self.assertEqual(lt_b5["supplied_image_member_atom_count"], 0)
        lt_excl_n = [
            e
            for e in lt_pop["excluded_supplied_images_outside_5a"]
            if e["parent_atom_identity_key"][5] == "N"
        ][0]
        self.assertEqual(lt_excl_n["min_active_site_distance_a"], 5.0)
        self.assertEqual(lt_excl_n["distance_boundary_operator"], "<")
        self.assertEqual(
            lt_excl_n["declared_distance_boundary_operator"], "<"
        )
        self.assertEqual(
            lt_excl_n["distance_cutoff_exclusion_reason"],
            "excluded_at_exact_cutoff_under_strict_lt_operator",
        )
        self.assertEqual(
            lt_excl_n["exclusion_reason"],
            POPULATION_IMAGE_EXCLUSION_OUTSIDE_5A_CUTOFF,
        )

        # 3. Issue 1526 mixed admitted/excluded (3 supplied N/CA/C with 2 admitted, 1 excluded)
        #    and all-inside (3 supplied, 3 admitted) residue backbone counts:
        #    - At zn_x=2.5: N (3.5 A) and CA (sqrt(21.25) A) are <= 5.0 A, C (sqrt(31.25) A) is > 5.0 A.
        mixed2_stack = _build_gly_outside_or_boundary_stack(
            zn_x=2.5,
            distance_boundary_operator="<=",
            receptor_residue_distance_mode="any_heavy_atom_within_cutoff",
        )
        mixed2_pop = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=mixed2_stack["pdb_bytes"],
            annotation_document=mixed2_stack["ann"],
            selection_document=mixed2_stack["sel_doc"],
            target_metadata_document=mixed2_stack["meta_doc"],
            symmetry_context_document=mixed2_stack["sym_doc"],
            supplied_images_document=mixed2_stack["sup_doc"],
        )
        mixed2_reg = derive_active_site_result_free_registry(
            parent_model_bytes=mixed2_stack["pdb_bytes"],
            annotation_document=mixed2_stack["ann"],
            selection_document=mixed2_stack["sel_doc"],
            target_metadata_document=mixed2_stack["meta_doc"],
            symmetry_context_document=mixed2_stack["sym_doc"],
            supplied_images_document=mixed2_stack["sup_doc"],
            population_geometry_record=mixed2_pop,
        )
        mixed2_comp = mixed2_pop[
            "supplied_image_residue_completeness_summary"
        ][0]
        self.assertIs(mixed2_comp["admitted_to_5a_population"], True)
        self.assertEqual(mixed2_comp["supplied_atom_count"], 3)
        self.assertEqual(mixed2_comp["admitted_5a_atom_count"], 2)
        self.assertEqual(mixed2_comp["excluded_outside_5a_atom_count"], 1)
        self.assertEqual(mixed2_comp["supplied_active_heavy_atom_count"], 3)
        self.assertEqual(mixed2_comp["admitted_5a_active_heavy_atom_count"], 2)
        self.assertEqual(mixed2_comp["supplied_active_backbone_atom_count"], 3)
        self.assertEqual(
            mixed2_comp["admitted_5a_active_backbone_atom_count"], 2
        )
        self.assertEqual(
            mixed2_comp["missing_parent_backbone_atom_keys"],
            [[1, "A", 10, "", "GLY", "C", ""]],
        )
        self.assertIs(
            mixed2_comp["backbone_atoms_complete_for_kabsch_frame"], False
        )
        self.assertIs(mixed2_comp["heavy_atoms_complete_for_centroid"], False)
        self.assertEqual(
            mixed2_reg["supplied_image_residue_completeness_summary"][0][
                "supplied_active_backbone_atom_count"
            ],
            3,
        )
        self.assertEqual(
            mixed2_reg["supplied_image_residue_completeness_summary"][0][
                "admitted_5a_active_backbone_atom_count"
            ],
            2,
        )

        #    - At zn_x=4.0: N (2.0 A), CA (sqrt(10) A), and C (sqrt(17) A) are all <= 5.0 A.
        inside3_stack = _build_gly_outside_or_boundary_stack(
            zn_x=4.0,
            distance_boundary_operator="<=",
            receptor_residue_distance_mode="residue_heavy_centroid_within_cutoff",
        )
        inside3_pop = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=inside3_stack["pdb_bytes"],
            annotation_document=inside3_stack["ann"],
            selection_document=inside3_stack["sel_doc"],
            target_metadata_document=inside3_stack["meta_doc"],
            symmetry_context_document=inside3_stack["sym_doc"],
            supplied_images_document=inside3_stack["sup_doc"],
        )
        inside3_comp = inside3_pop[
            "supplied_image_residue_completeness_summary"
        ][0]
        self.assertIs(inside3_comp["admitted_to_5a_population"], True)
        self.assertEqual(inside3_comp["supplied_atom_count"], 3)
        self.assertEqual(inside3_comp["admitted_5a_atom_count"], 3)
        self.assertEqual(inside3_comp["excluded_outside_5a_atom_count"], 0)
        self.assertEqual(inside3_comp["supplied_active_heavy_atom_count"], 3)
        self.assertEqual(inside3_comp["admitted_5a_active_heavy_atom_count"], 3)
        self.assertEqual(
            inside3_comp["supplied_active_backbone_atom_count"], 3
        )
        self.assertEqual(
            inside3_comp["admitted_5a_active_backbone_atom_count"], 3
        )
        self.assertEqual(
            inside3_comp["operand_scope"],
            "complete_residue_within_5a_selected_population",
        )
        self.assertIs(inside3_comp["heavy_atoms_complete_for_centroid"], True)
        self.assertIs(
            inside3_comp["backbone_atoms_complete_for_kabsch_frame"], True
        )
        inside3_frame = inside3_pop["ligand_site_geometries"][0][
            "receptor_kabsch_frame_10a"
        ]
        self.assertEqual(inside3_frame["selected_receptor_residue_count"], 2)
        self.assertEqual(inside3_frame["frame_atom_count"], 6)

        # 4. Rehashed tampering on 5.0 A eligibility counts, backbone counts, or excluded image records fails closed on replay.
        for pop_tamper_fn in (
            lambda r: (
                r.__setitem__("excluded_supplied_images_outside_5a", []),
                r.__setitem__("excluded_supplied_image_count", 0),
            ),
            lambda r: r["supplied_image_residue_completeness_summary"][
                0
            ].__setitem__("supplied_active_backbone_atom_count", 1),
            lambda r: r["supplied_image_residue_completeness_summary"][
                0
            ].__setitem__("admitted_5a_active_backbone_atom_count", 3),
            lambda r: r["excluded_supplied_images_outside_5a"][0].__setitem__(
                "distance_cutoff_exclusion_reason",
                "excluded_at_exact_cutoff_under_strict_lt_operator",
            ),
        ):
            tampered_pop = copy.deepcopy(le_pop)
            pop_tamper_fn(tampered_pop)
            without_pop_sha = {
                k: v
                for k, v in tampered_pop.items()
                if k != "local_geometry_contract_sha256"
            }
            tampered_pop["local_geometry_contract_sha256"] = (
                canonical_json_sha256(
                    stamp_result_free_receipt(without_pop_sha)
                )
            )
            with self.assertRaisesRegex(
                ValueError,
                "Supplied population_geometry_record disagrees with recomputed",
            ):
                verify_active_site_supplied_image_population_geometry_record(
                    tampered_pop,
                    parent_model_bytes=le_stack["pdb_bytes"],
                    annotation_document=le_stack["ann"],
                    selection_document=le_stack["sel_doc"],
                    target_metadata_document=le_stack["meta_doc"],
                    symmetry_context_document=le_stack["sym_doc"],
                    supplied_images_document=le_stack["sup_doc"],
                )

        le_reg = derive_active_site_result_free_registry(
            parent_model_bytes=le_stack["pdb_bytes"],
            annotation_document=le_stack["ann"],
            selection_document=le_stack["sel_doc"],
            target_metadata_document=le_stack["meta_doc"],
            symmetry_context_document=le_stack["sym_doc"],
            supplied_images_document=le_stack["sup_doc"],
            population_geometry_record=le_pop,
        )
        for reg_tamper_fn in (
            lambda r: r.__setitem__("admitted_supplied_image_count", 3),
            lambda r: r["supplied_image_residue_completeness_summary"][
                0
            ].__setitem__("supplied_active_backbone_atom_count", 1),
            lambda r: r["supplied_image_residue_completeness_summary"][
                0
            ].__setitem__("admitted_5a_active_backbone_atom_count", 3),
        ):
            tampered_reg = copy.deepcopy(le_reg)
            reg_tamper_fn(tampered_reg)
            without_reg_sha = {
                k: v
                for k, v in tampered_reg.items()
                if k != "registry_contract_sha256"
            }
            tampered_reg["registry_contract_sha256"] = canonical_json_sha256(
                stamp_result_free_receipt(without_reg_sha)
            )
            with self.assertRaisesRegex(
                ValueError,
                "Supplied registry_record disagrees with recomputed",
            ):
                verify_active_site_result_free_registry_record(
                    tampered_reg,
                    parent_model_bytes=le_stack["pdb_bytes"],
                    annotation_document=le_stack["ann"],
                    selection_document=le_stack["sel_doc"],
                    target_metadata_document=le_stack["meta_doc"],
                    symmetry_context_document=le_stack["sym_doc"],
                    supplied_images_document=le_stack["sup_doc"],
                )

    def test_task4580_reject_same_parent_supplied_image_coordinate_collisions(
        self,
    ) -> None:
        """Task 4580 (issue 1679): reject non-identity fixed-point and duplicate same-parent supplied-image coordinate collisions."""
        ctx_fixture = TestStage3ActiveSiteSymmetryContextContract()
        zn_key = [1, "A", 201, "", "ZN", "ZN", ""]

        def _build_12_atom_collision_probe_stack(
            *,
            pdb_bytes: bytes | None = None,
            unit_cell: list[float],
            space_group_symbol: str,
            space_group_operations: list[str],
            image_requests: list[dict[str, Any]],
        ) -> dict[str, Any]:
            (
                raw_pdb,
                inv,
                ann_doc,
                cls_rec,
                sel_doc,
                _,
                meta_doc,
                _,
                _,
            ) = ctx_fixture._build_symmetry_context_fixture_bundle(
                pdb_bytes=pdb_bytes,
                unit_cell=unit_cell,
                space_group_symbol=space_group_symbol,
                space_group_operations=space_group_operations,
            )
            sel_doc["conventions"][
                "solvent_and_other_hetatm_eligibility_policy"
            ] = "include_water_and_other_hetatm"
            sel_rec = validate_active_site_selection_contract(
                sel_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                annotation_document=ann_doc,
                parent_model_bytes=raw_pdb,
                require_resolved=True,
                expected_parent_dataset_id="SYNTH_T01_DS01",
                expected_parent_mtz_sha256="b" * 64,
            )
            meta_rec = validate_active_site_target_metadata_contract(
                meta_doc,
                inventory_record=inv,
                selection_contract_record=sel_rec,
            )
            sym_doc = build_active_site_symmetry_context_document(
                target_id="SYNTH_T01",
                parent_model_sha256=inv["parent_model_sha256"],
                inventory_sha256=inv["inventory_sha256"],
                annotation_document_sha256=cls_rec[
                    "annotation_document_sha256"
                ],
                classification_contract_sha256=cls_rec[
                    "classification_contract_sha256"
                ],
                selection_document_sha256=sel_rec["selection_document_sha256"],
                selection_contract_sha256=sel_rec["selection_contract_sha256"],
                target_metadata_sha256=meta_rec["target_metadata_sha256"],
                target_metadata_contract_sha256=meta_rec[
                    "target_metadata_contract_sha256"
                ],
                parent_dataset_id=meta_rec["parent_dataset_id"],
                parent_mtz_sha256=meta_rec["parent_mtz_sha256"],
                unit_cell=unit_cell,
                space_group_symbol=space_group_symbol,
                space_group_operations=space_group_operations,
                coordinate_setting=SYMMETRY_COORDINATE_SETTING_STANDARD,
                synthetic_example_convention_only=True,
            )
            sym_rec = validate_active_site_symmetry_context_contract(
                sym_doc,
                parent_model_bytes=raw_pdb,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                selection_contract_record=sel_rec,
                target_metadata_contract_record=meta_rec,
            )
            sup_doc = build_active_site_supplied_symmetry_images_document(
                target_id="SYNTH_T01",
                parent_model_sha256=inv["parent_model_sha256"],
                inventory_sha256=inv["inventory_sha256"],
                annotation_document_sha256=cls_rec[
                    "annotation_document_sha256"
                ],
                classification_contract_sha256=cls_rec[
                    "classification_contract_sha256"
                ],
                selection_document_sha256=sel_rec["selection_document_sha256"],
                selection_contract_sha256=sel_rec["selection_contract_sha256"],
                target_metadata_sha256=meta_rec["target_metadata_sha256"],
                target_metadata_contract_sha256=meta_rec[
                    "target_metadata_contract_sha256"
                ],
                symmetry_context_sha256=sym_rec["symmetry_context_sha256"],
                symmetry_context_contract_sha256=sym_rec[
                    "symmetry_context_contract_sha256"
                ],
                parent_dataset_id=meta_rec["parent_dataset_id"],
                parent_mtz_sha256=meta_rec["parent_mtz_sha256"],
                image_requests=image_requests,
                synthetic_example_convention_only=True,
            )
            sup_rec = derive_active_site_supplied_symmetry_images(
                sup_doc,
                parent_model_bytes=raw_pdb,
                annotation_document=ann_doc,
                selection_document=sel_doc,
                target_metadata_document=meta_doc,
                symmetry_context_document=sym_doc,
                inventory_record=inv,
                classification_record=cls_rec,
                selection_contract_record=sel_rec,
                target_metadata_contract_record=meta_rec,
                symmetry_context_record=sym_rec,
            )
            return {
                "pdb_bytes": raw_pdb,
                "inv": inv,
                "ann": ann_doc,
                "cls": cls_rec,
                "sel_doc": sel_doc,
                "sel_rec": sel_rec,
                "meta_doc": meta_doc,
                "meta_rec": meta_rec,
                "sym_doc": sym_doc,
                "sym_rec": sym_rec,
                "sup_doc": sup_doc,
                "sup_rec": sup_rec,
            }

        def _assert_all_population_registry_and_replay_routes_reject(
            bad_stack: dict[str, Any],
            *,
            valid_pop_template: dict[str, Any],
            valid_reg_template: dict[str, Any],
            expected_pattern: str,
        ) -> None:
            source_kwargs = {
                "parent_model_bytes": bad_stack["pdb_bytes"],
                "annotation_document": bad_stack["ann"],
                "selection_document": bad_stack["sel_doc"],
                "target_metadata_document": bad_stack["meta_doc"],
                "symmetry_context_document": bad_stack["sym_doc"],
                "supplied_images_document": bad_stack["sup_doc"],
            }
            record_kwargs = {
                "inventory_record": bad_stack["inv"],
                "classification_record": bad_stack["cls"],
                "selection_contract_record": bad_stack["sel_rec"],
                "target_metadata_contract_record": bad_stack["meta_rec"],
                "symmetry_context_record": bad_stack["sym_rec"],
                "supplied_images_record": bad_stack["sup_rec"],
            }
            for pop_fn in (
                derive_active_site_supplied_image_population_geometry,
                validate_active_site_supplied_image_population_geometry_contract,
            ):
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    pop_fn(**source_kwargs)
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    pop_fn(**source_kwargs, **record_kwargs)

            for reg_fn in (
                derive_active_site_result_free_registry,
                build_active_site_result_free_registry,
                validate_active_site_result_free_registry_contract,
            ):
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    reg_fn(**source_kwargs)
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    reg_fn(**source_kwargs, **record_kwargs)

            # Re-pin and rehash valid template receipts to match bad_stack["sup_rec"] so outer digest
            # checks pass and replay verifiers must reach the population collision guard.
            rehashed_pop = copy.deepcopy(valid_pop_template)
            rehashed_pop["supplied_images_document_sha256"] = bad_stack[
                "sup_rec"
            ]["supplied_images_document_sha256"]
            rehashed_pop["supplied_images_contract_sha256"] = bad_stack[
                "sup_rec"
            ]["supplied_images_contract_sha256"]
            rehashed_pop["supplied_image_count"] = bad_stack["sup_rec"][
                "supplied_image_count"
            ]
            without_pop_sha = {
                k: v
                for k, v in rehashed_pop.items()
                if k != "local_geometry_contract_sha256"
            }
            rehashed_pop["local_geometry_contract_sha256"] = (
                canonical_json_sha256(
                    stamp_result_free_receipt(without_pop_sha)
                )
            )
            for candidate_pop in (valid_pop_template, rehashed_pop):
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    verify_active_site_supplied_image_population_geometry_record(
                        candidate_pop,
                        **source_kwargs,
                    )
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    verify_active_site_supplied_image_population_geometry_record(
                        candidate_pop,
                        **source_kwargs,
                        **record_kwargs,
                    )

            rehashed_reg = copy.deepcopy(valid_reg_template)
            rehashed_reg["supplied_images_document_sha256"] = bad_stack[
                "sup_rec"
            ]["supplied_images_document_sha256"]
            rehashed_reg["supplied_images_contract_sha256"] = bad_stack[
                "sup_rec"
            ]["supplied_images_contract_sha256"]
            rehashed_reg["supplied_image_count"] = bad_stack["sup_rec"][
                "supplied_image_count"
            ]
            rehashed_reg["source_and_contract_pins"][
                "supplied_images_document_sha256"
            ] = bad_stack["sup_rec"]["supplied_images_document_sha256"]
            rehashed_reg["source_and_contract_pins"][
                "supplied_images_contract_sha256"
            ] = bad_stack["sup_rec"]["supplied_images_contract_sha256"]
            rehashed_reg["component_status_reports"][
                "image_transform_validity"
            ]["supplied_image_count"] = bad_stack["sup_rec"][
                "supplied_image_count"
            ]
            without_reg_sha = {
                k: v
                for k, v in rehashed_reg.items()
                if k != "registry_contract_sha256"
            }
            rehashed_reg["registry_contract_sha256"] = canonical_json_sha256(
                stamp_result_free_receipt(without_reg_sha)
            )
            for candidate_reg in (valid_reg_template, rehashed_reg):
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    verify_active_site_result_free_registry_record(
                        candidate_reg,
                        **source_kwargs,
                    )
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    verify_active_site_result_free_registry_record(
                        candidate_reg,
                        **source_kwargs,
                        **record_kwargs,
                    )

        # 1. Orthogonal 10 A P 1 2 1 cell, Zn(5, 5, 5):
        #    - without_image passes with 2 inner-sphere ASU members and 3 4A B-shell members (denom 2.55)
        #    - non-identity fixed-point request (-x,y,-z + [1, 0, 1] -> (5, 5, 5)) remains valid at
        #      coordinate-only transform derivation, but rejects at population/registry/replay boundaries
        #    - literal identity ('x,y,z' + [0, 0, 0]) remains rejected with the existing identity error.
        p121_cell = [10.0, 10.0, 10.0, 90.0, 90.0, 90.0]
        p121_ops = ["x,y,z", "-x,y,-z"]
        p121_fixed_req = {
            "parent_atom_identity_key": zn_key,
            "symmetry_operation": "-x,y,-z",
            "operation_index": 1,
            "lattice_translation": [1, 0, 1],
        }
        p121_id_req = {
            "parent_atom_identity_key": zn_key,
            "symmetry_operation": "x,y,z",
            "operation_index": 0,
            "lattice_translation": [0, 0, 0],
        }

        p121_empty = _build_12_atom_collision_probe_stack(
            unit_cell=p121_cell,
            space_group_symbol="P 1 2 1",
            space_group_operations=p121_ops,
            image_requests=[],
        )
        p121_empty_pop = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=p121_empty["pdb_bytes"],
            annotation_document=p121_empty["ann"],
            selection_document=p121_empty["sel_doc"],
            target_metadata_document=p121_empty["meta_doc"],
            symmetry_context_document=p121_empty["sym_doc"],
            supplied_images_document=p121_empty["sup_doc"],
        )
        p121_empty_reg = derive_active_site_result_free_registry(
            parent_model_bytes=p121_empty["pdb_bytes"],
            annotation_document=p121_empty["ann"],
            selection_document=p121_empty["sel_doc"],
            target_metadata_document=p121_empty["meta_doc"],
            symmetry_context_document=p121_empty["sym_doc"],
            supplied_images_document=p121_empty["sup_doc"],
            population_geometry_record=p121_empty_pop,
        )
        p121_empty_metal = p121_empty_pop["modeled_metal_site_geometries"][0]
        self.assertEqual(p121_empty_metal["member_atom_count"], 2)
        self.assertEqual(p121_empty_metal["asu_member_atom_count"], 2)
        self.assertEqual(
            p121_empty_metal["supplied_image_member_atom_count"], 0
        )
        self.assertEqual(
            p121_empty_metal["local_b_factor_shell_4a"]["member_atom_count"], 3
        )
        self.assertEqual(
            p121_empty_metal["local_b_factor_shell_4a"][
                "occupancy_denominator"
            ],
            2.55,
        )
        self.assertIs(p121_empty_pop["special_position_merging_applied"], False)
        self.assertIs(p121_empty_pop["prefreeze_ready"], False)
        self.assertIsNone(p121_empty_pop["selected_identifier"])

        p121_fixed = _build_12_atom_collision_probe_stack(
            unit_cell=p121_cell,
            space_group_symbol="P 1 2 1",
            space_group_operations=p121_ops,
            image_requests=[p121_fixed_req],
        )
        # Coordinate-only supplied-image transform derivation and replay remain valid:
        self.assertEqual(p121_fixed["sup_rec"]["supplied_image_count"], 1)
        fixed_img = p121_fixed["sup_rec"]["supplied_images"][0]
        self.assertIs(fixed_img["is_asu_identity_transform"], False)
        self.assertEqual(
            fixed_img["parent_cartesian_coordinates"], [5.0, 5.0, 5.0]
        )
        self.assertEqual(fixed_img["coordinates"], [5.0, 5.0, 5.0])
        self.assertEqual(
            fixed_img["parent_fractional_coordinates"], [0.5, 0.5, 0.5]
        )
        self.assertEqual(
            fixed_img["translated_fractional_coordinates"], [0.5, 0.5, 0.5]
        )
        verify_active_site_supplied_symmetry_images_record(
            p121_fixed["sup_rec"],
            parent_model_bytes=p121_fixed["pdb_bytes"],
            annotation_document=p121_fixed["ann"],
            selection_document=p121_fixed["sel_doc"],
            target_metadata_document=p121_fixed["meta_doc"],
            symmetry_context_document=p121_fixed["sym_doc"],
            supplied_images_document=p121_fixed["sup_doc"],
        )
        _assert_all_population_registry_and_replay_routes_reject(
            p121_fixed,
            valid_pop_template=p121_empty_pop,
            valid_reg_template=p121_empty_reg,
            expected_pattern=(
                r"Unsupported same-parent coordinate collision.*coincides with its own ASU parent atom"
            ),
        )

        p121_identity = _build_12_atom_collision_probe_stack(
            unit_cell=p121_cell,
            space_group_symbol="P 1 2 1",
            space_group_operations=p121_ops,
            image_requests=[p121_id_req],
        )
        self.assertIs(
            p121_identity["sup_rec"]["supplied_images"][0][
                "is_asu_identity_transform"
            ],
            True,
        )
        _assert_all_population_registry_and_replay_routes_reject(
            p121_identity,
            valid_pop_template=p121_empty_pop,
            valid_reg_template=p121_empty_reg,
            expected_pattern=r"uses the ASU identity transform",
        )

        # 2. Owned geometric control: change only the Zn source x coordinate to 5.125 and rebuild every
        #    source pin; the same P 1 2 1 request (-x,y,-z + [1, 0, 1]) yields x=4.875, a distinct
        #    same-parent symmetry neighbor at distance 0.25 A, which remains admissible across
        #    population geometry, result-free registry, and source replay.
        pdb_zn_5125 = _build_positive_12_atom_pdb_bytes().replace(
            b"   5.000   5.000   5.000",
            b"   5.125   5.000   5.000",
            1,
        )
        self.assertNotEqual(pdb_zn_5125, _build_positive_12_atom_pdb_bytes())
        p121_shifted = _build_12_atom_collision_probe_stack(
            pdb_bytes=pdb_zn_5125,
            unit_cell=p121_cell,
            space_group_symbol="P 1 2 1",
            space_group_operations=p121_ops,
            image_requests=[p121_fixed_req],
        )
        shifted_img = p121_shifted["sup_rec"]["supplied_images"][0]
        self.assertEqual(
            shifted_img["parent_cartesian_coordinates"], [5.125, 5.0, 5.0]
        )
        self.assertEqual(len(shifted_img["parent_fractional_coordinates"]), 3)
        for actual_pf, expected_pf in zip(
            shifted_img["parent_fractional_coordinates"],
            (0.5125, 0.5, 0.5),
            strict=True,
        ):
            self.assertAlmostEqual(actual_pf, expected_pf, places=12)
        self.assertEqual(
            len(shifted_img["translated_fractional_coordinates"]), 3
        )
        for actual_tf, expected_tf in zip(
            shifted_img["translated_fractional_coordinates"],
            (0.4875, 0.5, 0.5),
            strict=True,
        ):
            self.assertAlmostEqual(actual_tf, expected_tf, places=12)
        self.assertEqual(len(shifted_img["coordinates"]), 3)
        for actual_c, expected_c in zip(
            shifted_img["coordinates"],
            (4.875, 5.0, 5.0),
            strict=True,
        ):
            self.assertAlmostEqual(actual_c, expected_c, places=12)
        self.assertAlmostEqual(shifted_img["x"], 4.875, places=12)
        self.assertEqual(shifted_img["y"], 5.0)
        self.assertEqual(shifted_img["z"], 5.0)
        self.assertNotEqual(
            shifted_img["coordinates"],
            shifted_img["parent_cartesian_coordinates"],
        )
        self.assertNotEqual(
            shifted_img["translated_fractional_coordinates"],
            shifted_img["parent_fractional_coordinates"],
        )

        p121_shifted_pop = derive_active_site_supplied_image_population_geometry(
            parent_model_bytes=p121_shifted["pdb_bytes"],
            annotation_document=p121_shifted["ann"],
            selection_document=p121_shifted["sel_doc"],
            target_metadata_document=p121_shifted["meta_doc"],
            symmetry_context_document=p121_shifted["sym_doc"],
            supplied_images_document=p121_shifted["sup_doc"],
            inventory_record=p121_shifted["inv"],
            classification_record=p121_shifted["cls"],
            selection_contract_record=p121_shifted["sel_rec"],
            target_metadata_contract_record=p121_shifted["meta_rec"],
            symmetry_context_record=p121_shifted["sym_rec"],
            supplied_images_record=p121_shifted["sup_rec"],
            expected_parent_model_sha256=p121_shifted["inv"][
                "parent_model_sha256"
            ],
            expected_inventory_sha256=p121_shifted["inv"]["inventory_sha256"],
            expected_annotation_document_sha256=p121_shifted["cls"][
                "annotation_document_sha256"
            ],
            expected_classification_contract_sha256=p121_shifted["cls"][
                "classification_contract_sha256"
            ],
            expected_selection_document_sha256=p121_shifted["sel_rec"][
                "selection_document_sha256"
            ],
            expected_selection_contract_sha256=p121_shifted["sel_rec"][
                "selection_contract_sha256"
            ],
            expected_target_metadata_sha256=p121_shifted["meta_rec"][
                "target_metadata_sha256"
            ],
            expected_target_metadata_contract_sha256=p121_shifted["meta_rec"][
                "target_metadata_contract_sha256"
            ],
            expected_symmetry_context_sha256=p121_shifted["sym_rec"][
                "symmetry_context_sha256"
            ],
            expected_symmetry_context_contract_sha256=p121_shifted["sym_rec"][
                "symmetry_context_contract_sha256"
            ],
            expected_supplied_images_document_sha256=p121_shifted["sup_rec"][
                "supplied_images_document_sha256"
            ],
            expected_supplied_images_contract_sha256=p121_shifted["sup_rec"][
                "supplied_images_contract_sha256"
            ],
        )
        self.assertEqual(p121_shifted_pop["admitted_supplied_image_count"], 1)
        shifted_metal = p121_shifted_pop["modeled_metal_site_geometries"][0]
        self.assertEqual(
            shifted_metal["anchor_coordinates_xyz"], [5.125, 5.0, 5.0]
        )
        self.assertEqual(shifted_metal["member_atom_count"], 3)
        self.assertEqual(shifted_metal["asu_member_atom_count"], 2)
        self.assertEqual(shifted_metal["supplied_image_member_atom_count"], 1)
        shifted_img_member = [
            m for m in shifted_metal["member_atoms"] if m["is_symmetry_image"]
        ][0]
        self.assertEqual(len(shifted_img_member["coordinates_xyz"]), 3)
        for actual_mc, expected_mc in zip(
            shifted_img_member["coordinates_xyz"],
            (4.875, 5.0, 5.0),
            strict=True,
        ):
            self.assertAlmostEqual(actual_mc, expected_mc, places=12)
        self.assertAlmostEqual(
            shifted_img_member["distance_a"], 0.25, places=12
        )
        self.assertEqual(
            shifted_metal["local_b_factor_shell_4a"]["member_atom_count"], 4
        )
        self.assertAlmostEqual(
            shifted_metal["local_b_factor_shell_4a"]["occupancy_denominator"],
            3.55,
            places=12,
        )
        self.assertIs(
            p121_shifted_pop["special_position_merging_applied"], False
        )
        self.assertIs(p121_shifted_pop["prefreeze_ready"], False)
        self.assertIsNone(p121_shifted_pop["selected_identifier"])

        verified_shifted_pop = (
            verify_active_site_supplied_image_population_geometry_record(
                p121_shifted_pop,
                parent_model_bytes=p121_shifted["pdb_bytes"],
                annotation_document=p121_shifted["ann"],
                selection_document=p121_shifted["sel_doc"],
                target_metadata_document=p121_shifted["meta_doc"],
                symmetry_context_document=p121_shifted["sym_doc"],
                supplied_images_document=p121_shifted["sup_doc"],
            )
        )
        self.assertEqual(verified_shifted_pop, p121_shifted_pop)
        p121_shifted_reg = derive_active_site_result_free_registry(
            parent_model_bytes=p121_shifted["pdb_bytes"],
            annotation_document=p121_shifted["ann"],
            selection_document=p121_shifted["sel_doc"],
            target_metadata_document=p121_shifted["meta_doc"],
            symmetry_context_document=p121_shifted["sym_doc"],
            supplied_images_document=p121_shifted["sup_doc"],
            population_geometry_record=p121_shifted_pop,
        )
        verified_shifted_reg = verify_active_site_result_free_registry_record(
            p121_shifted_reg,
            parent_model_bytes=p121_shifted["pdb_bytes"],
            annotation_document=p121_shifted["ann"],
            selection_document=p121_shifted["sel_doc"],
            target_metadata_document=p121_shifted["meta_doc"],
            symmetry_context_document=p121_shifted["sym_doc"],
            supplied_images_document=p121_shifted["sup_doc"],
            population_geometry_record=p121_shifted_pop,
        )
        self.assertEqual(verified_shifted_reg, p121_shifted_reg)

        # 3. Orthogonal 2 A P 2 2 2 cell, Zn(5, 5, 5):
        #    - req_a ('-x,-y,z' + [5, 5, -1]) and req_b ('x,-y,-z' + [0, 5, 4]) both map Zn to (5, 5, 3)
        #    - single-image positive ([req_a] and [req_b] individually) passes across population, registry, and replay
        #    - duplicate same-parent image pair ([req_a, req_b]) and its reversed ordering ([req_b, req_a])
        #      remain valid at coordinate-only transform derivation, but reject at population, registry, and replay boundaries.
        p222_cell = [2.0, 2.0, 2.0, 90.0, 90.0, 90.0]
        p222_ops = ["x,y,z", "-x,-y,z", "x,-y,-z", "-x,y,-z"]
        req_a = {
            "parent_atom_identity_key": zn_key,
            "symmetry_operation": "-x,-y,z",
            "operation_index": 1,
            "lattice_translation": [5, 5, -1],
        }
        req_b = {
            "parent_atom_identity_key": zn_key,
            "symmetry_operation": "x,-y,-z",
            "operation_index": 2,
            "lattice_translation": [0, 5, 4],
        }

        p222_one_pop: dict[str, Any] | None = None
        p222_one_reg: dict[str, Any] | None = None
        for single_req in (req_a, req_b):
            p222_one = _build_12_atom_collision_probe_stack(
                unit_cell=p222_cell,
                space_group_symbol="P 2 2 2",
                space_group_operations=p222_ops,
                image_requests=[single_req],
            )
            one_img = p222_one["sup_rec"]["supplied_images"][0]
            self.assertEqual(one_img["coordinates"], [5.0, 5.0, 3.0])
            self.assertEqual(
                one_img["translated_fractional_coordinates"], [2.5, 2.5, 1.5]
            )
            pop_single = derive_active_site_supplied_image_population_geometry(
                parent_model_bytes=p222_one["pdb_bytes"],
                annotation_document=p222_one["ann"],
                selection_document=p222_one["sel_doc"],
                target_metadata_document=p222_one["meta_doc"],
                symmetry_context_document=p222_one["sym_doc"],
                supplied_images_document=p222_one["sup_doc"],
            )
            reg_single = derive_active_site_result_free_registry(
                parent_model_bytes=p222_one["pdb_bytes"],
                annotation_document=p222_one["ann"],
                selection_document=p222_one["sel_doc"],
                target_metadata_document=p222_one["meta_doc"],
                symmetry_context_document=p222_one["sym_doc"],
                supplied_images_document=p222_one["sup_doc"],
                population_geometry_record=pop_single,
            )
            verify_active_site_supplied_image_population_geometry_record(
                pop_single,
                parent_model_bytes=p222_one["pdb_bytes"],
                annotation_document=p222_one["ann"],
                selection_document=p222_one["sel_doc"],
                target_metadata_document=p222_one["meta_doc"],
                symmetry_context_document=p222_one["sym_doc"],
                supplied_images_document=p222_one["sup_doc"],
            )
            verify_active_site_result_free_registry_record(
                reg_single,
                parent_model_bytes=p222_one["pdb_bytes"],
                annotation_document=p222_one["ann"],
                selection_document=p222_one["sel_doc"],
                target_metadata_document=p222_one["meta_doc"],
                symmetry_context_document=p222_one["sym_doc"],
                supplied_images_document=p222_one["sup_doc"],
                population_geometry_record=pop_single,
            )
            m_single = pop_single["modeled_metal_site_geometries"][0]
            self.assertEqual(m_single["member_atom_count"], 3)
            self.assertEqual(m_single["asu_member_atom_count"], 2)
            self.assertEqual(m_single["supplied_image_member_atom_count"], 1)
            img_member_single = [
                m for m in m_single["member_atoms"] if m["is_symmetry_image"]
            ][0]
            self.assertEqual(
                img_member_single["coordinates_xyz"], [5.0, 5.0, 3.0]
            )
            self.assertEqual(img_member_single["distance_a"], 2.0)
            self.assertEqual(
                m_single["local_b_factor_shell_4a"]["member_atom_count"], 4
            )
            self.assertEqual(
                m_single["local_b_factor_shell_4a"]["occupancy_denominator"],
                3.55,
            )
            self.assertIs(pop_single["special_position_merging_applied"], False)
            self.assertIs(pop_single["prefreeze_ready"], False)
            self.assertIsNone(pop_single["selected_identifier"])
            if p222_one_pop is None:
                p222_one_pop = pop_single
                p222_one_reg = reg_single

        assert p222_one_pop is not None and p222_one_reg is not None

        for pair_requests in ([req_a, req_b], [req_b, req_a]):
            p222_pair = _build_12_atom_collision_probe_stack(
                unit_cell=p222_cell,
                space_group_symbol="P 2 2 2",
                space_group_operations=p222_ops,
                image_requests=pair_requests,
            )
            # Coordinate-only transform derivation and replay remain valid for both orderings:
            self.assertEqual(p222_pair["sup_rec"]["supplied_image_count"], 2)
            for pair_img in p222_pair["sup_rec"]["supplied_images"]:
                self.assertEqual(pair_img["coordinates"], [5.0, 5.0, 3.0])
                self.assertEqual(
                    pair_img["translated_fractional_coordinates"],
                    [2.5, 2.5, 1.5],
                )
            verify_active_site_supplied_symmetry_images_record(
                p222_pair["sup_rec"],
                parent_model_bytes=p222_pair["pdb_bytes"],
                annotation_document=p222_pair["ann"],
                selection_document=p222_pair["sel_doc"],
                target_metadata_document=p222_pair["meta_doc"],
                symmetry_context_document=p222_pair["sym_doc"],
                supplied_images_document=p222_pair["sup_doc"],
            )
            _assert_all_population_registry_and_replay_routes_reject(
                p222_pair,
                valid_pop_template=p222_one_pop,
                valid_reg_template=p222_one_reg,
                expected_pattern=(
                    r"Unsupported same-parent supplied-image coordinate collision.*coincides with supplied image"
                ),
            )


if __name__ == "__main__":
    unittest.main()
