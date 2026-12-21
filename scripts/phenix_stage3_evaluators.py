#!/usr/bin/env python3
"""Result-free Stage 3 reciprocal-space, heavy-atom bijection, T05/covalent geometry, and T16 symmetric-interface/BSA evaluator contracts (U06 / U07 / Task 1579 items 1-5).

Scope and epistemic boundary:
- Implements Task 1579 / Task 2020 / Task 2021 / Task 2022 items 1-5:
  1. Three distinct, unaveraged co-reported reciprocal-space channels (`U06`):
     - ``phenix_model_vs_data_wk1995`` (`phenix.model_vs_data` with `scattering_table = wk1995`).
     - ``gemmi_wk1995_binwise_work_rescaled_20bins`` (`gemmi sfcalc` with `wk1995`, bulk-solvent
       mask `r_probe = 1.1 A`, `r_shrink = 0.9 A`, followed by `scripts/gemmi_rfactor.py`
       `binwise_scale` in 20 equal-count linear reflection-count bins via
       `np.array_split(np.argsort(s2), 20)` fit strictly on active post-withholding
       `retained_work_hkls` and applied unchanged to `free_hkls` and `sleep_hkls`).
     - ``gemmi_sfcalc_scale_to_raw_companion`` (direct summation of globally scaled
       `gemmi sfcalc --scale-to` `FC` values with `wk1995`, `r_probe = 1.1 A`,
       `r_shrink = 0.9 A`, without the extra 20-bin post-hoc rescaling).
  2. Exact independent per-channel `(work, free, sleep)` `(H, K, L)` set equality, full
     `R_sleep` partition-plan replay from raw `parent_mtz_bytes`, per-reflection source
     observation/flag/crystallographic-context binding (preserving finite zero and negative
     `F` when `SIGF > 0`), explicit separation of the supplied 20-bin ordering domain from
     the active-work (`retained_work_hkls`) post-rescale fit and global-fallback domains, and
     explicit separation between deterministic downstream 20-bin work-only post-rescaling and
     unverified upstream/native tool execution.
  3. Non-hydrogen (`non-H/D`) heavy-atom comparison population builder and 1-to-1 bijection
     verifier (`U07` item 1) bridging the 7-tuple inventory identity
     `(model_num, chain_id, resseq, icode, resname, atom_name, altloc)` in
     `scripts/phenix_stage3_active_site.py` to an explicitly model-bound 5-tuple heavy-atom
     comparison identity `(chain_id, resseq, icode, resname, atom_name)` for `T01`, `T02`, and
     `T10`, enforcing highest-occupancy conformer selection with exact maximum-occupancy tie
     broken to `altloc == "A"` only when `"A"` is among the tied maxima, rejecting any
     unresolved tie without `"A"` at the maximum occupancy, rejecting completeness/bijection
     claims from `source_attested_unverified` inventories without raw PDB bytes, tracking
     solvent (`water_hetatm_record`) additions/removals separately, and keeping
     residue-coherent multi-atom altloc policy explicitly `"unassessed"`.
  4. Dual `T05` geometry readout contract (`U07` item 2:
     `standardized_reduce_nuclear_noflip_probe` with `reduce 4.16.250520 -Nuclear -NOFLIP` +
     standalone `probe 2.26.021123` alongside `as_output_coordinates` with standalone
     `probe 2.26.021123` and no re-protonation, pinning coordinate SHA-256, dictionary
     identity/SHA-256, atom-classifier scope, and positive integer clashscore
     `contact_atom_denominator` per branch with zero `#798` / `#799` / `#790` equivalence or
     pass-criterion claims), separate co-reported covalent geometry restraint library channels
     (`U07` item 3: `phenix_model_statistics_cdl` against `"CDL"` and `gemmi_rmsz_clibd_mon`
     against `"$CLIBD_MON"` without averaging dictionaries or conflating `RMSD` with `RMSZ`),
     and suspended `T14_asn_gln_his_flip_set_conflicts` (`flip_conflict`, `U07` item 5:
     `policy_state = "suspended"`, `evidence_state = "producer_mismatch"`,
     `gradeable = False`).
  5. `T16` symmetric chain permutation, independent headline selection, and two-sided BSA vs.
     `2 * PISA interface_area` population-binding evaluator contracts (`U07` item 4 / `Task 2022`):
     derives observed protein residue-name sequences in exact PDB file traversal order using pinned
     `biotite 1.7.1` `biotite.structure.filter_amino_acids` membership on exact source residue names
     (matching `t16_interface_quality._protein_chain_sequences` and `run_biotite_bsa`, independent of
     `ATOM` vs. `HETATM`, including `HETATM` amino acids such as `MSE`/`ALA` and excluding `ATOM`
     nucleotides, never from 7-key sorted inventory order), explicitly rejects any nonblank `altloc`
     on amino-acid records (including `H`/`D`) in `bound_model_num` as a stricter supported-input
     boundary (since `t16_interface_quality.py` calls Biotite `get_structure(model=1)` with default
     `altloc="first"`, retaining blank plus the first labeled conformer per residue, which can
     diverge from `U07` occupancy-max selection), explicitly rejects lowercase `'h'`/`'d'` element
     symbols in PDB columns 77-78 on amino-acid records in `bound_model_num` (since
     `phenix_stage3_active_site` canonicalizes `'h'`/`'d'` to `'H'`/`'D'` with `is_hydrogen=True`
     whereas pinned `biotite 1.7.1` preserves raw element casing and `filter_heavy` / `sasa`
     excludes only exact uppercase `'H'`/`'D'`), derives effective heavy-atom 5-keys directly from
     the verified inventory plus amino-acid mask (excluding uppercase `H`/`D` per default ProtOr
     radii in `biotite/structure/sasa.py`), enforces complete reference sequence-equivalent
     mapping controls (preserving reference equivalence when candidate chains differ by truncations
     or mutations, canonicalizing mapping bijections before duplicate checks, distinguishing the
     selected two-chain interface scope from multi-chain equivalence-class Cartesian sets and
     whole-assembly coverage, and rejecting or explicitly flagging bounded factorial overflow
     without silent truncation), binds an explicit headline interface selection reason and
     optional declared source record (binding target, selected chains, canonical mapping,
     interface ID, reason kind, and exact reason text while keeping independent preregistration
     provenance explicitly unverified until an external frozen preregistration authority is
     verified before execution, and never selecting by highest DockQ score or submission
     order), and binds exact matched interface atom/heterogen/assembly-instance populations for
     two-sided Biotite BSA (`separated_sasa_a2 - complex_sasa_a2`) versus `2 * PISA`
     per-side `interface_area`.
- Actual runtime output parser compatibility (`runtime_output_parser_compatibility_status =
  "unassessed"`), native tool execution proof (`native_execution_verified = False`),
  upstream global fit-domain verification (`upstream_global_fit_domain_verification_status =
  "unassessed"`), and `U10` Stage 2/3 geometry producer selection
  (`u10_stage2_stage3_geometry_producer_selection_status = "unassessed"`) remain explicitly
  unassessed.
- Does not compute or emit real trial R-factor, geometry, or interface outcomes
  (`outcomes_included = False`, `trial_r_values_computed = False`,
  `trial_geometry_outcomes_computed = False`, `trial_interface_outcomes_computed = False`)
  and does not execute native tools.
- Every public Stage 3 receipt stamps:
  ``registration_status = "selected_decisions_recorded"``,
  ``held_out_enrolled = False``,
  ``frozen_result_free = False``,
  ``execution_authorized = False``,
  ``outcomes_included = False``,
  ``selected_identifier = None``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import copy
import itertools
import math
from pathlib import Path
import re
import struct
import sys
from typing import Any

import numpy as np

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from audit_1sar_retained_evidence import (  # noqa: E402
    _mtz_headers,
    mtz_crystallographic_context,
)
from gemmi_rfactor import binwise_scale  # noqa: E402
from phenix_stage2_selector import (  # noqa: E402
    validate_readout_contract,
)
from phenix_stage3_active_site import (  # noqa: E402
    BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
    INVENTORY_COMPLETENESS_UNASSESSED,
    INVENTORY_COMPLETENESS_VERIFIED_PDB,
    INVENTORY_SOURCE_MODE_SOURCE_ATTESTED,
    INVENTORY_SOURCE_MODE_VERIFIED_PDB,
    RECORD_CATEGORY_SCOPE_PROXY,
    WATER_RESNAMES,
    _derive_u07_conformer_projection,
    _evaluate_u07_pos6_group,
    _parse_raw_pdb_coordinate_lines,
    _strict_inventory_or_receipt_values_equal,
    assert_no_forged_inventory_claims,
    derive_parent_atom_inventory_from_pdb_bytes,
    validate_atom_identity_key,
    verify_parent_atom_inventory_record,
    verify_supplied_atom_inventory_against_parent_pdb,
)
from phenix_stage3_contracts import (  # noqa: E402
    REGISTRATION_STATUS,
    assert_no_forged_status_claims,
    canonical_json_bytes,
    canonical_json_sha256,
    parse_strict_json_bytes,
    sha256_bytes,
    stamp_result_free_receipt,
    validate_finite_number,
    validate_non_empty_str,
    validate_sha256,
    validate_strict_bool,
    validate_strict_int,
    verify_optional_expected_sha256,
)
from phenix_stage3_rsleep import (  # noqa: E402
    _hkl_list_digest,
    _normalize_flag_contract,
    _normalize_input_labels,
    _parse_hkl_set_from_receipt,
    _read_mtz_observation_triplets,
    _reject_extra_kwargs,
    _retained_resolution_metrics,
    _validate_and_resolve_mtz_symmetry,
    _validate_hkl_triplet,
    _validate_mtz_serialized_extent_and_trailer,
    verify_rsleep_partition_plan,
    verify_rsleep_transformation_manifest,
)
from t03_reflection_retention import (  # noqa: E402
    _require_supported_mtz,
    audit_mtz_retention,
)
from t16_interface_quality import (  # noqa: E402
    _sequence_equivalent_mappings,
    buried_surface_area,
)

RECIPROCAL_SPACE_SOURCE_OBSERVATIONS_SCHEMA = (
    "phenix_stage3_reciprocal_space_source_observations_v1"
)
RECIPROCAL_SPACE_CHANNEL_PARTITION_RECEIPT_SCHEMA = (
    "phenix_stage3_reciprocal_space_channel_partition_receipt_v1"
)
GEMMI_WORK_FITTED_BINWISE_POST_RESCALE_RECEIPT_SCHEMA = (
    "phenix_stage3_gemmi_work_fitted_binwise_post_rescale_receipt_v1"
)
RECIPROCAL_SPACE_EVALUATORS_CONTRACT_SCHEMA = (
    "phenix_stage3_reciprocal_space_evaluators_contract_v1"
)
RECIPROCAL_SPACE_EVALUATORS_VERIFY_RECEIPT_SCHEMA = (
    "phenix_stage3_reciprocal_space_evaluators_verification_receipt_v1"
)

CHANNEL_PHENIX_MODEL_VS_DATA = "phenix_model_vs_data_wk1995"
CHANNEL_GEMMI_BINWISE_RESCALED = "gemmi_wk1995_binwise_work_rescaled_20bins"
CHANNEL_GEMMI_SFCALC_RAW_COMPANION = "gemmi_sfcalc_scale_to_raw_companion"

RECIPROCAL_SPACE_CHANNEL_IDS: tuple[str, str, str] = (
    CHANNEL_PHENIX_MODEL_VS_DATA,
    CHANNEL_GEMMI_BINWISE_RESCALED,
    CHANNEL_GEMMI_SFCALC_RAW_COMPANION,
)

RECIPROCAL_SPACE_SCATTERING_TABLE = "wk1995"
GEMMI_BULK_SOLVENT_R_PROBE_ANGSTROM = 1.1
GEMMI_BULK_SOLVENT_R_SHRINK_ANGSTROM = 0.9
GEMMI_POST_RESCALE_NBINS = 20
GEMMI_POST_RESCALE_EPS_DENOM_FLOOR = 1e-12
GEMMI_POST_RESCALE_BIN_SPLITTING_RULE = (
    "equal_count_linear_reflection_count_bins_np_array_split_argsort_s2"
)
GEMMI_POST_RESCALE_FIT_DOMAIN_ROLE = "active_retained_work_hkls_only"
GEMMI_POST_RESCALE_EMPTY_BIN_FALLBACK_ROLE = (
    "global_active_retained_work_fit_scale"
)

ACTIVE_WORK_PARTITION_ROLE = "retained_work_hkls"
PRE_WITHHOLDING_WORK_PARTITION_ROLE = "work_hkls"

RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS = "unassessed"
NATIVE_EXECUTION_VERIFIED = False
UPSTREAM_GLOBAL_FIT_DOMAIN_VERIFICATION_STATUS = "unassessed"
UPSTREAM_NATIVE_EXECUTION_PROOF_STATUS = (
    "declared_only_unverified_not_native_execution_proof"
)
CROSS_TOOL_AVERAGING_FORBIDDEN = True
TRIAL_R_VALUES_COMPUTED = False

SUPPORTED_BIN_DOMAIN_SCOPES: tuple[str, ...] = (
    "eligible_retained_work_free_sleep_in_parent_mtz_order",
    "explicit_source_bound_ordered_hkls",
)

BIN_DOMAIN_POLICY_STATUS_UNSELECTED = "unselected_pending_policy_decision"
BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE = (
    "implementation_example_not_approved_study_freeze"
)
ALLOWED_BIN_DOMAIN_POLICY_STATUSES: tuple[str, str] = (
    BIN_DOMAIN_POLICY_STATUS_UNSELECTED,
    BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE,
)

BIN_DOMAIN_LAYOUT_STATUS_UNASSESSED = "unassessed_no_bin_domain_declaration"
BIN_DOMAIN_LAYOUT_STATUS_DECLARED_EXAMPLE = (
    "source_bound_implementation_example_only_not_study_freeze"
)

RECIPROCAL_SPACE_CHANNEL_SPECS: dict[str, dict[str, Any]] = {
    CHANNEL_PHENIX_MODEL_VS_DATA: {
        "channel_id": CHANNEL_PHENIX_MODEL_VS_DATA,
        "tool_family": "phenix.model_vs_data",
        "oracle_family": "cctbx_phenix",
        "scattering_table": RECIPROCAL_SPACE_SCATTERING_TABLE,
        "r_probe_angstrom": None,
        "r_shrink_angstrom": None,
        "terminal_estimator_role": "phenix_model_vs_data_native_scaling",
        "post_rescale_mode": "none_native_phenix_scaling",
        "terminal_fc_is_post_rescaled": False,
        "nbins": None,
        "bin_splitting_rule": None,
        "equal_width_shells_claimed": False,
        "registry_gradeability_role": "primary_t06_oracle_of_record",
        "estimator_matched_benchmark_status": "not_applicable_primary_oracle",
    },
    CHANNEL_GEMMI_BINWISE_RESCALED: {
        "channel_id": CHANNEL_GEMMI_BINWISE_RESCALED,
        "tool_family": "gemmi_sfcalc_plus_gemmi_rfactor_binwise_scale",
        "oracle_family": "gemmi_independent_cross_check",
        "scattering_table": RECIPROCAL_SPACE_SCATTERING_TABLE,
        "r_probe_angstrom": GEMMI_BULK_SOLVENT_R_PROBE_ANGSTROM,
        "r_shrink_angstrom": GEMMI_BULK_SOLVENT_R_SHRINK_ANGSTROM,
        "terminal_estimator_role": "20_equal_count_bin_work_only_post_rescale",
        "post_rescale_mode": (
            "20_equal_count_linear_reflection_count_bins_fit_on_retained_work_only"
        ),
        "terminal_fc_is_post_rescaled": True,
        "nbins": GEMMI_POST_RESCALE_NBINS,
        "bin_splitting_rule": GEMMI_POST_RESCALE_BIN_SPLITTING_RULE,
        "equal_width_shells_claimed": False,
        "registry_gradeability_role": (
            "informational_pending_estimator_matched_benchmarks"
        ),
        "estimator_matched_benchmark_status": "unassessed",
    },
    CHANNEL_GEMMI_SFCALC_RAW_COMPANION: {
        "channel_id": CHANNEL_GEMMI_SFCALC_RAW_COMPANION,
        "tool_family": "gemmi_sfcalc_scale_to_direct_sum",
        "oracle_family": "gemmi_independent_cross_check",
        "scattering_table": RECIPROCAL_SPACE_SCATTERING_TABLE,
        "r_probe_angstrom": GEMMI_BULK_SOLVENT_R_PROBE_ANGSTROM,
        "r_shrink_angstrom": GEMMI_BULK_SOLVENT_R_SHRINK_ANGSTROM,
        "terminal_estimator_role": "direct_summation_no_extra_bin_rescale",
        "post_rescale_mode": "none_direct_summation_of_globally_scaled_sfcalc_fc",
        "terminal_fc_is_post_rescaled": False,
        "nbins": None,
        "bin_splitting_rule": None,
        "equal_width_shells_claimed": False,
        "registry_gradeability_role": (
            "r_work_offset_benchmarked_under_registry_section_3_companion_diagnostic"
        ),
        "estimator_matched_benchmark_status": (
            "r_work_section3_envelope_only_r_free_r_sleep_unassessed"
        ),
    },
}

_HEX8_RE = re.compile(r"^[0-9a-f]{8}\Z")


def _float32_word_hex(value: float) -> str:
    return struct.pack("<f", float(value)).hex()


def _validate_hex8_word(value: Any, *, field_name: str) -> str:
    if not isinstance(value, str) or _HEX8_RE.fullmatch(value) is None:
        raise ValueError(
            f"{field_name} must be an 8-character lowercase hex IEEE-754 binary32 word, "
            f"got {value!r}."
        )
    return value


def _parse_ordered_unique_hkl_sequence(
    raw_seq: Any,
    *,
    field_name: str,
) -> tuple[list[list[int]], list[tuple[int, int, int]], set[tuple[int, int, int]]]:
    if isinstance(raw_seq, (str, bytes, bytearray, Mapping)) or not isinstance(
        raw_seq, Sequence
    ):
        raise ValueError(
            f"{field_name} must be a sequence of [H, K, L] integer triplets, "
            f"got {type(raw_seq).__name__}."
        )
    canonical_list: list[list[int]] = []
    ordered_tuples: list[tuple[int, int, int]] = []
    seen: set[tuple[int, int, int]] = set()
    for idx, item in enumerate(raw_seq):
        triplet = _validate_hkl_triplet(
            item,
            field_name=f"{field_name}[{idx}]",
            allow_origin=False,
        )
        if triplet in seen:
            raise ValueError(
                f"{field_name} contains duplicate HKL {list(triplet)} at index {idx}."
            )
        seen.add(triplet)
        ordered_tuples.append(triplet)
        canonical_list.append([triplet[0], triplet[1], triplet[2]])
    if not ordered_tuples:
        raise ValueError(f"{field_name} must be non-empty.")
    return canonical_list, ordered_tuples, seen


def _validate_and_normalize_input_selectors_mapping(
    raw_selectors: Any,
    *,
    field_name: str,
) -> dict[str, Any]:
    if not isinstance(raw_selectors, Mapping):
        raise ValueError(
            f"{field_name} must be a mapping, got {type(raw_selectors).__name__}."
        )
    allowed_keys = {
        "input_labels",
        "f_label",
        "sigf_label",
        "flag_label",
        "flag_values",
        "free_value",
        "work_flag_values",
    }
    extra_keys = sorted(set(raw_selectors.keys()) - allowed_keys)
    if extra_keys:
        raise ValueError(
            f"{field_name} contains unsupported key(s): {extra_keys}."
        )
    f_label, sigf_label, flag_label = _normalize_input_labels(
        raw_selectors.get("input_labels")
    )
    if "f_label" in raw_selectors and raw_selectors["f_label"] != f_label:
        raise ValueError(
            f"{field_name}.f_label ({raw_selectors['f_label']!r}) disagrees with "
            f"input_labels[0] ({f_label!r})."
        )
    if "sigf_label" in raw_selectors and raw_selectors["sigf_label"] != sigf_label:
        raise ValueError(
            f"{field_name}.sigf_label ({raw_selectors['sigf_label']!r}) disagrees with "
            f"input_labels[1] ({sigf_label!r})."
        )
    if "flag_label" in raw_selectors and raw_selectors["flag_label"] != flag_label:
        raise ValueError(
            f"{field_name}.flag_label ({raw_selectors['flag_label']!r}) disagrees with "
            f"input_labels[2] ({flag_label!r})."
        )
    valid_flag_list, checked_free_value = _normalize_flag_contract(
        raw_selectors.get("flag_values"),
        raw_selectors.get("free_value"),
    )
    expected_work_flags = [v for v in valid_flag_list if v != checked_free_value]
    if "work_flag_values" in raw_selectors:
        raw_work_flags = raw_selectors["work_flag_values"]
        if (
            isinstance(raw_work_flags, (str, bytes, bytearray, Mapping))
            or not isinstance(raw_work_flags, Sequence)
        ):
            raise ValueError(
                f"{field_name}.work_flag_values must be a sequence of strict ints."
            )
        parsed_work_flags = [
            validate_strict_int(v, field_name=f"{field_name}.work_flag_values[{i}]")
            for i, v in enumerate(raw_work_flags)
        ]
        if parsed_work_flags != expected_work_flags:
            raise ValueError(
                f"{field_name}.work_flag_values ({parsed_work_flags}) does not match "
                f"non-free flag_values ({expected_work_flags})."
            )
    return {
        "input_labels": [f_label, sigf_label, flag_label],
        "f_label": f_label,
        "sigf_label": sigf_label,
        "flag_label": flag_label,
        "flag_values": valid_flag_list,
        "free_value": checked_free_value,
        "work_flag_values": expected_work_flags,
    }


def _verify_intake_flag_selector_binding(
    intake_binding: Mapping[str, Any],
    *,
    expected_input_selectors: Mapping[str, Any],
) -> dict[str, Any]:
    """Verify Stage 3 intake flag selector names against R_sleep input_selectors."""
    if not isinstance(intake_binding, Mapping):
        raise ValueError(
            f"intake_flag_selector_binding must be a mapping, "
            f"got {type(intake_binding).__name__}."
        )
    allowed_keys = {"free_flag_label", "valid_flag_set", "test_flag_value"}
    extra_keys = sorted(set(intake_binding.keys()) - allowed_keys)
    missing_keys = sorted(allowed_keys - set(intake_binding.keys()))
    if extra_keys or missing_keys:
        raise ValueError(
            f"intake_flag_selector_binding requires exact keys {sorted(allowed_keys)}; "
            f"missing={missing_keys}, extra={extra_keys}."
        )
    free_flag_label = validate_non_empty_str(
        intake_binding.get("free_flag_label"),
        field_name="intake_flag_selector_binding.free_flag_label",
    )
    valid_flag_list, test_flag_value = _normalize_flag_contract(
        intake_binding.get("valid_flag_set"),
        intake_binding.get("test_flag_value"),
    )
    if free_flag_label != expected_input_selectors["flag_label"]:
        raise ValueError(
            f"intake_flag_selector_binding.free_flag_label ({free_flag_label!r}) "
            f"does not match input_selectors.flag_label "
            f"({expected_input_selectors['flag_label']!r})."
        )
    if valid_flag_list != list(expected_input_selectors["flag_values"]):
        raise ValueError(
            f"intake_flag_selector_binding.valid_flag_set ({valid_flag_list}) "
            f"does not match input_selectors.flag_values "
            f"({expected_input_selectors['flag_values']})."
        )
    if test_flag_value != expected_input_selectors["free_value"]:
        raise ValueError(
            f"intake_flag_selector_binding.test_flag_value ({test_flag_value}) "
            f"does not match input_selectors.free_value "
            f"({expected_input_selectors['free_value']})."
        )
    return {
        "free_flag_label": free_flag_label,
        "valid_flag_set": valid_flag_list,
        "test_flag_value": test_flag_value,
    }


def _normalize_hkl_keyed_mapping(
    raw_map: Any,
    *,
    field_name: str,
) -> dict[tuple[int, int, int], Any]:
    """Normalize a mapping keyed by 3-int HKL tuples or sequences of [H, K, L] records."""
    if not isinstance(raw_map, Mapping):
        raise ValueError(
            f"{field_name} must be a mapping keyed by (H, K, L), "
            f"got {type(raw_map).__name__}."
        )
    out: dict[tuple[int, int, int], Any] = {}
    for raw_k, val in raw_map.items():
        triplet = _validate_hkl_triplet(
            raw_k,
            field_name=f"{field_name}.key",
            allow_origin=False,
        )
        if triplet in out:
            raise ValueError(
                f"{field_name} contains duplicate HKL key {list(triplet)}."
            )
        out[triplet] = val
    return out


def _normalize_single_observation_entry(
    hkl: tuple[int, int, int],
    raw_entry: Any,
    *,
    field_name: str,
    valid_flag_set: set[int],
) -> dict[str, Any]:
    if not isinstance(raw_entry, Mapping):
        raise ValueError(
            f"{field_name} for HKL {list(hkl)} must be a mapping, "
            f"got {type(raw_entry).__name__}."
        )
    allowed_keys = {
        "hkl",
        "f_obs",
        "sigf_obs",
        "flag_value",
        "inv_d2",
        "d_spacing",
        "f_word_hex",
        "sigf_word_hex",
        "flag_word_hex",
        "source_row_index",
    }
    extra_keys = sorted(set(raw_entry.keys()) - allowed_keys)
    if extra_keys:
        raise ValueError(
            f"{field_name} for HKL {list(hkl)} contains unsupported key(s): {extra_keys}."
        )
    if "hkl" in raw_entry:
        entry_hkl = _validate_hkl_triplet(
            raw_entry["hkl"],
            field_name=f"{field_name}[{list(hkl)}].hkl",
            allow_origin=False,
        )
        if entry_hkl != hkl:
            raise ValueError(
                f"{field_name} key {list(hkl)} disagrees with inner hkl {list(entry_hkl)}."
            )
    f_obs = validate_finite_number(
        raw_entry.get("f_obs"),
        field_name=f"{field_name}[{list(hkl)}].f_obs",
    )
    sigf_obs = validate_finite_number(
        raw_entry.get("sigf_obs"),
        field_name=f"{field_name}[{list(hkl)}].sigf_obs",
        strictly_positive=True,
    )
    flag_value = validate_strict_int(
        raw_entry.get("flag_value"),
        field_name=f"{field_name}[{list(hkl)}].flag_value",
    )
    if flag_value not in valid_flag_set:
        raise ValueError(
            f"{field_name}[{list(hkl)}].flag_value ({flag_value}) is not in "
            f"valid_flag_set ({sorted(valid_flag_set)})."
        )
    inv_d2 = validate_finite_number(
        raw_entry.get("inv_d2"),
        field_name=f"{field_name}[{list(hkl)}].inv_d2",
        strictly_positive=True,
    )
    if "d_spacing" in raw_entry and raw_entry["d_spacing"] is not None:
        d_spacing = validate_finite_number(
            raw_entry.get("d_spacing"),
            field_name=f"{field_name}[{list(hkl)}].d_spacing",
            strictly_positive=True,
        )
    else:
        d_spacing = float(1.0 / math.sqrt(inv_d2))

    f_word_hex = (
        _validate_hex8_word(
            raw_entry["f_word_hex"],
            field_name=f"{field_name}[{list(hkl)}].f_word_hex",
        )
        if "f_word_hex" in raw_entry and raw_entry["f_word_hex"] is not None
        else _float32_word_hex(f_obs)
    )
    sigf_word_hex = (
        _validate_hex8_word(
            raw_entry["sigf_word_hex"],
            field_name=f"{field_name}[{list(hkl)}].sigf_word_hex",
        )
        if "sigf_word_hex" in raw_entry and raw_entry["sigf_word_hex"] is not None
        else _float32_word_hex(sigf_obs)
    )
    flag_word_hex = (
        _validate_hex8_word(
            raw_entry["flag_word_hex"],
            field_name=f"{field_name}[{list(hkl)}].flag_word_hex",
        )
        if "flag_word_hex" in raw_entry and raw_entry["flag_word_hex"] is not None
        else _float32_word_hex(float(flag_value))
    )
    source_row_index = (
        validate_strict_int(
            raw_entry["source_row_index"],
            field_name=f"{field_name}[{list(hkl)}].source_row_index",
            min_value=0,
        )
        if "source_row_index" in raw_entry and raw_entry["source_row_index"] is not None
        else None
    )
    return {
        "hkl": [hkl[0], hkl[1], hkl[2]],
        "f_obs": float(f_obs),
        "sigf_obs": float(sigf_obs),
        "flag_value": int(flag_value),
        "inv_d2": float(inv_d2),
        "d_spacing": float(d_spacing),
        "f_word_hex": f_word_hex,
        "sigf_word_hex": sigf_word_hex,
        "flag_word_hex": flag_word_hex,
        "source_row_index": source_row_index,
    }


def _observation_subset_digest(
    hkls_sorted: Sequence[tuple[int, int, int]],
    observations_by_hkl: Mapping[tuple[int, int, int], Mapping[str, Any]],
) -> str:
    rows: list[dict[str, Any]] = []
    for hkl in hkls_sorted:
        obs = observations_by_hkl[hkl]
        rows.append(
            {
                "hkl": [hkl[0], hkl[1], hkl[2]],
                "f_obs": float(obs["f_obs"]),
                "sigf_obs": float(obs["sigf_obs"]),
                "flag_value": int(obs["flag_value"]),
                "inv_d2": float(obs["inv_d2"]),
                "f_word_hex": str(obs["f_word_hex"]),
                "sigf_word_hex": str(obs["sigf_word_hex"]),
                "flag_word_hex": str(obs["flag_word_hex"]),
            }
        )
    return canonical_json_sha256({"observations": rows})


def _audit_s2_ties(
    ordered_hkls: Sequence[tuple[int, int, int]],
    observations_by_hkl: Mapping[tuple[int, int, int], Mapping[str, Any]],
) -> dict[str, Any]:
    by_s2: dict[float, list[list[int]]] = {}
    for hkl in ordered_hkls:
        s2_val = float(observations_by_hkl[hkl]["inv_d2"])
        by_s2.setdefault(s2_val, []).append([hkl[0], hkl[1], hkl[2]])
    tie_groups: list[dict[str, Any]] = []
    tied_reflection_count = 0
    for s2_val in sorted(by_s2.keys()):
        group_hkls = by_s2[s2_val]
        if len(group_hkls) > 1:
            tied_reflection_count += len(group_hkls)
            tie_groups.append(
                {
                    "inv_d2": s2_val,
                    "count": len(group_hkls),
                    "hkls_in_domain_order": group_hkls,
                }
            )
    return {
        "s2_tie_group_count": len(tie_groups),
        "s2_tied_reflection_count": tied_reflection_count,
        "has_s2_ties": len(tie_groups) > 0,
        "tie_handling_policy": (
            "preserve_bound_mtz_source_row_order_with_explicit_tie_audit"
        ),
        "tie_groups": tie_groups,
    }


def extract_mtz_reciprocal_source_observations(
    parent_mtz_bytes: bytes,
    *,
    expected_parent_mtz_sha256: str | None = None,
    input_labels: Sequence[str],
    flag_values: set[int] | frozenset[int] | Sequence[int],
    free_value: int,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Extract and validate per-HKL source observations, IEEE words, and context from raw MTZ bytes.

    Enforces:
    - Exact SHA-256 verification against ``expected_parent_mtz_sha256`` when provided.
    - Full MTZ serialized extent/trailer validation, ``_require_supported_mtz``, T03
      reflection self-admission (:func:`t03_reflection_retention.audit_mtz_retention`),
      crystallographic context extraction, and space-group / reciprocal-ASU / Friedel
      duplicate rejection.
    - Preservation of finite zero (`F == 0.0`) and negative (`F < 0.0`) amplitudes when
      `SIGF` is finite and strictly positive (`SIGF > 0.0`), while isolating non-finite
      `F` or non-positive/non-finite `SIGF` rows in ``excluded_or_padding_hkls``.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="extract_mtz_reciprocal_source_observations",
    )
    actual_parent_sha = sha256_bytes(
        parent_mtz_bytes,
        field_name="parent_mtz_bytes",
    )
    verify_optional_expected_sha256(
        actual_parent_sha,
        expected_parent_mtz_sha256,
        field_name="expected_parent_mtz_sha256",
    )
    f_label, sigf_label, flag_label = _normalize_input_labels(input_labels)
    valid_flag_list, checked_free_value = _normalize_flag_contract(
        flag_values,
        free_value,
    )
    valid_flag_set = set(valid_flag_list)

    _validate_mtz_serialized_extent_and_trailer(
        parent_mtz_bytes,
        role_label="parent",
    )
    _require_supported_mtz(parent_mtz_bytes)

    t03_self_audit = audit_mtz_retention(
        parent_mtz_bytes,
        parent_mtz_bytes,
        input_labels=(f_label, sigf_label, flag_label),
        output_labels=(f_label, sigf_label, flag_label),
        flag_values=valid_flag_set,
        free_value=checked_free_value,
    )
    if t03_self_audit.get("audit_status") != "preserved":
        raise ValueError(
            f"Parent MTZ failed T03 self-admission audit with status "
            f"{t03_self_audit.get('audit_status')!r}."
        )

    header_offset, headers = _mtz_headers(parent_mtz_bytes)
    cryst_ctx = mtz_crystallographic_context(parent_mtz_bytes)
    unit_cell, sg_obj, group_ops, ops, reciprocal_asu, symmetry_summary = (
        _validate_and_resolve_mtz_symmetry(cryst_ctx)
    )

    ncol_rows = [line.split() for line in headers if line.startswith("NCOL ")]
    if len(ncol_rows) != 1:
        raise ValueError("Parent MTZ requires exactly one NCOL header.")
    ncols, nrows = int(ncol_rows[0][1]), int(ncol_rows[0][2])
    col_labels = [line.split()[1] for line in headers if line.startswith("COLUMN ")]
    if (
        len(col_labels) != ncols
        or len(set(col_labels)) != ncols
        or col_labels[:3] != ["H", "K", "L"]
        or nrows <= 0
        or header_offset != 80 + 4 * ncols * nrows
    ):
        raise ValueError("Parent MTZ table dimensions or column identities are inconsistent.")

    f_col_idx = col_labels.index(f_label)
    sigf_col_idx = col_labels.index(sigf_label)
    flag_col_idx = col_labels.index(flag_label)

    triplets_check = _read_mtz_observation_triplets(
        parent_mtz_bytes,
        f_label=f_label,
        sigf_label=sigf_label,
        flag_label=flag_label,
    )

    seen_asu_to_hkl: dict[tuple[int, int, int], tuple[int, int, int]] = {}
    seen_orbit_to_hkl: dict[tuple[int, int, int], tuple[int, int, int]] = {}
    eligible_hkls_in_source_order: list[list[int]] = []
    eligible_hkl_tuples_in_source_order: list[tuple[int, int, int]] = []
    eligible_observations_by_hkl: dict[tuple[int, int, int], dict[str, Any]] = {}
    excluded_or_padding_hkls: list[tuple[int, int, int]] = []
    pre_withholding_work_hkls: list[tuple[int, int, int]] = []
    free_hkls: list[tuple[int, int, int]] = []

    zero_f_count = 0
    negative_f_count = 0
    excluded_nonfinite_f_count = 0
    excluded_nonpositive_or_nonfinite_sigf_count = 0

    for row_idx in range(nrows):
        start = 80 + row_idx * ncols * 4
        row_bytes = parent_mtz_bytes[start : start + ncols * 4]
        hkl_floats = struct.unpack("<fff", row_bytes[:12])
        if any(not math.isfinite(v) or v != int(v) for v in hkl_floats):
            raise ValueError(
                f"Parent MTZ row {row_idx} has non-integral reflection index {hkl_floats!r}."
            )
        hkl_tuple = (int(hkl_floats[0]), int(hkl_floats[1]), int(hkl_floats[2]))
        if hkl_tuple == (0, 0, 0):
            raise ValueError(
                "Parent MTZ reflection table contains forbidden origin reflection (0, 0, 0)."
            )
        if hkl_tuple in eligible_observations_by_hkl or hkl_tuple in excluded_or_padding_hkls:
            raise ValueError(f"Parent MTZ contains duplicate reflection key {hkl_tuple}.")

        h_int, k_int, l_int = hkl_tuple
        asu_raw, _isign = reciprocal_asu.to_asu([h_int, k_int, l_int], group_ops)
        asu_key = (int(asu_raw[0]), int(asu_raw[1]), int(asu_raw[2]))
        orbit_mates: set[tuple[int, int, int]] = set()
        for op in ops:
            mh, mk, ml = op.apply_to_hkl([h_int, k_int, l_int])
            orbit_mates.add((int(mh), int(mk), int(ml)))
            orbit_mates.add((-int(mh), -int(mk), -int(ml)))
        orbit_key = min(orbit_mates)

        prev_hkl = seen_asu_to_hkl.get(asu_key) or seen_orbit_to_hkl.get(orbit_key)
        if prev_hkl is not None:
            if hkl_tuple == (-prev_hkl[0], -prev_hkl[1], -prev_hkl[2]):
                raise ValueError(
                    f"Parent MTZ contains Friedel-equivalent duplicate reflections "
                    f"{prev_hkl} and {hkl_tuple} under space group {sg_obj.xhm()!r}."
                )
            raise ValueError(
                f"Parent MTZ contains symmetry-equivalent duplicate reflections "
                f"{prev_hkl} and {hkl_tuple} (reciprocal ASU {asu_key}) under "
                f"space group {sg_obj.xhm()!r}."
            )
        seen_asu_to_hkl[asu_key] = hkl_tuple
        seen_orbit_to_hkl[orbit_key] = hkl_tuple

        f_word = row_bytes[4 * f_col_idx : 4 * f_col_idx + 4]
        sigf_word = row_bytes[4 * sigf_col_idx : 4 * sigf_col_idx + 4]
        flag_word = row_bytes[4 * flag_col_idx : 4 * flag_col_idx + 4]
        f_val = float(struct.unpack("<f", f_word)[0])
        sigf_val = float(struct.unpack("<f", sigf_word)[0])
        flag_val = float(struct.unpack("<f", flag_word)[0])

        if hkl_tuple not in triplets_check:
            raise ValueError(
                f"Reflection {hkl_tuple} missing from _read_mtz_observation_triplets."
            )

        if not math.isfinite(f_val):
            excluded_nonfinite_f_count += 1
            excluded_or_padding_hkls.append(hkl_tuple)
            continue
        if not math.isfinite(sigf_val) or sigf_val <= 0.0:
            excluded_nonpositive_or_nonfinite_sigf_count += 1
            excluded_or_padding_hkls.append(hkl_tuple)
            continue

        if f_val == 0.0:
            zero_f_count += 1
        elif f_val < 0.0:
            negative_f_count += 1

        if (
            not math.isfinite(flag_val)
            or flag_val != int(flag_val)
            or int(flag_val) not in valid_flag_set
        ):
            raise ValueError(
                f"Usable reflection {hkl_tuple} has invalid free-flag value {flag_val!r}."
            )
        flag_int = int(flag_val)

        inv_d2, d_spacing = _retained_resolution_metrics(
            unit_cell,
            (h_int, k_int, l_int),
        )
        if (
            not math.isfinite(inv_d2)
            or inv_d2 <= 0.0
            or not math.isfinite(d_spacing)
            or d_spacing <= 0.0
        ):
            raise ValueError(
                f"Reflection {hkl_tuple} produced non-positive or non-finite resolution "
                f"metrics: 1/d^2={inv_d2!r}, d={d_spacing!r}."
            )

        obs_record = {
            "hkl": [h_int, k_int, l_int],
            "f_obs": f_val,
            "sigf_obs": sigf_val,
            "flag_value": flag_int,
            "inv_d2": inv_d2,
            "d_spacing": d_spacing,
            "f_word_hex": f_word.hex(),
            "sigf_word_hex": sigf_word.hex(),
            "flag_word_hex": flag_word.hex(),
            "source_row_index": row_idx,
        }
        eligible_hkls_in_source_order.append([h_int, k_int, l_int])
        eligible_hkl_tuples_in_source_order.append(hkl_tuple)
        eligible_observations_by_hkl[hkl_tuple] = obs_record
        if flag_int == checked_free_value:
            free_hkls.append(hkl_tuple)
        else:
            pre_withholding_work_hkls.append(hkl_tuple)

    sorted_eligible_tuples = sorted(eligible_observations_by_hkl.keys())
    sorted_work_tuples = sorted(pre_withholding_work_hkls)
    sorted_free_tuples = sorted(free_hkls)
    sorted_excluded_tuples = sorted(excluded_or_padding_hkls)

    s2_tie_summary = _audit_s2_ties(
        eligible_hkl_tuples_in_source_order,
        eligible_observations_by_hkl,
    )
    input_selectors = {
        "input_labels": [f_label, sigf_label, flag_label],
        "f_label": f_label,
        "sigf_label": sigf_label,
        "flag_label": flag_label,
        "flag_values": valid_flag_list,
        "free_value": checked_free_value,
        "work_flag_values": [v for v in valid_flag_list if v != checked_free_value],
    }

    payload: dict[str, Any] = {
        "schema": RECIPROCAL_SPACE_SOURCE_OBSERVATIONS_SCHEMA,
        "parent_mtz_sha256": actual_parent_sha,
        "parent_mtz_byte_length": len(parent_mtz_bytes),
        "input_selectors": input_selectors,
        "input_selectors_sha256": canonical_json_sha256(input_selectors),
        "crystallographic_context": symmetry_summary,
        "crystallographic_context_sha256": canonical_json_sha256(symmetry_summary),
        "counts": {
            "raw_rows": nrows,
            "eligible_rows": len(eligible_observations_by_hkl),
            "pre_withholding_work_rows": len(pre_withholding_work_hkls),
            "free_rows": len(free_hkls),
            "excluded_or_padding_rows": len(excluded_or_padding_hkls),
            "zero_f_eligible_rows": zero_f_count,
            "negative_f_eligible_rows": negative_f_count,
            "excluded_nonfinite_f": excluded_nonfinite_f_count,
            "excluded_nonpositive_or_nonfinite_sigf": (
                excluded_nonpositive_or_nonfinite_sigf_count
            ),
        },
        "s2_tie_summary": s2_tie_summary,
        "eligible_hkls_in_source_order": eligible_hkls_in_source_order,
        "eligible_hkls_in_source_order_sha256": _hkl_list_digest(
            eligible_hkls_in_source_order
        ),
        "pre_withholding_work_hkls": [
            [h, k, l_idx] for h, k, l_idx in sorted_work_tuples
        ],
        "free_hkls": [[h, k, l_idx] for h, k, l_idx in sorted_free_tuples],
        "excluded_or_padding_hkls": [
            [h, k, l_idx] for h, k, l_idx in sorted_excluded_tuples
        ],
        "observation_digests": {
            "eligible_observations_sha256": _observation_subset_digest(
                sorted_eligible_tuples,
                eligible_observations_by_hkl,
            ),
            "pre_withholding_work_observations_sha256": _observation_subset_digest(
                sorted_work_tuples,
                eligible_observations_by_hkl,
            ),
            "free_observations_sha256": _observation_subset_digest(
                sorted_free_tuples,
                eligible_observations_by_hkl,
            ),
        },
        "eligible_observations": [
            eligible_observations_by_hkl[hkl] for hkl in sorted_eligible_tuples
        ],
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["source_observations_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_reciprocal_channel_partition_and_source_binding(
    *,
    expected_pre_withholding_work_hkls: Sequence[Sequence[int]],
    expected_retained_work_hkls: Sequence[Sequence[int]],
    expected_free_hkls: Sequence[Sequence[int]],
    expected_sleep_hkls: Sequence[Sequence[int]],
    expected_source_observations_by_hkl: Mapping[tuple[int, int, int], Mapping[str, Any]],
    expected_input_selectors: Mapping[str, Any],
    expected_crystallographic_context: Mapping[str, Any],
    expected_parent_mtz_sha256: str,
    channel_submissions: Sequence[Mapping[str, Any]],
    intake_flag_selector_binding: Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify 3 distinct unaveraged channels, exact (work, free, sleep) HKLs, and source observations.

    Enforces:
    - All 3 required reciprocal-space channels (`phenix_model_vs_data_wk1995`,
      `gemmi_wk1995_binwise_work_rescaled_20bins`, `gemmi_sfcalc_scale_to_raw_companion`)
      must be present in canonical order with distinct channel IDs and distinct estimator
      roles; cross-tool averaging is forbidden.
    - Active work partition is `retained_work_hkls` (not pre-withholding `work_hkls`).
      Passing pre-withholding `work_hkls` or any HKL overlapping `sleep_hkls` or `free_hkls`
      fails closed.
    - Each channel's `work_hkls`, `free_hkls`, and `sleep_hkls` are verified independently
      by exact `(H, K, L)` set and sorted-list equality against the expected frozen partitions
      (never by count equality or cross-channel agreement alone).
    - Source `F`, `SIGF`, `flag_value`, `inv_d2`, IEEE-754 words, `input_selectors`,
      `crystallographic_context`, and `parent_mtz_sha256` are verified for every eligible
      `(H, K, L)` in every channel, preserving finite zero and negative `F` when `SIGF > 0`
      and rejecting all-zero partition observed-amplitude denominators (`sum(|F_obs|) == 0`).
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_reciprocal_channel_partition_and_source_binding",
    )
    checked_parent_sha = validate_sha256(
        expected_parent_mtz_sha256,
        field_name="expected_parent_mtz_sha256",
    )
    checked_selectors = _validate_and_normalize_input_selectors_mapping(
        expected_input_selectors,
        field_name="expected_input_selectors",
    )
    valid_flag_set = set(checked_selectors["flag_values"])
    checked_free_value = int(checked_selectors["free_value"])
    work_flag_set = set(checked_selectors["work_flag_values"])

    if not isinstance(expected_crystallographic_context, Mapping) or not expected_crystallographic_context:
        raise ValueError(
            "expected_crystallographic_context must be a non-empty mapping."
        )
    expected_cryst_ctx = copy.deepcopy(dict(expected_crystallographic_context))
    expected_cryst_ctx_sha = canonical_json_sha256(expected_cryst_ctx)
    expected_selectors_sha = canonical_json_sha256(checked_selectors)

    checked_intake_binding = (
        _verify_intake_flag_selector_binding(
            intake_flag_selector_binding,
            expected_input_selectors=checked_selectors,
        )
        if intake_flag_selector_binding is not None
        else None
    )

    canonical_pre_work, pre_work_set = _parse_hkl_set_from_receipt(
        list(expected_pre_withholding_work_hkls),
        field_name="expected_pre_withholding_work_hkls",
    )
    canonical_retained_work, retained_work_set = _parse_hkl_set_from_receipt(
        list(expected_retained_work_hkls),
        field_name="expected_retained_work_hkls",
    )
    canonical_free, free_set = _parse_hkl_set_from_receipt(
        list(expected_free_hkls),
        field_name="expected_free_hkls",
    )
    canonical_sleep, sleep_set = _parse_hkl_set_from_receipt(
        list(expected_sleep_hkls),
        field_name="expected_sleep_hkls",
    )

    if not retained_work_set:
        raise ValueError("expected_retained_work_hkls must be non-empty.")
    if not free_set:
        raise ValueError("expected_free_hkls must be non-empty.")
    if not sleep_set:
        raise ValueError("expected_sleep_hkls must be non-empty.")
    if retained_work_set & sleep_set:
        raise ValueError(
            "expected_retained_work_hkls and expected_sleep_hkls must be disjoint."
        )
    if retained_work_set & free_set:
        raise ValueError(
            "expected_retained_work_hkls and expected_free_hkls must be disjoint."
        )
    if sleep_set & free_set:
        raise ValueError(
            "expected_sleep_hkls and expected_free_hkls must be disjoint."
        )
    if (retained_work_set | sleep_set) != pre_work_set:
        raise ValueError(
            "expected_retained_work_hkls union expected_sleep_hkls must equal "
            "expected_pre_withholding_work_hkls."
        )

    expected_eligible_set = retained_work_set | free_set | sleep_set
    raw_expected_obs = _normalize_hkl_keyed_mapping(
        expected_source_observations_by_hkl,
        field_name="expected_source_observations_by_hkl",
    )
    if set(raw_expected_obs.keys()) != expected_eligible_set:
        missing_obs = sorted(expected_eligible_set - set(raw_expected_obs.keys()))
        extra_obs = sorted(set(raw_expected_obs.keys()) - expected_eligible_set)
        raise ValueError(
            f"expected_source_observations_by_hkl keys must equal the union of "
            f"expected_retained_work_hkls, expected_free_hkls, and expected_sleep_hkls; "
            f"missing={missing_obs[:5]}, extra={extra_obs[:5]}."
        )

    normalized_expected_obs: dict[tuple[int, int, int], dict[str, Any]] = {}
    zero_f_count = 0
    negative_f_count = 0
    for hkl in sorted(expected_eligible_set):
        norm_entry = _normalize_single_observation_entry(
            hkl,
            raw_expected_obs[hkl],
            field_name="expected_source_observations_by_hkl",
            valid_flag_set=valid_flag_set,
        )
        flag_int = norm_entry["flag_value"]
        if hkl in free_set and flag_int != checked_free_value:
            raise ValueError(
                f"Free reflection {list(hkl)} has flag_value={flag_int}, "
                f"expected free_value={checked_free_value}."
            )
        if hkl in pre_work_set and flag_int not in work_flag_set:
            raise ValueError(
                f"Work/sleep reflection {list(hkl)} has flag_value={flag_int}, "
                f"expected one of work_flag_values={sorted(work_flag_set)}."
            )
        if norm_entry["f_obs"] == 0.0:
            zero_f_count += 1
        elif norm_entry["f_obs"] < 0.0:
            negative_f_count += 1
        normalized_expected_obs[hkl] = norm_entry

    for part_name, part_set in (
        ("retained_work", retained_work_set),
        ("free", free_set),
        ("sleep", sleep_set),
    ):
        denom = sum(abs(normalized_expected_obs[hkl]["f_obs"]) for hkl in part_set)
        if not math.isfinite(denom) or denom <= 0.0:
            raise ValueError(
                f"Partition {part_name!r} has zero or non-positive observed-amplitude "
                f"denominator sum(|F_obs|)={denom!r}; all-zero amplitude partitions "
                f"are unevaluable."
            )

    sorted_eligible_hkls = sorted(expected_eligible_set)
    sorted_retained_work_hkls = sorted(retained_work_set)
    sorted_free_hkls = sorted(free_set)
    sorted_sleep_hkls = sorted(sleep_set)

    expected_hkl_digests = {
        "pre_withholding_work_hkls_sha256": _hkl_list_digest(canonical_pre_work),
        "retained_work_hkls_sha256": _hkl_list_digest(canonical_retained_work),
        "free_hkls_sha256": _hkl_list_digest(canonical_free),
        "sleep_hkls_sha256": _hkl_list_digest(canonical_sleep),
    }
    expected_obs_digests = {
        "eligible_observations_sha256": _observation_subset_digest(
            sorted_eligible_hkls,
            normalized_expected_obs,
        ),
        "retained_work_observations_sha256": _observation_subset_digest(
            sorted_retained_work_hkls,
            normalized_expected_obs,
        ),
        "free_observations_sha256": _observation_subset_digest(
            sorted_free_hkls,
            normalized_expected_obs,
        ),
        "sleep_observations_sha256": _observation_subset_digest(
            sorted_sleep_hkls,
            normalized_expected_obs,
        ),
    }

    if isinstance(channel_submissions, (str, bytes, bytearray, Mapping)) or not isinstance(
        channel_submissions, Sequence
    ):
        raise ValueError(
            f"channel_submissions must be a 3-element sequence of channel mappings, "
            f"got {type(channel_submissions).__name__}."
        )
    if len(channel_submissions) != len(RECIPROCAL_SPACE_CHANNEL_IDS):
        raise ValueError(
            f"channel_submissions must contain exactly {len(RECIPROCAL_SPACE_CHANNEL_IDS)} "
            f"unaveraged reciprocal-space channels {list(RECIPROCAL_SPACE_CHANNEL_IDS)}, "
            f"got {len(channel_submissions)}."
        )

    submitted_ids: list[str] = []
    for idx, sub in enumerate(channel_submissions):
        if not isinstance(sub, Mapping):
            raise ValueError(
                f"channel_submissions[{idx}] must be a mapping, got {type(sub).__name__}."
            )
        assert_no_forged_status_claims(sub, context=f"channel_submissions[{idx}]")
        cid = validate_non_empty_str(
            sub.get("channel_id"),
            field_name=f"channel_submissions[{idx}].channel_id",
        )
        submitted_ids.append(cid)

    if len(set(submitted_ids)) != len(submitted_ids):
        raise ValueError(
            f"channel_submissions contains duplicate channel_id(s): {submitted_ids}."
        )
    if tuple(submitted_ids) != RECIPROCAL_SPACE_CHANNEL_IDS:
        raise ValueError(
            f"channel_submissions channel_id sequence must match canonical order "
            f"{list(RECIPROCAL_SPACE_CHANNEL_IDS)}, got {submitted_ids}."
        )

    verified_channels: list[dict[str, Any]] = []
    gemmi_fc_provenance_by_channel: dict[str, dict[str, Any]] = {}

    for idx, sub in enumerate(channel_submissions):
        cid = submitted_ids[idx]
        spec = RECIPROCAL_SPACE_CHANNEL_SPECS[cid]
        ctx_prefix = f"channel_submissions[{cid}]"

        allowed_sub_keys = {
            "channel_id",
            "tool_family",
            "oracle_family",
            "scattering_table",
            "r_probe_angstrom",
            "r_shrink_angstrom",
            "terminal_estimator_role",
            "post_rescale_mode",
            "terminal_fc_is_post_rescaled",
            "nbins",
            "bin_splitting_rule",
            "equal_width_shells_claimed",
            "registry_gradeability_role",
            "estimator_matched_benchmark_status",
            "cross_tool_averaging_claimed",
            "runtime_output_parser_compatibility_status",
            "native_execution_verified",
            "upstream_global_fit_domain_verification_status",
            "upstream_native_execution_proof_status",
            "parent_mtz_sha256",
            "input_selectors",
            "crystallographic_context",
            "work_partition_role",
            "work_hkls",
            "free_hkls",
            "sleep_hkls",
            "hkl_set_digests",
            "source_observations_by_hkl",
            "observation_digests",
            "fc_provenance",
            "artifact_binding",
        }
        extra_sub_keys = sorted(set(sub.keys()) - allowed_sub_keys)
        if extra_sub_keys:
            raise ValueError(
                f"{ctx_prefix} contains unsupported key(s): {extra_sub_keys}."
            )

        if "cross_tool_averaging_claimed" in sub:
            avg_claimed = validate_strict_bool(
                sub["cross_tool_averaging_claimed"],
                field_name=f"{ctx_prefix}.cross_tool_averaging_claimed",
            )
            if avg_claimed is not False:
                raise ValueError(
                    f"{ctx_prefix} cannot claim cross-tool averaging; U06 forbids "
                    f"averaging phenix.model_vs_data and gemmi values."
                )

        for str_key in (
            "tool_family",
            "oracle_family",
            "scattering_table",
            "terminal_estimator_role",
            "post_rescale_mode",
            "registry_gradeability_role",
            "estimator_matched_benchmark_status",
        ):
            val = validate_non_empty_str(
                sub.get(str_key),
                field_name=f"{ctx_prefix}.{str_key}",
            )
            if val != spec[str_key]:
                raise ValueError(
                    f"{ctx_prefix}.{str_key} must be {spec[str_key]!r}, got {val!r}."
                )

        term_rescaled = validate_strict_bool(
            sub.get("terminal_fc_is_post_rescaled"),
            field_name=f"{ctx_prefix}.terminal_fc_is_post_rescaled",
        )
        if term_rescaled != spec["terminal_fc_is_post_rescaled"]:
            raise ValueError(
                f"{ctx_prefix}.terminal_fc_is_post_rescaled must be "
                f"{spec['terminal_fc_is_post_rescaled']!r}, got {term_rescaled!r}."
            )

        eq_width = validate_strict_bool(
            sub.get("equal_width_shells_claimed", False),
            field_name=f"{ctx_prefix}.equal_width_shells_claimed",
        )
        if eq_width is not False:
            raise ValueError(
                f"{ctx_prefix}.equal_width_shells_claimed must be False; U06 uses "
                f"equal-count linear reflection-count bins, never equal-width shells."
            )

        if spec["r_probe_angstrom"] is None:
            if sub.get("r_probe_angstrom") is not None or sub.get("r_shrink_angstrom") is not None:
                raise ValueError(
                    f"{ctx_prefix} must have r_probe_angstrom=None and r_shrink_angstrom=None."
                )
        else:
            r_probe = validate_finite_number(
                sub.get("r_probe_angstrom"),
                field_name=f"{ctx_prefix}.r_probe_angstrom",
                strictly_positive=True,
            )
            r_shrink = validate_finite_number(
                sub.get("r_shrink_angstrom"),
                field_name=f"{ctx_prefix}.r_shrink_angstrom",
                strictly_positive=True,
            )
            if r_probe != GEMMI_BULK_SOLVENT_R_PROBE_ANGSTROM:
                raise ValueError(
                    f"{ctx_prefix}.r_probe_angstrom must be "
                    f"{GEMMI_BULK_SOLVENT_R_PROBE_ANGSTROM}, got {r_probe!r}."
                )
            if r_shrink != GEMMI_BULK_SOLVENT_R_SHRINK_ANGSTROM:
                raise ValueError(
                    f"{ctx_prefix}.r_shrink_angstrom must be "
                    f"{GEMMI_BULK_SOLVENT_R_SHRINK_ANGSTROM}, got {r_shrink!r}."
                )

        if spec["nbins"] is None:
            if sub.get("nbins") is not None or sub.get("bin_splitting_rule") is not None:
                raise ValueError(
                    f"{ctx_prefix} does not use 20-bin post-rescaling and must have "
                    f"nbins=None and bin_splitting_rule=None."
                )
        else:
            nbins_val = validate_strict_int(
                sub.get("nbins"),
                field_name=f"{ctx_prefix}.nbins",
            )
            if nbins_val != GEMMI_POST_RESCALE_NBINS:
                raise ValueError(
                    f"{ctx_prefix}.nbins must be {GEMMI_POST_RESCALE_NBINS}, got {nbins_val}."
                )
            split_rule = validate_non_empty_str(
                sub.get("bin_splitting_rule"),
                field_name=f"{ctx_prefix}.bin_splitting_rule",
            )
            if split_rule != GEMMI_POST_RESCALE_BIN_SPLITTING_RULE:
                raise ValueError(
                    f"{ctx_prefix}.bin_splitting_rule must be "
                    f"{GEMMI_POST_RESCALE_BIN_SPLITTING_RULE!r}, got {split_rule!r}."
                )

        parser_status = validate_non_empty_str(
            sub.get(
                "runtime_output_parser_compatibility_status",
                RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS,
            ),
            field_name=f"{ctx_prefix}.runtime_output_parser_compatibility_status",
        )
        if parser_status != RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS:
            raise ValueError(
                f"{ctx_prefix}.runtime_output_parser_compatibility_status must remain "
                f"{RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS!r}, got {parser_status!r}."
            )
        native_ver = validate_strict_bool(
            sub.get("native_execution_verified", NATIVE_EXECUTION_VERIFIED),
            field_name=f"{ctx_prefix}.native_execution_verified",
        )
        if native_ver is not False:
            raise ValueError(
                f"{ctx_prefix}.native_execution_verified must remain False."
            )
        upstream_fit_status = validate_non_empty_str(
            sub.get(
                "upstream_global_fit_domain_verification_status",
                UPSTREAM_GLOBAL_FIT_DOMAIN_VERIFICATION_STATUS,
            ),
            field_name=f"{ctx_prefix}.upstream_global_fit_domain_verification_status",
        )
        if upstream_fit_status != UPSTREAM_GLOBAL_FIT_DOMAIN_VERIFICATION_STATUS:
            raise ValueError(
                f"{ctx_prefix}.upstream_global_fit_domain_verification_status must remain "
                f"{UPSTREAM_GLOBAL_FIT_DOMAIN_VERIFICATION_STATUS!r}, got {upstream_fit_status!r}."
            )
        upstream_proof_status = validate_non_empty_str(
            sub.get(
                "upstream_native_execution_proof_status",
                UPSTREAM_NATIVE_EXECUTION_PROOF_STATUS,
            ),
            field_name=f"{ctx_prefix}.upstream_native_execution_proof_status",
        )
        if upstream_proof_status != UPSTREAM_NATIVE_EXECUTION_PROOF_STATUS:
            raise ValueError(
                f"{ctx_prefix}.upstream_native_execution_proof_status must remain "
                f"{UPSTREAM_NATIVE_EXECUTION_PROOF_STATUS!r}, got {upstream_proof_status!r}."
            )

        sub_parent_sha = validate_sha256(
            sub.get("parent_mtz_sha256"),
            field_name=f"{ctx_prefix}.parent_mtz_sha256",
        )
        if sub_parent_sha != checked_parent_sha:
            raise ValueError(
                f"{ctx_prefix}.parent_mtz_sha256 ({sub_parent_sha}) does not match "
                f"expected_parent_mtz_sha256 ({checked_parent_sha})."
            )

        sub_selectors = _validate_and_normalize_input_selectors_mapping(
            sub.get("input_selectors"),
            field_name=f"{ctx_prefix}.input_selectors",
        )
        if sub_selectors != checked_selectors:
            raise ValueError(
                f"{ctx_prefix}.input_selectors does not match expected_input_selectors."
            )

        sub_cryst_ctx = sub.get("crystallographic_context")
        if not isinstance(sub_cryst_ctx, Mapping) or dict(sub_cryst_ctx) != expected_cryst_ctx:
            raise ValueError(
                f"{ctx_prefix}.crystallographic_context does not match "
                f"expected_crystallographic_context."
            )

        work_role = validate_non_empty_str(
            sub.get("work_partition_role"),
            field_name=f"{ctx_prefix}.work_partition_role",
        )
        if work_role != ACTIVE_WORK_PARTITION_ROLE:
            raise ValueError(
                f"{ctx_prefix}.work_partition_role must be {ACTIVE_WORK_PARTITION_ROLE!r} "
                f"(post-withholding active work, never pre-withholding "
                f"{PRE_WITHHOLDING_WORK_PARTITION_ROLE!r}), got {work_role!r}."
            )

        sub_work_list, sub_work_set = _parse_hkl_set_from_receipt(
            sub.get("work_hkls"),
            field_name=f"{ctx_prefix}.work_hkls",
        )
        sub_free_list, sub_free_set = _parse_hkl_set_from_receipt(
            sub.get("free_hkls"),
            field_name=f"{ctx_prefix}.free_hkls",
        )
        sub_sleep_list, sub_sleep_set = _parse_hkl_set_from_receipt(
            sub.get("sleep_hkls"),
            field_name=f"{ctx_prefix}.sleep_hkls",
        )

        if sub_work_set & sleep_set or sub_work_set & sub_sleep_set:
            overlap = sorted((sub_work_set & sleep_set) | (sub_work_set & sub_sleep_set))
            raise ValueError(
                f"{ctx_prefix}.work_hkls contaminates active work with R_sleep "
                f"reflections ({len(overlap)} overlapping HKL(s), first {list(overlap[0])}); "
                f"active work must be retained_work_hkls, not pre-withholding work_hkls."
            )
        if sub_work_set & free_set or sub_work_set & sub_free_set:
            overlap = sorted((sub_work_set & free_set) | (sub_work_set & sub_free_set))
            raise ValueError(
                f"{ctx_prefix}.work_hkls overlaps R_free reflections "
                f"({len(overlap)} overlapping HKL(s), first {list(overlap[0])})."
            )
        if sub_free_set & sleep_set or sub_free_set & sub_sleep_set:
            overlap = sorted((sub_free_set & sleep_set) | (sub_free_set & sub_sleep_set))
            raise ValueError(
                f"{ctx_prefix}.free_hkls overlaps R_sleep reflections "
                f"({len(overlap)} overlapping HKL(s), first {list(overlap[0])})."
            )

        if sub_work_set != retained_work_set or sub_work_list != canonical_retained_work:
            missing_w = sorted(retained_work_set - sub_work_set)
            extra_w = sorted(sub_work_set - retained_work_set)
            raise ValueError(
                f"{ctx_prefix}.work_hkls does not match expected_retained_work_hkls "
                f"(submitted_count={len(sub_work_set)}, expected_count={len(retained_work_set)}, "
                f"missing={missing_w[:5]}, extra={extra_w[:5]})."
            )
        if sub_free_set != free_set or sub_free_list != canonical_free:
            missing_f = sorted(free_set - sub_free_set)
            extra_f = sorted(sub_free_set - free_set)
            raise ValueError(
                f"{ctx_prefix}.free_hkls does not match expected_free_hkls "
                f"(submitted_count={len(sub_free_set)}, expected_count={len(free_set)}, "
                f"missing={missing_f[:5]}, extra={extra_f[:5]})."
            )
        if sub_sleep_set != sleep_set or sub_sleep_list != canonical_sleep:
            missing_s = sorted(sleep_set - sub_sleep_set)
            extra_s = sorted(sub_sleep_set - sleep_set)
            raise ValueError(
                f"{ctx_prefix}.sleep_hkls does not match expected_sleep_hkls "
                f"(submitted_count={len(sub_sleep_set)}, expected_count={len(sleep_set)}, "
                f"missing={missing_s[:5]}, extra={extra_s[:5]})."
            )

        if "hkl_set_digests" in sub and sub["hkl_set_digests"] is not None:
            sub_hkl_digests = sub["hkl_set_digests"]
            if not isinstance(sub_hkl_digests, Mapping):
                raise ValueError(f"{ctx_prefix}.hkl_set_digests must be a mapping.")
            for digest_key, exp_digest in expected_hkl_digests.items():
                got_digest = validate_sha256(
                    sub_hkl_digests.get(digest_key),
                    field_name=f"{ctx_prefix}.hkl_set_digests.{digest_key}",
                )
                if got_digest != exp_digest:
                    raise ValueError(
                        f"{ctx_prefix}.hkl_set_digests.{digest_key} mismatch: "
                        f"got {got_digest}, expected {exp_digest}."
                    )

        if "source_observations_by_hkl" not in sub or sub["source_observations_by_hkl"] is None:
            raise ValueError(
                f"{ctx_prefix}.source_observations_by_hkl is required to prove per-HKL "
                f"observation/flag binding beyond bare HKL membership."
            )
        sub_obs_map = _normalize_hkl_keyed_mapping(
            sub["source_observations_by_hkl"],
            field_name=f"{ctx_prefix}.source_observations_by_hkl",
        )
        if set(sub_obs_map.keys()) != expected_eligible_set:
            missing_o = sorted(expected_eligible_set - set(sub_obs_map.keys()))
            extra_o = sorted(set(sub_obs_map.keys()) - expected_eligible_set)
            raise ValueError(
                f"{ctx_prefix}.source_observations_by_hkl keys do not match expected "
                f"eligible HKLs; missing={missing_o[:5]}, extra={extra_o[:5]}."
            )
        for hkl in sorted_eligible_hkls:
            norm_sub_obs = _normalize_single_observation_entry(
                hkl,
                sub_obs_map[hkl],
                field_name=f"{ctx_prefix}.source_observations_by_hkl",
                valid_flag_set=valid_flag_set,
            )
            exp_obs = normalized_expected_obs[hkl]
            for obs_key in (
                "f_obs",
                "sigf_obs",
                "flag_value",
                "inv_d2",
                "f_word_hex",
                "sigf_word_hex",
                "flag_word_hex",
            ):
                if norm_sub_obs[obs_key] != exp_obs[obs_key]:
                    raise ValueError(
                        f"{ctx_prefix}.source_observations_by_hkl[{list(hkl)}].{obs_key} "
                        f"mismatch: got {norm_sub_obs[obs_key]!r}, "
                        f"expected {exp_obs[obs_key]!r}."
                    )

        if "observation_digests" in sub and sub["observation_digests"] is not None:
            sub_obs_digests = sub["observation_digests"]
            if not isinstance(sub_obs_digests, Mapping):
                raise ValueError(f"{ctx_prefix}.observation_digests must be a mapping.")
            for digest_key, exp_digest in expected_obs_digests.items():
                got_digest = validate_sha256(
                    sub_obs_digests.get(digest_key),
                    field_name=f"{ctx_prefix}.observation_digests.{digest_key}",
                )
                if got_digest != exp_digest:
                    raise ValueError(
                        f"{ctx_prefix}.observation_digests.{digest_key} mismatch: "
                        f"got {got_digest}, expected {exp_digest}."
                    )

        fc_prov_record: dict[str, Any] | None = None
        if "fc_provenance" in sub and sub["fc_provenance"] is not None:
            raw_prov = sub["fc_provenance"]
            if not isinstance(raw_prov, Mapping):
                raise ValueError(f"{ctx_prefix}.fc_provenance must be a mapping.")
            allowed_prov_keys = {
                "upstream_raw_fc_sha256",
                "terminal_evaluated_fc_sha256",
                "terminal_fc_is_post_rescaled",
                "post_rescale_modifies_fc",
            }
            extra_prov_keys = sorted(set(raw_prov.keys()) - allowed_prov_keys)
            if extra_prov_keys:
                raise ValueError(
                    f"{ctx_prefix}.fc_provenance contains unsupported key(s): "
                    f"{extra_prov_keys}."
                )
            up_sha = validate_sha256(
                raw_prov.get("upstream_raw_fc_sha256"),
                field_name=f"{ctx_prefix}.fc_provenance.upstream_raw_fc_sha256",
            )
            term_sha = validate_sha256(
                raw_prov.get("terminal_evaluated_fc_sha256"),
                field_name=f"{ctx_prefix}.fc_provenance.terminal_evaluated_fc_sha256",
            )
            prov_rescaled = validate_strict_bool(
                raw_prov.get("terminal_fc_is_post_rescaled"),
                field_name=f"{ctx_prefix}.fc_provenance.terminal_fc_is_post_rescaled",
            )
            if prov_rescaled != spec["terminal_fc_is_post_rescaled"]:
                raise ValueError(
                    f"{ctx_prefix}.fc_provenance.terminal_fc_is_post_rescaled must be "
                    f"{spec['terminal_fc_is_post_rescaled']!r}, got {prov_rescaled!r}."
                )
            digest_differs = term_sha != up_sha
            if (
                "post_rescale_modifies_fc" in raw_prov
                and raw_prov["post_rescale_modifies_fc"] is not None
            ):
                modifies_fc = validate_strict_bool(
                    raw_prov["post_rescale_modifies_fc"],
                    field_name=f"{ctx_prefix}.fc_provenance.post_rescale_modifies_fc",
                )
            else:
                modifies_fc = digest_differs

            if not spec["terminal_fc_is_post_rescaled"]:
                if modifies_fc is not False:
                    raise ValueError(
                        f"{ctx_prefix}.fc_provenance cannot claim "
                        f"post_rescale_modifies_fc=True on a non-post-rescaled channel."
                    )
                if digest_differs:
                    raise ValueError(
                        f"{ctx_prefix}.fc_provenance has terminal_fc_is_post_rescaled=False "
                        f"but terminal_evaluated_fc_sha256 ({term_sha}) differs from "
                        f"upstream_raw_fc_sha256 ({up_sha})."
                    )
            else:
                if modifies_fc != digest_differs:
                    raise ValueError(
                        f"{ctx_prefix}.fc_provenance.post_rescale_modifies_fc "
                        f"({modifies_fc!r}) contradicts stream digest comparison "
                        f"between upstream_raw_fc_sha256 ({up_sha}) and "
                        f"terminal_evaluated_fc_sha256 ({term_sha})."
                    )
            fc_prov_record = {
                "upstream_raw_fc_sha256": up_sha,
                "terminal_evaluated_fc_sha256": term_sha,
                "terminal_fc_is_post_rescaled": prov_rescaled,
                "post_rescale_modifies_fc": modifies_fc,
            }
            if cid in (
                CHANNEL_GEMMI_BINWISE_RESCALED,
                CHANNEL_GEMMI_SFCALC_RAW_COMPANION,
            ):
                gemmi_fc_provenance_by_channel[cid] = fc_prov_record

        artifact_binding_record: dict[str, Any] | None = None
        if "artifact_binding" in sub and sub["artifact_binding"] is not None:
            raw_art = sub["artifact_binding"]
            if not isinstance(raw_art, Mapping):
                raise ValueError(f"{ctx_prefix}.artifact_binding must be a mapping.")
            allowed_art_keys = {
                "raw_source_bytes",
                "raw_source_sha256",
                "declared_producer_command_or_role",
            }
            extra_art_keys = sorted(set(raw_art.keys()) - allowed_art_keys)
            if extra_art_keys:
                raise ValueError(
                    f"{ctx_prefix}.artifact_binding contains unsupported key(s): "
                    f"{extra_art_keys}."
                )
            declared_sha = validate_sha256(
                raw_art.get("raw_source_sha256"),
                field_name=f"{ctx_prefix}.artifact_binding.raw_source_sha256",
            )
            if "raw_source_bytes" in raw_art and raw_art["raw_source_bytes"] is not None:
                actual_art_sha = sha256_bytes(
                    raw_art["raw_source_bytes"],
                    field_name=f"{ctx_prefix}.artifact_binding.raw_source_bytes",
                )
                if actual_art_sha != declared_sha:
                    raise ValueError(
                        f"{ctx_prefix}.artifact_binding.raw_source_sha256 mismatch: "
                        f"declared {declared_sha}, recomputed {actual_art_sha}."
                    )
                raw_bytes_verified = True
            else:
                raw_bytes_verified = False
            producer_role = validate_non_empty_str(
                raw_art.get("declared_producer_command_or_role"),
                field_name=f"{ctx_prefix}.artifact_binding.declared_producer_command_or_role",
            )
            artifact_binding_record = {
                "raw_source_sha256": declared_sha,
                "raw_source_bytes_verified": raw_bytes_verified,
                "declared_producer_command_or_role": producer_role,
                "runtime_output_parser_compatibility_status": (
                    RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS
                ),
                "native_execution_verified": False,
            }

        verified_channels.append(
            {
                "channel_id": cid,
                "tool_family": spec["tool_family"],
                "oracle_family": spec["oracle_family"],
                "scattering_table": spec["scattering_table"],
                "r_probe_angstrom": spec["r_probe_angstrom"],
                "r_shrink_angstrom": spec["r_shrink_angstrom"],
                "terminal_estimator_role": spec["terminal_estimator_role"],
                "post_rescale_mode": spec["post_rescale_mode"],
                "terminal_fc_is_post_rescaled": spec["terminal_fc_is_post_rescaled"],
                "nbins": spec["nbins"],
                "bin_splitting_rule": spec["bin_splitting_rule"],
                "equal_width_shells_claimed": False,
                "registry_gradeability_role": spec["registry_gradeability_role"],
                "estimator_matched_benchmark_status": spec[
                    "estimator_matched_benchmark_status"
                ],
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
                "parent_mtz_sha256": checked_parent_sha,
                "input_selectors_sha256": expected_selectors_sha,
                "crystallographic_context_sha256": expected_cryst_ctx_sha,
                "work_partition_role": ACTIVE_WORK_PARTITION_ROLE,
                "counts": {
                    "retained_work_rows": len(canonical_retained_work),
                    "free_rows": len(canonical_free),
                    "sleep_rows": len(canonical_sleep),
                    "pre_withholding_work_rows": len(canonical_pre_work),
                },
                "hkl_set_digests": copy.deepcopy(expected_hkl_digests),
                "observation_digests": copy.deepcopy(expected_obs_digests),
                "fc_provenance_status": (
                    "verified_declared_digests"
                    if fc_prov_record is not None
                    else "unassessed"
                ),
                "fc_provenance": fc_prov_record,
                "artifact_binding": artifact_binding_record,
            }
        )

    if (
        CHANNEL_GEMMI_BINWISE_RESCALED in gemmi_fc_provenance_by_channel
        and CHANNEL_GEMMI_SFCALC_RAW_COMPANION in gemmi_fc_provenance_by_channel
    ):
        bin_prov = gemmi_fc_provenance_by_channel[CHANNEL_GEMMI_BINWISE_RESCALED]
        raw_prov = gemmi_fc_provenance_by_channel[CHANNEL_GEMMI_SFCALC_RAW_COMPANION]
        if (
            raw_prov["upstream_raw_fc_sha256"]
            != bin_prov["upstream_raw_fc_sha256"]
        ):
            raise ValueError(
                f"Gemmi channels must share a common upstream_raw_fc_sha256; "
                f"{CHANNEL_GEMMI_BINWISE_RESCALED} has "
                f"{bin_prov['upstream_raw_fc_sha256']} while "
                f"{CHANNEL_GEMMI_SFCALC_RAW_COMPANION} has "
                f"{raw_prov['upstream_raw_fc_sha256']}."
            )
        if (
            raw_prov["terminal_evaluated_fc_sha256"]
            != bin_prov["upstream_raw_fc_sha256"]
        ):
            raise ValueError(
                f"{CHANNEL_GEMMI_SFCALC_RAW_COMPANION} terminal_evaluated_fc_sha256 "
                f"({raw_prov['terminal_evaluated_fc_sha256']}) must equal the common "
                f"upstream_raw_fc_sha256 ({bin_prov['upstream_raw_fc_sha256']})."
            )
        if (
            bin_prov["post_rescale_modifies_fc"]
            and raw_prov["terminal_evaluated_fc_sha256"]
            == bin_prov["terminal_evaluated_fc_sha256"]
        ):
            raise ValueError(
                "gemmi_sfcalc_scale_to_raw_companion cannot relabel the 20-bin "
                "post-rescaled FC stream as the raw direct-sum companion."
            )
        gemmi_cross_channel_fc_provenance_status = (
            "verified_shared_upstream_raw_fc"
        )
    elif CHANNEL_GEMMI_BINWISE_RESCALED in gemmi_fc_provenance_by_channel:
        gemmi_cross_channel_fc_provenance_status = (
            "partial_post_rescaled_only_cross_channel_unassessed"
        )
    elif CHANNEL_GEMMI_SFCALC_RAW_COMPANION in gemmi_fc_provenance_by_channel:
        gemmi_cross_channel_fc_provenance_status = (
            "partial_raw_companion_only_cross_channel_unassessed"
        )
    else:
        gemmi_cross_channel_fc_provenance_status = "unassessed"

    payload: dict[str, Any] = {
        "schema": RECIPROCAL_SPACE_CHANNEL_PARTITION_RECEIPT_SCHEMA,
        "parent_mtz_sha256": checked_parent_sha,
        "input_selectors": checked_selectors,
        "input_selectors_sha256": expected_selectors_sha,
        "intake_flag_selector_binding": checked_intake_binding,
        "crystallographic_context_sha256": expected_cryst_ctx_sha,
        "cross_tool_averaging_forbidden": True,
        "trial_r_values_computed": False,
        "runtime_output_parser_compatibility_status": (
            RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS
        ),
        "native_execution_verified": False,
        "gemmi_cross_channel_fc_provenance_status": (
            gemmi_cross_channel_fc_provenance_status
        ),
        "counts": {
            "eligible_rows": len(expected_eligible_set),
            "pre_withholding_work_rows": len(canonical_pre_work),
            "retained_work_rows": len(canonical_retained_work),
            "free_rows": len(canonical_free),
            "sleep_rows": len(canonical_sleep),
            "zero_f_eligible_rows": zero_f_count,
            "negative_f_eligible_rows": negative_f_count,
        },
        "hkl_set_digests": expected_hkl_digests,
        "observation_digests": expected_obs_digests,
        "channels": verified_channels,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["channel_partition_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_gemmi_work_fitted_binwise_post_rescaling(
    *,
    bin_domain_hkls_in_order: Sequence[Sequence[int]],
    retained_work_hkls: Sequence[Sequence[int]],
    free_hkls: Sequence[Sequence[int]],
    sleep_hkls: Sequence[Sequence[int]],
    fit_hkls: Sequence[Sequence[int]],
    global_fallback_fit_hkls: Sequence[Sequence[int]] | None = None,
    observations_by_hkl: Mapping[tuple[int, int, int], Mapping[str, Any]],
    raw_fc_by_hkl: Mapping[tuple[int, int, int], float],
    companion_direct_sum_fc_by_hkl: Mapping[tuple[int, int, int], float] | None = None,
    claimed_post_rescaled_fc_by_hkl: Mapping[tuple[int, int, int], float] | None = None,
    nbins: int = GEMMI_POST_RESCALE_NBINS,
    bin_domain_scope: str = "eligible_retained_work_free_sleep_in_parent_mtz_order",
    bin_domain_policy_status: str = BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE,
    approved_study_freeze: bool = False,
    expected_bin_domain_hkls_in_order: Sequence[Sequence[int]] | None = None,
    expected_bin_domain_hkls_in_order_sha256: str | None = None,
    require_unique_s2_or_bound_source_order: bool = True,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify deterministic 20-bin equal-count work-only post-rescaling and companion separation.

    Enforces:
    - ``nbins == 20`` equal-count linear reflection-count bins via
      ``np.array_split(np.argsort(s2), 20)`` (`scripts/gemmi_rfactor.py:124-160`),
      never equal-width resolution shells.
    - ``fit_hkls`` and ``global_fallback_fit_hkls`` must equal active ``retained_work_hkls``
      exclusively; any ``free_hkls`` (`R_free`) or ``sleep_hkls`` (`R_sleep`) contamination
      or empty fit selection fails closed.
    - ``bin_domain_hkls_in_order`` must cover the exact eligible reflection set
      ``retained_work_hkls | free_hkls | sleep_hkls`` without duplicates, match
      ``expected_bin_domain_hkls_in_order`` when bound, and reject unbound ``s2 = 1/d^2``
      tie ordering ambiguity when ``require_unique_s2_or_bound_source_order`` is True.
    - Complete, finite ``observations_by_hkl`` (preserving finite ``F <= 0`` when
      ``SIGF > 0``) and complete, finite non-negative ``raw_fc_by_hkl`` without silent
      HKL intersection or row dropping; finite signed ``claimed_post_rescaled_fc_by_hkl``
      values are permitted when negative ``F_obs`` produces a negative least-squares scale.
    - Held-out invariance proof: perturbing ``f_obs`` on ``free_hkls`` and ``sleep_hkls``
      leaves the global work scale, all 20 bin scale factors, and all post-rescaled ``FC``
      values bitwise invariant.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_gemmi_work_fitted_binwise_post_rescaling",
    )
    checked_nbins = validate_strict_int(nbins, field_name="nbins")
    if checked_nbins != GEMMI_POST_RESCALE_NBINS:
        raise ValueError(
            f"nbins must be fixed at {GEMMI_POST_RESCALE_NBINS} for U06 equal-count "
            f"linear-bin post-rescaling, got {checked_nbins}."
        )
    checked_scope = validate_non_empty_str(
        bin_domain_scope,
        field_name="bin_domain_scope",
    )
    if checked_scope not in SUPPORTED_BIN_DOMAIN_SCOPES:
        raise ValueError(
            f"bin_domain_scope must be one of {SUPPORTED_BIN_DOMAIN_SCOPES}, "
            f"got {checked_scope!r}."
        )
    checked_policy_status = validate_non_empty_str(
        bin_domain_policy_status,
        field_name="bin_domain_policy_status",
    )
    if checked_policy_status != BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE:
        raise ValueError(
            f"bin_domain_policy_status must be "
            f"{BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE!r} when evaluating a "
            f"concrete 20-bin post-rescaling layout (U06 does not select a study-wide "
            f"R_sleep bin-domain/order policy), got {checked_policy_status!r}."
        )
    checked_approved_freeze = validate_strict_bool(
        approved_study_freeze,
        field_name="approved_study_freeze",
    )
    if checked_approved_freeze is not False:
        raise ValueError(
            "approved_study_freeze must be False; no caller-supplied flag can "
            "promote an R_sleep bin-domain declaration to an approved study freeze."
        )
    checked_require_bound = validate_strict_bool(
        require_unique_s2_or_bound_source_order,
        field_name="require_unique_s2_or_bound_source_order",
    )

    canonical_retained_work, retained_work_set = _parse_hkl_set_from_receipt(
        list(retained_work_hkls),
        field_name="retained_work_hkls",
    )
    canonical_free, free_set = _parse_hkl_set_from_receipt(
        list(free_hkls),
        field_name="free_hkls",
    )
    canonical_sleep, sleep_set = _parse_hkl_set_from_receipt(
        list(sleep_hkls),
        field_name="sleep_hkls",
    )
    if not retained_work_set or not free_set or not sleep_set:
        raise ValueError(
            "retained_work_hkls, free_hkls, and sleep_hkls must all be non-empty."
        )
    if (
        (retained_work_set & free_set)
        or (retained_work_set & sleep_set)
        or (free_set & sleep_set)
    ):
        raise ValueError(
            "retained_work_hkls, free_hkls, and sleep_hkls must be pairwise disjoint."
        )

    _, _, fit_set = _parse_ordered_unique_hkl_sequence(
        fit_hkls,
        field_name="fit_hkls",
    )
    if fit_set & free_set:
        overlap_f = sorted(fit_set & free_set)
        raise ValueError(
            f"fit_hkls contains forbidden R_free contamination "
            f"({len(overlap_f)} reflection(s), first {list(overlap_f[0])})."
        )
    if fit_set & sleep_set:
        overlap_s = sorted(fit_set & sleep_set)
        raise ValueError(
            f"fit_hkls contains forbidden R_sleep contamination "
            f"({len(overlap_s)} reflection(s), first {list(overlap_s[0])}); "
            f"20-bin post-rescaling must be fit strictly on active retained_work_hkls."
        )
    if fit_set != retained_work_set:
        missing_fit = sorted(retained_work_set - fit_set)
        extra_fit = sorted(fit_set - retained_work_set)
        raise ValueError(
            f"fit_hkls must equal retained_work_hkls exactly; "
            f"missing={missing_fit[:5]}, extra={extra_fit[:5]}."
        )

    if global_fallback_fit_hkls is not None:
        _, _, fallback_set = _parse_ordered_unique_hkl_sequence(
            global_fallback_fit_hkls,
            field_name="global_fallback_fit_hkls",
        )
        if fallback_set & free_set:
            overlap_ff = sorted(fallback_set & free_set)
            raise ValueError(
                f"global_fallback_fit_hkls contains forbidden R_free contamination "
                f"({len(overlap_ff)} reflection(s), first {list(overlap_ff[0])})."
            )
        if fallback_set & sleep_set:
            overlap_fs = sorted(fallback_set & sleep_set)
            raise ValueError(
                f"global_fallback_fit_hkls contains forbidden R_sleep contamination "
                f"({len(overlap_fs)} reflection(s), first {list(overlap_fs[0])})."
            )
        if fallback_set != retained_work_set:
            raise ValueError(
                "global_fallback_fit_hkls must equal retained_work_hkls exactly."
            )

    eligible_set = retained_work_set | free_set | sleep_set
    bin_domain_canonical, bin_domain_tuples, bin_domain_set = (
        _parse_ordered_unique_hkl_sequence(
            bin_domain_hkls_in_order,
            field_name="bin_domain_hkls_in_order",
        )
    )
    if bin_domain_set != eligible_set:
        missing_b = sorted(eligible_set - bin_domain_set)
        extra_b = sorted(bin_domain_set - eligible_set)
        raise ValueError(
            f"bin_domain_hkls_in_order must contain the exact union of "
            f"retained_work_hkls, free_hkls, and sleep_hkls; "
            f"missing={missing_b[:5]}, extra={extra_b[:5]}."
        )

    bin_domain_order_sha256 = _hkl_list_digest(bin_domain_canonical)
    if expected_bin_domain_hkls_in_order is not None:
        exp_bin_canonical, _, _ = _parse_ordered_unique_hkl_sequence(
            expected_bin_domain_hkls_in_order,
            field_name="expected_bin_domain_hkls_in_order",
        )
        if bin_domain_canonical != exp_bin_canonical:
            raise ValueError(
                "bin_domain_hkls_in_order does not match "
                "expected_bin_domain_hkls_in_order in exact sequence order."
            )
    if expected_bin_domain_hkls_in_order_sha256 is not None:
        checked_exp_order_sha = validate_sha256(
            expected_bin_domain_hkls_in_order_sha256,
            field_name="expected_bin_domain_hkls_in_order_sha256",
        )
        if bin_domain_order_sha256 != checked_exp_order_sha:
            raise ValueError(
                f"bin_domain_hkls_in_order_sha256 ({bin_domain_order_sha256}) "
                f"does not match expected_bin_domain_hkls_in_order_sha256 "
                f"({checked_exp_order_sha})."
            )

    norm_obs_map = _normalize_hkl_keyed_mapping(
        observations_by_hkl,
        field_name="observations_by_hkl",
    )
    if set(norm_obs_map.keys()) != eligible_set:
        missing_o = sorted(eligible_set - set(norm_obs_map.keys()))
        extra_o = sorted(set(norm_obs_map.keys()) - eligible_set)
        raise ValueError(
            f"observations_by_hkl keys must match eligible HKLs exactly; "
            f"missing={missing_o[:5]}, extra={extra_o[:5]}."
        )

    norm_fc_map = _normalize_hkl_keyed_mapping(
        raw_fc_by_hkl,
        field_name="raw_fc_by_hkl",
    )
    if set(norm_fc_map.keys()) != eligible_set:
        missing_c = sorted(eligible_set - set(norm_fc_map.keys()))
        extra_c = sorted(set(norm_fc_map.keys()) - eligible_set)
        raise ValueError(
            f"raw_fc_by_hkl keys must match eligible HKLs exactly without silent "
            f"HKL intersection or missing rows; missing={missing_c[:5]}, extra={extra_c[:5]}."
        )

    checked_obs_by_hkl: dict[tuple[int, int, int], dict[str, Any]] = {}
    checked_fc_by_hkl: dict[tuple[int, int, int], float] = {}
    for hkl in bin_domain_tuples:
        obs_item = norm_obs_map[hkl]
        if not isinstance(obs_item, Mapping):
            raise ValueError(
                f"observations_by_hkl[{list(hkl)}] must be a mapping."
            )
        f_obs = validate_finite_number(
            obs_item.get("f_obs"),
            field_name=f"observations_by_hkl[{list(hkl)}].f_obs",
        )
        sigf_obs = validate_finite_number(
            obs_item.get("sigf_obs"),
            field_name=f"observations_by_hkl[{list(hkl)}].sigf_obs",
            strictly_positive=True,
        )
        inv_d2 = validate_finite_number(
            obs_item.get("inv_d2"),
            field_name=f"observations_by_hkl[{list(hkl)}].inv_d2",
            strictly_positive=True,
        )
        checked_obs_by_hkl[hkl] = {
            "f_obs": float(f_obs),
            "sigf_obs": float(sigf_obs),
            "inv_d2": float(inv_d2),
        }
        fc_val = validate_finite_number(
            norm_fc_map[hkl],
            field_name=f"raw_fc_by_hkl[{list(hkl)}]",
            min_value=0.0,
        )
        checked_fc_by_hkl[hkl] = float(fc_val)

    for part_name, part_set in (
        ("retained_work", retained_work_set),
        ("free", free_set),
        ("sleep", sleep_set),
    ):
        denom = sum(abs(checked_obs_by_hkl[hkl]["f_obs"]) for hkl in part_set)
        if not math.isfinite(denom) or denom <= 0.0:
            raise ValueError(
                f"Partition {part_name!r} has zero or non-positive observed-amplitude "
                f"denominator sum(|F_obs|)={denom!r}; all-zero amplitude partitions "
                f"are unevaluable."
            )

    s2_tie_summary = _audit_s2_ties(bin_domain_tuples, checked_obs_by_hkl)
    if (
        s2_tie_summary["has_s2_ties"]
        and expected_bin_domain_hkls_in_order is None
        and checked_require_bound
    ):
        raise ValueError(
            "bin_domain_hkls_in_order contains tied s2 = 1/d^2 values, so "
            "np.argsort(s2) bin membership depends on input row order; provide "
            "expected_bin_domain_hkls_in_order bound to the source MTZ row order."
        )

    fobs_arr = np.asarray(
        [checked_obs_by_hkl[hkl]["f_obs"] for hkl in bin_domain_tuples],
        dtype=np.float64,
    )
    fcalc_arr = np.asarray(
        [checked_fc_by_hkl[hkl] for hkl in bin_domain_tuples],
        dtype=np.float64,
    )
    s2_arr = np.asarray(
        [checked_obs_by_hkl[hkl]["inv_d2"] for hkl in bin_domain_tuples],
        dtype=np.float64,
    )
    work_mask = np.asarray(
        [hkl in retained_work_set for hkl in bin_domain_tuples],
        dtype=bool,
    )

    fcalc_rescaled_arr = binwise_scale(
        fobs_arr,
        fcalc_arr,
        s2_arr,
        nbins=checked_nbins,
        fit_mask=work_mask,
    )

    global_work_scale = float(
        (fobs_arr[work_mask] * fcalc_arr[work_mask]).sum()
        / max(
            float((fcalc_arr[work_mask] ** 2).sum()),
            GEMMI_POST_RESCALE_EPS_DENOM_FLOOR,
        )
    )
    order = np.argsort(s2_arr)
    expected_scale_vec = np.ones_like(fcalc_arr)
    bins_receipt: list[dict[str, Any]] = []
    empty_work_bin_ids: list[int] = []

    for bin_idx, ix in enumerate(np.array_split(order, checked_nbins)):
        bin_id = bin_idx + 1
        ix_list = [int(i) for i in ix]
        bin_hkls = [bin_domain_canonical[i] for i in ix_list]
        fit_ix = [i for i in ix_list if bool(work_mask[i])]
        fit_work_hkls = [bin_domain_canonical[i] for i in fit_ix]
        free_count = sum(1 for i in ix_list if bin_domain_tuples[i] in free_set)
        sleep_count = sum(1 for i in ix_list if bin_domain_tuples[i] in sleep_set)

        if len(ix_list) == 0:
            used_fallback = False
            bin_scale = 1.0
        elif len(fit_ix) == 0:
            used_fallback = True
            bin_scale = global_work_scale
            expected_scale_vec[ix] = global_work_scale
            empty_work_bin_ids.append(bin_id)
        else:
            used_fallback = False
            fit_ix_arr = np.asarray(fit_ix, dtype=np.int64)
            bin_scale = float(
                (fobs_arr[fit_ix_arr] * fcalc_arr[fit_ix_arr]).sum()
                / max(
                    float((fcalc_arr[fit_ix_arr] ** 2).sum()),
                    GEMMI_POST_RESCALE_EPS_DENOM_FLOOR,
                )
            )
            expected_scale_vec[ix] = bin_scale

        bins_receipt.append(
            {
                "bin_id": bin_id,
                "total_count": len(ix_list),
                "fit_work_count": len(fit_ix),
                "free_count": free_count,
                "sleep_count": sleep_count,
                "used_global_fallback": used_fallback,
                "scale_factor": float(bin_scale),
                "inv_d2_min": (
                    float(s2_arr[ix_list[0]]) if ix_list else None
                ),
                "inv_d2_max": (
                    float(s2_arr[ix_list[-1]]) if ix_list else None
                ),
                "bin_hkls": bin_hkls,
                "fit_work_hkls": fit_work_hkls,
            }
        )

    expected_rescaled_arr = fcalc_arr * expected_scale_vec
    if not np.allclose(fcalc_rescaled_arr, expected_rescaled_arr, rtol=0.0, atol=1e-15):
        raise ValueError(
            "Internal binwise_scale cross-check disagreed with gemmi_rfactor.binwise_scale."
        )

    perturbed_fobs_arr = fobs_arr.copy()
    perturbed_fobs_arr[~work_mask] = perturbed_fobs_arr[~work_mask] * 3.5 + 17.25
    perturbed_rescaled_arr = binwise_scale(
        perturbed_fobs_arr,
        fcalc_arr,
        s2_arr,
        nbins=checked_nbins,
        fit_mask=work_mask,
    )
    if not np.array_equal(fcalc_rescaled_arr, perturbed_rescaled_arr):
        raise ValueError(
            "Held-out invariance check failed: free_hkls or sleep_hkls F_obs affected "
            "20-bin work-only post-rescaling."
        )

    sorted_eligible_tuples = sorted(eligible_set)
    rescaled_by_hkl: dict[tuple[int, int, int], float] = {
        bin_domain_tuples[i]: float(fcalc_rescaled_arr[i])
        for i in range(len(bin_domain_tuples))
    }

    raw_fc_series = [
        {"hkl": [h, k, l_idx], "fc": checked_fc_by_hkl[(h, k, l_idx)]}
        for h, k, l_idx in sorted_eligible_tuples
    ]
    post_rescaled_fc_series = [
        {"hkl": [h, k, l_idx], "fc": rescaled_by_hkl[(h, k, l_idx)]}
        for h, k, l_idx in sorted_eligible_tuples
    ]
    raw_fc_sha = canonical_json_sha256({"fc_series": raw_fc_series})
    post_rescaled_fc_sha = canonical_json_sha256(
        {"fc_series": post_rescaled_fc_series}
    )
    recomputed_post_rescale_modifies_fc = post_rescaled_fc_sha != raw_fc_sha

    companion_direct_sum_fc_series: list[dict[str, Any]] | None = None
    companion_direct_sum_fc_sha: str | None = None
    if companion_direct_sum_fc_by_hkl is not None:
        comp_map = _normalize_hkl_keyed_mapping(
            companion_direct_sum_fc_by_hkl,
            field_name="companion_direct_sum_fc_by_hkl",
        )
        if set(comp_map.keys()) != eligible_set:
            raise ValueError(
                "companion_direct_sum_fc_by_hkl keys must match eligible HKLs exactly."
            )
        companion_fc_by_hkl: dict[tuple[int, int, int], float] = {}
        for hkl in sorted_eligible_tuples:
            comp_val = validate_finite_number(
                comp_map[hkl],
                field_name=f"companion_direct_sum_fc_by_hkl[{list(hkl)}]",
                min_value=0.0,
            )
            if comp_val != checked_fc_by_hkl[hkl]:
                raise ValueError(
                    f"companion_direct_sum_fc_by_hkl[{list(hkl)}] ({comp_val!r}) "
                    f"differs from raw_fc_by_hkl ({checked_fc_by_hkl[hkl]!r}); "
                    f"the raw gemmi sfcalc --scale-to companion must use un-rescaled "
                    f"raw FC values and never relabel 20-bin post-rescaled FC values."
                )
            companion_fc_by_hkl[hkl] = float(comp_val)
        companion_direct_sum_fc_series = [
            {"hkl": [h, k, l_idx], "fc": companion_fc_by_hkl[(h, k, l_idx)]}
            for h, k, l_idx in sorted_eligible_tuples
        ]
        companion_direct_sum_fc_sha = canonical_json_sha256(
            {"fc_series": companion_direct_sum_fc_series}
        )
        if companion_direct_sum_fc_sha != raw_fc_sha:
            raise ValueError(
                f"companion_direct_sum_fc_by_hkl canonical stream digest "
                f"({companion_direct_sum_fc_sha}) differs from raw_fc_by_hkl "
                f"canonical stream digest ({raw_fc_sha}); exact companion stream "
                f"identity is required (including signed-zero representation)."
            )
        supplied_companion_direct_sum_fc_present = True
        companion_direct_sum_fc_source = (
            "supplied_companion_direct_sum_fc_verified_exact_digest"
        )
    else:
        supplied_companion_direct_sum_fc_present = False
        companion_direct_sum_fc_source = "unassessed"

    claimed_post_rescaled_fc_series: list[dict[str, Any]] | None = None
    claimed_post_rescaled_fc_sha: str | None = None
    claimed_exact_match_with_recomputed: bool | None = None
    if claimed_post_rescaled_fc_by_hkl is not None:
        claimed_map = _normalize_hkl_keyed_mapping(
            claimed_post_rescaled_fc_by_hkl,
            field_name="claimed_post_rescaled_fc_by_hkl",
        )
        if set(claimed_map.keys()) != eligible_set:
            raise ValueError(
                "claimed_post_rescaled_fc_by_hkl keys must match eligible HKLs exactly."
            )
        claimed_rescaled_by_hkl: dict[tuple[int, int, int], float] = {}
        for hkl in sorted_eligible_tuples:
            claimed_val = validate_finite_number(
                claimed_map[hkl],
                field_name=f"claimed_post_rescaled_fc_by_hkl[{list(hkl)}]",
            )
            if not math.isclose(
                claimed_val,
                rescaled_by_hkl[hkl],
                rel_tol=1e-12,
                abs_tol=1e-12,
            ):
                raise ValueError(
                    f"claimed_post_rescaled_fc_by_hkl[{list(hkl)}] ({claimed_val!r}) "
                    f"does not match deterministic 20-bin work-only post-rescaled FC "
                    f"({rescaled_by_hkl[hkl]!r})."
                )
            claimed_rescaled_by_hkl[hkl] = float(claimed_val)
        claimed_post_rescaled_fc_series = [
            {"hkl": [h, k, l_idx], "fc": claimed_rescaled_by_hkl[(h, k, l_idx)]}
            for h, k, l_idx in sorted_eligible_tuples
        ]
        claimed_post_rescaled_fc_sha = canonical_json_sha256(
            {"fc_series": claimed_post_rescaled_fc_series}
        )
        claimed_exact_match_with_recomputed = (
            claimed_post_rescaled_fc_sha == post_rescaled_fc_sha
        )
        supplied_claimed_post_rescaled_fc_present = True
        terminal_evaluated_fc_source = (
            "supplied_claimed_post_rescaled_fc_verified_within_tolerance"
        )
        terminal_evaluated_fc_sha256 = claimed_post_rescaled_fc_sha
        post_rescale_modifies_fc = claimed_post_rescaled_fc_sha != raw_fc_sha
    else:
        supplied_claimed_post_rescaled_fc_present = False
        terminal_evaluated_fc_source = (
            "recomputed_from_raw_fc_only_no_supplied_terminal_claim"
        )
        terminal_evaluated_fc_sha256 = post_rescaled_fc_sha
        post_rescale_modifies_fc = recomputed_post_rescale_modifies_fc

    payload: dict[str, Any] = {
        "schema": GEMMI_WORK_FITTED_BINWISE_POST_RESCALE_RECEIPT_SCHEMA,
        "nbins": checked_nbins,
        "bin_splitting_rule": GEMMI_POST_RESCALE_BIN_SPLITTING_RULE,
        "equal_width_shells_claimed": False,
        "bin_domain_scope": checked_scope,
        "bin_domain_policy_status": checked_policy_status,
        "approved_study_freeze": False,
        "bin_domain_hkls_in_order": bin_domain_canonical,
        "bin_domain_hkls_in_order_sha256": bin_domain_order_sha256,
        "fit_domain_role": GEMMI_POST_RESCALE_FIT_DOMAIN_ROLE,
        "empty_bin_fallback_role": GEMMI_POST_RESCALE_EMPTY_BIN_FALLBACK_ROLE,
        "fit_hkls_sha256": _hkl_list_digest(canonical_retained_work),
        "free_hkls_sha256": _hkl_list_digest(canonical_free),
        "sleep_hkls_sha256": _hkl_list_digest(canonical_sleep),
        "s2_tie_summary": s2_tie_summary,
        "global_work_scale": global_work_scale,
        "empty_work_bin_ids": empty_work_bin_ids,
        "held_out_fobs_invariance_verified": True,
        "supplied_companion_direct_sum_fc_present": (
            supplied_companion_direct_sum_fc_present
        ),
        "companion_direct_sum_fc_source": companion_direct_sum_fc_source,
        "companion_direct_sum_fc_sha256": companion_direct_sum_fc_sha,
        "supplied_claimed_post_rescaled_fc_present": (
            supplied_claimed_post_rescaled_fc_present
        ),
        "terminal_evaluated_fc_source": terminal_evaluated_fc_source,
        "claimed_post_rescaled_fc_sha256": claimed_post_rescaled_fc_sha,
        "claimed_post_rescaled_fc_exact_match_with_recomputed": (
            claimed_exact_match_with_recomputed
        ),
        "terminal_evaluated_fc_sha256": terminal_evaluated_fc_sha256,
        "recomputed_post_rescale_modifies_fc": recomputed_post_rescale_modifies_fc,
        "post_rescale_modifies_fc": post_rescale_modifies_fc,
        "upstream_raw_fc_sha256": raw_fc_sha,
        "post_rescaled_fc_sha256": post_rescaled_fc_sha,
        "upstream_global_fit_domain_verification_status": (
            UPSTREAM_GLOBAL_FIT_DOMAIN_VERIFICATION_STATUS
        ),
        "upstream_native_execution_proof_status": (
            UPSTREAM_NATIVE_EXECUTION_PROOF_STATUS
        ),
        "trial_r_values_computed": False,
        "bins": bins_receipt,
        "post_rescaled_fc_by_hkl": post_rescaled_fc_series,
        "claimed_post_rescaled_fc_by_hkl": claimed_post_rescaled_fc_series,
        "companion_direct_sum_fc_by_hkl": companion_direct_sum_fc_series,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["post_rescale_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def _build_default_channel_submissions_from_source(
    *,
    verified_plan: Mapping[str, Any],
    source_obs_receipt: Mapping[str, Any],
    channel_artifact_bindings: Mapping[str, Mapping[str, Any]] | None,
) -> list[dict[str, Any]]:
    if channel_artifact_bindings is not None:
        if not isinstance(channel_artifact_bindings, Mapping):
            raise ValueError("channel_artifact_bindings must be a mapping keyed by channel_id.")
        unknown_cids = sorted(
            set(channel_artifact_bindings.keys()) - set(RECIPROCAL_SPACE_CHANNEL_IDS)
        )
        if unknown_cids:
            raise ValueError(
                f"channel_artifact_bindings contains unknown channel_id(s): {unknown_cids}."
            )

    obs_by_hkl: dict[tuple[int, int, int], dict[str, Any]] = {}
    for entry in source_obs_receipt["eligible_observations"]:
        hkl_t = (int(entry["hkl"][0]), int(entry["hkl"][1]), int(entry["hkl"][2]))
        obs_by_hkl[hkl_t] = copy.deepcopy(dict(entry))

    retained_work_set = {
        (int(h), int(k), int(l_idx))
        for h, k, l_idx in verified_plan["retained_work_hkls"]
    }
    free_set = {
        (int(h), int(k), int(l_idx)) for h, k, l_idx in verified_plan["free_hkls"]
    }
    sleep_set = {
        (int(h), int(k), int(l_idx)) for h, k, l_idx in verified_plan["sleep_hkls"]
    }

    hkl_set_digests = {
        "pre_withholding_work_hkls_sha256": verified_plan["hkl_set_digests"][
            "work_hkls_sha256"
        ],
        "retained_work_hkls_sha256": verified_plan["hkl_set_digests"][
            "retained_work_hkls_sha256"
        ],
        "free_hkls_sha256": verified_plan["hkl_set_digests"]["free_hkls_sha256"],
        "sleep_hkls_sha256": verified_plan["hkl_set_digests"]["sleep_hkls_sha256"],
    }
    observation_digests = {
        "eligible_observations_sha256": source_obs_receipt["observation_digests"][
            "eligible_observations_sha256"
        ],
        "retained_work_observations_sha256": _observation_subset_digest(
            sorted(retained_work_set),
            obs_by_hkl,
        ),
        "free_observations_sha256": _observation_subset_digest(
            sorted(free_set),
            obs_by_hkl,
        ),
        "sleep_observations_sha256": _observation_subset_digest(
            sorted(sleep_set),
            obs_by_hkl,
        ),
    }

    submissions: list[dict[str, Any]] = []
    for cid in RECIPROCAL_SPACE_CHANNEL_IDS:
        spec = RECIPROCAL_SPACE_CHANNEL_SPECS[cid]
        art_binding = (
            copy.deepcopy(dict(channel_artifact_bindings[cid]))
            if channel_artifact_bindings is not None and cid in channel_artifact_bindings
            else None
        )
        submissions.append(
            {
                "channel_id": cid,
                "tool_family": spec["tool_family"],
                "oracle_family": spec["oracle_family"],
                "scattering_table": spec["scattering_table"],
                "r_probe_angstrom": spec["r_probe_angstrom"],
                "r_shrink_angstrom": spec["r_shrink_angstrom"],
                "terminal_estimator_role": spec["terminal_estimator_role"],
                "post_rescale_mode": spec["post_rescale_mode"],
                "terminal_fc_is_post_rescaled": spec["terminal_fc_is_post_rescaled"],
                "nbins": spec["nbins"],
                "bin_splitting_rule": spec["bin_splitting_rule"],
                "equal_width_shells_claimed": False,
                "registry_gradeability_role": spec["registry_gradeability_role"],
                "estimator_matched_benchmark_status": spec[
                    "estimator_matched_benchmark_status"
                ],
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
                "parent_mtz_sha256": verified_plan["parent_mtz_sha256"],
                "input_selectors": copy.deepcopy(verified_plan["input_selectors"]),
                "crystallographic_context": copy.deepcopy(
                    verified_plan["crystallographic_context"]
                ),
                "work_partition_role": ACTIVE_WORK_PARTITION_ROLE,
                "work_hkls": copy.deepcopy(verified_plan["retained_work_hkls"]),
                "free_hkls": copy.deepcopy(verified_plan["free_hkls"]),
                "sleep_hkls": copy.deepcopy(verified_plan["sleep_hkls"]),
                "hkl_set_digests": copy.deepcopy(hkl_set_digests),
                "source_observations_by_hkl": copy.deepcopy(obs_by_hkl),
                "observation_digests": copy.deepcopy(observation_digests),
                "artifact_binding": art_binding,
            }
        )
    return submissions


def _validate_and_resolve_bin_domain_declaration(
    bin_domain_declaration: Mapping[str, Any],
    *,
    eligible_hkls_in_source_order: Sequence[Sequence[int]],
    eligible_set: set[tuple[int, int, int]],
    field_name: str = "bin_domain_declaration",
) -> tuple[dict[str, Any], list[list[int]]]:
    if not isinstance(bin_domain_declaration, Mapping):
        raise ValueError(
            f"{field_name} must be a mapping, got {type(bin_domain_declaration).__name__}."
        )
    allowed_keys = {
        "bin_domain_scope",
        "bin_domain_hkls_in_order",
        "bin_domain_hkls_in_order_sha256",
        "bin_domain_policy_status",
        "approved_study_freeze",
    }
    extra_keys = sorted(set(bin_domain_declaration.keys()) - allowed_keys)
    if extra_keys:
        raise ValueError(
            f"{field_name} contains unsupported key(s): {extra_keys}."
        )
    scope = validate_non_empty_str(
        bin_domain_declaration.get("bin_domain_scope"),
        field_name=f"{field_name}.bin_domain_scope",
    )
    if scope not in SUPPORTED_BIN_DOMAIN_SCOPES:
        raise ValueError(
            f"{field_name}.bin_domain_scope must be one of "
            f"{SUPPORTED_BIN_DOMAIN_SCOPES}, got {scope!r}."
        )
    policy_status = validate_non_empty_str(
        bin_domain_declaration.get(
            "bin_domain_policy_status",
            BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE,
        ),
        field_name=f"{field_name}.bin_domain_policy_status",
    )
    if policy_status != BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE:
        raise ValueError(
            f"{field_name}.bin_domain_policy_status must be "
            f"{BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE!r} when declaring a "
            f"concrete R_sleep bin domain (U06 does not select a study-wide "
            f"R_sleep bin-domain/order policy), got {policy_status!r}."
        )
    approved_freeze = validate_strict_bool(
        bin_domain_declaration.get("approved_study_freeze", False),
        field_name=f"{field_name}.approved_study_freeze",
    )
    if approved_freeze is not False:
        raise ValueError(
            f"{field_name}.approved_study_freeze must be False; no caller-supplied "
            f"flag can promote an R_sleep bin-domain declaration to an approved study freeze."
        )

    source_canonical = [
        [int(h), int(k), int(l_idx)]
        for h, k, l_idx in eligible_hkls_in_source_order
    ]
    raw_hkls = bin_domain_declaration.get("bin_domain_hkls_in_order")
    if scope == "eligible_retained_work_free_sleep_in_parent_mtz_order":
        if raw_hkls is not None:
            parsed_canonical, _, parsed_set = _parse_ordered_unique_hkl_sequence(
                raw_hkls,
                field_name=f"{field_name}.bin_domain_hkls_in_order",
            )
            if parsed_set != eligible_set or parsed_canonical != source_canonical:
                raise ValueError(
                    f"{field_name}.bin_domain_hkls_in_order does not match "
                    f"parent MTZ eligible_hkls_in_source_order."
                )
        resolved_canonical = source_canonical
    else:
        if raw_hkls is None:
            raise ValueError(
                f"{field_name}.bin_domain_hkls_in_order is required when "
                f"bin_domain_scope={scope!r}."
            )
        parsed_canonical, _, parsed_set = _parse_ordered_unique_hkl_sequence(
            raw_hkls,
            field_name=f"{field_name}.bin_domain_hkls_in_order",
        )
        if parsed_set != eligible_set:
            missing_h = sorted(eligible_set - parsed_set)
            extra_h = sorted(parsed_set - eligible_set)
            raise ValueError(
                f"{field_name}.bin_domain_hkls_in_order must contain the exact "
                f"eligible HKL set; missing={missing_h[:5]}, extra={extra_h[:5]}."
            )
        resolved_canonical = parsed_canonical

    resolved_order_sha = _hkl_list_digest(resolved_canonical)
    if "bin_domain_hkls_in_order_sha256" in bin_domain_declaration:
        declared_order_sha = validate_sha256(
            bin_domain_declaration.get("bin_domain_hkls_in_order_sha256"),
            field_name=f"{field_name}.bin_domain_hkls_in_order_sha256",
        )
        if declared_order_sha != resolved_order_sha:
            raise ValueError(
                f"{field_name}.bin_domain_hkls_in_order_sha256 ({declared_order_sha}) "
                f"does not match resolved bin_domain_hkls_in_order digest "
                f"({resolved_order_sha})."
            )

    normalized_decl = {
        "bin_domain_scope": scope,
        "bin_domain_policy_status": BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE,
        "approved_study_freeze": False,
        "bin_domain_hkls_in_order": resolved_canonical,
        "bin_domain_hkls_in_order_sha256": resolved_order_sha,
    }
    return normalized_decl, resolved_canonical


def _build_unselected_bin_domain_layout(
    *,
    retained_work_set: set[tuple[int, int, int]],
) -> dict[str, Any]:
    fit_sha = _hkl_list_digest(
        [[h, k, l_idx] for h, k, l_idx in sorted(retained_work_set)]
    )
    return {
        "bin_domain_layout_status": BIN_DOMAIN_LAYOUT_STATUS_UNASSESSED,
        "bin_domain_policy_status": BIN_DOMAIN_POLICY_STATUS_UNSELECTED,
        "approved_study_freeze": False,
        "bin_domain_declaration": None,
        "nbins": GEMMI_POST_RESCALE_NBINS,
        "bin_splitting_rule": GEMMI_POST_RESCALE_BIN_SPLITTING_RULE,
        "equal_width_shells_claimed": False,
        "bin_domain_scope": None,
        "bin_domain_hkls_in_order_sha256": None,
        "fit_domain_role": GEMMI_POST_RESCALE_FIT_DOMAIN_ROLE,
        "empty_bin_fallback_role": GEMMI_POST_RESCALE_EMPTY_BIN_FALLBACK_ROLE,
        "fit_hkls_sha256": fit_sha,
        "global_fallback_fit_hkls_sha256": fit_sha,
        "empty_work_bin_ids": None,
        "s2_tie_summary": None,
        "bin_slices": None,
    }


def _build_bin_domain_layout(
    *,
    declared_bin_domain_hkls_in_order: Sequence[Sequence[int]],
    bin_domain_declaration: Mapping[str, Any],
    observations_by_hkl: Mapping[tuple[int, int, int], Mapping[str, Any]],
    retained_work_set: set[tuple[int, int, int]],
    free_set: set[tuple[int, int, int]],
    sleep_set: set[tuple[int, int, int]],
) -> dict[str, Any]:
    ordered_tuples = [
        (int(h), int(k), int(l_idx))
        for h, k, l_idx in declared_bin_domain_hkls_in_order
    ]
    s2_arr = np.asarray(
        [float(observations_by_hkl[hkl]["inv_d2"]) for hkl in ordered_tuples],
        dtype=np.float64,
    )
    order = np.argsort(s2_arr)
    bin_slices: list[dict[str, Any]] = []
    empty_work_bin_ids: list[int] = []
    for bin_idx, ix in enumerate(np.array_split(order, GEMMI_POST_RESCALE_NBINS)):
        bin_id = bin_idx + 1
        ix_list = [int(i) for i in ix]
        bin_hkls = [list(ordered_tuples[i]) for i in ix_list]
        fit_work_hkls = [
            list(ordered_tuples[i])
            for i in ix_list
            if ordered_tuples[i] in retained_work_set
        ]
        free_count = sum(1 for i in ix_list if ordered_tuples[i] in free_set)
        sleep_count = sum(1 for i in ix_list if ordered_tuples[i] in sleep_set)
        uses_fallback = len(ix_list) > 0 and len(fit_work_hkls) == 0
        if uses_fallback:
            empty_work_bin_ids.append(bin_id)
        bin_slices.append(
            {
                "bin_id": bin_id,
                "total_count": len(ix_list),
                "fit_work_count": len(fit_work_hkls),
                "free_count": free_count,
                "sleep_count": sleep_count,
                "uses_global_work_fallback": uses_fallback,
                "inv_d2_min": float(s2_arr[ix_list[0]]) if ix_list else None,
                "inv_d2_max": float(s2_arr[ix_list[-1]]) if ix_list else None,
                "bin_hkls_sha256": _hkl_list_digest(bin_hkls),
                "fit_work_hkls_sha256": _hkl_list_digest(fit_work_hkls),
            }
        )
    fit_sha = _hkl_list_digest(
        [[h, k, l_idx] for h, k, l_idx in sorted(retained_work_set)]
    )
    return {
        "bin_domain_layout_status": BIN_DOMAIN_LAYOUT_STATUS_DECLARED_EXAMPLE,
        "bin_domain_policy_status": BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE,
        "approved_study_freeze": False,
        "bin_domain_declaration": {
            "bin_domain_scope": str(bin_domain_declaration["bin_domain_scope"]),
            "bin_domain_policy_status": BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE,
            "approved_study_freeze": False,
            "bin_domain_hkls_in_order_sha256": str(
                bin_domain_declaration["bin_domain_hkls_in_order_sha256"]
            ),
        },
        "nbins": GEMMI_POST_RESCALE_NBINS,
        "bin_splitting_rule": GEMMI_POST_RESCALE_BIN_SPLITTING_RULE,
        "equal_width_shells_claimed": False,
        "bin_domain_scope": str(bin_domain_declaration["bin_domain_scope"]),
        "bin_domain_hkls_in_order_sha256": _hkl_list_digest(
            declared_bin_domain_hkls_in_order
        ),
        "fit_domain_role": GEMMI_POST_RESCALE_FIT_DOMAIN_ROLE,
        "empty_bin_fallback_role": GEMMI_POST_RESCALE_EMPTY_BIN_FALLBACK_ROLE,
        "fit_hkls_sha256": fit_sha,
        "global_fallback_fit_hkls_sha256": fit_sha,
        "empty_work_bin_ids": empty_work_bin_ids,
        "s2_tie_summary": copy.deepcopy(
            _audit_s2_ties(ordered_tuples, observations_by_hkl)
        ),
        "bin_slices": bin_slices,
    }


def build_reciprocal_space_evaluator_contract(
    *,
    plan_receipt: bytes | Mapping[str, Any],
    parent_mtz_bytes: bytes,
    expected_parent_mtz_sha256: str | None = None,
    transformation_manifest: bytes | Mapping[str, Any] | None = None,
    common_analysis_derivative_bytes: bytes | None = None,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    intake_flag_selector_binding: Mapping[str, Any] | None = None,
    channel_artifact_bindings: Mapping[str, Mapping[str, Any]] | None = None,
    bin_domain_declaration: Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Build a result-free Stage 3 reciprocal-space evaluator contract from raw parent MTZ bytes.

    Replays ``plan_receipt`` from ``parent_mtz_bytes`` via :func:`verify_rsleep_partition_plan`,
    extracts full source observations and IEEE words in source row order, optionally verifies
    supplied physical derivative MTZ bytes via :func:`verify_rsleep_transformation_manifest`,
    and freezes the 3 unaveraged reciprocal-space channel contracts. Unless an explicit
    ``bin_domain_declaration`` is supplied (recorded as a non-frozen implementation example),
    the ``R_sleep`` 20-bin ordering domain remains in the unselected / unassessed state.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_reciprocal_space_evaluator_contract",
    )
    verified_plan = verify_rsleep_partition_plan(
        plan_receipt,
        parent_mtz_bytes=parent_mtz_bytes,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )
    selectors = verified_plan["input_selectors"]
    source_obs_receipt = extract_mtz_reciprocal_source_observations(
        parent_mtz_bytes,
        expected_parent_mtz_sha256=verified_plan["parent_mtz_sha256"],
        input_labels=selectors["input_labels"],
        flag_values=selectors["flag_values"],
        free_value=selectors["free_value"],
    )

    if (
        source_obs_receipt["pre_withholding_work_hkls"] != verified_plan["work_hkls"]
        or source_obs_receipt["free_hkls"] != verified_plan["free_hkls"]
        or source_obs_receipt["excluded_or_padding_hkls"]
        != verified_plan["excluded_or_padding_hkls"]
    ):
        raise ValueError(
            "Source MTZ observation extraction disagreed with verified R_sleep partition plan."
        )

    any_transform_arg = any(
        x is not None
        for x in (
            transformation_manifest,
            common_analysis_derivative_bytes,
            hygiene_matched_pre_rsleep_control_bytes,
        )
    )
    if any_transform_arg:
        if transformation_manifest is None or common_analysis_derivative_bytes is None:
            raise ValueError(
                "When binding R_sleep derivative MTZ artifacts, both "
                "transformation_manifest and common_analysis_derivative_bytes are required."
            )
        verified_manifest = verify_rsleep_transformation_manifest(
            transformation_manifest,
            parent_mtz_bytes=parent_mtz_bytes,
            common_analysis_derivative_bytes=common_analysis_derivative_bytes,
            hygiene_matched_pre_rsleep_control_bytes=(
                hygiene_matched_pre_rsleep_control_bytes
            ),
            plan_receipt=verified_plan,
            expected_parent_mtz_sha256=verified_plan["parent_mtz_sha256"],
        )
        derivative_binding: dict[str, Any] | None = {
            "transformation_manifest_sha256": verified_manifest[
                "transformation_manifest_sha256"
            ],
            "common_analysis_derivative_mtz_sha256": verified_manifest[
                "common_analysis_derivative_mtz_sha256"
            ],
            "hygiene_matched_pre_rsleep_control_mtz_sha256": verified_manifest[
                "hygiene_matched_pre_rsleep_control_mtz_sha256"
            ],
            "effective_hygienic_pre_rsleep_reference_mtz_sha256": verified_manifest[
                "effective_hygienic_pre_rsleep_reference_mtz_sha256"
            ],
        }
    else:
        derivative_binding = None

    obs_by_hkl: dict[tuple[int, int, int], dict[str, Any]] = {
        (int(e["hkl"][0]), int(e["hkl"][1]), int(e["hkl"][2])): e
        for e in source_obs_receipt["eligible_observations"]
    }
    default_submissions = _build_default_channel_submissions_from_source(
        verified_plan=verified_plan,
        source_obs_receipt=source_obs_receipt,
        channel_artifact_bindings=channel_artifact_bindings,
    )
    channel_partition_receipt = verify_reciprocal_channel_partition_and_source_binding(
        expected_pre_withholding_work_hkls=verified_plan["work_hkls"],
        expected_retained_work_hkls=verified_plan["retained_work_hkls"],
        expected_free_hkls=verified_plan["free_hkls"],
        expected_sleep_hkls=verified_plan["sleep_hkls"],
        expected_source_observations_by_hkl=obs_by_hkl,
        expected_input_selectors=verified_plan["input_selectors"],
        expected_crystallographic_context=verified_plan["crystallographic_context"],
        expected_parent_mtz_sha256=verified_plan["parent_mtz_sha256"],
        channel_submissions=default_submissions,
        intake_flag_selector_binding=intake_flag_selector_binding,
    )

    retained_work_set = {
        (int(h), int(k), int(l_idx))
        for h, k, l_idx in verified_plan["retained_work_hkls"]
    }
    free_set = {
        (int(h), int(k), int(l_idx)) for h, k, l_idx in verified_plan["free_hkls"]
    }
    sleep_set = {
        (int(h), int(k), int(l_idx)) for h, k, l_idx in verified_plan["sleep_hkls"]
    }
    eligible_set = retained_work_set | free_set | sleep_set

    if bin_domain_declaration is None:
        normalized_bin_decl: dict[str, Any] | None = None
        bin_domain_layout = _build_unselected_bin_domain_layout(
            retained_work_set=retained_work_set,
        )
    else:
        normalized_bin_decl, declared_hkls_in_order = (
            _validate_and_resolve_bin_domain_declaration(
                bin_domain_declaration,
                eligible_hkls_in_source_order=source_obs_receipt[
                    "eligible_hkls_in_source_order"
                ],
                eligible_set=eligible_set,
                field_name="bin_domain_declaration",
            )
        )
        bin_domain_layout = _build_bin_domain_layout(
            declared_bin_domain_hkls_in_order=declared_hkls_in_order,
            bin_domain_declaration=normalized_bin_decl,
            observations_by_hkl=obs_by_hkl,
            retained_work_set=retained_work_set,
            free_set=free_set,
            sleep_set=sleep_set,
        )

    upstream_sfcalc_scale_to_contract = {
        "scattering_table": RECIPROCAL_SPACE_SCATTERING_TABLE,
        "r_probe_angstrom": GEMMI_BULK_SOLVENT_R_PROBE_ANGSTROM,
        "r_shrink_angstrom": GEMMI_BULK_SOLVENT_R_SHRINK_ANGSTROM,
        "upstream_global_fit_standard_rfree_exclusion_rule_in_u06": False,
        "upstream_global_fit_domain_verification_status": (
            UPSTREAM_GLOBAL_FIT_DOMAIN_VERIFICATION_STATUS
        ),
        "upstream_native_execution_proof_status": (
            UPSTREAM_NATIVE_EXECUTION_PROOF_STATUS
        ),
        "downstream_work_only_post_rescale_channel_id": (
            CHANNEL_GEMMI_BINWISE_RESCALED
        ),
        "direct_sum_raw_companion_channel_id": (
            CHANNEL_GEMMI_SFCALC_RAW_COMPANION
        ),
    }

    payload: dict[str, Any] = {
        "schema": RECIPROCAL_SPACE_EVALUATORS_CONTRACT_SCHEMA,
        "stage3_status": "reciprocal_space_evaluator_contract_recorded_not_executed",
        "synthetic_fixture": bool(verified_plan["synthetic_fixture"]),
        "parent_mtz_sha256": verified_plan["parent_mtz_sha256"],
        "parent_mtz_byte_length": verified_plan["parent_mtz_byte_length"],
        "plan_receipt_sha256": verified_plan["plan_receipt_sha256"],
        "source_observations_receipt_sha256": source_obs_receipt[
            "source_observations_receipt_sha256"
        ],
        "channel_partition_receipt_sha256": channel_partition_receipt[
            "channel_partition_receipt_sha256"
        ],
        "derivative_mtz_binding": derivative_binding,
        "input_selectors": copy.deepcopy(verified_plan["input_selectors"]),
        "input_selectors_sha256": source_obs_receipt["input_selectors_sha256"],
        "intake_flag_selector_binding": copy.deepcopy(
            channel_partition_receipt["intake_flag_selector_binding"]
        ),
        "crystallographic_context": copy.deepcopy(
            verified_plan["crystallographic_context"]
        ),
        "crystallographic_context_sha256": source_obs_receipt[
            "crystallographic_context_sha256"
        ],
        "active_work_partition_role": ACTIVE_WORK_PARTITION_ROLE,
        "pre_withholding_work_partition_role": PRE_WITHHOLDING_WORK_PARTITION_ROLE,
        "cross_tool_averaging_forbidden": True,
        "trial_r_values_computed": False,
        "runtime_output_parser_compatibility_status": (
            RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS
        ),
        "native_execution_verified": False,
        "bin_domain_declaration": normalized_bin_decl,
        "counts": copy.deepcopy(channel_partition_receipt["counts"]),
        "hkl_set_digests": copy.deepcopy(channel_partition_receipt["hkl_set_digests"]),
        "observation_digests": copy.deepcopy(
            channel_partition_receipt["observation_digests"]
        ),
        "gemmi_post_rescale_bin_domain_layout": bin_domain_layout,
        "upstream_sfcalc_scale_to_contract": upstream_sfcalc_scale_to_contract,
        "channels": copy.deepcopy(channel_partition_receipt["channels"]),
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["contract_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_reciprocal_space_evaluator_contract(
    contract_receipt: bytes | Mapping[str, Any],
    *,
    plan_receipt: bytes | Mapping[str, Any],
    parent_mtz_bytes: bytes,
    expected_parent_mtz_sha256: str | None = None,
    transformation_manifest: bytes | Mapping[str, Any] | None = None,
    common_analysis_derivative_bytes: bytes | None = None,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    channel_artifact_bindings: Mapping[str, Mapping[str, Any]] | None = None,
    bin_domain_declaration: Mapping[str, Any] | None = None,
    channel_submissions_override: Sequence[Mapping[str, Any]] | None = None,
    gemmi_post_rescale_fc_bundle: Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a Stage 3 reciprocal-space evaluator contract by full replay from ``parent_mtz_bytes``."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_reciprocal_space_evaluator_contract",
    )
    if isinstance(contract_receipt, bytes):
        doc: dict[str, Any] = parse_strict_json_bytes(
            contract_receipt,
            field_name="contract_receipt",
        )
    elif isinstance(contract_receipt, Mapping):
        doc = copy.deepcopy(dict(contract_receipt))
    else:
        raise ValueError(
            f"contract_receipt must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(contract_receipt).__name__}."
        )

    assert_no_forged_status_claims(doc, context="contract_receipt")

    for false_flag in (
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "native_execution_verified",
        "trial_r_values_computed",
    ):
        val = validate_strict_bool(
            doc.get(false_flag),
            field_name=f"contract_receipt.{false_flag}",
        )
        if val is not False:
            raise ValueError(
                f"contract_receipt.{false_flag} must be False, got {val!r}."
            )

    avg_forbidden = validate_strict_bool(
        doc.get("cross_tool_averaging_forbidden"),
        field_name="contract_receipt.cross_tool_averaging_forbidden",
    )
    if avg_forbidden is not True:
        raise ValueError(
            "contract_receipt.cross_tool_averaging_forbidden must be True."
        )

    if doc.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"contract_receipt.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {doc.get('registration_status')!r}."
        )
    if doc.get("selected_identifier") is not None:
        raise ValueError("contract_receipt.selected_identifier must be None.")
    if doc.get("schema") != RECIPROCAL_SPACE_EVALUATORS_CONTRACT_SCHEMA:
        raise ValueError(
            f"contract_receipt.schema must be "
            f"{RECIPROCAL_SPACE_EVALUATORS_CONTRACT_SCHEMA!r}, got {doc.get('schema')!r}."
        )
    if (
        doc.get("runtime_output_parser_compatibility_status")
        != RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS
    ):
        raise ValueError(
            f"contract_receipt.runtime_output_parser_compatibility_status must be "
            f"{RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS!r}."
        )
    if doc.get("active_work_partition_role") != ACTIVE_WORK_PARTITION_ROLE:
        raise ValueError(
            f"contract_receipt.active_work_partition_role must be "
            f"{ACTIVE_WORK_PARTITION_ROLE!r}."
        )

    layout_doc = doc.get("gemmi_post_rescale_bin_domain_layout")
    if not isinstance(layout_doc, Mapping):
        raise ValueError(
            "contract_receipt.gemmi_post_rescale_bin_domain_layout must be a mapping."
        )
    layout_freeze = validate_strict_bool(
        layout_doc.get("approved_study_freeze"),
        field_name="contract_receipt.gemmi_post_rescale_bin_domain_layout.approved_study_freeze",
    )
    if layout_freeze is not False:
        raise ValueError(
            "contract_receipt.gemmi_post_rescale_bin_domain_layout.approved_study_freeze "
            "must be False."
        )
    layout_policy = validate_non_empty_str(
        layout_doc.get("bin_domain_policy_status"),
        field_name="contract_receipt.gemmi_post_rescale_bin_domain_layout.bin_domain_policy_status",
    )
    if layout_policy not in ALLOWED_BIN_DOMAIN_POLICY_STATUSES:
        raise ValueError(
            f"contract_receipt.gemmi_post_rescale_bin_domain_layout.bin_domain_policy_status "
            f"must be one of {ALLOWED_BIN_DOMAIN_POLICY_STATUSES}, got {layout_policy!r}."
        )

    declared_contract_sha = validate_sha256(
        doc.get("contract_receipt_sha256"),
        field_name="contract_receipt.contract_receipt_sha256",
    )
    payload_without_self_sha = {
        k: v for k, v in doc.items() if k != "contract_receipt_sha256"
    }
    recomputed_contract_sha = canonical_json_sha256(payload_without_self_sha)
    if recomputed_contract_sha != declared_contract_sha:
        raise ValueError(
            f"contract_receipt.contract_receipt_sha256 mismatch: declared "
            f"{declared_contract_sha}, recomputed {recomputed_contract_sha}."
        )

    verified_plan = verify_rsleep_partition_plan(
        plan_receipt,
        parent_mtz_bytes=parent_mtz_bytes,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
    )
    selectors = verified_plan["input_selectors"]
    source_obs_receipt = extract_mtz_reciprocal_source_observations(
        parent_mtz_bytes,
        expected_parent_mtz_sha256=verified_plan["parent_mtz_sha256"],
        input_labels=selectors["input_labels"],
        flag_values=selectors["flag_values"],
        free_value=selectors["free_value"],
    )
    obs_by_hkl: dict[tuple[int, int, int], dict[str, Any]] = {
        (int(e["hkl"][0]), int(e["hkl"][1]), int(e["hkl"][2])): e
        for e in source_obs_receipt["eligible_observations"]
    }

    override_partition_receipt: dict[str, Any] | None = None
    if channel_submissions_override is not None:
        override_partition_receipt = (
            verify_reciprocal_channel_partition_and_source_binding(
                expected_pre_withholding_work_hkls=verified_plan["work_hkls"],
                expected_retained_work_hkls=verified_plan["retained_work_hkls"],
                expected_free_hkls=verified_plan["free_hkls"],
                expected_sleep_hkls=verified_plan["sleep_hkls"],
                expected_source_observations_by_hkl=obs_by_hkl,
                expected_input_selectors=verified_plan["input_selectors"],
                expected_crystallographic_context=verified_plan[
                    "crystallographic_context"
                ],
                expected_parent_mtz_sha256=verified_plan["parent_mtz_sha256"],
                channel_submissions=channel_submissions_override,
                intake_flag_selector_binding=doc.get("intake_flag_selector_binding"),
            )
        )

    eligible_set = (
        {
            (int(h), int(k), int(l_idx))
            for h, k, l_idx in verified_plan["retained_work_hkls"]
        }
        | {
            (int(h), int(k), int(l_idx))
            for h, k, l_idx in verified_plan["free_hkls"]
        }
        | {
            (int(h), int(k), int(l_idx))
            for h, k, l_idx in verified_plan["sleep_hkls"]
        }
    )
    if doc.get("bin_domain_declaration") is not None:
        _validate_and_resolve_bin_domain_declaration(
            doc["bin_domain_declaration"],
            eligible_hkls_in_source_order=source_obs_receipt[
                "eligible_hkls_in_source_order"
            ],
            eligible_set=eligible_set,
            field_name="contract_receipt.bin_domain_declaration",
        )
    if bin_domain_declaration is not None:
        _validate_and_resolve_bin_domain_declaration(
            bin_domain_declaration,
            eligible_hkls_in_source_order=source_obs_receipt[
                "eligible_hkls_in_source_order"
            ],
            eligible_set=eligible_set,
            field_name="bin_domain_declaration",
        )
    effective_bin_decl_arg = (
        bin_domain_declaration
        if bin_domain_declaration is not None
        else doc.get("bin_domain_declaration")
    )

    rebuilt_contract = build_reciprocal_space_evaluator_contract(
        plan_receipt=verified_plan,
        parent_mtz_bytes=parent_mtz_bytes,
        expected_parent_mtz_sha256=verified_plan["parent_mtz_sha256"],
        transformation_manifest=transformation_manifest,
        common_analysis_derivative_bytes=common_analysis_derivative_bytes,
        hygiene_matched_pre_rsleep_control_bytes=(
            hygiene_matched_pre_rsleep_control_bytes
        ),
        intake_flag_selector_binding=doc.get("intake_flag_selector_binding"),
        channel_artifact_bindings=channel_artifact_bindings,
        bin_domain_declaration=effective_bin_decl_arg,
    )

    if doc != rebuilt_contract:
        raise ValueError(
            "contract_receipt content does not match authoritative rebuilt contract "
            "from parent_mtz_bytes and verified R_sleep partition plan."
        )

    active_channels = (
        override_partition_receipt["channels"]
        if override_partition_receipt is not None
        else rebuilt_contract["channels"]
    )
    active_channel_partition_receipt_sha256 = (
        override_partition_receipt["channel_partition_receipt_sha256"]
        if override_partition_receipt is not None
        else rebuilt_contract["channel_partition_receipt_sha256"]
    )
    active_gemmi_cross_channel_fc_provenance_status = (
        override_partition_receipt["gemmi_cross_channel_fc_provenance_status"]
        if override_partition_receipt is not None
        else "unassessed"
    )

    post_rescale_receipt: dict[str, Any] | None = None
    fc_bundle_joined_gemmi_channel_ids: list[str] = []
    fc_bundle_provenance_cross_check_status = "unassessed"
    if gemmi_post_rescale_fc_bundle is not None:
        if not isinstance(gemmi_post_rescale_fc_bundle, Mapping):
            raise ValueError("gemmi_post_rescale_fc_bundle must be a mapping.")
        allowed_bundle_keys = {
            "bin_domain_scope",
            "bin_domain_policy_status",
            "approved_study_freeze",
            "bin_domain_hkls_in_order",
            "bin_domain_hkls_in_order_sha256",
            "fit_hkls",
            "global_fallback_fit_hkls",
            "raw_fc_by_hkl",
            "companion_direct_sum_fc_by_hkl",
            "claimed_post_rescaled_fc_by_hkl",
            "nbins",
        }
        extra_bundle_keys = sorted(
            set(gemmi_post_rescale_fc_bundle.keys()) - allowed_bundle_keys
        )
        if extra_bundle_keys:
            raise ValueError(
                f"gemmi_post_rescale_fc_bundle contains unsupported key(s): "
                f"{extra_bundle_keys}."
            )

        contract_decl = rebuilt_contract.get("bin_domain_declaration")
        bundle_has_explicit_domain = (
            gemmi_post_rescale_fc_bundle.get("bin_domain_hkls_in_order") is not None
            or gemmi_post_rescale_fc_bundle.get("bin_domain_scope") is not None
        )
        if contract_decl is None and not bundle_has_explicit_domain:
            raise ValueError(
                "contract_receipt has no bin_domain_declaration "
                "(unselected_pending_policy_decision); gemmi_post_rescale_fc_bundle "
                "must explicitly declare source-bound bin_domain_hkls_in_order or "
                "bin_domain_scope."
            )

        if contract_decl is not None:
            expected_bundle_scope = str(contract_decl["bin_domain_scope"])
            expected_bundle_hkls = list(contract_decl["bin_domain_hkls_in_order"])
            expected_bundle_order_sha = str(
                contract_decl["bin_domain_hkls_in_order_sha256"]
            )
            bundle_scope = str(
                gemmi_post_rescale_fc_bundle.get(
                    "bin_domain_scope", expected_bundle_scope
                )
            )
            if bundle_scope != expected_bundle_scope:
                raise ValueError(
                    f"gemmi_post_rescale_fc_bundle.bin_domain_scope ({bundle_scope!r}) "
                    f"disagrees with contract bin_domain_declaration.bin_domain_scope "
                    f"({expected_bundle_scope!r})."
                )
            bundle_hkls = gemmi_post_rescale_fc_bundle.get(
                "bin_domain_hkls_in_order",
                expected_bundle_hkls,
            )
            if "bin_domain_hkls_in_order_sha256" in gemmi_post_rescale_fc_bundle:
                bundle_order_sha = validate_sha256(
                    gemmi_post_rescale_fc_bundle.get(
                        "bin_domain_hkls_in_order_sha256"
                    ),
                    field_name=(
                        "gemmi_post_rescale_fc_bundle.bin_domain_hkls_in_order_sha256"
                    ),
                )
                if bundle_order_sha != expected_bundle_order_sha:
                    raise ValueError(
                        f"gemmi_post_rescale_fc_bundle.bin_domain_hkls_in_order_sha256 "
                        f"({bundle_order_sha}) disagrees with contract "
                        f"bin_domain_declaration.bin_domain_hkls_in_order_sha256 "
                        f"({expected_bundle_order_sha})."
                    )
        else:
            bundle_scope = str(
                gemmi_post_rescale_fc_bundle.get(
                    "bin_domain_scope",
                    "eligible_retained_work_free_sleep_in_parent_mtz_order",
                )
            )
            bundle_hkls = gemmi_post_rescale_fc_bundle.get(
                "bin_domain_hkls_in_order",
                source_obs_receipt["eligible_hkls_in_source_order"]
                if bundle_scope
                == "eligible_retained_work_free_sleep_in_parent_mtz_order"
                else None,
            )
            if bundle_hkls is None:
                raise ValueError(
                    f"gemmi_post_rescale_fc_bundle.bin_domain_hkls_in_order is required "
                    f"when bin_domain_scope={bundle_scope!r}."
                )
            expected_bundle_hkls = (
                source_obs_receipt["eligible_hkls_in_source_order"]
                if bundle_scope
                == "eligible_retained_work_free_sleep_in_parent_mtz_order"
                else None
            )
            expected_bundle_order_sha = (
                validate_sha256(
                    gemmi_post_rescale_fc_bundle.get(
                        "bin_domain_hkls_in_order_sha256"
                    ),
                    field_name=(
                        "gemmi_post_rescale_fc_bundle.bin_domain_hkls_in_order_sha256"
                    ),
                )
                if "bin_domain_hkls_in_order_sha256" in gemmi_post_rescale_fc_bundle
                else None
            )

        post_rescale_receipt = verify_gemmi_work_fitted_binwise_post_rescaling(
            bin_domain_hkls_in_order=bundle_hkls,
            retained_work_hkls=verified_plan["retained_work_hkls"],
            free_hkls=verified_plan["free_hkls"],
            sleep_hkls=verified_plan["sleep_hkls"],
            fit_hkls=gemmi_post_rescale_fc_bundle.get(
                "fit_hkls",
                verified_plan["retained_work_hkls"],
            ),
            global_fallback_fit_hkls=gemmi_post_rescale_fc_bundle.get(
                "global_fallback_fit_hkls"
            ),
            observations_by_hkl=obs_by_hkl,
            raw_fc_by_hkl=gemmi_post_rescale_fc_bundle["raw_fc_by_hkl"],
            companion_direct_sum_fc_by_hkl=gemmi_post_rescale_fc_bundle.get(
                "companion_direct_sum_fc_by_hkl"
            ),
            claimed_post_rescaled_fc_by_hkl=gemmi_post_rescale_fc_bundle.get(
                "claimed_post_rescaled_fc_by_hkl"
            ),
            nbins=gemmi_post_rescale_fc_bundle.get(
                "nbins",
                GEMMI_POST_RESCALE_NBINS,
            ),
            bin_domain_scope=bundle_scope,
            bin_domain_policy_status=gemmi_post_rescale_fc_bundle.get(
                "bin_domain_policy_status",
                BIN_DOMAIN_POLICY_STATUS_IMPLEMENTATION_EXAMPLE,
            ),
            approved_study_freeze=gemmi_post_rescale_fc_bundle.get(
                "approved_study_freeze",
                False,
            ),
            expected_bin_domain_hkls_in_order=expected_bundle_hkls,
            expected_bin_domain_hkls_in_order_sha256=expected_bundle_order_sha,
            require_unique_s2_or_bound_source_order=True,
        )

        for ch in active_channels:
            cid = ch["channel_id"]
            fc_prov = ch.get("fc_provenance")
            if fc_prov is None:
                continue
            if cid == CHANNEL_GEMMI_BINWISE_RESCALED:
                fc_bundle_joined_gemmi_channel_ids.append(cid)
                if (
                    fc_prov["upstream_raw_fc_sha256"]
                    != post_rescale_receipt["upstream_raw_fc_sha256"]
                ):
                    raise ValueError(
                        f"{cid}.fc_provenance.upstream_raw_fc_sha256 "
                        f"({fc_prov['upstream_raw_fc_sha256']}) disagrees with "
                        f"recomputed gemmi_post_rescale_fc_bundle upstream_raw_fc_sha256 "
                        f"({post_rescale_receipt['upstream_raw_fc_sha256']})."
                    )
                if (
                    fc_prov["terminal_evaluated_fc_sha256"]
                    != post_rescale_receipt["terminal_evaluated_fc_sha256"]
                ):
                    raise ValueError(
                        f"{cid}.fc_provenance.terminal_evaluated_fc_sha256 "
                        f"({fc_prov['terminal_evaluated_fc_sha256']}) disagrees with "
                        f"gemmi_post_rescale_fc_bundle terminal_evaluated_fc_sha256 "
                        f"({post_rescale_receipt['terminal_evaluated_fc_sha256']}, "
                        f"source={post_rescale_receipt['terminal_evaluated_fc_source']!r})."
                    )
                if (
                    fc_prov["post_rescale_modifies_fc"]
                    != post_rescale_receipt["post_rescale_modifies_fc"]
                ):
                    raise ValueError(
                        f"{cid}.fc_provenance.post_rescale_modifies_fc "
                        f"({fc_prov['post_rescale_modifies_fc']!r}) disagrees with "
                        f"gemmi_post_rescale_fc_bundle post_rescale_modifies_fc "
                        f"({post_rescale_receipt['post_rescale_modifies_fc']!r})."
                    )
            elif cid == CHANNEL_GEMMI_SFCALC_RAW_COMPANION:
                fc_bundle_joined_gemmi_channel_ids.append(cid)
                if (
                    fc_prov["upstream_raw_fc_sha256"]
                    != post_rescale_receipt["upstream_raw_fc_sha256"]
                ):
                    raise ValueError(
                        f"{cid}.fc_provenance.upstream_raw_fc_sha256 "
                        f"({fc_prov['upstream_raw_fc_sha256']}) disagrees with "
                        f"recomputed gemmi_post_rescale_fc_bundle upstream_raw_fc_sha256 "
                        f"({post_rescale_receipt['upstream_raw_fc_sha256']})."
                    )
                if (
                    fc_prov["terminal_evaluated_fc_sha256"]
                    != post_rescale_receipt["upstream_raw_fc_sha256"]
                ):
                    raise ValueError(
                        f"{cid}.fc_provenance.terminal_evaluated_fc_sha256 "
                        f"({fc_prov['terminal_evaluated_fc_sha256']}) disagrees with "
                        f"recomputed gemmi_post_rescale_fc_bundle upstream_raw_fc_sha256 "
                        f"({post_rescale_receipt['upstream_raw_fc_sha256']})."
                    )
        if fc_bundle_joined_gemmi_channel_ids == [
            CHANNEL_GEMMI_BINWISE_RESCALED,
            CHANNEL_GEMMI_SFCALC_RAW_COMPANION,
        ]:
            fc_bundle_provenance_cross_check_status = (
                "verified_against_recomputed_fc_bundle"
            )
        elif fc_bundle_joined_gemmi_channel_ids == [CHANNEL_GEMMI_BINWISE_RESCALED]:
            fc_bundle_provenance_cross_check_status = (
                "partial_post_rescaled_channel_only_joined_to_fc_bundle"
            )
        elif fc_bundle_joined_gemmi_channel_ids == [
            CHANNEL_GEMMI_SFCALC_RAW_COMPANION
        ]:
            fc_bundle_provenance_cross_check_status = (
                "partial_raw_companion_channel_only_joined_to_fc_bundle"
            )
        else:
            fc_bundle_provenance_cross_check_status = (
                "bundle_verified_channel_fc_provenance_unassessed"
            )

    verify_payload: dict[str, Any] = {
        "schema": RECIPROCAL_SPACE_EVALUATORS_VERIFY_RECEIPT_SCHEMA,
        "verification_status": "verified_result_free_reciprocal_space_evaluator_contract",
        "contract_receipt_sha256": rebuilt_contract["contract_receipt_sha256"],
        "plan_receipt_sha256": verified_plan["plan_receipt_sha256"],
        "parent_mtz_sha256": verified_plan["parent_mtz_sha256"],
        "source_observations_receipt_sha256": source_obs_receipt[
            "source_observations_receipt_sha256"
        ],
        "channel_partition_receipt_sha256": active_channel_partition_receipt_sha256,
        "contract_channel_partition_receipt_sha256": rebuilt_contract[
            "channel_partition_receipt_sha256"
        ],
        "channel_submissions_override_verified": override_partition_receipt is not None,
        "channel_submissions_override_receipt_sha256": (
            override_partition_receipt["channel_partition_receipt_sha256"]
            if override_partition_receipt is not None
            else None
        ),
        "post_rescale_receipt_sha256": (
            post_rescale_receipt["post_rescale_receipt_sha256"]
            if post_rescale_receipt is not None
            else None
        ),
        "gemmi_cross_channel_fc_provenance_status": (
            active_gemmi_cross_channel_fc_provenance_status
        ),
        "fc_bundle_joined_gemmi_channel_ids": fc_bundle_joined_gemmi_channel_ids,
        "fc_bundle_provenance_cross_check_status": (
            fc_bundle_provenance_cross_check_status
        ),
        "bin_domain_layout_status": rebuilt_contract[
            "gemmi_post_rescale_bin_domain_layout"
        ]["bin_domain_layout_status"],
        "bin_domain_policy_status": rebuilt_contract[
            "gemmi_post_rescale_bin_domain_layout"
        ]["bin_domain_policy_status"],
        "approved_study_freeze": False,
        "active_work_partition_role": ACTIVE_WORK_PARTITION_ROLE,
        "cross_tool_averaging_forbidden": True,
        "trial_r_values_computed": False,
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
        "verified_channel_ids": list(RECIPROCAL_SPACE_CHANNEL_IDS),
        "verified_channels": copy.deepcopy(active_channels),
        "counts": copy.deepcopy(rebuilt_contract["counts"]),
        "hkl_set_digests": copy.deepcopy(rebuilt_contract["hkl_set_digests"]),
        "observation_digests": copy.deepcopy(rebuilt_contract["observation_digests"]),
    }
    stamped = stamp_result_free_receipt(verify_payload)
    stamped["verification_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped



# ---------------------------------------------------------------------------
# Task 2021 / Task 1579 Item 3 — Heavy-Atom Population Builder & Bijection (U07)
# ---------------------------------------------------------------------------

HeavyAtomComparisonKey5 = tuple[str, int, str, str, str]

HEAVY_ATOM_POPULATION_PROJECTION_SCHEMA = (
    "phenix_stage3_heavy_atom_population_projection_v1"
)
HEAVY_ATOM_POPULATION_BIJECTION_RECEIPT_SCHEMA = (
    "phenix_stage3_heavy_atom_population_bijection_receipt_v1"
)

HEAVY_ATOM_CONFORMER_POLICY_ID = "U07_occ_max_tie_a_non_hydrogen_primary_v1"
HEAVY_ATOM_5KEY_IDENTITY_FIELDS: tuple[str, str, str, str, str] = (
    "chain_id",
    "resseq",
    "icode",
    "resname",
    "atom_name",
)
FULL_INVENTORY_7KEY_IDENTITY_FIELDS: tuple[str, str, str, str, str, str, str] = (
    "model_num",
    "chain_id",
    "resseq",
    "icode",
    "resname",
    "atom_name",
    "altloc",
)
HEAVY_ATOM_COMPARISON_TARGET_TASK_IDS: tuple[str, str, str] = (
    "T01",
    "T02",
    "T10",
)

RESIDUE_COHERENT_ALTLOC_POLICY_STATUS_UNASSESSED = (
    "unassessed_atomwise_occ_max_only_no_residue_coherence_assumed"
)

MULTI_MODEL_HANDLING_POLICY_SINGLE_MODEL_DEFAULT = "single_model_only"
MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE = "explicit_bound_model_slice_only"
ALLOWED_MULTI_MODEL_HANDLING_POLICIES: tuple[str, str] = (
    MULTI_MODEL_HANDLING_POLICY_SINGLE_MODEL_DEFAULT,
    MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE,
)

HEAVY_ATOM_POPULATION_SCOPE_NON_SOLVENT = "non_solvent_heavy_atoms"
HEAVY_ATOM_POPULATION_SCOPE_ALL_HEAVY = "all_heavy_atoms_including_solvent"
ALLOWED_HEAVY_ATOM_POPULATION_SCOPES: tuple[str, str] = (
    HEAVY_ATOM_POPULATION_SCOPE_NON_SOLVENT,
    HEAVY_ATOM_POPULATION_SCOPE_ALL_HEAVY,
)

ALLOWED_HEAVY_ATOM_MODEL_ROLES: tuple[str, ...] = (
    "reference",
    "candidate",
    "starting",
    "refined",
)

U07_ALLOWED_PRIMARY_RESOLUTION_CODES: tuple[str, str, str] = (
    "single_conformer",
    "unique_max_occupancy",
    "equal_max_occupancy_tie_broken_to_altloc_a",
)
U07_BLOCKED_UNRESOLVED_RESOLUTION_CODE = (
    "unresolved_equal_max_occupancy_tie_without_altloc_a"
)

_FORBIDDEN_HEAVY_ATOM_TRUE_CLAIMS: tuple[str, ...] = (
    "residue_conformer_coherence_verified",
    "trial_coordinate_rmsd_computed",
    "native_execution_verified",
)


def validate_heavy_atom_5key(
    value: Any,
    *,
    field_name: str = "comparison_key_5",
) -> HeavyAtomComparisonKey5:
    """Validate a bound-model 5-tuple heavy-atom comparison key ``(chain_id, resseq, icode, resname, atom_name)``."""
    if isinstance(value, Mapping):
        raw_chain = value.get("chain_id")
        raw_resseq = value.get("resseq")
        raw_icode = value.get("icode")
        raw_resname = value.get("resname")
        raw_atom_name = value.get("atom_name")
    elif isinstance(value, Sequence) and not isinstance(
        value, (str, bytes, bytearray)
    ):
        if len(value) != 5:
            raise ValueError(
                f"{field_name} must be a 5-element sequence "
                f"(chain_id, resseq, icode, resname, atom_name), got length {len(value)}."
            )
        raw_chain, raw_resseq, raw_icode, raw_resname, raw_atom_name = value
    else:
        raise ValueError(
            f"{field_name} must be a 5-tuple/list or mapping, got {type(value).__name__}."
        )

    if not isinstance(raw_chain, str):
        raise ValueError(f"{field_name}.chain_id must be a str.")
    chain_id = raw_chain.strip()
    resseq = validate_strict_int(raw_resseq, field_name=f"{field_name}.resseq")
    if not isinstance(raw_icode, str):
        raise ValueError(f"{field_name}.icode must be a str.")
    icode = raw_icode.strip()
    resname = validate_non_empty_str(
        raw_resname,
        field_name=f"{field_name}.resname",
    )
    atom_name = validate_non_empty_str(
        raw_atom_name,
        field_name=f"{field_name}.atom_name",
    )
    return (chain_id, resseq, icode, resname, atom_name)


HEAVY_ATOM_5KEY_LIST_DIGEST_WRAPPER_KEY = "ordered_heavy_atom_5keys"


def format_heavy_atom_5key(key: HeavyAtomComparisonKey5) -> str:
    """Format a 5-tuple heavy-atom comparison key for deterministic diagnostics."""
    chain_id, resseq, icode, resname, atom_name = key
    return (
        f"chain={chain_id!r} resseq={resseq} icode={icode!r} "
        f"resname={resname!r} atom={atom_name!r}"
    )


def _heavy_atom_5key_list_digest(
    keys_5: Sequence[Sequence[Any]],
) -> str:
    """Compute a canonical SHA-256 digest over an ordered sequence of 5-tuple heavy-atom keys.

    Because :func:`phenix_stage3_contracts.canonical_json_sha256` accepts mappings only,
    every ordered 5-key list digest wraps its validated ``[chain_id, resseq, icode, resname, atom_name]``
    rows in the single-key mapping ``{HEAVY_ATOM_5KEY_LIST_DIGEST_WRAPPER_KEY: canonical_rows}``.
    """
    canonical_rows = [
        list(
            validate_heavy_atom_5key(
                k,
                field_name=f"{HEAVY_ATOM_5KEY_LIST_DIGEST_WRAPPER_KEY}[]",
            )
        )
        for k in keys_5
    ]
    return canonical_json_sha256(
        {HEAVY_ATOM_5KEY_LIST_DIGEST_WRAPPER_KEY: canonical_rows}
    )


_MANDATORY_RESULT_FREE_BOOL_KEYS: tuple[str, str, str, str] = (
    "held_out_enrolled",
    "frozen_result_free",
    "execution_authorized",
    "outcomes_included",
)


def _assert_mandatory_result_free_receipt_fields(
    payload: Mapping[str, Any],
    *,
    context: str,
) -> None:
    """Require all result-free Stage 3 receipt status fields to be explicitly present and unpromoted."""
    if "registration_status" not in payload:
        raise ValueError(
            f"{context} is missing required field 'registration_status'."
        )
    reg_status = validate_non_empty_str(
        payload.get("registration_status"),
        field_name=f"{context}.registration_status",
    )
    if reg_status != REGISTRATION_STATUS:
        raise ValueError(
            f"{context}.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {reg_status!r}."
        )
    for b_key in _MANDATORY_RESULT_FREE_BOOL_KEYS:
        if b_key not in payload:
            raise ValueError(
                f"{context} is missing required result-free status field {b_key!r}."
            )
        b_val = validate_strict_bool(
            payload.get(b_key),
            field_name=f"{context}.{b_key}",
        )
        if b_val is not False:
            raise ValueError(f"{context}.{b_key} must be False.")
    if "selected_identifier" not in payload:
        raise ValueError(
            f"{context} is missing required result-free field 'selected_identifier'."
        )
    if payload.get("selected_identifier") is not None:
        raise ValueError(f"{context}.selected_identifier must be None.")


def _assert_recursive_strict_false_claims(
    value: Any,
    *,
    forbidden_keys: Sequence[str],
    context: str,
) -> None:
    """Recursively enforce that any appearance of ``forbidden_keys`` has strict boolean value ``False``."""
    if isinstance(value, Mapping):
        for k, v in value.items():
            child_ctx = f"{context}.{k}"
            if k in forbidden_keys:
                if type(v) is not bool or v is not False:
                    raise ValueError(
                        f"{child_ctx} must be strict bool False in result-free Stage 3 "
                        f"evaluator contracts, got {v!r} ({type(v).__name__})."
                    )
            _assert_recursive_strict_false_claims(
                v,
                forbidden_keys=forbidden_keys,
                context=child_ctx,
            )
    elif isinstance(value, Sequence) and not isinstance(
        value, (str, bytes, bytearray)
    ):
        for idx, item in enumerate(value):
            _assert_recursive_strict_false_claims(
                item,
                forbidden_keys=forbidden_keys,
                context=f"{context}[{idx}]",
            )


def _assert_no_forged_heavy_atom_claims(
    payload: Mapping[str, Any],
    *,
    context: str,
) -> None:
    assert_no_forged_status_claims(payload, context=context)
    assert_no_forged_inventory_claims(payload, context=context)
    _assert_recursive_strict_false_claims(
        payload,
        forbidden_keys=_FORBIDDEN_HEAVY_ATOM_TRUE_CLAIMS,
        context=context,
    )


def _resolve_verified_inventory_for_heavy_atom_projection(
    *,
    model_bytes: bytes | bytearray | memoryview | None,
    inventory_record: Mapping[str, Any] | None,
    require_byte_verified_completeness: bool,
    expected_model_sha256: str | None,
    expected_inventory_sha256: str | None,
    context: str,
) -> dict[str, Any]:
    checked_require_bytes = validate_strict_bool(
        require_byte_verified_completeness,
        field_name=f"{context}.require_byte_verified_completeness",
    )
    if model_bytes is None and inventory_record is None:
        raise ValueError(
            f"{context} requires at least one of model_bytes or inventory_record."
        )
    if checked_require_bytes and model_bytes is None:
        raise ValueError(
            f"{context} requires raw model_bytes when "
            "require_byte_verified_completeness=True; completeness cannot be "
            "established from an inventory_record or receipt alone."
        )

    if model_bytes is not None and inventory_record is not None:
        verified_inv = verify_supplied_atom_inventory_against_parent_pdb(
            inventory_record,
            parent_model_bytes=model_bytes,
            expected_parent_model_sha256=expected_model_sha256,
        )
    elif model_bytes is not None:
        verified_inv = derive_parent_atom_inventory_from_pdb_bytes(
            model_bytes,
            model_format="pdb",
            expected_parent_model_sha256=expected_model_sha256,
        )
    else:
        assert inventory_record is not None
        verified_inv = verify_parent_atom_inventory_record(
            inventory_record,
            parent_model_bytes=None,
            require_parent_bytes_verified=False,
        )
        if expected_model_sha256 is not None:
            verify_optional_expected_sha256(
                verified_inv["parent_model_sha256"],
                expected_model_sha256,
                field_name=f"{context}.expected_model_sha256",
            )

    if expected_inventory_sha256 is not None:
        verify_optional_expected_sha256(
            verified_inv["inventory_sha256"],
            expected_inventory_sha256,
            field_name=f"{context}.expected_inventory_sha256",
        )
    return verified_inv


def _project_bound_model_u07_heavy_atoms(
    *,
    verified_inv: Mapping[str, Any],
    model_role: str,
    bound_model_num: int | None,
    multi_model_handling_policy: str,
    population_scope: str,
    require_resolved_u07: bool,
) -> dict[str, Any]:
    checked_role = validate_non_empty_str(model_role, field_name="model_role")
    if checked_role not in ALLOWED_HEAVY_ATOM_MODEL_ROLES:
        raise ValueError(
            f"model_role must be one of {ALLOWED_HEAVY_ATOM_MODEL_ROLES}, "
            f"got {checked_role!r}."
        )
    checked_mm_policy = validate_non_empty_str(
        multi_model_handling_policy,
        field_name="multi_model_handling_policy",
    )
    if checked_mm_policy not in ALLOWED_MULTI_MODEL_HANDLING_POLICIES:
        raise ValueError(
            f"multi_model_handling_policy must be one of "
            f"{ALLOWED_MULTI_MODEL_HANDLING_POLICIES}, got {checked_mm_policy!r}."
        )
    checked_scope = validate_non_empty_str(
        population_scope,
        field_name="population_scope",
    )
    if checked_scope not in ALLOWED_HEAVY_ATOM_POPULATION_SCOPES:
        raise ValueError(
            f"population_scope must be one of {ALLOWED_HEAVY_ATOM_POPULATION_SCOPES}, "
            f"got {checked_scope!r}."
        )
    checked_require_resolved = validate_strict_bool(
        require_resolved_u07,
        field_name="require_resolved_u07",
    )

    model_numbers = [
        validate_strict_int(m, field_name="inventory_record.model_numbers[]")
        for m in verified_inv["model_numbers"]
    ]
    if not model_numbers:
        raise ValueError("Verified atom inventory contains no model_numbers.")

    if len(model_numbers) > 1:
        if (
            checked_mm_policy != MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE
            or bound_model_num is None
        ):
            raise ValueError(
                f"Inventory contains multiple models {model_numbers}; "
                "5-key heavy-atom comparison projection requires explicit "
                "bound_model_num and multi_model_handling_policy="
                f"{MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE!r} (never silent "
                "multi-model collapsing or implicit model selection)."
            )
        resolved_model_num = validate_strict_int(
            bound_model_num,
            field_name="bound_model_num",
        )
        if resolved_model_num not in model_numbers:
            raise ValueError(
                f"bound_model_num={resolved_model_num} is not present in "
                f"inventory model_numbers={model_numbers}."
            )
    else:
        only_model = model_numbers[0]
        if bound_model_num is None:
            if (
                only_model != 1
                and checked_mm_policy != MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE
            ):
                raise ValueError(
                    f"Single-model inventory has non-default model_num={only_model}; "
                    "supply explicit bound_model_num."
                )
            resolved_model_num = only_model
        else:
            resolved_model_num = validate_strict_int(
                bound_model_num,
                field_name="bound_model_num",
            )
            if resolved_model_num != only_model:
                raise ValueError(
                    f"bound_model_num={resolved_model_num} does not match single "
                    f"inventory model_num={only_model}."
                )

    bound_model_atoms: list[dict[str, Any]] = [
        copy.deepcopy(dict(atom))
        for atom in verified_inv["atoms"]
        if atom["model_num"] == resolved_model_num
    ]
    if not bound_model_atoms:
        raise ValueError(
            f"No atoms found in inventory for bound_model_num={resolved_model_num}."
        )

    u07_raw = _derive_u07_conformer_projection(bound_model_atoms)

    heavy_by_pos6: dict[tuple[int, str, int, str, str, str], list[dict[str, Any]]] = {}
    for atom in bound_model_atoms:
        if not atom["is_hydrogen"]:
            pos6 = (
                atom["model_num"],
                atom["chain_id"],
                atom["resseq"],
                atom["icode"],
                atom["resname"],
                atom["atom_name"],
            )
            heavy_by_pos6.setdefault(pos6, []).append(atom)

    unresolved_by_pos6: dict[tuple[int, str, int, str, str, str], dict[str, Any]] = {
        tuple(u["atom_identity_without_altloc"]): u
        for u in u07_raw["unresolved_tie_groups"]
    }

    non_solvent_unresolved_tie_groups: list[dict[str, Any]] = []
    solvent_unresolved_tie_groups: list[dict[str, Any]] = []
    for pos6 in sorted(unresolved_by_pos6.keys()):
        group_atoms = heavy_by_pos6.get(pos6, [])
        is_water_group = any(bool(a["is_water"]) for a in group_atoms)
        if is_water_group:
            solvent_unresolved_tie_groups.append(
                copy.deepcopy(unresolved_by_pos6[pos6])
            )
        else:
            non_solvent_unresolved_tie_groups.append(
                copy.deepcopy(unresolved_by_pos6[pos6])
            )

    if checked_require_resolved and u07_raw["unresolved_tie_groups"]:
        first_unres = u07_raw["unresolved_tie_groups"][0]
        raise ValueError(
            f"U07 conformer projection for model_role={checked_role!r} "
            f"(bound_model_num={resolved_model_num}) encountered "
            f"{len(u07_raw['unresolved_tie_groups'])} unresolved equal-maximum-occupancy "
            f"tie group(s) without altloc 'A' among the tied maxima; first group="
            f"{first_unres['atom_identity_without_altloc']} "
            f"(selected_occupancy={first_unres['selected_occupancy']}, "
            f"tied_max_occupancy_altlocs={first_unres['tied_max_occupancy_altlocs']}, "
            f"selection_reason={first_unres['selection_reason']!r})."
        )

    all_primary_heavy_atoms: list[dict[str, Any]] = []
    non_solvent_primary_heavy_atoms: list[dict[str, Any]] = []
    solvent_primary_heavy_atoms: list[dict[str, Any]] = []
    seen_5keys: set[HeavyAtomComparisonKey5] = set()

    for pos6 in sorted(heavy_by_pos6.keys()):
        if pos6 in unresolved_by_pos6:
            continue
        group_atoms = heavy_by_pos6[pos6]
        winner, secondaries, decision, unresolved = _evaluate_u07_pos6_group(
            pos6,
            group_atoms,
            is_hydrogen=False,
        )
        assert unresolved is None and winner is not None
        water_flags = {bool(a["is_water"]) for a in group_atoms}
        if len(water_flags) != 1:
            raise ValueError(
                f"Inconsistent is_water classification within conformer group {pos6}."
            )
        key5: HeavyAtomComparisonKey5 = (
            winner["chain_id"],
            winner["resseq"],
            winner["icode"],
            winner["resname"],
            winner["atom_name"],
        )
        if key5 in seen_5keys:
            raise ValueError(
                f"Duplicate 5-key heavy-atom identity {format_heavy_atom_5key(key5)} "
                f"in bound_model_num={resolved_model_num}."
            )
        seen_5keys.add(key5)

        if decision is not None:
            selection_reason = decision["selection_reason"]
            selected_occupancy = float(decision["selected_occupancy"])
            tied_max_altlocs = list(decision["tied_max_occupancy_altlocs"])
        else:
            selection_reason = "single_conformer"
            selected_occupancy = float(winner["occupancy"])
            tied_max_altlocs = [winner["altloc"]]
        if selection_reason not in U07_ALLOWED_PRIMARY_RESOLUTION_CODES:
            raise ValueError(
                f"Unexpected U07 primary selection_reason={selection_reason!r} at {pos6}."
            )

        sec_sorted = sorted(
            secondaries,
            key=lambda a: validate_atom_identity_key(a, field_name="secondary_atom"),
        )
        sec_keys_7 = [
            list(validate_atom_identity_key(a, field_name="secondary_atom"))
            for a in sec_sorted
        ]
        sec_altlocs = [a["altloc"] for a in sec_sorted]
        winner_key_7 = list(
            validate_atom_identity_key(winner, field_name="primary_atom")
        )
        coords_list = [
            float(winner["x"]),
            float(winner["y"]),
            float(winner["z"]),
        ]
        if list(winner["coordinates"]) != coords_list:
            raise ValueError(
                f"Winner atom coordinates {winner['coordinates']!r} disagree with "
                f"x/y/z {coords_list!r} at {pos6}."
            )

        projected_entry: dict[str, Any] = {
            "comparison_key_5": list(key5),
            "atom_identity_without_altloc": list(pos6),
            "selected_inventory_key_7": winner_key_7,
            "selected_altloc": winner["altloc"],
            "record_type": winner["record_type"],
            "pdb_record_category": winner["pdb_record_category"],
            "element": winner["element"],
            "is_hydrogen": False,
            "is_metal": bool(winner["is_metal"]),
            "is_water": bool(winner["is_water"]),
            "x": float(winner["x"]),
            "y": float(winner["y"]),
            "z": float(winner["z"]),
            "coordinates": list(winner["coordinates"]),
            "occupancy": float(winner["occupancy"]),
            "selected_occupancy": selected_occupancy,
            "b_iso": float(winner["b_iso"]),
            "conformer_group_size": len(group_atoms),
            "selection_reason": selection_reason,
            "tied_max_occupancy_altlocs": tied_max_altlocs,
            "discarded_secondary_altlocs": sec_altlocs,
            "discarded_secondary_inventory_keys_7": sec_keys_7,
        }
        all_primary_heavy_atoms.append(projected_entry)
        if winner["is_water"]:
            solvent_primary_heavy_atoms.append(projected_entry)
        else:
            non_solvent_primary_heavy_atoms.append(projected_entry)

    if checked_scope == HEAVY_ATOM_POPULATION_SCOPE_NON_SOLVENT:
        compared_heavy_atoms = copy.deepcopy(non_solvent_primary_heavy_atoms)
    else:
        compared_heavy_atoms = copy.deepcopy(all_primary_heavy_atoms)

    all_primary_5keys = [a["comparison_key_5"] for a in all_primary_heavy_atoms]
    non_solvent_primary_5keys = [
        a["comparison_key_5"] for a in non_solvent_primary_heavy_atoms
    ]
    solvent_primary_5keys = [
        a["comparison_key_5"] for a in solvent_primary_heavy_atoms
    ]
    compared_heavy_atom_5keys = [
        a["comparison_key_5"] for a in compared_heavy_atoms
    ]

    parent_bytes_verified = bool(verified_inv["parent_bytes_verified"])
    completeness_claim_prohibited = bool(
        verified_inv["completeness_claim_prohibited"]
    )
    u07_projection_complete = bool(u07_raw["u07_projection_complete"])
    population_completeness_verified = (
        parent_bytes_verified
        and not completeness_claim_prohibited
        and verified_inv["inventory_source_mode"]
        == INVENTORY_SOURCE_MODE_VERIFIED_PDB
        and verified_inv["inventory_completeness_status"]
        == INVENTORY_COMPLETENESS_VERIFIED_PDB
    )
    bijection_completeness_eligible = (
        population_completeness_verified
        and u07_projection_complete
        and len(compared_heavy_atoms) > 0
    )

    payload_without_digest: dict[str, Any] = {
        "schema": HEAVY_ATOM_POPULATION_PROJECTION_SCHEMA,
        "conformer_policy_id": HEAVY_ATOM_CONFORMER_POLICY_ID,
        "target_task_ids": list(HEAVY_ATOM_COMPARISON_TARGET_TASK_IDS),
        "model_role": checked_role,
        "parent_model_sha256": verified_inv["parent_model_sha256"],
        "inventory_sha256": verified_inv["inventory_sha256"],
        "inventory_source_mode": verified_inv["inventory_source_mode"],
        "inventory_completeness_status": verified_inv[
            "inventory_completeness_status"
        ],
        "parent_bytes_verified": parent_bytes_verified,
        "completeness_claim_prohibited": completeness_claim_prohibited,
        "population_completeness_verified": population_completeness_verified,
        "bijection_completeness_eligible": bijection_completeness_eligible,
        "parser_convention_id": verified_inv["parser_convention_id"],
        "parser_convention_sha256": verified_inv["parser_convention_sha256"],
        "policy_contract_id": verified_inv["policy_contract_id"],
        "policy_contract_sha256": verified_inv["policy_contract_sha256"],
        "record_category_scope": RECORD_CATEGORY_SCOPE_PROXY,
        "biological_classification_status": (
            BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED
        ),
        "residue_coherent_altloc_policy_status": (
            RESIDUE_COHERENT_ALTLOC_POLICY_STATUS_UNASSESSED
        ),
        "residue_conformer_coherence_verified": False,
        "trial_coordinate_rmsd_computed": False,
        "native_execution_verified": False,
        "inventory_model_numbers": model_numbers,
        "bound_model_num": resolved_model_num,
        "multi_model_handling_policy": checked_mm_policy,
        "population_scope": checked_scope,
        "identity_key_5_fields": list(HEAVY_ATOM_5KEY_IDENTITY_FIELDS),
        "inventory_key_7_fields": list(FULL_INVENTORY_7KEY_IDENTITY_FIELDS),
        "key_list_digest_wrapper_key": HEAVY_ATOM_5KEY_LIST_DIGEST_WRAPPER_KEY,
        "u07_projection_status": u07_raw["u07_projection_status"],
        "u07_projection_complete": u07_projection_complete,
        "counts": {
            "bound_model_total_inventory_atoms": len(
                u07_raw["full_inventory_atom_keys"]
            ),
            "bound_model_total_heavy_inventory_atoms": len(
                u07_raw["full_inventory_heavy_atom_keys"]
            ),
            "bound_model_excluded_hydrogen_atoms": len(
                u07_raw["excluded_hydrogen_atom_keys"]
            ),
            "resolved_primary_heavy_atoms_total": len(all_primary_heavy_atoms),
            "resolved_non_solvent_primary_heavy_atoms": len(
                non_solvent_primary_heavy_atoms
            ),
            "resolved_solvent_primary_heavy_atoms": len(
                solvent_primary_heavy_atoms
            ),
            "compared_heavy_atoms": len(compared_heavy_atoms),
            "discarded_secondary_heavy_atoms": len(u07_raw["secondary_keys"]),
            "disordered_heavy_conformer_groups": len(
                u07_raw["disordered_decisions"]
            ),
            "unresolved_heavy_tie_groups": len(
                u07_raw["unresolved_tie_groups"]
            ),
            "non_solvent_unresolved_heavy_tie_groups": len(
                non_solvent_unresolved_tie_groups
            ),
            "solvent_unresolved_heavy_tie_groups": len(
                solvent_unresolved_tie_groups
            ),
            "excluded_hydrogen_disordered_groups": len(
                u07_raw["excluded_h_disordered_decisions"]
            ),
            "excluded_hydrogen_unresolved_tie_groups": len(
                u07_raw["excluded_h_unresolved_tie_groups"]
            ),
        },
        "compared_heavy_atom_5keys": compared_heavy_atom_5keys,
        "compared_heavy_atom_5keys_sha256": _heavy_atom_5key_list_digest(
            compared_heavy_atom_5keys
        ),
        "non_solvent_primary_5keys": non_solvent_primary_5keys,
        "non_solvent_primary_5keys_sha256": _heavy_atom_5key_list_digest(
            non_solvent_primary_5keys
        ),
        "solvent_primary_5keys": solvent_primary_5keys,
        "solvent_primary_5keys_sha256": _heavy_atom_5key_list_digest(
            solvent_primary_5keys
        ),
        "all_primary_5keys": all_primary_5keys,
        "all_primary_5keys_sha256": _heavy_atom_5key_list_digest(
            all_primary_5keys
        ),
        "compared_heavy_atoms": compared_heavy_atoms,
        "non_solvent_primary_heavy_atoms": non_solvent_primary_heavy_atoms,
        "solvent_primary_heavy_atoms": solvent_primary_heavy_atoms,
        "discarded_secondary_heavy_atom_keys_7": copy.deepcopy(
            u07_raw["secondary_keys"]
        ),
        "disordered_conformer_decisions": copy.deepcopy(
            u07_raw["disordered_decisions"]
        ),
        "unresolved_tie_groups": copy.deepcopy(
            u07_raw["unresolved_tie_groups"]
        ),
        "unresolved_tie_atom_keys_7": copy.deepcopy(
            u07_raw["unresolved_tie_atom_keys"]
        ),
        "excluded_hydrogen_atom_keys_7": copy.deepcopy(
            u07_raw["excluded_hydrogen_atom_keys"]
        ),
        "excluded_hydrogen_disordered_decisions": copy.deepcopy(
            u07_raw["excluded_h_disordered_decisions"]
        ),
        "excluded_hydrogen_unresolved_tie_groups": copy.deepcopy(
            u07_raw["excluded_h_unresolved_tie_groups"]
        ),
    }
    stamped = stamp_result_free_receipt(payload_without_digest)
    stamped["projection_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def build_heavy_atom_population_projection(
    *,
    model_bytes: bytes | bytearray | memoryview | None = None,
    inventory_record: Mapping[str, Any] | None = None,
    model_role: str = "reference",
    bound_model_num: int | None = None,
    multi_model_handling_policy: str = MULTI_MODEL_HANDLING_POLICY_SINGLE_MODEL_DEFAULT,
    population_scope: str = HEAVY_ATOM_POPULATION_SCOPE_NON_SOLVENT,
    require_byte_verified_completeness: bool = True,
    require_resolved_u07: bool = True,
    expected_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Build a model-bound 5-key heavy-atom comparison population projection under ``U07`` item 1.

    Bridges the 7-tuple atom inventory identity
    ``(model_num, chain_id, resseq, icode, resname, atom_name, altloc)`` from
    :mod:`phenix_stage3_active_site` to the bound-model 5-tuple heavy-atom comparison
    identity ``(chain_id, resseq, icode, resname, atom_name)`` for ``T01``, ``T02``, and ``T10``:
    - Excludes all ``H`` / ``D`` (``is_hydrogen == True``) atoms from heavy-atom comparison
      populations while auditing them in ``excluded_hydrogen_atom_keys_7``.
    - Selects the highest-occupancy conformer per 6-key site, breaking exact maximum-occupancy
      ties to ``altloc == "A"`` only when ``"A"`` is among the tied maxima.
    - Fails closed on any equal-maximum-occupancy tie without ``"A"`` among the tied maxima
      (for example ``B=0.5, C=0.5`` or ``A=0.4, B=0.6, C=0.6``) when ``require_resolved_u07=True``.
    - Requires raw ``model_bytes`` whenever ``require_byte_verified_completeness=True``, and
      cross-verifies any supplied ``inventory_record`` against ``model_bytes`` when both are
      provided.
    - Separates non-solvent heavy atoms from water ``HETATM`` solvent records and stamps
      ``residue_coherent_altloc_policy_status =
      "unassessed_atomwise_occ_max_only_no_residue_coherence_assumed"``.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_heavy_atom_population_projection",
    )
    verified_inv = _resolve_verified_inventory_for_heavy_atom_projection(
        model_bytes=model_bytes,
        inventory_record=inventory_record,
        require_byte_verified_completeness=require_byte_verified_completeness,
        expected_model_sha256=expected_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
        context="build_heavy_atom_population_projection",
    )
    return _project_bound_model_u07_heavy_atoms(
        verified_inv=verified_inv,
        model_role=model_role,
        bound_model_num=bound_model_num,
        multi_model_handling_policy=multi_model_handling_policy,
        population_scope=population_scope,
        require_resolved_u07=require_resolved_u07,
    )


def verify_heavy_atom_population_projection_record(
    projection_record: Mapping[str, Any],
    *,
    model_bytes: bytes | bytearray | memoryview | None = None,
    inventory_record: Mapping[str, Any] | None = None,
    require_byte_verified_completeness: bool = True,
    require_resolved_u07: bool = True,
    expected_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a heavy-atom population projection receipt against raw PDB bytes.

    Completeness and bijection eligibility require replaying raw ``model_bytes``;
    a supplied receipt or inventory record alone cannot self-attest population
    completeness.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_heavy_atom_population_projection_record",
    )
    if not isinstance(projection_record, Mapping):
        raise ValueError(
            f"projection_record must be a mapping, got {type(projection_record).__name__}."
        )
    _assert_no_forged_heavy_atom_claims(
        projection_record,
        context="projection_record",
    )
    _assert_mandatory_result_free_receipt_fields(
        projection_record,
        context="projection_record",
    )
    checked_require_bytes = validate_strict_bool(
        require_byte_verified_completeness,
        field_name="require_byte_verified_completeness",
    )
    checked_require_resolved = validate_strict_bool(
        require_resolved_u07,
        field_name="require_resolved_u07",
    )

    schema = validate_non_empty_str(
        projection_record.get("schema"),
        field_name="projection_record.schema",
    )
    if schema != HEAVY_ATOM_POPULATION_PROJECTION_SCHEMA:
        raise ValueError(
            f"projection_record.schema must be "
            f"{HEAVY_ATOM_POPULATION_PROJECTION_SCHEMA!r}, got {schema!r}."
        )
    claimed_sha = validate_sha256(
        projection_record.get("projection_receipt_sha256"),
        field_name="projection_record.projection_receipt_sha256",
    )
    without_sha = {
        k: v
        for k, v in projection_record.items()
        if k != "projection_receipt_sha256"
    }
    recomputed_sha = canonical_json_sha256(without_sha)
    if recomputed_sha != claimed_sha:
        raise ValueError(
            f"projection_record.projection_receipt_sha256 mismatch: "
            f"claimed {claimed_sha}, recomputed {recomputed_sha}."
        )

    wrapper_key = validate_non_empty_str(
        projection_record.get("key_list_digest_wrapper_key"),
        field_name="projection_record.key_list_digest_wrapper_key",
    )
    if wrapper_key != HEAVY_ATOM_5KEY_LIST_DIGEST_WRAPPER_KEY:
        raise ValueError(
            f"projection_record.key_list_digest_wrapper_key must be "
            f"{HEAVY_ATOM_5KEY_LIST_DIGEST_WRAPPER_KEY!r}, got {wrapper_key!r}."
        )

    source_mode = validate_non_empty_str(
        projection_record.get("inventory_source_mode"),
        field_name="projection_record.inventory_source_mode",
    )
    completeness_status = validate_non_empty_str(
        projection_record.get("inventory_completeness_status"),
        field_name="projection_record.inventory_completeness_status",
    )
    parent_bytes_verified = validate_strict_bool(
        projection_record.get("parent_bytes_verified"),
        field_name="projection_record.parent_bytes_verified",
    )
    completeness_prohibited = validate_strict_bool(
        projection_record.get("completeness_claim_prohibited"),
        field_name="projection_record.completeness_claim_prohibited",
    )
    pop_completeness = validate_strict_bool(
        projection_record.get("population_completeness_verified"),
        field_name="projection_record.population_completeness_verified",
    )
    bijection_eligible = validate_strict_bool(
        projection_record.get("bijection_completeness_eligible"),
        field_name="projection_record.bijection_completeness_eligible",
    )

    if source_mode == INVENTORY_SOURCE_MODE_SOURCE_ATTESTED:
        if (
            completeness_status != INVENTORY_COMPLETENESS_UNASSESSED
            or parent_bytes_verified
            or not completeness_prohibited
            or pop_completeness
            or bijection_eligible
        ):
            raise ValueError(
                "source_attested_unverified projection_record cannot claim "
                "byte-verified completeness or bijection eligibility."
            )
        if checked_require_bytes:
            raise ValueError(
                "projection_record has inventory_source_mode='source_attested_unverified' "
                "and inventory_completeness_status='source_attested_unassessed'; "
                "heavy-atom population completeness and bijection require "
                "byte-verified parent/model PDB inventories."
            )
        if model_bytes is None and inventory_record is None:
            raise ValueError(
                "Cannot verify a 'source_attested_unverified' heavy-atom population "
                "projection from a standalone receipt alone; supply the source "
                "inventory_record to rebuild and verify the attested projection."
            )
    elif source_mode == INVENTORY_SOURCE_MODE_VERIFIED_PDB:
        if (
            completeness_status != INVENTORY_COMPLETENESS_VERIFIED_PDB
            or not parent_bytes_verified
            or completeness_prohibited
            or not pop_completeness
        ):
            raise ValueError(
                "Inconsistent completeness flags on parent_pdb_bytes_verified "
                "projection_record."
            )
        if model_bytes is None:
            raise ValueError(
                "Cannot verify a 'parent_pdb_bytes_verified' heavy-atom population "
                "projection without supplying raw model_bytes; receipt-only or "
                "inventory-only completeness claims are refused."
            )
    else:
        raise ValueError(
            f"Unsupported projection_record.inventory_source_mode={source_mode!r}."
        )

    if checked_require_bytes and model_bytes is None:
        raise ValueError(
            "verify_heavy_atom_population_projection_record requires raw model_bytes "
            "when require_byte_verified_completeness=True; receipt-only completeness "
            "verification is refused."
        )

    if (
        validate_non_empty_str(
            projection_record.get("residue_coherent_altloc_policy_status"),
            field_name="projection_record.residue_coherent_altloc_policy_status",
        )
        != RESIDUE_COHERENT_ALTLOC_POLICY_STATUS_UNASSESSED
    ):
        raise ValueError(
            "projection_record.residue_coherent_altloc_policy_status must be "
            f"{RESIDUE_COHERENT_ALTLOC_POLICY_STATUS_UNASSESSED!r}."
        )

    u07_complete = validate_strict_bool(
        projection_record.get("u07_projection_complete"),
        field_name="projection_record.u07_projection_complete",
    )
    unresolved_groups = projection_record.get("unresolved_tie_groups")
    if not isinstance(unresolved_groups, list):
        raise ValueError("projection_record.unresolved_tie_groups must be a list.")
    if u07_complete != (len(unresolved_groups) == 0):
        raise ValueError(
            "projection_record.u07_projection_complete contradicts "
            "len(unresolved_tie_groups)."
        )
    if checked_require_resolved and not u07_complete:
        raise ValueError(
            f"projection_record has u07_projection_status="
            f"{projection_record.get('u07_projection_status')!r} with "
            f"{len(unresolved_groups)} unresolved U07 occupancy tie group(s)."
        )

    for list_field, sha_field in (
        ("compared_heavy_atom_5keys", "compared_heavy_atom_5keys_sha256"),
        ("non_solvent_primary_5keys", "non_solvent_primary_5keys_sha256"),
        ("solvent_primary_5keys", "solvent_primary_5keys_sha256"),
        ("all_primary_5keys", "all_primary_5keys_sha256"),
    ):
        raw_keys = projection_record.get(list_field)
        if not isinstance(raw_keys, list):
            raise ValueError(f"projection_record.{list_field} must be a list.")
        for idx, k in enumerate(raw_keys):
            validate_heavy_atom_5key(
                k,
                field_name=f"projection_record.{list_field}[{idx}]",
            )
        claimed_list_sha = validate_sha256(
            projection_record.get(sha_field),
            field_name=f"projection_record.{sha_field}",
        )
        if _heavy_atom_5key_list_digest(raw_keys) != claimed_list_sha:
            raise ValueError(
                f"projection_record.{sha_field} mismatch against {list_field}."
            )

    rebuilt = build_heavy_atom_population_projection(
        model_bytes=model_bytes,
        inventory_record=inventory_record,
        model_role=validate_non_empty_str(
            projection_record.get("model_role"),
            field_name="projection_record.model_role",
        ),
        bound_model_num=validate_strict_int(
            projection_record.get("bound_model_num"),
            field_name="projection_record.bound_model_num",
        ),
        multi_model_handling_policy=validate_non_empty_str(
            projection_record.get("multi_model_handling_policy"),
            field_name="projection_record.multi_model_handling_policy",
        ),
        population_scope=validate_non_empty_str(
            projection_record.get("population_scope"),
            field_name="projection_record.population_scope",
        ),
        require_byte_verified_completeness=checked_require_bytes,
        require_resolved_u07=checked_require_resolved,
        expected_model_sha256=expected_model_sha256,
        expected_inventory_sha256=expected_inventory_sha256,
    )
    cand_dict = dict(projection_record)
    if (
        cand_dict != rebuilt
        or not _strict_inventory_or_receipt_values_equal(cand_dict, rebuilt)
        or canonical_json_bytes(cand_dict) != canonical_json_bytes(rebuilt)
    ):
        raise ValueError(
            "Supplied projection_record disagrees with recomputed heavy-atom "
            "population projection from model_bytes / inventory_record."
        )
    return rebuilt


def verify_heavy_atom_population_bijection(
    *,
    reference_model_bytes: bytes | bytearray | memoryview | None = None,
    candidate_model_bytes: bytes | bytearray | memoryview | None = None,
    reference_inventory_record: Mapping[str, Any] | None = None,
    candidate_inventory_record: Mapping[str, Any] | None = None,
    reference_projection: Mapping[str, Any] | None = None,
    candidate_projection: Mapping[str, Any] | None = None,
    bound_model_num: int | None = None,
    multi_model_handling_policy: str = MULTI_MODEL_HANDLING_POLICY_SINGLE_MODEL_DEFAULT,
    population_scope: str = HEAVY_ATOM_POPULATION_SCOPE_NON_SOLVENT,
    allow_solvent_inventory_changes: bool = True,
    require_element_match: bool = True,
    expected_reference_model_sha256: str | None = None,
    expected_candidate_model_sha256: str | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify an exact 1-to-1 bound-model 5-key heavy-atom bijection between reference and candidate structures.

    Enforces ``U07`` item 1 and ``Report 2531`` items 6-7 & 16:
    - Both ``reference_model_bytes`` and ``candidate_model_bytes`` must be supplied and
      replayed from raw PDB bytes; receipt-only or attested-inventory-only bijection
      verification is refused, and any supplied inventory or projection record is
      cross-verified 1-to-1 against the byte-derived populations. Supplied projections
      cannot carry explicitly opposing slot labels (``reference_projection`` labeled
      ``"candidate"`` or ``candidate_projection`` labeled ``"reference"``), while
      separately allowed ``"starting"`` / ``"refined"`` labels are preserved.
    - Both structures must resolve all ``U07`` conformer groups without any unresolved
      equal-maximum-occupancy tie lacking ``altloc == "A"`` among the tied maxima.
    - All ``H`` / ``D`` atoms are excluded from the heavy-atom comparison set and audited
      separately.
    - On the bound model's compared heavy-atom population (default
      ``"non_solvent_heavy_atoms"``), the 5-key sets
      ``(chain_id, resseq, icode, resname, atom_name)`` must form an exact 1-to-1 bijection
      without silent intersection (any missing or extra 5-key atom raises ``ValueError``),
      and matched atoms must agree on canonical element symbol.
    - Solvent (``water_hetatm_record``) additions, removals, and retentions are audited
      separately in ``solvent_inventory_diff``.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_heavy_atom_population_bijection",
    )
    if reference_model_bytes is None or candidate_model_bytes is None:
        raise ValueError(
            "verify_heavy_atom_population_bijection requires both raw "
            "reference_model_bytes and raw candidate_model_bytes to replay "
            "complete atom populations; receipt-only or inventory-only "
            "bijection verification is refused."
        )
    checked_mm_policy = validate_non_empty_str(
        multi_model_handling_policy,
        field_name="multi_model_handling_policy",
    )
    if checked_mm_policy not in ALLOWED_MULTI_MODEL_HANDLING_POLICIES:
        raise ValueError(
            f"multi_model_handling_policy must be one of "
            f"{ALLOWED_MULTI_MODEL_HANDLING_POLICIES}, got {checked_mm_policy!r}."
        )
    checked_bound_model: int | None = None
    if bound_model_num is not None:
        checked_bound_model = validate_strict_int(
            bound_model_num,
            field_name="bound_model_num",
        )
    checked_scope = validate_non_empty_str(
        population_scope,
        field_name="population_scope",
    )
    if checked_scope not in ALLOWED_HEAVY_ATOM_POPULATION_SCOPES:
        raise ValueError(
            f"population_scope must be one of {ALLOWED_HEAVY_ATOM_POPULATION_SCOPES}, "
            f"got {checked_scope!r}."
        )
    checked_allow_solvent_changes = validate_strict_bool(
        allow_solvent_inventory_changes,
        field_name="allow_solvent_inventory_changes",
    )
    checked_require_element = validate_strict_bool(
        require_element_match,
        field_name="require_element_match",
    )

    if reference_projection is not None:
        verified_ref = verify_heavy_atom_population_projection_record(
            reference_projection,
            model_bytes=reference_model_bytes,
            inventory_record=reference_inventory_record,
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=expected_reference_model_sha256,
        )
    else:
        verified_ref = build_heavy_atom_population_projection(
            model_bytes=reference_model_bytes,
            inventory_record=reference_inventory_record,
            model_role="reference",
            bound_model_num=checked_bound_model,
            multi_model_handling_policy=checked_mm_policy,
            population_scope=checked_scope,
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=expected_reference_model_sha256,
        )

    if candidate_projection is not None:
        verified_cand = verify_heavy_atom_population_projection_record(
            candidate_projection,
            model_bytes=candidate_model_bytes,
            inventory_record=candidate_inventory_record,
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=expected_candidate_model_sha256,
        )
    else:
        verified_cand = build_heavy_atom_population_projection(
            model_bytes=candidate_model_bytes,
            inventory_record=candidate_inventory_record,
            model_role="candidate",
            bound_model_num=checked_bound_model,
            multi_model_handling_policy=checked_mm_policy,
            population_scope=checked_scope,
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=expected_candidate_model_sha256,
        )

    if (
        verified_ref["model_role"] == "candidate"
        and verified_cand["model_role"] == "reference"
    ):
        raise ValueError(
            "reference_projection.model_role ('candidate') and "
            "candidate_projection.model_role ('reference') are explicitly "
            "reversed relative to the reference and candidate slots of "
            "verify_heavy_atom_population_bijection."
        )
    if verified_ref["model_role"] == "candidate":
        raise ValueError(
            "reference_projection.model_role cannot be explicitly labeled "
            "'candidate' in the reference slot of "
            "verify_heavy_atom_population_bijection."
        )
    if verified_cand["model_role"] == "reference":
        raise ValueError(
            "candidate_projection.model_role cannot be explicitly labeled "
            "'reference' in the candidate slot of "
            "verify_heavy_atom_population_bijection."
        )
    if (
        not verified_ref["bijection_completeness_eligible"]
        or not verified_cand["bijection_completeness_eligible"]
    ):
        raise ValueError(
            "Both reference and candidate heavy-atom projections must have "
            "bijection_completeness_eligible=True."
        )
    if verified_ref["multi_model_handling_policy"] != checked_mm_policy:
        raise ValueError(
            f"reference_projection.multi_model_handling_policy "
            f"({verified_ref['multi_model_handling_policy']!r}) does not match "
            f"requested multi_model_handling_policy ({checked_mm_policy!r})."
        )
    if verified_cand["multi_model_handling_policy"] != checked_mm_policy:
        raise ValueError(
            f"candidate_projection.multi_model_handling_policy "
            f"({verified_cand['multi_model_handling_policy']!r}) does not match "
            f"requested multi_model_handling_policy ({checked_mm_policy!r})."
        )
    ref_model_nums = verified_ref["inventory_model_numbers"]
    cand_model_nums = verified_cand["inventory_model_numbers"]
    if len(ref_model_nums) > 1 or len(cand_model_nums) > 1:
        if (
            checked_mm_policy != MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE
            or checked_bound_model is None
        ):
            raise ValueError(
                f"Multi-model structure in verify_heavy_atom_population_bijection "
                f"(reference models={ref_model_nums}, candidate models={cand_model_nums}) "
                f"requires explicit bound_model_num and multi_model_handling_policy="
                f"{MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE!r}."
            )
    if verified_ref["population_scope"] != checked_scope:
        raise ValueError(
            f"reference_projection.population_scope ({verified_ref['population_scope']!r}) "
            f"does not match population_scope ({checked_scope!r})."
        )
    if verified_cand["population_scope"] != checked_scope:
        raise ValueError(
            f"candidate_projection.population_scope ({verified_cand['population_scope']!r}) "
            f"does not match population_scope ({checked_scope!r})."
        )
    if checked_bound_model is not None:
        if (
            verified_ref["bound_model_num"] != checked_bound_model
            or verified_cand["bound_model_num"] != checked_bound_model
        ):
            raise ValueError(
                f"bound_model_num mismatch: expected {checked_bound_model}, got "
                f"reference={verified_ref['bound_model_num']}, "
                f"candidate={verified_cand['bound_model_num']}."
            )
    else:
        if (
            (
                len(ref_model_nums) == 1
                and ref_model_nums[0] != 1
                and checked_mm_policy
                != MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE
            )
            or (
                len(cand_model_nums) == 1
                and cand_model_nums[0] != 1
                and checked_mm_policy
                != MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE
            )
        ):
            raise ValueError(
                "Single-model inventory with non-default model_num != 1 requires "
                "explicit bound_model_num."
            )
        if verified_ref["bound_model_num"] != verified_cand["bound_model_num"]:
            raise ValueError(
                f"Reference bound_model_num ({verified_ref['bound_model_num']}) "
                f"does not match candidate bound_model_num ({verified_cand['bound_model_num']})."
            )

    ref_by_5key: dict[HeavyAtomComparisonKey5, dict[str, Any]] = {}
    for idx, entry in enumerate(verified_ref["compared_heavy_atoms"]):
        k5 = validate_heavy_atom_5key(
            entry.get("comparison_key_5"),
            field_name=f"reference_projection.compared_heavy_atoms[{idx}].comparison_key_5",
        )
        if entry.get("is_hydrogen") is not False:
            raise ValueError(
                f"Hydrogen atom found in reference compared_heavy_atoms at {format_heavy_atom_5key(k5)}."
            )
        if k5 in ref_by_5key:
            raise ValueError(
                f"Duplicate 5-key in reference compared_heavy_atoms: {format_heavy_atom_5key(k5)}."
            )
        ref_by_5key[k5] = entry

    cand_by_5key: dict[HeavyAtomComparisonKey5, dict[str, Any]] = {}
    for idx, entry in enumerate(verified_cand["compared_heavy_atoms"]):
        k5 = validate_heavy_atom_5key(
            entry.get("comparison_key_5"),
            field_name=f"candidate_projection.compared_heavy_atoms[{idx}].comparison_key_5",
        )
        if entry.get("is_hydrogen") is not False:
            raise ValueError(
                f"Hydrogen atom found in candidate compared_heavy_atoms at {format_heavy_atom_5key(k5)}."
            )
        if k5 in cand_by_5key:
            raise ValueError(
                f"Duplicate 5-key in candidate compared_heavy_atoms: {format_heavy_atom_5key(k5)}."
            )
        cand_by_5key[k5] = entry

    if not ref_by_5key or not cand_by_5key:
        raise ValueError(
            "Compared heavy-atom population cannot be empty for bijection verification."
        )

    missing_in_candidate = sorted(set(ref_by_5key.keys()) - set(cand_by_5key.keys()))
    extra_in_candidate = sorted(set(cand_by_5key.keys()) - set(ref_by_5key.keys()))
    if missing_in_candidate or extra_in_candidate:
        raise ValueError(
            f"Heavy-atom 5-key population bijection failed without silent intersection "
            f"(scope={checked_scope!r}): "
            f"missing_in_candidate_count={len(missing_in_candidate)} "
            f"(first={missing_in_candidate[:5]}), "
            f"extra_in_candidate_count={len(extra_in_candidate)} "
            f"(first={extra_in_candidate[:5]})."
        )

    matched_pairs: list[dict[str, Any]] = []
    altloc_switch_count = 0
    for k5 in sorted(ref_by_5key.keys()):
        ref_atom = ref_by_5key[k5]
        cand_atom = cand_by_5key[k5]
        if checked_require_element and ref_atom["element"] != cand_atom["element"]:
            raise ValueError(
                f"Heavy-atom element mismatch at {format_heavy_atom_5key(k5)}: "
                f"reference element={ref_atom['element']!r} vs "
                f"candidate element={cand_atom['element']!r}."
            )
        if ref_atom["selected_altloc"] != cand_atom["selected_altloc"]:
            altloc_switch_count += 1
        matched_pairs.append(
            {
                "comparison_key_5": list(k5),
                "element": ref_atom["element"],
                "reference_selected_inventory_key_7": list(
                    ref_atom["selected_inventory_key_7"]
                ),
                "candidate_selected_inventory_key_7": list(
                    cand_atom["selected_inventory_key_7"]
                ),
                "reference_selected_altloc": ref_atom["selected_altloc"],
                "candidate_selected_altloc": cand_atom["selected_altloc"],
                "reference_selection_reason": ref_atom["selection_reason"],
                "candidate_selection_reason": cand_atom["selection_reason"],
            }
        )

    ref_solvent_set = {
        validate_heavy_atom_5key(k, field_name="reference.solvent_primary_5keys[]")
        for k in verified_ref["solvent_primary_5keys"]
    }
    cand_solvent_set = {
        validate_heavy_atom_5key(k, field_name="candidate.solvent_primary_5keys[]")
        for k in verified_cand["solvent_primary_5keys"]
    }
    retained_solvent_5keys = [
        list(k) for k in sorted(ref_solvent_set & cand_solvent_set)
    ]
    removed_solvent_5keys = [
        list(k) for k in sorted(ref_solvent_set - cand_solvent_set)
    ]
    added_solvent_5keys = [
        list(k) for k in sorted(cand_solvent_set - ref_solvent_set)
    ]
    solvent_inventory_identical = (
        len(removed_solvent_5keys) == 0 and len(added_solvent_5keys) == 0
    )
    if not checked_allow_solvent_changes and not solvent_inventory_identical:
        raise ValueError(
            f"Solvent heavy-atom inventory changed while "
            f"allow_solvent_inventory_changes=False: "
            f"removed_solvent_count={len(removed_solvent_5keys)}, "
            f"added_solvent_count={len(added_solvent_5keys)}."
        )

    matched_5keys_list = [list(k) for k in sorted(ref_by_5key.keys())]
    matched_5keys_sha = _heavy_atom_5key_list_digest(matched_5keys_list)

    receipt_payload: dict[str, Any] = {
        "schema": HEAVY_ATOM_POPULATION_BIJECTION_RECEIPT_SCHEMA,
        "verification_status": (
            "verified_result_free_heavy_atom_5key_population_bijection"
        ),
        "conformer_policy_id": HEAVY_ATOM_CONFORMER_POLICY_ID,
        "target_task_ids": list(HEAVY_ATOM_COMPARISON_TARGET_TASK_IDS),
        "population_scope": checked_scope,
        "bound_model_num": verified_ref["bound_model_num"],
        "multi_model_handling_policy": checked_mm_policy,
        "key_list_digest_wrapper_key": HEAVY_ATOM_5KEY_LIST_DIGEST_WRAPPER_KEY,
        "reference_parent_model_sha256": verified_ref["parent_model_sha256"],
        "candidate_parent_model_sha256": verified_cand["parent_model_sha256"],
        "reference_inventory_sha256": verified_ref["inventory_sha256"],
        "candidate_inventory_sha256": verified_cand["inventory_sha256"],
        "reference_projection_receipt_sha256": verified_ref[
            "projection_receipt_sha256"
        ],
        "candidate_projection_receipt_sha256": verified_cand[
            "projection_receipt_sha256"
        ],
        "reference_parent_bytes_verified": True,
        "candidate_parent_bytes_verified": True,
        "silent_intersection_forbidden": True,
        "bijection_verified": True,
        "element_match_verified": checked_require_element,
        "residue_coherent_altloc_policy_status": (
            RESIDUE_COHERENT_ALTLOC_POLICY_STATUS_UNASSESSED
        ),
        "residue_conformer_coherence_verified": False,
        "trial_coordinate_rmsd_computed": False,
        "native_execution_verified": False,
        "counts": {
            "matched_compared_heavy_atoms": len(matched_5keys_list),
            "missing_in_candidate_heavy_atoms": 0,
            "extra_in_candidate_heavy_atoms": 0,
            "primary_altloc_switches_between_reference_and_candidate": (
                altloc_switch_count
            ),
            "reference_excluded_hydrogen_atoms": verified_ref["counts"][
                "bound_model_excluded_hydrogen_atoms"
            ],
            "candidate_excluded_hydrogen_atoms": verified_cand["counts"][
                "bound_model_excluded_hydrogen_atoms"
            ],
            "reference_discarded_secondary_heavy_atoms": verified_ref["counts"][
                "discarded_secondary_heavy_atoms"
            ],
            "candidate_discarded_secondary_heavy_atoms": verified_cand["counts"][
                "discarded_secondary_heavy_atoms"
            ],
            "retained_solvent_primary_heavy_atoms": len(retained_solvent_5keys),
            "removed_solvent_primary_heavy_atoms": len(removed_solvent_5keys),
            "added_solvent_primary_heavy_atoms": len(added_solvent_5keys),
        },
        "matched_compared_heavy_atom_5keys": matched_5keys_list,
        "matched_compared_heavy_atom_5keys_sha256": matched_5keys_sha,
        "matched_atom_pair_manifest": matched_pairs,
        "solvent_inventory_diff": {
            "allow_solvent_inventory_changes": checked_allow_solvent_changes,
            "solvent_inventory_identical": solvent_inventory_identical,
            "retained_solvent_5keys": retained_solvent_5keys,
            "retained_solvent_5keys_sha256": _heavy_atom_5key_list_digest(
                retained_solvent_5keys
            ),
            "removed_solvent_5keys": removed_solvent_5keys,
            "removed_solvent_5keys_sha256": _heavy_atom_5key_list_digest(
                removed_solvent_5keys
            ),
            "added_solvent_5keys": added_solvent_5keys,
            "added_solvent_5keys_sha256": _heavy_atom_5key_list_digest(
                added_solvent_5keys
            ),
        },
    }
    stamped = stamp_result_free_receipt(receipt_payload)
    stamped["bijection_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


# ---------------------------------------------------------------------------
# Task 2021 / Task 1579 Item 4 — Dual T05, Covalent CDL vs Gemmi rmsz, and
# Suspended flip_conflict Contracts (U07 items 2, 3, 5)
# ---------------------------------------------------------------------------

T05_AND_COVALENT_GEOMETRY_CONTRACT_SCHEMA = (
    "phenix_stage3_t05_and_covalent_geometry_evaluator_contract_v1"
)
T05_AND_COVALENT_GEOMETRY_VERIFY_RECEIPT_SCHEMA = (
    "phenix_stage3_t05_and_covalent_geometry_verification_receipt_v1"
)

T05_BRANCH_STANDARDIZED_REDUCE_PROBE = "standardized_reduce_nuclear_noflip_probe"
T05_BRANCH_AS_OUTPUT_COORDINATES = "as_output_coordinates"
REQUIRED_T05_BRANCH_IDS: tuple[str, str] = (
    T05_BRANCH_STANDARDIZED_REDUCE_PROBE,
    T05_BRANCH_AS_OUTPUT_COORDINATES,
)

REDUCE_TOOL_NAME = "reduce"
REDUCE_PINNED_VERSION = "4.16.250520"
REDUCE_PINNED_FLAGS: tuple[str, str] = ("-Nuclear", "-NOFLIP")

PROBE_TOOL_NAME = "probe"
PROBE_PINNED_VERSION = "2.26.021123"

T05_HYDROGEN_REGIME_STANDARDIZED = "standardized_reduce_nuclear_noflip"
T05_HYDROGEN_REGIME_AS_OUTPUT = "as_output_unmodified"

T05_CLASSIFIER_SCOPE_STANDARDIZED_NON_WATER = (
    "all_non_water_atoms_with_standardized_nuclear_h"
)
T05_CLASSIFIER_SCOPE_AS_OUTPUT_NON_WATER = "all_non_water_atoms_as_output"
RECOGNIZED_T05_NON_WATER_CLASSIFIER_SCOPES: tuple[str, str] = (
    T05_CLASSIFIER_SCOPE_STANDARDIZED_NON_WATER,
    T05_CLASSIFIER_SCOPE_AS_OUTPUT_NON_WATER,
)

T05_TRANSFORMATION_LINEAGE_STATUS_HASH_ONLY = (
    "declared_precursor_hash_lineage_only_not_reduce_execution_proof"
)
T05_TRANSFORMATION_LINEAGE_STATUS_HEAVY_INVARIANT_VERIFIED = (
    "declared_precursor_hash_and_heavy_atom_invariance_verified_not_reduce_execution_proof"
)

T05_CHANGED_PIPELINE_POLICY_STATE = "not_evaluable"
T05_CHANGED_PIPELINE_EVIDENCE_STATE = "unmeasured"
T05_CROSS_PIPELINE_EQUIVALENCE_CLAIMED = False
T05_CROSS_DICTIONARY_EQUIVALENCE_CLAIMED = False
T05_CLASHSCORE_FORMULA = "1000 * bad_overlap_count / contact_atom_denominator"

COVALENT_CHANNEL_PHENIX_CDL = "phenix_model_statistics_cdl"
COVALENT_CHANNEL_GEMMI_CLIBD_MON = "gemmi_rmsz_clibd_mon"
REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS: tuple[str, str] = (
    COVALENT_CHANNEL_PHENIX_CDL,
    COVALENT_CHANNEL_GEMMI_CLIBD_MON,
)

RESTRAINT_LIBRARY_CDL = "CDL"
RESTRAINT_LIBRARY_CLIBD_MON = "$CLIBD_MON"

STRUCTURAL_CRITERIA_BOND_RMSD_ID = "T05_bond_length_rmsd"
PHENIX_CDL_BOND_RMSD_SOURCE_FIELD = "covalent geometry : bond"
PHENIX_CDL_ANGLE_RMSD_SOURCE_FIELD = "covalent geometry : angle"
PHENIX_FORBIDDEN_HEADLINE_BOND_SOURCE_FIELD = "Bond:"
GEMMI_CLIBD_MON_BOND_RMSD_SOURCE_FIELD = "Model rmsD: bond"
GEMMI_CLIBD_MON_ANGLE_RMSD_SOURCE_FIELD = "Model rmsD: angle"
GEMMI_CLIBD_MON_BOND_RMSZ_SOURCE_FIELD = "Model rmsZ: bond"
GEMMI_CLIBD_MON_ANGLE_RMSZ_SOURCE_FIELD = "Model rmsZ: angle"
UNESTABLISHED_PHENIX_RMSZ_SOURCE_FIELD = (
    "unassessed_pending_u10_rmsz_producer_selection"
)

U10_RMSZ_PRODUCER_BINDING_NOT_APPLICABLE_RMSD = "not_applicable_rmsd_readout"
U10_RMSZ_PRODUCER_BINDING_UNRESOLVED = "unresolved_u10_producer_selection"

REQUIRED_COVALENT_CHANNEL_METRIC_NAMES: tuple[str, ...] = ("bond_rmsd",)
REQUIRED_COVALENT_RMSZ_METRIC_NAMES: tuple[str, str] = (
    "bond_rmsz",
    "angle_rmsz",
)

ALLOWED_COVALENT_METRIC_SPECS: dict[str, dict[str, Any]] = {
    "bond_rmsd": {
        "metric_name": "bond_rmsd",
        "metric_family": "rmsd",
        "unit": "angstrom",
        "geometry_class": "bond",
        "structural_criteria_id": STRUCTURAL_CRITERIA_BOND_RMSD_ID,
        "u10_rmsz_producer_binding_status": (
            U10_RMSZ_PRODUCER_BINDING_NOT_APPLICABLE_RMSD
        ),
    },
    "angle_rmsd": {
        "metric_name": "angle_rmsd",
        "metric_family": "rmsd",
        "unit": "degree",
        "geometry_class": "angle",
        "structural_criteria_id": None,
        "u10_rmsz_producer_binding_status": (
            U10_RMSZ_PRODUCER_BINDING_NOT_APPLICABLE_RMSD
        ),
    },
    "bond_rmsz": {
        "metric_name": "bond_rmsz",
        "metric_family": "rmsz",
        "unit": "rmsz",
        "geometry_class": "bond",
        "structural_criteria_id": None,
        "u10_rmsz_producer_binding_status": U10_RMSZ_PRODUCER_BINDING_UNRESOLVED,
    },
    "angle_rmsz": {
        "metric_name": "angle_rmsz",
        "metric_family": "rmsz",
        "unit": "rmsz",
        "geometry_class": "angle",
        "structural_criteria_id": None,
        "u10_rmsz_producer_binding_status": U10_RMSZ_PRODUCER_BINDING_UNRESOLVED,
    },
}

CHANNEL_ALLOWED_METRIC_SOURCE_FIELDS: dict[str, dict[str, str]] = {
    COVALENT_CHANNEL_PHENIX_CDL: {
        "bond_rmsd": PHENIX_CDL_BOND_RMSD_SOURCE_FIELD,
        "angle_rmsd": PHENIX_CDL_ANGLE_RMSD_SOURCE_FIELD,
        "bond_rmsz": UNESTABLISHED_PHENIX_RMSZ_SOURCE_FIELD,
        "angle_rmsz": UNESTABLISHED_PHENIX_RMSZ_SOURCE_FIELD,
    },
    COVALENT_CHANNEL_GEMMI_CLIBD_MON: {
        "bond_rmsd": GEMMI_CLIBD_MON_BOND_RMSD_SOURCE_FIELD,
        "angle_rmsd": GEMMI_CLIBD_MON_ANGLE_RMSD_SOURCE_FIELD,
        "bond_rmsz": GEMMI_CLIBD_MON_BOND_RMSZ_SOURCE_FIELD,
        "angle_rmsz": GEMMI_CLIBD_MON_ANGLE_RMSZ_SOURCE_FIELD,
    },
}

COVALENT_GEOMETRY_CHANNEL_SPECS: dict[str, dict[str, Any]] = {
    COVALENT_CHANNEL_PHENIX_CDL: {
        "channel_id": COVALENT_CHANNEL_PHENIX_CDL,
        "tool_family": "phenix.model_statistics",
        "oracle_family": "cctbx_phenix",
        "restraint_library_id": RESTRAINT_LIBRARY_CDL,
        "restraint_library_kind": "conformation_dependent_library",
        "approved_bond_rmsd_source_field": PHENIX_CDL_BOND_RMSD_SOURCE_FIELD,
        "u10_rmsz_producer_support_status": (
            "unresolved_not_established_in_structural_criteria_485_505"
        ),
        "default_reported_metric_specs": [
            {
                **ALLOWED_COVALENT_METRIC_SPECS["bond_rmsd"],
                "source_field": PHENIX_CDL_BOND_RMSD_SOURCE_FIELD,
            },
        ],
    },
    COVALENT_CHANNEL_GEMMI_CLIBD_MON: {
        "channel_id": COVALENT_CHANNEL_GEMMI_CLIBD_MON,
        "tool_family": "gemmi_rmsz",
        "oracle_family": "gemmi_independent_cross_check",
        "restraint_library_id": RESTRAINT_LIBRARY_CLIBD_MON,
        "restraint_library_kind": "static_ccp4_monomer_library",
        "approved_bond_rmsd_source_field": (
            GEMMI_CLIBD_MON_BOND_RMSD_SOURCE_FIELD
        ),
        "u10_rmsz_producer_support_status": (
            "prints_separate_rmsz_and_rmsd_lines_u10_producer_selection_unresolved"
        ),
        "default_reported_metric_specs": [
            {
                **ALLOWED_COVALENT_METRIC_SPECS["bond_rmsd"],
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
        ],
    },
}

FLIP_CONFLICT_CRITERION_ID = "T14_asn_gln_his_flip_set_conflicts"
FLIP_CONFLICT_SHORT_ID = "flip_conflict"
FLIP_CONFLICT_POLICY_STATE = "suspended"
FLIP_CONFLICT_EVIDENCE_STATE = "producer_mismatch"
FLIP_CONFLICT_GRADEABLE = False

U10_STAGE2_STAGE3_GEOMETRY_PRODUCER_SELECTION_STATUS = "unassessed"
TRIAL_GEOMETRY_OUTCOMES_COMPUTED = False

_FORBIDDEN_T05_COVALENT_TRUE_CLAIMS: tuple[str, ...] = (
    "cross_pipeline_equivalence_claimed",
    "cross_dictionary_equivalence_claimed",
    "cross_library_averaging_allowed",
    "rmsd_rmsz_conflation_allowed",
    "rmsd_equivalent_to_rmsz",
    "flip_conflict_gradeable",
    "trial_geometry_outcomes_computed",
    "native_execution_verified",
    "transformation_execution_verified",
    "reduce_execution_proven_by_hashes",
)

_ALLOWED_T05_BRANCH_KEYS: frozenset[str] = frozenset(
    {
        "branch_id",
        "input_coordinate_sha256",
        "input_coordinate_bytes",
        "input_coordinate_bytes_verified",
        "precursor_coordinate_sha256",
        "transformation_input_coordinate_sha256",
        "reprotonation_input_coordinate_sha256",
        "transformation_output_coordinate_sha256",
        "reprotonation_output_coordinate_sha256",
        "transformation_lineage_status",
        "transformation_execution_verified",
        "reduce_execution_proven_by_hashes",
        "reprotonation_applied",
        "reprotonation_tool",
        "reprotonation_version",
        "reprotonation_flags",
        "contact_tool",
        "contact_tool_version",
        "contact_flags",
        "restraint_dictionary_id",
        "restraint_dictionary_sha256",
        "atom_classifier_scope",
        "hydrogen_placement_regime",
        "contact_atom_denominator",
        "included_atom_count",
        "excluded_atom_count",
        "total_model_atom_count",
        "clashscore_normalization_formula",
        "changed_pipeline_policy_state",
        "changed_pipeline_evidence_state",
        "cross_pipeline_equivalence_claimed",
        "cross_dictionary_equivalence_claimed",
        "pass_criterion_bindings",
    }
)

_ALLOWED_COVALENT_METRIC_SPEC_KEYS: frozenset[str] = frozenset(
    {
        "metric_name",
        "metric_family",
        "unit",
        "geometry_class",
        "source_field",
        "structural_criteria_id",
        "u10_rmsz_producer_binding_status",
    }
)

_ALLOWED_COVALENT_CHANNEL_KEYS: frozenset[str] = frozenset(
    {
        "channel_id",
        "tool_family",
        "oracle_family",
        "tool_version",
        "restraint_library_id",
        "restraint_library_kind",
        "restraint_dictionary_id",
        "restraint_dictionary_sha256",
        "input_coordinate_sha256",
        "approved_bond_rmsd_source_field",
        "u10_rmsz_producer_support_status",
        "reported_metric_specs",
        "cross_library_averaging_allowed",
        "cross_dictionary_equivalence_claimed",
        "rmsd_rmsz_conflation_allowed",
        "rmsd_equivalent_to_rmsz",
        "pass_criterion_bindings",
    }
)

_ALLOWED_FLIP_CONFLICT_KEYS: frozenset[str] = frozenset(
    {
        "criterion_id",
        "short_id",
        "policy_state",
        "evidence_state",
        "gradeable",
        "pass_criterion_bindings",
        "suspension_issue_refs",
    }
)


def _assert_no_forged_t05_covalent_claims(
    payload: Mapping[str, Any],
    *,
    context: str,
) -> None:
    assert_no_forged_status_claims(payload, context=context)
    _assert_recursive_strict_false_claims(
        payload,
        forbidden_keys=_FORBIDDEN_T05_COVALENT_TRUE_CLAIMS,
        context=context,
    )


def _validate_flag_list(
    raw_flags: Any,
    *,
    field_name: str,
    allow_empty: bool,
) -> list[str]:
    if isinstance(raw_flags, (str, bytes, bytearray, Mapping)) or not isinstance(
        raw_flags, Sequence
    ):
        raise ValueError(
            f"{field_name} must be a sequence of flag strings, got {type(raw_flags).__name__}."
        )
    flags: list[str] = []
    for idx, item in enumerate(raw_flags):
        flag = validate_non_empty_str(item, field_name=f"{field_name}[{idx}]")
        if any(ch.isspace() for ch in flag):
            raise ValueError(
                f"{field_name}[{idx}]={flag!r} must not contain whitespace."
            )
        flags.append(flag)
    if not allow_empty and not flags:
        raise ValueError(f"{field_name} must be non-empty.")
    return flags


def _normalize_t05_branch_declaration(
    branch_id: str,
    raw_branch: Mapping[str, Any],
    *,
    external_coordinate_bytes: bytes | bytearray | memoryview | None = None,
) -> dict[str, Any]:
    context = f"t05_branches[{branch_id!r}]"
    if not isinstance(raw_branch, Mapping):
        raise ValueError(f"{context} must be a mapping.")
    _assert_no_forged_t05_covalent_claims(raw_branch, context=context)

    unknown_keys = sorted(set(raw_branch.keys()) - _ALLOWED_T05_BRANCH_KEYS)
    if unknown_keys:
        raise ValueError(f"{context} contains unknown keys: {unknown_keys}.")

    if "branch_id" in raw_branch:
        claimed_id = validate_non_empty_str(
            raw_branch.get("branch_id"),
            field_name=f"{context}.branch_id",
        )
        if claimed_id != branch_id:
            raise ValueError(
                f"{context}.branch_id ({claimed_id!r}) does not match {branch_id!r}."
            )

    coord_sha = validate_sha256(
        raw_branch.get("input_coordinate_sha256"),
        field_name=f"{context}.input_coordinate_sha256",
    )
    inline_bytes = raw_branch.get("input_coordinate_bytes")
    if inline_bytes is not None and external_coordinate_bytes is not None:
        if bytes(inline_bytes) != bytes(external_coordinate_bytes):
            raise ValueError(
                f"{context}.input_coordinate_bytes disagrees with supplied "
                f"external coordinate bytes for {branch_id!r}."
            )
    active_bytes = (
        external_coordinate_bytes
        if external_coordinate_bytes is not None
        else inline_bytes
    )
    coord_bytes_verified = False
    if active_bytes is not None:
        if not isinstance(active_bytes, (bytes, bytearray, memoryview)):
            raise ValueError(
                f"{context} coordinate bytes must be bytes-like, got {type(active_bytes).__name__}."
            )
        if len(bytes(active_bytes)) == 0:
            raise ValueError(f"{context} coordinate bytes must be non-empty.")
        actual_coord_sha = sha256_bytes(bytes(active_bytes))
        if actual_coord_sha != coord_sha:
            raise ValueError(
                f"{context}.input_coordinate_sha256 ({coord_sha}) does not match "
                f"supplied coordinate bytes SHA-256 ({actual_coord_sha})."
            )
        coord_bytes_verified = True
    if "input_coordinate_bytes_verified" in raw_branch:
        claimed_bytes_verified = validate_strict_bool(
            raw_branch.get("input_coordinate_bytes_verified"),
            field_name=f"{context}.input_coordinate_bytes_verified",
        )
        if claimed_bytes_verified and not coord_bytes_verified:
            raise ValueError(
                f"{context} claims input_coordinate_bytes_verified=True, "
                "but coordinate bytes were not supplied to verify input_coordinate_sha256."
            )
    if "clashscore_normalization_formula" in raw_branch:
        claimed_formula = validate_non_empty_str(
            raw_branch.get("clashscore_normalization_formula"),
            field_name=f"{context}.clashscore_normalization_formula",
        )
        if claimed_formula != T05_CLASHSCORE_FORMULA:
            raise ValueError(
                f"{context}.clashscore_normalization_formula must be "
                f"{T05_CLASHSCORE_FORMULA!r}, got {claimed_formula!r}."
            )

    reprot_applied = validate_strict_bool(
        raw_branch.get("reprotonation_applied"),
        field_name=f"{context}.reprotonation_applied",
    )
    contact_tool = validate_non_empty_str(
        raw_branch.get("contact_tool"),
        field_name=f"{context}.contact_tool",
    )
    if contact_tool != PROBE_TOOL_NAME:
        raise ValueError(
            f"{context}.contact_tool must be pinned to {PROBE_TOOL_NAME!r}, "
            f"got {contact_tool!r}."
        )
    contact_version = validate_non_empty_str(
        raw_branch.get("contact_tool_version"),
        field_name=f"{context}.contact_tool_version",
    )
    if contact_version != PROBE_PINNED_VERSION:
        raise ValueError(
            f"{context}.contact_tool_version must be pinned to "
            f"{PROBE_PINNED_VERSION!r}, got {contact_version!r}."
        )
    contact_flags = _validate_flag_list(
        raw_branch.get("contact_flags", ["-u", "-Explicit"]),
        field_name=f"{context}.contact_flags",
        allow_empty=False,
    )

    if branch_id == T05_BRANCH_STANDARDIZED_REDUCE_PROBE:
        if not reprot_applied:
            raise ValueError(
                f"{context}.reprotonation_applied must be True for "
                f"{T05_BRANCH_STANDARDIZED_REDUCE_PROBE!r}."
            )
        reprot_tool = validate_non_empty_str(
            raw_branch.get("reprotonation_tool"),
            field_name=f"{context}.reprotonation_tool",
        )
        if reprot_tool != REDUCE_TOOL_NAME:
            raise ValueError(
                f"{context}.reprotonation_tool must be pinned to "
                f"{REDUCE_TOOL_NAME!r}, got {reprot_tool!r}."
            )
        reprot_version = validate_non_empty_str(
            raw_branch.get("reprotonation_version"),
            field_name=f"{context}.reprotonation_version",
        )
        if reprot_version != REDUCE_PINNED_VERSION:
            raise ValueError(
                f"{context}.reprotonation_version must be pinned to "
                f"{REDUCE_PINNED_VERSION!r}, got {reprot_version!r}."
            )
        reprot_flags = _validate_flag_list(
            raw_branch.get("reprotonation_flags"),
            field_name=f"{context}.reprotonation_flags",
            allow_empty=False,
        )
        if tuple(reprot_flags) != REDUCE_PINNED_FLAGS:
            raise ValueError(
                f"{context}.reprotonation_flags must equal {list(REDUCE_PINNED_FLAGS)} "
                f"(exact U07 nuclear-distance no-flip pin), got {reprot_flags!r}."
            )

        trans_in_candidates: list[tuple[str, str]] = []
        for alias_key in (
            "transformation_input_coordinate_sha256",
            "reprotonation_input_coordinate_sha256",
            "precursor_coordinate_sha256",
        ):
            if alias_key in raw_branch and raw_branch[alias_key] is not None:
                trans_in_candidates.append(
                    (
                        alias_key,
                        validate_sha256(
                            raw_branch.get(alias_key),
                            field_name=f"{context}.{alias_key}",
                        ),
                    )
                )
        if not trans_in_candidates:
            raise ValueError(
                f"{context} requires explicit transformation_input_coordinate_sha256 "
                "(or reprotonation_input_coordinate_sha256 / precursor_coordinate_sha256) "
                "binding the standardized branch to the shared as-output precursor model."
            )
        distinct_trans_in = {val for _, val in trans_in_candidates}
        if len(distinct_trans_in) != 1:
            raise ValueError(
                f"{context} has contradictory precursor/transformation-input digests: "
                f"{trans_in_candidates}."
            )
        transformation_input_sha: str | None = trans_in_candidates[0][1]
        precursor_sha = transformation_input_sha

        for out_alias_key in (
            "transformation_output_coordinate_sha256",
            "reprotonation_output_coordinate_sha256",
        ):
            if (
                out_alias_key in raw_branch
                and raw_branch[out_alias_key] is not None
            ):
                claimed_out_sha = validate_sha256(
                    raw_branch.get(out_alias_key),
                    field_name=f"{context}.{out_alias_key}",
                )
                if claimed_out_sha != coord_sha:
                    raise ValueError(
                        f"{context}.{out_alias_key} ({claimed_out_sha}) must equal "
                        f"standardized branch input_coordinate_sha256 ({coord_sha})."
                    )
        transformation_output_sha: str | None = coord_sha
        expected_h_regime = T05_HYDROGEN_REGIME_STANDARDIZED
    elif branch_id == T05_BRANCH_AS_OUTPUT_COORDINATES:
        if reprot_applied:
            raise ValueError(
                f"{context}.reprotonation_applied must be False for "
                f"{T05_BRANCH_AS_OUTPUT_COORDINATES!r} (evaluated without re-protonation)."
            )
        if raw_branch.get("reprotonation_tool") is not None:
            raise ValueError(
                f"{context}.reprotonation_tool must be None for "
                f"{T05_BRANCH_AS_OUTPUT_COORDINATES!r}."
            )
        if raw_branch.get("reprotonation_version") is not None:
            raise ValueError(
                f"{context}.reprotonation_version must be None for "
                f"{T05_BRANCH_AS_OUTPUT_COORDINATES!r}."
            )
        raw_reprot_flags = raw_branch.get("reprotonation_flags", [])
        reprot_flags = _validate_flag_list(
            raw_reprot_flags,
            field_name=f"{context}.reprotonation_flags",
            allow_empty=True,
        )
        if reprot_flags:
            raise ValueError(
                f"{context}.reprotonation_flags must be empty [] for "
                f"{T05_BRANCH_AS_OUTPUT_COORDINATES!r}, got {reprot_flags!r}."
            )
        for forbidden_trans_key in (
            "transformation_input_coordinate_sha256",
            "reprotonation_input_coordinate_sha256",
            "transformation_output_coordinate_sha256",
            "reprotonation_output_coordinate_sha256",
        ):
            if raw_branch.get(forbidden_trans_key) is not None:
                raise ValueError(
                    f"{context}.{forbidden_trans_key} must be None for "
                    f"{T05_BRANCH_AS_OUTPUT_COORDINATES!r} (no re-protonation transformation)."
                )
        if (
            "precursor_coordinate_sha256" in raw_branch
            and raw_branch["precursor_coordinate_sha256"] is not None
        ):
            claimed_prec = validate_sha256(
                raw_branch.get("precursor_coordinate_sha256"),
                field_name=f"{context}.precursor_coordinate_sha256",
            )
            if claimed_prec != coord_sha:
                raise ValueError(
                    f"{context}.precursor_coordinate_sha256 ({claimed_prec}) "
                    f"must equal input_coordinate_sha256 ({coord_sha})."
                )
        precursor_sha = coord_sha
        transformation_input_sha = None
        transformation_output_sha = None
        reprot_tool = None
        reprot_version = None
        expected_h_regime = T05_HYDROGEN_REGIME_AS_OUTPUT
    else:
        raise ValueError(f"Unsupported T05 branch_id={branch_id!r}.")

    for false_exec_key in (
        "transformation_execution_verified",
        "reduce_execution_proven_by_hashes",
    ):
        if false_exec_key in raw_branch:
            val = validate_strict_bool(
                raw_branch.get(false_exec_key),
                field_name=f"{context}.{false_exec_key}",
            )
            if val is not False:
                raise ValueError(f"{context}.{false_exec_key} must be False.")

    h_regime = validate_non_empty_str(
        raw_branch.get("hydrogen_placement_regime", expected_h_regime),
        field_name=f"{context}.hydrogen_placement_regime",
    )
    if h_regime != expected_h_regime:
        raise ValueError(
            f"{context}.hydrogen_placement_regime must be {expected_h_regime!r}, "
            f"got {h_regime!r}."
        )

    dict_id = validate_non_empty_str(
        raw_branch.get("restraint_dictionary_id"),
        field_name=f"{context}.restraint_dictionary_id",
    )
    dict_sha = validate_sha256(
        raw_branch.get("restraint_dictionary_sha256"),
        field_name=f"{context}.restraint_dictionary_sha256",
    )
    classifier_scope = validate_non_empty_str(
        raw_branch.get("atom_classifier_scope"),
        field_name=f"{context}.atom_classifier_scope",
    )

    denom = validate_strict_int(
        raw_branch.get("contact_atom_denominator"),
        field_name=f"{context}.contact_atom_denominator",
    )
    if denom <= 0:
        raise ValueError(
            f"{context}.contact_atom_denominator must be a strictly positive integer "
            f"(>= 1) to prevent zero/negative clashscore denominator errors, got {denom}."
        )

    inc_cnt = raw_branch.get("included_atom_count")
    exc_cnt = raw_branch.get("excluded_atom_count")
    tot_cnt = raw_branch.get("total_model_atom_count")
    validated_inc: int | None = None
    validated_exc: int | None = None
    validated_tot: int | None = None
    if inc_cnt is not None or exc_cnt is not None or tot_cnt is not None:
        if inc_cnt is None or exc_cnt is None or tot_cnt is None:
            raise ValueError(
                f"{context} atom-accounting fields (included_atom_count, "
                "excluded_atom_count, total_model_atom_count) must all be supplied "
                "together when any is present."
            )
        validated_inc = validate_strict_int(
            inc_cnt,
            field_name=f"{context}.included_atom_count",
        )
        validated_exc = validate_strict_int(
            exc_cnt,
            field_name=f"{context}.excluded_atom_count",
        )
        validated_tot = validate_strict_int(
            tot_cnt,
            field_name=f"{context}.total_model_atom_count",
        )
        if validated_inc != denom:
            raise ValueError(
                f"{context}.included_atom_count ({validated_inc}) must equal "
                f"contact_atom_denominator ({denom})."
            )
        if validated_exc < 0 or validated_tot <= 0:
            raise ValueError(
                f"{context} atom counts must satisfy excluded_atom_count >= 0 "
                "and total_model_atom_count > 0."
            )
        if validated_inc + validated_exc != validated_tot:
            raise ValueError(
                f"{context} atom accounting mismatch: included_atom_count "
                f"({validated_inc}) + excluded_atom_count ({validated_exc}) != "
                f"total_model_atom_count ({validated_tot})."
            )

    if coord_bytes_verified and active_bytes is not None:
        try:
            branch_inv = derive_parent_atom_inventory_from_pdb_bytes(
                bytes(active_bytes),
                model_format="pdb",
                expected_parent_model_sha256=coord_sha,
            )
        except ValueError as exc:
            raise ValueError(
                f"{context} coordinate bytes failed PDB atom-inventory validation: {exc}"
            ) from exc
        actual_total_atoms = int(branch_inv["atom_count"])
        actual_water_atoms = sum(
            1
            for atom in branch_inv["atoms"]
            if bool(atom.get("is_water"))
            or str(atom.get("resname", "")) in WATER_RESNAMES
        )
        actual_non_water_atoms = actual_total_atoms - actual_water_atoms

        if validated_tot is not None and validated_tot != actual_total_atoms:
            raise ValueError(
                f"{context}.total_model_atom_count ({validated_tot}) does not match "
                f"supplied coordinate PDB inventory atom_count ({actual_total_atoms})."
            )
        if classifier_scope in RECOGNIZED_T05_NON_WATER_CLASSIFIER_SCOPES:
            if denom != actual_non_water_atoms:
                raise ValueError(
                    f"{context}.contact_atom_denominator ({denom}) does not match "
                    f"supplied coordinate non-water atom count ({actual_non_water_atoms}) "
                    f"for atom_classifier_scope={classifier_scope!r} "
                    f"(total_atoms={actual_total_atoms}, water_atoms={actual_water_atoms})."
                )
            if validated_inc is not None and validated_inc != actual_non_water_atoms:
                raise ValueError(
                    f"{context}.included_atom_count ({validated_inc}) does not match "
                    f"supplied coordinate non-water atom count ({actual_non_water_atoms}) "
                    f"for atom_classifier_scope={classifier_scope!r}."
                )
            if validated_exc is not None and validated_exc != actual_water_atoms:
                raise ValueError(
                    f"{context}.excluded_atom_count ({validated_exc}) does not match "
                    f"supplied coordinate water atom count ({actual_water_atoms}) "
                    f"for atom_classifier_scope={classifier_scope!r}."
                )

    policy_state = validate_non_empty_str(
        raw_branch.get(
            "changed_pipeline_policy_state",
            T05_CHANGED_PIPELINE_POLICY_STATE,
        ),
        field_name=f"{context}.changed_pipeline_policy_state",
    )
    if policy_state != T05_CHANGED_PIPELINE_POLICY_STATE:
        raise ValueError(
            f"{context}.changed_pipeline_policy_state must be "
            f"{T05_CHANGED_PIPELINE_POLICY_STATE!r} (#798 / #799 / #790), "
            f"got {policy_state!r}."
        )
    evidence_state = validate_non_empty_str(
        raw_branch.get(
            "changed_pipeline_evidence_state",
            T05_CHANGED_PIPELINE_EVIDENCE_STATE,
        ),
        field_name=f"{context}.changed_pipeline_evidence_state",
    )
    if evidence_state != T05_CHANGED_PIPELINE_EVIDENCE_STATE:
        raise ValueError(
            f"{context}.changed_pipeline_evidence_state must be "
            f"{T05_CHANGED_PIPELINE_EVIDENCE_STATE!r} (#798 / #799 / #790), "
            f"got {evidence_state!r}."
        )
    cross_pipe = validate_strict_bool(
        raw_branch.get("cross_pipeline_equivalence_claimed", False),
        field_name=f"{context}.cross_pipeline_equivalence_claimed",
    )
    if cross_pipe is not False:
        raise ValueError(
            f"{context}.cross_pipeline_equivalence_claimed must be False."
        )
    cross_dict = validate_strict_bool(
        raw_branch.get("cross_dictionary_equivalence_claimed", False),
        field_name=f"{context}.cross_dictionary_equivalence_claimed",
    )
    if cross_dict is not False:
        raise ValueError(
            f"{context}.cross_dictionary_equivalence_claimed must be False."
        )
    raw_bindings = raw_branch.get("pass_criterion_bindings", [])
    if not isinstance(raw_bindings, Sequence) or isinstance(
        raw_bindings, (str, bytes, bytearray, Mapping)
    ):
        raise ValueError(f"{context}.pass_criterion_bindings must be a list/sequence.")
    if len(raw_bindings) != 0:
        raise ValueError(
            f"{context}.pass_criterion_bindings must be empty [] under U07 "
            f"(changed_pipeline clashscore has no registry-bound pass verdict), "
            f"got {list(raw_bindings)!r}."
        )

    return {
        "branch_id": branch_id,
        "input_coordinate_sha256": coord_sha,
        "input_coordinate_bytes_verified": coord_bytes_verified,
        "precursor_coordinate_sha256": precursor_sha,
        "transformation_input_coordinate_sha256": transformation_input_sha,
        "transformation_output_coordinate_sha256": transformation_output_sha,
        "transformation_execution_verified": False,
        "reduce_execution_proven_by_hashes": False,
        "reprotonation_applied": reprot_applied,
        "reprotonation_tool": reprot_tool,
        "reprotonation_version": reprot_version,
        "reprotonation_flags": reprot_flags,
        "contact_tool": contact_tool,
        "contact_tool_version": contact_version,
        "contact_flags": contact_flags,
        "restraint_dictionary_id": dict_id,
        "restraint_dictionary_sha256": dict_sha,
        "atom_classifier_scope": classifier_scope,
        "hydrogen_placement_regime": h_regime,
        "contact_atom_denominator": denom,
        "included_atom_count": validated_inc,
        "excluded_atom_count": validated_exc,
        "total_model_atom_count": validated_tot,
        "clashscore_normalization_formula": T05_CLASHSCORE_FORMULA,
        "changed_pipeline_policy_state": T05_CHANGED_PIPELINE_POLICY_STATE,
        "changed_pipeline_evidence_state": T05_CHANGED_PIPELINE_EVIDENCE_STATE,
        "cross_pipeline_equivalence_claimed": False,
        "cross_dictionary_equivalence_claimed": False,
        "pass_criterion_bindings": [],
    }


def _verify_t05_heavy_atom_precursor_invariance_from_bytes(
    *,
    as_output_bytes: bytes,
    standardized_bytes: bytes,
) -> None:
    """Verify that ``standardized_bytes`` preserves the exact non-hydrogen 7-key heavy-atom records of ``as_output_bytes``.

    Under ``reduce -Nuclear -NOFLIP``, only hydrogen/deuterium atoms are added or
    rebuilt; heavy-atom identities, coordinates, occupancies, B-factors, and record
    types of the precursor ``as_output_coordinates`` model must remain invariant.
    """
    as_out_inv = derive_parent_atom_inventory_from_pdb_bytes(
        as_output_bytes,
        model_format="pdb",
    )
    std_inv = derive_parent_atom_inventory_from_pdb_bytes(
        standardized_bytes,
        model_format="pdb",
    )
    as_out_heavy = {
        validate_atom_identity_key(a, field_name="as_output.atom"): a
        for a in as_out_inv["atoms"]
        if not a["is_hydrogen"]
    }
    std_heavy = {
        validate_atom_identity_key(a, field_name="standardized.atom"): a
        for a in std_inv["atoms"]
        if not a["is_hydrogen"]
    }
    missing_heavy = sorted(set(as_out_heavy.keys()) - set(std_heavy.keys()))
    extra_heavy = sorted(set(std_heavy.keys()) - set(as_out_heavy.keys()))
    if missing_heavy or extra_heavy:
        raise ValueError(
            f"Dual T05 branches do not share the same heavy-atom precursor model "
            f"under reduce -Nuclear -NOFLIP: missing_heavy_count={len(missing_heavy)} "
            f"(first={missing_heavy[:5]}), extra_heavy_count={len(extra_heavy)} "
            f"(first={extra_heavy[:5]})."
        )
    for k7 in sorted(as_out_heavy.keys()):
        if as_out_heavy[k7] != std_heavy[k7]:
            raise ValueError(
                f"Dual T05 branches have modified heavy-atom attributes at 7-key {k7} "
                f"between as_output_coordinates ({as_out_heavy[k7]}) and "
                f"standardized_reduce_nuclear_noflip_probe ({std_heavy[k7]}); "
                "reduce -Nuclear -NOFLIP cannot mutate heavy-atom coordinates."
            )


def _normalize_t05_branches_collection(
    t05_branches: Any,
    *,
    standardized_coordinate_bytes: bytes | bytearray | memoryview | None = None,
    as_output_coordinate_bytes: bytes | bytearray | memoryview | None = None,
) -> tuple[list[dict[str, Any]], bool]:
    by_id: dict[str, Mapping[str, Any]] = {}
    if isinstance(t05_branches, Mapping):
        for raw_key, val in t05_branches.items():
            bid = validate_non_empty_str(raw_key, field_name="t05_branches key")
            if bid not in REQUIRED_T05_BRANCH_IDS:
                raise ValueError(
                    f"Unknown T05 branch_id={bid!r}; required branches are "
                    f"{list(REQUIRED_T05_BRANCH_IDS)}."
                )
            by_id[bid] = val
    elif isinstance(t05_branches, Sequence) and not isinstance(
        t05_branches, (str, bytes, bytearray)
    ):
        for idx, item in enumerate(t05_branches):
            if not isinstance(item, Mapping):
                raise ValueError(
                    f"t05_branches[{idx}] must be a mapping, got {type(item).__name__}."
                )
            bid = validate_non_empty_str(
                item.get("branch_id"),
                field_name=f"t05_branches[{idx}].branch_id",
            )
            if bid not in REQUIRED_T05_BRANCH_IDS:
                raise ValueError(
                    f"Unknown T05 branch_id={bid!r} at t05_branches[{idx}]; "
                    f"required branches are {list(REQUIRED_T05_BRANCH_IDS)}."
                )
            if bid in by_id:
                raise ValueError(f"Duplicate T05 branch_id={bid!r} in t05_branches.")
            by_id[bid] = item
    else:
        raise ValueError(
            "t05_branches must be a mapping or sequence of the two required U07 T05 branches."
        )

    missing_branches = [
        bid for bid in REQUIRED_T05_BRANCH_IDS if bid not in by_id
    ]
    if missing_branches:
        raise ValueError(
            f"Dual T05 readout contract requires both branches "
            f"{list(REQUIRED_T05_BRANCH_IDS)}; missing {missing_branches}."
        )

    bytes_by_branch: dict[str, bytes | bytearray | memoryview | None] = {
        T05_BRANCH_STANDARDIZED_REDUCE_PROBE: standardized_coordinate_bytes,
        T05_BRANCH_AS_OUTPUT_COORDINATES: as_output_coordinate_bytes,
    }
    normalized = [
        _normalize_t05_branch_declaration(
            bid,
            by_id[bid],
            external_coordinate_bytes=bytes_by_branch[bid],
        )
        for bid in REQUIRED_T05_BRANCH_IDS
    ]
    std_branch = normalized[0]
    as_out_branch = normalized[1]
    if (
        std_branch["transformation_input_coordinate_sha256"]
        != as_out_branch["input_coordinate_sha256"]
    ):
        raise ValueError(
            f"Dual T05 branches must share one precursor model: "
            f"{T05_BRANCH_STANDARDIZED_REDUCE_PROBE}.transformation_input_coordinate_sha256 "
            f"({std_branch['transformation_input_coordinate_sha256']}) does not equal "
            f"{T05_BRANCH_AS_OUTPUT_COORDINATES}.input_coordinate_sha256 "
            f"({as_out_branch['input_coordinate_sha256']})."
        )

    std_active_bytes = (
        standardized_coordinate_bytes
        if standardized_coordinate_bytes is not None
        else by_id[T05_BRANCH_STANDARDIZED_REDUCE_PROBE].get(
            "input_coordinate_bytes"
        )
    )
    as_out_active_bytes = (
        as_output_coordinate_bytes
        if as_output_coordinate_bytes is not None
        else by_id[T05_BRANCH_AS_OUTPUT_COORDINATES].get(
            "input_coordinate_bytes"
        )
    )
    heavy_invariance_verified = False
    if std_active_bytes is not None and as_out_active_bytes is not None:
        _verify_t05_heavy_atom_precursor_invariance_from_bytes(
            as_output_bytes=bytes(as_out_active_bytes),
            standardized_bytes=bytes(std_active_bytes),
        )
        heavy_invariance_verified = True

    return (normalized, heavy_invariance_verified)


def _normalize_covalent_metric_specs(
    raw_specs: Any,
    *,
    context: str,
    channel_id: str | None = None,
    require_bond_rmsd: bool = True,
) -> list[dict[str, Any]]:
    if isinstance(raw_specs, Mapping):
        spec_items: list[Mapping[str, Any]] = []
        for raw_key, m_val in raw_specs.items():
            m_key = validate_non_empty_str(
                raw_key,
                field_name=f"{context}.reported_metric_specs key",
            )
            if not isinstance(m_val, Mapping):
                raise ValueError(
                    f"{context}.reported_metric_specs[{m_key!r}] must be a mapping."
                )
            if "metric_name" in m_val and m_val["metric_name"] != m_key:
                raise ValueError(
                    f"{context}.reported_metric_specs mapping key {m_key!r} "
                    f"contradicts embedded metric_name {m_val['metric_name']!r}."
                )
            merged = dict(m_val)
            merged["metric_name"] = m_key
            spec_items.append(merged)
    elif isinstance(raw_specs, Sequence) and not isinstance(
        raw_specs, (str, bytes, bytearray)
    ):
        spec_items = list(raw_specs)
    else:
        raise ValueError(
            f"{context}.reported_metric_specs must be a sequence or mapping of metric specs."
        )

    if not spec_items:
        raise ValueError(f"{context}.reported_metric_specs must be non-empty.")

    by_name: dict[str, dict[str, Any]] = {}
    for idx, item in enumerate(spec_items):
        if not isinstance(item, Mapping):
            raise ValueError(
                f"{context}.reported_metric_specs[{idx}] must be a mapping."
            )
        unknown_keys = sorted(
            set(item.keys()) - _ALLOWED_COVALENT_METRIC_SPEC_KEYS
        )
        if unknown_keys:
            raise ValueError(
                f"{context}.reported_metric_specs[{idx}] contains unknown "
                f"descriptor keys: {unknown_keys}."
            )
        m_name = validate_non_empty_str(
            item.get("metric_name"),
            field_name=f"{context}.reported_metric_specs[{idx}].metric_name",
        )
        if m_name not in ALLOWED_COVALENT_METRIC_SPECS:
            raise ValueError(
                f"{context}.reported_metric_specs[{idx}].metric_name={m_name!r} "
                f"is not in {sorted(ALLOWED_COVALENT_METRIC_SPECS.keys())}."
            )
        if m_name in by_name:
            raise ValueError(
                f"Duplicate metric_name={m_name!r} in {context}.reported_metric_specs."
            )
        expected = ALLOWED_COVALENT_METRIC_SPECS[m_name]
        m_family = validate_non_empty_str(
            item.get("metric_family"),
            field_name=f"{context}.reported_metric_specs[{m_name!r}].metric_family",
        )
        m_unit = validate_non_empty_str(
            item.get("unit"),
            field_name=f"{context}.reported_metric_specs[{m_name!r}].unit",
        )
        g_class = validate_non_empty_str(
            item.get("geometry_class", expected["geometry_class"]),
            field_name=f"{context}.reported_metric_specs[{m_name!r}].geometry_class",
        )
        if (
            m_family != expected["metric_family"]
            or m_unit != expected["unit"]
            or g_class != expected["geometry_class"]
        ):
            raise ValueError(
                f"RMSD/RMSZ metric conflation or unit mismatch in "
                f"{context}.reported_metric_specs[{m_name!r}]: expected "
                f"metric_family={expected['metric_family']!r}, unit={expected['unit']!r}, "
                f"geometry_class={expected['geometry_class']!r}; got "
                f"metric_family={m_family!r}, unit={m_unit!r}, geometry_class={g_class!r}."
            )

        expected_crit_id = expected["structural_criteria_id"]
        if (
            "structural_criteria_id" in item
            and item["structural_criteria_id"] != expected_crit_id
        ):
            raise ValueError(
                f"{context}.reported_metric_specs[{m_name!r}].structural_criteria_id "
                f"must be {expected_crit_id!r}, got {item['structural_criteria_id']!r}."
            )

        expected_u10_status = expected["u10_rmsz_producer_binding_status"]
        if (
            "u10_rmsz_producer_binding_status" in item
            and item["u10_rmsz_producer_binding_status"] != expected_u10_status
        ):
            raise ValueError(
                f"{context}.reported_metric_specs[{m_name!r}]."
                f"u10_rmsz_producer_binding_status must be {expected_u10_status!r}, "
                f"got {item['u10_rmsz_producer_binding_status']!r}."
            )

        if channel_id is not None:
            expected_source_field = CHANNEL_ALLOWED_METRIC_SOURCE_FIELDS[
                channel_id
            ][m_name]
            if "source_field" in item and item["source_field"] is not None:
                supplied_sf = validate_non_empty_str(
                    item.get("source_field"),
                    field_name=f"{context}.reported_metric_specs[{m_name!r}].source_field",
                )
                if supplied_sf != expected_source_field:
                    raise ValueError(
                        f"{context}.reported_metric_specs[{m_name!r}].source_field "
                        f"must be {expected_source_field!r} for channel {channel_id!r} "
                        f"(ref/structural_criteria.yaml:485-505), got {supplied_sf!r}."
                    )
                resolved_source_field: str | None = supplied_sf
            else:
                resolved_source_field = expected_source_field
        else:
            allowed_sfs = {
                CHANNEL_ALLOWED_METRIC_SOURCE_FIELDS[cid][m_name]
                for cid in REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS
            }
            if "source_field" in item and item["source_field"] is not None:
                supplied_sf = validate_non_empty_str(
                    item.get("source_field"),
                    field_name=f"{context}.reported_metric_specs[{m_name!r}].source_field",
                )
                if supplied_sf not in allowed_sfs:
                    raise ValueError(
                        f"{context}.reported_metric_specs[{m_name!r}].source_field="
                        f"{supplied_sf!r} is not an approved source_field for "
                        f"{m_name!r} (allowed={sorted(allowed_sfs)})."
                    )
                resolved_source_field = supplied_sf
            else:
                resolved_source_field = None

        normalized_entry = dict(expected)
        if resolved_source_field is not None:
            normalized_entry["source_field"] = resolved_source_field
        by_name[m_name] = normalized_entry

    if require_bond_rmsd:
        missing_required = [
            req
            for req in REQUIRED_COVALENT_CHANNEL_METRIC_NAMES
            if req not in by_name
        ]
        if missing_required:
            raise ValueError(
                f"{context}.reported_metric_specs is missing required U07 "
                f"structural_criteria.yaml:485-505 covalent metric(s): {missing_required}."
            )

    ordered_names = [
        name
        for name in ("bond_rmsd", "angle_rmsd", "bond_rmsz", "angle_rmsz")
        if name in by_name
    ]
    return [by_name[name] for name in ordered_names]


def _normalize_covalent_channel_declaration(
    channel_id: str,
    raw_channel: Mapping[str, Any],
) -> dict[str, Any]:
    context = f"covalent_geometry_channels[{channel_id!r}]"
    if not isinstance(raw_channel, Mapping):
        raise ValueError(f"{context} must be a mapping.")
    _assert_no_forged_t05_covalent_claims(raw_channel, context=context)

    unknown_keys = sorted(set(raw_channel.keys()) - _ALLOWED_COVALENT_CHANNEL_KEYS)
    if unknown_keys:
        raise ValueError(f"{context} contains unknown keys: {unknown_keys}.")

    spec = COVALENT_GEOMETRY_CHANNEL_SPECS[channel_id]
    if "channel_id" in raw_channel:
        claimed_id = validate_non_empty_str(
            raw_channel.get("channel_id"),
            field_name=f"{context}.channel_id",
        )
        if claimed_id != channel_id:
            raise ValueError(
                f"{context}.channel_id ({claimed_id!r}) does not match {channel_id!r}."
            )

    tool_family = validate_non_empty_str(
        raw_channel.get("tool_family", spec["tool_family"]),
        field_name=f"{context}.tool_family",
    )
    if tool_family != spec["tool_family"]:
        raise ValueError(
            f"{context}.tool_family must be {spec['tool_family']!r}, got {tool_family!r}."
        )
    oracle_family = validate_non_empty_str(
        raw_channel.get("oracle_family", spec["oracle_family"]),
        field_name=f"{context}.oracle_family",
    )
    if oracle_family != spec["oracle_family"]:
        raise ValueError(
            f"{context}.oracle_family must be {spec['oracle_family']!r}, got {oracle_family!r}."
        )
    restraint_lib_id = validate_non_empty_str(
        raw_channel.get("restraint_library_id"),
        field_name=f"{context}.restraint_library_id",
    )
    if restraint_lib_id != spec["restraint_library_id"]:
        raise ValueError(
            f"{context}.restraint_library_id must be {spec['restraint_library_id']!r} "
            f"under U07 item 3, got {restraint_lib_id!r}."
        )
    restraint_lib_kind = validate_non_empty_str(
        raw_channel.get("restraint_library_kind", spec["restraint_library_kind"]),
        field_name=f"{context}.restraint_library_kind",
    )
    if restraint_lib_kind != spec["restraint_library_kind"]:
        raise ValueError(
            f"{context}.restraint_library_kind must be "
            f"{spec['restraint_library_kind']!r}, got {restraint_lib_kind!r}."
        )
    approved_sf = validate_non_empty_str(
        raw_channel.get(
            "approved_bond_rmsd_source_field",
            spec["approved_bond_rmsd_source_field"],
        ),
        field_name=f"{context}.approved_bond_rmsd_source_field",
    )
    if approved_sf != spec["approved_bond_rmsd_source_field"]:
        raise ValueError(
            f"{context}.approved_bond_rmsd_source_field must be "
            f"{spec['approved_bond_rmsd_source_field']!r}, got {approved_sf!r}."
        )
    u10_support = validate_non_empty_str(
        raw_channel.get(
            "u10_rmsz_producer_support_status",
            spec["u10_rmsz_producer_support_status"],
        ),
        field_name=f"{context}.u10_rmsz_producer_support_status",
    )
    if u10_support != spec["u10_rmsz_producer_support_status"]:
        raise ValueError(
            f"{context}.u10_rmsz_producer_support_status must be "
            f"{spec['u10_rmsz_producer_support_status']!r}, got {u10_support!r}."
        )
    tool_version = validate_non_empty_str(
        raw_channel.get("tool_version"),
        field_name=f"{context}.tool_version",
    )
    dict_id = validate_non_empty_str(
        raw_channel.get("restraint_dictionary_id", restraint_lib_id),
        field_name=f"{context}.restraint_dictionary_id",
    )
    dict_sha = validate_sha256(
        raw_channel.get("restraint_dictionary_sha256"),
        field_name=f"{context}.restraint_dictionary_sha256",
    )
    coord_sha = validate_sha256(
        raw_channel.get("input_coordinate_sha256"),
        field_name=f"{context}.input_coordinate_sha256",
    )

    default_metrics = copy.deepcopy(spec["default_reported_metric_specs"])
    metric_specs = _normalize_covalent_metric_specs(
        raw_channel.get("reported_metric_specs", default_metrics),
        context=context,
        channel_id=channel_id,
        require_bond_rmsd=True,
    )

    for false_field in (
        "cross_library_averaging_allowed",
        "cross_dictionary_equivalence_claimed",
        "rmsd_rmsz_conflation_allowed",
        "rmsd_equivalent_to_rmsz",
    ):
        val = validate_strict_bool(
            raw_channel.get(false_field, False),
            field_name=f"{context}.{false_field}",
        )
        if val is not False:
            raise ValueError(f"{context}.{false_field} must be False.")

    raw_bindings = raw_channel.get("pass_criterion_bindings", [])
    if not isinstance(raw_bindings, Sequence) or isinstance(
        raw_bindings, (str, bytes, bytearray, Mapping)
    ):
        raise ValueError(f"{context}.pass_criterion_bindings must be a list/sequence.")
    if len(raw_bindings) != 0:
        raise ValueError(
            f"{context}.pass_criterion_bindings must be empty [], got {list(raw_bindings)!r}."
        )

    return {
        "channel_id": channel_id,
        "tool_family": tool_family,
        "oracle_family": oracle_family,
        "tool_version": tool_version,
        "restraint_library_id": restraint_lib_id,
        "restraint_library_kind": restraint_lib_kind,
        "restraint_dictionary_id": dict_id,
        "restraint_dictionary_sha256": dict_sha,
        "input_coordinate_sha256": coord_sha,
        "approved_bond_rmsd_source_field": approved_sf,
        "u10_rmsz_producer_support_status": u10_support,
        "reported_metric_specs": metric_specs,
        "cross_library_averaging_allowed": False,
        "cross_dictionary_equivalence_claimed": False,
        "rmsd_rmsz_conflation_allowed": False,
        "rmsd_equivalent_to_rmsz": False,
        "pass_criterion_bindings": [],
    }


def _normalize_covalent_channels_collection(
    covalent_geometry_channels: Any,
) -> list[dict[str, Any]]:
    by_id: dict[str, Mapping[str, Any]] = {}
    if isinstance(covalent_geometry_channels, Mapping):
        for raw_key, val in covalent_geometry_channels.items():
            cid = validate_non_empty_str(
                raw_key,
                field_name="covalent_geometry_channels key",
            )
            if cid not in REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS:
                raise ValueError(
                    f"Unknown covalent geometry channel_id={cid!r}; required channels are "
                    f"{list(REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS)}."
                )
            by_id[cid] = val
    elif isinstance(covalent_geometry_channels, Sequence) and not isinstance(
        covalent_geometry_channels, (str, bytes, bytearray)
    ):
        for idx, item in enumerate(covalent_geometry_channels):
            if not isinstance(item, Mapping):
                raise ValueError(
                    f"covalent_geometry_channels[{idx}] must be a mapping."
                )
            cid = validate_non_empty_str(
                item.get("channel_id"),
                field_name=f"covalent_geometry_channels[{idx}].channel_id",
            )
            if cid not in REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS:
                raise ValueError(
                    f"Unknown covalent geometry channel_id={cid!r} at "
                    f"covalent_geometry_channels[{idx}]; required channels are "
                    f"{list(REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS)}."
                )
            if cid in by_id:
                raise ValueError(
                    f"Duplicate covalent geometry channel_id={cid!r}."
                )
            by_id[cid] = item
    else:
        raise ValueError(
            "covalent_geometry_channels must be a mapping or sequence of the two "
            "required U07 covalent geometry channels."
        )

    missing = [
        cid for cid in REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS if cid not in by_id
    ]
    if missing:
        raise ValueError(
            f"Co-reported covalent geometry contract requires both channels "
            f"{list(REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS)} ('CDL' and '$CLIBD_MON'); "
            f"missing {missing}."
        )

    channels = [
        _normalize_covalent_channel_declaration(cid, by_id[cid])
        for cid in REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS
    ]
    if (
        channels[0]["input_coordinate_sha256"]
        != channels[1]["input_coordinate_sha256"]
    ):
        raise ValueError(
            f"Co-reported covalent geometry channels must score the same model "
            f"coordinate artifact: {COVALENT_CHANNEL_PHENIX_CDL} has "
            f"input_coordinate_sha256={channels[0]['input_coordinate_sha256']} vs "
            f"{COVALENT_CHANNEL_GEMMI_CLIBD_MON} "
            f"input_coordinate_sha256={channels[1]['input_coordinate_sha256']}."
        )
    return channels


def _normalize_flip_conflict_declaration(
    flip_conflict_declaration: Mapping[str, Any] | None,
) -> dict[str, Any]:
    context = "flip_conflict_declaration"
    if flip_conflict_declaration is None:
        return {
            "criterion_id": FLIP_CONFLICT_CRITERION_ID,
            "short_id": FLIP_CONFLICT_SHORT_ID,
            "policy_state": FLIP_CONFLICT_POLICY_STATE,
            "evidence_state": FLIP_CONFLICT_EVIDENCE_STATE,
            "gradeable": FLIP_CONFLICT_GRADEABLE,
            "pass_criterion_bindings": [],
            "suspension_issue_refs": ["#809", "#1236"],
        }
    if not isinstance(flip_conflict_declaration, Mapping):
        raise ValueError(f"{context} must be a mapping when supplied.")
    _assert_no_forged_t05_covalent_claims(
        flip_conflict_declaration,
        context=context,
    )
    unknown_keys = sorted(
        set(flip_conflict_declaration.keys()) - _ALLOWED_FLIP_CONFLICT_KEYS
    )
    if unknown_keys:
        raise ValueError(f"{context} contains unknown keys: {unknown_keys}.")

    crit_id = validate_non_empty_str(
        flip_conflict_declaration.get("criterion_id", FLIP_CONFLICT_CRITERION_ID),
        field_name=f"{context}.criterion_id",
    )
    if crit_id != FLIP_CONFLICT_CRITERION_ID:
        raise ValueError(
            f"{context}.criterion_id must be {FLIP_CONFLICT_CRITERION_ID!r}, "
            f"got {crit_id!r}."
        )
    short_id = validate_non_empty_str(
        flip_conflict_declaration.get("short_id", FLIP_CONFLICT_SHORT_ID),
        field_name=f"{context}.short_id",
    )
    if short_id != FLIP_CONFLICT_SHORT_ID:
        raise ValueError(
            f"{context}.short_id must be {FLIP_CONFLICT_SHORT_ID!r}, got {short_id!r}."
        )
    p_state = validate_non_empty_str(
        flip_conflict_declaration.get("policy_state"),
        field_name=f"{context}.policy_state",
    )
    if p_state != FLIP_CONFLICT_POLICY_STATE:
        raise ValueError(
            f"{context}.policy_state must be pinned to "
            f"{FLIP_CONFLICT_POLICY_STATE!r} under U07 item 5 (#809 / #1236), "
            f"got {p_state!r}."
        )
    e_state = validate_non_empty_str(
        flip_conflict_declaration.get("evidence_state"),
        field_name=f"{context}.evidence_state",
    )
    if e_state != FLIP_CONFLICT_EVIDENCE_STATE:
        raise ValueError(
            f"{context}.evidence_state must be pinned to "
            f"{FLIP_CONFLICT_EVIDENCE_STATE!r} under U07 item 5 (#809 / #1236), "
            f"got {e_state!r}."
        )
    gradeable = validate_strict_bool(
        flip_conflict_declaration.get("gradeable"),
        field_name=f"{context}.gradeable",
    )
    if gradeable is not False:
        raise ValueError(
            f"{context}.gradeable must be False while T14_asn_gln_his_flip_set_conflicts "
            "is suspended (#809 / #1236)."
        )
    raw_bindings = flip_conflict_declaration.get("pass_criterion_bindings", [])
    if not isinstance(raw_bindings, Sequence) or isinstance(
        raw_bindings, (str, bytes, bytearray, Mapping)
    ):
        raise ValueError(f"{context}.pass_criterion_bindings must be a list/sequence.")
    if len(raw_bindings) != 0:
        raise ValueError(
            f"{context}.pass_criterion_bindings must be empty [] while suspended, "
            f"got {list(raw_bindings)!r}."
        )
    raw_refs = flip_conflict_declaration.get(
        "suspension_issue_refs",
        ["#809", "#1236"],
    )
    refs = _validate_flag_list(
        raw_refs,
        field_name=f"{context}.suspension_issue_refs",
        allow_empty=False,
    )
    if "#809" not in refs or "#1236" not in refs:
        raise ValueError(
            f"{context}.suspension_issue_refs must include '#809' and '#1236', "
            f"got {refs!r}."
        )

    return {
        "criterion_id": FLIP_CONFLICT_CRITERION_ID,
        "short_id": FLIP_CONFLICT_SHORT_ID,
        "policy_state": FLIP_CONFLICT_POLICY_STATE,
        "evidence_state": FLIP_CONFLICT_EVIDENCE_STATE,
        "gradeable": False,
        "pass_criterion_bindings": [],
        "suspension_issue_refs": refs,
    }


def build_t05_and_covalent_geometry_evaluator_contract(
    *,
    target_id: str,
    t05_branches: Mapping[str, Any] | Sequence[Mapping[str, Any]],
    covalent_geometry_channels: Mapping[str, Any] | Sequence[Mapping[str, Any]],
    flip_conflict_declaration: Mapping[str, Any] | None = None,
    stage2_readout_contract: Mapping[str, Any] | None = None,
    standardized_coordinate_bytes: bytes | bytearray | memoryview | None = None,
    as_output_coordinate_bytes: bytes | bytearray | memoryview | None = None,
    require_covalent_and_as_output_coordinate_match: bool = True,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Build a result-free Stage 3 dual-``T05``, covalent geometry, and suspended ``flip_conflict`` contract.

    Enforces ``U07`` items 2, 3, and 5 and ``Report 2531`` items 5 & 17:
    - Dual ``T05`` readout branches (both required, sharing one common precursor model):
      1. ``standardized_reduce_nuclear_noflip_probe`` pinned to ``reduce`` ``"4.16.250520"``
         with exact flags ``["-Nuclear", "-NOFLIP"]`` and standalone ``probe`` ``"2.26.021123"``,
         with explicit ``transformation_input_coordinate_sha256`` equal to the
         ``as_output_coordinates`` branch ``input_coordinate_sha256`` and
         ``transformation_output_coordinate_sha256`` bound to the standardized branch
         ``input_coordinate_sha256``.
      2. ``as_output_coordinates`` evaluated without re-protonation (``reprotonation_applied=False``)
         with standalone ``probe`` ``"2.26.021123"``.
      - Separates declared precursor/transformation hash lineage from verified transformation
        execution (``transformation_execution_verified = False``,
        ``reduce_execution_proven_by_hashes = False``).
      - Each branch pins ``input_coordinate_sha256``, ``restraint_dictionary_id``,
        ``restraint_dictionary_sha256``, ``atom_classifier_scope``, and a strictly positive
        integer ``contact_atom_denominator`` so denominator shifts between re-protonated and
        as-output atom sets are explicitly audited and never conflated.
      - ``changed_pipeline`` clashscore remains ``policy_state = "not_evaluable"``,
        ``evidence_state = "unmeasured"``, with zero ``#798`` / ``#799`` / ``#790`` equivalence
        or pass-criterion claims.
    - Co-reported covalent geometry channels (both required, never averaged or conflated):
      1. ``phenix_model_statistics_cdl`` scored against ``"CDL"`` with required ``bond_rmsd``
         source field ``"covalent geometry : bond"`` (`ref/structural_criteria.yaml:485-505`).
      2. ``gemmi_rmsz_clibd_mon`` scored against ``"$CLIBD_MON"`` with required ``bond_rmsd``
         source field ``"Model rmsD: bond"`` (`ref/structural_criteria.yaml:485-505`), kept
         distinct from ``gemmi rmsz``'s ``"Model rmsZ: bond"`` / ``"Model rmsZ: angle"``
         Z-score outputs.
    - Suspended ``T14_asn_gln_his_flip_set_conflicts`` (``flip_conflict``):
      ``policy_state = "suspended"``, ``evidence_state = "producer_mismatch"``,
      ``gradeable = False``, ``pass_criterion_bindings = []``.
    - Optional Stage 2 selector ``validate_readout_contract`` binding keeps
      ``source_receipt_id`` as a fixed logical identifier separate from per-artifact SHA-256
      digests while leaving ``u10_stage2_stage3_geometry_producer_selection_status = "unassessed"``.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_t05_and_covalent_geometry_evaluator_contract",
    )
    checked_target_id = validate_non_empty_str(target_id, field_name="target_id")
    checked_require_coord_match = validate_strict_bool(
        require_covalent_and_as_output_coordinate_match,
        field_name="require_covalent_and_as_output_coordinate_match",
    )

    normalized_t05, heavy_invariance_verified = _normalize_t05_branches_collection(
        t05_branches,
        standardized_coordinate_bytes=standardized_coordinate_bytes,
        as_output_coordinate_bytes=as_output_coordinate_bytes,
    )
    normalized_covalent = _normalize_covalent_channels_collection(
        covalent_geometry_channels,
    )
    normalized_flip = _normalize_flip_conflict_declaration(
        flip_conflict_declaration,
    )

    std_branch = normalized_t05[0]
    as_out_branch = normalized_t05[1]
    assert std_branch["branch_id"] == T05_BRANCH_STANDARDIZED_REDUCE_PROBE
    assert as_out_branch["branch_id"] == T05_BRANCH_AS_OUTPUT_COORDINATES

    if checked_require_coord_match:
        covalent_coord_sha = normalized_covalent[0]["input_coordinate_sha256"]
        if covalent_coord_sha != as_out_branch["input_coordinate_sha256"]:
            raise ValueError(
                f"Covalent geometry channels input_coordinate_sha256 "
                f"({covalent_coord_sha}) disagrees with T05 as_output_coordinates "
                f"branch input_coordinate_sha256 ({as_out_branch['input_coordinate_sha256']})."
            )

    validated_stage2_readout: dict[str, dict[str, str]] | None = None
    stage2_readout_sha: str | None = None
    if stage2_readout_contract is not None:
        validated_stage2_readout = validate_readout_contract(
            stage2_readout_contract
        )
        stage2_readout_sha = canonical_json_sha256(validated_stage2_readout)

    std_denom = std_branch["contact_atom_denominator"]
    as_out_denom = as_out_branch["contact_atom_denominator"]
    lineage_status = (
        T05_TRANSFORMATION_LINEAGE_STATUS_HEAVY_INVARIANT_VERIFIED
        if heavy_invariance_verified
        else T05_TRANSFORMATION_LINEAGE_STATUS_HASH_ONLY
    )

    payload_without_digest: dict[str, Any] = {
        "schema": T05_AND_COVALENT_GEOMETRY_CONTRACT_SCHEMA,
        "target_id": checked_target_id,
        "required_t05_branch_ids": list(REQUIRED_T05_BRANCH_IDS),
        "t05_branches": normalized_t05,
        "t05_precursor_lineage": {
            "common_precursor_coordinate_sha256": as_out_branch[
                "input_coordinate_sha256"
            ],
            "as_output_branch_input_coordinate_sha256": as_out_branch[
                "input_coordinate_sha256"
            ],
            "standardized_branch_transformation_input_coordinate_sha256": (
                std_branch["transformation_input_coordinate_sha256"]
            ),
            "standardized_branch_transformation_output_coordinate_sha256": (
                std_branch["transformation_output_coordinate_sha256"]
            ),
            "standardized_branch_probe_input_coordinate_sha256": std_branch[
                "input_coordinate_sha256"
            ],
            "precursor_and_as_output_digests_match": True,
            "transformation_output_and_standardized_input_digests_match": True,
            "heavy_atom_precursor_invariance_verified_from_bytes": (
                heavy_invariance_verified
            ),
            "transformation_lineage_status": lineage_status,
            "transformation_execution_verified": False,
            "reduce_execution_proven_by_hashes": False,
        },
        "t05_denominator_audit": {
            "standardized_branch_contact_atom_denominator": std_denom,
            "as_output_branch_contact_atom_denominator": as_out_denom,
            "branch_denominators_equal": std_denom == as_out_denom,
            "denominator_delta_standardized_minus_as_output": (
                std_denom - as_out_denom
            ),
            "clashscore_normalization_formula": T05_CLASHSCORE_FORMULA,
            "denominator_shift_conflation_forbidden": True,
        },
        "t05_changed_pipeline_policy": {
            "policy_state": T05_CHANGED_PIPELINE_POLICY_STATE,
            "evidence_state": T05_CHANGED_PIPELINE_EVIDENCE_STATE,
            "cross_pipeline_equivalence_claimed": False,
            "cross_dictionary_equivalence_claimed": False,
            "pass_criterion_bindings": [],
            "non_equivalence_issue_refs": ["#798", "#799", "#790"],
        },
        "required_covalent_geometry_channel_ids": list(
            REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS
        ),
        "covalent_geometry_channels": normalized_covalent,
        "covalent_restraint_library_policy": {
            "phenix_channel_restraint_library_id": RESTRAINT_LIBRARY_CDL,
            "gemmi_channel_restraint_library_id": RESTRAINT_LIBRARY_CLIBD_MON,
            "phenix_approved_bond_rmsd_source_field": (
                PHENIX_CDL_BOND_RMSD_SOURCE_FIELD
            ),
            "gemmi_approved_bond_rmsd_source_field": (
                GEMMI_CLIBD_MON_BOND_RMSD_SOURCE_FIELD
            ),
            "structural_criteria_bond_rmsd_id": STRUCTURAL_CRITERIA_BOND_RMSD_ID,
            "cross_library_averaging_allowed": False,
            "cross_dictionary_equivalence_claimed": False,
            "rmsd_rmsz_conflation_allowed": False,
            "rmsd_equivalent_to_rmsz": False,
            "covalent_and_as_output_coordinate_match_verified": (
                checked_require_coord_match
            ),
        },
        "flip_conflict_declaration": normalized_flip,
        "stage2_readout_contract": validated_stage2_readout,
        "stage2_readout_contract_sha256": stage2_readout_sha,
        "u10_stage2_stage3_geometry_producer_selection_status": (
            U10_STAGE2_STAGE3_GEOMETRY_PRODUCER_SELECTION_STATUS
        ),
        "runtime_output_parser_compatibility_status": (
            RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS
        ),
        "native_execution_verified": False,
        "trial_geometry_outcomes_computed": False,
    }
    stamped = stamp_result_free_receipt(payload_without_digest)
    stamped["contract_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_t05_and_covalent_geometry_evaluator_contract(
    contract_record: Mapping[str, Any],
    *,
    standardized_coordinate_bytes: bytes | bytearray | memoryview | None = None,
    as_output_coordinate_bytes: bytes | bytearray | memoryview | None = None,
    expected_target_id: str | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a Stage 3 dual-``T05``, covalent geometry, and suspended ``flip_conflict`` contract receipt."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_t05_and_covalent_geometry_evaluator_contract",
    )
    if not isinstance(contract_record, Mapping):
        raise ValueError(
            f"contract_record must be a mapping, got {type(contract_record).__name__}."
        )
    _assert_no_forged_t05_covalent_claims(
        contract_record,
        context="contract_record",
    )
    _assert_mandatory_result_free_receipt_fields(
        contract_record,
        context="contract_record",
    )
    schema = validate_non_empty_str(
        contract_record.get("schema"),
        field_name="contract_record.schema",
    )
    if schema != T05_AND_COVALENT_GEOMETRY_CONTRACT_SCHEMA:
        raise ValueError(
            f"contract_record.schema must be "
            f"{T05_AND_COVALENT_GEOMETRY_CONTRACT_SCHEMA!r}, got {schema!r}."
        )
    claimed_sha = validate_sha256(
        contract_record.get("contract_receipt_sha256"),
        field_name="contract_record.contract_receipt_sha256",
    )
    without_sha = {
        k: v
        for k, v in contract_record.items()
        if k != "contract_receipt_sha256"
    }
    recomputed_sha = canonical_json_sha256(without_sha)
    if recomputed_sha != claimed_sha:
        raise ValueError(
            f"contract_record.contract_receipt_sha256 mismatch: "
            f"claimed {claimed_sha}, recomputed {recomputed_sha}."
        )

    target_id = validate_non_empty_str(
        contract_record.get("target_id"),
        field_name="contract_record.target_id",
    )
    if expected_target_id is not None:
        checked_exp_target = validate_non_empty_str(
            expected_target_id,
            field_name="expected_target_id",
        )
        if target_id != checked_exp_target:
            raise ValueError(
                f"contract_record.target_id ({target_id!r}) does not match "
                f"expected_target_id ({checked_exp_target!r})."
            )

    covalent_policy = contract_record.get("covalent_restraint_library_policy")
    if not isinstance(covalent_policy, Mapping):
        raise ValueError(
            "contract_record.covalent_restraint_library_policy must be a mapping."
        )
    require_coord_match = validate_strict_bool(
        covalent_policy.get(
            "covalent_and_as_output_coordinate_match_verified",
            True,
        ),
        field_name=(
            "contract_record.covalent_restraint_library_policy."
            "covalent_and_as_output_coordinate_match_verified"
        ),
    )

    rebuilt = build_t05_and_covalent_geometry_evaluator_contract(
        target_id=target_id,
        t05_branches=contract_record.get("t05_branches"),
        covalent_geometry_channels=contract_record.get(
            "covalent_geometry_channels"
        ),
        flip_conflict_declaration=contract_record.get(
            "flip_conflict_declaration"
        ),
        stage2_readout_contract=contract_record.get("stage2_readout_contract"),
        standardized_coordinate_bytes=standardized_coordinate_bytes,
        as_output_coordinate_bytes=as_output_coordinate_bytes,
        require_covalent_and_as_output_coordinate_match=require_coord_match,
    )

    raw_branches = contract_record.get("t05_branches")
    if not isinstance(raw_branches, list) or len(raw_branches) != 2:
        raise ValueError(
            "contract_record.t05_branches must be a 2-element list of branch mappings."
        )
    orig_std_bytes_verified = validate_strict_bool(
        raw_branches[0].get("input_coordinate_bytes_verified"),
        field_name=(
            "contract_record.t05_branches[0].input_coordinate_bytes_verified"
        ),
    )
    orig_as_out_bytes_verified = validate_strict_bool(
        raw_branches[1].get("input_coordinate_bytes_verified"),
        field_name=(
            "contract_record.t05_branches[1].input_coordinate_bytes_verified"
        ),
    )
    lineage_map = contract_record.get("t05_precursor_lineage")
    if not isinstance(lineage_map, Mapping):
        raise ValueError(
            "contract_record.t05_precursor_lineage must be a mapping."
        )
    orig_heavy_inv = validate_strict_bool(
        lineage_map.get("heavy_atom_precursor_invariance_verified_from_bytes"),
        field_name=(
            "contract_record.t05_precursor_lineage."
            "heavy_atom_precursor_invariance_verified_from_bytes"
        ),
    )
    if orig_heavy_inv != (orig_std_bytes_verified and orig_as_out_bytes_verified):
        raise ValueError(
            f"contract_record.t05_precursor_lineage."
            f"heavy_atom_precursor_invariance_verified_from_bytes ({orig_heavy_inv!r}) "
            f"is inconsistent with branch input_coordinate_bytes_verified flags "
            f"(standardized={orig_std_bytes_verified!r}, "
            f"as_output={orig_as_out_bytes_verified!r})."
        )
    expected_orig_lineage_status = (
        T05_TRANSFORMATION_LINEAGE_STATUS_HEAVY_INVARIANT_VERIFIED
        if orig_heavy_inv
        else T05_TRANSFORMATION_LINEAGE_STATUS_HASH_ONLY
    )
    claimed_orig_lineage_status = validate_non_empty_str(
        lineage_map.get("transformation_lineage_status"),
        field_name=(
            "contract_record.t05_precursor_lineage.transformation_lineage_status"
        ),
    )
    if claimed_orig_lineage_status != expected_orig_lineage_status:
        raise ValueError(
            f"contract_record.t05_precursor_lineage.transformation_lineage_status "
            f"({claimed_orig_lineage_status!r}) is inconsistent with "
            f"heavy_atom_precursor_invariance_verified_from_bytes={orig_heavy_inv!r} "
            f"(expected {expected_orig_lineage_status!r})."
        )

    expected_compare = copy.deepcopy(rebuilt)
    if standardized_coordinate_bytes is not None:
        expected_compare["t05_branches"][0][
            "input_coordinate_bytes_verified"
        ] = orig_std_bytes_verified
    if as_output_coordinate_bytes is not None:
        expected_compare["t05_branches"][1][
            "input_coordinate_bytes_verified"
        ] = orig_as_out_bytes_verified
    if (
        standardized_coordinate_bytes is not None
        and as_output_coordinate_bytes is not None
    ):
        expected_compare["t05_precursor_lineage"][
            "heavy_atom_precursor_invariance_verified_from_bytes"
        ] = orig_heavy_inv
        expected_compare["t05_precursor_lineage"][
            "transformation_lineage_status"
        ] = expected_orig_lineage_status
    expected_compare_without_sha = {
        k: v
        for k, v in expected_compare.items()
        if k != "contract_receipt_sha256"
    }
    expected_compare["contract_receipt_sha256"] = canonical_json_sha256(
        stamp_result_free_receipt(expected_compare_without_sha)
    )

    cand_dict = dict(contract_record)
    if (
        cand_dict != expected_compare
        or not _strict_inventory_or_receipt_values_equal(
            cand_dict, expected_compare
        )
        or canonical_json_bytes(cand_dict)
        != canonical_json_bytes(expected_compare)
    ):
        raise ValueError(
            "contract_record fields do not match the canonical recomputed "
            "T05 and covalent geometry evaluator contract."
        )

    verify_payload: dict[str, Any] = {
        "schema": T05_AND_COVALENT_GEOMETRY_VERIFY_RECEIPT_SCHEMA,
        "verification_status": (
            "verified_result_free_t05_and_covalent_geometry_evaluator_contract"
        ),
        "target_id": target_id,
        "contract_receipt_sha256": claimed_sha,
        "verified_t05_branch_ids": list(REQUIRED_T05_BRANCH_IDS),
        "standardized_coordinate_bytes_verified": bool(
            rebuilt["t05_branches"][0]["input_coordinate_bytes_verified"]
        ),
        "as_output_coordinate_bytes_verified": bool(
            rebuilt["t05_branches"][1]["input_coordinate_bytes_verified"]
        ),
        "t05_precursor_lineage": copy.deepcopy(
            rebuilt["t05_precursor_lineage"]
        ),
        "t05_denominator_audit": copy.deepcopy(rebuilt["t05_denominator_audit"]),
        "t05_changed_pipeline_policy": copy.deepcopy(
            rebuilt["t05_changed_pipeline_policy"]
        ),
        "verified_covalent_geometry_channel_ids": list(
            REQUIRED_COVALENT_GEOMETRY_CHANNEL_IDS
        ),
        "covalent_restraint_library_policy": copy.deepcopy(
            rebuilt["covalent_restraint_library_policy"]
        ),
        "flip_conflict_declaration": copy.deepcopy(
            rebuilt["flip_conflict_declaration"]
        ),
        "stage2_readout_contract_bound": (
            rebuilt["stage2_readout_contract"] is not None
        ),
        "stage2_readout_contract_sha256": rebuilt[
            "stage2_readout_contract_sha256"
        ],
        "u10_stage2_stage3_geometry_producer_selection_status": (
            U10_STAGE2_STAGE3_GEOMETRY_PRODUCER_SELECTION_STATUS
        ),
        "runtime_output_parser_compatibility_status": (
            RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS
        ),
        "native_execution_verified": False,
        "trial_geometry_outcomes_computed": False,
    }
    stamped = stamp_result_free_receipt(verify_payload)
    stamped["verification_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


# ---------------------------------------------------------------------------
# Task 1579 item 5 / Task 2022 (U07 item 4): T16 symmetric chain permutation,
# independent headline selection, and two-sided BSA vs. 2 * PISA interface_area
# population-binding evaluator contracts
# ---------------------------------------------------------------------------

T16_CHAIN_SEQUENCE_INVENTORY_SCHEMA = (
    "phenix_stage3_t16_chain_sequence_inventory_v1"
)
T16_INDEPENDENT_HEADLINE_SOURCE_SCHEMA = (
    "phenix_stage3_t16_independent_headline_source_v1"
)
T16_SYMMETRIC_MAPPING_HEADLINE_CONTRACT_SCHEMA = (
    "phenix_stage3_t16_symmetric_mapping_and_headline_contract_v1"
)
T16_BSA_PISA_POPULATION_CONTRACT_SCHEMA = (
    "phenix_stage3_t16_bsa_pisa_population_and_arithmetic_contract_v1"
)
T16_INTERFACE_EVALUATOR_CONTRACT_SCHEMA = (
    "phenix_stage3_t16_interface_and_assembly_evaluator_contract_v1"
)
T16_INTERFACE_EVALUATOR_VERIFY_RECEIPT_SCHEMA = (
    "phenix_stage3_t16_interface_and_assembly_evaluator_verification_receipt_v1"
)

T16_TASK_ID = "T16_multimer_interface_and_assembly"
T16_EVALUATION_IDS: tuple[str, str] = (
    "E10_dockq_capri_interface_quality",
    "E11_buried_surface_area_pisa",
)
T16_DOCKQ_METRIC_IDS: tuple[str, ...] = (
    "dockq_score",
    "fnat",
    "fnonnat",
    "irms_a",
    "lrms_a",
    "capri_class",
)
T16_BSA_METRIC_ID = "buried_surface_area_a2"

T16_OBSERVED_SEQUENCE_ORDER_POLICY = (
    "pdb_file_traversal_first_seen_biotite_filter_amino_acids_residue_order"
)
T16_SORTED_INVENTORY_SEQUENCE_ORDER_ALLOWED = False
T16_RESIDUE_MEMBERSHIP_POLICY = (
    "biotite_1.7.1_filter_amino_acids_exact_resname"
)
T16_BIOTITE_GET_STRUCTURE_DEFAULT_ALTLOC_POLICY = "first"
T16_CONFORMER_HANDLING_POLICY = (
    "reject_any_nonblank_amino_acid_altloc_including_hydrogen"
)
T16_AMINO_ACID_ALTLOC_STATUS_VERIFIED = (
    "verified_altloc_free_from_raw_parent_pdb_bytes"
)
T16_AMINO_ACID_ALTLOC_STATUS_UNASSESSED = (
    "unassessed_no_raw_parent_pdb_bytes"
)
ALLOWED_T16_AMINO_ACID_ALTLOC_STATUSES: tuple[str, str] = (
    T16_AMINO_ACID_ALTLOC_STATUS_VERIFIED,
    T16_AMINO_ACID_ALTLOC_STATUS_UNASSESSED,
)
T16_HYDROGEN_ELEMENT_CASE_POLICY = (
    "require_exact_uppercase_H_or_D_in_pdb_columns_77_78_on_amino_acids_reject_lowercase_h_or_d"
)
T16_AMINO_ACID_HYDROGEN_CASE_STATUS_VERIFIED = (
    "verified_uppercase_h_d_only_from_raw_parent_pdb_bytes"
)
T16_AMINO_ACID_HYDROGEN_CASE_STATUS_UNASSESSED = (
    "unassessed_no_raw_parent_pdb_bytes"
)
ALLOWED_T16_AMINO_ACID_HYDROGEN_CASE_STATUSES: tuple[str, str] = (
    T16_AMINO_ACID_HYDROGEN_CASE_STATUS_VERIFIED,
    T16_AMINO_ACID_HYDROGEN_CASE_STATUS_UNASSESSED,
)
T16_SASA_VDW_RADII_MODEL = "ProtOr_default"

T16_SOURCE_COMPLETENESS_VERIFIED_BYTES = "verified_from_raw_parent_pdb_bytes"
T16_SOURCE_COMPLETENESS_UNASSESSED = "source_attested_unassessed"
ALLOWED_T16_SOURCE_COMPLETENESS_STATUSES: tuple[str, str] = (
    T16_SOURCE_COMPLETENESS_VERIFIED_BYTES,
    T16_SOURCE_COMPLETENESS_UNASSESSED,
)

T16_WHOLE_ASSEMBLY_COMPLETENESS_STATUS_UNASSESSED = (
    "unassessed_selected_chains_or_coordinates_only"
)

T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE = "selected_two_chain_interface"
T16_MAPPING_SCOPE_EQUIVALENCE_CLASSES = (
    "selected_chain_set_equivalence_classes"
)
ALLOWED_T16_MAPPING_SCOPES: tuple[str, str] = (
    T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE,
    T16_MAPPING_SCOPE_EQUIVALENCE_CLASSES,
)

DEFAULT_MAX_SUPPORTED_T16_PERMUTATIONS = 24
T16_OVERFLOW_POLICY_REJECT = "reject"
T16_OVERFLOW_POLICY_RECORD_UNSUPPORTED = "record_unsupported"
ALLOWED_T16_OVERFLOW_POLICIES: tuple[str, str] = (
    T16_OVERFLOW_POLICY_REJECT,
    T16_OVERFLOW_POLICY_RECORD_UNSUPPORTED,
)

T16_PERMUTATION_ENUMERATION_STATUS_COMPLETE = (
    "complete_exact_factorial_coverage"
)
T16_PERMUTATION_ENUMERATION_STATUS_UNSUPPORTED_OVERFLOW = (
    "unsupported_factorial_overflow_not_enumerated"
)
ALLOWED_T16_PERMUTATION_ENUMERATION_STATUSES: tuple[str, str] = (
    T16_PERMUTATION_ENUMERATION_STATUS_COMPLETE,
    T16_PERMUTATION_ENUMERATION_STATUS_UNSUPPORTED_OVERFLOW,
)

ALLOWED_T16_HEADLINE_SELECTION_REASON_KINDS: tuple[str, ...] = (
    "prerecorded_reference_canonical_order",
    "prerecorded_biological_interface_id",
    "prerecorded_target_manifest_binding",
    "prerecorded_symmetry_breaking_rule",
)
FORBIDDEN_T16_HEADLINE_SELECTION_BASES: tuple[str, ...] = (
    "max_dockq_score",
    "highest_dockq",
    "highest_score",
    "best_score",
    "score_maximization",
    "max_score",
    "submission_order",
    "argument_order",
    "first_mapping",
    "cli_order",
)
T16_HEADLINE_INDEPENDENCE_DECLARED_ONLY = (
    "declared_rationale_only_independent_selection_unverified"
)
T16_HEADLINE_INDEPENDENCE_SOURCE_BOUND = (
    "declared_source_record_bound_independent_preregistration_unverified"
)
ALLOWED_T16_HEADLINE_INDEPENDENCE_STATUSES: tuple[str, str] = (
    T16_HEADLINE_INDEPENDENCE_DECLARED_ONLY,
    T16_HEADLINE_INDEPENDENCE_SOURCE_BOUND,
)
T16_HEADLINE_SOURCE_BINDING_STATUS_NONE = (
    "no_headline_source_record_supplied"
)
T16_HEADLINE_SOURCE_BINDING_STATUS_BOUND = (
    "bound_to_source_record_digest_and_fields"
)
ALLOWED_T16_HEADLINE_SOURCE_BINDING_STATUSES: tuple[str, str] = (
    T16_HEADLINE_SOURCE_BINDING_STATUS_NONE,
    T16_HEADLINE_SOURCE_BINDING_STATUS_BOUND,
)
T16_PRE_EXECUTION_HEADLINE_AUTHORITY_REQUIREMENT = (
    "requires_external_frozen_preregistration_authority_before_execution"
)

_FORBIDDEN_T16_HEADLINE_REASON_SUBSTRINGS: tuple[str, ...] = (
    "highest dockq",
    "max dockq",
    "best dockq",
    "highest score",
    "max score",
    "score maximization",
    "submission order",
    "first submitted",
)

T16_BIOTITE_SASA_TOOL = "biotite SASA"
T16_BIOTITE_SASA_VERSION = "1.7.1"
T16_BIOTITE_SASA_ALGORITHM = "Shrake-Rupley"
T16_BIOTITE_SASA_PROBE_RADIUS_A = 1.4
T16_BIOTITE_SASA_POINT_NUMBER = 1000
T16_BIOTITE_BSA_FORMULA = "separated_sasa_a2 - complex_sasa_a2"

T16_PISA_TOOL = "PISA/PDBePISA"
T16_PISA_SURFACE_METHOD = "Lee-Richards"
T16_PISA_PROBE_RADIUS_A = 1.4
T16_PISA_TWO_SIDED_CONVERSION_FACTOR = 2.0
T16_PISA_TWO_SIDED_FORMULA = "2.0 * per_side_interface_area_a2"

T16_INTERFACE_SELECTION_SCOPE_PROTEIN_ONLY = "protein_atoms_only"
T16_IDENTITY_SYMMETRY_OPERATOR = "X,Y,Z"
T16_ARITHMETIC_ABS_TOL = 1e-9

T16_SYNTHETIC_ARITHMETIC_INPUT_ORIGIN = (
    "synthetic_convention_verification_only"
)
T16_COMPARABILITY_STATUS_COMPARABLE = (
    "population_and_two_sided_convention_matched"
)
T16_COMPARABILITY_STATUS_POPULATION_MISMATCH = (
    "not_comparable_population_mismatch"
)
ALLOWED_T16_COMPARABILITY_STATUSES: tuple[str, str] = (
    T16_COMPARABILITY_STATUS_COMPARABLE,
    T16_COMPARABILITY_STATUS_POPULATION_MISMATCH,
)

_FORBIDDEN_T16_TRUE_CLAIMS: tuple[str, ...] = (
    "whole_assembly_mapping_completeness_claimed",
    "biological_assembly_completeness_verified",
    "sorted_inventory_order_used_as_observed_sequence_order",
    "headline_selected_by_score_maximization",
    "headline_selected_by_submission_order",
    "free_text_rationale_proves_independence",
    "independent_prerecorded_provenance_verified",
    "source_hash_alone_proves_independent_preregistration",
    "convention_equality_alone_sufficient_for_comparability",
    "native_dockq_execution_verified",
    "native_pisa_execution_verified",
    "native_execution_verified",
    "trial_interface_outcomes_computed",
)

_FORBIDDEN_T16_OUTCOME_SCORE_KEYS: tuple[str, ...] = (
    "dockq_score",
    "fnat",
    "fnonnat",
    "irms_a",
    "lrms_a",
    "capri_class",
    "trial_bsa_a2",
    "trial_pisa_interface_area_a2",
)


def _assert_no_forged_t16_claims(
    payload: Mapping[str, Any],
    *,
    context: str,
) -> None:
    """Reject forged Stage 3 status flags, inventory completeness claims, or T16 readiness/outcome promotions."""
    assert_no_forged_status_claims(payload, context=context)
    assert_no_forged_inventory_claims(payload, context=context)
    _assert_recursive_strict_false_claims(
        payload,
        forbidden_keys=_FORBIDDEN_T16_TRUE_CLAIMS,
        context=context,
    )


def _validate_t16_headline_selection_reason(
    value: Any,
    *,
    field_name: str,
) -> str:
    checked = validate_non_empty_str(value, field_name=field_name)
    lower_reason = checked.lower()
    for forbidden_token in _FORBIDDEN_T16_HEADLINE_REASON_SUBSTRINGS:
        if forbidden_token in lower_reason:
            raise ValueError(
                f"{field_name}={checked!r} invokes forbidden selection basis "
                f"{forbidden_token!r}."
            )
    return checked


def _validate_t16_chain_id(
    value: Any,
    *,
    field_name: str,
) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a str, got {type(value).__name__}.")
    if not value:
        raise ValueError(f"{field_name} must be a non-empty chain identifier.")
    if (
        ":" in value
        or "," in value
        or any(ch.isspace() for ch in value)
        or not value.isascii()
        or not value.isprintable()
    ):
        raise ValueError(
            f"{field_name} must be a printable ASCII chain identifier without "
            f"reserved ',', ':', or whitespace characters, got {value!r}."
        )
    return value


_T16_BIOTITE_AA_RESNAME_CACHE: dict[str, bool] = {}


def _is_t16_biotite_amino_acid_resname(resname: str) -> bool:
    """Evaluate Biotite 1.7.1 ``filter_amino_acids`` membership on an exact residue name.

    Lazily imports ``biotite.structure`` and verifies that the installed Biotite
    distribution version equals ``T16_BIOTITE_SASA_VERSION`` (``"1.7.1"``). Never
    uppercases ``resname`` before evaluation and never falls back to PDB ``ATOM``
    record-type membership if Biotite is unavailable or has a different version.
    """
    token = validate_non_empty_str(resname, field_name="resname")
    cached = _T16_BIOTITE_AA_RESNAME_CACHE.get(token)
    if cached is not None:
        return cached
    try:
        import importlib.metadata as importlib_metadata
        import biotite.structure as struc
    except ImportError as exc:
        raise ValueError(
            "T16 amino-acid membership requires biotite "
            f"{T16_BIOTITE_SASA_VERSION} (biotite.structure.filter_amino_acids); "
            f"biotite is not importable ({exc}). Refusing to fall back to ATOM "
            "record-type membership."
        ) from exc
    try:
        installed_version = importlib_metadata.version("biotite")
    except importlib_metadata.PackageNotFoundError as exc:
        raise ValueError(
            "T16 amino-acid membership requires biotite package metadata for "
            f"version {T16_BIOTITE_SASA_VERSION}; refusing to fall back to ATOM "
            "record-type membership."
        ) from exc
    if installed_version != T16_BIOTITE_SASA_VERSION:
        raise ValueError(
            f"T16 amino-acid membership requires pinned biotite=="
            f"{T16_BIOTITE_SASA_VERSION}, got {installed_version!r}; refusing "
            "to fall back to ATOM record-type membership."
        )
    if len(token) > 5:
        _T16_BIOTITE_AA_RESNAME_CACHE[token] = False
        return False
    atom_arr = struc.AtomArray(1)
    atom_arr.res_name[0] = token
    mask = struc.filter_amino_acids(atom_arr)
    result = bool(mask[0])
    _T16_BIOTITE_AA_RESNAME_CACHE[token] = result
    return result


def _validate_t16_residue_key_4(
    value: Any,
    *,
    field_name: str,
) -> tuple[str, int, str, str]:
    """Validate a 4-tuple residue key ``(chain_id, resseq, icode, resname)``."""
    if isinstance(value, Mapping):
        raw_chain = value.get("chain_id")
        raw_resseq = value.get("resseq")
        raw_icode = value.get("icode", "")
        raw_resname = value.get("resname")
    elif isinstance(value, Sequence) and not isinstance(
        value, (str, bytes, bytearray)
    ):
        if len(value) != 4:
            raise ValueError(
                f"{field_name} must be a 4-element sequence "
                f"(chain_id, resseq, icode, resname), got length {len(value)}."
            )
        raw_chain, raw_resseq, raw_icode, raw_resname = value
    else:
        raise ValueError(
            f"{field_name} must be a 4-tuple/list or mapping, got {type(value).__name__}."
        )
    chain_id = _validate_t16_chain_id(raw_chain, field_name=f"{field_name}.chain_id")
    resseq = validate_strict_int(raw_resseq, field_name=f"{field_name}.resseq")
    if not isinstance(raw_icode, str):
        raise ValueError(f"{field_name}.icode must be a str.")
    icode = raw_icode.strip()
    resname = validate_non_empty_str(
        raw_resname,
        field_name=f"{field_name}.resname",
    )
    return (chain_id, resseq, icode, resname)


def _validate_declared_chain_sequences(
    declared_chain_sequences: Mapping[str, Sequence[str]],
    *,
    field_name: str = "declared_chain_sequences",
) -> dict[str, list[str]]:
    if not isinstance(declared_chain_sequences, Mapping) or not declared_chain_sequences:
        raise ValueError(
            f"{field_name} must be a non-empty mapping of chain_id -> residue-name sequence."
        )
    normalized: dict[str, list[str]] = {}
    for raw_chain, raw_seq in declared_chain_sequences.items():
        chain_id = _validate_t16_chain_id(
            raw_chain,
            field_name=f"{field_name}.key",
        )
        if chain_id in normalized:
            raise ValueError(
                f"{field_name} contains duplicate normalized chain_id={chain_id!r}."
            )
        if (
            not isinstance(raw_seq, Sequence)
            or isinstance(raw_seq, (str, bytes, bytearray))
            or len(raw_seq) == 0
        ):
            raise ValueError(
                f"{field_name}[{chain_id!r}] must be a non-empty sequence of residue names."
            )
        seq_list: list[str] = []
        for idx, res in enumerate(raw_seq):
            res_token = validate_non_empty_str(
                res,
                field_name=f"{field_name}[{chain_id!r}][{idx}]",
            )
            if not _is_t16_biotite_amino_acid_resname(res_token):
                raise ValueError(
                    f"{field_name}[{chain_id!r}][{idx}]={res_token!r} is not "
                    "recognized as an amino-acid residue by pinned "
                    f"biotite=={T16_BIOTITE_SASA_VERSION} filter_amino_acids."
                )
            seq_list.append(res_token)
        normalized[chain_id] = seq_list
    return normalized


def _resolve_t16_bound_model_num(
    *,
    model_numbers: Sequence[int],
    bound_model_num: int | None,
    multi_model_handling_policy: str,
) -> int:
    if not model_numbers:
        raise ValueError("Model contains no model_numbers.")
    if len(model_numbers) > 1:
        if (
            multi_model_handling_policy != MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE
            or bound_model_num is None
        ):
            raise ValueError(
                f"Structure contains multiple models {list(model_numbers)}; "
                "T16 sequence and interface projection requires explicit "
                "bound_model_num and multi_model_handling_policy="
                f"{MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE!r}."
            )
        resolved = validate_strict_int(
            bound_model_num,
            field_name="bound_model_num",
        )
        if resolved not in model_numbers:
            raise ValueError(
                f"bound_model_num={resolved} is not present in model_numbers={list(model_numbers)}."
            )
        return resolved
    only_model = model_numbers[0]
    if bound_model_num is None:
        if (
            only_model != 1
            and multi_model_handling_policy != MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE
        ):
            raise ValueError(
                f"Single-model structure has non-default model_num={only_model}; "
                "supply explicit bound_model_num."
            )
        return only_model
    resolved = validate_strict_int(
        bound_model_num,
        field_name="bound_model_num",
    )
    if resolved != only_model:
        raise ValueError(
            f"bound_model_num={resolved} does not match single model_num={only_model}."
        )
    return resolved


def _validate_t16_amino_acid_binary32_coordinates(
    *,
    x: Any,
    y: Any,
    z: Any,
    chain_id: str,
    resseq: int,
    icode: str,
    resname: str,
    atom_name: str,
    bound_model_num: int,
    source_label: str,
) -> None:
    """Reject amino-acid coordinates that become non-finite after IEEE-754 binary32 conversion."""
    x_f64 = validate_finite_number(x, field_name=f"{source_label}.x")
    y_f64 = validate_finite_number(y, field_name=f"{source_label}.y")
    z_f64 = validate_finite_number(z, field_name=f"{source_label}.z")
    with np.errstate(over="ignore", invalid="ignore"):
        coords_f32 = np.asarray([x_f64, y_f64, z_f64], dtype=np.float32)
    if not bool(np.all(np.isfinite(coords_f32))):
        raise ValueError(
            f"T16 amino-acid record (chain={chain_id!r}, resseq={resseq}, "
            f"icode={icode!r}, resname={resname!r}, atom_name={atom_name!r}) "
            f"in {source_label} (bound_model_num={bound_model_num}) has "
            f"binary64 coordinates ({x_f64!r}, {y_f64!r}, {z_f64!r}) that "
            f"overflow to non-finite IEEE-754 binary32 "
            f"({float(coords_f32[0])!r}, {float(coords_f32[1])!r}, "
            f"{float(coords_f32[2])!r}) under pinned "
            f"biotite=={T16_BIOTITE_SASA_VERSION} PDBFile.get_structure "
            "float32 coordinate representation."
        )


def derive_t16_chain_sequence_inventory(
    *,
    model_role: str = "reference",
    model_bytes: bytes | bytearray | memoryview | None = None,
    inventory_record: Mapping[str, Any] | None = None,
    declared_chain_sequences: Mapping[str, Sequence[str]] | None = None,
    observed_protein_chains: Sequence[str] | None = None,
    bound_model_num: int | None = None,
    multi_model_handling_policy: str = MULTI_MODEL_HANDLING_POLICY_SINGLE_MODEL_DEFAULT,
    require_byte_verified_completeness: bool = True,
    expected_model_sha256: str | None = None,
    expected_inventory_sha256: str | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Derive a result-free T16 chain residue-name sequence and coordinate-scope inventory receipt.

    Epistemic and ordering invariants:
    - Amino-acid residue membership for ``T16`` matches the recipe in
      ``t16_interface_quality._protein_chain_sequences`` and ``run_biotite_bsa``,
      evaluating ``biotite.structure.filter_amino_acids`` (pinned ``biotite 1.7.1``)
      on exact source ``resname`` values independent of PDB record type (``ATOM`` vs.
      ``HETATM``). ``HETATM`` amino-acid residues (such as ``MSE`` or ``ALA`` on a
      ``HETATM`` record) are included in ``observed_protein_chains``,
      ``chain_residue_sequences``, and ``protein_heavy_5keys_by_chain`` and are not
      classified as excluded ``heterogen_residue_keys``, while ``ATOM`` non-amino-acid
      residues (such as ``ATOM`` nucleotides ``DA``/``DG``/``A``/``U``) are excluded
      from the protein population and recorded in
      ``non_amino_acid_atom_record_residue_keys``.
    - Observed chain residue-name sequences for ``T16`` follow exact PDB file traversal
      order of amino-acid coordinate records (matching
      ``t16_interface_quality._protein_chain_sequences``).
    - Conformer handling for ``T16`` is explicitly bounded: ``t16_interface_quality.py``
      calls Biotite ``pdb.PDBFile.read(path).get_structure(model=1)`` with default
      ``altloc="first"`` (retaining blank ``altloc`` plus the first labeled alternate
      conformer per residue), which can diverge from ``U07`` occupancy-max selection.
      Stage 3 therefore enforces a stricter supported-input boundary that rejects any
      nonblank ``altloc`` on an amino-acid record (including ``H``/``D`` atoms) in
      ``bound_model_num``.
    - Coordinate representation for ``T16`` is explicitly bounded to pinned
      ``biotite 1.7.1`` ``PDBFile.get_structure`` IEEE-754 ``binary32``
      (``numpy.float32``) storage: while the shared ``U11`` parser accepts any finite
      ``binary64`` coordinate, ``derive_t16_chain_sequence_inventory`` rejects any
      amino-acid record in ``bound_model_num`` whose ``(x, y, z)`` coordinates overflow
      to non-finite ``binary32`` (``±inf``) after ``numpy.float32`` conversion.
    - ``run_biotite_bsa`` passes the full ``filter_amino_acids`` atom slice (including
      ``H``/``D``) to ``biotite.structure.sasa``, whose default ProtOr radii
      (``vdw_radii="ProtOr"``) and ``biotite.structure.filter_heavy``
      (``(array.element != "H") & (array.element != "D")``) assign ``NaN`` / exclude
      only exact uppercase ``"H"`` and ``"D"`` while Biotite's raw PDB parser preserves
      raw element casing from columns 77-78. Because ``phenix_stage3_active_site``
      canonicalizes raw lowercase ``"h"``/``"d"`` to ``"H"``/``"D"`` (``is_hydrogen=True``),
      Stage 3 explicitly rejects raw lowercase ``"h"``/``"d"`` element symbols in PDB
      columns 77-78 on amino-acid records in ``bound_model_num`` before asserting recipe
      equivalence. ``protein_heavy_5keys_by_chain`` binds the effective heavy amino-acid
      5-keys while explicitly recording both total and ``H``/``D`` amino-acid atom counts
      per chain.
    - Sorted 7-key atom inventory order ``(model_num, chain_id, resseq, icode, resname, atom_name, altloc)``
      is NOT observed sequence order (e.g. when insertion codes or non-monotonic ``resseq`` values
      appear). Calling this function with ``model_bytes=None`` and ``declared_chain_sequences=None``
      always raises :class:`ValueError`, even if ``inventory_record`` is supplied.
    - Source completeness requires raw ``model_bytes``. When ``require_byte_verified_completeness=True``
      (default), omitting ``model_bytes`` raises :class:`ValueError`. When
      ``require_byte_verified_completeness=False`` and ``model_bytes=None``, the returned receipt
      stamps ``source_completeness_status = "source_attested_unassessed"``,
      ``source_completeness_verified = False``, ``parent_bytes_verified = False``,
      ``amino_acid_altloc_free_verified = False``,
      ``amino_acid_altloc_status = "unassessed_no_raw_parent_pdb_bytes"``,
      ``amino_acid_hydrogen_element_case_verified = False``, and
      ``amino_acid_hydrogen_element_case_status = "unassessed_no_raw_parent_pdb_bytes"``.
    - When ``model_bytes`` is supplied alongside ``declared_chain_sequences`` or ``inventory_record``,
      both are cross-verified against the raw PDB bytes; any whole-chain omission, extra chain,
      residue mismatch, or sequence order mismatch (such as sorted-resseq order vs. file-traversal
      order) raises :class:`ValueError`.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="derive_t16_chain_sequence_inventory",
    )
    checked_role = validate_non_empty_str(model_role, field_name="model_role")
    if checked_role not in ALLOWED_HEAVY_ATOM_MODEL_ROLES:
        raise ValueError(
            f"model_role must be one of {ALLOWED_HEAVY_ATOM_MODEL_ROLES}, "
            f"got {checked_role!r}."
        )
    checked_mm_policy = validate_non_empty_str(
        multi_model_handling_policy,
        field_name="multi_model_handling_policy",
    )
    if checked_mm_policy not in ALLOWED_MULTI_MODEL_HANDLING_POLICIES:
        raise ValueError(
            f"multi_model_handling_policy must be one of "
            f"{ALLOWED_MULTI_MODEL_HANDLING_POLICIES}, got {checked_mm_policy!r}."
        )
    checked_require_bytes = validate_strict_bool(
        require_byte_verified_completeness,
        field_name="require_byte_verified_completeness",
    )

    if model_bytes is None and declared_chain_sequences is None:
        if inventory_record is not None:
            raise ValueError(
                "Cannot derive T16 observed chain residue-name sequences from a "
                "7-key sorted atom inventory_record without raw model_bytes or "
                "explicit ordered declared_chain_sequences: sorted atom identity "
                "(resseq, icode) is not observed PDB traversal sequence order."
            )
        raise ValueError(
            "derive_t16_chain_sequence_inventory requires model_bytes or "
            "declared_chain_sequences."
        )

    if checked_require_bytes and model_bytes is None:
        raise ValueError(
            "derive_t16_chain_sequence_inventory requires raw model_bytes when "
            "require_byte_verified_completeness=True; source completeness cannot "
            "be established from declared_chain_sequences or a source-attested "
            "inventory_record alone."
        )

    checked_declared_seqs: dict[str, list[str]] | None = None
    if declared_chain_sequences is not None:
        checked_declared_seqs = _validate_declared_chain_sequences(
            declared_chain_sequences,
            field_name="declared_chain_sequences",
        )

    checked_observed_chains: list[str] | None = None
    if observed_protein_chains is not None:
        if (
            not isinstance(observed_protein_chains, Sequence)
            or isinstance(observed_protein_chains, (str, bytes, bytearray))
            or len(observed_protein_chains) == 0
        ):
            raise ValueError(
                "observed_protein_chains must be a non-empty sequence of chain IDs."
            )
        checked_observed_chains = []
        for idx, raw_ch in enumerate(observed_protein_chains):
            ch_id = _validate_t16_chain_id(
                raw_ch,
                field_name=f"observed_protein_chains[{idx}]",
            )
            if ch_id in checked_observed_chains:
                raise ValueError(
                    f"observed_protein_chains contains duplicate chain_id={ch_id!r}."
                )
            checked_observed_chains.append(ch_id)

    if model_bytes is not None:
        if not isinstance(model_bytes, (bytes, bytearray, memoryview)):
            raise ValueError("model_bytes must be bytes-like.")
        raw_bytes = bytes(model_bytes)
        verified_inv = _resolve_verified_inventory_for_heavy_atom_projection(
            model_bytes=raw_bytes,
            inventory_record=inventory_record,
            require_byte_verified_completeness=True,
            expected_model_sha256=expected_model_sha256,
            expected_inventory_sha256=expected_inventory_sha256,
            context=f"derive_t16_chain_sequence_inventory[{checked_role}]",
        )
        model_numbers = [
            validate_strict_int(m, field_name="inventory_record.model_numbers[]")
            for m in verified_inv["model_numbers"]
        ]
        resolved_model_num = _resolve_t16_bound_model_num(
            model_numbers=model_numbers,
            bound_model_num=bound_model_num,
            multi_model_handling_policy=checked_mm_policy,
        )

        try:
            pdb_text = raw_bytes.decode("ascii")
        except UnicodeDecodeError as exc:
            raise ValueError(
                f"model_bytes for {checked_role!r} is not valid ASCII PDB text: {exc}"
            ) from exc
        pdb_lines = pdb_text.splitlines()
        raw_coord_atoms = _parse_raw_pdb_coordinate_lines(pdb_text)
        bound_raw_atoms = [
            a for a in raw_coord_atoms if a["model_num"] == resolved_model_num
        ]
        if not bound_raw_atoms:
            raise ValueError(
                f"No coordinate records found for bound_model_num={resolved_model_num}."
            )

        bound_inv_atoms = [
            a
            for a in verified_inv["atoms"]
            if a["model_num"] == resolved_model_num
        ]
        inv_hetatm_by_norm_rk4: dict[
            tuple[str, int, str, str], tuple[str, bool, bool]
        ] = {}
        inv_non_aa_hetatm_by_rk4: dict[
            tuple[str, int, str, str], bool
        ] = {}
        for a in bound_inv_atoms:
            c_id = _validate_t16_chain_id(
                a["chain_id"],
                field_name="verified_inv.atoms[].chain_id",
            )
            r_seq = int(a["resseq"])
            r_ic = str(a["icode"]).strip()
            exact_r_name = validate_non_empty_str(
                a["resname"],
                field_name="verified_inv.atoms[].resname",
            )
            altloc_val = str(a["altloc"]).strip()
            is_aa = _is_t16_biotite_amino_acid_resname(exact_r_name)
            if is_aa:
                if altloc_val != "":
                    raise ValueError(
                        f"T16 amino-acid record (chain={c_id!r}, resseq={r_seq}, "
                        f"icode={r_ic!r}, resname={exact_r_name!r}, "
                        f"atom_name={a['atom_name']!r}) in "
                        f"bound_model_num={resolved_model_num} has nonblank "
                        f"altloc={altloc_val!r}; t16_interface_quality.py calls "
                        "Biotite get_structure(model=1) with default altloc='first' "
                        "(retaining blank plus first labeled conformer per residue), "
                        "so Stage 3 enforces a stricter supported-input boundary "
                        "rejecting any nonblank amino-acid altloc (including H/D) "
                        "to prevent divergence from U07 occupancy-max selection."
                    )
                _validate_t16_amino_acid_binary32_coordinates(
                    x=a["x"],
                    y=a["y"],
                    z=a["z"],
                    chain_id=c_id,
                    resseq=r_seq,
                    icode=r_ic,
                    resname=exact_r_name,
                    atom_name=str(a["atom_name"]),
                    bound_model_num=resolved_model_num,
                    source_label="verified_inv",
                )
            if a["record_type"] == "HETATM":
                norm_r_name = exact_r_name.upper()
                is_wat = validate_strict_bool(
                    a["is_water"],
                    field_name="verified_inv.atoms[].is_water",
                )
                if (norm_r_name in WATER_RESNAMES) != is_wat:
                    raise ValueError(
                        f"HETATM residue (chain={c_id!r}, resseq={r_seq}, "
                        f"icode={r_ic!r}, resname={exact_r_name!r}) in "
                        f"bound_model_num={resolved_model_num} has "
                        f"is_water={is_wat!r}, which conflicts with normalized "
                        f"residue name {norm_r_name!r} water classification."
                    )
                norm_rk4 = (c_id, r_seq, r_ic, norm_r_name)
                if norm_rk4 in inv_hetatm_by_norm_rk4:
                    prior_exact, prior_wat, prior_aa = inv_hetatm_by_norm_rk4[
                        norm_rk4
                    ]
                    if (
                        prior_exact != exact_r_name
                        or prior_wat != is_wat
                        or prior_aa != is_aa
                    ):
                        raise ValueError(
                            f"Normalized HETATM residue key {norm_rk4} in "
                            f"bound_model_num={resolved_model_num} collides across "
                            f"distinct source residue identities "
                            f"({prior_exact!r}, is_water={prior_wat!r}, is_aa={prior_aa!r}) and "
                            f"({exact_r_name!r}, is_water={is_wat!r}, is_aa={is_aa!r})."
                        )
                else:
                    inv_hetatm_by_norm_rk4[norm_rk4] = (
                        exact_r_name,
                        is_wat,
                        is_aa,
                    )
                if not is_aa:
                    inv_non_aa_hetatm_by_rk4[
                        (c_id, r_seq, r_ic, exact_r_name)
                    ] = is_wat

        observed_protein_chains_list: list[str] = []
        chain_residue_keys_ordered: dict[str, list[tuple[int, str, str]]] = {}
        chain_seen_res_map: dict[str, dict[tuple[int, str], str]] = {}
        chain_last_res_key: dict[str, tuple[int, str] | None] = {}

        heterogen_keys_seen: dict[tuple[str, int, str, str], None] = {}
        water_keys_seen: dict[tuple[str, int, str, str], None] = {}
        hetatm_aa_keys_seen: dict[tuple[str, int, str, str], None] = {}
        non_aa_atom_keys_seen: dict[tuple[str, int, str, str], None] = {}

        for raw_atom in bound_raw_atoms:
            rec_type = raw_atom["record_type"]
            chain_id = _validate_t16_chain_id(
                raw_atom["chain_id"],
                field_name="pdb_atom.chain_id",
            )
            resseq = int(raw_atom["resseq"])
            icode = str(raw_atom["icode"]).strip()
            exact_resname = validate_non_empty_str(
                raw_atom["resname"],
                field_name="pdb_atom.resname",
            )
            raw_altloc = str(raw_atom["altloc"]).strip()
            is_aa = _is_t16_biotite_amino_acid_resname(exact_resname)
            if is_aa:
                if raw_altloc != "":
                    raise ValueError(
                        f"T16 amino-acid record (chain={chain_id!r}, "
                        f"resseq={resseq}, icode={icode!r}, "
                        f"resname={exact_resname!r}, "
                        f"atom_name={raw_atom['atom_name']!r}) in "
                        f"bound_model_num={resolved_model_num} has nonblank "
                        f"altloc={raw_altloc!r}; t16_interface_quality.py calls "
                        "Biotite get_structure(model=1) with default altloc='first' "
                        "(retaining blank plus first labeled conformer per residue), "
                        "so Stage 3 enforces a stricter supported-input boundary "
                        "rejecting any nonblank amino-acid altloc (including H/D) "
                        "to prevent divergence from U07 occupancy-max selection."
                    )
                _validate_t16_amino_acid_binary32_coordinates(
                    x=raw_atom["x"],
                    y=raw_atom["y"],
                    z=raw_atom["z"],
                    chain_id=chain_id,
                    resseq=resseq,
                    icode=icode,
                    resname=exact_resname,
                    atom_name=str(raw_atom["atom_name"]),
                    bound_model_num=resolved_model_num,
                    source_label="raw_pdb",
                )
                line_no = validate_strict_int(
                    raw_atom["line_no"],
                    field_name="pdb_atom.line_no",
                )
                raw_line = pdb_lines[line_no - 1]
                raw_elem_col = raw_line[76:78].strip()
                if (
                    raw_elem_col.upper() in ("H", "D")
                    or raw_atom["element"] in ("H", "D")
                ) and raw_elem_col not in ("H", "D"):
                    raise ValueError(
                        f"T16 amino-acid record (line={line_no}, "
                        f"chain={chain_id!r}, resseq={resseq}, icode={icode!r}, "
                        f"resname={exact_resname!r}, "
                        f"atom_name={raw_atom['atom_name']!r}) in "
                        f"bound_model_num={resolved_model_num} has non-uppercase "
                        f"hydrogen/deuterium element symbol {raw_elem_col!r} in "
                        "PDB columns 77-78; phenix_stage3_active_site "
                        "canonicalizes 'h'/'d' to 'H'/'D' (is_hydrogen=True) "
                        "whereas pinned biotite 1.7.1 (PDBFile.get_structure + "
                        "filter_heavy / sasa) preserves raw element casing and "
                        "excludes only exact uppercase 'H'/'D', so raw "
                        f"element={raw_elem_col!r} on amino-acid records is "
                        "unsupported and rejected."
                    )
                if chain_id not in chain_residue_keys_ordered:
                    observed_protein_chains_list.append(chain_id)
                    chain_residue_keys_ordered[chain_id] = []
                    chain_seen_res_map[chain_id] = {}
                    chain_last_res_key[chain_id] = None
                res_id_2 = (resseq, icode)
                seen_map = chain_seen_res_map[chain_id]
                if res_id_2 not in seen_map:
                    seen_map[res_id_2] = exact_resname
                    chain_residue_keys_ordered[chain_id].append(
                        (resseq, icode, exact_resname)
                    )
                    chain_last_res_key[chain_id] = res_id_2
                else:
                    if seen_map[res_id_2] != exact_resname:
                        raise ValueError(
                            f"Chain {chain_id!r} residue (resseq={resseq}, icode={icode!r}) "
                            f"has conflicting amino-acid residue names "
                            f"{seen_map[res_id_2]!r} and {exact_resname!r} in "
                            f"bound_model_num={resolved_model_num}."
                        )
                    if chain_last_res_key[chain_id] != res_id_2:
                        raise ValueError(
                            f"Chain {chain_id!r} residue (resseq={resseq}, icode={icode!r}) "
                            f"reappears non-contiguously in PDB traversal order in "
                            f"bound_model_num={resolved_model_num}."
                        )
                if rec_type == "HETATM":
                    hetatm_aa_keys_seen[
                        (chain_id, resseq, icode, exact_resname)
                    ] = None
            else:
                rk4_exact = (chain_id, resseq, icode, exact_resname)
                if rec_type == "ATOM":
                    non_aa_atom_keys_seen[rk4_exact] = None
                else:
                    if rk4_exact not in inv_non_aa_hetatm_by_rk4:
                        raise ValueError(
                            f"Raw PDB non-amino-acid HETATM residue {rk4_exact} "
                            "is missing from verified inventory in "
                            f"bound_model_num={resolved_model_num}."
                        )
                    is_water_hetatm = inv_non_aa_hetatm_by_rk4[rk4_exact]
                    if is_water_hetatm:
                        water_keys_seen[rk4_exact] = None
                    else:
                        heterogen_keys_seen[rk4_exact] = None

        if not observed_protein_chains_list:
            raise ValueError(
                f"Model {checked_role!r} (bound_model_num={resolved_model_num}) "
                "contains no amino-acid records matching "
                "biotite.structure.filter_amino_acids."
            )

        if (
            checked_observed_chains is not None
            and checked_observed_chains != observed_protein_chains_list
        ):
            raise ValueError(
                f"observed_protein_chains={checked_observed_chains} does not "
                f"match byte-verified PDB file-traversal chain order "
                f"{observed_protein_chains_list}."
            )

        chain_residue_sequences: dict[str, list[str]] = {}
        chain_residue_records: dict[str, list[dict[str, Any]]] = {}
        traversal_matches_sorted_by_chain: dict[str, bool] = {}
        for chain_id in observed_protein_chains_list:
            ordered_triplets = chain_residue_keys_ordered[chain_id]
            chain_residue_sequences[chain_id] = [
                r_name for (_r_seq, _r_ic, r_name) in ordered_triplets
            ]
            chain_residue_records[chain_id] = [
                {
                    "resseq": r_seq,
                    "icode": r_ic,
                    "resname": r_name,
                }
                for (r_seq, r_ic, r_name) in ordered_triplets
            ]
            sorted_triplets = sorted(
                ordered_triplets,
                key=lambda item: (item[0], item[1]),
            )
            traversal_matches_sorted_by_chain[chain_id] = (
                ordered_triplets == sorted_triplets
            )

        if checked_declared_seqs is not None:
            declared_chains = list(checked_declared_seqs.keys())
            missing_chains = [
                c
                for c in observed_protein_chains_list
                if c not in checked_declared_seqs
            ]
            extra_chains = [
                c for c in declared_chains if c not in chain_residue_sequences
            ]
            if missing_chains or extra_chains:
                raise ValueError(
                    f"declared_chain_sequences chains {declared_chains} do not match "
                    f"byte-verified observed protein chains {observed_protein_chains_list} "
                    f"(missing={missing_chains}, extra={extra_chains})."
                )
            for chain_id in observed_protein_chains_list:
                if checked_declared_seqs[chain_id] != chain_residue_sequences[chain_id]:
                    raise ValueError(
                        f"declared_chain_sequences[{chain_id!r}]="
                        f"{checked_declared_seqs[chain_id]} does not match "
                        f"byte-verified PDB file-traversal sequence "
                        f"{chain_residue_sequences[chain_id]}."
                    )

        protein_heavy_5keys_by_chain: dict[str, list[list[Any]]] = {
            c: [] for c in observed_protein_chains_list
        }
        amino_acid_input_atom_count_by_chain: dict[str, int] = {
            c: 0 for c in observed_protein_chains_list
        }
        amino_acid_hydrogen_or_deuterium_atom_count_by_chain: dict[
            str, int
        ] = {c: 0 for c in observed_protein_chains_list}
        seen_aa_heavy_5keys: set[HeavyAtomComparisonKey5] = set()
        for a in bound_inv_atoms:
            exact_r_name = validate_non_empty_str(
                a["resname"],
                field_name="verified_inv.atoms[].resname",
            )
            if not _is_t16_biotite_amino_acid_resname(exact_r_name):
                continue
            c_id = _validate_t16_chain_id(
                a["chain_id"],
                field_name="verified_inv.atoms[].chain_id",
            )
            if c_id not in protein_heavy_5keys_by_chain:
                raise ValueError(
                    f"Amino-acid atom on chain {c_id!r} in verified_inv is "
                    "missing from observed_protein_chains_list."
                )
            amino_acid_input_atom_count_by_chain[c_id] += 1
            if validate_strict_bool(
                a["is_hydrogen"],
                field_name="verified_inv.atoms[].is_hydrogen",
            ):
                amino_acid_hydrogen_or_deuterium_atom_count_by_chain[c_id] += 1
                continue
            k5: HeavyAtomComparisonKey5 = (
                c_id,
                int(a["resseq"]),
                str(a["icode"]).strip(),
                exact_r_name,
                validate_non_empty_str(
                    a["atom_name"],
                    field_name="verified_inv.atoms[].atom_name",
                ),
            )
            if k5 in seen_aa_heavy_5keys:
                raise ValueError(
                    f"Duplicate amino-acid heavy-atom 5-key "
                    f"{format_heavy_atom_5key(k5)} in "
                    f"bound_model_num={resolved_model_num}."
                )
            seen_aa_heavy_5keys.add(k5)
            protein_heavy_5keys_by_chain[c_id].append(list(k5))

        protein_heavy_5keys_sha256_by_chain: dict[str, str] = {
            c: _heavy_atom_5key_list_digest(protein_heavy_5keys_by_chain[c])
            for c in observed_protein_chains_list
        }

        heterogen_residue_keys = [
            list(k) for k in sorted(heterogen_keys_seen.keys())
        ]
        water_residue_keys = [list(k) for k in sorted(water_keys_seen.keys())]
        hetatm_amino_acid_residue_keys = [
            list(k) for k in sorted(hetatm_aa_keys_seen.keys())
        ]
        non_amino_acid_atom_record_residue_keys = [
            list(k) for k in sorted(non_aa_atom_keys_seen.keys())
        ]

        parent_model_sha256: str | None = verified_inv["parent_model_sha256"]
        inventory_sha256: str | None = verified_inv["inventory_sha256"]
        parent_bytes_verified = True
        source_completeness_verified = True
        source_completeness_status = T16_SOURCE_COMPLETENESS_VERIFIED_BYTES
        completeness_claim_prohibited = False
        amino_acid_altloc_free_verified = True
        amino_acid_altloc_status = T16_AMINO_ACID_ALTLOC_STATUS_VERIFIED
        amino_acid_hydrogen_element_case_verified = True
        amino_acid_hydrogen_element_case_status = (
            T16_AMINO_ACID_HYDROGEN_CASE_STATUS_VERIFIED
        )
    else:
        assert checked_declared_seqs is not None
        verified_inv_opt: dict[str, Any] | None = None
        if inventory_record is not None:
            verified_inv_opt = verify_parent_atom_inventory_record(
                inventory_record,
                parent_model_bytes=None,
                require_parent_bytes_verified=False,
            )
            if expected_model_sha256 is not None:
                verify_optional_expected_sha256(
                    verified_inv_opt["parent_model_sha256"],
                    expected_model_sha256,
                    field_name="expected_model_sha256",
                )
            if expected_inventory_sha256 is not None:
                verify_optional_expected_sha256(
                    verified_inv_opt["inventory_sha256"],
                    expected_inventory_sha256,
                    field_name="expected_inventory_sha256",
                )
            inv_model_numbers = [
                validate_strict_int(m, field_name="inventory_record.model_numbers[]")
                for m in verified_inv_opt["model_numbers"]
            ]
            resolved_model_num = _resolve_t16_bound_model_num(
                model_numbers=inv_model_numbers,
                bound_model_num=bound_model_num,
                multi_model_handling_policy=checked_mm_policy,
            )
            inv_protein_chains: list[str] = []
            inv_res_by_chain: dict[str, dict[tuple[int, str], str]] = {}
            for atom in verified_inv_opt["atoms"]:
                if atom["model_num"] != resolved_model_num:
                    continue
                atom_resname = validate_non_empty_str(
                    atom["resname"],
                    field_name="inventory_record.atoms[].resname",
                )
                if not _is_t16_biotite_amino_acid_resname(atom_resname):
                    continue
                atom_altloc = str(atom["altloc"]).strip()
                if atom_altloc != "":
                    raise ValueError(
                        f"T16 amino-acid record (chain={atom['chain_id']!r}, "
                        f"resseq={atom['resseq']}, icode={atom['icode']!r}, "
                        f"resname={atom_resname!r}, "
                        f"atom_name={atom['atom_name']!r}) in "
                        f"inventory_record (bound_model_num={resolved_model_num}) "
                        f"has nonblank altloc={atom_altloc!r}; "
                        "t16_interface_quality.py calls Biotite "
                        "get_structure(model=1) with default altloc='first', "
                        "so Stage 3 enforces a stricter supported-input "
                        "boundary rejecting any nonblank amino-acid altloc "
                        "(including H/D) to prevent divergence from U07 "
                        "occupancy-max selection."
                    )
                c_id = _validate_t16_chain_id(
                    atom["chain_id"],
                    field_name="inventory_record.atoms[].chain_id",
                )
                _validate_t16_amino_acid_binary32_coordinates(
                    x=atom["x"],
                    y=atom["y"],
                    z=atom["z"],
                    chain_id=c_id,
                    resseq=int(atom["resseq"]),
                    icode=str(atom["icode"]).strip(),
                    resname=atom_resname,
                    atom_name=str(atom["atom_name"]),
                    bound_model_num=resolved_model_num,
                    source_label="inventory_record",
                )
                if c_id not in inv_res_by_chain:
                    inv_protein_chains.append(c_id)
                    inv_res_by_chain[c_id] = {}
                res_id_2 = (int(atom["resseq"]), str(atom["icode"]).strip())
                if (
                    res_id_2 in inv_res_by_chain[c_id]
                    and inv_res_by_chain[c_id][res_id_2] != atom_resname
                ):
                    raise ValueError(
                        f"inventory_record chain {c_id!r} residue {res_id_2} "
                        f"has conflicting amino-acid residue names "
                        f"{inv_res_by_chain[c_id][res_id_2]!r} and "
                        f"{atom_resname!r}."
                    )
                inv_res_by_chain[c_id][res_id_2] = atom_resname
            if set(checked_declared_seqs.keys()) != set(inv_protein_chains):
                raise ValueError(
                    f"declared_chain_sequences chains {list(checked_declared_seqs.keys())} "
                    f"do not match inventory_record protein chains {inv_protein_chains}."
                )
            for c_id, seq_list in checked_declared_seqs.items():
                inv_multiset = sorted(inv_res_by_chain[c_id].values())
                if sorted(seq_list) != inv_multiset:
                    raise ValueError(
                        f"declared_chain_sequences[{c_id!r}] residue composition "
                        f"does not match inventory_record residues."
                    )
            parent_model_sha256 = verified_inv_opt["parent_model_sha256"]
            inventory_sha256 = verified_inv_opt["inventory_sha256"]
        else:
            if expected_model_sha256 is not None:
                parent_model_sha256 = validate_sha256(
                    expected_model_sha256,
                    field_name="expected_model_sha256",
                )
            else:
                parent_model_sha256 = None
            if expected_inventory_sha256 is not None:
                inventory_sha256 = validate_sha256(
                    expected_inventory_sha256,
                    field_name="expected_inventory_sha256",
                )
            else:
                inventory_sha256 = None
            resolved_model_num = (
                1
                if bound_model_num is None
                else validate_strict_int(
                    bound_model_num,
                    field_name="bound_model_num",
                    min_value=1,
                )
            )

        if checked_observed_chains is not None:
            missing_obs = [
                c
                for c in checked_observed_chains
                if c not in checked_declared_seqs
            ]
            extra_obs = [
                c
                for c in checked_declared_seqs
                if c not in set(checked_observed_chains)
            ]
            if missing_obs or extra_obs:
                raise ValueError(
                    f"observed_protein_chains={checked_observed_chains} and "
                    f"declared_chain_sequences keys {list(checked_declared_seqs.keys())} "
                    f"do not have the same chain membership "
                    f"(missing={missing_obs}, extra={extra_obs})."
                )
            observed_protein_chains_list = list(checked_observed_chains)
        else:
            observed_protein_chains_list = list(checked_declared_seqs.keys())

        chain_residue_sequences = {
            c: list(checked_declared_seqs[c])
            for c in observed_protein_chains_list
        }
        chain_residue_records = {}
        traversal_matches_sorted_by_chain = {}
        protein_heavy_5keys_by_chain = {}
        protein_heavy_5keys_sha256_by_chain = {}
        amino_acid_input_atom_count_by_chain = {}
        amino_acid_hydrogen_or_deuterium_atom_count_by_chain = {}
        heterogen_residue_keys = []
        water_residue_keys = []
        hetatm_amino_acid_residue_keys = []
        non_amino_acid_atom_record_residue_keys = []
        parent_bytes_verified = False
        source_completeness_verified = False
        source_completeness_status = T16_SOURCE_COMPLETENESS_UNASSESSED
        completeness_claim_prohibited = True
        amino_acid_altloc_free_verified = False
        amino_acid_altloc_status = T16_AMINO_ACID_ALTLOC_STATUS_UNASSESSED
        amino_acid_hydrogen_element_case_verified = False
        amino_acid_hydrogen_element_case_status = (
            T16_AMINO_ACID_HYDROGEN_CASE_STATUS_UNASSESSED
        )

    chain_lengths: dict[str, int] = {
        c: len(chain_residue_sequences[c]) for c in observed_protein_chains_list
    }
    chain_sequences_sha256 = canonical_json_sha256(
        {
            "observed_protein_chains": observed_protein_chains_list,
            "chain_residue_sequences": chain_residue_sequences,
        }
    )

    payload: dict[str, Any] = {
        "schema": T16_CHAIN_SEQUENCE_INVENTORY_SCHEMA,
        "task_id": T16_TASK_ID,
        "model_role": checked_role,
        "parent_model_sha256": parent_model_sha256,
        "inventory_sha256": inventory_sha256,
        "bound_model_num": resolved_model_num,
        "multi_model_handling_policy": checked_mm_policy,
        "residue_membership_policy": T16_RESIDUE_MEMBERSHIP_POLICY,
        "residue_membership_tool_version": T16_BIOTITE_SASA_VERSION,
        "conformer_handling_policy": T16_CONFORMER_HANDLING_POLICY,
        "biotite_get_structure_default_altloc_policy": (
            T16_BIOTITE_GET_STRUCTURE_DEFAULT_ALTLOC_POLICY
        ),
        "amino_acid_altloc_free_verified": amino_acid_altloc_free_verified,
        "amino_acid_altloc_status": amino_acid_altloc_status,
        "hydrogen_element_case_policy": T16_HYDROGEN_ELEMENT_CASE_POLICY,
        "amino_acid_hydrogen_element_case_verified": (
            amino_acid_hydrogen_element_case_verified
        ),
        "amino_acid_hydrogen_element_case_status": (
            amino_acid_hydrogen_element_case_status
        ),
        "sasa_input_vs_effective_population_policy": {
            "biotite_version": T16_BIOTITE_SASA_VERSION,
            "biotite_get_structure_default_altloc_policy": (
                T16_BIOTITE_GET_STRUCTURE_DEFAULT_ALTLOC_POLICY
            ),
            "stage3_supported_conformer_boundary": (
                T16_CONFORMER_HANDLING_POLICY
            ),
            "input_array_filter": "biotite.structure.filter_amino_acids",
            "input_array_includes_hydrogen_and_deuterium": True,
            "sasa_vdw_radii_model": T16_SASA_VDW_RADII_MODEL,
            "effective_sasa_excludes_hydrogen_and_deuterium": True,
            "effective_sasa_filter_heavy_requires_uppercase_H_or_D": True,
            "hydrogen_element_case_policy": T16_HYDROGEN_ELEMENT_CASE_POLICY,
            "effective_heavy_5keys_exclude_hydrogen_and_deuterium": True,
        },
        "observed_sequence_order_policy": T16_OBSERVED_SEQUENCE_ORDER_POLICY,
        "sorted_inventory_order_used_as_observed_sequence_order": False,
        "parent_bytes_verified": parent_bytes_verified,
        "source_completeness_verified": source_completeness_verified,
        "source_completeness_status": source_completeness_status,
        "completeness_claim_prohibited": completeness_claim_prohibited,
        "observed_protein_chains": observed_protein_chains_list,
        "chain_lengths": chain_lengths,
        "chain_residue_sequences": chain_residue_sequences,
        "chain_residue_records": chain_residue_records,
        "traversal_matches_sorted_by_chain": traversal_matches_sorted_by_chain,
        "chain_sequences_sha256": chain_sequences_sha256,
        "protein_heavy_5keys_by_chain": protein_heavy_5keys_by_chain,
        "protein_heavy_5keys_sha256_by_chain": protein_heavy_5keys_sha256_by_chain,
        "amino_acid_input_atom_count_by_chain": (
            amino_acid_input_atom_count_by_chain
        ),
        "amino_acid_hydrogen_or_deuterium_atom_count_by_chain": (
            amino_acid_hydrogen_or_deuterium_atom_count_by_chain
        ),
        "hetatm_amino_acid_residue_keys": hetatm_amino_acid_residue_keys,
        "non_amino_acid_atom_record_residue_keys": (
            non_amino_acid_atom_record_residue_keys
        ),
        "heterogen_residue_keys": heterogen_residue_keys,
        "water_residue_keys": water_residue_keys,
        "biological_classification_status": (
            BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED
        ),
        "biological_assembly_completeness_verified": False,
        "whole_assembly_completeness_status": (
            T16_WHOLE_ASSEMBLY_COMPLETENESS_STATUS_UNASSESSED
        ),
        "whole_assembly_mapping_completeness_claimed": False,
        "native_execution_verified": False,
        "trial_interface_outcomes_computed": False,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["inventory_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_t16_chain_sequence_inventory_record(
    record: Mapping[str, Any],
    *,
    model_bytes: bytes | bytearray | memoryview | None = None,
    inventory_record: Mapping[str, Any] | None = None,
    require_byte_verified_completeness: bool = False,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a T16 chain residue-name sequence inventory receipt.

    A receipt digest is never authority for its own ``parent_bytes_verified``,
    ``source_completeness_verified``, ``amino_acid_altloc_free_verified``, or
    ``amino_acid_hydrogen_element_case_verified`` claim:
    any record claiming byte verification (or verified with
    ``require_byte_verified_completeness=True``) requires raw ``model_bytes`` and is
    canonically rebuilt from those bytes. Source-attested unverified records remain
    valid only when ``require_byte_verified_completeness=False`` and ``model_bytes=None``,
    and are also canonically rebuilt so no unknown or outcome fields can survive.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_t16_chain_sequence_inventory_record",
    )
    if not isinstance(record, Mapping):
        raise ValueError("record must be a mapping.")
    _assert_mandatory_result_free_receipt_fields(
        record,
        context="t16_chain_sequence_inventory_record",
    )
    _assert_no_forged_t16_claims(
        record,
        context="t16_chain_sequence_inventory_record",
    )
    schema = validate_non_empty_str(
        record.get("schema"),
        field_name="record.schema",
    )
    if schema != T16_CHAIN_SEQUENCE_INVENTORY_SCHEMA:
        raise ValueError(
            f"record.schema must be {T16_CHAIN_SEQUENCE_INVENTORY_SCHEMA!r}, "
            f"got {schema!r}."
        )
    claimed_sha = validate_sha256(
        record.get("inventory_receipt_sha256"),
        field_name="record.inventory_receipt_sha256",
    )
    without_sha = {
        k: v for k, v in record.items() if k != "inventory_receipt_sha256"
    }
    recomputed_sha = canonical_json_sha256(without_sha)
    if recomputed_sha != claimed_sha:
        raise ValueError(
            f"record.inventory_receipt_sha256={claimed_sha} does not match "
            f"recomputed digest={recomputed_sha}."
        )

    checked_require_bytes = validate_strict_bool(
        require_byte_verified_completeness,
        field_name="require_byte_verified_completeness",
    )
    parent_bytes_verified = validate_strict_bool(
        record.get("parent_bytes_verified"),
        field_name="record.parent_bytes_verified",
    )
    source_completeness_verified = validate_strict_bool(
        record.get("source_completeness_verified"),
        field_name="record.source_completeness_verified",
    )
    completeness_claim_prohibited = validate_strict_bool(
        record.get("completeness_claim_prohibited"),
        field_name="record.completeness_claim_prohibited",
    )
    source_status = validate_non_empty_str(
        record.get("source_completeness_status"),
        field_name="record.source_completeness_status",
    )
    if source_status not in ALLOWED_T16_SOURCE_COMPLETENESS_STATUSES:
        raise ValueError(
            f"record.source_completeness_status must be one of "
            f"{ALLOWED_T16_SOURCE_COMPLETENESS_STATUSES}, got {source_status!r}."
        )
    amino_acid_altloc_free_verified = validate_strict_bool(
        record.get("amino_acid_altloc_free_verified"),
        field_name="record.amino_acid_altloc_free_verified",
    )
    amino_acid_altloc_status = validate_non_empty_str(
        record.get("amino_acid_altloc_status"),
        field_name="record.amino_acid_altloc_status",
    )
    if amino_acid_altloc_status not in ALLOWED_T16_AMINO_ACID_ALTLOC_STATUSES:
        raise ValueError(
            f"record.amino_acid_altloc_status must be one of "
            f"{ALLOWED_T16_AMINO_ACID_ALTLOC_STATUSES}, "
            f"got {amino_acid_altloc_status!r}."
        )
    amino_acid_hydrogen_element_case_verified = validate_strict_bool(
        record.get("amino_acid_hydrogen_element_case_verified"),
        field_name="record.amino_acid_hydrogen_element_case_verified",
    )
    amino_acid_hydrogen_element_case_status = validate_non_empty_str(
        record.get("amino_acid_hydrogen_element_case_status"),
        field_name="record.amino_acid_hydrogen_element_case_status",
    )
    if (
        amino_acid_hydrogen_element_case_status
        not in ALLOWED_T16_AMINO_ACID_HYDROGEN_CASE_STATUSES
    ):
        raise ValueError(
            "record.amino_acid_hydrogen_element_case_status must be one of "
            f"{ALLOWED_T16_AMINO_ACID_HYDROGEN_CASE_STATUSES}, "
            f"got {amino_acid_hydrogen_element_case_status!r}."
        )
    if parent_bytes_verified != source_completeness_verified:
        raise ValueError(
            "record.parent_bytes_verified and record.source_completeness_verified "
            "must agree."
        )
    if amino_acid_altloc_free_verified != parent_bytes_verified:
        raise ValueError(
            "record.amino_acid_altloc_free_verified must agree with "
            "record.parent_bytes_verified; an unverified/attested receipt "
            "cannot assert that an unseen source satisfies the nonblank-altloc "
            "restriction."
        )
    if amino_acid_hydrogen_element_case_verified != parent_bytes_verified:
        raise ValueError(
            "record.amino_acid_hydrogen_element_case_verified must agree with "
            "record.parent_bytes_verified; an unverified/attested receipt "
            "cannot assert raw PDB H/D element-case compatibility without raw "
            "model_bytes."
        )
    if parent_bytes_verified:
        if (
            source_status != T16_SOURCE_COMPLETENESS_VERIFIED_BYTES
            or completeness_claim_prohibited
            or amino_acid_altloc_status != T16_AMINO_ACID_ALTLOC_STATUS_VERIFIED
            or amino_acid_hydrogen_element_case_status
            != T16_AMINO_ACID_HYDROGEN_CASE_STATUS_VERIFIED
        ):
            raise ValueError(
                "Byte-verified T16 sequence inventory has inconsistent "
                "source_completeness_status, completeness_claim_prohibited, "
                "amino_acid_altloc_status, or "
                "amino_acid_hydrogen_element_case_status."
            )
    else:
        if (
            source_status != T16_SOURCE_COMPLETENESS_UNASSESSED
            or not completeness_claim_prohibited
            or amino_acid_altloc_status
            != T16_AMINO_ACID_ALTLOC_STATUS_UNASSESSED
            or amino_acid_hydrogen_element_case_status
            != T16_AMINO_ACID_HYDROGEN_CASE_STATUS_UNASSESSED
        ):
            raise ValueError(
                "Unverified T16 sequence inventory must have "
                f"source_completeness_status={T16_SOURCE_COMPLETENESS_UNASSESSED!r}, "
                "completeness_claim_prohibited=True, "
                f"amino_acid_altloc_status={T16_AMINO_ACID_ALTLOC_STATUS_UNASSESSED!r}, "
                "and amino_acid_hydrogen_element_case_status="
                f"{T16_AMINO_ACID_HYDROGEN_CASE_STATUS_UNASSESSED!r}."
            )

    if checked_require_bytes and not parent_bytes_verified:
        raise ValueError(
            "T16 sequence inventory has parent_bytes_verified=False, but "
            "require_byte_verified_completeness=True."
        )
    if parent_bytes_verified and model_bytes is None:
        raise ValueError(
            "verify_t16_chain_sequence_inventory_record requires raw "
            "model_bytes to verify a record claiming "
            "parent_bytes_verified=True / source_completeness_verified=True; "
            "a receipt hash cannot self-certify byte verification."
        )
    if checked_require_bytes and model_bytes is None:
        raise ValueError(
            "verify_t16_chain_sequence_inventory_record requires raw "
            "model_bytes when require_byte_verified_completeness=True."
        )
    if model_bytes is not None and not parent_bytes_verified:
        raise ValueError(
            "T16 sequence inventory has parent_bytes_verified=False, which "
            "conflicts with byte-verified replay against supplied model_bytes."
        )

    raw_obs_chains = record.get("observed_protein_chains")
    if (
        not isinstance(raw_obs_chains, Sequence)
        or isinstance(raw_obs_chains, (str, bytes, bytearray))
        or len(raw_obs_chains) == 0
    ):
        raise ValueError(
            "record.observed_protein_chains must be a non-empty sequence of chain IDs."
        )
    rec_observed_chains: list[str] = []
    for idx, raw_ch in enumerate(raw_obs_chains):
        ch_id = _validate_t16_chain_id(
            raw_ch,
            field_name=f"record.observed_protein_chains[{idx}]",
        )
        if ch_id in rec_observed_chains:
            raise ValueError(
                f"record.observed_protein_chains contains duplicate chain_id={ch_id!r}."
            )
        rec_observed_chains.append(ch_id)

    declared_seqs = _validate_declared_chain_sequences(
        record.get("chain_residue_sequences"),  # type: ignore[arg-type]
        field_name="record.chain_residue_sequences",
    )
    missing_seq_keys = [
        c for c in rec_observed_chains if c not in declared_seqs
    ]
    extra_seq_keys = [
        c for c in declared_seqs if c not in set(rec_observed_chains)
    ]
    if missing_seq_keys or extra_seq_keys:
        raise ValueError(
            "record.observed_protein_chains and "
            "record.chain_residue_sequences keys do not have the same chain "
            f"membership (missing={missing_seq_keys}, extra={extra_seq_keys})."
        )

    rebuilt = derive_t16_chain_sequence_inventory(
        model_role=validate_non_empty_str(
            record.get("model_role"),
            field_name="record.model_role",
        ),
        model_bytes=model_bytes,
        inventory_record=inventory_record,
        declared_chain_sequences=declared_seqs,
        observed_protein_chains=rec_observed_chains,
        bound_model_num=validate_strict_int(
            record.get("bound_model_num"),
            field_name="record.bound_model_num",
            min_value=1,
        ),
        multi_model_handling_policy=validate_non_empty_str(
            record.get("multi_model_handling_policy"),
            field_name="record.multi_model_handling_policy",
        ),
        require_byte_verified_completeness=(model_bytes is not None),
        expected_model_sha256=(
            record.get("parent_model_sha256")
            if record.get("parent_model_sha256") is not None
            else None
        ),
        expected_inventory_sha256=(
            record.get("inventory_sha256")
            if record.get("inventory_sha256") is not None
            else None
        ),
    )
    cand_dict = dict(record)
    if (
        cand_dict != rebuilt
        or not _strict_inventory_or_receipt_values_equal(cand_dict, rebuilt)
        or canonical_json_bytes(cand_dict) != canonical_json_bytes(rebuilt)
    ):
        raise ValueError(
            "record does not match the canonical recomputed T16 chain "
            "sequence inventory."
        )
    return rebuilt


def _parse_chain_token_list_from_side(
    side_str: str,
    *,
    expected_count: int,
    field_name: str,
) -> list[str]:
    if not isinstance(side_str, str) or not side_str:
        raise ValueError(f"{field_name} must not be empty.")
    if any(ch.isspace() for ch in side_str) or ":" in side_str:
        raise ValueError(
            f"{field_name}={side_str!r} must not contain ':' or whitespace."
        )
    if "," in side_str:
        raw_tokens = side_str.split(",")
        if any(tok == "" for tok in raw_tokens):
            raise ValueError(
                f"{field_name}={side_str!r} contains an empty comma-delimited chain token."
            )
        tokens = [
            _validate_t16_chain_id(tok, field_name=f"{field_name}[]")
            for tok in raw_tokens
        ]
    else:
        tokens = [
            _validate_t16_chain_id(ch, field_name=f"{field_name}[]")
            for ch in side_str
        ]
    if len(tokens) != expected_count:
        raise ValueError(
            f"{field_name} has {len(tokens)} chain IDs {tokens}, expected {expected_count}."
        )
    return tokens


def canonicalize_t16_chain_mapping(
    mapping_spec: str | Mapping[str, Any] | Sequence[Any],
    *,
    selected_candidate_chains: Sequence[str],
    allowed_reference_chains: Sequence[str] | None = None,
    field_name: str = "mapping_spec",
) -> dict[str, Any]:
    """Canonicalize a candidate->reference chain bijection over ``selected_candidate_chains``.

    Every representation of the same bijection (for example ``"XY:AB"``, ``"YX:BA"``,
    ``"X,Y:A,B"``, ``{"Y": "B", "X": "A"}``, or ``[("Y", "B"), ("X", "A")]`` for
    ``selected_candidate_chains = ("X", "Y")``) canonicalizes to the exact same
    ``canonical_mapping_str = "XY:AB"`` and ``candidate_to_reference = {"X": "A", "Y": "B"}``.
    Direct ``candidate -> reference`` dictionaries are distinguished from wrapper
    mappings by ``selected_candidate_chains`` membership and scalar chain-ID value
    shape before wrapper dispatch, and explicit ``candidate_to_reference`` payloads
    are always parsed as direct dictionaries rather than nested wrappers.
    """
    if (
        not isinstance(selected_candidate_chains, Sequence)
        or isinstance(selected_candidate_chains, (str, bytes, bytearray))
        or len(selected_candidate_chains) < 2
    ):
        raise ValueError(
            "selected_candidate_chains must be a sequence of at least 2 chain IDs."
        )
    cand_chains = [
        _validate_t16_chain_id(
            c,
            field_name=f"selected_candidate_chains[{idx}]",
        )
        for idx, c in enumerate(selected_candidate_chains)
    ]
    if len(set(cand_chains)) != len(cand_chains):
        raise ValueError(
            f"selected_candidate_chains contains duplicate chain IDs: {cand_chains}."
        )
    n_chains = len(cand_chains)
    cand_chain_set = set(cand_chains)

    allowed_ref_set: set[str] | None = None
    if allowed_reference_chains is not None:
        if (
            not isinstance(allowed_reference_chains, Sequence)
            or isinstance(allowed_reference_chains, (str, bytes, bytearray))
        ):
            raise ValueError(
                "allowed_reference_chains must be a sequence of chain IDs."
            )
        allowed_ref_list = [
            _validate_t16_chain_id(
                r,
                field_name=f"allowed_reference_chains[{idx}]",
            )
            for idx, r in enumerate(allowed_reference_chains)
        ]
        if len(set(allowed_ref_list)) != len(allowed_ref_list):
            raise ValueError(
                f"allowed_reference_chains contains duplicate chain IDs: {allowed_ref_list}."
            )
        if len(allowed_ref_list) != n_chains:
            raise ValueError(
                f"allowed_reference_chains has {len(allowed_ref_list)} chain IDs "
                f"{allowed_ref_list}, expected {n_chains} matching "
                f"selected_candidate_chains {cand_chains}."
            )
        allowed_ref_set = set(allowed_ref_list)

    def _finalize_from_raw_pairs(
        pairs: Sequence[tuple[str, str]],
        *,
        ctx_field: str,
    ) -> dict[str, Any]:
        cand_to_ref: dict[str, str] = {}
        for c_id, r_id in pairs:
            if c_id in cand_to_ref:
                raise ValueError(
                    f"{ctx_field} assigns candidate chain {c_id!r} multiple times "
                    f"({cand_to_ref[c_id]!r} vs. {r_id!r})."
                )
            cand_to_ref[c_id] = r_id

        if set(cand_to_ref.keys()) != cand_chain_set:
            missing_c = [c for c in cand_chains if c not in cand_to_ref]
            extra_c = [c for c in cand_to_ref if c not in cand_chain_set]
            raise ValueError(
                f"{ctx_field} candidate chains {list(cand_to_ref.keys())} do not "
                f"match selected_candidate_chains {cand_chains} "
                f"(missing={missing_c}, extra={extra_c})."
            )

        ordered_ref_chains = [cand_to_ref[c_id] for c_id in cand_chains]
        if len(set(ordered_ref_chains)) != len(ordered_ref_chains):
            raise ValueError(
                f"{ctx_field} is not a 1-to-1 bijection: multiple candidate chains "
                f"map to the same reference chain in {cand_to_ref}."
            )
        if (
            allowed_ref_set is not None
            and set(ordered_ref_chains) != allowed_ref_set
        ):
            raise ValueError(
                f"{ctx_field} mapped reference chains {ordered_ref_chains} do not "
                f"match expected reference chain set {sorted(allowed_ref_set)}."
            )

        use_compact_format = all(
            len(ch) == 1 and "," not in ch and ":" not in ch
            for ch in (*cand_chains, *ordered_ref_chains)
        )
        if use_compact_format:
            canonical_str = (
                f"{''.join(cand_chains)}:{''.join(ordered_ref_chains)}"
            )
        else:
            canonical_str = (
                f"{','.join(cand_chains)}:{','.join(ordered_ref_chains)}"
            )

        rt_lhs, rt_rhs = canonical_str.split(":")
        if (
            _parse_chain_token_list_from_side(
                rt_lhs,
                expected_count=n_chains,
                field_name=f"{ctx_field}.roundtrip_candidate_side",
            )
            != cand_chains
            or _parse_chain_token_list_from_side(
                rt_rhs,
                expected_count=n_chains,
                field_name=f"{ctx_field}.roundtrip_reference_side",
            )
            != ordered_ref_chains
        ):
            raise ValueError(
                f"Canonical mapping {canonical_str!r} failed round-trip token verification."
            )

        ordered_cand_to_ref = {c_id: cand_to_ref[c_id] for c_id in cand_chains}
        ordered_pairs = [[c_id, cand_to_ref[c_id]] for c_id in cand_chains]
        return {
            "canonical_mapping_str": canonical_str,
            "selected_candidate_chains": cand_chains,
            "mapped_reference_chains": ordered_ref_chains,
            "candidate_to_reference": ordered_cand_to_ref,
            "ordered_pairs": ordered_pairs,
        }

    def _canonicalize_direct_dict(
        direct_map: Mapping[Any, Any],
        *,
        ctx_field: str,
    ) -> dict[str, Any]:
        direct_pairs: list[tuple[str, str]] = []
        for raw_c, raw_r in direct_map.items():
            c_id = _validate_t16_chain_id(
                raw_c,
                field_name=f"{ctx_field}.key",
            )
            r_id = _validate_t16_chain_id(
                raw_r,
                field_name=f"{ctx_field}[{c_id!r}]",
            )
            direct_pairs.append((c_id, r_id))
        return _finalize_from_raw_pairs(direct_pairs, ctx_field=ctx_field)

    raw_pairs: list[tuple[str, str]] = []
    if isinstance(mapping_spec, str):
        if any(ch.isspace() for ch in mapping_spec):
            raise ValueError(
                f"{field_name}={mapping_spec!r} must not contain whitespace."
            )
        parts = mapping_spec.split(":")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise ValueError(
                f"{field_name}={mapping_spec!r} must have format '<cand>:<ref>'."
            )
        lhs_tokens = _parse_chain_token_list_from_side(
            parts[0],
            expected_count=n_chains,
            field_name=f"{field_name}.candidate_side",
        )
        rhs_tokens = _parse_chain_token_list_from_side(
            parts[1],
            expected_count=n_chains,
            field_name=f"{field_name}.reference_side",
        )
        raw_pairs = list(zip(lhs_tokens, rhs_tokens, strict=True))
    elif isinstance(mapping_spec, Mapping):
        wrapper_alias_order = (
            "candidate_to_reference",
            "mapping",
            "chain_mapping",
            "canonical_mapping_str",
            "ordered_pairs",
        )
        wrapper_vocab = set(wrapper_alias_order) | {
            "interface_id",
            "selected_candidate_chains",
            "mapped_reference_chains",
            "declared_selection_basis",
        }
        all_scalar_chain_id_values = len(mapping_spec) > 0 and all(
            isinstance(v, str) and ":" not in v for v in mapping_spec.values()
        )
        is_direct_cand_dict = all_scalar_chain_id_values and (
            set(mapping_spec.keys()) == cand_chain_set
            or any(k in cand_chain_set for k in mapping_spec.keys())
        )
        wrapper_keys: list[str] = []
        if not is_direct_cand_dict and set(mapping_spec.keys()).issubset(
            wrapper_vocab
        ):
            wrapper_keys = [
                wk for wk in wrapper_alias_order if wk in mapping_spec
            ]

        if wrapper_keys:
            canonical_results: list[dict[str, Any]] = []
            for wk in wrapper_keys:
                sub_val = mapping_spec[wk]
                if wk == "candidate_to_reference":
                    if not isinstance(sub_val, Mapping):
                        raise ValueError(
                            f"{field_name}.candidate_to_reference must be a mapping."
                        )
                    canonical_results.append(
                        _canonicalize_direct_dict(
                            sub_val,
                            ctx_field=f"{field_name}.candidate_to_reference",
                        )
                    )
                else:
                    if wk == "canonical_mapping_str" and not isinstance(
                        sub_val, str
                    ):
                        raise ValueError(
                            f"{field_name}.canonical_mapping_str must be a str."
                        )
                    if wk == "ordered_pairs" and (
                        not isinstance(sub_val, Sequence)
                        or isinstance(sub_val, (str, bytes, bytearray))
                    ):
                        raise ValueError(
                            f"{field_name}.ordered_pairs must be a sequence of pairs."
                        )
                    canonical_results.append(
                        canonicalize_t16_chain_mapping(
                            sub_val,
                            selected_candidate_chains=cand_chains,
                            allowed_reference_chains=allowed_reference_chains,
                            field_name=f"{field_name}.{wk}",
                        )
                    )
            first_res = canonical_results[0]
            for other_wk, other_res in zip(
                wrapper_keys[1:], canonical_results[1:], strict=True
            ):
                if other_res != first_res:
                    raise ValueError(
                        f"{field_name}.{other_wk} canonicalizes to "
                        f"{other_res['canonical_mapping_str']!r}, which conflicts "
                        f"with {field_name}.{wrapper_keys[0]}="
                        f"{first_res['canonical_mapping_str']!r}."
                    )
            if "selected_candidate_chains" in mapping_spec:
                raw_sc = mapping_spec["selected_candidate_chains"]
                if (
                    not isinstance(raw_sc, Sequence)
                    or isinstance(raw_sc, (str, bytes, bytearray))
                    or [
                        _validate_t16_chain_id(
                            c,
                            field_name=(
                                f"{field_name}.selected_candidate_chains[{idx}]"
                            ),
                        )
                        for idx, c in enumerate(raw_sc)
                    ]
                    != cand_chains
                ):
                    raise ValueError(
                        f"{field_name}.selected_candidate_chains does not match "
                        f"selected_candidate_chains={cand_chains}."
                    )
            if "mapped_reference_chains" in mapping_spec:
                raw_mr = mapping_spec["mapped_reference_chains"]
                if (
                    not isinstance(raw_mr, Sequence)
                    or isinstance(raw_mr, (str, bytes, bytearray))
                    or [
                        _validate_t16_chain_id(
                            r,
                            field_name=(
                                f"{field_name}.mapped_reference_chains[{idx}]"
                            ),
                        )
                        for idx, r in enumerate(raw_mr)
                    ]
                    != first_res["mapped_reference_chains"]
                ):
                    raise ValueError(
                        f"{field_name}.mapped_reference_chains does not match "
                        f"canonical mapped_reference_chains="
                        f"{first_res['mapped_reference_chains']}."
                    )
            return first_res

        return _canonicalize_direct_dict(mapping_spec, ctx_field=field_name)
    elif isinstance(mapping_spec, Sequence) and not isinstance(
        mapping_spec, (bytes, bytearray)
    ):
        for idx, item in enumerate(mapping_spec):
            if (
                not isinstance(item, Sequence)
                or isinstance(item, (str, bytes, bytearray))
                or len(item) != 2
            ):
                raise ValueError(
                    f"{field_name}[{idx}] must be a 2-element (candidate_chain, reference_chain) pair."
                )
            c_id = _validate_t16_chain_id(
                item[0],
                field_name=f"{field_name}[{idx}][0]",
            )
            r_id = _validate_t16_chain_id(
                item[1],
                field_name=f"{field_name}[{idx}][1]",
            )
            raw_pairs.append((c_id, r_id))
    else:
        raise ValueError(
            f"{field_name} must be a mapping string, dict, or sequence of pairs, "
            f"got {type(mapping_spec).__name__}."
        )

    return _finalize_from_raw_pairs(raw_pairs, ctx_field=field_name)


def compute_t16_expected_sequence_equivalent_mappings(
    *,
    reference_chain_sequences: Mapping[str, Sequence[str]],
    reference_observed_protein_chains: Sequence[str] | None = None,
    selected_candidate_chains: Sequence[str],
    baseline_reference_chains: Sequence[str],
    mapping_scope: str = T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE,
    max_supported_permutations: int = DEFAULT_MAX_SUPPORTED_T16_PERMUTATIONS,
    on_unsupported_permutation_count: str = T16_OVERFLOW_POLICY_REJECT,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Compute exact expected reference sequence-equivalent chain mappings.

    Key invariants:
    - Reference equivalence is determined strictly from ``reference_chain_sequences``
      (reference observed residue-name sequences). Candidate chain mutations, deletions,
      or truncations never reduce expected reference-equivalent controls.
    - Distinguishes ``mapping_scope = "selected_two_chain_interface"`` (the 2-chain
      pair scope of ``t16_interface_quality._sequence_equivalent_mappings``, where any
      additional sequence-identical reference chain outside the pair is recorded in
      ``unselected_equivalent_reference_chains`` and never promoted into whole-assembly
      completeness) from ``mapping_scope = "selected_chain_set_equivalence_classes"``
      (Cartesian product of within-class permutations across $N \\ge 2$ selected chains,
      with exact factorial count $\\prod_j (m_j!)$).
    - Bounded factorial overflow (``expected_permutation_count > max_supported_permutations``)
      is computed before enumeration and either raises :class:`ValueError`
      (``on_unsupported_permutation_count == "reject"``) or records explicit unsupported
      status without silent truncation (``on_unsupported_permutation_count == "record_unsupported"``).
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="compute_t16_expected_sequence_equivalent_mappings",
    )
    checked_ref_seqs = _validate_declared_chain_sequences(
        reference_chain_sequences,
        field_name="reference_chain_sequences",
    )
    if reference_observed_protein_chains is not None:
        if (
            not isinstance(reference_observed_protein_chains, Sequence)
            or isinstance(
                reference_observed_protein_chains, (str, bytes, bytearray)
            )
            or len(reference_observed_protein_chains) == 0
        ):
            raise ValueError(
                "reference_observed_protein_chains must be a non-empty sequence of chain IDs."
            )
        ref_chain_order: list[str] = []
        for idx, raw_ch in enumerate(reference_observed_protein_chains):
            ch_id = _validate_t16_chain_id(
                raw_ch,
                field_name=f"reference_observed_protein_chains[{idx}]",
            )
            if ch_id in ref_chain_order:
                raise ValueError(
                    "reference_observed_protein_chains contains duplicate "
                    f"chain_id={ch_id!r}."
                )
            ref_chain_order.append(ch_id)
        missing_ref_obs = [
            c for c in ref_chain_order if c not in checked_ref_seqs
        ]
        extra_ref_obs = [
            c for c in checked_ref_seqs if c not in set(ref_chain_order)
        ]
        if missing_ref_obs or extra_ref_obs:
            raise ValueError(
                "reference_observed_protein_chains and "
                "reference_chain_sequences keys do not have the same chain "
                f"membership (missing={missing_ref_obs}, extra={extra_ref_obs})."
            )
    else:
        ref_chain_order = list(checked_ref_seqs.keys())
    checked_scope = validate_non_empty_str(
        mapping_scope,
        field_name="mapping_scope",
    )
    if checked_scope not in ALLOWED_T16_MAPPING_SCOPES:
        raise ValueError(
            f"mapping_scope must be one of {ALLOWED_T16_MAPPING_SCOPES}, "
            f"got {checked_scope!r}."
        )
    checked_max_perms = validate_strict_int(
        max_supported_permutations,
        field_name="max_supported_permutations",
    )
    if checked_max_perms < 1:
        raise ValueError(
            f"max_supported_permutations must be >= 1, got {checked_max_perms}."
        )
    checked_overflow_policy = validate_non_empty_str(
        on_unsupported_permutation_count,
        field_name="on_unsupported_permutation_count",
    )
    if checked_overflow_policy not in ALLOWED_T16_OVERFLOW_POLICIES:
        raise ValueError(
            f"on_unsupported_permutation_count must be one of "
            f"{ALLOWED_T16_OVERFLOW_POLICIES}, got {checked_overflow_policy!r}."
        )

    if (
        not isinstance(selected_candidate_chains, Sequence)
        or isinstance(selected_candidate_chains, (str, bytes, bytearray))
        or len(selected_candidate_chains) < 2
    ):
        raise ValueError(
            "selected_candidate_chains must be a sequence of at least 2 chain IDs."
        )
    if (
        not isinstance(baseline_reference_chains, Sequence)
        or isinstance(baseline_reference_chains, (str, bytes, bytearray))
        or len(baseline_reference_chains) < 2
    ):
        raise ValueError(
            "baseline_reference_chains must be a sequence of at least 2 chain IDs."
        )
    if len(selected_candidate_chains) != len(baseline_reference_chains):
        raise ValueError(
            "selected_candidate_chains and baseline_reference_chains must have "
            f"equal cardinality, got {len(selected_candidate_chains)} "
            f"({list(selected_candidate_chains)}) vs. "
            f"{len(baseline_reference_chains)} ({list(baseline_reference_chains)}); "
            "silent truncation is prohibited."
        )

    baseline_canon = canonicalize_t16_chain_mapping(
        list(
            zip(
                selected_candidate_chains,
                baseline_reference_chains,
                strict=True,
            )
        ),
        selected_candidate_chains=selected_candidate_chains,
        allowed_reference_chains=baseline_reference_chains,
        field_name="baseline_mapping",
    )
    cand_chains: list[str] = baseline_canon["selected_candidate_chains"]
    base_ref_chains: list[str] = baseline_canon["mapped_reference_chains"]
    n_chains = len(cand_chains)

    for r_id in base_ref_chains:
        if r_id not in checked_ref_seqs:
            raise ValueError(
                f"baseline_reference_chains entry {r_id!r} is not present in "
                f"reference_chain_sequences {list(checked_ref_seqs.keys())}."
            )

    if checked_scope == T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE and n_chains != 2:
        raise ValueError(
            f"mapping_scope={T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE!r} supports "
            f"exactly 2 selected chains, got {n_chains} ({cand_chains}); use "
            f"mapping_scope={T16_MAPPING_SCOPE_EQUIVALENCE_CLASSES!r} for "
            "multi-chain equivalence classes."
        )

    # Partition baseline_reference_chains into reference sequence-equivalence classes
    # in first-seen baseline order.
    class_order_keys: list[tuple[str, ...]] = []
    class_members_by_seq: dict[tuple[str, ...], list[str]] = {}
    class_positions_by_seq: dict[tuple[str, ...], list[int]] = {}
    for pos_idx, r_id in enumerate(base_ref_chains):
        seq_tuple = tuple(checked_ref_seqs[r_id])
        if seq_tuple not in class_members_by_seq:
            class_order_keys.append(seq_tuple)
            class_members_by_seq[seq_tuple] = []
            class_positions_by_seq[seq_tuple] = []
        class_members_by_seq[seq_tuple].append(r_id)
        class_positions_by_seq[seq_tuple].append(pos_idx)

    equivalence_classes: list[dict[str, Any]] = []
    class_sizes: list[int] = []
    for cls_idx, seq_tuple in enumerate(class_order_keys):
        members = class_members_by_seq[seq_tuple]
        positions = class_positions_by_seq[seq_tuple]
        cls_size = len(members)
        class_sizes.append(cls_size)
        equivalence_classes.append(
            {
                "class_index": cls_idx,
                "reference_chains": list(members),
                "baseline_positions": list(positions),
                "candidate_chains_at_positions": [
                    cand_chains[p] for p in positions
                ],
                "class_size": cls_size,
                "class_factorial": math.factorial(cls_size),
                "residue_count": len(seq_tuple),
                "sequence_sha256": canonical_json_sha256(
                    {"residue_sequence": list(seq_tuple)}
                ),
            }
        )

    expected_permutation_count = math.prod(
        math.factorial(sz) for sz in class_sizes
    )

    selected_ref_set = set(base_ref_chains)
    unselected_equivalent_ref_chains: list[str] = []
    for r_id in ref_chain_order:
        r_seq = checked_ref_seqs[r_id]
        if r_id not in selected_ref_set and tuple(r_seq) in class_members_by_seq:
            unselected_equivalent_ref_chains.append(r_id)

    if expected_permutation_count > checked_max_perms:
        if checked_overflow_policy == T16_OVERFLOW_POLICY_REJECT:
            raise ValueError(
                f"Reference sequence-equivalence class sizes {class_sizes} "
                f"require {expected_permutation_count} Cartesian permutations, "
                f"exceeding max_supported_permutations={checked_max_perms}; "
                "silent truncation is prohibited."
            )
        return {
            "mapping_scope": checked_scope,
            "selected_candidate_chains": cand_chains,
            "baseline_reference_chains": base_ref_chains,
            "baseline_canonical_mapping": baseline_canon["canonical_mapping_str"],
            "reference_equivalence_classes": equivalence_classes,
            "equivalence_class_sizes": class_sizes,
            "expected_permutation_count": expected_permutation_count,
            "max_supported_permutations": checked_max_perms,
            "permutation_enumeration_status": (
                T16_PERMUTATION_ENUMERATION_STATUS_UNSUPPORTED_OVERFLOW
            ),
            "expected_canonical_mappings": [],
            "expected_mapping_records": [],
            "unselected_equivalent_reference_chains": (
                unselected_equivalent_ref_chains
            ),
            "scope_covers_selected_two_chain_pair_only": (
                checked_scope == T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE
            ),
            "whole_assembly_mapping_completeness_claimed": False,
        }

    per_class_perms = [
        list(itertools.permutations(class_members_by_seq[seq_tuple]))
        for seq_tuple in class_order_keys
    ]
    expected_mapping_records: list[dict[str, Any]] = []
    expected_canonical_mappings: list[str] = []
    for combo in itertools.product(*per_class_perms):
        mapped_refs = [""] * n_chains
        for cls_idx, seq_tuple in enumerate(class_order_keys):
            positions = class_positions_by_seq[seq_tuple]
            perm_tuple = combo[cls_idx]
            for p_pos, r_chain in zip(positions, perm_tuple, strict=True):
                mapped_refs[p_pos] = r_chain
        canon_rec = canonicalize_t16_chain_mapping(
            list(zip(cand_chains, mapped_refs, strict=True)),
            selected_candidate_chains=cand_chains,
            allowed_reference_chains=base_ref_chains,
            field_name="enumerated_mapping",
        )
        expected_mapping_records.append(canon_rec)
        expected_canonical_mappings.append(canon_rec["canonical_mapping_str"])

    if checked_scope == T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE:
        all_single_char = all(
            len(ch) == 1 for ch in (*cand_chains, *base_ref_chains)
        )
        if all_single_char:
            helper_mappings = _sequence_equivalent_mappings(
                checked_ref_seqs,
                (cand_chains[0], cand_chains[1]),
                (base_ref_chains[0], base_ref_chains[1]),
            )
            if set(helper_mappings) != set(expected_canonical_mappings) or len(
                helper_mappings
            ) != len(expected_canonical_mappings):
                raise ValueError(
                    "Internal inconsistency between t16_interface_quality."
                    f"_sequence_equivalent_mappings={sorted(helper_mappings)} and "
                    f"expected_canonical_mappings={expected_canonical_mappings}."
                )

    return {
        "mapping_scope": checked_scope,
        "selected_candidate_chains": cand_chains,
        "baseline_reference_chains": base_ref_chains,
        "baseline_canonical_mapping": baseline_canon["canonical_mapping_str"],
        "reference_equivalence_classes": equivalence_classes,
        "equivalence_class_sizes": class_sizes,
        "expected_permutation_count": expected_permutation_count,
        "max_supported_permutations": checked_max_perms,
        "permutation_enumeration_status": (
            T16_PERMUTATION_ENUMERATION_STATUS_COMPLETE
        ),
        "expected_canonical_mappings": expected_canonical_mappings,
        "expected_mapping_records": expected_mapping_records,
        "unselected_equivalent_reference_chains": (
            unselected_equivalent_ref_chains
        ),
        "scope_covers_selected_two_chain_pair_only": (
            checked_scope == T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE
        ),
        "whole_assembly_mapping_completeness_claimed": False,
    }


def build_t16_independent_headline_selection_source_record(
    *,
    target_id: str,
    selected_candidate_chains: Sequence[str],
    headline_interface_id: str,
    headline_mapping: str | Mapping[str, Any] | Sequence[Any],
    selection_reason_kind: str,
    selection_reason: str,
    prerecorded_provenance_id: str,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Build a result-free declared headline interface selection source receipt.

    Receipt digest integrity binds the declared target, selected candidate chains,
    headline interface ID, canonical mapping bijection, selection reason kind,
    selection reason text, and declared provenance identifier. A self-authored source
    receipt and arbitrary ``prerecorded_provenance_id`` label do not themselves prove
    independent preregistration (``independent_prerecorded_provenance_verified = False``,
    ``source_hash_alone_proves_independent_preregistration = False``).
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_t16_independent_headline_selection_source_record",
    )
    checked_target_id = validate_non_empty_str(
        target_id,
        field_name="target_id",
    )
    checked_headline_id = validate_non_empty_str(
        headline_interface_id,
        field_name="headline_interface_id",
    )
    checked_kind = validate_non_empty_str(
        selection_reason_kind,
        field_name="selection_reason_kind",
    )
    if checked_kind in FORBIDDEN_T16_HEADLINE_SELECTION_BASES:
        raise ValueError(
            f"selection_reason_kind={checked_kind!r} is a forbidden headline "
            f"selection basis ({FORBIDDEN_T16_HEADLINE_SELECTION_BASES})."
        )
    if checked_kind not in ALLOWED_T16_HEADLINE_SELECTION_REASON_KINDS:
        raise ValueError(
            f"selection_reason_kind must be one of "
            f"{ALLOWED_T16_HEADLINE_SELECTION_REASON_KINDS}, got {checked_kind!r}."
        )
    checked_reason = _validate_t16_headline_selection_reason(
        selection_reason,
        field_name="selection_reason",
    )
    checked_prov_id = validate_non_empty_str(
        prerecorded_provenance_id,
        field_name="prerecorded_provenance_id",
    )
    canon_map = canonicalize_t16_chain_mapping(
        headline_mapping,
        selected_candidate_chains=selected_candidate_chains,
        field_name="headline_mapping",
    )
    payload: dict[str, Any] = {
        "schema": T16_INDEPENDENT_HEADLINE_SOURCE_SCHEMA,
        "target_id": checked_target_id,
        "selected_candidate_chains": canon_map["selected_candidate_chains"],
        "headline_interface_id": checked_headline_id,
        "headline_canonical_mapping": canon_map["canonical_mapping_str"],
        "headline_candidate_to_reference": canon_map["candidate_to_reference"],
        "selection_reason_kind": checked_kind,
        "selection_reason": checked_reason,
        "prerecorded_provenance_id": checked_prov_id,
        "independent_prerecorded_provenance_verified": False,
        "source_hash_alone_proves_independent_preregistration": False,
        "remaining_pre_execution_authority_requirement": (
            T16_PRE_EXECUTION_HEADLINE_AUTHORITY_REQUIREMENT
        ),
        "headline_selected_by_score_maximization": False,
        "headline_selected_by_submission_order": False,
        "free_text_rationale_proves_independence": False,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["headline_source_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_t16_independent_headline_selection_source_record(
    record: Mapping[str, Any],
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a pre-recorded T16 headline interface selection source receipt."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_t16_independent_headline_selection_source_record",
    )
    if not isinstance(record, Mapping):
        raise ValueError("record must be a mapping.")
    _assert_mandatory_result_free_receipt_fields(
        record,
        context="t16_independent_headline_source_record",
    )
    _assert_no_forged_t16_claims(
        record,
        context="t16_independent_headline_source_record",
    )
    schema = validate_non_empty_str(
        record.get("schema"),
        field_name="record.schema",
    )
    if schema != T16_INDEPENDENT_HEADLINE_SOURCE_SCHEMA:
        raise ValueError(
            f"record.schema must be {T16_INDEPENDENT_HEADLINE_SOURCE_SCHEMA!r}, "
            f"got {schema!r}."
        )
    claimed_sha = validate_sha256(
        record.get("headline_source_receipt_sha256"),
        field_name="record.headline_source_receipt_sha256",
    )
    rebuilt = build_t16_independent_headline_selection_source_record(
        target_id=validate_non_empty_str(
            record.get("target_id"),
            field_name="record.target_id",
        ),
        selected_candidate_chains=record.get("selected_candidate_chains", []),
        headline_interface_id=validate_non_empty_str(
            record.get("headline_interface_id"),
            field_name="record.headline_interface_id",
        ),
        headline_mapping=record.get("headline_canonical_mapping", ""),
        selection_reason_kind=validate_non_empty_str(
            record.get("selection_reason_kind"),
            field_name="record.selection_reason_kind",
        ),
        selection_reason=validate_non_empty_str(
            record.get("selection_reason"),
            field_name="record.selection_reason",
        ),
        prerecorded_provenance_id=validate_non_empty_str(
            record.get("prerecorded_provenance_id"),
            field_name="record.prerecorded_provenance_id",
        ),
    )
    if rebuilt["headline_source_receipt_sha256"] != claimed_sha:
        raise ValueError(
            f"record.headline_source_receipt_sha256={claimed_sha} does not match "
            f"recomputed digest={rebuilt['headline_source_receipt_sha256']}."
        )
    cand_dict = dict(record)
    if (
        cand_dict != rebuilt
        or not _strict_inventory_or_receipt_values_equal(cand_dict, rebuilt)
        or canonical_json_bytes(cand_dict) != canonical_json_bytes(rebuilt)
    ):
        raise ValueError(
            "record does not match the canonical recomputed T16 independent "
            "headline selection source record."
        )
    return rebuilt


def build_t16_symmetric_mapping_and_headline_contract(
    *,
    target_id: str,
    reference_sequence_inventory: Mapping[str, Any] | None = None,
    candidate_sequence_inventory: Mapping[str, Any] | None = None,
    reference_model_bytes: bytes | bytearray | memoryview | None = None,
    candidate_model_bytes: bytes | bytearray | memoryview | None = None,
    selected_candidate_chains: Sequence[str],
    baseline_reference_chains: Sequence[str],
    submitted_mapping_controls: Sequence[Mapping[str, Any] | str],
    headline_interface_id: str | None = None,
    headline_mapping: str | Mapping[str, Any] | Sequence[Any] | None = None,
    headline_selection_reason_kind: str,
    headline_selection_reason: str,
    independent_headline_source_record: Mapping[str, Any] | None = None,
    mapping_scope: str = T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE,
    max_supported_permutations: int = DEFAULT_MAX_SUPPORTED_T16_PERMUTATIONS,
    on_unsupported_permutation_count: str = T16_OVERFLOW_POLICY_REJECT,
    require_byte_verified_completeness: bool = True,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Build a result-free T16 symmetric mapping coverage and independent headline contract."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_t16_symmetric_mapping_and_headline_contract",
    )
    checked_target_id = validate_non_empty_str(
        target_id,
        field_name="target_id",
    )
    checked_require_bytes = validate_strict_bool(
        require_byte_verified_completeness,
        field_name="require_byte_verified_completeness",
    )
    if checked_require_bytes and (
        reference_model_bytes is None or candidate_model_bytes is None
    ):
        raise ValueError(
            "build_t16_symmetric_mapping_and_headline_contract requires raw "
            "reference_model_bytes and candidate_model_bytes when "
            "require_byte_verified_completeness=True."
        )
    if reference_sequence_inventory is not None:
        verified_ref_inv = verify_t16_chain_sequence_inventory_record(
            reference_sequence_inventory,
            model_bytes=reference_model_bytes,
            require_byte_verified_completeness=checked_require_bytes,
        )
        if verified_ref_inv["model_role"] != "reference":
            raise ValueError(
                "reference_sequence_inventory.model_role must be 'reference', "
                f"got {verified_ref_inv['model_role']!r}."
            )
    elif reference_model_bytes is not None:
        verified_ref_inv = derive_t16_chain_sequence_inventory(
            model_role="reference",
            model_bytes=reference_model_bytes,
            require_byte_verified_completeness=True,
        )
    else:
        raise ValueError(
            "build_t16_symmetric_mapping_and_headline_contract requires "
            "reference_sequence_inventory or reference_model_bytes."
        )

    if candidate_sequence_inventory is not None:
        verified_cand_inv = verify_t16_chain_sequence_inventory_record(
            candidate_sequence_inventory,
            model_bytes=candidate_model_bytes,
            require_byte_verified_completeness=checked_require_bytes,
        )
        if verified_cand_inv["model_role"] != "candidate":
            raise ValueError(
                "candidate_sequence_inventory.model_role must be 'candidate', "
                f"got {verified_cand_inv['model_role']!r}."
            )
    elif candidate_model_bytes is not None:
        verified_cand_inv = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=candidate_model_bytes,
            require_byte_verified_completeness=True,
        )
    else:
        raise ValueError(
            "build_t16_symmetric_mapping_and_headline_contract requires "
            "candidate_sequence_inventory or candidate_model_bytes."
        )

    ref_seqs: dict[str, list[str]] = verified_ref_inv[
        "chain_residue_sequences"
    ]
    cand_seqs: dict[str, list[str]] = verified_cand_inv[
        "chain_residue_sequences"
    ]

    expected_info = compute_t16_expected_sequence_equivalent_mappings(
        reference_chain_sequences=ref_seqs,
        reference_observed_protein_chains=verified_ref_inv[
            "observed_protein_chains"
        ],
        selected_candidate_chains=selected_candidate_chains,
        baseline_reference_chains=baseline_reference_chains,
        mapping_scope=mapping_scope,
        max_supported_permutations=max_supported_permutations,
        on_unsupported_permutation_count=on_unsupported_permutation_count,
    )
    cand_chains = expected_info["selected_candidate_chains"]
    base_ref_chains = expected_info["baseline_reference_chains"]

    for c_id in cand_chains:
        if c_id not in cand_seqs:
            raise ValueError(
                f"selected_candidate_chains entry {c_id!r} is not present in "
                f"candidate_sequence_inventory chains {list(cand_seqs.keys())}."
            )

    # Record any candidate vs. baseline reference sequence differences (truncations,
    # deletions, or mutations) and explicitly verify that reference equivalence
    # controls were not reduced by candidate sequence differences.
    candidate_vs_reference_differences: list[dict[str, Any]] = []
    for c_id, r_id in zip(cand_chains, base_ref_chains, strict=True):
        c_seq = cand_seqs[c_id]
        r_seq = ref_seqs[r_id]
        if c_seq != r_seq:
            candidate_vs_reference_differences.append(
                {
                    "candidate_chain": c_id,
                    "baseline_reference_chain": r_id,
                    "candidate_residue_count": len(c_seq),
                    "reference_residue_count": len(r_seq),
                    "length_differs": len(c_seq) != len(r_seq),
                    "sequence_differs": True,
                }
            )

    if (
        not isinstance(submitted_mapping_controls, Sequence)
        or isinstance(submitted_mapping_controls, (str, bytes, bytearray))
        or len(submitted_mapping_controls) == 0
    ):
        raise ValueError(
            "submitted_mapping_controls must be a non-empty sequence of mapping controls."
        )

    submitted_by_canonical: dict[str, dict[str, Any]] = {}
    submitted_by_interface_id: dict[str, str] = {}
    submitted_canonical_order: list[str] = []

    for idx, raw_ctrl in enumerate(submitted_mapping_controls):
        field_ctx = f"submitted_mapping_controls[{idx}]"
        if isinstance(raw_ctrl, str):
            raw_map_spec: Any = raw_ctrl
            raw_iface_id: str | None = None
        elif isinstance(raw_ctrl, Mapping):
            for forbidden_score_key in _FORBIDDEN_T16_OUTCOME_SCORE_KEYS:
                if forbidden_score_key in raw_ctrl:
                    raise ValueError(
                        f"{field_ctx} contains forbidden trial outcome/score field "
                        f"{forbidden_score_key!r}; Stage 3 T16 contracts are result-free."
                    )
            if "declared_selection_basis" in raw_ctrl and raw_ctrl[
                "declared_selection_basis"
            ] in FORBIDDEN_T16_HEADLINE_SELECTION_BASES:
                raise ValueError(
                    f"{field_ctx}.declared_selection_basis="
                    f"{raw_ctrl['declared_selection_basis']!r} is forbidden."
                )
            if any(
                k in raw_ctrl
                for k in (
                    "mapping",
                    "chain_mapping",
                    "candidate_to_reference",
                    "canonical_mapping_str",
                    "ordered_pairs",
                )
            ):
                raw_map_spec = raw_ctrl
            else:
                raise ValueError(
                    f"{field_ctx} must contain 'mapping', 'chain_mapping', "
                    "'candidate_to_reference', 'canonical_mapping_str', or "
                    "'ordered_pairs'."
                )
            raw_iface_id = (
                validate_non_empty_str(
                    raw_ctrl["interface_id"],
                    field_name=f"{field_ctx}.interface_id",
                )
                if raw_ctrl.get("interface_id") is not None
                else None
            )
        else:
            raise ValueError(
                f"{field_ctx} must be a mapping string or dict, got "
                f"{type(raw_ctrl).__name__}."
            )

        canon_ctrl = canonicalize_t16_chain_mapping(
            raw_map_spec,
            selected_candidate_chains=cand_chains,
            allowed_reference_chains=base_ref_chains,
            field_name=field_ctx,
        )
        canon_str = canon_ctrl["canonical_mapping_str"]
        iface_id = raw_iface_id if raw_iface_id is not None else canon_str

        if canon_str in submitted_by_canonical:
            raise ValueError(
                f"Duplicate canonical chain mapping bijection {canon_str!r} in "
                f"{field_ctx} (canonicalized before duplicate check)."
            )
        if iface_id in submitted_by_interface_id:
            raise ValueError(
                f"Duplicate interface_id={iface_id!r} in {field_ctx}."
            )

        submitted_canonical_order.append(canon_str)
        submitted_by_interface_id[iface_id] = canon_str
        submitted_by_canonical[canon_str] = {
            "interface_id": iface_id,
            "canonical_mapping_str": canon_str,
            "selected_candidate_chains": canon_ctrl[
                "selected_candidate_chains"
            ],
            "mapped_reference_chains": canon_ctrl["mapped_reference_chains"],
            "candidate_to_reference": canon_ctrl["candidate_to_reference"],
            "ordered_pairs": canon_ctrl["ordered_pairs"],
        }

    expected_canonical_list: list[str] = expected_info[
        "expected_canonical_mappings"
    ]
    enum_status: str = expected_info["permutation_enumeration_status"]

    if enum_status == T16_PERMUTATION_ENUMERATION_STATUS_COMPLETE:
        missing_mappings = [
            m for m in expected_canonical_list if m not in submitted_by_canonical
        ]
        unexpected_mappings = [
            m for m in submitted_canonical_order if m not in expected_canonical_list
        ]
        if missing_mappings or unexpected_mappings:
            raise ValueError(
                "Submitted T16 mapping controls do not match expected reference "
                f"sequence-equivalent mappings {expected_canonical_list}: "
                f"missing={missing_mappings}, unexpected={unexpected_mappings}."
            )
        canonical_mapping_controls = [
            submitted_by_canonical[m] for m in expected_canonical_list
        ]
        mapping_coverage_verified = True
    else:
        canonical_mapping_controls = [
            submitted_by_canonical[m]
            for m in sorted(submitted_by_canonical.keys())
        ]
        mapping_coverage_verified = False

    # Validate headline selection reason kind and reason
    checked_reason_kind = validate_non_empty_str(
        headline_selection_reason_kind,
        field_name="headline_selection_reason_kind",
    )
    if checked_reason_kind in FORBIDDEN_T16_HEADLINE_SELECTION_BASES:
        raise ValueError(
            f"headline_selection_reason_kind={checked_reason_kind!r} is a "
            "forbidden selection basis (never select headline by DockQ score "
            "maximization or submission/CLI order)."
        )
    if checked_reason_kind not in ALLOWED_T16_HEADLINE_SELECTION_REASON_KINDS:
        raise ValueError(
            f"headline_selection_reason_kind must be one of "
            f"{ALLOWED_T16_HEADLINE_SELECTION_REASON_KINDS}, "
            f"got {checked_reason_kind!r}."
        )
    checked_reason = _validate_t16_headline_selection_reason(
        headline_selection_reason,
        field_name="headline_selection_reason",
    )

    if headline_interface_id is None and headline_mapping is None:
        raise ValueError(
            "At least one of headline_interface_id or headline_mapping must be "
            "explicitly supplied (headline never defaults to submission order)."
        )

    resolved_by_id_canon: str | None = None
    if headline_interface_id is not None:
        checked_h_id = validate_non_empty_str(
            headline_interface_id,
            field_name="headline_interface_id",
        )
        if checked_h_id not in submitted_by_interface_id:
            raise ValueError(
                f"headline_interface_id={checked_h_id!r} is not among submitted "
                f"interface_ids {sorted(submitted_by_interface_id.keys())}."
            )
        resolved_by_id_canon = submitted_by_interface_id[checked_h_id]

    resolved_by_map_canon: str | None = None
    if headline_mapping is not None:
        h_canon = canonicalize_t16_chain_mapping(
            headline_mapping,
            selected_candidate_chains=cand_chains,
            allowed_reference_chains=base_ref_chains,
            field_name="headline_mapping",
        )
        resolved_by_map_canon = h_canon["canonical_mapping_str"]
        if resolved_by_map_canon not in submitted_by_canonical:
            raise ValueError(
                f"headline_mapping={resolved_by_map_canon!r} is not among "
                f"submitted canonical mappings {sorted(submitted_by_canonical.keys())}."
            )

    if (
        resolved_by_id_canon is not None
        and resolved_by_map_canon is not None
        and resolved_by_id_canon != resolved_by_map_canon
    ):
        raise ValueError(
            f"headline_interface_id resolves to mapping {resolved_by_id_canon!r}, "
            f"which disagrees with headline_mapping={resolved_by_map_canon!r}."
        )

    final_headline_canon = (
        resolved_by_id_canon
        if resolved_by_id_canon is not None
        else resolved_by_map_canon
    )
    assert final_headline_canon is not None
    headline_ctrl = submitted_by_canonical[final_headline_canon]

    verified_headline_source: dict[str, Any] | None = None
    headline_source_sha256: str | None = None
    if independent_headline_source_record is not None:
        verified_headline_source = (
            verify_t16_independent_headline_selection_source_record(
                independent_headline_source_record
            )
        )
        if verified_headline_source["target_id"] != checked_target_id:
            raise ValueError(
                f"independent_headline_source_record.target_id="
                f"{verified_headline_source['target_id']!r} does not match "
                f"target_id={checked_target_id!r}."
            )
        if (
            verified_headline_source["selected_candidate_chains"]
            != cand_chains
        ):
            raise ValueError(
                "independent_headline_source_record.selected_candidate_chains="
                f"{verified_headline_source['selected_candidate_chains']} does "
                f"not match selected_candidate_chains={cand_chains}."
            )
        if (
            verified_headline_source["headline_interface_id"]
            != headline_ctrl["interface_id"]
            or verified_headline_source["headline_canonical_mapping"]
            != headline_ctrl["canonical_mapping_str"]
            or verified_headline_source["headline_candidate_to_reference"]
            != headline_ctrl["candidate_to_reference"]
        ):
            raise ValueError(
                "independent_headline_source_record binding "
                f"({verified_headline_source['headline_interface_id']!r}, "
                f"{verified_headline_source['headline_canonical_mapping']!r}) "
                "does not match resolved headline control "
                f"({headline_ctrl['interface_id']!r}, "
                f"{headline_ctrl['canonical_mapping_str']!r})."
            )
        if (
            verified_headline_source["selection_reason_kind"]
            != checked_reason_kind
        ):
            raise ValueError(
                "independent_headline_source_record.selection_reason_kind="
                f"{verified_headline_source['selection_reason_kind']!r} does not "
                f"match headline_selection_reason_kind={checked_reason_kind!r}."
            )
        if verified_headline_source["selection_reason"] != checked_reason:
            raise ValueError(
                "independent_headline_source_record.selection_reason="
                f"{verified_headline_source['selection_reason']!r} does not "
                f"match headline_selection_reason={checked_reason!r}."
            )
        headline_source_sha256 = verified_headline_source[
            "headline_source_receipt_sha256"
        ]
        headline_independence_status = T16_HEADLINE_INDEPENDENCE_SOURCE_BOUND
        headline_source_binding_status = T16_HEADLINE_SOURCE_BINDING_STATUS_BOUND
        independent_headline_source_bound = True
    else:
        headline_independence_status = T16_HEADLINE_INDEPENDENCE_DECLARED_ONLY
        headline_source_binding_status = T16_HEADLINE_SOURCE_BINDING_STATUS_NONE
        independent_headline_source_bound = False

    both_sources_byte_verified = bool(
        reference_model_bytes is not None
        and candidate_model_bytes is not None
        and verified_ref_inv["source_completeness_verified"]
        and verified_cand_inv["source_completeness_verified"]
    )
    source_completeness_status = (
        T16_SOURCE_COMPLETENESS_VERIFIED_BYTES
        if both_sources_byte_verified
        else T16_SOURCE_COMPLETENESS_UNASSESSED
    )

    headline_selection_block: dict[str, Any] = {
        "headline_interface_id": headline_ctrl["interface_id"],
        "headline_canonical_mapping": headline_ctrl["canonical_mapping_str"],
        "headline_candidate_to_reference": copy.deepcopy(
            headline_ctrl["candidate_to_reference"]
        ),
        "selection_reason_kind": checked_reason_kind,
        "selection_reason": checked_reason,
        "independent_headline_source_bound": independent_headline_source_bound,
        "headline_source_record_bound": independent_headline_source_bound,
        "headline_source_binding_status": headline_source_binding_status,
        "independent_headline_source_sha256": headline_source_sha256,
        "headline_independence_verification_status": (
            headline_independence_status
        ),
        "independent_prerecorded_provenance_verified": False,
        "source_hash_alone_proves_independent_preregistration": False,
        "remaining_pre_execution_authority_requirement": (
            T16_PRE_EXECUTION_HEADLINE_AUTHORITY_REQUIREMENT
        ),
        "headline_selected_by_score_maximization": False,
        "headline_selected_by_submission_order": False,
        "free_text_rationale_proves_independence": False,
    }

    payload: dict[str, Any] = {
        "schema": T16_SYMMETRIC_MAPPING_HEADLINE_CONTRACT_SCHEMA,
        "target_id": checked_target_id,
        "task_id": T16_TASK_ID,
        "evaluation_id": "E10_dockq_capri_interface_quality",
        "co_reported_dockq_metrics": list(T16_DOCKQ_METRIC_IDS),
        "reference_sequence_inventory_sha256": verified_ref_inv[
            "inventory_receipt_sha256"
        ],
        "candidate_sequence_inventory_sha256": verified_cand_inv[
            "inventory_receipt_sha256"
        ],
        "reference_parent_model_sha256": verified_ref_inv[
            "parent_model_sha256"
        ],
        "candidate_parent_model_sha256": verified_cand_inv[
            "parent_model_sha256"
        ],
        "source_completeness_verified": both_sources_byte_verified,
        "source_completeness_status": source_completeness_status,
        "mapping_scope": expected_info["mapping_scope"],
        "selected_candidate_chains": cand_chains,
        "baseline_reference_chains": base_ref_chains,
        "baseline_canonical_mapping": expected_info[
            "baseline_canonical_mapping"
        ],
        "reference_equivalence_classes": expected_info[
            "reference_equivalence_classes"
        ],
        "equivalence_class_sizes": expected_info["equivalence_class_sizes"],
        "expected_permutation_count": expected_info[
            "expected_permutation_count"
        ],
        "max_supported_permutations": expected_info[
            "max_supported_permutations"
        ],
        "on_unsupported_permutation_count": on_unsupported_permutation_count,
        "permutation_enumeration_status": enum_status,
        "expected_canonical_mappings": expected_canonical_list,
        "submitted_canonical_mapping_order": submitted_canonical_order,
        "canonical_mapping_controls": canonical_mapping_controls,
        "mapping_coverage_verified": mapping_coverage_verified,
        "candidate_vs_reference_sequence_differences": (
            candidate_vs_reference_differences
        ),
        "reference_equivalence_preserved_despite_candidate_differences": True,
        "unselected_equivalent_reference_chains": expected_info[
            "unselected_equivalent_reference_chains"
        ],
        "scope_covers_selected_two_chain_pair_only": expected_info[
            "scope_covers_selected_two_chain_pair_only"
        ],
        "whole_assembly_mapping_completeness_claimed": False,
        "biological_assembly_completeness_verified": False,
        "sorted_inventory_order_used_as_observed_sequence_order": False,
        "independent_prerecorded_provenance_verified": False,
        "source_hash_alone_proves_independent_preregistration": False,
        "headline_selection": headline_selection_block,
        "independent_headline_source_record": verified_headline_source,
        "native_dockq_execution_verified": False,
        "native_execution_verified": False,
        "trial_interface_outcomes_computed": False,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["mapping_contract_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_t16_symmetric_mapping_and_headline_contract(
    contract_record: Mapping[str, Any],
    *,
    reference_sequence_inventory: Mapping[str, Any] | None = None,
    candidate_sequence_inventory: Mapping[str, Any] | None = None,
    reference_model_bytes: bytes | bytearray | memoryview | None = None,
    candidate_model_bytes: bytes | bytearray | memoryview | None = None,
    require_byte_verified_completeness: bool = True,
    require_complete_mapping_coverage: bool = False,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a result-free T16 symmetric mapping and headline selection contract receipt."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_t16_symmetric_mapping_and_headline_contract",
    )
    if not isinstance(contract_record, Mapping):
        raise ValueError("contract_record must be a mapping.")
    _assert_mandatory_result_free_receipt_fields(
        contract_record,
        context="t16_symmetric_mapping_and_headline_contract",
    )
    _assert_no_forged_t16_claims(
        contract_record,
        context="t16_symmetric_mapping_and_headline_contract",
    )
    schema = validate_non_empty_str(
        contract_record.get("schema"),
        field_name="contract_record.schema",
    )
    if schema != T16_SYMMETRIC_MAPPING_HEADLINE_CONTRACT_SCHEMA:
        raise ValueError(
            f"contract_record.schema must be "
            f"{T16_SYMMETRIC_MAPPING_HEADLINE_CONTRACT_SCHEMA!r}, got {schema!r}."
        )
    claimed_sha = validate_sha256(
        contract_record.get("mapping_contract_receipt_sha256"),
        field_name="contract_record.mapping_contract_receipt_sha256",
    )
    without_sha = {
        k: v
        for k, v in contract_record.items()
        if k != "mapping_contract_receipt_sha256"
    }
    recomputed_sha = canonical_json_sha256(without_sha)
    if recomputed_sha != claimed_sha:
        raise ValueError(
            f"contract_record.mapping_contract_receipt_sha256={claimed_sha} "
            f"does not match recomputed digest={recomputed_sha}."
        )

    checked_require_bytes = validate_strict_bool(
        require_byte_verified_completeness,
        field_name="require_byte_verified_completeness",
    )
    claimed_source_verified = validate_strict_bool(
        contract_record.get("source_completeness_verified"),
        field_name="contract_record.source_completeness_verified",
    )
    if (claimed_source_verified or checked_require_bytes) and (
        reference_model_bytes is None or candidate_model_bytes is None
    ):
        raise ValueError(
            "verify_t16_symmetric_mapping_and_headline_contract requires raw "
            "reference_model_bytes and candidate_model_bytes when "
            "source_completeness_verified=True or "
            "require_byte_verified_completeness=True."
        )
    checked_require_coverage = validate_strict_bool(
        require_complete_mapping_coverage,
        field_name="require_complete_mapping_coverage",
    )

    headline_block = contract_record.get("headline_selection")
    if not isinstance(headline_block, Mapping):
        raise ValueError("contract_record.headline_selection must be a mapping.")
    headline_ind_status = validate_non_empty_str(
        headline_block.get("headline_independence_verification_status"),
        field_name=(
            "headline_selection.headline_independence_verification_status"
        ),
    )
    if headline_ind_status not in ALLOWED_T16_HEADLINE_INDEPENDENCE_STATUSES:
        raise ValueError(
            "headline_selection.headline_independence_verification_status "
            f"must be one of {ALLOWED_T16_HEADLINE_INDEPENDENCE_STATUSES}, "
            f"got {headline_ind_status!r}."
        )
    headline_bind_status = validate_non_empty_str(
        headline_block.get("headline_source_binding_status"),
        field_name="headline_selection.headline_source_binding_status",
    )
    if headline_bind_status not in ALLOWED_T16_HEADLINE_SOURCE_BINDING_STATUSES:
        raise ValueError(
            "headline_selection.headline_source_binding_status must be one of "
            f"{ALLOWED_T16_HEADLINE_SOURCE_BINDING_STATUSES}, "
            f"got {headline_bind_status!r}."
        )

    submitted_order = contract_record.get("submitted_canonical_mapping_order")
    controls_list = contract_record.get("canonical_mapping_controls")
    if (
        not isinstance(submitted_order, Sequence)
        or isinstance(submitted_order, (str, bytes, bytearray))
        or not isinstance(controls_list, Sequence)
        or isinstance(controls_list, (str, bytes, bytearray))
    ):
        raise ValueError(
            "contract_record must contain submitted_canonical_mapping_order "
            "and canonical_mapping_controls lists."
        )
    ctrl_by_canon = {
        c["canonical_mapping_str"]: {
            "interface_id": c["interface_id"],
            "mapping": c["canonical_mapping_str"],
        }
        for c in controls_list
        if isinstance(c, Mapping)
        and "canonical_mapping_str" in c
        and "interface_id" in c
    }
    reconstructed_submitted = [
        ctrl_by_canon[m] for m in submitted_order if m in ctrl_by_canon
    ]
    if len(reconstructed_submitted) != len(submitted_order):
        raise ValueError(
            "contract_record.submitted_canonical_mapping_order entries are "
            "inconsistent with canonical_mapping_controls."
        )

    rebuilt = build_t16_symmetric_mapping_and_headline_contract(
        target_id=validate_non_empty_str(
            contract_record.get("target_id"),
            field_name="contract_record.target_id",
        ),
        reference_sequence_inventory=reference_sequence_inventory,
        candidate_sequence_inventory=candidate_sequence_inventory,
        reference_model_bytes=reference_model_bytes,
        candidate_model_bytes=candidate_model_bytes,
        selected_candidate_chains=contract_record.get(
            "selected_candidate_chains", []
        ),
        baseline_reference_chains=contract_record.get(
            "baseline_reference_chains", []
        ),
        submitted_mapping_controls=reconstructed_submitted,
        headline_interface_id=validate_non_empty_str(
            headline_block.get("headline_interface_id"),
            field_name="headline_selection.headline_interface_id",
        ),
        headline_mapping=validate_non_empty_str(
            headline_block.get("headline_canonical_mapping"),
            field_name="headline_selection.headline_canonical_mapping",
        ),
        headline_selection_reason_kind=validate_non_empty_str(
            headline_block.get("selection_reason_kind"),
            field_name="headline_selection.selection_reason_kind",
        ),
        headline_selection_reason=validate_non_empty_str(
            headline_block.get("selection_reason"),
            field_name="headline_selection.selection_reason",
        ),
        independent_headline_source_record=contract_record.get(
            "independent_headline_source_record"
        ),
        mapping_scope=validate_non_empty_str(
            contract_record.get("mapping_scope"),
            field_name="contract_record.mapping_scope",
        ),
        max_supported_permutations=validate_strict_int(
            contract_record.get("max_supported_permutations"),
            field_name="contract_record.max_supported_permutations",
        ),
        on_unsupported_permutation_count=validate_non_empty_str(
            contract_record.get("on_unsupported_permutation_count"),
            field_name="contract_record.on_unsupported_permutation_count",
        ),
        require_byte_verified_completeness=(
            checked_require_bytes or claimed_source_verified
        ),
    )
    if checked_require_coverage and not rebuilt["mapping_coverage_verified"]:
        raise ValueError(
            "contract_record has mapping_coverage_verified=False "
            f"(permutation_enumeration_status={rebuilt['permutation_enumeration_status']!r}), "
            "but require_complete_mapping_coverage=True."
        )
    cand_dict = dict(contract_record)
    if (
        cand_dict != rebuilt
        or not _strict_inventory_or_receipt_values_equal(cand_dict, rebuilt)
        or canonical_json_bytes(cand_dict) != canonical_json_bytes(rebuilt)
    ):
        raise ValueError(
            "contract_record does not match the canonical recomputed T16 "
            "symmetric mapping and headline contract."
        )
    return rebuilt


def _validate_t16_interface_population_descriptor(
    descriptor: Mapping[str, Any],
    *,
    field_name: str,
) -> dict[str, Any]:
    if not isinstance(descriptor, Mapping):
        raise ValueError(f"{field_name} must be a mapping.")
    input_sha256 = validate_sha256(
        descriptor.get("input_model_sha256"),
        field_name=f"{field_name}.input_model_sha256",
    )
    bound_model_num = validate_strict_int(
        descriptor.get("bound_model_num", 1),
        field_name=f"{field_name}.bound_model_num",
    )
    if bound_model_num < 1:
        raise ValueError(f"{field_name}.bound_model_num must be >= 1.")

    raw_chains = descriptor.get("chains")
    if (
        not isinstance(raw_chains, Sequence)
        or isinstance(raw_chains, (str, bytes, bytearray))
        or len(raw_chains) != 2
    ):
        raise ValueError(
            f"{field_name}.chains must be a 2-element sequence of chain IDs."
        )
    chain_1 = _validate_t16_chain_id(
        raw_chains[0],
        field_name=f"{field_name}.chains[0]",
    )
    chain_2 = _validate_t16_chain_id(
        raw_chains[1],
        field_name=f"{field_name}.chains[1]",
    )
    if chain_1 == chain_2:
        raise ValueError(
            f"{field_name}.chains must contain two distinct chain IDs, "
            f"got [{chain_1!r}, {chain_2!r}]."
        )

    assembly_instance_id = validate_non_empty_str(
        descriptor.get("assembly_instance_id"),
        field_name=f"{field_name}.assembly_instance_id",
    )
    sym_op_1 = validate_non_empty_str(
        descriptor.get(
            "chain_1_symmetry_operator",
            T16_IDENTITY_SYMMETRY_OPERATOR,
        ),
        field_name=f"{field_name}.chain_1_symmetry_operator",
    )
    sym_op_2 = validate_non_empty_str(
        descriptor.get(
            "chain_2_symmetry_operator",
            T16_IDENTITY_SYMMETRY_OPERATOR,
        ),
        field_name=f"{field_name}.chain_2_symmetry_operator",
    )
    requires_sym_expansion = validate_strict_bool(
        descriptor.get("requires_symmetry_expansion", False),
        field_name=f"{field_name}.requires_symmetry_expansion",
    )
    is_same_mol_fragment = validate_strict_bool(
        descriptor.get("is_same_molecule_fragment_pair", False),
        field_name=f"{field_name}.is_same_molecule_fragment_pair",
    )
    selection_scope = validate_non_empty_str(
        descriptor.get("selection_scope"),
        field_name=f"{field_name}.selection_scope",
    )

    raw_het = descriptor.get("included_heterogen_residue_keys", [])
    if not isinstance(raw_het, Sequence) or isinstance(
        raw_het, (str, bytes, bytearray)
    ):
        raise ValueError(
            f"{field_name}.included_heterogen_residue_keys must be a sequence."
        )
    het_keys = [
        list(
            _validate_t16_residue_key_4(
                k,
                field_name=f"{field_name}.included_heterogen_residue_keys[{idx}]",
            )
        )
        for idx, k in enumerate(raw_het)
    ]

    raw_wat = descriptor.get("included_water_residue_keys", [])
    if not isinstance(raw_wat, Sequence) or isinstance(
        raw_wat, (str, bytes, bytearray)
    ):
        raise ValueError(
            f"{field_name}.included_water_residue_keys must be a sequence."
        )
    wat_keys = [
        list(
            _validate_t16_residue_key_4(
                k,
                field_name=f"{field_name}.included_water_residue_keys[{idx}]",
            )
        )
        for idx, k in enumerate(raw_wat)
    ]

    raw_5keys = descriptor.get("included_atom_5keys")
    if (
        not isinstance(raw_5keys, Sequence)
        or isinstance(raw_5keys, (str, bytes, bytearray))
        or len(raw_5keys) == 0
    ):
        raise ValueError(
            f"{field_name}.included_atom_5keys must be a non-empty sequence of 5-keys."
        )
    validated_5keys: list[list[Any]] = []
    seen_5keys: set[HeavyAtomComparisonKey5] = set()
    for idx, raw_k in enumerate(raw_5keys):
        k5 = validate_heavy_atom_5key(
            raw_k,
            field_name=f"{field_name}.included_atom_5keys[{idx}]",
        )
        if k5 in seen_5keys:
            raise ValueError(
                f"{field_name}.included_atom_5keys contains duplicate 5-key "
                f"{format_heavy_atom_5key(k5)}."
            )
        seen_5keys.add(k5)
        validated_5keys.append(list(k5))

    return {
        "input_model_sha256": input_sha256,
        "bound_model_num": bound_model_num,
        "chains": [chain_1, chain_2],
        "assembly_instance_id": assembly_instance_id,
        "chain_1_symmetry_operator": sym_op_1,
        "chain_2_symmetry_operator": sym_op_2,
        "requires_symmetry_expansion": requires_sym_expansion,
        "is_same_molecule_fragment_pair": is_same_mol_fragment,
        "selection_scope": selection_scope,
        "included_heterogen_residue_keys": het_keys,
        "included_water_residue_keys": wat_keys,
        "included_atom_5keys": validated_5keys,
        "included_atom_count": len(validated_5keys),
        "included_atom_5keys_sha256": _heavy_atom_5key_list_digest(
            validated_5keys
        ),
    }


def build_t16_bsa_pisa_population_and_arithmetic_contract(
    *,
    target_id: str,
    interface_id: str,
    biotite_population: Mapping[str, Any],
    pisa_population: Mapping[str, Any],
    candidate_sequence_inventory: Mapping[str, Any] | None = None,
    candidate_model_bytes: bytes | bytearray | memoryview | None = None,
    arithmetic_verification_inputs: Mapping[str, Any] | None = None,
    require_matched_population: bool = True,
    require_byte_verified_population: bool = False,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Build a result-free T16 two-sided BSA vs. ``2 * PISA interface_area`` population-binding contract.

    Invariants:
    - Pins Biotite SASA (``biotite SASA 1.7.1``, ``Shrake-Rupley``, ``probe_radius_a = 1.4``,
      ``point_number = 1000``, ``selection_scope = "protein_atoms_only"``,
      reported via ``t16_interface_quality.buried_surface_area(complex_sasa, separated_sasa) = round(separated_sasa_a2 - complex_sasa_a2, 1)``
      with unrounded ``separated_sasa_a2 - complex_sasa_a2`` preserved separately as
      ``recomputed_biotite_unrounded_bsa_a2``) and PISA
      (``PISA/PDBePISA``, ``Lee-Richards``, ``probe_radius_a = 1.4``,
      ``conversion_factor = 2.0``, ``formula = "2.0 * per_side_interface_area_a2"``).
    - Doubling PISA per-side ``interface_area`` is valid ONLY when the Biotite and PISA
      interface populations match across ``input_model_sha256``, ``bound_model_num``,
      the 2-chain pair ``chains``, ``assembly_instance_id``, identity symmetry operators
      (``X,Y,Z`` without symmetry expansion), non-fragment pair status,
      ``protein_atoms_only`` selection scope, excluded heterogen/water residue lists,
      and 1-to-1 ``included_atom_5keys``.
    - Equal numeric two-sided areas (e.g., ``round(2300.0 - 1500.0, 1) == 800.0 == 2.0 * 400.0``)
      NEVER establish comparability when any population dimension differs
      (``convention_equality_alone_sufficient_for_comparability = False``).
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_t16_bsa_pisa_population_and_arithmetic_contract",
    )
    checked_target_id = validate_non_empty_str(
        target_id,
        field_name="target_id",
    )
    checked_interface_id = validate_non_empty_str(
        interface_id,
        field_name="interface_id",
    )
    checked_require_matched = validate_strict_bool(
        require_matched_population,
        field_name="require_matched_population",
    )
    checked_require_bytes = validate_strict_bool(
        require_byte_verified_population,
        field_name="require_byte_verified_population",
    )

    norm_biotite = _validate_t16_interface_population_descriptor(
        biotite_population,
        field_name="biotite_population",
    )
    norm_pisa = _validate_t16_interface_population_descriptor(
        pisa_population,
        field_name="pisa_population",
    )

    population_byte_verified = False
    candidate_inventory_sha256: str | None = None
    verified_cand: dict[str, Any] | None = None
    if checked_require_bytes and candidate_model_bytes is None:
        raise ValueError(
            "require_byte_verified_population=True requires raw "
            "candidate_model_bytes."
        )
    if candidate_sequence_inventory is not None:
        verified_cand = verify_t16_chain_sequence_inventory_record(
            candidate_sequence_inventory,
            model_bytes=candidate_model_bytes,
            require_byte_verified_completeness=checked_require_bytes,
        )
    elif candidate_model_bytes is not None:
        if norm_biotite["bound_model_num"] != norm_pisa["bound_model_num"]:
            raise ValueError(
                "biotite_population.bound_model_num="
                f"{norm_biotite['bound_model_num']} and "
                "pisa_population.bound_model_num="
                f"{norm_pisa['bound_model_num']} must agree when deriving a "
                "byte-verified candidate sequence inventory from "
                "candidate_model_bytes."
            )
        verified_cand = derive_t16_chain_sequence_inventory(
            model_role="candidate",
            model_bytes=candidate_model_bytes,
            bound_model_num=norm_biotite["bound_model_num"],
            multi_model_handling_policy=MULTI_MODEL_HANDLING_POLICY_EXPLICIT_SLICE,
            require_byte_verified_completeness=True,
        )

    if verified_cand is not None:
        if verified_cand["model_role"] != "candidate":
            raise ValueError(
                "candidate_sequence_inventory.model_role must be 'candidate', "
                f"got {verified_cand['model_role']!r}."
            )
        candidate_inventory_sha256 = verified_cand["inventory_receipt_sha256"]
        if norm_biotite["bound_model_num"] != verified_cand["bound_model_num"]:
            raise ValueError(
                "biotite_population.bound_model_num="
                f"{norm_biotite['bound_model_num']} does not match "
                "candidate_sequence_inventory.bound_model_num="
                f"{verified_cand['bound_model_num']}."
            )
        if norm_pisa["bound_model_num"] != verified_cand["bound_model_num"]:
            raise ValueError(
                "pisa_population.bound_model_num="
                f"{norm_pisa['bound_model_num']} does not match "
                "candidate_sequence_inventory.bound_model_num="
                f"{verified_cand['bound_model_num']}."
            )
        if verified_cand["parent_model_sha256"] is not None:
            if (
                norm_biotite["input_model_sha256"]
                != verified_cand["parent_model_sha256"]
            ):
                raise ValueError(
                    "biotite_population.input_model_sha256="
                    f"{norm_biotite['input_model_sha256']} does not match "
                    "candidate_sequence_inventory.parent_model_sha256="
                    f"{verified_cand['parent_model_sha256']}."
                )
            if (
                norm_pisa["input_model_sha256"]
                != verified_cand["parent_model_sha256"]
            ):
                raise ValueError(
                    "pisa_population.input_model_sha256="
                    f"{norm_pisa['input_model_sha256']} does not match "
                    "candidate_sequence_inventory.parent_model_sha256="
                    f"{verified_cand['parent_model_sha256']}."
                )
        if (
            candidate_model_bytes is not None
            and verified_cand["source_completeness_verified"]
        ):
            expected_pair_5keys: list[list[Any]] = []
            for c_id in norm_biotite["chains"]:
                if c_id not in verified_cand["protein_heavy_5keys_by_chain"]:
                    raise ValueError(
                        f"biotite_population chain {c_id!r} is not present in "
                        "byte-verified candidate_sequence_inventory chains "
                        f"{verified_cand['observed_protein_chains']}."
                    )
                expected_pair_5keys.extend(
                    verified_cand["protein_heavy_5keys_by_chain"][c_id]
                )
            if norm_biotite["included_atom_5keys"] != expected_pair_5keys:
                raise ValueError(
                    "biotite_population.included_atom_5keys does not match "
                    "the byte-verified protein heavy-atom 5-keys for chains "
                    f"{norm_biotite['chains']} in candidate_sequence_inventory."
                )
            if norm_pisa["chains"] == norm_biotite["chains"] and (
                norm_pisa["included_atom_5keys"] == expected_pair_5keys
            ):
                population_byte_verified = True
            elif checked_require_bytes:
                raise ValueError(
                    "pisa_population chains/included_atom_5keys do not match "
                    "the byte-verified protein heavy-atom 5-keys for chains "
                    f"{norm_biotite['chains']} in candidate_sequence_inventory."
                )
    if checked_require_bytes and not population_byte_verified:
        raise ValueError(
            "require_byte_verified_population=True requires "
            "population_byte_verified=True against raw candidate_model_bytes."
        )

    mismatch_reasons: list[str] = []

    input_sha_matched = (
        norm_biotite["input_model_sha256"] == norm_pisa["input_model_sha256"]
    )
    if not input_sha_matched:
        mismatch_reasons.append("input_model_sha256_mismatch")

    bound_model_matched = (
        norm_biotite["bound_model_num"] == norm_pisa["bound_model_num"]
    )
    if not bound_model_matched:
        mismatch_reasons.append("bound_model_num_mismatch")

    chains_matched = norm_biotite["chains"] == norm_pisa["chains"]
    if not chains_matched:
        mismatch_reasons.append("interface_chain_pair_mismatch")

    biotite_chains_set = set(norm_biotite["chains"])
    biotite_atoms_in_pair = all(
        k5[0] in biotite_chains_set
        for k5 in norm_biotite["included_atom_5keys"]
    )
    pisa_chains_set = set(norm_pisa["chains"])
    pisa_atoms_in_pair = all(
        k5[0] in pisa_chains_set for k5 in norm_pisa["included_atom_5keys"]
    )
    if not biotite_atoms_in_pair or not pisa_atoms_in_pair:
        mismatch_reasons.append("included_atom_5keys_outside_declared_chains")

    assembly_matched = (
        norm_biotite["assembly_instance_id"]
        == norm_pisa["assembly_instance_id"]
    )
    if not assembly_matched:
        mismatch_reasons.append("assembly_instance_id_mismatch")

    sym_ops_identity = (
        norm_biotite["chain_1_symmetry_operator"]
        == T16_IDENTITY_SYMMETRY_OPERATOR
        and norm_biotite["chain_2_symmetry_operator"]
        == T16_IDENTITY_SYMMETRY_OPERATOR
        and norm_pisa["chain_1_symmetry_operator"]
        == T16_IDENTITY_SYMMETRY_OPERATOR
        and norm_pisa["chain_2_symmetry_operator"]
        == T16_IDENTITY_SYMMETRY_OPERATOR
        and not norm_biotite["requires_symmetry_expansion"]
        and not norm_pisa["requires_symmetry_expansion"]
    )
    if not sym_ops_identity:
        mismatch_reasons.append(
            "non_identity_symmetry_operator_or_symmetry_expansion_required"
        )

    not_fragment_pair = (
        not norm_biotite["is_same_molecule_fragment_pair"]
        and not norm_pisa["is_same_molecule_fragment_pair"]
    )
    if not not_fragment_pair:
        mismatch_reasons.append("same_molecule_fragment_pair_excluded")

    scope_protein_only = (
        norm_biotite["selection_scope"]
        == T16_INTERFACE_SELECTION_SCOPE_PROTEIN_ONLY
        and norm_pisa["selection_scope"]
        == T16_INTERFACE_SELECTION_SCOPE_PROTEIN_ONLY
    )
    if not scope_protein_only:
        mismatch_reasons.append("selection_scope_not_protein_atoms_only")

    het_excluded_and_matched = (
        len(norm_biotite["included_heterogen_residue_keys"]) == 0
        and len(norm_pisa["included_heterogen_residue_keys"]) == 0
    )
    if not het_excluded_and_matched:
        mismatch_reasons.append("heterogen_residues_included_or_mismatched")

    water_excluded_and_matched = (
        len(norm_biotite["included_water_residue_keys"]) == 0
        and len(norm_pisa["included_water_residue_keys"]) == 0
    )
    if not water_excluded_and_matched:
        mismatch_reasons.append("water_residues_included_or_mismatched")

    atom_5keys_matched = (
        norm_biotite["included_atom_5keys"] == norm_pisa["included_atom_5keys"]
        and norm_biotite["included_atom_5keys_sha256"]
        == norm_pisa["included_atom_5keys_sha256"]
    )
    if not atom_5keys_matched:
        mismatch_reasons.append("included_atom_5keys_mismatch")

    aa_5keys_valid = all(
        _is_t16_biotite_amino_acid_resname(str(k5[3]))
        for k5 in norm_biotite["included_atom_5keys"]
    ) and all(
        _is_t16_biotite_amino_acid_resname(str(k5[3]))
        for k5 in norm_pisa["included_atom_5keys"]
    )
    if not aa_5keys_valid:
        mismatch_reasons.append(
            "non_amino_acid_residue_in_included_atom_5keys"
        )

    exact_population_matched = len(mismatch_reasons) == 0
    if checked_require_matched and not exact_population_matched:
        raise ValueError(
            f"T16 BSA vs. 2*PISA interface population mismatch for "
            f"interface_id={checked_interface_id!r}: {mismatch_reasons}."
        )

    comparability_status = (
        T16_COMPARABILITY_STATUS_COMPARABLE
        if exact_population_matched
        else T16_COMPARABILITY_STATUS_POPULATION_MISMATCH
    )

    population_match_audit: dict[str, Any] = {
        "input_model_sha256_matched": input_sha_matched,
        "bound_model_num_matched": bound_model_matched,
        "chains_matched": chains_matched,
        "atoms_within_declared_chains": (
            biotite_atoms_in_pair and pisa_atoms_in_pair
        ),
        "assembly_instance_matched": assembly_matched,
        "symmetry_operators_matched_and_identity": sym_ops_identity,
        "not_same_molecule_fragment_pair": not_fragment_pair,
        "selection_scope_protein_only_matched": scope_protein_only,
        "atoms_satisfy_biotite_filter_amino_acids": aa_5keys_valid,
        "heterogen_population_matched_and_excluded": het_excluded_and_matched,
        "water_population_matched_and_excluded": water_excluded_and_matched,
        "included_atom_5keys_matched": atom_5keys_matched,
        "exact_population_matched": exact_population_matched,
        "population_byte_verified": population_byte_verified,
        "population_mismatch_reasons": mismatch_reasons,
    }

    arithmetic_audit: dict[str, Any] | None = None
    if arithmetic_verification_inputs is not None:
        if not isinstance(arithmetic_verification_inputs, Mapping):
            raise ValueError("arithmetic_verification_inputs must be a mapping.")
        origin = validate_non_empty_str(
            arithmetic_verification_inputs.get(
                "input_origin",
                T16_SYNTHETIC_ARITHMETIC_INPUT_ORIGIN,
            ),
            field_name="arithmetic_verification_inputs.input_origin",
        )
        if origin != T16_SYNTHETIC_ARITHMETIC_INPUT_ORIGIN:
            raise ValueError(
                "arithmetic_verification_inputs.input_origin must be "
                f"{T16_SYNTHETIC_ARITHMETIC_INPUT_ORIGIN!r} in result-free "
                f"Stage 3 contracts, got {origin!r}."
            )
        sep_sasa = validate_finite_number(
            arithmetic_verification_inputs.get("separated_sasa_a2"),
            field_name="arithmetic_verification_inputs.separated_sasa_a2",
        )
        comp_sasa = validate_finite_number(
            arithmetic_verification_inputs.get("complex_sasa_a2"),
            field_name="arithmetic_verification_inputs.complex_sasa_a2",
        )
        pisa_per_side = validate_finite_number(
            arithmetic_verification_inputs.get("pisa_per_side_interface_area_a2"),
            field_name=(
                "arithmetic_verification_inputs.pisa_per_side_interface_area_a2"
            ),
        )
        if sep_sasa < 0.0 or comp_sasa < 0.0 or pisa_per_side < 0.0:
            raise ValueError(
                "arithmetic_verification_inputs surface areas must be non-negative."
            )
        recomputed_biotite_unrounded_bsa = float(sep_sasa - comp_sasa)
        recomputed_biotite_helper_rounded_bsa = float(
            buried_surface_area(
                complex_sasa=float(comp_sasa),
                separated_sasa=float(sep_sasa),
            )
        )
        recomputed_biotite_bsa = recomputed_biotite_helper_rounded_bsa
        recomputed_pisa_two_sided = float(
            T16_PISA_TWO_SIDED_CONVERSION_FACTOR * pisa_per_side
        )
        if (
            "reported_biotite_bsa_a2" in arithmetic_verification_inputs
            and arithmetic_verification_inputs["reported_biotite_bsa_a2"]
            is not None
        ):
            rep_b = validate_finite_number(
                arithmetic_verification_inputs["reported_biotite_bsa_a2"],
                field_name=(
                    "arithmetic_verification_inputs.reported_biotite_bsa_a2"
                ),
            )
            if abs(rep_b - recomputed_biotite_bsa) > T16_ARITHMETIC_ABS_TOL:
                raise ValueError(
                    f"reported_biotite_bsa_a2={rep_b} does not equal "
                    "buried_surface_area(complex_sasa, separated_sasa) = "
                    "round(separated_sasa_a2 - complex_sasa_a2, 1) = "
                    f"{recomputed_biotite_bsa} "
                    f"(unrounded separated_sasa_a2 - complex_sasa_a2 = "
                    f"{recomputed_biotite_unrounded_bsa})."
                )
        else:
            rep_b = recomputed_biotite_bsa

        if (
            "reported_biotite_helper_rounded_bsa_a2"
            in arithmetic_verification_inputs
            and arithmetic_verification_inputs[
                "reported_biotite_helper_rounded_bsa_a2"
            ]
            is not None
        ):
            rep_b_round = validate_finite_number(
                arithmetic_verification_inputs[
                    "reported_biotite_helper_rounded_bsa_a2"
                ],
                field_name=(
                    "arithmetic_verification_inputs."
                    "reported_biotite_helper_rounded_bsa_a2"
                ),
            )
            if (
                abs(rep_b_round - recomputed_biotite_helper_rounded_bsa)
                > T16_ARITHMETIC_ABS_TOL
            ):
                raise ValueError(
                    f"reported_biotite_helper_rounded_bsa_a2={rep_b_round} "
                    "does not equal buried_surface_area(complex_sasa, "
                    f"separated_sasa) = {recomputed_biotite_helper_rounded_bsa}."
                )
        else:
            rep_b_round = recomputed_biotite_helper_rounded_bsa

        if (
            "reported_pisa_two_sided_bsa_a2" in arithmetic_verification_inputs
            and arithmetic_verification_inputs["reported_pisa_two_sided_bsa_a2"]
            is not None
        ):
            rep_p = validate_finite_number(
                arithmetic_verification_inputs[
                    "reported_pisa_two_sided_bsa_a2"
                ],
                field_name=(
                    "arithmetic_verification_inputs.reported_pisa_two_sided_bsa_a2"
                ),
            )
            if abs(rep_p - recomputed_pisa_two_sided) > T16_ARITHMETIC_ABS_TOL:
                raise ValueError(
                    f"reported_pisa_two_sided_bsa_a2={rep_p} does not equal "
                    f"2.0 * pisa_per_side_interface_area_a2 = "
                    f"{recomputed_pisa_two_sided}."
                )
        else:
            rep_p = recomputed_pisa_two_sided

        two_sided_diff = float(
            abs(recomputed_biotite_bsa - recomputed_pisa_two_sided)
        )
        helper_rounded_two_sided_diff = float(
            abs(
                recomputed_biotite_helper_rounded_bsa
                - recomputed_pisa_two_sided
            )
        )
        unrounded_two_sided_diff = float(
            abs(recomputed_biotite_unrounded_bsa - recomputed_pisa_two_sided)
        )
        unrounded_equals_helper_rounded = (
            abs(
                recomputed_biotite_unrounded_bsa
                - recomputed_biotite_helper_rounded_bsa
            )
            <= T16_ARITHMETIC_ABS_TOL
        )
        numeric_two_sided_equal = two_sided_diff <= T16_ARITHMETIC_ABS_TOL
        unrounded_numeric_two_sided_equal = (
            unrounded_two_sided_diff <= T16_ARITHMETIC_ABS_TOL
        )
        arithmetic_audit = {
            "input_origin": origin,
            "separated_sasa_a2": float(sep_sasa),
            "complex_sasa_a2": float(comp_sasa),
            "recomputed_biotite_two_sided_bsa_a2": recomputed_biotite_bsa,
            "recomputed_biotite_unrounded_bsa_a2": (
                recomputed_biotite_unrounded_bsa
            ),
            "recomputed_biotite_helper_rounded_bsa_a2": (
                recomputed_biotite_helper_rounded_bsa
            ),
            "biotite_unrounded_equals_helper_rounded": bool(
                unrounded_equals_helper_rounded
            ),
            "reported_biotite_bsa_a2": float(rep_b),
            "reported_biotite_helper_rounded_bsa_a2": float(rep_b_round),
            "pisa_per_side_interface_area_a2": float(pisa_per_side),
            "pisa_two_sided_conversion_factor": (
                T16_PISA_TWO_SIDED_CONVERSION_FACTOR
            ),
            "recomputed_pisa_two_sided_bsa_a2": recomputed_pisa_two_sided,
            "reported_pisa_two_sided_bsa_a2": float(rep_p),
            "two_sided_abs_difference_a2": two_sided_diff,
            "helper_rounded_two_sided_abs_difference_a2": (
                helper_rounded_two_sided_diff
            ),
            "unrounded_two_sided_abs_difference_a2": unrounded_two_sided_diff,
            "numeric_two_sided_areas_equal": numeric_two_sided_equal,
            "unrounded_numeric_two_sided_areas_equal": bool(
                unrounded_numeric_two_sided_equal
            ),
            "comparable_after_population_and_convention_check": bool(
                exact_population_matched
            ),
            "convention_equality_alone_sufficient_for_comparability": False,
        }

    biotite_spec: dict[str, Any] = {
        "tool": T16_BIOTITE_SASA_TOOL,
        "tool_version": T16_BIOTITE_SASA_VERSION,
        "algorithm": T16_BIOTITE_SASA_ALGORITHM,
        "probe_radius_a": T16_BIOTITE_SASA_PROBE_RADIUS_A,
        "point_number": T16_BIOTITE_SASA_POINT_NUMBER,
        "selection_scope": T16_INTERFACE_SELECTION_SCOPE_PROTEIN_ONLY,
        "input_array_filter": "biotite.structure.filter_amino_acids",
        "sasa_vdw_radii_model": T16_SASA_VDW_RADII_MODEL,
        "effective_sasa_excludes_hydrogen_and_deuterium": True,
        "effective_sasa_filter_heavy_requires_uppercase_H_or_D": True,
        "hydrogen_element_case_policy": T16_HYDROGEN_ELEMENT_CASE_POLICY,
        "biotite_get_structure_default_altloc_policy": (
            T16_BIOTITE_GET_STRUCTURE_DEFAULT_ALTLOC_POLICY
        ),
        "conformer_handling_policy": T16_CONFORMER_HANDLING_POLICY,
        "area_convention": "two_sided_buried_surface_area",
        "formula": T16_BIOTITE_BSA_FORMULA,
        "unrounded_formula": T16_BIOTITE_BSA_FORMULA,
        "reported_value_formula": (
            "round(separated_sasa_a2 - complex_sasa_a2, 1)"
        ),
        "helper_rounded_formula": (
            "round(separated_sasa_a2 - complex_sasa_a2, 1)"
        ),
        "helper_function": (
            "t16_interface_quality.buried_surface_area(complex_sasa, separated_sasa)"
        ),
        "reported_bsa_uses_helper_1_decimal_rounding": True,
    }
    pisa_spec: dict[str, Any] = {
        "tool": T16_PISA_TOOL,
        "surface_method": T16_PISA_SURFACE_METHOD,
        "probe_radius_a": T16_PISA_PROBE_RADIUS_A,
        "raw_output_convention": "per_side_interface_area",
        "two_sided_conversion_factor": T16_PISA_TWO_SIDED_CONVERSION_FACTOR,
        "converted_area_convention": "two_sided_buried_surface_area",
        "formula": T16_PISA_TWO_SIDED_FORMULA,
    }

    payload: dict[str, Any] = {
        "schema": T16_BSA_PISA_POPULATION_CONTRACT_SCHEMA,
        "target_id": checked_target_id,
        "task_id": T16_TASK_ID,
        "evaluation_id": "E11_buried_surface_area_pisa",
        "metric_id": T16_BSA_METRIC_ID,
        "interface_id": checked_interface_id,
        "candidate_sequence_inventory_sha256": candidate_inventory_sha256,
        "biotite_sasa_channel_spec": biotite_spec,
        "pisa_interface_channel_spec": pisa_spec,
        "biotite_population": norm_biotite,
        "pisa_population": norm_pisa,
        "population_match_audit": population_match_audit,
        "require_matched_population": checked_require_matched,
        "require_byte_verified_population": checked_require_bytes,
        "cross_oracle_comparability_status": comparability_status,
        "convention_equality_alone_sufficient_for_comparability": False,
        "arithmetic_verification": arithmetic_audit,
        "native_pisa_execution_verified": False,
        "native_execution_verified": False,
        "trial_interface_outcomes_computed": False,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["bsa_pisa_contract_receipt_sha256"] = canonical_json_sha256(
        stamped
    )
    return stamped


def verify_t16_bsa_pisa_population_and_arithmetic_contract(
    contract_record: Mapping[str, Any],
    *,
    candidate_sequence_inventory: Mapping[str, Any] | None = None,
    candidate_model_bytes: bytes | bytearray | memoryview | None = None,
    require_matched_population: bool = True,
    require_byte_verified_population: bool = False,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a result-free T16 two-sided BSA vs. ``2 * PISA interface_area`` population contract."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_t16_bsa_pisa_population_and_arithmetic_contract",
    )
    if not isinstance(contract_record, Mapping):
        raise ValueError("contract_record must be a mapping.")
    _assert_mandatory_result_free_receipt_fields(
        contract_record,
        context="t16_bsa_pisa_population_and_arithmetic_contract",
    )
    _assert_no_forged_t16_claims(
        contract_record,
        context="t16_bsa_pisa_population_and_arithmetic_contract",
    )
    schema = validate_non_empty_str(
        contract_record.get("schema"),
        field_name="contract_record.schema",
    )
    if schema != T16_BSA_PISA_POPULATION_CONTRACT_SCHEMA:
        raise ValueError(
            f"contract_record.schema must be "
            f"{T16_BSA_PISA_POPULATION_CONTRACT_SCHEMA!r}, got {schema!r}."
        )
    claimed_sha = validate_sha256(
        contract_record.get("bsa_pisa_contract_receipt_sha256"),
        field_name="contract_record.bsa_pisa_contract_receipt_sha256",
    )
    without_sha = {
        k: v
        for k, v in contract_record.items()
        if k != "bsa_pisa_contract_receipt_sha256"
    }
    recomputed_sha = canonical_json_sha256(without_sha)
    if recomputed_sha != claimed_sha:
        raise ValueError(
            f"contract_record.bsa_pisa_contract_receipt_sha256={claimed_sha} "
            f"does not match recomputed digest={recomputed_sha}."
        )

    audit_block = contract_record.get("population_match_audit")
    if not isinstance(audit_block, Mapping):
        raise ValueError(
            "contract_record.population_match_audit must be a mapping."
        )
    claimed_pop_byte_verified = validate_strict_bool(
        audit_block.get("population_byte_verified"),
        field_name="population_match_audit.population_byte_verified",
    )
    rec_req_bytes = validate_strict_bool(
        contract_record.get("require_byte_verified_population"),
        field_name="contract_record.require_byte_verified_population",
    )
    checked_req_matched = validate_strict_bool(
        require_matched_population,
        field_name="require_matched_population",
    )
    checked_req_bytes = validate_strict_bool(
        require_byte_verified_population,
        field_name="require_byte_verified_population",
    )
    if (
        claimed_pop_byte_verified or rec_req_bytes or checked_req_bytes
    ) and candidate_model_bytes is None:
        raise ValueError(
            "verify_t16_bsa_pisa_population_and_arithmetic_contract requires "
            "raw candidate_model_bytes when population_byte_verified=True or "
            "require_byte_verified_population=True."
        )

    rebuilt = build_t16_bsa_pisa_population_and_arithmetic_contract(
        target_id=validate_non_empty_str(
            contract_record.get("target_id"),
            field_name="contract_record.target_id",
        ),
        interface_id=validate_non_empty_str(
            contract_record.get("interface_id"),
            field_name="contract_record.interface_id",
        ),
        biotite_population=contract_record.get("biotite_population", {}),
        pisa_population=contract_record.get("pisa_population", {}),
        candidate_sequence_inventory=candidate_sequence_inventory,
        candidate_model_bytes=candidate_model_bytes,
        arithmetic_verification_inputs=contract_record.get(
            "arithmetic_verification"
        ),
        require_matched_population=validate_strict_bool(
            contract_record.get("require_matched_population"),
            field_name="contract_record.require_matched_population",
        ),
        require_byte_verified_population=rec_req_bytes,
    )
    if (
        checked_req_matched
        and not rebuilt["population_match_audit"]["exact_population_matched"]
    ):
        raise ValueError(
            "contract_record has exact_population_matched=False, but "
            "require_matched_population=True."
        )
    if (
        checked_req_bytes
        and not rebuilt["population_match_audit"]["population_byte_verified"]
    ):
        raise ValueError(
            "contract_record has population_byte_verified=False, but "
            "require_byte_verified_population=True."
        )
    cand_dict = dict(contract_record)
    if (
        cand_dict != rebuilt
        or not _strict_inventory_or_receipt_values_equal(cand_dict, rebuilt)
        or canonical_json_bytes(cand_dict) != canonical_json_bytes(rebuilt)
    ):
        raise ValueError(
            "contract_record does not match the canonical recomputed T16 "
            "BSA vs. 2*PISA population and arithmetic contract."
        )
    return rebuilt


def build_t16_interface_and_assembly_evaluator_contract(
    *,
    target_id: str,
    reference_sequence_inventory: Mapping[str, Any],
    candidate_sequence_inventory: Mapping[str, Any],
    symmetric_mapping_and_headline_contract: Mapping[str, Any],
    bsa_pisa_population_and_arithmetic_contract: Mapping[str, Any],
    reference_model_bytes: bytes | bytearray | memoryview | None = None,
    candidate_model_bytes: bytes | bytearray | memoryview | None = None,
    stage2_readout_contract: Mapping[str, Any] | None = None,
    require_byte_verified_completeness: bool = True,
    require_matched_bsa_pisa_population: bool = True,
    require_complete_mapping_coverage: bool = True,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Build the unified result-free Stage 3 ``T16`` interface and assembly evaluator contract."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_t16_interface_and_assembly_evaluator_contract",
    )
    checked_target_id = validate_non_empty_str(
        target_id,
        field_name="target_id",
    )
    checked_require_bytes = validate_strict_bool(
        require_byte_verified_completeness,
        field_name="require_byte_verified_completeness",
    )
    checked_require_matched_pop = validate_strict_bool(
        require_matched_bsa_pisa_population,
        field_name="require_matched_bsa_pisa_population",
    )
    checked_require_coverage = validate_strict_bool(
        require_complete_mapping_coverage,
        field_name="require_complete_mapping_coverage",
    )
    if checked_require_bytes and (
        reference_model_bytes is None or candidate_model_bytes is None
    ):
        raise ValueError(
            "build_t16_interface_and_assembly_evaluator_contract requires raw "
            "reference_model_bytes and candidate_model_bytes when "
            "require_byte_verified_completeness=True."
        )

    verified_ref_inv = verify_t16_chain_sequence_inventory_record(
        reference_sequence_inventory,
        model_bytes=reference_model_bytes,
        require_byte_verified_completeness=checked_require_bytes,
    )
    if verified_ref_inv["model_role"] != "reference":
        raise ValueError(
            "reference_sequence_inventory.model_role must be 'reference', "
            f"got {verified_ref_inv['model_role']!r}."
        )
    verified_cand_inv = verify_t16_chain_sequence_inventory_record(
        candidate_sequence_inventory,
        model_bytes=candidate_model_bytes,
        require_byte_verified_completeness=checked_require_bytes,
    )
    if verified_cand_inv["model_role"] != "candidate":
        raise ValueError(
            "candidate_sequence_inventory.model_role must be 'candidate', "
            f"got {verified_cand_inv['model_role']!r}."
        )
    verified_mapping = verify_t16_symmetric_mapping_and_headline_contract(
        symmetric_mapping_and_headline_contract,
        reference_sequence_inventory=verified_ref_inv,
        candidate_sequence_inventory=verified_cand_inv,
        reference_model_bytes=reference_model_bytes,
        candidate_model_bytes=candidate_model_bytes,
        require_byte_verified_completeness=checked_require_bytes,
        require_complete_mapping_coverage=checked_require_coverage,
    )
    verified_bsa = verify_t16_bsa_pisa_population_and_arithmetic_contract(
        bsa_pisa_population_and_arithmetic_contract,
        candidate_sequence_inventory=verified_cand_inv,
        candidate_model_bytes=candidate_model_bytes,
        require_matched_population=checked_require_matched_pop,
        require_byte_verified_population=checked_require_bytes,
    )

    if verified_mapping["target_id"] != checked_target_id:
        raise ValueError(
            f"symmetric_mapping_and_headline_contract.target_id="
            f"{verified_mapping['target_id']!r} does not match "
            f"target_id={checked_target_id!r}."
        )
    if verified_bsa["target_id"] != checked_target_id:
        raise ValueError(
            f"bsa_pisa_population_and_arithmetic_contract.target_id="
            f"{verified_bsa['target_id']!r} does not match "
            f"target_id={checked_target_id!r}."
        )
    if (
        verified_mapping["reference_sequence_inventory_sha256"]
        != verified_ref_inv["inventory_receipt_sha256"]
    ):
        raise ValueError(
            "symmetric_mapping_and_headline_contract."
            "reference_sequence_inventory_sha256 does not match "
            "reference_sequence_inventory.inventory_receipt_sha256."
        )
    if (
        verified_mapping["candidate_sequence_inventory_sha256"]
        != verified_cand_inv["inventory_receipt_sha256"]
    ):
        raise ValueError(
            "symmetric_mapping_and_headline_contract."
            "candidate_sequence_inventory_sha256 does not match "
            "candidate_sequence_inventory.inventory_receipt_sha256."
        )
    if (
        verified_bsa["candidate_sequence_inventory_sha256"]
        != verified_cand_inv["inventory_receipt_sha256"]
    ):
        raise ValueError(
            "bsa_pisa_population_and_arithmetic_contract."
            "candidate_sequence_inventory_sha256 does not match "
            "candidate_sequence_inventory.inventory_receipt_sha256."
        )

    headline_iface_id = verified_mapping["headline_selection"][
        "headline_interface_id"
    ]
    if verified_bsa["interface_id"] != headline_iface_id:
        raise ValueError(
            f"bsa_pisa_population_and_arithmetic_contract.interface_id="
            f"{verified_bsa['interface_id']!r} does not match headline_interface_id="
            f"{headline_iface_id!r}."
        )
    if (
        verified_mapping["mapping_scope"]
        != T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE
        or len(verified_mapping["selected_candidate_chains"]) != 2
    ):
        raise ValueError(
            "build_t16_interface_and_assembly_evaluator_contract supports only "
            f"mapping_scope={T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE!r} (2-chain "
            "interface scope) when joining symmetric_mapping_and_headline_contract "
            "with the 2-chain bsa_pisa_population_and_arithmetic_contract; got "
            f"mapping_scope={verified_mapping['mapping_scope']!r} with "
            f"selected_candidate_chains={verified_mapping['selected_candidate_chains']}. "
            "Standalone multi-chain factorial mapping enumeration remains "
            "supported in build_t16_symmetric_mapping_and_headline_contract, "
            "but unified BSA integration without an explicit two-chain headline "
            "pair representation is unsupported."
        )
    if (
        verified_bsa["biotite_population"]["chains"]
        != verified_mapping["selected_candidate_chains"]
    ):
        raise ValueError(
            f"bsa_pisa_population_and_arithmetic_contract.biotite_population.chains="
            f"{verified_bsa['biotite_population']['chains']} does not match "
            f"selected_candidate_chains={verified_mapping['selected_candidate_chains']}."
        )
    if (
        verified_bsa["pisa_population"]["chains"]
        != verified_mapping["selected_candidate_chains"]
    ):
        raise ValueError(
            f"bsa_pisa_population_and_arithmetic_contract.pisa_population.chains="
            f"{verified_bsa['pisa_population']['chains']} does not match "
            f"selected_candidate_chains={verified_mapping['selected_candidate_chains']}."
        )

    verified_stage2: dict[str, dict[str, str]] | None = None
    stage2_sha256: str | None = None
    if stage2_readout_contract is not None:
        verified_stage2 = validate_readout_contract(stage2_readout_contract)
        stage2_sha256 = canonical_json_sha256(verified_stage2)

    payload: dict[str, Any] = {
        "schema": T16_INTERFACE_EVALUATOR_CONTRACT_SCHEMA,
        "target_id": checked_target_id,
        "task_id": T16_TASK_ID,
        "evaluation_ids": list(T16_EVALUATION_IDS),
        "supported_unified_mapping_scope": T16_MAPPING_SCOPE_TWO_CHAIN_INTERFACE,
        "multi_chain_equivalence_class_unified_bsa_integration_status": (
            "unsupported_without_explicit_two_chain_headline_pair_representation"
        ),
        "reference_sequence_inventory": verified_ref_inv,
        "reference_sequence_inventory_sha256": verified_ref_inv[
            "inventory_receipt_sha256"
        ],
        "candidate_sequence_inventory": verified_cand_inv,
        "candidate_sequence_inventory_sha256": verified_cand_inv[
            "inventory_receipt_sha256"
        ],
        "symmetric_mapping_and_headline_contract": verified_mapping,
        "symmetric_mapping_and_headline_contract_sha256": verified_mapping[
            "mapping_contract_receipt_sha256"
        ],
        "bsa_pisa_population_and_arithmetic_contract": verified_bsa,
        "bsa_pisa_population_and_arithmetic_contract_sha256": verified_bsa[
            "bsa_pisa_contract_receipt_sha256"
        ],
        "stage2_readout_contract": verified_stage2,
        "stage2_readout_contract_sha256": stage2_sha256,
        "pass_criterion_bindings": [],
        "whole_assembly_mapping_completeness_claimed": False,
        "biological_assembly_completeness_verified": False,
        "sorted_inventory_order_used_as_observed_sequence_order": False,
        "headline_selected_by_score_maximization": False,
        "headline_selected_by_submission_order": False,
        "free_text_rationale_proves_independence": False,
        "independent_prerecorded_provenance_verified": False,
        "source_hash_alone_proves_independent_preregistration": False,
        "convention_equality_alone_sufficient_for_comparability": False,
        "runtime_output_parser_compatibility_status": (
            RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS
        ),
        "native_dockq_execution_verified": False,
        "native_pisa_execution_verified": False,
        "native_execution_verified": False,
        "trial_interface_outcomes_computed": False,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["contract_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_t16_interface_and_assembly_evaluator_contract(
    contract_record: Mapping[str, Any],
    *,
    reference_model_bytes: bytes | bytearray | memoryview | None = None,
    candidate_model_bytes: bytes | bytearray | memoryview | None = None,
    stage2_readout_contract: Mapping[str, Any] | None = None,
    require_byte_verified_completeness: bool = True,
    require_matched_bsa_pisa_population: bool = True,
    require_complete_mapping_coverage: bool = True,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a unified result-free Stage 3 ``T16`` interface and assembly evaluator contract."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_t16_interface_and_assembly_evaluator_contract",
    )
    if not isinstance(contract_record, Mapping):
        raise ValueError("contract_record must be a mapping.")
    _assert_mandatory_result_free_receipt_fields(
        contract_record,
        context="t16_interface_and_assembly_evaluator_contract",
    )
    _assert_no_forged_t16_claims(
        contract_record,
        context="t16_interface_and_assembly_evaluator_contract",
    )
    schema = validate_non_empty_str(
        contract_record.get("schema"),
        field_name="contract_record.schema",
    )
    if schema != T16_INTERFACE_EVALUATOR_CONTRACT_SCHEMA:
        raise ValueError(
            f"contract_record.schema must be "
            f"{T16_INTERFACE_EVALUATOR_CONTRACT_SCHEMA!r}, got {schema!r}."
        )
    if contract_record.get("pass_criterion_bindings") != []:
        raise ValueError(
            "contract_record.pass_criterion_bindings must be an empty list [] "
            "in result-free Stage 3 evaluator contracts."
        )
    claimed_sha = validate_sha256(
        contract_record.get("contract_receipt_sha256"),
        field_name="contract_record.contract_receipt_sha256",
    )
    without_sha = {
        k: v
        for k, v in contract_record.items()
        if k != "contract_receipt_sha256"
    }
    recomputed_sha = canonical_json_sha256(without_sha)
    if recomputed_sha != claimed_sha:
        raise ValueError(
            f"contract_record.contract_receipt_sha256={claimed_sha} does not "
            f"match recomputed digest={recomputed_sha}."
        )

    rec_stage2_raw = contract_record.get("stage2_readout_contract")
    rec_stage2_sha_raw = contract_record.get("stage2_readout_contract_sha256")
    if rec_stage2_raw is None:
        if rec_stage2_sha_raw is not None:
            raise ValueError(
                "contract_record.stage2_readout_contract_sha256 must be None "
                "when stage2_readout_contract is None."
            )
        if stage2_readout_contract is not None:
            raise ValueError(
                "contract_record has stage2_readout_contract=None, which "
                "does not match supplied stage2_readout_contract."
            )
    else:
        validated_rec_s2 = validate_readout_contract(rec_stage2_raw)
        expected_rec_s2_sha = canonical_json_sha256(validated_rec_s2)
        claimed_rec_s2_sha = validate_sha256(
            rec_stage2_sha_raw,
            field_name="contract_record.stage2_readout_contract_sha256",
        )
        if claimed_rec_s2_sha != expected_rec_s2_sha:
            raise ValueError(
                f"contract_record.stage2_readout_contract_sha256="
                f"{claimed_rec_s2_sha} does not match recomputed Stage 2 "
                f"readout digest={expected_rec_s2_sha}."
            )
        if stage2_readout_contract is not None:
            validated_arg_s2 = validate_readout_contract(
                stage2_readout_contract
            )
            if (
                validated_arg_s2 != validated_rec_s2
                or canonical_json_sha256(validated_arg_s2)
                != claimed_rec_s2_sha
            ):
                raise ValueError(
                    "contract_record.stage2_readout_contract does not match "
                    "supplied stage2_readout_contract."
                )

    ref_inv_raw = contract_record.get("reference_sequence_inventory")
    cand_inv_raw = contract_record.get("candidate_sequence_inventory")
    if not isinstance(ref_inv_raw, Mapping) or not isinstance(
        cand_inv_raw, Mapping
    ):
        raise ValueError(
            "contract_record must contain reference_sequence_inventory and "
            "candidate_sequence_inventory mappings."
        )

    verified_ref_inv = verify_t16_chain_sequence_inventory_record(
        ref_inv_raw,
        model_bytes=reference_model_bytes,
        require_byte_verified_completeness=require_byte_verified_completeness,
    )
    verified_cand_inv = verify_t16_chain_sequence_inventory_record(
        cand_inv_raw,
        model_bytes=candidate_model_bytes,
        require_byte_verified_completeness=require_byte_verified_completeness,
    )

    rebuilt = build_t16_interface_and_assembly_evaluator_contract(
        target_id=validate_non_empty_str(
            contract_record.get("target_id"),
            field_name="contract_record.target_id",
        ),
        reference_sequence_inventory=verified_ref_inv,
        candidate_sequence_inventory=verified_cand_inv,
        symmetric_mapping_and_headline_contract=contract_record.get(
            "symmetric_mapping_and_headline_contract", {}
        ),
        bsa_pisa_population_and_arithmetic_contract=contract_record.get(
            "bsa_pisa_population_and_arithmetic_contract", {}
        ),
        reference_model_bytes=reference_model_bytes,
        candidate_model_bytes=candidate_model_bytes,
        stage2_readout_contract=(
            stage2_readout_contract
            if stage2_readout_contract is not None
            else rec_stage2_raw
        ),
        require_byte_verified_completeness=require_byte_verified_completeness,
        require_matched_bsa_pisa_population=(
            require_matched_bsa_pisa_population
        ),
        require_complete_mapping_coverage=require_complete_mapping_coverage,
    )

    cand_dict = dict(contract_record)
    if (
        cand_dict != rebuilt
        or not _strict_inventory_or_receipt_values_equal(cand_dict, rebuilt)
        or canonical_json_bytes(cand_dict) != canonical_json_bytes(rebuilt)
    ):
        raise ValueError(
            "contract_record fields do not match the canonical recomputed "
            "T16 interface and assembly evaluator contract."
        )

    verify_payload: dict[str, Any] = {
        "schema": T16_INTERFACE_EVALUATOR_VERIFY_RECEIPT_SCHEMA,
        "verification_status": (
            "verified_result_free_t16_interface_and_assembly_evaluator_contract"
        ),
        "target_id": rebuilt["target_id"],
        "task_id": T16_TASK_ID,
        "evaluation_ids": list(T16_EVALUATION_IDS),
        "contract_receipt_sha256": claimed_sha,
        "reference_sequence_inventory_sha256": verified_ref_inv[
            "inventory_receipt_sha256"
        ],
        "candidate_sequence_inventory_sha256": verified_cand_inv[
            "inventory_receipt_sha256"
        ],
        "reference_bytes_verified": bool(
            reference_model_bytes is not None
            and verified_ref_inv["parent_bytes_verified"]
        ),
        "candidate_bytes_verified": bool(
            candidate_model_bytes is not None
            and verified_cand_inv["parent_bytes_verified"]
        ),
        "symmetric_mapping_and_headline_contract_sha256": rebuilt[
            "symmetric_mapping_and_headline_contract_sha256"
        ],
        "bsa_pisa_population_and_arithmetic_contract_sha256": rebuilt[
            "bsa_pisa_population_and_arithmetic_contract_sha256"
        ],
        "mapping_scope": rebuilt["symmetric_mapping_and_headline_contract"][
            "mapping_scope"
        ],
        "expected_permutation_count": rebuilt[
            "symmetric_mapping_and_headline_contract"
        ]["expected_permutation_count"],
        "permutation_enumeration_status": rebuilt[
            "symmetric_mapping_and_headline_contract"
        ]["permutation_enumeration_status"],
        "mapping_coverage_verified": rebuilt[
            "symmetric_mapping_and_headline_contract"
        ]["mapping_coverage_verified"],
        "headline_interface_id": rebuilt[
            "symmetric_mapping_and_headline_contract"
        ]["headline_selection"]["headline_interface_id"],
        "headline_canonical_mapping": rebuilt[
            "symmetric_mapping_and_headline_contract"
        ]["headline_selection"]["headline_canonical_mapping"],
        "headline_source_binding_status": rebuilt[
            "symmetric_mapping_and_headline_contract"
        ]["headline_selection"]["headline_source_binding_status"],
        "headline_independence_verification_status": rebuilt[
            "symmetric_mapping_and_headline_contract"
        ]["headline_selection"]["headline_independence_verification_status"],
        "exact_bsa_pisa_population_matched": rebuilt[
            "bsa_pisa_population_and_arithmetic_contract"
        ]["population_match_audit"]["exact_population_matched"],
        "cross_oracle_comparability_status": rebuilt[
            "bsa_pisa_population_and_arithmetic_contract"
        ]["cross_oracle_comparability_status"],
        "stage2_readout_contract_bound": (
            rebuilt["stage2_readout_contract"] is not None
        ),
        "stage2_readout_contract_sha256": rebuilt[
            "stage2_readout_contract_sha256"
        ],
        "whole_assembly_mapping_completeness_claimed": False,
        "biological_assembly_completeness_verified": False,
        "sorted_inventory_order_used_as_observed_sequence_order": False,
        "headline_selected_by_score_maximization": False,
        "headline_selected_by_submission_order": False,
        "free_text_rationale_proves_independence": False,
        "independent_prerecorded_provenance_verified": False,
        "source_hash_alone_proves_independent_preregistration": False,
        "convention_equality_alone_sufficient_for_comparability": False,
        "runtime_output_parser_compatibility_status": (
            RUNTIME_OUTPUT_PARSER_COMPATIBILITY_STATUS
        ),
        "native_dockq_execution_verified": False,
        "native_pisa_execution_verified": False,
        "native_execution_verified": False,
        "trial_interface_outcomes_computed": False,
    }
    stamped = stamp_result_free_receipt(verify_payload)
    stamped["verification_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped

