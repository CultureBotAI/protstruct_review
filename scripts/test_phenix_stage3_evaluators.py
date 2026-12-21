#!/usr/bin/env python3
"""Hermetic unit tests for Stage 3 reciprocal-space, heavy-atom bijection, and T05/covalent geometry evaluator contracts (U06 / U07 / Task 1579 items 1-4)."""

from __future__ import annotations

from collections.abc import Mapping
import copy
import importlib.metadata
import math
from pathlib import Path
import re
import struct
import sys
import types
from typing import Any
import unittest
from unittest import mock

import gemmi
import numpy as np

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from phenix_stage3_active_site import (  # noqa: E402
    INVENTORY_COMPLETENESS_UNASSESSED,
    INVENTORY_COMPLETENESS_VERIFIED_PDB,
    INVENTORY_SOURCE_MODE_SOURCE_ATTESTED,
    INVENTORY_SOURCE_MODE_VERIFIED_PDB,
    U11_PARENT_INVENTORY_POLICY_SHA256,
    build_source_attested_atom_inventory_record,
    derive_parent_atom_inventory_from_pdb_bytes,
)
from phenix_stage3_contracts import (  # noqa: E402
    REGISTRATION_STATUS,
    canonical_json_bytes,
    canonical_json_sha256,
    sha256_bytes,
)
from phenix_stage3_evaluators import (  # noqa: E402
    ACTIVE_WORK_PARTITION_ROLE,
    ALLOWED_COVALENT_METRIC_SPECS,
    BIN_DOMAIN_LAYOUT_STATUS_DECLARED_EXAMPLE,
    BIN_DOMAIN_LAYOUT_STATUS_UNASSESSED,
    BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE,
    BIN_DOMAIN_POLICY_STATUS_UNSELECTED,
    CHANNEL_GEMMI_BINWISE_RESCALED,
    CHANNEL_GEMMI_SFCALC_RAW_COMPANION,
    CHANNEL_PHENIX_MODEL_VS_DATA,
    COVALENT_CHANNEL_GEMMI_CLIBD_MON,
    COVALENT_CHANNEL_PHENIX_CDL,
    FLIP_CONFLICT_CRITERION_ID,
    FLIP_CONFLICT_EVIDENCE_STATE,
    FLIP_CONFLICT_POLICY_STATE,
    FLIP_CONFLICT_SHORT_ID,
    FULL_INVENTORY_7KEY_IDENTITY_FIELDS,
    GEMMI_BULK_SOLVENT_R_PROBE_ANGSTROM,
    GEMMI_BULK_SOLVENT_R_SHRINK_ANGSTROM,
    GEMMI_CLIBD_MON_ANGLE_RMSZ_SOURCE_FIELD,
    GEMMI_CLIBD_MON_BOND_RMSD_SOURCE_FIELD,
    GEMMI_CLIBD_MON_BOND_RMSZ_SOURCE_FIELD,
    GEMMI_POST_RESCALE_BIN_SPLITTING_RULE,
    GEMMI_POST_RESCALE_NBINS,
    GEMMI_WORK_FITTED_BINWISE_POST_RESCALE_RECEIPT_SCHEMA,
    HEAVY_ATOM_5KEY_IDENTITY_FIELDS,
    HEAVY_ATOM_5KEY_LIST_DIGEST_WRAPPER_KEY,
    HEAVY_ATOM_COMPARISON_TARGET_TASK_IDS,
    HEAVY_ATOM_CONFORMER_POLICY_ID,
    HEAVY_ATOM_POPULATION_BIJECTION_RECEIPT_SCHEMA,
    HEAVY_ATOM_POPULATION_PROJECTION_SCHEMA,
    HEAVY_ATOM_POPULATION_SCOPE_ALL_HEAVY,
    HEAVY_ATOM_POPULATION_SCOPE_NON_SOLVENT,
    MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE,
    MULTI_MODEL_HANDLING_POLICY_SINGLE_MODEL_DEFAULT,
    PHENIX_CDL_BOND_RMSD_SOURCE_FIELD,
    PROBE_PINNED_VERSION,
    PROBE_TOOL_NAME,
    RECIPROCAL_SPACE_CHANNEL_IDS,
    RECIPROCAL_SPACE_CHANNEL_PARTITION_RECEIPT_SCHEMA,
    RECIPROCAL_SPACE_EVALUATORS_CONTRACT_SCHEMA,
    RECIPROCAL_SPACE_EVALUATORS_VERIFY_RECEIPT_SCHEMA,
    RECIPROCAL_SPACE_SCATTERING_TABLE,
    RECIPROCAL_SPACE_SOURCE_OBSERVATIONS_SCHEMA,
    REDUCE_PINNED_FLAGS,
    REDUCE_PINNED_VERSION,
    REDUCE_TOOL_NAME,
    REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS,
    REQUIRED_T05_BRANCH_IDS,
    RESIDUE_COHERENT_ALTLOC_POLICY_STATUS_UNASSESSED,
    RESTRAINT_LIBRARY_CDL,
    RESTRAINT_LIBRARY_CLIBD_MON,
    RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS,
    T05_AND_COVALENT_GEOMETRY_CONTRACT_SCHEMA,
    T05_AND_COVALENT_GEOMETRY_VERIFY_RECEIPT_SCHEMA,
    T05_BRANCH_AS_OUTPUT_COORDINATES,
    T05_BRANCH_STANDARDIZED_REDUCE_PROBE,
    T05_CHANGED_PIPELINE_EVIDENCE_STATE,
    T05_CHANGED_PIPELINE_POLICY_STATE,
    T05_CLASHSCORE_FORMULA,
    T05_TRANSFORMATION_LINEAGE_STATUS_HASH_ONLY,
    T05_TRANSFORMATION_LINEAGE_STATUS_HEAVY_INVARIANT_VERIFIED,
    T16_AMINO_ACID_ALTLOC_STATUS_UNASSESSED,
    T16_AMINO_ACID_ALTLOC_STATUS_VERIFIED,
    T16_AMINO_ACID_HYDROGEN_CASE_STATUS_UNASSESSED,
    T16_AMINO_ACID_HYDROGEN_CASE_STATUS_VERIFIED,
    T16_BIOTITE_BSA_FORMULA,
    T16_BIOTITE_GET_STRUCTURE_DEFAULT_ALTLOC_POLICY,
    T16_BIOTITE_SASA_VERSION,
    T16_BSA_PISA_POPULATION_CONTRACT_SCHEMA,
    T16_CHAIN_SEQUENCE_INVENTORY_SCHEMA,
    T16_COMPARABILITY_STATUS_COMPARABLE,
    T16_COMPARABILITY_STATUS_POPULATION_MISMATCH,
    T16_CONFORMER_HANDLING_POLICY,
    T16_EVALUATION_IDS,
    T16_HEADLINE_INDEPENDENCE_DECLARED_ONLY,
    T16_HEADLINE_INDEPENDENCE_SOURCE_BOUND,
    T16_HEADLINE_SOURCE_BINDING_STATUS_BOUND,
    T16_HEADLINE_SOURCE_BINDING_STATUS_NONE,
    T16_HYDROGEN_ELEMENT_CASE_POLICY,
    T16_IDENTITY_SYMMETRY_OPERATOR,
    T16_INDEPENDENT_HEADLINE_SOURCE_SCHEMA,
    T16_INTERFACE_EVALUATOR_CONTRACT_SCHEMA,
    T16_INTERFACE_EVALUATOR_VERIFY_RECEIPT_SCHEMA,
    T16_INTERFACE_SELECTION_SCOPE_PROTEIN_ONLY,
    T16_MAPPING_SCOPE_EQUIVALENCE_CLASSES,
    T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE,
    T16_OBSERVED_SEQUENCE_ORDER_POLICY,
    T16_OVERFLOW_POLICY_RECORD_UNSUPPORTED,
    T16_OVERFLOW_POLICY_REJECT,
    T16_PERMUTATION_ENUMERATION_STATUS_COMPLETE,
    T16_PERMUTATION_ENUMERATION_STATUS_UNSUPPORTED_OVERFLOW,
    T16_PRE_EXECUTION_HEADLINE_AUTHORITY_REQUIREMENT,
    T16_RESIDUE_MEMBERSHIP_POLICY,
    T16_SASA_VDW_RADII_MODEL,
    T16_SOURCE_COMPLETENESS_UNASSESSED,
    T16_SOURCE_COMPLETENESS_VERIFIED_BYTES,
    T16_SYMMETRIC_MAPPING_HEADLINE_CONTRACT_SCHEMA,
    T16_SYNTHETIC_ARITHMETIC_INPUT_ORIGIN,
    T16_TASK_ID,
    T16_WHOLE_ASSEMBLY_COMPLETENESS_STATUS_UNASSESSED,
    U07_BLOCKED_UNRESOLVED_RESOLUTION_CODE,
    U10_STAGE2_STAGE3_GEOMETRY_PRODUCER_SELECTION_STATUS,
    UPSTREAM_GLOBAL_FIT_DOMAIN_VERIFICATION_STATUS,
    UPSTREAM_NATIVE_EXECUTION_PROOF_STATUS,
    _T16_BIOTITE_AA_RESNAME_CACHE,
    _build_default_channel_submissions_from_source,
    _heavy_atom_5key_list_digest,
    build_heavy_atom_population_projection,
    build_reciprocal_space_evaluator_contract,
    build_t05_and_covalent_geometry_evaluator_contract,
    build_t16_bsa_pisa_population_and_arithmetic_contract,
    build_t16_independent_headline_selection_source_record,
    build_t16_interface_and_assembly_evaluator_contract,
    build_t16_symmetric_mapping_and_headline_contract,
    compute_t16_expected_sequence_equivalent_mappings,
    derive_t16_chain_sequence_inventory,
    extract_mtz_reciprocal_source_observations,
    verify_gemmi_work_fitted_binwise_post_rescaling,
    verify_heavy_atom_population_bijection,
    verify_heavy_atom_population_projection_record,
    verify_reciprocal_channel_partition_and_source_binding,
    verify_reciprocal_space_evaluator_contract,
    verify_t05_and_covalent_geometry_evaluator_contract,
    verify_t16_bsa_pisa_population_and_arithmetic_contract,
    verify_t16_chain_sequence_inventory_record,
    verify_t16_independent_headline_selection_source_record,
    verify_t16_interface_and_assembly_evaluator_contract,
    verify_t16_symmetric_mapping_and_headline_contract,
)
from phenix_stage3_rsleep import (  # noqa: E402
    _hkl_list_digest,
    plan_rsleep_partition,
    transform_rsleep_mtz_derivative,
)


def _pad80(card: str) -> bytes:
    encoded = card.encode("ascii")
    if len(encoded) > 80:
        raise ValueError(f"MTZ header card exceeds 80 bytes: {card!r}")
    return encoded.ljust(80, b" ")


_SYMM_PART_RE = re.compile(r"[+-]?[XYZ](?:[+-](?:\d+/[1-9]\d*|\d+))?\Z")


def _format_op_for_mtz_symm(op: gemmi.Op) -> str:
    den = int(gemmi.Op.DEN)
    for row in op.rot:
        nonzero = [coeff for coeff in row if coeff != 0]
        if len(nonzero) != 1 or nonzero[0] not in (-den, den):
            raise ValueError(
                f"Unsupported rotation row {row!r} in {op.triplet()!r}"
            )
    formatted = "".join(op.triplet().split()).upper()
    components = formatted.split(",")
    if len(components) != 3 or any(
        _SYMM_PART_RE.fullmatch(part) is None for part in components
    ):
        raise ValueError(f"Unsupported SYMM triplet shape {formatted!r}")
    return formatted


def _normalize_gemmi_mtz_headers_for_t03(
    raw_mtz_bytes: bytes,
    sg: gemmi.SpaceGroup,
) -> bytes:
    header_offset = (struct.unpack("<i", raw_mtz_bytes[4:8])[0] - 1) * 4
    raw_cards = [
        raw_mtz_bytes[pos : pos + 80].decode("ascii").strip()
        for pos in range(header_offset, len(raw_mtz_bytes), 80)
    ]
    cards: list[str] = []
    for card in raw_cards:
        if card == "END":
            break
        if card:
            cards.append(card)

    ncol_card = next((c for c in cards if c.startswith("NCOL ")), None)
    if ncol_card is None:
        raise ValueError("Gemmi MTZ bytes lacked NCOL record.")
    cell_card = next((c for c in cards if c.startswith("CELL ")), None)
    if cell_card is None:
        raise ValueError("Gemmi MTZ bytes lacked CELL record.")
    cell_tokens = " ".join(cell_card.split()[1:])

    normalized_columns: list[str] = []
    col_datasets: list[str] = []
    for card in cards:
        if not card.startswith("COLUMN "):
            continue
        parts = card.split()
        if len(parts) == 4:
            _, label, ctype, ds_id = parts
            cmin, cmax = "0.0", "100.0"
        elif len(parts) >= 6:
            _, label, ctype, cmin, cmax, ds_id = parts[:6]
            if any(
                bad in cmin.upper() or bad in cmax.upper()
                for bad in ("NAN", "INF")
            ):
                cmin, cmax = "0.0", "100.0"
        else:
            raise ValueError(f"Unexpected COLUMN record shape: {card!r}")
        normalized_columns.append(
            f"COLUMN {label} {ctype} {cmin} {cmax} {ds_id}"
        )
        if ds_id not in col_datasets:
            col_datasets.append(ds_id)

    group_ops = sg.operations()
    nsym = len(group_ops)
    nsymp = len(group_ops.sym_ops)
    latt = sg.centring_type()
    sg_num = sg.number
    sg_hm = sg.hm
    pg_hm = sg.point_group_hm()
    syminf_card = f"SYMINF {nsym} {nsymp} {latt} {sg_num} '{sg_hm}' PG{pg_hm}"
    symm_cards = [f"SYMM {_format_op_for_mtz_symm(op)}" for op in group_ops]

    clean_cards: list[str] = [
        ncol_card,
        "VALM NAN",
        *normalized_columns,
        f"CELL {cell_tokens}",
        syminf_card,
        *symm_cards,
        "RESO 0.0001 0.5000",
        f"NDIF {len(col_datasets)}",
    ]
    for ds_id in col_datasets:
        clean_cards.append(f"PROJECT {ds_id} synthetic_proj_{ds_id}")
        clean_cards.append(f"CRYSTAL {ds_id} synthetic_xtal_{ds_id}")
        clean_cards.append(f"DATASET {ds_id} synthetic_{ds_id}")
        clean_cards.append(f"DCELL {ds_id} {cell_tokens}")
        clean_cards.append(f"DWAVEL {ds_id} 1.0000")
    clean_cards.append("END")

    return raw_mtz_bytes[:header_offset] + b"".join(_pad80(c) for c in clean_cards)


