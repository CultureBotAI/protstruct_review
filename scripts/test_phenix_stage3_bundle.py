#!/usr/bin/env python3
"""Focused unit tests for the Stage 3 synthetic 48-target source pool and bundle foundation."""

from __future__ import annotations

from contextlib import contextmanager
import copy
from decimal import Decimal
import importlib
import importlib.util
import itertools
import json
import math
import os
from pathlib import Path
import py_compile
import re
import stat
import struct
import sys
import tempfile
import types
from typing import Any
import unittest

import gemmi

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from build_phenix_stage3_bundle import (  # noqa: E402
    APPROVED_NOTE_RELPATH,
    BOUNDED_DEDUP_EXAMPLE_CANDIDATE_TARGET_IDS,
    BUILDER_RELPATH,
    BUNDLE_MANIFEST_FILENAME,
    DEFAULT_OUTPUT_RELPATH,
    DEV_EXCLUSION_SOURCE_SPECS,
    HOMODIMER_T16_EXAMPLE_TARGET_ID,
    HUMAN_ALLOCATION_CONTRACT_ID,
    HUMAN_SCHEDULE_ID_PREFIX,
    OVERLAP_TARGET_IDS_48_COHORT,
    PACKAGED_BOUNDED_USALIGN_EVIDENCES_SCHEMA,
    PACKAGED_MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
    PACKAGED_RAW_BYTES_CARRIER_SCHEMA,
    REPRESENTATIVE_HEAVY_ATOM_EVALUATOR_TARGET_IDS,
    REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS,
    REPRESENTATIVE_RECIPROCAL_EVALUATOR_TARGET_IDS,
    REPRESENTATIVE_T05_COVALENT_EVALUATOR_TARGET_IDS,
    RETAINED_EVALUATOR_SOURCES_INDEX_SCHEMA,
    RETAINED_EVALUATOR_SOURCES_RELPATH,
    STAGE3_BUNDLE_MANIFEST_SCHEMA_ID,
    STAGE3_HUMAN_AND_CUSTODY_ASSEMBLY_SCHEMA,
    STAGE3_MODULE_SPECS,
    STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA,
    SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
    SYNTHETIC_CUSTODIAN_ID,
    SYNTHETIC_REFINER_IDS,
    _build_mmseqs2_subject_inventory,
    _build_standardized_nuclear_h_pdb_from_precursor,
    _build_t16_homodimer_pdb_from_single_chain_a,
    _cached_default_stage3_bundle_payloads,
    _cached_stage3_source_contract_assemblies,
    _cached_target_rsleep_bundle,
    _primary_refiner_for_within_tier_index,
    _strict_value_and_type_equal,
    _verify_retained_evaluator_inputs,
    assemble_all_stage3_source_contracts,
    assemble_stage3_intake_and_quota_contracts,
    build_dedup_inventory_source_dict,
    build_stage3_bundle_payloads,
    build_synthetic_mmseqs2_invocation,
    build_synthetic_usalign_chain_evidence,
    build_synthetic_usalign_domain_evidence,
    clear_stage3_bundle_caches,
    decode_packaged_mmseqs2_evidence_bundle,
    decode_packaged_raw_bytes_carrier,
    decode_packaged_usalign_comparison_evidences,
    encode_packaged_mmseqs2_evidence_bundle,
    encode_packaged_raw_bytes_carrier,
    encode_packaged_usalign_comparison_evidences,
    main,
    materialize_single_target_active_site_bundle,
    materialize_single_target_t16_bundle,
    verify_active_site_holo_coverage_ledger,
    verify_stage3_bundle,
    verify_stage3_human_and_custody_contracts,
    verify_stage3_source_contract_assemblies,
    write_stage3_bundle,
)
from audit_1sar_retained_evidence import (  # noqa: E402
    _mtz_headers,
    mtz_crystallographic_context,
    mtz_observations,
)
from phenix_stage2_profiles import resolution_tier  # noqa: E402
from phenix_stage2_selector import validate_readout_contract  # noqa: E402
from phenix_stage3_active_site import (  # noqa: E402
    BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED,
    RECORD_CATEGORY_SCOPE_PROXY,
    derive_parent_atom_inventory_from_pdb_bytes,
    verify_active_site_result_free_registry_record,
)
from phenix_stage3_contracts import (  # noqa: E402
    COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
    COMMITTED_DEV_EXCLUSIONS_RELPATH,
    REPO_ROOT,
    canonical_json_bytes,
    canonical_json_sha256,
    parse_strict_json_bytes,
    sha256_bytes,
    stamp_result_free_receipt,
)
from phenix_stage3_dedup import (  # noqa: E402
    DEDUP_LINEAGE_EVIDENCE_SCHEMA,
    MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
    USALIGN_COMPARISON_EVIDENCE_SCHEMA,
    bind_dedup_inventory,
    evaluate_dedup_lineage,
    evaluate_mmseqs2_sequence_screen,
    evaluate_usalign_structural_comparison,
    plan_dedup_comparisons,
    verify_dedup_lineage_receipt,
)
from phenix_stage3_evaluators import (  # noqa: E402
    RECIPROCAL_SPACE_EVALUATORS_VERIFY_RECEIPT_SCHEMA,
    build_reciprocal_space_evaluator_contract,
    build_t05_and_covalent_geometry_evaluator_contract,
    build_t16_bsa_pisa_population_and_arithmetic_contract,
    build_t16_independent_headline_selection_source_record,
    build_t16_interface_and_assembly_evaluator_contract,
    build_t16_symmetric_mapping_and_headline_contract,
    derive_t16_chain_sequence_inventory,
    verify_heavy_atom_population_projection_record,
    verify_reciprocal_space_evaluator_contract,
    verify_t05_and_covalent_geometry_evaluator_contract,
    verify_t16_independent_headline_selection_source_record,
    verify_t16_interface_and_assembly_evaluator_contract,
)
from phenix_stage3_human_packets import (  # noqa: E402
    HUMAN_ALLOCATION_CONTRACT_SCHEMA,
    HUMAN_ASSESSOR_PACKET_SCHEMA,
    HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS,
    HUMAN_EXECUTOR_PACKET_SCHEMA,
    HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA,
    HUMAN_PRIVATE_SESSION_PACKET_AUDIT_SCHEMA,
    validate_and_derive_human_identity_authority,
    verify_human_assessor_packet_projection,
    verify_human_executor_packet_projection,
    verify_human_session_packet_projections,
    verify_private_human_allocation_and_schedule_contract,
)
from phenix_stage3_intake import (  # noqa: E402
    TIER_IDS,
    TOTAL_EXCLUDED_ACCESSIONS,
    audit_candidate,
    load_development_exclusions,
    validate_cohort_quotas,
)
from phenix_stage3_rsleep import (  # noqa: E402
    RSLEEP_BYTE_AUDIT_RECEIPT_SCHEMA,
    RSLEEP_CUSTODIAN_SEAL_SCHEMA,
    RSLEEP_TRANSFORMATION_MANIFEST_SCHEMA,
    _normalize_and_validate_allowed_restraints,
    audit_rsleep_mtz_derivative,
    plan_rsleep_partition,
    transform_rsleep_mtz_derivative,
    verify_rsleep_comparative_schedule,
    verify_rsleep_custodian_seal,
    verify_rsleep_transformation_manifest,
)
from phenix_stage3_synthetic import (  # noqa: E402
    REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS,
    REPRESENTATIVE_ANCILLARY_MTZ_TARGET_IDS,
    REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS,
    SYNTHETIC_MIN_POLYMER_CHAIN_RESIDUES,
    SYNTHETIC_POOL_HOLO_TARGETS_PER_TIER,
    SYNTHETIC_POOL_TARGET_COUNT,
    SYNTHETIC_POOL_TARGETS_PER_TIER,
    SYNTHETIC_POOL_TOTAL_HOLO_TARGETS,
    SYNTHETIC_SOURCE_POOL_SCHEMA,
    SYNTHETIC_TARGET_SOURCE_TUPLE_SCHEMA,
    _STANDARD_AA_RING,
    _cached_synthetic_stage3_source_pool,
    _cached_synthetic_target_source_tuple,
    build_complete_neutral_mtz_bytes,
    build_synthetic_stage3_source_pool,
    build_synthetic_stage3_target_source_tuple,
    extract_intake_cohort_candidates,
    extract_serialized_mtz_resolution_summary,
)
from test_phenix_stage3_00_retained_portability import (  # noqa: E402
    format_bundle_inventory_and_carrier_diagnostics,
    invoke_bundle_verifier_with_diagnostics,
)

_AA3_TO_1: dict[str, str] = dict(_STANDARD_AA_RING)

_FORBIDDEN_PDB_HEADER_PREFIXES: tuple[str, ...] = (
    "HEADER",
    "TITLE ",
    "COMPND",
    "SOURCE",
    "KEYWDS",
    "EXPDTA",
    "AUTHOR",
    "REVDAT",
    "JRNL  ",
    "DBREF ",
    "REMARK",
)

_FORBIDDEN_RAW_TOKEN_RE = re.compile(
    r"\b(?:T0[0-4][0-9]|9S[0-4][0-9]|R0[1-3]|S0[0-8][0-9]|rsleep|r_sleep|r_free|rfree|free_r)\b",
    re.IGNORECASE,
)


def _pad80(card: str) -> bytes:
    encoded = card.encode("ascii")
    if len(encoded) > 80:
        raise ValueError(f"MTZ header card exceeds 80 bytes: {card!r}")
    return encoded.ljust(80, b" ")


def _replace_mtz_header_cards(blob: bytes, new_cards: list[str]) -> bytes:
    """Replace the 80-byte header card block of an MTZ blob while preserving raw table words."""
    header_offset = (struct.unpack("<i", blob[4:8])[0] - 1) * 4
    cards = list(new_cards)
    if not cards or cards[-1].strip() != "END":
        cards.append("END")
    return blob[:header_offset] + b"".join(_pad80(c) for c in cards)


def _remove_interior_work_rows_from_mtz(
    blob: bytes,
    *,
    remove_count: int,
    free_label: str = "R-free-flags",
    free_flag_value: int = 0,
) -> bytes:
    """Remove ``remove_count`` interior work rows from ``blob`` while keeping min/max 1/d^2 rows."""
    _header_offset, cards = _mtz_headers(blob)
    ncol_card = next(c for c in cards if c.startswith("NCOL "))
    _, ncols_str, nrows_str, nbatches_str = ncol_card.split()
    ncols = int(ncols_str)
    nrows = int(nrows_str)
    col_labels = [c.split()[1] for c in cards if c.startswith("COLUMN ")]
    flag_col_idx = col_labels.index(free_label)
    row_bytes_len = ncols * 4

    cryst_ctx = mtz_crystallographic_context(blob)
    cell = gemmi.UnitCell(
        *(float(Decimal(v)) for v in cryst_ctx["cell_a_b_c_alpha_beta_gamma"])
    )
    row_records: list[tuple[float, bool, bytes]] = []
    for r_idx in range(nrows):
        row_start = 80 + r_idx * row_bytes_len
        row_chunk = blob[row_start : row_start + row_bytes_len]
        h_f, k_f, l_f = struct.unpack("<fff", row_chunk[:12])
        flag_f = struct.unpack(
            "<f",
            row_chunk[flag_col_idx * 4 : (flag_col_idx + 1) * 4],
        )[0]
        inv_d2 = float(cell.calculate_1_d2([int(h_f), int(k_f), int(l_f)]))
        is_free = int(flag_f) == free_flag_value
        row_records.append((inv_d2, is_free, row_chunk))

    min_inv = min(r[0] for r in row_records)
    max_inv = max(r[0] for r in row_records)
    removed = 0
    kept_chunks: list[bytes] = []
    for inv_d2, is_free, chunk in row_records:
        if (
            removed < remove_count
            and not is_free
            and inv_d2 > min_inv
            and inv_d2 < max_inv
        ):
            removed += 1
            continue
        kept_chunks.append(chunk)
    if removed != remove_count:
        raise AssertionError(
            f"Could only remove {removed} interior work rows, requested {remove_count}."
        )

    new_table = b"".join(kept_chunks)
    new_nrows = len(kept_chunks)
    new_cards = [
        f"NCOL {ncols} {new_nrows} {nbatches_str}"
        if c.startswith("NCOL ")
        else c
        for c in cards
    ]
    new_cards.append("END")
    preamble = bytearray(blob[:80])
    preamble[4:8] = struct.pack("<i", (80 + len(new_table)) // 4 + 1)
    return (
        bytes(preamble)
        + new_table
        + b"".join(_pad80(c) for c in new_cards)
    )


def _mutate_mtz_column_words_with_coherent_headers(
    blob: bytes,
    *,
    col_label: str,
    new_values_by_row: dict[int, float] | None = None,
    fill_value: float | None = None,
) -> bytes:
    """Mutate selected column binary32 words in ``blob`` and recompute coherent ``COLUMN`` extrema."""
    header_offset, cards = _mtz_headers(blob)
    ncol_card = next(c for c in cards if c.startswith("NCOL "))
    _, ncols_str, nrows_str, _ = ncol_card.split()
    ncols = int(ncols_str)
    nrows = int(nrows_str)
    col_cards = [c for c in cards if c.startswith("COLUMN ")]
    col_labels = [c.split()[1] for c in col_cards]
    col_idx = col_labels.index(col_label)

    table_ba = bytearray(blob[80:header_offset])
    for r_idx in range(nrows):
        if new_values_by_row is not None and r_idx in new_values_by_row:
            val = new_values_by_row[r_idx]
        elif fill_value is not None:
            val = fill_value
        else:
            continue
        word_offset = (r_idx * ncols + col_idx) * 4
        table_ba[word_offset : word_offset + 4] = struct.pack("<f", val)

    finite_vals: list[float] = []
    for r_idx in range(nrows):
        word_offset = (r_idx * ncols + col_idx) * 4
        word_bytes = bytes(table_ba[word_offset : word_offset + 4])
        u32_val = struct.unpack("<I", word_bytes)[0]
        if (u32_val & 0x7F800000) != 0x7F800000:
            finite_vals.append(float(struct.unpack("<f", word_bytes)[0]))
    if finite_vals:
        cmin_str = f"{min(finite_vals):.4f}"
        cmax_str = f"{max(finite_vals):.4f}"
    else:
        cmin_str = "0.0"
        cmax_str = "0.0"

    new_cards: list[str] = []
    for c in cards:
        if c.startswith(f"COLUMN {col_label} "):
            parts = c.split()
            new_cards.append(
                f"COLUMN {parts[1]} {parts[2]} {cmin_str} {cmax_str} {parts[5]}"
            )
        else:
            new_cards.append(c)
    new_cards.append("END")
    return (
        blob[:80]
        + bytes(table_ba)
        + b"".join(_pad80(c) for c in new_cards)
    )


def _independent_mtz_asu_completeness_audit(
    mtz_bytes: bytes,
    *,
    f_label: str = "FOBS",
    sigf_label: str = "SIGFOBS",
) -> dict[str, Any]:
    """Direct finite HKL box enumeration from serialized orthorhombic cell and interval (#1607, #1613).

    Independent of producer helper ``extract_serialized_mtz_resolution_summary``.
    """
    cryst_ctx = mtz_crystallographic_context(mtz_bytes)
    cell_floats = tuple(
        float(Decimal(v)) for v in cryst_ctx["cell_a_b_c_alpha_beta_gamma"]
    )
    cell = gemmi.UnitCell(*cell_floats)
    sg_num = int(cryst_ctx["symmetry"]["space_group_number"])
    if sg_num != 19 or any(
        angle != 90.0 for angle in (cell.alpha, cell.beta, cell.gamma)
    ):
        raise ValueError(
            f"Independent orthorhombic P212121 audit requires SG #19 and 90-degree angles, "
            f"got sg_num={sg_num}, cell={cell_floats}."
        )
    sg = gemmi.find_spacegroup_by_name("P 21 21 21")
    obs = mtz_observations(mtz_bytes, (f_label, sigf_label))
    hkls = [
        (int(h[0]), int(h[1]), int(h[2]))
        for h in obs.keys()
    ]
    observed = set(hkls)
    if len(observed) != len(hkls):
        raise ValueError("Duplicate HKL in serialized MTZ observations.")

    invs = [float(cell.calculate_1_d2(list(h))) for h in observed]
    ds = [float(cell.calculate_d(list(h))) for h in observed]
    lo, hi = min(invs), max(invs)
    d_min = min(ds)
    d_min_from_hi = 1.0 / math.sqrt(hi)
    bounds = [
        math.ceil(axis / d_min_from_hi) + 1
        for axis in (cell.a, cell.b, cell.c)
    ]
    ops = sg.operations()
    asu = gemmi.ReciprocalAsu(sg)
    expected: set[tuple[int, int, int]] = set()
    for h_triplet in itertools.product(*(range(-b, b + 1) for b in bounds)):
        if h_triplet == (0, 0, 0):
            continue
        h_list = [h_triplet[0], h_triplet[1], h_triplet[2]]
        if not asu.is_in(h_list) or ops.is_systematically_absent(h_list):
            continue
        inv = float(cell.calculate_1_d2(h_list))
        if lo <= inv <= hi:
            expected.add(h_triplet)

    missing = sorted(expected - observed)
    unexpected = sorted(observed - expected)
    pct = 100.0 * float(len(observed & expected)) / float(len(expected))
    return {
        "d_min": d_min,
        "d_min_from_hi": d_min_from_hi,
        "min_inv_d2": lo,
        "max_inv_d2": hi,
        "observed_count": len(observed),
        "expected_count": len(expected),
        "missing_count": len(missing),
        "unexpected_count": len(unexpected),
        "overall_completeness_percent": pct,
        "resolution_tier": str(resolution_tier(d_min)),
    }


def _verify_target_mtz_and_metadata_correspondence(
    tup: dict[str, Any],
) -> dict[str, Any]:
    """Verify serialized MTZ resolution/ASU completeness vs target tuple and metadata bytes (#1607, #1613)."""
    tid = tup["target_id"]
    mtz_sha = sha256_bytes(tup["mtz_bytes"], field_name=f"{tid}.mtz_bytes")
    if mtz_sha != tup["parent_mtz_sha256"]:
        raise AssertionError(
            f"{tid}: parent_mtz_sha256 mismatch ({mtz_sha} != {tup['parent_mtz_sha256']})"
        )
    meta_sha = sha256_bytes(
        tup["metadata_bytes"], field_name=f"{tid}.metadata_bytes"
    )
    if meta_sha != tup["metadata_sha256"]:
        raise AssertionError(
            f"{tid}: metadata_sha256 mismatch ({meta_sha} != {tup['metadata_sha256']})"
        )
    if canonical_json_bytes(tup["metadata_dict"]) != tup["metadata_bytes"]:
        raise AssertionError(
            f"{tid}: canonical_json_bytes(metadata_dict) != metadata_bytes"
        )
    parsed_meta = json.loads(tup["metadata_bytes"].decode("utf-8"))

    ind = _independent_mtz_asu_completeness_audit(tup["mtz_bytes"])
    helper_reso = extract_serialized_mtz_resolution_summary(tup["mtz_bytes"])
    if ind["unexpected_count"] != 0:
        raise AssertionError(
            f"{tid}: unexpected reflection count {ind['unexpected_count']}"
        )
    if (
        ind["observed_count"] != tup["observed_unique_asu_count"]
        or ind["observed_count"] != helper_reso["observed_unique_asu_count"]
    ):
        raise AssertionError(
            f"{tid}: observed_unique_asu_count mismatch "
            f"({ind['observed_count']}, {tup['observed_unique_asu_count']}, {helper_reso['observed_unique_asu_count']})"
        )
    if (
        ind["expected_count"] != tup["expected_unique_asu_count"]
        or ind["expected_count"] != helper_reso["expected_unique_asu_count"]
    ):
        raise AssertionError(
            f"{tid}: expected_unique_asu_count mismatch "
            f"({ind['expected_count']}, {tup['expected_unique_asu_count']}, {helper_reso['expected_unique_asu_count']})"
        )
    if (
        ind["missing_count"] != tup["missing_unique_asu_count"]
        or ind["missing_count"] != helper_reso["missing_unique_asu_count"]
    ):
        raise AssertionError(
            f"{tid}: missing_unique_asu_count mismatch "
            f"({ind['missing_count']}, {tup['missing_unique_asu_count']}, {helper_reso['missing_unique_asu_count']})"
        )
    if not (90.0 <= ind["overall_completeness_percent"] <= 100.0):
        raise AssertionError(
            f"{tid}: serialized MTZ completeness {ind['overall_completeness_percent']} outside [90.0, 100.0]"
        )
    if (
        abs(
            ind["overall_completeness_percent"]
            - tup["overall_completeness_percent"]
        )
        > 1e-12
    ):
        raise AssertionError(
            f"{tid}: tuple overall_completeness_percent {tup['overall_completeness_percent']} "
            f"!= serialized MTZ completeness {ind['overall_completeness_percent']}"
        )
    if (
        abs(
            ind["overall_completeness_percent"]
            - float(parsed_meta["overall_completeness_percent"])
        )
        > 1e-12
        or abs(
            helper_reso["overall_completeness_percent"]
            - float(tup["metadata_dict"]["overall_completeness_percent"])
        )
        > 1e-12
    ):
        raise AssertionError(
            f"{tid}: metadata overall_completeness_percent "
            f"{parsed_meta['overall_completeness_percent']} != serialized MTZ completeness "
            f"{ind['overall_completeness_percent']}"
        )
    if (
        abs(ind["d_min"] - tup["d_min"]) > 1e-12
        or abs(ind["d_min_from_hi"] - tup["d_min"]) > 1e-12
        or float(parsed_meta["d_min"]) != tup["d_min"]
        or float(tup["metadata_dict"]["d_min"]) != tup["d_min"]
    ):
        raise AssertionError(
            f"{tid}: d_min mismatch ({ind['d_min']}, {tup['d_min']}, {parsed_meta['d_min']})"
        )
    if (
        ind["resolution_tier"] != tup["tier_id"]
        or helper_reso["resolution_tier"] != tup["tier_id"]
    ):
        raise AssertionError(
            f"{tid}: resolution_tier mismatch ({ind['resolution_tier']}, {helper_reso['resolution_tier']}, {tup['tier_id']})"
        )
    return ind


def _verify_target_coordinate_correspondence(tup: dict[str, Any]) -> None:
    """Verify exact 1-to-1 coordinate/sequence/ligand/metal/water/catalytic correspondence (#1609, #1611)."""
    tid = tup["target_id"]
    inv = derive_parent_atom_inventory_from_pdb_bytes(
        tup["model_bytes"],
        model_format="pdb",
        expected_parent_model_sha256=tup["parent_model_sha256"],
    )
    if not inv["parent_bytes_verified"]:
        raise AssertionError(f"{tid}: inv.parent_bytes_verified is False")
    if inv["record_category_scope"] != RECORD_CATEGORY_SCOPE_PROXY:
        raise AssertionError(
            f"{tid}: unexpected record_category_scope {inv['record_category_scope']!r}"
        )
    if (
        inv["biological_classification_status"]
        != BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED
    ):
        raise AssertionError(
            f"{tid}: inv.biological_classification_status must be 'unassessed'"
        )
    if inv["biological_coverage_verified"] is not False:
        raise AssertionError(
            f"{tid}: inv.biological_coverage_verified must be False"
        )

    t16_inv = derive_t16_chain_sequence_inventory(
        model_bytes=tup["model_bytes"],
        expected_model_sha256=tup["parent_model_sha256"],
    )
    if not t16_inv["parent_bytes_verified"] or not t16_inv["source_completeness_verified"]:
        raise AssertionError(f"{tid}: T16 byte completeness flags not True")
    if (
        t16_inv["biological_classification_status"]
        != BIOLOGICAL_CLASSIFICATION_STATUS_UNASSESSED
    ):
        raise AssertionError(
            f"{tid}: t16_inv.biological_classification_status must be 'unassessed'"
        )
    if t16_inv["biological_assembly_completeness_verified"] is not False:
        raise AssertionError(
            f"{tid}: t16_inv.biological_assembly_completeness_verified must be False"
        )

    if t16_inv["observed_protein_chains"] != tup["polymer_chain_ids"]:
        raise AssertionError(
            f"{tid}: observed_protein_chains {t16_inv['observed_protein_chains']} "
            f"!= declared {tup['polymer_chain_ids']}"
        )

    for ch in tup["polymer_chains"]:
        cid = ch["chain_id"]
        if t16_inv["chain_lengths"][cid] != ch["sequence_length"]:
            raise AssertionError(
                f"{tid} chain {cid}: length {t16_inv['chain_lengths'][cid]} "
                f"!= declared {ch['sequence_length']}"
            )
        seq3 = t16_inv["chain_residue_sequences"][cid]
        reconciled_seq1 = "".join(_AA3_TO_1[r3] for r3 in seq3)
        if reconciled_seq1 != ch["sequence"]:
            raise AssertionError(
                f"{tid} chain {cid}: 3-to-1 sequence {reconciled_seq1!r} "
                f"!= declared {ch['sequence']!r}"
            )
        records = t16_inv["chain_residue_records"][cid]
        pos_map = ch["residue_position_map"]
        if len(records) != len(pos_map):
            raise AssertionError(
                f"{tid} chain {cid}: residue_position_map length {len(pos_map)} "
                f"!= chain_residue_records length {len(records)}"
            )
        for pos_idx, (pos_entry, rec_entry) in enumerate(
            zip(pos_map, records), start=1
        ):
            expected_pos = {
                "seq_position": pos_idx,
                "auth_seq_id": rec_entry["resseq"],
                "insertion_code": rec_entry["icode"],
                "residue_id": f"{rec_entry['resseq']}:{rec_entry['icode']}",
            }
            if pos_entry != expected_pos:
                raise AssertionError(
                    (tid, cid, pos_idx, pos_entry, rec_entry)
                )

    # Verify catalytic residue keys against actual chain A ATOM residue records
    chain_a_first4 = [
        [1, "A", r["resseq"], r["icode"], r["resname"]]
        for r in t16_inv["chain_residue_records"]["A"][:4]
    ]
    if tup["catalytic_residue_keys"] != chain_a_first4:
        raise AssertionError(
            (tid, tup["catalytic_residue_keys"], chain_a_first4)
        )

    # Verify ligand residue keys against non-metal non-water HETATM residues in inv
    observed_ligand_keys = [
        list(r["residue_identity_key"])
        for r in inv["nonwater_hetatm_residues"]
        if not r["is_single_heavy_atom_metal_hetatm"]
    ]
    for lig_r in inv["nonwater_hetatm_residues"]:
        if not lig_r["is_single_heavy_atom_metal_hetatm"]:
            if lig_r["unique_heavy_atom_count"] < 6:
                raise AssertionError(
                    (tid, lig_r["residue_identity_key"], lig_r["unique_heavy_atom_count"])
                )
    if tup["ligand_residue_keys"] != observed_ligand_keys:
        raise AssertionError(
            (tid, tup["ligand_residue_keys"], observed_ligand_keys)
        )

    # Verify metal atom keys against modeled_metal_atoms in inv
    observed_metal_keys = [
        list(m["atom_identity_key"]) for m in inv["modeled_metal_atoms"]
    ]
    if tup["metal_atom_keys"] != observed_metal_keys:
        raise AssertionError(
            (tid, tup["metal_atom_keys"], observed_metal_keys)
        )

    # Verify water residue keys against water HETATM records in inv and t16_inv
    observed_water_keys = [
        [1, k[0], k[1], k[2], k[3]] for k in t16_inv["water_residue_keys"]
    ]
    if tup["water_residue_keys"] != observed_water_keys:
        raise AssertionError(
            (tid, tup["water_residue_keys"], observed_water_keys)
        )


class TestStage3NeutralSourcePool(unittest.TestCase):
    """Verify the deterministic 48-target Stage 3 synthetic source pool (Tasks 3610, 3718, 3743, 3757, 3725)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.pool = build_synthetic_stage3_source_pool()
        cls.dev_exclusions = load_development_exclusions()

    def test_deterministic_source_identity_json_summaries_and_result_free_flags(
        self,
    ) -> None:
        pool_again = build_synthetic_stage3_source_pool()
        self.assertEqual(self.pool["schema"], SYNTHETIC_SOURCE_POOL_SCHEMA)
        self.assertEqual(
            self.pool["source_pool_manifest_sha256"],
            pool_again["source_pool_manifest_sha256"],
        )
        # Regression (#1606): separate strict-JSON summary receipts from raw-byte carriers.
        pool_summary_json = canonical_json_bytes(self.pool["summary_receipt"])
        self.assertEqual(
            pool_summary_json,
            canonical_json_bytes(pool_again["summary_receipt"]),
        )
        self.assertEqual(
            stamp_result_free_receipt(self.pool["summary_receipt"]),
            self.pool["summary_receipt"],
        )
        self.assertTrue(self.pool["synthetic_fixture"])
        self.assertFalse(self.pool["held_out_enrolled"])
        self.assertFalse(self.pool["frozen_result_free"])
        self.assertFalse(self.pool["execution_authorized"])
        self.assertFalse(self.pool["outcomes_included"])
        self.assertIsNone(self.pool["selected_identifier"])

        targets = self.pool["targets"]
        self.assertEqual(len(targets), SYNTHETIC_POOL_TARGET_COUNT)
        self.assertEqual(
            self.pool["min_polymer_chain_residues"],
            SYNTHETIC_MIN_POLYMER_CHAIN_RESIDUES,
        )
        self.assertGreaterEqual(self.pool["min_polymer_chain_residues"], 25)

        t1_again = build_synthetic_stage3_target_source_tuple(1)
        self.assertEqual(t1_again["schema"], SYNTHETIC_TARGET_SOURCE_TUPLE_SCHEMA)
        self.assertIsInstance(t1_again["model_bytes"], bytes)
        self.assertIsInstance(t1_again["mtz_bytes"], bytes)
        self.assertIsInstance(t1_again["metadata_bytes"], bytes)
        self.assertEqual(
            canonical_json_bytes(t1_again["target_summary_receipt"]),
            canonical_json_bytes(targets[0]["target_summary_receipt"]),
        )
        self.assertEqual(
            stamp_result_free_receipt(t1_again["target_summary_receipt"]),
            t1_again["target_summary_receipt"],
        )
        # Defensive copy check (#1606): mutating returned tuple does not mutate cached state.
        t1_again["target_id"] = "MUTATED"
        t1_fresh = build_synthetic_stage3_target_source_tuple(1)
        self.assertEqual(t1_fresh["target_id"], "T001")
        self.assertEqual(
            t1_fresh["parent_model_sha256"],
            targets[0]["parent_model_sha256"],
        )
        self.assertEqual(
            t1_fresh["parent_mtz_sha256"],
            targets[0]["parent_mtz_sha256"],
        )
        self.assertEqual(
            t1_fresh["metadata_sha256"],
            targets[0]["metadata_sha256"],
        )

        excluded_accs = set(self.dev_exclusions["excluded_accessions"])
        excluded_hashes = set(self.dev_exclusions["artifact_hash_index"].keys())

        target_ids = [t["target_id"] for t in targets]
        accessions = [t["private_accession"] for t in targets]
        model_shas = [t["parent_model_sha256"] for t in targets]
        mtz_shas = [t["parent_mtz_sha256"] for t in targets]
        meta_shas = [t["metadata_sha256"] for t in targets]

        self.assertEqual(
            target_ids,
            [f"T{i:03d}" for i in range(1, SYNTHETIC_POOL_TARGET_COUNT + 1)],
        )
        self.assertEqual(len(set(accessions)), SYNTHETIC_POOL_TARGET_COUNT)
        self.assertEqual(len(set(model_shas)), SYNTHETIC_POOL_TARGET_COUNT)
        self.assertEqual(len(set(mtz_shas)), SYNTHETIC_POOL_TARGET_COUNT)
        self.assertEqual(len(set(meta_shas)), SYNTHETIC_POOL_TARGET_COUNT)
        self.assertTrue(set(accessions).isdisjoint(excluded_accs))
        all_primary_shas = set(model_shas) | set(mtz_shas) | set(meta_shas)
        self.assertEqual(len(all_primary_shas), SYNTHETIC_POOL_TARGET_COUNT * 3)
        self.assertTrue(all_primary_shas.isdisjoint(excluded_hashes))

    def test_independent_cache_cleared_reconstruction_of_all_48_targets(
        self,
    ) -> None:
        """Regression (#1612): clear both private LRU caches and verify full byte/manifest reconstruction."""
        baseline_pool_manifest_sha = self.pool["source_pool_manifest_sha256"]
        baseline_pool_summary_bytes = canonical_json_bytes(
            self.pool["summary_receipt"]
        )
        baseline_by_tid = {
            t["target_id"]: {
                "model_bytes": bytes(t["model_bytes"]),
                "mtz_bytes": bytes(t["mtz_bytes"]),
                "metadata_bytes": bytes(t["metadata_bytes"]),
                "ligand_cifs": copy.deepcopy(t["ligand_cifs"]),
                "allowed_restraint_bytes_by_id": copy.deepcopy(
                    t["allowed_restraint_bytes_by_id"]
                ),
                "parent_model_sha256": t["parent_model_sha256"],
                "parent_mtz_sha256": t["parent_mtz_sha256"],
                "metadata_sha256": t["metadata_sha256"],
                "target_summary_bytes": canonical_json_bytes(
                    t["target_summary_receipt"]
                ),
            }
            for t in self.pool["targets"]
        }

        _cached_synthetic_target_source_tuple.cache_clear()
        _cached_synthetic_stage3_source_pool.cache_clear()
        self.assertEqual(
            _cached_synthetic_target_source_tuple.cache_info().currsize, 0
        )
        self.assertEqual(
            _cached_synthetic_stage3_source_pool.cache_info().currsize, 0
        )

        rebuilt_pool = build_synthetic_stage3_source_pool()
        self.assertEqual(
            rebuilt_pool["source_pool_manifest_sha256"],
            baseline_pool_manifest_sha,
        )
        self.assertEqual(
            canonical_json_bytes(rebuilt_pool["summary_receipt"]),
            baseline_pool_summary_bytes,
        )
        for t in rebuilt_pool["targets"]:
            tid = t["target_id"]
            expected = baseline_by_tid[tid]
            self.assertEqual(t["model_bytes"], expected["model_bytes"])
            self.assertEqual(t["mtz_bytes"], expected["mtz_bytes"])
            self.assertEqual(t["metadata_bytes"], expected["metadata_bytes"])
            self.assertEqual(t["ligand_cifs"], expected["ligand_cifs"])
            self.assertEqual(
                t["allowed_restraint_bytes_by_id"],
                expected["allowed_restraint_bytes_by_id"],
            )
            self.assertEqual(
                sha256_bytes(t["model_bytes"], field_name="model_bytes"),
                expected["parent_model_sha256"],
            )
            self.assertEqual(
                sha256_bytes(t["mtz_bytes"], field_name="mtz_bytes"),
                expected["parent_mtz_sha256"],
            )
            self.assertEqual(
                sha256_bytes(t["metadata_bytes"], field_name="metadata_bytes"),
                expected["metadata_sha256"],
            )
            self.assertEqual(
                canonical_json_bytes(t["target_summary_receipt"]),
                expected["target_summary_bytes"],
            )

    def test_neutral_raw_contents_and_complete_mtz_headers(self) -> None:
        excluded_accs = set(self.dev_exclusions["excluded_accessions"])
        for tup in self.pool["targets"]:
            tid = tup["target_id"]
            acc = tup["private_accession"]
            pdb_text = tup["model_bytes"].decode("ascii")
            for line in pdb_text.splitlines():
                self.assertFalse(
                    line.startswith(_FORBIDDEN_PDB_HEADER_PREFIXES),
                    msg=f"{tid} PDB contains forbidden header card: {line!r}",
                )
            self.assertIsNone(
                _FORBIDDEN_RAW_TOKEN_RE.search(pdb_text),
                msg=f"{tid} PDB leaks forbidden identity/score token",
            )
            self.assertNotIn(acc, pdb_text)
            for ex_acc in excluded_accs:
                self.assertNotIn(ex_acc, pdb_text)

            for cif_entry in tup["ligand_cifs"]:
                cif_text = cif_entry["bytes"].decode("utf-8")
                self.assertIn("data_comp_LG1", cif_text)
                self.assertIn("_chem_comp_atom.atom_id", cif_text)
                self.assertIn("_chem_comp_bond.atom_id_1", cif_text)
                self.assertNotIn("_atom_site.", cif_text.lower())
                self.assertIsNone(
                    _FORBIDDEN_RAW_TOKEN_RE.search(cif_text),
                    msg=f"{tid} ligand CIF leaks forbidden identity/score token",
                )
                self.assertNotIn(acc, cif_text)

            mtz_bytes = tup["mtz_bytes"]
            self.assertEqual(mtz_bytes[-80:], f"{'END':<80s}".encode("ascii"))
            _header_offset, cards = _mtz_headers(mtz_bytes)
            # Regression (#1605): SYMINF uses Gemmi point_group_hm() -> PG222 and passes mtz_crystallographic_context.
            cryst_ctx = mtz_crystallographic_context(mtz_bytes)
            self.assertEqual(cryst_ctx["symmetry"]["point_group"], "222")
            self.assertEqual(cryst_ctx["symmetry"]["space_group_number"], 19)
            self.assertTrue(any(c.startswith("VERS MTZ:V1.1") for c in cards))
            self.assertTrue(
                any(c.split() == ["SORT", "1", "2", "3", "0", "0"] for c in cards)
            )
            self.assertTrue(any(c.startswith("RESO ") for c in cards))
            self.assertTrue(any(c.startswith("PROJECT ") for c in cards))
            self.assertTrue(any(c.startswith("CRYSTAL ") for c in cards))
            self.assertTrue(any(c.startswith("DATASET ") for c in cards))
            self.assertTrue(any(c.startswith("DCELL ") for c in cards))
            self.assertTrue(any(c.startswith("DWAVEL ") for c in cards))
            for card in cards:
                if card.startswith(("TITLE", "PROJECT", "CRYSTAL", "DATASET")):
                    self.assertIsNone(
                        _FORBIDDEN_RAW_TOKEN_RE.search(card),
                        msg=f"{tid} MTZ card leaks forbidden identity/score token: {card!r}",
                    )
                    self.assertNotIn(acc, card)

    def test_all_48_independent_mtz_resolution_and_asu_completeness_plus_negatives(
        self,
    ) -> None:
        """Regression (#1607, #1613): independent HKL/cell d_min and full ASU completeness across all 48 MTZs."""
        observed_tier_counts = {tier: 0 for tier in TIER_IDS}
        for tup in self.pool["targets"]:
            tid = tup["target_id"]
            ind = _verify_target_mtz_and_metadata_correspondence(tup)
            helper_reso = extract_serialized_mtz_resolution_summary(
                tup["mtz_bytes"]
            )
            self.assertEqual(ind["unexpected_count"], 0, msg=tid)
            self.assertEqual(
                ind["observed_count"],
                tup["observed_unique_asu_count"],
                msg=tid,
            )
            self.assertEqual(
                ind["expected_count"],
                tup["expected_unique_asu_count"],
                msg=tid,
            )
            self.assertEqual(
                ind["missing_count"],
                tup["missing_unique_asu_count"],
                msg=tid,
            )
            self.assertEqual(
                ind["expected_count"],
                helper_reso["expected_unique_asu_count"],
                msg=tid,
            )
            self.assertAlmostEqual(
                ind["overall_completeness_percent"],
                tup["overall_completeness_percent"],
                places=12,
                msg=tid,
            )
            self.assertAlmostEqual(
                ind["overall_completeness_percent"],
                tup["metadata_dict"]["overall_completeness_percent"],
                places=12,
                msg=tid,
            )
            self.assertGreaterEqual(
                ind["overall_completeness_percent"], 90.0, msg=tid
            )
            self.assertLessEqual(
                ind["overall_completeness_percent"], 100.0, msg=tid
            )

            self.assertAlmostEqual(
                ind["d_min"], tup["d_min"], places=12, msg=tid
            )
            self.assertAlmostEqual(
                ind["d_min_from_hi"], tup["d_min"], places=12, msg=tid
            )
            self.assertEqual(tup["metadata_dict"]["d_min"], tup["d_min"])
            self.assertEqual(ind["resolution_tier"], tup["tier_id"], msg=tid)
            self.assertEqual(
                helper_reso["resolution_tier"], tup["tier_id"], msg=tid
            )
            observed_tier_counts[ind["resolution_tier"]] += 1

        self.assertEqual(
            observed_tier_counts,
            {tier: SYNTHETIC_POOL_TARGETS_PER_TIER for tier in TIER_IDS},
        )
        self.assertLess(self.pool["targets_by_id"]["T001"]["d_min"], 1.10)
        self.assertGreaterEqual(
            self.pool["targets_by_id"]["T013"]["d_min"], 1.10
        )
        self.assertLess(self.pool["targets_by_id"]["T013"]["d_min"], 1.50)
        self.assertGreaterEqual(
            self.pool["targets_by_id"]["T025"]["d_min"], 1.50
        )
        self.assertLess(self.pool["targets_by_id"]["T025"]["d_min"], 2.80)
        self.assertGreaterEqual(
            self.pool["targets_by_id"]["T037"]["d_min"], 2.80
        )

        # Negative 1 (#1613): omitting 120 interior allowed work rows drops physical completeness below 90%.
        t1_mtz = self.pool["targets_by_id"]["T001"]["mtz_bytes"]
        undercomplete_mtz = _remove_interior_work_rows_from_mtz(
            t1_mtz,
            remove_count=120,
        )
        ind_under = _independent_mtz_asu_completeness_audit(undercomplete_mtz)
        self.assertLess(ind_under["overall_completeness_percent"], 90.0)
        with self.assertRaisesRegex(
            ValueError,
            "physical reciprocal-ASU completeness",
        ):
            extract_serialized_mtz_resolution_summary(undercomplete_mtz)

        # Negative 2 (#1613): stale/mismatched in-range metadata percentage (99.99) vs serialized MTZ
        # completeness fails the shared correspondence verification path after updating metadata_bytes
        # and metadata_sha256, and < 90.0% completeness is rejected by audit_candidate.
        t1_stale = copy.deepcopy(self.pool["targets_by_id"]["T001"])
        t1_stale["metadata_dict"]["overall_completeness_percent"] = 99.99
        t1_stale["metadata_bytes"] = canonical_json_bytes(
            t1_stale["metadata_dict"]
        )
        t1_stale["metadata_sha256"] = sha256_bytes(
            t1_stale["metadata_bytes"],
            field_name="T001.stale.metadata_bytes",
        )
        with self.assertRaisesRegex(
            AssertionError,
            r"T001: metadata overall_completeness_percent 99\.99 != serialized MTZ completeness",
        ):
            _verify_target_mtz_and_metadata_correspondence(t1_stale)

        t1_copy = copy.deepcopy(self.pool["targets_by_id"]["T001"])
        low_meta_dict = copy.deepcopy(t1_copy["metadata_dict"])
        low_meta_dict["overall_completeness_percent"] = 81.29
        low_meta_bytes = canonical_json_bytes(low_meta_dict)
        with self.assertRaisesRegex(
            ValueError,
            "overall_completeness_percent",
        ):
            audit_candidate(
                target_id=t1_copy["target_id"],
                accession=t1_copy["private_accession"],
                model_bytes=t1_copy["model_bytes"],
                mtz_bytes=t1_copy["mtz_bytes"],
                metadata_bytes=low_meta_bytes,
                ligand_cifs=t1_copy["ligand_cifs"],
                mtz_selectors=t1_copy["mtz_selectors"],
                dev_exclusions=self.dev_exclusions,
            )

        # Positive control (#1613 / 4014 / 4092): finite zero (0.0, -0.0) and negative (-12.5) FOBS with positive finite SIGFOBS remain eligible.
        t1_ind = _independent_mtz_asu_completeness_audit(t1_mtz)
        self.assertEqual(t1_ind["observed_count"], 1112)
        zero_neg_f_mtz = _mutate_mtz_column_words_with_coherent_headers(
            t1_mtz,
            col_label="FOBS",
            new_values_by_row={0: 0.0, 1: -0.0, 2: -12.5},
        )
        zero_neg_summary = extract_serialized_mtz_resolution_summary(
            zero_neg_f_mtz
        )
        self.assertEqual(
            zero_neg_summary["observed_unique_asu_count"],
            t1_ind["observed_count"],
        )
        self.assertEqual(
            zero_neg_summary["expected_unique_asu_count"],
            t1_ind["expected_count"],
        )
        self.assertEqual(
            zero_neg_summary["missing_unique_asu_count"],
            t1_ind["missing_count"],
        )
        self.assertAlmostEqual(
            zero_neg_summary["overall_completeness_percent"],
            t1_ind["overall_completeness_percent"],
            places=12,
        )

        # Negative 3 (#1613 / 4009 / 4014): NaN FOBS on all non-extrema rows preserving original COLUMN FOBS extrema (only 2 usable rows) fails closed.
        t1_obs = mtz_observations(t1_mtz, ("FOBS", "SIGFOBS"))
        t1_f_vals = [
            float(struct.unpack("<f", words[0])[0])
            for words in t1_obs.values()
        ]
        min_f_row = t1_f_vals.index(min(t1_f_vals))
        max_f_row = t1_f_vals.index(max(t1_f_vals))
        nan_non_extrema_map = {
            r_idx: float("nan")
            for r_idx in range(len(t1_f_vals))
            if r_idx not in {min_f_row, max_f_row}
        }
        nan_f_preserving_extrema_mtz = (
            _mutate_mtz_column_words_with_coherent_headers(
                t1_mtz,
                col_label="FOBS",
                new_values_by_row=nan_non_extrema_map,
            )
        )
        _, orig_cards = _mtz_headers(t1_mtz)
        _, nan_cards = _mtz_headers(nan_f_preserving_extrema_mtz)
        self.assertEqual(
            next(c for c in nan_cards if c.startswith("COLUMN FOBS ")),
            next(c for c in orig_cards if c.startswith("COLUMN FOBS ")),
        )
        with self.assertRaisesRegex(
            ValueError,
            r"Serialized MTZ contains non-finite selected FOBS observation \(nan\) at reflection",
        ):
            extract_serialized_mtz_resolution_summary(
                nan_f_preserving_extrema_mtz
            )

        # Negative 4 (#1613 / 4009 / 4014): all-zero SIGFOBS with coherent COLUMN SIGFOBS extrema (0 usable observations) fails closed.
        all_zero_sigf_mtz = _mutate_mtz_column_words_with_coherent_headers(
            t1_mtz,
            col_label="SIGFOBS",
            fill_value=0.0,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"Serialized MTZ contains non-finite or non-positive selected SIGFOBS observation \(0\.0\) at reflection",
        ):
            extract_serialized_mtz_resolution_summary(all_zero_sigf_mtz)

        # Negative 5 (#1613 / 4014): non-finite FOBS (inf, -inf) and non-finite/non-positive SIGFOBS (nan, inf, -inf, -0.0, -1.25) fail closed.
        for bad_f in (float("inf"), float("-inf")):
            bad_f_mtz = _mutate_mtz_column_words_with_coherent_headers(
                t1_mtz,
                col_label="FOBS",
                new_values_by_row={5: bad_f},
            )
            with self.assertRaisesRegex(
                ValueError,
                r"Serialized MTZ contains non-finite selected FOBS observation \((?:inf|-inf)\) at reflection",
            ):
                extract_serialized_mtz_resolution_summary(bad_f_mtz)

        for bad_sigf in (
            float("nan"),
            float("inf"),
            float("-inf"),
            -0.0,
            -1.25,
        ):
            bad_sigf_mtz = _mutate_mtz_column_words_with_coherent_headers(
                t1_mtz,
                col_label="SIGFOBS",
                new_values_by_row={5: bad_sigf},
            )
            with self.assertRaisesRegex(
                ValueError,
                r"Serialized MTZ contains non-finite or non-positive selected SIGFOBS observation \((?:nan|inf|-inf|0\.0|-0\.0|-1\.25)\) at reflection",
            ):
                extract_serialized_mtz_resolution_summary(bad_sigf_mtz)

    def test_supported_symmetry_setting_operator_and_cell_metric_guards(
        self,
    ) -> None:
        """Regression (#1613, #1614, #1615, 3764): fail closed on P1, P1121, P4, non-orthogonal cells, and P222 SYMM swap."""
        # Canonical positive: standard P 21 21 21 orthorhombic
        canonical_mtz = build_complete_neutral_mtz_bytes(
            target_index=1,
            spacegroup_hm="P 21 21 21",
        )
        canonical_summary = extract_serialized_mtz_resolution_summary(
            canonical_mtz
        )
        self.assertEqual(canonical_summary["space_group_number"], 19)
        self.assertEqual(canonical_summary["space_group_hm"], "P 21 21 21")
        self.assertEqual(canonical_summary["point_group_hm"], "222")
        self.assertGreaterEqual(
            canonical_summary["overall_completeness_percent"], 90.0
        )

        # Constructor unsupported space groups / settings / non-orthogonal cell (#1613, #1614, #1615)
        for bad_sg in ("P 1", "P 1 1 21", "P 4", "P 2 21 21"):
            with self.assertRaisesRegex(
                ValueError,
                "unsupported synthetic fixture",
            ):
                build_complete_neutral_mtz_bytes(
                    target_index=1,
                    spacegroup_hm=bad_sg,
                )

        with self.assertRaisesRegex(
            ValueError,
            "unsupported non-orthorhombic unit cell angles",
        ):
            build_complete_neutral_mtz_bytes(
                target_index=1,
                spacegroup_hm="P 21 21 21",
                cell_params=(42.0, 51.0, 63.0, 90.0, 95.0, 90.0),
            )

        # Serialized extractor unsupported space groups / settings / operator content / cell angles
        _, base_cards = _mtz_headers(canonical_mtz)
        non_symm_cards = [
            c
            for c in base_cards
            if not c.startswith(("SYMINF ", "SYMM "))
        ]
        syminf_pos = next(
            i for i, c in enumerate(base_cards) if c.startswith("SYMINF ")
        )

        def _with_sym(syminf: str, symm_list: list[str]) -> bytes:
            custom_cards = (
                non_symm_cards[:syminf_pos]
                + [syminf, *symm_list]
                + non_symm_cards[syminf_pos:]
            )
            return _replace_mtz_header_cards(canonical_mtz, custom_cards)

        # 1. Serialized P 1 (#1613)
        p1_mtz = _with_sym("SYMINF 1 1 P 1 'P 1' PG1", ["SYMM X,Y,Z"])
        with self.assertRaisesRegex(
            ValueError,
            "unsupported serialized MTZ symmetry",
        ):
            extract_serialized_mtz_resolution_summary(p1_mtz)

        # 2. Serialized P 1 1 21 alternate setting (#1614)
        p1121_mtz = _with_sym(
            "SYMINF 2 2 P 4 'P 1 1 21' PG2",
            ["SYMM X,Y,Z", "SYMM -X,-Y,Z+1/2"],
        )
        with self.assertRaisesRegex(
            ValueError,
            "unsupported serialized MTZ symmetry",
        ):
            extract_serialized_mtz_resolution_summary(p1121_mtz)

        # 3. Serialized P 4 on unequal orthorhombic axes (#1615)
        p4_mtz = _with_sym(
            "SYMINF 4 4 P 75 'P 4' PG4",
            ["SYMM X,Y,Z", "SYMM -X,-Y,Z", "SYMM -Y,X,Z", "SYMM Y,-X,Z"],
        )
        with self.assertRaisesRegex(
            ValueError,
            "unsupported serialized MTZ symmetry",
        ):
            extract_serialized_mtz_resolution_summary(p4_mtz)

        # 4. Evidence 3764 operator-content negative (#1614):
        # Keep SYMINF 4 4 P 19 'P 21 21 21' PG222 unchanged, replace only the four SYMM cards with P 2 2 2 operators.
        orig_syminf = next(c for c in base_cards if c.startswith("SYMINF "))
        p222_ops_with_p212121_syminf = _with_sym(
            orig_syminf,
            ["SYMM X,Y,Z", "SYMM -X,-Y,Z", "SYMM -X,Y,-Z", "SYMM X,-Y,-Z"],
        )
        with self.assertRaisesRegex(
            ValueError,
            "unsupported serialized MTZ symmetry",
        ):
            extract_serialized_mtz_resolution_summary(
                p222_ops_with_p212121_syminf
            )

        # 5. Serialized non-orthorhombic cell angles (#1613 / #1615)
        skew_cards: list[str] = []
        for c in base_cards:
            if c.startswith("CELL "):
                parts = c.split()
                skew_cards.append(
                    f"CELL {parts[1]} {parts[2]} {parts[3]} 90.0000 95.0000 90.0000"
                )
            elif c.startswith("DCELL "):
                parts = c.split()
                skew_cards.append(
                    f"DCELL {parts[1]} {parts[2]} {parts[3]} {parts[4]} 90.0000 95.0000 90.0000"
                )
            else:
                skew_cards.append(c)
        skew_mtz = _replace_mtz_header_cards(canonical_mtz, skew_cards)
        with self.assertRaisesRegex(
            ValueError,
            "unsupported serialized MTZ unit cell",
        ):
            extract_serialized_mtz_resolution_summary(skew_mtz)

    def test_all_48_coordinate_inventories_t16_sequences_and_mutation_negatives(
        self,
    ) -> None:
        """Regression (#1608, #1609, #1611): parse all 48 models, verify exact keys, and test two mutation negatives."""
        for tup in self.pool["targets"]:
            tid = tup["target_id"]
            for ch in tup["polymer_chains"]:
                self.assertGreaterEqual(ch["sequence_length"], 25)
                self.assertEqual(len(ch["sequence"]), ch["sequence_length"])
                self.assertEqual(
                    len(ch["residue_position_map"]),
                    ch["sequence_length"],
                )
                self.assertTrue(ch["mmseqs2_sequence_screen_eligible"])

            # Regression (#1608): allowed_restraints matches exact 4-key custody descriptor contract.
            norm_restraints, restraints_digest = (
                _normalize_and_validate_allowed_restraints(
                    tup["allowed_restraints"],
                    allowed_restraint_bytes_by_id=tup[
                        "allowed_restraint_bytes_by_id"
                    ],
                    context=tid,
                )
            )
            self.assertEqual(norm_restraints, tup["allowed_restraints"])
            self.assertEqual(
                restraints_digest,
                tup["allowed_restraints_digest_sha256"],
            )

            holo_spec = tup["holo_metal_spec"]
            if holo_spec["has_organic_ligand"]:
                self.assertEqual(len(tup["ligand_cifs"]), 1)
                self.assertEqual(len(tup["allowed_restraints"]), 1)
                self.assertEqual(
                    set(tup["allowed_restraints"][0].keys()),
                    {"restraint_id", "relpath", "sha256", "byte_length"},
                )
                self.assertEqual(len(tup["ligand_residue_keys"]), 1)
                self.assertIn("LG1", holo_spec["bound_component_ids"])
            else:
                self.assertEqual(len(tup["ligand_cifs"]), 0)
                self.assertEqual(len(tup["allowed_restraints"]), 0)
                self.assertEqual(len(tup["ligand_residue_keys"]), 0)

            if holo_spec["has_metal_site"]:
                self.assertEqual(len(tup["metal_atom_keys"]), 1)
                self.assertIn("ZN", holo_spec["bound_component_ids"])
            else:
                self.assertEqual(len(tup["metal_atom_keys"]), 0)

            if tid in REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS:
                self.assertEqual(tup["polymer_chain_ids"], ["A", "B"])
                self.assertEqual(len(tup["polymer_chains"]), 2)
            else:
                self.assertEqual(tup["polymer_chain_ids"], ["A"])
                self.assertEqual(len(tup["polymer_chains"]), 1)

            # Parse every single one of the 48 models and verify all residue/ligand/metal/water/catalytic keys (#1611)
            _verify_target_coordinate_correspondence(tup)

        # Negative 1 (#1611): same-length residue identity substitution on non-representative target T003.
        self.assertNotIn("T003", REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS)
        self.assertNotIn("T003", REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS)
        t3_sub = copy.deepcopy(self.pool["targets_by_id"]["T003"])
        t3_sub["polymer_chains"][0]["residue_position_map"][0][
            "auth_seq_id"
        ] = 999
        with self.assertRaises(AssertionError) as sub_ctx:
            _verify_target_coordinate_correspondence(t3_sub)
        self.assertIn("999", str(sub_ctx.exception))

        # Negative 2 (#1611): non-representative ligand removal on T003 constructed BEFORE hashing
        # so derive_parent_atom_inventory_from_pdb_bytes setup succeeds and correspondence check fails.
        t3_nolig = copy.deepcopy(self.pool["targets_by_id"]["T003"])
        nolig_lines = [
            line
            for line in t3_nolig["model_bytes"].decode("ascii").splitlines()
            if not (line.startswith("HETATM") and line[17:20].strip() == "LG1")
        ]
        nolig_bytes = ("\n".join(nolig_lines) + "\n").encode("ascii")
        t3_nolig["model_bytes"] = nolig_bytes
        t3_nolig["parent_model_sha256"] = sha256_bytes(
            nolig_bytes,
            field_name="T003.nolig.model_bytes",
        )
        with self.assertRaises(AssertionError) as nolig_ctx:
            _verify_target_coordinate_correspondence(t3_nolig)
        self.assertIn("LG1", str(nolig_ctx.exception))

    def test_raw_admission_cohort_quotas_and_rsleep_transform(self) -> None:
        t1 = self.pool["targets_by_id"]["T001"]
        cand_receipt = audit_candidate(
            target_id=t1["target_id"],
            accession=t1["private_accession"],
            model_bytes=t1["model_bytes"],
            mtz_bytes=t1["mtz_bytes"],
            metadata_bytes=t1["metadata_bytes"],
            ligand_cifs=t1["ligand_cifs"],
            mtz_selectors=t1["mtz_selectors"],
            dev_exclusions=self.dev_exclusions,
            expected_model_sha256=t1["parent_model_sha256"],
            expected_mtz_sha256=t1["parent_mtz_sha256"],
            expected_metadata_sha256=t1["metadata_sha256"],
        )
        self.assertEqual(cand_receipt["target_id"], "T001")
        self.assertEqual(cand_receipt["resolution_tier"], "T1")
        self.assertTrue(cand_receipt["synthetic_fixture"])
        self.assertFalse(cand_receipt["held_out_enrolled"])

        cohort_candidates = extract_intake_cohort_candidates(self.pool)
        quota_receipt = validate_cohort_quotas(
            cohort_candidates,
            dev_exclusions=self.dev_exclusions,
        )
        self.assertTrue(quota_receipt["quota_contract_valid"])
        self.assertEqual(
            quota_receipt["total_candidates"],
            SYNTHETIC_POOL_TARGET_COUNT,
        )
        self.assertEqual(
            quota_receipt["tier_counts"],
            {tier: SYNTHETIC_POOL_TARGETS_PER_TIER for tier in TIER_IDS},
        )
        self.assertEqual(
            quota_receipt["tier_holo_or_metalloprotein_counts"],
            {tier: SYNTHETIC_POOL_HOLO_TARGETS_PER_TIER for tier in TIER_IDS},
        )
        self.assertEqual(
            quota_receipt["total_holo_or_metalloprotein_count"],
            SYNTHETIC_POOL_TOTAL_HOLO_TARGETS,
        )
        self.assertFalse(quota_receipt["held_out_enrolled"])
        self.assertFalse(quota_receipt["frozen_result_free"])

        # Representative ancillary-column MTZ target (T001) vs 6-column hygienic target (T002) (#1610)
        self.assertIn("T001", REPRESENTATIVE_ANCILLARY_MTZ_TARGET_IDS)
        self.assertNotIn("T002", REPRESENTATIVE_ANCILLARY_MTZ_TARGET_IDS)
        for tid, expect_already_hygienic in (("T001", False), ("T002", True)):
            tup = self.pool["targets_by_id"][tid]
            sel = tup["mtz_selectors"]
            plan = plan_rsleep_partition(
                tup["mtz_bytes"],
                expected_parent_mtz_sha256=tup["parent_mtz_sha256"],
                input_labels=(
                    sel["f_label"],
                    sel["sigf_label"],
                    sel["free_flag_label"],
                ),
                flag_values=sel["valid_flag_set"],
                free_value=sel["test_flag_value"],
                synthetic_fixture=True,
            )
            self.assertTrue(plan["synthetic_fixture"])
            self.assertFalse(plan["physical_derivative_created"])
            self.assertFalse(plan["held_out_enrolled"])
            self.assertFalse(plan["frozen_result_free"])

            tx = transform_rsleep_mtz_derivative(
                tup["mtz_bytes"],
                plan,
                expected_parent_mtz_sha256=tup["parent_mtz_sha256"],
            )
            manifest = tx["transformation_manifest"]
            self.assertEqual(
                manifest["schema"],
                RSLEEP_TRANSFORMATION_MANIFEST_SCHEMA,
            )
            self.assertTrue(manifest["synthetic_fixture"])
            self.assertTrue(manifest["physical_derivative_created"])
            self.assertEqual(
                manifest["parent_already_hygienic"],
                expect_already_hygienic,
            )
            self.assertEqual(
                manifest["dedicated_hygiene_control_required"],
                not expect_already_hygienic,
            )
            self.assertEqual(
                manifest["control_reuses_exact_parent_bytes"],
                expect_already_hygienic,
            )
            for false_flag in (
                "held_out_enrolled",
                "frozen_result_free",
                "execution_authorized",
                "outcomes_included",
                "custodian_enclave_locked",
                "custodian_access_controls_assessed",
            ):
                self.assertIs(manifest[false_flag], False)

            counts = manifest["counts"]
            self.assertEqual(counts["parent_raw_rows"], plan["counts"]["raw_rows"])
            self.assertEqual(counts["parent_work_rows"], plan["counts"]["work_rows"])
            self.assertEqual(counts["parent_free_rows"], plan["counts"]["free_rows"])
            self.assertEqual(
                counts["withheld_sleep_rows"], plan["counts"]["sleep_rows"]
            )
            self.assertEqual(
                counts["derivative_raw_rows"],
                counts["parent_raw_rows"] - counts["withheld_sleep_rows"],
            )
            self.assertEqual(
                counts["derivative_retained_work_rows"],
                counts["parent_work_rows"] - counts["withheld_sleep_rows"],
            )
            self.assertEqual(
                counts["derivative_free_rows"], counts["parent_free_rows"]
            )
            self.assertEqual(
                counts["control_raw_rows"], counts["parent_raw_rows"]
            )

            audit_rec = audit_rsleep_mtz_derivative(
                tup["mtz_bytes"],
                tx["common_analysis_derivative_bytes"],
                tx["hygiene_matched_pre_rsleep_control_bytes"],
                plan_receipt=plan,
                expected_parent_mtz_sha256=tup["parent_mtz_sha256"],
                transformation_manifest=manifest,
            )
            self.assertEqual(
                audit_rec["schema"],
                RSLEEP_BYTE_AUDIT_RECEIPT_SCHEMA,
            )
            self.assertEqual(
                audit_rec["stage3_status"],
                "rsleep_derivative_and_control_byte_audit_passed",
            )
            self.assertTrue(audit_rec["synthetic_fixture"])
            deriv_audit = audit_rec["common_analysis_derivative_audit"]
            ctrl_audit = audit_rec["hygiene_matched_pre_rsleep_control_audit"]
            self.assertTrue(deriv_audit["source_row_order_preserved"])
            self.assertTrue(deriv_audit["binary32_integer_words_preserved"])
            self.assertTrue(
                deriv_audit["gemmi_readback"]["gemmi_readback_verified"]
            )
            self.assertIsNotNone(ctrl_audit)
            self.assertTrue(ctrl_audit["source_row_order_preserved"])
            self.assertTrue(ctrl_audit["binary32_integer_words_preserved"])
            self.assertTrue(
                ctrl_audit["gemmi_readback"]["gemmi_readback_verified"]
            )
            if expect_already_hygienic:
                self.assertEqual(
                    tx["hygiene_matched_pre_rsleep_control_bytes"],
                    tup["mtz_bytes"],
                )
            else:
                self.assertNotEqual(
                    tx["hygiene_matched_pre_rsleep_control_bytes"],
                    tup["mtz_bytes"],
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
                    manifest["column_hygiene"][
                        "stripped_ancillary_column_labels"
                    ],
                    ["PHIC", "FOM"],
                )


class TestStage3SourceContractAssemblies(unittest.TestCase):
    """Focused tests for internal Stage 3 source-contract assemblies and cross-component joins (Task 3611)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.assemblies = assemble_all_stage3_source_contracts()
        cls.pool = cls.assemblies["source_pool"]

    def test_end_to_end_source_contract_assemblies_and_cross_component_joins(
        self,
    ) -> None:
        asm = self.assemblies
        self.assertEqual(
            asm["schema"], STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA
        )
        self.assertTrue(asm["synthetic_fixture"])
        for false_flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
        ):
            self.assertIs(asm[false_flag], False)
        self.assertIsNone(asm["selected_identifier"])

        verified_summary = verify_stage3_source_contract_assemblies(asm)
        self.assertEqual(verified_summary, asm["summary_receipt"])

        # 1. Intake + quota + 23 dev exclusions (#1616, #1617)
        intake = asm["intake_and_quota"]
        self.assertEqual(
            len(intake["candidate_receipts"]), SYNTHETIC_POOL_TARGET_COUNT
        )
        self.assertEqual(
            len(intake["dev_exclusions_receipt"]["excluded_accessions"]),
            TOTAL_EXCLUDED_ACCESSIONS,
        )
        self.assertEqual(
            intake["dev_exclusions_manifest_sha256"],
            COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
        )
        self.assertEqual(
            intake["dev_exclusions_receipt"]["manifest_sha256"],
            COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
        )
        self.assertEqual(
            intake["dev_exclusions_raw_file_sha256"],
            intake["dev_exclusions_source_sha256"],
        )
        self.assertEqual(
            intake["dev_exclusions_raw_file_sha256"],
            intake["dev_exclusions_receipt"]["raw_file_sha256"],
        )
        self.assertNotEqual(
            intake["dev_exclusions_raw_file_sha256"],
            COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
        )
        quota_by_tid = {
            c["target_id"]: c
            for c in intake["cohort_quota_receipt"]["candidates"]
        }
        for tid, expected_count, expected_lig_sha in (
            (
                "T001",
                1,
                "447c30fd505d09e3ae8058e3285cf1908ecf7f4082e306ec7d19690b28357329",
            ),
            (
                "T002",
                1,
                "1d1e0a302ae2da19af43a5c5b759fec2f0458a7542ac9f21de4f594810457382",
            ),
            (
                "T006",
                0,
                "7f8d66c35482796a3d1459b7b80d11e0f9472b5fd895770e67796b4815099e36",
            ),
        ):
            self.assertEqual(
                len(self.pool["targets_by_id"][tid]["ligand_cifs"]),
                expected_count,
            )
            self.assertEqual(
                intake["candidate_receipts_by_target_id"][tid][
                    "parent_ligand_cif_sha256"
                ],
                expected_lig_sha,
            )
            self.assertEqual(
                intake["candidate_receipts_by_target_id"][tid][
                    "parent_ligand_cif_sha256"
                ],
                quota_by_tid[tid]["parent_ligand_cif_sha256"],
            )
        self.assertTrue(intake["cohort_quota_receipt"]["quota_contract_valid"])

        # 2. Dedup full 48+23 plan vs bounded 2+23 parser-example lineage
        dedup = asm["dedup"]
        full_plan_asm = dedup["full_cohort_plan_assembly"]
        self.assertEqual(
            len(full_plan_asm["inventory_source_dict"]["candidate_targets"]),
            SYNTHETIC_POOL_TARGET_COUNT,
        )
        self.assertEqual(
            len(
                full_plan_asm["inventory_source_dict"]["development_exclusions"]
            ),
            TOTAL_EXCLUDED_ACCESSIONS,
        )
        self.assertEqual(
            full_plan_asm["inventory_source_dict"][
                "domain_decomposition_policy"
            ]["policy_status"],
            "unresolved_pending_freeze",
        )
        self.assertEqual(
            len(full_plan_asm["pair_plan_receipt"]["usalign_domain_domain_comparisons"]),
            0,
        )

        bounded_asm = dedup["bounded_parser_example_assembly"]
        self.assertEqual(
            bounded_asm["candidate_target_ids"],
            list(BOUNDED_DEDUP_EXAMPLE_CANDIDATE_TARGET_IDS),
        )
        self.assertEqual(
            len(bounded_asm["mmseqs2_evidence_bundle"]["invocations"]), 3
        )
        expected_usalign_count = len(
            bounded_asm["pair_plan_receipt"][
                "usalign_chain_chain_comparisons"
            ]
        ) + len(
            bounded_asm["pair_plan_receipt"][
                "usalign_domain_domain_comparisons"
            ]
        )
        self.assertEqual(
            len(bounded_asm["usalign_comparison_evidences"]),
            expected_usalign_count,
        )
        lin_rec = bounded_asm["lineage_receipt"]
        self.assertIs(lin_rec["contract_valid"], True)
        self.assertIs(lin_rec["comparison_evidence_complete"], True)
        self.assertIs(lin_rec["source_inventory_complete"], False)
        self.assertIs(lin_rec["sequence_fold_dedup_verified"], False)
        self.assertIs(lin_rec["execution_verified"], False)
        self.assertIs(lin_rec["native_format_verified"], False)

        # 3. R_sleep all-48 materialization including ancillary-column targets
        rsleep = asm["rsleep"]
        self.assertEqual(len(rsleep["targets"]), SYNTHETIC_POOL_TARGET_COUNT)
        self.assertEqual(
            rsleep["ancillary_hygiene_target_ids"],
            list(REPRESENTATIVE_ANCILLARY_MTZ_TARGET_IDS),
        )
        self.assertEqual(len(rsleep["already_hygienic_target_ids"]), 44)
        for rs_b in rsleep["targets"]:
            self.assertIs(
                rs_b["plan_receipt"]["physical_derivative_created"], False
            )
            self.assertIs(
                rs_b["transformation_manifest"]["physical_derivative_created"],
                True,
            )

        # 4. Active-site (U11) representative stacks and 20-target holo coverage ledger (#1618, #1619)
        active_site = asm["active_site"]
        self.assertEqual(
            list(active_site["materialized_by_target_id"].keys()),
            list(REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS),
        )
        self.assertEqual(len(active_site["materialized_targets"]), 7)
        holo_ledger = active_site["holo_coverage_ledger"]
        self.assertEqual(
            holo_ledger["total_quota_holo_or_metalloprotein_targets"],
            SYNTHETIC_POOL_TOTAL_HOLO_TARGETS,
        )
        self.assertEqual(holo_ledger["materialized_count"], 6)
        self.assertEqual(holo_ledger["unresolved_count"], 14)
        self.assertEqual(
            holo_ledger["materialized_target_ids"],
            ["T001", "T002", "T004", "T013", "T025", "T037"],
        )
        self.assertEqual(holo_ledger["materialized_apo_target_ids"], ["T006"])
        self.assertEqual(len(holo_ledger["unresolved_target_ids"]), 14)
        for tid, mat in active_site["materialized_by_target_id"].items():
            in_rec = intake["candidate_receipts_by_target_id"][tid]
            self.assertEqual(mat["d_min"], in_rec["d_min"])
            self.assertEqual(
                mat["target_metadata_contract_record"]["d_min"],
                in_rec["d_min"],
            )
            self.assertEqual(
                mat["target_metadata_contract_record"]["parent_mtz_sha256"],
                in_rec["parent_mtz_sha256"],
            )
            self.assertEqual(
                len(mat["annotation_document"]["attested_polymer_residue_keys"]),
                mat["inventory_record"]["atom_record_residue_count"],
            )
            self.assertIs(mat["registry_record"]["prefreeze_ready"], False)
            self.assertIs(
                mat["registry_record"]["u11_symmetry_expansion_complete"],
                False,
            )

        # 5. Evaluators (reciprocal, heavy-atom, T05/covalent, T16) (#1618, #1620)
        evaluators = asm["evaluators"]
        self.assertEqual(
            list(evaluators["reciprocal_by_target_id"].keys()),
            list(REPRESENTATIVE_RECIPROCAL_EVALUATOR_TARGET_IDS),
        )
        for tid, rec_b in evaluators["reciprocal_by_target_id"].items():
            self.assertEqual(
                set(rec_b["intake_flag_selector_binding"].keys()),
                {"free_flag_label", "valid_flag_set", "test_flag_value"},
            )
            self.assertIsNone(
                rec_b["contract_receipt"]["bin_domain_declaration"]
            )
            self.assertIs(
                rec_b["contract_receipt"]["trial_r_values_computed"], False
            )
            self.assertEqual(
                rec_b["verification_receipt"]["schema"],
                RECIPROCAL_SPACE_EVALUATORS_VERIFY_RECEIPT_SCHEMA,
            )
            self.assertEqual(
                rec_b["verification_receipt"]["contract_receipt_sha256"],
                rec_b["contract_receipt"]["contract_receipt_sha256"],
            )
            self.assertNotEqual(
                rec_b["verification_receipt"],
                rec_b["contract_receipt"],
            )

        self.assertEqual(
            list(evaluators["heavy_atom_by_target_id"].keys()),
            list(REPRESENTATIVE_HEAVY_ATOM_EVALUATOR_TARGET_IDS),
        )
        self.assertEqual(
            list(evaluators["t05_covalent_by_target_id"].keys()),
            list(REPRESENTATIVE_T05_COVALENT_EVALUATOR_TARGET_IDS),
        )
        for tid, t05_b in evaluators["t05_covalent_by_target_id"].items():
            self.assertIs(
                t05_b["contract_receipt"]["t05_precursor_lineage"][
                    "heavy_atom_precursor_invariance_verified_from_bytes"
                ],
                True,
            )
            self.assertIsNone(
                t05_b["contract_receipt"]["stage2_readout_contract"]
            )

        expected_t16_ids = [
            *REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS,
            HOMODIMER_T16_EXAMPLE_TARGET_ID,
        ]
        self.assertEqual(
            list(evaluators["t16_by_target_id"].keys()), expected_t16_ids
        )
        homodimer_t16 = evaluators["t16_by_target_id"][
            HOMODIMER_T16_EXAMPLE_TARGET_ID
        ]
        self.assertEqual(
            homodimer_t16["symmetric_mapping_and_headline_contract"][
                "expected_canonical_mappings"
            ],
            ["AB:AB", "AB:BA"],
        )
        self.assertIsNone(
            homodimer_t16["bsa_pisa_population_and_arithmetic_contract"][
                "arithmetic_verification"
            ]
        )
        self.assertIs(
            homodimer_t16["bsa_pisa_population_and_arithmetic_contract"][
                "population_match_audit"
            ]["population_byte_verified"],
            True,
        )

    def test_cross_component_source_swaps_and_coverage_omission_negatives(
        self,
    ) -> None:
        # 1. Cross-target bytes/pins swap fails closed (#1632)
        bad_asm = copy.deepcopy(self.assemblies)
        bad_asm["intake_and_quota"]["candidate_receipts_by_target_id"]["T001"][
            "parent_model_sha256"
        ] = bad_asm["intake_and_quota"]["candidate_receipts_by_target_id"][
            "T002"
        ]["parent_model_sha256"]
        with self.assertRaisesRegex(
            ValueError,
            "intake_and_quota candidate receipt for 'T001' disagrees with audit_candidate replay from raw source bytes",
        ):
            verify_stage3_source_contract_assemblies(bad_asm)

        # 1b. Corrupted dev_exclusions content (#1616) and mutated ligand CIF bytes (#1617) fail closed
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_excl_path = Path(tmpdir) / "dev_exclusions.json"
            bad_doc = json.loads(
                self.assemblies["intake_and_quota"][
                    "dev_exclusions_source_bytes"
                ].decode("utf-8")
            )
            bad_doc["notes"] = "corrupted_manifest_payload_for_negative_test"
            bad_excl_path.write_bytes(canonical_json_bytes(bad_doc))
            with self.assertRaisesRegex(
                ValueError,
                r"dev_exclusions\.manifest_sha256 mismatch",
            ):
                assemble_stage3_intake_and_quota_contracts(
                    self.pool,
                    dev_exclusions_path=bad_excl_path,
                )

        bad_cif_pool = copy.deepcopy(self.pool)
        bad_cif_pool["targets"][0]["ligand_cifs"][0]["bytes"] = (
            bad_cif_pool["targets"][0]["ligand_cifs"][0]["bytes"]
            + b"# tampered ligand cif\n"
        )
        with self.assertRaisesRegex(
            ValueError,
            r"ligand_cifs\[0\]\.expected_sha256 mismatch",
        ):
            assemble_stage3_intake_and_quota_contracts(bad_cif_pool)

        t1_tup = copy.deepcopy(self.pool["targets_by_id"]["T001"])
        t1_tup["model_bytes"] = self.pool["targets_by_id"]["T002"][
            "model_bytes"
        ]
        t1_intake_rec = self.assemblies["intake_and_quota"][
            "candidate_receipts_by_target_id"
        ]["T001"]
        with self.assertRaises(ValueError):
            materialize_single_target_active_site_bundle(
                t1_tup,
                intake_receipt=t1_intake_rec,
            )

        # 2. Quota holo/metalloprotein coverage omission and apo-inflated holo count fail closed (#1619)
        bad_ledger = copy.deepcopy(
            self.assemblies["active_site"]["holo_coverage_ledger"]
        )
        bad_ledger["entries"] = [
            e for e in bad_ledger["entries"] if e["target_id"] != "T005"
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"Holo coverage ledger failed to enumerate all 20 quota holo/metalloprotein targets.*missing=\['T005'\]",
        ):
            verify_active_site_holo_coverage_ledger(
                bad_ledger,
                cohort_quota_receipt=self.assemblies["intake_and_quota"][
                    "cohort_quota_receipt"
                ],
                materialized_by_target_id=self.assemblies["active_site"][
                    "materialized_by_target_id"
                ],
            )

        inflated_ledger = copy.deepcopy(
            self.assemblies["active_site"]["holo_coverage_ledger"]
        )
        inflated_ledger["materialized_count"] = 7
        inflated_ledger["unresolved_count"] = 13
        inflated_ledger["materialized_target_ids"] = list(
            REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS
        )
        with self.assertRaisesRegex(
            ValueError,
            "Holo coverage ledger summary counts or target ID lists mismatch",
        ):
            verify_active_site_holo_coverage_ledger(
                inflated_ledger,
                cohort_quota_receipt=self.assemblies["intake_and_quota"][
                    "cohort_quota_receipt"
                ],
                materialized_by_target_id=self.assemblies["active_site"][
                    "materialized_by_target_id"
                ],
            )

        # 3. Missing dedup MMseqs2 direction (#1629), stale child receipt guard, and missing US-align domain product fail closed
        bounded_asm = self.assemblies["dedup"][
            "bounded_parser_example_assembly"
        ]
        dev_excl = self.assemblies["intake_and_quota"][
            "dev_exclusions_receipt"
        ]
        stale_child_rec_ev = copy.deepcopy(bounded_asm["lineage_evidence"])
        stale_child_rec_ev["mmseqs2_evidence_bundle"]["invocations"] = (
            stale_child_rec_ev["mmseqs2_evidence_bundle"]["invocations"][:2]
        )
        # Preserve the stale optional child receipt guard itself
        with self.assertRaisesRegex(
            ValueError,
            r"mmseqs2_screen_receipt\.",
        ):
            evaluate_dedup_lineage(
                stale_child_rec_ev,
                expected_inventory_sha256=bounded_asm[
                    "inventory_source_sha256"
                ],
                dev_exclusions=dev_excl,
            )

        # #1629: Remove the optional child receipt so both evaluate_dedup_lineage and
        # verify_dedup_lineage_receipt reach the incomplete-coverage diagnostic naming right_to_left.
        missing_dir_ev = copy.deepcopy(stale_child_rec_ev)
        missing_dir_ev.pop("mmseqs2_screen_receipt", None)
        with self.assertRaisesRegex(
            ValueError,
            r"MMseqs2 sequence screen coverage is incomplete in dedup_lineage:.*directions=\['right_to_left'\]",
        ):
            evaluate_dedup_lineage(
                missing_dir_ev,
                expected_inventory_sha256=bounded_asm[
                    "inventory_source_sha256"
                ],
                dev_exclusions=dev_excl,
            )
        with self.assertRaisesRegex(
            ValueError,
            r"MMseqs2 sequence screen coverage is incomplete in dedup_lineage:.*directions=\['right_to_left'\]",
        ):
            verify_dedup_lineage_receipt(
                bounded_asm["lineage_receipt"],
                missing_dir_ev,
                inventory_source=bounded_asm["inventory_source_bytes"],
                mmseqs2_evidence_bundle=missing_dir_ev[
                    "mmseqs2_evidence_bundle"
                ],
                usalign_comparison_evidences=bounded_asm[
                    "usalign_comparison_evidences"
                ],
                plan_receipt=bounded_asm["pair_plan_receipt"],
                expected_inventory_sha256=bounded_asm[
                    "inventory_source_sha256"
                ],
                dev_exclusions=dev_excl,
            )

        missing_dom_ev = copy.deepcopy(bounded_asm["lineage_evidence"])
        missing_dom_ev["usalign_comparison_evidences"] = missing_dom_ev[
            "usalign_comparison_evidences"
        ][:-1]
        with self.assertRaisesRegex(
            ValueError,
            "US-align domain_domain structural comparison coverage is incomplete",
        ):
            evaluate_dedup_lineage(
                missing_dom_ev,
                expected_inventory_sha256=bounded_asm[
                    "inventory_source_sha256"
                ],
                dev_exclusions=dev_excl,
            )
        with self.assertRaisesRegex(
            ValueError,
            "US-align domain_domain structural comparison coverage is incomplete",
        ):
            verify_dedup_lineage_receipt(
                bounded_asm["lineage_receipt"],
                missing_dom_ev,
                inventory_source=bounded_asm["inventory_source_bytes"],
                mmseqs2_evidence_bundle=bounded_asm["mmseqs2_evidence_bundle"],
                usalign_comparison_evidences=missing_dom_ev[
                    "usalign_comparison_evidences"
                ],
                plan_receipt=bounded_asm["pair_plan_receipt"],
                expected_inventory_sha256=bounded_asm[
                    "inventory_source_sha256"
                ],
                dev_exclusions=dev_excl,
            )

        # 4. U11 d_min-only mutation against intake expected_d_min fails closed
        with self.assertRaisesRegex(
            ValueError,
            "expected_d_min",
        ):
            materialize_single_target_active_site_bundle(
                self.pool["targets_by_id"]["T001"],
                intake_receipt=t1_intake_rec,
                d_min_override=float(t1_intake_rec["d_min"]) + 0.25,
            )

        # 5. Swapped R_sleep derivative and control MTZ bytes, corrupted reciprocal contract (#1620), & 5-key selector misuse fail closed
        rs_t1 = self.assemblies["rsleep"]["targets_by_id"]["T001"]
        with self.assertRaises(ValueError):
            verify_rsleep_transformation_manifest(
                rs_t1["transformation_manifest"],
                parent_mtz_bytes=rs_t1["parent_mtz_bytes"],
                common_analysis_derivative_bytes=rs_t1[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=rs_t1[
                    "common_analysis_derivative_bytes"
                ],
                plan_receipt=rs_t1["plan_receipt"],
                expected_parent_mtz_sha256=rs_t1["parent_mtz_sha256"],
            )
        rec_t1 = self.assemblies["evaluators"]["reciprocal_by_target_id"][
            "T001"
        ]
        with self.assertRaises(ValueError):
            verify_reciprocal_space_evaluator_contract(
                rec_t1["contract_receipt"],
                plan_receipt=rs_t1["plan_receipt"],
                parent_mtz_bytes=rs_t1["parent_mtz_bytes"],
                expected_parent_mtz_sha256=rs_t1["parent_mtz_sha256"],
                transformation_manifest=rs_t1["transformation_manifest"],
                common_analysis_derivative_bytes=rs_t1[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=rs_t1[
                    "common_analysis_derivative_bytes"
                ],
                bin_domain_declaration=None,
            )
        corrupted_rec_asm = copy.deepcopy(self.assemblies)
        corrupted_rec_asm["evaluators"]["reciprocal_by_target_id"]["T001"][
            "verification_receipt"
        ]["contract_receipt_sha256"] = "0" * 64
        with self.assertRaisesRegex(
            ValueError,
            "stored reciprocal-space verification_receipt disagrees with replay verification",
        ):
            verify_stage3_source_contract_assemblies(corrupted_rec_asm)
        with self.assertRaisesRegex(
            ValueError,
            "intake_flag_selector_binding requires exact keys",
        ):
            build_reciprocal_space_evaluator_contract(
                plan_receipt=rs_t1["plan_receipt"],
                parent_mtz_bytes=rs_t1["parent_mtz_bytes"],
                expected_parent_mtz_sha256=rs_t1["parent_mtz_sha256"],
                transformation_manifest=rs_t1["transformation_manifest"],
                common_analysis_derivative_bytes=rs_t1[
                    "common_analysis_derivative_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=rs_t1[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                intake_flag_selector_binding=self.pool["targets_by_id"]["T001"][
                    "mtz_selectors"
                ],
                bin_domain_declaration=None,
            )

        # 6. Missing T16 equivalent mapping on homodimer (omitting AB:BA) fails closed
        homodimer_b = self.assemblies["evaluators"]["t16_by_target_id"][
            HOMODIMER_T16_EXAMPLE_TARGET_ID
        ]
        with self.assertRaisesRegex(
            ValueError,
            "AB:BA",
        ):
            build_t16_symmetric_mapping_and_headline_contract(
                target_id=HOMODIMER_T16_EXAMPLE_TARGET_ID,
                reference_sequence_inventory=homodimer_b[
                    "reference_sequence_inventory"
                ],
                candidate_sequence_inventory=homodimer_b[
                    "candidate_sequence_inventory"
                ],
                reference_model_bytes=homodimer_b["reference_model_bytes"],
                candidate_model_bytes=homodimer_b["candidate_model_bytes"],
                selected_candidate_chains=["A", "B"],
                baseline_reference_chains=["A", "B"],
                submitted_mapping_controls=[
                    {
                        "interface_id": f"{HOMODIMER_T16_EXAMPLE_TARGET_ID}_iface_AB_canonical",
                        "mapping": "AB:AB",
                    }
                ],
                headline_interface_id=f"{HOMODIMER_T16_EXAMPLE_TARGET_ID}_iface_AB_canonical",
                headline_mapping="AB:AB",
                headline_selection_reason_kind=(
                    "prerecorded_target_manifest_binding"
                ),
                headline_selection_reason=(
                    "Prerecorded canonical biological dimer order AB:AB in target manifest."
                ),
                independent_headline_source_record=homodimer_b[
                    "independent_headline_source_record"
                ],
                require_byte_verified_completeness=True,
            )

        # 7. T16 BSA vs 2 * PISA one-atom population difference fails closed
        biotite_pop = copy.deepcopy(
            homodimer_b["bsa_pisa_population_and_arithmetic_contract"][
                "biotite_population"
            ]
        )
        # Keep only authoring keys allowed by _validate_t16_interface_population_descriptor
        allowed_pop_keys = {
            "input_model_sha256",
            "bound_model_num",
            "chains",
            "assembly_instance_id",
            "chain_1_symmetry_operator",
            "chain_2_symmetry_operator",
            "requires_symmetry_expansion",
            "is_same_molecule_fragment_pair",
            "selection_scope",
            "included_heterogen_residue_keys",
            "included_water_residue_keys",
            "included_atom_5keys",
        }
        clean_biotite_pop = {
            k: v for k, v in biotite_pop.items() if k in allowed_pop_keys
        }
        one_atom_short_pisa_pop = copy.deepcopy(clean_biotite_pop)
        one_atom_short_pisa_pop["included_atom_5keys"] = (
            one_atom_short_pisa_pop["included_atom_5keys"][:-1]
        )
        with self.assertRaises(ValueError):
            build_t16_bsa_pisa_population_and_arithmetic_contract(
                target_id=HOMODIMER_T16_EXAMPLE_TARGET_ID,
                interface_id=f"{HOMODIMER_T16_EXAMPLE_TARGET_ID}_iface_AB_canonical",
                biotite_population=clean_biotite_pop,
                pisa_population=one_atom_short_pisa_pop,
                candidate_sequence_inventory=homodimer_b[
                    "candidate_sequence_inventory"
                ],
                candidate_model_bytes=homodimer_b["candidate_model_bytes"],
                arithmetic_verification_inputs=None,
                require_matched_population=True,
                require_byte_verified_population=True,
            )

    def test_aggregate_admission_replay_and_status_negatives(self) -> None:
        """Focused aggregate verifier coverage for #1621, #1622, #1623, and #1624."""
        # Valid positive control
        verified_summary = verify_stage3_source_contract_assemblies(
            self.assemblies
        )
        self.assertEqual(verified_summary, self.assemblies["summary_receipt"])

        # 1. #1621: Non-representative T048 R_sleep derivative, control, and audit mutations fail closed
        self.assertNotIn(
            "T048", REPRESENTATIVE_RECIPROCAL_EVALUATOR_TARGET_IDS
        )
        t48_deriv_asm = copy.deepcopy(self.assemblies)
        t48_rs = t48_deriv_asm["rsleep"]["targets"][-1]
        self.assertEqual(t48_rs["target_id"], "T048")
        t48_rs["common_analysis_derivative_bytes"] = t48_rs[
            "hygiene_matched_pre_rsleep_control_bytes"
        ]
        t48_deriv_asm["rsleep"]["targets_by_id"]["T048"] = copy.deepcopy(
            t48_rs
        )
        with self.assertRaises(ValueError):
            verify_stage3_source_contract_assemblies(t48_deriv_asm)

        t48_ctrl_asm = copy.deepcopy(self.assemblies)
        t48_ctrl_rs = t48_ctrl_asm["rsleep"]["targets"][-1]
        t48_ctrl_rs["hygiene_matched_pre_rsleep_control_bytes"] = t48_ctrl_rs[
            "common_analysis_derivative_bytes"
        ]
        t48_ctrl_asm["rsleep"]["targets_by_id"]["T048"] = copy.deepcopy(
            t48_ctrl_rs
        )
        with self.assertRaises(ValueError):
            verify_stage3_source_contract_assemblies(t48_ctrl_asm)

        t48_audit_asm = copy.deepcopy(self.assemblies)
        t48_audit_rs = t48_audit_asm["rsleep"]["targets"][-1]
        t48_audit_rs["audit_receipt"]["byte_audit_receipt_sha256"] = "0" * 64
        t48_audit_asm["rsleep"]["targets_by_id"]["T048"] = copy.deepcopy(
            t48_audit_rs
        )
        with self.assertRaisesRegex(
            ValueError,
            "T048: rsleep.audit_receipt disagrees with audit_rsleep_mtz_derivative replay",
        ):
            verify_stage3_source_contract_assemblies(t48_audit_asm)

        # 2. #1622: Replacing full-cohort 48+23 dedup plan with valid bounded 2+23 plan fails closed
        bounded_sub_asm = copy.deepcopy(self.assemblies)
        bounded_example = bounded_sub_asm["dedup"][
            "bounded_parser_example_assembly"
        ]
        bounded_sub_asm["dedup"]["full_cohort_plan_assembly"] = {
            "inventory_source_dict": copy.deepcopy(
                bounded_example["inventory_source_dict"]
            ),
            "inventory_source_bytes": bounded_example[
                "inventory_source_bytes"
            ],
            "inventory_source_sha256": bounded_example[
                "inventory_source_sha256"
            ],
            "inventory_binding_receipt": copy.deepcopy(
                bounded_example["inventory_binding_receipt"]
            ),
            "pair_plan_receipt": copy.deepcopy(
                bounded_example["pair_plan_receipt"]
            ),
        }
        with self.assertRaisesRegex(
            ValueError,
            "Full-cohort dedup inventory candidate_targets must enumerate all 48 targets",
        ):
            verify_stage3_source_contract_assemblies(bounded_sub_asm)

        # 3. #1623: Non-representative T048 metadata bytes, exclusion bytes, candidate receipt swaps, & list/map omissions
        t48_meta_asm = copy.deepcopy(self.assemblies)
        t48_tup = t48_meta_asm["source_pool"]["targets"][-1]
        t48_tup["metadata_bytes"] = t48_tup["metadata_bytes"] + b"\n"
        t48_meta_asm["source_pool"]["targets_by_id"]["T048"] = copy.deepcopy(
            t48_tup
        )
        with self.assertRaisesRegex(
            ValueError,
            "source_pool.T048: raw model/MTZ/metadata bytes",
        ):
            verify_stage3_source_contract_assemblies(t48_meta_asm)

        bad_excl_bytes_asm = copy.deepcopy(self.assemblies)
        bad_excl_bytes_asm["intake_and_quota"][
            "dev_exclusions_source_bytes"
        ] = (
            bad_excl_bytes_asm["intake_and_quota"][
                "dev_exclusions_source_bytes"
            ]
            + b"\n"
        )
        with self.assertRaisesRegex(
            ValueError,
            "dev_exclusions_source_bytes or raw file SHA-256 disagrees",
        ):
            verify_stage3_source_contract_assemblies(bad_excl_bytes_asm)

        swapped_cand_asm = copy.deepcopy(self.assemblies)
        swapped_cand_asm["intake_and_quota"]["candidate_receipts"][-2], (
            swapped_cand_asm["intake_and_quota"]["candidate_receipts"][-1]
        ) = (
            swapped_cand_asm["intake_and_quota"]["candidate_receipts"][-1],
            swapped_cand_asm["intake_and_quota"]["candidate_receipts"][-2],
        )
        with self.assertRaisesRegex(
            ValueError,
            "candidate_receipts list and candidate_receipts_by_target_id map must both enumerate all 48 targets",
        ):
            verify_stage3_source_contract_assemblies(swapped_cand_asm)

        omitted_map_asm = copy.deepcopy(self.assemblies)
        omitted_map_asm["intake_and_quota"][
            "candidate_receipts_by_target_id"
        ].pop("T048")
        with self.assertRaisesRegex(
            ValueError,
            "candidate_receipts list and candidate_receipts_by_target_id map must both enumerate all 48 targets",
        ):
            verify_stage3_source_contract_assemblies(omitted_map_asm)

        # 3b. #1623 residual 1: Swapping T001/T002 private identities in pool and pool summary while leaving tuples/metadata unchanged
        swapped_priv_asm = copy.deepcopy(self.assemblies)
        acc_t1 = swapped_priv_asm["source_pool"][
            "private_accession_by_target_id"
        ]["T001"]
        acc_t2 = swapped_priv_asm["source_pool"][
            "private_accession_by_target_id"
        ]["T002"]
        for holder in (
            swapped_priv_asm["source_pool"],
            swapped_priv_asm["source_pool"]["summary_receipt"],
        ):
            holder["private_accession_by_target_id"]["T001"] = acc_t2
            holder["private_accession_by_target_id"]["T002"] = acc_t1
            holder["target_id_by_private_accession"][acc_t1] = "T002"
            holder["target_id_by_private_accession"][acc_t2] = "T001"
        with self.assertRaisesRegex(
            ValueError,
            r"assemblies\.source_pool\.summary_receipt\.private_accession_by_target_id mismatch",
        ):
            verify_stage3_source_contract_assemblies(swapped_priv_asm)

        # 3c. #1623 residual 2: Corrupting only retained restraint byte copy while leaving valid ligand_cifs intact, plus mismatched descriptors
        bad_rest_bytes_asm = copy.deepcopy(self.assemblies)
        t1_rest = bad_rest_bytes_asm["source_pool"]["targets"][0]
        t1_rest["allowed_restraint_bytes_by_id"]["restraint_lg1"] = (
            t1_rest["allowed_restraint_bytes_by_id"]["restraint_lg1"]
            + b"# tampered restraint byte copy\n"
        )
        bad_rest_bytes_asm["source_pool"]["targets_by_id"]["T001"] = (
            copy.deepcopy(t1_rest)
        )
        with self.assertRaisesRegex(
            ValueError,
            r"source_pool\.T001\.allowed_restraints\[0\] byte digest/length mismatch for 'restraint_lg1'",
        ):
            verify_stage3_source_contract_assemblies(bad_rest_bytes_asm)

        bad_lig_desc_asm = copy.deepcopy(self.assemblies)
        t1_desc = bad_lig_desc_asm["source_pool"]["targets"][0]
        t1_desc["ligand_cif_descriptors"][0]["comp_id"] = "LG2"
        t1_desc["target_summary_receipt"]["ligand_cif_descriptors"][0][
            "comp_id"
        ] = "LG2"
        new_t1_sum_sha = canonical_json_sha256(
            {
                k: v
                for k, v in t1_desc["target_summary_receipt"].items()
                if k != "target_source_summary_sha256"
            }
        )
        t1_desc["target_source_summary_sha256"] = new_t1_sum_sha
        t1_desc["target_summary_receipt"]["target_source_summary_sha256"] = (
            new_t1_sum_sha
        )
        bad_lig_desc_asm["source_pool"]["targets_by_id"]["T001"] = (
            copy.deepcopy(t1_desc)
        )
        with self.assertRaisesRegex(
            ValueError,
            r"source_pool\.T001: ligand_cif_descriptors disagrees with raw ligand_cifs",
        ):
            verify_stage3_source_contract_assemblies(bad_lig_desc_asm)

        # 3d. #1623 residual 3: T048 resolution contradiction with all affected declared summary hashes coherently recomputed
        t48_reso_asm = copy.deepcopy(self.assemblies)
        t48_r = t48_reso_asm["source_pool"]["targets"][-1]
        contradictory_d_min = 3.25
        t48_r["d_min"] = contradictory_d_min
        t48_r["target_summary_receipt"]["d_min"] = contradictory_d_min
        new_t48_sum_sha = canonical_json_sha256(
            {
                k: v
                for k, v in t48_r["target_summary_receipt"].items()
                if k != "target_source_summary_sha256"
            }
        )
        t48_r["target_source_summary_sha256"] = new_t48_sum_sha
        t48_r["target_summary_receipt"]["target_source_summary_sha256"] = (
            new_t48_sum_sha
        )
        t48_reso_asm["source_pool"]["targets_by_id"]["T048"] = copy.deepcopy(
            t48_r
        )
        pool_sum = t48_reso_asm["source_pool"]["summary_receipt"]
        pool_sum["target_digests"][-1]["d_min"] = contradictory_d_min
        pool_sum["target_digests"][-1]["target_source_summary_sha256"] = (
            new_t48_sum_sha
        )
        new_pool_manifest_sha = canonical_json_sha256(
            {
                k: v
                for k, v in pool_sum.items()
                if k
                not in (
                    "source_pool_manifest_sha256",
                    "private_accession_by_target_id",
                    "target_id_by_private_accession",
                )
            }
        )
        pool_sum["source_pool_manifest_sha256"] = new_pool_manifest_sha
        t48_reso_asm["source_pool"]["source_pool_manifest_sha256"] = (
            new_pool_manifest_sha
        )
        t48_reso_asm["source_pool"]["target_digests"] = copy.deepcopy(
            pool_sum["target_digests"]
        )
        with self.assertRaisesRegex(
            ValueError,
            r"source_pool\.T048: tuple or metadata resolution/completeness fields disagree with serialized MTZ summary",
        ):
            verify_stage3_source_contract_assemblies(t48_reso_asm)

        # 3e. Task 3895: Carrier-only false target_count, coherently rehashed aggregate tier_counts,
        # copied polymer/holo claims, synthetic_fixture=False, and R_sleep tier/ancillary alias mismatch
        carrier_only_count_asm = copy.deepcopy(self.assemblies)
        carrier_only_count_asm["source_pool"]["target_count"] = 999
        with self.assertRaisesRegex(
            ValueError,
            r"source_pool\.target_count disagrees with source_pool\.summary_receipt\.target_count",
        ):
            verify_stage3_source_contract_assemblies(carrier_only_count_asm)

        rehashed_tier_cnt_asm = copy.deepcopy(self.assemblies)
        bad_tier_cnt_sum = rehashed_tier_cnt_asm["source_pool"][
            "summary_receipt"
        ]
        bad_tier_cnt_sum["tier_counts"]["T1"] = 11
        bad_tier_cnt_sum["tier_counts"]["T2"] = 13
        rehashed_pool_sha = canonical_json_sha256(
            {
                k: v
                for k, v in bad_tier_cnt_sum.items()
                if k
                not in (
                    "source_pool_manifest_sha256",
                    "private_accession_by_target_id",
                    "target_id_by_private_accession",
                )
            }
        )
        bad_tier_cnt_sum["source_pool_manifest_sha256"] = rehashed_pool_sha
        rehashed_tier_cnt_asm["source_pool"]["tier_counts"] = copy.deepcopy(
            bad_tier_cnt_sum["tier_counts"]
        )
        rehashed_tier_cnt_asm["source_pool"][
            "source_pool_manifest_sha256"
        ] = rehashed_pool_sha
        with self.assertRaisesRegex(
            ValueError,
            r"assemblies\.source_pool\.summary_receipt\.tier_counts mismatch",
        ):
            verify_stage3_source_contract_assemblies(rehashed_tier_cnt_asm)

        bad_holo_claim_asm = copy.deepcopy(self.assemblies)
        t48_hc = bad_holo_claim_asm["source_pool"]["targets"][-1]
        t48_hc["holo_metal_spec"]["evidence_summary"] = (
            "forged_holo_evidence_summary"
        )
        t48_hc["target_summary_receipt"]["holo_metal_spec"][
            "evidence_summary"
        ] = "forged_holo_evidence_summary"
        hc_t48_sum_sha = canonical_json_sha256(
            {
                k: v
                for k, v in t48_hc["target_summary_receipt"].items()
                if k != "target_source_summary_sha256"
            }
        )
        t48_hc["target_source_summary_sha256"] = hc_t48_sum_sha
        t48_hc["target_summary_receipt"]["target_source_summary_sha256"] = (
            hc_t48_sum_sha
        )
        bad_holo_claim_asm["source_pool"]["targets_by_id"]["T048"] = (
            copy.deepcopy(t48_hc)
        )
        hc_pool_sum = bad_holo_claim_asm["source_pool"]["summary_receipt"]
        hc_pool_sum["target_digests"][-1][
            "target_source_summary_sha256"
        ] = hc_t48_sum_sha
        hc_pool_manifest_sha = canonical_json_sha256(
            {
                k: v
                for k, v in hc_pool_sum.items()
                if k
                not in (
                    "source_pool_manifest_sha256",
                    "private_accession_by_target_id",
                    "target_id_by_private_accession",
                )
            }
        )
        hc_pool_sum["source_pool_manifest_sha256"] = hc_pool_manifest_sha
        bad_holo_claim_asm["source_pool"][
            "source_pool_manifest_sha256"
        ] = hc_pool_manifest_sha
        bad_holo_claim_asm["source_pool"]["target_digests"] = copy.deepcopy(
            hc_pool_sum["target_digests"]
        )
        with self.assertRaisesRegex(
            ValueError,
            r"source_pool\.T048: polymer_chain_ids or holo_metal_spec disagrees with replayed intake metadata classification",
        ):
            verify_stage3_source_contract_assemblies(bad_holo_claim_asm)

        bad_syn_flag_asm = copy.deepcopy(self.assemblies)
        bad_syn_flag_asm["source_pool"]["targets"][-1][
            "synthetic_fixture"
        ] = False
        bad_syn_flag_asm["source_pool"]["targets_by_id"]["T048"][
            "synthetic_fixture"
        ] = False
        with self.assertRaisesRegex(
            ValueError,
            r"source_pool\.T048\.synthetic_fixture must be True",
        ):
            verify_stage3_source_contract_assemblies(bad_syn_flag_asm)

        bad_rs_tier_asm = copy.deepcopy(self.assemblies)
        bad_rs_tier_asm["rsleep"]["targets"][-1]["tier_id"] = "T1"
        bad_rs_tier_asm["rsleep"]["targets_by_id"]["T048"]["tier_id"] = "T1"
        with self.assertRaisesRegex(
            ValueError,
            r"T048: rsleep or source_pool tier_id / include_ancillary_mtz_columns disagrees",
        ):
            verify_stage3_source_contract_assemblies(bad_rs_tier_asm)

        bad_rs_anc_asm = copy.deepcopy(self.assemblies)
        bad_rs_anc_asm["rsleep"]["targets"][-1][
            "include_ancillary_mtz_columns"
        ] = True
        bad_rs_anc_asm["rsleep"]["targets_by_id"]["T048"][
            "include_ancillary_mtz_columns"
        ] = True
        with self.assertRaisesRegex(
            ValueError,
            r"T048: rsleep or source_pool tier_id / include_ancillary_mtz_columns disagrees",
        ):
            verify_stage3_source_contract_assemblies(bad_rs_anc_asm)

        # 4. #1624: Outer and nested readiness/provider forgeries, omitted target selected_identifier, and stale summary digests fail closed
        omitted_sel_id_asm = copy.deepcopy(self.assemblies)
        omitted_sel_id_asm["source_pool"]["targets"][-1].pop(
            "selected_identifier", None
        )
        omitted_sel_id_asm["source_pool"]["targets_by_id"]["T048"].pop(
            "selected_identifier", None
        )
        self.assertIsNone(
            omitted_sel_id_asm["source_pool"]["targets"][-1][
                "target_summary_receipt"
            ]["selected_identifier"]
        )
        with self.assertRaisesRegex(
            ValueError,
            r"source_pool\.T048\.selected_identifier must be present and None",
        ):
            verify_stage3_source_contract_assemblies(omitted_sel_id_asm)

        outer_provider_asm = copy.deepcopy(self.assemblies)
        outer_provider_asm["selected_identifier"] = "forged_provider_id"
        with self.assertRaisesRegex(
            ValueError,
            "cannot set selected_identifier",
        ):
            verify_stage3_source_contract_assemblies(outer_provider_asm)

        nested_enrolled_asm = copy.deepcopy(self.assemblies)
        nested_enrolled_asm["rsleep"]["held_out_enrolled"] = True
        with self.assertRaisesRegex(
            ValueError,
            "cannot assert held_out_enrolled=True",
        ):
            verify_stage3_source_contract_assemblies(nested_enrolled_asm)

        # #1624: Optional development_frozen remains absent by default, accepts strict False without output promotion, and rejects True / non-bool aliases
        self.assertNotIn("development_frozen", self.assemblies)
        self.assertNotIn("development_frozen", verified_summary)
        optional_false_dev_frozen_asm = copy.deepcopy(self.assemblies)
        optional_false_dev_frozen_asm["development_frozen"] = False
        optional_false_dev_frozen_asm["rsleep"]["development_frozen"] = False
        verified_optional_false_summary = (
            verify_stage3_source_contract_assemblies(
                optional_false_dev_frozen_asm
            )
        )
        self.assertEqual(
            verified_optional_false_summary,
            self.assemblies["summary_receipt"],
        )
        self.assertNotIn(
            "development_frozen", verified_optional_false_summary
        )

        for bad_dev_frozen in (True, 0, 1, None, "false", "true"):
            outer_dev_frozen_asm = copy.deepcopy(self.assemblies)
            outer_dev_frozen_asm["development_frozen"] = bad_dev_frozen
            with self.assertRaisesRegex(
                ValueError,
                rf"assemblies cannot assert development_frozen={re.escape(repr(bad_dev_frozen))}",
            ):
                verify_stage3_source_contract_assemblies(outer_dev_frozen_asm)

        nested_dev_frozen_asm = copy.deepcopy(self.assemblies)
        nested_dev_frozen_asm["rsleep"]["development_frozen"] = True
        with self.assertRaisesRegex(
            ValueError,
            r"assemblies\.rsleep cannot assert development_frozen=True",
        ):
            verify_stage3_source_contract_assemblies(nested_dev_frozen_asm)

        stale_outer_sum_asm = copy.deepcopy(self.assemblies)
        stale_outer_sum_asm["summary_receipt"][
            "source_contract_assemblies_sha256"
        ] = "0" * 64
        with self.assertRaisesRegex(
            ValueError,
            r"Stale or tampered assemblies\.summary_receipt\.source_contract_assemblies_sha256",
        ):
            verify_stage3_source_contract_assemblies(stale_outer_sum_asm)

        stale_nested_sum_asm = copy.deepcopy(self.assemblies)
        stale_nested_sum_asm["rsleep"]["summary_receipt"][
            "rsleep_assembly_sha256"
        ] = "0" * 64
        with self.assertRaisesRegex(
            ValueError,
            r"Stale or tampered assemblies\.rsleep\.summary_receipt\.rsleep_assembly_sha256",
        ):
            verify_stage3_source_contract_assemblies(stale_nested_sum_asm)

    def test_category_and_representative_aliases(self) -> None:
        """Verify strict boolean and category/membership bindings for holo_metal_spec and representative target aliases (#1623)."""
        verified_summary = verify_stage3_source_contract_assemblies(
            self.assemblies
        )
        self.assertEqual(verified_summary, self.assemblies["summary_receipt"])

        def _rehash_target_and_outer_summaries(
            asm: dict[str, Any], target_idx: int
        ) -> None:
            pool = asm["source_pool"]
            tup = pool["targets"][target_idx]
            tid = tup["target_id"]
            t_sum = tup["target_summary_receipt"]
            new_t_sum_sha = canonical_json_sha256(
                {
                    k: v
                    for k, v in t_sum.items()
                    if k != "target_source_summary_sha256"
                }
            )
            tup["target_source_summary_sha256"] = new_t_sum_sha
            t_sum["target_source_summary_sha256"] = new_t_sum_sha
            pool["targets_by_id"][tid] = copy.deepcopy(tup)

            pool_sum = pool["summary_receipt"]
            pool_sum["target_digests"][target_idx][
                "target_source_summary_sha256"
            ] = new_t_sum_sha
            new_pool_manifest_sha = canonical_json_sha256(
                {
                    k: v
                    for k, v in pool_sum.items()
                    if k
                    not in (
                        "source_pool_manifest_sha256",
                        "private_accession_by_target_id",
                        "target_id_by_private_accession",
                    )
                }
            )
            pool_sum["source_pool_manifest_sha256"] = new_pool_manifest_sha
            pool["source_pool_manifest_sha256"] = new_pool_manifest_sha
            pool["target_digests"] = copy.deepcopy(pool_sum["target_digests"])

            intake_sum = asm["intake_and_quota"]["summary_receipt"]
            intake_sum["source_pool_manifest_sha256"] = new_pool_manifest_sha
            new_intake_sha = canonical_json_sha256(
                {
                    k: v
                    for k, v in intake_sum.items()
                    if k != "intake_assembly_sha256"
                }
            )
            intake_sum["intake_assembly_sha256"] = new_intake_sha

            outer_sum = asm["summary_receipt"]
            outer_sum["source_pool_manifest_sha256"] = new_pool_manifest_sha
            outer_sum["intake_assembly_sha256"] = new_intake_sha
            outer_sum["source_contract_assemblies_sha256"] = (
                canonical_json_sha256(
                    {
                        k: v
                        for k, v in outer_sum.items()
                        if k != "source_contract_assemblies_sha256"
                    }
                )
            )

        # 1. Coherently rehashed has_organic_ligand and has_metal_site mutations against category
        for target_idx, tid, cat, field_key, forged_val in (
            (-1, "T048", "apo", "has_organic_ligand", True),
            (1, "T002", "holo", "has_organic_ligand", False),
            (-1, "T048", "apo", "has_metal_site", True),
            (3, "T004", "metalloprotein", "has_metal_site", False),
        ):
            forged_asm = copy.deepcopy(self.assemblies)
            tup = forged_asm["source_pool"]["targets"][target_idx]
            self.assertEqual(tup["target_id"], tid)
            self.assertEqual(tup["holo_metal_spec"]["category"], cat)
            tup["holo_metal_spec"][field_key] = forged_val
            tup["target_summary_receipt"]["holo_metal_spec"][
                field_key
            ] = forged_val
            _rehash_target_and_outer_summaries(forged_asm, target_idx)
            with self.assertRaisesRegex(
                ValueError,
                rf"source_pool\.{tid}\.holo_metal_spec boolean flags .* disagree with category '{cat}'",
            ):
                verify_stage3_source_contract_assemblies(forged_asm)

        # 2. Coherently rehashed is_multi_chain_t16_representative and is_active_site_representative mutations
        for target_idx, tid, field_key, forged_val, list_name in (
            (
                -1,
                "T048",
                "is_multi_chain_t16_representative",
                True,
                "REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS",
            ),
            (
                1,
                "T002",
                "is_multi_chain_t16_representative",
                False,
                "REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS",
            ),
            (
                -1,
                "T048",
                "is_active_site_representative",
                True,
                "REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS",
            ),
            (
                0,
                "T001",
                "is_active_site_representative",
                False,
                "REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS",
            ),
        ):
            forged_rep_asm = copy.deepcopy(self.assemblies)
            tup = forged_rep_asm["source_pool"]["targets"][target_idx]
            self.assertEqual(tup["target_id"], tid)
            tup[field_key] = forged_val
            tup["target_summary_receipt"][field_key] = forged_val
            _rehash_target_and_outer_summaries(forged_rep_asm, target_idx)
            with self.assertRaisesRegex(
                ValueError,
                rf"source_pool\.{tid}\.{field_key}={forged_val!r} disagrees with {list_name} membership",
            ):
                verify_stage3_source_contract_assemblies(forged_rep_asm)

        # 3. Missing and non-boolean strictness cases for category and representative boolean aliases (#1636)
        for holo_bool_key in ("has_organic_ligand", "has_metal_site"):
            for bad_val in (1, "true", None):
                bad_type_asm = copy.deepcopy(self.assemblies)
                t48 = bad_type_asm["source_pool"]["targets"][-1]
                t48["holo_metal_spec"][holo_bool_key] = bad_val
                bad_type_asm["source_pool"]["targets_by_id"]["T048"] = (
                    copy.deepcopy(t48)
                )
                with self.assertRaisesRegex(
                    ValueError,
                    rf"source_pool\.T048\.holo_metal_spec\.{holo_bool_key} must be a strict bool",
                ):
                    verify_stage3_source_contract_assemblies(bad_type_asm)

            missing_holo_key_asm = copy.deepcopy(self.assemblies)
            t48_m = missing_holo_key_asm["source_pool"]["targets"][-1]
            t48_m["holo_metal_spec"].pop(holo_bool_key, None)
            missing_holo_key_asm["source_pool"]["targets_by_id"]["T048"] = (
                copy.deepcopy(t48_m)
            )
            with self.assertRaisesRegex(
                ValueError,
                rf"source_pool\.T048\.holo_metal_spec\.{holo_bool_key} must be a strict bool",
            ):
                verify_stage3_source_contract_assemblies(missing_holo_key_asm)

        for rep_bool_key in (
            "is_multi_chain_t16_representative",
            "is_active_site_representative",
        ):
            for bad_val in (1, "true", None):
                bad_rep_type_asm = copy.deepcopy(self.assemblies)
                t48 = bad_rep_type_asm["source_pool"]["targets"][-1]
                t48[rep_bool_key] = bad_val
                bad_rep_type_asm["source_pool"]["targets_by_id"]["T048"] = (
                    copy.deepcopy(t48)
                )
                with self.assertRaisesRegex(
                    ValueError,
                    rf"source_pool\.T048\.{rep_bool_key} must be a strict bool",
                ):
                    verify_stage3_source_contract_assemblies(bad_rep_type_asm)

            missing_rep_key_asm = copy.deepcopy(self.assemblies)
            t48_m = missing_rep_key_asm["source_pool"]["targets"][-1]
            t48_m.pop(rep_bool_key, None)
            missing_rep_key_asm["source_pool"]["targets_by_id"]["T048"] = (
                copy.deepcopy(t48_m)
            )
            with self.assertRaisesRegex(
                ValueError,
                rf"source_pool\.T048\.{rep_bool_key} must be a strict bool",
            ):
                verify_stage3_source_contract_assemblies(missing_rep_key_asm)

    def test_target_map_and_summary_view_boolean_strictness(self) -> None:
        """Verify strict boolean checks across targets_by_id and target_summary_receipt views (#1623 residual 3924)."""
        verified_summary = verify_stage3_source_contract_assemblies(
            self.assemblies
        )
        self.assertEqual(verified_summary, self.assemblies["summary_receipt"])

        # 1. Map-only integer substitutions (True==1, False==0) in source_pool.targets_by_id while source_pool.targets stays valid
        for tid, holo_bool_key, int_sub in (
            ("T001", "is_holo_or_metalloprotein", 1),
            ("T001", "has_organic_ligand", 1),
            ("T001", "has_metal_site", 1),
            ("T048", "is_holo_or_metalloprotein", 0),
            ("T048", "has_organic_ligand", 0),
            ("T048", "has_metal_site", 0),
        ):
            map_holo_asm = copy.deepcopy(self.assemblies)
            map_holo_asm["source_pool"]["targets_by_id"][tid][
                "holo_metal_spec"
            ][holo_bool_key] = int_sub
            with self.assertRaisesRegex(
                ValueError,
                rf"source_pool\.targets_by_id\.{tid}\.holo_metal_spec\.{holo_bool_key} must be a strict bool",
            ):
                verify_stage3_source_contract_assemblies(map_holo_asm)

        for tid, rep_bool_key, int_sub in (
            ("T002", "is_multi_chain_t16_representative", 1),
            ("T048", "is_multi_chain_t16_representative", 0),
            ("T001", "is_active_site_representative", 1),
            ("T048", "is_active_site_representative", 0),
        ):
            map_rep_asm = copy.deepcopy(self.assemblies)
            map_rep_asm["source_pool"]["targets_by_id"][tid][
                rep_bool_key
            ] = int_sub
            with self.assertRaisesRegex(
                ValueError,
                rf"source_pool\.targets_by_id\.{tid}\.{rep_bool_key} must be a strict bool",
            ):
                verify_stage3_source_contract_assemblies(map_rep_asm)

        # 2. Summary-view coherent type substitutions (True->1, False->0 in target_summary_receipt with rehashed summaries)
        def _rehash_from_summary_receipt(
            asm: dict[str, Any], target_idx: int
        ) -> None:
            pool = asm["source_pool"]
            tup = pool["targets"][target_idx]
            tid = tup["target_id"]
            t_sum = tup["target_summary_receipt"]
            new_t_sum_sha = canonical_json_sha256(
                {
                    k: v
                    for k, v in t_sum.items()
                    if k != "target_source_summary_sha256"
                }
            )
            tup["target_source_summary_sha256"] = new_t_sum_sha
            t_sum["target_source_summary_sha256"] = new_t_sum_sha
            pool["targets_by_id"][tid] = copy.deepcopy(tup)

            pool_sum = pool["summary_receipt"]
            pool_sum["target_digests"][target_idx][
                "target_source_summary_sha256"
            ] = new_t_sum_sha
            new_pool_manifest_sha = canonical_json_sha256(
                {
                    k: v
                    for k, v in pool_sum.items()
                    if k
                    not in (
                        "source_pool_manifest_sha256",
                        "private_accession_by_target_id",
                        "target_id_by_private_accession",
                    )
                }
            )
            pool_sum["source_pool_manifest_sha256"] = new_pool_manifest_sha
            pool["source_pool_manifest_sha256"] = new_pool_manifest_sha
            pool["target_digests"] = copy.deepcopy(pool_sum["target_digests"])

            intake_sum = asm["intake_and_quota"]["summary_receipt"]
            intake_sum["source_pool_manifest_sha256"] = new_pool_manifest_sha
            new_intake_sha = canonical_json_sha256(
                {
                    k: v
                    for k, v in intake_sum.items()
                    if k != "intake_assembly_sha256"
                }
            )
            intake_sum["intake_assembly_sha256"] = new_intake_sha

            outer_sum = asm["summary_receipt"]
            outer_sum["source_pool_manifest_sha256"] = new_pool_manifest_sha
            outer_sum["intake_assembly_sha256"] = new_intake_sha
            outer_sum["source_contract_assemblies_sha256"] = (
                canonical_json_sha256(
                    {
                        k: v
                        for k, v in outer_sum.items()
                        if k != "source_contract_assemblies_sha256"
                    }
                )
            )

        for target_idx, tid, holo_bool_key, int_sub in (
            (0, "T001", "has_organic_ligand", 1),
            (0, "T001", "has_metal_site", 1),
            (-1, "T048", "has_organic_ligand", 0),
            (-1, "T048", "has_metal_site", 0),
        ):
            sum_holo_asm = copy.deepcopy(self.assemblies)
            tup = sum_holo_asm["source_pool"]["targets"][target_idx]
            tup["target_summary_receipt"]["holo_metal_spec"][
                holo_bool_key
            ] = int_sub
            _rehash_from_summary_receipt(sum_holo_asm, target_idx)
            with self.assertRaisesRegex(
                ValueError,
                rf"source_pool\.{tid}\.target_summary_receipt\.holo_metal_spec\.{holo_bool_key} must be a strict bool",
            ):
                verify_stage3_source_contract_assemblies(sum_holo_asm)

        for target_idx, tid, rep_bool_key, int_sub in (
            (1, "T002", "is_multi_chain_t16_representative", 1),
            (-1, "T048", "is_multi_chain_t16_representative", 0),
            (0, "T001", "is_active_site_representative", 1),
            (-1, "T048", "is_active_site_representative", 0),
        ):
            sum_rep_asm = copy.deepcopy(self.assemblies)
            tup = sum_rep_asm["source_pool"]["targets"][target_idx]
            tup["target_summary_receipt"][rep_bool_key] = int_sub
            _rehash_from_summary_receipt(sum_rep_asm, target_idx)
            with self.assertRaisesRegex(
                ValueError,
                rf"source_pool\.{tid}\.target_summary_receipt\.{rep_bool_key} must be a strict bool",
            ):
                verify_stage3_source_contract_assemblies(sum_rep_asm)

    def test_aggregate_structural_source_bindings(self) -> None:
        """Focused aggregate structural replay and coverage negative tests for #1625, #1626, #1627, and #1628."""
        verified_summary = verify_stage3_source_contract_assemblies(
            self.assemblies
        )
        self.assertEqual(verified_summary, self.assemblies["summary_receipt"])
        self.assertEqual(
            len(
                self.assemblies["active_site"]["holo_coverage_ledger"][
                    "unresolved_target_ids"
                ]
            ),
            14,
        )

        def _rehash_evaluators_and_outer_summaries(
            asm: dict[str, Any],
        ) -> None:
            ev = asm["evaluators"]
            ev_sum = ev["summary_receipt"]
            ev_sum["reciprocal_target_ids"] = list(
                ev["reciprocal_by_target_id"].keys()
            )
            ev_sum["reciprocal_contract_sha256_by_target"] = {
                tid: b["contract_receipt"]["contract_receipt_sha256"]
                for tid, b in ev["reciprocal_by_target_id"].items()
            }
            ev_sum["heavy_atom_target_ids"] = list(
                ev["heavy_atom_by_target_id"].keys()
            )
            ev_sum["heavy_atom_reference_projection_sha256_by_target"] = {
                tid: b["reference_projection"]["projection_receipt_sha256"]
                for tid, b in ev["heavy_atom_by_target_id"].items()
            }
            ev_sum["t05_covalent_target_ids"] = list(
                ev["t05_covalent_by_target_id"].keys()
            )
            ev_sum["t05_covalent_contract_sha256_by_target"] = {
                tid: b["contract_receipt"]["contract_receipt_sha256"]
                for tid, b in ev["t05_covalent_by_target_id"].items()
            }
            ev_sum["t16_target_ids"] = list(ev["t16_by_target_id"].keys())
            ev_sum["t16_unified_contract_sha256_by_target"] = {
                tid: b["unified_contract"]["contract_receipt_sha256"]
                for tid, b in ev["t16_by_target_id"].items()
            }
            new_ev_sha = canonical_json_sha256(
                {
                    k: v
                    for k, v in ev_sum.items()
                    if k != "evaluators_assembly_sha256"
                }
            )
            ev_sum["evaluators_assembly_sha256"] = new_ev_sha
            outer_sum = asm["summary_receipt"]
            outer_sum["evaluators_assembly_sha256"] = new_ev_sha
            outer_sum["source_contract_assemblies_sha256"] = (
                canonical_json_sha256(
                    {
                        k: v
                        for k, v in outer_sum.items()
                        if k != "source_contract_assemblies_sha256"
                    }
                )
            )

        # 1. #1625: Unrepresented U11-only target T004 model, annotation, selection, and registry body mutations fail closed
        self.assertIn("T004", REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS)
        self.assertNotIn(
            "T004", REPRESENTATIVE_HEAVY_ATOM_EVALUATOR_TARGET_IDS
        )
        self.assertNotIn(
            "T004", REPRESENTATIVE_T05_COVALENT_EVALUATOR_TARGET_IDS
        )
        self.assertNotIn("T004", REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS)

        t4_model_asm = copy.deepcopy(self.assemblies)
        t4_mat = t4_model_asm["active_site"]["materialized_by_target_id"][
            "T004"
        ]
        t4_mat["parent_model_bytes"] = self.pool["targets_by_id"]["T001"][
            "model_bytes"
        ]
        t4_model_asm["active_site"]["materialized_targets"][2] = copy.deepcopy(
            t4_mat
        )
        with self.assertRaisesRegex(
            ValueError,
            r"active_site\.T004: parent model/MTZ/d_min/tier/dataset fields disagree",
        ):
            verify_stage3_source_contract_assemblies(t4_model_asm)

        t4_ann_asm = copy.deepcopy(self.assemblies)
        t4_ann_mat = t4_ann_asm["active_site"]["materialized_by_target_id"][
            "T004"
        ]
        t4_ann_mat["annotation_document"]["review_citation"] = (
            "Tampered T004 annotation citation"
        )
        t4_ann_mat["annotation_document_bytes"] = canonical_json_bytes(
            t4_ann_mat["annotation_document"]
        )
        t4_ann_mat["annotation_document_sha256"] = sha256_bytes(
            t4_ann_mat["annotation_document_bytes"]
        )
        t4_ann_asm["active_site"]["materialized_targets"][2] = copy.deepcopy(
            t4_ann_mat
        )
        with self.assertRaisesRegex(
            ValueError,
            "expected_classification_contract_sha256",
        ):
            verify_stage3_source_contract_assemblies(t4_ann_asm)

        t4_sel_asm = copy.deepcopy(self.assemblies)
        t4_sel_mat = t4_sel_asm["active_site"]["materialized_by_target_id"][
            "T004"
        ]
        t4_sel_mat["selection_document"]["selected_metal_atom_keys"] = []
        t4_sel_mat["selection_document_bytes"] = canonical_json_bytes(
            t4_sel_mat["selection_document"]
        )
        t4_sel_mat["selection_document_sha256"] = sha256_bytes(
            t4_sel_mat["selection_document_bytes"]
        )
        t4_sel_asm["active_site"]["materialized_targets"][2] = copy.deepcopy(
            t4_sel_mat
        )
        with self.assertRaisesRegex(
            ValueError,
            r"active_site\.T004: annotation/selection/metadata document dicts, bytes, or SHA-256 pins disagree",
        ):
            verify_stage3_source_contract_assemblies(t4_sel_asm)

        t4_reg_asm = copy.deepcopy(self.assemblies)
        t4_reg_mat = t4_reg_asm["active_site"]["materialized_by_target_id"][
            "T004"
        ]
        t4_reg_mat["registry_record"]["selected_ligand_site_count"] = 99
        t4_reg_asm["active_site"]["materialized_targets"][2] = copy.deepcopy(
            t4_reg_mat
        )
        with self.assertRaisesRegex(
            ValueError,
            r"registry_record\.registry_contract_sha256 mismatch",
        ):
            verify_stage3_source_contract_assemblies(t4_reg_asm)

        # 2. #1626: Coherently empty all four evaluator maps (and single-map omissions) fail closed
        empty_maps_asm = copy.deepcopy(self.assemblies)
        empty_maps_asm["evaluators"]["reciprocal_by_target_id"] = {}
        empty_maps_asm["evaluators"]["heavy_atom_by_target_id"] = {}
        empty_maps_asm["evaluators"]["t05_covalent_by_target_id"] = {}
        empty_maps_asm["evaluators"]["t16_by_target_id"] = {}
        _rehash_evaluators_and_outer_summaries(empty_maps_asm)
        with self.assertRaisesRegex(
            ValueError,
            r"evaluators\.reciprocal_by_target_id must enumerate exact representative targets",
        ):
            verify_stage3_source_contract_assemblies(empty_maps_asm)

        for map_key in (
            "reciprocal_by_target_id",
            "heavy_atom_by_target_id",
            "t05_covalent_by_target_id",
            "t16_by_target_id",
        ):
            omitted_eval_asm = copy.deepcopy(self.assemblies)
            first_key = next(
                iter(omitted_eval_asm["evaluators"][map_key].keys())
            )
            omitted_eval_asm["evaluators"][map_key].pop(first_key)
            _rehash_evaluators_and_outer_summaries(omitted_eval_asm)
            with self.assertRaisesRegex(
                ValueError,
                rf"evaluators\.{map_key} must enumerate exact representative targets",
            ):
                verify_stage3_source_contract_assemblies(omitted_eval_asm)

        # 3. #1627: Candidate-only heavy-atom projection removal, mutation, and valid reference-role substitution fail closed
        removed_cand_ha_asm = copy.deepcopy(self.assemblies)
        removed_cand_ha_asm["evaluators"]["heavy_atom_by_target_id"][
            "T001"
        ].pop("candidate_projection", None)
        with self.assertRaisesRegex(
            ValueError,
            r"projection_record must be a mapping",
        ):
            verify_stage3_source_contract_assemblies(removed_cand_ha_asm)

        mutated_cand_ha_asm = copy.deepcopy(self.assemblies)
        mutated_cand_ha_asm["evaluators"]["heavy_atom_by_target_id"]["T001"][
            "candidate_projection"
        ]["compared_heavy_atoms"] = []
        with self.assertRaisesRegex(
            ValueError,
            r"projection_record\.projection_receipt_sha256 mismatch",
        ):
            verify_stage3_source_contract_assemblies(mutated_cand_ha_asm)

        ref_in_cand_ha_asm = copy.deepcopy(self.assemblies)
        ref_in_cand_ha_asm["evaluators"]["heavy_atom_by_target_id"]["T001"][
            "candidate_projection"
        ] = copy.deepcopy(
            ref_in_cand_ha_asm["evaluators"]["heavy_atom_by_target_id"]["T001"][
                "reference_projection"
            ]
        )
        with self.assertRaisesRegex(
            ValueError,
            r"T001: heavy-atom candidate_projection\.model_role must be 'candidate', got 'reference'",
        ):
            verify_stage3_source_contract_assemblies(ref_in_cand_ha_asm)

        # 4. #1628: Coherent foreign-valid T05 (T001 built with T013 bytes) with recomputed evaluator and outer summary hashes fails closed
        t13_t05_b = self.assemblies["evaluators"]["t05_covalent_by_target_id"][
            "T013"
        ]
        foreign_t001_t05_contract = (
            build_t05_and_covalent_geometry_evaluator_contract(
                target_id="T001",
                t05_branches=copy.deepcopy(t13_t05_b["t05_branches_input"]),
                covalent_geometry_channels=copy.deepcopy(
                    t13_t05_b["covalent_geometry_channels_input"]
                ),
                stage2_readout_contract=None,
                standardized_coordinate_bytes=t13_t05_b[
                    "standardized_coordinate_bytes"
                ],
                as_output_coordinate_bytes=t13_t05_b[
                    "as_output_coordinate_bytes"
                ],
                require_covalent_and_as_output_coordinate_match=True,
            )
        )
        foreign_t001_t05_verify = (
            verify_t05_and_covalent_geometry_evaluator_contract(
                foreign_t001_t05_contract,
                standardized_coordinate_bytes=t13_t05_b[
                    "standardized_coordinate_bytes"
                ],
                as_output_coordinate_bytes=t13_t05_b[
                    "as_output_coordinate_bytes"
                ],
                expected_target_id="T001",
            )
        )
        for keep_t1_outer_sha in (True, False):
            foreign_t05_asm = copy.deepcopy(self.assemblies)
            t1_t05_slot = foreign_t05_asm["evaluators"][
                "t05_covalent_by_target_id"
            ]["T001"]
            t1_t05_slot["as_output_coordinate_bytes"] = t13_t05_b[
                "as_output_coordinate_bytes"
            ]
            if not keep_t1_outer_sha:
                t1_t05_slot["as_output_coordinate_sha256"] = t13_t05_b[
                    "as_output_coordinate_sha256"
                ]
            t1_t05_slot["standardized_coordinate_bytes"] = t13_t05_b[
                "standardized_coordinate_bytes"
            ]
            t1_t05_slot["standardized_coordinate_sha256"] = t13_t05_b[
                "standardized_coordinate_sha256"
            ]
            t1_t05_slot["contract_receipt"] = copy.deepcopy(
                foreign_t001_t05_contract
            )
            t1_t05_slot["verification_receipt"] = copy.deepcopy(
                foreign_t001_t05_verify
            )
            _rehash_evaluators_and_outer_summaries(foreign_t05_asm)
            with self.assertRaisesRegex(
                ValueError,
                r"T001: T05/covalent coordinate bytes or branch/precursor/channel coordinate SHA-256 disagrees with source_pool and intake parent_model_sha256",
            ):
                verify_stage3_source_contract_assemblies(foreign_t05_asm)

        # 5. #1628: Coherent foreign-valid T16 (both full bundle and split outer/embedded 3890 swap) and foreign-derived T002_HOMODIMER (3921) fail closed
        t14_tup = self.pool["targets_by_id"]["T014"]
        foreign_t002_t16_bundle = materialize_single_target_t16_bundle(
            target_id="T002",
            reference_model_bytes=t14_tup["model_bytes"],
            candidate_model_bytes=t14_tup["model_bytes"],
            expected_reference_model_sha256=t14_tup["parent_model_sha256"],
            expected_candidate_model_sha256=t14_tup["parent_model_sha256"],
        )
        verify_t16_interface_and_assembly_evaluator_contract(
            foreign_t002_t16_bundle["unified_contract"],
            reference_model_bytes=foreign_t002_t16_bundle[
                "reference_model_bytes"
            ],
            candidate_model_bytes=foreign_t002_t16_bundle[
                "candidate_model_bytes"
            ],
            stage2_readout_contract=None,
            require_byte_verified_completeness=True,
            require_matched_bsa_pisa_population=True,
            require_complete_mapping_coverage=True,
        )

        # 5a. Full foreign T16 bundle under T002 with recomputed summaries
        full_foreign_t16_asm = copy.deepcopy(self.assemblies)
        full_foreign_t16_asm["evaluators"]["t16_by_target_id"]["T002"] = (
            copy.deepcopy(foreign_t002_t16_bundle)
        )
        _rehash_evaluators_and_outer_summaries(full_foreign_t16_asm)
        with self.assertRaisesRegex(
            ValueError,
            r"T002: T16 model bytes or outer/embedded sequence/population parent_model_sha256 disagrees with expected source",
        ):
            verify_stage3_source_contract_assemblies(full_foreign_t16_asm)

        # 5b. Split outer/embedded T16 swap (3890): keep T002 outer inventories, replace bytes + unified_contract + verification_receipt with T014-derived T002 contract
        split_foreign_t16_asm = copy.deepcopy(self.assemblies)
        t2_t16_slot = split_foreign_t16_asm["evaluators"]["t16_by_target_id"][
            "T002"
        ]
        t2_t16_slot["reference_model_bytes"] = foreign_t002_t16_bundle[
            "reference_model_bytes"
        ]
        t2_t16_slot["candidate_model_bytes"] = foreign_t002_t16_bundle[
            "candidate_model_bytes"
        ]
        t2_t16_slot["unified_contract"] = copy.deepcopy(
            foreign_t002_t16_bundle["unified_contract"]
        )
        t2_t16_slot["verification_receipt"] = copy.deepcopy(
            foreign_t002_t16_bundle["verification_receipt"]
        )
        _rehash_evaluators_and_outer_summaries(split_foreign_t16_asm)
        with self.assertRaisesRegex(
            ValueError,
            r"T002: T16 outer sequence inventory, mapping contract, or BSA/PISA contract disagrees with embedded unified_contract",
        ):
            verify_stage3_source_contract_assemblies(split_foreign_t16_asm)

        # 5c. Foreign-derived T002_HOMODIMER built from T013 chain A instead of T002 chain A (3921)
        foreign_homodimer_bytes = (
            _build_t16_homodimer_pdb_from_single_chain_a(
                self.pool["targets_by_id"]["T013"]["model_bytes"]
            )
        )
        foreign_homodimer_sha = sha256_bytes(foreign_homodimer_bytes)
        foreign_homodimer_bundle = materialize_single_target_t16_bundle(
            target_id=HOMODIMER_T16_EXAMPLE_TARGET_ID,
            reference_model_bytes=foreign_homodimer_bytes,
            candidate_model_bytes=foreign_homodimer_bytes,
            expected_reference_model_sha256=foreign_homodimer_sha,
            expected_candidate_model_sha256=foreign_homodimer_sha,
        )
        foreign_homodimer_bundle["synthetic_homodimer_derivation_lineage"] = (
            copy.deepcopy(
                self.assemblies["evaluators"]["t16_by_target_id"][
                    HOMODIMER_T16_EXAMPLE_TARGET_ID
                ]["synthetic_homodimer_derivation_lineage"]
            )
        )
        foreign_homodimer_asm = copy.deepcopy(self.assemblies)
        foreign_homodimer_asm["evaluators"]["t16_by_target_id"][
            HOMODIMER_T16_EXAMPLE_TARGET_ID
        ] = copy.deepcopy(foreign_homodimer_bundle)
        _rehash_evaluators_and_outer_summaries(foreign_homodimer_asm)
        with self.assertRaisesRegex(
            ValueError,
            r"T002_HOMODIMER: T16 model bytes or outer/embedded sequence/population parent_model_sha256 disagrees with expected source",
        ):
            verify_stage3_source_contract_assemblies(foreign_homodimer_asm)

    def test_aggregate_retained_copy_type_and_headline_bindings(self) -> None:
        """Verify retained-copy type/signbit equality, mapping key-order invariance (#1638), U11 metadata/list copies (#1625), and T16 headline/outer/homodimer lineage joins (#1628)."""
        verified_summary = verify_stage3_source_contract_assemblies(
            self.assemblies
        )
        self.assertEqual(verified_summary, self.assemblies["summary_receipt"])

        # Direct scalar/mapping checks on _strict_value_and_type_equal (#1638 & #1625 signbit/finite guard)
        self.assertIs(_strict_value_and_type_equal(0.0, 0.0), True)
        self.assertIs(_strict_value_and_type_equal(0.0, -0.0), False)
        self.assertIs(_strict_value_and_type_equal(-0.0, 0.0), False)
        self.assertIs(
            _strict_value_and_type_equal(float("nan"), float("nan")), False
        )
        self.assertIs(
            _strict_value_and_type_equal(float("inf"), float("inf")), False
        )
        self.assertIs(
            _strict_value_and_type_equal({"a": 1, "b": 2}, {"b": 2, "a": 1}),
            True,
        )
        self.assertIs(
            _strict_value_and_type_equal({"a": True}, {"a": 1}), False
        )

        # 0a. #1638: Canonical-equivalent reordered target_metadata_contract_record (same canonical bytes/digest, both copies consistent) is accepted
        reordered_meta_asm = copy.deepcopy(self.assemblies)
        orig_t4_meta = self.assemblies["active_site"][
            "materialized_by_target_id"
        ]["T004"]["target_metadata_contract_record"]
        reordered_t4_meta = {
            k: copy.deepcopy(v)
            for k, v in reversed(list(orig_t4_meta.items()))
        }
        self.assertNotEqual(
            list(reordered_t4_meta.keys()), list(orig_t4_meta.keys())
        )
        self.assertEqual(
            canonical_json_bytes(reordered_t4_meta),
            canonical_json_bytes(orig_t4_meta),
        )
        reordered_meta_asm["active_site"]["materialized_by_target_id"]["T004"][
            "target_metadata_contract_record"
        ] = copy.deepcopy(reordered_t4_meta)
        reordered_meta_asm["active_site"]["materialized_targets"][2][
            "target_metadata_contract_record"
        ] = copy.deepcopy(reordered_t4_meta)
        self.assertEqual(
            verify_stage3_source_contract_assemblies(reordered_meta_asm),
            self.assemblies["summary_receipt"],
        )

        # 0b. #1625 residual (3974/3978): List-only U11 local_geometry_record distance 0.0 -> -0.0 stale copy fails closed
        neg_zero_list_asm = copy.deepcopy(self.assemblies)
        neg_zero_list_asm["active_site"]["materialized_targets"][2] = (
            copy.deepcopy(
                neg_zero_list_asm["active_site"]["materialized_by_target_id"][
                    "T004"
                ]
            )
        )
        t4_list_excl_atoms = neg_zero_list_asm["active_site"][
            "materialized_targets"
        ][2]["local_geometry_record"]["modeled_metal_site_geometries"][0][
            "excluded_atoms"
        ]
        zero_dist_indices = [
            idx
            for idx, atom_rec in enumerate(t4_list_excl_atoms)
            if atom_rec.get("distance_a") == 0.0
        ]
        self.assertTrue(len(zero_dist_indices) >= 1)
        z_idx = zero_dist_indices[0]
        t4_list_excl_atoms[z_idx]["distance_a"] = -0.0
        self.assertEqual(
            math.copysign(
                1.0,
                neg_zero_list_asm["active_site"]["materialized_by_target_id"][
                    "T004"
                ]["local_geometry_record"]["modeled_metal_site_geometries"][0][
                    "excluded_atoms"
                ][z_idx]["distance_a"],
            ),
            1.0,
        )
        self.assertEqual(
            math.copysign(1.0, t4_list_excl_atoms[z_idx]["distance_a"]),
            -1.0,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"active_site\.materialized_by_target_id\['T004'\] disagrees with materialized_targets entry",
        ):
            verify_stage3_source_contract_assemblies(neg_zero_list_asm)

        # 1. Retained U11 target_metadata_contract_record False -> 0 fails closed (#1625)
        u11_meta_zero_asm = copy.deepcopy(self.assemblies)
        u11_meta_zero_asm["active_site"]["materialized_by_target_id"]["T004"][
            "target_metadata_contract_record"
        ]["archive_truth_verified"] = 0
        u11_meta_zero_asm["active_site"]["materialized_targets"][2] = (
            copy.deepcopy(
                u11_meta_zero_asm["active_site"]["materialized_by_target_id"][
                    "T004"
                ]
            )
        )
        with self.assertRaisesRegex(
            ValueError,
            r"active_site\.T004: target_metadata_contract_record disagrees with replay verification",
        ):
            verify_stage3_source_contract_assemblies(u11_meta_zero_asm)

        # 2. Independently copied materialized_targets list entry inventory True -> 1 fails closed (#1625)
        u11_list_int_asm = copy.deepcopy(self.assemblies)
        u11_list_int_asm["active_site"]["materialized_targets"][2] = (
            copy.deepcopy(
                u11_list_int_asm["active_site"]["materialized_by_target_id"][
                    "T004"
                ]
            )
        )
        u11_list_int_asm["active_site"]["materialized_targets"][2][
            "inventory_record"
        ]["parent_bytes_verified"] = 1
        self.assertIs(
            u11_list_int_asm["active_site"]["materialized_by_target_id"][
                "T004"
            ]["inventory_record"]["parent_bytes_verified"],
            True,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"active_site\.materialized_by_target_id\['T004'\] disagrees with materialized_targets entry",
        ):
            verify_stage3_source_contract_assemblies(u11_list_int_asm)

        # 3. Separately valid same-target T16 headline source with different prerecorded_provenance_id fails closed (#1628)
        alt_t2_hl_src = build_t16_independent_headline_selection_source_record(
            target_id="T002",
            selected_candidate_chains=["A", "B"],
            headline_interface_id="T002_iface_AB_canonical",
            headline_mapping="AB:AB",
            selection_reason_kind="prerecorded_target_manifest_binding",
            selection_reason=(
                "Prerecorded canonical biological dimer order AB:AB in target manifest for T002."
            ),
            prerecorded_provenance_id="target_manifest_T002_v2_forged",
        )
        verify_t16_independent_headline_selection_source_record(alt_t2_hl_src)
        bad_hl_src_asm = copy.deepcopy(self.assemblies)
        bad_hl_src_asm["evaluators"]["t16_by_target_id"]["T002"][
            "independent_headline_source_record"
        ] = copy.deepcopy(alt_t2_hl_src)
        with self.assertRaisesRegex(
            ValueError,
            r"T002: T16 independent_headline_source_record disagrees with unified_contract",
        ):
            verify_stage3_source_contract_assemblies(bad_hl_src_asm)

        # 4. Independently copied outer T16 reference_sequence_inventory bound_model_num 1 -> True fails closed (#1628)
        outer_inv_bool_asm = copy.deepcopy(self.assemblies)
        t2_t16_b = outer_inv_bool_asm["evaluators"]["t16_by_target_id"]["T002"]
        t2_t16_b["reference_sequence_inventory"] = copy.deepcopy(
            t2_t16_b["unified_contract"]["reference_sequence_inventory"]
        )
        t2_t16_b["reference_sequence_inventory"]["bound_model_num"] = True
        self.assertIs(
            type(
                t2_t16_b["unified_contract"]["reference_sequence_inventory"][
                    "bound_model_num"
                ]
            ),
            int,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"T002: T16 outer sequence inventory, mapping contract, or BSA/PISA contract disagrees with embedded unified_contract",
        ):
            verify_stage3_source_contract_assemblies(outer_inv_bool_asm)

        # 5. Missing T002_HOMODIMER synthetic_homodimer_derivation_lineage fails closed (#1628)
        missing_hd_lineage_asm = copy.deepcopy(self.assemblies)
        missing_hd_lineage_asm["evaluators"]["t16_by_target_id"][
            HOMODIMER_T16_EXAMPLE_TARGET_ID
        ].pop("synthetic_homodimer_derivation_lineage", None)
        with self.assertRaisesRegex(
            ValueError,
            r"T002_HOMODIMER\.synthetic_homodimer_derivation_lineage disagrees with verified T002 derivation lineage",
        ):
            verify_stage3_source_contract_assemblies(missing_hd_lineage_asm)

        # 6. T002_HOMODIMER synthetic_homodimer_derivation_lineage enrolled_cohort_target False -> 0 fails closed (#1628)
        hd_lineage_int_asm = copy.deepcopy(self.assemblies)
        hd_lineage_int_asm["evaluators"]["t16_by_target_id"][
            HOMODIMER_T16_EXAMPLE_TARGET_ID
        ]["synthetic_homodimer_derivation_lineage"][
            "enrolled_cohort_target"
        ] = 0
        with self.assertRaisesRegex(
            ValueError,
            r"evaluators\.t16\.T002_HOMODIMER\.synthetic_homodimer_derivation_lineage\.enrolled_cohort_target must be a strict bool",
        ):
            verify_stage3_source_contract_assemblies(hd_lineage_int_asm)

    def test_aggregate_intake_receipt_strict_value_and_type_equality(
        self,
    ) -> None:
        """Verify strict value and runtime type equality across aggregate intake/quota/exclusion receipts and detached list/map views (#1623, #1674)."""
        # 1. Clean aggregate positive control and baseline shared-receipt aliasing check
        self.assertIs(
            self.assemblies["intake_and_quota"]["candidate_receipts"][0],
            self.assemblies["intake_and_quota"][
                "candidate_receipts_by_target_id"
            ]["T001"],
        )
        self.assertEqual(
            verify_stage3_source_contract_assemblies(self.assemblies),
            self.assemblies["summary_receipt"],
        )

        # 2. Receipt dictionary key-ordering invariance positive control while target-map canonical order remains strict
        reordered_receipt_keys_asm = copy.deepcopy(self.assemblies)
        reordered_intake = reordered_receipt_keys_asm["intake_and_quota"]
        orig_t1_rec = self.assemblies["intake_and_quota"][
            "candidate_receipts"
        ][0]
        reordered_t1_rec = {
            k: copy.deepcopy(v)
            for k, v in reversed(list(orig_t1_rec.items()))
        }
        self.assertNotEqual(
            list(reordered_t1_rec.keys()), list(orig_t1_rec.keys())
        )
        self.assertEqual(
            canonical_json_bytes(reordered_t1_rec),
            canonical_json_bytes(orig_t1_rec),
        )
        reordered_intake["candidate_receipts"][0] = reordered_t1_rec
        reordered_intake["candidate_receipts_by_target_id"]["T001"] = (
            copy.deepcopy(reordered_t1_rec)
        )
        orig_quota = self.assemblies["intake_and_quota"][
            "cohort_quota_receipt"
        ]
        reordered_intake["cohort_quota_receipt"] = {
            k: copy.deepcopy(v) for k, v in reversed(list(orig_quota.items()))
        }
        orig_excl = self.assemblies["intake_and_quota"][
            "dev_exclusions_receipt"
        ]
        reordered_intake["dev_exclusions_receipt"] = {
            k: copy.deepcopy(v) for k, v in reversed(list(orig_excl.items()))
        }
        self.assertEqual(
            verify_stage3_source_contract_assemblies(
                reordered_receipt_keys_asm
            ),
            self.assemblies["summary_receipt"],
        )

        noncanonical_target_map_asm = copy.deepcopy(self.assemblies)
        noncanonical_target_map_asm["intake_and_quota"][
            "candidate_receipts_by_target_id"
        ] = dict(
            reversed(
                list(
                    noncanonical_target_map_asm["intake_and_quota"][
                        "candidate_receipts_by_target_id"
                    ].items()
                )
            )
        )
        with self.assertRaisesRegex(
            ValueError,
            r"intake_and_quota candidate_receipts list and candidate_receipts_by_target_id map must both enumerate all 48 targets in canonical T001\.\.T048 order",
        ):
            verify_stage3_source_contract_assemblies(
                noncanonical_target_map_asm
            )

        # 3. Coherent list+map bool/int alias negatives on candidate_receipts, cohort_quota_receipt, and dev_exclusions_receipt
        # (a) synthetic_fixture: True -> 1 with unchanged self-digest
        bad_syn_alias_asm = copy.deepcopy(self.assemblies)
        t1_syn_rec = bad_syn_alias_asm["intake_and_quota"][
            "candidate_receipts"
        ][0]
        self.assertIs(
            t1_syn_rec,
            bad_syn_alias_asm["intake_and_quota"][
                "candidate_receipts_by_target_id"
            ]["T001"],
        )
        t1_syn_rec["synthetic_fixture"] = 1
        self.assertIs(
            type(
                bad_syn_alias_asm["intake_and_quota"][
                    "candidate_receipts_by_target_id"
                ]["T001"]["synthetic_fixture"]
            ),
            int,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"intake_and_quota candidate receipt for 'T001' disagrees with audit_candidate replay from raw source bytes",
        ):
            verify_stage3_source_contract_assemblies(bad_syn_alias_asm)

        # (b) quota_contract_valid: True -> 1 with unchanged self-digest
        bad_quota_alias_asm = copy.deepcopy(self.assemblies)
        bad_quota_alias_asm["intake_and_quota"]["cohort_quota_receipt"][
            "quota_contract_valid"
        ] = 1
        with self.assertRaisesRegex(
            ValueError,
            r"intake_and_quota\.cohort_quota_receipt disagrees with replay from source_pool and dev_exclusions",
        ):
            verify_stage3_source_contract_assemblies(bad_quota_alias_asm)

        # (c) diffraction_dataset_count: 1 -> True with unchanged self-digest
        bad_diff_cnt_alias_asm = copy.deepcopy(self.assemblies)
        t1_diff_rec = bad_diff_cnt_alias_asm["intake_and_quota"][
            "candidate_receipts"
        ][0]
        self.assertIs(
            t1_diff_rec,
            bad_diff_cnt_alias_asm["intake_and_quota"][
                "candidate_receipts_by_target_id"
            ]["T001"],
        )
        t1_diff_rec["diffraction_dataset_count"] = True
        self.assertIs(
            type(
                bad_diff_cnt_alias_asm["intake_and_quota"][
                    "candidate_receipts_by_target_id"
                ]["T001"]["diffraction_dataset_count"]
            ),
            bool,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"intake_and_quota candidate receipt for 'T001' disagrees with audit_candidate replay from raw source bytes",
        ):
            verify_stage3_source_contract_assemblies(bad_diff_cnt_alias_asm)

        # (d) Nested candidate_receipts bool/int aliases (polymer_evidence, holo_metal_classification, deposition_r_free)
        for sub_key, leaf_key, alias_val in (
            ("polymer_evidence", "has_standard_polymer_chains", 1),
            ("polymer_evidence", "ca_only", 0),
            ("holo_metal_classification", "is_holo_or_metalloprotein", 1),
            (
                "deposition_r_free",
                "refmac_substituted_for_deposited_r_free",
                0,
            ),
        ):
            bad_nested_alias_asm = copy.deepcopy(self.assemblies)
            bad_nested_alias_asm["intake_and_quota"]["candidate_receipts"][0][
                sub_key
            ][leaf_key] = alias_val
            with self.assertRaisesRegex(
                ValueError,
                r"intake_and_quota candidate receipt for 'T001' disagrees with audit_candidate replay from raw source bytes",
            ):
                verify_stage3_source_contract_assemblies(bad_nested_alias_asm)

        # (e) Existing rejection controls on rehashed dev_exclusions_receipt bool/int aliases
        #     (bound_exclusions_receipt_sha256 already distinguishes these from replayed_dev_excl;
        #     the unchanged-self-hash candidate/quota cases above and detached list/map cases below
        #     isolate the newly strict _strict_value_and_type_equal comparison)
        for excl_sub_key, excl_leaf_key, excl_alias_val in (
            ("source_roles", "onesar_local_bytes_verified", 1),
            ("counts", "separate_1sar_accessions", True),
        ):
            bad_excl_alias_asm = copy.deepcopy(self.assemblies)
            bad_excl_rec = bad_excl_alias_asm["intake_and_quota"][
                "dev_exclusions_receipt"
            ]
            bad_excl_rec[excl_sub_key][excl_leaf_key] = excl_alias_val
            bad_excl_rec["bound_exclusions_receipt_sha256"] = (
                canonical_json_sha256(
                    {
                        k: v
                        for k, v in bad_excl_rec.items()
                        if k != "bound_exclusions_receipt_sha256"
                    }
                )
            )
            with self.assertRaisesRegex(
                ValueError,
                r"intake_and_quota: dev_exclusions_receipt disagrees with replayed dev_exclusions_source_bytes",
            ):
                verify_stage3_source_contract_assemblies(bad_excl_alias_asm)

        # 4. Independently detached list-only and map-only mismatch negatives (explicitly detaching with deepcopy first)
        for view_kind in ("list_only", "map_only"):
            for mut_key, mut_val, expected_orig_type in (
                ("synthetic_fixture", 1, bool),
                ("diffraction_dataset_count", True, int),
                ("d_min", 1.25, float),
            ):
                detached_asm = copy.deepcopy(self.assemblies)
                det_intake = detached_asm["intake_and_quota"]
                if view_kind == "list_only":
                    det_intake["candidate_receipts"][0] = copy.deepcopy(
                        det_intake["candidate_receipts"][0]
                    )
                    target_rec = det_intake["candidate_receipts"][0]
                    untouched_rec = det_intake[
                        "candidate_receipts_by_target_id"
                    ]["T001"]
                else:
                    det_intake["candidate_receipts_by_target_id"]["T001"] = (
                        copy.deepcopy(
                            det_intake["candidate_receipts_by_target_id"][
                                "T001"
                            ]
                        )
                    )
                    target_rec = det_intake[
                        "candidate_receipts_by_target_id"
                    ]["T001"]
                    untouched_rec = det_intake["candidate_receipts"][0]
                self.assertIsNot(target_rec, untouched_rec)
                target_rec[mut_key] = mut_val
                self.assertIs(type(untouched_rec[mut_key]), expected_orig_type)
                self.assertEqual(
                    untouched_rec[mut_key],
                    self.assemblies["intake_and_quota"]["candidate_receipts"][
                        0
                    ][mut_key],
                )
                with self.assertRaisesRegex(
                    ValueError,
                    r"intake_and_quota\.candidate_receipts_by_target_id\['T001'\] disagrees with candidate_receipts list entry",
                ):
                    verify_stage3_source_contract_assemblies(detached_asm)

        # 5. Coherent list+map exact value mutation controls on candidate_receipts and cohort_quota_receipt
        coherent_val_asm = copy.deepcopy(self.assemblies)
        coherent_val_asm["intake_and_quota"]["candidate_receipts"][0][
            "d_min"
        ] = 1.25
        with self.assertRaisesRegex(
            ValueError,
            r"intake_and_quota candidate receipt for 'T001' disagrees with audit_candidate replay from raw source bytes",
        ):
            verify_stage3_source_contract_assemblies(coherent_val_asm)

        coherent_sha_asm = copy.deepcopy(self.assemblies)
        coherent_sha_asm["intake_and_quota"]["candidate_receipts"][0][
            "candidate_contract_sha256"
        ] = ("0" * 64)
        with self.assertRaisesRegex(
            ValueError,
            r"intake_and_quota candidate receipt for 'T001' disagrees with audit_candidate replay from raw source bytes",
        ):
            verify_stage3_source_contract_assemblies(coherent_sha_asm)

        coherent_quota_val_asm = copy.deepcopy(self.assemblies)
        coherent_quota_val_asm["intake_and_quota"]["cohort_quota_receipt"][
            "total_candidates"
        ] = 47
        with self.assertRaisesRegex(
            ValueError,
            r"intake_and_quota\.cohort_quota_receipt disagrees with replay from source_pool and dev_exclusions",
        ):
            verify_stage3_source_contract_assemblies(coherent_quota_val_asm)


class TestStage3HumanIntegrationAndBundlePackaging(unittest.TestCase):
    """Focused tests for Stage 3 human allocation, Custodian seals, session packet projections, and bundle packaging (Task 3612)."""

    _AUTHORITATIVE_STANDARD_RFREE_REDACTION_NOTE = (
        "Standard R_free score readouts and tokens are redacted across packet "
        "metadata, public selection views, coordinate/restraint text lines, and "
        "non-flag MTZ descriptive/header cards while preserving the whitelisted "
        "partition flag column card."
    )
    _AUTHORITATIVE_RSLEEP_HOLDOUT_REDACTION_NOTE = (
        "Sealed R_sleep scores, sleep_hkls inventories, partition seeds, "
        "and supported representations (raw bytes, UTF-8/Latin-1 text, hex, "
        "and standard/URL-safe base64) of the independently supplied synthetic "
        "Custodian HMAC key are absent from inspected packet bytes; arbitrary "
        "custom encodings/obfuscations and real OS/hardware enclave secret "
        "isolation remain unassessed."
    )
    _AUTHORITATIVE_EXPLANATORY_NOTE_BY_PATH: dict[tuple[str, ...], str] = {
        (
            "redaction_obligations",
            "standard_r_free_score_redaction",
            "note",
        ): _AUTHORITATIVE_STANDARD_RFREE_REDACTION_NOTE,
        (
            "standard_r_free_score_redaction",
            "note",
        ): _AUTHORITATIVE_STANDARD_RFREE_REDACTION_NOTE,
        (
            "redaction_obligations",
            "r_sleep_score_and_holdout_redaction",
            "note",
        ): _AUTHORITATIVE_RSLEEP_HOLDOUT_REDACTION_NOTE,
        (
            "r_sleep_score_and_holdout_redaction",
            "note",
        ): _AUTHORITATIVE_RSLEEP_HOLDOUT_REDACTION_NOTE,
    }
    _FORBIDDEN_IDENTITY_ONLY_RE = re.compile(
        r"\b(?:T0[0-4][0-9]|9S[0-4][0-9]|R0[1-3]|S0[0-8][0-9])\b",
        re.IGNORECASE,
    )

    @classmethod
    def setUpClass(cls) -> None:
        cls.assemblies = assemble_all_stage3_source_contracts()
        cls.pool = cls.assemblies["source_pool"]
        cls.intake = cls.assemblies["intake_and_quota"]
        cls.dedup = cls.assemblies["dedup"]
        cls.rsleep = cls.assemblies["rsleep"]
        cls.active_site = cls.assemblies["active_site"]
        cls.human_and_custody = cls.assemblies["human_and_custody"]
        cls.payloads = build_stage3_bundle_payloads()

    def _assert_public_packet_free_of_leaks(
        self,
        pub_doc: dict[str, Any],
        *,
        forbidden_pdb_accessions: list[str],
        context: str,
    ) -> None:
        raw_text = canonical_json_bytes(pub_doc).decode("utf-8")
        self.assertNotIn(
            SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES.decode("ascii"),
            raw_text,
            msg=f"{context} leaked Custodian HMAC key ASCII",
        )
        self.assertNotIn(
            SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES.hex(),
            raw_text,
            msg=f"{context} leaked Custodian HMAC key hex",
        )
        for acc in forbidden_pdb_accessions:
            self.assertNotIn(
                acc,
                raw_text.upper(),
                msg=f"{context} leaked forbidden PDB accession {acc!r}",
            )

        for note_path, expected_note in (
            self._AUTHORITATIVE_EXPLANATORY_NOTE_BY_PATH.items()
        ):
            curr: Any = pub_doc
            for key_seg in note_path:
                self.assertIsInstance(
                    curr,
                    dict,
                    msg=f"{context} missing authoritative note path {note_path}",
                )
                self.assertIn(
                    key_seg,
                    curr,
                    msg=f"{context} missing authoritative note path {note_path}",
                )
                curr = curr[key_seg]
            self.assertEqual(
                curr,
                expected_note,
                msg=f"{context} altered authoritative explanatory note at {note_path}",
            )

        def _visit(node: Any, path: tuple[str, ...]) -> None:
            if isinstance(node, dict):
                for k, v in node.items():
                    key_str = str(k)
                    self.assertIsNone(
                        _FORBIDDEN_RAW_TOKEN_RE.search(key_str),
                        msg=f"{context} key at {(*path, key_str)} leaked forbidden token: {key_str!r}",
                    )
                    _visit(v, (*path, key_str))
            elif isinstance(node, list):
                for idx, item in enumerate(node):
                    _visit(item, (*path, str(idx)))
            elif isinstance(node, str):
                if (
                    path in self._AUTHORITATIVE_EXPLANATORY_NOTE_BY_PATH
                    and node
                    == self._AUTHORITATIVE_EXPLANATORY_NOTE_BY_PATH[path]
                ):
                    self.assertIsNone(
                        self._FORBIDDEN_IDENTITY_ONLY_RE.search(node),
                        msg=f"{context} authoritative note at {path} leaked identity token: {node!r}",
                    )
                else:
                    self.assertIsNone(
                        _FORBIDDEN_RAW_TOKEN_RE.search(node),
                        msg=f"{context} value at {path} leaked forbidden token: {node!r}",
                    )

        _visit(pub_doc, ())

    def test_human_allocation_seals_and_bounded_session_packet_projections(
        self,
    ) -> None:
        hc = self.human_and_custody
        self.assertEqual(
            hc["schema"], STAGE3_HUMAN_AND_CUSTODY_ASSEMBLY_SCHEMA
        )
        self.assertIs(hc["synthetic_fixture"], True)
        for false_flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
        ):
            self.assertIs(hc[false_flag], False)
        self.assertIsNone(hc["selected_identifier"])

        self.assertEqual(
            len(hc["target_inputs_by_id"]), SYNTHETIC_POOL_TARGET_COUNT
        )
        self.assertEqual(
            len(hc["frozen_input_tuples_by_id"]), SYNTHETIC_POOL_TARGET_COUNT
        )
        self.assertEqual(
            list(hc["refiner_source_attestation_bytes_by_id"].keys()),
            list(SYNTHETIC_REFINER_IDS),
        )

        alloc = hc["allocation_contract"]
        self.assertEqual(alloc["schema"], HUMAN_ALLOCATION_CONTRACT_SCHEMA)
        self.assertEqual(alloc["contract_id"], HUMAN_ALLOCATION_CONTRACT_ID)
        self.assertEqual(alloc["schedule_id_prefix"], HUMAN_SCHEDULE_ID_PREFIX)
        self.assertEqual(
            alloc["overlap_target_ids"], list(OVERLAP_TARGET_IDS_48_COHORT)
        )
        self.assertEqual(
            alloc["total_human_sessions"],
            HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS,
        )
        self.assertEqual(
            alloc["sessions_per_refiner"],
            {"R01": 28, "R02": 28, "R03": 28},
        )
        self.assertIs(alloc["public_packets_projected"], False)
        self.assertIs(alloc["runtime_execution_events_fabricated"], False)

        reverified_alloc = verify_private_human_allocation_and_schedule_contract(
            alloc,
            independent_authority=hc["independent_allocation_authority_bytes"],
            target_inputs_by_id=hc["target_inputs_by_id"],
            refiner_qualifications=hc["refiner_qualifications_input"],
            expected_schedules_by_target_id=alloc["schedules_by_target_id"],
            expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
            default_track_id="clean_null",
            human_scheduled_disposition="pending_human_session",
            schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
            forbidden_pdb_accessions=hc["forbidden_pdb_accessions"],
        )
        self.assertEqual(reverified_alloc, alloc)

        id_auth_audit = hc["derived_identity_authority"]
        self.assertEqual(
            id_auth_audit["schema"], HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA
        )
        self.assertEqual(
            id_auth_audit["source_carrier_kind"], "raw_utf8_json_bytes"
        )
        self.assertIsInstance(hc["independent_identity_authority_bytes"], bytes)
        reverified_id_auth = validate_and_derive_human_identity_authority(
            hc["independent_identity_authority_bytes"],
            verified_allocation_contract=alloc,
            expected_identity_authority_sha256=hc[
                "identity_authority_source_sha256"
            ],
            supplementary_forbidden_pdb_accessions=hc[
                "forbidden_pdb_accessions"
            ],
        )
        self.assertEqual(reverified_id_auth, id_auth_audit)

        # Verify all 48 schedules and all 48 Custodian seals
        self.assertEqual(
            len(hc["custodian_seals_by_target_id"]), SYNTHETIC_POOL_TARGET_COUNT
        )
        for tup in self.pool["targets"]:
            tid = tup["target_id"]
            rs_b = self.rsleep["targets_by_id"][tid]
            sched = alloc["schedules_by_target_id"][tid]
            v_sched = verify_rsleep_comparative_schedule(
                sched,
                expected_target_id=tid,
                expected_schedule_sha256=alloc["schedule_sha256_by_target_id"][
                    tid
                ],
            )
            self.assertEqual(v_sched, sched)
            seal = hc["custodian_seals_by_target_id"][tid]
            self.assertEqual(seal["schema"], RSLEEP_CUSTODIAN_SEAL_SCHEMA)
            self.assertEqual(seal["custodian_id"], SYNTHETIC_CUSTODIAN_ID)
            v_seal = verify_rsleep_custodian_seal(
                seal,
                expected_custodian_id=SYNTHETIC_CUSTODIAN_ID,
                expected_synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
                expected_schedule=sched,
                parent_mtz_bytes=rs_b["parent_mtz_bytes"],
                common_analysis_derivative_bytes=rs_b[
                    "common_analysis_derivative_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=rs_b[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                starting_model_bytes=tup["model_bytes"],
                allowed_restraint_bytes_by_id=tup[
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=rs_b["plan_receipt"],
                transformation_manifest=rs_b["transformation_manifest"],
                expected_target_id=tid,
            )
            self.assertEqual(v_seal, seal)
            self.assertEqual(
                v_seal["parent_mtz_sha256"], rs_b["parent_mtz_sha256"]
            )

        # Verify bounded representative sessions (S001, S002, S006, S049, S073) and 79 non-materialized sessions
        self.assertEqual(
            hc["materialized_session_ids"],
            list(REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS),
        )
        self.assertEqual(len(hc["non_materialized_session_ids"]), 79)
        self.assertEqual(
            hc["session_coverage_ledger"]["total_scheduled_sessions"], 84
        )
        self.assertEqual(
            hc["session_coverage_ledger"]["materialized_session_count"], 5
        )
        self.assertEqual(
            hc["session_coverage_ledger"]["non_materialized_session_count"], 79
        )
        self.assertIs(
            hc["runtime_custody_status"]["runtime_ordering_materialized"],
            False,
        )
        self.assertEqual(
            hc["runtime_custody_status"]["start_receipt_count"], 0
        )
        self.assertEqual(
            hc["runtime_custody_status"]["terminal_event_count"], 0
        )
        self.assertEqual(
            hc["runtime_custody_status"]["unlock_authorization_count"], 0
        )

        seen_exec_packet_ids: set[str] = set()
        seen_assessor_packet_ids: set[str] = set()
        for sid, expected_tid, expected_role, expected_repeat_of, expected_art_count in (
            ("S001", "T001", "primary", None, 3),
            ("S002", "T002", "primary", None, 3),
            ("S006", "T006", "primary", None, 2),
            ("S049", "T001", "overlap", None, 3),
            ("S073", "T001", "repeat", "S001", 3),
        ):
            proj = hc["materialized_session_projections_by_id"][sid]
            self.assertEqual(
                set(proj.keys()),
                {"executor_packet", "assessor_packet", "private_session_audit"},
            )
            exec_pkt = proj["executor_packet"]
            ass_pkt = proj["assessor_packet"]
            priv_audit = proj["private_session_audit"]
            self.assertEqual(exec_pkt["schema"], HUMAN_EXECUTOR_PACKET_SCHEMA)
            self.assertEqual(ass_pkt["schema"], HUMAN_ASSESSOR_PACKET_SCHEMA)
            self.assertEqual(
                priv_audit["schema"], HUMAN_PRIVATE_SESSION_PACKET_AUDIT_SCHEMA
            )
            self.assertEqual(priv_audit["target_id"], expected_tid)
            self.assertEqual(priv_audit["role"], expected_role)
            self.assertEqual(priv_audit["repeat_of"], expected_repeat_of)
            self.assertEqual(
                priv_audit["identity_authority_source_carrier_kind"],
                "raw_utf8_json_bytes",
            )
            self.assertEqual(len(exec_pkt["artifacts"]), expected_art_count)
            self.assertEqual(len(ass_pkt["artifacts"]), expected_art_count)
            self.assertNotIn(exec_pkt["executor_packet_id"], seen_exec_packet_ids)
            self.assertNotIn(
                ass_pkt["assessor_packet_id"], seen_assessor_packet_ids
            )
            seen_exec_packet_ids.add(exec_pkt["executor_packet_id"])
            seen_assessor_packet_ids.add(ass_pkt["assessor_packet_id"])

            # Verify zero unblinded token or secret leakage in public packets
            for pub_label, pub_doc in (
                ("executor_packet", exec_pkt),
                ("assessor_packet", ass_pkt),
            ):
                self._assert_public_packet_free_of_leaks(
                    pub_doc,
                    forbidden_pdb_accessions=hc["forbidden_pdb_accessions"],
                    context=f"{sid}.{pub_label}",
                )

    def test_human_and_custody_negative_controls_fail_closed(self) -> None:
        hc = self.human_and_custody
        alloc = hc["allocation_contract"]
        t1_tup = self.pool["targets_by_id"]["T001"]
        t1_rs = self.rsleep["targets_by_id"]["T001"]
        t1_seal = hc["custodian_seals_by_target_id"]["T001"]
        s1_proj = hc["materialized_session_projections_by_id"]["S001"]
        s1_deliv = hc["materialized_session_delivery_by_id"]["S001"]

        # 1. Cross-target derivative swap in target_inputs_by_id fails closed
        bad_deriv_asm = copy.deepcopy(self.assemblies)
        bad_deriv_asm["human_and_custody"]["target_inputs_by_id"]["T001"][
            "common_analysis_derivative_bytes"
        ] = self.rsleep["targets_by_id"]["T002"][
            "common_analysis_derivative_bytes"
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"human_and_custody\.T001: target_inputs_by_id or frozen_input_tuples_by_id disagrees with source_pool and rsleep",
        ):
            verify_stage3_source_contract_assemblies(bad_deriv_asm)

        # 2. Cross-target Custodian seal swap (T002 seal passed for S001 / T001) fails closed
        with self.assertRaisesRegex(
            ValueError,
            r"target_id|seal|signature|mismatch",
        ):
            verify_human_session_packet_projections(
                s1_proj,
                session_id="S001",
                allocation_contract=alloc,
                independent_authority=hc[
                    "independent_allocation_authority_bytes"
                ],
                independent_identity_authority=hc[
                    "independent_identity_authority_bytes"
                ],
                expected_identity_authority_sha256=hc[
                    "identity_authority_source_sha256"
                ],
                target_inputs_by_id=hc["target_inputs_by_id"],
                refiner_qualifications=hc["refiner_qualifications_input"],
                custodian_seal=hc["custodian_seals_by_target_id"]["T002"],
                expected_custodian_id=SYNTHETIC_CUSTODIAN_ID,
                expected_synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
                parent_mtz_bytes=t1_rs["parent_mtz_bytes"],
                forbidden_pdb_accessions=hc["forbidden_pdb_accessions"],
                common_analysis_derivative_bytes=t1_rs[
                    "common_analysis_derivative_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=t1_rs[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                starting_model_bytes=t1_tup["model_bytes"],
                allowed_restraint_bytes_by_id=t1_tup[
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=t1_rs["plan_receipt"],
                transformation_manifest=t1_rs["transformation_manifest"],
                private_packet_metadata=s1_deliv["private_packet_metadata"],
                readout_contract=s1_deliv["readout_contract"],
                expected_schedules_by_target_id=alloc["schedules_by_target_id"],
                expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
                default_track_id="clean_null",
                human_scheduled_disposition="pending_human_session",
                schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
            )

        # 3. Missing target in target_inputs_by_id fails closed
        missing_target_asm = copy.deepcopy(self.assemblies)
        missing_target_asm["human_and_custody"]["target_inputs_by_id"].pop(
            "T048", None
        )
        with self.assertRaisesRegex(
            ValueError,
            r"human_and_custody target_inputs_by_id or frozen_input_tuples_by_id keys do not cover all 48 targets",
        ):
            verify_stage3_source_contract_assemblies(missing_target_asm)

        # 4. Missing or corrupted refiner qualification source attestation bytes fails closed
        bad_qual_asm = copy.deepcopy(self.assemblies)
        bad_qual_asm["human_and_custody"]["refiner_qualifications_input"][0][
            "attestation_bytes"
        ] = b'{"corrupted":true}'
        with self.assertRaisesRegex(
            ValueError,
            r"human_and_custody refiner qualification source attestations or receipts disagree",
        ):
            verify_stage3_source_contract_assemblies(bad_qual_asm)

        # 5. Identity authority carrier mismatch (passing Mapping instead of raw UTF-8 JSON bytes, 3996) fails closed
        with self.assertRaisesRegex(
            ValueError,
            r"projections_bundle does not match authoritative recomputed session packet projections",
        ):
            verify_human_session_packet_projections(
                s1_proj,
                session_id="S001",
                allocation_contract=alloc,
                independent_authority=hc[
                    "independent_allocation_authority_bytes"
                ],
                independent_identity_authority=hc[
                    "independent_identity_authority_dict"
                ],
                expected_identity_authority_sha256=hc[
                    "identity_authority_source_sha256"
                ],
                target_inputs_by_id=hc["target_inputs_by_id"],
                refiner_qualifications=hc["refiner_qualifications_input"],
                custodian_seal=t1_seal,
                expected_custodian_id=SYNTHETIC_CUSTODIAN_ID,
                expected_synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
                parent_mtz_bytes=t1_rs["parent_mtz_bytes"],
                forbidden_pdb_accessions=hc["forbidden_pdb_accessions"],
                common_analysis_derivative_bytes=t1_rs[
                    "common_analysis_derivative_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=t1_rs[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                starting_model_bytes=t1_tup["model_bytes"],
                allowed_restraint_bytes_by_id=t1_tup[
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=t1_rs["plan_receipt"],
                transformation_manifest=t1_rs["transformation_manifest"],
                private_packet_metadata=s1_deliv["private_packet_metadata"],
                readout_contract=s1_deliv["readout_contract"],
                expected_schedules_by_target_id=alloc["schedules_by_target_id"],
                expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
                default_track_id="clean_null",
                human_scheduled_disposition="pending_human_session",
                schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
            )

        # 6. Parent MTZ or hygiene-matched control MTZ substituted as derivative MTZ fails closed
        for sub_mtz in (
            t1_rs["parent_mtz_bytes"],
            t1_rs["hygiene_matched_pre_rsleep_control_bytes"],
        ):
            with self.assertRaisesRegex(
                ValueError,
                r"r_sleep_score_and_holdout_redaction violation: common_analysis_derivative_bytes cannot be unmodified parent_mtz_bytes or hygiene_matched_pre_rsleep_control_bytes",
            ):
                verify_human_session_packet_projections(
                    s1_proj,
                    session_id="S001",
                    allocation_contract=alloc,
                    independent_authority=hc[
                        "independent_allocation_authority_bytes"
                    ],
                    independent_identity_authority=hc[
                        "independent_identity_authority_bytes"
                    ],
                    expected_identity_authority_sha256=hc[
                        "identity_authority_source_sha256"
                    ],
                    target_inputs_by_id=hc["target_inputs_by_id"],
                    refiner_qualifications=hc["refiner_qualifications_input"],
                    custodian_seal=t1_seal,
                    expected_custodian_id=SYNTHETIC_CUSTODIAN_ID,
                    expected_synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
                    parent_mtz_bytes=t1_rs["parent_mtz_bytes"],
                    forbidden_pdb_accessions=hc["forbidden_pdb_accessions"],
                    common_analysis_derivative_bytes=sub_mtz,
                    hygiene_matched_pre_rsleep_control_bytes=t1_rs[
                        "hygiene_matched_pre_rsleep_control_bytes"
                    ],
                    starting_model_bytes=t1_tup["model_bytes"],
                    allowed_restraint_bytes_by_id=t1_tup[
                        "allowed_restraint_bytes_by_id"
                    ],
                    plan_receipt=t1_rs["plan_receipt"],
                    transformation_manifest=t1_rs["transformation_manifest"],
                    private_packet_metadata=s1_deliv["private_packet_metadata"],
                    readout_contract=s1_deliv["readout_contract"],
                    expected_schedules_by_target_id=alloc[
                        "schedules_by_target_id"
                    ],
                    expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
                    default_track_id="clean_null",
                    human_scheduled_disposition="pending_human_session",
                    schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
                )

        # 7. Broken private_to_public_artifact_bindings or runtime_ordering_materialized promotion fails closed
        bad_binding_proj = copy.deepcopy(s1_proj)
        bad_binding_proj["private_session_audit"][
            "private_to_public_artifact_bindings"
        ][0]["public_relpath"] = "inputs/tampered_name.mtz"
        bad_binding_proj["private_session_audit"][
            "private_session_audit_sha256"
        ] = canonical_json_sha256(
            {
                k: v
                for k, v in bad_binding_proj["private_session_audit"].items()
                if k != "private_session_audit_sha256"
            }
        )
        with self.assertRaisesRegex(
            ValueError,
            r"private_to_public_artifact_bindings|projections_bundle does not match",
        ):
            verify_human_session_packet_projections(
                bad_binding_proj,
                session_id="S001",
                allocation_contract=alloc,
                independent_authority=hc[
                    "independent_allocation_authority_bytes"
                ],
                independent_identity_authority=hc[
                    "independent_identity_authority_bytes"
                ],
                expected_identity_authority_sha256=hc[
                    "identity_authority_source_sha256"
                ],
                target_inputs_by_id=hc["target_inputs_by_id"],
                refiner_qualifications=hc["refiner_qualifications_input"],
                custodian_seal=t1_seal,
                expected_custodian_id=SYNTHETIC_CUSTODIAN_ID,
                expected_synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
                parent_mtz_bytes=t1_rs["parent_mtz_bytes"],
                forbidden_pdb_accessions=hc["forbidden_pdb_accessions"],
                common_analysis_derivative_bytes=t1_rs[
                    "common_analysis_derivative_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=t1_rs[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                starting_model_bytes=t1_tup["model_bytes"],
                allowed_restraint_bytes_by_id=t1_tup[
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=t1_rs["plan_receipt"],
                transformation_manifest=t1_rs["transformation_manifest"],
                private_packet_metadata=s1_deliv["private_packet_metadata"],
                readout_contract=s1_deliv["readout_contract"],
                expected_schedules_by_target_id=alloc["schedules_by_target_id"],
                expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
                default_track_id="clean_null",
                human_scheduled_disposition="pending_human_session",
                schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
            )

        bad_rt_asm = copy.deepcopy(self.assemblies)
        bad_rt_asm["human_and_custody"]["runtime_custody_status"][
            "runtime_ordering_materialized"
        ] = True
        with self.assertRaisesRegex(
            ValueError,
            r"runtime_custody_status\.runtime_ordering_materialized must be False",
        ):
            verify_stage3_source_contract_assemblies(bad_rt_asm)

        # 8. Changed authoritative note or data-bearing field disclosure is rejected by both fixture guard and verifier (#1642)
        tampered_note_exec = copy.deepcopy(s1_proj["executor_packet"])
        leaked_note = (
            self._AUTHORITATIVE_STANDARD_RFREE_REDACTION_NOTE
            + " (leaked R_free = 0.2145 on T001)"
        )
        tampered_note_exec["standard_r_free_score_redaction"]["note"] = (
            leaked_note
        )
        tampered_note_exec["redaction_obligations"][
            "standard_r_free_score_redaction"
        ]["note"] = leaked_note
        with self.assertRaisesRegex(
            AssertionError,
            r"altered authoritative explanatory note",
        ):
            self._assert_public_packet_free_of_leaks(
                tampered_note_exec,
                forbidden_pdb_accessions=hc["forbidden_pdb_accessions"],
                context="S001.tampered_note_exec",
            )
        tampered_note_exec.pop("executor_packet_sha256", None)
        tampered_note_exec["executor_packet_sha256"] = canonical_json_sha256(
            tampered_note_exec
        )
        with self.assertRaises(ValueError):
            verify_human_executor_packet_projection(
                tampered_note_exec,
                session_id="S001",
                allocation_contract=alloc,
                independent_authority=hc[
                    "independent_allocation_authority_bytes"
                ],
                independent_identity_authority=hc[
                    "independent_identity_authority_bytes"
                ],
                expected_identity_authority_sha256=hc[
                    "identity_authority_source_sha256"
                ],
                target_inputs_by_id=hc["target_inputs_by_id"],
                refiner_qualifications=hc["refiner_qualifications_input"],
                custodian_seal=t1_seal,
                expected_custodian_id=SYNTHETIC_CUSTODIAN_ID,
                expected_synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
                parent_mtz_bytes=t1_rs["parent_mtz_bytes"],
                forbidden_pdb_accessions=hc["forbidden_pdb_accessions"],
                common_analysis_derivative_bytes=t1_rs[
                    "common_analysis_derivative_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=t1_rs[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                starting_model_bytes=t1_tup["model_bytes"],
                allowed_restraint_bytes_by_id=t1_tup[
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=t1_rs["plan_receipt"],
                transformation_manifest=t1_rs["transformation_manifest"],
                private_packet_metadata=s1_deliv["private_packet_metadata"],
                readout_contract=s1_deliv["readout_contract"],
                expected_schedules_by_target_id=alloc["schedules_by_target_id"],
                expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
                default_track_id="clean_null",
                human_scheduled_disposition="pending_human_session",
                schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
            )

        tampered_field_exec = copy.deepcopy(s1_proj["executor_packet"])
        tampered_field_exec["starting_model_relpath"] = "inputs/r_free.pdb"
        with self.assertRaisesRegex(
            AssertionError,
            r"value at \('starting_model_relpath',\) leaked forbidden token",
        ):
            self._assert_public_packet_free_of_leaks(
                tampered_field_exec,
                forbidden_pdb_accessions=hc["forbidden_pdb_accessions"],
                context="S001.tampered_field_exec",
            )

    def test_session_coverage_ledger_and_runtime_custody_status_source_replay(
        self,
    ) -> None:
        """Verify full source-bound reconstruction of session_coverage_ledger (#1643) and runtime_custody_status (#1644)."""
        verified_summary = verify_stage3_human_and_custody_contracts(
            self.human_and_custody,
            pool=self.pool,
            intake_assembly=self.intake,
            rsleep_assembly=self.rsleep,
        )
        self.assertEqual(
            verified_summary, self.human_and_custody["summary_receipt"]
        )

        def _rehash_human_ledger_and_custody(hc_doc: dict[str, Any]) -> None:
            cov_doc = hc_doc["session_coverage_ledger"]
            new_cov_sha = canonical_json_sha256(
                {
                    k: v
                    for k, v in cov_doc.items()
                    if k != "session_coverage_ledger_sha256"
                }
            )
            cov_doc["session_coverage_ledger_sha256"] = new_cov_sha

            rt_doc = hc_doc["runtime_custody_status"]
            new_rt_sha = canonical_json_sha256(
                {
                    k: v
                    for k, v in rt_doc.items()
                    if k != "runtime_custody_status_sha256"
                }
            )
            rt_doc["runtime_custody_status_sha256"] = new_rt_sha

            sum_doc = hc_doc["summary_receipt"]
            sum_doc["session_coverage_ledger_sha256"] = new_cov_sha
            sum_doc["runtime_custody_status_sha256"] = new_rt_sha
            sum_doc["human_and_custody_assembly_sha256"] = (
                canonical_json_sha256(
                    {
                        k: v
                        for k, v in sum_doc.items()
                        if k != "human_and_custody_assembly_sha256"
                    }
                )
            )

        # 1. #1643: Unmaterialized S003 row (entries[2]) mutations with coherently refreshed child and summary digests fail closed
        s3_orig = self.human_and_custody["session_coverage_ledger"]["entries"][
            2
        ]
        self.assertEqual(s3_orig["session_id"], "S003")
        self.assertIs(s3_orig["packet_projections_materialized"], False)
        self.assertNotIn(
            "S003", REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS
        )

        for field_key, forged_val in (
            ("target_id", "T004"),
            ("target_id", None),
            ("refiner_id", "R02"),
            ("repeat_of", "S001"),
            ("packet_projections_materialized", True),
            ("packet_projections_materialized", 0),
            (
                "projection_status",
                "representative_public_and_private_projections_materialized",
            ),
        ):
            bad_cov_hc = copy.deepcopy(self.human_and_custody)
            bad_cov_hc["session_coverage_ledger"]["entries"][2][
                field_key
            ] = forged_val
            _rehash_human_ledger_and_custody(bad_cov_hc)
            with self.assertRaisesRegex(
                ValueError,
                r"human_and_custody\.session_coverage_ledger disagrees with authoritative source replay from verified_sessions and materialized projections",
            ):
                verify_stage3_human_and_custody_contracts(
                    bad_cov_hc,
                    pool=self.pool,
                    intake_assembly=self.intake,
                    rsleep_assembly=self.rsleep,
                )

        # 2. #1644: Coherently rehashed runtime_custody_status mutations (different custodian_id, count, stage3_status, and typed aliases) fail closed
        for rt_field, forged_rt_val, expected_err_re in (
            (
                "custodian_id",
                "forged_custodian_v2",
                r"human_and_custody\.runtime_custody_status disagrees with authoritative source replay from verified Custodian seals and schedules",
            ),
            (
                "custodian_sealed_target_count",
                47,
                r"human_and_custody\.runtime_custody_status disagrees with authoritative source replay from verified Custodian seals and schedules",
            ),
            (
                "custodian_sealed_target_count",
                True,
                r"human_and_custody\.runtime_custody_status disagrees with authoritative source replay from verified Custodian seals and schedules",
            ),
            (
                "stage3_status",
                "forged_pre_execution_runtime_status",
                r"human_and_custody\.runtime_custody_status disagrees with authoritative source replay from verified Custodian seals and schedules",
            ),
            (
                "runtime_ordering_materialized",
                0,
                r"runtime_custody_status\.runtime_ordering_materialized must be a strict bool",
            ),
            (
                "start_receipt_count",
                False,
                r"runtime_custody_status\.start_receipt_count must be a strict int",
            ),
        ):
            bad_rt_hc = copy.deepcopy(self.human_and_custody)
            bad_rt_hc["runtime_custody_status"][rt_field] = forged_rt_val
            _rehash_human_ledger_and_custody(bad_rt_hc)
            with self.assertRaisesRegex(ValueError, expected_err_re):
                verify_stage3_human_and_custody_contracts(
                    bad_rt_hc,
                    pool=self.pool,
                    intake_assembly=self.intake,
                    rsleep_assembly=self.rsleep,
                )

    def test_bundle_payloads_write_check_and_directory_safety(self) -> None:
        # 1A. Cached defensive-copy semantics (separate from cache-cleared reconstruction) (#1645)
        cached_payloads_copy = build_stage3_bundle_payloads()
        self.assertIsNot(cached_payloads_copy, self.payloads)
        self.assertEqual(self.payloads, cached_payloads_copy)
        self.assertIn(BUNDLE_MANIFEST_FILENAME, self.payloads)
        cached_payloads_copy[BUNDLE_MANIFEST_FILENAME] = b"mutated-caller-copy"
        cached_payloads_copy["extra_caller_key.json"] = b"{}"
        self.assertEqual(build_stage3_bundle_payloads(), self.payloads)

        cached_assemblies_copy = assemble_all_stage3_source_contracts()
        self.assertIsNot(cached_assemblies_copy, self.assemblies)
        self.assertEqual(
            cached_assemblies_copy["summary_receipt"],
            self.assemblies["summary_receipt"],
        )
        cached_assemblies_copy["summary_receipt"][
            "intake_assembly_sha256"
        ] = "0" * 64
        self.assertEqual(
            assemble_all_stage3_source_contracts()["summary_receipt"],
            self.assemblies["summary_receipt"],
        )

        # Warm the per-target R_sleep cache wrapper explicitly and verify all 5 cache families are populated before clearing
        warm_t1_rsleep = _cached_target_rsleep_bundle(1)
        self.assertEqual(
            warm_t1_rsleep["transformation_manifest"],
            self.rsleep["targets_by_id"]["T001"]["transformation_manifest"],
        )
        self.assertGreaterEqual(
            _cached_default_stage3_bundle_payloads.cache_info().currsize, 1
        )
        self.assertGreaterEqual(
            _cached_stage3_source_contract_assemblies.cache_info().currsize, 1
        )
        self.assertGreaterEqual(
            _cached_target_rsleep_bundle.cache_info().currsize, 1
        )
        self.assertGreaterEqual(
            _cached_synthetic_stage3_source_pool.cache_info().currsize, 1
        )
        self.assertEqual(
            _cached_synthetic_target_source_tuple.cache_info().currsize,
            SYNTHETIC_POOL_TARGET_COUNT,
        )

        # 1B. One independently cache-cleared full reconstruction comparison across all 5 caches (#1645)
        clear_stage3_bundle_caches(include_synthetic_pool=True)
        self.assertEqual(
            _cached_default_stage3_bundle_payloads.cache_info().currsize, 0
        )
        self.assertEqual(
            _cached_stage3_source_contract_assemblies.cache_info().currsize, 0
        )
        self.assertEqual(_cached_target_rsleep_bundle.cache_info().currsize, 0)
        self.assertEqual(
            _cached_synthetic_stage3_source_pool.cache_info().currsize, 0
        )
        self.assertEqual(
            _cached_synthetic_target_source_tuple.cache_info().currsize, 0
        )
        rebuilt_payloads = build_stage3_bundle_payloads()
        rebuilt_assemblies = assemble_all_stage3_source_contracts()
        rebuilt_t1_rsleep = _cached_target_rsleep_bundle(1)
        self.assertEqual(rebuilt_payloads, self.payloads)
        self.assertEqual(
            rebuilt_assemblies["summary_receipt"],
            self.assemblies["summary_receipt"],
        )
        self.assertEqual(rebuilt_t1_rsleep, warm_t1_rsleep)
        self.assertEqual(
            _cached_default_stage3_bundle_payloads.cache_info().currsize, 1
        )
        self.assertEqual(
            _cached_stage3_source_contract_assemblies.cache_info().currsize, 1
        )
        self.assertEqual(_cached_target_rsleep_bundle.cache_info().currsize, 1)
        self.assertEqual(
            _cached_synthetic_stage3_source_pool.cache_info().currsize, 1
        )
        self.assertEqual(
            _cached_synthetic_target_source_tuple.cache_info().currsize,
            SYNTHETIC_POOL_TARGET_COUNT,
        )

        manifest_doc = json.loads(
            self.payloads[BUNDLE_MANIFEST_FILENAME].decode("utf-8")
        )
        self.assertEqual(
            manifest_doc["schema_id"], STAGE3_BUNDLE_MANIFEST_SCHEMA_ID
        )
        self.assertEqual(
            manifest_doc["bundle_directory"], DEFAULT_OUTPUT_RELPATH
        )
        for false_key in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "pass_criterion_bindings_modified",
            "runtime_ordering_materialized",
        ):
            self.assertIs(manifest_doc[false_key], False)
        self.assertIsNone(manifest_doc["selected_identifier"])

        # 1C. Local dependency source-pin coverage in bundle_manifest.json (#1647)
        stage3_mod_pins = manifest_doc["source_pins"]["stage3_modules"]
        expected_mod_ids = sorted(
            mod_id for mod_id, _rel, _role in STAGE3_MODULE_SPECS
        )
        self.assertEqual(sorted(stage3_mod_pins.keys()), expected_mod_ids)
        self.assertEqual(list(stage3_mod_pins.keys()), expected_mod_ids)
        for mod_id, mod_relpath, mod_role in STAGE3_MODULE_SPECS:
            self.assertIn(mod_id, stage3_mod_pins)
            mod_pin = stage3_mod_pins[mod_id]
            self.assertEqual(mod_pin["relative_path"], mod_relpath)
            self.assertEqual(mod_pin["role"], mod_role)
            self.assertEqual(
                mod_pin["sha256"],
                sha256_bytes((REPO_ROOT / mod_relpath).read_bytes()),
            )
            self.assertGreater(mod_pin["size_bytes"], 0)
        for dep_id, dep_relpath in (
            ("checkmymetal_local", "scripts/checkmymetal_local.py"),
            ("t03_reflection_retention", "scripts/t03_reflection_retention.py"),
            ("t16_interface_quality", "scripts/t16_interface_quality.py"),
        ):
            self.assertIn(dep_id, stage3_mod_pins)
            self.assertEqual(
                stage3_mod_pins[dep_id]["relative_path"], dep_relpath
            )

        # 1B. Source-field and reversible byte-carrier round-trip/replay checks (#1650, #1651)
        full_dedup = self.dedup["full_cohort_plan_assembly"]
        bounded_dedup = self.dedup["bounded_parser_example_assembly"]

        self.assertEqual(
            self.payloads["private/dedup/full_cohort_dedup_inventory_receipt.json"],
            canonical_json_bytes(full_dedup["inventory_binding_receipt"]),
        )
        self.assertEqual(
            self.payloads[
                "private/dedup/bounded_example_dedup_inventory_receipt.json"
            ],
            canonical_json_bytes(bounded_dedup["inventory_binding_receipt"]),
        )

        mmseqs2_pkg_raw = self.payloads[
            "private/dedup/bounded_example_mmseqs2_evidence_bundle.json"
        ]
        mmseqs2_pkg_doc = parse_strict_json_bytes(
            mmseqs2_pkg_raw,
            field_name="private/dedup/bounded_example_mmseqs2_evidence_bundle.json",
        )
        self.assertEqual(
            mmseqs2_pkg_doc["schema"],
            PACKAGED_MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
        )
        self.assertEqual(
            mmseqs2_pkg_doc["embedded_schema"],
            MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
        )
        self.assertEqual(
            mmseqs2_pkg_doc["evidence_bundle_sha256"],
            bounded_dedup["mmseqs2_screen_receipt"]["evidence_bundle_sha256"],
        )
        for pkg_inv in mmseqs2_pkg_doc["invocations"]:
            self.assertNotIn("raw_tsv_bytes", pkg_inv)
            carrier = pkg_inv["raw_tsv_bytes_carrier"]
            self.assertEqual(
                carrier["schema"], PACKAGED_RAW_BYTES_CARRIER_SCHEMA
            )
            self.assertEqual(carrier["field_name"], "raw_tsv_bytes")
            self.assertEqual(carrier["encoding"], "base64_ascii")
            self.assertEqual(carrier["byte_length"], 0)
            self.assertEqual(carrier["base64_ascii"], "")
            self.assertEqual(carrier["raw_sha256"], pkg_inv["raw_tsv_sha256"])

        decoded_mmseqs2 = decode_packaged_mmseqs2_evidence_bundle(
            mmseqs2_pkg_raw
        )
        self.assertEqual(decoded_mmseqs2, bounded_dedup["mmseqs2_evidence_bundle"])
        for dec_inv in decoded_mmseqs2["invocations"]:
            self.assertIsInstance(dec_inv["raw_tsv_bytes"], bytes)
            self.assertEqual(dec_inv["raw_tsv_bytes"], b"")

        replayed_mmseqs2_receipt = evaluate_mmseqs2_sequence_screen(
            decoded_mmseqs2,
            plan_receipt=bounded_dedup["pair_plan_receipt"],
            inventory_source=bounded_dedup["inventory_source_bytes"],
            expected_inventory_sha256=bounded_dedup["inventory_source_sha256"],
            dev_exclusions=self.intake["dev_exclusions_receipt"],
        )
        self.assertEqual(
            replayed_mmseqs2_receipt, bounded_dedup["mmseqs2_screen_receipt"]
        )

        usalign_pkg_raw = self.payloads[
            "private/dedup/bounded_example_usalign_evidences.json"
        ]
        usalign_pkg_doc = parse_strict_json_bytes(
            usalign_pkg_raw,
            field_name="private/dedup/bounded_example_usalign_evidences.json",
        )
        self.assertEqual(
            usalign_pkg_doc["schema"],
            PACKAGED_BOUNDED_USALIGN_EVIDENCES_SCHEMA,
        )
        self.assertEqual(
            usalign_pkg_doc["embedded_schema"],
            USALIGN_COMPARISON_EVIDENCE_SCHEMA,
        )
        self.assertEqual(
            usalign_pkg_doc["comparison_count"],
            len(bounded_dedup["usalign_comparison_evidences"]),
        )
        decoded_usalign = decode_packaged_usalign_comparison_evidences(
            usalign_pkg_raw
        )
        self.assertEqual(
            decoded_usalign, bounded_dedup["usalign_comparison_evidences"]
        )
        replayed_usalign_receipts = [
            evaluate_usalign_structural_comparison(
                ev,
                plan_receipt=bounded_dedup["pair_plan_receipt"],
                inventory_source=bounded_dedup["inventory_source_bytes"],
                expected_inventory_sha256=bounded_dedup[
                    "inventory_source_sha256"
                ],
                dev_exclusions=self.intake["dev_exclusions_receipt"],
            )
            for ev in decoded_usalign
        ]
        self.assertEqual(
            replayed_usalign_receipts,
            bounded_dedup["usalign_comparison_receipts"],
        )
        replayed_lineage_ev = {
            "schema": DEDUP_LINEAGE_EVIDENCE_SCHEMA,
            "synthetic_fixture": True,
            "raw_inventory_sha256": bounded_dedup["inventory_binding_receipt"][
                "raw_inventory_sha256"
            ],
            "canonical_inventory_sha256": bounded_dedup[
                "inventory_binding_receipt"
            ]["canonical_inventory_sha256"],
            "dedup_inventory_receipt_sha256": bounded_dedup[
                "inventory_binding_receipt"
            ]["dedup_inventory_receipt_sha256"],
            "dedup_pair_plan_receipt_sha256": bounded_dedup[
                "pair_plan_receipt"
            ]["dedup_pair_plan_receipt_sha256"],
            "inventory_source": copy.deepcopy(
                bounded_dedup["inventory_source_dict"]
            ),
            "mmseqs2_evidence_bundle": decoded_mmseqs2,
            "usalign_comparison_evidences": decoded_usalign,
            "plan_receipt": copy.deepcopy(bounded_dedup["pair_plan_receipt"]),
            "mmseqs2_screen_receipt": replayed_mmseqs2_receipt,
            "usalign_comparison_receipts": replayed_usalign_receipts,
        }
        self.assertEqual(
            evaluate_dedup_lineage(
                replayed_lineage_ev,
                expected_inventory_sha256=bounded_dedup[
                    "inventory_source_sha256"
                ],
                dev_exclusions=self.intake["dev_exclusions_receipt"],
            ),
            bounded_dedup["lineage_receipt"],
        )
        self.assertEqual(
            verify_dedup_lineage_receipt(
                bounded_dedup["lineage_receipt"],
                replayed_lineage_ev,
                inventory_source=bounded_dedup["inventory_source_bytes"],
                mmseqs2_evidence_bundle=decoded_mmseqs2,
                usalign_comparison_evidences=decoded_usalign,
                plan_receipt=bounded_dedup["pair_plan_receipt"],
                mmseqs2_screen_receipt=replayed_mmseqs2_receipt,
                usalign_comparison_receipts=replayed_usalign_receipts,
                expected_inventory_sha256=bounded_dedup[
                    "inventory_source_sha256"
                ],
                dev_exclusions=self.intake["dev_exclusions_receipt"],
            ),
            bounded_dedup["lineage_receipt"],
        )

        u11_pkg_doc = parse_strict_json_bytes(
            self.payloads[
                "private/active_site/u11_materialized_contracts_by_target.json"
            ],
            field_name="private/active_site/u11_materialized_contracts_by_target.json",
        )
        self.assertEqual(
            u11_pkg_doc["materialized_target_ids"],
            list(REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS),
        )
        for tid in REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS:
            u11_entry = u11_pkg_doc["materialized_by_target_id"][tid]
            src_mat = self.active_site["materialized_by_target_id"][tid]
            self.assertNotIn("selection_record", u11_entry)
            self.assertNotIn("target_metadata_document_sha256", u11_entry)
            self.assertNotIn("verification_receipt", u11_entry)
            self.assertEqual(
                u11_entry["selection_contract_record"],
                src_mat["selection_contract_record"],
            )
            self.assertEqual(
                u11_entry["target_metadata_sha256"],
                src_mat["target_metadata_sha256"],
            )
            self.assertEqual(
                u11_entry["target_metadata_sha256"],
                sha256_bytes(
                    canonical_json_bytes(u11_entry["target_metadata_document"])
                ),
            )
            self.assertNotEqual(
                u11_entry["target_metadata_sha256"],
                u11_entry["target_metadata_contract_record"][
                    "target_metadata_contract_sha256"
                ],
            )
            replayed_u11_reg = verify_active_site_result_free_registry_record(
                u11_entry["registry_record"],
                parent_model_bytes=self.pool["targets_by_id"][tid][
                    "model_bytes"
                ],
                annotation_document=canonical_json_bytes(
                    u11_entry["annotation_document"]
                ),
                selection_document=canonical_json_bytes(
                    u11_entry["selection_document"]
                ),
                target_metadata_document=canonical_json_bytes(
                    u11_entry["target_metadata_document"]
                ),
                inventory_record=u11_entry["inventory_record"],
                classification_record=u11_entry["classification_record"],
                selection_contract_record=u11_entry[
                    "selection_contract_record"
                ],
                target_metadata_contract_record=u11_entry[
                    "target_metadata_contract_record"
                ],
                local_geometry_record=u11_entry["local_geometry_record"],
                require_usable_frames=False,
                expected_parent_model_sha256=u11_entry["parent_model_sha256"],
                expected_inventory_sha256=u11_entry["inventory_record"][
                    "inventory_sha256"
                ],
                expected_annotation_document_sha256=u11_entry[
                    "annotation_document_sha256"
                ],
                expected_classification_contract_sha256=u11_entry[
                    "classification_record"
                ]["classification_contract_sha256"],
                expected_selection_document_sha256=u11_entry[
                    "selection_document_sha256"
                ],
                expected_selection_contract_sha256=u11_entry[
                    "selection_contract_record"
                ]["selection_contract_sha256"],
                expected_target_metadata_sha256=u11_entry[
                    "target_metadata_sha256"
                ],
                expected_target_metadata_contract_sha256=u11_entry[
                    "target_metadata_contract_record"
                ]["target_metadata_contract_sha256"],
                expected_local_geometry_contract_sha256=u11_entry[
                    "local_geometry_record"
                ]["local_geometry_contract_sha256"],
                expected_target_id=tid,
                expected_parent_dataset_id=f"{tid}_DS01",
                expected_parent_mtz_sha256=u11_entry["parent_mtz_sha256"],
            )
            self.assertEqual(replayed_u11_reg, u11_entry["registry_record"])

        # 2. Write and read-only --check verification on a clean temporary directory
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            out_dir = tmp_path / "stage3_bundle"
            written_manifest = write_stage3_bundle(out_dir, repo_root=REPO_ROOT)
            self.assertEqual(written_manifest, manifest_doc)
            verified_manifest = verify_stage3_bundle(
                out_dir, repo_root=REPO_ROOT
            )
            self.assertEqual(verified_manifest, manifest_doc)
            self.assertEqual(
                main(["--output-dir", str(out_dir), "--check"]), 0
            )

            # Verify on-disk public executor & assessor packets against on-disk delivered artifact files
            hc = self.human_and_custody
            alloc = hc["allocation_contract"]
            for sid in REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS:
                deliv = hc["materialized_session_delivery_by_id"][sid]
                tid = deliv["target_id"]
                tup = self.pool["targets_by_id"][tid]
                rs_b = self.rsleep["targets_by_id"][tid]
                seal = hc["custodian_seals_by_target_id"][tid]
                priv_audit = hc["materialized_session_projections_by_id"][sid][
                    "private_session_audit"
                ]
                exec_dir = out_dir / deliv["executor_bundle_dir_relpath"]
                ass_dir = out_dir / deliv["assessor_bundle_dir_relpath"]
                exec_bytes_by_rel = {
                    b["public_relpath"]: (
                        exec_dir / b["public_relpath"]
                    ).read_bytes()
                    for b in priv_audit["private_to_public_artifact_bindings"]
                }
                ass_bytes_by_rel = {
                    b["public_relpath"]: (
                        ass_dir / b["public_relpath"]
                    ).read_bytes()
                    for b in priv_audit["private_to_public_artifact_bindings"]
                }
                v_exec = verify_human_executor_packet_projection(
                    (exec_dir / "executor_packet.json").read_bytes(),
                    session_id=sid,
                    allocation_contract=alloc,
                    independent_authority=hc[
                        "independent_allocation_authority_bytes"
                    ],
                    independent_identity_authority=hc[
                        "independent_identity_authority_bytes"
                    ],
                    expected_identity_authority_sha256=hc[
                        "identity_authority_source_sha256"
                    ],
                    target_inputs_by_id=hc["target_inputs_by_id"],
                    refiner_qualifications=hc["refiner_qualifications_input"],
                    custodian_seal=seal,
                    expected_custodian_id=SYNTHETIC_CUSTODIAN_ID,
                    expected_synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
                    parent_mtz_bytes=rs_b["parent_mtz_bytes"],
                    forbidden_pdb_accessions=hc["forbidden_pdb_accessions"],
                    common_analysis_derivative_bytes=rs_b[
                        "common_analysis_derivative_bytes"
                    ],
                    hygiene_matched_pre_rsleep_control_bytes=rs_b[
                        "hygiene_matched_pre_rsleep_control_bytes"
                    ],
                    starting_model_bytes=tup["model_bytes"],
                    allowed_restraint_bytes_by_id=tup[
                        "allowed_restraint_bytes_by_id"
                    ],
                    artifact_bytes_by_relpath=exec_bytes_by_rel,
                    plan_receipt=rs_b["plan_receipt"],
                    transformation_manifest=rs_b["transformation_manifest"],
                    private_packet_metadata=deliv["private_packet_metadata"],
                    readout_contract=deliv["readout_contract"],
                    expected_schedules_by_target_id=alloc[
                        "schedules_by_target_id"
                    ],
                    expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
                    default_track_id="clean_null",
                    human_scheduled_disposition="pending_human_session",
                    schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
                )
                v_ass = verify_human_assessor_packet_projection(
                    (ass_dir / "assessor_packet.json").read_bytes(),
                    session_id=sid,
                    allocation_contract=alloc,
                    independent_authority=hc[
                        "independent_allocation_authority_bytes"
                    ],
                    independent_identity_authority=hc[
                        "independent_identity_authority_bytes"
                    ],
                    expected_identity_authority_sha256=hc[
                        "identity_authority_source_sha256"
                    ],
                    target_inputs_by_id=hc["target_inputs_by_id"],
                    refiner_qualifications=hc["refiner_qualifications_input"],
                    custodian_seal=seal,
                    expected_custodian_id=SYNTHETIC_CUSTODIAN_ID,
                    expected_synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
                    parent_mtz_bytes=rs_b["parent_mtz_bytes"],
                    forbidden_pdb_accessions=hc["forbidden_pdb_accessions"],
                    common_analysis_derivative_bytes=rs_b[
                        "common_analysis_derivative_bytes"
                    ],
                    hygiene_matched_pre_rsleep_control_bytes=rs_b[
                        "hygiene_matched_pre_rsleep_control_bytes"
                    ],
                    starting_model_bytes=tup["model_bytes"],
                    allowed_restraint_bytes_by_id=tup[
                        "allowed_restraint_bytes_by_id"
                    ],
                    artifact_bytes_by_relpath=ass_bytes_by_rel,
                    plan_receipt=rs_b["plan_receipt"],
                    transformation_manifest=rs_b["transformation_manifest"],
                    private_packet_metadata=deliv["private_packet_metadata"],
                    readout_contract=deliv["readout_contract"],
                    expected_schedules_by_target_id=alloc[
                        "schedules_by_target_id"
                    ],
                    expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
                    default_track_id="clean_null",
                    human_scheduled_disposition="pending_human_session",
                    schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
                )
                self.assertEqual(
                    v_exec["executor_packet_id"], deliv["executor_packet_id"]
                )
                self.assertEqual(
                    v_ass["assessor_packet_id"], deliv["assessor_packet_id"]
                )

            # 3. Read-only --check on missing directory does NOT create directory
            missing_dir = tmp_path / "does_not_exist_bundle"
            with self.assertRaisesRegex(
                ValueError,
                r"Stage 3 bundle directory does not exist",
            ):
                main(["--output-dir", str(missing_dir), "--check"])
            self.assertFalse(missing_dir.exists())

            # 4. Symlinked output root and symlinked parent directory fail closed
            sym_root = tmp_path / "sym_bundle_root"
            sym_root.symlink_to(out_dir)
            with self.assertRaisesRegex(
                ValueError,
                r"symlinked directory",
            ):
                write_stage3_bundle(sym_root)
            with self.assertRaisesRegex(
                ValueError,
                r"regular non-symlink directory",
            ):
                verify_stage3_bundle(sym_root)

            real_parent = tmp_path / "real_parent"
            real_parent.mkdir()
            sym_parent = tmp_path / "sym_parent"
            sym_parent.symlink_to(real_parent)
            with self.assertRaisesRegex(
                ValueError,
                r"symlinked parent directory",
            ):
                write_stage3_bundle(sym_parent / "child_bundle")

            # 5. Unexpected extra file and unexpected extra directory fail closed
            extra_file = out_dir / "private" / "human" / "unexpected_extra.json"
            extra_file.write_bytes(b"{}")
            with self.assertRaisesRegex(
                ValueError,
                r"unexpected extra files",
            ):
                verify_stage3_bundle(out_dir)
            with self.assertRaisesRegex(
                ValueError,
                r"unexpected extra files",
            ):
                write_stage3_bundle(out_dir)
            extra_file.unlink()

            extra_subdir = out_dir / "public_packets" / "unexpected_subdir"
            extra_subdir.mkdir()
            with self.assertRaisesRegex(
                ValueError,
                r"unexpected extra directories",
            ):
                verify_stage3_bundle(out_dir)
            with self.assertRaisesRegex(
                ValueError,
                r"unexpected extra directories",
            ):
                write_stage3_bundle(out_dir)
            extra_subdir.rmdir()

            # 6. Dangling symlink and regular symlink inside nested subdirectory fail closed
            dangling_link = out_dir / "private" / "human" / "dangling_link.json"
            dangling_link.symlink_to(tmp_path / "nonexistent_target_file.json")
            with self.assertRaisesRegex(
                ValueError,
                r"Refusing symlink or dangling symlink in Stage 3 bundle tree",
            ):
                verify_stage3_bundle(out_dir)
            with self.assertRaisesRegex(
                ValueError,
                r"Refusing symlink or dangling symlink in Stage 3 bundle tree",
            ):
                write_stage3_bundle(out_dir)
            dangling_link.unlink()

            # 7. Missing required file fails closed
            target_file = (
                out_dir / "private" / "human" / "session_coverage_ledger.json"
            )
            saved_bytes = target_file.read_bytes()
            target_file.unlink()
            with self.assertRaisesRegex(
                ValueError,
                r"missing required files",
            ):
                verify_stage3_bundle(out_dir)
            target_file.write_bytes(saved_bytes)

            # 8. Stale/modified file bytes fail closed and --check does not refresh them
            tampered_bytes = saved_bytes + b"\n"
            target_file.write_bytes(tampered_bytes)
            with self.assertRaisesRegex(
                ValueError,
                r"on-disk SHA-256/size .* disagrees with bundle_manifest\.json|stale or modified",
            ):
                main(["--output-dir", str(out_dir), "--check"])
            self.assertEqual(target_file.read_bytes(), tampered_bytes)
            target_file.write_bytes(saved_bytes)

            # 9. Governance flag promotion and stale source_pins in bundle_manifest.json fail closed
            manifest_path = out_dir / BUNDLE_MANIFEST_FILENAME
            orig_manifest_bytes = manifest_path.read_bytes()

            promoted_doc = copy.deepcopy(manifest_doc)
            promoted_doc["development_frozen"] = True
            manifest_path.write_bytes(canonical_json_bytes(promoted_doc))
            with self.assertRaisesRegex(
                ValueError,
                r"bundle_manifest\.json cannot assert development_frozen=True",
            ):
                verify_stage3_bundle(out_dir)

            stale_pin_doc = copy.deepcopy(manifest_doc)
            stale_pin_doc["source_pins"]["builder_script"]["sha256"] = "0" * 64
            stale_pin_doc.pop("manifest_sha256", None)
            stale_pin_doc["manifest_sha256"] = canonical_json_sha256(
                stale_pin_doc
            )
            manifest_path.write_bytes(canonical_json_bytes(stale_pin_doc))
            with self.assertRaisesRegex(
                ValueError,
                r"source_pins are stale or do not match current repository sources",
            ):
                verify_stage3_bundle(out_dir)
            manifest_path.write_bytes(orig_manifest_bytes)
            self.assertEqual(verify_stage3_bundle(out_dir), manifest_doc)

    def test_committed_default_stage3_bundle_readonly_verification(
        self,
    ) -> None:
        """Verify committed default bundle at REPO_ROOT / DEFAULT_OUTPUT_RELPATH read-only without writes or skips."""
        default_dir = REPO_ROOT / DEFAULT_OUTPUT_RELPATH
        self.assertTrue(
            default_dir.exists(),
            f"Committed Stage 3 default bundle directory does not exist: {default_dir}",
        )
        self.assertTrue(
            default_dir.is_dir(),
            f"Committed Stage 3 default bundle path is not a directory: {default_dir}",
        )
        self.assertFalse(
            default_dir.is_symlink(),
            f"Committed Stage 3 default bundle path must not be a symlink: {default_dir}",
        )

        before_snap = (
            TestReadonlyCheckerInventoryAndSymlinkImmutability._snapshot_tree_lstat(
                default_dir
            )
        )
        on_disk_file_relpaths = sorted(
            k for k, v in before_snap.items() if v.get("kind") == "file"
        )
        expected_file_relpaths = sorted(self.payloads.keys())
        inventory_diag_msg = (
            format_bundle_inventory_and_carrier_diagnostics(
                default_dir,
                self.payloads,
                on_disk_file_relpaths=on_disk_file_relpaths,
                repo_root=REPO_ROOT,
            )
            if (
                len(on_disk_file_relpaths) != 131
                or on_disk_file_relpaths != expected_file_relpaths
            )
            else None
        )
        self.assertEqual(
            len(on_disk_file_relpaths), 131, msg=inventory_diag_msg
        )
        self.assertEqual(
            on_disk_file_relpaths,
            expected_file_relpaths,
            msg=inventory_diag_msg,
        )
        self.assertFalse(
            any(v.get("kind") == "symlink" for v in before_snap.values())
        )

        verified_manifest = invoke_bundle_verifier_with_diagnostics(
            verify_stage3_bundle,
            default_dir,
            payloads=self.payloads,
            on_disk_file_relpaths=on_disk_file_relpaths,
            manifest_filename=BUNDLE_MANIFEST_FILENAME,
            repo_root=REPO_ROOT,
        )
        self.assertEqual(
            TestReadonlyCheckerInventoryAndSymlinkImmutability._snapshot_tree_lstat(
                default_dir
            ),
            before_snap,
        )

        rc_explicit = main(["--output-dir", str(default_dir), "--check"])
        self.assertEqual(rc_explicit, 0)
        rc_default = main(["--check"])
        self.assertEqual(rc_default, 0)
        self.assertEqual(
            TestReadonlyCheckerInventoryAndSymlinkImmutability._snapshot_tree_lstat(
                default_dir
            ),
            before_snap,
        )

        expected_manifest = json.loads(
            self.payloads[BUNDLE_MANIFEST_FILENAME].decode("utf-8")
        )
        self.assertEqual(verified_manifest, expected_manifest)
        self.assertEqual(
            verified_manifest["summary_counts"][
                "total_bundle_files_including_manifest"
            ],
            131,
        )
        self.assertEqual(
            verified_manifest["summary_counts"]["governed_sibling_artifacts"],
            130,
        )
        self.assertEqual(
            verified_manifest["summary_counts"]["private_custodian_files"],
            92,
        )
        self.assertEqual(
            verified_manifest["summary_counts"][
                "public_assessor_packet_files"
            ],
            19,
        )
        self.assertEqual(
            verified_manifest["summary_counts"][
                "public_executor_packet_files"
            ],
            19,
        )
        for relpath, expected_bytes in sorted(self.payloads.items()):
            disk_path = default_dir / relpath
            self.assertFalse(disk_path.is_symlink())
            self.assertTrue(disk_path.is_file())
            self.assertEqual(disk_path.read_bytes(), expected_bytes)

        self.assertEqual(
            verified_manifest["registration_status"],
            "selected_decisions_recorded",
        )
        self.assertIs(verified_manifest["synthetic_fixture"], True)
        self.assertIsNone(verified_manifest["selected_identifier"])
        for false_key in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "pass_criterion_bindings_modified",
            "runtime_ordering_materialized",
        ):
            self.assertIs(verified_manifest[false_key], False)


class TestPrimaryRefinerWithinTierIndexHelper(unittest.TestCase):
    """Independent fast unit test for strict zero-based _primary_refiner_for_within_tier_index (#1649)."""

    def test_zero_based_within_tier_index_mapping_and_strict_bounds(
        self,
    ) -> None:
        expected_by_index = {
            0: "R01",
            1: "R01",
            2: "R01",
            3: "R01",
            4: "R02",
            5: "R02",
            6: "R02",
            7: "R02",
            8: "R03",
            9: "R03",
            10: "R03",
            11: "R03",
        }
        for idx, expected_ref in expected_by_index.items():
            self.assertEqual(
                _primary_refiner_for_within_tier_index(idx), expected_ref
            )

        for bad_idx in (-1, 12, True, False, 0.0, "0", None):
            with self.assertRaises(ValueError):
                _primary_refiner_for_within_tier_index(bad_idx)

    def test_selected_mtz_observation_eligibility_guards(self) -> None:
        """Fast standalone verification of selected F/SIGF observation eligibility in extract_serialized_mtz_resolution_summary (#1613 / Task 4014)."""
        base_mtz = build_complete_neutral_mtz_bytes(target_index=1)
        base_summary = extract_serialized_mtz_resolution_summary(base_mtz)
        self.assertEqual(base_summary["observed_unique_asu_count"], 1100)
        self.assertEqual(base_summary["expected_unique_asu_count"], 1125)

        zero_neg_f_mtz = _mutate_mtz_column_words_with_coherent_headers(
            base_mtz,
            col_label="FOBS",
            new_values_by_row={0: 0.0, 1: -0.0, 2: -12.5},
        )
        zero_neg_summary = extract_serialized_mtz_resolution_summary(
            zero_neg_f_mtz
        )
        self.assertEqual(
            zero_neg_summary["observed_unique_asu_count"],
            base_summary["observed_unique_asu_count"],
        )
        self.assertAlmostEqual(
            zero_neg_summary["overall_completeness_percent"],
            base_summary["overall_completeness_percent"],
            places=12,
        )

        obs = mtz_observations(base_mtz, ("FOBS", "SIGFOBS"))
        f_vals = [
            float(struct.unpack("<f", words[0])[0]) for words in obs.values()
        ]
        min_f_row = f_vals.index(min(f_vals))
        max_f_row = f_vals.index(max(f_vals))
        nan_non_extrema_map = {
            r_idx: float("nan")
            for r_idx in range(len(f_vals))
            if r_idx not in {min_f_row, max_f_row}
        }
        nan_f_mtz = _mutate_mtz_column_words_with_coherent_headers(
            base_mtz,
            col_label="FOBS",
            new_values_by_row=nan_non_extrema_map,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"Serialized MTZ contains non-finite selected FOBS observation \(nan\) at reflection",
        ):
            extract_serialized_mtz_resolution_summary(nan_f_mtz)

        all_zero_sigf_mtz = _mutate_mtz_column_words_with_coherent_headers(
            base_mtz,
            col_label="SIGFOBS",
            fill_value=0.0,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"Serialized MTZ contains non-finite or non-positive selected SIGFOBS observation \(0\.0\) at reflection",
        ):
            extract_serialized_mtz_resolution_summary(all_zero_sigf_mtz)

    def test_bundle_verifier_failure_note_helper_preserves_value_error_and_formats_manifest_leaf_diff(
        self,
    ) -> None:
        """Verify invoke_bundle_verifier_with_diagnostics attaches single-leaf manifest diff and preserves original ValueError identity (#1682)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundle_dir = Path(tmpdir)
            manifest_rel = BUNDLE_MANIFEST_FILENAME
            source_pool_rel = "private/source_pool/source_pool_summary.json"
            (bundle_dir / "private" / "source_pool").mkdir(
                parents=True, exist_ok=True
            )

            expected_manifest_bytes = canonical_json_bytes(
                {
                    "component_summary_digests": {
                        "source_pool_manifest_sha256": "a" * 64,
                    },
                    "manifest_sha256": "1" * 64,
                }
            )
            actual_disk_manifest_bytes = canonical_json_bytes(
                {
                    "component_summary_digests": {
                        "source_pool_manifest_sha256": "b" * 64,
                    },
                    "manifest_sha256": "1" * 64,
                }
            )
            expected_pool_bytes = canonical_json_bytes(
                {
                    "source_pool_manifest_sha256": "a" * 64,
                    "target_digests": [
                        {"target_id": "T009", "d_min": 0.9999994}
                    ],
                }
            )
            actual_disk_pool_bytes = canonical_json_bytes(
                {
                    "source_pool_manifest_sha256": "b" * 64,
                    "target_digests": [
                        {"target_id": "T009", "d_min": 0.9999995}
                    ],
                }
            )
            (bundle_dir / manifest_rel).write_bytes(actual_disk_manifest_bytes)
            (bundle_dir / source_pool_rel).write_bytes(actual_disk_pool_bytes)

            payloads = {
                manifest_rel: expected_manifest_bytes,
                source_pool_rel: expected_pool_bytes,
            }
            on_disk_relpaths = sorted(payloads.keys())

            original_err = ValueError(
                "bundle_manifest.json byte mismatch against regenerated payload"
            )

            def _failing_verifier(
                target_dir: Path, *, repo_root: Path
            ) -> dict[str, Any]:
                self.assertEqual(target_dir, bundle_dir)
                self.assertEqual(repo_root, REPO_ROOT)
                raise original_err

            with self.assertRaises(ValueError) as err_ctx:
                invoke_bundle_verifier_with_diagnostics(
                    _failing_verifier,
                    bundle_dir,
                    payloads=payloads,
                    on_disk_file_relpaths=on_disk_relpaths,
                    manifest_filename=manifest_rel,
                    repo_root=REPO_ROOT,
                )

            self.assertIs(err_ctx.exception, original_err)
            notes_joined = "\n".join(getattr(original_err, "__notes__", []))
            self.assertIn(
                "Manifest Byte Comparison Orientation: expected=generated_in_memory_payload vs actual=committed_on_disk_file",
                notes_joined,
            )
            self.assertIn(
                "Note on Carrier Diagnostic Orientation Below:",
                notes_joined,
            )
            self.assertIn(
                "$bundle_manifest.json.component_summary_digests.source_pool_manifest_sha256",
                notes_joined,
            )
            self.assertIn(
                sha256_bytes(
                    expected_manifest_bytes, field_name="expected_manifest"
                ),
                notes_joined,
            )
            self.assertIn(
                sha256_bytes(
                    actual_disk_manifest_bytes, field_name="actual_manifest"
                ),
                notes_joined,
            )
            self.assertIn(
                "differing_target_digests (1): ['T009']",
                notes_joined,
            )

            original_err_2 = ValueError(
                "verifier rejection preserved when diagnostic builder raises"
            )

            def _failing_verifier_2(
                target_dir: Path, *, repo_root: Path
            ) -> dict[str, Any]:
                raise original_err_2

            def _raising_diag_builder(**_kwargs: Any) -> str:
                raise RuntimeError("simulated_diagnostic_builder_failure")

            with self.assertRaises(ValueError) as err_ctx_2:
                invoke_bundle_verifier_with_diagnostics(
                    _failing_verifier_2,
                    bundle_dir,
                    payloads=payloads,
                    on_disk_file_relpaths=on_disk_relpaths,
                    manifest_filename=manifest_rel,
                    repo_root=REPO_ROOT,
                    diagnostics_builder=_raising_diag_builder,
                )

            self.assertIs(err_ctx_2.exception, original_err_2)
            notes_2_joined = "\n".join(
                getattr(original_err_2, "__notes__", [])
            )
            self.assertIn(
                "Bundle verification diagnostic construction failed (RuntimeError: simulated_diagnostic_builder_failure)",
                notes_2_joined,
            )


class TestPackagedDedupByteCarrierCodec(unittest.TestCase):
    """Fast standalone unit tests for the reversible packaging byte-carrier codec (#1651 / Task 4078)."""

    def _make_sample_mmseqs2_bundle(self) -> dict[str, Any]:
        subj = [
            {
                "structural_chain_id": "T003:A",
                "sequence_length": 42,
                "sequence_sha256": sha256_bytes(b"A" * 42),
                "chain_coord_sha256": sha256_bytes(b"coord_T003_A"),
            },
            {
                "structural_chain_id": "1SAR:A",
                "sequence_length": 40,
                "sequence_sha256": sha256_bytes(b"C" * 40),
                "chain_coord_sha256": sha256_bytes(b"coord_1SAR_A"),
            },
        ]
        subj_sha = canonical_json_sha256({"subjects": subj})
        non_empty_tsv = b"T003:A\t1SAR:A\t0.145\t0.810\t0.820\n"
        return {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": sha256_bytes(b"sample_plan_sha"),
            "synthetic_fixture": True,
            "invocations": [
                build_synthetic_mmseqs2_invocation(
                    invocation_id="inv_empty",
                    screen_mode="primary_bidirectional",
                    direction="bidirectional",
                    subjects=subj,
                    subjects_sha=subj_sha,
                    raw_tsv_bytes=b"",
                ),
                {
                    **build_synthetic_mmseqs2_invocation(
                        invocation_id="inv_non_empty",
                        screen_mode="domain_coverage_guard",
                        direction="left_to_right",
                        subjects=subj,
                        subjects_sha=subj_sha,
                        raw_tsv_bytes=non_empty_tsv,
                    ),
                    "declared_row_count": 1,
                    "declared_blocking_hit_count": 0,
                },
            ],
        }

    def _make_sample_usalign_evidences(self) -> list[dict[str, Any]]:
        plan_stub = {
            "dedup_pair_plan_receipt_sha256": sha256_bytes(b"sample_plan_sha"),
            "synthetic_fixture": True,
        }
        chain_comp = {
            "pair_scope": "target_to_development",
            "comparison_key": [
                "usalign_chain_chain",
                "target_to_development",
                "chain_chain",
                "T003:A",
                "1SAR:A",
            ],
            "left_owner_id": "T003",
            "left_accession": "9S03",
            "left_chain_id": "A",
            "left_structural_chain_id": "T003:A",
            "left_sequence_length": 42,
            "left_chain_coord_sha256": sha256_bytes(b"coord_T003_A"),
            "right_owner_id": "1SAR",
            "right_accession": "1SAR",
            "right_chain_id": "A",
            "right_structural_chain_id": "1SAR:A",
            "right_sequence_length": 40,
            "right_chain_coord_sha256": sha256_bytes(b"coord_1SAR_A"),
        }
        dom_comp = {
            "pair_scope": "target_to_development",
            "comparison_key": [
                "usalign_domain_domain",
                "target_to_development",
                "domain_domain",
                "T003:A:dom1",
                "1SAR:A:dom1",
            ],
            "left_owner_id": "T003",
            "left_accession": "9S03",
            "left_chain_id": "A",
            "left_domain_id": "T003:A:dom1",
            "left_domain_residue_count": 42,
            "left_domain_coord_sha256": sha256_bytes(b"dom_T003_A"),
            "left_boundary_method": "synthetic_full_chain_single_domain_v1",
            "right_owner_id": "1SAR",
            "right_accession": "1SAR",
            "right_chain_id": "A",
            "right_domain_id": "1SAR:A:dom1",
            "right_domain_residue_count": 40,
            "right_domain_coord_sha256": sha256_bytes(b"dom_1SAR_A"),
            "right_boundary_method": "synthetic_full_chain_single_domain_v1",
        }
        return [
            build_synthetic_usalign_chain_evidence(
                plan=plan_stub, planned_comp=chain_comp
            ),
            build_synthetic_usalign_domain_evidence(
                plan=plan_stub, planned_comp=dom_comp
            ),
        ]

    def test_raw_bytes_carrier_round_trip_and_fail_closed_guards(self) -> None:
        # 1. Valid non-empty carrier positive first, then valid empty carrier positive
        payload = b"\x00\x01\xffT003:A\t1SAR:A\n"
        payload_sha = sha256_bytes(payload)
        carrier = encode_packaged_raw_bytes_carrier(
            payload,
            expected_field_name="raw_output_bytes",
            expected_sha256=payload_sha,
            min_byte_length=1,
        )
        carrier_snapshot = copy.deepcopy(carrier)
        decoded_payload = decode_packaged_raw_bytes_carrier(
            carrier,
            expected_field_name="raw_output_bytes",
            expected_sha256=payload_sha,
            min_byte_length=1,
        )
        self.assertIsInstance(decoded_payload, bytes)
        self.assertEqual(decoded_payload, payload)
        self.assertTrue(_strict_value_and_type_equal(carrier, carrier_snapshot))

        empty_sha = sha256_bytes(b"", allow_empty=True)
        self.assertEqual(
            empty_sha,
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        )
        empty_carrier = encode_packaged_raw_bytes_carrier(
            b"",
            expected_field_name="raw_tsv_bytes",
            expected_sha256=empty_sha,
            min_byte_length=0,
        )
        self.assertEqual(empty_carrier["base64_ascii"], "")
        self.assertEqual(empty_carrier["byte_length"], 0)
        self.assertEqual(empty_carrier["raw_sha256"], empty_sha)
        decoded_empty = decode_packaged_raw_bytes_carrier(
            empty_carrier,
            expected_field_name="raw_tsv_bytes",
            expected_sha256=empty_sha,
            min_byte_length=0,
        )
        self.assertIsInstance(decoded_empty, bytes)
        self.assertEqual(decoded_empty, b"")

        # Empty carrier rejected when min_byte_length=1 (US-align contract)
        with self.assertRaisesRegex(
            ValueError, r"byte_length \(0\) must be >= 1"
        ):
            encode_packaged_raw_bytes_carrier(
                b"",
                expected_field_name="raw_output_bytes",
                expected_sha256=empty_sha,
                min_byte_length=1,
            )
        with self.assertRaisesRegex(
            ValueError, r"byte_length must be >= 1"
        ):
            decode_packaged_raw_bytes_carrier(
                {**empty_carrier, "field_name": "raw_output_bytes"},
                expected_field_name="raw_output_bytes",
                expected_sha256=empty_sha,
                min_byte_length=1,
            )

        # 2. Reject non-bytes on encode (str, bytearray, memoryview, int, None)
        for bad_raw in ("abc", bytearray(b"abc"), memoryview(b"abc"), 123, None):
            with self.assertRaisesRegex(ValueError, r"must be exact raw bytes"):
                encode_packaged_raw_bytes_carrier(
                    bad_raw,
                    expected_field_name="raw_tsv_bytes",
                    expected_sha256=empty_sha,
                )

        # 3. Reject non-canonical base64 (whitespace, missing padding, URL-safe, non-zero pad bits "AB==")
        one_zero_sha = sha256_bytes(b"\x00")
        one_zero_carrier = encode_packaged_raw_bytes_carrier(
            b"\x00",
            expected_field_name="raw_tsv_bytes",
            expected_sha256=one_zero_sha,
        )
        self.assertEqual(one_zero_carrier["base64_ascii"], "AA==")

        for bad_b64, expected_re in (
            ("AA==\n", r"not valid padded standard ASCII base64"),
            ("AA", r"not valid padded standard ASCII base64"),
            ("-_==", r"not valid padded standard ASCII base64"),
            ("AB==", r"non-canonical base64"),
        ):
            bad_c = copy.deepcopy(one_zero_carrier)
            bad_c["base64_ascii"] = bad_b64
            with self.assertRaisesRegex(ValueError, expected_re):
                decode_packaged_raw_bytes_carrier(
                    bad_c,
                    expected_field_name="raw_tsv_bytes",
                    expected_sha256=one_zero_sha,
                )

        # 4. Reject byte_length mismatch, raw_sha256 mismatch, wrong schema/field_name/encoding, extra/missing keys
        bad_len = copy.deepcopy(one_zero_carrier)
        bad_len["byte_length"] = 2
        with self.assertRaisesRegex(ValueError, r"byte_length mismatch"):
            decode_packaged_raw_bytes_carrier(
                bad_len,
                expected_field_name="raw_tsv_bytes",
                expected_sha256=one_zero_sha,
            )

        bad_sha = copy.deepcopy(one_zero_carrier)
        bad_sha["raw_sha256"] = empty_sha
        with self.assertRaisesRegex(
            ValueError, r"raw_sha256 .* does not match sibling SHA-256"
        ):
            decode_packaged_raw_bytes_carrier(
                bad_sha,
                expected_field_name="raw_tsv_bytes",
                expected_sha256=one_zero_sha,
            )

        with self.assertRaisesRegex(
            ValueError, r"decoded bytes SHA-256 mismatch"
        ):
            decode_packaged_raw_bytes_carrier(
                {**one_zero_carrier, "raw_sha256": empty_sha},
                expected_field_name="raw_tsv_bytes",
                expected_sha256=empty_sha,
            )

        for key_name, bad_val in (
            ("schema", "wrong_schema_v1"),
            ("field_name", "raw_output_bytes"),
            ("encoding", "hex"),
        ):
            bad_meta = copy.deepcopy(one_zero_carrier)
            bad_meta[key_name] = bad_val
            with self.assertRaises(ValueError):
                decode_packaged_raw_bytes_carrier(
                    bad_meta,
                    expected_field_name="raw_tsv_bytes",
                    expected_sha256=one_zero_sha,
                )

        extra_key_c = {**one_zero_carrier, "extra": 1}
        with self.assertRaisesRegex(ValueError, r"Unsupported keys"):
            decode_packaged_raw_bytes_carrier(
                extra_key_c,
                expected_field_name="raw_tsv_bytes",
                expected_sha256=one_zero_sha,
            )
        missing_key_c = {
            k: v for k, v in one_zero_carrier.items() if k != "base64_ascii"
        }
        with self.assertRaisesRegex(ValueError, r"Missing required keys"):
            decode_packaged_raw_bytes_carrier(
                missing_key_c,
                expected_field_name="raw_tsv_bytes",
                expected_sha256=one_zero_sha,
            )

    def test_packaged_mmseqs2_and_usalign_bundle_codecs(self) -> None:
        # 1. MMseqs2 round-trip and negative guards
        mm_bundle = self._make_sample_mmseqs2_bundle()
        mm_bundle_snapshot = copy.deepcopy(mm_bundle)
        mm_pkg_doc = encode_packaged_mmseqs2_evidence_bundle(mm_bundle)
        self.assertTrue(
            _strict_value_and_type_equal(mm_bundle, mm_bundle_snapshot)
        )
        mm_pkg_doc_snapshot = copy.deepcopy(mm_pkg_doc)
        mm_pkg_bytes = canonical_json_bytes(mm_pkg_doc)
        decoded_mm_from_bytes = decode_packaged_mmseqs2_evidence_bundle(
            mm_pkg_bytes
        )
        decoded_mm_from_map = decode_packaged_mmseqs2_evidence_bundle(
            mm_pkg_doc
        )
        self.assertTrue(
            _strict_value_and_type_equal(mm_pkg_doc, mm_pkg_doc_snapshot)
        )
        self.assertTrue(
            _strict_value_and_type_equal(decoded_mm_from_bytes, mm_bundle)
        )
        self.assertTrue(
            _strict_value_and_type_equal(decoded_mm_from_map, mm_bundle)
        )

        # Unexpected bytes in a non-carrier field must fail closed on encode
        bad_mm_unexpected_bytes = copy.deepcopy(mm_bundle)
        bad_mm_unexpected_bytes["invocations"][0]["search_command_provenance"][
            "binary_version"
        ] = b"MMseqs2-bytes"
        with self.assertRaisesRegex(
            ValueError, r"must not contain raw bytes-like object"
        ):
            encode_packaged_mmseqs2_evidence_bundle(bad_mm_unexpected_bytes)

        # Mismatched output_tsv_sha256 vs raw_tsv_sha256 fails closed
        bad_mm_out_sha = copy.deepcopy(mm_bundle)
        bad_mm_out_sha["invocations"][0]["conversion_command_provenance"][
            "completion_receipt"
        ]["output_tsv_sha256"] = "0" * 64
        with self.assertRaisesRegex(
            ValueError, r"output_tsv_sha256 .* does not match raw_tsv_sha256"
        ):
            encode_packaged_mmseqs2_evidence_bundle(bad_mm_out_sha)

        # Tampered evidence_bundle_sha256 with coherently refreshed outer self-hash fails closed on decode
        tampered_mm_ev_sha = copy.deepcopy(mm_pkg_doc)
        tampered_mm_ev_sha["evidence_bundle_sha256"] = "f" * 64
        tampered_mm_ev_sha.pop(
            "packaged_mmseqs2_evidence_bundle_sha256", None
        )
        tampered_mm_ev_sha["packaged_mmseqs2_evidence_bundle_sha256"] = (
            canonical_json_sha256(tampered_mm_ev_sha)
        )
        with self.assertRaisesRegex(
            ValueError, r"evidence_bundle_sha256 mismatch"
        ):
            decode_packaged_mmseqs2_evidence_bundle(tampered_mm_ev_sha)

        # Unencoded raw_tsv_bytes on decode fails closed
        unencoded_mm_doc = copy.deepcopy(mm_pkg_doc)
        unencoded_mm_doc["invocations"][0].pop("raw_tsv_bytes_carrier")
        unencoded_mm_doc["invocations"][0]["raw_tsv_bytes"] = ""
        unencoded_mm_doc.pop("packaged_mmseqs2_evidence_bundle_sha256", None)
        unencoded_mm_doc["packaged_mmseqs2_evidence_bundle_sha256"] = (
            canonical_json_sha256(unencoded_mm_doc)
        )
        with self.assertRaisesRegex(
            ValueError,
            r"must use 'raw_tsv_bytes_carrier', not unencoded 'raw_tsv_bytes'",
        ):
            decode_packaged_mmseqs2_evidence_bundle(unencoded_mm_doc)

        # 2. US-align round-trip and negative guards
        us_evidences = self._make_sample_usalign_evidences()
        us_evidences_snapshot = copy.deepcopy(us_evidences)
        us_pkg_doc = encode_packaged_usalign_comparison_evidences(us_evidences)
        self.assertTrue(
            _strict_value_and_type_equal(us_evidences, us_evidences_snapshot)
        )
        us_pkg_doc_snapshot = copy.deepcopy(us_pkg_doc)
        us_pkg_bytes = canonical_json_bytes(us_pkg_doc)
        decoded_us_from_bytes = decode_packaged_usalign_comparison_evidences(
            us_pkg_bytes
        )
        decoded_us_from_map = decode_packaged_usalign_comparison_evidences(
            us_pkg_doc
        )
        self.assertTrue(
            _strict_value_and_type_equal(us_pkg_doc, us_pkg_doc_snapshot)
        )
        self.assertTrue(
            _strict_value_and_type_equal(decoded_us_from_bytes, us_evidences)
        )
        self.assertTrue(
            _strict_value_and_type_equal(decoded_us_from_map, us_evidences)
        )

        # Empty b"" raw_output_bytes in US-align fails closed on both encode and decode
        empty_sha = sha256_bytes(b"", allow_empty=True)
        bad_us_empty = copy.deepcopy(us_evidences)
        bad_us_empty[0]["raw_output_bytes"] = b""
        bad_us_empty[0]["raw_output_sha256"] = empty_sha
        bad_us_empty[0]["command_provenance"]["completion_receipt"][
            "raw_output_sha256"
        ] = empty_sha
        with self.assertRaisesRegex(
            ValueError, r"byte_length \(0\) must be >= 1"
        ):
            encode_packaged_usalign_comparison_evidences(bad_us_empty)

        bad_us_empty_dec = copy.deepcopy(us_pkg_doc)
        ev0_dec = bad_us_empty_dec["usalign_comparison_evidences"][0]
        ev0_dec["raw_output_sha256"] = empty_sha
        ev0_dec["command_provenance"]["completion_receipt"][
            "raw_output_sha256"
        ] = empty_sha
        ev0_dec["raw_output_bytes_carrier"] = {
            "schema": PACKAGED_RAW_BYTES_CARRIER_SCHEMA,
            "field_name": "raw_output_bytes",
            "encoding": "base64_ascii",
            "byte_length": 0,
            "raw_sha256": empty_sha,
            "base64_ascii": "",
        }
        ev0_dec["comparison_evidence_sha256"] = canonical_json_sha256(
            {
                k: v
                for k, v in ev0_dec.items()
                if k
                not in {
                    "raw_output_bytes_carrier",
                    "comparison_evidence_sha256",
                }
            }
        )
        bad_us_empty_dec.pop(
            "packaged_bounded_usalign_evidences_sha256", None
        )
        bad_us_empty_dec["packaged_bounded_usalign_evidences_sha256"] = (
            canonical_json_sha256(bad_us_empty_dec)
        )
        with self.assertRaisesRegex(
            ValueError, r"byte_length must be >= 1"
        ):
            decode_packaged_usalign_comparison_evidences(bad_us_empty_dec)

        # Unexpected bytes in a non-carrier field fails closed on encode
        bad_us_unexpected_bytes = copy.deepcopy(us_evidences)
        bad_us_unexpected_bytes[0]["query_subject"]["chain_id"] = b"A"
        with self.assertRaisesRegex(
            ValueError, r"must not contain raw bytes-like object"
        ):
            encode_packaged_usalign_comparison_evidences(
                bad_us_unexpected_bytes
            )

        # Mismatched dedup_pair_plan_receipt_sha256 across US-align evidences fails closed
        bad_us_plan_mismatch = copy.deepcopy(us_evidences)
        bad_us_plan_mismatch[1]["dedup_pair_plan_receipt_sha256"] = "1" * 64
        with self.assertRaisesRegex(
            ValueError,
            r"dedup_pair_plan_receipt_sha256 .* disagrees with earlier item",
        ):
            encode_packaged_usalign_comparison_evidences(bad_us_plan_mismatch)

        # Tampered comparison_evidence_sha256 with coherently refreshed outer self-hash fails closed on decode
        tampered_us_ev_sha = copy.deepcopy(us_pkg_doc)
        tampered_us_ev_sha["usalign_comparison_evidences"][0][
            "comparison_evidence_sha256"
        ] = ("e" * 64)
        tampered_us_ev_sha.pop(
            "packaged_bounded_usalign_evidences_sha256", None
        )
        tampered_us_ev_sha["packaged_bounded_usalign_evidences_sha256"] = (
            canonical_json_sha256(tampered_us_ev_sha)
        )
        with self.assertRaisesRegex(
            ValueError, r"comparison_evidence_sha256 mismatch"
        ):
            decode_packaged_usalign_comparison_evidences(tampered_us_ev_sha)

    def test_tuple_metadata_rejected_on_encode_and_mapping_decode(self) -> None:
        """Verify tuple metadata is rejected before canonicalization/stamping on both encode and mapping decode (#1651)."""
        mm_bundle = self._make_sample_mmseqs2_bundle()
        mm_pkg_doc = encode_packaged_mmseqs2_evidence_bundle(mm_bundle)
        us_evidences = self._make_sample_usalign_evidences()
        us_pkg_doc = encode_packaged_usalign_comparison_evidences(us_evidences)

        # 1. Encode rejects tuple metadata without mutating caller inputs
        mm_tuple_subj = copy.deepcopy(mm_bundle)
        mm_tuple_subj["invocations"][0]["query_subject_inventory"] = tuple(
            mm_tuple_subj["invocations"][0]["query_subject_inventory"]
        )
        mm_tuple_subj_snap = copy.deepcopy(mm_tuple_subj)
        with self.assertRaisesRegex(
            ValueError,
            r"mmseqs2_evidence_bundle\.invocations\[0\]\.query_subject_inventory must be a list, not tuple",
        ):
            encode_packaged_mmseqs2_evidence_bundle(mm_tuple_subj)
        self.assertIsInstance(
            mm_tuple_subj["invocations"][0]["query_subject_inventory"], tuple
        )
        self.assertTrue(
            _strict_value_and_type_equal(mm_tuple_subj, mm_tuple_subj_snap)
        )

        mm_tuple_argv = copy.deepcopy(mm_bundle)
        mm_tuple_argv["invocations"][0]["search_command_provenance"]["argv"] = (
            tuple(
                mm_tuple_argv["invocations"][0]["search_command_provenance"][
                    "argv"
                ]
            )
        )
        with self.assertRaisesRegex(
            ValueError,
            r"mmseqs2_evidence_bundle\.invocations\[0\]\.search_command_provenance\.argv must be a list, not tuple",
        ):
            encode_packaged_mmseqs2_evidence_bundle(mm_tuple_argv)

        mm_tuple_invs = copy.deepcopy(mm_bundle)
        mm_tuple_invs["invocations"] = tuple(mm_tuple_invs["invocations"])
        with self.assertRaisesRegex(
            ValueError,
            r"mmseqs2_evidence_bundle\.invocations must be a list, not tuple",
        ):
            encode_packaged_mmseqs2_evidence_bundle(mm_tuple_invs)

        us_tuple_argv = copy.deepcopy(us_evidences)
        us_tuple_argv[0]["command_provenance"]["argv"] = tuple(
            us_tuple_argv[0]["command_provenance"]["argv"]
        )
        us_tuple_argv_snap = copy.deepcopy(us_tuple_argv)
        with self.assertRaisesRegex(
            ValueError,
            r"usalign_comparison_evidences\[0\]\.command_provenance\.argv must be a list, not tuple",
        ):
            encode_packaged_usalign_comparison_evidences(us_tuple_argv)
        self.assertIsInstance(
            us_tuple_argv[0]["command_provenance"]["argv"], tuple
        )
        self.assertTrue(
            _strict_value_and_type_equal(us_tuple_argv, us_tuple_argv_snap)
        )

        us_tuple_key = copy.deepcopy(us_evidences)
        us_tuple_key[0]["comparison_key"] = tuple(
            us_tuple_key[0]["comparison_key"]
        )
        with self.assertRaisesRegex(
            ValueError,
            r"usalign_comparison_evidences\[0\]\.comparison_key must be a list, not tuple",
        ):
            encode_packaged_usalign_comparison_evidences(us_tuple_key)

        with self.assertRaisesRegex(
            ValueError,
            r"usalign_comparison_evidences must be a list, not tuple",
        ):
            encode_packaged_usalign_comparison_evidences(tuple(us_evidences))

        # 2. Mapping decode rejects tuple metadata before canonical_json_bytes can coerce it to list
        mm_pkg_tuple_subj = copy.deepcopy(mm_pkg_doc)
        mm_pkg_tuple_subj["invocations"][0]["query_subject_inventory"] = tuple(
            mm_pkg_tuple_subj["invocations"][0]["query_subject_inventory"]
        )
        mm_pkg_tuple_subj.pop(
            "packaged_mmseqs2_evidence_bundle_sha256", None
        )
        mm_pkg_tuple_subj["packaged_mmseqs2_evidence_bundle_sha256"] = (
            canonical_json_sha256(mm_pkg_tuple_subj)
        )
        mm_pkg_tuple_subj_snap = copy.deepcopy(mm_pkg_tuple_subj)
        with self.assertRaisesRegex(
            ValueError,
            r"packaged_mmseqs2_evidence_bundle\.invocations\[0\]\.query_subject_inventory must be a list, not tuple",
        ):
            decode_packaged_mmseqs2_evidence_bundle(mm_pkg_tuple_subj)
        self.assertIsInstance(
            mm_pkg_tuple_subj["invocations"][0]["query_subject_inventory"],
            tuple,
        )
        self.assertTrue(
            _strict_value_and_type_equal(
                mm_pkg_tuple_subj, mm_pkg_tuple_subj_snap
            )
        )

        mm_pkg_tuple_argv = copy.deepcopy(mm_pkg_doc)
        mm_pkg_tuple_argv["invocations"][0]["search_command_provenance"][
            "argv"
        ] = tuple(
            mm_pkg_tuple_argv["invocations"][0]["search_command_provenance"][
                "argv"
            ]
        )
        mm_pkg_tuple_argv.pop(
            "packaged_mmseqs2_evidence_bundle_sha256", None
        )
        mm_pkg_tuple_argv["packaged_mmseqs2_evidence_bundle_sha256"] = (
            canonical_json_sha256(mm_pkg_tuple_argv)
        )
        with self.assertRaisesRegex(
            ValueError,
            r"packaged_mmseqs2_evidence_bundle\.invocations\[0\]\.search_command_provenance\.argv must be a list, not tuple",
        ):
            decode_packaged_mmseqs2_evidence_bundle(mm_pkg_tuple_argv)

        us_pkg_tuple_argv = copy.deepcopy(us_pkg_doc)
        us_pkg_tuple_argv["usalign_comparison_evidences"][0][
            "command_provenance"
        ]["argv"] = tuple(
            us_pkg_tuple_argv["usalign_comparison_evidences"][0][
                "command_provenance"
            ]["argv"]
        )
        us_pkg_tuple_argv.pop(
            "packaged_bounded_usalign_evidences_sha256", None
        )
        us_pkg_tuple_argv["packaged_bounded_usalign_evidences_sha256"] = (
            canonical_json_sha256(us_pkg_tuple_argv)
        )
        us_pkg_tuple_argv_snap = copy.deepcopy(us_pkg_tuple_argv)
        with self.assertRaisesRegex(
            ValueError,
            r"packaged_bounded_usalign_evidences\.usalign_comparison_evidences\[0\]\.command_provenance\.argv must be a list, not tuple",
        ):
            decode_packaged_usalign_comparison_evidences(us_pkg_tuple_argv)
        self.assertIsInstance(
            us_pkg_tuple_argv["usalign_comparison_evidences"][0][
                "command_provenance"
            ]["argv"],
            tuple,
        )
        self.assertTrue(
            _strict_value_and_type_equal(
                us_pkg_tuple_argv, us_pkg_tuple_argv_snap
            )
        )

        us_pkg_tuple_key = copy.deepcopy(us_pkg_doc)
        us_pkg_tuple_key["usalign_comparison_evidences"][0][
            "comparison_key"
        ] = tuple(
            us_pkg_tuple_key["usalign_comparison_evidences"][0][
                "comparison_key"
            ]
        )
        us_pkg_tuple_key.pop(
            "packaged_bounded_usalign_evidences_sha256", None
        )
        us_pkg_tuple_key["packaged_bounded_usalign_evidences_sha256"] = (
            canonical_json_sha256(us_pkg_tuple_key)
        )
        with self.assertRaisesRegex(
            ValueError,
            r"packaged_bounded_usalign_evidences\.usalign_comparison_evidences\[0\]\.comparison_key must be a list, not tuple",
        ):
            decode_packaged_usalign_comparison_evidences(us_pkg_tuple_key)

    def test_actual_component_evidence_round_trip_and_replay(self) -> None:
        """Verify actual component evidence (3 empty MMseqs2 TSVs, non-empty TSV, and US-align evidences) round-trips and replays cleanly (#1651)."""
        tup_t003 = _cached_synthetic_target_source_tuple(3)
        mini_pool = {
            "targets": [tup_t003],
            "targets_by_id": {"T003": tup_t003},
        }
        dev_excl = load_development_exclusions(
            (REPO_ROOT / COMMITTED_DEV_EXCLUSIONS_RELPATH).read_bytes()
        )
        inv_dict = build_dedup_inventory_source_dict(
            mini_pool,
            dev_excl,
            candidate_target_ids=["T003"],
            explicit_synthetic_domains=True,
        )
        inv_bytes = canonical_json_bytes(inv_dict)
        inv_sha = sha256_bytes(inv_bytes)
        bound_inv = bind_dedup_inventory(
            inv_bytes,
            expected_inventory_sha256=inv_sha,
            dev_exclusions=dev_excl,
        )
        plan_rec = plan_dedup_comparisons(
            inv_bytes,
            expected_inventory_sha256=inv_sha,
            dev_exclusions=dev_excl,
        )
        subjects, subjects_sha = _build_mmseqs2_subject_inventory(inv_dict)

        # 1. Three genuine empty MMseqs2 TSVs round-trip with exact empty-byte SHA
        empty_sha = sha256_bytes(b"", allow_empty=True)
        mm_empty_bundle: dict[str, Any] = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": plan_rec[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": True,
            "invocations": [
                build_synthetic_mmseqs2_invocation(
                    invocation_id="inv_primary_bi",
                    screen_mode="primary_bidirectional",
                    direction="bidirectional",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=b"",
                ),
                build_synthetic_mmseqs2_invocation(
                    invocation_id="inv_guard_ltr",
                    screen_mode="domain_coverage_guard",
                    direction="left_to_right",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=b"",
                ),
                build_synthetic_mmseqs2_invocation(
                    invocation_id="inv_guard_rtl",
                    screen_mode="domain_coverage_guard",
                    direction="right_to_left",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=b"",
                    conversion_mode="integrated_easy_search",
                ),
            ],
        }
        mm_empty_snapshot = copy.deepcopy(mm_empty_bundle)
        expected_mm_empty_rec = evaluate_mmseqs2_sequence_screen(
            mm_empty_bundle,
            plan_receipt=plan_rec,
            inventory_source=inv_bytes,
            expected_inventory_sha256=inv_sha,
            dev_exclusions=dev_excl,
        )
        pkg_mm_empty = encode_packaged_mmseqs2_evidence_bundle(mm_empty_bundle)
        self.assertTrue(
            _strict_value_and_type_equal(mm_empty_bundle, mm_empty_snapshot)
        )
        for pkg_inv in pkg_mm_empty["invocations"]:
            self.assertEqual(pkg_inv["raw_tsv_sha256"], empty_sha)
            self.assertEqual(
                pkg_inv["raw_tsv_bytes_carrier"]["raw_sha256"], empty_sha
            )
            self.assertEqual(
                pkg_inv["raw_tsv_bytes_carrier"]["byte_length"], 0
            )
            self.assertEqual(
                pkg_inv["raw_tsv_bytes_carrier"]["base64_ascii"], ""
            )
        dec_mm_empty_bytes = decode_packaged_mmseqs2_evidence_bundle(
            canonical_json_bytes(pkg_mm_empty)
        )
        dec_mm_empty_map = decode_packaged_mmseqs2_evidence_bundle(pkg_mm_empty)
        self.assertTrue(
            _strict_value_and_type_equal(dec_mm_empty_bytes, mm_empty_bundle)
        )
        self.assertTrue(
            _strict_value_and_type_equal(dec_mm_empty_map, mm_empty_bundle)
        )
        self.assertEqual(
            evaluate_mmseqs2_sequence_screen(
                dec_mm_empty_bytes,
                plan_receipt=plan_rec,
                inventory_source=inv_bytes,
                expected_inventory_sha256=inv_sha,
                dev_exclusions=dev_excl,
            ),
            expected_mm_empty_rec,
        )

        # 2. Non-empty TSV row variant derived from admitted subject inventories also round-trips and replays cleanly
        planned_primary_comp = next(
            comp
            for comp in plan_rec["mmseqs2_sequence_comparisons"]
            if comp["screen_mode"] == "primary_bidirectional"
            and comp["direction"] == "bidirectional"
        )
        q_subject_id = str(planned_primary_comp["query_structural_chain_id"])
        t_subject_id = str(planned_primary_comp["target_structural_chain_id"])
        inv0_query_ids = {
            str(s["structural_chain_id"])
            for s in mm_empty_bundle["invocations"][0][
                "query_subject_inventory"
            ]
        }
        inv0_target_ids = {
            str(s["structural_chain_id"])
            for s in mm_empty_bundle["invocations"][0][
                "target_subject_inventory"
            ]
        }
        self.assertIn(q_subject_id, inv0_query_ids)
        self.assertIn(t_subject_id, inv0_target_ids)
        self.assertNotIn("1SAR:A", inv0_target_ids)
        self.assertGreaterEqual(
            int(planned_primary_comp["query_sequence_length"]), 25
        )
        self.assertGreaterEqual(
            int(planned_primary_comp["target_sequence_length"]), 25
        )
        planned_primary_pairs = {
            (
                str(comp["query_structural_chain_id"]),
                str(comp["target_structural_chain_id"]),
            )
            for comp in plan_rec["mmseqs2_sequence_comparisons"]
            if comp["screen_mode"] == "primary_bidirectional"
            and comp["direction"] == "bidirectional"
        }
        self.assertIn((q_subject_id, t_subject_id), planned_primary_pairs)
        nonempty_tsv_bytes = (
            f"{q_subject_id}\t{t_subject_id}\t0.145\t0.810\t0.820\n".encode(
                "ascii"
            )
        )

        mm_nonempty_bundle = copy.deepcopy(mm_empty_bundle)
        mm_nonempty_bundle["invocations"][0] = (
            build_synthetic_mmseqs2_invocation(
                invocation_id="inv_primary_bi",
                screen_mode="primary_bidirectional",
                direction="bidirectional",
                subjects=subjects,
                subjects_sha=subjects_sha,
                raw_tsv_bytes=nonempty_tsv_bytes,
            )
        )
        mm_nonempty_snapshot = copy.deepcopy(mm_nonempty_bundle)
        expected_mm_nonempty_rec = evaluate_mmseqs2_sequence_screen(
            mm_nonempty_bundle,
            plan_receipt=plan_rec,
            inventory_source=inv_bytes,
            expected_inventory_sha256=inv_sha,
            dev_exclusions=dev_excl,
        )
        self.assertEqual(
            expected_mm_nonempty_rec["counts"]["reported_alignment_rows"], 1
        )
        self.assertEqual(
            expected_mm_nonempty_rec["counts"]["blocking_mmseqs2_comparisons"],
            0,
        )
        pkg_mm_nonempty = encode_packaged_mmseqs2_evidence_bundle(
            mm_nonempty_bundle
        )
        self.assertTrue(
            _strict_value_and_type_equal(
                mm_nonempty_bundle, mm_nonempty_snapshot
            )
        )
        dec_mm_nonempty = decode_packaged_mmseqs2_evidence_bundle(
            canonical_json_bytes(pkg_mm_nonempty)
        )
        dec_mm_nonempty_map = decode_packaged_mmseqs2_evidence_bundle(
            pkg_mm_nonempty
        )
        self.assertTrue(
            _strict_value_and_type_equal(dec_mm_nonempty, mm_nonempty_bundle)
        )
        self.assertTrue(
            _strict_value_and_type_equal(
                dec_mm_nonempty_map, mm_nonempty_bundle
            )
        )
        self.assertEqual(
            evaluate_mmseqs2_sequence_screen(
                dec_mm_nonempty,
                plan_receipt=plan_rec,
                inventory_source=inv_bytes,
                expected_inventory_sha256=inv_sha,
                dev_exclusions=dev_excl,
            ),
            expected_mm_nonempty_rec,
        )

        # 3. US-align comparison evidences round-trip and replay through evaluate_usalign_structural_comparison and verify_dedup_lineage_receipt
        us_evidences = [
            *(
                build_synthetic_usalign_chain_evidence(
                    plan=plan_rec, planned_comp=comp
                )
                for comp in plan_rec["usalign_chain_chain_comparisons"]
            ),
            *(
                build_synthetic_usalign_domain_evidence(
                    plan=plan_rec, planned_comp=comp
                )
                for comp in plan_rec["usalign_domain_domain_comparisons"]
            ),
        ]
        us_snapshot = copy.deepcopy(us_evidences)
        pkg_us = encode_packaged_usalign_comparison_evidences(us_evidences)
        self.assertTrue(_strict_value_and_type_equal(us_evidences, us_snapshot))
        dec_us_bytes = decode_packaged_usalign_comparison_evidences(
            canonical_json_bytes(pkg_us)
        )
        dec_us_map = decode_packaged_usalign_comparison_evidences(pkg_us)
        self.assertTrue(
            _strict_value_and_type_equal(dec_us_bytes, us_evidences)
        )
        self.assertTrue(_strict_value_and_type_equal(dec_us_map, us_evidences))

        us_recs = [
            evaluate_usalign_structural_comparison(
                ev,
                plan_receipt=plan_rec,
                inventory_source=inv_bytes,
                expected_inventory_sha256=inv_sha,
                dev_exclusions=dev_excl,
            )
            for ev in dec_us_bytes
        ]
        lineage_ev = {
            "schema": DEDUP_LINEAGE_EVIDENCE_SCHEMA,
            "synthetic_fixture": True,
            "raw_inventory_sha256": bound_inv["raw_inventory_sha256"],
            "canonical_inventory_sha256": bound_inv[
                "canonical_inventory_sha256"
            ],
            "dedup_inventory_receipt_sha256": bound_inv[
                "dedup_inventory_receipt_sha256"
            ],
            "dedup_pair_plan_receipt_sha256": plan_rec[
                "dedup_pair_plan_receipt_sha256"
            ],
            "inventory_source": inv_dict,
            "mmseqs2_evidence_bundle": dec_mm_empty_bytes,
            "usalign_comparison_evidences": dec_us_bytes,
            "plan_receipt": plan_rec,
            "mmseqs2_screen_receipt": expected_mm_empty_rec,
            "usalign_comparison_receipts": us_recs,
        }
        lineage_rec = evaluate_dedup_lineage(
            lineage_ev,
            expected_inventory_sha256=inv_sha,
            dev_exclusions=dev_excl,
        )
        self.assertEqual(
            verify_dedup_lineage_receipt(
                lineage_rec,
                lineage_ev,
                inventory_source=inv_bytes,
                mmseqs2_evidence_bundle=dec_mm_empty_bytes,
                usalign_comparison_evidences=dec_us_bytes,
                plan_receipt=plan_rec,
                mmseqs2_screen_receipt=expected_mm_empty_rec,
                usalign_comparison_receipts=us_recs,
                expected_inventory_sha256=inv_sha,
                dev_exclusions=dev_excl,
            ),
            lineage_rec,
        )


_ISOLATED_STAGE3_IMPORT_CLOSURE_MODULES: tuple[str, ...] = (
    "build_phenix_stage3_bundle",
    "phenix_stage3_contracts",
    "phenix_stage3_intake",
    "phenix_stage3_dedup",
    "phenix_stage3_rsleep",
    "phenix_stage3_active_site",
    "phenix_stage3_evaluators",
    "phenix_stage3_human_packets",
    "phenix_stage3_synthetic",
    "phenix_stage2_profiles",
    "audit_1sar_retained_evidence",
    "t13_data_quality",
    "checkmymetal_local",
    "t03_reflection_retention",
    "t16_interface_quality",
    "phenix_stage2_runtime",
    "phenix_stage2_selector",
    "phenix_stage2_flags",
    "gemmi_rfactor",
    "toolchain",
)

_ISOLATED_STAGE3_RETAINED_INPUT_RELPATHS: tuple[str, ...] = (
    APPROVED_NOTE_RELPATH,
    COMMITTED_DEV_EXCLUSIONS_RELPATH,
    *(relpath for _src_id, relpath, _sha, _role in DEV_EXCLUSION_SOURCE_SPECS),
)


def _populate_isolated_stage3_repo_copy(dst_repo_root: Path) -> None:
    resolved_dst = dst_repo_root.resolve()
    resolved_live = REPO_ROOT.resolve()
    if resolved_dst == resolved_live or resolved_dst.is_relative_to(
        resolved_live
    ):
        raise AssertionError(
            f"Refusing to populate isolated repo copy inside live worktree: {dst_repo_root}"
        )
    for mod_name in _ISOLATED_STAGE3_IMPORT_CLOSURE_MODULES:
        rel = f"scripts/{mod_name}.py"
        src = REPO_ROOT / rel
        dst = dst_repo_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())
    for rel in _ISOLATED_STAGE3_RETAINED_INPUT_RELPATHS:
        src = REPO_ROOT / rel
        dst = dst_repo_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())


@contextmanager
def _isolated_stage3_pycache_context(repo_copy_root: Path) -> Any:
    resolved_copy = repo_copy_root.resolve()
    resolved_live = REPO_ROOT.resolve()
    if resolved_copy == resolved_live or resolved_copy.is_relative_to(
        resolved_live
    ):
        raise AssertionError(
            f"Refusing to scope pycache_prefix inside live worktree: {repo_copy_root}"
        )
    owned_pycache_dir = (resolved_copy / "_owned_pycache").resolve()
    owned_pycache_dir.mkdir(parents=True, exist_ok=True)
    saved_pycache_prefix = sys.pycache_prefix
    saved_dont_write_bytecode = sys.dont_write_bytecode
    try:
        sys.pycache_prefix = str(owned_pycache_dir)
        yield owned_pycache_dir
    finally:
        sys.pycache_prefix = saved_pycache_prefix
        sys.dont_write_bytecode = saved_dont_write_bytecode


@contextmanager
def _isolated_stage3_import_context(
    repo_copy_root: Path, *, import_builder: bool = True
) -> Any:
    saved_sys_path = list(sys.path)
    saved_bare_modules = {
        name: sys.modules.get(name)
        for name in _ISOLATED_STAGE3_IMPORT_CLOSURE_MODULES
    }
    saved_pkg_modules = {
        f"scripts.{name}": sys.modules.get(f"scripts.{name}")
        for name in _ISOLATED_STAGE3_IMPORT_CLOSURE_MODULES
    }
    scripts_pkg = sys.modules.get("scripts")
    saved_scripts_pkg_attrs = (
        {
            name: (hasattr(scripts_pkg, name), getattr(scripts_pkg, name, None))
            for name in _ISOLATED_STAGE3_IMPORT_CLOSURE_MODULES
        }
        if scripts_pkg is not None
        else {}
    )
    live_scripts_resolved = (REPO_ROOT / "scripts").resolve()
    live_repo_resolved = REPO_ROOT.resolve()
    copy_scripts_str = str(repo_copy_root / "scripts")
    with _isolated_stage3_pycache_context(repo_copy_root):
        try:
            for name in _ISOLATED_STAGE3_IMPORT_CLOSURE_MODULES:
                sys.modules.pop(name, None)
                sys.modules.pop(f"scripts.{name}", None)
                if scripts_pkg is not None and hasattr(scripts_pkg, name):
                    delattr(scripts_pkg, name)
            sys.path = [
                copy_scripts_str,
                *[
                    p
                    for p in saved_sys_path
                    if Path(p).resolve()
                    not in {live_scripts_resolved, live_repo_resolved}
                ],
            ]
            importlib.invalidate_caches()
            if import_builder:
                iso_builder = importlib.import_module(
                    "build_phenix_stage3_bundle"
                )
                yield iso_builder
            else:
                yield None
        finally:
            sys.path[:] = saved_sys_path
            for name in _ISOLATED_STAGE3_IMPORT_CLOSURE_MODULES:
                sys.modules.pop(name, None)
                sys.modules.pop(f"scripts.{name}", None)
            for name, mod in saved_bare_modules.items():
                if mod is not None:
                    sys.modules[name] = mod
            for pkg_key, mod in saved_pkg_modules.items():
                if mod is not None:
                    sys.modules[pkg_key] = mod
            if scripts_pkg is not None:
                for name, (
                    had_attr,
                    orig_val,
                ) in saved_scripts_pkg_attrs.items():
                    if had_attr:
                        setattr(scripts_pkg, name, orig_val)
                    elif hasattr(scripts_pkg, name):
                        delattr(scripts_pkg, name)
            importlib.invalidate_caches()


@contextmanager
def _owned_copy_file_guard(repo_copy_root: Path, relpath: str) -> Any:
    resolved_copy_root = repo_copy_root.resolve()
    resolved_live_root = REPO_ROOT.resolve()
    target = repo_copy_root / relpath
    resolved_parent = target.parent.resolve()
    if not resolved_parent.is_relative_to(
        resolved_copy_root
    ) or resolved_parent.is_relative_to(resolved_live_root):
        raise AssertionError(
            f"Refusing to mutate path outside owned repo_copy_root: {target}"
        )
    orig_bytes = target.read_bytes()
    try:
        yield target, orig_bytes
    finally:
        if target.is_symlink() or target.exists():
            target.unlink()
        target.write_bytes(orig_bytes)


class TestStage3SourceCacheAndDependencyPins(unittest.TestCase):
    """Isolated copied-repository regression tests for warm-cache source drift, cold-import generation, and dependency pins (#1645, #1647)."""

    def _capture_live_closure_state(self) -> dict[str, Any]:
        scripts_pkg = sys.modules.get("scripts")
        return {
            "sys_path": list(sys.path),
            "pycache_prefix": sys.pycache_prefix,
            "dont_write_bytecode": sys.dont_write_bytecode,
            "bare_modules": {
                name: sys.modules.get(name)
                for name in _ISOLATED_STAGE3_IMPORT_CLOSURE_MODULES
            },
            "pkg_modules": {
                f"scripts.{name}": sys.modules.get(f"scripts.{name}")
                for name in _ISOLATED_STAGE3_IMPORT_CLOSURE_MODULES
            },
            "scripts_pkg": scripts_pkg,
            "scripts_pkg_attrs": (
                {
                    name: (
                        hasattr(scripts_pkg, name),
                        getattr(scripts_pkg, name, None),
                    )
                    for name in _ISOLATED_STAGE3_IMPORT_CLOSURE_MODULES
                }
                if scripts_pkg is not None
                else {}
            ),
        }

    def _assert_live_closure_state_restored(
        self, expected_state: dict[str, Any]
    ) -> None:
        self.assertEqual(list(sys.path), expected_state["sys_path"])
        self.assertEqual(sys.pycache_prefix, expected_state["pycache_prefix"])
        self.assertIs(
            sys.dont_write_bytecode, expected_state["dont_write_bytecode"]
        )
        for name, expected_mod in expected_state["bare_modules"].items():
            actual_mod = sys.modules.get(name)
            self.assertIs(actual_mod, expected_mod, msg=f"bare module {name}")
            if actual_mod is not None:
                self.assertEqual(
                    Path(actual_mod.__file__).resolve(),
                    (REPO_ROOT / "scripts" / f"{name}.py").resolve(),
                )
        for pkg_key, expected_mod in expected_state["pkg_modules"].items():
            self.assertIs(
                sys.modules.get(pkg_key),
                expected_mod,
                msg=f"package module {pkg_key}",
            )
        scripts_pkg = sys.modules.get("scripts")
        self.assertIs(scripts_pkg, expected_state["scripts_pkg"])
        if scripts_pkg is not None:
            for name, (had_attr, expected_val) in expected_state[
                "scripts_pkg_attrs"
            ].items():
                self.assertEqual(
                    hasattr(scripts_pkg, name),
                    had_attr,
                    msg=f"scripts.{name} hasattr",
                )
                if had_attr:
                    self.assertIs(
                        getattr(scripts_pkg, name),
                        expected_val,
                        msg=f"scripts.{name} attr identity",
                    )

    def _assert_all_closure_origins_in_owned_copy(
        self, repo_copy_root: Path
    ) -> None:
        resolved_copy = repo_copy_root.resolve()
        resolved_live = REPO_ROOT.resolve()
        for mod_name in _ISOLATED_STAGE3_IMPORT_CLOSURE_MODULES:
            self.assertIn(
                mod_name,
                sys.modules,
                msg=f"Expected closure module {mod_name!r} to be loaded in sys.modules.",
            )
            mod_obj = sys.modules[mod_name]
            expected_path = (
                resolved_copy / "scripts" / f"{mod_name}.py"
            ).resolve()
            actual_file = Path(mod_obj.__file__).resolve()
            self.assertEqual(
                actual_file,
                expected_path,
                msg=f"Closure module {mod_name!r} __file__ did not resolve to owned copy.",
            )
            self.assertFalse(
                actual_file.is_relative_to(resolved_live),
                msg=f"Closure module {mod_name!r} resolved inside live worktree.",
            )
            mod_spec = getattr(mod_obj, "__spec__", None)
            self.assertIsNotNone(mod_spec, msg=f"{mod_name!r} missing __spec__")
            self.assertEqual(
                Path(mod_spec.origin).resolve(),
                expected_path,
                msg=f"Closure module {mod_name!r} __spec__.origin did not resolve to owned copy.",
            )

    def test_warm_cache_source_mutations_sequential_drift_and_dependency_guards(
        self,
    ) -> None:
        live_closure_baseline = self._capture_live_closure_state()
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            repo_copy = tmp_root / "repo_copy"
            repo_copy.mkdir(parents=True, exist_ok=True)
            _populate_isolated_stage3_repo_copy(repo_copy)
            outside_mirror = tmp_root / "outside_mirror_file.dat"

            with _isolated_stage3_pycache_context(
                repo_copy
            ) as owned_pycache_dir:
                scoped_closure_baseline = self._capture_live_closure_state()
                self.assertEqual(
                    Path(sys.pycache_prefix).resolve(),
                    owned_pycache_dir.resolve(),
                )
                self.assertTrue(
                    owned_pycache_dir.resolve().is_relative_to(
                        repo_copy.resolve()
                    )
                )

                with _isolated_stage3_import_context(repo_copy) as iso_builder:
                    self.assertEqual(
                        iso_builder.REPO_ROOT.resolve(), repo_copy.resolve()
                    )
                    self.assertEqual(
                        iso_builder.EXECUTING_BUILDER_PATH.resolve(),
                        (repo_copy / BUILDER_RELPATH).resolve(),
                    )
                    self._assert_all_closure_origins_in_owned_copy(repo_copy)
                    for (
                        mod_id,
                        relpath,
                        _role,
                    ) in iso_builder.STAGE3_MODULE_SPECS:
                        self.assertIn(mod_id, sys.modules)
                        self.assertEqual(
                            Path(sys.modules[mod_id].__file__).resolve(),
                            (repo_copy / relpath).resolve(),
                        )

                    self.assertEqual(
                        iso_builder._cached_default_stage3_bundle_payloads.cache_info().currsize,
                        0,
                    )
                    self.assertEqual(
                        iso_builder._cached_stage3_source_contract_assemblies.cache_info().currsize,
                        0,
                    )
                    self.assertEqual(
                        iso_builder._cached_target_rsleep_bundle.cache_info().currsize,
                        0,
                    )

                    # 1. Actual warm construction of payloads, assemblies, per-target R_sleep wrapper, and on-disk bundle in isolated repo
                    warm_payloads = iso_builder.build_stage3_bundle_payloads()
                    warm_assemblies = (
                        iso_builder.assemble_all_stage3_source_contracts()
                    )
                    self.assertEqual(
                        warm_assemblies["summary_receipt"][
                            "source_contract_assemblies_sha256"
                        ],
                        json.loads(
                            warm_payloads[BUNDLE_MANIFEST_FILENAME].decode(
                                "utf-8"
                            )
                        )["component_summary_digests"][
                            "source_contract_assemblies_sha256"
                        ],
                    )
                    out_dir = tmp_root / "warm_bundle"
                    written_manifest = iso_builder.write_stage3_bundle(out_dir)
                    self.assertEqual(
                        iso_builder.verify_stage3_bundle(out_dir),
                        written_manifest,
                    )
                    self.assertEqual(
                        iso_builder._cached_default_stage3_bundle_payloads.cache_info().currsize,
                        1,
                    )
                    self.assertEqual(
                        iso_builder._cached_stage3_source_contract_assemblies.cache_info().currsize,
                        1,
                    )

                    # Explicitly warm _cached_target_rsleep_bundle(1), assert nonzero entries and an incremented hit on repeat
                    self.assertEqual(
                        iso_builder._cached_target_rsleep_bundle.cache_info().currsize,
                        0,
                    )
                    warm_rsleep_t1 = iso_builder._cached_target_rsleep_bundle(1)
                    rs_info_after_first = (
                        iso_builder._cached_target_rsleep_bundle.cache_info()
                    )
                    self.assertEqual(rs_info_after_first.currsize, 1)
                    self.assertEqual(rs_info_after_first.hits, 0)
                    self.assertEqual(rs_info_after_first.misses, 1)
                    warm_rsleep_t1_repeat = (
                        iso_builder._cached_target_rsleep_bundle(1)
                    )
                    self.assertEqual(warm_rsleep_t1_repeat, warm_rsleep_t1)
                    rs_info_after_second = (
                        iso_builder._cached_target_rsleep_bundle.cache_info()
                    )
                    self.assertEqual(rs_info_after_second.currsize, 1)
                    self.assertEqual(rs_info_after_second.hits, 1)
                    self.assertEqual(rs_info_after_second.misses, 1)

                    # 2. Sequential source mutations (B1 -> B2 -> restore A) on builder, Stage 3 module,
                    # and all 3 local dependencies (checkmymetal_local, t03_reflection_retention, t16_interface_quality)
                    for code_relpath in (
                        BUILDER_RELPATH,
                        "scripts/phenix_stage3_dedup.py",
                        "scripts/checkmymetal_local.py",
                        "scripts/t03_reflection_retention.py",
                        "scripts/t16_interface_quality.py",
                    ):
                        with _owned_copy_file_guard(repo_copy, code_relpath) as (
                            owned_file,
                            orig_bytes,
                        ):
                            # State B1
                            owned_file.write_bytes(
                                orig_bytes + b"\n# warm cache mutation B1\n"
                            )
                            for fn in (
                                iso_builder.build_stage3_bundle_payloads,
                                iso_builder.assemble_all_stage3_source_contracts,
                                lambda: iso_builder._cached_target_rsleep_bundle(
                                    1
                                ),
                                lambda: iso_builder.write_stage3_bundle(out_dir),
                                lambda: iso_builder.verify_stage3_bundle(
                                    out_dir
                                ),
                            ):
                                with self.assertRaisesRegex(
                                    ValueError,
                                    r"differ from actual (executing builder|imported module)|restart/reimport is required",
                                ):
                                    fn()

                            # Sequential state B2 without intermediate restore
                            owned_file.write_bytes(
                                orig_bytes + b"\n# warm cache mutation B2\n"
                            )
                            for fn in (
                                iso_builder.build_stage3_bundle_payloads,
                                iso_builder.assemble_all_stage3_source_contracts,
                                lambda: iso_builder._cached_target_rsleep_bundle(
                                    1
                                ),
                                lambda: iso_builder.verify_stage3_bundle(
                                    out_dir
                                ),
                            ):
                                with self.assertRaisesRegex(
                                    ValueError,
                                    r"differ from actual (executing builder|imported module)|restart/reimport is required",
                                ):
                                    fn()

                            # Clearing construction caches while source is mutated must NOT reset generation baseline
                            if code_relpath == "scripts/checkmymetal_local.py":
                                loaded_sha_before_clear = (
                                    iso_builder._LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256
                                )
                                iso_builder.clear_stage3_bundle_caches(
                                    include_synthetic_pool=False
                                )
                                self.assertEqual(
                                    iso_builder._LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256,
                                    loaded_sha_before_clear,
                                )
                                for fn in (
                                    iso_builder.build_stage3_bundle_payloads,
                                    iso_builder.assemble_all_stage3_source_contracts,
                                    lambda: iso_builder._cached_target_rsleep_bundle(
                                        1
                                    ),
                                ):
                                    with self.assertRaisesRegex(
                                        ValueError,
                                        r"differ from actual (executing builder|imported module)|restart/reimport is required",
                                    ):
                                        fn()

                        # Restored to state A in finally: warm cache (or re-warmed cache after clear) recovers cleanly
                        self.assertEqual(
                            iso_builder.build_stage3_bundle_payloads(),
                            warm_payloads,
                        )
                        self.assertEqual(
                            iso_builder.assemble_all_stage3_source_contracts()[
                                "summary_receipt"
                            ],
                            warm_assemblies["summary_receipt"],
                        )
                        hits_before_t1 = (
                            iso_builder._cached_target_rsleep_bundle.cache_info().hits
                        )
                        self.assertEqual(
                            iso_builder._cached_target_rsleep_bundle(1),
                            warm_rsleep_t1,
                        )
                        if (
                            iso_builder._cached_target_rsleep_bundle.cache_info().hits
                            == hits_before_t1
                        ):
                            # First call after cache clear populated the entry; verify repeat call increments hits
                            self.assertEqual(
                                iso_builder._cached_target_rsleep_bundle(1),
                                warm_rsleep_t1,
                            )
                            self.assertEqual(
                                iso_builder._cached_target_rsleep_bundle.cache_info().hits,
                                hits_before_t1 + 1,
                            )
                        self.assertEqual(
                            iso_builder.verify_stage3_bundle(out_dir),
                            written_manifest,
                        )

                    # 3. Missing/deleted and symlinked local dependency files and builder script fail closed (#1647)
                    for dep_relpath in (
                        BUILDER_RELPATH,
                        "scripts/checkmymetal_local.py",
                        "scripts/t03_reflection_retention.py",
                        "scripts/t16_interface_quality.py",
                    ):
                        with _owned_copy_file_guard(repo_copy, dep_relpath) as (
                            owned_file,
                            orig_bytes,
                        ):
                            owned_file.unlink()
                            for fn in (
                                iso_builder.build_stage3_bundle_payloads,
                                iso_builder.assemble_all_stage3_source_contracts,
                                lambda: iso_builder._cached_target_rsleep_bundle(
                                    1
                                ),
                                lambda: iso_builder.verify_stage3_bundle(
                                    out_dir
                                ),
                            ):
                                with self.assertRaisesRegex(
                                    ValueError, r"Missing required"
                                ):
                                    fn()

                            outside_mirror.write_bytes(orig_bytes)
                            owned_file.symlink_to(outside_mirror)
                            for fn in (
                                iso_builder.build_stage3_bundle_payloads,
                                iso_builder.assemble_all_stage3_source_contracts,
                                lambda: iso_builder._cached_target_rsleep_bundle(
                                    1
                                ),
                                lambda: iso_builder.verify_stage3_bundle(
                                    out_dir
                                ),
                            ):
                                with self.assertRaisesRegex(
                                    ValueError, r"regular non-symlink file"
                                ):
                                    fn()

                        self.assertEqual(
                            iso_builder.build_stage3_bundle_payloads(),
                            warm_payloads,
                        )
                        self.assertEqual(
                            iso_builder._cached_target_rsleep_bundle(1),
                            warm_rsleep_t1,
                        )

                    # 4. Sequential whitespace-only drift on dev_exclusions.json (preserving manifest_sha256)
                    # plus content, missing, and symlink checks across all 4 retained input files (#1645, #1647)
                    with _owned_copy_file_guard(
                        repo_copy, COMMITTED_DEV_EXCLUSIONS_RELPATH
                    ) as (excl_file, excl_orig_bytes):
                        excl_file.write_bytes(excl_orig_bytes + b"\n")
                        for fn in (
                            iso_builder.build_stage3_bundle_payloads,
                            iso_builder.assemble_all_stage3_source_contracts,
                            lambda: iso_builder._cached_target_rsleep_bundle(1),
                            lambda: iso_builder.verify_stage3_bundle(out_dir),
                        ):
                            with self.assertRaisesRegex(
                                ValueError,
                                r"drifted from the loaded in-process implementation.*restart/reimport is required to accept a changed implementation",
                            ):
                                fn()

                        excl_file.write_bytes(excl_orig_bytes + b"\n\n")
                        with self.assertRaisesRegex(
                            ValueError,
                            r"drifted from the loaded in-process implementation.*restart/reimport is required to accept a changed implementation",
                        ):
                            iso_builder.build_stage3_bundle_payloads()

                    for retained_relpath in (
                        _ISOLATED_STAGE3_RETAINED_INPUT_RELPATHS
                    ):
                        with _owned_copy_file_guard(
                            repo_copy, retained_relpath
                        ) as (ret_file, ret_orig_bytes):
                            if retained_relpath.endswith(".md"):
                                ret_file.write_bytes(
                                    ret_orig_bytes + b"\n<!-- mutated note -->\n"
                                )
                            else:
                                ret_file.write_bytes(ret_orig_bytes + b"\n")
                            for fn in (
                                iso_builder.build_stage3_bundle_payloads,
                                iso_builder.assemble_all_stage3_source_contracts,
                                lambda: iso_builder._cached_target_rsleep_bundle(
                                    1
                                ),
                                lambda: iso_builder.verify_stage3_bundle(
                                    out_dir
                                ),
                            ):
                                with self.assertRaises(ValueError):
                                    fn()

                            ret_file.unlink()
                            for fn in (
                                iso_builder.build_stage3_bundle_payloads,
                                iso_builder.assemble_all_stage3_source_contracts,
                                lambda: iso_builder._cached_target_rsleep_bundle(
                                    1
                                ),
                                lambda: iso_builder.verify_stage3_bundle(
                                    out_dir
                                ),
                            ):
                                with self.assertRaisesRegex(
                                    ValueError, r"Missing required"
                                ):
                                    fn()

                            outside_mirror.write_bytes(ret_orig_bytes)
                            ret_file.symlink_to(outside_mirror)
                            for fn in (
                                iso_builder.build_stage3_bundle_payloads,
                                iso_builder.assemble_all_stage3_source_contracts,
                                lambda: iso_builder._cached_target_rsleep_bundle(
                                    1
                                ),
                                lambda: iso_builder.verify_stage3_bundle(
                                    out_dir
                                ),
                            ):
                                with self.assertRaisesRegex(
                                    ValueError, r"regular non-symlink file"
                                ):
                                    fn()

                        self.assertEqual(
                            iso_builder.build_stage3_bundle_payloads(),
                            warm_payloads,
                        )
                        self.assertEqual(
                            iso_builder._cached_target_rsleep_bundle(1),
                            warm_rsleep_t1,
                        )

                    # 5. Unloaded Stage 3 module in sys.modules, post-import module-object replacement,
                    # and mismatched __file__ path fail closed (#1645, #1647, source4208)
                    saved_cmm_mod = sys.modules.pop("checkmymetal_local")
                    try:
                        with self.assertRaisesRegex(
                            ValueError,
                            r"Required Stage 3 module 'checkmymetal_local' \(scripts/checkmymetal_local\.py\) is not loaded in sys\.modules",
                        ):
                            iso_builder.build_stage3_bundle_payloads()

                        replacement_cmm = types.ModuleType("checkmymetal_local")
                        replacement_cmm.__file__ = saved_cmm_mod.__file__
                        sys.modules["checkmymetal_local"] = replacement_cmm
                        for fn in (
                            iso_builder.build_stage3_bundle_payloads,
                            iso_builder.assemble_all_stage3_source_contracts,
                            lambda: iso_builder._cached_target_rsleep_bundle(1),
                        ):
                            with self.assertRaisesRegex(
                                ValueError,
                                r"Loaded Stage 3 module 'checkmymetal_local' \(scripts/checkmymetal_local\.py\) object in sys\.modules was replaced after cold import",
                            ):
                                fn()
                    finally:
                        sys.modules["checkmymetal_local"] = saved_cmm_mod

                    t16_mod = sys.modules["t16_interface_quality"]
                    saved_t16_file = t16_mod.__file__
                    outside_mirror.write_bytes(
                        (
                            repo_copy / "scripts/t16_interface_quality.py"
                        ).read_bytes()
                    )
                    try:
                        t16_mod.__file__ = str(outside_mirror)
                        with self.assertRaisesRegex(
                            ValueError,
                            r"Loaded Stage 3 module t16_interface_quality imported path .* does not match canonical declared source path",
                        ):
                            iso_builder.build_stage3_bundle_payloads()
                    finally:
                        t16_mod.__file__ = saved_t16_file

                    self.assertEqual(
                        iso_builder.build_stage3_bundle_payloads(),
                        warm_payloads,
                    )
                    self.assertEqual(
                        iso_builder._cached_target_rsleep_bundle(1),
                        warm_rsleep_t1,
                    )

                    # 6. Dependency-only in-place reload refusal (loader binding drift) and
                    # builder-only in-place reload refusal (source4208, Task 4268)
                    importlib.reload(sys.modules["checkmymetal_local"])
                    for fn in (
                        iso_builder.build_stage3_bundle_payloads,
                        iso_builder.assemble_all_stage3_source_contracts,
                        lambda: iso_builder._cached_target_rsleep_bundle(1),
                    ):
                        with self.assertRaisesRegex(
                            ValueError,
                            r"Loaded Stage 3 module 'checkmymetal_local' \(scripts/checkmymetal_local\.py\) loader binding drifted from cold-import generation; restart/reimport is required to accept a changed implementation\.",
                        ):
                            fn()

                    orig_loaded_pins_sha = (
                        iso_builder._LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256
                    )
                    with _owned_copy_file_guard(
                        repo_copy, "scripts/checkmymetal_local.py"
                    ) as (cmm_file, cmm_bytes):
                        cmm_file.write_bytes(
                            cmm_bytes.replace(
                                b"INNER_SPHERE_CUTOFF = 3.20",
                                b"INNER_SPHERE_CUTOFF = 3.21",
                            )
                        )
                        with self.assertRaisesRegex(
                            ValueError,
                            r"Partial reload of build_phenix_stage3_bundle is not supported",
                        ):
                            importlib.reload(iso_builder)
                        self.assertEqual(
                            iso_builder._LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256,
                            orig_loaded_pins_sha,
                        )
                        for fn in (
                            iso_builder.build_stage3_bundle_payloads,
                            iso_builder.assemble_all_stage3_source_contracts,
                            lambda: iso_builder._cached_target_rsleep_bundle(1),
                        ):
                            with self.assertRaisesRegex(
                                ValueError,
                                r"Partial reload of build_phenix_stage3_bundle is not supported",
                            ):
                                fn()

                self._assert_live_closure_state_restored(scoped_closure_baseline)

                # 7. Preloaded dependency with edited disk file (4206 exact reproduction) fails closed (source4208)
                with _owned_copy_file_guard(
                    repo_copy, "scripts/checkmymetal_local.py"
                ) as (cmm_file, cmm_orig_bytes):
                    with _isolated_stage3_import_context(
                        repo_copy, import_builder=False
                    ):
                        preloaded_cmm = importlib.import_module(
                            "checkmymetal_local"
                        )
                        self.assertEqual(
                            preloaded_cmm.INNER_SPHERE_CUTOFF, 3.20
                        )
                        cmm_file.write_bytes(
                            cmm_orig_bytes.replace(
                                b"INNER_SPHERE_CUTOFF = 3.20",
                                b"INNER_SPHERE_CUTOFF = 3.21",
                            )
                        )
                        with self.assertRaisesRegex(
                            ValueError,
                            r"declared Stage 3 modules were already preloaded in sys\.modules before build_phenix_stage3_bundle cold import \[checkmymetal_local \(scripts/checkmymetal_local\.py\)\]",
                        ):
                            importlib.import_module("build_phenix_stage3_bundle")

                self._assert_live_closure_state_restored(scoped_closure_baseline)

                # 8. Partial builder-only re-import after popping build_phenix_stage3_bundle from sys.modules fails closed (source4208)
                with _isolated_stage3_import_context(repo_copy) as cold_builder:
                    self._assert_all_closure_origins_in_owned_copy(repo_copy)
                    sys.modules.pop("build_phenix_stage3_bundle", None)
                    with self.assertRaisesRegex(
                        ValueError,
                        r"Loaded Stage 3 builder module in sys\.modules was replaced or unloaded after cold import",
                    ):
                        cold_builder._collect_stage3_source_pins()
                    with self.assertRaisesRegex(
                        ValueError,
                        r"declared Stage 3 modules were already preloaded in sys\.modules before build_phenix_stage3_bundle cold import",
                    ):
                        importlib.import_module("build_phenix_stage3_bundle")

                self._assert_live_closure_state_restored(scoped_closure_baseline)

                # 9. Declared dependency stale timestamp/same-size .pyc cache loads actual current source
                # and preserves existing .pyc cache bytes inside owned copy (#1645, Task 4241, Task 4268)
                with _owned_copy_file_guard(
                    repo_copy, "scripts/checkmymetal_local.py"
                ) as (cmm_file, cmm_orig_bytes):
                    cmm_pyc = Path(
                        importlib.util.cache_from_source(str(cmm_file))
                    )
                    self.assertTrue(
                        cmm_pyc.resolve().is_relative_to(repo_copy.resolve())
                    )
                    self.assertTrue(
                        cmm_pyc.resolve().is_relative_to(
                            owned_pycache_dir.resolve()
                        )
                    )
                    self.assertFalse(
                        cmm_pyc.resolve().is_relative_to(REPO_ROOT.resolve())
                    )
                    try:
                        py_compile.compile(
                            str(cmm_file),
                            cfile=str(cmm_pyc),
                            doraise=True,
                            invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP,
                        )
                        orig_cmm_stat = cmm_file.stat()
                        orig_cmm_pyc_bytes = cmm_pyc.read_bytes()
                        edited_cmm_bytes = cmm_orig_bytes.replace(
                            b"INNER_SPHERE_CUTOFF = 3.20",
                            b"INNER_SPHERE_CUTOFF = 3.21",
                        )
                        self.assertEqual(
                            len(edited_cmm_bytes), len(cmm_orig_bytes)
                        )
                        cmm_file.write_bytes(edited_cmm_bytes)
                        os.utime(
                            cmm_file,
                            ns=(
                                orig_cmm_stat.st_atime_ns,
                                orig_cmm_stat.st_mtime_ns,
                            ),
                        )
                        self.assertEqual(
                            cmm_pyc.read_bytes()[8:16],
                            struct.pack(
                                "<II",
                                int(cmm_file.stat().st_mtime) & 0xFFFFFFFF,
                                cmm_file.stat().st_size & 0xFFFFFFFF,
                            ),
                        )
                        with _isolated_stage3_import_context(
                            repo_copy
                        ) as cmm_builder:
                            self._assert_all_closure_origins_in_owned_copy(
                                repo_copy
                            )
                            self.assertEqual(
                                sys.modules[
                                    "checkmymetal_local"
                                ].INNER_SPHERE_CUTOFF,
                                3.21,
                            )
                            cmm_pins = cmm_builder._collect_stage3_source_pins()
                            self.assertEqual(
                                cmm_pins["stage3_modules"][
                                    "checkmymetal_local"
                                ]["sha256"],
                                sha256_bytes(edited_cmm_bytes),
                            )
                            self.assertTrue(cmm_pyc.exists())
                            self.assertEqual(
                                cmm_pyc.read_bytes(), orig_cmm_pyc_bytes
                            )
                            self.assertTrue(
                                all(
                                    type(f).__name__
                                    != "_Stage3DeclaredModuleSourceFinder"
                                    for f in sys.meta_path
                                )
                            )
                    finally:
                        if cmm_pyc.exists():
                            cmm_pyc.unlink()

                self._assert_live_closure_state_restored(scoped_closure_baseline)

                # 10. Guard-bearing builder stale timestamp/same-size semantic .pyc cache explicitly refuses
                # before dependency/bundle work and preserves existing .pyc cache bytes inside owned copy (#1645, Task 4241, Task 4268)
                with _owned_copy_file_guard(repo_copy, BUILDER_RELPATH) as (
                    builder_file,
                    builder_orig_bytes,
                ):
                    builder_pyc = Path(
                        importlib.util.cache_from_source(str(builder_file))
                    )
                    self.assertTrue(
                        builder_pyc.resolve().is_relative_to(
                            repo_copy.resolve()
                        )
                    )
                    self.assertTrue(
                        builder_pyc.resolve().is_relative_to(
                            owned_pycache_dir.resolve()
                        )
                    )
                    self.assertFalse(
                        builder_pyc.resolve().is_relative_to(REPO_ROOT.resolve())
                    )
                    try:
                        py_compile.compile(
                            str(builder_file),
                            cfile=str(builder_pyc),
                            doraise=True,
                            invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP,
                        )
                        orig_builder_stat = builder_file.stat()
                        orig_builder_pyc_bytes = builder_pyc.read_bytes()
                        edited_builder_bytes = builder_orig_bytes.replace(
                            b'SYNTHETIC_CUSTODIAN_ID = "custodian_stage3_synthetic_v1"',
                            b'SYNTHETIC_CUSTODIAN_ID = "custodian_stage3_synthetic_v2"',
                        )
                        self.assertEqual(
                            len(edited_builder_bytes), len(builder_orig_bytes)
                        )
                        self.assertNotEqual(
                            edited_builder_bytes, builder_orig_bytes
                        )
                        builder_file.write_bytes(edited_builder_bytes)
                        os.utime(
                            builder_file,
                            ns=(
                                orig_builder_stat.st_atime_ns,
                                orig_builder_stat.st_mtime_ns,
                            ),
                        )
                        self.assertEqual(
                            builder_pyc.read_bytes()[8:16],
                            struct.pack(
                                "<II",
                                int(builder_file.stat().st_mtime) & 0xFFFFFFFF,
                                builder_file.stat().st_size & 0xFFFFFFFF,
                            ),
                        )
                        with _isolated_stage3_import_context(
                            repo_copy, import_builder=False
                        ):
                            with self.assertRaisesRegex(
                                ValueError,
                                r"Executing build_phenix_stage3_bundle top-level code object .* does not match compiled on-disk builder source bytes .* stale bytecode cache execution is rejected",
                            ):
                                importlib.import_module(
                                    "build_phenix_stage3_bundle"
                                )
                            for mod_id, _rel, _role in STAGE3_MODULE_SPECS:
                                self.assertNotIn(mod_id, sys.modules)
                            self.assertTrue(builder_pyc.exists())
                            self.assertEqual(
                                builder_pyc.read_bytes(), orig_builder_pyc_bytes
                            )
                            self.assertTrue(
                                all(
                                    type(f).__name__
                                    != "_Stage3DeclaredModuleSourceFinder"
                                    for f in sys.meta_path
                                )
                            )
                    finally:
                        if builder_pyc.exists():
                            builder_pyc.unlink()

                self._assert_live_closure_state_restored(scoped_closure_baseline)

                # 11. Forced import failure inside the 13-module import block removes _Stage3DeclaredModuleSourceFinder
                # from sys.meta_path in finally (#1645, Task 4241)
                with _owned_copy_file_guard(
                    repo_copy, "scripts/checkmymetal_local.py"
                ) as (cmm_file, _cmm_orig_bytes):
                    cmm_file.write_bytes(
                        b"def broken_syntax_for_finder_cleanup_test(:\n"
                    )
                    with _isolated_stage3_import_context(
                        repo_copy, import_builder=False
                    ):
                        meta_path_before = list(sys.meta_path)
                        with self.assertRaises(SyntaxError):
                            importlib.import_module(
                                "build_phenix_stage3_bundle"
                            )
                        self.assertEqual(list(sys.meta_path), meta_path_before)
                        self.assertTrue(
                            all(
                                type(f).__name__
                                != "_Stage3DeclaredModuleSourceFinder"
                                for f in sys.meta_path
                            )
                        )

                self._assert_live_closure_state_restored(scoped_closure_baseline)

                # 12. Supported fresh cold import after a benign dependency comment change accepts the new implementation (#1645, #1647)
                cmm_copy_path = repo_copy / "scripts/checkmymetal_local.py"
                orig_cmm_sha = sha256_bytes(cmm_copy_path.read_bytes())
                cmm_copy_path.write_bytes(
                    cmm_copy_path.read_bytes()
                    + b"\n# benign comment accepted after fresh cold reimport\n"
                )
                new_cmm_sha = sha256_bytes(cmm_copy_path.read_bytes())
                self.assertNotEqual(orig_cmm_sha, new_cmm_sha)

                with _isolated_stage3_import_context(
                    repo_copy
                ) as reimported_builder:
                    self._assert_all_closure_origins_in_owned_copy(repo_copy)
                    self.assertTrue(
                        all(
                            type(f).__name__
                            != "_Stage3DeclaredModuleSourceFinder"
                            for f in sys.meta_path
                        )
                    )
                    for (
                        mod_id,
                        _rel,
                        _role,
                    ) in reimported_builder.STAGE3_MODULE_SPECS:
                        self.assertEqual(
                            type(sys.modules[mod_id].__loader__).__name__,
                            "_Stage3CapturedSourceLoader",
                        )
                    reimported_pins = (
                        reimported_builder._collect_stage3_source_pins()
                    )
                    self.assertEqual(
                        reimported_pins["stage3_modules"]["checkmymetal_local"][
                            "sha256"
                        ],
                        new_cmm_sha,
                    )

        # Verify live worktree modules, package attributes, pycache_prefix, and paths were completely untouched
        self._assert_live_closure_state_restored(live_closure_baseline)
        self.assertEqual(
            sys.modules["build_phenix_stage3_bundle"].REPO_ROOT.resolve(),
            REPO_ROOT.resolve(),
        )

    def test_external_pycache_prefix_confinement_and_restoration_on_success_and_failure(
        self,
    ) -> None:
        """Fast control proving owned pycache_prefix confinement and restoration under an external caller sys.pycache_prefix (Task 4268)."""
        outer_baseline = self._capture_live_closure_state()
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            caller_external_cache = tmp_root / "caller_external_pycache"
            caller_external_cache.mkdir(parents=True, exist_ok=True)
            caller_sentinel = caller_external_cache / "caller_sentinel.pyc"
            caller_sentinel_bytes = b"caller-existing-cache-sentinel"
            caller_sentinel.write_bytes(caller_sentinel_bytes)

            repo_copy = tmp_root / "repo_copy"
            repo_copy.mkdir(parents=True, exist_ok=True)
            _populate_isolated_stage3_repo_copy(repo_copy)

            saved_prefix = sys.pycache_prefix
            saved_dont_write = sys.dont_write_bytecode
            try:
                sys.pycache_prefix = str(caller_external_cache)
                sys.dont_write_bytecode = True
                caller_state = self._capture_live_closure_state()

                # 1. Success control: explicit cache_from_source / py_compile and isolated import stay inside owned copy
                with _isolated_stage3_pycache_context(
                    repo_copy
                ) as owned_pycache_dir:
                    self.assertEqual(
                        Path(sys.pycache_prefix).resolve(),
                        owned_pycache_dir.resolve(),
                    )
                    self.assertTrue(
                        owned_pycache_dir.resolve().is_relative_to(
                            repo_copy.resolve()
                        )
                    )
                    self.assertFalse(
                        owned_pycache_dir.resolve().is_relative_to(
                            caller_external_cache.resolve()
                        )
                    )

                    cmm_file = repo_copy / "scripts/checkmymetal_local.py"
                    cmm_pyc = Path(
                        importlib.util.cache_from_source(str(cmm_file))
                    )
                    self.assertTrue(
                        cmm_pyc.resolve().is_relative_to(
                            owned_pycache_dir.resolve()
                        )
                    )
                    self.assertFalse(
                        cmm_pyc.resolve().is_relative_to(
                            caller_external_cache.resolve()
                        )
                    )
                    self.assertFalse(
                        cmm_pyc.resolve().is_relative_to(REPO_ROOT.resolve())
                    )
                    py_compile.compile(
                        str(cmm_file),
                        cfile=str(cmm_pyc),
                        doraise=True,
                        invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP,
                    )
                    self.assertTrue(cmm_pyc.exists())

                    with _isolated_stage3_import_context(
                        repo_copy
                    ) as iso_builder:
                        self.assertEqual(
                            Path(sys.pycache_prefix).resolve(),
                            owned_pycache_dir.resolve(),
                        )
                        self._assert_all_closure_origins_in_owned_copy(
                            repo_copy
                        )
                        pins = iso_builder._collect_stage3_source_pins()
                        self.assertEqual(
                            pins["stage3_modules"]["checkmymetal_local"][
                                "sha256"
                            ],
                            sha256_bytes(cmm_file.read_bytes()),
                        )

                self._assert_live_closure_state_restored(caller_state)
                self.assertEqual(
                    sorted(
                        p.relative_to(caller_external_cache).as_posix()
                        for p in caller_external_cache.rglob("*")
                    ),
                    ["caller_sentinel.pyc"],
                )
                self.assertEqual(
                    caller_sentinel.read_bytes(), caller_sentinel_bytes
                )

                # 2. Failure control: forced SyntaxError during isolated import restores caller pycache_prefix and leaves external cache untouched
                with _owned_copy_file_guard(
                    repo_copy, "scripts/checkmymetal_local.py"
                ) as (cmm_file, _orig_bytes):
                    cmm_file.write_bytes(
                        b"def broken_for_external_prefix_failure_test(:\n"
                    )
                    with self.assertRaises(SyntaxError):
                        with _isolated_stage3_pycache_context(repo_copy):
                            with _isolated_stage3_import_context(repo_copy):
                                pass

                self._assert_live_closure_state_restored(caller_state)
                self.assertEqual(
                    sorted(
                        p.relative_to(caller_external_cache).as_posix()
                        for p in caller_external_cache.rglob("*")
                    ),
                    ["caller_sentinel.pyc"],
                )
                self.assertEqual(
                    caller_sentinel.read_bytes(), caller_sentinel_bytes
                )
            finally:
                sys.pycache_prefix = saved_prefix
                sys.dont_write_bytecode = saved_dont_write

        self._assert_live_closure_state_restored(outer_baseline)


class TestRetainedEvaluatorReplayAndDiskControls(unittest.TestCase):
    """Independent unit tests for retained evaluator source indexing, disk-backed replay, and fail-closed semantic guards (#1646, #1638, #1650, #1658-#1665, Task 4319)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.assemblies = assemble_all_stage3_source_contracts()
        cls.pool = cls.assemblies["source_pool"]
        cls.intake = cls.assemblies["intake_and_quota"]
        cls.rsleep = cls.assemblies["rsleep"]
        cls.active_site = cls.assemblies["active_site"]
        cls.evaluators = cls.assemblies["evaluators"]
        cls.human_and_custody = cls.assemblies["human_and_custody"]
        cls.payloads = build_stage3_bundle_payloads()
        cls.manifest_doc = parse_strict_json_bytes(
            cls.payloads[BUNDLE_MANIFEST_FILENAME],
            field_name=BUNDLE_MANIFEST_FILENAME,
        )
        cls.recorded_by_path: dict[str, dict[str, Any]] = {
            str(item["relative_path"]): copy.deepcopy(dict(item))
            for item in cls.manifest_doc["artifacts"]
        }

    def _materialize_owned_bundle(
        self, root_dir: Path
    ) -> tuple[Path, dict[str, dict[str, Any]]]:
        bdir = root_dir / "stage3_bundle"
        for relpath, raw_bytes in self.payloads.items():
            full_path = bdir / relpath
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_bytes(raw_bytes)
        return bdir, copy.deepcopy(self.recorded_by_path)

    @staticmethod
    def _recompute_self_digest(
        doc: dict[str, Any], self_sha_key: str
    ) -> dict[str, Any]:
        doc[self_sha_key] = canonical_json_sha256(
            {k: v for k, v in doc.items() if k != self_sha_key}
        )
        return doc

    def _sync_manifest_on_disk(
        self, bdir: Path, rec_by_path: dict[str, dict[str, Any]]
    ) -> dict[str, Any]:
        m_doc = copy.deepcopy(self.manifest_doc)
        m_doc["artifacts"] = [
            copy.deepcopy(dict(rec_by_path[rel]))
            for rel in sorted(rec_by_path.keys())
        ]
        self._recompute_self_digest(m_doc, "manifest_sha256")
        (bdir / BUNDLE_MANIFEST_FILENAME).write_bytes(
            canonical_json_bytes(m_doc)
        )
        return m_doc

    def _write_updated_carrier(
        self,
        bdir: Path,
        rec_by_path: dict[str, dict[str, Any]],
        relpath: str,
        doc: dict[str, Any],
        *,
        self_sha_key: str | None = None,
    ) -> bytes:
        if self_sha_key is not None:
            self._recompute_self_digest(doc, self_sha_key)
        raw_bytes = canonical_json_bytes(doc)
        (bdir / relpath).write_bytes(raw_bytes)
        rec_by_path[relpath]["sha256"] = sha256_bytes(raw_bytes)
        rec_by_path[relpath]["size_bytes"] = len(raw_bytes)
        self._sync_manifest_on_disk(bdir, rec_by_path)
        return raw_bytes

    def _write_updated_raw_source(
        self,
        bdir: Path,
        rec_by_path: dict[str, dict[str, Any]],
        relpath: str,
        raw_bytes: bytes,
    ) -> dict[str, Any]:
        (bdir / relpath).write_bytes(raw_bytes)
        sha_hex = sha256_bytes(raw_bytes)
        size_int = len(raw_bytes)
        rec_by_path[relpath]["sha256"] = sha_hex
        rec_by_path[relpath]["size_bytes"] = size_int
        self._sync_manifest_on_disk(bdir, rec_by_path)
        return {
            "relative_path": relpath,
            "sha256": sha_hex,
            "size_bytes": size_int,
        }

    def test_01_positive_retained_evaluator_index_and_full_disk_replay(
        self,
    ) -> None:
        """Verify positive retained evaluator source index, canonical JSON key sorting vs semantic list order, and full disk replay (#1646, #1638, #1658, #1660, #1661)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir) / "bundle"
            written_manifest = write_stage3_bundle(out_dir, repo_root=REPO_ROOT)
            self.assertEqual(written_manifest, self.manifest_doc)

            verified_manifest = verify_stage3_bundle(
                out_dir, repo_root=REPO_ROOT
            )
            self.assertEqual(verified_manifest, self.manifest_doc)

            rec_by_path = {
                str(item["relative_path"]): dict(item)
                for item in verified_manifest["artifacts"]
            }
            verified_index = _verify_retained_evaluator_inputs(
                out_dir, rec_by_path
            )
            expected_index = parse_strict_json_bytes(
                self.payloads[RETAINED_EVALUATOR_SOURCES_RELPATH],
                field_name=RETAINED_EVALUATOR_SOURCES_RELPATH,
            )
            self.assertTrue(
                _strict_value_and_type_equal(verified_index, expected_index)
            )
            self.assertEqual(
                verified_index["schema"],
                RETAINED_EVALUATOR_SOURCES_INDEX_SCHEMA,
            )
            self.assertIs(verified_index["synthetic_fixture"], True)

            # #1638: Explicit ID lists preserve semantic ordering while JSON object keys on disk are canonically sorted
            self.assertEqual(
                verified_index["restraint_dictionary_ids"],
                [
                    "phenix_cdl_v1",
                    "ccp4_clibd_mon_v1",
                    "phenix_mon_lib_nuclear_v1",
                    "phenix_mon_lib_as_output_v1",
                ],
            )
            self.assertEqual(
                list(
                    verified_index["restraint_dictionary_sources_by_id"].keys()
                ),
                [
                    "ccp4_clibd_mon_v1",
                    "phenix_cdl_v1",
                    "phenix_mon_lib_as_output_v1",
                    "phenix_mon_lib_nuclear_v1",
                ],
            )
            self.assertEqual(
                verified_index["t16_target_ids"],
                [
                    "T001",
                    "T002",
                    "T006",
                    "T013",
                    "T014",
                    "T025",
                    "T026",
                    "T037",
                    "T038",
                    "T002_HOMODIMER",
                ],
            )
            self.assertEqual(
                list(verified_index["t16_by_target_id"].keys()),
                [
                    "T001",
                    "T002",
                    "T002_HOMODIMER",
                    "T006",
                    "T013",
                    "T014",
                    "T025",
                    "T026",
                    "T037",
                    "T038",
                ],
            )

            # #1661: Exact emitted artifact kinds for standardized T05 and synthetic homodimer PDBs
            for tid in REPRESENTATIVE_T05_COVALENT_EVALUATOR_TARGET_IDS:
                std_rel = (
                    f"private/targets/{tid}/t05_standardized_nuclear_h_model.pdb"
                )
                self.assertEqual(
                    rec_by_path[std_rel]["artifact_kind"],
                    "private_t05_standardized_nuclear_h_model_pdb",
                )
                self.assertIsNone(rec_by_path[std_rel]["schema"])
                self.assertEqual(
                    (out_dir / std_rel).read_bytes(),
                    _build_standardized_nuclear_h_pdb_from_precursor(
                        (
                            out_dir / f"private/targets/{tid}/starting_model.pdb"
                        ).read_bytes()
                    ),
                )
            hd_rel = "private/evaluators/t16_models/T002_HOMODIMER_model.pdb"
            self.assertEqual(
                rec_by_path[hd_rel]["artifact_kind"],
                "private_t16_synthetic_homodimer_model_pdb",
            )
            self.assertIsNone(rec_by_path[hd_rel]["schema"])

            heavy_doc = parse_strict_json_bytes(
                (
                    out_dir
                    / "private/evaluators/heavy_atom_projections_by_target.json"
                ).read_bytes()
            )
            u11_doc = parse_strict_json_bytes(
                (
                    out_dir
                    / "private/active_site/u11_materialized_contracts_by_target.json"
                ).read_bytes()
            )
            t1_ha_entry = heavy_doc["heavy_atom_by_target_id"]["T001"]
            t1_u11_inv = u11_doc["materialized_by_target_id"]["T001"][
                "inventory_record"
            ]
            t1_pdb_bytes = (
                out_dir / "private/targets/T001/starting_model.pdb"
            ).read_bytes()
            self.assertEqual(
                verify_heavy_atom_population_projection_record(
                    t1_ha_entry["reference_projection"],
                    model_bytes=t1_pdb_bytes,
                    inventory_record=t1_u11_inv,
                    require_byte_verified_completeness=True,
                    require_resolved_u07=True,
                    expected_model_sha256=t1_ha_entry["parent_model_sha256"],
                    expected_inventory_sha256=t1_u11_inv["inventory_sha256"],
                ),
                t1_ha_entry["reference_projection"],
            )

            # #1660: Nested receipts do not emit an invented synthetic_fixture key while enclosing carriers do
            recip_doc = parse_strict_json_bytes(
                (
                    out_dir
                    / "private/evaluators/reciprocal_evaluator_contracts_by_target.json"
                ).read_bytes()
            )
            self.assertIs(recip_doc["synthetic_fixture"], True)
            self.assertIs(
                recip_doc["reciprocal_by_target_id"]["T001"][
                    "contract_receipt"
                ]["synthetic_fixture"],
                True,
            )
            self.assertNotIn(
                "synthetic_fixture",
                recip_doc["reciprocal_by_target_id"]["T001"][
                    "verification_receipt"
                ],
            )

            t05_doc = parse_strict_json_bytes(
                (
                    out_dir
                    / "private/evaluators/t05_covalent_contracts_by_target.json"
                ).read_bytes()
            )
            self.assertIs(t05_doc["synthetic_fixture"], True)
            self.assertNotIn("restraint_dictionary_sources_by_id", t05_doc)
            self.assertNotIn(
                "synthetic_fixture",
                t05_doc["t05_covalent_by_target_id"]["T001"][
                    "contract_receipt"
                ],
            )
            self.assertNotIn(
                "synthetic_fixture",
                t05_doc["t05_covalent_by_target_id"]["T001"][
                    "verification_receipt"
                ],
            )

            t16_doc = parse_strict_json_bytes(
                (
                    out_dir
                    / "private/evaluators/t16_interface_contracts_by_target.json"
                ).read_bytes()
            )
            self.assertIs(t16_doc["synthetic_fixture"], True)
            for sub_key in (
                "reference_sequence_inventory",
                "candidate_sequence_inventory",
                "independent_headline_source_record",
                "symmetric_mapping_and_headline_contract",
                "bsa_pisa_population_and_arithmetic_contract",
                "unified_contract",
                "verification_receipt",
            ):
                self.assertNotIn(
                    "synthetic_fixture",
                    t16_doc["t16_by_target_id"]["T001"][sub_key],
                )

    def test_02_missing_and_corrupt_source_and_index_coverage_guards(
        self,
    ) -> None:
        """Verify fail-closed guards for missing/corrupt sources, wrong artifact kinds, reordered ID lists, and missing/extra targets or roles (#1646, #1638, #1660, #1661)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bdir, rec_by_path = self._materialize_owned_bundle(Path(tmpdir))

            # 1. Missing retained source file on disk
            std_path = (
                bdir / "private/targets/T001/t05_standardized_nuclear_h_model.pdb"
            )
            orig_std_bytes = std_path.read_bytes()
            std_path.unlink()
            with self.assertRaisesRegex(
                ValueError,
                r"Missing required bundle file private/targets/T001/t05_standardized_nuclear_h_model\.pdb",
            ):
                _verify_retained_evaluator_inputs(bdir, rec_by_path)
            with self.assertRaisesRegex(
                ValueError,
                r"Stage 3 bundle directory .* is missing required files",
            ):
                verify_stage3_bundle(bdir, repo_root=REPO_ROOT)
            std_path.write_bytes(orig_std_bytes)

            # 2. Corrupt source file on disk with stale digest
            cdl_path = (
                bdir
                / "private/evaluators/restraint_dictionary_sources/phenix_cdl_v1.txt"
            )
            orig_cdl_bytes = cdl_path.read_bytes()
            cdl_path.write_bytes(orig_cdl_bytes + b"corrupt\n")
            with self.assertRaisesRegex(
                ValueError,
                r"retained_evaluator_sources\.restraint_dictionary_sources_by_id\.phenix_cdl_v1 .* SHA-256 mismatch",
            ):
                _verify_retained_evaluator_inputs(bdir, rec_by_path)
            with self.assertRaisesRegex(
                ValueError,
                r"Artifact .* on-disk SHA-256/size .* disagrees with bundle_manifest\.json",
            ):
                verify_stage3_bundle(bdir, repo_root=REPO_ROOT)
            cdl_path.write_bytes(orig_cdl_bytes)

            # 3. Coherently recorded wrong artifact_kind for standardized T05 and homodimer T16 (#1661)
            bad_kind_map = copy.deepcopy(rec_by_path)
            bad_kind_map[
                "private/targets/T001/t05_standardized_nuclear_h_model.pdb"
            ]["artifact_kind"] = "private_target_starting_model_pdb"
            with self.assertRaisesRegex(
                ValueError,
                r"bundle_manifest\.json entry 'private/targets/T001/t05_standardized_nuclear_h_model\.pdb' artifact_kind mismatch: expected 'private_t05_standardized_nuclear_h_model_pdb'",
            ):
                _verify_retained_evaluator_inputs(bdir, bad_kind_map)

            bad_hd_kind_map = copy.deepcopy(rec_by_path)
            bad_hd_kind_map[
                "private/evaluators/t16_models/T002_HOMODIMER_model.pdb"
            ]["artifact_kind"] = "private_target_starting_model_pdb"
            with self.assertRaisesRegex(
                ValueError,
                r"bundle_manifest\.json entry 'private/evaluators/t16_models/T002_HOMODIMER_model\.pdb' artifact_kind mismatch: expected 'private_t16_synthetic_homodimer_model_pdb'",
            ):
                _verify_retained_evaluator_inputs(bdir, bad_hd_kind_map)

            # 4. Reordered semantic ID list, missing target in map, and extra role in descriptor map (#1638)
            orig_index_bytes = (
                bdir / RETAINED_EVALUATOR_SOURCES_RELPATH
            ).read_bytes()
            orig_index_doc = parse_strict_json_bytes(orig_index_bytes)

            reordered_idx = copy.deepcopy(orig_index_doc)
            reordered_idx["restraint_dictionary_ids"] = sorted(
                reordered_idx["restraint_dictionary_ids"]
            )
            r_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                r_map,
                RETAINED_EVALUATOR_SOURCES_RELPATH,
                reordered_idx,
                self_sha_key="retained_evaluator_sources_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"private/evaluators/retained_evaluator_sources\.json\.restraint_dictionary_ids must equal",
            ):
                _verify_retained_evaluator_inputs(bdir, r_map)

            missing_target_idx = copy.deepcopy(orig_index_doc)
            missing_target_idx["heavy_atom_by_target_id"].pop("T037")
            m_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                m_map,
                RETAINED_EVALUATOR_SOURCES_RELPATH,
                missing_target_idx,
                self_sha_key="retained_evaluator_sources_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"private/evaluators/retained_evaluator_sources\.json\.heavy_atom_by_target_id keys must equal",
            ):
                _verify_retained_evaluator_inputs(bdir, m_map)

            extra_role_idx = copy.deepcopy(orig_index_doc)
            extra_role_idx["reciprocal_by_target_id"]["T001"]["extra_role"] = (
                copy.deepcopy(
                    extra_role_idx["reciprocal_by_target_id"]["T001"][
                        "parent_mtz_bytes"
                    ]
                )
            )
            e_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                e_map,
                RETAINED_EVALUATOR_SOURCES_RELPATH,
                extra_role_idx,
                self_sha_key="retained_evaluator_sources_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"retained_evaluator_sources\.reciprocal_by_target_id\['T001'\] must have exact keys",
            ):
                _verify_retained_evaluator_inputs(bdir, e_map)

            # 5. Promoted status flag on enclosing carrier fails closed (#1660)
            promoted_idx = copy.deepcopy(orig_index_doc)
            promoted_idx["execution_authorized"] = True
            p_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                p_map,
                RETAINED_EVALUATOR_SOURCES_RELPATH,
                promoted_idx,
                self_sha_key="retained_evaluator_sources_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"execution_authorized",
            ):
                _verify_retained_evaluator_inputs(bdir, p_map)

            (bdir / RETAINED_EVALUATOR_SOURCES_RELPATH).write_bytes(
                orig_index_bytes
            )
            self._sync_manifest_on_disk(bdir, rec_by_path)

    def test_03_reciprocal_coherent_foreign_bytes_selector_aliases_and_bin_domain_guards(
        self,
    ) -> None:
        """Verify reciprocal foreign MTZ rejection, coherent f_label/sigf_label mutations (#1663), strict bool/float selector aliases (#1664), and bin-domain policy guards (#1650)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bdir, rec_by_path = self._materialize_owned_bundle(Path(tmpdir))
            orig_index_doc = parse_strict_json_bytes(
                self.payloads[RETAINED_EVALUATOR_SOURCES_RELPATH]
            )
            orig_intake_doc = parse_strict_json_bytes(
                self.payloads["private/intake/candidate_intake_receipts.json"]
            )
            orig_recip_doc = parse_strict_json_bytes(
                self.payloads[
                    "private/evaluators/reciprocal_evaluator_contracts_by_target.json"
                ]
            )

            # 1. Foreign derivative MTZ bytes with coherent descriptor & manifest update
            foreign_deriv_bytes = (
                bdir / "private/targets/T002/common_analysis_derivative.mtz"
            ).read_bytes()
            f_map = copy.deepcopy(rec_by_path)
            new_deriv_desc = self._write_updated_raw_source(
                bdir,
                f_map,
                "private/targets/T001/common_analysis_derivative.mtz",
                foreign_deriv_bytes,
            )
            f_idx = copy.deepcopy(orig_index_doc)
            f_idx["reciprocal_by_target_id"]["T001"][
                "common_analysis_derivative_bytes"
            ] = new_deriv_desc
            self._write_updated_carrier(
                bdir,
                f_map,
                RETAINED_EVALUATOR_SOURCES_RELPATH,
                f_idx,
                self_sha_key="retained_evaluator_sources_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"Reciprocal evaluator MTZ SHA-256 join mismatch on target 'T001'",
            ):
                _verify_retained_evaluator_inputs(bdir, f_map)

            # Restore T001 derivative MTZ and index
            (
                bdir / "private/targets/T001/common_analysis_derivative.mtz"
            ).write_bytes(
                self.payloads[
                    "private/targets/T001/common_analysis_derivative.mtz"
                ]
            )
            (bdir / RETAINED_EVALUATOR_SOURCES_RELPATH).write_bytes(
                self.payloads[RETAINED_EVALUATOR_SOURCES_RELPATH]
            )

            # 2. Independent coherent f_label and sigf_label intake mutations (#1663)
            for label_key, mutated_val in (
                ("f_label", "FOBS_MUTATED"),
                ("sigf_label", "SIGFOBS_MUTATED"),
            ):
                mut_intake = copy.deepcopy(orig_intake_doc)
                t1_rec = mut_intake["candidate_receipts"][0]
                self.assertEqual(t1_rec["target_id"], "T001")
                t1_rec["mtz_selectors"][label_key] = mutated_val
                self._recompute_self_digest(
                    t1_rec, "candidate_contract_sha256"
                )
                l_map = copy.deepcopy(rec_by_path)
                self._write_updated_carrier(
                    bdir,
                    l_map,
                    "private/intake/candidate_intake_receipts.json",
                    mut_intake,
                    self_sha_key="candidate_intake_receipts_bundle_sha256",
                )
                with self.assertRaisesRegex(
                    ValueError,
                    r"Reciprocal evaluator MTZ f_label/sigf_label/flag selector binding mismatch on target 'T001'",
                ):
                    _verify_retained_evaluator_inputs(bdir, l_map)

            # 3. Four coherent boolean/float alias mutations in intake mtz_selectors (#1664 / PRIMARY 4409)
            for sel_field, bad_val, expected_re in (
                (
                    "test_flag_value",
                    False,
                    r"intake\.T001\.mtz_selectors\.test_flag_value must be a strict int",
                ),
                (
                    "test_flag_value",
                    0.0,
                    r"intake\.T001\.mtz_selectors\.test_flag_value must be a strict int",
                ),
                (
                    "valid_flag_set",
                    [False, True],
                    r"intake\.T001\.mtz_selectors\.valid_flag_set\[0\] must be a strict int",
                ),
                (
                    "valid_flag_set",
                    [0.0, 1.0],
                    r"intake\.T001\.mtz_selectors\.valid_flag_set\[0\] must be a strict int",
                ),
            ):
                mut_intake = copy.deepcopy(orig_intake_doc)
                t1_rec = mut_intake["candidate_receipts"][0]
                t1_rec["mtz_selectors"][sel_field] = bad_val
                self._recompute_self_digest(
                    t1_rec, "candidate_contract_sha256"
                )
                a_map = copy.deepcopy(rec_by_path)
                self._write_updated_carrier(
                    bdir,
                    a_map,
                    "private/intake/candidate_intake_receipts.json",
                    mut_intake,
                    self_sha_key="candidate_intake_receipts_bundle_sha256",
                )
                with self.assertRaisesRegex(ValueError, expected_re):
                    _verify_retained_evaluator_inputs(bdir, a_map)

            (
                bdir / "private/intake/candidate_intake_receipts.json"
            ).write_bytes(
                self.payloads["private/intake/candidate_intake_receipts.json"]
            )

            # 4. Four coherent boolean/float alias mutations in outer reciprocal intake_flag_selector_binding (#1664 / PRIMARY 4409)
            for bind_field, bad_val in (
                ("test_flag_value", False),
                ("test_flag_value", 0.0),
                ("valid_flag_set", [False, True]),
                ("valid_flag_set", [0.0, 1.0]),
            ):
                mut_recip = copy.deepcopy(orig_recip_doc)
                mut_recip["reciprocal_by_target_id"]["T001"][
                    "intake_flag_selector_binding"
                ][bind_field] = bad_val
                o_map = copy.deepcopy(rec_by_path)
                self._write_updated_carrier(
                    bdir,
                    o_map,
                    "private/evaluators/reciprocal_evaluator_contracts_by_target.json",
                    mut_recip,
                    self_sha_key="reciprocal_evaluator_contracts_by_target_sha256",
                )
                with self.assertRaisesRegex(
                    ValueError,
                    r"Reciprocal evaluator MTZ f_label/sigf_label/flag selector binding mismatch on target 'T001'",
                ):
                    _verify_retained_evaluator_inputs(bdir, o_map)

            # 5. Reciprocal gemmi_post_rescale_bin_domain_layout policy status mutation (#1650)
            mut_bin_recip = copy.deepcopy(orig_recip_doc)
            t1_rec_contract = mut_bin_recip["reciprocal_by_target_id"]["T001"][
                "contract_receipt"
            ]
            t1_rec_contract["gemmi_post_rescale_bin_domain_layout"][
                "bin_domain_policy_status"
            ] = "implementation_example_not_approved_study_freeze"
            self._recompute_self_digest(
                t1_rec_contract, "contract_receipt_sha256"
            )
            b_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                b_map,
                "private/evaluators/reciprocal_evaluator_contracts_by_target.json",
                mut_bin_recip,
                self_sha_key="reciprocal_evaluator_contracts_by_target_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"reciprocal\.T001 must keep gemmi_post_rescale_bin_domain_layout unselected/unassessed with bin_domain_declaration=None",
            ):
                _verify_retained_evaluator_inputs(bdir, b_map)

    def test_04_heavy_atom_coherent_foreign_model_and_role_swapped_guards(
        self,
    ) -> None:
        """Verify heavy-atom foreign model bytes, wrong target inventory binding, and role-swapped projections fail closed (#1646)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bdir, rec_by_path = self._materialize_owned_bundle(Path(tmpdir))
            orig_index_doc = parse_strict_json_bytes(
                self.payloads[RETAINED_EVALUATOR_SOURCES_RELPATH]
            )
            orig_heavy_doc = parse_strict_json_bytes(
                self.payloads[
                    "private/evaluators/heavy_atom_projections_by_target.json"
                ]
            )

            # 1. Foreign model bytes (T013 starting_model.pdb written into T001 starting_model.pdb) with coherent index & manifest
            foreign_pdb_bytes = (
                bdir / "private/targets/T013/starting_model.pdb"
            ).read_bytes()
            f_map = copy.deepcopy(rec_by_path)
            new_pdb_desc = self._write_updated_raw_source(
                bdir,
                f_map,
                "private/targets/T001/starting_model.pdb",
                foreign_pdb_bytes,
            )
            f_idx = copy.deepcopy(orig_index_doc)
            for role_k in (
                "model_bytes",
                "reference_model_bytes",
                "candidate_model_bytes",
            ):
                f_idx["heavy_atom_by_target_id"]["T001"][role_k] = (
                    copy.deepcopy(new_pdb_desc)
                )
            self._write_updated_carrier(
                bdir,
                f_map,
                RETAINED_EVALUATOR_SOURCES_RELPATH,
                f_idx,
                self_sha_key="retained_evaluator_sources_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"Heavy-atom evaluator model/inventory SHA-256 join mismatch on target 'T001'",
            ):
                _verify_retained_evaluator_inputs(bdir, f_map)

            (bdir / "private/targets/T001/starting_model.pdb").write_bytes(
                self.payloads["private/targets/T001/starting_model.pdb"]
            )
            (bdir / RETAINED_EVALUATOR_SOURCES_RELPATH).write_bytes(
                self.payloads[RETAINED_EVALUATOR_SOURCES_RELPATH]
            )

            # 2. Wrong target inventory binding (T013 inventory_sha256 bound on T001)
            wrong_inv_heavy = copy.deepcopy(orig_heavy_doc)
            wrong_inv_heavy["heavy_atom_by_target_id"]["T001"][
                "inventory_sha256"
            ] = orig_heavy_doc["heavy_atom_by_target_id"]["T013"][
                "inventory_sha256"
            ]
            w_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                w_map,
                "private/evaluators/heavy_atom_projections_by_target.json",
                wrong_inv_heavy,
                self_sha_key="heavy_atom_projections_by_target_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"Heavy-atom evaluator model/inventory SHA-256 join mismatch on target 'T001'",
            ):
                _verify_retained_evaluator_inputs(bdir, w_map)

            # 3. Role-tagged projection swap (candidate_projection placed in reference_projection slot)
            swapped_role_heavy = copy.deepcopy(orig_heavy_doc)
            t1_ha = swapped_role_heavy["heavy_atom_by_target_id"]["T001"]
            t1_ha["reference_projection"], t1_ha["candidate_projection"] = (
                copy.deepcopy(t1_ha["candidate_projection"]),
                copy.deepcopy(t1_ha["reference_projection"]),
            )
            s_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                s_map,
                "private/evaluators/heavy_atom_projections_by_target.json",
                swapped_role_heavy,
                self_sha_key="heavy_atom_projections_by_target_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"On-disk heavy-atom projections for 'T001' failed replay verification",
            ):
                _verify_retained_evaluator_inputs(bdir, s_map)

    def test_05_t05_covalent_coordinate_dictionary_and_policy_guards(
        self,
    ) -> None:
        """Verify T05 standardized/as-output substitution, dictionary mismatches, duplicate branch/channel IDs, and flip_conflict/stage2_readout guards (#1646, #1650, #1659)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bdir, rec_by_path = self._materialize_owned_bundle(Path(tmpdir))
            orig_index_doc = parse_strict_json_bytes(
                self.payloads[RETAINED_EVALUATOR_SOURCES_RELPATH]
            )
            orig_t05_doc = parse_strict_json_bytes(
                self.payloads[
                    "private/evaluators/t05_covalent_contracts_by_target.json"
                ]
            )

            # 1. Standardized descriptor pointing to starting_model.pdb instead of t05_standardized_nuclear_h_model.pdb
            sub_idx = copy.deepcopy(orig_index_doc)
            sub_idx["t05_covalent_by_target_id"]["T001"][
                "standardized_coordinate_bytes"
            ] = copy.deepcopy(
                sub_idx["t05_covalent_by_target_id"]["T001"][
                    "as_output_coordinate_bytes"
                ]
            )
            sub_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                sub_map,
                RETAINED_EVALUATOR_SOURCES_RELPATH,
                sub_idx,
                self_sha_key="retained_evaluator_sources_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"retained_evaluator_sources\.t05_covalent\.T001\.standardized_coordinate_bytes\.relative_path must be 'private/targets/T001/t05_standardized_nuclear_h_model\.pdb'",
            ):
                _verify_retained_evaluator_inputs(bdir, sub_map)

            # 2. Overwriting t05_standardized_nuclear_h_model.pdb with starting_model.pdb bytes at expected path
            as_out_bytes = (
                bdir / "private/targets/T001/starting_model.pdb"
            ).read_bytes()
            ov_map = copy.deepcopy(rec_by_path)
            ov_desc = self._write_updated_raw_source(
                bdir,
                ov_map,
                "private/targets/T001/t05_standardized_nuclear_h_model.pdb",
                as_out_bytes,
            )
            ov_idx = copy.deepcopy(orig_index_doc)
            ov_idx["t05_covalent_by_target_id"]["T001"][
                "standardized_coordinate_bytes"
            ] = ov_desc
            self._write_updated_carrier(
                bdir,
                ov_map,
                RETAINED_EVALUATOR_SOURCES_RELPATH,
                ov_idx,
                self_sha_key="retained_evaluator_sources_sha256",
            )
            ov_t05 = copy.deepcopy(orig_t05_doc)
            ov_t05["t05_covalent_by_target_id"]["T001"][
                "standardized_coordinate_sha256"
            ] = ov_desc["sha256"]
            self._write_updated_carrier(
                bdir,
                ov_map,
                "private/evaluators/t05_covalent_contracts_by_target.json",
                ov_t05,
                self_sha_key="t05_covalent_contracts_by_target_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"T05/covalent coordinate SHA-256 or precursor derivation mismatch on target 'T001'",
            ):
                _verify_retained_evaluator_inputs(bdir, ov_map)

            # Restore standardized PDB, index, and T05 carrier
            (
                bdir / "private/targets/T001/t05_standardized_nuclear_h_model.pdb"
            ).write_bytes(
                self.payloads[
                    "private/targets/T001/t05_standardized_nuclear_h_model.pdb"
                ]
            )
            (bdir / RETAINED_EVALUATOR_SOURCES_RELPATH).write_bytes(
                self.payloads[RETAINED_EVALUATOR_SOURCES_RELPATH]
            )
            (
                bdir / "private/evaluators/t05_covalent_contracts_by_target.json"
            ).write_bytes(
                self.payloads[
                    "private/evaluators/t05_covalent_contracts_by_target.json"
                ]
            )

            # 3. Modified restraint dictionary source file with coherent index/manifest update (#1650)
            dict_rel = (
                "private/evaluators/restraint_dictionary_sources/phenix_cdl_v1.txt"
            )
            d_map = copy.deepcopy(rec_by_path)
            new_dict_desc = self._write_updated_raw_source(
                bdir,
                d_map,
                dict_rel,
                b"synthetic_restraint_dictionary:phenix_cdl_v1:modified_for_test\n",
            )
            d_idx = copy.deepcopy(orig_index_doc)
            d_idx["restraint_dictionary_sources_by_id"]["phenix_cdl_v1"] = (
                new_dict_desc
            )
            self._write_updated_carrier(
                bdir,
                d_map,
                RETAINED_EVALUATOR_SOURCES_RELPATH,
                d_idx,
                self_sha_key="retained_evaluator_sources_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"t05_covalent\.T001 restraint_dictionary_id or restraint_dictionary_sha256 disagrees with retained on-disk dictionary files",
            ):
                _verify_retained_evaluator_inputs(bdir, d_map)

            (bdir / dict_rel).write_bytes(self.payloads[dict_rel])
            (bdir / RETAINED_EVALUATOR_SOURCES_RELPATH).write_bytes(
                self.payloads[RETAINED_EVALUATOR_SOURCES_RELPATH]
            )

            # 4. Duplicate branch_id in t05_branches and flip_conflict_declaration / stage2_readout_contract policy guards (#1659)
            dup_br_t05 = copy.deepcopy(orig_t05_doc)
            t1_c = dup_br_t05["t05_covalent_by_target_id"]["T001"][
                "contract_receipt"
            ]
            t1_c["t05_branches"][1] = copy.deepcopy(t1_c["t05_branches"][0])
            self._recompute_self_digest(t1_c, "contract_receipt_sha256")
            dup_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                dup_map,
                "private/evaluators/t05_covalent_contracts_by_target.json",
                dup_br_t05,
                self_sha_key="t05_covalent_contracts_by_target_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"Duplicate branch_id 'standardized_reduce_nuclear_noflip_probe' in t05_covalent\.T001\.t05_branches",
            ):
                _verify_retained_evaluator_inputs(bdir, dup_map)

            flip_mut_t05 = copy.deepcopy(orig_t05_doc)
            t1_fc = flip_mut_t05["t05_covalent_by_target_id"]["T001"][
                "contract_receipt"
            ]
            t1_fc["flip_conflict_declaration"]["policy_state"] = "active"
            self._recompute_self_digest(t1_fc, "contract_receipt_sha256")
            fl_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                fl_map,
                "private/evaluators/t05_covalent_contracts_by_target.json",
                flip_mut_t05,
                self_sha_key="t05_covalent_contracts_by_target_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"t05_covalent\.T001 must keep flip_conflict_declaration suspended/ungradeable and stage2_readout_contract unbound",
            ):
                _verify_retained_evaluator_inputs(bdir, fl_map)

            stage2_mut_t05 = copy.deepcopy(orig_t05_doc)
            t1_s2 = stage2_mut_t05["t05_covalent_by_target_id"]["T001"][
                "contract_receipt"
            ]
            t1_s2["stage2_readout_contract_sha256"] = "a" * 64
            self._recompute_self_digest(t1_s2, "contract_receipt_sha256")
            s2_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                s2_map,
                "private/evaluators/t05_covalent_contracts_by_target.json",
                stage2_mut_t05,
                self_sha_key="t05_covalent_contracts_by_target_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"t05_covalent\.T001 must keep flip_conflict_declaration suspended/ungradeable and stage2_readout_contract unbound",
            ):
                _verify_retained_evaluator_inputs(bdir, s2_map)

    def test_06_t16_homodimer_lineage_headline_digest_and_unbound_stage2_guards(
        self,
    ) -> None:
        """Verify T16 homodimer substitution/lineage guards, outer vs embedded headline source join (#1662), null digest rejection, and unbound Stage 2 readout guard (#1665)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bdir, rec_by_path = self._materialize_owned_bundle(Path(tmpdir))
            orig_index_doc = parse_strict_json_bytes(
                self.payloads[RETAINED_EVALUATOR_SOURCES_RELPATH]
            )
            orig_t16_doc = parse_strict_json_bytes(
                self.payloads[
                    "private/evaluators/t16_interface_contracts_by_target.json"
                ]
            )
            orig_summary_doc = parse_strict_json_bytes(
                self.payloads[
                    "private/evaluators/evaluators_summary_receipt.json"
                ]
            )

            # 1. Ordinary T002 starting_model.pdb substituted for T002_HOMODIMER_model.pdb with coherent descriptors
            t2_ord_bytes = (
                bdir / "private/targets/T002/starting_model.pdb"
            ).read_bytes()
            hd_rel = "private/evaluators/t16_models/T002_HOMODIMER_model.pdb"
            sub_map = copy.deepcopy(rec_by_path)
            sub_hd_desc = self._write_updated_raw_source(
                bdir,
                sub_map,
                hd_rel,
                t2_ord_bytes,
            )
            sub_idx = copy.deepcopy(orig_index_doc)
            sub_idx["t16_by_target_id"][HOMODIMER_T16_EXAMPLE_TARGET_ID][
                "reference_model_bytes"
            ] = copy.deepcopy(sub_hd_desc)
            sub_idx["t16_by_target_id"][HOMODIMER_T16_EXAMPLE_TARGET_ID][
                "candidate_model_bytes"
            ] = copy.deepcopy(sub_hd_desc)
            self._write_updated_carrier(
                bdir,
                sub_map,
                RETAINED_EVALUATOR_SOURCES_RELPATH,
                sub_idx,
                self_sha_key="retained_evaluator_sources_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"T002_HOMODIMER derivation lineage or model bytes disagree with T002 starting_model\.pdb",
            ):
                _verify_retained_evaluator_inputs(bdir, sub_map)

            (bdir / hd_rel).write_bytes(self.payloads[hd_rel])
            (bdir / RETAINED_EVALUATOR_SOURCES_RELPATH).write_bytes(
                self.payloads[RETAINED_EVALUATOR_SOURCES_RELPATH]
            )

            # 2. Stale parent/derived lineage on T002_HOMODIMER and strict bool enrolled_cohort_target
            stale_lin_t16 = copy.deepcopy(orig_t16_doc)
            stale_lin_t16["t16_by_target_id"][HOMODIMER_T16_EXAMPLE_TARGET_ID][
                "synthetic_homodimer_derivation_lineage"
            ]["derived_from_pool_target_id"] = "T001"
            sl_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                sl_map,
                "private/evaluators/t16_interface_contracts_by_target.json",
                stale_lin_t16,
                self_sha_key="t16_interface_contracts_by_target_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"T002_HOMODIMER derivation lineage or model bytes disagree with T002 starting_model\.pdb",
            ):
                _verify_retained_evaluator_inputs(bdir, sl_map)

            int_bool_t16 = copy.deepcopy(orig_t16_doc)
            int_bool_t16["t16_by_target_id"][HOMODIMER_T16_EXAMPLE_TARGET_ID][
                "synthetic_homodimer_derivation_lineage"
            ]["enrolled_cohort_target"] = 0
            ib_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                ib_map,
                "private/evaluators/t16_interface_contracts_by_target.json",
                int_bool_t16,
                self_sha_key="t16_interface_contracts_by_target_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"t16\.T002_HOMODIMER\.enrolled_cohort_target must be a strict bool",
            ):
                _verify_retained_evaluator_inputs(bdir, ib_map)

            # 3. Separately valid outer T16 independent_headline_source_record with changed provenance ID (#1662 / PRIMARY 4385)
            alt_t2_hl_src = (
                build_t16_independent_headline_selection_source_record(
                    target_id="T002",
                    selected_candidate_chains=["A", "B"],
                    headline_interface_id="T002_iface_AB_canonical",
                    headline_mapping="AB:AB",
                    selection_reason_kind="prerecorded_target_manifest_binding",
                    selection_reason=(
                        "Prerecorded canonical biological dimer order AB:AB in target manifest for T002."
                    ),
                    prerecorded_provenance_id="target_manifest_T002_v2_mutated",
                )
            )
            self.assertEqual(
                verify_t16_independent_headline_selection_source_record(
                    alt_t2_hl_src
                ),
                alt_t2_hl_src,
            )
            hl_mut_t16 = copy.deepcopy(orig_t16_doc)
            hl_mut_t16["t16_by_target_id"]["T002"][
                "independent_headline_source_record"
            ] = alt_t2_hl_src
            hl_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                hl_map,
                "private/evaluators/t16_interface_contracts_by_target.json",
                hl_mut_t16,
                self_sha_key="t16_interface_contracts_by_target_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"t16\.T002 independent_headline_source_record failed verification or join checks",
            ):
                _verify_retained_evaluator_inputs(bdir, hl_map)

            # 4. Missing/null digest control (None == None rejected by validate_sha256, #1662)
            null_sha_t16 = copy.deepcopy(orig_t16_doc)
            t1_e = null_sha_t16["t16_by_target_id"]["T001"]
            t1_e["symmetric_mapping_and_headline_contract"][
                "reference_sequence_inventory_sha256"
            ] = None
            t1_e["unified_contract"][
                "reference_sequence_inventory_sha256"
            ] = None
            ns_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                ns_map,
                "private/evaluators/t16_interface_contracts_by_target.json",
                null_sha_t16,
                self_sha_key="t16_interface_contracts_by_target_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"t16\.T001\.symmetric_mapping_and_headline_contract\.reference_sequence_inventory_sha256 must be a 64-character lowercase hex SHA-256 digest",
            ):
                _verify_retained_evaluator_inputs(bdir, ns_map)

            # 5. Coherent bound Stage 2 readout contract on T16 rejected at explicit unbound guard (#1665 / PRIMARY 4410)
            raw_stage2_readout = {
                metric: dict(
                    zip(
                        (
                            "producer_id",
                            "readout_id",
                            "unit",
                            "source_receipt_id",
                        ),
                        values,
                        strict=True,
                    )
                )
                for metric, *values in (
                    (
                        "r_work",
                        "phenix_refine_work_stats",
                        "r_work_trajectory_readout",
                        "fraction",
                        "stage2_work_stats_receipt_v1",
                    ),
                    (
                        "llg_work",
                        "phenix_refine_work_stats",
                        "llg_work_readout",
                        "llg_units",
                        "stage2_work_stats_receipt_v1",
                    ),
                    (
                        "molprobity_score",
                        "molprobity_summary_producer",
                        "molprobity_score_readout",
                        "score",
                        "stage2_molprobity_receipt_v1",
                    ),
                    (
                        "bond_rmsz",
                        "covalent_rmsz_producer",
                        "bond_rmsz_readout",
                        "rmsz",
                        "stage2_covalent_receipt_v1",
                    ),
                    (
                        "angle_rmsz",
                        "covalent_rmsz_producer",
                        "angle_rmsz_readout",
                        "rmsz",
                        "stage2_covalent_receipt_v1",
                    ),
                    (
                        "clashscore",
                        "probe_clashscore_producer",
                        "clashscore_readout",
                        "clashes_per_1000_atoms",
                        "stage2_clashscore_receipt_v1",
                    ),
                    (
                        "rama_out_percent",
                        "ramalyze_producer",
                        "rama_out_percent_readout",
                        "percent",
                        "stage2_ramalyze_receipt_v1",
                    ),
                )
            }
            valid_stage2_readout = validate_readout_contract(
                raw_stage2_readout
            )
            t1_orig = orig_t16_doc["t16_by_target_id"]["T001"]
            t1_pdb_bytes = self.payloads[
                "private/targets/T001/starting_model.pdb"
            ]
            bound_unified = build_t16_interface_and_assembly_evaluator_contract(
                target_id="T001",
                reference_sequence_inventory=t1_orig[
                    "reference_sequence_inventory"
                ],
                candidate_sequence_inventory=t1_orig[
                    "candidate_sequence_inventory"
                ],
                symmetric_mapping_and_headline_contract=t1_orig[
                    "symmetric_mapping_and_headline_contract"
                ],
                bsa_pisa_population_and_arithmetic_contract=t1_orig[
                    "bsa_pisa_population_and_arithmetic_contract"
                ],
                reference_model_bytes=t1_pdb_bytes,
                candidate_model_bytes=t1_pdb_bytes,
                stage2_readout_contract=valid_stage2_readout,
                require_byte_verified_completeness=True,
                require_matched_bsa_pisa_population=True,
                require_complete_mapping_coverage=True,
            )
            bound_ver = verify_t16_interface_and_assembly_evaluator_contract(
                bound_unified,
                reference_model_bytes=t1_pdb_bytes,
                candidate_model_bytes=t1_pdb_bytes,
                stage2_readout_contract=None,
                require_byte_verified_completeness=True,
                require_matched_bsa_pisa_population=True,
                require_complete_mapping_coverage=True,
            )
            self.assertIsNotNone(bound_unified["stage2_readout_contract"])
            self.assertIsNotNone(
                bound_unified["stage2_readout_contract_sha256"]
            )
            self.assertIs(bound_ver["stage2_readout_contract_bound"], True)

            bound_t16_doc = copy.deepcopy(orig_t16_doc)
            bound_t16_doc["t16_by_target_id"]["T001"]["unified_contract"] = (
                bound_unified
            )
            bound_t16_doc["t16_by_target_id"]["T001"][
                "verification_receipt"
            ] = bound_ver
            bound_summary_doc = copy.deepcopy(orig_summary_doc)
            bound_summary_doc["t16_unified_contract_sha256_by_target"][
                "T001"
            ] = bound_unified["contract_receipt_sha256"]
            b_map = copy.deepcopy(rec_by_path)
            self._write_updated_carrier(
                bdir,
                b_map,
                "private/evaluators/t16_interface_contracts_by_target.json",
                bound_t16_doc,
                self_sha_key="t16_interface_contracts_by_target_sha256",
            )
            self._write_updated_carrier(
                bdir,
                b_map,
                "private/evaluators/evaluators_summary_receipt.json",
                bound_summary_doc,
                self_sha_key="evaluators_assembly_sha256",
            )
            with self.assertRaisesRegex(
                ValueError,
                r"t16\.T001 must keep stage2_readout_contract unbound \(None\) and stage2_readout_contract_bound=False",
            ):
                _verify_retained_evaluator_inputs(bdir, b_map)

            # Full verify_stage3_bundle separately rejects resealed bundle_manifest.json bytes first in sorted expected-byte comparison
            with self.assertRaisesRegex(
                ValueError,
                r"Stage 3 bundle file bundle_manifest\.json bytes are stale or modified",
            ):
                verify_stage3_bundle(bdir, repo_root=REPO_ROOT)


class TestReadonlyCheckerInventoryAndSymlinkImmutability(unittest.TestCase):
    """Focused fixture tests for --check read-only inventory, hash/mtime immutability, and symlink refusal (#1648)."""

    @staticmethod
    def _snapshot_tree_lstat(root: Path) -> dict[str, Any]:
        """Capture a non-symlink-following lstat + SHA-256 snapshot of a path tree."""
        try:
            root_st = os.lstat(root)
        except FileNotFoundError:
            return {"__exists__": False}

        snapshot: dict[str, Any] = {}

        def _record_node(rel_key: str, entry_path: Path, st: os.stat_result) -> None:
            mode = int(st.st_mode)
            node: dict[str, Any] = {
                "mode": mode,
                "ino": int(st.st_ino),
                "size": int(st.st_size),
                "mtime_ns": int(st.st_mtime_ns),
                "ctime_ns": int(st.st_ctime_ns),
            }
            if stat.S_ISLNK(mode):
                node["kind"] = "symlink"
                node["link_target"] = os.readlink(entry_path)
                snapshot[rel_key] = node
                return
            if stat.S_ISDIR(mode):
                node["kind"] = "dir"
                snapshot[rel_key] = node
                for child in sorted(os.scandir(entry_path), key=lambda e: e.name):
                    child_rel = (
                        child.name if rel_key == "." else f"{rel_key}/{child.name}"
                    )
                    child_st = child.stat(follow_symlinks=False)
                    _record_node(child_rel, Path(child.path), child_st)
                return
            if stat.S_ISREG(mode):
                node["kind"] = "file"
                node["sha256"] = sha256_bytes(entry_path.read_bytes(), allow_empty=True)
                snapshot[rel_key] = node
                return
            node["kind"] = f"other:{stat.S_IFMT(mode)}"
            snapshot[rel_key] = node

        _record_node(".", root, root_st)
        return snapshot

    def test_01_readonly_check_preserves_inventory_hashes_and_metadata_on_success_and_failures(
        self,
    ) -> None:
        """Verify --check and verify_stage3_bundle never mutate files, hashes, or metadata on pass or fail."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            out_dir = tmp_path / "stage3_bundle"
            write_summary = write_stage3_bundle(out_dir, repo_root=REPO_ROOT)
            self.assertEqual(
                write_summary["summary_counts"][
                    "total_bundle_files_including_manifest"
                ],
                131,
            )

            # 1A. Passing check preserves every file, directory, SHA-256, size, mode, ino, mtime_ns, and ctime_ns.
            before_pass = self._snapshot_tree_lstat(out_dir)
            file_nodes = [
                k for k, v in before_pass.items() if v.get("kind") == "file"
            ]
            self.assertEqual(len(file_nodes), 131)

            checked = verify_stage3_bundle(out_dir, repo_root=REPO_ROOT)
            self.assertEqual(
                checked["summary_counts"][
                    "total_bundle_files_including_manifest"
                ],
                131,
            )
            self.assertEqual(
                checked["summary_counts"][
                    "total_bundle_files_including_manifest"
                ],
                len(file_nodes),
            )
            self.assertEqual(self._snapshot_tree_lstat(out_dir), before_pass)

            rc = main(["--output-dir", str(out_dir), "--check"])
            self.assertEqual(rc, 0)
            self.assertEqual(self._snapshot_tree_lstat(out_dir), before_pass)

            # 1B. Non-existent bundle directory is rejected without creating directories or files.
            missing_dir = tmp_path / "missing_bundle"
            self.assertEqual(
                self._snapshot_tree_lstat(missing_dir), {"__exists__": False}
            )
            for fn in (
                lambda: verify_stage3_bundle(missing_dir, repo_root=REPO_ROOT),
                lambda: main(["--output-dir", str(missing_dir), "--check"]),
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    r"Stage 3 bundle directory does not exist",
                ):
                    fn()
                self.assertEqual(
                    self._snapshot_tree_lstat(missing_dir), {"__exists__": False}
                )

            # 1C. Unexpected extra regular file is rejected without deleting or modifying any file.
            extra_file = out_dir / "private/human/unexpected_extra.json"
            extra_file.write_bytes(b'{"unexpected":true}\n')
            before_extra_file = self._snapshot_tree_lstat(out_dir)
            for fn in (
                lambda: verify_stage3_bundle(out_dir, repo_root=REPO_ROOT),
                lambda: main(["--output-dir", str(out_dir), "--check"]),
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    r"unexpected extra files.*private/human/unexpected_extra\.json",
                ):
                    fn()
                self.assertEqual(self._snapshot_tree_lstat(out_dir), before_extra_file)
            extra_file.unlink()

            # 1D. Unexpected extra directory is rejected without removing or mutating the tree.
            extra_dir = out_dir / "public_packets/unexpected_subdir"
            extra_dir.mkdir()
            before_extra_dir = self._snapshot_tree_lstat(out_dir)
            for fn in (
                lambda: verify_stage3_bundle(out_dir, repo_root=REPO_ROOT),
                lambda: main(["--output-dir", str(out_dir), "--check"]),
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    r"unexpected extra directories.*public_packets/unexpected_subdir",
                ):
                    fn()
                self.assertEqual(self._snapshot_tree_lstat(out_dir), before_extra_dir)
            extra_dir.rmdir()

            # 1E. Missing required file is rejected without recreating the missing file or touching remaining files.
            ledger_rel = "private/human/session_coverage_ledger.json"
            ledger_path = out_dir / ledger_rel
            saved_ledger_bytes = ledger_path.read_bytes()
            ledger_path.unlink()
            before_missing_file = self._snapshot_tree_lstat(out_dir)
            for fn in (
                lambda: verify_stage3_bundle(out_dir, repo_root=REPO_ROOT),
                lambda: main(["--output-dir", str(out_dir), "--check"]),
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    r"missing required files.*private/human/session_coverage_ledger\.json",
                ):
                    fn()
                self.assertEqual(
                    self._snapshot_tree_lstat(out_dir), before_missing_file
                )
            ledger_path.write_bytes(saved_ledger_bytes)

            # 1F. Tampered/corrupt file content is rejected without repairing or overwriting the file.
            ledger_path.write_bytes(saved_ledger_bytes[:-1] + b" \n")
            before_corrupt = self._snapshot_tree_lstat(out_dir)
            for fn in (
                lambda: verify_stage3_bundle(out_dir, repo_root=REPO_ROOT),
                lambda: main(["--output-dir", str(out_dir), "--check"]),
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    r"on-disk SHA-256/size .* disagrees with bundle_manifest\.json",
                ):
                    fn()
                self.assertEqual(self._snapshot_tree_lstat(out_dir), before_corrupt)
            ledger_path.write_bytes(saved_ledger_bytes)

            # 1G. Governance flag promotion and stale source_pins in bundle_manifest.json are rejected read-only.
            manifest_path = out_dir / BUNDLE_MANIFEST_FILENAME
            orig_manifest_bytes = manifest_path.read_bytes()
            orig_manifest_doc = json.loads(orig_manifest_bytes.decode("utf-8"))

            promoted_doc = copy.deepcopy(orig_manifest_doc)
            promoted_doc["development_frozen"] = True
            manifest_path.write_bytes(canonical_json_bytes(promoted_doc))
            before_gov = self._snapshot_tree_lstat(out_dir)
            for fn in (
                lambda: verify_stage3_bundle(out_dir, repo_root=REPO_ROOT),
                lambda: main(["--output-dir", str(out_dir), "--check"]),
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    r"bundle_manifest\.json cannot assert development_frozen=True",
                ):
                    fn()
                self.assertEqual(self._snapshot_tree_lstat(out_dir), before_gov)

            stale_pins_doc = copy.deepcopy(orig_manifest_doc)
            stale_pins_doc["source_pins"]["approved_policy_note"]["sha256"] = (
                "0" * 64
            )
            stale_pins_doc["manifest_sha256"] = canonical_json_sha256(
                {
                    k: v
                    for k, v in stale_pins_doc.items()
                    if k != "manifest_sha256"
                }
            )
            manifest_path.write_bytes(canonical_json_bytes(stale_pins_doc))
            before_stale = self._snapshot_tree_lstat(out_dir)
            for fn in (
                lambda: verify_stage3_bundle(out_dir, repo_root=REPO_ROOT),
                lambda: main(["--output-dir", str(out_dir), "--check"]),
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    r"source_pins are stale or do not match current repository sources",
                ):
                    fn()
                self.assertEqual(self._snapshot_tree_lstat(out_dir), before_stale)

            manifest_path.write_bytes(orig_manifest_bytes)
            self.assertEqual(
                verify_stage3_bundle(out_dir, repo_root=REPO_ROOT)[
                    "summary_counts"
                ]["total_bundle_files_including_manifest"],
                131,
            )

    def test_02_live_and_dangling_nested_file_and_directory_symlinks_refused_without_target_mutation(
        self,
    ) -> None:
        """Verify live/dangling file/directory symlinks are refused by check and write without mutating targets."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            out_dir = tmp_path / "stage3_bundle"
            write_stage3_bundle(out_dir, repo_root=REPO_ROOT)

            sentinel_root = tmp_path / "owned_sentinels"
            sentinel_root.mkdir()
            sentinel_file = sentinel_root / "sentinel_payload.json"
            sentinel_file.write_bytes(
                b'{"sentinel":"immutable_target_file","count":1}\n'
            )
            sentinel_subdir = sentinel_root / "sentinel_subdir"
            sentinel_subdir.mkdir()
            sentinel_subfile = sentinel_subdir / "nested_sentinel.txt"
            sentinel_subfile.write_bytes(b"immutable_target_dir_file\n")
            dangling_target = sentinel_root / "nonexistent_dangling_target.json"

            def _assert_check_and_write_refuse_without_mutating(
                bundle_dir: Path,
                expected_check_regex: str,
                *,
                expected_write_regex: str | None = None,
            ) -> None:
                write_rx = (
                    expected_check_regex
                    if expected_write_regex is None
                    else expected_write_regex
                )
                before_bundle = self._snapshot_tree_lstat(bundle_dir)
                before_sentinel = self._snapshot_tree_lstat(sentinel_root)
                for fn, rx in (
                    (
                        lambda: verify_stage3_bundle(
                            bundle_dir, repo_root=REPO_ROOT
                        ),
                        expected_check_regex,
                    ),
                    (
                        lambda: main(
                            ["--output-dir", str(bundle_dir), "--check"]
                        ),
                        expected_check_regex,
                    ),
                    (
                        lambda: write_stage3_bundle(
                            bundle_dir, repo_root=REPO_ROOT
                        ),
                        write_rx,
                    ),
                ):
                    with self.assertRaisesRegex(ValueError, rx):
                        fn()
                    self.assertEqual(
                        self._snapshot_tree_lstat(bundle_dir), before_bundle
                    )
                    self.assertEqual(
                        self._snapshot_tree_lstat(sentinel_root), before_sentinel
                    )
                    self.assertFalse(
                        dangling_target.exists() or dangling_target.is_symlink()
                    )

            # 2A. Live nested extra file symlink inside an expected subdirectory.
            extra_file_link = out_dir / "private/human/live_extra_file_link.json"
            extra_file_link.symlink_to(sentinel_file)
            _assert_check_and_write_refuse_without_mutating(
                out_dir,
                rf"Refusing symlink or dangling symlink in Stage 3 bundle tree: {re.escape(str(extra_file_link))}",
            )
            extra_file_link.unlink()

            # 2B. Live nested governed file symlink replacing an expected bundle file.
            governed_file = out_dir / "private/human/session_coverage_ledger.json"
            saved_governed_bytes = governed_file.read_bytes()
            governed_file.unlink()
            governed_file.symlink_to(sentinel_file)
            _assert_check_and_write_refuse_without_mutating(
                out_dir,
                rf"Refusing symlink or dangling symlink in Stage 3 bundle tree: {re.escape(str(governed_file))}",
            )
            governed_file.unlink()
            governed_file.write_bytes(saved_governed_bytes)

            # 2C. Live nested extra directory symlink inside an expected subdirectory.
            extra_dir_link = out_dir / "private/live_extra_dir_link"
            extra_dir_link.symlink_to(sentinel_subdir)
            _assert_check_and_write_refuse_without_mutating(
                out_dir,
                rf"Refusing symlink or dangling symlink in Stage 3 bundle tree: {re.escape(str(extra_dir_link))}",
            )
            extra_dir_link.unlink()

            # 2D. Live nested governed directory symlink replacing an expected bundle subdirectory.
            governed_dir = out_dir / "private/evaluators/t16_models"
            saved_t16_models = tmp_path / "saved_t16_models"
            governed_dir.rename(saved_t16_models)
            governed_dir.symlink_to(sentinel_subdir)
            _assert_check_and_write_refuse_without_mutating(
                out_dir,
                rf"Refusing symlink or dangling symlink in Stage 3 bundle tree: {re.escape(str(governed_dir))}",
            )
            governed_dir.unlink()
            saved_t16_models.rename(governed_dir)

            # 2E. Dangling nested extra symlink and dangling nested governed file symlink.
            dangling_extra_link = out_dir / "private/human/dangling_extra_link.json"
            dangling_extra_link.symlink_to(dangling_target)
            _assert_check_and_write_refuse_without_mutating(
                out_dir,
                rf"Refusing symlink or dangling symlink in Stage 3 bundle tree: {re.escape(str(dangling_extra_link))}",
            )
            dangling_extra_link.unlink()

            governed_file.unlink()
            governed_file.symlink_to(dangling_target)
            _assert_check_and_write_refuse_without_mutating(
                out_dir,
                rf"Refusing symlink or dangling symlink in Stage 3 bundle tree: {re.escape(str(governed_file))}",
            )
            governed_file.unlink()
            governed_file.write_bytes(saved_governed_bytes)

            # 2F. Symlinked bundle root and symlinked parent directory pointing to owned sentinel directory.
            sym_root = tmp_path / "symlink_bundle_root"
            sym_root.symlink_to(sentinel_subdir)
            _assert_check_and_write_refuse_without_mutating(
                sym_root,
                rf"Stage 3 bundle path must be a regular non-symlink directory: {re.escape(str(sym_root))}",
                expected_write_regex=(
                    rf"Refusing to write Stage 3 bundle to symlinked directory: {re.escape(str(sym_root))}"
                ),
            )
            sym_root.unlink()

            owned_child_dir = sentinel_subdir / "child_bundle"
            owned_child_dir.mkdir()
            sym_parent = tmp_path / "symlink_parent"
            sym_parent.symlink_to(sentinel_subdir)
            bundle_under_sym_parent = sym_parent / "child_bundle"
            before_sentinel_parent = self._snapshot_tree_lstat(sentinel_root)
            before_sym_parent = self._snapshot_tree_lstat(sym_parent)
            check_parent_rx = (
                rf"Stage 3 bundle path traverses symlinked parent directory: {re.escape(str(sym_parent))}"
            )
            write_parent_rx = (
                rf"Refusing to write Stage 3 bundle under symlinked parent directory: {re.escape(str(sym_parent))}"
            )
            for fn, rx in (
                (
                    lambda: verify_stage3_bundle(
                        bundle_under_sym_parent, repo_root=REPO_ROOT
                    ),
                    check_parent_rx,
                ),
                (
                    lambda: main(
                        ["--output-dir", str(bundle_under_sym_parent), "--check"]
                    ),
                    check_parent_rx,
                ),
                (
                    lambda: write_stage3_bundle(
                        bundle_under_sym_parent, repo_root=REPO_ROOT
                    ),
                    write_parent_rx,
                ),
            ):
                with self.assertRaisesRegex(ValueError, rx):
                    fn()
                self.assertEqual(
                    self._snapshot_tree_lstat(sentinel_root), before_sentinel_parent
                )
                self.assertEqual(
                    self._snapshot_tree_lstat(sym_parent), before_sym_parent
                )
            sym_parent.unlink()
            owned_child_dir.rmdir()

            # Restored bundle still passes full verification cleanly.
            self.assertEqual(
                verify_stage3_bundle(out_dir, repo_root=REPO_ROOT)[
                    "summary_counts"
                ]["total_bundle_files_including_manifest"],
                131,
            )


if __name__ == "__main__":
    unittest.main()
