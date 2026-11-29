#!/usr/bin/env python3
"""Hermetic unit tests for Stage 3 private synthetic human allocation, comparative schedules, and blinded session packet projections (Tasks 2322 & 2323)."""

from __future__ import annotations

import copy
import hashlib
import hmac
import json
import re
import shlex
import unittest
import unittest.mock
from typing import Any

from phenix_stage3_contracts import (
    REGISTRATION_STATUS,
    canonical_json_bytes,
    canonical_json_sha256,
)
from phenix_stage3_human_packets import (
    ASSESSOR_BLINDED_PACKET_SCHEMA,
    ASSESSOR_PACKET_STAGE3_STATUS,
    ASSESSOR_PROJECTION_EPISTEMIC_LIMITS_NOTE,
    HUMAN_ALLOCATION_CONTRACT_SCHEMA,
    HUMAN_ALLOWED_INTERACTIVE_MODEL_BUILDER,
    HUMAN_ALLOWED_PHENIX_PROGRAMS,
    HUMAN_ALLOWED_TOOLKIT,
    HUMAN_ASCENDING_SOURCE_LIST_CHRONOLOGY_CONVENTION,
    HUMAN_ASSESSOR_PACKET_SCHEMA,
    HUMAN_AUTHORITY_DIGEST_SERIALIZATION_SCOPE,
    HUMAN_BLINDED_REPEATS_PER_REFINER,
    HUMAN_CHRONOLOGY_CONVENTION_STATUS,
    HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS,
    HUMAN_EXECUTOR_PACKET_SCHEMA,
    HUMAN_EXECUTOR_PACKET_STAGE3_STATUS,
    HUMAN_MAX_REFINEMENT_CYCLES,
    HUMAN_MAX_WALL_CLOCK_SECONDS,
    HUMAN_NON_OWNER_OVERLAP_SESSIONS,
    HUMAN_OVERLAP_TARGETS_PER_TIER,
    HUMAN_PANEL_REFINER_COUNT,
    HUMAN_PRIMARY_TARGETS_PER_REFINER,
    HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA,
    HUMAN_PRIVATE_SESSION_PACKET_AUDIT_SCHEMA,
    HUMAN_PROJECTION_EPISTEMIC_LIMITS_NOTE,
    HUMAN_PUBLIC_ALIAS_HMAC_DOMAIN,
    HUMAN_REFINER_MIN_DEPOSITED_PDB_STRUCTURES,
    HUMAN_REFINER_MIN_REFINEMENT_YEARS,
    HUMAN_REFINER_QUALIFICATION_EVIDENCE_SCOPE,
    HUMAN_REFINER_SOURCE_ATTESTATION_SCHEMA,
    HUMAN_SUPPORTED_ARTIFACT_CARRIERS,
    HUMAN_SUPPORTED_CHRONOLOGY_CONVENTIONS,
    HUMAN_TARGETS_PER_TIER,
    HUMAN_TARGET_FROZEN_INPUT_TUPLE_SCHEMA,
    HUMAN_TOTAL_BLINDED_REPEATS,
    HUMAN_TOTAL_OVERLAP_TARGETS,
    HUMAN_TOTAL_TARGETS,
    _build_verified_projection_fingerprint_allowlist,
    _derive_session_public_projection_aliases,
    _project_and_bind_public_artifact_descriptors,
    _screen_assessor_packet_content,
    _screen_executor_packet_content,
    build_human_refiner_qualification_attestation,
    build_human_session_packet_projections,
    build_human_target_frozen_input_tuple,
    build_private_human_allocation_and_schedule_contract,
    build_target_comparative_schedule_from_human_allocation,
    screen_delivered_artifacts_against_identity_denylist,
    validate_and_derive_human_identity_authority,
    verify_human_assessor_packet_projection,
    verify_human_executor_packet_projection,
    verify_human_session_packet_projections,
    verify_private_human_allocation_and_schedule_contract,
)
from phenix_stage3_rsleep import (
    RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS,
    _extract_and_validate_mtz_transform_metadata,
    build_rsleep_custodian_seal,
    transform_rsleep_mtz_derivative,
    verify_rsleep_comparative_schedule,
)
from test_phenix_stage3_rsleep import (
    _replace_single_mtz_header_card_in_place,
    build_complete_gemmi_mtz_bytes,
)


def _make_source_attestation_payload(
    *,
    refiner_id: str,
    attestation_id: str,
    years: int | float = 4,
    structures: int = 6,
    practicing: bool = True,
    qualified: bool = True,
) -> dict[str, Any]:
    return {
        "schema": "phenix_stage3_human_refiner_source_attestation_v1",
        "synthetic_fixture": True,
        "scope": "synthetic_source_declaration_only_not_independently_verified",
        "refiner_id": refiner_id,
        "attestation_id": attestation_id,
        "practicing_macromolecular_crystallographer": practicing,
        "crystallographic_refinement_experience_years": years,
        "deposited_pdb_structures_count": structures,
        "declared_qualified_for_macromolecular_refinement": qualified,
    }


def _make_refiner_qualifications() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    specs = (
        ("R01", "att_panel_01", 3, 5),
        ("R02", "att_panel_02", 5.5, 9),
        ("R03", "att_panel_03", 8, 14),
    )
    for ref_id, att_id, years, structures in specs:
        src_payload = _make_source_attestation_payload(
            refiner_id=ref_id,
            attestation_id=att_id,
            years=years,
            structures=structures,
        )
        att_bytes = canonical_json_bytes(src_payload)
        records.append(
            {
                "refiner_id": ref_id,
                "attestation_id": att_id,
                "attestation_bytes": att_bytes,
                "declared_allowed_toolkit": [
                    "Coot",
                    "phenix.xtriage",
                    "phenix.ready_set",
                    "phenix.refine",
                    "phenix.ligandfit",
                    "phenix.pdbtools",
                ],
                "declared_max_wall_clock_seconds": 7200,
                "declared_max_refinement_cycles": 25,
                "qualification_claims_independently_verified": False,
                "real_human_enrollment_verified": False,
            }
        )
    return records


def _make_target_inputs_by_id() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for i in range(1, HUMAN_TOTAL_TARGETS + 1):
        tid = f"T{i:03d}"
        tier = (i - 1) // HUMAN_TARGETS_PER_TIER + 1
        model_bytes = (
            f"HEADER    SYNTHETIC STARTING MODEL {tid} TIER {tier}\n"
            f"ATOM      1  CA  ALA A   1      {float(i):6.3f}   1.000   2.000  1.00 20.00           C\n"
            "END\n"
        ).encode("utf-8")
        deriv_bytes = (
            f"MTZ_SYNTHETIC_COMMON_ANALYSIS_DERIVATIVE|{tid}|TIER={tier}|WORK_AND_FREE_ONLY"
        ).encode("utf-8")
        cif_id = f"lig_{tid.lower()}"
        cif_bytes = (
            f"data_comp_{cif_id}\n"
            f"_chem_comp.id {cif_id}\n"
            f"_chem_comp.three_letter_code L{i:02d}\n"
        ).encode("utf-8")
        out[tid] = {
            "target_id": tid,
            "tier": tier,
            "track_id": "clean_null",
            "starting_model_bytes": model_bytes,
            "starting_model_relpath": f"models/{tid}_starting_model.pdb",
            "common_analysis_derivative_bytes": deriv_bytes,
            "common_analysis_derivative_relpath": f"derivatives/{tid}_common_analysis.mtz",
            "allowed_restraint_bytes_by_id": {cif_id: cif_bytes},
            "allowed_restraints": [
                {
                    "restraint_id": cif_id,
                    "relpath": f"restraints/{cif_id}.cif",
                    "sha256": hashlib.sha256(cif_bytes).hexdigest(),
                    "byte_length": len(cif_bytes),
                }
            ],
        }
    return out


def _make_unbalanced_2975_authority() -> dict[str, Any]:
    """Build the 2975-owned-human-unbalanced-allocation-plan synthetic authority (workloads 26/29/29)."""
    targets: list[dict[str, Any]] = []
    for i in range(1, 49):
        tid = f"T{i:03d}"
        tier = (i - 1) // 12 + 1
        if i <= 16:
            owner = "R01"
        elif i <= 32:
            owner = "R02"
        else:
            owner = "R03"
        targets.append(
            {
                "target_id": tid,
                "tier": tier,
                "primary_refiner_id": owner,
            }
        )

    overlap_target_ids = [
        "T001",
        "T002",
        "T003",
        "T013",
        "T014",
        "T015",
        "T025",
        "T026",
        "T027",
        "T037",
        "T038",
        "T039",
    ]
    owner_by_tid = {t["target_id"]: t["primary_refiner_id"] for t in targets}

    sessions: list[dict[str, Any]] = []
    next_s = 1
    for t in targets:
        sessions.append(
            {
                "session_id": f"S{next_s:03d}",
                "target_id": t["target_id"],
                "refiner_id": t["primary_refiner_id"],
                "role": "primary",
                "repeat_of": None,
            }
        )
        next_s += 1

    for ov_tid in overlap_target_ids:
        owner = owner_by_tid[ov_tid]
        for ref_id in ("R01", "R02", "R03"):
            if ref_id != owner:
                sessions.append(
                    {
                        "session_id": f"S{next_s:03d}",
                        "target_id": ov_tid,
                        "refiner_id": ref_id,
                        "role": "overlap",
                        "repeat_of": None,
                    }
                )
                next_s += 1

    repeat_originals = [
        ("S001", "T001", "R01"),
        ("S002", "T002", "R01"),
        ("S003", "T003", "R01"),
        ("S004", "T004", "R01"),
        ("S017", "T017", "R02"),
        ("S018", "T018", "R02"),
        ("S019", "T019", "R02"),
        ("S020", "T020", "R02"),
        ("S037", "T037", "R03"),
        ("S038", "T038", "R03"),
        ("S039", "T039", "R03"),
        ("S040", "T040", "R03"),
    ]
    for orig_sid, tid, ref_id in repeat_originals:
        sessions.append(
            {
                "session_id": f"S{next_s:03d}",
                "target_id": tid,
                "refiner_id": ref_id,
                "role": "repeat",
                "repeat_of": orig_sid,
            }
        )
        next_s += 1

    return {
        "scope": (
            "Independent synthetic unbalanced-tier primary/repeat allocation planning fixture. "
            "Not an approved actual allocation, product schema, enrollment or execution."
        ),
        "chronology_convention": HUMAN_ASCENDING_SOURCE_LIST_CHRONOLOGY_CONVENTION,
        "chronology_note": (
            "Synthetic example: primaries in ascending target order, then additional "
            "overlap participation, then four repeats per refiner."
        ),
        "targets": targets,
        "overlap_target_ids": overlap_target_ids,
        "sessions": sessions,
        "expected_total_sessions": 84,
        "expected_sessions_per_refiner": {
            "R01": 26,
            "R02": 29,
            "R03": 29,
        },
        "execution_authorized": False,
        "outcomes_included": False,
    }


def _make_round_robin_2973_authority(
    *,
    balanced_total_workloads: bool = False,
) -> dict[str, Any]:
    """Build the 2973 round-robin primary ownership authority (either 26/29/29 or balanced 28/28/28)."""
    refiners = ("R01", "R02", "R03")
    targets: list[dict[str, Any]] = []
    for i in range(1, 49):
        tid = f"T{i:03d}"
        tier = (i - 1) // 12 + 1
        owner = refiners[(i - 1) % 3]
        targets.append(
            {
                "target_id": tid,
                "tier": tier,
                "primary_refiner_id": owner,
            }
        )

    if balanced_total_workloads:
        # 1 overlap target owned by each refiner in every tier (4 owned by each refiner total)
        # -> each refiner gets 16 primary + 8 non-owner overlap + 4 repeat = 28 sessions.
        overlap_target_ids = [
            "T001",
            "T002",
            "T003",
            "T013",
            "T014",
            "T015",
            "T025",
            "T026",
            "T027",
            "T037",
            "T038",
            "T039",
        ]
        expected_per_refiner = {"R01": 28, "R02": 28, "R03": 28}
    else:
        # Exact 2973 overlap list (6 owned by R01, 3 by R02, 3 by R03 -> 26/29/29).
        overlap_target_ids = [
            "T001",
            "T004",
            "T007",
            "T013",
            "T016",
            "T019",
            "T026",
            "T029",
            "T032",
            "T039",
            "T042",
            "T045",
        ]
        expected_per_refiner = {"R01": 26, "R02": 29, "R03": 29}

    owner_by_tid = {t["target_id"]: t["primary_refiner_id"] for t in targets}
    sessions: list[dict[str, Any]] = []
    next_s = 1
    for t in targets:
        sessions.append(
            {
                "session_id": f"S{next_s:03d}",
                "target_id": t["target_id"],
                "refiner_id": t["primary_refiner_id"],
                "role": "primary",
                "repeat_of": None,
            }
        )
        next_s += 1

    for ov_tid in overlap_target_ids:
        owner = owner_by_tid[ov_tid]
        for ref_id in refiners:
            if ref_id != owner:
                sessions.append(
                    {
                        "session_id": f"S{next_s:03d}",
                        "target_id": ov_tid,
                        "refiner_id": ref_id,
                        "role": "overlap",
                        "repeat_of": None,
                    }
                )
                next_s += 1

    repeat_originals = [
        ("S001", "T001", "R01"),
        ("S004", "T004", "R01"),
        ("S007", "T007", "R01"),
        ("S010", "T010", "R01"),
        ("S002", "T002", "R02"),
        ("S005", "T005", "R02"),
        ("S008", "T008", "R02"),
        ("S011", "T011", "R02"),
        ("S003", "T003", "R03"),
        ("S006", "T006", "R03"),
        ("S009", "T009", "R03"),
        ("S012", "T012", "R03"),
    ]
    for orig_sid, tid, ref_id in repeat_originals:
        sessions.append(
            {
                "session_id": f"S{next_s:03d}",
                "target_id": tid,
                "refiner_id": ref_id,
                "role": "repeat",
                "repeat_of": orig_sid,
            }
        )
        next_s += 1

    return {
        "scope": "Independent owned synthetic allocation table only.",
        "chronology_convention": HUMAN_ASCENDING_SOURCE_LIST_CHRONOLOGY_CONVENTION,
        "chronology_note": (
            "Synthetic example: primaries in ascending target order, then additional "
            "overlap participation, then four repeats per refiner."
        ),
        "targets": targets,
        "overlap_target_ids": overlap_target_ids,
        "sessions": sessions,
        "expected_total_sessions": 84,
        "expected_sessions_per_refiner": expected_per_refiner,
        "execution_authorized": False,
        "outcomes_included": False,
    }


def _rehash_contract(doc: dict[str, Any]) -> dict[str, Any]:
    cloned = copy.deepcopy(doc)
    cloned.pop("human_allocation_contract_sha256", None)
    cloned["human_allocation_contract_sha256"] = canonical_json_sha256(cloned)
    return cloned


class TestPhenixStage3HumanAllocationAndSchedule(unittest.TestCase):
    """Test suite for Task 2322 private synthetic human allocation and comparative schedule contract."""

    def setUp(self) -> None:
        self.qualifications = _make_refiner_qualifications()
        self.target_inputs = _make_target_inputs_by_id()
        self.authority_2975 = _make_unbalanced_2975_authority()

    def test_positive_unbalanced_tier_allocation_26_29_29_and_full_source_replay(
        self,
    ) -> None:
        contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_2975_v1",
            independent_authority=self.authority_2975,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
            forbidden_pdb_accessions=("1ABC", "2XYZ"),
        )
        self.assertEqual(contract["schema"], HUMAN_ALLOCATION_CONTRACT_SCHEMA)
        self.assertEqual(
            contract["chronology_convention"],
            HUMAN_ASCENDING_SOURCE_LIST_CHRONOLOGY_CONVENTION,
        )
        self.assertEqual(
            contract["chronology_convention_status"],
            HUMAN_CHRONOLOGY_CONVENTION_STATUS,
        )
        self.assertEqual(
            contract["authority_digest_serialization_scope"],
            HUMAN_AUTHORITY_DIGEST_SERIALIZATION_SCOPE,
        )
        self.assertEqual(
            HUMAN_SUPPORTED_CHRONOLOGY_CONVENTIONS,
            ("ascending_sessions_list_index_v1",),
        )
        self.assertEqual(contract["registration_status"], REGISTRATION_STATUS)
        self.assertFalse(contract["held_out_enrolled"])
        self.assertFalse(contract["frozen_result_free"])
        self.assertFalse(contract["execution_authorized"])
        self.assertFalse(contract["outcomes_included"])
        self.assertIsNone(contract["selected_identifier"])
        self.assertFalse(contract["qualification_claims_independently_verified"])
        self.assertFalse(contract["real_human_enrollment_verified"])
        self.assertFalse(contract["allocation_approved_for_live_panel"])
        self.assertFalse(contract["full_study_allocation_reconciled"])
        self.assertFalse(contract["washout_policy_selected"])
        self.assertFalse(contract["equal_refiner_workload_required"])
        self.assertFalse(contract["per_refiner_tier_primary_quota_required"])
        self.assertFalse(contract["per_refiner_tier_repeat_quota_required"])
        self.assertFalse(contract["track_multiplier_applied"])
        self.assertFalse(
            contract["computational_move_or_token_rules_imported_to_humans"]
        )
        self.assertFalse(contract["runtime_execution_events_fabricated"])
        self.assertFalse(contract["public_packets_projected"])

        self.assertEqual(contract["panel_refiner_count"], HUMAN_PANEL_REFINER_COUNT)
        self.assertEqual(contract["total_targets"], HUMAN_TOTAL_TARGETS)
        self.assertEqual(contract["targets_per_tier"], HUMAN_TARGETS_PER_TIER)
        self.assertEqual(
            contract["primary_targets_per_refiner"], HUMAN_PRIMARY_TARGETS_PER_REFINER
        )
        self.assertEqual(
            contract["overlap_targets_per_tier"], HUMAN_OVERLAP_TARGETS_PER_TIER
        )
        self.assertEqual(contract["total_overlap_targets"], HUMAN_TOTAL_OVERLAP_TARGETS)
        self.assertEqual(
            contract["blinded_repeats_per_refiner"], HUMAN_BLINDED_REPEATS_PER_REFINER
        )
        self.assertEqual(contract["total_blinded_repeats"], HUMAN_TOTAL_BLINDED_REPEATS)
        self.assertEqual(
            contract["non_owner_overlap_sessions"], HUMAN_NON_OWNER_OVERLAP_SESSIONS
        )
        self.assertEqual(
            contract["total_human_sessions"], HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS
        )
        self.assertEqual(
            contract["sessions_per_refiner"],
            {"R01": 26, "R02": 29, "R03": 29},
        )
        self.assertEqual(
            contract["session_role_counts_per_refiner"],
            {
                "R01": {"primary": 16, "overlap": 6, "repeat": 4},
                "R02": {"primary": 16, "overlap": 9, "repeat": 4},
                "R03": {"primary": 16, "overlap": 9, "repeat": 4},
            },
        )
        self.assertEqual(HUMAN_ALLOWED_INTERACTIVE_MODEL_BUILDER, "Coot")
        self.assertEqual(
            HUMAN_ALLOWED_PHENIX_PROGRAMS,
            (
                "phenix.xtriage",
                "phenix.ready_set",
                "phenix.refine",
                "phenix.ligandfit",
                "phenix.pdbtools",
            ),
        )
        self.assertEqual(
            list(HUMAN_ALLOWED_TOOLKIT),
            [
                "Coot",
                "phenix.xtriage",
                "phenix.ready_set",
                "phenix.refine",
                "phenix.ligandfit",
                "phenix.pdbtools",
            ],
        )
        self.assertEqual(
            contract["allowed_toolkit"],
            [
                "Coot",
                "phenix.xtriage",
                "phenix.ready_set",
                "phenix.refine",
                "phenix.ligandfit",
                "phenix.pdbtools",
            ],
        )
        self.assertEqual(contract["max_wall_clock_seconds"], HUMAN_MAX_WALL_CLOCK_SECONDS)
        self.assertEqual(contract["max_refinement_cycles"], HUMAN_MAX_REFINEMENT_CYCLES)
        self.assertEqual(contract["max_wall_clock_seconds"], 7200)
        self.assertEqual(contract["max_refinement_cycles"], 25)
        self.assertEqual(HUMAN_REFINER_MIN_REFINEMENT_YEARS, 3.0)
        self.assertEqual(HUMAN_REFINER_MIN_DEPOSITED_PDB_STRUCTURES, 5)
        self.assertEqual(len(contract["refiner_qualifications"]), 3)
        expected_qual_facts = [
            ("R01", "att_panel_01", 3, 5),
            ("R02", "att_panel_02", 5.5, 9),
            ("R03", "att_panel_03", 8, 14),
        ]
        for q_rec, (exp_ref, exp_att, exp_yrs, exp_structs) in zip(
            contract["refiner_qualifications"], expected_qual_facts, strict=True
        ):
            self.assertEqual(q_rec["refiner_id"], exp_ref)
            self.assertEqual(q_rec["attestation_id"], exp_att)
            self.assertEqual(
                q_rec["source_attestation_schema"],
                HUMAN_REFINER_SOURCE_ATTESTATION_SCHEMA,
            )
            self.assertEqual(
                q_rec["qualification_evidence_scope"],
                HUMAN_REFINER_QUALIFICATION_EVIDENCE_SCOPE,
            )
            self.assertTrue(q_rec["practicing_macromolecular_crystallographer"])
            self.assertEqual(
                q_rec["crystallographic_refinement_experience_years"], exp_yrs
            )
            self.assertEqual(q_rec["deposited_pdb_structures_count"], exp_structs)
            self.assertTrue(q_rec["declared_qualified_for_macromolecular_refinement"])
            self.assertFalse(q_rec["qualification_claims_independently_verified"])
            self.assertFalse(q_rec["real_human_enrollment_verified"])
            self.assertEqual(
                q_rec["parsed_source_claims"][
                    "crystallographic_refinement_experience_years"
                ],
                exp_yrs,
            )
            self.assertEqual(
                q_rec["parsed_source_claims"]["deposited_pdb_structures_count"],
                exp_structs,
            )

        replayed_from_dict = verify_private_human_allocation_and_schedule_contract(
            contract,
            independent_authority=self.authority_2975,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
            expected_schedules_by_target_id=contract["schedules_by_target_id"],
            expected_contract_id="human_alloc_2975_v1",
            forbidden_pdb_accessions=("1ABC", "2XYZ"),
        )
        self.assertEqual(replayed_from_dict, contract)

        replayed_from_bytes = verify_private_human_allocation_and_schedule_contract(
            canonical_json_bytes(contract),
            independent_authority=canonical_json_bytes(self.authority_2975),
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        self.assertEqual(replayed_from_bytes, contract)

    def test_positive_round_robin_2973_and_balanced_28_28_28_allocations(self) -> None:
        auth_2973 = _make_round_robin_2973_authority(balanced_total_workloads=False)
        contract_2973 = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_2973_v1",
            independent_authority=auth_2973,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        self.assertEqual(
            contract_2973["sessions_per_refiner"],
            {"R01": 26, "R02": 29, "R03": 29},
        )
        verified_2973 = verify_private_human_allocation_and_schedule_contract(
            contract_2973,
            independent_authority=auth_2973,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        self.assertEqual(verified_2973, contract_2973)

        auth_balanced = _make_round_robin_2973_authority(balanced_total_workloads=True)
        contract_balanced = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_balanced_28_v1",
            independent_authority=auth_balanced,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        self.assertEqual(
            contract_balanced["sessions_per_refiner"],
            {"R01": 28, "R02": 28, "R03": 28},
        )
        verified_balanced = verify_private_human_allocation_and_schedule_contract(
            contract_balanced,
            independent_authority=auth_balanced,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        self.assertEqual(verified_balanced, contract_balanced)

    def test_per_target_six_field_comparative_schedules_and_barrier_membership(
        self,
    ) -> None:
        contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_sched_check",
            independent_authority=self.authority_2975,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        schedules = contract["schedules_by_target_id"]
        self.assertEqual(len(schedules), 48)

        total_comp_entries = 0
        total_human_entries = 0
        expected_entry_keys = {
            "trajectory_id",
            "target_id",
            "arm_id",
            "track_id",
            "session_id",
            "scheduled_disposition",
        }
        for tid, sched in schedules.items():
            verified_sched = verify_rsleep_comparative_schedule(
                sched,
                expected_target_id=tid,
                expected_schedule_sha256=contract["schedule_sha256_by_target_id"][tid],
            )
            self.assertEqual(verified_sched, sched)
            self.assertFalse(sched["full_study_allocation_reconciled"])
            self.assertEqual(
                len(sched["computational_trajectory_ids"]),
                len(RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS),
            )
            self.assertEqual(
                sched["active_trajectory_ids"],
                sched["computational_trajectory_ids"],
            )
            self.assertTrue(len(sched["pending_human_trajectory_ids"]) >= 1)
            # Pending staged human sessions remain in the comparative lock barrier
            self.assertEqual(
                set(sched["all_comparative_lock_barrier_trajectory_ids"]),
                set(sched["computational_trajectory_ids"])
                | set(sched["pending_human_trajectory_ids"]),
            )
            for entry in sched["entries"]:
                self.assertEqual(set(entry.keys()), expected_entry_keys)
                if entry["arm_id"] == "2":
                    total_human_entries += 1
                    self.assertIsNotNone(entry["session_id"])
                    self.assertEqual(
                        entry["scheduled_disposition"], "pending_human_session"
                    )
                else:
                    total_comp_entries += 1
                    self.assertIsNone(entry["session_id"])
                    self.assertEqual(
                        entry["scheduled_disposition"], "scheduled_active"
                    )

        self.assertEqual(total_comp_entries, 48 * 5)
        self.assertEqual(total_human_entries, 84)

    def test_rejects_output_under_test_as_authority_and_rehashed_contract_mutations(
        self,
    ) -> None:
        contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_tamper_check",
            independent_authority=self.authority_2975,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )

        # Cannot use the output contract under test as independent_authority
        with self.assertRaisesRegex(ValueError, "independently sourced"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_self_auth",
                independent_authority=contract,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # 1. Rehashed omitted session in contract_doc
        omitted_doc = copy.deepcopy(contract)
        omitted_doc["verified_sessions"].pop()
        omitted_doc = _rehash_contract(omitted_doc)
        with self.assertRaisesRegex(ValueError, "verified_sessions"):
            verify_private_human_allocation_and_schedule_contract(
                omitted_doc,
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # 2. Rehashed duplicated session in contract_doc
        dup_doc = copy.deepcopy(contract)
        dup_doc["verified_sessions"].append(
            copy.deepcopy(dup_doc["verified_sessions"][0])
        )
        dup_doc = _rehash_contract(dup_doc)
        with self.assertRaisesRegex(ValueError, "verified_sessions"):
            verify_private_human_allocation_and_schedule_contract(
                dup_doc,
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # 3. Rehashed reordered sessions in contract_doc
        reordered_doc = copy.deepcopy(contract)
        reordered_doc["verified_sessions"][0], reordered_doc["verified_sessions"][1] = (
            reordered_doc["verified_sessions"][1],
            reordered_doc["verified_sessions"][0],
        )
        reordered_doc = _rehash_contract(reordered_doc)
        with self.assertRaisesRegex(ValueError, "verified_sessions"):
            verify_private_human_allocation_and_schedule_contract(
                reordered_doc,
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # 4. Rehashed altered primary owner on target in contract_doc
        owner_doc = copy.deepcopy(contract)
        owner_doc["verified_targets"][0]["primary_refiner_id"] = "R02"
        owner_doc = _rehash_contract(owner_doc)
        with self.assertRaisesRegex(ValueError, "verified_targets"):
            verify_private_human_allocation_and_schedule_contract(
                owner_doc,
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # 5. Rehashed altered repeat input hash in contract_doc
        repeat_hash_doc = copy.deepcopy(contract)
        repeat_hash_doc["verified_sessions"][72]["starting_model_sha256"] = "a" * 64
        repeat_hash_doc = _rehash_contract(repeat_hash_doc)
        with self.assertRaisesRegex(ValueError, "verified_sessions"):
            verify_private_human_allocation_and_schedule_contract(
                repeat_hash_doc,
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # 6. Rehashed altered schedule_sha256 in contract_doc
        sched_tamper_doc = copy.deepcopy(contract)
        sched_tamper_doc["schedule_sha256_by_target_id"]["T001"] = "b" * 64
        sched_tamper_doc = _rehash_contract(sched_tamper_doc)
        with self.assertRaisesRegex(ValueError, "comparative schedules"):
            verify_private_human_allocation_and_schedule_contract(
                sched_tamper_doc,
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # 7. Rehashed mutated default_track_id in contract_doc
        track_tamper_doc = copy.deepcopy(contract)
        track_tamper_doc["default_track_id"] = "perturbation_recovery"
        track_tamper_doc = _rehash_contract(track_tamper_doc)
        with self.assertRaisesRegex(ValueError, "does not match"):
            verify_private_human_allocation_and_schedule_contract(
                track_tamper_doc,
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

    def test_rejects_authority_session_count_ownership_and_overlap_violations(
        self,
    ) -> None:
        # Omitted session in authority (83 sessions)
        auth_omitted = copy.deepcopy(self.authority_2975)
        auth_omitted["sessions"].pop()
        with self.assertRaisesRegex(ValueError, "84 sessions"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_omitted",
                independent_authority=auth_omitted,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Unbalanced primary ownership (15 for R01, 17 for R02)
        auth_bad_owner = copy.deepcopy(self.authority_2975)
        auth_bad_owner["targets"][15]["primary_refiner_id"] = "R02"
        auth_bad_owner["sessions"][15]["refiner_id"] = "R02"
        with self.assertRaisesRegex(
            ValueError, "16 disjoint primary ownership targets"
        ):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_owner",
                independent_authority=auth_bad_owner,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Wrong tier count (13 targets in tier 1, 11 in tier 2)
        auth_bad_tier = copy.deepcopy(self.authority_2975)
        auth_bad_tier["targets"][12]["tier"] = 1
        bad_tier_inputs = copy.deepcopy(self.target_inputs)
        bad_tier_inputs["T013"]["tier"] = 1
        with self.assertRaisesRegex(ValueError, "12 targets in tier 1"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_tier",
                independent_authority=auth_bad_tier,
                target_inputs_by_id=bad_tier_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Wrong overlap count per tier (4 overlaps in tier 1, 2 in tier 2)
        auth_bad_ov_tier = copy.deepcopy(self.authority_2975)
        auth_bad_ov_tier["overlap_target_ids"][3] = "T004"
        with self.assertRaisesRegex(ValueError, "3 overlap targets in tier 1"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_ov_tier",
                independent_authority=auth_bad_ov_tier,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Overlap session assigned to primary owner
        auth_ov_owner = copy.deepcopy(self.authority_2975)
        auth_ov_owner["sessions"][48]["refiner_id"] = "R01"
        with self.assertRaisesRegex(ValueError, "primary owner"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_ov_owner",
                independent_authority=auth_ov_owner,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Overlap session on a non-overlap target
        auth_ov_non = copy.deepcopy(self.authority_2975)
        auth_ov_non["sessions"][48]["target_id"] = "T005"
        with self.assertRaisesRegex(ValueError, "non-overlap target"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_ov_non",
                independent_authority=auth_ov_non,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

    def test_rejects_repeat_session_invariants_and_changed_repeat_input_bytes(
        self,
    ) -> None:
        # Repeat assigned to a different refiner than original session
        auth_diff_ref = copy.deepcopy(self.authority_2975)
        auth_diff_ref["sessions"][72]["refiner_id"] = "R02"
        with self.assertRaisesRegex(ValueError, "same-refiner repeats"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_repeat_refiner",
                independent_authority=auth_diff_ref,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Repeat assigned to a different target than original session
        auth_diff_target = copy.deepcopy(self.authority_2975)
        auth_diff_target["sessions"][72]["target_id"] = "T002"
        with self.assertRaisesRegex(ValueError, "same target"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_repeat_target",
                independent_authority=auth_diff_target,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Repeat ordered before its original session in chronology
        auth_repeat_first = copy.deepcopy(self.authority_2975)
        rep_sess = auth_repeat_first["sessions"].pop(72)
        auth_repeat_first["sessions"].insert(0, rep_sess)
        with self.assertRaisesRegex(ValueError, "not an earlier session"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_repeat_order",
                independent_authority=auth_repeat_first,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Wrong repeat count per refiner (3 for R01, 5 for R02)
        auth_bad_rep_count = copy.deepcopy(self.authority_2975)
        auth_bad_rep_count["sessions"][75]["refiner_id"] = "R02"
        auth_bad_rep_count["sessions"][75]["target_id"] = "T021"
        auth_bad_rep_count["sessions"][75]["repeat_of"] = "S021"
        auth_bad_rep_count["expected_sessions_per_refiner"] = {
            "R01": 25,
            "R02": 30,
            "R03": 29,
        }
        with self.assertRaisesRegex(ValueError, "4 blinded same-refiner repeats"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_repeat_count",
                independent_authority=auth_bad_rep_count,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Changed frozen input bytes for repeat session (S073 repeating S001 on T001)
        altered_repeat_input = copy.deepcopy(self.target_inputs["T001"])
        altered_repeat_input["starting_model_bytes"] = (
            self.target_inputs["T001"]["starting_model_bytes"] + b"# PERTURBED\n"
        )
        with self.assertRaisesRegex(
            ValueError, "repeat frozen input bytes/hashes do not match original session"
        ):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_repeat_bytes",
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
                session_inputs_by_session_id={"S073": altered_repeat_input},
            )

        # Changed frozen input bytes for primary session (S001 on T001)
        with self.assertRaisesRegex(
            ValueError, "frozen input bytes/hashes do not match target"
        ):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_primary_bytes",
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
                session_inputs_by_session_id={"S001": altered_repeat_input},
            )

    def test_chronology_conventions_interleaved_repeats_and_input_metadata_validation(
        self,
    ) -> None:
        # 1. Reject unknown, reversed, or descriptive-prose chronology_convention (#1578)
        for bad_conv in (
            "reverse_sessions_list_index_v1",
            "descending",
            "random_unseeded",
            "Synthetic example: primaries in ascending target order, then repeats.",
        ):
            bad_conv_auth = copy.deepcopy(self.authority_2975)
            bad_conv_auth["chronology_convention"] = bad_conv
            with self.assertRaisesRegex(
                ValueError, "Unsupported independent_authority.chronology_convention"
            ):
                build_private_human_allocation_and_schedule_contract(
                    contract_id="bad_chronology_conv",
                    independent_authority=bad_conv_auth,
                    target_inputs_by_id=self.target_inputs,
                    refiner_qualifications=self.qualifications,
                )

        # Reject reversed session list where repeats precede originals
        reversed_sessions_auth = copy.deepcopy(self.authority_2975)
        reversed_sessions_auth["sessions"] = list(
            reversed(reversed_sessions_auth["sessions"])
        )
        with self.assertRaisesRegex(ValueError, "not an earlier session"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_reversed_sessions",
                independent_authority=reversed_sessions_auth,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Accept valid interleaving of earlier originals and later repeats under ascending_sessions_list_index_v1
        interleaved_auth = copy.deepcopy(self.authority_2975)
        rep_s073 = interleaved_auth["sessions"].pop(72)  # S073 repeating S001
        interleaved_auth["sessions"].insert(1, rep_s073)  # index 1 right after S001 at index 0
        interleaved_contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_interleaved_v1",
            independent_authority=interleaved_auth,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        self.assertEqual(
            interleaved_contract["verified_sessions"][1]["session_id"], "S073"
        )
        self.assertEqual(
            interleaved_contract["verified_sessions"][1]["original_chronology_index"],
            0,
        )
        verified_interleaved = verify_private_human_allocation_and_schedule_contract(
            interleaved_contract,
            independent_authority=interleaved_auth,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        self.assertEqual(verified_interleaved, interleaved_contract)

        # 2. Valid fully specified per-session override & unchanged repeat bytes (#1579)
        t001_in = self.target_inputs["T001"]
        t001_desc = build_human_target_frozen_input_tuple(
            target_id="T001",
            tier=t001_in["tier"],
            track_id=t001_in["track_id"],
            starting_model_bytes=t001_in["starting_model_bytes"],
            common_analysis_derivative_bytes=t001_in[
                "common_analysis_derivative_bytes"
            ],
            allowed_restraint_bytes_by_id=t001_in["allowed_restraint_bytes_by_id"],
            allowed_restraints=t001_in["allowed_restraints"],
            starting_model_relpath=t001_in["starting_model_relpath"],
            common_analysis_derivative_relpath=t001_in[
                "common_analysis_derivative_relpath"
            ],
        )
        full_valid_override = {
            "schema": HUMAN_TARGET_FROZEN_INPUT_TUPLE_SCHEMA,
            "target_id": "T001",
            "tier": 1,
            "track_id": "clean_null",
            "starting_model_bytes": t001_in["starting_model_bytes"],
            "starting_model_relpath": t001_desc["starting_model_relpath"],
            "starting_model_sha256": t001_desc["starting_model_sha256"],
            "starting_model_byte_length": t001_desc["starting_model_byte_length"],
            "common_analysis_derivative_bytes": t001_in[
                "common_analysis_derivative_bytes"
            ],
            "common_analysis_derivative_relpath": t001_desc[
                "common_analysis_derivative_relpath"
            ],
            "common_analysis_derivative_mtz_sha256": t001_desc[
                "common_analysis_derivative_mtz_sha256"
            ],
            "common_analysis_derivative_mtz_byte_length": t001_desc[
                "common_analysis_derivative_mtz_byte_length"
            ],
            "allowed_restraint_bytes_by_id": copy.deepcopy(
                t001_in["allowed_restraint_bytes_by_id"]
            ),
            "allowed_restraints": copy.deepcopy(t001_desc["allowed_restraints"]),
            "allowed_restraints_digest_sha256": t001_desc[
                "allowed_restraints_digest_sha256"
            ],
            "frozen_input_bundle_sha256": t001_desc["frozen_input_bundle_sha256"],
        }
        contract_with_overrides = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_valid_override",
            independent_authority=self.authority_2975,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
            session_inputs_by_session_id={
                "S001": copy.deepcopy(full_valid_override),
                "S073": copy.deepcopy(full_valid_override),
            },
        )
        replayed_with_overrides = verify_private_human_allocation_and_schedule_contract(
            contract_with_overrides,
            independent_authority=self.authority_2975,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
            session_inputs_by_session_id={
                "S001": copy.deepcopy(full_valid_override),
                "S073": copy.deepcopy(full_valid_override),
            },
        )
        self.assertEqual(replayed_with_overrides, contract_with_overrides)

        # 2b. Positive fixtures for optional configuration None sentinels (#1579):
        # Independently exercise starting_model_relpath=None, common_analysis_derivative_relpath=None,
        # and allowed_restraints=None against custom target paths/restraint metadata on T001,
        # including repeat session S073 replay.
        custom_target_inputs = copy.deepcopy(self.target_inputs)
        custom_cif_bytes = custom_target_inputs["T001"]["allowed_restraint_bytes_by_id"]["lig_t001"]
        custom_target_inputs["T001"]["starting_model_relpath"] = (
            "custom_models/T001_custom_start.pdb"
        )
        custom_target_inputs["T001"]["common_analysis_derivative_relpath"] = (
            "custom_derivatives/T001_custom_deriv.mtz"
        )
        custom_target_inputs["T001"]["allowed_restraints"] = [
            {
                "restraint_id": "lig_t001",
                "relpath": "custom_restraints/T001_custom_lig.cif",
                "sha256": hashlib.sha256(custom_cif_bytes).hexdigest(),
                "byte_length": len(custom_cif_bytes),
            }
        ]
        custom_t001_desc = build_human_target_frozen_input_tuple(
            target_id="T001",
            tier=custom_target_inputs["T001"]["tier"],
            track_id=custom_target_inputs["T001"]["track_id"],
            starting_model_bytes=custom_target_inputs["T001"]["starting_model_bytes"],
            common_analysis_derivative_bytes=custom_target_inputs["T001"][
                "common_analysis_derivative_bytes"
            ],
            allowed_restraint_bytes_by_id=custom_target_inputs["T001"][
                "allowed_restraint_bytes_by_id"
            ],
            allowed_restraints=custom_target_inputs["T001"]["allowed_restraints"],
            starting_model_relpath=custom_target_inputs["T001"][
                "starting_model_relpath"
            ],
            common_analysis_derivative_relpath=custom_target_inputs["T001"][
                "common_analysis_derivative_relpath"
            ],
        )
        base_custom_override = {
            "schema": HUMAN_TARGET_FROZEN_INPUT_TUPLE_SCHEMA,
            "target_id": "T001",
            "tier": 1,
            "track_id": "clean_null",
            "starting_model_bytes": custom_target_inputs["T001"]["starting_model_bytes"],
            "starting_model_relpath": custom_t001_desc["starting_model_relpath"],
            "starting_model_sha256": custom_t001_desc["starting_model_sha256"],
            "starting_model_byte_length": custom_t001_desc["starting_model_byte_length"],
            "common_analysis_derivative_bytes": custom_target_inputs["T001"][
                "common_analysis_derivative_bytes"
            ],
            "common_analysis_derivative_relpath": custom_t001_desc[
                "common_analysis_derivative_relpath"
            ],
            "common_analysis_derivative_mtz_sha256": custom_t001_desc[
                "common_analysis_derivative_mtz_sha256"
            ],
            "common_analysis_derivative_mtz_byte_length": custom_t001_desc[
                "common_analysis_derivative_mtz_byte_length"
            ],
            "allowed_restraint_bytes_by_id": copy.deepcopy(
                custom_target_inputs["T001"]["allowed_restraint_bytes_by_id"]
            ),
            "allowed_restraints": copy.deepcopy(custom_t001_desc["allowed_restraints"]),
            "allowed_restraints_digest_sha256": custom_t001_desc[
                "allowed_restraints_digest_sha256"
            ],
            "frozen_input_bundle_sha256": custom_t001_desc["frozen_input_bundle_sha256"],
        }
        for config_sentinel_key in (
            "starting_model_relpath",
            "common_analysis_derivative_relpath",
            "allowed_restraints",
        ):
            sentinel_override = copy.deepcopy(base_custom_override)
            sentinel_override[config_sentinel_key] = None
            sentinel_contract = build_private_human_allocation_and_schedule_contract(
                contract_id=f"human_alloc_sentinel_{config_sentinel_key}",
                independent_authority=self.authority_2975,
                target_inputs_by_id=custom_target_inputs,
                refiner_qualifications=self.qualifications,
                session_inputs_by_session_id={
                    "S001": copy.deepcopy(sentinel_override),
                    "S073": copy.deepcopy(sentinel_override),
                },
            )
            self.assertEqual(
                sentinel_contract["verified_sessions"][0]["frozen_input_bundle_sha256"],
                custom_t001_desc["frozen_input_bundle_sha256"],
            )
            self.assertEqual(
                sentinel_contract["verified_sessions"][72]["frozen_input_bundle_sha256"],
                custom_t001_desc["frozen_input_bundle_sha256"],
            )
            replayed_sentinel = verify_private_human_allocation_and_schedule_contract(
                sentinel_contract,
                independent_authority=self.authority_2975,
                target_inputs_by_id=custom_target_inputs,
                refiner_qualifications=self.qualifications,
                session_inputs_by_session_id={
                    "S001": copy.deepcopy(sentinel_override),
                    "S073": copy.deepcopy(sentinel_override),
                },
            )
            self.assertEqual(replayed_sentinel, sentinel_contract)

        # Reject stray session override IDs
        with self.assertRaisesRegex(ValueError, "unknown session IDs"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_stray_session_override",
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
                session_inputs_by_session_id={
                    "S999": copy.deepcopy(full_valid_override)
                },
            )

        # 3. One-field negatives for all 7 PRIMARY 3272 per-session override cases + present-null / type checks
        bad_override_cases: list[tuple[str, Any, str]] = [
            ("unexpected_extra_key", "extra", "unsupported keys"),
            ("schema", "wrong_schema", "schema"),
            ("schema", None, "schema"),
            ("target_id", "T002", "target_id"),
            ("target_id", None, "target_id"),
            ("tier", 2, "tier"),
            ("tier", None, "tier"),
            ("tier", True, "tier"),
            ("tier", 1.0, "tier"),
            ("track_id", "perturbation_recovery", "track_id"),
            ("track_id", None, "track_id"),
            ("starting_model_byte_length", 99999, "starting_model_byte_length"),
            ("starting_model_byte_length", None, "starting_model_byte_length"),
            ("starting_model_byte_length", True, "starting_model_byte_length"),
            (
                "starting_model_byte_length",
                float(t001_desc["starting_model_byte_length"]),
                "starting_model_byte_length",
            ),
            (
                "common_analysis_derivative_mtz_byte_length",
                99999,
                "common_analysis_derivative_mtz_byte_length",
            ),
            (
                "common_analysis_derivative_mtz_byte_length",
                None,
                "common_analysis_derivative_mtz_byte_length",
            ),
            (
                "common_analysis_derivative_mtz_byte_length",
                float(t001_desc["common_analysis_derivative_mtz_byte_length"]),
                "common_analysis_derivative_mtz_byte_length",
            ),
            ("frozen_input_bundle_sha256", "0" * 64, "frozen_input_bundle_sha256"),
            ("frozen_input_bundle_sha256", None, "frozen_input_bundle_sha256"),
            ("starting_model_sha256", None, "starting_model_sha256"),
            (
                "common_analysis_derivative_mtz_sha256",
                None,
                "common_analysis_derivative_mtz_sha256",
            ),
            (
                "allowed_restraints_digest_sha256",
                None,
                "allowed_restraints_digest_sha256",
            ),
        ]
        for field_key, bad_val, err_pat in bad_override_cases:
            bad_ov = copy.deepcopy(full_valid_override)
            bad_ov[field_key] = bad_val
            with self.assertRaisesRegex(ValueError, err_pat):
                build_private_human_allocation_and_schedule_contract(
                    contract_id="bad_session_override_case",
                    independent_authority=self.authority_2975,
                    target_inputs_by_id=self.target_inputs,
                    refiner_qualifications=self.qualifications,
                    session_inputs_by_session_id={"S073": bad_ov},
                )

        # 4. Consistent shared input metadata validation on target_inputs_by_id["T001"] (#1579 / 3323)
        for field_key, bad_val, err_pat in bad_override_cases:
            bad_target_map = copy.deepcopy(self.target_inputs)
            bad_target_map["T001"] = copy.deepcopy(full_valid_override)
            bad_target_map["T001"][field_key] = bad_val
            with self.assertRaisesRegex(ValueError, err_pat):
                build_private_human_allocation_and_schedule_contract(
                    contract_id="bad_target_metadata_case",
                    independent_authority=self.authority_2975,
                    target_inputs_by_id=bad_target_map,
                    refiner_qualifications=self.qualifications,
                )

        # 5. Inline session digest declarations on independent_authority["sessions"] (positive match vs null/mismatch rejection)
        inline_digest_auth = copy.deepcopy(self.authority_2975)
        for digest_key in (
            "starting_model_sha256",
            "common_analysis_derivative_mtz_sha256",
            "allowed_restraints_digest_sha256",
            "frozen_input_bundle_sha256",
        ):
            inline_digest_auth["sessions"][0][digest_key] = t001_desc[digest_key]
            inline_digest_auth["sessions"][72][digest_key] = t001_desc[digest_key]
        inline_ok = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_inline_digests_ok",
            independent_authority=inline_digest_auth,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        self.assertEqual(
            inline_ok["verified_sessions"][0]["frozen_input_bundle_sha256"],
            t001_desc["frozen_input_bundle_sha256"],
        )

        for digest_key in (
            "starting_model_sha256",
            "common_analysis_derivative_mtz_sha256",
            "allowed_restraints_digest_sha256",
            "frozen_input_bundle_sha256",
        ):
            for bad_digest_val in (None, "f" * 64):
                bad_inline_auth = copy.deepcopy(inline_digest_auth)
                bad_inline_auth["sessions"][72][digest_key] = bad_digest_val
                with self.assertRaisesRegex(ValueError, digest_key):
                    build_private_human_allocation_and_schedule_contract(
                        contract_id="bad_inline_session_digest",
                        independent_authority=bad_inline_auth,
                        target_inputs_by_id=self.target_inputs,
                        refiner_qualifications=self.qualifications,
                    )

    def test_rejects_missing_or_invalid_qualifications_inputs_and_conventions(
        self,
    ) -> None:
        # Missing chronology_convention
        auth_no_conv = copy.deepcopy(self.authority_2975)
        del auth_no_conv["chronology_convention"]
        with self.assertRaisesRegex(ValueError, "chronology_convention"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_no_conv",
                independent_authority=auth_no_conv,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Unqualified refiner attestation in source bytes blocks study freeze
        bad_quals = copy.deepcopy(self.qualifications)
        bad_quals[0]["attestation_bytes"] = canonical_json_bytes(
            _make_source_attestation_payload(
                refiner_id="R01",
                attestation_id="att_panel_01",
                qualified=False,
            )
        )
        with self.assertRaisesRegex(ValueError, "block study freeze"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_unqualified",
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=bad_quals,
            )

        # Missing raw attestation_bytes
        no_bytes_quals = copy.deepcopy(self.qualifications)
        del no_bytes_quals[0]["attestation_bytes"]
        with self.assertRaisesRegex(ValueError, "attestation_bytes"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_no_att_bytes",
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=no_bytes_quals,
            )

        valid_r01_bytes = canonical_json_bytes(
            _make_source_attestation_payload(
                refiner_id="R01",
                attestation_id="att_01",
            )
        )

        # Wrong toolkit (importing computational outer-loop tool or missing Coot)
        with self.assertRaisesRegex(ValueError, "must match U13 toolkit"):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_01",
                attestation_bytes=valid_r01_bytes,
                declared_allowed_toolkit=("phenix.refine",),
            )

        # Reject the old substituted molprobity/elbow toolkit list (#1577)
        substituted_molprobity_elbow_toolkit = (
            "Coot",
            "phenix.refine",
            "phenix.molprobity",
            "phenix.ready_set",
            "phenix.elbow",
            "phenix.xtriage",
        )
        with self.assertRaisesRegex(ValueError, "must match U13 toolkit"):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_01",
                attestation_bytes=valid_r01_bytes,
                declared_allowed_toolkit=substituted_molprobity_elbow_toolkit,
            )
        bad_substituted_quals = copy.deepcopy(self.qualifications)
        bad_substituted_quals[0]["declared_allowed_toolkit"] = list(
            substituted_molprobity_elbow_toolkit
        )
        with self.assertRaisesRegex(ValueError, "must match U13 toolkit"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_substituted_toolkit",
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=bad_substituted_quals,
            )

        # Identical model and derivative MTZ bytes rejected
        with self.assertRaisesRegex(ValueError, "cannot be identical"):
            build_human_target_frozen_input_tuple(
                target_id="T001",
                tier=1,
                starting_model_bytes=b"SAME_BYTES",
                common_analysis_derivative_bytes=b"SAME_BYTES",
            )

    def test_source_bound_refiner_qualification_declarations_and_negatives(
        self,
    ) -> None:
        valid_payload = _make_source_attestation_payload(
            refiner_id="R01",
            attestation_id="att_panel_01",
            years=3.0,
            structures=5,
        )
        valid_bytes = canonical_json_bytes(valid_payload)
        built = build_human_refiner_qualification_attestation(
            refiner_id="R01",
            attestation_id="att_panel_01",
            attestation_bytes=valid_bytes,
            practicing_macromolecular_crystallographer=True,
            crystallographic_refinement_experience_years=3.0,
            deposited_pdb_structures_count=5,
            declared_qualified_for_macromolecular_refinement=True,
        )
        self.assertTrue(built["practicing_macromolecular_crystallographer"])
        self.assertEqual(built["crystallographic_refinement_experience_years"], 3.0)
        self.assertEqual(built["deposited_pdb_structures_count"], 5)
        self.assertTrue(built["declared_qualified_for_macromolecular_refinement"])
        self.assertFalse(built["qualification_claims_independently_verified"])
        self.assertFalse(built["real_human_enrollment_verified"])

        # 1. Arbitrary or explicitly denying non-JSON bytes rejected
        for raw_bad_bytes in (
            b"NOT QUALIFIED FOR REFINEMENT",
            b"SYNTHETIC_REFINER_ATTESTATION|R01|qualified=false",
        ):
            with self.assertRaisesRegex(ValueError, "Invalid strict JSON"):
                build_human_refiner_qualification_attestation(
                    refiner_id="R01",
                    attestation_id="att_panel_01",
                    attestation_bytes=raw_bad_bytes,
                )

        # 2. Absent required qualification assertion or experience/structure fields
        for missing_field in (
            "declared_qualified_for_macromolecular_refinement",
            "practicing_macromolecular_crystallographer",
            "crystallographic_refinement_experience_years",
            "deposited_pdb_structures_count",
        ):
            absent_payload = copy.deepcopy(valid_payload)
            del absent_payload[missing_field]
            absent_bytes = canonical_json_bytes(absent_payload)
            with self.assertRaisesRegex(ValueError, "missing required U13"):
                build_human_refiner_qualification_attestation(
                    refiner_id="R01",
                    attestation_id="att_panel_01",
                    attestation_bytes=absent_bytes,
                )
            bad_quals = copy.deepcopy(self.qualifications)
            bad_quals[0]["attestation_bytes"] = absent_bytes
            with self.assertRaisesRegex(ValueError, "missing required U13"):
                build_private_human_allocation_and_schedule_contract(
                    contract_id="bad_absent_qual_field",
                    independent_authority=self.authority_2975,
                    target_inputs_by_id=self.target_inputs,
                    refiner_qualifications=bad_quals,
                )

        # 3. Denying source (declared_qualified_for_macromolecular_refinement=False), even if caller passes True
        denying_bytes = canonical_json_bytes(
            _make_source_attestation_payload(
                refiner_id="R01",
                attestation_id="att_panel_01",
                qualified=False,
            )
        )
        with self.assertRaisesRegex(
            ValueError, "declared_qualified_for_macromolecular_refinement=False"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=denying_bytes,
                declared_qualified_for_macromolecular_refinement=True,
            )

        # 4. Non-practicing status (practicing_macromolecular_crystallographer=False)
        non_practicing_bytes = canonical_json_bytes(
            _make_source_attestation_payload(
                refiner_id="R01",
                attestation_id="att_panel_01",
                practicing=False,
            )
        )
        with self.assertRaisesRegex(
            ValueError, "practicing_macromolecular_crystallographer=False"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=non_practicing_bytes,
            )
        bad_np_quals = copy.deepcopy(self.qualifications)
        bad_np_quals[0]["attestation_bytes"] = non_practicing_bytes
        with self.assertRaisesRegex(
            ValueError, "practicing_macromolecular_crystallographer=False"
        ):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_non_practicing",
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=bad_np_quals,
            )

        # 5. Less than 3 years crystallographic refinement experience
        for low_years in (0, 2, 2.99):
            low_years_bytes = canonical_json_bytes(
                _make_source_attestation_payload(
                    refiner_id="R01",
                    attestation_id="att_panel_01",
                    years=low_years,
                )
            )
            with self.assertRaisesRegex(
                ValueError, "crystallographic_refinement_experience_years"
            ):
                build_human_refiner_qualification_attestation(
                    refiner_id="R01",
                    attestation_id="att_panel_01",
                    attestation_bytes=low_years_bytes,
                )
            bad_yr_quals = copy.deepcopy(self.qualifications)
            bad_yr_quals[0]["attestation_bytes"] = low_years_bytes
            with self.assertRaisesRegex(
                ValueError, "crystallographic_refinement_experience_years"
            ):
                build_private_human_allocation_and_schedule_contract(
                    contract_id="bad_low_years",
                    independent_authority=self.authority_2975,
                    target_inputs_by_id=self.target_inputs,
                    refiner_qualifications=bad_yr_quals,
                )

        # 6. Fewer than 5 deposited PDB structures
        for low_structs in (0, 1, 4):
            low_structs_bytes = canonical_json_bytes(
                _make_source_attestation_payload(
                    refiner_id="R01",
                    attestation_id="att_panel_01",
                    structures=low_structs,
                )
            )
            with self.assertRaisesRegex(
                ValueError, "deposited_pdb_structures_count"
            ):
                build_human_refiner_qualification_attestation(
                    refiner_id="R01",
                    attestation_id="att_panel_01",
                    attestation_bytes=low_structs_bytes,
                )
            bad_st_quals = copy.deepcopy(self.qualifications)
            bad_st_quals[0]["attestation_bytes"] = low_structs_bytes
            with self.assertRaisesRegex(
                ValueError, "deposited_pdb_structures_count"
            ):
                build_private_human_allocation_and_schedule_contract(
                    contract_id="bad_low_structs",
                    independent_authority=self.authority_2975,
                    target_inputs_by_id=self.target_inputs,
                    refiner_qualifications=bad_st_quals,
                )

        # 7. Wrong refiner_id or attestation_id in source bytes
        wrong_refiner_bytes = canonical_json_bytes(
            _make_source_attestation_payload(
                refiner_id="R02",
                attestation_id="att_panel_01",
            )
        )
        with self.assertRaisesRegex(
            ValueError, "does not match caller refiner_id"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=wrong_refiner_bytes,
            )
        bad_id_quals = copy.deepcopy(self.qualifications)
        bad_id_quals[0]["attestation_bytes"] = wrong_refiner_bytes
        with self.assertRaisesRegex(
            ValueError, "does not match caller refiner_id"
        ):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_wrong_ref_id",
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=bad_id_quals,
            )

        wrong_att_bytes = canonical_json_bytes(
            _make_source_attestation_payload(
                refiner_id="R01",
                attestation_id="att_panel_99",
            )
        )
        with self.assertRaisesRegex(
            ValueError, "does not match caller attestation_id"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=wrong_att_bytes,
            )

        # 8. Malformed types (bool masquerading as numeric count, float structure count),
        # non-finite numbers, duplicate JSON keys, and unsupported fields
        bool_years = copy.deepcopy(valid_payload)
        bool_years["crystallographic_refinement_experience_years"] = True
        with self.assertRaisesRegex(ValueError, "not bool"):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=canonical_json_bytes(bool_years),
            )

        bool_structs = copy.deepcopy(valid_payload)
        bool_structs["deposited_pdb_structures_count"] = True
        with self.assertRaisesRegex(ValueError, "not bool"):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=canonical_json_bytes(bool_structs),
            )

        float_structs = copy.deepcopy(valid_payload)
        float_structs["deposited_pdb_structures_count"] = 5.5
        with self.assertRaisesRegex(ValueError, "strict int"):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=canonical_json_bytes(float_structs),
            )

        nan_json_bytes = (
            b'{"schema":"phenix_stage3_human_refiner_source_attestation_v1",'
            b'"synthetic_fixture":true,"scope":"synthetic_source_declaration_only",'
            b'"refiner_id":"R01","attestation_id":"att_panel_01",'
            b'"practicing_macromolecular_crystallographer":true,'
            b'"crystallographic_refinement_experience_years":NaN,'
            b'"deposited_pdb_structures_count":5,'
            b'"declared_qualified_for_macromolecular_refinement":true}'
        )
        with self.assertRaisesRegex(ValueError, "Non-finite JSON numeric constant"):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=nan_json_bytes,
            )

        dup_key_json_bytes = (
            b'{"schema":"phenix_stage3_human_refiner_source_attestation_v1",'
            b'"synthetic_fixture":true,"scope":"synthetic_source_declaration_only",'
            b'"refiner_id":"R01","attestation_id":"att_panel_01",'
            b'"practicing_macromolecular_crystallographer":true,'
            b'"crystallographic_refinement_experience_years":4,'
            b'"deposited_pdb_structures_count":6,'
            b'"declared_qualified_for_macromolecular_refinement":false,'
            b'"declared_qualified_for_macromolecular_refinement":true}'
        )
        with self.assertRaisesRegex(ValueError, "Duplicate JSON object key"):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=dup_key_json_bytes,
            )

        extra_field_payload = copy.deepcopy(valid_payload)
        extra_field_payload["unapproved_extra_field"] = "unexpected"
        with self.assertRaisesRegex(
            ValueError, "unsupported source attestation field"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=canonical_json_bytes(extra_field_payload),
            )

        # 9. Mismatch between valid source attestation and caller-side declared copies
        with self.assertRaisesRegex(
            ValueError, "contradicts parsed source attestation"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=valid_bytes,
                declared_qualified_for_macromolecular_refinement=False,
            )
        with self.assertRaisesRegex(
            ValueError, "contradicts parsed source attestation"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=valid_bytes,
                practicing_macromolecular_crystallographer=False,
            )
        with self.assertRaisesRegex(
            ValueError, "does not match parsed source attestation"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=valid_bytes,
                crystallographic_refinement_experience_years=10.0,
            )
        with self.assertRaisesRegex(
            ValueError, "does not match parsed source attestation"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=valid_bytes,
                deposited_pdb_structures_count=99,
            )

        mismatch_quals = copy.deepcopy(self.qualifications)
        mismatch_quals[0]["deposited_pdb_structures_count"] = 99
        with self.assertRaisesRegex(
            ValueError, "does not match parsed source attestation"
        ):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_copy_mismatch",
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=mismatch_quals,
            )

        # 10. Aggregate source replay rejects rehashed contract with tampered qualification claims
        contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_qual_replay",
            independent_authority=self.authority_2975,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        tampered_qual_contract = copy.deepcopy(contract)
        tampered_qual_contract["refiner_qualifications"][0][
            "deposited_pdb_structures_count"
        ] = 99
        tampered_qual_contract = _rehash_contract(tampered_qual_contract)
        with self.assertRaisesRegex(ValueError, "refiner_qualifications"):
            verify_private_human_allocation_and_schedule_contract(
                tampered_qual_contract,
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # 11. Exact copied source record accepted, but one-field type substitutions rejected (#1576 / Task 3294)
        exact_copied_quals: list[dict[str, Any]] = []
        for idx, base_q in enumerate(self.qualifications):
            built_q = copy.deepcopy(contract["refiner_qualifications"][idx])
            built_q["attestation_bytes"] = base_q["attestation_bytes"]
            exact_copied_quals.append(built_q)

        contract_with_exact_copies = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_qual_replay",
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=exact_copied_quals,
            )
        )
        self.assertEqual(contract_with_exact_copies, contract)
        replayed_with_exact_copies = (
            verify_private_human_allocation_and_schedule_contract(
                contract_with_exact_copies,
                independent_authority=self.authority_2975,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=exact_copied_quals,
            )
        )
        self.assertEqual(replayed_with_exact_copies, contract)

        # One-field type substitutions inside copied parsed_source_claims
        for claim_field, bad_val, expected_err in (
            ("practicing_macromolecular_crystallographer", 1, "strict bool"),
            ("declared_qualified_for_macromolecular_refinement", 1, "strict bool"),
            ("synthetic_fixture", 1, "strict bool"),
            ("deposited_pdb_structures_count", 5.0, "strict int"),
            ("crystallographic_refinement_experience_years", True, "not bool"),
        ):
            bad_claims = copy.deepcopy(built["parsed_source_claims"])
            bad_claims[claim_field] = bad_val
            with self.assertRaisesRegex(ValueError, expected_err):
                build_human_refiner_qualification_attestation(
                    refiner_id="R01",
                    attestation_id="att_panel_01",
                    attestation_bytes=valid_bytes,
                    parsed_source_claims=bad_claims,
                )
            bad_agg_quals = copy.deepcopy(exact_copied_quals)
            bad_agg_quals[0]["parsed_source_claims"][claim_field] = bad_val
            with self.assertRaisesRegex(ValueError, expected_err):
                build_private_human_allocation_and_schedule_contract(
                    contract_id="bad_copied_claims_type",
                    independent_authority=self.authority_2975,
                    target_inputs_by_id=self.target_inputs,
                    refiner_qualifications=bad_agg_quals,
                )
            with self.assertRaisesRegex(ValueError, expected_err):
                verify_private_human_allocation_and_schedule_contract(
                    contract,
                    independent_authority=self.authority_2975,
                    target_inputs_by_id=self.target_inputs,
                    refiner_qualifications=bad_agg_quals,
                )

        # Missing or extra key in copied parsed_source_claims
        missing_key_claims = copy.deepcopy(built["parsed_source_claims"])
        del missing_key_claims["deposited_pdb_structures_count"]
        with self.assertRaisesRegex(
            ValueError, "keys must match source claims schema"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=valid_bytes,
                parsed_source_claims=missing_key_claims,
            )
        extra_key_claims = copy.deepcopy(built["parsed_source_claims"])
        extra_key_claims["extra_key"] = "unexpected"
        with self.assertRaisesRegex(
            ValueError, "keys must match source claims schema"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=valid_bytes,
                parsed_source_claims=extra_key_claims,
            )

        # One-field type substitutions on top-level scalar copy fields (practicing, qualified, deposited count, byte length)
        for top_field, bad_top_val, expected_top_err in (
            ("practicing_macromolecular_crystallographer", 1, "strict bool"),
            ("declared_qualified_for_macromolecular_refinement", 1, "strict bool"),
            ("deposited_pdb_structures_count", 5.0, "strict int"),
            ("attestation_byte_length", float(len(valid_bytes)), "strict int"),
        ):
            bad_top_quals = copy.deepcopy(exact_copied_quals)
            bad_top_quals[0][top_field] = bad_top_val
            with self.assertRaisesRegex(ValueError, expected_top_err):
                build_private_human_allocation_and_schedule_contract(
                    contract_id="bad_top_copy_type",
                    independent_authority=self.authority_2975,
                    target_inputs_by_id=self.target_inputs,
                    refiner_qualifications=bad_top_quals,
                )
            with self.assertRaisesRegex(ValueError, expected_top_err):
                verify_private_human_allocation_and_schedule_contract(
                    contract,
                    independent_authority=self.authority_2975,
                    target_inputs_by_id=self.target_inputs,
                    refiner_qualifications=bad_top_quals,
                )
        with self.assertRaisesRegex(ValueError, "strict int"):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_panel_01",
                attestation_bytes=valid_bytes,
                attestation_byte_length=float(len(valid_bytes)),  # type: ignore[arg-type]
            )

        # 12. Explicit null (None) values for present optional copy fields in aggregate refiner_qualifications rejected (#1576 / Task 3313)
        for null_field, expected_null_err in (
            ("practicing_macromolecular_crystallographer", "strict bool"),
            ("crystallographic_refinement_experience_years", "finite int or float"),
            ("deposited_pdb_structures_count", "strict int"),
            ("declared_qualified_for_macromolecular_refinement", "strict bool"),
            ("attestation_sha256", "64-character lowercase hex SHA-256"),
        ):
            for base_quals in (self.qualifications, exact_copied_quals):
                bad_null_quals = copy.deepcopy(base_quals)
                bad_null_quals[0][null_field] = None
                with self.assertRaisesRegex(ValueError, expected_null_err):
                    build_private_human_allocation_and_schedule_contract(
                        contract_id="bad_null_qual_copy",
                        independent_authority=self.authority_2975,
                        target_inputs_by_id=self.target_inputs,
                        refiner_qualifications=bad_null_quals,
                    )
                with self.assertRaisesRegex(ValueError, expected_null_err):
                    verify_private_human_allocation_and_schedule_contract(
                        contract,
                        independent_authority=self.authority_2975,
                        target_inputs_by_id=self.target_inputs,
                        refiner_qualifications=bad_null_quals,
                    )

    def test_rejects_unblinded_ids_raw_pdb_accessions_and_forged_readiness_flags(
        self,
    ) -> None:
        # Raw PDB accession in target_id
        with self.assertRaisesRegex(ValueError, "PDB accession"):
            build_human_target_frozen_input_tuple(
                target_id="1ABC",
                tier=1,
                starting_model_bytes=b"MODEL_BYTES",
                common_analysis_derivative_bytes=b"MTZ_BYTES",
            )

        # Non-opaque session_id embedding role or refiner_id or repeat_of
        auth_unblinded_role = copy.deepcopy(self.authority_2975)
        auth_unblinded_role["sessions"][72]["session_id"] = "S073_repeat"
        with self.assertRaisesRegex(ValueError, "must be opaque"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_role_id",
                independent_authority=auth_unblinded_role,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        auth_unblinded_ref = copy.deepcopy(self.authority_2975)
        auth_unblinded_ref["sessions"][0]["session_id"] = "S001_R01"
        with self.assertRaisesRegex(ValueError, "must not embed refiner_id"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_ref_id",
                independent_authority=auth_unblinded_ref,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        auth_unblinded_orig = copy.deepcopy(self.authority_2975)
        auth_unblinded_orig["sessions"][72]["session_id"] = "S073_from_S001"
        with self.assertRaisesRegex(
            ValueError, "must not embed its original repeat_of"
        ):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_orig_id",
                independent_authority=auth_unblinded_orig,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Forged qualification_claims_independently_verified=True
        with self.assertRaisesRegex(
            ValueError, "qualification_claims_independently_verified"
        ):
            build_human_refiner_qualification_attestation(
                refiner_id="R01",
                attestation_id="att_01",
                attestation_bytes=canonical_json_bytes(
                    _make_source_attestation_payload(
                        refiner_id="R01",
                        attestation_id="att_01",
                    )
                ),
                qualification_claims_independently_verified=True,
            )

        # Forged execution_authorized=True in authority
        auth_forged = copy.deepcopy(self.authority_2975)
        auth_forged["execution_authorized"] = True
        with self.assertRaisesRegex(ValueError, "execution_authorized"):
            build_private_human_allocation_and_schedule_contract(
                contract_id="bad_forged",
                independent_authority=auth_forged,
                target_inputs_by_id=self.target_inputs,
                refiner_qualifications=self.qualifications,
            )

        # Single-target schedule helper works and rejects empty human sessions
        sched_t001 = build_target_comparative_schedule_from_human_allocation(
            schedule_id="sched_T001",
            target_id="T001",
            track_id="clean_null",
            allocated_human_sessions=[
                {"session_id": "S001", "target_id": "T001"},
                {"session_id": "S049", "target_id": "T001"},
                {"session_id": "S050", "target_id": "T001"},
                {"session_id": "S073", "target_id": "T001"},
            ],
        )
        self.assertEqual(len(sched_t001["pending_human_trajectory_ids"]), 4)
        with self.assertRaisesRegex(ValueError, "non-empty sequence"):
            build_target_comparative_schedule_from_human_allocation(
                schedule_id="sched_empty",
                target_id="T001",
                track_id="clean_null",
                allocated_human_sessions=[],
            )

    def test_private_allocation_status_scope_and_packet_only_flag_separation(
        self,
    ) -> None:
        contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_status_scope_1580",
            independent_authority=self.authority_2975,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        replayed = verify_private_human_allocation_and_schedule_contract(
            contract,
            independent_authority=self.authority_2975,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        self.assertEqual(replayed, contract)
        replayed_from_bytes = verify_private_human_allocation_and_schedule_contract(
            canonical_json_bytes(contract),
            independent_authority=self.authority_2975,
            target_inputs_by_id=self.target_inputs,
            refiner_qualifications=self.qualifications,
        )
        self.assertEqual(replayed_from_bytes, contract)

        packet_only_flags = (
            "external_database_or_homolog_or_afdb_search_allowed",
            "full_allocation_manifest_exposed",
            "repeat_linkage_exposed",
            "refiner_identity_or_qualification_exposed",
            "private_metadata_exposed",
            "structural_or_pretraining_anonymity_proven",
            "unseen_runtime_or_enclave_isolation_proven",
            "packet_supplied_blacklist_sufficient",
            "session_started",
            "session_completed",
        )
        for pkt_flag in packet_only_flags:
            self.assertNotIn(pkt_flag, contract)

        required_private_false_flags = (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "qualification_claims_independently_verified",
            "real_human_enrollment_verified",
            "allocation_approved_for_live_panel",
            "full_study_allocation_reconciled",
            "washout_policy_selected",
            "equal_refiner_workload_required",
            "per_refiner_tier_primary_quota_required",
            "per_refiner_tier_repeat_quota_required",
            "track_multiplier_applied",
            "computational_move_or_token_rules_imported_to_humans",
            "runtime_execution_events_fabricated",
            "public_packets_projected",
        )
        for req_flag in required_private_false_flags:
            self.assertIn(req_flag, contract)
            self.assertIs(contract[req_flag], False)

            missing_doc = copy.deepcopy(contract)
            del missing_doc[req_flag]
            missing_doc = _rehash_contract(missing_doc)
            with self.assertRaisesRegex(ValueError, req_flag):
                verify_private_human_allocation_and_schedule_contract(
                    missing_doc,
                    independent_authority=self.authority_2975,
                    target_inputs_by_id=self.target_inputs,
                    refiner_qualifications=self.qualifications,
                )

            for bad_val in (True, None, 0, 1, "false"):
                bad_doc = copy.deepcopy(contract)
                bad_doc[req_flag] = bad_val
                bad_doc = _rehash_contract(bad_doc)
                with self.assertRaisesRegex(ValueError, req_flag):
                    verify_private_human_allocation_and_schedule_contract(
                        bad_doc,
                        independent_authority=self.authority_2975,
                        target_inputs_by_id=self.target_inputs,
                        refiner_qualifications=self.qualifications,
                    )

        for pkt_flag in packet_only_flags:
            for forged_val in (True, None, 0, 1, "false"):
                forged_doc = copy.deepcopy(contract)
                forged_doc[pkt_flag] = forged_val
                forged_doc = _rehash_contract(forged_doc)
                with self.assertRaisesRegex(ValueError, pkt_flag):
                    verify_private_human_allocation_and_schedule_contract(
                        forged_doc,
                        independent_authority=self.authority_2975,
                        target_inputs_by_id=self.target_inputs,
                        refiner_qualifications=self.qualifications,
                    )


def _rehash_executor_packet(doc: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(doc)
    out.pop("executor_packet_sha256", None)
    out["executor_packet_sha256"] = canonical_json_sha256(out)
    return out


def _rehash_assessor_packet(doc: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(doc)
    out.pop("assessor_packet_sha256", None)
    out["assessor_packet_sha256"] = canonical_json_sha256(out)
    return out


def _rehash_private_audit(doc: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(doc)
    out.pop("private_session_audit_sha256", None)
    out["private_session_audit_sha256"] = canonical_json_sha256(out)
    return out


def _make_independent_identity_authority() -> dict[str, Any]:
    targets: list[dict[str, Any]] = []
    for i in range(1, HUMAN_TOTAL_TARGETS + 1):
        tid = f"T{i:03d}"
        # Explicit empty pdb_accessions allowed when none declared (e.g. T048)
        accs = [] if i == HUMAN_TOTAL_TARGETS else [f"{(i % 9) + 1}A{i:02d}"]
        targets.append(
            {
                "target_id": tid,
                "known_labels": [
                    f"syn_target_label_{i:03d}",
                    f"syn_construct_alias_{i:03d}",
                ],
                "pdb_accessions": accs,
            }
        )
    refiners = [
        {
            "refiner_id": "R01",
            "known_labels": [
                "syn_crystallographer_panel_alpha",
                "syn_refiner_handle_alpha",
            ],
        },
        {
            "refiner_id": "R02",
            "known_labels": [
                "syn_crystallographer_panel_beta",
                "syn_refiner_handle_beta",
            ],
        },
        {
            "refiner_id": "R03",
            "known_labels": [
                "syn_crystallographer_panel_gamma",
                "syn_refiner_handle_gamma",
            ],
        },
    ]
    return {
        "schema": HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA,
        "synthetic_fixture": True,
        "targets": targets,
        "refiners": refiners,
    }


class HumanBlindedSessionPacketProjectionTests(unittest.TestCase):
    """Hermetic unit tests for Stage 3 per-session human executor and blinded assessor packet projections (Task 2323 / Task 3454)."""

    custodian_id: str
    hmac_key: bytes
    forbidden_accessions: tuple[str, ...]
    authority: dict[str, Any]
    identity_authority: dict[str, Any]
    identity_authority_bytes: bytes
    identity_authority_sha256: str
    qualifications: list[dict[str, Any]]
    target_inputs: dict[str, dict[str, Any]]
    allocation_contract: dict[str, Any]
    t001_parent_mtz_bytes: bytes
    t001_deriv_mtz_bytes: bytes
    t001_ctrl_mtz_bytes: bytes
    t001_plan_receipt: dict[str, Any]
    t001_transformation_manifest: dict[str, Any]
    t001_seal: dict[str, Any]
    t002_parent_mtz_bytes: bytes
    t002_deriv_mtz_bytes: bytes
    t002_ctrl_mtz_bytes: bytes
    t002_plan_receipt: dict[str, Any]
    t002_transformation_manifest: dict[str, Any]
    t002_seal: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.custodian_id = "custodian_enclave_synthetic_v1"
        cls.hmac_key = b"synthetic-custodian-hmac-key-stage3-2026-11-27"
        cls.forbidden_accessions = ("1ABC", "4HHB")
        cls.authority = _make_unbalanced_2975_authority()
        cls.identity_authority = _make_independent_identity_authority()
        cls.identity_authority_bytes = canonical_json_bytes(
            cls.identity_authority
        )
        cls.identity_authority_sha256 = hashlib.sha256(
            cls.identity_authority_bytes
        ).hexdigest()
        cls.qualifications = _make_refiner_qualifications()

        # Build complete-metadata binary MTZ parent + masked common-analysis derivative for T001 and T002
        # with identity-free TITLE cards (#1588 / Task 3454)
        cls.t001_parent_mtz_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            include_ancillary_columns=True,
            cell_params=(40.0, 50.0, 60.0, 90.0, 90.0, 90.0),
            title_card="TITLE synthetic_neutral_fixture_alpha",
        )
        t001_bundle = transform_rsleep_mtz_derivative(
            cls.t001_parent_mtz_bytes,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        cls.t001_deriv_mtz_bytes = t001_bundle["common_analysis_derivative_bytes"]
        cls.t001_ctrl_mtz_bytes = t001_bundle[
            "hygiene_matched_pre_rsleep_control_bytes"
        ]
        cls.t001_plan_receipt = t001_bundle["plan_receipt"]
        cls.t001_transformation_manifest = t001_bundle["transformation_manifest"]

        cls.t002_parent_mtz_bytes = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            include_ancillary_columns=True,
            cell_params=(42.0, 52.0, 62.0, 90.0, 90.0, 90.0),
            title_card="TITLE synthetic_neutral_fixture_beta",
        )
        t002_bundle = transform_rsleep_mtz_derivative(
            cls.t002_parent_mtz_bytes,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )
        cls.t002_deriv_mtz_bytes = t002_bundle["common_analysis_derivative_bytes"]
        cls.t002_ctrl_mtz_bytes = t002_bundle[
            "hygiene_matched_pre_rsleep_control_bytes"
        ]
        cls.t002_plan_receipt = t002_bundle["plan_receipt"]
        cls.t002_transformation_manifest = t002_bundle["transformation_manifest"]

        # Build blinded target inputs across all 48 targets (no PDB HEADER/TITLE/AUTHOR lines,
        # and no target ID inside CIF block/comp_id text)
        target_inputs: dict[str, dict[str, Any]] = {}
        for i in range(1, HUMAN_TOTAL_TARGETS + 1):
            tid = f"T{i:03d}"
            tier = (i - 1) // HUMAN_TARGETS_PER_TIER + 1
            model_bytes = (
                f"CRYST1   40.000   50.000   60.000  90.00  90.00  90.00 P 1           1\n"
                f"ATOM      1  N   ALA A   1      {float(i):6.3f}  11.000  12.000  1.00 20.00           N\n"
                f"ATOM      2  CA  ALA A   1      {float(i) + 1.2:6.3f}  11.500  12.400  1.00 20.00           C\n"
                "END\n"
            ).encode("utf-8")
            if tid == "T001":
                deriv_bytes = cls.t001_deriv_mtz_bytes
            elif tid == "T002":
                deriv_bytes = cls.t002_deriv_mtz_bytes
            else:
                deriv_bytes = (
                    f"MTZ_SYNTHETIC_COMMON_ANALYSIS_DERIVATIVE|{tid}|TIER={tier}"
                ).encode("utf-8")
            cif_id = f"lig_{tid.lower()}"
            cif_bytes = (
                f"data_comp_neutral_lig_{i:03d}\n"
                f"_chem_comp_atom.comp_id L{i:02d}\n"
                f"_chem_comp_atom.atom_id C{i}\n"
            ).encode("utf-8")
            target_inputs[tid] = {
                "target_id": tid,
                "tier": tier,
                "track_id": "clean_null",
                "starting_model_bytes": model_bytes,
                "starting_model_relpath": f"models/{tid}_starting_model.pdb",
                "common_analysis_derivative_bytes": deriv_bytes,
                "common_analysis_derivative_relpath": f"derivatives/{tid}_common_analysis.mtz",
                "allowed_restraint_bytes_by_id": {cif_id: cif_bytes},
                "allowed_restraints": [
                    {
                        "restraint_id": cif_id,
                        "relpath": f"restraints/{cif_id}.cif",
                        "sha256": hashlib.sha256(cif_bytes).hexdigest(),
                        "byte_length": len(cif_bytes),
                    }
                ],
            }
        cls.target_inputs = target_inputs

        cls.allocation_contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_task2323_v1",
            independent_authority=cls.authority,
            target_inputs_by_id=cls.target_inputs,
            refiner_qualifications=cls.qualifications,
            forbidden_pdb_accessions=cls.forbidden_accessions,
        )

        cls.t001_seal = build_rsleep_custodian_seal(
            seal_id="seal_t001_v1",
            target_id="T001",
            custodian_id=cls.custodian_id,
            seal_nonce="nonce_t001_0001",
            synthetic_hmac_key=cls.hmac_key,
            parent_mtz_bytes=cls.t001_parent_mtz_bytes,
            common_analysis_derivative_bytes=cls.t001_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=cls.t001_ctrl_mtz_bytes,
            starting_model_bytes=cls.target_inputs["T001"]["starting_model_bytes"],
            comparative_schedule=cls.allocation_contract["schedules_by_target_id"][
                "T001"
            ],
            allowed_restraints=cls.target_inputs["T001"]["allowed_restraints"],
            allowed_restraint_bytes_by_id=cls.target_inputs["T001"][
                "allowed_restraint_bytes_by_id"
            ],
            plan_receipt=cls.t001_plan_receipt,
            transformation_manifest=cls.t001_transformation_manifest,
        )

        cls.t002_seal = build_rsleep_custodian_seal(
            seal_id="seal_t002_v1",
            target_id="T002",
            custodian_id=cls.custodian_id,
            seal_nonce="nonce_t002_0001",
            synthetic_hmac_key=cls.hmac_key,
            parent_mtz_bytes=cls.t002_parent_mtz_bytes,
            common_analysis_derivative_bytes=cls.t002_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=cls.t002_ctrl_mtz_bytes,
            starting_model_bytes=cls.target_inputs["T002"]["starting_model_bytes"],
            comparative_schedule=cls.allocation_contract["schedules_by_target_id"][
                "T002"
            ],
            allowed_restraints=cls.target_inputs["T002"]["allowed_restraints"],
            allowed_restraint_bytes_by_id=cls.target_inputs["T002"][
                "allowed_restraint_bytes_by_id"
            ],
            plan_receipt=cls.t002_plan_receipt,
            transformation_manifest=cls.t002_transformation_manifest,
        )

    def _t001_replay_kwargs(
        self,
        session_id: str = "S001",
        **overrides: Any,
    ) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "session_id": session_id,
            "allocation_contract": self.allocation_contract,
            "independent_authority": self.authority,
            "independent_identity_authority": self.identity_authority,
            "expected_identity_authority_sha256": self.identity_authority_sha256,
            "target_inputs_by_id": self.target_inputs,
            "refiner_qualifications": self.qualifications,
            "custodian_seal": self.t001_seal,
            "expected_custodian_id": self.custodian_id,
            "expected_synthetic_hmac_key": self.hmac_key,
            "parent_mtz_bytes": self.t001_parent_mtz_bytes,
            "hygiene_matched_pre_rsleep_control_bytes": self.t001_ctrl_mtz_bytes,
            "plan_receipt": self.t001_plan_receipt,
            "transformation_manifest": self.t001_transformation_manifest,
            "forbidden_pdb_accessions": self.forbidden_accessions,
        }
        kwargs.update(overrides)
        return kwargs

    def _t002_replay_kwargs(
        self,
        session_id: str = "S002",
        **overrides: Any,
    ) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "session_id": session_id,
            "allocation_contract": self.allocation_contract,
            "independent_authority": self.authority,
            "independent_identity_authority": self.identity_authority,
            "expected_identity_authority_sha256": self.identity_authority_sha256,
            "target_inputs_by_id": self.target_inputs,
            "refiner_qualifications": self.qualifications,
            "custodian_seal": self.t002_seal,
            "expected_custodian_id": self.custodian_id,
            "expected_synthetic_hmac_key": self.hmac_key,
            "parent_mtz_bytes": self.t002_parent_mtz_bytes,
            "hygiene_matched_pre_rsleep_control_bytes": self.t002_ctrl_mtz_bytes,
            "plan_receipt": self.t002_plan_receipt,
            "transformation_manifest": self.t002_transformation_manifest,
            "forbidden_pdb_accessions": self.forbidden_accessions,
        }
        kwargs.update(overrides)
        return kwargs

    def _build_t001_session_bundle(
        self,
        session_id: str,
        *,
        private_packet_metadata: dict[str, Any] | None = None,
        readout_contract: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return build_human_session_packet_projections(
            **self._t001_replay_kwargs(
                session_id,
                private_packet_metadata=private_packet_metadata,
                readout_contract=readout_contract,
            )
        )

    def test_positive_executor_and_assessor_projections_repeat_parity_and_source_replay(
        self,
    ) -> None:
        priv_meta = {
            "custodian_dispatch_batch": "batch_2026_11_27",
            "internal_tracking_note": "synthetic_custodian_only",
        }
        readout_spec = {
            "expected_submission_format": "pdb_or_mmcif",
            "custodian_staging_relpath": "staged_submissions/arm2_session_output.pdb",
        }

        # S001 (primary on T001 by R01), S049 (overlap on T001 by R02), S073 (repeat of S001 on T001 by R01)
        s001_bundle = self._build_t001_session_bundle(
            "S001",
            private_packet_metadata=priv_meta,
            readout_contract=readout_spec,
        )
        s049_bundle = self._build_t001_session_bundle(
            "S049",
            private_packet_metadata=priv_meta,
            readout_contract=readout_spec,
        )
        s073_bundle = self._build_t001_session_bundle(
            "S073",
            private_packet_metadata=priv_meta,
            readout_contract=readout_spec,
        )

        exec_s001 = s001_bundle["executor_packet"]
        assessor_s001 = s001_bundle["assessor_packet"]
        audit_s001 = s001_bundle["private_session_audit"]

        # 1. Executor packet projection invariants
        self.assertEqual(exec_s001["schema"], HUMAN_EXECUTOR_PACKET_SCHEMA)
        self.assertEqual(
            exec_s001["stage3_status"], HUMAN_EXECUTOR_PACKET_STAGE3_STATUS
        )
        self.assertEqual(
            exec_s001["epistemic_limits_note"],
            HUMAN_PROJECTION_EPISTEMIC_LIMITS_NOTE,
        )
        self.assertRegex(
            exec_s001["executor_packet_id"], r"^exec_pkt_[0-9a-f]{24}\Z"
        )
        self.assertRegex(
            exec_s001["session_id"], r"^exec_sess_[0-9a-f]{24}\Z"
        )
        self.assertRegex(exec_s001["target_id"], r"^exec_tgt_[0-9a-f]{24}\Z")
        self.assertRegex(exec_s001["track_id"], r"^exec_trk_[0-9a-f]{24}\Z")
        self.assertEqual(
            exec_s001["executor_packet_id"], audit_s001["executor_packet_id"]
        )
        self.assertEqual(
            exec_s001["session_id"], audit_s001["executor_public_session_id"]
        )
        self.assertEqual(
            exec_s001["target_id"], audit_s001["executor_public_target_id"]
        )
        self.assertEqual(
            exec_s001["track_id"], audit_s001["executor_public_track_id"]
        )
        self.assertEqual(
            exec_s001["scheduled_disposition"], "pending_human_session"
        )
        self.assertEqual(
            exec_s001["allowed_interactive_model_builder"],
            HUMAN_ALLOWED_INTERACTIVE_MODEL_BUILDER,
        )
        self.assertEqual(
            exec_s001["allowed_phenix_programs"],
            list(HUMAN_ALLOWED_PHENIX_PROGRAMS),
        )
        self.assertEqual(
            exec_s001["allowed_toolkit"],
            list(HUMAN_ALLOWED_TOOLKIT),
        )
        self.assertEqual(
            exec_s001["max_wall_clock_seconds"], HUMAN_MAX_WALL_CLOCK_SECONDS
        )
        self.assertEqual(
            exec_s001["max_refinement_cycles"], HUMAN_MAX_REFINEMENT_CYCLES
        )
        self.assertEqual(
            exec_s001["supported_artifact_carriers"],
            list(HUMAN_SUPPORTED_ARTIFACT_CARRIERS),
        )
        self.assertEqual(len(exec_s001["artifacts"]), 3)
        self.assertEqual(
            exec_s001["common_analysis_derivative_relpath"],
            "derivatives/common_analysis_derivative.mtz",
        )
        self.assertEqual(
            exec_s001["starting_model_relpath"],
            "models/starting_model.pdb",
        )
        self.assertEqual(
            exec_s001["artifacts"][2],
            {
                "role": "allowed_restraint",
                "restraint_id": "lig_001",
                "relpath": "restraints/lig_001.cif",
                "sha256": self.target_inputs["T001"]["allowed_restraints"][0][
                    "sha256"
                ],
                "byte_length": self.target_inputs["T001"][
                    "allowed_restraints"
                ][0]["byte_length"],
            },
        )
        for absent_exec_key in (
            "arm_id",
            "trajectory_id",
            "tier",
            "frozen_input_bundle_sha256",
            "refiner_id",
            "refiner_ids",
            "refiner_qualifications",
            "role",
            "participation_kind",
            "repeat_of",
            "chronology_index",
            "original_chronology_index",
            "packet_metadata",
            "private_packet_metadata",
            "readout_contract",
            "custodian_seal",
            "forbidden_pdb_accessions",
            "independent_identity_authority",
            "identity_authority",
            "expected_identity_authority_sha256",
            "identity_authority_source_sha256",
            "identity_authority_normalized_sha256",
            "identity_authority_private_source_json_text",
            "private_identity_authority_audit",
            "artifact_identity_screening",
            "derived_forbidden_identity_tokens",
            "derived_forbidden_pdb_accessions",
            "public_alias_bindings",
            "private_to_public_artifact_bindings",
        ):
            self.assertNotIn(absent_exec_key, exec_s001)

        # Three separate redaction obligations preserved (never collapsed into a single bool)
        for ob_name in (
            "standard_r_free_score_redaction",
            "r_sleep_score_and_holdout_redaction",
            "identifying_pdb_and_header_masking",
        ):
            self.assertIsInstance(exec_s001[ob_name], dict)
            self.assertIs(exec_s001[ob_name]["passed"], True)
            self.assertEqual(
                exec_s001["redaction_obligations"][ob_name], exec_s001[ob_name]
            )

        # Epistemic & result-free flags on executor_packet
        for false_flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "external_database_or_homolog_or_afdb_search_allowed",
            "computational_move_or_token_rules_imported_to_humans",
            "full_allocation_manifest_exposed",
            "repeat_linkage_exposed",
            "refiner_identity_or_qualification_exposed",
            "private_metadata_exposed",
            "structural_or_pretraining_anonymity_proven",
            "unseen_runtime_or_enclave_isolation_proven",
            "packet_supplied_blacklist_sufficient",
            "runtime_execution_events_fabricated",
            "session_started",
            "session_completed",
        ):
            self.assertIs(exec_s001[false_flag], False)
        self.assertEqual(exec_s001["registration_status"], REGISTRATION_STATUS)
        self.assertIsNone(exec_s001["selected_identifier"])

        # 2. Assessor packet projection invariants (#1583 arm-neutral schema/status/note & #1587 no private frozen digest)
        self.assertEqual(assessor_s001["schema"], HUMAN_ASSESSOR_PACKET_SCHEMA)
        self.assertEqual(
            assessor_s001["schema"], ASSESSOR_BLINDED_PACKET_SCHEMA
        )
        self.assertEqual(
            assessor_s001["schema"], "phenix_stage3_blinded_assessor_packet_v1"
        )
        self.assertEqual(
            assessor_s001["stage3_status"], ASSESSOR_PACKET_STAGE3_STATUS
        )
        self.assertEqual(
            assessor_s001["stage3_status"],
            "blinded_assessor_packet_projected_result_free",
        )
        self.assertEqual(
            assessor_s001["epistemic_limits_note"],
            ASSESSOR_PROJECTION_EPISTEMIC_LIMITS_NOTE,
        )
        self.assertRegex(
            assessor_s001["assessor_packet_id"], r"^assessor_pkt_[0-9a-f]{24}\Z"
        )
        self.assertRegex(
            assessor_s001["target_id"], r"^assessor_tgt_[0-9a-f]{24}\Z"
        )
        self.assertRegex(
            assessor_s001["track_id"], r"^assessor_trk_[0-9a-f]{24}\Z"
        )
        self.assertEqual(
            assessor_s001["target_id"], audit_s001["assessor_public_target_id"]
        )
        self.assertEqual(
            assessor_s001["track_id"], audit_s001["assessor_public_track_id"]
        )
        self.assertNotEqual(assessor_s001["target_id"], exec_s001["target_id"])
        self.assertNotEqual(assessor_s001["track_id"], exec_s001["track_id"])
        self.assertEqual(assessor_s001["artifacts"], exec_s001["artifacts"])
        self.assertEqual(
            assessor_s001["starting_model_sha256"],
            exec_s001["starting_model_sha256"],
        )
        self.assertEqual(
            assessor_s001["common_analysis_derivative_mtz_sha256"],
            exec_s001["common_analysis_derivative_mtz_sha256"],
        )
        self.assertEqual(
            assessor_s001["allowed_restraints_digest_sha256"],
            exec_s001["allowed_restraints_digest_sha256"],
        )
        for absent_assessor_key in (
            "arm_id",
            "tier",
            "frozen_input_bundle_sha256",
            "refiner_id",
            "refiner_ids",
            "refiner_qualifications",
            "session_id",
            "trajectory_id",
            "role",
            "participation_kind",
            "repeat_of",
            "chronology_index",
            "original_chronology_index",
            "scheduled_disposition",
            "allowed_interactive_model_builder",
            "allowed_phenix_programs",
            "allowed_toolkit",
            "max_wall_clock_seconds",
            "max_refinement_cycles",
            "external_database_or_homolog_or_afdb_search_allowed",
            "computational_move_or_token_rules_imported_to_humans",
            "packet_metadata",
            "private_packet_metadata",
            "readout_contract",
            "custodian_seal",
            "forbidden_pdb_accessions",
            "independent_identity_authority",
            "identity_authority",
            "expected_identity_authority_sha256",
            "identity_authority_source_sha256",
            "identity_authority_normalized_sha256",
            "identity_authority_private_source_json_text",
            "private_identity_authority_audit",
            "artifact_identity_screening",
            "derived_forbidden_identity_tokens",
            "derived_forbidden_pdb_accessions",
            "public_alias_bindings",
            "private_to_public_artifact_bindings",
        ):
            self.assertNotIn(absent_assessor_key, assessor_s001)

        # 3. Private session audit retains full provenance, private frozen_input_bundle_sha256,
        # independent identity authority carrier/normalized hashes & text, artifact screening receipt,
        # and barrier membership
        self.assertEqual(
            audit_s001["schema"], HUMAN_PRIVATE_SESSION_PACKET_AUDIT_SCHEMA
        )
        self.assertEqual(audit_s001["session_id"], "S001")
        self.assertEqual(audit_s001["refiner_id"], "R01")
        self.assertEqual(audit_s001["role"], "primary")
        self.assertIsNone(audit_s001["repeat_of"])
        self.assertEqual(
            audit_s001["frozen_input_bundle_sha256"],
            self.allocation_contract["verified_sessions"][0][
                "frozen_input_bundle_sha256"
            ],
        )
        self.assertEqual(
            audit_s001["identity_authority_source_carrier_kind"],
            "mapping_canonical_json_bytes",
        )
        self.assertEqual(
            audit_s001["identity_authority_source_sha256"],
            self.identity_authority_sha256,
        )
        self.assertEqual(
            audit_s001["identity_authority_normalized_sha256"],
            self.identity_authority_sha256,
        )
        self.assertEqual(
            audit_s001["identity_authority_private_source_json_text"],
            self.identity_authority_bytes.decode("utf-8"),
        )
        self.assertTrue(audit_s001["artifact_identity_screening"]["passed"])
        self.assertFalse(audit_s001["real_world_identity_or_anonymity_verified"])
        self.assertEqual(audit_s001["private_packet_metadata"], priv_meta)
        self.assertEqual(audit_s001["readout_contract"], readout_spec)
        self.assertTrue(audit_s001["in_all_comparative_lock_barrier"])
        self.assertIn(
            audit_s001["trajectory_id"],
            audit_s001["all_comparative_lock_barrier_trajectory_ids"],
        )

        # 4. Blinded repeat parity (S073 vs S001) without linkage, private frozen digest, or arm/human leak
        exec_s073 = s073_bundle["executor_packet"]
        assessor_s073 = s073_bundle["assessor_packet"]
        audit_s073 = s073_bundle["private_session_audit"]
        self.assertEqual(audit_s073["role"], "repeat")
        self.assertEqual(audit_s073["repeat_of"], "S001")
        self.assertEqual(
            audit_s073["frozen_input_bundle_sha256"],
            audit_s001["frozen_input_bundle_sha256"],
        )
        self.assertEqual(audit_s073["session_id"], "S073")
        self.assertEqual(
            exec_s073["session_id"], audit_s073["executor_public_session_id"]
        )
        self.assertNotEqual(exec_s073["session_id"], exec_s001["session_id"])
        self.assertNotEqual(exec_s073["target_id"], exec_s001["target_id"])
        self.assertNotEqual(exec_s073["track_id"], exec_s001["track_id"])
        self.assertNotEqual(
            assessor_s073["target_id"], assessor_s001["target_id"]
        )
        self.assertNotEqual(
            assessor_s073["track_id"], assessor_s001["track_id"]
        )
        self.assertEqual(exec_s073["artifacts"], exec_s001["artifacts"])
        self.assertEqual(
            exec_s073["starting_model_sha256"],
            exec_s001["starting_model_sha256"],
        )
        self.assertEqual(
            exec_s073["common_analysis_derivative_mtz_sha256"],
            exec_s001["common_analysis_derivative_mtz_sha256"],
        )
        self.assertEqual(
            exec_s073["allowed_restraints_digest_sha256"],
            exec_s001["allowed_restraints_digest_sha256"],
        )
        self.assertEqual(assessor_s073["artifacts"], assessor_s001["artifacts"])
        self.assertNotEqual(
            assessor_s073["assessor_packet_id"],
            assessor_s001["assessor_packet_id"],
        )
        self.assertNotEqual(
            assessor_s049 := s049_bundle["assessor_packet"]["assessor_packet_id"],
            assessor_s001["assessor_packet_id"],
        )
        self.assertNotEqual(assessor_s049, assessor_s073["assessor_packet_id"])

        private_frozen_sha_bytes = audit_s001[
            "frozen_input_bundle_sha256"
        ].encode("ascii")
        identity_source_sha_bytes = self.identity_authority_sha256.encode(
            "ascii"
        )
        exec_s001_bytes = canonical_json_bytes(exec_s001)
        exec_s073_bytes = canonical_json_bytes(exec_s073)
        assessor_s001_bytes = canonical_json_bytes(assessor_s001)
        assessor_s073_bytes = canonical_json_bytes(assessor_s073)
        for leaked_token in (
            b"T001",
            b"S001",
            b"S073",
            b"R01",
            b"R02",
            b"R03",
            b"clean_null",
            b"lig_t001",
            b"batch_2026_11_27",
            b"staged_submissions",
            b"1ABC",
            b"4HHB",
            b"2A01",
            b"syn_target_label_001",
            b"syn_crystallographer_panel_alpha",
            b"att_panel_01",
            b"frozen_input_bundle_sha256",
            private_frozen_sha_bytes,
            identity_source_sha_bytes,
        ):
            self.assertNotIn(leaked_token, exec_s001_bytes)
            self.assertNotIn(leaked_token, exec_s073_bytes)
            self.assertNotIn(leaked_token, assessor_s001_bytes)
            self.assertNotIn(leaked_token, assessor_s073_bytes)
        for arm_or_policy_marker in (
            b"human",
            b"u13",
            b"arm2",
            b"coot",
            b"phenix.xtriage",
            b"phenix.ready_set",
            b"phenix.refine",
            b"phenix.ligandfit",
            b"phenix.pdbtools",
            b"7200",
            b"toolkit",
            b"budget",
            b"max_wall_clock_seconds",
            b"max_refinement_cycles",
        ):
            self.assertNotIn(arm_or_policy_marker, assessor_s001_bytes.lower())
            self.assertNotIn(arm_or_policy_marker, assessor_s073_bytes.lower())

        # Canonical candidate_packet_artifacts positive build & replay in both projected and private forms (#1590, #1584)
        for cand_arts in (
            copy.deepcopy(exec_s001["artifacts"]),
            copy.deepcopy(audit_s001["original_private_artifacts"]),
        ):
            canonical_candidate_bundle = build_human_session_packet_projections(
                **self._t001_replay_kwargs(
                    "S001",
                    private_packet_metadata=priv_meta,
                    readout_contract=readout_spec,
                    candidate_packet_artifacts=cand_arts,
                )
            )
            self.assertEqual(canonical_candidate_bundle, s001_bundle)
            self.assertEqual(
                verify_human_session_packet_projections(
                    canonical_candidate_bundle,
                    **self._t001_replay_kwargs(
                        "S001",
                        private_packet_metadata=priv_meta,
                        readout_contract=readout_spec,
                    ),
                ),
                s001_bundle,
            )

        # 5. Full source replay succeeds on both mappings and raw JSON bytes
        for sid, bundle in (
            ("S001", s001_bundle),
            ("S049", s049_bundle),
            ("S073", s073_bundle),
        ):
            replayed_exec = verify_human_executor_packet_projection(
                canonical_json_bytes(bundle["executor_packet"]),
                **self._t001_replay_kwargs(
                    sid,
                    private_packet_metadata=priv_meta,
                    readout_contract=readout_spec,
                ),
            )
            self.assertEqual(replayed_exec, bundle["executor_packet"])

            replayed_assessor = verify_human_assessor_packet_projection(
                canonical_json_bytes(bundle["assessor_packet"]),
                **self._t001_replay_kwargs(
                    sid,
                    private_packet_metadata=priv_meta,
                    readout_contract=readout_spec,
                ),
            )
            self.assertEqual(replayed_assessor, bundle["assessor_packet"])

            replayed_bundle = verify_human_session_packet_projections(
                canonical_json_bytes(bundle),
                **self._t001_replay_kwargs(
                    sid,
                    private_packet_metadata=priv_meta,
                    readout_contract=readout_spec,
                ),
            )
            self.assertEqual(replayed_bundle, bundle)

    def test_rejects_another_target_and_another_session_rehashed_projections(
        self,
    ) -> None:
        s001_bundle = self._build_t001_session_bundle("S001")
        s049_bundle = self._build_t001_session_bundle("S049")
        s073_bundle = self._build_t001_session_bundle("S073")
        s002_bundle = build_human_session_packet_projections(
            **self._t002_replay_kwargs("S002")
        )

        # Positive controls with centralized replay kwargs before single-field mutations
        self.assertEqual(
            verify_human_executor_packet_projection(
                s001_bundle["executor_packet"],
                **self._t001_replay_kwargs("S001"),
            ),
            s001_bundle["executor_packet"],
        )
        self.assertEqual(
            verify_human_assessor_packet_projection(
                s001_bundle["assessor_packet"],
                **self._t001_replay_kwargs("S001"),
            ),
            s001_bundle["assessor_packet"],
        )
        self.assertEqual(
            verify_human_session_packet_projections(
                s073_bundle,
                **self._t001_replay_kwargs("S073"),
            ),
            s073_bundle,
        )

        # 1. Another-target (T002 / S002) projection replayed against S001 (T001)
        with self.assertRaisesRegex(ValueError, "session_id"):
            verify_human_executor_packet_projection(
                s002_bundle["executor_packet"],
                **self._t001_replay_kwargs("S001"),
            )

        rehashed_t002_exec_as_s001 = copy.deepcopy(s002_bundle["executor_packet"])
        rehashed_t002_exec_as_s001["session_id"] = s001_bundle[
            "executor_packet"
        ]["session_id"]
        rehashed_t002_exec_as_s001["executor_packet_id"] = s001_bundle[
            "executor_packet"
        ]["executor_packet_id"]
        rehashed_t002_exec_as_s001 = _rehash_executor_packet(
            rehashed_t002_exec_as_s001
        )
        with self.assertRaisesRegex(ValueError, "target_id"):
            verify_human_executor_packet_projection(
                rehashed_t002_exec_as_s001,
                **self._t001_replay_kwargs("S001"),
            )

        with self.assertRaisesRegex(ValueError, "target_id"):
            verify_human_assessor_packet_projection(
                s002_bundle["assessor_packet"],
                **self._t001_replay_kwargs("S001"),
            )

        # 2. Another-session swap on the SAME target T001 (S001 or S049 replayed as S073)
        for other_bundle in (s001_bundle, s049_bundle):
            with self.assertRaisesRegex(
                ValueError, "session_id|leaks forbidden identifier"
            ):
                verify_human_executor_packet_projection(
                    other_bundle["executor_packet"],
                    **self._t001_replay_kwargs("S073"),
                )
            with self.assertRaisesRegex(
                ValueError, "assessor_packet_id.*another-session"
            ):
                verify_human_assessor_packet_projection(
                    other_bundle["assessor_packet"],
                    **self._t001_replay_kwargs("S073"),
                )
            with self.assertRaisesRegex(ValueError, "session_id|assessor_packet_id"):
                verify_human_session_packet_projections(
                    {
                        "executor_packet": s073_bundle["executor_packet"],
                        "assessor_packet": other_bundle["assessor_packet"],
                        "private_session_audit": s073_bundle[
                            "private_session_audit"
                        ],
                    },
                    **self._t001_replay_kwargs("S073"),
                )

    def test_rejects_missing_or_changed_artifacts_and_parent_control_sleep_substitutions(
        self,
    ) -> None:
        s001_bundle = self._build_t001_session_bundle("S001")
        self.assertEqual(
            verify_human_executor_packet_projection(
                s001_bundle["executor_packet"],
                **self._t001_replay_kwargs("S001"),
            ),
            s001_bundle["executor_packet"],
        )
        self.assertEqual(
            verify_human_assessor_packet_projection(
                s001_bundle["assessor_packet"],
                **self._t001_replay_kwargs("S001"),
            ),
            s001_bundle["assessor_packet"],
        )

        # 1. Changed starting_model_bytes, derivative_bytes, or restraint CIF bytes
        with self.assertRaisesRegex(ValueError, "starting_model_sha256"):
            build_human_session_packet_projections(
                **self._t001_replay_kwargs(
                    "S001",
                    starting_model_bytes=self.target_inputs["T002"][
                        "starting_model_bytes"
                    ],
                )
            )

        with self.assertRaisesRegex(
            ValueError, "common_analysis_derivative_mtz_sha256|derivative"
        ):
            build_human_session_packet_projections(
                **self._t001_replay_kwargs(
                    "S001",
                    common_analysis_derivative_bytes=self.t002_deriv_mtz_bytes,
                )
            )

        with self.assertRaisesRegex(ValueError, "allowed_restraint"):
            build_human_session_packet_projections(
                **self._t001_replay_kwargs(
                    "S001",
                    allowed_restraint_bytes_by_id={},
                )
            )

        with self.assertRaisesRegex(ValueError, "allowed_restraint"):
            build_human_session_packet_projections(
                **self._t001_replay_kwargs(
                    "S001",
                    allowed_restraint_bytes_by_id={
                        "lig_t001": b"data_comp_lig_t001\n_chem_comp_atom.comp_id TAMPERED\n"
                    },
                )
            )

        # 2. Tampered artifact hash or relpath in rehashed executor_packet or assessor_packet (#1589)
        tampered_exec_art = copy.deepcopy(s001_bundle["executor_packet"])
        tampered_exec_art["artifacts"][2]["sha256"] = "a" * 64
        tampered_exec_art = _rehash_executor_packet(tampered_exec_art)
        with self.assertRaisesRegex(ValueError, "artifacts"):
            verify_human_executor_packet_projection(
                tampered_exec_art,
                **self._t001_replay_kwargs("S001"),
            )

        tampered_assessor_art = copy.deepcopy(s001_bundle["assessor_packet"])
        tampered_assessor_art["artifacts"][2]["relpath"] = (
            "restraints/unsealed_other.cif"
        )
        tampered_assessor_art = _rehash_assessor_packet(tampered_assessor_art)
        with self.assertRaisesRegex(ValueError, "artifacts"):
            verify_human_assessor_packet_projection(
                tampered_assessor_art,
                **self._t001_replay_kwargs("S001"),
            )

        # 3. Parent/control/sleep artifact substitution and non-canonical candidate_packet_artifacts order (#1590)
        reordered_valid_arts = [
            copy.deepcopy(s001_bundle["executor_packet"]["artifacts"][1]),
            copy.deepcopy(s001_bundle["executor_packet"]["artifacts"][0]),
            copy.deepcopy(s001_bundle["executor_packet"]["artifacts"][2]),
        ]
        with self.assertRaisesRegex(
            ValueError, "canonical artifact order"
        ):
            build_human_session_packet_projections(
                **self._t001_replay_kwargs(
                    "S001",
                    candidate_packet_artifacts=reordered_valid_arts,
                )
            )

        for forbidden_role in (
            "parent_mtz",
            "hygiene_matched_pre_rsleep_control",
            "sleep_hkls_inventory",
        ):
            bad_arts = copy.deepcopy(s001_bundle["executor_packet"]["artifacts"])
            bad_arts.append(
                {
                    "role": forbidden_role,
                    "relpath": f"forbidden/{forbidden_role}.dat",
                    "sha256": hashlib.sha256(b"FORBIDDEN").hexdigest(),
                    "byte_length": 9,
                }
            )
            with self.assertRaisesRegex(
                ValueError,
                "r_sleep_score_and_holdout_redaction|comparative packet allowlist",
            ):
                build_human_session_packet_projections(
                    **self._t001_replay_kwargs(
                        "S001",
                        candidate_packet_artifacts=bad_arts,
                    )
                )

        # Substituting parent_mtz_bytes or control MTZ bytes into derivative artifact bytes
        for forbidden_mtz_bytes in (
            self.t001_parent_mtz_bytes,
            self.t001_ctrl_mtz_bytes,
        ):
            with self.assertRaisesRegex(
                ValueError,
                "r_sleep_score_and_holdout_redaction|common_analysis_derivative|parent_mtz|control",
            ):
                build_human_session_packet_projections(
                    **self._t001_replay_kwargs(
                        "S001",
                        common_analysis_derivative_bytes=forbidden_mtz_bytes,
                    )
                )

    def test_rejects_nested_private_metadata_identifier_leaks_wrong_toolkit_empty_blacklist_and_forged_flags(
        self,
    ) -> None:
        s001_bundle = self._build_t001_session_bundle("S001")
        s073_bundle = self._build_t001_session_bundle("S073")
        self.assertEqual(
            verify_human_executor_packet_projection(
                s073_bundle["executor_packet"],
                **self._t001_replay_kwargs("S073"),
            ),
            s073_bundle["executor_packet"],
        )
        self.assertEqual(
            verify_human_assessor_packet_projection(
                s073_bundle["assessor_packet"],
                **self._t001_replay_kwargs("S073"),
            ),
            s073_bundle["assessor_packet"],
        )

        # 1. Missing or empty independent forbidden_pdb_accessions rejected
        for bad_forbidden in (None, (), []):
            with self.assertRaisesRegex(
                ValueError, "forbidden_pdb_accessions"
            ):
                build_human_session_packet_projections(
                    **self._t001_replay_kwargs(
                        "S001",
                        forbidden_pdb_accessions=bad_forbidden,
                    )
                )
            with self.assertRaisesRegex(
                ValueError, "forbidden_pdb_accessions"
            ):
                verify_human_executor_packet_projection(
                    s001_bundle["executor_packet"],
                    **self._t001_replay_kwargs(
                        "S001",
                        forbidden_pdb_accessions=bad_forbidden,
                    ),
                )
            with self.assertRaisesRegex(
                ValueError, "forbidden_pdb_accessions"
            ):
                verify_human_assessor_packet_projection(
                    s001_bundle["assessor_packet"],
                    **self._t001_replay_kwargs(
                        "S001",
                        forbidden_pdb_accessions=bad_forbidden,
                    ),
                )

        # 2. Self-reported blacklist or nested forbidden PDB accession / R_free / R_sleep in private_packet_metadata or readout_contract
        for bad_meta, expected_err in (
            (
                {"forbidden_pdb_accessions": ["1ABC"]},
                "self-reported blacklist",
            ),
            (
                {"nested": {"source_entry": "derived from 1abc crystal"}},
                "forbidden PDB accession '1ABC'",
            ),
            (
                {"nested": {"r_free_score": 0.24}},
                "standard_r_free_score_redaction",
            ),
            (
                {"nested": {"r_sleep_holdout": 0.27}},
                "r_sleep_score_and_holdout_redaction",
            ),
        ):
            with self.assertRaisesRegex(ValueError, expected_err):
                self._build_t001_session_bundle(
                    "S001", private_packet_metadata=bad_meta
                )
            with self.assertRaisesRegex(ValueError, expected_err):
                self._build_t001_session_bundle(
                    "S001", readout_contract=bad_meta
                )

        # 3. Leaked private/unblinded keys or tokens in executor_packet and assessor_packet (#1583, #1587)
        private_frozen_sha = s001_bundle["private_session_audit"][
            "frozen_input_bundle_sha256"
        ]
        for leaked_exec_key, leaked_val in (
            ("tier", 1),
            ("frozen_input_bundle_sha256", private_frozen_sha),
            ("refiner_id", "R01"),
            ("role", "primary"),
            ("repeat_of", "S001"),
            ("packet_metadata", {"secret": 1}),
            ("private_packet_metadata", {"secret": 1}),
            ("readout_contract", {"secret": 1}),
            ("forbidden_pdb_accessions", ["1ABC"]),
        ):
            bad_exec = copy.deepcopy(s073_bundle["executor_packet"])
            bad_exec[leaked_exec_key] = leaked_val
            bad_exec = _rehash_executor_packet(bad_exec)
            with self.assertRaisesRegex(
                ValueError, "leaks forbidden Custodian-private or unblinded field"
            ):
                verify_human_executor_packet_projection(
                    bad_exec,
                    **self._t001_replay_kwargs("S073"),
                )

        for leaked_assessor_key, leaked_val in (
            ("arm_id", "2"),
            ("tier", 1),
            ("frozen_input_bundle_sha256", private_frozen_sha),
            ("session_id", "S001"),
            ("trajectory_id", "traj_T001_arm2_S001"),
            ("refiner_id", "R01"),
            ("role", "primary"),
            ("repeat_of", "S001"),
            ("allowed_toolkit", list(HUMAN_ALLOWED_TOOLKIT)),
            ("max_wall_clock_seconds", 7200),
            ("max_refinement_cycles", 25),
            ("packet_metadata", {"secret": 1}),
        ):
            bad_assessor = copy.deepcopy(s001_bundle["assessor_packet"])
            bad_assessor[leaked_assessor_key] = leaked_val
            bad_assessor = _rehash_assessor_packet(bad_assessor)
            with self.assertRaisesRegex(
                ValueError,
                "leaks forbidden unblinded or toolkit/session/arm field",
            ):
                verify_human_assessor_packet_projection(
                    bad_assessor,
                    **self._t001_replay_kwargs("S001"),
                )

        # Reject human-identifying schema, stage3_status, or epistemic_limits_note on assessor_packet (#1583)
        for field_name, bad_val, err_pat in (
            (
                "schema",
                "phenix_stage3_human_assessor_blinded_packet_v1",
                "assessor_packet_doc.schema",
            ),
            (
                "stage3_status",
                "human_assessor_blinded_packet_projected_result_free",
                "assessor_packet_doc.stage3_status",
            ),
            (
                "epistemic_limits_note",
                HUMAN_PROJECTION_EPISTEMIC_LIMITS_NOTE,
                "assessor_packet_doc.epistemic_limits_note",
            ),
        ):
            bad_assessor_meta = copy.deepcopy(s001_bundle["assessor_packet"])
            bad_assessor_meta[field_name] = bad_val
            bad_assessor_meta = _rehash_assessor_packet(bad_assessor_meta)
            with self.assertRaisesRegex(ValueError, err_pat):
                verify_human_assessor_packet_projection(
                    bad_assessor_meta,
                    **self._t001_replay_kwargs("S001"),
                )

        # Embedded target_id, refiner_id, repeat_of, role, private frozen digest, or toolkit label inside allowed string fields
        for bad_relpath, expected_err in (
            ("models/T001_start.pdb", "leaks forbidden identifier.*'T001'"),
            ("models/R01_start.pdb", "leaks forbidden identifier.*'R01'"),
            ("models/S001_start.pdb", "leaks forbidden identifier.*'S001'"),
            ("models/repeat_start.pdb", "unblinded session role or repeat"),
            ("models/1ABC_start.pdb", "forbidden PDB accession '1ABC'"),
            (
                f"models/neutral_{private_frozen_sha}_start.pdb",
                "exposes forbidden private digest",
            ),
        ):
            bad_exec_str = copy.deepcopy(s073_bundle["executor_packet"])
            bad_exec_str["starting_model_relpath"] = bad_relpath
            bad_exec_str = _rehash_executor_packet(bad_exec_str)
            with self.assertRaisesRegex(ValueError, expected_err):
                verify_human_executor_packet_projection(
                    bad_exec_str,
                    **self._t001_replay_kwargs("S073"),
                )

        for bad_assessor_relpath, expected_err in (
            ("models/T001_start.pdb", "leaks forbidden identifier.*'T001'"),
            ("models/S073_start.pdb", "leaks forbidden identifier.*'S073'"),
            ("models/Coot_start.pdb", "leaks forbidden identifier.*'Coot'"),
            ("models/human_start.pdb", "leaks forbidden identifier.*'human'"),
            ("models/U13_start.pdb", "leaks forbidden identifier.*'u13'"),
            ("models/R01_start.pdb", "leaks forbidden identifier.*'R01'"),
            (
                f"models/neutral_{private_frozen_sha}_start.pdb",
                "exposes forbidden private digest",
            ),
        ):
            bad_assessor_str = copy.deepcopy(s073_bundle["assessor_packet"])
            bad_assessor_str["starting_model_relpath"] = bad_assessor_relpath
            bad_assessor_str = _rehash_assessor_packet(bad_assessor_str)
            with self.assertRaisesRegex(ValueError, expected_err):
                verify_human_assessor_packet_projection(
                    bad_assessor_str,
                    **self._t001_replay_kwargs("S073"),
                )

        # 4. Wrong toolkit or budget on rehashed executor_packet
        for tk_field, bad_tk_val, expected_err in (
            (
                "allowed_interactive_model_builder",
                "PyMOL",
                "allowed_interactive_model_builder",
            ),
            (
                "allowed_phenix_programs",
                ["phenix.refine", "phenix.molprobity", "phenix.elbow"],
                "allowed_phenix_programs",
            ),
            (
                "allowed_toolkit",
                ["Coot", "phenix.refine"],
                "allowed_toolkit",
            ),
            ("max_wall_clock_seconds", 3600, "max_wall_clock_seconds"),
            ("max_refinement_cycles", 50, "max_refinement_cycles"),
        ):
            bad_tk_exec = copy.deepcopy(s001_bundle["executor_packet"])
            bad_tk_exec[tk_field] = bad_tk_val
            bad_tk_exec = _rehash_executor_packet(bad_tk_exec)
            with self.assertRaisesRegex(ValueError, expected_err):
                verify_human_executor_packet_projection(
                    bad_tk_exec,
                    **self._t001_replay_kwargs("S001"),
                )

        # 5. Forged readiness, anonymity, enclave isolation, or fabricated runtime execution flags
        for forged_flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "external_database_or_homolog_or_afdb_search_allowed",
            "computational_move_or_token_rules_imported_to_humans",
            "structural_or_pretraining_anonymity_proven",
            "unseen_runtime_or_enclave_isolation_proven",
            "packet_supplied_blacklist_sufficient",
            "runtime_execution_events_fabricated",
            "session_started",
            "session_completed",
        ):
            bad_flag_exec = copy.deepcopy(s001_bundle["executor_packet"])
            bad_flag_exec[forged_flag] = True
            bad_flag_exec = _rehash_executor_packet(bad_flag_exec)
            with self.assertRaisesRegex(ValueError, forged_flag):
                verify_human_executor_packet_projection(
                    bad_flag_exec,
                    **self._t001_replay_kwargs("S001"),
                )

        for forged_assessor_flag in (
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "structural_or_pretraining_anonymity_proven",
            "unseen_runtime_or_enclave_isolation_proven",
            "packet_supplied_blacklist_sufficient",
            "runtime_execution_events_fabricated",
            "session_started",
            "session_completed",
        ):
            bad_flag_assessor = copy.deepcopy(s001_bundle["assessor_packet"])
            bad_flag_assessor[forged_assessor_flag] = True
            bad_flag_assessor = _rehash_assessor_packet(bad_flag_assessor)
            with self.assertRaisesRegex(ValueError, forged_assessor_flag):
                verify_human_assessor_packet_projection(
                    bad_flag_assessor,
                    **self._t001_replay_kwargs("S001"),
                )

        # Collapsing redaction_obligations into a single boolean rejected
        collapsed_exec = copy.deepcopy(s001_bundle["executor_packet"])
        collapsed_exec["redaction_obligations"] = True
        collapsed_exec = _rehash_executor_packet(collapsed_exec)
        with self.assertRaisesRegex(
            ValueError, "redaction_obligations must be a mapping"
        ):
            verify_human_executor_packet_projection(
                collapsed_exec,
                **self._t001_replay_kwargs("S001"),
            )

        # Tampered and rehashed private_session_audit rejected by verify_human_session_packet_projections
        tampered_bundle = copy.deepcopy(s001_bundle)
        tampered_bundle["private_session_audit"]["refiner_id"] = "R02"
        tampered_bundle["private_session_audit"] = _rehash_private_audit(
            tampered_bundle["private_session_audit"]
        )
        with self.assertRaisesRegex(
            ValueError, "does not match authoritative recomputed"
        ):
            verify_human_session_packet_projections(
                tampered_bundle,
                **self._t001_replay_kwargs("S001"),
            )

        # 6. Raw artifact byte inspection via audit_rsleep_comparative_packet rejects unmasked PDB HEADER or CIF _database_2 tag
        header_model_bytes = (
            b"HEADER    UNMASKED DEPOSITION HEADER\n"
            + self.target_inputs["T001"]["starting_model_bytes"]
        )
        bad_header_targets = copy.deepcopy(self.target_inputs)
        bad_header_targets["T001"]["starting_model_bytes"] = header_model_bytes
        bad_header_contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_bad_header_model",
            independent_authority=self.authority,
            target_inputs_by_id=bad_header_targets,
            refiner_qualifications=self.qualifications,
            forbidden_pdb_accessions=self.forbidden_accessions,
        )
        bad_header_seal = build_rsleep_custodian_seal(
            seal_id="seal_t001_bad_header",
            target_id="T001",
            custodian_id=self.custodian_id,
            seal_nonce="nonce_t001_bad_header",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.t001_parent_mtz_bytes,
            common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
            starting_model_bytes=header_model_bytes,
            comparative_schedule=bad_header_contract["schedules_by_target_id"]["T001"],
            allowed_restraints=bad_header_targets["T001"]["allowed_restraints"],
            allowed_restraint_bytes_by_id=bad_header_targets["T001"][
                "allowed_restraint_bytes_by_id"
            ],
            plan_receipt=self.t001_plan_receipt,
            transformation_manifest=self.t001_transformation_manifest,
        )
        with self.assertRaisesRegex(
            ValueError, "identifying_pdb_and_header_masking"
        ):
            build_human_session_packet_projections(
                **self._t001_replay_kwargs(
                    "S001",
                    allocation_contract=bad_header_contract,
                    target_inputs_by_id=bad_header_targets,
                    custodian_seal=bad_header_seal,
                )
            )

        # 7. Shared construction-time neutral assessor content screen (#1583 / Task 3414):
        # Source-rebuilt allocation + seal with clean neutral paths succeeds and replays,
        # whereas source-rebuilt model_relpath or restraint relpath/restraint_id containing
        # human/U13/Coot markers (with unchanged raw scientific bytes) is rejected by
        # build_human_session_packet_projections before any projection is returned.
        clean_rebuilt_targets = copy.deepcopy(self.target_inputs)
        clean_rebuilt_targets["T001"]["starting_model_relpath"] = (
            "inputs/neutral_model.pdb"
        )
        clean_rebuilt_targets["T001"]["allowed_restraints"][0]["relpath"] = (
            "restraints/neutral_lig.cif"
        )
        clean_rebuilt_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_clean_neutral_paths",
                independent_authority=self.authority,
                target_inputs_by_id=clean_rebuilt_targets,
                refiner_qualifications=self.qualifications,
                forbidden_pdb_accessions=self.forbidden_accessions,
            )
        )
        clean_rebuilt_seal = build_rsleep_custodian_seal(
            seal_id="seal_t001_clean_neutral_paths",
            target_id="T001",
            custodian_id=self.custodian_id,
            seal_nonce="nonce_t001_clean_neutral_paths",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.t001_parent_mtz_bytes,
            common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
            starting_model_bytes=clean_rebuilt_targets["T001"][
                "starting_model_bytes"
            ],
            comparative_schedule=clean_rebuilt_contract[
                "schedules_by_target_id"
            ]["T001"],
            allowed_restraints=clean_rebuilt_targets["T001"][
                "allowed_restraints"
            ],
            allowed_restraint_bytes_by_id=clean_rebuilt_targets["T001"][
                "allowed_restraint_bytes_by_id"
            ],
            plan_receipt=self.t001_plan_receipt,
            transformation_manifest=self.t001_transformation_manifest,
        )
        clean_rebuilt_bundle = build_human_session_packet_projections(
            **self._t001_replay_kwargs(
                "S001",
                allocation_contract=clean_rebuilt_contract,
                target_inputs_by_id=clean_rebuilt_targets,
                custodian_seal=clean_rebuilt_seal,
            )
        )
        self.assertEqual(
            verify_human_session_packet_projections(
                clean_rebuilt_bundle,
                **self._t001_replay_kwargs(
                    "S001",
                    allocation_contract=clean_rebuilt_contract,
                    target_inputs_by_id=clean_rebuilt_targets,
                    custodian_seal=clean_rebuilt_seal,
                ),
            ),
            clean_rebuilt_bundle,
        )

        for case_tag, model_relpath, restraint_id, restraint_relpath, expected_err in (
            (
                "human_model_path",
                "inputs/human_model.pdb",
                "lig_t001",
                "restraints/lig_t001.cif",
                "leaks forbidden identifier or label 'human'",
            ),
            (
                "u13_model_path",
                "inputs/u13_model.pdb",
                "lig_t001",
                "restraints/lig_t001.cif",
                "leaks forbidden identifier or label 'u13'",
            ),
            (
                "coot_model_path",
                "inputs/coot_model.pdb",
                "lig_t001",
                "restraints/lig_t001.cif",
                "leaks forbidden identifier or label 'Coot'",
            ),
            (
                "human_restraint_path",
                "inputs/neutral_model.pdb",
                "lig_t001",
                "restraints/human_lig.cif",
                "leaks forbidden identifier or label 'human'",
            ),
            (
                "u13_restraint_id",
                "inputs/neutral_model.pdb",
                "lig_u13",
                "restraints/neutral_lig.cif",
                "leaks forbidden identifier or label 'u13'",
            ),
        ):
            leaked_targets = copy.deepcopy(self.target_inputs)
            raw_cif_bytes = leaked_targets["T001"][
                "allowed_restraint_bytes_by_id"
            ]["lig_t001"]
            leaked_targets["T001"]["starting_model_relpath"] = model_relpath
            leaked_targets["T001"]["allowed_restraint_bytes_by_id"] = {
                restraint_id: raw_cif_bytes
            }
            leaked_targets["T001"]["allowed_restraints"] = [
                {
                    "restraint_id": restraint_id,
                    "relpath": restraint_relpath,
                    "sha256": hashlib.sha256(raw_cif_bytes).hexdigest(),
                    "byte_length": len(raw_cif_bytes),
                }
            ]
            leaked_contract = (
                build_private_human_allocation_and_schedule_contract(
                    contract_id=f"human_alloc_leaked_{case_tag}",
                    independent_authority=self.authority,
                    target_inputs_by_id=leaked_targets,
                    refiner_qualifications=self.qualifications,
                    forbidden_pdb_accessions=self.forbidden_accessions,
                )
            )
            leaked_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_t001_leaked_{case_tag}",
                target_id="T001",
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_t001_leaked_{case_tag}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.t001_parent_mtz_bytes,
                common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
                starting_model_bytes=leaked_targets["T001"][
                    "starting_model_bytes"
                ],
                comparative_schedule=leaked_contract["schedules_by_target_id"][
                    "T001"
                ],
                allowed_restraints=leaked_targets["T001"]["allowed_restraints"],
                allowed_restraint_bytes_by_id=leaked_targets["T001"][
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=self.t001_plan_receipt,
                transformation_manifest=self.t001_transformation_manifest,
            )
            with self.assertRaisesRegex(ValueError, expected_err):
                build_human_session_packet_projections(
                    **self._t001_replay_kwargs(
                        "S001",
                        allocation_contract=leaked_contract,
                        target_inputs_by_id=leaked_targets,
                        custodian_seal=leaked_seal,
                    )
                )

    def test_public_projection_apis_bind_identity_authority_and_reject_contaminated_artifact_bytes(
        self,
    ) -> None:
        # 1. Valid pretty-printed raw UTF-8 JSON identity authority with Unicode label
        # across primary (S001), overlap (S049), and repeat (S073) build -> full replay
        unicode_identity_auth = copy.deepcopy(self.identity_authority)
        unicode_identity_auth["targets"][0]["known_labels"] = [
            "Straße_T001",
            "syn_target_label_001",
        ]
        pretty_identity_bytes = json.dumps(
            unicode_identity_auth, ensure_ascii=False, indent=2
        ).encode("utf-8")
        pretty_identity_sha256 = hashlib.sha256(
            pretty_identity_bytes
        ).hexdigest()
        canonical_unicode_sha256 = canonical_json_sha256(
            unicode_identity_auth
        )
        self.assertNotEqual(pretty_identity_sha256, canonical_unicode_sha256)

        for sid in ("S001", "S049", "S073"):
            pretty_bundle = build_human_session_packet_projections(
                **self._t001_replay_kwargs(
                    sid,
                    independent_identity_authority=pretty_identity_bytes,
                    expected_identity_authority_sha256=pretty_identity_sha256,
                )
            )
            priv_audit = pretty_bundle["private_session_audit"]
            self.assertEqual(
                priv_audit["identity_authority_source_carrier_kind"],
                "raw_utf8_json_bytes",
            )
            self.assertEqual(
                priv_audit["identity_authority_source_sha256"],
                pretty_identity_sha256,
            )
            self.assertEqual(
                priv_audit["identity_authority_normalized_sha256"],
                canonical_unicode_sha256,
            )
            self.assertEqual(
                priv_audit["identity_authority_private_source_json_text"],
                pretty_identity_bytes.decode("utf-8"),
            )
            self.assertIn(
                "Straße_T001",
                priv_audit["private_identity_authority_audit"][
                    "derived_forbidden_identity_tokens"
                ],
            )
            self.assertTrue(
                priv_audit["artifact_identity_screening"]["passed"]
            )

            self.assertEqual(
                verify_human_executor_packet_projection(
                    pretty_bundle["executor_packet"],
                    **self._t001_replay_kwargs(
                        sid,
                        independent_identity_authority=pretty_identity_bytes,
                        expected_identity_authority_sha256=pretty_identity_sha256,
                    ),
                ),
                pretty_bundle["executor_packet"],
            )
            self.assertEqual(
                verify_human_assessor_packet_projection(
                    pretty_bundle["assessor_packet"],
                    **self._t001_replay_kwargs(
                        sid,
                        independent_identity_authority=pretty_identity_bytes,
                        expected_identity_authority_sha256=pretty_identity_sha256,
                    ),
                ),
                pretty_bundle["assessor_packet"],
            )
            self.assertEqual(
                verify_human_session_packet_projections(
                    pretty_bundle,
                    **self._t001_replay_kwargs(
                        sid,
                        independent_identity_authority=pretty_identity_bytes,
                        expected_identity_authority_sha256=pretty_identity_sha256,
                    ),
                ),
                pretty_bundle,
            )

        s001_bundle = self._build_t001_session_bundle("S001")

        # 2. Missing required keyword arguments fail closed with TypeError
        for missing_kw in (
            "independent_identity_authority",
            "expected_identity_authority_sha256",
        ):
            missing_kwargs = self._t001_replay_kwargs("S001")
            missing_kwargs.pop(missing_kw)
            with self.assertRaises(TypeError):
                build_human_session_packet_projections(**missing_kwargs)
            with self.assertRaises(TypeError):
                verify_human_executor_packet_projection(
                    s001_bundle["executor_packet"], **missing_kwargs
                )
            with self.assertRaises(TypeError):
                verify_human_assessor_packet_projection(
                    s001_bundle["assessor_packet"], **missing_kwargs
                )
            with self.assertRaises(TypeError):
                verify_human_session_packet_projections(
                    s001_bundle, **missing_kwargs
                )

        # 3. Null, empty, or wrong expected_identity_authority_sha256 (including normalized SHA against pretty bytes)
        for bad_pin in (None, "", "not-a-sha256", "0" * 64):
            with self.assertRaisesRegex(
                ValueError, "expected_identity_authority_sha256|identity_authority_source_sha256"
            ):
                build_human_session_packet_projections(
                    **self._t001_replay_kwargs(
                        "S001", expected_identity_authority_sha256=bad_pin
                    )
                )
            with self.assertRaisesRegex(
                ValueError, "expected_identity_authority_sha256|identity_authority_source_sha256"
            ):
                verify_human_executor_packet_projection(
                    s001_bundle["executor_packet"],
                    **self._t001_replay_kwargs(
                        "S001", expected_identity_authority_sha256=bad_pin
                    ),
                )
            with self.assertRaisesRegex(
                ValueError, "expected_identity_authority_sha256|identity_authority_source_sha256"
            ):
                verify_human_assessor_packet_projection(
                    s001_bundle["assessor_packet"],
                    **self._t001_replay_kwargs(
                        "S001", expected_identity_authority_sha256=bad_pin
                    ),
                )
            with self.assertRaisesRegex(
                ValueError, "expected_identity_authority_sha256|identity_authority_source_sha256"
            ):
                verify_human_session_packet_projections(
                    s001_bundle,
                    **self._t001_replay_kwargs(
                        "S001", expected_identity_authority_sha256=bad_pin
                    ),
                )

        with self.assertRaisesRegex(
            ValueError, "identity_authority_source_sha256"
        ):
            build_human_session_packet_projections(
                **self._t001_replay_kwargs(
                    "S001",
                    independent_identity_authority=pretty_identity_bytes,
                    expected_identity_authority_sha256=canonical_unicode_sha256,
                )
            )

        # 4. Null, empty, partial, or extra independent_identity_authority rejected
        for bad_auth, bad_auth_sha, expected_err in (
            (
                None,
                self.identity_authority_sha256,
                "independent_identity_authority",
            ),
            (
                b"",
                hashlib.sha256(b"").hexdigest(),
                "independent_identity_authority",
            ),
        ):
            with self.assertRaisesRegex(ValueError, expected_err):
                build_human_session_packet_projections(
                    **self._t001_replay_kwargs(
                        "S001",
                        independent_identity_authority=bad_auth,
                        expected_identity_authority_sha256=bad_auth_sha,
                    )
                )

        partial_t_auth = copy.deepcopy(self.identity_authority)
        partial_t_auth["targets"].pop()
        extra_t_auth = copy.deepcopy(self.identity_authority)
        extra_t_auth["targets"].append(
            {"target_id": "T049", "known_labels": ["lbl_49"], "pdb_accessions": []}
        )
        partial_r_auth = copy.deepcopy(self.identity_authority)
        partial_r_auth["refiners"].pop()
        extra_r_auth = copy.deepcopy(self.identity_authority)
        extra_r_auth["refiners"].append(
            {"refiner_id": "R04", "known_labels": ["ref_04"]}
        )
        for bad_cov_auth, expected_cov_err in (
            (partial_t_auth, "exact verified allocation target_id set"),
            (extra_t_auth, "exact verified allocation target_id set"),
            (partial_r_auth, "exact verified allocation refiner_id set"),
            (extra_r_auth, "exact verified allocation refiner_id set"),
        ):
            bad_cov_sha = canonical_json_sha256(bad_cov_auth)
            with self.assertRaisesRegex(ValueError, expected_cov_err):
                build_human_session_packet_projections(
                    **self._t001_replay_kwargs(
                        "S001",
                        independent_identity_authority=bad_cov_auth,
                        expected_identity_authority_sha256=bad_cov_sha,
                    )
                )

        # 5. Forged packet-supplied authority or leaked identity source digest on public packets rejected
        for forged_key, forged_val in (
            ("independent_identity_authority", self.identity_authority),
            ("identity_authority", self.identity_authority),
            (
                "expected_identity_authority_sha256",
                self.identity_authority_sha256,
            ),
            (
                "identity_authority_source_sha256",
                self.identity_authority_sha256,
            ),
            (
                "artifact_identity_screening",
                {"passed": True},
            ),
        ):
            forged_exec = copy.deepcopy(s001_bundle["executor_packet"])
            forged_exec[forged_key] = forged_val
            forged_exec = _rehash_executor_packet(forged_exec)
            with self.assertRaisesRegex(
                ValueError,
                "leaks forbidden Custodian-private or unblinded field",
            ):
                verify_human_executor_packet_projection(
                    forged_exec,
                    **self._t001_replay_kwargs("S001"),
                )

            forged_assessor = copy.deepcopy(s001_bundle["assessor_packet"])
            forged_assessor[forged_key] = forged_val
            forged_assessor = _rehash_assessor_packet(forged_assessor)
            with self.assertRaisesRegex(
                ValueError,
                "leaks forbidden unblinded or toolkit/session/arm field",
            ):
                verify_human_assessor_packet_projection(
                    forged_assessor,
                    **self._t001_replay_kwargs("S001"),
                )

        leaked_sha_exec = copy.deepcopy(s001_bundle["executor_packet"])
        leaked_sha_exec["starting_model_relpath"] = (
            f"models/{self.identity_authority_sha256}.pdb"
        )
        leaked_sha_exec = _rehash_executor_packet(leaked_sha_exec)
        with self.assertRaisesRegex(
            ValueError, "exposes forbidden private digest"
        ):
            verify_human_executor_packet_projection(
                leaked_sha_exec,
                **self._t001_replay_kwargs("S001"),
            )

        # 6. Tampered and rehashed private_session_audit identity authority pin/source rejected
        for audit_field, bad_audit_val in (
            ("identity_authority_source_sha256", "a" * 64),
            ("identity_authority_normalized_sha256", "b" * 64),
            ("identity_authority_private_source_json_text", "{}"),
        ):
            tampered_audit_bundle = copy.deepcopy(s001_bundle)
            tampered_audit_bundle["private_session_audit"][
                audit_field
            ] = bad_audit_val
            tampered_audit_bundle["private_session_audit"] = (
                _rehash_private_audit(
                    tampered_audit_bundle["private_session_audit"]
                )
            )
            with self.assertRaisesRegex(
                ValueError, "does not match authoritative recomputed"
            ):
                verify_human_session_packet_projections(
                    tampered_audit_bundle,
                    **self._t001_replay_kwargs("S001"),
                )

        # 7. Coherently rebound model, CIF, and decoded-MTZ known-identity and private-digest contamination
        # negatives that pass allocation and generic custody audit and reach artifact_identity_screening
        for model_case_tag, leaked_pdb_prefix, expected_model_tok in (
            (
                "target_label",
                b"REMARK 999 target=syn_target_label_001\n",
                "syn_target_label_001",
            ),
            (
                "unicode_casefold_label",
                b"REMARK 999 street=STRASSE_T001\n",
                "Straße_T001",
            ),
            (
                "attestation_id",
                b"REMARK 999 att=ATT_PANEL_01\n",
                "att_panel_01",
            ),
            (
                "private_source_digest",
                (
                    f"REMARK 999 trace=prefix_{pretty_identity_sha256.upper()}_suffix\n"
                ).encode("utf-8"),
                pretty_identity_sha256,
            ),
            (
                "private_normalized_digest",
                (
                    f"REMARK 999 trace=prefix_{canonical_unicode_sha256.upper()}_suffix\n"
                ).encode("utf-8"),
                canonical_unicode_sha256,
            ),
        ):
            bad_model_bytes = (
                leaked_pdb_prefix
                + self.target_inputs["T001"]["starting_model_bytes"]
            )
            rebound_model_targets = copy.deepcopy(self.target_inputs)
            rebound_model_targets["T001"]["starting_model_bytes"] = (
                bad_model_bytes
            )
            rebound_model_contract = (
                build_private_human_allocation_and_schedule_contract(
                    contract_id=f"human_alloc_bad_model_{model_case_tag}",
                    independent_authority=self.authority,
                    target_inputs_by_id=rebound_model_targets,
                    refiner_qualifications=self.qualifications,
                    forbidden_pdb_accessions=self.forbidden_accessions,
                )
            )
            rebound_model_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_t001_bad_model_{model_case_tag}",
                target_id="T001",
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_t001_bad_model_{model_case_tag}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.t001_parent_mtz_bytes,
                common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
                starting_model_bytes=bad_model_bytes,
                comparative_schedule=rebound_model_contract[
                    "schedules_by_target_id"
                ]["T001"],
                allowed_restraints=rebound_model_targets["T001"][
                    "allowed_restraints"
                ],
                allowed_restraint_bytes_by_id=rebound_model_targets["T001"][
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=self.t001_plan_receipt,
                transformation_manifest=self.t001_transformation_manifest,
            )
            expected_model_err_re = (
                rf"artifact_identity_screening violation in starting_model\[models/T001_starting_model\.pdb\] \(utf8_coordinate_text\): raw artifact text/metadata exposes forbidden identity token '{expected_model_tok}'"
            )
            rebound_model_kwargs = self._t001_replay_kwargs(
                "S001",
                allocation_contract=rebound_model_contract,
                target_inputs_by_id=rebound_model_targets,
                custodian_seal=rebound_model_seal,
                independent_identity_authority=pretty_identity_bytes,
                expected_identity_authority_sha256=pretty_identity_sha256,
            )
            with self.assertRaisesRegex(ValueError, expected_model_err_re):
                build_human_session_packet_projections(**rebound_model_kwargs)
            with self.assertRaisesRegex(ValueError, expected_model_err_re):
                verify_human_executor_packet_projection(
                    s001_bundle["executor_packet"], **rebound_model_kwargs
                )
            with self.assertRaisesRegex(ValueError, expected_model_err_re):
                verify_human_assessor_packet_projection(
                    s001_bundle["assessor_packet"], **rebound_model_kwargs
                )
            with self.assertRaisesRegex(ValueError, expected_model_err_re):
                verify_human_session_packet_projections(
                    s001_bundle, **rebound_model_kwargs
                )

        # Isolated Unicode casefold check on starting_model without 'T001' substring in label
        unicode_only_auth = copy.deepcopy(self.identity_authority)
        unicode_only_auth["targets"][0]["known_labels"] = [
            "Straße",
            "syn_target_label_001",
        ]
        unicode_only_sha = canonical_json_sha256(unicode_only_auth)
        strasse_model_bytes = (
            b"REMARK 999 street=STRASSE\n"
            + self.target_inputs["T001"]["starting_model_bytes"]
        )
        strasse_targets = copy.deepcopy(self.target_inputs)
        strasse_targets["T001"]["starting_model_bytes"] = strasse_model_bytes
        strasse_contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_bad_model_strasse",
            independent_authority=self.authority,
            target_inputs_by_id=strasse_targets,
            refiner_qualifications=self.qualifications,
            forbidden_pdb_accessions=self.forbidden_accessions,
        )
        strasse_seal = build_rsleep_custodian_seal(
            seal_id="seal_t001_bad_model_strasse",
            target_id="T001",
            custodian_id=self.custodian_id,
            seal_nonce="nonce_t001_bad_model_strasse",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.t001_parent_mtz_bytes,
            common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
            starting_model_bytes=strasse_model_bytes,
            comparative_schedule=strasse_contract["schedules_by_target_id"][
                "T001"
            ],
            allowed_restraints=strasse_targets["T001"]["allowed_restraints"],
            allowed_restraint_bytes_by_id=strasse_targets["T001"][
                "allowed_restraint_bytes_by_id"
            ],
            plan_receipt=self.t001_plan_receipt,
            transformation_manifest=self.t001_transformation_manifest,
        )
        with self.assertRaisesRegex(
            ValueError,
            r"artifact_identity_screening violation in starting_model\[models/T001_starting_model\.pdb\] \(utf8_coordinate_text\): raw artifact text/metadata exposes forbidden identity token 'Straße'",
        ):
            build_human_session_packet_projections(
                **self._t001_replay_kwargs(
                    "S001",
                    allocation_contract=strasse_contract,
                    target_inputs_by_id=strasse_targets,
                    custodian_seal=strasse_seal,
                    independent_identity_authority=unicode_only_auth,
                    expected_identity_authority_sha256=unicode_only_sha,
                )
            )

        # Coherently rebound CIF contamination negatives (including old contaminated data_comp_lig_t001,
        # Unicode STRASSE, and both private identity authority digests)
        for cif_case_tag, bad_cif_bytes, expected_cif_tok in (
            (
                "old_lig_t001_block",
                (
                    b"data_comp_lig_t001\n"
                    b"_chem_comp_atom.comp_id lig_t001\n"
                    b"_chem_comp_atom.atom_id C1\n"
                ),
                "T001",
            ),
            (
                "unicode_strasse_comment",
                (
                    b"# comment leaking STRASSE\n"
                    b"data_comp_neutral_lig_001\n"
                    b"_chem_comp_atom.comp_id L01\n"
                    b"_chem_comp_atom.atom_id C1\n"
                ),
                "Straße",
            ),
            (
                "private_source_digest_cif",
                (
                    f"# comment leaking prefix_{pretty_identity_sha256.upper()}_suffix\n"
                    "data_comp_neutral_lig_001\n"
                    "_chem_comp_atom.comp_id L01\n"
                    "_chem_comp_atom.atom_id C1\n"
                ).encode("utf-8"),
                pretty_identity_sha256,
            ),
            (
                "private_normalized_digest_cif",
                (
                    f"# comment leaking prefix_{canonical_unicode_sha256.upper()}_suffix\n"
                    "data_comp_neutral_lig_001\n"
                    "_chem_comp_atom.comp_id L01\n"
                    "_chem_comp_atom.atom_id C1\n"
                ).encode("utf-8"),
                canonical_unicode_sha256,
            ),
        ):
            rebound_cif_targets = copy.deepcopy(self.target_inputs)
            rebound_cif_targets["T001"]["allowed_restraint_bytes_by_id"] = {
                "lig_t001": bad_cif_bytes
            }
            rebound_cif_targets["T001"]["allowed_restraints"] = [
                {
                    "restraint_id": "lig_t001",
                    "relpath": "restraints/lig_t001.cif",
                    "sha256": hashlib.sha256(bad_cif_bytes).hexdigest(),
                    "byte_length": len(bad_cif_bytes),
                }
            ]
            rebound_cif_contract = (
                build_private_human_allocation_and_schedule_contract(
                    contract_id=f"human_alloc_bad_cif_{cif_case_tag}",
                    independent_authority=self.authority,
                    target_inputs_by_id=rebound_cif_targets,
                    refiner_qualifications=self.qualifications,
                    forbidden_pdb_accessions=self.forbidden_accessions,
                )
            )
            rebound_cif_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_t001_bad_cif_{cif_case_tag}",
                target_id="T001",
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_t001_bad_cif_{cif_case_tag}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.t001_parent_mtz_bytes,
                common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
                starting_model_bytes=rebound_cif_targets["T001"][
                    "starting_model_bytes"
                ],
                comparative_schedule=rebound_cif_contract[
                    "schedules_by_target_id"
                ]["T001"],
                allowed_restraints=rebound_cif_targets["T001"][
                    "allowed_restraints"
                ],
                allowed_restraint_bytes_by_id=rebound_cif_targets["T001"][
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=self.t001_plan_receipt,
                transformation_manifest=self.t001_transformation_manifest,
            )
            auth_for_cif = (
                pretty_identity_bytes
                if "private_" in cif_case_tag
                else unicode_only_auth
            )
            sha_for_cif = (
                pretty_identity_sha256
                if "private_" in cif_case_tag
                else unicode_only_sha
            )
            expected_cif_err_re = (
                rf"artifact_identity_screening violation in allowed_restraint\[lig_t001\] \(utf8_cif_text\): raw artifact text/metadata exposes forbidden identity token '{expected_cif_tok}'"
            )
            rebound_cif_kwargs = self._t001_replay_kwargs(
                "S001",
                allocation_contract=rebound_cif_contract,
                target_inputs_by_id=rebound_cif_targets,
                custodian_seal=rebound_cif_seal,
                independent_identity_authority=auth_for_cif,
                expected_identity_authority_sha256=sha_for_cif,
            )
            with self.assertRaisesRegex(ValueError, expected_cif_err_re):
                build_human_session_packet_projections(**rebound_cif_kwargs)
            with self.assertRaisesRegex(ValueError, expected_cif_err_re):
                verify_human_executor_packet_projection(
                    s001_bundle["executor_packet"], **rebound_cif_kwargs
                )
            with self.assertRaisesRegex(ValueError, expected_cif_err_re):
                verify_human_assessor_packet_projection(
                    s001_bundle["assessor_packet"], **rebound_cif_kwargs
                )
            with self.assertRaisesRegex(ValueError, expected_cif_err_re):
                verify_human_session_packet_projections(
                    s001_bundle, **rebound_cif_kwargs
                )

        # Coherently rebound MTZ contamination negatives (old TITLE synthetic_neutral_fixture_t001,
        # decoded-only TITLE R'0'3suffix, and decoded-only split-quoted private identity digests)
        for (
            mtz_case_tag,
            bad_mtz_title,
            expected_mtz_carrier_re,
            expected_mtz_tok,
        ) in (
            (
                "old_t001_title",
                "TITLE synthetic_neutral_fixture_t001",
                r"mtz_header_card\[1\]",
                "T001",
            ),
            (
                "decoded_only_r03_title",
                "TITLE R'0'3suffix",
                r"mtz_header_decoded_token\[1\]",
                "R03",
            ),
            (
                "decoded_only_private_source_digest_title",
                f"TITLE '{pretty_identity_sha256[:8].upper()}'{pretty_identity_sha256[8:]}",
                r"mtz_header_decoded_token\[1\]",
                pretty_identity_sha256,
            ),
            (
                "decoded_only_private_normalized_digest_title",
                f"TITLE '{canonical_unicode_sha256[:8].upper()}'{canonical_unicode_sha256[8:]}",
                r"mtz_header_decoded_token\[1\]",
                canonical_unicode_sha256,
            ),
        ):
            bad_parent_mtz = build_complete_gemmi_mtz_bytes(
                work_rows=1040,
                free_rows=60,
                nan_f_padding_rows=2,
                nonpositive_sigf_padding_rows=2,
                include_ancillary_columns=True,
                cell_params=(40.0, 50.0, 60.0, 90.0, 90.0, 90.0),
                title_card=bad_mtz_title,
            )
            bad_mtz_bundle = transform_rsleep_mtz_derivative(
                bad_parent_mtz,
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values=[1, 0],
                free_value=0,
                synthetic_fixture=True,
            )
            bad_deriv_mtz = bad_mtz_bundle["common_analysis_derivative_bytes"]
            bad_ctrl_mtz = bad_mtz_bundle[
                "hygiene_matched_pre_rsleep_control_bytes"
            ]
            rebound_mtz_targets = copy.deepcopy(self.target_inputs)
            rebound_mtz_targets["T001"]["common_analysis_derivative_bytes"] = (
                bad_deriv_mtz
            )
            rebound_mtz_contract = (
                build_private_human_allocation_and_schedule_contract(
                    contract_id=f"human_alloc_bad_mtz_{mtz_case_tag}",
                    independent_authority=self.authority,
                    target_inputs_by_id=rebound_mtz_targets,
                    refiner_qualifications=self.qualifications,
                    forbidden_pdb_accessions=self.forbidden_accessions,
                )
            )
            rebound_mtz_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_t001_bad_mtz_{mtz_case_tag}",
                target_id="T001",
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_t001_bad_mtz_{mtz_case_tag}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=bad_parent_mtz,
                common_analysis_derivative_bytes=bad_deriv_mtz,
                hygiene_matched_pre_rsleep_control_bytes=bad_ctrl_mtz,
                starting_model_bytes=rebound_mtz_targets["T001"][
                    "starting_model_bytes"
                ],
                comparative_schedule=rebound_mtz_contract[
                    "schedules_by_target_id"
                ]["T001"],
                allowed_restraints=rebound_mtz_targets["T001"][
                    "allowed_restraints"
                ],
                allowed_restraint_bytes_by_id=rebound_mtz_targets["T001"][
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=bad_mtz_bundle["plan_receipt"],
                transformation_manifest=bad_mtz_bundle[
                    "transformation_manifest"
                ],
            )
            expected_mtz_err_re = (
                rf"artifact_identity_screening violation in common_analysis_derivative\[derivatives/T001_common_analysis\.mtz\] \({expected_mtz_carrier_re}\): raw artifact text/metadata exposes forbidden identity token '{expected_mtz_tok}'"
            )
            rebound_mtz_kwargs = self._t001_replay_kwargs(
                "S001",
                allocation_contract=rebound_mtz_contract,
                target_inputs_by_id=rebound_mtz_targets,
                custodian_seal=rebound_mtz_seal,
                parent_mtz_bytes=bad_parent_mtz,
                hygiene_matched_pre_rsleep_control_bytes=bad_ctrl_mtz,
                plan_receipt=bad_mtz_bundle["plan_receipt"],
                transformation_manifest=bad_mtz_bundle[
                    "transformation_manifest"
                ],
                independent_identity_authority=pretty_identity_bytes,
                expected_identity_authority_sha256=pretty_identity_sha256,
            )
            with self.assertRaisesRegex(ValueError, expected_mtz_err_re):
                build_human_session_packet_projections(**rebound_mtz_kwargs)
            with self.assertRaisesRegex(ValueError, expected_mtz_err_re):
                verify_human_executor_packet_projection(
                    s001_bundle["executor_packet"], **rebound_mtz_kwargs
                )
            with self.assertRaisesRegex(ValueError, expected_mtz_err_re):
                verify_human_assessor_packet_projection(
                    s001_bundle["assessor_packet"], **rebound_mtz_kwargs
                )
            with self.assertRaisesRegex(ValueError, expected_mtz_err_re):
                verify_human_session_packet_projections(
                    s001_bundle, **rebound_mtz_kwargs
                )

    def _rebind_s001_bundle_for_target_state(
        self,
        **replay_kwargs: Any,
    ) -> dict[str, Any]:
        """Build an authoritative session projection bundle from complete replay_kwargs while suppressing only _find_artifact_allocation_or_toolkit_disclosure during fixture construction."""
        with unittest.mock.patch(
            "phenix_stage3_human_packets._find_artifact_allocation_or_toolkit_disclosure",
            return_value=None,
        ):
            return build_human_session_packet_projections(**replay_kwargs)

    def test_rebound_artifact_arm_toolkit_and_role_disclosures_rejected_across_public_projections(
        self,
    ) -> None:
        # 1. Exact #1583 recurrence ("REMARK 900 arm_id=2 human Coot") and isolated arm,
        # toolkit/human/U13, and role/participation disclosures in coherently rebound PDB starting models
        for (
            pdb_case_tag,
            leaked_pdb_line,
            expected_category,
            expected_marker,
        ) in (
            (
                "exact_issue_1583_remark",
                b"REMARK 900 arm_id=2 human Coot\n",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                "arm_id_eq_2",
                b"REMARK 900 arm_id=2\n",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                "arm_colon_2",
                b"REMARK 900 arm:2\n",
                "comparative_arm_assignment",
                "arm:2",
            ),
            (
                "arm_underscore_2",
                b"REMARK 900 arm_2\n",
                "comparative_arm_assignment",
                "arm_2",
            ),
            (
                "arm_space_2",
                b"REMARK 900 arm 2\n",
                "comparative_arm_assignment",
                "arm 2",
            ),
            (
                "arm_eq_1a",
                b"REMARK 900 arm=1a\n",
                "comparative_arm_assignment",
                "arm=1a",
            ),
            (
                "arm3_compact",
                b"REMARK 900 arm3\n",
                "comparative_arm_assignment",
                "arm3",
            ),
            (
                "human_token",
                b"REMARK 900 human\n",
                "toolkit_or_human_arm_marker",
                "human",
            ),
            (
                "u13_token",
                b"REMARK 900 U13\n",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                "coot_token",
                b"REMARK 900 Coot\n",
                "toolkit_or_human_arm_marker",
                "Coot",
            ),
            (
                "phenix_refine_token",
                b"REMARK 900 phenix.refine\n",
                "toolkit_or_human_arm_marker",
                "phenix.refine",
            ),
            (
                "phenix_ligandfit_token",
                b"REMARK 900 phenix.ligandfit\n",
                "toolkit_or_human_arm_marker",
                "phenix.ligandfit",
            ),
            (
                "pending_human_session_token",
                b"REMARK 900 pending_human_session\n",
                "toolkit_or_human_arm_marker",
                "pending_human_session",
            ),
            (
                "role_eq_primary",
                b"REMARK 900 role=primary\n",
                "role_or_participation_assignment",
                "role=primary",
            ),
            (
                "role_colon_overlap",
                b"REMARK 900 role:overlap\n",
                "role_or_participation_assignment",
                "role:overlap",
            ),
            (
                "role_eq_repeat",
                b"REMARK 900 role=repeat\n",
                "role_or_participation_assignment",
                "role=repeat",
            ),
            (
                "participation_kind_eq_overlap",
                b"REMARK 900 participation_kind=overlap\n",
                "role_or_participation_assignment",
                "participation_kind=overlap",
            ),
            (
                "primary_owner_token",
                b"REMARK 900 primary_owner\n",
                "role_or_participation_assignment",
                "primary_owner",
            ),
            (
                "overlap_participant_token",
                b"REMARK 900 overlap_participant\n",
                "role_or_participation_assignment",
                "overlap_participant",
            ),
            (
                "blinded_repeat_token",
                b"REMARK 900 blinded_repeat\n",
                "role_or_participation_assignment",
                "blinded_repeat",
            ),
            (
                "repeat_of_assignment",
                b"REMARK 900 repeat_of=primary\n",
                "role_or_participation_assignment",
                "repeat_of=primary",
            ),
            (
                "json_quoted_arm_id_str_2",
                b'REMARK 900 {"arm_id": "2"}\n',
                "comparative_arm_assignment",
                'arm_id": "2',
            ),
            (
                "json_single_quoted_arm_id_int_2",
                b"REMARK 900 {'arm_id': 2}\n",
                "comparative_arm_assignment",
                "arm_id': 2",
            ),
            (
                "json_quoted_arm_1a",
                b'REMARK 900 {"arm": "1a"}\n',
                "comparative_arm_assignment",
                'arm": "1a',
            ),
            (
                "json_quoted_role_primary",
                b'REMARK 900 {"role": "primary"}\n',
                "role_or_participation_assignment",
                'role": "primary',
            ),
            (
                "json_single_quoted_role_overlap",
                b"REMARK 900 {'role': 'overlap'}\n",
                "role_or_participation_assignment",
                "role': 'overlap",
            ),
            (
                "json_quoted_participation_kind_overlap",
                b'REMARK 900 {"participation_kind": "overlap"}\n',
                "role_or_participation_assignment",
                'participation_kind": "overlap',
            ),
            (
                "json_quoted_repeat_of_primary",
                b'REMARK 900 {"repeat_of": "primary"}\n',
                "role_or_participation_assignment",
                'repeat_of": "primary',
            ),
            (
                "het_descriptive_text_coot",
                b"HET    U13  A   2      10     BUILT WITH COOT\n",
                "toolkit_or_human_arm_marker",
                "COOT",
            ),
            (
                "hetnam_descriptive_text_u13_panel",
                b"HETNAM     U13 BUILT FOR U13 PANEL\n",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                "hetsyn_descriptive_text_human",
                b"HETSYN     U13 HUMAN REFINED LIGAND\n",
                "toolkit_or_human_arm_marker",
                "HUMAN",
            ),
            (
                "formul_trailing_arm2",
                b"FORMUL   2  U13    C10 H15 N2 O3 arm_id=2\n",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                "seqres_trailing_role_primary",
                b"SEQRES   1 A    4  ALA GLY U13 LEU role=primary\n",
                "role_or_participation_assignment",
                "role=primary",
            ),
            (
                "ter_trailing_arm2",
                b"TER      10      U13 A   2 arm_id=2\n",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
        ):
            bad_model_bytes = (
                leaked_pdb_line
                + self.target_inputs["T001"]["starting_model_bytes"]
            )
            rebound_targets = copy.deepcopy(self.target_inputs)
            rebound_targets["T001"]["starting_model_bytes"] = bad_model_bytes
            rebound_contract = (
                build_private_human_allocation_and_schedule_contract(
                    contract_id=f"human_alloc_role_pdb_{pdb_case_tag}",
                    independent_authority=self.authority,
                    target_inputs_by_id=rebound_targets,
                    refiner_qualifications=self.qualifications,
                    forbidden_pdb_accessions=self.forbidden_accessions,
                )
            )
            rebound_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_t001_role_pdb_{pdb_case_tag}",
                target_id="T001",
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_t001_role_pdb_{pdb_case_tag}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.t001_parent_mtz_bytes,
                common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
                starting_model_bytes=bad_model_bytes,
                comparative_schedule=rebound_contract["schedules_by_target_id"][
                    "T001"
                ],
                allowed_restraints=rebound_targets["T001"]["allowed_restraints"],
                allowed_restraint_bytes_by_id=rebound_targets["T001"][
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=self.t001_plan_receipt,
                transformation_manifest=self.t001_transformation_manifest,
            )
            expected_err_re = (
                rf"artifact_identity_screening violation in starting_model\[models/T001_starting_model\.pdb\] "
                rf"\(pdb_descriptive_line\[1\]\): delivered artifact descriptive metadata exposes "
                rf"forbidden {re.escape(expected_category)} marker {re.escape(repr(expected_marker))}"
            )
            rebound_kwargs = self._t001_replay_kwargs(
                "S001",
                allocation_contract=rebound_contract,
                target_inputs_by_id=rebound_targets,
                custodian_seal=rebound_seal,
            )
            rebound_pdb_bundle = self._rebind_s001_bundle_for_target_state(
                **rebound_kwargs
            )
            with self.assertRaisesRegex(ValueError, expected_err_re):
                build_human_session_packet_projections(**rebound_kwargs)
            with self.assertRaisesRegex(ValueError, expected_err_re):
                verify_human_executor_packet_projection(
                    rebound_pdb_bundle["executor_packet"], **rebound_kwargs
                )
            with self.assertRaisesRegex(ValueError, expected_err_re):
                verify_human_assessor_packet_projection(
                    rebound_pdb_bundle["assessor_packet"], **rebound_kwargs
                )
            with self.assertRaisesRegex(ValueError, expected_err_re):
                verify_human_session_packet_projections(
                    rebound_pdb_bundle, **rebound_kwargs
                )

        # 2. Coherently rebound CIF starting_model (including comment-leading multiline/loop CIF)
        # and allowed_restraint CIF disclosures
        base_mmcif_model = (
            b"data_model_neutral\n"
            b"loop_\n"
            b"_atom_site.group_PDB\n"
            b"_atom_site.id\n"
            b"_atom_site.type_symbol\n"
            b"_atom_site.label_atom_id\n"
            b"_atom_site.label_comp_id\n"
            b"_atom_site.label_asym_id\n"
            b"_atom_site.label_seq_id\n"
            b"_atom_site.Cartn_x\n"
            b"_atom_site.Cartn_y\n"
            b"_atom_site.Cartn_z\n"
            b"_atom_site.occupancy\n"
            b"_atom_site.B_iso_or_equiv\n"
            b"ATOM 1 U U13 ALA A 2 11.104 13.207 10.000 1.00 20.00\n"
        )
        for (
            cif_model_tag,
            model_relpath,
            bad_mmcif_bytes,
            expected_carrier_re,
            expected_cat,
            expected_mkr,
        ) in (
            (
                "mmcif_comment_arm2",
                "models/T001_starting_model.cif",
                b"# header comment arm_id=2\n" + base_mmcif_model,
                r"cif_comment_line\[1\]",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                "mmcif_comment_json_quoted_arm2",
                "models/T001_starting_model.cif",
                b'# header comment {"arm_id": "2"}\n' + base_mmcif_model,
                r"cif_comment_line\[1\]",
                "comparative_arm_assignment",
                'arm_id": "2',
            ),
            (
                "mmcif_tag_coot",
                "models/T001_starting_model.cif",
                base_mmcif_model + b"_software.name 'Coot'\n",
                r"cif_tag_value\[_software\.name\]",
                "toolkit_or_human_arm_marker",
                "Coot",
            ),
            (
                "mmcif_tag_role_primary",
                "models/T001_starting_model.cif",
                base_mmcif_model + b"_audit.role primary\n",
                r"cif_tag_value\[_audit\.role\]",
                "role_or_participation_assignment",
                "role=primary",
            ),
            (
                "comment_leading_multiline_arm2",
                "models/T001_starting_model.cif",
                b"# neutral leading comment\n"
                + base_mmcif_model
                + b"_audit.arm_id\n2\n",
                r"cif_tag_value\[_audit\.arm_id\]",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                "comment_leading_multiline_role_primary",
                "models/T001_starting_model.cif",
                b"# neutral leading comment\n"
                + base_mmcif_model
                + b"_audit.role\nprimary\n",
                r"cif_tag_value\[_audit\.role\]",
                "role_or_participation_assignment",
                "role=primary",
            ),
            (
                "comment_leading_loop_arm2",
                "models/T001_starting_model.cif",
                b"# neutral leading comment\n"
                + base_mmcif_model
                + b"loop_\n_audit.arm_id\n2\n",
                r"cif_loop_value\[_audit\.arm_id\]",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                "mmcif_atom_site_pdbx_toolkit_u13",
                "models/T001_starting_model.cif",
                base_mmcif_model + b"_atom_site.pdbx_toolkit U13\n",
                r"cif_tag_value\[_atom_site\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                "mmcif_cell_pdbx_toolkit_u13",
                "models/T001_starting_model.cif",
                base_mmcif_model + b"_cell.pdbx_toolkit U13\n",
                r"cif_tag_value\[_cell\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                "mmcif_nonpoly_scheme_pdbx_toolkit_u13",
                "models/T001_starting_model.cif",
                base_mmcif_model + b"_pdbx_nonpoly_scheme.pdbx_toolkit U13\n",
                r"cif_tag_value\[_pdbx_nonpoly_scheme\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                "mmcif_poly_seq_scheme_pdbx_toolkit_u13",
                "models/T001_starting_model.cif",
                base_mmcif_model + b"_pdbx_poly_seq_scheme.pdbx_toolkit U13\n",
                r"cif_tag_value\[_pdbx_poly_seq_scheme\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
        ):
            rebound_mmcif_targets = copy.deepcopy(self.target_inputs)
            rebound_mmcif_targets["T001"]["starting_model_relpath"] = (
                model_relpath
            )
            rebound_mmcif_targets["T001"]["starting_model_bytes"] = (
                bad_mmcif_bytes
            )
            rebound_mmcif_contract = (
                build_private_human_allocation_and_schedule_contract(
                    contract_id=f"human_alloc_mmcif_{cif_model_tag}",
                    independent_authority=self.authority,
                    target_inputs_by_id=rebound_mmcif_targets,
                    refiner_qualifications=self.qualifications,
                    forbidden_pdb_accessions=self.forbidden_accessions,
                )
            )
            rebound_mmcif_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_t001_mmcif_{cif_model_tag}",
                target_id="T001",
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_t001_mmcif_{cif_model_tag}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.t001_parent_mtz_bytes,
                common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
                starting_model_bytes=bad_mmcif_bytes,
                comparative_schedule=rebound_mmcif_contract[
                    "schedules_by_target_id"
                ]["T001"],
                allowed_restraints=rebound_mmcif_targets["T001"][
                    "allowed_restraints"
                ],
                allowed_restraint_bytes_by_id=rebound_mmcif_targets["T001"][
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=self.t001_plan_receipt,
                transformation_manifest=self.t001_transformation_manifest,
            )
            expected_mmcif_err_re = (
                rf"artifact_identity_screening violation in starting_model\[{re.escape(model_relpath)}\] "
                rf"\({expected_carrier_re}\): delivered artifact descriptive metadata exposes "
                rf"forbidden {re.escape(expected_cat)} marker {re.escape(repr(expected_mkr))}"
            )
            rebound_mmcif_kwargs = self._t001_replay_kwargs(
                "S001",
                allocation_contract=rebound_mmcif_contract,
                target_inputs_by_id=rebound_mmcif_targets,
                custodian_seal=rebound_mmcif_seal,
            )
            rebound_mmcif_bundle = self._rebind_s001_bundle_for_target_state(
                **rebound_mmcif_kwargs
            )
            with self.assertRaisesRegex(ValueError, expected_mmcif_err_re):
                build_human_session_packet_projections(**rebound_mmcif_kwargs)
            with self.assertRaisesRegex(ValueError, expected_mmcif_err_re):
                verify_human_executor_packet_projection(
                    rebound_mmcif_bundle["executor_packet"],
                    **rebound_mmcif_kwargs,
                )
            with self.assertRaisesRegex(ValueError, expected_mmcif_err_re):
                verify_human_assessor_packet_projection(
                    rebound_mmcif_bundle["assessor_packet"],
                    **rebound_mmcif_kwargs,
                )
            with self.assertRaisesRegex(ValueError, expected_mmcif_err_re):
                verify_human_session_packet_projections(
                    rebound_mmcif_bundle, **rebound_mmcif_kwargs
                )

        for (
            rest_case_tag,
            bad_rest_bytes,
            expected_rest_carrier_re,
            expected_rest_cat,
            expected_rest_mkr,
        ) in (
            (
                "restraint_comment_human",
                b"# generated for human U13\n"
                + self.target_inputs["T001"]["allowed_restraint_bytes_by_id"][
                    "lig_t001"
                ],
                r"cif_comment_line\[1\]",
                "toolkit_or_human_arm_marker",
                "human",
            ),
            (
                "restraint_block_arm2",
                b"data_comp_arm_2\n_chem_comp_atom.comp_id L01\n_chem_comp_atom.atom_id C1\n",
                r"cif_data_block_header\[comp_arm_2\]",
                "comparative_arm_assignment",
                "arm_2",
            ),
            (
                "restraint_value_phenix_ready_set",
                self.target_inputs["T001"]["allowed_restraint_bytes_by_id"][
                    "lig_t001"
                ]
                + b"_chem_comp.pdbx_synonyms 'phenix.ready_set'\n",
                r"cif_tag_value\[_chem_comp\.pdbx_synonyms\]",
                "toolkit_or_human_arm_marker",
                "phenix.ready_set",
            ),
            (
                "restraint_value_blinded_repeat",
                self.target_inputs["T001"]["allowed_restraint_bytes_by_id"][
                    "lig_t001"
                ]
                + b"_chem_comp.details 'blinded_repeat'\n",
                r"cif_tag_value\[_chem_comp\.details\]",
                "role_or_participation_assignment",
                "blinded_repeat",
            ),
            (
                "restraint_descriptive_name_u13",
                self.target_inputs["T001"]["allowed_restraint_bytes_by_id"][
                    "lig_t001"
                ]
                + b"_chem_comp.name 'U13'\n",
                r"cif_tag_value\[_chem_comp\.name\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                "restraint_descriptive_loop_details_u13",
                b"data_comp_neutral_lig_001\n"
                b"loop_\n"
                b"_chem_comp.id\n"
                b"_chem_comp.details\n"
                b"U13 'U13'\n",
                r"cif_loop_value\[_chem_comp\.details\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                "restraint_scalar_chem_comp_atom_pdbx_toolkit_u13",
                self.target_inputs["T001"]["allowed_restraint_bytes_by_id"][
                    "lig_t001"
                ]
                + b"_chem_comp_atom.pdbx_toolkit U13\n",
                r"cif_tag_value\[_chem_comp_atom\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                "restraint_loop_chem_comp_atom_pdbx_toolkit_u13",
                b"data_comp_neutral_lig_001\n"
                b"loop_\n"
                b"_chem_comp_atom.comp_id\n"
                b"_chem_comp_atom.atom_id\n"
                b"_chem_comp_atom.pdbx_toolkit\n"
                b"U13 U13 U13\n",
                r"cif_loop_value\[_chem_comp_atom\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
        ):
            rebound_rest_targets = copy.deepcopy(self.target_inputs)
            rebound_rest_targets["T001"]["allowed_restraint_bytes_by_id"] = {
                "lig_t001": bad_rest_bytes
            }
            rebound_rest_targets["T001"]["allowed_restraints"] = [
                {
                    "restraint_id": "lig_t001",
                    "relpath": "restraints/lig_t001.cif",
                    "sha256": hashlib.sha256(bad_rest_bytes).hexdigest(),
                    "byte_length": len(bad_rest_bytes),
                }
            ]
            rebound_rest_contract = (
                build_private_human_allocation_and_schedule_contract(
                    contract_id=f"human_alloc_rest_role_{rest_case_tag}",
                    independent_authority=self.authority,
                    target_inputs_by_id=rebound_rest_targets,
                    refiner_qualifications=self.qualifications,
                    forbidden_pdb_accessions=self.forbidden_accessions,
                )
            )
            rebound_rest_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_t001_rest_role_{rest_case_tag}",
                target_id="T001",
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_t001_rest_role_{rest_case_tag}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.t001_parent_mtz_bytes,
                common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
                starting_model_bytes=rebound_rest_targets["T001"][
                    "starting_model_bytes"
                ],
                comparative_schedule=rebound_rest_contract[
                    "schedules_by_target_id"
                ]["T001"],
                allowed_restraints=rebound_rest_targets["T001"][
                    "allowed_restraints"
                ],
                allowed_restraint_bytes_by_id=rebound_rest_targets["T001"][
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=self.t001_plan_receipt,
                transformation_manifest=self.t001_transformation_manifest,
            )
            expected_rest_err_re = (
                rf"artifact_identity_screening violation in allowed_restraint\[lig_t001\] "
                rf"\({expected_rest_carrier_re}\): delivered artifact descriptive metadata exposes "
                rf"forbidden {re.escape(expected_rest_cat)} marker {re.escape(repr(expected_rest_mkr))}"
            )
            rebound_rest_kwargs = self._t001_replay_kwargs(
                "S001",
                allocation_contract=rebound_rest_contract,
                target_inputs_by_id=rebound_rest_targets,
                custodian_seal=rebound_rest_seal,
            )
            rebound_rest_bundle = self._rebind_s001_bundle_for_target_state(
                **rebound_rest_kwargs
            )
            with self.assertRaisesRegex(ValueError, expected_rest_err_re):
                build_human_session_packet_projections(**rebound_rest_kwargs)
            with self.assertRaisesRegex(ValueError, expected_rest_err_re):
                verify_human_executor_packet_projection(
                    rebound_rest_bundle["executor_packet"],
                    **rebound_rest_kwargs,
                )
            with self.assertRaisesRegex(ValueError, expected_rest_err_re):
                verify_human_assessor_packet_projection(
                    rebound_rest_bundle["assessor_packet"],
                    **rebound_rest_kwargs,
                )
            with self.assertRaisesRegex(ValueError, expected_rest_err_re):
                verify_human_session_packet_projections(
                    rebound_rest_bundle, **rebound_rest_kwargs
                )

        # 3. Coherently rebound MTZ header / quote-split / JSON-quoted disclosures
        for (
            mtz_role_tag,
            bad_mtz_title,
            expected_mtz_carrier_re,
            expected_mtz_cat,
            expected_mtz_mkr,
        ) in (
            (
                "mtz_title_arm_id_2",
                "TITLE arm_id=2",
                r"mtz_header_card\[1\]",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                "mtz_title_json_quoted_arm_id_2",
                'TITLE {"arm_id": "2"}',
                r"mtz_header_card\[1\]",
                "comparative_arm_assignment",
                'arm_id": "2',
            ),
            (
                "mtz_title_json_quoted_role_primary",
                'TITLE {"role": "primary"}',
                r"mtz_header_card\[1\]",
                "role_or_participation_assignment",
                'role": "primary',
            ),
            (
                "mtz_title_coot",
                "TITLE refined_with_Coot",
                r"mtz_header_card\[1\]",
                "toolkit_or_human_arm_marker",
                "Coot",
            ),
            (
                "mtz_title_role_overlap",
                "TITLE role:overlap",
                r"mtz_header_card\[1\]",
                "role_or_participation_assignment",
                "role:overlap",
            ),
            (
                "mtz_title_quoted_eq_arm",
                "TITLE 'arm_id='2",
                r"mtz_header_card\[1\]",
                "comparative_arm_assignment",
                "arm_id='2",
            ),
            (
                "mtz_title_decoded_split_coot",
                "TITLE C'oo't",
                r"mtz_header_decoded_token\[1\]",
                "toolkit_or_human_arm_marker",
                "Coot",
            ),
            (
                "mtz_title_decoded_split_arm",
                "TITLE a'rm_id'=2",
                r"mtz_header_decoded_token\[1\]",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
        ):
            bad_parent_mtz = build_complete_gemmi_mtz_bytes(
                work_rows=1040,
                free_rows=60,
                nan_f_padding_rows=2,
                nonpositive_sigf_padding_rows=2,
                include_ancillary_columns=True,
                cell_params=(40.0, 50.0, 60.0, 90.0, 90.0, 90.0),
                title_card=bad_mtz_title,
            )
            bad_mtz_bundle = transform_rsleep_mtz_derivative(
                bad_parent_mtz,
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values=[1, 0],
                free_value=0,
                synthetic_fixture=True,
            )
            bad_deriv_mtz = bad_mtz_bundle["common_analysis_derivative_bytes"]
            bad_ctrl_mtz = bad_mtz_bundle[
                "hygiene_matched_pre_rsleep_control_bytes"
            ]
            rebound_mtz_targets = copy.deepcopy(self.target_inputs)
            rebound_mtz_targets["T001"]["common_analysis_derivative_bytes"] = (
                bad_deriv_mtz
            )
            rebound_mtz_contract = (
                build_private_human_allocation_and_schedule_contract(
                    contract_id=f"human_alloc_mtz_role_{mtz_role_tag}",
                    independent_authority=self.authority,
                    target_inputs_by_id=rebound_mtz_targets,
                    refiner_qualifications=self.qualifications,
                    forbidden_pdb_accessions=self.forbidden_accessions,
                )
            )
            rebound_mtz_seal = build_rsleep_custodian_seal(
                seal_id=f"seal_t001_mtz_role_{mtz_role_tag}",
                target_id="T001",
                custodian_id=self.custodian_id,
                seal_nonce=f"nonce_t001_mtz_role_{mtz_role_tag}",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=bad_parent_mtz,
                common_analysis_derivative_bytes=bad_deriv_mtz,
                hygiene_matched_pre_rsleep_control_bytes=bad_ctrl_mtz,
                starting_model_bytes=rebound_mtz_targets["T001"][
                    "starting_model_bytes"
                ],
                comparative_schedule=rebound_mtz_contract[
                    "schedules_by_target_id"
                ]["T001"],
                allowed_restraints=rebound_mtz_targets["T001"][
                    "allowed_restraints"
                ],
                allowed_restraint_bytes_by_id=rebound_mtz_targets["T001"][
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=bad_mtz_bundle["plan_receipt"],
                transformation_manifest=bad_mtz_bundle[
                    "transformation_manifest"
                ],
            )
            expected_mtz_err_re = (
                rf"artifact_identity_screening violation in common_analysis_derivative\[derivatives/T001_common_analysis\.mtz\] "
                rf"\({expected_mtz_carrier_re}\): delivered artifact descriptive metadata exposes "
                rf"forbidden {re.escape(expected_mtz_cat)} marker {re.escape(repr(expected_mtz_mkr))}"
            )
            rebound_mtz_kwargs = self._t001_replay_kwargs(
                "S001",
                allocation_contract=rebound_mtz_contract,
                target_inputs_by_id=rebound_mtz_targets,
                custodian_seal=rebound_mtz_seal,
                parent_mtz_bytes=bad_parent_mtz,
                hygiene_matched_pre_rsleep_control_bytes=bad_ctrl_mtz,
                plan_receipt=bad_mtz_bundle["plan_receipt"],
                transformation_manifest=bad_mtz_bundle[
                    "transformation_manifest"
                ],
            )
            rebound_mtz_bundle = self._rebind_s001_bundle_for_target_state(
                **rebound_mtz_kwargs
            )
            with self.assertRaisesRegex(ValueError, expected_mtz_err_re):
                build_human_session_packet_projections(**rebound_mtz_kwargs)
            with self.assertRaisesRegex(ValueError, expected_mtz_err_re):
                verify_human_executor_packet_projection(
                    rebound_mtz_bundle["executor_packet"], **rebound_mtz_kwargs
                )
            with self.assertRaisesRegex(ValueError, expected_mtz_err_re):
                verify_human_assessor_packet_projection(
                    rebound_mtz_bundle["assessor_packet"], **rebound_mtz_kwargs
                )
            with self.assertRaisesRegex(ValueError, expected_mtz_err_re):
                verify_human_session_packet_projections(
                    rebound_mtz_bundle, **rebound_mtz_kwargs
                )

        # 4. Positive controls:
        # (a) PDB with scientific numbers 2 and 7200, chain/atom/residue labels (1a, LEU13, U13)
        #     across HET, populated TER, SEQRES, HETNAM, and FORMUL, benign chemical phrases
        #     ("primary amine", "repeat unit", "overlap integral"), and CIF restraint with scalar
        #     and loop atom/comp identifier "U13" and "C1a" routed through _rebind_s001_bundle_for_target_state
        #     and compared against unpatched build_human_session_packet_projections + full verification
        benign_model_bytes = (
            b"REMARK 300 LIGAND CONTAINS PRIMARY AMINE AND REPEAT UNIT WITH OVERLAP INTEGRAL 2.00 AND 7200SAMPLES\n"
            b"SEQRES   1 A    4  ALA GLY U13 LEU\n"
            b"HET    U13  A   2      10     SYNTHETIC NEUTRAL LIGAND\n"
            b"HETNAM     U13 PRIMARY AMINE REPEAT UNIT\n"
            b"FORMUL   2  U13    C10 H15 N2 O3\n"
            b"CRYST1   40.000   50.000   60.000  90.00  90.00  90.00 P 21 21 21    2\n"
            b"ATOM      2  N   LEU A  13      11.104  13.207  72.000  1.00 72.00           N\n"
            b"HETATM    3 U13  U13 A   2      12.104  14.207  72.000  1.00 72.00           U\n"
            b"TER       4      U13 A   2\n"
            b"END\n"
        )
        benign_cif_bytes = (
            b"# comment describing primary amine repeat unit and overlap integral 2 vs 7200\n"
            b"data_comp_neutral_lig_001\n"
            b"_chem_comp.id U13\n"
            b"_chem_comp.name 'primary amine repeat unit 1a'\n"
            b"_chem_comp.formula_weight 7200.000\n"
            b"_chem_comp_atom.comp_id U13\n"
            b"_chem_comp_atom.atom_id U13\n"
            b"_chem_comp_atom.alt_atom_id C1a\n"
            b"_chem_comp_atom.type_symbol U\n"
            b"_chem_comp_atom.partial_charge 2\n"
            b"_pdbx_poly_seq_scheme.mon_id U13\n"
            b"_pdbx_poly_seq_scheme.pdb_mon_id U13\n"
            b"_pdbx_poly_seq_scheme.auth_mon_id U13\n"
            b"loop_\n"
            b"_chem_comp_bond.comp_id\n"
            b"_chem_comp_bond.atom_id_1\n"
            b"_chem_comp_bond.atom_id_2\n"
            b"_chem_comp_bond.value_order\n"
            b"_chem_comp_bond.value_dist\n"
            b"U13 U13 C1a SING 1.450\n"
            b"loop_\n"
            b"_pdbx_nonpoly_scheme.mon_id\n"
            b"_pdbx_nonpoly_scheme.pdb_mon_id\n"
            b"_pdbx_nonpoly_scheme.auth_mon_id\n"
            b"U13 U13 U13\n"
        )
        benign_targets = copy.deepcopy(self.target_inputs)
        benign_targets["T001"]["starting_model_bytes"] = benign_model_bytes
        benign_targets["T001"]["allowed_restraint_bytes_by_id"] = {
            "lig_t001": benign_cif_bytes
        }
        benign_targets["T001"]["allowed_restraints"] = [
            {
                "restraint_id": "lig_t001",
                "relpath": "restraints/lig_t001.cif",
                "sha256": hashlib.sha256(benign_cif_bytes).hexdigest(),
                "byte_length": len(benign_cif_bytes),
            }
        ]
        benign_contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_benign_scientific_v1",
            independent_authority=self.authority,
            target_inputs_by_id=benign_targets,
            refiner_qualifications=self.qualifications,
            forbidden_pdb_accessions=self.forbidden_accessions,
        )
        benign_seal = build_rsleep_custodian_seal(
            seal_id="seal_t001_benign_scientific_v1",
            target_id="T001",
            custodian_id=self.custodian_id,
            seal_nonce="nonce_t001_benign_scientific_v1",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.t001_parent_mtz_bytes,
            common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
            starting_model_bytes=benign_model_bytes,
            comparative_schedule=benign_contract["schedules_by_target_id"][
                "T001"
            ],
            allowed_restraints=benign_targets["T001"]["allowed_restraints"],
            allowed_restraint_bytes_by_id=benign_targets["T001"][
                "allowed_restraint_bytes_by_id"
            ],
            plan_receipt=self.t001_plan_receipt,
            transformation_manifest=self.t001_transformation_manifest,
        )
        benign_kwargs = self._t001_replay_kwargs(
            "S001",
            allocation_contract=benign_contract,
            target_inputs_by_id=benign_targets,
            custodian_seal=benign_seal,
        )
        helper_benign_bundle = self._rebind_s001_bundle_for_target_state(
            **benign_kwargs
        )
        benign_bundle = build_human_session_packet_projections(**benign_kwargs)
        self.assertEqual(helper_benign_bundle, benign_bundle)
        self.assertEqual(
            verify_human_executor_packet_projection(
                helper_benign_bundle["executor_packet"], **benign_kwargs
            ),
            benign_bundle["executor_packet"],
        )
        self.assertEqual(
            verify_human_assessor_packet_projection(
                helper_benign_bundle["assessor_packet"], **benign_kwargs
            ),
            benign_bundle["assessor_packet"],
        )
        self.assertEqual(
            verify_human_session_packet_projections(
                helper_benign_bundle, **benign_kwargs
            ),
            benign_bundle,
        )
        self.assertIn("allowed_toolkit", benign_bundle["executor_packet"])
        self.assertEqual(
            benign_bundle["private_session_audit"]["arm_id"], "2"
        )
        self.assertEqual(
            benign_bundle["private_session_audit"]["role"], "primary"
        )
        self.assertEqual(
            benign_bundle["private_session_audit"]["participation_kind"],
            "primary_owner",
        )
        self.assertFalse(
            benign_bundle["private_session_audit"][
                "artifact_identity_screening"
            ]["structural_or_pretraining_anonymity_proven"]
        )

        # (b) Clean comment-leading CIF on supported .cif starting_model path (with scalar and loop
        #     _pdbx_nonpoly_scheme / _pdbx_poly_seq_scheme mon_id, pdb_mon_id, and auth_mon_id U13) passes
        clean_comment_leading_cif_model = (
            b"# neutral leading comment before data_ block\n"
            + base_mmcif_model
            + b"_pdbx_nonpoly_scheme.mon_id U13\n"
            b"_pdbx_nonpoly_scheme.pdb_mon_id U13\n"
            b"_pdbx_nonpoly_scheme.auth_mon_id U13\n"
            b"loop_\n"
            b"_pdbx_poly_seq_scheme.mon_id\n"
            b"_pdbx_poly_seq_scheme.pdb_mon_id\n"
            b"_pdbx_poly_seq_scheme.auth_mon_id\n"
            b"U13 U13 U13\n"
        )
        comment_leading_pos_targets = copy.deepcopy(benign_targets)
        comment_leading_pos_targets["T001"]["starting_model_relpath"] = (
            "models/T001_starting_model.cif"
        )
        comment_leading_pos_targets["T001"]["starting_model_bytes"] = (
            clean_comment_leading_cif_model
        )
        comment_leading_pos_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_comment_leading_cif_pos_v1",
                independent_authority=self.authority,
                target_inputs_by_id=comment_leading_pos_targets,
                refiner_qualifications=self.qualifications,
                forbidden_pdb_accessions=self.forbidden_accessions,
            )
        )
        comment_leading_pos_seal = build_rsleep_custodian_seal(
            seal_id="seal_t001_comment_leading_cif_pos_v1",
            target_id="T001",
            custodian_id=self.custodian_id,
            seal_nonce="nonce_t001_comment_leading_cif_pos_v1",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.t001_parent_mtz_bytes,
            common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
            starting_model_bytes=clean_comment_leading_cif_model,
            comparative_schedule=comment_leading_pos_contract[
                "schedules_by_target_id"
            ]["T001"],
            allowed_restraints=comment_leading_pos_targets["T001"][
                "allowed_restraints"
            ],
            allowed_restraint_bytes_by_id=comment_leading_pos_targets["T001"][
                "allowed_restraint_bytes_by_id"
            ],
            plan_receipt=self.t001_plan_receipt,
            transformation_manifest=self.t001_transformation_manifest,
        )
        comment_leading_pos_kwargs = self._t001_replay_kwargs(
            "S001",
            allocation_contract=comment_leading_pos_contract,
            target_inputs_by_id=comment_leading_pos_targets,
            custodian_seal=comment_leading_pos_seal,
        )
        comment_leading_pos_bundle = build_human_session_packet_projections(
            **comment_leading_pos_kwargs
        )
        self.assertEqual(
            verify_human_assessor_packet_projection(
                comment_leading_pos_bundle["assessor_packet"],
                **comment_leading_pos_kwargs,
            ),
            comment_leading_pos_bundle["assessor_packet"],
        )
        self.assertEqual(
            verify_human_session_packet_projections(
                comment_leading_pos_bundle, **comment_leading_pos_kwargs
            ),
            comment_leading_pos_bundle,
        )

        # (c) Benign empty-restraints control routed through _rebind_s001_bundle_for_target_state
        #     matches unpatched production builder and passes unpatched full verification, and
        #     malicious empty-restraints negative reaches artifact_identity_screening (#1681)
        empty_rest_benign_targets = copy.deepcopy(benign_targets)
        empty_rest_benign_targets["T001"]["allowed_restraints"] = []
        empty_rest_benign_targets["T001"][
            "allowed_restraint_bytes_by_id"
        ] = {}
        empty_rest_benign_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_empty_restraints_benign_v1",
                independent_authority=self.authority,
                target_inputs_by_id=empty_rest_benign_targets,
                refiner_qualifications=self.qualifications,
                forbidden_pdb_accessions=self.forbidden_accessions,
            )
        )
        empty_rest_benign_seal = build_rsleep_custodian_seal(
            seal_id="seal_t001_empty_restraints_benign_v1",
            target_id="T001",
            custodian_id=self.custodian_id,
            seal_nonce="nonce_t001_empty_restraints_benign_v1",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.t001_parent_mtz_bytes,
            common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
            starting_model_bytes=benign_model_bytes,
            comparative_schedule=empty_rest_benign_contract[
                "schedules_by_target_id"
            ]["T001"],
            allowed_restraints=[],
            allowed_restraint_bytes_by_id={},
            plan_receipt=self.t001_plan_receipt,
            transformation_manifest=self.t001_transformation_manifest,
        )
        empty_rest_benign_kwargs = self._t001_replay_kwargs(
            "S001",
            allocation_contract=empty_rest_benign_contract,
            target_inputs_by_id=empty_rest_benign_targets,
            custodian_seal=empty_rest_benign_seal,
        )
        helper_empty_rest_benign_bundle = (
            self._rebind_s001_bundle_for_target_state(
                **empty_rest_benign_kwargs
            )
        )
        unpatched_empty_rest_benign_bundle = (
            build_human_session_packet_projections(**empty_rest_benign_kwargs)
        )
        self.assertEqual(
            helper_empty_rest_benign_bundle, unpatched_empty_rest_benign_bundle
        )
        self.assertEqual(
            verify_human_assessor_packet_projection(
                helper_empty_rest_benign_bundle["assessor_packet"],
                **empty_rest_benign_kwargs,
            ),
            unpatched_empty_rest_benign_bundle["assessor_packet"],
        )
        self.assertEqual(
            verify_human_session_packet_projections(
                helper_empty_rest_benign_bundle, **empty_rest_benign_kwargs
            ),
            unpatched_empty_rest_benign_bundle,
        )

        empty_rest_bad_model = (
            b"REMARK 900 arm_id=2 human Coot\n"
            + self.target_inputs["T001"]["starting_model_bytes"]
        )
        empty_rest_targets = copy.deepcopy(self.target_inputs)
        empty_rest_targets["T001"]["starting_model_bytes"] = (
            empty_rest_bad_model
        )
        empty_rest_targets["T001"]["allowed_restraints"] = []
        empty_rest_targets["T001"]["allowed_restraint_bytes_by_id"] = {}
        empty_rest_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_empty_restraints_role_pdb",
                independent_authority=self.authority,
                target_inputs_by_id=empty_rest_targets,
                refiner_qualifications=self.qualifications,
                forbidden_pdb_accessions=self.forbidden_accessions,
            )
        )
        empty_rest_seal = build_rsleep_custodian_seal(
            seal_id="seal_t001_empty_restraints_role_pdb",
            target_id="T001",
            custodian_id=self.custodian_id,
            seal_nonce="nonce_t001_empty_restraints_role_pdb",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.t001_parent_mtz_bytes,
            common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
            starting_model_bytes=empty_rest_bad_model,
            comparative_schedule=empty_rest_contract[
                "schedules_by_target_id"
            ]["T001"],
            allowed_restraints=[],
            allowed_restraint_bytes_by_id={},
            plan_receipt=self.t001_plan_receipt,
            transformation_manifest=self.t001_transformation_manifest,
        )
        empty_rest_kwargs = self._t001_replay_kwargs(
            "S001",
            allocation_contract=empty_rest_contract,
            target_inputs_by_id=empty_rest_targets,
            custodian_seal=empty_rest_seal,
        )
        empty_rest_bundle = self._rebind_s001_bundle_for_target_state(
            **empty_rest_kwargs
        )
        self.assertEqual(
            empty_rest_bundle["assessor_packet"][
                "allowed_restraints_digest_sha256"
            ],
            canonical_json_sha256({"restraints": []}),
        )
        empty_rest_err_re = (
            r"artifact_identity_screening violation in starting_model\[models/T001_starting_model\.pdb\] "
            r"\(pdb_descriptive_line\[1\]\): delivered artifact descriptive metadata exposes "
            r"forbidden comparative_arm_assignment marker 'arm_id=2'"
        )
        with self.assertRaisesRegex(ValueError, empty_rest_err_re):
            build_human_session_packet_projections(**empty_rest_kwargs)
        with self.assertRaisesRegex(ValueError, empty_rest_err_re):
            verify_human_assessor_packet_projection(
                empty_rest_bundle["assessor_packet"], **empty_rest_kwargs
            )
        with self.assertRaisesRegex(ValueError, empty_rest_err_re):
            verify_human_session_packet_projections(
                empty_rest_bundle, **empty_rest_kwargs
            )

    def test_derive_session_public_projection_aliases_keyword_hmac_and_stdlib_recomputation(
        self,
    ) -> None:
        compact_derived = validate_and_derive_human_identity_authority(
            self.identity_authority_bytes,
            verified_allocation_contract=self.allocation_contract,
            expected_identity_authority_sha256=self.identity_authority_sha256,
            supplementary_forbidden_pdb_accessions=self.forbidden_accessions,
        )
        pretty_auth_bytes = json.dumps(
            self.identity_authority, ensure_ascii=False, indent=2
        ).encode("utf-8")
        pretty_auth_sha = hashlib.sha256(pretty_auth_bytes).hexdigest()
        pretty_derived = validate_and_derive_human_identity_authority(
            pretty_auth_bytes,
            verified_allocation_contract=self.allocation_contract,
            expected_identity_authority_sha256=pretty_auth_sha,
            supplementary_forbidden_pdb_accessions=self.forbidden_accessions,
        )
        self.assertEqual(
            compact_derived["identity_authority_normalized_sha256"],
            pretty_derived["identity_authority_normalized_sha256"],
        )

        sess_s001 = self.allocation_contract["verified_sessions"][0]
        sched_t001 = self.allocation_contract["schedules_by_target_id"]["T001"]
        prov_payload = {
            "human_allocation_contract_sha256": self.allocation_contract[
                "human_allocation_contract_sha256"
            ],
            "schedule_sha256": sched_t001["schedule_sha256"],
            "custodian_seal_sha256": self.t001_seal["custodian_seal_sha256"],
            "session_id": sess_s001["session_id"],
            "trajectory_id": sess_s001["trajectory_id"],
            "target_id": sess_s001["target_id"],
            "track_id": sess_s001["track_id"],
            "frozen_input_bundle_sha256": sess_s001[
                "frozen_input_bundle_sha256"
            ],
        }
        prov_sha = canonical_json_sha256(prov_payload)

        aliases_from_compact = _derive_session_public_projection_aliases(
            expected_synthetic_hmac_key=self.hmac_key,
            identity_authority_normalized_sha256=compact_derived[
                "identity_authority_normalized_sha256"
            ],
            session_provenance_sha256=prov_sha,
            session_provenance=prov_payload,
            session_id="S001",
            target_id="T001",
            track_id="clean_null",
        )
        aliases_from_pretty = _derive_session_public_projection_aliases(
            expected_synthetic_hmac_key=self.hmac_key,
            identity_authority_normalized_sha256=pretty_derived[
                "identity_authority_normalized_sha256"
            ],
            session_provenance_sha256=prov_sha,
            session_provenance=prov_payload,
            session_id="S001",
            target_id="T001",
            track_id="clean_null",
        )
        self.assertEqual(aliases_from_compact, aliases_from_pretty)

        for aud in ("executor", "assessor"):
            for purpose, env in aliases_from_compact["envelopes"][aud].items():
                envelope_bytes = canonical_json_bytes(
                    {
                        "domain": HUMAN_PUBLIC_ALIAS_HMAC_DOMAIN,
                        "payload": env["payload"],
                    }
                )
                expected_hex = hmac.new(
                    self.hmac_key, envelope_bytes, hashlib.sha256
                ).hexdigest()
                self.assertEqual(env["hmac_sha256"], expected_hex)
                self.assertEqual(
                    env["alias_id"], f"{env['prefix']}_{expected_hex[:24]}"
                )
                self.assertEqual(env["audience"], aud)
                self.assertEqual(env["purpose"], purpose)

    def test_finite_case_safe_restraint_alias_allocation_and_equal_byte_preservation(
        self,
    ) -> None:
        equal_cif_bytes = self.target_inputs["T001"][
            "allowed_restraint_bytes_by_id"
        ]["lig_t001"]
        equal_cif_sha = hashlib.sha256(equal_cif_bytes).hexdigest()
        equal_cif_len = len(equal_cif_bytes)

        # 1. Ordinary no-collision control: neutral ID 'lig_001' with identifying path
        # 'restraints/T001_lig.cif' maps directly to preferred 'restraints/lig_001.cif'
        no_col_targets = copy.deepcopy(self.target_inputs)
        no_col_targets["T001"]["allowed_restraint_bytes_by_id"] = {
            "lig_001": equal_cif_bytes
        }
        no_col_targets["T001"]["allowed_restraints"] = [
            {
                "restraint_id": "lig_001",
                "relpath": "restraints/T001_lig.cif",
                "sha256": equal_cif_sha,
                "byte_length": equal_cif_len,
            }
        ]
        no_col_contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_restraint_no_collision_ctrl",
            independent_authority=self.authority,
            target_inputs_by_id=no_col_targets,
            refiner_qualifications=self.qualifications,
            forbidden_pdb_accessions=self.forbidden_accessions,
        )
        no_col_derived_id = validate_and_derive_human_identity_authority(
            self.identity_authority,
            verified_allocation_contract=no_col_contract,
            expected_identity_authority_sha256=self.identity_authority_sha256,
            supplementary_forbidden_pdb_accessions=self.forbidden_accessions,
        )
        no_col_projected = _project_and_bind_public_artifact_descriptors(
            verified_target=no_col_contract["verified_targets"][0],
            verified_session=no_col_contract["verified_sessions"][0],
            forbidden_identity_tokens=no_col_derived_id[
                "derived_forbidden_identity_tokens"
            ],
            forbidden_accessions_upper=set(
                no_col_derived_id["derived_forbidden_pdb_accessions"]
            ),
        )
        self.assertEqual(
            no_col_projected["public_allowed_restraints"],
            [
                {
                    "restraint_id": "lig_001",
                    "relpath": "restraints/lig_001.cif",
                    "sha256": equal_cif_sha,
                    "byte_length": equal_cif_len,
                }
            ],
        )

        # 2. Finite fallback termination (#1601): neutral ID 'lig_001' needing a masked path
        # ('restraints/T001_lig.cif') plus another equal-byte restraint ('lig_002') preserving
        # 'restraints/lig_001.cif' terminates finitely with distinct neutral paths
        preferred_col_targets = copy.deepcopy(self.target_inputs)
        preferred_col_targets["T001"]["allowed_restraint_bytes_by_id"] = {
            "lig_001": equal_cif_bytes,
            "lig_002": equal_cif_bytes,
        }
        preferred_col_targets["T001"]["allowed_restraints"] = [
            {
                "restraint_id": "lig_001",
                "relpath": "restraints/T001_lig.cif",
                "sha256": equal_cif_sha,
                "byte_length": equal_cif_len,
            },
            {
                "restraint_id": "lig_002",
                "relpath": "restraints/lig_001.cif",
                "sha256": equal_cif_sha,
                "byte_length": equal_cif_len,
            },
        ]
        preferred_col_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_restraint_preferred_path_collision",
                independent_authority=self.authority,
                target_inputs_by_id=preferred_col_targets,
                refiner_qualifications=self.qualifications,
                forbidden_pdb_accessions=self.forbidden_accessions,
            )
        )
        preferred_col_derived_id = validate_and_derive_human_identity_authority(
            self.identity_authority,
            verified_allocation_contract=preferred_col_contract,
            expected_identity_authority_sha256=self.identity_authority_sha256,
            supplementary_forbidden_pdb_accessions=self.forbidden_accessions,
        )
        preferred_col_projected = _project_and_bind_public_artifact_descriptors(
            verified_target=preferred_col_contract["verified_targets"][0],
            verified_session=preferred_col_contract["verified_sessions"][0],
            forbidden_identity_tokens=preferred_col_derived_id[
                "derived_forbidden_identity_tokens"
            ],
            forbidden_accessions_upper=set(
                preferred_col_derived_id["derived_forbidden_pdb_accessions"]
            ),
        )
        self.assertEqual(
            preferred_col_projected["public_allowed_restraints"],
            [
                {
                    "restraint_id": "lig_001",
                    "relpath": "restraints/lig_002.cif",
                    "sha256": equal_cif_sha,
                    "byte_length": equal_cif_len,
                },
                {
                    "restraint_id": "lig_002",
                    "relpath": "restraints/lig_001.cif",
                    "sha256": equal_cif_sha,
                    "byte_length": equal_cif_len,
                },
            ],
        )

        # 3. Case-insensitive reservation (#1603): preserved uppercase 'LIG_001' / 'restraints/LIG_001.cif'
        # preserves its original spelling and prevents generated 'lig_001' / 'restraints/lig_001.cif'
        # collisions on equal-byte identifying restraints
        case_col_targets = copy.deepcopy(self.target_inputs)
        case_col_targets["T001"]["allowed_restraint_bytes_by_id"] = {
            "LIG_001": equal_cif_bytes,
            "lig_t001": equal_cif_bytes,
        }
        case_col_targets["T001"]["allowed_restraints"] = [
            {
                "restraint_id": "LIG_001",
                "relpath": "restraints/LIG_001.cif",
                "sha256": equal_cif_sha,
                "byte_length": equal_cif_len,
            },
            {
                "restraint_id": "lig_t001",
                "relpath": "restraints/lig_t001.cif",
                "sha256": equal_cif_sha,
                "byte_length": equal_cif_len,
            },
        ]
        case_col_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_restraint_casefold_collision",
                independent_authority=self.authority,
                target_inputs_by_id=case_col_targets,
                refiner_qualifications=self.qualifications,
                forbidden_pdb_accessions=self.forbidden_accessions,
            )
        )
        case_col_derived_id = validate_and_derive_human_identity_authority(
            self.identity_authority,
            verified_allocation_contract=case_col_contract,
            expected_identity_authority_sha256=self.identity_authority_sha256,
            supplementary_forbidden_pdb_accessions=self.forbidden_accessions,
        )
        case_col_projected = _project_and_bind_public_artifact_descriptors(
            verified_target=case_col_contract["verified_targets"][0],
            verified_session=case_col_contract["verified_sessions"][0],
            forbidden_identity_tokens=case_col_derived_id[
                "derived_forbidden_identity_tokens"
            ],
            forbidden_accessions_upper=set(
                case_col_derived_id["derived_forbidden_pdb_accessions"]
            ),
        )
        self.assertEqual(
            case_col_projected["public_allowed_restraints"],
            [
                {
                    "restraint_id": "LIG_001",
                    "relpath": "restraints/LIG_001.cif",
                    "sha256": equal_cif_sha,
                    "byte_length": equal_cif_len,
                },
                {
                    "restraint_id": "lig_002",
                    "relpath": "restraints/lig_002.cif",
                    "sha256": equal_cif_sha,
                    "byte_length": equal_cif_len,
                },
            ],
        )
        pub_ids_cf = {
            r["restraint_id"].casefold()
            for r in case_col_projected["public_allowed_restraints"]
        }
        pub_paths_cf = {
            r["relpath"].casefold()
            for r in case_col_projected["public_allowed_restraints"]
        }
        self.assertEqual(pub_ids_cf, {"lig_001", "lig_002"})
        self.assertEqual(
            pub_paths_cf, {"restraints/lig_001.cif", "restraints/lig_002.cif"}
        )

        # 4. Upstream-admitted identifying Unicode original paths ('restraints/T001_straße.cif'
        # and 'restraints/T001_strasse.cif' with safe distinct IDs 'lig_a' and 'lig_b') preserve
        # exact original private paths and map to distinct public 'restraints/lig_a.cif' and
        # 'restraints/lig_b.cif' (#1603)
        unicode_path_targets = copy.deepcopy(self.target_inputs)
        unicode_path_targets["T001"]["allowed_restraint_bytes_by_id"] = {
            "lig_a": equal_cif_bytes,
            "lig_b": equal_cif_bytes,
        }
        unicode_path_targets["T001"]["allowed_restraints"] = [
            {
                "restraint_id": "lig_a",
                "relpath": "restraints/T001_straße.cif",
                "sha256": equal_cif_sha,
                "byte_length": equal_cif_len,
            },
            {
                "restraint_id": "lig_b",
                "relpath": "restraints/T001_strasse.cif",
                "sha256": equal_cif_sha,
                "byte_length": equal_cif_len,
            },
        ]
        unicode_path_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_unicode_orig_paths",
                independent_authority=self.authority,
                target_inputs_by_id=unicode_path_targets,
                refiner_qualifications=self.qualifications,
                forbidden_pdb_accessions=self.forbidden_accessions,
            )
        )
        unicode_path_derived_id = validate_and_derive_human_identity_authority(
            self.identity_authority,
            verified_allocation_contract=unicode_path_contract,
            expected_identity_authority_sha256=self.identity_authority_sha256,
            supplementary_forbidden_pdb_accessions=self.forbidden_accessions,
        )
        unicode_path_projected = _project_and_bind_public_artifact_descriptors(
            verified_target=unicode_path_contract["verified_targets"][0],
            verified_session=unicode_path_contract["verified_sessions"][0],
            forbidden_identity_tokens=unicode_path_derived_id[
                "derived_forbidden_identity_tokens"
            ],
            forbidden_accessions_upper=set(
                unicode_path_derived_id["derived_forbidden_pdb_accessions"]
            ),
        )
        self.assertEqual(
            unicode_path_projected["public_allowed_restraints"],
            [
                {
                    "restraint_id": "lig_a",
                    "relpath": "restraints/lig_a.cif",
                    "sha256": equal_cif_sha,
                    "byte_length": equal_cif_len,
                },
                {
                    "restraint_id": "lig_b",
                    "relpath": "restraints/lig_b.cif",
                    "sha256": equal_cif_sha,
                    "byte_length": equal_cif_len,
                },
            ],
        )
        self.assertEqual(
            [
                (b["original_relpath"], b["public_relpath"])
                for b in unicode_path_projected[
                    "private_to_public_artifact_bindings"
                ]
                if b["role"] == "allowed_restraint"
            ],
            [
                ("restraints/T001_straße.cif", "restraints/lig_a.cif"),
                ("restraints/T001_strasse.cif", "restraints/lig_b.cif"),
            ],
        )

    def test_role_directory_projection_and_benign_substring_controls(
        self,
    ) -> None:
        equal_cif_bytes = self.target_inputs["T001"][
            "allowed_restraint_bytes_by_id"
        ]["lig_t001"]
        equal_cif_sha = hashlib.sha256(equal_cif_bytes).hexdigest()
        equal_cif_len = len(equal_cif_bytes)

        # 1. Explicit role directory components ('models/primary/start.pdb' and
        # 'restraints/repeat/ligand.cif') are recognized and projected to neutral paths,
        # while original private paths are preserved in private bindings (#1584)
        role_dir_targets = copy.deepcopy(self.target_inputs)
        role_dir_targets["T001"]["starting_model_relpath"] = (
            "models/primary/start.pdb"
        )
        role_dir_targets["T001"]["allowed_restraint_bytes_by_id"] = {
            "lig_neutral": equal_cif_bytes
        }
        role_dir_targets["T001"]["allowed_restraints"] = [
            {
                "restraint_id": "lig_neutral",
                "relpath": "restraints/repeat/ligand.cif",
                "sha256": equal_cif_sha,
                "byte_length": equal_cif_len,
            }
        ]
        role_dir_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_role_dir_projection",
                independent_authority=self.authority,
                target_inputs_by_id=role_dir_targets,
                refiner_qualifications=self.qualifications,
                forbidden_pdb_accessions=self.forbidden_accessions,
            )
        )
        role_dir_derived_id = validate_and_derive_human_identity_authority(
            self.identity_authority,
            verified_allocation_contract=role_dir_contract,
            expected_identity_authority_sha256=self.identity_authority_sha256,
            supplementary_forbidden_pdb_accessions=self.forbidden_accessions,
        )
        role_dir_projected = _project_and_bind_public_artifact_descriptors(
            verified_target=role_dir_contract["verified_targets"][0],
            verified_session=role_dir_contract["verified_sessions"][0],
            forbidden_identity_tokens=role_dir_derived_id[
                "derived_forbidden_identity_tokens"
            ],
            forbidden_accessions_upper=set(
                role_dir_derived_id["derived_forbidden_pdb_accessions"]
            ),
        )
        self.assertEqual(
            role_dir_projected["original_private_starting_model_relpath"],
            "models/primary/start.pdb",
        )
        self.assertEqual(
            role_dir_projected["public_starting_model_relpath"],
            "models/starting_model.pdb",
        )
        self.assertEqual(
            role_dir_projected["public_allowed_restraints"],
            [
                {
                    "restraint_id": "lig_neutral",
                    "relpath": "restraints/lig_neutral.cif",
                    "sha256": equal_cif_sha,
                    "byte_length": equal_cif_len,
                }
            ],
        )

        # 2. Benign substring/generic-path controls ('models/preparatory/start.pdb' and
        # 'restraints/overlapping_atoms/ligand.cif') are preserved without false-positive aliasing
        benign_dir_targets = copy.deepcopy(self.target_inputs)
        benign_dir_targets["T001"]["starting_model_relpath"] = (
            "models/preparatory/start.pdb"
        )
        benign_dir_targets["T001"]["allowed_restraint_bytes_by_id"] = {
            "lig_neutral": equal_cif_bytes
        }
        benign_dir_targets["T001"]["allowed_restraints"] = [
            {
                "restraint_id": "lig_neutral",
                "relpath": "restraints/overlapping_atoms/ligand.cif",
                "sha256": equal_cif_sha,
                "byte_length": equal_cif_len,
            }
        ]
        benign_dir_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_benign_dir_ctrl",
                independent_authority=self.authority,
                target_inputs_by_id=benign_dir_targets,
                refiner_qualifications=self.qualifications,
                forbidden_pdb_accessions=self.forbidden_accessions,
            )
        )
        benign_dir_derived_id = validate_and_derive_human_identity_authority(
            self.identity_authority,
            verified_allocation_contract=benign_dir_contract,
            expected_identity_authority_sha256=self.identity_authority_sha256,
            supplementary_forbidden_pdb_accessions=self.forbidden_accessions,
        )
        benign_dir_projected = _project_and_bind_public_artifact_descriptors(
            verified_target=benign_dir_contract["verified_targets"][0],
            verified_session=benign_dir_contract["verified_sessions"][0],
            forbidden_identity_tokens=benign_dir_derived_id[
                "derived_forbidden_identity_tokens"
            ],
            forbidden_accessions_upper=set(
                benign_dir_derived_id["derived_forbidden_pdb_accessions"]
            ),
        )
        self.assertEqual(
            benign_dir_projected["public_starting_model_relpath"],
            "models/preparatory/start.pdb",
        )
        self.assertEqual(
            benign_dir_projected["public_allowed_restraints"],
            [
                {
                    "restraint_id": "lig_neutral",
                    "relpath": "restraints/overlapping_atoms/ligand.cif",
                    "sha256": equal_cif_sha,
                    "byte_length": equal_cif_len,
                }
            ],
        )

    def test_original_only_custody_byte_map_and_identity_based_descriptor_translation(
        self,
    ) -> None:
        # Build fixture where original restraint sort order ('alpha_t001' < 'beta') reverses
        # in public projected sort order ('beta' < 'lig_001'), with equal-byte distinct restraints
        equal_cif_bytes = self.target_inputs["T001"][
            "allowed_restraint_bytes_by_id"
        ]["lig_t001"]
        equal_cif_sha = hashlib.sha256(equal_cif_bytes).hexdigest()
        equal_cif_len = len(equal_cif_bytes)

        rev_targets = copy.deepcopy(self.target_inputs)
        rev_targets["T001"]["allowed_restraint_bytes_by_id"] = {
            "alpha_t001": equal_cif_bytes,
            "beta": equal_cif_bytes,
        }
        rev_targets["T001"]["allowed_restraints"] = [
            {
                "restraint_id": "alpha_t001",
                "relpath": "restraints/alpha_t001.cif",
                "sha256": equal_cif_sha,
                "byte_length": equal_cif_len,
            },
            {
                "restraint_id": "beta",
                "relpath": "restraints/beta.cif",
                "sha256": equal_cif_sha,
                "byte_length": equal_cif_len,
            },
        ]
        rev_contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_reversed_sort_and_map_norm",
            independent_authority=self.authority,
            target_inputs_by_id=rev_targets,
            refiner_qualifications=self.qualifications,
            forbidden_pdb_accessions=self.forbidden_accessions,
        )
        rev_seal = build_rsleep_custodian_seal(
            seal_id="seal_t001_reversed_sort_and_map_norm",
            target_id="T001",
            custodian_id=self.custodian_id,
            seal_nonce="nonce_t001_reversed_sort_and_map_norm",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.t001_parent_mtz_bytes,
            common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
            starting_model_bytes=rev_targets["T001"]["starting_model_bytes"],
            comparative_schedule=rev_contract["schedules_by_target_id"]["T001"],
            allowed_restraints=rev_targets["T001"]["allowed_restraints"],
            allowed_restraint_bytes_by_id=rev_targets["T001"][
                "allowed_restraint_bytes_by_id"
            ],
            plan_receipt=self.t001_plan_receipt,
            transformation_manifest=self.t001_transformation_manifest,
        )
        rev_kwargs = self._t001_replay_kwargs(
            "S001",
            allocation_contract=rev_contract,
            target_inputs_by_id=rev_targets,
            custodian_seal=rev_seal,
        )

        rev_derived_id = validate_and_derive_human_identity_authority(
            self.identity_authority,
            verified_allocation_contract=rev_contract,
            expected_identity_authority_sha256=self.identity_authority_sha256,
            supplementary_forbidden_pdb_accessions=self.forbidden_accessions,
        )
        rev_projected = _project_and_bind_public_artifact_descriptors(
            verified_target=rev_contract["verified_targets"][0],
            verified_session=rev_contract["verified_sessions"][0],
            forbidden_identity_tokens=rev_derived_id[
                "derived_forbidden_identity_tokens"
            ],
            forbidden_accessions_upper=set(
                rev_derived_id["derived_forbidden_pdb_accessions"]
            ),
        )
        orig_candidates = copy.deepcopy(
            rev_projected["original_private_artifacts"]
        )
        pub_candidates = copy.deepcopy(
            rev_projected["public_projected_artifacts"]
        )
        expected_model_byte_len = len(
            rev_targets["T001"]["starting_model_bytes"]
        )
        self.assertIs(type(orig_candidates[1]["byte_length"]), int)
        self.assertEqual(
            orig_candidates[1]["byte_length"], expected_model_byte_len
        )
        self.assertIs(type(pub_candidates[1]["byte_length"]), int)
        self.assertEqual(
            pub_candidates[1]["byte_length"], expected_model_byte_len
        )

        orig_only_map = {
            "derivatives/T001_common_analysis.mtz": self.t001_deriv_mtz_bytes,
            "models/T001_starting_model.pdb": rev_targets["T001"][
                "starting_model_bytes"
            ],
            "restraints/alpha_t001.cif": equal_cif_bytes,
            "restraints/beta.cif": equal_cif_bytes,
        }
        pub_only_map = {
            "derivatives/common_analysis_derivative.mtz": self.t001_deriv_mtz_bytes,
            "models/starting_model.pdb": rev_targets["T001"][
                "starting_model_bytes"
            ],
            "restraints/beta.cif": equal_cif_bytes,
            "restraints/lig_001.cif": equal_cif_bytes,
        }
        both_consistent_map = {**orig_only_map, **pub_only_map}

        # 1. Strict candidate descriptor field types BEFORE Python equality or tuple lookup (#1604):
        # Reject equal-valued float byte_length (float(expected_model_byte_len) == expected_model_byte_len),
        # bool, non-positive int, non-mapping item, and non-string role/relpath/sha256/restraint_id
        for base_cands in (orig_candidates, pub_candidates):
            for idx, bad_byte_len in (
                (1, float(expected_model_byte_len)),
                (2, float(base_cands[2]["byte_length"])),
                (1, True),
                (1, 0),
                (1, str(expected_model_byte_len)),
            ):
                bad_len_cands = copy.deepcopy(base_cands)
                bad_len_cands[idx]["byte_length"] = bad_byte_len
                with self.assertRaisesRegex(
                    ValueError,
                    rf"candidate_packet_artifacts\[{idx}\]\.byte_length",
                ):
                    build_human_session_packet_projections(
                        **rev_kwargs,
                        candidate_packet_artifacts=bad_len_cands,
                    )

            for field_name, bad_val in (
                ("role", 123),
                ("relpath", 456),
                ("sha256", 789),
                ("restraint_id", 999),
            ):
                bad_str_cands = copy.deepcopy(base_cands)
                target_idx = 2 if field_name == "restraint_id" else 1
                bad_str_cands[target_idx][field_name] = bad_val
                with self.assertRaisesRegex(
                    ValueError,
                    rf"candidate_packet_artifacts\[{target_idx}\]\.{field_name}",
                ):
                    build_human_session_packet_projections(
                        **rev_kwargs,
                        candidate_packet_artifacts=bad_str_cands,
                    )

        with self.assertRaisesRegex(
            ValueError, r"candidate_packet_artifacts\[0\] must be a mapping"
        ):
            build_human_session_packet_projections(
                **rev_kwargs,
                candidate_packet_artifacts=["not_a_mapping"],  # type: ignore[list-item]
            )

        # 2. Missing, extra, conflicting, or wrong-byte entries in artifact_bytes_by_relpath fail closed (#1600)
        missing_key_map = dict(pub_only_map)
        missing_key_map.pop("restraints/lig_001.cif")
        with self.assertRaisesRegex(
            ValueError, "missing required artifact entry"
        ):
            build_human_session_packet_projections(
                **rev_kwargs,
                artifact_bytes_by_relpath=missing_key_map,
            )

        extra_key_map = {
            **pub_only_map,
            "restraints/unlisted_extra.cif": equal_cif_bytes,
        }
        with self.assertRaisesRegex(ValueError, r"unlisted file\(s\)"):
            build_human_session_packet_projections(
                **rev_kwargs,
                artifact_bytes_by_relpath=extra_key_map,
            )

        conflicting_map = dict(both_consistent_map)
        conflicting_map["restraints/lig_001.cif"] = (
            b"data_comp_conflict\n_chem_comp_atom.comp_id X\n"
        )
        with self.assertRaisesRegex(ValueError, "conflicting bytes"):
            build_human_session_packet_projections(
                **rev_kwargs,
                artifact_bytes_by_relpath=conflicting_map,
            )

        wrong_bytes_pub_map = dict(pub_only_map)
        wrong_bytes_pub_map["restraints/lig_001.cif"] = (
            b"data_comp_wrong\n_chem_comp_atom.comp_id W\n"
        )
        with self.assertRaisesRegex(
            ValueError, "bytes/digest do not match verified"
        ):
            build_human_session_packet_projections(
                **rev_kwargs,
                artifact_bytes_by_relpath=wrong_bytes_pub_map,
            )

        # 3. Non-canonical public restraint order ([deriv, model, lig_001, beta]), non-canonical
        # original restraint order ([deriv, model, beta, alpha_t001]), duplicate binding,
        # swapped public relpaths, and omitted restraint all fail closed (#1602)
        non_canon_pub_cands = [
            pub_candidates[0],
            pub_candidates[1],
            pub_candidates[3],
            pub_candidates[2],
        ]
        non_canon_orig_cands = [
            orig_candidates[0],
            orig_candidates[1],
            orig_candidates[3],
            orig_candidates[2],
        ]
        for bad_order_cands in (non_canon_pub_cands, non_canon_orig_cands):
            with self.assertRaisesRegex(ValueError, "canonical artifact order"):
                build_human_session_packet_projections(
                    **rev_kwargs,
                    candidate_packet_artifacts=bad_order_cands,
                )

        dup_alpha_cands = [
            orig_candidates[0],
            orig_candidates[1],
            orig_candidates[2],
            pub_candidates[3],
        ]
        with self.assertRaisesRegex(
            ValueError, "missing from artifact_bytes_by_relpath"
        ):
            build_human_session_packet_projections(
                **rev_kwargs,
                candidate_packet_artifacts=dup_alpha_cands,
            )

        swapped_pub_cands = copy.deepcopy(pub_candidates)
        swapped_pub_cands[2]["relpath"], swapped_pub_cands[3]["relpath"] = (
            swapped_pub_cands[3]["relpath"],
            swapped_pub_cands[2]["relpath"],
        )
        with self.assertRaisesRegex(
            ValueError, "missing from artifact_bytes_by_relpath"
        ):
            build_human_session_packet_projections(
                **rev_kwargs,
                candidate_packet_artifacts=swapped_pub_cands,
            )

        with self.assertRaisesRegex(
            ValueError, "missing bound allowed_restraint"
        ):
            build_human_session_packet_projections(
                **rev_kwargs,
                candidate_packet_artifacts=pub_candidates[:3],
            )

        # 4. Positive end-to-end builds for default, original-only, public-only, and both-consistent
        # maps and for canonical original and canonical public candidate_packet_artifacts (#1600, #1602, #1604)
        default_bundle = build_human_session_packet_projections(**rev_kwargs)
        priv_audit = default_bundle["private_session_audit"]
        self.assertEqual(
            [r["restraint_id"] for r in priv_audit["original_private_allowed_restraints"]],
            ["alpha_t001", "beta"],
        )
        self.assertEqual(
            [r["restraint_id"] for r in default_bundle["executor_packet"]["allowed_restraints"]],
            ["beta", "lig_001"],
        )
        for valid_byte_map in (orig_only_map, pub_only_map, both_consistent_map):
            map_bundle = build_human_session_packet_projections(
                **rev_kwargs,
                artifact_bytes_by_relpath=valid_byte_map,
            )
            self.assertEqual(map_bundle, default_bundle)
        for valid_cands in (orig_candidates, pub_candidates):
            cand_bundle = build_human_session_packet_projections(
                **rev_kwargs,
                candidate_packet_artifacts=valid_cands,
            )
            self.assertEqual(cand_bundle, default_bundle)

    def test_public_screen_arm2_separation_casefold_accessions_and_structural_fingerprint_paths(
        self,
    ) -> None:
        # 1. #1583: All four coherent sessions (S001, S049, S073, S002) build and replay
        # with the fixed executor epistemic_limits_note containing '(2)', '7200 s', '25 cycles',
        # and 'sha256' keys/values, while legacy arm '2' / 'arm_1a_outer_loop_phenix' and role
        # tokens are rejected in non-fixed executor fields and across all assessor fields
        s001_bundle = self._build_t001_session_bundle("S001")
        s049_bundle = self._build_t001_session_bundle("S049")
        s073_bundle = self._build_t001_session_bundle("S073")
        s002_bundle = build_human_session_packet_projections(
            **self._t002_replay_kwargs("S002")
        )
        self.assertIn("(2)", s001_bundle["executor_packet"]["epistemic_limits_note"])
        self.assertIn("7200 s", s001_bundle["executor_packet"]["epistemic_limits_note"])
        self.assertIn("25 cycles", s001_bundle["executor_packet"]["epistemic_limits_note"])

        for sid, bundle, kwargs_fn in (
            ("S001", s001_bundle, self._t001_replay_kwargs),
            ("S049", s049_bundle, self._t001_replay_kwargs),
            ("S073", s073_bundle, self._t001_replay_kwargs),
            ("S002", s002_bundle, self._t002_replay_kwargs),
        ):
            self.assertEqual(
                verify_human_executor_packet_projection(
                    bundle["executor_packet"], **kwargs_fn(sid)
                ),
                bundle["executor_packet"],
            )
            self.assertEqual(
                verify_human_assessor_packet_projection(
                    bundle["assessor_packet"], **kwargs_fn(sid)
                ),
                bundle["assessor_packet"],
            )
            self.assertEqual(
                verify_human_session_packet_projections(
                    bundle, **kwargs_fn(sid)
                ),
                bundle,
            )

        # Bare arm '2' in non-fixed executor field or any assessor field (including fixed text) rejects
        bad_arm2_exec = copy.deepcopy(s001_bundle["executor_packet"])
        bad_arm2_exec["starting_model_relpath"] = "models/arm_2_model.pdb"
        bad_arm2_exec = _rehash_executor_packet(bad_arm2_exec)
        with self.assertRaisesRegex(ValueError, "leaks forbidden identifier.*'2'"):
            verify_human_executor_packet_projection(
                bad_arm2_exec, **self._t001_replay_kwargs("S001")
            )

        bad_arm2_assessor = copy.deepcopy(s001_bundle["assessor_packet"])
        bad_arm2_assessor["epistemic_limits_note"] = (
            f"{bad_arm2_assessor['epistemic_limits_note']} (2)"
        )
        bad_arm2_assessor = _rehash_assessor_packet(bad_arm2_assessor)
        with self.assertRaisesRegex(ValueError, "leaks forbidden identifier.*'2'"):
            verify_human_assessor_packet_projection(
                bad_arm2_assessor, **self._t001_replay_kwargs("S001")
            )

        # 2. #1584: Mandatory forbidden_pdb_accessions ('4ABC') receives casefold substring
        # coverage in non-exempt public fields independently of optional identity-token lists
        # (rejecting both '4AbC.pdb' and 'x4AbCy.pdb' for '4ABC', without overlapping 'arm_1a')
        priv_audit_s001 = s001_bundle["private_session_audit"]
        exec_fp_s001 = _build_verified_projection_fingerprint_allowlist(
            s001_bundle["executor_packet"],
            packet_sha_field="executor_packet_sha256",
            alias_fields=("executor_packet_id", "session_id", "target_id", "track_id"),
        )
        assessor_fp_s001 = _build_verified_projection_fingerprint_allowlist(
            s001_bundle["assessor_packet"],
            packet_sha_field="assessor_packet_sha256",
            alias_fields=("assessor_packet_id", "target_id", "track_id"),
        )
        for bad_4abc_path in ("models/4AbC.pdb", "models/x4AbCy.pdb"):
            mut_exec_4abc = copy.deepcopy(s001_bundle["executor_packet"])
            mut_exec_4abc["starting_model_relpath"] = bad_4abc_path
            with self.assertRaisesRegex(
                ValueError, "exposes forbidden PDB accession '4ABC'"
            ):
                _screen_executor_packet_content(
                    mut_exec_4abc,
                    refiner_ids=priv_audit_s001["refiner_ids"],
                    trajectory_id=priv_audit_s001["trajectory_id"],
                    repeat_of=priv_audit_s001["repeat_of"],
                    frozen_input_bundle_sha256=priv_audit_s001[
                        "frozen_input_bundle_sha256"
                    ],
                    forbidden_identity_tokens=(),
                    allowed_fingerprint_values_by_path=exec_fp_s001,
                    forbidden_accessions_upper={"4ABC"},
                    context="executor_packet_doc",
                )
            mut_exec_4abc_rehashed = _rehash_executor_packet(mut_exec_4abc)
            with self.assertRaisesRegex(
                ValueError, "exposes forbidden PDB accession '4ABC'"
            ):
                verify_human_executor_packet_projection(
                    mut_exec_4abc_rehashed,
                    **self._t001_replay_kwargs(
                        "S001", forbidden_pdb_accessions=("4ABC", "4HHB")
                    ),
                )

            mut_assessor_4abc = copy.deepcopy(s001_bundle["assessor_packet"])
            mut_assessor_4abc["starting_model_relpath"] = bad_4abc_path
            with self.assertRaisesRegex(
                ValueError, "exposes forbidden PDB accession '4ABC'"
            ):
                _screen_assessor_packet_content(
                    mut_assessor_4abc,
                    session_id=priv_audit_s001["session_id"],
                    trajectory_id=priv_audit_s001["trajectory_id"],
                    executor_packet_id=priv_audit_s001["executor_packet_id"],
                    refiner_ids=priv_audit_s001["refiner_ids"],
                    arm_id=priv_audit_s001["arm_id"],
                    repeat_of=priv_audit_s001["repeat_of"],
                    frozen_input_bundle_sha256=priv_audit_s001[
                        "frozen_input_bundle_sha256"
                    ],
                    forbidden_identity_tokens=(),
                    allowed_fingerprint_values_by_path=assessor_fp_s001,
                    forbidden_accessions_upper={"4ABC"},
                    context="assessor_packet_doc",
                )
            mut_assessor_4abc_rehashed = _rehash_assessor_packet(
                mut_assessor_4abc
            )
            with self.assertRaisesRegex(
                ValueError, "exposes forbidden PDB accession '4ABC'"
            ):
                verify_human_assessor_packet_projection(
                    mut_assessor_4abc_rehashed,
                    **self._t001_replay_kwargs(
                        "S001", forbidden_pdb_accessions=("4ABC", "4HHB")
                    ),
                )

        # 3. #1598 (a): Helper-level routing checks for structural key/index paths
        # (ordinary note, nested same-name key, dotted key, and wrong descriptor index)
        restraint_sha_with_4a76 = "4a76" + ("b" * 60)
        rebuilt_exec_4a76 = copy.deepcopy(s001_bundle["executor_packet"])
        rebuilt_exec_4a76["artifacts"][2]["sha256"] = restraint_sha_with_4a76
        rebuilt_exec_4a76["allowed_restraints"][0]["sha256"] = (
            restraint_sha_with_4a76
        )
        rebuilt_exec_4a76 = _rehash_executor_packet(rebuilt_exec_4a76)
        fp_allowlist_4a76 = _build_verified_projection_fingerprint_allowlist(
            rebuilt_exec_4a76,
            packet_sha_field="executor_packet_sha256",
            alias_fields=(
                "executor_packet_id",
                "session_id",
                "target_id",
                "track_id",
            ),
        )
        self.assertIn(("artifacts", 2, "sha256"), fp_allowlist_4a76)
        self.assertIn(("allowed_restraints", 0, "sha256"), fp_allowlist_4a76)

        _screen_executor_packet_content(
            rebuilt_exec_4a76,
            refiner_ids=priv_audit_s001["refiner_ids"],
            trajectory_id=priv_audit_s001["trajectory_id"],
            repeat_of=priv_audit_s001["repeat_of"],
            frozen_input_bundle_sha256=priv_audit_s001[
                "frozen_input_bundle_sha256"
            ],
            forbidden_identity_tokens=(),
            allowed_fingerprint_values_by_path=fp_allowlist_4a76,
            forbidden_accessions_upper={"4A76"},
            context="executor_packet_doc",
        )

        # Ordinary note rejects
        note_leak_doc = copy.deepcopy(rebuilt_exec_4a76)
        note_leak_doc["epistemic_limits_note"] = (
            f"{note_leak_doc['epistemic_limits_note']} {restraint_sha_with_4a76}"
        )
        with self.assertRaisesRegex(
            ValueError,
            r"executor_packet_doc\.epistemic_limits_note.*exposes forbidden PDB accession '4A76'",
        ):
            _screen_executor_packet_content(
                note_leak_doc,
                refiner_ids=priv_audit_s001["refiner_ids"],
                trajectory_id=priv_audit_s001["trajectory_id"],
                repeat_of=priv_audit_s001["repeat_of"],
                frozen_input_bundle_sha256=priv_audit_s001[
                    "frozen_input_bundle_sha256"
                ],
                forbidden_identity_tokens=(),
                allowed_fingerprint_values_by_path=fp_allowlist_4a76,
                forbidden_accessions_upper={"4A76"},
                context="executor_packet_doc",
            )

        # Nested same-name field untrusted.sha256 rejects
        nested_same_name_doc = copy.deepcopy(rebuilt_exec_4a76)
        nested_same_name_doc["redaction_obligations"][
            "standard_r_free_score_redaction"
        ]["sha256"] = restraint_sha_with_4a76
        with self.assertRaisesRegex(
            ValueError,
            r"executor_packet_doc\.redaction_obligations\.standard_r_free_score_redaction\.sha256.*exposes forbidden PDB accession '4A76'",
        ):
            _screen_executor_packet_content(
                nested_same_name_doc,
                refiner_ids=priv_audit_s001["refiner_ids"],
                trajectory_id=priv_audit_s001["trajectory_id"],
                repeat_of=priv_audit_s001["repeat_of"],
                frozen_input_bundle_sha256=priv_audit_s001[
                    "frozen_input_bundle_sha256"
                ],
                forbidden_identity_tokens=(),
                allowed_fingerprint_values_by_path=fp_allowlist_4a76,
                forbidden_accessions_upper={"4A76"},
                context="executor_packet_doc",
            )

        # Dotted key untrusted["note.sha256"] rejects
        dotted_key_doc = copy.deepcopy(rebuilt_exec_4a76)
        dotted_key_doc["redaction_obligations"][
            "standard_r_free_score_redaction"
        ]["note.sha256"] = restraint_sha_with_4a76
        with self.assertRaisesRegex(
            ValueError,
            r"executor_packet_doc\.redaction_obligations\.standard_r_free_score_redaction\.note\.sha256.*exposes forbidden PDB accession '4A76'",
        ):
            _screen_executor_packet_content(
                dotted_key_doc,
                refiner_ids=priv_audit_s001["refiner_ids"],
                trajectory_id=priv_audit_s001["trajectory_id"],
                repeat_of=priv_audit_s001["repeat_of"],
                frozen_input_bundle_sha256=priv_audit_s001[
                    "frozen_input_bundle_sha256"
                ],
                forbidden_identity_tokens=(),
                allowed_fingerprint_values_by_path=fp_allowlist_4a76,
                forbidden_accessions_upper={"4A76"},
                context="executor_packet_doc",
            )

        # Wrong descriptor index (artifacts[0]["sha256"] or starting_model_sha256) rejects
        wrong_idx_doc = copy.deepcopy(rebuilt_exec_4a76)
        wrong_idx_doc["artifacts"][0]["sha256"] = restraint_sha_with_4a76
        with self.assertRaisesRegex(
            ValueError,
            r"executor_packet_doc\.artifacts\[0\]\.sha256.*exposes forbidden PDB accession '4A76'",
        ):
            _screen_executor_packet_content(
                wrong_idx_doc,
                refiner_ids=priv_audit_s001["refiner_ids"],
                trajectory_id=priv_audit_s001["trajectory_id"],
                repeat_of=priv_audit_s001["repeat_of"],
                frozen_input_bundle_sha256=priv_audit_s001[
                    "frozen_input_bundle_sha256"
                ],
                forbidden_identity_tokens=(),
                allowed_fingerprint_values_by_path=fp_allowlist_4a76,
                forbidden_accessions_upper={"4A76"},
                context="executor_packet_doc",
            )

        wrong_top_sha_doc = copy.deepcopy(rebuilt_exec_4a76)
        wrong_top_sha_doc["starting_model_sha256"] = restraint_sha_with_4a76
        with self.assertRaisesRegex(
            ValueError,
            r"executor_packet_doc\.starting_model_sha256.*exposes forbidden PDB accession '4A76'",
        ):
            _screen_executor_packet_content(
                wrong_top_sha_doc,
                refiner_ids=priv_audit_s001["refiner_ids"],
                trajectory_id=priv_audit_s001["trajectory_id"],
                repeat_of=priv_audit_s001["repeat_of"],
                frozen_input_bundle_sha256=priv_audit_s001[
                    "frozen_input_bundle_sha256"
                ],
                forbidden_identity_tokens=(),
                allowed_fingerprint_values_by_path=fp_allowlist_4a76,
                forbidden_accessions_upper={"4A76"},
                context="executor_packet_doc",
            )

        # 4. #1598 (b): Self-contained genuine bytes/hash end-to-end coverage:
        # Neutral restraint bytes b"data_comp_LIG\n_chem_comp_atom.comp_id LIG\n_chem_comp_atom.atom_id C1\n"
        # have genuine SHA-256 4a7673f6412bfb4d6f8e38dccf2ca56920b3fc67b3556b1abf60cd1327264b5c
        genuine_4a76_cif_bytes = (
            b"data_comp_LIG\n"
            b"_chem_comp_atom.comp_id LIG\n"
            b"_chem_comp_atom.atom_id C1\n"
        )
        genuine_4a76_sha = hashlib.sha256(genuine_4a76_cif_bytes).hexdigest()
        self.assertEqual(
            genuine_4a76_sha,
            "4a7673f6412bfb4d6f8e38dccf2ca56920b3fc67b3556b1abf60cd1327264b5c",
        )
        genuine_4a76_targets = copy.deepcopy(self.target_inputs)
        genuine_4a76_targets["T001"]["allowed_restraint_bytes_by_id"] = {
            "lig_t001": genuine_4a76_cif_bytes
        }
        genuine_4a76_targets["T001"]["allowed_restraints"] = [
            {
                "restraint_id": "lig_t001",
                "relpath": "restraints/lig_t001.cif",
                "sha256": genuine_4a76_sha,
                "byte_length": len(genuine_4a76_cif_bytes),
            }
        ]
        genuine_4a76_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_genuine_fingerprint_restraint",
                independent_authority=self.authority,
                target_inputs_by_id=genuine_4a76_targets,
                refiner_qualifications=self.qualifications,
                forbidden_pdb_accessions=("4A76", "4HHB"),
            )
        )
        genuine_4a76_seal = build_rsleep_custodian_seal(
            seal_id="seal_t001_genuine_fingerprint_restraint",
            target_id="T001",
            custodian_id=self.custodian_id,
            seal_nonce="nonce_t001_genuine_fingerprint_restraint",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.t001_parent_mtz_bytes,
            common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
            starting_model_bytes=genuine_4a76_targets["T001"][
                "starting_model_bytes"
            ],
            comparative_schedule=genuine_4a76_contract[
                "schedules_by_target_id"
            ]["T001"],
            allowed_restraints=genuine_4a76_targets["T001"][
                "allowed_restraints"
            ],
            allowed_restraint_bytes_by_id=genuine_4a76_targets["T001"][
                "allowed_restraint_bytes_by_id"
            ],
            plan_receipt=self.t001_plan_receipt,
            transformation_manifest=self.t001_transformation_manifest,
        )
        genuine_4a76_kwargs = self._t001_replay_kwargs(
            "S001",
            allocation_contract=genuine_4a76_contract,
            target_inputs_by_id=genuine_4a76_targets,
            custodian_seal=genuine_4a76_seal,
            forbidden_pdb_accessions=("4A76", "4HHB"),
        )
        genuine_4a76_bundle = build_human_session_packet_projections(
            **genuine_4a76_kwargs
        )
        self.assertEqual(
            genuine_4a76_bundle["executor_packet"]["artifacts"][2]["sha256"],
            genuine_4a76_sha,
        )
        self.assertEqual(
            verify_human_executor_packet_projection(
                genuine_4a76_bundle["executor_packet"], **genuine_4a76_kwargs
            ),
            genuine_4a76_bundle["executor_packet"],
        )
        self.assertEqual(
            verify_human_assessor_packet_projection(
                genuine_4a76_bundle["assessor_packet"], **genuine_4a76_kwargs
            ),
            genuine_4a76_bundle["assessor_packet"],
        )
        self.assertEqual(
            verify_human_session_packet_projections(
                genuine_4a76_bundle, **genuine_4a76_kwargs
            ),
            genuine_4a76_bundle,
        )

        # Mutate wrong structural field/index with genuine_4a76_sha, rehash packet,
        # and verify against unchanged authoritative sources -> rejected by '4A76' screen
        for mutate_fn, expected_4a76_err in (
            (
                lambda d: d["artifacts"][0].__setitem__(
                    "sha256", genuine_4a76_sha
                ),
                r"artifacts\[0\]\.sha256.*exposes forbidden PDB accession '4A76'",
            ),
            (
                lambda d: d.__setitem__(
                    "starting_model_sha256", genuine_4a76_sha
                ),
                r"starting_model_sha256.*exposes forbidden PDB accession '4A76'",
            ),
            (
                lambda d: d.__setitem__(
                    "epistemic_limits_note",
                    f"{d['epistemic_limits_note']} {genuine_4a76_sha}",
                ),
                r"epistemic_limits_note.*exposes forbidden PDB accession '4A76'",
            ),
        ):
            bad_4a76_exec = copy.deepcopy(
                genuine_4a76_bundle["executor_packet"]
            )
            mutate_fn(bad_4a76_exec)
            bad_4a76_exec = _rehash_executor_packet(bad_4a76_exec)
            with self.assertRaisesRegex(ValueError, expected_4a76_err):
                verify_human_executor_packet_projection(
                    bad_4a76_exec, **genuine_4a76_kwargs
                )

            bad_4a76_assessor = copy.deepcopy(
                genuine_4a76_bundle["assessor_packet"]
            )
            mutate_fn(bad_4a76_assessor)
            bad_4a76_assessor = _rehash_assessor_packet(bad_4a76_assessor)
            with self.assertRaisesRegex(ValueError, expected_4a76_err):
                verify_human_assessor_packet_projection(
                    bad_4a76_assessor, **genuine_4a76_kwargs
                )

        # 5. #1584: Component-aware role screen on both executor and assessor packets
        # rejects 'models/repeat_start.pdb' and 'models/primary/start.pdb' with explicit role
        # diagnostic while accepting benign 'restraints/overlapping_atoms/ligand.cif'
        for role_relpath in (
            "models/repeat_start.pdb",
            "models/primary/start.pdb",
        ):
            role_exec = copy.deepcopy(s073_bundle["executor_packet"])
            role_exec["starting_model_relpath"] = role_relpath
            role_exec = _rehash_executor_packet(role_exec)
            with self.assertRaisesRegex(
                ValueError, "embeds unblinded session role or repeat token"
            ):
                verify_human_executor_packet_projection(
                    role_exec, **self._t001_replay_kwargs("S073")
                )

            role_assessor = copy.deepcopy(s073_bundle["assessor_packet"])
            role_assessor["starting_model_relpath"] = role_relpath
            role_assessor = _rehash_assessor_packet(role_assessor)
            with self.assertRaisesRegex(
                ValueError, "embeds unblinded session role or repeat token"
            ):
                verify_human_assessor_packet_projection(
                    role_assessor, **self._t001_replay_kwargs("S073")
                )

        benign_exec_doc = copy.deepcopy(s001_bundle["executor_packet"])
        benign_exec_doc["starting_model_relpath"] = (
            "restraints/overlapping_atoms/ligand.cif"
        )
        _screen_executor_packet_content(
            benign_exec_doc,
            refiner_ids=priv_audit_s001["refiner_ids"],
            trajectory_id=priv_audit_s001["trajectory_id"],
            repeat_of=priv_audit_s001["repeat_of"],
            frozen_input_bundle_sha256=priv_audit_s001[
                "frozen_input_bundle_sha256"
            ],
            forbidden_identity_tokens=priv_audit_s001[
                "private_identity_authority_audit"
            ]["derived_forbidden_identity_tokens"],
            allowed_fingerprint_values_by_path=exec_fp_s001,
            forbidden_accessions_upper=set(
                priv_audit_s001["private_identity_authority_audit"][
                    "derived_forbidden_pdb_accessions"
                ]
            ),
            context="executor_packet_doc",
        )

        # 6. #1603: Source-backed CIF starting model ('models/T001_starting_model.cif')
        # colliding with preserved neutral restraint path ('models/starting_model.cif' and
        # casefold 'models/STARTING_MODEL.cif') allocates 'models/starting_model_001.cif'
        # and replays coherently end-to-end
        mmcif_model_bytes = (
            b"data_model_neutral\n"
            b"_atom_site.group_PDB ATOM\n"
            b"_atom_site.id 1\n"
            b"_atom_site.type_symbol C\n"
            b"_atom_site.label_atom_id CA\n"
            b"_atom_site.label_comp_id ALA\n"
            b"_atom_site.label_asym_id A\n"
            b"_atom_site.label_seq_id 1\n"
            b"_atom_site.Cartn_x 10.000\n"
            b"_atom_site.Cartn_y 11.000\n"
            b"_atom_site.Cartn_z 12.000\n"
        )
        for rest_preserved_path in (
            "models/starting_model.cif",
            "models/STARTING_MODEL.cif",
        ):
            cif_col_targets = copy.deepcopy(self.target_inputs)
            cif_col_targets["T001"]["starting_model_bytes"] = mmcif_model_bytes
            cif_col_targets["T001"]["starting_model_relpath"] = (
                "models/T001_starting_model.cif"
            )
            cif_col_targets["T001"]["allowed_restraint_bytes_by_id"] = {
                "lig_neutral": genuine_4a76_cif_bytes
            }
            cif_col_targets["T001"]["allowed_restraints"] = [
                {
                    "restraint_id": "lig_neutral",
                    "relpath": rest_preserved_path,
                    "sha256": genuine_4a76_sha,
                    "byte_length": len(genuine_4a76_cif_bytes),
                }
            ]
            cif_col_contract = (
                build_private_human_allocation_and_schedule_contract(
                    contract_id="human_alloc_cif_model_restraint_path_col",
                    independent_authority=self.authority,
                    target_inputs_by_id=cif_col_targets,
                    refiner_qualifications=self.qualifications,
                    forbidden_pdb_accessions=self.forbidden_accessions,
                )
            )
            cif_col_seal = build_rsleep_custodian_seal(
                seal_id="seal_t001_cif_model_restraint_path_col",
                target_id="T001",
                custodian_id=self.custodian_id,
                seal_nonce="nonce_t001_cif_model_restraint_path_col",
                synthetic_hmac_key=self.hmac_key,
                parent_mtz_bytes=self.t001_parent_mtz_bytes,
                common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
                hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
                starting_model_bytes=mmcif_model_bytes,
                comparative_schedule=cif_col_contract["schedules_by_target_id"][
                    "T001"
                ],
                allowed_restraints=cif_col_targets["T001"][
                    "allowed_restraints"
                ],
                allowed_restraint_bytes_by_id=cif_col_targets["T001"][
                    "allowed_restraint_bytes_by_id"
                ],
                plan_receipt=self.t001_plan_receipt,
                transformation_manifest=self.t001_transformation_manifest,
            )
            cif_col_kwargs = self._t001_replay_kwargs(
                "S001",
                allocation_contract=cif_col_contract,
                target_inputs_by_id=cif_col_targets,
                custodian_seal=cif_col_seal,
            )
            cif_col_bundle = build_human_session_packet_projections(
                **cif_col_kwargs
            )
            self.assertEqual(
                cif_col_bundle["executor_packet"]["starting_model_relpath"],
                "models/starting_model_001.cif",
            )
            self.assertEqual(
                cif_col_bundle["executor_packet"]["allowed_restraints"][0][
                    "relpath"
                ],
                rest_preserved_path,
            )
            self.assertEqual(
                verify_human_session_packet_projections(
                    cif_col_bundle, **cif_col_kwargs
                ),
                cif_col_bundle,
            )

    def test_keyed_public_aliases_bijection_and_complete_identity_screening(
        self,
    ) -> None:
        # 1. Independent stdlib hmac.new recomputation of all 8 versioned HMAC alias envelopes
        # across S001 (primary on T001), S049 (overlap on T001), S073 (repeat of S001 on T001),
        # and S002 (primary on T002), plus pairwise distinctness across all 32 derived aliases
        s001_bundle = self._build_t001_session_bundle("S001")
        s049_bundle = self._build_t001_session_bundle("S049")
        s073_bundle = self._build_t001_session_bundle("S073")
        s002_bundle = build_human_session_packet_projections(
            **self._t002_replay_kwargs("S002")
        )

        all_derived_aliases: list[str] = []
        expected_prefix_by_aud_purpose = {
            ("executor", "packet_id"): "exec_pkt",
            ("executor", "session_id"): "exec_sess",
            ("executor", "target_id"): "exec_tgt",
            ("executor", "track_id"): "exec_trk",
            ("assessor", "packet_id"): "assessor_pkt",
            ("assessor", "session_id"): "assessor_sess",
            ("assessor", "target_id"): "assessor_tgt",
            ("assessor", "track_id"): "assessor_trk",
        }
        for sid, tid, bundle in (
            ("S001", "T001", s001_bundle),
            ("S049", "T001", s049_bundle),
            ("S073", "T001", s073_bundle),
            ("S002", "T002", s002_bundle),
        ):
            exec_pkt = bundle["executor_packet"]
            assessor_pkt = bundle["assessor_packet"]
            priv_audit = bundle["private_session_audit"]
            alias_bindings = priv_audit["public_alias_bindings"]
            self.assertEqual(
                alias_bindings["hmac_domain"], HUMAN_PUBLIC_ALIAS_HMAC_DOMAIN
            )
            self.assertEqual(alias_bindings["hex_chars"], 24)
            self.assertEqual(
                alias_bindings["identity_authority_normalized_sha256"],
                self.identity_authority_sha256,
            )
            self.assertEqual(
                alias_bindings["session_provenance_sha256"],
                priv_audit["session_provenance_sha256"],
            )

            envelopes = alias_bindings["envelopes"]
            for (aud, purpose), exp_prefix in expected_prefix_by_aud_purpose.items():
                env = envelopes[aud][purpose]
                self.assertEqual(env["domain"], HUMAN_PUBLIC_ALIAS_HMAC_DOMAIN)
                self.assertEqual(env["audience"], aud)
                self.assertEqual(env["purpose"], purpose)
                self.assertEqual(env["prefix"], exp_prefix)
                self.assertEqual(env["hex_chars"], 24)
                payload = env["payload"]
                self.assertEqual(payload["audience"], aud)
                self.assertEqual(payload["purpose"], purpose)
                self.assertEqual(
                    payload["identity_authority_normalized_sha256"],
                    self.identity_authority_sha256,
                )
                self.assertEqual(
                    payload["session_provenance_sha256"],
                    priv_audit["session_provenance_sha256"],
                )
                self.assertEqual(
                    payload["session_provenance"]["session_id"], sid
                )
                self.assertEqual(
                    payload["session_provenance"]["target_id"], tid
                )
                self.assertEqual(
                    payload["session_provenance"]["track_id"], "clean_null"
                )
                msg = canonical_json_bytes(
                    {
                        "domain": HUMAN_PUBLIC_ALIAS_HMAC_DOMAIN,
                        "payload": payload,
                    }
                )
                expected_hmac_hex = hmac.new(
                    self.hmac_key, msg, hashlib.sha256
                ).hexdigest()
                self.assertEqual(env["hmac_sha256"], expected_hmac_hex)
                expected_alias = f"{exp_prefix}_{expected_hmac_hex[:24]}"
                self.assertEqual(env["alias_id"], expected_alias)
                all_derived_aliases.append(expected_alias)

            self.assertEqual(
                exec_pkt["executor_packet_id"],
                envelopes["executor"]["packet_id"]["alias_id"],
            )
            self.assertEqual(
                exec_pkt["session_id"],
                envelopes["executor"]["session_id"]["alias_id"],
            )
            self.assertEqual(
                exec_pkt["target_id"],
                envelopes["executor"]["target_id"]["alias_id"],
            )
            self.assertEqual(
                exec_pkt["track_id"],
                envelopes["executor"]["track_id"]["alias_id"],
            )
            self.assertEqual(
                assessor_pkt["assessor_packet_id"],
                envelopes["assessor"]["packet_id"]["alias_id"],
            )
            self.assertEqual(
                assessor_pkt["target_id"],
                envelopes["assessor"]["target_id"]["alias_id"],
            )
            self.assertEqual(
                assessor_pkt["track_id"],
                envelopes["assessor"]["track_id"]["alias_id"],
            )
            self.assertNotIn("session_id", assessor_pkt)
            self.assertNotIn(
                envelopes["assessor"]["session_id"]["alias_id"].encode("ascii"),
                canonical_json_bytes(assessor_pkt),
            )

        self.assertEqual(len(all_derived_aliases), 32)
        self.assertEqual(len(set(all_derived_aliases)), 32)

        # Rehashed cross-audience and cross-purpose alias swap rejections
        s001_aliases = s001_bundle["private_session_audit"][
            "public_alias_bindings"
        ]
        for exec_field, swapped_val, expected_swap_err in (
            (
                "executor_packet_id",
                s001_aliases["assessor_packet_id"],
                "leaks forbidden identifier",
            ),
            (
                "session_id",
                s001_aliases["assessor_private_session_alias_id"],
                "leaks forbidden identifier",
            ),
            (
                "target_id",
                s001_aliases["assessor_target_id"],
                "leaks forbidden identifier",
            ),
            (
                "track_id",
                s001_aliases["assessor_track_id"],
                "leaks forbidden identifier",
            ),
            (
                "target_id",
                s001_aliases["executor_track_id"],
                "executor_packet_doc.target_id",
            ),
            (
                "track_id",
                s001_aliases["executor_target_id"],
                "executor_packet_doc.track_id",
            ),
            (
                "executor_packet_id",
                s001_aliases["executor_session_id"],
                "executor_packet_doc.executor_packet_id",
            ),
        ):
            swapped_exec = copy.deepcopy(s001_bundle["executor_packet"])
            swapped_exec[exec_field] = swapped_val
            swapped_exec = _rehash_executor_packet(swapped_exec)
            with self.assertRaisesRegex(ValueError, expected_swap_err):
                verify_human_executor_packet_projection(
                    swapped_exec,
                    **self._t001_replay_kwargs("S001"),
                )

        for assessor_field, swapped_val, expected_swap_err in (
            (
                "assessor_packet_id",
                s001_aliases["executor_packet_id"],
                "leaks forbidden identifier",
            ),
            (
                "target_id",
                s001_aliases["executor_target_id"],
                "leaks forbidden identifier",
            ),
            (
                "track_id",
                s001_aliases["executor_track_id"],
                "leaks forbidden identifier",
            ),
            (
                "assessor_packet_id",
                s001_aliases["assessor_private_session_alias_id"],
                "leaks forbidden identifier",
            ),
            (
                "target_id",
                s001_aliases["assessor_track_id"],
                "assessor_packet_doc.target_id",
            ),
            (
                "track_id",
                s001_aliases["assessor_target_id"],
                "assessor_packet_doc.track_id",
            ),
        ):
            swapped_assessor = copy.deepcopy(s001_bundle["assessor_packet"])
            swapped_assessor[assessor_field] = swapped_val
            swapped_assessor = _rehash_assessor_packet(swapped_assessor)
            with self.assertRaisesRegex(ValueError, expected_swap_err):
                verify_human_assessor_packet_projection(
                    swapped_assessor,
                    **self._t001_replay_kwargs("S001"),
                )

        # 2. Identity-authority format invariance (mapping vs compact JSON bytes vs pretty JSON bytes)
        # and alias change when a known label is added
        compact_auth_bytes = canonical_json_bytes(self.identity_authority)
        compact_auth_sha = hashlib.sha256(compact_auth_bytes).hexdigest()
        pretty_auth_bytes = json.dumps(
            self.identity_authority, ensure_ascii=False, indent=4
        ).encode("utf-8")
        pretty_auth_sha = hashlib.sha256(pretty_auth_bytes).hexdigest()
        self.assertNotEqual(compact_auth_sha, pretty_auth_sha)

        compact_bundle = build_human_session_packet_projections(
            **self._t001_replay_kwargs(
                "S001",
                independent_identity_authority=compact_auth_bytes,
                expected_identity_authority_sha256=compact_auth_sha,
            )
        )
        pretty_bundle = build_human_session_packet_projections(
            **self._t001_replay_kwargs(
                "S001",
                independent_identity_authority=pretty_auth_bytes,
                expected_identity_authority_sha256=pretty_auth_sha,
            )
        )
        self.assertEqual(
            compact_bundle["executor_packet"], s001_bundle["executor_packet"]
        )
        self.assertEqual(
            pretty_bundle["executor_packet"], s001_bundle["executor_packet"]
        )
        self.assertEqual(
            compact_bundle["assessor_packet"], s001_bundle["assessor_packet"]
        )
        self.assertEqual(
            pretty_bundle["assessor_packet"], s001_bundle["assessor_packet"]
        )
        self.assertEqual(
            pretty_bundle["private_session_audit"][
                "identity_authority_source_sha256"
            ],
            pretty_auth_sha,
        )
        self.assertEqual(
            pretty_bundle["private_session_audit"][
                "identity_authority_normalized_sha256"
            ],
            compact_auth_sha,
        )

        # Adding a known label changes identity_authority_normalized_sha256 and all public aliases
        modified_auth = copy.deepcopy(self.identity_authority)
        modified_auth["targets"][-1]["known_labels"].append(
            "syn_extra_label_t048"
        )
        modified_auth_sha = canonical_json_sha256(modified_auth)
        self.assertNotEqual(modified_auth_sha, self.identity_authority_sha256)
        modified_bundle = build_human_session_packet_projections(
            **self._t001_replay_kwargs(
                "S001",
                independent_identity_authority=modified_auth,
                expected_identity_authority_sha256=modified_auth_sha,
            )
        )
        for exec_k in (
            "executor_packet_id",
            "session_id",
            "target_id",
            "track_id",
        ):
            self.assertNotEqual(
                modified_bundle["executor_packet"][exec_k],
                s001_bundle["executor_packet"][exec_k],
            )
        for assessor_k in ("assessor_packet_id", "target_id", "track_id"):
            self.assertNotEqual(
                modified_bundle["assessor_packet"][assessor_k],
                s001_bundle["assessor_packet"][assessor_k],
            )

        # 3. Private-to-public 1-to-1 artifact descriptor bijection with two equal-byte restraints
        # plus one safe generic restraint, and rehashed bijection mutation negatives
        equal_cif_bytes = self.target_inputs["T001"][
            "allowed_restraint_bytes_by_id"
        ]["lig_t001"]
        cofactor_cif_bytes = (
            b"data_comp_neutral_cofactor\n"
            b"_chem_comp_atom.comp_id COF\n"
            b"_chem_comp_atom.atom_id C1\n"
        )
        multi_rest_targets = copy.deepcopy(self.target_inputs)
        multi_rest_targets["T001"]["allowed_restraint_bytes_by_id"] = {
            "lig_t001_a": equal_cif_bytes,
            "lig_t001_b": equal_cif_bytes,
            "lig_cofactor": cofactor_cif_bytes,
        }
        multi_rest_targets["T001"]["allowed_restraints"] = [
            {
                "restraint_id": "lig_cofactor",
                "relpath": "restraints/lig_cofactor.cif",
                "sha256": hashlib.sha256(cofactor_cif_bytes).hexdigest(),
                "byte_length": len(cofactor_cif_bytes),
            },
            {
                "restraint_id": "lig_t001_a",
                "relpath": "restraints/lig_t001_a.cif",
                "sha256": hashlib.sha256(equal_cif_bytes).hexdigest(),
                "byte_length": len(equal_cif_bytes),
            },
            {
                "restraint_id": "lig_t001_b",
                "relpath": "restraints/lig_t001_b.cif",
                "sha256": hashlib.sha256(equal_cif_bytes).hexdigest(),
                "byte_length": len(equal_cif_bytes),
            },
        ]
        multi_rest_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_multi_rest_bijection",
                independent_authority=self.authority,
                target_inputs_by_id=multi_rest_targets,
                refiner_qualifications=self.qualifications,
                forbidden_pdb_accessions=self.forbidden_accessions,
            )
        )
        multi_rest_seal = build_rsleep_custodian_seal(
            seal_id="seal_t001_multi_rest_bijection",
            target_id="T001",
            custodian_id=self.custodian_id,
            seal_nonce="nonce_t001_multi_rest_bijection",
            synthetic_hmac_key=self.hmac_key,
            parent_mtz_bytes=self.t001_parent_mtz_bytes,
            common_analysis_derivative_bytes=self.t001_deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=self.t001_ctrl_mtz_bytes,
            starting_model_bytes=multi_rest_targets["T001"][
                "starting_model_bytes"
            ],
            comparative_schedule=multi_rest_contract["schedules_by_target_id"][
                "T001"
            ],
            allowed_restraints=multi_rest_targets["T001"]["allowed_restraints"],
            allowed_restraint_bytes_by_id=multi_rest_targets["T001"][
                "allowed_restraint_bytes_by_id"
            ],
            plan_receipt=self.t001_plan_receipt,
            transformation_manifest=self.t001_transformation_manifest,
        )
        multi_rest_kwargs = self._t001_replay_kwargs(
            "S001",
            allocation_contract=multi_rest_contract,
            target_inputs_by_id=multi_rest_targets,
            custodian_seal=multi_rest_seal,
        )
        multi_bundle = build_human_session_packet_projections(
            **multi_rest_kwargs
        )
        self.assertEqual(
            verify_human_session_packet_projections(
                multi_bundle, **multi_rest_kwargs
            ),
            multi_bundle,
        )
        pub_rids = [
            r["restraint_id"]
            for r in multi_bundle["executor_packet"]["allowed_restraints"]
        ]
        self.assertEqual(pub_rids, ["lig_001", "lig_002", "lig_cofactor"])
        bindings = multi_bundle["private_session_audit"][
            "private_to_public_artifact_bindings"
        ]
        self.assertEqual(len(bindings), 5)
        self.assertEqual(
            [
                (
                    b["original_restraint_id"],
                    b["public_restraint_id"],
                    b["original_relpath"],
                    b["public_relpath"],
                )
                for b in bindings
                if b["role"] == "allowed_restraint"
            ],
            [
                (
                    "lig_t001_a",
                    "lig_001",
                    "restraints/lig_t001_a.cif",
                    "restraints/lig_001.cif",
                ),
                (
                    "lig_t001_b",
                    "lig_002",
                    "restraints/lig_t001_b.cif",
                    "restraints/lig_002.cif",
                ),
                (
                    "lig_cofactor",
                    "lig_cofactor",
                    "restraints/lig_cofactor.cif",
                    "restraints/lig_cofactor.cif",
                ),
            ],
        )

        # Rehashed bijection mutation negatives on private_session_audit
        # (a) Missing binding entry
        missing_bind_bundle = copy.deepcopy(multi_bundle)
        missing_bind_bundle["private_session_audit"][
            "private_to_public_artifact_bindings"
        ].pop()
        missing_bind_bundle["private_session_audit"] = _rehash_private_audit(
            missing_bind_bundle["private_session_audit"]
        )
        with self.assertRaisesRegex(
            ValueError, "missing or extra artifact binding"
        ):
            verify_human_session_packet_projections(
                missing_bind_bundle, **multi_rest_kwargs
            )

        # (b) Two public descriptors bound to the same original restraint (equal-byte collapse)
        dup_orig_bundle = copy.deepcopy(multi_bundle)
        dup_orig_bundle["private_session_audit"][
            "private_to_public_artifact_bindings"
        ][3]["original_restraint_id"] = "lig_t001_a"
        dup_orig_bundle["private_session_audit"][
            "private_to_public_artifact_bindings"
        ][3]["original_relpath"] = "restraints/lig_t001_a.cif"
        dup_orig_bundle["private_session_audit"] = _rehash_private_audit(
            dup_orig_bundle["private_session_audit"]
        )
        with self.assertRaisesRegex(
            ValueError, "1-to-1 bijection.*duplicate original_relpath"
        ):
            verify_human_session_packet_projections(
                dup_orig_bundle, **multi_rest_kwargs
            )

        # (c) Two original descriptors bound to the same public relpath
        dup_pub_bundle = copy.deepcopy(multi_bundle)
        dup_pub_bundle["private_session_audit"][
            "private_to_public_artifact_bindings"
        ][3]["public_relpath"] = "restraints/lig_001.cif"
        dup_pub_bundle["private_session_audit"] = _rehash_private_audit(
            dup_pub_bundle["private_session_audit"]
        )
        with self.assertRaisesRegex(
            ValueError, "1-to-1 bijection.*duplicate public_relpath"
        ):
            verify_human_session_packet_projections(
                dup_pub_bundle, **multi_rest_kwargs
            )

        # (d) Swapped original restraint bindings
        swapped_bind_bundle = copy.deepcopy(multi_bundle)
        b2 = swapped_bind_bundle["private_session_audit"][
            "private_to_public_artifact_bindings"
        ][2]
        b3 = swapped_bind_bundle["private_session_audit"][
            "private_to_public_artifact_bindings"
        ][3]
        b2["original_restraint_id"], b3["original_restraint_id"] = (
            b3["original_restraint_id"],
            b2["original_restraint_id"],
        )
        b2["original_relpath"], b3["original_relpath"] = (
            b3["original_relpath"],
            b2["original_relpath"],
        )
        swapped_bind_bundle["private_session_audit"] = _rehash_private_audit(
            swapped_bind_bundle["private_session_audit"]
        )
        with self.assertRaisesRegex(
            ValueError, "swapped or altered descriptor binding"
        ):
            verify_human_session_packet_projections(
                swapped_bind_bundle, **multi_rest_kwargs
            )

        # (e) Altered role, sha256, byte_length, or unsafe public_relpath in binding
        for mut_field, mut_val, mut_err in (
            ("role", "starting_model", r"private_to_public_artifact_bindings\[2\]\.role"),
            ("sha256", "f" * 64, r"private_to_public_artifact_bindings\[2\]\.sha256"),
            ("byte_length", 99999, r"private_to_public_artifact_bindings\[2\]\.byte_length"),
            ("public_relpath", "../escape.cif", "public_relpath"),
        ):
            mut_bind_bundle = copy.deepcopy(multi_bundle)
            mut_bind_bundle["private_session_audit"][
                "private_to_public_artifact_bindings"
            ][2][mut_field] = mut_val
            mut_bind_bundle["private_session_audit"] = _rehash_private_audit(
                mut_bind_bundle["private_session_audit"]
            )
            with self.assertRaisesRegex(ValueError, mut_err):
                verify_human_session_packet_projections(
                    mut_bind_bundle, **multi_rest_kwargs
                )

        # 4. Complete known-identity screening across all derived categories, nested keys/strings,
        # fixed public text (epistemic_limits_note, stage3_status, schema), Unicode casefold,
        # and hex-shaped untrusted known labels ("deadbeef" * 8 and "cafebabe1234567890abcdef")
        hex64_label = "deadbeef" * 8
        hex24_label = "cafebabe1234567890abcdef"
        rich_identity_auth = copy.deepcopy(self.identity_authority)
        rich_identity_auth["targets"][0]["known_labels"].extend(
            ["Straße", hex64_label, hex24_label]
        )
        rich_identity_sha = canonical_json_sha256(rich_identity_auth)
        rich_s073_kwargs = self._t001_replay_kwargs(
            "S073",
            independent_identity_authority=rich_identity_auth,
            expected_identity_authority_sha256=rich_identity_sha,
        )
        rich_s073_bundle = build_human_session_packet_projections(
            **rich_s073_kwargs
        )

        for leaked_snippet, expected_tok_re in (
            ("T001", "leaks forbidden identifier.*'T001'"),
            ("T042", "leaks forbidden identifier.*'T042'"),
            (
                "syn_target_label_001",
                "leaks forbidden identifier.*'syn_target_label_001'",
            ),
            (
                "syn_construct_alias_042",
                "leaks forbidden identifier.*'syn_construct_alias_042'",
            ),
            ("2A01", "forbidden PDB accession '2A01'"),
            ("3A02", "forbidden PDB accession '3A02'"),
            ("1ABC", "forbidden PDB accession '1ABC'"),
            ("R01", "leaks forbidden identifier.*'R01'"),
            ("R02", "leaks forbidden identifier.*'R02'"),
            ("R01suffix", "leaks forbidden identifier.*'R01'"),
            (
                "syn_crystallographer_panel_beta",
                "leaks forbidden identifier.*'syn_crystallographer_panel_beta'",
            ),
            ("att_panel_01", "leaks forbidden identifier.*'att_panel_01'"),
            ("att_panel_03", "leaks forbidden identifier.*'att_panel_03'"),
            ("S073", "leaks forbidden identifier.*'S073'"),
            ("S049", "leaks forbidden identifier.*'S049'"),
            ("S001", "leaks forbidden identifier.*'S001'"),
            ("clean_null", "leaks forbidden identifier.*'clean_null'"),
            (
                "traj_T002_arm2_S002",
                "leaks forbidden identifier.*('S002'|'T002'|'traj_T002_arm2_S002')",
            ),
            (
                "traj_T048_arm_1a",
                "leaks forbidden identifier.*('T048'|'traj_T048_arm_1a')",
            ),
            ("STRASSE", "leaks forbidden identifier.*'Straße'"),
            (hex64_label, f"leaks forbidden identifier.*'{hex64_label}'"),
            (hex24_label, f"leaks forbidden identifier.*'{hex24_label}'"),
        ):
            for fixed_field in (
                "epistemic_limits_note",
                "stage3_status",
                "schema",
                "starting_model_relpath",
            ):
                mut_exec = copy.deepcopy(rich_s073_bundle["executor_packet"])
                mut_exec[fixed_field] = (
                    f"models/leak_{leaked_snippet}.pdb"
                    if fixed_field == "starting_model_relpath"
                    else f"{mut_exec[fixed_field]} [{leaked_snippet}]"
                )
                mut_exec = _rehash_executor_packet(mut_exec)
                with self.assertRaisesRegex(ValueError, expected_tok_re):
                    verify_human_executor_packet_projection(
                        mut_exec, **rich_s073_kwargs
                    )

                mut_assessor = copy.deepcopy(
                    rich_s073_bundle["assessor_packet"]
                )
                mut_assessor[fixed_field] = (
                    f"models/leak_{leaked_snippet}.pdb"
                    if fixed_field == "starting_model_relpath"
                    else f"{mut_assessor[fixed_field]} [{leaked_snippet}]"
                )
                mut_assessor = _rehash_assessor_packet(mut_assessor)
                with self.assertRaisesRegex(ValueError, expected_tok_re):
                    verify_human_assessor_packet_projection(
                        mut_assessor, **rich_s073_kwargs
                    )

        # Hex-shaped untrusted known labels inside starting_model_sha256 and assessor_packet_id
        # are rejected by identity screening (no _HEX64_RE or _ASSESSOR_PKT_ID_RE shape exemption)
        hex_sha_exec = copy.deepcopy(rich_s073_bundle["executor_packet"])
        hex_sha_exec["starting_model_sha256"] = hex64_label
        hex_sha_exec = _rehash_executor_packet(hex_sha_exec)
        with self.assertRaisesRegex(
            ValueError, f"leaks forbidden identifier.*'{hex64_label}'"
        ):
            verify_human_executor_packet_projection(
                hex_sha_exec, **rich_s073_kwargs
            )

        hex_pkt_assessor = copy.deepcopy(rich_s073_bundle["assessor_packet"])
        hex_pkt_assessor["assessor_packet_id"] = f"assessor_pkt_{hex24_label}"
        hex_pkt_assessor = _rehash_assessor_packet(hex_pkt_assessor)
        with self.assertRaisesRegex(
            ValueError, f"leaks forbidden identifier.*'{hex24_label}'"
        ):
            verify_human_assessor_packet_projection(
                hex_pkt_assessor, **rich_s073_kwargs
            )


class HumanIdentityAuthorityAndArtifactScreeningHelperTests(unittest.TestCase):
    """Hermetic unit tests for Stage 3 independent identity authority validation and artifact byte/text screening helpers (Task 3386 / Task 3443 / #1585 / #1586 / #1591-#1594)."""

    allocation_contract: dict[str, Any]
    identity_authority: dict[str, Any]
    neutral_mtz_bytes: bytes
    neutral_model_bytes: bytes
    neutral_restraints_by_id: dict[str, bytes]

    @classmethod
    def setUpClass(cls) -> None:
        cls.allocation_contract = (
            build_private_human_allocation_and_schedule_contract(
                contract_id="human_alloc_task3386_helper_v1",
                independent_authority=_make_unbalanced_2975_authority(),
                target_inputs_by_id=_make_target_inputs_by_id(),
                refiner_qualifications=_make_refiner_qualifications(),
            )
        )
        cls.identity_authority = _make_independent_identity_authority()
        neutral_parent_mtz = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            include_ancillary_columns=True,
            cell_params=(40.0, 50.0, 60.0, 90.0, 90.0, 90.0),
            title_card="TITLE synthetic_neutral_fixture",
        )
        cls.neutral_mtz_bytes = transform_rsleep_mtz_derivative(
            neutral_parent_mtz,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )["common_analysis_derivative_bytes"]
        cls.neutral_model_bytes = (
            b"CRYST1   40.000   50.000   60.000  90.00  90.00  90.00 P 1           1\n"
            b"ATOM      1  N   ALA A   1      10.000  11.000  12.000  1.00 20.00           N\n"
            b"ATOM      2  CA  ALA A   1      11.200  11.500  12.400  1.00 20.00           C\n"
            b"END\n"
        )
        cls.neutral_restraints_by_id = {
            "lig_neutral": (
                b"data_comp_lig_neutral\n"
                b"_chem_comp_atom.comp_id lig_neutral\n"
                b"_chem_comp_atom.atom_id C1\n"
            )
        }

    def test_identity_authority_positive_validation_source_pinning_and_complete_denylist_derivation(
        self,
    ) -> None:
        canonical_bytes = canonical_json_bytes(self.identity_authority)
        pretty_bytes = (
            b"{\n  "
            + canonical_bytes[1:-1].replace(b",", b",\n  ")
            + b"\n}\n"
        )
        self.assertNotEqual(
            hashlib.sha256(canonical_bytes).hexdigest(),
            hashlib.sha256(pretty_bytes).hexdigest(),
        )

        from_map = validate_and_derive_human_identity_authority(
            self.identity_authority,
            verified_allocation_contract=self.allocation_contract,
            expected_identity_authority_sha256=hashlib.sha256(
                canonical_bytes
            ).hexdigest(),
            supplementary_forbidden_pdb_accessions=("9ZZZ",),
        )
        from_pretty_bytes = validate_and_derive_human_identity_authority(
            pretty_bytes,
            verified_allocation_contract=self.allocation_contract,
            expected_identity_authority_sha256=hashlib.sha256(
                pretty_bytes
            ).hexdigest(),
            supplementary_forbidden_pdb_accessions=("9ZZZ",),
        )

        # Source carrier hash pins actual supplied bytes vs mapping canonical bytes,
        # while normalized content hash is format-independent and identical
        self.assertEqual(
            from_map["source_carrier_kind"], "mapping_canonical_json_bytes"
        )
        self.assertEqual(
            from_pretty_bytes["source_carrier_kind"], "raw_utf8_json_bytes"
        )
        self.assertEqual(
            from_map["identity_authority_source_sha256"],
            hashlib.sha256(canonical_bytes).hexdigest(),
        )
        self.assertEqual(
            from_pretty_bytes["identity_authority_source_sha256"],
            hashlib.sha256(pretty_bytes).hexdigest(),
        )
        self.assertEqual(
            from_map["identity_authority_normalized_sha256"],
            from_pretty_bytes["identity_authority_normalized_sha256"],
        )
        self.assertIsInstance(from_pretty_bytes["private_source_json_text"], str)
        self.assertEqual(
            from_pretty_bytes["private_source_json_text"],
            pretty_bytes.decode("utf-8"),
        )
        self.assertFalse(from_map["real_world_identity_or_anonymity_verified"])

        # Complete derived denylist includes target/refiner labels, PDB codes, all 48 targets,
        # all 3 refiners, all refiner qualification attestation IDs, all 84 sessions, repeat_of IDs,
        # track IDs, and all human + computational scheduled trajectory IDs, without bare arm number '2'
        self.assertEqual(len(from_map["derived_allocation_target_ids"]), 48)
        self.assertEqual(
            from_map["derived_allocation_refiner_ids"], ["R01", "R02", "R03"]
        )
        self.assertEqual(
            from_map["derived_refiner_qualification_attestation_ids"],
            ["att_panel_01", "att_panel_02", "att_panel_03"],
        )
        self.assertEqual(len(from_map["derived_allocation_session_ids"]), 84)
        self.assertEqual(
            len(from_map["derived_allocation_repeat_of_session_ids"]), 12
        )
        self.assertIn("clean_null", from_map["derived_allocation_track_ids"])
        # 48 targets * 5 computational arms = 240 computational trajectories + 84 human = 324 total
        self.assertEqual(
            len(from_map["derived_computational_trajectory_ids"]), 240
        )
        self.assertEqual(len(from_map["derived_human_trajectory_ids"]), 84)
        self.assertEqual(
            len(from_map["derived_scheduled_trajectory_ids"]), 324
        )
        self.assertIn("9ZZZ", from_map["derived_forbidden_pdb_accessions"])
        self.assertEqual(
            from_map["targets_by_id"]["T001"]["pdb_accessions"], ["2A01"]
        )
        self.assertEqual(
            from_map["targets_by_id"]["T048"]["pdb_accessions"], []
        )

        token_set_casefold = {
            t.casefold() for t in from_map["derived_forbidden_identity_tokens"]
        }
        for expected_tok in (
            "syn_target_label_001",
            "syn_construct_alias_048",
            "syn_crystallographer_panel_alpha",
            "syn_refiner_handle_gamma",
            "att_panel_01",
            "att_panel_03",
            "2A01",
            "9ZZZ",
            "T001",
            "T048",
            "R01",
            "R03",
            "S001",
            "S049",
            "S073",
            "clean_null",
            "traj_T001_arm2_S001",
            "traj_T001_arm_1a",
            "traj_T001_arm_3b-plus-readyset",
            "traj_T048_arm_1b",
        ):
            self.assertIn(expected_tok.casefold(), token_set_casefold)
        self.assertNotIn("2", token_set_casefold)

    def test_identity_authority_rejects_missing_extra_duplicate_malformed_and_wrong_pin(
        self,
    ) -> None:
        canonical_bytes = canonical_json_bytes(self.identity_authority)
        pretty_bytes = (
            b"{\n  "
            + canonical_bytes[1:-1].replace(b",", b",\n  ")
            + b"\n}\n"
        )

        # Wrong pin (including passing normalized SHA against pretty-printed raw bytes)
        with self.assertRaisesRegex(
            ValueError, "identity_authority_source_sha256"
        ):
            validate_and_derive_human_identity_authority(
                pretty_bytes,
                verified_allocation_contract=self.allocation_contract,
                expected_identity_authority_sha256=hashlib.sha256(
                    canonical_bytes
                ).hexdigest(),
            )

        # Duplicate JSON keys in raw bytes
        dup_key_bytes = (
            b'{"schema":"phenix_stage3_private_identity_authority_v1",'
            b'"schema":"phenix_stage3_private_identity_authority_v1",'
            b'"synthetic_fixture":true,"targets":[],"refiners":[]}'
        )
        with self.assertRaisesRegex(ValueError, "Duplicate JSON object key"):
            validate_and_derive_human_identity_authority(
                dup_key_bytes,
                verified_allocation_contract=self.allocation_contract,
            )

        # Missing or extra target_id
        missing_target_auth = copy.deepcopy(self.identity_authority)
        missing_target_auth["targets"].pop()
        with self.assertRaisesRegex(
            ValueError, "exact verified allocation target_id set"
        ):
            validate_and_derive_human_identity_authority(
                missing_target_auth,
                verified_allocation_contract=self.allocation_contract,
            )

        extra_target_auth = copy.deepcopy(self.identity_authority)
        extra_target_auth["targets"].append(
            {
                "target_id": "T049",
                "known_labels": ["extra_lbl"],
                "pdb_accessions": [],
            }
        )
        with self.assertRaisesRegex(
            ValueError, "exact verified allocation target_id set"
        ):
            validate_and_derive_human_identity_authority(
                extra_target_auth,
                verified_allocation_contract=self.allocation_contract,
            )

        # Case-aliased or duplicate target_id
        case_alias_target_auth = copy.deepcopy(self.identity_authority)
        case_alias_target_auth["targets"][1]["target_id"] = "t001"
        with self.assertRaisesRegex(ValueError, "duplicated or case-aliased"):
            validate_and_derive_human_identity_authority(
                case_alias_target_auth,
                verified_allocation_contract=self.allocation_contract,
            )

        # Missing or extra refiner_id or case-aliased refiner_id
        missing_ref_auth = copy.deepcopy(self.identity_authority)
        missing_ref_auth["refiners"].pop()
        with self.assertRaisesRegex(
            ValueError, "exact verified allocation refiner_id set"
        ):
            validate_and_derive_human_identity_authority(
                missing_ref_auth,
                verified_allocation_contract=self.allocation_contract,
            )

        extra_ref_auth = copy.deepcopy(self.identity_authority)
        extra_ref_auth["refiners"].append(
            {"refiner_id": "R04", "known_labels": ["extra_ref"]}
        )
        with self.assertRaisesRegex(
            ValueError, "exact verified allocation refiner_id set"
        ):
            validate_and_derive_human_identity_authority(
                extra_ref_auth,
                verified_allocation_contract=self.allocation_contract,
            )

        case_alias_ref_auth = copy.deepcopy(self.identity_authority)
        case_alias_ref_auth["refiners"][1]["refiner_id"] = "r01"
        with self.assertRaisesRegex(ValueError, "duplicated or case-aliased"):
            validate_and_derive_human_identity_authority(
                case_alias_ref_auth,
                verified_allocation_contract=self.allocation_contract,
            )

        # Malformed, null, empty, string-as-list, or duplicate known_labels and pdb_accessions
        for bad_labels in (
            None,
            [],
            "string_not_list",
            [""],
            [None],
            [123],
            ["dup_lbl", "DUP_LBL"],
            ["Straße", "STRASSE"],
        ):
            bad_t_lbl = copy.deepcopy(self.identity_authority)
            bad_t_lbl["targets"][0]["known_labels"] = bad_labels
            with self.assertRaisesRegex(ValueError, "known_labels"):
                validate_and_derive_human_identity_authority(
                    bad_t_lbl,
                    verified_allocation_contract=self.allocation_contract,
                )
            bad_r_lbl = copy.deepcopy(self.identity_authority)
            bad_r_lbl["refiners"][0]["known_labels"] = bad_labels
            with self.assertRaisesRegex(ValueError, "known_labels"):
                validate_and_derive_human_identity_authority(
                    bad_r_lbl,
                    verified_allocation_contract=self.allocation_contract,
                )

        for bad_accs in (
            None,
            "1ABC",
            ["INVALID"],
            [None],
            ["1abc", "1ABC"],
        ):
            bad_t_acc = copy.deepcopy(self.identity_authority)
            bad_t_acc["targets"][0]["pdb_accessions"] = bad_accs
            with self.assertRaisesRegex(
                ValueError, "pdb_accessions|PDB accession"
            ):
                validate_and_derive_human_identity_authority(
                    bad_t_acc,
                    verified_allocation_contract=self.allocation_contract,
                )

        # Unknown fields or caller verdicts
        for extra_top_k, extra_top_v, err_pat in (
            ("unexpected_field", 1, "unsupported field"),
            ("verified", True, "forbidden caller verdict"),
            ("real_human_enrollment_verified", True, "must be False"),
            ("synthetic_fixture", False, "synthetic_fixture must be True"),
            ("schema", "wrong_schema", "schema"),
        ):
            bad_top = copy.deepcopy(self.identity_authority)
            bad_top[extra_top_k] = extra_top_v
            with self.assertRaisesRegex(ValueError, err_pat):
                validate_and_derive_human_identity_authority(
                    bad_top,
                    verified_allocation_contract=self.allocation_contract,
                )

        bad_target_extra = copy.deepcopy(self.identity_authority)
        bad_target_extra["targets"][0]["extra_key"] = "x"
        with self.assertRaisesRegex(ValueError, "unsupported field"):
            validate_and_derive_human_identity_authority(
                bad_target_extra,
                verified_allocation_contract=self.allocation_contract,
            )

        bad_ref_extra = copy.deepcopy(self.identity_authority)
        bad_ref_extra["refiners"][0]["pdb_accessions"] = []
        with self.assertRaisesRegex(ValueError, "unsupported field"):
            validate_and_derive_human_identity_authority(
                bad_ref_extra,
                verified_allocation_contract=self.allocation_contract,
            )

    def test_artifact_identity_screening_positive_and_pdb_cif_mtz_negatives(
        self,
    ) -> None:
        derived = validate_and_derive_human_identity_authority(
            self.identity_authority,
            verified_allocation_contract=self.allocation_contract,
            supplementary_forbidden_pdb_accessions=("4HHB",),
        )
        denylist_tokens = derived["derived_forbidden_identity_tokens"]
        denylist_accs = derived["derived_forbidden_pdb_accessions"]

        # 1. Neutral UTF-8 PDB model, neutral CIF restraint, and complete Gemmi MTZ pass
        summary = screen_delivered_artifacts_against_identity_denylist(
            common_analysis_derivative_bytes=self.neutral_mtz_bytes,
            starting_model_bytes=self.neutral_model_bytes,
            allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
            forbidden_identity_tokens=denylist_tokens,
            forbidden_pdb_accessions=denylist_accs,
        )
        self.assertTrue(summary["passed"])
        self.assertFalse(summary["binary_reflection_table_decoded_as_text"])
        self.assertFalse(summary["structural_or_pretraining_anonymity_proven"])
        self.assertEqual(
            summary["screened_allowed_restraint_ids"], ["lig_neutral"]
        )

        # 2. Starting-model PDB REMARK / coordinate text leaks (including concatenated R01suffix,
        # other-target ID, session ID, computational trajectory ID, and declared labels/accessions).
        # Under the full derived denylist, 'T001' precedes 'traj_T001_arm_1a' and is the registered
        # matching cause when 'traj_T001_arm_1a' is injected (#1594).
        for leaked_model_snippet, expected_token in (
            (
                b"REMARK 999 target=syn_target_label_001\n",
                "syn_target_label_001",
            ),
            (
                b"REMARK 999 refiner=syn_crystallographer_panel_alpha\n",
                "syn_crystallographer_panel_alpha",
            ),
            (b"REMARK 999 concat_id=R01suffix\n", "R01"),
            (b"REMARK 999 session_note:S073;\n", "S073"),
            (b"REMARK 999 other_target=T042\n", "T042"),
            (
                b"REMARK 999 comp_traj=traj_T001_arm_1a\n",
                "T001",
            ),
            (b"REMARK 999 accession=2a01_chainA\n", "2A01"),
        ):
            bad_model = leaked_model_snippet + self.neutral_model_bytes
            with self.assertRaisesRegex(
                ValueError,
                rf"artifact_identity_screening violation in starting_model\[starting_model\] \(utf8_coordinate_text\): raw artifact text/metadata exposes forbidden identity token '{expected_token}'",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                    starting_model_bytes=bad_model,
                    allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                    forbidden_identity_tokens=denylist_tokens,
                    forbidden_pdb_accessions=denylist_accs,
                )

        # 3. Restraint CIF comment, quoted value, data_ block header, and save_ frame header leaks
        for leaked_cif_bytes, expected_cif_token in (
            (
                b"# comment leaking syn_crystallographer_panel_beta\n"
                + self.neutral_restraints_by_id["lig_neutral"],
                "syn_crystallographer_panel_beta",
            ),
            (
                self.neutral_restraints_by_id["lig_neutral"]
                + b"_chem_comp.name 'quoted_syn_target_label_002_val'\n",
                "syn_target_label_002",
            ),
            (
                b"data_comp_R01suffix\n_chem_comp_atom.comp_id x\n",
                "R01",
            ),
            (
                b"data_comp_neutral\nsave_frame_S049\n_chem_comp_atom.comp_id x\nsave_\n",
                "S049",
            ),
        ):
            with self.assertRaisesRegex(
                ValueError,
                rf"artifact_identity_screening violation in allowed_restraint\[lig_neutral\] \(utf8_cif_text\): raw artifact text/metadata exposes forbidden identity token '{expected_cif_token}'",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                    starting_model_bytes=self.neutral_model_bytes,
                    allowed_restraint_bytes_by_id={
                        "lig_neutral": leaked_cif_bytes
                    },
                    forbidden_identity_tokens=denylist_tokens,
                    forbidden_pdb_accessions=denylist_accs,
                )

        # 4. Derivative MTZ decoded TITLE card (including quoted token) and dataset metadata leaks.
        # Under the full derived denylist, 'T001' precedes 'traj_T001_arm_1a' and is the registered
        # matching cause when 'traj_T001_arm_1a' is injected (#1594).
        for bad_title_card, expected_mtz_token in (
            (
                "TITLE derivative_for_syn_target_label_001",
                "syn_target_label_001",
            ),
            (
                "TITLE 'quoted_\"R01\"suffix_header'",
                "R01",
            ),
            (
                "TITLE 'comp_traj_T001_arm_1a'",
                "T001",
            ),
        ):
            leaked_parent_mtz = build_complete_gemmi_mtz_bytes(
                work_rows=1040,
                free_rows=60,
                nan_f_padding_rows=2,
                nonpositive_sigf_padding_rows=2,
                include_ancillary_columns=True,
                title_card=bad_title_card,
            )
            leaked_deriv_mtz = transform_rsleep_mtz_derivative(
                leaked_parent_mtz,
                input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
                flag_values=[1, 0],
                free_value=0,
                synthetic_fixture=True,
            )["common_analysis_derivative_bytes"]
            with self.assertRaisesRegex(
                ValueError,
                rf"artifact_identity_screening violation in common_analysis_derivative\[common_analysis_derivative\.mtz\] \(mtz_header_card\[1\]\): raw artifact text/metadata exposes forbidden identity token '{expected_mtz_token}'",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=leaked_deriv_mtz,
                    starting_model_bytes=self.neutral_model_bytes,
                    allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                    forbidden_identity_tokens=denylist_tokens,
                    forbidden_pdb_accessions=denylist_accs,
                )

        # 5. Isolated full-trajectory-token screening without parent 'T001' in the token list (#1594)
        traj_only_tokens = derived["derived_computational_trajectory_ids"]
        bad_traj_model = (
            b"REMARK 999 comp_traj=traj_T001_arm_1a\n" + self.neutral_model_bytes
        )
        with self.assertRaisesRegex(
            ValueError,
            r"artifact_identity_screening violation in starting_model\[starting_model\] \(utf8_coordinate_text\): raw artifact text/metadata exposes forbidden identity token 'traj_T001_arm_1a'",
        ):
            screen_delivered_artifacts_against_identity_denylist(
                common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                starting_model_bytes=bad_traj_model,
                allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                forbidden_identity_tokens=traj_only_tokens,
            )

        traj_parent_mtz = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            include_ancillary_columns=True,
            title_card="TITLE 'comp_traj_T001_arm_1a'",
        )
        traj_deriv_mtz = transform_rsleep_mtz_derivative(
            traj_parent_mtz,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )["common_analysis_derivative_bytes"]
        with self.assertRaisesRegex(
            ValueError,
            r"artifact_identity_screening violation in common_analysis_derivative\[common_analysis_derivative\.mtz\] \(mtz_header_card\[1\]\): raw artifact text/metadata exposes forbidden identity token 'traj_T001_arm_1a'",
        ):
            screen_delivered_artifacts_against_identity_denylist(
                common_analysis_derivative_bytes=traj_deriv_mtz,
                starting_model_bytes=self.neutral_model_bytes,
                allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                forbidden_identity_tokens=traj_only_tokens,
            )

        # Dataset project/crystal/dataset name leak via datasets_spec in complete MTZ
        leaked_ds_parent_mtz = build_complete_gemmi_mtz_bytes(
            work_rows=1040,
            free_rows=60,
            nan_f_padding_rows=2,
            nonpositive_sigf_padding_rows=2,
            include_ancillary_columns=False,
            title_card="TITLE synthetic_neutral_fixture",
            datasets_spec=(
                (0, "HKL_base", "HKL_base", "HKL_base", "0.0"),
                (
                    1,
                    "proj_syn_crystallographer_panel_gamma",
                    "xtal_neutral",
                    "ds_neutral",
                    "1.0000",
                ),
            ),
        )
        leaked_ds_deriv_mtz = transform_rsleep_mtz_derivative(
            leaked_ds_parent_mtz,
            input_labels=("FOBS", "SIGFOBS", "R-free-flags"),
            flag_values=[1, 0],
            free_value=0,
            synthetic_fixture=True,
        )["common_analysis_derivative_bytes"]
        with self.assertRaisesRegex(
            ValueError,
            r"artifact_identity_screening violation in common_analysis_derivative\[common_analysis_derivative\.mtz\] \(mtz_header_card\[\d+\]\): raw artifact text/metadata exposes forbidden identity token 'syn_crystallographer_panel_gamma'",
        ):
            screen_delivered_artifacts_against_identity_denylist(
                common_analysis_derivative_bytes=leaked_ds_deriv_mtz,
                starting_model_bytes=self.neutral_model_bytes,
                allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                forbidden_identity_tokens=denylist_tokens,
                forbidden_pdb_accessions=denylist_accs,
            )

        # Empty forbidden_identity_tokens or non-UTF8 model bytes fail closed
        with self.assertRaisesRegex(ValueError, "forbidden_identity_tokens"):
            screen_delivered_artifacts_against_identity_denylist(
                common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                starting_model_bytes=self.neutral_model_bytes,
                forbidden_identity_tokens=(),
            )
        with self.assertRaisesRegex(ValueError, "valid strict UTF-8"):
            screen_delivered_artifacts_against_identity_denylist(
                common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                starting_model_bytes=b"\xff\xfeINVALID_UTF8",
                forbidden_identity_tokens=denylist_tokens,
            )

    def test_unicode_casefold_identity_matching_and_label_preservation(
        self,
    ) -> None:
        unicode_auth = copy.deepcopy(self.identity_authority)
        unicode_auth["targets"][0]["known_labels"] = [
            "Straße",
            "syn_target_label_001",
        ]
        raw_unicode_bytes = json.dumps(
            unicode_auth, ensure_ascii=False, indent=2
        ).encode("utf-8")

        derived = validate_and_derive_human_identity_authority(
            raw_unicode_bytes,
            verified_allocation_contract=self.allocation_contract,
            expected_identity_authority_sha256=hashlib.sha256(
                raw_unicode_bytes
            ).hexdigest(),
        )
        # Original Unicode label spelling and source bytes are preserved intact
        self.assertEqual(
            derived["targets_by_id"]["T001"]["known_labels"],
            ["Straße", "syn_target_label_001"],
        )
        self.assertIn("Straße", derived["derived_forbidden_identity_tokens"])
        self.assertIn("Straße", derived["private_source_json_text"])
        self.assertEqual(
            derived["identity_authority_source_sha256"],
            hashlib.sha256(raw_unicode_bytes).hexdigest(),
        )

        # Clean artifacts pass with Unicode label in denylist
        clean_summary = screen_delivered_artifacts_against_identity_denylist(
            common_analysis_derivative_bytes=self.neutral_mtz_bytes,
            starting_model_bytes=self.neutral_model_bytes,
            allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
            forbidden_identity_tokens=derived[
                "derived_forbidden_identity_tokens"
            ],
            forbidden_pdb_accessions=derived[
                "derived_forbidden_pdb_accessions"
            ],
        )
        self.assertTrue(clean_summary["passed"])

        # UTF-8 CIF restraint comment containing uppercase "STRASSE" is rejected against "Straße" (#1586)
        leaked_cif = (
            b"# comment leaking STRASSE in restraint\n"
            + self.neutral_restraints_by_id["lig_neutral"]
        )
        with self.assertRaisesRegex(
            ValueError,
            r"artifact_identity_screening violation in allowed_restraint\[lig_neutral\] \(utf8_cif_text\): raw artifact text/metadata exposes forbidden identity token 'Straße'",
        ):
            screen_delivered_artifacts_against_identity_denylist(
                common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                starting_model_bytes=self.neutral_model_bytes,
                allowed_restraint_bytes_by_id={"lig_neutral": leaked_cif},
                forbidden_identity_tokens=derived[
                    "derived_forbidden_identity_tokens"
                ],
                forbidden_pdb_accessions=derived[
                    "derived_forbidden_pdb_accessions"
                ],
            )

        # UTF-8 PDB starting model containing uppercase "STRASSE" is rejected against "Straße" (#1586)
        leaked_pdb = (
            b"REMARK 999 source_street=STRASSE\n" + self.neutral_model_bytes
        )
        with self.assertRaisesRegex(
            ValueError,
            r"artifact_identity_screening violation in starting_model\[starting_model\] \(utf8_coordinate_text\): raw artifact text/metadata exposes forbidden identity token 'Straße'",
        ):
            screen_delivered_artifacts_against_identity_denylist(
                common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                starting_model_bytes=leaked_pdb,
                allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                forbidden_identity_tokens=derived[
                    "derived_forbidden_identity_tokens"
                ],
                forbidden_pdb_accessions=derived[
                    "derived_forbidden_pdb_accessions"
                ],
            )

    def test_source_backed_refiner_qualification_attestation_id_derived_and_screened(
        self,
    ) -> None:
        quals = _make_refiner_qualifications()
        cedar_src_payload = _make_source_attestation_payload(
            refiner_id="R01",
            attestation_id="cedar-734",
            years=3,
            structures=5,
        )
        cedar_att_bytes = canonical_json_bytes(cedar_src_payload)
        cedar_att_sha256 = hashlib.sha256(cedar_att_bytes).hexdigest()
        quals[0]["attestation_id"] = "cedar-734"
        quals[0]["attestation_bytes"] = cedar_att_bytes

        auth_2975 = _make_unbalanced_2975_authority()
        target_inputs = _make_target_inputs_by_id()
        built_contract = build_private_human_allocation_and_schedule_contract(
            contract_id="human_alloc_attestation_id_denylist_v1",
            independent_authority=auth_2975,
            target_inputs_by_id=target_inputs,
            refiner_qualifications=quals,
        )
        verified_contract = (
            verify_private_human_allocation_and_schedule_contract(
                built_contract,
                independent_authority=auth_2975,
                target_inputs_by_id=target_inputs,
                refiner_qualifications=quals,
            )
        )
        self.assertEqual(
            verified_contract["refiner_qualifications"][0]["attestation_id"],
            "cedar-734",
        )
        self.assertEqual(
            verified_contract["refiner_qualifications"][0][
                "attestation_sha256"
            ],
            cedar_att_sha256,
        )

        raw_identity_bytes = canonical_json_bytes(self.identity_authority)
        raw_identity_sha256 = hashlib.sha256(raw_identity_bytes).hexdigest()
        self.assertNotIn(b"cedar-734", raw_identity_bytes)

        derived = validate_and_derive_human_identity_authority(
            raw_identity_bytes,
            verified_allocation_contract=verified_contract,
            expected_identity_authority_sha256=raw_identity_sha256,
        )
        self.assertEqual(
            derived["identity_authority_source_sha256"], raw_identity_sha256
        )
        self.assertEqual(
            derived["derived_refiner_qualification_attestation_ids"],
            ["att_panel_02", "att_panel_03", "cedar-734"],
        )
        self.assertIn(
            "cedar-734", derived["derived_forbidden_identity_tokens"]
        )

        # Clean control artifacts pass
        clean_summary = screen_delivered_artifacts_against_identity_denylist(
            common_analysis_derivative_bytes=self.neutral_mtz_bytes,
            starting_model_bytes=self.neutral_model_bytes,
            allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
            forbidden_identity_tokens=derived[
                "derived_forbidden_identity_tokens"
            ],
            forbidden_pdb_accessions=derived[
                "derived_forbidden_pdb_accessions"
            ],
        )
        self.assertTrue(clean_summary["passed"])

        # Starting-model PDB and restraint CIF exposing "cedar-734" or case variant "CEDAR-734" fail closed
        for leaked_pdb_line in (
            b"REMARK 999 attestation=cedar-734\n",
            b"REMARK 999 attestation=CEDAR-734\n",
        ):
            with self.assertRaisesRegex(
                ValueError,
                r"artifact_identity_screening violation in starting_model\[starting_model\] \(utf8_coordinate_text\): raw artifact text/metadata exposes forbidden identity token 'cedar-734'",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                    starting_model_bytes=(
                        leaked_pdb_line + self.neutral_model_bytes
                    ),
                    allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                    forbidden_identity_tokens=derived[
                        "derived_forbidden_identity_tokens"
                    ],
                    forbidden_pdb_accessions=derived[
                        "derived_forbidden_pdb_accessions"
                    ],
                )

        for leaked_cif_line in (
            b"# comment attestation cedar-734\n",
            b"# comment attestation CEDAR-734\n",
        ):
            with self.assertRaisesRegex(
                ValueError,
                r"artifact_identity_screening violation in allowed_restraint\[lig_neutral\] \(utf8_cif_text\): raw artifact text/metadata exposes forbidden identity token 'cedar-734'",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                    starting_model_bytes=self.neutral_model_bytes,
                    allowed_restraint_bytes_by_id={
                        "lig_neutral": (
                            leaked_cif_line
                            + self.neutral_restraints_by_id["lig_neutral"]
                        )
                    },
                    forbidden_identity_tokens=derived[
                        "derived_forbidden_identity_tokens"
                    ],
                    forbidden_pdb_accessions=derived[
                        "derived_forbidden_pdb_accessions"
                    ],
                )

    def test_mtz_decoded_only_header_token_and_project_name_screening(
        self,
    ) -> None:
        pretty_auth_bytes = json.dumps(
            self.identity_authority, ensure_ascii=False, indent=2
        ).encode("utf-8")
        derived = validate_and_derive_human_identity_authority(
            pretty_auth_bytes,
            verified_allocation_contract=self.allocation_contract,
            expected_identity_authority_sha256=hashlib.sha256(
                pretty_auth_bytes
            ).hexdigest(),
        )
        denylist_tokens = derived["derived_forbidden_identity_tokens"]
        denylist_accs = derived["derived_forbidden_pdb_accessions"]
        raw_source_sha = derived["identity_authority_source_sha256"]
        norm_content_sha = derived["identity_authority_normalized_sha256"]
        self.assertNotEqual(raw_source_sha, norm_content_sha)
        self.assertIn(raw_source_sha, denylist_tokens)
        self.assertIn(norm_content_sha, denylist_tokens)

        # 1. Neutral positive control
        ctrl_summary = screen_delivered_artifacts_against_identity_denylist(
            common_analysis_derivative_bytes=self.neutral_mtz_bytes,
            starting_model_bytes=self.neutral_model_bytes,
            allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
            forbidden_identity_tokens=denylist_tokens,
            forbidden_pdb_accessions=denylist_accs,
        )
        self.assertTrue(ctrl_summary["passed"])

        # 2. Helper-only isolation of header decoding (#1596, #1597):
        # Start from the single already-transformed neutral derivative and replace ONLY the
        # single 80-byte padded TITLE card with admissible split-token "TITLE R'0'3suffix".
        decoded_only_deriv_mtz = _replace_single_mtz_header_card_in_place(
            self.neutral_mtz_bytes,
            "TITLE synthetic_neutral_fixture",
            "TITLE R'0'3suffix",
        )

        ctrl_meta = _extract_and_validate_mtz_transform_metadata(
            self.neutral_mtz_bytes,
            role_label="common_analysis_derivative",
        )
        parsed_meta = _extract_and_validate_mtz_transform_metadata(
            decoded_only_deriv_mtz,
            role_label="common_analysis_derivative",
        )

        # Complete MTZ admission and byte-for-byte unchanged binary32 reflection word region
        self.assertEqual(
            decoded_only_deriv_mtz[80 : parsed_meta["header_offset"]],
            self.neutral_mtz_bytes[80 : ctrl_meta["header_offset"]],
        )

        # Explicit raw-token-absent check on raw header cards and raw header byte region
        self.assertTrue(
            all("r03" not in card.casefold() for card in parsed_meta["headers"])
        )
        self.assertNotIn(
            b"r03",
            decoded_only_deriv_mtz[parsed_meta["header_offset"] :].lower(),
        )

        # Parsed decoded-value check reconstructs R03suffix
        self.assertEqual(parsed_meta["headers"][1], "TITLE R'0'3suffix")
        self.assertEqual(
            shlex.split(parsed_meta["headers"][1]), ["TITLE", "R03suffix"]
        )

        # Screening rejects specifically on the decoded carrier mtz_header_decoded_token[1]
        with self.assertRaisesRegex(
            ValueError,
            r"artifact_identity_screening violation in common_analysis_derivative\[common_analysis_derivative\.mtz\] \(mtz_header_decoded_token\[1\]\): raw artifact text/metadata exposes forbidden identity token 'R03'",
        ):
            screen_delivered_artifacts_against_identity_denylist(
                common_analysis_derivative_bytes=decoded_only_deriv_mtz,
                starting_model_bytes=self.neutral_model_bytes,
                allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                forbidden_identity_tokens=denylist_tokens,
                forbidden_pdb_accessions=denylist_accs,
            )

        # 3. Both distinct private identity authority digests (source carrier and normalized content)
        # are rejected across PDB, CIF, and split-quoted decoded-only MTZ TITLE cards
        for priv_digest in (raw_source_sha, norm_content_sha):
            split_title = (
                f"TITLE '{priv_digest[:8].upper()}'{priv_digest[8:]}"
            )
            digest_deriv_mtz = _replace_single_mtz_header_card_in_place(
                self.neutral_mtz_bytes,
                "TITLE synthetic_neutral_fixture",
                split_title,
            )
            digest_meta = _extract_and_validate_mtz_transform_metadata(
                digest_deriv_mtz,
                role_label="common_analysis_derivative",
            )
            self.assertTrue(
                all(
                    priv_digest not in card.casefold()
                    for card in digest_meta["headers"]
                )
            )
            self.assertEqual(
                shlex.split(digest_meta["headers"][1])[1].casefold(),
                priv_digest,
            )
            with self.assertRaisesRegex(
                ValueError,
                rf"artifact_identity_screening violation in common_analysis_derivative\[common_analysis_derivative\.mtz\] \(mtz_header_decoded_token\[1\]\): raw artifact text/metadata exposes forbidden identity token '{priv_digest}'",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=digest_deriv_mtz,
                    starting_model_bytes=self.neutral_model_bytes,
                    allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                    forbidden_identity_tokens=denylist_tokens,
                    forbidden_pdb_accessions=denylist_accs,
                )

    def test_artifact_screening_contextual_arm_toolkit_and_role_disclosures(
        self,
    ) -> None:
        derived = validate_and_derive_human_identity_authority(
            self.identity_authority,
            verified_allocation_contract=self.allocation_contract,
        )
        denylist_tokens = derived["derived_forbidden_identity_tokens"]
        denylist_accs = derived["derived_forbidden_pdb_accessions"]

        # 1. PDB descriptive records across arm, toolkit, and role/participation variants
        for pdb_line, expected_cat, expected_mkr in (
            (
                b"REMARK 900 arm_id=2 human Coot\n",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                b"REMARK 900 ARM_ID: 1A\n",
                "comparative_arm_assignment",
                "ARM_ID: 1A",
            ),
            (
                b"REMARK 900 arm-1b\n",
                "comparative_arm_assignment",
                "arm-1b",
            ),
            (
                b"REMARK 900 arm_3a\n",
                "comparative_arm_assignment",
                "arm_3a",
            ),
            (
                b"REMARK 900 arm 3b\n",
                "comparative_arm_assignment",
                "arm 3b",
            ),
            (
                b"REMARK 900 arm=3c\n",
                "comparative_arm_assignment",
                "arm=3c",
            ),
            (
                b"REMARK 900 arm1\n",
                "comparative_arm_assignment",
                "arm1",
            ),
            (
                b"REMARK 900 arm2\n",
                "comparative_arm_assignment",
                "arm2",
            ),
            (
                b"REMARK 900 arm3\n",
                "comparative_arm_assignment",
                "arm3",
            ),
            (
                b"REMARK 900 HUMAN\n",
                "toolkit_or_human_arm_marker",
                "HUMAN",
            ),
            (
                b"REMARK 900 u13\n",
                "toolkit_or_human_arm_marker",
                "u13",
            ),
            (
                b"REMARK 900 COOT\n",
                "toolkit_or_human_arm_marker",
                "COOT",
            ),
            (
                b"REMARK 900 phenix.xtriage\n",
                "toolkit_or_human_arm_marker",
                "phenix.xtriage",
            ),
            (
                b"REMARK 900 phenix.ready_set\n",
                "toolkit_or_human_arm_marker",
                "phenix.ready_set",
            ),
            (
                b"REMARK 900 phenix.refine\n",
                "toolkit_or_human_arm_marker",
                "phenix.refine",
            ),
            (
                b"REMARK 900 phenix.ligandfit\n",
                "toolkit_or_human_arm_marker",
                "phenix.ligandfit",
            ),
            (
                b"REMARK 900 phenix.pdbtools\n",
                "toolkit_or_human_arm_marker",
                "phenix.pdbtools",
            ),
            (
                b"REMARK 900 pending_human_session\n",
                "toolkit_or_human_arm_marker",
                "pending_human_session",
            ),
            (
                b"REMARK 900 role=primary\n",
                "role_or_participation_assignment",
                "role=primary",
            ),
            (
                b"REMARK 900 ROLE: OVERLAP\n",
                "role_or_participation_assignment",
                "ROLE: OVERLAP",
            ),
            (
                b"REMARK 900 role=repeat\n",
                "role_or_participation_assignment",
                "role=repeat",
            ),
            (
                b"REMARK 900 participation_kind=overlap\n",
                "role_or_participation_assignment",
                "participation_kind=overlap",
            ),
            (
                b"REMARK 900 primary_owner\n",
                "role_or_participation_assignment",
                "primary_owner",
            ),
            (
                b"REMARK 900 overlap_participant\n",
                "role_or_participation_assignment",
                "overlap_participant",
            ),
            (
                b"REMARK 900 blinded_repeat\n",
                "role_or_participation_assignment",
                "blinded_repeat",
            ),
            (
                b"REMARK 900 repeat_of=primary\n",
                "role_or_participation_assignment",
                "repeat_of=primary",
            ),
            (
                b'REMARK 900 {"arm_id": "2"}\n',
                "comparative_arm_assignment",
                'arm_id": "2',
            ),
            (
                b"REMARK 900 {'arm_id': 2}\n",
                "comparative_arm_assignment",
                "arm_id': 2",
            ),
            (
                b'REMARK 900 {"arm": "1a"}\n',
                "comparative_arm_assignment",
                'arm": "1a',
            ),
            (
                b'REMARK 900 {"role": "primary"}\n',
                "role_or_participation_assignment",
                'role": "primary',
            ),
            (
                b"REMARK 900 {'role': 'overlap'}\n",
                "role_or_participation_assignment",
                "role': 'overlap",
            ),
            (
                b'REMARK 900 {"participation_kind": "overlap"}\n',
                "role_or_participation_assignment",
                'participation_kind": "overlap',
            ),
            (
                b'REMARK 900 {"repeat_of": "primary"}\n',
                "role_or_participation_assignment",
                'repeat_of": "primary',
            ),
            (
                b'REMARK 900 {"wall_clock_seconds": 7200}\n',
                "toolkit_or_human_arm_marker",
                'wall_clock_seconds": 7200',
            ),
            (
                b"HET    U13  A   2      10     BUILT WITH COOT\n",
                "toolkit_or_human_arm_marker",
                "COOT",
            ),
            (
                b"HETNAM     U13 BUILT FOR U13 PANEL\n",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                b"HETSYN     U13 HUMAN REFINED LIGAND\n",
                "toolkit_or_human_arm_marker",
                "HUMAN",
            ),
            (
                b"FORMUL   2  U13    C10 H15 N2 O3 arm_id=2\n",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                b"SEQRES   1 A    4  ALA GLY U13 LEU role=primary\n",
                "role_or_participation_assignment",
                "role=primary",
            ),
            (
                b"TER      10      U13 A   2 arm_id=2\n",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
        ):
            with self.assertRaisesRegex(
                ValueError,
                rf"artifact_identity_screening violation in starting_model\[starting_model\] "
                rf"\(pdb_descriptive_line\[1\]\): delivered artifact descriptive metadata exposes "
                rf"forbidden {re.escape(expected_cat)} marker {re.escape(repr(expected_mkr))}",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                    starting_model_bytes=pdb_line + self.neutral_model_bytes,
                    allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                    forbidden_identity_tokens=denylist_tokens,
                    forbidden_pdb_accessions=denylist_accs,
                )

        # Actual forbidden identity tokens inside HET / SEQRES / HETNAM / FORMUL / TER scientific slots
        # remain rejected by the full-text actual-identity denylist
        for id_leaked_pdb_line, expected_id_tok in (
            (b"HET    R01  A   2      10     NEUTRAL LIGAND\n", "R01"),
            (b"SEQRES   1 A    4  ALA GLY R01 LEU\n", "R01"),
            (b"HETNAM     R01 NEUTRAL LIGAND\n", "R01"),
            (b"FORMUL   2  R01    C10 H15 N2 O3\n", "R01"),
            (b"TER      10      R01 A   2\n", "R01"),
        ):
            with self.assertRaisesRegex(
                ValueError,
                rf"artifact_identity_screening violation in starting_model\[starting_model\] "
                rf"\(utf8_coordinate_text\): raw artifact text/metadata exposes forbidden identity token '{expected_id_tok}'",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                    starting_model_bytes=id_leaked_pdb_line
                    + self.neutral_model_bytes,
                    allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                    forbidden_identity_tokens=denylist_tokens,
                    forbidden_pdb_accessions=denylist_accs,
                )

        # 2. CIF comments, data_ block headers, save_ frame headers, tag-value pairs, and loop values
        for cif_bytes, expected_carrier_re, expected_cat, expected_mkr in (
            (
                b"# comment arm_id=2\n"
                + self.neutral_restraints_by_id["lig_neutral"],
                r"cif_comment_line\[1\]",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                b'# comment {"arm_id": "2"}\n'
                + self.neutral_restraints_by_id["lig_neutral"],
                r"cif_comment_line\[1\]",
                "comparative_arm_assignment",
                'arm_id": "2',
            ),
            (
                b'# comment {"role": "primary"}\n'
                + self.neutral_restraints_by_id["lig_neutral"],
                r"cif_comment_line\[1\]",
                "role_or_participation_assignment",
                'role": "primary',
            ),
            (
                b"data_comp_arm_1a\n_chem_comp_atom.comp_id x\n",
                r"cif_data_block_header\[comp_arm_1a\]",
                "comparative_arm_assignment",
                "arm_1a",
            ),
            (
                b"data_comp_neutral\nsave_frame_primary_owner\n_chem_comp_atom.comp_id x\nsave_\n",
                r"cif_save_frame_header\[frame_primary_owner\]",
                "role_or_participation_assignment",
                "primary_owner",
            ),
            (
                self.neutral_restraints_by_id["lig_neutral"]
                + b"_audit.arm_id 2\n",
                r"cif_tag_value\[_audit\.arm_id\]",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                self.neutral_restraints_by_id["lig_neutral"]
                + b"_audit.role overlap\n",
                r"cif_tag_value\[_audit\.role\]",
                "role_or_participation_assignment",
                "role=overlap",
            ),
            (
                self.neutral_restraints_by_id["lig_neutral"]
                + b"_chem_comp.name 'U13'\n",
                r"cif_tag_value\[_chem_comp\.name\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                self.neutral_restraints_by_id["lig_neutral"]
                + b"_chem_comp.details 'U13'\n",
                r"cif_tag_value\[_chem_comp\.details\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                self.neutral_restraints_by_id["lig_neutral"]
                + b"_atom_site.pdbx_toolkit U13\n",
                r"cif_tag_value\[_atom_site\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                self.neutral_restraints_by_id["lig_neutral"]
                + b"_chem_comp_atom.pdbx_toolkit U13\n",
                r"cif_tag_value\[_chem_comp_atom\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                self.neutral_restraints_by_id["lig_neutral"]
                + b"_cell.pdbx_toolkit U13\n",
                r"cif_tag_value\[_cell\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                self.neutral_restraints_by_id["lig_neutral"]
                + b"_pdbx_nonpoly_scheme.pdbx_toolkit U13\n",
                r"cif_tag_value\[_pdbx_nonpoly_scheme\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                self.neutral_restraints_by_id["lig_neutral"]
                + b"_pdbx_poly_seq_scheme.pdbx_toolkit U13\n",
                r"cif_tag_value\[_pdbx_poly_seq_scheme\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                b"data_comp_neutral\nloop_\n_chem_comp.id\n_chem_comp.details\nL01 'phenix.pdbtools'\n",
                r"cif_loop_value\[_chem_comp\.details\]",
                "toolkit_or_human_arm_marker",
                "phenix.pdbtools",
            ),
            (
                b"data_comp_neutral\nloop_\n_chem_comp.id\n_chem_comp.name\nU13 'U13'\n",
                r"cif_loop_value\[_chem_comp\.name\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                b"data_comp_neutral\nloop_\n_atom_site.label_atom_id\n_atom_site.pdbx_toolkit\nU13 U13\n",
                r"cif_loop_value\[_atom_site\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                b"data_comp_neutral\nloop_\n_chem_comp_atom.atom_id\n_chem_comp_atom.pdbx_toolkit\nU13 U13\n",
                r"cif_loop_value\[_chem_comp_atom\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                b"data_comp_neutral\nloop_\n_cell.entry_id\n_cell.pdbx_toolkit\nL01 U13\n",
                r"cif_loop_value\[_cell\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                b"data_comp_neutral\nloop_\n_pdbx_nonpoly_scheme.pdb_mon_id\n_pdbx_nonpoly_scheme.pdbx_toolkit\nU13 U13\n",
                r"cif_loop_value\[_pdbx_nonpoly_scheme\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                b"data_comp_neutral\nloop_\n_pdbx_poly_seq_scheme.pdb_mon_id\n_pdbx_poly_seq_scheme.pdbx_toolkit\nU13 U13\n",
                r"cif_loop_value\[_pdbx_poly_seq_scheme\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                b"data_comp_neutral\nloop_\n_audit.arm_id\n2\n",
                r"cif_loop_value\[_audit\.arm_id\]",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
        ):
            with self.assertRaisesRegex(
                ValueError,
                rf"artifact_identity_screening violation in allowed_restraint\[lig_neutral\] "
                rf"\({expected_carrier_re}\): delivered artifact descriptive metadata exposes "
                rf"forbidden {re.escape(expected_cat)} marker {re.escape(repr(expected_mkr))}",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                    starting_model_bytes=self.neutral_model_bytes,
                    allowed_restraint_bytes_by_id={"lig_neutral": cif_bytes},
                    forbidden_identity_tokens=denylist_tokens,
                    forbidden_pdb_accessions=denylist_accs,
                )

        # Actual forbidden identity tokens inside CIF _pdbx_nonpoly_scheme / _pdbx_poly_seq_scheme
        # monomer fields remain rejected by the full-text actual-identity denylist
        for id_leaked_cif_tail, expected_id_tok in (
            (b"_pdbx_nonpoly_scheme.pdb_mon_id R01\n", "R01"),
            (b"_pdbx_nonpoly_scheme.auth_mon_id R01\n", "R01"),
            (b"_pdbx_poly_seq_scheme.pdb_mon_id R01\n", "R01"),
            (b"_pdbx_poly_seq_scheme.auth_mon_id R01\n", "R01"),
        ):
            with self.assertRaisesRegex(
                ValueError,
                rf"artifact_identity_screening violation in allowed_restraint\[lig_neutral\] "
                rf"\(utf8_cif_text\): raw artifact text/metadata exposes forbidden identity token '{expected_id_tok}'",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                    starting_model_bytes=self.neutral_model_bytes,
                    allowed_restraint_bytes_by_id={
                        "lig_neutral": self.neutral_restraints_by_id[
                            "lig_neutral"
                        ]
                        + id_leaked_cif_tail
                    },
                    forbidden_identity_tokens=denylist_tokens,
                    forbidden_pdb_accessions=denylist_accs,
                )

        # 3. Default extensionless starting_model path with comment-leading multiline CIF
        base_extless_cif = (
            b"# neutral comment line 1\n"
            b"   # neutral indented comment line 2\n"
            b"data_model_neutral\n"
            b"_atom_site.group_PDB ATOM\n"
            b"_atom_site.id 1\n"
            b"_atom_site.type_symbol U\n"
            b"_atom_site.label_atom_id U13\n"
            b"_atom_site.label_comp_id U13\n"
            b"_atom_site.label_asym_id 1a\n"
            b"_atom_site.label_seq_id 2\n"
            b"_atom_site.Cartn_x 11.104\n"
            b"_atom_site.Cartn_y 13.207\n"
            b"_atom_site.Cartn_z 7200.000\n"
            b"_pdbx_nonpoly_scheme.mon_id U13\n"
            b"_pdbx_nonpoly_scheme.pdb_mon_id U13\n"
            b"_pdbx_nonpoly_scheme.auth_mon_id U13\n"
            b"_pdbx_poly_seq_scheme.mon_id U13\n"
            b"_pdbx_poly_seq_scheme.pdb_mon_id U13\n"
            b"_pdbx_poly_seq_scheme.auth_mon_id U13\n"
        )
        for extless_cif_bytes, expected_carrier_re, expected_cat, expected_mkr in (
            (
                base_extless_cif + b"_audit.arm_id\n2\n",
                r"cif_tag_value\[_audit\.arm_id\]",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                base_extless_cif + b"_audit.role\nprimary\n",
                r"cif_tag_value\[_audit\.role\]",
                "role_or_participation_assignment",
                "role=primary",
            ),
            (
                base_extless_cif + b"_audit.role\n;\noverlap\n;\n",
                r"cif_tag_value\[_audit\.role\]",
                "role_or_participation_assignment",
                "role=overlap",
            ),
            (
                base_extless_cif + b"loop_\n_audit.arm_id\n2\n",
                r"cif_loop_value\[_audit\.arm_id\]",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                base_extless_cif + b"_atom_site.pdbx_toolkit U13\n",
                r"cif_tag_value\[_atom_site\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                base_extless_cif + b"_cell.pdbx_toolkit U13\n",
                r"cif_tag_value\[_cell\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                base_extless_cif + b"_pdbx_nonpoly_scheme.pdbx_toolkit U13\n",
                r"cif_tag_value\[_pdbx_nonpoly_scheme\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
            (
                base_extless_cif + b"_pdbx_poly_seq_scheme.pdbx_toolkit U13\n",
                r"cif_tag_value\[_pdbx_poly_seq_scheme\.pdbx_toolkit\]",
                "toolkit_or_human_arm_marker",
                "U13",
            ),
        ):
            with self.assertRaisesRegex(
                ValueError,
                rf"artifact_identity_screening violation in starting_model\[starting_model\] "
                rf"\({expected_carrier_re}\): delivered artifact descriptive metadata exposes "
                rf"forbidden {re.escape(expected_cat)} marker {re.escape(repr(expected_mkr))}",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                    starting_model_bytes=extless_cif_bytes,
                    allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                    forbidden_identity_tokens=denylist_tokens,
                    forbidden_pdb_accessions=denylist_accs,
                )

        # 4. MTZ quoted header card vs decoded-only quote-split disclosures (#1594)
        for (
            split_title,
            expected_mtz_carrier_re,
            expected_cat,
            expected_mkr,
        ) in (
            (
                "TITLE 'arm_id='2",
                r"mtz_header_card\[1\]",
                "comparative_arm_assignment",
                "arm_id='2",
            ),
            (
                "TITLE 'role='primary",
                r"mtz_header_card\[1\]",
                "role_or_participation_assignment",
                "role='primary",
            ),
            (
                "TITLE C'oo't",
                r"mtz_header_decoded_token\[1\]",
                "toolkit_or_human_arm_marker",
                "Coot",
            ),
            (
                "TITLE a'rm_id'=2",
                r"mtz_header_decoded_token\[1\]",
                "comparative_arm_assignment",
                "arm_id=2",
            ),
            (
                "TITLE r'ole'=primary",
                r"mtz_header_decoded_token\[1\]",
                "role_or_participation_assignment",
                "role=primary",
            ),
        ):
            split_mtz = _replace_single_mtz_header_card_in_place(
                self.neutral_mtz_bytes,
                "TITLE synthetic_neutral_fixture",
                split_title,
            )
            with self.assertRaisesRegex(
                ValueError,
                rf"artifact_identity_screening violation in common_analysis_derivative\[common_analysis_derivative\.mtz\] "
                rf"\({expected_mtz_carrier_re}\): delivered artifact descriptive metadata exposes "
                rf"forbidden {re.escape(expected_cat)} marker {re.escape(repr(expected_mkr))}",
            ):
                screen_delivered_artifacts_against_identity_denylist(
                    common_analysis_derivative_bytes=split_mtz,
                    starting_model_bytes=self.neutral_model_bytes,
                    allowed_restraint_bytes_by_id=self.neutral_restraints_by_id,
                    forbidden_identity_tokens=denylist_tokens,
                    forbidden_pdb_accessions=denylist_accs,
                )

        # 5. Positive controls:
        # (a) PDB (including HET, populated TER, SEQRES, HETNAM, and FORMUL with component U13)
        #     + CIF scalar and loop with colliding scientific labels (U13, 1a, 2, 7200)
        #     and benign chemical phrases ("primary amine", "repeat unit", "overlap integral") pass
        benign_pdb = (
            b"REMARK 300 PRIMARY AMINE AND REPEAT UNIT WITH OVERLAP INTEGRAL 2.00 AND 7200.00\n"
            b"SEQRES   1 A    4  ALA GLY U13 LEU\n"
            b"HET    U13  A   2      10     SYNTHETIC NEUTRAL LIGAND\n"
            b"HETNAM     U13 PRIMARY AMINE REPEAT UNIT\n"
            b"FORMUL   2  U13    C10 H15 N2 O3\n"
            b"CRYST1   40.000   50.000   60.000  90.00  90.00  90.00 P 21 21 21    2\n"
            b"ATOM      2  N   LEU A  13      11.104  13.207  72.000  1.00 72.00           N\n"
            b"HETATM    3 U13  U13 A   2      12.104  14.207  72.000  1.00 72.00           U\n"
            b"TER       4      U13 A   2\n"
            b"END\n"
        )
        benign_cif = (
            b"# primary amine, repeat unit, overlap integral, value 2 and 7200\n"
            b"data_comp_neutral_lig\n"
            b"_chem_comp.id U13\n"
            b"_chem_comp.three_letter_code U13\n"
            b"_chem_comp.name 'primary amine repeat unit 1a'\n"
            b"_chem_comp.formula_weight 7200.000\n"
            b"_chem_comp_atom.comp_id U13\n"
            b"_chem_comp_atom.atom_id U13\n"
            b"_chem_comp_atom.alt_atom_id C1a\n"
            b"_chem_comp_atom.partial_charge 2\n"
            b"_pdbx_poly_seq_scheme.mon_id U13\n"
            b"_pdbx_poly_seq_scheme.pdb_mon_id U13\n"
            b"_pdbx_poly_seq_scheme.auth_mon_id U13\n"
            b"loop_\n"
            b"_chem_comp_bond.comp_id\n"
            b"_chem_comp_bond.atom_id_1\n"
            b"_chem_comp_bond.atom_id_2\n"
            b"_chem_comp_bond.value_order\n"
            b"U13 U13 C1a SING\n"
            b"loop_\n"
            b"_pdbx_nonpoly_scheme.mon_id\n"
            b"_pdbx_nonpoly_scheme.pdb_mon_id\n"
            b"_pdbx_nonpoly_scheme.auth_mon_id\n"
            b"U13 U13 U13\n"
        )
        import gemmi

        self.assertEqual(
            len(gemmi.cif.read_string(benign_cif.decode("utf-8"))), 1
        )
        pos_summary = screen_delivered_artifacts_against_identity_denylist(
            common_analysis_derivative_bytes=self.neutral_mtz_bytes,
            starting_model_bytes=benign_pdb,
            allowed_restraint_bytes_by_id={"lig_neutral": benign_cif},
            forbidden_identity_tokens=denylist_tokens,
            forbidden_pdb_accessions=denylist_accs,
        )
        self.assertTrue(pos_summary["passed"])
        self.assertFalse(
            pos_summary["structural_or_pretraining_anonymity_proven"]
        )

        # (b) Clean comment-leading CIF on default extensionless starting_model path (with scalar and loop U13) passes
        extless_loop_cif = (
            base_extless_cif
            + b"data_model_neutral_loop\n"
            b"loop_\n"
            b"_chem_comp_atom.comp_id\n"
            b"_chem_comp_atom.atom_id\n"
            b"_chem_comp_atom.alt_atom_id\n"
            b"U13 U13 1a\n"
            b"loop_\n"
            b"_pdbx_nonpoly_scheme.mon_id\n"
            b"_pdbx_nonpoly_scheme.pdb_mon_id\n"
            b"_pdbx_nonpoly_scheme.auth_mon_id\n"
            b"U13 U13 U13\n"
            b"loop_\n"
            b"_pdbx_poly_seq_scheme.mon_id\n"
            b"_pdbx_poly_seq_scheme.pdb_mon_id\n"
            b"_pdbx_poly_seq_scheme.auth_mon_id\n"
            b"U13 U13 U13\n"
        )
        self.assertEqual(
            len(gemmi.cif.read_string(extless_loop_cif.decode("utf-8"))), 2
        )
        extless_pos_summary = (
            screen_delivered_artifacts_against_identity_denylist(
                common_analysis_derivative_bytes=self.neutral_mtz_bytes,
                starting_model_bytes=extless_loop_cif,
                allowed_restraint_bytes_by_id={"lig_neutral": benign_cif},
                forbidden_identity_tokens=denylist_tokens,
                forbidden_pdb_accessions=denylist_accs,
            )
        )
        self.assertTrue(extless_pos_summary["passed"])


if __name__ == "__main__":
    unittest.main()
