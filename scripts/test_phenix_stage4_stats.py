#!/usr/bin/env python3
"""Unit tests for Stage 4 U08 statistical admission, completion ledger, ordinal ranks, and Hodges-Lehmann / Holm-Bonferroni kernels."""

from __future__ import annotations

from collections.abc import Sequence as AbcSequence
import copy
from fractions import Fraction
import hashlib
import itertools
import math
from pathlib import Path
import random
import sys
import unittest
from unittest import mock
from typing import Any

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import phenix_stage4_stats as stage4_mod  # noqa: E402
from phenix_stage4_stats import (  # noqa: E402
    ANALYSIS_GATE_A_COMPUTATIONAL,
    ANALYSIS_GATE_B_STAGED_HUMAN,
    ANALYSIS_GATE_SYNTHETIC_ALL6_TOY,
    ARM2_SCHEDULE_STATUS_STAGED_ABSENT,
    ARM2_SCHEDULE_STATUS_WITH_HUMAN,
    ARM3A_AUTODETECT_MISMATCH_STATUS_CODE,
    ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE,
    BCA_CLUSTER_REPEAT_CONVENTION_KEEP_ALL_SESSION_ROWS,
    BCA_CLUSTER_REPEAT_CONVENTION_WITHIN_CLUSTER_MEAN,
    BCA_JACKKNIFE_MOMENT_NORMALIZATION_CONVENTION,
    BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
    BCA_METHOD_TIER_STRATIFIED_CLUSTERED_SCIPY_V1,
    BCA_MISSING_OUTCOME_CONVENTION_REQUIRE_ALL_COMPLETED,
    BCA_STANDARD_ERROR_NORMALIZATION_CONVENTION,
    BCA_WALSH_PAIR_CEILING_TEMPORARY_OVERHEAD_NOTE,
    CANONICAL_ARM_IDS,
    CANONICAL_TIER_IDS,
    COMPARATIVE_DERIVATIVE_SOURCE_ROLE,
    COMPLETED_STATUS_CODE,
    COMPUTATIONAL_ARM_IDS,
    FORBIDDEN_COMPARATIVE_CONTROL_ROLES,
    FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
    GATE_A_RANK_ARM_IDS,
    GATE_B_RANK_ARM_IDS,
    HOLM_DECISION_COMPARISON_RULE,
    HOLM_HYPOTHESIS_SIDE_ONE_SIDED_NI,
    HOLM_HYPOTHESIS_SIDE_TWO_SIDED,
    HOLM_MEMBER_ID_NAMESPACE_POLICY,
    HOLM_RESERVED_GOVERNANCE_MEMBER_IDS,
    HOLM_RESERVED_GOVERNANCE_MEMBER_ID_CATEGORIES,
    IMPLEMENTED_NUMERICAL_INFERENTIAL_KERNELS,
    MAX_BCA_WALSH_PAIR_FLOATS_PER_CHUNK,
    MAX_BCA_WALSH_SAMPLE_SIZE_DEFAULT_CHUNK,
    MAX_SPLINE_EVALUATION_POINTS,
    MAX_WALSH_PAIR_SAMPLE_SIZE,
    NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
    NUMERICAL_INFERENTIAL_KERNEL_SUITE_STATUS,
    NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
    NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
    ORDINAL_RANK_DOMAIN,
    OWNED_SYNTHETIC_ORIGIN,
    PENDING_HUMAN_SESSION_DISPOSITION,
    PENDING_NUMERICAL_INFERENTIAL_KERNELS,
    REGISTRATION_STATUS,
    SCHEDULED_ACTIVE_DISPOSITION,
    STAGE4_OBSERVATIONS_ENVELOPE_SCHEMA,
    STAGE4_ORDINAL_RANK_RECEIPT_SCHEMA,
    STAGE4_SCHEDULE_SCHEMA,
    STAGE4_SLICE,
    STAGE4_STATUS,
    SUPPORTED_ANALYSIS_GATES,
    SUPPORTED_NATURAL_CUBIC_SPLINE_CONVENTIONS,
    SUPPORTED_SYNTHETIC_TIE_GROUP_POLICIES,
    TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
    TIE_GROUP_POLICY_SINGLE_LINKAGE_CHAIN,
    U08_ALPHA_ONE_SIDED_NI,
    U08_ALPHA_TWO_SIDED,
    U08_FAILURE_STATUS_CODES,
    U08_NATURAL_CUBIC_SPLINE_BOUNDARY_KNOTS_ANGSTROM,
    U08_NATURAL_CUBIC_SPLINE_INTERIOR_KNOTS_ANGSTROM,
    U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM,
    U08_STATUS_CODES,
    UNRESOLVED_LIVE_STUDY_CONVENTIONS,
    WILCOXON_METHOD_ZSPLIT_EXACT_DP,
    adapt_comparative_arm3a_source_role,
    build_owned_synthetic_scheduled_cells,
    build_owned_synthetic_target_catalog,
    canonical_json_bytes,
    canonical_json_sha256,
    completion_ledger,
    fit_synthetic_natural_cubic_spline_basis_projection,
    friedman_full_denominator,
    hodges_lehmann_pseudomedian,
    holm_bonferroni_adjustment,
    natural_cubic_spline_basis,
    rank_scheduled_arms,
    stats_contract,
    tier_stratified_bca_jackknife_acceleration,
    tier_stratified_clustered_bca_bootstrap,
    validate_admitted_panel_receipt,
    validate_completion_ledger_receipt,
    validate_ordinal_rank_receipt,
    validate_scheduled_panel,
    wilcoxon_signed_rank_full_denominator,
)


def _sha256_tag(tag: str) -> str:
    return hashlib.sha256(tag.encode("utf-8")).hexdigest()


def _reseal_panel_receipt(panel: dict[str, Any]) -> dict[str, Any]:
    """Recompute panel_receipt_sha256 on a mutated panel so tests reach semantic replay (#1689)."""
    mutated = copy.deepcopy(panel)
    without_sha = {
        k: v for k, v in mutated.items() if k != "panel_receipt_sha256"
    }
    mutated["panel_receipt_sha256"] = canonical_json_sha256(without_sha)
    return mutated


def _reseal_ledger_receipt(ledger: dict[str, Any]) -> dict[str, Any]:
    """Recompute ledger_receipt_sha256 on a mutated ledger so tests reach replayed binding verification (#1691)."""
    mutated = copy.deepcopy(ledger)
    without_sha = {
        k: v for k, v in mutated.items() if k != "ledger_receipt_sha256"
    }
    mutated["ledger_receipt_sha256"] = canonical_json_sha256(without_sha)
    return mutated


def _reseal_rank_receipt(rank_receipt: dict[str, Any]) -> dict[str, Any]:
    """Recompute rank_receipt_sha256 on a mutated rank receipt so tests reach replayed panel verification (Task 5214)."""
    mutated = copy.deepcopy(rank_receipt)
    without_sha = {
        k: v for k, v in mutated.items() if k != "rank_receipt_sha256"
    }
    mutated["rank_receipt_sha256"] = canonical_json_sha256(without_sha)
    return mutated