def build_gemmi_synthetic_mtz_bytes(
    *,
    work_rows: int = 1040,
    free_rows: int = 60,
    zero_f_work_rows: int = 2,
    negative_f_work_rows: int = 2,
    nan_f_padding_rows: int = 2,
    nonpositive_sigf_padding_rows: int = 2,
    f_label: str = "FOBS",
    sigf_label: str = "SIGFOBS",
    flag_label: str = "R-free-flags",
    free_flag_value: int = 0,
    work_flag_value: int = 1,
    spacegroup_name: str = "P 1",
    cell_params: tuple[float, float, float, float, float, float] = (
        40.0,
        50.0,
        60.0,
        90.0,
        90.0,
        90.0,
    ),
    add_extra_fom_column: bool = False,
) -> bytes:
    mtz = gemmi.Mtz(with_base=True)
    sg = gemmi.find_spacegroup_by_name(spacegroup_name)
    if sg is None:
        raise ValueError(f"Unknown space group {spacegroup_name!r}")
    mtz.spacegroup = sg
    mtz.set_cell_for_all(gemmi.UnitCell(*cell_params))
    ds = mtz.add_dataset("synthetic_xtal")
    mtz.add_column(f_label, "F", dataset_id=ds.id)
    mtz.add_column(sigf_label, "Q", dataset_id=ds.id)
    mtz.add_column(flag_label, "I", dataset_id=ds.id)
    if add_extra_fom_column:
        mtz.add_column("FOM", "W", dataset_id=ds.id)

    rows: list[list[float]] = []
    idx = 0

    def _next_positive_hkl() -> tuple[float, float, float]:
        nonlocal idx
        idx += 1
        h = float((idx % 17) + 1)
        k = float(((idx // 17) % 17) + 1)
        l_idx = float((idx // (17 * 17)) + 1)
        return h, k, l_idx

    def _append_row(
        h: float,
        k: float,
        l_idx: float,
        f_v: float,
        sig_v: float,
        fl_v: float,
    ) -> None:
        row = [h, k, l_idx, f_v, sig_v, fl_v]
        if add_extra_fom_column:
            row.append(0.85)
        rows.append(row)

    for i in range(free_rows):
        h, k, l_idx = _next_positive_hkl()
        _append_row(h, k, l_idx, 30.0 + float(i % 19), 1.25, float(free_flag_value))

    for j in range(work_rows):
        h, k, l_idx = _next_positive_hkl()
        if j < zero_f_work_rows:
            f_val = 0.0
        elif j < zero_f_work_rows + negative_f_work_rows:
            f_val = -2.5 - float(j)
        else:
            f_val = 45.0 + float(j % 29)
        _append_row(h, k, l_idx, f_val, 1.5, float(work_flag_value))

    for _ in range(nan_f_padding_rows):
        h, k, l_idx = _next_positive_hkl()
        _append_row(h, k, l_idx, float("nan"), float("nan"), float("nan"))

    for p in range(nonpositive_sigf_padding_rows):
        h, k, l_idx = _next_positive_hkl()
        bad_sigf = 0.0 if (p % 2 == 0) else -1.0
        _append_row(h, k, l_idx, 15.0, bad_sigf, float(work_flag_value))

    arr = np.asarray(rows, dtype=np.float32)
    mtz.set_data(arr)
    raw_bytes = bytes(mtz.write_to_bytes())
    return _normalize_gemmi_mtz_headers_for_t03(raw_bytes, sg)


def _assert_result_free_invariants(
    test_case: unittest.TestCase,
    receipt: dict[str, Any],
) -> None:
    test_case.assertEqual(receipt["registration_status"], REGISTRATION_STATUS)
    test_case.assertIs(receipt["held_out_enrolled"], False)
    test_case.assertIs(receipt["frozen_result_free"], False)
    test_case.assertIs(receipt["execution_authorized"], False)
    test_case.assertIs(receipt["outcomes_included"], False)
    test_case.assertIsNone(receipt["selected_identifier"])


def _make_bounded_partition_fixture() -> dict[str, Any]:
    """Build the Report 2531 item 1 bounded 4-HKL partition and source-observation fixture."""
    w1 = (1, 0, 0)
    w2 = (2, 0, 0)
    f1 = (3, 0, 0)
    s1 = (4, 0, 0)
    pre_work = [[1, 0, 0], [2, 0, 0], [4, 0, 0]]
    retained_work = [[1, 0, 0], [2, 0, 0]]
    free_hkls = [[3, 0, 0]]
    sleep_hkls = [[4, 0, 0]]
    obs_by_hkl = {
        w1: {
            "hkl": [1, 0, 0],
            "f_obs": 0.0,
            "sigf_obs": 1.25,
            "flag_value": 1,
            "inv_d2": 0.01,
            "d_spacing": 10.0,
        },
        w2: {
            "hkl": [2, 0, 0],
            "f_obs": -4.0,
            "sigf_obs": 1.5,
            "flag_value": 1,
            "inv_d2": 0.04,
            "d_spacing": 5.0,
        },
        f1: {
            "hkl": [3, 0, 0],
            "f_obs": 12.0,
            "sigf_obs": 1.0,
            "flag_value": 0,
            "inv_d2": 0.09,
            "d_spacing": 1.0 / 0.3,
        },
        s1: {
            "hkl": [4, 0, 0],
            "f_obs": 18.0,
            "sigf_obs": 2.0,
            "flag_value": 1,
            "inv_d2": 0.16,
            "d_spacing": 2.5,
        },
    }
    input_selectors = {
        "input_labels": ["FOBS", "SIGFOBS", "R-free-flags"],
        "f_label": "FOBS",
        "sigf_label": "SIGFOBS",
        "flag_label": "R-free-flags",
        "flag_values": [0, 1],
        "free_value": 0,
        "work_flag_values": [1],
    }
    crystallographic_context = {
        "cell_a_b_c_alpha_beta_gamma": [40.0, 50.0, 60.0, 90.0, 90.0, 90.0],
        "spacegroup_number": 1,
        "spacegroup_hm": "P 1",
    }
    parent_sha = "a" * 64
    base_channel_common = {
        "scattering_table": RECIPROCAL_SPACE_SCATTERING_TABLE,
        "equal_width_shells_claimed": False,
        "cross_tool_averaging_claimed": False,
        "runtime_output_parser_compatibility_status": (
            RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS
        ),
        "native_execution_verified": False,
        "upstream_global_fit_domain_verification_status": (
            UPSTREAM_GLOBAL_FIT_DOMAIN_VERIFICATION_STATUS
        ),
        "upstream_native_execution_proof_status": (
            UPSTREAM_NATIVE_EXECUTION_PROOF_STATUS
        ),
        "parent_mtz_sha256": parent_sha,
        "input_selectors": copy.deepcopy(input_selectors),
        "crystallographic_context": copy.deepcopy(crystallographic_context),
        "work_partition_role": ACTIVE_WORK_PARTITION_ROLE,
        "work_hkls": copy.deepcopy(retained_work),
        "free_hkls": copy.deepcopy(free_hkls),
        "sleep_hkls": copy.deepcopy(sleep_hkls),
        "source_observations_by_hkl": copy.deepcopy(obs_by_hkl),
    }
    channels = [
        {
            **copy.deepcopy(base_channel_common),
            "channel_id": CHANNEL_PHENIX_MODEL_VS_DATA,
            "tool_family": "phenix.model_vs_data",
            "oracle_family": "cctbx_phenix",
            "r_probe_angstrom": None,
            "r_shrink_angstrom": None,
            "terminal_estimator_role": "phenix_model_vs_data_native_scaling",
            "post_rescale_mode": "none_native_phenix_scaling",
            "terminal_fc_is_post_rescaled": False,
            "nbins": None,
            "bin_splitting_rule": None,
            "registry_gradeability_role": "primary_t06_oracle_of_record",
            "estimator_matched_benchmark_status": "not_applicable_primary_oracle",
        },
        {
            **copy.deepcopy(base_channel_common),
            "channel_id": CHANNEL_GEMMI_BINWISE_RESCALED,
            "tool_family": "gemmi_sfcalc_plus_gemmi_rfactor_binwise_scale",
            "oracle_family": "gemmi_independent_cross_check",
            "r_probe_angstrom": GEMMI_BULK_SOLVENT_R_PROBE_ANGSTROM,
            "r_shrink_angstrom": GEMMI_BULK_SOLVENT_R_SHRINK_ANGSTROM,
            "terminal_estimator_role": "20_equal_count_bin_work_only_post_rescale",
            "post_rescale_mode": (
                "20_equal_count_linear_reflection_count_bins_fit_on_retained_work_only"
            ),
            "terminal_fc_is_post_rescaled": True,
            "nbins": GEMMI_POST_RESCALE_NBINS,
            "bin_splitting_rule": GEMMI_POST_RESCALE_BIN_SPLITTING_RULE,
            "registry_gradeability_role": (
                "informational_pending_estimator_matched_benchmarks"
            ),
            "estimator_matched_benchmark_status": "unassessed",
        },
        {
            **copy.deepcopy(base_channel_common),
            "channel_id": CHANNEL_GEMMI_SFCALC_RAW_COMPANION,
            "tool_family": "gemmi_sfcalc_scale_to_direct_sum",
            "oracle_family": "gemmi_independent_cross_check",
            "r_probe_angstrom": GEMMI_BULK_SOLVENT_R_PROBE_ANGSTROM,
            "r_shrink_angstrom": GEMMI_BULK_SOLVENT_R_SHRINK_ANGSTROM,
            "terminal_estimator_role": "direct_summation_no_extra_bin_rescale",
            "post_rescale_mode": (
                "none_direct_summation_of_globally_scaled_sfcalc_fc"
            ),
            "terminal_fc_is_post_rescaled": False,
            "nbins": None,
            "bin_splitting_rule": None,
            "registry_gradeability_role": (
                "r_work_offset_benchmarked_under_registry_section_3_companion_diagnostic"
            ),
            "estimator_matched_benchmark_status": (
                "r_work_section3_envelope_only_r_free_r_sleep_unassessed"
            ),
        },
    ]
    return {
        "expected_pre_withholding_work_hkls": pre_work,
        "expected_retained_work_hkls": retained_work,
        "expected_free_hkls": free_hkls,
        "expected_sleep_hkls": sleep_hkls,
        "expected_source_observations_by_hkl": obs_by_hkl,
        "expected_input_selectors": input_selectors,
        "expected_crystallographic_context": crystallographic_context,
        "expected_parent_mtz_sha256": parent_sha,
        "channel_submissions": channels,
    }


class ReciprocalSpaceEvaluatorContractTests(unittest.TestCase):
    """Hermetic tests for Stage 3 reciprocal-space evaluator contracts (U06 / Task 1579 items 1-2)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.parent_mtz_bytes = build_gemmi_synthetic_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            zero_f_work_rows=2,
            negative_f_work_rows=2,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            add_extra_fom_column=True,
        )
        cls.parent_mtz_sha256 = sha256_bytes(cls.parent_mtz_bytes)
        cls.plan_receipt = plan_rsleep_partition(
            cls.parent_mtz_bytes,
            expected_parent_mtz_sha256=cls.parent_mtz_sha256,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=(0, 1),
            free_value=0,
            synthetic_fixture=True,
        )
        cls.transform_bundle = transform_rsleep_mtz_derivative(
            cls.parent_mtz_bytes,
            plan_receipt=cls.plan_receipt,
            expected_parent_mtz_sha256=cls.parent_mtz_sha256,
        )

    def test_full_three_channel_positive_parent_and_derivative_contracts(self) -> None:
        parent_bytes_before = bytes(self.parent_mtz_bytes)
        plan_before = copy.deepcopy(self.plan_receipt)

        source_obs = extract_mtz_reciprocal_source_observations(
            self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=(0, 1),
            free_value=0,
        )
        self.assertEqual(
            source_obs["schema"],
            RECIPROCAL_SPACE_SOURCE_OBSERVATIONS_SCHEMA,
        )
        _assert_result_free_invariants(self, source_obs)
        self.assertEqual(source_obs["counts"]["raw_rows"], 1104)
        self.assertEqual(source_obs["counts"]["eligible_rows"], 1100)
        self.assertEqual(source_obs["counts"]["pre_withholding_work_rows"], 1040)
        self.assertEqual(source_obs["counts"]["free_rows"], 60)
        self.assertEqual(source_obs["counts"]["excluded_or_padding_rows"], 4)
        self.assertEqual(source_obs["counts"]["zero_f_eligible_rows"], 2)
        self.assertEqual(source_obs["counts"]["negative_f_eligible_rows"], 2)

        intake_binding = {
            "free_flag_label": "R-free-flags",
            "valid_flag_set": [0, 1],
            "test_flag_value": 0,
        }
        raw_phenix_bytes = b"phenix.model_vs_data synthetic unparsed output"
        raw_gemmi_bytes = b"gemmi sfcalc synthetic unparsed output"
        artifact_bindings = {
            CHANNEL_PHENIX_MODEL_VS_DATA: {
                "raw_source_bytes": raw_phenix_bytes,
                "raw_source_sha256": sha256_bytes(raw_phenix_bytes),
                "declared_producer_command_or_role": "phenix.model_vs_data wk1995",
            },
            CHANNEL_GEMMI_BINWISE_RESCALED: {
                "raw_source_bytes": raw_gemmi_bytes,
                "raw_source_sha256": sha256_bytes(raw_gemmi_bytes),
                "declared_producer_command_or_role": (
                    "gemmi sfcalc --scale-to + gemmi_rfactor 20-bin work-only"
                ),
            },
            CHANNEL_GEMMI_SFCALC_RAW_COMPANION: {
                "raw_source_bytes": raw_gemmi_bytes,
                "raw_source_sha256": sha256_bytes(raw_gemmi_bytes),
                "declared_producer_command_or_role": (
                    "gemmi sfcalc --scale-to direct-sum companion"
                ),
            },
        }

        contract = build_reciprocal_space_evaluator_contract(
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            intake_flag_selector_binding=intake_binding,
            channel_artifact_bindings=artifact_bindings,
        )
        self.assertEqual(
            contract["schema"],
            RECIPROCAL_SPACE_EVALUATORS_CONTRACT_SCHEMA,
        )
        _assert_result_free_invariants(self, contract)
        self.assertIsNone(contract["derivative_mtz_binding"])
        self.assertIsNone(contract["bin_domain_declaration"])
        self.assertEqual(
            contract["gemmi_post_rescale_bin_domain_layout"][
                "bin_domain_layout_status"
            ],
            BIN_DOMAIN_LAYOUT_STATUS_UNASSESSED,
        )
        self.assertEqual(
            contract["gemmi_post_rescale_bin_domain_layout"][
                "bin_domain_policy_status"
            ],
            BIN_DOMAIN_POLICY_STATUS_UNSELECTED,
        )
        self.assertIs(
            contract["gemmi_post_rescale_bin_domain_layout"][
                "approved_study_freeze"
            ],
            False,
        )
        self.assertIsNone(
            contract["gemmi_post_rescale_bin_domain_layout"]["bin_slices"]
        )
        self.assertEqual(contract["counts"]["eligible_rows"], 1100)
        self.assertEqual(contract["counts"]["pre_withholding_work_rows"], 1040)
        self.assertEqual(contract["counts"]["retained_work_rows"], 988)
        self.assertEqual(contract["counts"]["free_rows"], 60)
        self.assertEqual(contract["counts"]["sleep_rows"], 52)
        self.assertEqual(contract["counts"]["zero_f_eligible_rows"], 2)
        self.assertEqual(contract["counts"]["negative_f_eligible_rows"], 2)
        self.assertEqual(
            [ch["channel_id"] for ch in contract["channels"]],
            list(RECIPROCAL_SPACE_CHANNEL_IDS),
        )

        verify_receipt = verify_reciprocal_space_evaluator_contract(
            canonical_json_bytes(contract),
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            channel_artifact_bindings=artifact_bindings,
        )
        self.assertEqual(
            verify_receipt["schema"],
            RECIPROCAL_SPACE_EVALUATORS_VERIFY_RECEIPT_SCHEMA,
        )
        _assert_result_free_invariants(self, verify_receipt)
        self.assertIs(verify_receipt["channel_submissions_override_verified"], False)
        self.assertIsNone(
            verify_receipt["channel_submissions_override_receipt_sha256"]
        )
        self.assertEqual(
            verify_receipt["fc_bundle_provenance_cross_check_status"],
            "unassessed",
        )

        deriv_contract = build_reciprocal_space_evaluator_contract(
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            transformation_manifest=self.transform_bundle["transformation_manifest"],
            common_analysis_derivative_bytes=self.transform_bundle[
                "common_analysis_derivative_bytes"
            ],
            hygiene_matched_pre_rsleep_control_bytes=self.transform_bundle[
                "hygiene_matched_pre_rsleep_control_bytes"
            ],
            intake_flag_selector_binding=intake_binding,
            bin_domain_declaration={
                "bin_domain_scope": (
                    "eligible_retained_work_free_sleep_in_parent_mtz_order"
                ),
            },
        )
        _assert_result_free_invariants(self, deriv_contract)
        self.assertIsNotNone(deriv_contract["derivative_mtz_binding"])
        self.assertEqual(
            deriv_contract["gemmi_post_rescale_bin_domain_layout"][
                "bin_domain_layout_status"
            ],
            BIN_DOMAIN_LAYOUT_STATUS_DECLARED_EXAMPLE,
        )
        self.assertEqual(
            deriv_contract["gemmi_post_rescale_bin_domain_layout"][
                "bin_domain_policy_status"
            ],
            BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE,
        )
        self.assertIs(
            deriv_contract["gemmi_post_rescale_bin_domain_layout"][
                "approved_study_freeze"
            ],
            False,
        )
        self.assertEqual(
            len(deriv_contract["gemmi_post_rescale_bin_domain_layout"]["bin_slices"]),
            20,
        )
        deriv_verify = verify_reciprocal_space_evaluator_contract(
            deriv_contract,
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            transformation_manifest=self.transform_bundle["transformation_manifest"],
            common_analysis_derivative_bytes=self.transform_bundle[
                "common_analysis_derivative_bytes"
            ],
            hygiene_matched_pre_rsleep_control_bytes=self.transform_bundle[
                "hygiene_matched_pre_rsleep_control_bytes"
            ],
        )
        _assert_result_free_invariants(self, deriv_verify)
        self.assertEqual(self.parent_mtz_bytes, parent_bytes_before)
        self.assertEqual(self.plan_receipt, plan_before)

    def test_bounded_partition_and_source_binding_positives_and_negatives(self) -> None:
        fx = _make_bounded_partition_fixture()
        fx_before = copy.deepcopy(fx)
        receipt = verify_reciprocal_channel_partition_and_source_binding(**fx)
        self.assertEqual(
            receipt["schema"],
            RECIPROCAL_SPACE_CHANNEL_PARTITION_RECEIPT_SCHEMA,
        )
        _assert_result_free_invariants(self, receipt)
        self.assertEqual(receipt["counts"]["retained_work_rows"], 2)
        self.assertEqual(receipt["counts"]["free_rows"], 1)
        self.assertEqual(receipt["counts"]["sleep_rows"], 1)
        self.assertEqual(receipt["counts"]["zero_f_eligible_rows"], 1)
        self.assertEqual(receipt["counts"]["negative_f_eligible_rows"], 1)
        self.assertEqual(fx, fx_before)

        # Missing or extra or averaged channels fail closed.
        fx_missing_ch = copy.deepcopy(fx)
        fx_missing_ch["channel_submissions"] = fx_missing_ch["channel_submissions"][:2]
        with self.assertRaisesRegex(
            ValueError,
            "channel_submissions must contain exactly 3",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_missing_ch)

        fx_avg = copy.deepcopy(fx)
        fx_avg["channel_submissions"][0]["cross_tool_averaging_claimed"] = True
        with self.assertRaisesRegex(
            ValueError,
            "cannot claim cross-tool averaging",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_avg)

        # Pre-withholding work supplied instead of retained_work_hkls fails closed.
        fx_pre_work = copy.deepcopy(fx)
        fx_pre_work["channel_submissions"][1]["work_hkls"] = copy.deepcopy(
            fx["expected_pre_withholding_work_hkls"]
        )
        with self.assertRaisesRegex(
            ValueError,
            "contaminates active work with R_sleep",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_pre_work)

        fx_bad_role = copy.deepcopy(fx)
        fx_bad_role["channel_submissions"][1]["work_partition_role"] = "work_hkls"
        with self.assertRaisesRegex(
            ValueError,
            "work_partition_role must be 'retained_work_hkls'",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_bad_role)

        # Same count but different HKL membership (w2 -> w3) fails closed even if all 3 channels agree.
        fx_swap_hkl = copy.deepcopy(fx)
        for ch in fx_swap_hkl["channel_submissions"]:
            ch["work_hkls"] = [[1, 0, 0], [5, 0, 0]]
        with self.assertRaisesRegex(
            ValueError,
            "work_hkls does not match expected_retained_work_hkls",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_swap_hkl)

        # #1533: Independent one-channel/one-partition same-count HKL substitutions across all
        # three channels and all three partitions (work, free, sleep) with disjoint replacement HKL.
        partition_replacements = (
            ("work_hkls", [[1, 0, 0], [9, 0, 0]], "expected_retained_work_hkls"),
            ("free_hkls", [[9, 0, 0]], "expected_free_hkls"),
            ("sleep_hkls", [[9, 0, 0]], "expected_sleep_hkls"),
        )
        for ch_idx, ch_id in enumerate(RECIPROCAL_SPACE_CHANNEL_IDS):
            for part_key, replacement_hkls, expected_label in partition_replacements:
                fx_one_sub = copy.deepcopy(fx)
                fx_one_sub["channel_submissions"][ch_idx][part_key] = copy.deepcopy(
                    replacement_hkls
                )
                with self.assertRaisesRegex(
                    ValueError,
                    rf"channel_submissions\[{re.escape(ch_id)}\]\.{part_key} "
                    rf"does not match {expected_label}",
                ):
                    verify_reciprocal_channel_partition_and_source_binding(
                        **fx_one_sub
                    )

        # Duplicate or fractional HKL key fails closed.
        fx_dup_hkl = copy.deepcopy(fx)
        fx_dup_hkl["channel_submissions"][0]["work_hkls"] = [[1, 0, 0], [1, 0, 0]]
        with self.assertRaisesRegex(ValueError, "contains duplicate HKL"):
            verify_reciprocal_channel_partition_and_source_binding(**fx_dup_hkl)

        fx_frac_hkl = copy.deepcopy(fx)
        fx_frac_hkl["channel_submissions"][0]["work_hkls"] = [[1.5, 0, 0], [2, 0, 0]]
        with self.assertRaisesRegex(ValueError, "must be a strict int"):
            verify_reciprocal_channel_partition_and_source_binding(**fx_frac_hkl)

        # Wrong scattering table, mask parameters, or equal-width shell claims fail closed.
        fx_bad_scat = copy.deepcopy(fx)
        fx_bad_scat["channel_submissions"][0]["scattering_table"] = "n_gaussian"
        with self.assertRaisesRegex(ValueError, "scattering_table must be 'wk1995'"):
            verify_reciprocal_channel_partition_and_source_binding(**fx_bad_scat)

        fx_bad_mask = copy.deepcopy(fx)
        fx_bad_mask["channel_submissions"][1]["r_probe_angstrom"] = 1.2
        with self.assertRaisesRegex(ValueError, "r_probe_angstrom must be 1.1"):
            verify_reciprocal_channel_partition_and_source_binding(**fx_bad_mask)

        fx_eq_width = copy.deepcopy(fx)
        fx_eq_width["channel_submissions"][1]["equal_width_shells_claimed"] = True
        with self.assertRaisesRegex(
            ValueError,
            "equal_width_shells_claimed must be False",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_eq_width)

        # Falsely promoted runtime/native/upstream fit statuses fail closed.
        fx_bad_runtime = copy.deepcopy(fx)
        fx_bad_runtime["channel_submissions"][0][
            "runtime_output_parser_compatibility_status"
        ] = "verified"
        with self.assertRaisesRegex(
            ValueError,
            "runtime_output_parser_compatibility_status must remain 'unassessed'",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_bad_runtime)

        fx_bad_native = copy.deepcopy(fx)
        fx_bad_native["channel_submissions"][1]["native_execution_verified"] = True
        with self.assertRaisesRegex(
            ValueError,
            "native_execution_verified must remain False",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_bad_native)

        fx_bad_up = copy.deepcopy(fx)
        fx_bad_up["channel_submissions"][1][
            "upstream_global_fit_domain_verification_status"
        ] = "verified"
        with self.assertRaisesRegex(
            ValueError,
            "upstream_global_fit_domain_verification_status must remain 'unassessed'",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_bad_up)

        # Same HKLs with altered F, SIGF, flag, IEEE word, context, or MTZ hash fail closed.
        fx_alt_f = copy.deepcopy(fx)
        fx_alt_f["channel_submissions"][2]["source_observations_by_hkl"][(1, 0, 0)][
            "f_obs"
        ] = 9.0
        with self.assertRaisesRegex(ValueError, "f_obs mismatch"):
            verify_reciprocal_channel_partition_and_source_binding(**fx_alt_f)

        fx_alt_sigf = copy.deepcopy(fx)
        fx_alt_sigf["channel_submissions"][2]["source_observations_by_hkl"][
            (2, 0, 0)
        ]["sigf_obs"] = 9.5
        with self.assertRaisesRegex(ValueError, "sigf_obs mismatch"):
            verify_reciprocal_channel_partition_and_source_binding(**fx_alt_sigf)

        fx_nonpos_sigf = copy.deepcopy(fx)
        fx_nonpos_sigf["channel_submissions"][2]["source_observations_by_hkl"][
            (2, 0, 0)
        ]["sigf_obs"] = 0.0
        with self.assertRaisesRegex(ValueError, "strictly positive"):
            verify_reciprocal_channel_partition_and_source_binding(**fx_nonpos_sigf)

        fx_alt_flag = copy.deepcopy(fx)
        fx_alt_flag["channel_submissions"][0]["source_observations_by_hkl"][
            (3, 0, 0)
        ]["flag_value"] = 1
        with self.assertRaisesRegex(ValueError, "flag_value mismatch"):
            verify_reciprocal_channel_partition_and_source_binding(**fx_alt_flag)

        # #1534: Fully word-pinned genuine positive control, word-only signed-zero (-0.0 vs +0.0)
        # f_word_hex mutation with unchanged numeric f_obs == 0.0, and valid-format wrong parent_mtz_sha256.
        fx_word_pinned = copy.deepcopy(fx)
        for hkl_k, obs_v in fx_word_pinned[
            "expected_source_observations_by_hkl"
        ].items():
            obs_v["f_word_hex"] = struct.pack("<f", float(obs_v["f_obs"])).hex()
            obs_v["sigf_word_hex"] = struct.pack(
                "<f", float(obs_v["sigf_obs"])
            ).hex()
            obs_v["flag_word_hex"] = struct.pack(
                "<f", float(obs_v["flag_value"])
            ).hex()
            for ch in fx_word_pinned["channel_submissions"]:
                ch["source_observations_by_hkl"][hkl_k] = copy.deepcopy(obs_v)
        word_pinned_rec = verify_reciprocal_channel_partition_and_source_binding(
            **fx_word_pinned
        )
        _assert_result_free_invariants(self, word_pinned_rec)

        fx_signed_zero_word = copy.deepcopy(fx_word_pinned)
        fx_signed_zero_word["channel_submissions"][2][
            "source_observations_by_hkl"
        ][(1, 0, 0)]["f_obs"] = 0.0
        fx_signed_zero_word["channel_submissions"][2][
            "source_observations_by_hkl"
        ][(1, 0, 0)]["f_word_hex"] = struct.pack("<f", -0.0).hex()
        with self.assertRaisesRegex(
            ValueError,
            r"source_observations_by_hkl\[\[1, 0, 0\]\]\.f_word_hex mismatch: "
            r"got '00000080', expected '00000000'",
        ):
            verify_reciprocal_channel_partition_and_source_binding(
                **fx_signed_zero_word
            )

        fx_bad_parent_sha = copy.deepcopy(fx_word_pinned)
        fx_bad_parent_sha["channel_submissions"][1]["parent_mtz_sha256"] = "b" * 64
        with self.assertRaisesRegex(
            ValueError,
            r"channel_submissions\[gemmi_wk1995_binwise_work_rescaled_20bins\]"
            r"\.parent_mtz_sha256 .* does not match expected_parent_mtz_sha256",
        ):
            verify_reciprocal_channel_partition_and_source_binding(
                **fx_bad_parent_sha
            )

        fx_alt_ctx = copy.deepcopy(fx)
        fx_alt_ctx["channel_submissions"][0]["crystallographic_context"][
            "spacegroup_number"
        ] = 4
        with self.assertRaisesRegex(
            ValueError,
            "crystallographic_context does not match",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_alt_ctx)

        fx_bad_intake = copy.deepcopy(fx)
        fx_bad_intake["intake_flag_selector_binding"] = {
            "free_flag_label": "R-free-flags",
            "valid_flag_set": [0, 1],
            "test_flag_value": 1,
        }
        with self.assertRaisesRegex(
            ValueError,
            "intake_flag_selector_binding.test_flag_value",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_bad_intake)

        # All-zero observed amplitude denominator in a partition fails closed.
        fx_zero_denom = copy.deepcopy(fx)
        fx_zero_denom["expected_source_observations_by_hkl"][(3, 0, 0)]["f_obs"] = 0.0
        for ch in fx_zero_denom["channel_submissions"]:
            ch["source_observations_by_hkl"][(3, 0, 0)]["f_obs"] = 0.0
        with self.assertRaisesRegex(
            ValueError,
            "zero or non-positive observed-amplitude denominator",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_zero_denom)

    def test_gemmi_work_fitted_binwise_post_rescaling_and_signed_claims_1529(
        self,
    ) -> None:
        # Report 2531 item 2 & #1535: work (Fobs, FC) = (2, 1), (6, 2) -> global scale 14/5 = 2.8,
        # per-bin scales [2, 3, 2.8, 2.8], and per-HKL post-rescaled FC [2, 6, 8.4, 11.2].
        w1, w2, f1, s1 = (1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0)
        bin_domain = [[1, 0, 0], [2, 0, 0], [3, 0, 0], [4, 0, 0]]
        obs = {
            w1: {"f_obs": 2.0, "sigf_obs": 1.0, "inv_d2": 0.01},
            w2: {"f_obs": 6.0, "sigf_obs": 1.0, "inv_d2": 0.02},
            f1: {"f_obs": 50.0, "sigf_obs": 1.0, "inv_d2": 0.03},
            s1: {"f_obs": 80.0, "sigf_obs": 1.0, "inv_d2": 0.04},
        }
        raw_fc = {w1: 1.0, w2: 2.0, f1: 3.0, s1: 4.0}

        res = verify_gemmi_work_fitted_binwise_post_rescaling(
            bin_domain_hkls_in_order=bin_domain,
            retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
            free_hkls=[[3, 0, 0]],
            sleep_hkls=[[4, 0, 0]],
            fit_hkls=[[1, 0, 0], [2, 0, 0]],
            observations_by_hkl=obs,
            raw_fc_by_hkl=raw_fc,
            companion_direct_sum_fc_by_hkl=raw_fc,
            expected_bin_domain_hkls_in_order=bin_domain,
        )
        self.assertEqual(
            res["schema"],
            GEMMI_WORK_FITTED_BINWISE_POST_RESCALE_RECEIPT_SCHEMA,
        )
        _assert_result_free_invariants(self, res)
        expected_global_scale = (2.0 * 1.0 + 6.0 * 2.0) / (1.0**2 + 2.0**2)
        expected_bin_scales_first4 = [
            (2.0 * 1.0) / (1.0**2),
            (6.0 * 2.0) / (2.0**2),
            expected_global_scale,
            expected_global_scale,
        ]
        expected_per_hkl_fc = [
            1.0 * expected_bin_scales_first4[0],
            2.0 * expected_bin_scales_first4[1],
            3.0 * expected_bin_scales_first4[2],
            4.0 * expected_bin_scales_first4[3],
        ]
        self.assertAlmostEqual(
            res["global_work_scale"],
            expected_global_scale,
            places=12,
        )
        self.assertEqual(res["global_work_scale"], expected_global_scale)
        self.assertEqual(res["empty_work_bin_ids"], [3, 4])
        self.assertIs(res["held_out_fobs_invariance_verified"], True)
        self.assertIs(res["post_rescale_modifies_fc"], True)
        self.assertIs(res["supplied_claimed_post_rescaled_fc_present"], False)
        self.assertEqual(
            res["terminal_evaluated_fc_source"],
            "recomputed_from_raw_fc_only_no_supplied_terminal_claim",
        )
        for idx_b, exp_s in enumerate(expected_bin_scales_first4):
            self.assertAlmostEqual(
                res["bins"][idx_b]["scale_factor"],
                exp_s,
                places=12,
            )
            self.assertEqual(res["bins"][idx_b]["scale_factor"], exp_s)
        actual_per_hkl_fc = [
            row["fc"] for row in res["post_rescaled_fc_by_hkl"]
        ]
        for got_fc, exp_fc in zip(actual_per_hkl_fc, expected_per_hkl_fc, strict=True):
            self.assertAlmostEqual(got_fc, exp_fc, places=12)
            self.assertEqual(got_fc, exp_fc)

        # Direct comparison after held-out (free/sleep) F_obs perturbation.
        obs_perturbed = copy.deepcopy(obs)
        obs_perturbed[f1]["f_obs"] = 999.25
        obs_perturbed[s1]["f_obs"] = -412.75
        res_perturbed = verify_gemmi_work_fitted_binwise_post_rescaling(
            bin_domain_hkls_in_order=bin_domain,
            retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
            free_hkls=[[3, 0, 0]],
            sleep_hkls=[[4, 0, 0]],
            fit_hkls=[[1, 0, 0], [2, 0, 0]],
            observations_by_hkl=obs_perturbed,
            raw_fc_by_hkl=raw_fc,
            companion_direct_sum_fc_by_hkl=raw_fc,
            expected_bin_domain_hkls_in_order=bin_domain,
        )
        self.assertEqual(
            res_perturbed["global_work_scale"],
            res["global_work_scale"],
        )
        self.assertEqual(res_perturbed["bins"], res["bins"])
        self.assertEqual(
            res_perturbed["post_rescaled_fc_by_hkl"],
            res["post_rescaled_fc_by_hkl"],
        )
        self.assertEqual(
            res_perturbed["post_rescaled_fc_sha256"],
            res["post_rescaled_fc_sha256"],
        )

        # #1529 & #1535 regression: admitted negative work F_obs = -1.0 with raw_fc = 1.0 yields
        # exact signed post-rescaled FC = [-1.0, -1.0, -1.0], plus a non-uniform signed case
        # with w1=(-2, 1) -> scale -2 and w2=(6, 2) -> scale +3, global scale +2 -> [-2, 6, 6, 8].
        neg_obs = {
            w1: {"f_obs": -1.0, "sigf_obs": 1.0, "inv_d2": 0.01},
            f1: {"f_obs": 5.0, "sigf_obs": 1.0, "inv_d2": 0.02},
            s1: {"f_obs": 7.0, "sigf_obs": 1.0, "inv_d2": 0.03},
        }
        neg_raw_fc = {w1: 1.0, f1: 1.0, s1: 1.0}
        neg_claimed_fc = {w1: -1.0, f1: -1.0, s1: -1.0}
        neg_res = verify_gemmi_work_fitted_binwise_post_rescaling(
            bin_domain_hkls_in_order=[[1, 0, 0], [3, 0, 0], [4, 0, 0]],
            retained_work_hkls=[[1, 0, 0]],
            free_hkls=[[3, 0, 0]],
            sleep_hkls=[[4, 0, 0]],
            fit_hkls=[[1, 0, 0]],
            observations_by_hkl=neg_obs,
            raw_fc_by_hkl=neg_raw_fc,
            companion_direct_sum_fc_by_hkl=neg_raw_fc,
            claimed_post_rescaled_fc_by_hkl=neg_claimed_fc,
            expected_bin_domain_hkls_in_order=[[1, 0, 0], [3, 0, 0], [4, 0, 0]],
        )
        self.assertAlmostEqual(neg_res["global_work_scale"], -1.0, places=12)
        self.assertEqual(
            [row["fc"] for row in neg_res["post_rescaled_fc_by_hkl"]],
            [-1.0, -1.0, -1.0],
        )

        nonuniform_neg_obs = {
            w1: {"f_obs": -2.0, "sigf_obs": 1.0, "inv_d2": 0.01},
            w2: {"f_obs": 6.0, "sigf_obs": 1.0, "inv_d2": 0.02},
            f1: {"f_obs": 50.0, "sigf_obs": 1.0, "inv_d2": 0.03},
            s1: {"f_obs": 80.0, "sigf_obs": 1.0, "inv_d2": 0.04},
        }
        nonuniform_claimed = {w1: -2.0, w2: 6.0, f1: 6.0, s1: 8.0}
        nonuniform_res = verify_gemmi_work_fitted_binwise_post_rescaling(
            bin_domain_hkls_in_order=bin_domain,
            retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
            free_hkls=[[3, 0, 0]],
            sleep_hkls=[[4, 0, 0]],
            fit_hkls=[[1, 0, 0], [2, 0, 0]],
            observations_by_hkl=nonuniform_neg_obs,
            raw_fc_by_hkl=raw_fc,
            companion_direct_sum_fc_by_hkl=raw_fc,
            claimed_post_rescaled_fc_by_hkl=nonuniform_claimed,
            expected_bin_domain_hkls_in_order=bin_domain,
        )
        self.assertEqual(nonuniform_res["global_work_scale"], 2.0)
        self.assertEqual(
            [b["scale_factor"] for b in nonuniform_res["bins"][:4]],
            [-2.0, 3.0, 2.0, 2.0],
        )
        self.assertEqual(
            [row["fc"] for row in nonuniform_res["post_rescaled_fc_by_hkl"]],
            [-2.0, 6.0, 6.0, 8.0],
        )

        # Raw FC and companion direct-sum FC still reject negative values.
        with self.assertRaisesRegex(ValueError, "must be >= 0.0"):
            verify_gemmi_work_fitted_binwise_post_rescaling(
                bin_domain_hkls_in_order=[[1, 0, 0], [3, 0, 0], [4, 0, 0]],
                retained_work_hkls=[[1, 0, 0]],
                free_hkls=[[3, 0, 0]],
                sleep_hkls=[[4, 0, 0]],
                fit_hkls=[[1, 0, 0]],
                observations_by_hkl=neg_obs,
                raw_fc_by_hkl={w1: -1.0, f1: 1.0, s1: 1.0},
            )

        # Free or sleep contamination in fit_hkls or global_fallback_fit_hkls fails closed.
        with self.assertRaisesRegex(
            ValueError,
            "fit_hkls contains forbidden R_free contamination",
        ):
            verify_gemmi_work_fitted_binwise_post_rescaling(
                bin_domain_hkls_in_order=bin_domain,
                retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
                free_hkls=[[3, 0, 0]],
                sleep_hkls=[[4, 0, 0]],
                fit_hkls=[[1, 0, 0], [2, 0, 0], [3, 0, 0]],
                observations_by_hkl=obs,
                raw_fc_by_hkl=raw_fc,
            )

        with self.assertRaisesRegex(
            ValueError,
            "fit_hkls contains forbidden R_sleep contamination",
        ):
            verify_gemmi_work_fitted_binwise_post_rescaling(
                bin_domain_hkls_in_order=bin_domain,
                retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
                free_hkls=[[3, 0, 0]],
                sleep_hkls=[[4, 0, 0]],
                fit_hkls=[[1, 0, 0], [2, 0, 0], [4, 0, 0]],
                observations_by_hkl=obs,
                raw_fc_by_hkl=raw_fc,
            )

        with self.assertRaisesRegex(
            ValueError,
            "global_fallback_fit_hkls contains forbidden R_sleep contamination",
        ):
            verify_gemmi_work_fitted_binwise_post_rescaling(
                bin_domain_hkls_in_order=bin_domain,
                retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
                free_hkls=[[3, 0, 0]],
                sleep_hkls=[[4, 0, 0]],
                fit_hkls=[[1, 0, 0], [2, 0, 0]],
                global_fallback_fit_hkls=[[1, 0, 0], [2, 0, 0], [4, 0, 0]],
                observations_by_hkl=obs,
                raw_fc_by_hkl=raw_fc,
            )

        # Non-finite FC or subset FC fails closed.
        bad_fc = dict(raw_fc)
        bad_fc[w2] = float("nan")
        with self.assertRaisesRegex(ValueError, "must be finite"):
            verify_gemmi_work_fitted_binwise_post_rescaling(
                bin_domain_hkls_in_order=bin_domain,
                retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
                free_hkls=[[3, 0, 0]],
                sleep_hkls=[[4, 0, 0]],
                fit_hkls=[[1, 0, 0], [2, 0, 0]],
                observations_by_hkl=obs,
                raw_fc_by_hkl=bad_fc,
            )

        subset_fc = {w1: 1.0, w2: 2.0, f1: 3.0}
        with self.assertRaisesRegex(
            ValueError,
            "raw_fc_by_hkl keys must match eligible HKLs",
        ):
            verify_gemmi_work_fitted_binwise_post_rescaling(
                bin_domain_hkls_in_order=bin_domain,
                retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
                free_hkls=[[3, 0, 0]],
                sleep_hkls=[[4, 0, 0]],
                fit_hkls=[[1, 0, 0], [2, 0, 0]],
                observations_by_hkl=obs,
                raw_fc_by_hkl=subset_fc,
            )

        # Unbound s2 ties fail closed when expected_bin_domain_hkls_in_order is None.
        tied_obs = copy.deepcopy(obs)
        tied_obs[w2]["inv_d2"] = tied_obs[w1]["inv_d2"]
        with self.assertRaisesRegex(ValueError, "contains tied s2"):
            verify_gemmi_work_fitted_binwise_post_rescaling(
                bin_domain_hkls_in_order=bin_domain,
                retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
                free_hkls=[[3, 0, 0]],
                sleep_hkls=[[4, 0, 0]],
                fit_hkls=[[1, 0, 0], [2, 0, 0]],
                observations_by_hkl=tied_obs,
                raw_fc_by_hkl=raw_fc,
                expected_bin_domain_hkls_in_order=None,
            )

    def test_filed_1527_fc_modification_flag_and_gemmi_cross_channel_relabeling(
        self,
    ) -> None:
        fx = _make_bounded_partition_fixture()
        sha_a = "1" * 64
        sha_b = "2" * 64

        # Valid shared upstream raw FC (A) with post-rescaled terminal (B) on binwise channel
        # and raw companion (A -> A) passes.
        fx_valid = copy.deepcopy(fx)
        fx_valid["channel_submissions"][1]["fc_provenance"] = {
            "upstream_raw_fc_sha256": sha_a,
            "terminal_evaluated_fc_sha256": sha_b,
            "terminal_fc_is_post_rescaled": True,
            "post_rescale_modifies_fc": True,
        }
        fx_valid["channel_submissions"][2]["fc_provenance"] = {
            "upstream_raw_fc_sha256": sha_a,
            "terminal_evaluated_fc_sha256": sha_a,
            "terminal_fc_is_post_rescaled": False,
            "post_rescale_modifies_fc": False,
        }
        valid_rec = verify_reciprocal_channel_partition_and_source_binding(**fx_valid)
        self.assertEqual(
            valid_rec["gemmi_cross_channel_fc_provenance_status"],
            "verified_shared_upstream_raw_fc",
        )

        # #1527 attack: binwise upstream A / terminal B with modifies=False and raw upstream B / terminal B.
        fx_relabel_false = copy.deepcopy(fx_valid)
        fx_relabel_false["channel_submissions"][1]["fc_provenance"][
            "post_rescale_modifies_fc"
        ] = False
        fx_relabel_false["channel_submissions"][2]["fc_provenance"] = {
            "upstream_raw_fc_sha256": sha_b,
            "terminal_evaluated_fc_sha256": sha_b,
            "terminal_fc_is_post_rescaled": False,
            "post_rescale_modifies_fc": False,
        }
        with self.assertRaisesRegex(
            ValueError,
            "contradicts stream digest comparison",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_relabel_false)

        # #1527 attack variant: binwise upstream A / terminal B with modifies=True,
        # but raw companion sets upstream B / terminal B to masquerade post-rescaled B as raw.
        fx_mismatch_up = copy.deepcopy(fx_valid)
        fx_mismatch_up["channel_submissions"][2]["fc_provenance"] = {
            "upstream_raw_fc_sha256": sha_b,
            "terminal_evaluated_fc_sha256": sha_b,
            "terminal_fc_is_post_rescaled": False,
            "post_rescale_modifies_fc": False,
        }
        with self.assertRaisesRegex(
            ValueError,
            "Gemmi channels must share a common upstream_raw_fc_sha256",
        ):
            verify_reciprocal_channel_partition_and_source_binding(**fx_mismatch_up)

        # Non-rescaled channel claiming post_rescale_modifies_fc=True fails closed.
        fx_nonrescaled_mod = copy.deepcopy(fx_valid)
        fx_nonrescaled_mod["channel_submissions"][2]["fc_provenance"][
            "post_rescale_modifies_fc"
        ] = True
        with self.assertRaisesRegex(
            ValueError,
            "cannot claim post_rescale_modifies_fc=True on a non-post-rescaled channel",
        ):
            verify_reciprocal_channel_partition_and_source_binding(
                **fx_nonrescaled_mod
            )

    def test_filed_1528_override_receipt_binding_and_fc_bundle_cross_check(
        self,
    ) -> None:
        source_obs = extract_mtz_reciprocal_source_observations(
            self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=(0, 1),
            free_value=0,
        )
        obs_by_hkl = {
            (int(e["hkl"][0]), int(e["hkl"][1]), int(e["hkl"][2])): e
            for e in source_obs["eligible_observations"]
        }
        sorted_hkls = sorted(obs_by_hkl)
        raw_fc_by_hkl = {
            hkl: 20.0 + float(idx % 13) for idx, hkl in enumerate(sorted_hkls)
        }
        independent_raw_fc_sha256 = canonical_json_sha256(
            {
                "fc_series": [
                    {"hkl": [h, k, l_idx], "fc": float(raw_fc_by_hkl[(h, k, l_idx)])}
                    for h, k, l_idx in sorted_hkls
                ]
            }
        )

        post_rescale_rec = verify_gemmi_work_fitted_binwise_post_rescaling(
            bin_domain_hkls_in_order=source_obs["eligible_hkls_in_source_order"],
            retained_work_hkls=self.plan_receipt["retained_work_hkls"],
            free_hkls=self.plan_receipt["free_hkls"],
            sleep_hkls=self.plan_receipt["sleep_hkls"],
            fit_hkls=self.plan_receipt["retained_work_hkls"],
            observations_by_hkl=obs_by_hkl,
            raw_fc_by_hkl=raw_fc_by_hkl,
            companion_direct_sum_fc_by_hkl=raw_fc_by_hkl,
            expected_bin_domain_hkls_in_order=source_obs[
                "eligible_hkls_in_source_order"
            ],
        )
        self.assertEqual(
            post_rescale_rec["upstream_raw_fc_sha256"],
            independent_raw_fc_sha256,
        )

        exact_claimed_fc_by_hkl = {
            (int(r["hkl"][0]), int(r["hkl"][1]), int(r["hkl"][2])): float(r["fc"])
            for r in post_rescale_rec["post_rescaled_fc_by_hkl"]
        }
        exact_claim_rec = verify_gemmi_work_fitted_binwise_post_rescaling(
            bin_domain_hkls_in_order=source_obs["eligible_hkls_in_source_order"],
            retained_work_hkls=self.plan_receipt["retained_work_hkls"],
            free_hkls=self.plan_receipt["free_hkls"],
            sleep_hkls=self.plan_receipt["sleep_hkls"],
            fit_hkls=self.plan_receipt["retained_work_hkls"],
            observations_by_hkl=obs_by_hkl,
            raw_fc_by_hkl=raw_fc_by_hkl,
            companion_direct_sum_fc_by_hkl=raw_fc_by_hkl,
            claimed_post_rescaled_fc_by_hkl=exact_claimed_fc_by_hkl,
            expected_bin_domain_hkls_in_order=source_obs[
                "eligible_hkls_in_source_order"
            ],
        )
        self.assertIs(
            exact_claim_rec["claimed_post_rescaled_fc_exact_match_with_recomputed"],
            True,
        )

        # Task 2778 (#1528 item 1): near-equal terminal FC stream one representable float step
        # from recomputed FC has its own distinct stream digest and receipt.
        near_claimed_fc_by_hkl = dict(exact_claimed_fc_by_hkl)
        first_hkl = sorted_hkls[0]
        near_claimed_fc_by_hkl[first_hkl] = math.nextafter(
            exact_claimed_fc_by_hkl[first_hkl],
            math.inf,
        )
        independent_near_claimed_sha256 = canonical_json_sha256(
            {
                "fc_series": [
                    {
                        "hkl": [h, k, l_idx],
                        "fc": float(near_claimed_fc_by_hkl[(h, k, l_idx)]),
                    }
                    for h, k, l_idx in sorted_hkls
                ]
            }
        )
        self.assertNotEqual(
            independent_near_claimed_sha256,
            post_rescale_rec["post_rescaled_fc_sha256"],
        )
        near_claim_rec = verify_gemmi_work_fitted_binwise_post_rescaling(
            bin_domain_hkls_in_order=source_obs["eligible_hkls_in_source_order"],
            retained_work_hkls=self.plan_receipt["retained_work_hkls"],
            free_hkls=self.plan_receipt["free_hkls"],
            sleep_hkls=self.plan_receipt["sleep_hkls"],
            fit_hkls=self.plan_receipt["retained_work_hkls"],
            observations_by_hkl=obs_by_hkl,
            raw_fc_by_hkl=raw_fc_by_hkl,
            companion_direct_sum_fc_by_hkl=raw_fc_by_hkl,
            claimed_post_rescaled_fc_by_hkl=near_claimed_fc_by_hkl,
            expected_bin_domain_hkls_in_order=source_obs[
                "eligible_hkls_in_source_order"
            ],
        )
        self.assertIs(
            near_claim_rec["supplied_claimed_post_rescaled_fc_present"],
            True,
        )
        self.assertIs(
            near_claim_rec["claimed_post_rescaled_fc_exact_match_with_recomputed"],
            False,
        )
        self.assertEqual(
            near_claim_rec["claimed_post_rescaled_fc_sha256"],
            independent_near_claimed_sha256,
        )
        self.assertEqual(
            near_claim_rec["terminal_evaluated_fc_sha256"],
            independent_near_claimed_sha256,
        )
        self.assertEqual(
            near_claim_rec["post_rescaled_fc_sha256"],
            post_rescale_rec["post_rescaled_fc_sha256"],
        )
        self.assertNotEqual(
            near_claim_rec["post_rescale_receipt_sha256"],
            exact_claim_rec["post_rescale_receipt_sha256"],
        )
        self.assertNotEqual(
            near_claim_rec["post_rescale_receipt_sha256"],
            post_rescale_rec["post_rescale_receipt_sha256"],
        )

        contract = build_reciprocal_space_evaluator_contract(
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            bin_domain_declaration={
                "bin_domain_scope": (
                    "eligible_retained_work_free_sleep_in_parent_mtz_order"
                ),
            },
        )
        base_verify = verify_reciprocal_space_evaluator_contract(
            contract,
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
        )

        override_subs = _build_default_channel_submissions_from_source(
            verified_plan=self.plan_receipt,
            source_obs_receipt=source_obs,
            channel_artifact_bindings=None,
        )
        override_subs[1]["fc_provenance"] = {
            "upstream_raw_fc_sha256": independent_raw_fc_sha256,
            "terminal_evaluated_fc_sha256": post_rescale_rec["post_rescaled_fc_sha256"],
            "terminal_fc_is_post_rescaled": True,
            "post_rescale_modifies_fc": True,
        }
        override_subs[2]["fc_provenance"] = {
            "upstream_raw_fc_sha256": independent_raw_fc_sha256,
            "terminal_evaluated_fc_sha256": independent_raw_fc_sha256,
            "terminal_fc_is_post_rescaled": False,
            "post_rescale_modifies_fc": False,
        }

        override_verify = verify_reciprocal_space_evaluator_contract(
            contract,
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            channel_submissions_override=override_subs,
            gemmi_post_rescale_fc_bundle={
                "raw_fc_by_hkl": raw_fc_by_hkl,
                "companion_direct_sum_fc_by_hkl": raw_fc_by_hkl,
                "claimed_post_rescaled_fc_by_hkl": exact_claimed_fc_by_hkl,
            },
        )
        self.assertIs(override_verify["channel_submissions_override_verified"], True)
        self.assertIsNotNone(
            override_verify["channel_submissions_override_receipt_sha256"]
        )
        self.assertNotEqual(
            override_verify["channel_partition_receipt_sha256"],
            base_verify["channel_partition_receipt_sha256"],
        )
        self.assertNotEqual(
            override_verify["verification_receipt_sha256"],
            base_verify["verification_receipt_sha256"],
        )
        self.assertEqual(
            override_verify["fc_bundle_joined_gemmi_channel_ids"],
            [CHANNEL_GEMMI_BINWISE_RESCALED, CHANNEL_GEMMI_SFCALC_RAW_COMPANION],
        )
        self.assertEqual(
            override_verify["gemmi_cross_channel_fc_provenance_status"],
            "verified_shared_upstream_raw_fc",
        )
        self.assertEqual(
            override_verify["fc_bundle_provenance_cross_check_status"],
            "verified_against_recomputed_fc_bundle",
        )

        # Near-equal claimed terminal stream with its own matching digest passes and differs in receipt.
        near_override_subs = copy.deepcopy(override_subs)
        near_override_subs[1]["fc_provenance"][
            "terminal_evaluated_fc_sha256"
        ] = independent_near_claimed_sha256
        near_verify = verify_reciprocal_space_evaluator_contract(
            contract,
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            channel_submissions_override=near_override_subs,
            gemmi_post_rescale_fc_bundle={
                "raw_fc_by_hkl": raw_fc_by_hkl,
                "companion_direct_sum_fc_by_hkl": raw_fc_by_hkl,
                "claimed_post_rescaled_fc_by_hkl": near_claimed_fc_by_hkl,
            },
        )
        self.assertNotEqual(
            near_verify["verification_receipt_sha256"],
            override_verify["verification_receipt_sha256"],
        )

        # Same near-equal claimed terminal stream paired with the recomputed digest fails closed.
        with self.assertRaisesRegex(
            ValueError,
            "disagrees with gemmi_post_rescale_fc_bundle terminal_evaluated_fc_sha256",
        ):
            verify_reciprocal_space_evaluator_contract(
                contract,
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
                channel_submissions_override=override_subs,
                gemmi_post_rescale_fc_bundle={
                    "raw_fc_by_hkl": raw_fc_by_hkl,
                    "companion_direct_sum_fc_by_hkl": raw_fc_by_hkl,
                    "claimed_post_rescaled_fc_by_hkl": near_claimed_fc_by_hkl,
                },
            )

        # Task 2778 (#1528 item 2): none / raw-only / post-only channel joins have truthful partial/unassessed statuses.
        none_verify = verify_reciprocal_space_evaluator_contract(
            contract,
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            gemmi_post_rescale_fc_bundle={"raw_fc_by_hkl": raw_fc_by_hkl},
        )
        self.assertEqual(none_verify["fc_bundle_joined_gemmi_channel_ids"], [])
        self.assertEqual(
            none_verify["gemmi_cross_channel_fc_provenance_status"],
            "unassessed",
        )
        self.assertEqual(
            none_verify["fc_bundle_provenance_cross_check_status"],
            "bundle_verified_channel_fc_provenance_unassessed",
        )

        raw_only_subs = _build_default_channel_submissions_from_source(
            verified_plan=self.plan_receipt,
            source_obs_receipt=source_obs,
            channel_artifact_bindings=None,
        )
        raw_only_subs[2]["fc_provenance"] = copy.deepcopy(
            override_subs[2]["fc_provenance"]
        )
        raw_only_verify = verify_reciprocal_space_evaluator_contract(
            contract,
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            channel_submissions_override=raw_only_subs,
            gemmi_post_rescale_fc_bundle={"raw_fc_by_hkl": raw_fc_by_hkl},
        )
        self.assertEqual(
            raw_only_verify["fc_bundle_joined_gemmi_channel_ids"],
            [CHANNEL_GEMMI_SFCALC_RAW_COMPANION],
        )
        self.assertEqual(
            raw_only_verify["gemmi_cross_channel_fc_provenance_status"],
            "partial_raw_companion_only_cross_channel_unassessed",
        )
        self.assertEqual(
            raw_only_verify["fc_bundle_provenance_cross_check_status"],
            "partial_raw_companion_channel_only_joined_to_fc_bundle",
        )

        post_only_subs = _build_default_channel_submissions_from_source(
            verified_plan=self.plan_receipt,
            source_obs_receipt=source_obs,
            channel_artifact_bindings=None,
        )
        post_only_subs[1]["fc_provenance"] = copy.deepcopy(
            override_subs[1]["fc_provenance"]
        )
        post_only_verify = verify_reciprocal_space_evaluator_contract(
            contract,
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            channel_submissions_override=post_only_subs,
            gemmi_post_rescale_fc_bundle={"raw_fc_by_hkl": raw_fc_by_hkl},
        )
        self.assertEqual(
            post_only_verify["fc_bundle_joined_gemmi_channel_ids"],
            [CHANNEL_GEMMI_BINWISE_RESCALED],
        )
        self.assertEqual(
            post_only_verify["gemmi_cross_channel_fc_provenance_status"],
            "partial_post_rescaled_only_cross_channel_unassessed",
        )
        self.assertEqual(
            post_only_verify["fc_bundle_provenance_cross_check_status"],
            "partial_post_rescaled_channel_only_joined_to_fc_bundle",
        )

        # Unrelated/contradictory FC provenance in channel_submissions_override beside a valid FC bundle fails closed.
        bad_override_subs = copy.deepcopy(override_subs)
        bad_override_subs[1]["fc_provenance"]["upstream_raw_fc_sha256"] = "3" * 64
        bad_override_subs[2]["fc_provenance"]["upstream_raw_fc_sha256"] = "3" * 64
        bad_override_subs[2]["fc_provenance"][
            "terminal_evaluated_fc_sha256"
        ] = "3" * 64
        with self.assertRaisesRegex(
            ValueError,
            "disagrees with recomputed gemmi_post_rescale_fc_bundle upstream_raw_fc_sha256",
        ):
            verify_reciprocal_space_evaluator_contract(
                contract,
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
                channel_submissions_override=bad_override_subs,
                gemmi_post_rescale_fc_bundle={"raw_fc_by_hkl": raw_fc_by_hkl},
            )

    def test_filed_1530_bin_domain_policy_status_and_promotion_rejection(self) -> None:
        # Default contract has unselected/unassessed bin domain; passing an FC bundle without
        # an explicit bin domain declaration fails closed.
        unselected_contract = build_reciprocal_space_evaluator_contract(
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
        )
        source_obs = extract_mtz_reciprocal_source_observations(
            self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=(0, 1),
            free_value=0,
        )
        raw_fc_by_hkl = {
            (int(e["hkl"][0]), int(e["hkl"][1]), int(e["hkl"][2])): 25.0
            for e in source_obs["eligible_observations"]
        }
        with self.assertRaisesRegex(
            ValueError,
            "contract_receipt has no bin_domain_declaration",
        ):
            verify_reciprocal_space_evaluator_contract(
                unselected_contract,
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
                gemmi_post_rescale_fc_bundle={"raw_fc_by_hkl": raw_fc_by_hkl},
            )

        # Task 2778 (#1530 item 3): valid normalized declaration replay and explicit unapproved
        # declaration with matching bin_domain_hkls_in_order_sha256 pass; contradictory or
        # malformed external bin_domain_hkls_in_order_sha256 fails closed.
        expected_order_sha = _hkl_list_digest(
            source_obs["eligible_hkls_in_source_order"]
        )
        declared_contract = build_reciprocal_space_evaluator_contract(
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            bin_domain_declaration={
                "bin_domain_scope": (
                    "eligible_retained_work_free_sleep_in_parent_mtz_order"
                ),
                "bin_domain_hkls_in_order_sha256": expected_order_sha,
            },
        )
        replayed_declared = verify_reciprocal_space_evaluator_contract(
            declared_contract,
            plan_receipt=self.plan_receipt,
            parent_mtz_bytes=self.parent_mtz_bytes,
            expected_parent_mtz_sha256=self.parent_mtz_sha256,
            bin_domain_declaration=declared_contract["bin_domain_declaration"],
        )
        _assert_result_free_invariants(self, replayed_declared)

        with self.assertRaisesRegex(
            ValueError,
            "bin_domain_hkls_in_order_sha256 .* does not match resolved",
        ):
            build_reciprocal_space_evaluator_contract(
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
                bin_domain_declaration={
                    "bin_domain_scope": (
                        "eligible_retained_work_free_sleep_in_parent_mtz_order"
                    ),
                    "bin_domain_hkls_in_order_sha256": "0" * 64,
                },
            )

        with self.assertRaisesRegex(
            ValueError,
            "bin_domain_hkls_in_order_sha256 .* does not match resolved",
        ):
            verify_reciprocal_space_evaluator_contract(
                declared_contract,
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
                bin_domain_declaration={
                    "bin_domain_scope": (
                        "eligible_retained_work_free_sleep_in_parent_mtz_order"
                    ),
                    "bin_domain_hkls_in_order_sha256": "0" * 64,
                },
            )

        with self.assertRaisesRegex(
            ValueError,
            "must be a 64-character lowercase hex SHA-256 digest",
        ):
            verify_reciprocal_space_evaluator_contract(
                declared_contract,
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
                bin_domain_declaration={
                    "bin_domain_scope": (
                        "eligible_retained_work_free_sleep_in_parent_mtz_order"
                    ),
                    "bin_domain_hkls_in_order_sha256": "not-a-sha256",
                },
            )

        with self.assertRaisesRegex(
            ValueError,
            "disagrees with contract bin_domain_declaration.bin_domain_hkls_in_order_sha256",
        ):
            verify_reciprocal_space_evaluator_contract(
                declared_contract,
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
                gemmi_post_rescale_fc_bundle={
                    "raw_fc_by_hkl": raw_fc_by_hkl,
                    "bin_domain_hkls_in_order_sha256": "0" * 64,
                },
            )

        # Reject caller attempts to promote bin_domain_policy_status or approved_study_freeze.
        with self.assertRaisesRegex(
            ValueError,
            "approved_study_freeze must be False",
        ):
            build_reciprocal_space_evaluator_contract(
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
                bin_domain_declaration={
                    "bin_domain_scope": (
                        "eligible_retained_work_free_sleep_in_parent_mtz_order"
                    ),
                    "approved_study_freeze": True,
                },
            )

        with self.assertRaisesRegex(
            ValueError,
            "bin_domain_policy_status must be 'implementation_example_not_approved_study_freeze'",
        ):
            build_reciprocal_space_evaluator_contract(
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
                bin_domain_declaration={
                    "bin_domain_scope": (
                        "eligible_retained_work_free_sleep_in_parent_mtz_order"
                    ),
                    "bin_domain_policy_status": "approved",
                },
            )

        with self.assertRaisesRegex(
            ValueError,
            "bin_domain_scope must be one of",
        ):
            build_reciprocal_space_evaluator_contract(
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
                bin_domain_declaration={
                    "bin_domain_scope": "equal_width_shells_20bins",
                },
            )

        # Even if a caller mutates contract_receipt and recomputes contract_receipt_sha256,
        # verification fails closed.
        forged_contract = copy.deepcopy(unselected_contract)
        forged_contract["gemmi_post_rescale_bin_domain_layout"][
            "approved_study_freeze"
        ] = True
        without_sha = {
            k: v
            for k, v in forged_contract.items()
            if k != "contract_receipt_sha256"
        }
        forged_contract["contract_receipt_sha256"] = canonical_json_sha256(
            without_sha
        )
        with self.assertRaisesRegex(
            ValueError,
            "approved_study_freeze must be False",
        ):
            verify_reciprocal_space_evaluator_contract(
                forged_contract,
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
            )

        # #1532: Rehashed counts / observation_digests mutations on contract_receipt pass
        # initial flag and self-digest checks and reach authoritative rebuild rejection.
        forged_counts_contract = copy.deepcopy(unselected_contract)
        forged_counts_contract["counts"]["zero_f_eligible_rows"] = 999
        forged_counts_without_sha = {
            k: v
            for k, v in forged_counts_contract.items()
            if k != "contract_receipt_sha256"
        }
        forged_counts_contract["contract_receipt_sha256"] = (
            canonical_json_sha256(forged_counts_without_sha)
        )
        with self.assertRaisesRegex(
            ValueError,
            "contract_receipt content does not match authoritative rebuilt contract",
        ):
            verify_reciprocal_space_evaluator_contract(
                forged_counts_contract,
                plan_receipt=self.plan_receipt,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
            )

        # #1532: Count- and disjointness-preserving retained_work_hkls / sleep_hkls swap
        # in plan_receipt (with rehashed digests) reaches deterministic-plan replay.
        forged_plan = copy.deepcopy(self.plan_receipt)
        shell0 = forged_plan["shells"][0]
        swapped_sleep_hkl = list(shell0["sleep_hkls"][0])
        swapped_retained_hkl = list(shell0["retained_work_hkls"][0])
        shell0["sleep_hkls"][0] = swapped_retained_hkl
        shell0["sleep_hkls"].sort()
        shell0["retained_work_hkls"][0] = swapped_sleep_hkl
        shell0["retained_work_hkls"].sort()
        forged_plan["sleep_hkls"].remove(swapped_sleep_hkl)
        forged_plan["sleep_hkls"].append(swapped_retained_hkl)
        forged_plan["sleep_hkls"].sort()
        forged_plan["retained_work_hkls"].remove(swapped_retained_hkl)
        forged_plan["retained_work_hkls"].append(swapped_sleep_hkl)
        forged_plan["retained_work_hkls"].sort()
        forged_plan["hkl_set_digests"]["sleep_hkls_sha256"] = _hkl_list_digest(
            forged_plan["sleep_hkls"]
        )
        forged_plan["hkl_set_digests"]["retained_work_hkls_sha256"] = (
            _hkl_list_digest(forged_plan["retained_work_hkls"])
        )
        forged_plan_without_sha = {
            k: v
            for k, v in forged_plan.items()
            if k != "plan_receipt_sha256"
        }
        forged_plan["plan_receipt_sha256"] = canonical_json_sha256(
            forged_plan_without_sha
        )
        with self.assertRaisesRegex(
            ValueError,
            "plan_receipt.sleep_hkls does not match deterministic replanning from parent_mtz_bytes",
        ):
            verify_reciprocal_space_evaluator_contract(
                unselected_contract,
                plan_receipt=forged_plan,
                parent_mtz_bytes=self.parent_mtz_bytes,
                expected_parent_mtz_sha256=self.parent_mtz_sha256,
            )

    def test_exact_companion_stream_identity_and_signed_zero_rejection_1528(
        self,
    ) -> None:
        w1, w2, f1, s1 = (1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0)
        bin_domain = [[1, 0, 0], [2, 0, 0], [3, 0, 0], [4, 0, 0]]
        obs = {
            w1: {"f_obs": 2.0, "sigf_obs": 1.0, "inv_d2": 0.01},
            w2: {"f_obs": 6.0, "sigf_obs": 1.0, "inv_d2": 0.02},
            f1: {"f_obs": 50.0, "sigf_obs": 1.0, "inv_d2": 0.03},
            s1: {"f_obs": 80.0, "sigf_obs": 1.0, "inv_d2": 0.04},
        }
        raw_plus_zero = {w1: 0.0, w2: 2.0, f1: 3.0, s1: 4.0}
        comp_minus_zero = {w1: -0.0, w2: 2.0, f1: 3.0, s1: 4.0}

        expected_plus_zero_sha = canonical_json_sha256(
            {
                "fc_series": [
                    {"hkl": [1, 0, 0], "fc": 0.0},
                    {"hkl": [2, 0, 0], "fc": 2.0},
                    {"hkl": [3, 0, 0], "fc": 3.0},
                    {"hkl": [4, 0, 0], "fc": 4.0},
                ]
            }
        )
        expected_minus_zero_sha = canonical_json_sha256(
            {
                "fc_series": [
                    {"hkl": [1, 0, 0], "fc": -0.0},
                    {"hkl": [2, 0, 0], "fc": 2.0},
                    {"hkl": [3, 0, 0], "fc": 3.0},
                    {"hkl": [4, 0, 0], "fc": 4.0},
                ]
            }
        )
        self.assertNotEqual(expected_plus_zero_sha, expected_minus_zero_sha)

        omitted_comp_rec = verify_gemmi_work_fitted_binwise_post_rescaling(
            bin_domain_hkls_in_order=bin_domain,
            retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
            free_hkls=[[3, 0, 0]],
            sleep_hkls=[[4, 0, 0]],
            fit_hkls=[[1, 0, 0], [2, 0, 0]],
            observations_by_hkl=obs,
            raw_fc_by_hkl=raw_plus_zero,
            companion_direct_sum_fc_by_hkl=None,
            expected_bin_domain_hkls_in_order=bin_domain,
        )
        self.assertIs(
            omitted_comp_rec["supplied_companion_direct_sum_fc_present"],
            False,
        )
        self.assertEqual(
            omitted_comp_rec["companion_direct_sum_fc_source"],
            "unassessed",
        )
        self.assertIsNone(omitted_comp_rec["companion_direct_sum_fc_sha256"])
        self.assertIsNone(omitted_comp_rec["companion_direct_sum_fc_by_hkl"])

        plus_both_rec = verify_gemmi_work_fitted_binwise_post_rescaling(
            bin_domain_hkls_in_order=bin_domain,
            retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
            free_hkls=[[3, 0, 0]],
            sleep_hkls=[[4, 0, 0]],
            fit_hkls=[[1, 0, 0], [2, 0, 0]],
            observations_by_hkl=obs,
            raw_fc_by_hkl=raw_plus_zero,
            companion_direct_sum_fc_by_hkl=dict(raw_plus_zero),
            expected_bin_domain_hkls_in_order=bin_domain,
        )
        self.assertIs(
            plus_both_rec["supplied_companion_direct_sum_fc_present"],
            True,
        )
        self.assertEqual(
            plus_both_rec["companion_direct_sum_fc_source"],
            "supplied_companion_direct_sum_fc_verified_exact_digest",
        )
        self.assertEqual(
            plus_both_rec["companion_direct_sum_fc_sha256"],
            expected_plus_zero_sha,
        )
        self.assertNotEqual(
            plus_both_rec["post_rescale_receipt_sha256"],
            omitted_comp_rec["post_rescale_receipt_sha256"],
        )

        # raw +0.0 vs companion -0.0 rejects at exact canonical stream digest guard.
        with self.assertRaisesRegex(
            ValueError,
            "companion_direct_sum_fc_by_hkl canonical stream digest .* differs from raw_fc_by_hkl canonical stream digest",
        ):
            verify_gemmi_work_fitted_binwise_post_rescaling(
                bin_domain_hkls_in_order=bin_domain,
                retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
                free_hkls=[[3, 0, 0]],
                sleep_hkls=[[4, 0, 0]],
                fit_hkls=[[1, 0, 0], [2, 0, 0]],
                observations_by_hkl=obs,
                raw_fc_by_hkl=raw_plus_zero,
                companion_direct_sum_fc_by_hkl=comp_minus_zero,
                expected_bin_domain_hkls_in_order=bin_domain,
            )

        # Both raw and companion with same signed-zero form (-0.0 in both) accepts.
        minus_both_rec = verify_gemmi_work_fitted_binwise_post_rescaling(
            bin_domain_hkls_in_order=bin_domain,
            retained_work_hkls=[[1, 0, 0], [2, 0, 0]],
            free_hkls=[[3, 0, 0]],
            sleep_hkls=[[4, 0, 0]],
            fit_hkls=[[1, 0, 0], [2, 0, 0]],
            observations_by_hkl=obs,
            raw_fc_by_hkl=comp_minus_zero,
            companion_direct_sum_fc_by_hkl=dict(comp_minus_zero),
            expected_bin_domain_hkls_in_order=bin_domain,
        )
        self.assertEqual(
            minus_both_rec["upstream_raw_fc_sha256"],
            expected_minus_zero_sha,
        )
        self.assertEqual(
            minus_both_rec["companion_direct_sum_fc_sha256"],
            expected_minus_zero_sha,
        )
        self.assertNotEqual(
            minus_both_rec["post_rescale_receipt_sha256"],
            plus_both_rec["post_rescale_receipt_sha256"],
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


def _build_positive_12_atom_pdb_bytes(*, coord_shift: float = 0.0) -> bytes:
    """Build an owned 12-atom PDB (5 ALA + TER + 6 LIG + 1 ZN)."""
    lines = [
        _pdb_line(
            record_type="ATOM",
            serial=1,
            atom_name="N",
            resname="ALA",
            chain_id="A",
            resseq=10,
            x=1.250 + coord_shift,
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
            x=2.350 + coord_shift,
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
            x=3.100 + coord_shift,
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
            x=2.600 + coord_shift,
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
            x=2.950 + coord_shift,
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
            x=10.100 + coord_shift,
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
            x=11.500 + coord_shift,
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
            x=12.200 + coord_shift,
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
            x=11.500 + coord_shift,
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
            x=10.100 + coord_shift,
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
            x=9.400 + coord_shift,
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
            x=5.000 + coord_shift,
            y=5.000,
            z=5.000,
            occupancy=1.00,
            b_iso=43.65,
            element="ZN",
        ),
        "END",
    ]
    return ("\n".join(lines) + "\n").encode("ascii")


def _build_12_atom_with_solvent_pdb_bytes(
    *,
    water_resseqs: tuple[int, ...],
    coord_shift: float = 0.0,
) -> bytes:
    """Build the 12-atom non-solvent model plus explicit HOH water HETATM records."""
    base_lines = (
        _build_positive_12_atom_pdb_bytes(coord_shift=coord_shift)
        .decode("ascii")
        .splitlines()[:-1]
    )
    serial = 14
    for w_resseq in water_resseqs:
        base_lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name="O",
                resname="HOH",
                chain_id="A",
                resseq=w_resseq,
                x=15.0 + float(w_resseq) * 0.1,
                y=16.0,
                z=17.0,
                occupancy=1.00,
                b_iso=25.00,
                element="O",
            )
        )
        serial += 1
    base_lines.append("END")
    return ("\n".join(base_lines) + "\n").encode("ascii")


class HeavyAtomPopulationEvaluatorsTest(unittest.TestCase):
    """Hermetic tests for U07 heavy-atom comparison population builder and bijection verifier."""

    def test_08_heavy_atom_population_projection_and_bijection_positive(self) -> None:
        ref_pdb = _build_positive_12_atom_pdb_bytes(coord_shift=0.0)
        cand_pdb = _build_positive_12_atom_pdb_bytes(coord_shift=0.125)

        expected_12_5keys = [
            ["A", 10, "", "ALA", "C"],
            ["A", 10, "", "ALA", "CA"],
            ["A", 10, "", "ALA", "CB"],
            ["A", 10, "", "ALA", "N"],
            ["A", 10, "", "ALA", "O"],
            ["A", 101, "", "LIG", "C1"],
            ["A", 101, "", "LIG", "C2"],
            ["A", 101, "", "LIG", "C3"],
            ["A", 101, "", "LIG", "N4"],
            ["A", 101, "", "LIG", "O5"],
            ["A", 101, "", "LIG", "S6"],
            ["A", 201, "", "ZN", "ZN"],
        ]
        expected_12_7keys = [
            [1, "A", 10, "", "ALA", "C", ""],
            [1, "A", 10, "", "ALA", "CA", ""],
            [1, "A", 10, "", "ALA", "CB", ""],
            [1, "A", 10, "", "ALA", "N", ""],
            [1, "A", 10, "", "ALA", "O", ""],
            [1, "A", 101, "", "LIG", "C1", ""],
            [1, "A", 101, "", "LIG", "C2", ""],
            [1, "A", 101, "", "LIG", "C3", ""],
            [1, "A", 101, "", "LIG", "N4", ""],
            [1, "A", 101, "", "LIG", "O5", ""],
            [1, "A", 101, "", "LIG", "S6", ""],
            [1, "A", 201, "", "ZN", "ZN", ""],
        ]
        expected_12_pos6 = [
            [1, "A", 10, "", "ALA", "C"],
            [1, "A", 10, "", "ALA", "CA"],
            [1, "A", 10, "", "ALA", "CB"],
            [1, "A", 10, "", "ALA", "N"],
            [1, "A", 10, "", "ALA", "O"],
            [1, "A", 101, "", "LIG", "C1"],
            [1, "A", 101, "", "LIG", "C2"],
            [1, "A", 101, "", "LIG", "C3"],
            [1, "A", 101, "", "LIG", "N4"],
            [1, "A", 101, "", "LIG", "O5"],
            [1, "A", 101, "", "LIG", "S6"],
            [1, "A", 201, "", "ZN", "ZN"],
        ]

        ref_proj = build_heavy_atom_population_projection(
            model_bytes=ref_pdb,
            model_role="reference",
        )
        _assert_result_free_invariants(self, ref_proj)
        self.assertEqual(
            ref_proj["schema"],
            HEAVY_ATOM_POPULATION_PROJECTION_SCHEMA,
        )
        self.assertEqual(
            ref_proj["conformer_policy_id"],
            HEAVY_ATOM_CONFORMER_POLICY_ID,
        )
        self.assertEqual(
            ref_proj["target_task_ids"],
            list(HEAVY_ATOM_COMPARISON_TARGET_TASK_IDS),
        )
        self.assertEqual(
            ref_proj["identity_key_5_fields"],
            list(HEAVY_ATOM_5KEY_IDENTITY_FIELDS),
        )
        self.assertEqual(
            ref_proj["inventory_key_7_fields"],
            list(FULL_INVENTORY_7KEY_IDENTITY_FIELDS),
        )
        self.assertEqual(
            ref_proj["key_list_digest_wrapper_key"],
            HEAVY_ATOM_5KEY_LIST_DIGEST_WRAPPER_KEY,
        )
        self.assertEqual(
            ref_proj["inventory_source_mode"],
            INVENTORY_SOURCE_MODE_VERIFIED_PDB,
        )
        self.assertEqual(
            ref_proj["inventory_completeness_status"],
            INVENTORY_COMPLETENESS_VERIFIED_PDB,
        )
        self.assertIs(ref_proj["parent_bytes_verified"], True)
        self.assertIs(ref_proj["completeness_claim_prohibited"], False)
        self.assertIs(ref_proj["population_completeness_verified"], True)
        self.assertIs(ref_proj["bijection_completeness_eligible"], True)
        self.assertEqual(
            ref_proj["multi_model_handling_policy"],
            MULTI_MODEL_HANDLING_POLICY_SINGLE_MODEL_DEFAULT,
        )
        self.assertEqual(
            ref_proj["population_scope"],
            HEAVY_ATOM_POPULATION_SCOPE_NON_SOLVENT,
        )
        self.assertEqual(
            ref_proj["residue_coherent_altloc_policy_status"],
            RESIDUE_COHERENT_ALTLOC_POLICY_STATUS_UNASSESSED,
        )
        self.assertIs(ref_proj["residue_conformer_coherence_verified"], False)
        self.assertIs(ref_proj["trial_coordinate_rmsd_computed"], False)
        self.assertIs(ref_proj["native_execution_verified"], False)

        self.assertEqual(ref_proj["counts"]["compared_heavy_atoms"], 12)
        self.assertEqual(
            ref_proj["compared_heavy_atom_5keys"],
            expected_12_5keys,
        )
        self.assertEqual(
            ref_proj["non_solvent_primary_5keys"],
            expected_12_5keys,
        )
        self.assertEqual(
            ref_proj["all_primary_5keys"],
            expected_12_5keys,
        )
        self.assertEqual(
            ref_proj["solvent_primary_5keys"],
            [],
        )
        self.assertEqual(
            [
                atom_entry["comparison_key_5"]
                for atom_entry in ref_proj["compared_heavy_atoms"]
            ],
            expected_12_5keys,
        )
        self.assertEqual(
            [
                atom_entry["selected_inventory_key_7"]
                for atom_entry in ref_proj["compared_heavy_atoms"]
            ],
            expected_12_7keys,
        )
        self.assertEqual(
            [
                atom_entry["atom_identity_without_altloc"]
                for atom_entry in ref_proj["compared_heavy_atoms"]
            ],
            expected_12_pos6,
        )
        self.assertEqual(
            ref_proj["compared_heavy_atom_5keys_sha256"],
            canonical_json_sha256(
                {
                    HEAVY_ATOM_5KEY_LIST_DIGEST_WRAPPER_KEY: expected_12_5keys
                }
            ),
        )
        self.assertEqual(
            ref_proj["compared_heavy_atom_5keys_sha256"],
            _heavy_atom_5key_list_digest(expected_12_5keys),
        )
        for atom_entry in ref_proj["compared_heavy_atoms"]:
            self.assertEqual(
                atom_entry["coordinates"],
                [atom_entry["x"], atom_entry["y"], atom_entry["z"]],
            )
            self.assertEqual(atom_entry["selection_reason"], "single_conformer")
            self.assertEqual(atom_entry["tied_max_occupancy_altlocs"], [""])
            self.assertEqual(
                atom_entry["selected_occupancy"],
                atom_entry["occupancy"],
            )

        reverified_ref = verify_heavy_atom_population_projection_record(
            ref_proj,
            model_bytes=ref_pdb,
        )
        _assert_result_free_invariants(self, reverified_ref)
        self.assertEqual(reverified_ref, ref_proj)

        bijection = verify_heavy_atom_population_bijection(
            reference_model_bytes=ref_pdb,
            candidate_model_bytes=cand_pdb,
            reference_projection=ref_proj,
        )
        _assert_result_free_invariants(self, bijection)
        self.assertEqual(
            bijection["schema"],
            HEAVY_ATOM_POPULATION_BIJECTION_RECEIPT_SCHEMA,
        )
        self.assertIs(bijection["bijection_verified"], True)
        self.assertEqual(bijection["counts"]["matched_compared_heavy_atoms"], 12)
        self.assertEqual(
            bijection["matched_compared_heavy_atom_5keys"],
            expected_12_5keys,
        )
        self.assertEqual(
            [
                pair["comparison_key_5"]
                for pair in bijection["matched_atom_pair_manifest"]
            ],
            expected_12_5keys,
        )
        self.assertEqual(
            [
                pair["reference_selected_inventory_key_7"]
                for pair in bijection["matched_atom_pair_manifest"]
            ],
            expected_12_7keys,
        )
        self.assertEqual(
            [
                pair["candidate_selected_inventory_key_7"]
                for pair in bijection["matched_atom_pair_manifest"]
            ],
            expected_12_7keys,
        )
        self.assertEqual(
            bijection["counts"][
                "primary_altloc_switches_between_reference_and_candidate"
            ],
            0,
        )
        self.assertIs(
            bijection["residue_conformer_coherence_verified"],
            False,
        )
        self.assertIs(bijection["trial_coordinate_rmsd_computed"], False)
        self.assertIs(bijection["native_execution_verified"], False)

        # Solvent inventory tracking: reference has HOH 301 & 302; candidate has HOH 301 & 303.
        ref_solv_pdb = _build_12_atom_with_solvent_pdb_bytes(
            water_resseqs=(301, 302),
            coord_shift=0.0,
        )
        cand_solv_pdb = _build_12_atom_with_solvent_pdb_bytes(
            water_resseqs=(301, 303),
            coord_shift=0.1,
        )
        solv_bijection = verify_heavy_atom_population_bijection(
            reference_model_bytes=ref_solv_pdb,
            candidate_model_bytes=cand_solv_pdb,
            allow_solvent_inventory_changes=True,
        )
        _assert_result_free_invariants(self, solv_bijection)
        self.assertEqual(
            solv_bijection["counts"]["matched_compared_heavy_atoms"],
            12,
        )
        self.assertIs(
            solv_bijection["solvent_inventory_diff"][
                "solvent_inventory_identical"
            ],
            False,
        )
        self.assertEqual(
            solv_bijection["solvent_inventory_diff"]["retained_solvent_5keys"],
            [["A", 301, "", "HOH", "O"]],
        )
        self.assertEqual(
            solv_bijection["solvent_inventory_diff"]["removed_solvent_5keys"],
            [["A", 302, "", "HOH", "O"]],
        )
        self.assertEqual(
            solv_bijection["solvent_inventory_diff"]["added_solvent_5keys"],
            [["A", 303, "", "HOH", "O"]],
        )
        with self.subTest("solvent_change_disallowed"):
            with self.assertRaisesRegex(
                ValueError,
                "Solvent heavy-atom inventory changed while allow_solvent_inventory_changes=False",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_solv_pdb,
                    candidate_model_bytes=cand_solv_pdb,
                    allow_solvent_inventory_changes=False,
                )
        with self.subTest("solvent_change_in_all_heavy_scope"):
            with self.assertRaisesRegex(
                ValueError,
                "Heavy-atom 5-key population bijection failed without silent intersection",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_solv_pdb,
                    candidate_model_bytes=cand_solv_pdb,
                    population_scope=HEAVY_ATOM_POPULATION_SCOPE_ALL_HEAVY,
                )

        # Insertion code preservation: (chain="A", resseq=10, icode="") vs (chain="A", resseq=10, icode="A").
        icode_ref_pdb = (
            "\n".join(
                [
                    _pdb_line(
                        record_type="ATOM",
                        serial=1,
                        atom_name="CA",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        icode="",
                        x=1.0,
                        y=2.0,
                        z=3.0,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=2,
                        atom_name="CA",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        icode="A",
                        x=4.0,
                        y=5.0,
                        z=6.0,
                        element="C",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        icode_cand_ok = (
            "\n".join(
                [
                    _pdb_line(
                        record_type="ATOM",
                        serial=1,
                        atom_name="CA",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        icode="",
                        x=1.1,
                        y=2.1,
                        z=3.1,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=2,
                        atom_name="CA",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        icode="A",
                        x=4.1,
                        y=5.1,
                        z=6.1,
                        element="C",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        icode_bij = verify_heavy_atom_population_bijection(
            reference_model_bytes=icode_ref_pdb,
            candidate_model_bytes=icode_cand_ok,
        )
        self.assertEqual(
            icode_bij["matched_compared_heavy_atom_5keys"],
            [
                ["A", 10, "", "ALA", "CA"],
                ["A", 10, "A", "ALA", "CA"],
            ],
        )
        icode_cand_missing = (
            "\n".join(
                [
                    _pdb_line(
                        record_type="ATOM",
                        serial=1,
                        atom_name="CA",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        icode="",
                        x=1.1,
                        y=2.1,
                        z=3.1,
                        element="C",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        with self.subTest("icode_omission_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "Heavy-atom 5-key population bijection failed without silent intersection",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=icode_ref_pdb,
                    candidate_model_bytes=icode_cand_missing,
                )

    def test_09_heavy_atom_h_d_exclusion_and_u07_conformer_rules(self) -> None:
        # 1. H and D exclusion + unique max occupancy + exact tie broken to 'A'
        ref_disordered_pdb = (
            "\n".join(
                [
                    # Unique max occupancy: A=0.40, B=0.60 -> selects B
                    _pdb_line(
                        record_type="ATOM",
                        serial=1,
                        atom_name="CA",
                        altloc="A",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=1.0,
                        y=2.0,
                        z=3.0,
                        occupancy=0.40,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=2,
                        atom_name="CA",
                        altloc="B",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=1.5,
                        y=2.5,
                        z=3.5,
                        occupancy=0.60,
                        element="C",
                    ),
                    # Exact max occupancy tie with 'A': A=0.50, B=0.50 -> selects A
                    _pdb_line(
                        record_type="ATOM",
                        serial=3,
                        atom_name="CB",
                        altloc="A",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=2.0,
                        y=3.0,
                        z=4.0,
                        occupancy=0.50,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=4,
                        atom_name="CB",
                        altloc="B",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=2.5,
                        y=3.5,
                        z=4.5,
                        occupancy=0.50,
                        element="C",
                    ),
                    # Hydrogen and deuterium atoms (must be excluded from heavy-atom comparison)
                    _pdb_line(
                        record_type="ATOM",
                        serial=5,
                        atom_name="H",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=0.5,
                        y=1.5,
                        z=2.5,
                        occupancy=1.00,
                        element="H",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=6,
                        atom_name="DA",
                        altloc="A",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=0.6,
                        y=1.6,
                        z=2.6,
                        occupancy=0.70,
                        element="D",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=7,
                        atom_name="DA",
                        altloc="B",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=0.7,
                        y=1.7,
                        z=2.7,
                        occupancy=0.30,
                        element="D",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")

        proj = build_heavy_atom_population_projection(
            model_bytes=ref_disordered_pdb,
            model_role="reference",
        )
        _assert_result_free_invariants(self, proj)
        self.assertEqual(proj["counts"]["bound_model_total_inventory_atoms"], 7)
        self.assertEqual(proj["counts"]["bound_model_total_heavy_inventory_atoms"], 4)
        self.assertEqual(proj["counts"]["bound_model_excluded_hydrogen_atoms"], 3)
        self.assertEqual(proj["counts"]["compared_heavy_atoms"], 2)
        self.assertEqual(proj["counts"]["discarded_secondary_heavy_atoms"], 2)
        self.assertEqual(proj["counts"]["disordered_heavy_conformer_groups"], 2)
        self.assertEqual(proj["counts"]["excluded_hydrogen_disordered_groups"], 1)
        self.assertEqual(
            proj["excluded_hydrogen_atom_keys_7"],
            [
                [1, "A", 10, "", "ALA", "DA", "A"],
                [1, "A", 10, "", "ALA", "DA", "B"],
                [1, "A", 10, "", "ALA", "H", ""],
            ],
        )

        by_atom = {
            entry["comparison_key_5"][4]: entry
            for entry in proj["compared_heavy_atoms"]
        }
        self.assertEqual(by_atom["CA"]["selected_altloc"], "B")
        self.assertEqual(
            by_atom["CA"]["selection_reason"],
            "unique_max_occupancy",
        )
        self.assertEqual(by_atom["CA"]["selected_occupancy"], 0.6)
        self.assertEqual(by_atom["CA"]["discarded_secondary_altlocs"], ["A"])
        self.assertEqual(
            by_atom["CA"]["discarded_secondary_inventory_keys_7"],
            [[1, "A", 10, "", "ALA", "CA", "A"]],
        )

        self.assertEqual(by_atom["CB"]["selected_altloc"], "A")
        self.assertEqual(
            by_atom["CB"]["selection_reason"],
            "equal_max_occupancy_tie_broken_to_altloc_a",
        )
        self.assertEqual(
            by_atom["CB"]["tied_max_occupancy_altlocs"],
            ["A", "B"],
        )
        self.assertEqual(by_atom["CB"]["discarded_secondary_altlocs"], ["B"])

        # Candidate inverts CA occupancy (A=0.60, B=0.40 -> selects A) and drops all H/D atoms:
        # 5-key heavy-atom bijection still succeeds and audits 1 primary altloc switch.
        cand_inverted_pdb = (
            "\n".join(
                [
                    _pdb_line(
                        record_type="ATOM",
                        serial=1,
                        atom_name="CA",
                        altloc="A",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=1.0,
                        y=2.0,
                        z=3.0,
                        occupancy=0.60,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=2,
                        atom_name="CA",
                        altloc="B",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=1.5,
                        y=2.5,
                        z=3.5,
                        occupancy=0.40,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=3,
                        atom_name="CB",
                        altloc="A",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=2.0,
                        y=3.0,
                        z=4.0,
                        occupancy=0.50,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=4,
                        atom_name="CB",
                        altloc="B",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=2.5,
                        y=3.5,
                        z=4.5,
                        occupancy=0.50,
                        element="C",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")

        bij = verify_heavy_atom_population_bijection(
            reference_model_bytes=ref_disordered_pdb,
            candidate_model_bytes=cand_inverted_pdb,
        )
        _assert_result_free_invariants(self, bij)
        self.assertEqual(bij["counts"]["matched_compared_heavy_atoms"], 2)
        self.assertEqual(bij["counts"]["reference_excluded_hydrogen_atoms"], 3)
        self.assertEqual(bij["counts"]["candidate_excluded_hydrogen_atoms"], 0)
        self.assertEqual(
            bij["counts"][
                "primary_altloc_switches_between_reference_and_candidate"
            ],
            1,
        )

        # 2. Equal-max-occupancy tie without 'A' (B=0.50, C=0.50) fails closed.
        tie_bc_pdb = (
            "\n".join(
                [
                    _pdb_line(
                        record_type="ATOM",
                        serial=1,
                        atom_name="CA",
                        altloc="B",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=1.0,
                        y=2.0,
                        z=3.0,
                        occupancy=0.50,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=2,
                        atom_name="CA",
                        altloc="C",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=1.5,
                        y=2.5,
                        z=3.5,
                        occupancy=0.50,
                        element="C",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        with self.subTest("tie_bc_without_a_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                U07_BLOCKED_UNRESOLVED_RESOLUTION_CODE,
            ):
                build_heavy_atom_population_projection(
                    model_bytes=tie_bc_pdb,
                    require_resolved_u07=True,
                )

        # Diagnostic require_resolved_u07=False records unresolved_tie and is rejected for bijection.
        unres_proj = build_heavy_atom_population_projection(
            model_bytes=tie_bc_pdb,
            require_resolved_u07=False,
        )
        self.assertIs(unres_proj["u07_projection_complete"], False)
        self.assertIs(unres_proj["bijection_completeness_eligible"], False)
        self.assertEqual(
            unres_proj["unresolved_tie_groups"][0]["selection_reason"],
            U07_BLOCKED_UNRESOLVED_RESOLUTION_CODE,
        )
        with self.subTest("verify_unresolved_proj_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "unresolved U07 occupancy tie group",
            ):
                verify_heavy_atom_population_projection_record(
                    unres_proj,
                    model_bytes=tie_bc_pdb,
                    require_resolved_u07=True,
                )
        with self.subTest("bijection_unresolved_proj_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "unresolved U07 occupancy tie group",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=tie_bc_pdb,
                    candidate_model_bytes=cand_inverted_pdb,
                    reference_projection=unres_proj,
                )

        # 3. Equal-max-occupancy tie where 'A' is present only at lower occupancy (A=0.40, B=0.60, C=0.60) fails closed.
        tie_abc_pdb = (
            "\n".join(
                [
                    _pdb_line(
                        record_type="ATOM",
                        serial=1,
                        atom_name="CA",
                        altloc="A",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=1.0,
                        y=2.0,
                        z=3.0,
                        occupancy=0.40,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=2,
                        atom_name="CA",
                        altloc="B",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=1.5,
                        y=2.5,
                        z=3.5,
                        occupancy=0.60,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=3,
                        atom_name="CA",
                        altloc="C",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=2.0,
                        y=3.0,
                        z=4.0,
                        occupancy=0.60,
                        element="C",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        with self.subTest("tie_abc_with_lower_a_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                r"selected_occupancy=0\.6, tied_max_occupancy_altlocs=\['B', 'C'\], "
                rf"selection_reason='{U07_BLOCKED_UNRESOLVED_RESOLUTION_CODE}'",
            ):
                build_heavy_atom_population_projection(
                    model_bytes=tie_abc_pdb,
                    require_resolved_u07=True,
                )

    def test_10_heavy_atom_raw_byte_completeness_and_attested_source_guards(
        self,
    ) -> None:
        ref_pdb = _build_positive_12_atom_pdb_bytes(coord_shift=0.0)
        # Candidate omits all 6 LIG atoms:
        cand_no_lig_lines = [
            line
            for line in ref_pdb.decode("ascii").splitlines()
            if " LIG " not in line
        ]
        cand_no_lig_pdb = ("\n".join(cand_no_lig_lines) + "\n").encode("ascii")

        with self.subTest("whole_ligand_omission_in_candidate"):
            with self.assertRaisesRegex(
                ValueError,
                r"Heavy-atom 5-key population bijection failed without silent intersection .* missing_in_candidate_count=6",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_no_lig_pdb,
                )

        # Candidate adds an extra non-solvent heavy atom (C7 on LIG A 101) while keeping all 12 reference heavy atoms (#1538):
        ref_lines_without_end = ref_pdb.decode("ascii").splitlines()[:-1]
        cand_extra_heavy_lines = [
            *ref_lines_without_end[:-1],
            _pdb_line(
                record_type="HETATM",
                serial=13,
                atom_name="C7",
                resname="LIG",
                chain_id="A",
                resseq=101,
                x=8.500,
                y=12.400,
                z=12.300,
                occupancy=0.85,
                b_iso=28.00,
                element="C",
            ),
            _pdb_line(
                record_type="HETATM",
                serial=14,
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
        cand_extra_heavy_pdb = (
            "\n".join(cand_extra_heavy_lines) + "\n"
        ).encode("ascii")
        with self.subTest("candidate_only_extra_non_solvent_heavy_atom"):
            with self.assertRaisesRegex(
                ValueError,
                r"Heavy-atom 5-key population bijection failed without silent intersection .* missing_in_candidate_count=0 .* extra_in_candidate_count=1",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_extra_heavy_pdb,
                )

        # Self-rehashed truncated inventory omitting LIG atoms must fail against ref_pdb bytes:
        full_inv = derive_parent_atom_inventory_from_pdb_bytes(
            ref_pdb,
            model_format="pdb",
        )
        trunc_inv = copy.deepcopy(full_inv)
        trunc_inv["atoms"] = [
            a for a in trunc_inv["atoms"] if a["resname"] != "LIG"
        ]
        trunc_inv["total_atom_count"] = len(trunc_inv["atoms"])
        trunc_inv["heavy_atom_count"] = len(trunc_inv["atoms"])
        trunc_inv["nonwater_hetatm_record_count"] = 1
        trunc_inv["nonwater_hetatm_heavy_atom_count"] = 1
        trunc_inv_no_sha = {
            k: v for k, v in trunc_inv.items() if k != "inventory_sha256"
        }
        trunc_inv["inventory_sha256"] = canonical_json_sha256(trunc_inv_no_sha)

        with self.subTest("rehashed_truncated_inventory_against_bytes"):
            with self.assertRaisesRegex(
                ValueError,
                "Supplied atom inventory does not match parent PDB bytes: missing_atom_count=6",
            ):
                build_heavy_atom_population_projection(
                    model_bytes=ref_pdb,
                    inventory_record=trunc_inv,
                )

        # Self-rehashed subset projection_record must fail both with model_bytes and with model_bytes=None:
        ref_proj = build_heavy_atom_population_projection(model_bytes=ref_pdb)
        forged_subset_proj = copy.deepcopy(ref_proj)
        forged_subset_proj["compared_heavy_atoms"] = [
            a
            for a in forged_subset_proj["compared_heavy_atoms"]
            if a["comparison_key_5"][3] != "LIG"
        ]
        forged_subset_proj["non_solvent_primary_heavy_atoms"] = copy.deepcopy(
            forged_subset_proj["compared_heavy_atoms"]
        )
        forged_subset_proj["compared_heavy_atom_5keys"] = [
            a["comparison_key_5"]
            for a in forged_subset_proj["compared_heavy_atoms"]
        ]
        forged_subset_proj["non_solvent_primary_5keys"] = copy.deepcopy(
            forged_subset_proj["compared_heavy_atom_5keys"]
        )
        forged_subset_proj["all_primary_5keys"] = copy.deepcopy(
            forged_subset_proj["compared_heavy_atom_5keys"]
        )
        subset_5key_sha = _heavy_atom_5key_list_digest(
            forged_subset_proj["compared_heavy_atom_5keys"]
        )
        forged_subset_proj["compared_heavy_atom_5keys_sha256"] = subset_5key_sha
        forged_subset_proj["non_solvent_primary_5keys_sha256"] = subset_5key_sha
        forged_subset_proj["all_primary_5keys_sha256"] = subset_5key_sha
        forged_subset_proj["counts"]["compared_heavy_atoms"] = 6
        forged_subset_proj["counts"][
            "resolved_non_solvent_primary_heavy_atoms"
        ] = 6
        forged_subset_proj["counts"]["resolved_primary_heavy_atoms_total"] = 6
        forged_no_sha = {
            k: v
            for k, v in forged_subset_proj.items()
            if k != "projection_receipt_sha256"
        }
        forged_subset_proj["projection_receipt_sha256"] = canonical_json_sha256(
            forged_no_sha
        )

        with self.subTest("rehashed_subset_projection_with_bytes"):
            with self.assertRaisesRegex(
                ValueError,
                "Supplied projection_record disagrees with recomputed heavy-atom population projection",
            ):
                verify_heavy_atom_population_projection_record(
                    forged_subset_proj,
                    model_bytes=ref_pdb,
                )
        with self.subTest("rehashed_subset_projection_without_bytes"):
            with self.assertRaisesRegex(
                ValueError,
                "Cannot verify a 'parent_pdb_bytes_verified' heavy-atom population projection without supplying raw model_bytes",
            ):
                verify_heavy_atom_population_projection_record(
                    forged_subset_proj,
                    model_bytes=None,
                )
        with self.subTest("bijection_missing_reference_bytes"):
            with self.assertRaisesRegex(
                ValueError,
                "verify_heavy_atom_population_bijection requires both raw reference_model_bytes and raw candidate_model_bytes",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=None,
                    candidate_model_bytes=ref_pdb,
                    reference_projection=ref_proj,
                )

        # Honest source-attested workflow (require_byte_verified_completeness=False) and #1544 guards:
        attested_inv = build_source_attested_atom_inventory_record(
            full_inv["atoms"][:5],
            parent_model_sha256=full_inv["parent_model_sha256"],
            model_format="pdb",
            attestation_note="unit-test-attested-5-atom-subset",
            expected_policy_contract_sha256=U11_PARENT_INVENTORY_POLICY_SHA256,
        )
        with self.subTest("attested_inventory_rejected_when_bytes_required"):
            with self.assertRaisesRegex(
                ValueError,
                "requires raw model_bytes when require_byte_verified_completeness=True",
            ):
                build_heavy_atom_population_projection(
                    inventory_record=attested_inv,
                    require_byte_verified_completeness=True,
                )

        attested_proj = build_heavy_atom_population_projection(
            inventory_record=attested_inv,
            require_byte_verified_completeness=False,
        )
        _assert_result_free_invariants(self, attested_proj)
        self.assertEqual(
            attested_proj["inventory_source_mode"],
            INVENTORY_SOURCE_MODE_SOURCE_ATTESTED,
        )
        self.assertEqual(
            attested_proj["inventory_completeness_status"],
            INVENTORY_COMPLETENESS_UNASSESSED,
        )
        self.assertIs(attested_proj["parent_bytes_verified"], False)
        self.assertIs(attested_proj["completeness_claim_prohibited"], True)
        self.assertIs(attested_proj["population_completeness_verified"], False)
        self.assertIs(attested_proj["bijection_completeness_eligible"], False)
        self.assertIs(
            attested_proj["residue_conformer_coherence_verified"],
            False,
        )
        self.assertIs(attested_proj["trial_coordinate_rmsd_computed"], False)
        self.assertIs(attested_proj["native_execution_verified"], False)

        reverified_attested = verify_heavy_atom_population_projection_record(
            attested_proj,
            inventory_record=attested_inv,
            require_byte_verified_completeness=False,
        )
        _assert_result_free_invariants(self, reverified_attested)
        self.assertIs(
            reverified_attested["residue_conformer_coherence_verified"],
            False,
        )
        self.assertIs(
            reverified_attested["trial_coordinate_rmsd_computed"],
            False,
        )
        self.assertIs(reverified_attested["native_execution_verified"], False)
        self.assertEqual(reverified_attested, attested_proj)

        # Standalone attested receipt without inventory_record fails closed (#1544):
        with self.subTest("standalone_attested_receipt_without_inventory"):
            with self.assertRaisesRegex(
                ValueError,
                "Cannot verify a 'source_attested_unverified' heavy-atom population projection from a standalone receipt alone",
            ):
                verify_heavy_atom_population_projection_record(
                    attested_proj,
                    model_bytes=None,
                    inventory_record=None,
                    require_byte_verified_completeness=False,
                )

        # Self-rehashed attested receipt with integer 1, integer 0 (false-like non-bool),
        # nested True, or missing result-free fields fails closed (#1544):
        bad_int_claim = copy.deepcopy(attested_proj)
        bad_int_claim["native_execution_verified"] = 1
        bad_int_no_sha = {
            k: v
            for k, v in bad_int_claim.items()
            if k != "projection_receipt_sha256"
        }
        bad_int_claim["projection_receipt_sha256"] = canonical_json_sha256(
            bad_int_no_sha
        )
        with self.subTest("attested_receipt_native_execution_verified_int_1"):
            with self.assertRaisesRegex(
                ValueError,
                r"projection_record\.native_execution_verified must be strict bool False .* got 1 \(int\)",
            ):
                verify_heavy_atom_population_projection_record(
                    bad_int_claim,
                    inventory_record=attested_inv,
                    require_byte_verified_completeness=False,
                )

        bad_zero_claim = copy.deepcopy(attested_proj)
        bad_zero_claim["native_execution_verified"] = 0
        bad_zero_no_sha = {
            k: v
            for k, v in bad_zero_claim.items()
            if k != "projection_receipt_sha256"
        }
        bad_zero_claim["projection_receipt_sha256"] = canonical_json_sha256(
            bad_zero_no_sha
        )
        with self.subTest("attested_receipt_native_execution_verified_int_0"):
            with self.assertRaisesRegex(
                ValueError,
                r"projection_record\.native_execution_verified must be strict bool False .* got 0 \(int\)",
            ):
                verify_heavy_atom_population_projection_record(
                    bad_zero_claim,
                    inventory_record=attested_inv,
                    require_byte_verified_completeness=False,
                )

        bad_nested_claim = copy.deepcopy(attested_proj)
        bad_nested_claim["metadata"] = {"native_execution_verified": True}
        bad_nested_no_sha = {
            k: v
            for k, v in bad_nested_claim.items()
            if k != "projection_receipt_sha256"
        }
        bad_nested_claim["projection_receipt_sha256"] = canonical_json_sha256(
            bad_nested_no_sha
        )
        with self.subTest("attested_receipt_nested_native_execution_verified_true"):
            with self.assertRaisesRegex(
                ValueError,
                r"projection_record\.metadata\.native_execution_verified must be strict bool False",
            ):
                verify_heavy_atom_population_projection_record(
                    bad_nested_claim,
                    inventory_record=attested_inv,
                    require_byte_verified_completeness=False,
                )

        bad_missing_rf = copy.deepcopy(attested_proj)
        del bad_missing_rf["held_out_enrolled"]
        bad_rf_no_sha = {
            k: v
            for k, v in bad_missing_rf.items()
            if k != "projection_receipt_sha256"
        }
        bad_missing_rf["projection_receipt_sha256"] = canonical_json_sha256(
            bad_rf_no_sha
        )
        with self.subTest("attested_receipt_missing_held_out_enrolled"):
            with self.assertRaisesRegex(
                ValueError,
                "missing required result-free status field 'held_out_enrolled'",
            ):
                verify_heavy_atom_population_projection_record(
                    bad_missing_rf,
                    inventory_record=attested_inv,
                    require_byte_verified_completeness=False,
                )

    def test_11_heavy_atom_multi_model_policy_and_malformed_record_guards(
        self,
    ) -> None:
        ref_single_pdb = _build_positive_12_atom_pdb_bytes(coord_shift=0.0)
        model1_body = "\n".join(
            ref_single_pdb.decode("ascii").splitlines()[:-1]
        )
        model2_body = "\n".join(
            _build_positive_12_atom_pdb_bytes(coord_shift=0.25)
            .decode("ascii")
            .splitlines()[:-1]
        )
        multi_model_pdb = (
            f"MODEL        1\n{model1_body}\nENDMDL\n"
            f"MODEL        2\n{model2_body}\nENDMDL\nEND\n"
        ).encode("ascii")

        # Multi-model PDB fails under default single_model_only policy:
        with self.subTest("multi_model_rejected_by_default_policy"):
            with self.assertRaisesRegex(
                ValueError,
                "Inventory contains multiple models",
            ):
                build_heavy_atom_population_projection(
                    model_bytes=multi_model_pdb,
                )

        # Explicit model slice succeeds when both policy and bound_model_num are set:
        ref_slice_proj = build_heavy_atom_population_projection(
            model_bytes=ref_single_pdb,
            model_role="reference",
            bound_model_num=1,
            multi_model_handling_policy=MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE,
        )
        cand_slice_proj = build_heavy_atom_population_projection(
            model_bytes=multi_model_pdb,
            model_role="candidate",
            bound_model_num=1,
            multi_model_handling_policy=MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE,
        )
        slice_bij = verify_heavy_atom_population_bijection(
            reference_model_bytes=ref_single_pdb,
            candidate_model_bytes=multi_model_pdb,
            reference_projection=ref_slice_proj,
            candidate_projection=cand_slice_proj,
            bound_model_num=1,
            multi_model_handling_policy=MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE,
        )
        _assert_result_free_invariants(self, slice_bij)
        self.assertEqual(
            slice_bij["multi_model_handling_policy"],
            MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE,
        )
        self.assertEqual(slice_bij["bound_model_num"], 1)

        # #1543 regression: mixing single_model_only reference_projection with explicit_bound_model_slice_only
        # candidate_projection or omitting explicit slice policy on verify_heavy_atom_population_bijection fails closed:
        ref_default_proj = build_heavy_atom_population_projection(
            model_bytes=ref_single_pdb,
            model_role="reference",
        )
        with self.subTest("mixed_policy_candidate_mismatch"):
            with self.assertRaisesRegex(
                ValueError,
                "candidate_projection.multi_model_handling_policy .* does not match requested multi_model_handling_policy",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_single_pdb,
                    candidate_model_bytes=multi_model_pdb,
                    reference_projection=ref_default_proj,
                    candidate_projection=cand_slice_proj,
                )
        with self.subTest("mixed_policy_reference_mismatch"):
            with self.assertRaisesRegex(
                ValueError,
                "reference_projection.multi_model_handling_policy .* does not match requested multi_model_handling_policy",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_single_pdb,
                    candidate_model_bytes=multi_model_pdb,
                    reference_projection=ref_default_proj,
                    candidate_projection=cand_slice_proj,
                    bound_model_num=1,
                    multi_model_handling_policy=MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE,
                )

        # Element mismatch at identical 5-key fails closed:
        bad_elem_lines = ref_single_pdb.decode("ascii").splitlines()
        bad_elem_lines[0] = _pdb_line(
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
            element="C",
        )
        bad_elem_pdb = ("\n".join(bad_elem_lines) + "\n").encode("ascii")
        with self.subTest("element_mismatch_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "Heavy-atom element mismatch",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_single_pdb,
                    candidate_model_bytes=bad_elem_pdb,
                )

    def test_12_heavy_atom_bijection_projection_model_role_slot_anti_contradiction(
        self,
    ) -> None:
        ref_pdb = _build_positive_12_atom_pdb_bytes(coord_shift=0.0)
        cand_pdb = _build_positive_12_atom_pdb_bytes(coord_shift=0.35)

        ref_role_ref = build_heavy_atom_population_projection(
            model_bytes=ref_pdb,
            model_role="reference",
        )
        ref_role_cand = build_heavy_atom_population_projection(
            model_bytes=ref_pdb,
            model_role="candidate",
        )
        ref_role_starting = build_heavy_atom_population_projection(
            model_bytes=ref_pdb,
            model_role="starting",
        )
        ref_role_refined = build_heavy_atom_population_projection(
            model_bytes=ref_pdb,
            model_role="refined",
        )

        cand_role_cand = build_heavy_atom_population_projection(
            model_bytes=cand_pdb,
            model_role="candidate",
        )
        cand_role_ref = build_heavy_atom_population_projection(
            model_bytes=cand_pdb,
            model_role="reference",
        )
        cand_role_starting = build_heavy_atom_population_projection(
            model_bytes=cand_pdb,
            model_role="starting",
        )
        cand_role_refined = build_heavy_atom_population_projection(
            model_bytes=cand_pdb,
            model_role="refined",
        )

        # 1. Positive ordinary/default construction (default None projections and explicit reference/candidate projections)
        with self.subTest("positive_default_none_projections"):
            default_bij = verify_heavy_atom_population_bijection(
                reference_model_bytes=ref_pdb,
                candidate_model_bytes=cand_pdb,
            )
            _assert_result_free_invariants(self, default_bij)
            self.assertIs(default_bij["bijection_verified"], True)

        with self.subTest("positive_explicit_reference_and_candidate_roles"):
            explicit_bij = verify_heavy_atom_population_bijection(
                reference_model_bytes=ref_pdb,
                candidate_model_bytes=cand_pdb,
                reference_projection=ref_role_ref,
                candidate_projection=cand_role_cand,
            )
            _assert_result_free_invariants(self, explicit_bij)
            self.assertIs(explicit_bij["bijection_verified"], True)
            self.assertEqual(
                explicit_bij["reference_projection_receipt_sha256"],
                ref_role_ref["projection_receipt_sha256"],
            )
            self.assertEqual(
                explicit_bij["candidate_projection_receipt_sha256"],
                cand_role_cand["projection_receipt_sha256"],
            )

        # 2. Positive separately allowed "starting" / "refined" labels
        for sub_name, r_proj, c_proj in (
            ("starting_and_refined", ref_role_starting, cand_role_refined),
            ("refined_and_starting", ref_role_refined, cand_role_starting),
            ("starting_and_candidate", ref_role_starting, cand_role_cand),
            ("reference_and_refined", ref_role_ref, cand_role_refined),
        ):
            with self.subTest(f"positive_{sub_name}"):
                allowed_bij = verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    reference_projection=r_proj,
                    candidate_projection=c_proj,
                )
                _assert_result_free_invariants(self, allowed_bij)
                self.assertIs(allowed_bij["bijection_verified"], True)
                self.assertEqual(
                    allowed_bij["reference_projection_receipt_sha256"],
                    r_proj["projection_receipt_sha256"],
                )
                self.assertEqual(
                    allowed_bij["candidate_projection_receipt_sha256"],
                    c_proj["projection_receipt_sha256"],
                )

        # 3. Negative each-opposing-label cases using genuine source-backed projections
        with self.subTest("negative_reference_projection_labeled_candidate_with_candidate_projection"):
            with self.assertRaisesRegex(
                ValueError,
                r"reference_projection\.model_role cannot be explicitly labeled 'candidate' in the reference slot of verify_heavy_atom_population_bijection",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    reference_projection=ref_role_cand,
                    candidate_projection=cand_role_cand,
                )

        with self.subTest("negative_reference_projection_labeled_candidate_with_default_candidate"):
            with self.assertRaisesRegex(
                ValueError,
                r"reference_projection\.model_role cannot be explicitly labeled 'candidate' in the reference slot of verify_heavy_atom_population_bijection",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    reference_projection=ref_role_cand,
                )

        with self.subTest("negative_candidate_projection_labeled_reference_with_reference_projection"):
            with self.assertRaisesRegex(
                ValueError,
                r"candidate_projection\.model_role cannot be explicitly labeled 'reference' in the candidate slot of verify_heavy_atom_population_bijection",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    reference_projection=ref_role_ref,
                    candidate_projection=cand_role_ref,
                )

        with self.subTest("negative_candidate_projection_labeled_reference_with_default_reference"):
            with self.assertRaisesRegex(
                ValueError,
                r"candidate_projection\.model_role cannot be explicitly labeled 'reference' in the candidate slot of verify_heavy_atom_population_bijection",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    candidate_projection=cand_role_ref,
                )

        # 4. Negative both-reversed case (reference_projection='candidate' and candidate_projection='reference')
        with self.subTest("negative_both_projections_reversed_roles"):
            with self.assertRaisesRegex(
                ValueError,
                r"reference_projection\.model_role \('candidate'\) and candidate_projection\.model_role \('reference'\) are explicitly reversed relative to the reference and candidate slots of verify_heavy_atom_population_bijection",
            ):
                verify_heavy_atom_population_bijection(
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    reference_projection=ref_role_cand,
                    candidate_projection=cand_role_ref,
                )


class T05AndCovalentGeometryEvaluatorsTest(unittest.TestCase):
    """Hermetic tests for U07 dual-T05, co-reported covalent geometry (CDL vs Gemmi rmsz), and suspended flip_conflict."""

    @staticmethod
    def _build_as_output_and_standardized_pdb_pair(
        *,
        std_first_heavy_x_shift: float = 0.0,
    ) -> tuple[bytes, bytes]:
        as_out_pdb = _build_positive_12_atom_pdb_bytes(coord_shift=0.0)
        as_out_lines = as_out_pdb.decode("ascii").splitlines()
        # as_out_lines[0:5] are the 5 ALA A 10 ATOM records; as_out_lines[5] is TER;
        # as_out_lines[6:12] are the 6 LIG A 101 HETATM records; as_out_lines[12] is ZN A 201;
        # as_out_lines[13] is END.
        # Insert the 3 nuclear H ATOM records inside ALA A 10 BEFORE TER (#1546).
        ala_heavy_lines = list(as_out_lines[:5])
        if std_first_heavy_x_shift != 0.0:
            ala_heavy_lines[0] = _pdb_line(
                record_type="ATOM",
                serial=1,
                atom_name="N",
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=1.250 + std_first_heavy_x_shift,
                y=2.500,
                z=3.750,
                occupancy=1.00,
                b_iso=43.65,
                element="N",
            )
        ala_h_lines = [
            _pdb_line(
                record_type="ATOM",
                serial=idx,
                atom_name=h_name,
                resname="ALA",
                chain_id="A",
                resseq=10,
                x=0.5 + float(idx) * 0.1,
                y=1.5,
                z=2.5,
                occupancy=1.00,
                b_iso=20.00,
                element="H",
            )
            for idx, h_name in enumerate(("H1", "H2", "H3"), start=6)
        ]
        raw_std_lines = [
            *ala_heavy_lines,
            *ala_h_lines,
            *as_out_lines[5:],
        ]
        std_lines: list[str] = []
        next_serial = 1
        for line in raw_std_lines:
            if line[:6] in ("ATOM  ", "HETATM") or line[:3] == "TER":
                std_lines.append(f"{line[:6]}{next_serial:>5d}{line[11:]}")
                next_serial += 1
            else:
                std_lines.append(line)
        std_pdb = ("\n".join(std_lines) + "\n").encode("ascii")
        return as_out_pdb, std_pdb

    def _assert_serialized_pdb_card_serials(
        self,
        pdb_bytes: bytes,
        *,
        expected_card_count: int,
        expected_ter_index: int,
        expected_ter_serial: int,
    ) -> list[tuple[str, int, str]]:
        cards: list[tuple[str, int, str]] = []
        for line in pdb_bytes.decode("ascii").splitlines():
            if line[:6] in ("ATOM  ", "HETATM") or line[:3] == "TER":
                rec_kind = "TER" if line[:3] == "TER" else line[:6].strip()
                serial_num = int(line[6:11].strip())
                cards.append((rec_kind, serial_num, line))
        self.assertEqual(len(cards), expected_card_count)
        serials = [serial_num for _, serial_num, _ in cards]
        self.assertEqual(serials, list(range(1, expected_card_count + 1)))
        self.assertEqual(len(set(serials)), expected_card_count)
        self.assertEqual(cards[expected_ter_index][0], "TER")
        self.assertEqual(cards[expected_ter_index][1], expected_ter_serial)
        return cards

    @classmethod
    def _valid_t05_and_covalent_inputs(
        cls,
    ) -> tuple[bytes, bytes, dict[str, Any], dict[str, Any], dict[str, Any]]:
        as_out_pdb, std_pdb = cls._build_as_output_and_standardized_pdb_pair()
        as_out_sha = sha256_bytes(as_out_pdb)
        std_sha = sha256_bytes(std_pdb)
        dict_sha_cdl = sha256_bytes(b"phenix-cdl-restraint-dictionary-v1")
        dict_sha_mon = sha256_bytes(b"ccp4-clibd-mon-restraint-dictionary-v1")

        t05_branches = {
            T05_BRANCH_STANDARDIZED_REDUCE_PROBE: {
                "input_coordinate_sha256": std_sha,
                "transformation_input_coordinate_sha256": as_out_sha,
                "transformation_output_coordinate_sha256": std_sha,
                "reprotonation_applied": True,
                "reprotonation_tool": REDUCE_TOOL_NAME,
                "reprotonation_version": REDUCE_PINNED_VERSION,
                "reprotonation_flags": list(REDUCE_PINNED_FLAGS),
                "contact_tool": PROBE_TOOL_NAME,
                "contact_tool_version": PROBE_PINNED_VERSION,
                "contact_flags": ["-u", "-Explicit"],
                "restraint_dictionary_id": "phenix_mon_lib_nuclear_v1",
                "restraint_dictionary_sha256": dict_sha_cdl,
                "atom_classifier_scope": "all_non_water_atoms_with_standardized_nuclear_h",
                "contact_atom_denominator": 15,
                "included_atom_count": 15,
                "excluded_atom_count": 0,
                "total_model_atom_count": 15,
            },
            T05_BRANCH_AS_OUTPUT_COORDINATES: {
                "input_coordinate_sha256": as_out_sha,
                "reprotonation_applied": False,
                "reprotonation_tool": None,
                "reprotonation_version": None,
                "reprotonation_flags": [],
                "contact_tool": PROBE_TOOL_NAME,
                "contact_tool_version": PROBE_PINNED_VERSION,
                "contact_flags": ["-u", "-Explicit"],
                "restraint_dictionary_id": "phenix_mon_lib_as_output_v1",
                "restraint_dictionary_sha256": dict_sha_cdl,
                "atom_classifier_scope": "all_non_water_atoms_as_output",
                "contact_atom_denominator": 12,
                "included_atom_count": 12,
                "excluded_atom_count": 0,
                "total_model_atom_count": 12,
            },
        }

        covalent_channels = {
            COVALENT_CHANNEL_PHENIX_CDL: {
                "tool_version": "2.0-5936",
                "restraint_library_id": RESTRAINT_LIBRARY_CDL,
                "restraint_dictionary_id": "phenix_cdl_v1",
                "restraint_dictionary_sha256": dict_sha_cdl,
                "input_coordinate_sha256": as_out_sha,
            },
            COVALENT_CHANNEL_GEMMI_CLIBD_MON: {
                "tool_version": "0.7.1",
                "restraint_library_id": RESTRAINT_LIBRARY_CLIBD_MON,
                "restraint_dictionary_id": "ccp4_clibd_mon_v1",
                "restraint_dictionary_sha256": dict_sha_mon,
                "input_coordinate_sha256": as_out_sha,
            },
        }

        stage2_readout = {
            "r_work": {
                "producer_id": "phenix_refine_work_stats",
                "readout_id": "r_work_ trajectory_readout".replace(" ", ""),
                "unit": "fraction",
                "source_receipt_id": "stage2_work_stats_receipt_v1",
            },
            "llg_work": {
                "producer_id": "phenix_refine_work_stats",
                "readout_id": "llg_work_readout",
                "unit": "llg_units",
                "source_receipt_id": "stage2_work_stats_receipt_v1",
            },
            "molprobity_score": {
                "producer_id": "molprobity_summary_producer",
                "readout_id": "molprobity_score_readout",
                "unit": "score",
                "source_receipt_id": "stage2_molprobity_receipt_v1",
            },
            "bond_rmsz": {
                "producer_id": "covalent_rmsz_producer",
                "readout_id": "bond_rmsz_readout",
                "unit": "rmsz",
                "source_receipt_id": "stage2_covalent_receipt_v1",
            },
            "angle_rmsz": {
                "producer_id": "covalent_rmsz_producer",
                "readout_id": "angle_rmsz_readout",
                "unit": "rmsz",
                "source_receipt_id": "stage2_covalent_receipt_v1",
            },
            "clashscore": {
                "producer_id": "probe_clashscore_producer",
                "readout_id": "clashscore_readout",
                "unit": "clashes_per_1000_atoms",
                "source_receipt_id": "stage2_clashscore_receipt_v1",
            },
            "rama_out_percent": {
                "producer_id": "ramalyze_producer",
                "readout_id": "rama_out_percent_readout",
                "unit": "percent",
                "source_receipt_id": "stage2_ramalyze_receipt_v1",
            },
        }
        return (
            as_out_pdb,
            std_pdb,
            t05_branches,
            covalent_channels,
            stage2_readout,
        )

    def test_12_t05_and_covalent_geometry_contract_positive_and_precursor_lineage(
        self,
    ) -> None:
        (
            as_out_pdb,
            std_pdb,
            t05_branches,
            covalent_channels,
            stage2_readout,
        ) = self._valid_t05_and_covalent_inputs()

        # Independent inventory and raw serialized-card serial verification of the 12-atom precursor and 15-atom standardized PDBs (#1546):
        as_out_cards = self._assert_serialized_pdb_card_serials(
            as_out_pdb,
            expected_card_count=13,
            expected_ter_index=5,
            expected_ter_serial=6,
        )
        std_cards = self._assert_serialized_pdb_card_serials(
            std_pdb,
            expected_card_count=16,
            expected_ter_index=8,
            expected_ter_serial=9,
        )
        self.assertEqual(
            [
                (rec, line[:6], line[11:])
                for idx, (rec, _, line) in enumerate(std_cards)
                if idx not in (5, 6, 7)
            ],
            [(rec, line[:6], line[11:]) for rec, _, line in as_out_cards],
        )
        as_out_inv = derive_parent_atom_inventory_from_pdb_bytes(
            as_out_pdb,
            model_format="pdb",
        )
        std_inv = derive_parent_atom_inventory_from_pdb_bytes(
            std_pdb,
            model_format="pdb",
        )
        self.assertEqual(as_out_inv["atom_count"], 12)
        self.assertEqual(as_out_inv["heavy_atom_count"], 12)
        self.assertEqual(as_out_inv["hydrogen_or_deuterium_atom_count"], 0)
        self.assertEqual(std_inv["atom_count"], 15)
        self.assertEqual(std_inv["heavy_atom_count"], 12)
        self.assertEqual(std_inv["hydrogen_or_deuterium_atom_count"], 3)

        # 1. Byte-verified contract build and replay:
        contract_with_bytes = build_t05_and_covalent_geometry_evaluator_contract(
            target_id="1SAR",
            t05_branches=t05_branches,
            covalent_geometry_channels=covalent_channels,
            stage2_readout_contract=stage2_readout,
            standardized_coordinate_bytes=std_pdb,
            as_output_coordinate_bytes=as_out_pdb,
        )
        _assert_result_free_invariants(self, contract_with_bytes)
        self.assertEqual(
            contract_with_bytes["schema"],
            T05_AND_COVALENT_GEOMETRY_CONTRACT_SCHEMA,
        )
        self.assertEqual(
            contract_with_bytes["required_t05_branch_ids"],
            list(REQUIRED_T05_BRANCH_IDS),
        )
        self.assertEqual(
            contract_with_bytes["required_covalent_geometry_channel_ids"],
            list(REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS),
        )
        self.assertIs(
            contract_with_bytes["native_execution_verified"],
            False,
        )
        self.assertIs(
            contract_with_bytes["trial_geometry_outcomes_computed"],
            False,
        )
        lineage = contract_with_bytes["t05_precursor_lineage"]
        self.assertEqual(
            lineage["common_precursor_coordinate_sha256"],
            sha256_bytes(as_out_pdb),
        )
        self.assertEqual(
            lineage[
                "standardized_branch_transformation_input_coordinate_sha256"
            ],
            sha256_bytes(as_out_pdb),
        )
        self.assertEqual(
            lineage[
                "standardized_branch_transformation_output_coordinate_sha256"
            ],
            sha256_bytes(std_pdb),
        )
        self.assertIs(
            lineage["heavy_atom_precursor_invariance_verified_from_bytes"],
            True,
        )
        self.assertEqual(
            lineage["transformation_lineage_status"],
            T05_TRANSFORMATION_LINEAGE_STATUS_HEAVY_INVARIANT_VERIFIED,
        )
        self.assertIs(lineage["transformation_execution_verified"], False)
        self.assertIs(lineage["reduce_execution_proven_by_hashes"], False)

        denom_audit = contract_with_bytes["t05_denominator_audit"]
        self.assertEqual(
            denom_audit["standardized_branch_contact_atom_denominator"],
            15,
        )
        self.assertEqual(
            denom_audit["as_output_branch_contact_atom_denominator"],
            12,
        )
        self.assertIs(denom_audit["branch_denominators_equal"], False)
        self.assertEqual(
            denom_audit["denominator_delta_standardized_minus_as_output"],
            3,
        )
        self.assertEqual(
            denom_audit["clashscore_normalization_formula"],
            T05_CLASHSCORE_FORMULA,
        )

        cp_policy = contract_with_bytes["t05_changed_pipeline_policy"]
        self.assertEqual(
            cp_policy["policy_state"],
            T05_CHANGED_PIPELINE_POLICY_STATE,
        )
        self.assertEqual(
            cp_policy["evidence_state"],
            T05_CHANGED_PIPELINE_EVIDENCE_STATE,
        )
        self.assertIs(cp_policy["cross_pipeline_equivalence_claimed"], False)
        self.assertIs(cp_policy["cross_dictionary_equivalence_claimed"], False)
        self.assertEqual(cp_policy["pass_criterion_bindings"], [])

        # Covalent channels & approved source_field pins (#1540):
        ch_phenix, ch_gemmi = contract_with_bytes["covalent_geometry_channels"]
        self.assertEqual(
            ch_phenix["approved_bond_rmsd_source_field"],
            PHENIX_CDL_BOND_RMSD_SOURCE_FIELD,
        )
        self.assertEqual(
            ch_phenix["reported_metric_specs"][0]["source_field"],
            PHENIX_CDL_BOND_RMSD_SOURCE_FIELD,
        )
        self.assertEqual(
            ch_gemmi["approved_bond_rmsd_source_field"],
            GEMMI_CLIBD_MON_BOND_RMSD_SOURCE_FIELD,
        )
        gemmi_sf_by_metric = {
            m["metric_name"]: m["source_field"]
            for m in ch_gemmi["reported_metric_specs"]
        }
        self.assertEqual(
            gemmi_sf_by_metric,
            {
                "bond_rmsd": GEMMI_CLIBD_MON_BOND_RMSD_SOURCE_FIELD,
                "bond_rmsz": GEMMI_CLIBD_MON_BOND_RMSZ_SOURCE_FIELD,
                "angle_rmsz": GEMMI_CLIBD_MON_ANGLE_RMSZ_SOURCE_FIELD,
            },
        )

        # Suspended flip_conflict declaration:
        flip_decl = contract_with_bytes["flip_conflict_declaration"]
        self.assertEqual(flip_decl["criterion_id"], FLIP_CONFLICT_CRITERION_ID)
        self.assertEqual(flip_decl["short_id"], FLIP_CONFLICT_SHORT_ID)
        self.assertEqual(flip_decl["policy_state"], FLIP_CONFLICT_POLICY_STATE)
        self.assertEqual(
            flip_decl["evidence_state"],
            FLIP_CONFLICT_EVIDENCE_STATE,
        )
        self.assertIs(flip_decl["gradeable"], False)
        self.assertEqual(flip_decl["pass_criterion_bindings"], [])
        self.assertEqual(
            contract_with_bytes[
                "u10_stage2_stage3_geometry_producer_selection_status"
            ],
            U10_STAGE2_STAGE3_GEOMETRY_PRODUCER_SELECTION_STATUS,
        )

        verify_bytes_rec = verify_t05_and_covalent_geometry_evaluator_contract(
            contract_with_bytes,
            standardized_coordinate_bytes=std_pdb,
            as_output_coordinate_bytes=as_out_pdb,
            expected_target_id="1SAR",
        )
        _assert_result_free_invariants(self, verify_bytes_rec)
        self.assertEqual(
            verify_bytes_rec["schema"],
            T05_AND_COVALENT_GEOMETRY_VERIFY_RECEIPT_SCHEMA,
        )
        self.assertIs(
            verify_bytes_rec["standardized_coordinate_bytes_verified"],
            True,
        )
        self.assertIs(
            verify_bytes_rec["as_output_coordinate_bytes_verified"],
            True,
        )
        self.assertIs(verify_bytes_rec["stage2_readout_contract_bound"], True)
        self.assertIs(verify_bytes_rec["native_execution_verified"], False)
        self.assertIs(
            verify_bytes_rec["trial_geometry_outcomes_computed"],
            False,
        )

        # 2. Declared-only contract (built without coordinate bytes) replayed with coordinate bytes (#1545):
        contract_declared_only = (
            build_t05_and_covalent_geometry_evaluator_contract(
                target_id="1SAR",
                t05_branches=t05_branches,
                covalent_geometry_channels=covalent_channels,
            )
        )
        _assert_result_free_invariants(self, contract_declared_only)
        self.assertIs(
            contract_declared_only["t05_precursor_lineage"][
                "heavy_atom_precursor_invariance_verified_from_bytes"
            ],
            False,
        )
        self.assertEqual(
            contract_declared_only["t05_precursor_lineage"][
                "transformation_lineage_status"
            ],
            T05_TRANSFORMATION_LINEAGE_STATUS_HASH_ONLY,
        )
        verify_replayed = verify_t05_and_covalent_geometry_evaluator_contract(
            contract_declared_only,
            standardized_coordinate_bytes=std_pdb,
            as_output_coordinate_bytes=as_out_pdb,
            expected_target_id="1SAR",
        )
        _assert_result_free_invariants(self, verify_replayed)
        self.assertIs(
            verify_replayed["standardized_coordinate_bytes_verified"],
            True,
        )
        self.assertIs(
            verify_replayed["as_output_coordinate_bytes_verified"],
            True,
        )
        self.assertIs(
            verify_replayed["t05_precursor_lineage"][
                "heavy_atom_precursor_invariance_verified_from_bytes"
            ],
            True,
        )

    def test_13_t05_branch_pins_precursor_invariance_and_replay_guards(
        self,
    ) -> None:
        (
            as_out_pdb,
            std_pdb,
            t05_branches,
            covalent_channels,
            _,
        ) = self._valid_t05_and_covalent_inputs()

        # 1. Omitting one of the two required T05 branches fails closed (#1547):
        only_std = {
            T05_BRANCH_STANDARDIZED_REDUCE_PROBE: copy.deepcopy(
                t05_branches[T05_BRANCH_STANDARDIZED_REDUCE_PROBE]
            )
        }
        with self.subTest("omitted_as_output_branch"):
            with self.assertRaisesRegex(
                ValueError,
                "Dual T05 readout contract requires both branches",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=only_std,
                    covalent_geometry_channels=covalent_channels,
                )

        # 2. Wrong reduce flags / version or probe version fails closed:
        bad_flags = copy.deepcopy(t05_branches)
        bad_flags[T05_BRANCH_STANDARDIZED_REDUCE_PROBE][
            "reprotonation_flags"
        ] = ["-Nuclear", "-FLIP"]
        with self.subTest("wrong_reduce_flags"):
            with self.assertRaisesRegex(
                ValueError,
                "reprotonation_flags must equal",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=bad_flags,
                    covalent_geometry_channels=covalent_channels,
                )

        bad_probe_ver = copy.deepcopy(t05_branches)
        bad_probe_ver[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "contact_tool_version"
        ] = "2.25.0"
        with self.subTest("wrong_probe_version"):
            with self.assertRaisesRegex(
                ValueError,
                "contact_tool_version must be pinned to '2.26.021123'",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=bad_probe_ver,
                    covalent_geometry_channels=covalent_channels,
                )

        # 3. Missing or mismatched precursor transformation_input_coordinate_sha256 fails closed (#1539, #1547):
        missing_prec = copy.deepcopy(t05_branches)
        del missing_prec[T05_BRANCH_STANDARDIZED_REDUCE_PROBE][
            "transformation_input_coordinate_sha256"
        ]
        with self.subTest("missing_transformation_input_coordinate_sha256"):
            with self.assertRaisesRegex(
                ValueError,
                "requires explicit transformation_input_coordinate_sha256",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=missing_prec,
                    covalent_geometry_channels=covalent_channels,
                )

        mismatched_prec = copy.deepcopy(t05_branches)
        mismatched_prec[T05_BRANCH_STANDARDIZED_REDUCE_PROBE][
            "transformation_input_coordinate_sha256"
        ] = sha256_bytes(b"unrelated-precursor-model")
        with self.subTest("mismatched_precursor_digest"):
            with self.assertRaisesRegex(
                ValueError,
                "Dual T05 branches must share one precursor model",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=mismatched_prec,
                    covalent_geometry_channels=covalent_channels,
                )

        # 4. Byte-level heavy-atom drift in valid 15-atom standardized fixture fails closed (#1539, #1546, #1547):
        _, drifted_std_pdb = self._build_as_output_and_standardized_pdb_pair(
            std_first_heavy_x_shift=0.5
        )
        drifted_std_cards = self._assert_serialized_pdb_card_serials(
            drifted_std_pdb,
            expected_card_count=16,
            expected_ter_index=8,
            expected_ter_serial=9,
        )
        normal_std_cards = self._assert_serialized_pdb_card_serials(
            std_pdb,
            expected_card_count=16,
            expected_ter_index=8,
            expected_ter_serial=9,
        )
        self.assertEqual(drifted_std_cards[1:], normal_std_cards[1:])
        drifted_std_inv = derive_parent_atom_inventory_from_pdb_bytes(
            drifted_std_pdb,
            model_format="pdb",
        )
        self.assertEqual(drifted_std_inv["atom_count"], 15)
        self.assertEqual(drifted_std_inv["heavy_atom_count"], 12)
        self.assertEqual(
            drifted_std_inv["hydrogen_or_deuterium_atom_count"],
            3,
        )
        drifted_branches = copy.deepcopy(t05_branches)
        drifted_branches[T05_BRANCH_STANDARDIZED_REDUCE_PROBE][
            "input_coordinate_sha256"
        ] = sha256_bytes(drifted_std_pdb)
        drifted_branches[T05_BRANCH_STANDARDIZED_REDUCE_PROBE][
            "transformation_output_coordinate_sha256"
        ] = sha256_bytes(drifted_std_pdb)
        with self.subTest("heavy_atom_coordinate_drift_in_15_atom_std_pdb"):
            with self.assertRaisesRegex(
                ValueError,
                "Dual T05 branches have modified heavy-atom attributes at 7-key",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=drifted_branches,
                    covalent_geometry_channels=covalent_channels,
                    standardized_coordinate_bytes=drifted_std_pdb,
                    as_output_coordinate_bytes=as_out_pdb,
                )

        # 5. Non-positive contact_atom_denominator or atom-accounting mismatch fails closed:
        zero_denom = copy.deepcopy(t05_branches)
        zero_denom[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "contact_atom_denominator"
        ] = 0
        with self.subTest("zero_contact_atom_denominator"):
            with self.assertRaisesRegex(
                ValueError,
                "contact_atom_denominator must be a strictly positive integer",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=zero_denom,
                    covalent_geometry_channels=covalent_channels,
                )

        bad_acct = copy.deepcopy(t05_branches)
        bad_acct[T05_BRANCH_AS_OUTPUT_COORDINATES]["total_model_atom_count"] = 99
        with self.subTest("atom_accounting_mismatch"):
            with self.assertRaisesRegex(
                ValueError,
                "atom accounting mismatch",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=bad_acct,
                    covalent_geometry_channels=covalent_channels,
                )

        # 6. #1545 / #1547 regressions: forged heavy_atom_precursor_invariance_verified_from_bytes (int 1 or inconsistent True):
        declared_contract = build_t05_and_covalent_geometry_evaluator_contract(
            target_id="1SAR",
            t05_branches=t05_branches,
            covalent_geometry_channels=covalent_channels,
        )
        forged_int_lineage = copy.deepcopy(declared_contract)
        forged_int_lineage["t05_precursor_lineage"][
            "heavy_atom_precursor_invariance_verified_from_bytes"
        ] = 1
        forged_int_no_sha = {
            k: v
            for k, v in forged_int_lineage.items()
            if k != "contract_receipt_sha256"
        }
        forged_int_lineage["contract_receipt_sha256"] = canonical_json_sha256(
            forged_int_no_sha
        )
        with self.subTest("forged_int_1_heavy_atom_precursor_invariance"):
            with self.assertRaisesRegex(
                ValueError,
                "heavy_atom_precursor_invariance_verified_from_bytes must be a strict bool",
            ):
                verify_t05_and_covalent_geometry_evaluator_contract(
                    forged_int_lineage,
                    standardized_coordinate_bytes=std_pdb,
                    as_output_coordinate_bytes=as_out_pdb,
                )

        forged_true_without_branch_bytes = copy.deepcopy(declared_contract)
        forged_true_without_branch_bytes["t05_precursor_lineage"][
            "heavy_atom_precursor_invariance_verified_from_bytes"
        ] = True
        forged_true_without_branch_bytes["t05_precursor_lineage"][
            "transformation_lineage_status"
        ] = T05_TRANSFORMATION_LINEAGE_STATUS_HEAVY_INVARIANT_VERIFIED
        forged_true_no_sha = {
            k: v
            for k, v in forged_true_without_branch_bytes.items()
            if k != "contract_receipt_sha256"
        }
        forged_true_without_branch_bytes["contract_receipt_sha256"] = (
            canonical_json_sha256(forged_true_no_sha)
        )
        with self.subTest("forged_true_without_branch_bytes_verified"):
            with self.assertRaisesRegex(
                ValueError,
                "heavy_atom_precursor_invariance_verified_from_bytes .* is inconsistent with branch input_coordinate_bytes_verified flags",
            ):
                verify_t05_and_covalent_geometry_evaluator_contract(
                    forged_true_without_branch_bytes,
                    standardized_coordinate_bytes=std_pdb,
                    as_output_coordinate_bytes=as_out_pdb,
                )

    def test_14_covalent_channel_metrics_and_suspended_flip_conflict_guards(
        self,
    ) -> None:
        (
            _,
            _,
            t05_branches,
            covalent_channels,
            _,
        ) = self._valid_t05_and_covalent_inputs()

        # 1. Unapproved PHENIX headline 'Bond:' or missing bond_rmsd fails closed (#1540, #1547):
        bad_phenix_sf = copy.deepcopy(covalent_channels)
        bad_phenix_sf[COVALENT_CHANNEL_PHENIX_CDL][
            "approved_bond_rmsd_source_field"
        ] = "Bond:"
        with self.subTest("unapproved_phenix_headline_bond_source_field"):
            with self.assertRaisesRegex(
                ValueError,
                "approved_bond_rmsd_source_field must be 'covalent geometry : bond'",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=t05_branches,
                    covalent_geometry_channels=bad_phenix_sf,
                )

        missing_bond_rmsd = copy.deepcopy(covalent_channels)
        missing_bond_rmsd[COVALENT_CHANNEL_GEMMI_CLIBD_MON][
            "reported_metric_specs"
        ] = [
            {
                **ALLOWED_COVALENT_METRIC_SPECS["bond_rmsz"],
                "source_field": GEMMI_CLIBD_MON_BOND_RMSZ_SOURCE_FIELD,
            },
            {
                **ALLOWED_COVALENT_METRIC_SPECS["angle_rmsz"],
                "source_field": GEMMI_CLIBD_MON_ANGLE_RMSZ_SOURCE_FIELD,
            },
        ]
        with self.subTest("missing_bond_rmsd_metric_spec"):
            with self.assertRaisesRegex(
                ValueError,
                "reported_metric_specs is missing required U07",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=t05_branches,
                    covalent_geometry_channels=missing_bond_rmsd,
                )

        # 2. Mapping-key vs inner metric_name mismatch or RMSD/RMSZ unit conflation fails closed (#1541, #1547):
        key_mismatch = copy.deepcopy(covalent_channels)
        key_mismatch[COVALENT_CHANNEL_GEMMI_CLIBD_MON][
            "reported_metric_specs"
        ] = {
            "bond_rmsd": {
                **ALLOWED_COVALENT_METRIC_SPECS["bond_rmsz"],
                "source_field": GEMMI_CLIBD_MON_BOND_RMSZ_SOURCE_FIELD,
            },
            "bond_rmsz": {
                **ALLOWED_COVALENT_METRIC_SPECS["bond_rmsz"],
                "source_field": GEMMI_CLIBD_MON_BOND_RMSZ_SOURCE_FIELD,
            },
            "angle_rmsz": {
                **ALLOWED_COVALENT_METRIC_SPECS["angle_rmsz"],
                "source_field": GEMMI_CLIBD_MON_ANGLE_RMSZ_SOURCE_FIELD,
            },
        }
        with self.subTest("mapping_key_contradicts_embedded_metric_name"):
            with self.assertRaisesRegex(
                ValueError,
                "mapping key .* contradicts embedded metric_name",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=t05_branches,
                    covalent_geometry_channels=key_mismatch,
                )

        rmsd_rmsz_conflated = copy.deepcopy(covalent_channels)
        rmsd_rmsz_conflated[COVALENT_CHANNEL_GEMMI_CLIBD_MON][
            "reported_metric_specs"
        ] = [
            {
                **ALLOWED_COVALENT_METRIC_SPECS["bond_rmsd"],
                "unit": "rmsz",
                "source_field": GEMMI_CLIBD_MON_BOND_RMSD_SOURCE_FIELD,
            },
            {
                **ALLOWED_COVALENT_METRIC_SPECS["bond_rmsz"],
                "source_field": GEMMI_CLIBD_MON_BOND_RMSZ_SOURCE_FIELD,
            },
            {
                **ALLOWED_COVALENT_METRIC_SPECS["angle_rmsz"],
                "source_field": GEMMI_CLIBD_MON_ANGLE_RMSZ_SOURCE_FIELD,
            },
        ]
        with self.subTest("rmsd_rmsz_unit_conflation"):
            with self.assertRaisesRegex(
                ValueError,
                "RMSD/RMSZ metric conflation or unit mismatch",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=t05_branches,
                    covalent_geometry_channels=rmsd_rmsz_conflated,
                )

        # 3. Attempting to reactivate or mark flip_conflict gradeable fails closed:
        with self.subTest("flip_conflict_active_policy_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "flip_conflict_declaration.policy_state must be pinned to 'suspended'",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=t05_branches,
                    covalent_geometry_channels=covalent_channels,
                    flip_conflict_declaration={
                        "policy_state": "active",
                        "evidence_state": FLIP_CONFLICT_EVIDENCE_STATE,
                        "gradeable": False,
                    },
                )
        with self.subTest("flip_conflict_gradeable_true_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "flip_conflict_declaration.gradeable must be False",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=t05_branches,
                    covalent_geometry_channels=covalent_channels,
                    flip_conflict_declaration={
                        "policy_state": FLIP_CONFLICT_POLICY_STATE,
                        "evidence_state": FLIP_CONFLICT_EVIDENCE_STATE,
                        "gradeable": True,
                    },
                )

    def test_14b_t05_bound_coordinate_atom_counts_and_water_scope_guards_1680(
        self,
    ) -> None:
        """Task 4582 (#1680): bind T05 declared atom counts and known-scope denominators to supplied coordinate bytes at builder and verifier."""
        # Build an owned 285-atom precursor PDB (284 non-water atoms + 1 HOH water atom)
        # and its 288-atom standardized nuclear-H counterpart (287 non-water atoms + 1 HOH water atom)
        # matching the exact PRIMARY4567-t05-count-probe / #1680 geometry:
        polymer_lines: list[str] = []
        serial = 1
        for resseq in range(1, 56):
            x_base = float(resseq) * 3.8
            for atom_name, dx, dy, dz, elem in (
                ("N", 0.0, 0.0, 0.0, "N"),
                ("CA", 1.1, 0.0, 0.0, "C"),
                ("C", 1.85, 1.3, 0.0, "C"),
                ("O", 1.35, 2.4, 0.0, "O"),
                ("CB", 1.7, -1.1, -0.9, "C"),
            ):
                polymer_lines.append(
                    _pdb_line(
                        record_type="ATOM",
                        serial=serial,
                        atom_name=atom_name,
                        resname="ALA",
                        chain_id="A",
                        resseq=resseq,
                        x=x_base + dx,
                        y=2.5 + dy,
                        z=3.75 + dz,
                        occupancy=1.00,
                        b_iso=20.0,
                        element=elem,
                    )
                )
                serial += 1
        ter_line = f"TER   {serial:>5d}      ALA A  55"
        serial += 1

        het_lines: list[str] = []
        for idx in range(1, 9):
            het_lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name=f"C{idx}",
                    resname="LIG",
                    chain_id="A",
                    resseq=101,
                    x=10.0 + float(idx) * 1.4,
                    y=12.0,
                    z=14.0,
                    occupancy=1.00,
                    b_iso=25.0,
                    element="C",
                )
            )
            serial += 1
        het_lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name="ZN",
                resname="ZN",
                chain_id="A",
                resseq=201,
                x=5.0,
                y=5.0,
                z=5.0,
                occupancy=1.00,
                b_iso=30.0,
                element="ZN",
            )
        )
        serial += 1
        het_lines.append(
            _pdb_line(
                record_type="HETATM",
                serial=serial,
                atom_name="O",
                resname="HOH",
                chain_id="A",
                resseq=301,
                x=15.0,
                y=16.0,
                z=17.0,
                occupancy=1.00,
                b_iso=28.0,
                element="O",
            )
        )
        as_out_285_pdb = (
            "\n".join([*polymer_lines, ter_line, *het_lines, "END"]) + "\n"
        ).encode("ascii")

        h_lines = [
            _pdb_line(
                record_type="ATOM",
                serial=1,
                atom_name=h_name,
                resname="ALA",
                chain_id="A",
                resseq=1,
                x=3.8 + 0.15 * float(h_idx),
                y=2.1,
                z=3.2,
                occupancy=1.00,
                b_iso=18.0,
                element="H",
            )
            for h_idx, h_name in enumerate(("H1", "H2", "H3"), start=1)
        ]
        raw_std_288_lines = [
            *polymer_lines[:5],
            *h_lines,
            *polymer_lines[5:],
            ter_line,
            *het_lines,
            "END",
        ]
        renumbered_std_lines: list[str] = []
        next_serial = 1
        for line in raw_std_288_lines:
            if line[:6] in ("ATOM  ", "HETATM") or line[:3] == "TER":
                renumbered_std_lines.append(
                    f"{line[:6]}{next_serial:>5d}{line[11:]}"
                )
                next_serial += 1
            else:
                renumbered_std_lines.append(line)
        std_288_pdb = ("\n".join(renumbered_std_lines) + "\n").encode("ascii")

        as_out_285_inv = derive_parent_atom_inventory_from_pdb_bytes(
            as_out_285_pdb,
            model_format="pdb",
        )
        std_288_inv = derive_parent_atom_inventory_from_pdb_bytes(
            std_288_pdb,
            model_format="pdb",
        )
        self.assertEqual(as_out_285_inv["atom_count"], 285)
        self.assertEqual(
            sum(1 for a in as_out_285_inv["atoms"] if a["is_water"]),
            1,
        )
        self.assertEqual(
            sum(1 for a in as_out_285_inv["atoms"] if not a["is_water"]),
            284,
        )
        self.assertEqual(std_288_inv["atom_count"], 288)
        self.assertEqual(
            sum(1 for a in std_288_inv["atoms"] if a["is_water"]),
            1,
        )
        self.assertEqual(
            sum(1 for a in std_288_inv["atoms"] if not a["is_water"]),
            287,
        )

        as_out_285_sha = sha256_bytes(as_out_285_pdb)
        std_288_sha = sha256_bytes(std_288_pdb)
        dict_sha_cdl = sha256_bytes(b"phenix-cdl-restraint-dictionary-v1")
        dict_sha_mon = sha256_bytes(b"ccp4-clibd-mon-restraint-dictionary-v1")

        honest_285_branches = {
            T05_BRANCH_STANDARDIZED_REDUCE_PROBE: {
                "input_coordinate_sha256": std_288_sha,
                "transformation_input_coordinate_sha256": as_out_285_sha,
                "transformation_output_coordinate_sha256": std_288_sha,
                "reprotonation_applied": True,
                "reprotonation_tool": REDUCE_TOOL_NAME,
                "reprotonation_version": REDUCE_PINNED_VERSION,
                "reprotonation_flags": list(REDUCE_PINNED_FLAGS),
                "contact_tool": PROBE_TOOL_NAME,
                "contact_tool_version": PROBE_PINNED_VERSION,
                "contact_flags": ["-u", "-Explicit"],
                "restraint_dictionary_id": "phenix_mon_lib_nuclear_v1",
                "restraint_dictionary_sha256": dict_sha_cdl,
                "atom_classifier_scope": (
                    "all_non_water_atoms_with_standardized_nuclear_h"
                ),
                "contact_atom_denominator": 287,
                "included_atom_count": 287,
                "excluded_atom_count": 1,
                "total_model_atom_count": 288,
            },
            T05_BRANCH_AS_OUTPUT_COORDINATES: {
                "input_coordinate_sha256": as_out_285_sha,
                "reprotonation_applied": False,
                "reprotonation_tool": None,
                "reprotonation_version": None,
                "reprotonation_flags": [],
                "contact_tool": PROBE_TOOL_NAME,
                "contact_tool_version": PROBE_PINNED_VERSION,
                "contact_flags": ["-u", "-Explicit"],
                "restraint_dictionary_id": "phenix_mon_lib_as_output_v1",
                "restraint_dictionary_sha256": dict_sha_cdl,
                "atom_classifier_scope": "all_non_water_atoms_as_output",
                "contact_atom_denominator": 284,
                "included_atom_count": 284,
                "excluded_atom_count": 1,
                "total_model_atom_count": 285,
            },
        }
        covalent_285_channels = {
            COVALENT_CHANNEL_PHENIX_CDL: {
                "tool_version": "2.0-5936",
                "restraint_library_id": RESTRAINT_LIBRARY_CDL,
                "restraint_dictionary_id": "phenix_cdl_v1",
                "restraint_dictionary_sha256": dict_sha_cdl,
                "input_coordinate_sha256": as_out_285_sha,
            },
            COVALENT_CHANNEL_GEMMI_CLIBD_MON: {
                "tool_version": "0.7.1",
                "restraint_library_id": RESTRAINT_LIBRARY_CLIBD_MON,
                "restraint_dictionary_id": "ccp4_clibd_mon_v1",
                "restraint_dictionary_sha256": dict_sha_mon,
                "input_coordinate_sha256": as_out_285_sha,
            },
        }

        # 1. Honest known scopes with water and standardized nuclear H pass builder, byte-backed verifier,
        #    and declared-only -> byte-backed replay (#1680, #1545):
        honest_contract_bytes = (
            build_t05_and_covalent_geometry_evaluator_contract(
                target_id="1SAR",
                t05_branches=honest_285_branches,
                covalent_geometry_channels=covalent_285_channels,
                standardized_coordinate_bytes=std_288_pdb,
                as_output_coordinate_bytes=as_out_285_pdb,
            )
        )
        _assert_result_free_invariants(self, honest_contract_bytes)
        self.assertEqual(
            honest_contract_bytes["t05_denominator_audit"][
                "standardized_branch_contact_atom_denominator"
            ],
            287,
        )
        self.assertEqual(
            honest_contract_bytes["t05_denominator_audit"][
                "as_output_branch_contact_atom_denominator"
            ],
            284,
        )
        self.assertEqual(
            honest_contract_bytes["t05_denominator_audit"][
                "denominator_delta_standardized_minus_as_output"
            ],
            3,
        )
        honest_verify_bytes = (
            verify_t05_and_covalent_geometry_evaluator_contract(
                honest_contract_bytes,
                standardized_coordinate_bytes=std_288_pdb,
                as_output_coordinate_bytes=as_out_285_pdb,
                expected_target_id="1SAR",
            )
        )
        _assert_result_free_invariants(self, honest_verify_bytes)
        self.assertIs(
            honest_verify_bytes["standardized_coordinate_bytes_verified"],
            True,
        )
        self.assertIs(
            honest_verify_bytes["as_output_coordinate_bytes_verified"],
            True,
        )

        honest_declared_only = (
            build_t05_and_covalent_geometry_evaluator_contract(
                target_id="1SAR",
                t05_branches=honest_285_branches,
                covalent_geometry_channels=covalent_285_channels,
            )
        )
        honest_replayed = verify_t05_and_covalent_geometry_evaluator_contract(
            honest_declared_only,
            standardized_coordinate_bytes=std_288_pdb,
            as_output_coordinate_bytes=as_out_285_pdb,
            expected_target_id="1SAR",
        )
        self.assertIs(
            honest_replayed["standardized_coordinate_bytes_verified"],
            True,
        )
        self.assertIs(
            honest_replayed["as_output_coordinate_bytes_verified"],
            True,
        )

        # Honest known scopes with omitted optional accounting triple preserve None fields:
        omitted_triple_branches = copy.deepcopy(honest_285_branches)
        for bid in REQUIRED_T05_BRANCH_IDS:
            for opt_key in (
                "included_atom_count",
                "excluded_atom_count",
                "total_model_atom_count",
            ):
                del omitted_triple_branches[bid][opt_key]
        omitted_triple_contract = (
            build_t05_and_covalent_geometry_evaluator_contract(
                target_id="1SAR",
                t05_branches=omitted_triple_branches,
                covalent_geometry_channels=covalent_285_channels,
                standardized_coordinate_bytes=std_288_pdb,
                as_output_coordinate_bytes=as_out_285_pdb,
            )
        )
        for br in omitted_triple_contract["t05_branches"]:
            self.assertIsNone(br["included_atom_count"])
            self.assertIsNone(br["excluded_atom_count"])
            self.assertIsNone(br["total_model_atom_count"])
        verify_t05_and_covalent_geometry_evaluator_contract(
            omitted_triple_contract,
            standardized_coordinate_bytes=std_288_pdb,
            as_output_coordinate_bytes=as_out_285_pdb,
            expected_target_id="1SAR",
        )

        # 2. Exact confirmed #1680 / PRIMARY4567-t05-count-probe counterexample:
        #    bound 285-atom PDB (284 non-water, 1 water) with as-output total=2, included=1,
        #    excluded=1, contact_atom_denominator=1 and false denominator delta 286 rejects at
        #    both builder and verifier:
        wrong_1_1_1_2_branches = copy.deepcopy(honest_285_branches)
        wrong_1_1_1_2_branches[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "contact_atom_denominator"
        ] = 1
        wrong_1_1_1_2_branches[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "included_atom_count"
        ] = 1
        wrong_1_1_1_2_branches[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "excluded_atom_count"
        ] = 1
        wrong_1_1_1_2_branches[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "total_model_atom_count"
        ] = 2

        # Without coordinate bytes, declared-only path remains allowed (recording unverified bytes):
        declared_only_wrong_1_1_1_2 = (
            build_t05_and_covalent_geometry_evaluator_contract(
                target_id="1SAR",
                t05_branches=wrong_1_1_1_2_branches,
                covalent_geometry_channels=covalent_285_channels,
            )
        )
        self.assertIs(
            declared_only_wrong_1_1_1_2["t05_branches"][1][
                "input_coordinate_bytes_verified"
            ],
            False,
        )
        self.assertEqual(
            declared_only_wrong_1_1_1_2["t05_denominator_audit"][
                "denominator_delta_standardized_minus_as_output"
            ],
            286,
        )

        with self.subTest("confirmed_1680_wrong_1_1_1_2_rejected_at_builder"):
            with self.assertRaisesRegex(
                ValueError,
                r"t05_branches\['as_output_coordinates'\]\.total_model_atom_count \(2\) "
                r"does not match supplied coordinate PDB inventory atom_count \(285\)",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=wrong_1_1_1_2_branches,
                    covalent_geometry_channels=covalent_285_channels,
                    standardized_coordinate_bytes=std_288_pdb,
                    as_output_coordinate_bytes=as_out_285_pdb,
                )

        with self.subTest(
            "confirmed_1680_wrong_1_1_1_2_rejected_at_verifier_on_declared_only_replay"
        ):
            with self.assertRaisesRegex(
                ValueError,
                r"t05_branches\['as_output_coordinates'\]\.total_model_atom_count \(2\) "
                r"does not match supplied coordinate PDB inventory atom_count \(285\)",
            ):
                verify_t05_and_covalent_geometry_evaluator_contract(
                    declared_only_wrong_1_1_1_2,
                    standardized_coordinate_bytes=std_288_pdb,
                    as_output_coordinate_bytes=as_out_285_pdb,
                    expected_target_id="1SAR",
                )

        forged_byte_verified_wrong_1_1_1_2 = copy.deepcopy(
            declared_only_wrong_1_1_1_2
        )
        forged_byte_verified_wrong_1_1_1_2["t05_branches"][0][
            "input_coordinate_bytes_verified"
        ] = True
        forged_byte_verified_wrong_1_1_1_2["t05_branches"][1][
            "input_coordinate_bytes_verified"
        ] = True
        forged_byte_verified_wrong_1_1_1_2["t05_precursor_lineage"][
            "heavy_atom_precursor_invariance_verified_from_bytes"
        ] = True
        forged_byte_verified_wrong_1_1_1_2["t05_precursor_lineage"][
            "transformation_lineage_status"
        ] = T05_TRANSFORMATION_LINEAGE_STATUS_HEAVY_INVARIANT_VERIFIED
        forged_no_sha = {
            k: v
            for k, v in forged_byte_verified_wrong_1_1_1_2.items()
            if k != "contract_receipt_sha256"
        }
        forged_byte_verified_wrong_1_1_1_2["contract_receipt_sha256"] = (
            canonical_json_sha256(forged_no_sha)
        )
        with self.subTest(
            "confirmed_1680_wrong_1_1_1_2_rejected_at_verifier_on_rehashed_byte_verified_contract"
        ):
            with self.assertRaisesRegex(
                ValueError,
                r"t05_branches\['as_output_coordinates'\]\.total_model_atom_count \(2\) "
                r"does not match supplied coordinate PDB inventory atom_count \(285\)",
            ):
                verify_t05_and_covalent_geometry_evaluator_contract(
                    forged_byte_verified_wrong_1_1_1_2,
                    standardized_coordinate_bytes=std_288_pdb,
                    as_output_coordinate_bytes=as_out_285_pdb,
                    expected_target_id="1SAR",
                )

        # 3. Wrong total_model_atom_count on standardized branch and wrong included/excluded split
        #    with matching total_model_atom_count=285 fail closed:
        wrong_std_total_branches = copy.deepcopy(honest_285_branches)
        wrong_std_total_branches[T05_BRANCH_STANDARDIZED_REDUCE_PROBE][
            "contact_atom_denominator"
        ] = 10
        wrong_std_total_branches[T05_BRANCH_STANDARDIZED_REDUCE_PROBE][
            "included_atom_count"
        ] = 10
        wrong_std_total_branches[T05_BRANCH_STANDARDIZED_REDUCE_PROBE][
            "excluded_atom_count"
        ] = 1
        wrong_std_total_branches[T05_BRANCH_STANDARDIZED_REDUCE_PROBE][
            "total_model_atom_count"
        ] = 11
        with self.subTest("wrong_standardized_total_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                r"t05_branches\['standardized_reduce_nuclear_noflip_probe'\]\."
                r"total_model_atom_count \(11\) does not match supplied coordinate "
                r"PDB inventory atom_count \(288\)",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=wrong_std_total_branches,
                    covalent_geometry_channels=covalent_285_channels,
                    standardized_coordinate_bytes=std_288_pdb,
                    as_output_coordinate_bytes=as_out_285_pdb,
                )

        wrong_split_same_total_branches = copy.deepcopy(honest_285_branches)
        wrong_split_same_total_branches[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "contact_atom_denominator"
        ] = 283
        wrong_split_same_total_branches[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "included_atom_count"
        ] = 283
        wrong_split_same_total_branches[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "excluded_atom_count"
        ] = 2
        wrong_split_same_total_branches[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "total_model_atom_count"
        ] = 285
        with self.subTest("wrong_non_water_water_split_with_matching_total_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                r"t05_branches\['as_output_coordinates'\]\.contact_atom_denominator \(283\) "
                r"does not match supplied coordinate non-water atom count \(284\)",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=wrong_split_same_total_branches,
                    covalent_geometry_channels=covalent_285_channels,
                    standardized_coordinate_bytes=std_288_pdb,
                    as_output_coordinate_bytes=as_out_285_pdb,
                )

        # 4. Wrong known-scope contact_atom_denominator rejects even when optional accounting triple is omitted:
        for branch_key, bad_denom, expected_non_water in (
            (T05_BRANCH_AS_OUTPUT_COORDINATES, 1, 284),
            (T05_BRANCH_AS_OUTPUT_COORDINATES, 285, 284),
            (T05_BRANCH_STANDARDIZED_REDUCE_PROBE, 288, 287),
        ):
            bad_omitted_triple = copy.deepcopy(omitted_triple_branches)
            bad_omitted_triple[branch_key]["contact_atom_denominator"] = (
                bad_denom
            )
            declared_bad_omitted = (
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=bad_omitted_triple,
                    covalent_geometry_channels=covalent_285_channels,
                )
            )
            expected_re = (
                rf"t05_branches\['{re.escape(branch_key)}'\]\.contact_atom_denominator "
                rf"\({bad_denom}\) does not match supplied coordinate non-water atom count "
                rf"\({expected_non_water}\)"
            )
            with self.subTest(
                branch_id=branch_key,
                bad_denom_without_accounting_triple=bad_denom,
            ):
                with self.assertRaisesRegex(ValueError, expected_re):
                    build_t05_and_covalent_geometry_evaluator_contract(
                        target_id="1SAR",
                        t05_branches=bad_omitted_triple,
                        covalent_geometry_channels=covalent_285_channels,
                        standardized_coordinate_bytes=std_288_pdb,
                        as_output_coordinate_bytes=as_out_285_pdb,
                    )
                with self.assertRaisesRegex(ValueError, expected_re):
                    verify_t05_and_covalent_geometry_evaluator_contract(
                        declared_bad_omitted,
                        standardized_coordinate_bytes=std_288_pdb,
                        as_output_coordinate_bytes=as_out_285_pdb,
                        expected_target_id="1SAR",
                    )

        # 5. Unknown classifier scope: raw total_model_atom_count is checked against actual inventory
        #    atom_count when supplied, while no native Probe occupancy/altloc/contact mask is inferred:
        unknown_scope_honest_total = copy.deepcopy(honest_285_branches)
        unknown_scope_honest_total[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "atom_classifier_scope"
        ] = "custom_unassessed_probe_selection_scope"
        unknown_scope_honest_total[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "contact_atom_denominator"
        ] = 200
        unknown_scope_honest_total[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "included_atom_count"
        ] = 200
        unknown_scope_honest_total[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "excluded_atom_count"
        ] = 85
        unknown_scope_honest_total[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "total_model_atom_count"
        ] = 285
        unknown_scope_contract = (
            build_t05_and_covalent_geometry_evaluator_contract(
                target_id="1SAR",
                t05_branches=unknown_scope_honest_total,
                covalent_geometry_channels=covalent_285_channels,
                standardized_coordinate_bytes=std_288_pdb,
                as_output_coordinate_bytes=as_out_285_pdb,
            )
        )
        self.assertEqual(
            unknown_scope_contract["t05_branches"][1]["atom_classifier_scope"],
            "custom_unassessed_probe_selection_scope",
        )
        self.assertEqual(
            unknown_scope_contract["t05_branches"][1][
                "contact_atom_denominator"
            ],
            200,
        )
        verify_t05_and_covalent_geometry_evaluator_contract(
            unknown_scope_contract,
            standardized_coordinate_bytes=std_288_pdb,
            as_output_coordinate_bytes=as_out_285_pdb,
            expected_target_id="1SAR",
        )

        unknown_scope_bad_total = copy.deepcopy(unknown_scope_honest_total)
        unknown_scope_bad_total[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "contact_atom_denominator"
        ] = 80
        unknown_scope_bad_total[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "included_atom_count"
        ] = 80
        unknown_scope_bad_total[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "excluded_atom_count"
        ] = 20
        unknown_scope_bad_total[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "total_model_atom_count"
        ] = 100
        declared_unknown_bad_total = (
            build_t05_and_covalent_geometry_evaluator_contract(
                target_id="1SAR",
                t05_branches=unknown_scope_bad_total,
                covalent_geometry_channels=covalent_285_channels,
            )
        )
        with self.subTest("unknown_scope_wrong_total_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                r"t05_branches\['as_output_coordinates'\]\.total_model_atom_count \(100\) "
                r"does not match supplied coordinate PDB inventory atom_count \(285\)",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=unknown_scope_bad_total,
                    covalent_geometry_channels=covalent_285_channels,
                    standardized_coordinate_bytes=std_288_pdb,
                    as_output_coordinate_bytes=as_out_285_pdb,
                )
            with self.assertRaisesRegex(
                ValueError,
                r"t05_branches\['as_output_coordinates'\]\.total_model_atom_count \(100\) "
                r"does not match supplied coordinate PDB inventory atom_count \(285\)",
            ):
                verify_t05_and_covalent_geometry_evaluator_contract(
                    declared_unknown_bad_total,
                    standardized_coordinate_bytes=std_288_pdb,
                    as_output_coordinate_bytes=as_out_285_pdb,
                    expected_target_id="1SAR",
                )

        # 6. Unsupported supplied coordinate shape (mmCIF text bytes with matching SHA-256)
        #    is rejected contextually using the existing PDB inventory parser:
        mmcif_bytes = (
            b"data_anon_model\n"
            b"loop_ _atom_site.group_PDB _atom_site.id _atom_site.type_symbol\n"
            b"ATOM 1 N\n"
        )
        mmcif_sha = sha256_bytes(mmcif_bytes)
        mmcif_branches = copy.deepcopy(honest_285_branches)
        mmcif_branches[T05_BRANCH_AS_OUTPUT_COORDINATES][
            "input_coordinate_sha256"
        ] = mmcif_sha
        mmcif_branches[T05_BRANCH_STANDARDIZED_REDUCE_PROBE][
            "transformation_input_coordinate_sha256"
        ] = mmcif_sha
        mmcif_covalent = copy.deepcopy(covalent_285_channels)
        for cid in REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS:
            mmcif_covalent[cid]["input_coordinate_sha256"] = mmcif_sha
        with self.subTest("unsupported_mmcif_coordinate_shape_rejected_contextually"):
            with self.assertRaisesRegex(
                ValueError,
                r"t05_branches\['as_output_coordinates'\] coordinate bytes failed "
                r"PDB atom-inventory validation: .*mmCIF is rejected",
            ):
                build_t05_and_covalent_geometry_evaluator_contract(
                    target_id="1SAR",
                    t05_branches=mmcif_branches,
                    covalent_geometry_channels=mmcif_covalent,
                    as_output_coordinate_bytes=mmcif_bytes,
                )

    @staticmethod
    def _build_t16_homodimer_pdb_bytes(
        *,
        coord_shift: float = 0.0,
        truncate_chain_b: bool = False,
    ) -> bytes:
        """Build an owned T16 homodimer PDB with chains ['B', 'A'] in traversal order.

        - Chain B appears before chain A in file traversal order (#1553).
        - Within each chain, residue 10 (ALA, 5 heavy atoms) appears before
          residue 9 (GLY, 4 heavy atoms) so file-traversal sequence ['ALA', 'GLY']
          differs from sorted resseq order ['GLY', 'ALA'].
        - Chain A ALA 10 includes two uppercase H/D atoms (H1, D2) so total
          amino-acid input atoms = 20 while effective SASA heavy atoms = 18
          (9 on B + 9 on A; #1556, #1565).
        - Includes distinct 4-field heterogens (LIG and NAG at A 101) and waters
          (two atoms in HOH A 201 plus DOD A 201) sharing 3-field positions (#1563, #1564).
        """
        raw_lines: list[str] = []
        serial = 1

        def _add_ala_10(chain_id: str, x_base: float) -> None:
            nonlocal serial
            for atom_name, dx, dy, dz, elem in (
                ("N", 0.0, 0.0, 0.0, "N"),
                ("CA", 1.1, 0.0, 0.0, "C"),
                ("C", 1.85, 1.3, 0.0, "C"),
                ("O", 1.35, 2.4, 0.0, "O"),
                ("CB", 1.7, -1.1, -0.9, "C"),
            ):
                raw_lines.append(
                    _pdb_line(
                        record_type="ATOM",
                        serial=serial,
                        atom_name=atom_name,
                        resname="ALA",
                        chain_id=chain_id,
                        resseq=10,
                        x=x_base + dx + coord_shift,
                        y=2.5 + dy,
                        z=3.75 + dz,
                        occupancy=1.00,
                        b_iso=22.0,
                        element=elem,
                    )
                )
                serial += 1

        def _add_gly_9(chain_id: str, x_base: float) -> None:
            nonlocal serial
            for atom_name, dx, dy, dz, elem in (
                ("N", 0.0, 3.0, 0.0, "N"),
                ("CA", 1.2, 3.8, 0.0, "C"),
                ("C", 2.4, 3.1, 0.0, "C"),
                ("O", 2.4, 1.9, 0.0, "O"),
            ):
                raw_lines.append(
                    _pdb_line(
                        record_type="ATOM",
                        serial=serial,
                        atom_name=atom_name,
                        resname="GLY",
                        chain_id=chain_id,
                        resseq=9,
                        x=x_base + dx + coord_shift,
                        y=2.5 + dy,
                        z=3.75 + dz,
                        occupancy=1.00,
                        b_iso=24.0,
                        element=elem,
                    )
                )
                serial += 1

        # Chain B first in file traversal order:
        _add_ala_10("B", 10.0)
        if not truncate_chain_b:
            _add_gly_9("B", 10.0)
        raw_lines.append(f"TER   {serial:>5d}      GLY B   9")
        serial += 1

        # Chain A second in file traversal order, with 2 uppercase H/D atoms on ALA 10:
        _add_ala_10("A", 1.0)
        for h_name, dx, elem in (("H1", 0.2, "H"), ("D2", 0.4, "D")):
            raw_lines.append(
                _pdb_line(
                    record_type="ATOM",
                    serial=serial,
                    atom_name=h_name,
                    resname="ALA",
                    chain_id="A",
                    resseq=10,
                    x=1.0 + dx + coord_shift,
                    y=2.1,
                    z=3.2,
                    occupancy=1.00,
                    b_iso=18.0,
                    element=elem,
                )
            )
            serial += 1
        _add_gly_9("A", 1.0)
        raw_lines.append(f"TER   {serial:>5d}      GLY A   9")
        serial += 1

        # Distinct 4-field heterogens sharing 3-field (A, 101, '') (#1564):
        for resname, dx in (("LIG", 0.0), ("NAG", 1.5)):
            raw_lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name="C1",
                    resname=resname,
                    chain_id="A",
                    resseq=101,
                    x=20.0 + dx + coord_shift,
                    y=5.0,
                    z=5.0,
                    occupancy=1.00,
                    b_iso=30.0,
                    element="C",
                )
            )
            serial += 1

        # Multi-atom water HOH A 201 + distinct 4-field water DOD A 201 (#1563, #1564):
        for atom_name, resname, dx, elem in (
            ("O", "HOH", 0.0, "O"),
            ("H1", "HOH", 0.8, "H"),
            ("O", "DOD", 2.5, "O"),
        ):
            raw_lines.append(
                _pdb_line(
                    record_type="HETATM",
                    serial=serial,
                    atom_name=atom_name,
                    resname=resname,
                    chain_id="A",
                    resseq=201,
                    x=30.0 + dx + coord_shift,
                    y=6.0,
                    z=6.0,
                    occupancy=1.00,
                    b_iso=35.0,
                    element=elem,
                )
            )
            serial += 1

        raw_lines.append("END")
        return ("\n".join(raw_lines) + "\n").encode("ascii")

    @staticmethod
    def _expected_t16_homodimer_literal_5keys() -> (
        tuple[list[list[Any]], list[list[Any]], list[list[Any]]]
    ):
        expected_a = [
            ["A", 9, "", "GLY", "C"],
            ["A", 9, "", "GLY", "CA"],
            ["A", 9, "", "GLY", "N"],
            ["A", 9, "", "GLY", "O"],
            ["A", 10, "", "ALA", "C"],
            ["A", 10, "", "ALA", "CA"],
            ["A", 10, "", "ALA", "CB"],
            ["A", 10, "", "ALA", "N"],
            ["A", 10, "", "ALA", "O"],
        ]
        expected_b = [
            ["B", 9, "", "GLY", "C"],
            ["B", 9, "", "GLY", "CA"],
            ["B", 9, "", "GLY", "N"],
            ["B", 9, "", "GLY", "O"],
            ["B", 10, "", "ALA", "C"],
            ["B", 10, "", "ALA", "CA"],
            ["B", 10, "", "ALA", "CB"],
            ["B", 10, "", "ALA", "N"],
            ["B", 10, "", "ALA", "O"],
        ]
        return expected_a, expected_b, expected_a + expected_b

    def _require_pinned_t16_biotite(self) -> None:
        """Skip T16 Biotite 1.7.1 fixture tests when optional pinned biotite==1.7.1 metadata is absent or has another version."""
        try:
            installed_biotite = importlib.metadata.version("biotite")
        except importlib.metadata.PackageNotFoundError:
            self.skipTest(
                f"T16 fixture requires optional biotite=={T16_BIOTITE_SASA_VERSION} "
                "(installed: absent)"
            )
        if installed_biotite != T16_BIOTITE_SASA_VERSION:
            self.skipTest(
                f"T16 fixture requires optional biotite=={T16_BIOTITE_SASA_VERSION} "
                f"(installed: {installed_biotite})"
            )
        import biotite.structure as _struc  # noqa: F401

    def test_15_t16_byte_verified_inventories_symmetric_mappings_and_unified_contract_positives(
        self,
    ) -> None:
        self._require_pinned_t16_biotite()
        ref_pdb = self._build_t16_homodimer_pdb_bytes(coord_shift=0.0)
        cand_pdb = self._build_t16_homodimer_pdb_bytes(coord_shift=0.25)
        expected_a_5keys, expected_b_5keys, expected_pair_ab_5keys = (
            self._expected_t16_homodimer_literal_5keys()
        )
        self.assertEqual(len(expected_a_5keys), 9)
        self.assertEqual(len(expected_b_5keys), 9)
        self.assertEqual(len(expected_pair_ab_5keys), 18)

        ref_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            model_bytes=ref_pdb,
        )
        cand_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=cand_pdb,
        )
        _assert_result_free_invariants(self, ref_inv)
        _assert_result_free_invariants(self, cand_inv)
        self.assertEqual(ref_inv["schema"], T16_CHAIN_SEQUENCE_INVENTORY_SCHEMA)
        self.assertEqual(
            ref_inv["observed_sequence_order_policy"],
            T16_OBSERVED_SEQUENCE_ORDER_POLICY,
        )
        self.assertEqual(
            ref_inv["residue_membership_policy"],
            T16_RESIDUE_MEMBERSHIP_POLICY,
        )
        self.assertEqual(
            ref_inv["conformer_handling_policy"],
            T16_CONFORMER_HANDLING_POLICY,
        )
        self.assertEqual(
            ref_inv["biotite_get_structure_default_altloc_policy"],
            T16_BIOTITE_GET_STRUCTURE_DEFAULT_ALTLOC_POLICY,
        )
        self.assertEqual(
            ref_inv["hydrogen_element_case_policy"],
            T16_HYDROGEN_ELEMENT_CASE_POLICY,
        )
        sasa_policy = ref_inv["sasa_input_vs_effective_population_policy"]
        self.assertEqual(
            sasa_policy["sasa_vdw_radii_model"],
            T16_SASA_VDW_RADII_MODEL,
        )
        self.assertIs(
            sasa_policy["effective_sasa_excludes_hydrogen_and_deuterium"],
            True,
        )
        self.assertIs(
            sasa_policy[
                "effective_sasa_filter_heavy_requires_uppercase_H_or_D"
            ],
            True,
        )
        self.assertIs(ref_inv["source_completeness_verified"], True)
        self.assertIs(ref_inv["parent_bytes_verified"], True)
        self.assertEqual(
            ref_inv["source_completeness_status"],
            T16_SOURCE_COMPLETENESS_VERIFIED_BYTES,
        )
        self.assertEqual(
            ref_inv["amino_acid_altloc_status"],
            T16_AMINO_ACID_ALTLOC_STATUS_VERIFIED,
        )
        self.assertEqual(
            ref_inv["amino_acid_hydrogen_element_case_status"],
            T16_AMINO_ACID_HYDROGEN_CASE_STATUS_VERIFIED,
        )
        self.assertEqual(
            ref_inv["whole_assembly_completeness_status"],
            T16_WHOLE_ASSEMBLY_COMPLETENESS_STATUS_UNASSESSED,
        )

        # Unsorted file-traversal chain order ['B', 'A'] and residue order ['ALA', 'GLY'], with canonical JSON sorting dict keys (#1553):
        self.assertEqual(ref_inv["observed_protein_chains"], ["B", "A"])
        self.assertEqual(
            list(ref_inv["chain_residue_sequences"].keys()),
            ["B", "A"],
        )
        self.assertEqual(
            ref_inv["chain_residue_sequences"],
            {"B": ["ALA", "GLY"], "A": ["ALA", "GLY"]},
        )
        self.assertEqual(
            ref_inv["traversal_matches_sorted_by_chain"],
            {"B": False, "A": False},
        )
        raw_json_str = canonical_json_bytes(ref_inv).decode("utf-8")
        self.assertIn('"observed_protein_chains":["B","A"]', raw_json_str)
        self.assertIn(
            '"chain_residue_sequences":{"A":["ALA","GLY"],"B":["ALA","GLY"]}',
            raw_json_str,
        )

        # Independent 18-heavy vs 20-input amino-acid atom count verification (#1556, #1565):
        self.assertEqual(
            ref_inv["amino_acid_input_atom_count_by_chain"],
            {"B": 9, "A": 11},
        )
        self.assertEqual(
            sum(ref_inv["amino_acid_input_atom_count_by_chain"].values()),
            20,
        )
        self.assertEqual(
            ref_inv["amino_acid_hydrogen_or_deuterium_atom_count_by_chain"],
            {"B": 0, "A": 2},
        )
        self.assertEqual(
            ref_inv["protein_heavy_5keys_by_chain"],
            {"B": expected_b_5keys, "A": expected_a_5keys},
        )
        self.assertEqual(
            {
                c: len(keys)
                for c, keys in ref_inv["protein_heavy_5keys_by_chain"].items()
            },
            {"B": 9, "A": 9},
        )
        self.assertEqual(
            sum(
                len(keys)
                for keys in ref_inv["protein_heavy_5keys_by_chain"].values()
            ),
            18,
        )
        self.assertEqual(
            ref_inv["heterogen_residue_keys"],
            [["A", 101, "", "LIG"], ["A", 101, "", "NAG"]],
        )
        self.assertEqual(
            ref_inv["water_residue_keys"],
            [["A", 201, "", "DOD"], ["A", 201, "", "HOH"]],
        )
        self.assertEqual(
            ref_inv["non_amino_acid_atom_record_residue_keys"],
            [],
        )

        replayed_ref = verify_t16_chain_sequence_inventory_record(
            ref_inv,
            model_bytes=ref_pdb,
        )
        self.assertEqual(replayed_ref, ref_inv)

        # Reference sequence-equivalent mapping enumeration and imperfect candidate sequence (chain B truncated to ['ALA']) retaining reference equivalence:
        ref_enum = compute_t16_expected_sequence_equivalent_mappings(
            reference_chain_sequences=ref_inv["chain_residue_sequences"],
            reference_observed_protein_chains=ref_inv["observed_protein_chains"],
            selected_candidate_chains=["A", "B"],
            baseline_reference_chains=["A", "B"],
        )
        self.assertEqual(ref_enum["expected_permutation_count"], 2)
        self.assertEqual(ref_enum["equivalence_class_sizes"], [2])
        self.assertEqual(
            ref_enum["expected_canonical_mappings"],
            ["AB:AB", "AB:BA"],
        )
        self.assertEqual(
            ref_enum["reference_equivalence_classes"][0]["reference_chains"],
            ["A", "B"],
        )

        imperfect_cand_pdb = self._build_t16_homodimer_pdb_bytes(
            coord_shift=0.5,
            truncate_chain_b=True,
        )
        imperfect_cand_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=imperfect_cand_pdb,
        )
        self.assertEqual(
            imperfect_cand_inv["chain_residue_sequences"],
            {"B": ["ALA"], "A": ["ALA", "GLY"]},
        )
        imperfect_mapping_contract = (
            build_t16_symmetric_mapping_and_headline_contract(
                target_id="T16_DIMER",
                reference_sequence_inventory=ref_inv,
                candidate_sequence_inventory=imperfect_cand_inv,
                reference_model_bytes=ref_pdb,
                candidate_model_bytes=imperfect_cand_pdb,
                selected_candidate_chains=["A", "B"],
                baseline_reference_chains=["A", "B"],
                submitted_mapping_controls=[
                    {"interface_id": "iface_AB_canonical", "mapping": "AB:AB"},
                    {"interface_id": "iface_BA_swapped", "mapping": "AB:BA"},
                ],
                headline_interface_id="iface_AB_canonical",
                headline_mapping="AB:AB",
                headline_selection_reason_kind=(
                    "prerecorded_reference_canonical_order"
                ),
                headline_selection_reason=(
                    "Reference equivalence retained despite candidate chain B truncation."
                ),
            )
        )
        self.assertEqual(
            imperfect_mapping_contract["expected_permutation_count"],
            2,
        )
        self.assertEqual(
            imperfect_mapping_contract["expected_canonical_mappings"],
            ["AB:AB", "AB:BA"],
        )
        self.assertIs(
            imperfect_mapping_contract[
                "reference_equivalence_preserved_despite_candidate_differences"
            ],
            True,
        )
        self.assertEqual(
            imperfect_mapping_contract[
                "candidate_vs_reference_sequence_differences"
            ],
            [
                {
                    "candidate_chain": "B",
                    "baseline_reference_chain": "B",
                    "candidate_residue_count": 1,
                    "reference_residue_count": 2,
                    "length_differs": True,
                    "sequence_differs": True,
                }
            ],
        )
        self.assertEqual(
            verify_t16_symmetric_mapping_and_headline_contract(
                imperfect_mapping_contract,
                reference_sequence_inventory=ref_inv,
                candidate_sequence_inventory=imperfect_cand_inv,
                reference_model_bytes=ref_pdb,
                candidate_model_bytes=imperfect_cand_pdb,
            ),
            imperfect_mapping_contract,
        )

        # Independent headline source record + symmetric mapping contract:
        headline_src = build_t16_independent_headline_selection_source_record(
            target_id="T16_DIMER",
            selected_candidate_chains=["A", "B"],
            headline_interface_id="iface_AB_canonical",
            headline_mapping="AB:AB",
            selection_reason_kind="prerecorded_target_manifest_binding",
            selection_reason=(
                "Prerecorded canonical biological dimer order AB:AB in target manifest."
            ),
            prerecorded_provenance_id="target_manifest_T16_DIMER_v1",
        )
        _assert_result_free_invariants(self, headline_src)
        self.assertEqual(
            headline_src["schema"],
            T16_INDEPENDENT_HEADLINE_SOURCE_SCHEMA,
        )
        self.assertEqual(
            headline_src["headline_canonical_mapping"],
            "AB:AB",
        )
        self.assertEqual(
            headline_src["headline_candidate_to_reference"],
            {"A": "A", "B": "B"},
        )
        self.assertIs(
            headline_src["independent_prerecorded_provenance_verified"],
            False,
        )
        self.assertIs(
            headline_src["source_hash_alone_proves_independent_preregistration"],
            False,
        )
        self.assertEqual(
            headline_src["remaining_pre_execution_authority_requirement"],
            T16_PRE_EXECUTION_HEADLINE_AUTHORITY_REQUIREMENT,
        )
        self.assertEqual(
            verify_t16_independent_headline_selection_source_record(
                headline_src
            ),
            headline_src,
        )

        mapping_contract = build_t16_symmetric_mapping_and_headline_contract(
            target_id="T16_DIMER",
            reference_sequence_inventory=ref_inv,
            candidate_sequence_inventory=cand_inv,
            reference_model_bytes=ref_pdb,
            candidate_model_bytes=cand_pdb,
            selected_candidate_chains=["A", "B"],
            baseline_reference_chains=["A", "B"],
            submitted_mapping_controls=[
                {"interface_id": "iface_BA_swapped", "mapping": "AB:BA"},
                {"interface_id": "iface_AB_canonical", "mapping": "AB:AB"},
            ],
            headline_interface_id="iface_AB_canonical",
            headline_mapping="AB:AB",
            headline_selection_reason_kind="prerecorded_target_manifest_binding",
            headline_selection_reason=(
                "Prerecorded canonical biological dimer order AB:AB in target manifest."
            ),
            independent_headline_source_record=headline_src,
        )
        _assert_result_free_invariants(self, mapping_contract)
        self.assertEqual(
            mapping_contract["schema"],
            T16_SYMMETRIC_MAPPING_HEADLINE_CONTRACT_SCHEMA,
        )
        self.assertEqual(
            mapping_contract["mapping_scope"],
            T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE,
        )
        self.assertEqual(
            mapping_contract["permutation_enumeration_status"],
            T16_PERMUTATION_ENUMERATION_STATUS_COMPLETE,
        )
        self.assertEqual(
            mapping_contract["submitted_canonical_mapping_order"],
            ["AB:BA", "AB:AB"],
        )
        self.assertEqual(
            mapping_contract["expected_canonical_mappings"],
            ["AB:AB", "AB:BA"],
        )
        self.assertIs(mapping_contract["mapping_coverage_verified"], True)
        self.assertEqual(
            mapping_contract["headline_selection"][
                "headline_source_binding_status"
            ],
            T16_HEADLINE_SOURCE_BINDING_STATUS_BOUND,
        )
        self.assertEqual(
            mapping_contract["headline_selection"][
                "headline_independence_verification_status"
            ],
            T16_HEADLINE_INDEPENDENCE_SOURCE_BOUND,
        )
        self.assertIs(
            mapping_contract["headline_selection"][
                "headline_selected_by_submission_order"
            ],
            False,
        )
        self.assertIs(
            mapping_contract["headline_selection"][
                "headline_selected_by_score_maximization"
            ],
            False,
        )
        self.assertEqual(
            verify_t16_symmetric_mapping_and_headline_contract(
                mapping_contract,
                reference_sequence_inventory=ref_inv,
                candidate_sequence_inventory=cand_inv,
                reference_model_bytes=ref_pdb,
                candidate_model_bytes=cand_pdb,
            ),
            mapping_contract,
        )

        # Matched-population two-sided BSA vs. 2 * PISA contract (integer 800.0 and fractional 800.1 vs 800.125; #1557):
        cand_sha = sha256_bytes(cand_pdb)
        pop_desc = {
            "input_model_sha256": cand_sha,
            "bound_model_num": 1,
            "chains": ["A", "B"],
            "assembly_instance_id": "asu_dimer_1",
            "chain_1_symmetry_operator": T16_IDENTITY_SYMMETRY_OPERATOR,
            "chain_2_symmetry_operator": T16_IDENTITY_SYMMETRY_OPERATOR,
            "requires_symmetry_expansion": False,
            "is_same_molecule_fragment_pair": False,
            "selection_scope": T16_INTERFACE_SELECTION_SCOPE_PROTEIN_ONLY,
            "included_heterogen_residue_keys": [],
            "included_water_residue_keys": [],
            "included_atom_5keys": expected_pair_ab_5keys,
        }
        bsa_contract = build_t16_bsa_pisa_population_and_arithmetic_contract(
            target_id="T16_DIMER",
            interface_id="iface_AB_canonical",
            biotite_population=pop_desc,
            pisa_population=pop_desc,
            candidate_sequence_inventory=cand_inv,
            candidate_model_bytes=cand_pdb,
            arithmetic_verification_inputs={
                "input_origin": T16_SYNTHETIC_ARITHMETIC_INPUT_ORIGIN,
                "separated_sasa_a2": 2300.0,
                "complex_sasa_a2": 1500.0,
                "pisa_per_side_interface_area_a2": 400.0,
                "reported_biotite_bsa_a2": 800.0,
                "reported_pisa_two_sided_bsa_a2": 800.0,
            },
            require_matched_population=True,
            require_byte_verified_population=True,
        )
        _assert_result_free_invariants(self, bsa_contract)
        self.assertEqual(
            bsa_contract["schema"],
            T16_BSA_PISA_POPULATION_CONTRACT_SCHEMA,
        )
        self.assertIs(
            bsa_contract["population_match_audit"]["exact_population_matched"],
            True,
        )
        self.assertIs(
            bsa_contract["population_match_audit"]["population_byte_verified"],
            True,
        )
        self.assertEqual(
            bsa_contract["cross_oracle_comparability_status"],
            T16_COMPARABILITY_STATUS_COMPARABLE,
        )
        self.assertEqual(
            bsa_contract["biotite_sasa_channel_spec"]["formula"],
            T16_BIOTITE_BSA_FORMULA,
        )
        arith = bsa_contract["arithmetic_verification"]
        self.assertEqual(arith["recomputed_biotite_two_sided_bsa_a2"], 800.0)
        self.assertEqual(arith["recomputed_biotite_unrounded_bsa_a2"], 800.0)
        self.assertEqual(
            arith["recomputed_biotite_helper_rounded_bsa_a2"],
            800.0,
        )
        self.assertIs(arith["biotite_unrounded_equals_helper_rounded"], True)
        self.assertEqual(arith["reported_biotite_bsa_a2"], 800.0)
        self.assertEqual(arith["recomputed_pisa_two_sided_bsa_a2"], 800.0)
        self.assertEqual(arith["two_sided_abs_difference_a2"], 0.0)
        self.assertIs(arith["numeric_two_sided_areas_equal"], True)
        self.assertEqual(
            verify_t16_bsa_pisa_population_and_arithmetic_contract(
                bsa_contract,
                candidate_sequence_inventory=cand_inv,
                candidate_model_bytes=cand_pdb,
                require_matched_population=True,
                require_byte_verified_population=True,
            ),
            bsa_contract,
        )

        # Fractional BSA reporting convention (#1557 / Task 3139): 2300.125 - 1500.0 -> reported 800.1, unrounded 800.125:
        fractional_bsa = build_t16_bsa_pisa_population_and_arithmetic_contract(
            target_id="T16_DIMER",
            interface_id="iface_AB_canonical",
            biotite_population=pop_desc,
            pisa_population=pop_desc,
            candidate_sequence_inventory=cand_inv,
            candidate_model_bytes=cand_pdb,
            arithmetic_verification_inputs={
                "input_origin": T16_SYNTHETIC_ARITHMETIC_INPUT_ORIGIN,
                "separated_sasa_a2": 2300.125,
                "complex_sasa_a2": 1500.0,
                "pisa_per_side_interface_area_a2": 400.05,
                "reported_biotite_bsa_a2": 800.1,
                "reported_pisa_two_sided_bsa_a2": 800.1,
            },
            require_matched_population=True,
            require_byte_verified_population=True,
        )
        frac_arith = fractional_bsa["arithmetic_verification"]
        self.assertEqual(
            frac_arith["recomputed_biotite_two_sided_bsa_a2"],
            800.1,
        )
        self.assertEqual(frac_arith["reported_biotite_bsa_a2"], 800.1)
        self.assertEqual(
            frac_arith["recomputed_biotite_unrounded_bsa_a2"],
            800.125,
        )
        self.assertIs(
            frac_arith["biotite_unrounded_equals_helper_rounded"],
            False,
        )
        self.assertAlmostEqual(
            frac_arith["two_sided_abs_difference_a2"],
            0.0,
            places=12,
        )
        self.assertAlmostEqual(
            frac_arith["unrounded_two_sided_abs_difference_a2"],
            0.025,
            places=12,
        )
        self.assertIs(frac_arith["numeric_two_sided_areas_equal"], True)
        self.assertIs(
            frac_arith["unrounded_numeric_two_sided_areas_equal"],
            False,
        )
        self.assertEqual(
            verify_t16_bsa_pisa_population_and_arithmetic_contract(
                fractional_bsa,
                candidate_sequence_inventory=cand_inv,
                candidate_model_bytes=cand_pdb,
                require_matched_population=True,
                require_byte_verified_population=True,
            ),
            fractional_bsa,
        )

        # Unified T16 interface and assembly evaluator contract + Stage 2 readout hash (#1559):
        _, _, _, _, stage2_readout = self._valid_t05_and_covalent_inputs()
        unified = build_t16_interface_and_assembly_evaluator_contract(
            target_id="T16_DIMER",
            reference_sequence_inventory=ref_inv,
            candidate_sequence_inventory=cand_inv,
            symmetric_mapping_and_headline_contract=mapping_contract,
            bsa_pisa_population_and_arithmetic_contract=bsa_contract,
            reference_model_bytes=ref_pdb,
            candidate_model_bytes=cand_pdb,
            stage2_readout_contract=stage2_readout,
            require_byte_verified_completeness=True,
            require_matched_bsa_pisa_population=True,
            require_complete_mapping_coverage=True,
        )
        _assert_result_free_invariants(self, unified)
        self.assertEqual(
            unified["schema"],
            T16_INTERFACE_EVALUATOR_CONTRACT_SCHEMA,
        )
        self.assertEqual(unified["task_id"], T16_TASK_ID)
        self.assertEqual(
            unified["evaluation_ids"],
            list(T16_EVALUATION_IDS),
        )
        self.assertEqual(
            unified["stage2_readout_contract_sha256"],
            canonical_json_sha256(stage2_readout),
        )
        self.assertEqual(unified["pass_criterion_bindings"], [])
        self.assertIs(unified["native_dockq_execution_verified"], False)
        self.assertIs(unified["native_pisa_execution_verified"], False)
        self.assertIs(unified["native_execution_verified"], False)
        self.assertIs(unified["trial_interface_outcomes_computed"], False)

        verify_rec = verify_t16_interface_and_assembly_evaluator_contract(
            unified,
            reference_model_bytes=ref_pdb,
            candidate_model_bytes=cand_pdb,
            stage2_readout_contract=stage2_readout,
        )
        _assert_result_free_invariants(self, verify_rec)
        self.assertEqual(
            verify_rec["schema"],
            T16_INTERFACE_EVALUATOR_VERIFY_RECEIPT_SCHEMA,
        )
        self.assertIs(verify_rec["reference_bytes_verified"], True)
        self.assertIs(verify_rec["candidate_bytes_verified"], True)
        self.assertIs(verify_rec["stage2_readout_contract_bound"], True)
        self.assertEqual(
            verify_rec["stage2_readout_contract_sha256"],
            canonical_json_sha256(stage2_readout),
        )

    def test_attested_t16_requires_positive_model_selector(self) -> None:
        inputs = dict(
            model_role="reference",
            declared_chain_sequences={"A": ["ALA", "GLY"]},
            observed_protein_chains=["A"],
            expected_model_sha256="a" * 64,
            require_byte_verified_completeness=False,
        )
        for value in (None, 1, 2):
            with self.subTest(selector=value):
                record = derive_t16_chain_sequence_inventory(
                    bound_model_num=value, **inputs
                )
                self.assertEqual(record["bound_model_num"], value or 1)
                self.assertIs(record["parent_bytes_verified"], False)
                self.assertIs(record["source_completeness_verified"], False)
                self.assertEqual(
                    verify_t16_chain_sequence_inventory_record(
                        record, model_bytes=None, require_byte_verified_completeness=False
                    ),
                    record,
                )
        for value in (0, -1, True, False, 1.0, "1"):
            with self.subTest(rejected_selector=value):
                with self.assertRaisesRegex(ValueError, "bound_model_num"):
                    derive_t16_chain_sequence_inventory(bound_model_num=value, **inputs)
                # Exercise the selector check on an internally consistent receipt.
                invalid = dict(record, bound_model_num=value)
                del invalid["inventory_receipt_sha256"]
                invalid["inventory_receipt_sha256"] = canonical_json_sha256(invalid)
                with self.assertRaisesRegex(ValueError, r"record\.bound_model_num"):
                    verify_t16_chain_sequence_inventory_record(
                        invalid,
                        model_bytes=None,
                        require_byte_verified_completeness=False,
                    )

    def test_16_t16_raw_parser_water_collision_biotite_membership_altloc_and_hydrogen_case_guards(
        self,
    ) -> None:
        self._require_pinned_t16_biotite()
        ref_pdb = self._build_t16_homodimer_pdb_bytes(coord_shift=0.0)
        ref_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            model_bytes=ref_pdb,
        )

        # 1. #1551: byte-verified inventory cannot replay without raw model_bytes, and forged byte flags fail closed:
        with self.subTest("byte_verified_inventory_replay_requires_model_bytes"):
            with self.assertRaisesRegex(
                ValueError,
                "requires raw model_bytes to verify a record claiming parent_bytes_verified=True / source_completeness_verified=True",
            ):
                verify_t16_chain_sequence_inventory_record(
                    ref_inv,
                    model_bytes=None,
                )

        attested_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            declared_chain_sequences={"B": ["ALA", "GLY"], "A": ["ALA", "GLY"]},
            observed_protein_chains=["B", "A"],
            require_byte_verified_completeness=False,
        )
        self.assertIs(attested_inv["source_completeness_verified"], False)
        self.assertIs(attested_inv["parent_bytes_verified"], False)
        self.assertEqual(
            attested_inv["source_completeness_status"],
            T16_SOURCE_COMPLETENESS_UNASSESSED,
        )
        self.assertEqual(
            attested_inv["amino_acid_altloc_status"],
            T16_AMINO_ACID_ALTLOC_STATUS_UNASSESSED,
        )
        self.assertEqual(
            attested_inv["amino_acid_hydrogen_element_case_status"],
            T16_AMINO_ACID_HYDROGEN_CASE_STATUS_UNASSESSED,
        )
        self.assertEqual(
            verify_t16_chain_sequence_inventory_record(
                attested_inv,
                model_bytes=None,
                require_byte_verified_completeness=False,
            ),
            attested_inv,
        )
        with self.subTest("attested_inventory_rejected_when_caller_requires_bytes"):
            with self.assertRaisesRegex(
                ValueError,
                "T16 sequence inventory has parent_bytes_verified=False, but require_byte_verified_completeness=True",
            ):
                verify_t16_chain_sequence_inventory_record(
                    attested_inv,
                    model_bytes=None,
                    require_byte_verified_completeness=True,
                )

        forged_attested = copy.deepcopy(attested_inv)
        forged_attested["parent_bytes_verified"] = True
        forged_attested["source_completeness_verified"] = True
        forged_attested["source_completeness_status"] = (
            T16_SOURCE_COMPLETENESS_VERIFIED_BYTES
        )
        forged_attested["completeness_claim_prohibited"] = False
        forged_attested["amino_acid_altloc_free_verified"] = True
        forged_attested["amino_acid_altloc_status"] = (
            T16_AMINO_ACID_ALTLOC_STATUS_VERIFIED
        )
        forged_attested["amino_acid_hydrogen_element_case_verified"] = True
        forged_attested["amino_acid_hydrogen_element_case_status"] = (
            T16_AMINO_ACID_HYDROGEN_CASE_STATUS_VERIFIED
        )
        forged_no_sha = {
            k: v
            for k, v in forged_attested.items()
            if k != "inventory_receipt_sha256"
        }
        forged_attested["inventory_receipt_sha256"] = canonical_json_sha256(
            forged_no_sha
        )
        with self.subTest("forged_source_completeness_verified_without_bytes"):
            with self.assertRaisesRegex(
                ValueError,
                "requires raw model_bytes to verify a record claiming parent_bytes_verified=True / source_completeness_verified=True",
            ):
                verify_t16_chain_sequence_inventory_record(
                    forged_attested,
                    model_bytes=None,
                )

        # 2. #1550 & #1572: raw parser handles multi-model explicit slice (MODEL 2) and classifies WAT in water_residue_keys:
        model1_line = _pdb_line(
            record_type="ATOM",
            serial=1,
            atom_name="CA",
            resname="ALA",
            chain_id="A",
            resseq=1,
            x=1.0,
            y=2.0,
            z=3.0,
            occupancy=1.0,
            b_iso=20.0,
            element="C",
        )
        model2_line = _pdb_line(
            record_type="ATOM",
            serial=1,
            atom_name="CA",
            resname="GLY",
            chain_id="A",
            resseq=2,
            x=4.0,
            y=5.0,
            z=6.0,
            occupancy=1.0,
            b_iso=20.0,
            element="C",
        )
        wat_line = _pdb_line(
            record_type="HETATM",
            serial=2,
            atom_name="O",
            resname="WAT",
            chain_id="A",
            resseq=301,
            x=7.0,
            y=8.0,
            z=9.0,
            occupancy=1.0,
            b_iso=25.0,
            element="O",
        )
        multimodel_pdb = (
            "\n".join(
                [
                    "MODEL        1",
                    model1_line,
                    "ENDMDL",
                    "MODEL        2",
                    model2_line,
                    wat_line,
                    "ENDMDL",
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        with self.subTest("multimodel_rejected_under_single_model_default"):
            with self.assertRaisesRegex(
                ValueError,
                "Structure contains multiple models \\[1, 2\\]; T16 sequence and interface projection requires explicit bound_model_num",
            ):
                derive_t16_chain_sequence_inventory(
                    model_role="candidate",
                    model_bytes=multimodel_pdb,
                    multi_model_handling_policy=MULTI_MODEL_HANDLING_POLICY_SINGLE_MODEL_DEFAULT,
                )
        sliced_m2 = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=multimodel_pdb,
            bound_model_num=2,
            multi_model_handling_policy=MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE,
        )
        self.assertEqual(sliced_m2["bound_model_num"], 2)
        self.assertEqual(
            sliced_m2["chain_residue_sequences"],
            {"A": ["GLY"]},
        )
        self.assertEqual(
            sliced_m2["water_residue_keys"],
            [["A", 301, "", "WAT"]],
        )
        self.assertEqual(sliced_m2["heterogen_residue_keys"], [])

        # 3. #1556 & #1571: pinned Biotite 1.7.1 CCD-derived filter_amino_acids membership (all nine SEC, PYL, UNK, MSE, SEP, TPO, PTR, CSO, HIP included across ATOM/HETATM; nucleotide DA excluded):
        nine_aa_resnames = (
            "SEC",
            "PYL",
            "UNK",
            "MSE",
            "SEP",
            "TPO",
            "PTR",
            "CSO",
            "HIP",
        )
        special_aa_lines = [
            _pdb_line(
                record_type="HETATM" if resname == "MSE" else "ATOM",
                serial=idx,
                atom_name="CA",
                resname=resname,
                chain_id="A",
                resseq=idx,
                x=float(idx),
                y=1.0,
                z=1.0,
                occupancy=1.0,
                b_iso=20.0,
                element="C",
            )
            for idx, resname in enumerate(nine_aa_resnames, start=1)
        ]
        da_nucleotide_line = _pdb_line(
            record_type="ATOM",
            serial=10,
            atom_name="C1'",
            resname="DA",
            chain_id="A",
            resseq=10,
            x=10.0,
            y=1.0,
            z=1.0,
            occupancy=1.0,
            b_iso=20.0,
            element="C",
        )
        special_aa_pdb = (
            "\n".join([*special_aa_lines, da_nucleotide_line, "END"]) + "\n"
        ).encode("ascii")
        special_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=special_aa_pdb,
        )
        self.assertEqual(
            special_inv["chain_residue_sequences"],
            {
                "A": [
                    "SEC",
                    "PYL",
                    "UNK",
                    "MSE",
                    "SEP",
                    "TPO",
                    "PTR",
                    "CSO",
                    "HIP",
                ]
            },
        )
        self.assertEqual(
            special_inv["protein_heavy_5keys_by_chain"],
            {
                "A": [
                    ["A", 1, "", "SEC", "CA"],
                    ["A", 2, "", "PYL", "CA"],
                    ["A", 3, "", "UNK", "CA"],
                    ["A", 4, "", "MSE", "CA"],
                    ["A", 5, "", "SEP", "CA"],
                    ["A", 6, "", "TPO", "CA"],
                    ["A", 7, "", "PTR", "CA"],
                    ["A", 8, "", "CSO", "CA"],
                    ["A", 9, "", "HIP", "CA"],
                ]
            },
        )
        self.assertEqual(
            special_inv["hetatm_amino_acid_residue_keys"],
            [["A", 4, "", "MSE"]],
        )
        self.assertEqual(special_inv["heterogen_residue_keys"], [])
        self.assertEqual(
            special_inv["non_amino_acid_atom_record_residue_keys"],
            [["A", 10, "", "DA"]],
        )

        attested_mse = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            declared_chain_sequences={"A": ["ALA", "MSE"]},
            require_byte_verified_completeness=False,
        )
        self.assertEqual(
            attested_mse["chain_residue_sequences"],
            {"A": ["ALA", "MSE"]},
        )

        with self.subTest("non_amino_acid_da_in_declared_chain_sequences_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "declared_chain_sequences\\['A'\\]\\[1\\]='DA' is not recognized as an amino-acid residue by pinned biotite==1\\.7\\.1 filter_amino_acids",
            ):
                derive_t16_chain_sequence_inventory(
                    model_role="candidate",
                    declared_chain_sequences={"A": ["ALA", "DA"]},
                    require_byte_verified_completeness=False,
                )

        # 4. #1560: non-blank altloc on amino-acid heavy atom OR amino-acid hydrogen atom fails closed:
        altloc_heavy_pdb = (
            "\n".join(
                [
                    _pdb_line(
                        record_type="ATOM",
                        serial=1,
                        atom_name="CA",
                        altloc="A",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=1.0,
                        y=2.0,
                        z=3.0,
                        occupancy=0.6,
                        b_iso=20.0,
                        element="C",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        with self.subTest("nonblank_altloc_on_aa_heavy_atom_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "has nonblank altloc='A'",
            ):
                derive_t16_chain_sequence_inventory(
                    model_role="candidate",
                    model_bytes=altloc_heavy_pdb,
                )

        altloc_h_pdb = (
            "\n".join(
                [
                    _pdb_line(
                        record_type="ATOM",
                        serial=1,
                        atom_name="CA",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=1.0,
                        y=2.0,
                        z=3.0,
                        occupancy=1.0,
                        b_iso=20.0,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="ATOM",
                        serial=2,
                        atom_name="H1",
                        altloc="A",
                        resname="ALA",
                        chain_id="A",
                        resseq=10,
                        x=1.5,
                        y=2.0,
                        z=3.0,
                        occupancy=0.5,
                        b_iso=20.0,
                        element="H",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        with self.subTest("nonblank_altloc_on_aa_hydrogen_atom_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "has nonblank altloc='A'",
            ):
                derive_t16_chain_sequence_inventory(
                    model_role="candidate",
                    model_bytes=altloc_h_pdb,
                )

        # 5. #1563 & #1564: distinct 4-field residues (multi-atom HOH + LIG) at same 3-field position succeed; normalized HOH/hoh and LIG/lig collisions fail closed:
        same_pos3_distinct_rk4_pdb = (
            "\n".join(
                [
                    model1_line,
                    _pdb_line(
                        record_type="HETATM",
                        serial=2,
                        atom_name="O",
                        resname="HOH",
                        chain_id="A",
                        resseq=201,
                        x=10.0,
                        y=10.0,
                        z=10.0,
                        occupancy=1.0,
                        b_iso=30.0,
                        element="O",
                    ),
                    _pdb_line(
                        record_type="HETATM",
                        serial=3,
                        atom_name="H1",
                        resname="HOH",
                        chain_id="A",
                        resseq=201,
                        x=10.8,
                        y=10.0,
                        z=10.0,
                        occupancy=1.0,
                        b_iso=30.0,
                        element="H",
                    ),
                    _pdb_line(
                        record_type="HETATM",
                        serial=4,
                        atom_name="C1",
                        resname="LIG",
                        chain_id="A",
                        resseq=201,
                        x=12.0,
                        y=10.0,
                        z=10.0,
                        occupancy=1.0,
                        b_iso=30.0,
                        element="C",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        same_pos3_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=same_pos3_distinct_rk4_pdb,
        )
        self.assertEqual(
            same_pos3_inv["water_residue_keys"],
            [["A", 201, "", "HOH"]],
        )
        self.assertEqual(
            same_pos3_inv["heterogen_residue_keys"],
            [["A", 201, "", "LIG"]],
        )

        # 3024 ordinary water (HOH W 5) + multi-atom ligand (C1, N1 on LIG L 7) positive:
        ordinary_wat_multiatom_lig_pdb = (
            "\n".join(
                [
                    model1_line,
                    _pdb_line(
                        record_type="HETATM",
                        serial=2,
                        atom_name="O",
                        resname="HOH",
                        chain_id="W",
                        resseq=5,
                        x=15.21,
                        y=15.0,
                        z=15.0,
                        occupancy=1.0,
                        b_iso=20.0,
                        element="O",
                    ),
                    _pdb_line(
                        record_type="HETATM",
                        serial=3,
                        atom_name="C1",
                        resname="LIG",
                        chain_id="L",
                        resseq=7,
                        x=15.22,
                        y=15.0,
                        z=15.0,
                        occupancy=1.0,
                        b_iso=20.0,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="HETATM",
                        serial=4,
                        atom_name="N1",
                        resname="LIG",
                        chain_id="L",
                        resseq=7,
                        x=15.23,
                        y=15.0,
                        z=15.0,
                        occupancy=1.0,
                        b_iso=20.0,
                        element="N",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        ordinary_wat_lig_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=ordinary_wat_multiatom_lig_pdb,
        )
        self.assertEqual(
            ordinary_wat_lig_inv["water_residue_keys"],
            [["W", 5, "", "HOH"]],
        )
        self.assertEqual(
            ordinary_wat_lig_inv["heterogen_residue_keys"],
            [["L", 7, "", "LIG"]],
        )
        self.assertEqual(
            verify_t16_chain_sequence_inventory_record(
                ordinary_wat_lig_inv,
                model_bytes=ordinary_wat_multiatom_lig_pdb,
                require_byte_verified_completeness=True,
            ),
            ordinary_wat_lig_inv,
        )

        # 3021 / 3024 HOH vs hoh case-collision at W 5 (both atom_name='O') rejected both from raw bytes and with parent inventory_record:
        hoh_collision_pdb = (
            "\n".join(
                [
                    model1_line,
                    _pdb_line(
                        record_type="HETATM",
                        serial=2,
                        atom_name="O",
                        resname="HOH",
                        chain_id="W",
                        resseq=5,
                        x=15.0,
                        y=15.0,
                        z=15.0,
                        occupancy=1.0,
                        b_iso=20.0,
                        element="O",
                    ),
                    _pdb_line(
                        record_type="HETATM",
                        serial=3,
                        atom_name="O",
                        resname="hoh",
                        chain_id="W",
                        resseq=5,
                        x=15.0,
                        y=15.0,
                        z=15.0,
                        occupancy=1.0,
                        b_iso=20.0,
                        element="O",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        with self.subTest("normalized_hoh_case_collision_in_raw_pdb_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "HETATM residue \\(chain='W', resseq=5, icode='', resname='hoh'\\) in bound_model_num=1 has is_water=False, which conflicts with normalized residue name 'HOH' water classification",
            ):
                derive_t16_chain_sequence_inventory(
                    model_role="candidate",
                    model_bytes=hoh_collision_pdb,
                )

        hoh_collision_parent_inv = derive_parent_atom_inventory_from_pdb_bytes(
            hoh_collision_pdb,
            model_format="pdb",
        )
        with self.subTest(
            "normalized_hoh_case_collision_with_parent_inventory_record_rejected"
        ):
            with self.assertRaisesRegex(
                ValueError,
                "HETATM residue \\(chain='W', resseq=5, icode='', resname='hoh'\\) in bound_model_num=1 has is_water=False, which conflicts with normalized residue name 'HOH' water classification",
            ):
                derive_t16_chain_sequence_inventory(
                    model_role="candidate",
                    model_bytes=hoh_collision_pdb,
                    inventory_record=hoh_collision_parent_inv,
                )

        lig_collision_pdb = (
            "\n".join(
                [
                    model1_line,
                    _pdb_line(
                        record_type="HETATM",
                        serial=2,
                        atom_name="C1",
                        resname="LIG",
                        chain_id="A",
                        resseq=201,
                        x=10.0,
                        y=10.0,
                        z=10.0,
                        occupancy=1.0,
                        b_iso=30.0,
                        element="C",
                    ),
                    _pdb_line(
                        record_type="HETATM",
                        serial=3,
                        atom_name="C2",
                        resname="lig",
                        chain_id="A",
                        resseq=201,
                        x=11.0,
                        y=10.0,
                        z=10.0,
                        occupancy=1.0,
                        b_iso=30.0,
                        element="C",
                    ),
                    "END",
                ]
            )
            + "\n"
        ).encode("ascii")
        with self.subTest("normalized_hetatm_rk4_case_collision_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "Normalized HETATM residue key \\('A', 201, '', 'LIG'\\) in bound_model_num=1 collides across distinct source residue identities",
            ):
                derive_t16_chain_sequence_inventory(
                    model_role="candidate",
                    model_bytes=lig_collision_pdb,
                )

        # Source-attested inventory_record (model_bytes=None) positional amino-acid residue collision and nonblank altloc rejection:
        attested_parent_inv = build_source_attested_atom_inventory_record(
            [
                {
                    "model_num": 1,
                    "chain_id": "A",
                    "resseq": 1,
                    "icode": "",
                    "resname": "ALA",
                    "atom_name": "CA",
                    "altloc": "",
                    "element": "C",
                    "x": 1.0,
                    "y": 2.0,
                    "z": 3.0,
                    "occupancy": 1.0,
                    "b_iso": 20.0,
                    "record_type": "ATOM",
                },
                {
                    "model_num": 1,
                    "chain_id": "A",
                    "resseq": 1,
                    "icode": "",
                    "resname": "GLY",
                    "atom_name": "N",
                    "altloc": "",
                    "element": "N",
                    "x": 1.5,
                    "y": 2.0,
                    "z": 3.0,
                    "occupancy": 1.0,
                    "b_iso": 20.0,
                    "record_type": "ATOM",
                },
            ],
            parent_model_sha256=sha256_bytes(
                b"attested-parent-residue-collision"
            ),
            model_format="pdb",
            attestation_note="unit-test-attested-conflicting-residue-names",
            expected_policy_contract_sha256=U11_PARENT_INVENTORY_POLICY_SHA256,
        )
        with self.subTest("attested_inventory_conflicting_residue_names_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "inventory_record chain 'A' residue \\(1, ''\\) has conflicting amino-acid residue names 'ALA' and 'GLY'",
            ):
                derive_t16_chain_sequence_inventory(
                    model_role="candidate",
                    inventory_record=attested_parent_inv,
                    declared_chain_sequences={"A": ["ALA", "GLY"]},
                    require_byte_verified_completeness=False,
                )

        attested_altloc_inv = build_source_attested_atom_inventory_record(
            [
                {
                    "model_num": 1,
                    "chain_id": "A",
                    "resseq": 1,
                    "icode": "",
                    "resname": "ALA",
                    "atom_name": "CA",
                    "altloc": "A",
                    "element": "C",
                    "x": 1.0,
                    "y": 2.0,
                    "z": 3.0,
                    "occupancy": 0.6,
                    "b_iso": 20.0,
                    "record_type": "ATOM",
                },
            ],
            parent_model_sha256=sha256_bytes(b"attested-parent-altloc"),
            model_format="pdb",
            attestation_note="unit-test-attested-nonblank-altloc",
            expected_policy_contract_sha256=U11_PARENT_INVENTORY_POLICY_SHA256,
        )
        with self.subTest("attested_inventory_nonblank_aa_altloc_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "in inventory_record \\(bound_model_num=1\\) has nonblank altloc='A'",
            ):
                derive_t16_chain_sequence_inventory(
                    model_role="candidate",
                    inventory_record=attested_altloc_inv,
                    declared_chain_sequences={"A": ["ALA"]},
                    require_byte_verified_completeness=False,
                )

        # 6. #1565: lowercase 'h' or 'd' in columns 77-78 on an amino-acid record fails closed:
        for sub_name, bad_elem in (
            ("lowercase_h_element_on_amino_acid_rejected", "h"),
            ("lowercase_d_element_on_amino_acid_rejected", "d"),
        ):
            lowercase_hd_pdb = (
                "\n".join(
                    [
                        model1_line,
                        _pdb_line(
                            record_type="ATOM",
                            serial=2,
                            atom_name="H1",
                            resname="ALA",
                            chain_id="A",
                            resseq=1,
                            x=1.5,
                            y=2.0,
                            z=3.0,
                            occupancy=1.0,
                            b_iso=20.0,
                            element=bad_elem,
                        ),
                        "END",
                    ]
                )
                + "\n"
            ).encode("ascii")
            with self.subTest(sub_name):
                with self.assertRaisesRegex(
                    ValueError,
                    f"has non-uppercase hydrogen/deuterium element symbol {bad_elem!r} in PDB columns 77-78",
                ):
                    derive_t16_chain_sequence_inventory(
                        model_role="candidate",
                        model_bytes=lowercase_hd_pdb,
                    )

    def test_17_t16_mapping_enumeration_wrapper_aliases_and_headline_authority_guards(
        self,
    ) -> None:
        self._require_pinned_t16_biotite()
        ref_pdb = self._build_t16_homodimer_pdb_bytes(coord_shift=0.0)
        cand_pdb = self._build_t16_homodimer_pdb_bytes(coord_shift=0.25)
        ref_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            model_bytes=ref_pdb,
        )
        cand_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=cand_pdb,
        )

        # 1. #1552 & #1555: omission, duplicate, and cardinality mismatch fail closed:
        with self.subTest("omitted_symmetric_permutation_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "Submitted T16 mapping controls do not match expected reference sequence-equivalent mappings \\['AB:AB', 'AB:BA'\\]: missing=\\['AB:BA'\\], unexpected=\\[\\]",
            ):
                build_t16_symmetric_mapping_and_headline_contract(
                    target_id="T16_DIMER",
                    reference_sequence_inventory=ref_inv,
                    candidate_sequence_inventory=cand_inv,
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    selected_candidate_chains=["A", "B"],
                    baseline_reference_chains=["A", "B"],
                    submitted_mapping_controls=[
                        {"interface_id": "iface_AB", "mapping": "AB:AB"},
                    ],
                    headline_interface_id="iface_AB",
                    headline_mapping="AB:AB",
                    headline_selection_reason_kind="prerecorded_reference_canonical_order",
                    headline_selection_reason="Canonical dimer order.",
                )

        with self.subTest("duplicate_canonical_mapping_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "Duplicate canonical chain mapping bijection 'AB:AB' in submitted_mapping_controls\\[1\\] \\(canonicalized before duplicate check\\)",
            ):
                build_t16_symmetric_mapping_and_headline_contract(
                    target_id="T16_DIMER",
                    reference_sequence_inventory=ref_inv,
                    candidate_sequence_inventory=cand_inv,
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    selected_candidate_chains=["A", "B"],
                    baseline_reference_chains=["A", "B"],
                    submitted_mapping_controls=[
                        {"interface_id": "iface_1", "mapping": "AB:AB"},
                        {"interface_id": "iface_2", "mapping": "BA:BA"},
                    ],
                    headline_interface_id="iface_1",
                    headline_mapping="AB:AB",
                    headline_selection_reason_kind="prerecorded_reference_canonical_order",
                    headline_selection_reason="Canonical dimer order.",
                )

        with self.subTest("cardinality_mismatch_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "selected_candidate_chains and baseline_reference_chains must have equal cardinality, got 3 \\(\\['A', 'B', 'C'\\]\\) vs\\. 2 \\(\\['A', 'B'\\]\\); silent truncation is prohibited",
            ):
                compute_t16_expected_sequence_equivalent_mappings(
                    reference_chain_sequences=ref_inv[
                        "chain_residue_sequences"
                    ],
                    reference_observed_protein_chains=ref_inv[
                        "observed_protein_chains"
                    ],
                    selected_candidate_chains=["A", "B", "C"],
                    baseline_reference_chains=["A", "B"],
                )

        # 2. Factorial trimer enumeration (3! = 6) and overflow bound (reject vs record_unsupported):
        trimer_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            declared_chain_sequences={
                "C": ["ALA", "GLY"],
                "A": ["ALA", "GLY"],
                "B": ["ALA", "GLY"],
            },
            observed_protein_chains=["C", "A", "B"],
            require_byte_verified_completeness=False,
        )
        trimer_cand_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            declared_chain_sequences={
                "C": ["ALA", "GLY"],
                "A": ["ALA", "GLY"],
                "B": ["ALA", "GLY"],
            },
            observed_protein_chains=["C", "A", "B"],
            require_byte_verified_completeness=False,
        )
        trimer_enum_ok = compute_t16_expected_sequence_equivalent_mappings(
            reference_chain_sequences=trimer_inv["chain_residue_sequences"],
            reference_observed_protein_chains=trimer_inv[
                "observed_protein_chains"
            ],
            selected_candidate_chains=["A", "B", "C"],
            baseline_reference_chains=["A", "B", "C"],
            mapping_scope=T16_MAPPING_SCOPE_EQUIVALENCE_CLASSES,
        )
        self.assertEqual(trimer_enum_ok["expected_permutation_count"], 6)
        self.assertEqual(
            trimer_enum_ok["expected_canonical_mappings"],
            [
                "ABC:ABC",
                "ABC:ACB",
                "ABC:BAC",
                "ABC:BCA",
                "ABC:CAB",
                "ABC:CBA",
            ],
        )

        with self.subTest("factorial_overflow_reject_policy"):
            with self.assertRaisesRegex(
                ValueError,
                "exceeding max_supported_permutations=2; silent truncation is prohibited",
            ):
                compute_t16_expected_sequence_equivalent_mappings(
                    reference_chain_sequences=trimer_inv[
                        "chain_residue_sequences"
                    ],
                    reference_observed_protein_chains=trimer_inv[
                        "observed_protein_chains"
                    ],
                    selected_candidate_chains=["A", "B", "C"],
                    baseline_reference_chains=["A", "B", "C"],
                    mapping_scope=T16_MAPPING_SCOPE_EQUIVALENCE_CLASSES,
                    max_supported_permutations=2,
                    on_unsupported_permutation_count=T16_OVERFLOW_POLICY_REJECT,
                )

        overflow_contract = build_t16_symmetric_mapping_and_headline_contract(
            target_id="T16_TRIMER",
            reference_sequence_inventory=trimer_inv,
            candidate_sequence_inventory=trimer_cand_inv,
            selected_candidate_chains=["A", "B", "C"],
            baseline_reference_chains=["A", "B", "C"],
            submitted_mapping_controls=[
                {"interface_id": "trimer_id", "mapping": "ABC:ABC"},
            ],
            headline_interface_id="trimer_id",
            headline_mapping="ABC:ABC",
            headline_selection_reason_kind="prerecorded_reference_canonical_order",
            headline_selection_reason="Prerecorded trimer identity.",
            mapping_scope=T16_MAPPING_SCOPE_EQUIVALENCE_CLASSES,
            max_supported_permutations=2,
            on_unsupported_permutation_count=T16_OVERFLOW_POLICY_RECORD_UNSUPPORTED,
            require_byte_verified_completeness=False,
        )
        self.assertEqual(
            overflow_contract["permutation_enumeration_status"],
            T16_PERMUTATION_ENUMERATION_STATUS_UNSUPPORTED_OVERFLOW,
        )
        self.assertIs(overflow_contract["mapping_coverage_verified"], False)
        with self.subTest("overflow_contract_rejected_when_coverage_required"):
            with self.assertRaisesRegex(
                ValueError,
                "has mapping_coverage_verified=False",
            ):
                verify_t16_symmetric_mapping_and_headline_contract(
                    overflow_contract,
                    reference_sequence_inventory=trimer_inv,
                    candidate_sequence_inventory=trimer_cand_inv,
                    require_byte_verified_completeness=False,
                    require_complete_mapping_coverage=True,
                )

        # 3. #1554: score-maximization headline bases and mismatched source record fail closed:
        with self.subTest("score_maximization_headline_reason_kind_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "headline_selection_reason_kind='max_dockq_score' is a forbidden selection basis",
            ):
                build_t16_symmetric_mapping_and_headline_contract(
                    target_id="T16_DIMER",
                    reference_sequence_inventory=ref_inv,
                    candidate_sequence_inventory=cand_inv,
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    selected_candidate_chains=["A", "B"],
                    baseline_reference_chains=["A", "B"],
                    submitted_mapping_controls=[
                        {"interface_id": "iface_AB", "mapping": "AB:AB"},
                        {"interface_id": "iface_BA", "mapping": "AB:BA"},
                    ],
                    headline_interface_id="iface_AB",
                    headline_mapping="AB:AB",
                    headline_selection_reason_kind="max_dockq_score",
                    headline_selection_reason="Canonical dimer order.",
                )

        with self.subTest("score_maximization_free_text_reason_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "invokes forbidden selection basis 'highest dockq'",
            ):
                build_t16_symmetric_mapping_and_headline_contract(
                    target_id="T16_DIMER",
                    reference_sequence_inventory=ref_inv,
                    candidate_sequence_inventory=cand_inv,
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    selected_candidate_chains=["A", "B"],
                    baseline_reference_chains=["A", "B"],
                    submitted_mapping_controls=[
                        {"interface_id": "iface_AB", "mapping": "AB:AB"},
                        {"interface_id": "iface_BA", "mapping": "AB:BA"},
                    ],
                    headline_interface_id="iface_AB",
                    headline_mapping="AB:AB",
                    headline_selection_reason_kind="prerecorded_reference_canonical_order",
                    headline_selection_reason="Selected highest DockQ score permutation.",
                )

        bad_src = build_t16_independent_headline_selection_source_record(
            target_id="T16_DIMER",
            selected_candidate_chains=["A", "B"],
            headline_interface_id="iface_AB",
            headline_mapping="AB:AB",
            selection_reason_kind="prerecorded_reference_canonical_order",
            selection_reason="Prerecorded reason A.",
            prerecorded_provenance_id="manifest_v1",
        )
        with self.subTest("mismatched_headline_selection_reason_vs_source_record"):
            with self.assertRaisesRegex(
                ValueError,
                "does not match headline_selection_reason",
            ):
                build_t16_symmetric_mapping_and_headline_contract(
                    target_id="T16_DIMER",
                    reference_sequence_inventory=ref_inv,
                    candidate_sequence_inventory=cand_inv,
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    selected_candidate_chains=["A", "B"],
                    baseline_reference_chains=["A", "B"],
                    submitted_mapping_controls=[
                        {"interface_id": "iface_AB", "mapping": "AB:AB"},
                        {"interface_id": "iface_BA", "mapping": "AB:BA"},
                    ],
                    headline_interface_id="iface_AB",
                    headline_mapping="AB:AB",
                    headline_selection_reason_kind="prerecorded_reference_canonical_order",
                    headline_selection_reason="Different free-text reason B.",
                    independent_headline_source_record=bad_src,
                )

        # 4. #1562, #1566, #1567: delimiter characters rejected; colliding chain IDs ('mapping', 'interface_id') work across direct dict, pairs, string, and full replay; malformed sibling wrapper aliases fail closed:
        with self.subTest("colon_or_comma_in_chain_id_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "must be a printable ASCII chain identifier without reserved ',', ':', or whitespace characters",
            ):
                derive_t16_chain_sequence_inventory(
                    model_role="reference",
                    declared_chain_sequences={"A:1": ["ALA"]},
                    require_byte_verified_completeness=False,
                )

        colliding_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            declared_chain_sequences={
                "mapping": ["ALA", "GLY"],
                "interface_id": ["ALA", "GLY"],
            },
            observed_protein_chains=["mapping", "interface_id"],
            require_byte_verified_completeness=False,
        )
        colliding_cand_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            declared_chain_sequences={
                "mapping": ["ALA", "GLY"],
                "interface_id": ["ALA", "GLY"],
            },
            observed_protein_chains=["mapping", "interface_id"],
            require_byte_verified_completeness=False,
        )
        colliding_contract = build_t16_symmetric_mapping_and_headline_contract(
            target_id="T16_COLLIDING_CHAINS",
            reference_sequence_inventory=colliding_inv,
            candidate_sequence_inventory=colliding_cand_inv,
            selected_candidate_chains=["mapping", "interface_id"],
            baseline_reference_chains=["mapping", "interface_id"],
            submitted_mapping_controls=[
                {"mapping": "mapping", "interface_id": "interface_id"},
                {
                    "interface_id": "iface_swapped",
                    "ordered_pairs": [
                        ["mapping", "interface_id"],
                        ["interface_id", "mapping"],
                    ],
                },
            ],
            headline_interface_id="interface_id",
            headline_mapping=[
                ["mapping", "mapping"],
                ["interface_id", "interface_id"],
            ],
            headline_selection_reason_kind="prerecorded_reference_canonical_order",
            headline_selection_reason="Colliding chain IDs direct mapping test.",
            require_byte_verified_completeness=False,
        )
        self.assertEqual(
            colliding_contract["expected_canonical_mappings"],
            [
                "mapping,interface_id:mapping,interface_id",
                "mapping,interface_id:interface_id,mapping",
            ],
        )
        self.assertEqual(
            colliding_contract["headline_selection"][
                "headline_source_binding_status"
            ],
            T16_HEADLINE_SOURCE_BINDING_STATUS_NONE,
        )
        self.assertEqual(
            colliding_contract["headline_selection"][
                "headline_independence_verification_status"
            ],
            T16_HEADLINE_INDEPENDENCE_DECLARED_ONLY,
        )
        self.assertEqual(
            verify_t16_symmetric_mapping_and_headline_contract(
                colliding_contract,
                reference_sequence_inventory=colliding_inv,
                candidate_sequence_inventory=colliding_cand_inv,
                require_byte_verified_completeness=False,
            ),
            colliding_contract,
        )

        # #1566 conflicting wrapper aliases and #1567 malformed sibling aliases when 'mapping' is a selected chain ID:
        for sub_name, bad_ctrl, err_regex in (
            (
                "conflicting_wrapper_aliases",
                {
                    "interface_id": "iface_1",
                    "mapping": {
                        "mapping": "mapping",
                        "interface_id": "interface_id",
                    },
                    "canonical_mapping_str": (
                        "mapping,interface_id:interface_id,mapping"
                    ),
                },
                "canonicalizes to 'mapping,interface_id:interface_id,mapping', which conflicts with",
            ),
            (
                "scalar_candidate_to_reference_sibling",
                {
                    "interface_id": "iface_1",
                    "mapping": {
                        "mapping": "mapping",
                        "interface_id": "interface_id",
                    },
                    "candidate_to_reference": "not-a-mapping",
                },
                "candidate_to_reference must be a mapping",
            ),
            (
                "malformed_ordered_pairs_sibling",
                {
                    "interface_id": "iface_1",
                    "mapping": {
                        "mapping": "mapping",
                        "interface_id": "interface_id",
                    },
                    "ordered_pairs": "bad-pairs",
                },
                "ordered_pairs must be a sequence of pairs",
            ),
            (
                "non_string_canonical_mapping_str_sibling",
                {
                    "interface_id": "iface_1",
                    "mapping": {
                        "mapping": "mapping",
                        "interface_id": "interface_id",
                    },
                    "canonical_mapping_str": 123,
                },
                "canonical_mapping_str must be a str",
            ),
        ):
            with self.subTest(sub_name):
                with self.assertRaisesRegex(ValueError, err_regex):
                    build_t16_symmetric_mapping_and_headline_contract(
                        target_id="T16_COLLIDING_CHAINS",
                        reference_sequence_inventory=colliding_inv,
                        candidate_sequence_inventory=colliding_cand_inv,
                        selected_candidate_chains=["mapping", "interface_id"],
                        baseline_reference_chains=["mapping", "interface_id"],
                        submitted_mapping_controls=[
                            bad_ctrl,
                            {
                                "interface_id": "iface_2",
                                "ordered_pairs": [
                                    ["mapping", "interface_id"],
                                    ["interface_id", "mapping"],
                                ],
                            },
                        ],
                        headline_interface_id="iface_1",
                        headline_mapping=(
                            "mapping,interface_id:mapping,interface_id"
                        ),
                        headline_selection_reason_kind=(
                            "prerecorded_reference_canonical_order"
                        ),
                        headline_selection_reason="Wrapper alias validation.",
                        require_byte_verified_completeness=False,
                    )

    def test_18_t16_bsa_population_joins_caller_byte_proof_and_unified_scope_guards(
        self,
    ) -> None:
        self._require_pinned_t16_biotite()
        ref_pdb = self._build_t16_homodimer_pdb_bytes(coord_shift=0.0)
        cand_pdb = self._build_t16_homodimer_pdb_bytes(coord_shift=0.25)
        _, _, expected_pair_ab_5keys = (
            self._expected_t16_homodimer_literal_5keys()
        )
        ref_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            model_bytes=ref_pdb,
        )
        cand_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=cand_pdb,
        )
        cand_sha = sha256_bytes(cand_pdb)
        base_pop = {
            "input_model_sha256": cand_sha,
            "bound_model_num": 1,
            "chains": ["A", "B"],
            "assembly_instance_id": "asu_dimer_1",
            "chain_1_symmetry_operator": T16_IDENTITY_SYMMETRY_OPERATOR,
            "chain_2_symmetry_operator": T16_IDENTITY_SYMMETRY_OPERATOR,
            "requires_symmetry_expansion": False,
            "is_same_molecule_fragment_pair": False,
            "selection_scope": T16_INTERFACE_SELECTION_SCOPE_PROTEIN_ONLY,
            "included_heterogen_residue_keys": [],
            "included_water_residue_keys": [],
            "included_atom_5keys": expected_pair_ab_5keys,
        }

        # 1. Equal numeric areas (800.0 == 800.0) never establish comparability when population differs:
        sym_mismatch_pisa = copy.deepcopy(base_pop)
        sym_mismatch_pisa["chain_2_symmetry_operator"] = "-X,Y+1/2,-Z"
        sym_mismatch_pisa["requires_symmetry_expansion"] = True
        with self.subTest("symmetry_expansion_population_mismatch_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "non_identity_symmetry_operator_or_symmetry_expansion_required",
            ):
                build_t16_bsa_pisa_population_and_arithmetic_contract(
                    target_id="T16_DIMER",
                    interface_id="iface_AB_canonical",
                    biotite_population=base_pop,
                    pisa_population=sym_mismatch_pisa,
                    candidate_sequence_inventory=cand_inv,
                    candidate_model_bytes=cand_pdb,
                    arithmetic_verification_inputs={
                        "input_origin": T16_SYNTHETIC_ARITHMETIC_INPUT_ORIGIN,
                        "separated_sasa_a2": 2300.0,
                        "complex_sasa_a2": 1500.0,
                        "pisa_per_side_interface_area_a2": 400.0,
                    },
                    require_matched_population=True,
                )

        recorded_mismatch = build_t16_bsa_pisa_population_and_arithmetic_contract(
            target_id="T16_DIMER",
            interface_id="iface_AB_canonical",
            biotite_population=base_pop,
            pisa_population=sym_mismatch_pisa,
            candidate_sequence_inventory=cand_inv,
            candidate_model_bytes=cand_pdb,
            arithmetic_verification_inputs={
                "input_origin": T16_SYNTHETIC_ARITHMETIC_INPUT_ORIGIN,
                "separated_sasa_a2": 2300.0,
                "complex_sasa_a2": 1500.0,
                "pisa_per_side_interface_area_a2": 400.0,
            },
            require_matched_population=False,
        )
        self.assertIs(
            recorded_mismatch["population_match_audit"][
                "exact_population_matched"
            ],
            False,
        )
        self.assertEqual(
            recorded_mismatch["cross_oracle_comparability_status"],
            T16_COMPARABILITY_STATUS_POPULATION_MISMATCH,
        )
        self.assertIs(
            recorded_mismatch["arithmetic_verification"][
                "numeric_two_sided_areas_equal"
            ],
            True,
        )
        self.assertIs(
            recorded_mismatch["arithmetic_verification"][
                "comparable_after_population_and_convention_check"
            ],
            False,
        )
        self.assertIs(
            recorded_mismatch[
                "convention_equality_alone_sufficient_for_comparability"
            ],
            False,
        )

        # 2. #1557: inverted negative BSA (-800.0) and unrounded fractional report (800.125 vs 800.1) fail closed:
        with self.subTest("inverted_negative_bsa_report_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "reported_biotite_bsa_a2=-800\\.0 does not equal",
            ):
                build_t16_bsa_pisa_population_and_arithmetic_contract(
                    target_id="T16_DIMER",
                    interface_id="iface_AB_canonical",
                    biotite_population=base_pop,
                    pisa_population=base_pop,
                    candidate_sequence_inventory=cand_inv,
                    candidate_model_bytes=cand_pdb,
                    arithmetic_verification_inputs={
                        "input_origin": T16_SYNTHETIC_ARITHMETIC_INPUT_ORIGIN,
                        "separated_sasa_a2": 2300.0,
                        "complex_sasa_a2": 1500.0,
                        "pisa_per_side_interface_area_a2": 400.0,
                        "reported_biotite_bsa_a2": -800.0,
                    },
                )

        with self.subTest("unrounded_fractional_bsa_report_800_125_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "reported_biotite_bsa_a2=800\\.125 does not equal buried_surface_area",
            ):
                build_t16_bsa_pisa_population_and_arithmetic_contract(
                    target_id="T16_DIMER",
                    interface_id="iface_AB_canonical",
                    biotite_population=base_pop,
                    pisa_population=base_pop,
                    candidate_sequence_inventory=cand_inv,
                    candidate_model_bytes=cand_pdb,
                    arithmetic_verification_inputs={
                        "input_origin": T16_SYNTHETIC_ARITHMETIC_INPUT_ORIGIN,
                        "separated_sasa_a2": 2300.125,
                        "complex_sasa_a2": 1500.0,
                        "pisa_per_side_interface_area_a2": 400.05,
                        "reported_biotite_bsa_a2": 800.125,
                    },
                )

        # 3. #1558: mismatched bound_model_num, input_model_sha256, or model_role fails closed:
        wrong_model_pop = copy.deepcopy(base_pop)
        wrong_model_pop["bound_model_num"] = 999
        with self.subTest("bound_model_num_mismatch_vs_candidate_inventory"):
            with self.assertRaisesRegex(
                ValueError,
                "bound_model_num=999 does not match candidate_sequence_inventory\\.bound_model_num=1",
            ):
                build_t16_bsa_pisa_population_and_arithmetic_contract(
                    target_id="T16_DIMER",
                    interface_id="iface_AB_canonical",
                    biotite_population=wrong_model_pop,
                    pisa_population=wrong_model_pop,
                    candidate_sequence_inventory=cand_inv,
                    candidate_model_bytes=cand_pdb,
                )

        wrong_sha_pop = copy.deepcopy(base_pop)
        wrong_sha_pop["input_model_sha256"] = sha256_bytes(ref_pdb)
        with self.subTest("input_model_sha256_mismatch_vs_candidate_inventory"):
            with self.assertRaisesRegex(
                ValueError,
                "input_model_sha256=.* does not match candidate_sequence_inventory\\.parent_model_sha256",
            ):
                build_t16_bsa_pisa_population_and_arithmetic_contract(
                    target_id="T16_DIMER",
                    interface_id="iface_AB_canonical",
                    biotite_population=wrong_sha_pop,
                    pisa_population=wrong_sha_pop,
                    candidate_sequence_inventory=cand_inv,
                    candidate_model_bytes=cand_pdb,
                )

        with self.subTest("reference_inventory_passed_as_candidate_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "candidate_sequence_inventory\\.model_role must be 'candidate'",
            ):
                build_t16_bsa_pisa_population_and_arithmetic_contract(
                    target_id="T16_DIMER",
                    interface_id="iface_AB_canonical",
                    biotite_population=base_pop,
                    pisa_population=base_pop,
                    candidate_sequence_inventory=ref_inv,
                    candidate_model_bytes=ref_pdb,
                )

        # 4. #1568: weaker-record/stronger-caller positive and missing-PISA-key direct/unified negatives:
        weaker_flag_byte_proven = (
            build_t16_bsa_pisa_population_and_arithmetic_contract(
                target_id="T16_DIMER",
                interface_id="iface_AB_canonical",
                biotite_population=base_pop,
                pisa_population=base_pop,
                candidate_sequence_inventory=cand_inv,
                candidate_model_bytes=cand_pdb,
                require_matched_population=True,
                require_byte_verified_population=False,
            )
        )
        self.assertIs(
            weaker_flag_byte_proven["require_byte_verified_population"],
            False,
        )
        self.assertIs(
            weaker_flag_byte_proven["population_match_audit"][
                "population_byte_verified"
            ],
            True,
        )
        replayed_stronger = verify_t16_bsa_pisa_population_and_arithmetic_contract(
            weaker_flag_byte_proven,
            candidate_sequence_inventory=cand_inv,
            candidate_model_bytes=cand_pdb,
            require_matched_population=True,
            require_byte_verified_population=True,
        )
        self.assertEqual(replayed_stronger, weaker_flag_byte_proven)
        self.assertIs(
            replayed_stronger["require_byte_verified_population"],
            False,
        )

        mapping_contract = build_t16_symmetric_mapping_and_headline_contract(
            target_id="T16_DIMER",
            reference_sequence_inventory=ref_inv,
            candidate_sequence_inventory=cand_inv,
            reference_model_bytes=ref_pdb,
            candidate_model_bytes=cand_pdb,
            selected_candidate_chains=["A", "B"],
            baseline_reference_chains=["A", "B"],
            submitted_mapping_controls=[
                {"interface_id": "iface_AB_canonical", "mapping": "AB:AB"},
                {"interface_id": "iface_BA_swapped", "mapping": "AB:BA"},
            ],
            headline_interface_id="iface_AB_canonical",
            headline_mapping="AB:AB",
            headline_selection_reason_kind="prerecorded_reference_canonical_order",
            headline_selection_reason="Canonical dimer order.",
        )
        unified_from_weaker = build_t16_interface_and_assembly_evaluator_contract(
            target_id="T16_DIMER",
            reference_sequence_inventory=ref_inv,
            candidate_sequence_inventory=cand_inv,
            symmetric_mapping_and_headline_contract=mapping_contract,
            bsa_pisa_population_and_arithmetic_contract=weaker_flag_byte_proven,
            reference_model_bytes=ref_pdb,
            candidate_model_bytes=cand_pdb,
            require_byte_verified_completeness=True,
            require_matched_bsa_pisa_population=True,
        )
        self.assertEqual(
            unified_from_weaker["bsa_pisa_population_and_arithmetic_contract"],
            weaker_flag_byte_proven,
        )

        missing_pisa_key_pop = copy.deepcopy(base_pop)
        missing_pisa_key_pop["included_atom_5keys"] = expected_pair_ab_5keys[:-1]
        honestly_false_byte_proof = (
            build_t16_bsa_pisa_population_and_arithmetic_contract(
                target_id="T16_DIMER",
                interface_id="iface_AB_canonical",
                biotite_population=base_pop,
                pisa_population=missing_pisa_key_pop,
                candidate_sequence_inventory=cand_inv,
                candidate_model_bytes=cand_pdb,
                require_matched_population=False,
                require_byte_verified_population=False,
            )
        )
        self.assertIs(
            honestly_false_byte_proof["population_match_audit"][
                "population_byte_verified"
            ],
            False,
        )
        with self.subTest("missing_pisa_key_rejected_by_stronger_direct_verifier"):
            with self.assertRaisesRegex(
                ValueError,
                "has population_byte_verified=False, but require_byte_verified_population=True",
            ):
                verify_t16_bsa_pisa_population_and_arithmetic_contract(
                    honestly_false_byte_proof,
                    candidate_sequence_inventory=cand_inv,
                    candidate_model_bytes=cand_pdb,
                    require_matched_population=False,
                    require_byte_verified_population=True,
                )

        with self.subTest("missing_pisa_key_rejected_by_unified_contract_builder"):
            with self.assertRaisesRegex(
                ValueError,
                "has population_byte_verified=False, but require_byte_verified_population=True",
            ):
                build_t16_interface_and_assembly_evaluator_contract(
                    target_id="T16_DIMER",
                    reference_sequence_inventory=ref_inv,
                    candidate_sequence_inventory=cand_inv,
                    symmetric_mapping_and_headline_contract=mapping_contract,
                    bsa_pisa_population_and_arithmetic_contract=(
                        honestly_false_byte_proof
                    ),
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    require_byte_verified_completeness=True,
                    require_matched_bsa_pisa_population=False,
                )

        # 5. #1559 & #1561: rehashed-subset 5-key rejection, Stage 2 readout hash mismatch, and multi-chain equivalence-class unified BSA join fail closed:
        rehashed_subset_pop = copy.deepcopy(base_pop)
        rehashed_subset_pop["included_atom_5keys"] = expected_pair_ab_5keys[:-1]
        rehashed_subset_pop["included_atom_count"] = 17
        rehashed_subset_pop["included_atom_5keys_sha256"] = (
            _heavy_atom_5key_list_digest(expected_pair_ab_5keys[:-1])
        )
        with self.subTest("rehashed_17_atom_subset_rejected_against_18_atom_bytes"):
            with self.assertRaisesRegex(
                ValueError,
                "biotite_population\\.included_atom_5keys does not match the byte-verified protein heavy-atom 5-keys",
            ):
                build_t16_bsa_pisa_population_and_arithmetic_contract(
                    target_id="T16_DIMER",
                    interface_id="iface_AB_canonical",
                    biotite_population=rehashed_subset_pop,
                    pisa_population=rehashed_subset_pop,
                    candidate_sequence_inventory=cand_inv,
                    candidate_model_bytes=cand_pdb,
                )

        _, _, _, _, stage2_readout = self._valid_t05_and_covalent_inputs()
        valid_unified = build_t16_interface_and_assembly_evaluator_contract(
            target_id="T16_DIMER",
            reference_sequence_inventory=ref_inv,
            candidate_sequence_inventory=cand_inv,
            symmetric_mapping_and_headline_contract=mapping_contract,
            bsa_pisa_population_and_arithmetic_contract=weaker_flag_byte_proven,
            reference_model_bytes=ref_pdb,
            candidate_model_bytes=cand_pdb,
            stage2_readout_contract=stage2_readout,
        )
        tampered_s2_readout = copy.deepcopy(stage2_readout)
        tampered_s2_readout["r_work"]["source_receipt_id"] = (
            "stage2_work_stats_receipt_v2"
        )
        with self.subTest("stage2_readout_contract_mismatch_on_replay"):
            with self.assertRaisesRegex(
                ValueError,
                "contract_record\\.stage2_readout_contract does not match supplied stage2_readout_contract",
            ):
                verify_t16_interface_and_assembly_evaluator_contract(
                    valid_unified,
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    stage2_readout_contract=tampered_s2_readout,
                )

        bad_embedded_s2_sha_unified = copy.deepcopy(valid_unified)
        bad_embedded_s2_sha_unified["stage2_readout_contract_sha256"] = (
            sha256_bytes(b"wrong-stage2-readout-digest")
        )
        bad_s2_no_sha = {
            k: v
            for k, v in bad_embedded_s2_sha_unified.items()
            if k != "contract_receipt_sha256"
        }
        bad_embedded_s2_sha_unified["contract_receipt_sha256"] = (
            canonical_json_sha256(bad_s2_no_sha)
        )
        with self.subTest("embedded_stage2_readout_sha256_mismatch_on_replay"):
            with self.assertRaisesRegex(
                ValueError,
                "contract_record\\.stage2_readout_contract_sha256=.* does not match recomputed Stage 2 readout digest",
            ):
                verify_t16_interface_and_assembly_evaluator_contract(
                    bad_embedded_s2_sha_unified,
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    stage2_readout_contract=stage2_readout,
                )

        trimer_ref_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            declared_chain_sequences={
                "A": ["ALA", "GLY"],
                "B": ["ALA", "GLY"],
                "C": ["ALA", "GLY"],
            },
            observed_protein_chains=["A", "B", "C"],
            require_byte_verified_completeness=False,
        )
        trimer_cand_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            declared_chain_sequences={
                "A": ["ALA", "GLY"],
                "B": ["ALA", "GLY"],
                "C": ["ALA", "GLY"],
            },
            observed_protein_chains=["A", "B", "C"],
            require_byte_verified_completeness=False,
        )
        trimer_enum = compute_t16_expected_sequence_equivalent_mappings(
            reference_chain_sequences=trimer_ref_inv[
                "chain_residue_sequences"
            ],
            reference_observed_protein_chains=trimer_ref_inv[
                "observed_protein_chains"
            ],
            selected_candidate_chains=["A", "B", "C"],
            baseline_reference_chains=["A", "B", "C"],
            mapping_scope=T16_MAPPING_SCOPE_EQUIVALENCE_CLASSES,
        )
        self.assertEqual(trimer_enum["expected_permutation_count"], 6)
        self.assertEqual(
            trimer_enum["expected_canonical_mappings"],
            [
                "ABC:ABC",
                "ABC:ACB",
                "ABC:BAC",
                "ABC:BCA",
                "ABC:CAB",
                "ABC:CBA",
            ],
        )
        trimer_mapping_contract = (
            build_t16_symmetric_mapping_and_headline_contract(
                target_id="T16_TRIMER",
                reference_sequence_inventory=trimer_ref_inv,
                candidate_sequence_inventory=trimer_cand_inv,
                selected_candidate_chains=["A", "B", "C"],
                baseline_reference_chains=["A", "B", "C"],
                submitted_mapping_controls=[
                    {"interface_id": f"iface_{idx}", "mapping": m_str}
                    for idx, m_str in enumerate(
                        trimer_enum["expected_canonical_mappings"],
                        start=1,
                    )
                ],
                headline_interface_id="iface_1",
                headline_mapping="ABC:ABC",
                headline_selection_reason_kind=(
                    "prerecorded_reference_canonical_order"
                ),
                headline_selection_reason="Trimer canonical mapping.",
                mapping_scope=T16_MAPPING_SCOPE_EQUIVALENCE_CLASSES,
                require_byte_verified_completeness=False,
            )
        )
        trimer_two_chain_bsa = (
            build_t16_bsa_pisa_population_and_arithmetic_contract(
                target_id="T16_TRIMER",
                interface_id="iface_1",
                biotite_population=base_pop,
                pisa_population=base_pop,
                candidate_sequence_inventory=trimer_cand_inv,
                require_matched_population=True,
                require_byte_verified_population=False,
            )
        )
        with self.subTest("multichain_mapping_scope_rejected_in_unified_contract"):
            with self.assertRaisesRegex(
                ValueError,
                "supports only mapping_scope='selected_two_chain_interface'",
            ):
                build_t16_interface_and_assembly_evaluator_contract(
                    target_id="T16_TRIMER",
                    reference_sequence_inventory=trimer_ref_inv,
                    candidate_sequence_inventory=trimer_cand_inv,
                    symmetric_mapping_and_headline_contract=(
                        trimer_mapping_contract
                    ),
                    bsa_pisa_population_and_arithmetic_contract=(
                        trimer_two_chain_bsa
                    ),
                    require_byte_verified_completeness=False,
                )

        expected_a_5keys, expected_b_5keys, _ = (
            self._expected_t16_homodimer_literal_5keys()
        )
        reversed_chains_pop = copy.deepcopy(base_pop)
        reversed_chains_pop["chains"] = ["B", "A"]
        reversed_chains_pop["included_atom_5keys"] = (
            expected_b_5keys + expected_a_5keys
        )
        reversed_chains_bsa = (
            build_t16_bsa_pisa_population_and_arithmetic_contract(
                target_id="T16_DIMER",
                interface_id="iface_AB_canonical",
                biotite_population=reversed_chains_pop,
                pisa_population=reversed_chains_pop,
                candidate_sequence_inventory=cand_inv,
                candidate_model_bytes=cand_pdb,
                require_matched_population=True,
                require_byte_verified_population=True,
            )
        )
        with self.subTest("two_chain_pair_mismatch_in_unified_contract_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "biotite_population\\.chains=\\['B', 'A'\\] does not match selected_candidate_chains=\\['A', 'B'\\]",
            ):
                build_t16_interface_and_assembly_evaluator_contract(
                    target_id="T16_DIMER",
                    reference_sequence_inventory=ref_inv,
                    candidate_sequence_inventory=cand_inv,
                    symmetric_mapping_and_headline_contract=mapping_contract,
                    bsa_pisa_population_and_arithmetic_contract=(
                        reversed_chains_bsa
                    ),
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                )

    def test_19_t16_standalone_mapping_contract_inventory_role_guards(
        self,
    ) -> None:
        self._require_pinned_t16_biotite()
        ref_pdb = self._build_t16_homodimer_pdb_bytes(coord_shift=0.0)
        cand_pdb = self._build_t16_homodimer_pdb_bytes(coord_shift=0.25)
        ref_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            model_bytes=ref_pdb,
        )
        cand_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=cand_pdb,
        )
        ref_as_cand_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=ref_pdb,
        )
        cand_as_ref_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            model_bytes=cand_pdb,
        )

        # 1. Owned-source positive with correct positional roles ('reference', 'candidate'):
        valid_contract = build_t16_symmetric_mapping_and_headline_contract(
            target_id="T16_DIMER",
            reference_sequence_inventory=ref_inv,
            candidate_sequence_inventory=cand_inv,
            reference_model_bytes=ref_pdb,
            candidate_model_bytes=cand_pdb,
            selected_candidate_chains=["A", "B"],
            baseline_reference_chains=["A", "B"],
            submitted_mapping_controls=[
                {"interface_id": "iface_AB_canonical", "mapping": "AB:AB"},
                {"interface_id": "iface_BA_swapped", "mapping": "AB:BA"},
            ],
            headline_interface_id="iface_AB_canonical",
            headline_mapping="AB:AB",
            headline_selection_reason_kind="prerecorded_reference_canonical_order",
            headline_selection_reason="Canonical dimer order.",
        )
        _assert_result_free_invariants(self, valid_contract)
        self.assertEqual(
            verify_t16_symmetric_mapping_and_headline_contract(
                valid_contract,
                reference_sequence_inventory=ref_inv,
                candidate_sequence_inventory=cand_inv,
                reference_model_bytes=ref_pdb,
                candidate_model_bytes=cand_pdb,
            ),
            valid_contract,
        )

        # 2. Builder negatives (#1569): wrong reference role, wrong candidate role, and both wrong roles:
        with self.subTest("wrong_reference_role_rejected_in_builder"):
            with self.assertRaisesRegex(
                ValueError,
                "reference_sequence_inventory\\.model_role must be 'reference', got 'candidate'",
            ):
                build_t16_symmetric_mapping_and_headline_contract(
                    target_id="T16_DIMER",
                    reference_sequence_inventory=ref_as_cand_inv,
                    candidate_sequence_inventory=cand_inv,
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    selected_candidate_chains=["A", "B"],
                    baseline_reference_chains=["A", "B"],
                    submitted_mapping_controls=[
                        {
                            "interface_id": "iface_AB_canonical",
                            "mapping": "AB:AB",
                        },
                        {
                            "interface_id": "iface_BA_swapped",
                            "mapping": "AB:BA",
                        },
                    ],
                    headline_interface_id="iface_AB_canonical",
                    headline_mapping="AB:AB",
                    headline_selection_reason_kind=(
                        "prerecorded_reference_canonical_order"
                    ),
                    headline_selection_reason="Canonical dimer order.",
                )

        with self.subTest("wrong_candidate_role_rejected_in_builder"):
            with self.assertRaisesRegex(
                ValueError,
                "candidate_sequence_inventory\\.model_role must be 'candidate', got 'reference'",
            ):
                build_t16_symmetric_mapping_and_headline_contract(
                    target_id="T16_DIMER",
                    reference_sequence_inventory=ref_inv,
                    candidate_sequence_inventory=cand_as_ref_inv,
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                    selected_candidate_chains=["A", "B"],
                    baseline_reference_chains=["A", "B"],
                    submitted_mapping_controls=[
                        {
                            "interface_id": "iface_AB_canonical",
                            "mapping": "AB:AB",
                        },
                        {
                            "interface_id": "iface_BA_swapped",
                            "mapping": "AB:BA",
                        },
                    ],
                    headline_interface_id="iface_AB_canonical",
                    headline_mapping="AB:AB",
                    headline_selection_reason_kind=(
                        "prerecorded_reference_canonical_order"
                    ),
                    headline_selection_reason="Canonical dimer order.",
                )

        with self.subTest("both_wrong_roles_rejected_in_builder"):
            with self.assertRaisesRegex(
                ValueError,
                "reference_sequence_inventory\\.model_role must be 'reference', got 'candidate'",
            ):
                build_t16_symmetric_mapping_and_headline_contract(
                    target_id="T16_DIMER",
                    reference_sequence_inventory=cand_inv,
                    candidate_sequence_inventory=ref_inv,
                    reference_model_bytes=cand_pdb,
                    candidate_model_bytes=ref_pdb,
                    selected_candidate_chains=["A", "B"],
                    baseline_reference_chains=["A", "B"],
                    submitted_mapping_controls=[
                        {
                            "interface_id": "iface_AB_canonical",
                            "mapping": "AB:AB",
                        },
                        {
                            "interface_id": "iface_BA_swapped",
                            "mapping": "AB:BA",
                        },
                    ],
                    headline_interface_id="iface_AB_canonical",
                    headline_mapping="AB:AB",
                    headline_selection_reason_kind=(
                        "prerecorded_reference_canonical_order"
                    ),
                    headline_selection_reason="Canonical dimer order.",
                )

        # 3. Standalone verifier negatives (#1569) with rehashed receipts and synchronized upstream inventory/parent digests:
        rehashed_wrong_ref = copy.deepcopy(valid_contract)
        rehashed_wrong_ref["reference_sequence_inventory_sha256"] = (
            ref_as_cand_inv["inventory_receipt_sha256"]
        )
        rehashed_wrong_ref["reference_parent_model_sha256"] = ref_as_cand_inv[
            "parent_model_sha256"
        ]
        rehashed_wrong_ref_no_sha = {
            k: v
            for k, v in rehashed_wrong_ref.items()
            if k != "mapping_contract_receipt_sha256"
        }
        rehashed_wrong_ref["mapping_contract_receipt_sha256"] = (
            canonical_json_sha256(rehashed_wrong_ref_no_sha)
        )
        with self.subTest("verifier_wrong_reference_role_rehashed_receipt_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "reference_sequence_inventory\\.model_role must be 'reference', got 'candidate'",
            ):
                verify_t16_symmetric_mapping_and_headline_contract(
                    rehashed_wrong_ref,
                    reference_sequence_inventory=ref_as_cand_inv,
                    candidate_sequence_inventory=cand_inv,
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                )

        rehashed_wrong_cand = copy.deepcopy(valid_contract)
        rehashed_wrong_cand["candidate_sequence_inventory_sha256"] = (
            cand_as_ref_inv["inventory_receipt_sha256"]
        )
        rehashed_wrong_cand["candidate_parent_model_sha256"] = cand_as_ref_inv[
            "parent_model_sha256"
        ]
        rehashed_wrong_cand_no_sha = {
            k: v
            for k, v in rehashed_wrong_cand.items()
            if k != "mapping_contract_receipt_sha256"
        }
        rehashed_wrong_cand["mapping_contract_receipt_sha256"] = (
            canonical_json_sha256(rehashed_wrong_cand_no_sha)
        )
        with self.subTest("verifier_wrong_candidate_role_rehashed_receipt_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "candidate_sequence_inventory\\.model_role must be 'candidate', got 'reference'",
            ):
                verify_t16_symmetric_mapping_and_headline_contract(
                    rehashed_wrong_cand,
                    reference_sequence_inventory=ref_inv,
                    candidate_sequence_inventory=cand_as_ref_inv,
                    reference_model_bytes=ref_pdb,
                    candidate_model_bytes=cand_pdb,
                )

        rehashed_both_wrong = copy.deepcopy(valid_contract)
        rehashed_both_wrong["reference_sequence_inventory_sha256"] = cand_inv[
            "inventory_receipt_sha256"
        ]
        rehashed_both_wrong["candidate_sequence_inventory_sha256"] = ref_inv[
            "inventory_receipt_sha256"
        ]
        rehashed_both_wrong["reference_parent_model_sha256"] = cand_inv[
            "parent_model_sha256"
        ]
        rehashed_both_wrong["candidate_parent_model_sha256"] = ref_inv[
            "parent_model_sha256"
        ]
        rehashed_both_wrong_no_sha = {
            k: v
            for k, v in rehashed_both_wrong.items()
            if k != "mapping_contract_receipt_sha256"
        }
        rehashed_both_wrong["mapping_contract_receipt_sha256"] = (
            canonical_json_sha256(rehashed_both_wrong_no_sha)
        )
        with self.subTest("verifier_both_wrong_roles_rehashed_receipt_rejected"):
            with self.assertRaisesRegex(
                ValueError,
                "reference_sequence_inventory\\.model_role must be 'reference', got 'candidate'",
            ):
                verify_t16_symmetric_mapping_and_headline_contract(
                    rehashed_both_wrong,
                    reference_sequence_inventory=cand_inv,
                    candidate_sequence_inventory=ref_inv,
                    reference_model_bytes=cand_pdb,
                    candidate_model_bytes=ref_pdb,
                )

    def test_20_t16_production_biotite_version_and_availability_fail_closed_guards(
        self,
    ) -> None:
        """Hermetic production fail-closed and test-skip checks under mocked Biotite metadata (#1573)."""
        stub_struc = types.ModuleType("biotite.structure")
        stub_biotite = types.ModuleType("biotite")
        stub_biotite.structure = stub_struc  # type: ignore[attr-defined]

        with self.subTest("production_rejects_biotite_1_6_0_metadata"):
            with (
                mock.patch.dict(
                    _T16_BIOTITE_AA_RESNAME_CACHE,
                    {},
                    clear=True,
                ),
                mock.patch.dict(
                    sys.modules,
                    {
                        "biotite": stub_biotite,
                        "biotite.structure": stub_struc,
                    },
                ),
                mock.patch(
                    "importlib.metadata.version",
                    return_value="1.6.0",
                ),
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "T16 amino-acid membership requires pinned biotite==1\\.7\\.1, got '1\\.6\\.0'; refusing to fall back to ATOM record-type membership",
                ):
                    derive_t16_chain_sequence_inventory(
                        model_role="reference",
                        declared_chain_sequences={"A": ["ALA"]},
                        require_byte_verified_completeness=False,
                    )

        with self.subTest("production_rejects_missing_biotite_package_metadata"):
            with (
                mock.patch.dict(
                    _T16_BIOTITE_AA_RESNAME_CACHE,
                    {},
                    clear=True,
                ),
                mock.patch.dict(
                    sys.modules,
                    {
                        "biotite": stub_biotite,
                        "biotite.structure": stub_struc,
                    },
                ),
                mock.patch(
                    "importlib.metadata.version",
                    side_effect=importlib.metadata.PackageNotFoundError(
                        "biotite"
                    ),
                ),
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "T16 amino-acid membership requires biotite package metadata for version 1\\.7\\.1; refusing to fall back to ATOM record-type membership",
                ):
                    derive_t16_chain_sequence_inventory(
                        model_role="reference",
                        declared_chain_sequences={"A": ["ALA"]},
                        require_byte_verified_completeness=False,
                    )

        with self.subTest("production_rejects_unimportable_biotite_structure"):
            with (
                mock.patch.dict(
                    _T16_BIOTITE_AA_RESNAME_CACHE,
                    {},
                    clear=True,
                ),
                mock.patch.dict(
                    sys.modules,
                    {
                        "biotite": None,
                        "biotite.structure": None,
                    },
                ),
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "T16 amino-acid membership requires biotite 1\\.7\\.1 \\(biotite\\.structure\\.filter_amino_acids\\); biotite is not importable",
                ):
                    derive_t16_chain_sequence_inventory(
                        model_role="reference",
                        declared_chain_sequences={"A": ["ALA"]},
                        require_byte_verified_completeness=False,
                    )

        with self.subTest("fixture_helper_skips_when_metadata_is_1_6_0"):
            with (
                mock.patch.dict(
                    sys.modules,
                    {
                        "biotite": stub_biotite,
                        "biotite.structure": stub_struc,
                    },
                ),
                mock.patch(
                    "importlib.metadata.version",
                    return_value="1.6.0",
                ),
            ):
                with self.assertRaisesRegex(
                    unittest.SkipTest,
                    "T16 fixture requires optional biotite==1\\.7\\.1 \\(installed: 1\\.6\\.0\\)",
                ):
                    self._require_pinned_t16_biotite()

        with self.subTest("fixture_helper_skips_when_metadata_is_absent"):
            with (
                mock.patch.dict(
                    sys.modules,
                    {
                        "biotite": stub_biotite,
                        "biotite.structure": stub_struc,
                    },
                ),
                mock.patch(
                    "importlib.metadata.version",
                    side_effect=importlib.metadata.PackageNotFoundError(
                        "biotite"
                    ),
                ),
            ):
                with self.assertRaisesRegex(
                    unittest.SkipTest,
                    "T16 fixture requires optional biotite==1\\.7\\.1 \\(installed: absent\\)",
                ):
                    self._require_pinned_t16_biotite()

        orig_import = __import__

        def _import_raising_import_error(
            name: str,
            *args: Any,
            **kwargs: Any,
        ) -> Any:
            if name == "biotite.structure" or name.startswith("biotite."):
                raise ImportError("mocked broken biotite.structure installation")
            return orig_import(name, *args, **kwargs)

        def _import_raising_runtime_error(
            name: str,
            *args: Any,
            **kwargs: Any,
        ) -> Any:
            if name == "biotite.structure" or name.startswith("biotite."):
                raise RuntimeError(
                    "mocked runtime error during biotite.structure import"
                )
            return orig_import(name, *args, **kwargs)

        with self.subTest(
            "fixture_helper_propagates_import_error_when_metadata_is_1_7_1"
        ):
            with (
                mock.patch(
                    "importlib.metadata.version",
                    return_value=T16_BIOTITE_SASA_VERSION,
                ),
                mock.patch(
                    "builtins.__import__",
                    side_effect=_import_raising_import_error,
                ),
            ):
                with self.assertRaisesRegex(
                    ImportError,
                    "mocked broken biotite\\.structure installation",
                ):
                    self._require_pinned_t16_biotite()

        with self.subTest(
            "fixture_helper_propagates_runtime_error_when_metadata_is_1_7_1"
        ):
            with (
                mock.patch(
                    "importlib.metadata.version",
                    return_value=T16_BIOTITE_SASA_VERSION,
                ),
                mock.patch(
                    "builtins.__import__",
                    side_effect=_import_raising_runtime_error,
                ),
            ):
                with self.assertRaisesRegex(
                    RuntimeError,
                    "mocked runtime error during biotite\\.structure import",
                ):
                    self._require_pinned_t16_biotite()

    def test_21_t16_amino_acid_binary32_coordinate_representation_boundary_1639(
        self,
    ) -> None:
        """Hermetic positive and negative tests for T16 binary32 coordinate representation boundary (#1639)."""
        self._require_pinned_t16_biotite()
        ref_pdb = self._build_t16_homodimer_pdb_bytes(coord_shift=0.0)
        cand_pdb = self._build_t16_homodimer_pdb_bytes(coord_shift=0.25)

        expected_first_source_key = (1, "B", 10, "", "ALA", "N", "")

        def _with_first_atom_x_token(pdb_bytes: bytes, x_token: str) -> bytes:
            self.assertLessEqual(len(x_token), 8)
            lines = pdb_bytes.decode("ascii").splitlines()
            replaced = False
            for idx, line in enumerate(lines):
                if line.startswith(("ATOM  ", "HETATM")) and not replaced:
                    first_key = (
                        1,
                        line[21:22].strip(),
                        int(line[22:26].strip()),
                        line[26:27].strip(),
                        line[17:20].strip(),
                        line[12:16].strip(),
                        line[16:17].strip(),
                    )
                    self.assertEqual(first_key, expected_first_source_key)
                    lines[idx] = f"{line[:30]}{x_token:>8s}{line[38:]}"
                    replaced = True
            self.assertTrue(replaced)
            return ("\n".join(lines) + "\n").encode("ascii")

        def _find_unique_u11_atom(
            u11_rec: Mapping[str, Any],
            target_key: tuple[int, str, int, str, str, str, str],
        ) -> dict[str, Any]:
            matches = [
                atom
                for atom in u11_rec["atoms"]
                if (
                    atom["model_num"],
                    atom["chain_id"],
                    atom["resseq"],
                    atom["icode"],
                    atom["resname"],
                    atom["atom_name"],
                    atom["altloc"],
                )
                == target_key
            ]
            self.assertEqual(len(matches), 1)
            return matches[0]

        # 1. Positive control: ordinary coordinates and high-magnitude finite binary32-representable PDB coordinate ("3.402e38"):
        finite_high_pdb = _with_first_atom_x_token(cand_pdb, "3.402e38")
        finite_high_u11 = derive_parent_atom_inventory_from_pdb_bytes(
            finite_high_pdb,
            model_format="pdb",
        )
        finite_high_atom = _find_unique_u11_atom(
            finite_high_u11,
            expected_first_source_key,
        )
        self.assertEqual(finite_high_atom["x"], 3.402e38)
        self.assertEqual(finite_high_atom["coordinates"][0], 3.402e38)
        finite_high_t16_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=finite_high_pdb,
            inventory_record=finite_high_u11,
        )
        _assert_result_free_invariants(self, finite_high_t16_inv)
        self.assertEqual(
            verify_t16_chain_sequence_inventory_record(
                finite_high_t16_inv,
                model_bytes=finite_high_pdb,
                inventory_record=finite_high_u11,
                require_byte_verified_completeness=True,
            ),
            finite_high_t16_inv,
        )

        ref_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            model_bytes=ref_pdb,
        )
        cand_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=cand_pdb,
        )
        _, _, expected_pair_ab_5keys = (
            self._expected_t16_homodimer_literal_5keys()
        )
        finite_high_pop = {
            "input_model_sha256": sha256_bytes(finite_high_pdb),
            "bound_model_num": 1,
            "chains": ["A", "B"],
            "assembly_instance_id": "asu_dimer_AB",
            "chain_1_symmetry_operator": "X,Y,Z",
            "chain_2_symmetry_operator": "X,Y,Z",
            "requires_symmetry_expansion": False,
            "is_same_molecule_fragment_pair": False,
            "selection_scope": "protein_atoms_only",
            "included_heterogen_residue_keys": [],
            "included_water_residue_keys": [],
            "included_atom_5keys": expected_pair_ab_5keys,
        }
        finite_high_mapping = build_t16_symmetric_mapping_and_headline_contract(
            target_id="T16_DIMER",
            reference_sequence_inventory=ref_inv,
            candidate_sequence_inventory=finite_high_t16_inv,
            reference_model_bytes=ref_pdb,
            candidate_model_bytes=finite_high_pdb,
            selected_candidate_chains=["A", "B"],
            baseline_reference_chains=["A", "B"],
            submitted_mapping_controls=[
                {"interface_id": "iface_AB_canonical", "mapping": "AB:AB"},
                {"interface_id": "iface_BA_swapped", "mapping": "AB:BA"},
            ],
            headline_interface_id="iface_AB_canonical",
            headline_mapping="AB:AB",
            headline_selection_reason_kind=(
                "prerecorded_reference_canonical_order"
            ),
            headline_selection_reason="Canonical dimer order.",
        )
        finite_high_bsa = (
            build_t16_bsa_pisa_population_and_arithmetic_contract(
                target_id="T16_DIMER",
                interface_id="iface_AB_canonical",
                biotite_population=finite_high_pop,
                pisa_population=finite_high_pop,
                candidate_sequence_inventory=finite_high_t16_inv,
                candidate_model_bytes=finite_high_pdb,
                require_matched_population=True,
                require_byte_verified_population=True,
            )
        )
        finite_high_unified = (
            build_t16_interface_and_assembly_evaluator_contract(
                target_id="T16_DIMER",
                reference_sequence_inventory=ref_inv,
                candidate_sequence_inventory=finite_high_t16_inv,
                symmetric_mapping_and_headline_contract=finite_high_mapping,
                bsa_pisa_population_and_arithmetic_contract=finite_high_bsa,
                reference_model_bytes=ref_pdb,
                candidate_model_bytes=finite_high_pdb,
            )
        )
        finite_high_verify = (
            verify_t16_interface_and_assembly_evaluator_contract(
                finite_high_unified,
                reference_model_bytes=ref_pdb,
                candidate_model_bytes=finite_high_pdb,
            )
        )
        self.assertIs(finite_high_verify["candidate_bytes_verified"], True)

        # 2. Positive control for round-to-nearest binary32 finite boundary (3.4028235e38 > float32 max nominal, yet rounds to finite float32):
        base_u11 = derive_parent_atom_inventory_from_pdb_bytes(
            cand_pdb,
            model_format="pdb",
        )

        def _build_attested_u11_with_first_canonical_x(
            x_val: float,
        ) -> dict[str, Any]:
            attested_atoms = copy.deepcopy(base_u11["atoms"])
            attested_atoms[0]["x"] = x_val
            attested_atoms[0]["coordinates"] = [
                x_val,
                attested_atoms[0]["y"],
                attested_atoms[0]["z"],
            ]
            return build_source_attested_atom_inventory_record(
                attested_atoms,
                parent_model_sha256=base_u11["parent_model_sha256"],
                model_format="pdb",
                attestation_note=(
                    "Synthetic source-attested T16 coordinate representation "
                    "fixture (#1639 / #1654)."
                ),
            )

        round_to_finite_u11 = _build_attested_u11_with_first_canonical_x(
            3.4028235e38
        )
        self.assertEqual(round_to_finite_u11["atoms"][0]["x"], 3.4028235e38)
        self.assertEqual(
            round_to_finite_u11["atoms"][0]["coordinates"][0],
            3.4028235e38,
        )
        round_to_finite_t16 = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            inventory_record=round_to_finite_u11,
            declared_chain_sequences=cand_inv["chain_residue_sequences"],
            observed_protein_chains=cand_inv["observed_protein_chains"],
            require_byte_verified_completeness=False,
        )
        self.assertEqual(
            round_to_finite_t16["inventory_sha256"],
            round_to_finite_u11["inventory_sha256"],
        )
        self.assertEqual(
            verify_t16_chain_sequence_inventory_record(
                round_to_finite_t16,
                inventory_record=round_to_finite_u11,
                require_byte_verified_completeness=False,
            ),
            round_to_finite_t16,
        )

        # 3. Negative controls: raw PDB amino-acid coordinates ("1e154", "-1e154", "1e39") overflow binary32 while U11 parser remains binary64-valid:
        for bad_token in ("1e154", "-1e154", "1e39"):
            overflow_pdb = _with_first_atom_x_token(cand_pdb, bad_token)
            overflow_u11 = derive_parent_atom_inventory_from_pdb_bytes(
                overflow_pdb,
                model_format="pdb",
            )
            overflow_atom = _find_unique_u11_atom(
                overflow_u11,
                expected_first_source_key,
            )
            self.assertEqual(overflow_atom["x"], float(bad_token))
            self.assertEqual(overflow_atom["coordinates"][0], float(bad_token))

            with self.subTest(f"derive_t16_raw_bytes_rejects_{bad_token}"):
                with self.assertRaisesRegex(
                    ValueError,
                    "has binary64 coordinates .* that overflow to non-finite IEEE-754 binary32 .* under pinned biotite==1\\.7\\.1 PDBFile\\.get_structure float32 coordinate representation",
                ):
                    derive_t16_chain_sequence_inventory(
                        model_role="candidate",
                        model_bytes=overflow_pdb,
                    )

            with self.subTest(
                f"derive_t16_with_u11_inventory_rejects_{bad_token}"
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "has binary64 coordinates .* that overflow to non-finite IEEE-754 binary32 .* under pinned biotite==1\\.7\\.1 PDBFile\\.get_structure float32 coordinate representation",
                ):
                    derive_t16_chain_sequence_inventory(
                        model_role="candidate",
                        model_bytes=overflow_pdb,
                        inventory_record=overflow_u11,
                    )

            rehashed_cand_inv = copy.deepcopy(cand_inv)
            rehashed_cand_inv["parent_model_sha256"] = overflow_u11[
                "parent_model_sha256"
            ]
            rehashed_cand_inv["inventory_sha256"] = overflow_u11[
                "inventory_sha256"
            ]
            rehashed_cand_no_sha = {
                k: v
                for k, v in rehashed_cand_inv.items()
                if k != "inventory_receipt_sha256"
            }
            rehashed_cand_inv["inventory_receipt_sha256"] = (
                canonical_json_sha256(rehashed_cand_no_sha)
            )
            with self.subTest(
                f"verify_t16_inventory_replay_rejects_{bad_token}"
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "has binary64 coordinates .* that overflow to non-finite IEEE-754 binary32 .* under pinned biotite==1\\.7\\.1 PDBFile\\.get_structure float32 coordinate representation",
                ):
                    verify_t16_chain_sequence_inventory_record(
                        rehashed_cand_inv,
                        model_bytes=overflow_pdb,
                        require_byte_verified_completeness=True,
                    )

            with self.subTest(
                f"build_t16_unified_contract_rejects_{bad_token}"
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "has binary64 coordinates .* that overflow to non-finite IEEE-754 binary32 .* under pinned biotite==1\\.7\\.1 PDBFile\\.get_structure float32 coordinate representation",
                ):
                    build_t16_interface_and_assembly_evaluator_contract(
                        target_id="T16_DIMER",
                        reference_sequence_inventory=ref_inv,
                        candidate_sequence_inventory=rehashed_cand_inv,
                        symmetric_mapping_and_headline_contract=(
                            finite_high_mapping
                        ),
                        bsa_pisa_population_and_arithmetic_contract=(
                            finite_high_bsa
                        ),
                        reference_model_bytes=ref_pdb,
                        candidate_model_bytes=overflow_pdb,
                    )

            forged_unified = copy.deepcopy(finite_high_unified)
            forged_unified["candidate_sequence_inventory"] = copy.deepcopy(
                rehashed_cand_inv
            )
            forged_unified["candidate_sequence_inventory_sha256"] = (
                rehashed_cand_inv["inventory_receipt_sha256"]
            )
            forged_unified["candidate_parent_model_sha256"] = overflow_u11[
                "parent_model_sha256"
            ]
            forged_unified_no_sha = {
                k: v
                for k, v in forged_unified.items()
                if k != "contract_receipt_sha256"
            }
            forged_unified["contract_receipt_sha256"] = canonical_json_sha256(
                forged_unified_no_sha
            )
            with self.subTest(
                f"verify_t16_unified_contract_replay_rejects_{bad_token}"
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "has binary64 coordinates .* that overflow to non-finite IEEE-754 binary32 .* under pinned biotite==1\\.7\\.1 PDBFile\\.get_structure float32 coordinate representation",
                ):
                    verify_t16_interface_and_assembly_evaluator_contract(
                        forged_unified,
                        reference_model_bytes=ref_pdb,
                        candidate_model_bytes=overflow_pdb,
                    )

        # 4. Negative controls for source-attested inventory_record (model_bytes=None) with binary64 coordinates overflowing binary32:
        for bad_float in (3.4028236e38, 1e39, 1e154, -1e154):
            bad_u11 = _build_attested_u11_with_first_canonical_x(bad_float)
            self.assertEqual(bad_u11["atoms"][0]["x"], bad_float)
            self.assertEqual(bad_u11["atoms"][0]["coordinates"][0], bad_float)

            with self.subTest(
                f"source_attested_inventory_record_derive_rejects_{bad_float!r}"
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "in inventory_record \\(bound_model_num=1\\) has binary64 coordinates .* that overflow to non-finite IEEE-754 binary32",
                ):
                    derive_t16_chain_sequence_inventory(
                        model_role="candidate",
                        inventory_record=bad_u11,
                        declared_chain_sequences=cand_inv[
                            "chain_residue_sequences"
                        ],
                        observed_protein_chains=cand_inv[
                            "observed_protein_chains"
                        ],
                        require_byte_verified_completeness=False,
                    )

            forged_attested_t16 = copy.deepcopy(round_to_finite_t16)
            forged_attested_t16["inventory_sha256"] = bad_u11[
                "inventory_sha256"
            ]
            forged_attested_no_sha = {
                k: v
                for k, v in forged_attested_t16.items()
                if k != "inventory_receipt_sha256"
            }
            forged_attested_t16["inventory_receipt_sha256"] = (
                canonical_json_sha256(forged_attested_no_sha)
            )
            with self.subTest(
                f"source_attested_inventory_record_verify_rejects_{bad_float!r}"
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "in inventory_record \\(bound_model_num=1\\) has binary64 coordinates .* that overflow to non-finite IEEE-754 binary32",
                ):
                    verify_t16_chain_sequence_inventory_record(
                        forged_attested_t16,
                        inventory_record=bad_u11,
                        require_byte_verified_completeness=False,
                    )


if __name__ == "__main__":
    unittest.main()
