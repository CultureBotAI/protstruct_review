#!/usr/bin/env python3
"""Hermetic unit tests for the Stage 3 R_sleep partition planner, derivative transformer, and byte auditor (U09 / U01)."""

from __future__ import annotations

import base64
from collections.abc import Mapping, Sequence
import copy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
from typing import Any
import unittest

import gemmi
import numpy as np

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from phenix_stage3_contracts import (  # noqa: E402
    REGISTRATION_STATUS,
    canonical_json_bytes,
    canonical_json_sha256,
)
from phenix_stage3_rsleep import (  # noqa: E402
    RSLEEP_BYTE_AUDIT_RECEIPT_SCHEMA,
    RSLEEP_COLUMN_HYGIENE_POLICY,
    RSLEEP_COMPARATIVE_ARM_IDS,
    RSLEEP_COMPARATIVE_PACKET_AUDIT_SCHEMA,
    RSLEEP_COMPARATIVE_PACKET_SCHEMA,
    RSLEEP_COMPARATIVE_SCHEDULE_SCHEMA,
    RSLEEP_CONVENTION_STATUS,
    RSLEEP_CONVENTION_VERSION,
    RSLEEP_CUSTODIAN_SEAL_METHOD,
    RSLEEP_CUSTODIAN_SEAL_SCHEMA,
    RSLEEP_CUSTODY_ORDERING_MANIFEST_SCHEMA,
    RSLEEP_CUSTODY_ORDERING_RECEIPT_SCHEMA,
    RSLEEP_HMAC_DOMAIN_KEY,
    RSLEEP_PARTITION_PLAN_SCHEMA,
    RSLEEP_RESO_FORMAT_CONVENTION,
    RSLEEP_SORT_PROJECTION_CONVENTION,
    RSLEEP_SUPPORTED_TRAILER_VARIANTS,
    RSLEEP_TRANSFORMATION_MANIFEST_SCHEMA,
    RSLEEP_TRANSFORM_CONVENTION_NOTE,
    RSLEEP_UNIT_CELL_COMPATIBILITY_EPS,
    _build_rsleep_transformation_manifest_from_audit,
    _gemmi_formatted_reso_card_and_decimals,
    _gemmi_read_mtz_from_bytes,
    _validate_and_resolve_mtz_symmetry,
    _validate_mtz_serialized_extent_and_trailer,
    audit_rsleep_comparative_packet,
    audit_rsleep_mtz_derivative,
    build_rsleep_custodian_seal,
    compute_rsleep_hkl_rank_hex,
    compute_rsleep_shell_quotas,
    derive_rsleep_seed_hex,
    encode_rsleep_rank_message,
    freeze_rsleep_comparative_schedule,
    plan_rsleep_partition,
    sign_rsleep_custody_event,
    transform_rsleep_mtz_derivative,
    verify_rsleep_comparative_schedule,
    verify_rsleep_custodian_seal,
    verify_rsleep_custody_ordering_contract,
    verify_rsleep_partition_plan,
    verify_rsleep_transformation_manifest,
)

GOLDEN_SEED_AND_RANK_VECTORS: tuple[dict[str, Any], ...] = (
    {
        "parent_mtz_sha256": (
            "0000000000000000000000000000000000000000000000000000000000000000"
        ),
        "seed_hex": (
            "c510c9e1c8c7b4554e16aecfc80e21588e0118f18fd728b28e14dabac9d8bf45"
        ),
        "sample_ranks": (
            {
                "shell_id": 1,
                "hkl": (1, 0, 0),
                "message_ascii": '["rsleep-rank-v1",1,[1,0,0]]',
                "rank_digest_hex": (
                    "e763a1d1ad5b303869072e5e92d8b78445b8becc89d2586d3625d70b4d4c6a0a"
                ),
            },
            {
                "shell_id": 1,
                "hkl": (61, 0, 0),
                "message_ascii": '["rsleep-rank-v1",1,[61,0,0]]',
                "rank_digest_hex": (
                    "cfc740006472fe852329db6f58190225c3586391600a1c75eb03521d0e02d4f2"
                ),
            },
            {
                "shell_id": 20,
                "hkl": (-4, 7, 12),
                "message_ascii": '["rsleep-rank-v1",20,[-4,7,12]]',
                "rank_digest_hex": (
                    "228bcf56ef29e2245682de59a57226d6ef108499cd61d2af233ce75d35173c13"
                ),
            },
        ),
    },
    {
        "parent_mtz_sha256": (
            "8a0de508eb304b3a7a65b1664cd58249706db8031e004bae18a986b3f9922be7"
        ),
        "seed_hex": (
            "ea433625bbc8ef9c1e92c0506586f39070011719a0138a2ec294ab8e363814b2"
        ),
        "sample_ranks": (
            {
                "shell_id": 1,
                "hkl": (1, 0, 0),
                "message_ascii": '["rsleep-rank-v1",1,[1,0,0]]',
                "rank_digest_hex": (
                    "d89963fc035b448898d69e1ce41a595117e202bd27630f24f9433e2c62c001ac"
                ),
            },
            {
                "shell_id": 1,
                "hkl": (61, 0, 0),
                "message_ascii": '["rsleep-rank-v1",1,[61,0,0]]',
                "rank_digest_hex": (
                    "84180b3c02dce4e17ac670715a4e0c094b6616a38929e7464aae15d2f66aef6d"
                ),
            },
            {
                "shell_id": 20,
                "hkl": (-4, 7, 12),
                "message_ascii": '["rsleep-rank-v1",20,[-4,7,12]]',
                "rank_digest_hex": (
                    "175aa0483b50af5bc525e884f3b997e5802a301447e76ef8ed3fc5dfa16f3146"
                ),
            },
        ),
    },
)

GOLDEN_QUOTA_VECTORS: tuple[dict[str, Any], ...] = (
    {
        "work_count": 1000,
        "total_sleep_count": 50,
        "shell_sizes": [50] * 20,
        "shell_sleep_quotas": [3] * 10 + [2] * 10,
    },
    {
        "work_count": 1009,
        "total_sleep_count": 50,
        "shell_sizes": [51] * 9 + [50] * 11,
        "shell_sleep_quotas": [3] * 10 + [2] * 10,
    },
    {
        "work_count": 1010,
        "total_sleep_count": 51,
        "shell_sizes": [51] * 10 + [50] * 10,
        "shell_sleep_quotas": [3] * 11 + [2] * 9,
    },
    {
        "work_count": 1020,
        "total_sleep_count": 51,
        "shell_sizes": [51] * 20,
        "shell_sleep_quotas": [3] * 11 + [2] * 9,
    },
    {
        "work_count": 1040,
        "total_sleep_count": 52,
        "shell_sizes": [52] * 20,
        "shell_sleep_quotas": [3] * 12 + [2] * 8,
    },
)


def _pad80(card: str) -> bytes:
    encoded = card.encode("ascii")
    if len(encoded) > 80:
        raise ValueError(f"MTZ header card exceeds 80 bytes: {card!r}")
    return encoded.ljust(80, b" ")


_SYMM_PART_RE = re.compile(r"[+-]?[XYZ](?:[+-](?:\d+/[1-9]\d*|\d+))?\Z")


def _format_op_for_mtz_symm(op: gemmi.Op) -> str:
    """Format a ``gemmi.Op`` via ``op.triplet()`` after verifying exact ``Op.DEN`` rotation scaling."""
    den = int(gemmi.Op.DEN)
    for row in op.rot:
        nonzero = [coeff for coeff in row if coeff != 0]
        if len(nonzero) != 1 or nonzero[0] not in (-den, den):
            raise ValueError(
                f"Unsupported rotation row {row!r} (expected single +/-{den} entry) "
                f"in {op.triplet()!r}"
            )
    formatted = "".join(op.triplet().split()).upper()
    components = formatted.split(",")
    if len(components) != 3 or any(
        _SYMM_PART_RE.fullmatch(part) is None for part in components
    ):
        raise ValueError(
            f"Unsupported SYMM triplet shape {formatted!r} from {op.triplet()!r}"
        )
    return formatted


def _normalize_gemmi_mtz_headers_for_t03(
    raw_mtz_bytes: bytes,
    sg: gemmi.SpaceGroup,
) -> bytes:
    """Normalize Gemmi-emitted MTZ header cards to satisfy ``t03_reflection_retention`` and ``audit_1sar_retained_evidence``."""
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
        clean_cards.append(f"DATASET {ds_id} synthetic_{ds_id}")
        clean_cards.append(f"DCELL {ds_id} {cell_tokens}")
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
    extra_custom_rows: list[tuple[float, float, float, float, float, float]] | None = None,
    reverse_row_order: bool = False,
) -> bytes:
    """Build an in-memory binary MTZ fixture using locked ``gemmi.Mtz``."""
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

    rows: list[list[float]] = []
    idx = 0

    def _next_positive_hkl() -> tuple[float, float, float]:
        nonlocal idx
        idx += 1
        h = float((idx % 17) + 1)
        k = float(((idx // 17) % 17) + 1)
        l_idx = float((idx // (17 * 17)) + 1)
        return h, k, l_idx

    for i in range(free_rows):
        h, k, l_idx = _next_positive_hkl()
        rows.append([h, k, l_idx, 30.0 + float(i % 19), 1.25, float(free_flag_value)])

    for j in range(work_rows):
        h, k, l_idx = _next_positive_hkl()
        if j < zero_f_work_rows:
            f_val = 0.0
        elif j < zero_f_work_rows + negative_f_work_rows:
            f_val = -2.5 - float(j)
        else:
            f_val = 45.0 + float(j % 29)
        rows.append([h, k, l_idx, f_val, 1.5, float(work_flag_value)])

    for _ in range(nan_f_padding_rows):
        h, k, l_idx = _next_positive_hkl()
        rows.append([h, k, l_idx, float("nan"), float("nan"), float("nan")])

    for p in range(nonpositive_sigf_padding_rows):
        h, k, l_idx = _next_positive_hkl()
        bad_sigf = 0.0 if (p % 2 == 0) else -1.0
        rows.append([h, k, l_idx, 15.0, bad_sigf, float(work_flag_value)])

    if extra_custom_rows:
        for custom in extra_custom_rows:
            rows.append([float(x) for x in custom])

    if reverse_row_order:
        rows.reverse()

    arr = np.asarray(rows, dtype=np.float32)
    mtz.set_data(arr)
    raw_bytes = bytes(mtz.write_to_bytes())
    return _normalize_gemmi_mtz_headers_for_t03(raw_bytes, sg)


def _replace_mtz_header_cards(
    blob: bytes,
    keyword: str,
    replacements: list[str],
) -> bytes:
    header_offset = (struct.unpack("<i", blob[4:8])[0] - 1) * 4
    cards = [
        blob[pos : pos + 80].decode("ascii").strip()
        for pos in range(header_offset, len(blob), 80)
    ]
    retained = [
        card
        for card in cards
        if card and card.split()[0] not in {keyword, "END"}
    ]
    updated = [*retained, *replacements, "END"]
    return blob[:header_offset] + b"".join(_pad80(c) for c in updated)


class RsleepPartitionPlannerTests(unittest.TestCase):
    """Hermetic unit tests for Stage 3 R_sleep partition planning and replanning verification."""

    def test_gemmi_op_rotation_representation_and_symm_formatter(self) -> None:
        op_id = gemmi.Op("x,y,z")
        self.assertEqual(op_id.DEN, 24)
        self.assertEqual(op_id.rot, [[24, 0, 0], [0, 24, 0], [0, 0, 24]])
        self.assertEqual(op_id.tran, [0, 0, 0])
        self.assertEqual(op_id.triplet(), "x,y,z")
        self.assertEqual(_format_op_for_mtz_symm(op_id), "X,Y,Z")

        op_neg = gemmi.Op("-x,y,-z")
        self.assertEqual(op_neg.rot, [[-24, 0, 0], [0, 24, 0], [0, 0, -24]])
        self.assertEqual(op_neg.tran, [0, 0, 0])
        self.assertEqual(op_neg.triplet(), "-x,y,-z")
        self.assertEqual(_format_op_for_mtz_symm(op_neg), "-X,Y,-Z")

        op_trans = gemmi.Op("-x+1/2,y+1/2,-z")
        self.assertEqual(op_trans.rot, [[-24, 0, 0], [0, 24, 0], [0, 0, -24]])
        self.assertEqual(op_trans.tran, [12, 12, 0])
        self.assertEqual(op_trans.triplet(), "-x+1/2,y+1/2,-z")
        self.assertEqual(_format_op_for_mtz_symm(op_trans), "-X+1/2,Y+1/2,-Z")

        with self.assertRaisesRegex(ValueError, "Unsupported rotation row"):
            _format_op_for_mtz_symm(gemmi.Op("-x+y,-x,z"))

    def test_golden_seed_and_hkl_rank_vectors_match_exactly(self) -> None:
        for vec in GOLDEN_SEED_AND_RANK_VECTORS:
            parent_sha = vec["parent_mtz_sha256"]
            expected_seed = vec["seed_hex"]
            with self.subTest(parent_mtz_sha256=parent_sha):
                actual_seed = derive_rsleep_seed_hex(parent_sha)
                self.assertEqual(actual_seed, expected_seed)
                for sample in vec["sample_ranks"]:
                    shell_id = sample["shell_id"]
                    hkl = sample["hkl"]
                    msg_bytes = encode_rsleep_rank_message(shell_id, hkl)
                    self.assertEqual(msg_bytes.decode("ascii"), sample["message_ascii"])
                    rank_hex = compute_rsleep_hkl_rank_hex(actual_seed, shell_id, hkl)
                    self.assertEqual(rank_hex, sample["rank_digest_hex"])

    def test_golden_quota_vectors_1000_1009_1010_1020_1040(self) -> None:
        for qvec in GOLDEN_QUOTA_VECTORS:
            work_count = qvec["work_count"]
            with self.subTest(work_count=work_count):
                quota_plan = compute_rsleep_shell_quotas(work_count)
                self.assertEqual(
                    quota_plan["total_sleep_count"],
                    qvec["total_sleep_count"],
                )
                self.assertEqual(
                    quota_plan["shell_sizes"],
                    qvec["shell_sizes"],
                )
                self.assertEqual(
                    quota_plan["shell_sleep_quotas"],
                    qvec["shell_sleep_quotas"],
                )
                self.assertEqual(
                    sum(quota_plan["shell_sizes"]),
                    work_count,
                )
                self.assertEqual(
                    sum(quota_plan["shell_sleep_quotas"]),
                    qvec["total_sleep_count"],
                )
                self.assertEqual(
                    quota_plan["retained_work_count"],
                    work_count - qvec["total_sleep_count"],
                )

    def test_plan_and_verify_synthetic_gemmi_mtz_across_golden_work_counts(self) -> None:
        for qvec in GOLDEN_QUOTA_VECTORS:
            work_rows = qvec["work_count"]
            with self.subTest(work_rows=work_rows):
                mtz_bytes = build_gemmi_synthetic_mtz_bytes(
                    work_rows=work_rows,
                    free_rows=60,
                    zero_f_work_rows=3,
                    negative_f_work_rows=2,
                    nan_f_padding_rows=2,
                    nonpositive_sigf_padding_rows=2,
                )
                mtz_sha = hashlib.sha256(mtz_bytes).hexdigest()
                plan = plan_rsleep_partition(
                    mtz_bytes,
                    expected_parent_mtz_sha256=mtz_sha,
                    input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                    flag_values=(0, 1),
                    free_value=0,
                    synthetic_fixture=True,
                )

                self.assertEqual(plan["schema"], RSLEEP_PARTITION_PLAN_SCHEMA)
                self.assertEqual(plan["convention_version"], RSLEEP_CONVENTION_VERSION)
                self.assertEqual(plan["convention_status"], RSLEEP_CONVENTION_STATUS)
                self.assertIn("Stage 4 freeze", plan["convention_note"])
                self.assertTrue(plan["synthetic_fixture"])
                self.assertEqual(plan["parent_mtz_sha256"], mtz_sha)
                self.assertEqual(plan["seed_hex"], derive_rsleep_seed_hex(mtz_sha))
                self.assertIs(plan["seed_is_public_reproducible_not_secret"], True)

                self.assertEqual(plan["registration_status"], REGISTRATION_STATUS)
                self.assertIs(plan["held_out_enrolled"], False)
                self.assertIs(plan["frozen_result_free"], False)
                self.assertIs(plan["execution_authorized"], False)
                self.assertIs(plan["outcomes_included"], False)
                self.assertIsNone(plan["selected_identifier"])
                self.assertIs(plan["physical_derivative_created"], False)
                self.assertIs(plan["custodian_enclave_locked"], False)

                counts = plan["counts"]
                self.assertEqual(counts["raw_rows"], work_rows + 60 + 4)
                self.assertEqual(counts["eligible_rows"], work_rows + 60)
                self.assertEqual(counts["work_rows"], work_rows)
                self.assertEqual(counts["free_rows"], 60)
                self.assertEqual(counts["sleep_rows"], qvec["total_sleep_count"])
                self.assertEqual(
                    counts["retained_work_rows"],
                    work_rows - qvec["total_sleep_count"],
                )
                self.assertEqual(counts["excluded_or_padding_rows"], 4)
                self.assertEqual(counts["excluded_nonfinite_f"], 2)
                self.assertEqual(counts["excluded_nonpositive_or_nonfinite_sigf"], 2)
                self.assertEqual(counts["zero_f_eligible_rows"], 3)
                self.assertEqual(counts["negative_f_eligible_rows"], 2)
                self.assertEqual(counts["shell_sizes"], qvec["shell_sizes"])
                self.assertEqual(
                    counts["shell_sleep_quotas"],
                    qvec["shell_sleep_quotas"],
                )

                sleep_set = {tuple(x) for x in plan["sleep_hkls"]}
                retained_set = {tuple(x) for x in plan["retained_work_hkls"]}
                work_set = {tuple(x) for x in plan["work_hkls"]}
                free_set = {tuple(x) for x in plan["free_hkls"]}
                excluded_set = {tuple(x) for x in plan["excluded_or_padding_hkls"]}
                parent_all_set = {tuple(x) for x in plan["parent_all_hkls"]}

                self.assertEqual(len(sleep_set), qvec["total_sleep_count"])
                self.assertEqual(len(retained_set), work_rows - qvec["total_sleep_count"])
                self.assertEqual(len(free_set), 60)
                self.assertEqual(len(excluded_set), 4)
                self.assertFalse(sleep_set & free_set)
                self.assertFalse(sleep_set & retained_set)
                self.assertFalse(sleep_set & excluded_set)
                self.assertFalse(free_set & excluded_set)
                self.assertFalse(retained_set & excluded_set)
                self.assertEqual(sleep_set | retained_set, work_set)
                self.assertEqual(work_set | free_set | excluded_set, parent_all_set)

                verified = verify_rsleep_partition_plan(
                    plan,
                    parent_mtz_bytes=mtz_bytes,
                    expected_parent_mtz_sha256=mtz_sha,
                )
                self.assertEqual(verified, plan)

                verified_from_json = verify_rsleep_partition_plan(
                    canonical_json_bytes(plan),
                    parent_mtz_bytes=mtz_bytes,
                    expected_parent_mtz_sha256=mtz_sha,
                )
                self.assertEqual(verified_from_json, plan)

    def test_zero_and_negative_f_are_eligible_and_padding_is_excluded(self) -> None:
        mtz_bytes = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            zero_f_work_rows=10,
            negative_f_work_rows=10,
            nan_f_padding_rows=3,
            nonpositive_sigf_padding_rows=4,
        )
        mtz_sha = hashlib.sha256(mtz_bytes).hexdigest()
        plan = plan_rsleep_partition(
            mtz_bytes,
            expected_parent_mtz_sha256=mtz_sha,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values={0, 1},
            free_value=0,
            synthetic_fixture=True,
        )
        self.assertEqual(plan["counts"]["zero_f_eligible_rows"], 10)
        self.assertEqual(plan["counts"]["negative_f_eligible_rows"], 10)
        self.assertEqual(plan["counts"]["excluded_or_padding_rows"], 7)
        self.assertEqual(len(plan["excluded_or_padding_hkls"]), 7)
        excluded_set = {tuple(x) for x in plan["excluded_or_padding_hkls"]}
        self.assertFalse(excluded_set & {tuple(x) for x in plan["work_hkls"]})
        self.assertFalse(excluded_set & {tuple(x) for x in plan["free_hkls"]})
        self.assertFalse(excluded_set & {tuple(x) for x in plan["sleep_hkls"]})

    def test_wrong_parent_hash_selectors_flags_or_u01_bounds_fail_closed(self) -> None:
        mtz_bytes = build_gemmi_synthetic_mtz_bytes(work_rows=1000, free_rows=50)
        mtz_sha = hashlib.sha256(mtz_bytes).hexdigest()

        with self.assertRaisesRegex(ValueError, "expected_parent_mtz_sha256 mismatch"):
            plan_rsleep_partition(
                mtz_bytes,
                expected_parent_mtz_sha256="0" * 64,
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        with self.assertRaisesRegex(
            ValueError,
            "selected MTZ columns must have F/Q/I types",
        ):
            plan_rsleep_partition(
                mtz_bytes,
                expected_parent_mtz_sha256=mtz_sha,
                input_labels=("WRONG_F", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        with self.assertRaisesRegex(ValueError, "free_value 9 is not a member"):
            plan_rsleep_partition(
                mtz_bytes,
                expected_parent_mtz_sha256=mtz_sha,
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=9,
            )

        with self.assertRaisesRegex(ValueError, "strict int"):
            plan_rsleep_partition(
                mtz_bytes,
                expected_parent_mtz_sha256=mtz_sha,
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values=[True, 1],  # type: ignore[list-item]
                free_value=1,
            )

        too_few_work_mtz = build_gemmi_synthetic_mtz_bytes(work_rows=999, free_rows=50)
        with self.assertRaisesRegex(ValueError, "U01 requires >= 1000"):
            plan_rsleep_partition(
                too_few_work_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(too_few_work_mtz).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        too_few_free_mtz = build_gemmi_synthetic_mtz_bytes(work_rows=1050, free_rows=49)
        with self.assertRaisesRegex(ValueError, "U01 requires >= 50"):
            plan_rsleep_partition(
                too_few_free_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(too_few_free_mtz).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        high_free_frac_mtz = build_gemmi_synthetic_mtz_bytes(work_rows=1000, free_rows=130)
        with self.assertRaisesRegex(ValueError, "outside inclusive U01 bounds"):
            plan_rsleep_partition(
                high_free_frac_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(high_free_frac_mtz).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

    def test_verify_rejects_free_sleep_overlap_and_same_count_different_hkl_forgery(self) -> None:
        mtz_bytes = build_gemmi_synthetic_mtz_bytes(work_rows=1020, free_rows=60)
        mtz_sha = hashlib.sha256(mtz_bytes).hexdigest()
        plan = plan_rsleep_partition(
            mtz_bytes,
            expected_parent_mtz_sha256=mtz_sha,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values={0, 1},
            free_value=0,
            synthetic_fixture=True,
        )

        # 1. Forged receipt with same count and recomputed self-hash, but swapping one
        #    sleep HKL with a retained work HKL in shell 1.
        forged_same_count = copy.deepcopy(plan)
        shell1 = forged_same_count["shells"][0]
        swapped_out_sleep = shell1["sleep_hkls"][0]
        swapped_in_work = shell1["retained_work_hkls"][0]
        shell1["sleep_hkls"][0] = swapped_in_work
        shell1["sleep_hkls"].sort()
        shell1["retained_work_hkls"][0] = swapped_out_sleep
        shell1["retained_work_hkls"].sort()

        all_sleep = [list(x) for x in forged_same_count["sleep_hkls"] if x != swapped_out_sleep]
        all_sleep.append(list(swapped_in_work))
        all_sleep.sort()
        forged_same_count["sleep_hkls"] = all_sleep

        all_retained = [
            list(x) for x in forged_same_count["retained_work_hkls"] if x != swapped_in_work
        ]
        all_retained.append(list(swapped_out_sleep))
        all_retained.sort()
        forged_same_count["retained_work_hkls"] = all_retained

        forged_without_sha = {
            k: v for k, v in forged_same_count.items() if k != "plan_receipt_sha256"
        }
        forged_same_count["plan_receipt_sha256"] = canonical_json_sha256(forged_without_sha)

        with self.assertRaisesRegex(
            ValueError,
            "plan_receipt.sleep_hkls does not match deterministic replanning",
        ):
            verify_rsleep_partition_plan(
                forged_same_count,
                parent_mtz_bytes=mtz_bytes,
                expected_parent_mtz_sha256=mtz_sha,
            )

        # 2. Forged receipt with overlap between free_hkls and sleep_hkls (even with recomputed self-hash).
        forged_overlap = copy.deepcopy(plan)
        free_hkl = forged_overlap["free_hkls"][0]
        forged_overlap["sleep_hkls"][0] = list(free_hkl)
        forged_overlap["sleep_hkls"].sort()
        overlap_without_sha = {
            k: v for k, v in forged_overlap.items() if k != "plan_receipt_sha256"
        }
        forged_overlap["plan_receipt_sha256"] = canonical_json_sha256(overlap_without_sha)

        with self.assertRaisesRegex(
            ValueError,
            "forbidden overlap between free_hkls and sleep_hkls",
        ):
            verify_rsleep_partition_plan(
                forged_overlap,
                parent_mtz_bytes=mtz_bytes,
                expected_parent_mtz_sha256=mtz_sha,
            )

    def test_duplicate_exact_hkl_and_friedel_or_symmetry_equivalents_fail_closed(self) -> None:
        # 1. Exact duplicate HKL in P 1
        dup_exact_mtz = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            extra_custom_rows=[(2.0, 1.0, 1.0, 50.0, 1.5, 1.0)],
        )
        with self.assertRaisesRegex(ValueError, "duplicate reflection key"):
            plan_rsleep_partition(
                dup_exact_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(dup_exact_mtz).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        # 2. Friedel-equivalent duplicate (h, k, l) vs (-h, -k, -l) in P 1
        #    First generated reflection has H=2, K=1, L=1. Its Friedel mate is (-2, -1, -1).
        friedel_mtz = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            spacegroup_name="P 1",
            extra_custom_rows=[(-2.0, -1.0, -1.0, 50.0, 1.5, 1.0)],
        )
        with self.assertRaisesRegex(ValueError, "Friedel-equivalent duplicate reflections"):
            plan_rsleep_partition(
                friedel_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(friedel_mtz).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        # 3. Non-P1 (P 21 21 21) space-group symmetry mate:
        #    Under P 21 21 21, (-X+1/2, -Y, Z+1/2) maps (2, 1, 1) to (-2, -1, 1),
        #    which is a non-Friedel symmetry mate of (2, 1, 1).
        symm_mate_mtz = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            spacegroup_name="P 21 21 21",
            extra_custom_rows=[(-2.0, -1.0, 1.0, 50.0, 1.5, 1.0)],
        )
        with self.assertRaisesRegex(ValueError, "symmetry-equivalent duplicate reflections"):
            plan_rsleep_partition(
                symm_mate_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(symm_mate_mtz).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        # 4. Forbidden origin reflection (0, 0, 0)
        origin_mtz = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            extra_custom_rows=[(0.0, 0.0, 0.0, 50.0, 1.5, 1.0)],
        )
        with self.assertRaisesRegex(ValueError, "origin reflection"):
            plan_rsleep_partition(
                origin_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(origin_mtz).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        # 5a. Inconsistent SYMINF operator count vs SYMM records fails closed in context validation
        base_p1_mtz = build_gemmi_synthetic_mtz_bytes(work_rows=1000, free_rows=50)
        bad_syminf_count_mtz = _replace_mtz_header_cards(
            base_p1_mtz,
            "SYMINF",
            ["SYMINF 4 4 P 19 'P 21 21 21' PG222"],
        )
        with self.assertRaisesRegex(
            ValueError,
            "MTZ context SYMM count or uniqueness disagrees with SYMINF",
        ):
            plan_rsleep_partition(
                bad_syminf_count_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(bad_syminf_count_mtz).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        # 5b. Matching SYMINF operator count (1) but conflicting space-group number/symbol vs SYMM
        bad_syminf_sg_mtz = _replace_mtz_header_cards(
            base_p1_mtz,
            "SYMINF",
            ["SYMINF 1 1 P 19 'P 21 21 21' PG222"],
        )
        with self.assertRaisesRegex(
            ValueError,
            "MTZ SYMINF space-group number 19 conflicts with SYMM operations",
        ):
            plan_rsleep_partition(
                bad_syminf_sg_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(bad_syminf_sg_mtz).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        # 5c. Non-closed symmetry operator set fails closed via GroupOps closure check
        with self.assertRaisesRegex(
            ValueError,
            "not closed under group multiplication",
        ):
            _validate_and_resolve_mtz_symmetry(
                {
                    "cell_a_b_c_alpha_beta_gamma": ["40", "50", "60", "90", "90", "90"],
                    "resolution_limits_inverse_a2": ["0.0001", "0.5"],
                    "symmetry": {
                        "operator_count": 3,
                        "primitive_operator_count": 3,
                        "lattice": "P",
                        "space_group_number": 19,
                        "space_group_symbol": "P212121",
                        "point_group": "222",
                        "operators_xyz": [
                            "X,Y,Z",
                            "-X+1/2,-Y,Z+1/2",
                            "-X,Y+1/2,-Z+1/2",
                        ],
                    },
                }
            )

    def test_syminf_centering_and_setting_symbol_consistency_with_symm_operations(
        self,
    ) -> None:
        # 1. Positive matching controls and equivalent formatting of the same setting:
        #    - P 1 ('P 1', 'P1')
        #    - P 1 21 1 ('P 1 21 1', 'P1211', 'P 21', 'P21')
        #    - P 21 21 21 ('P 21 21 21', 'P212121')
        base_p1_mtz = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            spacegroup_name="P 1",
        )
        for p1_syminf in (
            "SYMINF 1 1 P 1 'P 1' PG1",
            "SYMINF 1 1 P 1 'P1' PG1",
        ):
            with self.subTest(positive_p1=p1_syminf):
                variant_mtz = _replace_mtz_header_cards(
                    base_p1_mtz,
                    "SYMINF",
                    [p1_syminf],
                )
                variant_sha = hashlib.sha256(variant_mtz).hexdigest()
                plan = plan_rsleep_partition(
                    variant_mtz,
                    expected_parent_mtz_sha256=variant_sha,
                    input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                    flag_values={0, 1},
                    free_value=0,
                    synthetic_fixture=True,
                )
                self.assertEqual(plan["parent_mtz_sha256"], variant_sha)
                ctx = plan["crystallographic_context"]
                self.assertEqual(ctx["lattice_type"], "P")
                self.assertEqual(ctx["centering_type"], "P")
                self.assertEqual(ctx["spacegroup_number"], 1)
                self.assertEqual(ctx["spacegroup_hm"], "P 1")
                self.assertEqual(ctx["spacegroup_xhm"], "P 1")
                self.assertEqual(ctx["spacegroup_symbol"], "P1")

        base_p21_mtz = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            spacegroup_name="P 1 21 1",
            cell_params=(40.0, 50.0, 60.0, 90.0, 101.5, 90.0),
        )
        p21_plans: list[dict[str, Any]] = []
        for p21_syminf, expected_compact_sym in (
            ("SYMINF 2 2 P 4 'P 1 21 1' PG2", "P1211"),
            ("SYMINF 2 2 P 4 'P1211' PG2", "P1211"),
            ("SYMINF 2 2 P 4 'P 21' PG2", "P21"),
            ("SYMINF 2 2 P 4 'P21' PG2", "P21"),
        ):
            with self.subTest(positive_p21=p21_syminf):
                variant_mtz = _replace_mtz_header_cards(
                    base_p21_mtz,
                    "SYMINF",
                    [p21_syminf],
                )
                variant_sha = hashlib.sha256(variant_mtz).hexdigest()
                plan = plan_rsleep_partition(
                    variant_mtz,
                    expected_parent_mtz_sha256=variant_sha,
                    input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                    flag_values={0, 1},
                    free_value=0,
                    synthetic_fixture=True,
                )
                self.assertEqual(plan["parent_mtz_sha256"], variant_sha)
                ctx = plan["crystallographic_context"]
                self.assertEqual(ctx["lattice_type"], "P")
                self.assertEqual(ctx["centering_type"], "P")
                self.assertEqual(ctx["spacegroup_number"], 4)
                self.assertEqual(ctx["spacegroup_hm"], "P 1 21 1")
                self.assertEqual(ctx["spacegroup_xhm"], "P 1 21 1")
                self.assertEqual(ctx["spacegroup_symbol"], expected_compact_sym)
                self.assertEqual(
                    ctx["operators_xyz"],
                    ["-X,Y+1/2,-Z", "X,Y,Z"],
                )
                p21_plans.append(plan)

        for variant_plan in p21_plans[1:]:
            self.assertEqual(
                variant_plan["crystallographic_context"]["spacegroup_xhm"],
                p21_plans[0]["crystallographic_context"]["spacegroup_xhm"],
            )
            self.assertEqual(variant_plan["work_hkls"], p21_plans[0]["work_hkls"])
            self.assertEqual(variant_plan["free_hkls"], p21_plans[0]["free_hkls"])

        base_p212121_mtz = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            spacegroup_name="P 21 21 21",
        )
        for p212121_syminf in (
            "SYMINF 4 4 P 19 'P 21 21 21' PG222",
            "SYMINF 4 4 P 19 'P212121' PG222",
        ):
            with self.subTest(positive_p212121=p212121_syminf):
                variant_mtz = _replace_mtz_header_cards(
                    base_p212121_mtz,
                    "SYMINF",
                    [p212121_syminf],
                )
                variant_sha = hashlib.sha256(variant_mtz).hexdigest()
                plan = plan_rsleep_partition(
                    variant_mtz,
                    expected_parent_mtz_sha256=variant_sha,
                    input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                    flag_values={0, 1},
                    free_value=0,
                    synthetic_fixture=True,
                )
                self.assertEqual(plan["parent_mtz_sha256"], variant_sha)
                ctx = plan["crystallographic_context"]
                self.assertEqual(ctx["lattice_type"], "P")
                self.assertEqual(ctx["centering_type"], "P")
                self.assertEqual(ctx["spacegroup_number"], 19)
                self.assertEqual(ctx["spacegroup_hm"], "P 21 21 21")
                self.assertEqual(ctx["spacegroup_xhm"], "P 21 21 21")
                self.assertEqual(ctx["spacegroup_symbol"], "P212121")

        # 2. Negative centering mismatch (#1431):
        #    Identity-only P 1 (SYMM X,Y,Z) with declared 'I' centering in SYMINF must reject.
        bad_centering_mtz = _replace_mtz_header_cards(
            base_p1_mtz,
            "SYMINF",
            ["SYMINF 1 1 I 1 'P 1' PG1"],
        )
        with self.assertRaisesRegex(
            ValueError,
            "MTZ SYMINF declared lattice/centering 'I' conflicts with SYMM-derived centering 'P'",
        ):
            plan_rsleep_partition(
                bad_centering_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(bad_centering_mtz).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        # 3. Negative setting mismatch with identical space-group number and operator count (#1431):
        #    P 1 21 1 operations (X,Y,Z and -X,Y+1/2,-Z) with 'P 1 1 21' symbol in SYMINF
        #    must reject despite sharing space-group number 4 and operator count 2.
        bad_setting_p1121_on_p1211_ops_mtz = _replace_mtz_header_cards(
            base_p21_mtz,
            "SYMINF",
            ["SYMINF 2 2 P 4 'P 1 1 21' PG2"],
        )
        with self.assertRaisesRegex(
            ValueError,
            r"MTZ SYMINF space-group symbol 'P1121' \(setting 'P 1 1 21', number 4\) "
            r"conflicts with SYMM operations \(resolved setting 'P 1 21 1', number 4\)",
        ):
            plan_rsleep_partition(
                bad_setting_p1121_on_p1211_ops_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(
                    bad_setting_p1121_on_p1211_ops_mtz
                ).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

        # 4. Converse setting mismatch: P 1 1 21 operations (X,Y,Z and -X,-Y,Z+1/2)
        #    with 'P 1 21 1' or 'P 21' symbol must also reject.
        for mismatched_symbol in ("P1211", "P21"):
            with self.subTest(converse_setting_mismatch=mismatched_symbol):
                with self.assertRaisesRegex(
                    ValueError,
                    r"conflicts with SYMM operations \(resolved setting 'P 1 1 21', number 4\)",
                ):
                    _validate_and_resolve_mtz_symmetry(
                        {
                            "cell_a_b_c_alpha_beta_gamma": [
                                "40",
                                "50",
                                "60",
                                "90",
                                "90",
                                "101.5",
                            ],
                            "resolution_limits_inverse_a2": ["0.0001", "0.5"],
                            "symmetry": {
                                "operator_count": 2,
                                "primitive_operator_count": 2,
                                "lattice": "P",
                                "space_group_number": 4,
                                "space_group_symbol": mismatched_symbol,
                                "point_group": "2",
                                "operators_xyz": [
                                    "X,Y,Z",
                                    "-X,-Y,Z+1/2",
                                ],
                            },
                        }
                    )

        # 5. Unrecognized space-group symbol in SYMINF fails closed.
        bad_symbol_mtz = _replace_mtz_header_cards(
            base_p1_mtz,
            "SYMINF",
            ["SYMINF 1 1 P 1 'NOTASG' PG1"],
        )
        with self.assertRaisesRegex(
            ValueError,
            "MTZ SYMINF space-group symbol 'NOTASG' could not be resolved and conflicts with SYMM operations",
        ):
            plan_rsleep_partition(
                bad_symbol_mtz,
                expected_parent_mtz_sha256=hashlib.sha256(bad_symbol_mtz).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
            )

    @staticmethod
    def _rehash_plan_receipt(plan_doc: dict[str, Any]) -> dict[str, Any]:
        body = {k: v for k, v in plan_doc.items() if k != "plan_receipt_sha256"}
        plan_doc["plan_receipt_sha256"] = canonical_json_sha256(body)
        return plan_doc

    def test_unit_cell_metric_compatibility_and_point_group_consistency(self) -> None:
        # 1. Valid orthorhombic P 21 21 21 with (90, 90, 90) angles passes both
        # planner and replanner and records point_group == "222" and eps == 0.001.
        valid_ortho_mtz = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            spacegroup_name="P 21 21 21",
            cell_params=(30.0, 40.0, 50.0, 90.0, 90.0, 90.0),
        )
        valid_ortho_sha = hashlib.sha256(valid_ortho_mtz).hexdigest()
        ortho_plan = plan_rsleep_partition(
            valid_ortho_mtz,
            expected_parent_mtz_sha256=valid_ortho_sha,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values={0, 1},
            free_value=0,
            synthetic_fixture=True,
        )
        self.assertEqual(
            ortho_plan["crystallographic_context"]["point_group"],
            "222",
        )
        self.assertEqual(
            ortho_plan["crystallographic_context"][
                "unit_cell_compatible_with_spacegroup_eps"
            ],
            RSLEEP_UNIT_CELL_COMPATIBILITY_EPS,
        )
        verified_ortho = verify_rsleep_partition_plan(
            ortho_plan,
            parent_mtz_bytes=valid_ortho_mtz,
            expected_parent_mtz_sha256=valid_ortho_sha,
        )
        self.assertEqual(verified_ortho, ortho_plan)

        # 2. Valid monoclinic P 1 21 1 / P 21 with beta = 101.5 != 90 passes both
        # planner and replanner (not all space groups require 90-degree angles).
        valid_mono_mtz = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            spacegroup_name="P 1 21 1",
            cell_params=(40.0, 50.0, 60.0, 90.0, 101.5, 90.0),
        )
        valid_mono_sha = hashlib.sha256(valid_mono_mtz).hexdigest()
        mono_plan = plan_rsleep_partition(
            valid_mono_mtz,
            expected_parent_mtz_sha256=valid_mono_sha,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values={0, 1},
            free_value=0,
            synthetic_fixture=True,
        )
        self.assertEqual(
            mono_plan["crystallographic_context"]["point_group"],
            "2",
        )
        self.assertEqual(
            mono_plan["crystallographic_context"][
                "unit_cell_compatible_with_spacegroup_eps"
            ],
            RSLEEP_UNIT_CELL_COMPATIBILITY_EPS,
        )
        verified_mono = verify_rsleep_partition_plan(
            mono_plan,
            parent_mtz_bytes=valid_mono_mtz,
            expected_parent_mtz_sha256=valid_mono_sha,
        )
        self.assertEqual(verified_mono, mono_plan)

        # 3. Incompatible orthorhombic P 21 21 21 with CELL and matching DCELL
        # (30, 40, 50, 90, 101.5, 90) is rejected by both planner and replanner (#1434).
        incompatible_ortho_mtz = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            spacegroup_name="P 21 21 21",
            cell_params=(30.0, 40.0, 50.0, 90.0, 101.5, 90.0),
        )
        incompatible_ortho_sha = hashlib.sha256(incompatible_ortho_mtz).hexdigest()
        with self.assertRaisesRegex(
            ValueError,
            r"MTZ unit cell \(30\.0, 40\.0, 50\.0, 90\.0, 101\.5, 90\.0\) is metrically incompatible with resolved space group 'P 21 21 21'",
        ):
            plan_rsleep_partition(
                incompatible_ortho_mtz,
                expected_parent_mtz_sha256=incompatible_ortho_sha,
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
                synthetic_fixture=True,
            )
        forged_incompatible_plan = copy.deepcopy(ortho_plan)
        forged_incompatible_plan["parent_mtz_sha256"] = incompatible_ortho_sha
        forged_incompatible_plan = self._rehash_plan_receipt(
            forged_incompatible_plan
        )
        with self.assertRaisesRegex(
            ValueError,
            r"MTZ unit cell \(30\.0, 40\.0, 50\.0, 90\.0, 101\.5, 90\.0\) is metrically incompatible with resolved space group 'P 21 21 21'",
        ):
            verify_rsleep_partition_plan(
                forged_incompatible_plan,
                parent_mtz_bytes=incompatible_ortho_mtz,
                expected_parent_mtz_sha256=incompatible_ortho_sha,
            )

        # 4. Valid P 1 with PG1 passes, while P 1 with mutated PG222 is rejected
        # by both planner and replanner (#1431).
        valid_p1_mtz = build_gemmi_synthetic_mtz_bytes(
            work_rows=1000,
            free_rows=50,
            spacegroup_name="P 1",
            cell_params=(31.2, 42.5, 53.8, 84.0, 97.5, 106.0),
        )
        valid_p1_sha = hashlib.sha256(valid_p1_mtz).hexdigest()
        p1_plan = plan_rsleep_partition(
            valid_p1_mtz,
            expected_parent_mtz_sha256=valid_p1_sha,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values={0, 1},
            free_value=0,
            synthetic_fixture=True,
        )
        self.assertEqual(
            p1_plan["crystallographic_context"]["point_group"],
            "1",
        )
        verified_p1 = verify_rsleep_partition_plan(
            p1_plan,
            parent_mtz_bytes=valid_p1_mtz,
            expected_parent_mtz_sha256=valid_p1_sha,
        )
        self.assertEqual(verified_p1, p1_plan)

        pg_conflict_p1_mtz = _replace_mtz_header_cards(
            valid_p1_mtz,
            "SYMINF",
            ["SYMINF 1 1 P 1 'P 1' PG222"],
        )
        pg_conflict_p1_sha = hashlib.sha256(pg_conflict_p1_mtz).hexdigest()
        with self.assertRaisesRegex(
            ValueError,
            "MTZ SYMINF point group '222' conflicts with SYMM-derived space group 'P 1' \\(expected point group '1'\\)",
        ):
            plan_rsleep_partition(
                pg_conflict_p1_mtz,
                expected_parent_mtz_sha256=pg_conflict_p1_sha,
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values={0, 1},
                free_value=0,
                synthetic_fixture=True,
            )
        forged_pg_plan = copy.deepcopy(p1_plan)
        forged_pg_plan["parent_mtz_sha256"] = pg_conflict_p1_sha
        forged_pg_plan = self._rehash_plan_receipt(forged_pg_plan)
        with self.assertRaisesRegex(
            ValueError,
            "MTZ SYMINF point group '222' conflicts with SYMM-derived space group 'P 1' \\(expected point group '1'\\)",
        ):
            verify_rsleep_partition_plan(
                forged_pg_plan,
                parent_mtz_bytes=pg_conflict_p1_mtz,
                expected_parent_mtz_sha256=pg_conflict_p1_sha,
            )

        # 5. Tampering with unit_cell_compatible_with_spacegroup_eps or convention_note
        # in the receipt is rejected even if plan_receipt_sha256 is recomputed.
        tampered_eps = copy.deepcopy(ortho_plan)
        tampered_eps["crystallographic_context"][
            "unit_cell_compatible_with_spacegroup_eps"
        ] = 25.0
        tampered_eps = self._rehash_plan_receipt(tampered_eps)
        with self.assertRaisesRegex(
            ValueError,
            r"unit_cell_compatible_with_spacegroup_eps is fixed at 0\.001 and is not caller-authoritative",
        ):
            verify_rsleep_partition_plan(
                tampered_eps,
                parent_mtz_bytes=valid_ortho_mtz,
                expected_parent_mtz_sha256=valid_ortho_sha,
            )

        tampered_note = copy.deepcopy(ortho_plan)
        tampered_note["convention_note"] = "tampered note"
        tampered_note = self._rehash_plan_receipt(tampered_note)
        with self.assertRaisesRegex(
            ValueError,
            "plan_receipt.convention_note does not match authoritative RSLEEP_CONVENTION_NOTE",
        ):
            verify_rsleep_partition_plan(
                tampered_note,
                parent_mtz_bytes=valid_ortho_mtz,
                expected_parent_mtz_sha256=valid_ortho_sha,
            )

    def test_deterministic_planning_and_shell_resolution_ordering(self) -> None:
        mtz_bytes = build_gemmi_synthetic_mtz_bytes(
            work_rows=1010,
            free_rows=55,
            spacegroup_name="P 21 21 21",
        )
        mtz_sha = hashlib.sha256(mtz_bytes).hexdigest()
        plan_a = plan_rsleep_partition(
            mtz_bytes,
            expected_parent_mtz_sha256=mtz_sha,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values={0, 1},
            free_value=0,
            synthetic_fixture=True,
        )
        plan_b = plan_rsleep_partition(
            mtz_bytes,
            expected_parent_mtz_sha256=mtz_sha,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        self.assertEqual(canonical_json_bytes(plan_a), canonical_json_bytes(plan_b))

        shells = plan_a["shells"]
        self.assertEqual(len(shells), 20)
        for idx in range(len(shells) - 1):
            curr_shell = shells[idx]
            next_shell = shells[idx + 1]
            self.assertEqual(curr_shell["shell_id"], idx + 1)
            self.assertLessEqual(curr_shell["inv_d2_min"], curr_shell["inv_d2_max"])
            self.assertLessEqual(curr_shell["inv_d2_max"], next_shell["inv_d2_min"])
            self.assertGreaterEqual(
                curr_shell["d_max_angstrom"],
                curr_shell["d_min_angstrom"],
            )
            self.assertGreaterEqual(
                curr_shell["d_min_angstrom"],
                next_shell["d_max_angstrom"],
            )

    def test_forged_readiness_flags_and_input_immutability(self) -> None:
        mtz_bytes = build_gemmi_synthetic_mtz_bytes(work_rows=1000, free_rows=50)
        mtz_sha = hashlib.sha256(mtz_bytes).hexdigest()
        labels = ["FOBS", "SIGFOBS", "R-free-flags"]
        flags = [1, 0]
        labels_before = list(labels)
        flags_before = list(flags)

        plan = plan_rsleep_partition(
            mtz_bytes,
            expected_parent_mtz_sha256=mtz_sha,
            input_labels=labels,
            flag_values=flags,
            free_value=0,
            synthetic_fixture=True,
        )
        self.assertEqual(labels, labels_before)
        self.assertEqual(flags, flags_before)

        plan_before = copy.deepcopy(plan)
        verified = verify_rsleep_partition_plan(
            plan,
            parent_mtz_bytes=mtz_bytes,
            expected_parent_mtz_sha256=mtz_sha,
        )
        self.assertEqual(plan, plan_before)
        self.assertEqual(verified, plan_before)

        for forged_key, forged_val in (
            ("held_out_enrolled", True),
            ("frozen_result_free", True),
            ("execution_authorized", True),
            ("outcomes_included", True),
            ("physical_derivative_created", True),
            ("custodian_enclave_locked", True),
            ("seed_is_public_reproducible_not_secret", False),
            ("registration_status", "frozen_result_free"),
            ("selected_identifier", "claude-3-7-sonnet"),
        ):
            with self.subTest(forged_key=forged_key):
                tampered = copy.deepcopy(plan)
                tampered[forged_key] = forged_val
                with self.assertRaises(ValueError):
                    verify_rsleep_partition_plan(
                        tampered,
                        parent_mtz_bytes=mtz_bytes,
                        expected_parent_mtz_sha256=mtz_sha,
                    )


def build_complete_gemmi_mtz_bytes(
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
    include_ancillary_columns: bool = False,
    columns_spec: Sequence[tuple[str, str, int]] | None = None,
    datasets_spec: Sequence[tuple[int, str, str, str, str]] | None = None,
    extra_custom_rows: Sequence[tuple[int, int, int, float, float, float]] | None = None,
    u32_word_overrides: Sequence[tuple[tuple[int, int, int], str, int]] | None = None,
    reso_card_override: str | None = None,
    sort_card_override: str | None = "SORT 1 2 3 0 0",
    sort_rows_by_hkl: bool = False,
    title_card: str = "TITLE synthetic_stage3_rsleep_complete_fixture",
) -> bytes:
    """Build a complete-metadata in-memory MTZ fixture via locked ``gemmi.Mtz``.

    Unlike :func:`build_gemmi_synthetic_mtz_bytes` (which strips ``PROJECT``, ``CRYSTAL``, and
    ``DWAVEL`` for partition-planner tests), this builder emits complete dataset metadata
    (``PROJECT``, ``CRYSTAL``, ``DATASET``, ``DCELL``, ``DWAVEL``) and locked Gemmi 12-decimal
    ``RESO`` cards, supports sparse dataset IDs and interleaved non-whitelisted columns, and
    allows direct ``<I`` 32-bit unsigned integer word overrides in the reflection table.
    """
    sg = gemmi.find_spacegroup_by_name(spacegroup_name)
    if sg is None:
        raise ValueError(f"Unknown space group {spacegroup_name!r}")
    unit_cell = gemmi.UnitCell(*cell_params)

    if columns_spec is None:
        if include_ancillary_columns:
            columns_spec = (
                ("H", "H", 0),
                ("K", "H", 0),
                ("L", "H", 0),
                ("HLA", "A", 1),
                ("HLB", "A", 1),
                (f_label, "F", 1),
                (sigf_label, "Q", 1),
                ("F_ALT", "F", 1),
                ("SIGF_ALT", "Q", 1),
                (flag_label, "I", 1),
                ("PHIC", "P", 1),
                ("FOM", "W", 1),
            )
        else:
            columns_spec = (
                ("H", "H", 0),
                ("K", "H", 0),
                ("L", "H", 0),
                (f_label, "F", 1),
                (sigf_label, "Q", 1),
                (flag_label, "I", 1),
            )

    if datasets_spec is None:
        datasets_spec = (
            (0, "HKLIN", "HKLIN", "HKLIN", "0.00000"),
            (1, "synthetic_proj", "synthetic_xtal", "synthetic_ds", "0.97950"),
        )

    mtz = gemmi.Mtz(with_base=False)
    mtz.spacegroup = sg
    mtz.set_cell_for_all(unit_cell)

    for ds_id, proj_name, xtal_name, ds_name, dwavel_str in datasets_spec:
        ds = mtz.add_dataset(ds_name)
        ds.id = int(ds_id)
        ds.project_name = proj_name
        ds.crystal_name = xtal_name
        ds.dataset_name = ds_name
        ds.cell = unit_cell
        ds.wavelength = float(Decimal(dwavel_str))

    for col_label, col_type, col_ds_id in columns_spec:
        mtz.add_column(col_label, col_type, dataset_id=int(col_ds_id))

    base_rows: list[tuple[int, int, int, float, float, float]] = []
    idx = 0

    def _next_positive_hkl() -> tuple[int, int, int]:
        nonlocal idx
        idx += 1
        h = (idx % 17) + 1
        k = ((idx // 17) % 17) + 1
        l_idx = (idx // (17 * 17)) + 1
        return h, k, l_idx

    for i in range(free_rows):
        h, k, l_idx = _next_positive_hkl()
        base_rows.append(
            (h, k, l_idx, 30.0 + float(i % 19), 1.25, float(free_flag_value))
        )

    for j in range(work_rows):
        h, k, l_idx = _next_positive_hkl()
        if j < zero_f_work_rows:
            f_val = 0.0
        elif j < zero_f_work_rows + negative_f_work_rows:
            f_val = -2.5 - float(j)
        else:
            f_val = 45.0 + float(j % 29)
        base_rows.append((h, k, l_idx, f_val, 1.5, float(work_flag_value)))

    for _ in range(nan_f_padding_rows):
        h, k, l_idx = _next_positive_hkl()
        base_rows.append(
            (h, k, l_idx, float("nan"), float("nan"), float("nan"))
        )

    for p in range(nonpositive_sigf_padding_rows):
        h, k, l_idx = _next_positive_hkl()
        bad_sigf = 0.0 if (p % 2 == 0) else -1.0
        base_rows.append((h, k, l_idx, 15.0, bad_sigf, float(work_flag_value)))

    if extra_custom_rows:
        for custom in extra_custom_rows:
            base_rows.append(
                (
                    int(custom[0]),
                    int(custom[1]),
                    int(custom[2]),
                    float(custom[3]),
                    float(custom[4]),
                    float(custom[5]),
                )
            )

    if sort_rows_by_hkl:
        base_rows.sort(key=lambda r: (int(r[0]), int(r[1]), int(r[2])))

    ncols = len(columns_spec)
    nrows = len(base_rows)
    col_labels = [c[0] for c in columns_spec]
    col_idx_by_label = {lbl: idx_c for idx_c, lbl in enumerate(col_labels)}

    full_rows: list[list[float]] = []
    hkl_to_row_idx: dict[tuple[int, int, int], int] = {}
    inv_d2_values: list[float] = []

    for row_idx, (h, k, l_idx, f_val, sigf_val, flag_val) in enumerate(base_rows):
        hkl = (int(h), int(k), int(l_idx))
        hkl_to_row_idx[hkl] = row_idx
        inv_d2_values.append(float(unit_cell.calculate_1_d2([h, k, l_idx])))
        row_vals: list[float] = []
        for col_pos, (c_lbl, c_type, _) in enumerate(columns_spec):
            if c_lbl == "H":
                row_vals.append(float(h))
            elif c_lbl == "K":
                row_vals.append(float(k))
            elif c_lbl == "L":
                row_vals.append(float(l_idx))
            elif c_lbl == f_label:
                row_vals.append(float(f_val))
            elif c_lbl == sigf_label:
                row_vals.append(float(sigf_val))
            elif c_lbl == flag_label:
                row_vals.append(float(flag_val))
            elif c_type == "A":
                row_vals.append(0.1 * float((row_idx + col_pos) % 7))
            elif c_type in {"F", "Q"}:
                row_vals.append(10.0 + float((row_idx + col_pos) % 13))
            elif c_type == "P":
                row_vals.append(float((row_idx * 15) % 360))
            elif c_type == "W":
                row_vals.append(0.85)
            else:
                row_vals.append(1.0)
        full_rows.append(row_vals)

    arr = np.asarray(full_rows, dtype=np.float32)
    mtz.set_data(arr)
    if int(mtz.nreflections) != nrows:
        raise ValueError(
            f"Gemmi Mtz.nreflections ({mtz.nreflections}) != expected nrows ({nrows})."
        )
    mtz.update_reso()
    raw_bytes = bytes(mtz.write_to_bytes())

    header_offset = (struct.unpack("<i", raw_bytes[4:8])[0] - 1) * 4
    table_bytearray = bytearray(raw_bytes[80:header_offset])

    if u32_word_overrides:
        for hkl_key, target_lbl, u32_word in u32_word_overrides:
            r_idx = hkl_to_row_idx[tuple(int(x) for x in hkl_key)]
            c_idx = col_idx_by_label[target_lbl]
            word_offset = (r_idx * ncols + c_idx) * 4
            table_bytearray[word_offset : word_offset + 4] = struct.pack(
                "<I", int(u32_word) & 0xFFFFFFFF
            )

    raw_cards = [
        raw_bytes[pos : pos + 80].decode("ascii").strip()
        for pos in range(header_offset, len(raw_bytes), 80)
    ]
    cell_card = next((c for c in raw_cards if c.startswith("CELL ")), None)
    if cell_card is None:
        raise ValueError("Gemmi MTZ bytes lacked CELL record.")
    cell_tokens = " ".join(cell_card.split()[1:])

    group_ops = sg.operations()
    nsym = len(group_ops)
    nsymp = len(group_ops.sym_ops)
    latt = sg.centring_type()
    sg_num = sg.number
    sg_hm = sg.hm
    pg_hm = sg.point_group_hm()
    syminf_card = f"SYMINF {nsym} {nsymp} {latt} {sg_num} '{sg_hm}' PG{pg_hm}"
    symm_cards = [f"SYMM {_format_op_for_mtz_symm(op)}" for op in group_ops]

    gemmi_reso_card = next((c for c in raw_cards if c.startswith("RESO ")), None)
    if gemmi_reso_card is None:
        raise ValueError("Gemmi MTZ bytes lacked RESO record.")
    reso_card = (
        reso_card_override
        if reso_card_override is not None
        else gemmi_reso_card
    )

    column_cards: list[str] = []
    for col_idx, (c_lbl, c_type, c_ds_id) in enumerate(columns_spec):
        finite_vals: list[float] = []
        for r_idx in range(nrows):
            word_offset = (r_idx * ncols + col_idx) * 4
            word_bytes = bytes(table_bytearray[word_offset : word_offset + 4])
            u32_val = struct.unpack("<I", word_bytes)[0]
            if (u32_val & 0x7F800000) != 0x7F800000:
                finite_vals.append(float(struct.unpack("<f", word_bytes)[0]))
        if finite_vals:
            cmin_str = f"{min(finite_vals):.4f}"
            cmax_str = f"{max(finite_vals):.4f}"
        else:
            cmin_str = "0.0"
            cmax_str = "0.0"
        column_cards.append(
            f"COLUMN {c_lbl} {c_type} {cmin_str} {cmax_str} {int(c_ds_id)}"
        )

    header_cards: list[str] = [
        "VERS MTZ:V1.1",
        title_card,
        f"NCOL {ncols} {nrows} 0",
        f"CELL {cell_tokens}",
        *([sort_card_override] if sort_card_override is not None else []),
        syminf_card,
        *symm_cards,
        reso_card,
        "VALM NAN",
        *column_cards,
        f"NDIF {len(datasets_spec)}",
    ]
    for ds_id, proj_name, xtal_name, ds_name, dwavel_str in datasets_spec:
        header_cards.extend(
            [
                f"PROJECT {int(ds_id)} {proj_name}",
                f"CRYSTAL {int(ds_id)} {xtal_name}",
                f"DATASET {int(ds_id)} {ds_name}",
                f"DCELL {int(ds_id)} {cell_tokens}",
                f"DWAVEL {int(ds_id)} {dwavel_str}",
            ]
        )
    header_cards.append("END")

    preamble = bytearray(raw_bytes[:80])
    preamble[:4] = b"MTZ "
    preamble[4:8] = struct.pack("<i", (80 + len(table_bytearray)) // 4 + 1)
    preamble[8:12] = bytes.fromhex("44410000")
    return (
        bytes(preamble)
        + bytes(table_bytearray)
        + b"".join(_pad80(c) for c in header_cards)
    )


def _replace_single_mtz_header_card_in_place(
    blob: bytes,
    old_card: str,
    new_card: str,
) -> bytes:
    """Replace a single 80-byte MTZ header card matching ``old_card.strip()`` in its original position.

    Preserves all other header cards, dataset-block ordering, raw reflection words, ``END``,
    and any trailing bytes after ``END``.
    """
    header_offset = (struct.unpack("<i", blob[4:8])[0] - 1) * 4
    target = old_card.strip()
    out = bytearray(blob)
    for pos in range(header_offset, len(blob), 80):
        rec = blob[pos : pos + 80]
        if len(rec) != 80:
            break
        line = rec.decode("ascii").strip()
        if line == target:
            out[pos : pos + 80] = _pad80(new_card)
            return bytes(out)
        if line == "END":
            break
    raise KeyError(f"Header card {target!r} not found before END in MTZ blob.")


def _read_mtz_u32_word_by_hkl_and_label(
    blob: bytes,
    hkl: tuple[int, int, int],
    label: str,
) -> int:
    """Extract a single 32-bit unsigned integer word ``<I`` by ``(hkl, column_label)`` from an MTZ blob."""
    header_offset = (struct.unpack("<i", blob[4:8])[0] - 1) * 4
    cards = [
        blob[pos : pos + 80].decode("ascii").strip()
        for pos in range(header_offset, len(blob), 80)
    ]
    ncol_card = next(c for c in cards if c.startswith("NCOL "))
    _, ncols_str, nrows_str, *_ = ncol_card.split()
    ncols = int(ncols_str)
    nrows = int(nrows_str)
    col_labels = [
        c.split()[1] for c in cards if c.startswith("COLUMN ")
    ]
    col_idx = col_labels.index(label)
    target_hkl = (int(hkl[0]), int(hkl[1]), int(hkl[2]))
    for r_idx in range(nrows):
        row_start = 80 + r_idx * ncols * 4
        h_f, k_f, l_f = struct.unpack("<fff", blob[row_start : row_start + 12])
        if (int(h_f), int(k_f), int(l_f)) == target_hkl:
            word_pos = row_start + col_idx * 4
            return int(struct.unpack("<I", blob[word_pos : word_pos + 4])[0])
    raise KeyError(f"HKL {target_hkl} not found in MTZ blob.")


def _overwrite_mtz_u32_word_by_hkl_and_label(
    blob: bytes,
    hkl: tuple[int, int, int],
    label: str,
    new_u32_word: int,
) -> bytes:
    """Return a copy of ``blob`` with one ``(hkl, label)`` 32-bit word overwritten by ``new_u32_word``."""
    header_offset = (struct.unpack("<i", blob[4:8])[0] - 1) * 4
    cards = [
        blob[pos : pos + 80].decode("ascii").strip()
        for pos in range(header_offset, len(blob), 80)
    ]
    ncol_card = next(c for c in cards if c.startswith("NCOL "))
    _, ncols_str, nrows_str, *_ = ncol_card.split()
    ncols = int(ncols_str)
    nrows = int(nrows_str)
    col_labels = [
        c.split()[1] for c in cards if c.startswith("COLUMN ")
    ]
    col_idx = col_labels.index(label)
    target_hkl = (int(hkl[0]), int(hkl[1]), int(hkl[2]))
    out = bytearray(blob)
    for r_idx in range(nrows):
        row_start = 80 + r_idx * ncols * 4
        h_f, k_f, l_f = struct.unpack("<fff", blob[row_start : row_start + 12])
        if (int(h_f), int(k_f), int(l_f)) == target_hkl:
            word_pos = row_start + col_idx * 4
            out[word_pos : word_pos + 4] = struct.pack(
                "<I", int(new_u32_word) & 0xFFFFFFFF
            )
            return bytes(out)
    raise KeyError(f"HKL {target_hkl} not found in MTZ blob.")


def _replace_mtz_row_hkl(
    blob: bytes,
    old_hkl: tuple[int, int, int],
    new_hkl: tuple[int, int, int],
) -> bytes:
    """Return a copy of ``blob`` with the single row matching ``old_hkl`` relabeled to ``new_hkl`` in one step."""
    header_offset = (struct.unpack("<i", blob[4:8])[0] - 1) * 4
    cards = [
        blob[pos : pos + 80].decode("ascii").strip()
        for pos in range(header_offset, len(blob), 80)
    ]
    ncol_card = next(c for c in cards if c.startswith("NCOL "))
    _, ncols_str, nrows_str, *_ = ncol_card.split()
    ncols = int(ncols_str)
    nrows = int(nrows_str)
    target_old = (int(old_hkl[0]), int(old_hkl[1]), int(old_hkl[2]))
    out = bytearray(blob)
    for r_idx in range(nrows):
        row_start = 80 + r_idx * ncols * 4
        h_f, k_f, l_f = struct.unpack("<fff", blob[row_start : row_start + 12])
        if (int(h_f), int(k_f), int(l_f)) == target_old:
            out[row_start : row_start + 12] = struct.pack(
                "<fff",
                float(new_hkl[0]),
                float(new_hkl[1]),
                float(new_hkl[2]),
            )
            return bytes(out)
    raise KeyError(f"HKL {target_old} not found in MTZ blob.")


def _swap_two_mtz_rows(blob: bytes, row_a: int, row_b: int) -> bytes:
    """Return a copy of ``blob`` with two reflection table rows swapped."""
    header_offset = (struct.unpack("<i", blob[4:8])[0] - 1) * 4
    cards = [
        blob[pos : pos + 80].decode("ascii").strip()
        for pos in range(header_offset, len(blob), 80)
    ]
    ncol_card = next(c for c in cards if c.startswith("NCOL "))
    ncols = int(ncol_card.split()[1])
    row_bytes_len = ncols * 4
    out = bytearray(blob)
    start_a = 80 + row_a * row_bytes_len
    start_b = 80 + row_b * row_bytes_len
    slice_a = bytes(out[start_a : start_a + row_bytes_len])
    slice_b = bytes(out[start_b : start_b + row_bytes_len])
    out[start_a : start_a + row_bytes_len] = slice_b
    out[start_b : start_b + row_bytes_len] = slice_a
    return bytes(out)


def _remove_mtz_row_by_hkl(blob: bytes, target_hkl: tuple[int, int, int]) -> bytes:
    """Return a copy of ``blob`` with ``target_hkl`` physically removed and ``NCOL`` updated."""
    header_offset = (struct.unpack("<i", blob[4:8])[0] - 1) * 4
    cards = [
        blob[pos : pos + 80].decode("ascii").strip()
        for pos in range(header_offset, len(blob), 80)
    ]
    ncol_card = next(c for c in cards if c.startswith("NCOL "))
    _, ncols_str, nrows_str, nbatches_str = ncol_card.split()
    ncols = int(ncols_str)
    nrows = int(nrows_str)
    row_bytes_len = ncols * 4
    kept_chunks: list[bytes] = []
    hkl_tuple = (int(target_hkl[0]), int(target_hkl[1]), int(target_hkl[2]))
    for r_idx in range(nrows):
        row_start = 80 + r_idx * row_bytes_len
        row_chunk = blob[row_start : row_start + row_bytes_len]
        h_f, k_f, l_f = struct.unpack("<fff", row_chunk[:12])
        if (int(h_f), int(k_f), int(l_f)) != hkl_tuple:
            kept_chunks.append(row_chunk)
    new_table = b"".join(kept_chunks)
    new_nrows = len(kept_chunks)
    new_cards: list[str] = []
    for card in cards:
        if not card:
            continue
        if card == "END":
            new_cards.append("END")
            break
        if card.startswith("NCOL "):
            new_cards.append(f"NCOL {ncols} {new_nrows} {nbatches_str}")
        else:
            new_cards.append(card)
    preamble = bytearray(blob[:80])
    preamble[4:8] = struct.pack("<i", (80 + len(new_table)) // 4 + 1)
    return bytes(preamble) + new_table + b"".join(_pad80(c) for c in new_cards)


class RsleepTransformAndAuditTests(unittest.TestCase):
    """Hermetic unit tests for Task 1598: physical R_sleep derivative and byte audit."""

    def test_valid_transform_and_audit_complete_gemmi_parent_with_u01_retained_work_below_1000(
        self,
    ) -> None:
        """Transform a 1040-work-row complete parent -> 52 sleep withheld, 988 retained work (< 1000), 60 free, 5 padding."""
        parent_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=3,
            nonpositive_sigf_padding_rows=2,
            include_ancillary_columns=True,
        )
        parent_before = bytes(parent_bytes)
        parent_sha = hashlib.sha256(parent_bytes).hexdigest()

        plan = plan_rsleep_partition(
            parent_bytes,
            expected_parent_mtz_sha256=parent_sha,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        plan_before = copy.deepcopy(plan)
        self.assertFalse(plan["physical_derivative_created"])
        self.assertEqual(plan["counts"]["work_rows"], 1040)
        self.assertEqual(plan["counts"]["sleep_rows"], 52)
        self.assertEqual(plan["counts"]["retained_work_rows"], 988)
        self.assertEqual(plan["counts"]["free_rows"], 60)
        self.assertEqual(plan["counts"]["excluded_or_padding_rows"], 5)
        self.assertEqual(plan["counts"]["raw_rows"], 1105)

        bundle = transform_rsleep_mtz_derivative(
            parent_bytes,
            plan,
            expected_parent_mtz_sha256=parent_sha,
        )
        self.assertEqual(parent_bytes, parent_before)
        self.assertEqual(plan, plan_before)
        self.assertFalse(plan["physical_derivative_created"])
        self.assertFalse(bundle["plan_receipt"]["physical_derivative_created"])

        manifest = bundle["transformation_manifest"]
        audit_receipt = bundle["audit_receipt"]
        deriv_bytes = bundle["common_analysis_derivative_bytes"]
        ctrl_bytes = bundle["hygiene_matched_pre_rsleep_control_bytes"]
        self.assertIsNotNone(ctrl_bytes)

        self.assertEqual(manifest["schema"], RSLEEP_TRANSFORMATION_MANIFEST_SCHEMA)
        self.assertEqual(audit_receipt["schema"], RSLEEP_BYTE_AUDIT_RECEIPT_SCHEMA)
        self.assertEqual(manifest["convention_version"], RSLEEP_CONVENTION_VERSION)
        self.assertEqual(manifest["convention_status"], RSLEEP_CONVENTION_STATUS)
        self.assertEqual(manifest["convention_note"], RSLEEP_TRANSFORM_CONVENTION_NOTE)
        self.assertEqual(
            manifest["reso_format_convention"], RSLEEP_RESO_FORMAT_CONVENTION
        )
        self.assertEqual(
            manifest["sort_projection_convention"],
            RSLEEP_SORT_PROJECTION_CONVENTION,
        )
        self.assertEqual(
            audit_receipt["sort_projection_convention"],
            RSLEEP_SORT_PROJECTION_CONVENTION,
        )
        self.assertEqual(
            manifest["column_hygiene"]["column_hygiene_policy"],
            RSLEEP_COLUMN_HYGIENE_POLICY,
        )
        self.assertTrue(manifest["physical_derivative_created"])
        self.assertTrue(audit_receipt["physical_derivative_created"])
        self.assertFalse(manifest["parent_already_hygienic"])
        self.assertTrue(manifest["dedicated_hygiene_control_required"])
        self.assertTrue(manifest["hygiene_matched_pre_rsleep_control_present"])
        self.assertFalse(manifest["control_reuses_exact_parent_bytes"])

        for false_flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "custodian_enclave_locked",
            "custodian_access_controls_assessed",
        ):
            self.assertIs(manifest[false_flag], False)
            self.assertIs(audit_receipt[false_flag], False)
        self.assertIs(manifest["seed_is_public_reproducible_not_secret"], True)
        self.assertEqual(manifest["registration_status"], REGISTRATION_STATUS)
        self.assertIsNone(manifest["selected_identifier"])

        self.assertEqual(
            manifest["counts"],
            {
                "parent_raw_rows": 1105,
                "parent_eligible_rows": 1100,
                "parent_work_rows": 1040,
                "parent_free_rows": 60,
                "parent_excluded_or_padding_rows": 5,
                "withheld_sleep_rows": 52,
                "derivative_raw_rows": 1053,
                "derivative_eligible_rows": 1048,
                "derivative_retained_work_rows": 988,
                "derivative_free_rows": 60,
                "derivative_excluded_or_padding_rows": 5,
                "control_raw_rows": 1105,
            },
        )
        self.assertEqual(
            manifest["whitelisted_column_labels"],
            ["H", "K", "L", "FOBS", "SIGFOBS", "R-free-flags"],
        )
        self.assertEqual(
            manifest["column_hygiene"]["stripped_hl_column_labels"],
            ["HLA", "HLB"],
        )
        self.assertEqual(
            manifest["column_hygiene"][
                "stripped_unselected_observation_or_flag_labels"
            ],
            ["F_ALT", "SIGF_ALT"],
        )
        self.assertEqual(
            manifest["column_hygiene"]["stripped_ancillary_column_labels"],
            ["PHIC", "FOM"],
        )
        self.assertTrue(
            manifest["column_hygiene"]["broader_ancillary_column_removal_disclosed"]
        )

        # Verify independent Gemmi readback and manifest verification (dict and JSON bytes).
        self.assertTrue(
            audit_receipt["common_analysis_derivative_audit"]["gemmi_readback"][
                "gemmi_readback_verified"
            ]
        )
        self.assertEqual(
            audit_receipt["common_analysis_derivative_audit"]["gemmi_readback"][
                "nrows"
            ],
            1053,
        )
        self.assertTrue(
            audit_receipt["hygiene_matched_pre_rsleep_control_audit"][
                "gemmi_readback"
            ]["gemmi_readback_verified"]
        )
        self.assertEqual(
            audit_receipt["hygiene_matched_pre_rsleep_control_audit"][
                "gemmi_readback"
            ]["nrows"],
            1105,
        )
        verified_manifest = verify_rsleep_transformation_manifest(
            canonical_json_bytes(manifest),
            parent_mtz_bytes=parent_bytes,
            common_analysis_derivative_bytes=deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=ctrl_bytes,
            plan_receipt=canonical_json_bytes(plan),
            expected_parent_mtz_sha256=parent_sha,
        )
        self.assertEqual(verified_manifest, manifest)

        # Also verify standalone selector-driven transform and audit without pre-built plan_receipt.
        selector_bundle = transform_rsleep_mtz_derivative(
            parent_bytes,
            expected_parent_mtz_sha256=parent_sha,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        self.assertEqual(
            selector_bundle["common_analysis_derivative_bytes"], deriv_bytes
        )
        self.assertEqual(
            selector_bundle["hygiene_matched_pre_rsleep_control_bytes"], ctrl_bytes
        )
        self.assertEqual(selector_bundle["transformation_manifest"], manifest)

    def test_gemmi_formatted_reso_card_and_decimals_carrier_and_bounds(
        self,
    ) -> None:
        """Directly verify 12-decimal Gemmi RESO formatter against expected input-derived strings, populated Mtz output, and invalid/underflow bounds."""
        for (
            in_min,
            in_max,
            expected_card,
            expected_decimals,
        ) in (
            (
                0.00125,
                0.300669444444,
                "RESO 0.001250000000 0.300669444444",
                ["0.00125", "0.300669444444"],
            ),
            (
                0.0001234567894,
                0.9876543210986,
                "RESO 0.000123456789 0.987654321099",
                ["0.000123456789", "0.987654321099"],
            ),
            (
                0.000005,
                1.25,
                "RESO 0.000005000000 1.250000000000",
                ["0.000005", "1.25"],
            ),
            (
                0.05,
                0.05,
                "RESO 0.050000000000 0.050000000000",
                ["0.05", "0.05"],
            ),
            (
                0.123456789012,
                0.123456789012,
                "RESO 0.123456789012 0.123456789012",
                ["0.123456789012", "0.123456789012"],
            ),
        ):
            with self.subTest(in_min=in_min, in_max=in_max):
                reso_card, dec_bounds = _gemmi_formatted_reso_card_and_decimals(
                    in_min, in_max
                )
                self.assertEqual(reso_card, expected_card)
                self.assertEqual(dec_bounds, expected_decimals)

        # Cross-check against actual populated gemmi.Mtz output whose extrema come from real HKL rows.
        pop_mtz = gemmi.Mtz(with_base=True)
        pop_sg = gemmi.find_spacegroup_by_name("P 1")
        assert pop_sg is not None
        pop_cell = gemmi.UnitCell(40.0, 50.0, 60.0, 90.0, 90.0, 90.0)
        pop_mtz.spacegroup = pop_sg
        pop_mtz.set_cell_for_all(pop_cell)
        pop_mtz.set_data(
            np.asarray([[1.0, 1.0, 1.0], [11.0, 13.0, 7.0]], dtype=np.float32)
        )
        pop_mtz.update_reso()
        pop_bytes = bytes(pop_mtz.write_to_bytes())
        pop_header_offset = (struct.unpack("<i", pop_bytes[4:8])[0] - 1) * 4
        pop_cards = [
            pop_bytes[pos : pos + 80].decode("ascii").strip()
            for pos in range(pop_header_offset, len(pop_bytes), 80)
        ]
        actual_gemmi_reso = next(
            c for c in pop_cards if c.startswith("RESO ")
        )
        expected_min_1_d2 = float(pop_cell.calculate_1_d2([1, 1, 1]))
        expected_max_1_d2 = float(pop_cell.calculate_1_d2([11, 13, 7]))
        fmt_card, fmt_decs = _gemmi_formatted_reso_card_and_decimals(
            expected_min_1_d2, expected_max_1_d2
        )
        self.assertEqual(fmt_card.split(), actual_gemmi_reso.split())
        self.assertEqual(
            [Decimal(x) for x in fmt_decs],
            [Decimal(x) for x in actual_gemmi_reso.split()[1:]],
        )

        for bad_min, bad_max in (
            (0.0, 0.25),
            (-0.01, 0.25),
            (0.25, 0.0),
            (0.50, 0.25),
            (float("nan"), 0.25),
            (0.01, float("inf")),
            (1e-13, 0.25),
            (1e-100, 0.25),
        ):
            with self.subTest(bad_min=bad_min, bad_max=bad_max):
                with self.assertRaises(ValueError):
                    _gemmi_formatted_reso_card_and_decimals(bad_min, bad_max)

    def test_exact_ieee754_binary32_words_signed_zero_quiet_and_signaling_nans(
        self,
    ) -> None:
        """Preserve exact <I words (-0.0 0x80000000, +0.0 0x00000000, qNaNs 0xfffa5a5a/0x7fc01234, sNaN 0x7f801234) and reject bit flips."""
        neg_zero_hkl = (28, 1, 1)
        pos_zero_hkl = (28, 1, 2)
        nan_padding_hkl = (28, 1, 3)

        base_parent = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=1,
            nonpositive_sigf_padding_rows=1,
            include_ancillary_columns=True,
            extra_custom_rows=[
                (neg_zero_hkl[0], neg_zero_hkl[1], neg_zero_hkl[2], 0.0, 1.5, 1.0),
                (pos_zero_hkl[0], pos_zero_hkl[1], pos_zero_hkl[2], 0.0, 1.5, 1.0),
                (
                    nan_padding_hkl[0],
                    nan_padding_hkl[1],
                    nan_padding_hkl[2],
                    float("nan"),
                    float("nan"),
                    float("nan"),
                ),
            ],
            u32_word_overrides=[
                (neg_zero_hkl, "FOBS", 0x80000000),
                (pos_zero_hkl, "FOBS", 0x00000000),
                (nan_padding_hkl, "FOBS", 0xFFFA5A5A),
                (nan_padding_hkl, "SIGFOBS", 0x7FC01234),
                (nan_padding_hkl, "R-free-flags", 0x7F801234),
            ],
        )

        # Ensure neither neg_zero_hkl nor pos_zero_hkl happened to be selected into sleep_hkls
        # (adjust TITLE nonce if needed so both are retained work rows).
        parent_bytes = base_parent
        for nonce in range(50):
            cand = _replace_mtz_header_cards(
                base_parent,
                "TITLE",
                [f"TITLE exact_word_retention_nonce_{nonce}"],
            )
            plan_cand = plan_rsleep_partition(
                cand,
                expected_parent_mtz_sha256=hashlib.sha256(cand).hexdigest(),
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values=[1, 0],
                free_value=0,
                synthetic_fixture=True,
            )
            sleep_set = {tuple(x) for x in plan_cand["sleep_hkls"]}
            if neg_zero_hkl not in sleep_set and pos_zero_hkl not in sleep_set:
                parent_bytes = cand
                break

        self.assertEqual(
            _read_mtz_u32_word_by_hkl_and_label(parent_bytes, neg_zero_hkl, "FOBS"),
            0x80000000,
        )
        self.assertEqual(
            _read_mtz_u32_word_by_hkl_and_label(parent_bytes, pos_zero_hkl, "FOBS"),
            0x00000000,
        )
        self.assertEqual(
            _read_mtz_u32_word_by_hkl_and_label(
                parent_bytes, nan_padding_hkl, "FOBS"
            ),
            0xFFFA5A5A,
        )
        self.assertEqual(
            _read_mtz_u32_word_by_hkl_and_label(
                parent_bytes, nan_padding_hkl, "SIGFOBS"
            ),
            0x7FC01234,
        )
        self.assertEqual(
            _read_mtz_u32_word_by_hkl_and_label(
                parent_bytes, nan_padding_hkl, "R-free-flags"
            ),
            0x7F801234,
        )

        bundle = transform_rsleep_mtz_derivative(
            parent_bytes,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        deriv_bytes = bundle["common_analysis_derivative_bytes"]
        ctrl_bytes = bundle["hygiene_matched_pre_rsleep_control_bytes"]
        plan_receipt = bundle["plan_receipt"]

        for blob in (deriv_bytes, ctrl_bytes):
            self.assertEqual(
                _read_mtz_u32_word_by_hkl_and_label(blob, neg_zero_hkl, "FOBS"),
                0x80000000,
            )
            self.assertEqual(
                _read_mtz_u32_word_by_hkl_and_label(blob, pos_zero_hkl, "FOBS"),
                0x00000000,
            )
            self.assertEqual(
                _read_mtz_u32_word_by_hkl_and_label(
                    blob, nan_padding_hkl, "FOBS"
                ),
                0xFFFA5A5A,
            )
            self.assertEqual(
                _read_mtz_u32_word_by_hkl_and_label(
                    blob, nan_padding_hkl, "SIGFOBS"
                ),
                0x7FC01234,
            )
            self.assertEqual(
                _read_mtz_u32_word_by_hkl_and_label(
                    blob, nan_padding_hkl, "R-free-flags"
                ),
                0x7F801234,
            )

        # Reject signaling NaN quieting (0x7f801234 -> 0x7fc01234), quiet NaN canonicalization
        # (0xfffa5a5a -> 0x7fc00000), signed zero collapse (0x80000000 -> 0x00000000), and 1-ULP edits.
        for case_name, target_hkl, col_lbl, bad_word in (
            ("snan_quieted", nan_padding_hkl, "R-free-flags", 0x7FC01234),
            ("qnan_canonicalized", nan_padding_hkl, "FOBS", 0x7FC00000),
            ("custom_qnan_changed", nan_padding_hkl, "SIGFOBS", 0xFFFA5A5A),
            ("neg_zero_to_pos_zero", neg_zero_hkl, "FOBS", 0x00000000),
            ("pos_zero_to_neg_zero", pos_zero_hkl, "FOBS", 0x80000000),
            ("work_sigf_ulp", neg_zero_hkl, "SIGFOBS", 0x3FC00001),
        ):
            with self.subTest(case_name=case_name):
                bad_deriv = _overwrite_mtz_u32_word_by_hkl_and_label(
                    deriv_bytes, target_hkl, col_lbl, bad_word
                )
                with self.assertRaisesRegex(
                    ValueError, "altered binary32 integer word"
                ):
                    audit_rsleep_mtz_derivative(
                        parent_bytes,
                        bad_deriv,
                        ctrl_bytes,
                        plan_receipt=plan_receipt,
                    )

    def test_sparse_datasets_interleaved_columns_and_exact_dwavel_precision(
        self,
    ) -> None:
        """Preserve sparse dataset IDs (0, 7, 23), relative interleaved column order (0/1/2/8/6/4 -> H/K/L/FREE/SIGFP/FP), and 12-digit DWAVEL."""
        sparse_datasets = (
            (0, "HKLIN", "HKLIN", "HKLIN", "0.00000"),
            (7, "proj_seven", "xtal_seven", "ds_seven", "1.234567890123"),
            (23, "proj_twentythree", "xtal_twentythree", "ds_twentythree", "0.979345678901"),
        )
        # Selected FP is at parent col 8, SIGFP at parent col 6, FREE at parent col 4.
        interleaved_columns = (
            ("H", "H", 0),          # 0
            ("K", "H", 0),          # 1
            ("L", "H", 0),          # 2
            ("HLA", "A", 7),        # 3
            ("FREE", "I", 23),      # 4 (selected flag)
            ("HLB", "A", 7),        # 5
            ("SIGFP", "Q", 7),      # 6 (selected SIGF)
            ("F_ALT", "F", 23),     # 7
            ("FP", "F", 7),         # 8 (selected F)
            ("SIGF_ALT", "Q", 23),  # 9
            ("PHIC", "P", 7),       # 10
            ("FOM", "W", 7),        # 11
        )
        parent_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            f_label="FP",
            sigf_label="SIGFP",
            flag_label="FREE",
            columns_spec=interleaved_columns,
            datasets_spec=sparse_datasets,
        )

        bundle = transform_rsleep_mtz_derivative(
            parent_bytes,
            input_labels=("FP", "SIGFP", "FREE"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        manifest = bundle["transformation_manifest"]
        audit_receipt = bundle["audit_receipt"]
        deriv_bytes = bundle["common_analysis_derivative_bytes"]
        ctrl_bytes = bundle["hygiene_matched_pre_rsleep_control_bytes"]
        plan_receipt = bundle["plan_receipt"]

        # Relative parent order of surviving columns is H, K, L, FREE (4), SIGFP (6), FP (8).
        self.assertEqual(
            manifest["whitelisted_column_labels"],
            ["H", "K", "L", "FREE", "SIGFP", "FP"],
        )
        self.assertEqual(
            audit_receipt["common_analysis_derivative_audit"]["column_bindings"],
            [
                {"label": "H", "type": "H", "dataset_id": 0},
                {"label": "K", "type": "H", "dataset_id": 0},
                {"label": "L", "type": "H", "dataset_id": 0},
                {"label": "FREE", "type": "I", "dataset_id": 23},
                {"label": "SIGFP", "type": "Q", "dataset_id": 7},
                {"label": "FP", "type": "F", "dataset_id": 7},
            ],
        )
        ds_meta_by_id = {
            d["dataset_id"]: d
            for d in audit_receipt["common_analysis_derivative_audit"][
                "dataset_metadata"
            ]
        }
        self.assertEqual(sorted(ds_meta_by_id.keys()), [0, 7, 23])
        self.assertEqual(
            ds_meta_by_id[7]["dwavel_exact_decimal"], "1.234567890123"
        )
        self.assertEqual(
            ds_meta_by_id[23]["dwavel_exact_decimal"], "0.979345678901"
        )

        # Reject Gemmi-rounded DWAVEL (1.23457 instead of 1.234567890123) mutated in place in dataset 7's block.
        rounded_dwavel_deriv = _replace_single_mtz_header_card_in_place(
            deriv_bytes,
            "DWAVEL 7 1.234567890123",
            "DWAVEL 7 1.23457",
        )
        rounded_probe_mtz = _gemmi_read_mtz_from_bytes(
            rounded_dwavel_deriv,
            role_label="rounded_dwavel_probe",
        )
        rounded_ds7 = next(
            ds for ds in rounded_probe_mtz.datasets if int(ds.id) == 7
        )
        self.assertAlmostEqual(float(rounded_ds7.wavelength), 1.23457, places=5)
        with self.assertRaisesRegex(
            ValueError, "dataset 7 metadata field 'dwavel_exact_decimal'"
        ):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                rounded_dwavel_deriv,
                ctrl_bytes,
                plan_receipt=plan_receipt,
            )

        # Reject derivative where surviving columns were reordered to [H, K, L, FP, SIGFP, FREE]
        # instead of preserving relative parent order [H, K, L, FREE, SIGFP, FP].
        reordered_col_deriv = _replace_mtz_header_cards(
            deriv_bytes,
            "COLUMN",
            [
                "COLUMN H H 1.0000 17.0000 0",
                "COLUMN K H 1.0000 17.0000 0",
                "COLUMN L H 1.0000 5.0000 0",
                "COLUMN FP F -3.5000 73.0000 7",
                "COLUMN SIGFP Q -1.0000 1.5000 7",
                "COLUMN FREE I 0.0000 1.0000 23",
            ],
        )
        with self.assertRaisesRegex(
            ValueError, "does not preserve relative parent column order"
        ):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                reordered_col_deriv,
                ctrl_bytes,
                plan_receipt=plan_receipt,
            )

    def test_parent_already_hygienic_and_exact_parent_control_reso_exception(
        self,
    ) -> None:
        """6-column hygienic parent reuses exact parent bytes as control (including RESO exception) while derivative recomputes RESO."""
        # Use a custom RESO card on the 6-column parent that covers all reflections
        # (0.00010 to 0.50000) so it differs from Gemmi's 12-decimal recomputed RESO.
        hygienic_parent = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            include_ancillary_columns=False,
            reso_card_override="RESO 0.00010 0.50000",
        )
        bundle = transform_rsleep_mtz_derivative(
            hygienic_parent,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        manifest = bundle["transformation_manifest"]
        audit_receipt = bundle["audit_receipt"]
        deriv_bytes = bundle["common_analysis_derivative_bytes"]
        ctrl_bytes = bundle["hygiene_matched_pre_rsleep_control_bytes"]
        plan_receipt = bundle["plan_receipt"]

        self.assertTrue(manifest["parent_already_hygienic"])
        self.assertFalse(manifest["dedicated_hygiene_control_required"])
        self.assertTrue(manifest["control_reuses_exact_parent_bytes"])
        self.assertEqual(ctrl_bytes, hygienic_parent)
        self.assertTrue(
            manifest["reso_summary"]["control_used_exact_parent_reso_exception"]
        )
        self.assertFalse(
            audit_receipt["common_analysis_derivative_audit"][
                "used_exact_parent_reso_exception"
            ]
        )
        self.assertTrue(
            manifest["sort_summary"]["control_used_exact_parent_sort_exception"]
        )
        self.assertFalse(
            audit_receipt["common_analysis_derivative_audit"]["sort_metadata"][
                "used_exact_parent_sort_exception"
            ]
        )

        # Standalone audit accepts control=None when parent_already_hygienic is True.
        audit_no_ctrl = audit_rsleep_mtz_derivative(
            hygienic_parent,
            deriv_bytes,
            None,
            plan_receipt=plan_receipt,
            claimed_parent_already_hygienic=True,
        )
        self.assertTrue(audit_no_ctrl["parent_already_hygienic"])
        self.assertIsNone(
            audit_no_ctrl["hygiene_matched_pre_rsleep_control_audit"]
        )

        # Reject false claimed_parent_already_hygienic.
        with self.assertRaisesRegex(
            ValueError, "claimed_parent_already_hygienic"
        ):
            audit_rsleep_mtz_derivative(
                hygienic_parent,
                deriv_bytes,
                ctrl_bytes,
                plan_receipt=plan_receipt,
                claimed_parent_already_hygienic=False,
            )

        # Derivative cannot use the exact-parent RESO exception if its RESO does not match recomputed surviving raw HKLs.
        bad_deriv_reso = _replace_mtz_header_cards(
            deriv_bytes,
            "RESO",
            ["RESO 0.00010 0.50000"],
        )
        with self.assertRaisesRegex(
            ValueError,
            "common_analysis_derivative MTZ RESO limits .* do not match recomputed",
        ):
            audit_rsleep_mtz_derivative(
                hygienic_parent,
                bad_deriv_reso,
                ctrl_bytes,
                plan_receipt=plan_receipt,
            )

    def test_extreme_sleep_row_changing_reso_and_padding_row_anchoring_reso(
        self,
    ) -> None:
        """Verify legitimate RESO change when an extreme work row is withheld into R_sleep, and padding row RESO anchoring."""
        extreme_work_hkl = (35, 35, 35)
        base_parent = build_complete_gemmi_mtz_bytes(
            work_rows=999,
            free_rows=55,
            nan_f_padding_rows=0,
            nonpositive_sigf_padding_rows=0,
            include_ancillary_columns=False,
            cell_params=(50.0, 50.0, 50.0, 90.0, 90.0, 90.0),
            extra_custom_rows=[
                (
                    extreme_work_hkl[0],
                    extreme_work_hkl[1],
                    extreme_work_hkl[2],
                    60.0,
                    1.5,
                    1.0,
                )
            ],
        )

        # Find Shell 20's 50 HKLs once, then find a deterministic TITLE nonce where
        # extreme_work_hkl (35, 35, 35) wins one of Shell 20's 2 R_sleep slots.
        initial_plan = plan_rsleep_partition(
            base_parent,
            expected_parent_mtz_sha256=hashlib.sha256(base_parent).hexdigest(),
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        shell20_info = initial_plan["shells"][19]
        self.assertEqual(shell20_info["shell_id"], 20)
        shell20_quota = int(shell20_info["sleep_quota"])

        # Collect Shell 20's 50 work HKLs directly from the planned shell's
        # retained_work_hkls and sleep_hkls (partition-disjoint union).
        shell20_retained_hkls = [
            tuple(int(x) for x in hkl)
            for hkl in shell20_info["retained_work_hkls"]
        ]
        shell20_sleep_hkls = [
            tuple(int(x) for x in hkl)
            for hkl in shell20_info["sleep_hkls"]
        ]
        self.assertTrue(
            set(shell20_retained_hkls).isdisjoint(shell20_sleep_hkls)
        )
        shell20_hkls = shell20_retained_hkls + shell20_sleep_hkls
        self.assertEqual(len(shell20_hkls), 50)
        self.assertEqual(len(set(shell20_hkls)), 50)
        self.assertEqual(len(shell20_hkls), int(shell20_info["work_count"]))
        self.assertIn(extreme_work_hkl, shell20_hkls)

        selected_parent = None
        for nonce in range(500):
            cand = _replace_mtz_header_cards(
                base_parent,
                "TITLE",
                [f"TITLE extreme_reso_sleep_nonce_{nonce}"],
            )
            sha = hashlib.sha256(cand).hexdigest()
            seed_hex = derive_rsleep_seed_hex(sha)
            ranked = sorted(
                shell20_hkls,
                key=lambda hkl: (
                    compute_rsleep_hkl_rank_hex(seed_hex, 20, hkl),
                    hkl,
                ),
            )
            if extreme_work_hkl in ranked[:shell20_quota]:
                selected_parent = cand
                break

        self.assertIsNotNone(
            selected_parent,
            "Expected to find a deterministic TITLE nonce selecting extreme_work_hkl into sleep_hkls.",
        )
        assert selected_parent is not None

        bundle = transform_rsleep_mtz_derivative(
            selected_parent,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        manifest = bundle["transformation_manifest"]
        audit_receipt = bundle["audit_receipt"]
        deriv_bytes = bundle["common_analysis_derivative_bytes"]
        ctrl_bytes = bundle["hygiene_matched_pre_rsleep_control_bytes"]
        plan_receipt = bundle["plan_receipt"]

        self.assertIn(
            list(extreme_work_hkl),
            plan_receipt["sleep_hkls"],
        )
        self.assertTrue(
            manifest["reso_summary"]["derivative_reso_changed_vs_parent"]
        )
        t03_deriv = manifest["t03_parent_to_derivative_audit"]
        self.assertTrue(t03_deriv["reso_changed"])
        self.assertFalse(t03_deriv["t03_evaluable"])
        self.assertEqual(
            t03_deriv["t03_outcome"],
            "unevaluable_due_to_legitimate_reso_change",
        )
        self.assertIsNone(t03_deriv["t03_audit_status"])
        self.assertIn("crystallographic/indexing context", t03_deriv["t03_error"])

        # If a derivative fails to update RESO after extreme_work_hkl is removed, audit rejects it.
        stale_reso_card = next(
            c
            for c in audit_receipt["parent_reso_limits_inverse_a2_decimals"]
        )
        parent_min_dec, parent_max_dec = audit_receipt[
            "parent_reso_limits_inverse_a2_decimals"
        ]
        stale_deriv = _replace_mtz_header_cards(
            deriv_bytes,
            "RESO",
            [f"RESO {parent_min_dec} {parent_max_dec}"],
        )
        self.assertIsNotNone(stale_reso_card)
        with self.assertRaisesRegex(
            ValueError, "RESO limits .* do not match recomputed"
        ):
            audit_rsleep_mtz_derivative(
                selected_parent,
                stale_deriv,
                ctrl_bytes,
                plan_receipt=plan_receipt,
            )

        # Now add an even higher-resolution excluded/padding row (38, 38, 38) with F=NaN:
        # because padding rows survive in the derivative, RESO max 1/d^2 remains anchored by (38, 38, 38).
        padding_anchored_parent = build_complete_gemmi_mtz_bytes(
            work_rows=999,
            free_rows=55,
            nan_f_padding_rows=0,
            nonpositive_sigf_padding_rows=0,
            include_ancillary_columns=False,
            cell_params=(50.0, 50.0, 50.0, 90.0, 90.0, 90.0),
            extra_custom_rows=[
                (35, 35, 35, 60.0, 1.5, 1.0),
                (38, 38, 38, float("nan"), float("nan"), float("nan")),
            ],
        )
        anchored_bundle = transform_rsleep_mtz_derivative(
            padding_anchored_parent,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        anchored_manifest = anchored_bundle["transformation_manifest"]
        self.assertFalse(
            anchored_manifest["reso_summary"][
                "derivative_reso_changed_vs_parent"
            ]
        )
        self.assertEqual(
            anchored_manifest["t03_parent_to_derivative_audit"]["t03_outcome"],
            "not_preserved_missing_sleep_rows_only",
        )
        self.assertTrue(
            anchored_manifest["t03_parent_to_derivative_audit"][
                "t03_missing_input_hkls_matches_sleep_hkls"
            ]
        )

    def test_audit_rejects_nan_masking_flag_relabeling_row_membership_and_order_tampering(
        self,
    ) -> None:
        """Reject NaN-masking of sleep rows, flag-relabeling of sleep rows, missing/extra/same-count-wrong-key rows, and reordered rows."""
        parent_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            include_ancillary_columns=True,
        )
        bundle = transform_rsleep_mtz_derivative(
            parent_bytes,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        deriv_bytes = bundle["common_analysis_derivative_bytes"]
        ctrl_bytes = bundle["hygiene_matched_pre_rsleep_control_bytes"]
        plan_receipt = bundle["plan_receipt"]

        first_sleep_hkl = tuple(int(x) for x in plan_receipt["sleep_hkls"][0])
        first_work_hkl = tuple(
            int(x) for x in plan_receipt["retained_work_hkls"][0]
        )
        first_free_hkl = tuple(int(x) for x in plan_receipt["free_hkls"][0])
        first_padding_hkl = tuple(
            int(x) for x in plan_receipt["excluded_or_padding_hkls"][0]
        )

        # 1. NaN-masking a sleep row in the hygienic control (or keeping all rows and NaN-masking sleep_hkls).
        nan_masked_deriv = _overwrite_mtz_u32_word_by_hkl_and_label(
            ctrl_bytes, first_sleep_hkl, "FOBS", 0xFFFA5A5A
        )
        with self.assertRaisesRegex(ValueError, "NaN-masking detected"):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                nan_masked_deriv,
                ctrl_bytes,
                plan_receipt=plan_receipt,
            )

        # 2. Flag-relabeling a sleep row (e.g., changing its flag from work=1.0 to free=0.0).
        flag_relabeled_deriv = _overwrite_mtz_u32_word_by_hkl_and_label(
            ctrl_bytes, first_sleep_hkl, "R-free-flags", 0x00000000
        )
        with self.assertRaisesRegex(ValueError, "flag-relabeling detected"):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                flag_relabeled_deriv,
                ctrl_bytes,
                plan_receipt=plan_receipt,
            )

        # 3. Same-count different HKL keys: replace one retained work row's HKL with a sleep HKL or a fresh HKL.
        same_count_sleep_retained = _replace_mtz_row_hkl(
            deriv_bytes,
            first_work_hkl,
            first_sleep_hkl,
        )
        with self.assertRaisesRegex(
            ValueError,
            "failed physical R_sleep removal check.*same-count different HKL keys",
        ):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                same_count_sleep_retained,
                ctrl_bytes,
                plan_receipt=plan_receipt,
            )

        same_count_fresh_hkl = _replace_mtz_row_hkl(
            deriv_bytes,
            first_work_hkl,
            (first_work_hkl[0], first_work_hkl[1], 5),
        )
        with self.assertRaisesRegex(
            ValueError, "same-count different HKL keys"
        ):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                same_count_fresh_hkl,
                ctrl_bytes,
                plan_receipt=plan_receipt,
            )

        # 4. Missing retained work row, missing free row, or missing excluded/padding row.
        for case_label, target_hkl, expected_sub in (
            ("missing_work", first_work_hkl, "retained_work=1"),
            ("missing_free", first_free_hkl, "free=1"),
            ("missing_padding", first_padding_hkl, "padding=1"),
        ):
            with self.subTest(case_label=case_label):
                dropped_deriv = _remove_mtz_row_by_hkl(deriv_bytes, target_hkl)
                with self.assertRaisesRegex(ValueError, expected_sub):
                    audit_rsleep_mtz_derivative(
                        parent_bytes,
                        dropped_deriv,
                        ctrl_bytes,
                        plan_receipt=plan_receipt,
                    )

        # 5. Reordered rows in derivative or control.
        reordered_deriv = _swap_two_mtz_rows(deriv_bytes, 0, 1)
        with self.assertRaisesRegex(
            ValueError, "row ordering does not preserve parent source row order"
        ):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                reordered_deriv,
                ctrl_bytes,
                plan_receipt=plan_receipt,
            )

        # 6. Control withholding: missing control when parent_already_hygienic is False,
        # passing derivative as control, or removing 1 sleep row from control.
        with self.assertRaisesRegex(
            ValueError,
            "hygiene_matched_pre_rsleep_control_bytes is mandatory",
        ):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                deriv_bytes,
                None,
                plan_receipt=plan_receipt,
            )
        with self.assertRaisesRegex(
            ValueError, "control withholding of R_sleep rows"
        ):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                deriv_bytes,
                deriv_bytes,
                plan_receipt=plan_receipt,
            )
        ctrl_missing_one_sleep = _remove_mtz_row_by_hkl(
            ctrl_bytes, first_sleep_hkl
        )
        with self.assertRaisesRegex(
            ValueError, "control withholding detected"
        ):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                deriv_bytes,
                ctrl_missing_one_sleep,
                plan_receipt=plan_receipt,
            )

    def test_metadata_validation_and_caller_bypass_or_rehashed_receipt_rejection(
        self,
    ) -> None:
        """Reject missing/duplicate/invalid DWAVEL/PROJECT/CRYSTAL/VALM, extra kwargs, and rehashed plan/manifest."""
        parent_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            include_ancillary_columns=True,
        )
        bundle = transform_rsleep_mtz_derivative(
            parent_bytes,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        deriv_bytes = bundle["common_analysis_derivative_bytes"]
        ctrl_bytes = bundle["hygiene_matched_pre_rsleep_control_bytes"]
        plan_receipt = bundle["plan_receipt"]
        manifest = bundle["transformation_manifest"]

        # 1. Incomplete parent metadata (build_gemmi_synthetic_mtz_bytes strips PROJECT, CRYSTAL, DWAVEL).
        incomplete_parent = build_gemmi_synthetic_mtz_bytes(
            work_rows=1040,
            free_rows=60,
        )
        with self.assertRaisesRegex(
            ValueError, "missing PROJECT record"
        ):
            transform_rsleep_mtz_derivative(
                incomplete_parent,
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values=[1, 0],
                free_value=0,
                synthetic_fixture=True,
            )

        # 2. Missing DWAVEL, duplicate DWAVEL, undeclared dataset DWAVEL, NaN DWAVEL, negative DWAVEL, VALM 0.0.
        for bad_name, keyword, cards, err_regex in (
            (
                "missing_dwavel",
                "DWAVEL",
                ["DWAVEL 0 0.00000"],
                "missing DWAVEL record",
            ),
            (
                "duplicate_dwavel",
                "DWAVEL",
                [
                    "DWAVEL 0 0.00000",
                    "DWAVEL 1 0.97950",
                    "DWAVEL 1 0.97950",
                ],
                "duplicate DWAVEL record",
            ),
            (
                "undeclared_dwavel",
                "DWAVEL",
                [
                    "DWAVEL 0 0.00000",
                    "DWAVEL 1 0.97950",
                    "DWAVEL 99 1.00000",
                ],
                "undeclared dataset_id 99",
            ),
            (
                "nan_dwavel",
                "DWAVEL",
                ["DWAVEL 0 0.00000", "DWAVEL 1 NAN"],
                "finite non-negative decimal wavelength",
            ),
            (
                "negative_dwavel",
                "DWAVEL",
                ["DWAVEL 0 0.00000", "DWAVEL 1 -0.97950"],
                "finite non-negative decimal wavelength",
            ),
            (
                "valm_zero",
                "VALM",
                ["VALM 0.0"],
                "VALM NAN",
            ),
            (
                "valm_minus_999",
                "VALM",
                ["VALM -999.0"],
                "VALM NAN",
            ),
            (
                "duplicate_project",
                "PROJECT",
                [
                    "PROJECT 0 HKLIN",
                    "PROJECT 1 synthetic_proj",
                    "PROJECT 1 duplicate_proj",
                ],
                "duplicate PROJECT record",
            ),
            (
                "missing_crystal",
                "CRYSTAL",
                ["CRYSTAL 0 HKLIN"],
                "missing CRYSTAL record",
            ),
        ):
            with self.subTest(bad_name=bad_name):
                bad_parent = _replace_mtz_header_cards(
                    parent_bytes, keyword, cards
                )
                with self.assertRaisesRegex(ValueError, err_regex):
                    transform_rsleep_mtz_derivative(
                        bad_parent,
                        input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                        flag_values=[1, 0],
                        free_value=0,
                        synthetic_fixture=True,
                    )

        # 3. Reject caller-supplied column whitelist or parent_already_hygienic override kwargs.
        with self.assertRaisesRegex(
            ValueError, r"unsupported keyword argument\(s\)"
        ):
            transform_rsleep_mtz_derivative(
                parent_bytes,
                plan_receipt,
                allowed_columns=["H", "K", "L", "FOBS", "SIGFOBS", "R-free-flags", "HLA"],
            )
        with self.assertRaisesRegex(
            ValueError, r"unsupported keyword argument\(s\)"
        ):
            transform_rsleep_mtz_derivative(
                parent_bytes,
                plan_receipt,
                parent_already_hygienic=True,
            )

        # 4. Reject caller-rehashed plan_receipt with swapped sleep_hkl / retained_work_hkl (sorted) or promoted flag.
        rehashed_plan = copy.deepcopy(plan_receipt)
        rehashed_plan["sleep_hkls"][0], rehashed_plan["retained_work_hkls"][0] = (
            rehashed_plan["retained_work_hkls"][0],
            rehashed_plan["sleep_hkls"][0],
        )
        rehashed_plan["sleep_hkls"].sort()
        rehashed_plan["retained_work_hkls"].sort()
        self.assertNotEqual(
            rehashed_plan["sleep_hkls"], plan_receipt["sleep_hkls"]
        )
        rehashed_plan_no_sha = {
            k: v for k, v in rehashed_plan.items() if k != "plan_receipt_sha256"
        }
        rehashed_plan["plan_receipt_sha256"] = canonical_json_sha256(
            rehashed_plan_no_sha
        )
        with self.assertRaisesRegex(
            ValueError,
            "plan_receipt.sleep_hkls does not match deterministic replanning",
        ):
            transform_rsleep_mtz_derivative(parent_bytes, rehashed_plan)
        with self.assertRaisesRegex(
            ValueError,
            "plan_receipt.sleep_hkls does not match deterministic replanning",
        ):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                deriv_bytes,
                ctrl_bytes,
                plan_receipt=rehashed_plan,
            )

        # 5. Reject forged or rehashed transformation_manifest.
        for forged_key, forged_val in (
            ("physical_derivative_created", False),
            ("parent_already_hygienic", True),
            ("custodian_enclave_locked", True),
            ("custodian_access_controls_assessed", True),
            ("held_out_enrolled", True),
            ("frozen_result_free", True),
            ("execution_authorized", True),
            ("outcomes_included", True),
            ("registration_status", "frozen_result_free"),
            ("selected_identifier", "claude-3-7-sonnet"),
        ):
            with self.subTest(manifest_forged_key=forged_key):
                bad_manifest = copy.deepcopy(manifest)
                bad_manifest[forged_key] = forged_val
                bad_no_sha = {
                    k: v
                    for k, v in bad_manifest.items()
                    if k != "transformation_manifest_sha256"
                }
                bad_manifest["transformation_manifest_sha256"] = (
                    canonical_json_sha256(bad_no_sha)
                )
                with self.assertRaises(ValueError):
                    verify_rsleep_transformation_manifest(
                        bad_manifest,
                        parent_mtz_bytes=parent_bytes,
                        common_analysis_derivative_bytes=deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=ctrl_bytes,
                        plan_receipt=plan_receipt,
                    )

    def test_serialized_extent_and_trailer_boundary_enforcement(self) -> None:
        """Accept only supported 'end_only' and 'end_plus_mtzendofheaders_card' trailers; reject appended payloads (including derivative+parent and control+parent with regenerated manifest hashes), extra/ambiguous END cards, and missing END (#1457)."""
        self.assertEqual(
            RSLEEP_SUPPORTED_TRAILER_VARIANTS,
            ("end_only", "end_plus_mtzendofheaders_card"),
        )

        # 0. Confirm locked gemmi.Mtz.write_to_bytes() emits 'END' + single 80-byte 'MTZENDOFHEADERS'.
        probe_mtz = gemmi.Mtz(with_base=True)
        probe_sg = gemmi.find_spacegroup_by_name("P 1")
        assert probe_sg is not None
        probe_mtz.spacegroup = probe_sg
        probe_mtz.set_cell_for_all(gemmi.UnitCell(40.0, 50.0, 60.0, 90.0, 90.0, 90.0))
        probe_mtz.set_data(np.asarray([[1.0, 1.0, 1.0]], dtype=np.float32))
        raw_gemmi_bytes = bytes(probe_mtz.write_to_bytes())
        self.assertTrue(
            raw_gemmi_bytes.endswith(_pad80("END") + _pad80("MTZENDOFHEADERS"))
        )
        probe_extent = _validate_mtz_serialized_extent_and_trailer(
            raw_gemmi_bytes,
            role_label="raw_gemmi_probe",
        )
        self.assertEqual(
            probe_extent["trailer_variant"],
            "end_plus_mtzendofheaders_card",
        )
        self.assertEqual(probe_extent["trailer_byte_length"], 80)

        # 1. Baseline 'end_only' parent, derivative, and control pass and record trailer_variant='end_only'.
        parent_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            include_ancillary_columns=True,
        )
        parent_sha = hashlib.sha256(parent_bytes).hexdigest()
        bundle = transform_rsleep_mtz_derivative(
            parent_bytes,
            expected_parent_mtz_sha256=parent_sha,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        deriv_bytes = bundle["common_analysis_derivative_bytes"]
        ctrl_bytes = bundle["hygiene_matched_pre_rsleep_control_bytes"]
        plan_receipt = bundle["plan_receipt"]
        audit_receipt = bundle["audit_receipt"]
        manifest = bundle["transformation_manifest"]
        assert ctrl_bytes is not None

        self.assertEqual(
            audit_receipt["parent_serialized_extent"]["trailer_variant"],
            "end_only",
        )
        self.assertEqual(
            audit_receipt["common_analysis_derivative_audit"]["serialized_extent"][
                "trailer_variant"
            ],
            "end_only",
        )
        self.assertEqual(
            audit_receipt["hygiene_matched_pre_rsleep_control_audit"][
                "serialized_extent"
            ]["trailer_variant"],
            "end_only",
        )

        # 2. Legitimate 'end_plus_mtzendofheaders_card' trailer on parent, derivative, and control is accepted
        #    by plan_rsleep_partition, transform_rsleep_mtz_derivative, audit_rsleep_mtz_derivative, and
        #    verify_rsleep_transformation_manifest.
        mtz_eof_card = _pad80("MTZENDOFHEADERS")
        parent_with_eof = parent_bytes + mtz_eof_card
        parent_with_eof_sha = hashlib.sha256(parent_with_eof).hexdigest()
        eof_bundle = transform_rsleep_mtz_derivative(
            parent_with_eof,
            expected_parent_mtz_sha256=parent_with_eof_sha,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        self.assertEqual(
            eof_bundle["audit_receipt"]["parent_serialized_extent"]["trailer_variant"],
            "end_plus_mtzendofheaders_card",
        )

        deriv_with_eof = deriv_bytes + mtz_eof_card
        ctrl_with_eof = ctrl_bytes + mtz_eof_card
        eof_audit = audit_rsleep_mtz_derivative(
            parent_bytes,
            deriv_with_eof,
            ctrl_with_eof,
            plan_receipt=plan_receipt,
        )
        self.assertEqual(
            eof_audit["common_analysis_derivative_audit"]["serialized_extent"][
                "trailer_variant"
            ],
            "end_plus_mtzendofheaders_card",
        )
        self.assertEqual(
            eof_audit["hygiene_matched_pre_rsleep_control_audit"][
                "serialized_extent"
            ]["trailer_variant"],
            "end_plus_mtzendofheaders_card",
        )
        eof_manifest = _build_rsleep_transformation_manifest_from_audit(
            verified_plan=plan_receipt,
            audit_receipt=eof_audit,
        )
        verified_eof_manifest = verify_rsleep_transformation_manifest(
            eof_manifest,
            parent_mtz_bytes=parent_bytes,
            common_analysis_derivative_bytes=deriv_with_eof,
            hygiene_matched_pre_rsleep_control_bytes=ctrl_with_eof,
            plan_receipt=plan_receipt,
            expected_parent_mtz_sha256=parent_sha,
        )
        self.assertEqual(verified_eof_manifest, eof_manifest)

        # 3. Smuggled parent bytes appended after END in common_analysis_derivative_bytes
        #    (deriv_bytes + parent_bytes) must be rejected by both audit_rsleep_mtz_derivative and
        #    verify_rsleep_transformation_manifest even when all manifest SHA-256s and byte lengths
        #    are regenerated to match the concatenated bytes (#1457).
        smuggled_deriv = deriv_bytes + parent_bytes
        smuggled_deriv_sha = hashlib.sha256(smuggled_deriv).hexdigest()
        rehashed_manifest_for_smuggled_deriv = copy.deepcopy(manifest)
        rehashed_manifest_for_smuggled_deriv[
            "common_analysis_derivative_mtz_sha256"
        ] = smuggled_deriv_sha
        rehashed_manifest_for_smuggled_deriv[
            "common_analysis_derivative_mtz_byte_length"
        ] = len(smuggled_deriv)
        rehashed_manifest_for_smuggled_deriv["transformation_steps"][2][
            "output_sha256"
        ] = smuggled_deriv_sha
        rehashed_manifest_for_smuggled_deriv_no_sha = {
            k: v
            for k, v in rehashed_manifest_for_smuggled_deriv.items()
            if k != "transformation_manifest_sha256"
        }
        rehashed_manifest_for_smuggled_deriv["transformation_manifest_sha256"] = (
            canonical_json_sha256(rehashed_manifest_for_smuggled_deriv_no_sha)
        )

        with self.assertRaisesRegex(
            ValueError,
            r"common_analysis_derivative MTZ has unsupported trailing bytes after END record",
        ):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                smuggled_deriv,
                ctrl_bytes,
                plan_receipt=plan_receipt,
            )
        with self.assertRaisesRegex(
            ValueError,
            r"common_analysis_derivative MTZ has unsupported trailing bytes after END record",
        ):
            verify_rsleep_transformation_manifest(
                rehashed_manifest_for_smuggled_deriv,
                parent_mtz_bytes=parent_bytes,
                common_analysis_derivative_bytes=smuggled_deriv,
                hygiene_matched_pre_rsleep_control_bytes=ctrl_bytes,
                plan_receipt=plan_receipt,
                expected_parent_mtz_sha256=parent_sha,
            )

        # 4. Smuggled parent bytes appended after END in hygiene_matched_pre_rsleep_control_bytes
        #    (ctrl_bytes + parent_bytes) must also be rejected by both audit_rsleep_mtz_derivative and
        #    verify_rsleep_transformation_manifest even when all manifest SHA-256s and byte lengths
        #    are regenerated (#1457).
        smuggled_ctrl = ctrl_bytes + parent_bytes
        smuggled_ctrl_sha = hashlib.sha256(smuggled_ctrl).hexdigest()
        rehashed_manifest_for_smuggled_ctrl = copy.deepcopy(manifest)
        rehashed_manifest_for_smuggled_ctrl[
            "hygiene_matched_pre_rsleep_control_mtz_sha256"
        ] = smuggled_ctrl_sha
        rehashed_manifest_for_smuggled_ctrl[
            "hygiene_matched_pre_rsleep_control_mtz_byte_length"
        ] = len(smuggled_ctrl)
        rehashed_manifest_for_smuggled_ctrl[
            "effective_hygienic_pre_rsleep_reference_mtz_sha256"
        ] = smuggled_ctrl_sha
        rehashed_manifest_for_smuggled_ctrl["transformation_steps"][3][
            "control_sha256"
        ] = smuggled_ctrl_sha
        rehashed_manifest_for_smuggled_ctrl_no_sha = {
            k: v
            for k, v in rehashed_manifest_for_smuggled_ctrl.items()
            if k != "transformation_manifest_sha256"
        }
        rehashed_manifest_for_smuggled_ctrl["transformation_manifest_sha256"] = (
            canonical_json_sha256(rehashed_manifest_for_smuggled_ctrl_no_sha)
        )

        with self.assertRaisesRegex(
            ValueError,
            r"hygiene_matched_pre_rsleep_control MTZ has unsupported trailing bytes after END record",
        ):
            audit_rsleep_mtz_derivative(
                parent_bytes,
                deriv_bytes,
                smuggled_ctrl,
                plan_receipt=plan_receipt,
            )
        with self.assertRaisesRegex(
            ValueError,
            r"hygiene_matched_pre_rsleep_control MTZ has unsupported trailing bytes after END record",
        ):
            verify_rsleep_transformation_manifest(
                rehashed_manifest_for_smuggled_ctrl,
                parent_mtz_bytes=parent_bytes,
                common_analysis_derivative_bytes=deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=smuggled_ctrl,
                plan_receipt=plan_receipt,
                expected_parent_mtz_sha256=parent_sha,
            )

        # 5. Smuggled trailing payload on parent_mtz_bytes (even with recomputed expected_parent_mtz_sha256)
        #    is rejected by both plan_rsleep_partition and transform_rsleep_mtz_derivative.
        smuggled_parent = parent_bytes + parent_bytes
        smuggled_parent_sha = hashlib.sha256(smuggled_parent).hexdigest()
        with self.assertRaisesRegex(
            ValueError,
            r"parent MTZ has unsupported trailing bytes after END record",
        ):
            plan_rsleep_partition(
                smuggled_parent,
                expected_parent_mtz_sha256=smuggled_parent_sha,
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values=[1, 0],
                free_value=0,
                synthetic_fixture=True,
            )
        with self.assertRaisesRegex(
            ValueError,
            r"parent MTZ has unsupported trailing bytes after END record",
        ):
            transform_rsleep_mtz_derivative(
                smuggled_parent,
                expected_parent_mtz_sha256=smuggled_parent_sha,
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values=[1, 0],
                free_value=0,
                synthetic_fixture=True,
            )

        # 6. Reject other malformed trailer / END boundary variants across parent, derivative, and control:
        #    - MTZENDOFHEADERS followed by payload
        #    - duplicate MTZENDOFHEADERS card
        #    - extra header card after END
        #    - second END card after END
        #    - non-80-byte tail fragment after END
        #    - ambiguous 'END EXTRA' card before END
        #    - leading-space ' END' card
        #    - MTZENDOFHEADERS card appearing before END
        #    - missing END record
        for bad_case, mutator, expected_err in (
            (
                "mtzendofheaders_plus_parent_payload",
                lambda b: b + mtz_eof_card + parent_bytes,
                r"unsupported trailing bytes after END record",
            ),
            (
                "double_mtzendofheaders_card",
                lambda b: b + mtz_eof_card + mtz_eof_card,
                r"unsupported trailing bytes after END record",
            ),
            (
                "extra_title_card_after_end",
                lambda b: b + _pad80("TITLE smuggled_after_end"),
                r"unsupported trailing bytes after END record",
            ),
            (
                "second_end_card_after_end",
                lambda b: b + _pad80("END"),
                r"unsupported trailing bytes after END record",
            ),
            (
                "non_80_byte_tail_fragment_after_end",
                lambda b: b + b"SMUGGLED_TAIL",
                r"unsupported trailing bytes after END record",
            ),
            (
                "ambiguous_end_extra_card",
                lambda b: b[:-80] + _pad80("END EXTRA") + _pad80("END"),
                r"malformed or ambiguous END header record",
            ),
            (
                "leading_space_end_card",
                lambda b: b[:-80] + _pad80(" END"),
                r"malformed or ambiguous END header record",
            ),
            (
                "mtzendofheaders_before_end",
                lambda b: b[:-80] + mtz_eof_card + _pad80("END"),
                r"unexpected MTZENDOFHEADERS record .* before END record",
            ),
            (
                "missing_end_record",
                lambda b: b[:-80],
                r"MTZ header has no END record",
            ),
            (
                "incomplete_record_before_end",
                lambda b: b[:-80] + b"SHORT",
                r"incomplete 5-byte header record .* before END record",
            ),
        ):
            with self.subTest(bad_case=bad_case, target="derivative"):
                bad_deriv = mutator(deriv_bytes)
                with self.assertRaisesRegex(ValueError, expected_err):
                    audit_rsleep_mtz_derivative(
                        parent_bytes,
                        bad_deriv,
                        ctrl_bytes,
                        plan_receipt=plan_receipt,
                    )
            with self.subTest(bad_case=bad_case, target="control"):
                bad_ctrl = mutator(ctrl_bytes)
                with self.assertRaisesRegex(ValueError, expected_err):
                    audit_rsleep_mtz_derivative(
                        parent_bytes,
                        deriv_bytes,
                        bad_ctrl,
                        plan_receipt=plan_receipt,
                    )
            with self.subTest(bad_case=bad_case, target="parent"):
                bad_parent = mutator(parent_bytes)
                with self.assertRaisesRegex(ValueError, expected_err):
                    transform_rsleep_mtz_derivative(
                        bad_parent,
                        expected_parent_mtz_sha256=hashlib.sha256(
                            bad_parent
                        ).hexdigest(),
                        input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                        flag_values=[1, 0],
                        free_value=0,
                        synthetic_fixture=True,
                    )

    def test_projected_sort_metadata_remapping_clearing_and_audit(self) -> None:
        """Verify projected SORT remapping (col 7->5 in 12-col interleaved, col 8->6 in 8-col, HKL 1 2 3 retained), clearing of stripped or unsubstantiated sort keys, absent-SORT preservation, exact-parent control exception, and rejection of invalid or rehashed SORT mutations (#1458)."""
        sparse_datasets = (
            (0, "HKLIN", "HKLIN", "HKLIN", "0.00000"),
            (7, "proj_seven", "xtal_seven", "ds_seven", "1.234567890123"),
            (
                23,
                "proj_twentythree",
                "xtal_twentythree",
                "ds_twentythree",
                "0.979345678901",
            ),
        )
        # 12-column interleaved parent: SIGFP is at 1-based column 7, FREE is at 1-based column 5.
        # In the 6-column whitelisted output [H, K, L, FREE, SIGFP, FP], FREE is column 4 and SIGFP is column 5.
        interleaved_12_cols = (
            ("H", "H", 0),          # 1
            ("K", "H", 0),          # 2
            ("L", "H", 0),          # 3
            ("HLA", "A", 7),        # 4 (stripped)
            ("FREE", "I", 23),      # 5 -> output col 4
            ("HLB", "A", 7),        # 6 (stripped)
            ("SIGFP", "Q", 7),      # 7 -> output col 5
            ("F_ALT", "F", 23),     # 8 (stripped)
            ("FP", "F", 7),         # 9 -> output col 6
            ("SIGF_ALT", "Q", 23),  # 10 (stripped)
            ("PHIC", "P", 7),       # 11 (stripped)
            ("FOM", "W", 7),        # 12 (stripped)
        )

        # 1. 12-column interleaved parent with SORT 7 0 0 0 0 (SIGFP) and SORT 7 5 3 2 1 (SIGFP, FREE, L, K, H).
        #    With nan_f_padding_rows=0 and nonpositive_sigf_padding_rows=0, rows 0..59 have SIGFP=1.25, FREE=0.0
        #    and rows 60..1099 have SIGFP=1.5, FREE=1.0, with (L, K, H) strictly increasing within each block,
        #    so both sort key prefixes are substantiated by actual surviving row order.
        for parent_sort_card, expected_out_card, expected_out_indices, expected_labels in (
            ("SORT 7 0 0 0 0", "SORT 5 0 0 0 0", [5, 0, 0, 0, 0], ["SIGFP"]),
            (
                "SORT 7 5 3 2 1",
                "SORT 5 4 3 2 1",
                [5, 4, 3, 2, 1],
                ["SIGFP", "FREE", "L", "K", "H"],
            ),
        ):
            with self.subTest(interleaved_12_sort=parent_sort_card):
                parent_12 = build_complete_gemmi_mtz_bytes(
                    work_rows=1040,
                    free_rows=60,
                    nan_f_padding_rows=0,
                    nonpositive_sigf_padding_rows=0,
                    f_label="FP",
                    sigf_label="SIGFP",
                    flag_label="FREE",
                    columns_spec=interleaved_12_cols,
                    datasets_spec=sparse_datasets,
                    sort_card_override=parent_sort_card,
                )
                bundle_12 = transform_rsleep_mtz_derivative(
                    parent_12,
                    input_labels=("FP", "SIGFP", "FREE"),
                    flag_values=[1, 0],
                    free_value=0,
                    synthetic_fixture=True,
                )
                manifest_12 = bundle_12["transformation_manifest"]
                audit_12 = bundle_12["audit_receipt"]
                deriv_12 = bundle_12["common_analysis_derivative_bytes"]
                ctrl_12 = bundle_12["hygiene_matched_pre_rsleep_control_bytes"]
                plan_12 = bundle_12["plan_receipt"]
                assert ctrl_12 is not None

                self.assertEqual(
                    manifest_12["sort_summary"]["parent_sort_card"],
                    parent_sort_card,
                )
                self.assertEqual(
                    manifest_12["sort_summary"]["derivative_sort_card"],
                    expected_out_card,
                )
                self.assertEqual(
                    manifest_12["sort_summary"]["derivative_sort_order_indices"],
                    expected_out_indices,
                )
                self.assertEqual(
                    manifest_12["sort_summary"]["derivative_active_sort_key_labels"],
                    expected_labels,
                )
                self.assertEqual(
                    manifest_12["sort_summary"]["derivative_sort_projection_action"],
                    "remapped_retained_sort_keys",
                )
                self.assertEqual(
                    manifest_12["sort_summary"]["control_sort_card"],
                    expected_out_card,
                )
                self.assertEqual(
                    manifest_12["sort_summary"]["control_sort_order_indices"],
                    expected_out_indices,
                )
                self.assertEqual(
                    manifest_12["sort_summary"]["control_sort_projection_action"],
                    "remapped_retained_sort_keys",
                )
                self.assertEqual(
                    audit_12["common_analysis_derivative_audit"]["gemmi_readback"][
                        "sort_order_indices"
                    ],
                    expected_out_indices,
                )
                self.assertEqual(
                    audit_12["hygiene_matched_pre_rsleep_control_audit"][
                        "gemmi_readback"
                    ]["sort_order_indices"],
                    expected_out_indices,
                )

                # Reject derivative or control if stale parent SORT (e.g. SORT 7 0 0 0 0, out of range > 6)
                # or wrong projected SORT (e.g. SORT 1 2 3 0 0 or SORT 0 0 0 0 0) is written, even if manifest hashes are regenerated.
                for forged_sort_card, expected_err in (
                    (
                        parent_sort_card,
                        r"out of valid range 0\.\.6",
                    ),
                    (
                        "SORT 1 2 3 0 0",
                        r"MTZ SORT metadata .* does not match expected projected SORT",
                    ),
                    (
                        "SORT 0 0 0 0 0",
                        r"MTZ SORT metadata .* does not match expected projected SORT",
                    ),
                ):
                    forged_deriv = _replace_single_mtz_header_card_in_place(
                        deriv_12,
                        expected_out_card,
                        forged_sort_card,
                    )
                    forged_deriv_sha = hashlib.sha256(forged_deriv).hexdigest()
                    rehashed_manifest_deriv = copy.deepcopy(manifest_12)
                    rehashed_manifest_deriv[
                        "common_analysis_derivative_mtz_sha256"
                    ] = forged_deriv_sha
                    rehashed_manifest_deriv["transformation_steps"][2][
                        "output_sha256"
                    ] = forged_deriv_sha
                    rehashed_manifest_deriv["sort_summary"][
                        "derivative_sort_card"
                    ] = forged_sort_card
                    rehashed_manifest_deriv_no_sha = {
                        k: v
                        for k, v in rehashed_manifest_deriv.items()
                        if k != "transformation_manifest_sha256"
                    }
                    rehashed_manifest_deriv[
                        "transformation_manifest_sha256"
                    ] = canonical_json_sha256(rehashed_manifest_deriv_no_sha)

                    with self.assertRaisesRegex(ValueError, expected_err):
                        audit_rsleep_mtz_derivative(
                            parent_12,
                            forged_deriv,
                            ctrl_12,
                            plan_receipt=plan_12,
                        )
                    with self.assertRaisesRegex(ValueError, expected_err):
                        verify_rsleep_transformation_manifest(
                            rehashed_manifest_deriv,
                            parent_mtz_bytes=parent_12,
                            common_analysis_derivative_bytes=forged_deriv,
                            hygiene_matched_pre_rsleep_control_bytes=ctrl_12,
                            plan_receipt=plan_12,
                        )

                    forged_ctrl = _replace_single_mtz_header_card_in_place(
                        ctrl_12,
                        expected_out_card,
                        forged_sort_card,
                    )
                    forged_ctrl_sha = hashlib.sha256(forged_ctrl).hexdigest()
                    rehashed_manifest_ctrl = copy.deepcopy(manifest_12)
                    rehashed_manifest_ctrl[
                        "hygiene_matched_pre_rsleep_control_mtz_sha256"
                    ] = forged_ctrl_sha
                    rehashed_manifest_ctrl[
                        "effective_hygienic_pre_rsleep_reference_mtz_sha256"
                    ] = forged_ctrl_sha
                    rehashed_manifest_ctrl["transformation_steps"][3][
                        "control_sha256"
                    ] = forged_ctrl_sha
                    rehashed_manifest_ctrl["sort_summary"][
                        "control_sort_card"
                    ] = forged_sort_card
                    rehashed_manifest_ctrl_no_sha = {
                        k: v
                        for k, v in rehashed_manifest_ctrl.items()
                        if k != "transformation_manifest_sha256"
                    }
                    rehashed_manifest_ctrl[
                        "transformation_manifest_sha256"
                    ] = canonical_json_sha256(rehashed_manifest_ctrl_no_sha)

                    with self.assertRaisesRegex(ValueError, expected_err):
                        audit_rsleep_mtz_derivative(
                            parent_12,
                            deriv_12,
                            forged_ctrl,
                            plan_receipt=plan_12,
                        )
                    with self.assertRaisesRegex(ValueError, expected_err):
                        verify_rsleep_transformation_manifest(
                            rehashed_manifest_ctrl,
                            parent_mtz_bytes=parent_12,
                            common_analysis_derivative_bytes=deriv_12,
                            hygiene_matched_pre_rsleep_control_bytes=forged_ctrl,
                            plan_receipt=plan_12,
                        )

        # 2. 8-column parent where R-free-flags is at 1-based column 8 and moves to column 6 in the 6-column output:
        #    SORT 8 0 0 0 0 -> SORT 6 0 0 0 0, and SORT 8 3 2 1 0 -> SORT 6 3 2 1 0.
        eight_col_spec = (
            ("H", "H", 0),             # 1
            ("K", "H", 0),             # 2
            ("L", "H", 0),             # 3
            ("HLA", "A", 1),           # 4 (stripped)
            ("HLB", "A", 1),           # 5 (stripped)
            ("FOBS", "F", 1),          # 6 -> output col 4
            ("SIGFOBS", "Q", 1),       # 7 -> output col 5
            ("R-free-flags", "I", 1),  # 8 -> output col 6
        )
        for parent_sort_8, expected_sort_6, expected_indices_6 in (
            ("SORT 8 0 0 0 0", "SORT 6 0 0 0 0", [6, 0, 0, 0, 0]),
            ("SORT 8 3 2 1 0", "SORT 6 3 2 1 0", [6, 3, 2, 1, 0]),
        ):
            with self.subTest(eight_col_sort=parent_sort_8):
                parent_8 = build_complete_gemmi_mtz_bytes(
                    work_rows=1040,
                    free_rows=60,
                    nan_f_padding_rows=0,
                    nonpositive_sigf_padding_rows=0,
                    columns_spec=eight_col_spec,
                    sort_card_override=parent_sort_8,
                )
                bundle_8 = transform_rsleep_mtz_derivative(
                    parent_8,
                    input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                    flag_values=[1, 0],
                    free_value=0,
                    synthetic_fixture=True,
                )
                manifest_8 = bundle_8["transformation_manifest"]
                self.assertEqual(
                    manifest_8["sort_summary"]["parent_sort_card"],
                    parent_sort_8,
                )
                self.assertEqual(
                    manifest_8["sort_summary"]["derivative_sort_card"],
                    expected_sort_6,
                )
                self.assertEqual(
                    manifest_8["sort_summary"]["derivative_sort_order_indices"],
                    expected_indices_6,
                )
                self.assertEqual(
                    manifest_8["sort_summary"]["derivative_sort_projection_action"],
                    "remapped_retained_sort_keys",
                )
                self.assertEqual(
                    manifest_8["sort_summary"]["control_sort_card"],
                    expected_sort_6,
                )
                self.assertEqual(
                    manifest_8["sort_summary"]["control_sort_order_indices"],
                    expected_indices_6,
                )

        # 3. Standard SORT 1 2 3 0 0 on (H, K, L)-sorted rows (sort_rows_by_hkl=True) is retained as SORT 1 2 3 0 0.
        parent_hkl_sorted = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            include_ancillary_columns=True,
            sort_card_override="SORT 1 2 3 0 0",
            sort_rows_by_hkl=True,
        )
        bundle_hkl_sorted = transform_rsleep_mtz_derivative(
            parent_hkl_sorted,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        manifest_hkl_sorted = bundle_hkl_sorted["transformation_manifest"]
        self.assertEqual(
            manifest_hkl_sorted["sort_summary"]["derivative_sort_card"],
            "SORT 1 2 3 0 0",
        )
        self.assertEqual(
            manifest_hkl_sorted["sort_summary"]["derivative_sort_order_indices"],
            [1, 2, 3, 0, 0],
        )
        self.assertEqual(
            manifest_hkl_sorted["sort_summary"]["derivative_sort_projection_action"],
            "remapped_retained_sort_keys",
        )
        self.assertEqual(
            manifest_hkl_sorted["sort_summary"]["control_sort_card"],
            "SORT 1 2 3 0 0",
        )

        # 4. Removed sort key column (e.g. HLA at column 4 in 12-column parent) is cleared to SORT 0 0 0 0 0.
        for stripped_sort_card in ("SORT 4 0 0 0 0", "SORT 3 2 1 4 0"):
            with self.subTest(stripped_sort_card=stripped_sort_card):
                parent_stripped_key = build_complete_gemmi_mtz_bytes(
                    work_rows=1040,
                    free_rows=60,
                    include_ancillary_columns=True,
                    sort_card_override=stripped_sort_card,
                )
                bundle_stripped_key = transform_rsleep_mtz_derivative(
                    parent_stripped_key,
                    input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                    flag_values=[1, 0],
                    free_value=0,
                    synthetic_fixture=True,
                )
                manifest_stripped = bundle_stripped_key["transformation_manifest"]
                self.assertEqual(
                    manifest_stripped["sort_summary"]["derivative_sort_card"],
                    "SORT 0 0 0 0 0",
                )
                self.assertEqual(
                    manifest_stripped["sort_summary"]["derivative_sort_order_indices"],
                    [0, 0, 0, 0, 0],
                )
                self.assertEqual(
                    manifest_stripped["sort_summary"][
                        "derivative_sort_projection_action"
                    ],
                    "cleared_stripped_sort_keys",
                )
                self.assertEqual(
                    manifest_stripped["sort_summary"]["control_sort_card"],
                    "SORT 0 0 0 0 0",
                )
                self.assertEqual(
                    manifest_stripped["sort_summary"][
                        "control_sort_projection_action"
                    ],
                    "cleared_stripped_sort_keys",
                )

        # 5. Unsubstantiated source SORT declaration (default (L, K, H) row order with SORT 1 2 3 0 0)
        #    is cleared to SORT 0 0 0 0 0 on newly materialized outputs without altering raw row order.
        parent_unsubstantiated = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            include_ancillary_columns=True,
            sort_card_override="SORT 1 2 3 0 0",
            sort_rows_by_hkl=False,
        )
        bundle_unsubstantiated = transform_rsleep_mtz_derivative(
            parent_unsubstantiated,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        manifest_unsub = bundle_unsubstantiated["transformation_manifest"]
        self.assertEqual(
            manifest_unsub["sort_summary"]["derivative_sort_card"],
            "SORT 0 0 0 0 0",
        )
        self.assertEqual(
            manifest_unsub["sort_summary"]["derivative_sort_projection_action"],
            "cleared_unsubstantiated_source_order",
        )
        self.assertEqual(
            manifest_unsub["sort_summary"]["control_sort_card"],
            "SORT 0 0 0 0 0",
        )
        self.assertEqual(
            manifest_unsub["sort_summary"]["control_sort_projection_action"],
            "cleared_unsubstantiated_source_order",
        )

        # 6. Parent with SORT 0 0 0 0 0, leading-zero digit tokens (SORT 00 0 0 0 0 / SORT 01 02 03 0 0),
        #    or no SORT card (sort_card_override=None).
        parent_zero_sort = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            include_ancillary_columns=True,
            sort_card_override="SORT 0 0 0 0 0",
        )
        bundle_zero_sort = transform_rsleep_mtz_derivative(
            parent_zero_sort,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        self.assertEqual(
            bundle_zero_sort["transformation_manifest"]["sort_summary"][
                "derivative_sort_card"
            ],
            "SORT 0 0 0 0 0",
        )
        self.assertEqual(
            bundle_zero_sort["transformation_manifest"]["sort_summary"][
                "derivative_sort_projection_action"
            ],
            "preserved_zero_sort",
        )

        # Legitimate leading-zero ASCII decimal digit tokens ('SORT 00 0 0 0 0' and 'SORT 01 02 03 0 0')
        hyg_leading_zero_parent = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            include_ancillary_columns=False,
            sort_card_override="SORT 00 0 0 0 0",
        )
        bundle_hyg_leading_zero = transform_rsleep_mtz_derivative(
            hyg_leading_zero_parent,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        self.assertEqual(
            bundle_hyg_leading_zero["transformation_manifest"]["sort_summary"][
                "parent_sort_card"
            ],
            "SORT 00 0 0 0 0",
        )
        self.assertEqual(
            bundle_hyg_leading_zero["transformation_manifest"]["sort_summary"][
                "derivative_sort_card"
            ],
            "SORT 0 0 0 0 0",
        )
        self.assertEqual(
            bundle_hyg_leading_zero["transformation_manifest"]["sort_summary"][
                "control_sort_card"
            ],
            "SORT 00 0 0 0 0",
        )
        self.assertTrue(
            bundle_hyg_leading_zero["transformation_manifest"]["sort_summary"][
                "control_used_exact_parent_sort_exception"
            ]
        )

        parent_leading_zero_hkl = _replace_single_mtz_header_card_in_place(
            parent_hkl_sorted,
            "SORT 1 2 3 0 0",
            "SORT 01 02 03 0 0",
        )
        bundle_leading_zero_hkl = transform_rsleep_mtz_derivative(
            parent_leading_zero_hkl,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        self.assertEqual(
            bundle_leading_zero_hkl["transformation_manifest"]["sort_summary"][
                "derivative_sort_card"
            ],
            "SORT 1 2 3 0 0",
        )
        self.assertEqual(
            bundle_leading_zero_hkl["transformation_manifest"]["sort_summary"][
                "derivative_sort_order_indices"
            ],
            [1, 2, 3, 0, 0],
        )

        parent_no_sort = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            include_ancillary_columns=True,
            sort_card_override=None,
        )
        bundle_no_sort = transform_rsleep_mtz_derivative(
            parent_no_sort,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        manifest_no_sort = bundle_no_sort["transformation_manifest"]
        self.assertFalse(manifest_no_sort["sort_summary"]["parent_sort_present"])
        self.assertIsNone(manifest_no_sort["sort_summary"]["parent_sort_card"])
        self.assertFalse(
            manifest_no_sort["sort_summary"]["derivative_sort_present"]
        )
        self.assertIsNone(manifest_no_sort["sort_summary"]["derivative_sort_card"])
        self.assertEqual(
            manifest_no_sort["sort_summary"]["derivative_sort_order_indices"],
            [0, 0, 0, 0, 0],
        )
        self.assertEqual(
            manifest_no_sort["sort_summary"]["derivative_sort_projection_action"],
            "absent_in_parent",
        )
        self.assertFalse(manifest_no_sort["sort_summary"]["control_sort_present"])
        self.assertIsNone(manifest_no_sort["sort_summary"]["control_sort_card"])

        # 7. Malformed, out-of-range, non-contiguous, duplicated-index, or duplicate-card SORT records fail closed.
        for bad_sort_case, sort_cards, expected_err in (
            (
                "too_few_tokens",
                ["SORT 1 2 3"],
                r"must have 5 integer tokens",
            ),
            (
                "too_many_tokens",
                ["SORT 1 2 3 0 0 0"],
                r"must have 5 integer tokens",
            ),
            (
                "non_integer_token",
                ["SORT 1 2 X 0 0"],
                r"must contain 5 base-10 integer tokens",
            ),
            (
                "underscore_zero_token",
                ["SORT 0_0 0 0 0 0"],
                r"parent MTZ SORT record must contain 5 base-10 integer tokens, got '0_0'",
            ),
            (
                "underscore_nonzero_token",
                ["SORT 1_0 0 0 0 0"],
                r"parent MTZ SORT record must contain 5 base-10 integer tokens, got '1_0'",
            ),
            (
                "underscore_negative_token",
                ["SORT -1_0 0 0 0 0"],
                r"parent MTZ SORT record must contain 5 base-10 integer tokens, got '-1_0'",
            ),
            (
                "double_quoted_zero_token",
                ['SORT "0" 0 0 0 0'],
                r"parent MTZ SORT record must contain 5 base-10 integer tokens, got '\"0\"'",
            ),
            (
                "single_quoted_zero_token",
                ["SORT '0' 0 0 0 0"],
                r'parent MTZ SORT record must contain 5 base-10 integer tokens, got "\x270\x27"',
            ),
            (
                "backslash_escaped_zero_token",
                [r"SORT \0 0 0 0 0"],
                r"parent MTZ SORT record must contain 5 base-10 integer tokens, got '\\\\0'",
            ),
            (
                "double_quoted_nonzero_token",
                ['SORT "1" 2 3 0 0'],
                r"parent MTZ SORT record must contain 5 base-10 integer tokens, got '\"1\"'",
            ),
            (
                "quoted_sort_keyword",
                ['"SORT" 0 0 0 0 0'],
                r"parent MTZ SORT record must begin with literal 'SORT' keyword",
            ),
            (
                "leading_plus_token",
                ["SORT +1 2 3 0 0"],
                r"parent MTZ SORT record must contain 5 base-10 integer tokens, got '\+1'",
            ),
            (
                "signed_negative_zero_token",
                ["SORT -0 0 0 0 0"],
                r"parent MTZ SORT record must contain 5 base-10 integer tokens, got '-0'",
            ),
            (
                "negative_index",
                ["SORT -1 2 3 0 0"],
                r"out of valid range 0\.\.12",
            ),
            (
                "index_exceeds_ncols",
                ["SORT 13 0 0 0 0"],
                r"out of valid range 0\.\.12",
            ),
            (
                "non_contiguous_leading_zero",
                ["SORT 0 1 2 0 0"],
                r"nonzero sort key indices must form a contiguous leading prefix",
            ),
            (
                "non_contiguous_embedded_zero",
                ["SORT 1 0 2 0 0"],
                r"nonzero sort key indices must form a contiguous leading prefix",
            ),
            (
                "duplicate_nonzero_index",
                ["SORT 1 1 2 0 0"],
                r"duplicate nonzero column index 1",
            ),
            (
                "duplicate_sort_cards",
                ["SORT 1 2 3 0 0", "SORT 1 2 3 0 0"],
                r"has 2 SORT records \(at most one SORT record is allowed\)",
            ),
        ):
            with self.subTest(bad_sort_case=bad_sort_case):
                bad_parent = _replace_mtz_header_cards(
                    parent_unsubstantiated,
                    "SORT",
                    sort_cards,
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    transform_rsleep_mtz_derivative(
                        bad_parent,
                        input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                        flag_values=[1, 0],
                        free_value=0,
                        synthetic_fixture=True,
                    )

        # 8. Underscore-zero, double-quoted-zero, single-quoted-zero, and backslash-escaped-zero
        #    SORT cards on derivative, control, and 6-column exact-parent hygienic control must be
        #    rejected by the literal lexical SORT token guard in audit_rsleep_mtz_derivative and
        #    verify_rsleep_transformation_manifest (even when all manifest SHA-256s and plan receipts
        #    are recomputed, and even though Gemmi parses those cards as sort_order=[0, 0, 0, 0, 0]) (#1465).
        deriv_zero = bundle_zero_sort["common_analysis_derivative_bytes"]
        ctrl_zero = bundle_zero_sort["hygiene_matched_pre_rsleep_control_bytes"]
        plan_zero = bundle_zero_sort["plan_receipt"]
        manifest_zero = bundle_zero_sort["transformation_manifest"]
        assert ctrl_zero is not None

        hyg_parent_zero = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            include_ancillary_columns=False,
            sort_card_override="SORT 0 0 0 0 0",
        )
        bundle_hyg_zero = transform_rsleep_mtz_derivative(
            hyg_parent_zero,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        deriv_hyg_zero = bundle_hyg_zero["common_analysis_derivative_bytes"]
        plan_hyg_zero = bundle_hyg_zero["plan_receipt"]
        manifest_hyg_zero = bundle_hyg_zero["transformation_manifest"]

        for bad_zero_label, bad_zero_card, token_err_suffix in (
            (
                "underscore_zero",
                "SORT 0_0 0 0 0 0",
                r"MTZ SORT record must contain 5 base-10 integer tokens, got '0_0'",
            ),
            (
                "double_quoted_zero",
                'SORT "0" 0 0 0 0',
                r"MTZ SORT record must contain 5 base-10 integer tokens, got '\"0\"'",
            ),
            (
                "single_quoted_zero",
                "SORT '0' 0 0 0 0",
                r'MTZ SORT record must contain 5 base-10 integer tokens, got "\x270\x27"',
            ),
            (
                "backslash_escaped_zero",
                r"SORT \0 0 0 0 0",
                r"MTZ SORT record must contain 5 base-10 integer tokens, got '\\\\0'",
            ),
        ):
            with self.subTest(bad_zero_sort_card=bad_zero_label):
                bad_deriv = _replace_single_mtz_header_card_in_place(
                    deriv_zero,
                    "SORT 0 0 0 0 0",
                    bad_zero_card,
                )
                self.assertEqual(
                    list(
                        _gemmi_read_mtz_from_bytes(
                            bad_deriv, role_label=f"{bad_zero_label}_probe"
                        ).sort_order
                    ),
                    [0, 0, 0, 0, 0],
                )
                bad_deriv_sha = hashlib.sha256(bad_deriv).hexdigest()
                rehashed_manifest_deriv_bad = copy.deepcopy(manifest_zero)
                rehashed_manifest_deriv_bad[
                    "common_analysis_derivative_mtz_sha256"
                ] = bad_deriv_sha
                rehashed_manifest_deriv_bad["transformation_steps"][2][
                    "output_sha256"
                ] = bad_deriv_sha
                rehashed_manifest_deriv_bad["sort_summary"][
                    "derivative_sort_card"
                ] = bad_zero_card
                rehashed_manifest_deriv_bad_no_sha = {
                    k: v
                    for k, v in rehashed_manifest_deriv_bad.items()
                    if k != "transformation_manifest_sha256"
                }
                rehashed_manifest_deriv_bad[
                    "transformation_manifest_sha256"
                ] = canonical_json_sha256(rehashed_manifest_deriv_bad_no_sha)

                deriv_err = rf"common_analysis_derivative {token_err_suffix}"
                with self.assertRaisesRegex(ValueError, deriv_err):
                    audit_rsleep_mtz_derivative(
                        parent_zero_sort,
                        bad_deriv,
                        ctrl_zero,
                        plan_receipt=plan_zero,
                    )
                with self.assertRaisesRegex(ValueError, deriv_err):
                    verify_rsleep_transformation_manifest(
                        rehashed_manifest_deriv_bad,
                        parent_mtz_bytes=parent_zero_sort,
                        common_analysis_derivative_bytes=bad_deriv,
                        hygiene_matched_pre_rsleep_control_bytes=ctrl_zero,
                        plan_receipt=plan_zero,
                    )

                bad_ctrl = _replace_single_mtz_header_card_in_place(
                    ctrl_zero,
                    "SORT 0 0 0 0 0",
                    bad_zero_card,
                )
                bad_ctrl_sha = hashlib.sha256(bad_ctrl).hexdigest()
                rehashed_manifest_ctrl_bad = copy.deepcopy(manifest_zero)
                rehashed_manifest_ctrl_bad[
                    "hygiene_matched_pre_rsleep_control_mtz_sha256"
                ] = bad_ctrl_sha
                rehashed_manifest_ctrl_bad[
                    "effective_hygienic_pre_rsleep_reference_mtz_sha256"
                ] = bad_ctrl_sha
                rehashed_manifest_ctrl_bad["transformation_steps"][3][
                    "control_sha256"
                ] = bad_ctrl_sha
                rehashed_manifest_ctrl_bad["sort_summary"][
                    "control_sort_card"
                ] = bad_zero_card
                rehashed_manifest_ctrl_bad_no_sha = {
                    k: v
                    for k, v in rehashed_manifest_ctrl_bad.items()
                    if k != "transformation_manifest_sha256"
                }
                rehashed_manifest_ctrl_bad[
                    "transformation_manifest_sha256"
                ] = canonical_json_sha256(rehashed_manifest_ctrl_bad_no_sha)

                ctrl_err = rf"hygiene_matched_pre_rsleep_control {token_err_suffix}"
                with self.assertRaisesRegex(ValueError, ctrl_err):
                    audit_rsleep_mtz_derivative(
                        parent_zero_sort,
                        deriv_zero,
                        bad_ctrl,
                        plan_receipt=plan_zero,
                    )
                with self.assertRaisesRegex(ValueError, ctrl_err):
                    verify_rsleep_transformation_manifest(
                        rehashed_manifest_ctrl_bad,
                        parent_mtz_bytes=parent_zero_sort,
                        common_analysis_derivative_bytes=deriv_zero,
                        hygiene_matched_pre_rsleep_control_bytes=bad_ctrl,
                        plan_receipt=plan_zero,
                    )

                # 6-column parent_already_hygienic=True exact-parent control path
                hyg_parent_bad = _replace_single_mtz_header_card_in_place(
                    hyg_parent_zero,
                    "SORT 0 0 0 0 0",
                    bad_zero_card,
                )
                hyg_parent_bad_sha = hashlib.sha256(hyg_parent_bad).hexdigest()
                parent_err = rf"parent {token_err_suffix}"

                with self.assertRaisesRegex(ValueError, parent_err):
                    transform_rsleep_mtz_derivative(
                        hyg_parent_bad,
                        input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                        flag_values=[1, 0],
                        free_value=0,
                        synthetic_fixture=True,
                    )

                rehashed_manifest_hyg_ctrl = copy.deepcopy(manifest_hyg_zero)
                rehashed_manifest_hyg_ctrl[
                    "hygiene_matched_pre_rsleep_control_mtz_sha256"
                ] = hyg_parent_bad_sha
                rehashed_manifest_hyg_ctrl[
                    "effective_hygienic_pre_rsleep_reference_mtz_sha256"
                ] = hyg_parent_bad_sha
                rehashed_manifest_hyg_ctrl["transformation_steps"][3][
                    "control_sha256"
                ] = hyg_parent_bad_sha
                rehashed_manifest_hyg_ctrl["sort_summary"][
                    "control_sort_card"
                ] = bad_zero_card
                rehashed_manifest_hyg_ctrl_no_sha = {
                    k: v
                    for k, v in rehashed_manifest_hyg_ctrl.items()
                    if k != "transformation_manifest_sha256"
                }
                rehashed_manifest_hyg_ctrl[
                    "transformation_manifest_sha256"
                ] = canonical_json_sha256(rehashed_manifest_hyg_ctrl_no_sha)

                with self.assertRaisesRegex(ValueError, ctrl_err):
                    audit_rsleep_mtz_derivative(
                        hyg_parent_zero,
                        deriv_hyg_zero,
                        hyg_parent_bad,
                        plan_receipt=plan_hyg_zero,
                    )
                with self.assertRaisesRegex(ValueError, ctrl_err):
                    verify_rsleep_transformation_manifest(
                        rehashed_manifest_hyg_ctrl,
                        parent_mtz_bytes=hyg_parent_zero,
                        common_analysis_derivative_bytes=deriv_hyg_zero,
                        hygiene_matched_pre_rsleep_control_bytes=hyg_parent_bad,
                        plan_receipt=plan_hyg_zero,
                    )

                plan_hyg_bad = plan_rsleep_partition(
                    hyg_parent_bad,
                    expected_parent_mtz_sha256=hyg_parent_bad_sha,
                    input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                    flag_values=[1, 0],
                    free_value=0,
                    synthetic_fixture=True,
                )
                rehashed_manifest_hyg_both = copy.deepcopy(manifest_hyg_zero)
                rehashed_manifest_hyg_both[
                    "parent_mtz_sha256"
                ] = hyg_parent_bad_sha
                rehashed_manifest_hyg_both["plan_receipt_sha256"] = (
                    plan_hyg_bad["plan_receipt_sha256"]
                )
                rehashed_manifest_hyg_both["transformation_steps"][0][
                    "plan_receipt_sha256"
                ] = plan_hyg_bad["plan_receipt_sha256"]
                rehashed_manifest_hyg_both[
                    "hygiene_matched_pre_rsleep_control_mtz_sha256"
                ] = hyg_parent_bad_sha
                rehashed_manifest_hyg_both[
                    "effective_hygienic_pre_rsleep_reference_mtz_sha256"
                ] = hyg_parent_bad_sha
                rehashed_manifest_hyg_both["transformation_steps"][3][
                    "control_sha256"
                ] = hyg_parent_bad_sha
                rehashed_manifest_hyg_both["sort_summary"][
                    "parent_sort_card"
                ] = bad_zero_card
                rehashed_manifest_hyg_both["sort_summary"][
                    "control_sort_card"
                ] = bad_zero_card
                rehashed_manifest_hyg_both_no_sha = {
                    k: v
                    for k, v in rehashed_manifest_hyg_both.items()
                    if k != "transformation_manifest_sha256"
                }
                rehashed_manifest_hyg_both[
                    "transformation_manifest_sha256"
                ] = canonical_json_sha256(rehashed_manifest_hyg_both_no_sha)

                with self.assertRaisesRegex(ValueError, parent_err):
                    audit_rsleep_mtz_derivative(
                        hyg_parent_bad,
                        deriv_hyg_zero,
                        hyg_parent_bad,
                        plan_receipt=plan_hyg_bad,
                    )
                with self.assertRaisesRegex(ValueError, parent_err):
                    verify_rsleep_transformation_manifest(
                        rehashed_manifest_hyg_both,
                        parent_mtz_bytes=hyg_parent_bad,
                        common_analysis_derivative_bytes=deriv_hyg_zero,
                        hygiene_matched_pre_rsleep_control_bytes=hyg_parent_bad,
                        plan_receipt=plan_hyg_bad,
                        expected_parent_mtz_sha256=hyg_parent_bad_sha,
                    )


class RsleepCustodyAndOrderingTests(unittest.TestCase):
    """Hermetic unit tests for Task 1577: Custodian seal, comparative schedule, packet allowlist/redaction, and ordering state machine."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.target_id = "ANON_T01"
        cls.custodian_id = "custodian_enclave_synthetic_v1"
        cls.hmac_key = b"synthetic-custodian-hmac-key-stage3-2026-11-18"
        cls.alt_hmac_key = b"alternate-untrusted-hmac-key-stage3-2026-11-18"

        # Non-hygienic parent MTZ (with HLA/HLB, F_ALT/SIGF_ALT, PHIC/FOM)
        cls.parent_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            include_ancillary_columns=True,
            title_card="TITLE synthetic_neutral_fixture",
        )
        cls.transform_bundle = transform_rsleep_mtz_derivative(
            cls.parent_bytes,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        cls.deriv_bytes = cls.transform_bundle["common_analysis_derivative_bytes"]
        cls.ctrl_bytes = cls.transform_bundle[
            "hygiene_matched_pre_rsleep_control_bytes"
        ]
        cls.plan_receipt = cls.transform_bundle["plan_receipt"]
        cls.transformation_manifest = cls.transform_bundle[
            "transformation_manifest"
        ]

        # Hygienic 6-column parent MTZ (parent_already_hygienic=True)
        cls.hyg_parent_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            include_ancillary_columns=False,
            title_card="TITLE synthetic_neutral_fixture",
        )
        cls.hyg_bundle = transform_rsleep_mtz_derivative(
            cls.hyg_parent_bytes,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )

        cls.starting_model_bytes = (
            b"CRYST1   40.000   50.000   60.000  90.00  90.00  90.00 P 1           1\n"
            b"ATOM      1  N   ALA A   1      10.000  11.000  12.000  1.00 20.00           N\n"
            b"ATOM      2  CA  ALA A   1      11.200  11.500  12.400  1.00 20.00           C\n"
            b"END\n"
        )
        cls.restraint_bytes_by_id = {
            "LIG1": (
                b"data_comp_LIG\n"
                b"_chem_comp_atom.comp_id LIG\n"
                b"_chem_comp_atom.atom_id C1\n"
            )
        }
        cls.restraint_specs = [
            {
                "restraint_id": "LIG1",
                "relpath": "restraints/LIG1.cif",
                "sha256": hashlib.sha256(
                    cls.restraint_bytes_by_id["LIG1"]
                ).hexdigest(),
                "byte_length": len(cls.restraint_bytes_by_id["LIG1"]),
            }
        ]

    def _build_schedule_entries(
        self,
        *,
        arm2_disposition: str = "scheduled_active",
    ) -> list[dict[str, Any]]:
        return [
            {
                "trajectory_id": "traj_1a_clean",
                "target_id": self.target_id,
                "arm_id": "1a",
                "track_id": "clean_null",
                "session_id": None,
                "scheduled_disposition": "scheduled_active",
            },
            {
                "trajectory_id": "traj_1b_clean",
                "target_id": self.target_id,
                "arm_id": "1b",
                "track_id": "clean_null",
                "session_id": None,
                "scheduled_disposition": "scheduled_active",
            },
            {
                "trajectory_id": "traj_2_human_s1",
                "target_id": self.target_id,
                "arm_id": "2",
                "track_id": "clean_null",
                "session_id": "human_session_01",
                "scheduled_disposition": arm2_disposition,
            },
            {
                "trajectory_id": "traj_3a_deriv",
                "target_id": self.target_id,
                "arm_id": "3a_derivative",
                "track_id": "clean_null",
                "session_id": None,
                "scheduled_disposition": "scheduled_active",
            },
            {
                "trajectory_id": "traj_3b_only",
                "target_id": self.target_id,
                "arm_id": "3b-refine-only",
                "track_id": "clean_null",
                "session_id": None,
                "scheduled_disposition": "scheduled_active",
            },
            {
                "trajectory_id": "traj_3b_readyset",
                "target_id": self.target_id,
                "arm_id": "3b-plus-readyset",
                "track_id": "clean_null",
                "session_id": None,
                "scheduled_disposition": "scheduled_active",
            },
        ]

    def _make_packet_evidence(
        self,
        schedule: dict[str, Any],
        seal: dict[str, Any],
        trajectory_id: str,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Materialize an owned packet and audit its actual bytes, never a placeholder."""
        entry = next(e for e in schedule["entries"] if e["trajectory_id"] == trajectory_id)
        artifacts = {
            "inputs/common_analysis_derivative.mtz": self.deriv_bytes,
            "inputs/starting_model.pdb": self.starting_model_bytes,
            "restraints/LIG1.cif": self.restraint_bytes_by_id["LIG1"],
        }
        descriptors = [
            {
                "role": role,
                "relpath": path,
                "sha256": hashlib.sha256(artifacts[path]).hexdigest(),
                "byte_length": len(artifacts[path]),
                **({"restraint_id": "LIG1"} if role == "allowed_restraint" else {}),
            }
            for role, path in (
                ("common_analysis_derivative", "inputs/common_analysis_derivative.mtz"),
                ("starting_model", "inputs/starting_model.pdb"),
                ("allowed_restraint", "restraints/LIG1.cif"),
            )
        ]
        packet = {
            "schema": RSLEEP_COMPARATIVE_PACKET_SCHEMA,
            "packet_id": f"packet_{trajectory_id}",
            **{key: entry[key] for key in ("target_id", "trajectory_id", "arm_id", "track_id", "session_id")},
            "artifacts": descriptors,
        }
        evidence = {
            "packet_bytes": canonical_json_bytes(packet),
            "artifact_bytes_by_relpath": artifacts,
        }
        audit = audit_rsleep_comparative_packet(
            evidence["packet_bytes"],
            artifact_bytes_by_relpath=artifacts,
            custodian_seal=seal,
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            expected_schedule=schedule,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        return evidence, audit

    def _build_complete_valid_fixture(self) -> dict[str, Any]:
        schedule = freeze_rsleep_comparative_schedule(
            schedule_id="sched_anon_t01_v1",
            target_id=self.target_id,
            entries=self._build_schedule_entries(
                arm2_disposition="scheduled_active"
            ),
            synthetic_fixture=True,
        )
        seal = build_rsleep_custodian_seal(
            seal_id="seal_anon_t01_v1",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_seal_0001",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=schedule,
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        packet_evidence: dict[str, Any] = {}
        packet_audits: dict[str, Any] = {}
        for entry in schedule["entries"]:
            tid = entry["trajectory_id"]
            if tid != "traj_3a_deriv":
                packet_evidence[tid], packet_audits[tid] = self._make_packet_evidence(
                    schedule, seal, tid
                )

        events: list[dict[str, Any]] = [
            {
                "sequence_index": 1,
                "event_id": "evt_01_deriv",
                "event_nonce": "nonce_evt_0001",
                "event_type": "derivative_materialized",
                "target_id": self.target_id,
                "transformation_manifest_sha256": seal[
                    "transformation_manifest_sha256"
                ],
                "audit_receipt_sha256": seal["audit_receipt_sha256"],
                "plan_receipt_sha256": seal["plan_receipt_sha256"],
                "parent_mtz_sha256": seal["parent_mtz_sha256"],
                "common_analysis_derivative_mtz_sha256": seal[
                    "common_analysis_derivative_mtz_sha256"
                ],
                "parent_already_hygienic": seal["parent_already_hygienic"],
                "hygiene_matched_pre_rsleep_control_mtz_sha256": seal[
                    "hygiene_matched_pre_rsleep_control_mtz_sha256"
                ],
                "starting_model_sha256": seal["starting_model_sha256"],
                "allowed_restraints_digest_sha256": seal[
                    "allowed_restraints_digest_sha256"
                ],
            },
            {
                "sequence_index": 2,
                "event_id": "evt_02_seal",
                "event_nonce": "nonce_evt_0002",
                "event_type": "custodian_seal_issued",
                "target_id": self.target_id,
                "custodian_id": self.custodian_id,
                "seal_method": RSLEEP_CUSTODIAN_SEAL_METHOD,
                "seal_nonce": seal["seal_nonce"],
                "custodian_seal_sha256": seal["custodian_seal_sha256"],
                "schedule_sha256": schedule["schedule_sha256"],
                "transformation_manifest_sha256": seal[
                    "transformation_manifest_sha256"
                ],
                "signature_hmac_sha256": seal["signature_hmac_sha256"],
            },
        ]

        # Build trajectories:
        # - traj_1a_clean: executed COMPLETED_COMMENSURABLE
        # - traj_1b_clean: executed FAIL_PROCESS_CRASH_OR_NONZERO_EXIT
        # - traj_2_human_s1: executed COMPLETED_COMMENSURABLE
        # - traj_3a_deriv: pre-execution unavailable (no start event!)
        # - traj_3b_only: executed COMPLETED_COMMENSURABLE
        # - traj_3b_readyset: executed COMPLETED_COMMENSURABLE
        seq = 2
        lock_digests: dict[str, str] = {}
        for entry in schedule["entries"]:
            tid = entry["trajectory_id"]
            arm = entry["arm_id"]
            track = entry["track_id"]
            sess = entry["session_id"]
            term_ev_sha = hashlib.sha256(
                f"term_ev_{tid}".encode("utf-8")
            ).hexdigest()

            if tid == "traj_3a_deriv":
                seq += 1
                fail_sha = hashlib.sha256(
                    f"fail_receipt_{tid}".encode("utf-8")
                ).hexdigest()
                unavail_evt = sign_rsleep_custody_event(
                    {
                        "sequence_index": seq,
                        "event_id": f"evt_{seq:02d}_unavail_{tid}",
                        "event_nonce": f"nonce_evt_{seq:04d}",
                        "event_type": "comparative_trajectory_pre_execution_unavailable",
                        "target_id": self.target_id,
                        "trajectory_id": tid,
                        "arm_id": arm,
                        "track_id": track,
                        "session_id": sess,
                        "custodian_id": self.custodian_id,
                        "custodian_seal_sha256": seal["custodian_seal_sha256"],
                        "schedule_sha256": schedule["schedule_sha256"],
                        "unavailable_marker": "unavailable_not_executed",
                        "completion_status": "FAIL_UNPARSABLE_OR_MISSING_ARTIFACT",
                        "failure_receipt_sha256": fail_sha,
                        "terminal_evidence_sha256": term_ev_sha,
                    },
                    synthetic_hmac_key=self.hmac_key,
                )
                events.append(unavail_evt)

                seq += 1
                lock_evt = sign_rsleep_custody_event(
                    {
                        "sequence_index": seq,
                        "event_id": f"evt_{seq:02d}_lock_{tid}",
                        "event_nonce": f"nonce_evt_{seq:04d}",
                        "event_type": "comparative_trajectory_lock",
                        "target_id": self.target_id,
                        "trajectory_id": tid,
                        "arm_id": arm,
                        "track_id": track,
                        "session_id": sess,
                        "custodian_id": self.custodian_id,
                        "lock_mode": "pre_execution_unavailable",
                        "start_event_id": None,
                        "start_event_sha256": None,
                        "finish_event_id": None,
                        "failure_receipt_event_id": unavail_evt["event_id"],
                        "failure_receipt_sha256": fail_sha,
                        "completion_status": "FAIL_UNPARSABLE_OR_MISSING_ARTIFACT",
                        "input_derivative_mtz_sha256": seal[
                            "common_analysis_derivative_mtz_sha256"
                        ],
                        "starting_model_sha256": seal["starting_model_sha256"],
                        "allowed_restraints_digest_sha256": seal[
                            "allowed_restraints_digest_sha256"
                        ],
                        "custodian_seal_sha256": seal["custodian_seal_sha256"],
                        "schedule_sha256": schedule["schedule_sha256"],
                        "terminal_evidence_sha256": term_ev_sha,
                        "selected_model_sha256": None,
                    },
                    synthetic_hmac_key=self.hmac_key,
                )
                events.append(lock_evt)
                lock_digests[tid] = canonical_json_sha256(lock_evt)
            else:
                seq += 1
                start_evt = {
                    "sequence_index": seq,
                    "event_id": f"evt_{seq:02d}_start_{tid}",
                    "event_nonce": f"nonce_evt_{seq:04d}",
                    "event_type": "comparative_trajectory_start",
                    "target_id": self.target_id,
                    "trajectory_id": tid,
                    "arm_id": arm,
                    "track_id": track,
                    "session_id": sess,
                    "authorization_scope": "comparative_derivative_only",
                    "custodian_seal_sha256": seal["custodian_seal_sha256"],
                    "schedule_sha256": schedule["schedule_sha256"],
                    "input_derivative_mtz_sha256": seal[
                        "common_analysis_derivative_mtz_sha256"
                    ],
                    "starting_model_sha256": seal["starting_model_sha256"],
                    "allowed_restraints_digest_sha256": seal[
                        "allowed_restraints_digest_sha256"
                    ],
                    "comparative_packet_audit_sha256": packet_audits[tid]["comparative_packet_audit_sha256"],
                }
                events.append(start_evt)

                is_exec_fail = tid == "traj_1b_clean"
                comp_status = (
                    "FAIL_PROCESS_CRASH_OR_NONZERO_EXIT"
                    if is_exec_fail
                    else "COMPLETED_COMMENSURABLE"
                )
                sel_model_sha = (
                    None
                    if is_exec_fail
                    else hashlib.sha256(
                        f"model_{tid}".encode("utf-8")
                    ).hexdigest()
                )

                seq += 1
                finish_evt = {
                    "sequence_index": seq,
                    "event_id": f"evt_{seq:02d}_finish_{tid}",
                    "event_nonce": f"nonce_evt_{seq:04d}",
                    "event_type": "comparative_trajectory_finish",
                    "target_id": self.target_id,
                    "trajectory_id": tid,
                    "arm_id": arm,
                    "track_id": track,
                    "session_id": sess,
                    "start_event_id": start_evt["event_id"],
                    "completion_status": comp_status,
                    "terminal_evidence_sha256": term_ev_sha,
                    "selected_model_sha256": sel_model_sha,
                }
                events.append(finish_evt)

                seq += 1
                lock_evt = sign_rsleep_custody_event(
                    {
                        "sequence_index": seq,
                        "event_id": f"evt_{seq:02d}_lock_{tid}",
                        "event_nonce": f"nonce_evt_{seq:04d}",
                        "event_type": "comparative_trajectory_lock",
                        "target_id": self.target_id,
                        "trajectory_id": tid,
                        "arm_id": arm,
                        "track_id": track,
                        "session_id": sess,
                        "custodian_id": self.custodian_id,
                        "lock_mode": "executed_trajectory",
                        "start_event_id": start_evt["event_id"],
                        "start_event_sha256": canonical_json_sha256(start_evt),
                        "finish_event_id": finish_evt["event_id"],
                        "failure_receipt_event_id": None,
                        "failure_receipt_sha256": None,
                        "completion_status": comp_status,
                        "input_derivative_mtz_sha256": seal[
                            "common_analysis_derivative_mtz_sha256"
                        ],
                        "starting_model_sha256": seal["starting_model_sha256"],
                        "allowed_restraints_digest_sha256": seal[
                            "allowed_restraints_digest_sha256"
                        ],
                        "custodian_seal_sha256": seal["custodian_seal_sha256"],
                        "schedule_sha256": schedule["schedule_sha256"],
                        "terminal_evidence_sha256": term_ev_sha,
                        "selected_model_sha256": sel_model_sha,
                    },
                    synthetic_hmac_key=self.hmac_key,
                )
                events.append(lock_evt)
                lock_digests[tid] = canonical_json_sha256(lock_evt)

        all_locks_digest = canonical_json_sha256(
            {
                "locked_trajectories": {
                    k: lock_digests[k] for k in sorted(lock_digests)
                }
            }
        )

        seq += 1
        ctrl_parent_evt = sign_rsleep_custody_event(
            {
                "sequence_index": seq,
                "event_id": f"evt_{seq:02d}_ctrl_parent_3a",
                "event_nonce": f"nonce_evt_{seq:04d}",
                "event_type": "enclave_control_execution",
                "target_id": self.target_id,
                "control_type": "unmodified_parent_arm3a",
                "execution_location": "custodian_enclave",
                "authorization_scope": "custodian_enclave_only",
                "custodian_id": self.custodian_id,
                "input_mtz_sha256": seal["parent_mtz_sha256"],
                "starting_model_sha256": seal["starting_model_sha256"],
                "allowed_restraints_digest_sha256": seal[
                    "allowed_restraints_digest_sha256"
                ],
                "custodian_seal_sha256": seal["custodian_seal_sha256"],
                "schedule_sha256": schedule["schedule_sha256"],
                "all_comparative_locks_digest_sha256": all_locks_digest,
                "completion_status": "COMPLETED_COMMENSURABLE",
                "control_output_evidence_sha256": hashlib.sha256(
                    b"ctrl_parent_3a_out"
                ).hexdigest(),
            },
            synthetic_hmac_key=self.hmac_key,
        )
        events.append(ctrl_parent_evt)

        seq += 1
        ctrl_hyg_evt = sign_rsleep_custody_event(
            {
                "sequence_index": seq,
                "event_id": f"evt_{seq:02d}_ctrl_hygiene",
                "event_nonce": f"nonce_evt_{seq:04d}",
                "event_type": "enclave_control_execution",
                "target_id": self.target_id,
                "control_type": "hygiene_matched_pre_rsleep_control",
                "execution_location": "custodian_enclave",
                "authorization_scope": "custodian_enclave_only",
                "custodian_id": self.custodian_id,
                "input_mtz_sha256": seal[
                    "effective_hygienic_pre_rsleep_reference_mtz_sha256"
                ],
                "starting_model_sha256": seal["starting_model_sha256"],
                "allowed_restraints_digest_sha256": seal[
                    "allowed_restraints_digest_sha256"
                ],
                "custodian_seal_sha256": seal["custodian_seal_sha256"],
                "schedule_sha256": schedule["schedule_sha256"],
                "all_comparative_locks_digest_sha256": all_locks_digest,
                "completion_status": "COMPLETED_COMMENSURABLE",
                "control_output_evidence_sha256": hashlib.sha256(
                    b"ctrl_hygiene_out"
                ).hexdigest(),
            },
            synthetic_hmac_key=self.hmac_key,
        )
        events.append(ctrl_hyg_evt)

        controls_digest = canonical_json_sha256(
            {
                "enclave_controls": {
                    "hygiene_matched_pre_rsleep_control": canonical_json_sha256(
                        ctrl_hyg_evt
                    ),
                    "unmodified_parent_arm3a": canonical_json_sha256(
                        ctrl_parent_evt
                    ),
                }
            }
        )

        seq += 1
        unlock_evt = sign_rsleep_custody_event(
            {
                "sequence_index": seq,
                "event_id": f"evt_{seq:02d}_evaluator_unlock",
                "event_nonce": f"nonce_evt_{seq:04d}",
                "event_type": "evaluator_unlock",
                "target_id": self.target_id,
                "authorization_scope": "custodian_enclave_post_lock_evaluator_unlock",
                "custodian_id": self.custodian_id,
                "custodian_seal_sha256": seal["custodian_seal_sha256"],
                "schedule_sha256": schedule["schedule_sha256"],
                "transformation_manifest_sha256": seal[
                    "transformation_manifest_sha256"
                ],
                "all_comparative_locks_digest_sha256": all_locks_digest,
                "enclave_controls_digest_sha256": controls_digest,
            },
            synthetic_hmac_key=self.hmac_key,
        )
        events.append(unlock_evt)

        custody_manifest = {
            "schema": RSLEEP_CUSTODY_ORDERING_MANIFEST_SCHEMA,
            "convention_version": RSLEEP_CONVENTION_VERSION,
            "manifest_id": "custody_manifest_anon_t01_v1",
            "target_id": self.target_id,
            "custodian_id": self.custodian_id,
            "declared_stage_mode": "complete_evaluation_ready_for_unlock",
            "schedule_sha256": schedule["schedule_sha256"],
            "custodian_seal_sha256": seal["custodian_seal_sha256"],
            "events": events,
        }
        return {
            "schedule": schedule,
            "seal": seal,
            "custody_manifest": custody_manifest,
            "packet_evidence": packet_evidence,
            "packet_audits": packet_audits,
        }

    def test_valid_complete_custody_schedule_with_success_failed_and_pre_execution_unavailable_trajectories(
        self,
    ) -> None:
        """Verify valid complete synthetic schedule, Custodian seal, and ordering state machine."""
        fx = self._build_complete_valid_fixture()
        schedule_before = copy.deepcopy(fx["schedule"])
        seal_before = copy.deepcopy(fx["seal"])
        manifest_before = copy.deepcopy(fx["custody_manifest"])

        verified_sched = verify_rsleep_comparative_schedule(
            canonical_json_bytes(fx["schedule"]),
            expected_target_id=self.target_id,
            expected_schedule_sha256=fx["schedule"]["schedule_sha256"],
        )
        self.assertEqual(verified_sched, fx["schedule"])
        self.assertEqual(
            verified_sched["schema"], RSLEEP_COMPARATIVE_SCHEDULE_SCHEMA
        )

        verified_seal = verify_rsleep_custodian_seal(
            canonical_json_bytes(fx["seal"]),
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            expected_target_id=self.target_id,
            expected_schedule=fx["schedule"],
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        self.assertEqual(verified_seal, fx["seal"])
        self.assertEqual(verified_seal["schema"], RSLEEP_CUSTODIAN_SEAL_SCHEMA)

        receipt = verify_rsleep_custody_ordering_contract(
            canonical_json_bytes(fx["custody_manifest"]),
            comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
            expected_schedule=fx["schedule"],
            expected_custodian_seal=fx["seal"],
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        self.assertEqual(
            receipt["schema"], RSLEEP_CUSTODY_ORDERING_RECEIPT_SCHEMA
        )
        self.assertEqual(
            receipt["custody_manifest_sha256"],
            canonical_json_sha256(fx["custody_manifest"]),
        )
        self.assertTrue(receipt["all_comparative_trajectories_locked"])
        self.assertTrue(receipt["synthetic_evaluator_unlock_event_verified"])
        self.assertIsNotNone(receipt["all_comparative_locks_digest_sha256"])
        self.assertIsNotNone(
            receipt["observed_comparative_locks_digest_sha256"]
        )
        self.assertNotEqual(
            receipt["observed_comparative_locks_digest_sha256"],
            receipt["all_comparative_locks_digest_sha256"],
        )
        self.assertEqual(
            receipt["trajectory_terminal_dispositions"],
            {
                "traj_1a_clean": "executed_succeeded",
                "traj_1b_clean": "executed_failed",
                "traj_2_human_s1": "executed_succeeded",
                "traj_3a_deriv": "pre_execution_unavailable",
                "traj_3b_only": "executed_succeeded",
                "traj_3b_readyset": "executed_succeeded",
            },
        )
        self.assertEqual(
            receipt["trajectory_lineage_by_id"]["traj_1a_clean"][
                "completion_status"
            ],
            "COMPLETED_COMMENSURABLE",
        )
        self.assertIsNotNone(
            receipt["trajectory_lineage_by_id"]["traj_1a_clean"][
                "selected_model_sha256"
            ]
        )
        self.assertEqual(
            receipt["trajectory_lineage_by_id"]["traj_1b_clean"][
                "completion_status"
            ],
            "FAIL_PROCESS_CRASH_OR_NONZERO_EXIT",
        )
        self.assertIsNone(
            receipt["trajectory_lineage_by_id"]["traj_1b_clean"][
                "selected_model_sha256"
            ]
        )
        self.assertEqual(
            receipt["trajectory_lineage_by_id"]["traj_3a_deriv"][
                "unavailable_marker"
            ],
            "unavailable_not_executed",
        )
        self.assertIsNotNone(
            receipt["trajectory_lineage_by_id"]["traj_3a_deriv"][
                "failure_receipt_sha256"
            ]
        )
        self.assertEqual(
            receipt["executed_enclave_controls"],
            [
                "hygiene_matched_pre_rsleep_control",
                "unmodified_parent_arm3a",
            ],
        )
        for false_flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "full_study_allocation_reconciled",
            "public_seed_and_parent_hash_confidentiality_claim",
            "custodian_enclave_locked",
            "custodian_access_controls_assessed",
            "terminal_artifact_bytes_rehashed",
            "runtime_execution_proven_from_signed_declarations",
        ):
            self.assertIs(receipt[false_flag], False)
            self.assertIs(
                verified_seal.get(false_flag, False),
                False,
            )
        self.assertIsNone(receipt["selected_identifier"])
        self.assertEqual(receipt["registration_status"], REGISTRATION_STATUS)
        self.assertEqual(fx["schedule"], schedule_before)
        self.assertEqual(fx["seal"], seal_before)
        self.assertEqual(fx["custody_manifest"], manifest_before)

    def test_staged_arm2_pending_human_permits_computational_starts_blocks_controls_and_unlock_and_rejects_pending_to_signed_failure_mutation(
        self,
    ) -> None:
        """Verify staged Arm 2 boundary and #1432 pending-human disposition binding against signed failure receipts."""
        pending_schedule = freeze_rsleep_comparative_schedule(
            schedule_id="sched_anon_t01_staged_v1",
            target_id=self.target_id,
            entries=self._build_schedule_entries(
                arm2_disposition="pending_human_session"
            ),
            synthetic_fixture=True,
        )
        self.assertEqual(
            pending_schedule["pending_human_trajectory_ids"],
            ["traj_2_human_s1"],
        )
        self.assertIn(
            "traj_2_human_s1",
            pending_schedule["all_comparative_lock_barrier_trajectory_ids"],
        )

        pending_seal = build_rsleep_custodian_seal(
            seal_id="seal_anon_t01_staged_v1",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_seal_staged_01",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=pending_schedule,
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )

        staged_packet_evidence: dict[str, Any] = {}
        staged_packet_audits: dict[str, Any] = {}
        for tid in ("traj_1a_clean", "traj_1b_clean", "traj_3b_only"):
            staged_packet_evidence[tid], staged_packet_audits[tid] = self._make_packet_evidence(
                pending_schedule, pending_seal, tid
            )

        base_events: list[dict[str, Any]] = [
            {
                "sequence_index": 1,
                "event_id": "evt_s01_deriv",
                "event_nonce": "nonce_s_0001",
                "event_type": "derivative_materialized",
                "target_id": self.target_id,
                "transformation_manifest_sha256": pending_seal[
                    "transformation_manifest_sha256"
                ],
                "audit_receipt_sha256": pending_seal["audit_receipt_sha256"],
                "plan_receipt_sha256": pending_seal["plan_receipt_sha256"],
                "parent_mtz_sha256": pending_seal["parent_mtz_sha256"],
                "common_analysis_derivative_mtz_sha256": pending_seal[
                    "common_analysis_derivative_mtz_sha256"
                ],
                "parent_already_hygienic": pending_seal[
                    "parent_already_hygienic"
                ],
                "hygiene_matched_pre_rsleep_control_mtz_sha256": pending_seal[
                    "hygiene_matched_pre_rsleep_control_mtz_sha256"
                ],
                "starting_model_sha256": pending_seal["starting_model_sha256"],
                "allowed_restraints_digest_sha256": pending_seal[
                    "allowed_restraints_digest_sha256"
                ],
            },
            {
                "sequence_index": 2,
                "event_id": "evt_s02_seal",
                "event_nonce": "nonce_s_0002",
                "event_type": "custodian_seal_issued",
                "target_id": self.target_id,
                "custodian_id": self.custodian_id,
                "seal_method": RSLEEP_CUSTODIAN_SEAL_METHOD,
                "seal_nonce": pending_seal["seal_nonce"],
                "custodian_seal_sha256": pending_seal["custodian_seal_sha256"],
                "schedule_sha256": pending_schedule["schedule_sha256"],
                "transformation_manifest_sha256": pending_seal[
                    "transformation_manifest_sha256"
                ],
                "signature_hmac_sha256": pending_seal["signature_hmac_sha256"],
            },
            {
                "sequence_index": 3,
                "event_id": "evt_s03_start_1a",
                "event_nonce": "nonce_s_0003",
                "event_type": "comparative_trajectory_start",
                "target_id": self.target_id,
                "trajectory_id": "traj_1a_clean",
                "arm_id": "1a",
                "track_id": "clean_null",
                "session_id": None,
                "authorization_scope": "comparative_derivative_only",
                "custodian_seal_sha256": pending_seal["custodian_seal_sha256"],
                "schedule_sha256": pending_schedule["schedule_sha256"],
                "input_derivative_mtz_sha256": pending_seal[
                    "common_analysis_derivative_mtz_sha256"
                ],
                "starting_model_sha256": pending_seal["starting_model_sha256"],
                "allowed_restraints_digest_sha256": pending_seal[
                    "allowed_restraints_digest_sha256"
                ],
                "comparative_packet_audit_sha256": staged_packet_audits["traj_1a_clean"]["comparative_packet_audit_sha256"],
            },
        ]

        staged_manifest = {
            "schema": RSLEEP_CUSTODY_ORDERING_MANIFEST_SCHEMA,
            "convention_version": RSLEEP_CONVENTION_VERSION,
            "manifest_id": "custody_manifest_staged_01",
            "target_id": self.target_id,
            "custodian_id": self.custodian_id,
            "declared_stage_mode": "staged_computational_execution_human_pending",
            "schedule_sha256": pending_schedule["schedule_sha256"],
            "custodian_seal_sha256": pending_seal["custodian_seal_sha256"],
            "events": base_events,
        }
        staged_receipt = verify_rsleep_custody_ordering_contract(
            staged_manifest,
            comparative_packet_evidence_by_trajectory_id={
                "traj_1a_clean": staged_packet_evidence["traj_1a_clean"]
            },
            expected_schedule=pending_schedule,
            expected_custodian_seal=pending_seal,
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        self.assertEqual(
            staged_receipt["custody_manifest_sha256"],
            canonical_json_sha256(staged_manifest),
        )
        self.assertFalse(staged_receipt["all_comparative_trajectories_locked"])
        self.assertIsNone(
            staged_receipt["all_comparative_locks_digest_sha256"]
        )
        self.assertIsNone(
            staged_receipt["observed_comparative_locks_digest_sha256"]
        )
        self.assertEqual(
            staged_receipt["observed_locked_trajectory_digests"], {}
        )
        self.assertEqual(
            staged_receipt["in_progress_started_trajectory_ids"],
            ["traj_1a_clean"],
        )
        self.assertEqual(
            staged_receipt["unstarted_trajectory_ids"],
            [
                "traj_1b_clean",
                "traj_3a_deriv",
                "traj_3b_only",
                "traj_3b_readyset",
            ],
        )
        self.assertEqual(
            staged_receipt["pending_human_trajectory_ids"],
            ["traj_2_human_s1"],
        )
        self.assertTrue(staged_receipt["controls_blocked_by_pending_human"])
        self.assertTrue(
            staged_receipt["evaluator_unlock_blocked_by_pending_human"]
        )
        self.assertFalse(
            staged_receipt["synthetic_evaluator_unlock_event_verified"]
        )

        # Materialized human packet bytes do not change the independent pending disposition.
        pending_human_evidence, pending_human_audit = self._make_packet_evidence(
            pending_schedule, pending_seal, "traj_2_human_s1"
        )
        pending_start_manifest = copy.deepcopy(staged_manifest)
        pending_start = copy.deepcopy(base_events[2])
        pending_start.update({
            "sequence_index": 4,
            "event_id": "evt_pending_human_start",
            "event_nonce": "nonce_pending_human_start",
            "trajectory_id": "traj_2_human_s1",
            "arm_id": "2",
            "session_id": "human_session_01",
            "comparative_packet_audit_sha256": pending_human_audit["comparative_packet_audit_sha256"],
        })
        pending_start_manifest["events"].append(pending_start)
        with self.assertRaisesRegex(ValueError, "pending_human_session.*#1432"):
            verify_rsleep_custody_ordering_contract(
                pending_start_manifest,
                comparative_packet_evidence_by_trajectory_id={
                    "traj_1a_clean": staged_packet_evidence["traj_1a_clean"],
                    "traj_2_human_s1": pending_human_evidence,
                },
                expected_schedule=pending_schedule,
                expected_custodian_seal=pending_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # #1471: Two valid signed staged histories with the SAME manifest_id and event count
        # (computational success vs computational failure, different terminal/model hashes
        # and signatures, unavailable terminal evidence, and partial computational progress)
        # must produce different custody_ordering_receipt_sha256 and preserve per-trajectory
        # terminal dispositions and bound evidence/lock identities while keeping pending/unstarted
        # distinct with no fabricated terminal values and keeping controls/unlock blocked.
        def _build_staged_history_variant(
            *,
            traj_1a_succeeded: bool,
            variant_tag: str,
        ) -> dict[str, Any]:
            evts = copy.deepcopy(base_events)
            comp_1a = (
                "COMPLETED_COMMENSURABLE"
                if traj_1a_succeeded
                else "FAIL_PROCESS_CRASH_OR_NONZERO_EXIT"
            )
            term_1a = hashlib.sha256(
                f"term_1a_{variant_tag}".encode("utf-8")
            ).hexdigest()
            model_1a = (
                hashlib.sha256(
                    f"model_1a_{variant_tag}".encode("utf-8")
                ).hexdigest()
                if traj_1a_succeeded
                else None
            )
            fin_1a = {
                "sequence_index": 4,
                "event_id": "evt_s04_finish_1a",
                "event_nonce": "nonce_s_0004",
                "event_type": "comparative_trajectory_finish",
                "target_id": self.target_id,
                "trajectory_id": "traj_1a_clean",
                "arm_id": "1a",
                "track_id": "clean_null",
                "session_id": None,
                "start_event_id": "evt_s03_start_1a",
                "completion_status": comp_1a,
                "terminal_evidence_sha256": term_1a,
                "selected_model_sha256": model_1a,
            }
            evts.append(fin_1a)

            lock_1a = sign_rsleep_custody_event(
                {
                    "sequence_index": 5,
                    "event_id": "evt_s05_lock_1a",
                    "event_nonce": "nonce_s_0005",
                    "event_type": "comparative_trajectory_lock",
                    "target_id": self.target_id,
                    "trajectory_id": "traj_1a_clean",
                    "arm_id": "1a",
                    "track_id": "clean_null",
                    "session_id": None,
                    "custodian_id": self.custodian_id,
                    "lock_mode": "executed_trajectory",
                    "start_event_id": "evt_s03_start_1a",
                    "start_event_sha256": canonical_json_sha256(evts[2]),
                    "finish_event_id": "evt_s04_finish_1a",
                    "failure_receipt_event_id": None,
                    "failure_receipt_sha256": None,
                    "completion_status": comp_1a,
                    "input_derivative_mtz_sha256": pending_seal[
                        "common_analysis_derivative_mtz_sha256"
                    ],
                    "starting_model_sha256": pending_seal[
                        "starting_model_sha256"
                    ],
                    "allowed_restraints_digest_sha256": pending_seal[
                        "allowed_restraints_digest_sha256"
                    ],
                    "custodian_seal_sha256": pending_seal[
                        "custodian_seal_sha256"
                    ],
                    "schedule_sha256": pending_schedule["schedule_sha256"],
                    "terminal_evidence_sha256": term_1a,
                    "selected_model_sha256": model_1a,
                },
                synthetic_hmac_key=self.hmac_key,
            )
            evts.append(lock_1a)

            fail_3a_sha = hashlib.sha256(
                f"fail_3a_{variant_tag}".encode("utf-8")
            ).hexdigest()
            term_3a_sha = hashlib.sha256(
                f"term_3a_{variant_tag}".encode("utf-8")
            ).hexdigest()
            unavail_3a = sign_rsleep_custody_event(
                {
                    "sequence_index": 6,
                    "event_id": "evt_s06_unavail_3a",
                    "event_nonce": "nonce_s_0006",
                    "event_type": "comparative_trajectory_pre_execution_unavailable",
                    "target_id": self.target_id,
                    "trajectory_id": "traj_3a_deriv",
                    "arm_id": "3a_derivative",
                    "track_id": "clean_null",
                    "session_id": None,
                    "custodian_id": self.custodian_id,
                    "custodian_seal_sha256": pending_seal[
                        "custodian_seal_sha256"
                    ],
                    "schedule_sha256": pending_schedule["schedule_sha256"],
                    "unavailable_marker": "unavailable_not_executed",
                    "completion_status": "FAIL_UNPARSABLE_OR_MISSING_ARTIFACT",
                    "failure_receipt_sha256": fail_3a_sha,
                    "terminal_evidence_sha256": term_3a_sha,
                },
                synthetic_hmac_key=self.hmac_key,
            )
            evts.append(unavail_3a)

            lock_3a = sign_rsleep_custody_event(
                {
                    "sequence_index": 7,
                    "event_id": "evt_s07_lock_3a",
                    "event_nonce": "nonce_s_0007",
                    "event_type": "comparative_trajectory_lock",
                    "target_id": self.target_id,
                    "trajectory_id": "traj_3a_deriv",
                    "arm_id": "3a_derivative",
                    "track_id": "clean_null",
                    "session_id": None,
                    "custodian_id": self.custodian_id,
                    "lock_mode": "pre_execution_unavailable",
                    "start_event_id": None,
                    "start_event_sha256": None,
                    "finish_event_id": None,
                    "failure_receipt_event_id": "evt_s06_unavail_3a",
                    "failure_receipt_sha256": fail_3a_sha,
                    "completion_status": "FAIL_UNPARSABLE_OR_MISSING_ARTIFACT",
                    "input_derivative_mtz_sha256": pending_seal[
                        "common_analysis_derivative_mtz_sha256"
                    ],
                    "starting_model_sha256": pending_seal[
                        "starting_model_sha256"
                    ],
                    "allowed_restraints_digest_sha256": pending_seal[
                        "allowed_restraints_digest_sha256"
                    ],
                    "custodian_seal_sha256": pending_seal[
                        "custodian_seal_sha256"
                    ],
                    "schedule_sha256": pending_schedule["schedule_sha256"],
                    "terminal_evidence_sha256": term_3a_sha,
                    "selected_model_sha256": None,
                },
                synthetic_hmac_key=self.hmac_key,
            )
            evts.append(lock_3a)

            # Partial computational progress: traj_3b_only finished (not yet locked),
            # traj_1b_clean started (in progress), traj_3b_readyset unstarted, traj_2_human_s1 pending human
            start_3b = {
                "sequence_index": 8,
                "event_id": "evt_s08_start_3b",
                "event_nonce": "nonce_s_0008",
                "event_type": "comparative_trajectory_start",
                "target_id": self.target_id,
                "trajectory_id": "traj_3b_only",
                "arm_id": "3b-refine-only",
                "track_id": "clean_null",
                "session_id": None,
                "authorization_scope": "comparative_derivative_only",
                "custodian_seal_sha256": pending_seal["custodian_seal_sha256"],
                "schedule_sha256": pending_schedule["schedule_sha256"],
                "input_derivative_mtz_sha256": pending_seal[
                    "common_analysis_derivative_mtz_sha256"
                ],
                "starting_model_sha256": pending_seal["starting_model_sha256"],
                "allowed_restraints_digest_sha256": pending_seal[
                    "allowed_restraints_digest_sha256"
                ],
                "comparative_packet_audit_sha256": staged_packet_audits["traj_3b_only"]["comparative_packet_audit_sha256"],
            }
            evts.append(start_3b)

            comp_3b = (
                "COMPLETED_COMMENSURABLE"
                if traj_1a_succeeded
                else "FAIL_PROCESS_CRASH_OR_NONZERO_EXIT"
            )
            term_3b = hashlib.sha256(
                f"term_3b_{variant_tag}".encode("utf-8")
            ).hexdigest()
            model_3b = (
                hashlib.sha256(
                    f"model_3b_{variant_tag}".encode("utf-8")
                ).hexdigest()
                if traj_1a_succeeded
                else None
            )
            fin_3b = {
                "sequence_index": 9,
                "event_id": "evt_s09_finish_3b",
                "event_nonce": "nonce_s_0009",
                "event_type": "comparative_trajectory_finish",
                "target_id": self.target_id,
                "trajectory_id": "traj_3b_only",
                "arm_id": "3b-refine-only",
                "track_id": "clean_null",
                "session_id": None,
                "start_event_id": "evt_s08_start_3b",
                "completion_status": comp_3b,
                "terminal_evidence_sha256": term_3b,
                "selected_model_sha256": model_3b,
            }
            evts.append(fin_3b)

            start_1b = {
                "sequence_index": 10,
                "event_id": "evt_s10_start_1b",
                "event_nonce": "nonce_s_0010",
                "event_type": "comparative_trajectory_start",
                "target_id": self.target_id,
                "trajectory_id": "traj_1b_clean",
                "arm_id": "1b",
                "track_id": "clean_null",
                "session_id": None,
                "authorization_scope": "comparative_derivative_only",
                "custodian_seal_sha256": pending_seal["custodian_seal_sha256"],
                "schedule_sha256": pending_schedule["schedule_sha256"],
                "input_derivative_mtz_sha256": pending_seal[
                    "common_analysis_derivative_mtz_sha256"
                ],
                "starting_model_sha256": pending_seal["starting_model_sha256"],
                "allowed_restraints_digest_sha256": pending_seal[
                    "allowed_restraints_digest_sha256"
                ],
                "comparative_packet_audit_sha256": staged_packet_audits["traj_1b_clean"]["comparative_packet_audit_sha256"],
            }
            evts.append(start_1b)

            return {
                "schema": RSLEEP_CUSTODY_ORDERING_MANIFEST_SCHEMA,
                "convention_version": RSLEEP_CONVENTION_VERSION,
                "manifest_id": "custody_manifest_staged_01",
                "target_id": self.target_id,
                "custodian_id": self.custodian_id,
                "declared_stage_mode": "staged_computational_execution_human_pending",
                "schedule_sha256": pending_schedule["schedule_sha256"],
                "custodian_seal_sha256": pending_seal["custodian_seal_sha256"],
                "events": evts,
            }

        staged_succ_manifest = _build_staged_history_variant(
            traj_1a_succeeded=True,
            variant_tag="succ_v1",
        )
        staged_fail_manifest = _build_staged_history_variant(
            traj_1a_succeeded=False,
            variant_tag="fail_v1",
        )
        self.assertEqual(
            staged_succ_manifest["manifest_id"],
            staged_fail_manifest["manifest_id"],
        )
        self.assertEqual(
            len(staged_succ_manifest["events"]),
            len(staged_fail_manifest["events"]),
        )

        rec_succ = verify_rsleep_custody_ordering_contract(
            staged_succ_manifest,
            comparative_packet_evidence_by_trajectory_id=staged_packet_evidence,
            expected_schedule=pending_schedule,
            expected_custodian_seal=pending_seal,
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        rec_fail = verify_rsleep_custody_ordering_contract(
            staged_fail_manifest,
            comparative_packet_evidence_by_trajectory_id=staged_packet_evidence,
            expected_schedule=pending_schedule,
            expected_custodian_seal=pending_seal,
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )

        # Distinct source manifest digests, observed lock digests, and receipt identities
        self.assertEqual(
            rec_succ["custody_manifest_sha256"],
            canonical_json_sha256(staged_succ_manifest),
        )
        self.assertEqual(
            rec_fail["custody_manifest_sha256"],
            canonical_json_sha256(staged_fail_manifest),
        )
        self.assertNotEqual(
            rec_succ["custody_manifest_sha256"],
            rec_fail["custody_manifest_sha256"],
        )
        self.assertNotEqual(
            rec_succ["custody_ordering_receipt_sha256"],
            rec_fail["custody_ordering_receipt_sha256"],
        )
        self.assertIsNotNone(
            rec_succ["observed_comparative_locks_digest_sha256"]
        )
        self.assertIsNotNone(
            rec_fail["observed_comparative_locks_digest_sha256"]
        )
        self.assertNotEqual(
            rec_succ["observed_comparative_locks_digest_sha256"],
            rec_fail["observed_comparative_locks_digest_sha256"],
        )
        self.assertNotEqual(
            rec_succ["observed_locked_trajectory_digests"],
            rec_fail["observed_locked_trajectory_digests"],
        )

        # Faithful per-trajectory terminal dispositions and bound evidence/lock identities
        self.assertEqual(
            rec_succ["trajectory_terminal_dispositions"],
            {
                "traj_1a_clean": "executed_succeeded",
                "traj_1b_clean": "in_progress_started",
                "traj_2_human_s1": "pending_human_session",
                "traj_3a_deriv": "pre_execution_unavailable",
                "traj_3b_only": "executed_succeeded",
                "traj_3b_readyset": "unstarted",
            },
        )
        self.assertEqual(
            rec_fail["trajectory_terminal_dispositions"],
            {
                "traj_1a_clean": "executed_failed",
                "traj_1b_clean": "in_progress_started",
                "traj_2_human_s1": "pending_human_session",
                "traj_3a_deriv": "pre_execution_unavailable",
                "traj_3b_only": "executed_failed",
                "traj_3b_readyset": "unstarted",
            },
        )
        self.assertEqual(
            rec_succ["trajectory_lineage_by_id"]["traj_1a_clean"][
                "completion_status"
            ],
            "COMPLETED_COMMENSURABLE",
        )
        self.assertIsNotNone(
            rec_succ["trajectory_lineage_by_id"]["traj_1a_clean"][
                "selected_model_sha256"
            ]
        )
        self.assertEqual(
            rec_fail["trajectory_lineage_by_id"]["traj_1a_clean"][
                "completion_status"
            ],
            "FAIL_PROCESS_CRASH_OR_NONZERO_EXIT",
        )
        self.assertIsNone(
            rec_fail["trajectory_lineage_by_id"]["traj_1a_clean"][
                "selected_model_sha256"
            ]
        )
        self.assertNotEqual(
            rec_succ["trajectory_lineage_by_id"]["traj_1a_clean"][
                "terminal_evidence_sha256"
            ],
            rec_fail["trajectory_lineage_by_id"]["traj_1a_clean"][
                "terminal_evidence_sha256"
            ],
        )
        self.assertNotEqual(
            rec_succ["trajectory_lineage_by_id"]["traj_1a_clean"][
                "lock_signature_hmac_sha256"
            ],
            rec_fail["trajectory_lineage_by_id"]["traj_1a_clean"][
                "lock_signature_hmac_sha256"
            ],
        )

        # Unavailable terminal evidence and partial computational progress preserved
        for staged_rec in (rec_succ, rec_fail):
            lin_3a = staged_rec["trajectory_lineage_by_id"]["traj_3a_deriv"]
            self.assertTrue(lin_3a["terminal_reached"])
            self.assertTrue(lin_3a["locked"])
            self.assertEqual(
                lin_3a["unavailable_marker"], "unavailable_not_executed"
            )
            self.assertEqual(lin_3a["lock_mode"], "pre_execution_unavailable")
            self.assertIsNotNone(lin_3a["failure_receipt_sha256"])
            self.assertIsNotNone(lin_3a["terminal_evidence_sha256"])
            self.assertIsNone(lin_3a["selected_model_sha256"])

            lin_3b = staged_rec["trajectory_lineage_by_id"]["traj_3b_only"]
            self.assertEqual(lin_3b["observed_state"], "finished_executed")
            self.assertTrue(lin_3b["terminal_reached"])
            self.assertFalse(lin_3b["locked"])
            self.assertIsNotNone(lin_3b["terminal_evidence_sha256"])
            self.assertIsNone(lin_3b["lock_event_sha256"])

            # In-progress, unstarted, and pending-human remain distinct with no fabricated terminal values
            lin_1b = staged_rec["trajectory_lineage_by_id"]["traj_1b_clean"]
            self.assertEqual(lin_1b["observed_state"], "started")
            self.assertEqual(
                lin_1b["terminal_disposition"], "in_progress_started"
            )
            self.assertFalse(lin_1b["terminal_reached"])
            self.assertFalse(lin_1b["locked"])
            self.assertIsNotNone(lin_1b["start_event_id"])
            self.assertIsNone(lin_1b["completion_status"])
            self.assertIsNone(lin_1b["terminal_evidence_sha256"])
            self.assertIsNone(lin_1b["selected_model_sha256"])
            self.assertIsNone(lin_1b["lock_event_sha256"])

            lin_unstarted = staged_rec["trajectory_lineage_by_id"][
                "traj_3b_readyset"
            ]
            self.assertEqual(lin_unstarted["observed_state"], "unstarted")
            self.assertEqual(lin_unstarted["terminal_disposition"], "unstarted")
            self.assertFalse(lin_unstarted["terminal_reached"])
            self.assertFalse(lin_unstarted["locked"])
            self.assertIsNone(lin_unstarted["start_event_id"])
            self.assertIsNone(lin_unstarted["completion_status"])
            self.assertIsNone(lin_unstarted["terminal_evidence_sha256"])
            self.assertIsNone(lin_unstarted["selected_model_sha256"])
            self.assertIsNone(lin_unstarted["lock_event_sha256"])

            lin_pending = staged_rec["trajectory_lineage_by_id"][
                "traj_2_human_s1"
            ]
            self.assertEqual(
                lin_pending["observed_state"], "pending_human_session"
            )
            self.assertEqual(
                lin_pending["terminal_disposition"], "pending_human_session"
            )
            self.assertFalse(lin_pending["terminal_reached"])
            self.assertFalse(lin_pending["locked"])
            self.assertIsNone(lin_pending["start_event_id"])
            self.assertIsNone(lin_pending["completion_status"])
            self.assertIsNone(lin_pending["terminal_evidence_sha256"])
            self.assertIsNone(lin_pending["selected_model_sha256"])
            self.assertIsNone(lin_pending["lock_event_sha256"])

            # Incomplete work never satisfies all-comparative barrier; controls and unlock remain blocked
            self.assertFalse(staged_rec["all_comparative_trajectories_locked"])
            self.assertIsNone(
                staged_rec["all_comparative_locks_digest_sha256"]
            )
            self.assertTrue(staged_rec["controls_blocked_by_pending_human"])
            self.assertTrue(
                staged_rec["evaluator_unlock_blocked_by_pending_human"]
            )
            self.assertFalse(
                staged_rec["synthetic_evaluator_unlock_event_verified"]
            )
            for false_flag in (
                "held_out_enrolled",
                "frozen_result_free",
                "execution_authorized",
                "outcomes_included",
                "full_study_allocation_reconciled",
                "public_seed_and_parent_hash_confidentiality_claim",
                "custodian_enclave_locked",
                "custodian_access_controls_assessed",
                "terminal_artifact_bytes_rehashed",
                "runtime_execution_proven_from_signed_declarations",
            ):
                self.assertIs(staged_rec[false_flag], False)

        # #1432: Submitting a VALIDLY SIGNED failure/unavailable receipt and lock for
        # the same-identity pending human trajectory ("traj_2_human_s1") must fail closed!
        signed_pending_fail_evt = sign_rsleep_custody_event(
            {
                "sequence_index": 4,
                "event_id": "evt_s04_forged_pending_fail",
                "event_nonce": "nonce_s_0004",
                "event_type": "comparative_trajectory_pre_execution_unavailable",
                "target_id": self.target_id,
                "trajectory_id": "traj_2_human_s1",
                "arm_id": "2",
                "track_id": "clean_null",
                "session_id": "human_session_01",
                "custodian_id": self.custodian_id,
                "custodian_seal_sha256": pending_seal["custodian_seal_sha256"],
                "schedule_sha256": pending_schedule["schedule_sha256"],
                "unavailable_marker": "unavailable_not_executed",
                "completion_status": "FAIL_UNPARSABLE_OR_MISSING_ARTIFACT",
                "failure_receipt_sha256": hashlib.sha256(
                    b"forged_pending_fail"
                ).hexdigest(),
                "terminal_evidence_sha256": hashlib.sha256(
                    b"forged_pending_term"
                ).hexdigest(),
            },
            synthetic_hmac_key=self.hmac_key,
        )
        forged_pending_manifest = copy.deepcopy(staged_manifest)
        forged_pending_manifest["events"].append(signed_pending_fail_evt)
        with self.assertRaisesRegex(
            ValueError,
            r"pending_human_session.*#1432.*cannot convert a pending human session",
        ):
            verify_rsleep_custody_ordering_contract(
                forged_pending_manifest,
                comparative_packet_evidence_by_trajectory_id={
                    "traj_1a_clean": staged_packet_evidence["traj_1a_clean"]
                },
                expected_schedule=pending_schedule,
                expected_custodian_seal=pending_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # Also verify that if a caller re-Builds a complete manifest where traj_2_human_s1
        # was relabeled as scheduled_active + failed, passing the independent pending_schedule
        # to the verifier rejects it on schedule_sha256 and pending_human_session binding.
        fx_complete = self._build_complete_valid_fixture()
        with self.assertRaisesRegex(
            ValueError,
            r"schedule_sha256 does not match",
        ):
            verify_rsleep_custody_ordering_contract(
                fx_complete["custody_manifest"],
                comparative_packet_evidence_by_trajectory_id=fx_complete["packet_evidence"],
                expected_schedule=pending_schedule,
                expected_custodian_seal=pending_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

    def test_schedule_and_ordering_reject_missing_failed_trajectory_omitted_arms_duplicate_locks_stale_hash_and_wrong_target_or_arm(
        self,
    ) -> None:
        """Verify rejection of omitted arms, missing scheduled failed trajectories, duplicate locks, stale hashes, and wrong target/arm."""
        # 1. Omitted arm from schedule (e.g., filtering out failed 1b or omitting Arm 2)
        for omitted_arm in RSLEEP_COMPARATIVE_ARM_IDS:
            with self.subTest(omitted_arm=omitted_arm):
                filtered_entries = [
                    e
                    for e in self._build_schedule_entries()
                    if e["arm_id"] != omitted_arm
                ]
                with self.assertRaisesRegex(
                    ValueError,
                    r"missing required comparative arm",
                ):
                    freeze_rsleep_comparative_schedule(
                        schedule_id="sched_omitted",
                        target_id=self.target_id,
                        entries=filtered_entries,
                    )

        # 2. Duplicate/case-aliased trajectory_id and boolean-as-identity in schedule
        dup_entries = self._build_schedule_entries()
        dup_entries.append(
            {
                "trajectory_id": "TRAJ_1A_CLEAN",
                "target_id": self.target_id,
                "arm_id": "1a",
                "track_id": "perturbation_recovery",
                "session_id": None,
                "scheduled_disposition": "scheduled_active",
            }
        )
        with self.assertRaisesRegex(
            ValueError, r"Duplicate or case-aliased trajectory_id"
        ):
            freeze_rsleep_comparative_schedule(
                schedule_id="sched_dup",
                target_id=self.target_id,
                entries=dup_entries,
            )

        bool_id_entries = self._build_schedule_entries()
        bool_id_entries[0]["trajectory_id"] = True  # type: ignore[assignment]
        with self.assertRaisesRegex(ValueError, r"must be a non-empty string"):
            freeze_rsleep_comparative_schedule(
                schedule_id="sched_bool",
                target_id=self.target_id,
                entries=bool_id_entries,
            )

        str_bool_entries = self._build_schedule_entries()
        str_bool_entries[0]["trajectory_id"] = "true"
        with self.assertRaisesRegex(ValueError, r"boolean/null literal"):
            freeze_rsleep_comparative_schedule(
                schedule_id="sched_str_bool",
                target_id=self.target_id,
                entries=str_bool_entries,
            )

        # 3. Missing scheduled failed/unavailable trajectory from ordering events
        fx = self._build_complete_valid_fixture()
        missing_failed_manifest = copy.deepcopy(fx["custody_manifest"])
        kept_events = [
            e
            for e in missing_failed_manifest["events"]
            if e.get("trajectory_id") != "traj_3a_deriv"
        ]
        resequenced_start_sha_by_traj: dict[str, str] = {}
        for idx, evt in enumerate(kept_events, start=1):
            evt["sequence_index"] = idx
            if evt.get("event_type") == "comparative_trajectory_start":
                resequenced_start_sha_by_traj[str(evt["trajectory_id"])] = (
                    canonical_json_sha256(evt)
                )
            elif (
                evt.get("event_type") == "comparative_trajectory_lock"
                and evt.get("lock_mode") == "executed_trajectory"
            ):
                evt["start_event_sha256"] = resequenced_start_sha_by_traj[
                    str(evt["trajectory_id"])
                ]
                kept_events[idx - 1] = sign_rsleep_custody_event(
                    evt,
                    synthetic_hmac_key=self.hmac_key,
                )
        missing_failed_manifest["events"] = kept_events
        with self.assertRaisesRegex(
            ValueError,
            r"requires ALL scheduled comparative trajectories.*traj_3a_deriv",
        ):
            verify_rsleep_custody_ordering_contract(
                missing_failed_manifest,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 4. Duplicate lock event for a trajectory
        dup_lock_manifest = copy.deepcopy(fx["custody_manifest"])
        lock_1a = next(
            copy.deepcopy(e)
            for e in dup_lock_manifest["events"]
            if e.get("event_type") == "comparative_trajectory_lock"
            and e.get("trajectory_id") == "traj_1a_clean"
        )
        lock_1a["event_id"] = "evt_dup_lock_1a"
        lock_1a["event_nonce"] = "nonce_dup_lock_1a"
        lock_1a = sign_rsleep_custody_event(
            lock_1a, synthetic_hmac_key=self.hmac_key
        )
        # Insert right after the first lock for traj_1a_clean
        insert_pos = (
            next(
                i
                for i, e in enumerate(dup_lock_manifest["events"])
                if e.get("event_type") == "comparative_trajectory_lock"
                and e.get("trajectory_id") == "traj_1a_clean"
            )
            + 1
        )
        dup_lock_manifest["events"].insert(insert_pos, lock_1a)
        for idx, evt in enumerate(dup_lock_manifest["events"], start=1):
            evt["sequence_index"] = idx
        with self.assertRaisesRegex(
            ValueError, r"duplicate lock for trajectory 'traj_1a_clean'"
        ):
            verify_rsleep_custody_ordering_contract(
                dup_lock_manifest,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 5. Stale derivative hash and wrong target/arm on comparative trajectory event
        stale_hash_manifest = copy.deepcopy(fx["custody_manifest"])
        start_1a = next(
            e
            for e in stale_hash_manifest["events"]
            if e.get("event_type") == "comparative_trajectory_start"
            and e.get("trajectory_id") == "traj_1a_clean"
        )
        start_1a["input_derivative_mtz_sha256"] = "0" * 64
        with self.assertRaisesRegex(
            ValueError,
            r"input/seal/schedule digests do not match verified Custodian seal",
        ):
            verify_rsleep_custody_ordering_contract(
                stale_hash_manifest,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        wrong_arm_manifest = copy.deepcopy(fx["custody_manifest"])
        start_1a_arm = next(
            e
            for e in wrong_arm_manifest["events"]
            if e.get("event_type") == "comparative_trajectory_start"
            and e.get("trajectory_id") == "traj_1a_clean"
        )
        start_1a_arm["arm_id"] = "1b"
        with self.assertRaisesRegex(
            ValueError, r"trajectory membership.*does not match scheduled entry"
        ):
            verify_rsleep_custody_ordering_contract(
                wrong_arm_manifest,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        wrong_target_manifest = copy.deepcopy(fx["custody_manifest"])
        wrong_target_manifest["events"][2]["target_id"] = "ANON_T99"
        with self.assertRaisesRegex(
            ValueError, r"target_id.*does not match schedule target_id"
        ):
            verify_rsleep_custody_ordering_contract(
                wrong_target_manifest,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

    def test_ordering_rejects_lock_before_execution_or_after_control_control_outside_enclave_missing_hygiene_control_modified_parent_and_premature_unlock(
        self,
    ) -> None:
        """Verify barrier and ordering state machine against out-of-order locks, enclave bypass, missing hygiene control, modified parent, and premature unlock."""
        fx = self._build_complete_valid_fixture()

        # 1. Lock before finish / execution
        lock_before_finish = copy.deepcopy(fx["custody_manifest"])
        # Swap finish and lock for traj_1a_clean (indices 3 and 4)
        lock_before_finish["events"][3], lock_before_finish["events"][4] = (
            lock_before_finish["events"][4],
            lock_before_finish["events"][3],
        )
        for idx, evt in enumerate(lock_before_finish["events"], start=1):
            evt["sequence_index"] = idx
        with self.assertRaisesRegex(
            ValueError,
            r"requires prior start and finish events.*got state 'started'",
        ):
            verify_rsleep_custody_ordering_contract(
                lock_before_finish,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 2. Invented execution start before pre-execution unavailable receipt
        invented_start_manifest = copy.deepcopy(fx["custody_manifest"])
        unavail_idx = next(
            i
            for i, e in enumerate(invented_start_manifest["events"])
            if e.get("event_type")
            == "comparative_trajectory_pre_execution_unavailable"
        )
        invented_evidence, invented_audit = self._make_packet_evidence(
            fx["schedule"], fx["seal"], "traj_3a_deriv"
        )
        invented_start = {
            "sequence_index": 0,
            "event_id": "evt_invented_start_3a",
            "event_nonce": "nonce_invented_start_3a",
            "event_type": "comparative_trajectory_start",
            "target_id": self.target_id,
            "trajectory_id": "traj_3a_deriv",
            "arm_id": "3a_derivative",
            "track_id": "clean_null",
            "session_id": None,
            "authorization_scope": "comparative_derivative_only",
            "custodian_seal_sha256": fx["seal"]["custodian_seal_sha256"],
            "schedule_sha256": fx["schedule"]["schedule_sha256"],
            "input_derivative_mtz_sha256": fx["seal"][
                "common_analysis_derivative_mtz_sha256"
            ],
            "starting_model_sha256": fx["seal"]["starting_model_sha256"],
            "allowed_restraints_digest_sha256": fx["seal"][
                "allowed_restraints_digest_sha256"
            ],
            "comparative_packet_audit_sha256": invented_audit["comparative_packet_audit_sha256"],
        }
        invented_start_manifest["events"].insert(unavail_idx, invented_start)
        for idx, evt in enumerate(invented_start_manifest["events"], start=1):
            evt["sequence_index"] = idx
        with self.assertRaisesRegex(
            ValueError,
            r"requires state 'unstarted' \(without an invented execution start\)",
        ):
            verify_rsleep_custody_ordering_contract(
                invented_start_manifest,
                comparative_packet_evidence_by_trajectory_id={
                    **fx["packet_evidence"], "traj_3a_deriv": invented_evidence
                },
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 3. Comparative lock placed after enclave control execution
        lock_after_ctrl = copy.deepcopy(fx["custody_manifest"])
        # Move ctrl_parent_3a (index -3) before the last comparative lock (index -4)
        lock_after_ctrl["events"][-4], lock_after_ctrl["events"][-3] = (
            lock_after_ctrl["events"][-3],
            lock_after_ctrl["events"][-4],
        )
        for idx, evt in enumerate(lock_after_ctrl["events"], start=1):
            evt["sequence_index"] = idx
        with self.assertRaisesRegex(
            ValueError,
            r"requires ALL scheduled comparative trajectories.*to be locked first",
        ):
            verify_rsleep_custody_ordering_contract(
                lock_after_ctrl,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 4. Control outside enclave
        outside_enclave = copy.deepcopy(fx["custody_manifest"])
        ctrl_evt = outside_enclave["events"][-3]
        ctrl_evt["execution_location"] = "comparative_sandbox"
        outside_enclave["events"][-3] = sign_rsleep_custody_event(
            ctrl_evt, synthetic_hmac_key=self.hmac_key
        )
        with self.assertRaisesRegex(
            ValueError, r"must execute strictly inside the Custodian enclave"
        ):
            verify_rsleep_custody_ordering_contract(
                outside_enclave,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 5. Missing mandatory hygiene_matched_pre_rsleep_control when parent_already_hygienic is False
        missing_hygiene = copy.deepcopy(fx["custody_manifest"])
        missing_hygiene["events"] = [
            e
            for e in missing_hygiene["events"]
            if e.get("control_type") != "hygiene_matched_pre_rsleep_control"
        ]
        for idx, evt in enumerate(missing_hygiene["events"], start=1):
            evt["sequence_index"] = idx
        with self.assertRaisesRegex(
            ValueError,
            r"requires prior mandatory 'hygiene_matched_pre_rsleep_control'",
        ):
            verify_rsleep_custody_ordering_contract(
                missing_hygiene,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 6. Modified parent reference on unmodified_parent_arm3a control
        modified_parent_ctrl = copy.deepcopy(fx["custody_manifest"])
        parent_ctrl_evt = modified_parent_ctrl["events"][-3]
        parent_ctrl_evt["input_mtz_sha256"] = fx["seal"][
            "common_analysis_derivative_mtz_sha256"
        ]
        modified_parent_ctrl["events"][-3] = sign_rsleep_custody_event(
            parent_ctrl_evt, synthetic_hmac_key=self.hmac_key
        )
        with self.assertRaisesRegex(
            ValueError,
            r"input_mtz_sha256.*for 'unmodified_parent_arm3a' does not match expected reference MTZ digest",
        ):
            verify_rsleep_custody_ordering_contract(
                modified_parent_ctrl,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 7. Premature evaluator_unlock (before controls or before all locks)
        premature_unlock = copy.deepcopy(fx["custody_manifest"])
        # Remove both enclave controls so evaluator_unlock comes right after comparative locks
        premature_unlock["events"] = [
            e
            for e in premature_unlock["events"]
            if e.get("event_type") != "enclave_control_execution"
        ]
        for idx, evt in enumerate(premature_unlock["events"], start=1):
            evt["sequence_index"] = idx
        with self.assertRaisesRegex(
            ValueError,
            r"requires prior 'unmodified_parent_arm3a' enclave control execution",
        ):
            verify_rsleep_custody_ordering_contract(
                premature_unlock,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

    def test_custodian_seal_and_events_reject_replayed_nonce_invalid_signature_replacement_key_or_identity_caller_verified_and_mutable_payload(
        self,
    ) -> None:
        """Verify cryptographic tamper resistance, independent key/identity binding, nonce replay rejection, and caller-verdict rejection."""
        fx = self._build_complete_valid_fixture()

        # 1. Reusing public partition constant as HMAC key is rejected
        with self.assertRaisesRegex(
            ValueError, r"must not reuse the public partition domain constant"
        ):
            build_rsleep_custodian_seal(
                seal_id="seal_bad_key",
                target_id=self.target_id,
                custodian_id=self.custodian_id,
                seal_nonce="nonce_01",
                synthetic_hmac_key=RSLEEP_HMAC_DOMAIN_KEY,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                comparative_schedule=fx["schedule"],
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 2. Payload-selected replacement Custodian identity or wrong HMAC key is rejected
        alt_seal = build_rsleep_custodian_seal(
            seal_id="seal_alt_v1",
            target_id=self.target_id,
            custodian_id="attacker_custodian_id",
            seal_nonce="nonce_alt_01",
            synthetic_hmac_key=self.alt_hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"custodian_id.*does not match independent expected_custodian_id",
        ):
            verify_rsleep_custodian_seal(
                alt_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        with self.assertRaisesRegex(
            ValueError, r"HMAC-SHA256 signature verification failed"
        ):
            verify_rsleep_custodian_seal(
                fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.alt_hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 3. Caller-asserted verified: True or embedded replacement key in payload
        for bad_field, bad_val in (
            ("verified", True),
            ("synthetic_hmac_key", "leaked_key"),
            ("replacement_custodian_id", "other_id"),
        ):
            with self.subTest(bad_field=bad_field):
                forged_manifest = copy.deepcopy(fx["custody_manifest"])
                forged_manifest[bad_field] = bad_val
                with self.assertRaisesRegex(
                    ValueError,
                    r"forbidden caller verdict or embedded key field",
                ):
                    verify_rsleep_custody_ordering_contract(
                        forged_manifest,
                        comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                        expected_schedule=fx["schedule"],
                        expected_custodian_seal=fx["seal"],
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=self.hmac_key,
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=self.starting_model_bytes,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                    )

        # 4. Replayed nonce (reusing seal_nonce or an earlier event_nonce)
        replayed_nonce_manifest = copy.deepcopy(fx["custody_manifest"])
        replayed_nonce_manifest["events"][3]["event_nonce"] = fx["seal"][
            "seal_nonce"
        ]
        with self.assertRaisesRegex(
            ValueError, r"event_nonce.*is repeated/replayed"
        ):
            verify_rsleep_custody_ordering_contract(
                replayed_nonce_manifest,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 5. Mutable payload after signing (tampering with terminal_evidence_sha256 on lock event)
        mutated_lock_manifest = copy.deepcopy(fx["custody_manifest"])
        lock_evt = next(
            e
            for e in mutated_lock_manifest["events"]
            if e.get("event_type") == "comparative_trajectory_lock"
        )
        lock_evt["terminal_evidence_sha256"] = "f" * 64
        with self.assertRaisesRegex(
            ValueError,
            r"comparative_trajectory_lock.*HMAC-SHA256 signature verification failed",
        ):
            verify_rsleep_custody_ordering_contract(
                mutated_lock_manifest,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 6. Public/non-synthetic plan/manifest (synthetic_fixture=False) rejected by both builder and verifier (#1468)
        from phenix_stage3_rsleep import (
            RSLEEP_CUSTODIAN_SEAL_HMAC_DOMAIN,
            _build_custodian_seal_signed_fields,
            _compute_domain_separated_hmac_hex,
        )

        non_synthetic_bundle = transform_rsleep_mtz_derivative(
            self.parent_bytes,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=False,
        )
        non_synth_plan = non_synthetic_bundle["plan_receipt"]
        non_synth_manifest = non_synthetic_bundle["transformation_manifest"]
        with self.assertRaisesRegex(
            ValueError,
            r"transformation_manifest\.synthetic_fixture must be True",
        ):
            build_rsleep_custodian_seal(
                seal_id="seal_non_synth_v1",
                target_id=self.target_id,
                custodian_id=self.custodian_id,
                seal_nonce="nonce_non_synth_01",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=non_synthetic_bundle[
                    "common_analysis_derivative_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=non_synthetic_bundle[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                starting_model_bytes=self.starting_model_bytes,
                comparative_schedule=fx["schedule"],
                allowed_restraints=self.restraint_specs,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=non_synth_plan,
                transformation_manifest=non_synth_manifest,
            )

        non_synth_signed_fields = _build_custodian_seal_signed_fields(
            seal_id=fx["seal"]["seal_id"],
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_method=RSLEEP_CUSTODIAN_SEAL_METHOD,
            seal_nonce=fx["seal"]["seal_nonce"],
            schedule_sha256=fx["schedule"]["schedule_sha256"],
            verified_manifest=non_synth_manifest,
            starting_model_sha256=fx["seal"]["starting_model_sha256"],
            starting_model_byte_length=fx["seal"]["starting_model_byte_length"],
            allowed_restraints=fx["seal"]["allowed_restraints"],
            allowed_restraints_digest_sha256=fx["seal"][
                "allowed_restraints_digest_sha256"
            ],
        )
        laundered_non_synth_seal = copy.deepcopy(fx["seal"])
        laundered_non_synth_seal.update(non_synth_signed_fields)
        laundered_non_synth_seal["synthetic_fixture"] = True
        laundered_non_synth_seal["signature_hmac_sha256"] = (
            _compute_domain_separated_hmac_hex(
                domain=RSLEEP_CUSTODIAN_SEAL_HMAC_DOMAIN,
                payload=non_synth_signed_fields,
                synthetic_hmac_key=self.hmac_key,
            )
        )
        del laundered_non_synth_seal["custodian_seal_sha256"]
        laundered_non_synth_seal["custodian_seal_sha256"] = (
            canonical_json_sha256(laundered_non_synth_seal)
        )
        with self.assertRaisesRegex(
            ValueError,
            r"transformation_manifest\.synthetic_fixture must be True",
        ):
            verify_rsleep_custodian_seal(
                laundered_non_synth_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=non_synthetic_bundle[
                    "common_analysis_derivative_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=non_synthetic_bundle[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=non_synth_plan,
                transformation_manifest=non_synth_manifest,
            )
        with self.assertRaisesRegex(
            ValueError,
            r"transformation_manifest\.synthetic_fixture must be True",
        ):
            verify_rsleep_custodian_seal(
                laundered_non_synth_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=non_synthetic_bundle[
                    "common_analysis_derivative_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=non_synthetic_bundle[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=non_synth_plan,
            )

        # 7. starting_model_bytes matching any MTZ artifact rejected by both builder and verifier (#1468)
        for mtz_role, mtz_bytes in (
            ("parent_mtz", self.parent_bytes),
            ("common_analysis_derivative_mtz", self.deriv_bytes),
            ("hygiene_matched_pre_rsleep_control_mtz", self.ctrl_bytes),
        ):
            with self.subTest(mtz_role=mtz_role):
                assert mtz_bytes is not None
                with self.assertRaisesRegex(
                    ValueError,
                    r"starting_model_bytes cannot equal any MTZ artifact",
                ):
                    build_rsleep_custodian_seal(
                        seal_id=f"seal_model_eq_{mtz_role}",
                        target_id=self.target_id,
                        custodian_id=self.custodian_id,
                        seal_nonce=f"nonce_model_eq_{mtz_role}",
                        synthetic_hmac_key=self.hmac_key,
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=mtz_bytes,
                        comparative_schedule=fx["schedule"],
                        allowed_restraints=self.restraint_specs,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                    )

                aliased_signed_fields = _build_custodian_seal_signed_fields(
                    seal_id=fx["seal"]["seal_id"],
                    target_id=self.target_id,
                    custodian_id=self.custodian_id,
                    seal_method=RSLEEP_CUSTODIAN_SEAL_METHOD,
                    seal_nonce=fx["seal"]["seal_nonce"],
                    schedule_sha256=fx["schedule"]["schedule_sha256"],
                    verified_manifest=self.transformation_manifest,
                    starting_model_sha256=hashlib.sha256(mtz_bytes).hexdigest(),
                    starting_model_byte_length=len(mtz_bytes),
                    allowed_restraints=fx["seal"]["allowed_restraints"],
                    allowed_restraints_digest_sha256=fx["seal"][
                        "allowed_restraints_digest_sha256"
                    ],
                )
                aliased_model_seal = copy.deepcopy(fx["seal"])
                aliased_model_seal.update(aliased_signed_fields)
                aliased_model_seal["signature_hmac_sha256"] = (
                    _compute_domain_separated_hmac_hex(
                        domain=RSLEEP_CUSTODIAN_SEAL_HMAC_DOMAIN,
                        payload=aliased_signed_fields,
                        synthetic_hmac_key=self.hmac_key,
                    )
                )
                del aliased_model_seal["custodian_seal_sha256"]
                aliased_model_seal["custodian_seal_sha256"] = (
                    canonical_json_sha256(aliased_model_seal)
                )
                with self.assertRaisesRegex(
                    ValueError,
                    r"starting_model_bytes cannot equal any MTZ artifact",
                ):
                    verify_rsleep_custodian_seal(
                        aliased_model_seal,
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=self.hmac_key,
                        expected_schedule=fx["schedule"],
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=mtz_bytes,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                    )

    def test_comparative_packet_allowlist_and_three_separate_redaction_obligations(
        self,
    ) -> None:
        """Verify comparative packet allowlist, byte inspection, and the three separate redaction obligations (#1433)."""
        fx = self._build_complete_valid_fixture()
        deriv_sha = hashlib.sha256(self.deriv_bytes).hexdigest()
        model_sha = hashlib.sha256(self.starting_model_bytes).hexdigest()
        lig_bytes = self.restraint_bytes_by_id["LIG1"]
        lig_sha = hashlib.sha256(lig_bytes).hexdigest()

        valid_packet = {
            "schema": RSLEEP_COMPARATIVE_PACKET_SCHEMA,
            "packet_id": "pkt_anon_t01_1a",
            "target_id": self.target_id,
            "trajectory_id": "traj_1a_clean",
            "arm_id": "1a",
            "track_id": "clean_null",
            "session_id": None,
            "artifacts": [
                {
                    "role": "common_analysis_derivative",
                    "relpath": "inputs/common_analysis_derivative.mtz",
                    "sha256": deriv_sha,
                    "byte_length": len(self.deriv_bytes),
                },
                {
                    "role": "starting_model",
                    "relpath": "inputs/starting_model.pdb",
                    "sha256": model_sha,
                    "byte_length": len(self.starting_model_bytes),
                },
                {
                    "role": "allowed_restraint",
                    "restraint_id": "LIG1",
                    "relpath": "restraints/LIG1.cif",
                    "sha256": lig_sha,
                    "byte_length": len(lig_bytes),
                },
            ],
            "packet_metadata": {
                "tier_id": "T2",
                "anonymized_bundle_version": "v1",
            },
        }
        valid_bytes_map = {
            "inputs/common_analysis_derivative.mtz": self.deriv_bytes,
            "inputs/starting_model.pdb": self.starting_model_bytes,
            "restraints/LIG1.cif": lig_bytes,
        }

        pkt_audit = audit_rsleep_comparative_packet(
            canonical_json_bytes(valid_packet),
            artifact_bytes_by_relpath=valid_bytes_map,
            custodian_seal=fx["seal"],
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            expected_schedule=fx["schedule"],
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
            forbidden_pdb_accessions=("1SAR", "2VXN"),
        )
        self.assertEqual(
            pkt_audit["schema"], RSLEEP_COMPARATIVE_PACKET_AUDIT_SCHEMA
        )
        self.assertTrue(
            pkt_audit["redaction_obligations"][
                "standard_r_free_score_redaction"
            ]["passed"]
        )
        self.assertTrue(
            pkt_audit["redaction_obligations"][
                "r_sleep_score_and_holdout_redaction"
            ]["passed"]
        )
        self.assertTrue(
            pkt_audit["redaction_obligations"][
                "identifying_pdb_and_header_masking"
            ]["passed"]
        )
        self.assertEqual(
            pkt_audit["unsupported_raw_byte_masking_status"],
            "unassessed_not_proven_from_hashes",
        )
        self.assertEqual(
            pkt_audit["stage2_selector_projection_scope"],
            "bounded_structured_selection_view_only_not_whole_packet_or_raw_log_sanitization_proof",
        )

        pkt_audit_mapping = audit_rsleep_comparative_packet(
            valid_packet,
            artifact_bytes_by_relpath=valid_bytes_map,
            custodian_seal=fx["seal"],
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            expected_schedule=fx["schedule"],
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
            forbidden_pdb_accessions=("1SAR", "2VXN"),
        )
        self.assertEqual(pkt_audit_mapping, pkt_audit)

        # Reject parent MTZ or control MTZ bytes smuggled into the packet (#1477)
        for bad_label, bad_mtz in (
            ("parent_mtz_bytes", self.parent_bytes),
            ("hygiene_matched_pre_rsleep_control_bytes", self.ctrl_bytes),
        ):
            with self.subTest(bad_mtz_source=bad_label):
                assert bad_mtz is not None
                bad_pkt = copy.deepcopy(valid_packet)
                bad_pkt["artifacts"][0]["sha256"] = hashlib.sha256(
                    bad_mtz
                ).hexdigest()
                bad_pkt["artifacts"][0]["byte_length"] = len(bad_mtz)
                bad_map = dict(valid_bytes_map)
                bad_map["inputs/common_analysis_derivative.mtz"] = bad_mtz
                with self.assertRaisesRegex(
                    ValueError,
                    r"r_sleep_score_and_holdout_redaction violation at packet\.artifacts\[0\]: artifact entry exposes sealed seed/holdout/parent/control digest or Custodian HMAC secret",
                ):
                    audit_rsleep_comparative_packet(
                        bad_pkt,
                        artifact_bytes_by_relpath=bad_map,
                        custodian_seal=fx["seal"],
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=self.hmac_key,
                        expected_schedule=fx["schedule"],
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=self.starting_model_bytes,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                    )

        # Obligation 1 (#1433): Standard R_free score redaction (exposing NO sleep membership and NO PDB ID)
        rfree_meta_pkt = copy.deepcopy(valid_packet)
        rfree_meta_pkt["packet_metadata"]["starting_r_free_score"] = 0.2145
        with self.assertRaisesRegex(
            ValueError, r"standard_r_free_score_redaction violation"
        ):
            audit_rsleep_comparative_packet(
                rfree_meta_pkt,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        rfree_model_bytes = (
            b"REMARK   3   FREE R VALUE                     : 0.2140\n"
            + self.starting_model_bytes
        )
        rfree_seal = build_rsleep_custodian_seal(
            seal_id="seal_rfree_model",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_rfree_model",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=rfree_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        rfree_model_pkt = copy.deepcopy(valid_packet)
        rfree_model_pkt["artifacts"][1]["sha256"] = hashlib.sha256(
            rfree_model_bytes
        ).hexdigest()
        rfree_model_pkt["artifacts"][1]["byte_length"] = len(rfree_model_bytes)
        rfree_model_map = dict(valid_bytes_map)
        rfree_model_map["inputs/starting_model.pdb"] = rfree_model_bytes
        with self.assertRaisesRegex(
            ValueError,
            r"standard_r_free_score_redaction violation in starting_model",
        ):
            audit_rsleep_comparative_packet(
                rfree_model_pkt,
                artifact_bytes_by_relpath=rfree_model_map,
                custodian_seal=rfree_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=rfree_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # Standard R_free score in common_analysis_derivative MTZ TITLE header (#1433)
        rfree_title_parent_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            include_ancillary_columns=True,
            title_card="TITLE R-free = 0.202",
        )
        rfree_title_bundle = transform_rsleep_mtz_derivative(
            rfree_title_parent_bytes,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        rfree_title_deriv = rfree_title_bundle[
            "common_analysis_derivative_bytes"
        ]
        rfree_title_ctrl = rfree_title_bundle[
            "hygiene_matched_pre_rsleep_control_bytes"
        ]
        rfree_title_seal = build_rsleep_custodian_seal(
            seal_id="seal_rfree_title",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_rfree_title",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=rfree_title_parent_bytes,
            common_analysis_derivative_bytes=rfree_title_deriv,
            hygiene_matched_pre_rsleep_control_bytes=rfree_title_ctrl,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=rfree_title_bundle["plan_receipt"],
            transformation_manifest=rfree_title_bundle[
                "transformation_manifest"
            ],
        )
        rfree_title_pkt = copy.deepcopy(valid_packet)
        rfree_title_pkt["artifacts"][0]["sha256"] = hashlib.sha256(
            rfree_title_deriv
        ).hexdigest()
        rfree_title_pkt["artifacts"][0]["byte_length"] = len(rfree_title_deriv)
        rfree_title_map = dict(valid_bytes_map)
        rfree_title_map["inputs/common_analysis_derivative.mtz"] = (
            rfree_title_deriv
        )
        with self.assertRaisesRegex(
            ValueError,
            r"standard_r_free_score_redaction violation in common_analysis_derivative MTZ header",
        ):
            audit_rsleep_comparative_packet(
                rfree_title_pkt,
                artifact_bytes_by_relpath=rfree_title_map,
                custodian_seal=rfree_title_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=rfree_title_parent_bytes,
                common_analysis_derivative_bytes=rfree_title_deriv,
                hygiene_matched_pre_rsleep_control_bytes=rfree_title_ctrl,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=rfree_title_bundle["plan_receipt"],
                transformation_manifest=rfree_title_bundle[
                    "transformation_manifest"
                ],
            )

        # Admitted nonterminal flag column order H, K, L, R-free-flags, FOBS, SIGFOBS positive pass + TITLE negative (#1476)
        nonterminal_flag_cols = (
            ("H", "H", 0),
            ("K", "H", 0),
            ("L", "H", 0),
            ("R-free-flags", "I", 1),
            ("FOBS", "F", 1),
            ("SIGFOBS", "Q", 1),
        )
        nt_parent_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            columns_spec=nonterminal_flag_cols,
            title_card="TITLE owned_synthetic_packet",
        )
        nt_bundle = transform_rsleep_mtz_derivative(
            nt_parent_bytes,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        nt_deriv = nt_bundle["common_analysis_derivative_bytes"]
        nt_ctrl = nt_bundle["hygiene_matched_pre_rsleep_control_bytes"]
        nt_seal = build_rsleep_custodian_seal(
            seal_id="seal_nonterminal_flag_col",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_nonterminal_flag_col",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=nt_parent_bytes,
            common_analysis_derivative_bytes=nt_deriv,
            hygiene_matched_pre_rsleep_control_bytes=nt_ctrl,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=nt_bundle["plan_receipt"],
            transformation_manifest=nt_bundle["transformation_manifest"],
        )
        nt_pkt = copy.deepcopy(valid_packet)
        nt_pkt["artifacts"][0]["sha256"] = hashlib.sha256(nt_deriv).hexdigest()
        nt_pkt["artifacts"][0]["byte_length"] = len(nt_deriv)
        nt_map = dict(valid_bytes_map)
        nt_map["inputs/common_analysis_derivative.mtz"] = nt_deriv
        nt_audit = audit_rsleep_comparative_packet(
            nt_pkt,
            artifact_bytes_by_relpath=nt_map,
            custodian_seal=nt_seal,
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            expected_schedule=fx["schedule"],
            parent_mtz_bytes=nt_parent_bytes,
            common_analysis_derivative_bytes=nt_deriv,
            hygiene_matched_pre_rsleep_control_bytes=nt_ctrl,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=nt_bundle["plan_receipt"],
            transformation_manifest=nt_bundle["transformation_manifest"],
        )
        self.assertTrue(
            nt_audit["redaction_obligations"][
                "standard_r_free_score_redaction"
            ]["passed"]
        )
        nt_audit_json = audit_rsleep_comparative_packet(
            canonical_json_bytes(nt_pkt),
            artifact_bytes_by_relpath=nt_map,
            custodian_seal=nt_seal,
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            expected_schedule=fx["schedule"],
            parent_mtz_bytes=nt_parent_bytes,
            common_analysis_derivative_bytes=nt_deriv,
            hygiene_matched_pre_rsleep_control_bytes=nt_ctrl,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=nt_bundle["plan_receipt"],
            transformation_manifest=nt_bundle["transformation_manifest"],
        )
        self.assertEqual(nt_audit_json, nt_audit)

        nt_title_parent_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            columns_spec=nonterminal_flag_cols,
            title_card="TITLE R-free = 0.202",
        )
        nt_title_bundle = transform_rsleep_mtz_derivative(
            nt_title_parent_bytes,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        nt_title_deriv = nt_title_bundle["common_analysis_derivative_bytes"]
        nt_title_ctrl = nt_title_bundle[
            "hygiene_matched_pre_rsleep_control_bytes"
        ]
        nt_title_seal = build_rsleep_custodian_seal(
            seal_id="seal_nt_rfree_title",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_nt_rfree_title",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=nt_title_parent_bytes,
            common_analysis_derivative_bytes=nt_title_deriv,
            hygiene_matched_pre_rsleep_control_bytes=nt_title_ctrl,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=nt_title_bundle["plan_receipt"],
            transformation_manifest=nt_title_bundle["transformation_manifest"],
        )
        nt_title_pkt = copy.deepcopy(valid_packet)
        nt_title_pkt["artifacts"][0]["sha256"] = hashlib.sha256(
            nt_title_deriv
        ).hexdigest()
        nt_title_pkt["artifacts"][0]["byte_length"] = len(nt_title_deriv)
        nt_title_map = dict(valid_bytes_map)
        nt_title_map["inputs/common_analysis_derivative.mtz"] = nt_title_deriv
        with self.assertRaisesRegex(
            ValueError,
            r"standard_r_free_score_redaction violation in common_analysis_derivative MTZ header",
        ):
            audit_rsleep_comparative_packet(
                nt_title_pkt,
                artifact_bytes_by_relpath=nt_title_map,
                custodian_seal=nt_title_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=nt_title_parent_bytes,
                common_analysis_derivative_bytes=nt_title_deriv,
                hygiene_matched_pre_rsleep_control_bytes=nt_title_ctrl,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=nt_title_bundle["plan_receipt"],
                transformation_manifest=nt_title_bundle[
                    "transformation_manifest"
                ],
            )

        # Obligation 2 (#1433): Sealed R_sleep score / holdout inventory / seed / actual HMAC key redaction
        rsleep_meta_pkt = copy.deepcopy(valid_packet)
        rsleep_meta_pkt["packet_metadata"]["r_sleep_score"] = 0.2280
        with self.assertRaisesRegex(
            ValueError, r"r_sleep_score_and_holdout_redaction violation"
        ):
            audit_rsleep_comparative_packet(
                rsleep_meta_pkt,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # Actual expected_synthetic_hmac_key in packet_metadata value/key and starting_model text (with no key echo)
        for leaked_key_str in (
            self.hmac_key.decode("utf-8"),
            self.hmac_key.hex(),
        ):
            with self.subTest(leaked_key_in_metadata_value=leaked_key_str[:12]):
                key_val_pkt = copy.deepcopy(valid_packet)
                key_val_pkt["packet_metadata"]["annotation"] = leaked_key_str
                with self.assertRaises(ValueError) as cm_kv:
                    audit_rsleep_comparative_packet(
                        key_val_pkt,
                        artifact_bytes_by_relpath=valid_bytes_map,
                        custodian_seal=fx["seal"],
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=self.hmac_key,
                        expected_schedule=fx["schedule"],
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=self.starting_model_bytes,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                    )
                self.assertIn(
                    "r_sleep_score_and_holdout_redaction violation",
                    str(cm_kv.exception),
                )
                self.assertNotIn(leaked_key_str, str(cm_kv.exception))
                self.assertNotIn(
                    self.hmac_key.decode("utf-8"), str(cm_kv.exception)
                )

        key_in_model_bytes = (
            b"REMARK 900 " + self.hmac_key + b"\n" + self.starting_model_bytes
        )
        key_in_model_seal = build_rsleep_custodian_seal(
            seal_id="seal_key_in_model",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_key_in_model",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=key_in_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        key_in_model_pkt = copy.deepcopy(valid_packet)
        key_in_model_pkt["artifacts"][1]["sha256"] = hashlib.sha256(
            key_in_model_bytes
        ).hexdigest()
        key_in_model_pkt["artifacts"][1]["byte_length"] = len(
            key_in_model_bytes
        )
        key_in_model_map = dict(valid_bytes_map)
        key_in_model_map["inputs/starting_model.pdb"] = key_in_model_bytes
        with self.assertRaises(ValueError) as cm_km:
            audit_rsleep_comparative_packet(
                key_in_model_pkt,
                artifact_bytes_by_relpath=key_in_model_map,
                custodian_seal=key_in_model_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=key_in_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
        self.assertIn(
            "r_sleep_score_and_holdout_redaction violation in starting_model",
            str(cm_km.exception),
        )
        self.assertNotIn(self.hmac_key.decode("utf-8"), str(cm_km.exception))

        # JSON mapping keys scanned for forbidden digests/secrets and forbidden_accessions_upper (#1433)
        for bad_mapping_key in (
            fx["seal"]["parent_mtz_sha256"],
            self.hmac_key.decode("utf-8"),
        ):
            with self.subTest(bad_secret_mapping_key=bad_mapping_key[:12]):
                bad_key_pkt = copy.deepcopy(valid_packet)
                bad_key_pkt["packet_metadata"][bad_mapping_key] = "value"
                with self.assertRaises(ValueError) as cm_mk:
                    audit_rsleep_comparative_packet(
                        bad_key_pkt,
                        artifact_bytes_by_relpath=valid_bytes_map,
                        custodian_seal=fx["seal"],
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=self.hmac_key,
                        expected_schedule=fx["schedule"],
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=self.starting_model_bytes,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                    )
                self.assertIn(
                    "r_sleep_score_and_holdout_redaction violation",
                    str(cm_mk.exception),
                )
                self.assertNotIn(bad_mapping_key, str(cm_mk.exception))

        # Direct Mapping with raw key bytes and safe raw bytes (#1433 Finding 1)
        raw_secret_bytes_pkt = copy.deepcopy(valid_packet)
        raw_secret_bytes_pkt["packet_metadata"] = {"note": self.hmac_key}
        with self.assertRaises(ValueError) as cm_raw_sec:
            audit_rsleep_comparative_packet(
                raw_secret_bytes_pkt,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
        self.assertIn(
            "r_sleep_score_and_holdout_redaction violation",
            str(cm_raw_sec.exception),
        )
        self.assertNotIn(
            self.hmac_key.decode("utf-8"), str(cm_raw_sec.exception)
        )

        safe_raw_marker = b"safe_raw_non_json_bytes_1901"
        safe_raw_bytes_pkt = copy.deepcopy(valid_packet)
        safe_raw_bytes_pkt["packet_metadata"] = {"note": safe_raw_marker}
        with self.assertRaises(ValueError) as cm_safe_raw:
            audit_rsleep_comparative_packet(
                safe_raw_bytes_pkt,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
        self.assertIn("unsupported non-JSON value type", str(cm_safe_raw.exception))
        self.assertNotIn(
            safe_raw_marker.decode("ascii"), str(cm_safe_raw.exception)
        )

        # Secret in schema, arm_id, track_id, and nested mapping key {key_str: {"valid": True}} (#1433 Finding 3)
        key_str = self.hmac_key.decode("utf-8")
        for secret_field in ("schema", "arm_id", "track_id"):
            with self.subTest(secret_in_top_level_field=secret_field):
                sec_field_pkt = copy.deepcopy(valid_packet)
                sec_field_pkt[secret_field] = key_str
                for candidate_input in (
                    sec_field_pkt,
                    canonical_json_bytes(sec_field_pkt),
                ):
                    with self.assertRaises(ValueError) as cm_sf:
                        audit_rsleep_comparative_packet(
                            candidate_input,
                            artifact_bytes_by_relpath=valid_bytes_map,
                            custodian_seal=fx["seal"],
                            expected_custodian_id=self.custodian_id,
                            expected_synthetic_hmac_key=self.hmac_key,
                            expected_schedule=fx["schedule"],
                            parent_mtz_bytes=self.parent_bytes,
                            common_analysis_derivative_bytes=self.deriv_bytes,
                            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                            starting_model_bytes=self.starting_model_bytes,
                            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                            plan_receipt=self.plan_receipt,
                            transformation_manifest=self.transformation_manifest,
                        )
                    self.assertIn(
                        "r_sleep_score_and_holdout_redaction violation",
                        str(cm_sf.exception),
                    )
                    self.assertNotIn(key_str, str(cm_sf.exception))

        nested_verdict_under_secret_key_pkt = copy.deepcopy(valid_packet)
        nested_verdict_under_secret_key_pkt["packet_metadata"] = {
            key_str: {"valid": True}
        }
        for candidate_input in (
            nested_verdict_under_secret_key_pkt,
            canonical_json_bytes(nested_verdict_under_secret_key_pkt),
        ):
            with self.assertRaises(ValueError) as cm_nv:
                audit_rsleep_comparative_packet(
                    candidate_input,
                    artifact_bytes_by_relpath=valid_bytes_map,
                    custodian_seal=fx["seal"],
                    expected_custodian_id=self.custodian_id,
                    expected_synthetic_hmac_key=self.hmac_key,
                    expected_schedule=fx["schedule"],
                    parent_mtz_bytes=self.parent_bytes,
                    common_analysis_derivative_bytes=self.deriv_bytes,
                    hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                    starting_model_bytes=self.starting_model_bytes,
                    allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                    plan_receipt=self.plan_receipt,
                    transformation_manifest=self.transformation_manifest,
                )
            self.assertIn(
                "r_sleep_score_and_holdout_redaction violation",
                str(cm_nv.exception),
            )
            self.assertNotIn(key_str, str(cm_nv.exception))

        # Multiline Latin-1 key in starting_model and allowed_restraint (#1433 Finding 4)
        multiline_latin1_key = b"\xffowned-latin1\nreview-key-1895"
        multiline_latin1_str = multiline_latin1_key.decode("latin-1")
        multiline_utf8_bytes = multiline_latin1_str.encode("utf-8")

        ml_model_bytes = (
            b"REMARK 900 "
            + multiline_utf8_bytes
            + b"\n"
            + self.starting_model_bytes
        )
        ml_model_seal = build_rsleep_custodian_seal(
            seal_id="seal_ml_latin1_model",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_ml_latin1_model",
            synthetic_hmac_key=multiline_latin1_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=ml_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        ml_model_pkt = copy.deepcopy(valid_packet)
        ml_model_pkt["artifacts"][1]["sha256"] = hashlib.sha256(
            ml_model_bytes
        ).hexdigest()
        ml_model_pkt["artifacts"][1]["byte_length"] = len(ml_model_bytes)
        ml_model_map = dict(valid_bytes_map)
        ml_model_map["inputs/starting_model.pdb"] = ml_model_bytes
        with self.assertRaises(ValueError) as cm_ml_model:
            audit_rsleep_comparative_packet(
                ml_model_pkt,
                artifact_bytes_by_relpath=ml_model_map,
                custodian_seal=ml_model_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=multiline_latin1_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=ml_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
        self.assertIn(
            "r_sleep_score_and_holdout_redaction violation in starting_model",
            str(cm_ml_model.exception),
        )
        self.assertNotIn("review-key-1895", str(cm_ml_model.exception))
        self.assertNotIn(multiline_latin1_str, str(cm_ml_model.exception))

        ml_lig_bytes = (
            lig_bytes + b"\n# " + multiline_utf8_bytes + b"\n"
        )
        ml_restraint_bytes_by_id = {"LIG1": ml_lig_bytes}
        ml_restraint_specs = [
            {
                "restraint_id": "LIG1",
                "relpath": "restraints/LIG1.cif",
                "sha256": hashlib.sha256(ml_lig_bytes).hexdigest(),
                "byte_length": len(ml_lig_bytes),
            }
        ]
        ml_lig_seal = build_rsleep_custodian_seal(
            seal_id="seal_ml_latin1_restraint",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_ml_latin1_restraint",
            synthetic_hmac_key=multiline_latin1_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=ml_restraint_specs,
            allowed_restraint_bytes_by_id=ml_restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        ml_lig_pkt = copy.deepcopy(valid_packet)
        ml_lig_pkt["artifacts"][2]["sha256"] = hashlib.sha256(
            ml_lig_bytes
        ).hexdigest()
        ml_lig_pkt["artifacts"][2]["byte_length"] = len(ml_lig_bytes)
        ml_lig_map = dict(valid_bytes_map)
        ml_lig_map["restraints/LIG1.cif"] = ml_lig_bytes
        with self.assertRaises(ValueError) as cm_ml_lig:
            audit_rsleep_comparative_packet(
                ml_lig_pkt,
                artifact_bytes_by_relpath=ml_lig_map,
                custodian_seal=ml_lig_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=multiline_latin1_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=ml_restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
        self.assertIn(
            "r_sleep_score_and_holdout_redaction violation in allowed_restraint",
            str(cm_ml_lig.exception),
        )
        self.assertNotIn("review-key-1895", str(cm_ml_lig.exception))
        self.assertNotIn(multiline_latin1_str, str(cm_ml_lig.exception))

        # No-content packet JSON parse failure for duplicate JSON keys with escaped newline / non-ASCII known keys and malformed JSON (#1433 Task 1912)
        import json as _json
        import traceback as _traceback

        for case_label, owned_key_bytes, key_text, forbidden_substrings in (
            (
                "escaped_newline_utf8_key",
                b"review1907-public\nknown-key-12345",
                "review1907-public\nknown-key-12345",
                (
                    "review1907-public\nknown-key-12345",
                    repr("review1907-public\nknown-key-12345"),
                    "review1907-public\\nknown-key-12345",
                    "review1907",
                    "known-key-12345",
                ),
            ),
            (
                "nonascii_utf8_newline_key",
                b"owned-nonascii-\xc3\xbf\nreview-key-1912",
                b"owned-nonascii-\xc3\xbf\nreview-key-1912".decode("utf-8"),
                (
                    b"owned-nonascii-\xc3\xbf\nreview-key-1912".decode("utf-8"),
                    repr(
                        b"owned-nonascii-\xc3\xbf\nreview-key-1912".decode(
                            "utf-8"
                        )
                    ),
                    "owned-nonascii-",
                    "review-key-1912",
                    "\\u00ff",
                ),
            ),
            (
                "nonascii_latin1_newline_key",
                multiline_latin1_key,
                multiline_latin1_str,
                (
                    multiline_latin1_str,
                    repr(multiline_latin1_str),
                    "owned-latin1",
                    "review-key-1895",
                    "\\u00ff",
                ),
            ),
        ):
            case_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_{case_label}",
                target_id=self.target_id,
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_{case_label}",
                synthetic_hmac_key=owned_key_bytes,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                comparative_schedule=fx["schedule"],
                allowed_restraints=self.restraint_specs,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
            escaped_json_key = _json.dumps(key_text, ensure_ascii=False).encode(
                "utf-8"
            )
            escaped_ascii_json_key = _json.dumps(
                key_text, ensure_ascii=True
            ).encode("ascii")
            for sub_variant, raw_bad_json in (
                (
                    "dup_utf8",
                    b'{"packet_metadata": {'
                    + escaped_json_key
                    + b": 1, "
                    + escaped_json_key
                    + b": 2}}",
                ),
                (
                    "dup_ascii_escaped",
                    b'{"packet_metadata": {'
                    + escaped_ascii_json_key
                    + b": 1, "
                    + escaped_ascii_json_key
                    + b": 2}}",
                ),
                (
                    "malformed_json",
                    b'{"packet_metadata": {' + escaped_json_key + b": ",
                ),
            ):
                with self.subTest(
                    packet_json_parse_case=case_label, variant=sub_variant
                ):
                    try:
                        audit_rsleep_comparative_packet(
                            raw_bad_json,
                            artifact_bytes_by_relpath=valid_bytes_map,
                            custodian_seal=case_seal,
                            expected_custodian_id=self.custodian_id,
                            expected_synthetic_hmac_key=owned_key_bytes,
                            expected_schedule=fx["schedule"],
                            parent_mtz_bytes=self.parent_bytes,
                            common_analysis_derivative_bytes=self.deriv_bytes,
                            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                            starting_model_bytes=self.starting_model_bytes,
                            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                            plan_receipt=self.plan_receipt,
                            transformation_manifest=self.transformation_manifest,
                        )
                    except ValueError as exc:
                        self.assertIsNotNone(exc.__traceback__)
                        formatted_tb = "".join(
                            _traceback.format_exception(
                                type(exc),
                                exc,
                                exc.__traceback__,
                            )
                        )
                        self.assertIn(
                            "Traceback (most recent call last):", formatted_tb
                        )
                        self.assertIn(
                            "audit_rsleep_comparative_packet", formatted_tb
                        )
                        self.assertEqual(
                            str(exc),
                            "packet must be valid strict UTF-8 JSON.",
                        )
                        self.assertIsNone(exc.__cause__)
                        self.assertTrue(exc.__suppress_context__)
                        self.assertNotIn(
                            "Duplicate JSON object key", formatted_tb
                        )
                        self.assertNotIn("Invalid strict JSON", formatted_tb)
                        for bad_sub in forbidden_substrings:
                            self.assertNotIn(bad_sub, str(exc))
                            self.assertNotIn(bad_sub, formatted_tb)
                    else:
                        self.fail(
                            "Expected ValueError from audit_rsleep_comparative_packet"
                        )

        for ordinary_bad_json in (
            b'{"schema": "a", "schema": "b"}',
            b'{"unterminated": [1, 2',
        ):
            with self.assertRaises(ValueError) as cm_ord_jp:
                audit_rsleep_comparative_packet(
                    ordinary_bad_json,
                    artifact_bytes_by_relpath=valid_bytes_map,
                    custodian_seal=fx["seal"],
                    expected_custodian_id=self.custodian_id,
                    expected_synthetic_hmac_key=self.hmac_key,
                    expected_schedule=fx["schedule"],
                    parent_mtz_bytes=self.parent_bytes,
                    common_analysis_derivative_bytes=self.deriv_bytes,
                    hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                    starting_model_bytes=self.starting_model_bytes,
                    allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                    plan_receipt=self.plan_receipt,
                    transformation_manifest=self.transformation_manifest,
                )
            self.assertEqual(
                str(cm_ord_jp.exception),
                "packet must be valid strict UTF-8 JSON.",
            )
            self.assertIsNone(cm_ord_jp.exception.__cause__)
            self.assertTrue(cm_ord_jp.exception.__suppress_context__)

        acc_key_pkt = copy.deepcopy(valid_packet)
        acc_key_pkt["packet_metadata"]["1ABC"] = "value"
        with self.assertRaisesRegex(
            ValueError,
            r"identifying_pdb_and_header_masking violation.*mapping key '1ABC' exposes forbidden PDB accession '1ABC'",
        ):
            audit_rsleep_comparative_packet(
                acc_key_pkt,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
                forbidden_pdb_accessions=("1ABC",),
            )

        # Obligation 3 (#1433): Identifying PDB / header masking (exposing NO R_free or R_sleep membership)
        id_header_model_bytes = (
            b"HEADER    HYDROLASE                               01-JAN-20   1SAR\n"
            + self.starting_model_bytes
        )
        id_header_seal = build_rsleep_custodian_seal(
            seal_id="seal_id_header",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_id_header",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=id_header_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        id_header_pkt = copy.deepcopy(valid_packet)
        id_header_pkt["artifacts"][1]["sha256"] = hashlib.sha256(
            id_header_model_bytes
        ).hexdigest()
        id_header_pkt["artifacts"][1]["byte_length"] = len(
            id_header_model_bytes
        )
        id_header_map = dict(valid_bytes_map)
        id_header_map["inputs/starting_model.pdb"] = id_header_model_bytes
        with self.assertRaisesRegex(
            ValueError,
            r"identifying_pdb_and_header_masking violation in starting_model",
        ):
            audit_rsleep_comparative_packet(
                id_header_pkt,
                artifact_bytes_by_relpath=id_header_map,
                custodian_seal=id_header_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=id_header_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
                forbidden_pdb_accessions=("1SAR",),
            )

        id_meta_pkt = copy.deepcopy(valid_packet)
        id_meta_pkt["packet_metadata"]["pdb_accession"] = "ANON_MASKED"
        with self.assertRaisesRegex(
            ValueError, r"identifying_pdb_and_header_masking violation"
        ):
            audit_rsleep_comparative_packet(
                id_meta_pkt,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        self._assert_task2912_cif_identifying_tag_masking_regressions(
            fx=fx,
            valid_packet=valid_packet,
            valid_bytes_map=valid_bytes_map,
        )
        self._assert_task4022_selected_flag_label_score_redaction_boundary(
            fx=fx,
            valid_packet=valid_packet,
            valid_bytes_map=valid_bytes_map,
        )

        # Stage 2 producer handoff (#1469): starting_geometry_v1 & candidate_selection_v1 with independent readout_contract
        from phenix_stage2_selector import (
            CANDIDATE_METRIC_NAMES,
            EXPECTED_METRIC_UNITS,
            redact_candidate_for_selection,
            redact_starting_geometry_for_selection,
        )

        readout_contract = {
            name: {
                "producer_id": "stage2_selector_producer_v1",
                "readout_id": f"readout_{name}",
                "unit": EXPECTED_METRIC_UNITS[name],
                "source_receipt_id": "stage2_receipt_v1",
            }
            for name in CANDIDATE_METRIC_NAMES
        }
        work_domain_sha = fx["seal"]["hkl_set_digests"][
            "retained_work_hkls_sha256"
        ]
        self.assertEqual(
            work_domain_sha,
            self.plan_receipt["hkl_set_digests"]["retained_work_hkls_sha256"],
        )
        self.assertNotEqual(
            work_domain_sha,
            fx["seal"]["hkl_set_digests"]["work_hkls_sha256"],
        )
        private_start = {
            "subject_id": "subj_anon_t01",
            "target_id": self.target_id,
            "work_reflection_domain_sha256": work_domain_sha,
            "start_model_sha256": model_sha,
            "metrics": {
                name: {
                    "value": val,
                    "input_subject_sha256": model_sha,
                    **readout_contract[name],
                }
                for name, val in {
                    "bond_rmsz": 0.6,
                    "angle_rmsz": 0.8,
                    "clashscore": 6.0,
                    "rama_out_percent": 0.2,
                }.items()
            },
        }
        public_start_view = redact_starting_geometry_for_selection(
            private_start, readout_contract=readout_contract
        )["public_view"]
        self.assertEqual(
            public_start_view["record_type"], "starting_geometry_v1"
        )

        cand_model_sha = hashlib.sha256(b"cand_model_move_01").hexdigest()
        private_cand = {
            "move_id": "move_01",
            "move_index": 1,
            "status": "COMPLETED_COMMENSURABLE",
            "subject_id": "subj_anon_t01",
            "target_id": self.target_id,
            "work_reflection_domain_sha256": work_domain_sha,
            "candidate_model_sha256": cand_model_sha,
            "metrics": {
                name: {
                    "value": val,
                    "input_subject_sha256": cand_model_sha,
                    **readout_contract[name],
                }
                for name, val in {
                    "r_work": 0.195,
                    "llg_work": 1250.0,
                    "molprobity_score": 1.45,
                    "bond_rmsz": 0.58,
                    "angle_rmsz": 0.78,
                    "clashscore": 5.5,
                    "rama_out_percent": 0.1,
                }.items()
            },
        }
        public_cand_view = redact_candidate_for_selection(
            private_cand, readout_contract=readout_contract
        )["public_view"]
        self.assertEqual(
            public_cand_view["record_type"], "candidate_selection_v1"
        )

        pkt_with_views = copy.deepcopy(valid_packet)
        pkt_with_views["public_selection_views"] = [
            public_start_view,
            public_cand_view,
        ]
        views_audit = audit_rsleep_comparative_packet(
            pkt_with_views,
            artifact_bytes_by_relpath=valid_bytes_map,
            custodian_seal=fx["seal"],
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            expected_schedule=fx["schedule"],
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
            readout_contract=readout_contract,
        )
        self.assertEqual(
            views_audit["validated_public_selection_views_count"], 2
        )

        # Missing readout_contract when public_selection_views is non-empty is rejected (#1469)
        with self.assertRaisesRegex(
            ValueError,
            r"readout_contract is an unresolved implementation-policy slot",
        ):
            audit_rsleep_comparative_packet(
                pkt_with_views,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # Wrong readout_contract (mismatched producer_id) is rejected (#1469)
        wrong_contract = copy.deepcopy(readout_contract)
        wrong_contract["bond_rmsz"]["producer_id"] = "wrong_producer_v1"
        with self.assertRaisesRegex(
            ValueError, r"Readout contract mismatch"
        ):
            audit_rsleep_comparative_packet(
                pkt_with_views,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
                readout_contract=wrong_contract,
            )

        # Wrong or renamed record_type in public_selection_views is rejected (#1469)
        for bad_rec_type in (
            "starting_geometry",
            "candidate_move",
            "unknown_view_v1",
        ):
            with self.subTest(bad_record_type=bad_rec_type):
                bad_view_pkt = copy.deepcopy(pkt_with_views)
                bad_view_pkt["public_selection_views"][0][
                    "record_type"
                ] = bad_rec_type
                with self.assertRaisesRegex(
                    ValueError,
                    r"record_type must be 'starting_geometry_v1' or 'candidate_selection_v1'",
                ):
                    audit_rsleep_comparative_packet(
                        bad_view_pkt,
                        artifact_bytes_by_relpath=valid_bytes_map,
                        custodian_seal=fx["seal"],
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=self.hmac_key,
                        expected_schedule=fx["schedule"],
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=self.starting_model_bytes,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                        readout_contract=readout_contract,
                    )

        # Schedule binding at packet boundary (#1470): absent/empty schedule, unknown trajectory, and mismatched arm/track/session
        for bad_schedule in (None, b"", {}):
            with self.subTest(bad_schedule=bad_schedule):
                with self.assertRaisesRegex(
                    ValueError, r"expected_schedule.*non-empty"
                ):
                    audit_rsleep_comparative_packet(
                        valid_packet,
                        artifact_bytes_by_relpath=valid_bytes_map,
                        custodian_seal=fx["seal"],
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=self.hmac_key,
                        expected_schedule=bad_schedule,
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=self.starting_model_bytes,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                    )

        unknown_traj_pkt = copy.deepcopy(valid_packet)
        unknown_traj_pkt["trajectory_id"] = "unscheduled_traj_99"
        with self.assertRaisesRegex(
            ValueError,
            r"packet\.trajectory_id 'unscheduled_traj_99' is not in expected_schedule",
        ):
            audit_rsleep_comparative_packet(
                unknown_traj_pkt,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        for mismatch_field, mismatch_val in (
            ("arm_id", "1b"),
            ("track_id", "perturbation_recovery"),
            ("session_id", "unexpected_session_01"),
        ):
            with self.subTest(schedule_mismatch=mismatch_field):
                mismatch_pkt = copy.deepcopy(valid_packet)
                mismatch_pkt[mismatch_field] = mismatch_val
                with self.assertRaisesRegex(
                    ValueError,
                    r"packet trajectory metadata.*does not match scheduled entry",
                ):
                    audit_rsleep_comparative_packet(
                        mismatch_pkt,
                        artifact_bytes_by_relpath=valid_bytes_map,
                        custodian_seal=fx["seal"],
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=self.hmac_key,
                        expected_schedule=fx["schedule"],
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=self.starting_model_bytes,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                    )

        # Task 2261 Fix 1 (#1433): Artifact descriptors (especially restraint_id) must pass all three bounded lexical redaction obligations on both Mapping and JSON byte packet entry paths
        neutral_relpath = "restraints/neutral.cif"
        neutral_restraint_specs = [
            {
                "restraint_id": "LIG1",
                "relpath": neutral_relpath,
                "sha256": hashlib.sha256(lig_bytes).hexdigest(),
                "byte_length": len(lig_bytes),
            }
        ]
        neutral_seal = build_rsleep_custodian_seal(
            seal_id="seal_neutral_restraint_pos",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_neutral_restraint_pos",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=neutral_restraint_specs,
            allowed_restraint_bytes_by_id={"LIG1": lig_bytes},
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        neutral_pkt = copy.deepcopy(valid_packet)
        neutral_pkt["artifacts"][2]["restraint_id"] = "LIG1"
        neutral_pkt["artifacts"][2]["relpath"] = neutral_relpath
        neutral_bytes_map = {
            "inputs/common_analysis_derivative.mtz": self.deriv_bytes,
            "inputs/starting_model.pdb": self.starting_model_bytes,
            neutral_relpath: lig_bytes,
        }
        for pkt_input in (
            neutral_pkt,
            json.dumps(neutral_pkt, sort_keys=True).encode("utf-8"),
        ):
            pos_res = audit_rsleep_comparative_packet(
                pkt_input,
                artifact_bytes_by_relpath=neutral_bytes_map,
                custodian_seal=neutral_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id={"LIG1": lig_bytes},
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
                forbidden_pdb_accessions=("1SAR",),
            )
            self.assertEqual(
                pos_res["stage3_status"],
                "rsleep_comparative_packet_allowlist_and_redaction_audited",
            )

        for bad_rid, expected_obligation_re in (
            ("R_free_0.2145", r"standard_r_free_score_redaction"),
            ("R_sleep_0.2280", r"r_sleep_score_and_holdout_redaction"),
            ("1SAR", r"identifying_pdb_and_header_masking"),
        ):
            bad_rid_specs = [
                {
                    "restraint_id": bad_rid,
                    "relpath": neutral_relpath,
                    "sha256": hashlib.sha256(lig_bytes).hexdigest(),
                    "byte_length": len(lig_bytes),
                }
            ]
            bad_rid_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_bad_rid_{bad_rid}",
                target_id=self.target_id,
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_bad_rid_{bad_rid}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                comparative_schedule=fx["schedule"],
                allowed_restraints=bad_rid_specs,
                allowed_restraint_bytes_by_id={bad_rid: lig_bytes},
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
            bad_rid_pkt = copy.deepcopy(neutral_pkt)
            bad_rid_pkt["artifacts"][2]["restraint_id"] = bad_rid
            for entry_mode, pkt_input in (
                ("mapping", bad_rid_pkt),
                (
                    "json_bytes",
                    json.dumps(bad_rid_pkt, sort_keys=True).encode("utf-8"),
                ),
            ):
                for acc_tuple in (("1SAR",), ()):
                    with self.subTest(
                        bad_restraint_id=bad_rid,
                        entry_mode=entry_mode,
                        forbidden_pdb_accessions=acc_tuple,
                    ):
                        with self.assertRaisesRegex(
                            ValueError, expected_obligation_re
                        ):
                            audit_rsleep_comparative_packet(
                                pkt_input,
                                artifact_bytes_by_relpath=neutral_bytes_map,
                                custodian_seal=bad_rid_seal,
                                expected_custodian_id=self.custodian_id,
                                expected_synthetic_hmac_key=self.hmac_key,
                                expected_schedule=fx["schedule"],
                                parent_mtz_bytes=self.parent_bytes,
                                common_analysis_derivative_bytes=self.deriv_bytes,
                                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                                starting_model_bytes=self.starting_model_bytes,
                                allowed_restraint_bytes_by_id={
                                    bad_rid: lig_bytes
                                },
                                plan_receipt=self.plan_receipt,
                                transformation_manifest=self.transformation_manifest,
                                forbidden_pdb_accessions=acc_tuple,
                            )

        # Known secret in artifact descriptor fields fails with no-echo diagnostic
        for secret_token in (
            self.hmac_key.decode("utf-8"),
            self.hmac_key.hex(),
        ):
            secret_art_pkt = copy.deepcopy(valid_packet)
            secret_art_pkt["artifacts"][2]["restraint_id"] = (
                f"LIG_{secret_token}"
            )
            with self.assertRaises(ValueError) as cm_secret_art:
                audit_rsleep_comparative_packet(
                    secret_art_pkt,
                    artifact_bytes_by_relpath=valid_bytes_map,
                    custodian_seal=fx["seal"],
                    expected_custodian_id=self.custodian_id,
                    expected_synthetic_hmac_key=self.hmac_key,
                    expected_schedule=fx["schedule"],
                    parent_mtz_bytes=self.parent_bytes,
                    common_analysis_derivative_bytes=self.deriv_bytes,
                    hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                    starting_model_bytes=self.starting_model_bytes,
                    allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                    plan_receipt=self.plan_receipt,
                    transformation_manifest=self.transformation_manifest,
                )
            self.assertIn(
                "r_sleep_score_and_holdout_redaction violation at packet.artifacts[2]",
                str(cm_secret_art.exception),
            )
            self.assertNotIn(
                self.hmac_key.decode("utf-8"), str(cm_secret_art.exception)
            )
            self.assertNotIn(
                self.hmac_key.hex(), str(cm_secret_art.exception)
            )

        # Task 2261 Fix 2 (#1433): Supported encoded key/digest representations anywhere in complete common_analysis_derivative MTZ bytes (including reserved preamble bytes 12:80) are rejected without echoing secrets
        owned_preamble_key = b"owned-key-" + b"x" * 15
        for leak_label, payload_bytes in (
            ("hex_key_in_preamble", owned_preamble_key.hex().encode("ascii")),
            (
                "b64_key_in_preamble",
                base64.b64encode(owned_preamble_key),
            ),
            (
                "sleep_digest_in_preamble",
                self.plan_receipt["hkl_set_digests"][
                    "sleep_hkls_sha256"
                ].encode("ascii"),
            ),
        ):
            modified_mtz = bytearray(self.deriv_bytes)
            modified_mtz[12 : 12 + len(payload_bytes)] = payload_bytes
            modified_mtz_bytes = bytes(modified_mtz)
            preamble_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_{leak_label}",
                target_id=self.target_id,
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_{leak_label}",
                synthetic_hmac_key=owned_preamble_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=modified_mtz_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                comparative_schedule=fx["schedule"],
                allowed_restraints=self.restraint_specs,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
            )
            preamble_pkt = copy.deepcopy(valid_packet)
            preamble_pkt["artifacts"][0]["sha256"] = hashlib.sha256(
                modified_mtz_bytes
            ).hexdigest()
            preamble_pkt["artifacts"][0]["byte_length"] = len(
                modified_mtz_bytes
            )
            preamble_bytes_map = dict(valid_bytes_map)
            preamble_bytes_map["inputs/common_analysis_derivative.mtz"] = (
                modified_mtz_bytes
            )
            for entry_mode, pkt_input in (
                ("mapping", preamble_pkt),
                (
                    "json_bytes",
                    json.dumps(preamble_pkt, sort_keys=True).encode("utf-8"),
                ),
            ):
                with self.subTest(
                    leak_label=leak_label, entry_mode=entry_mode
                ):
                    try:
                        audit_rsleep_comparative_packet(
                            pkt_input,
                            artifact_bytes_by_relpath=preamble_bytes_map,
                            custodian_seal=preamble_seal,
                            expected_custodian_id=self.custodian_id,
                            expected_synthetic_hmac_key=owned_preamble_key,
                            expected_schedule=fx["schedule"],
                            parent_mtz_bytes=self.parent_bytes,
                            common_analysis_derivative_bytes=modified_mtz_bytes,
                            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                            starting_model_bytes=self.starting_model_bytes,
                            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                            plan_receipt=self.plan_receipt,
                        )
                    except ValueError as exc:
                        self.assertIsNotNone(exc.__traceback__)
                        formatted_preamble_tb = "".join(
                            _traceback.format_exception(
                                type(exc),
                                exc,
                                exc.__traceback__,
                            )
                        )
                        self.assertIn(
                            "Traceback (most recent call last):",
                            formatted_preamble_tb,
                        )
                        self.assertIn(
                            "audit_rsleep_comparative_packet",
                            formatted_preamble_tb,
                        )
                        self.assertIn(
                            "_preflight_derivative_bytes_before_parse",
                            formatted_preamble_tb,
                        )
                        self.assertEqual(
                            str(exc),
                            "r_sleep_score_and_holdout_redaction violation in "
                            "common_analysis_derivative MTZ: bytes expose sealed "
                            "seed/holdout/parent/control digest or Custodian HMAC secret.",
                        )
                        self.assertIsNone(exc.__cause__)
                        self.assertIsNone(exc.__context__)
                        for preamble_tok in (
                            payload_bytes.decode("ascii"),
                            owned_preamble_key.decode("ascii"),
                            owned_preamble_key.hex(),
                            base64.b64encode(owned_preamble_key).decode("ascii"),
                            base64.b64encode(owned_preamble_key)
                            .decode("ascii")
                            .rstrip("="),
                            str(
                                self.plan_receipt["hkl_set_digests"][
                                    "sleep_hkls_sha256"
                                ]
                            ),
                        ):
                            self.assertNotIn(preamble_tok, str(exc))
                            self.assertNotIn(
                                preamble_tok, formatted_preamble_tb
                            )
                    else:
                        self.fail(
                            "Expected ValueError from audit_rsleep_comparative_packet"
                        )

        # Task 2261 Fix 3 (#1506 / #1477): public_selection_views work_reflection_domain_sha256 must match verified seal retained_work_hkls_sha256, and pre-withholding work_hkls_sha256 is rejected with no-echo redaction violation
        unrelated_domain_sha = hashlib.sha256(
            b"owned unrelated reflection set"
        ).hexdigest()
        pre_withholding_work_sha = fx["seal"]["hkl_set_digests"][
            "work_hkls_sha256"
        ]
        bad_start_private = copy.deepcopy(private_start)
        bad_start_private["work_reflection_domain_sha256"] = (
            unrelated_domain_sha
        )
        bad_public_start_view = redact_starting_geometry_for_selection(
            bad_start_private, readout_contract=readout_contract
        )["public_view"]

        bad_cand_private = copy.deepcopy(private_cand)
        bad_cand_private["work_reflection_domain_sha256"] = (
            unrelated_domain_sha
        )
        bad_public_cand_view = redact_candidate_for_selection(
            bad_cand_private, readout_contract=readout_contract
        )["public_view"]

        pre_withhold_start_private = copy.deepcopy(private_start)
        pre_withhold_start_private["work_reflection_domain_sha256"] = (
            pre_withholding_work_sha
        )
        pre_withhold_start_view = redact_starting_geometry_for_selection(
            pre_withhold_start_private, readout_contract=readout_contract
        )["public_view"]
        pre_withhold_cand_private = copy.deepcopy(private_cand)
        pre_withhold_cand_private["work_reflection_domain_sha256"] = (
            pre_withholding_work_sha
        )
        pre_withhold_cand_view = redact_candidate_for_selection(
            pre_withhold_cand_private, readout_contract=readout_contract
        )["public_view"]

        for domain_case, bad_views in (
            (
                "wrong_start_domain_only",
                [bad_public_start_view, public_cand_view],
            ),
            (
                "wrong_cand_domain_only",
                [public_start_view, bad_public_cand_view],
            ),
            (
                "mutually_matching_wrong_domain",
                [bad_public_start_view, bad_public_cand_view],
            ),
        ):
            bad_domain_pkt = copy.deepcopy(pkt_with_views)
            bad_domain_pkt["public_selection_views"] = bad_views
            for entry_mode, pkt_input in (
                ("mapping", bad_domain_pkt),
                (
                    "json_bytes",
                    json.dumps(bad_domain_pkt, sort_keys=True).encode("utf-8"),
                ),
            ):
                with self.subTest(
                    domain_case=domain_case, entry_mode=entry_mode
                ):
                    with self.assertRaisesRegex(
                        ValueError,
                        r"work_reflection_domain_sha256 .* does not match Custodian seal retained_work_hkls_sha256",
                    ):
                        audit_rsleep_comparative_packet(
                            pkt_input,
                            artifact_bytes_by_relpath=valid_bytes_map,
                            custodian_seal=fx["seal"],
                            expected_custodian_id=self.custodian_id,
                            expected_synthetic_hmac_key=self.hmac_key,
                            expected_schedule=fx["schedule"],
                            parent_mtz_bytes=self.parent_bytes,
                            common_analysis_derivative_bytes=self.deriv_bytes,
                            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                            starting_model_bytes=self.starting_model_bytes,
                            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                            plan_receipt=self.plan_receipt,
                            transformation_manifest=self.transformation_manifest,
                            readout_contract=readout_contract,
                        )

        pre_withhold_domain_pkt = copy.deepcopy(pkt_with_views)
        pre_withhold_domain_pkt["public_selection_views"] = [
            pre_withhold_start_view,
            pre_withhold_cand_view,
        ]
        for entry_mode, pkt_input in (
            ("mapping", pre_withhold_domain_pkt),
            (
                "json_bytes",
                json.dumps(pre_withhold_domain_pkt, sort_keys=True).encode(
                    "utf-8"
                ),
            ),
        ):
            with self.subTest(
                domain_case="pre_withholding_work_hkls_sha256",
                entry_mode=entry_mode,
            ):
                with self.assertRaises(ValueError) as cm_pre_work:
                    audit_rsleep_comparative_packet(
                        pkt_input,
                        artifact_bytes_by_relpath=valid_bytes_map,
                        custodian_seal=fx["seal"],
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=self.hmac_key,
                        expected_schedule=fx["schedule"],
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=self.starting_model_bytes,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                        readout_contract=readout_contract,
                    )
                self.assertIn(
                    "r_sleep_score_and_holdout_redaction violation at packet.public_selection_views[0].work_reflection_domain_sha256",
                    str(cm_pre_work.exception),
                )
                self.assertNotIn(
                    pre_withholding_work_sha, str(cm_pre_work.exception)
                )

        # Task 2370 (#1433): Pre-parse derivative secret/digest rejection when canonical END card is replaced with secret/digest-bearing malformed END card (same extent, genuine retained seal/plan/schedule/parent) across both no-manifest and transformation-manifest routes
        owned_end_key = b"owned-key-" + b"x" * 15
        owned_end_seal = build_rsleep_custodian_seal(
            seal_id="seal_owned_end_clean_v1",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_owned_end_clean_v1",
            synthetic_hmac_key=owned_end_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        # Clean positive with owned_end_seal on both manifest and no-manifest routes
        for route_label, route_manifest in (
            ("no_manifest", None),
            ("with_manifest", self.transformation_manifest),
        ):
            clean_end_res = audit_rsleep_comparative_packet(
                valid_packet,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=owned_end_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=owned_end_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=route_manifest,
            )
            self.assertEqual(
                clean_end_res["stage3_status"],
                "rsleep_comparative_packet_allowlist_and_redaction_audited",
            )

        canonical_end_card = b"END" + b" " * 77
        self.assertIn(canonical_end_card, self.deriv_bytes)
        owned_end_b64_str = base64.b64encode(owned_end_key).decode("ascii")
        sleep_sha_str = str(
            self.plan_receipt["hkl_set_digests"]["sleep_hkls_sha256"]
        )
        parent_sha_str = str(fx["seal"]["parent_mtz_sha256"])

        for end_case_label, end_secret_bytes, forbidden_echo_tokens in (
            (
                "raw_key_in_end_card",
                owned_end_key,
                (
                    owned_end_key.decode("ascii"),
                    owned_end_key.hex(),
                    owned_end_b64_str,
                ),
            ),
            (
                "hex_key_in_end_card",
                owned_end_key.hex().encode("ascii"),
                (
                    owned_end_key.decode("ascii"),
                    owned_end_key.hex(),
                    owned_end_b64_str,
                ),
            ),
            (
                "b64_key_in_end_card",
                owned_end_b64_str.encode("ascii"),
                (
                    owned_end_key.decode("ascii"),
                    owned_end_key.hex(),
                    owned_end_b64_str,
                ),
            ),
            (
                "sleep_digest_in_end_card",
                sleep_sha_str.encode("ascii"),
                (sleep_sha_str,),
            ),
            (
                "parent_digest_in_end_card",
                parent_sha_str.encode("ascii"),
                (parent_sha_str,),
            ),
        ):
            replacement_end_card = (b"END " + end_secret_bytes).ljust(80, b" ")
            self.assertEqual(len(replacement_end_card), 80)
            end_mutated_deriv = self.deriv_bytes.replace(
                canonical_end_card, replacement_end_card, 1
            )
            self.assertEqual(len(end_mutated_deriv), len(self.deriv_bytes))
            end_mutated_pkt = copy.deepcopy(valid_packet)
            end_mutated_pkt["artifacts"][0]["sha256"] = hashlib.sha256(
                end_mutated_deriv
            ).hexdigest()
            end_mutated_pkt["artifacts"][0]["byte_length"] = len(
                end_mutated_deriv
            )
            end_mutated_map = dict(valid_bytes_map)
            end_mutated_map["inputs/common_analysis_derivative.mtz"] = (
                end_mutated_deriv
            )
            for route_label, route_manifest in (
                ("no_manifest", None),
                ("with_manifest", self.transformation_manifest),
            ):
                for entry_mode, pkt_input in (
                    ("mapping", end_mutated_pkt),
                    (
                        "json_bytes",
                        json.dumps(end_mutated_pkt, sort_keys=True).encode(
                            "utf-8"
                        ),
                    ),
                ):
                    with self.subTest(
                        end_case=end_case_label,
                        route=route_label,
                        entry_mode=entry_mode,
                    ):
                        try:
                            audit_rsleep_comparative_packet(
                                pkt_input,
                                artifact_bytes_by_relpath=end_mutated_map,
                                custodian_seal=owned_end_seal,
                                expected_custodian_id=self.custodian_id,
                                expected_synthetic_hmac_key=owned_end_key,
                                expected_schedule=fx["schedule"],
                                parent_mtz_bytes=self.parent_bytes,
                                common_analysis_derivative_bytes=end_mutated_deriv,
                                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                                starting_model_bytes=self.starting_model_bytes,
                                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                                plan_receipt=self.plan_receipt,
                                transformation_manifest=route_manifest,
                            )
                        except ValueError as exc:
                            self.assertIsNotNone(exc.__traceback__)
                            formatted_end_tb = "".join(
                                _traceback.format_exception(
                                    type(exc),
                                    exc,
                                    exc.__traceback__,
                                )
                            )
                            self.assertIn(
                                "Traceback (most recent call last):",
                                formatted_end_tb,
                            )
                            self.assertIn(
                                "audit_rsleep_comparative_packet",
                                formatted_end_tb,
                            )
                            self.assertIn(
                                "_preflight_derivative_bytes_before_parse",
                                formatted_end_tb,
                            )
                            self.assertEqual(
                                str(exc),
                                "r_sleep_score_and_holdout_redaction violation in "
                                "common_analysis_derivative MTZ: bytes expose sealed "
                                "seed/holdout/parent/control digest or Custodian HMAC secret.",
                            )
                            self.assertIsNone(exc.__cause__)
                            self.assertIsNone(exc.__context__)
                            for tok in (
                                end_secret_bytes.decode("ascii"),
                                owned_end_key.decode("ascii"),
                                owned_end_key.hex(),
                                owned_end_b64_str,
                                owned_end_b64_str.rstrip("="),
                                *forbidden_echo_tokens,
                            ):
                                self.assertNotIn(tok, str(exc))
                                self.assertNotIn(tok, formatted_end_tb)
                        else:
                            self.fail(
                                "Expected ValueError from audit_rsleep_comparative_packet"
                            )

        # Ordinary non-secret malformed END card is still rejected by serialized-extent validation on both routes
        ordinary_bad_end_card = (
            b"END ORDINARY_NON_SECRET_MALFORMED_CARD"
        ).ljust(80, b" ")
        ordinary_bad_end_deriv = self.deriv_bytes.replace(
            canonical_end_card, ordinary_bad_end_card, 1
        )
        ordinary_bad_end_pkt = copy.deepcopy(valid_packet)
        ordinary_bad_end_pkt["artifacts"][0]["sha256"] = hashlib.sha256(
            ordinary_bad_end_deriv
        ).hexdigest()
        ordinary_bad_end_pkt["artifacts"][0]["byte_length"] = len(
            ordinary_bad_end_deriv
        )
        ordinary_bad_end_map = dict(valid_bytes_map)
        ordinary_bad_end_map["inputs/common_analysis_derivative.mtz"] = (
            ordinary_bad_end_deriv
        )
        for route_label, route_manifest in (
            ("no_manifest", None),
            ("with_manifest", self.transformation_manifest),
        ):
            with self.subTest(ordinary_malformed_end_route=route_label):
                with self.assertRaisesRegex(
                    ValueError,
                    r"malformed or ambiguous END header record",
                ):
                    audit_rsleep_comparative_packet(
                        ordinary_bad_end_pkt,
                        artifact_bytes_by_relpath=ordinary_bad_end_map,
                        custodian_seal=owned_end_seal,
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=owned_end_key,
                        expected_schedule=fx["schedule"],
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=ordinary_bad_end_deriv,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=self.starting_model_bytes,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=route_manifest,
                    )

        # Task 2394 (#1433): Public manifest-only route (plan_receipt=None) with changed unverified seal/manifest sleep/work digest declarations, self-hash-correct seal with unauthenticated signature, and malformed END card carrying authentic source-derived sleep_hkls_sha256 or work_hkls_sha256
        for entry_mode, pkt_input in (
            ("mapping", valid_packet),
            (
                "json_bytes",
                json.dumps(valid_packet, sort_keys=True).encode("utf-8"),
            ),
        ):
            manifest_only_pos = audit_rsleep_comparative_packet(
                pkt_input,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=owned_end_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=owned_end_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=None,
                transformation_manifest=self.transformation_manifest,
            )
            self.assertEqual(
                manifest_only_pos["stage3_status"],
                "rsleep_comparative_packet_allowlist_and_redaction_audited",
            )

        work_sha_str = str(
            self.plan_receipt["hkl_set_digests"]["work_hkls_sha256"]
        )
        tampered_manifest = copy.deepcopy(self.transformation_manifest)
        tampered_manifest["hkl_set_digests"]["sleep_hkls_sha256"] = "1" * 64
        tampered_manifest["hkl_set_digests"]["work_hkls_sha256"] = "2" * 64
        del tampered_manifest["transformation_manifest_sha256"]
        tampered_manifest["transformation_manifest_sha256"] = (
            canonical_json_sha256(tampered_manifest)
        )

        tampered_seal = copy.deepcopy(owned_end_seal)
        tampered_seal["hkl_set_digests"]["sleep_hkls_sha256"] = "1" * 64
        tampered_seal["hkl_set_digests"]["work_hkls_sha256"] = "2" * 64
        tampered_seal["transformation_manifest_sha256"] = tampered_manifest[
            "transformation_manifest_sha256"
        ]
        del tampered_seal["custodian_seal_sha256"]
        tampered_seal["custodian_seal_sha256"] = canonical_json_sha256(
            tampered_seal
        )

        for fallback_case, authentic_dig_str in (
            ("authentic_sleep_digest_fallback", sleep_sha_str),
            ("authentic_work_digest_fallback", work_sha_str),
        ):
            fallback_end_card = (
                b"END " + authentic_dig_str.encode("ascii")
            ).ljust(80, b" ")
            self.assertEqual(len(fallback_end_card), 80)
            fallback_deriv = self.deriv_bytes.replace(
                canonical_end_card, fallback_end_card, 1
            )
            self.assertEqual(len(fallback_deriv), len(self.deriv_bytes))
            fallback_pkt = copy.deepcopy(valid_packet)
            fallback_pkt["artifacts"][0]["sha256"] = hashlib.sha256(
                fallback_deriv
            ).hexdigest()
            fallback_pkt["artifacts"][0]["byte_length"] = len(fallback_deriv)
            fallback_map = dict(valid_bytes_map)
            fallback_map["inputs/common_analysis_derivative.mtz"] = (
                fallback_deriv
            )
            for entry_mode, pkt_input in (
                ("mapping", fallback_pkt),
                (
                    "json_bytes",
                    json.dumps(fallback_pkt, sort_keys=True).encode("utf-8"),
                ),
            ):
                with self.subTest(
                    fallback_case=fallback_case, entry_mode=entry_mode
                ):
                    try:
                        audit_rsleep_comparative_packet(
                            pkt_input,
                            artifact_bytes_by_relpath=fallback_map,
                            custodian_seal=tampered_seal,
                            expected_custodian_id=self.custodian_id,
                            expected_synthetic_hmac_key=owned_end_key,
                            expected_schedule=fx["schedule"],
                            parent_mtz_bytes=self.parent_bytes,
                            common_analysis_derivative_bytes=fallback_deriv,
                            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                            starting_model_bytes=self.starting_model_bytes,
                            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                            plan_receipt=None,
                            transformation_manifest=tampered_manifest,
                        )
                    except ValueError as exc:
                        self.assertIsNotNone(exc.__traceback__)
                        formatted_fb_tb = "".join(
                            _traceback.format_exception(
                                type(exc),
                                exc,
                                exc.__traceback__,
                            )
                        )
                        self.assertIn(
                            "Traceback (most recent call last):",
                            formatted_fb_tb,
                        )
                        self.assertIn(
                            "audit_rsleep_comparative_packet",
                            formatted_fb_tb,
                        )
                        self.assertIn(
                            "_preflight_derivative_bytes_before_parse",
                            formatted_fb_tb,
                        )
                        self.assertEqual(
                            str(exc),
                            "r_sleep_score_and_holdout_redaction violation in "
                            "common_analysis_derivative MTZ: bytes expose sealed "
                            "seed/holdout/parent/control digest or Custodian HMAC secret.",
                        )
                        self.assertIsNone(exc.__cause__)
                        self.assertIsNone(exc.__context__)
                        for fb_tok in (
                            authentic_dig_str,
                            sleep_sha_str,
                            work_sha_str,
                            owned_end_key.decode("ascii"),
                            owned_end_key.hex(),
                            owned_end_b64_str,
                            owned_end_b64_str.rstrip("="),
                        ):
                            self.assertNotIn(fb_tok, str(exc))
                            self.assertNotIn(fb_tok, formatted_fb_tb)
                    else:
                        self.fail(
                            "Expected ValueError from audit_rsleep_comparative_packet"
                        )

    def test_packet_evidence_replay_binds_actual_bytes_and_refuses_validly_signed_wrong_references(self) -> None:
        """#1478: exercise the byte-evidence join after constructing coherent signed histories."""
        fx = self._build_complete_valid_fixture()

        def verify(manifest: dict[str, Any], evidence: Any) -> dict[str, Any]:
            return verify_rsleep_custody_ordering_contract(
                manifest,
                comparative_packet_evidence_by_trajectory_id=evidence,
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        def with_signed_reference(reference: str) -> dict[str, Any]:
            # Rebind the start, every lock, both controls and unlock, so refusals
            # cannot be explained by the older #1519 stale signed-lock guard.
            manifest = copy.deepcopy(fx["custody_manifest"])
            starts: dict[str, str] = {}
            locks: dict[str, str] = {}
            controls: dict[str, str] = {}
            for event in manifest["events"]:
                if event["event_type"] == "comparative_trajectory_start":
                    if event["trajectory_id"] == "traj_1a_clean":
                        event["comparative_packet_audit_sha256"] = reference
                    starts[event["trajectory_id"]] = canonical_json_sha256(event)
            for index, event in enumerate(manifest["events"]):
                if event["event_type"] == "comparative_trajectory_lock":
                    if event["lock_mode"] == "executed_trajectory":
                        event["start_event_sha256"] = starts[event["trajectory_id"]]
                    event = sign_rsleep_custody_event(event, synthetic_hmac_key=self.hmac_key)
                    manifest["events"][index] = event
                    locks[event["trajectory_id"]] = canonical_json_sha256(event)
            lock_digest = canonical_json_sha256({"locked_trajectories": dict(sorted(locks.items()))})
            for index, event in enumerate(manifest["events"]):
                if event["event_type"] == "enclave_control_execution":
                    event["all_comparative_locks_digest_sha256"] = lock_digest
                    event = sign_rsleep_custody_event(event, synthetic_hmac_key=self.hmac_key)
                    manifest["events"][index] = event
                    controls[event["control_type"]] = canonical_json_sha256(event)
            control_digest = canonical_json_sha256({"enclave_controls": dict(sorted(controls.items()))})
            for index, event in enumerate(manifest["events"]):
                if event["event_type"] == "evaluator_unlock":
                    event["all_comparative_locks_digest_sha256"] = lock_digest
                    event["enclave_controls_digest_sha256"] = control_digest
                    manifest["events"][index] = sign_rsleep_custody_event(
                        event, synthetic_hmac_key=self.hmac_key
                    )
            return manifest

        receipt = verify(fx["custody_manifest"], fx["packet_evidence"])
        for tid, evidence in fx["packet_evidence"].items():
            lineage = receipt["trajectory_lineage_by_id"][tid]
            self.assertEqual(lineage["replayed_comparative_packet_audit"], fx["packet_audits"][tid])
            self.assertEqual(
                lineage["comparative_packet_bytes_sha256"],
                hashlib.sha256(evidence["packet_bytes"]).hexdigest(),
            )
            self.assertEqual(
                lineage["comparative_packet_audit_sha256"],
                lineage["replayed_comparative_packet_audit"]["comparative_packet_audit_sha256"],
            )
        unavailable = receipt["trajectory_lineage_by_id"]["traj_3a_deriv"]
        self.assertEqual(unavailable["terminal_disposition"], "pre_execution_unavailable")
        self.assertIsNone(unavailable["replayed_comparative_packet_audit"])
        self.assertIsNone(unavailable["comparative_packet_bytes_sha256"])
        for key in ("held_out_enrolled", "frozen_result_free", "execution_authorized", "outcomes_included", "custodian_enclave_locked"):
            self.assertIs(receipt[key], False)
        self.assertEqual(receipt["runtime_attestation_status"], "unassessed")

        # Missing/receipt-only/context-overriding evidence cannot become a start.
        with self.assertRaisesRegex(ValueError, "missing retained packet evidence"):
            verify(fx["custody_manifest"], None)
        with self.assertRaisesRegex(ValueError, "must be a mapping"):
            verify(fx["custody_manifest"], [])
        for label, replacement, error in (
            ("submitted_audit", {"audit_receipt": fx["packet_audits"]["traj_1a_clean"]}, "requires packet_bytes"),
            ("packet_mapping", {**fx["packet_evidence"]["traj_1a_clean"], "packet_bytes": {}}, "requires non-empty packet_bytes"),
            ("context_override", {**fx["packet_evidence"]["traj_1a_clean"], "expected_schedule": fx["schedule"]}, "context overrides are not admitted"),
        ):
            with self.subTest(label=label):
                evidence = copy.deepcopy(fx["packet_evidence"])
                evidence["traj_1a_clean"] = replacement
                with self.assertRaisesRegex(ValueError, error):
                    verify(fx["custody_manifest"], evidence)
        missing = copy.deepcopy(fx["packet_evidence"])
        del missing["traj_1b_clean"]
        with self.assertRaisesRegex(ValueError, "missing retained packet evidence.*traj_1b_clean"):
            verify(fx["custody_manifest"], missing)
        extra = copy.deepcopy(fx["packet_evidence"])
        extra["traj_3a_deriv"], _ = self._make_packet_evidence(fx["schedule"], fx["seal"], "traj_3a_deriv")
        with self.assertRaisesRegex(ValueError, "exactly the trajectories with observed comparative starts"):
            verify(fx["custody_manifest"], extra)

        # A syntactically valid signed reference remains insufficient. The canonical
        # packet and private-wrapper digest domains are not the comparative audit.
        genuine_audit = fx["packet_audits"]["traj_1a_clean"]
        for label, wrong_reference in (
            ("fabricated", "a" * 64),
            ("canonical_packet", genuine_audit["comparative_packet_sha256"]),
            ("private_wrapper", canonical_json_sha256({"rsleep_packet_audit": genuine_audit})),
        ):
            with self.subTest(label=label):
                signed = with_signed_reference(wrong_reference)
                with self.assertRaisesRegex(ValueError, "replayed comparative_packet_audit_sha256 does not match"):
                    verify(signed, fx["packet_evidence"])

        # A genuine audit for a different scheduled trajectory is still the wrong input.
        swapped = copy.deepcopy(fx["packet_evidence"])
        swapped["traj_1a_clean"] = copy.deepcopy(swapped["traj_1b_clean"])
        with self.assertRaisesRegex(ValueError, "replayed packet trajectory_id does not match"):
            verify(
                with_signed_reference(fx["packet_audits"]["traj_1b_clean"]["comparative_packet_audit_sha256"]),
                swapped,
            )

        # Wrong packet identities and changed metadata are inspected from materialized
        # bytes, not accepted from a caller's receipt. Each signed chain is coherent.
        for field, wrong_value, error in (
            ("target_id", "ANON_T99", "does not match Custodian seal"),
            ("session_id", "wrong_session", "does not match scheduled entry"),
            ("arm_id", "1b", "does not match scheduled entry"),
            ("track_id", "perturbation_recovery", "does not match scheduled entry"),
            ("packet_metadata", {"anonymized_bundle_version": "changed"}, "replayed comparative_packet_audit_sha256 does not match"),
        ):
            with self.subTest(field=field):
                evidence = copy.deepcopy(fx["packet_evidence"])
                packet = json.loads(evidence["traj_1a_clean"]["packet_bytes"])
                packet[field] = wrong_value
                evidence["traj_1a_clean"]["packet_bytes"] = canonical_json_bytes(packet)
                signed = with_signed_reference(genuine_audit["comparative_packet_audit_sha256"])
                with self.assertRaisesRegex(ValueError, error):
                    verify(signed, evidence)
        mutated_artifact = copy.deepcopy(fx["packet_evidence"])
        mutated_artifact["traj_1a_clean"]["artifact_bytes_by_relpath"]["inputs/starting_model.pdb"] += b"REMARK changed\n"
        with self.assertRaisesRegex(ValueError, r"packet\.artifacts\[1\].*does not match inspected bytes"):
            verify(with_signed_reference(genuine_audit["comparative_packet_audit_sha256"]), mutated_artifact)

        # Identical packet/artifact bytes under another valid schedule or seal yield
        # different audit identities. The outer independent context wins.
        alternate_schedule = freeze_rsleep_comparative_schedule(
            schedule_id="sched_anon_t01_other",
            target_id=self.target_id,
            entries=self._build_schedule_entries(),
            synthetic_fixture=True,
        )
        for label, schedule in (("wrong_schedule", alternate_schedule), ("wrong_seal", fx["schedule"])):
            with self.subTest(label=label):
                seal = build_rsleep_custodian_seal(
                    seal_id=f"seal_{label}", target_id=self.target_id,
                    custodian_id=self.custodian_id, seal_nonce=f"nonce_{label}",
                    synthetic_hmac_key=self.hmac_key,
                    parent_mtz_bytes=self.parent_bytes,
                    common_analysis_derivative_bytes=self.deriv_bytes,
                    hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                    starting_model_bytes=self.starting_model_bytes,
                    comparative_schedule=schedule,
                    allowed_restraints=self.restraint_specs,
                    allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                    plan_receipt=self.plan_receipt,
                    transformation_manifest=self.transformation_manifest,
                )
                _, foreign_audit = self._make_packet_evidence(schedule, seal, "traj_1a_clean")
                self.assertNotEqual(foreign_audit["comparative_packet_audit_sha256"], genuine_audit["comparative_packet_audit_sha256"])
                with self.assertRaisesRegex(ValueError, "replayed comparative_packet_audit_sha256 does not match"):
                    verify(with_signed_reference(foreign_audit["comparative_packet_audit_sha256"]), fx["packet_evidence"])

    def test_task2554_signed_lock_binds_canonical_start_event_sha256_and_rejects_post_hoc_start_mutation(
        self,
    ) -> None:
        """Task 2554 (#1519): signed comparative_trajectory_lock binds canonical start_event_sha256 (or None for pre-execution unavailable)."""
        fx = self._build_complete_valid_fixture()
        complete_rec = verify_rsleep_custody_ordering_contract(
            fx["custody_manifest"],
            comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
            expected_schedule=fx["schedule"],
            expected_custodian_seal=fx["seal"],
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        lin_1a = complete_rec["trajectory_lineage_by_id"]["traj_1a_clean"]
        lin_3a = complete_rec["trajectory_lineage_by_id"]["traj_3a_deriv"]
        self.assertIsNotNone(lin_1a["start_event_sha256"])
        self.assertEqual(
            lin_1a["lock_start_event_sha256"], lin_1a["start_event_sha256"]
        )
        self.assertIsNone(lin_3a["start_event_sha256"])
        self.assertIsNone(lin_3a["lock_start_event_sha256"])

        # 1. PRIMARY2552 counterexample: an arbitrary replacement audit digest now
        # fails the earlier actual-byte replay join (#1478). The independent lock
        # guard is exercised below with a genuine replacement packet and with nonce mutation.
        mutated_pkt_manifest = copy.deepcopy(fx["custody_manifest"])
        start_1a_evt = next(
            e
            for e in mutated_pkt_manifest["events"]
            if e.get("event_type") == "comparative_trajectory_start"
            and e.get("trajectory_id") == "traj_1a_clean"
        )
        start_1a_evt["comparative_packet_audit_sha256"] = "a" * 64
        for m_input in (
            mutated_pkt_manifest,
            canonical_json_bytes(mutated_pkt_manifest),
        ):
            with self.assertRaisesRegex(
                ValueError,
                r"replayed comparative_packet_audit_sha256 does not match",
            ):
                verify_rsleep_custody_ordering_contract(
                    m_input,
                    comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                    expected_schedule=fx["schedule"],
                    expected_custodian_seal=fx["seal"],
                    expected_custodian_id=self.custodian_id,
                    expected_synthetic_hmac_key=self.hmac_key,
                    parent_mtz_bytes=self.parent_bytes,
                    common_analysis_derivative_bytes=self.deriv_bytes,
                    hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                    starting_model_bytes=self.starting_model_bytes,
                    allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                    plan_receipt=self.plan_receipt,
                    transformation_manifest=self.transformation_manifest,
                )

        # 2. Mutating another declared start field not already independently fixed (event_nonce)
        #    while keeping event_id, comparative_packet_audit_sha256, and all signed lock/control/unlock
        #    events unchanged must also be rejected.
        mutated_nonce_manifest = copy.deepcopy(fx["custody_manifest"])
        start_1a_nonce_evt = next(
            e
            for e in mutated_nonce_manifest["events"]
            if e.get("event_type") == "comparative_trajectory_start"
            and e.get("trajectory_id") == "traj_1a_clean"
        )
        start_1a_nonce_evt["event_nonce"] = "nonce_evt_mutated_start_9999"
        with self.assertRaisesRegex(
            ValueError,
            r"lock fields do not match executed trajectory start/finish records for 'traj_1a_clean'",
        ):
            verify_rsleep_custody_ordering_contract(
                mutated_nonce_manifest,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        # 3. Legitimate source-generated signed chain with a freshly audited comparative packet digest
        #    passes without hard-coding any particular packet digest.
        deriv_sha = hashlib.sha256(self.deriv_bytes).hexdigest()
        model_sha = hashlib.sha256(self.starting_model_bytes).hexdigest()
        lig_bytes = self.restraint_bytes_by_id["LIG1"]
        lig_sha = hashlib.sha256(lig_bytes).hexdigest()
        fresh_packet = {
            "schema": RSLEEP_COMPARATIVE_PACKET_SCHEMA,
            "packet_id": "pkt_anon_t01_1a_fresh_2554",
            "target_id": self.target_id,
            "trajectory_id": "traj_1a_clean",
            "arm_id": "1a",
            "track_id": "clean_null",
            "session_id": None,
            "artifacts": [
                {
                    "role": "common_analysis_derivative",
                    "relpath": "inputs/common_analysis_derivative.mtz",
                    "sha256": deriv_sha,
                    "byte_length": len(self.deriv_bytes),
                },
                {
                    "role": "starting_model",
                    "relpath": "inputs/starting_model.pdb",
                    "sha256": model_sha,
                    "byte_length": len(self.starting_model_bytes),
                },
                {
                    "role": "allowed_restraint",
                    "restraint_id": "LIG1",
                    "relpath": "restraints/LIG1.cif",
                    "sha256": lig_sha,
                    "byte_length": len(lig_bytes),
                },
            ],
            "packet_metadata": {
                "tier_id": "T2",
                "anonymized_bundle_version": "v2_fresh_2554",
            },
        }
        fresh_pkt_audit = audit_rsleep_comparative_packet(
            fresh_packet,
            artifact_bytes_by_relpath={
                "inputs/common_analysis_derivative.mtz": self.deriv_bytes,
                "inputs/starting_model.pdb": self.starting_model_bytes,
                "restraints/LIG1.cif": lig_bytes,
            },
            custodian_seal=fx["seal"],
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            expected_schedule=fx["schedule"],
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        fresh_pkt_sha = fresh_pkt_audit["comparative_packet_audit_sha256"]
        fresh_evidence = copy.deepcopy(fx["packet_evidence"])
        fresh_evidence["traj_1a_clean"] = {
            "packet_bytes": canonical_json_bytes(fresh_packet),
            "artifact_bytes_by_relpath": {
                "inputs/common_analysis_derivative.mtz": self.deriv_bytes,
                "inputs/starting_model.pdb": self.starting_model_bytes,
                "restraints/LIG1.cif": lig_bytes,
            },
        }

        genuine_replacement_old_lock = copy.deepcopy(mutated_pkt_manifest)
        genuine_replacement_old_lock["events"][2]["comparative_packet_audit_sha256"] = fresh_pkt_sha
        with self.assertRaisesRegex(
            ValueError,
            r"lock fields do not match executed trajectory start/finish records for 'traj_1a_clean'",
        ):
            verify_rsleep_custody_ordering_contract(
                genuine_replacement_old_lock,
                comparative_packet_evidence_by_trajectory_id=fresh_evidence,
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        def _resign_complete_manifest(
            manifest_doc: dict[str, Any],
            *,
            resign_locks: bool = True,
        ) -> dict[str, Any]:
            updated = copy.deepcopy(manifest_doc)
            lock_digs: dict[str, str] = {}
            ctrl_digs: dict[str, str] = {}
            for i, evt in enumerate(updated["events"]):
                etype = evt.get("event_type")
                if etype == "comparative_trajectory_lock":
                    if resign_locks:
                        evt = sign_rsleep_custody_event(
                            evt, synthetic_hmac_key=self.hmac_key
                        )
                        updated["events"][i] = evt
                    lock_digs[str(evt["trajectory_id"])] = (
                        canonical_json_sha256(evt)
                    )
            all_locks_dig = canonical_json_sha256(
                {
                    "locked_trajectories": {
                        k: lock_digs[k] for k in sorted(lock_digs)
                    }
                }
            )
            for i, evt in enumerate(updated["events"]):
                etype = evt.get("event_type")
                if etype == "enclave_control_execution":
                    evt["all_comparative_locks_digest_sha256"] = all_locks_dig
                    evt = sign_rsleep_custody_event(
                        evt, synthetic_hmac_key=self.hmac_key
                    )
                    updated["events"][i] = evt
                    ctrl_digs[str(evt["control_type"])] = (
                        canonical_json_sha256(evt)
                    )
            all_ctrls_dig = canonical_json_sha256(
                {
                    "enclave_controls": {
                        k: ctrl_digs[k] for k in sorted(ctrl_digs)
                    }
                }
            )
            for i, evt in enumerate(updated["events"]):
                if evt.get("event_type") == "evaluator_unlock":
                    evt["all_comparative_locks_digest_sha256"] = all_locks_dig
                    evt["enclave_controls_digest_sha256"] = all_ctrls_dig
                    updated["events"][i] = sign_rsleep_custody_event(
                        evt, synthetic_hmac_key=self.hmac_key
                    )
            return updated

        fresh_chain_manifest = copy.deepcopy(fx["custody_manifest"])
        fresh_start_1a = next(
            e
            for e in fresh_chain_manifest["events"]
            if e.get("event_type") == "comparative_trajectory_start"
            and e.get("trajectory_id") == "traj_1a_clean"
        )
        fresh_start_1a["comparative_packet_audit_sha256"] = fresh_pkt_sha
        fresh_start_1a_sha = canonical_json_sha256(fresh_start_1a)
        fresh_lock_1a = next(
            e
            for e in fresh_chain_manifest["events"]
            if e.get("event_type") == "comparative_trajectory_lock"
            and e.get("trajectory_id") == "traj_1a_clean"
        )
        fresh_lock_1a["start_event_sha256"] = fresh_start_1a_sha
        fresh_chain_manifest = _resign_complete_manifest(fresh_chain_manifest)
        fresh_rec = verify_rsleep_custody_ordering_contract(
            fresh_chain_manifest,
            comparative_packet_evidence_by_trajectory_id=fresh_evidence,
            expected_schedule=fx["schedule"],
            expected_custodian_seal=fx["seal"],
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        self.assertEqual(
            fresh_rec["trajectory_lineage_by_id"]["traj_1a_clean"][
                "comparative_packet_audit_sha256"
            ],
            fresh_pkt_sha,
        )
        self.assertEqual(
            fresh_rec["trajectory_lineage_by_id"]["traj_1a_clean"][
                "start_event_sha256"
            ],
            fresh_start_1a_sha,
        )
        self.assertEqual(
            fresh_rec["trajectory_lineage_by_id"]["traj_1a_clean"][
                "lock_start_event_sha256"
            ],
            fresh_start_1a_sha,
        )

        # 4. Missing, type-confused, or wrong start_event_sha256 on an executed_trajectory lock
        #    is rejected even when the lock and downstream control/unlock events are re-signed.
        missing_start_sha_manifest = copy.deepcopy(fx["custody_manifest"])
        lock_1a_missing = next(
            e
            for e in missing_start_sha_manifest["events"]
            if e.get("event_type") == "comparative_trajectory_lock"
            and e.get("trajectory_id") == "traj_1a_clean"
        )
        del lock_1a_missing["start_event_sha256"]
        missing_start_sha_manifest = _resign_complete_manifest(
            missing_start_sha_manifest
        )
        with self.assertRaisesRegex(
            ValueError,
            r"keys must be.*start_event_sha256",
        ):
            verify_rsleep_custody_ordering_contract(
                missing_start_sha_manifest,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        start_1b_sha = canonical_json_sha256(
            next(
                e
                for e in fx["custody_manifest"]["events"]
                if e.get("event_type") == "comparative_trajectory_start"
                and e.get("trajectory_id") == "traj_1b_clean"
            )
        )
        for bad_start_sha, expected_err in (
            (None, r"start_event_sha256"),
            (True, r"start_event_sha256"),
            (123, r"start_event_sha256"),
            ("", r"start_event_sha256"),
            ("not-a-valid-sha256", r"start_event_sha256"),
            (
                "b" * 64,
                r"lock fields do not match executed trajectory start/finish records",
            ),
            (
                start_1b_sha,
                r"lock fields do not match executed trajectory start/finish records",
            ),
        ):
            bad_exec_lock_manifest = copy.deepcopy(fx["custody_manifest"])
            lock_1a_bad = next(
                e
                for e in bad_exec_lock_manifest["events"]
                if e.get("event_type") == "comparative_trajectory_lock"
                and e.get("trajectory_id") == "traj_1a_clean"
            )
            lock_1a_bad["start_event_sha256"] = bad_start_sha
            bad_exec_lock_manifest = _resign_complete_manifest(
                bad_exec_lock_manifest
            )
            with self.assertRaisesRegex(ValueError, expected_err):
                verify_rsleep_custody_ordering_contract(
                    bad_exec_lock_manifest,
                    comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                    expected_schedule=fx["schedule"],
                    expected_custodian_seal=fx["seal"],
                    expected_custodian_id=self.custodian_id,
                    expected_synthetic_hmac_key=self.hmac_key,
                    parent_mtz_bytes=self.parent_bytes,
                    common_analysis_derivative_bytes=self.deriv_bytes,
                    hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                    starting_model_bytes=self.starting_model_bytes,
                    allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                    plan_receipt=self.plan_receipt,
                    transformation_manifest=self.transformation_manifest,
                )

        # 5. A pre_execution_unavailable lock cannot omit start_event_sha256 (required-null distinction)
        #    or carry an executed-start hash (or any non-None start_event_sha256), even when re-signed
        #    with the valid HMAC key and transitive digests are updated.
        missing_unavail_start_sha_manifest = copy.deepcopy(
            fx["custody_manifest"]
        )
        lock_3a_missing = next(
            e
            for e in missing_unavail_start_sha_manifest["events"]
            if e.get("event_type") == "comparative_trajectory_lock"
            and e.get("trajectory_id") == "traj_3a_deriv"
        )
        del lock_3a_missing["start_event_sha256"]
        missing_unavail_start_sha_manifest = _resign_complete_manifest(
            missing_unavail_start_sha_manifest
        )
        with self.assertRaisesRegex(
            ValueError,
            r"keys must be.*start_event_sha256",
        ):
            verify_rsleep_custody_ordering_contract(
                missing_unavail_start_sha_manifest,
                comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                expected_schedule=fx["schedule"],
                expected_custodian_seal=fx["seal"],
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        for bad_unavail_start_sha in (
            lin_1a["start_event_sha256"],
            "c" * 64,
            True,
        ):
            bad_unavail_lock_manifest = copy.deepcopy(fx["custody_manifest"])
            lock_3a_bad = next(
                e
                for e in bad_unavail_lock_manifest["events"]
                if e.get("event_type") == "comparative_trajectory_lock"
                and e.get("trajectory_id") == "traj_3a_deriv"
            )
            lock_3a_bad["start_event_sha256"] = bad_unavail_start_sha
            bad_unavail_lock_manifest = _resign_complete_manifest(
                bad_unavail_lock_manifest
            )
            with self.assertRaisesRegex(
                ValueError,
                r"lock fields do not match pre-execution unavailable receipt for 'traj_3a_deriv'",
            ):
                verify_rsleep_custody_ordering_contract(
                    bad_unavail_lock_manifest,
                    comparative_packet_evidence_by_trajectory_id=fx["packet_evidence"],
                    expected_schedule=fx["schedule"],
                    expected_custodian_seal=fx["seal"],
                    expected_custodian_id=self.custodian_id,
                    expected_synthetic_hmac_key=self.hmac_key,
                    parent_mtz_bytes=self.parent_bytes,
                    common_analysis_derivative_bytes=self.deriv_bytes,
                    hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                    starting_model_bytes=self.starting_model_bytes,
                    allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                    plan_receipt=self.plan_receipt,
                    transformation_manifest=self.transformation_manifest,
                )

        # 6. Staged history (staged_computational_execution_human_pending): valid staged locked chain passes,
        #    while post-hoc mutation of preceding start packet-audit digest or event_nonce with unchanged lock fails.
        staged_sched = freeze_rsleep_comparative_schedule(
            schedule_id="sched_anon_t01_staged_2554",
            target_id=self.target_id,
            entries=self._build_schedule_entries(
                arm2_disposition="pending_human_session"
            ),
            synthetic_fixture=True,
        )
        staged_seal = build_rsleep_custodian_seal(
            seal_id="seal_anon_t01_staged_2554",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_seal_staged_2554",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=staged_sched,
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        staged_evidence_2554, staged_audit_2554 = self._make_packet_evidence(
            staged_sched, staged_seal, "traj_1a_clean"
        )
        staged_start_1a = {
            "sequence_index": 3,
            "event_id": "evt_s2554_03_start_1a",
            "event_nonce": "nonce_s2554_0003",
            "event_type": "comparative_trajectory_start",
            "target_id": self.target_id,
            "trajectory_id": "traj_1a_clean",
            "arm_id": "1a",
            "track_id": "clean_null",
            "session_id": None,
            "authorization_scope": "comparative_derivative_only",
            "custodian_seal_sha256": staged_seal["custodian_seal_sha256"],
            "schedule_sha256": staged_sched["schedule_sha256"],
            "input_derivative_mtz_sha256": staged_seal[
                "common_analysis_derivative_mtz_sha256"
            ],
            "starting_model_sha256": staged_seal["starting_model_sha256"],
            "allowed_restraints_digest_sha256": staged_seal[
                "allowed_restraints_digest_sha256"
            ],
            "comparative_packet_audit_sha256": staged_audit_2554["comparative_packet_audit_sha256"],
        }
        staged_term_1a = hashlib.sha256(b"staged_term_1a_2554").hexdigest()
        staged_model_1a = hashlib.sha256(b"staged_model_1a_2554").hexdigest()
        staged_fin_1a = {
            "sequence_index": 4,
            "event_id": "evt_s2554_04_finish_1a",
            "event_nonce": "nonce_s2554_0004",
            "event_type": "comparative_trajectory_finish",
            "target_id": self.target_id,
            "trajectory_id": "traj_1a_clean",
            "arm_id": "1a",
            "track_id": "clean_null",
            "session_id": None,
            "start_event_id": "evt_s2554_03_start_1a",
            "completion_status": "COMPLETED_COMMENSURABLE",
            "terminal_evidence_sha256": staged_term_1a,
            "selected_model_sha256": staged_model_1a,
        }
        staged_lock_1a = sign_rsleep_custody_event(
            {
                "sequence_index": 5,
                "event_id": "evt_s2554_05_lock_1a",
                "event_nonce": "nonce_s2554_0005",
                "event_type": "comparative_trajectory_lock",
                "target_id": self.target_id,
                "trajectory_id": "traj_1a_clean",
                "arm_id": "1a",
                "track_id": "clean_null",
                "session_id": None,
                "custodian_id": self.custodian_id,
                "lock_mode": "executed_trajectory",
                "start_event_id": "evt_s2554_03_start_1a",
                "start_event_sha256": canonical_json_sha256(staged_start_1a),
                "finish_event_id": "evt_s2554_04_finish_1a",
                "failure_receipt_event_id": None,
                "failure_receipt_sha256": None,
                "completion_status": "COMPLETED_COMMENSURABLE",
                "input_derivative_mtz_sha256": staged_seal[
                    "common_analysis_derivative_mtz_sha256"
                ],
                "starting_model_sha256": staged_seal["starting_model_sha256"],
                "allowed_restraints_digest_sha256": staged_seal[
                    "allowed_restraints_digest_sha256"
                ],
                "custodian_seal_sha256": staged_seal["custodian_seal_sha256"],
                "schedule_sha256": staged_sched["schedule_sha256"],
                "terminal_evidence_sha256": staged_term_1a,
                "selected_model_sha256": staged_model_1a,
            },
            synthetic_hmac_key=self.hmac_key,
        )
        staged_manifest_2554 = {
            "schema": RSLEEP_CUSTODY_ORDERING_MANIFEST_SCHEMA,
            "convention_version": RSLEEP_CONVENTION_VERSION,
            "manifest_id": "custody_manifest_staged_2554",
            "target_id": self.target_id,
            "custodian_id": self.custodian_id,
            "declared_stage_mode": "staged_computational_execution_human_pending",
            "schedule_sha256": staged_sched["schedule_sha256"],
            "custodian_seal_sha256": staged_seal["custodian_seal_sha256"],
            "events": [
                {
                    "sequence_index": 1,
                    "event_id": "evt_s2554_01_deriv",
                    "event_nonce": "nonce_s2554_0001",
                    "event_type": "derivative_materialized",
                    "target_id": self.target_id,
                    "transformation_manifest_sha256": staged_seal[
                        "transformation_manifest_sha256"
                    ],
                    "audit_receipt_sha256": staged_seal[
                        "audit_receipt_sha256"
                    ],
                    "plan_receipt_sha256": staged_seal["plan_receipt_sha256"],
                    "parent_mtz_sha256": staged_seal["parent_mtz_sha256"],
                    "common_analysis_derivative_mtz_sha256": staged_seal[
                        "common_analysis_derivative_mtz_sha256"
                    ],
                    "parent_already_hygienic": staged_seal[
                        "parent_already_hygienic"
                    ],
                    "hygiene_matched_pre_rsleep_control_mtz_sha256": staged_seal[
                        "hygiene_matched_pre_rsleep_control_mtz_sha256"
                    ],
                    "starting_model_sha256": staged_seal[
                        "starting_model_sha256"
                    ],
                    "allowed_restraints_digest_sha256": staged_seal[
                        "allowed_restraints_digest_sha256"
                    ],
                },
                {
                    "sequence_index": 2,
                    "event_id": "evt_s2554_02_seal",
                    "event_nonce": "nonce_s2554_0002",
                    "event_type": "custodian_seal_issued",
                    "target_id": self.target_id,
                    "custodian_id": self.custodian_id,
                    "seal_method": RSLEEP_CUSTODIAN_SEAL_METHOD,
                    "seal_nonce": staged_seal["seal_nonce"],
                    "custodian_seal_sha256": staged_seal[
                        "custodian_seal_sha256"
                    ],
                    "schedule_sha256": staged_sched["schedule_sha256"],
                    "transformation_manifest_sha256": staged_seal[
                        "transformation_manifest_sha256"
                    ],
                    "signature_hmac_sha256": staged_seal[
                        "signature_hmac_sha256"
                    ],
                },
                staged_start_1a,
                staged_fin_1a,
                staged_lock_1a,
            ],
        }
        staged_rec_2554 = verify_rsleep_custody_ordering_contract(
            staged_manifest_2554,
            comparative_packet_evidence_by_trajectory_id={"traj_1a_clean": staged_evidence_2554},
            expected_schedule=staged_sched,
            expected_custodian_seal=staged_seal,
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        self.assertEqual(
            staged_rec_2554["trajectory_lineage_by_id"]["traj_1a_clean"][
                "lock_start_event_sha256"
            ],
            canonical_json_sha256(staged_start_1a),
        )

        for staged_field, staged_bad_val in (
            ("comparative_packet_audit_sha256", "d" * 64),
            ("event_nonce", "nonce_s2554_mutated_9999"),
        ):
            mutated_staged = copy.deepcopy(staged_manifest_2554)
            mutated_staged["events"][2][staged_field] = staged_bad_val
            with self.assertRaisesRegex(
                ValueError,
                (
                    r"replayed comparative_packet_audit_sha256 does not match"
                    if staged_field == "comparative_packet_audit_sha256"
                    else r"lock fields do not match executed trajectory start/finish records for 'traj_1a_clean'"
                ),
            ):
                verify_rsleep_custody_ordering_contract(
                    mutated_staged,
                    comparative_packet_evidence_by_trajectory_id={"traj_1a_clean": staged_evidence_2554},
                    expected_schedule=staged_sched,
                    expected_custodian_seal=staged_seal,
                    expected_custodian_id=self.custodian_id,
                    expected_synthetic_hmac_key=self.hmac_key,
                    parent_mtz_bytes=self.parent_bytes,
                    common_analysis_derivative_bytes=self.deriv_bytes,
                    hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                    starting_model_bytes=self.starting_model_bytes,
                    allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                    plan_receipt=self.plan_receipt,
                    transformation_manifest=self.transformation_manifest,
                )

    def test_task2557_comparative_packet_audit_binds_source_metadata_views_and_readout_contract_identity(
        self,
    ) -> None:
        """Task 2557 / 2688 (#1520, #1433): bind canonical validated source packet, metadata envelope, public_selection_views, and readout_contract into comparative packet audit receipt and enforce numeric/output-digest secret rejection."""
        import traceback as _traceback

        from phenix_stage2_selector import (
            CANDIDATE_METRIC_NAMES,
            EXPECTED_METRIC_UNITS,
            redact_candidate_for_selection,
            redact_starting_geometry_for_selection,
            validate_readout_contract,
        )

        fx = self._build_complete_valid_fixture()
        deriv_sha = hashlib.sha256(self.deriv_bytes).hexdigest()
        model_sha = hashlib.sha256(self.starting_model_bytes).hexdigest()
        lig_bytes = self.restraint_bytes_by_id["LIG1"]
        lig_sha = hashlib.sha256(lig_bytes).hexdigest()
        work_domain_sha = fx["seal"]["hkl_set_digests"][
            "retained_work_hkls_sha256"
        ]

        valid_bytes_map = {
            "inputs/common_analysis_derivative.mtz": self.deriv_bytes,
            "inputs/starting_model.pdb": self.starting_model_bytes,
            "restraints/LIG1.cif": lig_bytes,
        }
        base_packet_no_views = {
            "schema": RSLEEP_COMPARATIVE_PACKET_SCHEMA,
            "packet_id": "pkt_anon_t01_1a_2557",
            "target_id": self.target_id,
            "trajectory_id": "traj_1a_clean",
            "arm_id": "1a",
            "track_id": "clean_null",
            "session_id": None,
            "artifacts": [
                {
                    "role": "common_analysis_derivative",
                    "relpath": "inputs/common_analysis_derivative.mtz",
                    "sha256": deriv_sha,
                    "byte_length": len(self.deriv_bytes),
                },
                {
                    "role": "starting_model",
                    "relpath": "inputs/starting_model.pdb",
                    "sha256": model_sha,
                    "byte_length": len(self.starting_model_bytes),
                },
                {
                    "role": "allowed_restraint",
                    "restraint_id": "LIG1",
                    "relpath": "restraints/LIG1.cif",
                    "sha256": lig_sha,
                    "byte_length": len(lig_bytes),
                },
            ],
            "packet_metadata": {
                "tier_id": "T2",
                "anonymized_bundle_version": "v1",
            },
        }

        def _audit(
            pkt_in: bytes | Mapping[str, Any],
            *,
            contract: Mapping[str, Any] | None = None,
            seal_override: Mapping[str, Any] | None = None,
            hmac_key_override: bytes | None = None,
        ) -> dict[str, Any]:
            return audit_rsleep_comparative_packet(
                pkt_in,
                artifact_bytes_by_relpath=valid_bytes_map,
                custodian_seal=(
                    fx["seal"] if seal_override is None else seal_override
                ),
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=(
                    self.hmac_key
                    if hmac_key_override is None
                    else hmac_key_override
                ),
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
                readout_contract=contract,
            )

        readout_contract_v1 = {
            name: {
                "producer_id": "stage2_selector_producer_v1",
                "readout_id": f"readout_{name}",
                "unit": EXPECTED_METRIC_UNITS[name],
                "source_receipt_id": "stage2_receipt_v1",
            }
            for name in CANDIDATE_METRIC_NAMES
        }
        normalized_contract_v1 = validate_readout_contract(readout_contract_v1)

        # 1. No-views branch: deterministic, equivalent JSON/Mapping identical,
        #    distinguishes omitted vs. explicit empty public_selection_views by complete
        #    source hash (comparative_packet_sha256 = canonical_json_sha256(doc)), and
        #    accepts an independently supplied valid unused readout_contract while recording
        #    null/not-applicable contract binding.
        no_views_audit_1 = _audit(base_packet_no_views)
        no_views_audit_2 = _audit(canonical_json_bytes(base_packet_no_views))
        no_views_pretty_bytes = json.dumps(
            base_packet_no_views, indent=2, sort_keys=False
        ).encode("utf-8")
        no_views_audit_3 = _audit(no_views_pretty_bytes)
        no_views_with_unused_contract = _audit(
            base_packet_no_views, contract=readout_contract_v1
        )

        self.assertEqual(no_views_audit_1, no_views_audit_2)
        self.assertEqual(no_views_audit_1, no_views_audit_3)
        self.assertEqual(no_views_audit_1, no_views_with_unused_contract)
        self.assertIs(no_views_audit_1["packet_metadata_present"], True)
        self.assertEqual(
            no_views_audit_1["packet_metadata"],
            {"tier_id": "T2", "anonymized_bundle_version": "v1"},
        )
        self.assertEqual(
            no_views_audit_1["packet_metadata_sha256"],
            canonical_json_sha256(
                {"packet_metadata": base_packet_no_views["packet_metadata"]}
            ),
        )
        self.assertEqual(
            no_views_audit_1["validated_public_selection_views_count"], 0
        )
        self.assertEqual(
            no_views_audit_1["validated_public_selection_views"], []
        )
        self.assertEqual(
            no_views_audit_1["public_selection_views_sha256"],
            canonical_json_sha256({"public_selection_views": []}),
        )
        self.assertIs(no_views_audit_1["readout_contract_applicable"], False)
        self.assertEqual(
            no_views_audit_1["readout_contract_status"],
            "not_applicable_no_public_selection_views",
        )
        self.assertIsNone(no_views_audit_1["validated_readout_contract"])
        self.assertIsNone(no_views_audit_1["readout_contract_sha256"])
        self.assertEqual(
            no_views_audit_1["comparative_packet_sha256"],
            canonical_json_sha256(base_packet_no_views),
        )

        pkt_explicit_empty_views = copy.deepcopy(base_packet_no_views)
        pkt_explicit_empty_views["public_selection_views"] = []
        no_views_audit_empty_list = _audit(pkt_explicit_empty_views)
        no_views_audit_empty_list_with_contract = _audit(
            pkt_explicit_empty_views, contract=readout_contract_v1
        )
        self.assertEqual(
            no_views_audit_empty_list,
            no_views_audit_empty_list_with_contract,
        )
        self.assertEqual(
            no_views_audit_empty_list["validated_public_selection_views"], []
        )
        self.assertIs(
            no_views_audit_empty_list["readout_contract_applicable"], False
        )
        self.assertIsNone(
            no_views_audit_empty_list["validated_readout_contract"]
        )
        self.assertIsNone(
            no_views_audit_empty_list["readout_contract_sha256"]
        )
        self.assertEqual(
            no_views_audit_empty_list["comparative_packet_sha256"],
            canonical_json_sha256(pkt_explicit_empty_views),
        )
        self.assertNotEqual(
            no_views_audit_empty_list["comparative_packet_sha256"],
            no_views_audit_1["comparative_packet_sha256"],
        )
        self.assertNotEqual(
            no_views_audit_empty_list["comparative_packet_audit_sha256"],
            no_views_audit_1["comparative_packet_audit_sha256"],
        )

        # Invalid readout_contract is still rejected even when public_selection_views is absent/empty
        with self.assertRaisesRegex(
            ValueError, r"readout_contract contains unknown metric keys"
        ):
            _audit(base_packet_no_views, contract={"unknown_metric": {}})

        # 2. Complete source hash preserves artifact ordering, omitted optional fields,
        #    negative zero (-0.0 vs 0.0), and the full strict-JSON packet_metadata domain
        #    (Mapping, None, list, str, int, float).
        pkt_reordered_artifacts = copy.deepcopy(base_packet_no_views)
        pkt_reordered_artifacts["artifacts"] = [
            base_packet_no_views["artifacts"][1],
            base_packet_no_views["artifacts"][0],
            base_packet_no_views["artifacts"][2],
        ]
        audit_reordered = _audit(pkt_reordered_artifacts)
        self.assertEqual(
            audit_reordered["verified_artifacts"],
            no_views_audit_1["verified_artifacts"],
        )
        self.assertEqual(
            audit_reordered["comparative_packet_sha256"],
            canonical_json_sha256(pkt_reordered_artifacts),
        )
        self.assertNotEqual(
            audit_reordered["comparative_packet_sha256"],
            no_views_audit_1["comparative_packet_sha256"],
        )
        self.assertNotEqual(
            audit_reordered["comparative_packet_audit_sha256"],
            no_views_audit_1["comparative_packet_audit_sha256"],
        )

        pkt_omitted_session = copy.deepcopy(base_packet_no_views)
        del pkt_omitted_session["session_id"]
        audit_omitted_session = _audit(pkt_omitted_session)
        self.assertIsNone(audit_omitted_session["session_id"])
        self.assertEqual(
            audit_omitted_session["comparative_packet_sha256"],
            canonical_json_sha256(pkt_omitted_session),
        )
        self.assertNotEqual(
            audit_omitted_session["comparative_packet_sha256"],
            no_views_audit_1["comparative_packet_sha256"],
        )
        self.assertNotEqual(
            audit_omitted_session["comparative_packet_audit_sha256"],
            no_views_audit_1["comparative_packet_audit_sha256"],
        )

        pkt_omitted_meta = copy.deepcopy(base_packet_no_views)
        del pkt_omitted_meta["packet_metadata"]
        audit_omitted_meta = _audit(pkt_omitted_meta)
        self.assertIs(audit_omitted_meta["packet_metadata_present"], False)
        self.assertIsNone(audit_omitted_meta["packet_metadata"])
        self.assertIsNone(audit_omitted_meta["packet_metadata_sha256"])
        self.assertEqual(
            audit_omitted_meta["comparative_packet_sha256"],
            canonical_json_sha256(pkt_omitted_meta),
        )
        self.assertNotEqual(
            audit_omitted_meta["comparative_packet_sha256"],
            no_views_audit_1["comparative_packet_sha256"],
        )

        pkt_meta_v2 = copy.deepcopy(base_packet_no_views)
        pkt_meta_v2["packet_metadata"]["anonymized_bundle_version"] = "v2"
        audit_meta_v2 = _audit(pkt_meta_v2)
        self.assertEqual(
            audit_meta_v2["packet_metadata"],
            {"tier_id": "T2", "anonymized_bundle_version": "v2"},
        )
        self.assertEqual(
            audit_meta_v2["packet_metadata_sha256"],
            canonical_json_sha256(
                {"packet_metadata": pkt_meta_v2["packet_metadata"]}
            ),
        )
        self.assertNotEqual(
            audit_meta_v2["packet_metadata_sha256"],
            no_views_audit_1["packet_metadata_sha256"],
        )
        self.assertNotEqual(
            audit_meta_v2["comparative_packet_sha256"],
            no_views_audit_1["comparative_packet_sha256"],
        )
        self.assertNotEqual(
            audit_meta_v2["comparative_packet_audit_sha256"],
            no_views_audit_1["comparative_packet_audit_sha256"],
        )

        # Strict-JSON packet_metadata domain positives (null, list, string, int, float)
        for meta_label, meta_val in (
            ("null_meta", None),
            ("list_meta", ["tag_a", 7, {"nested": True}]),
            ("string_meta", "safe_metadata_string_v1"),
            ("int_meta", 42),
            ("float_meta", 3.125),
        ):
            with self.subTest(packet_metadata_domain=meta_label):
                meta_pkt = copy.deepcopy(base_packet_no_views)
                meta_pkt["packet_metadata"] = meta_val  # type: ignore[assignment]
                audit_meta_map = _audit(meta_pkt)
                audit_meta_json = _audit(canonical_json_bytes(meta_pkt))
                self.assertEqual(audit_meta_map, audit_meta_json)
                self.assertIs(audit_meta_map["packet_metadata_present"], True)
                self.assertEqual(audit_meta_map["packet_metadata"], meta_val)
                self.assertEqual(
                    audit_meta_map["packet_metadata_sha256"],
                    canonical_json_sha256({"packet_metadata": meta_val}),
                )
                self.assertEqual(
                    audit_meta_map["comparative_packet_sha256"],
                    canonical_json_sha256(meta_pkt),
                )
                if meta_val is None:
                    self.assertNotEqual(
                        audit_meta_map["comparative_packet_sha256"],
                        audit_omitted_meta["comparative_packet_sha256"],
                    )
                    self.assertNotEqual(
                        audit_meta_map["comparative_packet_audit_sha256"],
                        audit_omitted_meta["comparative_packet_audit_sha256"],
                    )

        # Retained negative-zero (-0.0) vs positive-zero (0.0) source identity
        pkt_neg_zero = copy.deepcopy(base_packet_no_views)
        pkt_neg_zero["packet_metadata"] = {"zero_offset": -0.0}
        pkt_pos_zero = copy.deepcopy(base_packet_no_views)
        pkt_pos_zero["packet_metadata"] = {"zero_offset": 0.0}
        audit_neg_zero_map = _audit(pkt_neg_zero)
        audit_neg_zero_json = _audit(canonical_json_bytes(pkt_neg_zero))
        audit_pos_zero = _audit(pkt_pos_zero)
        self.assertEqual(audit_neg_zero_map, audit_neg_zero_json)
        self.assertEqual(
            audit_neg_zero_map["comparative_packet_sha256"],
            canonical_json_sha256(pkt_neg_zero),
        )
        self.assertEqual(
            audit_pos_zero["comparative_packet_sha256"],
            canonical_json_sha256(pkt_pos_zero),
        )
        self.assertNotEqual(
            audit_neg_zero_map["packet_metadata_sha256"],
            audit_pos_zero["packet_metadata_sha256"],
        )
        self.assertNotEqual(
            audit_neg_zero_map["comparative_packet_sha256"],
            audit_pos_zero["comparative_packet_sha256"],
        )
        self.assertNotEqual(
            audit_neg_zero_map["comparative_packet_audit_sha256"],
            audit_pos_zero["comparative_packet_audit_sha256"],
        )

        # 3. Supplied public_selection_views and independent readout_contract pins reconstruct
        #    validated_public_selection_views and validated_readout_contract exactly, and
        #    PRIMARY2555 counterexample (candidate r_work 0.195 -> 0.196) changes audit identity.
        def _make_start_view(
            contract: Mapping[str, Any], *, bond_rmsz: float = 0.6
        ) -> dict[str, Any]:
            priv_start = {
                "subject_id": "subj_anon_t01",
                "target_id": self.target_id,
                "work_reflection_domain_sha256": work_domain_sha,
                "start_model_sha256": model_sha,
                "metrics": {
                    name: {
                        "value": val,
                        "input_subject_sha256": model_sha,
                        **contract[name],
                    }
                    for name, val in {
                        "bond_rmsz": bond_rmsz,
                        "angle_rmsz": 0.8,
                        "clashscore": 6.0,
                        "rama_out_percent": 0.2,
                    }.items()
                },
            }
            return redact_starting_geometry_for_selection(
                priv_start, readout_contract=contract
            )["public_view"]

        cand_model_sha = hashlib.sha256(b"cand_model_move_01_2557").hexdigest()

        def _make_cand_view(
            contract: Mapping[str, Any], *, r_work: float = 0.195
        ) -> dict[str, Any]:
            priv_cand = {
                "move_id": "move_01",
                "move_index": 1,
                "status": "COMPLETED_COMMENSURABLE",
                "subject_id": "subj_anon_t01",
                "target_id": self.target_id,
                "work_reflection_domain_sha256": work_domain_sha,
                "candidate_model_sha256": cand_model_sha,
                "metrics": {
                    name: {
                        "value": val,
                        "input_subject_sha256": cand_model_sha,
                        **contract[name],
                    }
                    for name, val in {
                        "r_work": r_work,
                        "llg_work": 1250.0,
                        "molprobity_score": 1.45,
                        "bond_rmsz": 0.58,
                        "angle_rmsz": 0.78,
                        "clashscore": 5.5,
                        "rama_out_percent": 0.1,
                    }.items()
                },
            }
            return redact_candidate_for_selection(
                priv_cand, readout_contract=contract
            )["public_view"]

        start_view_v1 = _make_start_view(readout_contract_v1, bond_rmsz=0.6)
        cand_view_0195 = _make_cand_view(readout_contract_v1, r_work=0.195)
        cand_view_0196 = _make_cand_view(readout_contract_v1, r_work=0.196)

        pkt_0195 = copy.deepcopy(base_packet_no_views)
        pkt_0195["public_selection_views"] = [start_view_v1, cand_view_0195]
        pkt_0196 = copy.deepcopy(base_packet_no_views)
        pkt_0196["public_selection_views"] = [start_view_v1, cand_view_0196]

        audit_0195_map = _audit(pkt_0195, contract=readout_contract_v1)
        audit_0195_json = _audit(
            canonical_json_bytes(pkt_0195), contract=readout_contract_v1
        )
        self.assertEqual(audit_0195_map, audit_0195_json)

        self.assertEqual(
            audit_0195_map["validated_public_selection_views_count"], 2
        )
        self.assertEqual(
            audit_0195_map["validated_public_selection_views"],
            [start_view_v1, cand_view_0195],
        )
        self.assertEqual(
            audit_0195_map["public_selection_views_sha256"],
            canonical_json_sha256(
                {"public_selection_views": [start_view_v1, cand_view_0195]}
            ),
        )
        self.assertIs(audit_0195_map["readout_contract_applicable"], True)
        self.assertEqual(
            audit_0195_map["readout_contract_status"],
            "bound_for_public_selection_views",
        )
        self.assertEqual(
            audit_0195_map["validated_readout_contract"],
            normalized_contract_v1,
        )
        self.assertEqual(
            audit_0195_map["readout_contract_sha256"],
            canonical_json_sha256(normalized_contract_v1),
        )
        self.assertEqual(
            audit_0195_map["comparative_packet_sha256"],
            canonical_json_sha256(pkt_0195),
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
            self.assertIs(audit_0195_map[false_flag], False)
        self.assertIsNone(audit_0195_map["selected_identifier"])

        audit_0196 = _audit(pkt_0196, contract=readout_contract_v1)
        self.assertEqual(
            audit_0196["validated_public_selection_views"],
            [start_view_v1, cand_view_0196],
        )
        self.assertNotEqual(
            audit_0196["public_selection_views_sha256"],
            audit_0195_map["public_selection_views_sha256"],
        )
        self.assertNotEqual(
            audit_0196["comparative_packet_sha256"],
            audit_0195_map["comparative_packet_sha256"],
        )
        self.assertNotEqual(
            audit_0196["comparative_packet_audit_sha256"],
            audit_0195_map["comparative_packet_audit_sha256"],
        )

        # Also verify starting_geometry_v1 metric change (bond_rmsz 0.6 -> 0.61) changes identity
        start_view_061 = _make_start_view(readout_contract_v1, bond_rmsz=0.61)
        pkt_start_061 = copy.deepcopy(base_packet_no_views)
        pkt_start_061["public_selection_views"] = [
            start_view_061,
            cand_view_0195,
        ]
        audit_start_061 = _audit(pkt_start_061, contract=readout_contract_v1)
        self.assertNotEqual(
            audit_start_061["public_selection_views_sha256"],
            audit_0195_map["public_selection_views_sha256"],
        )
        self.assertNotEqual(
            audit_start_061["comparative_packet_sha256"],
            audit_0195_map["comparative_packet_sha256"],
        )
        self.assertNotEqual(
            audit_start_061["comparative_packet_audit_sha256"],
            audit_0195_map["comparative_packet_audit_sha256"],
        )

        # 4. Changed independent readout_contract with correspondingly valid view metadata changes
        #    readout_contract_sha256, public_selection_views_sha256, comparative_packet_sha256,
        #    and comparative_packet_audit_sha256.
        readout_contract_v2 = {
            name: {
                "producer_id": "stage2_selector_producer_v2",
                "readout_id": f"readout_{name}_v2",
                "unit": EXPECTED_METRIC_UNITS[name],
                "source_receipt_id": "stage2_receipt_v2",
            }
            for name in CANDIDATE_METRIC_NAMES
        }
        normalized_contract_v2 = validate_readout_contract(readout_contract_v2)
        start_view_v2 = _make_start_view(readout_contract_v2, bond_rmsz=0.6)
        cand_view_v2 = _make_cand_view(readout_contract_v2, r_work=0.195)
        pkt_contract_v2 = copy.deepcopy(base_packet_no_views)
        pkt_contract_v2["public_selection_views"] = [
            start_view_v2,
            cand_view_v2,
        ]
        audit_contract_v2 = _audit(
            pkt_contract_v2, contract=readout_contract_v2
        )
        self.assertEqual(
            audit_contract_v2["validated_readout_contract"],
            normalized_contract_v2,
        )
        self.assertEqual(
            audit_contract_v2["readout_contract_sha256"],
            canonical_json_sha256(normalized_contract_v2),
        )
        self.assertNotEqual(
            audit_contract_v2["readout_contract_sha256"],
            audit_0195_map["readout_contract_sha256"],
        )
        self.assertNotEqual(
            audit_contract_v2["public_selection_views_sha256"],
            audit_0195_map["public_selection_views_sha256"],
        )
        self.assertNotEqual(
            audit_contract_v2["comparative_packet_sha256"],
            audit_0195_map["comparative_packet_sha256"],
        )
        self.assertNotEqual(
            audit_contract_v2["comparative_packet_audit_sha256"],
            audit_0195_map["comparative_packet_audit_sha256"],
        )

        # 5. Missing, inconsistent, or secret-bearing readout_contract rejects without echoing secrets.
        with self.assertRaisesRegex(
            ValueError,
            r"readout_contract is an unresolved implementation-policy slot",
        ):
            _audit(pkt_0195, contract=None)
        with self.assertRaisesRegex(
            ValueError, r"Readout contract mismatch"
        ):
            _audit(pkt_0195, contract=readout_contract_v2)

        secret_contract = copy.deepcopy(readout_contract_v1)
        secret_contract["r_work"]["producer_id"] = self.hmac_key.decode("utf-8")
        try:
            _audit(pkt_0195, contract=secret_contract)
        except ValueError as exc:
            self.assertIsNotNone(exc.__traceback__)
            sec_contract_tb = "".join(
                _traceback.format_exception(
                    type(exc), exc, exc.__traceback__
                )
            )
            self.assertIn(
                "r_sleep_score_and_holdout_redaction violation at readout_contract.r_work.producer_id",
                str(exc),
            )
            self.assertIsNone(exc.__cause__)
            self.assertIsNone(exc.__context__)
            for tok in (
                self.hmac_key.decode("utf-8"),
                self.hmac_key.hex(),
                base64.b64encode(self.hmac_key).decode("ascii").rstrip("="),
            ):
                self.assertNotIn(tok, str(exc))
                self.assertNotIn(tok, sec_contract_tb)
        else:
            self.fail(
                "Expected ValueError from audit_rsleep_comparative_packet"
            )

        # 6. PRIMARY2685 (#1433): Owned 32-byte all-decimal synthetic HMAC key carried as numeric
        #    packet_metadata.note (with genuinely signed Custodian seal): clean ordinary numeric
        #    control passes, while malicious Mapping and JSON byte packets reject with constant
        #    no-content ValueError and no secret echo in error/cause/traceback.
        owned_decimal_key_str = "73918264501928374650918273645192"
        owned_decimal_key_bytes = owned_decimal_key_str.encode("ascii")
        owned_decimal_key_int = int(owned_decimal_key_str)
        owned_decimal_key_b64 = base64.b64encode(
            owned_decimal_key_bytes
        ).decode("ascii")

        decimal_key_seal = build_rsleep_custodian_seal(
            seal_id="seal_decimal_key_2688",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_decimal_key_2688",
            synthetic_hmac_key=owned_decimal_key_bytes,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )

        clean_numeric_pkt = copy.deepcopy(base_packet_no_views)
        clean_numeric_pkt["packet_metadata"] = {"note": 987654321}
        clean_numeric_audit = _audit(
            clean_numeric_pkt,
            seal_override=decimal_key_seal,
            hmac_key_override=owned_decimal_key_bytes,
        )
        self.assertEqual(
            clean_numeric_audit["packet_metadata"], {"note": 987654321}
        )

        malicious_numeric_pkt = copy.deepcopy(base_packet_no_views)
        malicious_numeric_pkt["packet_metadata"] = {
            "note": owned_decimal_key_int
        }
        for entry_mode, pkt_input in (
            ("mapping", malicious_numeric_pkt),
            ("json_bytes", canonical_json_bytes(malicious_numeric_pkt)),
        ):
            with self.subTest(numeric_key_leak_mode=entry_mode):
                try:
                    _audit(
                        pkt_input,
                        seal_override=decimal_key_seal,
                        hmac_key_override=owned_decimal_key_bytes,
                    )
                except ValueError as exc:
                    self.assertIsNotNone(exc.__traceback__)
                    formatted_num_tb = "".join(
                        _traceback.format_exception(
                            type(exc), exc, exc.__traceback__
                        )
                    )
                    self.assertEqual(
                        str(exc),
                        "r_sleep_score_and_holdout_redaction violation at "
                        "packet.packet_metadata.note: numeric value exposes "
                        "sealed seed/holdout/parent/control digest or "
                        "Custodian HMAC secret.",
                    )
                    self.assertIsNone(exc.__cause__)
                    self.assertIsNone(exc.__context__)
                    self.assertTrue(exc.__suppress_context__)
                    for bad_tok in (
                        owned_decimal_key_str,
                        owned_decimal_key_bytes.hex(),
                        owned_decimal_key_b64,
                        owned_decimal_key_b64.rstrip("="),
                    ):
                        self.assertNotIn(bad_tok, str(exc))
                        self.assertNotIn(bad_tok, formatted_num_tb)
                else:
                    self.fail(
                        "Expected ValueError from audit_rsleep_comparative_packet"
                    )

        # 7. PRIMARY2713 / 2708 (#1433 / GET2714): Synthetic HMAC key chosen equal to
        #    canonical valid packet SHA-256 ASCII (with genuinely signed Custodian seal):
        #    key is absent from input packet and artifacts, clean control packet passes,
        #    and target packet is rejected by whole-receipt output scan with constant
        #    no-content ValueError and no secret echo.
        chosen_pkt_sha_str = canonical_json_sha256(base_packet_no_views)
        chosen_digest_key_bytes = chosen_pkt_sha_str.encode("ascii")
        chosen_digest_key_b64 = base64.b64encode(
            chosen_digest_key_bytes
        ).decode("ascii")

        self.assertNotIn(
            chosen_digest_key_bytes,
            canonical_json_bytes(base_packet_no_views),
        )
        self.assertNotIn(chosen_digest_key_bytes, self.deriv_bytes)
        self.assertNotIn(chosen_digest_key_bytes, self.starting_model_bytes)
        self.assertNotIn(chosen_digest_key_bytes, lig_bytes)

        digest_key_seal = build_rsleep_custodian_seal(
            seal_id="seal_digest_key_2688",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_digest_key_2688",
            synthetic_hmac_key=chosen_digest_key_bytes,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=self.starting_model_bytes,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )

        clean_other_pkt = copy.deepcopy(base_packet_no_views)
        clean_other_pkt["packet_id"] = "pkt_anon_t01_1a_2557_other_control"
        self.assertNotEqual(
            canonical_json_sha256(clean_other_pkt), chosen_pkt_sha_str
        )
        clean_other_audit = _audit(
            clean_other_pkt,
            seal_override=digest_key_seal,
            hmac_key_override=chosen_digest_key_bytes,
        )
        self.assertEqual(
            clean_other_audit["comparative_packet_sha256"],
            canonical_json_sha256(clean_other_pkt),
        )

        for entry_mode, pkt_input in (
            ("mapping", base_packet_no_views),
            ("json_bytes", canonical_json_bytes(base_packet_no_views)),
        ):
            with self.subTest(computed_digest_key_mode=entry_mode):
                try:
                    _audit(
                        pkt_input,
                        seal_override=digest_key_seal,
                        hmac_key_override=chosen_digest_key_bytes,
                    )
                except ValueError as exc:
                    self.assertIsNotNone(exc.__traceback__)
                    formatted_dig_tb = "".join(
                        _traceback.format_exception(
                            type(exc), exc, exc.__traceback__
                        )
                    )
                    self.assertEqual(
                        str(exc),
                        "r_sleep_score_and_holdout_redaction violation in "
                        "comparative packet audit receipt: receipt output exposes "
                        "sealed seed/holdout/parent/control digest or Custodian "
                        "HMAC secret.",
                    )
                    self.assertIsNone(exc.__cause__)
                    self.assertIsNone(exc.__context__)
                    self.assertTrue(exc.__suppress_context__)
                    for bad_tok in (
                        chosen_pkt_sha_str,
                        chosen_digest_key_bytes.hex(),
                        chosen_digest_key_b64,
                        chosen_digest_key_b64.rstrip("="),
                    ):
                        self.assertNotIn(bad_tok, str(exc))
                        self.assertNotIn(bad_tok, formatted_dig_tb)
                else:
                    self.fail(
                        "Expected ValueError from audit_rsleep_comparative_packet"
                    )

    def _assert_task2912_cif_identifying_tag_masking_regressions(
        self,
        *,
        fx: Mapping[str, Any],
        valid_packet: Mapping[str, Any],
        valid_bytes_map: Mapping[str, bytes],
    ) -> None:
        """Task 2912 (#1433): verify CIF identifying-tag masking across newline, inline loop, same-line pairs, save frames, and safe quoted/comment values."""

        def _build_restraint_bundle(
            case_id: str,
            restraint_bytes: bytes,
        ) -> tuple[dict[str, Any], dict[str, Any], dict[str, bytes]]:
            parsed_cif = gemmi.cif.read_string(restraint_bytes.decode("utf-8"))
            self.assertGreater(len(parsed_cif), 0)
            r_sha = hashlib.sha256(restraint_bytes).hexdigest()
            r_len = len(restraint_bytes)
            r_specs = [
                {
                    "restraint_id": "LIG1",
                    "relpath": "restraints/LIG1.cif",
                    "sha256": r_sha,
                    "byte_length": r_len,
                }
            ]
            r_map = {"LIG1": restraint_bytes}
            rebuilt_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_2912_{case_id}",
                target_id=self.target_id,
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_2912_{case_id}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                comparative_schedule=fx["schedule"],
                allowed_restraints=r_specs,
                allowed_restraint_bytes_by_id=r_map,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
            verified_rebuilt = verify_rsleep_custodian_seal(
                rebuilt_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=r_map,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
            self.assertEqual(verified_rebuilt, rebuilt_seal)
            pkt = copy.deepcopy(dict(valid_packet))
            pkt["artifacts"][2]["sha256"] = r_sha
            pkt["artifacts"][2]["byte_length"] = r_len
            b_map = dict(valid_bytes_map)
            b_map["restraints/LIG1.cif"] = restraint_bytes
            return rebuilt_seal, pkt, b_map

        positive_restraint_cases: tuple[tuple[str, bytes], ...] = (
            (
                "clean_cif_control",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b"_audit.test neutral\n"
                ),
            ),
            (
                "safe_single_quoted_value",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b"_audit.test '_citation_author.name'\n"
                ),
            ),
            (
                "safe_double_quoted_value",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b'_audit.test "_entry.id"\n'
                ),
            ),
            (
                "safe_loop_quoted_values_and_comments",
                (
                    b"data_comp_LIG\n"
                    b"# _citation_author.name omitted in anonymized restraint\n"
                    b"_chem_comp_atom.comp_id LIG # inline comment mentioning _entry.id\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b"loop_\n"
                    b"_audit.redacted_field\n"
                    b"'_citation_author.name'\n"
                    b'"_struct.title"\n'
                ),
            ),
            (
                "safe_semicolon_multiline_value",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b"_audit.note\n"
                    b";_citation_author.name was stripped for blinding\n"
                    b"_entry.id was stripped for blinding\n"
                    b";\n"
                ),
            ),
        )
        for pos_case_id, pos_cif_bytes in positive_restraint_cases:
            pos_seal, pos_pkt, pos_b_map = _build_restraint_bundle(
                pos_case_id, pos_cif_bytes
            )
            for entry_mode, pkt_input in (
                ("mapping", pos_pkt),
                ("json_bytes", canonical_json_bytes(pos_pkt)),
            ):
                with self.subTest(
                    cif_positive_case=pos_case_id, entry_mode=entry_mode
                ):
                    res = audit_rsleep_comparative_packet(
                        pkt_input,
                        artifact_bytes_by_relpath=pos_b_map,
                        custodian_seal=pos_seal,
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=self.hmac_key,
                        expected_schedule=fx["schedule"],
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=self.starting_model_bytes,
                        allowed_restraint_bytes_by_id={"LIG1": pos_cif_bytes},
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                        forbidden_pdb_accessions=("1SAR", "2VXN"),
                    )
                    self.assertTrue(
                        res["redaction_obligations"][
                            "standard_r_free_score_redaction"
                        ]["passed"]
                    )
                    self.assertTrue(
                        res["redaction_obligations"][
                            "r_sleep_score_and_holdout_redaction"
                        ]["passed"]
                    )
                    self.assertTrue(
                        res["redaction_obligations"][
                            "identifying_pdb_and_header_masking"
                        ]["passed"]
                    )
                    self.assertEqual(
                        res["unsupported_raw_byte_masking_status"],
                        "unassessed_not_proven_from_hashes",
                    )

        negative_restraint_cases: tuple[tuple[str, bytes, str], ...] = (
            (
                "newline_forbidden_tag",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b"_citation_author.name 'Smith, A.'\n"
                ),
                r"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\].*_citation_author\.name",
            ),
            (
                "inline_loop_forbidden_tag",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b"loop_ _citation_author.name\n"
                    b"'Smith, A.'\n"
                ),
                r"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\].*_citation_author\.name",
            ),
            (
                "multi_tag_inline_loop_forbidden_tag",
                (
                    b"data_comp_LIG\n"
                    b"loop_ _chem_comp_atom.comp_id _citation_author.name\n"
                    b"LIG 'Smith, A.'\n"
                ),
                r"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\].*_citation_author\.name",
            ),
            (
                "same_line_multiple_tag_value_pairs",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b"_audit.test neutral _citation_author.name 'Smith, A.'\n"
                ),
                r"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\].*_citation_author\.name",
            ),
            (
                "same_line_pair_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG _entry.id ANON_ENTRY\n"
                ),
                r"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\].*_entry\.id",
            ),
            (
                "save_frame_inline_forbidden_tag",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"save_subframe _citation_author.name 'Smith, A.' save_\n"
                ),
                r"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\].*_citation_author\.name",
            ),
            (
                "data_block_accession_with_inline_pair",
                (b"data_1ABC _chem_comp_atom.comp_id LIG\n"),
                r"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\].*1ABC",
            ),
            (
                "inline_loop_uppercase_forbidden_tag",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b"LOOP_ _CITATION_AUTHOR.NAME\n"
                    b"'Smith, A.'\n"
                ),
                r"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\] \('restraints/LIG1\.cif'\) line 4: unmasked mmCIF identifying category/tag \('_CITATION_AUTHOR\.NAME'\)",
            ),
            (
                "inline_loop_mixed_case_forbidden_tag",
                (
                    b"data_comp_LIG\n"
                    b"loop_ _chem_comp_atom.comp_id _Citation_Author.Name\n"
                    b"LIG 'Smith, A.'\n"
                ),
                r"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\] \('restraints/LIG1\.cif'\) line 2: unmasked mmCIF identifying category/tag \('_Citation_Author\.Name'\)",
            ),
            (
                "same_line_pair_uppercase_forbidden_tag",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b"_audit.test neutral _CITATION_AUTHOR.name 'Smith, A.'\n"
                ),
                r"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\] \('restraints/LIG1\.cif'\) line 4: unmasked mmCIF identifying category/tag \('_CITATION_AUTHOR\.name'\)",
            ),
            (
                "same_line_pair_mixed_case_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG _Entry.Id ANON_ENTRY\n"
                ),
                r"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\] \('restraints/LIG1\.cif'\) line 2: unmasked mmCIF identifying category/tag \('_Entry\.Id'\)",
            ),
        )
        for neg_case_id, neg_cif_bytes, expected_err_re in negative_restraint_cases:
            neg_seal, neg_pkt, neg_b_map = _build_restraint_bundle(
                neg_case_id, neg_cif_bytes
            )
            for entry_mode, pkt_input in (
                ("mapping", neg_pkt),
                ("json_bytes", canonical_json_bytes(neg_pkt)),
            ):
                with self.subTest(
                    cif_negative_case=neg_case_id, entry_mode=entry_mode
                ):
                    with self.assertRaisesRegex(ValueError, expected_err_re):
                        audit_rsleep_comparative_packet(
                            pkt_input,
                            artifact_bytes_by_relpath=neg_b_map,
                            custodian_seal=neg_seal,
                            expected_custodian_id=self.custodian_id,
                            expected_synthetic_hmac_key=self.hmac_key,
                            expected_schedule=fx["schedule"],
                            parent_mtz_bytes=self.parent_bytes,
                            common_analysis_derivative_bytes=self.deriv_bytes,
                            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                            starting_model_bytes=self.starting_model_bytes,
                            allowed_restraint_bytes_by_id={
                                "LIG1": neg_cif_bytes
                            },
                            plan_receipt=self.plan_receipt,
                            transformation_manifest=self.transformation_manifest,
                            forbidden_pdb_accessions=("1SAR", "2VXN"),
                        )

        # Also verify mmCIF starting_model positive (inline loop_ _atom_site.*) and negative (inline identifying tag)
        clean_mmcif_model = (
            b"data_anon_model\n"
            b"loop_ _atom_site.group_PDB _atom_site.id _atom_site.type_symbol "
            b"_atom_site.Cartn_x _atom_site.Cartn_y _atom_site.Cartn_z\n"
            b"ATOM 1 N 10.000 11.000 12.000\n"
        )
        self.assertGreater(
            len(gemmi.cif.read_string(clean_mmcif_model.decode("utf-8"))), 0
        )
        clean_mmcif_seal = build_rsleep_custodian_seal(
            seal_id="seal_2912_mmcif_model_clean",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_2912_mmcif_model_clean",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=clean_mmcif_model,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        clean_mmcif_pkt = copy.deepcopy(dict(valid_packet))
        clean_mmcif_pkt["artifacts"][1]["relpath"] = "inputs/starting_model.cif"
        clean_mmcif_pkt["artifacts"][1]["sha256"] = hashlib.sha256(
            clean_mmcif_model
        ).hexdigest()
        clean_mmcif_pkt["artifacts"][1]["byte_length"] = len(clean_mmcif_model)
        clean_mmcif_map = {
            "inputs/common_analysis_derivative.mtz": self.deriv_bytes,
            "inputs/starting_model.cif": clean_mmcif_model,
            "restraints/LIG1.cif": self.restraint_bytes_by_id["LIG1"],
        }
        mmcif_pos_res = audit_rsleep_comparative_packet(
            clean_mmcif_pkt,
            artifact_bytes_by_relpath=clean_mmcif_map,
            custodian_seal=clean_mmcif_seal,
            expected_custodian_id=self.custodian_id,
            expected_synthetic_hmac_key=self.hmac_key,
            expected_schedule=fx["schedule"],
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=clean_mmcif_model,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        self.assertTrue(
            mmcif_pos_res["redaction_obligations"][
                "identifying_pdb_and_header_masking"
            ]["passed"]
        )

        bad_mmcif_model = (
            clean_mmcif_model
            + b"loop_ _citation_author.name\n"
            + b"'Smith, A.'\n"
        )
        self.assertGreater(
            len(gemmi.cif.read_string(bad_mmcif_model.decode("utf-8"))), 0
        )
        bad_mmcif_seal = build_rsleep_custodian_seal(
            seal_id="seal_2912_mmcif_model_bad",
            target_id=self.target_id,
            custodian_id=self.custodian_id,
            seal_nonce="nonce_2912_mmcif_model_bad",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.parent_bytes,
            common_analysis_derivative_bytes=self.deriv_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
            starting_model_bytes=bad_mmcif_model,
            comparative_schedule=fx["schedule"],
            allowed_restraints=self.restraint_specs,
            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
            plan_receipt=self.plan_receipt,
            transformation_manifest=self.transformation_manifest,
        )
        bad_mmcif_pkt = copy.deepcopy(clean_mmcif_pkt)
        bad_mmcif_pkt["artifacts"][1]["sha256"] = hashlib.sha256(
            bad_mmcif_model
        ).hexdigest()
        bad_mmcif_pkt["artifacts"][1]["byte_length"] = len(bad_mmcif_model)
        bad_mmcif_map = dict(clean_mmcif_map)
        bad_mmcif_map["inputs/starting_model.cif"] = bad_mmcif_model
        with self.assertRaisesRegex(
            ValueError,
            r"identifying_pdb_and_header_masking violation in starting_model.*_citation_author\.name",
        ):
            audit_rsleep_comparative_packet(
                bad_mmcif_pkt,
                artifact_bytes_by_relpath=bad_mmcif_map,
                custodian_seal=bad_mmcif_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=bad_mmcif_model,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )

        self._assert_task4581_cif_deposition_entry_id_tag_masking_regressions(
            fx=fx,
            valid_packet=valid_packet,
            valid_bytes_map=valid_bytes_map,
        )

    def _assert_task4581_cif_deposition_entry_id_tag_masking_regressions(
        self,
        *,
        fx: Mapping[str, Any],
        valid_packet: Mapping[str, Any],
        valid_bytes_map: Mapping[str, bytes],
    ) -> None:
        """Task 4581 (#1433): reject _struct.entry_id, _cell.entry_id, _symmetry.entry_id, _exptl.entry_id, and _<category>.entry_id aliases without optional blacklists while preserving legitimate _cell.* and _symmetry.* tags."""

        def _build_restraint_bundle_4581(
            case_id: str,
            restraint_bytes: bytes,
        ) -> tuple[dict[str, Any], dict[str, Any], dict[str, bytes]]:
            parsed_cif = gemmi.cif.read_string(restraint_bytes.decode("utf-8"))
            self.assertGreater(len(parsed_cif), 0)
            r_sha = hashlib.sha256(restraint_bytes).hexdigest()
            r_len = len(restraint_bytes)
            r_specs = [
                {
                    "restraint_id": "LIG1",
                    "relpath": "restraints/LIG1.cif",
                    "sha256": r_sha,
                    "byte_length": r_len,
                }
            ]
            r_map = {"LIG1": restraint_bytes}
            rebuilt_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_4581_restraint_{case_id}",
                target_id=self.target_id,
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_4581_restraint_{case_id}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                comparative_schedule=fx["schedule"],
                allowed_restraints=r_specs,
                allowed_restraint_bytes_by_id=r_map,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
            verified_rebuilt = verify_rsleep_custodian_seal(
                rebuilt_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=r_map,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
            self.assertEqual(verified_rebuilt, rebuilt_seal)
            pkt = copy.deepcopy(dict(valid_packet))
            pkt["artifacts"][2]["sha256"] = r_sha
            pkt["artifacts"][2]["byte_length"] = r_len
            b_map = dict(valid_bytes_map)
            b_map["restraints/LIG1.cif"] = restraint_bytes
            return rebuilt_seal, pkt, b_map

        def _build_mmcif_model_bundle_4581(
            case_id: str,
            model_bytes: bytes,
        ) -> tuple[dict[str, Any], dict[str, Any], dict[str, bytes]]:
            parsed_cif = gemmi.cif.read_string(model_bytes.decode("utf-8"))
            self.assertGreater(len(parsed_cif), 0)
            m_sha = hashlib.sha256(model_bytes).hexdigest()
            m_len = len(model_bytes)
            rebuilt_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_4581_model_{case_id}",
                target_id=self.target_id,
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_4581_model_{case_id}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=model_bytes,
                comparative_schedule=fx["schedule"],
                allowed_restraints=self.restraint_specs,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
            verified_rebuilt = verify_rsleep_custodian_seal(
                rebuilt_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=self.parent_bytes,
                common_analysis_derivative_bytes=self.deriv_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                starting_model_bytes=model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=self.plan_receipt,
                transformation_manifest=self.transformation_manifest,
            )
            self.assertEqual(verified_rebuilt, rebuilt_seal)
            pkt = copy.deepcopy(dict(valid_packet))
            pkt["artifacts"][1]["relpath"] = "inputs/starting_model.cif"
            pkt["artifacts"][1]["sha256"] = m_sha
            pkt["artifacts"][1]["byte_length"] = m_len
            b_map = {
                "inputs/common_analysis_derivative.mtz": self.deriv_bytes,
                "inputs/starting_model.cif": model_bytes,
                "restraints/LIG1.cif": self.restraint_bytes_by_id["LIG1"],
            }
            return rebuilt_seal, pkt, b_map

        # 1. Negative cases on allowed_restraint carrier:
        #    Confirmed four tags (_struct.entry_id, _cell.entry_id, _symmetry.entry_id, _exptl.entry_id)
        #    carrying 1ABC in pair and loop_ forms, mixed case, nested save_ frames, and existing _entry.id,
        #    with forbidden_pdb_accessions=None and forbidden_pdb_accessions=().
        restraint_negative_cases: tuple[tuple[str, bytes, str], ...] = (
            (
                "pair_struct_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_struct.entry_id 1ABC\n"
                ),
                "_struct.entry_id",
            ),
            (
                "pair_cell_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_cell.entry_id 1ABC\n"
                ),
                "_cell.entry_id",
            ),
            (
                "pair_symmetry_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_symmetry.entry_id 1ABC\n"
                ),
                "_symmetry.entry_id",
            ),
            (
                "pair_exptl_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_exptl.entry_id 1ABC\n"
                ),
                "_exptl.entry_id",
            ),
            (
                "loop_struct_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"loop_\n"
                    b"_struct.entry_id\n"
                    b"1ABC\n"
                ),
                "_struct.entry_id",
            ),
            (
                "loop_cell_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"loop_\n"
                    b"_cell.entry_id\n"
                    b"1ABC\n"
                ),
                "_cell.entry_id",
            ),
            (
                "loop_symmetry_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"loop_\n"
                    b"_symmetry.entry_id\n"
                    b"1ABC\n"
                ),
                "_symmetry.entry_id",
            ),
            (
                "loop_exptl_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"loop_\n"
                    b"_exptl.entry_id\n"
                    b"1ABC\n"
                ),
                "_exptl.entry_id",
            ),
            (
                "mixed_case_pair_struct_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_Struct.Entry_Id 1ABC\n"
                ),
                "_Struct.Entry_Id",
            ),
            (
                "mixed_case_same_line_pair_cell_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG _CELL.ENTRY_ID 1ABC\n"
                ),
                "_CELL.ENTRY_ID",
            ),
            (
                "mixed_case_loop_symmetry_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"loop_ _chem_comp_atom.comp_id _Symmetry.Entry_ID\n"
                    b"LIG 1ABC\n"
                ),
                "_Symmetry.Entry_ID",
            ),
            (
                "mixed_case_loop_exptl_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"LOOP_ _EXPTL.entry_id\n"
                    b"1ABC\n"
                ),
                "_EXPTL.entry_id",
            ),
            (
                "save_frame_pair_cell_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"save_subframe\n"
                    b"_cell.entry_id 1ABC\n"
                    b"save_\n"
                ),
                "_cell.entry_id",
            ),
            (
                "save_frame_loop_symmetry_entry_id",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"save_subframe\n"
                    b"loop_ _Symmetry.Entry_Id\n"
                    b"1ABC\n"
                    b"save_\n"
                ),
                "_Symmetry.Entry_Id",
            ),
            (
                "existing_entry_dot_id_pair",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_entry.id 1ABC\n"
                ),
                "_entry.id",
            ),
        )
        for neg_case_id, neg_cif_bytes, expected_tag in restraint_negative_cases:
            neg_seal, neg_pkt, neg_b_map = _build_restraint_bundle_4581(
                neg_case_id, neg_cif_bytes
            )
            expected_err_re = (
                rf"identifying_pdb_and_header_masking violation in allowed_restraint\[LIG1\] "
                rf"\('restraints/LIG1\.cif'\).*unmasked mmCIF identifying category/tag "
                rf"\('{re.escape(expected_tag)}'\)"
            )
            for forbidden_list in (None, ()):
                for entry_mode, pkt_input in (
                    ("mapping", neg_pkt),
                    ("json_bytes", canonical_json_bytes(neg_pkt)),
                ):
                    with self.subTest(
                        task4581_restraint_negative=neg_case_id,
                        forbidden_pdb_accessions=forbidden_list,
                        entry_mode=entry_mode,
                    ):
                        with self.assertRaisesRegex(ValueError, expected_err_re):
                            audit_rsleep_comparative_packet(
                                pkt_input,
                                artifact_bytes_by_relpath=neg_b_map,
                                custodian_seal=neg_seal,
                                expected_custodian_id=self.custodian_id,
                                expected_synthetic_hmac_key=self.hmac_key,
                                expected_schedule=fx["schedule"],
                                parent_mtz_bytes=self.parent_bytes,
                                common_analysis_derivative_bytes=self.deriv_bytes,
                                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                                starting_model_bytes=self.starting_model_bytes,
                                allowed_restraint_bytes_by_id={
                                    "LIG1": neg_cif_bytes
                                },
                                plan_receipt=self.plan_receipt,
                                transformation_manifest=self.transformation_manifest,
                                forbidden_pdb_accessions=forbidden_list,
                            )

        # 2. Negative cases on coordinate-model carrier (starting_model):
        base_mmcif_atoms = (
            b"data_anon_model\n"
            b"loop_ _atom_site.group_PDB _atom_site.id _atom_site.type_symbol "
            b"_atom_site.Cartn_x _atom_site.Cartn_y _atom_site.Cartn_z\n"
            b"ATOM 1 N 10.000 11.000 12.000\n"
        )
        model_negative_cases: tuple[tuple[str, bytes, str], ...] = (
            (
                "model_pair_struct_entry_id",
                base_mmcif_atoms + b"_struct.entry_id 1ABC\n",
                "_struct.entry_id",
            ),
            (
                "model_pair_cell_entry_id",
                base_mmcif_atoms + b"_cell.entry_id 1ABC\n",
                "_cell.entry_id",
            ),
            (
                "model_pair_symmetry_entry_id",
                base_mmcif_atoms + b"_symmetry.entry_id 1ABC\n",
                "_symmetry.entry_id",
            ),
            (
                "model_pair_exptl_entry_id",
                base_mmcif_atoms + b"_exptl.entry_id 1ABC\n",
                "_exptl.entry_id",
            ),
            (
                "model_loop_cell_entry_id",
                base_mmcif_atoms
                + b"loop_ _cell.entry_id _cell.length_a\n1ABC 50.000\n",
                "_cell.entry_id",
            ),
            (
                "model_mixed_case_symmetry_entry_id",
                base_mmcif_atoms + b"_Symmetry.Entry_Id 1ABC\n",
                "_Symmetry.Entry_Id",
            ),
            (
                "model_save_frame_exptl_entry_id",
                base_mmcif_atoms
                + b"save_frame_meta _Exptl.Entry_Id 1ABC save_\n",
                "_Exptl.Entry_Id",
            ),
            (
                "model_existing_entry_dot_id",
                base_mmcif_atoms + b"_entry.id 1ABC\n",
                "_entry.id",
            ),
        )
        for neg_model_id, neg_model_bytes, expected_tag in model_negative_cases:
            neg_m_seal, neg_m_pkt, neg_m_map = _build_mmcif_model_bundle_4581(
                neg_model_id, neg_model_bytes
            )
            expected_model_err_re = (
                rf"identifying_pdb_and_header_masking violation in starting_model "
                rf"\('inputs/starting_model\.cif'\).*unmasked mmCIF identifying category/tag "
                rf"\('{re.escape(expected_tag)}'\)"
            )
            for forbidden_list in (None, ()):
                for entry_mode, pkt_input in (
                    ("mapping", neg_m_pkt),
                    ("json_bytes", canonical_json_bytes(neg_m_pkt)),
                ):
                    with self.subTest(
                        task4581_model_negative=neg_model_id,
                        forbidden_pdb_accessions=forbidden_list,
                        entry_mode=entry_mode,
                    ):
                        with self.assertRaisesRegex(
                            ValueError, expected_model_err_re
                        ):
                            audit_rsleep_comparative_packet(
                                pkt_input,
                                artifact_bytes_by_relpath=neg_m_map,
                                custodian_seal=neg_m_seal,
                                expected_custodian_id=self.custodian_id,
                                expected_synthetic_hmac_key=self.hmac_key,
                                expected_schedule=fx["schedule"],
                                parent_mtz_bytes=self.parent_bytes,
                                common_analysis_derivative_bytes=self.deriv_bytes,
                                hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                                starting_model_bytes=neg_model_bytes,
                                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                                plan_receipt=self.plan_receipt,
                                transformation_manifest=self.transformation_manifest,
                                forbidden_pdb_accessions=forbidden_list,
                            )

        # 3. Positive cases on allowed_restraint and starting_model carriers:
        #    Legitimate _cell.* dimensions, _symmetry.* space-group names/numbers, near-match
        #    tag names (_chem_comp.entry_id_note, _cell.sub_entry_id, _symmetry.parent_entry_id,
        #    _exptl.entry_identifier, _entry_id.custom_field), and _<category>.entry_id spellings
        #    in comments and single/double/multiline quoted values.
        restraint_positive_cases: tuple[tuple[str, bytes], ...] = (
            (
                "legitimate_cell_and_symmetry_tags",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b"_cell.length_a 50.000\n"
                    b"_cell.length_b 60.000\n"
                    b"_cell.length_c 70.000\n"
                    b"_cell.angle_alpha 90.00\n"
                    b"_cell.angle_beta 90.00\n"
                    b"_cell.angle_gamma 90.00\n"
                    b"_symmetry.space_group_name_H-M 'P 21 21 21'\n"
                    b"_symmetry.Int_Tables_number 19\n"
                ),
            ),
            (
                "near_match_entry_id_tag_names",
                (
                    b"data_comp_LIG\n"
                    b"_chem_comp_atom.comp_id LIG\n"
                    b"_chem_comp.entry_id_note 'safe_note'\n"
                    b"_chem_comp.entry_id_ref 'safe_ref'\n"
                    b"_cell.sub_entry_id 'sub_01'\n"
                    b"_symmetry.parent_entry_id 'anon_parent'\n"
                    b"_exptl.entry_identifier 'anon_exptl'\n"
                    b"_entry_id.custom_field 'anon_custom'\n"
                    b"loop_\n"
                    b"_chem_comp_atom.atom_id\n"
                    b"_chem_comp_atom.entry_id_alias\n"
                    b"C1 alias_1\n"
                ),
            ),
            (
                "entry_id_spellings_in_comments_and_quoted_or_multiline_values",
                (
                    b"data_comp_LIG\n"
                    b"# _struct.entry_id 1ABC and _cell.entry_id 1ABC stripped for blinding\n"
                    b"_chem_comp_atom.comp_id LIG # inline comment _symmetry.entry_id 1ABC\n"
                    b"_chem_comp_atom.atom_id C1\n"
                    b"_audit.redacted_pair_1 '_struct.entry_id'\n"
                    b'_audit.redacted_pair_2 "_cell.entry_id"\n'
                    b"loop_\n"
                    b"_audit.redacted_tag\n"
                    b"'_symmetry.entry_id'\n"
                    b'"_exptl.entry_id"\n'
                    b"_audit.note\n"
                    b";_struct.entry_id and _cell.entry_id and _symmetry.entry_id\n"
                    b"and _exptl.entry_id were stripped prior to comparative audit\n"
                    b";\n"
                ),
            ),
        )
        for pos_case_id, pos_cif_bytes in restraint_positive_cases:
            pos_seal, pos_pkt, pos_b_map = _build_restraint_bundle_4581(
                pos_case_id, pos_cif_bytes
            )
            for forbidden_list in (None, ()):
                for entry_mode, pkt_input in (
                    ("mapping", pos_pkt),
                    ("json_bytes", canonical_json_bytes(pos_pkt)),
                ):
                    with self.subTest(
                        task4581_restraint_positive=pos_case_id,
                        forbidden_pdb_accessions=forbidden_list,
                        entry_mode=entry_mode,
                    ):
                        res = audit_rsleep_comparative_packet(
                            pkt_input,
                            artifact_bytes_by_relpath=pos_b_map,
                            custodian_seal=pos_seal,
                            expected_custodian_id=self.custodian_id,
                            expected_synthetic_hmac_key=self.hmac_key,
                            expected_schedule=fx["schedule"],
                            parent_mtz_bytes=self.parent_bytes,
                            common_analysis_derivative_bytes=self.deriv_bytes,
                            hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                            starting_model_bytes=self.starting_model_bytes,
                            allowed_restraint_bytes_by_id={"LIG1": pos_cif_bytes},
                            plan_receipt=self.plan_receipt,
                            transformation_manifest=self.transformation_manifest,
                            forbidden_pdb_accessions=forbidden_list,
                        )
                        self.assertTrue(
                            res["redaction_obligations"][
                                "identifying_pdb_and_header_masking"
                            ]["passed"]
                        )
                        self.assertEqual(
                            res["unsupported_raw_byte_masking_status"],
                            "unassessed_not_proven_from_hashes",
                        )

        legitimate_mmcif_model = (
            base_mmcif_atoms
            + b"# _struct.entry_id and _cell.entry_id removed\n"
            + b"_cell.length_a 50.000\n"
            + b"_cell.length_b 60.000\n"
            + b"_cell.length_c 70.000\n"
            + b"_cell.angle_alpha 90.00\n"
            + b"_cell.angle_beta 90.00\n"
            + b"_cell.angle_gamma 90.00\n"
            + b"_symmetry.space_group_name_H-M 'P 21 21 21'\n"
            + b"_symmetry.Int_Tables_number 19\n"
            + b"_cell.sub_entry_id 'anon_sub'\n"
            + b"_audit.note '_exptl.entry_id'\n"
        )
        pos_m_seal, pos_m_pkt, pos_m_map = _build_mmcif_model_bundle_4581(
            "legitimate_cell_symmetry_model", legitimate_mmcif_model
        )
        for forbidden_list in (None, ()):
            for entry_mode, pkt_input in (
                ("mapping", pos_m_pkt),
                ("json_bytes", canonical_json_bytes(pos_m_pkt)),
            ):
                with self.subTest(
                    task4581_model_positive="legitimate_cell_symmetry_model",
                    forbidden_pdb_accessions=forbidden_list,
                    entry_mode=entry_mode,
                ):
                    res_m = audit_rsleep_comparative_packet(
                        pkt_input,
                        artifact_bytes_by_relpath=pos_m_map,
                        custodian_seal=pos_m_seal,
                        expected_custodian_id=self.custodian_id,
                        expected_synthetic_hmac_key=self.hmac_key,
                        expected_schedule=fx["schedule"],
                        parent_mtz_bytes=self.parent_bytes,
                        common_analysis_derivative_bytes=self.deriv_bytes,
                        hygiene_matched_pre_rsleep_control_bytes=self.ctrl_bytes,
                        starting_model_bytes=legitimate_mmcif_model,
                        allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                        plan_receipt=self.plan_receipt,
                        transformation_manifest=self.transformation_manifest,
                        forbidden_pdb_accessions=forbidden_list,
                    )
                    self.assertTrue(
                        res_m["redaction_obligations"][
                            "identifying_pdb_and_header_masking"
                        ]["passed"]
                    )
                    self.assertEqual(
                        res_m["unsupported_raw_byte_masking_status"],
                        "unassessed_not_proven_from_hashes",
                    )

    def test_task4581_cif_deposition_entry_id_tags_and_scientific_category_boundaries_1433(
        self,
    ) -> None:
        """Task 4581 (#1433): standalone public-audit regression for _struct.entry_id, _cell.entry_id, _symmetry.entry_id, _exptl.entry_id, and _<category>.entry_id masking vs legitimate _cell.* and _symmetry.* categories."""
        fx = self._build_complete_valid_fixture()
        deriv_sha = hashlib.sha256(self.deriv_bytes).hexdigest()
        model_sha = hashlib.sha256(self.starting_model_bytes).hexdigest()
        lig_bytes = self.restraint_bytes_by_id["LIG1"]
        lig_sha = hashlib.sha256(lig_bytes).hexdigest()
        valid_packet = {
            "schema": RSLEEP_COMPARATIVE_PACKET_SCHEMA,
            "packet_id": "pkt_anon_t01_1a_4581",
            "target_id": self.target_id,
            "trajectory_id": "traj_1a_clean",
            "arm_id": "1a",
            "track_id": "clean_null",
            "session_id": None,
            "artifacts": [
                {
                    "role": "common_analysis_derivative",
                    "relpath": "inputs/common_analysis_derivative.mtz",
                    "sha256": deriv_sha,
                    "byte_length": len(self.deriv_bytes),
                },
                {
                    "role": "starting_model",
                    "relpath": "inputs/starting_model.pdb",
                    "sha256": model_sha,
                    "byte_length": len(self.starting_model_bytes),
                },
                {
                    "role": "allowed_restraint",
                    "restraint_id": "LIG1",
                    "relpath": "restraints/LIG1.cif",
                    "sha256": lig_sha,
                    "byte_length": len(lig_bytes),
                },
            ],
            "packet_metadata": {
                "tier_id": "T2",
                "anonymized_bundle_version": "v1",
            },
        }
        valid_bytes_map = {
            "inputs/common_analysis_derivative.mtz": self.deriv_bytes,
            "inputs/starting_model.pdb": self.starting_model_bytes,
            "restraints/LIG1.cif": lig_bytes,
        }
        self._assert_task4581_cif_deposition_entry_id_tag_masking_regressions(
            fx=fx,
            valid_packet=valid_packet,
            valid_bytes_map=valid_bytes_map,
        )

    def test_task2912_cif_identifying_tag_masking_across_line_layouts_and_safe_quoted_or_comment_values(
        self,
    ) -> None:
        """Task 2912 (#1433): standalone public-audit regression for inline/newline CIF identifying tags and safe quoted/comment values."""
        fx = self._build_complete_valid_fixture()
        deriv_sha = hashlib.sha256(self.deriv_bytes).hexdigest()
        model_sha = hashlib.sha256(self.starting_model_bytes).hexdigest()
        lig_bytes = self.restraint_bytes_by_id["LIG1"]
        lig_sha = hashlib.sha256(lig_bytes).hexdigest()
        valid_packet = {
            "schema": RSLEEP_COMPARATIVE_PACKET_SCHEMA,
            "packet_id": "pkt_anon_t01_1a_2912",
            "target_id": self.target_id,
            "trajectory_id": "traj_1a_clean",
            "arm_id": "1a",
            "track_id": "clean_null",
            "session_id": None,
            "artifacts": [
                {
                    "role": "common_analysis_derivative",
                    "relpath": "inputs/common_analysis_derivative.mtz",
                    "sha256": deriv_sha,
                    "byte_length": len(self.deriv_bytes),
                },
                {
                    "role": "starting_model",
                    "relpath": "inputs/starting_model.pdb",
                    "sha256": model_sha,
                    "byte_length": len(self.starting_model_bytes),
                },
                {
                    "role": "allowed_restraint",
                    "restraint_id": "LIG1",
                    "relpath": "restraints/LIG1.cif",
                    "sha256": lig_sha,
                    "byte_length": len(lig_bytes),
                },
            ],
            "packet_metadata": {
                "tier_id": "T2",
                "anonymized_bundle_version": "v1",
            },
        }
        valid_bytes_map = {
            "inputs/common_analysis_derivative.mtz": self.deriv_bytes,
            "inputs/starting_model.pdb": self.starting_model_bytes,
            "restraints/LIG1.cif": lig_bytes,
        }
        self._assert_task2912_cif_identifying_tag_masking_regressions(
            fx=fx,
            valid_packet=valid_packet,
            valid_bytes_map=valid_bytes_map,
        )

    def _assert_task4022_selected_flag_label_score_redaction_boundary(
        self,
        *,
        fx: Mapping[str, Any],
        valid_packet: Mapping[str, Any],
        valid_bytes_map: Mapping[str, bytes],
    ) -> None:
        """Task 4022 (#1433 / #1476): narrow selected flag COLUMN card exemption to safe flag identifiers while rejecting score-bearing selected flag labels."""

        def _build_flag_label_chain(
            case_id: str,
            flag_label: str,
            *,
            nonterminal_order: bool,
        ) -> tuple[
            bytes,
            bytes,
            bytes | None,
            dict[str, Any],
            dict[str, Any],
            dict[str, Any],
            dict[str, Any],
            dict[str, bytes],
        ]:
            if nonterminal_order:
                cols_spec: tuple[tuple[str, str, int], ...] = (
                    ("H", "H", 0),
                    ("K", "H", 0),
                    ("L", "H", 0),
                    (flag_label, "I", 1),
                    ("FOBS", "F", 1),
                    ("SIGFOBS", "Q", 1),
                )
            else:
                cols_spec = (
                    ("H", "H", 0),
                    ("K", "H", 0),
                    ("L", "H", 0),
                    ("FOBS", "F", 1),
                    ("SIGFOBS", "Q", 1),
                    (flag_label, "I", 1),
                )
            p_bytes = build_complete_gemmi_mtz_bytes(
                work_rows=1040,
                free_rows=60,
                nan_f_padding_rows=2,
                nonpositive_sigf_padding_rows=2,
                flag_label=flag_label,
                columns_spec=cols_spec,
                title_card="TITLE owned_synthetic_packet",
            )
            bundle = transform_rsleep_mtz_derivative(
                p_bytes,
                input_labels=("FOBS", "SIGFOBS", flag_label),
                flag_values=[1, 0],
                free_value=0,
                synthetic_fixture=True,
            )
            d_bytes = bundle["common_analysis_derivative_bytes"]
            c_bytes = bundle["hygiene_matched_pre_rsleep_control_bytes"]
            plan_rec = bundle["plan_receipt"]
            man_rec = bundle["transformation_manifest"]
            self.assertIn(
                f"COLUMN {flag_label} I".encode("ascii"),
                d_bytes,
            )
            rebuilt_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_4022_{case_id}",
                target_id=self.target_id,
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_4022_{case_id}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=p_bytes,
                common_analysis_derivative_bytes=d_bytes,
                hygiene_matched_pre_rsleep_control_bytes=c_bytes,
                starting_model_bytes=self.starting_model_bytes,
                comparative_schedule=fx["schedule"],
                allowed_restraints=self.restraint_specs,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=plan_rec,
                transformation_manifest=man_rec,
            )
            verified_seal = verify_rsleep_custodian_seal(
                rebuilt_seal,
                expected_custodian_id=self.custodian_id,
                expected_synthetic_hmac_key=self.hmac_key,
                expected_schedule=fx["schedule"],
                parent_mtz_bytes=p_bytes,
                common_analysis_derivative_bytes=d_bytes,
                hygiene_matched_pre_rsleep_control_bytes=c_bytes,
                starting_model_bytes=self.starting_model_bytes,
                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                plan_receipt=plan_rec,
                transformation_manifest=man_rec,
            )
            self.assertEqual(verified_seal, rebuilt_seal)
            pkt = copy.deepcopy(dict(valid_packet))
            pkt["artifacts"][0]["sha256"] = hashlib.sha256(d_bytes).hexdigest()
            pkt["artifacts"][0]["byte_length"] = len(d_bytes)
            b_map = dict(valid_bytes_map)
            b_map["inputs/common_analysis_derivative.mtz"] = d_bytes
            return (
                p_bytes,
                d_bytes,
                c_bytes,
                plan_rec,
                man_rec,
                rebuilt_seal,
                pkt,
                b_map,
            )

        # 1. Clean ordinary and nonterminal/reordered selected flag column positives (#1476 / #1433):
        for pos_case_id, safe_flag_label, nonterminal_order in (
            ("terminal_r_free_flags", "R-free-flags", False),
            ("nonterminal_r_free_flags", "R-free-flags", True),
            ("terminal_freer_flag", "FreeR_flag", False),
            ("nonterminal_freer_flag", "FreeR_flag", True),
            ("terminal_r_free_flags_underscore", "R_free_flags", False),
            ("nonterminal_free", "FREE", True),
        ):
            (
                p_bytes,
                d_bytes,
                c_bytes,
                plan_rec,
                man_rec,
                rebuilt_seal,
                pkt,
                b_map,
            ) = _build_flag_label_chain(
                pos_case_id,
                safe_flag_label,
                nonterminal_order=nonterminal_order,
            )
            for route_label, plan_arg, man_arg in (
                ("both_plan_and_manifest", plan_rec, man_rec),
                ("plan_only", plan_rec, None),
                ("manifest_only", None, man_rec),
            ):
                for entry_mode, pkt_input in (
                    ("mapping", pkt),
                    ("json_bytes", canonical_json_bytes(pkt)),
                ):
                    with self.subTest(
                        safe_flag_positive=pos_case_id,
                        route=route_label,
                        entry_mode=entry_mode,
                    ):
                        res = audit_rsleep_comparative_packet(
                            pkt_input,
                            artifact_bytes_by_relpath=b_map,
                            custodian_seal=rebuilt_seal,
                            expected_custodian_id=self.custodian_id,
                            expected_synthetic_hmac_key=self.hmac_key,
                            expected_schedule=fx["schedule"],
                            parent_mtz_bytes=p_bytes,
                            common_analysis_derivative_bytes=d_bytes,
                            hygiene_matched_pre_rsleep_control_bytes=c_bytes,
                            starting_model_bytes=self.starting_model_bytes,
                            allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                            plan_receipt=plan_arg,
                            transformation_manifest=man_arg,
                        )
                        self.assertTrue(
                            res["redaction_obligations"][
                                "standard_r_free_score_redaction"
                            ]["passed"]
                        )
                        self.assertTrue(
                            res["redaction_obligations"][
                                "r_sleep_score_and_holdout_redaction"
                            ]["passed"]
                        )
                        self.assertTrue(
                            res["redaction_obligations"][
                                "identifying_pdb_and_header_masking"
                            ]["passed"]
                        )

        # 2. Score-bearing and non-identifier selected flag labels fail closed at standard_r_free_score_redaction (#1433):
        for neg_case_id, bad_flag_label, nonterminal_order in (
            ("terminal_rfree_decimal", "R-free-0.2145", False),
            ("nonterminal_rfree_decimal", "R-free-0.2145", True),
            ("terminal_rfree_flags_decimal", "R-free-flags-0.2145", False),
            ("nonterminal_rfree_flags_decimal", "R-free-flags-0.2145", True),
            ("terminal_freer_flag_decimal", "FreeR_flag_0.2145", False),
            ("terminal_rfree_eq_decimal", "R_free=0.2145", False),
            ("terminal_rfree_score_token", "R_free_score", False),
            ("terminal_test_r_value_token", "TEST_R_VALUE", False),
            ("terminal_bare_r_free", "R-free", False),
            ("terminal_free_decimal", "FREE_0.2145", False),
        ):
            (
                p_bytes,
                d_bytes,
                c_bytes,
                plan_rec,
                man_rec,
                rebuilt_seal,
                pkt,
                b_map,
            ) = _build_flag_label_chain(
                neg_case_id,
                bad_flag_label,
                nonterminal_order=nonterminal_order,
            )
            for route_label, plan_arg, man_arg in (
                ("both_plan_and_manifest", plan_rec, man_rec),
                ("plan_only", plan_rec, None),
                ("manifest_only", None, man_rec),
            ):
                for entry_mode, pkt_input in (
                    ("mapping", pkt),
                    ("json_bytes", canonical_json_bytes(pkt)),
                ):
                    with self.subTest(
                        score_bearing_flag_negative=neg_case_id,
                        route=route_label,
                        entry_mode=entry_mode,
                    ):
                        with self.assertRaisesRegex(
                            ValueError,
                            rf"standard_r_free_score_redaction violation in common_analysis_derivative MTZ header: 'COLUMN {re.escape(bad_flag_label)} I",
                        ):
                            audit_rsleep_comparative_packet(
                                pkt_input,
                                artifact_bytes_by_relpath=b_map,
                                custodian_seal=rebuilt_seal,
                                expected_custodian_id=self.custodian_id,
                                expected_synthetic_hmac_key=self.hmac_key,
                                expected_schedule=fx["schedule"],
                                parent_mtz_bytes=p_bytes,
                                common_analysis_derivative_bytes=d_bytes,
                                hygiene_matched_pre_rsleep_control_bytes=c_bytes,
                                starting_model_bytes=self.starting_model_bytes,
                                allowed_restraint_bytes_by_id=self.restraint_bytes_by_id,
                                plan_receipt=plan_arg,
                                transformation_manifest=man_arg,
                            )

    def test_task4022_selected_flag_label_score_redaction_boundary_1433(
        self,
    ) -> None:
        """Task 4022 (#1433 / #1476): standalone regression for selected flag COLUMN card score-redaction boundary."""
        fx = self._build_complete_valid_fixture()
        deriv_sha = hashlib.sha256(self.deriv_bytes).hexdigest()
        model_sha = hashlib.sha256(self.starting_model_bytes).hexdigest()
        lig_bytes = self.restraint_bytes_by_id["LIG1"]
        lig_sha = hashlib.sha256(lig_bytes).hexdigest()
        valid_packet = {
            "schema": RSLEEP_COMPARATIVE_PACKET_SCHEMA,
            "packet_id": "pkt_anon_t01_1a_4022",
            "target_id": self.target_id,
            "trajectory_id": "traj_1a_clean",
            "arm_id": "1a",
            "track_id": "clean_null",
            "session_id": None,
            "artifacts": [
                {
                    "role": "common_analysis_derivative",
                    "relpath": "inputs/common_analysis_derivative.mtz",
                    "sha256": deriv_sha,
                    "byte_length": len(self.deriv_bytes),
                },
                {
                    "role": "starting_model",
                    "relpath": "inputs/starting_model.pdb",
                    "sha256": model_sha,
                    "byte_length": len(self.starting_model_bytes),
                },
                {
                    "role": "allowed_restraint",
                    "restraint_id": "LIG1",
                    "relpath": "restraints/LIG1.cif",
                    "sha256": lig_sha,
                    "byte_length": len(lig_bytes),
                },
            ],
            "packet_metadata": {
                "tier_id": "T2",
                "anonymized_bundle_version": "v1",
            },
        }
        valid_bytes_map = {
            "inputs/common_analysis_derivative.mtz": self.deriv_bytes,
            "inputs/starting_model.pdb": self.starting_model_bytes,
            "restraints/LIG1.cif": lig_bytes,
        }
        self._assert_task4022_selected_flag_label_score_redaction_boundary(
            fx=fx,
            valid_packet=valid_packet,
            valid_bytes_map=valid_bytes_map,
        )


if __name__ == "__main__":
    unittest.main()


