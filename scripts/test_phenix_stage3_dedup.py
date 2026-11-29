#!/usr/bin/env python3
"""Focused unit tests for Stage 3 sequence/fold deduplication inventory binding and comparison planning (Tasks 1596 & 1600)."""

from __future__ import annotations

from collections.abc import Mapping
import copy
from decimal import Decimal
import hashlib
from pathlib import Path
import re
import sys
import unittest
from typing import Any

import gemmi

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from phenix_stage3_contracts import (  # noqa: E402
    REGISTRATION_STATUS,
    canonical_json_bytes,
    canonical_json_sha256,
)
from phenix_stage3_dedup import (  # noqa: E402
    ALLOWED_DEDUP_LINEAGE_SCREEN_RESULTS,
    ALLOWED_ONESAR_COORDINATE_SUBJECT_ROLES,
    ALLOWED_USALIGN_NORMALIZATION_STATUSES,
    DEDUP_COMPARISON_PLAN_STATUS,
    DEDUP_INVENTORY_INPUT_SCHEMA,
    DEDUP_INVENTORY_RECEIPT_SCHEMA,
    DEDUP_LINEAGE_EVIDENCE_SCHEMA,
    DEDUP_LINEAGE_RECEIPT_SCHEMA,
    DEDUP_LINEAGE_SCHEMA,
    DEDUP_LINEAGE_STAGE3_STATUS,
    DEDUP_LINEAGE_STATUS,
    DEDUP_PAIR_PLAN_SCHEMA,
    DEDUP_PAIR_PLAN_STAGE3_STATUS,
    MAX_DEDUP_SUBJECT_ID_CHARS,
    MAX_MMSEQS2_TSV_FIELD_CHARS,
    MAX_MMSEQS2_TSV_LINE_CHARS,
    MAX_PLAN_CANDIDATE_TARGETS,
    MAX_PLAN_CHAINS_PER_OWNER,
    MAX_USALIGN_FIELD_CHARS,
    MAX_USALIGN_RAW_LINE_CHARS,
    MAX_USALIGN_RAW_OUTPUT_BYTES,
    MAX_USALIGN_RAW_OUTPUT_LINES,
    MIN_SEQUENCE_CHAIN_LENGTH,
    MMSEQS2_EMPTY_DOMAIN_COVERAGE_STATUS,
    MMSEQS2_EMPTY_DOMAIN_OVERALL_STATUS,
    MMSEQS2_EMPTY_DOMAIN_PARSER_STATUS,
    MMSEQS2_EMPTY_DOMAIN_STAGE3_STATUS,
    MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
    MMSEQS2_NATIVE_OUTPUT_WITNESS_STATUS,
    MMSEQS2_PARSER_STAGE3_STATUS,
    MMSEQS2_PARSER_STATUS,
    MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC,
    MMSEQS2_REQUIRED_VALUE_SCALE,
    MMSEQS2_SCREEN_RECEIPT_SCHEMA,
    MMSEQS2_SEARCH_SETTINGS_STATUS,
    MMSEQS2_TSV_FORMAT_CONTRACT,
    RESERVED_DEDUP_STATUS_AND_SELECTION_KEYS,
    USALIGN_COMPARISON_EVIDENCE_SCHEMA,
    USALIGN_COMPARISON_RECEIPT_SCHEMA,
    USALIGN_LENGTH_LABEL_VERIFICATION_SCOPE,
    USALIGN_NATIVE_OUTPUT_WITNESS_STATUS,
    USALIGN_PARSER_STAGE3_STATUS,
    USALIGN_PARSER_STATUS,
    USALIGN_RAW_OUTPUT_CONTRACT,
    bind_dedup_inventory,
    build_dedup_lineage,
    compute_mmseqs2_row_blocks_disjointness,
    compute_usalign_tm_pair_blocks_disjointness,
    evaluate_dedup_lineage,
    evaluate_mmseqs2_sequence_screen,
    evaluate_usalign_structural_comparison,
    integrate_dedup_lineage,
    parse_mmseqs2_tsv_bytes,
    parse_usalign_raw_output_bytes,
    plan_dedup_comparisons,
    verify_dedup_comparison_plan,
    verify_dedup_lineage,
    verify_dedup_lineage_receipt,
    verify_mmseqs2_sequence_screen_receipt,
    verify_usalign_comparison_receipt,
)
from phenix_stage3_intake import (  # noqa: E402
    ONESAR_ACCESSION,
    TIER_IDS,
    load_development_exclusions,
)


def _sha256_ascii(text: str) -> str:
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def _default_residue_position_map(
    length: int,
    *,
    start_auth_seq_id: int = 1,
) -> list[dict[str, Any]]:
    return [
        {
            "seq_position": idx + 1,
            "auth_seq_id": start_auth_seq_id + idx,
            "insertion_code": "",
        }
        for idx in range(length)
    ]


def _make_chain(
    owner_id: str,
    chain_id: str,
    sequence: str,
    coord_tag: str,
    *,
    residue_position_map: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    pos_map = (
        _default_residue_position_map(len(sequence))
        if residue_position_map is None
        else residue_position_map
    )
    return {
        "chain_id": chain_id,
        "structural_chain_id": f"{owner_id}:{chain_id}",
        "sequence": sequence,
        "sequence_length": len(sequence),
        "sequence_sha256": _sha256_ascii(sequence),
        "residue_position_map": pos_map,
        "chain_coord_sha256": _sha256_ascii(f"coord:{owner_id}:{chain_id}:{coord_tag}"),
    }


def _make_domain(
    owner_id: str,
    chain_id: str,
    dom_tag: str,
    start_seq_position: int,
    end_seq_position: int,
) -> dict[str, Any]:
    return {
        "domain_id": f"{owner_id}:{chain_id}:{dom_tag}",
        "chain_id": chain_id,
        "residue_ranges": [
            {
                "start_seq_position": start_seq_position,
                "end_seq_position": end_seq_position,
            }
        ],
        "domain_coord_sha256": _sha256_ascii(
            f"dom_coord:{owner_id}:{chain_id}:{dom_tag}:{start_seq_position}-{end_seq_position}"
        ),
        "boundary_method": "synthetic_domain_parser_v1",
    }


def _build_valid_inventory_fixture() -> dict[str, Any]:
    exclusions = load_development_exclusions()
    excluded_accessions: list[str] = list(exclusions["excluded_accessions"])
    hash_index = exclusions["artifact_hash_index"]

    r2_model_sha_by_acc: dict[str, str] = {}
    onesar_starting_sha: str | None = None
    for sha_hex, meta in hash_index.items():
        if meta["artifact_role"] == "round2_model":
            r2_model_sha_by_acc[meta["pdb_id"]] = sha_hex
        elif meta["artifact_role"] == "1sar_principal_starting_model":
            onesar_starting_sha = sha_hex

    assert onesar_starting_sha is not None

    seq_25 = "ACDEFGHIKLMNPQRSTVWYACDEF"  # length 25 (eligible >= 25)
    seq_24 = "ACDEFGHIKLMNPQRSTVWYACDE"  # length 24 (short < 25, structural only)

    candidate_targets: list[dict[str, Any]] = [
        {
            "target_id": "cand_t1_001",
            "accession": "1ABC",
            "tier_id": "T1",
            "parent_model_sha256": _sha256_ascii("candidate_model:1ABC"),
            "parent_model_coverage": "source_attested",
            "polymer_chains": [
                _make_chain("cand_t1_001", "A", seq_25, "c1A"),
                _make_chain("cand_t1_001", "B", seq_24, "c1B"),
            ],
            "domain_assignment_status": "explicit_bound",
            "structural_domains": [
                _make_domain("cand_t1_001", "A", "d1", 1, 25),
                _make_domain("cand_t1_001", "B", "d1", 1, 24),
            ],
        },
        {
            "target_id": "cand_t2_001",
            "accession": "2DEF",
            "tier_id": "T2",
            "parent_model_sha256": _sha256_ascii("candidate_model:2DEF"),
            "parent_model_coverage": "source_attested",
            "polymer_chains": [
                _make_chain("cand_t2_001", "A", seq_25 + "G", "c2A"),
            ],
            "domain_assignment_status": "explicit_bound",
            "structural_domains": [
                _make_domain("cand_t2_001", "A", "d1", 1, 13),
                _make_domain("cand_t2_001", "A", "d2", 14, 26),
            ],
        },
    ]

    dev_entries: list[dict[str, Any]] = []
    for idx, acc in enumerate(excluded_accessions):
        dev_seq = seq_25 if idx < 22 else seq_24
        if acc == ONESAR_ACCESSION:
            dev_entries.append(
                {
                    "accession": acc,
                    "exclusion_group": "case_study_1sar_separate_accession_exclusion",
                    "reference_binding_status": "explicit_bound",
                    "selected_1sar_subject_roles": ["principal_starting_model"],
                    "declared_coordinate_sha256s": [onesar_starting_sha],
                    "parent_model_coverage": "source_attested",
                    "polymer_chains": [
                        _make_chain(acc, "A", dev_seq, f"dev_{acc}_A"),
                    ],
                    "domain_assignment_status": "explicit_bound",
                    "structural_domains": [
                        _make_domain(acc, "A", "d1", 1, len(dev_seq)),
                    ],
                }
            )
        else:
            dev_entries.append(
                {
                    "accession": acc,
                    "exclusion_group": "negative_control_round2_enrolled",
                    "reference_binding_status": "explicit_bound",
                    "declared_coordinate_sha256s": [r2_model_sha_by_acc[acc]],
                    "parent_model_coverage": "source_attested",
                    "polymer_chains": [
                        _make_chain(acc, "A", dev_seq, f"dev_{acc}_A"),
                    ],
                    "domain_assignment_status": "explicit_bound",
                    "structural_domains": [
                        _make_domain(acc, "A", "d1", 1, len(dev_seq)),
                    ],
                }
            )

    return {
        "schema": DEDUP_INVENTORY_INPUT_SCHEMA,
        "synthetic_fixture": True,
        "parent_model_coverage_attestation": "source_attested",
        "domain_decomposition_policy": {
            "policy_status": "explicit_bound",
            "method_name": "synthetic_domain_parser",
            "method_version_or_pin": "v1.0-synthetic",
            "parameters_sha256": _sha256_ascii("synthetic_domain_params_v1"),
            "unresolved_reason": None,
        },
        "development_reference_policy": {
            "round2_reference_policy": {
                "policy_status": "explicit_bound",
                "coordinate_hash_role": "model",
                "verification_scope": "source_attested",
                "unresolved_reason": None,
            },
            "onesar_reference_policy": {
                "policy_status": "explicit_bound",
                "selected_subject_roles": ["principal_starting_model"],
                "unresolved_reason": None,
            },
        },
        "candidate_targets": candidate_targets,
        "development_exclusions": dev_entries,
    }


def _build_all_short_candidate_inventory_fixture() -> dict[str, Any]:
    """Build an owned all-short (< 25 residues) candidate inventory fixture (#1504)."""
    fixture = _build_valid_inventory_fixture()
    seq_24_a = "ACDEFGHIKLMNPQRSTVWYACDE"  # length 24 (< 25, structural only)
    seq_24_b = "DEFGHIKLMNPQRSTVWYACDEFG"  # length 24 (< 25, structural only)
    fixture["candidate_targets"][0]["polymer_chains"] = [
        _make_chain("cand_t1_001", "A", seq_24_a, "short_c1A_24")
    ]
    fixture["candidate_targets"][0]["structural_domains"] = [
        _make_domain("cand_t1_001", "A", "d1", 1, 24)
    ]
    fixture["candidate_targets"][1]["polymer_chains"] = [
        _make_chain("cand_t2_001", "A", seq_24_b, "short_c2A_24")
    ]
    fixture["candidate_targets"][1]["structural_domains"] = [
        _make_domain("cand_t2_001", "A", "d1", 1, 24)
    ]
    return fixture


class TestBindDedupInventory(unittest.TestCase):
    """Focused tests for Stage 3 sequence/fold deduplication inventory binding (Task 1596)."""

    def test_valid_inventory_mapping_and_canonical_bytes_and_immutability(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        snapshot = copy.deepcopy(fixture)

        receipt = bind_dedup_inventory(fixture)
        self.assertEqual(fixture, snapshot)

        self.assertEqual(receipt["schema"], DEDUP_INVENTORY_RECEIPT_SCHEMA)
        self.assertEqual(
            receipt["stage3_status"],
            "dedup_inventory_source_attested_not_screened_not_enrolled",
        )
        self.assertEqual(receipt["inventory_source_kind"], "mapping")
        self.assertIsNone(receipt["raw_inventory_sha256"])
        self.assertEqual(
            receipt["canonical_inventory_sha256"],
            canonical_json_sha256(fixture),
        )
        self.assertIs(receipt["synthetic_fixture"], True)

        # Result-free and non-execution invariants
        self.assertEqual(receipt["registration_status"], REGISTRATION_STATUS)
        self.assertIs(receipt["held_out_enrolled"], False)
        self.assertIs(receipt["frozen_result_free"], False)
        self.assertIs(receipt["execution_authorized"], False)
        self.assertIs(receipt["outcomes_included"], False)
        self.assertIs(receipt["sequence_fold_dedup_verified"], False)
        self.assertIsNone(receipt["selected_identifier"])

        scope = receipt["coverage_and_verification_scope"]
        self.assertEqual(
            scope["parent_model_coverage_attestation"], "source_attested"
        )
        self.assertIs(scope["parent_model_coverage_verified"], False)
        self.assertIs(scope["inventory_completeness_verified"], False)
        self.assertIs(scope["residue_position_map_verified"], False)
        self.assertIs(scope["mmseqs2_screen_executed"], False)
        self.assertIs(scope["usalign_screen_executed"], False)
        self.assertIs(scope["cartesian_pair_products_built"], False)
        self.assertIs(scope["cohort_disjointness_verified"], False)

        self.assertIs(
            receipt["unresolved_bindings"]["has_unresolved_bindings"], False
        )

        counts = receipt["counts"]
        self.assertEqual(counts["candidate_target_count"], 2)
        self.assertEqual(counts["development_exclusion_count"], 23)
        self.assertEqual(counts["round2_development_exclusion_count"], 22)
        self.assertEqual(counts["onesar_development_exclusion_count"], 1)
        self.assertEqual(counts["candidate_total_polymer_chains"], 3)
        self.assertEqual(counts["candidate_sequence_eligible_chains_ge_25"], 2)
        self.assertEqual(counts["candidate_short_chains_lt_25_structural_only"], 1)
        self.assertEqual(counts["candidate_structural_chains_retained"], 3)
        self.assertEqual(counts["candidate_declared_domains"], 4)
        self.assertEqual(counts["development_total_polymer_chains"], 23)
        self.assertEqual(counts["development_sequence_eligible_chains_ge_25"], 22)
        self.assertEqual(
            counts["development_short_chains_lt_25_structural_only"], 1
        )
        self.assertEqual(counts["development_structural_chains_retained"], 23)
        self.assertEqual(counts["development_declared_domains"], 23)
        self.assertEqual(counts["total_polymer_chains"], 26)
        self.assertEqual(counts["total_sequence_eligible_chains_ge_25"], 24)
        self.assertEqual(counts["total_short_chains_lt_25_structural_only"], 2)
        self.assertEqual(counts["total_structural_chains_retained"], 26)
        self.assertEqual(counts["total_declared_domains"], 27)

        # Canonical JSON bytes round-trip
        raw_bytes = canonical_json_bytes(fixture)
        bytes_receipt = bind_dedup_inventory(
            raw_bytes,
            expected_inventory_sha256=receipt["canonical_inventory_sha256"],
        )
        self.assertEqual(bytes_receipt["inventory_source_kind"], "raw_json_bytes")
        self.assertEqual(
            bytes_receipt["raw_inventory_sha256"],
            receipt["canonical_inventory_sha256"],
        )

        # Mutating returned receipt does not mutate caller input
        receipt["candidate_targets"][0]["target_id"] = "mutated"
        self.assertEqual(fixture, snapshot)

    def test_chain_length_24_vs_25_sequence_screen_eligibility(self) -> None:
        self.assertEqual(MIN_SEQUENCE_CHAIN_LENGTH, 25)
        fixture = _build_valid_inventory_fixture()
        receipt = bind_dedup_inventory(fixture)

        chains = receipt["candidate_targets"][0]["polymer_chains"]
        chain_a = chains[0]
        chain_b = chains[1]

        self.assertEqual(chain_a["sequence_length"], 25)
        self.assertIs(chain_a["mmseqs2_sequence_screen_eligible"], True)
        self.assertIs(chain_a["retained_in_structural_inventory"], True)
        self.assertEqual(
            chain_a["sequence_screen_disposition"],
            "eligible_for_mmseqs2_sequence_screen",
        )

        self.assertEqual(chain_b["sequence_length"], 24)
        self.assertIs(chain_b["mmseqs2_sequence_screen_eligible"], False)
        self.assertIs(chain_b["retained_in_structural_inventory"], True)
        self.assertEqual(
            chain_b["sequence_screen_disposition"],
            "excluded_below_25_residue_floor_retained_for_structural_screen",
        )

        # Contradictory caller eligibility flag on length-24 chain is rejected
        bad_flag = copy.deepcopy(fixture)
        bad_flag["candidate_targets"][0]["polymer_chains"][1][
            "mmseqs2_sequence_screen_eligible"
        ] = True
        with self.assertRaisesRegex(
            ValueError, r"mmseqs2_sequence_screen_eligible.*contradicts"
        ):
            bind_dedup_inventory(bad_flag)

        # Mismatched sequence_length vs len(sequence) is rejected
        bad_len = copy.deepcopy(fixture)
        bad_len["candidate_targets"][0]["polymer_chains"][1][
            "sequence_length"
        ] = 25
        with self.assertRaisesRegex(
            ValueError, r"sequence_length \(25\) does not match actual sequence length \(24\)"
        ):
            bind_dedup_inventory(bad_len)

    def test_rejects_missing_development_accession_and_tampered_exclusions(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()

        # Missing 1 of the 23 development accessions
        missing_one = copy.deepcopy(fixture)
        missing_one["development_exclusions"].pop()
        with self.assertRaisesRegex(
            ValueError, r"development_exclusions must be a list of 23 entries"
        ):
            bind_dedup_inventory(missing_one)

        # Replacing 1SAR with a non-excluded accession while keeping length 23
        replaced_acc = copy.deepcopy(fixture)
        replaced_acc["development_exclusions"][-1]["accession"] = "9ZZZ"
        with self.assertRaisesRegex(
            ValueError, r"not in the authoritative 23-accession"
        ):
            bind_dedup_inventory(replaced_acc)

        # Rehashed / forged caller dev_exclusions receipt is rejected
        forged_exclusions = load_development_exclusions()
        forged_exclusions["excluded_accessions"][-1] = "9ZZZ"
        without_sha = {
            k: v
            for k, v in forged_exclusions.items()
            if k != "bound_exclusions_receipt_sha256"
        }
        forged_exclusions["bound_exclusions_receipt_sha256"] = (
            canonical_json_sha256(without_sha)
        )
        with self.assertRaisesRegex(
            ValueError,
            r"does not match the pinned committed Stage 2 manifest",
        ):
            bind_dedup_inventory(fixture, dev_exclusions=forged_exclusions)

    @staticmethod
    def _rename_candidate_owner(
        cand: dict[str, Any], new_target_id: str
    ) -> None:
        old_target_id = cand["target_id"]
        cand["target_id"] = new_target_id
        for ch in cand["polymer_chains"]:
            ch["structural_chain_id"] = f"{new_target_id}:{ch['chain_id']}"
        for dom in cand["structural_domains"]:
            prefix = f"{old_target_id}:{dom['chain_id']}:"
            if dom["domain_id"].startswith(prefix):
                dom_tag = dom["domain_id"][len(prefix) :]
                dom["domain_id"] = f"{new_target_id}:{dom['chain_id']}:{dom_tag}"

    def test_rejects_duplicate_and_aliased_target_chain_and_domain_identifiers(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()

        # Case-aliased duplicate candidate target_id
        with self.subTest(case="duplicate_case_aliased_target_id"):
            dup_target = copy.deepcopy(fixture)
            self._rename_candidate_owner(
                dup_target["candidate_targets"][1], "CAND_T1_001"
            )
            with self.assertRaisesRegex(
                ValueError, r"Duplicate or case-aliased candidate target_id"
            ):
                bind_dedup_inventory(dup_target)

        # Candidate target_id embedding an excluded development accession
        with self.subTest(case="target_id_embeds_excluded_dev_accession"):
            embed_dev = copy.deepcopy(fixture)
            self._rename_candidate_owner(
                embed_dev["candidate_targets"][0], "cand_4M7G_control"
            )
            with self.assertRaisesRegex(
                ValueError, r"embeds excluded development accession '4M7G'"
            ):
                bind_dedup_inventory(embed_dev)

        # Candidate target_id embedding another candidate's accession (forward and backward)
        with self.subTest(case="target_id_embeds_later_candidate_accession"):
            embed_cand_fwd = copy.deepcopy(fixture)
            self._rename_candidate_owner(
                embed_cand_fwd["candidate_targets"][0], "cand_2DEF_alias"
            )
            with self.assertRaisesRegex(
                ValueError, r"embeds another candidate's accession '2DEF'"
            ):
                bind_dedup_inventory(embed_cand_fwd)

        with self.subTest(case="target_id_embeds_earlier_candidate_accession"):
            embed_cand_bwd = copy.deepcopy(fixture)
            self._rename_candidate_owner(
                embed_cand_bwd["candidate_targets"][1], "cand_1ABC_alias"
            )
            with self.assertRaisesRegex(
                ValueError, r"embeds another candidate's accession '1ABC'"
            ):
                bind_dedup_inventory(embed_cand_bwd)

        # Non-canonical structural_chain_id owner prefix mismatch
        with self.subTest(case="non_canonical_structural_chain_id_owner"):
            bad_owner_chain = copy.deepcopy(fixture)
            bad_owner_chain["candidate_targets"][0]["polymer_chains"][0][
                "structural_chain_id"
            ] = "wrong_owner:A"
            with self.assertRaisesRegex(
                ValueError,
                r"structural_chain_id must equal canonical 'cand_t1_001:A'",
            ):
                bind_dedup_inventory(bad_owner_chain)

        # Exact duplicate chain_id within candidate
        with self.subTest(case="duplicate_chain_id"):
            dup_chain = copy.deepcopy(fixture)
            dup_chain["candidate_targets"][0]["polymer_chains"][1]["chain_id"] = "A"
            dup_chain["candidate_targets"][0]["polymer_chains"][1][
                "structural_chain_id"
            ] = "cand_t1_001:A"
            with self.assertRaisesRegex(
                ValueError, r"Duplicate chain_id 'A'"
            ):
                bind_dedup_inventory(dup_chain)

        # Exact duplicate domain_id within candidate
        with self.subTest(case="duplicate_domain_id"):
            dup_dom = copy.deepcopy(fixture)
            dup_dom["candidate_targets"][1]["structural_domains"][1][
                "domain_id"
            ] = "cand_t2_001:A:d1"
            with self.assertRaisesRegex(
                ValueError, r"Duplicate or colliding domain_id 'cand_t2_001:A:d1'"
            ):
                bind_dedup_inventory(dup_dom)

        # Domain referencing non-existent chain_id
        with self.subTest(case="domain_missing_chain_id"):
            bad_dom_chain = copy.deepcopy(fixture)
            bad_dom_chain["candidate_targets"][1]["structural_domains"][0][
                "chain_id"
            ] = "Z"
            bad_dom_chain["candidate_targets"][1]["structural_domains"][0][
                "domain_id"
            ] = "cand_t2_001:Z:d1"
            with self.assertRaisesRegex(
                ValueError, r"is not present in candidate_targets\[1\]\.polymer_chains"
            ):
                bind_dedup_inventory(bad_dom_chain)

    def test_preserves_case_sensitive_structural_chains_and_domains(
        self,
    ) -> None:
        # Construct owned synthetic Gemmi coordinate structure with chains "A" (25 ALA)
        # and "a" (24 GLY) to verify Gemmi's case-sensitive chain model and inventory binding.
        st = gemmi.Structure()
        model = gemmi.Model("1")
        for ch_name, res_name, count in (("A", "ALA", 25), ("a", "GLY", 24)):
            ch = gemmi.Chain(ch_name)
            for idx in range(1, count + 1):
                res = gemmi.Residue()
                res.name = res_name
                res.seqid = gemmi.SeqId(idx, " ")
                atom = gemmi.Atom()
                atom.name = "CA"
                atom.element = gemmi.Element("C")
                atom.pos = gemmi.Position(float(idx), 0.0, 0.0)
                res.add_atom(atom)
                ch.add_residue(res)
            model.add_chain(ch)
        st.add_model(model)

        gemmi_chain_names = [ch.name for ch in st[0]]
        self.assertEqual(gemmi_chain_names, ["A", "a"])
        self.assertEqual(len(st[0]["A"]), 25)
        self.assertEqual(len(st[0]["a"]), 24)

        seq_upper_A = "A" * len(st[0]["A"])
        seq_lower_a = "G" * len(st[0]["a"])

        fixture = _build_valid_inventory_fixture()
        cand0 = fixture["candidate_targets"][0]
        cand0["polymer_chains"] = [
            _make_chain("cand_t1_001", "A", seq_upper_A, "gemmi_A"),
            _make_chain("cand_t1_001", "a", seq_lower_a, "gemmi_a"),
        ]
        cand0["structural_domains"] = [
            _make_domain("cand_t1_001", "A", "d1", 1, 25),
            _make_domain("cand_t1_001", "a", "d1", 1, 24),
        ]

        onesar_entry = next(
            e
            for e in fixture["development_exclusions"]
            if e["accession"] == ONESAR_ACCESSION
        )
        onesar_entry["polymer_chains"] = [
            _make_chain("1SAR", "A", seq_upper_A, "1sar_A"),
            _make_chain("1SAR", "a", seq_lower_a, "1sar_a"),
        ]
        onesar_entry["structural_domains"] = [
            _make_domain("1SAR", "A", "d1", 1, 25),
            _make_domain("1SAR", "a", "d1", 1, 24),
        ]

        # 1. Distinct case-sensitive chains "A" and "a" and their canonical domains pass.
        with self.subTest(case="distinct_A_and_a_chains_and_domains_pass"):
            receipt = bind_dedup_inventory(fixture)
            bound_cand0 = receipt["candidate_targets"][0]
            self.assertEqual(
                [c["chain_id"] for c in bound_cand0["polymer_chains"]],
                ["A", "a"],
            )
            self.assertEqual(
                [
                    c["structural_chain_id"]
                    for c in bound_cand0["polymer_chains"]
                ],
                ["cand_t1_001:A", "cand_t1_001:a"],
            )
            self.assertEqual(
                [d["domain_id"] for d in bound_cand0["structural_domains"]],
                ["cand_t1_001:A:d1", "cand_t1_001:a:d1"],
            )

        # 2. Exact duplicate lowercase chain "a" or domain "cand_t1_001:a:d1" is rejected.
        with self.subTest(case="exact_duplicate_lowercase_chain_rejected"):
            dup_lower_ch = copy.deepcopy(fixture)
            dup_lower_ch["candidate_targets"][0]["polymer_chains"][0] = (
                _make_chain("cand_t1_001", "a", seq_upper_A, "gemmi_a_dup")
            )
            with self.assertRaisesRegex(ValueError, r"Duplicate chain_id 'a'"):
                bind_dedup_inventory(dup_lower_ch)

        with self.subTest(case="exact_duplicate_lowercase_domain_rejected"):
            dup_lower_dom = copy.deepcopy(fixture)
            dup_lower_dom["candidate_targets"][0]["structural_domains"][0] = (
                _make_domain("cand_t1_001", "a", "d1", 1, 12)
            )
            with self.assertRaisesRegex(
                ValueError,
                r"Duplicate or colliding domain_id 'cand_t1_001:a:d1'",
            ):
                bind_dedup_inventory(dup_lower_dom)

        # 3. Domain case must refer to the exact intended chain and cannot silently bind another.
        with self.subTest(
            case="domain_lowercase_chain_rejected_when_only_uppercase_exists"
        ):
            missing_lower_ch = copy.deepcopy(fixture)
            # candidate_targets[1] only has chain "A"
            missing_lower_ch["candidate_targets"][1]["structural_domains"][0][
                "chain_id"
            ] = "a"
            missing_lower_ch["candidate_targets"][1]["structural_domains"][0][
                "domain_id"
            ] = "cand_t2_001:a:d1"
            with self.assertRaisesRegex(
                ValueError,
                r"chain_id 'a' is not present in candidate_targets\[1\]\.polymer_chains \(\['A'\]\)",
            ):
                bind_dedup_inventory(missing_lower_ch)

        with self.subTest(
            case="domain_prefix_case_mismatch_against_chain_id_rejected"
        ):
            mismatched_prefix = copy.deepcopy(fixture)
            mismatched_prefix["candidate_targets"][0]["structural_domains"][1][
                "chain_id"
            ] = "a"
            mismatched_prefix["candidate_targets"][0]["structural_domains"][1][
                "domain_id"
            ] = "cand_t1_001:A:d2"
            with self.assertRaisesRegex(
                ValueError,
                r"domain_id must start with canonical prefix 'cand_t1_001:a:'",
            ):
                bind_dedup_inventory(mismatched_prefix)

        with self.subTest(
            case="domain_on_chain_a_cannot_use_chain_A_length_bounds"
        ):
            wrong_chain_bounds = copy.deepcopy(fixture)
            # Chain "a" has length 24 while chain "A" has length 25
            wrong_chain_bounds["candidate_targets"][0]["structural_domains"][1] = (
                _make_domain("cand_t1_001", "a", "d1", 1, 25)
            )
            with self.assertRaisesRegex(
                ValueError,
                r"end_seq_position \(25\) exceeds chain 'a' sequence_length \(24\)",
            ):
                bind_dedup_inventory(wrong_chain_bounds)

    def test_residue_position_map_author_numbering_insertion_codes_and_domain_selection(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        seq_25 = fixture["candidate_targets"][0]["polymer_chains"][0]["sequence"]
        self.assertEqual(len(seq_25), 25)

        # 1. Positive: 25-residue chain numbered 101..125 (offset author numbering)
        with self.subTest(case="positive_offset_101_to_125"):
            offset_fx = copy.deepcopy(fixture)
            offset_map = _default_residue_position_map(25, start_auth_seq_id=101)
            offset_fx["candidate_targets"][0]["polymer_chains"][0] = (
                _make_chain(
                    "cand_t1_001",
                    "A",
                    seq_25,
                    "c1A_101_125",
                    residue_position_map=offset_map,
                )
            )
            offset_fx["candidate_targets"][0]["structural_domains"][0] = (
                _make_domain("cand_t1_001", "A", "d1", 1, 25)
            )
            snapshot = copy.deepcopy(offset_fx)
            receipt = bind_dedup_inventory(offset_fx)
            self.assertEqual(offset_fx, snapshot)

            bound_chain = receipt["candidate_targets"][0]["polymer_chains"][0]
            self.assertEqual(
                bound_chain["residue_position_map_verification"],
                "source_attested",
            )
            self.assertEqual(len(bound_chain["residue_position_map"]), 25)
            self.assertEqual(
                bound_chain["residue_position_map"][0],
                {
                    "seq_position": 1,
                    "auth_seq_id": 101,
                    "insertion_code": "",
                    "residue_id": "101:",
                },
            )
            self.assertEqual(
                bound_chain["residue_position_map"][-1],
                {
                    "seq_position": 25,
                    "auth_seq_id": 125,
                    "insertion_code": "",
                    "residue_id": "125:",
                },
            )
            bound_dom = receipt["candidate_targets"][0]["structural_domains"][0]
            self.assertEqual(bound_dom["domain_residue_count"], 25)
            self.assertEqual(len(bound_dom["mapped_residues"]), 25)
            self.assertEqual(
                bound_dom["residue_ranges"][0]["start_residue"]["residue_id"],
                "101:",
            )
            self.assertEqual(
                bound_dom["residue_ranges"][0]["end_residue"]["residue_id"],
                "125:",
            )

        # 2. Positive: negative author numbers, insertion codes ("101:", "101:A", "101:a"),
        # numeric insertion code collisions resolved ((1, "2") -> "1:2" vs (12, "") -> "12:"
        # and (-1, "2") -> "-1:2" vs (-12, "") -> "-12:"), gapped numbering, and
        # non-monotonic author order where position order is derived from
        # residue_position_map order and domain count is derived from selected mapped members.
        custom_25_identities: list[tuple[int, str]] = [
            (-12, ""),
            (-1, "2"),
            (0, ""),
            (101, ""),
            (101, "A"),
            (101, "a"),
            (1, "2"),
            (12, ""),
            (104, ""),
            (110, ""),
            # Gap from 110 to 205, then a reordered block 50..54
            (205, ""),
            (206, ""),
            (207, "B"),
            (208, ""),
            (50, ""),
            (51, ""),
            (52, ""),
            (53, ""),
            (54, ""),
            (301, ""),
            (302, ""),
            (303, ""),
            (304, ""),
            (305, ""),
            (306, "9"),
        ]
        self.assertEqual(len(custom_25_identities), 25)
        custom_25_map = [
            {"auth_seq_id": auth_num, "insertion_code": ins}
            for auth_num, ins in custom_25_identities
        ]

        with self.subTest(
            case="positive_gapped_negative_and_insertion_code_identities"
        ):
            gapped_fx = copy.deepcopy(fixture)
            gapped_fx["candidate_targets"][0]["polymer_chains"][0] = (
                _make_chain(
                    "cand_t1_001",
                    "A",
                    seq_25,
                    "c1A_gapped_ins",
                    residue_position_map=custom_25_map,
                )
            )
            gapped_fx["candidate_targets"][0]["structural_domains"][0] = {
                "domain_id": "cand_t1_001:A:d1",
                "chain_id": "A",
                "residue_ranges": [
                    {"start_seq_position": 1, "end_seq_position": 2},
                    {"start_seq_position": 4, "end_seq_position": 8},
                    {"start_seq_position": 10, "end_seq_position": 15},
                ],
                "domain_coord_sha256": _sha256_ascii("dom_gapped_ins"),
                "boundary_method": "synthetic_domain_parser_v1",
            }
            gapped_snapshot = copy.deepcopy(gapped_fx)
            receipt = bind_dedup_inventory(gapped_fx)
            self.assertEqual(gapped_fx, gapped_snapshot)

            bound_chain_gapped = receipt["candidate_targets"][0][
                "polymer_chains"
            ][0]
            bound_dom = receipt["candidate_targets"][0]["structural_domains"][0]
            # Selected positions: 1..2 (2 members: -12:, -1:2) + 4..8 (5 members: 101:, 101:A, 101:a, 1:2, 12:)
            # + 10..15 (6 members: 110:, 205:, 206:, 207:B, 208:, 50:) = 13
            self.assertEqual(bound_dom["domain_residue_count"], 13)
            self.assertEqual(
                [m["residue_id"] for m in bound_dom["mapped_residues"]],
                [
                    "-12:",
                    "-1:2",
                    "101:",
                    "101:A",
                    "101:a",
                    "1:2",
                    "12:",
                    "110:",
                    "205:",
                    "206:",
                    "207:B",
                    "208:",
                    "50:",
                ],
            )
            self.assertNotEqual(
                bound_chain_gapped["residue_position_map"][0]["residue_id"],
                bound_chain_gapped["residue_position_map"][1]["residue_id"],
            )
            self.assertNotEqual(
                bound_chain_gapped["residue_position_map"][6]["residue_id"],
                bound_chain_gapped["residue_position_map"][7]["residue_id"],
            )
            self.assertEqual(
                bound_chain_gapped["residue_position_map"][0],
                {
                    "seq_position": 1,
                    "auth_seq_id": -12,
                    "insertion_code": "",
                    "residue_id": "-12:",
                },
            )
            self.assertEqual(
                bound_chain_gapped["residue_position_map"][1],
                {
                    "seq_position": 2,
                    "auth_seq_id": -1,
                    "insertion_code": "2",
                    "residue_id": "-1:2",
                },
            )
            self.assertEqual(
                bound_chain_gapped["residue_position_map"][6],
                {
                    "seq_position": 7,
                    "auth_seq_id": 1,
                    "insertion_code": "2",
                    "residue_id": "1:2",
                },
            )
            self.assertEqual(
                bound_chain_gapped["residue_position_map"][7],
                {
                    "seq_position": 8,
                    "auth_seq_id": 12,
                    "insertion_code": "",
                    "residue_id": "12:",
                },
            )
            self.assertEqual(
                bound_dom["residue_ranges"][0]["start_residue"],
                bound_chain_gapped["residue_position_map"][0],
            )
            self.assertEqual(
                bound_dom["residue_ranges"][0]["end_residue"],
                bound_chain_gapped["residue_position_map"][1],
            )
            self.assertEqual(
                bound_dom["residue_ranges"][1]["start_residue"],
                bound_chain_gapped["residue_position_map"][3],
            )
            self.assertEqual(
                bound_dom["residue_ranges"][1]["end_residue"],
                bound_chain_gapped["residue_position_map"][7],
            )
            self.assertEqual(
                bound_dom["residue_ranges"][0]["residue_count"], 2
            )
            self.assertEqual(
                bound_dom["residue_ranges"][1]["residue_count"], 5
            )
            self.assertEqual(
                bound_dom["residue_ranges"][2]["residue_count"], 6
            )

        # 3. Negative: duplicate structural residue identity (auth_seq_id, insertion_code)
        with self.subTest(case="negative_duplicate_residue_identity_blank_ins"):
            dup_id_fx = copy.deepcopy(fixture)
            dup_map = copy.deepcopy(custom_25_map)
            dup_map[6] = {"auth_seq_id": 101, "insertion_code": ""}
            dup_id_fx["candidate_targets"][0]["polymer_chains"][0][
                "residue_position_map"
            ] = dup_map
            with self.assertRaisesRegex(
                ValueError,
                r"Duplicate structural residue identity \(auth_seq_id=101, insertion_code=''\)",
            ):
                bind_dedup_inventory(dup_id_fx)

        with self.subTest(case="negative_duplicate_residue_identity_with_ins"):
            dup_ins_fx = copy.deepcopy(fixture)
            dup_ins_map = copy.deepcopy(custom_25_map)
            dup_ins_map[6] = {"auth_seq_id": 101, "insertion_code": "A"}
            dup_ins_fx["candidate_targets"][0]["polymer_chains"][0][
                "residue_position_map"
            ] = dup_ins_map
            with self.assertRaisesRegex(
                ValueError,
                r"Duplicate structural residue identity \(auth_seq_id=101, insertion_code='A'\)",
            ):
                bind_dedup_inventory(dup_ins_fx)

        with self.subTest(
            case="negative_duplicate_residue_identity_numeric_ins"
        ):
            dup_num_ins_fx = copy.deepcopy(fixture)
            dup_num_ins_map = copy.deepcopy(custom_25_map)
            dup_num_ins_map[8] = {"auth_seq_id": 1, "insertion_code": "2"}
            dup_num_ins_fx["candidate_targets"][0]["polymer_chains"][0][
                "residue_position_map"
            ] = dup_num_ins_map
            with self.assertRaisesRegex(
                ValueError,
                r"Duplicate structural residue identity \(auth_seq_id=1, insertion_code='2'\)",
            ):
                bind_dedup_inventory(dup_num_ins_fx)

        # 4. Negative: unsupported insertion_code representations
        for bad_ins in (" ", "AB", "?", ".", None, 1):
            with self.subTest(
                case="negative_unsupported_insertion_code", bad_ins=bad_ins
            ):
                bad_ins_fx = copy.deepcopy(fixture)
                bad_ins_fx["candidate_targets"][0]["polymer_chains"][0][
                    "residue_position_map"
                ][0]["insertion_code"] = bad_ins
                with self.assertRaisesRegex(
                    ValueError,
                    r"insertion_code must be '' \(blank\) or a single ASCII alphanumeric character",
                ):
                    bind_dedup_inventory(bad_ins_fx)

        # 5. Negative: missing or wrong-length residue_position_map or seq_position order mismatch
        with self.subTest(case="negative_missing_residue_position_map"):
            missing_map_fx = copy.deepcopy(fixture)
            del missing_map_fx["candidate_targets"][0]["polymer_chains"][0][
                "residue_position_map"
            ]
            with self.assertRaisesRegex(
                ValueError,
                r"Missing required keys in candidate_targets\[0\]\.polymer_chains\[0\]: \['residue_position_map'\]",
            ):
                bind_dedup_inventory(missing_map_fx)

        with self.subTest(case="negative_wrong_length_residue_position_map"):
            short_map_fx = copy.deepcopy(fixture)
            short_map_fx["candidate_targets"][0]["polymer_chains"][0][
                "residue_position_map"
            ].pop()
            with self.assertRaisesRegex(
                ValueError,
                r"residue_position_map length \(24\) must equal sequence_length \(25\)",
            ):
                bind_dedup_inventory(short_map_fx)

        with self.subTest(case="negative_seq_position_mismatch"):
            bad_seq_pos_fx = copy.deepcopy(fixture)
            bad_seq_pos_fx["candidate_targets"][0]["polymer_chains"][0][
                "residue_position_map"
            ][0]["seq_position"] = 2
            with self.assertRaisesRegex(
                ValueError,
                r"seq_position \(2\) must equal 1-based mapping index \(1\)",
            ):
                bind_dedup_inventory(bad_seq_pos_fx)

        # 6. Negative: out-of-range sequence positions (e.g. supplying author number 125 as end_seq_position)
        with self.subTest(case="negative_out_of_range_end_seq_position"):
            oob_fx = copy.deepcopy(fixture)
            oob_fx["candidate_targets"][0]["polymer_chains"][0][
                "residue_position_map"
            ] = _default_residue_position_map(25, start_auth_seq_id=101)
            oob_fx["candidate_targets"][0]["structural_domains"][0] = (
                _make_domain("cand_t1_001", "A", "d1", 101, 125)
            )
            with self.assertRaisesRegex(
                ValueError,
                r"end_seq_position \(125\) exceeds chain 'A' sequence_length \(25\)",
            ):
                bind_dedup_inventory(oob_fx)

        with self.subTest(case="negative_zero_start_seq_position"):
            zero_pos_fx = copy.deepcopy(fixture)
            zero_pos_fx["candidate_targets"][0]["structural_domains"][0][
                "residue_ranges"
            ] = [{"start_seq_position": 0, "end_seq_position": 10}]
            with self.assertRaisesRegex(
                ValueError,
                r"start_seq_position must be >= 1",
            ):
                bind_dedup_inventory(zero_pos_fx)

        # 7. Negative: conflicting chain case ("A" vs "a") with distinct residue_position_maps
        with self.subTest(case="negative_conflicting_chain_case_position_map"):
            case_fx = copy.deepcopy(fixture)
            seq_24 = case_fx["candidate_targets"][0]["polymer_chains"][1][
                "sequence"
            ]
            case_fx["candidate_targets"][0]["polymer_chains"] = [
                _make_chain(
                    "cand_t1_001",
                    "A",
                    seq_25,
                    "c1A_101",
                    residue_position_map=_default_residue_position_map(
                        25, start_auth_seq_id=101
                    ),
                ),
                _make_chain(
                    "cand_t1_001",
                    "a",
                    seq_24,
                    "c1a_201",
                    residue_position_map=_default_residue_position_map(
                        24, start_auth_seq_id=201
                    ),
                ),
            ]
            # Domain declared on "a" cannot use length 25 of "A"
            case_fx["candidate_targets"][0]["structural_domains"] = [
                _make_domain("cand_t1_001", "A", "d1", 1, 25),
                _make_domain("cand_t1_001", "a", "d1", 1, 25),
            ]
            with self.assertRaisesRegex(
                ValueError,
                r"end_seq_position \(25\) exceeds chain 'a' sequence_length \(24\)",
            ):
                bind_dedup_inventory(case_fx)

        # 8. Negative: legacy start_resseq / end_resseq field ambiguity is rejected
        with self.subTest(case="negative_legacy_resseq_range_keys_only"):
            legacy_fx = copy.deepcopy(fixture)
            legacy_fx["candidate_targets"][0]["structural_domains"][0][
                "residue_ranges"
            ] = [{"start_resseq": 1, "end_resseq": 25}]
            with self.assertRaisesRegex(
                ValueError,
                r"uses legacy ambiguous resseq range keys \['end_resseq', 'start_resseq'\]",
            ):
                bind_dedup_inventory(legacy_fx)

        with self.subTest(case="negative_legacy_resseq_mixed_with_seq_position"):
            mixed_legacy_fx = copy.deepcopy(fixture)
            mixed_legacy_fx["candidate_targets"][0]["structural_domains"][0][
                "residue_ranges"
            ] = [
                {
                    "start_seq_position": 1,
                    "end_seq_position": 25,
                    "start_resseq": 101,
                }
            ]
            with self.assertRaisesRegex(
                ValueError,
                r"uses legacy ambiguous resseq range keys \['start_resseq'\]",
            ):
                bind_dedup_inventory(mixed_legacy_fx)

    def test_explicit_unresolved_domain_and_development_reference_policies(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        fixture["domain_decomposition_policy"] = {
            "policy_status": "unresolved_pending_freeze",
            "method_name": None,
            "method_version_or_pin": None,
            "parameters_sha256": None,
            "unresolved_reason": (
                "Domain boundary parser pin pending Stage 3 freeze approval."
            ),
        }
        fixture["development_reference_policy"]["onesar_reference_policy"] = {
            "policy_status": "unresolved_pending_freeze",
            "selected_subject_roles": [],
            "unresolved_reason": (
                "1SAR has 5 coordinate-model retained subjects; reference role selection "
                "remains unresolved pending freeze."
            ),
        }

        for cand in fixture["candidate_targets"]:
            cand["domain_assignment_status"] = "unresolved_pending_freeze"
            cand["unresolved_domain_reason"] = (
                "Domain boundaries not yet decomposed."
            )
            cand["structural_domains"] = []

        for dev_entry in fixture["development_exclusions"]:
            dev_entry["domain_assignment_status"] = "unresolved_pending_freeze"
            dev_entry["unresolved_domain_reason"] = (
                "Domain boundaries not yet decomposed."
            )
            dev_entry["structural_domains"] = []
            if dev_entry["accession"] == ONESAR_ACCESSION:
                dev_entry["reference_binding_status"] = (
                    "unresolved_pending_freeze"
                )
                dev_entry["selected_1sar_subject_roles"] = []
                dev_entry["declared_coordinate_sha256s"] = []
                dev_entry["polymer_chains"] = []
                dev_entry["unresolved_reference_reason"] = (
                    "1SAR coordinate subject selection unresolved."
                )

        receipt = bind_dedup_inventory(fixture)
        unresolved = receipt["unresolved_bindings"]
        self.assertIs(unresolved["has_unresolved_bindings"], True)
        self.assertIs(unresolved["domain_decomposition_policy_unresolved"], True)
        self.assertIs(unresolved["round2_reference_policy_unresolved"], False)
        self.assertIs(unresolved["onesar_reference_policy_unresolved"], True)
        self.assertEqual(
            unresolved["candidate_targets_with_unresolved_domains"],
            ["cand_t1_001", "cand_t2_001"],
        )
        self.assertEqual(
            unresolved["development_exclusions_with_unresolved_references"],
            ["1SAR"],
        )
        self.assertEqual(
            len(unresolved["development_exclusions_with_unresolved_domains"]),
            23,
        )

        # Choosing a 1SAR model while onesar_reference_policy is unresolved is rejected
        bad_1sar_choice = copy.deepcopy(fixture)
        bad_1sar_choice["development_reference_policy"][
            "onesar_reference_policy"
        ]["selected_subject_roles"] = ["principal_starting_model"]
        with self.assertRaisesRegex(
            ValueError,
            r"selected_subject_roles must be empty \[\] when policy_status is 'unresolved_pending_freeze'",
        ):
            bind_dedup_inventory(bad_1sar_choice)

        # Inventing domain boundaries while domain_assignment_status is unresolved is rejected
        bad_invented_dom = copy.deepcopy(fixture)
        bad_invented_dom["candidate_targets"][0]["structural_domains"] = [
            _make_domain("cand_t1_001", "A", "d1", 1, 25)
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"structural_domains must be empty \[\] when domain_assignment_status is 'unresolved_pending_freeze'",
        ):
            bind_dedup_inventory(bad_invented_dom)

    def test_onesar_reference_ownership_single_role_multi_role_and_swapped_hash(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        exclusions = load_development_exclusions()
        onesar_sha_by_role: dict[str, str] = {}
        for sha_hex, meta in exclusions["artifact_hash_index"].items():
            if meta["pdb_id"] == ONESAR_ACCESSION and meta["artifact_role"].startswith(
                "1sar_"
            ):
                role_suffix = meta["artifact_role"][len("1sar_") :]
                if role_suffix in ALLOWED_ONESAR_COORDINATE_SUBJECT_ROLES:
                    onesar_sha_by_role[role_suffix] = sha_hex

        self.assertEqual(
            set(onesar_sha_by_role.keys()),
            set(ALLOWED_ONESAR_COORDINATE_SUBJECT_ROLES),
        )

        # 1. Selecting 2 or all 5 authoritative 1SAR roles with one 1SAR:A chain is
        # rejected for unsupported per-model ownership in the accession-owned schema.
        for multi_roles in (
            [
                "principal_starting_model",
                "deposited_reference_only",
            ],
            list(ALLOWED_ONESAR_COORDINATE_SUBJECT_ROLES),
        ):
            with self.subTest(
                case="multi_role_policy_and_entry_rejected",
                role_count=len(multi_roles),
            ):
                multi_fx = copy.deepcopy(fixture)
                multi_shas = [onesar_sha_by_role[r] for r in multi_roles]
                multi_fx["development_reference_policy"][
                    "onesar_reference_policy"
                ]["selected_subject_roles"] = list(multi_roles)
                onesar_entry = next(
                    e
                    for e in multi_fx["development_exclusions"]
                    if e["accession"] == ONESAR_ACCESSION
                )
                onesar_entry["selected_1sar_subject_roles"] = list(multi_roles)
                onesar_entry["declared_coordinate_sha256s"] = list(multi_shas)
                with self.assertRaisesRegex(
                    ValueError,
                    r"supports only a single bound 1SAR coordinate subject role.*without per-model ownership",
                ):
                    bind_dedup_inventory(multi_fx)

            with self.subTest(
                case="multi_role_dev_entry_only_rejected",
                role_count=len(multi_roles),
            ):
                entry_multi_fx = copy.deepcopy(fixture)
                onesar_entry = next(
                    e
                    for e in entry_multi_fx["development_exclusions"]
                    if e["accession"] == ONESAR_ACCESSION
                )
                onesar_entry["selected_1sar_subject_roles"] = list(multi_roles)
                onesar_entry["declared_coordinate_sha256s"] = [
                    onesar_sha_by_role[r] for r in multi_roles
                ]
                with self.assertRaisesRegex(
                    ValueError,
                    r"for 1SAR supports only a single bound coordinate subject role and hash.*without per-model ownership",
                ):
                    bind_dedup_inventory(entry_multi_fx)

        # 2. Every one of the 5 allowed 1SAR coordinate roles individually passes
        # with its matching authoritative hash.
        for role in ALLOWED_ONESAR_COORDINATE_SUBJECT_ROLES:
            with self.subTest(case="single_role_passes", role=role):
                single_fx = copy.deepcopy(fixture)
                expected_sha = onesar_sha_by_role[role]
                single_fx["development_reference_policy"][
                    "onesar_reference_policy"
                ]["selected_subject_roles"] = [role]
                onesar_entry = next(
                    e
                    for e in single_fx["development_exclusions"]
                    if e["accession"] == ONESAR_ACCESSION
                )
                onesar_entry["selected_1sar_subject_roles"] = [role]
                onesar_entry["declared_coordinate_sha256s"] = [expected_sha]

                receipt = bind_dedup_inventory(single_fx)
                self.assertIs(
                    receipt["unresolved_bindings"]["has_unresolved_bindings"],
                    False,
                )
                self.assertIs(
                    receipt["unresolved_bindings"][
                        "onesar_reference_policy_unresolved"
                    ],
                    False,
                )
                bound_1sar = next(
                    e
                    for e in receipt["development_exclusions"]
                    if e["accession"] == ONESAR_ACCESSION
                )
                self.assertEqual(
                    bound_1sar["selected_1sar_subject_roles"], [role]
                )
                self.assertEqual(
                    bound_1sar["declared_coordinate_sha256s"], [expected_sha]
                )

        # 3. Swapped 1SAR role/hash is rejected.
        with self.subTest(case="swapped_1sar_role_and_hash_rejected"):
            swapped_fx = copy.deepcopy(fixture)
            swapped_fx["development_reference_policy"][
                "onesar_reference_policy"
            ]["selected_subject_roles"] = ["principal_starting_model"]
            onesar_entry = next(
                e
                for e in swapped_fx["development_exclusions"]
                if e["accession"] == ONESAR_ACCESSION
            )
            onesar_entry["selected_1sar_subject_roles"] = [
                "principal_starting_model"
            ]
            onesar_entry["declared_coordinate_sha256s"] = [
                onesar_sha_by_role["deposited_reference_only"]
            ]
            with self.assertRaisesRegex(
                ValueError,
                r"do not match committed 1SAR coordinate hashes",
            ):
                bind_dedup_inventory(swapped_fx)

        # 4. Explicit unresolved 1SAR reference policy remains unresolved while
        # Round-2 references and domain decomposition are explicit_bound.
        with self.subTest(case="explicit_unresolved_1sar_only"):
            unres_1sar_fx = copy.deepcopy(fixture)
            unres_1sar_fx["development_reference_policy"][
                "onesar_reference_policy"
            ] = {
                "policy_status": "unresolved_pending_freeze",
                "selected_subject_roles": [],
                "unresolved_reason": (
                    "1SAR coordinate model selection deferred pending freeze."
                ),
            }
            onesar_entry = next(
                e
                for e in unres_1sar_fx["development_exclusions"]
                if e["accession"] == ONESAR_ACCESSION
            )
            onesar_entry["reference_binding_status"] = (
                "unresolved_pending_freeze"
            )
            onesar_entry["selected_1sar_subject_roles"] = []
            onesar_entry["declared_coordinate_sha256s"] = []
            onesar_entry["polymer_chains"] = []
            onesar_entry["unresolved_reference_reason"] = (
                "1SAR reference model selection unresolved."
            )
            onesar_entry["domain_assignment_status"] = (
                "unresolved_pending_freeze"
            )
            onesar_entry["structural_domains"] = []
            onesar_entry["unresolved_domain_reason"] = (
                "1SAR domain boundaries deferred until 1SAR coordinate role is selected."
            )

            receipt = bind_dedup_inventory(unres_1sar_fx)
            unres = receipt["unresolved_bindings"]
            self.assertIs(unres["has_unresolved_bindings"], True)
            self.assertIs(unres["onesar_reference_policy_unresolved"], True)
            self.assertIs(unres["round2_reference_policy_unresolved"], False)
            self.assertEqual(
                unres["development_exclusions_with_unresolved_references"],
                ["1SAR"],
            )

    def test_rejects_forged_readiness_and_overclaimed_coverage_attestations(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()

        # Overclaiming verified/complete parent-model coverage is rejected
        for bad_cov in ("verified", "complete", "locally_byte_verified"):
            with self.subTest(bad_cov=bad_cov):
                overclaimed = copy.deepcopy(fixture)
                overclaimed["parent_model_coverage_attestation"] = bad_cov
                with self.assertRaisesRegex(
                    ValueError,
                    r"parent_model_coverage_attestation must be one of",
                ):
                    bind_dedup_inventory(overclaimed)

        # Forged status or dedup readiness claims at top level, nested, or kwargs
        forged_flags = [
            ("held_out_enrolled", True),
            ("frozen_result_free", True),
            ("execution_authorized", True),
            ("outcomes_included", True),
            ("sequence_fold_dedup_verified", True),
            ("registration_status", "frozen_result_free"),
            ("selected_identifier", "cand_t1_001"),
            ("selected_provider", "openai"),
            ("cohort_disjointness_verified", True),
            ("mmseqs2_screen_executed", True),
            ("usalign_screen_executed", True),
            ("parent_model_coverage_verified", True),
            ("inventory_completeness_verified", True),
            ("residue_position_map_verified", True),
            ("cartesian_pair_products_built", True),
        ]
        for key, val in forged_flags:
            with self.subTest(location="top_level", key=key):
                bad_top = copy.deepcopy(fixture)
                bad_top[key] = val
                with self.assertRaises(ValueError):
                    bind_dedup_inventory(bad_top)

            with self.subTest(location="nested_candidate", key=key):
                bad_nested = copy.deepcopy(fixture)
                bad_nested["candidate_targets"][0][key] = val
                with self.assertRaises(ValueError):
                    bind_dedup_inventory(bad_nested)

            with self.subTest(location="extra_kwargs", key=key):
                with self.assertRaises(ValueError):
                    bind_dedup_inventory(fixture, **{key: val})


class TestDedupComparisonPlan(unittest.TestCase):
    """Focused unit tests for Stage 3 U02 deduplication comparison planning (Task 1600)."""

    @staticmethod
    def _rehash_plan(plan: dict[str, Any]) -> dict[str, Any]:
        rehashed = copy.deepcopy(plan)
        rehashed["product_set_digests"] = {
            "target_to_development_pairs_sha256": canonical_json_sha256(
                {"items": rehashed["target_to_development_pairs"]}
            ),
            "in_cohort_target_pairs_sha256": canonical_json_sha256(
                {"items": rehashed["in_cohort_target_pairs"]}
            ),
            "mmseqs2_sequence_comparisons_sha256": canonical_json_sha256(
                {"items": rehashed["mmseqs2_sequence_comparisons"]}
            ),
            "usalign_chain_chain_comparisons_sha256": canonical_json_sha256(
                {"items": rehashed["usalign_chain_chain_comparisons"]}
            ),
            "usalign_domain_domain_comparisons_sha256": canonical_json_sha256(
                {"items": rehashed["usalign_domain_domain_comparisons"]}
            ),
        }
        without_self = {
            k: v
            for k, v in rehashed.items()
            if k != "dedup_pair_plan_receipt_sha256"
        }
        rehashed["dedup_pair_plan_receipt_sha256"] = canonical_json_sha256(
            without_self
        )
        return rehashed

    def test_valid_two_candidate_all23_dev_plan_screens_directions_levels_and_immutability(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        snapshot = copy.deepcopy(fixture)
        raw_inv_bytes = canonical_json_bytes(fixture)
        expected_inv_sha = canonical_json_sha256(fixture)

        plan_from_mapping = plan_dedup_comparisons(
            fixture,
            expected_inventory_sha256=expected_inv_sha,
        )
        self.assertEqual(fixture, snapshot)

        plan_from_bytes = plan_dedup_comparisons(
            raw_inv_bytes,
            expected_inventory_sha256=expected_inv_sha,
        )
        self.assertEqual(
            canonical_json_bytes(plan_from_mapping),
            canonical_json_bytes(plan_from_bytes),
        )

        self.assertEqual(plan_from_bytes["schema"], DEDUP_PAIR_PLAN_SCHEMA)
        self.assertEqual(
            plan_from_bytes["stage3_status"], DEDUP_PAIR_PLAN_STAGE3_STATUS
        )
        self.assertEqual(
            plan_from_bytes["comparison_plan_status"],
            DEDUP_COMPARISON_PLAN_STATUS,
        )
        self.assertEqual(
            plan_from_bytes["domain_comparison_plan_status"],
            "explicit_bound",
        )
        self.assertEqual(
            plan_from_bytes["canonical_inventory_sha256"], expected_inv_sha
        )
        self.assertEqual(
            plan_from_bytes["raw_inventory_sha256"], expected_inv_sha
        )

        # Result-free and non-execution invariants
        self.assertEqual(
            plan_from_bytes["registration_status"], REGISTRATION_STATUS
        )
        self.assertIs(plan_from_bytes["held_out_enrolled"], False)
        self.assertIs(plan_from_bytes["frozen_result_free"], False)
        self.assertIs(plan_from_bytes["execution_authorized"], False)
        self.assertIs(plan_from_bytes["outcomes_included"], False)
        self.assertIs(plan_from_bytes["sequence_fold_dedup_verified"], False)
        self.assertIsNone(plan_from_bytes["selected_identifier"])

        scope = plan_from_bytes["coverage_and_verification_scope"]
        self.assertEqual(
            scope["parent_model_coverage_attestation"], "source_attested"
        )
        self.assertEqual(
            scope["effective_parent_model_coverage"], "source_attested"
        )
        self.assertIs(scope["has_unassessed_parent_model_coverage"], False)
        self.assertIs(scope["parent_model_coverage_verified"], False)
        self.assertIs(scope["inventory_completeness_verified"], False)
        self.assertIs(
            scope["omitted_parent_chains_detectable_from_inventory_only"],
            False,
        )
        self.assertIs(scope["residue_position_map_verified"], False)
        self.assertIs(scope["mmseqs2_screen_executed"], False)
        self.assertIs(scope["usalign_screen_executed"], False)
        self.assertIs(scope["scores_parsed"], False)
        self.assertIs(scope["cohort_disjointness_verified"], False)
        self.assertIs(scope["disjointness_verified"], False)
        self.assertIs(scope["dedup_passed"], False)
        self.assertIs(scope["screen_passed"], False)
        self.assertIs(scope["ready_for_enrollment"], False)

        # Verify exact counts for the 2-candidate + 23-dev fixture:
        # - Candidate 0 (cand_t1_001, 1ABC): chain A (len 25, eligible), chain B (len 24, short), 2 domains
        # - Candidate 1 (cand_t2_001, 2DEF): chain A (len 26, eligible), 2 domains
        # - Development exclusions: 22 Round-2 controls (each 1 chain of len 25 + 1 domain),
        #   plus 1SAR (1 chain of len 24 + 1 domain)
        counts = plan_from_bytes["counts"]
        self.assertEqual(counts["target_to_development_accession_pairs"], 46)
        self.assertEqual(counts["in_cohort_accession_pairs"], 1)
        self.assertEqual(counts["total_accession_pairs"], 47)
        self.assertEqual(counts["target_to_development_eligible_chain_pairs"], 44)
        self.assertEqual(counts["in_cohort_eligible_chain_pairs"], 1)
        self.assertEqual(counts["total_eligible_chain_pairs"], 45)
        self.assertEqual(counts["mmseqs2_primary_bidirectional_comparisons"], 45)
        self.assertEqual(
            counts["mmseqs2_domain_coverage_guard_left_to_right_comparisons"],
            45,
        )
        self.assertEqual(
            counts["mmseqs2_domain_coverage_guard_right_to_left_comparisons"],
            45,
        )
        self.assertEqual(
            counts["mmseqs2_domain_coverage_guard_comparisons"], 90
        )
        self.assertEqual(counts["mmseqs2_sequence_comparisons"], 135)
        self.assertEqual(
            counts["usalign_chain_chain_target_to_development_comparisons"], 69
        )
        self.assertEqual(
            counts["usalign_chain_chain_in_cohort_comparisons"], 2
        )
        self.assertEqual(counts["usalign_chain_chain_comparisons"], 71)
        self.assertEqual(
            counts["usalign_domain_domain_target_to_development_comparisons"],
            92,
        )
        self.assertEqual(
            counts["usalign_domain_domain_in_cohort_comparisons"], 4
        )
        self.assertEqual(counts["usalign_domain_domain_comparisons"], 96)
        self.assertEqual(counts["usalign_chain_domain_comparisons"], 0)
        self.assertEqual(counts["total_comparison_products"], 302)

        # Length-24 chains ('cand_t1_001:B' and '1SAR:A') must be absent from MMseqs2
        # sequence comparisons but present in US-align chain_chain comparisons.
        mmseqs_chains = {
            c["left_structural_chain_id"]
            for c in plan_from_bytes["mmseqs2_sequence_comparisons"]
        } | {
            c["right_structural_chain_id"]
            for c in plan_from_bytes["mmseqs2_sequence_comparisons"]
        }
        self.assertNotIn("cand_t1_001:B", mmseqs_chains)
        self.assertNotIn("1SAR:A", mmseqs_chains)
        self.assertIn("cand_t1_001:A", mmseqs_chains)
        self.assertIn("cand_t2_001:A", mmseqs_chains)

        # Check MMseqs2 screen modes and directions on the in-cohort pair ('cand_t1_001:A', 'cand_t2_001:A')
        in_cohort_mmseqs = [
            c
            for c in plan_from_bytes["mmseqs2_sequence_comparisons"]
            if c["pair_scope"] == "in_cohort"
        ]
        self.assertEqual(len(in_cohort_mmseqs), 3)
        by_mode_dir = {
            (c["screen_mode"], c["direction"]): c for c in in_cohort_mmseqs
        }
        self.assertEqual(
            set(by_mode_dir.keys()),
            {
                ("primary_bidirectional", "bidirectional"),
                ("domain_coverage_guard", "left_to_right"),
                ("domain_coverage_guard", "right_to_left"),
            },
        )
        primary_rec = by_mode_dir[("primary_bidirectional", "bidirectional")]
        self.assertEqual(primary_rec["cov_mode"], 0)
        self.assertEqual(primary_rec["coverage"], 0.80)
        self.assertEqual(primary_rec["min_seq_id"], 0.30)
        self.assertEqual(
            primary_rec["query_structural_chain_id"], "cand_t1_001:A"
        )
        self.assertEqual(
            primary_rec["target_structural_chain_id"], "cand_t2_001:A"
        )

        guard_ltr = by_mode_dir[("domain_coverage_guard", "left_to_right")]
        self.assertEqual(guard_ltr["cov_mode"], 1)
        self.assertEqual(guard_ltr["coverage"], 0.50)
        self.assertEqual(
            guard_ltr["query_structural_chain_id"], "cand_t1_001:A"
        )
        self.assertEqual(
            guard_ltr["target_structural_chain_id"], "cand_t2_001:A"
        )

        guard_rtl = by_mode_dir[("domain_coverage_guard", "right_to_left")]
        self.assertEqual(guard_rtl["cov_mode"], 1)
        self.assertEqual(guard_rtl["coverage"], 0.50)
        self.assertEqual(
            guard_rtl["query_structural_chain_id"], "cand_t2_001:A"
        )
        self.assertEqual(
            guard_rtl["target_structural_chain_id"], "cand_t1_001:A"
        )

        # Short chains ('cand_t1_001:B' and '1SAR:A') are retained in US-align chain_chain
        cc_chains = {
            c["left_structural_chain_id"]
            for c in plan_from_bytes["usalign_chain_chain_comparisons"]
        } | {
            c["right_structural_chain_id"]
            for c in plan_from_bytes["usalign_chain_chain_comparisons"]
        }
        self.assertIn("cand_t1_001:B", cc_chains)
        self.assertIn("1SAR:A", cc_chains)
        self.assertTrue(
            all(
                c["comparison_level"] == "chain_chain"
                for c in plan_from_bytes["usalign_chain_chain_comparisons"]
            )
        )
        self.assertTrue(
            all(
                d["comparison_level"] == "domain_domain"
                for d in plan_from_bytes["usalign_domain_domain_comparisons"]
            )
        )

        # Verify plan receipt both as Mapping and as canonical JSON bytes
        verified_map = verify_dedup_comparison_plan(
            plan_from_bytes,
            inventory_source=raw_inv_bytes,
            expected_inventory_sha256=expected_inv_sha,
        )
        self.assertEqual(verified_map, plan_from_bytes)

        verified_bytes = verify_dedup_comparison_plan(
            canonical_json_bytes(plan_from_bytes),
            inventory_source=fixture,
            expected_inventory_sha256=expected_inv_sha,
        )
        self.assertEqual(verified_bytes, plan_from_bytes)

        # Wrong expected_inventory_sha256 fails closed
        with self.assertRaisesRegex(
            ValueError, r"expected_inventory_sha256 mismatch"
        ):
            verify_dedup_comparison_plan(
                plan_from_bytes,
                inventory_source=raw_inv_bytes,
                expected_inventory_sha256="0" * 64,
            )

    def test_rejects_omitted_extra_duplicate_reversed_alias_and_cross_level_products(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)

        # 1. Omitted (missing) product in each of the 5 product lists
        for list_name in (
            "target_to_development_pairs",
            "in_cohort_target_pairs",
            "mmseqs2_sequence_comparisons",
            "usalign_chain_chain_comparisons",
            "usalign_domain_domain_comparisons",
        ):
            with self.subTest(case="omitted_product", list_name=list_name):
                omitted = copy.deepcopy(plan)
                omitted[list_name].pop()
                omitted = self._rehash_plan(omitted)
                with self.assertRaisesRegex(
                    ValueError,
                    rf"plan_receipt\.{list_name} is missing 1 expected comparison product",
                ):
                    verify_dedup_comparison_plan(
                        omitted, inventory_source=raw_inv_bytes
                    )

        # Omitting specifically the right_to_left direction of domain_coverage_guard fails closed
        with self.subTest(case="omitted_domain_coverage_guard_reverse_direction"):
            omitted_rtl = copy.deepcopy(plan)
            omitted_rtl["mmseqs2_sequence_comparisons"] = [
                c
                for c in omitted_rtl["mmseqs2_sequence_comparisons"]
                if not (
                    c["pair_scope"] == "in_cohort"
                    and c["screen_mode"] == "domain_coverage_guard"
                    and c["direction"] == "right_to_left"
                )
            ]
            omitted_rtl = self._rehash_plan(omitted_rtl)
            with self.assertRaisesRegex(
                ValueError,
                r"mmseqs2_sequence_comparisons is missing 1 expected comparison product",
            ):
                verify_dedup_comparison_plan(
                    omitted_rtl, inventory_source=raw_inv_bytes
                )

        # 2. Duplicate product in each of the 5 product lists
        for list_name in (
            "target_to_development_pairs",
            "in_cohort_target_pairs",
            "mmseqs2_sequence_comparisons",
            "usalign_chain_chain_comparisons",
            "usalign_domain_domain_comparisons",
        ):
            with self.subTest(case="duplicate_product", list_name=list_name):
                dup = copy.deepcopy(plan)
                dup[list_name].append(copy.deepcopy(dup[list_name][0]))
                dup = self._rehash_plan(dup)
                with self.assertRaisesRegex(
                    ValueError,
                    rf"plan_receipt\.{list_name} contains duplicate comparison product",
                ):
                    verify_dedup_comparison_plan(
                        dup, inventory_source=raw_inv_bytes
                    )

        # 3. Extra unexpected products (in-cohort target pair and MMseqs2 comparison for a short 24-residue chain)
        with self.subTest(case="extra_in_cohort_pair"):
            extra_inc = copy.deepcopy(plan)
            fake_pair = copy.deepcopy(extra_inc["in_cohort_target_pairs"][0])
            fake_pair["right_target_id"] = "cand_t3_999"
            fake_pair["right_accession"] = "9ZZZ"
            fake_pair["pair_key"] = [
                "in_cohort",
                fake_pair["left_target_id"],
                fake_pair["left_accession"],
                "cand_t3_999",
                "9ZZZ",
            ]
            extra_inc["in_cohort_target_pairs"].append(fake_pair)
            extra_inc = self._rehash_plan(extra_inc)
            with self.assertRaisesRegex(
                ValueError,
                r"in_cohort_target_pairs contains 1 extra unexpected comparison product",
            ):
                verify_dedup_comparison_plan(
                    extra_inc, inventory_source=raw_inv_bytes
                )

        with self.subTest(case="extra_mmseqs2_comparison_for_short_24_residue_chain"):
            extra_mm = copy.deepcopy(plan)
            fake_mm = copy.deepcopy(extra_mm["mmseqs2_sequence_comparisons"][0])
            fake_mm["left_chain_id"] = "B"
            fake_mm["left_structural_chain_id"] = "cand_t1_001:B"
            fake_mm["query_chain_id"] = "B"
            fake_mm["query_structural_chain_id"] = "cand_t1_001:B"
            fake_mm["comparison_key"] = [
                "mmseqs2_sequence",
                fake_mm["pair_scope"],
                fake_mm["screen_mode"],
                fake_mm["direction"],
                "cand_t1_001:B",
                fake_mm["right_structural_chain_id"],
                "cand_t1_001:B",
                fake_mm["target_structural_chain_id"],
            ]
            extra_mm["mmseqs2_sequence_comparisons"].append(fake_mm)
            extra_mm = self._rehash_plan(extra_mm)
            with self.assertRaisesRegex(
                ValueError,
                r"mmseqs2_sequence_comparisons contains 1 extra unexpected comparison product",
            ):
                verify_dedup_comparison_plan(
                    extra_mm, inventory_source=raw_inv_bytes
                )

        # 4. Reversed-alias products in all product collections
        with self.subTest(case="reversed_alias_target_to_development_pair"):
            rev_t2d = copy.deepcopy(plan)
            p0 = rev_t2d["target_to_development_pairs"][0]
            orig_cacc, orig_dacc = (
                p0["candidate_accession"],
                p0["development_accession"],
            )
            p0["candidate_target_id"] = orig_dacc
            p0["candidate_accession"] = orig_dacc
            p0["development_accession"] = orig_cacc
            p0["pair_key"] = [
                "target_to_development",
                orig_dacc,
                orig_dacc,
                orig_cacc,
            ]
            rev_t2d = self._rehash_plan(rev_t2d)
            with self.assertRaisesRegex(
                ValueError, r"reversed-alias product"
            ):
                verify_dedup_comparison_plan(
                    rev_t2d, inventory_source=raw_inv_bytes
                )

        with self.subTest(case="reversed_alias_in_cohort_pair"):
            rev_inc = copy.deepcopy(plan)
            inc0 = rev_inc["in_cohort_target_pairs"][0]
            l_tid, l_acc, r_tid, r_acc = (
                inc0["left_target_id"],
                inc0["left_accession"],
                inc0["right_target_id"],
                inc0["right_accession"],
            )
            inc0["left_target_id"], inc0["right_target_id"] = r_tid, l_tid
            inc0["left_accession"], inc0["right_accession"] = r_acc, l_acc
            inc0["pair_key"] = ["in_cohort", r_tid, r_acc, l_tid, l_acc]
            rev_inc = self._rehash_plan(rev_inc)
            with self.assertRaisesRegex(
                ValueError, r"reversed-alias product"
            ):
                verify_dedup_comparison_plan(
                    rev_inc, inventory_source=raw_inv_bytes
                )

        with self.subTest(case="reversed_alias_mmseqs2_primary_bidirectional"):
            rev_mm = copy.deepcopy(plan)
            for item in rev_mm["mmseqs2_sequence_comparisons"]:
                if (
                    item["pair_scope"] == "in_cohort"
                    and item["screen_mode"] == "primary_bidirectional"
                ):
                    l_sc = item["left_structural_chain_id"]
                    r_sc = item["right_structural_chain_id"]
                    item["left_structural_chain_id"] = r_sc
                    item["right_structural_chain_id"] = l_sc
                    item["query_structural_chain_id"] = r_sc
                    item["target_structural_chain_id"] = l_sc
                    item["comparison_key"] = [
                        "mmseqs2_sequence",
                        "in_cohort",
                        "primary_bidirectional",
                        "bidirectional",
                        r_sc,
                        l_sc,
                        r_sc,
                        l_sc,
                    ]
                    break
            rev_mm = self._rehash_plan(rev_mm)
            with self.assertRaisesRegex(
                ValueError, r"reversed-alias product"
            ):
                verify_dedup_comparison_plan(
                    rev_mm, inventory_source=raw_inv_bytes
                )

        with self.subTest(case="reversed_alias_usalign_chain_chain"):
            rev_cc = copy.deepcopy(plan)
            cc0 = rev_cc["usalign_chain_chain_comparisons"][0]
            l_sc = cc0["left_structural_chain_id"]
            r_sc = cc0["right_structural_chain_id"]
            cc0["left_structural_chain_id"] = r_sc
            cc0["right_structural_chain_id"] = l_sc
            cc0["comparison_key"] = [
                "usalign_chain_chain",
                cc0["pair_scope"],
                "chain_chain",
                r_sc,
                l_sc,
            ]
            rev_cc = self._rehash_plan(rev_cc)
            with self.assertRaisesRegex(
                ValueError, r"reversed-alias product"
            ):
                verify_dedup_comparison_plan(
                    rev_cc, inventory_source=raw_inv_bytes
                )

        with self.subTest(case="reversed_alias_usalign_domain_domain"):
            rev_dd = copy.deepcopy(plan)
            dd0 = rev_dd["usalign_domain_domain_comparisons"][0]
            l_dom = dd0["left_domain_id"]
            r_dom = dd0["right_domain_id"]
            dd0["left_domain_id"] = r_dom
            dd0["right_domain_id"] = l_dom
            dd0["comparison_key"] = [
                "usalign_domain_domain",
                dd0["pair_scope"],
                "domain_domain",
                r_dom,
                l_dom,
            ]
            rev_dd = self._rehash_plan(rev_dd)
            with self.assertRaisesRegex(
                ValueError, r"reversed-alias product"
            ):
                verify_dedup_comparison_plan(
                    rev_dd, inventory_source=raw_inv_bytes
                )

        # 5. Cross-level chain_domain comparison is rejected
        with self.subTest(case="cross_level_chain_domain_rejected"):
            bad_level = copy.deepcopy(plan)
            bad_level["usalign_chain_chain_comparisons"][0][
                "comparison_level"
            ] = "chain_domain"
            bad_level = self._rehash_plan(bad_level)
            with self.assertRaisesRegex(
                ValueError,
                r"do not invent cross-level chain_domain comparisons",
            ):
                verify_dedup_comparison_plan(
                    bad_level, inventory_source=raw_inv_bytes
                )

        # 6. Malformed empty, short, overlong, or non-string product keys fail closed
        # with contextual ValueError (never IndexError) while positive unchanged receipt passes (#1435).
        verified_unchanged = verify_dedup_comparison_plan(
            plan, inventory_source=raw_inv_bytes
        )
        self.assertEqual(verified_unchanged, plan)

        for bad_t2d_key, expected_pattern in (
            (
                [],
                r"plan_receipt\.target_to_development_pairs\[0\]\.pair_key must have exactly 4 string fields, got 0",
            ),
            (
                ["target_to_development"],
                r"plan_receipt\.target_to_development_pairs\[0\]\.pair_key must have exactly 4 string fields, got 1",
            ),
            (
                ["target_to_development", "cand_t1_001", "1ABC"],
                r"plan_receipt\.target_to_development_pairs\[0\]\.pair_key must have exactly 4 string fields, got 3",
            ),
            (
                ["target_to_development", "cand_t1_001", "1ABC", "1A00", "EXTRA"],
                r"plan_receipt\.target_to_development_pairs\[0\]\.pair_key must have exactly 4 string fields, got 5",
            ),
            (
                ["target_to_development", "", "1ABC", "1A00"],
                r"plan_receipt\.target_to_development_pairs\[0\]\.pair_key\[1\] must be a non-empty string",
            ),
            (
                ["target_to_development", "cand_t1_001", "1ABC", 123],
                r"plan_receipt\.target_to_development_pairs\[0\]\.pair_key must be a 4-element list of non-empty strings",
            ),
            (
                ["target_to_development", "cand_t1_001", "1ABC", "9ZZZ"],
                r"plan_receipt\.target_to_development_pairs\[0\]\.pair_key .* does not match semantic fields",
            ),
        ):
            with self.subTest(
                case="malformed_target_to_development_pair_key",
                bad_t2d_key=bad_t2d_key,
            ):
                bad_t2d = copy.deepcopy(plan)
                bad_t2d["target_to_development_pairs"][0]["pair_key"] = (
                    bad_t2d_key
                )
                bad_t2d = self._rehash_plan(bad_t2d)
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    verify_dedup_comparison_plan(
                        bad_t2d, inventory_source=raw_inv_bytes
                    )

        for list_name, key_field, expected_len, bad_key in (
            ("in_cohort_target_pairs", "pair_key", 5, []),
            ("in_cohort_target_pairs", "pair_key", 5, ["in_cohort", "cand_t1_001"]),
            (
                "in_cohort_target_pairs",
                "pair_key",
                5,
                ["in_cohort", "cand_t1_001", "1ABC", "cand_t2_001", "2DEF", "EXTRA"],
            ),
            ("mmseqs2_sequence_comparisons", "comparison_key", 8, []),
            (
                "mmseqs2_sequence_comparisons",
                "comparison_key",
                8,
                ["mmseqs2_sequence", "in_cohort"],
            ),
            (
                "mmseqs2_sequence_comparisons",
                "comparison_key",
                8,
                ["a"] * 9,
            ),
            ("usalign_chain_chain_comparisons", "comparison_key", 5, []),
            (
                "usalign_chain_chain_comparisons",
                "comparison_key",
                5,
                ["usalign_chain_chain", "in_cohort"],
            ),
            (
                "usalign_chain_chain_comparisons",
                "comparison_key",
                5,
                ["a"] * 6,
            ),
            ("usalign_domain_domain_comparisons", "comparison_key", 5, []),
            (
                "usalign_domain_domain_comparisons",
                "comparison_key",
                5,
                ["usalign_domain_domain", "in_cohort"],
            ),
            (
                "usalign_domain_domain_comparisons",
                "comparison_key",
                5,
                ["a"] * 6,
            ),
        ):
            with self.subTest(
                case="malformed_sibling_product_key",
                list_name=list_name,
                bad_len=len(bad_key),
            ):
                bad_sib = copy.deepcopy(plan)
                bad_sib[list_name][0][key_field] = bad_key
                bad_sib = self._rehash_plan(bad_sib)
                with self.assertRaisesRegex(
                    ValueError,
                    rf"plan_receipt\.{list_name}\[0\]\.{key_field} must have exactly {expected_len} string fields, got {len(bad_key)}",
                ):
                    verify_dedup_comparison_plan(
                        bad_sib, inventory_source=raw_inv_bytes
                    )

    def test_entirely_omitted_source_chain_preserves_unassessed_coverage_and_never_invents_domains(
        self,
    ) -> None:
        # Build a synthetic 2-chain Gemmi parent coordinate structure (chains "A" and "B",
        # each 25 residues), then supply an inventory for cand_t1_001 that ENTIRELY OMITS
        # chain "B" from polymer_chains.
        st = gemmi.Structure()
        model = gemmi.Model("1")
        for ch_name in ("A", "B"):
            ch = gemmi.Chain(ch_name)
            for idx in range(1, 26):
                res = gemmi.Residue()
                res.name = "ALA"
                res.seqid = gemmi.SeqId(idx, " ")
                atom = gemmi.Atom()
                atom.name = "CA"
                atom.element = gemmi.Element("C")
                atom.pos = gemmi.Position(float(idx), 0.0, 0.0)
                res.add_atom(atom)
                ch.add_residue(res)
            model.add_chain(ch)
        st.add_model(model)
        self.assertEqual([ch.name for ch in st[0]], ["A", "B"])

        fixture = _build_valid_inventory_fixture()
        seq_25 = "A" * 25
        # Omit chain "B" from cand_t1_001 and mark its parent_model_coverage="unassessed"
        fixture["candidate_targets"][0]["parent_model_coverage"] = "unassessed"
        fixture["candidate_targets"][0]["polymer_chains"] = [
            _make_chain("cand_t1_001", "A", seq_25, "only_chain_A_declared")
        ]
        fixture["candidate_targets"][0]["structural_domains"] = [
            _make_domain("cand_t1_001", "A", "d1", 1, 25)
        ]

        plan = plan_dedup_comparisons(fixture)
        scope = plan["coverage_and_verification_scope"]
        self.assertEqual(
            scope["parent_model_coverage_attestation"], "source_attested"
        )
        self.assertEqual(
            scope["effective_parent_model_coverage"], "unassessed"
        )
        self.assertIs(scope["has_unassessed_parent_model_coverage"], True)
        self.assertEqual(
            scope["candidate_parent_model_coverage_by_target"]["cand_t1_001"],
            "unassessed",
        )
        self.assertIs(scope["parent_model_coverage_verified"], False)
        self.assertIs(scope["inventory_completeness_verified"], False)
        self.assertIs(
            scope["omitted_parent_chains_detectable_from_inventory_only"],
            False,
        )

        # Omitted chain B does not appear anywhere in the derived plan
        all_planned_chains = {
            c["left_structural_chain_id"]
            for c in plan["usalign_chain_chain_comparisons"]
        } | {
            c["right_structural_chain_id"]
            for c in plan["usalign_chain_chain_comparisons"]
        }
        self.assertNotIn("cand_t1_001:B", all_planned_chains)

        # When domain decomposition is unresolved, plan_dedup_comparisons does NOT invent domain boundaries
        unresolved_dom_fx = copy.deepcopy(fixture)
        unresolved_dom_fx["domain_decomposition_policy"] = {
            "policy_status": "unresolved_pending_freeze",
            "method_name": None,
            "method_version_or_pin": None,
            "parameters_sha256": None,
            "unresolved_reason": "Domain decomposition pending freeze.",
        }
        for cand in unresolved_dom_fx["candidate_targets"]:
            cand["domain_assignment_status"] = "unresolved_pending_freeze"
            cand["unresolved_domain_reason"] = "Pending domain freeze."
            cand["structural_domains"] = []
        for dev in unresolved_dom_fx["development_exclusions"]:
            dev["domain_assignment_status"] = "unresolved_pending_freeze"
            dev["unresolved_domain_reason"] = "Pending domain freeze."
            dev["structural_domains"] = []

        unresolved_dom_plan = plan_dedup_comparisons(unresolved_dom_fx)
        self.assertEqual(
            unresolved_dom_plan["domain_comparison_plan_status"],
            "unresolved_pending_freeze",
        )
        self.assertEqual(
            unresolved_dom_plan["usalign_domain_domain_comparisons"], []
        )
        self.assertEqual(
            unresolved_dom_plan["counts"]["usalign_domain_domain_comparisons"],
            0,
        )

    def test_deterministic_canonical_ordering_across_input_permutations(
        self,
    ) -> None:
        fixture_a = _build_valid_inventory_fixture()
        fixture_b = copy.deepcopy(fixture_a)
        fixture_b["candidate_targets"].reverse()
        fixture_b["development_exclusions"].reverse()
        for cand in fixture_b["candidate_targets"]:
            cand["polymer_chains"].reverse()
            cand["structural_domains"].reverse()

        plan_a = plan_dedup_comparisons(fixture_a)
        plan_b = plan_dedup_comparisons(fixture_b)

        for key in (
            "counts",
            "product_set_digests",
            "target_to_development_pairs",
            "in_cohort_target_pairs",
            "mmseqs2_sequence_comparisons",
            "usalign_chain_chain_comparisons",
            "usalign_domain_domain_comparisons",
        ):
            self.assertEqual(plan_a[key], plan_b[key])

    def test_48_target_operational_bound_supported_and_oversized_inputs_fail_closed(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        seq_25 = "ACDEFGHIKLMNPQRSTVWYACDEF"

        def _make_candidate_n(idx: int) -> dict[str, Any]:
            # Generate distinct valid 4-character PDB accessions '2A00'..'2B99' not in exclusions
            hundreds = idx // 26
            letter = chr(ord("A") + (idx % 26))
            acc = f"8{letter}{hundreds:02d}"
            tid = f"cand_t{(idx % 4) + 1}_{idx:03d}"
            tier = TIER_IDS[idx % 4]
            return {
                "target_id": tid,
                "accession": acc,
                "tier_id": tier,
                "parent_model_sha256": _sha256_ascii(f"cand_model_48:{idx}"),
                "parent_model_coverage": "source_attested",
                "polymer_chains": [
                    _make_chain(tid, "A", seq_25, f"c48_{idx}_A"),
                ],
                "domain_assignment_status": "explicit_bound",
                "structural_domains": [
                    _make_domain(tid, "A", "d1", 1, 25),
                ],
            }

        cohort_48 = copy.deepcopy(fixture)
        cohort_48["candidate_targets"] = [
            _make_candidate_n(i) for i in range(MAX_PLAN_CANDIDATE_TARGETS)
        ]
        plan_48 = plan_dedup_comparisons(cohort_48)
        self.assertEqual(plan_48["counts"]["candidate_target_count"], 48)
        self.assertEqual(
            plan_48["counts"]["target_to_development_accession_pairs"],
            48 * 23,
        )
        self.assertEqual(
            plan_48["counts"]["in_cohort_accession_pairs"],
            (48 * 47) // 2,
        )

        # 49 candidate targets exceeds MAX_PLAN_CANDIDATE_TARGETS (48) and fails closed
        cohort_49 = copy.deepcopy(cohort_48)
        cohort_49["candidate_targets"].append(_make_candidate_n(48))
        with self.assertRaisesRegex(
            ValueError,
            r"candidate_targets count \(49\) exceeds operational bound 1\.\.48",
        ):
            plan_dedup_comparisons(cohort_49)

        # Oversized chains per owner (> MAX_PLAN_CHAINS_PER_OWNER = 32) fails closed
        too_many_chains = copy.deepcopy(fixture)
        too_many_chains["candidate_targets"][0]["polymer_chains"] = [
            _make_chain(
                "cand_t1_001",
                f"C{i}",
                seq_25,
                f"many_{i}",
            )
            for i in range(MAX_PLAN_CHAINS_PER_OWNER + 1)
        ]
        too_many_chains["candidate_targets"][0]["structural_domains"] = [
            _make_domain("cand_t1_001", "C0", "d1", 1, 25)
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"polymer_chains count \(33\) exceeds operational bound MAX_PLAN_CHAINS_PER_OWNER \(32\)",
        ):
            plan_dedup_comparisons(too_many_chains)

    def test_derived_status_fields_and_forged_readiness_claims_are_not_caller_authoritative(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)

        # 1. Tampering with derived string/dict status fields (even with recomputed self-hash) fails closed
        for status_key, bad_val in (
            ("stage3_status", "dedup_inventory_source_attested_not_screened_not_enrolled"),
            ("comparison_plan_status", "executed_and_verified"),
            ("domain_comparison_plan_status", "unresolved_pending_freeze"),
        ):
            with self.subTest(tampered_status_key=status_key):
                tampered = copy.deepcopy(plan)
                tampered[status_key] = bad_val
                tampered = self._rehash_plan(tampered)
                with self.assertRaisesRegex(
                    ValueError,
                    rf"plan_receipt\.{status_key} is derived and not caller-authoritative",
                ):
                    verify_dedup_comparison_plan(
                        tampered, inventory_source=raw_inv_bytes
                    )

        # 2. Tampering with coverage_and_verification_scope attestation string fails closed
        with self.subTest(case="tampered_effective_parent_model_coverage"):
            tampered_cov = copy.deepcopy(plan)
            tampered_cov["coverage_and_verification_scope"][
                "effective_parent_model_coverage"
            ] = "unassessed"
            tampered_cov = self._rehash_plan(tampered_cov)
            with self.assertRaisesRegex(
                ValueError,
                r"plan_receipt\.coverage_and_verification_scope is derived and not caller-authoritative",
            ):
                verify_dedup_comparison_plan(
                    tampered_cov, inventory_source=raw_inv_bytes
                )

        # 3. Forged readiness/execution/enrollment boolean flags fail closed
        for forged_flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "sequence_fold_dedup_verified",
            "parent_model_coverage_verified",
            "inventory_completeness_verified",
            "residue_position_map_verified",
            "mmseqs2_screen_executed",
            "usalign_screen_executed",
            "scores_parsed",
            "cohort_disjointness_verified",
            "disjointness_verified",
            "dedup_passed",
            "screen_passed",
            "ready_for_enrollment",
        ):
            with self.subTest(forged_flag=forged_flag):
                forged = copy.deepcopy(plan)
                if forged_flag in forged["coverage_and_verification_scope"]:
                    forged["coverage_and_verification_scope"][
                        forged_flag
                    ] = True
                else:
                    forged[forged_flag] = True
                with self.assertRaises(ValueError):
                    verify_dedup_comparison_plan(
                        forged, inventory_source=raw_inv_bytes
                    )


class TestMMseqs2SequenceScreenParser(unittest.TestCase):
    """Focused tests for the Stage 3 MMseqs2 bounded TSV evidence parser and verifier (Task 1601)."""

    @staticmethod
    def _build_subject_inventory_from_fixture(
        fixture: Mapping[str, Any],
    ) -> tuple[list[dict[str, Any]], str]:
        subjects: list[dict[str, Any]] = []
        for owner_list in (
            fixture["candidate_targets"],
            fixture["development_exclusions"],
        ):
            for owner in owner_list:
                for ch in owner["polymer_chains"]:
                    seq = str(ch["sequence"])
                    if len(seq) < MIN_SEQUENCE_CHAIN_LENGTH:
                        continue
                    subjects.append(
                        {
                            "structural_chain_id": str(
                                ch["structural_chain_id"]
                            ),
                            "sequence_length": len(seq),
                            "sequence_sha256": _sha256_ascii(seq),
                            "chain_coord_sha256": str(ch["chain_coord_sha256"]),
                        }
                    )
        subjects_sha = canonical_json_sha256({"subjects": subjects})
        return subjects, subjects_sha

    @classmethod
    def _make_invocation(
        cls,
        *,
        invocation_id: str,
        screen_mode: str,
        direction: str,
        subjects: list[dict[str, Any]],
        subjects_sha: str,
        raw_tsv_bytes: bytes = b"",
        pair_scope: str = "all_planned_scopes",
        conversion_mode: str = "separate_convertalis",
        search_completed: bool = True,
        search_return_code: int = 0,
        conversion_completed: bool = True,
        conversion_return_code: int = 0,
        extra_search_flags: list[str] | None = None,
    ) -> dict[str, Any]:
        cov_str = "0.80" if screen_mode == "primary_bidirectional" else "0.50"
        cov_mode_str = "0" if screen_mode == "primary_bidirectional" else "1"
        extra_flags = list(extra_search_flags or [])
        bin_sha = _sha256_ascii("mmseqs2_binary_pin_v1")
        raw_tsv_sha = hashlib.sha256(raw_tsv_bytes).hexdigest()
        if search_completed and search_return_code == 0:
            search_res_sha: str | None = (
                raw_tsv_sha
                if conversion_mode == "integrated_easy_search"
                else _sha256_ascii(f"search_result_db:{invocation_id}")
            )
        else:
            search_res_sha = None

        if conversion_mode == "separate_convertalis":
            search_argv = [
                "mmseqs",
                "search",
                "queryDB",
                "targetDB",
                "resultDB",
                "tmpDir",
                "--min-seq-id",
                "0.30",
                "-c",
                cov_str,
                "--cov-mode",
                cov_mode_str,
                *extra_flags,
            ]
            conv_argv = [
                "mmseqs",
                "convertalis",
                "queryDB",
                "targetDB",
                "resultDB",
                "out.tsv",
                "--format-output",
                MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC,
            ]
        else:
            search_argv = [
                "mmseqs",
                "easy-search",
                "query.fasta",
                "target.fasta",
                "out.tsv",
                "tmpDir",
                "--min-seq-id",
                "0.30",
                "-c",
                cov_str,
                "--cov-mode",
                cov_mode_str,
                "--format-output",
                MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC,
                *extra_flags,
            ]
            conv_argv = list(search_argv)

        return {
            "invocation_id": invocation_id,
            "screen_mode": screen_mode,
            "direction": direction,
            "pair_scope": pair_scope,
            "query_subject_inventory": copy.deepcopy(subjects),
            "query_subject_inventory_sha256": subjects_sha,
            "target_subject_inventory": copy.deepcopy(subjects),
            "target_subject_inventory_sha256": subjects_sha,
            "search_command_provenance": {
                "argv": search_argv,
                "binary_sha256": bin_sha,
                "binary_version": "MMseqs2-15.6f452",
                "completion_receipt": {
                    "completed": search_completed,
                    "return_code": search_return_code,
                    "result_db_or_output_sha256": search_res_sha,
                },
            },
            "conversion_command_provenance": {
                "conversion_mode": conversion_mode,
                "argv": conv_argv,
                "binary_sha256": bin_sha,
                "binary_version": "MMseqs2-15.6f452",
                "input_search_result_sha256": search_res_sha,
                "format_contract": MMSEQS2_TSV_FORMAT_CONTRACT,
                "value_scale": MMSEQS2_REQUIRED_VALUE_SCALE,
                "completion_receipt": {
                    "completed": conversion_completed,
                    "return_code": conversion_return_code,
                    "output_tsv_sha256": raw_tsv_sha,
                },
            },
            "raw_tsv_bytes": raw_tsv_bytes,
            "raw_tsv_sha256": raw_tsv_sha,
        }

    @staticmethod
    def _rehash_screen_receipt(receipt: dict[str, Any]) -> dict[str, Any]:
        without_sha = {
            k: v
            for k, v in receipt.items()
            if k != "mmseqs2_screen_receipt_sha256"
        }
        receipt["mmseqs2_screen_receipt_sha256"] = canonical_json_sha256(
            without_sha
        )
        return receipt

    def test_u02_boundary_predicates_and_high_identity_low_coverage(
        self,
    ) -> None:
        # 1. Primary bidirectional (--min-seq-id 0.30 -c 0.80 --cov-mode 0):
        #    blocks iff fident >= 0.30 AND qcov >= 0.80 AND tcov >= 0.80.
        self.assertIs(
            compute_mmseqs2_row_blocks_disjointness(
                screen_mode="primary_bidirectional",
                fident=0.30,
                qcov=0.80,
                tcov=0.80,
            ),
            True,
        )
        for f_val, q_val, t_val in (
            (0.2999, 0.80, 0.80),
            (0.30, 0.7999, 0.80),
            (0.30, 0.80, 0.7999),
            # High identity (0.95) with low coverage does not block primary_bidirectional
            (0.95, 0.60, 0.60),
            (0.95, 0.85, 0.45),
            (0.95, 0.45, 0.85),
        ):
            with self.subTest(
                screen="primary_bidirectional",
                fident=f_val,
                qcov=q_val,
                tcov=t_val,
            ):
                self.assertIs(
                    compute_mmseqs2_row_blocks_disjointness(
                        screen_mode="primary_bidirectional",
                        fident=f_val,
                        qcov=q_val,
                        tcov=t_val,
                    ),
                    False,
                )

        # 2. Domain-coverage guard (--min-seq-id 0.30 -c 0.50 --cov-mode 1):
        #    blocks iff fident >= 0.30 AND tcov >= 0.50 (even when qcov is low).
        self.assertIs(
            compute_mmseqs2_row_blocks_disjointness(
                screen_mode="domain_coverage_guard",
                fident=0.30,
                qcov=0.15,
                tcov=0.50,
            ),
            True,
        )
        self.assertIs(
            compute_mmseqs2_row_blocks_disjointness(
                screen_mode="domain_coverage_guard",
                fident=0.95,
                qcov=0.25,
                tcov=0.85,
            ),
            True,
        )
        for f_val, q_val, t_val in (
            (0.2999, 0.95, 0.50),
            (0.30, 0.95, 0.4999),
            (0.95, 0.90, 0.4999),
        ):
            with self.subTest(
                screen="domain_coverage_guard",
                fident=f_val,
                qcov=q_val,
                tcov=t_val,
            ):
                self.assertIs(
                    compute_mmseqs2_row_blocks_disjointness(
                        screen_mode="domain_coverage_guard",
                        fident=f_val,
                        qcov=q_val,
                        tcov=t_val,
                    ),
                    False,
                )

    def test_empty_completed_vs_incomplete_invocations_and_asymmetric_domain_guard(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)
        subjects, subjects_sha = self._build_subject_inventory_from_fixture(
            fixture
        )

        # 1. All 3 screen/direction invocations completed with empty TSV (0 hits reported):
        #    Covers all 135 planned comparisons, yet keeps all verification/disjointness/pass
        #    flags False because execution, native output witness, search-completeness settings,
        #    and US-align remain unverified.
        bundle_all_empty = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": True,
            "invocations": [
                self._make_invocation(
                    invocation_id="inv_primary_bi",
                    screen_mode="primary_bidirectional",
                    direction="bidirectional",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=b"",
                ),
                self._make_invocation(
                    invocation_id="inv_guard_ltr",
                    screen_mode="domain_coverage_guard",
                    direction="left_to_right",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=b"",
                ),
                self._make_invocation(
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
        receipt = evaluate_mmseqs2_sequence_screen(
            bundle_all_empty,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertEqual(receipt["schema"], MMSEQS2_SCREEN_RECEIPT_SCHEMA)
        self.assertEqual(receipt["stage3_status"], MMSEQS2_PARSER_STAGE3_STATUS)
        self.assertEqual(receipt["mmseqs2_parser_status"], MMSEQS2_PARSER_STATUS)
        self.assertEqual(
            receipt["mmseqs2_screen_coverage_status"],
            "declared_complete_all_planned_comparisons_covered",
        )
        self.assertEqual(
            receipt["mmseqs2_overall_assessment_status"],
            "no_blocking_hits_in_declared_completed_invocations_unverified_pending_search_settings_and_usalign",
        )
        self.assertEqual(
            receipt["mmseqs2_search_settings_status"],
            MMSEQS2_SEARCH_SETTINGS_STATUS,
        )
        self.assertEqual(
            receipt["native_output_format_contract"][
                "native_output_witness_status"
            ],
            MMSEQS2_NATIVE_OUTPUT_WITNESS_STATUS,
        )
        self.assertIs(
            receipt["native_output_format_contract"]["native_format_verified"],
            False,
        )
        self.assertEqual(receipt["counts"]["planned_mmseqs2_comparisons"], 135)
        self.assertEqual(receipt["counts"]["covered_mmseqs2_comparisons"], 135)
        self.assertEqual(
            receipt["counts"]["unassessed_mmseqs2_comparisons"], 0
        )
        self.assertEqual(receipt["counts"]["blocking_mmseqs2_comparisons"], 0)
        self.assertEqual(
            receipt["counts"]["no_eligible_chains_accession_pairs"], 2
        )
        self.assertEqual(receipt["blocking_comparison_keys"], [])
        self.assertEqual(receipt["unassessed_comparison_keys"], [])

        # All readiness/execution/disjointness/enrollment flags remain False
        for flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "sequence_fold_dedup_verified",
        ):
            self.assertIs(receipt[flag], False)
        self.assertIsNone(receipt["selected_identifier"])
        for scope_flag in (
            "execution_verified",
            "native_format_verified",
            "search_completeness_verified",
            "mmseqs2_screen_executed",
            "usalign_screen_executed",
            "scores_parsed",
            "cohort_disjointness_verified",
            "disjointness_verified",
            "dedup_passed",
            "screen_passed",
            "ready_for_enrollment",
        ):
            self.assertIs(
                receipt["coverage_and_verification_scope"][scope_flag], False
            )

        # Verify receipt as Mapping and as canonical JSON bytes
        verified_map = verify_mmseqs2_sequence_screen_receipt(
            receipt,
            evidence_bundle=bundle_all_empty,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertEqual(verified_map, receipt)
        verified_bytes = verify_mmseqs2_sequence_screen_receipt(
            canonical_json_bytes(receipt),
            evidence_bundle=bundle_all_empty,
            plan_receipt=canonical_json_bytes(plan),
            inventory_source=raw_inv_bytes,
        )
        self.assertEqual(verified_bytes, receipt)

        # 2. Missing reverse direction (right_to_left omitted) leaves 45 comparisons unassessed
        bundle_missing_rtl = copy.deepcopy(bundle_all_empty)
        bundle_missing_rtl["invocations"] = bundle_missing_rtl["invocations"][
            :2
        ]
        receipt_missing_rtl = evaluate_mmseqs2_sequence_screen(
            bundle_missing_rtl,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertEqual(
            receipt_missing_rtl["mmseqs2_screen_coverage_status"],
            "incomplete_missing_planned_comparisons",
        )
        self.assertEqual(
            receipt_missing_rtl["mmseqs2_overall_assessment_status"],
            "unassessed_incomplete_screen_coverage",
        )
        self.assertEqual(
            receipt_missing_rtl["counts"]["covered_mmseqs2_comparisons"], 90
        )
        self.assertEqual(
            receipt_missing_rtl["counts"]["unassessed_mmseqs2_comparisons"], 45
        )
        self.assertEqual(
            len(receipt_missing_rtl["unassessed_comparison_keys"]), 45
        )

        # 3. Conversion success alone cannot prove search completion when search failed
        bundle_search_failed = copy.deepcopy(bundle_all_empty)
        bundle_search_failed["invocations"][2] = self._make_invocation(
            invocation_id="inv_guard_rtl_incomplete_search",
            screen_mode="domain_coverage_guard",
            direction="right_to_left",
            subjects=subjects,
            subjects_sha=subjects_sha,
            raw_tsv_bytes=b"",
            search_completed=False,
            search_return_code=1,
            conversion_completed=True,
            conversion_return_code=0,
        )
        receipt_search_failed = evaluate_mmseqs2_sequence_screen(
            bundle_search_failed,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertIs(
            receipt_search_failed["invocation_summaries"][2][
                "invocation_completed"
            ],
            False,
        )
        self.assertEqual(
            receipt_search_failed["counts"]["unassessed_mmseqs2_comparisons"],
            45,
        )
        self.assertEqual(
            receipt_search_failed["mmseqs2_overall_assessment_status"],
            "unassessed_incomplete_screen_coverage",
        )

        # 4. Asymmetric domain-coverage guard and same pair across legitimate screens:
        #    Pair ('cand_t1_001:A', 'cand_t2_001:A') is non-blocking in primary_bidirectional
        #    (fident=0.45, qcov=0.80, tcov=0.20) and non-blocking in domain_coverage_guard
        #    left_to_right (tcov=0.20 < 0.50), but BLOCKS in domain_coverage_guard
        #    right_to_left ('cand_t2_001:A' -> 'cand_t1_001:A', fident=0.45, qcov=0.20, tcov=0.80).
        prim_tsv = b"cand_t1_001:A\tcand_t2_001:A\t0.45\t0.80\t0.20\n"
        ltr_tsv = b"cand_t1_001:A\tcand_t2_001:A\t0.45\t0.80\t0.20\n"
        rtl_tsv = b"cand_t2_001:A\tcand_t1_001:A\t0.45\t0.20\t0.80\n"
        bundle_asymmetric = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": True,
            "invocations": [
                self._make_invocation(
                    invocation_id="inv_primary_bi",
                    screen_mode="primary_bidirectional",
                    direction="bidirectional",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=prim_tsv,
                ),
                self._make_invocation(
                    invocation_id="inv_guard_ltr",
                    screen_mode="domain_coverage_guard",
                    direction="left_to_right",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=ltr_tsv,
                ),
                self._make_invocation(
                    invocation_id="inv_guard_rtl",
                    screen_mode="domain_coverage_guard",
                    direction="right_to_left",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=rtl_tsv,
                ),
            ],
        }
        receipt_asym = evaluate_mmseqs2_sequence_screen(
            bundle_asymmetric,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertEqual(
            receipt_asym["mmseqs2_overall_assessment_status"],
            "blocked_by_mmseqs2_sequence_similarity",
        )
        self.assertEqual(
            receipt_asym["counts"]["reported_alignment_rows"], 3
        )
        self.assertEqual(
            receipt_asym["counts"]["blocking_mmseqs2_comparisons"], 1
        )
        self.assertEqual(
            receipt_asym["blocking_comparison_keys"],
            [
                [
                    "mmseqs2_sequence",
                    "in_cohort",
                    "domain_coverage_guard",
                    "right_to_left",
                    "cand_t1_001:A",
                    "cand_t2_001:A",
                    "cand_t2_001:A",
                    "cand_t1_001:A",
                ]
            ],
        )
        in_cohort_summary = [
            s
            for s in receipt_asym["pair_screen_summaries"]
            if s["pair_scope"] == "in_cohort"
        ][0]
        self.assertEqual(
            in_cohort_summary["primary_bidirectional_status"],
            "covered_no_blocking_hit",
        )
        self.assertEqual(
            in_cohort_summary["domain_coverage_guard_left_to_right_status"],
            "covered_no_blocking_hit",
        )
        self.assertEqual(
            in_cohort_summary["domain_coverage_guard_right_to_left_status"],
            "blocked_by_hit",
        )
        self.assertEqual(
            in_cohort_summary["pair_mmseqs2_status"],
            "blocked_by_mmseqs2_hit",
        )

    def test_malformed_tsv_wrong_hashes_contradictory_argv_and_search_settings(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)
        subjects, subjects_sha = self._build_subject_inventory_from_fixture(
            fixture
        )
        allowed_ids = {s["structural_chain_id"] for s in subjects}
        first_prim_comp = next(
            c
            for c in plan["mmseqs2_sequence_comparisons"]
            if c["screen_mode"] == "primary_bidirectional"
        )
        valid_query_id = str(first_prim_comp["query_structural_chain_id"])
        valid_target_id = str(first_prim_comp["target_structural_chain_id"])

        # 1. Direct TSV parser rejections: percent form, >1.0, <0.0, NaN/Inf, wrong col count,
        #    header row, comment row, duplicate (query, target), unknown subject, engineering limits.
        for bad_tsv, err_regex in (
            (
                f"{valid_query_id}\t{valid_target_id}\t30.0\t0.80\t0.80\n".encode(
                    "ascii"
                ),
                r"must be in fractional range \[0\.0, 1\.0\] \(percent-scaled or >1 values are forbidden\)",
            ),
            (
                f"{valid_query_id}\t{valid_target_id}\t30%\t0.80\t0.80\n".encode(
                    "ascii"
                ),
                r"not percent form",
            ),
            (
                f"{valid_query_id}\t{valid_target_id}\t-0.01\t0.80\t0.80\n".encode(
                    "ascii"
                ),
                r"negative value",
            ),
            (
                f"{valid_query_id}\t{valid_target_id}\tNaN\t0.80\t0.80\n".encode(
                    "ascii"
                ),
                r"must be finite \(not NaN or Inf\)",
            ),
            (
                f"{valid_query_id}\t{valid_target_id}\t0.30\t0.80\n".encode(
                    "ascii"
                ),
                r"must have exactly 5 tab-separated columns",
            ),
            (
                b"query\ttarget\tfident\tqcov\ttcov\n",
                r"header row is forbidden",
            ),
            (
                f"# comment\n{valid_query_id}\t{valid_target_id}\t0.30\t0.80\t0.80\n".encode(
                    "ascii"
                ),
                r"comment lines .* are forbidden",
            ),
            (
                (
                    f"{valid_query_id}\t{valid_target_id}\t0.25\t0.80\t0.80\n"
                    f"{valid_query_id}\t{valid_target_id}\t0.25\t0.80\t0.80\n"
                ).encode("ascii"),
                r"duplicate alignment row for \(query, target\) pair",
            ),
            (
                f"cand_t1_001:B\t{valid_target_id}\t0.25\t0.80\t0.80\n".encode(
                    "ascii"
                ),
                r"query subject 'cand_t1_001:B' is not in the invocation's declared query_subject_inventory",
            ),
            (
                ("A" * (MAX_MMSEQS2_TSV_FIELD_CHARS + 1)).encode("ascii")
                + f"\t{valid_target_id}\t0.25\t0.80\t0.80\n".encode("ascii"),
                r"exceeds engineering limit MAX_MMSEQS2_TSV_FIELD_CHARS",
            ),
            (
                ("A" * (MAX_MMSEQS2_TSV_LINE_CHARS + 1)).encode("ascii")
                + b"\n",
                r"exceeds engineering limit MAX_MMSEQS2_TSV_LINE_CHARS",
            ),
        ):
            with self.subTest(bad_tsv=bad_tsv[:40]):
                with self.assertRaisesRegex(ValueError, err_regex):
                    parse_mmseqs2_tsv_bytes(
                        bad_tsv,
                        allowed_query_chain_ids=allowed_ids,
                        allowed_target_chain_ids=allowed_ids,
                        screen_mode="primary_bidirectional",
                    )

        # 2. Wrong raw_tsv_sha256 or altered summary counts (declared_row_count / declared_blocking_hit_count)
        base_bundle = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": True,
            "invocations": [
                self._make_invocation(
                    invocation_id="inv_primary_bi",
                    screen_mode="primary_bidirectional",
                    direction="bidirectional",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=f"{valid_query_id}\t{valid_target_id}\t0.35\t0.85\t0.85\n".encode(
                        "ascii"
                    ),
                )
            ],
        }
        wrong_sha_bundle = copy.deepcopy(base_bundle)
        wrong_sha_bundle["invocations"][0]["raw_tsv_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, r"raw_tsv_bytes_sha256 mismatch"):
            evaluate_mmseqs2_sequence_screen(
                wrong_sha_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        wrong_summary_bundle = copy.deepcopy(base_bundle)
        wrong_summary_bundle["invocations"][0][
            "declared_blocking_hit_count"
        ] = 0
        with self.assertRaisesRegex(
            ValueError,
            r"declared_blocking_hit_count \(0\) does not match recomputed TSV blocking_hit_count \(1\)",
        ):
            evaluate_mmseqs2_sequence_screen(
                wrong_summary_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # 3. Tampering with a receipt's recomputed blocking status or counts fails verification
        valid_receipt = evaluate_mmseqs2_sequence_screen(
            base_bundle,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        tampered_receipt = copy.deepcopy(valid_receipt)
        tampered_receipt["blocking_comparison_keys"] = []
        tampered_receipt["counts"]["blocking_mmseqs2_comparisons"] = 0
        tampered_receipt = self._rehash_screen_receipt(tampered_receipt)
        with self.assertRaisesRegex(
            ValueError,
            r"screen_receipt\.counts does not match deterministic re-evaluation",
        ):
            verify_mmseqs2_sequence_screen_receipt(
                tampered_receipt,
                evidence_bundle=base_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # 4. Contradictory/duplicate argv flags and unknown CLI options fail closed,
        #    while completeness-affecting flags (-s, -e, --max-seqs) are recorded as unresolved.
        dup_flag_bundle = copy.deepcopy(base_bundle)
        dup_flag_bundle["invocations"][0]["search_command_provenance"][
            "argv"
        ].extend(["--min-seq-id", "0.50"])
        with self.assertRaisesRegex(
            ValueError,
            r"duplicate or contradictory CLI option '--min-seq-id'",
        ):
            evaluate_mmseqs2_sequence_screen(
                dup_flag_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        wrong_mode_argv_bundle = copy.deepcopy(base_bundle)
        wrong_mode_argv_bundle["invocations"][0]["search_command_provenance"][
            "argv"
        ] = [
            "mmseqs",
            "search",
            "qDB",
            "tDB",
            "rDB",
            "tmp",
            "--min-seq-id",
            "0.30",
            "-c",
            "0.50",
            "--cov-mode",
            "1",
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"for screen_mode='primary_bidirectional' must specify -c 0\.80 --cov-mode 0",
        ):
            evaluate_mmseqs2_sequence_screen(
                wrong_mode_argv_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        unknown_opt_bundle = copy.deepcopy(base_bundle)
        unknown_opt_bundle["invocations"][0]["search_command_provenance"][
            "argv"
        ].extend(["--unknown-search-flag", "1"])
        with self.assertRaisesRegex(
            ValueError,
            r"unsupported or unrecognized MMseqs2 CLI option '--unknown-search-flag'",
        ):
            evaluate_mmseqs2_sequence_screen(
                unknown_opt_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        completeness_flags_bundle = copy.deepcopy(base_bundle)
        completeness_flags_bundle["invocations"][0] = self._make_invocation(
            invocation_id="inv_with_s_e_maxseqs",
            screen_mode="primary_bidirectional",
            direction="bidirectional",
            subjects=subjects,
            subjects_sha=subjects_sha,
            raw_tsv_bytes=b"",
            extra_search_flags=["-s", "7.5", "-e", "0.001", "--max-seqs", "300"],
        )
        comp_receipt = evaluate_mmseqs2_sequence_screen(
            completeness_flags_bundle,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertEqual(
            comp_receipt["mmseqs2_search_settings_status"],
            "unresolved_pending_freeze",
        )
        self.assertIs(
            comp_receipt["search_settings_provenance"][
                "search_completeness_verified"
            ],
            False,
        )
        self.assertEqual(
            comp_receipt["search_settings_provenance"][
                "observed_completeness_affecting_flags_by_invocation"
            ]["inv_with_s_e_maxseqs"],
            {"-s": "7.5", "-e": "0.001", "--max-seqs": "300"},
        )

    def test_command_lineage_positional_roles_and_integrated_easy_search_consistency(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)
        subjects, subjects_sha = self._build_subject_inventory_from_fixture(
            fixture
        )
        base_bundle = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": True,
            "invocations": [
                self._make_invocation(
                    invocation_id="inv_primary_bi",
                    screen_mode="primary_bidirectional",
                    direction="bidirectional",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=b"",
                )
            ],
        }

        # 1. Missing (< 4) and extra (> 4) positional roles in search, convertalis, and easy-search
        missing_pos_search = copy.deepcopy(base_bundle)
        missing_pos_search["invocations"][0]["search_command_provenance"][
            "argv"
        ] = [
            "mmseqs",
            "search",
            "queryDB",
            "targetDB",
            "resultDB",
            "--min-seq-id",
            "0.30",
            "-c",
            "0.80",
            "--cov-mode",
            "0",
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"for subcommand 'search' must have exactly 4 positional arguments \['query_db', 'target_db', 'result_db', 'tmp_dir'\], got 3",
        ):
            evaluate_mmseqs2_sequence_screen(
                missing_pos_search,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        extra_pos_search = copy.deepcopy(base_bundle)
        extra_pos_search["invocations"][0]["search_command_provenance"][
            "argv"
        ].append("extraPositionalToken")
        with self.assertRaisesRegex(
            ValueError,
            r"for subcommand 'search' must have exactly 4 positional arguments \['query_db', 'target_db', 'result_db', 'tmp_dir'\], got 5",
        ):
            evaluate_mmseqs2_sequence_screen(
                extra_pos_search,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        missing_pos_conv = copy.deepcopy(base_bundle)
        missing_pos_conv["invocations"][0]["conversion_command_provenance"][
            "argv"
        ] = [
            "mmseqs",
            "convertalis",
            "queryDB",
            "targetDB",
            "out.tsv",
            "--format-output",
            MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC,
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"for subcommand 'convertalis' must have exactly 4 positional arguments \['query_db', 'target_db', 'result_db', 'output_tsv'\], got 3",
        ):
            evaluate_mmseqs2_sequence_screen(
                missing_pos_conv,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        extra_pos_easy = copy.deepcopy(base_bundle)
        extra_pos_easy["invocations"][0] = self._make_invocation(
            invocation_id="inv_easy_extra_pos",
            screen_mode="primary_bidirectional",
            direction="bidirectional",
            subjects=subjects,
            subjects_sha=subjects_sha,
            raw_tsv_bytes=b"",
            conversion_mode="integrated_easy_search",
            extra_search_flags=["extraPositionalArg"],
        )
        with self.assertRaisesRegex(
            ValueError,
            r"for subcommand 'easy-search' must have exactly 4 positional arguments \['query_input', 'target_input', 'output_tsv', 'tmp_dir'\], got 5",
        ):
            evaluate_mmseqs2_sequence_screen(
                extra_pos_easy,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # 2. Swallowed option tokens (e.g. ["--threads", "--min-seq-id", "0.2"] or ["--threads=--min-seq-id"]),
        #    invalid --threads ("0", "abc"), --format-output on separate search, and duplicate '=' options
        swallowed_opt_bundle = copy.deepcopy(base_bundle)
        swallowed_opt_bundle["invocations"][0]["search_command_provenance"][
            "argv"
        ].extend(["--threads", "--min-seq-id", "0.2"])
        with self.assertRaisesRegex(
            ValueError,
            r"option '--threads' has option-like value token '--min-seq-id' \(missing or swallowed option argument\)",
        ):
            evaluate_mmseqs2_sequence_screen(
                swallowed_opt_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        swallowed_eq_bundle = copy.deepcopy(base_bundle)
        swallowed_eq_bundle["invocations"][0]["search_command_provenance"][
            "argv"
        ].append("--threads=--min-seq-id")
        with self.assertRaisesRegex(
            ValueError,
            r"option '--threads' has option-like value token '--min-seq-id' \(missing or swallowed option argument\)",
        ):
            evaluate_mmseqs2_sequence_screen(
                swallowed_eq_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        for bad_threads in ("0", "abc"):
            with self.subTest(bad_threads=bad_threads):
                bad_threads_bundle = copy.deepcopy(base_bundle)
                bad_threads_bundle["invocations"][0][
                    "search_command_provenance"
                ]["argv"].extend(["--threads", bad_threads])
                with self.assertRaisesRegex(
                    ValueError,
                    r"\[--threads\] must be a positive integer token",
                ):
                    evaluate_mmseqs2_sequence_screen(
                        bad_threads_bundle,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

        dup_eq_bundle = copy.deepcopy(base_bundle)
        dup_eq_bundle["invocations"][0]["search_command_provenance"][
            "argv"
        ].append("--min-seq-id=0.20")
        with self.assertRaisesRegex(
            ValueError,
            r"duplicate or contradictory CLI option '--min-seq-id'",
        ):
            evaluate_mmseqs2_sequence_screen(
                dup_eq_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        fmt_on_sep_search_bundle = copy.deepcopy(base_bundle)
        fmt_on_sep_search_bundle["invocations"][0][
            "search_command_provenance"
        ]["argv"].extend(
            ["--format-output", MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC]
        )
        with self.assertRaisesRegex(
            ValueError,
            r"unsupported or unrecognized MMseqs2 CLI option '--format-output'",
        ):
            evaluate_mmseqs2_sequence_screen(
                fmt_on_sep_search_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # 3. Mismatched or substituted queryDB, targetDB, or resultDB between search and convertalis
        #    (including './queryDB' path-alias attempt)
        for conv_pos_args, expected_role in (
            (["otherQueryDB", "targetDB", "resultDB", "out.tsv"], "query_db"),
            (["./queryDB", "targetDB", "resultDB", "out.tsv"], "query_db"),
            (["queryDB", "otherTargetDB", "resultDB", "out.tsv"], "target_db"),
            (["queryDB", "targetDB", "otherResultDB", "out.tsv"], "result_db"),
        ):
            with self.subTest(
                conv_pos_args=conv_pos_args, expected_role=expected_role
            ):
                mismatched_conv_bundle = copy.deepcopy(base_bundle)
                mismatched_conv_bundle["invocations"][0][
                    "conversion_command_provenance"
                ]["argv"] = [
                    "mmseqs",
                    "convertalis",
                    *conv_pos_args,
                    "--format-output",
                    MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC,
                ]
                with self.assertRaisesRegex(
                    ValueError,
                    rf"positional role {expected_role!r} .* must literally match .* {expected_role!r}",
                ):
                    evaluate_mmseqs2_sequence_screen(
                        mismatched_conv_bundle,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

        # 4. Subject-inventory SHA binding to literal query/target role tokens:
        #    a) Same role token for query and target when query_subject_inventory_sha256 != target_subject_inventory_sha256
        cand_subjects = [
            s
            for s in subjects
            if s["structural_chain_id"].startswith("cand_")
        ]
        cand_subjects_sha = canonical_json_sha256({"subjects": cand_subjects})
        dev_subjects = [
            s
            for s in subjects
            if not s["structural_chain_id"].startswith("cand_")
        ]
        dev_subjects_sha = canonical_json_sha256({"subjects": dev_subjects})

        same_token_diff_sha_bundle = copy.deepcopy(base_bundle)
        inv_same_tok = self._make_invocation(
            invocation_id="inv_guard_ltr_same_tok",
            screen_mode="domain_coverage_guard",
            direction="left_to_right",
            subjects=subjects,
            subjects_sha=subjects_sha,
            pair_scope="target_to_development",
        )
        inv_same_tok["query_subject_inventory"] = copy.deepcopy(cand_subjects)
        inv_same_tok["query_subject_inventory_sha256"] = cand_subjects_sha
        inv_same_tok["target_subject_inventory"] = copy.deepcopy(dev_subjects)
        inv_same_tok["target_subject_inventory_sha256"] = dev_subjects_sha
        inv_same_tok["search_command_provenance"]["argv"][2:4] = [
            "sharedDB",
            "sharedDB",
        ]
        inv_same_tok["conversion_command_provenance"]["argv"][2:4] = [
            "sharedDB",
            "sharedDB",
        ]
        same_token_diff_sha_bundle["invocations"] = [inv_same_tok]
        with self.assertRaisesRegex(
            ValueError,
            r"uses identical 'query_db' and 'target_db' positional role token 'sharedDB' for distinct query_subject_inventory_sha256",
        ):
            evaluate_mmseqs2_sequence_screen(
                same_token_diff_sha_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        #    b) Reusing literal token 'queryDB' across two invocations with conflicting subject_inventory_sha256
        inv_ltr = self._make_invocation(
            invocation_id="inv_guard_ltr",
            screen_mode="domain_coverage_guard",
            direction="left_to_right",
            subjects=subjects,
            subjects_sha=subjects_sha,
            pair_scope="target_to_development",
        )
        inv_ltr["query_subject_inventory"] = copy.deepcopy(cand_subjects)
        inv_ltr["query_subject_inventory_sha256"] = cand_subjects_sha
        inv_ltr["target_subject_inventory"] = copy.deepcopy(dev_subjects)
        inv_ltr["target_subject_inventory_sha256"] = dev_subjects_sha

        inv_rtl_conflicting = self._make_invocation(
            invocation_id="inv_guard_rtl",
            screen_mode="domain_coverage_guard",
            direction="right_to_left",
            subjects=subjects,
            subjects_sha=subjects_sha,
            pair_scope="target_to_development",
        )
        # Swaps query/target inventories for right_to_left but leaves argv as ['queryDB', 'targetDB']
        inv_rtl_conflicting["query_subject_inventory"] = copy.deepcopy(
            dev_subjects
        )
        inv_rtl_conflicting["query_subject_inventory_sha256"] = dev_subjects_sha
        inv_rtl_conflicting["target_subject_inventory"] = copy.deepcopy(
            cand_subjects
        )
        inv_rtl_conflicting["target_subject_inventory_sha256"] = (
            cand_subjects_sha
        )

        conflicting_role_sha_bundle = copy.deepcopy(base_bundle)
        conflicting_role_sha_bundle["invocations"] = [
            inv_ltr,
            inv_rtl_conflicting,
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"binds positional role 'query_db' token 'queryDB' to subject_inventory_sha256 .*, conflicting with invocation 'inv_guard_ltr'",
        ):
            evaluate_mmseqs2_sequence_screen(
                conflicting_role_sha_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # 5. Integrated easy-search single-command completion coherence and output digest identity (#1440)
        easy_mismatch_completion = copy.deepcopy(base_bundle)
        easy_mismatch_completion["invocations"] = [
            self._make_invocation(
                invocation_id="inv_easy_mismatch_completion",
                screen_mode="primary_bidirectional",
                direction="bidirectional",
                subjects=subjects,
                subjects_sha=subjects_sha,
                conversion_mode="integrated_easy_search",
                search_completed=False,
                search_return_code=1,
                conversion_completed=True,
                conversion_return_code=0,
            )
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"conversion_mode='integrated_easy_search' represents a single 'mmseqs easy-search' command and must have identical completion status and return_code",
        ):
            evaluate_mmseqs2_sequence_screen(
                easy_mismatch_completion,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        easy_synthetic_resultdb_sha = copy.deepcopy(base_bundle)
        easy_inv = self._make_invocation(
            invocation_id="inv_easy_fake_resultdb",
            screen_mode="primary_bidirectional",
            direction="bidirectional",
            subjects=subjects,
            subjects_sha=subjects_sha,
            conversion_mode="integrated_easy_search",
        )
        fake_db_sha = _sha256_ascii("synthetic_unrelated_result_db")
        easy_inv["search_command_provenance"]["completion_receipt"][
            "result_db_or_output_sha256"
        ] = fake_db_sha
        easy_inv["conversion_command_provenance"][
            "input_search_result_sha256"
        ] = fake_db_sha
        easy_synthetic_resultdb_sha["invocations"] = [easy_inv]
        with self.assertRaisesRegex(
            ValueError,
            r"result_db_or_output_sha256 .* for conversion_mode='integrated_easy_search' must equal raw_tsv_sha256",
        ):
            evaluate_mmseqs2_sequence_screen(
                easy_synthetic_resultdb_sha,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # Coherently incomplete integrated easy-search (both completed=False, return_code=1, digests=None)
        # is accepted and treated as unassessed (invocation_completed=False).
        easy_incomplete_bundle = copy.deepcopy(base_bundle)
        easy_incomplete_bundle["invocations"] = [
            self._make_invocation(
                invocation_id="inv_easy_incomplete",
                screen_mode="primary_bidirectional",
                direction="bidirectional",
                subjects=subjects,
                subjects_sha=subjects_sha,
                conversion_mode="integrated_easy_search",
                search_completed=False,
                search_return_code=1,
                conversion_completed=False,
                conversion_return_code=1,
            )
        ]
        easy_incomplete_receipt = evaluate_mmseqs2_sequence_screen(
            easy_incomplete_bundle,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertIs(
            easy_incomplete_receipt["invocation_summaries"][0][
                "invocation_completed"
            ],
            False,
        )
        self.assertEqual(
            easy_incomplete_receipt["invocation_summaries"][0][
                "search_positional_roles"
            ],
            {
                "query_input": "query.fasta",
                "target_input": "target.fasta",
                "output_tsv": "out.tsv",
                "tmp_dir": "tmpDir",
            },
        )

    def test_exact_decimal_token_validation_and_cutoff_decisions(self) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)
        subjects, subjects_sha = self._build_subject_inventory_from_fixture(
            fixture
        )
        allowed_ids = {s["structural_chain_id"] for s in subjects}
        first_prim_comp = next(
            c
            for c in plan["mmseqs2_sequence_comparisons"]
            if c["screen_mode"] == "primary_bidirectional"
        )
        valid_query_id = str(first_prim_comp["query_structural_chain_id"])
        valid_target_id = str(first_prim_comp["target_structural_chain_id"])

        # 1. Exact decimal cutoff decisions (just below / exact / just above) for 0.30, 0.80, 0.50
        #    and equivalent exponent spellings, without routing raw tokens through binary float first.
        for f_tok, q_tok, t_tok, expected_blocks in (
            # Just below 0.30 (binary float rounds '0.29999999999999999999' to 0.3, hex 0x1.3333333333333p-2)
            ("0.29999999999999999999", "0.80", "0.80", False),
            ("2.9999999999999999999e-1", "1.0", "1.0", False),
            # Exact 0.30 and 0.80 (including exponent and trailing-zero spellings)
            ("0.30", "0.80", "0.80", True),
            ("0.3", "0.8", "0.8", True),
            ("3e-1", "8e-1", "80e-2", True),
            ("0.30000000000000000000", "0.80000000000000000000", "1e0", True),
            # Just above 0.30 and 0.80
            ("0.30000000000000000001", "0.80000000000000000001", "0.80", True),
            # Just below 0.80 on qcov or tcov (binary float rounds 0.79999999999999999999 to 0.8)
            ("0.95", "0.79999999999999999999", "0.80", False),
            ("0.95", "0.80", "0.79999999999999999999", False),
            ("0.95", "7.9999999999999999999e-1", "0.80", False),
            # Tiny positive values in [0, 1] are valid non-blocking scores
            ("1e-999", "0.80", "0.80", False),
            ("0e-999", "10e-1", "0.1e1", False),
        ):
            with self.subTest(
                screen="primary_bidirectional",
                f=f_tok,
                q=q_tok,
                t=t_tok,
            ):
                self.assertIs(
                    compute_mmseqs2_row_blocks_disjointness(
                        screen_mode="primary_bidirectional",
                        fident=f_tok,
                        qcov=q_tok,
                        tcov=t_tok,
                    ),
                    expected_blocks,
                )
                self.assertIs(
                    compute_mmseqs2_row_blocks_disjointness(
                        screen_mode="primary_bidirectional",
                        fident=Decimal(f_tok),
                        qcov=Decimal(q_tok),
                        tcov=Decimal(t_tok),
                    ),
                    expected_blocks,
                )
                tsv_bytes = f"{valid_query_id}\t{valid_target_id}\t{f_tok}\t{q_tok}\t{t_tok}\n".encode(
                    "ascii"
                )
                parsed = parse_mmseqs2_tsv_bytes(
                    tsv_bytes,
                    allowed_query_chain_ids=allowed_ids,
                    allowed_target_chain_ids=allowed_ids,
                    screen_mode="primary_bidirectional",
                )
                self.assertEqual(
                    parsed["blocking_hit_count"],
                    1 if expected_blocks else 0,
                )
                row = parsed["rows"][0]
                self.assertIs(row["blocks_disjointness"], expected_blocks)
                self.assertEqual(row["fident_token"], f_tok)
                self.assertEqual(row["qcov_token"], q_tok)
                self.assertEqual(row["tcov_token"], t_tok)

        for f_tok, q_tok, t_tok, expected_blocks in (
            ("0.29999999999999999999", "0.95", "0.95", False),
            ("0.95", "0.95", "0.49999999999999999999", False),
            ("0.95", "0.95", "4.9999999999999999999e-1", False),
            ("0.30", "0.0", "0.50", True),
            ("3e-1", "1e-999", "5e-1", True),
            ("0.30000000000000000001", "0.0", "0.50000000000000000001", True),
        ):
            with self.subTest(
                screen="domain_coverage_guard",
                f=f_tok,
                q=q_tok,
                t=t_tok,
            ):
                self.assertIs(
                    compute_mmseqs2_row_blocks_disjointness(
                        screen_mode="domain_coverage_guard",
                        fident=f_tok,
                        qcov=q_tok,
                        tcov=t_tok,
                    ),
                    expected_blocks,
                )
                tsv_bytes = f"{valid_query_id}\t{valid_target_id}\t{f_tok}\t{q_tok}\t{t_tok}\n".encode(
                    "ascii"
                )
                parsed = parse_mmseqs2_tsv_bytes(
                    tsv_bytes,
                    allowed_query_chain_ids=allowed_ids,
                    allowed_target_chain_ids=allowed_ids,
                    screen_mode="domain_coverage_guard",
                )
                self.assertIs(
                    parsed["rows"][0]["blocks_disjointness"], expected_blocks
                )

        # 2. Invalid tiny negative (-1e-999, -0.0) and above-one (1.00000000000000000001),
        #    malformed, nonfinite, and oversized tokens fail closed with contextual ValueError.
        for bad_tok, err_regex in (
            ("-1e-999", r"negative value"),
            ("-0.00000000000000000001", r"negative value"),
            ("-0.0", r"negative value"),
            ("-0", r"negative value"),
            (
                "1.00000000000000000001",
                r"must be in fractional range \[0\.0, 1\.0\] \(percent-scaled or >1 values are forbidden\)",
            ),
            (
                "10.00000000000000000001e-1",
                r"must be in fractional range \[0\.0, 1\.0\] \(percent-scaled or >1 values are forbidden\)",
            ),
            ("sNaN", r"must be finite \(not NaN or Inf\)"),
            ("-Infinity", r"must be finite \(not NaN or Inf\)"),
            ("1e999999999999999999999", r"could not be parsed as a finite decimal"),
            ("0.3_0", r"not a valid decimal number token"),
            (".", r"not a valid decimal number token"),
            ("1e", r"not a valid decimal number token"),
            (
                "0." + ("0" * MAX_MMSEQS2_TSV_FIELD_CHARS),
                r"exceeds engineering limit MAX_MMSEQS2_TSV_FIELD_CHARS",
            ),
        ):
            with self.subTest(bad_tok=bad_tok[:32]):
                with self.assertRaisesRegex(ValueError, err_regex):
                    compute_mmseqs2_row_blocks_disjointness(
                        screen_mode="primary_bidirectional",
                        fident=bad_tok,
                        qcov="0.80",
                        tcov="0.80",
                    )
                bad_tsv = f"{valid_query_id}\t{valid_target_id}\t{bad_tok}\t0.80\t0.80\n".encode(
                    "ascii"
                )
                with self.assertRaisesRegex(ValueError, err_regex):
                    parse_mmseqs2_tsv_bytes(
                        bad_tsv,
                        allowed_query_chain_ids=allowed_ids,
                        allowed_target_chain_ids=allowed_ids,
                        screen_mode="primary_bidirectional",
                    )

        with self.assertRaisesRegex(ValueError, r"negative value"):
            compute_mmseqs2_row_blocks_disjointness(
                screen_mode="primary_bidirectional",
                fident=-0.0,
                qcov=0.80,
                tcov=0.80,
            )
        with self.assertRaisesRegex(ValueError, r"negative value"):
            compute_mmseqs2_row_blocks_disjointness(
                screen_mode="primary_bidirectional",
                fident=Decimal("-1e-999"),
                qcov=Decimal("0.80"),
                tcov=Decimal("0.80"),
            )
        with self.assertRaisesRegex(
            ValueError,
            r"must be in fractional range \[0\.0, 1\.0\]",
        ):
            compute_mmseqs2_row_blocks_disjointness(
                screen_mode="primary_bidirectional",
                fident=Decimal("1.00000000000000000001"),
                qcov=Decimal("0.80"),
                tcov=Decimal("0.80"),
            )

        # 3. Exact numeric equality for CLI --min-seq-id and -c selections and positive finite decimals for -s/-e
        exp_cli_bundle = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": True,
            "invocations": [
                self._make_invocation(
                    invocation_id="inv_exp_cli",
                    screen_mode="primary_bidirectional",
                    direction="bidirectional",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=f"{valid_query_id}\t{valid_target_id}\t0.29999999999999999999\t8e-1\t0.80000000000000000000\n".encode(
                        "ascii"
                    ),
                    extra_search_flags=["-e", "1e-500"],
                )
            ],
        }
        exp_cli_bundle["invocations"][0]["search_command_provenance"][
            "argv"
        ] = [
            "mmseqs",
            "search",
            "queryDB",
            "targetDB",
            "resultDB",
            "tmpDir",
            "--min-seq-id",
            "3e-1",
            "-c",
            "8e-1",
            "--cov-mode",
            "0",
            "-e",
            "1e-500",
        ]
        exp_cli_receipt = evaluate_mmseqs2_sequence_screen(
            exp_cli_bundle,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertEqual(
            exp_cli_receipt["counts"]["blocking_mmseqs2_comparisons"], 0
        )
        row_summary = exp_cli_receipt["invocation_summaries"][0]["rows"][0]
        self.assertEqual(
            row_summary["fident_token"], "0.29999999999999999999"
        )
        self.assertEqual(row_summary["qcov_token"], "8e-1")
        self.assertEqual(
            row_summary["tcov_token"], "0.80000000000000000000"
        )
        self.assertIs(row_summary["blocks_disjointness"], False)
        self.assertEqual(
            verify_mmseqs2_sequence_screen_receipt(
                exp_cli_receipt,
                evidence_bundle=exp_cli_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            ),
            exp_cli_receipt,
        )

        # Replay / summary tampering around boundary rows fails closed
        wrong_decl_blocks = copy.deepcopy(exp_cli_bundle)
        wrong_decl_blocks["invocations"][0]["declared_blocking_hit_count"] = 1
        with self.assertRaisesRegex(
            ValueError,
            r"declared_blocking_hit_count \(1\) does not match recomputed TSV blocking_hit_count \(0\)",
        ):
            evaluate_mmseqs2_sequence_screen(
                wrong_decl_blocks,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        tampered_token_receipt = copy.deepcopy(exp_cli_receipt)
        tampered_token_receipt["invocation_summaries"][0]["rows"][0][
            "fident_token"
        ] = "0.30"
        tampered_token_receipt = self._rehash_screen_receipt(
            tampered_token_receipt
        )
        with self.assertRaisesRegex(
            ValueError,
            r"screen_receipt\.invocation_summaries does not match deterministic re-evaluation",
        ):
            verify_mmseqs2_sequence_screen_receipt(
                tampered_token_receipt,
                evidence_bundle=exp_cli_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # Near-miss CLI --min-seq-id / -c values that round in binary float are rejected
        for bad_min_seq_id in (
            "0.29999999999999999999",
            "0.30000000000000000001",
        ):
            with self.subTest(bad_min_seq_id=bad_min_seq_id):
                bad_cli_bundle = copy.deepcopy(exp_cli_bundle)
                bad_cli_bundle["invocations"][0]["search_command_provenance"][
                    "argv"
                ][7] = bad_min_seq_id
                with self.assertRaisesRegex(
                    ValueError,
                    r"--min-seq-id must be 0\.30 for U02",
                ):
                    evaluate_mmseqs2_sequence_screen(
                        bad_cli_bundle,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

        for bad_cov in ("0.79999999999999999999", "0.80000000000000000001"):
            with self.subTest(bad_cov=bad_cov):
                bad_cli_bundle = copy.deepcopy(exp_cli_bundle)
                bad_cli_bundle["invocations"][0]["search_command_provenance"][
                    "argv"
                ][9] = bad_cov
                with self.assertRaisesRegex(
                    ValueError,
                    r"for screen_mode='primary_bidirectional' must specify -c 0\.80 --cov-mode 0",
                ):
                    evaluate_mmseqs2_sequence_screen(
                        bad_cli_bundle,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

        for bad_e_val in ("0", "0.0", "1e999999999999999999999"):
            with self.subTest(bad_e_val=bad_e_val):
                bad_e_bundle = copy.deepcopy(exp_cli_bundle)
                bad_e_bundle["invocations"][0]["search_command_provenance"][
                    "argv"
                ][13] = bad_e_val
                with self.assertRaisesRegex(
                    ValueError,
                    r"(must be a positive finite float|could not be parsed as a finite decimal)",
                ):
                    evaluate_mmseqs2_sequence_screen(
                        bad_e_bundle,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

        guard_cli_bundle = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": True,
            "invocations": [
                self._make_invocation(
                    invocation_id="inv_guard_exp_cli",
                    screen_mode="domain_coverage_guard",
                    direction="left_to_right",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=b"",
                )
            ],
        }
        guard_cli_bundle["invocations"][0]["search_command_provenance"][
            "argv"
        ] = [
            "mmseqs",
            "search",
            "queryDB",
            "targetDB",
            "resultDB",
            "tmpDir",
            "--min-seq-id",
            "30e-2",
            "-c",
            "5e-1",
            "--cov-mode",
            "1",
        ]
        guard_cli_receipt = evaluate_mmseqs2_sequence_screen(
            guard_cli_bundle,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertEqual(
            guard_cli_receipt["counts"]["blocking_mmseqs2_comparisons"], 0
        )
        for bad_guard_cov in (
            "0.49999999999999999999",
            "0.50000000000000000001",
        ):
            with self.subTest(bad_guard_cov=bad_guard_cov):
                bad_guard_bundle = copy.deepcopy(guard_cli_bundle)
                bad_guard_bundle["invocations"][0][
                    "search_command_provenance"
                ]["argv"][9] = bad_guard_cov
                with self.assertRaisesRegex(
                    ValueError,
                    r"for screen_mode='domain_coverage_guard' must specify -c 0\.50 --cov-mode 1",
                ):
                    evaluate_mmseqs2_sequence_screen(
                        bad_guard_bundle,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

    def test_incomplete_run_partial_artifact_hash_observations_and_linkage(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)
        subjects, subjects_sha = self._build_subject_inventory_from_fixture(
            fixture
        )
        partial_hash_a = _sha256_ascii("partial_search_result_db_artifact_a")
        partial_hash_b = _sha256_ascii("partial_search_result_db_artifact_b")

        # 1. Incomplete search + matching retained partial-result and conversion-input hashes (#1444):
        #    Accepted with 0 covered comparisons, invocation_completed=False, and hashes preserved.
        inv_partial_search = self._make_invocation(
            invocation_id="inv_partial_search_matching_hashes",
            screen_mode="primary_bidirectional",
            direction="bidirectional",
            subjects=subjects,
            subjects_sha=subjects_sha,
            raw_tsv_bytes=b"",
            search_completed=False,
            search_return_code=1,
            conversion_completed=True,
            conversion_return_code=0,
        )
        inv_partial_search["search_command_provenance"]["completion_receipt"][
            "result_db_or_output_sha256"
        ] = partial_hash_a
        inv_partial_search["conversion_command_provenance"][
            "input_search_result_sha256"
        ] = partial_hash_a
        bundle_partial_search = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": True,
            "invocations": [inv_partial_search],
        }
        receipt_partial_search = evaluate_mmseqs2_sequence_screen(
            bundle_partial_search,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        summary_partial_search = receipt_partial_search["invocation_summaries"][
            0
        ]
        self.assertIs(summary_partial_search["invocation_completed"], False)
        self.assertEqual(
            summary_partial_search["covered_planned_comparison_count"], 0
        )
        self.assertEqual(
            summary_partial_search["search_result_sha256"], partial_hash_a
        )
        self.assertEqual(
            summary_partial_search["input_search_result_sha256"],
            partial_hash_a,
        )
        self.assertEqual(
            receipt_partial_search["counts"]["covered_mmseqs2_comparisons"], 0
        )
        self.assertEqual(
            verify_mmseqs2_sequence_screen_receipt(
                receipt_partial_search,
                evidence_bundle=bundle_partial_search,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            ),
            receipt_partial_search,
        )

        # 2. Absent-hash incomplete search (both None) remains valid and preserves None without invention.
        inv_absent_hashes = copy.deepcopy(inv_partial_search)
        inv_absent_hashes["search_command_provenance"]["completion_receipt"][
            "result_db_or_output_sha256"
        ] = None
        inv_absent_hashes["conversion_command_provenance"][
            "input_search_result_sha256"
        ] = None
        bundle_absent_hashes = copy.deepcopy(bundle_partial_search)
        bundle_absent_hashes["invocations"] = [inv_absent_hashes]
        receipt_absent_hashes = evaluate_mmseqs2_sequence_screen(
            bundle_absent_hashes,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        summary_absent = receipt_absent_hashes["invocation_summaries"][0]
        self.assertIs(summary_absent["invocation_completed"], False)
        self.assertIsNone(summary_absent["search_result_sha256"])
        self.assertIsNone(summary_absent["input_search_result_sha256"])

        # 3. Mismatched partial-result / conversion-input hashes on incomplete search fail closed.
        inv_mismatched_partial = copy.deepcopy(inv_partial_search)
        inv_mismatched_partial["conversion_command_provenance"][
            "input_search_result_sha256"
        ] = partial_hash_b
        bundle_mismatched_partial = copy.deepcopy(bundle_partial_search)
        bundle_mismatched_partial["invocations"] = [inv_mismatched_partial]
        with self.assertRaisesRegex(
            ValueError,
            r"input_search_result_sha256 .* does not match .*\.completion_receipt\.result_db_or_output_sha256",
        ):
            evaluate_mmseqs2_sequence_screen(
                bundle_mismatched_partial,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # Asymmetric partial observations on incomplete separate_convertalis run
        # ((None, partial_hash_b) and (partial_hash_a, None)) are preserved independently without filling in None.
        for s_obs, c_obs in (
            (None, partial_hash_b),
            (partial_hash_a, None),
        ):
            with self.subTest(sep_s_obs=s_obs, sep_c_obs=c_obs):
                inv_sep_half_obs = copy.deepcopy(inv_partial_search)
                inv_sep_half_obs["search_command_provenance"][
                    "completion_receipt"
                ]["result_db_or_output_sha256"] = s_obs
                inv_sep_half_obs["conversion_command_provenance"][
                    "input_search_result_sha256"
                ] = c_obs
                bundle_sep_half_obs = copy.deepcopy(bundle_partial_search)
                bundle_sep_half_obs["invocations"] = [inv_sep_half_obs]
                receipt_sep_half_obs = evaluate_mmseqs2_sequence_screen(
                    bundle_sep_half_obs,
                    plan_receipt=plan,
                    inventory_source=raw_inv_bytes,
                )
                summary_sep_half = receipt_sep_half_obs[
                    "invocation_summaries"
                ][0]
                self.assertIs(summary_sep_half["invocation_completed"], False)
                self.assertEqual(
                    summary_sep_half["covered_planned_comparison_count"], 0
                )
                self.assertEqual(
                    summary_sep_half["search_result_sha256"], s_obs
                )
                self.assertEqual(
                    summary_sep_half["input_search_result_sha256"], c_obs
                )
                self.assertEqual(
                    receipt_sep_half_obs["counts"][
                        "covered_mmseqs2_comparisons"
                    ],
                    0,
                )
                self.assertIs(
                    receipt_sep_half_obs["held_out_enrolled"], False
                )
                self.assertIs(
                    receipt_sep_half_obs["frozen_result_free"], False
                )
                self.assertIs(
                    receipt_sep_half_obs["execution_authorized"], False
                )
                self.assertIs(
                    receipt_sep_half_obs["outcomes_included"], False
                )
                self.assertIs(
                    receipt_sep_half_obs["sequence_fold_dedup_verified"], False
                )
                self.assertIsNone(
                    receipt_sep_half_obs["selected_identifier"]
                )

        # Completed separate_convertalis invocation with missing input_search_result_sha256 fails closed.
        inv_completed_missing_conv_sha = self._make_invocation(
            invocation_id="inv_completed_missing_conv_sha",
            screen_mode="primary_bidirectional",
            direction="bidirectional",
            subjects=subjects,
            subjects_sha=subjects_sha,
            raw_tsv_bytes=b"",
            search_completed=True,
            search_return_code=0,
            conversion_completed=True,
            conversion_return_code=0,
        )
        inv_completed_missing_conv_sha["conversion_command_provenance"][
            "input_search_result_sha256"
        ] = None
        bundle_completed_missing_conv_sha = copy.deepcopy(bundle_partial_search)
        bundle_completed_missing_conv_sha["invocations"] = [
            inv_completed_missing_conv_sha
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"input_search_result_sha256 \(None\) does not match .*\.completion_receipt\.result_db_or_output_sha256",
        ):
            evaluate_mmseqs2_sequence_screen(
                bundle_completed_missing_conv_sha,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # 4. Completed search (hash A) + incomplete conversion (completed=False, return_code=1):
        #    a) Mismatched conversion input hash B fails closed (#1444 partial-conversion negative).
        inv_partial_conv_mismatch = self._make_invocation(
            invocation_id="inv_partial_conv_mismatch",
            screen_mode="primary_bidirectional",
            direction="bidirectional",
            subjects=subjects,
            subjects_sha=subjects_sha,
            raw_tsv_bytes=b"",
            search_completed=True,
            search_return_code=0,
            conversion_completed=False,
            conversion_return_code=1,
        )
        inv_partial_conv_mismatch["search_command_provenance"][
            "completion_receipt"
        ]["result_db_or_output_sha256"] = partial_hash_a
        inv_partial_conv_mismatch["conversion_command_provenance"][
            "input_search_result_sha256"
        ] = partial_hash_b
        bundle_partial_conv_mismatch = copy.deepcopy(bundle_partial_search)
        bundle_partial_conv_mismatch["invocations"] = [
            inv_partial_conv_mismatch
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"input_search_result_sha256 .* does not match .*\.completion_receipt\.result_db_or_output_sha256",
        ):
            evaluate_mmseqs2_sequence_screen(
                bundle_partial_conv_mismatch,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        #    b) Matching conversion input hash A passes with 0 coverage (#1444 partial-conversion positive).
        inv_partial_conv_match = copy.deepcopy(inv_partial_conv_mismatch)
        inv_partial_conv_match["conversion_command_provenance"][
            "input_search_result_sha256"
        ] = partial_hash_a
        bundle_partial_conv_match = copy.deepcopy(bundle_partial_search)
        bundle_partial_conv_match["invocations"] = [inv_partial_conv_match]
        receipt_partial_conv_match = evaluate_mmseqs2_sequence_screen(
            bundle_partial_conv_match,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        summary_partial_conv = receipt_partial_conv_match[
            "invocation_summaries"
        ][0]
        self.assertIs(summary_partial_conv["invocation_completed"], False)
        self.assertEqual(
            summary_partial_conv["covered_planned_comparison_count"], 0
        )
        self.assertEqual(
            summary_partial_conv["search_result_sha256"], partial_hash_a
        )
        self.assertEqual(
            summary_partial_conv["input_search_result_sha256"], partial_hash_a
        )
        self.assertEqual(
            receipt_partial_conv_match["counts"][
                "covered_mmseqs2_comparisons"
            ],
            0,
        )

        #    c) Completed search (hash A) + incomplete conversion with input_search_result_sha256=None
        #       preserves search_result_sha256=partial_hash_a and input_search_result_sha256=None.
        inv_partial_conv_none_input = copy.deepcopy(inv_partial_conv_mismatch)
        inv_partial_conv_none_input["conversion_command_provenance"][
            "input_search_result_sha256"
        ] = None
        bundle_partial_conv_none_input = copy.deepcopy(bundle_partial_search)
        bundle_partial_conv_none_input["invocations"] = [
            inv_partial_conv_none_input
        ]
        receipt_partial_conv_none_input = evaluate_mmseqs2_sequence_screen(
            bundle_partial_conv_none_input,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        summary_partial_conv_none = receipt_partial_conv_none_input[
            "invocation_summaries"
        ][0]
        self.assertIs(summary_partial_conv_none["invocation_completed"], False)
        self.assertEqual(
            summary_partial_conv_none["covered_planned_comparison_count"], 0
        )
        self.assertEqual(
            summary_partial_conv_none["search_result_sha256"], partial_hash_a
        )
        self.assertIsNone(
            summary_partial_conv_none["input_search_result_sha256"]
        )
        self.assertEqual(
            receipt_partial_conv_none_input["counts"][
                "covered_mmseqs2_comparisons"
            ],
            0,
        )

        # 5. Integrated easy-search incomplete run: coherent partial TSV digest is accepted with 0 coverage,
        #    asymmetric single-side observations preserve None on the unavailable side, and any supplied
        #    digest that disagrees with raw_tsv_sha256 fails closed.
        inv_easy_partial_coherent = self._make_invocation(
            invocation_id="inv_easy_partial_coherent",
            screen_mode="primary_bidirectional",
            direction="bidirectional",
            subjects=subjects,
            subjects_sha=subjects_sha,
            raw_tsv_bytes=b"",
            conversion_mode="integrated_easy_search",
            search_completed=False,
            search_return_code=1,
            conversion_completed=False,
            conversion_return_code=1,
        )
        empty_tsv_sha = inv_easy_partial_coherent["raw_tsv_sha256"]
        inv_easy_partial_coherent["search_command_provenance"][
            "completion_receipt"
        ]["result_db_or_output_sha256"] = empty_tsv_sha
        inv_easy_partial_coherent["conversion_command_provenance"][
            "input_search_result_sha256"
        ] = empty_tsv_sha
        bundle_easy_partial_coherent = copy.deepcopy(bundle_partial_search)
        bundle_easy_partial_coherent["invocations"] = [
            inv_easy_partial_coherent
        ]
        receipt_easy_partial = evaluate_mmseqs2_sequence_screen(
            bundle_easy_partial_coherent,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        summary_easy_partial = receipt_easy_partial["invocation_summaries"][0]
        self.assertIs(summary_easy_partial["invocation_completed"], False)
        self.assertEqual(
            summary_easy_partial["covered_planned_comparison_count"], 0
        )
        self.assertEqual(
            summary_easy_partial["search_result_sha256"], empty_tsv_sha
        )
        self.assertEqual(
            summary_easy_partial["input_search_result_sha256"], empty_tsv_sha
        )

        for s_obs, c_obs in (
            (empty_tsv_sha, None),
            (None, empty_tsv_sha),
        ):
            with self.subTest(s_obs=s_obs, c_obs=c_obs):
                inv_easy_half_obs = copy.deepcopy(inv_easy_partial_coherent)
                inv_easy_half_obs["search_command_provenance"][
                    "completion_receipt"
                ]["result_db_or_output_sha256"] = s_obs
                inv_easy_half_obs["conversion_command_provenance"][
                    "input_search_result_sha256"
                ] = c_obs
                bundle_easy_half_obs = copy.deepcopy(bundle_partial_search)
                bundle_easy_half_obs["invocations"] = [inv_easy_half_obs]
                receipt_easy_half_obs = evaluate_mmseqs2_sequence_screen(
                    bundle_easy_half_obs,
                    plan_receipt=plan,
                    inventory_source=raw_inv_bytes,
                )
                summary_easy_half = receipt_easy_half_obs[
                    "invocation_summaries"
                ][0]
                self.assertIs(summary_easy_half["invocation_completed"], False)
                self.assertEqual(
                    summary_easy_half["covered_planned_comparison_count"], 0
                )
                self.assertEqual(
                    summary_easy_half["search_result_sha256"], s_obs
                )
                self.assertEqual(
                    summary_easy_half["input_search_result_sha256"], c_obs
                )
                self.assertEqual(
                    receipt_easy_half_obs["counts"][
                        "covered_mmseqs2_comparisons"
                    ],
                    0,
                )
                self.assertIs(
                    receipt_easy_half_obs["held_out_enrolled"], False
                )
                self.assertIs(
                    receipt_easy_half_obs["frozen_result_free"], False
                )
                self.assertIs(
                    receipt_easy_half_obs["execution_authorized"], False
                )
                self.assertIs(
                    receipt_easy_half_obs["outcomes_included"], False
                )
                self.assertIs(
                    receipt_easy_half_obs["sequence_fold_dedup_verified"],
                    False,
                )
                self.assertIsNone(
                    receipt_easy_half_obs["selected_identifier"]
                )

        # Unrelated supplied digest on either side of an incomplete integrated easy-search fails closed.
        for bad_s_obs, bad_c_obs in (
            (partial_hash_a, empty_tsv_sha),
            (empty_tsv_sha, partial_hash_a),
            (partial_hash_a, None),
            (None, partial_hash_a),
        ):
            with self.subTest(bad_s_obs=bad_s_obs, bad_c_obs=bad_c_obs):
                inv_easy_partial_wrong_sha = copy.deepcopy(
                    inv_easy_partial_coherent
                )
                inv_easy_partial_wrong_sha["search_command_provenance"][
                    "completion_receipt"
                ]["result_db_or_output_sha256"] = bad_s_obs
                inv_easy_partial_wrong_sha["conversion_command_provenance"][
                    "input_search_result_sha256"
                ] = bad_c_obs
                bundle_easy_wrong_sha = copy.deepcopy(bundle_partial_search)
                bundle_easy_wrong_sha["invocations"] = [
                    inv_easy_partial_wrong_sha
                ]
                with self.assertRaisesRegex(
                    ValueError,
                    r"for conversion_mode='integrated_easy_search' must equal raw_tsv_sha256 .* when supplied on an incomplete run",
                ):
                    evaluate_mmseqs2_sequence_screen(
                        bundle_easy_wrong_sha,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

    def test_empty_eligible_sequence_domain_screen_and_replay_and_negatives(
        self,
    ) -> None:
        # 1. Positive all-short candidate inventory (#1504):
        #    Hand-counted dimensions (asymmetric population):
        #    - 2 candidates (1 chain each of length 24 < 25, 1 domain each;
        #      candidate_sequence_eligible_chains_ge_25 == 0)
        #    - 23 Stage 2 development exclusions (1 chain each, 1 domain each;
        #      22 development chains have sequence_length >= 25 and 1 chain on 1SAR
        #      has sequence_length 24 < 25; development_sequence_eligible_chains_ge_25 == 22,
        #      total_sequence_eligible_chains_ge_25 == 22).
        #    - Expected sequence comparison products: 0 (0 * 22 = 0 target_to_development
        #      and 0 * 0 = 0 in_cohort eligible sequence comparisons).
        #    - Expected accession pairs: 2 * 23 + (2 * 1) // 2 = 46 + 1 = 47.
        short_fixture = _build_all_short_candidate_inventory_fixture()
        short_raw_bytes = canonical_json_bytes(short_fixture)
        short_plan = plan_dedup_comparisons(short_raw_bytes)

        expected_t2d_pairs = 2 * 23
        expected_in_cohort_pairs = (2 * 1) // 2
        expected_total_pairs = expected_t2d_pairs + expected_in_cohort_pairs
        self.assertEqual(expected_total_pairs, 47)
        self.assertEqual(
            short_plan["counts"]["candidate_sequence_eligible_chains_ge_25"], 0
        )
        self.assertEqual(
            short_plan["counts"]["development_sequence_eligible_chains_ge_25"],
            22,
        )
        self.assertEqual(
            short_plan["counts"]["total_sequence_eligible_chains_ge_25"], 22
        )
        self.assertEqual(len(short_plan["mmseqs2_sequence_comparisons"]), 0)
        self.assertEqual(
            len(short_plan["usalign_chain_chain_comparisons"]),
            expected_total_pairs,
        )
        self.assertEqual(
            len(short_plan["usalign_domain_domain_comparisons"]),
            expected_total_pairs,
        )

        empty_domain_bundle = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": short_plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": True,
            "invocations": [],
        }
        snapshot_bundle = copy.deepcopy(empty_domain_bundle)
        screen_rec = evaluate_mmseqs2_sequence_screen(
            empty_domain_bundle,
            plan_receipt=short_plan,
            inventory_source=short_raw_bytes,
        )
        self.assertEqual(empty_domain_bundle, snapshot_bundle)

        # Honest empty-domain / not-applicable sequence statuses (never claiming parsed TSV,
        # completed invocations, or that both populations have zero eligible chains >= 25)
        self.assertEqual(screen_rec["schema"], MMSEQS2_SCREEN_RECEIPT_SCHEMA)
        self.assertEqual(
            screen_rec["stage3_status"], MMSEQS2_EMPTY_DOMAIN_STAGE3_STATUS
        )
        self.assertEqual(
            screen_rec["mmseqs2_parser_status"],
            MMSEQS2_EMPTY_DOMAIN_PARSER_STATUS,
        )
        self.assertEqual(
            screen_rec["mmseqs2_screen_coverage_status"],
            MMSEQS2_EMPTY_DOMAIN_COVERAGE_STATUS,
        )
        self.assertEqual(
            MMSEQS2_EMPTY_DOMAIN_OVERALL_STATUS,
            "not_applicable_zero_eligible_sequence_comparisons_requires_usalign",
        )
        self.assertEqual(
            screen_rec["mmseqs2_overall_assessment_status"],
            MMSEQS2_EMPTY_DOMAIN_OVERALL_STATUS,
        )
        self.assertEqual(
            screen_rec["mmseqs2_search_settings_status"],
            MMSEQS2_SEARCH_SETTINGS_STATUS,
        )
        self.assertEqual(screen_rec["invocation_summaries"], [])
        self.assertEqual(screen_rec["blocking_comparison_keys"], [])
        self.assertEqual(screen_rec["unassessed_comparison_keys"], [])
        self.assertEqual(
            screen_rec["counts"],
            {
                "invocation_count": 0,
                "completed_invocation_count": 0,
                "incomplete_invocation_count": 0,
                "planned_mmseqs2_comparisons": 0,
                "covered_mmseqs2_comparisons": 0,
                "unassessed_mmseqs2_comparisons": 0,
                "reported_alignment_rows": 0,
                "blocking_mmseqs2_comparisons": 0,
                "covered_non_blocking_mmseqs2_comparisons": 0,
                "total_accession_pairs": expected_total_pairs,
                "blocked_accession_pairs": 0,
                "unassessed_accession_pairs": 0,
                "covered_no_blocking_accession_pairs": 0,
                "no_eligible_chains_accession_pairs": expected_total_pairs,
            },
        )
        self.assertEqual(
            len(screen_rec["pair_screen_summaries"]), expected_total_pairs
        )
        for pair_sum in screen_rec["pair_screen_summaries"]:
            self.assertEqual(pair_sum["planned_mmseqs2_comparisons"], 0)
            self.assertEqual(pair_sum["covered_mmseqs2_comparisons"], 0)
            self.assertEqual(
                pair_sum["primary_bidirectional_status"],
                "zero_eligible_sequence_comparisons",
            )
            self.assertEqual(
                pair_sum["domain_coverage_guard_left_to_right_status"],
                "zero_eligible_sequence_comparisons",
            )
            self.assertEqual(
                pair_sum["domain_coverage_guard_right_to_left_status"],
                "zero_eligible_sequence_comparisons",
            )
            self.assertEqual(
                pair_sum["pair_mmseqs2_status"],
                "zero_eligible_sequence_comparisons_requires_usalign",
            )

        # Shared result-free and verification flags remain False
        for flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "sequence_fold_dedup_verified",
        ):
            self.assertIs(screen_rec[flag], False)
        self.assertIsNone(screen_rec["selected_identifier"])
        for scope_flag in (
            "execution_verified",
            "native_format_verified",
            "search_completeness_verified",
            "mmseqs2_screen_executed",
            "usalign_screen_executed",
            "scores_parsed",
            "cohort_disjointness_verified",
            "disjointness_verified",
            "dedup_passed",
            "screen_passed",
            "ready_for_enrollment",
        ):
            self.assertIs(
                screen_rec["coverage_and_verification_scope"][scope_flag],
                False,
            )

        # Replay verification succeeds on both Mapping and canonical JSON bytes
        self.assertEqual(
            verify_mmseqs2_sequence_screen_receipt(
                screen_rec,
                evidence_bundle=empty_domain_bundle,
                plan_receipt=short_plan,
                inventory_source=short_raw_bytes,
            ),
            screen_rec,
        )
        self.assertEqual(
            verify_mmseqs2_sequence_screen_receipt(
                canonical_json_bytes(screen_rec),
                evidence_bundle=empty_domain_bundle,
                plan_receipt=canonical_json_bytes(short_plan),
                inventory_source=short_fixture,
            ),
            screen_rec,
        )

        # 2. Negative: fabricated / extraneous invocation on an empty sequence domain fails closed
        dev_subjects, dev_subjects_sha = (
            self._build_subject_inventory_from_fixture(short_fixture)
        )
        fabricated_inv_bundle = copy.deepcopy(empty_domain_bundle)
        fabricated_inv_bundle["invocations"] = [
            self._make_invocation(
                invocation_id="inv_extraneous_on_empty_domain",
                screen_mode="primary_bidirectional",
                direction="bidirectional",
                subjects=dev_subjects,
                subjects_sha=dev_subjects_sha,
                raw_tsv_bytes=b"",
            )
        ]
        with self.assertRaisesRegex(
            ValueError,
            r"evidence_bundle\.invocations must be empty \(\[\]\) when verified_plan\.mmseqs2_sequence_comparisons is empty",
        ):
            evaluate_mmseqs2_sequence_screen(
                fabricated_inv_bundle,
                plan_receipt=short_plan,
                inventory_source=short_raw_bytes,
            )

        # 3. Negative: non-empty sequence domain with missing invocation (invocations: []) fails closed
        non_empty_fixture = _build_valid_inventory_fixture()
        non_empty_raw = canonical_json_bytes(non_empty_fixture)
        non_empty_plan = plan_dedup_comparisons(non_empty_raw)
        self.assertGreater(len(non_empty_plan["mmseqs2_sequence_comparisons"]), 0)
        missing_inv_bundle = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": non_empty_plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": True,
            "invocations": [],
        }
        with self.assertRaisesRegex(
            ValueError,
            r"evidence_bundle\.invocations must be a list of 1\.\.64 invocation mappings",
        ):
            evaluate_mmseqs2_sequence_screen(
                missing_inv_bundle,
                plan_receipt=non_empty_plan,
                inventory_source=non_empty_raw,
            )

        # 4. Negative: altered/rehashed plan claiming 0 sequence comparisons against a long-chain inventory fails closed
        forged_empty_plan = copy.deepcopy(non_empty_plan)
        forged_empty_plan["mmseqs2_sequence_comparisons"] = []
        forged_empty_plan["counts"]["mmseqs2_sequence_comparisons"] = 0
        forged_empty_plan["product_set_digests"][
            "mmseqs2_sequence_comparisons_sha256"
        ] = canonical_json_sha256({"items": []})
        forged_empty_plan.pop("dedup_pair_plan_receipt_sha256", None)
        forged_empty_plan["dedup_pair_plan_receipt_sha256"] = (
            canonical_json_sha256(forged_empty_plan)
        )
        forged_bundle_for_tampered_plan = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": forged_empty_plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": True,
            "invocations": [],
        }
        with self.assertRaisesRegex(
            ValueError,
            r"plan_receipt\.mmseqs2_sequence_comparisons is missing 135 expected comparison product\(s\)",
        ):
            evaluate_mmseqs2_sequence_screen(
                forged_bundle_for_tampered_plan,
                plan_receipt=forged_empty_plan,
                inventory_source=non_empty_raw,
            )

        # 5. Negative: tampering + rehashing an empty-domain screen receipt to claim parsed TSV / completed coverage fails closed
        for status_field, forged_status_val in (
            ("stage3_status", MMSEQS2_PARSER_STAGE3_STATUS),
            ("mmseqs2_parser_status", MMSEQS2_PARSER_STATUS),
            (
                "mmseqs2_screen_coverage_status",
                "declared_complete_all_planned_comparisons_covered",
            ),
            (
                "mmseqs2_overall_assessment_status",
                "no_blocking_hits_in_declared_completed_invocations_unverified_pending_search_settings_and_usalign",
            ),
        ):
            with self.subTest(tampered_empty_domain_status=status_field):
                tampered_rec = copy.deepcopy(screen_rec)
                tampered_rec[status_field] = forged_status_val
                tampered_rec = self._rehash_screen_receipt(tampered_rec)
                with self.assertRaisesRegex(
                    ValueError,
                    rf"screen_receipt\.{status_field} is derived and not caller-authoritative",
                ):
                    verify_mmseqs2_sequence_screen_receipt(
                        tampered_rec,
                        evidence_bundle=empty_domain_bundle,
                        plan_receipt=short_plan,
                        inventory_source=short_raw_bytes,
                    )


class TestUSAlignDualNormalizationParser(unittest.TestCase):
    """Focused unit tests for the Stage 3 US-align dual-normalization parser and verifier (Task 1602)."""

    @staticmethod
    def _build_raw_usalign_bytes(
        *,
        query_subject_id: str,
        target_subject_id: str,
        query_length: int,
        target_length: int,
        tm_query_token: str = "0.31240",
        tm_target_token: str = "0.42810",
        aligned_length: int | None = None,
        rmsd_token: str = "2.45",
        seq_id_token: str = "0.180",
        d0_query_token: str = "3.20",
        d0_target_token: str = "3.85",
        label_prefix: str = "Chain",
        use_ln_form: bool = False,
        query_norm_len_override: int | None = None,
        target_norm_len_override: int | None = None,
    ) -> bytes:
        al_len = (
            min(query_length, target_length)
            if aligned_length is None
            else aligned_length
        )
        q_norm_l = (
            query_length
            if query_norm_len_override is None
            else query_norm_len_override
        )
        t_norm_l = (
            target_length
            if target_norm_len_override is None
            else target_norm_len_override
        )
        if use_ln_form:
            tm_line_1 = (
                f"TM-score= {tm_query_token} "
                f"(if normalized by length of {label_prefix}_1, i.e., LN={q_norm_l}, d0={d0_query_token})"
            )
            tm_line_2 = (
                f"TM-score= {tm_target_token} "
                f"(if normalized by length of {label_prefix}_2, i.e., LN={t_norm_l}, d0={d0_target_token})"
            )
        else:
            tm_line_1 = (
                f"TM-score= {tm_query_token} "
                f"(normalized by length of {label_prefix}_1: L={q_norm_l}, d0={d0_query_token})"
            )
            tm_line_2 = (
                f"TM-score= {tm_target_token} "
                f"(normalized by length of {label_prefix}_2: L={t_norm_l}, d0={d0_target_token})"
            )
        lines = [
            "*" * 74,
            f"Name of {label_prefix}_1: {query_subject_id}",
            f"Name of {label_prefix}_2: {target_subject_id}",
            f"Length of {label_prefix}_1: {query_length} residues",
            f"Length of {label_prefix}_2: {target_length} residues",
            "",
            f"Aligned length= {al_len}, RMSD= {rmsd_token}, Seq_ID=n_identical/n_aligned= {seq_id_token}",
            tm_line_1,
            tm_line_2,
            "*" * 74,
        ]
        return ("\n".join(lines) + "\n").encode("utf-8")

    def _make_chain_comparison_evidence(
        self,
        *,
        plan: Mapping[str, Any],
        planned_comp: Mapping[str, Any],
        tm_query_token: str = "0.31240",
        tm_target_token: str = "0.42810",
        raw_output_bytes: bytes | None = None,
        argv: list[str] | None = None,
        parser_contract: str = USALIGN_RAW_OUTPUT_CONTRACT,
        label_prefix: str = "Chain",
        use_ln_form: bool = False,
    ) -> dict[str, Any]:
        q_id = str(planned_comp["left_structural_chain_id"])
        t_id = str(planned_comp["right_structural_chain_id"])
        q_len = int(planned_comp["left_sequence_length"])
        t_len = int(planned_comp["right_sequence_length"])
        raw_bytes = (
            self._build_raw_usalign_bytes(
                query_subject_id=q_id,
                target_subject_id=t_id,
                query_length=q_len,
                target_length=t_len,
                tm_query_token=tm_query_token,
                tm_target_token=tm_target_token,
                label_prefix=label_prefix,
                use_ln_form=use_ln_form,
            )
            if raw_output_bytes is None
            else raw_output_bytes
        )
        raw_sha = hashlib.sha256(raw_bytes).hexdigest()
        tm_q_dec = Decimal(tm_query_token)
        tm_t_dec = Decimal(tm_target_token)
        max_tm_tok = (
            tm_query_token if tm_q_dec >= tm_t_dec else tm_target_token
        )
        blocks = bool(max(tm_q_dec, tm_t_dec) >= Decimal("0.50"))
        cmd_argv = (
            ["USalign", q_id, t_id, "-mol", "prot", "-ter", "1"]
            if argv is None
            else argv
        )
        return {
            "schema": USALIGN_COMPARISON_EVIDENCE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": str(
                plan["dedup_pair_plan_receipt_sha256"]
            ),
            "synthetic_fixture": bool(plan["synthetic_fixture"]),
            "comparison_level": "chain_chain",
            "pair_scope": str(planned_comp["pair_scope"]),
            "comparison_key": list(planned_comp["comparison_key"]),
            "query_subject": {
                "owner_id": str(planned_comp["left_owner_id"]),
                "accession": str(planned_comp["left_accession"]),
                "chain_id": str(planned_comp["left_chain_id"]),
                "structural_chain_id": q_id,
                "sequence_length": q_len,
                "chain_coord_sha256": str(
                    planned_comp["left_chain_coord_sha256"]
                ),
            },
            "target_subject": {
                "owner_id": str(planned_comp["right_owner_id"]),
                "accession": str(planned_comp["right_accession"]),
                "chain_id": str(planned_comp["right_chain_id"]),
                "structural_chain_id": t_id,
                "sequence_length": t_len,
                "chain_coord_sha256": str(
                    planned_comp["right_chain_coord_sha256"]
                ),
            },
            "command_provenance": {
                "argv": cmd_argv,
                "binary_sha256": _sha256_ascii("usalign_binary_v202405"),
                "binary_version": "US-align 20240510",
                "parser_contract": parser_contract,
                "completion_receipt": {
                    "completed": True,
                    "return_code": 0,
                    "raw_output_sha256": raw_sha,
                },
            },
            "raw_output_bytes": raw_bytes,
            "raw_output_sha256": raw_sha,
            "declared_normalized_scores": {
                "tm_score_query_norm": tm_query_token,
                "tm_score_target_norm": tm_target_token,
                "max_tm_score": max_tm_tok,
                "blocks_disjointness": blocks,
                "aligned_length": min(q_len, t_len),
                "rmsd": "2.45",
                "seq_id": "0.180",
                "normalization_status": "source_attested_normalization",
            },
        }

    def _make_domain_comparison_evidence(
        self,
        *,
        plan: Mapping[str, Any],
        planned_comp: Mapping[str, Any],
        tm_query_token: str = "0.28500",
        tm_target_token: str = "0.49100",
        raw_output_bytes: bytes | None = None,
    ) -> dict[str, Any]:
        q_id = str(planned_comp["left_domain_id"])
        t_id = str(planned_comp["right_domain_id"])
        q_len = int(planned_comp["left_domain_residue_count"])
        t_len = int(planned_comp["right_domain_residue_count"])
        raw_bytes = (
            self._build_raw_usalign_bytes(
                query_subject_id=q_id,
                target_subject_id=t_id,
                query_length=q_len,
                target_length=t_len,
                tm_query_token=tm_query_token,
                tm_target_token=tm_target_token,
                label_prefix="Structure",
                use_ln_form=True,
            )
            if raw_output_bytes is None
            else raw_output_bytes
        )
        raw_sha = hashlib.sha256(raw_bytes).hexdigest()
        tm_q_dec = Decimal(tm_query_token)
        tm_t_dec = Decimal(tm_target_token)
        max_tm_tok = (
            tm_query_token if tm_q_dec >= tm_t_dec else tm_target_token
        )
        blocks = bool(max(tm_q_dec, tm_t_dec) >= Decimal("0.50"))
        return {
            "schema": USALIGN_COMPARISON_EVIDENCE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": str(
                plan["dedup_pair_plan_receipt_sha256"]
            ),
            "synthetic_fixture": bool(plan["synthetic_fixture"]),
            "comparison_level": "domain_domain",
            "pair_scope": str(planned_comp["pair_scope"]),
            "comparison_key": list(planned_comp["comparison_key"]),
            "query_subject": {
                "owner_id": str(planned_comp["left_owner_id"]),
                "accession": str(planned_comp["left_accession"]),
                "chain_id": str(planned_comp["left_chain_id"]),
                "domain_id": q_id,
                "domain_residue_count": q_len,
                "domain_coord_sha256": str(
                    planned_comp["left_domain_coord_sha256"]
                ),
                "boundary_method": str(planned_comp["left_boundary_method"]),
            },
            "target_subject": {
                "owner_id": str(planned_comp["right_owner_id"]),
                "accession": str(planned_comp["right_accession"]),
                "chain_id": str(planned_comp["right_chain_id"]),
                "domain_id": t_id,
                "domain_residue_count": t_len,
                "domain_coord_sha256": str(
                    planned_comp["right_domain_coord_sha256"]
                ),
                "boundary_method": str(planned_comp["right_boundary_method"]),
            },
            "command_provenance": {
                "argv": ["USalign", q_id, t_id, "-outfmt", "0"],
                "binary_sha256": _sha256_ascii("usalign_binary_v202405"),
                "binary_version": "US-align 20240510",
                "parser_contract": USALIGN_RAW_OUTPUT_CONTRACT,
                "completion_receipt": {
                    "completed": True,
                    "return_code": 0,
                    "raw_output_sha256": raw_sha,
                },
            },
            "raw_output_bytes": raw_bytes,
            "raw_output_sha256": raw_sha,
            "declared_normalized_scores": {
                "tm_score_query_norm": tm_query_token,
                "tm_score_target_norm": tm_target_token,
                "max_tm_score": max_tm_tok,
                "blocks_disjointness": blocks,
            },
        }

    @staticmethod
    def _rehash_usalign_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
        updated = copy.deepcopy(dict(receipt))
        updated.pop("usalign_comparison_receipt_sha256", None)
        updated["usalign_comparison_receipt_sha256"] = canonical_json_sha256(
            updated
        )
        return updated

    def test_valid_chain_chain_and_domain_domain_dual_normalization_and_immutability(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)

        # Pick an asymmetric-length chain_chain comparison (short chain B len=24 vs len=25)
        chain_comp = next(
            c
            for c in plan["usalign_chain_chain_comparisons"]
            if c["left_sequence_length"] != c["right_sequence_length"]
        )
        evidence_chain = self._make_chain_comparison_evidence(
            plan=plan,
            planned_comp=chain_comp,
            tm_query_token="0.44120",
            tm_target_token="0.26472",
        )
        evidence_snapshot = copy.deepcopy(evidence_chain)
        plan_snapshot = copy.deepcopy(plan)
        fixture_snapshot = copy.deepcopy(fixture)

        receipt_chain = evaluate_usalign_structural_comparison(
            evidence_chain,
            plan_receipt=plan,
            inventory_source=fixture,
        )
        # Verify caller immutability
        self.assertEqual(evidence_chain, evidence_snapshot)
        self.assertEqual(plan, plan_snapshot)
        self.assertEqual(fixture, fixture_snapshot)

        self.assertEqual(
            receipt_chain["schema"], USALIGN_COMPARISON_RECEIPT_SCHEMA
        )
        self.assertEqual(
            receipt_chain["stage3_status"], USALIGN_PARSER_STAGE3_STATUS
        )
        self.assertEqual(
            receipt_chain["usalign_parser_status"], USALIGN_PARSER_STATUS
        )
        self.assertEqual(
            receipt_chain["declared_normalization_status"],
            "source_attested_normalization",
        )
        self.assertEqual(
            receipt_chain["normalization_verification_status"],
            "raw_output_dual_normalization_verified",
        )
        self.assertIn(
            receipt_chain["declared_normalization_status"],
            ALLOWED_USALIGN_NORMALIZATION_STATUSES,
        )
        self.assertIn(
            receipt_chain["normalization_verification_status"],
            ALLOWED_USALIGN_NORMALIZATION_STATUSES,
        )
        self.assertEqual(
            receipt_chain["comparison_assessment_status"],
            "below_usalign_tm_cutoff_unverified_pending_execution_and_aggregate_screen",
        )
        self.assertEqual(
            receipt_chain["planned_comparison_binding"]["length_field_kind"],
            "sequence_length",
        )
        self.assertEqual(
            receipt_chain["planned_comparison_binding"][
                "query_declared_length"
            ],
            chain_comp["left_sequence_length"],
        )
        self.assertEqual(
            receipt_chain["planned_comparison_binding"][
                "target_declared_length"
            ],
            chain_comp["right_sequence_length"],
        )
        self.assertEqual(
            receipt_chain["parsed_alignment"]["tm_score_query_norm_token"],
            "0.44120",
        )
        self.assertEqual(
            receipt_chain["parsed_alignment"]["tm_score_target_norm_token"],
            "0.26472",
        )
        self.assertEqual(
            receipt_chain["parsed_alignment"]["max_tm_score_token"], "0.44120"
        )
        self.assertIs(
            receipt_chain["parsed_alignment"]["blocks_disjointness"], False
        )
        self.assertIs(
            receipt_chain["parsed_alignment"]["passes_tm_threshold"], True
        )

        # Result-free and non-execution invariants
        for false_key in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "sequence_fold_dedup_verified",
        ):
            self.assertIs(receipt_chain[false_key], False)
        self.assertIsNone(receipt_chain["selected_identifier"])

        scope = receipt_chain["coverage_and_verification_scope"]
        for false_scope_key in (
            "execution_verified",
            "producer_format_verified",
            "native_format_verified",
            "independent_coordinate_length_extracted",
            "mmseqs2_screen_executed",
            "usalign_screen_executed",
            "scores_parsed",
            "usalign_scores_parsed",
            "cohort_disjointness_verified",
            "disjointness_verified",
            "dedup_passed",
            "screen_passed",
            "ready_for_enrollment",
        ):
            self.assertIs(scope[false_scope_key], False)
        self.assertEqual(
            scope["length_label_verification_scope"],
            USALIGN_LENGTH_LABEL_VERIFICATION_SCOPE,
        )
        fmt_contract = receipt_chain["native_output_format_contract"]
        self.assertEqual(
            fmt_contract["parser_contract"], USALIGN_RAW_OUTPUT_CONTRACT
        )
        self.assertIs(fmt_contract["producer_format_verified"], False)
        self.assertIs(fmt_contract["execution_verified"], False)
        self.assertIs(fmt_contract["native_format_verified"], False)
        self.assertEqual(
            fmt_contract["native_output_witness_status"],
            USALIGN_NATIVE_OUTPUT_WITNESS_STATUS,
        )

        # Round-trip verification (Mapping and canonical JSON bytes)
        self.assertEqual(
            verify_usalign_comparison_receipt(
                receipt_chain,
                comparison_evidence=evidence_chain,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            ),
            receipt_chain,
        )
        self.assertEqual(
            verify_usalign_comparison_receipt(
                canonical_json_bytes(receipt_chain),
                comparison_evidence=evidence_chain,
                plan_receipt=canonical_json_bytes(plan),
                inventory_source=raw_inv_bytes,
            ),
            receipt_chain,
        )

        # Domain-domain comparison with Structure_1/Structure_2 + LN= format
        dom_comp = plan["usalign_domain_domain_comparisons"][0]
        evidence_dom = self._make_domain_comparison_evidence(
            plan=plan,
            planned_comp=dom_comp,
            tm_query_token="0.28500",
            tm_target_token="0.51200",
        )
        receipt_dom = evaluate_usalign_structural_comparison(
            evidence_dom,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertEqual(receipt_dom["comparison_level"], "domain_domain")
        self.assertEqual(
            receipt_dom["planned_comparison_binding"]["length_field_kind"],
            "domain_residue_count",
        )
        self.assertEqual(
            receipt_dom["parsed_alignment"]["label_prefix"], "Structure"
        )
        self.assertEqual(
            receipt_dom["parsed_alignment"]["max_tm_score_token"], "0.51200"
        )
        self.assertIs(
            receipt_dom["parsed_alignment"]["blocks_disjointness"], True
        )
        self.assertEqual(
            receipt_dom["comparison_assessment_status"],
            "blocked_by_usalign_tm_score_ge_0_50",
        )
        self.assertEqual(
            verify_usalign_comparison_receipt(
                receipt_dom,
                comparison_evidence=evidence_dom,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            ),
            receipt_dom,
        )

    def test_asymmetric_scores_and_exact_0_50_decimal_boundary(self) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)
        chain_comp = next(
            c
            for c in plan["usalign_chain_chain_comparisons"]
            if c["left_sequence_length"] != c["right_sequence_length"]
        )

        for tm_q_tok, tm_t_tok, expected_blocks, expected_max_tok in (
            # Asymmetric: query < 0.50, target >= 0.50 -> blocks
            ("0.22000", "0.64000", True, "0.64000"),
            # Asymmetric: query >= 0.50, target < 0.50 -> blocks
            ("0.64000", "0.22000", True, "0.64000"),
            # Just below 0.50 (binary float rounds '0.49999999999999999999' to 0.5)
            ("0.49999999999999999999", "0.31000", False, "0.49999999999999999999"),
            ("0.31000", "4.9999999999999999999e-1", False, "4.9999999999999999999e-1"),
            # Exact 0.50 (including trailing zeros and exponent spellings) -> blocks
            ("0.50", "0.25", True, "0.50"),
            ("0.25", "0.5", True, "0.5"),
            ("5e-1", "0.10", True, "5e-1"),
            ("0.10", "50e-2", True, "50e-2"),
            ("0.50000000000000000000", "0.49999999999999999999", True, "0.50000000000000000000"),
            # Just above 0.50 -> blocks
            ("0.50000000000000000001", "0.10", True, "0.50000000000000000001"),
            # Boundary 0.0 and 1.0
            ("0", "0.0", False, "0"),
            ("1", "1.0", True, "1"),
            ("1e0", "0e0", True, "1e0"),
        ):
            with self.subTest(tm_q_tok=tm_q_tok, tm_t_tok=tm_t_tok):
                self.assertIs(
                    compute_usalign_tm_pair_blocks_disjointness(
                        tm_score_query_norm=tm_q_tok,
                        tm_score_target_norm=tm_t_tok,
                    ),
                    expected_blocks,
                )
                ev = self._make_chain_comparison_evidence(
                    plan=plan,
                    planned_comp=chain_comp,
                    tm_query_token=tm_q_tok,
                    tm_target_token=tm_t_tok,
                )
                rec = evaluate_usalign_structural_comparison(
                    ev,
                    plan_receipt=plan,
                    inventory_source=raw_inv_bytes,
                )
                self.assertIs(
                    rec["parsed_alignment"]["blocks_disjointness"],
                    expected_blocks,
                )
                self.assertIs(
                    rec["parsed_alignment"]["passes_tm_threshold"],
                    not expected_blocks,
                )
                self.assertEqual(
                    rec["parsed_alignment"]["max_tm_score_token"],
                    expected_max_tok,
                )

    def test_normalization_swap_altered_normalized_scores_and_missing_or_duplicate_blocks(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)
        chain_comp = next(
            c
            for c in plan["usalign_chain_chain_comparisons"]
            if c["left_sequence_length"] != c["right_sequence_length"]
        )
        base_ev = self._make_chain_comparison_evidence(
            plan=plan,
            planned_comp=chain_comp,
            tm_query_token="0.61000",
            tm_target_token="0.34000",
        )

        # 1. Normalization association swap in declared_normalized_scores with unchanged raw output
        swapped_decl_ev = copy.deepcopy(base_ev)
        swapped_decl_ev["declared_normalized_scores"][
            "tm_score_query_norm"
        ] = "0.34000"
        swapped_decl_ev["declared_normalized_scores"][
            "tm_score_target_norm"
        ] = "0.61000"
        with self.assertRaisesRegex(
            ValueError,
            r"swaps query .* and target .* TM-score normalizations relative to raw_output_bytes \(normalization association swap\)",
        ):
            evaluate_usalign_structural_comparison(
                swapped_decl_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # 2. Normalization association swap inside raw_output_bytes (Chain_1 given L=target_len, Chain_2 given L=query_len)
        q_id = str(chain_comp["left_structural_chain_id"])
        t_id = str(chain_comp["right_structural_chain_id"])
        q_len = int(chain_comp["left_sequence_length"])
        t_len = int(chain_comp["right_sequence_length"])
        raw_swapped_norm_len = self._build_raw_usalign_bytes(
            query_subject_id=q_id,
            target_subject_id=t_id,
            query_length=q_len,
            target_length=t_len,
            tm_query_token="0.61000",
            tm_target_token="0.34000",
            query_norm_len_override=t_len,
            target_norm_len_override=q_len,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"normalization association swap in raw output",
        ):
            parse_usalign_raw_output_bytes(
                raw_swapped_norm_len,
                expected_query_subject_id=q_id,
                expected_target_subject_id=t_id,
                expected_query_length=q_len,
                expected_target_length=t_len,
            )

        # 3. Altered normalized score with unchanged raw output and raw_output_sha256
        altered_q_ev = copy.deepcopy(base_ev)
        altered_q_ev["declared_normalized_scores"][
            "tm_score_query_norm"
        ] = "0.49000"
        with self.assertRaisesRegex(
            ValueError,
            r"tm_score_query_norm .* does not match raw_output_bytes query-normalized TM-score .* \(altered normalized score with unchanged raw output\)",
        ):
            evaluate_usalign_structural_comparison(
                altered_q_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        altered_max_ev = copy.deepcopy(base_ev)
        altered_max_ev["declared_normalized_scores"]["max_tm_score"] = "0.34000"
        with self.assertRaisesRegex(
            ValueError,
            r"declared_normalized_scores\.max_tm_score .* does not match recomputed max",
        ):
            evaluate_usalign_structural_comparison(
                altered_max_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        altered_blocks_ev = copy.deepcopy(base_ev)
        altered_blocks_ev["declared_normalized_scores"][
            "blocks_disjointness"
        ] = False
        with self.assertRaisesRegex(
            ValueError,
            r"declared_normalized_scores\.blocks_disjointness \(False\) does not match recomputed U02 blocking decision \(True\)",
        ):
            evaluate_usalign_structural_comparison(
                altered_blocks_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        preasserted_status_ev = copy.deepcopy(base_ev)
        preasserted_status_ev["declared_normalized_scores"][
            "normalization_status"
        ] = "raw_output_dual_normalization_verified"
        with self.assertRaisesRegex(
            ValueError,
            r"normalization_status must be 'source_attested_normalization'",
        ):
            evaluate_usalign_structural_comparison(
                preasserted_status_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # 4. Missing second normalization (Chain_1 only or Chain_2 only), duplicate labels, split blocks, and unsupported formats
        valid_raw_text = base_ev["raw_output_bytes"].decode("utf-8")
        missing_chain1_tm = "\n".join(
            line
            for line in valid_raw_text.splitlines()
            if "Chain_1: L=" not in line
        ).encode("utf-8") + b"\n"
        missing_chain2_tm = "\n".join(
            line
            for line in valid_raw_text.splitlines()
            if "Chain_2: L=" not in line
        ).encode("utf-8") + b"\n"
        dup_chain1_tm = (
            valid_raw_text
            + f"TM-score= 0.61000 (normalized by length of Chain_1: L={q_len}, d0=3.20)\n"
        ).encode("utf-8")
        split_multi_block = (valid_raw_text + valid_raw_text).encode("utf-8")
        mixed_prefix_raw = valid_raw_text.replace(
            "Name of Chain_2:", "Name of Structure_2:"
        ).encode("utf-8")
        unsupported_outfmt2 = (
            f"#PDBchain1\tPDBchain2\tTM1\tTM2\n{q_id}\t{t_id}\t0.6100\t0.3400\n"
        ).encode("utf-8")

        for bad_raw, expected_err in (
            (
                missing_chain1_tm,
                r"missing required TM-score normalization line\(s\) for slot\(s\) \['1'\]",
            ),
            (
                missing_chain2_tm,
                r"missing required TM-score normalization line\(s\) for slot\(s\) \['2'\]",
            ),
            (
                dup_chain1_tm,
                r"duplicate TM-score normalization line for 'Chain_1'",
            ),
            (
                split_multi_block,
                r"split or concatenated multi-pair output blocks are forbidden",
            ),
            (
                mixed_prefix_raw,
                r"mixes label prefix 'Structure' with earlier 'Chain'",
            ),
            (
                unsupported_outfmt2,
                r"unsupported or unrecognized line in US-align raw output contract",
            ),
        ):
            with self.subTest(expected_err=expected_err):
                with self.assertRaisesRegex(ValueError, expected_err):
                    parse_usalign_raw_output_bytes(bad_raw)

    def test_wrong_subjects_lengths_contract_mismatch_malformed_values_and_plan_binding(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)
        chain_comp = next(
            c
            for c in plan["usalign_chain_chain_comparisons"]
            if c["left_sequence_length"] != c["right_sequence_length"]
        )
        base_ev = self._make_chain_comparison_evidence(
            plan=plan,
            planned_comp=chain_comp,
            tm_query_token="0.31240",
            tm_target_token="0.42810",
        )
        q_id = str(chain_comp["left_structural_chain_id"])
        t_id = str(chain_comp["right_structural_chain_id"])
        q_len = int(chain_comp["left_sequence_length"])
        t_len = int(chain_comp["right_sequence_length"])

        # 1. Wrong subjects, swapped subjects, case-aliased subject, and wrong lengths in raw output
        swapped_subj_raw = self._build_raw_usalign_bytes(
            query_subject_id=t_id,
            target_subject_id=q_id,
            query_length=t_len,
            target_length=q_len,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"swaps query .* and target .* subjects relative to planned comparison",
        ):
            parse_usalign_raw_output_bytes(
                swapped_subj_raw,
                expected_query_subject_id=q_id,
                expected_target_subject_id=t_id,
                expected_query_length=q_len,
                expected_target_length=t_len,
            )

        case_mismatch_raw = self._build_raw_usalign_bytes(
            query_subject_id=q_id.lower(),
            target_subject_id=t_id,
            query_length=q_len,
            target_length=t_len,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"'Name of Chain_1' .* does not match expected query subject",
        ):
            parse_usalign_raw_output_bytes(
                case_mismatch_raw,
                expected_query_subject_id=q_id,
                expected_target_subject_id=t_id,
                expected_query_length=q_len,
                expected_target_length=t_len,
            )

        wrong_len_raw = self._build_raw_usalign_bytes(
            query_subject_id=q_id,
            target_subject_id=t_id,
            query_length=q_len + 1,
            target_length=t_len,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"'Length of Chain_1' .* does not match expected query length",
        ):
            parse_usalign_raw_output_bytes(
                wrong_len_raw,
                expected_query_subject_id=q_id,
                expected_target_subject_id=t_id,
                expected_query_length=q_len,
                expected_target_length=t_len,
            )

        # 2. Cross-level sequence_length vs domain_residue_count confusion and per-side coord hash mismatch
        cross_level_chain_ev = copy.deepcopy(base_ev)
        cross_level_chain_ev["query_subject"]["domain_residue_count"] = q_len
        with self.assertRaisesRegex(
            ValueError,
            r"for comparison_level='chain_chain' must use chain fields .* not domain fields",
        ):
            evaluate_usalign_structural_comparison(
                cross_level_chain_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        dom_comp = plan["usalign_domain_domain_comparisons"][0]
        cross_level_dom_ev = self._make_domain_comparison_evidence(
            plan=plan,
            planned_comp=dom_comp,
        )
        cross_level_dom_ev["query_subject"]["sequence_length"] = int(
            dom_comp["left_domain_residue_count"]
        )
        with self.assertRaisesRegex(
            ValueError,
            r"for comparison_level='domain_domain' must use domain fields .* not chain fields",
        ):
            evaluate_usalign_structural_comparison(
                cross_level_dom_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        wrong_coord_sha_ev = copy.deepcopy(base_ev)
        wrong_coord_sha_ev["target_subject"]["chain_coord_sha256"] = "0" * 64
        with self.assertRaisesRegex(
            ValueError,
            r"target_subject\.chain_coord_sha256 .* does not match planned right_chain_coord_sha256",
        ):
            evaluate_usalign_structural_comparison(
                wrong_coord_sha_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        reversed_key_ev = copy.deepcopy(base_ev)
        ck = list(base_ev["comparison_key"])
        reversed_key_ev["comparison_key"] = [ck[0], ck[1], ck[2], ck[4], ck[3]]
        with self.assertRaisesRegex(
            ValueError,
            r"is a reversed-alias key for canonical planned comparison",
        ):
            evaluate_usalign_structural_comparison(
                reversed_key_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        # 3. Parser contract mismatch, wrong raw hash, bad argv, and malformed values
        bad_contract_ev = copy.deepcopy(base_ev)
        bad_contract_ev["command_provenance"][
            "parser_contract"
        ] = "usalign_outfmt2_tsv_v1"
        with self.assertRaisesRegex(
            ValueError,
            r"parser_contract must be 'usalign_pairwise_dual_tm_text_v1'",
        ):
            evaluate_usalign_structural_comparison(
                bad_contract_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        bad_raw_sha_ev = copy.deepcopy(base_ev)
        bad_raw_sha_ev["raw_output_sha256"] = "f" * 64
        bad_raw_sha_ev["command_provenance"]["completion_receipt"][
            "raw_output_sha256"
        ] = "f" * 64
        with self.assertRaisesRegex(
            ValueError,
            r"raw_output_bytes_sha256 mismatch",
        ):
            evaluate_usalign_structural_comparison(
                bad_raw_sha_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        for bad_argv, argv_err in (
            (["TMalign", q_id, t_id], r"executable basename must be 'USalign' or 'usalign'"),
            (["USalign", q_id, t_id, "-fast"], r"unsupported or unrecognized US-align CLI option '-fast'"),
            (["USalign", q_id, t_id, "-outfmt", "2"], r"option '-outfmt' must be '0'"),
            (["USalign", t_id, q_id], r"positional arguments .* swap query .* and target"),
        ):
            with self.subTest(bad_argv=bad_argv):
                bad_argv_ev = copy.deepcopy(base_ev)
                bad_argv_ev["command_provenance"]["argv"] = bad_argv
                with self.assertRaisesRegex(ValueError, argv_err):
                    evaluate_usalign_structural_comparison(
                        bad_argv_ev,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

        for bad_tm_tok, tm_err in (
            ("NaN", r"must be finite \(not NaN or Inf\)"),
            ("Inf", r"must be finite \(not NaN or Inf\)"),
            ("-0.01", r"got negative value"),
            ("1.0001", r"must be in fractional range \[0\.0, 1\.0\]"),
            ("45%", r"not percent form"),
        ):
            with self.subTest(bad_tm_tok=bad_tm_tok):
                bad_tm_raw = self._build_raw_usalign_bytes(
                    query_subject_id=q_id,
                    target_subject_id=t_id,
                    query_length=q_len,
                    target_length=t_len,
                    tm_query_token=bad_tm_tok,
                )
                with self.assertRaisesRegex(ValueError, tm_err):
                    parse_usalign_raw_output_bytes(bad_tm_raw)

        # 4. Receipt tampering and forged readiness flags fail closed
        valid_receipt = evaluate_usalign_structural_comparison(
            base_ev,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        tampered_receipt = copy.deepcopy(valid_receipt)
        tampered_receipt["parsed_alignment"]["blocks_disjointness"] = True
        tampered_receipt = self._rehash_usalign_receipt(tampered_receipt)
        with self.assertRaisesRegex(
            ValueError,
            r"comparison_receipt\.parsed_alignment does not match deterministic re-evaluation",
        ):
            verify_usalign_comparison_receipt(
                tampered_receipt,
                comparison_evidence=base_ev,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )

        for forged_flag in (
            "scores_parsed",
            "usalign_scores_parsed",
            "producer_format_verified",
            "execution_verified",
            "independent_coordinate_length_extracted",
        ):
            with self.subTest(forged_flag=forged_flag):
                forged_ev = copy.deepcopy(base_ev)
                forged_ev[forged_flag] = True
                with self.assertRaisesRegex(
                    ValueError,
                    rf"cannot assert {forged_flag}=True",
                ):
                    evaluate_usalign_structural_comparison(
                        forged_ev,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

        # 5. Engineering size bounds
        with self.assertRaisesRegex(
            ValueError,
            r"exceeds engineering limit MAX_USALIGN_RAW_OUTPUT_BYTES",
        ):
            parse_usalign_raw_output_bytes(
                b"A" * (MAX_USALIGN_RAW_OUTPUT_BYTES + 1)
            )
        with self.assertRaisesRegex(
            ValueError,
            r"exceeds engineering limit MAX_USALIGN_RAW_OUTPUT_LINES",
        ):
            parse_usalign_raw_output_bytes(
                b"\n" * (MAX_USALIGN_RAW_OUTPUT_LINES + 1)
            )
        with self.assertRaisesRegex(
            ValueError,
            r"exceeds engineering limit MAX_USALIGN_RAW_LINE_CHARS",
        ):
            parse_usalign_raw_output_bytes(
                ("A" * (MAX_USALIGN_RAW_LINE_CHARS + 1) + "\n").encode("ascii")
            )
        with self.assertRaisesRegex(
            ValueError,
            r"subject token length .* exceeds MAX_USALIGN_FIELD_CHARS",
        ):
            parse_usalign_raw_output_bytes(
                f"Name of Chain_1: {'A' * (MAX_USALIGN_FIELD_CHARS + 1)}\n".encode(
                    "ascii"
                )
            )

    def test_rmsd_d0_presentation_float_bounds_and_literal_argv_operand_binding(
        self,
    ) -> None:
        fixture = _build_valid_inventory_fixture()
        raw_inv_bytes = canonical_json_bytes(fixture)
        plan = plan_dedup_comparisons(raw_inv_bytes)
        chain_comp = next(
            c
            for c in plan["usalign_chain_chain_comparisons"]
            if c["left_sequence_length"] != c["right_sequence_length"]
        )
        q_id = str(chain_comp["left_structural_chain_id"])
        t_id = str(chain_comp["right_structural_chain_id"])
        q_len = int(chain_comp["left_sequence_length"])
        t_len = int(chain_comp["right_sequence_length"])

        base_ev = self._make_chain_comparison_evidence(
            plan=plan,
            planned_comp=chain_comp,
            tm_query_token="0.31240",
            tm_target_token="0.42810",
        )

        # --- #1447 Negative tests: RMSD and d0 presentation float overflow/underflow ---
        for rmsd_tok, d0_q_tok, d0_t_tok, expected_err in (
            (
                "1e999",
                "3.20",
                "2.85",
                r"rmsd \('1e999'\) overflows IEEE-754 binary64 presentation float range",
            ),
            (
                "2.45",
                "1e999",
                "2.85",
                r"d0_1 \('1e999'\) overflows IEEE-754 binary64 presentation float range",
            ),
            (
                "2.45",
                "3.20",
                "1e999",
                r"d0_2 \('1e999'\) overflows IEEE-754 binary64 presentation float range",
            ),
            (
                "2.45",
                "1e-999",
                "2.85",
                r"d0_1 \('1e-999'\) underflows to 0\.0 in IEEE-754 binary64 presentation float",
            ),
            (
                "2.45",
                "3.20",
                "1e-400",
                r"d0_2 \('1e-400'\) underflows to 0\.0 in IEEE-754 binary64 presentation float",
            ),
            (
                "1e-999",
                "3.20",
                "2.85",
                r"rmsd \('1e-999'\) underflows to 0\.0 in IEEE-754 binary64 presentation float",
            ),
            (
                "1e-400",
                "3.20",
                "2.85",
                r"rmsd \('1e-400'\) underflows to 0\.0 in IEEE-754 binary64 presentation float",
            ),
        ):
            with self.subTest(
                rmsd_tok=rmsd_tok, d0_q_tok=d0_q_tok, d0_t_tok=d0_t_tok
            ):
                bad_raw = self._build_raw_usalign_bytes(
                    query_subject_id=q_id,
                    target_subject_id=t_id,
                    query_length=q_len,
                    target_length=t_len,
                    rmsd_token=rmsd_tok,
                    d0_query_token=d0_q_tok,
                    d0_target_token=d0_t_tok,
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    parse_usalign_raw_output_bytes(
                        bad_raw,
                        expected_query_subject_id=q_id,
                        expected_target_subject_id=t_id,
                        expected_query_length=q_len,
                        expected_target_length=t_len,
                    )
                # Full receipt path (without optional declared_normalized_scores['rmsd'] so raw parser is reached)
                bad_ev_no_decl_rmsd = self._make_chain_comparison_evidence(
                    plan=plan,
                    planned_comp=chain_comp,
                    raw_output_bytes=bad_raw,
                )
                bad_ev_no_decl_rmsd["declared_normalized_scores"].pop(
                    "rmsd", None
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    evaluate_usalign_structural_comparison(
                        bad_ev_no_decl_rmsd,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )
                # Full receipt path when declared_normalized_scores['rmsd'] is also set
                bad_ev_with_decl_rmsd = self._make_chain_comparison_evidence(
                    plan=plan,
                    planned_comp=chain_comp,
                    raw_output_bytes=bad_raw,
                )
                bad_ev_with_decl_rmsd["declared_normalized_scores"][
                    "rmsd"
                ] = rmsd_tok
                with self.assertRaisesRegex(ValueError, expected_err):
                    evaluate_usalign_structural_comparison(
                        bad_ev_with_decl_rmsd,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

        # --- #1447 Positive controls: zero RMSD, ordinary values, and small representable positive values ---
        for rmsd_tok, d0_q_tok, d0_t_tok, exp_rmsd_flt, exp_d0_q_flt, exp_d0_t_flt in (
            ("0", "3.20", "2.85", 0.0, 3.2, 2.85),
            ("0.00", "3.20", "2.85", 0.0, 3.2, 2.85),
            ("2.45", "3.20", "2.85", 2.45, 3.2, 2.85),
            ("0.0001", "0.0001", "0.0002", 1e-4, 1e-4, 2e-4),
            ("1e-300", "1e-300", "2e-300", 1e-300, 1e-300, 2e-300),
        ):
            with self.subTest(
                pos_rmsd_tok=rmsd_tok,
                pos_d0_q_tok=d0_q_tok,
                pos_d0_t_tok=d0_t_tok,
            ):
                good_raw = self._build_raw_usalign_bytes(
                    query_subject_id=q_id,
                    target_subject_id=t_id,
                    query_length=q_len,
                    target_length=t_len,
                    rmsd_token=rmsd_tok,
                    d0_query_token=d0_q_tok,
                    d0_target_token=d0_t_tok,
                )
                parsed = parse_usalign_raw_output_bytes(
                    good_raw,
                    expected_query_subject_id=q_id,
                    expected_target_subject_id=t_id,
                    expected_query_length=q_len,
                    expected_target_length=t_len,
                )
                self.assertEqual(parsed["rmsd_token"], rmsd_tok)
                self.assertEqual(parsed["d0_query_norm_token"], d0_q_tok)
                self.assertEqual(parsed["d0_target_norm_token"], d0_t_tok)
                self.assertEqual(parsed["rmsd"], exp_rmsd_flt)
                self.assertEqual(parsed["d0_query_norm"], exp_d0_q_flt)
                self.assertEqual(parsed["d0_target_norm"], exp_d0_t_flt)
                self.assertGreater(parsed["d0_query_norm"], 0.0)
                self.assertGreater(parsed["d0_target_norm"], 0.0)

                good_ev = self._make_chain_comparison_evidence(
                    plan=plan,
                    planned_comp=chain_comp,
                    raw_output_bytes=good_raw,
                )
                good_ev["declared_normalized_scores"]["rmsd"] = rmsd_tok
                rec = evaluate_usalign_structural_comparison(
                    good_ev,
                    plan_receipt=plan,
                    inventory_source=raw_inv_bytes,
                )
                self.assertEqual(
                    rec["parsed_alignment"]["rmsd_token"], rmsd_tok
                )
                self.assertEqual(rec["parsed_alignment"]["rmsd"], exp_rmsd_flt)
                self.assertEqual(
                    rec["parsed_alignment"]["d0_query_norm"], exp_d0_q_flt
                )
                self.assertEqual(
                    rec["parsed_alignment"]["d0_target_norm"], exp_d0_t_flt
                )
                self.assertEqual(
                    verify_usalign_comparison_receipt(
                        rec,
                        comparison_evidence=good_ev,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    ),
                    rec,
                )

        # --- #1448 Negative tests: argv positional operand binding to query_subject_id and target_subject_id ---
        for bad_argv, expected_argv_err in (
            (
                ["USalign", "unrelated_q.pdb", "unrelated_t.pdb"],
                r"positional arguments \['unrelated_q\.pdb', 'unrelated_t\.pdb'\] must literally equal bound \[query_subject_id, target_subject_id\]",
            ),
            (
                ["USalign", f"./{t_id}", f"./{q_id}"],
                r"positional arguments .* must literally equal bound \[query_subject_id, target_subject_id\]",
            ),
            (
                ["USalign", q_id, f"./{q_id}"],
                r"positional arguments .* must literally equal bound \[query_subject_id, target_subject_id\]",
            ),
            (
                ["USalign", q_id, "wrong_target"],
                r"positional arguments .* must literally equal bound \[query_subject_id, target_subject_id\]",
            ),
            (
                ["USalign", "wrong_query", t_id],
                r"positional arguments .* must literally equal bound \[query_subject_id, target_subject_id\]",
            ),
            (
                ["USalign", f"./{q_id}", t_id],
                r"positional arguments .* must literally equal bound \[query_subject_id, target_subject_id\]",
            ),
            (
                ["USalign", t_id, q_id],
                r"positional arguments .* swap query .* and target",
            ),
            (
                ["USalign", q_id, q_id],
                r"query_structure and target_structure positional arguments must be distinct",
            ),
        ):
            with self.subTest(bad_chain_argv=bad_argv):
                bad_argv_ev = copy.deepcopy(base_ev)
                bad_argv_ev["command_provenance"]["argv"] = bad_argv
                with self.assertRaisesRegex(ValueError, expected_argv_err):
                    evaluate_usalign_structural_comparison(
                        bad_argv_ev,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

        # Also verify domain_domain literal operand binding
        dom_comp = plan["usalign_domain_domain_comparisons"][0]
        dom_q_id = str(dom_comp["left_domain_id"])
        dom_t_id = str(dom_comp["right_domain_id"])
        base_dom_ev = self._make_domain_comparison_evidence(
            plan=plan,
            planned_comp=dom_comp,
        )
        for bad_dom_argv, expected_dom_err in (
            (
                ["USalign", "unrelated_dom_q.pdb", "unrelated_dom_t.pdb"],
                r"positional arguments .* must literally equal bound \[query_subject_id, target_subject_id\]",
            ),
            (
                ["USalign", f"./{dom_t_id}", f"./{dom_q_id}"],
                r"positional arguments .* must literally equal bound \[query_subject_id, target_subject_id\]",
            ),
            (
                ["USalign", dom_q_id, f"./{dom_q_id}"],
                r"positional arguments .* must literally equal bound \[query_subject_id, target_subject_id\]",
            ),
            (
                ["USalign", dom_q_id, "wrong_dom_target"],
                r"positional arguments .* must literally equal bound \[query_subject_id, target_subject_id\]",
            ),
            (
                ["USalign", "wrong_dom_query", dom_t_id],
                r"positional arguments .* must literally equal bound \[query_subject_id, target_subject_id\]",
            ),
        ):
            with self.subTest(bad_dom_argv=bad_dom_argv):
                bad_dom_ev = copy.deepcopy(base_dom_ev)
                bad_dom_ev["command_provenance"]["argv"] = bad_dom_argv
                with self.assertRaisesRegex(ValueError, expected_dom_err):
                    evaluate_usalign_structural_comparison(
                        bad_dom_ev,
                        plan_receipt=plan,
                        inventory_source=raw_inv_bytes,
                    )

        # Positive controls for #1448 (exact literal subject IDs in canonical order)
        valid_chain_rec = evaluate_usalign_structural_comparison(
            base_ev,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertEqual(
            valid_chain_rec["command_provenance_summary"]["positional_roles"],
            {"query_structure": q_id, "target_structure": t_id},
        )
        valid_dom_rec = evaluate_usalign_structural_comparison(
            base_dom_ev,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        self.assertEqual(
            valid_dom_rec["command_provenance_summary"]["positional_roles"],
            {"query_structure": dom_q_id, "target_structure": dom_t_id},
        )


class TestDedupLineageIntegration(unittest.TestCase):
    """Focused tests for Stage 3 end-to-end deduplication lineage integration and verification (Task 1603)."""

    _usalign_helper = TestUSAlignDualNormalizationParser()

    @classmethod
    def _build_complete_lineage_fixture(
        cls,
        inventory_fixture: Mapping[str, Any] | None = None,
        *,
        include_child_receipts: bool = False,
    ) -> tuple[dict[str, Any], bytes, dict[str, Any], dict[str, Any]]:
        fixture = (
            _build_valid_inventory_fixture()
            if inventory_fixture is None
            else copy.deepcopy(dict(inventory_fixture))
        )
        raw_inv_bytes = canonical_json_bytes(fixture)
        bound_inv = bind_dedup_inventory(raw_inv_bytes)
        plan = plan_dedup_comparisons(raw_inv_bytes)
        subjects, subjects_sha = (
            TestMMseqs2SequenceScreenParser._build_subject_inventory_from_fixture(
                fixture
            )
        )
        mmseqs_bundle: dict[str, Any] = {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": bool(plan["synthetic_fixture"]),
            "invocations": (
                []
                if len(plan["mmseqs2_sequence_comparisons"]) == 0
                else [
                    TestMMseqs2SequenceScreenParser._make_invocation(
                        invocation_id="inv_primary_bi",
                        screen_mode="primary_bidirectional",
                        direction="bidirectional",
                        subjects=subjects,
                        subjects_sha=subjects_sha,
                        raw_tsv_bytes=b"",
                    ),
                    TestMMseqs2SequenceScreenParser._make_invocation(
                        invocation_id="inv_guard_ltr",
                        screen_mode="domain_coverage_guard",
                        direction="left_to_right",
                        subjects=subjects,
                        subjects_sha=subjects_sha,
                        raw_tsv_bytes=b"",
                    ),
                    TestMMseqs2SequenceScreenParser._make_invocation(
                        invocation_id="inv_guard_rtl",
                        screen_mode="domain_coverage_guard",
                        direction="right_to_left",
                        subjects=subjects,
                        subjects_sha=subjects_sha,
                        raw_tsv_bytes=b"",
                        conversion_mode="integrated_easy_search",
                    ),
                ]
            ),
        }

        usalign_evidences: list[dict[str, Any]] = []
        for comp in plan["usalign_chain_chain_comparisons"]:
            usalign_evidences.append(
                cls._usalign_helper._make_chain_comparison_evidence(
                    plan=plan,
                    planned_comp=comp,
                    tm_query_token="0.29100",
                    tm_target_token="0.38400",
                )
            )
        for comp in plan["usalign_domain_domain_comparisons"]:
            usalign_evidences.append(
                cls._usalign_helper._make_domain_comparison_evidence(
                    plan=plan,
                    planned_comp=comp,
                    tm_query_token="0.26400",
                    tm_target_token="0.39200",
                )
            )

        lineage_evidence: dict[str, Any] = {
            "schema": DEDUP_LINEAGE_EVIDENCE_SCHEMA,
            "synthetic_fixture": bool(plan["synthetic_fixture"]),
            "raw_inventory_sha256": bound_inv["raw_inventory_sha256"],
            "canonical_inventory_sha256": bound_inv[
                "canonical_inventory_sha256"
            ],
            "dedup_inventory_receipt_sha256": bound_inv[
                "dedup_inventory_receipt_sha256"
            ],
            "dedup_pair_plan_receipt_sha256": plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "inventory_source": copy.deepcopy(fixture),
            "mmseqs2_evidence_bundle": mmseqs_bundle,
            "usalign_comparison_evidences": usalign_evidences,
        }
        if include_child_receipts:
            mm_rec = evaluate_mmseqs2_sequence_screen(
                mmseqs_bundle,
                plan_receipt=plan,
                inventory_source=raw_inv_bytes,
            )
            us_recs = [
                evaluate_usalign_structural_comparison(
                    ev,
                    plan_receipt=plan,
                    inventory_source=raw_inv_bytes,
                )
                for ev in usalign_evidences
            ]
            lineage_evidence["plan_receipt"] = copy.deepcopy(plan)
            lineage_evidence["mmseqs2_screen_receipt"] = mm_rec
            lineage_evidence["usalign_comparison_receipts"] = us_recs

        return fixture, raw_inv_bytes, plan, lineage_evidence

    @staticmethod
    def _rehash_lineage_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
        updated = copy.deepcopy(dict(receipt))
        updated.pop("dedup_lineage_receipt_sha256", None)
        updated["dedup_lineage_receipt_sha256"] = canonical_json_sha256(updated)
        return updated

    def test_complete_synthetic_coverage_is_unevaluable_not_real_disjointness_and_immutability(
        self,
    ) -> None:
        fixture, raw_inv_bytes, plan, lineage_evidence = (
            self._build_complete_lineage_fixture(include_child_receipts=True)
        )
        snapshot = copy.deepcopy(lineage_evidence)

        receipt = evaluate_dedup_lineage(lineage_evidence)
        self.assertEqual(lineage_evidence, snapshot)

        self.assertEqual(receipt["schema"], DEDUP_LINEAGE_RECEIPT_SCHEMA)
        self.assertEqual(DEDUP_LINEAGE_SCHEMA, DEDUP_LINEAGE_RECEIPT_SCHEMA)
        self.assertEqual(receipt["stage3_status"], DEDUP_LINEAGE_STAGE3_STATUS)
        self.assertEqual(receipt["dedup_lineage_status"], DEDUP_LINEAGE_STATUS)

        # Distinct derived status fields: complete coverage of supplied inventory
        # sets comparison_evidence_complete=True, but NEVER promotes source_inventory_complete
        # or screen_result to a permissive pass value.
        self.assertIs(receipt["contract_valid"], True)
        self.assertIs(receipt["comparison_evidence_complete"], True)
        self.assertIs(receipt["source_inventory_complete"], False)
        self.assertIs(receipt["execution_verified"], False)
        self.assertIs(receipt["native_format_verified"], False)
        self.assertIs(receipt["producer_format_verified"], False)
        self.assertIs(receipt["search_completeness_verified"], False)
        self.assertIs(receipt["blocking_hit_present"], False)
        self.assertEqual(
            receipt["screen_result"],
            "unevaluable_pending_source_completeness_and_execution_verification",
        )
        self.assertIn(
            receipt["screen_result"],
            ALLOWED_DEDUP_LINEAGE_SCREEN_RESULTS,
        )

        # Native format verification block remains explicitly False
        nfv = receipt["native_format_verification"]
        self.assertIs(nfv["native_format_verified"], False)
        self.assertIs(nfv["producer_format_verified"], False)
        self.assertIs(nfv["mmseqs2_native_format_verified"], False)
        self.assertIs(nfv["usalign_producer_format_verified"], False)
        self.assertIs(nfv["usalign_native_format_verified"], False)
        self.assertIs(nfv["independent_coordinate_length_extracted"], False)

        # Readiness, execution, disjointness, and enrollment flags remain False
        for flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "sequence_fold_dedup_verified",
        ):
            self.assertIs(receipt[flag], False)
        self.assertIsNone(receipt["selected_identifier"])
        self.assertEqual(receipt["registration_status"], REGISTRATION_STATUS)

        scope = receipt["coverage_and_verification_scope"]
        self.assertIs(scope["contract_valid"], True)
        self.assertIs(scope["comparison_evidence_complete"], True)
        for false_scope_flag in (
            "source_inventory_complete",
            "parent_model_coverage_verified",
            "inventory_completeness_verified",
            "omitted_parent_chains_detectable_from_inventory_only",
            "residue_position_map_verified",
            "independent_coordinate_length_extracted",
            "execution_verified",
            "producer_format_verified",
            "native_format_verified",
            "search_completeness_verified",
            "mmseqs2_screen_executed",
            "usalign_screen_executed",
            "scores_parsed",
            "mmseqs2_scores_parsed",
            "usalign_scores_parsed",
            "lineage_verified",
            "dedup_lineage_verified",
            "all_pairs_passed",
            "cohort_disjointness_verified",
            "disjointness_verified",
            "dedup_passed",
            "screen_passed",
            "ready_for_enrollment",
        ):
            self.assertIs(scope[false_scope_flag], False, msg=false_scope_flag)

        counts = receipt["counts"]
        self.assertEqual(counts["planned_mmseqs2_comparisons"], 135)
        self.assertEqual(counts["observed_mmseqs2_comparisons"], 135)
        self.assertEqual(counts["unassessed_mmseqs2_comparisons"], 0)
        self.assertEqual(counts["blocking_mmseqs2_comparisons"], 0)
        self.assertEqual(counts["planned_usalign_chain_chain_comparisons"], 71)
        self.assertEqual(counts["observed_usalign_chain_chain_comparisons"], 71)
        self.assertEqual(
            counts["unassessed_usalign_chain_chain_comparisons"], 0
        )
        self.assertEqual(counts["blocking_usalign_chain_chain_comparisons"], 0)
        self.assertEqual(
            counts["planned_usalign_domain_domain_comparisons"], 96
        )
        self.assertEqual(
            counts["observed_usalign_domain_domain_comparisons"], 96
        )
        self.assertEqual(
            counts["unassessed_usalign_domain_domain_comparisons"], 0
        )
        self.assertEqual(
            counts["blocking_usalign_domain_domain_comparisons"], 0
        )
        self.assertEqual(counts["planned_total_comparison_products"], 302)
        self.assertEqual(counts["observed_total_comparison_products"], 302)
        self.assertEqual(counts["unassessed_total_comparison_products"], 0)
        self.assertEqual(counts["total_blocking_comparisons"], 0)
        self.assertEqual(counts["blocked_accession_pairs"], 0)
        self.assertEqual(
            counts["unevaluable_non_blocking_accession_pairs"], 47
        )

        digests = receipt["comparison_key_set_digests"]
        self.assertEqual(
            digests["planned_mmseqs2_comparison_keys_sha256"],
            digests["observed_mmseqs2_comparison_keys_sha256"],
        )
        self.assertEqual(
            digests["planned_usalign_chain_chain_comparison_keys_sha256"],
            digests["observed_usalign_chain_chain_comparison_keys_sha256"],
        )
        self.assertEqual(
            digests["planned_usalign_domain_domain_comparison_keys_sha256"],
            digests["observed_usalign_domain_domain_comparison_keys_sha256"],
        )

        # Keyword invocation and aliases produce the exact same deterministic receipt
        kw_receipt = build_dedup_lineage(
            inventory_source=raw_inv_bytes,
            mmseqs2_evidence_bundle=lineage_evidence["mmseqs2_evidence_bundle"],
            usalign_comparison_evidences=tuple(
                lineage_evidence["usalign_comparison_evidences"]
            ),
            plan_receipt=plan,
            mmseqs2_screen_receipt=lineage_evidence["mmseqs2_screen_receipt"],
            usalign_comparison_receipts=tuple(
                lineage_evidence["usalign_comparison_receipts"]
            ),
        )
        self.assertEqual(kw_receipt, receipt)
        self.assertEqual(integrate_dedup_lineage(lineage_evidence), receipt)

        # Verify receipt round-trip on Mapping and canonical JSON bytes
        verified_map = verify_dedup_lineage_receipt(receipt, lineage_evidence)
        self.assertEqual(verified_map, receipt)
        verified_bytes = verify_dedup_lineage(
            canonical_json_bytes(receipt),
            inventory_source=fixture,
            mmseqs2_evidence_bundle=lineage_evidence["mmseqs2_evidence_bundle"],
            usalign_comparison_evidences=lineage_evidence[
                "usalign_comparison_evidences"
            ],
        )
        self.assertEqual(verified_bytes, receipt)

        # Non-canonical JSON bytes for lineage_receipt fail closed
        with self.assertRaisesRegex(
            ValueError,
            r"lineage_receipt raw bytes must be canonical UTF-8 JSON bytes",
        ):
            verify_dedup_lineage_receipt(
                canonical_json_bytes(receipt) + b"\n",
                lineage_evidence,
            )

    def test_aggregate_inventory_pin_consistency_across_bytes_and_mapping_and_replay(
        self,
    ) -> None:
        fixture, raw_inv_bytes, plan, base_ev = (
            self._build_complete_lineage_fixture(include_child_receipts=True)
        )
        bytes_bound_inv = bind_dedup_inventory(raw_inv_bytes)
        mapping_only_bound_inv = bind_dedup_inventory(fixture)

        # Standalone binder preserves Mapping provenance semantics (raw_inventory_sha256 is None)
        self.assertEqual(
            mapping_only_bound_inv["inventory_source_kind"], "mapping"
        )
        self.assertIsNone(mapping_only_bound_inv["raw_inventory_sha256"])
        self.assertEqual(
            bytes_bound_inv["inventory_source_kind"], "raw_json_bytes"
        )
        self.assertIsNotNone(bytes_bound_inv["raw_inventory_sha256"])
        self.assertNotEqual(
            mapping_only_bound_inv["dedup_inventory_receipt_sha256"],
            bytes_bound_inv["dedup_inventory_receipt_sha256"],
        )

        # Aggregate binds canonical bytes consistently for both bytes and Mapping inventory_source,
        # with all four optional pins, expected_inventory_sha256, and with or without optional plan_receipt.
        expected_pins = {
            "raw_inventory_sha256": bytes_bound_inv["raw_inventory_sha256"],
            "canonical_inventory_sha256": bytes_bound_inv[
                "canonical_inventory_sha256"
            ],
            "dedup_inventory_receipt_sha256": bytes_bound_inv[
                "dedup_inventory_receipt_sha256"
            ],
            "dedup_pair_plan_receipt_sha256": plan[
                "dedup_pair_plan_receipt_sha256"
            ],
        }

        reference_receipt: dict[str, Any] | None = None
        for src_label, inv_src in (
            ("mapping", copy.deepcopy(fixture)),
            ("canonical_bytes", raw_inv_bytes),
        ):
            for with_plan in (False, True):
                with self.subTest(
                    inventory_source_kind=src_label,
                    include_plan_receipt=with_plan,
                ):
                    ev = copy.deepcopy(base_ev)
                    ev["inventory_source"] = inv_src
                    if not with_plan:
                        ev.pop("plan_receipt", None)
                    rec = evaluate_dedup_lineage(
                        ev,
                        expected_inventory_sha256=expected_pins[
                            "raw_inventory_sha256"
                        ],
                    )
                    for pin_key, pin_val in expected_pins.items():
                        self.assertEqual(rec[pin_key], pin_val, msg=pin_key)
                    if reference_receipt is None:
                        reference_receipt = rec
                    else:
                        self.assertEqual(rec, reference_receipt)

        assert reference_receipt is not None

        # Replay of the aggregate receipt's own emitted pins back into lineage_evidence succeeds
        for replay_src_label, replay_inv_src in (
            ("mapping", copy.deepcopy(fixture)),
            ("canonical_bytes", raw_inv_bytes),
        ):
            with self.subTest(own_output_pin_replay=replay_src_label):
                replay_ev = copy.deepcopy(base_ev)
                replay_ev["inventory_source"] = replay_inv_src
                for pin_key in expected_pins:
                    replay_ev[pin_key] = reference_receipt[pin_key]
                replayed_rec = evaluate_dedup_lineage(
                    replay_ev,
                    expected_inventory_sha256=reference_receipt[
                        "raw_inventory_sha256"
                    ],
                )
                self.assertEqual(replayed_rec, reference_receipt)
                self.assertEqual(
                    verify_dedup_lineage_receipt(
                        reference_receipt,
                        replay_ev,
                        expected_inventory_sha256=reference_receipt[
                            "raw_inventory_sha256"
                        ],
                    ),
                    reference_receipt,
                )

        # Reject the old Mapping-only dedup_inventory_receipt_sha256 pin on both Mapping and bytes inputs
        for reject_src_label, reject_inv_src in (
            ("mapping", copy.deepcopy(fixture)),
            ("canonical_bytes", raw_inv_bytes),
        ):
            with self.subTest(
                reject_mapping_only_inventory_receipt_pin=reject_src_label
            ):
                bad_map_pin_ev = copy.deepcopy(base_ev)
                bad_map_pin_ev["inventory_source"] = reject_inv_src
                bad_map_pin_ev["dedup_inventory_receipt_sha256"] = (
                    mapping_only_bound_inv["dedup_inventory_receipt_sha256"]
                )
                with self.assertRaisesRegex(
                    ValueError,
                    r"lineage_evidence\.dedup_inventory_receipt_sha256 .* does not match recomputed dedup_inventory_receipt_sha256",
                ):
                    evaluate_dedup_lineage(bad_map_pin_ev)

        # Reject altered optional pins and altered expected_inventory_sha256
        altered_sha = _sha256_ascii("altered_pin_value")
        for pin_field, expected_err in (
            (
                "raw_inventory_sha256",
                r"lineage_evidence\.raw_inventory_sha256 .* does not match recomputed raw_inventory_sha256",
            ),
            (
                "canonical_inventory_sha256",
                r"lineage_evidence\.canonical_inventory_sha256 .* does not match recomputed canonical_inventory_sha256",
            ),
            (
                "dedup_inventory_receipt_sha256",
                r"lineage_evidence\.dedup_inventory_receipt_sha256 .* does not match recomputed dedup_inventory_receipt_sha256",
            ),
            (
                "dedup_pair_plan_receipt_sha256",
                r"lineage_evidence\.dedup_pair_plan_receipt_sha256 .* does not match recomputed dedup_pair_plan_receipt_sha256",
            ),
        ):
            with self.subTest(altered_pin_field=pin_field):
                bad_pin_ev = copy.deepcopy(base_ev)
                bad_pin_ev[pin_field] = altered_sha
                with self.assertRaisesRegex(ValueError, expected_err):
                    evaluate_dedup_lineage(bad_pin_ev)

        with self.subTest(altered_expected_inventory_sha256=True):
            with self.assertRaisesRegex(
                ValueError,
                r"expected_inventory_sha256 mismatch",
            ):
                evaluate_dedup_lineage(
                    base_ev,
                    expected_inventory_sha256=altered_sha,
                )

    def test_aggregate_unresolved_bindings_summary_consistency_and_replay_rejection(
        self,
    ) -> None:
        _, _, plan, base_ev = self._build_complete_lineage_fixture(
            include_child_receipts=True
        )
        receipt = evaluate_dedup_lineage(base_ev)

        # Plan policy bindings are all explicit_bound (so plan unresolved_bindings.has_unresolved_bindings is False)
        self.assertIs(
            plan["unresolved_bindings"]["has_unresolved_bindings"], False
        )

        # Aggregate receipt preserves original policy-binding details while setting the 4 aggregate
        # unverified/unresolved flags to True and recomputing has_unresolved_bindings=True.
        ub = receipt["unresolved_bindings"]
        self.assertIs(ub["domain_decomposition_policy_unresolved"], False)
        self.assertIs(ub["round2_reference_policy_unresolved"], False)
        self.assertIs(ub["onesar_reference_policy_unresolved"], False)
        self.assertEqual(ub["candidate_targets_with_unresolved_domains"], [])
        self.assertEqual(
            ub["development_exclusions_with_unresolved_references"], []
        )
        self.assertEqual(
            ub["development_exclusions_with_unresolved_domains"], []
        )
        self.assertIs(ub["source_inventory_completeness_unverified"], True)
        self.assertIs(ub["mmseqs2_search_settings_unresolved"], True)
        self.assertIs(ub["mmseqs2_native_output_witness_unresolved"], True)
        self.assertIs(ub["usalign_native_output_witness_unresolved"], True)
        self.assertIs(ub["has_unresolved_bindings"], True)
        self.assertEqual(
            ub["has_unresolved_bindings"],
            any(
                bool(v)
                for k, v in ub.items()
                if k != "has_unresolved_bindings"
            ),
        )

        # Complete supplied low-score evidence remains source/native unverified and unevaluable, all gates False
        self.assertIs(receipt["comparison_evidence_complete"], True)
        self.assertIs(receipt["source_inventory_complete"], False)
        self.assertIs(receipt["native_format_verified"], False)
        self.assertIs(receipt["producer_format_verified"], False)
        self.assertIs(receipt["execution_verified"], False)
        self.assertIs(receipt["search_completeness_verified"], False)
        self.assertEqual(
            receipt["screen_result"],
            "unevaluable_pending_source_completeness_and_execution_verification",
        )
        for gate_flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "sequence_fold_dedup_verified",
        ):
            self.assertIs(receipt[gate_flag], False)

        # Replaying a tampered + rehashed receipt with has_unresolved_bindings=False (or any altered detail flag) fails closed
        for bad_ub_key, bad_ub_val in (
            ("has_unresolved_bindings", False),
            ("source_inventory_completeness_unverified", False),
            ("mmseqs2_search_settings_unresolved", False),
            ("mmseqs2_native_output_witness_unresolved", False),
            ("usalign_native_output_witness_unresolved", False),
            ("domain_decomposition_policy_unresolved", True),
        ):
            with self.subTest(tampered_unresolved_binding=bad_ub_key):
                tampered_ub_rec = copy.deepcopy(receipt)
                tampered_ub_rec["unresolved_bindings"][bad_ub_key] = bad_ub_val
                tampered_ub_rec = self._rehash_lineage_receipt(tampered_ub_rec)
                with self.assertRaisesRegex(
                    ValueError,
                    r"lineage_receipt\.unresolved_bindings is derived and not caller-authoritative",
                ):
                    verify_dedup_lineage_receipt(tampered_ub_rec, base_ev)

    def test_omitted_whole_chain_or_domain_source_attestation_never_promotes_source_inventory_complete(
        self,
    ) -> None:
        # Build an inventory where cand_t1_001 omits chain B (declaring only chain A and domain A:d1)
        # and cand_t2_001 omits domain d2 (declaring only domain A:d1), and parent_model_coverage is "unassessed".
        reduced_inv = _build_valid_inventory_fixture()
        reduced_inv["parent_model_coverage_attestation"] = "unassessed"
        reduced_inv["candidate_targets"][0]["parent_model_coverage"] = (
            "unassessed"
        )
        reduced_inv["candidate_targets"][0]["polymer_chains"] = [
            reduced_inv["candidate_targets"][0]["polymer_chains"][0]
        ]
        reduced_inv["candidate_targets"][0]["structural_domains"] = [
            reduced_inv["candidate_targets"][0]["structural_domains"][0]
        ]
        reduced_inv["candidate_targets"][1]["structural_domains"] = [
            _make_domain("cand_t2_001", "A", "d1", 1, 26)
        ]

        _, _, _, reduced_lineage_ev = self._build_complete_lineage_fixture(
            reduced_inv
        )
        reduced_receipt = evaluate_dedup_lineage(reduced_lineage_ev)

        # Even though 100% of planned comparisons for the supplied inventory are covered,
        # source_inventory_complete remains False and screen_result remains unevaluable.
        self.assertIs(reduced_receipt["comparison_evidence_complete"], True)
        self.assertIs(reduced_receipt["source_inventory_complete"], False)
        self.assertIs(
            reduced_receipt["coverage_and_verification_scope"][
                "source_inventory_complete"
            ],
            False,
        )
        self.assertIs(
            reduced_receipt["coverage_and_verification_scope"][
                "parent_model_coverage_verified"
            ],
            False,
        )
        self.assertIs(
            reduced_receipt["coverage_and_verification_scope"][
                "inventory_completeness_verified"
            ],
            False,
        )
        self.assertIs(
            reduced_receipt["coverage_and_verification_scope"][
                "omitted_parent_chains_detectable_from_inventory_only"
            ],
            False,
        )
        self.assertIs(
            reduced_receipt["unresolved_bindings"][
                "source_inventory_completeness_unverified"
            ],
            True,
        )
        self.assertEqual(
            reduced_receipt["screen_result"],
            "unevaluable_pending_source_completeness_and_execution_verification",
        )

        # Attempting to claim verified/complete parent model coverage or source_inventory_complete=True fails closed
        for bad_cov in ("complete", "verified", "coordinate_verified"):
            with self.subTest(bad_parent_model_coverage=bad_cov):
                bad_inv = copy.deepcopy(reduced_inv)
                bad_inv["parent_model_coverage_attestation"] = bad_cov
                bad_ev = copy.deepcopy(reduced_lineage_ev)
                bad_ev["inventory_source"] = bad_inv
                with self.assertRaises(ValueError):
                    evaluate_dedup_lineage(bad_ev)

    def test_missing_one_comparison_or_screen_or_direction_or_level_fails_closed(
        self,
    ) -> None:
        fixture, _, plan, base_ev = self._build_complete_lineage_fixture()

        # 1a. Missing 1 MMseqs2 comparison key (restrict primary_bidirectional to target_to_development only, omitting the 1 in_cohort key)
        with self.subTest(case="missing_one_mmseqs2_in_cohort_comparison_key"):
            ev_missing_one_mm = copy.deepcopy(base_ev)
            ev_missing_one_mm["mmseqs2_evidence_bundle"]["invocations"][0][
                "pair_scope"
            ] = "target_to_development"
            with self.assertRaisesRegex(
                ValueError,
                r"MMseqs2 sequence screen coverage is incomplete in dedup_lineage: missing 1 of 135 planned comparison\(s\)",
            ):
                evaluate_dedup_lineage(ev_missing_one_mm)

        # 1b. Missing MMseqs2 comparison keys by dropping 1 dev chain from query_subject_inventory in right_to_left
        with self.subTest(case="missing_mmseqs2_subject_inventory_chain"):
            ev_missing_subj_mm = copy.deepcopy(base_ev)
            inv2 = ev_missing_subj_mm["mmseqs2_evidence_bundle"]["invocations"][
                2
            ]
            inv2["query_subject_inventory"] = inv2["query_subject_inventory"][
                :-1
            ]
            inv2["query_subject_inventory_sha256"] = canonical_json_sha256(
                {"subjects": inv2["query_subject_inventory"]}
            )
            inv2["search_command_provenance"]["argv"][2] = "query_partial.fasta"
            inv2["conversion_command_provenance"]["argv"][2] = (
                "query_partial.fasta"
            )
            with self.assertRaisesRegex(
                ValueError,
                r"MMseqs2 sequence screen coverage is incomplete in dedup_lineage: missing 2 of 135 planned comparison\(s\)",
            ):
                evaluate_dedup_lineage(ev_missing_subj_mm)

        # 2. Missing an entire MMseqs2 screen mode (omit domain_coverage_guard invocations)
        with self.subTest(case="missing_domain_coverage_guard_screen"):
            ev_no_guard = copy.deepcopy(base_ev)
            ev_no_guard["mmseqs2_evidence_bundle"]["invocations"] = [
                ev_no_guard["mmseqs2_evidence_bundle"]["invocations"][0]
            ]
            with self.assertRaisesRegex(
                ValueError,
                r"MMseqs2 sequence screen coverage is incomplete in dedup_lineage.*domain_coverage_guard",
            ):
                evaluate_dedup_lineage(ev_no_guard)

        # 3. Missing one MMseqs2 direction (omit right_to_left or left_to_right)
        for drop_idx, missing_dir in (
            (1, "left_to_right"),
            (2, "right_to_left"),
        ):
            with self.subTest(missing_mmseqs2_direction=missing_dir):
                ev_missing_dir = copy.deepcopy(base_ev)
                ev_missing_dir["mmseqs2_evidence_bundle"]["invocations"].pop(
                    drop_idx
                )
                with self.assertRaisesRegex(
                    ValueError,
                    rf"MMseqs2 sequence screen coverage is incomplete in dedup_lineage.*{missing_dir}",
                ):
                    evaluate_dedup_lineage(ev_missing_dir)

        # 4. Incomplete MMseqs2 invocation (search_completed=False) fails closed
        with self.subTest(case="incomplete_mmseqs2_invocation"):
            ev_incomp_mm = copy.deepcopy(base_ev)
            subjects, subjects_sha = (
                TestMMseqs2SequenceScreenParser._build_subject_inventory_from_fixture(
                    fixture
                )
            )
            ev_incomp_mm["mmseqs2_evidence_bundle"]["invocations"][2] = (
                TestMMseqs2SequenceScreenParser._make_invocation(
                    invocation_id="inv_guard_rtl",
                    screen_mode="domain_coverage_guard",
                    direction="right_to_left",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=b"",
                    search_completed=False,
                    search_return_code=1,
                    conversion_completed=False,
                    conversion_return_code=1,
                )
            )
            with self.assertRaisesRegex(
                ValueError,
                r"MMseqs2 invocation 'inv_guard_rtl' is incomplete",
            ):
                evaluate_dedup_lineage(ev_incomp_mm)

        # 5. Missing 1 US-align chain_chain comparison (short chain < 25, target_to_development, or in_cohort)
        cc_evidences = [
            ev
            for ev in base_ev["usalign_comparison_evidences"]
            if ev["comparison_level"] == "chain_chain"
        ]
        dd_evidences = [
            ev
            for ev in base_ev["usalign_comparison_evidences"]
            if ev["comparison_level"] == "domain_domain"
        ]
        short_cc_idx = next(
            i
            for i, ev in enumerate(cc_evidences)
            if ev["query_subject"]["sequence_length"] < 25
            or ev["target_subject"]["sequence_length"] < 25
        )
        in_cohort_cc_idx = next(
            i
            for i, ev in enumerate(cc_evidences)
            if ev["pair_scope"] == "in_cohort"
        )
        for label, drop_cc_idx in (
            ("first_target_to_dev_cc", 0),
            ("short_chain_cc", short_cc_idx),
            ("in_cohort_cc", in_cohort_cc_idx),
        ):
            with self.subTest(missing_usalign_cc=label):
                ev_missing_cc = copy.deepcopy(base_ev)
                remaining_cc = [
                    ev for i, ev in enumerate(cc_evidences) if i != drop_cc_idx
                ]
                ev_missing_cc["usalign_comparison_evidences"] = (
                    remaining_cc + copy.deepcopy(dd_evidences)
                )
                with self.assertRaisesRegex(
                    ValueError,
                    r"US-align chain_chain structural comparison coverage is incomplete in dedup_lineage: missing 1 of 71",
                ):
                    evaluate_dedup_lineage(ev_missing_cc)

        # 6. Missing 1 US-align domain_domain comparison
        for label, drop_dd_idx in (
            ("first_target_to_dev_dd", 0),
            ("last_in_cohort_dd", len(dd_evidences) - 1),
        ):
            with self.subTest(missing_usalign_dd=label):
                ev_missing_dd = copy.deepcopy(base_ev)
                remaining_dd = [
                    ev for i, ev in enumerate(dd_evidences) if i != drop_dd_idx
                ]
                ev_missing_dd["usalign_comparison_evidences"] = (
                    copy.deepcopy(cc_evidences) + remaining_dd
                )
                with self.assertRaisesRegex(
                    ValueError,
                    r"US-align domain_domain structural comparison coverage is incomplete in dedup_lineage: missing 1 of 96",
                ):
                    evaluate_dedup_lineage(ev_missing_dd)

        # 7. Missing entire domain_domain comparison level (either omitted from evidences or unresolved_pending_freeze policy)
        with self.subTest(case="omitted_all_domain_domain_evidences"):
            ev_no_dd = copy.deepcopy(base_ev)
            ev_no_dd["usalign_comparison_evidences"] = copy.deepcopy(
                cc_evidences
            )
            with self.assertRaisesRegex(
                ValueError,
                r"US-align domain_domain structural comparison coverage is incomplete in dedup_lineage: missing 96 of 96",
            ):
                evaluate_dedup_lineage(ev_no_dd)

        with self.subTest(case="unresolved_domain_decomposition_policy"):
            unresolved_dom_inv = _build_valid_inventory_fixture()
            unresolved_dom_inv["domain_decomposition_policy"] = {
                "policy_status": "unresolved_pending_freeze",
                "method_name": None,
                "method_version_or_pin": None,
                "parameters_sha256": None,
                "unresolved_reason": "Domain boundaries not yet frozen.",
            }
            for owner_list in (
                unresolved_dom_inv["candidate_targets"],
                unresolved_dom_inv["development_exclusions"],
            ):
                for owner in owner_list:
                    owner["domain_assignment_status"] = (
                        "unresolved_pending_freeze"
                    )
                    owner["unresolved_domain_reason"] = (
                        "Domain boundaries not yet frozen."
                    )
                    owner["structural_domains"] = []
            _, _, _, unresolved_ev = self._build_complete_lineage_fixture(
                unresolved_dom_inv
            )
            with self.assertRaisesRegex(
                ValueError,
                r"evaluate_dedup_lineage requires domain_comparison_plan_status='explicit_bound'",
            ):
                evaluate_dedup_lineage(unresolved_ev)

        # 8. Duplicate US-align comparison evidence, reversed-alias key, and cross-level chain_domain fail closed
        with self.subTest(case="duplicate_usalign_comparison_evidence"):
            ev_dup = copy.deepcopy(base_ev)
            ev_dup["usalign_comparison_evidences"].append(
                copy.deepcopy(cc_evidences[0])
            )
            with self.assertRaisesRegex(
                ValueError,
                r"duplicates US-align comparison_key",
            ):
                evaluate_dedup_lineage(ev_dup)

        with self.subTest(case="reversed_alias_usalign_comparison_key"):
            ev_rev = copy.deepcopy(base_ev)
            first_cc = ev_rev["usalign_comparison_evidences"][0]
            ck = list(first_cc["comparison_key"])
            first_cc["comparison_key"] = [ck[0], ck[1], ck[2], ck[4], ck[3]]
            with self.assertRaisesRegex(
                ValueError,
                r"is a reversed-alias key for canonical planned comparison",
            ):
                evaluate_dedup_lineage(ev_rev)

        with self.subTest(case="cross_level_chain_domain_rejected"):
            ev_cross = copy.deepcopy(base_ev)
            ev_cross["usalign_comparison_evidences"][0]["comparison_level"] = (
                "chain_domain"
            )
            with self.assertRaisesRegex(
                ValueError,
                r"comparison_level must be one of \['chain_chain', 'domain_domain'\]",
            ):
                evaluate_dedup_lineage(ev_cross)

    def test_forged_child_decisions_and_receipt_only_bypass_attempts_fail_closed(
        self,
    ) -> None:
        fixture, raw_inv_bytes, plan, base_ev = (
            self._build_complete_lineage_fixture(include_child_receipts=True)
        )
        subjects, subjects_sha = (
            TestMMseqs2SequenceScreenParser._build_subject_inventory_from_fixture(
                fixture
            )
        )

        # 1. Raw MMseqs2 TSV bytes contain a blocking hit (fident=0.3500, qcov=0.8500, tcov=0.8500),
        #    while supplied mmseqs2_screen_receipt is tampered + rehashed to claim 0 blocking hits.
        mm_comp = plan["mmseqs2_sequence_comparisons"][0]
        q_chain = str(mm_comp["query_structural_chain_id"])
        t_chain = str(mm_comp["target_structural_chain_id"])
        blocking_tsv_line = (
            f"{q_chain}\t{t_chain}\t0.3500\t0.8500\t0.8500\n"
        ).encode("utf-8")

        ev_forged_mm = copy.deepcopy(base_ev)
        ev_forged_mm["mmseqs2_evidence_bundle"]["invocations"][0] = (
            TestMMseqs2SequenceScreenParser._make_invocation(
                invocation_id="inv_primary_bi",
                screen_mode="primary_bidirectional",
                direction="bidirectional",
                subjects=subjects,
                subjects_sha=subjects_sha,
                raw_tsv_bytes=blocking_tsv_line,
            )
        )
        # Keep the stale non-blocking mmseqs2_screen_receipt (or tamper + rehash a blocking receipt to claim 0 blocking hits)
        real_blocking_mm_rec = evaluate_mmseqs2_sequence_screen(
            ev_forged_mm["mmseqs2_evidence_bundle"],
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        forged_mm_rec = copy.deepcopy(real_blocking_mm_rec)
        forged_mm_rec["counts"]["blocking_mmseqs2_comparisons"] = 0
        forged_mm_rec["blocking_comparison_keys"] = []
        forged_mm_rec["mmseqs2_overall_assessment_status"] = (
            "no_blocking_hits_in_declared_completed_invocations_unverified_pending_search_settings_and_usalign"
        )
        forged_mm_rec = TestMMseqs2SequenceScreenParser._rehash_screen_receipt(
            forged_mm_rec
        )
        ev_forged_mm["mmseqs2_screen_receipt"] = forged_mm_rec
        with self.assertRaisesRegex(
            ValueError,
            r"mmseqs2_screen_receipt\.(mmseqs2_overall_assessment_status|counts|blocking_comparison_keys)",
        ):
            evaluate_dedup_lineage(ev_forged_mm)

        # 2. Raw US-align bytes contain a blocking TM-score (0.38000 / 0.50000),
        #    while declared_normalized_scores["blocks_disjointness"] is forged to False.
        ev_forged_us_decl = copy.deepcopy(base_ev)
        ev_forged_us_decl.pop("usalign_comparison_receipts", None)
        comp0 = plan["usalign_chain_chain_comparisons"][0]
        blocking_us_ev = self._usalign_helper._make_chain_comparison_evidence(
            plan=plan,
            planned_comp=comp0,
            tm_query_token="0.38000",
            tm_target_token="0.50000",
        )
        forged_decl_us_ev = copy.deepcopy(blocking_us_ev)
        forged_decl_us_ev["declared_normalized_scores"][
            "blocks_disjointness"
        ] = False
        ev_forged_us_decl["usalign_comparison_evidences"][0] = (
            forged_decl_us_ev
        )
        with self.assertRaisesRegex(
            ValueError,
            r"declared_normalized_scores\.blocks_disjointness \(False\) does not match recomputed U02 blocking decision \(True\)",
        ):
            evaluate_dedup_lineage(ev_forged_us_decl)

        # 3. Raw US-align bytes and declared_normalized_scores are valid blocking,
        #    while supplied child usalign_comparison_receipts[0] is tampered + rehashed to claim blocks_disjointness=False.
        ev_forged_us_rec = copy.deepcopy(base_ev)
        ev_forged_us_rec["usalign_comparison_evidences"][0] = blocking_us_ev
        real_blocking_us_rec = evaluate_usalign_structural_comparison(
            blocking_us_ev,
            plan_receipt=plan,
            inventory_source=raw_inv_bytes,
        )
        tampered_us_rec = copy.deepcopy(real_blocking_us_rec)
        tampered_us_rec["parsed_alignment"]["blocks_disjointness"] = False
        tampered_us_rec["comparison_assessment_status"] = (
            "no_blocking_tm_score_in_declared_comparison_unverified_pending_lineage"
        )
        tampered_us_rec = self._usalign_helper._rehash_usalign_receipt(
            tampered_us_rec
        )
        ev_forged_us_rec["usalign_comparison_receipts"][0] = tampered_us_rec
        with self.assertRaisesRegex(
            ValueError,
            r"usalign_comparison_receipts\[0\]\.(comparison_assessment_status|parsed_alignment)",
        ):
            evaluate_dedup_lineage(ev_forged_us_rec)

        # 4. Receipt-only bypass attempts (omitting raw inventory_source, mmseqs2_evidence_bundle, or usalign_comparison_evidences) fail closed
        with self.assertRaisesRegex(
            ValueError,
            r"inventory_source is required in evaluate_dedup_lineage",
        ):
            evaluate_dedup_lineage(
                mmseqs2_evidence_bundle=base_ev["mmseqs2_evidence_bundle"],
                usalign_comparison_evidences=base_ev[
                    "usalign_comparison_evidences"
                ],
                plan_receipt=plan,
            )
        with self.assertRaisesRegex(
            ValueError,
            r"mmseqs2_evidence_bundle is required in evaluate_dedup_lineage",
        ):
            evaluate_dedup_lineage(
                inventory_source=raw_inv_bytes,
                usalign_comparison_evidences=base_ev[
                    "usalign_comparison_evidences"
                ],
                mmseqs2_screen_receipt=base_ev["mmseqs2_screen_receipt"],
            )
        with self.assertRaisesRegex(
            ValueError,
            r"usalign_comparison_evidences is required in evaluate_dedup_lineage",
        ):
            evaluate_dedup_lineage(
                inventory_source=raw_inv_bytes,
                mmseqs2_evidence_bundle=base_ev["mmseqs2_evidence_bundle"],
                usalign_comparison_receipts=base_ev[
                    "usalign_comparison_receipts"
                ],
            )

    def test_rehashed_stale_source_and_mismatched_plan_or_subject_hashes_fail_closed(
        self,
    ) -> None:
        fixture, _, _, base_ev = self._build_complete_lineage_fixture()

        # Mutate inventory_source chain coordinate hash and recompute inventory_source hashes,
        # while keeping stale screen evidence (even when patching dedup_pair_plan_receipt_sha256).
        mutated_inv = copy.deepcopy(fixture)
        mutated_inv["candidate_targets"][0]["polymer_chains"][0][
            "chain_coord_sha256"
        ] = _sha256_ascii("mutated_cand_t1_001_chain_A_coord")
        mutated_raw_bytes = canonical_json_bytes(mutated_inv)
        mutated_bound = bind_dedup_inventory(mutated_raw_bytes)
        mutated_plan = plan_dedup_comparisons(mutated_raw_bytes)

        # Case A: Stale plan_receipt with mutated inventory_source
        with self.subTest(case="stale_plan_receipt_against_mutated_inventory"):
            stale_plan_ev = copy.deepcopy(base_ev)
            stale_plan_ev["inventory_source"] = copy.deepcopy(mutated_inv)
            stale_plan_ev["raw_inventory_sha256"] = mutated_bound[
                "raw_inventory_sha256"
            ]
            stale_plan_ev["canonical_inventory_sha256"] = mutated_bound[
                "canonical_inventory_sha256"
            ]
            stale_plan_ev["dedup_inventory_receipt_sha256"] = mutated_bound[
                "dedup_inventory_receipt_sha256"
            ]
            with self.assertRaisesRegex(
                ValueError,
                r"does not match recomputed dedup_pair_plan_receipt_sha256",
            ):
                evaluate_dedup_lineage(stale_plan_ev)

        # Case B: Rehashed plan_receipt + patched dedup_pair_plan_receipt_sha256 on child bundles,
        # but stale subject inventory hashes inside mmseqs2_evidence_bundle and usalign_comparison_evidences
        with self.subTest(
            case="patched_plan_sha_but_stale_mmseqs2_subject_inventory"
        ):
            stale_mm_ev = copy.deepcopy(base_ev)
            stale_mm_ev["inventory_source"] = copy.deepcopy(mutated_inv)
            stale_mm_ev["raw_inventory_sha256"] = mutated_bound[
                "raw_inventory_sha256"
            ]
            stale_mm_ev["canonical_inventory_sha256"] = mutated_bound[
                "canonical_inventory_sha256"
            ]
            stale_mm_ev["dedup_inventory_receipt_sha256"] = mutated_bound[
                "dedup_inventory_receipt_sha256"
            ]
            stale_mm_ev["dedup_pair_plan_receipt_sha256"] = mutated_plan[
                "dedup_pair_plan_receipt_sha256"
            ]
            stale_mm_ev["mmseqs2_evidence_bundle"][
                "dedup_pair_plan_receipt_sha256"
            ] = mutated_plan["dedup_pair_plan_receipt_sha256"]
            with self.assertRaisesRegex(
                ValueError,
                r"chain_coord_sha256 .* does not match bound inventory",
            ):
                evaluate_dedup_lineage(stale_mm_ev)

        # Case C: Rebuilt MMseqs2 bundle for mutated inventory, but stale US-align query_subject chain_coord_sha256
        with self.subTest(
            case="rebuilt_mmseqs2_but_stale_usalign_subject_coord_sha256"
        ):
            _, _, _, fresh_mutated_ev = self._build_complete_lineage_fixture(
                mutated_inv
            )
            stale_us_ev = copy.deepcopy(fresh_mutated_ev)
            stale_us_ev["usalign_comparison_evidences"][0]["query_subject"][
                "chain_coord_sha256"
            ] = base_ev["usalign_comparison_evidences"][0]["query_subject"][
                "chain_coord_sha256"
            ]
            with self.assertRaisesRegex(
                ValueError,
                r"query_subject\.chain_coord_sha256 .* does not match planned left_chain_coord_sha256",
            ):
                evaluate_dedup_lineage(stale_us_ev)

    def test_wrong_normalization_and_corrupted_raw_bytes_fail_closed(
        self,
    ) -> None:
        _, _, plan, base_ev = self._build_complete_lineage_fixture()

        # 1. Swapped query/target TM-score normalizations in declared_normalized_scores on an asymmetric-length pair
        with self.subTest(case="swapped_declared_tm_score_normalizations"):
            swapped_decl_ev = copy.deepcopy(base_ev)
            target_ev = swapped_decl_ev["usalign_comparison_evidences"][0]
            decl = target_ev["declared_normalized_scores"]
            decl["tm_score_query_norm"], decl["tm_score_target_norm"] = (
                decl["tm_score_target_norm"],
                decl["tm_score_query_norm"],
            )
            with self.assertRaisesRegex(
                ValueError,
                r"declared_normalized_scores swaps query .* and target .* TM-score normalizations relative to raw_output_bytes \(normalization association swap\)",
            ):
                evaluate_dedup_lineage(swapped_decl_ev)

        # 2. Swapped Chain_1 / Chain_2 normalization lengths in raw US-align output bytes on an asymmetric-length pair
        asym_idx = next(
            i
            for i, ev in enumerate(base_ev["usalign_comparison_evidences"])
            if ev["comparison_level"] == "chain_chain"
            and ev["query_subject"]["sequence_length"]
            != ev["target_subject"]["sequence_length"]
        )
        with self.subTest(case="swapped_raw_usalign_normalization_lengths"):
            swapped_raw_ev = copy.deepcopy(base_ev)
            asym_comp = plan["usalign_chain_chain_comparisons"][asym_idx]
            q_id = str(asym_comp["left_structural_chain_id"])
            t_id = str(asym_comp["right_structural_chain_id"])
            q_len = int(asym_comp["left_sequence_length"])
            t_len = int(asym_comp["right_sequence_length"])
            bad_raw_bytes = self._usalign_helper._build_raw_usalign_bytes(
                query_subject_id=q_id,
                target_subject_id=t_id,
                query_length=q_len,
                target_length=t_len,
                tm_query_token="0.29100",
                tm_target_token="0.38400",
                query_norm_len_override=t_len,
                target_norm_len_override=q_len,
            )
            bad_raw_sha = hashlib.sha256(bad_raw_bytes).hexdigest()
            ev_item = swapped_raw_ev["usalign_comparison_evidences"][asym_idx]
            ev_item["raw_output_bytes"] = bad_raw_bytes
            ev_item["raw_output_sha256"] = bad_raw_sha
            ev_item["command_provenance"]["completion_receipt"][
                "raw_output_sha256"
            ] = bad_raw_sha
            with self.assertRaisesRegex(
                ValueError,
                rf"TM-score normalization length L={t_len} for 'Chain_1' matches 'Chain_2' length \({t_len}\) instead of 'Chain_1' length \({q_len}\) \(normalization association swap in raw output\)",
            ):
                evaluate_dedup_lineage(swapped_raw_ev)

        # 3. Corrupted raw MMseqs2 TSV bytes (hash mismatch and rehashed malformed TSV)
        with self.subTest(case="corrupted_mmseqs2_raw_tsv_bytes_hash_mismatch"):
            bad_mm_sha_ev = copy.deepcopy(base_ev)
            bad_mm_sha_ev["mmseqs2_evidence_bundle"]["invocations"][0][
                "raw_tsv_bytes"
            ] = b"corrupted\ttsv\n"
            with self.assertRaisesRegex(
                ValueError,
                r"raw_tsv_bytes_sha256 mismatch",
            ):
                evaluate_dedup_lineage(bad_mm_sha_ev)

        with self.subTest(case="rehashed_malformed_mmseqs2_raw_tsv_bytes"):
            bad_mm_fmt_ev = copy.deepcopy(base_ev)
            malformed_tsv = b"only_two_columns\tsecond_col\n"
            malformed_sha = hashlib.sha256(malformed_tsv).hexdigest()
            inv0 = bad_mm_fmt_ev["mmseqs2_evidence_bundle"]["invocations"][0]
            inv0["raw_tsv_bytes"] = malformed_tsv
            inv0["raw_tsv_sha256"] = malformed_sha
            inv0["conversion_command_provenance"]["completion_receipt"][
                "output_tsv_sha256"
            ] = malformed_sha
            with self.assertRaisesRegex(
                ValueError,
                r"must have exactly 5 tab-separated columns \(query, target, fident, qcov, tcov\), got 2",
            ):
                evaluate_dedup_lineage(bad_mm_fmt_ev)

        # 4. Corrupted raw US-align output bytes (hash mismatch and rehashed truncated output)
        with self.subTest(
            case="corrupted_usalign_raw_output_bytes_hash_mismatch"
        ):
            bad_us_sha_ev = copy.deepcopy(base_ev)
            bad_us_sha_ev["usalign_comparison_evidences"][0][
                "raw_output_bytes"
            ] += b"# trailing tampering\n"
            with self.assertRaisesRegex(
                ValueError,
                r"raw_output_bytes_sha256 mismatch",
            ):
                evaluate_dedup_lineage(bad_us_sha_ev)

        with self.subTest(case="rehashed_truncated_usalign_raw_output_bytes"):
            bad_us_trunc_ev = copy.deepcopy(base_ev)
            trunc_bytes = b"Name of Chain_1: cand_t1_001:A\n"
            trunc_sha = hashlib.sha256(trunc_bytes).hexdigest()
            ev0 = bad_us_trunc_ev["usalign_comparison_evidences"][0]
            ev0["raw_output_bytes"] = trunc_bytes
            ev0["raw_output_sha256"] = trunc_sha
            ev0["command_provenance"]["completion_receipt"][
                "raw_output_sha256"
            ] = trunc_sha
            with self.assertRaisesRegex(
                ValueError,
                r"is missing required subject Name header\(s\) for slot\(s\) \['2'\]",
            ):
                evaluate_dedup_lineage(bad_us_trunc_ev)

    def test_blocking_hits_across_mmseqs2_and_usalign_levels_set_blocked_screen_result(
        self,
    ) -> None:
        fixture, _, plan, base_ev = self._build_complete_lineage_fixture()
        subjects, subjects_sha = (
            TestMMseqs2SequenceScreenParser._build_subject_inventory_from_fixture(
                fixture
            )
        )

        # 1. Blocking MMseqs2 primary_bidirectional hit (boundary fident=0.3000, qcov=0.8000, tcov=0.8000)
        with self.subTest(case="blocking_mmseqs2_primary_bidirectional"):
            mm_prim_comp = next(
                c
                for c in plan["mmseqs2_sequence_comparisons"]
                if c["screen_mode"] == "primary_bidirectional"
                and c["direction"] == "bidirectional"
            )
            q_id = str(mm_prim_comp["query_structural_chain_id"])
            t_id = str(mm_prim_comp["target_structural_chain_id"])
            prim_tsv = f"{q_id}\t{t_id}\t0.3000\t0.8000\t0.8000\n".encode(
                "utf-8"
            )
            ev_prim_block = copy.deepcopy(base_ev)
            ev_prim_block["mmseqs2_evidence_bundle"]["invocations"][0] = (
                TestMMseqs2SequenceScreenParser._make_invocation(
                    invocation_id="inv_primary_bi",
                    screen_mode="primary_bidirectional",
                    direction="bidirectional",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=prim_tsv,
                )
            )
            rec = evaluate_dedup_lineage(ev_prim_block)
            self.assertIs(rec["contract_valid"], True)
            self.assertIs(rec["comparison_evidence_complete"], True)
            self.assertIs(rec["source_inventory_complete"], False)
            self.assertIs(rec["blocking_hit_present"], True)
            self.assertEqual(
                rec["screen_result"],
                "blocked_by_sequence_or_structural_similarity",
            )
            bs = rec["blocking_summary"]
            self.assertIs(bs["blocking_hit_present"], True)
            self.assertIs(bs["blocked_by_mmseqs2"], True)
            self.assertIs(bs["blocked_by_usalign_chain_chain"], False)
            self.assertIs(bs["blocked_by_usalign_domain_domain"], False)
            self.assertEqual(
                bs["blocking_mmseqs2_comparison_keys"],
                [list(mm_prim_comp["comparison_key"])],
            )
            self.assertEqual(len(bs["blocked_accession_pair_keys"]), 1)
            self.assertEqual(rec["counts"]["blocking_mmseqs2_comparisons"], 1)
            self.assertEqual(rec["counts"]["total_blocking_comparisons"], 1)
            self.assertEqual(rec["counts"]["blocked_accession_pairs"], 1)
            self.assertEqual(
                verify_dedup_lineage_receipt(rec, ev_prim_block),
                rec,
            )

        # 2. Asymmetric blocking MMseqs2 domain_coverage_guard hit (right_to_left only: fident=0.3200, qcov=0.1800, tcov=0.5200)
        with self.subTest(
            case="blocking_mmseqs2_domain_coverage_guard_right_to_left"
        ):
            mm_rtl_comp = next(
                c
                for c in plan["mmseqs2_sequence_comparisons"]
                if c["screen_mode"] == "domain_coverage_guard"
                and c["direction"] == "right_to_left"
            )
            q_id = str(mm_rtl_comp["query_structural_chain_id"])
            t_id = str(mm_rtl_comp["target_structural_chain_id"])
            rtl_tsv = f"{q_id}\t{t_id}\t0.3200\t0.1800\t0.5200\n".encode(
                "utf-8"
            )
            ev_rtl_block = copy.deepcopy(base_ev)
            ev_rtl_block["mmseqs2_evidence_bundle"]["invocations"][2] = (
                TestMMseqs2SequenceScreenParser._make_invocation(
                    invocation_id="inv_guard_rtl",
                    screen_mode="domain_coverage_guard",
                    direction="right_to_left",
                    subjects=subjects,
                    subjects_sha=subjects_sha,
                    raw_tsv_bytes=rtl_tsv,
                    conversion_mode="integrated_easy_search",
                )
            )
            rec = evaluate_dedup_lineage(ev_rtl_block)
            self.assertIs(rec["blocking_hit_present"], True)
            self.assertEqual(
                rec["screen_result"],
                "blocked_by_sequence_or_structural_similarity",
            )
            self.assertEqual(
                rec["blocking_summary"]["blocking_mmseqs2_comparison_keys"],
                [list(mm_rtl_comp["comparison_key"])],
            )

        # 3. Blocking US-align chain_chain hit on short chain B (len=24 < 25, skipped by MMseqs2!)
        with self.subTest(case="blocking_usalign_short_chain_chain"):
            short_cc_idx = next(
                i
                for i, c in enumerate(plan["usalign_chain_chain_comparisons"])
                if int(c["left_sequence_length"]) < 25
            )
            short_comp = plan["usalign_chain_chain_comparisons"][short_cc_idx]
            ev_cc_block = copy.deepcopy(base_ev)
            ev_cc_block["usalign_comparison_evidences"][short_cc_idx] = (
                self._usalign_helper._make_chain_comparison_evidence(
                    plan=plan,
                    planned_comp=short_comp,
                    tm_query_token="0.38000",
                    tm_target_token="0.50000",
                )
            )
            rec = evaluate_dedup_lineage(ev_cc_block)
            self.assertIs(rec["blocking_hit_present"], True)
            self.assertEqual(
                rec["screen_result"],
                "blocked_by_sequence_or_structural_similarity",
            )
            bs = rec["blocking_summary"]
            self.assertIs(bs["blocked_by_mmseqs2"], False)
            self.assertIs(bs["blocked_by_usalign_chain_chain"], True)
            self.assertIs(bs["blocked_by_usalign_domain_domain"], False)
            self.assertEqual(
                bs["blocking_usalign_chain_chain_comparison_keys"],
                [list(short_comp["comparison_key"])],
            )

        # 4. Blocking US-align domain_domain hit (tm_query=0.51200, tm_target=0.41000)
        with self.subTest(case="blocking_usalign_domain_domain"):
            dd_offset = len(plan["usalign_chain_chain_comparisons"])
            dd_comp = plan["usalign_domain_domain_comparisons"][0]
            ev_dd_block = copy.deepcopy(base_ev)
            ev_dd_block["usalign_comparison_evidences"][dd_offset] = (
                self._usalign_helper._make_domain_comparison_evidence(
                    plan=plan,
                    planned_comp=dd_comp,
                    tm_query_token="0.51200",
                    tm_target_token="0.41000",
                )
            )
            rec = evaluate_dedup_lineage(ev_dd_block)
            self.assertIs(rec["blocking_hit_present"], True)
            self.assertEqual(
                rec["screen_result"],
                "blocked_by_sequence_or_structural_similarity",
            )
            bs = rec["blocking_summary"]
            self.assertIs(bs["blocked_by_mmseqs2"], False)
            self.assertIs(bs["blocked_by_usalign_chain_chain"], False)
            self.assertIs(bs["blocked_by_usalign_domain_domain"], True)
            self.assertEqual(
                bs["blocking_usalign_domain_domain_comparison_keys"],
                [list(dd_comp["comparison_key"])],
            )

    def test_false_readiness_mutations_and_tampered_rehashed_lineage_receipt_fail_closed(
        self,
    ) -> None:
        _, _, _, base_ev = self._build_complete_lineage_fixture()
        base_receipt = evaluate_dedup_lineage(base_ev)

        # 1. Injecting forbidden readiness/disjointness/enrollment flags into lineage_evidence or lineage_receipt fails closed
        for forged_flag in (
            "source_inventory_complete",
            "execution_verified",
            "native_format_verified",
            "producer_format_verified",
            "search_completeness_verified",
            "cohort_disjointness_verified",
            "disjointness_verified",
            "dedup_passed",
            "screen_passed",
            "ready_for_enrollment",
            "sequence_fold_dedup_verified",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "parent_model_coverage_verified",
            "inventory_completeness_verified",
            "residue_position_map_verified",
            "independent_coordinate_length_extracted",
            "lineage_verified",
            "dedup_lineage_verified",
            "all_pairs_passed",
        ):
            with self.subTest(forged_evidence_flag=forged_flag):
                bad_ev = copy.deepcopy(base_ev)
                bad_ev[forged_flag] = True
                with self.assertRaisesRegex(
                    ValueError,
                    rf"cannot assert {forged_flag}=True",
                ):
                    evaluate_dedup_lineage(bad_ev)

            with self.subTest(forged_receipt_flag=forged_flag):
                bad_rec = copy.deepcopy(base_receipt)
                if forged_flag in bad_rec:
                    bad_rec[forged_flag] = True
                elif (
                    forged_flag in bad_rec["coverage_and_verification_scope"]
                ):
                    bad_rec["coverage_and_verification_scope"][
                        forged_flag
                    ] = True
                else:
                    bad_rec[forged_flag] = True
                bad_rec = self._rehash_lineage_receipt(bad_rec)
                with self.assertRaisesRegex(
                    ValueError,
                    rf"cannot assert {forged_flag}=True",
                ):
                    verify_dedup_lineage_receipt(bad_rec, base_ev)

        # 2. Forged selected_identifier fails closed
        with self.subTest(case="forged_selected_identifier"):
            bad_sel_rec = copy.deepcopy(base_receipt)
            bad_sel_rec["selected_identifier"] = "cand_t1_001"
            bad_sel_rec = self._rehash_lineage_receipt(bad_sel_rec)
            with self.assertRaisesRegex(
                ValueError,
                r"cannot set selected_identifier='cand_t1_001'",
            ):
                verify_dedup_lineage_receipt(bad_sel_rec, base_ev)

        # 3. Permissive or mismatched screen_result values fail closed even when rehashed
        for bad_screen_res in (
            "disjoint",
            "pass",
            "passed",
            "clear",
            "no_blocking_hits",
            "blocked_by_sequence_or_structural_similarity",
        ):
            with self.subTest(bad_screen_result=bad_screen_res):
                tampered_sr = copy.deepcopy(base_receipt)
                tampered_sr["screen_result"] = bad_screen_res
                tampered_sr = self._rehash_lineage_receipt(tampered_sr)
                with self.assertRaises(ValueError):
                    verify_dedup_lineage_receipt(tampered_sr, base_ev)

        # 4. Tampering + rehashing derived status, digest, or summary fields on lineage_receipt fails closed
        for field_name, bad_val in (
            ("stage3_status", "dedup_lineage_verified_enrolled"),
            ("dedup_lineage_status", "verified_disjoint"),
            ("contract_valid", False),
            ("comparison_evidence_complete", False),
            ("blocking_hit_present", True),
            ("unevaluable_reasons", []),
        ):
            with self.subTest(tampered_derived_field=field_name):
                tampered = copy.deepcopy(base_receipt)
                tampered[field_name] = bad_val
                tampered = self._rehash_lineage_receipt(tampered)
                with self.assertRaisesRegex(
                    ValueError,
                    rf"lineage_receipt\.{field_name} is derived and not caller-authoritative",
                ):
                    verify_dedup_lineage_receipt(tampered, base_ev)

        for content_field, mutator in (
            (
                "counts",
                lambda d: d["counts"].__setitem__(
                    "total_blocking_comparisons", 99
                ),
            ),
            (
                "comparison_key_set_digests",
                lambda d: d["comparison_key_set_digests"].__setitem__(
                    "observed_mmseqs2_comparison_keys_sha256",
                    _sha256_ascii("forged_digest"),
                ),
            ),
            (
                "blocking_summary",
                lambda d: d["blocking_summary"].__setitem__(
                    "blocked_accession_pair_keys", [["cand_t1_001", "1SAR"]]
                ),
            ),
        ):
            with self.subTest(tampered_content_field=content_field):
                tampered_c = copy.deepcopy(base_receipt)
                mutator(tampered_c)
                tampered_c = self._rehash_lineage_receipt(tampered_c)
                with self.assertRaisesRegex(
                    ValueError,
                    rf"lineage_receipt\.{content_field} does not match deterministic re-evaluation",
                ):
                    verify_dedup_lineage_receipt(tampered_c, base_ev)

    def test_all_short_empty_eligible_sequence_domain_lineage_and_negatives(
        self,
    ) -> None:
        # 1. Owned all-short-candidate (< 25 residues) source-bound positive aggregate + replay fixture (#1504):
        #    Hand-counted from fixture dimensions (asymmetric population):
        #    - 2 candidate targets (each with 1 chain of length 24 < 25 and 1 domain 1..24;
        #      candidate_sequence_eligible_chains_ge_25 == 0)
        #    - 23 Stage 2 development exclusions (each with 1 chain and 1 domain; 22 have
        #      sequence_length >= 25 and 1 on 1SAR has sequence_length 24 < 25;
        #      development_sequence_eligible_chains_ge_25 == 22, total_sequence_eligible_chains_ge_25 == 22)
        #    - Accession pairs: 2 * 23 (target_to_development) + (2 * 1) // 2 (in_cohort) = 46 + 1 = 47
        #    - Planned MMseqs2 sequence comparisons: 0 (0 * 22 = 0 target_to_development and
        #      0 * 0 = 0 in_cohort eligible sequence comparison products)
        #    - Planned US-align chain_chain comparisons: 46 * (1 * 1) + 1 * (1 * 1) = 47
        #    - Planned US-align domain_domain comparisons: 46 * (1 * 1) + 1 * (1 * 1) = 47
        #    - Planned total comparison products: 0 + 47 + 47 = 94
        expected_t2d_pairs = 2 * 23
        expected_in_cohort_pairs = (2 * 1) // 2
        expected_accession_pairs = expected_t2d_pairs + expected_in_cohort_pairs
        expected_mmseqs_comps = 0
        expected_cc_comps = expected_accession_pairs * 1
        expected_dd_comps = expected_accession_pairs * 1
        expected_total_products = (
            expected_mmseqs_comps + expected_cc_comps + expected_dd_comps
        )
        self.assertEqual(expected_accession_pairs, 47)
        self.assertEqual(expected_cc_comps, 47)
        self.assertEqual(expected_dd_comps, 47)
        self.assertEqual(expected_total_products, 94)

        short_inv = _build_all_short_candidate_inventory_fixture()
        _, short_raw_bytes, short_plan, short_lineage_ev = (
            self._build_complete_lineage_fixture(
                short_inv, include_child_receipts=True
            )
        )
        self.assertEqual(
            short_lineage_ev["mmseqs2_evidence_bundle"]["invocations"], []
        )

        snapshot_ev = copy.deepcopy(short_lineage_ev)
        short_receipt = evaluate_dedup_lineage(short_lineage_ev)
        self.assertEqual(short_lineage_ev, snapshot_ev)

        self.assertEqual(short_receipt["schema"], DEDUP_LINEAGE_RECEIPT_SCHEMA)
        self.assertEqual(
            short_receipt["stage3_status"], DEDUP_LINEAGE_STAGE3_STATUS
        )
        self.assertEqual(
            short_receipt["dedup_lineage_status"], DEDUP_LINEAGE_STATUS
        )
        self.assertIs(short_receipt["contract_valid"], True)
        self.assertIs(short_receipt["comparison_evidence_complete"], True)
        self.assertIs(short_receipt["source_inventory_complete"], False)
        self.assertIs(short_receipt["execution_verified"], False)
        self.assertIs(short_receipt["native_format_verified"], False)
        self.assertIs(short_receipt["producer_format_verified"], False)
        self.assertIs(short_receipt["search_completeness_verified"], False)
        self.assertIs(short_receipt["blocking_hit_present"], False)
        self.assertEqual(
            short_receipt["screen_result"],
            "unevaluable_pending_source_completeness_and_execution_verification",
        )

        counts = short_receipt["counts"]
        self.assertEqual(counts["candidate_target_count"], 2)
        self.assertEqual(counts["development_exclusion_count"], 23)
        self.assertEqual(
            counts["candidate_sequence_eligible_chains_ge_25"], 0
        )
        self.assertEqual(
            counts["development_sequence_eligible_chains_ge_25"], 22
        )
        self.assertEqual(counts["total_sequence_eligible_chains_ge_25"], 22)
        self.assertEqual(
            counts["candidate_short_chains_lt_25_structural_only"], 2
        )
        self.assertEqual(
            counts["development_short_chains_lt_25_structural_only"], 1
        )
        self.assertEqual(
            counts["total_short_chains_lt_25_structural_only"], 3
        )
        self.assertEqual(counts["mmseqs2_invocation_count"], 0)
        self.assertEqual(counts["mmseqs2_completed_invocation_count"], 0)
        self.assertEqual(
            counts["planned_mmseqs2_comparisons"], expected_mmseqs_comps
        )
        self.assertEqual(
            counts["observed_mmseqs2_comparisons"], expected_mmseqs_comps
        )
        self.assertEqual(counts["unassessed_mmseqs2_comparisons"], 0)
        self.assertEqual(counts["blocking_mmseqs2_comparisons"], 0)
        self.assertEqual(
            counts["planned_usalign_chain_chain_comparisons"],
            expected_cc_comps,
        )
        self.assertEqual(
            counts["observed_usalign_chain_chain_comparisons"],
            expected_cc_comps,
        )
        self.assertEqual(
            counts["unassessed_usalign_chain_chain_comparisons"], 0
        )
        self.assertEqual(
            counts["blocking_usalign_chain_chain_comparisons"], 0
        )
        self.assertEqual(
            counts["planned_usalign_domain_domain_comparisons"],
            expected_dd_comps,
        )
        self.assertEqual(
            counts["observed_usalign_domain_domain_comparisons"],
            expected_dd_comps,
        )
        self.assertEqual(
            counts["unassessed_usalign_domain_domain_comparisons"], 0
        )
        self.assertEqual(
            counts["blocking_usalign_domain_domain_comparisons"], 0
        )
        self.assertEqual(
            counts["planned_total_comparison_products"],
            expected_total_products,
        )
        self.assertEqual(
            counts["observed_total_comparison_products"],
            expected_total_products,
        )
        self.assertEqual(counts["unassessed_total_comparison_products"], 0)
        self.assertEqual(counts["total_blocking_comparisons"], 0)
        self.assertEqual(counts["blocked_accession_pairs"], 0)
        self.assertEqual(
            counts["unevaluable_non_blocking_accession_pairs"],
            expected_accession_pairs,
        )

        # MMseqs2 summary on aggregate receipt honestly records empty-domain / not-applicable status
        mm_sum = short_receipt["mmseqs2_screen_summary"]
        self.assertEqual(
            mm_sum["mmseqs2_screen_coverage_status"],
            MMSEQS2_EMPTY_DOMAIN_COVERAGE_STATUS,
        )
        self.assertEqual(
            mm_sum["mmseqs2_overall_assessment_status"],
            "not_applicable_zero_eligible_sequence_comparisons_requires_usalign",
        )
        self.assertEqual(
            mm_sum["mmseqs2_search_settings_status"],
            MMSEQS2_SEARCH_SETTINGS_STATUS,
        )
        self.assertEqual(mm_sum["invocation_digests"], [])
        self.assertEqual(mm_sum["blocking_comparison_keys"], [])
        self.assertEqual(mm_sum["unassessed_comparison_keys"], [])
        self.assertEqual(mm_sum["counts"]["invocation_count"], 0)
        self.assertEqual(mm_sum["counts"]["planned_mmseqs2_comparisons"], 0)
        # Historical counter key preserved: counts accession pairs with 0 planned
        # MMseqs2 sequence comparison products (at least one endpoint lacks chains >= 25).
        self.assertEqual(
            mm_sum["counts"]["no_eligible_chains_accession_pairs"],
            expected_accession_pairs,
        )

        self.assertEqual(
            len(short_receipt["usalign_chain_chain_summaries"]),
            expected_cc_comps,
        )
        self.assertEqual(
            len(short_receipt["usalign_domain_domain_summaries"]),
            expected_dd_comps,
        )
        self.assertEqual(
            len(short_receipt["accession_pair_lineage_summaries"]),
            expected_accession_pairs,
        )
        for pair_rec in short_receipt["accession_pair_lineage_summaries"]:
            self.assertEqual(pair_rec["planned_mmseqs2_comparisons"], 0)
            self.assertEqual(pair_rec["covered_mmseqs2_comparisons"], 0)
            self.assertEqual(
                pair_rec["planned_usalign_chain_chain_comparisons"], 1
            )
            self.assertEqual(
                pair_rec["covered_usalign_chain_chain_comparisons"], 1
            )
            self.assertEqual(
                pair_rec["planned_usalign_domain_domain_comparisons"], 1
            )
            self.assertEqual(
                pair_rec["covered_usalign_domain_domain_comparisons"], 1
            )
            self.assertIs(pair_rec["blocking_hit_present"], False)
            self.assertEqual(
                pair_rec["pair_screen_result"],
                "unevaluable_pending_source_completeness_and_execution_verification",
            )

        # Shared result-free flags remain False and selected_identifier remains None
        for gate_flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "sequence_fold_dedup_verified",
        ):
            self.assertIs(short_receipt[gate_flag], False)
        self.assertIsNone(short_receipt["selected_identifier"])
        for false_scope_flag in (
            "source_inventory_complete",
            "parent_model_coverage_verified",
            "inventory_completeness_verified",
            "omitted_parent_chains_detectable_from_inventory_only",
            "residue_position_map_verified",
            "independent_coordinate_length_extracted",
            "execution_verified",
            "producer_format_verified",
            "native_format_verified",
            "search_completeness_verified",
            "mmseqs2_screen_executed",
            "usalign_screen_executed",
            "scores_parsed",
            "mmseqs2_scores_parsed",
            "usalign_scores_parsed",
            "lineage_verified",
            "dedup_lineage_verified",
            "all_pairs_passed",
            "cohort_disjointness_verified",
            "disjointness_verified",
            "dedup_passed",
            "screen_passed",
            "ready_for_enrollment",
        ):
            self.assertIs(
                short_receipt["coverage_and_verification_scope"][
                    false_scope_flag
                ],
                False,
            )

        # Replay verification succeeds with and without optional child receipts and on canonical bytes
        self.assertEqual(
            verify_dedup_lineage_receipt(short_receipt, short_lineage_ev),
            short_receipt,
        )
        short_ev_no_children = copy.deepcopy(short_lineage_ev)
        short_ev_no_children.pop("plan_receipt", None)
        short_ev_no_children.pop("mmseqs2_screen_receipt", None)
        short_ev_no_children.pop("usalign_comparison_receipts", None)
        self.assertEqual(
            evaluate_dedup_lineage(short_ev_no_children),
            short_receipt,
        )
        self.assertEqual(
            verify_dedup_lineage(
                canonical_json_bytes(short_receipt),
                inventory_source=short_raw_bytes,
                mmseqs2_evidence_bundle=short_ev_no_children[
                    "mmseqs2_evidence_bundle"
                ],
                usalign_comparison_evidences=short_ev_no_children[
                    "usalign_comparison_evidences"
                ],
            ),
            short_receipt,
        )

        # Positive blocking structural hit on all-short inventory sets blocked_by_sequence_or_structural_similarity
        with self.subTest(case="all_short_blocking_usalign_hit"):
            blocking_short_ev = copy.deepcopy(short_ev_no_children)
            comp0 = short_plan["usalign_chain_chain_comparisons"][0]
            blocking_short_ev["usalign_comparison_evidences"][0] = (
                self._usalign_helper._make_chain_comparison_evidence(
                    plan=short_plan,
                    planned_comp=comp0,
                    tm_query_token="0.41000",
                    tm_target_token="0.50000",
                )
            )
            blocked_short_rec = evaluate_dedup_lineage(blocking_short_ev)
            self.assertIs(blocked_short_rec["blocking_hit_present"], True)
            self.assertEqual(
                blocked_short_rec["screen_result"],
                "blocked_by_sequence_or_structural_similarity",
            )
            self.assertIs(
                blocked_short_rec["blocking_summary"]["blocked_by_mmseqs2"],
                False,
            )
            self.assertIs(
                blocked_short_rec["blocking_summary"][
                    "blocked_by_usalign_chain_chain"
                ],
                True,
            )
            self.assertEqual(
                verify_dedup_lineage_receipt(
                    blocked_short_rec, blocking_short_ev
                ),
                blocked_short_rec,
            )

        # 2. Negative: fabricated invocation on empty sequence domain fails closed in evaluate_dedup_lineage
        with self.subTest(case="fabricated_invocation_on_empty_sequence_domain"):
            dev_subjects, dev_subjects_sha = (
                TestMMseqs2SequenceScreenParser._build_subject_inventory_from_fixture(
                    short_inv
                )
            )
            bad_fab_ev = copy.deepcopy(short_ev_no_children)
            bad_fab_ev["mmseqs2_evidence_bundle"]["invocations"] = [
                TestMMseqs2SequenceScreenParser._make_invocation(
                    invocation_id="inv_fabricated",
                    screen_mode="primary_bidirectional",
                    direction="bidirectional",
                    subjects=dev_subjects,
                    subjects_sha=dev_subjects_sha,
                    raw_tsv_bytes=b"",
                )
            ]
            with self.assertRaisesRegex(
                ValueError,
                r"mmseqs2_evidence_bundle\.invocations must be empty \(\[\]\) when verified_plan\.mmseqs2_sequence_comparisons is empty",
            ):
                evaluate_dedup_lineage(bad_fab_ev)

        # 3. Negative: non-empty sequence domain with invocations: [] fails closed in evaluate_dedup_lineage
        with self.subTest(case="non_empty_sequence_domain_with_empty_invocations"):
            _, _, _, non_empty_ev = self._build_complete_lineage_fixture()
            non_empty_ev["mmseqs2_evidence_bundle"]["invocations"] = []
            with self.assertRaisesRegex(
                ValueError,
                r"mmseqs2_evidence_bundle\.invocations must be a list of 1\.\.64 invocation mappings",
            ):
                evaluate_dedup_lineage(non_empty_ev)

        # 4. Negative: altered/rehashed plan or inventory_source mismatch fails closed
        with self.subTest(case="altered_inventory_source_with_long_chain_against_empty_bundle"):
            lengthened_inv = copy.deepcopy(short_inv)
            seq_25 = "ACDEFGHIKLMNPQRSTVWYACDEF"
            lengthened_inv["candidate_targets"][0]["polymer_chains"] = [
                _make_chain("cand_t1_001", "A", seq_25, "lengthened_25")
            ]
            lengthened_inv["candidate_targets"][0]["structural_domains"] = [
                _make_domain("cand_t1_001", "A", "d1", 1, 25)
            ]
            lengthened_bound = bind_dedup_inventory(
                canonical_json_bytes(lengthened_inv)
            )
            lengthened_plan = plan_dedup_comparisons(
                canonical_json_bytes(lengthened_inv)
            )
            mismatched_ev = copy.deepcopy(short_ev_no_children)
            mismatched_ev["inventory_source"] = lengthened_inv
            mismatched_ev["raw_inventory_sha256"] = lengthened_bound[
                "raw_inventory_sha256"
            ]
            mismatched_ev["canonical_inventory_sha256"] = lengthened_bound[
                "canonical_inventory_sha256"
            ]
            mismatched_ev["dedup_inventory_receipt_sha256"] = lengthened_bound[
                "dedup_inventory_receipt_sha256"
            ]
            mismatched_ev["dedup_pair_plan_receipt_sha256"] = lengthened_plan[
                "dedup_pair_plan_receipt_sha256"
            ]
            mismatched_ev["mmseqs2_evidence_bundle"][
                "dedup_pair_plan_receipt_sha256"
            ] = lengthened_plan["dedup_pair_plan_receipt_sha256"]
            with self.assertRaisesRegex(
                ValueError,
                r"mmseqs2_evidence_bundle\.invocations must be a list of 1\.\.64 invocation mappings",
            ):
                evaluate_dedup_lineage(mismatched_ev)

        # 5. Negative: missing structural evidence (chain_chain or domain_domain) on all-short inventory fails closed
        with self.subTest(case="all_short_missing_chain_chain_evidence"):
            missing_cc_ev = copy.deepcopy(short_ev_no_children)
            missing_cc_ev["usalign_comparison_evidences"].pop(0)
            with self.assertRaisesRegex(
                ValueError,
                r"US-align chain_chain structural comparison coverage is incomplete in dedup_lineage: missing 1 of 47",
            ):
                evaluate_dedup_lineage(missing_cc_ev)

        with self.subTest(case="all_short_missing_domain_domain_evidence"):
            missing_dd_ev = copy.deepcopy(short_ev_no_children)
            missing_dd_ev["usalign_comparison_evidences"].pop(-1)
            with self.assertRaisesRegex(
                ValueError,
                r"US-align domain_domain structural comparison coverage is incomplete in dedup_lineage: missing 1 of 47",
            ):
                evaluate_dedup_lineage(missing_dd_ev)

        # 6. Negative: forged readiness flags or forged non-empty MMseqs2 summary status on empty-domain lineage receipt fail closed
        with self.subTest(case="forged_non_empty_mmseqs2_summary_on_short_lineage_receipt"):
            forged_mm_sum_rec = copy.deepcopy(short_receipt)
            forged_mm_sum_rec["mmseqs2_screen_summary"][
                "mmseqs2_screen_coverage_status"
            ] = "declared_complete_all_planned_comparisons_covered"
            forged_mm_sum_rec = self._rehash_lineage_receipt(forged_mm_sum_rec)
            with self.assertRaisesRegex(
                ValueError,
                r"lineage_receipt\.mmseqs2_screen_summary does not match deterministic re-evaluation",
            ):
                verify_dedup_lineage_receipt(
                    forged_mm_sum_rec, short_lineage_ev
                )

        for forged_flag in (
            "mmseqs2_screen_executed",
            "scores_parsed",
            "mmseqs2_scores_parsed",
            "execution_verified",
            "source_inventory_complete",
            "sequence_fold_dedup_verified",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
        ):
            with self.subTest(all_short_forged_flag=forged_flag):
                forged_rec = copy.deepcopy(short_receipt)
                if forged_flag in forged_rec:
                    forged_rec[forged_flag] = True
                else:
                    forged_rec["coverage_and_verification_scope"][
                        forged_flag
                    ] = True
                forged_rec = self._rehash_lineage_receipt(forged_rec)
                with self.assertRaisesRegex(
                    ValueError,
                    rf"cannot assert {forged_flag}=True",
                ):
                    verify_dedup_lineage_receipt(forged_rec, short_lineage_ev)

    def test_reserved_identifier_admission_and_producer_to_verifier_round_trip(
        self,
    ) -> None:
        fixture, raw_inv_bytes, plan, base_ev = (
            self._build_complete_lineage_fixture(include_child_receipts=True)
        )

        # 1. Ordinary target_id and invocation_id round-trip cleanly across all producers and verifiers
        self.assertEqual(
            verify_dedup_comparison_plan(plan, inventory_source=fixture),
            plan,
        )
        self.assertEqual(
            verify_dedup_comparison_plan(
                canonical_json_bytes(plan),
                inventory_source=raw_inv_bytes,
            ),
            plan,
        )
        mm_rec = base_ev["mmseqs2_screen_receipt"]
        self.assertEqual(
            verify_mmseqs2_sequence_screen_receipt(
                mm_rec,
                evidence_bundle=base_ev["mmseqs2_evidence_bundle"],
                plan_receipt=plan,
                inventory_source=fixture,
            ),
            mm_rec,
        )
        self.assertEqual(
            verify_mmseqs2_sequence_screen_receipt(
                canonical_json_bytes(mm_rec),
                evidence_bundle=base_ev["mmseqs2_evidence_bundle"],
                plan_receipt=canonical_json_bytes(plan),
                inventory_source=raw_inv_bytes,
            ),
            mm_rec,
        )
        lineage_rec = evaluate_dedup_lineage(base_ev)
        self.assertEqual(
            verify_dedup_lineage_receipt(lineage_rec, base_ev),
            lineage_rec,
        )

        # 2. RESERVED_DEDUP_STATUS_AND_SELECTION_KEYS covers all shared result-free and local dedup readiness keys
        expected_reserved_subset = {
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "sequence_fold_dedup_verified",
            "registration_status",
            "selected_identifier",
            "selected_provider",
            "selected_model",
            "scores_parsed",
            "mmseqs2_scores_parsed",
            "usalign_scores_parsed",
            "execution_verified",
            "source_inventory_complete",
            "parent_model_coverage_verified",
            "inventory_completeness_verified",
            "residue_position_map_verified",
            "mmseqs2_screen_executed",
            "usalign_screen_executed",
            "cartesian_pair_products_built",
            "cohort_disjointness_verified",
            "disjointness_verified",
            "dedup_passed",
            "screen_passed",
            "ready_for_enrollment",
            "lineage_verified",
            "dedup_lineage_verified",
            "all_pairs_passed",
            "omitted_parent_chains_detectable_from_inventory_only",
            "native_format_verified",
            "producer_format_verified",
            "independent_coordinate_length_extracted",
            "search_completeness_verified",
        }
        self.assertTrue(
            expected_reserved_subset.issubset(
                RESERVED_DEDUP_STATUS_AND_SELECTION_KEYS
            )
        )

        # 3. Every reserved key is rejected early at candidate_targets[0].target_id and invocations[0].invocation_id (#1548)
        seq_25 = "ACDEFGHIKLMNPQRSTVWYACDEF"
        seq_24 = "ACDEFGHIKLMNPQRSTVWYACDE"
        for reserved_id in sorted(RESERVED_DEDUP_STATUS_AND_SELECTION_KEYS):
            with self.subTest(reserved_target_id=reserved_id):
                bad_inv = copy.deepcopy(fixture)
                bad_inv["candidate_targets"][0]["target_id"] = reserved_id
                bad_inv["candidate_targets"][0]["polymer_chains"] = [
                    _make_chain(reserved_id, "A", seq_25, "c1A"),
                    _make_chain(reserved_id, "B", seq_24, "c1B"),
                ]
                bad_inv["candidate_targets"][0]["structural_domains"] = [
                    _make_domain(reserved_id, "A", "d1", 1, 25),
                    _make_domain(reserved_id, "B", "d1", 1, 24),
                ]
                expected_target_err = (
                    rf"candidate_targets\[0\]\.target_id {re.escape(repr(reserved_id))} "
                    r"is a reserved Stage 3 status/readiness key name"
                )
                with self.assertRaisesRegex(ValueError, expected_target_err):
                    bind_dedup_inventory(bad_inv)
                with self.assertRaisesRegex(ValueError, expected_target_err):
                    plan_dedup_comparisons(bad_inv)

            with self.subTest(reserved_invocation_id=reserved_id):
                bad_mm_bundle = copy.deepcopy(
                    base_ev["mmseqs2_evidence_bundle"]
                )
                bad_mm_bundle["invocations"][0]["invocation_id"] = reserved_id
                expected_inv_err = (
                    rf"evidence_bundle\.invocations\[0\]\.invocation_id {re.escape(repr(reserved_id))} "
                    r"is a reserved Stage 3 status/readiness key name"
                )
                with self.assertRaisesRegex(ValueError, expected_inv_err):
                    evaluate_mmseqs2_sequence_screen(
                        bad_mm_bundle,
                        plan_receipt=plan,
                        inventory_source=fixture,
                    )
                bad_lineage_ev = copy.deepcopy(base_ev)
                bad_lineage_ev["mmseqs2_evidence_bundle"] = bad_mm_bundle
                with self.assertRaisesRegex(ValueError, expected_inv_err):
                    evaluate_dedup_lineage(bad_lineage_ev)

        # 4. Preservation of strict recursive rejection for True and false-like non-bool values on nested status keys
        for bad_val in (True, 1, 0, "false", None, {}):
            with self.subTest(nested_forged_scores_parsed_val=repr(bad_val)):
                forged_plan = copy.deepcopy(plan)
                forged_plan["coverage_and_verification_scope"][
                    "candidate_parent_model_coverage_by_target"
                ]["scores_parsed"] = bad_val
                forged_plan_no_sha = {
                    k: v
                    for k, v in forged_plan.items()
                    if k != "dedup_pair_plan_receipt_sha256"
                }
                forged_plan["dedup_pair_plan_receipt_sha256"] = (
                    canonical_json_sha256(forged_plan_no_sha)
                )
                with self.assertRaisesRegex(
                    ValueError,
                    r"cannot assert scores_parsed=",
                ):
                    verify_dedup_comparison_plan(
                        forged_plan,
                        inventory_source=fixture,
                    )

                forged_mm_rec = copy.deepcopy(mm_rec)
                forged_mm_rec["search_settings_provenance"][
                    "observed_completeness_affecting_flags_by_invocation"
                ]["scores_parsed"] = bad_val
                forged_mm_no_sha = {
                    k: v
                    for k, v in forged_mm_rec.items()
                    if k != "mmseqs2_screen_receipt_sha256"
                }
                forged_mm_rec["mmseqs2_screen_receipt_sha256"] = (
                    canonical_json_sha256(forged_mm_no_sha)
                )
                with self.assertRaisesRegex(
                    ValueError,
                    r"cannot assert scores_parsed=",
                ):
                    verify_mmseqs2_sequence_screen_receipt(
                        forged_mm_rec,
                        evidence_bundle=base_ev["mmseqs2_evidence_bundle"],
                        plan_receipt=plan,
                        inventory_source=fixture,
                    )

    def test_subject_token_domain_boundary_positives_and_parser_round_trip(
        self,
    ) -> None:
        self.assertEqual(MAX_DEDUP_SUBJECT_ID_CHARS, 256)
        self.assertEqual(MAX_DEDUP_SUBJECT_ID_CHARS, MAX_USALIGN_FIELD_CHARS)
        self.assertEqual(
            MAX_DEDUP_SUBJECT_ID_CHARS, MAX_MMSEQS2_TSV_FIELD_CHARS
        )

        max_dom_fx = _build_valid_inventory_fixture()
        target_251 = "cand_t1_" + ("a" * 243)
        self.assertEqual(len(target_251), 251)
        TestBindDedupInventory._rename_candidate_owner(
            max_dom_fx["candidate_targets"][0], target_251
        )
        cand0_chain_a_id = f"{target_251}:A"
        cand0_dom_a_256 = f"{target_251}:A:d1"
        cand0_dom_b_256 = f"{target_251}:B:d1"
        self.assertEqual(len(cand0_chain_a_id), 253)
        self.assertEqual(len(cand0_dom_a_256), MAX_USALIGN_FIELD_CHARS)
        self.assertEqual(len(cand0_dom_b_256), MAX_USALIGN_FIELD_CHARS)

        cand1_dom_suffix_242 = "d1_" + ("b" * 239)
        cand1_dom_a_256 = f"cand_t2_001:A:{cand1_dom_suffix_242}"
        self.assertEqual(len(cand1_dom_a_256), MAX_USALIGN_FIELD_CHARS)
        max_dom_fx["candidate_targets"][1]["structural_domains"][0][
            "domain_id"
        ] = cand1_dom_a_256

        onesar_idx, onesar_entry = next(
            (idx, entry)
            for idx, entry in enumerate(max_dom_fx["development_exclusions"])
            if entry["accession"] == ONESAR_ACCESSION
        )
        self.assertEqual(onesar_idx, 22)
        onesar_chain_len = len(onesar_entry["polymer_chains"][0]["sequence"])
        self.assertEqual(onesar_chain_len, 24)
        onesar_dom_suffix_249 = "d1_" + ("c" * 246)
        onesar_dom_a_256 = f"1SAR:A:{onesar_dom_suffix_249}"
        self.assertEqual(len(onesar_dom_a_256), MAX_USALIGN_FIELD_CHARS)
        onesar_entry["structural_domains"] = [
            _make_domain(
                "1SAR", "A", onesar_dom_suffix_249, 1, onesar_chain_len
            )
        ]

        _, max_dom_raw_bytes, max_dom_plan, max_dom_ev = (
            self._build_complete_lineage_fixture(
                max_dom_fx, include_child_receipts=True
            )
        )
        mm_comp = next(
            comp
            for comp in max_dom_plan["mmseqs2_sequence_comparisons"]
            if comp["screen_mode"] == "primary_bidirectional"
            and comp["direction"] == "bidirectional"
            and comp["pair_scope"] == "target_to_development"
            and comp["left_structural_chain_id"] == cand0_chain_a_id
        )
        partner_dev_chain_id = str(mm_comp["right_structural_chain_id"])
        self.assertNotEqual(partner_dev_chain_id, "1SAR:A")

        tsv_line = (
            f"{cand0_chain_a_id}\t{partner_dev_chain_id}\t0.180\t1.000\t1.000\n"
        ).encode("utf-8")
        parsed_tsv = parse_mmseqs2_tsv_bytes(
            tsv_line,
            allowed_query_chain_ids={cand0_chain_a_id},
            allowed_target_chain_ids={partner_dev_chain_id},
            allowed_planned_pairs={(cand0_chain_a_id, partner_dev_chain_id)},
            screen_mode="primary_bidirectional",
        )
        self.assertEqual(parsed_tsv["row_count"], 1)
        self.assertEqual(
            parsed_tsv["rows"][0]["query_structural_chain_id"],
            cand0_chain_a_id,
        )
        self.assertEqual(
            parsed_tsv["rows"][0]["target_structural_chain_id"],
            partner_dev_chain_id,
        )

        subjects, subjects_sha = (
            TestMMseqs2SequenceScreenParser._build_subject_inventory_from_fixture(
                max_dom_fx
            )
        )
        max_dom_ev["mmseqs2_evidence_bundle"]["invocations"][0] = (
            TestMMseqs2SequenceScreenParser._make_invocation(
                invocation_id="inv_primary_bi",
                screen_mode="primary_bidirectional",
                direction="bidirectional",
                subjects=subjects,
                subjects_sha=subjects_sha,
                raw_tsv_bytes=tsv_line,
            )
        )
        max_dom_mm_rec = evaluate_mmseqs2_sequence_screen(
            max_dom_ev["mmseqs2_evidence_bundle"],
            plan_receipt=max_dom_plan,
            inventory_source=max_dom_raw_bytes,
        )
        max_dom_ev["mmseqs2_screen_receipt"] = max_dom_mm_rec
        self.assertEqual(
            verify_dedup_comparison_plan(
                max_dom_plan, inventory_source=max_dom_raw_bytes
            ),
            max_dom_plan,
        )
        self.assertEqual(
            verify_mmseqs2_sequence_screen_receipt(
                max_dom_mm_rec,
                evidence_bundle=max_dom_ev["mmseqs2_evidence_bundle"],
                plan_receipt=max_dom_plan,
                inventory_source=max_dom_raw_bytes,
            ),
            max_dom_mm_rec,
        )

        dom_ev_256 = next(
            ev
            for ev in max_dom_ev["usalign_comparison_evidences"]
            if ev["comparison_level"] == "domain_domain"
            and ev["query_subject"]["domain_id"] == cand0_dom_a_256
            and ev["target_subject"]["domain_id"] == onesar_dom_a_256
        )
        parsed_us_dom = parse_usalign_raw_output_bytes(
            dom_ev_256["raw_output_bytes"],
            expected_query_subject_id=cand0_dom_a_256,
            expected_target_subject_id=onesar_dom_a_256,
            expected_query_length=25,
            expected_target_length=onesar_chain_len,
        )
        self.assertEqual(parsed_us_dom["query_subject_id"], cand0_dom_a_256)
        self.assertEqual(parsed_us_dom["target_subject_id"], onesar_dom_a_256)
        dom_rec_256 = evaluate_usalign_structural_comparison(
            dom_ev_256,
            plan_receipt=max_dom_plan,
            inventory_source=max_dom_raw_bytes,
        )
        self.assertEqual(
            verify_usalign_comparison_receipt(
                dom_rec_256,
                comparison_evidence=dom_ev_256,
                plan_receipt=max_dom_plan,
                inventory_source=max_dom_raw_bytes,
            ),
            dom_rec_256,
        )

        in_cohort_dom_ev_256 = next(
            ev
            for ev in max_dom_ev["usalign_comparison_evidences"]
            if ev["comparison_level"] == "domain_domain"
            and ev["query_subject"]["domain_id"] == cand0_dom_a_256
            and ev["target_subject"]["domain_id"] == cand1_dom_a_256
        )
        parsed_in_cohort_dom = parse_usalign_raw_output_bytes(
            in_cohort_dom_ev_256["raw_output_bytes"],
            expected_query_subject_id=cand0_dom_a_256,
            expected_target_subject_id=cand1_dom_a_256,
            expected_query_length=25,
            expected_target_length=13,
        )
        self.assertEqual(
            parsed_in_cohort_dom["query_subject_id"], cand0_dom_a_256
        )
        self.assertEqual(
            parsed_in_cohort_dom["target_subject_id"], cand1_dom_a_256
        )

        max_dom_lineage_rec = evaluate_dedup_lineage(max_dom_ev)
        self.assertEqual(
            verify_dedup_lineage_receipt(max_dom_lineage_rec, max_dom_ev),
            max_dom_lineage_rec,
        )

    def test_subject_token_chain_boundary_positives_and_parser_round_trip(
        self,
    ) -> None:
        max_chain_fx = _build_valid_inventory_fixture()
        target_254 = "cand_t1_" + ("d" * 246)
        self.assertEqual(len(target_254), 254)
        chain_256_A = f"{target_254}:A"
        chain_256_a = f"{target_254}:a"
        self.assertEqual(len(chain_256_A), MAX_USALIGN_FIELD_CHARS)
        self.assertEqual(len(chain_256_a), MAX_USALIGN_FIELD_CHARS)

        target_248 = "cand_t2_" + ("e" * 240)
        self.assertEqual(len(target_248), 248)
        chain_256_long_ch = f"{target_248}:CHAIN12"
        self.assertEqual(len(chain_256_long_ch), MAX_USALIGN_FIELD_CHARS)

        TestBindDedupInventory._rename_candidate_owner(
            max_chain_fx["candidate_targets"][0], target_254
        )
        # Preserve distinct case-sensitive chains "A" and "a" on candidate 0
        max_chain_fx["candidate_targets"][0]["polymer_chains"][1][
            "chain_id"
        ] = "a"
        max_chain_fx["candidate_targets"][0]["polymer_chains"][1][
            "structural_chain_id"
        ] = chain_256_a

        TestBindDedupInventory._rename_candidate_owner(
            max_chain_fx["candidate_targets"][1], target_248
        )
        max_chain_fx["candidate_targets"][1]["polymer_chains"][0][
            "chain_id"
        ] = "CHAIN12"
        max_chain_fx["candidate_targets"][1]["polymer_chains"][0][
            "structural_chain_id"
        ] = chain_256_long_ch

        max_chain_fx["domain_decomposition_policy"] = {
            "policy_status": "unresolved_pending_freeze",
            "method_name": None,
            "method_version_or_pin": None,
            "parameters_sha256": None,
            "unresolved_reason": "Unresolved domains for 256-char chain round-trip test.",
        }
        for cand in max_chain_fx["candidate_targets"]:
            cand["domain_assignment_status"] = "unresolved_pending_freeze"
            cand["unresolved_domain_reason"] = "Pending domain freeze."
            cand["structural_domains"] = []
        for dev_entry in max_chain_fx["development_exclusions"]:
            dev_entry["domain_assignment_status"] = "unresolved_pending_freeze"
            dev_entry["unresolved_domain_reason"] = "Pending domain freeze."
            dev_entry["structural_domains"] = []

        _, max_chain_raw_bytes, max_chain_plan, max_chain_ev = (
            self._build_complete_lineage_fixture(
                max_chain_fx, include_child_receipts=True
            )
        )
        mm_dev_comp = next(
            comp
            for comp in max_chain_plan["mmseqs2_sequence_comparisons"]
            if comp["screen_mode"] == "primary_bidirectional"
            and comp["direction"] == "bidirectional"
            and comp["pair_scope"] == "target_to_development"
            and comp["left_structural_chain_id"] == chain_256_A
        )
        partner_dev_chain_id = str(mm_dev_comp["right_structural_chain_id"])

        tsv_256_bytes = (
            f"{chain_256_A}\t{partner_dev_chain_id}\t0.180\t1.000\t1.000\n"
            f"{chain_256_A}\t{chain_256_long_ch}\t0.190\t1.000\t0.962\n"
        ).encode("utf-8")
        parsed_256_tsv = parse_mmseqs2_tsv_bytes(
            tsv_256_bytes,
            allowed_query_chain_ids={chain_256_A},
            allowed_target_chain_ids={partner_dev_chain_id, chain_256_long_ch},
            allowed_planned_pairs={
                (chain_256_A, partner_dev_chain_id),
                (chain_256_A, chain_256_long_ch),
            },
            screen_mode="primary_bidirectional",
        )
        self.assertEqual(parsed_256_tsv["row_count"], 2)
        self.assertEqual(
            parsed_256_tsv["rows"][0]["query_structural_chain_id"], chain_256_A
        )
        self.assertEqual(
            parsed_256_tsv["rows"][0]["target_structural_chain_id"],
            partner_dev_chain_id,
        )
        self.assertEqual(
            parsed_256_tsv["rows"][1]["query_structural_chain_id"], chain_256_A
        )
        self.assertEqual(
            parsed_256_tsv["rows"][1]["target_structural_chain_id"],
            chain_256_long_ch,
        )

        subjects, subjects_sha = (
            TestMMseqs2SequenceScreenParser._build_subject_inventory_from_fixture(
                max_chain_fx
            )
        )
        max_chain_ev["mmseqs2_evidence_bundle"]["invocations"][0] = (
            TestMMseqs2SequenceScreenParser._make_invocation(
                invocation_id="inv_primary_bi",
                screen_mode="primary_bidirectional",
                direction="bidirectional",
                subjects=subjects,
                subjects_sha=subjects_sha,
                raw_tsv_bytes=tsv_256_bytes,
            )
        )
        max_chain_mm_rec = evaluate_mmseqs2_sequence_screen(
            max_chain_ev["mmseqs2_evidence_bundle"],
            plan_receipt=max_chain_plan,
            inventory_source=max_chain_raw_bytes,
        )
        max_chain_ev["mmseqs2_screen_receipt"] = max_chain_mm_rec
        self.assertEqual(
            verify_mmseqs2_sequence_screen_receipt(
                max_chain_mm_rec,
                evidence_bundle=max_chain_ev["mmseqs2_evidence_bundle"],
                plan_receipt=max_chain_plan,
                inventory_source=max_chain_raw_bytes,
            ),
            max_chain_mm_rec,
        )

        for left_chain_256, expected_q_len in (
            (chain_256_A, 25),
            (chain_256_a, 24),
        ):
            chain_ev_256 = next(
                ev
                for ev in max_chain_ev["usalign_comparison_evidences"]
                if ev["comparison_level"] == "chain_chain"
                and ev["query_subject"]["structural_chain_id"]
                == left_chain_256
                and ev["target_subject"]["structural_chain_id"]
                == chain_256_long_ch
            )
            parsed_us_chain_256 = parse_usalign_raw_output_bytes(
                chain_ev_256["raw_output_bytes"],
                expected_query_subject_id=left_chain_256,
                expected_target_subject_id=chain_256_long_ch,
                expected_query_length=expected_q_len,
                expected_target_length=26,
            )
            self.assertEqual(
                parsed_us_chain_256["query_subject_id"], left_chain_256
            )
            self.assertEqual(
                parsed_us_chain_256["target_subject_id"], chain_256_long_ch
            )
            chain_rec_256 = evaluate_usalign_structural_comparison(
                chain_ev_256,
                plan_receipt=max_chain_plan,
                inventory_source=max_chain_raw_bytes,
            )
            self.assertEqual(
                verify_usalign_comparison_receipt(
                    chain_rec_256,
                    comparison_evidence=chain_ev_256,
                    plan_receipt=max_chain_plan,
                    inventory_source=max_chain_raw_bytes,
                ),
                chain_rec_256,
            )

        # Because a 256-char structural_chain_id cannot also carry a <=256-char
        # domain_id, this fixture proves 256-char chain parsing/child receipts
        # and fail-closed unresolved-domain rejection in evaluate_dedup_lineage
        # (complete lineage is proven by the separate domain-boundary and UTF-8 fixtures).
        with self.assertRaisesRegex(
            ValueError,
            r"evaluate_dedup_lineage requires domain_comparison_plan_status='explicit_bound' so both chain_chain and domain_domain structural comparison levels are planned, got 'unresolved_pending_freeze'",
        ):
            evaluate_dedup_lineage(max_chain_ev)

    def test_subject_token_utf8_and_interior_punctuation_positives_and_parser_round_trip(
        self,
    ) -> None:
        # Build ordinary ASCII fixture first, then mutate only identifier fields
        # (never passing non-ASCII tags to _make_chain or _make_domain).
        utf8_fx = _build_valid_inventory_fixture()
        utf8_target_0 = "café-t1_001.v2#sub"
        utf8_target_1 = "naïve_t2-002.v1#b"
        TestBindDedupInventory._rename_candidate_owner(
            utf8_fx["candidate_targets"][0], utf8_target_0
        )
        TestBindDedupInventory._rename_candidate_owner(
            utf8_fx["candidate_targets"][1], utf8_target_1
        )
        utf8_chain_a = f"{utf8_target_0}:A"
        utf8_dom_0 = f"{utf8_target_0}:A:dom-1.α#2"
        utf8_fx["candidate_targets"][0]["structural_domains"][0][
            "domain_id"
        ] = utf8_dom_0

        onesar_idx, onesar_entry = next(
            (idx, entry)
            for idx, entry in enumerate(utf8_fx["development_exclusions"])
            if entry["accession"] == ONESAR_ACCESSION
        )
        self.assertEqual(onesar_idx, 22)
        onesar_utf8_dom = "1SAR:A:dom-1_β#2"
        onesar_entry["structural_domains"][0]["domain_id"] = onesar_utf8_dom

        _, utf8_raw_bytes, utf8_plan, utf8_ev = (
            self._build_complete_lineage_fixture(
                utf8_fx, include_child_receipts=True
            )
        )
        mm_comp = next(
            comp
            for comp in utf8_plan["mmseqs2_sequence_comparisons"]
            if comp["screen_mode"] == "primary_bidirectional"
            and comp["direction"] == "bidirectional"
            and comp["pair_scope"] == "target_to_development"
            and comp["left_structural_chain_id"] == utf8_chain_a
        )
        partner_dev_chain_id = str(mm_comp["right_structural_chain_id"])

        utf8_tsv = (
            f"{utf8_chain_a}\t{partner_dev_chain_id}\t0.175\t1.000\t1.000\n"
        ).encode("utf-8")
        parsed_utf8_tsv = parse_mmseqs2_tsv_bytes(
            utf8_tsv,
            allowed_query_chain_ids={utf8_chain_a},
            allowed_target_chain_ids={partner_dev_chain_id},
            allowed_planned_pairs={(utf8_chain_a, partner_dev_chain_id)},
            screen_mode="primary_bidirectional",
        )
        self.assertEqual(parsed_utf8_tsv["row_count"], 1)
        self.assertEqual(
            parsed_utf8_tsv["rows"][0]["query_structural_chain_id"],
            utf8_chain_a,
        )
        self.assertEqual(
            parsed_utf8_tsv["rows"][0]["target_structural_chain_id"],
            partner_dev_chain_id,
        )

        subjects, subjects_sha = (
            TestMMseqs2SequenceScreenParser._build_subject_inventory_from_fixture(
                utf8_fx
            )
        )
        utf8_ev["mmseqs2_evidence_bundle"]["invocations"][0] = (
            TestMMseqs2SequenceScreenParser._make_invocation(
                invocation_id="inv_primary_bi",
                screen_mode="primary_bidirectional",
                direction="bidirectional",
                subjects=subjects,
                subjects_sha=subjects_sha,
                raw_tsv_bytes=utf8_tsv,
            )
        )
        utf8_mm_rec = evaluate_mmseqs2_sequence_screen(
            utf8_ev["mmseqs2_evidence_bundle"],
            plan_receipt=utf8_plan,
            inventory_source=utf8_raw_bytes,
        )
        utf8_ev["mmseqs2_screen_receipt"] = utf8_mm_rec
        self.assertEqual(
            verify_dedup_comparison_plan(
                utf8_plan, inventory_source=utf8_raw_bytes
            ),
            utf8_plan,
        )
        self.assertEqual(
            verify_mmseqs2_sequence_screen_receipt(
                utf8_mm_rec,
                evidence_bundle=utf8_ev["mmseqs2_evidence_bundle"],
                plan_receipt=utf8_plan,
                inventory_source=utf8_raw_bytes,
            ),
            utf8_mm_rec,
        )

        utf8_dom_ev = next(
            ev
            for ev in utf8_ev["usalign_comparison_evidences"]
            if ev["comparison_level"] == "domain_domain"
            and ev["query_subject"]["domain_id"] == utf8_dom_0
            and ev["target_subject"]["domain_id"] == onesar_utf8_dom
        )
        parsed_utf8_dom = parse_usalign_raw_output_bytes(
            utf8_dom_ev["raw_output_bytes"],
            expected_query_subject_id=utf8_dom_0,
            expected_target_subject_id=onesar_utf8_dom,
            expected_query_length=25,
            expected_target_length=24,
        )
        self.assertEqual(parsed_utf8_dom["query_subject_id"], utf8_dom_0)
        self.assertEqual(parsed_utf8_dom["target_subject_id"], onesar_utf8_dom)
        utf8_dom_rec = evaluate_usalign_structural_comparison(
            utf8_dom_ev,
            plan_receipt=utf8_plan,
            inventory_source=utf8_raw_bytes,
        )
        self.assertEqual(
            verify_usalign_comparison_receipt(
                utf8_dom_rec,
                comparison_evidence=utf8_dom_ev,
                plan_receipt=utf8_plan,
                inventory_source=utf8_raw_bytes,
            ),
            utf8_dom_rec,
        )

        utf8_lineage_rec = evaluate_dedup_lineage(utf8_ev)
        self.assertEqual(
            verify_dedup_lineage_receipt(utf8_lineage_rec, utf8_ev),
            utf8_lineage_rec,
        )

    def test_subject_token_grammar_and_leading_marker_negatives(self) -> None:
        base_fixture = _build_valid_inventory_fixture()
        onesar_idx = next(
            idx
            for idx, entry in enumerate(base_fixture["development_exclusions"])
            if entry["accession"] == ONESAR_ACCESSION
        )
        self.assertEqual(onesar_idx, 22)

        cand_chain_field = (
            "candidate_targets[0].polymer_chains[0].structural_chain_id"
        )
        cand_dom_field = "candidate_targets[0].structural_domains[0].domain_id"
        dev_chain_field = (
            f"development_exclusions[{onesar_idx}].polymer_chains[0].structural_chain_id"
        )
        dev_dom_field = (
            f"development_exclusions[{onesar_idx}].structural_domains[0].domain_id"
        )

        # 1. Internal whitespace and ASCII control characters fail closed at admission
        for bad_char_label, bad_char in (
            ("space", " "),
            ("tab", "\t"),
            ("newline", "\n"),
            ("carriage_return", "\r"),
            ("unit_separator_0x1f", "\x1f"),
            ("del_0x7f", "\x7f"),
        ):
            with self.subTest(
                case="candidate_target_id_internal_bad_char",
                char=bad_char_label,
            ):
                bad_fx = copy.deepcopy(base_fixture)
                TestBindDedupInventory._rename_candidate_owner(
                    bad_fx["candidate_targets"][0], f"cand{bad_char}t1_001"
                )
                expected_err = (
                    rf"{re.escape(cand_chain_field)} must be a single non-whitespace printable token"
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    bind_dedup_inventory(bad_fx)
                with self.assertRaisesRegex(ValueError, expected_err):
                    plan_dedup_comparisons(bad_fx)

            with self.subTest(
                case="candidate_domain_suffix_internal_bad_char",
                char=bad_char_label,
            ):
                bad_fx = copy.deepcopy(base_fixture)
                bad_fx["candidate_targets"][0]["structural_domains"][0][
                    "domain_id"
                ] = f"cand_t1_001:A:d1{bad_char}part2"
                expected_err = (
                    rf"{re.escape(cand_dom_field)} must be a single non-whitespace printable token"
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    bind_dedup_inventory(bad_fx)
                with self.assertRaisesRegex(ValueError, expected_err):
                    plan_dedup_comparisons(bad_fx)

            with self.subTest(
                case="development_structural_chain_id_internal_bad_char",
                char=bad_char_label,
            ):
                bad_fx = copy.deepcopy(base_fixture)
                bad_1sar = bad_fx["development_exclusions"][onesar_idx]
                bad_1sar["polymer_chains"][0][
                    "structural_chain_id"
                ] = f"1SAR:A{bad_char}extra"
                expected_err = (
                    rf"{re.escape(dev_chain_field)} must be a single non-whitespace printable token"
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    bind_dedup_inventory(bad_fx)
                with self.assertRaisesRegex(ValueError, expected_err):
                    plan_dedup_comparisons(bad_fx)

            with self.subTest(
                case="development_domain_suffix_internal_bad_char",
                char=bad_char_label,
            ):
                bad_fx = copy.deepcopy(base_fixture)
                bad_1sar = bad_fx["development_exclusions"][onesar_idx]
                bad_1sar["structural_domains"][0][
                    "domain_id"
                ] = f"1SAR:A:{bad_char}d1"
                expected_err = (
                    rf"{re.escape(dev_dom_field)} must be a single non-whitespace printable token"
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    bind_dedup_inventory(bad_fx)
                with self.assertRaisesRegex(ValueError, expected_err):
                    plan_dedup_comparisons(bad_fx)

        # 2. Leading '#', U+FEFF, and '-' markers on complete subject tokens fail closed
        # with contextual consumer-contract diagnostics (#1656 residual / Task 4300).
        for marker_label, marker_char, expected_reason_re in (
            (
                "leading_hash_mmseqs2_comment",
                "#",
                r"must not start with leading '#' .* parse_mmseqs2_tsv_bytes forbids first-column '#' comment lines in the strict MMseqs2 TSV contract",
            ),
            (
                "leading_bom_mmseqs2_first_column",
                "\ufeff",
                r"must not start with leading UTF-8 BOM U\+FEFF .* parse_mmseqs2_tsv_bytes forbids leading UTF-8 BOM bytes on first-column MMseqs2 TSV rows",
            ),
            (
                "leading_hyphen_usalign_cli_option",
                "-",
                r"must not start with leading '-' .* _validate_and_parse_usalign_command_provenance requires literal subject operands in command_provenance\.argv \(aliases are forbidden\) and interprets leading '-' tokens as US-align CLI options",
            ),
        ):
            with self.subTest(
                case="candidate_chain_leading_marker", marker=marker_label
            ):
                bad_fx = copy.deepcopy(base_fixture)
                TestBindDedupInventory._rename_candidate_owner(
                    bad_fx["candidate_targets"][0],
                    f"{marker_char}cand_t1_001",
                )
                expected_err = (
                    rf"{re.escape(cand_chain_field)} {expected_reason_re}"
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    bind_dedup_inventory(bad_fx)
                with self.assertRaisesRegex(ValueError, expected_err):
                    plan_dedup_comparisons(bad_fx)

            with self.subTest(
                case="candidate_domain_leading_marker", marker=marker_label
            ):
                bad_fx = copy.deepcopy(base_fixture)
                bad_fx["candidate_targets"][0]["structural_domains"][0][
                    "domain_id"
                ] = f"{marker_char}cand_t1_001:A:d1"
                expected_err = (
                    rf"{re.escape(cand_dom_field)} {expected_reason_re}"
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    bind_dedup_inventory(bad_fx)
                with self.assertRaisesRegex(ValueError, expected_err):
                    plan_dedup_comparisons(bad_fx)

            with self.subTest(
                case="development_chain_leading_marker", marker=marker_label
            ):
                bad_fx = copy.deepcopy(base_fixture)
                bad_1sar = bad_fx["development_exclusions"][onesar_idx]
                bad_1sar["polymer_chains"][0][
                    "structural_chain_id"
                ] = f"{marker_char}1SAR:A"
                expected_err = (
                    rf"{re.escape(dev_chain_field)} {expected_reason_re}"
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    bind_dedup_inventory(bad_fx)
                with self.assertRaisesRegex(ValueError, expected_err):
                    plan_dedup_comparisons(bad_fx)

            with self.subTest(
                case="development_domain_leading_marker", marker=marker_label
            ):
                bad_fx = copy.deepcopy(base_fixture)
                bad_1sar = bad_fx["development_exclusions"][onesar_idx]
                bad_1sar["structural_domains"][0][
                    "domain_id"
                ] = f"{marker_char}1SAR:A:d1"
                expected_err = (
                    rf"{re.escape(dev_dom_field)} {expected_reason_re}"
                )
                with self.assertRaisesRegex(ValueError, expected_err):
                    bind_dedup_inventory(bad_fx)
                with self.assertRaisesRegex(ValueError, expected_err):
                    plan_dedup_comparisons(bad_fx)

    def test_subject_token_length_boundary_negatives(self) -> None:
        base_fixture = _build_valid_inventory_fixture()
        seq_25 = base_fixture["candidate_targets"][0]["polymer_chains"][0][
            "sequence"
        ]
        onesar_idx, base_1sar = next(
            (idx, entry)
            for idx, entry in enumerate(base_fixture["development_exclusions"])
            if entry["accession"] == ONESAR_ACCESSION
        )
        self.assertEqual(onesar_idx, 22)
        onesar_chain_len = len(base_1sar["polymer_chains"][0]["sequence"])
        self.assertEqual(onesar_chain_len, 24)

        cand_chain_field = (
            "candidate_targets[0].polymer_chains[0].structural_chain_id"
        )
        cand_dom_field = "candidate_targets[0].structural_domains[0].domain_id"
        dev_chain_field = (
            f"development_exclusions[{onesar_idx}].polymer_chains[0].structural_chain_id"
        )
        dev_dom_field = (
            f"development_exclusions[{onesar_idx}].structural_domains[0].domain_id"
        )

        with self.subTest(
            case="candidate_structural_chain_id_257_via_255_target_and_1_char_chain"
        ):
            target_255 = "cand_t1_" + ("f" * 247)
            self.assertEqual(len(f"{target_255}:A"), 257)
            bad_fx = copy.deepcopy(base_fixture)
            TestBindDedupInventory._rename_candidate_owner(
                bad_fx["candidate_targets"][0], target_255
            )
            expected_err = (
                rf"{re.escape(cand_chain_field)} length \(257\) exceeds maximum supported subject identifier token length \(256 == MAX_USALIGN_FIELD_CHARS\)"
            )
            with self.assertRaisesRegex(ValueError, expected_err):
                bind_dedup_inventory(bad_fx)
            with self.assertRaisesRegex(ValueError, expected_err):
                plan_dedup_comparisons(bad_fx)

        with self.subTest(
            case="candidate_structural_chain_id_257_via_250_target_and_6_char_chain"
        ):
            target_250 = "cand_t1_" + ("g" * 242)
            self.assertEqual(len(f"{target_250}:CHAIN1"), 257)
            bad_fx = copy.deepcopy(base_fixture)
            bad_fx["candidate_targets"][0]["target_id"] = target_250
            bad_fx["candidate_targets"][0]["polymer_chains"] = [
                _make_chain(target_250, "CHAIN1", seq_25, "c1_250_ch6")
            ]
            bad_fx["candidate_targets"][0]["structural_domains"] = [
                _make_domain(target_250, "CHAIN1", "d1", 1, 25)
            ]
            expected_err = (
                rf"{re.escape(cand_chain_field)} length \(257\) exceeds maximum supported subject identifier token length \(256 == MAX_USALIGN_FIELD_CHARS\)"
            )
            with self.assertRaisesRegex(ValueError, expected_err):
                bind_dedup_inventory(bad_fx)
            with self.assertRaisesRegex(ValueError, expected_err):
                plan_dedup_comparisons(bad_fx)

        with self.subTest(
            case="candidate_256_chain_valid_but_derived_domain_id_259_rejected"
        ):
            target_254 = "cand_t1_" + ("d" * 246)
            self.assertEqual(len(f"{target_254}:A"), 256)
            self.assertEqual(len(f"{target_254}:A:d1"), 259)
            bad_fx = copy.deepcopy(base_fixture)
            TestBindDedupInventory._rename_candidate_owner(
                bad_fx["candidate_targets"][0], target_254
            )
            expected_err = (
                rf"{re.escape(cand_dom_field)} length \(259\) exceeds maximum supported subject identifier token length \(256 == MAX_USALIGN_FIELD_CHARS\)"
            )
            with self.assertRaisesRegex(ValueError, expected_err):
                bind_dedup_inventory(bad_fx)
            with self.assertRaisesRegex(ValueError, expected_err):
                plan_dedup_comparisons(bad_fx)

        with self.subTest(
            case="candidate_domain_id_257_via_251_target_and_3_char_suffix"
        ):
            target_251 = "cand_t1_" + ("a" * 243)
            bad_fx = copy.deepcopy(base_fixture)
            TestBindDedupInventory._rename_candidate_owner(
                bad_fx["candidate_targets"][0], target_251
            )
            bad_fx["candidate_targets"][0]["structural_domains"][0][
                "domain_id"
            ] = f"{target_251}:A:dom"
            self.assertEqual(
                len(
                    bad_fx["candidate_targets"][0]["structural_domains"][0][
                        "domain_id"
                    ]
                ),
                257,
            )
            expected_err = (
                rf"{re.escape(cand_dom_field)} length \(257\) exceeds maximum supported subject identifier token length \(256 == MAX_USALIGN_FIELD_CHARS\)"
            )
            with self.assertRaisesRegex(ValueError, expected_err):
                bind_dedup_inventory(bad_fx)
            with self.assertRaisesRegex(ValueError, expected_err):
                plan_dedup_comparisons(bad_fx)

        with self.subTest(
            case="candidate_domain_id_257_via_short_target_and_243_char_suffix"
        ):
            suffix_243 = "d1_" + ("h" * 240)
            bad_fx = copy.deepcopy(base_fixture)
            bad_fx["candidate_targets"][0]["structural_domains"][0][
                "domain_id"
            ] = f"cand_t1_001:A:{suffix_243}"
            self.assertEqual(
                len(
                    bad_fx["candidate_targets"][0]["structural_domains"][0][
                        "domain_id"
                    ]
                ),
                257,
            )
            expected_err = (
                rf"{re.escape(cand_dom_field)} length \(257\) exceeds maximum supported subject identifier token length \(256 == MAX_USALIGN_FIELD_CHARS\)"
            )
            with self.assertRaisesRegex(ValueError, expected_err):
                bind_dedup_inventory(bad_fx)
            with self.assertRaisesRegex(ValueError, expected_err):
                plan_dedup_comparisons(bad_fx)

        with self.subTest(case="development_structural_chain_id_257_rejected"):
            bad_fx = copy.deepcopy(base_fixture)
            bad_1sar = bad_fx["development_exclusions"][onesar_idx]
            bad_1sar["polymer_chains"][0]["structural_chain_id"] = (
                "1SAR:A" + ("k" * 251)
            )
            self.assertEqual(
                len(bad_1sar["polymer_chains"][0]["structural_chain_id"]),
                257,
            )
            expected_err = (
                rf"{re.escape(dev_chain_field)} length \(257\) exceeds maximum supported subject identifier token length \(256 == MAX_USALIGN_FIELD_CHARS\)"
            )
            with self.assertRaisesRegex(ValueError, expected_err):
                bind_dedup_inventory(bad_fx)
            with self.assertRaisesRegex(ValueError, expected_err):
                plan_dedup_comparisons(bad_fx)

        with self.subTest(
            case="development_domain_id_257_via_250_char_suffix_rejected"
        ):
            suffix_250 = "d1_" + ("m" * 247)
            bad_fx = copy.deepcopy(base_fixture)
            bad_1sar = bad_fx["development_exclusions"][onesar_idx]
            bad_1sar["structural_domains"][0] = _make_domain(
                "1SAR", "A", suffix_250, 1, onesar_chain_len
            )
            self.assertEqual(
                len(bad_1sar["structural_domains"][0]["domain_id"]),
                257,
            )
            expected_err = (
                rf"{re.escape(dev_dom_field)} length \(257\) exceeds maximum supported subject identifier token length \(256 == MAX_USALIGN_FIELD_CHARS\)"
            )
            with self.assertRaisesRegex(ValueError, expected_err):
                bind_dedup_inventory(bad_fx)
            with self.assertRaisesRegex(ValueError, expected_err):
                plan_dedup_comparisons(bad_fx)


if __name__ == "__main__":
    unittest.main()
