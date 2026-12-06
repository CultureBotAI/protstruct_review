#!/usr/bin/env python3
"""Result-free Stage 3 deterministic R_sleep partition, physical MTZ derivative transform, and byte audit (U09 / U01).

Scope and epistemic boundary:
- Registration status remains ``selected_decisions_recorded`` (never ``frozen_result_free``).
- Every partition plan receipt produced by this module stamps:
  ``held_out_enrolled: False``,
  ``frozen_result_free: False``,
  ``execution_authorized: False``,
  ``outcomes_included: False``,
  ``selected_identifier: None``,
  ``physical_derivative_created: False``,
  ``custodian_enclave_locked: False``.
- The partition plan receipt (:func:`plan_rsleep_partition` and :func:`verify_rsleep_partition_plan`)
  remains contractually immutable with ``physical_derivative_created: False``.
- Physical MTZ transformation (:func:`transform_rsleep_mtz_derivative`), independent byte-level
  and metadata auditing (:func:`audit_rsleep_mtz_derivative`), and transformation manifest
  verification (:func:`verify_rsleep_transformation_manifest`) record synthetic materialization
  only in the separately scoped transformation manifest and byte-audit receipt
  (``physical_derivative_created: True``, ``custodian_enclave_locked: False``,
  ``custodian_access_controls_assessed: False``), while keeping ``held_out_enrolled: False``,
  ``frozen_result_free: False``, ``execution_authorized: False``, ``outcomes_included: False``,
  and ``selected_identifier: None``.
- Convention boundary (``phenix_stage3_rsleep_v1``):
  The integer rounding rule (half-up of ``5.0%`` of ``work_rows`` with floor ``50``,
  equivalently ``max(50, (W + 10) // 20)``), 20-shell equal-count sizing (remainder ``+1``
  assigned to lowest ``shell_id`` ``1..r``), per-shell largest-remainder quota allocation
  (ties broken by lowest ``shell_id`` ``1..20``), resolution ordering by ascending
  ``(1/d^2, H, K, L)``, compact ASCII JSON rank message serialization
  ``["rsleep-rank-v1", shell_id, [h, k, l]]``, the unit-cell metric compatibility guard
  ``unit_cell.is_compatible_with_spacegroup(sg_from_ops, eps=0.001)`` (using the pinned
  ``gemmi 0.7.5`` library's documented default comparison convention ``0.001``), and the
  physical derivative conventions (internal six-column whitelist ``H, K, L, selected F, SIGF, flag``
  preserving relative parent column order and source row order, raw 32-bit IEEE-754 integer-word
  retention, exact numeric/string dataset metadata preservation, and output ``RESO`` extrema
  derived from all surviving raw HKLs including padding via ``gemmi 0.7.5`` formatting with the
  exact-parent control exception when ``parent_already_hygienic`` is ``True``) are a
  **versioned implementation convention** requiring review before future Stage 4 freeze,
  NOT a user-selected scientific threshold, fitted tolerance, or verdict criterion.
- Public seed boundary:
  The keyed HMAC seed ``HMAC-SHA256(key=b"protstruct-rsleep-v1", msg=parent_mtz_sha256_ascii)``
  uses a fixed public domain-separation constant in source control. It provides deterministic
  reproducibility bound to the parent MTZ SHA-256, NOT cryptographic secrecy against a party
  who possesses the parent MTZ (``seed_is_public_reproducible_not_secret: True``).
"""

from __future__ import annotations

import base64
from collections.abc import Mapping, Sequence
import copy
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from fractions import Fraction
import hashlib
import hmac
import json
import math
from pathlib import Path
import re
import shlex
import struct
import sys
import tempfile
from typing import Any

import gemmi
import numpy as np

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from audit_1sar_retained_evidence import (  # noqa: E402
    _mtz_headers,
    mtz_crystallographic_context,
    mtz_observations,
)
from phenix_stage2_runtime import (  # noqa: E402
    U08_FAILURE_STATUS_CODES,
    U08_STATUS_CODES,
    UNAVAILABLE_NOT_EXECUTED_MARKERS,
)
from phenix_stage2_selector import (  # noqa: E402
    validate_public_candidate_record,
    validate_readout_contract,
    validate_starting_geometry_record,
)
from phenix_stage3_contracts import (  # noqa: E402
    REGISTRATION_STATUS,
    assert_no_forged_status_claims,
    canonical_json_bytes,
    canonical_json_sha256,
    parse_strict_json_bytes,
    sha256_bytes,
    stamp_result_free_receipt,
    validate_non_empty_str,
    validate_pdb_accession,
    validate_portable_relpath,
    validate_sha256,
    validate_strict_bool,
    validate_strict_int,
    verify_optional_expected_sha256,
)
from t03_reflection_retention import (  # noqa: E402
    _require_supported_mtz,
    audit_mtz_retention,
)

RSLEEP_PARTITION_PLAN_SCHEMA = "phenix_stage3_rsleep_partition_plan_v1"
RSLEEP_TRANSFORMATION_MANIFEST_SCHEMA = "phenix_stage3_rsleep_transformation_manifest_v1"
RSLEEP_BYTE_AUDIT_RECEIPT_SCHEMA = "phenix_stage3_rsleep_byte_audit_receipt_v1"
RSLEEP_CONVENTION_VERSION = "phenix_stage3_rsleep_v1"
RSLEEP_CONVENTION_STATUS = "implementation_convention_pending_stage4_freeze_review"
RSLEEP_UNIT_CELL_COMPATIBILITY_EPS = 0.001
RSLEEP_COLUMN_HYGIENE_POLICY = "six_column_whitelist_h_k_l_selected_f_sigf_flag"
RSLEEP_RESO_FORMAT_CONVENTION = (
    "gemmi_0.7.5_update_reso_surviving_raw_hkls_including_padding_with_exact_parent_control_exception"
)
RSLEEP_SORT_PROJECTION_CONVENTION = (
    "remap_retained_sort_keys_by_column_identity_when_substantiated_by_surviving_source_row_order_else_clear_with_exact_parent_control_exception"
)
RSLEEP_SUPPORTED_TRAILER_VARIANTS: tuple[str, ...] = (
    "end_only",
    "end_plus_mtzendofheaders_card",
)
RSLEEP_CONVENTION_NOTE = (
    "The integer rounding (half-up of 5.0% with floor 50 via max(50, (W + 10) // 20)), "
    "20-shell equal-count sizing (remainder +1 assigned to lowest shell_id 1..r), "
    "per-shell largest-remainder quota allocation (ties broken by lowest shell_id 1..20), "
    "resolution ordering by ascending (1/d^2, H, K, L), compact ASCII JSON rank "
    'message serialization ["rsleep-rank-v1", shell_id, [h, k, l]], and the unit-cell '
    "metric compatibility guard unit_cell.is_compatible_with_spacegroup(sg_from_ops, "
    "eps=0.001) (using pinned gemmi 0.7.5's documented default comparison convention "
    "0.001 as a numerical input-validation implementation convention) are a versioned "
    "Stage 3 implementation convention (phenix_stage3_rsleep_v1) requiring review "
    "before future Stage 4 freeze, not a user-selected scientific threshold, fitted "
    "tolerance, or verdict criterion."
)
RSLEEP_TRANSFORM_CONVENTION_NOTE = (
    f"{RSLEEP_CONVENTION_NOTE} Physical MTZ transformation additionally applies the "
    "internal six-column whitelist (H, K, L, selected F, selected SIGF, selected flag) "
    "preserving relative parent column order and source row order, preserves exact 32-bit "
    "IEEE-754 integer words (<I, including signed zero, quiet NaN payloads, and signaling "
    "NaN payloads) and exact parent dataset metadata (PROJECT, CRYSTAL, DATASET, DCELL, "
    "DWAVEL), derives newly materialized MTZ RESO header limits from all surviving "
    "raw HKLs (padding included) formatted under locked gemmi 0.7.5 Mtz.write_to_bytes() "
    "while preserving the exact-parent control exception when parent_already_hygienic is True, "
    "projects MTZ SORT header metadata by remapping retained sort-key columns by column "
    "identity when substantiated by non-decreasing finite surviving source row order (or "
    "clearing unsupported/stripped or unsubstantiated ordering assertions to 'SORT 0 0 0 0 0' "
    "without sorting or altering raw rows, while preserving the exact-parent control "
    "exception when parent_already_hygienic is True), and enforces the bounded MTZ "
    "serialization extent/trailer grammar (exact 80-byte 'END' card followed by either zero "
    "bytes or a single 80-byte space-padded 'MTZENDOFHEADERS' card with no appended payload)."
)

RSLEEP_HMAC_DOMAIN_KEY = b"protstruct-rsleep-v1"
RSLEEP_HMAC_DOMAIN_KEY_ASCII = "protstruct-rsleep-v1"
RSLEEP_RANK_DOMAIN_TAG = "rsleep-rank-v1"

RSLEEP_NUM_SHELLS = 20
RSLEEP_TARGET_FRACTION_PERCENT = 5.0
RSLEEP_MIN_COUNT = 50

MIN_WORK_REFLECTIONS = 1000
MIN_FREE_REFLECTIONS = 50
FREE_FRACTION_MIN_NUMERATOR = 45
FREE_FRACTION_MAX_NUMERATOR = 105
FREE_FRACTION_DENOMINATOR = 1000

_ALLOWED_LATTICE_TYPES: frozenset[str] = frozenset({"P", "A", "B", "C", "I", "F", "R", "H"})


@dataclass(frozen=True)
class _WorkReflectionEntry:
    hkl: tuple[int, int, int]
    inv_d2: float
    d_spacing: float
    f_val: float
    sigf_val: float
    flag_val: int


def _reject_extra_kwargs(extra_kwargs: Mapping[str, Any], *, context: str) -> None:
    if extra_kwargs:
        names = ", ".join(sorted(repr(k) for k in extra_kwargs))
        raise ValueError(f"{context} received unsupported keyword argument(s): {names}.")


def _validate_hkl_triplet(
    hkl: Any,
    *,
    field_name: str,
    allow_origin: bool = False,
) -> tuple[int, int, int]:
    if isinstance(hkl, (str, bytes, bytearray, Mapping)) or not isinstance(hkl, Sequence):
        raise ValueError(
            f"{field_name} must be a 3-element HKL integer sequence, "
            f"got {type(hkl).__name__}."
        )
    if len(hkl) != 3:
        raise ValueError(
            f"{field_name} must have length 3, got {len(hkl)}."
        )
    h = validate_strict_int(hkl[0], field_name=f"{field_name}[0]")
    k = validate_strict_int(hkl[1], field_name=f"{field_name}[1]")
    l_idx = validate_strict_int(hkl[2], field_name=f"{field_name}[2]")
    triplet = (h, k, l_idx)
    if not allow_origin and triplet == (0, 0, 0):
        raise ValueError(f"{field_name} cannot be the forbidden origin reflection (0, 0, 0).")
    return triplet


def _normalize_input_labels(input_labels: Any) -> tuple[str, str, str]:
    if isinstance(input_labels, (str, bytes, bytearray, Mapping)) or not isinstance(
        input_labels, Sequence
    ):
        raise ValueError(
            "input_labels must be a 3-element sequence (f_label, sigf_label, flag_label)."
        )
    if len(input_labels) != 3:
        raise ValueError(
            f"input_labels must contain exactly 3 column labels, got {len(input_labels)}."
        )
    f_label = validate_non_empty_str(input_labels[0], field_name="input_labels[0]")
    sigf_label = validate_non_empty_str(input_labels[1], field_name="input_labels[1]")
    flag_label = validate_non_empty_str(input_labels[2], field_name="input_labels[2]")
    if len({f_label, sigf_label, flag_label}) != 3:
        raise ValueError(
            f"input_labels must be 3 distinct MTZ column labels, got "
            f"{(f_label, sigf_label, flag_label)!r}."
        )
    return f_label, sigf_label, flag_label


def _normalize_flag_contract(
    flag_values: Any,
    free_value: Any,
) -> tuple[list[int], int]:
    if isinstance(flag_values, (str, bytes, bytearray, Mapping)) or not isinstance(
        flag_values, (Sequence, set, frozenset)
    ):
        raise ValueError(
            "flag_values must be a sequence or set of at least 2 strict integers."
        )
    seen: set[int] = set()
    normalized: list[int] = []
    for idx, raw_val in enumerate(flag_values):
        checked = validate_strict_int(raw_val, field_name=f"flag_values[{idx}]")
        if checked in seen:
            raise ValueError(f"Duplicate flag value {checked} in flag_values.")
        seen.add(checked)
        normalized.append(checked)
    if len(normalized) < 2:
        raise ValueError(
            f"flag_values must contain at least 2 distinct integers, got {normalized!r}."
        )
    normalized.sort()
    checked_free = validate_strict_int(free_value, field_name="free_value")
    if checked_free not in seen:
        raise ValueError(
            f"free_value {checked_free} is not a member of flag_values {normalized}."
        )
    return normalized, checked_free


def derive_rsleep_seed_hex(parent_mtz_sha256: str) -> str:
    """Derive the deterministic public keyed R_sleep seed from ``parent_mtz_sha256``.

    Formula (``phenix_stage3_rsleep_v1``):
    ``HMAC-SHA256(key=b"protstruct-rsleep-v1", msg=parent_mtz_sha256.encode("ascii")).hexdigest()``
    """
    checked_sha = validate_sha256(
        parent_mtz_sha256,
        field_name="parent_mtz_sha256",
    )
    return hmac.new(
        RSLEEP_HMAC_DOMAIN_KEY,
        checked_sha.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()


def encode_rsleep_rank_message(
    shell_id: int,
    hkl: Sequence[int],
) -> bytes:
    """Encode the canonical UTF-8 JSON rank message ``["rsleep-rank-v1", shell_id, [h, k, l]]``."""
    checked_shell_id = validate_strict_int(
        shell_id,
        field_name="shell_id",
        min_value=1,
        max_value=RSLEEP_NUM_SHELLS,
    )
    h, k, l_idx = _validate_hkl_triplet(hkl, field_name="hkl", allow_origin=False)
    payload = [RSLEEP_RANK_DOMAIN_TAG, checked_shell_id, [h, k, l_idx]]
    return json.dumps(
        payload,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def compute_rsleep_hkl_rank_hex(
    seed_hex: str,
    shell_id: int,
    hkl: Sequence[int],
) -> str:
    """Compute the per-HKL within-shell HMAC-SHA256 rank digest in lowercase hex."""
    checked_seed = validate_sha256(seed_hex, field_name="seed_hex")
    seed_bytes = bytes.fromhex(checked_seed)
    msg_bytes = encode_rsleep_rank_message(shell_id, hkl)
    return hmac.new(seed_bytes, msg_bytes, hashlib.sha256).hexdigest()


def compute_rsleep_shell_quotas(
    work_count: int,
    *,
    num_shells: int = RSLEEP_NUM_SHELLS,
) -> dict[str, Any]:
    """Compute 20-shell sizes, total R_sleep count, and largest-remainder per-shell quotas.

    Convention (``phenix_stage3_rsleep_v1``):
    - ``work_count >= 1000`` (``U01`` minimum work reflection count).
    - ``total_sleep_count = max(50, int((Decimal(W) * Decimal("0.05")).quantize(1, ROUND_HALF_UP)))``
      which equals ``max(50, (W + 10) // 20)`` for integer ``W``.
    - ``q, r = divmod(W, 20)``; shells ``1..r`` have size ``q + 1`` and shells ``r+1..20``
      have size ``q``.
    - Per-shell target is ``total_sleep_count * shell_size / W``. Base quota is
      ``(total_sleep_count * shell_size) // W``, and the remaining seats are allocated by
      largest exact remainder numerator ``(total_sleep_count * shell_size) % W`` with ties
      broken by lowest ``shell_id`` (``1..20``).
    """
    checked_work = validate_strict_int(
        work_count,
        field_name="work_count",
        min_value=MIN_WORK_REFLECTIONS,
    )
    checked_shells = validate_strict_int(
        num_shells,
        field_name="num_shells",
        min_value=1,
    )
    if checked_shells != RSLEEP_NUM_SHELLS:
        raise ValueError(
            f"num_shells must be {RSLEEP_NUM_SHELLS} under {RSLEEP_CONVENTION_VERSION}, "
            f"got {checked_shells}."
        )

    decimal_half_up = int(
        (Decimal(checked_work) * Decimal("0.05")).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP,
        )
    )
    int_half_up = (checked_work + 10) // 20
    if decimal_half_up != int_half_up:
        raise AssertionError(
            f"Half-up rounding mismatch for W={checked_work}: "
            f"Decimal={decimal_half_up}, int={int_half_up}."
        )
    total_sleep_count = max(RSLEEP_MIN_COUNT, int_half_up)
    if total_sleep_count >= checked_work:
        raise ValueError(
            f"total_sleep_count ({total_sleep_count}) must be strictly less than "
            f"work_count ({checked_work})."
        )

    q, r = divmod(checked_work, checked_shells)
    shell_sizes = [q + (1 if idx < r else 0) for idx in range(checked_shells)]

    base_quotas: list[int] = []
    remainder_numerators: list[int] = []
    for shell_size in shell_sizes:
        prod = total_sleep_count * shell_size
        base_quotas.append(prod // checked_work)
        remainder_numerators.append(prod % checked_work)

    remaining_seats = total_sleep_count - sum(base_quotas)
    ranked_shell_indices = sorted(
        range(checked_shells),
        key=lambda idx: (-remainder_numerators[idx], idx + 1),
    )
    shell_sleep_quotas = list(base_quotas)
    for idx in ranked_shell_indices[:remaining_seats]:
        shell_sleep_quotas[idx] += 1

    if sum(shell_sleep_quotas) != total_sleep_count:
        raise AssertionError(
            f"Sum of shell_sleep_quotas ({sum(shell_sleep_quotas)}) != "
            f"total_sleep_count ({total_sleep_count})."
        )
    for idx, (s_size, s_quota) in enumerate(zip(shell_sizes, shell_sleep_quotas), start=1):
        if s_quota < 0 or s_quota > s_size:
            raise ValueError(
                f"Invalid quota {s_quota} for shell {idx} of size {s_size}."
            )

    return {
        "work_count": checked_work,
        "num_shells": checked_shells,
        "total_sleep_count": total_sleep_count,
        "retained_work_count": checked_work - total_sleep_count,
        "shell_sizes": shell_sizes,
        "shell_sleep_quotas": shell_sleep_quotas,
        "shell_retained_work_counts": [
            s_size - s_quota
            for s_size, s_quota in zip(shell_sizes, shell_sleep_quotas)
        ],
    }


def _validate_and_resolve_mtz_symmetry(
    cryst_ctx: Mapping[str, Any],
) -> tuple[
    gemmi.UnitCell,
    gemmi.SpaceGroup,
    gemmi.GroupOps,
    list[gemmi.Op],
    gemmi.ReciprocalAsu,
    dict[str, Any],
]:
    """Validate normalized ``mtz_crystallographic_context`` and construct Gemmi objects.

    Adapts to the normalized mapping returned by
    :func:`audit_1sar_retained_evidence.mtz_crystallographic_context`:
    - ``cell_a_b_c_alpha_beta_gamma``: list of 6 exact decimal strings
    - ``resolution_limits_inverse_a2``: list of 2 exact decimal strings
    - ``symmetry``: mapping with ``operator_count``, ``primitive_operator_count``,
      ``lattice``, ``space_group_number``, ``space_group_symbol``, ``point_group``,
      and ``operators_xyz`` (uppercase bare XYZ expressions without a ``SYMM`` prefix).
    """
    raw_cell = cryst_ctx.get("cell_a_b_c_alpha_beta_gamma")
    if (
        isinstance(raw_cell, (str, bytes, bytearray, Mapping))
        or not isinstance(raw_cell, Sequence)
        or len(raw_cell) != 6
    ):
        raise ValueError("MTZ crystallographic context is missing a 6-parameter CELL record.")
    cell_decimal_strs: list[str] = []
    cell_float_list: list[float] = []
    for idx, raw_val in enumerate(raw_cell):
        token = validate_non_empty_str(
            str(raw_val),
            field_name=f"cell_a_b_c_alpha_beta_gamma[{idx}]",
        )
        try:
            dec_val = Decimal(token)
        except InvalidOperation as exc:
            raise ValueError(
                f"Invalid decimal value {raw_val!r} in cell_a_b_c_alpha_beta_gamma[{idx}]."
            ) from exc
        if not dec_val.is_finite():
            raise ValueError(
                f"Non-finite decimal value {raw_val!r} in cell_a_b_c_alpha_beta_gamma[{idx}]."
            )
        cell_decimal_strs.append(token)
        cell_float_list.append(float(dec_val))

    cell_floats = tuple(cell_float_list)
    a, b, c, alpha, beta, gamma = cell_floats
    if (
        not all(math.isfinite(x) for x in cell_floats)
        or a <= 0.0
        or b <= 0.0
        or c <= 0.0
        or not (0.0 < alpha < 180.0)
        or not (0.0 < beta < 180.0)
        or not (0.0 < gamma < 180.0)
    ):
        raise ValueError(
            f"Invalid MTZ unit cell parameters: {cell_floats!r}."
        )
    unit_cell = gemmi.UnitCell(a, b, c, alpha, beta, gamma)
    if not math.isfinite(unit_cell.volume) or unit_cell.volume <= 0.0:
        raise ValueError(
            f"MTZ unit cell parameters {cell_floats!r} produce non-positive volume "
            f"{unit_cell.volume!r}."
        )

    raw_reso = cryst_ctx.get("resolution_limits_inverse_a2")
    if (
        isinstance(raw_reso, (str, bytes, bytearray, Mapping))
        or not isinstance(raw_reso, Sequence)
        or len(raw_reso) != 2
    ):
        raise ValueError(
            "MTZ crystallographic context is missing a 2-parameter RESO record."
        )
    reso_decimal_strs = [
        validate_non_empty_str(
            str(v),
            field_name=f"resolution_limits_inverse_a2[{idx}]",
        )
        for idx, v in enumerate(raw_reso)
    ]

    sym_map = cryst_ctx.get("symmetry")
    if not isinstance(sym_map, Mapping):
        raise ValueError("MTZ crystallographic context is missing its symmetry mapping.")

    declared_nsym = validate_strict_int(
        sym_map.get("operator_count"),
        field_name="symmetry.operator_count",
        min_value=1,
    )
    declared_nsymp = validate_strict_int(
        sym_map.get("primitive_operator_count"),
        field_name="symmetry.primitive_operator_count",
        min_value=1,
    )
    lattice_type = validate_non_empty_str(
        sym_map.get("lattice"),
        field_name="symmetry.lattice",
    ).upper()
    if lattice_type not in _ALLOWED_LATTICE_TYPES:
        raise ValueError(
            f"MTZ SYMINF declares unsupported lattice type {lattice_type!r}."
        )
    declared_sg_number = validate_strict_int(
        sym_map.get("space_group_number"),
        field_name="symmetry.space_group_number",
        min_value=1,
        max_value=230,
    )
    space_group_symbol = validate_non_empty_str(
        sym_map.get("space_group_symbol"),
        field_name="symmetry.space_group_symbol",
    )
    point_group = validate_non_empty_str(
        sym_map.get("point_group"),
        field_name="symmetry.point_group",
    )

    operators_xyz = sym_map.get("operators_xyz")
    if (
        isinstance(operators_xyz, (str, bytes, bytearray, Mapping))
        or not isinstance(operators_xyz, Sequence)
        or len(operators_xyz) == 0
    ):
        raise ValueError("MTZ crystallographic context contains no SYMM operators.")
    if len(operators_xyz) != declared_nsym:
        raise ValueError(
            f"MTZ SYMINF declares {declared_nsym} total symmetry operations, "
            f"but {len(operators_xyz)} SYMM operators are present."
        )

    ops: list[gemmi.Op] = []
    seen_ops: set[gemmi.Op] = set()
    normalized_triplets: list[str] = []
    normalized_operators_xyz: list[str] = []
    for idx, raw_expr in enumerate(operators_xyz):
        expr = validate_non_empty_str(
            raw_expr,
            field_name=f"symmetry.operators_xyz[{idx}]",
        )
        if expr.upper().startswith("SYMM "):
            expr = expr[5:].strip()
        if not expr:
            raise ValueError(f"Empty MTZ SYMM operator at index {idx}.")
        try:
            op = gemmi.Op(expr)
        except (ValueError, RuntimeError) as exc:
            raise ValueError(
                f"Invalid symmetry operation {expr!r} in MTZ SYMM[{idx}]: {exc}"
            ) from exc
        if op in seen_ops:
            raise ValueError(
                f"Duplicate symmetry operation {op.triplet()!r} in MTZ SYMM records."
            )
        seen_ops.add(op)
        ops.append(op)
        normalized_operators_xyz.append(expr)
        normalized_triplets.append(op.triplet())

    if gemmi.Op("x,y,z") not in seen_ops:
        raise ValueError("MTZ SYMM records are missing the identity operation 'x,y,z'.")

    try:
        group_ops = gemmi.GroupOps(ops)
    except (ValueError, RuntimeError) as exc:
        raise ValueError(
            f"MTZ SYMM records do not form a valid symmetry group: {exc}"
        ) from exc

    if len(group_ops) != len(ops) or set(group_ops) != seen_ops:
        raise ValueError(
            "MTZ SYMM records are not closed under space-group / centering operations."
        )

    closure_check_ops = copy.deepcopy(group_ops)
    closure_check_ops.add_missing_elements()
    if len(closure_check_ops) != len(group_ops) or set(closure_check_ops) != seen_ops:
        raise ValueError(
            "MTZ SYMM records are not closed under group multiplication."
        )

    if declared_nsymp != len(group_ops.sym_ops):
        raise ValueError(
            f"MTZ SYMINF declares {declared_nsymp} primitive symmetry operations, "
            f"but SYMM cards yield {len(group_ops.sym_ops)} primitive operations."
        )

    sg_from_ops = gemmi.find_spacegroup_by_ops(group_ops)
    if sg_from_ops is None:
        raise ValueError(
            "MTZ SYMM operations do not match any standard crystallographic space group."
        )
    if (
        set(sg_from_ops.operations()) != seen_ops
        or len(sg_from_ops.operations()) != len(ops)
    ):
        raise ValueError(
            f"MTZ SYMM operations do not match the complete operation set of "
            f"resolved space group {sg_from_ops.xhm()!r}."
        )

    derived_centering = str(group_ops.find_centering()).upper()
    sg_centering = str(sg_from_ops.centring_type()).upper()
    if lattice_type != derived_centering or lattice_type != sg_centering:
        raise ValueError(
            f"MTZ SYMINF declared lattice/centering {lattice_type!r} conflicts with "
            f"SYMM-derived centering {derived_centering!r} (resolved space group "
            f"{sg_from_ops.xhm()!r})."
        )

    sg_by_number = gemmi.find_spacegroup_by_number(declared_sg_number)
    if (
        sg_by_number is None
        or declared_sg_number != sg_from_ops.number
        or sg_by_number.number != sg_from_ops.number
    ):
        raise ValueError(
            f"MTZ SYMINF space-group number {declared_sg_number} conflicts with "
            f"SYMM operations (resolved space group {sg_from_ops.xhm()!r}, "
            f"number {sg_from_ops.number})."
        )

    allowed_compact_symbols: set[str] = {
        "".join(sg_from_ops.hm.upper().split()),
        "".join(sg_from_ops.xhm().upper().split()),
    }
    if sg_from_ops.is_reference_setting():
        allowed_compact_symbols.add("".join(sg_from_ops.short_name().upper().split()))

    matched_symbol_sgs: list[gemmi.SpaceGroup] = []
    sg_by_name = gemmi.find_spacegroup_by_name(space_group_symbol)
    if sg_by_name is not None:
        matched_symbol_sgs.append(sg_by_name)
    for cand_sg in gemmi.spacegroup_table():
        cand_hm_compact = "".join(cand_sg.hm.upper().split())
        cand_xhm_compact = "".join(cand_sg.xhm().upper().split())
        if space_group_symbol in (cand_hm_compact, cand_xhm_compact):
            if not any(existing == cand_sg for existing in matched_symbol_sgs):
                matched_symbol_sgs.append(cand_sg)

    if space_group_symbol not in allowed_compact_symbols and not matched_symbol_sgs:
        raise ValueError(
            f"MTZ SYMINF space-group symbol {space_group_symbol!r} could not be "
            f"resolved and conflicts with SYMM operations (resolved space group "
            f"{sg_from_ops.xhm()!r}, number {sg_from_ops.number})."
        )

    for cand_sg in matched_symbol_sgs:
        if (
            cand_sg.number != sg_from_ops.number
            or str(cand_sg.centring_type()).upper() != derived_centering
            or set(cand_sg.operations()) != seen_ops
        ):
            raise ValueError(
                f"MTZ SYMINF space-group symbol {space_group_symbol!r} "
                f"(setting {cand_sg.xhm()!r}, number {cand_sg.number}) conflicts with "
                f"SYMM operations (resolved setting {sg_from_ops.xhm()!r}, "
                f"number {sg_from_ops.number})."
            )

    if space_group_symbol not in allowed_compact_symbols:
        raise ValueError(
            f"MTZ SYMINF space-group symbol {space_group_symbol!r} conflicts with "
            f"SYMM-derived space-group setting {sg_from_ops.xhm()!r} "
            f"(accepted compact symbols: {sorted(allowed_compact_symbols)})."
        )

    normalized_declared_pg = "".join(point_group.upper().split()).removeprefix("PG")
    expected_pg_hm = "".join(
        str(sg_from_ops.point_group_hm()).upper().split()
    ).removeprefix("PG")
    if not normalized_declared_pg or normalized_declared_pg != expected_pg_hm:
        raise ValueError(
            f"MTZ SYMINF point group {point_group!r} conflicts with "
            f"SYMM-derived space group {sg_from_ops.xhm()!r} "
            f"(expected point group {sg_from_ops.point_group_hm()!r})."
        )

    if not unit_cell.is_compatible_with_spacegroup(
        sg_from_ops,
        eps=RSLEEP_UNIT_CELL_COMPATIBILITY_EPS,
    ):
        raise ValueError(
            f"MTZ unit cell {cell_floats!r} is metrically incompatible with "
            f"resolved space group {sg_from_ops.xhm()!r} (number {sg_from_ops.number}) "
            f"under Gemmi UnitCell.is_compatible_with_spacegroup("
            f"eps={RSLEEP_UNIT_CELL_COMPATIBILITY_EPS})."
        )

    reciprocal_asu = gemmi.ReciprocalAsu(sg_from_ops)
    symmetry_summary = {
        "cell_a_b_c_alpha_beta_gamma": [float(x) for x in cell_floats],
        "cell_a_b_c_alpha_beta_gamma_decimals": cell_decimal_strs,
        "resolution_limits_inverse_a2_decimals": reso_decimal_strs,
        "unit_cell_volume": float(unit_cell.volume),
        "unit_cell_compatible_with_spacegroup_eps": RSLEEP_UNIT_CELL_COMPATIBILITY_EPS,
        "spacegroup_number": int(sg_from_ops.number),
        "spacegroup_symbol": space_group_symbol,
        "spacegroup_hm": str(sg_from_ops.hm),
        "spacegroup_xhm": str(sg_from_ops.xhm()),
        "point_group": point_group,
        "lattice_type": lattice_type,
        "centering_type": str(group_ops.find_centering()),
        "num_symops": len(ops),
        "num_primitive_symops": len(group_ops.sym_ops),
        "operators_xyz": normalized_operators_xyz,
        "symm_triplets": normalized_triplets,
    }
    return unit_cell, sg_from_ops, group_ops, ops, reciprocal_asu, symmetry_summary


def _binary64_product_sum(lhs: float, rhs: float, addend: float) -> float:
    """Compute IEEE-754 binary64 single-rounding ``lhs * rhs + addend`` via ``Fraction.from_float``.

    Each operand must be a finite Python ``float`` (strictly rejecting ``bool`` and non-float
    types). The exact rational ``Fraction.from_float(lhs) * Fraction.from_float(rhs) +
    Fraction.from_float(addend)`` is rounded once to IEEE-754 binary64 (round-ties-to-even)
    via ``float(...)``, failing closed with :class:`ValueError` if any operand is non-finite,
    rational-to-binary64 conversion raises :class:`OverflowError`, or the rounded result is
    non-finite.
    """
    for field_name, val in (("lhs", lhs), ("rhs", rhs), ("addend", addend)):
        if isinstance(val, bool) or not isinstance(val, float) or not math.isfinite(val):
            raise ValueError(
                f"_binary64_product_sum requires finite binary64 float for {field_name}, "
                f"got {val!r}."
            )
    exact_product_sum = (
        Fraction.from_float(lhs) * Fraction.from_float(rhs)
        + Fraction.from_float(addend)
    )
    try:
        result = float(exact_product_sum)
    except OverflowError as exc:
        raise ValueError(
            f"_binary64_product_sum overflowed binary64 range for "
            f"lhs={lhs!r}, rhs={rhs!r}, addend={addend!r}."
        ) from exc
    if not math.isfinite(result):
        raise ValueError(
            f"_binary64_product_sum overflowed to non-finite binary64 result {result!r} "
            f"for lhs={lhs!r}, rhs={rhs!r}, addend={addend!r}."
        )
    return result


def _retained_resolution_metrics(
    unit_cell: Any,
    hkl: Sequence[int],
) -> tuple[float, float]:
    """Compute ``(inv_d2, d_spacing)`` under the retained orthogonal binary64 FMA convention v1.

    Domain and conventions:
    - Exact right-angle domain (``alpha == 90.0 and beta == 90.0 and gamma == 90.0`` in
      validated binary64 cell angles, with no ``eps``/``isclose``/approximate-``90``
      tolerance): evaluates the orthogonal specialization corresponding to public Gemmi
      ``0.7.5`` ``include/gemmi/unitcell.hpp`` at commit
      ``5cc1c23c6007e0e6cbd69289c6f7c0bff50e943e`` (``UnitCell::calculate_properties``
      lines 197-221 and ``UnitCell::calculate_1_d2_double`` / ``calculate_d`` lines 565-580)
      under the deterministic nested binary64 single-rounding product-plus-sum schedule
      that reproduces the retained Stage 3 reference artifacts across platforms:
      1. Explicit scalar binary64 volume ``ab = float(a * b)``, ``V = float(ab * c)``, and
         reciprocal lengths ``ar = float(float(b * c) / V)``, ``br = float(float(a * c) / V)``,
         ``cr = float(ab / V)`` (without simplifying to ``1.0 / a`` or reinterpreting
         original ``CELL`` decimal tokens).
      2. Explicit binary64 scaled indices ``x = float(ar * float(h))``,
         ``y = float(br * float(k))``, ``z = float(cr * float(l))``, and
         ``yy = float(y * y)``.
      3. Two separate single-rounding binary64 product-plus-sum steps via standard-library
         :func:`_binary64_product_sum` (``Fraction.from_float``):
         ``xy_fused = _binary64_product_sum(x, x, yy)`` and
         ``inv_d2 = _binary64_product_sum(z, z, xy_fused)``.
      4. ``d_spacing = float(1.0 / math.sqrt(inv_d2))`` from that same ``inv_d2``.
    - Nonorthogonal domain (any validated cell where ``not (alpha == 90.0 and beta == 90.0
      and gamma == 90.0)``): preserves the existing Gemmi native ``unit_cell.calculate_1_d2``
      and ``unit_cell.calculate_d`` evaluation path unchanged. This helper defines the
      named retained orthogonal binary64 FMA convention v1 for exact right-angle cells only
      and makes no claim of universal nonorthogonal bitwise portability or observed wheel
      compiler flags.
    - Fails closed with :class:`ValueError` if required cell surface products
      (``ab``, ``bc``, ``ac``), volume (``V``), reciprocal lengths (``ar``, ``br``,
      ``cr``), or final resolution metrics (``inv_d2``, ``sqrt(inv_d2)``,
      ``d_spacing``) are non-finite or non-positive, or if any intermediate overflows
      or becomes non-finite (signed finite scaled indices ``x``, ``y``, ``z`` are
      allowed, and individual squared terms ``yy`` or partial sums ``xy_fused`` may
      be zero on axial or planar reflections when a remaining component makes
      ``inv_d2 > 0.0``).
    """
    h_int, k_int, l_int = _validate_hkl_triplet(
        hkl,
        field_name="hkl",
        allow_origin=False,
    )
    if unit_cell is None:
        raise ValueError("unit_cell is required for resolution metric evaluation.")
    raw_params: list[float] = []
    for attr_name in ("a", "b", "c", "alpha", "beta", "gamma"):
        if not hasattr(unit_cell, attr_name):
            raise ValueError(
                f"unit_cell is missing required crystallographic attribute {attr_name!r}."
            )
        raw_val = getattr(unit_cell, attr_name)
        if isinstance(raw_val, bool) or not isinstance(raw_val, (int, float)):
            raise ValueError(
                f"unit_cell.{attr_name} must be a finite real number, got {raw_val!r}."
            )
        f_val = float(raw_val)
        if not math.isfinite(f_val):
            raise ValueError(
                f"unit_cell.{attr_name} must be finite, got {raw_val!r}."
            )
        raw_params.append(f_val)
    a, b, c, alpha, beta, gamma = raw_params
    if (
        a <= 0.0
        or b <= 0.0
        or c <= 0.0
        or not (0.0 < alpha < 180.0)
        or not (0.0 < beta < 180.0)
        or not (0.0 < gamma < 180.0)
    ):
        raise ValueError(
            f"Invalid unit_cell parameters for resolution metrics: "
            f"{(a, b, c, alpha, beta, gamma)!r}."
        )

    hkl_tuple = (h_int, k_int, l_int)
    if alpha == 90.0 and beta == 90.0 and gamma == 90.0:
        ab = float(a * b)
        volume = float(ab * c)
        bc = float(b * c)
        ac = float(a * c)
        if (
            not math.isfinite(ab)
            or ab <= 0.0
            or not math.isfinite(volume)
            or volume <= 0.0
            or not math.isfinite(bc)
            or bc <= 0.0
            or not math.isfinite(ac)
            or ac <= 0.0
        ):
            raise ValueError(
                f"Reflection {hkl_tuple} produced non-positive or non-finite resolution "
                f"metrics: orthogonal cell volume/surface intermediate overflow or "
                f"underflow (ab={ab!r}, bc={bc!r}, ac={ac!r}, volume={volume!r})."
            )
        ar = float(bc / volume)
        br = float(ac / volume)
        cr = float(ab / volume)
        if (
            not math.isfinite(ar)
            or ar <= 0.0
            or not math.isfinite(br)
            or br <= 0.0
            or not math.isfinite(cr)
            or cr <= 0.0
        ):
            raise ValueError(
                f"Reflection {hkl_tuple} produced non-positive or non-finite resolution "
                f"metrics: orthogonal reciprocal lengths (ar={ar!r}, br={br!r}, cr={cr!r})."
            )
        h_f = float(h_int)
        k_f = float(k_int)
        l_f = float(l_int)
        x = float(ar * h_f)
        y = float(br * k_f)
        z = float(cr * l_f)
        yy = float(y * y)
        if (
            not math.isfinite(x)
            or not math.isfinite(y)
            or not math.isfinite(z)
            or not math.isfinite(yy)
        ):
            raise ValueError(
                f"Reflection {hkl_tuple} produced non-positive or non-finite resolution "
                f"metrics: orthogonal scaled HKL intermediate overflow "
                f"(x={x!r}, y={y!r}, z={z!r}, yy={yy!r})."
            )
        try:
            xy_fused = _binary64_product_sum(x, x, yy)
            inv_d2 = _binary64_product_sum(z, z, xy_fused)
        except ValueError as exc:
            raise ValueError(
                f"Reflection {hkl_tuple} produced non-positive or non-finite resolution "
                f"metrics: {exc}"
            ) from exc
        if not math.isfinite(inv_d2) or inv_d2 <= 0.0:
            raise ValueError(
                f"Reflection {hkl_tuple} produced non-positive or non-finite resolution "
                f"metrics: 1/d^2={inv_d2!r}."
            )
        sqrt_inv_d2 = math.sqrt(inv_d2)
        if not math.isfinite(sqrt_inv_d2) or sqrt_inv_d2 <= 0.0:
            raise ValueError(
                f"Reflection {hkl_tuple} produced non-positive or non-finite resolution "
                f"metrics: sqrt(1/d^2)={sqrt_inv_d2!r}."
            )
        d_spacing = float(1.0 / sqrt_inv_d2)
    else:
        inv_d2 = float(unit_cell.calculate_1_d2([h_int, k_int, l_int]))
        d_spacing = float(unit_cell.calculate_d([h_int, k_int, l_int]))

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
    return inv_d2, d_spacing


def _validate_u01_reflection_gates(
    *,
    raw_rows: int,
    eligible_rows: int,
    free_rows: int,
    work_rows: int,
    excluded_or_padding_rows: int,
) -> None:
    if raw_rows < 1 or eligible_rows < 1:
        raise ValueError(
            f"MTZ must have positive raw and eligible reflection counts, got "
            f"raw_rows={raw_rows}, eligible_rows={eligible_rows}."
        )
    if raw_rows != eligible_rows + excluded_or_padding_rows:
        raise ValueError(
            f"MTZ raw_rows ({raw_rows}) != eligible_rows ({eligible_rows}) + "
            f"excluded_or_padding_rows ({excluded_or_padding_rows})."
        )
    if eligible_rows != free_rows + work_rows:
        raise ValueError(
            f"MTZ eligible_rows ({eligible_rows}) != free_rows ({free_rows}) + "
            f"work_rows ({work_rows})."
        )
    if free_rows < MIN_FREE_REFLECTIONS:
        raise ValueError(
            f"MTZ has {free_rows} free reflections; U01 requires >= {MIN_FREE_REFLECTIONS}."
        )
    if work_rows < MIN_WORK_REFLECTIONS:
        raise ValueError(
            f"MTZ has {work_rows} work reflections; U01 requires >= {MIN_WORK_REFLECTIONS}."
        )
    scaled_free = FREE_FRACTION_DENOMINATOR * free_rows
    lower_bound = FREE_FRACTION_MIN_NUMERATOR * eligible_rows
    upper_bound = FREE_FRACTION_MAX_NUMERATOR * eligible_rows
    if scaled_free < lower_bound or scaled_free > upper_bound:
        raise ValueError(
            f"MTZ free reflection fraction ({free_rows}/{eligible_rows}) is outside "
            f"inclusive U01 bounds [4.5%, 10.5%] "
            f"({FREE_FRACTION_MIN_NUMERATOR}/{FREE_FRACTION_DENOMINATOR} <= "
            f"free/eligible <= {FREE_FRACTION_MAX_NUMERATOR}/{FREE_FRACTION_DENOMINATOR})."
        )


def _hkl_list_digest(hkls: Sequence[Sequence[int]]) -> str:
    return canonical_json_sha256({"hkls": [[int(h), int(k), int(l_idx)] for h, k, l_idx in hkls]})


def _read_mtz_observation_triplets(
    parent_mtz_bytes: bytes,
    *,
    f_label: str,
    sigf_label: str,
    flag_label: str,
) -> dict[tuple[int, int, int], tuple[float, float, float]]:
    """Compose ``mtz_observations`` 2-column reads identically to ``t03_reflection_retention._rows``."""
    obs_f_sigf = mtz_observations(parent_mtz_bytes, (f_label, sigf_label))
    obs_f_flag = mtz_observations(parent_mtz_bytes, (f_label, flag_label))
    if list(obs_f_sigf.keys()) != list(obs_f_flag.keys()):
        raise ValueError(
            "MTZ observation HKL keys or row ordering differ between "
            "(F, SIGF) and (F, flag) reads."
        )
    out: dict[tuple[int, int, int], tuple[float, float, float]] = {}
    for raw_hkl, (f_word, sigf_word) in obs_f_sigf.items():
        f_word_check, flag_word = obs_f_flag[raw_hkl]
        if f_word != f_word_check:
            raise ValueError(
                f"Inconsistent 4-byte F word for reflection {raw_hkl} between "
                f"(F, SIGF) and (F, flag) reads."
            )
        hkl_triplet = (int(raw_hkl[0]), int(raw_hkl[1]), int(raw_hkl[2]))
        f_val = float(struct.unpack("<f", f_word)[0])
        sigf_val = float(struct.unpack("<f", sigf_word)[0])
        flag_val = float(struct.unpack("<f", flag_word)[0])
        out[hkl_triplet] = (f_val, sigf_val, flag_val)
    return out


def plan_rsleep_partition(
    parent_mtz_bytes: bytes,
    *,
    expected_parent_mtz_sha256: str,
    input_labels: Sequence[str],
    flag_values: set[int] | frozenset[int] | Sequence[int],
    free_value: int,
    synthetic_fixture: bool = False,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Plan the deterministic 20-shell 5% (min 50) R_sleep partition from raw parent MTZ bytes.

    Enforces:
    - Exact SHA-256 match between ``parent_mtz_bytes`` and ``expected_parent_mtz_sha256``.
    - Full T03 reflection self-admission (:func:`t03_reflection_retention.audit_mtz_retention`)
      and ``U01`` reflection count / free-fraction thresholds.
    - Rejection of duplicate ``COLUMN`` labels, duplicate exact ``HKL``s, ``(0, 0, 0)``
      reflections, and symmetry-equivalent or Friedel-equivalent duplicate rows across the
      stored MTZ reflection table using ``gemmi`` space-group and reciprocal-ASU operations.
    - Preservation of usable zero/negative ``F`` reflections inside ``eligible_rows`` and
      retention of ``NaN``/``SIGF <= 0`` padding rows in ``excluded_or_padding_hkls`` disjoint
      from ``work_hkls``, ``free_hkls``, and ``sleep_hkls``.
    """
    _reject_extra_kwargs(extra_kwargs, context="plan_rsleep_partition")
    checked_synthetic = validate_strict_bool(
        synthetic_fixture,
        field_name="synthetic_fixture",
    )
    checked_expected_sha = validate_sha256(
        expected_parent_mtz_sha256,
        field_name="expected_parent_mtz_sha256",
    )
    actual_parent_sha = sha256_bytes(
        parent_mtz_bytes,
        field_name="parent_mtz_bytes",
    )
    if actual_parent_sha != checked_expected_sha:
        raise ValueError(
            f"expected_parent_mtz_sha256 mismatch: expected {checked_expected_sha}, "
            f"recomputed {actual_parent_sha} from parent_mtz_bytes."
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

    _header_offset, _header_lines = _mtz_headers(parent_mtz_bytes)
    cryst_ctx = mtz_crystallographic_context(parent_mtz_bytes)
    unit_cell, sg_obj, group_ops, ops, reciprocal_asu, symmetry_summary = (
        _validate_and_resolve_mtz_symmetry(cryst_ctx)
    )
    observations = _read_mtz_observation_triplets(
        parent_mtz_bytes,
        f_label=f_label,
        sigf_label=sigf_label,
        flag_label=flag_label,
    )

    parent_all_hkls_in_order: list[tuple[int, int, int]] = []
    seen_asu_to_hkl: dict[tuple[int, int, int], tuple[int, int, int]] = {}
    seen_orbit_to_hkl: dict[tuple[int, int, int], tuple[int, int, int]] = {}

    work_entries: list[_WorkReflectionEntry] = []
    free_hkls: list[tuple[int, int, int]] = []
    excluded_or_padding_hkls: list[tuple[int, int, int]] = []
    excluded_nonfinite_f_count = 0
    excluded_nonpositive_or_nonfinite_sigf_count = 0
    zero_f_count = 0
    negative_f_count = 0

    for hkl_tuple, (f_val, sigf_val, flag_val) in observations.items():
        if hkl_tuple == (0, 0, 0):
            raise ValueError(
                "MTZ reflection table contains forbidden origin reflection (0, 0, 0)."
            )
        h_int, k_int, l_int = hkl_tuple
        parent_all_hkls_in_order.append(hkl_tuple)

        asu_raw, _isign = reciprocal_asu.to_asu([h_int, k_int, l_int], group_ops)
        asu_key = (int(asu_raw[0]), int(asu_raw[1]), int(asu_raw[2]))

        orbit_mates: set[tuple[int, int, int]] = set()
        for op in ops:
            mh, mk, ml = op.apply_to_hkl([h_int, k_int, l_int])
            mate = (int(mh), int(mk), int(ml))
            neg_mate = (-int(mh), -int(mk), -int(ml))
            orbit_mates.add(mate)
            orbit_mates.add(neg_mate)
        orbit_key = min(orbit_mates)

        prev_hkl = seen_asu_to_hkl.get(asu_key) or seen_orbit_to_hkl.get(orbit_key)
        if prev_hkl is not None:
            if hkl_tuple == (-prev_hkl[0], -prev_hkl[1], -prev_hkl[2]):
                raise ValueError(
                    f"MTZ contains Friedel-equivalent duplicate reflections "
                    f"{prev_hkl} and {hkl_tuple} under space group {sg_obj.xhm()!r}; "
                    f"Stage 3 R_sleep planner requires unique reflections without "
                    f"unmerged Friedel mates."
                )
            raise ValueError(
                f"MTZ contains symmetry-equivalent duplicate reflections "
                f"{prev_hkl} and {hkl_tuple} (reciprocal ASU {asu_key}) under "
                f"space group {sg_obj.xhm()!r}; Stage 3 R_sleep planner fails closed "
                f"on equivalent-row ambiguity."
            )
        seen_asu_to_hkl[asu_key] = hkl_tuple
        seen_orbit_to_hkl[orbit_key] = hkl_tuple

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

        if flag_int == checked_free_value:
            free_hkls.append(hkl_tuple)
        else:
            work_entries.append(
                _WorkReflectionEntry(
                    hkl=hkl_tuple,
                    inv_d2=inv_d2,
                    d_spacing=d_spacing,
                    f_val=float(f_val),
                    sigf_val=float(sigf_val),
                    flag_val=flag_int,
                )
            )

    raw_rows = len(parent_all_hkls_in_order)
    free_rows = len(free_hkls)
    work_rows = len(work_entries)
    eligible_rows = free_rows + work_rows
    excluded_rows = len(excluded_or_padding_hkls)

    t03_in = t03_self_audit["input"]
    if (
        raw_rows != int(t03_in["raw_rows"])
        or eligible_rows != int(t03_in["eligible_rows"])
        or free_rows != int(t03_in["free_rows"])
        or work_rows != int(t03_in["work_rows"])
        or zero_f_count != int(t03_in["zero_f"])
        or negative_f_count != int(t03_in["negative_f"])
        or excluded_nonfinite_f_count != int(t03_in["excluded_nonfinite_f"])
        or excluded_nonpositive_or_nonfinite_sigf_count
        != int(t03_in["excluded_nonpositive_or_nonfinite_sigf"])
    ):
        raise ValueError(
            "Internal observation classification disagreed with t03_reflection_retention."
        )

    _validate_u01_reflection_gates(
        raw_rows=raw_rows,
        eligible_rows=eligible_rows,
        free_rows=free_rows,
        work_rows=work_rows,
        excluded_or_padding_rows=excluded_rows,
    )

    ordered_work_entries = sorted(
        work_entries,
        key=lambda entry: (entry.inv_d2, entry.hkl[0], entry.hkl[1], entry.hkl[2]),
    )
    seed_hex = derive_rsleep_seed_hex(actual_parent_sha)
    quota_plan = compute_rsleep_shell_quotas(work_rows, num_shells=RSLEEP_NUM_SHELLS)

    shells_receipt: list[dict[str, Any]] = []
    all_sleep_hkls: list[tuple[int, int, int]] = []
    all_retained_work_hkls: list[tuple[int, int, int]] = []

    cursor = 0
    for shell_idx in range(RSLEEP_NUM_SHELLS):
        shell_id = shell_idx + 1
        shell_size = quota_plan["shell_sizes"][shell_idx]
        shell_sleep_quota = quota_plan["shell_sleep_quotas"][shell_idx]
        shell_slice = ordered_work_entries[cursor : cursor + shell_size]
        cursor += shell_size
        if len(shell_slice) != shell_size or shell_size < 1:
            raise AssertionError(
                f"Shell {shell_id} slice size mismatch: expected {shell_size}, "
                f"got {len(shell_slice)}."
            )

        ranked_items: list[tuple[str, _WorkReflectionEntry]] = [
            (compute_rsleep_hkl_rank_hex(seed_hex, shell_id, entry.hkl), entry)
            for entry in shell_slice
        ]
        ranked_items.sort(
            key=lambda pair: (pair[0], pair[1].hkl[0], pair[1].hkl[1], pair[1].hkl[2])
        )
        selected_sleep_pairs = ranked_items[:shell_sleep_quota]
        retained_work_pairs = ranked_items[shell_sleep_quota:]

        shell_sleep_by_rank = [
            [int(e.hkl[0]), int(e.hkl[1]), int(e.hkl[2])]
            for _r, e in selected_sleep_pairs
        ]
        shell_sleep_sorted = sorted(e.hkl for _r, e in selected_sleep_pairs)
        shell_retained_sorted = sorted(e.hkl for _r, e in retained_work_pairs)

        all_sleep_hkls.extend(shell_sleep_sorted)
        all_retained_work_hkls.extend(shell_retained_sorted)

        shells_receipt.append(
            {
                "shell_id": shell_id,
                "work_count": shell_size,
                "sleep_quota": shell_sleep_quota,
                "retained_work_count": shell_size - shell_sleep_quota,
                "inv_d2_min": float(shell_slice[0].inv_d2),
                "inv_d2_max": float(shell_slice[-1].inv_d2),
                "d_max_angstrom": float(shell_slice[0].d_spacing),
                "d_min_angstrom": float(shell_slice[-1].d_spacing),
                "first_ordered_work_hkl": [
                    int(shell_slice[0].hkl[0]),
                    int(shell_slice[0].hkl[1]),
                    int(shell_slice[0].hkl[2]),
                ],
                "last_ordered_work_hkl": [
                    int(shell_slice[-1].hkl[0]),
                    int(shell_slice[-1].hkl[1]),
                    int(shell_slice[-1].hkl[2]),
                ],
                "selected_by_rank_order_hkls": shell_sleep_by_rank,
                "sleep_hkls": [
                    [int(h), int(k), int(l_idx)] for h, k, l_idx in shell_sleep_sorted
                ],
                "retained_work_hkls": [
                    [int(h), int(k), int(l_idx)]
                    for h, k, l_idx in shell_retained_sorted
                ],
            }
        )

    if cursor != work_rows:
        raise AssertionError(f"Shell partition consumed {cursor} rows, expected {work_rows}.")

    canonical_parent_all = [
        [int(h), int(k), int(l_idx)] for h, k, l_idx in sorted(parent_all_hkls_in_order)
    ]
    canonical_work = [
        [int(e.hkl[0]), int(e.hkl[1]), int(e.hkl[2])]
        for e in sorted(work_entries, key=lambda x: x.hkl)
    ]
    canonical_retained_work = [
        [int(h), int(k), int(l_idx)] for h, k, l_idx in sorted(all_retained_work_hkls)
    ]
    canonical_free = [[int(h), int(k), int(l_idx)] for h, k, l_idx in sorted(free_hkls)]
    canonical_sleep = [
        [int(h), int(k), int(l_idx)] for h, k, l_idx in sorted(all_sleep_hkls)
    ]
    canonical_excluded = [
        [int(h), int(k), int(l_idx)]
        for h, k, l_idx in sorted(excluded_or_padding_hkls)
    ]

    sleep_set = set(all_sleep_hkls)
    retained_work_set = set(all_retained_work_hkls)
    work_set = {e.hkl for e in work_entries}
    free_set = set(free_hkls)
    excluded_set = set(excluded_or_padding_hkls)
    parent_all_set = set(parent_all_hkls_in_order)

    if len(sleep_set) != quota_plan["total_sleep_count"]:
        raise AssertionError("Duplicate or missing HKL in sleep_set.")
    if len(retained_work_set) != quota_plan["retained_work_count"]:
        raise AssertionError("Duplicate or missing HKL in retained_work_set.")
    if sleep_set & retained_work_set:
        raise AssertionError("sleep_set and retained_work_set must be disjoint.")
    if sleep_set & free_set:
        raise AssertionError("sleep_set and free_set must be disjoint.")
    if retained_work_set & free_set:
        raise AssertionError("retained_work_set and free_set must be disjoint.")
    if (sleep_set | retained_work_set) != work_set:
        raise AssertionError("sleep_set union retained_work_set must equal work_set.")
    if (work_set | free_set) & excluded_set:
        raise AssertionError("eligible_set and excluded_set must be disjoint.")
    if (work_set | free_set | excluded_set) != parent_all_set:
        raise AssertionError("Partition union must equal parent_all_set.")

    payload: dict[str, Any] = {
        "schema": RSLEEP_PARTITION_PLAN_SCHEMA,
        "stage3_status": "rsleep_partition_planned_not_materialized",
        "convention_version": RSLEEP_CONVENTION_VERSION,
        "convention_status": RSLEEP_CONVENTION_STATUS,
        "convention_note": RSLEEP_CONVENTION_NOTE,
        "synthetic_fixture": checked_synthetic,
        "parent_mtz_sha256": actual_parent_sha,
        "parent_mtz_byte_length": len(parent_mtz_bytes),
        "input_selectors": {
            "input_labels": [f_label, sigf_label, flag_label],
            "f_label": f_label,
            "sigf_label": sigf_label,
            "flag_label": flag_label,
            "flag_values": valid_flag_list,
            "free_value": checked_free_value,
            "work_flag_values": [v for v in valid_flag_list if v != checked_free_value],
        },
        "seed_derivation": {
            "algorithm": "HMAC-SHA256",
            "domain_key_ascii": RSLEEP_HMAC_DOMAIN_KEY_ASCII,
            "message_source": "parent_mtz_sha256_ascii",
            "rank_domain_tag": RSLEEP_RANK_DOMAIN_TAG,
            "seed_hex": seed_hex,
            "seed_is_public_reproducible_not_secret": True,
        },
        "seed_hex": seed_hex,
        "seed_is_public_reproducible_not_secret": True,
        "crystallographic_context": symmetry_summary,
        "counts": {
            "raw_rows": raw_rows,
            "eligible_rows": eligible_rows,
            "work_rows": work_rows,
            "retained_work_rows": quota_plan["retained_work_count"],
            "free_rows": free_rows,
            "sleep_rows": quota_plan["total_sleep_count"],
            "excluded_or_padding_rows": excluded_rows,
            "excluded_nonfinite_f": excluded_nonfinite_f_count,
            "excluded_nonpositive_or_nonfinite_sigf": (
                excluded_nonpositive_or_nonfinite_sigf_count
            ),
            "zero_f_eligible_rows": zero_f_count,
            "negative_f_eligible_rows": negative_f_count,
            "num_shells": RSLEEP_NUM_SHELLS,
            "shell_sizes": quota_plan["shell_sizes"],
            "shell_sleep_quotas": quota_plan["shell_sleep_quotas"],
            "shell_retained_work_counts": quota_plan["shell_retained_work_counts"],
        },
        "hkl_set_digests": {
            "parent_all_hkls_sha256": _hkl_list_digest(canonical_parent_all),
            "work_hkls_sha256": _hkl_list_digest(canonical_work),
            "retained_work_hkls_sha256": _hkl_list_digest(canonical_retained_work),
            "free_hkls_sha256": _hkl_list_digest(canonical_free),
            "sleep_hkls_sha256": _hkl_list_digest(canonical_sleep),
            "excluded_or_padding_hkls_sha256": _hkl_list_digest(canonical_excluded),
        },
        "parent_all_hkls": canonical_parent_all,
        "work_hkls": canonical_work,
        "retained_work_hkls": canonical_retained_work,
        "free_hkls": canonical_free,
        "sleep_hkls": canonical_sleep,
        "excluded_or_padding_hkls": canonical_excluded,
        "shells": shells_receipt,
        "physical_derivative_created": False,
        "custodian_enclave_locked": False,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["plan_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def _parse_hkl_set_from_receipt(
    raw_list: Any,
    *,
    field_name: str,
) -> tuple[list[list[int]], set[tuple[int, int, int]]]:
    if not isinstance(raw_list, list):
        raise ValueError(f"{field_name} must be a list of [H, K, L] triplets.")
    canonical_list: list[list[int]] = []
    hkl_set: set[tuple[int, int, int]] = set()
    prev_triplet: tuple[int, int, int] | None = None
    for idx, item in enumerate(raw_list):
        triplet = _validate_hkl_triplet(
            item,
            field_name=f"{field_name}[{idx}]",
            allow_origin=False,
        )
        if triplet in hkl_set:
            raise ValueError(
                f"{field_name} contains duplicate HKL {list(triplet)} at index {idx}."
            )
        if prev_triplet is not None and triplet < prev_triplet:
            raise ValueError(
                f"{field_name} must be sorted in ascending (H, K, L) order; "
                f"{list(triplet)} appears after {list(prev_triplet)}."
            )
        prev_triplet = triplet
        hkl_set.add(triplet)
        canonical_list.append([triplet[0], triplet[1], triplet[2]])
    return canonical_list, hkl_set


def verify_rsleep_partition_plan(
    plan_receipt: bytes | Mapping[str, Any],
    *,
    parent_mtz_bytes: bytes,
    expected_parent_mtz_sha256: str | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a Stage 3 R_sleep partition plan receipt by replanning from ``parent_mtz_bytes``.

    A self-digest (``plan_receipt_sha256``) alone is NEVER sufficient for admission:
    this verifier checks internal set disjointness and status flags, then replans from
    ``parent_mtz_bytes`` to detect any forged HKL replacement, free/sleep overlap, or
    modified shell membership.
    """
    _reject_extra_kwargs(extra_kwargs, context="verify_rsleep_partition_plan")

    if isinstance(plan_receipt, bytes):
        doc: dict[str, Any] = parse_strict_json_bytes(
            plan_receipt,
            field_name="plan_receipt",
        )
    elif isinstance(plan_receipt, Mapping):
        doc = copy.deepcopy(dict(plan_receipt))
    else:
        raise ValueError(
            f"plan_receipt must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(plan_receipt).__name__}."
        )

    assert_no_forged_status_claims(doc, context="plan_receipt")

    for false_flag in (
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "physical_derivative_created",
        "custodian_enclave_locked",
    ):
        val = validate_strict_bool(
            doc.get(false_flag),
            field_name=f"plan_receipt.{false_flag}",
        )
        if val is not False:
            raise ValueError(f"plan_receipt.{false_flag} must be False, got {val!r}.")

    if doc.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"plan_receipt.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {doc.get('registration_status')!r}."
        )
    if doc.get("selected_identifier") is not None:
        raise ValueError("plan_receipt.selected_identifier must be None.")

    seed_pub = validate_strict_bool(
        doc.get("seed_is_public_reproducible_not_secret"),
        field_name="plan_receipt.seed_is_public_reproducible_not_secret",
    )
    if seed_pub is not True:
        raise ValueError(
            "plan_receipt.seed_is_public_reproducible_not_secret must be True."
        )

    if doc.get("schema") != RSLEEP_PARTITION_PLAN_SCHEMA:
        raise ValueError(
            f"plan_receipt.schema must be {RSLEEP_PARTITION_PLAN_SCHEMA!r}, "
            f"got {doc.get('schema')!r}."
        )
    if doc.get("convention_version") != RSLEEP_CONVENTION_VERSION:
        raise ValueError(
            f"plan_receipt.convention_version must be {RSLEEP_CONVENTION_VERSION!r}, "
            f"got {doc.get('convention_version')!r}."
        )
    if doc.get("convention_status") != RSLEEP_CONVENTION_STATUS:
        raise ValueError(
            f"plan_receipt.convention_status must be {RSLEEP_CONVENTION_STATUS!r}, "
            f"got {doc.get('convention_status')!r}."
        )
    if doc.get("convention_note") != RSLEEP_CONVENTION_NOTE:
        raise ValueError(
            "plan_receipt.convention_note does not match authoritative "
            "RSLEEP_CONVENTION_NOTE."
        )

    cryst_ctx_doc = doc.get("crystallographic_context")
    if not isinstance(cryst_ctx_doc, Mapping):
        raise ValueError("plan_receipt.crystallographic_context must be a mapping.")
    eps_val = cryst_ctx_doc.get("unit_cell_compatible_with_spacegroup_eps")
    if (
        isinstance(eps_val, bool)
        or not isinstance(eps_val, float)
        or eps_val != RSLEEP_UNIT_CELL_COMPATIBILITY_EPS
    ):
        raise ValueError(
            f"plan_receipt.crystallographic_context.unit_cell_compatible_with_spacegroup_eps "
            f"is fixed at {RSLEEP_UNIT_CELL_COMPATIBILITY_EPS} and is not caller-authoritative; "
            f"got {eps_val!r}."
        )

    declared_plan_sha = validate_sha256(
        doc.get("plan_receipt_sha256"),
        field_name="plan_receipt.plan_receipt_sha256",
    )
    payload_without_self_sha = {
        k: v for k, v in doc.items() if k != "plan_receipt_sha256"
    }
    recomputed_plan_sha = canonical_json_sha256(payload_without_self_sha)
    if recomputed_plan_sha != declared_plan_sha:
        raise ValueError(
            f"plan_receipt.plan_receipt_sha256 mismatch: declared {declared_plan_sha}, "
            f"recomputed {recomputed_plan_sha}."
        )

    _, claimed_parent_all_set = _parse_hkl_set_from_receipt(
        doc.get("parent_all_hkls"),
        field_name="plan_receipt.parent_all_hkls",
    )
    _, claimed_work_set = _parse_hkl_set_from_receipt(
        doc.get("work_hkls"),
        field_name="plan_receipt.work_hkls",
    )
    _, claimed_retained_work_set = _parse_hkl_set_from_receipt(
        doc.get("retained_work_hkls"),
        field_name="plan_receipt.retained_work_hkls",
    )
    _, claimed_free_set = _parse_hkl_set_from_receipt(
        doc.get("free_hkls"),
        field_name="plan_receipt.free_hkls",
    )
    _, claimed_sleep_set = _parse_hkl_set_from_receipt(
        doc.get("sleep_hkls"),
        field_name="plan_receipt.sleep_hkls",
    )
    _, claimed_excluded_set = _parse_hkl_set_from_receipt(
        doc.get("excluded_or_padding_hkls"),
        field_name="plan_receipt.excluded_or_padding_hkls",
    )

    free_sleep_overlap = sorted(claimed_free_set & claimed_sleep_set)
    if free_sleep_overlap:
        raise ValueError(
            f"plan_receipt has forbidden overlap between free_hkls and sleep_hkls "
            f"({len(free_sleep_overlap)} overlapping reflection(s), first "
            f"{list(free_sleep_overlap[0])})."
        )
    sleep_retained_overlap = sorted(claimed_sleep_set & claimed_retained_work_set)
    if sleep_retained_overlap:
        raise ValueError(
            f"plan_receipt has forbidden overlap between sleep_hkls and "
            f"retained_work_hkls ({len(sleep_retained_overlap)} overlapping "
            f"reflection(s), first {list(sleep_retained_overlap[0])})."
        )
    free_retained_overlap = sorted(claimed_free_set & claimed_retained_work_set)
    if free_retained_overlap:
        raise ValueError(
            f"plan_receipt has forbidden overlap between free_hkls and "
            f"retained_work_hkls ({len(free_retained_overlap)} overlapping "
            f"reflection(s))."
        )
    if (claimed_sleep_set | claimed_retained_work_set) != claimed_work_set:
        raise ValueError(
            "plan_receipt sleep_hkls union retained_work_hkls does not equal work_hkls."
        )
    if (claimed_work_set | claimed_free_set) & claimed_excluded_set:
        raise ValueError(
            "plan_receipt excluded_or_padding_hkls overlaps work_hkls or free_hkls."
        )
    if (claimed_work_set | claimed_free_set | claimed_excluded_set) != claimed_parent_all_set:
        raise ValueError(
            "plan_receipt work_hkls, free_hkls, and excluded_or_padding_hkls do not "
            "partition parent_all_hkls."
        )

    claimed_parent_sha = validate_sha256(
        doc.get("parent_mtz_sha256"),
        field_name="plan_receipt.parent_mtz_sha256",
    )
    if expected_parent_mtz_sha256 is not None:
        checked_caller_sha = validate_sha256(
            expected_parent_mtz_sha256,
            field_name="expected_parent_mtz_sha256",
        )
        if checked_caller_sha != claimed_parent_sha:
            raise ValueError(
                f"expected_parent_mtz_sha256 ({checked_caller_sha}) does not match "
                f"plan_receipt.parent_mtz_sha256 ({claimed_parent_sha})."
            )

    selectors = doc.get("input_selectors")
    if not isinstance(selectors, Mapping):
        raise ValueError("plan_receipt.input_selectors must be a mapping.")
    input_labels = selectors.get("input_labels")
    flag_values = selectors.get("flag_values")
    free_value = selectors.get("free_value")
    synthetic_fixture = validate_strict_bool(
        doc.get("synthetic_fixture"),
        field_name="plan_receipt.synthetic_fixture",
    )

    replanned = plan_rsleep_partition(
        parent_mtz_bytes,
        expected_parent_mtz_sha256=claimed_parent_sha,
        input_labels=input_labels,
        flag_values=flag_values,
        free_value=free_value,
        synthetic_fixture=synthetic_fixture,
    )

    if doc.get("sleep_hkls") != replanned["sleep_hkls"]:
        raise ValueError(
            "plan_receipt.sleep_hkls does not match deterministic replanning from "
            "parent_mtz_bytes (forged or modified R_sleep HKL selection detected)."
        )
    if doc.get("retained_work_hkls") != replanned["retained_work_hkls"]:
        raise ValueError(
            "plan_receipt.retained_work_hkls does not match deterministic replanning "
            "from parent_mtz_bytes."
        )
    if doc.get("free_hkls") != replanned["free_hkls"]:
        raise ValueError(
            "plan_receipt.free_hkls does not match deterministic replanning from "
            "parent_mtz_bytes."
        )
    if doc.get("work_hkls") != replanned["work_hkls"]:
        raise ValueError(
            "plan_receipt.work_hkls does not match deterministic replanning from "
            "parent_mtz_bytes."
        )
    if doc.get("excluded_or_padding_hkls") != replanned["excluded_or_padding_hkls"]:
        raise ValueError(
            "plan_receipt.excluded_or_padding_hkls does not match deterministic "
            "replanning from parent_mtz_bytes."
        )
    if doc.get("shells") != replanned["shells"]:
        raise ValueError(
            "plan_receipt.shells does not match deterministic replanning from "
            "parent_mtz_bytes."
        )
    if doc != replanned:
        raise ValueError(
            "plan_receipt content does not match authoritative replanned receipt "
            "from parent_mtz_bytes."
        )

    return replanned


def _exact_decimal_str(value: Decimal) -> str:
    """Format a finite ``Decimal`` without trailing fractional zeros (matching ``audit_1sar_retained_evidence``)."""
    if not value.is_finite():
        raise ValueError(f"Expected finite Decimal, got {value!r}.")
    sign, digits, exponent = value.as_tuple()
    digits_list = list(digits)
    while len(digits_list) > 1 and digits_list[-1] == 0:
        digits_list.pop()
        exponent += 1
    return str(Decimal((sign, tuple(digits_list), exponent)))


def _pad80_card(card: str) -> bytes:
    """Encode an MTZ header card as 80 space-padded ASCII bytes."""
    try:
        encoded = card.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError(f"MTZ header card is not ASCII: {card!r}.") from exc
    if len(encoded) > 80:
        raise ValueError(
            f"MTZ header card exceeds 80 ASCII bytes ({len(encoded)} bytes): {card!r}."
        )
    return encoded.ljust(80, b" ")


def _validate_mtz_serialized_extent_and_trailer(
    blob: bytes,
    *,
    role_label: str,
) -> dict[str, Any]:
    """Validate the serialized MTZ byte extent and bounded trailer grammar after ``END``.

    Historical raw header readers (``_mtz_headers``) and ``gemmi.read_mtz_file`` stop reading
    header records at ``END``, which would otherwise allow arbitrary bytes (such as an entire
    ``parent_mtz_bytes`` payload) to be appended after ``END`` without changing parsed headers
    or reflection arrays.

    Supported trailer variants after the single canonical 80-byte space-padded ``END`` card:
    1. ``"end_only"``: zero bytes after ``_pad80_card("END")``.
    2. ``"end_plus_mtzendofheaders_card"``: exactly one 80-byte space-padded
       ``_pad80_card("MTZENDOFHEADERS")`` card and zero bytes after it (matching locked
       ``gemmi 0.7.5`` ``Mtz.write_to_bytes()`` output).
    """
    sha256_bytes(blob, field_name=f"{role_label}_mtz_bytes")
    if len(blob) < 160 or blob[:4] != b"MTZ " or blob[8:10] != bytes.fromhex("4441"):
        raise ValueError(
            f"{role_label} MTZ must start with little-endian IEEE 'MTZ ' preamble."
        )
    header_offset = (struct.unpack("<i", blob[4:8])[0] - 1) * 4
    if not (80 <= header_offset < len(blob)) or (header_offset - 80) % 4 != 0:
        raise ValueError(
            f"{role_label} MTZ has invalid header_offset {header_offset} for total "
            f"byte_length {len(blob)}."
        )

    end_card_bytes = _pad80_card("END")
    mtzendofheaders_card_bytes = _pad80_card("MTZENDOFHEADERS")
    end_card_offset: int | None = None
    header_card_count_before_end = 0
    pos = header_offset
    while pos < len(blob):
        record = blob[pos : pos + 80]
        if len(record) != 80:
            raise ValueError(
                f"{role_label} MTZ has incomplete {len(record)}-byte header record at "
                f"offset {pos} before END record."
            )
        try:
            card_text = record.decode("ascii")
        except UnicodeDecodeError as exc:
            raise ValueError(
                f"{role_label} MTZ has non-ASCII header record at offset {pos} before END."
            ) from exc
        if any(b < 0x20 or b > 0x7E for b in record):
            raise ValueError(
                f"{role_label} MTZ has non-printable ASCII byte in header record at "
                f"offset {pos}."
            )
        stripped = card_text.strip()
        first_token = stripped.split()[0] if stripped else ""
        if first_token == "MTZENDOFHEADERS":
            raise ValueError(
                f"{role_label} MTZ has unexpected MTZENDOFHEADERS record at offset {pos} "
                f"before END record."
            )
        if stripped == "END" or first_token == "END":
            if record != end_card_bytes:
                raise ValueError(
                    f"{role_label} MTZ has malformed or ambiguous END header record "
                    f"{card_text!r} at offset {pos}; expected exact 80-byte space-padded "
                    f"'END' card."
                )
            end_card_offset = pos
            break
        header_card_count_before_end += 1
        pos += 80

    if end_card_offset is None:
        raise ValueError(f"{role_label} MTZ header has no END record.")

    end_card_end = end_card_offset + 80
    tail_bytes = blob[end_card_end:]
    if tail_bytes == b"":
        trailer_variant = "end_only"
        trailer_byte_length = 0
    elif tail_bytes == mtzendofheaders_card_bytes:
        trailer_variant = "end_plus_mtzendofheaders_card"
        trailer_byte_length = 80
    else:
        raise ValueError(
            f"{role_label} MTZ has unsupported trailing bytes after END record at offset "
            f"{end_card_end} (trailing_byte_length={len(tail_bytes)}, "
            f"total_byte_length={len(blob)}); supported trailer variants are "
            f"{RSLEEP_SUPPORTED_TRAILER_VARIANTS} (either zero bytes after the 80-byte "
            f"'END' card or a single 80-byte space-padded 'MTZENDOFHEADERS' card with no "
            f"appended payload)."
        )

    return {
        "header_offset": header_offset,
        "header_card_count_before_end": header_card_count_before_end,
        "end_card_offset": end_card_offset,
        "end_card_end": end_card_end,
        "trailer_variant": trailer_variant,
        "trailer_byte_length": trailer_byte_length,
        "expected_total_byte_length": end_card_end + trailer_byte_length,
        "actual_total_byte_length": len(blob),
    }


def _gemmi_read_mtz_from_bytes(blob: bytes, *, role_label: str) -> gemmi.Mtz:
    """Read an MTZ byte buffer using locked ``gemmi.read_mtz_file`` via a transient file."""
    sha256_bytes(blob, field_name=f"{role_label}_mtz_bytes")
    try:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir) / f"{role_label}.mtz"
            tmp_path.write_bytes(blob)
            return gemmi.read_mtz_file(str(tmp_path))
    except (RuntimeError, ValueError, OSError) as exc:
        raise ValueError(
            f"Failed to read {role_label} MTZ bytes with gemmi.read_mtz_file: {exc}"
        ) from exc


def _gemmi_formatted_reso_card_and_decimals(
    min_1_d2: float,
    max_1_d2: float,
) -> tuple[str, list[str]]:
    """Format ``RESO`` limits from raw ``1/d^2`` extrema under locked ``gemmi 0.7.5`` 12-decimal convention."""
    if (
        not isinstance(min_1_d2, (int, float))
        or isinstance(min_1_d2, bool)
        or not isinstance(max_1_d2, (int, float))
        or isinstance(max_1_d2, bool)
    ):
        raise ValueError(
            f"RESO 1/d^2 extrema must be numeric floats, got ({min_1_d2!r}, {max_1_d2!r})."
        )
    min_f = float(min_1_d2)
    max_f = float(max_1_d2)
    if (
        not math.isfinite(min_f)
        or not math.isfinite(max_f)
        or min_f <= 0.0
        or max_f <= 0.0
        or min_f > max_f
    ):
        raise ValueError(
            f"Invalid surviving raw HKL 1/d^2 extrema: min_1_d2={min_1_d2!r}, "
            f"max_1_d2={max_1_d2!r}."
        )
    reso_card = f"RESO {min_f:.12f} {max_f:.12f}"
    parts = reso_card.split()
    if len(parts) != 3:
        raise ValueError(
            f"Unexpected RESO card shape {reso_card!r} from ({min_1_d2!r}, {max_1_d2!r})."
        )
    try:
        d0 = Decimal(parts[1])
        d1 = Decimal(parts[2])
    except InvalidOperation as exc:
        raise ValueError(
            f"Non-decimal RESO bounds in {reso_card!r} from ({min_1_d2!r}, {max_1_d2!r})."
        ) from exc
    if not (d0.is_finite() and d1.is_finite() and 0 < d0 <= d1):
        raise ValueError(
            f"Formatted RESO card {reso_card!r} from ({min_1_d2!r}, {max_1_d2!r}) "
            f"cannot represent positive ordered bounds."
        )
    return reso_card, [_exact_decimal_str(d0), _exact_decimal_str(d1)]


def _parse_dataset_id_token(
    token: str,
    *,
    record_type: str,
    role_label: str,
) -> int:
    """Parse a non-negative integer dataset ID token without treating it as a list index."""
    if not isinstance(token, str) or not token.isascii() or not token.isdecimal():
        raise ValueError(
            f"{role_label} MTZ {record_type} record has invalid dataset_id token {token!r}."
        )
    return int(token)


def _rows_substantiate_sort_key_labels(
    rows_in_source_order: Sequence[Mapping[str, Any]],
    key_labels: Sequence[str],
) -> bool:
    """Return True iff all values in ``key_labels`` are finite and rows are in non-decreasing lexicographical order."""
    if not key_labels:
        return True
    prev_tuple: tuple[float, ...] | None = None
    for row in rows_in_source_order:
        curr_vals: list[float] = []
        for lbl in key_labels:
            u32_word = int(row["u32_by_label"][lbl])
            if (u32_word & 0x7F800000) == 0x7F800000:
                return False
            val = float(struct.unpack("<f", row["word_bytes_by_label"][lbl])[0])
            if not math.isfinite(val):
                return False
            curr_vals.append(val)
        curr_tuple = tuple(curr_vals)
        if prev_tuple is not None and curr_tuple < prev_tuple:
            return False
        prev_tuple = curr_tuple
    return True


_SORT_INT_TOKEN_RE = re.compile(r"-?[0-9]+\Z")


def _validate_and_parse_mtz_sort_record(
    sort_entries: Sequence[tuple[str, Sequence[str]]],
    *,
    columns: Sequence[Mapping[str, Any]],
    rows_in_source_order: Sequence[Mapping[str, Any]],
    role_label: str,
) -> dict[str, Any]:
    """Validate optional MTZ ``SORT`` header record shape, range, uniqueness, and key semantics."""
    ncols = len(columns)
    if len(sort_entries) > 1:
        raise ValueError(
            f"{role_label} MTZ has {len(sort_entries)} SORT records (at most one SORT record is allowed)."
        )
    if not sort_entries:
        return {
            "sort_present": False,
            "sort_card": None,
            "canonical_sort_card": None,
            "sort_order_indices": [0, 0, 0, 0, 0],
            "active_sort_key_indices": [],
            "active_sort_key_labels": [],
            "substantiated_by_source_row_order": True,
        }

    raw_card, _ = sort_entries[0]
    raw_tokens = raw_card.split()
    if not raw_tokens or raw_tokens[0] != "SORT":
        raise ValueError(
            f"{role_label} MTZ SORT record must begin with literal 'SORT' keyword, "
            f"got {raw_card!r}."
        )
    tokens = raw_tokens[1:]
    if len(tokens) != 5:
        raise ValueError(
            f"{role_label} MTZ SORT record must have 5 integer tokens, got {raw_card!r}."
        )
    indices: list[int] = []
    for slot_idx, tok in enumerate(tokens, start=1):
        if (
            not isinstance(tok, str)
            or not tok.isascii()
            or _SORT_INT_TOKEN_RE.fullmatch(tok) is None
        ):
            raise ValueError(
                f"{role_label} MTZ SORT record must contain 5 base-10 integer tokens, "
                f"got {tok!r} in {raw_card!r}."
            )
        col_1based = int(tok, 10)
        if tok.startswith("-") and col_1based == 0:
            raise ValueError(
                f"{role_label} MTZ SORT record must contain 5 base-10 integer tokens, "
                f"got {tok!r} in {raw_card!r}."
            )
        if col_1based < 0 or col_1based > ncols:
            raise ValueError(
                f"{role_label} MTZ SORT slot {slot_idx} column index {col_1based} is out of valid range "
                f"0..{ncols} in {raw_card!r}."
            )
        indices.append(col_1based)

    seen_zero = False
    nonzero_indices: list[int] = []
    for slot_idx, col_1based in enumerate(indices, start=1):
        if col_1based == 0:
            seen_zero = True
        else:
            if seen_zero:
                raise ValueError(
                    f"{role_label} MTZ SORT record has nonzero column index {col_1based} at slot "
                    f"{slot_idx} after a zero slot in {raw_card!r}; nonzero sort key indices must form a "
                    f"contiguous leading prefix."
                )
            if col_1based in nonzero_indices:
                raise ValueError(
                    f"{role_label} MTZ SORT record has duplicate nonzero column index {col_1based} "
                    f"in {raw_card!r}."
                )
            nonzero_indices.append(col_1based)

    key_labels = [str(columns[idx - 1]["label"]) for idx in nonzero_indices]
    substantiated = _rows_substantiate_sort_key_labels(
        rows_in_source_order,
        key_labels,
    )
    canonical_card = f"SORT {' '.join(str(x) for x in indices)}"
    return {
        "sort_present": True,
        "sort_card": raw_card,
        "canonical_sort_card": canonical_card,
        "sort_order_indices": indices,
        "active_sort_key_indices": nonzero_indices,
        "active_sort_key_labels": key_labels,
        "substantiated_by_source_row_order": substantiated,
    }


def _derive_projected_mtz_sort_metadata(
    parent_meta: Mapping[str, Any],
    *,
    whitelisted_column_labels: Sequence[str],
    surviving_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Derive expected projected ``SORT`` metadata for a 6-column hygienic MTZ.

    Convention (``RSLEEP_SORT_PROJECTION_CONVENTION``):
    - If the parent MTZ has no ``SORT`` record, the projected MTZ omits ``SORT``
      (``sort_projection_action = "absent_in_parent"``).
    - If the parent MTZ has ``SORT 0 0 0 0 0``, the projected MTZ retains ``SORT 0 0 0 0 0``
      (``sort_projection_action = "preserved_zero_sort"``).
    - If the parent MTZ declares nonzero sort keys ``k_1, ..., k_m`` referencing parent
      columns ``L_1, ..., L_m``:
      1. If any ``L_i`` is not in ``whitelisted_column_labels`` (i.e. was stripped by the
         six-column whitelist), clear the unsupported ordering assertion to
         ``SORT 0 0 0 0 0`` (``sort_projection_action = "cleared_stripped_sort_keys"``).
      2. Otherwise, all ``L_1, ..., L_m`` survive in ``whitelisted_column_labels``. If
         ``surviving_rows`` (in preserved source row order) substantiate finite
         non-decreasing lexicographical order on ``(L_1, ..., L_m)``, remap each ``L_i``
         by column identity to its 1-based output column index
         ``k'_i = whitelisted_column_labels.index(L_i) + 1`` and emit
         ``SORT k'_1 ... k'_m 0 ... 0``
         (``sort_projection_action = "remapped_retained_sort_keys"``).
      3. Otherwise, the parent's nonzero ``SORT`` declaration is not substantiated by the
         surviving rows in source order; clear the unsubstantiated ordering assertion to
         ``SORT 0 0 0 0 0`` without sorting or altering raw rows
         (``sort_projection_action = "cleared_unsubstantiated_source_order"``).
    """
    parent_sort = parent_meta["sort_metadata"]
    if not parent_sort["sort_present"]:
        return {
            "expected_sort_present": False,
            "expected_sort_card": None,
            "expected_sort_order_indices": [0, 0, 0, 0, 0],
            "expected_active_sort_key_labels": [],
            "sort_projection_action": "absent_in_parent",
        }

    parent_key_labels: list[str] = list(parent_sort["active_sort_key_labels"])
    if not parent_key_labels:
        return {
            "expected_sort_present": True,
            "expected_sort_card": "SORT 0 0 0 0 0",
            "expected_sort_order_indices": [0, 0, 0, 0, 0],
            "expected_active_sort_key_labels": [],
            "sort_projection_action": "preserved_zero_sort",
        }

    whitelist_list = [str(lbl) for lbl in whitelisted_column_labels]
    whitelist_set = set(whitelist_list)
    if any(lbl not in whitelist_set for lbl in parent_key_labels):
        return {
            "expected_sort_present": True,
            "expected_sort_card": "SORT 0 0 0 0 0",
            "expected_sort_order_indices": [0, 0, 0, 0, 0],
            "expected_active_sort_key_labels": [],
            "sort_projection_action": "cleared_stripped_sort_keys",
        }

    if not _rows_substantiate_sort_key_labels(surviving_rows, parent_key_labels):
        return {
            "expected_sort_present": True,
            "expected_sort_card": "SORT 0 0 0 0 0",
            "expected_sort_order_indices": [0, 0, 0, 0, 0],
            "expected_active_sort_key_labels": [],
            "sort_projection_action": "cleared_unsubstantiated_source_order",
        }

    remapped_nonzero = [whitelist_list.index(lbl) + 1 for lbl in parent_key_labels]
    padded_indices = remapped_nonzero + [0] * (5 - len(remapped_nonzero))
    expected_card = f"SORT {' '.join(str(x) for x in padded_indices)}"
    return {
        "expected_sort_present": True,
        "expected_sort_card": expected_card,
        "expected_sort_order_indices": padded_indices,
        "expected_active_sort_key_labels": list(parent_key_labels),
        "sort_projection_action": "remapped_retained_sort_keys",
    }


def _extract_and_validate_mtz_transform_metadata(
    blob: bytes,
    *,
    role_label: str,
) -> dict[str, Any]:
    """Validate and extract complete MTZ header metadata and raw binary32 integer words.

    Enforces:
    - ``_validate_mtz_serialized_extent_and_trailer``, ``_mtz_headers``, and
      ``t03_reflection_retention._require_supported_mtz`` (including ``VALM NAN``,
      ``NCOL ncols nrows 0``, complete 6-token ``COLUMN`` cards with finite decimal
      ``min``/``max`` syntax, and rejection of unmerged ``BATCH`` / ``M/ISYM`` markers;
      note that header ``COLUMN`` ``min``/``max`` tokens are validated for finite decimal
      syntax and column identity rather than separately re-verified against reflection data
      word extrema, whereas surviving reflection ``<I`` words, column identity/order,
      dataset metadata, ``RESO``, ``SORT``, and serialized extent/trailer boundaries are
      validated).
    - ``mtz_crystallographic_context`` and ``_validate_and_resolve_mtz_symmetry``.
    - Explicit completeness, uniqueness, and finiteness of ``PROJECT``, ``CRYSTAL``,
      ``DATASET``, ``DCELL``, and ``DWAVEL`` across all declared dataset IDs (supporting
      sparse dataset IDs such as ``0, 7, 23`` without treating dataset IDs as list indices).
    - Structural validation of optional ``SORT`` header record (at most one ``SORT`` card,
      5 non-negative integer tokens within ``0..ncols``, contiguous nonzero prefix without
      duplicates, and column-label / source-order substantiation metadata).
    - Extraction of raw 4-byte and ``<I`` uint32 words per row and column in source row order
      without float unpack/repack quieting signaling NaNs.
    """
    blob_sha256 = sha256_bytes(blob, field_name=f"{role_label}_mtz_bytes")
    serialized_extent = _validate_mtz_serialized_extent_and_trailer(
        blob,
        role_label=role_label,
    )
    header_offset, headers = _mtz_headers(blob)
    _require_supported_mtz(blob)
    cryst_ctx = mtz_crystallographic_context(blob)
    unit_cell, sg_obj, group_ops, ops, reciprocal_asu, symmetry_summary = (
        _validate_and_resolve_mtz_symmetry(cryst_ctx)
    )

    parsed_records: dict[str, list[tuple[str, list[str]]]] = {}
    for line in headers:
        raw_parts = line.split()
        if raw_parts and raw_parts[0] == "SORT":
            parsed_records.setdefault("SORT", []).append((line, raw_parts[1:]))
            continue
        try:
            tokens = shlex.split(line)
        except ValueError as exc:
            raise ValueError(
                f"{role_label} MTZ has malformed header record {line!r}: {exc}"
            ) from exc
        if tokens:
            if tokens[0] == "SORT":
                parsed_records.setdefault("SORT", []).append((line, raw_parts[1:]))
            else:
                parsed_records.setdefault(tokens[0], []).append((line, tokens[1:]))

    ncol_entries = parsed_records.get("NCOL", [])
    if len(ncol_entries) != 1 or len(ncol_entries[0][1]) != 3:
        raise ValueError(f"{role_label} MTZ requires exactly one 3-field NCOL record.")
    ncols, nrows, nbatches = (int(tok) for tok in ncol_entries[0][1])
    if ncols < 6 or nrows <= 0 or nbatches != 0:
        raise ValueError(
            f"{role_label} MTZ NCOL requires ncols >= 6, nrows > 0, nbatches == 0, "
            f"got ({ncols}, {nrows}, {nbatches})."
        )
    if header_offset != 80 + 4 * ncols * nrows:
        raise ValueError(
            f"{role_label} MTZ header_offset ({header_offset}) does not match "
            f"80 + 4 * ncols * nrows ({80 + 4 * ncols * nrows})."
        )

    ndif_entries = parsed_records.get("NDIF", [])
    if len(ndif_entries) != 1 or len(ndif_entries[0][1]) != 1:
        raise ValueError(f"{role_label} MTZ requires exactly one NDIF record.")
    ndif_tok = ndif_entries[0][1][0]
    if not ndif_tok.isascii() or not ndif_tok.isdecimal() or int(ndif_tok) <= 0:
        raise ValueError(
            f"{role_label} MTZ NDIF must be a positive integer, got {ndif_tok!r}."
        )
    ndif_count = int(ndif_tok)

    datasets_in_order: list[int] = []
    datasets_by_id: dict[int, dict[str, Any]] = {}
    for raw_card, row in parsed_records.get("DATASET", []):
        if len(row) < 2:
            raise ValueError(
                f"{role_label} MTZ DATASET record lacks dataset_id or name: {raw_card!r}."
            )
        ds_id = _parse_dataset_id_token(
            row[0], record_type="DATASET", role_label=role_label
        )
        if ds_id in datasets_by_id:
            raise ValueError(
                f"{role_label} MTZ has duplicate DATASET record for dataset_id {ds_id}."
            )
        ds_name = " ".join(row[1:]).strip()
        if not ds_name:
            raise ValueError(
                f"{role_label} MTZ DATASET record for dataset_id {ds_id} has empty name."
            )
        datasets_in_order.append(ds_id)
        datasets_by_id[ds_id] = {
            "dataset_id": ds_id,
            "dataset_name": ds_name,
            "dataset_card": raw_card,
        }

    if len(datasets_by_id) != ndif_count:
        raise ValueError(
            f"{role_label} MTZ DATASET count ({len(datasets_by_id)}) disagrees with "
            f"NDIF ({ndif_count})."
        )

    projects_by_id: dict[int, tuple[str, str]] = {}
    for raw_card, row in parsed_records.get("PROJECT", []):
        if len(row) < 2:
            raise ValueError(
                f"{role_label} MTZ PROJECT record lacks dataset_id or project_name: {raw_card!r}."
            )
        ds_id = _parse_dataset_id_token(
            row[0], record_type="PROJECT", role_label=role_label
        )
        if ds_id not in datasets_by_id:
            raise ValueError(
                f"{role_label} MTZ PROJECT record references undeclared dataset_id {ds_id}."
            )
        if ds_id in projects_by_id:
            raise ValueError(
                f"{role_label} MTZ has duplicate PROJECT record for dataset_id {ds_id}."
            )
        proj_name = " ".join(row[1:]).strip()
        if not proj_name:
            raise ValueError(
                f"{role_label} MTZ PROJECT record for dataset_id {ds_id} has empty project_name."
            )
        projects_by_id[ds_id] = (proj_name, raw_card)

    crystals_by_id: dict[int, tuple[str, str]] = {}
    for raw_card, row in parsed_records.get("CRYSTAL", []):
        if len(row) < 2:
            raise ValueError(
                f"{role_label} MTZ CRYSTAL record lacks dataset_id or crystal_name: {raw_card!r}."
            )
        ds_id = _parse_dataset_id_token(
            row[0], record_type="CRYSTAL", role_label=role_label
        )
        if ds_id not in datasets_by_id:
            raise ValueError(
                f"{role_label} MTZ CRYSTAL record references undeclared dataset_id {ds_id}."
            )
        if ds_id in crystals_by_id:
            raise ValueError(
                f"{role_label} MTZ has duplicate CRYSTAL record for dataset_id {ds_id}."
            )
        xtal_name = " ".join(row[1:]).strip()
        if not xtal_name:
            raise ValueError(
                f"{role_label} MTZ CRYSTAL record for dataset_id {ds_id} has empty crystal_name."
            )
        crystals_by_id[ds_id] = (xtal_name, raw_card)

    dcells_by_id: dict[int, tuple[list[str], str]] = {}
    global_cell_decimals = list(symmetry_summary["cell_a_b_c_alpha_beta_gamma_decimals"])
    for raw_card, row in parsed_records.get("DCELL", []):
        if len(row) != 7:
            raise ValueError(
                f"{role_label} MTZ DCELL record requires dataset_id and 6 cell values: {raw_card!r}."
            )
        ds_id = _parse_dataset_id_token(
            row[0], record_type="DCELL", role_label=role_label
        )
        if ds_id not in datasets_by_id:
            raise ValueError(
                f"{role_label} MTZ DCELL record references undeclared dataset_id {ds_id}."
            )
        if ds_id in dcells_by_id:
            raise ValueError(
                f"{role_label} MTZ has duplicate DCELL record for dataset_id {ds_id}."
            )
        dcell_decs: list[str] = []
        for c_tok in row[1:]:
            try:
                c_dec = Decimal(c_tok)
            except InvalidOperation as exc:
                raise ValueError(
                    f"{role_label} MTZ DCELL for dataset_id {ds_id} has non-decimal token {c_tok!r}."
                ) from exc
            if not c_dec.is_finite():
                raise ValueError(
                    f"{role_label} MTZ DCELL for dataset_id {ds_id} has non-finite token {c_tok!r}."
                )
            dcell_decs.append(_exact_decimal_str(c_dec))
        if dcell_decs != global_cell_decimals:
            raise ValueError(
                f"{role_label} MTZ DCELL for dataset_id {ds_id} ({dcell_decs}) "
                f"differs from global CELL ({global_cell_decimals})."
            )
        dcells_by_id[ds_id] = (dcell_decs, raw_card)

    dwavels_by_id: dict[int, tuple[str, str, str]] = {}
    for raw_card, row in parsed_records.get("DWAVEL", []):
        if len(row) != 2:
            raise ValueError(
                f"{role_label} MTZ DWAVEL record requires dataset_id and 1 wavelength token: "
                f"{raw_card!r}."
            )
        ds_id = _parse_dataset_id_token(
            row[0], record_type="DWAVEL", role_label=role_label
        )
        if ds_id not in datasets_by_id:
            raise ValueError(
                f"{role_label} MTZ DWAVEL record references undeclared dataset_id {ds_id}."
            )
        if ds_id in dwavels_by_id:
            raise ValueError(
                f"{role_label} MTZ has duplicate DWAVEL record for dataset_id {ds_id}."
            )
        raw_wavel = row[1]
        try:
            wavel_dec = Decimal(raw_wavel)
        except InvalidOperation as exc:
            raise ValueError(
                f"{role_label} MTZ DWAVEL for dataset_id {ds_id} has invalid numeric "
                f"wavelength {raw_wavel!r}."
            ) from exc
        if not wavel_dec.is_finite() or wavel_dec < 0:
            raise ValueError(
                f"{role_label} MTZ DWAVEL for dataset_id {ds_id} must be a finite "
                f"non-negative decimal wavelength, got {raw_wavel!r}."
            )
        dwavels_by_id[ds_id] = (
            raw_wavel,
            _exact_decimal_str(wavel_dec),
            raw_card,
        )

    declared_ds_set = set(datasets_by_id.keys())
    if set(projects_by_id.keys()) != declared_ds_set:
        missing_proj = sorted(declared_ds_set - set(projects_by_id.keys()))
        raise ValueError(
            f"{role_label} MTZ is missing PROJECT record(s) for dataset_id(s): {missing_proj}."
        )
    if set(crystals_by_id.keys()) != declared_ds_set:
        missing_xtal = sorted(declared_ds_set - set(crystals_by_id.keys()))
        raise ValueError(
            f"{role_label} MTZ is missing CRYSTAL record(s) for dataset_id(s): {missing_xtal}."
        )
    if set(dcells_by_id.keys()) != declared_ds_set:
        missing_dcell = sorted(declared_ds_set - set(dcells_by_id.keys()))
        raise ValueError(
            f"{role_label} MTZ is missing DCELL record(s) for dataset_id(s): {missing_dcell}."
        )
    if set(dwavels_by_id.keys()) != declared_ds_set:
        missing_dwavel = sorted(declared_ds_set - set(dwavels_by_id.keys()))
        raise ValueError(
            f"{role_label} MTZ is missing DWAVEL record(s) for dataset_id(s): {missing_dwavel}."
        )

    for ds_id in datasets_in_order:
        proj_name, proj_card = projects_by_id[ds_id]
        xtal_name, xtal_card = crystals_by_id[ds_id]
        dcell_decs, dcell_card = dcells_by_id[ds_id]
        raw_wavel, exact_wavel, dwavel_card = dwavels_by_id[ds_id]
        datasets_by_id[ds_id].update(
            {
                "project_name": proj_name,
                "project_card": proj_card,
                "crystal_name": xtal_name,
                "crystal_card": xtal_card,
                "dcell_decimals": dcell_decs,
                "dcell_card": dcell_card,
                "dwavel_raw_token": raw_wavel,
                "dwavel_exact_decimal": exact_wavel,
                "dwavel_card": dwavel_card,
            }
        )

    columns: list[dict[str, Any]] = []
    column_by_label: dict[str, dict[str, Any]] = {}
    for col_idx, (raw_card, row) in enumerate(parsed_records.get("COLUMN", [])):
        if len(row) != 5:
            raise ValueError(
                f"{role_label} MTZ COLUMN record must have 5 fields after COLUMN: {raw_card!r}."
            )
        label, ctype, cmin_str, cmax_str, ds_id_str = row
        if label in column_by_label:
            raise ValueError(
                f"{role_label} MTZ has duplicate COLUMN label {label!r}."
            )
        for bound_name, bound_tok in (("min", cmin_str), ("max", cmax_str)):
            try:
                bound_dec = Decimal(bound_tok)
            except InvalidOperation as exc:
                raise ValueError(
                    f"{role_label} MTZ COLUMN {label!r} has invalid {bound_name} token "
                    f"{bound_tok!r}."
                ) from exc
            if not bound_dec.is_finite():
                raise ValueError(
                    f"{role_label} MTZ COLUMN {label!r} has non-finite {bound_name} token "
                    f"{bound_tok!r}."
                )
        col_ds_id = _parse_dataset_id_token(
            ds_id_str, record_type=f"COLUMN[{label}]", role_label=role_label
        )
        if col_ds_id not in datasets_by_id:
            raise ValueError(
                f"{role_label} MTZ COLUMN {label!r} references undeclared dataset_id {col_ds_id}."
            )
        col_entry = {
            "column_index": col_idx,
            "label": label,
            "type": ctype,
            "min_str": cmin_str,
            "max_str": cmax_str,
            "dataset_id": col_ds_id,
            "raw_card": raw_card,
        }
        columns.append(col_entry)
        column_by_label[label] = col_entry

    if len(columns) != ncols:
        raise ValueError(
            f"{role_label} MTZ COLUMN count ({len(columns)}) != NCOL ({ncols})."
        )
    if [c["label"] for c in columns[:3]] != ["H", "K", "L"] or [
        c["type"] for c in columns[:3]
    ] != ["H", "H", "H"]:
        raise ValueError(
            f"{role_label} MTZ first three columns must be H, K, L of type 'H'."
        )

    rows_in_source_order: list[dict[str, Any]] = []
    hkls_in_source_order: list[tuple[int, int, int]] = []
    row_by_hkl: dict[tuple[int, int, int], dict[str, Any]] = {}
    raw_inv_d2_values: list[float] = []

    row_u32_fmt = f"<{ncols}I"
    for row_idx in range(nrows):
        start = 80 + row_idx * ncols * 4
        row_bytes = blob[start : start + ncols * 4]
        hkl_floats = struct.unpack("<fff", row_bytes[:12])
        if any(not math.isfinite(v) or v != int(v) for v in hkl_floats):
            raise ValueError(
                f"{role_label} MTZ row {row_idx} has non-integral reflection index {hkl_floats!r}."
            )
        hkl = (int(hkl_floats[0]), int(hkl_floats[1]), int(hkl_floats[2]))
        if hkl == (0, 0, 0):
            raise ValueError(
                f"{role_label} MTZ row {row_idx} is forbidden origin reflection (0, 0, 0)."
            )
        if hkl in row_by_hkl:
            raise ValueError(
                f"{role_label} MTZ contains duplicate reflection key {hkl}."
            )
        u32_words = struct.unpack(row_u32_fmt, row_bytes)
        word_bytes_tuple = tuple(
            row_bytes[4 * c_idx : 4 * c_idx + 4] for c_idx in range(ncols)
        )
        u32_by_label = {
            col["label"]: int(u32_words[col["column_index"]]) for col in columns
        }
        word_bytes_by_label = {
            col["label"]: word_bytes_tuple[col["column_index"]] for col in columns
        }
        try:
            inv_d2, _d_spacing = _retained_resolution_metrics(unit_cell, hkl)
        except ValueError as exc:
            raise ValueError(
                f"{role_label} MTZ reflection {hkl} produced non-positive or non-finite "
                f"1/d^2: {exc}"
            ) from exc
        if not math.isfinite(inv_d2) or inv_d2 <= 0.0:
            raise ValueError(
                f"{role_label} MTZ reflection {hkl} produced non-positive or non-finite "
                f"1/d^2={inv_d2!r}."
            )
        raw_inv_d2_values.append(inv_d2)
        row_entry = {
            "row_index": row_idx,
            "hkl": hkl,
            "inv_d2": inv_d2,
            "u32_words": u32_words,
            "u32_by_label": u32_by_label,
            "word_bytes_by_label": word_bytes_by_label,
        }
        rows_in_source_order.append(row_entry)
        hkls_in_source_order.append(hkl)
        row_by_hkl[hkl] = row_entry

    sort_metadata = _validate_and_parse_mtz_sort_record(
        parsed_records.get("SORT", []),
        columns=columns,
        rows_in_source_order=rows_in_source_order,
        role_label=role_label,
    )
    vers_card = next((line for line in headers if line.startswith("VERS ")), "VERS MTZ:V1.1")
    title_cards = [line for line in headers if line.startswith("TITLE ")]
    sort_card = sort_metadata["sort_card"]
    cell_card = parsed_records["CELL"][0][0]
    syminf_card = parsed_records["SYMINF"][0][0]
    symm_cards = [card for card, _ in parsed_records["SYMM"]]
    reso_card = parsed_records["RESO"][0][0]
    ndif_card = parsed_records["NDIF"][0][0]

    return {
        "sha256": blob_sha256,
        "byte_length": len(blob),
        "header_offset": header_offset,
        "serialized_extent": serialized_extent,
        "headers": headers,
        "ncols": ncols,
        "nrows": nrows,
        "nbatches": nbatches,
        "ndif": ndif_count,
        "valm": "NAN",
        "cryst_ctx": cryst_ctx,
        "unit_cell": unit_cell,
        "spacegroup": sg_obj,
        "symmetry_summary": symmetry_summary,
        "sort_metadata": sort_metadata,
        "columns": columns,
        "column_by_label": column_by_label,
        "datasets_in_order": datasets_in_order,
        "datasets_by_id": datasets_by_id,
        "rows_in_source_order": rows_in_source_order,
        "hkls_in_source_order": hkls_in_source_order,
        "row_by_hkl": row_by_hkl,
        "raw_inv_d2_min": min(raw_inv_d2_values),
        "raw_inv_d2_max": max(raw_inv_d2_values),
        "cards": {
            "vers_card": vers_card,
            "title_cards": title_cards,
            "sort_card": sort_card,
            "cell_card": cell_card,
            "syminf_card": syminf_card,
            "symm_cards": symm_cards,
            "reso_card": reso_card,
            "ndif_card": ndif_card,
        },
    }


def _verify_gemmi_readback_against_metadata(
    blob: bytes,
    meta: Mapping[str, Any],
    *,
    role_label: str,
) -> dict[str, Any]:
    """Read back an MTZ blob with ``gemmi.read_mtz_file`` and verify structure and integer words."""
    mtz = _gemmi_read_mtz_from_bytes(blob, role_label=role_label)
    if int(mtz.nreflections) != int(meta["nrows"]):
        raise ValueError(
            f"Gemmi readback nreflections ({mtz.nreflections}) != header nrows ({meta['nrows']}) "
            f"for {role_label}."
        )
    if len(mtz.columns) != int(meta["ncols"]):
        raise ValueError(
            f"Gemmi readback column count ({len(mtz.columns)}) != header ncols "
            f"({meta['ncols']}) for {role_label}."
        )

    gemmi_col_tuples = [
        (str(c.label), str(c.type), int(c.dataset_id)) for c in mtz.columns
    ]
    expected_col_tuples = [
        (str(c["label"]), str(c["type"]), int(c["dataset_id"]))
        for c in meta["columns"]
    ]
    if gemmi_col_tuples != expected_col_tuples:
        raise ValueError(
            f"Gemmi readback columns {gemmi_col_tuples} != header columns "
            f"{expected_col_tuples} for {role_label}."
        )

    gemmi_ds_by_id: dict[int, gemmi.Mtz.Dataset] = {}
    for ds in mtz.datasets:
        ds_id = int(ds.id)
        if ds_id in gemmi_ds_by_id:
            raise ValueError(
                f"Gemmi readback found duplicate dataset_id {ds_id} in {role_label}."
            )
        gemmi_ds_by_id[ds_id] = ds

    expected_ds_by_id: Mapping[int, Mapping[str, Any]] = meta["datasets_by_id"]
    if set(gemmi_ds_by_id.keys()) != set(expected_ds_by_id.keys()):
        raise ValueError(
            f"Gemmi readback dataset IDs {sorted(gemmi_ds_by_id.keys())} != "
            f"header dataset IDs {sorted(expected_ds_by_id.keys())} for {role_label}."
        )
    for ds_id, expected_ds in expected_ds_by_id.items():
        g_ds = gemmi_ds_by_id[ds_id]
        if (
            str(g_ds.project_name) != expected_ds["project_name"]
            or str(g_ds.crystal_name) != expected_ds["crystal_name"]
            or str(g_ds.dataset_name) != expected_ds["dataset_name"]
        ):
            raise ValueError(
                f"Gemmi readback dataset metadata mismatch for dataset_id {ds_id} "
                f"in {role_label}."
            )
        expected_wavel_float = float(Decimal(str(expected_ds["dwavel_exact_decimal"])))
        if not math.isclose(
            float(g_ds.wavelength),
            expected_wavel_float,
            rel_tol=1e-5,
            abs_tol=1e-6,
        ):
            raise ValueError(
                f"Gemmi readback wavelength {g_ds.wavelength!r} disagrees with "
                f"DWAVEL {expected_ds['dwavel_exact_decimal']!r} for dataset_id {ds_id} "
                f"in {role_label}."
            )
        g_dcell_params = tuple(float(x) for x in g_ds.cell.parameters)
        expected_dcell_floats = tuple(
            float(Decimal(str(x))) for x in expected_ds["dcell_decimals"]
        )
        if any(
            abs(a - b) > 1e-3
            for a, b in zip(g_dcell_params, expected_dcell_floats)
        ):
            raise ValueError(
                f"Gemmi readback DCELL {g_dcell_params} disagrees with header DCELL "
                f"{expected_dcell_floats} for dataset_id {ds_id} in {role_label}."
            )

    gemmi_sort_order = [int(x) for x in mtz.sort_order]
    expected_sort_order = list(meta["sort_metadata"]["sort_order_indices"])
    if gemmi_sort_order != expected_sort_order:
        raise ValueError(
            f"Gemmi readback sort_order {gemmi_sort_order} != header SORT indices "
            f"{expected_sort_order} for {role_label}."
        )

    u32_arr = np.array(mtz, copy=False).view(np.uint32)
    if u32_arr.shape != (int(meta["nrows"]), int(meta["ncols"])):
        raise ValueError(
            f"Gemmi readback buffer shape {u32_arr.shape} != "
            f"({meta['nrows']}, {meta['ncols']}) for {role_label}."
        )
    for row_idx, row_entry in enumerate(meta["rows_in_source_order"]):
        actual_row_u32 = tuple(int(x) for x in u32_arr[row_idx])
        if actual_row_u32 != row_entry["u32_words"]:
            raise ValueError(
                f"Gemmi readback binary32 integer words differed at row {row_idx} "
                f"(HKL {row_entry['hkl']}) in {role_label}."
            )

    return {
        "gemmi_readback_verified": True,
        "nrows": int(mtz.nreflections),
        "ncols": len(mtz.columns),
        "column_labels": [str(c.label) for c in mtz.columns],
        "dataset_ids": [int(ds.id) for ds in mtz.datasets],
        "sort_order_indices": gemmi_sort_order,
    }


def _classify_stripped_column(col: Mapping[str, Any]) -> str:
    """Classify a stripped non-whitelisted MTZ column for explicit hygiene disclosure."""
    ctype = str(col["type"]).upper()
    label_upper = str(col["label"]).upper()
    if ctype == "A" or label_upper in {"HLA", "HLB", "HLC", "HLD"}:
        return "hendrickson_lattman_phase"
    if ctype in {"F", "G", "D", "Q", "J", "K", "M", "L", "I"}:
        return "unselected_observation_or_flag_array"
    return "ancillary_non_whitelisted_column"


def _build_column_hygiene_summary(
    parent_meta: Mapping[str, Any],
    *,
    f_label: str,
    sigf_label: str,
    flag_label: str,
) -> dict[str, Any]:
    """Derive the six-column whitelist, stripped column inventory, and ``parent_already_hygienic``."""
    whitelist_set = {"H", "K", "L", f_label, sigf_label, flag_label}
    if len(whitelist_set) != 6:
        raise ValueError(
            f"Six-column whitelist must contain 6 distinct labels, got {whitelist_set!r}."
        )
    for req_label in ("H", "K", "L", f_label, sigf_label, flag_label):
        if req_label not in parent_meta["column_by_label"]:
            raise ValueError(
                f"Parent MTZ is missing required whitelisted column {req_label!r}."
            )

    surviving_columns = [
        copy.deepcopy(col)
        for col in parent_meta["columns"]
        if col["label"] in whitelist_set
    ]
    stripped_columns_raw = [
        copy.deepcopy(col)
        for col in parent_meta["columns"]
        if col["label"] not in whitelist_set
    ]
    if len(surviving_columns) != 6 or [c["label"] for c in surviving_columns[:3]] != [
        "H",
        "K",
        "L",
    ]:
        raise ValueError(
            "Internal six-column whitelist did not resolve to H, K, L plus 3 selected columns."
        )

    stripped_columns: list[dict[str, Any]] = []
    stripped_hl_labels: list[str] = []
    stripped_unselected_obs_labels: list[str] = []
    stripped_ancillary_labels: list[str] = []

    for col in stripped_columns_raw:
        category = _classify_stripped_column(col)
        lbl = str(col["label"])
        if category == "hendrickson_lattman_phase":
            stripped_hl_labels.append(lbl)
        elif category == "unselected_observation_or_flag_array":
            stripped_unselected_obs_labels.append(lbl)
        else:
            stripped_ancillary_labels.append(lbl)
        stripped_columns.append(
            {
                "label": lbl,
                "type": str(col["type"]),
                "dataset_id": int(col["dataset_id"]),
                "parent_column_index": int(col["column_index"]),
                "removal_category": category,
            }
        )

    parent_already_hygienic = len(stripped_columns) == 0
    return {
        "column_hygiene_policy": RSLEEP_COLUMN_HYGIENE_POLICY,
        "parent_already_hygienic": parent_already_hygienic,
        "dedicated_hygiene_control_required": not parent_already_hygienic,
        "whitelisted_column_labels": [str(c["label"]) for c in surviving_columns],
        "whitelisted_columns": [
            {
                "label": str(c["label"]),
                "type": str(c["type"]),
                "dataset_id": int(c["dataset_id"]),
                "parent_column_index": int(c["column_index"]),
                "output_column_index": out_idx,
            }
            for out_idx, c in enumerate(surviving_columns)
        ],
        "stripped_column_labels": [str(c["label"]) for c in stripped_columns],
        "stripped_hl_column_labels": stripped_hl_labels,
        "stripped_unselected_observation_or_flag_labels": stripped_unselected_obs_labels,
        "stripped_ancillary_column_labels": stripped_ancillary_labels,
        "stripped_columns": stripped_columns,
        "broader_ancillary_column_removal_disclosed": True,
        "ancillary_removal_disclosure_note": (
            "The internal six-column whitelist (H, K, L, selected F, selected SIGF, "
            "selected flag) strips all non-whitelisted columns, including Hendrickson-Lattman "
            "phase columns (HLA/HLB/HLC/HLD or type 'A'), unselected observation/flag arrays, "
            "and any broader ancillary columns (such as phases, figures of merit, weights, or "
            "map coefficients)."
        ),
    }


def _resolve_verified_plan_for_transform_or_audit(
    parent_mtz_bytes: bytes,
    *,
    plan_receipt: bytes | Mapping[str, Any] | None,
    expected_parent_mtz_sha256: str | None,
    input_labels: Sequence[str] | None,
    flag_values: set[int] | frozenset[int] | Sequence[int] | None,
    free_value: int | None,
    synthetic_fixture: bool | None,
    context: str,
) -> dict[str, Any]:
    """Verify a supplied ``plan_receipt`` by replanning from ``parent_mtz_bytes``, or plan from selectors."""
    actual_parent_sha = sha256_bytes(parent_mtz_bytes, field_name="parent_mtz_bytes")
    if expected_parent_mtz_sha256 is not None:
        checked_expected = validate_sha256(
            expected_parent_mtz_sha256,
            field_name="expected_parent_mtz_sha256",
        )
        if checked_expected != actual_parent_sha:
            raise ValueError(
                f"{context}: expected_parent_mtz_sha256 mismatch: expected {checked_expected}, "
                f"recomputed {actual_parent_sha} from parent_mtz_bytes."
            )

    if plan_receipt is not None:
        verified_plan = verify_rsleep_partition_plan(
            plan_receipt,
            parent_mtz_bytes=parent_mtz_bytes,
            expected_parent_mtz_sha256=actual_parent_sha,
        )
        selectors = verified_plan["input_selectors"]
        if input_labels is not None:
            norm_labels = list(_normalize_input_labels(input_labels))
            if norm_labels != selectors["input_labels"]:
                raise ValueError(
                    f"{context}: supplied input_labels {norm_labels} do not match "
                    f"plan_receipt.input_selectors.input_labels {selectors['input_labels']}."
                )
        if flag_values is not None or free_value is not None:
            eff_flags = (
                 selectors["flag_values"] if flag_values is None else flag_values
            )
            eff_free = selectors["free_value"] if free_value is None else free_value
            norm_flags, norm_free = _normalize_flag_contract(eff_flags, eff_free)
            if (
                norm_flags != selectors["flag_values"]
                or norm_free != selectors["free_value"]
            ):
                raise ValueError(
                    f"{context}: supplied flag_values/free_value {(norm_flags, norm_free)} "
                    f"do not match plan_receipt.input_selectors "
                    f"{(selectors['flag_values'], selectors['free_value'])}."
                )
        if synthetic_fixture is not None:
            checked_syn = validate_strict_bool(
                synthetic_fixture,
                field_name="synthetic_fixture",
            )
            if checked_syn != verified_plan["synthetic_fixture"]:
                raise ValueError(
                    f"{context}: supplied synthetic_fixture ({checked_syn}) does not match "
                    f"plan_receipt.synthetic_fixture ({verified_plan['synthetic_fixture']})."
                )
        return verified_plan

    if input_labels is None or flag_values is None or free_value is None:
        raise ValueError(
            f"{context} requires either plan_receipt or explicit "
            f"(input_labels, flag_values, free_value)."
        )
    eff_synthetic = (
        False
        if synthetic_fixture is None
        else validate_strict_bool(synthetic_fixture, field_name="synthetic_fixture")
    )
    return plan_rsleep_partition(
        parent_mtz_bytes,
        expected_parent_mtz_sha256=actual_parent_sha,
        input_labels=input_labels,
        flag_values=flag_values,
        free_value=free_value,
        synthetic_fixture=eff_synthetic,
    )


def _materialize_hygienic_mtz_via_gemmi(
    parent_mtz_bytes: bytes,
    parent_meta: Mapping[str, Any],
    *,
    whitelisted_column_labels: Sequence[str],
    keep_row_mask: Sequence[bool],
    role_label: str,
) -> bytes:
    """Materialize a 6-column filtered MTZ via locked ``gemmi 0.7.5`` while preserving exact words and metadata."""
    whitelist_set = set(whitelisted_column_labels)
    mtz = _gemmi_read_mtz_from_bytes(parent_mtz_bytes, role_label="parent")
    for col_idx in range(len(mtz.columns) - 1, -1, -1):
        if str(mtz.columns[col_idx].label) not in whitelist_set:
            mtz.remove_column(col_idx)

    mask_arr = np.asarray(list(keep_row_mask), dtype=bool)
    if mask_arr.shape != (int(parent_meta["nrows"]),):
        raise ValueError(
            f"keep_row_mask length ({len(keep_row_mask)}) != parent nrows "
            f"({parent_meta['nrows']})."
        )
    filtered_mtz = mtz.filtered(mask_arr)
    filtered_mtz.update_reso()
    gemmi_bytes = bytes(filtered_mtz.write_to_bytes())

    surviving_rows = [
        row
        for row, keep in zip(parent_meta["rows_in_source_order"], keep_row_mask)
        if keep
    ]
    nrows_out = len(surviving_rows)
    if nrows_out <= 0 or int(filtered_mtz.nreflections) != nrows_out:
        raise ValueError(
            f"Filtered MTZ row count mismatch for {role_label}: expected {nrows_out}, "
            f"got {filtered_mtz.nreflections}."
        )
    if [str(c.label) for c in filtered_mtz.columns] != list(whitelisted_column_labels):
        raise ValueError(
            f"Filtered MTZ column labels {[str(c.label) for c in filtered_mtz.columns]} "
            f"!= expected whitelisted column labels {list(whitelisted_column_labels)}."
        )

    exact_table_chunks: list[bytes] = []
    for row in surviving_rows:
        word_map = row["word_bytes_by_label"]
        for lbl in whitelisted_column_labels:
            exact_table_chunks.append(word_map[lbl])
    exact_table_bytes = b"".join(exact_table_chunks)
    if len(exact_table_bytes) != 4 * 6 * nrows_out:
        raise AssertionError(
            f"Unexpected reflection table byte length {len(exact_table_bytes)} "
            f"(expected {4 * 6 * nrows_out})."
        )

    surviving_inv_d2 = [float(row["inv_d2"]) for row in surviving_rows]
    min_1_d2 = min(surviving_inv_d2)
    max_1_d2 = max(surviving_inv_d2)
    reso_card, _ = _gemmi_formatted_reso_card_and_decimals(min_1_d2, max_1_d2)

    column_cards: list[str] = []
    for lbl in whitelisted_column_labels:
        parent_col = parent_meta["column_by_label"][lbl]
        ctype = str(parent_col["type"])
        ds_id = int(parent_col["dataset_id"])
        finite_vals: list[float] = []
        for row in surviving_rows:
            u32_word = int(row["u32_by_label"][lbl])
            if (u32_word & 0x7F800000) != 0x7F800000:
                val = float(struct.unpack("<f", row["word_bytes_by_label"][lbl])[0])
                finite_vals.append(val)
        if finite_vals:
            cmin_str = f"{min(finite_vals):.4f}"
            cmax_str = f"{max(finite_vals):.4f}"
        else:
            cmin_str = "0.0"
            cmax_str = "0.0"
        column_cards.append(f"COLUMN {lbl} {ctype} {cmin_str} {cmax_str} {ds_id}")

    projected_sort = _derive_projected_mtz_sort_metadata(
        parent_meta,
        whitelisted_column_labels=whitelisted_column_labels,
        surviving_rows=surviving_rows,
    )
    cards_meta = parent_meta["cards"]
    header_cards: list[str] = [
        cards_meta["vers_card"],
        *cards_meta["title_cards"],
        f"NCOL 6 {nrows_out} 0",
        cards_meta["cell_card"],
    ]
    if projected_sort["expected_sort_card"] is not None:
        header_cards.append(str(projected_sort["expected_sort_card"]))
    header_cards.extend(
        [
            cards_meta["syminf_card"],
            *cards_meta["symm_cards"],
            reso_card,
            "VALM NAN",
            *column_cards,
            cards_meta["ndif_card"],
        ]
    )
    for ds_id in parent_meta["datasets_in_order"]:
        ds_entry = parent_meta["datasets_by_id"][ds_id]
        header_cards.extend(
            [
                ds_entry["project_card"],
                ds_entry["crystal_card"],
                ds_entry["dataset_card"],
                ds_entry["dcell_card"],
                ds_entry["dwavel_card"],
            ]
        )
    header_cards.append("END")

    preamble = bytearray(gemmi_bytes[:80])
    preamble[:4] = b"MTZ "
    preamble[4:8] = struct.pack("<i", (80 + len(exact_table_bytes)) // 4 + 1)
    preamble[8:12] = bytes.fromhex("44410000")
    return bytes(preamble) + exact_table_bytes + b"".join(
        _pad80_card(c) for c in header_cards
    )


def _audit_single_hygienic_mtz_against_parent(
    target_bytes: bytes,
    *,
    role_label: str,
    parent_mtz_bytes: bytes,
    parent_meta: Mapping[str, Any],
    hygiene_summary: Mapping[str, Any],
    expected_hkls_in_source_order: Sequence[tuple[int, int, int]],
    sleep_set: set[tuple[int, int, int]],
    free_set: set[tuple[int, int, int]],
    retained_work_set: set[tuple[int, int, int]],
    excluded_set: set[tuple[int, int, int]],
    input_selectors: Mapping[str, Any],
    allow_exact_parent_reso_exception: bool,
    forbid_sleep_withholding: bool,
) -> dict[str, Any]:
    """Independently audit a derivative or control MTZ blob against ``parent_meta`` and expected HKLs."""
    target_meta = _extract_and_validate_mtz_transform_metadata(
        target_bytes,
        role_label=role_label,
    )
    gemmi_readback = _verify_gemmi_readback_against_metadata(
        target_bytes,
        target_meta,
        role_label=role_label,
    )

    f_label = str(input_selectors["f_label"])
    sigf_label = str(input_selectors["sigf_label"])
    flag_label = str(input_selectors["flag_label"])
    valid_flag_set = {int(v) for v in input_selectors["flag_values"]}
    free_value = int(input_selectors["free_value"])

    expected_col_labels = list(hygiene_summary["whitelisted_column_labels"])
    actual_col_labels = [str(c["label"]) for c in target_meta["columns"]]
    if len(actual_col_labels) != 6 or set(actual_col_labels) != set(expected_col_labels):
        extra_cols = sorted(set(actual_col_labels) - set(expected_col_labels))
        missing_cols = sorted(set(expected_col_labels) - set(actual_col_labels))
        raise ValueError(
            f"{role_label} MTZ violates six-column whitelist {expected_col_labels}: "
            f"actual columns={actual_col_labels} (extra={extra_cols}, missing={missing_cols})."
        )
    if actual_col_labels != expected_col_labels:
        raise ValueError(
            f"{role_label} MTZ column order {actual_col_labels} does not preserve "
            f"relative parent column order {expected_col_labels}."
        )

    for lbl in expected_col_labels:
        p_col = parent_meta["column_by_label"][lbl]
        t_col = target_meta["column_by_label"][lbl]
        if t_col["type"] != p_col["type"] or int(t_col["dataset_id"]) != int(
            p_col["dataset_id"]
        ):
            raise ValueError(
                f"{role_label} MTZ column {lbl!r} changed (type, dataset_id) from "
                f"({p_col['type']!r}, {p_col['dataset_id']}) to "
                f"({t_col['type']!r}, {t_col['dataset_id']})."
            )

    if (
        target_meta["cryst_ctx"]["cell_a_b_c_alpha_beta_gamma"]
        != parent_meta["cryst_ctx"]["cell_a_b_c_alpha_beta_gamma"]
    ):
        raise ValueError(
            f"{role_label} MTZ CELL parameters {target_meta['cryst_ctx']['cell_a_b_c_alpha_beta_gamma']} "
            f"differ from parent CELL {parent_meta['cryst_ctx']['cell_a_b_c_alpha_beta_gamma']}."
        )
    if target_meta["cryst_ctx"]["symmetry"] != parent_meta["cryst_ctx"]["symmetry"]:
        raise ValueError(
            f"{role_label} MTZ symmetry context differs from parent symmetry context."
        )

    if target_meta["datasets_in_order"] != parent_meta["datasets_in_order"]:
        raise ValueError(
            f"{role_label} MTZ dataset IDs {target_meta['datasets_in_order']} differ "
            f"from parent dataset IDs {parent_meta['datasets_in_order']}."
        )
    for ds_id in parent_meta["datasets_in_order"]:
        p_ds = parent_meta["datasets_by_id"][ds_id]
        t_ds = target_meta["datasets_by_id"][ds_id]
        for field in (
            "project_name",
            "crystal_name",
            "dataset_name",
            "dcell_decimals",
            "dwavel_exact_decimal",
        ):
            if t_ds[field] != p_ds[field]:
                raise ValueError(
                    f"{role_label} MTZ dataset {ds_id} metadata field {field!r} "
                    f"({t_ds[field]!r}) differs from parent ({p_ds[field]!r})."
                )

    actual_hkls_in_order = list(target_meta["hkls_in_source_order"])
    actual_hkl_set = set(actual_hkls_in_order)
    expected_hkl_list = list(expected_hkls_in_source_order)
    expected_hkl_set = set(expected_hkl_list)

    if forbid_sleep_withholding:
        withheld_sleep = sorted(sleep_set - actual_hkl_set)
        if withheld_sleep:
            raise ValueError(
                f"{role_label} MTZ illegally withheld {len(withheld_sleep)} R_sleep "
                f"reflection(s) (first {list(withheld_sleep[0])}); "
                f"hygiene_matched_pre_rsleep_control must retain all parent rows "
                f"including sleep_hkls (control withholding detected)."
            )
    else:
        retained_sleep = sorted(actual_hkl_set & sleep_set)
        if retained_sleep:
            nan_masked_sleep: list[tuple[int, int, int]] = []
            flag_relabeled_sleep: list[tuple[int, int, int]] = []
            for s_hkl in retained_sleep:
                t_row = target_meta["row_by_hkl"][s_hkl]
                p_row = parent_meta["row_by_hkl"][s_hkl]
                if any(
                    (int(t_row["u32_by_label"][lbl]) & 0x7F800000) == 0x7F800000
                    for lbl in (f_label, sigf_label, flag_label)
                ):
                    nan_masked_sleep.append(s_hkl)
                elif (
                    t_row["u32_by_label"][flag_label]
                    != p_row["u32_by_label"][flag_label]
                ):
                    flag_relabeled_sleep.append(s_hkl)
            detail_parts = [
                f"retained {len(retained_sleep)} selected R_sleep row(s) "
                f"(first {list(retained_sleep[0])})"
            ]
            if nan_masked_sleep:
                detail_parts.append(
                    f"NaN-masking detected on {len(nan_masked_sleep)} R_sleep row(s)"
                )
            if flag_relabeled_sleep:
                detail_parts.append(
                    f"flag-relabeling detected on {len(flag_relabeled_sleep)} R_sleep row(s)"
                )
            if len(actual_hkls_in_order) == len(expected_hkl_list):
                detail_parts.append("same-count different HKL keys")
            raise ValueError(
                f"{role_label} MTZ failed physical R_sleep removal check: "
                + "; ".join(detail_parts)
                + "."
            )

    missing_expected = sorted(expected_hkl_set - actual_hkl_set)
    extra_unexpected = sorted(actual_hkl_set - expected_hkl_set)
    if missing_expected or extra_unexpected:
        missing_work = sorted(set(missing_expected) & retained_work_set)
        missing_free = sorted(set(missing_expected) & free_set)
        missing_padding = sorted(set(missing_expected) & excluded_set)
        same_count_tag = (
            " (same-count different HKL keys)"
            if len(actual_hkls_in_order) == len(expected_hkl_list)
            else ""
        )
        raise ValueError(
            f"{role_label} MTZ row membership mismatch{same_count_tag}: "
            f"missing_expected={len(missing_expected)} "
            f"(retained_work={len(missing_work)}, free={len(missing_free)}, "
            f"padding={len(missing_padding)}), "
            f"extra_unexpected={len(extra_unexpected)}."
        )

    if actual_hkls_in_order != expected_hkl_list:
        raise ValueError(
            f"{role_label} MTZ row ordering does not preserve parent source row order."
        )

    for hkl in expected_hkl_list:
        p_row = parent_meta["row_by_hkl"][hkl]
        t_row = target_meta["row_by_hkl"][hkl]
        for lbl in expected_col_labels:
            p_u32 = int(p_row["u32_by_label"][lbl])
            t_u32 = int(t_row["u32_by_label"][lbl])
            if t_u32 != p_u32:
                raise ValueError(
                    f"{role_label} MTZ altered binary32 integer word at HKL {list(hkl)} "
                    f"column {lbl!r}: expected 0x{p_u32:08x}, got 0x{t_u32:08x}."
                )

    expected_inv_d2 = [
        float(parent_meta["row_by_hkl"][hkl]["inv_d2"]) for hkl in expected_hkl_list
    ]
    expected_min_1_d2 = min(expected_inv_d2)
    expected_max_1_d2 = max(expected_inv_d2)
    _, recomputed_reso_decimals = _gemmi_formatted_reso_card_and_decimals(
        expected_min_1_d2,
        expected_max_1_d2,
    )
    actual_reso_decimals = list(
        target_meta["cryst_ctx"]["resolution_limits_inverse_a2"]
    )
    parent_reso_decimals = list(
        parent_meta["cryst_ctx"]["resolution_limits_inverse_a2"]
    )

    used_exact_parent_reso_exception = False
    if actual_reso_decimals == recomputed_reso_decimals:
        pass
    elif (
        allow_exact_parent_reso_exception
        and target_bytes == parent_mtz_bytes
        and actual_reso_decimals == parent_reso_decimals
    ):
        used_exact_parent_reso_exception = True
    else:
        raise ValueError(
            f"{role_label} MTZ RESO limits {actual_reso_decimals} do not match "
            f"recomputed surviving-raw-HKL RESO limits {recomputed_reso_decimals}."
        )

    projected_sort = _derive_projected_mtz_sort_metadata(
        parent_meta,
        whitelisted_column_labels=expected_col_labels,
        surviving_rows=[parent_meta["row_by_hkl"][hkl] for hkl in expected_hkl_list],
    )
    actual_sort = target_meta["sort_metadata"]
    parent_sort = parent_meta["sort_metadata"]

    used_exact_parent_sort_exception = False
    if (
        actual_sort["sort_present"] == projected_sort["expected_sort_present"]
        and actual_sort["sort_order_indices"]
        == projected_sort["expected_sort_order_indices"]
        and actual_sort["sort_card"] == projected_sort["expected_sort_card"]
    ):
        pass
    elif (
        allow_exact_parent_reso_exception
        and target_bytes == parent_mtz_bytes
        and actual_sort["sort_present"] == parent_sort["sort_present"]
        and actual_sort["sort_order_indices"] == parent_sort["sort_order_indices"]
        and actual_sort["sort_card"] == parent_sort["sort_card"]
    ):
        used_exact_parent_sort_exception = True
    else:
        raise ValueError(
            f"{role_label} MTZ SORT metadata "
            f"(present={actual_sort['sort_present']}, "
            f"indices={actual_sort['sort_order_indices']}, "
            f"card={actual_sort['sort_card']!r}) does not match expected projected SORT "
            f"(present={projected_sort['expected_sort_present']}, "
            f"indices={projected_sort['expected_sort_order_indices']}, "
            f"card={projected_sort['expected_sort_card']!r}, "
            f"action={projected_sort['sort_projection_action']!r})."
        )

    t03_self = audit_mtz_retention(
        target_bytes,
        target_bytes,
        input_labels=(f_label, sigf_label, flag_label),
        output_labels=(f_label, sigf_label, flag_label),
        flag_values=valid_flag_set,
        free_value=free_value,
    )
    if t03_self.get("audit_status") != "preserved":
        raise ValueError(
            f"{role_label} MTZ failed T03 self-audit with status "
            f"{t03_self.get('audit_status')!r}."
        )

    reso_changed_vs_parent = actual_reso_decimals != parent_reso_decimals
    if not reso_changed_vs_parent:
        t03_vs_parent = audit_mtz_retention(
            parent_mtz_bytes,
            target_bytes,
            input_labels=(f_label, sigf_label, flag_label),
            output_labels=(f_label, sigf_label, flag_label),
            flag_values=valid_flag_set,
            free_value=free_value,
        )
        if forbid_sleep_withholding:
            if t03_vs_parent.get("audit_status") != "preserved":
                raise ValueError(
                    f"Historical T03 parent-to-control audit reported "
                    f"{t03_vs_parent.get('audit_status')!r}, expected 'preserved'."
                )
            t03_parent_comparison = {
                "reso_changed": False,
                "t03_evaluable": True,
                "t03_outcome": "preserved_all_parent_observations",
                "t03_audit_status": "preserved",
                "t03_missing_input_hkl_count": 0,
                "t03_error": None,
                "note": (
                    "Parent and control RESO limits are identical; historical T03 "
                    "audit_mtz_retention is evaluable and reports audit_status='preserved'."
                ),
            }
        else:
            expected_missing_tuples = sorted(sleep_set)
            if (
                t03_vs_parent.get("audit_status") != "not_preserved"
                or t03_vs_parent.get("missing_input_hkls") != expected_missing_tuples
                or t03_vs_parent.get("invalidated_input_hkls") != []
                or t03_vs_parent.get("new_usable_output_hkls") != []
                or t03_vs_parent.get("changed_flags") != []
                or t03_vs_parent.get("changed_observations") != []
                or t03_vs_parent.get("invalid_output_flags") != []
            ):
                raise ValueError(
                    "Historical T03 parent-to-derivative audit disagreed with expected "
                    "sleep_hkls-only removal diagnostics."
                )
            t03_parent_comparison = {
                "reso_changed": False,
                "t03_evaluable": True,
                "t03_outcome": "not_preserved_missing_sleep_rows_only",
                "t03_audit_status": "not_preserved",
                "t03_missing_input_hkls_matches_sleep_hkls": True,
                "t03_missing_input_hkl_count": len(expected_missing_tuples),
                "t03_error": None,
                "note": (
                    "Parent and derivative RESO limits are identical; historical T03 "
                    "audit_mtz_retention is evaluable and reports audit_status='not_preserved' "
                    "with missing_input_hkls equal to the intentionally removed sleep_hkls."
                ),
            }
    else:
        try:
            audit_mtz_retention(
                parent_mtz_bytes,
                target_bytes,
                input_labels=(f_label, sigf_label, flag_label),
                output_labels=(f_label, sigf_label, flag_label),
                flag_values=valid_flag_set,
                free_value=free_value,
            )
        except ValueError as exc:
            t03_err_msg = str(exc)
        else:
            raise AssertionError(
                f"Expected historical T03 audit_mtz_retention to raise ValueError when "
                f"RESO changed from {parent_reso_decimals} to {actual_reso_decimals}."
            )
        t03_parent_comparison = {
            "reso_changed": True,
            "t03_evaluable": False,
            "t03_outcome": "unevaluable_due_to_legitimate_reso_change",
            "t03_audit_status": None,
            "t03_missing_input_hkls_matches_sleep_hkls": None,
            "t03_missing_input_hkl_count": None,
            "t03_error": t03_err_msg,
            "note": (
                "MTZ RESO header limits legitimately changed to match surviving raw HKL "
                "extrema; historical T03 audit_mtz_retention requires full context equality "
                "including RESO and therefore raises unevaluable before producing "
                "missing-row diagnostics."
            ),
        }

    return {
        "sha256": target_meta["sha256"],
        "byte_length": target_meta["byte_length"],
        "serialized_extent": copy.deepcopy(target_meta["serialized_extent"]),
        "nrows": target_meta["nrows"],
        "ncols": target_meta["ncols"],
        "column_labels": actual_col_labels,
        "column_bindings": [
            {
                "label": str(c["label"]),
                "type": str(c["type"]),
                "dataset_id": int(c["dataset_id"]),
            }
            for c in target_meta["columns"]
        ],
        "dataset_metadata": [
            {
                "dataset_id": int(ds_id),
                "project_name": str(target_meta["datasets_by_id"][ds_id]["project_name"]),
                "crystal_name": str(target_meta["datasets_by_id"][ds_id]["crystal_name"]),
                "dataset_name": str(target_meta["datasets_by_id"][ds_id]["dataset_name"]),
                "dcell_decimals": list(
                    target_meta["datasets_by_id"][ds_id]["dcell_decimals"]
                ),
                "dwavel_exact_decimal": str(
                    target_meta["datasets_by_id"][ds_id]["dwavel_exact_decimal"]
                ),
            }
            for ds_id in target_meta["datasets_in_order"]
        ],
        "reso_limits_inverse_a2_decimals": actual_reso_decimals,
        "recomputed_surviving_raw_inv_d2_min": float(expected_min_1_d2),
        "recomputed_surviving_raw_inv_d2_max": float(expected_max_1_d2),
        "recomputed_reso_limits_inverse_a2_decimals": recomputed_reso_decimals,
        "reso_changed_vs_parent": reso_changed_vs_parent,
        "used_exact_parent_reso_exception": used_exact_parent_reso_exception,
        "sort_metadata": {
            "sort_present": bool(actual_sort["sort_present"]),
            "sort_card": actual_sort["sort_card"],
            "sort_order_indices": list(actual_sort["sort_order_indices"]),
            "active_sort_key_indices": list(actual_sort["active_sort_key_indices"]),
            "active_sort_key_labels": list(actual_sort["active_sort_key_labels"]),
            "expected_sort_present": bool(projected_sort["expected_sort_present"]),
            "expected_sort_card": projected_sort["expected_sort_card"],
            "expected_sort_order_indices": list(
                projected_sort["expected_sort_order_indices"]
            ),
            "expected_active_sort_key_labels": list(
                projected_sort["expected_active_sort_key_labels"]
            ),
            "sort_projection_action": str(projected_sort["sort_projection_action"]),
            "used_exact_parent_sort_exception": bool(used_exact_parent_sort_exception),
        },
        "source_row_order_preserved": True,
        "binary32_integer_words_preserved": True,
        "gemmi_readback": gemmi_readback,
        "t03_self_audit_counts": copy.deepcopy(t03_self["input"]),
        "t03_parent_to_output_audit": t03_parent_comparison,
    }


def _build_rsleep_transformation_manifest_from_audit(
    *,
    verified_plan: Mapping[str, Any],
    audit_receipt: Mapping[str, Any],
) -> dict[str, Any]:
    """Build the canonical result-free ``phenix_stage3_rsleep_transformation_manifest_v1`` dict."""
    hygiene = audit_receipt["column_hygiene"]
    deriv_audit = audit_receipt["common_analysis_derivative_audit"]
    ctrl_audit = audit_receipt["hygiene_matched_pre_rsleep_control_audit"]
    parent_already_hygienic = bool(hygiene["parent_already_hygienic"])

    transformation_steps: list[dict[str, Any]] = [
        {
            "step_id": 1,
            "step_name": "verify_partition_plan_by_replanning_from_parent_bytes",
            "description": (
                "Replan R_sleep partition from raw parent_mtz_bytes and verify exact match "
                "with plan_receipt (plan_receipt.physical_derivative_created remains False)."
            ),
            "plan_receipt_sha256": verified_plan["plan_receipt_sha256"],
        },
        {
            "step_id": 2,
            "step_name": "validate_parent_mtz_metadata_and_column_hygiene",
            "description": (
                "Validate parent VALM NAN, NCOL, CELL, SYMINF, SYMM, RESO, SORT, NDIF, PROJECT, "
                "CRYSTAL, DATASET, DCELL, DWAVEL, and COLUMN ownership, and derive "
                "parent_already_hygienic from the internal six-column whitelist."
            ),
            "column_hygiene_policy": RSLEEP_COLUMN_HYGIENE_POLICY,
            "whitelisted_column_labels": list(hygiene["whitelisted_column_labels"]),
            "stripped_column_labels": list(hygiene["stripped_column_labels"]),
            "parent_already_hygienic": parent_already_hygienic,
        },
        {
            "step_id": 3,
            "step_name": "materialize_common_analysis_derivative_mtz",
            "description": (
                "Physically remove selected R_sleep rows while retaining all other raw rows "
                "(retained work, standard free, and excluded/padding rows) in source order "
                "with exact 32-bit IEEE-754 integer words, recomputed surviving-raw-HKL RESO, "
                "and projected 6-column SORT metadata."
            ),
            "output_sha256": deriv_audit["sha256"],
            "output_nrows": deriv_audit["nrows"],
            "removed_sleep_row_count": verified_plan["counts"]["sleep_rows"],
        },
        {
            "step_id": 4,
            "step_name": "establish_hygiene_matched_pre_rsleep_control_mtz",
            "description": (
                "Retain exact parent MTZ bytes as hygienic control because parent_already_hygienic is True."
                if parent_already_hygienic
                else "Materialize mandatory hygiene_matched_pre_rsleep_control with identical 6-column stripping and all parent rows (including sleep_hkls) retained in source order."
            ),
            "control_required_dedicated_strip": not parent_already_hygienic,
            "control_reuses_exact_parent_bytes": bool(
                audit_receipt["control_reuses_exact_parent_bytes"]
            ),
            "control_sha256": (
                ctrl_audit["sha256"]
                if ctrl_audit is not None
                else verified_plan["parent_mtz_sha256"]
            ),
        },
        {
            "step_id": 5,
            "step_name": "independent_byte_and_metadata_audit",
            "description": (
                "Independently audit derivative and control MTZ bytes, raw binary32 integer "
                "words, dataset/wavelength metadata, RESO extrema, projected SORT metadata, "
                "serialized extent/trailer boundaries, Gemmi readback, and historical T03 "
                "retention behavior."
            ),
            "audit_receipt_sha256": audit_receipt["audit_receipt_sha256"],
        },
    ]

    manifest_payload: dict[str, Any] = {
        "schema": RSLEEP_TRANSFORMATION_MANIFEST_SCHEMA,
        "stage3_status": "rsleep_physical_derivative_materialized_and_byte_audited",
        "convention_version": RSLEEP_CONVENTION_VERSION,
        "convention_status": RSLEEP_CONVENTION_STATUS,
        "convention_note": RSLEEP_TRANSFORM_CONVENTION_NOTE,
        "reso_format_convention": RSLEEP_RESO_FORMAT_CONVENTION,
        "sort_projection_convention": RSLEEP_SORT_PROJECTION_CONVENTION,
        "synthetic_fixture": bool(verified_plan["synthetic_fixture"]),
        "parent_mtz_sha256": verified_plan["parent_mtz_sha256"],
        "parent_mtz_byte_length": verified_plan["parent_mtz_byte_length"],
        "plan_receipt_sha256": verified_plan["plan_receipt_sha256"],
        "common_analysis_derivative_mtz_sha256": deriv_audit["sha256"],
        "common_analysis_derivative_mtz_byte_length": deriv_audit["byte_length"],
        "parent_already_hygienic": parent_already_hygienic,
        "dedicated_hygiene_control_required": not parent_already_hygienic,
        "hygiene_matched_pre_rsleep_control_present": ctrl_audit is not None,
        "control_reuses_exact_parent_bytes": bool(
            audit_receipt["control_reuses_exact_parent_bytes"]
        ),
        "hygiene_matched_pre_rsleep_control_mtz_sha256": (
            ctrl_audit["sha256"] if ctrl_audit is not None else None
        ),
        "hygiene_matched_pre_rsleep_control_mtz_byte_length": (
            ctrl_audit["byte_length"] if ctrl_audit is not None else None
        ),
        "effective_hygienic_pre_rsleep_reference_mtz_sha256": (
            ctrl_audit["sha256"]
            if ctrl_audit is not None
            else verified_plan["parent_mtz_sha256"]
        ),
        "input_selectors": copy.deepcopy(verified_plan["input_selectors"]),
        "seed_hex": verified_plan["seed_hex"],
        "seed_is_public_reproducible_not_secret": True,
        "column_hygiene": copy.deepcopy(hygiene),
        "whitelisted_column_labels": list(hygiene["whitelisted_column_labels"]),
        "stripped_column_labels": list(hygiene["stripped_column_labels"]),
        "stripped_columns": copy.deepcopy(hygiene["stripped_columns"]),
        "counts": {
            "parent_raw_rows": verified_plan["counts"]["raw_rows"],
            "parent_eligible_rows": verified_plan["counts"]["eligible_rows"],
            "parent_work_rows": verified_plan["counts"]["work_rows"],
            "parent_free_rows": verified_plan["counts"]["free_rows"],
            "parent_excluded_or_padding_rows": verified_plan["counts"][
                "excluded_or_padding_rows"
            ],
            "withheld_sleep_rows": verified_plan["counts"]["sleep_rows"],
            "derivative_raw_rows": deriv_audit["nrows"],
            "derivative_eligible_rows": deriv_audit["t03_self_audit_counts"][
                "eligible_rows"
            ],
            "derivative_retained_work_rows": deriv_audit["t03_self_audit_counts"][
                "work_rows"
            ],
            "derivative_free_rows": deriv_audit["t03_self_audit_counts"]["free_rows"],
            "derivative_excluded_or_padding_rows": (
                deriv_audit["nrows"]
                - deriv_audit["t03_self_audit_counts"]["eligible_rows"]
            ),
            "control_raw_rows": (
                ctrl_audit["nrows"]
                if ctrl_audit is not None
                else verified_plan["counts"]["raw_rows"]
            ),
        },
        "hkl_set_digests": copy.deepcopy(verified_plan["hkl_set_digests"]),
        "reso_summary": {
            "parent_reso_limits_inverse_a2_decimals": list(
                audit_receipt["parent_reso_limits_inverse_a2_decimals"]
            ),
            "derivative_reso_limits_inverse_a2_decimals": list(
                deriv_audit["reso_limits_inverse_a2_decimals"]
            ),
            "derivative_reso_changed_vs_parent": bool(
                deriv_audit["reso_changed_vs_parent"]
            ),
            "control_reso_limits_inverse_a2_decimals": (
                list(ctrl_audit["reso_limits_inverse_a2_decimals"])
                if ctrl_audit is not None
                else None
            ),
            "control_used_exact_parent_reso_exception": (
                bool(ctrl_audit["used_exact_parent_reso_exception"])
                if ctrl_audit is not None
                else False
            ),
        },
        "sort_summary": {
            "parent_sort_present": bool(
                audit_receipt["parent_sort_metadata"]["sort_present"]
            ),
            "parent_sort_card": audit_receipt["parent_sort_metadata"]["sort_card"],
            "parent_sort_order_indices": list(
                audit_receipt["parent_sort_metadata"]["sort_order_indices"]
            ),
            "parent_active_sort_key_labels": list(
                audit_receipt["parent_sort_metadata"]["active_sort_key_labels"]
            ),
            "derivative_sort_present": bool(
                deriv_audit["sort_metadata"]["sort_present"]
            ),
            "derivative_sort_card": deriv_audit["sort_metadata"]["sort_card"],
            "derivative_sort_order_indices": list(
                deriv_audit["sort_metadata"]["sort_order_indices"]
            ),
            "derivative_active_sort_key_labels": list(
                deriv_audit["sort_metadata"]["active_sort_key_labels"]
            ),
            "derivative_sort_projection_action": str(
                deriv_audit["sort_metadata"]["sort_projection_action"]
            ),
            "control_sort_present": (
                bool(ctrl_audit["sort_metadata"]["sort_present"])
                if ctrl_audit is not None
                else None
            ),
            "control_sort_card": (
                ctrl_audit["sort_metadata"]["sort_card"]
                if ctrl_audit is not None
                else None
            ),
            "control_sort_order_indices": (
                list(ctrl_audit["sort_metadata"]["sort_order_indices"])
                if ctrl_audit is not None
                else None
            ),
            "control_active_sort_key_labels": (
                list(ctrl_audit["sort_metadata"]["active_sort_key_labels"])
                if ctrl_audit is not None
                else None
            ),
            "control_sort_projection_action": (
                str(ctrl_audit["sort_metadata"]["sort_projection_action"])
                if ctrl_audit is not None
                else None
            ),
            "control_used_exact_parent_sort_exception": (
                bool(ctrl_audit["sort_metadata"]["used_exact_parent_sort_exception"])
                if ctrl_audit is not None
                else False
            ),
        },
        "t03_parent_to_derivative_audit": copy.deepcopy(
            deriv_audit["t03_parent_to_output_audit"]
        ),
        "t03_parent_to_control_audit": (
            copy.deepcopy(ctrl_audit["t03_parent_to_output_audit"])
            if ctrl_audit is not None
            else None
        ),
        "audit_receipt_sha256": audit_receipt["audit_receipt_sha256"],
        "transformation_steps": transformation_steps,
        "physical_derivative_created": True,
        "custodian_enclave_locked": False,
        "custodian_access_controls_assessed": False,
    }
    stamped = stamp_result_free_receipt(manifest_payload)
    stamped["transformation_manifest_sha256"] = canonical_json_sha256(stamped)
    return stamped


def audit_rsleep_mtz_derivative(
    parent_mtz_bytes: bytes,
    common_analysis_derivative_bytes: bytes,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    *,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    expected_parent_mtz_sha256: str | None = None,
    input_labels: Sequence[str] | None = None,
    flag_values: set[int] | frozenset[int] | Sequence[int] | None = None,
    free_value: int | None = None,
    synthetic_fixture: bool | None = None,
    claimed_parent_already_hygienic: bool | None = None,
    transformation_manifest: bytes | Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Independently audit ``common_analysis_derivative_bytes`` and optional control against ``parent_mtz_bytes``.

    Replans the ``R_sleep`` partition from ``parent_mtz_bytes`` (rejecting any caller-rehashed
    plan with altered membership or promoted flags), validates complete dataset/wavelength
    metadata, ``VALM NAN`` missing-value semantics, and serialized extent/trailer boundaries on
    all MTZ inputs, verifies the internal six-column whitelist, checks exact source-order row
    membership and 32-bit IEEE-754 integer words (including signed zero, quiet NaN payloads,
    and signaling NaN payloads), recomputes surviving-raw-HKL ``RESO`` extrema and projected
    ``SORT`` metadata (preserving the exact-parent control exception for ``RESO`` and ``SORT``
    when ``parent_already_hygienic`` is ``True`` and exact parent bytes are reused), performs
    independent ``gemmi.read_mtz_file`` readbacks, and records historical ``T03``
    parent-to-output behavior. Header ``COLUMN`` ``min``/``max`` tokens are validated for
    finite decimal syntax and column identity rather than separately re-verified against
    reflection data word extrema.
    """
    _reject_extra_kwargs(extra_kwargs, context="audit_rsleep_mtz_derivative")

    verified_plan = _resolve_verified_plan_for_transform_or_audit(
        parent_mtz_bytes,
        plan_receipt=plan_receipt,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
        input_labels=input_labels,
        flag_values=flag_values,
        free_value=free_value,
        synthetic_fixture=synthetic_fixture,
        context="audit_rsleep_mtz_derivative",
    )

    parent_meta = _extract_and_validate_mtz_transform_metadata(
        parent_mtz_bytes,
        role_label="parent",
    )
    parent_gemmi_readback = _verify_gemmi_readback_against_metadata(
        parent_mtz_bytes,
        parent_meta,
        role_label="parent",
    )

    selectors = verified_plan["input_selectors"]
    f_label = str(selectors["f_label"])
    sigf_label = str(selectors["sigf_label"])
    flag_label = str(selectors["flag_label"])

    hygiene_summary = _build_column_hygiene_summary(
        parent_meta,
        f_label=f_label,
        sigf_label=sigf_label,
        flag_label=flag_label,
    )
    parent_already_hygienic = bool(hygiene_summary["parent_already_hygienic"])

    if claimed_parent_already_hygienic is not None:
        checked_claim = validate_strict_bool(
            claimed_parent_already_hygienic,
            field_name="claimed_parent_already_hygienic",
        )
        if checked_claim != parent_already_hygienic:
            raise ValueError(
                f"claimed_parent_already_hygienic ({checked_claim}) disagrees with "
                f"actual column hygiene ({parent_already_hygienic})."
            )

    deriv_sha = sha256_bytes(
        common_analysis_derivative_bytes,
        field_name="common_analysis_derivative_bytes",
    )
    if deriv_sha == parent_meta["sha256"]:
        raise ValueError(
            "common_analysis_derivative_bytes cannot be identical to parent_mtz_bytes."
        )

    sleep_set = {tuple(int(x) for x in hkl) for hkl in verified_plan["sleep_hkls"]}
    free_set = {tuple(int(x) for x in hkl) for hkl in verified_plan["free_hkls"]}
    retained_work_set = {
        tuple(int(x) for x in hkl) for hkl in verified_plan["retained_work_hkls"]
    }
    excluded_set = {
        tuple(int(x) for x in hkl) for hkl in verified_plan["excluded_or_padding_hkls"]
    }

    expected_deriv_hkls_in_order = [
        hkl for hkl in parent_meta["hkls_in_source_order"] if hkl not in sleep_set
    ]

    deriv_audit = _audit_single_hygienic_mtz_against_parent(
        common_analysis_derivative_bytes,
        role_label="common_analysis_derivative",
        parent_mtz_bytes=parent_mtz_bytes,
        parent_meta=parent_meta,
        hygiene_summary=hygiene_summary,
        expected_hkls_in_source_order=expected_deriv_hkls_in_order,
        sleep_set=sleep_set,
        free_set=free_set,
        retained_work_set=retained_work_set,
        excluded_set=excluded_set,
        input_selectors=selectors,
        allow_exact_parent_reso_exception=False,
        forbid_sleep_withholding=False,
    )

    if not parent_already_hygienic and hygiene_matched_pre_rsleep_control_bytes is None:
        raise ValueError(
            "hygiene_matched_pre_rsleep_control_bytes is mandatory when "
            "parent_already_hygienic is False."
        )

    ctrl_audit: dict[str, Any] | None = None
    control_reuses_exact_parent_bytes = False
    if hygiene_matched_pre_rsleep_control_bytes is not None:
        ctrl_sha = sha256_bytes(
            hygiene_matched_pre_rsleep_control_bytes,
            field_name="hygiene_matched_pre_rsleep_control_bytes",
        )
        if ctrl_sha == deriv_sha:
            raise ValueError(
                "hygiene_matched_pre_rsleep_control_bytes cannot be identical to "
                "common_analysis_derivative_bytes (control withholding of R_sleep rows)."
            )
        if not parent_already_hygienic and ctrl_sha == parent_meta["sha256"]:
            raise ValueError(
                "hygiene_matched_pre_rsleep_control_bytes cannot equal unstripped "
                "parent_mtz_bytes when parent_already_hygienic is False."
            )
        control_reuses_exact_parent_bytes = (
            parent_already_hygienic
            and hygiene_matched_pre_rsleep_control_bytes == parent_mtz_bytes
        )
        ctrl_audit = _audit_single_hygienic_mtz_against_parent(
            hygiene_matched_pre_rsleep_control_bytes,
            role_label="hygiene_matched_pre_rsleep_control",
            parent_mtz_bytes=parent_mtz_bytes,
            parent_meta=parent_meta,
            hygiene_summary=hygiene_summary,
            expected_hkls_in_source_order=parent_meta["hkls_in_source_order"],
            sleep_set=sleep_set,
            free_set=free_set,
            retained_work_set=retained_work_set,
            excluded_set=excluded_set,
            input_selectors=selectors,
            allow_exact_parent_reso_exception=parent_already_hygienic,
            forbid_sleep_withholding=True,
        )

    audit_payload: dict[str, Any] = {
        "schema": RSLEEP_BYTE_AUDIT_RECEIPT_SCHEMA,
        "stage3_status": "rsleep_derivative_and_control_byte_audit_passed",
        "convention_version": RSLEEP_CONVENTION_VERSION,
        "convention_status": RSLEEP_CONVENTION_STATUS,
        "convention_note": RSLEEP_TRANSFORM_CONVENTION_NOTE,
        "reso_format_convention": RSLEEP_RESO_FORMAT_CONVENTION,
        "sort_projection_convention": RSLEEP_SORT_PROJECTION_CONVENTION,
        "synthetic_fixture": bool(verified_plan["synthetic_fixture"]),
        "parent_mtz_sha256": parent_meta["sha256"],
        "parent_mtz_byte_length": parent_meta["byte_length"],
        "parent_serialized_extent": copy.deepcopy(parent_meta["serialized_extent"]),
        "plan_receipt_sha256": verified_plan["plan_receipt_sha256"],
        "parent_gemmi_readback": parent_gemmi_readback,
        "parent_reso_limits_inverse_a2_decimals": list(
            parent_meta["cryst_ctx"]["resolution_limits_inverse_a2"]
        ),
        "parent_sort_metadata": copy.deepcopy(parent_meta["sort_metadata"]),
        "column_hygiene": hygiene_summary,
        "parent_already_hygienic": parent_already_hygienic,
        "dedicated_hygiene_control_required": not parent_already_hygienic,
        "control_reuses_exact_parent_bytes": control_reuses_exact_parent_bytes,
        "common_analysis_derivative_audit": deriv_audit,
        "hygiene_matched_pre_rsleep_control_audit": ctrl_audit,
        "seed_is_public_reproducible_not_secret": True,
        "physical_derivative_created": True,
        "custodian_enclave_locked": False,
        "custodian_access_controls_assessed": False,
    }
    stamped_audit = stamp_result_free_receipt(audit_payload)
    stamped_audit["audit_receipt_sha256"] = canonical_json_sha256(stamped_audit)

    if transformation_manifest is not None:
        _verify_manifest_doc_against_recomputed(
            transformation_manifest,
            recomputed_manifest=_build_rsleep_transformation_manifest_from_audit(
                verified_plan=verified_plan,
                audit_receipt=stamped_audit,
            ),
        )

    return stamped_audit


def _verify_manifest_doc_against_recomputed(
    transformation_manifest: bytes | Mapping[str, Any],
    *,
    recomputed_manifest: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate a supplied transformation manifest against the authoritative recomputed manifest."""
    if isinstance(transformation_manifest, bytes):
        doc: dict[str, Any] = parse_strict_json_bytes(
            transformation_manifest,
            field_name="transformation_manifest",
        )
    elif isinstance(transformation_manifest, Mapping):
        doc = copy.deepcopy(dict(transformation_manifest))
    else:
        raise ValueError(
            f"transformation_manifest must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(transformation_manifest).__name__}."
        )

    assert_no_forged_status_claims(doc, context="transformation_manifest")

    for false_flag in (
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "custodian_enclave_locked",
        "custodian_access_controls_assessed",
    ):
        val = validate_strict_bool(
            doc.get(false_flag),
            field_name=f"transformation_manifest.{false_flag}",
        )
        if val is not False:
            raise ValueError(
                f"transformation_manifest.{false_flag} must be False, got {val!r}."
            )

    for true_flag in (
        "physical_derivative_created",
        "seed_is_public_reproducible_not_secret",
    ):
        val = validate_strict_bool(
            doc.get(true_flag),
            field_name=f"transformation_manifest.{true_flag}",
        )
        if val is not True:
            raise ValueError(
                f"transformation_manifest.{true_flag} must be True, got {val!r}."
            )

    if doc.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"transformation_manifest.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {doc.get('registration_status')!r}."
        )
    if doc.get("selected_identifier") is not None:
        raise ValueError("transformation_manifest.selected_identifier must be None.")
    if doc.get("schema") != RSLEEP_TRANSFORMATION_MANIFEST_SCHEMA:
        raise ValueError(
            f"transformation_manifest.schema must be "
            f"{RSLEEP_TRANSFORMATION_MANIFEST_SCHEMA!r}, got {doc.get('schema')!r}."
        )
    if doc.get("convention_version") != RSLEEP_CONVENTION_VERSION:
        raise ValueError(
            f"transformation_manifest.convention_version must be "
            f"{RSLEEP_CONVENTION_VERSION!r}, got {doc.get('convention_version')!r}."
        )

    declared_manifest_sha = validate_sha256(
        doc.get("transformation_manifest_sha256"),
        field_name="transformation_manifest.transformation_manifest_sha256",
    )
    without_self_sha = {
        k: v for k, v in doc.items() if k != "transformation_manifest_sha256"
    }
    recomputed_self_sha = canonical_json_sha256(without_self_sha)
    if recomputed_self_sha != declared_manifest_sha:
        raise ValueError(
            f"transformation_manifest.transformation_manifest_sha256 mismatch: "
            f"declared {declared_manifest_sha}, recomputed {recomputed_self_sha}."
        )

    if doc.get("parent_already_hygienic") != recomputed_manifest["parent_already_hygienic"]:
        raise ValueError(
            f"transformation_manifest.parent_already_hygienic "
            f"({doc.get('parent_already_hygienic')!r}) does not match actual column "
            f"hygiene ({recomputed_manifest['parent_already_hygienic']!r})."
        )
    if doc != recomputed_manifest:
        raise ValueError(
            "transformation_manifest content does not match authoritative recomputed "
            "manifest from parent, derivative, and control bytes."
        )
    return copy.deepcopy(dict(recomputed_manifest))


def verify_rsleep_transformation_manifest(
    transformation_manifest: bytes | Mapping[str, Any],
    *,
    parent_mtz_bytes: bytes,
    common_analysis_derivative_bytes: bytes,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    expected_parent_mtz_sha256: str | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a ``phenix_stage3_rsleep_transformation_manifest_v1`` against actual MTZ bytes."""
    _reject_extra_kwargs(extra_kwargs, context="verify_rsleep_transformation_manifest")

    if isinstance(transformation_manifest, bytes):
        parsed_doc: dict[str, Any] = parse_strict_json_bytes(
            transformation_manifest,
            field_name="transformation_manifest",
        )
    elif isinstance(transformation_manifest, Mapping):
        parsed_doc = copy.deepcopy(dict(transformation_manifest))
    else:
        raise ValueError(
            f"transformation_manifest must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(transformation_manifest).__name__}."
        )

    assert_no_forged_status_claims(parsed_doc, context="transformation_manifest")

    selectors = parsed_doc.get("input_selectors")
    if plan_receipt is None and isinstance(selectors, Mapping):
        input_labels = selectors.get("input_labels")
        flag_values = selectors.get("flag_values")
        free_value = selectors.get("free_value")
        synthetic_fixture = parsed_doc.get("synthetic_fixture", False)
    else:
        input_labels = None
        flag_values = None
        free_value = None
        synthetic_fixture = None

    audit_receipt = audit_rsleep_mtz_derivative(
        parent_mtz_bytes,
        common_analysis_derivative_bytes,
        hygiene_matched_pre_rsleep_control_bytes,
        plan_receipt=plan_receipt,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
        input_labels=input_labels,
        flag_values=flag_values,
        free_value=free_value,
        synthetic_fixture=synthetic_fixture,
        transformation_manifest=parsed_doc,
    )
    verified_plan = _resolve_verified_plan_for_transform_or_audit(
        parent_mtz_bytes,
        plan_receipt=plan_receipt,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
        input_labels=input_labels,
        flag_values=flag_values,
        free_value=free_value,
        synthetic_fixture=synthetic_fixture,
        context="verify_rsleep_transformation_manifest",
    )
    return _build_rsleep_transformation_manifest_from_audit(
        verified_plan=verified_plan,
        audit_receipt=audit_receipt,
    )


def transform_rsleep_mtz_derivative(
    parent_mtz_bytes: bytes,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    *,
    expected_parent_mtz_sha256: str | None = None,
    input_labels: Sequence[str] | None = None,
    flag_values: set[int] | frozenset[int] | Sequence[int] | None = None,
    free_value: int | None = None,
    synthetic_fixture: bool | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Deterministically materialize ``common_analysis_derivative`` and hygienic control MTZ bytes.

    - Recomputes/verifies ``plan_receipt`` against ``parent_mtz_bytes`` before use (leaving
      ``plan_receipt["physical_derivative_created"] == False`` untouched).
    - Validates complete parent metadata (including ``PROJECT``, ``CRYSTAL``, ``DATASET``,
      ``DCELL``, ``DWAVEL``, ``SORT``, ``VALM NAN``, and serialized extent/trailer boundaries)
      before invoking ``gemmi`` serialization.
    - Applies the internal six-column whitelist ``(H, K, L, selected F, selected SIGF, selected flag)``
      preserving relative parent column order, per-column dataset ownership, dataset metadata,
      and exact surviving 32-bit IEEE-754 integer words, while projecting header ``SORT``
      metadata onto the 6-column output (remapping retained sort keys when substantiated by
      surviving row order, or clearing to ``SORT 0 0 0 0 0`` when a sort key is stripped or
      source row order does not substantiate the declared sort keys).
    - Physically removes only ``sleep_hkls`` from ``common_analysis_derivative_bytes``, keeping
      all other raw rows (retained work, standard free, and excluded/padding rows) in source order.
    - Derives ``parent_already_hygienic`` from actual column stripping: when ``False``,
      materializes mandatory ``hygiene_matched_pre_rsleep_control_bytes`` with identical 6-column
      stripping and all parent rows retained; when ``True``, uses exact ``parent_mtz_bytes``
      as the hygienic control.
    - Runs :func:`audit_rsleep_mtz_derivative` and returns the derivative bytes, control bytes,
      immutable verified ``plan_receipt``, ``audit_receipt``, and result-free
      ``transformation_manifest``.
    """
    _reject_extra_kwargs(extra_kwargs, context="transform_rsleep_mtz_derivative")

    verified_plan = _resolve_verified_plan_for_transform_or_audit(
        parent_mtz_bytes,
        plan_receipt=plan_receipt,
        expected_parent_mtz_sha256=expected_parent_mtz_sha256,
        input_labels=input_labels,
        flag_values=flag_values,
        free_value=free_value,
        synthetic_fixture=synthetic_fixture,
        context="transform_rsleep_mtz_derivative",
    )

    parent_meta = _extract_and_validate_mtz_transform_metadata(
        parent_mtz_bytes,
        role_label="parent",
    )
    selectors = verified_plan["input_selectors"]
    hygiene_summary = _build_column_hygiene_summary(
        parent_meta,
        f_label=str(selectors["f_label"]),
        sigf_label=str(selectors["sigf_label"]),
        flag_label=str(selectors["flag_label"]),
    )
    whitelisted_labels = list(hygiene_summary["whitelisted_column_labels"])
    parent_already_hygienic = bool(hygiene_summary["parent_already_hygienic"])

    sleep_set = {tuple(int(x) for x in hkl) for hkl in verified_plan["sleep_hkls"]}
    deriv_keep_mask = [
        hkl not in sleep_set for hkl in parent_meta["hkls_in_source_order"]
    ]
    common_analysis_derivative_bytes = _materialize_hygienic_mtz_via_gemmi(
        parent_mtz_bytes,
        parent_meta,
        whitelisted_column_labels=whitelisted_labels,
        keep_row_mask=deriv_keep_mask,
        role_label="common_analysis_derivative",
    )

    if parent_already_hygienic:
        hygiene_matched_pre_rsleep_control_bytes = bytes(parent_mtz_bytes)
    else:
        control_keep_mask = [True] * int(parent_meta["nrows"])
        hygiene_matched_pre_rsleep_control_bytes = _materialize_hygienic_mtz_via_gemmi(
            parent_mtz_bytes,
            parent_meta,
            whitelisted_column_labels=whitelisted_labels,
            keep_row_mask=control_keep_mask,
            role_label="hygiene_matched_pre_rsleep_control",
        )

    audit_receipt = audit_rsleep_mtz_derivative(
        parent_mtz_bytes,
        common_analysis_derivative_bytes,
        hygiene_matched_pre_rsleep_control_bytes,
        plan_receipt=verified_plan,
    )
    transformation_manifest = _build_rsleep_transformation_manifest_from_audit(
        verified_plan=verified_plan,
        audit_receipt=audit_receipt,
    )

    result = copy.deepcopy(transformation_manifest)
    result["common_analysis_derivative_bytes"] = common_analysis_derivative_bytes
    result["hygiene_matched_pre_rsleep_control_bytes"] = (
        hygiene_matched_pre_rsleep_control_bytes
    )
    result["plan_receipt"] = copy.deepcopy(verified_plan)
    result["audit_receipt"] = audit_receipt
    result["transformation_manifest"] = transformation_manifest
    return result


# ============================================================================
# Result-free Custodian seal, comparative schedule, packet allowlist/redaction,
# and post-trajectory ordering contract (U09 lines 185-189 / U10 / #1249 / #1432 / #1433)
# ============================================================================

RSLEEP_CUSTODIAN_SEAL_SCHEMA = "phenix_stage3_rsleep_custodian_seal_v1"
RSLEEP_COMPARATIVE_SCHEDULE_SCHEMA = "phenix_stage3_rsleep_comparative_schedule_v1"
RSLEEP_COMPARATIVE_PACKET_SCHEMA = "phenix_stage3_rsleep_comparative_packet_v1"
RSLEEP_COMPARATIVE_PACKET_AUDIT_SCHEMA = (
    "phenix_stage3_rsleep_comparative_packet_audit_v1"
)
RSLEEP_CUSTODY_ORDERING_MANIFEST_SCHEMA = (
    "phenix_stage3_rsleep_custody_ordering_manifest_v1"
)
RSLEEP_CUSTODY_ORDERING_RECEIPT_SCHEMA = (
    "phenix_stage3_rsleep_custody_ordering_receipt_v1"
)

RSLEEP_CUSTODIAN_SEAL_METHOD = "synthetic_hmac_sha256_v1"
RSLEEP_CUSTODIAN_SEAL_HMAC_DOMAIN = "protstruct-stage3-custodian-seal-hmac-v1"
RSLEEP_FAILURE_RECEIPT_HMAC_DOMAIN = "protstruct-stage3-failure-receipt-hmac-v1"
RSLEEP_TRAJECTORY_LOCK_HMAC_DOMAIN = "protstruct-stage3-trajectory-lock-hmac-v1"
RSLEEP_CONTROL_EXECUTION_HMAC_DOMAIN = "protstruct-stage3-enclave-control-hmac-v1"
RSLEEP_EVALUATOR_UNLOCK_HMAC_DOMAIN = "protstruct-stage3-evaluator-unlock-hmac-v1"

RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS: tuple[str, ...] = (
    "1a",
    "1b",
    "3a_derivative",
    "3b-refine-only",
    "3b-plus-readyset",
)
RSLEEP_COMPARATIVE_HUMAN_ARM_IDS: tuple[str, ...] = ("2",)
RSLEEP_COMPARATIVE_ARM_IDS: tuple[str, ...] = (
    "1a",
    "1b",
    "2",
    "3a_derivative",
    "3b-refine-only",
    "3b-plus-readyset",
)
RSLEEP_COMPARATIVE_TRACK_IDS: tuple[str, ...] = (
    "clean_null",
    "perturbation_recovery",
    "parameter_sensitivity",
)
RSLEEP_SCHEDULE_DISPOSITIONS: tuple[str, ...] = (
    "scheduled_active",
    "pending_human_session",
)
RSLEEP_ENCLAVE_CONTROL_TYPES: tuple[str, ...] = (
    "unmodified_parent_arm3a",
    "hygiene_matched_pre_rsleep_control",
)
RSLEEP_COMPARATIVE_PACKET_ALLOWED_ROLES: tuple[str, ...] = (
    "common_analysis_derivative",
    "starting_model",
    "allowed_restraint",
)
RSLEEP_CUSTODY_STAGE_MODES: tuple[str, ...] = (
    "complete_evaluation_ready_for_unlock",
    "staged_computational_execution_human_pending",
)

RSLEEP_CUSTODY_EPISTEMIC_LIMITS_NOTE = (
    "Synthetic Stage 3 custody contract only: (1) the deterministic public partition seed "
    'HMAC-SHA256(key=b"protstruct-rsleep-v1", msg=parent_mtz_sha256_ascii) plus a public '
    "parent MTZ SHA-256 provides deterministic reproducibility, NOT cryptographic confidentiality "
    "against a party possessing or identifying the parent MTZ "
    "(seed_is_public_reproducible_not_secret=True, public_seed_and_parent_hash_confidentiality_claim=False); "
    "(2) a synthetic Python contract and caller-supplied synthetic HMAC key validate manifest, "
    "schedule, packet allowlist, and ordering tamper resistance within the declared synthetic "
    "threat model only and cannot prove OS/hardware enclave isolation or access controls "
    "(custodian_enclave_locked=False, custodian_access_controls_assessed=False); "
    "(3) real key management, access enforcement, and runtime attestation remain unassessed; "
    "(4) an independently supplied expected comparative schedule proves internal ordering only "
    "until reconciled against the full approved study allocation "
    "(full_study_allocation_reconciled=False); and "
    "(5) Stage 2 selector projection digests apply only to bounded structured candidate views "
    "of nonempty Arm 1a/1b controller moves and do not prove whole-packet or raw-log sanitization."
)

_CUSTODY_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_RAW_PDB_ACCESSION_RE = re.compile(r"^[1-9][A-Za-z0-9]{3}\Z")
_FORBIDDEN_BOOL_LIKE_ID_STRINGS: frozenset[str] = frozenset(
    {"true", "false", "null", "none", "yes", "no"}
)
_FORBIDDEN_CUSTODY_PAYLOAD_KEYS: frozenset[str] = frozenset(
    {
        "verified",
        "is_verified",
        "seal_verified",
        "ordering_verified",
        "packet_verified",
        "valid",
        "is_valid",
        "unlock_authorized",
        "hmac_key",
        "synthetic_hmac_key",
        "secret_key",
        "replacement_key",
        "expected_hmac_key",
        "expected_synthetic_hmac_key",
        "replacement_custodian_id",
        "override_custodian_id",
    }
)


def _validate_custody_safe_id(
    value: Any,
    *,
    field_name: str,
    forbid_raw_pdb_accession: bool = False,
) -> str:
    """Validate a strict non-empty identifier (rejecting booleans, whitespace, and boolean literals)."""
    checked = validate_non_empty_str(value, field_name=field_name)
    if _CUSTODY_SAFE_ID_RE.fullmatch(checked) is None:
        raise ValueError(
            f"{field_name} must match {_CUSTODY_SAFE_ID_RE.pattern!r}, got {value!r}."
        )
    if checked.lower() in _FORBIDDEN_BOOL_LIKE_ID_STRINGS:
        raise ValueError(
            f"{field_name} cannot be a boolean/null literal string ({value!r})."
        )
    if forbid_raw_pdb_accession and _RAW_PDB_ACCESSION_RE.fullmatch(checked) is not None:
        raise ValueError(
            f"{field_name} ({value!r}) looks like an unmasked 4-character PDB accession; "
            "comparative/custody target identifiers must use an anonymized target ID."
        )
    return checked


def _validate_synthetic_hmac_key(
    value: Any,
    *,
    field_name: str = "synthetic_hmac_key",
) -> bytes:
    """Validate an explicit caller-supplied synthetic HMAC key (never the public partition seed key)."""
    if not isinstance(value, bytes):
        raise ValueError(
            f"{field_name} must be raw bytes, got {type(value).__name__}."
        )
    if len(value) < 16:
        raise ValueError(
            f"{field_name} must be at least 16 bytes for HMAC-SHA256, got {len(value)} bytes."
        )
    if value == RSLEEP_HMAC_DOMAIN_KEY or RSLEEP_HMAC_DOMAIN_KEY in value:
        raise ValueError(
            f"{field_name} must not reuse the public partition domain constant "
            f"{RSLEEP_HMAC_DOMAIN_KEY_ASCII!r}."
        )
    return bytes(value)


def _assert_no_embedded_keys_or_caller_verdicts(
    obj: Any,
    *,
    context: str,
) -> None:
    """Recursively reject caller-asserted verification booleans or payload-embedded keys."""
    if isinstance(obj, Mapping):
        assert_no_forged_status_claims(obj, context=context)
        for k, v in obj.items():
            if isinstance(k, str) and k.lower() in _FORBIDDEN_CUSTODY_PAYLOAD_KEYS:
                raise ValueError(
                    f"{context} contains forbidden caller verdict or embedded key field {k!r}."
                )
            _assert_no_embedded_keys_or_caller_verdicts(v, context=f"{context}.{k}")
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            _assert_no_embedded_keys_or_caller_verdicts(
                item, context=f"{context}[{idx}]"
            )


def _compute_domain_separated_hmac_hex(
    *,
    domain: str,
    payload: Mapping[str, Any],
    synthetic_hmac_key: bytes,
) -> str:
    """Compute canonical domain-separated HMAC-SHA256 hex digest."""
    key_bytes = _validate_synthetic_hmac_key(synthetic_hmac_key)
    envelope = {
        "domain": validate_non_empty_str(domain, field_name="domain"),
        "payload": payload,
    }
    return hmac.new(
        key_bytes,
        canonical_json_bytes(envelope),
        hashlib.sha256,
    ).hexdigest()


def _normalize_and_validate_allowed_restraints(
    allowed_restraints: Sequence[Mapping[str, Any]] | None,
    *,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None,
    context: str,
) -> tuple[list[dict[str, Any]], str]:
    """Validate and canonicalize allowed restraint specs against actual restraint bytes."""
    if allowed_restraint_bytes_by_id is None:
        restraint_bytes_map: dict[str, bytes] = {}
    elif isinstance(allowed_restraint_bytes_by_id, Mapping):
        restraint_bytes_map = {}
        seen_lower_ids: set[str] = set()
        for raw_rid, raw_bytes in allowed_restraint_bytes_by_id.items():
            rid = _validate_custody_safe_id(
                raw_rid,
                field_name=f"{context}.allowed_restraint_bytes_by_id key",
            )
            if rid.lower() in seen_lower_ids:
                raise ValueError(
                    f"{context}.allowed_restraint_bytes_by_id has duplicate/case-aliased "
                    f"restraint_id {rid!r}."
                )
            seen_lower_ids.add(rid.lower())
            if not isinstance(raw_bytes, bytes) or len(raw_bytes) == 0:
                raise ValueError(
                    f"{context}.allowed_restraint_bytes_by_id[{rid!r}] must be non-empty bytes."
                )
            restraint_bytes_map[rid] = bytes(raw_bytes)
    else:
        raise ValueError(
            f"{context}.allowed_restraint_bytes_by_id must be a mapping or None, "
            f"got {type(allowed_restraint_bytes_by_id).__name__}."
        )

    normalized_entries: list[dict[str, Any]] = []
    if allowed_restraints is None:
        for rid in sorted(restraint_bytes_map):
            raw_b = restraint_bytes_map[rid]
            relpath = validate_portable_relpath(
                f"restraints/{rid}.cif",
                field_name=f"{context}.allowed_restraints[{rid}].relpath",
            )
            normalized_entries.append(
                {
                    "restraint_id": rid,
                    "relpath": relpath,
                    "sha256": sha256_bytes(
                        raw_b,
                        field_name=f"{context}.allowed_restraints[{rid}]",
                    ),
                    "byte_length": len(raw_b),
                }
            )
    else:
        if isinstance(allowed_restraints, (str, bytes, Mapping)) or not isinstance(
            allowed_restraints, Sequence
        ):
            raise ValueError(
                f"{context}.allowed_restraints must be a sequence of mappings."
            )
        seen_ids: set[str] = set()
        seen_ids_lower: set[str] = set()
        seen_relpaths_lower: set[str] = set()
        expected_keys = {"restraint_id", "relpath", "sha256", "byte_length"}
        for idx, item in enumerate(allowed_restraints):
            item_ctx = f"{context}.allowed_restraints[{idx}]"
            if not isinstance(item, Mapping):
                raise ValueError(f"{item_ctx} must be a mapping.")
            if set(item.keys()) != expected_keys:
                raise ValueError(
                    f"{item_ctx} keys must be {sorted(expected_keys)}, "
                    f"got {sorted(item.keys())}."
                )
            rid = _validate_custody_safe_id(
                item["restraint_id"],
                field_name=f"{item_ctx}.restraint_id",
            )
            if rid in seen_ids or rid.lower() in seen_ids_lower:
                raise ValueError(
                    f"{item_ctx}.restraint_id {rid!r} is duplicated or case-aliased."
                )
            seen_ids.add(rid)
            seen_ids_lower.add(rid.lower())
            relpath = validate_portable_relpath(
                item["relpath"],
                field_name=f"{item_ctx}.relpath",
            )
            if relpath.lower() in seen_relpaths_lower:
                raise ValueError(
                    f"{item_ctx}.relpath {relpath!r} is duplicated or case-aliased."
                )
            seen_relpaths_lower.add(relpath.lower())
            declared_sha = validate_sha256(
                item["sha256"],
                field_name=f"{item_ctx}.sha256",
            )
            declared_len = validate_strict_int(
                item["byte_length"],
                field_name=f"{item_ctx}.byte_length",
                min_value=1,
            )
            if rid not in restraint_bytes_map:
                raise ValueError(
                    f"{item_ctx} declares restraint_id {rid!r} missing from "
                    "allowed_restraint_bytes_by_id."
                )
            raw_b = restraint_bytes_map[rid]
            actual_sha = sha256_bytes(raw_b, field_name=f"{item_ctx}.bytes")
            if actual_sha != declared_sha or len(raw_b) != declared_len:
                raise ValueError(
                    f"{item_ctx} byte digest/length mismatch for {rid!r}: "
                    f"declared ({declared_sha}, {declared_len}), "
                    f"actual ({actual_sha}, {len(raw_b)})."
                )
            normalized_entries.append(
                {
                    "restraint_id": rid,
                    "relpath": relpath,
                    "sha256": actual_sha,
                    "byte_length": len(raw_b),
                }
            )
        if set(restraint_bytes_map.keys()) != seen_ids:
            extra_ids = sorted(set(restraint_bytes_map.keys()) - seen_ids)
            raise ValueError(
                f"{context}.allowed_restraint_bytes_by_id contains unreferenced "
                f"restraint IDs: {extra_ids}."
            )

    normalized_entries.sort(key=lambda entry: entry["restraint_id"])
    restraints_digest = canonical_json_sha256({"restraints": normalized_entries})
    return normalized_entries, restraints_digest


def freeze_rsleep_comparative_schedule(
    *,
    schedule_id: str,
    target_id: str,
    entries: Sequence[Mapping[str, Any]],
    synthetic_fixture: bool = True,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Freeze a complete, hash-pinned comparative trajectory schedule for a target (#1432).

    Enforces:
    - Nonempty explicit schedule binding ``trajectory_id``, ``target_id``, ``arm_id``,
      ``track_id``, ``session_id``, and ``scheduled_disposition``
      (``"scheduled_active"`` or ``"pending_human_session"``).
    - ``"pending_human_session"`` is permitted ONLY on ``Arm 2`` (``arm_id == "2"``);
      computational comparative arms (``1a``, ``1b``, ``3a_derivative``,
      ``3b-refine-only``, ``3b-plus-readyset``) must be ``"scheduled_active"``.
    - Complete comparative arm coverage across all 6 comparative arms
      (``RSLEEP_COMPARATIVE_ARM_IDS``) so omitted arms cannot disappear by filtering
      to successes or dropping ``Arm 2``.
    - Every scheduled human session remains in ``all_comparative_lock_barrier_trajectory_ids``.
    """
    _reject_extra_kwargs(extra_kwargs, context="freeze_rsleep_comparative_schedule")

    checked_schedule_id = _validate_custody_safe_id(
        schedule_id,
        field_name="schedule_id",
    )
    checked_target_id = _validate_custody_safe_id(
        target_id,
        field_name="target_id",
        forbid_raw_pdb_accession=True,
    )
    checked_synthetic = validate_strict_bool(
        synthetic_fixture,
        field_name="synthetic_fixture",
    )
    if not checked_synthetic:
        raise ValueError(
            "Stage 3 comparative schedule contract is synthetic-only before Stage 4/5 "
            "custody freeze; synthetic_fixture must be True."
        )

    if (
        isinstance(entries, (str, bytes, Mapping))
        or not isinstance(entries, Sequence)
        or len(entries) == 0
    ):
        raise ValueError("entries must be a non-empty sequence of trajectory mappings.")

    expected_entry_keys = {
        "trajectory_id",
        "target_id",
        "arm_id",
        "track_id",
        "session_id",
        "scheduled_disposition",
    }
    seen_traj_ids: set[str] = set()
    seen_traj_ids_lower: set[str] = set()
    seen_slot_keys: set[tuple[str, str, str, str | None]] = set()
    normalized_entries: list[dict[str, Any]] = []

    for idx, raw_entry in enumerate(entries):
        entry_ctx = f"entries[{idx}]"
        if not isinstance(raw_entry, Mapping):
            raise ValueError(f"{entry_ctx} must be a mapping.")
        _assert_no_embedded_keys_or_caller_verdicts(raw_entry, context=entry_ctx)
        if set(raw_entry.keys()) != expected_entry_keys:
            raise ValueError(
                f"{entry_ctx} keys must be {sorted(expected_entry_keys)}, "
                f"got {sorted(raw_entry.keys())}."
            )
        traj_id = _validate_custody_safe_id(
            raw_entry["trajectory_id"],
            field_name=f"{entry_ctx}.trajectory_id",
        )
        if traj_id in seen_traj_ids or traj_id.lower() in seen_traj_ids_lower:
            raise ValueError(
                f"Duplicate or case-aliased trajectory_id {traj_id!r} in schedule."
            )
        seen_traj_ids.add(traj_id)
        seen_traj_ids_lower.add(traj_id.lower())

        entry_target_id = _validate_custody_safe_id(
            raw_entry["target_id"],
            field_name=f"{entry_ctx}.target_id",
            forbid_raw_pdb_accession=True,
        )
        if entry_target_id != checked_target_id:
            raise ValueError(
                f"{entry_ctx}.target_id ({entry_target_id!r}) must equal schedule "
                f"target_id ({checked_target_id!r})."
            )

        arm_id = validate_non_empty_str(
            raw_entry["arm_id"],
            field_name=f"{entry_ctx}.arm_id",
        )
        if arm_id not in RSLEEP_COMPARATIVE_ARM_IDS:
            raise ValueError(
                f"{entry_ctx}.arm_id must be one of {RSLEEP_COMPARATIVE_ARM_IDS}, "
                f"got {arm_id!r}."
            )

        track_id = validate_non_empty_str(
            raw_entry["track_id"],
            field_name=f"{entry_ctx}.track_id",
        )
        if track_id not in RSLEEP_COMPARATIVE_TRACK_IDS:
            raise ValueError(
                f"{entry_ctx}.track_id must be one of {RSLEEP_COMPARATIVE_TRACK_IDS}, "
                f"got {track_id!r}."
            )

        raw_session_id = raw_entry["session_id"]
        if arm_id in RSLEEP_COMPARATIVE_HUMAN_ARM_IDS:
            if raw_session_id is None:
                raise ValueError(
                    f"{entry_ctx}.session_id is required when arm_id == {arm_id!r}."
                )
            session_id: str | None = _validate_custody_safe_id(
                raw_session_id,
                field_name=f"{entry_ctx}.session_id",
            )
        else:
            if raw_session_id is None:
                session_id = None
            else:
                session_id = _validate_custody_safe_id(
                    raw_session_id,
                    field_name=f"{entry_ctx}.session_id",
                )

        disposition = validate_non_empty_str(
            raw_entry["scheduled_disposition"],
            field_name=f"{entry_ctx}.scheduled_disposition",
        )
        if disposition not in RSLEEP_SCHEDULE_DISPOSITIONS:
            raise ValueError(
                f"{entry_ctx}.scheduled_disposition must be one of "
                f"{RSLEEP_SCHEDULE_DISPOSITIONS}, got {disposition!r}."
            )
        if (
            disposition == "pending_human_session"
            and arm_id not in RSLEEP_COMPARATIVE_HUMAN_ARM_IDS
        ):
            raise ValueError(
                f"{entry_ctx}.scheduled_disposition 'pending_human_session' is allowed "
                f"only for Arm 2 ({RSLEEP_COMPARATIVE_HUMAN_ARM_IDS}), got arm_id={arm_id!r}."
            )

        slot_key = (entry_target_id, track_id, arm_id, session_id)
        if slot_key in seen_slot_keys:
            raise ValueError(
                f"Duplicate scheduled (target_id, track_id, arm_id, session_id) slot "
                f"{slot_key!r} at {entry_ctx}."
            )
        seen_slot_keys.add(slot_key)

        normalized_entries.append(
            {
                "trajectory_id": traj_id,
                "target_id": entry_target_id,
                "arm_id": arm_id,
                "track_id": track_id,
                "session_id": session_id,
                "scheduled_disposition": disposition,
            }
        )

    present_arms = {e["arm_id"] for e in normalized_entries}
    missing_arms = sorted(set(RSLEEP_COMPARATIVE_ARM_IDS) - present_arms)
    if missing_arms:
        raise ValueError(
            "Comparative schedule is missing required comparative arm(s): "
            f"{missing_arms}. Omitted arms cannot disappear by filtering to successes "
            "or omitting Arm 2."
        )

    normalized_entries.sort(key=lambda e: e["trajectory_id"])
    all_traj_ids = [e["trajectory_id"] for e in normalized_entries]
    comp_traj_ids = [
        e["trajectory_id"]
        for e in normalized_entries
        if e["arm_id"] in RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS
    ]
    human_traj_ids = [
        e["trajectory_id"]
        for e in normalized_entries
        if e["arm_id"] in RSLEEP_COMPARATIVE_HUMAN_ARM_IDS
    ]
    active_traj_ids = [
        e["trajectory_id"]
        for e in normalized_entries
        if e["scheduled_disposition"] == "scheduled_active"
    ]
    pending_human_traj_ids = [
        e["trajectory_id"]
        for e in normalized_entries
        if e["scheduled_disposition"] == "pending_human_session"
    ]

    schedule_payload: dict[str, Any] = {
        "schema": RSLEEP_COMPARATIVE_SCHEDULE_SCHEMA,
        "stage3_status": "rsleep_comparative_trajectory_schedule_frozen_synthetic",
        "convention_version": RSLEEP_CONVENTION_VERSION,
        "convention_status": RSLEEP_CONVENTION_STATUS,
        "epistemic_limits_note": RSLEEP_CUSTODY_EPISTEMIC_LIMITS_NOTE,
        "synthetic_fixture": checked_synthetic,
        "schedule_id": checked_schedule_id,
        "target_id": checked_target_id,
        "entries": normalized_entries,
        "scheduled_trajectory_count": len(normalized_entries),
        "computational_trajectory_ids": comp_traj_ids,
        "human_trajectory_ids": human_traj_ids,
        "active_trajectory_ids": active_traj_ids,
        "pending_human_trajectory_ids": pending_human_traj_ids,
        "all_comparative_lock_barrier_trajectory_ids": all_traj_ids,
        "schedule_allocation_completeness_status": (
            "internal_ordering_only_unreconciled_with_full_study_allocation"
        ),
        "full_study_allocation_reconciled": False,
        "custodian_enclave_locked": False,
        "custodian_access_controls_assessed": False,
    }
    stamped = stamp_result_free_receipt(schedule_payload)
    stamped["schedule_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_rsleep_comparative_schedule(
    schedule_doc: bytes | Mapping[str, Any],
    *,
    expected_target_id: str | None = None,
    expected_schedule_sha256: str | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a frozen comparative trajectory schedule receipt."""
    _reject_extra_kwargs(extra_kwargs, context="verify_rsleep_comparative_schedule")

    if isinstance(schedule_doc, bytes):
        doc: dict[str, Any] = parse_strict_json_bytes(
            schedule_doc,
            field_name="schedule_doc",
        )
    elif isinstance(schedule_doc, Mapping):
        doc = copy.deepcopy(dict(schedule_doc))
    else:
        raise ValueError(
            f"schedule_doc must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(schedule_doc).__name__}."
        )

    _assert_no_embedded_keys_or_caller_verdicts(doc, context="schedule_doc")

    if doc.get("schema") != RSLEEP_COMPARATIVE_SCHEDULE_SCHEMA:
        raise ValueError(
            f"schedule_doc.schema must be {RSLEEP_COMPARATIVE_SCHEDULE_SCHEMA!r}, "
            f"got {doc.get('schema')!r}."
        )
    for false_flag in (
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "full_study_allocation_reconciled",
        "custodian_enclave_locked",
        "custodian_access_controls_assessed",
    ):
        val = validate_strict_bool(
            doc.get(false_flag),
            field_name=f"schedule_doc.{false_flag}",
        )
        if val is not False:
            raise ValueError(
                f"schedule_doc.{false_flag} must be False, got {val!r}."
            )
    if doc.get("selected_identifier") is not None:
        raise ValueError("schedule_doc.selected_identifier must be None.")
    if doc.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"schedule_doc.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {doc.get('registration_status')!r}."
        )

    declared_sha = validate_sha256(
        doc.get("schedule_sha256"),
        field_name="schedule_doc.schedule_sha256",
    )
    verify_optional_expected_sha256(
        declared_sha,
        expected_schedule_sha256,
        field_name="schedule_doc.schedule_sha256",
    )

    rebuilt = freeze_rsleep_comparative_schedule(
        schedule_id=doc.get("schedule_id"),  # type: ignore[arg-type]
        target_id=doc.get("target_id"),  # type: ignore[arg-type]
        entries=doc.get("entries"),  # type: ignore[arg-type]
        synthetic_fixture=doc.get("synthetic_fixture", True),  # type: ignore[arg-type]
    )
    if rebuilt["schedule_sha256"] != declared_sha or doc != rebuilt:
        raise ValueError(
            "schedule_doc content or schedule_sha256 does not match authoritative "
            "recomputed comparative schedule."
        )
    if expected_target_id is not None:
        checked_expected_target = _validate_custody_safe_id(
            expected_target_id,
            field_name="expected_target_id",
            forbid_raw_pdb_accession=True,
        )
        if rebuilt["target_id"] != checked_expected_target:
            raise ValueError(
                f"schedule_doc.target_id ({rebuilt['target_id']!r}) does not match "
                f"expected_target_id ({checked_expected_target!r})."
            )
    return rebuilt


def _build_custodian_seal_signed_fields(
    *,
    seal_id: str,
    target_id: str,
    custodian_id: str,
    seal_method: str,
    seal_nonce: str,
    schedule_sha256: str,
    verified_manifest: Mapping[str, Any],
    starting_model_sha256: str,
    starting_model_byte_length: int,
    allowed_restraints: list[dict[str, Any]],
    allowed_restraints_digest_sha256: str,
) -> dict[str, Any]:
    """Assemble the canonical signed payload fields for a Custodian seal."""
    return {
        "schema": RSLEEP_CUSTODIAN_SEAL_SCHEMA,
        "convention_version": RSLEEP_CONVENTION_VERSION,
        "seal_id": seal_id,
        "target_id": target_id,
        "custodian_id": custodian_id,
        "seal_method": seal_method,
        "seal_nonce": seal_nonce,
        "schedule_sha256": schedule_sha256,
        "parent_mtz_sha256": verified_manifest["parent_mtz_sha256"],
        "parent_mtz_byte_length": verified_manifest["parent_mtz_byte_length"],
        "starting_model_sha256": starting_model_sha256,
        "starting_model_byte_length": starting_model_byte_length,
        "allowed_restraints": copy.deepcopy(allowed_restraints),
        "allowed_restraints_digest_sha256": allowed_restraints_digest_sha256,
        "plan_receipt_sha256": verified_manifest["plan_receipt_sha256"],
        "transformation_manifest_sha256": verified_manifest[
            "transformation_manifest_sha256"
        ],
        "audit_receipt_sha256": verified_manifest["audit_receipt_sha256"],
        "common_analysis_derivative_mtz_sha256": verified_manifest[
            "common_analysis_derivative_mtz_sha256"
        ],
        "common_analysis_derivative_mtz_byte_length": verified_manifest[
            "common_analysis_derivative_mtz_byte_length"
        ],
        "parent_already_hygienic": bool(verified_manifest["parent_already_hygienic"]),
        "dedicated_hygiene_control_required": bool(
            verified_manifest["dedicated_hygiene_control_required"]
        ),
        "hygiene_matched_pre_rsleep_control_mtz_sha256": verified_manifest[
            "hygiene_matched_pre_rsleep_control_mtz_sha256"
        ],
        "effective_hygienic_pre_rsleep_reference_mtz_sha256": verified_manifest[
            "effective_hygienic_pre_rsleep_reference_mtz_sha256"
        ],
        "hkl_set_digests": copy.deepcopy(verified_manifest["hkl_set_digests"]),
    }


def _enforce_custodian_seal_semantic_admission(
    *,
    verified_manifest: Mapping[str, Any],
    starting_model_bytes: bytes,
) -> str:
    """Enforce semantic admission on the verified transformation manifest and starting model bytes."""
    if not bool(verified_manifest["synthetic_fixture"]):
        raise ValueError(
            "Stage 3 Custodian seal contract is synthetic-only before Stage 4/5 "
            "custody freeze; transformation_manifest.synthetic_fixture must be True."
        )

    model_sha = sha256_bytes(starting_model_bytes, field_name="starting_model_bytes")
    if len(starting_model_bytes) == 0:
        raise ValueError("starting_model_bytes must be non-empty.")

    mtz_artifact_digests = {
        verified_manifest["parent_mtz_sha256"],
        verified_manifest["common_analysis_derivative_mtz_sha256"],
        verified_manifest["effective_hygienic_pre_rsleep_reference_mtz_sha256"],
    }
    ctrl_sha = verified_manifest.get("hygiene_matched_pre_rsleep_control_mtz_sha256")
    if isinstance(ctrl_sha, str):
        mtz_artifact_digests.add(ctrl_sha)

    if model_sha in mtz_artifact_digests:
        raise ValueError("starting_model_bytes cannot equal any MTZ artifact.")

    return model_sha


def build_rsleep_custodian_seal(
    *,
    seal_id: str,
    target_id: str,
    custodian_id: str,
    seal_nonce: str,
    synthetic_hmac_key: bytes,
    parent_mtz_bytes: bytes,
    common_analysis_derivative_bytes: bytes,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    starting_model_bytes: bytes,
    comparative_schedule: bytes | Mapping[str, Any],
    allowed_restraints: Sequence[Mapping[str, Any]] | None = None,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None = None,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    transformation_manifest: bytes | Mapping[str, Any] | None = None,
    seal_method: str = RSLEEP_CUSTODIAN_SEAL_METHOD,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Bind immutable parent/model/restraint and partition/derivative/control digests to a synthetic Custodian seal."""
    _reject_extra_kwargs(extra_kwargs, context="build_rsleep_custodian_seal")

    checked_seal_id = _validate_custody_safe_id(seal_id, field_name="seal_id")
    checked_target_id = _validate_custody_safe_id(
        target_id,
        field_name="target_id",
        forbid_raw_pdb_accession=True,
    )
    checked_custodian_id = _validate_custody_safe_id(
        custodian_id,
        field_name="custodian_id",
    )
    checked_nonce = _validate_custody_safe_id(seal_nonce, field_name="seal_nonce")
    checked_method = validate_non_empty_str(seal_method, field_name="seal_method")
    if checked_method != RSLEEP_CUSTODIAN_SEAL_METHOD:
        raise ValueError(
            f"Unsupported seal_method {checked_method!r}; only "
            f"{RSLEEP_CUSTODIAN_SEAL_METHOD!r} is supported."
        )
    key_bytes = _validate_synthetic_hmac_key(synthetic_hmac_key)

    verified_schedule = verify_rsleep_comparative_schedule(
        comparative_schedule,
        expected_target_id=checked_target_id,
    )

    if transformation_manifest is not None:
        verified_manifest = verify_rsleep_transformation_manifest(
            transformation_manifest,
            parent_mtz_bytes=parent_mtz_bytes,
            common_analysis_derivative_bytes=common_analysis_derivative_bytes,
            hygiene_matched_pre_rsleep_control_bytes=(
                hygiene_matched_pre_rsleep_control_bytes
            ),
            plan_receipt=plan_receipt,
        )
    else:
        audit_receipt = audit_rsleep_mtz_derivative(
            parent_mtz_bytes,
            common_analysis_derivative_bytes,
            hygiene_matched_pre_rsleep_control_bytes,
            plan_receipt=plan_receipt,
        )
        verified_plan = _resolve_verified_plan_for_transform_or_audit(
            parent_mtz_bytes,
            plan_receipt=plan_receipt,
            expected_parent_mtz_sha256=None,
            input_labels=None,
            flag_values=None,
            free_value=None,
            synthetic_fixture=None,
            context="build_rsleep_custodian_seal",
        )
        verified_manifest = _build_rsleep_transformation_manifest_from_audit(
            verified_plan=verified_plan,
            audit_receipt=audit_receipt,
        )

    model_sha = _enforce_custodian_seal_semantic_admission(
        verified_manifest=verified_manifest,
        starting_model_bytes=starting_model_bytes,
    )

    norm_restraints, restraints_digest = _normalize_and_validate_allowed_restraints(
        allowed_restraints,
        allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
        context="build_rsleep_custodian_seal",
    )

    signed_fields = _build_custodian_seal_signed_fields(
        seal_id=checked_seal_id,
        target_id=checked_target_id,
        custodian_id=checked_custodian_id,
        seal_method=checked_method,
        seal_nonce=checked_nonce,
        schedule_sha256=verified_schedule["schedule_sha256"],
        verified_manifest=verified_manifest,
        starting_model_sha256=model_sha,
        starting_model_byte_length=len(starting_model_bytes),
        allowed_restraints=norm_restraints,
        allowed_restraints_digest_sha256=restraints_digest,
    )
    signature_hex = _compute_domain_separated_hmac_hex(
        domain=RSLEEP_CUSTODIAN_SEAL_HMAC_DOMAIN,
        payload=signed_fields,
        synthetic_hmac_key=key_bytes,
    )

    seal_payload: dict[str, Any] = {
        **signed_fields,
        "stage3_status": "rsleep_custodian_seal_bound_synthetic_not_enclave_locked",
        "convention_status": RSLEEP_CONVENTION_STATUS,
        "epistemic_limits_note": RSLEEP_CUSTODY_EPISTEMIC_LIMITS_NOTE,
        "synthetic_fixture": True,
        "hmac_domain": RSLEEP_CUSTODIAN_SEAL_HMAC_DOMAIN,
        "signature_hmac_sha256": signature_hex,
        "seed_is_public_reproducible_not_secret": True,
        "public_seed_and_parent_hash_confidentiality_claim": False,
        "physical_derivative_created": True,
        "custodian_enclave_locked": False,
        "custodian_access_controls_assessed": False,
        "real_key_management_status": "unassessed",
        "access_enforcement_status": "unassessed",
        "runtime_attestation_status": "unassessed",
    }
    stamped = stamp_result_free_receipt(seal_payload)
    stamped["custodian_seal_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_rsleep_custodian_seal(
    custodian_seal: bytes | Mapping[str, Any],
    *,
    expected_custodian_id: str,
    expected_synthetic_hmac_key: bytes,
    expected_target_id: str | None = None,
    expected_schedule: bytes | Mapping[str, Any] | None = None,
    parent_mtz_bytes: bytes,
    common_analysis_derivative_bytes: bytes,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    starting_model_bytes: bytes,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None = None,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    transformation_manifest: bytes | Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a Custodian seal receipt against independent Custodian identity, HMAC key, and raw artifact bytes."""
    _reject_extra_kwargs(extra_kwargs, context="verify_rsleep_custodian_seal")

    indep_custodian_id = _validate_custody_safe_id(
        expected_custodian_id,
        field_name="expected_custodian_id",
    )
    indep_key = _validate_synthetic_hmac_key(
        expected_synthetic_hmac_key,
        field_name="expected_synthetic_hmac_key",
    )

    if isinstance(custodian_seal, bytes):
        doc: dict[str, Any] = parse_strict_json_bytes(
            custodian_seal,
            field_name="custodian_seal",
        )
    elif isinstance(custodian_seal, Mapping):
        doc = copy.deepcopy(dict(custodian_seal))
    else:
        raise ValueError(
            f"custodian_seal must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(custodian_seal).__name__}."
        )

    _assert_no_embedded_keys_or_caller_verdicts(doc, context="custodian_seal")

    if doc.get("schema") != RSLEEP_CUSTODIAN_SEAL_SCHEMA:
        raise ValueError(
            f"custodian_seal.schema must be {RSLEEP_CUSTODIAN_SEAL_SCHEMA!r}, "
            f"got {doc.get('schema')!r}."
        )
    if doc.get("custodian_id") != indep_custodian_id:
        raise ValueError(
            f"custodian_seal.custodian_id ({doc.get('custodian_id')!r}) does not match "
            f"independent expected_custodian_id ({indep_custodian_id!r}); "
            "payload-selected replacement identities are rejected."
        )
    if doc.get("seal_method") != RSLEEP_CUSTODIAN_SEAL_METHOD:
        raise ValueError(
            f"custodian_seal.seal_method must be {RSLEEP_CUSTODIAN_SEAL_METHOD!r}, "
            f"got {doc.get('seal_method')!r}."
        )
    if doc.get("hmac_domain") != RSLEEP_CUSTODIAN_SEAL_HMAC_DOMAIN:
        raise ValueError(
            f"custodian_seal.hmac_domain must be {RSLEEP_CUSTODIAN_SEAL_HMAC_DOMAIN!r}, "
            f"got {doc.get('hmac_domain')!r}."
        )

    for false_flag in (
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "public_seed_and_parent_hash_confidentiality_claim",
        "custodian_enclave_locked",
        "custodian_access_controls_assessed",
    ):
        val = validate_strict_bool(
            doc.get(false_flag),
            field_name=f"custodian_seal.{false_flag}",
        )
        if val is not False:
            raise ValueError(
                f"custodian_seal.{false_flag} must be False, got {val!r}."
            )
    for true_flag in (
        "synthetic_fixture",
        "seed_is_public_reproducible_not_secret",
        "physical_derivative_created",
    ):
        val = validate_strict_bool(
            doc.get(true_flag),
            field_name=f"custodian_seal.{true_flag}",
        )
        if val is not True:
            raise ValueError(
                f"custodian_seal.{true_flag} must be True, got {val!r}."
            )
    if doc.get("selected_identifier") is not None:
        raise ValueError("custodian_seal.selected_identifier must be None.")
    if doc.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"custodian_seal.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {doc.get('registration_status')!r}."
        )

    declared_seal_sha = validate_sha256(
        doc.get("custodian_seal_sha256"),
        field_name="custodian_seal.custodian_seal_sha256",
    )
    without_self_sha = {k: v for k, v in doc.items() if k != "custodian_seal_sha256"}
    if canonical_json_sha256(without_self_sha) != declared_seal_sha:
        raise ValueError(
            "custodian_seal.custodian_seal_sha256 does not match canonical payload digest."
        )

    claimed_sig = validate_sha256(
        doc.get("signature_hmac_sha256"),
        field_name="custodian_seal.signature_hmac_sha256",
    )

    seal_target_id = _validate_custody_safe_id(
        doc.get("target_id"),
        field_name="custodian_seal.target_id",
        forbid_raw_pdb_accession=True,
    )
    if expected_target_id is not None:
        checked_expected_target = _validate_custody_safe_id(
            expected_target_id,
            field_name="expected_target_id",
            forbid_raw_pdb_accession=True,
        )
        if seal_target_id != checked_expected_target:
            raise ValueError(
                f"custodian_seal.target_id ({seal_target_id!r}) does not match "
                f"expected_target_id ({checked_expected_target!r})."
            )

    declared_schedule_sha = validate_sha256(
        doc.get("schedule_sha256"),
        field_name="custodian_seal.schedule_sha256",
    )
    if expected_schedule is not None:
        verified_sched = verify_rsleep_comparative_schedule(
            expected_schedule,
            expected_target_id=seal_target_id,
            expected_schedule_sha256=declared_schedule_sha,
        )
        schedule_sha = verified_sched["schedule_sha256"]
    else:
        schedule_sha = declared_schedule_sha

    if transformation_manifest is not None:
        verified_manifest = verify_rsleep_transformation_manifest(
            transformation_manifest,
            parent_mtz_bytes=parent_mtz_bytes,
            common_analysis_derivative_bytes=common_analysis_derivative_bytes,
            hygiene_matched_pre_rsleep_control_bytes=(
                hygiene_matched_pre_rsleep_control_bytes
            ),
            plan_receipt=plan_receipt,
        )
    else:
        audit_receipt = audit_rsleep_mtz_derivative(
            parent_mtz_bytes,
            common_analysis_derivative_bytes,
            hygiene_matched_pre_rsleep_control_bytes,
            plan_receipt=plan_receipt,
        )
        verified_plan = _resolve_verified_plan_for_transform_or_audit(
            parent_mtz_bytes,
            plan_receipt=plan_receipt,
            expected_parent_mtz_sha256=None,
            input_labels=None,
            flag_values=None,
            free_value=None,
            synthetic_fixture=None,
            context="verify_rsleep_custodian_seal",
        )
        verified_manifest = _build_rsleep_transformation_manifest_from_audit(
            verified_plan=verified_plan,
            audit_receipt=audit_receipt,
        )

    model_sha = _enforce_custodian_seal_semantic_admission(
        verified_manifest=verified_manifest,
        starting_model_bytes=starting_model_bytes,
    )

    norm_restraints, restraints_digest = _normalize_and_validate_allowed_restraints(
        doc.get("allowed_restraints"),  # type: ignore[arg-type]
        allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
        context="custodian_seal",
    )

    recomputed_signed_fields = _build_custodian_seal_signed_fields(
        seal_id=_validate_custody_safe_id(
            doc.get("seal_id"), field_name="custodian_seal.seal_id"
        ),
        target_id=seal_target_id,
        custodian_id=indep_custodian_id,
        seal_method=RSLEEP_CUSTODIAN_SEAL_METHOD,
        seal_nonce=_validate_custody_safe_id(
            doc.get("seal_nonce"), field_name="custodian_seal.seal_nonce"
        ),
        schedule_sha256=schedule_sha,
        verified_manifest=verified_manifest,
        starting_model_sha256=model_sha,
        starting_model_byte_length=len(starting_model_bytes),
        allowed_restraints=norm_restraints,
        allowed_restraints_digest_sha256=restraints_digest,
    )
    expected_sig = _compute_domain_separated_hmac_hex(
        domain=RSLEEP_CUSTODIAN_SEAL_HMAC_DOMAIN,
        payload=recomputed_signed_fields,
        synthetic_hmac_key=indep_key,
    )
    if not hmac.compare_digest(expected_sig, claimed_sig):
        raise ValueError(
            "custodian_seal HMAC-SHA256 signature verification failed against "
            "independent expected_synthetic_hmac_key and recomputed artifact digests."
        )

    expected_doc: dict[str, Any] = {
        **recomputed_signed_fields,
        "stage3_status": "rsleep_custodian_seal_bound_synthetic_not_enclave_locked",
        "convention_status": RSLEEP_CONVENTION_STATUS,
        "epistemic_limits_note": RSLEEP_CUSTODY_EPISTEMIC_LIMITS_NOTE,
        "synthetic_fixture": True,
        "hmac_domain": RSLEEP_CUSTODIAN_SEAL_HMAC_DOMAIN,
        "signature_hmac_sha256": expected_sig,
        "seed_is_public_reproducible_not_secret": True,
        "public_seed_and_parent_hash_confidentiality_claim": False,
        "physical_derivative_created": True,
        "custodian_enclave_locked": False,
        "custodian_access_controls_assessed": False,
        "real_key_management_status": "unassessed",
        "access_enforcement_status": "unassessed",
        "runtime_attestation_status": "unassessed",
    }
    stamped_expected = stamp_result_free_receipt(expected_doc)
    stamped_expected["custodian_seal_sha256"] = canonical_json_sha256(stamped_expected)
    if doc != stamped_expected:
        raise ValueError(
            "custodian_seal content does not match authoritative recomputed seal."
        )
    return stamped_expected


_RFREE_SCORE_KEY_OR_TOKEN_RE = re.compile(
    r"(?:r[_\-\s]*free|free[_\-\s]*r|test[_\-\s]*r(?:[_\-\s]*(?:value|factor|score))?|"
    r"_refine\.ls_r_factor_r_free|_refine_ls_shell\.r_factor_r_free)",
    re.IGNORECASE,
)
_SAFE_RFREE_PARTITION_FLAG_LABEL_RE = re.compile(
    r"\A(?:r[_\-]?free|free[_\-]?r|test[_\-]?r)[_\-]?(?:flags?|set)\Z",
    re.IGNORECASE,
)
_SAFE_GENERIC_PARTITION_FLAG_LABEL_RE = re.compile(
    r"\A[A-Za-z]+(?:[_\-][A-Za-z]+)*\Z"
)
_RSLEEP_HOLDOUT_KEY_OR_TOKEN_RE = re.compile(
    r"(?:r[_\-\s]*sleep|sleep[_\-\s]*r|sleep[_\-\s]*hkls?|withheld[_\-\s]*sleep|"
    r"sleep[_\-\s]*inventory|protstruct-rsleep-v1|seed_hex|synthetic_hmac_key|"
    r"hmac_key|seal_secret|custodian_key|target_mapping_table)",
    re.IGNORECASE,
)
_IDENTIFYING_METADATA_KEY_RE = re.compile(
    r"(?:pdb[_\-\s]*(?:id|accession|code)|rcsb[_\-\s]*id|wwpdb[_\-\s]*id|"
    r"deposition[_\-\s]*id|entry[_\-\s]*id|author[_\-\s]*name|citation[_\-\s]*doi|"
    r"pubmed[_\-\s]*id|pmid|unmasked[_\-\s]*header)",
    re.IGNORECASE,
)
_PDB_IDENTIFYING_RECORD_PREFIXES: tuple[str, ...] = (
    "HEADER",
    "TITLE ",
    "COMPND",
    "SOURCE",
    "KEYWDS",
    "EXPDTA",
    "AUTHOR",
    "REVDAT",
    "SPRSDE",
    "JRNL  ",
    "DBREF ",
    "DBREF1",
    "DBREF2",
    "SEQADV",
    "OBSLTE",
    "CAVEAT",
    "MDLTYP",
    "SPLIT ",
)
_MMCIF_IDENTIFYING_PREFIXES: tuple[str, ...] = (
    "_entry.id",
    "_database_2.",
    "_struct.title",
    "_struct.pdbx_descriptor",
    "_citation.",
    "_citation_author.",
    "_audit_author.",
    "_entity_src_gen.",
    "_entity_src_nat.",
    "_pdbx_entity_src_syn.",
    "_struct_keywords.",
    "_pdbx_database_status.",
)


def _is_mmcif_identifying_tag(raw_tag: str) -> bool:
    """Return True iff raw_tag matches _MMCIF_IDENTIFYING_PREFIXES or an exact _<category>.entry_id CIF tag (#1433)."""
    tag_low = str(raw_tag).strip().lower()
    if not tag_low.startswith("_"):
        return False
    if any(tag_low.startswith(prefix) for prefix in _MMCIF_IDENTIFYING_PREFIXES):
        return True
    category_part, sep, field_part = tag_low.partition(".")
    return sep == "." and len(category_part) > 1 and field_part == "entry_id"


_REMARK_IDENTIFYING_TOKEN_RE = re.compile(
    r"\b(?:PDB\s*ID|DEPOSITION|RCSB|WWPDB|DOI|PUBMED|PMID|AUTHOR)\b",
    re.IGNORECASE,
)


def _build_supported_key_representations(
    expected_synthetic_hmac_key: bytes,
) -> tuple[bytes, set[str]]:
    """Validate expected_synthetic_hmac_key and derive all supported string representations (#1433)."""
    indep_key = _validate_synthetic_hmac_key(
        expected_synthetic_hmac_key,
        field_name="expected_synthetic_hmac_key",
    )
    b64_std = base64.b64encode(indep_key).decode("ascii")
    b64_url = base64.urlsafe_b64encode(indep_key).decode("ascii")
    secrets: set[str] = {
        RSLEEP_HMAC_DOMAIN_KEY_ASCII,
        indep_key.hex(),
        b64_std,
        b64_std.rstrip("="),
        b64_url,
        b64_url.rstrip("="),
    }
    for encoding in ("utf-8", "latin-1"):
        try:
            decoded = indep_key.decode(encoding)
        except UnicodeDecodeError:
            continue
        if decoded:
            secrets.add(decoded)
        stripped = decoded.strip()
        if len(stripped) >= 8:
            secrets.add(stripped)
    return indep_key, {s for s in secrets if s}


def _build_forbidden_hashes_and_secrets(
    verified_seal: Mapping[str, Any],
    expected_synthetic_hmac_key: bytes,
) -> set[str]:
    """Build the set of forbidden digests, seeds, and supported HMAC key representations (#1433)."""
    _, secrets = _build_supported_key_representations(expected_synthetic_hmac_key)
    secrets.update(
        {
            str(verified_seal["parent_mtz_sha256"]),
            str(verified_seal["hkl_set_digests"]["sleep_hkls_sha256"]),
            str(verified_seal["hkl_set_digests"]["work_hkls_sha256"]),
            derive_rsleep_seed_hex(str(verified_seal["parent_mtz_sha256"])),
        }
    )
    if verified_seal.get("hygiene_matched_pre_rsleep_control_mtz_sha256") is not None:
        secrets.add(
            str(verified_seal["hygiene_matched_pre_rsleep_control_mtz_sha256"])
        )
    return {s for s in secrets if s}


def _preflight_derivative_bytes_before_parse(
    common_analysis_derivative_bytes: Any,
    *,
    expected_synthetic_hmac_key: bytes,
    parent_mtz_bytes: Any,
    hygiene_matched_pre_rsleep_control_bytes: Any,
    custodian_seal: Any,
    plan_receipt: Any,
    transformation_manifest: Any,
) -> bytes:
    """Bounded rejection-only byte preflight before any seal-verification path parses derivative MTZ bytes (#1433).

    Derives supported key representations directly from ``expected_synthetic_hmac_key`` and
    arranges forbidden digest-representation rejection without treating any unverified
    source/seal declarations as authenticated admission evidence. Raises a constant
    no-content ``ValueError`` without chaining parser exceptions.
    """
    indep_key, preparse_secrets = _build_supported_key_representations(
        expected_synthetic_hmac_key
    )
    if not isinstance(
        common_analysis_derivative_bytes, (bytes, bytearray, memoryview)
    ):
        return indep_key
    deriv_b = bytes(common_analysis_derivative_bytes)
    if len(deriv_b) == 0:
        return indep_key

    if (
        isinstance(parent_mtz_bytes, (bytes, bytearray, memoryview))
        and len(parent_mtz_bytes) > 0
    ):
        parent_sha = hashlib.sha256(bytes(parent_mtz_bytes)).hexdigest()
        preparse_secrets.add(parent_sha)
        preparse_secrets.add(derive_rsleep_seed_hex(parent_sha))

    if (
        isinstance(
            hygiene_matched_pre_rsleep_control_bytes,
            (bytes, bytearray, memoryview),
        )
        and len(hygiene_matched_pre_rsleep_control_bytes) > 0
    ):
        preparse_secrets.add(
            hashlib.sha256(
                bytes(hygiene_matched_pre_rsleep_control_bytes)
            ).hexdigest()
        )

    candidate_docs: list[Mapping[str, Any]] = []
    for candidate_source in (custodian_seal, plan_receipt, transformation_manifest):
        doc: Mapping[str, Any] | None = None
        if isinstance(candidate_source, Mapping):
            doc = candidate_source
        elif isinstance(candidate_source, bytes):
            try:
                parsed = parse_strict_json_bytes(
                    candidate_source, field_name="candidate_source"
                )
                if isinstance(parsed, Mapping):
                    doc = parsed
            except ValueError:
                doc = None
        if doc is not None:
            candidate_docs.append(doc)
            for top_key in (
                "parent_mtz_sha256",
                "hygiene_matched_pre_rsleep_control_mtz_sha256",
                "seed_hex",
            ):
                raw_val = doc.get(top_key)
                if isinstance(raw_val, str):
                    try:
                        checked_hex = validate_sha256(raw_val, field_name=top_key)
                    except ValueError:
                        continue
                    preparse_secrets.add(checked_hex)
                    if top_key == "parent_mtz_sha256":
                        preparse_secrets.add(derive_rsleep_seed_hex(checked_hex))
            raw_digests = doc.get("hkl_set_digests")
            if isinstance(raw_digests, Mapping):
                for dig_key in ("sleep_hkls_sha256", "work_hkls_sha256"):
                    raw_dig = raw_digests.get(dig_key)
                    if isinstance(raw_dig, str):
                        try:
                            preparse_secrets.add(
                                validate_sha256(raw_dig, field_name=dig_key)
                            )
                        except ValueError:
                            continue

    if _bytes_contain_forbidden_hash_or_secret(
        deriv_b,
        forbidden_hashes_and_secrets=preparse_secrets,
        forbidden_raw_secret_bytes=(indep_key,),
    ):
        raise ValueError(
            "r_sleep_score_and_holdout_redaction violation in "
            "common_analysis_derivative MTZ: bytes expose sealed "
            "seed/holdout/parent/control digest or Custodian HMAC secret."
        )

    # If any 64-character hex substring appears in deriv_b and parent_mtz_bytes is
    # present, also check authoritative recomputed sleep/work digests from parent_mtz_bytes
    # so tampered digest declarations in unverified inputs cannot mask a leaked digest.
    if (
        isinstance(parent_mtz_bytes, (bytes, bytearray, memoryview))
        and len(parent_mtz_bytes) > 0
        and re.search(rb"[0-9a-fA-F]{64}", deriv_b) is not None
    ):
        recomputed_digests: set[str] = set()
        for doc in candidate_docs:
            selectors = doc.get("input_selectors")
            if isinstance(selectors, Mapping):
                raw_labels = selectors.get("input_labels")
                if not isinstance(raw_labels, Sequence) or isinstance(
                    raw_labels, (str, bytes)
                ):
                    f_lbl = selectors.get("f_label")
                    sigf_lbl = selectors.get("sigf_label")
                    flag_lbl = selectors.get("flag_label")
                    if (
                        isinstance(f_lbl, str)
                        and isinstance(sigf_lbl, str)
                        and isinstance(flag_lbl, str)
                    ):
                        raw_labels = (f_lbl, sigf_lbl, flag_lbl)
                raw_flags = selectors.get("flag_values")
                raw_free = selectors.get("free_value")
                try:
                    recomputed_plan = plan_rsleep_partition(
                        bytes(parent_mtz_bytes),
                        expected_parent_mtz_sha256=parent_sha,
                        input_labels=raw_labels,  # type: ignore[arg-type]
                        flag_values=raw_flags,  # type: ignore[arg-type]
                        free_value=raw_free,  # type: ignore[arg-type]
                        synthetic_fixture=bool(doc.get("synthetic_fixture", True)),
                    )
                except ValueError:
                    continue
                hkl_digs = recomputed_plan.get("hkl_set_digests")
                if isinstance(hkl_digs, Mapping):
                    for dig_key in ("sleep_hkls_sha256", "work_hkls_sha256"):
                        val = hkl_digs.get(dig_key)
                        if isinstance(val, str) and val:
                            recomputed_digests.add(val)
                break
        if recomputed_digests and _bytes_contain_forbidden_hash_or_secret(
            deriv_b,
            forbidden_hashes_and_secrets=recomputed_digests,
            forbidden_raw_secret_bytes=(),
        ):
            raise ValueError(
                "r_sleep_score_and_holdout_redaction violation in "
                "common_analysis_derivative MTZ: bytes expose sealed "
                "seed/holdout/parent/control digest or Custodian HMAC secret."
            )

    return indep_key


def _contains_forbidden_hash_or_secret(
    text: str,
    forbidden_hashes_and_secrets: set[str],
) -> bool:
    """Return True iff text contains any forbidden digest, seed, or supported secret representation."""
    low_text = text.lower()
    return any(
        secret_val and secret_val.lower() in low_text
        for secret_val in forbidden_hashes_and_secrets
    )


def _bytes_contain_forbidden_hash_or_secret(
    raw_bytes: bytes,
    *,
    forbidden_hashes_and_secrets: set[str],
    forbidden_raw_secret_bytes: Sequence[bytes] = (),
) -> bool:
    """Return True iff raw_bytes or its UTF-8/Latin-1 text contains any forbidden digest/secret."""
    for secret_b in forbidden_raw_secret_bytes:
        if secret_b and secret_b in raw_bytes:
            return True
    for encoding in ("utf-8", "latin-1"):
        try:
            decoded = raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
        if _contains_forbidden_hash_or_secret(decoded, forbidden_hashes_and_secrets):
            return True
    return False


def _preflight_packet_structure_and_known_secrets(
    obj: Any,
    *,
    path: str,
    forbidden_hashes_and_secrets: set[str],
    forbidden_raw_secret_bytes: Sequence[bytes] = (),
    artifact_entry_path: str | None = None,
) -> None:
    """Bounded no-echo secret and strict-JSON type preflight across all parsed packet keys/values (#1433)."""
    if isinstance(obj, Mapping):
        for raw_k, raw_v in obj.items():
            if isinstance(raw_k, (bytes, bytearray, memoryview)):
                k_bytes = bytes(raw_k)
                if _bytes_contain_forbidden_hash_or_secret(
                    k_bytes,
                    forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
                    forbidden_raw_secret_bytes=forbidden_raw_secret_bytes,
                ):
                    raise ValueError(
                        f"r_sleep_score_and_holdout_redaction violation at {path} (mapping key): "
                        "raw bytes mapping key exposes sealed seed/holdout/parent/control digest "
                        "or Custodian HMAC secret."
                    )
                raise ValueError(
                    f"{path} contains unsupported non-JSON mapping key type "
                    f"{type(raw_k).__name__}; comparative packet keys must be str."
                )
            if not isinstance(raw_k, str):
                raise ValueError(
                    f"{path} contains unsupported non-JSON mapping key type "
                    f"{type(raw_k).__name__}; comparative packet keys must be str."
                )
            if _contains_forbidden_hash_or_secret(
                raw_k, forbidden_hashes_and_secrets
            ):
                if artifact_entry_path is not None:
                    raise ValueError(
                        f"r_sleep_score_and_holdout_redaction violation at {artifact_entry_path}: "
                        "artifact entry exposes sealed seed/holdout/parent/control digest "
                        "or Custodian HMAC secret."
                    )
                raise ValueError(
                    f"r_sleep_score_and_holdout_redaction violation at {path} (mapping key): "
                    "mapping key exposes sealed seed/holdout/parent/control digest or "
                    "Custodian HMAC secret."
                )
            if not raw_k or raw_k != raw_k.strip() or "\x00" in raw_k:
                raise ValueError(
                    f"{path} contains an empty, whitespace-padded, or NUL-containing mapping key."
                )
            child_path = f"{path}.{raw_k}"
            _preflight_packet_structure_and_known_secrets(
                raw_v,
                path=child_path,
                forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
                forbidden_raw_secret_bytes=forbidden_raw_secret_bytes,
                artifact_entry_path=artifact_entry_path,
            )
    elif isinstance(obj, (bytes, bytearray, memoryview)):
        v_bytes = bytes(obj)
        if _bytes_contain_forbidden_hash_or_secret(
            v_bytes,
            forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
            forbidden_raw_secret_bytes=forbidden_raw_secret_bytes,
        ):
            if artifact_entry_path is not None:
                raise ValueError(
                    f"r_sleep_score_and_holdout_redaction violation at {artifact_entry_path}: "
                    "artifact entry exposes sealed seed/holdout/parent/control digest "
                    "or Custodian HMAC secret."
                )
            raise ValueError(
                f"r_sleep_score_and_holdout_redaction violation at {path}: "
                "raw bytes value exposes sealed seed/holdout/parent/control digest or "
                "Custodian HMAC secret."
            )
        raise ValueError(
            f"{path} has unsupported non-JSON value type {type(obj).__name__}; "
            "comparative packet fields must be strict JSON types."
        )
    elif isinstance(obj, str):
        if _contains_forbidden_hash_or_secret(obj, forbidden_hashes_and_secrets):
            if artifact_entry_path is not None:
                raise ValueError(
                    f"r_sleep_score_and_holdout_redaction violation at {artifact_entry_path}: "
                    "artifact entry exposes sealed seed/holdout/parent/control digest "
                    "or Custodian HMAC secret."
                )
            raise ValueError(
                f"r_sleep_score_and_holdout_redaction violation at {path}: "
                "string value exposes sealed seed/holdout/parent/control digest or "
                "Custodian HMAC secret."
            )
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            item_path = f"{path}[{idx}]"
            next_art_path = (
                item_path if path == "packet.artifacts" else artifact_entry_path
            )
            _preflight_packet_structure_and_known_secrets(
                item,
                path=item_path,
                forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
                forbidden_raw_secret_bytes=forbidden_raw_secret_bytes,
                artifact_entry_path=next_art_path,
            )
    elif obj is None or isinstance(obj, bool):
        return
    elif isinstance(obj, (int, float)):
        if isinstance(obj, float) and not math.isfinite(obj):
            raise ValueError(
                f"{path} must be a finite JSON number (NaN/Infinity forbidden)."
            )
        try:
            num_json_bytes = json.dumps(obj, allow_nan=False).encode("utf-8")
        except (ValueError, OverflowError):
            raise ValueError(
                f"{path} numeric value cannot be serialized as strict JSON."
            ) from None
        if _bytes_contain_forbidden_hash_or_secret(
            num_json_bytes,
            forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
            forbidden_raw_secret_bytes=forbidden_raw_secret_bytes,
        ):
            if artifact_entry_path is not None:
                raise ValueError(
                    f"r_sleep_score_and_holdout_redaction violation at {artifact_entry_path}: "
                    "artifact entry exposes sealed seed/holdout/parent/control digest "
                    "or Custodian HMAC secret."
                ) from None
            raise ValueError(
                f"r_sleep_score_and_holdout_redaction violation at {path}: "
                "numeric value exposes sealed seed/holdout/parent/control digest or "
                "Custodian HMAC secret."
            ) from None
    else:
        raise ValueError(
            f"{path} has unsupported non-JSON value type {type(obj).__name__}; "
            "comparative packet fields must be strict JSON types."
        )


def _resolve_admitted_flag_column_card(
    deriv_meta: Mapping[str, Any],
    *,
    parent_mtz_bytes: bytes,
    plan_receipt: bytes | Mapping[str, Any] | None,
    transformation_manifest: bytes | Mapping[str, Any] | None,
) -> str:
    """Resolve the verified partition flag COLUMN header card by admitted column identity (#1476)."""
    flag_label: str | None = None
    if plan_receipt is not None:
        plan_doc = (
            parse_strict_json_bytes(plan_receipt, field_name="plan_receipt")
            if isinstance(plan_receipt, bytes)
            else plan_receipt
        )
        if isinstance(plan_doc, Mapping) and isinstance(
            plan_doc.get("input_selectors"), Mapping
        ):
            raw_lbl = plan_doc["input_selectors"].get("flag_label")
            if isinstance(raw_lbl, str) and raw_lbl:
                flag_label = raw_lbl
    if flag_label is None and transformation_manifest is not None:
        man_doc = (
            parse_strict_json_bytes(
                transformation_manifest,
                field_name="transformation_manifest",
            )
            if isinstance(transformation_manifest, bytes)
            else transformation_manifest
        )
        if isinstance(man_doc, Mapping) and isinstance(
            man_doc.get("input_selectors"), Mapping
        ):
            raw_lbl = man_doc["input_selectors"].get("flag_label")
            if isinstance(raw_lbl, str) and raw_lbl:
                flag_label = raw_lbl
    if flag_label is None:
        raise ValueError(
            "Unable to resolve verified partition flag_label from plan_receipt "
            "or transformation_manifest."
        )

    parent_meta = _extract_and_validate_mtz_transform_metadata(
        parent_mtz_bytes,
        role_label="parent",
    )
    parent_flag_col = parent_meta["column_by_label"].get(flag_label)
    deriv_flag_col = deriv_meta["column_by_label"].get(flag_label)
    if parent_flag_col is None or deriv_flag_col is None:
        raise ValueError(
            f"Verified partition flag column {flag_label!r} is missing from "
            "parent or derivative MTZ metadata."
        )
    if (
        str(deriv_flag_col["label"]) != flag_label
        or str(deriv_flag_col["type"]) != "I"
        or str(deriv_flag_col["type"]) != str(parent_flag_col["type"])
        or int(deriv_flag_col["dataset_id"]) != int(parent_flag_col["dataset_id"])
    ):
        raise ValueError(
            f"Derivative MTZ flag column {flag_label!r} identity "
            f"({deriv_flag_col.get('type')!r}, dataset_id={deriv_flag_col.get('dataset_id')!r}) "
            f"does not match verified parent flag column identity "
            f"({parent_flag_col.get('type')!r}, dataset_id={parent_flag_col.get('dataset_id')!r})."
        )
    return str(deriv_flag_col["raw_card"])


def _is_safe_partition_flag_label(flag_label: str) -> bool:
    """Return True iff flag_label is a safe non-score-bearing partition flag column identifier (#1433)."""
    if not _SAFE_GENERIC_PARTITION_FLAG_LABEL_RE.fullmatch(flag_label):
        return False
    if _RFREE_SCORE_KEY_OR_TOKEN_RE.search(flag_label) is not None:
        return _SAFE_RFREE_PARTITION_FLAG_LABEL_RE.fullmatch(flag_label) is not None
    return True


def _is_safe_partition_flag_column_card(flag_col_card: str) -> bool:
    """Return True iff the admitted partition flag COLUMN card carries a safe flag identifier (#1433)."""
    parts = flag_col_card.split()
    if len(parts) != 6 or parts[0] != "COLUMN" or parts[2] != "I":
        return False
    return _is_safe_partition_flag_label(parts[1])


def _scan_object_for_separate_redaction_obligations(
    obj: Any,
    *,
    path: str,
    forbidden_hashes_and_secrets: set[str],
    forbidden_accessions_upper: set[str],
) -> None:
    """Scan a JSON-like structure and enforce the three separate redaction obligations (#1433)."""
    if isinstance(obj, Mapping):
        for k, v in obj.items():
            key_str = str(k)
            if _contains_forbidden_hash_or_secret(
                key_str, forbidden_hashes_and_secrets
            ):
                raise ValueError(
                    f"r_sleep_score_and_holdout_redaction violation at {path} (mapping key): "
                    "mapping key exposes sealed seed/holdout/parent/control digest or "
                    "Custodian HMAC secret."
                )
            key_path = f"{path}.{key_str}"
            if _RFREE_SCORE_KEY_OR_TOKEN_RE.search(key_str) is not None:
                raise ValueError(
                    f"standard_r_free_score_redaction violation at {key_path}: "
                    f"forbidden R_free score key {key_str!r}."
                )
            if _RSLEEP_HOLDOUT_KEY_OR_TOKEN_RE.search(key_str) is not None:
                raise ValueError(
                    f"r_sleep_score_and_holdout_redaction violation at {key_path}: "
                    f"forbidden R_sleep/holdout/secret key {key_str!r}."
                )
            if _IDENTIFYING_METADATA_KEY_RE.search(key_str) is not None:
                raise ValueError(
                    f"identifying_pdb_and_header_masking violation at {key_path}: "
                    f"forbidden identifying metadata key {key_str!r}."
                )
            for acc in forbidden_accessions_upper:
                if re.search(
                    rf"(?<![A-Za-z0-9]){re.escape(acc)}(?![A-Za-z0-9])",
                    key_str.upper(),
                ):
                    raise ValueError(
                        f"identifying_pdb_and_header_masking violation at {key_path}: "
                        f"mapping key {key_str!r} exposes forbidden PDB accession {acc!r}."
                    )
            _scan_object_for_separate_redaction_obligations(
                v,
                path=key_path,
                forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
                forbidden_accessions_upper=forbidden_accessions_upper,
            )
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            _scan_object_for_separate_redaction_obligations(
                item,
                path=f"{path}[{idx}]",
                forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
                forbidden_accessions_upper=forbidden_accessions_upper,
            )
    elif isinstance(obj, str):
        if _contains_forbidden_hash_or_secret(obj, forbidden_hashes_and_secrets):
            raise ValueError(
                f"r_sleep_score_and_holdout_redaction violation at {path}: "
                "string value exposes sealed seed/holdout/parent/control digest or "
                "Custodian HMAC secret."
            )
        if _RFREE_SCORE_KEY_OR_TOKEN_RE.search(obj) is not None:
            raise ValueError(
                f"standard_r_free_score_redaction violation at {path}: "
                f"string value {obj!r} contains a standard R_free token."
            )
        if _RSLEEP_HOLDOUT_KEY_OR_TOKEN_RE.search(obj) is not None:
            raise ValueError(
                f"r_sleep_score_and_holdout_redaction violation at {path}: "
                f"string value {obj!r} contains an R_sleep/holdout/secret token."
            )
        if _IDENTIFYING_METADATA_KEY_RE.search(obj) is not None:
            raise ValueError(
                f"identifying_pdb_and_header_masking violation at {path}: "
                f"string value {obj!r} contains an identifying header/accession token."
            )
        for acc in forbidden_accessions_upper:
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(acc)}(?![A-Za-z0-9])", obj.upper()):
                raise ValueError(
                    f"identifying_pdb_and_header_masking violation at {path}: "
                    f"string value {obj!r} exposes forbidden PDB accession {acc!r}."
                )


def _inspect_cif_block_for_identifying_tags(
    block: gemmi.cif.Block,
    *,
    role: str,
    relpath: str,
    is_save_frame: bool = False,
) -> tuple[bool, bool]:
    """Inspect a parsed gemmi.cif.Block (data_ block or save_ frame) for identifying tags and atom records (#1433).

    Uses ``gemmi.cif`` parser/token semantics so actual CIF tags (in tag-value pairs,
    ``loop_`` headers, and nested ``save_`` frames) and ``data_`` / ``save_`` block
    names are checked independently of physical line layout, while harmless quoted
    string values (``'...'``, ``"..."``, ``;...;``) and ``#`` comments are not
    misclassified as CIF tags.

    Returns ``(has_any_cif_tag, has_cif_atoms)``.
    """
    block_name = str(block.name).strip()
    if _RAW_PDB_ACCESSION_RE.fullmatch(block_name) is not None:
        header_kind = "save_ frame" if is_save_frame else "data_ block"
        raise ValueError(
            f"identifying_pdb_and_header_masking violation in {role} ({relpath!r}): "
            f"mmCIF {header_kind} header exposes 4-character PDB accession ({block_name!r})."
        )

    has_any_cif_tag = False
    has_cif_atoms = False
    for item in block:
        line_no = getattr(item, "line_number", None)
        loc = (
            f"{role} ({relpath!r}) line {line_no}"
            if isinstance(line_no, int) and line_no > 0
            else f"{role} ({relpath!r})"
        )
        pair = item.pair
        if pair is not None:
            has_any_cif_tag = True
            tag = str(pair[0])
            tag_low = tag.strip().lower()
            if tag_low.startswith("_atom_site."):
                has_cif_atoms = True
            if _is_mmcif_identifying_tag(tag):
                raise ValueError(
                    f"identifying_pdb_and_header_masking violation in {loc}: "
                    f"unmasked mmCIF identifying category/tag ({tag!r})."
                )
        loop = item.loop
        if loop is not None:
            for raw_tag in loop.tags:
                has_any_cif_tag = True
                tag = str(raw_tag)
                tag_low = tag.strip().lower()
                if tag_low.startswith("_atom_site."):
                    has_cif_atoms = True
                if _is_mmcif_identifying_tag(tag):
                    raise ValueError(
                        f"identifying_pdb_and_header_masking violation in {loc}: "
                        f"unmasked mmCIF identifying category/tag ({tag!r})."
                    )
        frame = item.frame
        if frame is not None:
            frame_has_tag, frame_has_atoms = _inspect_cif_block_for_identifying_tags(
                frame,
                role=role,
                relpath=relpath,
                is_save_frame=True,
            )
            if frame_has_tag:
                has_any_cif_tag = True
            if frame_has_atoms:
                has_cif_atoms = True
    return has_any_cif_tag, has_cif_atoms


def _inspect_text_artifact_for_separate_redaction_obligations(
    raw_bytes: bytes,
    *,
    role: str,
    relpath: str,
    require_coordinate_atoms: bool,
    forbidden_hashes_and_secrets: set[str],
    forbidden_accessions_upper: set[str],
    forbidden_raw_secret_bytes: Sequence[bytes] = (),
) -> None:
    """Inspect starting_model or allowed_restraint UTF-8 text bytes for #1433 obligations.

    CIF/mmCIF support boundary (#1433):
    - Known-secret/digest preflight and no-echo checks run across raw bytes, full decoded
      UTF-8 text, and each line before any CIF parsing.
    - CIF/mmCIF artifacts are parsed with ``gemmi.cif.read_string`` so actual CIF tags
      (whether at line start, inline after ``loop_``, in multi-pair same-line records,
      or inside ``save_`` frames) and ``data_`` / ``save_`` block headers are checked
      via ``_is_mmcif_identifying_tag`` (``_MMCIF_IDENTIFYING_PREFIXES`` plus exact
      ``_<category>.entry_id`` deposition-identifier tags) and 4-character PDB accessions
      independently of physical line wrapping, while harmless quoted values (``'...'``,
      ``"..."``, ``;...;``) and ``#`` comments are not treated as CIF tags.
    - Non-PDB / restraint / ``.cif`` / ``.mmcif`` artifacts that are not valid CIF
      documents parseable by ``gemmi.cif`` are rejected explicitly after token-level
      identifying-tag checks.
    """
    if b"\x00" in raw_bytes:
        raise ValueError(f"{role} ({relpath!r}) contains NUL bytes.")
    for secret_b in forbidden_raw_secret_bytes:
        if secret_b and secret_b in raw_bytes:
            raise ValueError(
                f"r_sleep_score_and_holdout_redaction violation in {role} ({relpath!r}): "
                "artifact bytes expose sealed Custodian HMAC secret."
            )
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        if _bytes_contain_forbidden_hash_or_secret(
            raw_bytes,
            forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
            forbidden_raw_secret_bytes=forbidden_raw_secret_bytes,
        ):
            raise ValueError(
                f"r_sleep_score_and_holdout_redaction violation in {role} ({relpath!r}): "
                "artifact bytes expose sealed seed/holdout/parent/control digest or "
                "Custodian HMAC secret."
            ) from None
        raise ValueError(
            f"{role} ({relpath!r}) must be valid UTF-8 text: {exc}."
        ) from exc

    # Check complete decoded UTF-8 text before splitlines() so declared Latin-1
    # key representations containing newlines are caught across line boundaries (#1433).
    if _contains_forbidden_hash_or_secret(text, forbidden_hashes_and_secrets):
        raise ValueError(
            f"r_sleep_score_and_holdout_redaction violation in {role} ({relpath!r}): "
            "artifact text exposes sealed seed/holdout/parent/control digest or "
            "Custodian HMAC secret."
        )

    lines = text.splitlines()
    if not lines:
        raise ValueError(f"{role} ({relpath!r}) must not be empty.")

    has_pdb_atoms = False
    for line_no, line in enumerate(lines, start=1):
        loc = f"{role} ({relpath!r}) line {line_no}"
        if line.startswith(("ATOM  ", "HETATM")):
            has_pdb_atoms = True

        # Check forbidden digests and Custodian HMAC secret representations first (no echo)
        if _contains_forbidden_hash_or_secret(line, forbidden_hashes_and_secrets):
            raise ValueError(
                f"r_sleep_score_and_holdout_redaction violation in {loc}: "
                "line exposes sealed seed/holdout/parent/control digest or "
                "Custodian HMAC secret."
            )

        # Obligation 1: Standard R_free score redaction
        if _RFREE_SCORE_KEY_OR_TOKEN_RE.search(line) is not None:
            raise ValueError(
                f"standard_r_free_score_redaction violation in {loc}: "
                f"line exposes a standard R_free score or token ({line.strip()!r})."
            )

        # Obligation 2: Sealed R_sleep score & holdout inventory/secret redaction
        if _RSLEEP_HOLDOUT_KEY_OR_TOKEN_RE.search(line) is not None:
            raise ValueError(
                f"r_sleep_score_and_holdout_redaction violation in {loc}: "
                f"line exposes an R_sleep score/holdout/secret token ({line.strip()!r})."
            )

        # Obligation 3: Identifying PDB / header masking
        upper_line = line.upper()
        if any(upper_line.startswith(prefix) for prefix in _PDB_IDENTIFYING_RECORD_PREFIXES):
            raise ValueError(
                f"identifying_pdb_and_header_masking violation in {loc}: "
                f"unmasked PDB identifying header record ({line[:6].strip()!r})."
            )
        if upper_line.startswith("REMARK") and (
            _REMARK_IDENTIFYING_TOKEN_RE.search(line) is not None
        ):
            raise ValueError(
                f"identifying_pdb_and_header_masking violation in {loc}: "
                f"REMARK line contains identifying deposition/author/DOI metadata ({line.strip()!r})."
            )
        for acc in forbidden_accessions_upper:
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(acc)}(?![A-Za-z0-9])", upper_line):
                raise ValueError(
                    f"identifying_pdb_and_header_masking violation in {loc}: "
                    f"line exposes forbidden PDB accession {acc!r}."
                )

    cif_doc: gemmi.cif.Document | None = None
    try:
        parsed_cif = gemmi.cif.read_string(text)
        if len(parsed_cif) > 0:
            cif_doc = parsed_cif
    except (ValueError, RuntimeError):
        cif_doc = None

    if cif_doc is not None:
        has_any_cif_tag = False
        has_cif_atoms = False
        for block in cif_doc:
            block_has_tag, block_has_atoms = _inspect_cif_block_for_identifying_tags(
                block,
                role=role,
                relpath=relpath,
            )
            if block_has_tag:
                has_any_cif_tag = True
            if block_has_atoms:
                has_cif_atoms = True
        if not has_any_cif_tag:
            raise ValueError(
                f"{role} ({relpath!r}) CIF document must contain at least one tag/loop item."
            )
        if require_coordinate_atoms and not has_cif_atoms:
            raise ValueError(
                f"starting_model ({relpath!r}) must contain coordinate atom records "
                "(ATOM/HETATM or _atom_site.*)."
            )
        return

    for line_no, line in enumerate(lines, start=1):
        loc = f"{role} ({relpath!r}) line {line_no}"
        code_part = line.split("#", 1)[0]
        for tok in code_part.split():
            tok_low = tok.lower()
            if _is_mmcif_identifying_tag(tok):
                raise ValueError(
                    f"identifying_pdb_and_header_masking violation in {loc}: "
                    f"unmasked mmCIF identifying category/tag ({tok!r})."
                )
            if tok_low.startswith("data_"):
                block_name = tok[5:].strip()
                if _RAW_PDB_ACCESSION_RE.fullmatch(block_name) is not None:
                    raise ValueError(
                        f"identifying_pdb_and_header_masking violation in {loc}: "
                        f"mmCIF data_ block header exposes 4-character PDB accession ({block_name!r})."
                    )
            if tok_low.startswith("save_"):
                frame_name = tok[5:].strip()
                if _RAW_PDB_ACCESSION_RE.fullmatch(frame_name) is not None:
                    raise ValueError(
                        f"identifying_pdb_and_header_masking violation in {loc}: "
                        f"mmCIF save_ frame header exposes 4-character PDB accession ({frame_name!r})."
                    )

    if not require_coordinate_atoms or relpath.lower().endswith((".cif", ".mmcif")):
        raise ValueError(
            f"{role} ({relpath!r}) must be a valid CIF document parseable by gemmi.cif."
        )
    if require_coordinate_atoms and not has_pdb_atoms:
        raise ValueError(
            f"starting_model ({relpath!r}) must contain coordinate atom records "
            "(ATOM/HETATM or _atom_site.*)."
        )


def audit_rsleep_comparative_packet(
    packet: bytes | Mapping[str, Any],
    *,
    artifact_bytes_by_relpath: Mapping[str, bytes],
    custodian_seal: bytes | Mapping[str, Any],
    expected_custodian_id: str,
    expected_synthetic_hmac_key: bytes,
    expected_schedule: bytes | Mapping[str, Any] | None = None,
    parent_mtz_bytes: bytes,
    common_analysis_derivative_bytes: bytes,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    starting_model_bytes: bytes,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None = None,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    transformation_manifest: bytes | Mapping[str, Any] | None = None,
    readout_contract: Mapping[str, Any] | None = None,
    forbidden_pdb_accessions: Sequence[str] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Audit a comparative arm input packet against the allowlist and three separate redaction obligations (#1433).

    Enforces:
    1. Allowlist of artifact roles: ONLY ``common_analysis_derivative`` (exactly 1),
       ``starting_model`` (exactly 1), and ``allowed_restraint`` (matching the Custodian seal).
       Parent MTZ bytes, ``hygiene_matched_pre_rsleep_control`` bytes, ``R_sleep`` inventories,
       mapping tables, and seal secrets are rejected.
    2. Role-bound artifact hashes verified against actual inspected bytes in
       ``artifact_bytes_by_relpath``; nested/path aliases and uninspected files are rejected.
    3. Three separate redaction/masking obligations (#1433):
       - ``standard_r_free_score_redaction``
       - ``r_sleep_score_and_holdout_redaction``
       - ``identifying_pdb_and_header_masking``
       enforced even when a leaked value/identifier does not expose sealed ``R_sleep`` membership.
    4. Explicit epistemic boundary: unsupported raw-byte semantic de-identification is recorded
       as ``"unassessed_not_proven_from_hashes"``, and Stage 2 selector projection is scoped to
       its bounded structured candidate view only.
    5. Source-packet and readout-contract identity binding (#1520): after all preflight,
       redaction, structural, and whole-receipt output (excluding only top-level fixed
       ``epistemic_limits_note``) serialized-byte checks succeed, binds
       ``comparative_packet_sha256`` (``canonical_json_sha256(doc)`` over the complete
       validated input packet), ``packet_metadata_present``, ``packet_metadata``,
       ``packet_metadata_sha256`` (``canonical_json_sha256({"packet_metadata": doc["packet_metadata"]})``
       when present, else ``None``), ``validated_public_selection_views``,
       ``public_selection_views_sha256``, ``readout_contract_applicable``,
       ``readout_contract_status``, ``validated_readout_contract``, and
       ``readout_contract_sha256`` into the receipt before computing and scanning
       ``comparative_packet_audit_sha256``.
    """
    _reject_extra_kwargs(extra_kwargs, context="audit_rsleep_comparative_packet")

    if expected_schedule is None:
        raise ValueError(
            "expected_schedule is required and must be non-empty when auditing a "
            "comparative packet."
        )
    if isinstance(expected_schedule, bytes):
        if len(expected_schedule.strip()) == 0:
            raise ValueError(
                "expected_schedule must be non-empty raw UTF-8 JSON bytes or a mapping."
            )
    elif isinstance(expected_schedule, Mapping):
        if len(expected_schedule) == 0:
            raise ValueError(
                "expected_schedule must be a non-empty mapping."
            )
    else:
        raise ValueError(
            f"expected_schedule must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(expected_schedule).__name__}."
        )

    indep_hmac_key = _preflight_derivative_bytes_before_parse(
        common_analysis_derivative_bytes,
        expected_synthetic_hmac_key=expected_synthetic_hmac_key,
        parent_mtz_bytes=parent_mtz_bytes,
        hygiene_matched_pre_rsleep_control_bytes=(
            hygiene_matched_pre_rsleep_control_bytes
        ),
        custodian_seal=custodian_seal,
        plan_receipt=plan_receipt,
        transformation_manifest=transformation_manifest,
    )
    verified_seal = verify_rsleep_custodian_seal(
        custodian_seal,
        expected_custodian_id=expected_custodian_id,
        expected_synthetic_hmac_key=expected_synthetic_hmac_key,
        expected_schedule=expected_schedule,
        parent_mtz_bytes=parent_mtz_bytes,
        common_analysis_derivative_bytes=common_analysis_derivative_bytes,
        hygiene_matched_pre_rsleep_control_bytes=(
            hygiene_matched_pre_rsleep_control_bytes
        ),
        starting_model_bytes=starting_model_bytes,
        allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
        plan_receipt=plan_receipt,
        transformation_manifest=transformation_manifest,
    )
    forbidden_hashes_and_secrets = _build_forbidden_hashes_and_secrets(
        verified_seal,
        indep_hmac_key,
    )

    forbidden_accessions_upper: set[str] = set()
    if forbidden_pdb_accessions is not None:
        if isinstance(forbidden_pdb_accessions, (str, bytes)) or not isinstance(
            forbidden_pdb_accessions, Sequence
        ):
            raise ValueError(
                "forbidden_pdb_accessions must be a sequence of 4-character PDB accessions."
            )
        for raw_acc in forbidden_pdb_accessions:
            forbidden_accessions_upper.add(validate_pdb_accession(raw_acc))

    if isinstance(packet, bytes):
        try:
            doc: dict[str, Any] = parse_strict_json_bytes(
                packet, field_name="packet"
            )
        except ValueError:
            raise ValueError(
                "packet must be valid strict UTF-8 JSON."
            ) from None
    elif isinstance(packet, Mapping):
        _preflight_packet_structure_and_known_secrets(
            packet,
            path="packet",
            forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
            forbidden_raw_secret_bytes=(indep_hmac_key,),
        )
        doc = copy.deepcopy(dict(packet))
    else:
        raise ValueError(
            f"packet must be raw UTF-8 JSON bytes or a mapping, got {type(packet).__name__}."
        )

    _preflight_packet_structure_and_known_secrets(
        doc,
        path="packet",
        forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
        forbidden_raw_secret_bytes=(indep_hmac_key,),
    )
    _assert_no_embedded_keys_or_caller_verdicts(doc, context="packet")

    allowed_packet_keys = {
        "schema",
        "packet_id",
        "target_id",
        "trajectory_id",
        "arm_id",
        "track_id",
        "session_id",
        "artifacts",
        "packet_metadata",
        "public_selection_views",
    }
    required_packet_keys = {
        "schema",
        "packet_id",
        "target_id",
        "trajectory_id",
        "arm_id",
        "track_id",
        "artifacts",
    }
    unknown_keys = sorted(set(doc.keys()) - allowed_packet_keys)
    if unknown_keys:
        # Check if any unknown key violates one of the three redaction obligations first
        for uk in unknown_keys:
            uk_str = str(uk)
            if _contains_forbidden_hash_or_secret(
                uk_str, forbidden_hashes_and_secrets
            ):
                raise ValueError(
                    "r_sleep_score_and_holdout_redaction violation: packet contains "
                    "a key exposing sealed seed/holdout/parent/control digest or "
                    "Custodian HMAC secret."
                )
            if _RFREE_SCORE_KEY_OR_TOKEN_RE.search(uk_str) is not None:
                raise ValueError(
                    f"standard_r_free_score_redaction violation: packet contains "
                    f"forbidden R_free key {uk!r}."
                )
            if _RSLEEP_HOLDOUT_KEY_OR_TOKEN_RE.search(uk_str) is not None:
                raise ValueError(
                    f"r_sleep_score_and_holdout_redaction violation: packet contains "
                    f"forbidden R_sleep/holdout/secret key {uk!r}."
                )
            if _IDENTIFYING_METADATA_KEY_RE.search(uk_str) is not None:
                raise ValueError(
                    f"identifying_pdb_and_header_masking violation: packet contains "
                    f"forbidden identifying metadata key {uk!r}."
                )
            for acc in forbidden_accessions_upper:
                if re.search(
                    rf"(?<![A-Za-z0-9]){re.escape(acc)}(?![A-Za-z0-9])",
                    uk_str.upper(),
                ):
                    raise ValueError(
                        f"identifying_pdb_and_header_masking violation: packet contains "
                        f"key {uk!r} exposing forbidden PDB accession {acc!r}."
                    )
        raise ValueError(f"packet contains unsupported keys: {unknown_keys}.")
    missing_keys = sorted(required_packet_keys - set(doc.keys()))
    if missing_keys:
        raise ValueError(f"packet is missing required keys: {missing_keys}.")

    if doc["schema"] != RSLEEP_COMPARATIVE_PACKET_SCHEMA:
        raise ValueError(
            f"packet.schema must be {RSLEEP_COMPARATIVE_PACKET_SCHEMA!r}, "
            f"got {doc['schema']!r}."
        )

    # Scan packet top-level fields, packet_metadata, and public_selection_views first
    # so any secret/holdout/R_free/identifying leak is caught before schedule/seal comparison.
    _scan_object_for_separate_redaction_obligations(
        {
            "packet_id": doc.get("packet_id"),
            "target_id": doc.get("target_id"),
            "trajectory_id": doc.get("trajectory_id"),
            "session_id": doc.get("session_id"),
            "packet_metadata": doc.get("packet_metadata", {}),
            "public_selection_views": doc.get("public_selection_views", []),
        },
        path="packet",
        forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
        forbidden_accessions_upper=forbidden_accessions_upper,
    )

    raw_target_id = validate_non_empty_str(
        doc["target_id"], field_name="packet.target_id"
    )
    if (
        _RAW_PDB_ACCESSION_RE.fullmatch(raw_target_id) is not None
        or raw_target_id.upper() in forbidden_accessions_upper
    ):
        raise ValueError(
            f"identifying_pdb_and_header_masking violation: packet.target_id "
            f"({raw_target_id!r}) exposes a raw or forbidden PDB accession."
        )
    packet_target_id = _validate_custody_safe_id(
        raw_target_id,
        field_name="packet.target_id",
        forbid_raw_pdb_accession=True,
    )
    if packet_target_id != verified_seal["target_id"]:
        raise ValueError(
            f"packet.target_id ({packet_target_id!r}) does not match Custodian seal "
            f"target_id ({verified_seal['target_id']!r})."
        )

    packet_id = _validate_custody_safe_id(
        doc["packet_id"], field_name="packet.packet_id"
    )
    trajectory_id = _validate_custody_safe_id(
        doc["trajectory_id"],
        field_name="packet.trajectory_id",
    )
    arm_id = validate_non_empty_str(doc["arm_id"], field_name="packet.arm_id")
    if arm_id not in RSLEEP_COMPARATIVE_ARM_IDS:
        raise ValueError(
            f"packet.arm_id must be a comparative arm in {RSLEEP_COMPARATIVE_ARM_IDS}, "
            f"got {arm_id!r}."
        )
    track_id = validate_non_empty_str(doc["track_id"], field_name="packet.track_id")
    if track_id not in RSLEEP_COMPARATIVE_TRACK_IDS:
        raise ValueError(
            f"packet.track_id must be in {RSLEEP_COMPARATIVE_TRACK_IDS}, got {track_id!r}."
        )
    raw_session_id = doc.get("session_id")
    session_id = (
        None
        if raw_session_id is None
        else _validate_custody_safe_id(
            raw_session_id, field_name="packet.session_id"
        )
    )

    verified_sched = verify_rsleep_comparative_schedule(
        expected_schedule,
        expected_target_id=packet_target_id,
        expected_schedule_sha256=verified_seal["schedule_sha256"],
    )
    by_traj = {e["trajectory_id"]: e for e in verified_sched["entries"]}
    if trajectory_id not in by_traj:
        raise ValueError(
            f"packet.trajectory_id {trajectory_id!r} is not in expected_schedule."
        )
    sched_entry = by_traj[trajectory_id]
    if (
        sched_entry["target_id"] != packet_target_id
        or sched_entry["arm_id"] != arm_id
        or sched_entry["track_id"] != track_id
        or sched_entry["session_id"] != session_id
    ):
        raise ValueError(
            f"packet trajectory metadata ({packet_target_id!r}, {arm_id!r}, "
            f"{track_id!r}, {session_id!r}) does not match scheduled entry "
            f"{sched_entry!r}."
        )

    if not isinstance(artifact_bytes_by_relpath, Mapping) or len(artifact_bytes_by_relpath) == 0:
        raise ValueError(
            "artifact_bytes_by_relpath must be a non-empty mapping of relpath -> bytes."
        )

    raw_artifacts = doc["artifacts"]
    if (
        isinstance(raw_artifacts, (str, bytes, Mapping))
        or not isinstance(raw_artifacts, Sequence)
        or len(raw_artifacts) == 0
    ):
        raise ValueError("packet.artifacts must be a non-empty sequence of mappings.")

    normalized_inspected_map: dict[str, bytes] = {}
    seen_inspected_lower: set[str] = set()
    for raw_rel, raw_b in artifact_bytes_by_relpath.items():
        if isinstance(raw_rel, (bytes, bytearray, memoryview)):
            if _bytes_contain_forbidden_hash_or_secret(
                bytes(raw_rel),
                forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
                forbidden_raw_secret_bytes=(indep_hmac_key,),
            ):
                raise ValueError(
                    "r_sleep_score_and_holdout_redaction violation at "
                    "artifact_bytes_by_relpath: key exposes sealed "
                    "seed/holdout/parent/control digest or Custodian HMAC secret."
                )
            raise ValueError(
                "artifact_bytes_by_relpath key must be a non-empty string, "
                f"got {type(raw_rel).__name__}."
            )
        if not isinstance(raw_rel, str):
            raise ValueError(
                "artifact_bytes_by_relpath key must be a non-empty string, "
                f"got {type(raw_rel).__name__}."
            )
        if _contains_forbidden_hash_or_secret(
            raw_rel, forbidden_hashes_and_secrets
        ):
            raise ValueError(
                "r_sleep_score_and_holdout_redaction violation at "
                "artifact_bytes_by_relpath: key exposes sealed "
                "seed/holdout/parent/control digest or Custodian HMAC secret."
            )
        norm_rel = validate_portable_relpath(
            raw_rel,
            field_name="artifact_bytes_by_relpath key",
        )
        if norm_rel != raw_rel or norm_rel.lower() in seen_inspected_lower:
            raise ValueError(
                f"artifact_bytes_by_relpath contains non-canonical or case-aliased "
                f"path key {raw_rel!r}."
            )
        seen_inspected_lower.add(norm_rel.lower())
        if not isinstance(raw_b, bytes) or len(raw_b) == 0:
            raise ValueError(
                f"artifact_bytes_by_relpath[{norm_rel!r}] must be non-empty bytes."
            )
        normalized_inspected_map[norm_rel] = bytes(raw_b)

    seal_restraints_by_id = {
        r["restraint_id"]: r for r in verified_seal["allowed_restraints"]
    }

    seen_relpaths: set[str] = set()
    seen_relpaths_lower: set[str] = set()
    seen_basenames_lower: set[str] = set()
    seen_restraint_ids: set[str] = set()
    derivative_entries: list[dict[str, Any]] = []
    model_entries: list[dict[str, Any]] = []
    restraint_entries: list[dict[str, Any]] = []

    for idx, art in enumerate(raw_artifacts):
        art_ctx = f"packet.artifacts[{idx}]"
        if not isinstance(art, Mapping):
            raise ValueError(f"{art_ctx} must be a mapping.")
        for art_k, art_v in art.items():
            if _contains_forbidden_hash_or_secret(
                str(art_k), forbidden_hashes_and_secrets
            ) or (
                isinstance(art_v, str)
                and _contains_forbidden_hash_or_secret(
                    art_v, forbidden_hashes_and_secrets
                )
            ):
                raise ValueError(
                    f"r_sleep_score_and_holdout_redaction violation at {art_ctx}: "
                    "artifact entry exposes sealed seed/holdout/parent/control digest "
                    "or Custodian HMAC secret."
                )
        _assert_no_embedded_keys_or_caller_verdicts(art, context=art_ctx)
        role = validate_non_empty_str(art.get("role"), field_name=f"{art_ctx}.role")
        if role not in RSLEEP_COMPARATIVE_PACKET_ALLOWED_ROLES:
            if _RFREE_SCORE_KEY_OR_TOKEN_RE.search(role) is not None:
                raise ValueError(
                    f"standard_r_free_score_redaction violation at {art_ctx}.role: "
                    f"forbidden R_free artifact role {role!r}."
                )
            if _RSLEEP_HOLDOUT_KEY_OR_TOKEN_RE.search(role) is not None:
                raise ValueError(
                    f"r_sleep_score_and_holdout_redaction violation at {art_ctx}.role: "
                    f"forbidden holdout/secret artifact role {role!r}."
                )
            if _IDENTIFYING_METADATA_KEY_RE.search(role) is not None or any(
                re.search(
                    rf"(?<![A-Za-z0-9]){re.escape(acc)}(?![A-Za-z0-9])",
                    role.upper(),
                )
                for acc in forbidden_accessions_upper
            ):
                raise ValueError(
                    f"identifying_pdb_and_header_masking violation at {art_ctx}.role: "
                    f"forbidden identifying artifact role {role!r}."
                )
            raise ValueError(
                f"{art_ctx}.role {role!r} is forbidden by comparative packet allowlist "
                f"(allowed roles: {RSLEEP_COMPARATIVE_PACKET_ALLOWED_ROLES})."
            )

        expected_art_keys = (
            {"role", "restraint_id", "relpath", "sha256", "byte_length"}
            if role == "allowed_restraint"
            else {"role", "relpath", "sha256", "byte_length"}
        )
        if set(art.keys()) != expected_art_keys:
            for extra_k in sorted(set(art.keys()) - expected_art_keys):
                _scan_object_for_separate_redaction_obligations(
                    {str(extra_k): art[extra_k]},
                    path=art_ctx,
                    forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
                    forbidden_accessions_upper=forbidden_accessions_upper,
                )
            raise ValueError(
                f"{art_ctx} keys must be {sorted(expected_art_keys)}, "
                f"got {sorted(art.keys())}."
            )

        _scan_object_for_separate_redaction_obligations(
            art,
            path=art_ctx,
            forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )

        raw_rel = art["relpath"]
        relpath = validate_portable_relpath(raw_rel, field_name=f"{art_ctx}.relpath")
        if relpath != raw_rel:
            raise ValueError(
                f"{art_ctx}.relpath ({raw_rel!r}) must already be canonical portable form "
                f"({relpath!r}); path aliases are rejected."
            )
        if relpath in seen_relpaths or relpath.lower() in seen_relpaths_lower:
            raise ValueError(
                f"{art_ctx}.relpath {relpath!r} is duplicated or case-aliased."
            )
        basename_low = Path(relpath).name.lower()
        if basename_low in seen_basenames_lower:
            raise ValueError(
                f"{art_ctx}.relpath {relpath!r} collides on basename {basename_low!r} "
                "(nested/path alias rejected)."
            )
        seen_relpaths.add(relpath)
        seen_relpaths_lower.add(relpath.lower())
        seen_basenames_lower.add(basename_low)

        if relpath not in normalized_inspected_map:
            raise ValueError(
                f"{art_ctx}.relpath {relpath!r} is missing from artifact_bytes_by_relpath; "
                "all packet artifacts must be byte-inspected."
            )
        inspected_bytes = normalized_inspected_map[relpath]
        actual_sha = sha256_bytes(inspected_bytes, field_name=f"{art_ctx}.bytes")
        actual_len = len(inspected_bytes)

        declared_sha = validate_sha256(art["sha256"], field_name=f"{art_ctx}.sha256")
        declared_len = validate_strict_int(
            art["byte_length"],
            field_name=f"{art_ctx}.byte_length",
            min_value=1,
        )
        if actual_sha != declared_sha or actual_len != declared_len:
            raise ValueError(
                f"{art_ctx} declared digest/length ({declared_sha}, {declared_len}) "
                f"does not match inspected bytes ({actual_sha}, {actual_len})."
            )

        # Explicitly reject parent MTZ or hygiene_matched_pre_rsleep_control MTZ bytes
        if actual_sha == verified_seal["parent_mtz_sha256"]:
            raise ValueError(
                f"{art_ctx} ({relpath!r}) contains unmodified parent_mtz_bytes "
                "(forbidden in comparative packet)."
            )
        if (
            verified_seal["hygiene_matched_pre_rsleep_control_mtz_sha256"] is not None
            and actual_sha
            == verified_seal["hygiene_matched_pre_rsleep_control_mtz_sha256"]
        ):
            raise ValueError(
                f"{art_ctx} ({relpath!r}) contains hygiene_matched_pre_rsleep_control_bytes "
                "(enclave-only control forbidden in comparative packet)."
            )
        if actual_sha == verified_seal["plan_receipt_sha256"]:
            raise ValueError(
                f"{art_ctx} ({relpath!r}) contains partition plan receipt bytes "
                "(sleep inventory forbidden in comparative packet)."
            )

        if role == "common_analysis_derivative":
            if _bytes_contain_forbidden_hash_or_secret(
                inspected_bytes,
                forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
                forbidden_raw_secret_bytes=(indep_hmac_key,),
            ):
                raise ValueError(
                    "r_sleep_score_and_holdout_redaction violation in "
                    "common_analysis_derivative MTZ: bytes expose sealed "
                    "seed/holdout/parent/control digest or Custodian HMAC secret."
                )
            if (
                actual_sha != verified_seal["common_analysis_derivative_mtz_sha256"]
                or actual_len
                != verified_seal["common_analysis_derivative_mtz_byte_length"]
            ):
                raise ValueError(
                    f"{art_ctx} bytes do not match Custodian seal "
                    "common_analysis_derivative_mtz_sha256."
                )
            deriv_meta = _extract_and_validate_mtz_transform_metadata(
                inspected_bytes,
                role_label="comparative_packet.common_analysis_derivative",
            )
            flag_col_card = _resolve_admitted_flag_column_card(
                deriv_meta,
                parent_mtz_bytes=parent_mtz_bytes,
                plan_receipt=plan_receipt,
                transformation_manifest=transformation_manifest,
            )
            flag_col_card_exempt = _is_safe_partition_flag_column_card(
                flag_col_card
            )
            for h_line in deriv_meta["headers"]:
                if _contains_forbidden_hash_or_secret(
                    h_line, forbidden_hashes_and_secrets
                ):
                    raise ValueError(
                        "r_sleep_score_and_holdout_redaction violation in "
                        "common_analysis_derivative MTZ header: header card exposes "
                        "sealed seed/holdout/parent/control digest or Custodian HMAC secret."
                    )
                if (
                    not (h_line == flag_col_card and flag_col_card_exempt)
                    and _RFREE_SCORE_KEY_OR_TOKEN_RE.search(h_line) is not None
                ):
                    raise ValueError(
                        "standard_r_free_score_redaction violation in "
                        f"common_analysis_derivative MTZ header: {h_line!r}."
                    )
                if _RSLEEP_HOLDOUT_KEY_OR_TOKEN_RE.search(h_line) is not None:
                    raise ValueError(
                        "r_sleep_score_and_holdout_redaction violation in "
                        f"common_analysis_derivative MTZ header: {h_line!r}."
                    )
                if (
                    _REMARK_IDENTIFYING_TOKEN_RE.search(h_line) is not None
                    or _IDENTIFYING_METADATA_KEY_RE.search(h_line) is not None
                ):
                    raise ValueError(
                        "identifying_pdb_and_header_masking violation in "
                        f"common_analysis_derivative MTZ header: {h_line!r}."
                    )
                for acc in forbidden_accessions_upper:
                    if re.search(
                        rf"(?<![A-Za-z0-9]){re.escape(acc)}(?![A-Za-z0-9])",
                        h_line.upper(),
                    ):
                        raise ValueError(
                            "identifying_pdb_and_header_masking violation in "
                            f"common_analysis_derivative MTZ header ({h_line!r}): "
                            f"exposes forbidden PDB accession {acc!r}."
                        )
                if h_line == flag_col_card and not flag_col_card_exempt:
                    raise ValueError(
                        "standard_r_free_score_redaction violation in "
                        f"common_analysis_derivative MTZ header: {h_line!r}."
                    )
            derivative_entries.append(
                {
                    "role": role,
                    "relpath": relpath,
                    "sha256": actual_sha,
                    "byte_length": actual_len,
                }
            )
        elif role == "starting_model":
            if (
                actual_sha != verified_seal["starting_model_sha256"]
                or actual_len != verified_seal["starting_model_byte_length"]
            ):
                raise ValueError(
                    f"{art_ctx} bytes do not match Custodian seal starting_model_sha256."
                )
            _inspect_text_artifact_for_separate_redaction_obligations(
                inspected_bytes,
                role="starting_model",
                relpath=relpath,
                require_coordinate_atoms=True,
                forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
                forbidden_accessions_upper=forbidden_accessions_upper,
                forbidden_raw_secret_bytes=(indep_hmac_key,),
            )
            model_entries.append(
                {
                    "role": role,
                    "relpath": relpath,
                    "sha256": actual_sha,
                    "byte_length": actual_len,
                }
            )
        else:
            raw_rid = validate_non_empty_str(
                art["restraint_id"],
                field_name=f"{art_ctx}.restraint_id",
            )
            if (
                _RAW_PDB_ACCESSION_RE.fullmatch(raw_rid) is not None
                or raw_rid.upper() in forbidden_accessions_upper
            ):
                raise ValueError(
                    f"identifying_pdb_and_header_masking violation at {art_ctx}.restraint_id: "
                    f"restraint_id {raw_rid!r} exposes a raw or forbidden PDB accession."
                )
            rid = _validate_custody_safe_id(
                raw_rid,
                field_name=f"{art_ctx}.restraint_id",
                forbid_raw_pdb_accession=True,
            )
            if rid in seen_restraint_ids:
                raise ValueError(
                    f"Duplicate allowed_restraint restraint_id {rid!r} in packet."
                )
            if rid not in seal_restraints_by_id:
                raise ValueError(
                    f"{art_ctx}.restraint_id {rid!r} is not bound in Custodian seal."
                )
            expected_r = seal_restraints_by_id[rid]
            if (
                actual_sha != expected_r["sha256"]
                or actual_len != expected_r["byte_length"]
                or relpath != expected_r["relpath"]
            ):
                raise ValueError(
                    f"{art_ctx} restraint {rid!r} does not match Custodian seal binding "
                    f"{expected_r!r}."
                )
            _inspect_text_artifact_for_separate_redaction_obligations(
                inspected_bytes,
                role=f"allowed_restraint[{rid}]",
                relpath=relpath,
                require_coordinate_atoms=False,
                forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
                forbidden_accessions_upper=forbidden_accessions_upper,
                forbidden_raw_secret_bytes=(indep_hmac_key,),
            )
            seen_restraint_ids.add(rid)
            restraint_entries.append(
                {
                    "role": role,
                    "restraint_id": rid,
                    "relpath": relpath,
                    "sha256": actual_sha,
                    "byte_length": actual_len,
                }
            )

    if len(derivative_entries) != 1:
        raise ValueError(
            "Comparative packet must contain exactly 1 'common_analysis_derivative' "
            f"artifact, got {len(derivative_entries)}."
        )
    if len(model_entries) != 1:
        raise ValueError(
            f"Comparative packet must contain exactly 1 'starting_model' artifact, "
            f"got {len(model_entries)}."
        )
    if seen_restraint_ids != set(seal_restraints_by_id.keys()):
        missing_r = sorted(set(seal_restraints_by_id.keys()) - seen_restraint_ids)
        raise ValueError(
            f"Comparative packet is missing bound allowed_restraint ID(s): {missing_r}."
        )
    if set(normalized_inspected_map.keys()) != seen_relpaths:
        unlisted = sorted(set(normalized_inspected_map.keys()) - seen_relpaths)
        raise ValueError(
            f"artifact_bytes_by_relpath contains unlisted file(s) not declared in "
            f"packet.artifacts: {unlisted}."
        )

    expected_retained_work_domain_sha = str(
        verified_seal["hkl_set_digests"]["retained_work_hkls_sha256"]
    )
    if isinstance(readout_contract, Mapping):
        _preflight_packet_structure_and_known_secrets(
            readout_contract,
            path="readout_contract",
            forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
            forbidden_raw_secret_bytes=(indep_hmac_key,),
        )
        _assert_no_embedded_keys_or_caller_verdicts(
            readout_contract,
            context="readout_contract",
        )
        _scan_object_for_separate_redaction_obligations(
            readout_contract,
            path="readout_contract",
            forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
    validated_public_views_count = 0
    validated_public_selection_views: list[dict[str, Any]] = []
    if "public_selection_views" in doc:
        raw_views = doc["public_selection_views"]
        if isinstance(raw_views, (str, bytes, Mapping)) or not isinstance(
            raw_views, Sequence
        ):
            raise ValueError("packet.public_selection_views must be a sequence.")
        for idx, view_item in enumerate(raw_views):
            view_ctx = f"packet.public_selection_views[{idx}]"
            if not isinstance(view_item, Mapping):
                raise ValueError(f"{view_ctx} must be a mapping.")
            rec_type = view_item.get("record_type")
            if rec_type == "starting_geometry_v1":
                validated_start = validate_starting_geometry_record(
                    view_item,
                    field_prefix=view_ctx,
                    readout_contract=readout_contract,
                )
                if validated_start.target_id != packet_target_id:
                    raise ValueError(
                        f"{view_ctx}.target_id ({validated_start.target_id!r}) "
                        f"does not match packet.target_id ({packet_target_id!r})."
                    )
                if (
                    validated_start.start_model_sha256
                    != verified_seal["starting_model_sha256"]
                ):
                    raise ValueError(
                        f"{view_ctx}.start_model_sha256 "
                        f"({validated_start.start_model_sha256!r}) does not match "
                        "Custodian seal starting_model_sha256 "
                        f"({verified_seal['starting_model_sha256']!r})."
                    )
                if (
                    validated_start.work_reflection_domain_sha256
                    != expected_retained_work_domain_sha
                ):
                    raise ValueError(
                        f"{view_ctx}.work_reflection_domain_sha256 "
                        f"({validated_start.work_reflection_domain_sha256!r}) does not match "
                        "Custodian seal retained_work_hkls_sha256 "
                        f"({expected_retained_work_domain_sha!r})."
                    )
                validated_public_selection_views.append(
                    validated_start.to_public_dict()
                )
            elif rec_type == "candidate_selection_v1":
                validated_cand = validate_public_candidate_record(
                    view_item,
                    field_prefix=view_ctx,
                    readout_contract=readout_contract,
                )
                if validated_cand.target_id != packet_target_id:
                    raise ValueError(
                        f"{view_ctx}.target_id ({validated_cand.target_id!r}) "
                        f"does not match packet.target_id ({packet_target_id!r})."
                    )
                if (
                    validated_cand.work_reflection_domain_sha256
                    != expected_retained_work_domain_sha
                ):
                    raise ValueError(
                        f"{view_ctx}.work_reflection_domain_sha256 "
                        f"({validated_cand.work_reflection_domain_sha256!r}) does not match "
                        "Custodian seal retained_work_hkls_sha256 "
                        f"({expected_retained_work_domain_sha!r})."
                    )
                validated_public_selection_views.append(
                    validated_cand.to_public_dict()
                )
            else:
                raise ValueError(
                    f"{view_ctx}.record_type must be "
                    f"'starting_geometry_v1' or 'candidate_selection_v1', "
                    f"got {rec_type!r}."
                )
            validated_public_views_count += 1

    if validated_public_views_count > 0:
        validated_readout_contract: dict[str, dict[str, str]] | None = (
            validate_readout_contract(readout_contract)
        )
        readout_contract_sha256: str | None = canonical_json_sha256(
            validated_readout_contract
        )
        readout_contract_applicable = True
        readout_contract_status = "bound_for_public_selection_views"
    else:
        if readout_contract is not None:
            validate_readout_contract(readout_contract)
        validated_readout_contract = None
        readout_contract_sha256 = None
        readout_contract_applicable = False
        readout_contract_status = "not_applicable_no_public_selection_views"

    restraint_entries.sort(key=lambda r: r["restraint_id"])
    canonical_artifacts = [*derivative_entries, *model_entries, *restraint_entries]

    try:
        canonical_packet_bytes = canonical_json_bytes(doc)
    except ValueError:
        raise ValueError(
            "packet must contain only canonical strict JSON values."
        ) from None
    if _bytes_contain_forbidden_hash_or_secret(
        canonical_packet_bytes,
        forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
        forbidden_raw_secret_bytes=(indep_hmac_key,),
    ) or (
        isinstance(packet, bytes)
        and _bytes_contain_forbidden_hash_or_secret(
            packet,
            forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
            forbidden_raw_secret_bytes=(indep_hmac_key,),
        )
    ):
        raise ValueError(
            "r_sleep_score_and_holdout_redaction violation in packet: "
            "canonical serialized packet bytes expose sealed seed/holdout/parent/control "
            "digest or Custodian HMAC secret."
        ) from None

    comparative_packet_sha256 = sha256_bytes(
        canonical_packet_bytes,
        field_name="canonical_packet_bytes",
    )
    packet_metadata_present = "packet_metadata" in doc
    raw_packet_metadata = (
        copy.deepcopy(doc["packet_metadata"])
        if packet_metadata_present
        else None
    )
    packet_metadata_sha256: str | None = (
        canonical_json_sha256({"packet_metadata": raw_packet_metadata})
        if packet_metadata_present
        else None
    )
    public_selection_views_sha256 = canonical_json_sha256(
        {"public_selection_views": validated_public_selection_views}
    )

    audit_payload: dict[str, Any] = {
        "schema": RSLEEP_COMPARATIVE_PACKET_AUDIT_SCHEMA,
        "stage3_status": "rsleep_comparative_packet_allowlist_and_redaction_audited",
        "convention_version": RSLEEP_CONVENTION_VERSION,
        "convention_status": RSLEEP_CONVENTION_STATUS,
        "epistemic_limits_note": RSLEEP_CUSTODY_EPISTEMIC_LIMITS_NOTE,
        "synthetic_fixture": True,
        "packet_id": packet_id,
        "target_id": packet_target_id,
        "trajectory_id": trajectory_id,
        "arm_id": arm_id,
        "track_id": track_id,
        "session_id": session_id,
        "custodian_seal_sha256": verified_seal["custodian_seal_sha256"],
        "schedule_sha256": verified_seal["schedule_sha256"],
        "verified_artifacts": canonical_artifacts,
        "packet_metadata_present": packet_metadata_present,
        "packet_metadata": raw_packet_metadata,
        "packet_metadata_sha256": packet_metadata_sha256,
        "redaction_obligations": {
            "standard_r_free_score_redaction": {
                "passed": True,
                "checked_scopes": [
                    "packet_manifest_and_metadata_keys_and_values",
                    "public_selection_views",
                    "common_analysis_derivative_mtz_header_cards",
                    "starting_model_text_lines",
                    "allowed_restraint_text_lines",
                ],
                "note": (
                    "Standard R_free score readouts and tokens are redacted across packet "
                    "metadata, public selection views, coordinate/restraint text lines, and "
                    "non-flag MTZ descriptive/header cards while preserving the whitelisted "
                    "partition flag column card."
                ),
            },
            "r_sleep_score_and_holdout_redaction": {
                "passed": True,
                "checked_scopes": [
                    "packet_manifest_and_metadata_keys_and_values",
                    "public_selection_views",
                    "common_analysis_derivative_physical_row_removal_and_headers",
                    "starting_model_text_lines",
                    "allowed_restraint_text_lines",
                ],
                "note": (
                    "Sealed R_sleep scores, sleep_hkls inventories, partition seeds, "
                    "and supported representations (raw bytes, UTF-8/Latin-1 text, hex, "
                    "and standard/URL-safe base64) of the independently supplied synthetic "
                    "Custodian HMAC key are absent from inspected packet bytes; arbitrary "
                    "custom encodings/obfuscations and real OS/hardware enclave secret "
                    "isolation remain unassessed."
                ),
            },
            "identifying_pdb_and_header_masking": {
                "passed": True,
                "checked_scopes": [
                    "anonymized_target_and_packet_identifiers",
                    "packet_metadata_keys_and_values",
                    "starting_model_pdb_and_mmcif_identifying_headers",
                    "allowed_restraint_text_lines",
                    "common_analysis_derivative_mtz_header_cards",
                ],
                "header_blinding_assessment_scope": (
                    "bounded_lexical_and_record_scan_on_inspected_bytes_only"
                ),
                "unsupported_raw_byte_masking_status": (
                    "unassessed_not_proven_from_hashes"
                ),
            },
        },
        "validated_public_selection_views_count": validated_public_views_count,
        "validated_public_selection_views": copy.deepcopy(
            validated_public_selection_views
        ),
        "public_selection_views_sha256": public_selection_views_sha256,
        "readout_contract_applicable": readout_contract_applicable,
        "readout_contract_status": readout_contract_status,
        "validated_readout_contract": copy.deepcopy(validated_readout_contract),
        "readout_contract_sha256": readout_contract_sha256,
        "comparative_packet_sha256": comparative_packet_sha256,
        "stage2_selector_projection_scope": (
            "bounded_structured_selection_view_only_not_whole_packet_or_raw_log_sanitization_proof"
        ),
        "unsupported_raw_byte_masking_status": "unassessed_not_proven_from_hashes",
        "seed_is_public_reproducible_not_secret": True,
        "public_seed_and_parent_hash_confidentiality_claim": False,
        "physical_derivative_created": True,
        "custodian_enclave_locked": False,
        "custodian_access_controls_assessed": False,
        "real_key_management_status": "unassessed",
        "access_enforcement_status": "unassessed",
        "runtime_attestation_status": "unassessed",
    }
    stamped = stamp_result_free_receipt(audit_payload)
    stamped["comparative_packet_audit_sha256"] = canonical_json_sha256(stamped)
    receipt_scan_envelope = {
        k: v for k, v in stamped.items() if k != "epistemic_limits_note"
    }
    try:
        receipt_scan_bytes = canonical_json_bytes(receipt_scan_envelope)
    except ValueError:
        raise ValueError(
            "comparative packet audit receipt must contain only canonical strict JSON values."
        ) from None
    if _bytes_contain_forbidden_hash_or_secret(
        receipt_scan_bytes,
        forbidden_hashes_and_secrets=forbidden_hashes_and_secrets,
        forbidden_raw_secret_bytes=(indep_hmac_key,),
    ):
        raise ValueError(
            "r_sleep_score_and_holdout_redaction violation in comparative packet audit receipt: "
            "receipt output exposes sealed seed/holdout/parent/control "
            "digest or Custodian HMAC secret."
        ) from None
    return stamped


_SIGNED_CUSTODY_EVENT_DOMAINS: dict[str, str] = {
    "comparative_trajectory_pre_execution_unavailable": RSLEEP_FAILURE_RECEIPT_HMAC_DOMAIN,
    "comparative_trajectory_lock": RSLEEP_TRAJECTORY_LOCK_HMAC_DOMAIN,
    "enclave_control_execution": RSLEEP_CONTROL_EXECUTION_HMAC_DOMAIN,
    "evaluator_unlock": RSLEEP_EVALUATOR_UNLOCK_HMAC_DOMAIN,
}


def _extract_signed_event_payload(event: Mapping[str, Any]) -> tuple[str, dict[str, Any]]:
    """Extract canonical domain and signed payload for a Custodian-signed custody event."""
    event_type = validate_non_empty_str(
        event.get("event_type"),
        field_name="event.event_type",
    )
    if event_type not in _SIGNED_CUSTODY_EVENT_DOMAINS:
        raise ValueError(
            f"event_type {event_type!r} is not a Custodian-signed event type "
            f"(supported: {sorted(_SIGNED_CUSTODY_EVENT_DOMAINS)})."
        )
    domain = _SIGNED_CUSTODY_EVENT_DOMAINS[event_type]
    signed_payload = {
        k: copy.deepcopy(v)
        for k, v in event.items()
        if k not in {"sequence_index", "signature_hmac_sha256"}
    }
    return domain, signed_payload


def sign_rsleep_custody_event(
    event: Mapping[str, Any],
    *,
    synthetic_hmac_key: bytes,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Sign a synthetic custody event with a domain-separated HMAC-SHA256 signature."""
    _reject_extra_kwargs(extra_kwargs, context="sign_rsleep_custody_event")
    if not isinstance(event, Mapping):
        raise ValueError("event must be a mapping.")
    _assert_no_embedded_keys_or_caller_verdicts(event, context="event")
    domain, signed_payload = _extract_signed_event_payload(event)
    sig = _compute_domain_separated_hmac_hex(
        domain=domain,
        payload=signed_payload,
        synthetic_hmac_key=synthetic_hmac_key,
    )
    out = copy.deepcopy(dict(event))
    out["signature_hmac_sha256"] = sig
    return out


def verify_rsleep_custody_ordering_contract(
    custody_manifest: bytes | Mapping[str, Any],
    *,
    expected_schedule: bytes | Mapping[str, Any],
    expected_custodian_seal: bytes | Mapping[str, Any],
    expected_custodian_id: str,
    expected_synthetic_hmac_key: bytes,
    parent_mtz_bytes: bytes,
    common_analysis_derivative_bytes: bytes,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    starting_model_bytes: bytes,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None = None,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    transformation_manifest: bytes | Mapping[str, Any] | None = None,
    comparative_packet_evidence_by_trajectory_id: Mapping[str, Mapping[str, Any]] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Validate the Stage 3 Custodian seal, comparative schedule, and post-trajectory ordering state machine.

    Binds ``start_event_sha256`` (the canonical SHA-256 of the preceding
    ``comparative_trajectory_start`` event, covering ``comparative_packet_audit_sha256``
    and every declared start field) into the signed ``comparative_trajectory_lock``
    payload for ``lock_mode == 'executed_trajectory'``, and requires
    ``start_event_sha256 is None`` for ``lock_mode == 'pre_execution_unavailable'`` (#1519).

    Every start additionally requires retained ``packet_bytes`` and
    ``artifact_bytes_by_relpath`` in its trajectory's evidence entry (#1478).
    The packet auditor replays those bytes against this call's independent schedule,
    seal and source inputs before state advancement. An entry may additionally supply
    the auditor's ``readout_contract`` and ``forbidden_pdb_accessions``; it cannot
    override the independent context or substitute a submitted audit receipt.
    Evidence keys must equal the trajectories with observed starts, including failed
    executions. Unavailable/no-start and pending-human trajectories require no packet
    evidence. This validates supplied synthetic bytes, not real runtime execution,
    access enforcement, the full study allocation, or enclave attestation.
    """
    _reject_extra_kwargs(
        extra_kwargs, context="verify_rsleep_custody_ordering_contract"
    )

    indep_custodian_id = _validate_custody_safe_id(
        expected_custodian_id,
        field_name="expected_custodian_id",
    )
    indep_key = _validate_synthetic_hmac_key(
        expected_synthetic_hmac_key,
        field_name="expected_synthetic_hmac_key",
    )

    verified_schedule = verify_rsleep_comparative_schedule(expected_schedule)
    target_id = verified_schedule["target_id"]
    schedule_sha = verified_schedule["schedule_sha256"]

    verified_seal = verify_rsleep_custodian_seal(
        expected_custodian_seal,
        expected_custodian_id=indep_custodian_id,
        expected_synthetic_hmac_key=indep_key,
        expected_target_id=target_id,
        expected_schedule=verified_schedule,
        parent_mtz_bytes=parent_mtz_bytes,
        common_analysis_derivative_bytes=common_analysis_derivative_bytes,
        hygiene_matched_pre_rsleep_control_bytes=(
            hygiene_matched_pre_rsleep_control_bytes
        ),
        starting_model_bytes=starting_model_bytes,
        allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
        plan_receipt=plan_receipt,
        transformation_manifest=transformation_manifest,
    )
    seal_sha = verified_seal["custodian_seal_sha256"]

    if isinstance(custody_manifest, bytes):
        doc: dict[str, Any] = parse_strict_json_bytes(
            custody_manifest,
            field_name="custody_manifest",
        )
    elif isinstance(custody_manifest, Mapping):
        doc = copy.deepcopy(dict(custody_manifest))
    else:
        raise ValueError(
            f"custody_manifest must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(custody_manifest).__name__}."
        )

    _assert_no_embedded_keys_or_caller_verdicts(doc, context="custody_manifest")

    expected_manifest_keys = {
        "schema",
        "convention_version",
        "manifest_id",
        "target_id",
        "custodian_id",
        "declared_stage_mode",
        "schedule_sha256",
        "custodian_seal_sha256",
        "events",
    }
    if set(doc.keys()) != expected_manifest_keys:
        raise ValueError(
            f"custody_manifest keys must be {sorted(expected_manifest_keys)}, "
            f"got {sorted(doc.keys())}."
        )
    if doc["schema"] != RSLEEP_CUSTODY_ORDERING_MANIFEST_SCHEMA:
        raise ValueError(
            f"custody_manifest.schema must be {RSLEEP_CUSTODY_ORDERING_MANIFEST_SCHEMA!r}, "
            f"got {doc['schema']!r}."
        )
    if doc["convention_version"] != RSLEEP_CONVENTION_VERSION:
        raise ValueError(
            f"custody_manifest.convention_version must be {RSLEEP_CONVENTION_VERSION!r}, "
            f"got {doc['convention_version']!r}."
        )
    manifest_id = _validate_custody_safe_id(
        doc["manifest_id"],
        field_name="custody_manifest.manifest_id",
    )
    manifest_target_id = _validate_custody_safe_id(
        doc["target_id"],
        field_name="custody_manifest.target_id",
        forbid_raw_pdb_accession=True,
    )
    if manifest_target_id != target_id:
        raise ValueError(
            f"custody_manifest.target_id ({manifest_target_id!r}) does not match "
            f"independent expected_schedule.target_id ({target_id!r})."
        )
    if doc["custodian_id"] != indep_custodian_id:
        raise ValueError(
            f"custody_manifest.custodian_id ({doc['custodian_id']!r}) does not match "
            f"independent expected_custodian_id ({indep_custodian_id!r})."
        )
    declared_stage_mode = validate_non_empty_str(
        doc["declared_stage_mode"],
        field_name="custody_manifest.declared_stage_mode",
    )
    if declared_stage_mode not in RSLEEP_CUSTODY_STAGE_MODES:
        raise ValueError(
            f"custody_manifest.declared_stage_mode must be one of "
            f"{RSLEEP_CUSTODY_STAGE_MODES}, got {declared_stage_mode!r}."
        )
    if validate_sha256(
        doc["schedule_sha256"], field_name="custody_manifest.schedule_sha256"
    ) != schedule_sha:
        raise ValueError(
            "custody_manifest.schedule_sha256 does not match independent expected_schedule."
        )
    if validate_sha256(
        doc["custodian_seal_sha256"],
        field_name="custody_manifest.custodian_seal_sha256",
    ) != seal_sha:
        raise ValueError(
            "custody_manifest.custodian_seal_sha256 does not match independent expected_custodian_seal."
        )

    raw_events = doc["events"]
    if (
        isinstance(raw_events, (str, bytes, Mapping))
        or not isinstance(raw_events, Sequence)
        or len(raw_events) == 0
    ):
        raise ValueError("custody_manifest.events must be a non-empty sequence.")

    if comparative_packet_evidence_by_trajectory_id is None:
        packet_evidence_by_id: dict[str, Any] = {}
    elif isinstance(comparative_packet_evidence_by_trajectory_id, Mapping):
        packet_evidence_by_id = copy.deepcopy(dict(comparative_packet_evidence_by_trajectory_id))
    else:
        raise ValueError("comparative_packet_evidence_by_trajectory_id must be a mapping.")
    for evidence_tid, evidence_entry in packet_evidence_by_id.items():
        _validate_custody_safe_id(evidence_tid, field_name="packet evidence trajectory_id")
        if not isinstance(evidence_entry, Mapping):
            raise ValueError(f"Packet evidence for {evidence_tid!r} must be a mapping.")
        required_evidence_keys = {"packet_bytes", "artifact_bytes_by_relpath"}
        optional_evidence_keys = {"readout_contract", "forbidden_pdb_accessions"}
        if not required_evidence_keys <= set(evidence_entry) or not set(evidence_entry) <= (
            required_evidence_keys | optional_evidence_keys
        ):
            raise ValueError(
                f"Packet evidence for {evidence_tid!r} requires packet_bytes and "
                "artifact_bytes_by_relpath; only readout_contract and "
                "forbidden_pdb_accessions are optional. Submitted receipts or context "
                "overrides are not admitted."
            )
        if type(evidence_entry["packet_bytes"]) is not bytes or not evidence_entry["packet_bytes"]:
            raise ValueError(f"Packet evidence for {evidence_tid!r} requires non-empty packet_bytes.")

    schedule_by_id: dict[str, dict[str, Any]] = {
        e["trajectory_id"]: e for e in verified_schedule["entries"]
    }
    all_barrier_ids: list[str] = list(
        verified_schedule["all_comparative_lock_barrier_trajectory_ids"]
    )
    pending_human_ids: set[str] = set(
        verified_schedule["pending_human_trajectory_ids"]
    )

    if (
        declared_stage_mode == "staged_computational_execution_human_pending"
        and not pending_human_ids
    ):
        raise ValueError(
            "declared_stage_mode 'staged_computational_execution_human_pending' requires "
            "at least one pending_human_session trajectory in expected_schedule."
        )

    seen_event_ids: set[str] = set()
    seen_event_ids_lower: set[str] = set()
    seen_nonces: set[str] = {verified_seal["seal_nonce"]}
    seen_nonces_lower: set[str] = {verified_seal["seal_nonce"].lower()}

    derivative_materialized_seen = False
    custodian_seal_issued_seen = False
    enclave_phase_started = False
    evaluator_unlocked_seen = False

    # Per-trajectory state tracking
    traj_state: dict[str, str] = {
        tid: (
            "pending_human_session"
            if tid in pending_human_ids
            else "unstarted"
        )
        for tid in all_barrier_ids
    }
    traj_start_event_id: dict[str, str] = {}
    traj_start_info: dict[str, dict[str, Any]] = {}
    traj_finish_info: dict[str, dict[str, Any]] = {}
    traj_failure_info: dict[str, dict[str, Any]] = {}
    traj_lock_info: dict[str, dict[str, Any]] = {}
    traj_lock_digest_by_id: dict[str, str] = {}
    control_event_digest_by_type: dict[str, str] = {}
    computational_activity_count = 0

    for idx, raw_evt in enumerate(raw_events, start=1):
        evt_ctx = f"custody_manifest.events[{idx - 1}]"
        if not isinstance(raw_evt, Mapping):
            raise ValueError(f"{evt_ctx} must be a mapping.")
        _assert_no_embedded_keys_or_caller_verdicts(raw_evt, context=evt_ctx)

        if evaluator_unlocked_seen:
            raise ValueError(
                f"{evt_ctx} occurs after evaluator_unlock; no events may follow evaluator_unlock."
            )

        seq_idx = validate_strict_int(
            raw_evt.get("sequence_index"),
            field_name=f"{evt_ctx}.sequence_index",
            min_value=1,
        )
        if seq_idx != idx:
            raise ValueError(
                f"{evt_ctx}.sequence_index must be contiguous 1-based index {idx}, "
                f"got {seq_idx}."
            )

        event_id = _validate_custody_safe_id(
            raw_evt.get("event_id"),
            field_name=f"{evt_ctx}.event_id",
        )
        if event_id in seen_event_ids or event_id.lower() in seen_event_ids_lower:
            raise ValueError(
                f"{evt_ctx}.event_id {event_id!r} is duplicated or case-aliased."
            )
        seen_event_ids.add(event_id)
        seen_event_ids_lower.add(event_id.lower())

        event_nonce = _validate_custody_safe_id(
            raw_evt.get("event_nonce"),
            field_name=f"{evt_ctx}.event_nonce",
        )
        if event_nonce in seen_nonces or event_nonce.lower() in seen_nonces_lower:
            raise ValueError(
                f"{evt_ctx}.event_nonce {event_nonce!r} is repeated/replayed."
            )
        seen_nonces.add(event_nonce)
        seen_nonces_lower.add(event_nonce.lower())

        evt_target_id = _validate_custody_safe_id(
            raw_evt.get("target_id"),
            field_name=f"{evt_ctx}.target_id",
            forbid_raw_pdb_accession=True,
        )
        if evt_target_id != target_id:
            raise ValueError(
                f"{evt_ctx}.target_id ({evt_target_id!r}) does not match schedule "
                f"target_id ({target_id!r})."
            )

        event_type = validate_non_empty_str(
            raw_evt.get("event_type"),
            field_name=f"{evt_ctx}.event_type",
        )

        # Verify HMAC signature on all Custodian-signed event types first
        if event_type in _SIGNED_CUSTODY_EVENT_DOMAINS:
            if raw_evt.get("custodian_id") != indep_custodian_id:
                raise ValueError(
                    f"{evt_ctx}.custodian_id ({raw_evt.get('custodian_id')!r}) does not "
                    f"match independent expected_custodian_id ({indep_custodian_id!r})."
                )
            claimed_sig = validate_sha256(
                raw_evt.get("signature_hmac_sha256"),
                field_name=f"{evt_ctx}.signature_hmac_sha256",
            )
            domain, signed_payload = _extract_signed_event_payload(raw_evt)
            expected_sig = _compute_domain_separated_hmac_hex(
                domain=domain,
                payload=signed_payload,
                synthetic_hmac_key=indep_key,
            )
            if not hmac.compare_digest(expected_sig, claimed_sig):
                raise ValueError(
                    f"{evt_ctx} ({event_type}) HMAC-SHA256 signature verification failed."
                )

        if event_type == "derivative_materialized":
            if idx != 1 or derivative_materialized_seen:
                raise ValueError(
                    f"{evt_ctx} ('derivative_materialized') must occur once at sequence_index == 1."
                )
            expected_keys = {
                "sequence_index",
                "event_id",
                "event_nonce",
                "event_type",
                "target_id",
                "transformation_manifest_sha256",
                "audit_receipt_sha256",
                "plan_receipt_sha256",
                "parent_mtz_sha256",
                "common_analysis_derivative_mtz_sha256",
                "parent_already_hygienic",
                "hygiene_matched_pre_rsleep_control_mtz_sha256",
                "starting_model_sha256",
                "allowed_restraints_digest_sha256",
            }
            if set(raw_evt.keys()) != expected_keys:
                raise ValueError(
                    f"{evt_ctx} keys must be {sorted(expected_keys)}, "
                    f"got {sorted(raw_evt.keys())}."
                )
            for digest_field in (
                "transformation_manifest_sha256",
                "audit_receipt_sha256",
                "plan_receipt_sha256",
                "parent_mtz_sha256",
                "common_analysis_derivative_mtz_sha256",
                "starting_model_sha256",
                "allowed_restraints_digest_sha256",
            ):
                if raw_evt[digest_field] != verified_seal[digest_field]:
                    raise ValueError(
                        f"{evt_ctx}.{digest_field} ({raw_evt[digest_field]!r}) does not "
                        f"match verified Custodian seal ({verified_seal[digest_field]!r})."
                    )
            if (
                validate_strict_bool(
                    raw_evt["parent_already_hygienic"],
                    field_name=f"{evt_ctx}.parent_already_hygienic",
                )
                != verified_seal["parent_already_hygienic"]
            ):
                raise ValueError(
                    f"{evt_ctx}.parent_already_hygienic does not match verified transformation."
                )
            if (
                raw_evt["hygiene_matched_pre_rsleep_control_mtz_sha256"]
                != verified_seal["hygiene_matched_pre_rsleep_control_mtz_sha256"]
            ):
                raise ValueError(
                    f"{evt_ctx}.hygiene_matched_pre_rsleep_control_mtz_sha256 does not "
                    "match verified Custodian seal."
                )
            derivative_materialized_seen = True

        elif event_type == "custodian_seal_issued":
            if (
                idx != 2
                or not derivative_materialized_seen
                or custodian_seal_issued_seen
            ):
                raise ValueError(
                    f"{evt_ctx} ('custodian_seal_issued') must occur once at sequence_index == 2 "
                    "immediately after 'derivative_materialized'."
                )
            expected_keys = {
                "sequence_index",
                "event_id",
                "event_nonce",
                "event_type",
                "target_id",
                "custodian_id",
                "seal_method",
                "seal_nonce",
                "custodian_seal_sha256",
                "schedule_sha256",
                "transformation_manifest_sha256",
                "signature_hmac_sha256",
            }
            if set(raw_evt.keys()) != expected_keys:
                raise ValueError(
                    f"{evt_ctx} keys must be {sorted(expected_keys)}, "
                    f"got {sorted(raw_evt.keys())}."
                )
            if (
                raw_evt["custodian_id"] != indep_custodian_id
                or raw_evt["seal_method"] != RSLEEP_CUSTODIAN_SEAL_METHOD
                or raw_evt["seal_nonce"] != verified_seal["seal_nonce"]
                or raw_evt["custodian_seal_sha256"] != seal_sha
                or raw_evt["schedule_sha256"] != schedule_sha
                or raw_evt["transformation_manifest_sha256"]
                != verified_seal["transformation_manifest_sha256"]
                or raw_evt["signature_hmac_sha256"]
                != verified_seal["signature_hmac_sha256"]
            ):
                raise ValueError(
                    f"{evt_ctx} ('custodian_seal_issued') fields do not match verified Custodian seal."
                )
            custodian_seal_issued_seen = True

        elif event_type in {
            "comparative_trajectory_start",
            "comparative_trajectory_finish",
            "comparative_trajectory_pre_execution_unavailable",
            "comparative_trajectory_lock",
        }:
            if not derivative_materialized_seen or not custodian_seal_issued_seen:
                raise ValueError(
                    f"{evt_ctx} ({event_type}) cannot occur before 'derivative_materialized' "
                    "and 'custodian_seal_issued'."
                )
            if enclave_phase_started:
                raise ValueError(
                    f"{evt_ctx} ({event_type}) cannot occur after enclave control execution has begun."
                )

            traj_id = _validate_custody_safe_id(
                raw_evt.get("trajectory_id"),
                field_name=f"{evt_ctx}.trajectory_id",
            )
            if traj_id not in schedule_by_id:
                raise ValueError(
                    f"{evt_ctx}.trajectory_id {traj_id!r} is not in independent expected_schedule."
                )
            sched_entry = schedule_by_id[traj_id]
            if (
                raw_evt.get("arm_id") != sched_entry["arm_id"]
                or raw_evt.get("track_id") != sched_entry["track_id"]
                or raw_evt.get("session_id") != sched_entry["session_id"]
            ):
                raise ValueError(
                    f"{evt_ctx} trajectory membership ({raw_evt.get('arm_id')!r}, "
                    f"{raw_evt.get('track_id')!r}, {raw_evt.get('session_id')!r}) "
                    f"does not match scheduled entry {sched_entry!r}."
                )

            # #1432: Pending-human disposition is bound in the independent expected schedule.
            # Even a correctly signed failure/unavailable or lock receipt cannot turn a
            # pending_human_session member into a terminal member without a separately trusted
            # schedule transition.
            if sched_entry["scheduled_disposition"] == "pending_human_session":
                raise ValueError(
                    f"{evt_ctx} ({event_type}) rejected for trajectory_id {traj_id!r}: "
                    "independent expected_schedule binds scheduled_disposition="
                    "'pending_human_session' (#1432); a submitted receipt cannot "
                    "convert a pending human session into an active or failed/terminal "
                    "trajectory without a separately trusted schedule transition."
                )

            curr_state = traj_state[traj_id]
            if event_type == "comparative_trajectory_start":
                expected_keys = {
                    "sequence_index",
                    "event_id",
                    "event_nonce",
                    "event_type",
                    "target_id",
                    "trajectory_id",
                    "arm_id",
                    "track_id",
                    "session_id",
                    "authorization_scope",
                    "custodian_seal_sha256",
                    "schedule_sha256",
                    "input_derivative_mtz_sha256",
                    "starting_model_sha256",
                    "allowed_restraints_digest_sha256",
                    "comparative_packet_audit_sha256",
                }
                if set(raw_evt.keys()) != expected_keys:
                    raise ValueError(
                        f"{evt_ctx} keys must be {sorted(expected_keys)}, "
                        f"got {sorted(raw_evt.keys())}."
                    )
                if curr_state != "unstarted":
                    raise ValueError(
                        f"{evt_ctx} ('comparative_trajectory_start') invalid for "
                        f"trajectory {traj_id!r} in state {curr_state!r}."
                    )
                if raw_evt["authorization_scope"] != "comparative_derivative_only":
                    raise ValueError(
                        f"{evt_ctx}.authorization_scope must be 'comparative_derivative_only', "
                        f"got {raw_evt['authorization_scope']!r}."
                    )
                if (
                    raw_evt["custodian_seal_sha256"] != seal_sha
                    or raw_evt["schedule_sha256"] != schedule_sha
                    or raw_evt["input_derivative_mtz_sha256"]
                    != verified_seal["common_analysis_derivative_mtz_sha256"]
                    or raw_evt["starting_model_sha256"]
                    != verified_seal["starting_model_sha256"]
                    or raw_evt["allowed_restraints_digest_sha256"]
                    != verified_seal["allowed_restraints_digest_sha256"]
                ):
                    raise ValueError(
                        f"{evt_ctx} input/seal/schedule digests do not match verified Custodian seal."
                    )
                pkt_audit_sha = validate_sha256(
                    raw_evt["comparative_packet_audit_sha256"],
                    field_name=f"{evt_ctx}.comparative_packet_audit_sha256",
                )
                if traj_id not in packet_evidence_by_id:
                    raise ValueError(
                        f"{evt_ctx}: missing retained packet evidence for trajectory {traj_id!r}."
                    )
                evidence_entry = packet_evidence_by_id[traj_id]
                replayed_packet_audit = audit_rsleep_comparative_packet(
                    evidence_entry["packet_bytes"],
                    artifact_bytes_by_relpath=evidence_entry["artifact_bytes_by_relpath"],
                    custodian_seal=expected_custodian_seal,
                    expected_custodian_id=indep_custodian_id,
                    expected_synthetic_hmac_key=indep_key,
                    expected_schedule=verified_schedule,
                    parent_mtz_bytes=parent_mtz_bytes,
                    common_analysis_derivative_bytes=common_analysis_derivative_bytes,
                    hygiene_matched_pre_rsleep_control_bytes=hygiene_matched_pre_rsleep_control_bytes,
                    starting_model_bytes=starting_model_bytes,
                    allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
                    plan_receipt=plan_receipt,
                    transformation_manifest=transformation_manifest,
                    readout_contract=evidence_entry.get("readout_contract"),
                    forbidden_pdb_accessions=evidence_entry.get("forbidden_pdb_accessions"),
                )
                for identity_field, expected_identity in (
                    ("target_id", target_id),
                    ("trajectory_id", traj_id),
                    ("arm_id", sched_entry["arm_id"]),
                    ("track_id", sched_entry["track_id"]),
                    ("session_id", sched_entry["session_id"]),
                    ("schedule_sha256", schedule_sha),
                    ("custodian_seal_sha256", seal_sha),
                ):
                    if replayed_packet_audit[identity_field] != expected_identity:
                        raise ValueError(
                            f"{evt_ctx}: replayed packet {identity_field} does not match "
                            "the started trajectory's independent identity."
                        )
                if replayed_packet_audit["comparative_packet_audit_sha256"] != pkt_audit_sha:
                    raise ValueError(
                        f"{evt_ctx}: replayed comparative_packet_audit_sha256 does not "
                        "match the start's retained packet audit reference."
                    )
                traj_state[traj_id] = "started"
                traj_start_event_id[traj_id] = event_id
                traj_start_info[traj_id] = {
                    "start_event_id": event_id,
                    "start_event_sha256": canonical_json_sha256(raw_evt),
                    "comparative_packet_audit_sha256": pkt_audit_sha,
                    "comparative_packet_bytes_sha256": sha256_bytes(
                        evidence_entry["packet_bytes"], field_name="packet_bytes"
                    ),
                    "replayed_comparative_packet_audit": copy.deepcopy(replayed_packet_audit),
                }
                if sched_entry["arm_id"] in RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS:
                    computational_activity_count += 1

            elif event_type == "comparative_trajectory_finish":
                expected_keys = {
                    "sequence_index",
                    "event_id",
                    "event_nonce",
                    "event_type",
                    "target_id",
                    "trajectory_id",
                    "arm_id",
                    "track_id",
                    "session_id",
                    "start_event_id",
                    "completion_status",
                    "terminal_evidence_sha256",
                    "selected_model_sha256",
                }
                if set(raw_evt.keys()) != expected_keys:
                    raise ValueError(
                        f"{evt_ctx} keys must be {sorted(expected_keys)}, "
                        f"got {sorted(raw_evt.keys())}."
                    )
                if curr_state != "started":
                    raise ValueError(
                        f"{evt_ctx} ('comparative_trajectory_finish') requires state "
                        f"'started' for trajectory {traj_id!r}, got {curr_state!r}."
                    )
                if raw_evt["start_event_id"] != traj_start_event_id[traj_id]:
                    raise ValueError(
                        f"{evt_ctx}.start_event_id ({raw_evt['start_event_id']!r}) does not "
                        f"match start event_id ({traj_start_event_id[traj_id]!r})."
                    )
                comp_status = validate_non_empty_str(
                    raw_evt["completion_status"],
                    field_name=f"{evt_ctx}.completion_status",
                )
                if comp_status not in U08_STATUS_CODES:
                    raise ValueError(
                        f"{evt_ctx}.completion_status must be in {U08_STATUS_CODES}, "
                        f"got {comp_status!r}."
                    )
                term_sha = validate_sha256(
                    raw_evt["terminal_evidence_sha256"],
                    field_name=f"{evt_ctx}.terminal_evidence_sha256",
                )
                raw_sel_model = raw_evt["selected_model_sha256"]
                if comp_status == "COMPLETED_COMMENSURABLE":
                    sel_model_sha: str | None = validate_sha256(
                        raw_sel_model,
                        field_name=f"{evt_ctx}.selected_model_sha256",
                    )
                else:
                    sel_model_sha = (
                        None
                        if raw_sel_model is None
                        else validate_sha256(
                            raw_sel_model,
                            field_name=f"{evt_ctx}.selected_model_sha256",
                        )
                    )
                traj_state[traj_id] = "finished_executed"
                traj_finish_info[traj_id] = {
                    "finish_event_id": event_id,
                    "finish_event_sha256": canonical_json_sha256(raw_evt),
                    "completion_status": comp_status,
                    "terminal_evidence_sha256": term_sha,
                    "selected_model_sha256": sel_model_sha,
                }

            elif event_type == "comparative_trajectory_pre_execution_unavailable":
                expected_keys = {
                    "sequence_index",
                    "event_id",
                    "event_nonce",
                    "event_type",
                    "target_id",
                    "trajectory_id",
                    "arm_id",
                    "track_id",
                    "session_id",
                    "custodian_id",
                    "custodian_seal_sha256",
                    "schedule_sha256",
                    "unavailable_marker",
                    "completion_status",
                    "failure_receipt_sha256",
                    "terminal_evidence_sha256",
                    "signature_hmac_sha256",
                }
                if set(raw_evt.keys()) != expected_keys:
                    raise ValueError(
                        f"{evt_ctx} keys must be {sorted(expected_keys)}, "
                        f"got {sorted(raw_evt.keys())}."
                    )
                if curr_state != "unstarted":
                    raise ValueError(
                        f"{evt_ctx} ('comparative_trajectory_pre_execution_unavailable') "
                        f"requires state 'unstarted' (without an invented execution start) "
                        f"for trajectory {traj_id!r}, got {curr_state!r}."
                    )
                if (
                    raw_evt["custodian_seal_sha256"] != seal_sha
                    or raw_evt["schedule_sha256"] != schedule_sha
                ):
                    raise ValueError(
                        f"{evt_ctx} seal/schedule digest mismatch."
                    )
                marker = validate_non_empty_str(
                    raw_evt["unavailable_marker"],
                    field_name=f"{evt_ctx}.unavailable_marker",
                )
                if marker not in UNAVAILABLE_NOT_EXECUTED_MARKERS:
                    raise ValueError(
                        f"{evt_ctx}.unavailable_marker must be in "
                        f"{sorted(UNAVAILABLE_NOT_EXECUTED_MARKERS)}, got {marker!r}."
                    )
                comp_status = validate_non_empty_str(
                    raw_evt["completion_status"],
                    field_name=f"{evt_ctx}.completion_status",
                )
                if comp_status not in U08_FAILURE_STATUS_CODES:
                    raise ValueError(
                        f"{evt_ctx}.completion_status for pre-execution unavailable "
                        f"trajectory must be a failure code in {U08_FAILURE_STATUS_CODES}, "
                        f"got {comp_status!r}."
                    )
                fail_sha = validate_sha256(
                    raw_evt["failure_receipt_sha256"],
                    field_name=f"{evt_ctx}.failure_receipt_sha256",
                )
                term_sha = validate_sha256(
                    raw_evt["terminal_evidence_sha256"],
                    field_name=f"{evt_ctx}.terminal_evidence_sha256",
                )
                traj_state[traj_id] = "pre_execution_unavailable_recorded"
                traj_failure_info[traj_id] = {
                    "failure_receipt_event_id": event_id,
                    "failure_receipt_event_sha256": canonical_json_sha256(raw_evt),
                    "failure_receipt_sha256": fail_sha,
                    "unavailable_marker": marker,
                    "completion_status": comp_status,
                    "terminal_evidence_sha256": term_sha,
                    "signature_hmac_sha256": str(raw_evt["signature_hmac_sha256"]),
                }
                if sched_entry["arm_id"] in RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS:
                    computational_activity_count += 1

            elif event_type == "comparative_trajectory_lock":
                expected_keys = {
                    "sequence_index",
                    "event_id",
                    "event_nonce",
                    "event_type",
                    "target_id",
                    "trajectory_id",
                    "arm_id",
                    "track_id",
                    "session_id",
                    "custodian_id",
                    "lock_mode",
                    "start_event_id",
                    "start_event_sha256",
                    "finish_event_id",
                    "failure_receipt_event_id",
                    "failure_receipt_sha256",
                    "completion_status",
                    "input_derivative_mtz_sha256",
                    "starting_model_sha256",
                    "allowed_restraints_digest_sha256",
                    "custodian_seal_sha256",
                    "schedule_sha256",
                    "terminal_evidence_sha256",
                    "selected_model_sha256",
                    "signature_hmac_sha256",
                }
                if set(raw_evt.keys()) != expected_keys:
                    raise ValueError(
                        f"{evt_ctx} keys must be {sorted(expected_keys)}, "
                        f"got {sorted(raw_evt.keys())}."
                    )
                if curr_state == "locked":
                    raise ValueError(
                        f"{evt_ctx} duplicate lock for trajectory {traj_id!r}."
                    )
                if (
                    raw_evt["custodian_seal_sha256"] != seal_sha
                    or raw_evt["schedule_sha256"] != schedule_sha
                    or raw_evt["input_derivative_mtz_sha256"]
                    != verified_seal["common_analysis_derivative_mtz_sha256"]
                    or raw_evt["starting_model_sha256"]
                    != verified_seal["starting_model_sha256"]
                    or raw_evt["allowed_restraints_digest_sha256"]
                    != verified_seal["allowed_restraints_digest_sha256"]
                ):
                    raise ValueError(
                        f"{evt_ctx} input/seal/schedule digests do not match verified Custodian seal."
                    )

                lock_mode = validate_non_empty_str(
                    raw_evt["lock_mode"],
                    field_name=f"{evt_ctx}.lock_mode",
                )
                if lock_mode == "executed_trajectory":
                    if curr_state != "finished_executed":
                        raise ValueError(
                            f"{evt_ctx} ('comparative_trajectory_lock' with "
                            f"lock_mode='executed_trajectory') requires prior start and "
                            f"finish events for trajectory {traj_id!r}, got state {curr_state!r}."
                        )
                    start_info = traj_start_info[traj_id]
                    fin = traj_finish_info[traj_id]
                    lock_start_sha = validate_sha256(
                        raw_evt["start_event_sha256"],
                        field_name=f"{evt_ctx}.start_event_sha256",
                    )
                    if (
                        raw_evt["start_event_id"] != traj_start_event_id[traj_id]
                        or lock_start_sha != start_info["start_event_sha256"]
                        or raw_evt["finish_event_id"] != fin["finish_event_id"]
                        or raw_evt["failure_receipt_event_id"] is not None
                        or raw_evt["failure_receipt_sha256"] is not None
                        or raw_evt["completion_status"] != fin["completion_status"]
                        or raw_evt["terminal_evidence_sha256"]
                        != fin["terminal_evidence_sha256"]
                        or raw_evt["selected_model_sha256"]
                        != fin["selected_model_sha256"]
                    ):
                        raise ValueError(
                            f"{evt_ctx} lock fields do not match executed trajectory "
                            f"start/finish records for {traj_id!r}."
                        )
                elif lock_mode == "pre_execution_unavailable":
                    if curr_state != "pre_execution_unavailable_recorded":
                        raise ValueError(
                            f"{evt_ctx} ('comparative_trajectory_lock' with "
                            f"lock_mode='pre_execution_unavailable') requires prior "
                            f"pinned failure receipt without execution start for "
                            f"trajectory {traj_id!r}, got state {curr_state!r}."
                        )
                    fail_info = traj_failure_info[traj_id]
                    if (
                        raw_evt["start_event_id"] is not None
                        or raw_evt["start_event_sha256"] is not None
                        or raw_evt["finish_event_id"] is not None
                        or raw_evt["failure_receipt_event_id"]
                        != fail_info["failure_receipt_event_id"]
                        or raw_evt["failure_receipt_sha256"]
                        != fail_info["failure_receipt_sha256"]
                        or raw_evt["completion_status"]
                        != fail_info["completion_status"]
                        or raw_evt["terminal_evidence_sha256"]
                        != fail_info["terminal_evidence_sha256"]
                        or raw_evt["selected_model_sha256"] is not None
                    ):
                        raise ValueError(
                            f"{evt_ctx} lock fields do not match pre-execution "
                            f"unavailable receipt for {traj_id!r}."
                        )
                else:
                    raise ValueError(
                        f"{evt_ctx}.lock_mode must be 'executed_trajectory' or "
                        f"'pre_execution_unavailable', got {lock_mode!r}."
                    )

                traj_state[traj_id] = "locked"
                lock_evt_sha = canonical_json_sha256(raw_evt)
                traj_lock_digest_by_id[traj_id] = lock_evt_sha
                traj_lock_info[traj_id] = {
                    "lock_event_id": event_id,
                    "lock_event_sha256": lock_evt_sha,
                    "lock_mode": lock_mode,
                    "start_event_id": raw_evt["start_event_id"],
                    "start_event_sha256": raw_evt["start_event_sha256"],
                    "completion_status": str(raw_evt["completion_status"]),
                    "terminal_evidence_sha256": str(
                        raw_evt["terminal_evidence_sha256"]
                    ),
                    "selected_model_sha256": raw_evt["selected_model_sha256"],
                    "failure_receipt_event_id": raw_evt[
                        "failure_receipt_event_id"
                    ],
                    "failure_receipt_sha256": raw_evt["failure_receipt_sha256"],
                    "signature_hmac_sha256": str(raw_evt["signature_hmac_sha256"]),
                }

        elif event_type == "enclave_control_execution":
            if not derivative_materialized_seen or not custodian_seal_issued_seen:
                raise ValueError(
                    f"{evt_ctx} ('enclave_control_execution') cannot occur before seal."
                )
            if declared_stage_mode == "staged_computational_execution_human_pending":
                raise ValueError(
                    f"{evt_ctx} ('enclave_control_execution') is forbidden in "
                    "'staged_computational_execution_human_pending' mode while "
                    "scheduled human sessions remain pending."
                )
            unlocked_trajs = [
                tid for tid in all_barrier_ids if traj_state.get(tid) != "locked"
            ]
            if unlocked_trajs:
                raise ValueError(
                    f"{evt_ctx} ('enclave_control_execution') requires ALL scheduled "
                    f"comparative trajectories (including Arm 2 and failed/unavailable "
                    f"trajectories) to be locked first; unlocked={unlocked_trajs}."
                )

            expected_keys = {
                "sequence_index",
                "event_id",
                "event_nonce",
                "event_type",
                "target_id",
                "control_type",
                "execution_location",
                "authorization_scope",
                "custodian_id",
                "input_mtz_sha256",
                "starting_model_sha256",
                "allowed_restraints_digest_sha256",
                "custodian_seal_sha256",
                "schedule_sha256",
                "all_comparative_locks_digest_sha256",
                "completion_status",
                "control_output_evidence_sha256",
                "signature_hmac_sha256",
            }
            if set(raw_evt.keys()) != expected_keys:
                raise ValueError(
                    f"{evt_ctx} keys must be {sorted(expected_keys)}, "
                    f"got {sorted(raw_evt.keys())}."
                )
            ctrl_type = validate_non_empty_str(
                raw_evt["control_type"],
                field_name=f"{evt_ctx}.control_type",
            )
            if ctrl_type not in RSLEEP_ENCLAVE_CONTROL_TYPES:
                raise ValueError(
                    f"{evt_ctx}.control_type must be one of {RSLEEP_ENCLAVE_CONTROL_TYPES}, "
                    f"got {ctrl_type!r}."
                )
            if ctrl_type in control_event_digest_by_type:
                raise ValueError(
                    f"{evt_ctx} duplicate enclave_control_execution for {ctrl_type!r}."
                )
            if (
                raw_evt["execution_location"] != "custodian_enclave"
                or raw_evt["authorization_scope"] != "custodian_enclave_only"
            ):
                raise ValueError(
                    f"{evt_ctx} control {ctrl_type!r} must execute strictly inside the "
                    "Custodian enclave (execution_location='custodian_enclave', "
                    "authorization_scope='custodian_enclave_only')."
                )

            if ctrl_type == "unmodified_parent_arm3a":
                expected_ctrl_mtz_sha = verified_seal["parent_mtz_sha256"]
            else:
                expected_ctrl_mtz_sha = verified_seal[
                    "effective_hygienic_pre_rsleep_reference_mtz_sha256"
                ]
            if raw_evt["input_mtz_sha256"] != expected_ctrl_mtz_sha:
                raise ValueError(
                    f"{evt_ctx}.input_mtz_sha256 ({raw_evt['input_mtz_sha256']!r}) "
                    f"for {ctrl_type!r} does not match expected reference MTZ digest "
                    f"({expected_ctrl_mtz_sha!r})."
                )

            expected_all_locks_digest = canonical_json_sha256(
                {
                    "locked_trajectories": {
                        tid: traj_lock_digest_by_id[tid] for tid in sorted(all_barrier_ids)
                    }
                }
            )
            if (
                raw_evt["starting_model_sha256"]
                != verified_seal["starting_model_sha256"]
                or raw_evt["allowed_restraints_digest_sha256"]
                != verified_seal["allowed_restraints_digest_sha256"]
                or raw_evt["custodian_seal_sha256"] != seal_sha
                or raw_evt["schedule_sha256"] != schedule_sha
                or raw_evt["all_comparative_locks_digest_sha256"]
                != expected_all_locks_digest
            ):
                raise ValueError(
                    f"{evt_ctx} control binding digests (model/restraints/seal/schedule/all_locks) "
                    "do not match authoritative state."
                )
            if raw_evt["completion_status"] not in U08_STATUS_CODES:
                raise ValueError(
                    f"{evt_ctx}.completion_status must be in {U08_STATUS_CODES}, "
                    f"got {raw_evt['completion_status']!r}."
                )
            validate_sha256(
                raw_evt["control_output_evidence_sha256"],
                field_name=f"{evt_ctx}.control_output_evidence_sha256",
            )
            enclave_phase_started = True
            control_event_digest_by_type[ctrl_type] = canonical_json_sha256(raw_evt)

        elif event_type == "evaluator_unlock":
            if declared_stage_mode == "staged_computational_execution_human_pending":
                raise ValueError(
                    f"{evt_ctx} ('evaluator_unlock') is forbidden while scheduled "
                    "human sessions remain pending."
                )
            unlocked_trajs = [
                tid for tid in all_barrier_ids if traj_state.get(tid) != "locked"
            ]
            if unlocked_trajs:
                raise ValueError(
                    f"{evt_ctx} ('evaluator_unlock') premature: comparative trajectories "
                    f"not yet locked: {unlocked_trajs}."
                )
            if "unmodified_parent_arm3a" not in control_event_digest_by_type:
                raise ValueError(
                    f"{evt_ctx} ('evaluator_unlock') requires prior "
                    "'unmodified_parent_arm3a' enclave control execution."
                )
            if (
                verified_seal["dedicated_hygiene_control_required"]
                and "hygiene_matched_pre_rsleep_control"
                not in control_event_digest_by_type
            ):
                raise ValueError(
                    f"{evt_ctx} ('evaluator_unlock') requires prior mandatory "
                    "'hygiene_matched_pre_rsleep_control' execution when "
                    "parent_already_hygienic is False."
                )

            expected_keys = {
                "sequence_index",
                "event_id",
                "event_nonce",
                "event_type",
                "target_id",
                "authorization_scope",
                "custodian_id",
                "custodian_seal_sha256",
                "schedule_sha256",
                "transformation_manifest_sha256",
                "all_comparative_locks_digest_sha256",
                "enclave_controls_digest_sha256",
                "signature_hmac_sha256",
            }
            if set(raw_evt.keys()) != expected_keys:
                raise ValueError(
                    f"{evt_ctx} keys must be {sorted(expected_keys)}, "
                    f"got {sorted(raw_evt.keys())}."
                )
            if (
                raw_evt["authorization_scope"]
                != "custodian_enclave_post_lock_evaluator_unlock"
            ):
                raise ValueError(
                    f"{evt_ctx}.authorization_scope must be "
                    "'custodian_enclave_post_lock_evaluator_unlock'."
                )
            expected_all_locks_digest = canonical_json_sha256(
                {
                    "locked_trajectories": {
                        tid: traj_lock_digest_by_id[tid] for tid in sorted(all_barrier_ids)
                    }
                }
            )
            expected_controls_digest = canonical_json_sha256(
                {
                    "enclave_controls": {
                        ctype: control_event_digest_by_type[ctype]
                        for ctype in sorted(control_event_digest_by_type)
                    }
                }
            )
            if (
                raw_evt["custodian_seal_sha256"] != seal_sha
                or raw_evt["schedule_sha256"] != schedule_sha
                or raw_evt["transformation_manifest_sha256"]
                != verified_seal["transformation_manifest_sha256"]
                or raw_evt["all_comparative_locks_digest_sha256"]
                != expected_all_locks_digest
                or raw_evt["enclave_controls_digest_sha256"] != expected_controls_digest
            ):
                raise ValueError(
                    f"{evt_ctx} ('evaluator_unlock') binding digests do not match "
                    "authoritative seal, schedule, comparative locks, or enclave controls."
                )
            evaluator_unlocked_seen = True

        else:
            raise ValueError(
                f"{evt_ctx} has unsupported or forbidden event_type {event_type!r}."
            )

    if not derivative_materialized_seen or not custodian_seal_issued_seen:
        raise ValueError(
            "custody_manifest must include 'derivative_materialized' and "
            "'custodian_seal_issued' events."
        )

    if declared_stage_mode == "complete_evaluation_ready_for_unlock":
        unlocked_trajs = [
            tid for tid in all_barrier_ids if traj_state.get(tid) != "locked"
        ]
        if unlocked_trajs:
            raise ValueError(
                "complete_evaluation_ready_for_unlock requires all scheduled "
                f"comparative trajectories to reach terminal lock; unlocked={unlocked_trajs}."
            )
        if not evaluator_unlocked_seen:
            raise ValueError(
                "complete_evaluation_ready_for_unlock requires a final 'evaluator_unlock' event."
            )
        all_comparative_locks_digest: str | None = canonical_json_sha256(
            {
                "locked_trajectories": {
                    tid: traj_lock_digest_by_id[tid] for tid in sorted(all_barrier_ids)
                }
            }
        )
        enclave_controls_digest: str | None = canonical_json_sha256(
            {
                "enclave_controls": {
                    ctype: control_event_digest_by_type[ctype]
                    for ctype in sorted(control_event_digest_by_type)
                }
            }
        )
        stage3_status = (
            "rsleep_custody_ordering_complete_synthetic_verified_not_real_enclave_execution"
        )
    else:
        if computational_activity_count == 0:
            raise ValueError(
                "staged_computational_execution_human_pending requires at least one "
                "computational trajectory start or pre-execution unavailable event."
            )
        all_comparative_locks_digest = None
        enclave_controls_digest = None
        stage3_status = (
            "rsleep_custody_staged_computational_active_human_pending_controls_and_unlock_blocked"
        )

    custody_manifest_sha = canonical_json_sha256(doc)
    observed_locked_trajectory_digests: dict[str, str] = {
        tid: traj_lock_digest_by_id[tid]
        for tid in sorted(traj_lock_digest_by_id)
    }
    observed_comparative_locks_digest: str | None = (
        canonical_json_sha256(
            {
                "observed_locked_trajectories": observed_locked_trajectory_digests
            }
        )
        if observed_locked_trajectory_digests
        else None
    )

    if set(packet_evidence_by_id) != set(traj_start_info):
        raise ValueError(
            "Packet evidence collection must contain exactly the trajectories with "
            "observed comparative starts; unused or unavailable/pending entries are not admitted."
        )

    trajectory_terminal_dispositions: dict[str, str] = {}
    trajectory_lineage_by_id: dict[str, dict[str, Any]] = {}
    for tid in sorted(all_barrier_ids):
        sched_entry = schedule_by_id[tid]
        state_val = traj_state[tid]
        start_rec = traj_start_info.get(tid)
        fin_rec = traj_finish_info.get(tid)
        fail_rec = traj_failure_info.get(tid)
        lock_rec = traj_lock_info.get(tid)

        if state_val == "pending_human_session":
            disp = "pending_human_session"
            terminal_reached = False
        elif state_val == "unstarted":
            disp = "unstarted"
            terminal_reached = False
        elif state_val == "started":
            disp = "in_progress_started"
            terminal_reached = False
        elif fin_rec is not None:
            disp = (
                "executed_succeeded"
                if fin_rec["completion_status"] == "COMPLETED_COMMENSURABLE"
                else "executed_failed"
            )
            terminal_reached = True
        elif fail_rec is not None:
            disp = "pre_execution_unavailable"
            terminal_reached = True
        else:
            raise ValueError(
                f"Internal custody state invariant violation for trajectory {tid!r}."
            )

        trajectory_terminal_dispositions[tid] = disp
        trajectory_lineage_by_id[tid] = {
            "trajectory_id": tid,
            "arm_id": sched_entry["arm_id"],
            "track_id": sched_entry["track_id"],
            "session_id": sched_entry["session_id"],
            "scheduled_disposition": sched_entry["scheduled_disposition"],
            "observed_state": state_val,
            "terminal_disposition": disp,
            "terminal_reached": terminal_reached,
            "locked": lock_rec is not None,
            "start_event_id": (
                start_rec["start_event_id"] if start_rec is not None else None
            ),
            "start_event_sha256": (
                start_rec["start_event_sha256"]
                if start_rec is not None
                else None
            ),
            "comparative_packet_audit_sha256": (
                start_rec["comparative_packet_audit_sha256"]
                if start_rec is not None
                else None
            ),
            "comparative_packet_bytes_sha256": (
                start_rec["comparative_packet_bytes_sha256"]
                if start_rec is not None
                else None
            ),
            "replayed_comparative_packet_audit": (
                copy.deepcopy(start_rec["replayed_comparative_packet_audit"])
                if start_rec is not None
                else None
            ),
            "finish_event_id": (
                fin_rec["finish_event_id"] if fin_rec is not None else None
            ),
            "finish_event_sha256": (
                fin_rec["finish_event_sha256"] if fin_rec is not None else None
            ),
            "failure_receipt_event_id": (
                fail_rec["failure_receipt_event_id"]
                if fail_rec is not None
                else None
            ),
            "failure_receipt_event_sha256": (
                fail_rec["failure_receipt_event_sha256"]
                if fail_rec is not None
                else None
            ),
            "failure_receipt_sha256": (
                fail_rec["failure_receipt_sha256"]
                if fail_rec is not None
                else None
            ),
            "failure_receipt_signature_hmac_sha256": (
                fail_rec["signature_hmac_sha256"]
                if fail_rec is not None
                else None
            ),
            "unavailable_marker": (
                fail_rec["unavailable_marker"] if fail_rec is not None else None
            ),
            "completion_status": (
                fin_rec["completion_status"]
                if fin_rec is not None
                else (
                    fail_rec["completion_status"]
                    if fail_rec is not None
                    else None
                )
            ),
            "terminal_evidence_sha256": (
                fin_rec["terminal_evidence_sha256"]
                if fin_rec is not None
                else (
                    fail_rec["terminal_evidence_sha256"]
                    if fail_rec is not None
                    else None
                )
            ),
            "selected_model_sha256": (
                fin_rec["selected_model_sha256"]
                if fin_rec is not None
                else None
            ),
            "lock_mode": (
                lock_rec["lock_mode"] if lock_rec is not None else None
            ),
            "lock_start_event_sha256": (
                lock_rec["start_event_sha256"]
                if lock_rec is not None
                else None
            ),
            "lock_event_id": (
                lock_rec["lock_event_id"] if lock_rec is not None else None
            ),
            "lock_event_sha256": (
                lock_rec["lock_event_sha256"] if lock_rec is not None else None
            ),
            "lock_signature_hmac_sha256": (
                lock_rec["signature_hmac_sha256"]
                if lock_rec is not None
                else None
            ),
            "terminal_artifact_bytes_rehashed": False,
        }

    receipt_payload: dict[str, Any] = {
        "schema": RSLEEP_CUSTODY_ORDERING_RECEIPT_SCHEMA,
        "stage3_status": stage3_status,
        "convention_version": RSLEEP_CONVENTION_VERSION,
        "convention_status": RSLEEP_CONVENTION_STATUS,
        "epistemic_limits_note": RSLEEP_CUSTODY_EPISTEMIC_LIMITS_NOTE,
        "synthetic_fixture": True,
        "manifest_id": manifest_id,
        "custody_manifest_sha256": custody_manifest_sha,
        "target_id": target_id,
        "custodian_id": indep_custodian_id,
        "declared_stage_mode": declared_stage_mode,
        "schedule_sha256": schedule_sha,
        "custodian_seal_sha256": seal_sha,
        "transformation_manifest_sha256": verified_seal[
            "transformation_manifest_sha256"
        ],
        "parent_already_hygienic": verified_seal["parent_already_hygienic"],
        "dedicated_hygiene_control_required": verified_seal[
            "dedicated_hygiene_control_required"
        ],
        "verified_event_count": len(raw_events),
        "trajectory_terminal_states": {
            tid: traj_state[tid] for tid in sorted(all_barrier_ids)
        },
        "trajectory_terminal_dispositions": trajectory_terminal_dispositions,
        "trajectory_lineage_by_id": trajectory_lineage_by_id,
        "locked_trajectory_ids": sorted(traj_lock_digest_by_id.keys()),
        "observed_locked_trajectory_digests": observed_locked_trajectory_digests,
        "observed_comparative_locks_digest_sha256": (
            observed_comparative_locks_digest
        ),
        "in_progress_started_trajectory_ids": sorted(
            tid for tid in all_barrier_ids if traj_state[tid] == "started"
        ),
        "unstarted_trajectory_ids": sorted(
            tid for tid in all_barrier_ids if traj_state[tid] == "unstarted"
        ),
        "pending_human_trajectory_ids": sorted(pending_human_ids),
        "all_comparative_trajectories_locked": len(traj_lock_digest_by_id)
        == len(all_barrier_ids),
        "all_comparative_locks_digest_sha256": all_comparative_locks_digest,
        "executed_enclave_controls": sorted(control_event_digest_by_type.keys()),
        "enclave_controls_digest_sha256": enclave_controls_digest,
        "controls_blocked_by_pending_human": bool(pending_human_ids),
        "evaluator_unlock_blocked_by_pending_human": bool(pending_human_ids),
        "synthetic_evaluator_unlock_event_verified": evaluator_unlocked_seen,
        "terminal_artifact_bytes_rehashed": False,
        "runtime_execution_proven_from_signed_declarations": False,
        "schedule_allocation_completeness_status": (
            "internal_ordering_only_unreconciled_with_full_study_allocation"
        ),
        "full_study_allocation_reconciled": False,
        "seed_is_public_reproducible_not_secret": True,
        "public_seed_and_parent_hash_confidentiality_claim": False,
        "physical_derivative_created": True,
        "custodian_enclave_locked": False,
        "custodian_access_controls_assessed": False,
        "real_key_management_status": "unassessed",
        "access_enforcement_status": "unassessed",
        "runtime_attestation_status": "unassessed",
    }
    stamped = stamp_result_free_receipt(receipt_payload)
    stamped["custody_ordering_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


__all__ = [
    "FREE_FRACTION_DENOMINATOR",
    "FREE_FRACTION_MAX_NUMERATOR",
    "FREE_FRACTION_MIN_NUMERATOR",
    "MIN_FREE_REFLECTIONS",
    "MIN_WORK_REFLECTIONS",
    "RSLEEP_BYTE_AUDIT_RECEIPT_SCHEMA",
    "RSLEEP_COLUMN_HYGIENE_POLICY",
    "RSLEEP_COMPARATIVE_ARM_IDS",
    "RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS",
    "RSLEEP_COMPARATIVE_HUMAN_ARM_IDS",
    "RSLEEP_COMPARATIVE_PACKET_ALLOWED_ROLES",
    "RSLEEP_COMPARATIVE_PACKET_AUDIT_SCHEMA",
    "RSLEEP_COMPARATIVE_PACKET_SCHEMA",
    "RSLEEP_COMPARATIVE_SCHEDULE_SCHEMA",
    "RSLEEP_COMPARATIVE_TRACK_IDS",
    "RSLEEP_CONTROL_EXECUTION_HMAC_DOMAIN",
    "RSLEEP_CONVENTION_NOTE",
    "RSLEEP_CONVENTION_STATUS",
    "RSLEEP_CONVENTION_VERSION",
    "RSLEEP_CUSTODIAN_SEAL_HMAC_DOMAIN",
    "RSLEEP_CUSTODIAN_SEAL_METHOD",
    "RSLEEP_CUSTODIAN_SEAL_SCHEMA",
    "RSLEEP_CUSTODY_EPISTEMIC_LIMITS_NOTE",
    "RSLEEP_CUSTODY_ORDERING_MANIFEST_SCHEMA",
    "RSLEEP_CUSTODY_ORDERING_RECEIPT_SCHEMA",
    "RSLEEP_CUSTODY_STAGE_MODES",
    "RSLEEP_ENCLAVE_CONTROL_TYPES",
    "RSLEEP_EVALUATOR_UNLOCK_HMAC_DOMAIN",
    "RSLEEP_FAILURE_RECEIPT_HMAC_DOMAIN",
    "RSLEEP_HMAC_DOMAIN_KEY",
    "RSLEEP_HMAC_DOMAIN_KEY_ASCII",
    "RSLEEP_MIN_COUNT",
    "RSLEEP_NUM_SHELLS",
    "RSLEEP_PARTITION_PLAN_SCHEMA",
    "RSLEEP_RANK_DOMAIN_TAG",
    "RSLEEP_RESO_FORMAT_CONVENTION",
    "RSLEEP_SCHEDULE_DISPOSITIONS",
    "RSLEEP_SORT_PROJECTION_CONVENTION",
    "RSLEEP_SUPPORTED_TRAILER_VARIANTS",
    "RSLEEP_TARGET_FRACTION_PERCENT",
    "RSLEEP_TRAJECTORY_LOCK_HMAC_DOMAIN",
    "RSLEEP_TRANSFORMATION_MANIFEST_SCHEMA",
    "RSLEEP_TRANSFORM_CONVENTION_NOTE",
    "RSLEEP_UNIT_CELL_COMPATIBILITY_EPS",
    "audit_rsleep_comparative_packet",
    "audit_rsleep_mtz_derivative",
    "build_rsleep_custodian_seal",
    "compute_rsleep_hkl_rank_hex",
    "compute_rsleep_shell_quotas",
    "derive_rsleep_seed_hex",
    "encode_rsleep_rank_message",
    "freeze_rsleep_comparative_schedule",
    "plan_rsleep_partition",
    "sign_rsleep_custody_event",
    "transform_rsleep_mtz_derivative",
    "verify_rsleep_comparative_schedule",
    "verify_rsleep_custodian_seal",
    "verify_rsleep_custody_ordering_contract",
    "verify_rsleep_partition_plan",
    "verify_rsleep_transformation_manifest",
]