def _make_base_four_tier_fixture() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Construct a 4-target (T1..T4) 6-arm schedule and observations covering all 8 U08 status codes plus pending Arm 2."""
    targets = build_owned_synthetic_target_catalog(targets_per_tier=1)
    scheduled_cells = build_owned_synthetic_scheduled_cells(
        targets,
        evaluator_id="phenix_model_vs_data",
        study_track_id="perturbation_recovery",
        workflow_track_id="comparative_6arm",
        cell_id=None,
        pending_arm2_target_ids=("T004",),
    )
    schedule: dict[str, Any] = {
        "schema": STAGE4_SCHEDULE_SCHEMA,
        "schedule_id": "stage4_u08_fixture_schedule_v1",
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        "source_pins": {
            "approved_policy_note": {
                "relpath": "ref/research/phenix_step1_user_selections_2026-11-15.md",
                "sha256": _sha256_tag("policy-note-v1"),
            },
            "stage3_bundle_manifest": _sha256_tag("stage3-bundle-manifest-v1"),
        },
        "targets": targets,
        "scheduled_cells": scheduled_cells,
    }

    # Plan per-target arm outcomes:
    # - T001 (T1): all 6 arms fail using 6 distinct U08 failure/incommensurability codes
    #   (Gate A 5 failed -> rank 3.0; Gate B 3 failed -> rank 2.0; toy all-6 6 failed -> rank 3.5).
    # - T002 (T2): 4 valid arms + 2 failed arms (3a and 3b-refine-only, including the 7th failure code)
    #   (Gate A 3 valid + 2 failed -> failed rank 4.5; Gate B 3 valid -> 1.0..3.0; toy all-6 4 valid + 2 failed -> 5.5).
    # - T003 (T3): all 6 arms valid (COMPLETED_COMMENSURABLE).
    # - T004 (T4): 5 computational arms valid, Arm 2 is pending_human_session
    #   (Gate A ready with 5 valid arms; Gate B unready block; toy all-6 unready block).
    t001_failures_by_arm = {
        "1a": U08_FAILURE_STATUS_CODES[0],
        "1b": U08_FAILURE_STATUS_CODES[1],
        "2": U08_FAILURE_STATUS_CODES[2],
        "3a": U08_FAILURE_STATUS_CODES[3],
        "3b-refine-only": U08_FAILURE_STATUS_CODES[4],
        "3b-plus-readyset": U08_FAILURE_STATUS_CODES[5],
    }
    t002_outcomes_by_arm: dict[str, tuple[str, float | None]] = {
        "1a": (COMPLETED_STATUS_CODE, -0.0080),
        "1b": (COMPLETED_STATUS_CODE, -0.0050),
        "2": (COMPLETED_STATUS_CODE, -0.0030),
        "3a": (U08_FAILURE_STATUS_CODES[6], None),
        "3b-refine-only": (U08_FAILURE_STATUS_CODES[1], None),
        "3b-plus-readyset": (COMPLETED_STATUS_CODE, -0.0010),
    }
    t003_deltas_by_arm = {
        "1a": -0.0090,
        "1b": -0.0070,
        "2": -0.0060,
        "3a": -0.0010,
        "3b-refine-only": -0.0030,
        "3b-plus-readyset": -0.0040,
    }
    t004_comp_deltas_by_arm = {
        "1a": -0.0065,
        "1b": -0.0055,
        "3a": -0.0005,
        "3b-refine-only": -0.0025,
        "3b-plus-readyset": -0.0035,
    }

    observations: list[dict[str, Any]] = []
    for cell in scheduled_cells:
        tid = cell["target_id"]
        arm_id = cell["arm_id"]
        if tid == "T001":
            status_code: str | None = t001_failures_by_arm[arm_id]
            delta_r_free: float | None = None
        elif tid == "T002":
            status_code, delta_r_free = t002_outcomes_by_arm[arm_id]
        elif tid == "T003":
            status_code = COMPLETED_STATUS_CODE
            delta_r_free = t003_deltas_by_arm[arm_id]
        elif tid == "T004":
            if arm_id == "2":
                status_code = None
                delta_r_free = None
            else:
                status_code = COMPLETED_STATUS_CODE
                delta_r_free = t004_comp_deltas_by_arm[arm_id]
        else:
            raise AssertionError(f"Unexpected target_id {tid!r}")

        observations.append(
            {
                **copy.deepcopy(cell),
                "status_code": status_code,
                "delta_r_free": delta_r_free,
                "observation_sha256": _sha256_tag(f"obs::{tid}::{arm_id}"),
            }
        )
    return schedule, observations


class TestPhenixStage4StatsAdmissionAndRanks(unittest.TestCase):
    """Verify Stage 4 U08 policy contract, panel admission, completion ledger, ordinal ranks, and HL/Holm kernels."""

    def test_01_stats_contract_policy_and_unresolved_live_conventions(self) -> None:
        """Verify fixed U08/U03 policy fields, truthful partial kernel status (#1694), analysis-gate universes, and explicit unresolved live-study conventions."""
        contract = stats_contract()
        self.assertEqual(contract["registration_status"], REGISTRATION_STATUS)
        self.assertEqual(contract["stage4_status"], STAGE4_STATUS)
        self.assertEqual(contract["stage4_slice"], STAGE4_SLICE)
        self.assertEqual(
            contract["numerical_inferential_kernel_suite_status"],
            NUMERICAL_INFERENTIAL_KERNEL_SUITE_STATUS,
        )
        for flag in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "live_inference_authorized",
            "scientific_readiness_achieved",
            "kernel_completion_implies_scientific_readiness",
            "all_numerical_inferential_kernels_implemented",
            "pending_human_session_is_outcome_code",
            "pending_human_session_is_failure",
        ):
            self.assertIs(contract[flag], False)
        for true_flag in (
            "numerical_inferential_kernels_implemented_in_this_slice",
            "any_numerical_inferential_kernels_implemented",
            "all_six_arms_strictly_unpooled",
        ):
            self.assertIs(contract[true_flag], True)
        self.assertIsNone(contract["selected_identifier"])
        self.assertEqual(
            contract["holm_bonferroni_kernel_policy"]["decision_comparison_rule"],
            HOLM_DECISION_COMPARISON_RULE,
        )
        self.assertIs(
            contract["holm_bonferroni_kernel_policy"][
                "alpha_threshold_at_step_is_informational_only"
            ],
            True,
        )
        self.assertEqual(
            contract["holm_bonferroni_kernel_policy"]["member_id_namespace_policy"],
            HOLM_MEMBER_ID_NAMESPACE_POLICY,
        )
        self.assertEqual(
            contract["holm_bonferroni_kernel_policy"][
                "reserved_governance_member_ids"
            ],
            list(HOLM_RESERVED_GOVERNANCE_MEMBER_IDS),
        )
        self.assertEqual(
            contract["holm_bonferroni_kernel_policy"][
                "reserved_governance_member_id_categories"
            ],
            {
                k: list(v)
                for k, v in HOLM_RESERVED_GOVERNANCE_MEMBER_ID_CATEGORIES.items()
            },
        )
        self.assertIs(
            contract["holm_bonferroni_kernel_policy"][
                "reserved_member_ids_case_insensitive"
            ],
            True,
        )
        self.assertEqual(
            contract["holm_bonferroni_kernel_policy"][
                "reserved_member_id_constraint_kind"
            ],
            "software_receipt_key_namespace_guard_not_scientific_policy",
        )
        self.assertEqual(contract["canonical_arm_ids"], list(CANONICAL_ARM_IDS))
        self.assertEqual(
            contract["arm3a_only_status_code"],
            ARM3A_AUTODETECT_MISMATCH_STATUS_CODE,
        )

        gate_a = contract["gate_a_primary_contrasts"]
        gate_b = contract["gate_b_staged_human_contrasts"]
        sec_3a = contract["secondary_arm3a_contrasts"]
        self.assertEqual(len(gate_a), 4)
        self.assertEqual(len(gate_b), 2)
        self.assertEqual(len(sec_3a), 2)
        self.assertEqual(
            {(c["candidate_arm_id"], c["reference_arm_id"]) for c in gate_a},
            {
                ("1a", "3b-plus-readyset"),
                ("1a", "3b-refine-only"),
                ("1b", "3b-plus-readyset"),
                ("1b", "3b-refine-only"),
            },
        )
        self.assertTrue(all(c["cluster_unit"] == "target" for c in gate_a))
        self.assertEqual(
            {(c["candidate_arm_id"], c["reference_arm_id"]) for c in gate_b},
            {("1a", "2"), ("1b", "2")},
        )
        self.assertTrue(
            all(
                c["cluster_unit"] == "target_x_refiner" and c["staged"] is True
                for c in gate_b
            )
        )
        self.assertEqual(
            {(c["candidate_arm_id"], c["reference_arm_id"]) for c in sec_3a},
            {("1a", "3a"), ("1b", "3a")},
        )
        self.assertTrue(
            all(
                c["required_comparative_source_role"]
                == ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE
                for c in sec_3a
            )
        )

        self.assertEqual(
            contract["multiplicity_policy"],
            {
                "procedure": "holm_bonferroni_step_down",
                "alpha_two_sided": 0.05,
                "alpha_one_sided_ni": 0.025,
            },
        )
        self.assertEqual(
            contract["estimator_and_test_policy"]["bca_bootstrap_resamples"],
            10_000,
        )
        self.assertIs(
            contract["tier_stratified_bca_kernel_policy"][
                "precomputed_bootstrap_distribution_validated_and_bound_before_early_returns"
            ],
            True,
        )
        self.assertEqual(
            contract["tier_stratified_bca_kernel_policy"][
                "max_walsh_pair_sample_size"
            ],
            MAX_WALSH_PAIR_SAMPLE_SIZE,
        )
        self.assertEqual(
            contract["tier_stratified_bca_kernel_policy"][
                "max_walsh_pair_floats_per_chunk"
            ],
            MAX_BCA_WALSH_PAIR_FLOATS_PER_CHUNK,
        )
        self.assertEqual(
            contract["tier_stratified_bca_kernel_policy"][
                "max_bca_sample_size_at_default_pair_ceiling"
            ],
            MAX_BCA_WALSH_SAMPLE_SIZE_DEFAULT_CHUNK,
        )
        self.assertEqual(MAX_BCA_WALSH_SAMPLE_SIZE_DEFAULT_CHUNK, 1447)
        self.assertIs(
            contract["tier_stratified_bca_kernel_policy"][
                "single_row_exceeding_pair_ceiling_rejected"
            ],
            True,
        )
        self.assertIs(
            contract["tier_stratified_bca_kernel_policy"][
                "pair_ceiling_enforced_before_triu_and_walsh_allocation"
            ],
            True,
        )
        self.assertEqual(
            contract["tier_stratified_bca_kernel_policy"]["pair_ceiling_scope"],
            "per_chunk_walsh_pair_float64_buffer_not_total_process_rss",
        )
        self.assertEqual(
            contract["tier_stratified_bca_kernel_policy"][
                "temporary_allocation_overhead_note"
            ],
            BCA_WALSH_PAIR_CEILING_TEMPORARY_OVERHEAD_NOTE,
        )
        self.assertIs(
            contract["tier_stratified_bca_kernel_policy"][
                "computational_support_bound_not_scientific_threshold"
            ],
            True,
        )
        self.assertIs(
            contract["tier_stratified_bca_kernel_policy"][
                "chunked_walsh_evaluation_preserves_rng_draw_order"
            ],
            True,
        )
        self.assertEqual(
            contract["tier_stratified_bca_kernel_policy"][
                "jackknife_moment_normalization_convention"
            ],
            BCA_JACKKNIFE_MOMENT_NORMALIZATION_CONVENTION,
        )
        self.assertEqual(
            contract["tier_stratified_bca_kernel_policy"][
                "standard_error_normalization_convention"
            ],
            BCA_STANDARD_ERROR_NORMALIZATION_CONVENTION,
        )
        self.assertIs(
            contract["tier_stratified_bca_kernel_policy"][
                "unrepresentable_raw_moments_reported_as_none_never_false_zero"
            ],
            True,
        )
        self.assertEqual(
            contract["natural_cubic_spline_policy"]["knots_angstrom"],
            [0.9, 1.5, 1.7, 2.8, 3.0, 3.5],
        )
        self.assertEqual(
            contract["natural_cubic_spline_policy"]["boundary_knots_angstrom"],
            list(U08_NATURAL_CUBIC_SPLINE_BOUNDARY_KNOTS_ANGSTROM),
        )
        self.assertEqual(
            contract["natural_cubic_spline_policy"]["interior_knots_angstrom"],
            list(U08_NATURAL_CUBIC_SPLINE_INTERIOR_KNOTS_ANGSTROM),
        )
        self.assertEqual(
            contract["natural_cubic_spline_policy"][
                "supported_spline_conventions"
            ],
            list(SUPPORTED_NATURAL_CUBIC_SPLINE_CONVENTIONS),
        )
        self.assertIs(
            contract["natural_cubic_spline_policy"][
                "requires_explicit_spline_convention"
            ],
            True,
        )
        self.assertIs(
            contract["natural_cubic_spline_policy"][
                "natural_boundary_second_derivative_zero"
            ],
            True,
        )
        self.assertIs(
            contract["natural_cubic_spline_policy"][
                "explicit_linear_tail_continuation"
            ],
            True,
        )
        self.assertIs(
            contract["natural_cubic_spline_policy"][
                "interpolates_study_outcomes"
            ],
            False,
        )
        self.assertIs(
            contract["natural_cubic_spline_policy"][
                "live_spline_model_selected"
            ],
            False,
        )
        self.assertEqual(contract["u08_status_codes"], list(U08_STATUS_CODES))
        self.assertEqual(len(contract["u08_status_codes"]), 8)

        rank_policy = contract["full_denominator_rank_policy"]
        self.assertEqual(
            rank_policy["worst_rank_formula"],
            "K_valid + (K_fail + 1) / 2",
        )
        self.assertEqual(rank_policy["tie_tolerance_delta_r_free"], 1e-6)
        self.assertIs(rank_policy["live_tie_grouping_selected"], False)
        self.assertIs(rank_policy["requires_explicit_analysis_gate"], True)
        self.assertIs(
            rank_policy["requires_replayed_bound_completion_ledger"], True
        )
        self.assertEqual(
            rank_policy["supported_analysis_gates"],
            list(SUPPORTED_ANALYSIS_GATES),
        )
        universes = rank_policy["analysis_gate_arm_universes"]
        self.assertEqual(
            universes[ANALYSIS_GATE_A_COMPUTATIONAL]["arm_ids"],
            list(GATE_A_RANK_ARM_IDS),
        )
        self.assertEqual(
            universes[ANALYSIS_GATE_A_COMPUTATIONAL]["all_failed_mid_rank"],
            3.0,
        )
        self.assertEqual(
            universes[ANALYSIS_GATE_B_STAGED_HUMAN]["arm_ids"],
            list(GATE_B_RANK_ARM_IDS),
        )
        self.assertEqual(
            universes[ANALYSIS_GATE_B_STAGED_HUMAN]["all_failed_mid_rank"],
            2.0,
        )
        self.assertIs(
            universes[ANALYSIS_GATE_SYNTHETIC_ALL6_TOY][
                "synthetic_unselected_all6_toy_domain"
            ],
            True,
        )
        self.assertIs(
            universes[ANALYSIS_GATE_SYNTHETIC_ALL6_TOY]["selected_study_gate"],
            False,
        )

        self.assertEqual(
            contract["unresolved_live_study_conventions"],
            list(UNRESOLVED_LIVE_STUDY_CONVENTIONS),
        )
        expected_domains = {
            "multiplicity_family",
            "numeric_missing_outcome_estimand",
            "human_repeat_weighting",
            "tie_grouping",
            "spline_model_specification",
            "t05_inferential_guard",
        }
        actual_domains = {
            spec["domain"]
            for spec in contract["unresolved_live_study_convention_specs"].values()
        }
        self.assertEqual(actual_domains, expected_domains)

        self.assertEqual(
            adapt_comparative_arm3a_source_role("3a_derivative"),
            ("3a", "3a_derivative"),
        )
        for bad_role in (
            *FORBIDDEN_COMPARATIVE_CONTROL_ROLES,
            "common_analysis_derivative",
            "3a",
            "",
        ):
            with self.assertRaises(ValueError):
                adapt_comparative_arm3a_source_role(bad_role)

        with self.assertRaises(ValueError):
            stats_contract(unexpected=True)

    def test_02_multi_tier_six_arm_admission_and_completion_ledger_all_eight_statuses_plus_pending_arm2(
        self,
    ) -> None:
        """Verify admission and completion ledger conservation across all 4 tiers, 6 arms, 8 statuses, and pending Arm 2."""
        schedule, observations = _make_base_four_tier_fixture()
        panel = validate_scheduled_panel(schedule, observations)
        self.assertEqual(panel["registration_status"], REGISTRATION_STATUS)
        self.assertEqual(
            panel["arm2_schedule_status"], ARM2_SCHEDULE_STATUS_WITH_HUMAN
        )
        for flag in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
        ):
            self.assertIs(panel[flag], False)
        self.assertIsNone(panel["selected_identifier"])
        self.assertEqual(
            panel["summary_counts"],
            {
                "target_count": 4,
                "scheduled_cell_count": 24,
                "observation_count": 24,
                "gate_a_block_count": 4,
                "gate_b_block_count": 4,
                "compatible_block_count": 4,
            },
        )

        ledger = completion_ledger(panel)
        self.assertIs(ledger["numerators_and_denominators_conserved"], True)
        self.assertIs(
            ledger["pending_excluded_from_terminal_retained_in_scheduled"], True
        )
        overall = ledger["overall"]
        self.assertEqual(overall["scheduled_count"], 24)
        self.assertEqual(overall["pending_count"], 1)
        self.assertEqual(overall["terminal_count"], 23)
        self.assertEqual(overall["completed_count"], 15)
        self.assertEqual(overall["failed_count"], 8)
        self.assertAlmostEqual(
            overall["completed_fraction_of_scheduled"], 15.0 / 24.0, places=12
        )
        self.assertAlmostEqual(
            overall["completed_fraction_of_terminal"], 15.0 / 23.0, places=12
        )
        self.assertEqual(
            overall["status_code_counts"][COMPLETED_STATUS_CODE], 15
        )
        for fail_idx, fail_code in enumerate(U08_FAILURE_STATUS_CODES):
            expected_count = 2 if fail_idx == 1 else 1
            self.assertEqual(
                overall["status_code_counts"][fail_code],
                expected_count,
                msg=f"Unexpected count for {fail_code}",
            )

        self.assertEqual(ledger["by_tier"]["T1"]["scheduled_count"], 6)
        self.assertEqual(ledger["by_tier"]["T1"]["terminal_count"], 6)
        self.assertEqual(ledger["by_tier"]["T1"]["completed_count"], 0)
        self.assertEqual(ledger["by_tier"]["T1"]["failed_count"], 6)
        self.assertEqual(ledger["by_tier"]["T1"]["pending_count"], 0)

        self.assertEqual(ledger["by_tier"]["T2"]["scheduled_count"], 6)
        self.assertEqual(ledger["by_tier"]["T2"]["terminal_count"], 6)
        self.assertEqual(ledger["by_tier"]["T2"]["completed_count"], 4)
        self.assertEqual(ledger["by_tier"]["T2"]["failed_count"], 2)
        self.assertEqual(ledger["by_tier"]["T2"]["pending_count"], 0)

        self.assertEqual(ledger["by_tier"]["T3"]["scheduled_count"], 6)
        self.assertEqual(ledger["by_tier"]["T3"]["terminal_count"], 6)
        self.assertEqual(ledger["by_tier"]["T3"]["completed_count"], 6)
        self.assertEqual(ledger["by_tier"]["T3"]["failed_count"], 0)
        self.assertEqual(ledger["by_tier"]["T3"]["pending_count"], 0)

        self.assertEqual(ledger["by_tier"]["T4"]["scheduled_count"], 6)
        self.assertEqual(ledger["by_tier"]["T4"]["terminal_count"], 5)
        self.assertEqual(ledger["by_tier"]["T4"]["completed_count"], 5)
        self.assertEqual(ledger["by_tier"]["T4"]["failed_count"], 0)
        self.assertEqual(ledger["by_tier"]["T4"]["pending_count"], 1)

        self.assertEqual(ledger["by_arm"]["2"]["scheduled_count"], 4)
        self.assertEqual(ledger["by_arm"]["2"]["pending_count"], 1)
        self.assertEqual(ledger["by_arm"]["2"]["terminal_count"], 3)
        self.assertEqual(ledger["by_arm"]["2"]["completed_count"], 2)
        self.assertEqual(ledger["by_arm"]["2"]["failed_count"], 1)
        for comp_arm in ("1a", "1b", "3a", "3b-refine-only", "3b-plus-readyset"):
            self.assertEqual(ledger["by_arm"][comp_arm]["scheduled_count"], 4)
            self.assertEqual(ledger["by_arm"][comp_arm]["pending_count"], 0)
            self.assertEqual(ledger["by_arm"][comp_arm]["terminal_count"], 4)

        n48_targets = build_owned_synthetic_target_catalog(targets_per_tier=12)
        self.assertEqual(len(n48_targets), 48)
        for tier_id in CANONICAL_TIER_IDS:
            self.assertEqual(
                sum(1 for t in n48_targets if t["tier_id"] == tier_id), 12
            )
        n48_cells = build_owned_synthetic_scheduled_cells(
            n48_targets,
            pending_arm2_target_ids=("T012", "T024", "T036", "T048"),
        )
        self.assertEqual(len(n48_cells), 288)

    def test_03_ordinal_rank_math_gate_a_5arm_gate_b_3arm_and_toy_all6_domains(
        self,
    ) -> None:
        """Verify 5 all-failed Gate A -> 3.0, 3 all-failed Gate B -> 2.0, and 6 all-failed / 4v+2f -> 3.5 / 5.5 in unselected toy domain."""
        schedule, observations = _make_base_four_tier_fixture()
        panel = validate_scheduled_panel(schedule, observations)

        # 1. Gate A computational 5-arm domain (K=5): all 4 targets are ready (T004 pending Arm 2 does NOT block Gate A).
        ranked_gate_a = rank_scheduled_arms(
            panel,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        self.assertEqual(
            ranked_gate_a["summary_counts"],
            {
                "total_block_count": 4,
                "ready_block_count": 4,
                "unready_pending_block_count": 0,
                "scheduled_arm_count_per_block": 5,
            },
        )
        self.assertIs(
            ranked_gate_a["synthetic_unselected_all6_toy_domain"], False
        )
        self.assertIs(ranked_gate_a["is_selected_study_gate"], True)
        gate_a_by_tid = {b["target_id"]: b for b in ranked_gate_a["blocks"]}
        # T001 in Gate A: 5 failed computational arms -> mid-rank 0 + (5 + 1) / 2 = 3.0, rank_sum = 15.0.
        self.assertEqual(gate_a_by_tid["T001"]["failed_mid_rank"], 3.0)
        self.assertEqual(gate_a_by_tid["T001"]["rank_sum"], 15.0)
        for arm_id in COMPUTATIONAL_ARM_IDS:
            self.assertEqual(gate_a_by_tid["T001"]["ranks_by_arm"][arm_id], 3.0)
        # T002 in Gate A: 3 valid computational arms (1a, 1b, 3b-plus-readyset) + 2 failed (3a, 3b-refine-only) -> failed mid-rank 3 + (2 + 1) / 2 = 4.5.
        self.assertEqual(gate_a_by_tid["T002"]["failed_mid_rank"], 4.5)
        self.assertEqual(gate_a_by_tid["T002"]["rank_sum"], 15.0)
        self.assertEqual(
            gate_a_by_tid["T002"]["ranks_by_arm"],
            {
                "1a": 1.0,
                "1b": 2.0,
                "3b-plus-readyset": 3.0,
                "3a": 4.5,
                "3b-refine-only": 4.5,
            },
        )
        # T004 in Gate A: ready with 5 valid computational arms (ranks 1.0..5.0) even though Arm 2 is pending_human_session!
        self.assertIs(gate_a_by_tid["T004"]["analysis_ready"], True)
        self.assertEqual(gate_a_by_tid["T004"]["rank_sum"], 15.0)

        # 2. Staged Gate B human session 3-arm domain (K=3): T001..T003 ready, T004 unready due to pending Arm 2.
        ranked_gate_b = rank_scheduled_arms(
            panel,
            analysis_gate=ANALYSIS_GATE_B_STAGED_HUMAN,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        self.assertEqual(
            ranked_gate_b["summary_counts"],
            {
                "total_block_count": 4,
                "ready_block_count": 3,
                "unready_pending_block_count": 1,
                "scheduled_arm_count_per_block": 3,
            },
        )
        gate_b_by_tid = {b["target_id"]: b for b in ranked_gate_b["blocks"]}
        # T001 in Gate B: all 3 arms (1a, 1b, 2) fail -> mid-rank 0 + (3 + 1) / 2 = 2.0, rank_sum = 6.0.
        self.assertEqual(gate_b_by_tid["T001"]["failed_mid_rank"], 2.0)
        self.assertEqual(gate_b_by_tid["T001"]["rank_sum"], 6.0)
        self.assertEqual(
            gate_b_by_tid["T001"]["ranks_by_arm"],
            {"1a": 2.0, "1b": 2.0, "2": 2.0},
        )
        # T004 in Gate B: pending Arm 2 makes ONLY that Gate B block unready.
        self.assertIs(gate_b_by_tid["T004"]["analysis_ready"], False)
        self.assertEqual(
            gate_b_by_tid["T004"]["ranks_by_arm"],
            {"1a": None, "1b": None, "2": None},
        )

        # 3. Unselected synthetic all-6 formula toy domain (K=6):
        ranked_toy6 = rank_scheduled_arms(
            panel,
            analysis_gate=ANALYSIS_GATE_SYNTHETIC_ALL6_TOY,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        self.assertIs(
            ranked_toy6["synthetic_unselected_all6_toy_domain"], True
        )
        self.assertIs(ranked_toy6["is_selected_study_gate"], False)
        self.assertIs(ranked_toy6["masquerades_as_gate_a_or_gate_b"], False)
        blocks_by_tid = {b["target_id"]: b for b in ranked_toy6["blocks"]}

        # T001 in toy 6-arm domain: 0 valid + 6 failed -> 3.5.
        b_t001 = blocks_by_tid["T001"]
        self.assertIs(b_t001["analysis_ready"], True)
        self.assertEqual(b_t001["failed_mid_rank"], 3.5)
        self.assertEqual(b_t001["rank_sum"], 21.0)
        for arm_id in CANONICAL_ARM_IDS:
            self.assertEqual(b_t001["ranks_by_arm"][arm_id], 3.5)
            self.assertIsNone(b_t001["numerical_delta_r_free_by_arm"][arm_id])

        # T002 in toy 6-arm domain: 4 valid + 2 failed -> failed arms get 5.5.
        b_t002 = blocks_by_tid["T002"]
        self.assertEqual(b_t002["failed_mid_rank"], 5.5)
        self.assertEqual(b_t002["rank_sum"], 21.0)
        self.assertEqual(
            b_t002["ranks_by_arm"],
            {
                "1a": 1.0,
                "1b": 2.0,
                "2": 3.0,
                "3a": 5.5,
                "3b-refine-only": 5.5,
                "3b-plus-readyset": 4.0,
            },
        )

        # T004 in toy 6-arm domain: unready due to pending Arm 2.
        b_t004 = blocks_by_tid["T004"]
        self.assertEqual(b_t004["block_status"], "unready_pending_human_session")
        self.assertIs(b_t004["analysis_ready"], False)

    def test_04_exact_1e_6_tolerance_boundary_and_nontransitive_chained_near_tie_policies(
        self,
    ) -> None:
        """Verify exact 1e-6 tie boundary, non-transitive chained near-tie grouping policies, and invalid policy/gate rejection."""
        targets = [
            {
                "target_id": "T001",
                "tier_id": "T1",
                "d_min": 0.95,
                "source_sha256": _sha256_tag("t001-tie"),
            },
            {
                "target_id": "T002",
                "tier_id": "T2",
                "d_min": 1.25,
                "source_sha256": _sha256_tag("t002-chain"),
            },
        ]
        cells = build_owned_synthetic_scheduled_cells(targets)
        schedule = {
            "schema": STAGE4_SCHEDULE_SCHEMA,
            "schedule_id": "stage4_tie_boundary_schedule_v1",
            "synthetic": True,
            "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
            "source_pins": {"policy": _sha256_tag("policy")},
            "targets": targets,
            "scheduled_cells": cells,
        }

        just_above_1e_6 = math.nextafter(1e-6, math.inf)
        self.assertGreater(just_above_1e_6 - 0.0, 1e-6)
        t001_deltas = {
            "1a": 0.0,
            "1b": 1e-6,
            "3a": just_above_1e_6,
            "3b-refine-only": 0.0060,
            "3b-plus-readyset": 0.0060,
            "2": 0.0050,
        }
        t002_deltas = {
            "1a": 0.0,
            "1b": 0.8e-6,
            "3a": 1.6e-6,
            "3b-plus-readyset": 0.0020,
            "3b-refine-only": 0.0040,
            "2": 0.0080,
        }

        observations = []
        for cell in cells:
            tid = cell["target_id"]
            arm_id = cell["arm_id"]
            delta = t001_deltas[arm_id] if tid == "T001" else t002_deltas[arm_id]
            observations.append(
                {
                    **copy.deepcopy(cell),
                    "status_code": COMPLETED_STATUS_CODE,
                    "delta_r_free": delta,
                    "observation_sha256": _sha256_tag(f"tie::{tid}::{arm_id}"),
                }
            )

        panel = validate_scheduled_panel(schedule, observations)

        ranked_max_span = rank_scheduled_arms(
            panel,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        blocks_max_span = {b["target_id"]: b for b in ranked_max_span["blocks"]}
        self.assertEqual(
            blocks_max_span["T001"]["ranks_by_arm"],
            {
                "1a": 1.5,
                "1b": 1.5,
                "3a": 3.0,
                "3b-refine-only": 4.5,
                "3b-plus-readyset": 4.5,
            },
        )
        self.assertEqual(
            blocks_max_span["T002"]["ranks_by_arm"],
            {
                "1a": 1.5,
                "1b": 1.5,
                "3a": 3.0,
                "3b-plus-readyset": 4.0,
                "3b-refine-only": 5.0,
            },
        )

        ranked_single_link = rank_scheduled_arms(
            panel,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_SINGLE_LINKAGE_CHAIN,
        )
        blocks_single_link = {b["target_id"]: b for b in ranked_single_link["blocks"]}
        self.assertEqual(
            blocks_single_link["T002"]["ranks_by_arm"],
            {
                "1a": 2.0,
                "1b": 2.0,
                "3a": 2.0,
                "3b-plus-readyset": 4.0,
                "3b-refine-only": 5.0,
            },
        )

        for bad_policy in ("", "default", "auto", "u08_live", None, 123):
            with self.subTest(bad_policy=bad_policy):
                with self.assertRaises(ValueError):
                    rank_scheduled_arms(
                        panel,
                        analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
                        tie_group_policy=bad_policy,  # type: ignore[arg-type]
                    )

        for bad_gate in ("", "default", "auto", "all6", "live", None, 123):
            with self.subTest(bad_gate=bad_gate):
                with self.assertRaises(ValueError):
                    rank_scheduled_arms(
                        panel,
                        analysis_gate=bad_gate,  # type: ignore[arg-type]
                        tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
                    )

        with self.assertRaises(TypeError):
            rank_scheduled_arms(
                panel,
                tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
            )  # type: ignore[call-arg]

    def test_05_input_order_invariance_and_unpooled_evaluator_track_workflow_cell_session_blocks(
        self,
    ) -> None:
        """Verify distinct evaluator/track/workflow/cell/session blocks never pool and shuffled inputs yield identical receipts."""
        targets = [
            {
                "target_id": "T001",
                "tier_id": "T1",
                "d_min": 0.92,
                "source_sha256": _sha256_tag("t001"),
            },
            {
                "target_id": "T002",
                "tier_id": "T3",
                "d_min": 1.85,
                "source_sha256": _sha256_tag("t002"),
            },
        ]
        cells_b1 = build_owned_synthetic_scheduled_cells(
            [targets[0]],
            evaluator_id="phenix_model_vs_data",
            study_track_id="clean_null_stability",
            workflow_track_id="comparative_6arm",
            cell_id=None,
        )
        cells_b2 = build_owned_synthetic_scheduled_cells(
            [targets[0]],
            evaluator_id="gemmi_work_fitted_20bin",
            study_track_id="clean_null_stability",
            workflow_track_id="comparative_6arm",
            cell_id=None,
        )
        cells_b3 = build_owned_synthetic_scheduled_cells(
            [targets[0]],
            evaluator_id="phenix_model_vs_data",
            study_track_id="perturbation_recovery",
            workflow_track_id="comparative_6arm",
            cell_id=None,
        )
        cells_b3_extra_arm2 = copy.deepcopy(
            next(c for c in cells_b3 if c["arm_id"] == "2")
        )
        cells_b3_extra_arm2["refiner_id"] = "R02"
        cells_b3_extra_arm2["session_id"] = "S049"
        cells_b3.append(cells_b3_extra_arm2)

        cells_b4 = build_owned_synthetic_scheduled_cells(
            [targets[1]],
            evaluator_id="phenix_model_vs_data",
            study_track_id="parameter_sensitivity",
            workflow_track_id="crossed_factorial",
            cell_id="cell_01",
        )

        all_cells = cells_b1 + cells_b2 + cells_b3 + cells_b4
        schedule = {
            "schema": STAGE4_SCHEDULE_SCHEMA,
            "schedule_id": "stage4_multiblock_unpooled_v1",
            "synthetic": True,
            "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
            "source_pins": {"policy": _sha256_tag("policy")},
            "targets": targets,
            "scheduled_cells": all_cells,
        }

        observations: list[dict[str, Any]] = []
        for idx, cell in enumerate(all_cells):
            arm_idx = CANONICAL_ARM_IDS.index(cell["arm_id"])
            if cell["evaluator_id"] == "gemmi_work_fitted_20bin":
                delta = -0.0010 * float(arm_idx + 1)
            elif cell["session_id"] == "S049":
                delta = -0.0200
            else:
                delta = 0.0010 * float(arm_idx + 1)
            observations.append(
                {
                    **copy.deepcopy(cell),
                    "status_code": COMPLETED_STATUS_CODE,
                    "delta_r_free": delta,
                    "observation_sha256": _sha256_tag(f"multiblock::{idx}"),
                }
            )

        obs_envelope = {
            "schema": STAGE4_OBSERVATIONS_ENVELOPE_SCHEMA,
            "synthetic": True,
            "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
            "source_pins": {"policy": _sha256_tag("policy")},
            "observations": observations,
        }
        panel_ref = validate_scheduled_panel(schedule, obs_envelope)
        ledger_ref = completion_ledger(panel_ref)
        ranked_gate_a_ref = rank_scheduled_arms(
            panel_ref,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        ranked_gate_b_ref = rank_scheduled_arms(
            panel_ref,
            analysis_gate=ANALYSIS_GATE_B_STAGED_HUMAN,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )

        # Gate A has 4 computational blocks (independent of S001 + S049 multiplicity on b3);
        # Gate B has 5 human-session blocks (b1, b2, b3-S001, b3-S049, b4).
        self.assertEqual(
            ranked_gate_a_ref["summary_counts"]["total_block_count"], 4
        )
        self.assertEqual(
            ranked_gate_b_ref["summary_counts"]["total_block_count"], 5
        )

        gate_a_blocks = {
            (b["target_id"], b["evaluator_id"], b["study_track_id"], b["cell_id"]): b
            for b in ranked_gate_a_ref["blocks"]
        }
        self.assertEqual(
            gate_a_blocks[("T001", "phenix_model_vs_data", "clean_null_stability", None)][
                "ranks_by_arm"
            ]["1a"],
            1.0,
        )
        self.assertEqual(
            gate_a_blocks[("T001", "phenix_model_vs_data", "clean_null_stability", None)][
                "ranks_by_arm"
            ]["3b-plus-readyset"],
            5.0,
        )
        self.assertEqual(
            gate_a_blocks[("T001", "gemmi_work_fitted_20bin", "clean_null_stability", None)][
                "ranks_by_arm"
            ]["1a"],
            5.0,
        )
        self.assertEqual(
            gate_a_blocks[("T001", "gemmi_work_fitted_20bin", "clean_null_stability", None)][
                "ranks_by_arm"
            ]["3b-plus-readyset"],
            1.0,
        )

        gate_b_blocks = {
            (b["target_id"], b["evaluator_id"], b["study_track_id"], b["session_id"]): b
            for b in ranked_gate_b_ref["blocks"]
        }
        self.assertEqual(
            gate_b_blocks[("T001", "phenix_model_vs_data", "perturbation_recovery", "S001")][
                "ranks_by_arm"
            ]["2"],
            3.0,
        )
        self.assertEqual(
            gate_b_blocks[("T001", "phenix_model_vs_data", "perturbation_recovery", "S049")][
                "ranks_by_arm"
            ]["2"],
            1.0,
        )

        for seed in (7, 42, 99, 1024):
            rng = random.Random(seed)
            shuffled_schedule = copy.deepcopy(schedule)
            rng.shuffle(shuffled_schedule["targets"])
            rng.shuffle(shuffled_schedule["scheduled_cells"])
            shuffled_obs = copy.deepcopy(observations)
            rng.shuffle(shuffled_obs)

            panel_shuf = validate_scheduled_panel(shuffled_schedule, shuffled_obs)
            ledger_shuf = completion_ledger(panel_shuf)
            ranked_a_shuf = rank_scheduled_arms(
                panel_shuf,
                analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
                tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
            )
            ranked_b_shuf = rank_scheduled_arms(
                panel_shuf,
                analysis_gate=ANALYSIS_GATE_B_STAGED_HUMAN,
                tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
            )
            self.assertEqual(
                canonical_json_bytes(panel_shuf),
                canonical_json_bytes(panel_ref),
            )
            self.assertEqual(
                canonical_json_bytes(ledger_shuf),
                canonical_json_bytes(ledger_ref),
            )
            self.assertEqual(
                canonical_json_bytes(ranked_a_shuf),
                canonical_json_bytes(ranked_gate_a_ref),
            )
            self.assertEqual(
                canonical_json_bytes(ranked_b_shuf),
                canonical_json_bytes(ranked_gate_b_ref),
            )

    def test_06_negative_controls_admission_and_tamper_guards(self) -> None:
        """Verify fail-closed rejection across missing/duplicate/extraneous cells, types, roles, outcomes, and forged governance."""
        base_schedule, base_observations = _make_base_four_tier_fixture()

        # 1. Missing canonical arm in schedule.scheduled_cells (dropping Arm 3a or Arm 2 on T001).
        for dropped_arm in ("3a", "2"):
            with self.subTest(case="missing_arm_in_schedule", dropped_arm=dropped_arm):
                bad_sched = copy.deepcopy(base_schedule)
                bad_sched["scheduled_cells"] = [
                    c
                    for c in bad_sched["scheduled_cells"]
                    if not (c["target_id"] == "T001" and c["arm_id"] == dropped_arm)
                ]
                bad_obs = [
                    o
                    for o in copy.deepcopy(base_observations)
                    if not (o["target_id"] == "T001" and o["arm_id"] == dropped_arm)
                ]
                with self.assertRaisesRegex(
                    ValueError, r"missing required canonical"
                ):
                    validate_scheduled_panel(bad_sched, bad_obs)

        # 2. Missing observation row for a scheduled cell.
        with self.subTest(case="missing_observation_cell"):
            bad_obs = copy.deepcopy(base_observations)[:-1]
            with self.assertRaisesRegex(
                ValueError, r"observations is missing 1 scheduled cell"
            ):
                validate_scheduled_panel(base_schedule, bad_obs)

        # 3. Duplicate scheduled cell and duplicate observation row.
        with self.subTest(case="duplicate_scheduled_cell"):
            bad_sched = copy.deepcopy(base_schedule)
            bad_sched["scheduled_cells"].append(
                copy.deepcopy(bad_sched["scheduled_cells"][0])
            )
            with self.assertRaisesRegex(
                ValueError, r"duplicates scheduled cell identity"
            ):
                validate_scheduled_panel(bad_sched, base_observations)

        with self.subTest(case="duplicate_observation_row"):
            bad_obs = copy.deepcopy(base_observations)
            bad_obs.append(copy.deepcopy(bad_obs[0]))
            with self.assertRaisesRegex(
                ValueError, r"duplicates observation cell identity"
            ):
                validate_scheduled_panel(base_schedule, bad_obs)

        # 4. Extraneous observation row not in schedule.
        with self.subTest(case="extraneous_observation_cell"):
            bad_obs = copy.deepcopy(base_observations)
            extra_row = copy.deepcopy(bad_obs[0])
            extra_row["evaluator_id"] = "extraneous_evaluator"
            bad_obs.append(extra_row)
            with self.assertRaisesRegex(ValueError, r"extraneous"):
                validate_scheduled_panel(base_schedule, bad_obs)

        # 5. Bool, NaN, and Inf in numeric fields (d_min and delta_r_free).
        for bad_num in (True, False, float("nan"), float("inf"), float("-inf")):
            with self.subTest(case="bad_d_min", bad_num=bad_num):
                bad_sched = copy.deepcopy(base_schedule)
                bad_sched["targets"][0]["d_min"] = bad_num
                with self.assertRaises(ValueError):
                    validate_scheduled_panel(bad_sched, base_observations)

            with self.subTest(case="bad_delta_r_free", bad_num=bad_num):
                bad_obs = copy.deepcopy(base_observations)
                completed_row = next(
                    o
                    for o in bad_obs
                    if o["status_code"] == COMPLETED_STATUS_CODE
                )
                completed_row["delta_r_free"] = bad_num
                with self.assertRaises(ValueError):
                    validate_scheduled_panel(base_schedule, bad_obs)

        # 6. Bad tier / d_min mismatch and mixed metadata for a target.
        for bad_tier, bad_d_min in (
            ("T1", 1.10),
            ("T2", 1.50),
            ("T3", 2.80),
            ("T4", 2.79),
            ("T1", 0.0),
            ("T1", -0.5),
            ("T5", 1.00),
        ):
            with self.subTest(
                case="tier_d_min_mismatch", tier=bad_tier, d_min=bad_d_min
            ):
                bad_sched = copy.deepcopy(base_schedule)
                bad_sched["targets"][0]["tier_id"] = bad_tier
                bad_sched["targets"][0]["d_min"] = bad_d_min
                with self.assertRaises(ValueError):
                    validate_scheduled_panel(bad_sched, base_observations)

        with self.subTest(case="mixed_target_metadata"):
            bad_sched = copy.deepcopy(base_schedule)
            bad_sched["scheduled_cells"][0]["d_min"] = 0.99
            with self.assertRaisesRegex(ValueError, r"mixed metadata"):
                validate_scheduled_panel(bad_sched, base_observations)

        # 7. Bad SHA-256 digests and raw PDB accession as target_id.
        for bad_sha in ("abc123", "A" * 64, "g" * 64, None, 12345):
            with self.subTest(case="bad_digest", bad_sha=bad_sha):
                bad_obs = copy.deepcopy(base_observations)
                bad_obs[0]["observation_sha256"] = bad_sha
                with self.assertRaises(ValueError):
                    validate_scheduled_panel(base_schedule, bad_obs)

        with self.subTest(case="raw_pdb_accession_target_id"):
            bad_sched = copy.deepcopy(base_schedule)
            bad_sched["targets"][0]["target_id"] = "1SAR"
            with self.assertRaisesRegex(ValueError, r"PDB accession"):
                validate_scheduled_panel(bad_sched, base_observations)

        # 8. Wrong source_role or forbidden enclave control / non-canonical arm_id.
        for bad_arm, bad_role in (
            ("3a_derivative", ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE),
            ("unmodified_parent_arm3a", "unmodified_parent_arm3a"),
            (
                "hygiene_matched_pre_rsleep_control",
                "hygiene_matched_pre_rsleep_control",
            ),
            ("3a", "unmodified_parent_arm3a"),
            ("3a", "hygiene_matched_pre_rsleep_control"),
            ("3a", COMPARATIVE_DERIVATIVE_SOURCE_ROLE),
            ("1a", ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE),
        ):
            with self.subTest(
                case="wrong_arm_or_source_role", arm=bad_arm, role=bad_role
            ):
                bad_sched = copy.deepcopy(base_schedule)
                bad_obs = copy.deepcopy(base_observations)
                target_arm = "3a" if bad_arm != "1a" else "1a"
                for row in (*bad_sched["scheduled_cells"], *bad_obs):
                    if row["target_id"] == "T001" and row["arm_id"] == target_arm:
                        row["arm_id"] = bad_arm
                        row["source_role"] = bad_role
                with self.assertRaises(ValueError):
                    validate_scheduled_panel(bad_sched, bad_obs)

        # 9. Terminal failure with numeric delta_r_free or COMPLETED_COMMENSURABLE with None.
        with self.subTest(case="terminal_failure_with_numeric_delta_r_free"):
            bad_obs = copy.deepcopy(base_observations)
            failed_row = next(
                o
                for o in bad_obs
                if o["status_code"] in U08_FAILURE_STATUS_CODES
            )
            failed_row["delta_r_free"] = 0.0
            with self.assertRaisesRegex(
                ValueError, r"no invented numeric outcome"
            ):
                validate_scheduled_panel(base_schedule, bad_obs)

        with self.subTest(case="completed_with_null_delta_r_free"):
            bad_obs = copy.deepcopy(base_observations)
            completed_row = next(
                o
                for o in bad_obs
                if o["status_code"] == COMPLETED_STATUS_CODE
            )
            completed_row["delta_r_free"] = None
            with self.assertRaisesRegex(
                ValueError, r"requires a finite numeric delta_r_free"
            ):
                validate_scheduled_panel(base_schedule, bad_obs)

        # 10. Pending human session treated as completed, or used as status_code, or placed on computational arm.
        with self.subTest(case="pending_treated_as_completed"):
            bad_obs = copy.deepcopy(base_observations)
            pending_row = next(
                o
                for o in bad_obs
                if o["scheduled_disposition"] == PENDING_HUMAN_SESSION_DISPOSITION
            )
            pending_row["status_code"] = COMPLETED_STATUS_CODE
            pending_row["delta_r_free"] = -0.0020
            with self.assertRaisesRegex(
                ValueError, r"status_code must be None"
            ):
                validate_scheduled_panel(base_schedule, bad_obs)

        with self.subTest(case="pending_used_as_ninth_status_code"):
            bad_obs = copy.deepcopy(base_observations)
            active_row = next(
                o
                for o in bad_obs
                if o["scheduled_disposition"] == SCHEDULED_ACTIVE_DISPOSITION
            )
            active_row["status_code"] = PENDING_HUMAN_SESSION_DISPOSITION
            with self.assertRaisesRegex(
                ValueError, r"not a 9th U08 status code"
            ):
                validate_scheduled_panel(base_schedule, bad_obs)

        with self.subTest(case="pending_on_computational_arm"):
            bad_sched = copy.deepcopy(base_schedule)
            bad_obs = copy.deepcopy(base_observations)
            for row in (*bad_sched["scheduled_cells"], *bad_obs):
                if row["target_id"] == "T001" and row["arm_id"] == "1a":
                    row["scheduled_disposition"] = PENDING_HUMAN_SESSION_DISPOSITION
            with self.assertRaisesRegex(
                ValueError, r"only human Arm '2' may be pending_human_session"
            ):
                validate_scheduled_panel(bad_sched, bad_obs)

        # 11. Nested forged governance or provider/model selection claims.
        forged_snippets: tuple[dict[str, Any], ...] = (
            {"frozen_result_free": True},
            {"held_out_enrolled": True},
            {"execution_authorized": True},
            {"outcomes_included": True},
            {"development_frozen": True},
            {"sequence_fold_dedup_verified": True},
            {"registration_status": "frozen_result_free"},
            {"selected_identifier": "gpt-4o-2026-11-15"},
            {"selected_provider": "openai"},
            {"selected_model": "claude-3-5-sonnet"},
        )
        for forged in forged_snippets:
            with self.subTest(case="nested_forged_governance", forged=forged):
                bad_sched = copy.deepcopy(base_schedule)
                bad_sched["targets"][0] = {
                    **bad_sched["targets"][0],
                    **forged,
                }
                with self.assertRaises(ValueError):
                    validate_scheduled_panel(bad_sched, base_observations)

        # 12. Post-admission tampering with panel receipt fails closed in completion_ledger and rank_scheduled_arms.
        valid_panel = validate_scheduled_panel(base_schedule, base_observations)
        tampered_panel = copy.deepcopy(valid_panel)
        tampered_panel["observations"][0]["status_code"] = COMPLETED_STATUS_CODE
        tampered_panel["observations"][0]["delta_r_free"] = -0.0010
        with self.assertRaisesRegex(
            ValueError, r"panel_receipt_sha256 mismatch"
        ):
            validate_admitted_panel_receipt(tampered_panel)
        with self.assertRaisesRegex(
            ValueError, r"panel_receipt_sha256 mismatch"
        ):
            completion_ledger(tampered_panel)
        with self.assertRaisesRegex(
            ValueError, r"panel_receipt_sha256 mismatch"
        ):
            rank_scheduled_arms(
                tampered_panel,
                analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
                tie_group_policy=SUPPORTED_SYNTHETIC_TIE_GROUP_POLICIES[0],
            )

    def test_07_resealed_panel_semantic_replay_and_arm3a_autodetect_mismatch_scope(
        self,
    ) -> None:
        """Verify full non-recursive semantic replay on resealed panel receipts (#1689) and Arm 3a-only INCOMMENSURABLE_ARM3A_AUTODETECT_MISMATCH (#1690)."""
        base_schedule, base_observations = _make_base_four_tier_fixture()
        valid_panel = validate_scheduled_panel(base_schedule, base_observations)

        with mock.patch.object(
            stage4_mod,
            "validate_scheduled_panel",
            side_effect=RuntimeError("recursive_public_admission_call_forbidden"),
        ):
            revalidated = validate_admitted_panel_receipt(valid_panel)
            self.assertEqual(
                canonical_json_bytes(revalidated),
                canonical_json_bytes(valid_panel),
            )
            ledger_ok = completion_ledger(valid_panel)
            self.assertEqual(ledger_ok["overall"]["scheduled_count"], 24)
            ranked_ok = rank_scheduled_arms(
                valid_panel,
                analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
                tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
            )
            self.assertEqual(
                ranked_ok["summary_counts"]["total_block_count"], 4
            )

        def _assert_resealed_panel_rejected(
            mutated_panel: dict[str, Any],
            expected_regex: str,
            *,
            label: str,
        ) -> None:
            resealed = _reseal_panel_receipt(mutated_panel)
            with self.subTest(
                resealed_case=label, consumer="validate_admitted_panel_receipt"
            ):
                with self.assertRaisesRegex(ValueError, expected_regex):
                    validate_admitted_panel_receipt(resealed)
            with self.subTest(
                resealed_case=label, consumer="completion_ledger"
            ):
                with self.assertRaisesRegex(ValueError, expected_regex):
                    completion_ledger(resealed)
            with self.subTest(
                resealed_case=label, consumer="rank_scheduled_arms"
            ):
                with self.assertRaisesRegex(ValueError, expected_regex):
                    rank_scheduled_arms(
                        resealed,
                        analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
                        tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
                    )

        p_drop_one_fail = copy.deepcopy(valid_panel)
        first_fail_idx = next(
            i
            for i, row in enumerate(p_drop_one_fail["observations"])
            if row["status_code"] in U08_FAILURE_STATUS_CODES
        )
        p_drop_one_fail["observations"].pop(first_fail_idx)
        _assert_resealed_panel_rejected(
            p_drop_one_fail,
            r"observations is missing 1 scheduled cell",
            label="remove_one_failed_observation",
        )

        p_drop_t001_obs = copy.deepcopy(valid_panel)
        p_drop_t001_obs["observations"] = [
            row
            for row in p_drop_t001_obs["observations"]
            if row["target_id"] != "T001"
        ]
        _assert_resealed_panel_rejected(
            p_drop_t001_obs,
            r"observations is missing 6 scheduled cell",
            label="remove_all_observations_of_target_t001",
        )

        p_drop_t001_cells_and_obs = copy.deepcopy(valid_panel)
        p_drop_t001_cells_and_obs["scheduled_cells"] = [
            row
            for row in p_drop_t001_cells_and_obs["scheduled_cells"]
            if row["target_id"] != "T001"
        ]
        p_drop_t001_cells_and_obs["observations"] = [
            row
            for row in p_drop_t001_cells_and_obs["observations"]
            if row["target_id"] != "T001"
        ]
        _assert_resealed_panel_rejected(
            p_drop_t001_cells_and_obs,
            r"schedule\.targets contains target\(s\) with no scheduled cells: \['T001'\]",
            label="remove_scheduled_cells_and_observations_of_target_t001",
        )

        p_dup_sched = copy.deepcopy(valid_panel)
        p_dup_sched["scheduled_cells"].append(
            copy.deepcopy(p_dup_sched["scheduled_cells"][0])
        )
        _assert_resealed_panel_rejected(
            p_dup_sched,
            r"duplicates scheduled cell identity",
            label="duplicate_scheduled_cell_resealed",
        )

        p_dup_obs = copy.deepcopy(valid_panel)
        p_dup_obs["observations"].append(
            copy.deepcopy(p_dup_obs["observations"][0])
        )
        _assert_resealed_panel_rejected(
            p_dup_obs,
            r"duplicates observation cell identity",
            label="duplicate_observation_cell_resealed",
        )

        p_missing_arm = copy.deepcopy(valid_panel)
        p_missing_arm["scheduled_cells"] = [
            row
            for row in p_missing_arm["scheduled_cells"]
            if not (row["target_id"] == "T001" and row["arm_id"] == "3a")
        ]
        p_missing_arm["observations"] = [
            row
            for row in p_missing_arm["observations"]
            if not (row["target_id"] == "T001" and row["arm_id"] == "3a")
        ]
        _assert_resealed_panel_rejected(
            p_missing_arm,
            r"missing required canonical",
            label="missing_arm_in_block_resealed",
        )

        p_fail_with_delta = copy.deepcopy(valid_panel)
        p_fail_with_delta["observations"][0]["delta_r_free"] = -0.0020
        _assert_resealed_panel_rejected(
            p_fail_with_delta,
            r"no invented numeric outcome",
            label="failed_row_with_delta_resealed",
        )

        p_comp_null_delta = copy.deepcopy(valid_panel)
        comp_obs = next(
            row
            for row in p_comp_null_delta["observations"]
            if row["status_code"] == COMPLETED_STATUS_CODE
        )
        comp_obs["delta_r_free"] = None
        _assert_resealed_panel_rejected(
            p_comp_null_delta,
            r"requires a finite numeric delta_r_free",
            label="completed_row_with_null_delta_resealed",
        )

        p_pending_completed = copy.deepcopy(valid_panel)
        pend_obs = next(
            row
            for row in p_pending_completed["observations"]
            if row["scheduled_disposition"] == PENDING_HUMAN_SESSION_DISPOSITION
        )
        pend_obs["status_code"] = COMPLETED_STATUS_CODE
        pend_obs["delta_r_free"] = -0.0010
        _assert_resealed_panel_rejected(
            p_pending_completed,
            r"status_code must be None",
            label="pending_row_marked_completed_resealed",
        )

        p_bad_obs_sha = copy.deepcopy(valid_panel)
        p_bad_obs_sha["observations"][0]["observation_sha256"] = "not_a_valid_sha256"
        _assert_resealed_panel_rejected(
            p_bad_obs_sha,
            r"64-character lowercase hex SHA-256",
            label="malformed_observation_sha256_resealed",
        )

        p_syn_false = copy.deepcopy(valid_panel)
        p_syn_false["synthetic"] = False
        _assert_resealed_panel_rejected(
            p_syn_false,
            r"schedule\.synthetic must be True",
            label="synthetic_false_resealed",
        )

        p_bad_origin = copy.deepcopy(valid_panel)
        p_bad_origin["synthetic_origin"] = "unverified_external_origin"
        _assert_resealed_panel_rejected(
            p_bad_origin,
            r"schedule\.synthetic_origin must be",
            label="wrong_synthetic_origin_resealed",
        )

        p_bad_contract_ver = copy.deepcopy(valid_panel)
        p_bad_contract_ver["contract_version"] = "phenix_stage4_u08_stats_v0"
        _assert_resealed_panel_rejected(
            p_bad_contract_ver,
            r"panel\.contract_version must be",
            label="wrong_contract_version_resealed",
        )

        p_bad_summary = copy.deepcopy(valid_panel)
        p_bad_summary["summary_counts"]["scheduled_cell_count"] = 23
        _assert_resealed_panel_rejected(
            p_bad_summary,
            r"panel\.summary_counts mismatch against replayed admission",
            label="wrong_summary_count_resealed",
        )

        p_extra_field = copy.deepcopy(valid_panel)
        p_extra_field["extra_unknown_field"] = "unexpected"
        _assert_resealed_panel_rejected(
            p_extra_field,
            r"panel keys must be",
            label="extra_unknown_field_resealed",
        )

        p_reordered_obs = copy.deepcopy(valid_panel)
        p_reordered_obs["observations"] = list(
            reversed(p_reordered_obs["observations"])
        )
        _assert_resealed_panel_rejected(
            p_reordered_obs,
            r"does not match canonical replayed admission receipt",
            label="non_canonical_observation_order_resealed",
        )

        p_bad_pin = copy.deepcopy(valid_panel)
        p_bad_pin["source_pins"]["approved_policy_note"]["sha256"] = "bad_pin_digest"
        _assert_resealed_panel_rejected(
            p_bad_pin,
            r"64-character lowercase hex SHA-256",
            label="malformed_source_pin_resealed",
        )

        t001_3a_obs = next(
            row
            for row in valid_panel["observations"]
            if row["target_id"] == "T001" and row["arm_id"] == "3a"
        )
        self.assertEqual(
            t001_3a_obs["status_code"],
            ARM3A_AUTODETECT_MISMATCH_STATUS_CODE,
        )
        self.assertEqual(
            ledger_ok["by_arm"]["3a"]["status_code_counts"][
                ARM3A_AUTODETECT_MISMATCH_STATUS_CODE
            ],
            1,
        )

        for non_3a_arm in (
            "1a",
            "1b",
            "2",
            "3b-refine-only",
            "3b-plus-readyset",
        ):
            with self.subTest(
                case="arm3a_autodetect_mismatch_initial_path",
                arm_id=non_3a_arm,
            ):
                bad_obs = copy.deepcopy(base_observations)
                target_row = next(
                    row
                    for row in bad_obs
                    if row["target_id"] == "T002"
                    and row["arm_id"] == non_3a_arm
                )
                target_row["status_code"] = (
                    ARM3A_AUTODETECT_MISMATCH_STATUS_CODE
                )
                target_row["delta_r_free"] = None
                with self.assertRaisesRegex(
                    ValueError,
                    r"INCOMMENSURABLE_ARM3A_AUTODETECT_MISMATCH.*applicable only to canonical arm '3a'",
                ):
                    validate_scheduled_panel(base_schedule, bad_obs)

            p_non_3a = copy.deepcopy(valid_panel)
            panel_target_row = next(
                row
                for row in p_non_3a["observations"]
                if row["target_id"] == "T002" and row["arm_id"] == non_3a_arm
            )
            panel_target_row["status_code"] = (
                ARM3A_AUTODETECT_MISMATCH_STATUS_CODE
            )
            panel_target_row["delta_r_free"] = None
            _assert_resealed_panel_rejected(
                p_non_3a,
                r"INCOMMENSURABLE_ARM3A_AUTODETECT_MISMATCH.*applicable only to canonical arm '3a'",
                label=f"arm3a_autodetect_mismatch_resealed_arm_{non_3a_arm}",
            )

    def test_08_gate_a_gate_b_domains_bound_ledger_and_typed_block_identity(
        self,
    ) -> None:
        """Verify Gate A invariance to Arm 2 states/repeats, computational-only schedules, Gate B session blocks, bound ledger replay (#1691), and typed block IDs (#1692)."""
        base_schedule, base_observations = _make_base_four_tier_fixture()
        panel_pending_t004 = validate_scheduled_panel(
            base_schedule, base_observations
        )
        rank_gate_a_pending = rank_scheduled_arms(
            panel_pending_t004,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )

        # 1. Computational-only schedule (Arm 2 staged-absent across all targets):
        comp_only_schedule = copy.deepcopy(base_schedule)
        comp_only_schedule["scheduled_cells"] = [
            c for c in comp_only_schedule["scheduled_cells"] if c["arm_id"] != "2"
        ]
        comp_only_observations = [
            o for o in copy.deepcopy(base_observations) if o["arm_id"] != "2"
        ]
        panel_comp_only = validate_scheduled_panel(
            comp_only_schedule, comp_only_observations
        )
        self.assertEqual(
            panel_comp_only["arm2_schedule_status"],
            ARM2_SCHEDULE_STATUS_STAGED_ABSENT,
        )
        self.assertEqual(
            panel_comp_only["summary_counts"],
            {
                "target_count": 4,
                "scheduled_cell_count": 20,
                "observation_count": 20,
                "gate_a_block_count": 4,
                "gate_b_block_count": 0,
                "compatible_block_count": 4,
            },
        )
        ledger_comp_only = completion_ledger(panel_comp_only)
        self.assertEqual(ledger_comp_only["overall"]["scheduled_count"], 20)
        self.assertEqual(
            ledger_comp_only["by_arm"]["2"]["scheduled_count"], 0
        )
        self.assertIsNone(
            ledger_comp_only["by_arm"]["2"]["completed_fraction_of_terminal"]
        )
        rank_gate_a_comp_only = rank_scheduled_arms(
            panel_comp_only,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        # Gate A blocks on computational-only schedule must be identical to Gate A blocks on pending-Arm2 6-arm schedule!
        self.assertEqual(
            canonical_json_bytes({"blocks": rank_gate_a_comp_only["blocks"]}),
            canonical_json_bytes({"blocks": rank_gate_a_pending["blocks"]}),
        )
        self.assertEqual(
            canonical_json_bytes(
                rank_gate_a_comp_only["analysis_gate_subset_ledger"]["overall"]
            ),
            canonical_json_bytes(
                rank_gate_a_pending["analysis_gate_subset_ledger"]["overall"]
            ),
        )
        # Gate B and synthetic_all6_toy must fail closed on a computational-only schedule where Arm 2 is staged-absent.
        for gate_requiring_arm2 in (
            ANALYSIS_GATE_B_STAGED_HUMAN,
            ANALYSIS_GATE_SYNTHETIC_ALL6_TOY,
        ):
            with self.assertRaisesRegex(
                ValueError, r"staged_absent_computational_only"
            ):
                rank_scheduled_arms(
                    panel_comp_only,
                    analysis_gate=gate_requiring_arm2,
                    tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
                )

        # 2. Full 6-arm schedule where T004 Arm 2 completes, changes outcome, or adds overlap/repeat human sessions:
        sched_completed_t004 = copy.deepcopy(base_schedule)
        obs_completed_t004 = copy.deepcopy(base_observations)
        for row in (*sched_completed_t004["scheduled_cells"], *obs_completed_t004):
            if row["target_id"] == "T004" and row["arm_id"] == "2":
                row["scheduled_disposition"] = SCHEDULED_ACTIVE_DISPOSITION
        for row in obs_completed_t004:
            if row["target_id"] == "T004" and row["arm_id"] == "2":
                row["status_code"] = COMPLETED_STATUS_CODE
                row["delta_r_free"] = -0.0250  # beats every computational arm

        # Also add an overlap session (R02/S049, pending) and a repeat session (R01/S073, completed with +0.0250) on T003:
        t003_arm2_sched = next(
            c
            for c in sched_completed_t004["scheduled_cells"]
            if c["target_id"] == "T003" and c["arm_id"] == "2"
        )
        overlap_sched = {
            **copy.deepcopy(t003_arm2_sched),
            "refiner_id": "R02",
            "session_id": "S049",
            "scheduled_disposition": PENDING_HUMAN_SESSION_DISPOSITION,
        }
        repeat_sched = {
            **copy.deepcopy(t003_arm2_sched),
            "refiner_id": "R01",
            "session_id": "S073",
            "scheduled_disposition": SCHEDULED_ACTIVE_DISPOSITION,
        }
        sched_completed_t004["scheduled_cells"].extend(
            [overlap_sched, repeat_sched]
        )
        obs_completed_t004.extend(
            [
                {
                    **copy.deepcopy(overlap_sched),
                    "status_code": None,
                    "delta_r_free": None,
                    "observation_sha256": _sha256_tag("obs::T003::2::S049"),
                },
                {
                    **copy.deepcopy(repeat_sched),
                    "status_code": COMPLETED_STATUS_CODE,
                    "delta_r_free": 0.0250,
                    "observation_sha256": _sha256_tag("obs::T003::2::S073"),
                },
            ]
        )

        panel_multi_human = validate_scheduled_panel(
            sched_completed_t004, obs_completed_t004
        )
        rank_gate_a_multi_human = rank_scheduled_arms(
            panel_multi_human,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        # Gate A blocks remain 100% byte-identical when Arm 2 completes, changes delta_r_free, or adds overlap/repeat sessions!
        self.assertEqual(
            canonical_json_bytes({"blocks": rank_gate_a_multi_human["blocks"]}),
            canonical_json_bytes({"blocks": rank_gate_a_pending["blocks"]}),
        )

        # In Gate B, panel_multi_human has 6 session blocks (1 on T001, 1 on T002, 3 on T003, 1 on T004):
        # 5 ready blocks (including newly completed T004 and T003 S003/S073) and 1 unready block (ONLY T003 S049!).
        rank_gate_b_multi_human = rank_scheduled_arms(
            panel_multi_human,
            analysis_gate=ANALYSIS_GATE_B_STAGED_HUMAN,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        self.assertEqual(
            rank_gate_b_multi_human["summary_counts"],
            {
                "total_block_count": 6,
                "ready_block_count": 5,
                "unready_pending_block_count": 1,
                "scheduled_arm_count_per_block": 3,
            },
        )
        gate_b_by_target_sess = {
            (b["target_id"], b["refiner_id"], b["session_id"]): b
            for b in rank_gate_b_multi_human["blocks"]
        }
        # T004 (R01, S004) is now ready in Gate B with Arm 2 rank 1.0:
        self.assertIs(
            gate_b_by_target_sess[("T004", "R01", "S004")]["analysis_ready"],
            True,
        )
        self.assertEqual(
            gate_b_by_target_sess[("T004", "R01", "S004")]["ranks_by_arm"],
            {"2": 1.0, "1a": 2.0, "1b": 3.0},
        )
        # On T003: (R03, S003) is ready with Arm 2 rank 3.0; (R01, S073) is ready with Arm 2 rank 3.0;
        # ONLY (R02, S049) is unready_pending_human_session!
        self.assertIs(
            gate_b_by_target_sess[("T003", "R03", "S003")]["analysis_ready"],
            True,
        )
        self.assertIs(
            gate_b_by_target_sess[("T003", "R01", "S073")]["analysis_ready"],
            True,
        )
        self.assertIs(
            gate_b_by_target_sess[("T003", "R02", "S049")]["analysis_ready"],
            False,
        )
        for b in rank_gate_b_multi_human["blocks"]:
            lineage = b["matched_comparator_lineage"]
            self.assertIsNotNone(lineage)
            self.assertIs(lineage["controllers_pooled"], False)
            self.assertIs(lineage["human_sessions_pooled"], False)
            self.assertIs(lineage["live_human_repeat_weighting_selected"], False)

        # Synthetic all-6 toy domain must refuse multi-session human slices rather than guessing repeat weighting:
        with self.assertRaisesRegex(
            ValueError, r"refuses slice.*with 3 Arm '2' sessions"
        ):
            rank_scheduled_arms(
                panel_multi_human,
                analysis_gate=ANALYSIS_GATE_SYNTHETIC_ALL6_TOY,
                tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
            )

        # 3. #1691: Bound completion ledger verification and distinction from analysis_gate_subset_ledger:
        full_ledger = completion_ledger(panel_multi_human)
        self.assertEqual(
            rank_gate_a_multi_human["bound_completion_ledger_sha256"],
            full_ledger["ledger_receipt_sha256"],
        )
        self.assertEqual(
            canonical_json_bytes(
                rank_gate_a_multi_human["bound_completion_ledger"]
            ),
            canonical_json_bytes(full_ledger),
        )
        # Full schedule has 26 scheduled cells (20 computational + 6 human, 1 pending),
        # while Gate A subset ledger has 20 scheduled cells (0 pending) and Gate B subset ledger has 14 cells (8 controller + 6 human, 1 pending).
        self.assertEqual(
            rank_gate_a_multi_human["bound_completion_ledger"]["overall"][
                "scheduled_count"
            ],
            26,
        )
        self.assertEqual(
            rank_gate_a_multi_human["analysis_gate_subset_ledger"]["overall"][
                "scheduled_count"
            ],
            20,
        )
        self.assertEqual(
            rank_gate_b_multi_human["analysis_gate_subset_ledger"]["overall"][
                "scheduled_count"
            ],
            14,
        )

        # Passing valid completion_ledger_receipt explicitly succeeds:
        rank_with_explicit_ledger = rank_scheduled_arms(
            panel_multi_human,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
            completion_ledger_receipt=full_ledger,
        )
        self.assertEqual(
            canonical_json_bytes(rank_with_explicit_ledger),
            canonical_json_bytes(rank_gate_a_multi_human),
        )

        # Passing ledger from a different panel (mismatched panel_receipt_sha256) fails closed:
        other_ledger = completion_ledger(panel_pending_t004)
        with self.assertRaisesRegex(
            ValueError, r"does not match bound panel_receipt_sha256"
        ):
            rank_scheduled_arms(
                panel_multi_human,
                analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
                tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
                completion_ledger_receipt=other_ledger,
            )

        # Passing a RESEALED ledger with altered counts/rates for the same panel_receipt_sha256 fails closed:
        tampered_ledger = copy.deepcopy(full_ledger)
        tampered_ledger["overall"]["completed_count"] = 25
        resealed_bad_ledger = _reseal_ledger_receipt(tampered_ledger)
        with self.assertRaisesRegex(
            ValueError, r"do not match replayed completion_ledger"
        ):
            validate_completion_ledger_receipt(
                resealed_bad_ledger, panel=panel_multi_human
            )
        with self.assertRaisesRegex(
            ValueError, r"do not match replayed completion_ledger"
        ):
            rank_scheduled_arms(
                panel_multi_human,
                analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
                tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
                completion_ledger_receipt=resealed_bad_ledger,
            )

        # Undefined rates remain null through public ledger and rank replay (#1817).
        fraction_keys = (
            "completed_fraction_of_scheduled",
            "terminal_fraction_of_scheduled",
            "pending_fraction_of_scheduled",
            "completed_fraction_of_terminal",
        )
        gate_a_arm_ids = (
            "1a",
            "1b",
            "3a",
            "3b-refine-only",
            "3b-plus-readyset",
        )

        def _assert_gate_a_ledger_domain(ledger: dict[str, Any]) -> None:
            self.assertEqual(ledger["included_arm_ids"], list(gate_a_arm_ids))
            self.assertEqual(ledger["excluded_arm_ids"], ["2"])
            self.assertEqual(set(ledger["by_arm"]), set(gate_a_arm_ids))
            self.assertNotIn("2", ledger["by_arm"])
            self.assertEqual(
                set(ledger["by_tier_and_arm"]), set(CANONICAL_TIER_IDS)
            )
            for tier_arms in ledger["by_tier_and_arm"].values():
                self.assertEqual(set(tier_arms), set(gate_a_arm_ids))
                self.assertNotIn("2", tier_arms)

        _assert_gate_a_ledger_domain(
            rank_gate_a_comp_only["analysis_gate_subset_ledger"]
        )
        for fraction_key in fraction_keys:
            self.assertIsNone(ledger_comp_only["by_arm"]["2"][fraction_key])
            self.assertIsNone(
                rank_gate_a_comp_only["bound_completion_ledger"]
                ["by_arm"]["2"][fraction_key]
            )

        for pending_human in (False, True):
            with self.subTest(empty_schedule_rates_pending_human=pending_human):
                one_tier_targets = [
                    build_owned_synthetic_target_catalog(targets_per_tier=1)[0]
                ]
                one_tier_cells = build_owned_synthetic_scheduled_cells(
                    one_tier_targets,
                    include_human_arm2=pending_human,
                    pending_arm2_target_ids=("T001",) if pending_human else (),
                )
                one_tier_schedule = {
                    "schema": STAGE4_SCHEDULE_SCHEMA,
                    "schedule_id": (
                        "owned_pending_human_rate_fixture"
                        if pending_human
                        else "owned_all_failure_rate_fixture"
                    ),
                    "synthetic": True,
                    "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
                    "source_pins": {"owned_fixture": "a" * 64},
                    "targets": one_tier_targets,
                    "scheduled_cells": one_tier_cells,
                }
                one_tier_observations = []
                for cell in one_tier_cells:
                    status = (
                        None
                        if pending_human and cell["arm_id"] == "2"
                        else (
                            COMPLETED_STATUS_CODE
                            if pending_human
                            else U08_FAILURE_STATUS_CODES[0]
                        )
                    )
                    one_tier_observations.append(
                        {
                            **cell,
                            "status_code": status,
                            "delta_r_free": (
                                0.0 if status == COMPLETED_STATUS_CODE else None
                            ),
                            "observation_sha256": "b" * 64,
                        }
                    )
                one_tier_panel = validate_scheduled_panel(
                    one_tier_schedule, one_tier_observations
                )
                one_tier_ledger = completion_ledger(one_tier_panel)
                self.assertEqual(
                    validate_completion_ledger_receipt(
                        one_tier_ledger, panel=one_tier_panel
                    ),
                    one_tier_ledger,
                )
                one_tier_rank = rank_scheduled_arms(
                    one_tier_panel,
                    analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
                    tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
                    completion_ledger_receipt=one_tier_ledger,
                )
                self.assertEqual(
                    one_tier_rank["bound_completion_ledger"], one_tier_ledger
                )
                for rate_ledger in (
                    one_tier_ledger,
                    one_tier_rank["bound_completion_ledger"],
                    one_tier_rank["analysis_gate_subset_ledger"],
                ):
                    for absent_tier in CANONICAL_TIER_IDS[1:]:
                        empty_slices = [rate_ledger["by_tier"][absent_tier]]
                        empty_slices.extend(
                            rate_ledger["by_tier_and_arm"][absent_tier].values()
                        )
                        for empty_slice in empty_slices:
                            self.assertEqual(empty_slice["scheduled_count"], 0)
                            for fraction_key in fraction_keys:
                                self.assertIsNone(empty_slice[fraction_key])
                selected_slice = (
                    one_tier_ledger["by_arm"]["2"]
                    if pending_human
                    else one_tier_ledger["overall"]
                )
                self.assertEqual(
                    tuple(
                        selected_slice[key]
                        for key in (
                            "scheduled_count",
                            "terminal_count",
                            "completed_count",
                            "failed_count",
                            "pending_count",
                        )
                    ),
                    (1, 0, 0, 0, 1) if pending_human else (5, 5, 0, 5, 0),
                )
                self.assertEqual(
                    tuple(selected_slice[key] for key in fraction_keys),
                    (0.0, 0.0, 1.0, None)
                    if pending_human
                    else (0.0, 1.0, 0.0, 0.0),
                )
                _assert_gate_a_ledger_domain(
                    one_tier_rank["analysis_gate_subset_ledger"]
                )
                for fraction_key in fraction_keys:
                    false_zero = copy.deepcopy(one_tier_ledger)
                    false_zero["by_tier"][CANONICAL_TIER_IDS[1]][
                        fraction_key
                    ] = 0.0
                    false_zero = _reseal_ledger_receipt(false_zero)
                    with self.assertRaisesRegex(
                        ValueError, r"do not match replayed completion_ledger"
                    ):
                        validate_completion_ledger_receipt(
                            false_zero, panel=one_tier_panel
                        )
                    with self.assertRaisesRegex(
                        ValueError, r"do not match replayed completion_ledger"
                    ):
                        rank_scheduled_arms(
                            one_tier_panel,
                            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
                            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
                            completion_ledger_receipt=false_zero,
                        )

        # 4. #1692: Typed block identity — null cell_id vs literal "default"/"null" and delimiter-containing identifiers never collide:
        t1_only = [base_schedule["targets"][0]]
        cells_null = build_owned_synthetic_scheduled_cells(
            t1_only,
            evaluator_id="eval::alpha",
            study_track_id="clean_null_stability",
            workflow_track_id="wf_track",
            cell_id=None,
            include_human_arm2=False,
        )
        cells_literal_default = build_owned_synthetic_scheduled_cells(
            t1_only,
            evaluator_id="eval::alpha",
            study_track_id="clean_null_stability",
            workflow_track_id="wf_track",
            cell_id="default",
            include_human_arm2=False,
        )
        cells_delim_shifted = build_owned_synthetic_scheduled_cells(
            t1_only,
            evaluator_id="eval",
            study_track_id="clean_null_stability",
            workflow_track_id="alpha::wf_track",
            cell_id="default",
            include_human_arm2=False,
        )
        combined_cells = cells_null + cells_literal_default + cells_delim_shifted
        sched_id_test = {
            "schema": STAGE4_SCHEDULE_SCHEMA,
            "schedule_id": "stage4_block_id_collision_resistance_v1",
            "synthetic": True,
            "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
            "source_pins": {"policy": _sha256_tag("policy")},
            "targets": t1_only,
            "scheduled_cells": combined_cells,
        }
        obs_id_test = [
            {
                **copy.deepcopy(c),
                "status_code": COMPLETED_STATUS_CODE,
                "delta_r_free": -0.0010 * float(idx + 1),
                "observation_sha256": _sha256_tag(f"id_test::{idx}"),
            }
            for idx, c in enumerate(combined_cells)
        ]
        panel_id_test = validate_scheduled_panel(sched_id_test, obs_id_test)
        ranked_id_test = rank_scheduled_arms(
            panel_id_test,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        self.assertEqual(len(ranked_id_test["blocks"]), 3)
        block_ids = [b["block_id"] for b in ranked_id_test["blocks"]]
        self.assertEqual(len(set(block_ids)), 3)
        by_cell_and_eval = {
            (b["evaluator_id"], b["workflow_track_id"], b["cell_id"]): b
            for b in ranked_id_test["blocks"]
        }
        b_null = by_cell_and_eval[("eval::alpha", "wf_track", None)]
        b_def = by_cell_and_eval[("eval::alpha", "wf_track", "default")]
        b_shift = by_cell_and_eval[("eval", "alpha::wf_track", "default")]
        self.assertEqual(
            b_null["block_identity"]["cell_id"],
            {"kind": "null", "value": None},
        )
        self.assertEqual(
            b_def["block_identity"]["cell_id"],
            {"kind": "string", "value": "default"},
        )
        self.assertNotEqual(b_null["block_id"], b_def["block_id"])
        self.assertNotEqual(b_def["block_id"], b_shift["block_id"])
        self.assertNotEqual(b_null["block_id"], b_shift["block_id"])

    def test_09_hodges_lehmann_walsh_pseudomedian_mathematical_and_domain_guards(
        self,
    ) -> None:
        """Verify Hodges-Lehmann Walsh pseudomedian hand-calculated fixtures, sign/translation/scale equivariance, extreme-finite overflow guards, and rank-carrier rejection (Task 5213 / 5238)."""
        contract = stats_contract()
        self.assertEqual(
            contract["kernel_implementation_status"],
            {
                "panel_admission_and_replay": "implemented",
                "completion_ledger": "implemented",
                "full_denominator_ordinal_ranks": "implemented",
                "hodges_lehmann_walsh_pseudomedian": "implemented",
                "holm_bonferroni_explicit_family_adjustment": "implemented",
                "wilcoxon_and_friedman_ordinal_tests": "implemented",
                "tier_stratified_clustered_bca_bootstrap": "implemented",
                "natural_cubic_spline_basis": "implemented",
                "spline_regression_model_and_live_inferential_synthesis": "pending",
                "implemented_numerical_inferential_kernels": list(
                    IMPLEMENTED_NUMERICAL_INFERENTIAL_KERNELS
                ),
                "pending_numerical_inferential_kernels": list(
                    PENDING_NUMERICAL_INFERENTIAL_KERNELS
                ),
                "any_numerical_kernels_implemented": True,
                "all_numerical_kernels_complete": False,
                "kernel_completion_implies_scientific_readiness": False,
            },
        )

        # 1. Hand-calculated [1, 2, 9] -> Walsh averages [1.0, 1.5, 2.0, 5.0, 5.5, 9.0] -> median 3.5; negative [-1, -2, -9] -> -3.5.
        hl_pos = hodges_lehmann_pseudomedian(
            [1, 2, 9],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertEqual(hl_pos["registration_status"], REGISTRATION_STATUS)
        for flag in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "live_inference_authorized",
            "is_ordinal_rank_domain",
            "sample_truncated",
        ):
            self.assertIs(hl_pos[flag], False)
        self.assertIsNone(hl_pos["selected_identifier"])
        self.assertIs(hl_pos["includes_diagonal_i_equal_j"], True)
        self.assertIs(hl_pos["ordinal_rank_carrier_rejected"], True)
        self.assertEqual(hl_pos["sample_size"], 3)
        self.assertEqual(hl_pos["walsh_pair_count"], 6)
        self.assertEqual(hl_pos["pseudomedian"], 3.5)
        self.assertEqual(hl_pos["min_walsh_average"], 1.0)
        self.assertEqual(hl_pos["max_walsh_average"], 9.0)

        hl_neg = hodges_lehmann_pseudomedian(
            [-1, -2, -9],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertEqual(hl_neg["pseudomedian"], -3.5)
        self.assertEqual(hl_neg["min_walsh_average"], -9.0)
        self.assertEqual(hl_neg["max_walsh_average"], -1.0)

        # 2. Physical Delta R_free scale and candidate - reference paired subtraction:
        cand_rfree = [-0.0120, -0.0080, -0.0010]
        ref_rfree = [-0.0130, -0.0100, -0.0100]  # diffs = [0.0010, 0.0020, 0.0090] -> HL = 0.0035
        hl_paired = hodges_lehmann_pseudomedian(
            cand_rfree,
            reference_values=ref_rfree,
            domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
        )
        self.assertAlmostEqual(hl_paired["pseudomedian"], 0.0035, places=15)

        # Explicit numerical carrier dict:
        hl_carrier = hodges_lehmann_pseudomedian(
            {
                "domain": NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
                "values": [-0.0090, -0.0020, -0.0010],
            },
            domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
        )
        self.assertAlmostEqual(hl_carrier["pseudomedian"], -0.0035, places=15)

        # 3. Odd vs even Walsh counts and 8-element symmetric vector [-7, -5, -3, -1, 1, 3, 5, 7]:
        self.assertEqual(
            hodges_lehmann_pseudomedian(
                [-0.0042],
                domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
            )["pseudomedian"],
            -0.0042,
        )
        self.assertEqual(
            hodges_lehmann_pseudomedian(
                [1.0, 5.0],
                domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            )["pseudomedian"],
            3.0,
        )
        eight_vec = [-7.0, -5.0, -3.0, -1.0, 1.0, 3.0, 5.0, 7.0]
        hl_eight = hodges_lehmann_pseudomedian(
            eight_vec,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertEqual(hl_eight["sample_size"], 8)
        self.assertEqual(hl_eight["walsh_pair_count"], 36)
        self.assertEqual(hl_eight["pseudomedian"], 0.0)
        delete_one_hls = [
            hodges_lehmann_pseudomedian(
                eight_vec[:i] + eight_vec[i + 1 :],
                domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            )["pseudomedian"]
            for i in range(len(eight_vec))
        ]
        self.assertEqual(
            delete_one_hls,
            [1.0, 1.0, 0.5, 0.0, 0.0, -0.5, -1.0, -1.0],
        )

        # 4. Sign, translation, and permutation invariance on physical-scale vector:
        phys_vec = [-0.0085, -0.0040, 0.0015, 0.0030, -0.0020]
        base_hl = hodges_lehmann_pseudomedian(
            phys_vec,
            domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
        )["pseudomedian"]
        neg_hl = hodges_lehmann_pseudomedian(
            [-v for v in phys_vec],
            domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
        )["pseudomedian"]
        self.assertAlmostEqual(neg_hl, -base_hl, places=15)
        for shift in (-0.0125, 0.0, 0.0075, 10.5):
            shifted_hl = hodges_lehmann_pseudomedian(
                [v + shift for v in phys_vec],
                domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            )["pseudomedian"]
            self.assertAlmostEqual(shifted_hl, base_hl + shift, places=14)
        for seed in (3, 19, 88):
            rng = random.Random(seed)
            perm = list(phys_vec)
            rng.shuffle(perm)
            perm_hl = hodges_lehmann_pseudomedian(
                perm,
                domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
            )["pseudomedian"]
            self.assertAlmostEqual(perm_hl, base_hl, places=15)

        # 5. Extreme-finite fixture within safe Walsh addition bound vs. intermediate Walsh overflow rejection:
        hl_extreme_safe = hodges_lehmann_pseudomedian(
            [1e300, 2e300, 9e300],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertTrue(math.isfinite(hl_extreme_safe["pseudomedian"]))
        self.assertAlmostEqual(
            hl_extreme_safe["pseudomedian"] / 1e300, 3.5, places=12
        )

        for overflow_inputs in (
            [1e308, 1e308],
            [-1e308, -1e308],
            [sys.float_info.max, sys.float_info.max],
            [1e308, -1e308, 1e308],
        ):
            with self.subTest(overflow_inputs=overflow_inputs):
                with self.assertRaisesRegex(
                    ValueError,
                    r"exceeds safe binary64 Walsh addition bound|overflowed binary64",
                ):
                    hodges_lehmann_pseudomedian(
                        overflow_inputs,
                        domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                    )

        with self.assertRaisesRegex(ValueError, r"overflowed binary64"):
            hodges_lehmann_pseudomedian(
                [1e308],
                reference_values=[-1e308],
                domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            )

        # 6. Reject ordinal rank-domain carriers and invalid domains / types / sizes:
        base_schedule, base_observations = _make_base_four_tier_fixture()
        valid_panel = validate_scheduled_panel(base_schedule, base_observations)
        rank_receipt = rank_scheduled_arms(
            valid_panel,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        for bad_carrier in (
            rank_receipt,
            rank_receipt["blocks"][0],
            {"domain": "ordinal_rank", "values": [1.0, 2.0, 3.0]},
            {"schema": STAGE4_ORDINAL_RANK_RECEIPT_SCHEMA, "values": [1.0, 2.0]},
            {"ordinal_rank": 1.0, "values": [1.0, 2.0]},
            [{"ordinal_rank": 1.0}, {"ordinal_rank": 2.0}],
        ):
            with self.subTest(bad_carrier_type=type(bad_carrier).__name__):
                with self.assertRaisesRegex(
                    ValueError,
                    r"ordinal|rank|scalar",
                ):
                    hodges_lehmann_pseudomedian(
                        bad_carrier,  # type: ignore[arg-type]
                        domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
                    )

        for bad_domain in (
            "",
            "ordinal",
            "ordinal_rank",
            "rank",
            STAGE4_ORDINAL_RANK_RECEIPT_SCHEMA,
            "default",
            "auto",
            None,
        ):
            with self.subTest(bad_domain=bad_domain):
                with self.assertRaises(ValueError):
                    hodges_lehmann_pseudomedian(
                        [1.0, 2.0, 9.0],
                        domain=bad_domain,  # type: ignore[arg-type]
                    )

        for bad_seq in (
            [],
            [True, 1.0],
            [1.0, False],
            [float("nan"), 1.0],
            [float("inf"), 1.0],
            [float("-inf"), 1.0],
            "not_a_numeric_sequence",
        ):
            with self.subTest(bad_seq=bad_seq):
                with self.assertRaises(ValueError):
                    hodges_lehmann_pseudomedian(
                        bad_seq,  # type: ignore[arg-type]
                        domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
                    )

        with self.assertRaisesRegex(ValueError, r"equal length"):
            hodges_lehmann_pseudomedian(
                [1.0, 2.0],
                reference_values=[1.0],
                domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
            )

        with self.assertRaisesRegex(
            ValueError, r"exceeds max_sample_size=4.*refusing to truncate"
        ):
            hodges_lehmann_pseudomedian(
                [1.0, 2.0, 3.0, 4.0, 5.0],
                domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                max_sample_size=4,
            )

    def test_10_holm_bonferroni_explicit_family_adjustment_mathematical_and_input_guards(
        self,
    ) -> None:
        """Verify Holm-Bonferroni step-down fixture [0.04, 0.01, 0.03, 0.002] -> [0.06, 0.03, 0.06, 0.008], tied p-values, and family/range guards (Task 5213)."""
        declared_ids = [
            "gate_a_1a_vs_3b_plus_readyset",
            "gate_a_1a_vs_3b_refine_only",
            "gate_a_1b_vs_3b_plus_readyset",
            "gate_a_1b_vs_3b_refine_only",
        ]
        raw_p_map = {
            "gate_a_1a_vs_3b_plus_readyset": 0.04,
            "gate_a_1a_vs_3b_refine_only": 0.01,
            "gate_a_1b_vs_3b_plus_readyset": 0.03,
            "gate_a_1b_vs_3b_refine_only": 0.002,
        }

        holm_005 = holm_bonferroni_adjustment(
            family_id="synthetic_gate_a_primary_family_v1",
            declared_member_ids=declared_ids,
            raw_p_values=raw_p_map,
            alpha=U08_ALPHA_TWO_SIDED,
        )
        self.assertEqual(holm_005["registration_status"], REGISTRATION_STATUS)
        for flag in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "live_inference_authorized",
            "live_multiplicity_family_selected",
        ):
            self.assertIs(holm_005[flag], False)
        self.assertIsNone(holm_005["selected_identifier"])
        self.assertIs(
            holm_005["family_membership_is_explicit_synthetic_config"], True
        )
        self.assertEqual(holm_005["alpha"], 0.05)
        self.assertEqual(
            holm_005["hypothesis_side"], HOLM_HYPOTHESIS_SIDE_TWO_SIDED
        )
        self.assertEqual(holm_005["family_size"], 4)
        self.assertEqual(holm_005["declared_member_ids"], declared_ids)

        expected_adj = [0.06, 0.03, 0.06, 0.008]
        for actual_p, exp_p in zip(
            holm_005["adjusted_p_values_in_declared_order"], expected_adj
        ):
            self.assertAlmostEqual(actual_p, exp_p, places=15)
        self.assertEqual(
            [e["member_id"] for e in holm_005["sorted_entries"]],
            [
                "gate_a_1b_vs_3b_refine_only",
                "gate_a_1a_vs_3b_refine_only",
                "gate_a_1b_vs_3b_plus_readyset",
                "gate_a_1a_vs_3b_plus_readyset",
            ],
        )
        self.assertEqual(
            [e["holm_multiplier"] for e in holm_005["sorted_entries"]],
            [4, 3, 2, 1],
        )
        self.assertEqual(
            holm_005["rejected_member_ids"],
            [
                "gate_a_1a_vs_3b_refine_only",
                "gate_a_1b_vs_3b_refine_only",
            ],
        )

        # At alpha = 0.025 (one-sided NI), only the 0.008 adjusted p-value is <= 0.025:
        holm_0025 = holm_bonferroni_adjustment(
            family_id="synthetic_gate_a_primary_family_v1",
            declared_member_ids=declared_ids,
            raw_p_values=raw_p_map,
            alpha=U08_ALPHA_ONE_SIDED_NI,
            hypothesis_side=HOLM_HYPOTHESIS_SIDE_ONE_SIDED_NI,
        )
        self.assertEqual(holm_0025["alpha"], 0.025)
        self.assertEqual(
            holm_0025["rejected_member_ids"],
            ["gate_a_1b_vs_3b_refine_only"],
        )

        # Shuffled sequence of {'member_id', 'raw_p_value'} mappings yields byte-identical receipt:
        seq_records = [
            {"member_id": mid, "raw_p_value": raw_p_map[mid]}
            for mid in reversed(declared_ids)
        ]
        holm_from_seq = holm_bonferroni_adjustment(
            family_id="synthetic_gate_a_primary_family_v1",
            declared_member_ids=declared_ids,
            raw_p_values=seq_records,
            alpha=U08_ALPHA_TWO_SIDED,
        )
        self.assertEqual(
            canonical_json_bytes(holm_from_seq),
            canonical_json_bytes(holm_005),
        )

        # Tied raw p-values receive identical adjusted p-values and rejection decisions:
        tied_holm = holm_bonferroni_adjustment(
            family_id="tied_p_family_v1",
            declared_member_ids=["M1", "M2", "M3"],
            raw_p_values={"M1": 0.015, "M2": 0.015, "M3": 0.015},
            alpha=U08_ALPHA_TWO_SIDED,
        )
        for adj_p in tied_holm["adjusted_p_values_in_declared_order"]:
            self.assertAlmostEqual(adj_p, 0.045, places=15)
        self.assertEqual(tied_holm["rejected_member_ids"], ["M1", "M2", "M3"])

        # Step-down stopping enforcement when a later unclamped product is <= alpha after an earlier failure:
        step_stop_holm = holm_bonferroni_adjustment(
            family_id="step_stop_family_v1",
            declared_member_ids=["A", "B", "C"],
            raw_p_values={"A": 0.005, "B": 0.030, "C": 0.031},
            alpha=U08_ALPHA_TWO_SIDED,
        )
        self.assertAlmostEqual(
            step_stop_holm["adjusted_p_values_by_member_id"]["A"],
            0.015,
            places=15,
        )
        self.assertAlmostEqual(
            step_stop_holm["adjusted_p_values_by_member_id"]["B"],
            0.060,
            places=15,
        )
        self.assertAlmostEqual(
            step_stop_holm["adjusted_p_values_by_member_id"]["C"],
            0.060,
            places=15,
        )
        self.assertEqual(step_stop_holm["rejected_member_ids"], ["A"])

        # Clamping at 1.0 and exact 0.0 boundary:
        clamp_holm = holm_bonferroni_adjustment(
            family_id="clamp_family_v1",
            declared_member_ids=["Z0", "Z1", "Z2"],
            raw_p_values={"Z0": 0.0, "Z1": 0.60, "Z2": 1.0},
            alpha=U08_ALPHA_TWO_SIDED,
        )
        self.assertEqual(
            clamp_holm["adjusted_p_values_in_declared_order"],
            [0.0, 1.0, 1.0],
        )
        self.assertEqual(
            clamp_holm["decision_comparison_rule"],
            HOLM_DECISION_COMPARISON_RULE,
        )
        self.assertIs(
            clamp_holm["alpha_threshold_at_step_is_informational_only"],
            True,
        )
        self.assertEqual(
            clamp_holm["first_non_rejected_step_index_1based"],
            2,
        )

        # #1693 boundary suite: family size m=11 at alpha in (0.05, 0.025) where
        # p = alpha / 11 has 11.0 * (alpha / 11) > alpha in binary64 while p <= alpha / 11:
        fam11_ids = [f"F{idx:02d}" for idx in range(1, 12)]
        for test_alpha, test_side in (
            (U08_ALPHA_TWO_SIDED, HOLM_HYPOTHESIS_SIDE_TWO_SIDED),
            (U08_ALPHA_ONE_SIDED_NI, HOLM_HYPOTHESIS_SIDE_ONE_SIDED_NI),
        ):
            p_boundary = float(test_alpha) / 11.0
            p_below = math.nextafter(p_boundary, 0.0)
            p_above = math.nextafter(p_boundary, 1.0)
            self.assertGreater(11.0 * p_boundary, test_alpha)
            self.assertLessEqual(11.0 * p_below, test_alpha)
            self.assertGreater(11.0 * p_above, test_alpha)

            # (a) First p = alpha / 11 with rest 1.0:
            p_first_boundary = {
                mid: (p_boundary if idx == 0 else 1.0)
                for idx, mid in enumerate(fam11_ids)
            }
            res_first_boundary = holm_bonferroni_adjustment(
                family_id="fam11_first_boundary_v1",
                declared_member_ids=fam11_ids,
                raw_p_values=p_first_boundary,
                alpha=test_alpha,
                hypothesis_side=test_side,
            )
            self.assertEqual(res_first_boundary["rejected_member_ids"], [])
            self.assertEqual(res_first_boundary["rejected_count"], 0)
            self.assertEqual(
                res_first_boundary["first_non_rejected_step_index_1based"], 1
            )
            self.assertEqual(
                res_first_boundary["sorted_entries"][0]["adjusted_p_value"],
                min(1.0, 11.0 * p_boundary),
            )
            for entry in res_first_boundary["sorted_entries"]:
                self.assertEqual(
                    entry["reject_null"],
                    entry["adjusted_p_value"] <= test_alpha,
                )

            # (b) All 11 equal to p = alpha / 11:
            p_all_boundary = {mid: p_boundary for mid in fam11_ids}
            res_all_boundary = holm_bonferroni_adjustment(
                family_id="fam11_all_boundary_v1",
                declared_member_ids=fam11_ids,
                raw_p_values=p_all_boundary,
                alpha=test_alpha,
                hypothesis_side=test_side,
            )
            self.assertEqual(res_all_boundary["rejected_member_ids"], [])
            self.assertEqual(res_all_boundary["rejected_count"], 0)
            self.assertEqual(
                res_all_boundary["first_non_rejected_step_index_1based"], 1
            )
            for entry in res_all_boundary["sorted_entries"]:
                self.assertEqual(
                    entry["adjusted_p_value"], min(1.0, 11.0 * p_boundary)
                )
                self.assertIs(entry["reject_null"], False)

            # (c) Lower nextafter neighbor: first p_below with rest 1.0, and all 11 equal to p_below:
            p_first_below = {
                mid: (p_below if idx == 0 else 1.0)
                for idx, mid in enumerate(fam11_ids)
            }
            res_first_below = holm_bonferroni_adjustment(
                family_id="fam11_first_below_v1",
                declared_member_ids=fam11_ids,
                raw_p_values=p_first_below,
                alpha=test_alpha,
                hypothesis_side=test_side,
            )
            self.assertEqual(res_first_below["rejected_member_ids"], ["F01"])
            self.assertEqual(res_first_below["rejected_count"], 1)
            self.assertEqual(
                res_first_below["first_non_rejected_step_index_1based"], 2
            )
            for entry in res_first_below["sorted_entries"]:
                self.assertEqual(
                    entry["reject_null"],
                    entry["adjusted_p_value"] <= test_alpha,
                )

            p_all_below = {mid: p_below for mid in fam11_ids}
            res_all_below = holm_bonferroni_adjustment(
                family_id="fam11_all_below_v1",
                declared_member_ids=fam11_ids,
                raw_p_values=p_all_below,
                alpha=test_alpha,
                hypothesis_side=test_side,
            )
            self.assertEqual(res_all_below["rejected_member_ids"], fam11_ids)
            self.assertEqual(res_all_below["rejected_count"], 11)
            self.assertIsNone(
                res_all_below["first_non_rejected_step_index_1based"]
            )
            for entry in res_all_below["sorted_entries"]:
                self.assertEqual(
                    entry["adjusted_p_value"], min(1.0, 11.0 * p_below)
                )
                self.assertIs(entry["reject_null"], True)

            # (d) Upper nextafter neighbor: first p_above with rest 1.0, and all 11 equal to p_above:
            p_first_above = {
                mid: (p_above if idx == 0 else 1.0)
                for idx, mid in enumerate(fam11_ids)
            }
            res_first_above = holm_bonferroni_adjustment(
                family_id="fam11_first_above_v1",
                declared_member_ids=fam11_ids,
                raw_p_values=p_first_above,
                alpha=test_alpha,
                hypothesis_side=test_side,
            )
            self.assertEqual(res_first_above["rejected_member_ids"], [])
            self.assertEqual(
                res_first_above["first_non_rejected_step_index_1based"], 1
            )

            p_all_above = {mid: p_above for mid in fam11_ids}
            res_all_above = holm_bonferroni_adjustment(
                family_id="fam11_all_above_v1",
                declared_member_ids=fam11_ids,
                raw_p_values=p_all_above,
                alpha=test_alpha,
                hypothesis_side=test_side,
            )
            self.assertEqual(res_all_above["rejected_member_ids"], [])
            self.assertEqual(
                res_all_above["first_non_rejected_step_index_1based"], 1
            )

            # (e) Permutations and partial ties across p_below, p_boundary, and p_above:
            # First tie-group starts at p_boundary (5 members at p_boundary, 6 at p_above):
            tied_boundary_then_above = {
                mid: (p_boundary if idx < 5 else p_above)
                for idx, mid in enumerate(fam11_ids)
            }
            res_tied_boundary = holm_bonferroni_adjustment(
                family_id="fam11_tied_boundary_v1",
                declared_member_ids=fam11_ids,
                raw_p_values=tied_boundary_then_above,
                alpha=test_alpha,
                hypothesis_side=test_side,
            )
            self.assertEqual(res_tied_boundary["rejected_member_ids"], [])
            for entry in res_tied_boundary["sorted_entries"]:
                self.assertEqual(
                    entry["reject_null"],
                    entry["adjusted_p_value"] <= test_alpha,
                )

            # Mixed ties with 2 members at p_below (F05, F09), 3 at p_boundary (F02, F07, F11), and 6 at 1.0:
            mixed_p_map: dict[str, float] = {}
            for mid in fam11_ids:
                if mid in ("F05", "F09"):
                    mixed_p_map[mid] = p_below
                elif mid in ("F02", "F07", "F11"):
                    mixed_p_map[mid] = p_boundary
                else:
                    mixed_p_map[mid] = 1.0
            res_mixed_base = holm_bonferroni_adjustment(
                family_id="fam11_mixed_ties_v1",
                declared_member_ids=fam11_ids,
                raw_p_values=mixed_p_map,
                alpha=test_alpha,
                hypothesis_side=test_side,
            )
            # At steps 1..2 (multiplier 11, 10), p_below * 11 <= alpha;
            # at steps 3..5 (multiplier 9, 8, 7), p_boundary * 9 <= alpha;
            # at step 6 (multiplier 6), 1.0 * 6 -> clamped 1.0 > alpha:
            self.assertEqual(
                res_mixed_base["rejected_member_ids"],
                ["F02", "F05", "F07", "F09", "F11"],
            )
            self.assertEqual(
                res_mixed_base["first_non_rejected_step_index_1based"], 6
            )
            for seed in (11, 29, 73):
                rng = random.Random(seed)
                perm_records = [
                    {"member_id": mid, "raw_p_value": mixed_p_map[mid]}
                    for mid in fam11_ids
                ]
                rng.shuffle(perm_records)
                res_mixed_perm = holm_bonferroni_adjustment(
                    family_id="fam11_mixed_ties_v1",
                    declared_member_ids=fam11_ids,
                    raw_p_values=perm_records,
                    alpha=test_alpha,
                    hypothesis_side=test_side,
                )
                self.assertEqual(
                    canonical_json_bytes(res_mixed_perm),
                    canonical_json_bytes(res_mixed_base),
                )

        # Negative controls: missing/duplicate/undeclared members, out-of-range/bool/non-finite p-values, bad alpha/side:
        with self.assertRaisesRegex(ValueError, r"missing=\['C4'\]"):
            holm_bonferroni_adjustment(
                family_id="fam_v1",
                declared_member_ids=["C1", "C2", "C3", "C4"],
                raw_p_values={"C1": 0.01, "C2": 0.02, "C3": 0.03},
            )

        with self.assertRaisesRegex(ValueError, r"undeclared_extra=\['C5'\]"):
            holm_bonferroni_adjustment(
                family_id="fam_v1",
                declared_member_ids=["C1", "C2"],
                raw_p_values={"C1": 0.01, "C2": 0.02, "C5": 0.03},
            )

        with self.assertRaisesRegex(ValueError, r"duplicate or case-aliased"):
            holm_bonferroni_adjustment(
                family_id="fam_v1",
                declared_member_ids=["C1", "c1"],
                raw_p_values={"C1": 0.01, "c1": 0.02},
            )

        with self.assertRaisesRegex(ValueError, r"duplicates or case-aliases"):
            holm_bonferroni_adjustment(
                family_id="fam_v1",
                declared_member_ids=["C1", "C2"],
                raw_p_values=[
                    {"member_id": "C1", "raw_p_value": 0.01},
                    {"member_id": "C1", "raw_p_value": 0.02},
                ],
            )

        for bad_p in (
            -1e-9,
            -0.5,
            1.000001,
            2.0,
            True,
            False,
            None,
            float("nan"),
            float("inf"),
            float("-inf"),
        ):
            with self.subTest(bad_p=bad_p):
                with self.assertRaises(ValueError):
                    holm_bonferroni_adjustment(
                        family_id="fam_v1",
                        declared_member_ids=["C1", "C2"],
                        raw_p_values={"C1": bad_p, "C2": 0.02},  # type: ignore[dict-item]
                    )

        for bad_alpha in (0.01, 0.10, 0.0, -0.05, True, float("nan")):
            with self.subTest(bad_alpha=bad_alpha):
                with self.assertRaises(ValueError):
                    holm_bonferroni_adjustment(
                        family_id="fam_v1",
                        declared_member_ids=["C1", "C2"],
                        raw_p_values={"C1": 0.01, "C2": 0.02},
                        alpha=bad_alpha,  # type: ignore[arg-type]
                    )

        with self.assertRaisesRegex(ValueError, r"does not match alpha"):
            holm_bonferroni_adjustment(
                family_id="fam_v1",
                declared_member_ids=["C1", "C2"],
                raw_p_values={"C1": 0.01, "C2": 0.02},
                alpha=U08_ALPHA_TWO_SIDED,
                hypothesis_side=HOLM_HYPOTHESIS_SIDE_ONE_SIDED_NI,
            )

        # #1695 reserved governance member-ID namespace policy:
        # 1. Verify receipt stamps member_id_namespace_policy and reserved_governance_member_ids:
        self.assertEqual(
            holm_005["member_id_namespace_policy"],
            HOLM_MEMBER_ID_NAMESPACE_POLICY,
        )
        self.assertEqual(
            holm_005["reserved_governance_member_ids"],
            list(HOLM_RESERVED_GOVERNANCE_MEMBER_IDS),
        )

        # 2. Every reserved governance field across all 3 categories (registration_status,
        # false_governance_status_flags, null_selection_identifier_fields) and case variants
        # is rejected early with the documented reserved-identifier error identically in
        # both mapping and sequence forms (whether declared or supplied as undeclared extra):
        case_variants = (
            "Execution_Authorized",
            "EXECUTION_AUTHORIZED",
            "Selected_Identifier",
            "SELECTED_IDENTIFIER",
            "Outcomes_Included",
            "OUTCOMES_INCLUDED",
            "Registration_Status",
            "REGISTRATION_STATUS",
            "Development_Frozen",
            "Selected_Provider",
            "Selected_Model",
        )
        for reserved_mid in (*HOLM_RESERVED_GOVERNANCE_MEMBER_IDS, *case_variants):
            with self.subTest(reserved_mid=reserved_mid):
                # Singleton declared + mapping form:
                with self.assertRaisesRegex(
                    ValueError,
                    r"cannot use reserved governance/readiness field name",
                ) as ctx_map_decl:
                    holm_bonferroni_adjustment(
                        family_id="fam_reserved_v1",
                        declared_member_ids=[reserved_mid],
                        raw_p_values={reserved_mid: 0.01},
                    )
                # Singleton declared + sequence form:
                with self.assertRaisesRegex(
                    ValueError,
                    r"cannot use reserved governance/readiness field name",
                ) as ctx_seq_decl:
                    holm_bonferroni_adjustment(
                        family_id="fam_reserved_v1",
                        declared_member_ids=[reserved_mid],
                        raw_p_values=[
                            {"member_id": reserved_mid, "raw_p_value": 0.01}
                        ],
                    )
                self.assertEqual(
                    str(ctx_map_decl.exception),
                    str(ctx_seq_decl.exception),
                )

                # Valid declared_member_ids=["C1"] + undeclared reserved member_id in mapping form:
                with self.assertRaisesRegex(
                    ValueError,
                    r"cannot use reserved governance/readiness field name",
                ):
                    holm_bonferroni_adjustment(
                        family_id="fam_reserved_v1",
                        declared_member_ids=["C1"],
                        raw_p_values={"C1": 0.01, reserved_mid: 0.02},
                    )
                # Valid declared_member_ids=["C1"] + undeclared reserved member_id in sequence form:
                with self.assertRaisesRegex(
                    ValueError,
                    r"cannot use reserved governance/readiness field name",
                ):
                    holm_bonferroni_adjustment(
                        family_id="fam_reserved_v1",
                        declared_member_ids=["C1"],
                        raw_p_values=[
                            {"member_id": "C1", "raw_p_value": 0.01},
                            {"member_id": reserved_mid, "raw_p_value": 0.02},
                        ],
                    )

        # 3. Nearby ordinary names (prefixes/suffixes around governance tokens) remain allowed
        # in both mapping and sequence forms and preserve caller-supplied keys:
        nearby_ordinary_ids = [
            "execution_authorized_contrast",
            "contrast_execution_authorized",
            "selected_identifier_v1",
            "outcomes_included_gate_a",
            "registration_status_check",
            "development_frozen_arm1a",
            "selected_provider_arm",
            "selected_model_ref",
        ]
        nearby_p_map = {
            mid: 0.002 * (idx + 1)
            for idx, mid in enumerate(nearby_ordinary_ids)
        }
        nearby_res_map = holm_bonferroni_adjustment(
            family_id="nearby_ordinary_names_v1",
            declared_member_ids=nearby_ordinary_ids,
            raw_p_values=nearby_p_map,
            alpha=U08_ALPHA_TWO_SIDED,
        )
        nearby_res_seq = holm_bonferroni_adjustment(
            family_id="nearby_ordinary_names_v1",
            declared_member_ids=nearby_ordinary_ids,
            raw_p_values=[
                {"member_id": mid, "raw_p_value": nearby_p_map[mid]}
                for mid in nearby_ordinary_ids
            ],
            alpha=U08_ALPHA_TWO_SIDED,
        )
        self.assertEqual(
            canonical_json_bytes(nearby_res_map),
            canonical_json_bytes(nearby_res_seq),
        )
        self.assertEqual(
            list(nearby_res_map["by_member_id"].keys()),
            nearby_ordinary_ids,
        )
        self.assertEqual(
            list(nearby_res_map["adjusted_p_values_by_member_id"].keys()),
            nearby_ordinary_ids,
        )

        # 4. Genuine nested/extra readiness and provider forgery attempts remain rejected
        # by the generic recursive governance guard:
        for forged_map in (
            {"C1": 0.01, "execution_authorized": True},
            {"C1": 0.01, "outcomes_included": True},
            {"C1": 0.01, "held_out_enrolled": True},
            {"C1": 0.01, "frozen_result_free": True},
            {"C1": 0.01, "development_frozen": True},
            {"C1": 0.01, "selected_identifier": "cand_01"},
            {"C1": 0.01, "selected_provider": "openai"},
            {"C1": 0.01, "selected_model": "gpt-5"},
            {"C1": 0.01, "registration_status": "frozen_result_free"},
            {"C1": {"raw_p_value": 0.01, "execution_authorized": True}},
            {"C1": {"raw_p_value": 0.01, "selected_provider": "anthropic"}},
        ):
            with self.subTest(forged_map=forged_map):
                with self.assertRaisesRegex(
                    ValueError,
                    r"cannot assert|cannot set",
                ):
                    holm_bonferroni_adjustment(
                        family_id="fam_forged_v1",
                        declared_member_ids=["C1"],
                        raw_p_values=forged_map,  # type: ignore[arg-type]
                    )

        for forged_seq in (
            [
                {
                    "member_id": "C1",
                    "raw_p_value": 0.01,
                    "execution_authorized": True,
                }
            ],
            [
                {
                    "member_id": "C1",
                    "raw_p_value": 0.01,
                    "selected_provider": "openai",
                }
            ],
            [
                {
                    "member_id": "C1",
                    "raw_p_value": 0.01,
                    "registration_status": "frozen_result_free",
                }
            ],
            [
                {
                    "member_id": "C1",
                    "raw_p_value": {
                        "value": 0.01,
                        "held_out_enrolled": True,
                    },
                }
            ],
        ):
            with self.subTest(forged_seq=forged_seq):
                with self.assertRaisesRegex(
                    ValueError,
                    r"cannot assert|cannot set",
                ):
                    holm_bonferroni_adjustment(
                        family_id="fam_forged_v1",
                        declared_member_ids=["C1"],
                        raw_p_values=forged_seq,  # type: ignore[arg-type]
                    )

    def test_11_wilcoxon_signed_rank_full_denominator_mathematical_and_panel_replay_guards(
        self,
    ) -> None:
        """Verify Wilcoxon zsplit exact DP fixtures ([-2,-1,0,-1,-1] and [-2,-1,0,-1,+1]), balanced p=1 vs all-zero unavailable, N=48 DP, and panel replay (Task 5214)."""
        # 1. Task 5183 fixture: [-2, -1, 0, -1, -1] -> statistic = 0.5, p = 0.125, N = 5:
        w_fix1 = wilcoxon_signed_rank_full_denominator(
            ordinal_rank_differences=[-2.0, -1.0, 0.0, -1.0, -1.0],
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertEqual(w_fix1["registration_status"], REGISTRATION_STATUS)
        for flag in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "live_inference_authorized",
            "assesses_physical_ni_or_equivalence_margins",
            "is_selected_live_calibration",
            "implies_cluster_aware_live_calibration_for_repeated_humans",
            "pending_imputed_as_failure",
            "pending_blocks_dropped",
        ):
            self.assertIs(w_fix1[flag], False)
        self.assertIsNone(w_fix1["selected_identifier"])
        self.assertEqual(w_fix1["domain"], ORDINAL_RANK_DOMAIN)
        self.assertIs(w_fix1["is_ordinal_rank_domain"], True)
        self.assertIs(w_fix1["available"], True)
        self.assertEqual(w_fix1["test_status"], "completed_available")
        self.assertEqual(w_fix1["sample_size_n"], 5)
        self.assertEqual(w_fix1["zero_difference_count"], 1)
        self.assertEqual(w_fix1["nonzero_difference_count"], 4)
        self.assertEqual(w_fix1["zsplit_zero_offset_c"], 0.5)
        self.assertEqual(w_fix1["nonzero_doubled_weights"], [10, 6, 6, 6])
        self.assertEqual(w_fix1["w_plus"], 0.5)
        self.assertEqual(w_fix1["w_minus"], 14.5)
        self.assertEqual(w_fix1["statistic"], 0.5)
        self.assertEqual(w_fix1["extreme_sign_count"], 2)
        self.assertEqual(w_fix1["total_sign_count"], 16)
        self.assertAlmostEqual(w_fix1["p_value"], 0.125, places=15)

        # 2. Report 5230 hand-oracle fixture: [-2, -1, 0, -1, +1] -> weights [10, 6, 6, 6],
        # C = 0.5, subset counts at 0,6,10,12,16,18,22,28 are 1,3,1,3,3,1,3,1; stat = 3.5, p = 0.5:
        w_fix2 = wilcoxon_signed_rank_full_denominator(
            ordinal_rank_differences=[-2.0, -1.0, 0.0, -1.0, 1.0],
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertIs(w_fix2["available"], True)
        self.assertEqual(w_fix2["zsplit_zero_offset_c"], 0.5)
        self.assertEqual(w_fix2["nonzero_doubled_weights"], [10, 6, 6, 6])
        self.assertEqual(
            w_fix2["subset_sum_counts"],
            {
                "0": 1,
                "6": 3,
                "10": 1,
                "12": 3,
                "16": 3,
                "18": 1,
                "22": 3,
                "28": 1,
            },
        )
        self.assertEqual(w_fix2["w_plus"], 3.5)
        self.assertEqual(w_fix2["w_minus"], 11.5)
        self.assertEqual(w_fix2["statistic"], 3.5)
        self.assertEqual(w_fix2["extreme_sign_count"], 8)
        self.assertEqual(w_fix2["total_sign_count"], 16)
        self.assertAlmostEqual(w_fix2["p_value"], 0.5, places=15)

        # Candidate/reference ordinal rank vectors produce identical result:
        w_pair = wilcoxon_signed_rank_full_denominator(
            candidate_ordinal_ranks=[1.0, 2.0, 3.0, 1.5, 3.5],
            reference_ordinal_ranks=[3.0, 3.0, 3.0, 2.5, 2.5],
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertEqual(w_pair["statistic"], 3.5)
        self.assertAlmostEqual(w_pair["p_value"], 0.5, places=15)

        # 3. Balanced signed-rank p=1.0 remains available vs all-zero difference vector unavailable:
        w_balanced = wilcoxon_signed_rank_full_denominator(
            ordinal_rank_differences=[-2.0, -1.0, 0.0, 1.0, 2.0],
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertIs(w_balanced["available"], True)
        self.assertEqual(w_balanced["test_status"], "completed_available")
        self.assertEqual(w_balanced["w_plus"], 7.5)
        self.assertEqual(w_balanced["w_minus"], 7.5)
        self.assertEqual(w_balanced["statistic"], 7.5)
        self.assertEqual(w_balanced["extreme_sign_count"], 16)
        self.assertEqual(w_balanced["total_sign_count"], 16)
        self.assertEqual(w_balanced["p_value"], 1.0)

        w_all_zero = wilcoxon_signed_rank_full_denominator(
            ordinal_rank_differences=[0.0, 0.0, 0.0, 0.0, 0.0],
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertIs(w_all_zero["available"], False)
        self.assertEqual(
            w_all_zero["test_status"], "unavailable_all_zero_rank_differences"
        )
        self.assertIsNone(w_all_zero["statistic"])
        self.assertIsNone(w_all_zero["p_value"])
        self.assertEqual(w_all_zero["zero_difference_count"], 5)
        self.assertEqual(w_all_zero["nonzero_difference_count"], 0)

        # 4. Bounded N=48 exact DP over doubled ranks (at most 2353 sum states, no 2^48 enumeration),
        # including the PRIMARY 5264 N=48 fixture (12 zeros + 36 negative differences -> stat=39.0, p=2^-35):
        diffs_48_stat39 = (
            [0.0] * 12 + [-1.0] * 12 + [-1.5] * 12 + [-2.0] * 12
        )
        w_48_stat39 = wilcoxon_signed_rank_full_denominator(
            ordinal_rank_differences=diffs_48_stat39,
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertIs(w_48_stat39["available"], True)
        self.assertEqual(w_48_stat39["sample_size_n"], 48)
        self.assertEqual(w_48_stat39["zero_difference_count"], 12)
        self.assertEqual(w_48_stat39["nonzero_difference_count"], 36)
        self.assertEqual(w_48_stat39["zsplit_zero_offset_c"], 39.0)
        self.assertEqual(w_48_stat39["statistic"], 39.0)
        self.assertEqual(w_48_stat39["extreme_sign_count"], 2)
        self.assertEqual(w_48_stat39["total_sign_count"], 1 << 36)
        self.assertEqual(w_48_stat39["p_value"], 2.0**-35)

        diffs_48 = [
            (-1.5 if idx % 3 != 0 else (0.0 if idx % 6 == 0 else 1.0))
            for idx in range(48)
        ]
        w_48 = wilcoxon_signed_rank_full_denominator(
            ordinal_rank_differences=diffs_48,
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertIs(w_48["available"], True)
        self.assertEqual(w_48["sample_size_n"], 48)
        self.assertEqual(w_48["zero_difference_count"], 8)
        self.assertEqual(w_48["nonzero_difference_count"], 40)
        self.assertEqual(w_48["total_sign_count"], 1 << 40)
        self.assertLessEqual(len(w_48["subset_sum_counts"]), 2353)
        self.assertTrue(0.0 < w_48["p_value"] <= 1.0)

        # 5. Bound scheduled-panel rank-receipt mode (Gate A available, Gate B pending unavailable, replay guard):
        schedule, observations = _make_base_four_tier_fixture()
        panel = validate_scheduled_panel(schedule, observations)
        rank_a = rank_scheduled_arms(
            panel,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        verified_rank_a = validate_ordinal_rank_receipt(rank_a, panel=panel)
        self.assertEqual(
            canonical_json_bytes(verified_rank_a),
            canonical_json_bytes(rank_a),
        )

        w_gate_a = wilcoxon_signed_rank_full_denominator(
            rank_a,
            panel=panel,
            candidate_arm_id="1a",
            reference_arm_id="3b-plus-readyset",
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertIs(w_gate_a["available"], True)
        self.assertEqual(
            w_gate_a["panel_receipt_sha256"], panel["panel_receipt_sha256"]
        )
        self.assertEqual(
            w_gate_a["rank_receipt_sha256"], rank_a["rank_receipt_sha256"]
        )
        self.assertEqual(w_gate_a["cluster_unit"], "target")
        # T001 all-failed -> d=0.0; T002 (1.0 - 3.0 = -2.0); T003 (1.0 - 3.0 = -2.0); T004 (1.0 - 3.0 = -2.0):
        self.assertEqual(
            w_gate_a["paired_ordinal_rank_differences"],
            [0.0, -2.0, -2.0, -2.0],
        )
        self.assertEqual(w_gate_a["statistic"], 0.5)
        self.assertAlmostEqual(w_gate_a["p_value"], 0.25, places=15)
        self.assertEqual(
            w_gate_a["bound_completion_ledger_sha256"],
            rank_a["bound_completion_ledger_sha256"],
        )
        self.assertEqual(
            w_gate_a["bound_completion_ledger"]["ledger_receipt_sha256"],
            w_gate_a["bound_completion_ledger_sha256"],
        )
        self.assertEqual(
            canonical_json_bytes(w_gate_a["bound_completion_ledger"]),
            canonical_json_bytes(rank_a["bound_completion_ledger"]),
        )
        self.assertEqual(
            canonical_json_bytes(w_gate_a["analysis_gate_subset_ledger"]),
            canonical_json_bytes(rank_a["analysis_gate_subset_ledger"]),
        )
        # Independent literal T1=0.0 and Arm 1a=0.75 completion rates/counts (#1691):
        w_full_t1 = w_gate_a["bound_completion_ledger"]["by_tier"]["T1"]
        self.assertEqual(w_full_t1["scheduled_count"], 6)
        self.assertEqual(w_full_t1["terminal_count"], 6)
        self.assertEqual(w_full_t1["completed_count"], 0)
        self.assertEqual(w_full_t1["failed_count"], 6)
        self.assertEqual(w_full_t1["pending_count"], 0)
        self.assertEqual(w_full_t1["completed_fraction_of_scheduled"], 0.0)
        self.assertEqual(w_full_t1["completed_fraction_of_terminal"], 0.0)
        w_full_1a = w_gate_a["bound_completion_ledger"]["by_arm"]["1a"]
        self.assertEqual(w_full_1a["scheduled_count"], 4)
        self.assertEqual(w_full_1a["terminal_count"], 4)
        self.assertEqual(w_full_1a["completed_count"], 3)
        self.assertEqual(w_full_1a["failed_count"], 1)
        self.assertEqual(w_full_1a["pending_count"], 0)
        self.assertEqual(w_full_1a["completed_fraction_of_scheduled"], 0.75)
        self.assertEqual(w_full_1a["completed_fraction_of_terminal"], 0.75)
        w_sub_a = w_gate_a["analysis_gate_subset_ledger"]
        self.assertEqual(
            w_sub_a["scope"],
            "analysis_gate_observation_subset_only_not_full_schedule_ledger",
        )
        self.assertEqual(w_sub_a["analysis_gate"], ANALYSIS_GATE_A_COMPUTATIONAL)
        self.assertEqual(
            w_sub_a["included_arm_ids"],
            ["1a", "1b", "3a", "3b-refine-only", "3b-plus-readyset"],
        )
        self.assertEqual(w_sub_a["excluded_arm_ids"], ["2"])
        self.assertEqual(w_sub_a["by_tier"]["T1"]["scheduled_count"], 5)
        self.assertEqual(w_sub_a["by_tier"]["T1"]["completed_count"], 0)
        self.assertEqual(w_sub_a["by_tier"]["T1"]["failed_count"], 5)
        self.assertEqual(
            w_sub_a["by_tier"]["T1"]["completed_fraction_of_scheduled"], 0.0
        )
        self.assertEqual(w_sub_a["by_arm"]["1a"]["scheduled_count"], 4)
        self.assertEqual(w_sub_a["by_arm"]["1a"]["completed_count"], 3)
        self.assertEqual(w_sub_a["by_arm"]["1a"]["failed_count"], 1)
        self.assertEqual(
            w_sub_a["by_arm"]["1a"]["completed_fraction_of_scheduled"], 0.75
        )
        # Detached deep-copy isolation: mutating returned nested ledgers does not mutate rank_a:
        w_copy_check = copy.deepcopy(w_gate_a)
        w_gate_a["bound_completion_ledger"]["by_tier"]["T1"][
            "completed_count"
        ] = 999
        w_gate_a["analysis_gate_subset_ledger"]["by_arm"]["1a"][
            "completed_count"
        ] = 999
        self.assertEqual(
            rank_a["bound_completion_ledger"]["by_tier"]["T1"][
                "completed_count"
            ],
            0,
        )
        self.assertEqual(
            rank_a["analysis_gate_subset_ledger"]["by_arm"]["1a"][
                "completed_count"
            ],
            3,
        )
        w_gate_a = w_copy_check

        rank_b_pending = rank_scheduled_arms(
            panel,
            analysis_gate=ANALYSIS_GATE_B_STAGED_HUMAN,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        w_gate_b_pending = wilcoxon_signed_rank_full_denominator(
            rank_b_pending,
            panel=panel,
            candidate_arm_id="1a",
            reference_arm_id="2",
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertIs(w_gate_b_pending["available"], False)
        self.assertEqual(
            w_gate_b_pending["test_status"],
            "unavailable_pending_human_session",
        )
        self.assertIs(w_gate_b_pending["pending_imputed_as_failure"], False)
        self.assertIs(w_gate_b_pending["pending_blocks_dropped"], False)
        self.assertIsNone(w_gate_b_pending["statistic"])
        self.assertIsNone(w_gate_b_pending["p_value"])
        self.assertEqual(
            w_gate_b_pending["bound_completion_ledger_sha256"],
            rank_b_pending["bound_completion_ledger_sha256"],
        )
        self.assertEqual(
            canonical_json_bytes(w_gate_b_pending["bound_completion_ledger"]),
            canonical_json_bytes(rank_b_pending["bound_completion_ledger"]),
        )
        self.assertEqual(
            canonical_json_bytes(
                w_gate_b_pending["analysis_gate_subset_ledger"]
            ),
            canonical_json_bytes(
                rank_b_pending["analysis_gate_subset_ledger"]
            ),
        )
        self.assertEqual(
            w_gate_b_pending["bound_completion_ledger"]["by_tier"]["T1"][
                "completed_fraction_of_scheduled"
            ],
            0.0,
        )
        self.assertEqual(
            w_gate_b_pending["bound_completion_ledger"]["by_arm"]["1a"][
                "completed_fraction_of_scheduled"
            ],
            0.75,
        )
        self.assertEqual(
            w_gate_b_pending["analysis_gate_subset_ledger"]["included_arm_ids"],
            ["1a", "1b", "2"],
        )
        self.assertEqual(
            w_gate_b_pending["analysis_gate_subset_ledger"]["by_tier"]["T1"][
                "scheduled_count"
            ],
            3,
        )
        self.assertEqual(
            w_gate_b_pending["analysis_gate_subset_ledger"]["by_tier"]["T1"][
                "completed_fraction_of_scheduled"
            ],
            0.0,
        )
        self.assertEqual(
            w_gate_b_pending["analysis_gate_subset_ledger"]["by_arm"]["1a"][
                "completed_fraction_of_scheduled"
            ],
            0.75,
        )

        # All-failure bound panel (degenerate all-zero rank differences) also retains both ledgers:
        w_all_fail_obs = []
        for obs in observations:
            row = copy.deepcopy(obs)
            row["scheduled_disposition"] = SCHEDULED_ACTIVE_DISPOSITION
            row["status_code"] = U08_FAILURE_STATUS_CODES[0]
            row["delta_r_free"] = None
            w_all_fail_obs.append(row)
        w_all_fail_sched = copy.deepcopy(schedule)
        for cell in w_all_fail_sched["scheduled_cells"]:
            cell["scheduled_disposition"] = SCHEDULED_ACTIVE_DISPOSITION
        w_all_fail_panel = validate_scheduled_panel(
            w_all_fail_sched, w_all_fail_obs
        )
        w_all_fail_rank_a = rank_scheduled_arms(
            w_all_fail_panel,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        w_all_fail_res = wilcoxon_signed_rank_full_denominator(
            w_all_fail_rank_a,
            panel=w_all_fail_panel,
            candidate_arm_id="1a",
            reference_arm_id="3b-plus-readyset",
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertIs(w_all_fail_res["available"], False)
        self.assertEqual(
            w_all_fail_res["test_status"],
            "unavailable_all_zero_rank_differences",
        )
        self.assertEqual(
            w_all_fail_res["paired_ordinal_rank_differences"],
            [0.0, 0.0, 0.0, 0.0],
        )
        self.assertEqual(
            w_all_fail_res["bound_completion_ledger_sha256"],
            w_all_fail_rank_a["bound_completion_ledger_sha256"],
        )
        self.assertEqual(
            canonical_json_bytes(w_all_fail_res["bound_completion_ledger"]),
            canonical_json_bytes(w_all_fail_rank_a["bound_completion_ledger"]),
        )
        self.assertEqual(
            canonical_json_bytes(
                w_all_fail_res["analysis_gate_subset_ledger"]
            ),
            canonical_json_bytes(
                w_all_fail_rank_a["analysis_gate_subset_ledger"]
            ),
        )
        self.assertEqual(
            w_all_fail_res["bound_completion_ledger"]["by_tier"]["T1"][
                "completed_fraction_of_scheduled"
            ],
            0.0,
        )
        self.assertEqual(
            w_all_fail_res["bound_completion_ledger"]["by_arm"]["1a"][
                "completed_fraction_of_scheduled"
            ],
            0.0,
        )

        # Caller-resealed mutated rank receipt is rejected by full panel replay:
        mutated_rank_a = copy.deepcopy(rank_a)
        mutated_rank_a["blocks"][1]["ranks_by_arm"]["1a"] = 2.0
        mutated_rank_a["blocks"][1]["ranks_by_arm"]["1b"] = 1.0
        resealed_rank_a = _reseal_rank_receipt(mutated_rank_a)
        with self.assertRaisesRegex(
            ValueError,
            r"do not match replayed rank_scheduled_arms",
        ):
            wilcoxon_signed_rank_full_denominator(
                resealed_rank_a,
                panel=panel,
                candidate_arm_id="1a",
                reference_arm_id="3b-plus-readyset",
                method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
            )

        # Negative controls: missing panel, invalid method_convention, continuous non-rank floats, bool/NaN:
        with self.assertRaisesRegex(ValueError, r"panel is required"):
            wilcoxon_signed_rank_full_denominator(
                rank_a,
                candidate_arm_id="1a",
                reference_arm_id="1b",
                method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
            )
        for bad_method in ("auto", "exact", "asymptotic", "", None):
            with self.subTest(bad_method=bad_method):
                with self.assertRaises(ValueError):
                    wilcoxon_signed_rank_full_denominator(
                        ordinal_rank_differences=[-1.0, 1.0],
                        method_convention=bad_method,  # type: ignore[arg-type]
                    )
        for bad_diffs in (
            [],
            [-0.0035, 0.0020],
            [1e-10, -1e-10],
            [math.nextafter(0.0, 1.0), -1.0],
            [math.nextafter(0.0, -1.0), -1.0],
            [math.nextafter(0.5, 0.0), -1.0],
            [math.nextafter(0.5, 1.0), -1.0],
            [math.nextafter(-0.5, 0.0), -1.0],
            [math.nextafter(-0.5, -1.0), -1.0],
            [math.nextafter(1.0, 0.0), -1.0],
            [math.nextafter(1.0, 2.0), -1.0],
            [0.5 + 1e-10, -1.0],
            [1e308, -1.0],
            [-1e308, -1.0],
            [sys.float_info.max, -1.0],
            [10**400, -1.0],
            [-(10**400), -1.0],
            [True, -1.0],
            [float("nan"), -1.0],
            [float("inf"), -1.0],
        ):
            with self.subTest(bad_diffs=bad_diffs):
                with self.assertRaises(ValueError):
                    wilcoxon_signed_rank_full_denominator(
                        ordinal_rank_differences=bad_diffs,  # type: ignore[arg-type]
                        method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
                    )

        for bad_cand, bad_ref in (
            ([1.0 + 1e-10, 2.0], [2.0, 1.0]),
            ([math.nextafter(1.5, 2.0), 2.0], [2.0, 1.0]),
            ([1e308, 2.0], [2.0, 1.0]),
            ([10**400, 2.0], [2.0, 1.0]),
            ([-(10**400), 2.0], [2.0, 1.0]),
            ([1.0, 2.0], [10**400, 2.0]),
            ([1.0, 2.0], [-(10**400), 2.0]),
            ([1.0, 2.0], [math.nextafter(1.0, 0.0), 2.0]),
        ):
            with self.subTest(bad_cand=bad_cand):
                with self.assertRaises(ValueError):
                    wilcoxon_signed_rank_full_denominator(
                        candidate_ordinal_ranks=bad_cand,
                        reference_ordinal_ranks=bad_ref,
                        method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
                    )

        # ±10**5000 (above Python's 4300-digit integer string limit) raises contextual
        # field/domain ValueError without triggering integer-string-conversion ValueError (#1697):
        huge_5000 = 10**5000
        for sign_label, huge_val in (("pos_10_5000", huge_5000), ("neg_10_5000", -huge_5000)):
            with self.subTest(mode="differences", sign=sign_label):
                with self.assertRaisesRegex(
                    ValueError,
                    r"ordinal_rank_differences\[0\] exceeds the supported exact binary64 half-integer ordinal range",
                ):
                    wilcoxon_signed_rank_full_denominator(
                        ordinal_rank_differences=[huge_val, -1.0],
                        method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
                    )
            with self.subTest(mode="candidate", sign=sign_label):
                with self.assertRaisesRegex(
                    ValueError,
                    r"candidate_ordinal_ranks\[0\] exceeds the supported exact binary64 half-integer ordinal range",
                ):
                    wilcoxon_signed_rank_full_denominator(
                        candidate_ordinal_ranks=[huge_val, 2.0],
                        reference_ordinal_ranks=[2.0, 1.0],
                        method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
                    )
            with self.subTest(mode="reference", sign=sign_label):
                with self.assertRaisesRegex(
                    ValueError,
                    r"reference_ordinal_ranks\[0\] exceeds the supported exact binary64 half-integer ordinal range",
                ):
                    wilcoxon_signed_rank_full_denominator(
                        candidate_ordinal_ranks=[1.0, 2.0],
                        reference_ordinal_ranks=[huge_val, 2.0],
                        method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
                    )

        # Accepted half-integer differences (including negative half-integers) are never coerced:
        exact_half_diffs = [-4.5, -2.5, -0.5, 0.0, 0.5, 1.5, 3.5]
        w_exact_half = wilcoxon_signed_rank_full_denominator(
            ordinal_rank_differences=exact_half_diffs,
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertEqual(
            w_exact_half["paired_ordinal_rank_differences"],
            exact_half_diffs,
        )

        # #1696 homogeneous analysis-domain enforcement in Wilcoxon panel mode:
        self.assertEqual(
            w_gate_a["analysis_domain"],
            {
                "evaluator_id": "phenix_model_vs_data",
                "study_track_id": "perturbation_recovery",
                "workflow_track_id": "comparative_6arm",
                "cell_id": None,
                "typed_cell_id": {"kind": "null", "value": None},
            },
        )
        self.assertIs(w_gate_a["homogeneous_analysis_domain_enforced"], True)

        # Positive single-domain panel with literal cell_id='default' has distinct typed_cell_id and analysis_domain_sha256:
        default_cell_sched = copy.deepcopy(schedule)
        for cell in default_cell_sched["scheduled_cells"]:
            cell["cell_id"] = "default"
        default_cell_obs = [
            {**copy.deepcopy(obs), "cell_id": "default"} for obs in observations
        ]
        default_cell_panel = validate_scheduled_panel(
            default_cell_sched, default_cell_obs
        )
        default_cell_rank_a = rank_scheduled_arms(
            default_cell_panel,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        w_gate_a_default_cell = wilcoxon_signed_rank_full_denominator(
            default_cell_rank_a,
            panel=default_cell_panel,
            candidate_arm_id="1a",
            reference_arm_id="3b-plus-readyset",
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertEqual(
            w_gate_a_default_cell["analysis_domain"]["typed_cell_id"],
            {"kind": "string", "value": "default"},
        )
        self.assertNotEqual(
            w_gate_a_default_cell["analysis_domain_sha256"],
            w_gate_a["analysis_domain_sha256"],
        )
        self.assertEqual(
            canonical_json_bytes(
                w_gate_a_default_cell["bound_completion_ledger"]
            ),
            canonical_json_bytes(
                default_cell_rank_a["bound_completion_ledger"]
            ),
        )
        self.assertEqual(
            canonical_json_bytes(
                w_gate_a_default_cell["analysis_gate_subset_ledger"]
            ),
            canonical_json_bytes(
                default_cell_rank_a["analysis_gate_subset_ledger"]
            ),
        )

        # Genuine same-domain human repeat sessions on Gate B retain explicit cluster/calibration limits:
        repeat_sched = copy.deepcopy(schedule)
        repeat_obs = []
        for cell in repeat_sched["scheduled_cells"]:
            cell["scheduled_disposition"] = SCHEDULED_ACTIVE_DISPOSITION
        for obs in observations:
            row = copy.deepcopy(obs)
            row["scheduled_disposition"] = SCHEDULED_ACTIVE_DISPOSITION
            if row["target_id"] == "T004" and row["arm_id"] == "2":
                row["status_code"] = COMPLETED_STATUS_CODE
                row["delta_r_free"] = -0.0045
            repeat_obs.append(row)
        # Add a second completed Arm 2 session on T003 for the same refiner R03 in the same domain:
        t003_arm2_cell = next(
            c
            for c in repeat_sched["scheduled_cells"]
            if c["target_id"] == "T003" and c["arm_id"] == "2"
        )
        extra_session_cell = {
            **copy.deepcopy(t003_arm2_cell),
            "session_id": "S003_repeat",
        }
        repeat_sched["scheduled_cells"].append(extra_session_cell)
        repeat_obs.append(
            {
                **copy.deepcopy(extra_session_cell),
                "status_code": COMPLETED_STATUS_CODE,
                "delta_r_free": -0.0055,
                "observation_sha256": _sha256_tag("obs::T003::2::S003_repeat"),
            }
        )
        repeat_panel = validate_scheduled_panel(repeat_sched, repeat_obs)
        repeat_rank_b = rank_scheduled_arms(
            repeat_panel,
            analysis_gate=ANALYSIS_GATE_B_STAGED_HUMAN,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        w_repeat_b = wilcoxon_signed_rank_full_denominator(
            repeat_rank_b,
            panel=repeat_panel,
            candidate_arm_id="1a",
            reference_arm_id="2",
            method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        )
        self.assertIs(w_repeat_b["available"], True)
        self.assertEqual(w_repeat_b["sample_size_n"], 5)
        self.assertEqual(w_repeat_b["cluster_unit"], "target_x_refiner")
        self.assertIs(w_repeat_b["repeated_clusters_present"], True)
        self.assertIs(w_repeat_b["is_selected_live_calibration"], False)
        self.assertIs(
            w_repeat_b[
                "implies_cluster_aware_live_calibration_for_repeated_humans"
            ],
            False,
        )
        self.assertEqual(
            canonical_json_bytes(w_repeat_b["bound_completion_ledger"]),
            canonical_json_bytes(repeat_rank_b["bound_completion_ledger"]),
        )
        self.assertEqual(
            canonical_json_bytes(w_repeat_b["analysis_gate_subset_ledger"]),
            canonical_json_bytes(repeat_rank_b["analysis_gate_subset_ledger"]),
        )

        # Mixed evaluator_id, study_track_id, workflow_track_id, and cell_id (including None vs 'default',
        # and mixed domain when pending human sessions are present) are rejected by BOTH Wilcoxon and Friedman:
        for override_field, override_val in (
            ("evaluator_id", "molprobity_clashscore"),
            ("study_track_id", "clean_null_stability"),
            ("workflow_track_id", "comparative_alt_wf"),
            ("cell_id", "default"),
        ):
            with self.subTest(
                mixed_field=override_field, override_val=override_val
            ):
                extra_cells = build_owned_synthetic_scheduled_cells(
                    schedule["targets"],
                    evaluator_id=(
                        override_val
                        if override_field == "evaluator_id"
                        else "phenix_model_vs_data"
                    ),
                    study_track_id=(
                        override_val
                        if override_field == "study_track_id"
                        else "perturbation_recovery"
                    ),
                    workflow_track_id=(
                        override_val
                        if override_field == "workflow_track_id"
                        else "comparative_6arm"
                    ),
                    cell_id=(
                        override_val if override_field == "cell_id" else None
                    ),
                    pending_arm2_target_ids=("T004",),
                )
                extra_obs = []
                for idx, cell in enumerate(extra_cells):
                    if cell["target_id"] == "T004" and cell["arm_id"] == "2":
                        sc = None
                        dr = None
                    else:
                        sc = COMPLETED_STATUS_CODE
                        dr = -0.0010 * float((idx % 6) + 1)
                    extra_obs.append(
                        {
                            **copy.deepcopy(cell),
                            "status_code": sc,
                            "delta_r_free": dr,
                            "observation_sha256": _sha256_tag(
                                f"mixed::{override_field}::{idx}"
                            ),
                        }
                    )
                mixed_sched = {
                    **copy.deepcopy(schedule),
                    "scheduled_cells": list(schedule["scheduled_cells"])
                    + extra_cells,
                }
                mixed_panel = validate_scheduled_panel(
                    mixed_sched, list(observations) + extra_obs
                )
                mixed_rank_a = rank_scheduled_arms(
                    mixed_panel,
                    analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
                    tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
                )
                with self.assertRaisesRegex(
                    ValueError,
                    r"requires a single homogeneous .* analysis domain",
                ):
                    wilcoxon_signed_rank_full_denominator(
                        mixed_rank_a,
                        panel=mixed_panel,
                        candidate_arm_id="1a",
                        reference_arm_id="3b-plus-readyset",
                        method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
                    )
                with self.assertRaisesRegex(
                    ValueError,
                    r"requires a single homogeneous .* analysis domain",
                ):
                    friedman_full_denominator(
                        mixed_rank_a,
                        panel=mixed_panel,
                        method_convention=FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
                    )

                # Mixed domain with pending human session on Gate B must STILL fail the domain check first:
                mixed_rank_b_pending = rank_scheduled_arms(
                    mixed_panel,
                    analysis_gate=ANALYSIS_GATE_B_STAGED_HUMAN,
                    tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
                )
                with self.assertRaisesRegex(
                    ValueError,
                    r"requires a single homogeneous .* analysis domain",
                ):
                    wilcoxon_signed_rank_full_denominator(
                        mixed_rank_b_pending,
                        panel=mixed_panel,
                        candidate_arm_id="1a",
                        reference_arm_id="2",
                        method_convention=WILCOXON_METHOD_ZSPLIT_EXACT_DP,
                    )
                with self.assertRaisesRegex(
                    ValueError,
                    r"requires a single homogeneous .* analysis domain",
                ):
                    friedman_full_denominator(
                        mixed_rank_b_pending,
                        panel=mixed_panel,
                        method_convention=FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
                    )

    def test_12_friedman_full_denominator_mathematical_and_panel_replay_guards(
        self,
    ) -> None:
        """Verify Friedman tie-corrected fixture [[1,2,3],[1,2,3],[2,2,2]] -> Q=4, tie_corr=2/3, p=exp(-2), Q=0 available vs all-tie unavailable, and panel replay (Task 5214)."""
        # 1. Task 5183 fixture: rows [1,2,3], [1,2,3], [2,2,2] -> Q = 4.0, tie_correction = 2/3, p = exp(-2):
        f_fix = friedman_full_denominator(
            ordinal_rank_blocks=[
                [1.0, 2.0, 3.0],
                [1.0, 2.0, 3.0],
                [2.0, 2.0, 2.0],
            ],
            arm_ids=["1a", "1b", "2"],
            method_convention=FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
        )
        self.assertEqual(f_fix["registration_status"], REGISTRATION_STATUS)
        for flag in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "live_inference_authorized",
            "assesses_physical_ni_or_equivalence_margins",
            "validated_live_small_sample_calibration",
            "is_selected_live_calibration",
            "implies_cluster_aware_live_calibration_for_repeated_humans",
            "pending_imputed_as_failure",
            "pending_blocks_dropped",
        ):
            self.assertIs(f_fix[flag], False)
        self.assertIsNone(f_fix["selected_identifier"])
        self.assertIs(
            f_fix["chi_square_approximation_is_synthetic_convention_only"],
            True,
        )
        self.assertIs(f_fix["available"], True)
        self.assertEqual(f_fix["test_status"], "completed_available")
        self.assertEqual(f_fix["block_count_n"], 3)
        self.assertEqual(f_fix["arm_count_k"], 3)
        self.assertEqual(f_fix["degrees_of_freedom"], 2)
        self.assertEqual(f_fix["rank_sums_in_arm_order"], [4.0, 6.0, 8.0])
        self.assertEqual(f_fix["sum_t_cubed_minus_t"], 24)
        self.assertEqual(f_fix["max_possible_tie_sum"], 72)
        self.assertAlmostEqual(
            f_fix["tie_correction_factor"], 2.0 / 3.0, places=15
        )
        self.assertAlmostEqual(f_fix["q_uncorrected"], 8.0 / 3.0, places=15)
        self.assertAlmostEqual(f_fix["q_statistic"], 4.0, places=15)
        self.assertAlmostEqual(f_fix["p_value"], math.exp(-2.0), places=15)

        # 2. Valid Q = 0.0 with non-degenerate blocks remains available (p = 1.0),
        # distinguished from all-tie degenerate blocks (unavailable):
        f_q0 = friedman_full_denominator(
            ordinal_rank_blocks=[
                [1.0, 2.0, 3.0],
                [3.0, 2.0, 1.0],
            ],
            arm_ids=["1a", "1b", "2"],
            method_convention=FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
        )
        self.assertIs(f_q0["available"], True)
        self.assertEqual(f_q0["test_status"], "completed_available")
        self.assertEqual(f_q0["tie_correction_factor"], 1.0)
        self.assertEqual(f_q0["q_statistic"], 0.0)
        self.assertEqual(f_q0["p_value"], 1.0)

        f_all_tied = friedman_full_denominator(
            ordinal_rank_blocks=[
                [2.0, 2.0, 2.0],
                [2.0, 2.0, 2.0],
            ],
            arm_ids=["1a", "1b", "2"],
            method_convention=FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
        )
        self.assertIs(f_all_tied["available"], False)
        self.assertEqual(
            f_all_tied["test_status"],
            "unavailable_degenerate_all_tied_ranks",
        )
        self.assertEqual(f_all_tied["tie_correction_factor"], 0.0)
        self.assertIsNone(f_all_tied["q_statistic"])
        self.assertIsNone(f_all_tied["p_value"])
        self.assertIs(f_all_tied["full_denominator_retained"], True)

        # 3. Bound scheduled-panel rank-receipt mode (Gate A available, Gate B pending unavailable, all-failure panel unavailable, replay guard):
        schedule, observations = _make_base_four_tier_fixture()
        panel = validate_scheduled_panel(schedule, observations)
        rank_a = rank_scheduled_arms(
            panel,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        f_gate_a = friedman_full_denominator(
            rank_a,
            panel=panel,
            method_convention=FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
        )
        self.assertIs(f_gate_a["available"], True)
        self.assertEqual(f_gate_a["arm_count_k"], 5)
        self.assertEqual(f_gate_a["degrees_of_freedom"], 4)
        self.assertEqual(f_gate_a["block_count_n"], 4)
        self.assertEqual(
            f_gate_a["ordinal_rank_blocks"][0],
            [3.0, 3.0, 3.0, 3.0, 3.0],
        )
        self.assertTrue(f_gate_a["q_statistic"] > 0.0)
        self.assertTrue(0.0 < f_gate_a["p_value"] < 1.0)
        self.assertEqual(
            f_gate_a["bound_completion_ledger_sha256"],
            rank_a["bound_completion_ledger_sha256"],
        )
        self.assertEqual(
            f_gate_a["bound_completion_ledger"]["ledger_receipt_sha256"],
            f_gate_a["bound_completion_ledger_sha256"],
        )
        self.assertEqual(
            canonical_json_bytes(f_gate_a["bound_completion_ledger"]),
            canonical_json_bytes(rank_a["bound_completion_ledger"]),
        )
        self.assertEqual(
            canonical_json_bytes(f_gate_a["analysis_gate_subset_ledger"]),
            canonical_json_bytes(rank_a["analysis_gate_subset_ledger"]),
        )
        # Independent literal T1=0.0 and Arm 1a=0.75 completion rates/counts (#1691):
        f_full_t1 = f_gate_a["bound_completion_ledger"]["by_tier"]["T1"]
        self.assertEqual(f_full_t1["scheduled_count"], 6)
        self.assertEqual(f_full_t1["terminal_count"], 6)
        self.assertEqual(f_full_t1["completed_count"], 0)
        self.assertEqual(f_full_t1["failed_count"], 6)
        self.assertEqual(f_full_t1["pending_count"], 0)
        self.assertEqual(f_full_t1["completed_fraction_of_scheduled"], 0.0)
        self.assertEqual(f_full_t1["completed_fraction_of_terminal"], 0.0)
        f_full_1a = f_gate_a["bound_completion_ledger"]["by_arm"]["1a"]
        self.assertEqual(f_full_1a["scheduled_count"], 4)
        self.assertEqual(f_full_1a["terminal_count"], 4)
        self.assertEqual(f_full_1a["completed_count"], 3)
        self.assertEqual(f_full_1a["failed_count"], 1)
        self.assertEqual(f_full_1a["pending_count"], 0)
        self.assertEqual(f_full_1a["completed_fraction_of_scheduled"], 0.75)
        self.assertEqual(f_full_1a["completed_fraction_of_terminal"], 0.75)
        f_sub_a = f_gate_a["analysis_gate_subset_ledger"]
        self.assertEqual(
            f_sub_a["scope"],
            "analysis_gate_observation_subset_only_not_full_schedule_ledger",
        )
        self.assertEqual(f_sub_a["analysis_gate"], ANALYSIS_GATE_A_COMPUTATIONAL)
        self.assertEqual(
            f_sub_a["included_arm_ids"],
            ["1a", "1b", "3a", "3b-refine-only", "3b-plus-readyset"],
        )
        self.assertEqual(f_sub_a["excluded_arm_ids"], ["2"])
        self.assertEqual(f_sub_a["by_tier"]["T1"]["scheduled_count"], 5)
        self.assertEqual(f_sub_a["by_tier"]["T1"]["completed_count"], 0)
        self.assertEqual(f_sub_a["by_tier"]["T1"]["failed_count"], 5)
        self.assertEqual(
            f_sub_a["by_tier"]["T1"]["completed_fraction_of_scheduled"], 0.0
        )
        self.assertEqual(f_sub_a["by_arm"]["1a"]["scheduled_count"], 4)
        self.assertEqual(f_sub_a["by_arm"]["1a"]["completed_count"], 3)
        self.assertEqual(f_sub_a["by_arm"]["1a"]["failed_count"], 1)
        self.assertEqual(
            f_sub_a["by_arm"]["1a"]["completed_fraction_of_scheduled"], 0.75
        )
        # Detached deep-copy isolation: mutating returned nested ledgers does not mutate rank_a:
        f_copy_check = copy.deepcopy(f_gate_a)
        f_gate_a["bound_completion_ledger"]["by_tier"]["T1"][
            "completed_count"
        ] = 999
        f_gate_a["analysis_gate_subset_ledger"]["by_arm"]["1a"][
            "completed_count"
        ] = 999
        self.assertEqual(
            rank_a["bound_completion_ledger"]["by_tier"]["T1"][
                "completed_count"
            ],
            0,
        )
        self.assertEqual(
            rank_a["analysis_gate_subset_ledger"]["by_arm"]["1a"][
                "completed_count"
            ],
            3,
        )
        f_gate_a = f_copy_check

        rank_b_pending = rank_scheduled_arms(
            panel,
            analysis_gate=ANALYSIS_GATE_B_STAGED_HUMAN,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        f_gate_b_pending = friedman_full_denominator(
            rank_b_pending,
            panel=panel,
            method_convention=FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
        )
        self.assertIs(f_gate_b_pending["available"], False)
        self.assertEqual(
            f_gate_b_pending["test_status"],
            "unavailable_pending_human_session",
        )
        self.assertIsNone(f_gate_b_pending["q_statistic"])
        self.assertIsNone(f_gate_b_pending["p_value"])
        self.assertEqual(
            f_gate_b_pending["bound_completion_ledger_sha256"],
            rank_b_pending["bound_completion_ledger_sha256"],
        )
        self.assertEqual(
            canonical_json_bytes(f_gate_b_pending["bound_completion_ledger"]),
            canonical_json_bytes(rank_b_pending["bound_completion_ledger"]),
        )
        self.assertEqual(
            canonical_json_bytes(
                f_gate_b_pending["analysis_gate_subset_ledger"]
            ),
            canonical_json_bytes(
                rank_b_pending["analysis_gate_subset_ledger"]
            ),
        )
        self.assertEqual(
            f_gate_b_pending["bound_completion_ledger"]["by_tier"]["T1"][
                "completed_fraction_of_scheduled"
            ],
            0.0,
        )
        self.assertEqual(
            f_gate_b_pending["bound_completion_ledger"]["by_arm"]["1a"][
                "completed_fraction_of_scheduled"
            ],
            0.75,
        )
        self.assertEqual(
            f_gate_b_pending["analysis_gate_subset_ledger"]["included_arm_ids"],
            ["1a", "1b", "2"],
        )
        self.assertEqual(
            f_gate_b_pending["analysis_gate_subset_ledger"]["by_tier"]["T1"][
                "scheduled_count"
            ],
            3,
        )
        self.assertEqual(
            f_gate_b_pending["analysis_gate_subset_ledger"]["by_tier"]["T1"][
                "completed_fraction_of_scheduled"
            ],
            0.0,
        )
        self.assertEqual(
            f_gate_b_pending["analysis_gate_subset_ledger"]["by_arm"]["1a"][
                "completed_fraction_of_scheduled"
            ],
            0.75,
        )

        # All-failure panel remains full denominator in rank_scheduled_arms, and both Friedman and Wilcoxon mark all-tied/all-zero unavailable:
        all_fail_obs = []
        for obs in observations:
            row = copy.deepcopy(obs)
            row["scheduled_disposition"] = SCHEDULED_ACTIVE_DISPOSITION
            row["status_code"] = U08_FAILURE_STATUS_CODES[0]
            row["delta_r_free"] = None
            all_fail_obs.append(row)
        all_fail_sched = copy.deepcopy(schedule)
        for cell in all_fail_sched["scheduled_cells"]:
            cell["scheduled_disposition"] = SCHEDULED_ACTIVE_DISPOSITION
        all_fail_panel = validate_scheduled_panel(all_fail_sched, all_fail_obs)
        all_fail_rank_a = rank_scheduled_arms(
            all_fail_panel,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            tie_group_policy=TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
        )
        f_all_fail = friedman_full_denominator(
            all_fail_rank_a,
            panel=all_fail_panel,
            method_convention=FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
        )
        self.assertIs(f_all_fail["available"], False)
        self.assertEqual(
            f_all_fail["test_status"],
            "unavailable_degenerate_all_tied_ranks",
        )
        self.assertIs(f_all_fail["full_denominator_retained"], True)
        self.assertEqual(
            f_all_fail["rank_sums_by_arm"],
            {arm_id: 12.0 for arm_id in GATE_A_RANK_ARM_IDS},
        )
        self.assertEqual(
            f_all_fail["bound_completion_ledger_sha256"],
            all_fail_rank_a["bound_completion_ledger_sha256"],
        )
        self.assertEqual(
            canonical_json_bytes(f_all_fail["bound_completion_ledger"]),
            canonical_json_bytes(all_fail_rank_a["bound_completion_ledger"]),
        )
        self.assertEqual(
            canonical_json_bytes(f_all_fail["analysis_gate_subset_ledger"]),
            canonical_json_bytes(
                all_fail_rank_a["analysis_gate_subset_ledger"]
            ),
        )
        self.assertEqual(
            f_all_fail["bound_completion_ledger"]["by_tier"]["T1"][
                "completed_fraction_of_scheduled"
            ],
            0.0,
        )
        self.assertEqual(
            f_all_fail["bound_completion_ledger"]["by_arm"]["1a"][
                "completed_fraction_of_scheduled"
            ],
            0.0,
        )

        # Caller-resealed mutated rank receipt is rejected by Friedman replay:
        mutated_rank_a = copy.deepcopy(rank_a)
        mutated_rank_a["blocks"][0]["ranks_by_arm"]["1a"] = 1.0
        mutated_rank_a["blocks"][0]["ranks_by_arm"]["1b"] = 5.0
        resealed_rank_a = _reseal_rank_receipt(mutated_rank_a)
        with self.assertRaisesRegex(
            ValueError,
            r"do not match replayed rank_scheduled_arms",
        ):
            friedman_full_denominator(
                resealed_rank_a,
                panel=panel,
                method_convention=FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
            )

        # Negative controls: invalid mid-rank rows, nearby non-half-integer floats (#1697), ragged blocks, K < 2, bad method_convention:
        for bad_blocks in (
            [],
            [[1.0]],
            [[1.0, 2.0, 4.0]],
            [[1.0, 1.0, 3.0]],
            [[1.2, 2.8, 2.0]],
            [[1.0 + 1e-10, 2.0 - 1e-10, 3.0]],
            [[math.nextafter(1.0, 2.0), 2.0, 3.0]],
            [[math.nextafter(1.5, 1.0), 1.5, 3.0]],
            [[1e308, 2.0, 3.0]],
            [[10**400, 2.0, 3.0]],
            [[-(10**400), 2.0, 3.0]],
            [[1.0, 2.0, 3.0], [1.0, 2.0]],
            [[True, 2.0, 3.0]],
        ):
            with self.subTest(bad_blocks=bad_blocks):
                with self.assertRaises(ValueError):
                    friedman_full_denominator(
                        ordinal_rank_blocks=bad_blocks,  # type: ignore[arg-type]
                        method_convention=FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
                    )

        huge_5000 = 10**5000
        for sign_label, huge_val in (("pos_10_5000", huge_5000), ("neg_10_5000", -huge_5000)):
            with self.subTest(mode="friedman", sign=sign_label):
                with self.assertRaisesRegex(
                    ValueError,
                    r"ordinal_rank_blocks\[0\]\[0\] exceeds the supported exact binary64 half-integer ordinal range",
                ):
                    friedman_full_denominator(
                        ordinal_rank_blocks=[[huge_val, 2.0, 3.0]],
                        method_convention=FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
                    )

        for bad_method in ("auto", "exact", "", None):
            with self.subTest(bad_method=bad_method):
                with self.assertRaises(ValueError):
                    friedman_full_denominator(
                        ordinal_rank_blocks=[[1.0, 2.0, 3.0], [1.0, 2.0, 3.0]],
                        method_convention=bad_method,  # type: ignore[arg-type]
                    )

    def test_13_tier_stratified_clustered_bca_bootstrap_mathematical_and_degenerate_guards(
        self,
    ) -> None:
        """Verify tier-stratified clustered BCa 10,000-resample kernel, unequal-strata jackknife truth (PRIMARY 5262), fixed-draw fixture, seeded replay, input-order invariance, and degenerate unavailable guards (Task 5215)."""
        # 1. PRIMARY 5262 unequal-strata jackknife acceleration truth (no 10,000 draws needed):
        # strata [[-8, -6], [-4, -1, 0], [2, 3, 7, 9], [10, 12]] -> pooled HL = 2.0,
        # delete-one by stratum: [3, 3], [3, 2.5, 2.5], [2, 2, 1.5, 1.5], [1.5, 1.0],
        # cubic sum = -2/243, square sum = 425/1728, acceleration = -0.011246171027801429
        # (vs incorrect pooled delete-one +0.0031903787216297688):
        unequal_strata = [
            [-8.0, -6.0],
            [-4.0, -1.0, 0.0],
            [2.0, 3.0, 7.0, 9.0],
            [10.0, 12.0],
        ]
        jk_unequal = tier_stratified_bca_jackknife_acceleration(
            unequal_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertEqual(jk_unequal["registration_status"], REGISTRATION_STATUS)
        self.assertIs(jk_unequal["available"], True)
        self.assertEqual(jk_unequal["point_estimate"], 2.0)
        self.assertEqual(
            jk_unequal["delete_one_estimates_by_tier"],
            {
                "T1": [3.0, 3.0],
                "T2": [3.0, 2.5, 2.5],
                "T3": [2.0, 2.0, 1.5, 1.5],
                "T4": [1.5, 1.0],
            },
        )
        self.assertAlmostEqual(
            jk_unequal["within_stratum_scaled_cubic_sum"],
            -2.0 / 243.0,
            places=15,
        )
        self.assertAlmostEqual(
            jk_unequal["within_stratum_scaled_square_sum"],
            425.0 / 1728.0,
            places=15,
        )
        self.assertAlmostEqual(
            jk_unequal["acceleration_a"],
            -0.011246171027801429,
            places=15,
        )
        self.assertNotAlmostEqual(
            jk_unequal["acceleration_a"],
            0.0031903787216297688,
            places=4,
        )

        # 2. Task 5183 constructed four-tier fixture [[-7,-5],[-3,-1],[1,3],[5,7]]:
        # estimate = 0.0, delete-one HL [1, 1, 0.5, 0, 0, -0.5, -1, -1],
        # 5000 draws lower clusters twice (-1.0) and 5000 upper clusters twice (+1.0) -> z0=0, a=0, CI=[-1, 1]:
        sym_strata = [
            [-7.0, -5.0],
            [-3.0, -1.0],
            [1.0, 3.0],
            [5.0, 7.0],
        ]
        fixed_draws_10000 = [-1.0] * 5000 + [1.0] * 5000
        bca_fixed = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=sym_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            n_resamples=10_000,
            precomputed_bootstrap_distribution=fixed_draws_10000,
        )
        self.assertEqual(bca_fixed["registration_status"], REGISTRATION_STATUS)
        for flag in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "live_inference_authorized",
            "is_ordinal_rank_domain",
            "ordinal_rank_substitution_used",
            "complete_case_fallback_used",
            "percentile_fallback_used",
            "quantile_clipping_used",
            "pooled_delete_one_jackknife_used",
            "is_two_sided_97_5_interval",
            "live_missing_outcome_estimand_selected",
            "live_human_repeat_weighting_selected",
        ):
            self.assertIs(bca_fixed[flag], False)
        self.assertIsNone(bca_fixed["selected_identifier"])
        self.assertIs(
            bca_fixed["fixed_draw_arithmetic_check_only_not_coverage"], True
        )
        self.assertIs(bca_fixed["available"], True)
        self.assertEqual(bca_fixed["interval_status"], "completed_available")
        self.assertEqual(bca_fixed["n_resamples"], 10_000)
        self.assertEqual(bca_fixed["confidence_level_two_sided"], 0.95)
        self.assertEqual(bca_fixed["upper_endpoint_one_sided_quantile"], 0.975)
        self.assertEqual(bca_fixed["point_estimate"], 0.0)
        self.assertEqual(
            bca_fixed["delete_one_estimates_flat"],
            [1.0, 1.0, 0.5, 0.0, 0.0, -0.5, -1.0, -1.0],
        )
        self.assertEqual(bca_fixed["bias_percentile"], 0.5)
        self.assertEqual(bca_fixed["z0_bias"], 0.0)
        self.assertEqual(bca_fixed["acceleration_a"], 0.0)
        self.assertAlmostEqual(bca_fixed["alpha_1_adjusted"], 0.025, places=15)
        self.assertAlmostEqual(bca_fixed["alpha_2_adjusted"], 0.975, places=15)
        self.assertEqual(bca_fixed["ci_low"], -1.0)
        self.assertEqual(bca_fixed["ci_high"], 1.0)
        self.assertEqual(bca_fixed["upper_97_5_ci_bound"], 1.0)

        # 2b. #1808 (Task 7077): Non-degenerate fixed-draw BCa arithmetic oracle on unequal_strata
        # with 10,000 predeclared dyadic draws [i / 1024 for i in range(10000)] (no seeded campaign):
        # - point_estimate = 2.0; 2048 draws strictly below 2.0 (i=0..2047) and 1 equal (i=2048),
        #   so half-tie bias_percentile = 4097/20000 = 0.20485;
        # - independently checked moments C = -2/243 and Q = 425/1728 give
        #   acceleration_a = -0.011246171027801429;
        # - z0 = Phi^-1(4097/20000) = -0.8244216807480238 (stdlib NormalDist, independent of SciPy);
        # - adjusted q = Phi(z0 + (z0 + Phi^-1(alpha)) / (1 - a * (z0 + Phi^-1(alpha)))) for alpha in (0.025, 0.975);
        # - equally spaced dyadic draws have exact Hyndman-Fan type-7 quantile 9999 * q / 1024.
        # Fixed-draw arithmetic check only (not a confidence-coverage or power study, does not
        # select live repeat weights, and cannot authorize execution):
        unequal_fixed_draws_10000 = [i / 1024 for i in range(10000)]
        self.assertEqual(len(unequal_fixed_draws_10000), 10_000)
        bca_unequal_fixed = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=unequal_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            n_resamples=10_000,
            precomputed_bootstrap_distribution=unequal_fixed_draws_10000,
        )
        self.assertEqual(
            bca_unequal_fixed["registration_status"], REGISTRATION_STATUS
        )
        for flag in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "live_inference_authorized",
            "is_ordinal_rank_domain",
            "ordinal_rank_substitution_used",
            "complete_case_fallback_used",
            "percentile_fallback_used",
            "quantile_clipping_used",
            "pooled_delete_one_jackknife_used",
            "is_two_sided_97_5_interval",
            "live_missing_outcome_estimand_selected",
            "live_human_repeat_weighting_selected",
        ):
            self.assertIs(bca_unequal_fixed[flag], False)
        self.assertIsNone(bca_unequal_fixed["selected_identifier"])
        self.assertNotIn("pass_criterion_bindings", bca_unequal_fixed)
        self.assertNotIn("actual_trial_outcomes", bca_unequal_fixed)
        self.assertIs(bca_unequal_fixed["available"], True)
        self.assertEqual(
            bca_unequal_fixed["interval_status"], "completed_available"
        )
        self.assertIs(
            bca_unequal_fixed["fixed_draw_arithmetic_check_only_not_coverage"],
            True,
        )
        self.assertEqual(bca_unequal_fixed["n_resamples"], 10_000)
        self.assertEqual(bca_unequal_fixed["point_estimate"], 2.0)
        self.assertEqual(bca_unequal_fixed["bias_percentile"], 0.20485)
        self.assertAlmostEqual(
            bca_unequal_fixed["acceleration_a"],
            -0.011246171027801429,
            delta=1e-12,
        )
        self.assertAlmostEqual(
            bca_unequal_fixed["z0_bias"],
            -0.8244216807480238,
            delta=1e-12,
        )
        self.assertAlmostEqual(
            bca_unequal_fixed["alpha_1_adjusted"],
            0.00010830412771289932,
            delta=1e-12,
        )
        self.assertAlmostEqual(
            bca_unequal_fixed["alpha_2_adjusted"],
            0.6166911730994576,
            delta=1e-12,
        )
        self.assertAlmostEqual(
            bca_unequal_fixed["ci_low"],
            0.001057551731446563,
            delta=1e-12,
        )
        self.assertAlmostEqual(
            bca_unequal_fixed["ci_high"],
            6.021772499825661,
            delta=1e-12,
        )
        self.assertAlmostEqual(
            bca_unequal_fixed["upper_97_5_ci_bound"],
            6.021772499825661,
            delta=1e-12,
        )
        self.assertEqual(
            bca_unequal_fixed["upper_97_5_ci_bound"],
            bca_unequal_fixed["ci_high"],
        )

        # 3. Seeded 10,000-resample BCa replay and input-order invariance (single 10,000-draw pair):
        bca_seeded_1 = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=sym_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_TIER_STRATIFIED_CLUSTERED_SCIPY_V1,
            n_resamples=10_000,
            seed=20261128,
        )
        permuted_strata_dict = {
            "T4": [7.0, 5.0],
            "T2": [-1.0, -3.0],
            "T1": [-5.0, -7.0],
            "T3": [3.0, 1.0],
        }
        bca_seeded_permuted = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=permuted_strata_dict,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_TIER_STRATIFIED_CLUSTERED_SCIPY_V1,
            n_resamples=10_000,
            seed=20261128,
        )
        self.assertIs(bca_seeded_1["available"], True)
        self.assertEqual(bca_seeded_1["n_resamples"], 10_000)
        self.assertTrue(
            bca_seeded_1["ci_low"]
            < bca_seeded_1["point_estimate"]
            < bca_seeded_1["ci_high"]
        )
        self.assertEqual(
            canonical_json_bytes(bca_seeded_1),
            canonical_json_bytes(bca_seeded_permuted),
        )

        # 4. Heterogeneous multi-session clusters (whole cluster resampled with multiplicity vs within-cluster mean; #1703):
        # (a) 2-cluster-per-tier balanced fixture hetero_clusters: every tier has n_j=2 clusters so its two centered
        # cubic terms cancel identically to 0.0 (and point_estimate is -0.0005) under both conventions, while
        # effective_values, session multiplicity, delete-one estimates, and squared moments differ:
        hetero_clusters = {
            "T1": [[-0.0080, -0.0060], [-0.0040]],
            "T2": [[-0.0035], [-0.0020, -0.0010]],
            "T3": [[0.0005, 0.0015], [0.0025]],
            "T4": [[0.0030], [0.0040, 0.0060]],
        }
        jk_hetero_keep = tier_stratified_bca_jackknife_acceleration(
            hetero_clusters,
            domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
            cluster_repeat_convention=BCA_CLUSTER_REPEAT_CONVENTION_KEEP_ALL_SESSION_ROWS,
        )
        jk_hetero_mean = tier_stratified_bca_jackknife_acceleration(
            hetero_clusters,
            domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
            cluster_repeat_convention=BCA_CLUSTER_REPEAT_CONVENTION_WITHIN_CLUSTER_MEAN,
        )
        self.assertIs(jk_hetero_keep["available"], True)
        self.assertIs(jk_hetero_keep["any_multi_session_clusters"], True)
        self.assertIs(jk_hetero_mean["available"], True)
        self.assertAlmostEqual(
            jk_hetero_keep["point_estimate"], -0.0005, places=15
        )
        self.assertAlmostEqual(
            jk_hetero_mean["point_estimate"], -0.0005, places=15
        )
        self.assertEqual(jk_hetero_keep["acceleration_a"], 0.0)
        self.assertEqual(jk_hetero_mean["acceleration_a"], 0.0)
        self.assertEqual(
            jk_hetero_keep["within_stratum_scaled_cubic_sum"], 0.0
        )
        self.assertEqual(
            jk_hetero_mean["within_stratum_scaled_cubic_sum"], 0.0
        )
        self.assertEqual(
            len(jk_hetero_keep["tiers"][0]["clusters"][0]["effective_values"]),
            2,
        )
        self.assertEqual(
            len(jk_hetero_mean["tiers"][0]["clusters"][0]["effective_values"]),
            1,
        )
        self.assertNotEqual(
            jk_hetero_keep["delete_one_estimates_flat"],
            jk_hetero_mean["delete_one_estimates_flat"],
        )
        self.assertNotEqual(
            jk_hetero_keep["within_stratum_scaled_square_sum"],
            jk_hetero_mean["within_stratum_scaled_square_sum"],
        )

        # (b) Genuinely unequal-strata repeat fixture (#1703): base tiers [-8,-6], [-4,-1,0], [2,3,7,9], [10,12]
        # with the -4 cluster repeated 3 times:
        # keep-all -> HL = 1.5, delete-one T1[2,1.75], T2[3,1.5,1.5], T3[1.5,1.25,0.5,0.25], T4[0.25,0.25],
        # Q_raw = 977/768, C_raw = -2/9, a = -0.02581286560861652;
        # within-cluster-mean -> HL = 2.0, a = -0.011246171027801429:
        unequal_repeat_3x_neg4 = [
            [[-8.0], [-6.0]],
            [[-4.0, -4.0, -4.0], [-1.0], [0.0]],
            [[2.0], [3.0], [7.0], [9.0]],
            [[10.0], [12.0]],
        ]
        jk_unequal_rep_keep = tier_stratified_bca_jackknife_acceleration(
            unequal_repeat_3x_neg4,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            cluster_repeat_convention=BCA_CLUSTER_REPEAT_CONVENTION_KEEP_ALL_SESSION_ROWS,
        )
        jk_unequal_rep_mean = tier_stratified_bca_jackknife_acceleration(
            unequal_repeat_3x_neg4,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            cluster_repeat_convention=BCA_CLUSTER_REPEAT_CONVENTION_WITHIN_CLUSTER_MEAN,
        )
        self.assertIs(jk_unequal_rep_keep["available"], True)
        self.assertIs(jk_unequal_rep_mean["available"], True)
        self.assertEqual(jk_unequal_rep_keep["point_estimate"], 1.5)
        self.assertEqual(jk_unequal_rep_mean["point_estimate"], 2.0)
        self.assertEqual(
            jk_unequal_rep_keep["delete_one_estimates_by_tier"],
            {
                "T1": [2.0, 1.75],
                "T2": [3.0, 1.5, 1.5],
                "T3": [1.5, 1.25, 0.5, 0.25],
                "T4": [0.25, 0.25],
            },
        )
        self.assertAlmostEqual(
            jk_unequal_rep_keep["within_stratum_scaled_square_sum"],
            977.0 / 768.0,
            places=15,
        )
        self.assertAlmostEqual(
            jk_unequal_rep_keep["within_stratum_scaled_cubic_sum"],
            -2.0 / 9.0,
            places=15,
        )
        self.assertAlmostEqual(
            jk_unequal_rep_keep["acceleration_a"],
            -0.02581286560861652,
            places=15,
        )
        self.assertAlmostEqual(
            jk_unequal_rep_mean["acceleration_a"],
            -0.011246171027801429,
            places=15,
        )
        self.assertNotEqual(
            jk_unequal_rep_keep["acceleration_a"],
            jk_unequal_rep_mean["acceleration_a"],
        )

        # 5. Degenerate BCa cases (singleton stratum, zero jackknife denominator, boundary bias proportion 0/1):
        bca_singleton = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=[[-7.0], [-3.0, -1.0], [1.0, 3.0], [5.0, 7.0]],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            seed=7,
        )
        self.assertIs(bca_singleton["available"], False)
        self.assertEqual(
            bca_singleton["interval_status"], "unavailable_singleton_stratum"
        )
        self.assertEqual(bca_singleton["n_resamples"], 10_000)
        self.assertIsNone(bca_singleton["ci_low"])
        self.assertIsNone(bca_singleton["ci_high"])

        bca_const = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=[
                [2.0, 2.0],
                [2.0, 2.0],
                [2.0, 2.0],
                [2.0, 2.0],
            ],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            seed=7,
        )
        self.assertIs(bca_const["available"], False)
        self.assertEqual(
            bca_const["interval_status"],
            "unavailable_zero_jackknife_denominator",
        )
        self.assertEqual(bca_const["n_resamples"], 10_000)
        self.assertEqual(bca_const["point_estimate"], 2.0)
        self.assertIsNone(bca_const["acceleration_a"])
        self.assertIsNone(bca_const["ci_low"])
        self.assertIsNone(bca_const["ci_high"])

        for extreme_draws, expected_pct in (
            ([5.0] * 10_000, 0.0),
            ([-5.0] * 10_000, 1.0),
        ):
            bca_extreme_bias = tier_stratified_clustered_bca_bootstrap(
                tier_clusters=sym_strata,
                domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
                n_resamples=10_000,
                precomputed_bootstrap_distribution=extreme_draws,
            )
            self.assertIs(bca_extreme_bias["available"], False)
            self.assertEqual(
                bca_extreme_bias["interval_status"],
                "unavailable_extreme_bias_proportion",
            )
            self.assertEqual(bca_extreme_bias["bias_percentile"], expected_pct)
            self.assertIsNone(bca_extreme_bias["z0_bias"])
            self.assertIsNone(bca_extreme_bias["ci_low"])
            self.assertIsNone(bca_extreme_bias["ci_high"])

        # 6. Bound panel mode and #1700 / #1692 inventory & cluster identity fixes:
        # (a) Base 4-tier fixture (T001 all-failed, T002..T004 completed on 1a vs 3b-plus-readyset, T004 pending on Arm 2):
        schedule, observations = _make_base_four_tier_fixture()
        panel = validate_scheduled_panel(schedule, observations)
        bca_panel_failed = tier_stratified_clustered_bca_bootstrap(
            panel=panel,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            candidate_arm_id="1a",
            reference_arm_id="3b-plus-readyset",
            domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
            missing_outcome_convention=BCA_MISSING_OUTCOME_CONVENTION_REQUIRE_ALL_COMPLETED,
            seed=11,
        )
        self.assertIs(bca_panel_failed["available"], False)
        self.assertEqual(
            bca_panel_failed["interval_status"],
            "unavailable_non_completed_numeric_outcomes",
        )
        self.assertIs(bca_panel_failed["complete_case_fallback_used"], False)
        self.assertIs(bca_panel_failed["ordinal_rank_substitution_used"], False)
        # Retains full 4-tier, 4-cluster inventory (T001 unready/failed with raw_values=None; T002..T004 ready):
        self.assertEqual(bca_panel_failed["tier_count"], 4)
        self.assertEqual(bca_panel_failed["total_cluster_count"], 4)
        self.assertEqual(bca_panel_failed["ready_cluster_count"], 3)
        self.assertEqual(bca_panel_failed["unready_cluster_count"], 1)
        self.assertEqual(bca_panel_failed["scheduled_contrast_pair_count"], 4)
        self.assertEqual(bca_panel_failed["completed_contrast_pair_count"], 3)
        self.assertEqual(bca_panel_failed["pending_contrast_pair_count"], 0)
        self.assertEqual(
            bca_panel_failed["failed_or_incommensurable_contrast_pair_count"], 1
        )
        self.assertIsNone(
            bca_panel_failed["tiers"][0]["clusters"][0]["raw_values"]
        )
        self.assertEqual(
            bca_panel_failed["contrast_pair_inventory"][
                "full_schedule_observation_denominator"
            ],
            24,
        )
        self.assertIsNotNone(bca_panel_failed["bound_completion_ledger_sha256"])

        bca_panel_pending = tier_stratified_clustered_bca_bootstrap(
            panel=panel,
            analysis_gate=ANALYSIS_GATE_B_STAGED_HUMAN,
            candidate_arm_id="1a",
            reference_arm_id="2",
            domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
            seed=11,
        )
        self.assertIs(bca_panel_pending["available"], False)
        self.assertEqual(
            bca_panel_pending["interval_status"],
            "unavailable_pending_human_session",
        )
        self.assertEqual(bca_panel_pending["tier_count"], 4)
        self.assertEqual(bca_panel_pending["total_cluster_count"], 4)
        self.assertEqual(bca_panel_pending["ready_cluster_count"], 2)
        self.assertEqual(bca_panel_pending["unready_cluster_count"], 2)
        self.assertEqual(bca_panel_pending["completed_contrast_pair_count"], 2)
        self.assertEqual(bca_panel_pending["pending_contrast_pair_count"], 1)
        self.assertEqual(
            bca_panel_pending["failed_or_incommensurable_contrast_pair_count"], 1
        )

        # (b) 8-target 4-tier pending human case (5309) and ready Gate A on the same panel:
        targets_8 = build_owned_synthetic_target_catalog(targets_per_tier=2)
        cells_8 = build_owned_synthetic_scheduled_cells(
            targets_8,
            evaluator_id="phenix_model_vs_data",
            study_track_id="perturbation_recovery",
            workflow_track_id="comparative_6arm",
            cell_id=None,
            pending_arm2_target_ids=("T008",),
        )
        sched_8 = {
            "schema": STAGE4_SCHEDULE_SCHEMA,
            "schedule_id": "stage4_bca_8target_pending_v1",
            "synthetic": True,
            "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
            "source_pins": schedule["source_pins"],
            "targets": targets_8,
            "scheduled_cells": cells_8,
        }
        obs_8 = []
        for idx, c in enumerate(cells_8):
            if c["target_id"] == "T008" and c["arm_id"] == "2":
                sc = None
                dr = None
            else:
                sc = COMPLETED_STATUS_CODE
                arm_offset = -0.0080 if c["arm_id"] == "1a" else -0.0020
                dr = arm_offset - 0.0003 * float(idx % 7)
            obs_8.append(
                {
                    **copy.deepcopy(c),
                    "status_code": sc,
                    "delta_r_free": dr,
                    "observation_sha256": _sha256_tag(f"obs8::{idx}"),
                }
            )
        panel_8 = validate_scheduled_panel(sched_8, obs_8)
        bca_8_gate_b = tier_stratified_clustered_bca_bootstrap(
            panel=panel_8,
            analysis_gate=ANALYSIS_GATE_B_STAGED_HUMAN,
            candidate_arm_id="1a",
            reference_arm_id="2",
            domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
            seed=19,
        )
        self.assertIs(bca_8_gate_b["available"], False)
        self.assertEqual(
            bca_8_gate_b["interval_status"], "unavailable_pending_human_session"
        )
        self.assertEqual(bca_8_gate_b["tier_count"], 4)
        self.assertEqual(bca_8_gate_b["total_cluster_count"], 8)
        self.assertEqual(bca_8_gate_b["ready_cluster_count"], 7)
        self.assertEqual(bca_8_gate_b["unready_cluster_count"], 1)
        self.assertEqual(bca_8_gate_b["scheduled_contrast_pair_count"], 8)
        self.assertEqual(bca_8_gate_b["completed_contrast_pair_count"], 7)
        self.assertEqual(bca_8_gate_b["pending_contrast_pair_count"], 1)
        self.assertEqual(
            bca_8_gate_b["contrast_pair_inventory"][
                "full_schedule_observation_denominator"
            ],
            48,
        )
        t4_pending_cluster = bca_8_gate_b["tiers"][3]["clusters"][1]
        self.assertIs(t4_pending_cluster["cluster_ready"], False)
        self.assertIsNone(t4_pending_cluster["raw_values"])
        self.assertIsNone(t4_pending_cluster["effective_values"])

        # Ready Gate A on the same 8-target panel (unrelated pending Arm 2 does not block Gate A):
        bca_8_gate_a = tier_stratified_clustered_bca_bootstrap(
            panel=panel_8,
            analysis_gate=ANALYSIS_GATE_A_COMPUTATIONAL,
            candidate_arm_id="1a",
            reference_arm_id="3b-plus-readyset",
            domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            n_resamples=10_000,
            precomputed_bootstrap_distribution=[-0.0080] * 5000
            + [-0.0040] * 5000,
        )
        self.assertIs(bca_8_gate_a["available"], True)
        self.assertEqual(bca_8_gate_a["tier_count"], 4)
        self.assertEqual(bca_8_gate_a["total_cluster_count"], 8)
        self.assertEqual(bca_8_gate_a["ready_cluster_count"], 8)

        # (c) 12-target Gate B delimiter collision counterexample (5306: ('A::B', 'C') vs ('A', 'B::C') in T1)
        # plus repeated human sessions with equal delta_r_free retained in cluster:
        targets_12 = build_owned_synthetic_target_catalog(targets_per_tier=3)
        targets_12[0]["target_id"] = "A::B"
        targets_12[1]["target_id"] = "A"
        targets_12[2]["target_id"] = "D_T1"
        cells_12 = build_owned_synthetic_scheduled_cells(
            targets_12,
            evaluator_id="phenix_model_vs_data",
            study_track_id="perturbation_recovery",
            workflow_track_id="comparative_6arm",
            cell_id=None,
        )
        for c in cells_12:
            if c["arm_id"] == "2":
                if c["target_id"] == "A::B":
                    c["refiner_id"] = "C"
                elif c["target_id"] == "A":
                    c["refiner_id"] = "B::C"
        # Add a repeated human session on ("A::B", "C") with the exact same delta_r_free to verify no value deduplication:
        ab_arm2 = next(
            c
            for c in cells_12
            if c["target_id"] == "A::B" and c["arm_id"] == "2"
        )
        ab_arm2_repeat = {**copy.deepcopy(ab_arm2), "session_id": "S001_rep2"}
        cells_12.append(ab_arm2_repeat)
        sched_12 = {
            "schema": STAGE4_SCHEDULE_SCHEMA,
            "schedule_id": "stage4_bca_12target_delim_v1",
            "synthetic": True,
            "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
            "source_pins": schedule["source_pins"],
            "targets": targets_12,
            "scheduled_cells": cells_12,
        }
        obs_12 = []
        for idx, c in enumerate(cells_12):
            if c["target_id"] == "A::B" and c["arm_id"] in ("1a", "2"):
                dr = -0.0090 if c["arm_id"] == "1a" else -0.0040
            else:
                dr = (
                    -0.0080 - 0.0002 * float(idx % 5)
                    if c["arm_id"] == "1a"
                    else -0.0020
                )
            obs_12.append(
                {
                    **copy.deepcopy(c),
                    "status_code": COMPLETED_STATUS_CODE,
                    "delta_r_free": dr,
                    "observation_sha256": _sha256_tag(f"obs12::{idx}"),
                }
            )
        panel_12 = validate_scheduled_panel(sched_12, obs_12)
        bca_12_gate_b = tier_stratified_clustered_bca_bootstrap(
            panel=panel_12,
            analysis_gate=ANALYSIS_GATE_B_STAGED_HUMAN,
            candidate_arm_id="1a",
            reference_arm_id="2",
            domain=NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            n_resamples=10_000,
            precomputed_bootstrap_distribution=[-0.0070] * 5000
            + [-0.0050] * 5000,
        )
        self.assertIs(bca_12_gate_b["available"], True)
        self.assertEqual(bca_12_gate_b["tier_count"], 4)
        self.assertEqual(bca_12_gate_b["total_cluster_count"], 12)
        self.assertEqual(bca_12_gate_b["tiers"][0]["cluster_count"], 3)
        self.assertEqual(bca_12_gate_b["scheduled_contrast_pair_count"], 13)
        t1_pairs = {
            (c["target_id"], c["refiner_id"]): c
            for c in bca_12_gate_b["tiers"][0]["clusters"]
        }
        self.assertIn(("A", "B::C"), t1_pairs)
        self.assertIn(("A::B", "C"), t1_pairs)
        self.assertNotEqual(
            t1_pairs[("A", "B::C")]["cluster_id"],
            t1_pairs[("A::B", "C")]["cluster_id"],
        )
        # Repeated session on ("A::B", "C") preserves both equal values [-0.005, -0.005] without deduplication:
        self.assertEqual(t1_pairs[("A::B", "C")]["session_count"], 2)
        self.assertEqual(len(t1_pairs[("A::B", "C")]["raw_values"]), 2)

        # (d) Proof 5310 synthetic explicit/generated cluster_id collision prevention:
        # {"T1": [{"cluster_id": "T1_C002", "values": [-1]}, 1]} must not duplicate "T1_C002":
        synth_collision_input = {
            "T1": [{"cluster_id": "T1_C002", "values": [-1.0]}, 1.0],
            "T2": [-3.0, -2.0],
            "T3": [2.0, 3.0],
            "T4": [5.0, 7.0],
        }
        jk_synth_collision = tier_stratified_bca_jackknife_acceleration(
            synth_collision_input,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        t1_cids = [
            c["cluster_id"] for c in jk_synth_collision["tiers"][0]["clusters"]
        ]
        self.assertEqual(len(t1_cids), 2)
        self.assertEqual(len(set(t1_cids)), 2)
        self.assertEqual(t1_cids, ["T1_C002", "T1_C001"])
        # Reversing the T1 list order yields the exact same canonical tiers and jackknife receipt:
        jk_synth_collision_rev = tier_stratified_bca_jackknife_acceleration(
            {
                **synth_collision_input,
                "T1": [1.0, {"cluster_id": "T1_C002", "values": [-1.0]}],
            },
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertEqual(
            canonical_json_bytes(jk_synth_collision),
            canonical_json_bytes(jk_synth_collision_rev),
        )

        # (e) #1692 sibling (GET comment 7252072355): outer mapping key vs inner cluster_id agreement:
        # Reject contradictions (including case-only mismatch) on both jackknife and bootstrap
        # (both available fixed-draw and early-unavailable singleton-stratum paths):
        fixed_draws_10k = [-10.0] * 5000 + [10.0] * 5000
        for bad_dual_id_tiers in (
            {"T1": {"TargetA": {"cluster_id": "TargetB", "values": [0.01]}}},
            {"T1": {"TargetC": {"cluster_id": "TargetB", "values": [0.01]}}},
            {"T1": {"TargetA": {"cluster_id": "targeta", "values": [0.01]}}},
            {
                "T1": {
                    "TargetA": {"cluster_id": "TargetB", "values": [0.01]},
                    "TargetD": {"cluster_id": "TargetD", "values": [0.02]},
                },
                "T2": [-3.0, -2.0],
                "T3": [2.0, 3.0],
                "T4": [5.0, 7.0],
            },
            {
                "T1": {
                    "TargetA": {"cluster_id": "targeta", "values": [0.01]},
                    "TargetD": {"cluster_id": "TargetD", "values": [0.02]},
                },
                "T2": [-3.0, -2.0],
                "T3": [2.0, 3.0],
                "T4": [5.0, 7.0],
            },
        ):
            with self.subTest(bad_dual_id_tiers=bad_dual_id_tiers):
                with self.assertRaisesRegex(
                    ValueError, r"disagrees with inner cluster_id"
                ):
                    tier_stratified_bca_jackknife_acceleration(
                        bad_dual_id_tiers,
                        domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                    )
                with self.assertRaisesRegex(
                    ValueError, r"disagrees with inner cluster_id"
                ):
                    tier_stratified_clustered_bca_bootstrap(
                        tier_clusters=bad_dual_id_tiers,
                        domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                        bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
                        precomputed_bootstrap_distribution=fixed_draws_10k,
                    )

        # Positive controls: agreeing dual-ID, key-only, and inner-ID-only forms produce
        # byte-identical receipts, while distinct agreeing outer/inner IDs (TargetA vs TargetC)
        # bind distinct cluster_id and input_sha256 on both available and early-unavailable paths:
        agreeing_dual_a = {
            "T1": {
                "TargetA": {"cluster_id": "TargetA", "values": [0.01]},
                "TargetD": {"cluster_id": "TargetD", "values": [0.02]},
            },
            "T2": [-3.0, -2.0],
            "T3": [2.0, 3.0],
            "T4": [5.0, 7.0],
        }
        key_only_a = {
            "T1": {"TargetA": [0.01], "TargetD": [0.02]},
            "T2": [-3.0, -2.0],
            "T3": [2.0, 3.0],
            "T4": [5.0, 7.0],
        }
        inner_only_a = {
            "T1": [
                {"cluster_id": "TargetA", "values": [0.01]},
                {"cluster_id": "TargetD", "values": [0.02]},
            ],
            "T2": [-3.0, -2.0],
            "T3": [2.0, 3.0],
            "T4": [5.0, 7.0],
        }
        agreeing_dual_c = {
            "T1": {
                "TargetC": {"cluster_id": "TargetC", "values": [0.01]},
                "TargetD": {"cluster_id": "TargetD", "values": [0.02]},
            },
            "T2": [-3.0, -2.0],
            "T3": [2.0, 3.0],
            "T4": [5.0, 7.0],
        }
        jk_dual_a = tier_stratified_bca_jackknife_acceleration(
            agreeing_dual_a,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        jk_key_a = tier_stratified_bca_jackknife_acceleration(
            key_only_a,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        jk_inner_a = tier_stratified_bca_jackknife_acceleration(
            inner_only_a,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        jk_dual_c = tier_stratified_bca_jackknife_acceleration(
            agreeing_dual_c,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertEqual(
            [c["cluster_id"] for c in jk_dual_a["tiers"][0]["clusters"]],
            ["TargetA", "TargetD"],
        )
        self.assertEqual(
            canonical_json_bytes(jk_dual_a),
            canonical_json_bytes(jk_key_a),
        )
        self.assertEqual(
            canonical_json_bytes(jk_dual_a),
            canonical_json_bytes(jk_inner_a),
        )
        self.assertEqual(
            [c["cluster_id"] for c in jk_dual_c["tiers"][0]["clusters"]],
            ["TargetC", "TargetD"],
        )
        self.assertNotEqual(
            jk_dual_a["input_sha256"],
            jk_dual_c["input_sha256"],
        )
        self.assertNotEqual(
            jk_dual_a["bca_jackknife_receipt_sha256"],
            jk_dual_c["bca_jackknife_receipt_sha256"],
        )

        bca_dual_a = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=agreeing_dual_a,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            precomputed_bootstrap_distribution=fixed_draws_10k,
        )
        bca_key_a = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=key_only_a,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            precomputed_bootstrap_distribution=fixed_draws_10k,
        )
        bca_dual_c = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=agreeing_dual_c,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            precomputed_bootstrap_distribution=fixed_draws_10k,
        )
        self.assertIs(bca_dual_a["available"], True)
        self.assertIs(bca_key_a["available"], True)
        self.assertIs(bca_dual_c["available"], True)
        self.assertEqual(
            canonical_json_bytes(bca_dual_a),
            canonical_json_bytes(bca_key_a),
        )
        self.assertNotEqual(
            bca_dual_a["domain_and_config_sha256"],
            bca_dual_c["domain_and_config_sha256"],
        )
        self.assertNotEqual(
            bca_dual_a["bca_receipt_sha256"],
            bca_dual_c["bca_receipt_sha256"],
        )

        # Early-unavailable singleton-stratum agreeing dual-ID positive control:
        singleton_dual_a = {
            "T1": {"TargetA": {"cluster_id": "TargetA", "values": [0.01]}}
        }
        singleton_dual_c = {
            "T1": {"TargetC": {"cluster_id": "TargetC", "values": [0.01]}}
        }
        jk_sing_a = tier_stratified_bca_jackknife_acceleration(
            singleton_dual_a,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        jk_sing_c = tier_stratified_bca_jackknife_acceleration(
            singleton_dual_c,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertIs(jk_sing_a["available"], False)
        self.assertEqual(
            jk_sing_a["tiers"][0]["clusters"][0]["cluster_id"], "TargetA"
        )
        self.assertEqual(
            jk_sing_c["tiers"][0]["clusters"][0]["cluster_id"], "TargetC"
        )
        self.assertNotEqual(
            jk_sing_a["input_sha256"], jk_sing_c["input_sha256"]
        )
        bca_sing_a = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=singleton_dual_a,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            precomputed_bootstrap_distribution=fixed_draws_10k,
        )
        bca_sing_c = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=singleton_dual_c,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            precomputed_bootstrap_distribution=fixed_draws_10k,
        )
        self.assertIs(bca_sing_a["available"], False)
        self.assertNotEqual(
            bca_sing_a["domain_and_config_sha256"],
            bca_sing_c["domain_and_config_sha256"],
        )
        self.assertNotEqual(
            bca_sing_a["bca_receipt_sha256"], bca_sing_c["bca_receipt_sha256"]
        )

        # 7. Negative controls: n_resamples != 10000 (e.g. 9999), missing seed, ordinal domain, non-finite/overflow:
        for bad_n in (9999, 1000, 0, -10, True):
            with self.subTest(bad_n=bad_n):
                with self.assertRaises(ValueError):
                    tier_stratified_clustered_bca_bootstrap(
                        tier_clusters=sym_strata,
                        domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                        n_resamples=bad_n,  # type: ignore[arg-type]
                        seed=1,
                    )
        with self.assertRaisesRegex(ValueError, r"seed.*is required"):
            tier_stratified_clustered_bca_bootstrap(
                tier_clusters=sym_strata,
                domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            )
        with self.assertRaisesRegex(ValueError, r"ordinal|rank"):
            tier_stratified_clustered_bca_bootstrap(
                tier_clusters=sym_strata,
                domain=ORDINAL_RANK_DOMAIN,
                seed=1,
            )
        for bad_val in (True, float("nan"), float("inf"), 1e308):
            with self.subTest(bad_val=bad_val):
                with self.assertRaises(ValueError):
                    tier_stratified_bca_jackknife_acceleration(
                        [[bad_val, -5.0], [-3.0, -1.0], [1.0, 3.0], [5.0, 7.0]],
                        domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                    )

        # 8. #1698 upfront validation and digest binding of precomputed_bootstrap_distribution
        # before any available or unavailable early return:
        draws_1 = [-1.0] * 5000 + [1.0] * 5000
        draws_2 = [-2.0] * 5000 + [2.0] * 5000

        # (a) Available path binds distinct precomputed_bootstrap_distribution_sha256 and domain_and_config_sha256:
        bca_avail_d1 = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=sym_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            precomputed_bootstrap_distribution=draws_1,
        )
        bca_avail_d2 = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=sym_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            precomputed_bootstrap_distribution=draws_2,
        )
        self.assertIsNotNone(
            bca_avail_d1["precomputed_bootstrap_distribution_sha256"]
        )
        self.assertIsNotNone(
            bca_avail_d2["precomputed_bootstrap_distribution_sha256"]
        )
        self.assertNotEqual(
            bca_avail_d1["precomputed_bootstrap_distribution_sha256"],
            bca_avail_d2["precomputed_bootstrap_distribution_sha256"],
        )
        self.assertNotEqual(
            bca_avail_d1["domain_and_config_sha256"],
            bca_avail_d2["domain_and_config_sha256"],
        )
        self.assertNotEqual(
            bca_avail_d1["bca_receipt_sha256"],
            bca_avail_d2["bca_receipt_sha256"],
        )

        # (b) Unavailable early-return paths (singleton stratum, zero jackknife denominator,
        # pending human session, failed numeric outcomes) also bind precomputed_bootstrap_distribution_sha256
        # into domain_and_config_sha256 and bca_receipt_sha256:
        singleton_strata = [[-5.0], [-2.0, -1.0], [1.0, 2.0], [5.0, 6.0]]
        constant_strata = [[2.0, 2.0], [2.0, 2.0], [2.0, 2.0], [2.0, 2.0]]
        for case_label, kwargs_fn in (
            (
                "singleton_stratum",
                lambda d: {
                    "tier_clusters": singleton_strata,
                    "domain": NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                    "bca_convention": BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
                    "precomputed_bootstrap_distribution": d,
                },
            ),
            (
                "zero_jackknife_denominator",
                lambda d: {
                    "tier_clusters": constant_strata,
                    "domain": NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                    "bca_convention": BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
                    "precomputed_bootstrap_distribution": d,
                },
            ),
            (
                "pending_human_session_panel",
                lambda d: {
                    "panel": panel_8,
                    "analysis_gate": ANALYSIS_GATE_B_STAGED_HUMAN,
                    "candidate_arm_id": "1a",
                    "reference_arm_id": "2",
                    "domain": NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
                    "bca_convention": BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
                    "precomputed_bootstrap_distribution": d,
                },
            ),
            (
                "failed_numeric_panel",
                lambda d: {
                    "panel": panel,
                    "analysis_gate": ANALYSIS_GATE_A_COMPUTATIONAL,
                    "candidate_arm_id": "1a",
                    "reference_arm_id": "3b-plus-readyset",
                    "domain": NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
                    "bca_convention": BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
                    "precomputed_bootstrap_distribution": d,
                },
            ),
        ):
            with self.subTest(unavail_binding_case=case_label):
                r1 = tier_stratified_clustered_bca_bootstrap(**kwargs_fn(draws_1))
                r2 = tier_stratified_clustered_bca_bootstrap(**kwargs_fn(draws_2))
                self.assertIs(r1["available"], False)
                self.assertIs(r2["available"], False)
                self.assertEqual(
                    r1["precomputed_bootstrap_distribution_sha256"],
                    bca_avail_d1["precomputed_bootstrap_distribution_sha256"],
                )
                self.assertEqual(
                    r2["precomputed_bootstrap_distribution_sha256"],
                    bca_avail_d2["precomputed_bootstrap_distribution_sha256"],
                )
                self.assertNotEqual(
                    r1["precomputed_bootstrap_distribution_sha256"],
                    r2["precomputed_bootstrap_distribution_sha256"],
                )
                self.assertNotEqual(
                    r1["domain_and_config_sha256"],
                    r2["domain_and_config_sha256"],
                )
                self.assertNotEqual(
                    r1["bca_receipt_sha256"],
                    r2["bca_receipt_sha256"],
                )

                # Malformed precomputed_bootstrap_distribution is rejected BEFORE any early return:
                for bad_draws in (
                    ["bad"],
                    ["bad"] * 10_000,
                    [1.0] * 9999,
                    [1e308] * 10_000,
                    [True] * 10_000,
                    [float("nan")] * 10_000,
                ):
                    with self.assertRaises(ValueError):
                        tier_stratified_clustered_bca_bootstrap(
                            **kwargs_fn(bad_draws)  # type: ignore[arg-type]
                        )

        # 9. #1699 strict single-row and per-chunk Walsh pair ceiling enforcement before
        # triangular-index or Walsh allocation, preserving exact RNG draw order (Task 5314 / 5336):
        rng_chk = stage4_mod.np.random.default_rng(20261128)
        test_matrix = rng_chk.normal(loc=-0.004, scale=0.002, size=(250, 12))
        hl_unchunked = stage4_mod._fast_hl_2d(
            test_matrix,
            max_pair_floats_per_chunk=10_000_000,
        )
        # (a) Valid chunk budgets >= single-row pair count (n=12 -> n_pairs = 78):
        # 78 forces chunk_rows=1 (exact 1-row ceiling), 156 and 200 force chunk_rows=2, 500 forces chunk_rows=6:
        orig_np_median = stage4_mod.np.median
        for valid_chunk_budget, expected_max_rows in (
            (78, 1),
            (156, 2),
            (200, 2),
            (500, 6),
        ):
            seen_walsh_shapes: list[tuple[int, ...]] = []

            def _spy_median(arr: Any, *args: Any, **kwargs: Any) -> Any:
                seen_walsh_shapes.append(tuple(arr.shape))
                return orig_np_median(arr, *args, **kwargs)

            with mock.patch.object(
                stage4_mod.np, "median", side_effect=_spy_median
            ):
                hl_chunked = stage4_mod._fast_hl_2d(
                    test_matrix,
                    max_pair_floats_per_chunk=valid_chunk_budget,
                )
            self.assertTrue(
                stage4_mod.np.array_equal(hl_unchunked, hl_chunked),
                f"Chunked _fast_hl_2d mismatch at budget={valid_chunk_budget}",
            )
            self.assertTrue(len(seen_walsh_shapes) > 0)
            for s in seen_walsh_shapes:
                self.assertEqual(len(s), 2)
                self.assertLessEqual(s[0], expected_max_rows)
                self.assertEqual(s[1], 78)
                self.assertLessEqual(s[0] * s[1], valid_chunk_budget)

        # (b) Budgets smaller than a single row (< 78 pairs for n=12, including budget=1, 3, 77)
        # are rejected with contextual ValueError BEFORE np.triu_indices or Walsh allocation:
        for invalid_small_budget in (1, 3, 77):
            with mock.patch.object(
                stage4_mod.np,
                "triu_indices",
                wraps=stage4_mod.np.triu_indices,
            ) as triu_spy:
                with self.assertRaisesRegex(
                    ValueError,
                    r"single-row Walsh pair count n_pairs=78.*exceeds max_pair_floats_per_chunk",
                ):
                    stage4_mod._fast_hl_2d(
                        test_matrix,
                        max_pair_floats_per_chunk=invalid_small_budget,
                    )
                self.assertEqual(triu_spy.call_count, 0)

        # (c) Tiny cap=3 fixture with n=4 (n_pairs=10 > 3) must reject BEFORE np.triu_indices
        # on 1D, 2D vectorized scalar, and repeated-cluster paths (never creating a (1, 10) Walsh array):
        tiny_scalar_tiers = [[[1.0], [2.0]], [[3.0], [4.0]]]
        tiny_repeated_tiers = [[[1.0, 1.5], [2.0]], [[3.0], [4.0]]]
        idx_1d = (
            stage4_mod.np.asarray([0, 1], dtype=stage4_mod.np.int64),
            stage4_mod.np.asarray([0, 1], dtype=stage4_mod.np.int64),
        )
        idx_2d = (
            stage4_mod.np.asarray([[0, 1], [1, 0]], dtype=stage4_mod.np.int64),
            stage4_mod.np.asarray([[0, 1], [0, 0]], dtype=stage4_mod.np.int64),
        )
        for path_label, call_fn in (
            (
                "_fast_hl_1d_cap3",
                lambda: stage4_mod._fast_hl_1d(
                    [1.0, 2.0, 3.0, 4.0],
                    max_pair_floats_per_chunk=3,
                ),
            ),
            (
                "_fast_hl_2d_cap3",
                lambda: stage4_mod._fast_hl_2d(
                    stage4_mod.np.ones((2, 4), dtype=stage4_mod.np.float64),
                    max_pair_floats_per_chunk=3,
                ),
            ),
            (
                "eval_resamples_1d_cap3",
                lambda: stage4_mod._evaluate_cluster_id_resamples_hl(
                    tiny_scalar_tiers,
                    *idx_1d,
                    max_pair_floats_per_chunk=3,
                ),
            ),
            (
                "eval_resamples_vectorized_cap3",
                lambda: stage4_mod._evaluate_cluster_id_resamples_hl(
                    tiny_scalar_tiers,
                    *idx_2d,
                    max_pair_floats_per_chunk=3,
                ),
            ),
            (
                "eval_resamples_repeated_cap3",
                lambda: stage4_mod._evaluate_cluster_id_resamples_hl(
                    tiny_repeated_tiers,
                    *idx_2d,
                    max_pair_floats_per_chunk=3,
                ),
            ),
        ):
            with self.subTest(tiny_cap3_path=path_label):
                with mock.patch.object(
                    stage4_mod.np,
                    "triu_indices",
                    wraps=stage4_mod.np.triu_indices,
                ) as triu_spy:
                    with self.assertRaisesRegex(
                        ValueError,
                        r"exceeds max_pair_floats_per_chunk=3",
                    ):
                        call_fn()
                    self.assertEqual(triu_spy.call_count, 0)

        # (d) Below / exact / above cap (cap=15: n=4 -> 10 pairs below, n=5 -> 15 pairs exact, n=6 -> 21 pairs above)
        # across scalar and repeated-cluster paths, plus public admission before jackknife allocation:
        self.assertAlmostEqual(
            stage4_mod._fast_hl_1d(
                [-2.0, -1.0, 1.0, 2.0],
                max_pair_floats_per_chunk=15,
            ),
            0.0,
            places=15,
        )
        self.assertAlmostEqual(
            stage4_mod._fast_hl_1d(
                [-2.0, -1.0, 0.0, 1.0, 2.0],
                max_pair_floats_per_chunk=15,
            ),
            0.0,
            places=15,
        )
        with mock.patch.object(
            stage4_mod.np, "triu_indices", wraps=stage4_mod.np.triu_indices
        ) as triu_spy:
            with self.assertRaisesRegex(
                ValueError,
                r"n_pairs=21.*n=6.*exceeds max_pair_floats_per_chunk=15",
            ):
                stage4_mod._fast_hl_1d(
                    [-2.0, -1.0, 0.0, 1.0, 2.0, 3.0],
                    max_pair_floats_per_chunk=15,
                )
            self.assertEqual(triu_spy.call_count, 0)

        # Repeated-cluster path at cap=15 (#1809 / Task 7077):
        # Stratum 0 has [[1.0, 2.0], [3.0]] (n_0=2, max len 2 -> max 4) and Stratum 1 has [[4.0]] (n_1=1, len 1 -> max 1):
        # worst-case resampled n = 4 + 1 = 5 (n_pairs = 15 == 15 -> exact cap admitted!).
        # Selected samples are [1, 2, 1, 2, 4] (15 upper-triangle-with-diagonal Walsh values, exact median 2.0)
        # and [1, 2, 3, 4] (10 upper-triangle-with-diagonal Walsh values, exact median 2.5).
        repeated_exact_cap15 = [[[1.0, 2.0], [3.0]], [[4.0]]]
        res_rep_exact15 = stage4_mod._evaluate_cluster_id_resamples_hl(
            repeated_exact_cap15,
            stage4_mod.np.asarray([[0, 0], [0, 1]], dtype=stage4_mod.np.int64),
            stage4_mod.np.asarray([[0], [0]], dtype=stage4_mod.np.int64),
            max_pair_floats_per_chunk=15,
        )
        self.assertEqual(res_rep_exact15.shape, (2,))
        self.assertEqual(res_rep_exact15.tolist(), [2.0, 2.5])
        # At cap=14, the exact same repeated-cluster call is above cap (15 > 14) and rejected before triu_indices:
        with mock.patch.object(
            stage4_mod.np, "triu_indices", wraps=stage4_mod.np.triu_indices
        ) as triu_spy:
            with self.assertRaisesRegex(
                ValueError,
                r"n_pairs=15.*n=5.*exceeds max_pair_floats_per_chunk=14",
            ):
                stage4_mod._evaluate_cluster_id_resamples_hl(
                    repeated_exact_cap15,
                    stage4_mod.np.asarray(
                        [[0, 0], [0, 1]], dtype=stage4_mod.np.int64
                    ),
                    stage4_mod.np.asarray([[0], [0]], dtype=stage4_mod.np.int64),
                    max_pair_floats_per_chunk=14,
                )
            self.assertEqual(triu_spy.call_count, 0)

        # Public admission before jackknife allocation (both pooled_pairs > cap and worst-case resampled_pairs > cap):
        # In worst_case_expand_strata, pooled_n = 5 (15 pairs <= 15), but T1 has a 2-session cluster [1.0, 2.0]
        # and another cluster [3.0], so resampling T1's 2 clusters can pick [1.0, 2.0] twice -> max_resampled_n = 6 (21 pairs > 15)!
        worst_case_expand_strata = [
            [[1.0, 2.0], [3.0]],
            [[-1.0]],
            [[0.5]],
            [[2.5]],
        ]
        with (
            mock.patch.object(
                stage4_mod, "MAX_BCA_WALSH_PAIR_FLOATS_PER_CHUNK", 15
            ),
            mock.patch.object(
                stage4_mod,
                "_compute_multi_stratum_jackknife_hl",
                wraps=stage4_mod._compute_multi_stratum_jackknife_hl,
            ) as jk_spy,
            mock.patch.object(
                stage4_mod.np, "triu_indices", wraps=stage4_mod.np.triu_indices
            ) as triu_spy,
        ):
            for bad_strata in (sym_strata, worst_case_expand_strata):
                with self.assertRaisesRegex(
                    ValueError,
                    r"exceeds BCa computational support bounds.*max_pair_floats_per_chunk=15",
                ):
                    tier_stratified_bca_jackknife_acceleration(
                        bad_strata,
                        domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                    )
                with self.assertRaisesRegex(
                    ValueError,
                    r"exceeds BCa computational support bounds.*max_pair_floats_per_chunk=15",
                ):
                    tier_stratified_clustered_bca_bootstrap(
                        tier_clusters=bad_strata,
                        domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                        seed=1,
                    )
            self.assertEqual(jk_spy.call_count, 0)
            self.assertEqual(triu_spy.call_count, 0)

        # (e) Default 1,048,576 pair ceiling boundary at n=1447 (1,047,628 pairs <= 1,048,576)
        # vs n=1448 (1,049,076 pairs > 1,048,576) without allocating giant matrices:
        self.assertEqual(
            stage4_mod._validate_bca_walsh_pair_ceiling(1447),
            (1_047_628, 1_048_576),
        )
        with self.assertRaisesRegex(
            ValueError,
            r"n_pairs=1049076 \(for sample size n=1448\) exceeds max_pair_floats_per_chunk=1048576",
        ):
            stage4_mod._validate_bca_walsh_pair_ceiling(1448)

        tiers_1447 = [
            [float(i % 11) for i in range(361)],
            [float(i % 11) for i in range(362)],
            [float(i % 11) for i in range(362)],
            [float(i % 11) for i in range(362)],
        ]
        canon_1447, _ = stage4_mod._canonicalize_synthetic_tier_clusters(
            tiers_1447,
            cluster_repeat_convention=BCA_CLUSTER_REPEAT_CONVENTION_KEEP_ALL_SESSION_ROWS,
        )
        self.assertEqual(
            sum(int(t["cluster_count"]) for t in canon_1447),
            1447,
        )

        tiers_1448 = [
            [float(i % 11) for i in range(362)],
            [float(i % 11) for i in range(362)],
            [float(i % 11) for i in range(362)],
            [float(i % 11) for i in range(362)],
        ]
        with (
            mock.patch.object(
                stage4_mod,
                "_compute_multi_stratum_jackknife_hl",
                wraps=stage4_mod._compute_multi_stratum_jackknife_hl,
            ) as jk_spy_1448,
            mock.patch.object(
                stage4_mod.np, "triu_indices", wraps=stage4_mod.np.triu_indices
            ) as triu_spy_1448,
        ):
            with self.assertRaisesRegex(
                ValueError,
                r"pooled_n=1448, pooled_walsh_pairs=1049076.*max_pair_floats_per_chunk=1048576",
            ):
                tier_stratified_bca_jackknife_acceleration(
                    tiers_1448,
                    domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                )
            with self.assertRaisesRegex(
                ValueError,
                r"pooled_n=1448, pooled_walsh_pairs=1049076.*max_pair_floats_per_chunk=1048576",
            ):
                tier_stratified_clustered_bca_bootstrap(
                    tier_clusters=tiers_1448,
                    domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                    seed=1,
                )
            self.assertEqual(jk_spy_1448.call_count, 0)
            self.assertEqual(triu_spy_1448.call_count, 0)

        # (f) Full 10,000-resample tier_stratified_clustered_bca_bootstrap seeded replay
        # under tight chunk budgets on both sym_strata (n=8, n_pairs=36, budget=72 -> chunk_rows=2)
        # and skew_strata = unequal_strata (n=11, n_pairs=66, budget=132 -> chunk_rows=2):
        skew_strata = unequal_strata
        bca_skew = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=skew_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_TIER_STRATIFIED_CLUSTERED_SCIPY_V1,
            n_resamples=10_000,
            seed=12345,
        )
        self.assertIs(bca_skew["available"], True)

        orig_fast_hl_2d = stage4_mod._fast_hl_2d
        for (
            replay_label,
            strata_fixture,
            ref_receipt,
            replay_seed,
            chunk_cap,
            expected_n,
            expected_pairs,
            expected_jk_shapes,
        ) in (
            (
                "sym_strata_seed_20261128",
                sym_strata,
                bca_seeded_1,
                20261128,
                72,
                8,
                36,
                [(2, 7)] * 4,
            ),
            (
                "skew_strata_seed_12345",
                skew_strata,
                bca_skew,
                12345,
                132,
                11,
                66,
                [(2, 10), (2, 10), (1, 10), (2, 10), (2, 10), (2, 10)],
            ),
        ):
            with self.subTest(chunked_replay=replay_label):
                observed_chunk_shapes: list[tuple[int, int]] = []

                def _spy_fast_hl_2d(
                    mat: Any,
                    *,
                    max_pair_floats_per_chunk: int | None = None,
                ) -> Any:
                    observed_chunk_shapes.append(
                        (int(mat.shape[0]), int(mat.shape[1]))
                    )
                    return orig_fast_hl_2d(
                        mat,
                        max_pair_floats_per_chunk=max_pair_floats_per_chunk,
                    )

                with (
                    mock.patch.object(
                        stage4_mod,
                        "MAX_BCA_WALSH_PAIR_FLOATS_PER_CHUNK",
                        chunk_cap,
                    ),
                    mock.patch.object(
                        stage4_mod, "_fast_hl_2d", side_effect=_spy_fast_hl_2d
                    ),
                ):
                    bca_chunked_replay = tier_stratified_clustered_bca_bootstrap(
                        tier_clusters=strata_fixture,
                        domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                        bca_convention=BCA_METHOD_TIER_STRATIFIED_CLUSTERED_SCIPY_V1,
                        n_resamples=10_000,
                        seed=replay_seed,
                    )
                # Every observed _fast_hl_2d call (both bootstrap width n and SciPy delete-one jackknife width n-1)
                # must strictly obey the per-chunk Walsh pair ceiling rows * cols * (cols + 1) // 2 <= chunk_cap:
                self.assertTrue(
                    all(
                        1 <= rows <= 2
                        and rows * (cols * (cols + 1) // 2) <= chunk_cap
                        for rows, cols in observed_chunk_shapes
                    )
                )
                bootstrap_chunk_shapes = [
                    s for s in observed_chunk_shapes if s[1] == expected_n
                ]
                jackknife_chunk_shapes = [
                    s for s in observed_chunk_shapes if s[1] == expected_n - 1
                ]
                # Bootstrap resamples: 10,000 draws of width expected_n in 5,000 two-row chunks (2 * expected_pairs == chunk_cap):
                self.assertEqual(len(bootstrap_chunk_shapes), 5000)
                self.assertEqual(
                    bootstrap_chunk_shapes, [(2, expected_n)] * 5000
                )
                self.assertEqual(
                    sum(rows for rows, _ in bootstrap_chunk_shapes), 10_000
                )
                self.assertEqual(2 * expected_pairs, chunk_cap)
                # SciPy BCa delete-one jackknife calls: width expected_n - 1 across the 4 strata totaling expected_n rows:
                self.assertEqual(jackknife_chunk_shapes, expected_jk_shapes)
                self.assertEqual(
                    sum(rows for rows, _ in jackknife_chunk_shapes), expected_n
                )
                # Complete ordered call sequence: 5,000 bootstrap chunks followed by the stratum delete-one jackknife chunks:
                self.assertEqual(
                    observed_chunk_shapes,
                    [(2, expected_n)] * 5000 + expected_jk_shapes,
                )
                self.assertEqual(
                    bca_chunked_replay["point_estimate"],
                    ref_receipt["point_estimate"],
                )
                self.assertEqual(
                    bca_chunked_replay["ci_low"], ref_receipt["ci_low"]
                )
                self.assertEqual(
                    bca_chunked_replay["ci_high"], ref_receipt["ci_high"]
                )
                self.assertEqual(
                    bca_chunked_replay["z0_bias"], ref_receipt["z0_bias"]
                )
                self.assertEqual(
                    bca_chunked_replay["acceleration_a"],
                    ref_receipt["acceleration_a"],
                )
                self.assertEqual(
                    bca_chunked_replay["standard_error"],
                    ref_receipt["standard_error"],
                )
                self.assertEqual(
                    bca_chunked_replay["bias_percentile"],
                    ref_receipt["bias_percentile"],
                )
                self.assertEqual(
                    bca_chunked_replay["alpha_1_adjusted"],
                    ref_receipt["alpha_1_adjusted"],
                )
                self.assertEqual(
                    bca_chunked_replay["alpha_2_adjusted"],
                    ref_receipt["alpha_2_adjusted"],
                )
                self.assertEqual(
                    bca_chunked_replay["delete_one_estimates_by_tier"],
                    ref_receipt["delete_one_estimates_by_tier"],
                )
                self.assertEqual(
                    bca_chunked_replay["delete_one_estimates_flat"],
                    ref_receipt["delete_one_estimates_flat"],
                )

        # (g) Oversized sample count (> MAX_WALSH_PAIR_SAMPLE_SIZE = 4096) fails closed before Walsh allocation:
        with self.assertRaisesRegex(
            ValueError, r"MAX_WALSH_PAIR_SAMPLE_SIZE=4096"
        ):
            stage4_mod._fast_hl_2d(
                stage4_mod.np.zeros((2, MAX_WALSH_PAIR_SAMPLE_SIZE + 1))
            )
        oversized_tiers = [
            [[float(i % 7)] for i in range(1025)],
            [[float(i % 7)] for i in range(1025)],
            [[float(i % 7)] for i in range(1025)],
            [[float(i % 7)] for i in range(1025)],
        ]
        with self.assertRaisesRegex(
            ValueError, r"MAX_WALSH_PAIR_SAMPLE_SIZE=4096"
        ):
            tier_stratified_bca_jackknife_acceleration(
                oversized_tiers,
                domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            )
        with self.assertRaisesRegex(
            ValueError, r"MAX_WALSH_PAIR_SAMPLE_SIZE=4096"
        ):
            tier_stratified_clustered_bca_bootstrap(
                tier_clusters=oversized_tiers,
                domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                seed=1,
            )
        # Worst-case resampled expansion exceeding 4096 via multi-session cluster is also rejected upfront:
        oversized_resample_expansion_tiers = [
            [[0.1] * 2100, [0.2]],
            [[-0.1, -0.2]],
            [[0.3, 0.4]],
            [[0.5, 0.6]],
        ]
        with self.assertRaisesRegex(
            ValueError, r"MAX_WALSH_PAIR_SAMPLE_SIZE=4096"
        ):
            tier_stratified_clustered_bca_bootstrap(
                tier_clusters=oversized_resample_expansion_tiers,
                domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                seed=1,
            )

        # 10. #1701 scale-invariant anchored jackknife acceleration, unequal repeat fixture (5301),
        # overflow/cancellation-free repeat & jackknife means, and scaled sample standard error:
        # (a) Exact normalized and raw moment diagnostics on PRIMARY 5262 unequal_strata:
        self.assertEqual(
            jk_unequal["jackknife_moment_normalization_convention"],
            BCA_JACKKNIFE_MOMENT_NORMALIZATION_CONVENTION,
        )
        self.assertEqual(jk_unequal["jackknife_moment_scale_d"], 0.5)
        self.assertAlmostEqual(
            jk_unequal["within_stratum_normalized_cubic_sum"],
            -16.0 / 243.0,
            places=15,
        )
        self.assertAlmostEqual(
            jk_unequal["within_stratum_normalized_square_sum"],
            425.0 / 432.0,
            places=15,
        )
        self.assertIs(jk_unequal["raw_moments_representable_in_float64"], True)
        self.assertIsNone(jk_unequal["raw_moments_unavailable_reason"])

        # (b) Report 5301 / Planner 5325 unequal-repeat-counts fixture:
        repeat_5301_strata = [
            [[-8.0, -8.0], [-6.0]],
            [[-4.0, -4.0, -4.0], [-1.0], [0.0, 0.0]],
            [[2.0], [3.0, 3.0], [7.0], [9.0, 9.0]],
            [[10.0, 10.0, 10.0], [12.0]],
        ]
        jk_rep_5301_keep = tier_stratified_bca_jackknife_acceleration(
            repeat_5301_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            cluster_repeat_convention=BCA_CLUSTER_REPEAT_CONVENTION_KEEP_ALL_SESSION_ROWS,
        )
        jk_rep_5301_mean = tier_stratified_bca_jackknife_acceleration(
            repeat_5301_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            cluster_repeat_convention=BCA_CLUSTER_REPEAT_CONVENTION_WITHIN_CLUSTER_MEAN,
        )
        self.assertIs(jk_rep_5301_keep["available"], True)
        self.assertAlmostEqual(
            jk_rep_5301_keep["acceleration_a"],
            0.018825618365898196,
            places=15,
        )
        self.assertIs(jk_rep_5301_mean["available"], True)
        self.assertAlmostEqual(
            jk_rep_5301_mean["acceleration_a"],
            -0.011246171027801429,
            places=15,
        )

        # (c) Positive scaling invariance (1e110, 1e-110, 1e154, 1e-162, 1e-200, 1e-300)
        # and negative scaling sign reversal (-1.0, -1e110, -1e-110, -1e-200) on unequal_strata (#1701 comment 7251918637):
        # Derive exact expected raw/normalized moments and acceleration independently in Fraction
        # from the actual retained finite delete-one operands (single common D and weights (n_j - 1) / n_j):
        def _independent_fraction_jackknife_oracle(
            del_one_by_tier: dict[str, list[float]],
        ) -> dict[str, Any]:
            tier_devs: list[tuple[int, list[Fraction]]] = []
            for tid in ("T1", "T2", "T3", "T4"):
                t_vals = [Fraction(float(v)) for v in del_one_by_tier[tid]]
                anchor = t_vals[0]
                tier_devs.append((len(t_vals), [v - anchor for v in t_vals]))
            d_common = max(
                (abs(d) for _, devs in tier_devs for d in devs),
                default=Fraction(0),
            )
            q_norm_f = Fraction(0)
            c_norm_f = Fraction(0)
            for n_j, devs in tier_devs:
                n_f = Fraction(n_j)
                w_factor = Fraction(n_j - 1, n_j)
                m_dev = sum(devs, Fraction(0)) / n_f
                for d_ji in devs:
                    w_ji = w_factor * (m_dev - d_ji) / d_common
                    q_norm_f += w_ji * w_ji
                    c_norm_f += w_ji * w_ji * w_ji
            q_raw_f = (d_common * d_common) * q_norm_f
            c_raw_f = (d_common * d_common * d_common) * c_norm_f
            norm_q_fl = float(q_norm_f)
            norm_c_fl = float(c_norm_f)
            a_fl = float(
                c_norm_f
                / (Fraction(6) * q_norm_f * Fraction(math.sqrt(norm_q_fl)))
            )
            return {
                "scale_d": float(d_common),
                "norm_q": norm_q_fl,
                "norm_c": norm_c_fl,
                "q_raw_frac": q_raw_f,
                "c_raw_frac": c_raw_f,
                "acceleration_a": a_fl,
            }

        expected_unequal_a = -0.011246171027801429
        for pos_scale, exp_sq_none, exp_cub_none, exp_reason_substr in (
            (1e110, False, True, "raw_cubic_sum_overflow_in_float64"),
            (1e-110, False, True, "raw_cubic_sum_underflow_to_zero_in_float64"),
            (1e154, False, True, "raw_cubic_sum_overflow_in_float64"),
            (
                1e-162,
                True,
                True,
                "raw_cubic_and_square_sums_underflow_to_zero_in_float64",
            ),
            (
                1e-200,
                True,
                True,
                "raw_cubic_and_square_sums_underflow_to_zero_in_float64",
            ),
            (
                1e-300,
                True,
                True,
                "raw_cubic_and_square_sums_underflow_to_zero_in_float64",
            ),
        ):
            with self.subTest(pos_scale=pos_scale):
                scaled_strata = [
                    [float(v * pos_scale) for v in tier]
                    for tier in unequal_strata
                ]
                jk_scaled = tier_stratified_bca_jackknife_acceleration(
                    scaled_strata,
                    domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                )
                oracle_pos = _independent_fraction_jackknife_oracle(
                    jk_scaled["delete_one_estimates_by_tier"]
                )
                self.assertIs(jk_scaled["available"], True)
                self.assertIs(jk_scaled["zero_jackknife_denominator"], False)
                self.assertEqual(
                    jk_scaled["jackknife_moment_scale_d"],
                    oracle_pos["scale_d"],
                )
                self.assertEqual(
                    jk_scaled["within_stratum_normalized_cubic_sum"],
                    oracle_pos["norm_c"],
                )
                self.assertEqual(
                    jk_scaled["within_stratum_normalized_square_sum"],
                    oracle_pos["norm_q"],
                )
                self.assertEqual(
                    jk_scaled["acceleration_a"],
                    oracle_pos["acceleration_a"],
                )
                self.assertAlmostEqual(
                    jk_scaled["acceleration_a"],
                    expected_unequal_a,
                    places=14,
                )
                self.assertAlmostEqual(
                    jk_scaled["within_stratum_normalized_cubic_sum"],
                    -16.0 / 243.0,
                    places=14,
                )
                self.assertAlmostEqual(
                    jk_scaled["within_stratum_normalized_square_sum"],
                    425.0 / 432.0,
                    places=14,
                )
                self.assertIs(
                    jk_scaled["raw_moments_representable_in_float64"], False
                )
                self.assertIn(
                    exp_reason_substr,
                    str(jk_scaled["raw_moments_unavailable_reason"]),
                )
                if exp_cub_none:
                    self.assertIsNone(
                        jk_scaled["within_stratum_scaled_cubic_sum"]
                    )
                else:
                    self.assertEqual(
                        jk_scaled["within_stratum_scaled_cubic_sum"],
                        float(oracle_pos["c_raw_frac"]),
                    )
                if exp_sq_none:
                    self.assertIsNone(
                        jk_scaled["within_stratum_scaled_square_sum"]
                    )
                else:
                    self.assertEqual(
                        jk_scaled["within_stratum_scaled_square_sum"],
                        float(oracle_pos["q_raw_frac"]),
                    )
                    self.assertGreater(
                        jk_scaled["within_stratum_scaled_square_sum"], 0.0
                    )

        for neg_scale in (-1.0, -1e110, -1e-110, -1e-200):
            with self.subTest(neg_scale=neg_scale):
                neg_strata = [
                    [float(v * neg_scale) for v in tier]
                    for tier in unequal_strata
                ]
                jk_neg = tier_stratified_bca_jackknife_acceleration(
                    neg_strata,
                    domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                )
                oracle_neg = _independent_fraction_jackknife_oracle(
                    jk_neg["delete_one_estimates_by_tier"]
                )
                self.assertIs(jk_neg["available"], True)
                self.assertIs(jk_neg["zero_jackknife_denominator"], False)
                self.assertEqual(
                    jk_neg["jackknife_moment_scale_d"],
                    oracle_neg["scale_d"],
                )
                self.assertEqual(
                    jk_neg["within_stratum_normalized_cubic_sum"],
                    oracle_neg["norm_c"],
                )
                self.assertEqual(
                    jk_neg["within_stratum_normalized_square_sum"],
                    oracle_neg["norm_q"],
                )
                self.assertEqual(
                    jk_neg["acceleration_a"],
                    oracle_neg["acceleration_a"],
                )
                self.assertGreater(jk_neg["acceleration_a"], 0.0)
                self.assertAlmostEqual(
                    jk_neg["acceleration_a"],
                    -expected_unequal_a,
                    places=14,
                )
                self.assertAlmostEqual(
                    jk_neg["within_stratum_normalized_cubic_sum"],
                    16.0 / 243.0,
                    places=14,
                )
                self.assertAlmostEqual(
                    jk_neg["within_stratum_normalized_square_sum"],
                    425.0 / 432.0,
                    places=14,
                )

        # (d) Genuine constant within-stratum jackknife (including [[1, 1], [5, 5]] where values differ
        # between strata) remains unavailable_zero_jackknife_denominator with scale_d == 0.0:
        for const_fixture in (
            [[1.0, 1.0], [5.0, 5.0]],
            [[1.0, 1.0], [2.0, 2.0], [3.0, 3.0], [4.0, 4.0]],
        ):
            with self.subTest(const_fixture=const_fixture):
                jk_deg = tier_stratified_bca_jackknife_acceleration(
                    const_fixture,
                    domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                )
                self.assertIs(jk_deg["available"], False)
                self.assertEqual(
                    jk_deg["jackknife_status"],
                    "unavailable_zero_jackknife_denominator",
                )
                self.assertIs(jk_deg["zero_jackknife_denominator"], True)
                self.assertIsNone(jk_deg["acceleration_a"])
                self.assertEqual(jk_deg["jackknife_moment_scale_d"], 0.0)
                self.assertEqual(
                    jk_deg["within_stratum_scaled_cubic_sum"], 0.0
                )
                self.assertEqual(
                    jk_deg["within_stratum_scaled_square_sum"], 0.0
                )
                self.assertIs(
                    jk_deg["raw_moments_representable_in_float64"], True
                )

        # (e) Large finite repeat means ([8e307]*3), near-bound jackknife input ([7e307, 8e307, 8.5e307]),
        # cancellation ([8e307, -8e307, 1e-307]), and repeated minimum subnormal mean ([math.ulp(0.0)]*3):
        self.assertEqual(
            stage4_mod._stable_finite_mean([8e307, 8e307, 8e307]),
            8e307,
        )
        self.assertAlmostEqual(
            stage4_mod._stable_finite_mean([7e307, 8e307, 8.5e307]),
            7.833333333333333e307,
            places=15,
        )
        self.assertEqual(
            stage4_mod._stable_finite_mean([8e307, -8e307, 1e-307]),
            float(1e-307 / 3.0),
        )
        min_subnormal = math.ulp(0.0)
        self.assertEqual(
            stage4_mod._stable_finite_mean([min_subnormal] * 3),
            min_subnormal,
        )

        near_bound_strata = [
            [[8e307, 8e307, 8e307], [7e307], [8.5e307]],
            [[7e307, 8e307, 8.5e307], [7.5e307]],
            [[6e307], [7e307], [8e307]],
            [[7.5e307], [8.5e307]],
        ]
        jk_near_bound_mean = tier_stratified_bca_jackknife_acceleration(
            near_bound_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            cluster_repeat_convention=BCA_CLUSTER_REPEAT_CONVENTION_WITHIN_CLUSTER_MEAN,
        )
        self.assertIs(jk_near_bound_mean["available"], True)
        self.assertEqual(
            jk_near_bound_mean["tiers"][0]["clusters"][1]["effective_values"],
            [8e307],
        )
        self.assertTrue(
            all(
                math.isfinite(m)
                for m in jk_near_bound_mean[
                    "within_stratum_jackknife_means"
                ].values()
            )
        )
        self.assertTrue(math.isfinite(jk_near_bound_mean["acceleration_a"]))

        cancel_repeat_strata = [
            [[8e307, -8e307, 1e-307], [2e-307]],
            [[-1e-307], [3e-307]],
            [[min_subnormal, min_subnormal, min_subnormal], [2.0 * min_subnormal]],
            [[4e-307], [5e-307]],
        ]
        jk_cancel_mean = tier_stratified_bca_jackknife_acceleration(
            cancel_repeat_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            cluster_repeat_convention=BCA_CLUSTER_REPEAT_CONVENTION_WITHIN_CLUSTER_MEAN,
        )
        self.assertIs(jk_cancel_mean["available"], True)
        self.assertEqual(
            jk_cancel_mean["tiers"][0]["clusters"][0]["effective_values"],
            [float(1e-307 / 3.0)],
        )
        self.assertEqual(
            jk_cancel_mean["tiers"][2]["clusters"][0]["effective_values"],
            [min_subnormal],
        )

        # (f) Balanced ±1e200 and ±1e-200 standard errors in fixed-draw BCa mode (plus subnormal SE underflow):
        sd_factor = math.sqrt(10_000.0 / 9999.0)
        for se_scale in (1e200, 1e-200):
            with self.subTest(se_scale=se_scale):
                scaled_sym = [
                    [float(v * se_scale) for v in tier] for tier in sym_strata
                ]
                balanced_draws = [-float(se_scale)] * 5000 + [
                    float(se_scale)
                ] * 5000
                bca_se = tier_stratified_clustered_bca_bootstrap(
                    tier_clusters=scaled_sym,
                    domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
                    bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
                    n_resamples=10_000,
                    precomputed_bootstrap_distribution=balanced_draws,
                )
                self.assertIs(bca_se["available"], True)
                self.assertIsNone(bca_se["standard_error_unavailable_reason"])
                self.assertIsNotNone(bca_se["standard_error"])
                self.assertTrue(math.isfinite(bca_se["standard_error"]))
                self.assertGreater(bca_se["standard_error"], 0.0)
                self.assertAlmostEqual(
                    bca_se["standard_error"] / se_scale,
                    sd_factor,
                    places=15,
                )

        # Unrepresentable positive standard error ([-min_subnormal] + [0.0]*9998 + [min_subnormal] -> true SD ≈ 7e-326 underflows to 0.0)
        # produces truthful unavailability rather than a false 0.0 standard_error:
        se_val_uf, se_reason_uf = (
            stage4_mod._stable_sample_standard_deviation_1d(
                [0.0] * 9999 + [min_subnormal]
            )
        )
        self.assertIsNone(se_val_uf)
        self.assertEqual(
            se_reason_uf,
            "bootstrap_standard_error_underflow_to_zero_in_float64",
        )
        bca_se_uf = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=sym_strata,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            n_resamples=10_000,
            precomputed_bootstrap_distribution=[-min_subnormal]
            + [0.0] * 9998
            + [min_subnormal],
        )
        self.assertIs(bca_se_uf["available"], False)
        self.assertEqual(
            bca_se_uf["interval_status"],
            "unavailable_nonrepresentable_standard_error",
        )
        self.assertIsNone(bca_se_uf["standard_error"])
        self.assertEqual(
            bca_se_uf["standard_error_unavailable_reason"],
            "bootstrap_standard_error_underflow_to_zero_in_float64",
        )
        self.assertIsNone(bca_se_uf["ci_low"])
        self.assertIsNone(bca_se_uf["ci_high"])
        # Meanwhile, balanced ±min_subnormal across 10,000 draws has SD ≈ min_subnormal * sqrt(10000/9999) == min_subnormal > 0:
        se_val_sub, se_reason_sub = (
            stage4_mod._stable_sample_standard_deviation_1d(
                [-min_subnormal] * 5000 + [min_subnormal] * 5000
            )
        )
        self.assertEqual(se_val_sub, min_subnormal)
        self.assertIsNone(se_reason_sub)

        # (g) #1701 comment 7251793996 / Task 5372 residual P2 verification:
        # (g.1) Representable raw squared moment when intermediate D^2 overflows float64:
        # T1 = [-7.5e153, 7.5e153] -> D = 1.5e154 (D^2 = 2.25e308 > float_max), Q_norm = 0.125,
        # exact Q_raw = D^2 * Q_norm = 2.8125000000000005e307 (representable!):
        jk_d2_overflow_t1 = tier_stratified_bca_jackknife_acceleration(
            [[-7.5e153, 7.5e153]],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertIs(jk_d2_overflow_t1["available"], True)
        self.assertEqual(jk_d2_overflow_t1["jackknife_moment_scale_d"], 1.5e154)
        self.assertEqual(
            jk_d2_overflow_t1["within_stratum_normalized_square_sum"], 0.125
        )
        self.assertEqual(
            jk_d2_overflow_t1["within_stratum_scaled_square_sum"],
            2.8125000000000005e307,
        )
        self.assertEqual(
            jk_d2_overflow_t1["within_stratum_scaled_cubic_sum"], 0.0
        )
        self.assertEqual(jk_d2_overflow_t1["acceleration_a"], 0.0)
        self.assertIs(
            jk_d2_overflow_t1["raw_moments_representable_in_float64"], True
        )
        self.assertIsNone(jk_d2_overflow_t1["raw_moments_unavailable_reason"])

        # Unequal-strata fixture scaled by 2.7e154 -> D = 1.35e154 (D^2 = 1.8225e308 > float_max),
        # Q_norm = 425 / 432 -> exact Q_raw = 1.7929687500000006e308 (representable!):
        unequal_2_7e154 = [
            [float(v * 2.7e154) for v in tier] for tier in unequal_strata
        ]
        jk_unequal_2_7e154 = tier_stratified_bca_jackknife_acceleration(
            unequal_2_7e154,
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertIs(jk_unequal_2_7e154["available"], True)
        self.assertEqual(
            jk_unequal_2_7e154["within_stratum_scaled_square_sum"],
            1.7929687500000006e308,
        )
        self.assertIsNone(
            jk_unequal_2_7e154["within_stratum_scaled_cubic_sum"]
        )
        self.assertIs(
            jk_unequal_2_7e154["raw_moments_representable_in_float64"], False
        )
        self.assertEqual(
            jk_unequal_2_7e154["raw_moments_unavailable_reason"],
            "raw_cubic_sum_overflow_in_float64",
        )
        self.assertAlmostEqual(
            jk_unequal_2_7e154["acceleration_a"],
            expected_unequal_a,
            places=15,
        )

        # (g.2) Exact centered moment formation preserving small asymmetry against large opposing delete-one estimates:
        # T1 = [-1e150, 0, 1, 1e150] -> delete-one [2.5e149, 0.5, 0.0, -2.5e149], mean = 0.125, D = 5e149,
        # exact C_raw = 1.9775390625e298, C_norm = 1.58203125e-151, a = 1.767766952966369e-151:
        jk_asym_pos = tier_stratified_bca_jackknife_acceleration(
            [[-1e150, 0.0, 1.0, 1e150]],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertIs(jk_asym_pos["available"], True)
        self.assertEqual(
            jk_asym_pos["delete_one_estimates_by_tier"]["S01"],
            [2.5e149, 0.5, 0.0, -2.5e149],
        )
        self.assertEqual(
            jk_asym_pos["within_stratum_jackknife_means"]["S01"],
            0.125,
        )
        self.assertEqual(jk_asym_pos["jackknife_moment_scale_d"], 5e149)
        self.assertEqual(
            jk_asym_pos["within_stratum_normalized_square_sum"], 0.28125
        )
        self.assertAlmostEqual(
            jk_asym_pos["within_stratum_normalized_cubic_sum"]
            / 1.58203125e-151,
            1.0,
            places=15,
        )
        self.assertAlmostEqual(
            jk_asym_pos["within_stratum_scaled_cubic_sum"] / 1.9775390625e298,
            1.0,
            places=15,
        )
        self.assertGreater(jk_asym_pos["acceleration_a"], 0.0)
        self.assertAlmostEqual(
            jk_asym_pos["acceleration_a"] / 1.767766952966369e-151,
            1.0,
            places=15,
        )
        self.assertIs(
            jk_asym_pos["raw_moments_representable_in_float64"], True
        )
        self.assertIsNone(jk_asym_pos["raw_moments_unavailable_reason"])

        # Sign-reflected counterpart [-1e150, -1, 0, 1e150] -> delete-one [2.5e149, 0.0, -0.5, -2.5e149], mean = -0.125:
        jk_asym_neg = tier_stratified_bca_jackknife_acceleration(
            [[-1e150, -1.0, 0.0, 1e150]],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertIs(jk_asym_neg["available"], True)
        self.assertEqual(
            jk_asym_neg["delete_one_estimates_by_tier"]["S01"],
            [2.5e149, 0.0, -0.5, -2.5e149],
        )
        self.assertEqual(
            jk_asym_neg["within_stratum_jackknife_means"]["S01"],
            -0.125,
        )
        self.assertAlmostEqual(
            jk_asym_neg["within_stratum_normalized_cubic_sum"]
            / (-1.58203125e-151),
            1.0,
            places=15,
        )
        self.assertAlmostEqual(
            jk_asym_neg["within_stratum_scaled_cubic_sum"]
            / (-1.9775390625e298),
            1.0,
            places=15,
        )
        self.assertLess(jk_asym_neg["acceleration_a"], 0.0)
        self.assertAlmostEqual(
            jk_asym_neg["acceleration_a"] / (-1.767766952966369e-151),
            1.0,
            places=15,
        )

        # Higher-scale asymmetric cancellation [-1e160, 0, 1, 1e160] where C_raw ≈ 1.9775e318 overflows float64
        # while C_norm ≈ 1.58203125e-161 and acceleration ≈ 1.767766952966369e-161 remain representable:
        jk_asym_160 = tier_stratified_bca_jackknife_acceleration(
            [[-1e160, 0.0, 1.0, 1e160]],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertIs(jk_asym_160["available"], True)
        self.assertIsNone(jk_asym_160["within_stratum_scaled_cubic_sum"])
        self.assertIsNone(jk_asym_160["within_stratum_scaled_square_sum"])
        self.assertIs(
            jk_asym_160["raw_moments_representable_in_float64"], False
        )
        self.assertEqual(
            jk_asym_160["raw_moments_unavailable_reason"],
            "raw_cubic_and_square_sums_overflow_in_float64",
        )
        self.assertAlmostEqual(
            jk_asym_160["within_stratum_normalized_cubic_sum"]
            / 1.58203125e-161,
            1.0,
            places=15,
        )
        self.assertAlmostEqual(
            jk_asym_160["acceleration_a"] / 1.767766952966369e-161,
            1.0,
            places=15,
        )

        # (g.3) #1701 comment 7251899632 P3 diagnostic metadata leaf:
        # Witness 1: T1 = [-1e150, -1e-200, 0, 1e150] -> raw C = -1.9775390625e98 and raw Q = 7.03125e298
        # are BOTH representable (raw_moments_representable_in_float64=True, raw_moments_unavailable_reason=None),
        # while normalized C and acceleration a genuinely underflow (separate reason fields):
        jk_meta_w1 = tier_stratified_bca_jackknife_acceleration(
            [[-1e150, -1e-200, 0.0, 1e150]],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertIs(jk_meta_w1["available"], False)
        self.assertEqual(
            jk_meta_w1["jackknife_status"],
            "unavailable_nonrepresentable_jackknife_acceleration",
        )
        self.assertAlmostEqual(
            jk_meta_w1["within_stratum_scaled_cubic_sum"]
            / (-1.9775390625e98),
            1.0,
            places=15,
        )
        self.assertAlmostEqual(
            jk_meta_w1["within_stratum_scaled_square_sum"] / 7.03125e298,
            1.0,
            places=15,
        )
        self.assertIs(
            jk_meta_w1["raw_moments_representable_in_float64"], True
        )
        self.assertIsNone(jk_meta_w1["raw_moments_unavailable_reason"])
        self.assertIsNone(jk_meta_w1["within_stratum_normalized_cubic_sum"])
        self.assertEqual(
            jk_meta_w1["normalized_cubic_sum_unavailable_reason"],
            "normalized_cubic_sum_underflow_to_zero_in_float64",
        )
        self.assertEqual(
            jk_meta_w1["within_stratum_normalized_square_sum"], 0.28125
        )
        self.assertIsNone(
            jk_meta_w1["normalized_square_sum_unavailable_reason"]
        )
        self.assertIsNone(jk_meta_w1["acceleration_a"])
        self.assertEqual(
            jk_meta_w1["jackknife_acceleration_unavailable_reason"],
            "jackknife_acceleration_a_underflow_to_zero_in_float64",
        )

        bca_meta_w1 = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=[[-1e150, -1e-200, 0.0, 1e150]],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            n_resamples=10_000,
            precomputed_bootstrap_distribution=[0.0] * 10_000,
        )
        self.assertIs(bca_meta_w1["available"], False)
        self.assertEqual(
            bca_meta_w1["interval_status"],
            "unavailable_nonrepresentable_jackknife_acceleration",
        )
        self.assertEqual(
            bca_meta_w1["unavailable_reason"],
            "jackknife_acceleration_a_underflow_to_zero_in_float64",
        )
        self.assertIs(
            bca_meta_w1["raw_moments_representable_in_float64"], True
        )
        self.assertIsNone(bca_meta_w1["raw_moments_unavailable_reason"])
        self.assertEqual(
            bca_meta_w1["normalized_cubic_sum_unavailable_reason"],
            "normalized_cubic_sum_underflow_to_zero_in_float64",
        )
        self.assertEqual(
            bca_meta_w1["jackknife_acceleration_unavailable_reason"],
            "jackknife_acceleration_a_underflow_to_zero_in_float64",
        )

        # Witness 2: T1 = [-1e200, -1e-200, 0, 1e200] -> raw Q overflows float64 (raw_square_sum_overflow_in_float64),
        # while acceleration underflow is still reported as the interval unavailable_reason without masking:
        jk_meta_w2 = tier_stratified_bca_jackknife_acceleration(
            [[-1e200, -1e-200, 0.0, 1e200]],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        )
        self.assertIs(jk_meta_w2["available"], False)
        self.assertEqual(
            jk_meta_w2["jackknife_status"],
            "unavailable_nonrepresentable_jackknife_acceleration",
        )
        self.assertIsNone(jk_meta_w2["within_stratum_scaled_square_sum"])
        self.assertIs(
            jk_meta_w2["raw_moments_representable_in_float64"], False
        )
        self.assertEqual(
            jk_meta_w2["raw_moments_unavailable_reason"],
            "raw_square_sum_overflow_in_float64",
        )
        self.assertEqual(
            jk_meta_w2["normalized_cubic_sum_unavailable_reason"],
            "normalized_cubic_sum_underflow_to_zero_in_float64",
        )
        self.assertEqual(
            jk_meta_w2["jackknife_acceleration_unavailable_reason"],
            "jackknife_acceleration_a_underflow_to_zero_in_float64",
        )

        bca_meta_w2 = tier_stratified_clustered_bca_bootstrap(
            tier_clusters=[[-1e200, -1e-200, 0.0, 1e200]],
            domain=NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
            bca_convention=BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
            n_resamples=10_000,
            precomputed_bootstrap_distribution=[0.0] * 10_000,
        )
        self.assertIs(bca_meta_w2["available"], False)
        self.assertEqual(
            bca_meta_w2["interval_status"],
            "unavailable_nonrepresentable_jackknife_acceleration",
        )
        self.assertEqual(
            bca_meta_w2["unavailable_reason"],
            "jackknife_acceleration_a_underflow_to_zero_in_float64",
        )
        self.assertEqual(
            bca_meta_w2["raw_moments_unavailable_reason"],
            "raw_square_sum_overflow_in_float64",
        )
        self.assertEqual(
            bca_meta_w2["jackknife_acceleration_unavailable_reason"],
            "jackknife_acceleration_a_underflow_to_zero_in_float64",
        )

    def test_14_natural_cubic_spline_basis_and_projection_guards(self) -> None:
        """Verify 6-knot natural cubic cardinal spline basis at (0.9, 1.5, 1.7, 2.8, 3.0, 3.5) Å, independent Fraction tridiagonal oracle, partition of unity, B(x)*knots=x, zero endpoint second derivatives, linear tail continuation, linear response reproduction, and rank-deficient / invalid input rejection (Task 5216)."""
        knots = list(U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM)
        self.assertEqual(knots, [0.9, 1.5, 1.7, 2.8, 3.0, 3.5])

        # 1. Cardinal basis B(knots) = I_6 and zero endpoint second derivatives at 0.9 and 3.5:
        knot_res = natural_cubic_spline_basis(
            knots,
            spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
        )
        self.assertEqual(knot_res["registration_status"], REGISTRATION_STATUS)
        for flag in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "live_inference_authorized",
            "live_spline_model_selected",
            "interpolates_study_outcomes",
        ):
            self.assertIs(knot_res[flag], False)
        self.assertIsNone(knot_res["selected_identifier"])
        self.assertIs(
            knot_res["natural_boundary_second_derivative_zero"], True
        )
        self.assertIs(knot_res["explicit_linear_tail_continuation"], True)
        self.assertIs(
            knot_res["scipy_cubic_spline_extrapolate_false_verified"], True
        )
        self.assertEqual(
            knot_res["boundary_knots_angstrom"],
            [0.9, 3.5],
        )
        self.assertEqual(
            knot_res["interior_knots_angstrom"],
            [1.5, 1.7, 2.8, 3.0],
        )
        self.assertEqual(knot_res["faq_derived_knot_angstrom"], 1.7)
        self.assertEqual(
            knot_res["point_regions"],
            [
                "left_boundary_knot",
                "interior_knot",
                "interior_knot",
                "interior_knot",
                "interior_knot",
                "right_boundary_knot",
            ],
        )
        self.assertEqual(knot_res["design_matrix_rank"], 6)
        self.assertIs(knot_res["design_matrix_full_column_rank"], True)

        for i in range(6):
            for j in range(6):
                expected_ij = 1.0 if i == j else 0.0
                self.assertEqual(knot_res["basis_matrix"][i][j], expected_ij)

        # Endpoint second derivatives at boundary knots 0.9 (index 0) and 3.5 (index 5) are identically 0.0:
        self.assertEqual(knot_res["second_derivative_matrix"][0], [0.0] * 6)
        self.assertEqual(knot_res["second_derivative_matrix"][5], [0.0] * 6)
        self.assertEqual(
            knot_res["knot_second_derivative_matrix"][0], [0.0] * 6
        )
        self.assertEqual(
            knot_res["knot_second_derivative_matrix"][5], [0.0] * 6
        )

        # 2. Independent exact Fraction Cramer-rule oracle across all 6 knots and 13 tail/knot/interior coordinates
        # (#1705: never call the production solver; verify all knot and interior derivative matrix entries):
        oracle_coords = [
            0.75,
            0.9,
            1.2,
            1.5,
            1.6,
            1.7,
            2.25,
            2.8,
            2.9,
            3.0,
            3.25,
            3.5,
            4.0,
        ]
        grid_res = natural_cubic_spline_basis(
            oracle_coords,
            spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
        )
        knot_fracs = [Fraction(str(k)) for k in knots]
        h_f = [knot_fracs[i + 1] - knot_fracs[i] for i in range(5)]

        def _det_4x4_fraction(mat: list[list[Fraction]]) -> Fraction:
            total = Fraction(0)
            for perm in itertools.permutations(range(4)):
                inversions = sum(
                    1
                    for a in range(4)
                    for b in range(a + 1, 4)
                    if perm[a] > perm[b]
                )
                sign = Fraction(-1) if (inversions % 2 == 1) else Fraction(1)
                term = sign
                for r_idx in range(4):
                    term *= mat[r_idx][perm[r_idx]]
                total += term
            return total

        t_mat_4x4: list[list[Fraction]] = [
            [Fraction(0) for _ in range(4)] for _ in range(4)
        ]
        for r_idx in range(4):
            t_mat_4x4[r_idx][r_idx] = Fraction(2) * (
                h_f[r_idx] + h_f[r_idx + 1]
            )
            if r_idx > 0:
                t_mat_4x4[r_idx][r_idx - 1] = h_f[r_idx]
            if r_idx < 3:
                t_mat_4x4[r_idx][r_idx + 1] = h_f[r_idx + 1]
        det_t = _det_4x4_fraction(t_mat_4x4)
        self.assertGreater(det_t, Fraction(0))

        oracle_y_by_k: list[list[Fraction]] = []
        oracle_m_by_k: list[list[Fraction]] = []
        oracle_left_slopes: list[Fraction] = []
        oracle_right_slopes: list[Fraction] = []
        for k in range(6):
            y_k = [Fraction(1) if j == k else Fraction(0) for j in range(6)]
            rhs_4 = [
                Fraction(6)
                * (
                    (y_k[j + 1] - y_k[j]) / h_f[j]
                    - (y_k[j] - y_k[j - 1]) / h_f[j - 1]
                )
                for j in (1, 2, 3, 4)
            ]
            m_interior: list[Fraction] = []
            for c_idx in range(4):
                mat_c = [list(row) for row in t_mat_4x4]
                for r_idx in range(4):
                    mat_c[r_idx][c_idx] = rhs_4[r_idx]
                m_interior.append(_det_4x4_fraction(mat_c) / det_t)
            m_k = [Fraction(0), *m_interior, Fraction(0)]
            for j in (1, 2, 3, 4):
                self.assertNotEqual(m_k[j], Fraction(0))
                lhs = (
                    h_f[j - 1] * m_k[j - 1]
                    + Fraction(2) * (h_f[j - 1] + h_f[j]) * m_k[j]
                    + h_f[j] * m_k[j + 1]
                )
                self.assertEqual(lhs, rhs_4[j - 1])
            s_left_k = (y_k[1] - y_k[0]) / h_f[0] - (
                h_f[0] / Fraction(6)
            ) * m_k[1]
            s_right_k = (y_k[5] - y_k[4]) / h_f[4] + (
                h_f[4] / Fraction(6)
            ) * m_k[4]
            self.assertNotEqual(s_left_k, Fraction(0))
            self.assertNotEqual(s_right_k, Fraction(0))
            oracle_y_by_k.append(y_k)
            oracle_m_by_k.append(m_k)
            oracle_left_slopes.append(s_left_k)
            oracle_right_slopes.append(s_right_k)

        # Compare all 6x6 entries of returned knot_second_derivative_matrix and knot-evaluated
        # second_derivative_matrix against the independent Cramer-rule oracle (including all 24 non-zero interior entries):
        for j in range(6):
            for k in range(6):
                expected_m_jk = (
                    0.0
                    if (fv := float(oracle_m_by_k[k][j])) == 0.0
                    else fv
                )
                if j in (1, 2, 3, 4):
                    self.assertNotEqual(expected_m_jk, 0.0)
                    self.assertNotEqual(
                        knot_res["knot_second_derivative_matrix"][j][k], 0.0
                    )
                    self.assertNotEqual(
                        knot_res["second_derivative_matrix"][j][k], 0.0
                    )
                    self.assertNotEqual(
                        grid_res["knot_second_derivative_matrix"][j][k], 0.0
                    )
                self.assertEqual(
                    knot_res["knot_second_derivative_matrix"][j][k],
                    expected_m_jk,
                )
                self.assertEqual(
                    knot_res["second_derivative_matrix"][j][k],
                    expected_m_jk,
                )
                self.assertEqual(
                    grid_res["knot_second_derivative_matrix"][j][k],
                    expected_m_jk,
                )

        # Verify endpoint first derivatives against independent oracle:
        for k in range(6):
            exp_left_s = float(oracle_left_slopes[k])
            exp_right_s = float(oracle_right_slopes[k])
            self.assertNotEqual(exp_left_s, 0.0)
            self.assertNotEqual(exp_right_s, 0.0)
            self.assertEqual(
                knot_res["left_boundary_first_derivatives"][k], exp_left_s
            )
            self.assertEqual(
                knot_res["right_boundary_first_derivatives"][k], exp_right_s
            )
            self.assertEqual(
                knot_res["first_derivative_matrix"][0][k], exp_left_s
            )
            self.assertEqual(
                knot_res["first_derivative_matrix"][5][k], exp_right_s
            )
            self.assertEqual(
                grid_res["left_boundary_first_derivatives"][k], exp_left_s
            )
            self.assertEqual(
                grid_res["right_boundary_first_derivatives"][k], exp_right_s
            )

        # Verify basis_matrix, first_derivative_matrix, and second_derivative_matrix entry-by-entry
        # against the independent exact Fraction oracle across all 13 coordinates:
        left_slopes = grid_res["left_boundary_first_derivatives"]
        right_slopes = grid_res["right_boundary_first_derivatives"]
        for idx, x_val in enumerate(oracle_coords):
            x_f = Fraction(str(x_val))
            row_b = grid_res["basis_matrix"][idx]
            row_d1 = grid_res["first_derivative_matrix"][idx]
            row_d2 = grid_res["second_derivative_matrix"][idx]

            for k in range(6):
                y_k = oracle_y_by_k[k]
                m_k = oracle_m_by_k[k]
                if x_f < knot_fracs[0]:
                    exp_b_f = y_k[0] + oracle_left_slopes[k] * (
                        x_f - knot_fracs[0]
                    )
                    exp_d1_f = oracle_left_slopes[k]
                    exp_d2_f = Fraction(0)
                elif x_f > knot_fracs[5]:
                    exp_b_f = y_k[5] + oracle_right_slopes[k] * (
                        x_f - knot_fracs[5]
                    )
                    exp_d1_f = oracle_right_slopes[k]
                    exp_d2_f = Fraction(0)
                else:
                    seg_i = 0
                    for s_i in range(5):
                        if knot_fracs[s_i] <= x_f <= knot_fracs[s_i + 1]:
                            seg_i = s_i
                            break
                    h_seg = h_f[seg_i]
                    u_f = x_f - knot_fracs[seg_i]
                    v_f = knot_fracs[seg_i + 1] - x_f
                    exp_b_f = (
                        (m_k[seg_i] * (v_f**3) + m_k[seg_i + 1] * (u_f**3))
                        / (Fraction(6) * h_seg)
                        + (
                            y_k[seg_i] / h_seg
                            - (m_k[seg_i] * h_seg) / Fraction(6)
                        )
                        * v_f
                        + (
                            y_k[seg_i + 1] / h_seg
                            - (m_k[seg_i + 1] * h_seg) / Fraction(6)
                        )
                        * u_f
                    )
                    exp_d1_f = (
                        (-m_k[seg_i] * (v_f**2) + m_k[seg_i + 1] * (u_f**2))
                        / (Fraction(2) * h_seg)
                        + (y_k[seg_i + 1] - y_k[seg_i]) / h_seg
                        - ((m_k[seg_i + 1] - m_k[seg_i]) * h_seg) / Fraction(6)
                    )
                    exp_d2_f = (
                        m_k[seg_i] * v_f + m_k[seg_i + 1] * u_f
                    ) / h_seg
                self.assertEqual(
                    row_b[k],
                    0.0 if (fv := float(exp_b_f)) == 0.0 else fv,
                )
                self.assertEqual(
                    row_d1[k],
                    0.0 if (fv := float(exp_d1_f)) == 0.0 else fv,
                )
                self.assertEqual(
                    row_d2[k],
                    0.0 if (fv := float(exp_d2_f)) == 0.0 else fv,
                )
                if 0.9 < x_val < 3.5:
                    self.assertNotEqual(exp_d2_f, Fraction(0))
                    self.assertNotEqual(row_d2[k], 0.0)

            self.assertAlmostEqual(math.fsum(row_b), 1.0, places=15)
            self.assertAlmostEqual(
                math.fsum(knots[k] * row_b[k] for k in range(6)),
                x_val,
                places=15,
            )
            self.assertAlmostEqual(math.fsum(row_d1), 0.0, places=14)
            self.assertAlmostEqual(
                math.fsum(knots[k] * row_d1[k] for k in range(6)),
                1.0,
                places=14,
            )
            self.assertAlmostEqual(math.fsum(row_d2), 0.0, places=14)
            self.assertAlmostEqual(
                math.fsum(knots[k] * row_d2[k] for k in range(6)),
                0.0,
                places=13,
            )

            if x_val < 0.9:
                self.assertEqual(
                    grid_res["point_regions"][idx], "left_linear_tail"
                )
                self.assertEqual(row_d2, [0.0] * 6)
                self.assertEqual(row_d1, left_slopes)
                for k in range(6):
                    expected_tail_v = (1.0 if k == 0 else 0.0) + left_slopes[
                        k
                    ] * (x_val - 0.9)
                    self.assertAlmostEqual(
                        row_b[k], expected_tail_v, places=15
                    )
            elif x_val > 3.5:
                self.assertEqual(
                    grid_res["point_regions"][idx], "right_linear_tail"
                )
                self.assertEqual(row_d2, [0.0] * 6)
                self.assertEqual(row_d1, right_slopes)
                for k in range(6):
                    expected_tail_v = (1.0 if k == 5 else 0.0) + right_slopes[
                        k
                    ] * (x_val - 3.5)
                    self.assertAlmostEqual(
                        row_b[k], expected_tail_v, places=15
                    )

        # 3. Exact linear response reproduction y = alpha + gamma * x across knots, interior, and both linear tails:
        alpha_lin = -0.0045
        gamma_lin = 0.0018
        train_x = [0.75, 0.9, 1.25, 1.5, 1.7, 2.3, 2.8, 3.0, 3.5, 4.1]
        train_y = [alpha_lin + gamma_lin * x for x in train_x]
        eval_x = [0.55, 0.9, 1.1, 1.6, 2.2, 2.9, 3.5, 4.5]
        proj_res = fit_synthetic_natural_cubic_spline_basis_projection(
            train_x,
            train_y,
            spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
            eval_d_min_values=eval_x,
        )
        self.assertEqual(proj_res["registration_status"], REGISTRATION_STATUS)
        self.assertIs(proj_res["interpolates_study_outcomes"], False)
        self.assertIs(proj_res["live_spline_model_selected"], False)
        self.assertEqual(proj_res["design_matrix_rank"], 6)
        self.assertLessEqual(proj_res["max_abs_fit_residual"], 1e-15)
        for k, coeff in enumerate(proj_res["fitted_basis_coefficients"]):
            self.assertAlmostEqual(
                coeff,
                alpha_lin + gamma_lin * knots[k],
                places=14,
            )
        for x_val, pred_y in zip(eval_x, proj_res["eval_predicted_values"]):
            self.assertAlmostEqual(
                pred_y,
                alpha_lin + gamma_lin * x_val,
                places=14,
            )

        # 4. Bound admitted panel target mode:
        targets_8 = build_owned_synthetic_target_catalog(targets_per_tier=2)
        cells_8 = build_owned_synthetic_scheduled_cells(
            targets_8,
            include_human_arm2=False,
        )
        sched_8 = {
            "schema": STAGE4_SCHEDULE_SCHEMA,
            "schedule_id": "stage4_spline_panel_targets_v1",
            "synthetic": True,
            "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
            "source_pins": {"policy": _sha256_tag("policy")},
            "targets": targets_8,
            "scheduled_cells": cells_8,
        }
        obs_8 = [
            {
                **copy.deepcopy(c),
                "status_code": COMPLETED_STATUS_CODE,
                "delta_r_free": -0.0020,
                "observation_sha256": _sha256_tag(f"spline_obs::{idx}"),
            }
            for idx, c in enumerate(cells_8)
        ]
        panel_8 = validate_scheduled_panel(sched_8, obs_8)
        panel_spline = natural_cubic_spline_basis(
            panel=panel_8,
            spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
        )
        self.assertEqual(
            panel_spline["input_mode"], "bound_admitted_panel_targets"
        )
        self.assertEqual(
            panel_spline["panel_receipt_sha256"],
            panel_8["panel_receipt_sha256"],
        )
        self.assertEqual(panel_spline["sample_size"], 8)
        self.assertEqual(
            panel_spline["d_min_values"],
            [float(t["d_min"]) for t in targets_8],
        )

        # 5. Negative controls: missing/unknown convention, unsupported knots, non-positive/bool/non-finite d_min,
        # rank-deficient design matrices, and outcome-carrier rejection:
        for bad_conv in (None, "", "auto", "natural", "bspline_v1"):
            with self.subTest(bad_conv=bad_conv):
                with self.assertRaises(ValueError):
                    natural_cubic_spline_basis(
                        knots,
                        spline_convention=bad_conv,  # type: ignore[arg-type]
                    )

        for bad_knots in (
            [],
            [0.9, 1.5, 1.7, 2.8, 3.0],
            [0.9, 1.5, 1.8, 2.8, 3.0, 3.5],
            [0.9, 1.7, 1.5, 2.8, 3.0, 3.5],
            [0.9, 1.5, 1.5, 2.8, 3.0, 3.5],
            [0.0, 1.5, 1.7, 2.8, 3.0, 3.5],
            [-0.9, 1.5, 1.7, 2.8, 3.0, 3.5],
            [True, 1.5, 1.7, 2.8, 3.0, 3.5],
        ):
            with self.subTest(bad_knots=bad_knots):
                with self.assertRaises(ValueError):
                    natural_cubic_spline_basis(
                        knots,
                        spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                        knots_angstrom=bad_knots,  # type: ignore[arg-type]
                    )

        for bad_d_min in (
            [],
            [0.0, 1.5],
            [-1.2, 1.5],
            [True, 1.5],
            [False, 1.5],
            [float("nan"), 1.5],
            [float("inf"), 1.5],
            "1.5",
            {"d_min": [1.5]},
        ):
            with self.subTest(bad_d_min=bad_d_min):
                with self.assertRaises(ValueError):
                    natural_cubic_spline_basis(
                        bad_d_min,  # type: ignore[arg-type]
                        spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                    )

        # Rank-deficient fitting (< 6 points, duplicate points leaving < 6 unique points, or 6 points all on one linear tail):
        for rank_def_x in (
            [0.9, 1.5, 1.7, 2.8, 3.0],
            [0.9, 0.9, 1.5, 1.7, 2.8, 3.0],
            [0.4, 0.5, 0.6, 0.7, 0.8, 0.85],
            [3.6, 3.7, 3.8, 3.9, 4.0, 4.1],
        ):
            with self.subTest(rank_def_x=rank_def_x):
                with self.assertRaisesRegex(
                    ValueError, r"rank-deficient"
                ):
                    fit_synthetic_natural_cubic_spline_basis_projection(
                        rank_def_x,
                        [float(i) for i in range(len(rank_def_x))],
                        spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                    )

        # Reject study outcome / rank carriers passed as synthetic_response_values:
        with self.assertRaisesRegex(
            ValueError, r"forbidden|outcome"
        ):
            fit_synthetic_natural_cubic_spline_basis_projection(
                knots,
                {"delta_r_free": [0.1] * 6},  # type: ignore[arg-type]
                spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
            )

        # 6. #1704 & #1702: max_evaluation_points cap enforcement on both training d_min_values and
        # prediction eval_d_min_values across both public entrypoints (below/at/above cap with spy
        # and len-only custom Sequence fixture at MAX_SPLINE_EVALUATION_POINTS + 1):
        self.assertEqual(MAX_SPLINE_EVALUATION_POINTS, 16_384)

        class _LenOnlyOversizedSequence(AbcSequence):
            def __init__(self, length: int) -> None:
                self._length = length
                self.getitem_calls = 0

            def __len__(self) -> int:
                return self._length

            def __getitem__(self, index: int) -> float:  # type: ignore[override]
                self.getitem_calls += 1
                raise AssertionError(
                    f"Oversized sequence must be rejected by cap before accessing index {index}."
                )

        # (a) Default MAX_SPLINE_EVALUATION_POINTS (16384) overflow via len-only Sequence without allocating huge lists:
        oversized_default_seq = _LenOnlyOversizedSequence(
            MAX_SPLINE_EVALUATION_POINTS + 1
        )
        with mock.patch.object(
            stage4_mod,
            "_evaluate_natural_cardinal_spline_point_fraction",
            wraps=stage4_mod._evaluate_natural_cardinal_spline_point_fraction,
        ) as eval_spy_default:
            with self.assertRaisesRegex(
                ValueError,
                r"len\(d_min_values\)=16385 exceeds max_evaluation_points=16384",
            ):
                natural_cubic_spline_basis(
                    oversized_default_seq,
                    spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                )
            self.assertEqual(oversized_default_seq.getitem_calls, 0)
            self.assertEqual(eval_spy_default.call_count, 0)

            with self.assertRaisesRegex(
                ValueError,
                r"len\(eval_d_min_values\)=16385 exceeds max_evaluation_points=16384",
            ):
                natural_cubic_spline_basis(
                    knots,
                    spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                    synthetic_response_values=knots,
                    eval_d_min_values=oversized_default_seq,
                )
            self.assertEqual(oversized_default_seq.getitem_calls, 0)
            # Only the 6 training knots were evaluated; 0 prediction points were evaluated:
            self.assertEqual(eval_spy_default.call_count, 6)

            eval_spy_default.reset_mock()
            with self.assertRaisesRegex(
                ValueError,
                r"len\(eval_d_min_values\)=16385 exceeds max_evaluation_points=16384",
            ):
                fit_synthetic_natural_cubic_spline_basis_projection(
                    knots,
                    knots,
                    spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                    eval_d_min_values=oversized_default_seq,
                )
            self.assertEqual(oversized_default_seq.getitem_calls, 0)
            self.assertEqual(eval_spy_default.call_count, 6)

        # (b) Tiny owned cap (max_evaluation_points=6) below cap (5), at cap (6), and above cap (7)
        # on both natural_cubic_spline_basis and fit_synthetic_natural_cubic_spline_basis_projection:
        with mock.patch.object(
            stage4_mod,
            "_evaluate_natural_cardinal_spline_point_fraction",
            wraps=stage4_mod._evaluate_natural_cardinal_spline_point_fraction,
        ) as eval_spy_tiny:
            res_below_basis = natural_cubic_spline_basis(
                knots,
                spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                synthetic_response_values=knots,
                eval_d_min_values=[1.0] * 5,
                max_evaluation_points=6,
            )
            self.assertEqual(
                len(
                    res_below_basis["synthetic_linear_projection"][
                        "eval_predicted_values"
                    ]
                ),
                5,
            )
            self.assertEqual(eval_spy_tiny.call_count, 6 + 5)

            eval_spy_tiny.reset_mock()
            res_at_basis = natural_cubic_spline_basis(
                knots,
                spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                synthetic_response_values=knots,
                eval_d_min_values=[1.0] * 6,
                max_evaluation_points=6,
            )
            self.assertEqual(
                len(
                    res_at_basis["synthetic_linear_projection"][
                        "eval_predicted_values"
                    ]
                ),
                6,
            )
            self.assertEqual(eval_spy_tiny.call_count, 6 + 6)

            eval_spy_tiny.reset_mock()
            res_below_proj = fit_synthetic_natural_cubic_spline_basis_projection(
                knots,
                knots,
                spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                eval_d_min_values=[1.0] * 5,
                max_evaluation_points=6,
            )
            self.assertEqual(len(res_below_proj["eval_predicted_values"]), 5)
            self.assertEqual(eval_spy_tiny.call_count, 6 + 5)

            eval_spy_tiny.reset_mock()
            res_at_proj = fit_synthetic_natural_cubic_spline_basis_projection(
                knots,
                knots,
                spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                eval_d_min_values=[1.0] * 6,
                max_evaluation_points=6,
            )
            self.assertEqual(len(res_at_proj["eval_predicted_values"]), 6)
            self.assertEqual(eval_spy_tiny.call_count, 6 + 6)

            # Exact witness from #1704 (5406): eval_d_min_values=[1.0]*7 with max_evaluation_points=6
            # is rejected before any prediction point evaluation:
            eval_spy_tiny.reset_mock()
            with self.assertRaisesRegex(
                ValueError,
                r"len\(eval_d_min_values\)=7 exceeds max_evaluation_points=6",
            ):
                natural_cubic_spline_basis(
                    knots,
                    spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                    synthetic_response_values=knots,
                    eval_d_min_values=[1.0] * 7,
                    max_evaluation_points=6,
                )
            self.assertEqual(eval_spy_tiny.call_count, 6)

            eval_spy_tiny.reset_mock()
            with self.assertRaisesRegex(
                ValueError,
                r"len\(eval_d_min_values\)=7 exceeds max_evaluation_points=6",
            ):
                fit_synthetic_natural_cubic_spline_basis_projection(
                    knots,
                    knots,
                    spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                    eval_d_min_values=[1.0] * 7,
                    max_evaluation_points=6,
                )
            self.assertEqual(eval_spy_tiny.call_count, 6)

            # Training d_min_values above tiny cap (7 > 6) rejected before any point evaluation:
            eval_spy_tiny.reset_mock()
            with self.assertRaisesRegex(
                ValueError,
                r"len\(d_min_values\)=7 exceeds max_evaluation_points=6",
            ):
                natural_cubic_spline_basis(
                    [*knots, 3.2],
                    spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                    max_evaluation_points=6,
                )
            self.assertEqual(eval_spy_tiny.call_count, 0)

        # (c) Reject out-of-bounds or non-int max_evaluation_points on both entrypoints:
        for bad_cap in (
            0,
            -1,
            MAX_SPLINE_EVALUATION_POINTS + 1,
            True,
            False,
            6.0,
        ):
            with self.subTest(bad_cap=bad_cap):
                with self.assertRaises(ValueError):
                    natural_cubic_spline_basis(
                        knots,
                        spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                        max_evaluation_points=bad_cap,  # type: ignore[arg-type]
                    )
                with self.assertRaises(ValueError):
                    fit_synthetic_natural_cubic_spline_basis_projection(
                        knots,
                        knots,
                        spline_convention=NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
                        max_evaluation_points=bad_cap,  # type: ignore[arg-type]
                    )


if __name__ == "__main__":
    unittest.main()
