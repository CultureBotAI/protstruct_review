#!/usr/bin/env python3
"""Hermetic unit tests for Stage 3 local intake and cohort quota contracts."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest
from typing import Any
import zipfile

import gemmi

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from phenix_stage3_contracts import (  # noqa: E402
    COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
    REGISTRATION_STATUS,
    REPO_ROOT,
    canonical_json_bytes,
    canonical_json_sha256,
)
from phenix_stage3_intake import (  # noqa: E402
    CANDIDATE_RECEIPT_SCHEMA,
    COHORT_QUOTA_RECEIPT_SCHEMA,
    DEV_EXCLUSIONS_RECEIPT_SCHEMA,
    audit_candidate,
    load_development_exclusions,
    validate_cohort_quotas,
)


def _pad80(card: str) -> bytes:
    encoded = card.encode("ascii")
    if len(encoded) > 80:
        raise ValueError(f"MTZ header card exceeds 80 bytes: {card!r}")
    return encoded.ljust(80, b" ")


def build_synthetic_mtz_bytes(
    *,
    free_rows: int = 60,
    work_rows: int = 1040,
    zero_f_work_rows: int = 2,
    negative_f_work_rows: int = 2,
    unusable_nan_rows: int = 0,
    f_label: str = "FOBS",
    sigf_label: str = "SIGFOBS",
    free_label: str = "R-free-flags",
    f_type: str = "F",
    sigf_type: str = "Q",
    free_type: str = "I",
    f_dataset: str | None = "1",
    sigf_dataset: str | None = "1",
    free_dataset: str | None = "1",
    free_flag_value: float = 0.0,
    work_flag_value: float = 1.0,
    extra_columns: list[tuple[str, str, str | None]] | None = None,
    nbatches: int = 0,
    extra_header_cards: list[str] | None = None,
    custom_rows: list[tuple[float, ...]] | None = None,
    seed_offset: int = 0,
) -> bytes:
    """Build a synthetic little-endian IEEE 754 binary MTZ file for hermetic testing."""
    col_defs: list[tuple[str, str, str | None]] = [
        ("H", "H", "0"),
        ("K", "H", "0"),
        ("L", "H", "0"),
        (f_label, f_type, f_dataset),
        (sigf_label, sigf_type, sigf_dataset),
        (free_label, free_type, free_dataset),
    ]
    if extra_columns:
        col_defs.extend(extra_columns)

    rows: list[tuple[float, ...]] = []
    if custom_rows is not None:
        rows.extend(custom_rows)
    else:
        if zero_f_work_rows + negative_f_work_rows > work_rows:
            raise ValueError("zero_f_work_rows + negative_f_work_rows exceeds work_rows.")
        idx = 0
        for i in range(free_rows):
            idx += 1
            h = float((idx % 19) + 1)
            k = float(((idx // 19) % 19) + 1)
            l_val = float((idx // (19 * 19)) + 1 + seed_offset)
            f_val = 25.0 + float(i % 17)
            sigf_val = 1.25
            base = [h, k, l_val, f_val, sigf_val, float(free_flag_value)]
            if extra_columns:
                base.extend([1.0] * len(extra_columns))
            rows.append(tuple(base))

        for j in range(work_rows):
            idx += 1
            h = float((idx % 19) + 1)
            k = float(((idx // 19) % 19) + 1)
            l_val = float((idx // (19 * 19)) + 1 + seed_offset)
            if j < zero_f_work_rows:
                f_val = 0.0
            elif j < zero_f_work_rows + negative_f_work_rows:
                f_val = -1.75 - float(j)
            else:
                f_val = 40.0 + float(j % 23)
            sigf_val = 1.5
            base = [h, k, l_val, f_val, sigf_val, float(work_flag_value)]
            if extra_columns:
                base.extend([1.0] * len(extra_columns))
            rows.append(tuple(base))

        for u in range(unusable_nan_rows):
            idx += 1
            h = float((idx % 19) + 1)
            k = float(((idx // 19) % 19) + 1)
            l_val = float((idx // (19 * 19)) + 1 + seed_offset)
            base = [h, k, l_val, float("nan"), 0.0, 99.0]
            if extra_columns:
                base.extend([1.0] * len(extra_columns))
            rows.append(tuple(base))

    ncol = len(col_defs)
    nref = len(rows)
    header_offset_floats = 20 + ncol * nref

    out = bytearray(80)
    out[0:4] = b"MTZ "
    struct.pack_into("<I", out, 4, header_offset_floats + 1)
    out[8:12] = bytes([0x44, 0x41, 0x00, 0x00])

    for row in rows:
        if len(row) != ncol:
            raise ValueError(f"Row length {len(row)} != ncol {ncol}.")
        out.extend(struct.pack(f"<{ncol}f", *row))

    cell = "10 20 30 90 90 90"
    cards: list[str] = [
        f"NCOL {ncol} {nref} {nbatches}",
        "VALM NAN",
    ]
    declared_datasets: list[int] = []
    for label, ctype, dset in col_defs:
        ds_token = "0" if dset is None else str(dset)
        cards.append(f"COLUMN {label} {ctype} 0.0 100.0 {ds_token}")
        ds_int = int(ds_token)
        if ds_int not in declared_datasets:
            declared_datasets.append(ds_int)
    cards.extend(
        [
            f"CELL {cell}",
            "SYMINF 1 1 P 1 'P1' 1",
            "SYMM X,Y,Z",
            "RESO 0.001 0.16",
            f"NDIF {len(declared_datasets)}",
        ]
    )
    for ds_int in declared_datasets:
        cards.append(f"DATASET {ds_int} synthetic_{ds_int}")
        cards.append(f"DCELL {ds_int} {cell}")
    if extra_header_cards:
        cards.extend(extra_header_cards)
    cards.append("END")

    for card in cards:
        out.extend(_pad80(card))
    return bytes(out)


def build_synthetic_model_bytes(accession: str = "1ABC", *, variant: int = 0) -> bytes:
    """Build synthetic PDB coordinate bytes marked clearly as synthetic test input."""
    text = (
        f"REMARK 999 SYNTHETIC STAGE3 TEST MODEL FOR {accession} VARIANT {variant}\n"
        f"ATOM      1  N   ALA A   1      10.000  11.000  12.000  1.00 18.00           N\n"
        f"ATOM      2  CA  ALA A   1      11.458  11.000  12.000  1.00 18.50           C\n"
        f"ATOM      3  C   ALA A   1      12.009  12.420  12.000  1.00 19.00           C\n"
        f"ATOM      4  O   ALA A   1      11.251  13.390  12.000  1.00 19.50           O\n"
        f"END\n"
    )
    return text.encode("utf-8")


def build_synthetic_ligand_cif_bytes(comp_id: str = "ATP", *, variant: int = 0) -> bytes:
    """Build synthetic chemical restraint CIF bytes (without _atom_site coordinate records)."""
    text = (
        f"data_comp_{comp_id}\n"
        f"# synthetic restraint fixture variant {variant}\n"
        f"_chem_comp.id {comp_id}\n"
        f"_chem_comp_atom.comp_id {comp_id}\n"
        f"_chem_comp_bond.comp_id {comp_id}\n"
    )
    return text.encode("utf-8")


def build_synthetic_metadata_dict(
    *,
    accession: str = "1ABC",
    target_id: str = "target_1abc",
    archive_source: str = "wwPDB",
    experimental_method: str = "X-RAY DIFFRACTION",
    diffraction_dataset_count: Any = 1,
    overall_completeness_percent: Any = 98.5,
    d_min: Any = 1.85,
    classification_status: str = "resolved",
    has_standard_polymer_chains: Any = True,
    ca_only: Any = False,
    unk_only: Any = False,
    polymer_chain_ids: list[str] | None = None,
    is_holo_or_metalloprotein: Any = True,
    holo_category: str = "holo",
    bound_component_ids: list[str] | None = None,
    evidence_summary: str = "Synthetic active-site ATP ligand bound in chain A.",
    deposited_r_free: Any = 0.212,
    refmac_r_free: Any = None,
    synthetic_fixture: Any = True,
) -> dict[str, Any]:
    if polymer_chain_ids is None:
        polymer_chain_ids = ["A"]
    if bound_component_ids is None:
        bound_component_ids = ["ATP"] if is_holo_or_metalloprotein is True else []
        if is_holo_or_metalloprotein is False and holo_category == "holo":
            holo_category = "apo"
    return {
        "accession": accession,
        "target_id": target_id,
        "archive_source": archive_source,
        "experimental_method": experimental_method,
        "diffraction_dataset_count": diffraction_dataset_count,
        "overall_completeness_percent": overall_completeness_percent,
        "d_min": d_min,
        "polymer_evidence": {
            "classification_status": classification_status,
            "has_standard_polymer_chains": has_standard_polymer_chains,
            "ca_only": ca_only,
            "unk_only": unk_only,
            "polymer_chain_ids": polymer_chain_ids,
        },
        "holo_metal_classification": {
            "is_holo_or_metalloprotein": is_holo_or_metalloprotein,
            "category": holo_category,
            "bound_component_ids": bound_component_ids,
            "evidence_summary": evidence_summary,
        },
        "deposited_r_free": deposited_r_free,
        "refmac_r_free": refmac_r_free,
        "synthetic_fixture": synthetic_fixture,
    }


def default_mtz_selectors() -> dict[str, Any]:
    return {
        "f_label": "FOBS",
        "sigf_label": "SIGFOBS",
        "free_flag_label": "R-free-flags",
        "valid_flag_set": [0, 1],
        "test_flag_value": 0,
    }


class TestPhenixStage3Intake(unittest.TestCase):
    """Comprehensive hermetic test suite for Stage 3 local intake contracts."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.dev_exclusions = load_development_exclusions()

    def _assert_result_free_invariants(self, receipt: dict[str, Any]) -> None:
        self.assertEqual(receipt["registration_status"], REGISTRATION_STATUS)
        self.assertIs(receipt["held_out_enrolled"], False)
        self.assertIs(receipt["frozen_result_free"], False)
        self.assertIs(receipt["execution_authorized"], False)
        self.assertIs(receipt["outcomes_included"], False)
        self.assertIsNone(receipt["selected_identifier"])
        self.assertIs(receipt["sequence_fold_dedup_verified"], False)

    def test_load_development_exclusions_verifies_committed_manifest(self) -> None:
        exc = load_development_exclusions()
        self._assert_result_free_invariants(exc)
        self.assertEqual(exc["schema"], DEV_EXCLUSIONS_RECEIPT_SCHEMA)
        self.assertEqual(
            exc["manifest_sha256"], COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256
        )
        self.assertEqual(len(exc["excluded_accessions"]), 23)
        self.assertIn("1SAR", exc["excluded_accessions"])
        self.assertEqual(
            exc["counts"]["round2_negative_control_accessions"], 22
        )
        self.assertEqual(exc["counts"]["separate_1sar_accessions"], 1)
        self.assertEqual(exc["counts"]["total_excluded_accessions"], 23)
        self.assertEqual(exc["counts"]["onesar_retained_subject_count"], 6)
        self.assertEqual(
            exc["source_roles"]["round2_verification_mode"], "source_attested"
        )
        self.assertIs(
            exc["source_roles"]["round2_sequence_fold_dedup_evidence_present"],
            False,
        )
        self.assertEqual(
            exc["source_roles"]["round2_cif_hash_role"],
            "deposited_structural_mmcif_not_ligand_restraint_cif",
        )
        self.assertEqual(
            exc["source_roles"]["onesar_verification_mode"],
            "locally_byte_verified",
        )
        self.assertEqual(len(exc["round2_structural_mmcif_sha256s"]), 22)
        self.assertEqual(len(exc["onesar_model_sha256s"]), 5)
        self.assertEqual(
            exc["onesar_mtz_sha256s"],
            ["f36d5fe685a3e524e8809d17d19ce12073acdf339eba2cfd3b0347a818850ab2"],
        )
        self.assertEqual(
            exc["artifact_hash_index"][
                "f36d5fe685a3e524e8809d17d19ce12073acdf339eba2cfd3b0347a818850ab2"
            ]["artifact_role"],
            "1sar_original_input_reflection_mtz",
        )
        self.assertEqual(
            exc["artifact_hash_index"][
                "6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4"
            ]["artifact_role"],
            "1sar_principal_starting_model",
        )

        # Accept valid bound receipt and return verified content
        reverified = load_development_exclusions(exc)
        self.assertEqual(reverified, exc)

        # Reject tampered bound receipt without recomputing receipt digest
        tampered = copy.deepcopy(exc)
        tampered["excluded_accessions"] = tampered["excluded_accessions"][:-1]
        with self.assertRaisesRegex(ValueError, "Stale or tampered"):
            load_development_exclusions(tampered)

        # Reject caller-rehashed receipts with mutated excluded_accessions (#1419)
        rehashed_acc = copy.deepcopy(exc)
        rehashed_acc["excluded_accessions"][-1] = "9ZZZ"
        rehashed_acc["bound_exclusions_receipt_sha256"] = canonical_json_sha256(
            {
                k: v
                for k, v in rehashed_acc.items()
                if k != "bound_exclusions_receipt_sha256"
            }
        )
        with self.assertRaisesRegex(
            ValueError,
            "Forged or modified dev_exclusions receipt field 'excluded_accessions'",
        ):
            load_development_exclusions(rehashed_acc)

        # Reject caller-rehashed receipts with mutated artifact_hash_index / hash lists (#1419)
        rehashed_index = copy.deepcopy(exc)
        rehashed_index["artifact_hash_index"].pop(
            "6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4"
        )
        rehashed_index["onesar_model_sha256s"] = [
            h
            for h in rehashed_index["onesar_model_sha256s"]
            if h != "6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4"
        ]
        rehashed_index["counts"]["total_indexed_exclusion_hashes"] -= 1
        rehashed_index["bound_exclusions_receipt_sha256"] = canonical_json_sha256(
            {
                k: v
                for k, v in rehashed_index.items()
                if k != "bound_exclusions_receipt_sha256"
            }
        )
        with self.assertRaisesRegex(
            ValueError,
            "Forged or modified dev_exclusions receipt field",
        ):
            load_development_exclusions(rehashed_index)

        # Reject caller-rehashed receipts with mutated source_roles (#1419)
        rehashed_roles = copy.deepcopy(exc)
        rehashed_roles["source_roles"]["round2_verification_mode"] = (
            "locally_byte_verified"
        )
        rehashed_roles["bound_exclusions_receipt_sha256"] = canonical_json_sha256(
            {
                k: v
                for k, v in rehashed_roles.items()
                if k != "bound_exclusions_receipt_sha256"
            }
        )
        with self.assertRaisesRegex(
            ValueError,
            "Forged or modified dev_exclusions receipt field 'source_roles'",
        ):
            load_development_exclusions(rehashed_roles)

        # Fabricated transport provenance (source_kind='supplied_bytes', raw_file_sha256='0'*64)
        # on an otherwise valid receipt must not be copied onto the re-verified receipt;
        # receipt re-verification returns the freshly rebuilt committed-file receipt (#1419)
        fabricated_transport = copy.deepcopy(exc)
        fabricated_transport["source_kind"] = "supplied_bytes"
        fabricated_transport["raw_file_sha256"] = "0" * 64
        fabricated_transport["bound_exclusions_receipt_sha256"] = (
            canonical_json_sha256(
                {
                    k: v
                    for k, v in fabricated_transport.items()
                    if k != "bound_exclusions_receipt_sha256"
                }
            )
        )
        reverified_transport = load_development_exclusions(fabricated_transport)
        self.assertEqual(reverified_transport, exc)
        self.assertEqual(
            reverified_transport["source_kind"], "committed_repo_file"
        )
        self.assertEqual(
            reverified_transport["raw_file_sha256"], exc["raw_file_sha256"]
        )
        self.assertNotEqual(reverified_transport["raw_file_sha256"], "0" * 64)

        # Direct loading of actual manifest bytes still reports measured transport hash
        committed_manifest_bytes = (
            REPO_ROOT
            / "ref/research/data/phenix_stage2_2026-11-16/dev_exclusions.json"
        ).read_bytes()
        direct_bytes_exc = load_development_exclusions(committed_manifest_bytes)
        self.assertEqual(direct_bytes_exc["source_kind"], "supplied_bytes")
        self.assertEqual(
            direct_bytes_exc["raw_file_sha256"],
            hashlib.sha256(committed_manifest_bytes).hexdigest(),
        )

        with self.assertRaisesRegex(ValueError, "does not match expected pinned"):
            load_development_exclusions(
                expected_manifest_sha256="0" * 64,
            )

    def test_positive_candidate_audit_and_immutability(self) -> None:
        model_bytes = build_synthetic_model_bytes("1ABC", variant=1)
        mtz_bytes = build_synthetic_mtz_bytes(
            free_rows=60,
            work_rows=1040,
            zero_f_work_rows=3,
            negative_f_work_rows=2,
            unusable_nan_rows=5,
        )
        cif_bytes = build_synthetic_ligand_cif_bytes("ATP", variant=1)
        meta_dict = build_synthetic_metadata_dict(
            accession="1abc",
            target_id="target_1abc",
            d_min=1.85,
        )
        meta_bytes = canonical_json_bytes(meta_dict)
        ligand_cifs = [
            {
                "path": "restraints/ATP.cif",
                "bytes": cif_bytes,
                "comp_id": "ATP",
            }
        ]
        selectors = default_mtz_selectors()
        selectors_before = copy.deepcopy(selectors)
        ligand_cifs_before = copy.deepcopy(ligand_cifs)

        receipt1 = audit_candidate(
            target_id="target_1abc",
            accession="1abc",
            model_bytes=model_bytes,
            mtz_bytes=mtz_bytes,
            metadata_bytes=meta_bytes,
            ligand_cifs=ligand_cifs,
            mtz_selectors=selectors,
            dev_exclusions=self.dev_exclusions,
            expected_model_sha256=hashlib.sha256(model_bytes).hexdigest(),
            expected_mtz_sha256=hashlib.sha256(mtz_bytes).hexdigest(),
            expected_metadata_sha256=hashlib.sha256(meta_bytes).hexdigest(),
        )
        receipt2 = audit_candidate(
            target_id="target_1abc",
            accession="1ABC",
            model_bytes=model_bytes,
            mtz_bytes=mtz_bytes,
            metadata_bytes=meta_bytes,
            ligand_cifs=ligand_cifs,
            mtz_selectors=selectors,
            dev_exclusions=self.dev_exclusions,
        )
        self.assertEqual(receipt1, receipt2)
        self.assertEqual(selectors, selectors_before)
        self.assertEqual(ligand_cifs, ligand_cifs_before)

        self._assert_result_free_invariants(receipt1)
        self.assertEqual(receipt1["schema"], CANDIDATE_RECEIPT_SCHEMA)
        self.assertEqual(receipt1["accession"], "1ABC")
        self.assertIs(receipt1["synthetic_fixture"], True)
        self.assertEqual(
            receipt1["metadata_verification_scope"],
            "supplied_metadata_contract_validated_not_archive_verified",
        )
        self.assertEqual(receipt1["resolution_tier"], "T3")
        self.assertEqual(receipt1["mtz_reflection_audit"]["raw_rows"], 1105)
        self.assertEqual(receipt1["mtz_reflection_audit"]["total_rows"], 1105)
        self.assertEqual(receipt1["mtz_reflection_audit"]["eligible_rows"], 1100)
        self.assertEqual(receipt1["mtz_reflection_audit"]["free_rows"], 60)
        self.assertEqual(receipt1["mtz_reflection_audit"]["work_rows"], 1040)
        self.assertEqual(receipt1["mtz_reflection_audit"]["zero_f"], 3)
        self.assertEqual(receipt1["mtz_reflection_audit"]["zero_f_rows"], 3)
        self.assertEqual(receipt1["mtz_reflection_audit"]["negative_f"], 2)
        self.assertEqual(receipt1["mtz_reflection_audit"]["negative_f_rows"], 2)
        self.assertEqual(receipt1["mtz_reflection_audit"]["excluded_nonfinite_f"], 5)
        self.assertEqual(
            receipt1["mtz_reflection_audit"]["observed_rows_with_invalid_flags"], 0
        )
        self.assertEqual(receipt1["mtz_reflection_audit"]["invalid_flag_rows"], 0)
        self.assertEqual(
            receipt1["deposition_r_free"]["applicability"]["deposition_clause"],
            "evaluable",
        )

    def test_reflection_count_and_fraction_threshold_boundaries(self) -> None:
        model_bytes = build_synthetic_model_bytes("2ABC")
        meta_bytes = canonical_json_bytes(
            build_synthetic_metadata_dict(accession="2ABC", target_id="t_2abc")
        )
        selectors = default_mtz_selectors()

        # Exact minimum counts: 50 free, 1000 work (50/1050 = 4.7619% in [4.5%, 10.5%])
        mtz_min_ok = build_synthetic_mtz_bytes(free_rows=50, work_rows=1000)
        res_min = audit_candidate(
            target_id="t_2abc",
            accession="2ABC",
            model_bytes=model_bytes,
            mtz_bytes=mtz_min_ok,
            metadata_bytes=meta_bytes,
            ligand_cifs=(),
            mtz_selectors=selectors,
            dev_exclusions=self.dev_exclusions,
        )
        self.assertEqual(res_min["mtz_reflection_audit"]["free_rows"], 50)
        self.assertEqual(res_min["mtz_reflection_audit"]["work_rows"], 1000)

        # Reject 49 free reflections
        mtz_49_free = build_synthetic_mtz_bytes(free_rows=49, work_rows=1000)
        with self.assertRaisesRegex(ValueError, "requires >= 50"):
            audit_candidate(
                target_id="t_2abc",
                accession="2ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_49_free,
                metadata_bytes=meta_bytes,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # Reject 999 work reflections
        mtz_999_work = build_synthetic_mtz_bytes(free_rows=50, work_rows=999)
        with self.assertRaisesRegex(ValueError, "requires >= 1000"):
            audit_candidate(
                target_id="t_2abc",
                accession="2ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_999_work,
                metadata_bytes=meta_bytes,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # Exact lower fraction boundary: 90 / 2000 == 4.5% (accepted)
        mtz_low_ok = build_synthetic_mtz_bytes(free_rows=90, work_rows=1910)
        res_low = audit_candidate(
            target_id="t_2abc",
            accession="2ABC",
            model_bytes=model_bytes,
            mtz_bytes=mtz_low_ok,
            metadata_bytes=meta_bytes,
            ligand_cifs=(),
            mtz_selectors=selectors,
            dev_exclusions=self.dev_exclusions,
        )
        self.assertEqual(res_low["mtz_reflection_audit"]["free_rows"], 90)
        self.assertEqual(res_low["mtz_reflection_audit"]["eligible_rows"], 2000)

        # Below lower fraction boundary: 89 / 2000 == 4.45% (rejected)
        mtz_low_bad = build_synthetic_mtz_bytes(free_rows=89, work_rows=1911)
        with self.assertRaisesRegex(ValueError, r"outside inclusive U01 bounds \[4\.5%, 10\.5%\]"):
            audit_candidate(
                target_id="t_2abc",
                accession="2ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_low_bad,
                metadata_bytes=meta_bytes,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # Exact upper fraction boundary: 210 / 2000 == 10.5% (accepted)
        mtz_high_ok = build_synthetic_mtz_bytes(free_rows=210, work_rows=1790)
        res_high = audit_candidate(
            target_id="t_2abc",
            accession="2ABC",
            model_bytes=model_bytes,
            mtz_bytes=mtz_high_ok,
            metadata_bytes=meta_bytes,
            ligand_cifs=(),
            mtz_selectors=selectors,
            dev_exclusions=self.dev_exclusions,
        )
        self.assertEqual(res_high["mtz_reflection_audit"]["free_rows"], 210)
        self.assertEqual(res_high["mtz_reflection_audit"]["eligible_rows"], 2000)

        # Above upper fraction boundary: 211 / 2000 == 10.55% (rejected)
        mtz_high_bad = build_synthetic_mtz_bytes(free_rows=211, work_rows=1789)
        with self.assertRaisesRegex(ValueError, r"outside inclusive U01 bounds \[4\.5%, 10\.5%\]"):
            audit_candidate(
                target_id="t_2abc",
                accession="2ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_high_bad,
                metadata_bytes=meta_bytes,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

    def test_all_four_resolution_tier_boundaries(self) -> None:
        model_bytes = build_synthetic_model_bytes("3ABC")
        mtz_bytes = build_synthetic_mtz_bytes()
        selectors = default_mtz_selectors()

        cases = [
            (1.09, "T1"),
            (1.10, "T2"),
            (1.49, "T2"),
            (1.50, "T3"),
            (2.79, "T3"),
            (2.80, "T4"),
            (3.40, "T4"),
        ]
        for d_min, expected_tier in cases:
            with self.subTest(d_min=d_min, expected_tier=expected_tier):
                meta_bytes = canonical_json_bytes(
                    build_synthetic_metadata_dict(
                        accession="3ABC",
                        target_id="t_3abc",
                        d_min=d_min,
                    )
                )
                receipt = audit_candidate(
                    target_id="t_3abc",
                    accession="3ABC",
                    model_bytes=model_bytes,
                    mtz_bytes=mtz_bytes,
                    metadata_bytes=meta_bytes,
                    ligand_cifs=(),
                    mtz_selectors=selectors,
                    dev_exclusions=self.dev_exclusions,
                )
                self.assertEqual(receipt["resolution_tier"], expected_tier)

    def test_flag_dataset_may_differ_from_f_sigf_but_f_sigf_must_match(self) -> None:
        model_bytes = build_synthetic_model_bytes("4ABC")
        meta_bytes = canonical_json_bytes(
            build_synthetic_metadata_dict(accession="4ABC", target_id="t_4abc")
        )
        selectors = default_mtz_selectors()

        # Valid: F and SIGF on dataset 1, FREE flag on dataset 2
        mtz_diff_flag_ds = build_synthetic_mtz_bytes(
            f_dataset="1",
            sigf_dataset="1",
            free_dataset="2",
        )
        receipt = audit_candidate(
            target_id="t_4abc",
            accession="4ABC",
            model_bytes=model_bytes,
            mtz_bytes=mtz_diff_flag_ds,
            metadata_bytes=meta_bytes,
            ligand_cifs=(),
            mtz_selectors=selectors,
            dev_exclusions=self.dev_exclusions,
        )
        self.assertEqual(receipt["mtz_reflection_audit"]["audit_status"], "preserved")

        # Invalid: F on dataset 1, SIGF on dataset 2
        mtz_mismatched_fsigf = build_synthetic_mtz_bytes(
            f_dataset="1",
            sigf_dataset="2",
            free_dataset="1",
        )
        with self.assertRaisesRegex(ValueError, "different dataset associations"):
            audit_candidate(
                target_id="t_4abc",
                accession="4ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_mismatched_fsigf,
                metadata_bytes=meta_bytes,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

    def test_missing_deposited_r_free_retained_as_unevaluable_without_refmac_substitute(
        self,
    ) -> None:
        model_bytes = build_synthetic_model_bytes("5ABC")
        mtz_bytes = build_synthetic_mtz_bytes()
        selectors = default_mtz_selectors()

        meta_bytes = canonical_json_bytes(
            build_synthetic_metadata_dict(
                accession="5ABC",
                target_id="t_5abc",
                deposited_r_free=None,
                refmac_r_free=0.208,
            )
        )
        receipt = audit_candidate(
            target_id="t_5abc",
            accession="5ABC",
            model_bytes=model_bytes,
            mtz_bytes=mtz_bytes,
            metadata_bytes=meta_bytes,
            ligand_cifs=(),
            mtz_selectors=selectors,
            dev_exclusions=self.dev_exclusions,
        )
        dep = receipt["deposition_r_free"]
        self.assertIsNone(dep["deposited_r_free"])
        self.assertEqual(dep["refmac_r_free"], 0.208)
        self.assertEqual(dep["applicability"]["deposited_reference"], "unavailable")
        self.assertEqual(dep["applicability"]["refmac_reference"], "available")
        self.assertEqual(dep["applicability"]["deposition_clause"], "unevaluable")
        self.assertIs(dep["refmac_substituted_for_deposited_r_free"], False)

    def test_mtz_rejections_flags_types_intensity_unmerged_and_hkl(self) -> None:
        model_bytes = build_synthetic_model_bytes("6ABC")
        meta_bytes = canonical_json_bytes(
            build_synthetic_metadata_dict(accession="6ABC", target_id="t_6abc")
        )
        selectors = default_mtz_selectors()

        # 1. Invalid usable flag value (e.g. work_flag_value=2.0 when valid_flag_set=[0, 1])
        mtz_bad_flag = build_synthetic_mtz_bytes(work_flag_value=2.0)
        with self.assertRaisesRegex(ValueError, "invalid flags"):
            audit_candidate(
                target_id="t_6abc",
                accession="6ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bad_flag,
                metadata_bytes=meta_bytes,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # 2. Fractional usable flag value (0.5)
        mtz_frac_flag = build_synthetic_mtz_bytes(free_flag_value=0.5)
        with self.assertRaisesRegex(ValueError, "invalid flags"):
            audit_candidate(
                target_id="t_6abc",
                accession="6ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_frac_flag,
                metadata_bytes=meta_bytes,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # 3. Wrong column types (F with type Q, SIGF with type F, FREE with type R, or intensity J)
        for bad_kwargs, msg in [
            ({"f_type": "Q"}, "F/Q/I types"),
            ({"sigf_type": "F"}, "F/Q/I types"),
            ({"free_type": "R"}, "F/Q/I types"),
            ({"f_type": "J"}, "F/Q/I types"),
        ]:
            with self.subTest(bad_kwargs=bad_kwargs):
                mtz_bad_type = build_synthetic_mtz_bytes(**bad_kwargs)
                with self.assertRaisesRegex(ValueError, msg):
                    audit_candidate(
                        target_id="t_6abc",
                        accession="6ABC",
                        model_bytes=model_bytes,
                        mtz_bytes=mtz_bad_type,
                        metadata_bytes=meta_bytes,
                        ligand_cifs=(),
                        mtz_selectors=selectors,
                        dev_exclusions=self.dev_exclusions,
                    )

        # 4. Unmerged / batch MTZ inputs
        for unmerged_kwargs, expected_msg in [
            ({"nbatches": 2}, "zero batches"),
            ({"extra_columns": [("BATCH", "B", "1")]}, "unmerged"),
            ({"extra_columns": [("M/ISYM", "Y", "1")]}, "unmerged"),
            ({"extra_header_cards": ["BATCH 1"]}, "unmerged"),
        ]:
            with self.subTest(unmerged_kwargs=unmerged_kwargs):
                mtz_unmerged = build_synthetic_mtz_bytes(**unmerged_kwargs)
                with self.assertRaisesRegex(ValueError, expected_msg):
                    audit_candidate(
                        target_id="t_6abc",
                        accession="6ABC",
                        model_bytes=model_bytes,
                        mtz_bytes=mtz_unmerged,
                        metadata_bytes=meta_bytes,
                        ligand_cifs=(),
                        mtz_selectors=selectors,
                        dev_exclusions=self.dev_exclusions,
                    )

        # 5. Duplicate HKL Miller indices
        dup_rows = [
            (1.0, 2.0, 3.0, 20.0, 1.0, 0.0),
            (1.0, 2.0, 3.0, 22.0, 1.0, 1.0),
        ]
        mtz_dup_hkl = build_synthetic_mtz_bytes(custom_rows=dup_rows)
        with self.assertRaisesRegex(ValueError, "duplicate reflection key"):
            audit_candidate(
                target_id="t_6abc",
                accession="6ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_dup_hkl,
                metadata_bytes=meta_bytes,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # 6. Non-integral HKL Miller index
        nonint_rows = [(1.5, 2.0, 3.0, 20.0, 1.0, 0.0)]
        mtz_nonint_hkl = build_synthetic_mtz_bytes(custom_rows=nonint_rows)
        with self.assertRaisesRegex(ValueError, "non-integral reflection index"):
            audit_candidate(
                target_id="t_6abc",
                accession="6ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_nonint_hkl,
                metadata_bytes=meta_bytes,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

    def test_all_23_excluded_accessions_and_alias_hashes_rejected(self) -> None:
        model_bytes = build_synthetic_model_bytes("7ABC")
        mtz_bytes = build_synthetic_mtz_bytes()
        selectors = default_mtz_selectors()

        self.assertEqual(len(self.dev_exclusions["excluded_accessions"]), 23)
        for excluded_acc in self.dev_exclusions["excluded_accessions"]:
            for candidate_acc in (excluded_acc, excluded_acc.lower()):
                with self.subTest(candidate_acc=candidate_acc):
                    meta_bytes = canonical_json_bytes(
                        build_synthetic_metadata_dict(
                            accession=excluded_acc,
                            target_id="target_safe",
                        )
                    )
                    with self.assertRaisesRegex(ValueError, "excluded"):
                        audit_candidate(
                            target_id="target_safe",
                            accession=candidate_acc,
                            model_bytes=model_bytes,
                            mtz_bytes=mtz_bytes,
                            metadata_bytes=meta_bytes,
                            ligand_cifs=(),
                            mtz_selectors=selectors,
                            dev_exclusions=self.dev_exclusions,
                        )

        # Target ID embedding an excluded accession is also rejected
        meta_safe = canonical_json_bytes(
            build_synthetic_metadata_dict(
                accession="7ABC",
                target_id="candidate_1sar_alias",
            )
        )
        with self.assertRaisesRegex(ValueError, "embeds excluded development accession"):
            audit_candidate(
                target_id="candidate_1sar_alias",
                accession="7ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=meta_safe,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # Renamed model/MTZ/ligand CIF matching known exclusion hashes (including Round-2 mmCIF)
        model_sha = hashlib.sha256(model_bytes).hexdigest()
        mtz_sha = hashlib.sha256(mtz_bytes).hexdigest()
        cif_bytes = build_synthetic_ligand_cif_bytes("ZN", variant=9)
        cif_sha = hashlib.sha256(cif_bytes).hexdigest()
        meta_7abc = canonical_json_bytes(
            build_synthetic_metadata_dict(accession="7ABC", target_id="t_7abc")
        )

        # Caller-rehashed dev_exclusions receipts with synthetic hash injections or
        # replaced accessions must be rejected as forged receipts (#1419)
        forged_1sar_removed = copy.deepcopy(self.dev_exclusions)
        forged_1sar_removed["excluded_accessions"][-1] = "9ZZZ"
        forged_1sar_removed["bound_exclusions_receipt_sha256"] = canonical_json_sha256(
            {
                k: v
                for k, v in forged_1sar_removed.items()
                if k != "bound_exclusions_receipt_sha256"
            }
        )
        meta_1sar = canonical_json_bytes(
            build_synthetic_metadata_dict(accession="1SAR", target_id="t_safe")
        )
        with self.assertRaisesRegex(
            ValueError,
            "Forged or modified dev_exclusions receipt field 'excluded_accessions'",
        ):
            audit_candidate(
                target_id="t_safe",
                accession="1SAR",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=meta_1sar,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=forged_1sar_removed,
            )

        aliased_model_exc = copy.deepcopy(self.dev_exclusions)
        aliased_model_exc["artifact_hash_index"][model_sha] = {
            "pdb_id": "1SAR",
            "artifact_role": "1sar_principal_starting_model",
            "verification_mode": "locally_byte_verified",
        }
        without_sha = {
            k: v
            for k, v in aliased_model_exc.items()
            if k != "bound_exclusions_receipt_sha256"
        }
        aliased_model_exc["bound_exclusions_receipt_sha256"] = canonical_json_sha256(
            without_sha
        )
        with self.assertRaisesRegex(
            ValueError,
            "Forged or modified dev_exclusions receipt field 'artifact_hash_index'",
        ):
            audit_candidate(
                target_id="t_7abc",
                accession="7ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=meta_7abc,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=aliased_model_exc,
            )

        aliased_mtz_exc = copy.deepcopy(self.dev_exclusions)
        aliased_mtz_exc["artifact_hash_index"][mtz_sha] = {
            "pdb_id": "4M7G",
            "artifact_role": "round2_mtz",
            "verification_mode": "source_attested",
        }
        without_sha_mtz = {
            k: v
            for k, v in aliased_mtz_exc.items()
            if k != "bound_exclusions_receipt_sha256"
        }
        aliased_mtz_exc["bound_exclusions_receipt_sha256"] = canonical_json_sha256(
            without_sha_mtz
        )
        with self.assertRaisesRegex(
            ValueError,
            "Forged or modified dev_exclusions receipt field 'artifact_hash_index'",
        ):
            audit_candidate(
                target_id="t_7abc",
                accession="7ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=meta_7abc,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=aliased_mtz_exc,
            )

        aliased_mmcif_exc = copy.deepcopy(self.dev_exclusions)
        aliased_mmcif_exc["round2_structural_mmcif_sha256s"].append(cif_sha)
        aliased_mmcif_exc["artifact_hash_index"][cif_sha] = {
            "pdb_id": "4M7G",
            "artifact_role": "round2_structural_mmcif_not_ligand_restraint_cif",
            "verification_mode": "source_attested",
        }
        without_sha_cif = {
            k: v
            for k, v in aliased_mmcif_exc.items()
            if k != "bound_exclusions_receipt_sha256"
        }
        aliased_mmcif_exc["bound_exclusions_receipt_sha256"] = canonical_json_sha256(
            without_sha_cif
        )
        with self.assertRaisesRegex(
            ValueError,
            "Forged or modified dev_exclusions receipt field 'round2_structural_mmcif_sha256s'",
        ):
            audit_candidate(
                target_id="t_7abc",
                accession="7ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=meta_7abc,
                ligand_cifs=[{"path": "restraints/ZN.cif", "bytes": cif_bytes}],
                mtz_selectors=selectors,
                dev_exclusions=aliased_mmcif_exc,
            )

        # Verify real byte-alias rejection against the genuine committed exclusion receipt
        # using retained 1SAR artifacts (read in-memory without extraction or execution)
        onesar_deposited_pdb_bytes = (
            REPO_ROOT / "data/pdb_mtz/1sar_deposited.pdb"
        ).read_bytes()
        archive_path = (
            REPO_ROOT
            / "data/coscientists/openscientist/cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip"
        )
        with zipfile.ZipFile(archive_path, "r") as zf:
            onesar_starting_pdb_bytes = zf.read("data/1sar.pdb")
            onesar_mtz_bytes = zf.read("data/1sar.mtz")

        with self.assertRaisesRegex(
            ValueError,
            "matches excluded artifact.*1sar_principal_starting_model",
        ):
            audit_candidate(
                target_id="t_7abc",
                accession="7ABC",
                model_bytes=onesar_starting_pdb_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=meta_7abc,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        with self.assertRaisesRegex(
            ValueError,
            "matches excluded artifact.*1sar_deposited_reference_only",
        ):
            audit_candidate(
                target_id="t_7abc",
                accession="7ABC",
                model_bytes=onesar_deposited_pdb_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=meta_7abc,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        with self.assertRaisesRegex(
            ValueError,
            "matches excluded artifact.*1sar_original_input_reflection_mtz",
        ):
            audit_candidate(
                target_id="t_7abc",
                accession="7ABC",
                model_bytes=model_bytes,
                mtz_bytes=onesar_mtz_bytes,
                metadata_bytes=meta_7abc,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        with self.assertRaisesRegex(
            ValueError,
            "matches excluded artifact.*1sar_deposited_reference_only",
        ):
            audit_candidate(
                target_id="t_7abc",
                accession="7ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=meta_7abc,
                ligand_cifs=[
                    {
                        "path": "restraints/aliased.cif",
                        "bytes": onesar_deposited_pdb_bytes,
                    }
                ],
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # Also reject raw coordinate mmCIF content (_atom_site.) passed in ligand_cifs
        coord_mmcif_bytes = b"data_7ABC\n_atom_site.group_PDB ATOM\n"
        with self.assertRaisesRegex(
            ValueError, "structural coordinate mmCIFs cannot be supplied as ligand-restraint CIFs"
        ):
            audit_candidate(
                target_id="t_7abc",
                accession="7ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=meta_7abc,
                ligand_cifs=[{"path": "restraints/coord.cif", "bytes": coord_mmcif_bytes}],
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # Reject None or non-portable ligand CIF paths
        with self.assertRaisesRegex(ValueError, "ligand_cifs must be explicitly provided"):
            audit_candidate(
                target_id="t_7abc",
                accession="7ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=meta_7abc,
                ligand_cifs=None,  # type: ignore[arg-type]
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )
        for bad_path in (
            "/abs/ATP.cif",
            "../escape/ATP.cif",
            "restraints\\ATP.cif",
            "C:/restraints/ATP.cif",
            "restraints/ATP.pdb",
        ):
            with self.subTest(bad_path=bad_path):
                with self.assertRaises(ValueError):
                    audit_candidate(
                        target_id="t_7abc",
                        accession="7ABC",
                        model_bytes=model_bytes,
                        mtz_bytes=mtz_bytes,
                        metadata_bytes=meta_7abc,
                        ligand_cifs=[{"path": bad_path, "bytes": cif_bytes}],
                        mtz_selectors=selectors,
                        dev_exclusions=self.dev_exclusions,
                    )

    def test_ligand_cif_role_validation_and_coordinate_rejections(self) -> None:
        """Regression tests for #1422: parse CIF content before assigning ligand_restraint_cif."""
        model_bytes = build_synthetic_model_bytes("1ABC", variant=1)
        mtz_bytes = build_synthetic_mtz_bytes()
        meta_bytes = canonical_json_bytes(
            build_synthetic_metadata_dict(accession="1ABC", target_id="target_1abc")
        )
        selectors = default_mtz_selectors()

        def _run_with_cif(raw_bytes: bytes, *, comp_id: str | None = "ATP") -> dict[str, Any]:
            entry: dict[str, Any] = {
                "path": "restraints/ATP.cif",
                "bytes": raw_bytes,
            }
            if comp_id is not None:
                entry["comp_id"] = comp_id
            return audit_candidate(
                target_id="target_1abc",
                accession="1ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=meta_bytes,
                ligand_cifs=[entry],
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # 1. Reproducer (#1422): Gemmi-generated 4-atom coordinate mmCIF in lowercase,
        # uppercase (_ATOM_SITE.), and mixed-case (_Atom_Site.) forms.
        lower_mmcif_bytes = (
            gemmi.read_pdb_string(build_synthetic_model_bytes().decode("utf-8"))
            .make_mmcif_document()
            .as_string()
            .encode("utf-8")
        )
        upper_mmcif_bytes = lower_mmcif_bytes.replace(
            b"_atom_site.", b"_ATOM_SITE."
        )
        mixed_mmcif_bytes = lower_mmcif_bytes.replace(
            b"_atom_site.", b"_Atom_Site."
        )
        for label, coord_bytes in (
            ("lowercase_mmcif", lower_mmcif_bytes),
            ("uppercase_mmcif", upper_mmcif_bytes),
            ("mixedcase_mmcif", mixed_mmcif_bytes),
        ):
            with self.subTest(case=label):
                parsed_doc = gemmi.cif.read_string(coord_bytes.decode("utf-8"))
                parsed_st = gemmi.make_structure_from_block(parsed_doc[0])
                self.assertEqual(parsed_st[0].count_atom_sites(), 4)
                with self.assertRaisesRegex(
                    ValueError,
                    r"(?:unsupported or unknown-role CIF category|structural coordinate mmCIFs cannot be supplied as ligand-restraint CIFs)",
                ):
                    _run_with_cif(coord_bytes)

        # 1b. Minimal valid-CIF direct atom_site tag fixtures in lowercase, uppercase,
        # and mixed-case without unrelated earlier categories.
        for label, direct_coord_bytes in (
            ("direct_lowercase_atom_site", b"data_1ABC\n_atom_site.group_PDB ATOM\n"),
            ("direct_uppercase_atom_site", b"data_1ABC\n_ATOM_SITE.group_PDB ATOM\n"),
            ("direct_mixedcase_atom_site", b"data_1ABC\n_Atom_Site.group_PDB ATOM\n"),
        ):
            with self.subTest(case=label):
                with self.assertRaisesRegex(
                    ValueError,
                    "structural coordinate mmCIFs cannot be supplied as ligand-restraint CIFs",
                ):
                    _run_with_cif(direct_coord_bytes)

        # 2. A second block containing coordinates after a valid first dictionary block,
        # and a nested save frame containing coordinates inside a dictionary block.
        second_block_coord_bytes = (
            b"data_comp_ATP\n"
            b"_chem_comp.id ATP\n"
            b"_chem_comp_atom.comp_id ATP\n"
            b"_chem_comp_bond.comp_id ATP\n"
            b"data_coord\n"
            b"_ATOM_SITE.id 1\n"
        )
        with self.subTest(case="second_block_coord"):
            with self.assertRaisesRegex(
                ValueError,
                "structural coordinate mmCIFs cannot be supplied as ligand-restraint CIFs",
            ):
                _run_with_cif(second_block_coord_bytes)

        save_frame_coord_bytes = (
            b"data_comp_ATP\n"
            b"_chem_comp.id ATP\n"
            b"_chem_comp_atom.comp_id ATP\n"
            b"save_coord\n"
            b"_ATOM_SITE.id 1\n"
            b"save_\n"
        )
        with self.subTest(case="save_frame_coord"):
            with self.assertRaisesRegex(
                ValueError,
                "structural coordinate mmCIFs cannot be supplied as ligand-restraint CIFs",
            ):
                _run_with_cif(save_frame_coord_bytes)

        save_frame_noncoord_bytes = (
            b"data_comp_ATP\n"
            b"_chem_comp.id ATP\n"
            b"_chem_comp_atom.comp_id ATP\n"
            b"save_nested\n"
            b"_chem_comp.id ATP\n"
            b"save_\n"
        )
        with self.subTest(case="save_frame_noncoord"):
            with self.assertRaisesRegex(ValueError, "unsupported CIF save frame"):
                _run_with_cif(save_frame_noncoord_bytes)

        # 3. Malformed / non-CIF bytes
        malformed_cases: list[tuple[str, bytes]] = [
            ("plain_text", b"NOT A CIF FILE AT ALL\n"),
            ("pdb_coordinates", build_synthetic_model_bytes("9ZZZ", variant=42)),
            ("json_payload", b'{"comp_id": "ATP"}\n'),
            ("invalid_utf8", b"data_comp_ATP\n\xff\xfe\n"),
            (
                "utf8_bom",
                b"\xef\xbb\xbfdata_comp_ATP\n_chem_comp.id ATP\n_chem_comp_atom.comp_id ATP\n",
            ),
            (
                "nul_byte",
                b"data_comp_ATP\n_chem_comp.id ATP\x00\n_chem_comp_atom.comp_id ATP\n",
            ),
            (
                "incomplete_loop",
                b"data_comp_ATP\nloop_\n_chem_comp_atom.comp_id\n_chem_comp_atom.atom_id\nATP\n",
            ),
            (
                "unclosed_quote",
                b"data_comp_ATP\n_chem_comp.id 'ATP\n_chem_comp_atom.comp_id ATP\n",
            ),
        ]
        for label, bad_bytes in malformed_cases:
            with self.subTest(malformed=label):
                with self.assertRaises(ValueError):
                    _run_with_cif(bad_bytes)

        # 4. Empty / unknown-role / incomplete dictionary content
        empty_or_unknown_cases: list[tuple[str, bytes, str]] = [
            ("comment_only", b"# comment only, no data_ block\n", "no CIF data_ blocks"),
            ("empty_block", b"data_comp_ATP\n# no tags\n", "is empty"),
            (
                "unknown_category",
                b"data_comp_ATP\n_chem_comp.id ATP\n_chem_comp_atom.comp_id ATP\n_unknown_role.flag 1\n",
                "unsupported or unknown-role CIF category",
            ),
            (
                "non_categorized_tag",
                b"data_comp_ATP\n_chem_comp_id ATP\n",
                "non-categorized CIF tag",
            ),
            (
                "missing_chem_comp_atom",
                b"data_comp_ATP\n_chem_comp.id ATP\n_chem_comp_bond.comp_id ATP\n",
                "does not match the required chemical-component restraint dictionary shape",
            ),
            (
                "comp_list_only_without_component_block",
                b"data_comp_list\n_chem_comp.id ATP\n",
                "no chemical-component definition block",
            ),
            (
                "mismatched_declared_comp_id",
                b"data_comp_ZN\n_chem_comp.id ZN\n_chem_comp_atom.comp_id ZN\n",
                "declared comp_id 'ATP' does not match",
            ),
            (
                "inconsistent_block_comp_ids",
                b"data_comp_ATP\n_chem_comp.id ATP\n_chem_comp_atom.comp_id ZN\n",
                "inconsistent component IDs",
            ),
            (
                "forbidden_solvent_in_cif",
                b"data_comp_HOH\n_chem_comp.id HOH\n_chem_comp_atom.comp_id HOH\n",
                "forbidden solvent/unknown placeholder",
            ),
        ]
        for label, bad_bytes, err_regex in empty_or_unknown_cases:
            with self.subTest(empty_or_unknown=label):
                with self.assertRaisesRegex(ValueError, err_regex):
                    _run_with_cif(bad_bytes)

        # 5. Legitimate supported dictionary (including comp_list + loop_ tables + uppercase tags)
        # and harmless comments/quoted values mentioning _atom_site.
        valid_loop_and_quoted_cif = (
            b"data_comp_list\n"
            b"# Comment mentioning _atom_site.group_PDB and _ATOM_SITE.id\n"
            b"loop_\n"
            b"_chem_comp.id\n"
            b"_chem_comp.three_letter_code\n"
            b"_chem_comp.name\n"
            b"ATP ATP 'adenosine 5-triphosphate (not _atom_site.id)'\n"
            b"data_comp_ATP\n"
            b"_CHEM_COMP.id ATP\n"
            b"_CHEM_COMP.name \"mentions _atom_site.Cartn_x inside quoted value\"\n"
            b"loop_\n"
            b"_CHEM_COMP_ATOM.comp_id\n"
            b"_CHEM_COMP_ATOM.atom_id\n"
            b"_CHEM_COMP_ATOM.type_symbol\n"
            b"ATP PG P\n"
            b"ATP O1G O\n"
            b"loop_\n"
            b"_chem_comp_bond.comp_id\n"
            b"_chem_comp_bond.atom_id_1\n"
            b"_chem_comp_bond.atom_id_2\n"
            b"_chem_comp_bond.type\n"
            b"ATP PG O1G double\n"
        )
        valid_receipt = _run_with_cif(valid_loop_and_quoted_cif, comp_id="ATP")
        self.assertEqual(len(valid_receipt["ligand_cifs"]), 1)
        self.assertEqual(
            valid_receipt["ligand_cifs"][0]["artifact_role"],
            "ligand_restraint_cif",
        )
        self.assertEqual(valid_receipt["ligand_cifs"][0]["comp_id"], "ATP")

        # 6. #1427: Separate header-summary IDs from accepted component definition IDs.
        header_atp_only_lig_def = (
            b"data_comp_list\n"
            b"loop_\n"
            b"_chem_comp.id\n"
            b"ATP\n"
            b"LIG\n"
            b"data_comp_LIG\n"
            b"_chem_comp.id LIG\n"
            b"_chem_comp_atom.comp_id LIG\n"
            b"_chem_comp_bond.comp_id LIG\n"
        )
        with self.subTest(case="header_only_atp_with_lig_def_declared_atp"):
            with self.assertRaisesRegex(
                ValueError,
                r"declared comp_id 'ATP' appears only in header summary block.*no accepted component definition block",
            ):
                _run_with_cif(header_atp_only_lig_def, comp_id="ATP")

        with self.subTest(case="header_only_atp_with_lig_def_unmatched_header"):
            with self.assertRaisesRegex(
                ValueError,
                r"header summary block lists component IDs \['ATP'\] that have no corresponding component definition block",
            ):
                _run_with_cif(header_atp_only_lig_def, comp_id="LIG")

        valid_multi_def_cif = (
            b"data_comp_list\n"
            b"loop_\n"
            b"_chem_comp.id\n"
            b"ATP\n"
            b"LIG\n"
            b"data_comp_ATP\n"
            b"_chem_comp.id ATP\n"
            b"_chem_comp_atom.comp_id ATP\n"
            b"_chem_comp_bond.comp_id ATP\n"
            b"data_comp_LIG\n"
            b"_chem_comp.id LIG\n"
            b"_chem_comp_atom.comp_id LIG\n"
            b"_chem_comp_bond.comp_id LIG\n"
        )
        for selected_comp in ("ATP", "LIG"):
            with self.subTest(case="valid_multi_def", selected_comp=selected_comp):
                multi_res = _run_with_cif(valid_multi_def_cif, comp_id=selected_comp)
                self.assertEqual(
                    multi_res["ligand_cifs"][0]["comp_id"], selected_comp
                )
        with self.subTest(case="valid_multi_def_missing_mg"):
            with self.assertRaisesRegex(
                ValueError, r"declared comp_id 'MG' does not match"
            ):
                _run_with_cif(valid_multi_def_cif, comp_id="MG")

        # 7. #1428: Parameterized component-ID consistency across all supported
        # single-component restraint categories, plus rejection of multi-component/link shapes.
        restraint_comp_id_tags = (
            "_chem_comp_bond.comp_id",
            "_chem_comp_angle.comp_id",
            "_chem_comp_tor.comp_id",
            "_chem_comp_torsion.comp_id",
            "_chem_comp_chir.comp_id",
            "_chem_comp_chiral.comp_id",
            "_chem_comp_plane.comp_id",
            "_chem_comp_plane_atom.comp_id",
            "_chem_comp_alias.comp_id",
            "_chem_comp_descriptor.comp_id",
            "_chem_comp_identifier.comp_id",
            "_chem_comp_synonym.comp_id",
            "_chem_comp_audit.comp_id",
            "_chem_comp_rotamer.comp_id",
            "_pdbx_chem_comp_descriptor.comp_id",
            "_pdbx_chem_comp_identifier.comp_id",
            "_pdbx_chem_comp_audit.comp_id",
            "_pdbx_chem_comp_synonyms.comp_id",
            "_pdbx_chem_comp_model.comp_id",
            "_acedrg_chem_comp_descriptor.comp_id",
        )
        for tag in restraint_comp_id_tags:
            with self.subTest(category_tag=tag, mode="matching"):
                ok_bytes = (
                    f"data_comp_ATP\n"
                    f"_chem_comp.id ATP\n"
                    f"_chem_comp_atom.comp_id ATP\n"
                    f"{tag} ATP\n"
                ).encode("utf-8")
                ok_res = _run_with_cif(ok_bytes, comp_id="ATP")
                self.assertEqual(
                    ok_res["ligand_cifs"][0]["artifact_role"],
                    "ligand_restraint_cif",
                )

            with self.subTest(category_tag=tag, mode="mismatched_zn"):
                mismatch_bytes = (
                    f"data_comp_ATP\n"
                    f"_chem_comp.id ATP\n"
                    f"_chem_comp_atom.comp_id ATP\n"
                    f"{tag} ZN\n"
                ).encode("utf-8")
                with self.assertRaisesRegex(
                    ValueError, "inconsistent component IDs"
                ):
                    _run_with_cif(mismatch_bytes, comp_id="ATP")

            for null_tok in (".", "?"):
                with self.subTest(category_tag=tag, mode=f"null_{null_tok}"):
                    null_bytes = (
                        f"data_comp_ATP\n"
                        f"_chem_comp.id ATP\n"
                        f"_chem_comp_atom.comp_id ATP\n"
                        f"{tag} {null_tok}\n"
                    ).encode("utf-8")
                    with self.assertRaisesRegex(
                        ValueError, "null/unknown CIF value"
                    ):
                        _run_with_cif(null_bytes, comp_id="ATP")

            with self.subTest(category_tag=tag, mode="forbidden_hoh"):
                hoh_bytes = (
                    f"data_comp_ATP\n"
                    f"_chem_comp.id ATP\n"
                    f"_chem_comp_atom.comp_id ATP\n"
                    f"{tag} HOH\n"
                ).encode("utf-8")
                with self.assertRaisesRegex(
                    ValueError, "forbidden solvent/unknown placeholder"
                ):
                    _run_with_cif(hoh_bytes, comp_id="ATP")

        multi_component_link_cases: list[tuple[str, bytes]] = [
            (
                "chem_comp_link_category",
                b"data_comp_ATP\n_chem_comp.id ATP\n_chem_comp_atom.comp_id ATP\n_chem_comp_link.link_id ATP-MG\n",
            ),
            (
                "comp_id_1_attribute",
                b"data_comp_ATP\n_chem_comp.id ATP\n_chem_comp_atom.comp_id ATP\n_chem_comp_bond.comp_id_1 ATP\n",
            ),
            (
                "data_link_block",
                b"data_link_ATP_MG\n_chem_comp.id ATP\n_chem_comp_atom.comp_id ATP\n",
            ),
        ]
        for label, bad_link_bytes in multi_component_link_cases:
            with self.subTest(multi_component_link=label):
                with self.assertRaisesRegex(
                    ValueError, "unsupported multi-component"
                ):
                    _run_with_cif(bad_link_bytes, comp_id="ATP")

    def test_stale_hashes_and_malformed_sha256_rejected(self) -> None:
        model_bytes = build_synthetic_model_bytes("8ABC")
        mtz_bytes = build_synthetic_mtz_bytes()
        meta_bytes = canonical_json_bytes(
            build_synthetic_metadata_dict(accession="8ABC", target_id="t_8abc")
        )
        selectors = default_mtz_selectors()

        for kwarg_name, bad_val in [
            ("expected_model_sha256", "a" * 64),
            ("expected_mtz_sha256", "b" * 64),
            ("expected_metadata_sha256", "c" * 64),
            ("expected_ligand_bundle_sha256", "d" * 64),
            ("expected_model_sha256", "not-a-sha256"),
            ("expected_model_sha256", "A" * 64),
        ]:
            with self.subTest(kwarg_name=kwarg_name, bad_val=bad_val):
                with self.assertRaises(ValueError):
                    audit_candidate(
                        target_id="t_8abc",
                        accession="8ABC",
                        model_bytes=model_bytes,
                        mtz_bytes=mtz_bytes,
                        metadata_bytes=meta_bytes,
                        ligand_cifs=(),
                        mtz_selectors=selectors,
                        dev_exclusions=self.dev_exclusions,
                        **{kwarg_name: bad_val},
                    )

    def test_duplicate_json_keys_missing_unknown_metadata_and_bool_nan_inf_rejected(
        self,
    ) -> None:
        model_bytes = build_synthetic_model_bytes("9ABC")
        mtz_bytes = build_synthetic_mtz_bytes()
        selectors = default_mtz_selectors()

        # 1. Duplicate JSON keys (top-level and nested)
        dup_top_bytes = (
            b'{"accession":"9ABC","accession":"9ABC","archive_source":"wwPDB",'
            b'"experimental_method":"X-RAY DIFFRACTION","diffraction_dataset_count":1,'
            b'"overall_completeness_percent":95.0,"d_min":1.8,'
            b'"polymer_evidence":{"classification_status":"resolved",'
            b'"has_standard_polymer_chains":true,"ca_only":false,"unk_only":false,'
            b'"polymer_chain_ids":["A"]},'
            b'"holo_metal_classification":{"is_holo_or_metalloprotein":false,'
            b'"category":"apo","bound_component_ids":[],"evidence_summary":"apo"}}'
        )
        with self.assertRaisesRegex(ValueError, "Duplicate JSON object key"):
            audit_candidate(
                target_id="t_9abc",
                accession="9ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=dup_top_bytes,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # 2. NaN / Infinity in JSON bytes
        nan_json_bytes = (
            b'{"accession":"9ABC","archive_source":"wwPDB",'
            b'"experimental_method":"X-RAY DIFFRACTION","diffraction_dataset_count":1,'
            b'"overall_completeness_percent":95.0,"d_min":NaN,'
            b'"polymer_evidence":{"classification_status":"resolved",'
            b'"has_standard_polymer_chains":true,"ca_only":false,"unk_only":false,'
            b'"polymer_chain_ids":["A"]},'
            b'"holo_metal_classification":{"is_holo_or_metalloprotein":false,'
            b'"category":"apo","bound_component_ids":[],"evidence_summary":"apo"}}'
        )
        with self.assertRaisesRegex(ValueError, "Non-finite JSON numeric constant"):
            audit_candidate(
                target_id="t_9abc",
                accession="9ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=nan_json_bytes,
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # 3. Missing required metadata key & unknown metadata key
        base_meta = build_synthetic_metadata_dict(accession="9ABC", target_id="t_9abc")
        missing_dmin = copy.deepcopy(base_meta)
        del missing_dmin["d_min"]
        with self.assertRaisesRegex(ValueError, "missing required keys"):
            audit_candidate(
                target_id="t_9abc",
                accession="9ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=canonical_json_bytes(missing_dmin),
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        unknown_key_meta = copy.deepcopy(base_meta)
        unknown_key_meta["unexpected_field"] = 123
        with self.assertRaisesRegex(ValueError, "unknown or forbidden keys"):
            audit_candidate(
                target_id="t_9abc",
                accession="9ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=canonical_json_bytes(unknown_key_meta),
                ligand_cifs=(),
                mtz_selectors=selectors,
                dev_exclusions=self.dev_exclusions,
            )

        # 4. Bool passed where int/float is required, and invalid domain values
        invalid_meta_overrides: list[tuple[dict[str, Any], str]] = [
            ({"d_min": True}, "not bool"),
            ({"overall_completeness_percent": True}, "not bool"),
            ({"diffraction_dataset_count": True}, "not bool"),
            ({"deposited_r_free": False}, "not bool"),
            ({"overall_completeness_percent": 89.9}, ">= 90.0"),
            ({"diffraction_dataset_count": 2}, "single diffraction dataset"),
            ({"archive_source": "EMDB"}, "archive_source"),
            ({"experimental_method": "ELECTRON MICROSCOPY"}, "X-RAY DIFFRACTION"),
            ({"classification_status": "unresolved"}, "unevaluable"),
            ({"ca_only": True}, "CA-only"),
            ({"unk_only": True}, "UNK-only"),
            ({"has_standard_polymer_chains": False}, "has_standard_polymer_chains"),
            (
                {
                    "is_holo_or_metalloprotein": True,
                    "holo_category": "apo",
                    "bound_component_ids": ["ATP"],
                },
                "category must be one of",
            ),
            (
                {
                    "is_holo_or_metalloprotein": True,
                    "holo_category": "holo",
                    "bound_component_ids": [],
                },
                "bound_component_ids must be non-empty",
            ),
            (
                {
                    "is_holo_or_metalloprotein": True,
                    "holo_category": "holo",
                    "bound_component_ids": ["HOH"],
                },
                "solvent/unknown placeholder",
            ),
        ]
        for overrides, expected_err in invalid_meta_overrides:
            with self.subTest(overrides=overrides):
                bad_meta = build_synthetic_metadata_dict(
                    accession="9ABC",
                    target_id="t_9abc",
                    **overrides,
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    audit_candidate(
                        target_id="t_9abc",
                        accession="9ABC",
                        model_bytes=model_bytes,
                        mtz_bytes=mtz_bytes,
                        metadata_bytes=canonical_json_bytes(bad_meta),
                        ligand_cifs=(),
                        mtz_selectors=selectors,
                        dev_exclusions=self.dev_exclusions,
                    )

        # 5. Bool in MTZ selectors (valid_flag_set or test_flag_value)
        bad_sel_bool = copy.deepcopy(selectors)
        bad_sel_bool["valid_flag_set"] = [False, True]
        with self.assertRaisesRegex(ValueError, "not bool"):
            audit_candidate(
                target_id="t_9abc",
                accession="9ABC",
                model_bytes=model_bytes,
                mtz_bytes=mtz_bytes,
                metadata_bytes=canonical_json_bytes(base_meta),
                ligand_cifs=(),
                mtz_selectors=bad_sel_bool,
                dev_exclusions=self.dev_exclusions,
            )

    def test_forged_enrollment_freeze_execution_outcomes_and_provider_claims_rejected(
        self,
    ) -> None:
        model_bytes = build_synthetic_model_bytes("1DEF")
        mtz_bytes = build_synthetic_mtz_bytes()
        base_meta = build_synthetic_metadata_dict(accession="1DEF", target_id="t_1def")
        meta_bytes = canonical_json_bytes(base_meta)
        selectors = default_mtz_selectors()

        forged_claims: list[tuple[str, Any]] = [
            ("held_out_enrolled", True),
            ("frozen_result_free", True),
            ("execution_authorized", True),
            ("outcomes_included", True),
            ("sequence_fold_dedup_verified", True),
            ("registration_status", "frozen_result_free"),
            ("selected_identifier", "openai/gpt-4o"),
            ("selected_provider", "openai"),
            ("selected_model", "gpt-4o"),
        ]
        for key, val in forged_claims:
            with self.subTest(location="metadata", key=key, val=val):
                forged_meta = copy.deepcopy(base_meta)
                forged_meta[key] = val
                with self.assertRaises(ValueError):
                    audit_candidate(
                        target_id="t_1def",
                        accession="1DEF",
                        model_bytes=model_bytes,
                        mtz_bytes=mtz_bytes,
                        metadata_bytes=json.dumps(forged_meta).encode("utf-8"),
                        ligand_cifs=(),
                        mtz_selectors=selectors,
                        dev_exclusions=self.dev_exclusions,
                    )

            with self.subTest(location="kwargs", key=key, val=val):
                with self.assertRaises(ValueError):
                    audit_candidate(
                        target_id="t_1def",
                        accession="1DEF",
                        model_bytes=model_bytes,
                        mtz_bytes=mtz_bytes,
                        metadata_bytes=meta_bytes,
                        ligand_cifs=(),
                        mtz_selectors=selectors,
                        dev_exclusions=self.dev_exclusions,
                        **{key: val},
                    )

    @staticmethod
    def _rehash_candidate_receipt_fields(cand: dict[str, Any]) -> None:
        raw_only_keys = {
            "candidate_contract_sha256",
            "model_bytes",
            "mtz_bytes",
            "metadata_bytes",
            "expected_model_sha256",
            "expected_mtz_sha256",
            "expected_metadata_sha256",
            "expected_ligand_bundle_sha256",
            "candidate_receipt",
        }
        receipt_view: dict[str, Any] = {}
        for k, v in cand.items():
            if k in raw_only_keys:
                continue
            if k == "ligand_cifs":
                if isinstance(v, tuple) and len(v) == 0:
                    receipt_view[k] = []
                elif isinstance(v, list) and all(
                    isinstance(item, dict) and "bytes" not in item for item in v
                ):
                    receipt_view[k] = v
                else:
                    receipt_view[k] = []
            else:
                receipt_view[k] = v
        cand["candidate_contract_sha256"] = canonical_json_sha256(receipt_view)

    def _build_cohort_candidates(
        self,
        *,
        tier_counts: tuple[int, int, int, int] = (12, 12, 12, 12),
        tier_holo_counts: tuple[int, int, int, int] = (4, 4, 4, 4),
    ) -> list[dict[str, Any]]:
        tier_dmins = {
            0: 1.02,  # T1 (< 1.10)
            1: 1.30,  # T2 ([1.10, 1.50))
            2: 2.05,  # T3 ([1.50, 2.80))
            3: 3.05,  # T4 (>= 2.80)
        }
        candidates: list[dict[str, Any]] = []
        selectors = default_mtz_selectors()
        seq_idx = 0
        for t_idx, count in enumerate(tier_counts):
            holo_needed = tier_holo_counts[t_idx]
            d_min = tier_dmins[t_idx]
            for j in range(count):
                seq_idx += 1
                acc = f"{(seq_idx % 8) + 1}Z{seq_idx:02d}"
                tid = f"stage3_syn_{seq_idx:02d}"
                is_holo = j < holo_needed
                model_bytes = build_synthetic_model_bytes(acc, variant=seq_idx)
                mtz_bytes = build_synthetic_mtz_bytes(
                    free_rows=60,
                    work_rows=1040,
                    seed_offset=seq_idx * 10,
                )
                meta_bytes = canonical_json_bytes(
                    build_synthetic_metadata_dict(
                        accession=acc,
                        target_id=tid,
                        d_min=d_min,
                        is_holo_or_metalloprotein=is_holo,
                        holo_category="metalloprotein" if is_holo else "apo",
                        bound_component_ids=["ZN"] if is_holo else [],
                        evidence_summary=(
                            "Synthetic catalytic Zn site."
                            if is_holo
                            else "Synthetic apo control."
                        ),
                    )
                )
                receipt = audit_candidate(
                    target_id=tid,
                    accession=acc,
                    model_bytes=model_bytes,
                    mtz_bytes=mtz_bytes,
                    metadata_bytes=meta_bytes,
                    ligand_cifs=(),
                    mtz_selectors=selectors,
                    dev_exclusions=self.dev_exclusions,
                )
                cand_entry = copy.deepcopy(receipt)
                cand_entry["model_bytes"] = model_bytes
                cand_entry["mtz_bytes"] = mtz_bytes
                cand_entry["metadata_bytes"] = meta_bytes
                cand_entry["ligand_cifs"] = ()
                cand_entry["mtz_selectors"] = copy.deepcopy(selectors)
                candidates.append(cand_entry)
        return candidates

    def test_validate_cohort_quotas_positive_and_quota_rejections(self) -> None:
        cohort_48 = self._build_cohort_candidates(
            tier_counts=(12, 12, 12, 12),
            tier_holo_counts=(4, 5, 4, 4),
        )
        quota_receipt = validate_cohort_quotas(
            cohort_48,
            dev_exclusions=self.dev_exclusions,
        )
        self._assert_result_free_invariants(quota_receipt)
        self.assertEqual(quota_receipt["schema"], COHORT_QUOTA_RECEIPT_SCHEMA)
        self.assertIs(quota_receipt["quota_contract_valid"], True)
        self.assertIs(quota_receipt["sequence_fold_dedup_verified"], False)
        self.assertEqual(
            quota_receipt["dedup_status"],
            "not_assessed_requires_separate_stage3_dedup_validator",
        )
        self.assertEqual(quota_receipt["total_candidates"], 48)
        self.assertEqual(
            quota_receipt["tier_counts"],
            {"T1": 12, "T2": 12, "T3": 12, "T4": 12},
        )
        self.assertEqual(
            quota_receipt["tier_holo_or_metalloprotein_counts"],
            {"T1": 4, "T2": 5, "T3": 4, "T4": 4},
        )
        self.assertEqual(quota_receipt["total_holo_or_metalloprotein_count"], 17)
        for summary_item in quota_receipt["candidates"]:
            self.assertNotIn("model_bytes", summary_item)
            self.assertNotIn("mtz_bytes", summary_item)
            self.assertNotIn("metadata_bytes", summary_item)

        # Reject missing raw candidate inputs / receipt-only cohort admission (#1420)
        receipt_only_cohort = copy.deepcopy(cohort_48)
        for raw_key in ("model_bytes", "mtz_bytes", "metadata_bytes"):
            receipt_only_cohort[0].pop(raw_key)
        with self.assertRaisesRegex(
            ValueError,
            "missing required raw intake input 'model_bytes'; cohort validation requires raw-byte replay",
        ):
            validate_cohort_quotas(
                receipt_only_cohort,
                dev_exclusions=self.dev_exclusions,
            )

        # #1420 Exploit (1): swap MTZ digest/length to a 1-free-reflection MTZ while
        # keeping 60/1040 counts and recomputing candidate_contract_sha256
        one_free_mtz = build_synthetic_mtz_bytes(
            free_rows=1,
            work_rows=1099,
            seed_offset=999,
        )
        one_free_sha = hashlib.sha256(one_free_mtz).hexdigest()
        exploit1_digest_only = copy.deepcopy(cohort_48)
        exploit1_digest_only[0]["parent_mtz_sha256"] = one_free_sha
        exploit1_digest_only[0]["parent_mtz_byte_length"] = len(one_free_mtz)
        self._rehash_candidate_receipt_fields(exploit1_digest_only[0])
        with self.assertRaisesRegex(ValueError, "expected_mtz_sha256 mismatch"):
            validate_cohort_quotas(
                exploit1_digest_only,
                dev_exclusions=self.dev_exclusions,
            )

        exploit1_bytes_and_digest = copy.deepcopy(cohort_48)
        exploit1_bytes_and_digest[0]["mtz_bytes"] = one_free_mtz
        exploit1_bytes_and_digest[0]["parent_mtz_sha256"] = one_free_sha
        exploit1_bytes_and_digest[0]["parent_mtz_byte_length"] = len(one_free_mtz)
        self._rehash_candidate_receipt_fields(exploit1_bytes_and_digest[0])
        with self.assertRaisesRegex(
            ValueError, "MTZ has 1 free reflections; U01 requires >= 50"
        ):
            validate_cohort_quotas(
                exploit1_bytes_and_digest,
                dev_exclusions=self.dev_exclusions,
            )

        # #1420 Exploit (2): set raw_rows/total_rows=1 and audit_status=not_preserved
        # while retaining 1100 eligible and recomputing candidate_contract_sha256
        exploit2_cohort = copy.deepcopy(cohort_48)
        exploit2_cohort[0]["mtz_reflection_audit"]["raw_rows"] = 1
        exploit2_cohort[0]["mtz_reflection_audit"]["total_rows"] = 1
        exploit2_cohort[0]["mtz_reflection_audit"]["audit_status"] = (
            "not_preserved"
        )
        self._rehash_candidate_receipt_fields(exploit2_cohort[0])
        with self.assertRaisesRegex(
            ValueError,
            "mtz_reflection_audit does not match replayed audit_candidate value",
        ):
            validate_cohort_quotas(
                exploit2_cohort,
                dev_exclusions=self.dev_exclusions,
            )

        # #1420 Exploit (3): replace holo component identifiers with HOH and recompute
        # candidate_contract_sha256
        exploit3_summary_only = copy.deepcopy(cohort_48)
        exploit3_summary_only[0]["holo_metal_classification"][
            "bound_component_ids"
        ] = ["HOH"]
        self._rehash_candidate_receipt_fields(exploit3_summary_only[0])
        with self.assertRaisesRegex(
            ValueError,
            "holo_metal_classification does not match replayed audit_candidate value",
        ):
            validate_cohort_quotas(
                exploit3_summary_only,
                dev_exclusions=self.dev_exclusions,
            )

        exploit3_raw_meta = copy.deepcopy(cohort_48)
        bad_hoh_meta = canonical_json_bytes(
            build_synthetic_metadata_dict(
                accession=exploit3_raw_meta[0]["accession"],
                target_id=exploit3_raw_meta[0]["target_id"],
                d_min=exploit3_raw_meta[0]["d_min"],
                is_holo_or_metalloprotein=True,
                holo_category="metalloprotein",
                bound_component_ids=["HOH"],
                evidence_summary="Forged water ligand.",
            )
        )
        exploit3_raw_meta[0]["metadata_bytes"] = bad_hoh_meta
        exploit3_raw_meta[0]["metadata_sha256"] = hashlib.sha256(
            bad_hoh_meta
        ).hexdigest()
        exploit3_raw_meta[0]["metadata_byte_length"] = len(bad_hoh_meta)
        exploit3_raw_meta[0]["holo_metal_classification"][
            "bound_component_ids"
        ] = ["HOH"]
        self._rehash_candidate_receipt_fields(exploit3_raw_meta[0])
        with self.assertRaisesRegex(
            ValueError, "solvent/unknown placeholder 'HOH'"
        ):
            validate_cohort_quotas(
                exploit3_raw_meta,
                dev_exclusions=self.dev_exclusions,
            )

        # Reject 47 targets
        with self.assertRaisesRegex(ValueError, "requires exactly 48 candidates, got 47"):
            validate_cohort_quotas(cohort_48[:47], dev_exclusions=self.dev_exclusions)

        # Reject 49 targets
        extra_cand = self._build_cohort_candidates(
            tier_counts=(1, 0, 0, 0),
            tier_holo_counts=(1, 0, 0, 0),
        )[0]
        extra_cand_copy = copy.deepcopy(extra_cand)
        with self.assertRaisesRegex(ValueError, "requires exactly 48 candidates, got 49"):
            validate_cohort_quotas(
                [*cohort_48, extra_cand_copy],
                dev_exclusions=self.dev_exclusions,
            )

        # Reject 11 / 13 tier split despite 48 total
        cohort_11_13 = self._build_cohort_candidates(
            tier_counts=(11, 13, 12, 12),
            tier_holo_counts=(4, 4, 4, 4),
        )
        with self.assertRaisesRegex(ValueError, "requires exactly 12 targets per tier"):
            validate_cohort_quotas(
                cohort_11_13,
                dev_exclusions=self.dev_exclusions,
            )

        # Reject 3 holo in a tier despite >= 16 total (3 + 5 + 4 + 4 = 16)
        cohort_3_holo = self._build_cohort_candidates(
            tier_counts=(12, 12, 12, 12),
            tier_holo_counts=(3, 5, 4, 4),
        )
        with self.assertRaisesRegex(
            ValueError, "requires >= 4 holo/metalloprotein targets in every tier"
        ):
            validate_cohort_quotas(
                cohort_3_holo,
                dev_exclusions=self.dev_exclusions,
            )

        # Reject duplicate accession/target/model in cohort
        dup_cohort = copy.deepcopy(cohort_48)
        dup_cohort[1] = copy.deepcopy(dup_cohort[0])
        with self.assertRaisesRegex(ValueError, "Duplicate accession"):
            validate_cohort_quotas(
                dup_cohort,
                dev_exclusions=self.dev_exclusions,
            )

        # Reject duplicate target_id with distinct accession
        dup_tid_cohort = copy.deepcopy(cohort_48)
        dup_tid_val = dup_tid_cohort[0]["target_id"]
        dup_tid_meta_bytes = canonical_json_bytes(
            build_synthetic_metadata_dict(
                accession=dup_tid_cohort[1]["accession"],
                target_id=dup_tid_val,
                d_min=dup_tid_cohort[1]["d_min"],
                is_holo_or_metalloprotein=True,
                holo_category="metalloprotein",
                bound_component_ids=["ZN"],
                evidence_summary="Synthetic catalytic Zn site.",
            )
        )
        dup_tid_cohort[1]["target_id"] = dup_tid_val
        dup_tid_cohort[1]["metadata_bytes"] = dup_tid_meta_bytes
        dup_tid_cohort[1]["metadata_sha256"] = hashlib.sha256(
            dup_tid_meta_bytes
        ).hexdigest()
        dup_tid_cohort[1]["metadata_byte_length"] = len(dup_tid_meta_bytes)
        self._rehash_candidate_receipt_fields(dup_tid_cohort[1])
        with self.assertRaisesRegex(ValueError, "Duplicate target_id"):
            validate_cohort_quotas(
                dup_tid_cohort,
                dev_exclusions=self.dev_exclusions,
            )

        # Reject duplicate parent_model_sha256 across two distinct candidates
        dup_model_cohort = copy.deepcopy(cohort_48)
        dup_model_cohort[1]["model_bytes"] = dup_model_cohort[0]["model_bytes"]
        dup_model_cohort[1]["parent_model_sha256"] = dup_model_cohort[0][
            "parent_model_sha256"
        ]
        dup_model_cohort[1]["parent_model_byte_length"] = dup_model_cohort[0][
            "parent_model_byte_length"
        ]
        self._rehash_candidate_receipt_fields(dup_model_cohort[1])
        with self.assertRaisesRegex(
            ValueError, "Duplicate or colliding parent_model_sha256"
        ):
            validate_cohort_quotas(
                dup_model_cohort,
                dev_exclusions=self.dev_exclusions,
            )

        # Reject candidate matching an actual committed 1SAR exclusion hash or Round-2 mmCIF hash
        excl_model_cohort = copy.deepcopy(cohort_48)
        onesar_deposited_bytes = (
            REPO_ROOT / "data/pdb_mtz/1sar_deposited.pdb"
        ).read_bytes()
        excl_model_cohort[0]["model_bytes"] = onesar_deposited_bytes
        excl_model_cohort[0]["parent_model_sha256"] = hashlib.sha256(
            onesar_deposited_bytes
        ).hexdigest()
        excl_model_cohort[0]["parent_model_byte_length"] = len(
            onesar_deposited_bytes
        )
        self._rehash_candidate_receipt_fields(excl_model_cohort[0])
        with self.assertRaisesRegex(ValueError, "matches excluded artifact"):
            validate_cohort_quotas(
                excl_model_cohort,
                dev_exclusions=self.dev_exclusions,
            )

        excl_mmcif_cohort = copy.deepcopy(cohort_48)
        mmcif_hash = self.dev_exclusions["round2_structural_mmcif_sha256s"][0]
        excl_mmcif_cohort[0]["ligand_cifs"] = [
            {
                "path": "restraints/bad.cif",
                "bytes": build_synthetic_ligand_cif_bytes("ZN", variant=1),
                "expected_sha256": mmcif_hash,
            }
        ]
        with self.assertRaisesRegex(
            ValueError,
            "deposited structural mmCIF hashes are coordinate files, not ligand-restraint CIFs",
        ):
            validate_cohort_quotas(
                excl_mmcif_cohort,
                dev_exclusions=self.dev_exclusions,
            )

        # Reject tampered candidate receipt in cohort
        tampered_cohort = copy.deepcopy(cohort_48)
        tampered_cohort[0]["d_min"] = 0.95
        with self.assertRaisesRegex(ValueError, "stale or tampered candidate_contract_sha256"):
            validate_cohort_quotas(
                tampered_cohort,
                dev_exclusions=self.dev_exclusions,
            )


if __name__ == "__main__":
    unittest.main()
