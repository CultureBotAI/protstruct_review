#!/usr/bin/env python3
"""Result-free Stage 4 U08 statistical admission, completion ledger, full-denominator ordinal ranks, Hodges-Lehmann / Holm-Bonferroni, Wilcoxon / Friedman rank tests, tier-stratified clustered BCa bootstrap, and natural cubic spline basis kernels.

Scope and epistemic boundary:
- Registration status remains ``selected_decisions_recorded`` (never ``frozen_result_free``).
- Every receipt produced or validated by this module stamps and enforces:
  ``registration_status: "selected_decisions_recorded"``,
  ``development_frozen: False``,
  ``held_out_enrolled: False``,
  ``frozen_result_free: False``,
  ``execution_authorized: False``,
  ``outcomes_included: False``,
  ``selected_identifier: None``.
- Implements ONLY the bounded Task 5182 / 5201 / 5202 / 5213 / 5238 / 5248 / 5214 / 5267 /
  5275 / 5282 / 5289 / 5215 / 5313 / 5314 / 5336 / 5350 / 5315 / 5372 / 5216 Stage 4 slice
  under approved Step 1 selection ``U08``
  (``ref/research/phenix_step1_user_selections_2026-11-15.md`` lines 154-180):
  1. :func:`stats_contract` — versioned fixed ``U08`` / ``U03`` policy declaration, explicit
     analysis-gate rank domains, truthful numerical kernel implementation metadata (#1694:
     Hodges-Lehmann, Holm-Bonferroni, Wilcoxon/Friedman ordinal rank tests, tier-stratified
     clustered BCa bootstrap, and synthetic 6-knot natural cubic spline basis implemented in
     this slice while live spline regression-model specification and live inferential
     synthesis remain pending, with explicit any-vs-all disambiguation and zero
     scientific-readiness claim), and explicit enumeration of unresolved live-study
     conventions without self-authorizing live inference.
  2. :func:`validate_scheduled_panel` and :func:`validate_admitted_panel_receipt` — strict
     caller-supplied owned-synthetic schedule and terminal/pending observation admission
     verifier with full non-recursive semantic replay (#1689) and ``Arm 3a``-only
     ``INCOMMENSURABLE_ARM3A_AUTODETECT_MISMATCH`` enforcement (#1690). Supports both full
     6-arm schedules and computational-only staged schedules where ``Arm 2`` is explicitly
     absent (#1688).
  3. :func:`completion_ledger` and :func:`validate_completion_ledger_receipt` — exact
     scheduled, terminal, completed, failed/incommensurable, pending, and 8-code U08 status
     counts and rates across overall, tier, arm, and ``tier x arm`` domains with strict
     numerator/denominator conservation and replayed receipt verification (#1691).
  4. :func:`rank_scheduled_arms` and :func:`validate_ordinal_rank_receipt` — deterministic
     full-denominator ordinal rank-domain receipt generator and full-panel replay verifier
     requiring an explicit caller-selected ``analysis_gate`` (#1688):
     * ``ANALYSIS_GATE_A_COMPUTATIONAL`` (``"gate_a_computational_5arm_v1"``): ranks the 5
       canonical computational arms (``1a``, ``1b``, ``3a``, ``3b-refine-only``,
       ``3b-plus-readyset``, ``K = 5``) once per ``(target, evaluator, study_track,
       workflow_track, cell)`` slice, completely independent of ``Arm 2`` completion,
       outcomes, session multiplicity, or staged absence.
     * ``ANALYSIS_GATE_B_STAGED_HUMAN`` (``"gate_b_staged_human_session_3arm_v1"``): ranks
       separate ``(target, evaluator, study_track, workflow_track, cell, refiner, session)``
       blocks over ``("1a", "1b", "2")`` (``K = 3``) with explicit matched-comparator
       lineage; a ``pending_human_session`` makes ONLY that specific Gate B session block
       unready without pooling controllers or human repeats.
     * ``ANALYSIS_GATE_SYNTHETIC_ALL6_TOY`` (``"synthetic_all6_formula_toy_unselected_v1"``):
       explicitly synthetic, unselected 6-arm formula-verification domain (``K = 6``) for
       single-session U08 worst-rank arithmetic fixtures, never masquerading as Gate A/B.
     Every rank receipt embeds and re-validates the full-schedule completion ledger bound to
     the identical ``panel_receipt_sha256`` alongside the separate ``analysis_gate`` subset
     ledger (#1691), derives collision-resistant ``block_id`` values from canonical JSON
     serialization of the complete typed block identity (#1692), and preserves numerical
     ``delta_r_free`` strictly separate from ordinal ranks.
  5. :func:`hodges_lehmann_pseudomedian` — paired numerical Hodges-Lehmann Walsh estimator
     (median of all ``n * (n + 1) // 2`` upper-triangle-including-diagonal Walsh averages
     ``(x_i + x_j) / 2`` for ``i <= j``) requiring an explicit numerical domain, rejecting
     ordinal rank-domain carriers, bounding sample size without silent truncation, and
     enforcing intermediate binary64 Walsh sum finiteness (Task 5213).
  6. :func:`holm_bonferroni_adjustment` — explicit-family Holm-Bonferroni step-down
     multiplicity adjustment at ``alpha = 0.05`` (two-sided) or ``alpha = 0.025``
     (one-sided non-inferiority), requiring exact 1-to-1 coverage of declared family
     members, reserving canonical Stage 3/4 governance field names from the ``member_id``
     namespace before recursive scanning or arithmetic (#1695), using a single
     authoritative numerical decision comparison (``adjusted_p_value <= alpha``) without
     demanding binary64 equivalence against separately rounded ``alpha / (m - k + 1)``
     division thresholds (#1693), and returning both step-sorted and original-order
     family mappings while recording that live multiplicity family partitioning remains
     unselected (Task 5213 / 5238 / 5248).
  7. :func:`wilcoxon_signed_rank_full_denominator` and :func:`friedman_full_denominator` —
     full-denominator ordinal rank-domain nonparametric test kernels requiring an explicit
     synthetic method convention, replaying bound panel + rank receipts in panel mode,
     enforcing a single homogeneous ``(evaluator_id, study_track_id, workflow_track_id,
     cell_id)`` analysis domain across all blocks before pending/degenerate handling (#1696),
     enforcing exact binary64 half-integer membership on all ordinal rank/difference inputs
     without epsilon rounding (#1697), preserving tied worst-ranks, marking pending human
     sessions and all-zero / all-tie degenerate panels unavailable while keeping valid
     ``Q = 0`` or balanced signed-rank ``p = 1.0`` available, and never claiming to test
     physical ``U03`` non-inferiority or equivalence margins (Task 5214 / 5267).
  8. :func:`tier_stratified_clustered_bca_bootstrap` and
     :func:`tier_stratified_bca_jackknife_acceleration` — tier-stratified clustered
     Hodges-Lehmann BCa bootstrap interval kernel with exactly ``10,000`` resamples,
     ``target`` (Gate A) / ``target x refiner`` (Gate B) clustering, independent within-tier
     cluster resampling, multi-stratum within-tier-centered/scaled delete-one jackknife
     acceleration, half-tie bias correction, upfront validation and digest binding of
     ``precomputed_bootstrap_distribution`` before any unavailable early return (#1698),
     strict per-chunk and single-row Walsh pair ceiling enforcement across point/jackknife,
     1D, vectorized 2D, and repeated-cluster BCa evaluation before triangular-index or Walsh
     allocation while preserving exact RNG draw order (#1699), exact rational centered
     within-stratum jackknife moment formation and single-global-scale normalization with
     single final binary64 conversion and exact-ratio / scaled-deviation means and standard
     errors (#1701), and structured unavailable returns on singleton strata, zero jackknife
     denominator, boundary bias proportions, non-representable standard error, or
     non-finite adjusted quantiles without complete-case or percentile fallback
     (Task 5215 / 5313 / 5314 / 5336 / 5350 / 5315 / 5372).
  9. :func:`natural_cubic_spline_basis` and
     :func:`fit_synthetic_natural_cubic_spline_basis_projection` — explicit synthetic-convention
     6-knot natural cubic cardinal spline regression basis at ``(0.9, 1.5, 1.7, 2.8, 3.0, 3.5)``
     Å with boundary knots ``(0.9, 3.5)``, interior knots ``(1.5, 1.7, 2.8, 3.0)``, natural
     endpoint conditions ``B''(0.9) = B''(3.5) = 0``, explicit linear tail continuation
     outside ``[0.9, 3.5]``, exact rational tridiagonal second-derivative verification
     cross-checked against ``scipy.interpolate.CubicSpline(..., bc_type="natural",
     extrapolate=False)``, and rank-checked synthetic linear-reproduction projection without
     interpolating study outcomes or selecting a live regression model (Task 5216).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import copy
from fractions import Fraction
import hashlib
import math
import re
from pathlib import Path
import statistics
import sys
from typing import Any
import warnings

import numpy as np
from scipy import stats as scipy_stats
from scipy.interpolate import CubicSpline
from scipy.special import ndtr, ndtri

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from phenix_stage2_profiles import (  # noqa: E402
    TIER_CUTOFF_T1_T2,
    TIER_CUTOFF_T2_T3,
    TIER_CUTOFF_T3_T4,
    resolution_tier,
)
from phenix_stage2_runtime import (  # noqa: E402
    CANONICAL_ARM_IDS,
    U08_FAILURE_STATUS_CODES,
    U08_STATUS_CODES,
)
from phenix_stage3_contracts import (  # noqa: E402
    REGISTRATION_STATUS,
    RESULT_FREE_RECEIPT_FIELDS,
    _RESERVED_FALSE_STATUS_FLAGS,
    _RESERVED_NULL_SELECTION_KEYS,
    assert_no_forged_status_claims,
    canonical_json_bytes,
    canonical_json_sha256,
    stamp_result_free_receipt,
    validate_finite_number,
    validate_non_empty_str,
    validate_portable_relpath,
    validate_sha256,
    validate_strict_bool,
    validate_strict_int,
)

STAGE4_STATS_CONTRACT_SCHEMA = "phenix_stage4_u08_stats_contract_v1"
STAGE4_STATS_CONTRACT_VERSION = "phenix_stage4_u08_stats_v1"
STAGE4_SCHEDULE_SCHEMA = "phenix_stage4_scheduled_panel_schedule_v1"
STAGE4_OBSERVATIONS_ENVELOPE_SCHEMA = "phenix_stage4_scheduled_panel_observations_v1"
STAGE4_ADMITTED_PANEL_SCHEMA = "phenix_stage4_admitted_scheduled_panel_receipt_v1"
STAGE4_COMPLETION_LEDGER_SCHEMA = "phenix_stage4_completion_ledger_receipt_v1"
STAGE4_ORDINAL_RANK_RECEIPT_SCHEMA = "phenix_stage4_ordinal_rank_domain_receipt_v1"
STAGE4_BLOCK_IDENTITY_SCHEMA = "phenix_stage4_typed_block_identity_v1"
STAGE4_HODGES_LEHMANN_RECEIPT_SCHEMA = "phenix_stage4_hodges_lehmann_walsh_receipt_v1"
STAGE4_HOLM_BONFERRONI_RECEIPT_SCHEMA = "phenix_stage4_holm_bonferroni_receipt_v1"
STAGE4_WILCOXON_RECEIPT_SCHEMA = (
    "phenix_stage4_wilcoxon_signed_rank_ordinal_receipt_v1"
)
STAGE4_FRIEDMAN_RECEIPT_SCHEMA = (
    "phenix_stage4_friedman_ordinal_receipt_v1"
)
STAGE4_BCA_RECEIPT_SCHEMA = (
    "phenix_stage4_tier_stratified_clustered_bca_receipt_v1"
)
STAGE4_BCA_JACKKNIFE_RECEIPT_SCHEMA = (
    "phenix_stage4_tier_stratified_bca_jackknife_receipt_v1"
)
STAGE4_NATURAL_CUBIC_SPLINE_RECEIPT_SCHEMA = (
    "phenix_stage4_natural_cubic_spline_basis_receipt_v1"
)
STAGE4_NATURAL_CUBIC_SPLINE_PROJECTION_RECEIPT_SCHEMA = (
    "phenix_stage4_natural_cubic_spline_projection_receipt_v1"
)

ORDINAL_RANK_DOMAIN = "ordinal_full_denominator_rank_v1"
WILCOXON_METHOD_ZSPLIT_EXACT_DP = "zsplit_exact_conditional_sign_dp_v1"
SUPPORTED_WILCOXON_METHOD_CONVENTIONS: tuple[str, ...] = (
    WILCOXON_METHOD_ZSPLIT_EXACT_DP,
)
MAX_WILCOXON_EXACT_SAMPLE_SIZE = 256

FRIEDMAN_METHOD_TIE_CORRECTED_CHI2 = "tie_corrected_chi_square_asymptotic_v1"
SUPPORTED_FRIEDMAN_METHOD_CONVENTIONS: tuple[str, ...] = (
    FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
)

U08_BCA_CONFIDENCE_LEVEL_TWO_SIDED = 0.95
BCA_METHOD_TIER_STRATIFIED_CLUSTERED_SCIPY_V1 = (
    "tier_stratified_clustered_hl_bca_scipy_10000_v1"
)
BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1 = (
    "tier_stratified_clustered_hl_bca_fixed_draw_oracle_10000_v1"
)
SUPPORTED_BCA_METHOD_CONVENTIONS: tuple[str, ...] = (
    BCA_METHOD_TIER_STRATIFIED_CLUSTERED_SCIPY_V1,
    BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1,
)
BCA_MISSING_OUTCOME_CONVENTION_REQUIRE_ALL_COMPLETED = (
    "require_all_scheduled_contrast_cells_completed_else_unavailable_v1"
)
SUPPORTED_BCA_MISSING_OUTCOME_CONVENTIONS: tuple[str, ...] = (
    BCA_MISSING_OUTCOME_CONVENTION_REQUIRE_ALL_COMPLETED,
)
BCA_CLUSTER_REPEAT_CONVENTION_KEEP_ALL_SESSION_ROWS = (
    "keep_all_cluster_session_rows_with_multiplicity_v1"
)
BCA_CLUSTER_REPEAT_CONVENTION_WITHIN_CLUSTER_MEAN = (
    "within_cluster_session_mean_before_hl_v1"
)
SUPPORTED_BCA_CLUSTER_REPEAT_CONVENTIONS: tuple[str, ...] = (
    BCA_CLUSTER_REPEAT_CONVENTION_KEEP_ALL_SESSION_ROWS,
    BCA_CLUSTER_REPEAT_CONVENTION_WITHIN_CLUSTER_MEAN,
)
BCA_JACKKNIFE_MOMENT_NORMALIZATION_CONVENTION = (
    "anchored_global_max_abs_deviation_scale_invariant_v1"
)
BCA_STANDARD_ERROR_NORMALIZATION_CONVENTION = (
    "anchored_max_abs_deviation_scaled_sample_sd_ddof1_v1"
)

HODGES_LEHMANN_WALSH_CONVENTION = (
    "hodges_lehmann_walsh_upper_triangle_with_diagonal_v1"
)
NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN = "numerical_paired_delta_r_free_v1"
NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN = (
    "numerical_synthetic_paired_difference_v1"
)
SUPPORTED_HODGES_LEHMANN_NUMERICAL_DOMAINS: tuple[str, ...] = (
    NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
    NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
)
_HODGES_LEHMANN_DOMAIN_ALIASES: dict[str, str] = {
    NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN: NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
    "numerical_delta_r_free": NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
    "numerical": NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN,
    NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN: (
        NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN
    ),
    "synthetic_numerical": NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
}
MAX_WALSH_PAIR_SAMPLE_SIZE = 4096
MAX_BCA_WALSH_PAIR_FLOATS_PER_CHUNK = 1_048_576
# Largest sample size n whose single-row Walsh pair count n*(n+1)//2 <= 1,048,576:
# 1447 * 1448 // 2 = 1,047,628 <= 1,048,576 < 1,049,076 = 1448 * 1449 // 2.
MAX_BCA_WALSH_SAMPLE_SIZE_DEFAULT_CHUNK = 1447
BCA_WALSH_PAIR_CEILING_TEMPORARY_OVERHEAD_NOTE = (
    "Bounding chunk_rows * n_pairs <= max_pair_floats_per_chunk caps the per-chunk "
    "Walsh pair float64 buffer (8 MiB at 1,048,576 float64s; max single-row sample "
    "size n=1447 with 1,047,628 pairs, whereas n=1448 has 1,049,076 pairs and is "
    "rejected); upper-triangle index arrays (triu_i, triu_j), operand gathers "
    "(sub[:, triu_i], sub[:, triu_j]), and np.median partition buffers allocate "
    "additional O(chunk_rows * n_pairs) working temporaries, so 8 MiB is the named "
    "Walsh pair buffer ceiling rather than total process memory."
)
WALSH_MAX_SAFE_ABS_INPUT = sys.float_info.max / 2.0

HOLM_STEP_DOWN_CONVENTION = "holm_bonferroni_step_down_explicit_family_v1"
HOLM_DECISION_COMPARISON_RULE = "adjusted_p_value_le_alpha"
HOLM_HYPOTHESIS_SIDE_TWO_SIDED = "two_sided"
HOLM_HYPOTHESIS_SIDE_ONE_SIDED_NI = "one_sided_non_inferiority"
SUPPORTED_HOLM_ALPHAS: tuple[float, ...] = (0.05, 0.025)
SUPPORTED_HOLM_HYPOTHESIS_SIDES: tuple[str, ...] = (
    HOLM_HYPOTHESIS_SIDE_TWO_SIDED,
    HOLM_HYPOTHESIS_SIDE_ONE_SIDED_NI,
)
HOLM_MEMBER_ID_NAMESPACE_POLICY = (
    "safe_id_excluding_reserved_governance_field_names_case_insensitive_v1"
)
HOLM_RESERVED_GOVERNANCE_MEMBER_ID_CATEGORIES: dict[str, tuple[str, ...]] = {
    "registration_status_fields": ("registration_status",),
    "false_governance_status_flags": tuple(_RESERVED_FALSE_STATUS_FLAGS),
    "null_selection_identifier_fields": tuple(_RESERVED_NULL_SELECTION_KEYS),
}
HOLM_RESERVED_GOVERNANCE_MEMBER_IDS: tuple[str, ...] = (
    "registration_status",
    *_RESERVED_FALSE_STATUS_FLAGS,
    *_RESERVED_NULL_SELECTION_KEYS,
)
_HOLM_RESERVED_GOVERNANCE_MEMBER_IDS_LOWER: dict[str, str] = {
    name.lower(): name for name in HOLM_RESERVED_GOVERNANCE_MEMBER_IDS
}

STAGE4_STATUS = (
    "synthetic_admission_ordinal_ranks_hl_holm_rank_tests_bca_and_spline_basis_not_frozen"
)
STAGE4_SLICE = (
    "admission_completion_ordinal_ranks_hl_holm_rank_tests_bca_and_spline_basis_partial_suite"
)
NUMERICAL_INFERENTIAL_KERNEL_SUITE_STATUS = (
    "synthetic_hl_holm_wilcoxon_friedman_bca_and_spline_basis_implemented_live_model_pending"
)
IMPLEMENTED_NUMERICAL_INFERENTIAL_KERNELS: tuple[str, ...] = (
    "hodges_lehmann_walsh_pseudomedian",
    "holm_bonferroni_explicit_family_adjustment",
    "wilcoxon_and_friedman_ordinal_tests",
    "tier_stratified_clustered_bca_bootstrap",
    "natural_cubic_spline_basis",
)
PENDING_NUMERICAL_INFERENTIAL_KERNELS: tuple[str, ...] = (
    "spline_regression_model_and_live_inferential_synthesis",
)

OWNED_SYNTHETIC_ORIGIN = "owned_synthetic_stage4_panel_v1"

CANONICAL_TIER_IDS: tuple[str, ...] = ("T1", "T2", "T3", "T4")
COMPUTATIONAL_ARM_IDS: tuple[str, ...] = (
    "1a",
    "1b",
    "3a",
    "3b-refine-only",
    "3b-plus-readyset",
)
HUMAN_ARM_IDS: tuple[str, ...] = ("2",)
GATE_A_RANK_ARM_IDS: tuple[str, ...] = COMPUTATIONAL_ARM_IDS
GATE_B_RANK_ARM_IDS: tuple[str, ...] = ("1a", "1b", "2")

ANALYSIS_GATE_A_COMPUTATIONAL = "gate_a_computational_5arm_v1"
ANALYSIS_GATE_B_STAGED_HUMAN = "gate_b_staged_human_session_3arm_v1"
ANALYSIS_GATE_SYNTHETIC_ALL6_TOY = "synthetic_all6_formula_toy_unselected_v1"
SUPPORTED_ANALYSIS_GATES: tuple[str, ...] = (
    ANALYSIS_GATE_A_COMPUTATIONAL,
    ANALYSIS_GATE_B_STAGED_HUMAN,
    ANALYSIS_GATE_SYNTHETIC_ALL6_TOY,
)
_ANALYSIS_GATE_ALIASES: dict[str, str] = {
    ANALYSIS_GATE_A_COMPUTATIONAL: ANALYSIS_GATE_A_COMPUTATIONAL,
    "Gate_A": ANALYSIS_GATE_A_COMPUTATIONAL,
    "gate_a": ANALYSIS_GATE_A_COMPUTATIONAL,
    ANALYSIS_GATE_B_STAGED_HUMAN: ANALYSIS_GATE_B_STAGED_HUMAN,
    "Gate_B": ANALYSIS_GATE_B_STAGED_HUMAN,
    "gate_b": ANALYSIS_GATE_B_STAGED_HUMAN,
    ANALYSIS_GATE_SYNTHETIC_ALL6_TOY: ANALYSIS_GATE_SYNTHETIC_ALL6_TOY,
    "synthetic_all6_toy": ANALYSIS_GATE_SYNTHETIC_ALL6_TOY,
}

ARM2_SCHEDULE_STATUS_WITH_HUMAN = "scheduled_with_human_arm2"
ARM2_SCHEDULE_STATUS_STAGED_ABSENT = "staged_absent_computational_only"
ARM2_SCHEDULE_STATUSES: tuple[str, ...] = (
    ARM2_SCHEDULE_STATUS_WITH_HUMAN,
    ARM2_SCHEDULE_STATUS_STAGED_ABSENT,
)

COMPARATIVE_DERIVATIVE_SOURCE_ROLE = "common_analysis_derivative"
ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE = "3a_derivative"
FORBIDDEN_COMPARATIVE_CONTROL_ROLES: tuple[str, ...] = (
    "unmodified_parent_arm3a",
    "hygiene_matched_pre_rsleep_control",
)

SCHEDULE_DISPOSITIONS: tuple[str, ...] = (
    "scheduled_active",
    "pending_human_session",
)
SCHEDULED_ACTIVE_DISPOSITION = "scheduled_active"
PENDING_HUMAN_SESSION_DISPOSITION = "pending_human_session"

COMPLETED_STATUS_CODE = "COMPLETED_COMMENSURABLE"
ARM3A_AUTODETECT_MISMATCH_STATUS_CODE = (
    "INCOMMENSURABLE_ARM3A_AUTODETECT_MISMATCH"
)

ALLOWED_STUDY_TRACK_IDS: tuple[str, ...] = (
    "clean_null_stability",
    "clean_null",
    "perturbation_recovery",
    "parameter_sensitivity",
)

U08_ALPHA_TWO_SIDED = 0.05
U08_ALPHA_ONE_SIDED_NI = 0.025
U08_BCA_BOOTSTRAP_RESAMPLES = 10_000
U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM: tuple[float, ...] = (
    0.9,
    1.5,
    1.7,
    2.8,
    3.0,
    3.5,
)
U08_NATURAL_CUBIC_SPLINE_BOUNDARY_KNOTS_ANGSTROM: tuple[float, float] = (
    0.9,
    3.5,
)
U08_NATURAL_CUBIC_SPLINE_INTERIOR_KNOTS_ANGSTROM: tuple[float, ...] = (
    1.5,
    1.7,
    2.8,
    3.0,
)
NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1 = (
    "natural_cubic_cardinal_basis_6knot_linear_tails_v1"
)
SUPPORTED_NATURAL_CUBIC_SPLINE_CONVENTIONS: tuple[str, ...] = (
    NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
)
MAX_SPLINE_EVALUATION_POINTS = 16_384
U08_RANK_TIE_TOLERANCE_DELTA_R_FREE = 1e-6
U08_WORST_RANK_FORMULA = "K_valid + (K_fail + 1) / 2"

U03_NON_INFERIORITY_MARGIN = 0.0030
U03_EQUIVALENCE_BOUNDS: tuple[float, float] = (-0.0030, 0.0030)
U03_SUPERIORITY_POINT_ESTIMATE_MAX = -0.0020
U03_SUPERIORITY_UPPER_97_5_CI_EXCLUSIVE_MAX = 0.0
U03_CLEAN_NULL_UPPER_97_5_CI_MAX = 0.0015

TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN = "complete_linkage_max_span_v1"
TIE_GROUP_POLICY_SINGLE_LINKAGE_CHAIN = "single_linkage_chain_v1"
SUPPORTED_SYNTHETIC_TIE_GROUP_POLICIES: tuple[str, ...] = (
    TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
    TIE_GROUP_POLICY_SINGLE_LINKAGE_CHAIN,
)

UNRESOLVED_LIVE_STUDY_CONVENTIONS: tuple[str, ...] = (
    "multiplicity_family_partition_across_evaluators_tracks_and_hypotheses",
    "numerical_missing_outcome_estimand_for_failed_or_incommensurable_runs",
    "human_arm2_overlap_and_blinded_repeat_aggregation_weighting",
    "nontransitive_near_tie_grouping_rule_at_1e_6_tolerance",
    "natural_cubic_spline_response_domain_and_boundary_parametrization",
    "t05_inferential_guardrail_operationalization_for_superiority",
)

UNRESOLVED_LIVE_STUDY_CONVENTION_SPECS: dict[str, dict[str, Any]] = {
    "multiplicity_family_partition_across_evaluators_tracks_and_hypotheses": {
        "convention_name": "multiplicity_family_partition_across_evaluators_tracks_and_hypotheses",
        "domain": "multiplicity_family",
        "status": "unresolved_pending_live_study_freeze",
        "summary": (
            "U08 locks Holm-Bonferroni at alpha=0.05 two-sided / 0.025 one-sided NI and "
            "the staged Gate A / Gate B contrast hierarchy, but whether the step-down "
            "family partitions within each (evaluator, study_track, gate) block or pools "
            "across co-reported evaluators, tracks, or hypothesis types remains an "
            "unresolved live-study convention."
        ),
    },
    "numerical_missing_outcome_estimand_for_failed_or_incommensurable_runs": {
        "convention_name": "numerical_missing_outcome_estimand_for_failed_or_incommensurable_runs",
        "domain": "numeric_missing_outcome_estimand",
        "status": "unresolved_pending_live_study_freeze",
        "summary": (
            "U08 locks full-denominator worst-rank assignment K_valid + (K_fail + 1) / 2 "
            "for ordinal rank tests and forbids substituting ordinal ranks into numerical "
            "Delta R_free, leaving the handling of non-completed runs in continuous "
            "Hodges-Lehmann / BCa numerical point and interval estimation as an explicit "
            "unresolved live-study convention."
        ),
    },
    "human_arm2_overlap_and_blinded_repeat_aggregation_weighting": {
        "convention_name": "human_arm2_overlap_and_blinded_repeat_aggregation_weighting",
        "domain": "human_repeat_weighting",
        "status": "unresolved_pending_live_study_freeze",
        "summary": (
            "U08 specifies target x refiner clustering in staged Gate B and U13 specifies "
            "16 primary targets/refiner, 12 overlap targets (3/tier), and 4 blinded "
            "intra-rater repeats/refiner, but the exact cluster weight or selection rule "
            "combining primary, non-owner overlap, and repeat sessions in Gate B paired "
            "contrasts remains an unresolved live-study convention."
        ),
    },
    "nontransitive_near_tie_grouping_rule_at_1e_6_tolerance": {
        "convention_name": "nontransitive_near_tie_grouping_rule_at_1e_6_tolerance",
        "domain": "tie_grouping",
        "status": "unresolved_pending_live_study_freeze",
        "summary": (
            "U08 specifies tied mid-ranks when |Delta R_free,a - Delta R_free,b| <= 1e-6, "
            "which is pairwise non-transitive on chained near-ties; synthetic rank "
            "evaluation requires an explicit caller-supplied synthetic convention "
            "(complete_linkage_max_span_v1 or single_linkage_chain_v1) without claiming "
            "a selected live-study tie-grouping rule."
        ),
    },
    "natural_cubic_spline_response_domain_and_boundary_parametrization": {
        "convention_name": "natural_cubic_spline_response_domain_and_boundary_parametrization",
        "domain": "spline_model_specification",
        "status": "unresolved_pending_live_study_freeze",
        "summary": (
            "U08 locks a natural cubic spline in d_min with six knots at 0.9, 1.5, 1.7, "
            "2.8, 3.0, and 3.5 A, while the exact spline basis normalization, penalty/df "
            "regularization when sample support is sparse between knots, and response "
            "quantity (arm-level Delta R_free vs. paired contrast delta) remain explicit "
            "unresolved conventions."
        ),
    },
    "t05_inferential_guardrail_operationalization_for_superiority": {
        "convention_name": "t05_inferential_guardrail_operationalization_for_superiority",
        "domain": "t05_inferential_guard",
        "status": "unresolved_pending_live_study_freeze",
        "summary": (
            "U03 requires upper 97.5% CI < 0, point estimate <= -0.0020, and zero T05 "
            "geometry regression for superiority, while the cohort-level aggregation "
            "rule mapping dual-readout T05 target measurements to the inferential "
            "superiority gate remains an unresolved live-study convention."
        ),
    },
}

GATE_A_PRIMARY_CONTRASTS: tuple[dict[str, Any], ...] = (
    {
        "contrast_id": "gate_a_1a_vs_3b_plus_readyset",
        "gate": "Gate_A",
        "contrast_role": "primary_computational",
        "candidate_arm_id": "1a",
        "reference_arm_id": "3b-plus-readyset",
        "cluster_unit": "target",
        "staged": False,
    },
    {
        "contrast_id": "gate_a_1a_vs_3b_refine_only",
        "gate": "Gate_A",
        "contrast_role": "primary_computational",
        "candidate_arm_id": "1a",
        "reference_arm_id": "3b-refine-only",
        "cluster_unit": "target",
        "staged": False,
    },
    {
        "contrast_id": "gate_a_1b_vs_3b_plus_readyset",
        "gate": "Gate_A",
        "contrast_role": "primary_computational",
        "candidate_arm_id": "1b",
        "reference_arm_id": "3b-plus-readyset",
        "cluster_unit": "target",
        "staged": False,
    },
    {
        "contrast_id": "gate_a_1b_vs_3b_refine_only",
        "gate": "Gate_A",
        "contrast_role": "primary_computational",
        "candidate_arm_id": "1b",
        "reference_arm_id": "3b-refine-only",
        "cluster_unit": "target",
        "staged": False,
    },
)

GATE_B_STAGED_HUMAN_CONTRASTS: tuple[dict[str, Any], ...] = (
    {
        "contrast_id": "gate_b_1a_vs_2",
        "gate": "Gate_B",
        "contrast_role": "staged_primary_human",
        "candidate_arm_id": "1a",
        "reference_arm_id": "2",
        "cluster_unit": "target_x_refiner",
        "staged": True,
    },
    {
        "contrast_id": "gate_b_1b_vs_2",
        "gate": "Gate_B",
        "contrast_role": "staged_primary_human",
        "candidate_arm_id": "1b",
        "reference_arm_id": "2",
        "cluster_unit": "target_x_refiner",
        "staged": True,
    },
)

SECONDARY_ARM3A_CONTRASTS: tuple[dict[str, Any], ...] = (
    {
        "contrast_id": "secondary_1a_vs_3a",
        "gate": "Gate_A_secondary",
        "contrast_role": "secondary_zero_override_reference",
        "candidate_arm_id": "1a",
        "reference_arm_id": "3a",
        "required_comparative_source_role": ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE,
        "cluster_unit": "target",
        "staged": False,
    },
    {
        "contrast_id": "secondary_1b_vs_3a",
        "gate": "Gate_A_secondary",
        "contrast_role": "secondary_zero_override_reference",
        "candidate_arm_id": "1b",
        "reference_arm_id": "3a",
        "required_comparative_source_role": ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE,
        "cluster_unit": "target",
        "staged": False,
    },
)

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:+~-]{0,127}\Z")
_RAW_PDB_ACCESSION_RE = re.compile(r"^[1-9][A-Za-z0-9]{3}\Z")
_FORBIDDEN_LITERAL_IDS: frozenset[str] = frozenset(
    {"true", "false", "null", "none", "nan", "inf", "-inf", "infinity", "-infinity"}
)
_ARM_ORDER_INDEX: dict[str, int] = {
    arm_id: idx for idx, arm_id in enumerate(CANONICAL_ARM_IDS)
}
_TIER_ORDER_INDEX: dict[str, int] = {
    tier_id: idx for idx, tier_id in enumerate(CANONICAL_TIER_IDS)
}

_REQUIRED_TARGET_KEYS: frozenset[str] = frozenset(
    {"target_id", "tier_id", "d_min", "source_sha256"}
)
_REQUIRED_SCHEDULED_CELL_KEYS: frozenset[str] = frozenset(
    {
        "target_id",
        "tier_id",
        "d_min",
        "arm_id",
        "source_role",
        "evaluator_id",
        "study_track_id",
        "workflow_track_id",
        "cell_id",
        "refiner_id",
        "session_id",
        "scheduled_disposition",
    }
)
_REQUIRED_OBSERVATION_ROW_KEYS: frozenset[str] = _REQUIRED_SCHEDULED_CELL_KEYS | {
    "status_code",
    "delta_r_free",
    "observation_sha256",
}
_REQUIRED_ADMITTED_PANEL_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "contract_version",
        "schedule_id",
        "synthetic",
        "synthetic_origin",
        "arm2_schedule_status",
        "source_pins",
        "targets",
        "scheduled_cells",
        "observations",
        "summary_counts",
        "registration_status",
        "development_frozen",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "selected_identifier",
        "panel_receipt_sha256",
    }
)
_REQUIRED_COMPLETION_LEDGER_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "contract_version",
        "schedule_id",
        "panel_receipt_sha256",
        "synthetic",
        "synthetic_origin",
        "arm2_schedule_status",
        "pending_excluded_from_terminal_retained_in_scheduled",
        "numerators_and_denominators_conserved",
        "overall",
        "by_tier",
        "by_arm",
        "by_tier_and_arm",
        "registration_status",
        "development_frozen",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "selected_identifier",
        "ledger_receipt_sha256",
    }
)


def _reject_extra_kwargs(extra_kwargs: Mapping[str, Any], *, context: str) -> None:
    if extra_kwargs:
        names = ", ".join(sorted(repr(k) for k in extra_kwargs))
        raise ValueError(f"{context} received unsupported keyword argument(s): {names}.")


def _validate_safe_id(
    value: Any,
    *,
    field_name: str,
    forbid_raw_pdb_accession: bool = False,
) -> str:
    checked = validate_non_empty_str(value, field_name=field_name)
    if _SAFE_ID_RE.fullmatch(checked) is None:
        raise ValueError(
            f"{field_name} must match {_SAFE_ID_RE.pattern!r}, got {value!r}."
        )
    if checked.lower() in _FORBIDDEN_LITERAL_IDS:
        raise ValueError(
            f"{field_name} cannot be a boolean, null, or non-finite literal string ({value!r})."
        )
    if forbid_raw_pdb_accession and _RAW_PDB_ACCESSION_RE.fullmatch(checked) is not None:
        raise ValueError(
            f"{field_name} ({value!r}) looks like an unmasked 4-character PDB accession; "
            "Stage 4 synthetic panels must use anonymized target identifiers (e.g. 'T001')."
        )
    return checked


def _validate_optional_safe_id(value: Any, *, field_name: str) -> str | None:
    if value is None:
        return None
    return _validate_safe_id(value, field_name=field_name)


def _validate_analysis_gate(analysis_gate: Any) -> str:
    checked = validate_non_empty_str(analysis_gate, field_name="analysis_gate")
    if checked not in _ANALYSIS_GATE_ALIASES:
        raise ValueError(
            f"analysis_gate must be an explicit supported gate domain in "
            f"{list(SUPPORTED_ANALYSIS_GATES)}, got {analysis_gate!r}."
        )
    return _ANALYSIS_GATE_ALIASES[checked]


def _stamp_and_validate_stage4_receipt(
    payload: Mapping[str, Any],
    *,
    digest_key: str,
    context: str,
) -> dict[str, Any]:
    """Stamp a Stage 4 result-free receipt, attach its canonical SHA-256, and re-validate output."""
    base = dict(payload)
    base.pop(digest_key, None)
    base["development_frozen"] = False
    stamped = stamp_result_free_receipt(base)
    stamped["development_frozen"] = False
    digest = canonical_json_sha256(stamped)
    stamped[digest_key] = digest
    _assert_valid_stage4_governance_envelope(stamped, context=context)
    return stamped


def _assert_valid_stage4_governance_envelope(
    receipt: Mapping[str, Any],
    *,
    context: str,
) -> None:
    """Validate that a receipt satisfies all five false governance flags, null identifier, and registration status."""
    assert_no_forged_status_claims(receipt, context=context)
    if receipt.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"{context}.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {receipt.get('registration_status')!r}."
        )
    for flag_name in (
        "development_frozen",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
    ):
        if flag_name not in receipt:
            raise ValueError(f"{context} is missing required governance flag {flag_name!r}.")
        val = receipt[flag_name]
        if not isinstance(val, bool) or val is not False:
            raise ValueError(
                f"{context}.{flag_name} must be strict bool False, got {val!r}."
            )
    if "selected_identifier" not in receipt or receipt["selected_identifier"] is not None:
        raise ValueError(
            f"{context}.selected_identifier must be None, "
            f"got {receipt.get('selected_identifier')!r}."
        )


def adapt_comparative_arm3a_source_role(source_role: Any) -> tuple[str, str]:
    """Adapt an explicit Stage 3 ``3a_derivative`` source role to canonical comparative ``Arm 3a``.

    Enforces the committed U08/U09 boundary:
    - Stage 3 comparative schedules label the ``common_analysis_derivative`` zero-override
      trajectory as ``3a_derivative`` to distinguish it from enclave-only controls.
    - In Stage 4 comparative analysis, canonical ``arm_id`` is ``"3a"``, and ONLY
      ``source_role == "3a_derivative"`` may populate ``Arm 3a``.
    - Enclave controls ``unmodified_parent_arm3a`` and ``hygiene_matched_pre_rsleep_control``
      (as well as bare ``"3a"`` or ``"common_analysis_derivative"`` without the explicit
      ``3a_derivative`` role) are rejected so control runs never silently enter a
      comparative ``Arm 3a`` cell.
    """
    role = validate_non_empty_str(source_role, field_name="source_role")
    if role in FORBIDDEN_COMPARATIVE_CONTROL_ROLES:
        raise ValueError(
            f"Enclave control role {role!r} is forbidden in comparative arm cells; "
            f"only {ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE!r} may adapt to canonical Arm '3a'."
        )
    if role != ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE:
        raise ValueError(
            f"Canonical Arm '3a' requires explicit source_role="
            f"{ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE!r}, got {role!r}."
        )
    return ("3a", ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE)


def _validate_arm_and_source_role(
    arm_id: Any,
    source_role: Any,
    *,
    context: str,
) -> tuple[str, str]:
    checked_arm = validate_non_empty_str(arm_id, field_name=f"{context}.arm_id")
    if checked_arm == ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE:
        raise ValueError(
            f"{context}.arm_id cannot be the Stage 3 source role "
            f"{ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE!r}; use canonical arm_id='3a' "
            f"with explicit source_role={ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE!r}."
        )
    if checked_arm in FORBIDDEN_COMPARATIVE_CONTROL_ROLES:
        raise ValueError(
            f"{context}.arm_id cannot be enclave control {checked_arm!r}; "
            f"allowed canonical arms are {list(CANONICAL_ARM_IDS)}."
        )
    if checked_arm not in _ARM_ORDER_INDEX:
        raise ValueError(
            f"{context}.arm_id must be one of {list(CANONICAL_ARM_IDS)}, got {arm_id!r}."
        )

    checked_role = validate_non_empty_str(
        source_role, field_name=f"{context}.source_role"
    )
    if checked_role in FORBIDDEN_COMPARATIVE_CONTROL_ROLES:
        raise ValueError(
            f"{context}.source_role rejects enclave control {checked_role!r} in comparative panel."
        )
    if checked_arm == "3a":
        return adapt_comparative_arm3a_source_role(checked_role)
    if checked_role != COMPARATIVE_DERIVATIVE_SOURCE_ROLE:
        raise ValueError(
            f"{context}.source_role for arm_id={checked_arm!r} must be "
            f"{COMPARATIVE_DERIVATIVE_SOURCE_ROLE!r}, got {checked_role!r}."
        )
    return (checked_arm, checked_role)


def _validate_target_tier_and_d_min(
    tier_id: Any,
    d_min: Any,
    *,
    context: str,
) -> tuple[str, float]:
    checked_tier = validate_non_empty_str(tier_id, field_name=f"{context}.tier_id")
    if checked_tier not in _TIER_ORDER_INDEX:
        raise ValueError(
            f"{context}.tier_id must be one of {list(CANONICAL_TIER_IDS)}, got {tier_id!r}."
        )
    checked_d_min = validate_finite_number(
        d_min,
        field_name=f"{context}.d_min",
        strictly_positive=True,
    )
    derived_tier = resolution_tier(checked_d_min).tier_id
    if checked_tier != derived_tier:
        raise ValueError(
            f"{context} tier_id/d_min mismatch: declared tier_id={checked_tier!r} "
            f"for d_min={checked_d_min!r}, but U01/U04 half-open cutoffs "
            f"(<{TIER_CUTOFF_T1_T2}, [{TIER_CUTOFF_T1_T2}, {TIER_CUTOFF_T2_T3}), "
            f"[{TIER_CUTOFF_T2_T3}, {TIER_CUTOFF_T3_T4}), >={TIER_CUTOFF_T3_T4}) "
            f"assign {derived_tier!r}."
        )
    return (checked_tier, float(checked_d_min))


def _validate_source_pins(
    source_pins: Any,
    *,
    context: str,
) -> dict[str, dict[str, str | None]]:
    if not isinstance(source_pins, Mapping) or len(source_pins) == 0:
        raise ValueError(
            f"{context}.source_pins must be a non-empty mapping of SHA-256 source pins."
        )
    normalized: dict[str, dict[str, str | None]] = {}
    seen_lower: set[str] = set()
    for raw_key, raw_val in sorted(source_pins.items(), key=lambda kv: str(kv[0])):
        pin_id = _validate_safe_id(raw_key, field_name=f"{context}.source_pins key")
        if pin_id.lower() in seen_lower:
            raise ValueError(
                f"{context}.source_pins contains duplicate or case-aliased pin key {pin_id!r}."
            )
        seen_lower.add(pin_id.lower())
        if isinstance(raw_val, str):
            sha = validate_sha256(
                raw_val, field_name=f"{context}.source_pins[{pin_id!r}]"
            )
            normalized[pin_id] = {"relpath": None, "sha256": sha}
        elif isinstance(raw_val, Mapping):
            allowed_keys = {"relpath", "sha256"}
            extra = set(raw_val.keys()) - allowed_keys
            if extra or "sha256" not in raw_val:
                raise ValueError(
                    f"{context}.source_pins[{pin_id!r}] mapping must contain 'sha256' "
                    f"and optional 'relpath' only, got keys {sorted(raw_val.keys())}."
                )
            sha = validate_sha256(
                raw_val["sha256"],
                field_name=f"{context}.source_pins[{pin_id!r}].sha256",
            )
            relpath_raw = raw_val.get("relpath")
            relpath = (
                None
                if relpath_raw is None
                else validate_portable_relpath(
                    relpath_raw,
                    field_name=f"{context}.source_pins[{pin_id!r}].relpath",
                )
            )
            normalized[pin_id] = {"relpath": relpath, "sha256": sha}
        else:
            raise ValueError(
                f"{context}.source_pins[{pin_id!r}] must be a 64-hex SHA-256 string or "
                f"mapping with 'sha256', got {type(raw_val).__name__}."
            )
    return normalized


def stats_contract(**extra_kwargs: Any) -> dict[str, Any]:
    """Return the versioned fixed U08/U03 statistical policy contract and unresolved live-study conventions."""
    _reject_extra_kwargs(extra_kwargs, context="stats_contract")
    payload: dict[str, Any] = {
        "schema": STAGE4_STATS_CONTRACT_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "stage4_status": STAGE4_STATUS,
        "stage4_slice": STAGE4_SLICE,
        "policy_authority_relpath": "ref/research/phenix_step1_user_selections_2026-11-15.md",
        "policy_section": "U08 (lines 154-180) and U03 (lines 72-85)",
        "live_inference_authorized": False,
        "scientific_readiness_achieved": False,
        "kernel_completion_implies_scientific_readiness": False,
        "numerical_inferential_kernels_implemented_in_this_slice": True,
        "any_numerical_inferential_kernels_implemented": True,
        "all_numerical_inferential_kernels_implemented": False,
        "numerical_inferential_kernel_suite_status": (
            NUMERICAL_INFERENTIAL_KERNEL_SUITE_STATUS
        ),
        "kernel_implementation_status": {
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
        "canonical_arm_ids": list(CANONICAL_ARM_IDS),
        "computational_arm_ids": list(COMPUTATIONAL_ARM_IDS),
        "human_arm_ids": list(HUMAN_ARM_IDS),
        "all_six_arms_strictly_unpooled": True,
        "arm_3a_comparative_source_role_adapter": ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE,
        "comparative_non_3a_source_role": COMPARATIVE_DERIVATIVE_SOURCE_ROLE,
        "forbidden_comparative_control_roles": list(FORBIDDEN_COMPARATIVE_CONTROL_ROLES),
        "schedule_dispositions": list(SCHEDULE_DISPOSITIONS),
        "pending_human_session_is_outcome_code": False,
        "pending_human_session_is_failure": False,
        "gate_a_primary_contrasts": [copy.deepcopy(c) for c in GATE_A_PRIMARY_CONTRASTS],
        "gate_b_staged_human_contrasts": [
            copy.deepcopy(c) for c in GATE_B_STAGED_HUMAN_CONTRASTS
        ],
        "secondary_arm3a_contrasts": [
            copy.deepcopy(c) for c in SECONDARY_ARM3A_CONTRASTS
        ],
        "contrast_counts": {
            "gate_a_primary": len(GATE_A_PRIMARY_CONTRASTS),
            "gate_b_staged_human": len(GATE_B_STAGED_HUMAN_CONTRASTS),
            "secondary_arm3a": len(SECONDARY_ARM3A_CONTRASTS),
            "total_declared_contrasts": (
                len(GATE_A_PRIMARY_CONTRASTS)
                + len(GATE_B_STAGED_HUMAN_CONTRASTS)
                + len(SECONDARY_ARM3A_CONTRASTS)
            ),
        },
        "multiplicity_policy": {
            "procedure": "holm_bonferroni_step_down",
            "alpha_two_sided": U08_ALPHA_TWO_SIDED,
            "alpha_one_sided_ni": U08_ALPHA_ONE_SIDED_NI,
        },
        "holm_bonferroni_kernel_policy": {
            "holm_convention": HOLM_STEP_DOWN_CONVENTION,
            "decision_comparison_rule": HOLM_DECISION_COMPARISON_RULE,
            "alpha_threshold_at_step_is_informational_only": True,
            "supported_alphas": list(SUPPORTED_HOLM_ALPHAS),
            "supported_hypothesis_sides": list(SUPPORTED_HOLM_HYPOTHESIS_SIDES),
            "requires_explicit_complete_named_family": True,
            "member_id_namespace_policy": HOLM_MEMBER_ID_NAMESPACE_POLICY,
            "reserved_governance_member_ids": list(
                HOLM_RESERVED_GOVERNANCE_MEMBER_IDS
            ),
            "reserved_governance_member_id_categories": {
                k: list(v)
                for k, v in HOLM_RESERVED_GOVERNANCE_MEMBER_ID_CATEGORIES.items()
            },
            "reserved_member_ids_case_insensitive": True,
            "reserved_member_id_constraint_kind": (
                "software_receipt_key_namespace_guard_not_scientific_policy"
            ),
            "live_multiplicity_family_selected": False,
        },
        "hodges_lehmann_kernel_policy": {
            "walsh_convention": HODGES_LEHMANN_WALSH_CONVENTION,
            "includes_diagonal_i_equal_j": True,
            "supported_numerical_domains": list(
                SUPPORTED_HODGES_LEHMANN_NUMERICAL_DOMAINS
            ),
            "max_walsh_pair_sample_size": MAX_WALSH_PAIR_SAMPLE_SIZE,
            "walsh_max_safe_abs_input": WALSH_MAX_SAFE_ABS_INPUT,
            "rejects_ordinal_rank_domain_carriers": True,
        },
        "ordinal_rank_test_kernel_policy": {
            "domain": ORDINAL_RANK_DOMAIN,
            "supported_wilcoxon_method_conventions": list(
                SUPPORTED_WILCOXON_METHOD_CONVENTIONS
            ),
            "supported_friedman_method_conventions": list(
                SUPPORTED_FRIEDMAN_METHOD_CONVENTIONS
            ),
            "max_wilcoxon_exact_sample_size": MAX_WILCOXON_EXACT_SAMPLE_SIZE,
            "requires_replayed_bound_rank_receipt_in_panel_mode": True,
            "requires_homogeneous_evaluator_track_workflow_cell_domain": True,
            "enforces_exact_binary64_half_integer_rank_inputs": True,
            "pending_human_session_makes_test_unavailable": True,
            "all_zero_wilcoxon_or_all_tied_friedman_marked_unavailable": True,
            "valid_zero_effect_q0_or_balanced_wilcoxon_p1_remains_available": True,
            "assesses_physical_ni_or_equivalence_margins": False,
            "live_rank_test_calibration_selected": False,
        },
        "tier_stratified_bca_kernel_policy": {
            "bca_conventions": list(SUPPORTED_BCA_METHOD_CONVENTIONS),
            "required_n_resamples": U08_BCA_BOOTSTRAP_RESAMPLES,
            "confidence_level_two_sided": U08_BCA_CONFIDENCE_LEVEL_TWO_SIDED,
            "upper_endpoint_one_sided_quantile": 0.975,
            "is_two_sided_97_5_interval": False,
            "gate_a_cluster_unit": "target",
            "gate_b_cluster_unit": "target_x_refiner",
            "within_tier_independent_resampling": True,
            "multi_stratum_within_tier_centered_scaled_jackknife": True,
            "pooled_delete_one_jackknife_forbidden": True,
            "jackknife_moment_normalization_convention": (
                BCA_JACKKNIFE_MOMENT_NORMALIZATION_CONVENTION
            ),
            "standard_error_normalization_convention": (
                BCA_STANDARD_ERROR_NORMALIZATION_CONVENTION
            ),
            "unrepresentable_raw_moments_reported_as_none_never_false_zero": True,
            "bias_correction_uses_half_bootstrap_ties": True,
            "supported_missing_outcome_conventions": list(
                SUPPORTED_BCA_MISSING_OUTCOME_CONVENTIONS
            ),
            "supported_cluster_repeat_conventions": list(
                SUPPORTED_BCA_CLUSTER_REPEAT_CONVENTIONS
            ),
            "complete_case_fallback_forbidden": True,
            "ordinal_rank_substitution_forbidden": True,
            "percentile_fallback_on_degenerate_bca_forbidden": True,
            "precomputed_bootstrap_distribution_validated_and_bound_before_early_returns": True,
            "max_walsh_pair_sample_size": MAX_WALSH_PAIR_SAMPLE_SIZE,
            "max_walsh_pair_floats_per_chunk": MAX_BCA_WALSH_PAIR_FLOATS_PER_CHUNK,
            "max_bca_sample_size_at_default_pair_ceiling": (
                MAX_BCA_WALSH_SAMPLE_SIZE_DEFAULT_CHUNK
            ),
            "single_row_exceeding_pair_ceiling_rejected": True,
            "pair_ceiling_enforced_before_triu_and_walsh_allocation": True,
            "pair_ceiling_scope": (
                "per_chunk_walsh_pair_float64_buffer_not_total_process_rss"
            ),
            "temporary_allocation_overhead_note": (
                BCA_WALSH_PAIR_CEILING_TEMPORARY_OVERHEAD_NOTE
            ),
            "computational_support_bound_not_scientific_threshold": True,
            "chunked_walsh_evaluation_preserves_rng_draw_order": True,
            "live_missing_outcome_estimand_selected": False,
            "live_human_repeat_weighting_selected": False,
        },
        "estimator_and_test_policy": {
            "primary_location_estimator": "hodges_lehmann_pseudomedian",
            "bootstrap_method": "tier_stratified_target_clustered_bca",
            "bca_bootstrap_resamples": U08_BCA_BOOTSTRAP_RESAMPLES,
            "gate_a_cluster_unit": "target",
            "gate_b_cluster_unit": "target_x_refiner",
            "nonparametric_tests": [
                "wilcoxon_signed_rank_full_denominator",
                "friedman_full_denominator",
            ],
        },
        "decision_margins_u03": {
            "non_inferiority_margin": U03_NON_INFERIORITY_MARGIN,
            "equivalence_bounds": list(U03_EQUIVALENCE_BOUNDS),
            "superiority_point_estimate_max": U03_SUPERIORITY_POINT_ESTIMATE_MAX,
            "superiority_upper_97_5_ci_exclusive_max": (
                U03_SUPERIORITY_UPPER_97_5_CI_EXCLUSIVE_MAX
            ),
            "superiority_requires_zero_t05_regression": True,
            "clean_null_do_no_harm_upper_97_5_ci_max": U03_CLEAN_NULL_UPPER_97_5_CI_MAX,
        },
        "natural_cubic_spline_policy": {
            "basis": "natural_cubic_spline",
            "predictor": "d_min_angstrom",
            "knots_angstrom": list(U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM),
            "knot_count": len(U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM),
            "boundary_knots_angstrom": list(
                U08_NATURAL_CUBIC_SPLINE_BOUNDARY_KNOTS_ANGSTROM
            ),
            "interior_knots_angstrom": list(
                U08_NATURAL_CUBIC_SPLINE_INTERIOR_KNOTS_ANGSTROM
            ),
            "faq_derived_knot_angstrom": 1.7,
            "supported_spline_conventions": list(
                SUPPORTED_NATURAL_CUBIC_SPLINE_CONVENTIONS
            ),
            "requires_explicit_spline_convention": True,
            "natural_boundary_second_derivative_zero": True,
            "explicit_linear_tail_continuation": True,
            "max_spline_evaluation_points": MAX_SPLINE_EVALUATION_POINTS,
            "interpolates_study_outcomes": False,
            "live_spline_model_selected": False,
        },
        "u08_status_codes": list(U08_STATUS_CODES),
        "u08_status_code_count": len(U08_STATUS_CODES),
        "completed_status_code": COMPLETED_STATUS_CODE,
        "failure_and_incommensurable_status_codes": list(U08_FAILURE_STATUS_CODES),
        "arm3a_only_status_code": ARM3A_AUTODETECT_MISMATCH_STATUS_CODE,
        "full_denominator_rank_policy": {
            "worst_rank_formula": U08_WORST_RANK_FORMULA,
            "tie_tolerance_delta_r_free": U08_RANK_TIE_TOLERANCE_DELTA_R_FREE,
            "ordering": "ascending_delta_r_free_lower_is_better",
            "ordinal_ranks_never_substituted_for_numerical_delta_r_free": True,
            "requires_explicit_analysis_gate": True,
            "supported_analysis_gates": list(SUPPORTED_ANALYSIS_GATES),
            "analysis_gate_arm_universes": {
                ANALYSIS_GATE_A_COMPUTATIONAL: {
                    "arm_ids": list(GATE_A_RANK_ARM_IDS),
                    "denominator_k": len(GATE_A_RANK_ARM_IDS),
                    "all_failed_mid_rank": 3.0,
                    "independent_of_arm2_completion_and_session_multiplicity": True,
                    "selected_study_gate": True,
                },
                ANALYSIS_GATE_B_STAGED_HUMAN: {
                    "arm_ids": list(GATE_B_RANK_ARM_IDS),
                    "denominator_k": len(GATE_B_RANK_ARM_IDS),
                    "all_failed_mid_rank": 2.0,
                    "block_scope": "per_target_evaluator_track_workflow_cell_refiner_session",
                    "controllers_or_human_repeats_pooled": False,
                    "live_human_repeat_weighting_selected": False,
                    "selected_study_gate": True,
                },
                ANALYSIS_GATE_SYNTHETIC_ALL6_TOY: {
                    "arm_ids": list(CANONICAL_ARM_IDS),
                    "denominator_k": len(CANONICAL_ARM_IDS),
                    "all_failed_mid_rank": 3.5,
                    "synthetic_unselected_all6_toy_domain": True,
                    "masquerades_as_gate_a_or_gate_b": False,
                    "selected_study_gate": False,
                },
            },
            "requires_replayed_bound_completion_ledger": True,
            "block_id_derivation": "canonical_json_sha256_of_complete_typed_block_identity_v1",
            "supported_synthetic_tie_group_policies": list(
                SUPPORTED_SYNTHETIC_TIE_GROUP_POLICIES
            ),
            "live_tie_grouping_selected": False,
        },
        "unresolved_live_study_conventions": list(UNRESOLVED_LIVE_STUDY_CONVENTIONS),
        "unresolved_live_study_convention_specs": copy.deepcopy(
            UNRESOLVED_LIVE_STUDY_CONVENTION_SPECS
        ),
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="contract_sha256",
        context="stats_contract",
    )


def _typed_nullable_str_sort_key(value: str | None) -> tuple[int, str]:
    """Order None strictly before any string without conflating None with '' or 'default'."""
    if value is None:
        return (0, "")
    return (1, str(value))


def _cell_identity_key(
    row: Mapping[str, Any],
) -> tuple[str, str, str, str, str | None, str | None, str | None, str]:
    """Return the 8-tuple canonical typed identity key for a scheduled or observed cell (#1692)."""
    return (
        str(row["target_id"]),
        str(row["evaluator_id"]),
        str(row["study_track_id"]),
        str(row["workflow_track_id"]),
        None if row["cell_id"] is None else str(row["cell_id"]),
        None if row["refiner_id"] is None else str(row["refiner_id"]),
        None if row["session_id"] is None else str(row["session_id"]),
        str(row["arm_id"]),
    )


def _cell_sort_key(
    row: Mapping[str, Any],
) -> tuple[str, str, str, str, tuple[int, str], tuple[int, str], tuple[int, str], int]:
    """Return a deterministic sort key ordering cells by typed block context and canonical arm order (#1692)."""
    return (
        str(row["target_id"]),
        str(row["evaluator_id"]),
        str(row["study_track_id"]),
        str(row["workflow_track_id"]),
        _typed_nullable_str_sort_key(row["cell_id"]),
        _typed_nullable_str_sort_key(row["refiner_id"]),
        _typed_nullable_str_sort_key(row["session_id"]),
        _ARM_ORDER_INDEX[str(row["arm_id"])],
    )


def _build_block_typed_identity(
    *,
    analysis_gate: str,
    target_id: str,
    evaluator_id: str,
    study_track_id: str,
    workflow_track_id: str,
    cell_id: str | None,
    refiner_id: str | None,
    session_id: str | None,
) -> dict[str, Any]:
    """Construct the canonical typed block identity distinguishing null vs. string fields (#1692)."""
    return {
        "schema": STAGE4_BLOCK_IDENTITY_SCHEMA,
        "analysis_gate": analysis_gate,
        "target_id": target_id,
        "evaluator_id": evaluator_id,
        "study_track_id": study_track_id,
        "workflow_track_id": workflow_track_id,
        "cell_id": {
            "kind": "null" if cell_id is None else "string",
            "value": None if cell_id is None else str(cell_id),
        },
        "refiner_id": {
            "kind": "null" if refiner_id is None else "string",
            "value": None if refiner_id is None else str(refiner_id),
        },
        "session_id": {
            "kind": "null" if session_id is None else "string",
            "value": None if session_id is None else str(session_id),
        },
    }


def _derive_block_id_and_identity(
    *,
    analysis_gate: str,
    target_id: str,
    evaluator_id: str,
    study_track_id: str,
    workflow_track_id: str,
    cell_id: str | None,
    refiner_id: str | None,
    session_id: str | None,
) -> tuple[str, dict[str, Any], str, str]:
    """Derive collision-resistant block_id from canonical JSON serialization of complete typed identity (#1692)."""
    typed_identity = _build_block_typed_identity(
        analysis_gate=analysis_gate,
        target_id=target_id,
        evaluator_id=evaluator_id,
        study_track_id=study_track_id,
        workflow_track_id=workflow_track_id,
        cell_id=cell_id,
        refiner_id=refiner_id,
        session_id=session_id,
    )
    canonical_identity_json = canonical_json_bytes(typed_identity).decode("utf-8")
    identity_sha256 = canonical_json_sha256(typed_identity)
    block_id = f"stage4_block_v1:{identity_sha256}"
    return (block_id, typed_identity, canonical_identity_json, identity_sha256)


def _validate_cell_common_fields(
    raw_row: Mapping[str, Any],
    *,
    context: str,
    target_registry: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    target_id = _validate_safe_id(
        raw_row["target_id"],
        field_name=f"{context}.target_id",
        forbid_raw_pdb_accession=True,
    )
    tier_id, d_min = _validate_target_tier_and_d_min(
        raw_row["tier_id"],
        raw_row["d_min"],
        context=context,
    )
    if target_id in target_registry:
        bound_target = target_registry[target_id]
        if bound_target["tier_id"] != tier_id or bound_target["d_min"] != d_min:
            raise ValueError(
                f"{context} has mixed metadata for target_id={target_id!r}: "
                f"row declares (tier_id={tier_id!r}, d_min={d_min!r}) vs. "
                f"target registry (tier_id={bound_target['tier_id']!r}, "
                f"d_min={bound_target['d_min']!r})."
            )
    else:
        raise ValueError(
            f"{context} references target_id={target_id!r} absent from schedule.targets."
        )

    arm_id, source_role = _validate_arm_and_source_role(
        raw_row["arm_id"],
        raw_row["source_role"],
        context=context,
    )
    evaluator_id = _validate_safe_id(
        raw_row["evaluator_id"],
        field_name=f"{context}.evaluator_id",
    )
    study_track_id = _validate_safe_id(
        raw_row["study_track_id"],
        field_name=f"{context}.study_track_id",
    )
    if study_track_id not in ALLOWED_STUDY_TRACK_IDS:
        raise ValueError(
            f"{context}.study_track_id must be one of {list(ALLOWED_STUDY_TRACK_IDS)}, "
            f"got {study_track_id!r}."
        )
    workflow_track_id = _validate_safe_id(
        raw_row["workflow_track_id"],
        field_name=f"{context}.workflow_track_id",
    )
    cell_id = _validate_optional_safe_id(
        raw_row["cell_id"],
        field_name=f"{context}.cell_id",
    )
    refiner_id = _validate_optional_safe_id(
        raw_row["refiner_id"],
        field_name=f"{context}.refiner_id",
    )
    session_id = _validate_optional_safe_id(
        raw_row["session_id"],
        field_name=f"{context}.session_id",
    )

    if arm_id == "2":
        if refiner_id is None or session_id is None:
            raise ValueError(
                f"{context} with arm_id='2' requires non-null refiner_id and session_id, "
                f"got refiner_id={refiner_id!r}, session_id={session_id!r}."
            )
    else:
        if refiner_id is not None or session_id is not None:
            raise ValueError(
                f"{context} with computational arm_id={arm_id!r} requires "
                f"refiner_id=None and session_id=None, got "
                f"refiner_id={refiner_id!r}, session_id={session_id!r}."
            )

    disposition = validate_non_empty_str(
        raw_row["scheduled_disposition"],
        field_name=f"{context}.scheduled_disposition",
    )
    if disposition not in SCHEDULE_DISPOSITIONS:
        raise ValueError(
            f"{context}.scheduled_disposition must be one of {list(SCHEDULE_DISPOSITIONS)}, "
            f"got {disposition!r}."
        )
    if disposition == PENDING_HUMAN_SESSION_DISPOSITION and arm_id != "2":
        raise ValueError(
            f"{context} cannot set scheduled_disposition="
            f"{PENDING_HUMAN_SESSION_DISPOSITION!r} on computational arm_id={arm_id!r}; "
            "only human Arm '2' may be pending_human_session."
        )

    return {
        "target_id": target_id,
        "tier_id": tier_id,
        "d_min": d_min,
        "arm_id": arm_id,
        "source_role": source_role,
        "evaluator_id": evaluator_id,
        "study_track_id": study_track_id,
        "workflow_track_id": workflow_track_id,
        "cell_id": cell_id,
        "refiner_id": refiner_id,
        "session_id": session_id,
        "scheduled_disposition": disposition,
    }


def _extract_validated_panel_slices(
    cells_or_observations: Sequence[Mapping[str, Any]],
    *,
    context: str,
) -> tuple[list[dict[str, Any]], str, int, int]:
    """Group validated rows into ``(target_id, evaluator_id, study_track_id, workflow_track_id, cell_id)`` slices (#1688).

    Enforces:
    - Every slice must contain all 5 canonical computational arms (``1a``, ``1b``, ``3a``,
      ``3b-refine-only``, ``3b-plus-readyset``) exactly once with ``refiner_id=None, session_id=None``.
    - Across a schedule/panel, either EVERY slice schedules at least one ``Arm 2`` session
      (``arm2_schedule_status = "scheduled_with_human_arm2"``) or EVERY slice is staged
      computational-only with zero ``Arm 2`` rows
      (``arm2_schedule_status = "staged_absent_computational_only"``). Partial/inconsistent
      omission of ``Arm 2`` on a subset of slices in a 6-arm schedule fails closed.
    """
    slices_map: dict[
        tuple[str, str, str, str, str | None],
        list[dict[str, Any]],
    ] = {}
    for row in cells_or_observations:
        slice_key = (
            str(row["target_id"]),
            str(row["evaluator_id"]),
            str(row["study_track_id"]),
            str(row["workflow_track_id"]),
            None if row["cell_id"] is None else str(row["cell_id"]),
        )
        slices_map.setdefault(slice_key, []).append(dict(row))

    any_arm2_present = any(str(r["arm_id"]) == "2" for r in cells_or_observations)
    arm2_schedule_status = (
        ARM2_SCHEDULE_STATUS_WITH_HUMAN
        if any_arm2_present
        else ARM2_SCHEDULE_STATUS_STAGED_ABSENT
    )

    ordered_slices: list[dict[str, Any]] = []
    gate_b_block_count = 0
    for slice_key in sorted(
        slices_map.keys(),
        key=lambda k: (k[0], k[1], k[2], k[3], _typed_nullable_str_sort_key(k[4])),
    ):
        slice_rows = slices_map[slice_key]
        comp_by_arm: dict[str, dict[str, Any]] = {}
        arm2_rows: list[dict[str, Any]] = []
        for row in slice_rows:
            arm_id = str(row["arm_id"])
            if arm_id == "2":
                arm2_rows.append(row)
            else:
                if arm_id in comp_by_arm:
                    raise ValueError(
                        f"{context} slice {slice_key!r} has duplicate computational arm {arm_id!r}."
                    )
                comp_by_arm[arm_id] = row

        missing_comp = [
            arm_id for arm_id in COMPUTATIONAL_ARM_IDS if arm_id not in comp_by_arm
        ]
        if missing_comp:
            raise ValueError(
                f"{context} slice {slice_key!r} is missing required canonical computational "
                f"arm(s): {missing_comp}; all 5 computational arms {list(COMPUTATIONAL_ARM_IDS)} "
                "are required."
            )
        if any_arm2_present and not arm2_rows:
            raise ValueError(
                f"{context} slice {slice_key!r} is missing required canonical arm(s): ['2']; "
                "when Arm 2 is scheduled in a panel, every comparative slice must schedule "
                "at least one Arm 2 session."
            )

        arm2_rows.sort(key=lambda r: (str(r["refiner_id"]), str(r["session_id"])))
        seen_sessions: set[tuple[str, str]] = set()
        for arm2_row in arm2_rows:
            sess_pair = (str(arm2_row["refiner_id"]), str(arm2_row["session_id"]))
            if sess_pair in seen_sessions:
                raise ValueError(
                    f"{context} slice {slice_key!r} has duplicate Arm 2 "
                    f"(refiner_id, session_id)={sess_pair!r}."
                )
            seen_sessions.add(sess_pair)

        gate_b_block_count += len(arm2_rows)
        first_comp = comp_by_arm["1a"]
        target_id, evaluator_id, study_track_id, workflow_track_id, cell_id = slice_key
        ordered_slices.append(
            {
                "target_id": target_id,
                "tier_id": str(first_comp["tier_id"]),
                "d_min": float(first_comp["d_min"]),
                "evaluator_id": evaluator_id,
                "study_track_id": study_track_id,
                "workflow_track_id": workflow_track_id,
                "cell_id": cell_id,
                "computational_by_arm": {
                    arm_id: copy.deepcopy(comp_by_arm[arm_id])
                    for arm_id in COMPUTATIONAL_ARM_IDS
                },
                "arm2_rows": [copy.deepcopy(r) for r in arm2_rows],
            }
        )

    gate_a_block_count = len(ordered_slices)
    return (
        ordered_slices,
        arm2_schedule_status,
        gate_a_block_count,
        gate_b_block_count,
    )


def _admit_scheduled_panel_nonrecursive(
    schedule: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]] | Mapping[str, Any],
) -> dict[str, Any]:
    """Shared non-recursive full admission implementation for initial inputs and receipt replay (#1688, #1689, #1690)."""
    if not isinstance(schedule, Mapping):
        raise ValueError(
            f"schedule must be a mapping, got {type(schedule).__name__}."
        )
    assert_no_forged_status_claims(schedule, context="schedule")

    required_schedule_keys = {
        "schema",
        "schedule_id",
        "synthetic",
        "synthetic_origin",
        "source_pins",
        "targets",
        "scheduled_cells",
    }
    if set(schedule.keys()) != required_schedule_keys:
        raise ValueError(
            f"schedule keys must be {sorted(required_schedule_keys)}, "
            f"got {sorted(schedule.keys())}."
        )
    if schedule["schema"] != STAGE4_SCHEDULE_SCHEMA:
        raise ValueError(
            f"schedule.schema must be {STAGE4_SCHEDULE_SCHEMA!r}, "
            f"got {schedule['schema']!r}."
        )
    schedule_id = _validate_safe_id(
        schedule["schedule_id"],
        field_name="schedule.schedule_id",
    )
    is_synthetic = validate_strict_bool(
        schedule["synthetic"],
        field_name="schedule.synthetic",
    )
    if not is_synthetic:
        raise ValueError("schedule.synthetic must be True for Stage 4 synthetic panels.")
    synthetic_origin = validate_non_empty_str(
        schedule["synthetic_origin"],
        field_name="schedule.synthetic_origin",
    )
    if synthetic_origin != OWNED_SYNTHETIC_ORIGIN:
        raise ValueError(
            f"schedule.synthetic_origin must be {OWNED_SYNTHETIC_ORIGIN!r}, "
            f"got {synthetic_origin!r}."
        )
    normalized_source_pins = _validate_source_pins(
        schedule["source_pins"],
        context="schedule",
    )

    raw_targets = schedule["targets"]
    if (
        isinstance(raw_targets, (str, bytes, Mapping))
        or not isinstance(raw_targets, Sequence)
        or len(raw_targets) == 0
    ):
        raise ValueError("schedule.targets must be a non-empty sequence of target mappings.")

    target_registry: dict[str, dict[str, Any]] = {}
    seen_targets_lower: set[str] = set()
    for idx, raw_t in enumerate(raw_targets):
        t_ctx = f"schedule.targets[{idx}]"
        if not isinstance(raw_t, Mapping):
            raise ValueError(f"{t_ctx} must be a mapping.")
        assert_no_forged_status_claims(raw_t, context=t_ctx)
        if set(raw_t.keys()) != _REQUIRED_TARGET_KEYS:
            raise ValueError(
                f"{t_ctx} keys must be {sorted(_REQUIRED_TARGET_KEYS)}, "
                f"got {sorted(raw_t.keys())}."
            )
        tid = _validate_safe_id(
            raw_t["target_id"],
            field_name=f"{t_ctx}.target_id",
            forbid_raw_pdb_accession=True,
        )
        if tid in target_registry or tid.lower() in seen_targets_lower:
            raise ValueError(
                f"{t_ctx} has duplicate or case-aliased target_id {tid!r}."
            )
        seen_targets_lower.add(tid.lower())
        tier_id, d_min = _validate_target_tier_and_d_min(
            raw_t["tier_id"],
            raw_t["d_min"],
            context=t_ctx,
        )
        source_sha = validate_sha256(
            raw_t["source_sha256"],
            field_name=f"{t_ctx}.source_sha256",
        )
        target_registry[tid] = {
            "target_id": tid,
            "tier_id": tier_id,
            "d_min": d_min,
            "source_sha256": source_sha,
        }

    raw_scheduled_cells = schedule["scheduled_cells"]
    if (
        isinstance(raw_scheduled_cells, (str, bytes, Mapping))
        or not isinstance(raw_scheduled_cells, Sequence)
        or len(raw_scheduled_cells) == 0
    ):
        raise ValueError(
            "schedule.scheduled_cells must be a non-empty sequence of cell mappings."
        )

    scheduled_by_key: dict[
        tuple[str, str, str, str, str | None, str | None, str | None, str],
        dict[str, Any],
    ] = {}
    referenced_target_ids: set[str] = set()
    for idx, raw_cell in enumerate(raw_scheduled_cells):
        c_ctx = f"schedule.scheduled_cells[{idx}]"
        if not isinstance(raw_cell, Mapping):
            raise ValueError(f"{c_ctx} must be a mapping.")
        assert_no_forged_status_claims(raw_cell, context=c_ctx)
        if set(raw_cell.keys()) != _REQUIRED_SCHEDULED_CELL_KEYS:
            raise ValueError(
                f"{c_ctx} keys must be {sorted(_REQUIRED_SCHEDULED_CELL_KEYS)}, "
                f"got {sorted(raw_cell.keys())}."
            )
        norm_cell = _validate_cell_common_fields(
            raw_cell,
            context=c_ctx,
            target_registry=target_registry,
        )
        cell_key = _cell_identity_key(norm_cell)
        if cell_key in scheduled_by_key:
            raise ValueError(
                f"{c_ctx} duplicates scheduled cell identity {cell_key!r}."
            )
        scheduled_by_key[cell_key] = norm_cell
        referenced_target_ids.add(norm_cell["target_id"])

    unreferenced_targets = sorted(set(target_registry.keys()) - referenced_target_ids)
    if unreferenced_targets:
        raise ValueError(
            f"schedule.targets contains target(s) with no scheduled cells: {unreferenced_targets}."
        )

    sorted_scheduled_cells = [
        scheduled_by_key[k]
        for k in sorted(
            scheduled_by_key.keys(),
            key=lambda key: _cell_sort_key(scheduled_by_key[key]),
        )
    ]
    _extract_validated_panel_slices(
        sorted_scheduled_cells,
        context="schedule.scheduled_cells",
    )

    if isinstance(observations, Mapping):
        assert_no_forged_status_claims(observations, context="observations")
        allowed_obs_env_keys = {
            "schema",
            "synthetic",
            "synthetic_origin",
            "source_pins",
            "observations",
        }
        required_obs_env_keys = {"schema", "synthetic", "observations"}
        if not required_obs_env_keys.issubset(set(observations.keys())) or (
            set(observations.keys()) - allowed_obs_env_keys
        ):
            raise ValueError(
                f"observations mapping keys must contain {sorted(required_obs_env_keys)} "
                f"(and optional 'synthetic_origin', 'source_pins'), "
                f"got {sorted(observations.keys())}."
            )
        if observations["schema"] != STAGE4_OBSERVATIONS_ENVELOPE_SCHEMA:
            raise ValueError(
                f"observations.schema must be {STAGE4_OBSERVATIONS_ENVELOPE_SCHEMA!r}, "
                f"got {observations['schema']!r}."
            )
        obs_syn = validate_strict_bool(
            observations["synthetic"],
            field_name="observations.synthetic",
        )
        if not obs_syn:
            raise ValueError("observations.synthetic must be True.")
        if "synthetic_origin" in observations:
            obs_origin = validate_non_empty_str(
                observations["synthetic_origin"],
                field_name="observations.synthetic_origin",
            )
            if obs_origin != OWNED_SYNTHETIC_ORIGIN:
                raise ValueError(
                    f"observations.synthetic_origin must be {OWNED_SYNTHETIC_ORIGIN!r}, "
                    f"got {obs_origin!r}."
                )
        if "source_pins" in observations:
            obs_pins = _validate_source_pins(
                observations["source_pins"],
                context="observations",
            )
            if obs_pins != normalized_source_pins:
                raise ValueError(
                    "observations.source_pins does not match schedule.source_pins."
                )
        raw_obs_seq = observations["observations"]
    elif not isinstance(observations, (str, bytes)) and isinstance(observations, Sequence):
        raw_obs_seq = observations
    else:
        raise ValueError(
            "observations must be a non-empty sequence of observation mappings or an "
            f"observations envelope mapping, got {type(observations).__name__}."
        )

    if (
        isinstance(raw_obs_seq, (str, bytes, Mapping))
        or not isinstance(raw_obs_seq, Sequence)
        or len(raw_obs_seq) == 0
    ):
        raise ValueError("observations must contain at least one observation mapping.")

    observed_by_key: dict[
        tuple[str, str, str, str, str | None, str | None, str | None, str],
        dict[str, Any],
    ] = {}
    for idx, raw_obs in enumerate(raw_obs_seq):
        o_ctx = f"observations[{idx}]"
        if not isinstance(raw_obs, Mapping):
            raise ValueError(f"{o_ctx} must be a mapping.")
        assert_no_forged_status_claims(raw_obs, context=o_ctx)
        if set(raw_obs.keys()) != _REQUIRED_OBSERVATION_ROW_KEYS:
            raise ValueError(
                f"{o_ctx} keys must be {sorted(_REQUIRED_OBSERVATION_ROW_KEYS)}, "
                f"got {sorted(raw_obs.keys())}."
            )
        norm_common = _validate_cell_common_fields(
            raw_obs,
            context=o_ctx,
            target_registry=target_registry,
        )
        obs_key = _cell_identity_key(norm_common)
        if obs_key in observed_by_key:
            raise ValueError(
                f"{o_ctx} duplicates observation cell identity {obs_key!r}."
            )
        if obs_key not in scheduled_by_key:
            raise ValueError(
                f"{o_ctx} cell identity {obs_key!r} is extraneous (not present in schedule.scheduled_cells)."
            )
        sched_cell = scheduled_by_key[obs_key]
        if norm_common != sched_cell:
            raise ValueError(
                f"{o_ctx} metadata/disposition mismatch against scheduled cell for {obs_key!r}: "
                f"observed {norm_common!r} vs. scheduled {sched_cell!r}."
            )

        obs_sha = validate_sha256(
            raw_obs["observation_sha256"],
            field_name=f"{o_ctx}.observation_sha256",
        )
        raw_status = raw_obs["status_code"]
        raw_delta = raw_obs["delta_r_free"]
        disposition = norm_common["scheduled_disposition"]

        if disposition == PENDING_HUMAN_SESSION_DISPOSITION:
            if raw_status is not None:
                raise ValueError(
                    f"{o_ctx} has scheduled_disposition={PENDING_HUMAN_SESSION_DISPOSITION!r} "
                    f"(not a terminal U08 outcome), so status_code must be None, got {raw_status!r}."
                )
            if raw_delta is not None:
                raise ValueError(
                    f"{o_ctx} has scheduled_disposition={PENDING_HUMAN_SESSION_DISPOSITION!r}, "
                    f"so delta_r_free must be None, got {raw_delta!r}."
                )
            checked_status: str | None = None
            checked_delta: float | None = None
        else:
            if raw_status is None:
                raise ValueError(
                    f"{o_ctx} has scheduled_disposition={SCHEDULED_ACTIVE_DISPOSITION!r} "
                    "and requires a terminal U08 status_code (got None)."
                )
            checked_status_str = validate_non_empty_str(
                raw_status,
                field_name=f"{o_ctx}.status_code",
            )
            if checked_status_str == PENDING_HUMAN_SESSION_DISPOSITION:
                raise ValueError(
                    f"{o_ctx}.status_code cannot be {PENDING_HUMAN_SESSION_DISPOSITION!r}; "
                    "pending_human_session is a schedule disposition, not a 9th U08 status code."
                )
            if checked_status_str not in U08_STATUS_CODES:
                raise ValueError(
                    f"{o_ctx}.status_code must be one of {list(U08_STATUS_CODES)}, "
                    f"got {raw_status!r}."
                )
            if (
                checked_status_str == ARM3A_AUTODETECT_MISMATCH_STATUS_CODE
                and norm_common["arm_id"] != "3a"
            ):
                raise ValueError(
                    f"{o_ctx}.status_code={ARM3A_AUTODETECT_MISMATCH_STATUS_CODE!r} is "
                    f"applicable only to canonical arm '3a', not arm {norm_common['arm_id']!r}."
                )
            checked_status = checked_status_str
            if checked_status == COMPLETED_STATUS_CODE:
                if raw_delta is None:
                    raise ValueError(
                        f"{o_ctx} with status_code={COMPLETED_STATUS_CODE!r} requires "
                        "a finite numeric delta_r_free (got None)."
                    )
                checked_delta = validate_finite_number(
                    raw_delta,
                    field_name=f"{o_ctx}.delta_r_free",
                    min_value=-1.0,
                    max_value=1.0,
                )
            else:
                if raw_delta is not None:
                    raise ValueError(
                        f"{o_ctx} with non-completed status_code={checked_status!r} "
                        f"must have delta_r_free=None (no invented numeric outcome), "
                        f"got {raw_delta!r}."
                    )
                checked_delta = None

        observed_by_key[obs_key] = {
            **norm_common,
            "status_code": checked_status,
            "delta_r_free": checked_delta,
            "observation_sha256": obs_sha,
        }

    missing_keys = [
        k
        for k in sorted(
            scheduled_by_key.keys(),
            key=lambda key: _cell_sort_key(scheduled_by_key[key]),
        )
        if k not in observed_by_key
    ]
    if missing_keys:
        raise ValueError(
            f"observations is missing {len(missing_keys)} scheduled cell(s); "
            f"first missing cell identity: {missing_keys[0]!r}."
        )

    sorted_targets = [
        target_registry[tid] for tid in sorted(target_registry.keys())
    ]
    sorted_observations = [
        observed_by_key[k]
        for k in sorted(
            observed_by_key.keys(),
            key=lambda key: _cell_sort_key(observed_by_key[key]),
        )
    ]
    _, arm2_schedule_status, gate_a_block_count, gate_b_block_count = (
        _extract_validated_panel_slices(
            sorted_observations,
            context="observations",
        )
    )
    compatible_block_count = (
        gate_b_block_count if gate_b_block_count > 0 else gate_a_block_count
    )

    payload: dict[str, Any] = {
        "schema": STAGE4_ADMITTED_PANEL_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "schedule_id": schedule_id,
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        "arm2_schedule_status": arm2_schedule_status,
        "source_pins": normalized_source_pins,
        "targets": sorted_targets,
        "scheduled_cells": sorted_scheduled_cells,
        "observations": sorted_observations,
        "summary_counts": {
            "target_count": len(sorted_targets),
            "scheduled_cell_count": len(sorted_scheduled_cells),
            "observation_count": len(sorted_observations),
            "gate_a_block_count": gate_a_block_count,
            "gate_b_block_count": gate_b_block_count,
            "compatible_block_count": compatible_block_count,
        },
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="panel_receipt_sha256",
        context="admitted_panel_receipt",
    )


def validate_scheduled_panel(
    schedule: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]] | Mapping[str, Any],
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Validate a caller-supplied owned-synthetic schedule and terminal/pending observations.

    Minimal explicit schema:
    - ``schedule`` mapping:
      * ``schema``: ``"phenix_stage4_scheduled_panel_schedule_v1"``
      * ``schedule_id``: non-empty safe identifier string
      * ``synthetic``: strict ``True``
      * ``synthetic_origin``: ``"owned_synthetic_stage4_panel_v1"``
      * ``source_pins``: non-empty mapping of pin IDs to 64-hex SHA-256 strings (or
        ``{"relpath": ..., "sha256": ...}`` mappings)
      * ``targets``: non-empty sequence of ``{"target_id", "tier_id", "d_min", "source_sha256"}``
      * ``scheduled_cells``: non-empty sequence of cell mappings with exact keys
        ``{"target_id", "tier_id", "d_min", "arm_id", "source_role", "evaluator_id",
        "study_track_id", "workflow_track_id", "cell_id", "refiner_id", "session_id",
        "scheduled_disposition"}``. Supports both full 6-arm schedules and staged
        computational-only schedules where ``Arm 2`` is absent across all slices (#1688).
    - ``observations`` sequence (or envelope mapping with ``schema="phenix_stage4_scheduled_panel_observations_v1"``,
      ``synthetic=True``, and ``observations=[...]``):
      * Each observation mapping has all 12 ``scheduled_cells`` keys plus
        ``{"status_code", "delta_r_free", "observation_sha256"}``.
      * When ``scheduled_disposition == "scheduled_active"``, ``status_code`` must be in
        ``U08_STATUS_CODES`` (with ``INCOMMENSURABLE_ARM3A_AUTODETECT_MISMATCH`` permitted
        ONLY on canonical arm ``"3a"``); ``delta_r_free`` must be a finite float/int (not bool)
        if and only if ``status_code == "COMPLETED_COMMENSURABLE"``, and ``None`` for all
        7 failure/incommensurability codes.
      * When ``scheduled_disposition == "pending_human_session"`` (allowed on ``Arm 2`` only),
        both ``status_code`` and ``delta_r_free`` must be ``None``.
    """
    _reject_extra_kwargs(extra_kwargs, context="validate_scheduled_panel")
    admitted = _admit_scheduled_panel_nonrecursive(schedule, observations)
    validate_admitted_panel_receipt(admitted)
    return admitted


def validate_admitted_panel_receipt(panel: Mapping[str, Any]) -> dict[str, Any]:
    """Re-validate an admitted scheduled-panel receipt via full non-recursive semantic replay (#1689, #1690)."""
    if not isinstance(panel, Mapping):
        raise ValueError(f"panel must be a mapping, got {type(panel).__name__}.")
    _assert_valid_stage4_governance_envelope(panel, context="panel")
    if set(panel.keys()) != _REQUIRED_ADMITTED_PANEL_KEYS:
        raise ValueError(
            f"panel keys must be {sorted(_REQUIRED_ADMITTED_PANEL_KEYS)}, "
            f"got {sorted(panel.keys())}."
        )
    if panel.get("schema") != STAGE4_ADMITTED_PANEL_SCHEMA:
        raise ValueError(
            f"panel.schema must be {STAGE4_ADMITTED_PANEL_SCHEMA!r}, "
            f"got {panel.get('schema')!r}."
        )
    if panel.get("contract_version") != STAGE4_STATS_CONTRACT_VERSION:
        raise ValueError(
            f"panel.contract_version must be {STAGE4_STATS_CONTRACT_VERSION!r}, "
            f"got {panel.get('contract_version')!r}."
        )
    if panel.get("arm2_schedule_status") not in ARM2_SCHEDULE_STATUSES:
        raise ValueError(
            f"panel.arm2_schedule_status must be one of {list(ARM2_SCHEDULE_STATUSES)}, "
            f"got {panel.get('arm2_schedule_status')!r}."
        )
    declared_sha = validate_sha256(
        panel.get("panel_receipt_sha256"),
        field_name="panel.panel_receipt_sha256",
    )
    without_sha = {k: v for k, v in panel.items() if k != "panel_receipt_sha256"}
    recomputed_sha = canonical_json_sha256(without_sha)
    if recomputed_sha != declared_sha:
        raise ValueError(
            f"panel.panel_receipt_sha256 mismatch: declared {declared_sha}, "
            f"recomputed {recomputed_sha}."
        )

    schedule_reconstruction = {
        "schema": STAGE4_SCHEDULE_SCHEMA,
        "schedule_id": panel.get("schedule_id"),
        "synthetic": panel.get("synthetic"),
        "synthetic_origin": panel.get("synthetic_origin"),
        "source_pins": panel.get("source_pins"),
        "targets": panel.get("targets"),
        "scheduled_cells": panel.get("scheduled_cells"),
    }
    observations_seq = panel.get("observations")
    if (
        isinstance(observations_seq, (str, bytes, Mapping))
        or not isinstance(observations_seq, Sequence)
    ):
        raise ValueError("panel.observations must be a sequence of observation mappings.")

    replayed = _admit_scheduled_panel_nonrecursive(
        schedule_reconstruction,
        observations_seq,
    )
    if panel.get("arm2_schedule_status") != replayed["arm2_schedule_status"]:
        raise ValueError(
            "panel.arm2_schedule_status mismatch against replayed admission: "
            f"declared {panel.get('arm2_schedule_status')!r}, "
            f"replayed {replayed['arm2_schedule_status']!r}."
        )
    if panel.get("summary_counts") != replayed["summary_counts"]:
        raise ValueError(
            "panel.summary_counts mismatch against replayed admission: "
            f"declared {panel.get('summary_counts')!r}, "
            f"replayed {replayed['summary_counts']!r}."
        )
    if canonical_json_bytes(panel) != canonical_json_bytes(replayed):
        raise ValueError(
            "panel receipt does not match canonical replayed admission receipt "
            "(non-canonical ordering, source_pins structure, or field drift)."
        )
    return copy.deepcopy(replayed)


def _summarize_observation_slice(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    status_counts: dict[str, int] = {code: 0 for code in U08_STATUS_CODES}
    scheduled_count = len(rows)
    pending_count = 0
    terminal_count = 0
    completed_count = 0
    failed_count = 0

    for row in rows:
        disp = row["scheduled_disposition"]
        status = row["status_code"]
        if disp == PENDING_HUMAN_SESSION_DISPOSITION:
            if status is not None:
                raise ValueError(
                    "Internal ledger invariant violated: pending row has non-null status_code."
                )
            pending_count += 1
        elif disp == SCHEDULED_ACTIVE_DISPOSITION:
            if status not in status_counts:
                raise ValueError(
                    f"Internal ledger invariant violated: unknown status_code {status!r}."
                )
            terminal_count += 1
            status_counts[status] += 1
            if status == COMPLETED_STATUS_CODE:
                completed_count += 1
            else:
                failed_count += 1
        else:
            raise ValueError(f"Unsupported scheduled_disposition {disp!r}.")

    if scheduled_count != terminal_count + pending_count:
        raise ValueError("Ledger conservation failure: scheduled != terminal + pending.")
    if terminal_count != completed_count + failed_count:
        raise ValueError("Ledger conservation failure: terminal != completed + failed.")
    if completed_count != status_counts[COMPLETED_STATUS_CODE]:
        raise ValueError("Ledger conservation failure: completed != COMPLETED_COMMENSURABLE count.")
    if failed_count != sum(status_counts[c] for c in U08_FAILURE_STATUS_CODES):
        raise ValueError("Ledger conservation failure: failed != sum of 7 failure codes.")
    if terminal_count != sum(status_counts.values()):
        raise ValueError("Ledger conservation failure: terminal != sum of 8 status codes.")

    return {
        "scheduled_count": scheduled_count,
        "terminal_count": terminal_count,
        "completed_count": completed_count,
        "failed_count": failed_count,
        "failed_or_incommensurable_count": failed_count,
        "pending_count": pending_count,
        "status_code_counts": status_counts,
        "completed_fraction_of_scheduled": (
            float(completed_count) / float(scheduled_count)
            if scheduled_count > 0
            else None
        ),
        "completed_fraction_of_terminal": (
            float(completed_count) / float(terminal_count)
            if terminal_count > 0
            else None
        ),
        "terminal_fraction_of_scheduled": (
            float(terminal_count) / float(scheduled_count)
            if scheduled_count > 0
            else None
        ),
        "pending_fraction_of_scheduled": (
            float(pending_count) / float(scheduled_count)
            if scheduled_count > 0
            else None
        ),
    }


def _compute_ledger_domains(
    observations: Sequence[Mapping[str, Any]],
    *,
    arm_ids: Sequence[str],
) -> tuple[
    dict[str, Any],
    dict[str, dict[str, Any]],
    dict[str, dict[str, Any]],
    dict[str, dict[str, dict[str, Any]]],
]:
    """Compute and verify conserved overall, per-tier, per-arm, and tier x arm summaries over arm_ids."""
    arm_id_set = set(arm_ids)
    filtered_obs = [r for r in observations if str(r["arm_id"]) in arm_id_set]
    overall = _summarize_observation_slice(filtered_obs)

    by_tier: dict[str, dict[str, Any]] = {}
    for tier_id in CANONICAL_TIER_IDS:
        tier_rows = [r for r in filtered_obs if r["tier_id"] == tier_id]
        by_tier[tier_id] = _summarize_observation_slice(tier_rows)

    by_arm: dict[str, dict[str, Any]] = {}
    for arm_id in arm_ids:
        arm_rows = [r for r in filtered_obs if r["arm_id"] == arm_id]
        arm_summary = _summarize_observation_slice(arm_rows)
        if arm_id != "2" and arm_summary["pending_count"] != 0:
            raise ValueError(
                f"Computational arm {arm_id!r} cannot have non-zero pending_count."
            )
        if (
            arm_id != "3a"
            and arm_summary["status_code_counts"][
                ARM3A_AUTODETECT_MISMATCH_STATUS_CODE
            ]
            != 0
        ):
            raise ValueError(
                f"Non-3a arm {arm_id!r} cannot have non-zero "
                f"{ARM3A_AUTODETECT_MISMATCH_STATUS_CODE!r} count."
            )
        by_arm[arm_id] = arm_summary

    by_tier_and_arm: dict[str, dict[str, dict[str, Any]]] = {}
    for tier_id in CANONICAL_TIER_IDS:
        by_tier_and_arm[tier_id] = {}
        for arm_id in arm_ids:
            cell_rows = [
                r
                for r in filtered_obs
                if r["tier_id"] == tier_id and r["arm_id"] == arm_id
            ]
            by_tier_and_arm[tier_id][arm_id] = _summarize_observation_slice(cell_rows)

    for count_key in (
        "scheduled_count",
        "terminal_count",
        "completed_count",
        "failed_count",
        "pending_count",
    ):
        tier_sum = sum(by_tier[t][count_key] for t in CANONICAL_TIER_IDS)
        arm_sum = sum(by_arm[a][count_key] for a in arm_ids)
        grid_sum = sum(
            by_tier_and_arm[t][a][count_key]
            for t in CANONICAL_TIER_IDS
            for a in arm_ids
        )
        if not (overall[count_key] == tier_sum == arm_sum == grid_sum):
            raise ValueError(
                f"Cross-domain conservation failure for {count_key}: "
                f"overall={overall[count_key]}, tier_sum={tier_sum}, "
                f"arm_sum={arm_sum}, grid_sum={grid_sum}."
            )

    for code in U08_STATUS_CODES:
        tier_code_sum = sum(
            by_tier[t]["status_code_counts"][code] for t in CANONICAL_TIER_IDS
        )
        arm_code_sum = sum(
            by_arm[a]["status_code_counts"][code] for a in arm_ids
        )
        if not (
            overall["status_code_counts"][code] == tier_code_sum == arm_code_sum
        ):
            raise ValueError(
                f"Cross-domain status_code_counts conservation failure for {code!r}."
            )

    return (overall, by_tier, by_arm, by_tier_and_arm)


def _compute_completion_ledger_from_validated_panel(
    checked_panel: Mapping[str, Any],
) -> dict[str, Any]:
    observations: list[dict[str, Any]] = list(checked_panel["observations"])
    overall, by_tier, by_arm, by_tier_and_arm = _compute_ledger_domains(
        observations,
        arm_ids=CANONICAL_ARM_IDS,
    )
    payload: dict[str, Any] = {
        "schema": STAGE4_COMPLETION_LEDGER_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "schedule_id": checked_panel["schedule_id"],
        "panel_receipt_sha256": checked_panel["panel_receipt_sha256"],
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        "arm2_schedule_status": checked_panel["arm2_schedule_status"],
        "pending_excluded_from_terminal_retained_in_scheduled": True,
        "numerators_and_denominators_conserved": True,
        "overall": overall,
        "by_tier": by_tier,
        "by_arm": by_arm,
        "by_tier_and_arm": by_tier_and_arm,
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="ledger_receipt_sha256",
        context="completion_ledger",
    )


def completion_ledger(
    panel: Mapping[str, Any],
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Compute and verify U08 scheduled, terminal, completed, failed, pending, and 8-code counts."""
    _reject_extra_kwargs(extra_kwargs, context="completion_ledger")
    checked_panel = validate_admitted_panel_receipt(panel)
    return _compute_completion_ledger_from_validated_panel(checked_panel)


def validate_completion_ledger_receipt(
    ledger_receipt: Mapping[str, Any],
    *,
    panel: Mapping[str, Any],
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Re-validate a completion-ledger receipt by replaying completion_ledger against the bound panel (#1691)."""
    _reject_extra_kwargs(extra_kwargs, context="validate_completion_ledger_receipt")
    if not isinstance(ledger_receipt, Mapping):
        raise ValueError(
            f"ledger_receipt must be a mapping, got {type(ledger_receipt).__name__}."
        )
    _assert_valid_stage4_governance_envelope(
        ledger_receipt,
        context="ledger_receipt",
    )
    if set(ledger_receipt.keys()) != _REQUIRED_COMPLETION_LEDGER_KEYS:
        raise ValueError(
            f"ledger_receipt keys must be {sorted(_REQUIRED_COMPLETION_LEDGER_KEYS)}, "
            f"got {sorted(ledger_receipt.keys())}."
        )
    if ledger_receipt.get("schema") != STAGE4_COMPLETION_LEDGER_SCHEMA:
        raise ValueError(
            f"ledger_receipt.schema must be {STAGE4_COMPLETION_LEDGER_SCHEMA!r}, "
            f"got {ledger_receipt.get('schema')!r}."
        )
    if ledger_receipt.get("contract_version") != STAGE4_STATS_CONTRACT_VERSION:
        raise ValueError(
            f"ledger_receipt.contract_version must be {STAGE4_STATS_CONTRACT_VERSION!r}, "
            f"got {ledger_receipt.get('contract_version')!r}."
        )
    declared_sha = validate_sha256(
        ledger_receipt.get("ledger_receipt_sha256"),
        field_name="ledger_receipt.ledger_receipt_sha256",
    )
    without_sha = {
        k: v for k, v in ledger_receipt.items() if k != "ledger_receipt_sha256"
    }
    recomputed_sha = canonical_json_sha256(without_sha)
    if recomputed_sha != declared_sha:
        raise ValueError(
            f"ledger_receipt.ledger_receipt_sha256 mismatch: declared {declared_sha}, "
            f"recomputed {recomputed_sha}."
        )

    checked_panel = validate_admitted_panel_receipt(panel)
    if ledger_receipt.get("panel_receipt_sha256") != checked_panel["panel_receipt_sha256"]:
        raise ValueError(
            "ledger_receipt.panel_receipt_sha256 does not match bound panel_receipt_sha256: "
            f"ledger={ledger_receipt.get('panel_receipt_sha256')!r}, "
            f"panel={checked_panel['panel_receipt_sha256']!r}."
        )
    expected_ledger = _compute_completion_ledger_from_validated_panel(checked_panel)
    if canonical_json_bytes(ledger_receipt) != canonical_json_bytes(expected_ledger):
        raise ValueError(
            "ledger_receipt contents do not match replayed completion_ledger(panel) "
            "for bound panel_receipt_sha256."
        )
    return copy.deepcopy(expected_ledger)


def _group_sorted_valid_rows_by_tie_policy(
    sorted_valid_rows: Sequence[Mapping[str, Any]],
    *,
    tie_group_policy: str,
    tolerance: float = U08_RANK_TIE_TOLERANCE_DELTA_R_FREE,
) -> list[list[dict[str, Any]]]:
    """Partition ascending-sorted valid rows into tie groups under an explicit synthetic convention."""
    if not sorted_valid_rows:
        return []

    groups: list[list[dict[str, Any]]] = [[dict(sorted_valid_rows[0])]]
    for row in sorted_valid_rows[1:]:
        val = float(row["delta_r_free"])
        current_group = groups[-1]
        if tie_group_policy == TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN:
            anchor_val = float(current_group[0]["delta_r_free"])
            within_tie = abs(val - anchor_val) <= tolerance
        elif tie_group_policy == TIE_GROUP_POLICY_SINGLE_LINKAGE_CHAIN:
            prev_val = float(current_group[-1]["delta_r_free"])
            within_tie = abs(val - prev_val) <= tolerance
        else:
            raise ValueError(f"Unsupported tie_group_policy {tie_group_policy!r}.")

        if within_tie:
            current_group.append(dict(row))
        else:
            groups.append([dict(row)])
    return groups


def _extract_blocks_for_analysis_gate(
    ordered_slices: Sequence[Mapping[str, Any]],
    *,
    analysis_gate: str,
    arm2_schedule_status: str,
) -> tuple[list[dict[str, Any]], tuple[str, ...]]:
    """Construct typed rank blocks for the explicit caller-selected analysis_gate (#1688, #1692)."""
    blocks: list[dict[str, Any]] = []
    seen_block_ids: set[str] = set()

    if analysis_gate == ANALYSIS_GATE_A_COMPUTATIONAL:
        gate_arm_ids = GATE_A_RANK_ARM_IDS
        for sl in ordered_slices:
            comp_by_arm = sl["computational_by_arm"]
            ordered_rows = [
                copy.deepcopy(comp_by_arm[arm_id]) for arm_id in GATE_A_RANK_ARM_IDS
            ]
            block_id, typed_identity, canonical_id_json, id_sha256 = (
                _derive_block_id_and_identity(
                    analysis_gate=analysis_gate,
                    target_id=str(sl["target_id"]),
                    evaluator_id=str(sl["evaluator_id"]),
                    study_track_id=str(sl["study_track_id"]),
                    workflow_track_id=str(sl["workflow_track_id"]),
                    cell_id=sl["cell_id"],
                    refiner_id=None,
                    session_id=None,
                )
            )
            if block_id in seen_block_ids:
                raise ValueError(f"Duplicate block_id {block_id!r} in Gate A blocks.")
            seen_block_ids.add(block_id)
            blocks.append(
                {
                    "block_id": block_id,
                    "block_identity": typed_identity,
                    "block_identity_canonical_json": canonical_id_json,
                    "block_identity_sha256": id_sha256,
                    "analysis_gate": analysis_gate,
                    "target_id": str(sl["target_id"]),
                    "tier_id": str(sl["tier_id"]),
                    "d_min": float(sl["d_min"]),
                    "evaluator_id": str(sl["evaluator_id"]),
                    "study_track_id": str(sl["study_track_id"]),
                    "workflow_track_id": str(sl["workflow_track_id"]),
                    "cell_id": sl["cell_id"],
                    "refiner_id": None,
                    "session_id": None,
                    "matched_comparator_lineage": None,
                    "rows": ordered_rows,
                }
            )
        return (blocks, gate_arm_ids)

    if analysis_gate == ANALYSIS_GATE_B_STAGED_HUMAN:
        if arm2_schedule_status != ARM2_SCHEDULE_STATUS_WITH_HUMAN:
            raise ValueError(
                f"analysis_gate={analysis_gate!r} requires scheduled human Arm '2' sessions, "
                f"but panel has arm2_schedule_status={arm2_schedule_status!r}."
            )
        gate_arm_ids = GATE_B_RANK_ARM_IDS
        for sl in ordered_slices:
            comp_by_arm = sl["computational_by_arm"]
            arm1a_row = comp_by_arm["1a"]
            arm1b_row = comp_by_arm["1b"]
            for arm2_row in sl["arm2_rows"]:
                refiner_id = str(arm2_row["refiner_id"])
                session_id = str(arm2_row["session_id"])
                block_id, typed_identity, canonical_id_json, id_sha256 = (
                    _derive_block_id_and_identity(
                        analysis_gate=analysis_gate,
                        target_id=str(sl["target_id"]),
                        evaluator_id=str(sl["evaluator_id"]),
                        study_track_id=str(sl["study_track_id"]),
                        workflow_track_id=str(sl["workflow_track_id"]),
                        cell_id=sl["cell_id"],
                        refiner_id=refiner_id,
                        session_id=session_id,
                    )
                )
                if block_id in seen_block_ids:
                    raise ValueError(f"Duplicate block_id {block_id!r} in Gate B blocks.")
                seen_block_ids.add(block_id)
                ordered_rows = [
                    copy.deepcopy(arm1a_row),
                    copy.deepcopy(arm1b_row),
                    copy.deepcopy(arm2_row),
                ]
                lineage = {
                    "human_arm_id": "2",
                    "refiner_id": refiner_id,
                    "session_id": session_id,
                    "human_scheduled_disposition": arm2_row["scheduled_disposition"],
                    "human_observation_sha256": arm2_row["observation_sha256"],
                    "matched_controller_observation_sha256_by_arm": {
                        "1a": arm1a_row["observation_sha256"],
                        "1b": arm1b_row["observation_sha256"],
                    },
                    "controllers_pooled": False,
                    "human_sessions_pooled": False,
                    "live_human_repeat_weighting_selected": False,
                }
                blocks.append(
                    {
                        "block_id": block_id,
                        "block_identity": typed_identity,
                        "block_identity_canonical_json": canonical_id_json,
                        "block_identity_sha256": id_sha256,
                        "analysis_gate": analysis_gate,
                        "target_id": str(sl["target_id"]),
                        "tier_id": str(sl["tier_id"]),
                        "d_min": float(sl["d_min"]),
                        "evaluator_id": str(sl["evaluator_id"]),
                        "study_track_id": str(sl["study_track_id"]),
                        "workflow_track_id": str(sl["workflow_track_id"]),
                        "cell_id": sl["cell_id"],
                        "refiner_id": refiner_id,
                        "session_id": session_id,
                        "matched_comparator_lineage": lineage,
                        "rows": ordered_rows,
                    }
                )
        return (blocks, gate_arm_ids)

    if analysis_gate == ANALYSIS_GATE_SYNTHETIC_ALL6_TOY:
        if arm2_schedule_status != ARM2_SCHEDULE_STATUS_WITH_HUMAN:
            raise ValueError(
                f"analysis_gate={analysis_gate!r} requires all 6 canonical arms including Arm '2', "
                f"but panel has arm2_schedule_status={arm2_schedule_status!r}."
            )
        gate_arm_ids = CANONICAL_ARM_IDS
        for sl in ordered_slices:
            arm2_rows = sl["arm2_rows"]
            if len(arm2_rows) != 1:
                raise ValueError(
                    f"analysis_gate={analysis_gate!r} is an unselected single-session 6-arm "
                    f"formula toy domain and refuses slice (target_id={sl['target_id']!r}) "
                    f"with {len(arm2_rows)} Arm '2' sessions; use Gate A or Gate B for "
                    "multi-session human overlap/repeat panels."
                )
            arm2_row = arm2_rows[0]
            refiner_id = str(arm2_row["refiner_id"])
            session_id = str(arm2_row["session_id"])
            comp_by_arm = sl["computational_by_arm"]
            block_rows_by_arm: dict[str, dict[str, Any]] = {
                **comp_by_arm,
                "2": arm2_row,
            }
            ordered_rows = [
                copy.deepcopy(block_rows_by_arm[arm_id])
                for arm_id in CANONICAL_ARM_IDS
            ]
            block_id, typed_identity, canonical_id_json, id_sha256 = (
                _derive_block_id_and_identity(
                    analysis_gate=analysis_gate,
                    target_id=str(sl["target_id"]),
                    evaluator_id=str(sl["evaluator_id"]),
                    study_track_id=str(sl["study_track_id"]),
                    workflow_track_id=str(sl["workflow_track_id"]),
                    cell_id=sl["cell_id"],
                    refiner_id=refiner_id,
                    session_id=session_id,
                )
            )
            if block_id in seen_block_ids:
                raise ValueError(
                    f"Duplicate block_id {block_id!r} in synthetic_all6_toy blocks."
                )
            seen_block_ids.add(block_id)
            blocks.append(
                {
                    "block_id": block_id,
                    "block_identity": typed_identity,
                    "block_identity_canonical_json": canonical_id_json,
                    "block_identity_sha256": id_sha256,
                    "analysis_gate": analysis_gate,
                    "target_id": str(sl["target_id"]),
                    "tier_id": str(sl["tier_id"]),
                    "d_min": float(sl["d_min"]),
                    "evaluator_id": str(sl["evaluator_id"]),
                    "study_track_id": str(sl["study_track_id"]),
                    "workflow_track_id": str(sl["workflow_track_id"]),
                    "cell_id": sl["cell_id"],
                    "refiner_id": refiner_id,
                    "session_id": session_id,
                    "matched_comparator_lineage": None,
                    "rows": ordered_rows,
                }
            )
        return (blocks, gate_arm_ids)

    raise ValueError(f"Unsupported analysis_gate {analysis_gate!r}.")


def rank_scheduled_arms(
    panel: Mapping[str, Any],
    *,
    analysis_gate: str,
    tie_group_policy: str,
    completion_ledger_receipt: Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Create explicit ordinal rank-domain receipts for the caller-specified analysis_gate (#1688, #1691, #1692).

    Enforces U08 rules:
    - Requires an explicit caller-supplied ``analysis_gate`` in :data:`SUPPORTED_ANALYSIS_GATES`:
      * ``ANALYSIS_GATE_A_COMPUTATIONAL`` (``"gate_a_computational_5arm_v1"``): ranks the 5
        canonical computational arms (``1a``, ``1b``, ``3a``, ``3b-refine-only``,
        ``3b-plus-readyset``, ``K = 5``) once per ``(target, evaluator, study_track,
        workflow_track, cell)`` slice, independent of ``Arm 2`` status, outcome, or
        session multiplicity. All 5 failed -> mid-rank ``3.0``.
      * ``ANALYSIS_GATE_B_STAGED_HUMAN`` (``"gate_b_staged_human_session_3arm_v1"``): ranks
        separate ``(target, evaluator, study_track, workflow_track, cell, refiner, session)``
        blocks over ``("1a", "1b", "2")`` (``K = 3``) with explicit matched-comparator
        lineage; a ``pending_human_session`` makes ONLY that specific Gate B session block
        unready. All 3 failed -> mid-rank ``2.0``.
      * ``ANALYSIS_GATE_SYNTHETIC_ALL6_TOY`` (``"synthetic_all6_formula_toy_unselected_v1"``):
        explicitly synthetic, unselected 6-arm formula-verification domain (``K = 6``) for
        single-session U08 worst-rank arithmetic fixtures (all 6 failed -> ``3.5``,
        4 valid + 2 failed -> ``5.5``), never masquerading as Gate A or Gate B.
    - Requires an explicit caller-supplied synthetic ``tie_group_policy`` in
      :data:`SUPPORTED_SYNTHETIC_TIE_GROUP_POLICIES` (``"complete_linkage_max_span_v1"``
      or ``"single_linkage_chain_v1"``); rejects missing/None/unknown policies and
      explicitly records ``live_tie_grouping_selected = False``.
    - Replays and binds the full-schedule completion ledger (:func:`completion_ledger` or
      caller-supplied ``completion_ledger_receipt`` verified via
      :func:`validate_completion_ledger_receipt`) to the identical ``panel_receipt_sha256``,
      and co-reports the separate ``analysis_gate_subset_ledger`` (#1691).
    - Derives collision-resistant ``block_id`` values from canonical JSON serialization of
      the complete typed block identity distinguishing ``None`` vs. literal strings (#1692).
    - Preserves numerical ``delta_r_free`` in a separate field and dictionary, never
      placing ordinal ranks into ``delta_r_free``.
    """
    _reject_extra_kwargs(extra_kwargs, context="rank_scheduled_arms")
    checked_gate = _validate_analysis_gate(analysis_gate)
    checked_policy = validate_non_empty_str(
        tie_group_policy,
        field_name="tie_group_policy",
    )
    if checked_policy not in SUPPORTED_SYNTHETIC_TIE_GROUP_POLICIES:
        raise ValueError(
            f"tie_group_policy must be an explicit supported synthetic convention in "
            f"{list(SUPPORTED_SYNTHETIC_TIE_GROUP_POLICIES)}, got {tie_group_policy!r}."
        )

    checked_panel = validate_admitted_panel_receipt(panel)
    if completion_ledger_receipt is not None:
        bound_ledger = validate_completion_ledger_receipt(
            completion_ledger_receipt,
            panel=checked_panel,
        )
    else:
        bound_ledger = _compute_completion_ledger_from_validated_panel(checked_panel)

    observations: list[dict[str, Any]] = list(checked_panel["observations"])
    ordered_slices, arm2_schedule_status, _, _ = _extract_validated_panel_slices(
        observations,
        context="panel.observations",
    )
    raw_blocks, gate_arm_ids = _extract_blocks_for_analysis_gate(
        ordered_slices,
        analysis_gate=checked_gate,
        arm2_schedule_status=arm2_schedule_status,
    )
    expected_k = len(gate_arm_ids)
    is_toy_all6 = checked_gate == ANALYSIS_GATE_SYNTHETIC_ALL6_TOY

    sub_overall, sub_by_tier, sub_by_arm, sub_by_tier_and_arm = (
        _compute_ledger_domains(
            observations,
            arm_ids=gate_arm_ids,
        )
    )
    analysis_gate_subset_ledger: dict[str, Any] = {
        "scope": "analysis_gate_observation_subset_only_not_full_schedule_ledger",
        "analysis_gate": checked_gate,
        "panel_receipt_sha256": checked_panel["panel_receipt_sha256"],
        "bound_full_schedule_ledger_sha256": bound_ledger["ledger_receipt_sha256"],
        "included_arm_ids": list(gate_arm_ids),
        "excluded_arm_ids": [
            a for a in CANONICAL_ARM_IDS if a not in set(gate_arm_ids)
        ],
        "overall": sub_overall,
        "by_tier": sub_by_tier,
        "by_arm": sub_by_arm,
        "by_tier_and_arm": sub_by_tier_and_arm,
    }

    block_receipts: list[dict[str, Any]] = []
    ready_block_count = 0
    unready_pending_block_count = 0

    for block in raw_blocks:
        rows = block["rows"]
        pending_rows = [
            r
            for r in rows
            if r["scheduled_disposition"] == PENDING_HUMAN_SESSION_DISPOSITION
        ]
        valid_rows = [
            r
            for r in rows
            if r["scheduled_disposition"] == SCHEDULED_ACTIVE_DISPOSITION
            and r["status_code"] == COMPLETED_STATUS_CODE
        ]
        failed_rows = [
            r
            for r in rows
            if r["scheduled_disposition"] == SCHEDULED_ACTIVE_DISPOSITION
            and r["status_code"] in U08_FAILURE_STATUS_CODES
        ]

        k_scheduled = len(rows)
        k_pending = len(pending_rows)
        k_valid = len(valid_rows)
        k_fail = len(failed_rows)
        if k_scheduled != expected_k or k_valid + k_fail + k_pending != k_scheduled:
            raise ValueError(
                f"Block {block['block_id']!r} failed {expected_k}-arm partition conservation."
            )

        numerical_delta_by_arm: dict[str, float | None] = {
            str(r["arm_id"]): (
                None if r["delta_r_free"] is None else float(r["delta_r_free"])
            )
            for r in rows
        }

        if k_pending > 0:
            unready_pending_block_count += 1
            arm_entries: list[dict[str, Any]] = []
            ranks_by_arm: dict[str, float | None] = {}
            for r in rows:
                arm_id = str(r["arm_id"])
                ranks_by_arm[arm_id] = None
                arm_entries.append(
                    {
                        "arm_id": arm_id,
                        "source_role": r["source_role"],
                        "scheduled_disposition": r["scheduled_disposition"],
                        "status_code": r["status_code"],
                        "delta_r_free": numerical_delta_by_arm[arm_id],
                        "ordinal_rank": None,
                        "rank_origin": "unready_block_pending_human_session",
                        "tie_group_index": None,
                        "observation_sha256": r["observation_sha256"],
                    }
                )
            block_receipts.append(
                {
                    "block_id": block["block_id"],
                    "block_identity": block["block_identity"],
                    "block_identity_canonical_json": block[
                        "block_identity_canonical_json"
                    ],
                    "block_identity_sha256": block["block_identity_sha256"],
                    "analysis_gate": checked_gate,
                    "synthetic_unselected_all6_toy_domain": is_toy_all6,
                    "is_selected_study_gate": not is_toy_all6,
                    "target_id": block["target_id"],
                    "tier_id": block["tier_id"],
                    "d_min": block["d_min"],
                    "evaluator_id": block["evaluator_id"],
                    "study_track_id": block["study_track_id"],
                    "workflow_track_id": block["workflow_track_id"],
                    "cell_id": block["cell_id"],
                    "refiner_id": block["refiner_id"],
                    "session_id": block["session_id"],
                    "matched_comparator_lineage": block[
                        "matched_comparator_lineage"
                    ],
                    "block_status": "unready_pending_human_session",
                    "analysis_ready": False,
                    "pending_imputed_as_failure": False,
                    "tie_group_policy": checked_policy,
                    "scheduled_arm_count": k_scheduled,
                    "valid_arm_count": k_valid,
                    "failed_arm_count": k_fail,
                    "pending_arm_count": k_pending,
                    "failed_mid_rank": None,
                    "rank_sum": None,
                    "tie_groups": [],
                    "ranks_by_arm": ranks_by_arm,
                    "numerical_delta_r_free_by_arm": numerical_delta_by_arm,
                    "arm_entries": arm_entries,
                }
            )
            continue

        ready_block_count += 1
        sorted_valid = sorted(
            valid_rows,
            key=lambda r: (
                float(r["delta_r_free"]),
                _ARM_ORDER_INDEX[str(r["arm_id"])],
            ),
        )
        sorted_failed = sorted(
            failed_rows,
            key=lambda r: _ARM_ORDER_INDEX[str(r["arm_id"])],
        )

        valid_groups = _group_sorted_valid_rows_by_tie_policy(
            sorted_valid,
            tie_group_policy=checked_policy,
            tolerance=U08_RANK_TIE_TOLERANCE_DELTA_R_FREE,
        )

        rank_assignment_by_arm: dict[str, tuple[float, str, int]] = {}
        tie_groups_meta: list[dict[str, Any]] = []
        cursor = 1
        for group_idx, grp in enumerate(valid_groups):
            start_pos = cursor
            end_pos = cursor + len(grp) - 1
            mid_rank = (float(start_pos) + float(end_pos)) / 2.0
            grp_arms = [str(item["arm_id"]) for item in grp]
            grp_vals = [float(item["delta_r_free"]) for item in grp]
            origin = (
                "completed_unique_rank"
                if len(grp) == 1
                else "completed_tied_mid_rank"
            )
            for arm_id in grp_arms:
                rank_assignment_by_arm[arm_id] = (mid_rank, origin, group_idx)
            tie_groups_meta.append(
                {
                    "tie_group_index": group_idx,
                    "group_kind": "completed_valid",
                    "arm_ids": grp_arms,
                    "start_position_1based": start_pos,
                    "end_position_1based": end_pos,
                    "assigned_mid_rank": mid_rank,
                    "min_delta_r_free": min(grp_vals),
                    "max_delta_r_free": max(grp_vals),
                    "span_delta_r_free": max(grp_vals) - min(grp_vals),
                }
            )
            cursor = end_pos + 1

        if k_fail > 0:
            failed_mid_rank: float | None = float(k_valid) + (float(k_fail) + 1.0) / 2.0
            fail_group_idx = len(tie_groups_meta)
            fail_arms = [str(item["arm_id"]) for item in sorted_failed]
            for arm_id in fail_arms:
                rank_assignment_by_arm[arm_id] = (
                    failed_mid_rank,
                    "failed_or_incommensurable_worst_mid_rank",
                    fail_group_idx,
                )
            tie_groups_meta.append(
                {
                    "tie_group_index": fail_group_idx,
                    "group_kind": "failed_or_incommensurable_worst_rank",
                    "arm_ids": fail_arms,
                    "start_position_1based": k_valid + 1,
                    "end_position_1based": k_scheduled,
                    "assigned_mid_rank": failed_mid_rank,
                    "min_delta_r_free": None,
                    "max_delta_r_free": None,
                    "span_delta_r_free": None,
                }
            )
        else:
            failed_mid_rank = None

        arm_entries = []
        ranks_by_arm = {}
        for r in rows:
            arm_id = str(r["arm_id"])
            assigned_rank, rank_origin, tie_idx = rank_assignment_by_arm[arm_id]
            ranks_by_arm[arm_id] = assigned_rank
            arm_entries.append(
                {
                    "arm_id": arm_id,
                    "source_role": r["source_role"],
                    "scheduled_disposition": r["scheduled_disposition"],
                    "status_code": r["status_code"],
                    "delta_r_free": numerical_delta_by_arm[arm_id],
                    "ordinal_rank": assigned_rank,
                    "rank_origin": rank_origin,
                    "tie_group_index": tie_idx,
                    "observation_sha256": r["observation_sha256"],
                }
            )

        rank_sum = sum(float(v) for v in ranks_by_arm.values() if v is not None)
        expected_rank_sum = float(k_scheduled * (k_scheduled + 1)) / 2.0
        if not math.isclose(rank_sum, expected_rank_sum, rel_tol=0.0, abs_tol=1e-12):
            raise ValueError(
                f"Rank sum conservation failed for block {block['block_id']!r}: "
                f"got {rank_sum}, expected {expected_rank_sum}."
            )

        block_receipts.append(
            {
                "block_id": block["block_id"],
                "block_identity": block["block_identity"],
                "block_identity_canonical_json": block[
                    "block_identity_canonical_json"
                ],
                "block_identity_sha256": block["block_identity_sha256"],
                "analysis_gate": checked_gate,
                "synthetic_unselected_all6_toy_domain": is_toy_all6,
                "is_selected_study_gate": not is_toy_all6,
                "target_id": block["target_id"],
                "tier_id": block["tier_id"],
                "d_min": block["d_min"],
                "evaluator_id": block["evaluator_id"],
                "study_track_id": block["study_track_id"],
                "workflow_track_id": block["workflow_track_id"],
                "cell_id": block["cell_id"],
                "refiner_id": block["refiner_id"],
                "session_id": block["session_id"],
                "matched_comparator_lineage": block[
                    "matched_comparator_lineage"
                ],
                "block_status": "ranked_complete_denominator",
                "analysis_ready": True,
                "pending_imputed_as_failure": False,
                "tie_group_policy": checked_policy,
                "scheduled_arm_count": k_scheduled,
                "valid_arm_count": k_valid,
                "failed_arm_count": k_fail,
                "pending_arm_count": 0,
                "failed_mid_rank": failed_mid_rank,
                "rank_sum": rank_sum,
                "tie_groups": tie_groups_meta,
                "ranks_by_arm": ranks_by_arm,
                "numerical_delta_r_free_by_arm": numerical_delta_by_arm,
                "arm_entries": arm_entries,
            }
        )

    payload: dict[str, Any] = {
        "schema": STAGE4_ORDINAL_RANK_RECEIPT_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "schedule_id": checked_panel["schedule_id"],
        "panel_receipt_sha256": checked_panel["panel_receipt_sha256"],
        "bound_completion_ledger_sha256": bound_ledger["ledger_receipt_sha256"],
        "bound_completion_ledger": bound_ledger,
        "analysis_gate_subset_ledger": analysis_gate_subset_ledger,
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        "analysis_gate": checked_gate,
        "analysis_gate_arm_ids": list(gate_arm_ids),
        "analysis_gate_denominator_k": expected_k,
        "synthetic_unselected_all6_toy_domain": is_toy_all6,
        "masquerades_as_gate_a_or_gate_b": False,
        "is_selected_study_gate": not is_toy_all6,
        "controllers_or_human_repeats_pooled": False,
        "live_human_repeat_weighting_selected": False,
        "tie_group_policy": checked_policy,
        "tie_group_policy_is_unresolved_live_convention": True,
        "live_tie_grouping_selected": False,
        "tie_tolerance_delta_r_free": U08_RANK_TIE_TOLERANCE_DELTA_R_FREE,
        "worst_rank_formula": U08_WORST_RANK_FORMULA,
        "ordinal_ranks_never_substituted_for_numerical_delta_r_free": True,
        "summary_counts": {
            "total_block_count": len(block_receipts),
            "ready_block_count": ready_block_count,
            "unready_pending_block_count": unready_pending_block_count,
            "scheduled_arm_count_per_block": expected_k,
        },
        "blocks": block_receipts,
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="rank_receipt_sha256",
        context="rank_scheduled_arms",
    )


def build_owned_synthetic_target_catalog(
    *,
    targets_per_tier: int = 12,
) -> list[dict[str, Any]]:
    """Build a pure-stdlib owned-synthetic target catalog across ``T1``..``T4`` (supports ``N = 48`` without vendor imports)."""
    count = validate_strict_int(
        targets_per_tier,
        field_name="targets_per_tier",
        min_value=1,
        max_value=64,
    )
    tier_d_min_ranges: tuple[tuple[str, float, float], ...] = (
        ("T1", 0.78, 1.06),
        ("T2", 1.12, 1.46),
        ("T3", 1.54, 2.72),
        ("T4", 2.82, 3.46),
    )
    targets: list[dict[str, Any]] = []
    target_seq = 1
    for tier_id, lo_d, hi_d in tier_d_min_ranges:
        for idx in range(count):
            frac = 0.0 if count == 1 else float(idx) / float(count - 1)
            d_min = round(lo_d + frac * (hi_d - lo_d), 4)
            tid = f"T{target_seq:03d}"
            seed_bytes = f"owned-synthetic-stage4-target-v1::{tid}::{tier_id}::{d_min:.4f}".encode(
                "utf-8"
            )
            targets.append(
                {
                    "target_id": tid,
                    "tier_id": tier_id,
                    "d_min": d_min,
                    "source_sha256": hashlib.sha256(seed_bytes).hexdigest(),
                }
            )
            target_seq += 1
    return targets


def build_owned_synthetic_scheduled_cells(
    targets: Sequence[Mapping[str, Any]],
    *,
    evaluator_id: str = "phenix_model_vs_data",
    study_track_id: str = "perturbation_recovery",
    workflow_track_id: str = "comparative_6arm",
    cell_id: str | None = None,
    pending_arm2_target_ids: Sequence[str] = (),
    include_human_arm2: bool = True,
) -> list[dict[str, Any]]:
    """Build canonical comparative scheduled cells (6-arm or computational-only 5-arm) for synthetic targets."""
    checked_include_human = validate_strict_bool(
        include_human_arm2,
        field_name="include_human_arm2",
    )
    pending_set = set(pending_arm2_target_ids)
    if not checked_include_human and pending_set:
        raise ValueError(
            "pending_arm2_target_ids must be empty when include_human_arm2=False."
        )
    arms_to_schedule = (
        CANONICAL_ARM_IDS if checked_include_human else COMPUTATIONAL_ARM_IDS
    )
    cells: list[dict[str, Any]] = []
    for idx, tgt in enumerate(targets):
        tid = str(tgt["target_id"])
        tier_id = str(tgt["tier_id"])
        d_min = float(tgt["d_min"])
        refiner_id = f"R0{(idx % 3) + 1}"
        session_id = f"S{idx + 1:03d}"
        for arm_id in arms_to_schedule:
            is_human = arm_id == "2"
            source_role = (
                ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE
                if arm_id == "3a"
                else COMPARATIVE_DERIVATIVE_SOURCE_ROLE
            )
            disposition = (
                PENDING_HUMAN_SESSION_DISPOSITION
                if (is_human and tid in pending_set)
                else SCHEDULED_ACTIVE_DISPOSITION
            )
            cells.append(
                {
                    "target_id": tid,
                    "tier_id": tier_id,
                    "d_min": d_min,
                    "arm_id": arm_id,
                    "source_role": source_role,
                    "evaluator_id": evaluator_id,
                    "study_track_id": study_track_id,
                    "workflow_track_id": workflow_track_id,
                    "cell_id": cell_id,
                    "refiner_id": refiner_id if is_human else None,
                    "session_id": session_id if is_human else None,
                    "scheduled_disposition": disposition,
                }
            )
    return cells


def _validate_hodges_lehmann_domain(domain: Any) -> str:
    checked = validate_non_empty_str(domain, field_name="domain")
    lowered = checked.lower()
    if (
        "rank" in lowered
        or "ordinal" in lowered
        or checked == STAGE4_ORDINAL_RANK_RECEIPT_SCHEMA
    ):
        raise ValueError(
            f"hodges_lehmann_pseudomedian rejects ordinal/rank domain {domain!r}; "
            "Hodges-Lehmann requires an explicit numerical domain in "
            f"{list(SUPPORTED_HODGES_LEHMANN_NUMERICAL_DOMAINS)}."
        )
    if checked not in _HODGES_LEHMANN_DOMAIN_ALIASES:
        raise ValueError(
            f"domain must be an explicit supported numerical domain in "
            f"{list(SUPPORTED_HODGES_LEHMANN_NUMERICAL_DOMAINS)}, got {domain!r}."
        )
    return _HODGES_LEHMANN_DOMAIN_ALIASES[checked]


def _extract_numerical_sequence_rejecting_rank_carriers(
    raw_input: Any,
    *,
    expected_domain: str,
    field_name: str,
) -> list[float]:
    if isinstance(raw_input, Mapping):
        assert_no_forged_status_claims(raw_input, context=field_name)
        forbidden_rank_keys = {
            "ordinal_rank",
            "ranks_by_arm",
            "rank_receipt_sha256",
            "tie_groups",
            "failed_mid_rank",
            "rank_origin",
        } & set(raw_input.keys())
        raw_schema = str(raw_input.get("schema", ""))
        raw_dom = str(raw_input.get("domain", ""))
        if (
            forbidden_rank_keys
            or raw_schema == STAGE4_ORDINAL_RANK_RECEIPT_SCHEMA
            or "rank" in raw_schema.lower()
            or "ordinal" in raw_schema.lower()
            or "rank" in raw_dom.lower()
            or "ordinal" in raw_dom.lower()
        ):
            raise ValueError(
                f"{field_name} rejects ordinal rank-domain carrier; ordinal ranks "
                "may never be presented or accepted as physical numerical Delta R_free."
            )
        if set(raw_input.keys()) != {"domain", "values"}:
            raise ValueError(
                f"{field_name} mapping must be an explicit numerical carrier with "
                f"exact keys ['domain', 'values'], got {sorted(raw_input.keys())}."
            )
        carrier_domain = _validate_hodges_lehmann_domain(raw_input["domain"])
        if carrier_domain != expected_domain:
            raise ValueError(
                f"{field_name}.domain ({carrier_domain!r}) does not match "
                f"requested domain ({expected_domain!r})."
            )
        seq = raw_input["values"]
    else:
        seq = raw_input

    if (
        isinstance(seq, (str, bytes, bytearray, Mapping, set, frozenset))
        or not isinstance(seq, Sequence)
        or len(seq) == 0
    ):
        raise ValueError(
            f"{field_name} must be a non-empty sequence of finite numeric values."
        )

    out: list[float] = []
    for idx, item in enumerate(seq):
        if isinstance(item, Mapping):
            raise ValueError(
                f"{field_name}[{idx}] must be a finite scalar float/int (not a mapping or rank record)."
            )
        val = validate_finite_number(item, field_name=f"{field_name}[{idx}]")
        out.append(float(val))
    return out


def hodges_lehmann_pseudomedian(
    paired_differences: Sequence[float | int] | Mapping[str, Any],
    *,
    domain: str,
    reference_values: Sequence[float | int] | Mapping[str, Any] | None = None,
    max_sample_size: int = MAX_WALSH_PAIR_SAMPLE_SIZE,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Compute the paired Hodges-Lehmann Walsh pseudomedian over all ``i <= j`` pairs including diagonal (Task 5213).

    Enforces:
    - Explicit ``domain`` in :data:`SUPPORTED_HODGES_LEHMANN_NUMERICAL_DOMAINS`
      (``"numerical_paired_delta_r_free_v1"`` or ``"numerical_synthetic_paired_difference_v1"``).
    - Rejects empty inputs, ``bool``, ``NaN``/``Inf``, and any ordinal rank-domain carrier
      or domain tag.
    - Enforces bounded computational size ``1 <= n <= max_sample_size`` (default ``4096``,
      ``8,390,656`` Walsh pairs) without ever silently truncating or subsampling pairs.
    - Guards intermediate binary64 Walsh addition ``x_i + x_j`` and midpoint averaging
      against overflow so ``inf``/``NaN`` can never be returned from extreme finite inputs.
    """
    _reject_extra_kwargs(extra_kwargs, context="hodges_lehmann_pseudomedian")
    checked_domain = _validate_hodges_lehmann_domain(domain)
    checked_max_n = validate_strict_int(
        max_sample_size,
        field_name="max_sample_size",
        min_value=1,
        max_value=MAX_WALSH_PAIR_SAMPLE_SIZE,
    )

    primary_vals = _extract_numerical_sequence_rejecting_rank_carriers(
        paired_differences,
        expected_domain=checked_domain,
        field_name="paired_differences",
    )
    if reference_values is not None:
        ref_vals = _extract_numerical_sequence_rejecting_rank_carriers(
            reference_values,
            expected_domain=checked_domain,
            field_name="reference_values",
        )
        if len(primary_vals) != len(ref_vals):
            raise ValueError(
                "paired_differences (candidate_values) and reference_values must have "
                f"equal length, got {len(primary_vals)} vs {len(ref_vals)}."
            )
        diffs: list[float] = []
        for idx, (cand_v, ref_v) in enumerate(zip(primary_vals, ref_vals)):
            diff_v = float(cand_v - ref_v)
            if not math.isfinite(diff_v):
                raise ValueError(
                    f"Paired difference candidate[{idx}] - reference[{idx}] "
                    f"({cand_v!r} - {ref_v!r}) overflowed binary64."
                )
            diffs.append(diff_v)
    else:
        diffs = primary_vals

    n = len(diffs)
    if n > checked_max_n:
        raise ValueError(
            f"Sample size n={n} exceeds max_sample_size={checked_max_n} "
            f"({n * (n + 1) // 2} Walsh pairs); refusing to truncate or subsample."
        )

    for idx, val in enumerate(diffs):
        if abs(val) > WALSH_MAX_SAFE_ABS_INPUT:
            raise ValueError(
                f"paired_differences[{idx}]={val!r} exceeds safe binary64 Walsh "
                f"addition bound (|x_i| <= {WALSH_MAX_SAFE_ABS_INPUT!r}); "
                "intermediate x_i + x_j would overflow binary64."
            )

    expected_pair_count = n * (n + 1) // 2
    walsh_averages: list[float] = []
    for i in range(n):
        x_i = diffs[i]
        for j in range(i, n):
            x_j = diffs[j]
            pair_sum = float(x_i + x_j)
            if not math.isfinite(pair_sum):
                raise ValueError(
                    f"Intermediate Walsh sum x[{i}] + x[{j}] ({x_i!r} + {x_j!r}) "
                    "overflowed binary64."
                )
            w_ij = float(0.5 * pair_sum)
            if not math.isfinite(w_ij):
                raise ValueError(
                    f"Walsh average (x[{i}] + x[{j}]) / 2 produced non-finite float."
                )
            walsh_averages.append(w_ij)

    if len(walsh_averages) != expected_pair_count:
        raise ValueError(
            "Internal Walsh pair conservation failure: "
            f"got {len(walsh_averages)}, expected {expected_pair_count}."
        )

    walsh_averages.sort()
    mid_idx = expected_pair_count // 2
    if expected_pair_count % 2 == 1:
        pseudomedian = float(walsh_averages[mid_idx])
    else:
        lo_w = float(walsh_averages[mid_idx - 1])
        hi_w = float(walsh_averages[mid_idx])
        mid_sum = float(lo_w + hi_w)
        if not math.isfinite(mid_sum):
            raise ValueError(
                "Intermediate Walsh median midpoint sum overflowed binary64."
            )
        pseudomedian = float(0.5 * mid_sum)

    if not math.isfinite(pseudomedian):
        raise ValueError("Computed Hodges-Lehmann pseudomedian is non-finite.")

    input_sha256 = canonical_json_sha256(
        {
            "domain": checked_domain,
            "paired_differences": list(diffs),
        }
    )
    payload: dict[str, Any] = {
        "schema": STAGE4_HODGES_LEHMANN_RECEIPT_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "estimator": "hodges_lehmann_walsh_pseudomedian",
        "walsh_convention": HODGES_LEHMANN_WALSH_CONVENTION,
        "includes_diagonal_i_equal_j": True,
        "domain": checked_domain,
        "domain_kind": "numerical",
        "is_ordinal_rank_domain": False,
        "ordinal_rank_carrier_rejected": True,
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        "live_inference_authorized": False,
        "sample_size": n,
        "walsh_pair_count": expected_pair_count,
        "max_supported_sample_size": checked_max_n,
        "safe_abs_input_bound": WALSH_MAX_SAFE_ABS_INPUT,
        "sample_truncated": False,
        "paired_differences": list(diffs),
        "input_sha256": input_sha256,
        "pseudomedian": pseudomedian,
        "min_walsh_average": float(walsh_averages[0]),
        "max_walsh_average": float(walsh_averages[-1]),
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="hl_receipt_sha256",
        context="hodges_lehmann_pseudomedian",
    )


def _validate_holm_member_id(value: Any, *, field_name: str) -> str:
    """Validate a Holm family member identifier and reject reserved governance field names (#1695)."""
    mid = _validate_safe_id(value, field_name=field_name)
    canonical_reserved = _HOLM_RESERVED_GOVERNANCE_MEMBER_IDS_LOWER.get(mid.lower())
    if canonical_reserved is not None:
        raise ValueError(
            f"{field_name} cannot use reserved governance/readiness field name "
            f"{mid!r} (matches reserved identifier {canonical_reserved!r} under "
            f"{HOLM_MEMBER_ID_NAMESPACE_POLICY!r}); Holm family member IDs are "
            "serialized as receipt mapping keys and cannot shadow Stage 3/4 "
            "governance fields."
        )
    return mid


def holm_bonferroni_adjustment(
    *,
    family_id: str,
    declared_member_ids: Sequence[str],
    raw_p_values: Sequence[Mapping[str, Any]] | Mapping[str, float | int],
    alpha: float = U08_ALPHA_TWO_SIDED,
    hypothesis_side: str | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Compute Holm-Bonferroni step-down adjusted p-values and rejection flags on an explicit named family (Task 5213 / 5238 / 5248).

    Enforces:
    - Non-empty ``family_id`` and explicit ordered ``declared_member_ids`` with no
      missing, duplicate, case-aliased, or undeclared extra members in ``raw_p_values``.
    - Explicit ``member_id`` namespace policy (:data:`HOLM_MEMBER_ID_NAMESPACE_POLICY`)
      rejecting canonical Stage 3/4 governance field names
      (:data:`HOLM_RESERVED_GOVERNANCE_MEMBER_IDS`, case-insensitively) on both
      ``declared_member_ids`` and supplied mapping/sequence ``raw_p_values`` before
      recursive governance scanning or step-down arithmetic (#1695).
    - Strict finite ``raw_p_value`` in ``[0.0, 1.0]`` (rejecting ``bool``, ``None``,
      ``NaN``, ``Inf``, ``< 0.0``, and ``> 1.0``).
    - ``alpha`` in ``(0.05, 0.025)`` corresponding to ``"two_sided"`` (``0.05``) or
      ``"one_sided_non_inferiority"`` (``0.025``).
    - Step-down cumulative maximum ``adjusted_p_k = min(1.0, max_{j <= k} (m - j + 1) * p_(j))``
      returning both step-sorted records and original ``declared_member_ids`` mappings.
    - Single authoritative numerical decision comparison ``adjusted_p_value <= alpha``
      (:data:`HOLM_DECISION_COMPARISON_RULE`) without epsilon/tolerance or demanding
      binary64 equivalence against separately rounded ``alpha / (m - k + 1)`` division
      thresholds (#1693); ``alpha_threshold_at_step`` is retained as an informational
      reference field only.
    - Explicitly records ``family_membership_is_explicit_synthetic_config = True`` and
      ``live_multiplicity_family_selected = False``.
    """
    _reject_extra_kwargs(extra_kwargs, context="holm_bonferroni_adjustment")
    checked_family_id = _validate_safe_id(family_id, field_name="family_id")

    if (
        isinstance(
            declared_member_ids, (str, bytes, bytearray, Mapping, set, frozenset)
        )
        or not isinstance(declared_member_ids, Sequence)
        or len(declared_member_ids) == 0
    ):
        raise ValueError(
            "declared_member_ids must be a non-empty sequence of unique member IDs."
        )

    checked_member_ids: list[str] = []
    seen_declared_lower: set[str] = set()
    for idx, raw_mid in enumerate(declared_member_ids):
        mid = _validate_holm_member_id(
            raw_mid,
            field_name=f"declared_member_ids[{idx}]",
        )
        if mid in checked_member_ids or mid.lower() in seen_declared_lower:
            raise ValueError(
                f"declared_member_ids contains duplicate or case-aliased member_id {mid!r}."
            )
        seen_declared_lower.add(mid.lower())
        checked_member_ids.append(mid)

    checked_alpha = validate_finite_number(alpha, field_name="alpha")
    if checked_alpha == U08_ALPHA_TWO_SIDED:
        expected_side = HOLM_HYPOTHESIS_SIDE_TWO_SIDED
    elif checked_alpha == U08_ALPHA_ONE_SIDED_NI:
        expected_side = HOLM_HYPOTHESIS_SIDE_ONE_SIDED_NI
    else:
        raise ValueError(
            f"alpha must be one of {list(SUPPORTED_HOLM_ALPHAS)} "
            f"(0.05 two-sided or 0.025 one-sided NI), got {alpha!r}."
        )

    if hypothesis_side is not None:
        checked_side = validate_non_empty_str(
            hypothesis_side,
            field_name="hypothesis_side",
        )
        if checked_side not in SUPPORTED_HOLM_HYPOTHESIS_SIDES:
            raise ValueError(
                f"hypothesis_side must be one of {list(SUPPORTED_HOLM_HYPOTHESIS_SIDES)}, "
                f"got {hypothesis_side!r}."
            )
        if checked_side != expected_side:
            raise ValueError(
                f"hypothesis_side={checked_side!r} does not match alpha={checked_alpha!r} "
                f"(expected {expected_side!r})."
            )
    else:
        checked_side = expected_side

    supplied_p_by_id: dict[str, float] = {}
    seen_supplied_lower: set[str] = set()
    if isinstance(raw_p_values, Mapping):
        if len(raw_p_values) == 0:
            raise ValueError("raw_p_values mapping must be non-empty.")
        for raw_k, raw_v in raw_p_values.items():
            if isinstance(
                raw_v, (Mapping, Sequence, set, frozenset)
            ) and not isinstance(raw_v, (str, bytes, bytearray)):
                assert_no_forged_status_claims(
                    {"nested": raw_v},
                    context=f"raw_p_values[{raw_k!r}]",
                )
            if (
                isinstance(raw_k, str)
                and raw_k in HOLM_RESERVED_GOVERNANCE_MEMBER_IDS
                and (isinstance(raw_v, bool) or not isinstance(raw_v, (int, float)))
            ):
                assert_no_forged_status_claims(raw_p_values, context="raw_p_values")
            mid = _validate_holm_member_id(raw_k, field_name="raw_p_values key")
            if mid in supplied_p_by_id or mid.lower() in seen_supplied_lower:
                raise ValueError(
                    f"raw_p_values contains duplicate or case-aliased member_id {mid!r}."
                )
            seen_supplied_lower.add(mid.lower())
            pval = validate_finite_number(
                raw_v,
                field_name=f"raw_p_values[{mid!r}]",
                min_value=0.0,
                max_value=1.0,
            )
            supplied_p_by_id[mid] = float(pval)
        assert_no_forged_status_claims(supplied_p_by_id, context="raw_p_values")
    elif (
        not isinstance(raw_p_values, (str, bytes, bytearray, set, frozenset))
        and isinstance(raw_p_values, Sequence)
        and len(raw_p_values) > 0
    ):
        for idx, item in enumerate(raw_p_values):
            item_ctx = f"raw_p_values[{idx}]"
            if not isinstance(item, Mapping):
                raise ValueError(f"{item_ctx} must be a mapping.")
            assert_no_forged_status_claims(item, context=item_ctx)
            if set(item.keys()) != {"member_id", "raw_p_value"}:
                raise ValueError(
                    f"{item_ctx} keys must be ['member_id', 'raw_p_value'], "
                    f"got {sorted(item.keys())}."
                )
            mid = _validate_holm_member_id(
                item["member_id"],
                field_name=f"{item_ctx}.member_id",
            )
            if mid in supplied_p_by_id or mid.lower() in seen_supplied_lower:
                raise ValueError(
                    f"{item_ctx} duplicates or case-aliases member_id {mid!r}."
                )
            seen_supplied_lower.add(mid.lower())
            pval = validate_finite_number(
                item["raw_p_value"],
                field_name=f"{item_ctx}.raw_p_value",
                min_value=0.0,
                max_value=1.0,
            )
            supplied_p_by_id[mid] = float(pval)
        assert_no_forged_status_claims(supplied_p_by_id, context="raw_p_values")
    else:
        raise ValueError(
            "raw_p_values must be a non-empty mapping of member_id -> p_value or "
            "a non-empty sequence of {'member_id', 'raw_p_value'} mappings."
        )

    declared_set = set(checked_member_ids)
    supplied_set = set(supplied_p_by_id.keys())
    missing_members = [m for m in checked_member_ids if m not in supplied_set]
    extra_members = sorted(supplied_set - declared_set)
    if missing_members or extra_members:
        raise ValueError(
            f"raw_p_values does not match declared_member_ids for family {checked_family_id!r}: "
            f"missing={missing_members}, undeclared_extra={extra_members}."
        )

    m = len(checked_member_ids)
    indexed_members = [
        (idx, mid, supplied_p_by_id[mid])
        for idx, mid in enumerate(checked_member_ids)
    ]
    sorted_members = sorted(
        indexed_members,
        key=lambda item: (item[2], item[0], item[1]),
    )

    sorted_entries: list[dict[str, Any]] = []
    by_member_id_unsorted: dict[str, dict[str, Any]] = {}
    running_max = 0.0
    step_down_stopped = False
    first_non_rejected_step_index_1based: int | None = None

    for step_idx_0, (orig_idx, mid, raw_p) in enumerate(sorted_members):
        step_k = step_idx_0 + 1
        multiplier = m - step_k + 1
        unclamped = float(multiplier) * float(raw_p)
        if not math.isfinite(unclamped):
            raise ValueError(
                f"Holm product overflowed for member_id={mid!r}."
            )
        if unclamped > running_max:
            running_max = unclamped
        adjusted_p = min(1.0, float(running_max))
        # Informational per-step reference threshold only (#1693):
        # binary64 division alpha / multiplier and multiplication multiplier * raw_p
        # round differently at rational boundaries (e.g. m=11, p=alpha/11), so
        # reject_null is derived solely from the authoritative adjusted_p <= alpha comparison.
        alpha_threshold = float(checked_alpha) / float(multiplier)
        if adjusted_p > checked_alpha:
            if not step_down_stopped:
                first_non_rejected_step_index_1based = step_k
            step_down_stopped = True
        reject_null = not step_down_stopped
        entry = {
            "step_index_1based": step_k,
            "original_index_0based": orig_idx,
            "member_id": mid,
            "raw_p_value": raw_p,
            "holm_multiplier": multiplier,
            "unclamped_step_product": unclamped,
            "adjusted_p_value": adjusted_p,
            "alpha_threshold_at_step": alpha_threshold,
            "reject_null": reject_null,
        }
        sorted_entries.append(entry)
        by_member_id_unsorted[mid] = entry

    original_order_entries = [
        copy.deepcopy(by_member_id_unsorted[mid]) for mid in checked_member_ids
    ]
    by_member_id = {
        mid: copy.deepcopy(by_member_id_unsorted[mid])
        for mid in checked_member_ids
    }
    adjusted_p_values_by_member_id = {
        mid: float(by_member_id_unsorted[mid]["adjusted_p_value"])
        for mid in checked_member_ids
    }
    adjusted_p_values_in_declared_order = [
        float(by_member_id_unsorted[mid]["adjusted_p_value"])
        for mid in checked_member_ids
    ]
    raw_p_values_in_declared_order = [
        float(by_member_id_unsorted[mid]["raw_p_value"])
        for mid in checked_member_ids
    ]
    rejected_member_ids = [
        mid
        for mid in checked_member_ids
        if bool(by_member_id_unsorted[mid]["reject_null"])
    ]

    family_config_sha256 = canonical_json_sha256(
        {
            "family_id": checked_family_id,
            "declared_member_ids": checked_member_ids,
            "alpha": checked_alpha,
            "hypothesis_side": checked_side,
            "raw_p_values_in_declared_order": raw_p_values_in_declared_order,
        }
    )

    payload: dict[str, Any] = {
        "schema": STAGE4_HOLM_BONFERRONI_RECEIPT_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "procedure": "holm_bonferroni_step_down",
        "holm_convention": HOLM_STEP_DOWN_CONVENTION,
        "decision_comparison_rule": HOLM_DECISION_COMPARISON_RULE,
        "alpha_threshold_at_step_is_informational_only": True,
        "member_id_namespace_policy": HOLM_MEMBER_ID_NAMESPACE_POLICY,
        "reserved_governance_member_ids": list(
            HOLM_RESERVED_GOVERNANCE_MEMBER_IDS
        ),
        "family_id": checked_family_id,
        "family_membership_is_explicit_synthetic_config": True,
        "live_multiplicity_family_selected": False,
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        "live_inference_authorized": False,
        "alpha": checked_alpha,
        "hypothesis_side": checked_side,
        "family_size": m,
        "declared_member_ids": list(checked_member_ids),
        "raw_p_values_in_declared_order": raw_p_values_in_declared_order,
        "adjusted_p_values_in_declared_order": adjusted_p_values_in_declared_order,
        "adjusted_p_values_by_member_id": adjusted_p_values_by_member_id,
        "rejected_member_ids": rejected_member_ids,
        "rejected_count": len(rejected_member_ids),
        "first_non_rejected_step_index_1based": first_non_rejected_step_index_1based,
        "sorted_entries": sorted_entries,
        "original_order_entries": original_order_entries,
        "by_member_id": by_member_id,
        "family_config_sha256": family_config_sha256,
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="holm_receipt_sha256",
        context="holm_bonferroni_adjustment",
    )


def validate_ordinal_rank_receipt(
    rank_receipt: Mapping[str, Any],
    *,
    panel: Mapping[str, Any],
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Re-validate an ordinal rank receipt by replaying rank_scheduled_arms against the bound panel (Task 5214)."""
    _reject_extra_kwargs(extra_kwargs, context="validate_ordinal_rank_receipt")
    if not isinstance(rank_receipt, Mapping):
        raise ValueError(
            f"rank_receipt must be a mapping, got {type(rank_receipt).__name__}."
        )
    _assert_valid_stage4_governance_envelope(
        rank_receipt,
        context="rank_receipt",
    )
    if rank_receipt.get("schema") != STAGE4_ORDINAL_RANK_RECEIPT_SCHEMA:
        raise ValueError(
            f"rank_receipt.schema must be {STAGE4_ORDINAL_RANK_RECEIPT_SCHEMA!r}, "
            f"got {rank_receipt.get('schema')!r}."
        )
    if rank_receipt.get("contract_version") != STAGE4_STATS_CONTRACT_VERSION:
        raise ValueError(
            f"rank_receipt.contract_version must be {STAGE4_STATS_CONTRACT_VERSION!r}, "
            f"got {rank_receipt.get('contract_version')!r}."
        )
    declared_sha = validate_sha256(
        rank_receipt.get("rank_receipt_sha256"),
        field_name="rank_receipt.rank_receipt_sha256",
    )
    without_sha = {
        k: v for k, v in rank_receipt.items() if k != "rank_receipt_sha256"
    }
    recomputed_sha = canonical_json_sha256(without_sha)
    if recomputed_sha != declared_sha:
        raise ValueError(
            f"rank_receipt.rank_receipt_sha256 mismatch: declared {declared_sha}, "
            f"recomputed {recomputed_sha}."
        )

    checked_panel = validate_admitted_panel_receipt(panel)
    if rank_receipt.get("panel_receipt_sha256") != checked_panel["panel_receipt_sha256"]:
        raise ValueError(
            "rank_receipt.panel_receipt_sha256 does not match bound panel_receipt_sha256: "
            f"rank_receipt={rank_receipt.get('panel_receipt_sha256')!r}, "
            f"panel={checked_panel['panel_receipt_sha256']!r}."
        )
    bound_ledger_raw = rank_receipt.get("bound_completion_ledger")
    if not isinstance(bound_ledger_raw, Mapping):
        raise ValueError("rank_receipt.bound_completion_ledger must be a mapping.")

    expected_rank = rank_scheduled_arms(
        checked_panel,
        analysis_gate=str(rank_receipt.get("analysis_gate", "")),
        tie_group_policy=str(rank_receipt.get("tie_group_policy", "")),
        completion_ledger_receipt=bound_ledger_raw,
    )
    if canonical_json_bytes(rank_receipt) != canonical_json_bytes(expected_rank):
        raise ValueError(
            "rank_receipt contents do not match replayed rank_scheduled_arms(panel) "
            "for bound panel_receipt_sha256 (mutated rank values or blocks rejected)."
        )
    return copy.deepcopy(expected_rank)


def _validate_half_integer_ordinal_value(
    value: Any,
    *,
    field_name: str,
    min_value: float | None = None,
) -> float:
    """Validate an exact binary64 half-integer ordinal rank or rank-difference value without epsilon rounding (#1697)."""
    if (
        not isinstance(value, bool)
        and isinstance(value, int)
        and abs(value) > (1 << 51)
    ):
        raise ValueError(
            f"{field_name} exceeds the supported exact binary64 half-integer "
            f"ordinal range (|x| <= {1 << 51}) (#1697)."
        )
    try:
        val = validate_finite_number(
            value,
            field_name=field_name,
            min_value=min_value,
        )
    except OverflowError as exc:
        raise ValueError(
            f"{field_name} overflows binary64 float conversion and is outside "
            "the supported ordinal half-integer domain (#1697)."
        ) from exc
    doubled = 2.0 * float(val)
    if (
        not math.isfinite(doubled)
        or abs(doubled) > float(1 << 52)
        or not doubled.is_integer()
    ):
        raise ValueError(
            f"{field_name} must be an exact binary64 half-integer ordinal "
            "rank value (exact multiple of 0.5 within binary64 half-integer precision); "
            "continuous or nearby non-half-integer values and extreme overflow inputs "
            "are forbidden in ordinal rank-test kernels (#1697)."
        )
    doubled_int = int(doubled)
    reconstructed = float(doubled_int) / 2.0
    if reconstructed != float(val):
        raise ValueError(
            f"{field_name} is not an exact binary64 half-integer value (#1697)."
        )
    return 0.0 if val == 0.0 else float(val)


def _encode_typed_nullable_str(value: str | None) -> dict[str, Any]:
    """Encode an optional string as a canonical {'kind': 'null'|'string', 'value': ...} dict (#1692, #1696)."""
    return {
        "kind": "null" if value is None else "string",
        "value": None if value is None else str(value),
    }


def _extract_homogeneous_panel_test_domain(
    blocks: Sequence[Mapping[str, Any]],
    *,
    context: str,
) -> tuple[dict[str, Any], str]:
    """Require all rank_receipt blocks to share one homogeneous (evaluator_id, study_track_id, workflow_track_id, cell_id) domain (#1696)."""
    if not blocks:
        raise ValueError(f"{context} requires at least one block in rank_receipt.")
    seen_domains: list[tuple[str, str, str, str | None]] = []
    seen_set: set[tuple[str, str, str, str | None]] = set()
    for blk in blocks:
        key = (
            str(blk["evaluator_id"]),
            str(blk["study_track_id"]),
            str(blk["workflow_track_id"]),
            None if blk["cell_id"] is None else str(blk["cell_id"]),
        )
        if key not in seen_set:
            seen_set.add(key)
            seen_domains.append(key)

    if len(seen_domains) > 1:
        formatted = [
            {
                "evaluator_id": d[0],
                "study_track_id": d[1],
                "workflow_track_id": d[2],
                "cell_id": d[3],
            }
            for d in seen_domains
        ]
        raise ValueError(
            f"{context} requires a single homogeneous (evaluator_id, study_track_id, "
            f"workflow_track_id, cell_id) analysis domain across all {len(blocks)} "
            f"rank_receipt blocks, but found {len(seen_domains)} distinct domains "
            f"{formatted}; pooling across evaluators, study tracks, workflow tracks, "
            "or cell IDs (including None vs 'default') is forbidden (#1696)."
        )

    eval_id, study_id, wf_id, cell_id = seen_domains[0]
    typed_cell = _encode_typed_nullable_str(cell_id)
    typed_domain_for_hash = {
        "evaluator_id": eval_id,
        "study_track_id": study_id,
        "workflow_track_id": wf_id,
        "cell_id": typed_cell,
    }
    domain_sha256 = canonical_json_sha256(typed_domain_for_hash)
    analysis_domain = {
        "evaluator_id": eval_id,
        "study_track_id": study_id,
        "workflow_track_id": wf_id,
        "cell_id": cell_id,
        "typed_cell_id": typed_cell,
    }
    return (analysis_domain, domain_sha256)


def _validate_and_analyze_ordinal_rank_row(
    row: Sequence[Any],
    *,
    expected_k: int,
    context: str,
) -> tuple[list[float], list[int], int]:
    """Validate that a row of length K is a valid mid-rank assignment of 1..K and return (ranks, tie_sizes, sum_t3_minus_t)."""
    if (
        isinstance(row, (str, bytes, bytearray, Mapping, set, frozenset))
        or not isinstance(row, Sequence)
        or len(row) != expected_k
    ):
        raise ValueError(
            f"{context} must be a sequence of length K={expected_k}."
        )
    cleaned: list[float] = [
        _validate_half_integer_ordinal_value(
            item,
            field_name=f"{context}[{idx}]",
            min_value=1.0,
        )
        for idx, item in enumerate(row)
    ]
    sorted_vals = sorted(cleaned)
    tie_sizes: list[int] = []
    sum_t3_minus_t = 0
    cursor = 0
    while cursor < expected_k:
        end = cursor
        while (
            end + 1 < expected_k
            and sorted_vals[end + 1] == sorted_vals[cursor]
        ):
            end += 1
        start_pos_1based = cursor + 1
        end_pos_1based = end + 1
        expected_mid = (float(start_pos_1based) + float(end_pos_1based)) / 2.0
        actual_val = sorted_vals[cursor]
        if actual_val != expected_mid:
            raise ValueError(
                f"{context} is not a valid full-denominator mid-rank assignment of "
                f"1..{expected_k}: tie group at positions {start_pos_1based}..{end_pos_1based} "
                f"has rank {actual_val!r}, expected mid-rank {expected_mid!r}."
            )
        t_size = end_pos_1based - start_pos_1based + 1
        tie_sizes.append(t_size)
        sum_t3_minus_t += t_size**3 - t_size
        cursor = end + 1
    return (cleaned, tie_sizes, sum_t3_minus_t)


def _compute_zsplit_exact_wilcoxon_dp(
    rank_differences: Sequence[float],
) -> dict[str, Any]:
    """Compute exact zsplit Wilcoxon signed-rank statistics and two-sided conditional sign-DP p-value."""
    n_total = len(rank_differences)
    indexed_abs = sorted(
        [(idx, abs(float(d)), float(d)) for idx, d in enumerate(rank_differences)],
        key=lambda item: (item[1], item[0]),
    )

    abs_ranks_by_index = [0.0] * n_total
    doubled_ranks_by_index = [0] * n_total
    abs_tie_groups: list[dict[str, Any]] = []
    cursor = 0
    while cursor < n_total:
        end = cursor
        while (
            end + 1 < n_total
            and indexed_abs[end + 1][1] == indexed_abs[cursor][1]
        ):
            end += 1
        start_pos = cursor + 1
        end_pos = end + 1
        doubled_mid_rank = start_pos + end_pos
        mid_rank = float(doubled_mid_rank) / 2.0
        is_zero_group = indexed_abs[cursor][1] == 0.0
        orig_indices = [indexed_abs[pos][0] for pos in range(cursor, end + 1)]
        for orig_idx in orig_indices:
            abs_ranks_by_index[orig_idx] = mid_rank
            doubled_ranks_by_index[orig_idx] = doubled_mid_rank
        abs_tie_groups.append(
            {
                "abs_difference": float(indexed_abs[cursor][1]),
                "is_zero_difference": is_zero_group,
                "start_position_1based": start_pos,
                "end_position_1based": end_pos,
                "count": end_pos - start_pos + 1,
                "assigned_abs_mid_rank": mid_rank,
                "doubled_abs_mid_rank": doubled_mid_rank,
                "original_indices_0based": orig_indices,
            }
        )
        cursor = end + 1

    zero_indices = [idx for idx, d in enumerate(rank_differences) if float(d) == 0.0]
    nonzero_indices = [idx for idx, d in enumerate(rank_differences) if float(d) != 0.0]
    n_zero = len(zero_indices)
    n_nonzero = len(nonzero_indices)
    zero_rank_sum = sum(abs_ranks_by_index[idx] for idx in zero_indices)
    zsplit_offset_c = 0.5 * zero_rank_sum
    nonzero_doubled_weights = [doubled_ranks_by_index[idx] for idx in nonzero_indices]
    total_doubled_nonzero_weight_m = sum(nonzero_doubled_weights)
    observed_positive_doubled_sum_s = sum(
        doubled_ranks_by_index[idx]
        for idx in nonzero_indices
        if float(rank_differences[idx]) > 0.0
    )

    if n_nonzero == 0:
        return {
            "available": False,
            "test_status": "unavailable_all_zero_rank_differences",
            "unavailable_reason": "all_paired_rank_differences_are_zero_degenerate",
            "sample_size_n": n_total,
            "zero_difference_count": n_zero,
            "nonzero_difference_count": 0,
            "zero_rank_sum": zero_rank_sum,
            "zsplit_zero_offset_c": zsplit_offset_c,
            "abs_mid_ranks": abs_ranks_by_index,
            "nonzero_doubled_weights": [],
            "total_doubled_nonzero_weight_m": 0,
            "observed_positive_doubled_sum_s": 0,
            "subset_sum_counts": {},
            "w_plus": None,
            "w_minus": None,
            "statistic": None,
            "p_value": None,
            "extreme_sign_count": None,
            "total_sign_count": None,
            "abs_tie_groups": abs_tie_groups,
        }

    counts = [0] * (total_doubled_nonzero_weight_m + 1)
    counts[0] = 1
    current_max = 0
    for w in nonzero_doubled_weights:
        for s in range(current_max, -1, -1):
            c_old = counts[s]
            if c_old:
                counts[s + w] += c_old
        current_max += w

    total_sign_count = 1 << n_nonzero
    if sum(counts) != total_sign_count:
        raise ValueError("Internal Wilcoxon DP subset-count conservation failure.")

    observed_doubled_dev = abs(
        2 * observed_positive_doubled_sum_s - total_doubled_nonzero_weight_m
    )
    extreme_sign_count = sum(
        c
        for s, c in enumerate(counts)
        if c > 0 and abs(2 * s - total_doubled_nonzero_weight_m) >= observed_doubled_dev
    )
    w_plus = float(zsplit_offset_c) + 0.5 * float(observed_positive_doubled_sum_s)
    w_minus = float(zsplit_offset_c) + 0.5 * float(
        total_doubled_nonzero_weight_m - observed_positive_doubled_sum_s
    )
    statistic = min(w_plus, w_minus)
    p_value = float(extreme_sign_count) / float(total_sign_count)
    subset_sum_counts = {
        str(s): int(c) for s, c in enumerate(counts) if c > 0
    }

    return {
        "available": True,
        "test_status": "completed_available",
        "unavailable_reason": None,
        "sample_size_n": n_total,
        "zero_difference_count": n_zero,
        "nonzero_difference_count": n_nonzero,
        "zero_rank_sum": zero_rank_sum,
        "zsplit_zero_offset_c": zsplit_offset_c,
        "abs_mid_ranks": abs_ranks_by_index,
        "nonzero_doubled_weights": nonzero_doubled_weights,
        "total_doubled_nonzero_weight_m": total_doubled_nonzero_weight_m,
        "observed_positive_doubled_sum_s": observed_positive_doubled_sum_s,
        "subset_sum_counts": subset_sum_counts,
        "w_plus": w_plus,
        "w_minus": w_minus,
        "statistic": statistic,
        "p_value": p_value,
        "extreme_sign_count": int(extreme_sign_count),
        "total_sign_count": int(total_sign_count),
        "abs_tie_groups": abs_tie_groups,
    }


def wilcoxon_signed_rank_full_denominator(
    rank_receipt: Mapping[str, Any] | None = None,
    *,
    panel: Mapping[str, Any] | None = None,
    candidate_arm_id: str | None = None,
    reference_arm_id: str | None = None,
    ordinal_rank_differences: Sequence[float | int] | None = None,
    candidate_ordinal_ranks: Sequence[float | int] | None = None,
    reference_ordinal_ranks: Sequence[float | int] | None = None,
    method_convention: str,
    max_sample_size: int = MAX_WILCOXON_EXACT_SAMPLE_SIZE,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Compute the full-denominator ordinal rank-domain Wilcoxon signed-rank test under an explicit synthetic convention (Task 5214).

    Enforces:
    - Explicit ``method_convention`` in :data:`SUPPORTED_WILCOXON_METHOD_CONVENTIONS`
      (``"zsplit_exact_conditional_sign_dp_v1"``); rejects missing, ``None``, ``"auto"``,
      or unknown method conventions.
    - Operates strictly on the ordinal rank domain (:data:`ORDINAL_RANK_DOMAIN`), never
      evaluating physical ``U03`` non-inferiority or equivalence margins.
    - In panel mode (``rank_receipt`` + ``panel``), replays ``rank_scheduled_arms(panel)``
      via :func:`validate_ordinal_rank_receipt` so caller-resealed rank mutations are
      rejected, preserves tied failed mid-ranks, and marks panels with any
      ``pending_human_session`` block as ``unavailable_pending_human_session`` without
      dropping or fail-imputing pending sessions.
    - Uses exact dynamic programming over doubled non-zero mid-ranks with ``zsplit``
      zero-rank splitting; marks all-zero difference vectors as
      ``unavailable_all_zero_rank_differences`` while keeping balanced non-zero
      signed-rank vectors (``W+ == W-``, ``p = 1.0``) available.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="wilcoxon_signed_rank_full_denominator",
    )
    checked_method = validate_non_empty_str(
        method_convention,
        field_name="method_convention",
    )
    if checked_method not in SUPPORTED_WILCOXON_METHOD_CONVENTIONS:
        raise ValueError(
            f"method_convention must be an explicit supported synthetic convention in "
            f"{list(SUPPORTED_WILCOXON_METHOD_CONVENTIONS)}, got {method_convention!r}."
        )
    checked_max_n = validate_strict_int(
        max_sample_size,
        field_name="max_sample_size",
        min_value=1,
        max_value=MAX_WILCOXON_EXACT_SAMPLE_SIZE,
    )

    if rank_receipt is not None:
        if (
            ordinal_rank_differences is not None
            or candidate_ordinal_ranks is not None
            or reference_ordinal_ranks is not None
        ):
            raise ValueError(
                "rank_receipt mode cannot be combined with direct synthetic rank vectors."
            )
        if panel is None:
            raise ValueError(
                "panel is required when rank_receipt is supplied so rank values and "
                "blocks are replayed against the admitted panel."
            )
        checked_cand_arm = validate_non_empty_str(
            candidate_arm_id,
            field_name="candidate_arm_id",
        )
        checked_ref_arm = validate_non_empty_str(
            reference_arm_id,
            field_name="reference_arm_id",
        )
        if checked_cand_arm == checked_ref_arm:
            raise ValueError(
                f"candidate_arm_id and reference_arm_id must be distinct, got {checked_cand_arm!r}."
            )
        verified_rank = validate_ordinal_rank_receipt(rank_receipt, panel=panel)
        gate_arms = tuple(verified_rank["analysis_gate_arm_ids"])
        if checked_cand_arm not in gate_arms or checked_ref_arm not in gate_arms:
            raise ValueError(
                f"Contrast arms ({checked_cand_arm!r}, {checked_ref_arm!r}) must belong to "
                f"analysis_gate_arm_ids {list(gate_arms)} for gate {verified_rank['analysis_gate']!r}."
            )
        analysis_gate = str(verified_rank["analysis_gate"])
        tie_group_policy = str(verified_rank["tie_group_policy"])
        cluster_unit = (
            "target_x_refiner"
            if analysis_gate == ANALYSIS_GATE_B_STAGED_HUMAN
            else "target"
        )
        summary_counts = verified_rank["summary_counts"]
        total_blocks = int(summary_counts["total_block_count"])
        ready_blocks = int(summary_counts["ready_block_count"])
        pending_blocks = int(summary_counts["unready_pending_block_count"])

        blocks = list(verified_rank["blocks"])
        analysis_domain, analysis_domain_sha256 = (
            _extract_homogeneous_panel_test_domain(
                blocks,
                context="wilcoxon_signed_rank_full_denominator",
            )
        )
        cluster_keys = [
            (
                (str(b["target_id"]), str(b["refiner_id"]))
                if analysis_gate == ANALYSIS_GATE_B_STAGED_HUMAN
                else (str(b["target_id"]),)
            )
            for b in blocks
        ]
        repeated_clusters_present = len(cluster_keys) != len(set(cluster_keys))

        base_meta: dict[str, Any] = {
            "schema": STAGE4_WILCOXON_RECEIPT_SCHEMA,
            "contract_version": STAGE4_STATS_CONTRACT_VERSION,
            "test_name": "wilcoxon_signed_rank_full_denominator",
            "domain": ORDINAL_RANK_DOMAIN,
            "domain_kind": "ordinal_rank",
            "is_ordinal_rank_domain": True,
            "assesses_physical_ni_or_equivalence_margins": False,
            "physical_margin_assessment_forbidden_reason": (
                "Ordinal rank tests evaluate within-block rank ordering only and never "
                "test physical U03 Delta R_free non-inferiority, equivalence, or "
                "superiority margins."
            ),
            "method_convention": checked_method,
            "zero_handling": "zsplit_include_zeros_in_ranking_split_zero_rank_sum_equally",
            "null_distribution_convention": (
                "synthetic_conditional_independent_sign_permutation_dp"
            ),
            "is_selected_live_calibration": False,
            "implies_cluster_aware_live_calibration_for_repeated_humans": False,
            "synthetic": True,
            "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
            "live_inference_authorized": False,
            "input_mode": "bound_scheduled_panel_rank_receipt",
            "schedule_id": verified_rank["schedule_id"],
            "panel_receipt_sha256": verified_rank["panel_receipt_sha256"],
            "rank_receipt_sha256": verified_rank["rank_receipt_sha256"],
            "bound_completion_ledger_sha256": verified_rank[
                "bound_completion_ledger_sha256"
            ],
            "bound_completion_ledger": copy.deepcopy(
                verified_rank["bound_completion_ledger"]
            ),
            "analysis_gate_subset_ledger": copy.deepcopy(
                verified_rank["analysis_gate_subset_ledger"]
            ),
            "analysis_gate": analysis_gate,
            "tie_group_policy": tie_group_policy,
            "analysis_domain": analysis_domain,
            "analysis_domain_sha256": analysis_domain_sha256,
            "homogeneous_analysis_domain_enforced": True,
            "cluster_unit": cluster_unit,
            "repeated_clusters_present": repeated_clusters_present,
            "candidate_arm_id": checked_cand_arm,
            "reference_arm_id": checked_ref_arm,
            "full_denominator_retained": True,
            "pending_imputed_as_failure": False,
            "pending_blocks_dropped": False,
            "total_block_count": total_blocks,
            "ready_block_count": ready_blocks,
            "unready_pending_block_count": pending_blocks,
        }

        if pending_blocks > 0:
            payload = {
                **base_meta,
                "available": False,
                "test_status": "unavailable_pending_human_session",
                "unavailable_reason": "pending_human_session_blocks_present",
                "paired_ordinal_rank_differences": None,
                "sample_size_n": None,
                "zero_difference_count": None,
                "nonzero_difference_count": None,
                "zero_rank_sum": None,
                "zsplit_zero_offset_c": None,
                "abs_mid_ranks": None,
                "nonzero_doubled_weights": None,
                "total_doubled_nonzero_weight_m": None,
                "observed_positive_doubled_sum_s": None,
                "subset_sum_counts": None,
                "w_plus": None,
                "w_minus": None,
                "statistic": None,
                "p_value": None,
                "extreme_sign_count": None,
                "total_sign_count": None,
                "abs_tie_groups": None,
            }
            return _stamp_and_validate_stage4_receipt(
                payload,
                digest_key="wilcoxon_receipt_sha256",
                context="wilcoxon_signed_rank_full_denominator",
            )

        diffs: list[float] = []
        for blk in blocks:
            ranks_by_arm = blk["ranks_by_arm"]
            r_cand = float(ranks_by_arm[checked_cand_arm])
            r_ref = float(ranks_by_arm[checked_ref_arm])
            diffs.append(r_cand - r_ref)
        if len(diffs) > checked_max_n:
            raise ValueError(
                f"Block count N={len(diffs)} exceeds max_sample_size={checked_max_n}."
            )
        dp_res = _compute_zsplit_exact_wilcoxon_dp(diffs)
        payload = {
            **base_meta,
            "paired_ordinal_rank_differences": diffs,
            **dp_res,
        }
        return _stamp_and_validate_stage4_receipt(
            payload,
            digest_key="wilcoxon_receipt_sha256",
            context="wilcoxon_signed_rank_full_denominator",
        )

    if panel is not None:
        raise ValueError(
            "panel was supplied without rank_receipt; pass both rank_receipt and panel."
        )

    if ordinal_rank_differences is not None:
        if candidate_ordinal_ranks is not None or reference_ordinal_ranks is not None:
            raise ValueError(
                "Specify either ordinal_rank_differences or "
                "(candidate_ordinal_ranks, reference_ordinal_ranks), not both."
            )
        if (
            isinstance(
                ordinal_rank_differences,
                (str, bytes, bytearray, Mapping, set, frozenset),
            )
            or not isinstance(ordinal_rank_differences, Sequence)
            or len(ordinal_rank_differences) == 0
        ):
            raise ValueError(
                "ordinal_rank_differences must be a non-empty sequence of half-integer ordinal rank differences."
            )
        diffs = [
            _validate_half_integer_ordinal_value(
                val,
                field_name=f"ordinal_rank_differences[{idx}]",
            )
            for idx, val in enumerate(ordinal_rank_differences)
        ]
    elif candidate_ordinal_ranks is not None and reference_ordinal_ranks is not None:
        if (
            isinstance(
                candidate_ordinal_ranks,
                (str, bytes, bytearray, Mapping, set, frozenset),
            )
            or not isinstance(candidate_ordinal_ranks, Sequence)
            or len(candidate_ordinal_ranks) == 0
            or isinstance(
                reference_ordinal_ranks,
                (str, bytes, bytearray, Mapping, set, frozenset),
            )
            or not isinstance(reference_ordinal_ranks, Sequence)
            or len(reference_ordinal_ranks) == 0
        ):
            raise ValueError(
                "candidate_ordinal_ranks and reference_ordinal_ranks must be non-empty sequences."
            )
        if len(candidate_ordinal_ranks) != len(reference_ordinal_ranks):
            raise ValueError(
                "candidate_ordinal_ranks and reference_ordinal_ranks must have equal length."
            )
        cand_vals = [
            _validate_half_integer_ordinal_value(
                val,
                field_name=f"candidate_ordinal_ranks[{idx}]",
                min_value=1.0,
            )
            for idx, val in enumerate(candidate_ordinal_ranks)
        ]
        ref_vals = [
            _validate_half_integer_ordinal_value(
                val,
                field_name=f"reference_ordinal_ranks[{idx}]",
                min_value=1.0,
            )
            for idx, val in enumerate(reference_ordinal_ranks)
        ]
        diffs = [c - r for c, r in zip(cand_vals, ref_vals)]
    else:
        raise ValueError(
            "Provide either (rank_receipt and panel) or synthetic ordinal_rank_differences / "
            "(candidate_ordinal_ranks, reference_ordinal_ranks)."
        )

    if len(diffs) > checked_max_n:
        raise ValueError(
            f"Sample size N={len(diffs)} exceeds max_sample_size={checked_max_n}."
        )
    dp_res = _compute_zsplit_exact_wilcoxon_dp(diffs)
    input_sha256 = canonical_json_sha256(
        {
            "domain": ORDINAL_RANK_DOMAIN,
            "method_convention": checked_method,
            "paired_ordinal_rank_differences": diffs,
        }
    )
    payload = {
        "schema": STAGE4_WILCOXON_RECEIPT_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "test_name": "wilcoxon_signed_rank_full_denominator",
        "domain": ORDINAL_RANK_DOMAIN,
        "domain_kind": "ordinal_rank",
        "is_ordinal_rank_domain": True,
        "assesses_physical_ni_or_equivalence_margins": False,
        "physical_margin_assessment_forbidden_reason": (
            "Ordinal rank tests evaluate within-block rank ordering only and never "
            "test physical U03 Delta R_free non-inferiority, equivalence, or "
            "superiority margins."
        ),
        "method_convention": checked_method,
        "zero_handling": "zsplit_include_zeros_in_ranking_split_zero_rank_sum_equally",
        "null_distribution_convention": (
            "synthetic_conditional_independent_sign_permutation_dp"
        ),
        "is_selected_live_calibration": False,
        "implies_cluster_aware_live_calibration_for_repeated_humans": False,
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        "live_inference_authorized": False,
        "input_mode": "synthetic_ordinal_rank_differences_fixture",
        "input_sha256": input_sha256,
        "schedule_id": None,
        "panel_receipt_sha256": None,
        "rank_receipt_sha256": None,
        "bound_completion_ledger_sha256": None,
        "analysis_gate": None,
        "tie_group_policy": None,
        "analysis_domain": None,
        "analysis_domain_sha256": None,
        "homogeneous_analysis_domain_enforced": True,
        "cluster_unit": None,
        "repeated_clusters_present": False,
        "candidate_arm_id": candidate_arm_id,
        "reference_arm_id": reference_arm_id,
        "full_denominator_retained": True,
        "pending_imputed_as_failure": False,
        "pending_blocks_dropped": False,
        "total_block_count": len(diffs),
        "ready_block_count": len(diffs),
        "unready_pending_block_count": 0,
        "paired_ordinal_rank_differences": diffs,
        **dp_res,
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="wilcoxon_receipt_sha256",
        context="wilcoxon_signed_rank_full_denominator",
    )


def _compute_friedman_tie_corrected_stats(
    rank_matrix: Sequence[Sequence[float]],
    *,
    arm_ids: Sequence[str],
) -> dict[str, Any]:
    """Compute tie-corrected Friedman Q statistic and asymptotic chi-square p-value from a validated N x K ordinal rank matrix."""
    n_blocks = len(rank_matrix)
    k_arms = len(arm_ids)
    df = k_arms - 1
    validated_rows: list[list[float]] = []
    block_tie_sizes: list[list[int]] = []
    total_sum_t3_minus_t = 0
    for b_idx, row in enumerate(rank_matrix):
        cleaned_row, tie_sizes, row_t3 = _validate_and_analyze_ordinal_rank_row(
            row,
            expected_k=k_arms,
            context=f"ordinal_rank_blocks[{b_idx}]",
        )
        validated_rows.append(cleaned_row)
        block_tie_sizes.append(tie_sizes)
        total_sum_t3_minus_t += row_t3

    rank_sums_in_order = [
        float(sum(validated_rows[b][j] for b in range(n_blocks)))
        for j in range(k_arms)
    ]
    mean_ranks_in_order = [
        float(r_sum) / float(n_blocks) for r_sum in rank_sums_in_order
    ]
    rank_sums_by_arm = {
        arm_id: rank_sums_in_order[j] for j, arm_id in enumerate(arm_ids)
    }
    mean_ranks_by_arm = {
        arm_id: mean_ranks_in_order[j] for j, arm_id in enumerate(arm_ids)
    }

    expected_rank_sum_per_arm = float(n_blocks * (k_arms + 1)) / 2.0
    sum_sq_dev = sum(
        (r_sum - expected_rank_sum_per_arm) ** 2 for r_sum in rank_sums_in_order
    )
    q_uncorrected = (
        12.0 * sum_sq_dev / float(n_blocks * k_arms * (k_arms + 1))
    )
    max_tie_sum = n_blocks * (k_arms**3 - k_arms)
    tie_correction_factor = 1.0 - (float(total_sum_t3_minus_t) / float(max_tie_sum))

    if total_sum_t3_minus_t == max_tie_sum or tie_correction_factor <= 0.0:
        return {
            "available": False,
            "test_status": "unavailable_degenerate_all_tied_ranks",
            "unavailable_reason": (
                "all_blocks_completely_tied_zero_tie_correction_denominator"
            ),
            "block_count_n": n_blocks,
            "arm_count_k": k_arms,
            "degrees_of_freedom": df,
            "ordinal_rank_blocks": validated_rows,
            "block_tie_group_sizes": block_tie_sizes,
            "sum_t_cubed_minus_t": int(total_sum_t3_minus_t),
            "max_possible_tie_sum": int(max_tie_sum),
            "tie_correction_factor": 0.0,
            "rank_sums_in_arm_order": rank_sums_in_order,
            "mean_ranks_in_arm_order": mean_ranks_in_order,
            "rank_sums_by_arm": rank_sums_by_arm,
            "mean_ranks_by_arm": mean_ranks_by_arm,
            "q_uncorrected": 0.0,
            "q_statistic": None,
            "p_value": None,
        }

    if sum_sq_dev == 0.0:
        q_statistic = 0.0
        p_value = 1.0
    else:
        q_statistic = float(q_uncorrected / tie_correction_factor)
        p_value = float(scipy_stats.chi2.sf(q_statistic, df=df))

    return {
        "available": True,
        "test_status": "completed_available",
        "unavailable_reason": None,
        "block_count_n": n_blocks,
        "arm_count_k": k_arms,
        "degrees_of_freedom": df,
        "ordinal_rank_blocks": validated_rows,
        "block_tie_group_sizes": block_tie_sizes,
        "sum_t_cubed_minus_t": int(total_sum_t3_minus_t),
        "max_possible_tie_sum": int(max_tie_sum),
        "tie_correction_factor": float(tie_correction_factor),
        "rank_sums_in_arm_order": rank_sums_in_order,
        "mean_ranks_in_arm_order": mean_ranks_in_order,
        "rank_sums_by_arm": rank_sums_by_arm,
        "mean_ranks_by_arm": mean_ranks_by_arm,
        "q_uncorrected": float(q_uncorrected),
        "q_statistic": q_statistic,
        "p_value": p_value,
    }


def friedman_full_denominator(
    rank_receipt: Mapping[str, Any] | None = None,
    *,
    panel: Mapping[str, Any] | None = None,
    ordinal_rank_blocks: Sequence[Sequence[float | int]] | None = None,
    arm_ids: Sequence[str] | None = None,
    method_convention: str,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Compute the full-denominator ordinal rank-domain Friedman omnibus test under an explicit synthetic convention (Task 5214).

    Enforces:
    - Explicit ``method_convention`` in :data:`SUPPORTED_FRIEDMAN_METHOD_CONVENTIONS`
      (``"tie_corrected_chi_square_asymptotic_v1"``); rejects missing, ``None``, ``"auto"``,
      or unknown method conventions.
    - Operates strictly on the ordinal rank domain (:data:`ORDINAL_RANK_DOMAIN`), never
      evaluating physical ``U03`` non-inferiority or equivalence margins.
    - In panel mode (``rank_receipt`` + ``panel``), replays ``rank_scheduled_arms(panel)``
      via :func:`validate_ordinal_rank_receipt` so caller-resealed rank mutations are
      rejected, preserves tied failed mid-ranks, and marks panels with any
      ``pending_human_session`` block as ``unavailable_pending_human_session``.
    - Marks degenerate all-tie panels (``tie_correction_factor == 0``) as
      ``unavailable_degenerate_all_tied_ranks`` while keeping valid non-degenerate
      equal-rank-sum panels (``Q = 0.0``, ``p = 1.0``) available.
    """
    _reject_extra_kwargs(extra_kwargs, context="friedman_full_denominator")
    checked_method = validate_non_empty_str(
        method_convention,
        field_name="method_convention",
    )
    if checked_method not in SUPPORTED_FRIEDMAN_METHOD_CONVENTIONS:
        raise ValueError(
            f"method_convention must be an explicit supported synthetic convention in "
            f"{list(SUPPORTED_FRIEDMAN_METHOD_CONVENTIONS)}, got {method_convention!r}."
        )

    if rank_receipt is not None:
        if ordinal_rank_blocks is not None:
            raise ValueError(
                "rank_receipt mode cannot be combined with ordinal_rank_blocks."
            )
        if panel is None:
            raise ValueError(
                "panel is required when rank_receipt is supplied so rank values and "
                "blocks are replayed against the admitted panel."
            )
        verified_rank = validate_ordinal_rank_receipt(rank_receipt, panel=panel)
        gate_arm_ids = [str(a) for a in verified_rank["analysis_gate_arm_ids"]]
        if arm_ids is not None:
            if list(arm_ids) != gate_arm_ids:
                raise ValueError(
                    f"arm_ids {list(arm_ids)} does not match rank_receipt.analysis_gate_arm_ids {gate_arm_ids}."
                )
        analysis_gate = str(verified_rank["analysis_gate"])
        tie_group_policy = str(verified_rank["tie_group_policy"])
        cluster_unit = (
            "target_x_refiner"
            if analysis_gate == ANALYSIS_GATE_B_STAGED_HUMAN
            else "target"
        )
        summary_counts = verified_rank["summary_counts"]
        total_blocks = int(summary_counts["total_block_count"])
        ready_blocks = int(summary_counts["ready_block_count"])
        pending_blocks = int(summary_counts["unready_pending_block_count"])

        blocks = list(verified_rank["blocks"])
        analysis_domain, analysis_domain_sha256 = (
            _extract_homogeneous_panel_test_domain(
                blocks,
                context="friedman_full_denominator",
            )
        )
        cluster_keys = [
            (
                (str(b["target_id"]), str(b["refiner_id"]))
                if analysis_gate == ANALYSIS_GATE_B_STAGED_HUMAN
                else (str(b["target_id"]),)
            )
            for b in blocks
        ]
        repeated_clusters_present = len(cluster_keys) != len(set(cluster_keys))

        base_meta: dict[str, Any] = {
            "schema": STAGE4_FRIEDMAN_RECEIPT_SCHEMA,
            "contract_version": STAGE4_STATS_CONTRACT_VERSION,
            "test_name": "friedman_full_denominator",
            "domain": ORDINAL_RANK_DOMAIN,
            "domain_kind": "ordinal_rank",
            "is_ordinal_rank_domain": True,
            "assesses_physical_ni_or_equivalence_margins": False,
            "physical_margin_assessment_forbidden_reason": (
                "Ordinal rank tests evaluate within-block rank ordering only and never "
                "test physical U03 Delta R_free non-inferiority, equivalence, or "
                "superiority margins."
            ),
            "method_convention": checked_method,
            "calibration_convention": (
                "tie_corrected_chi_square_df_k_minus_1_synthetic_approximation"
            ),
            "chi_square_approximation_is_synthetic_convention_only": True,
            "validated_live_small_sample_calibration": False,
            "is_selected_live_calibration": False,
            "implies_cluster_aware_live_calibration_for_repeated_humans": False,
            "synthetic": True,
            "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
            "live_inference_authorized": False,
            "input_mode": "bound_scheduled_panel_rank_receipt",
            "schedule_id": verified_rank["schedule_id"],
            "panel_receipt_sha256": verified_rank["panel_receipt_sha256"],
            "rank_receipt_sha256": verified_rank["rank_receipt_sha256"],
            "bound_completion_ledger_sha256": verified_rank[
                "bound_completion_ledger_sha256"
            ],
            "bound_completion_ledger": copy.deepcopy(
                verified_rank["bound_completion_ledger"]
            ),
            "analysis_gate_subset_ledger": copy.deepcopy(
                verified_rank["analysis_gate_subset_ledger"]
            ),
            "analysis_gate": analysis_gate,
            "tie_group_policy": tie_group_policy,
            "analysis_domain": analysis_domain,
            "analysis_domain_sha256": analysis_domain_sha256,
            "homogeneous_analysis_domain_enforced": True,
            "cluster_unit": cluster_unit,
            "repeated_clusters_present": repeated_clusters_present,
            "arm_ids": gate_arm_ids,
            "full_denominator_retained": True,
            "pending_imputed_as_failure": False,
            "pending_blocks_dropped": False,
            "total_block_count": total_blocks,
            "ready_block_count": ready_blocks,
            "unready_pending_block_count": pending_blocks,
        }

        if pending_blocks > 0:
            payload = {
                **base_meta,
                "available": False,
                "test_status": "unavailable_pending_human_session",
                "unavailable_reason": "pending_human_session_blocks_present",
                "block_count_n": None,
                "arm_count_k": len(gate_arm_ids),
                "degrees_of_freedom": len(gate_arm_ids) - 1,
                "ordinal_rank_blocks": None,
                "block_tie_group_sizes": None,
                "sum_t_cubed_minus_t": None,
                "max_possible_tie_sum": None,
                "tie_correction_factor": None,
                "rank_sums_in_arm_order": None,
                "mean_ranks_in_arm_order": None,
                "rank_sums_by_arm": None,
                "mean_ranks_by_arm": None,
                "q_uncorrected": None,
                "q_statistic": None,
                "p_value": None,
            }
            return _stamp_and_validate_stage4_receipt(
                payload,
                digest_key="friedman_receipt_sha256",
                context="friedman_full_denominator",
            )

        matrix = [
            [float(blk["ranks_by_arm"][a]) for a in gate_arm_ids]
            for blk in blocks
        ]
        f_res = _compute_friedman_tie_corrected_stats(
            matrix,
            arm_ids=gate_arm_ids,
        )
        payload = {
            **base_meta,
            **f_res,
        }
        return _stamp_and_validate_stage4_receipt(
            payload,
            digest_key="friedman_receipt_sha256",
            context="friedman_full_denominator",
        )

    if panel is not None:
        raise ValueError(
            "panel was supplied without rank_receipt; pass both rank_receipt and panel."
        )
    if (
        isinstance(
            ordinal_rank_blocks,
            (str, bytes, bytearray, Mapping, set, frozenset),
        )
        or not isinstance(ordinal_rank_blocks, Sequence)
        or len(ordinal_rank_blocks) == 0
    ):
        raise ValueError(
            "Provide either (rank_receipt and panel) or a non-empty sequence of ordinal_rank_blocks."
        )
    first_row = ordinal_rank_blocks[0]
    if (
        isinstance(first_row, (str, bytes, bytearray, Mapping, set, frozenset))
        or not isinstance(first_row, Sequence)
        or len(first_row) < 2
    ):
        raise ValueError(
            "ordinal_rank_blocks rows must be sequences of length K >= 2."
        )
    k_arms = len(first_row)
    if arm_ids is not None:
        if (
            isinstance(arm_ids, (str, bytes, bytearray, Mapping, set, frozenset))
            or not isinstance(arm_ids, Sequence)
            or len(arm_ids) != k_arms
        ):
            raise ValueError(
                f"arm_ids must be a sequence of {k_arms} unique arm IDs."
            )
        checked_arms: list[str] = []
        seen_arms_lower: set[str] = set()
        for idx, raw_a in enumerate(arm_ids):
            aid = _validate_holm_member_id(raw_a, field_name=f"arm_ids[{idx}]")
            if aid in checked_arms or aid.lower() in seen_arms_lower:
                raise ValueError(f"Duplicate or case-aliased arm_id {aid!r}.")
            seen_arms_lower.add(aid.lower())
            checked_arms.append(aid)
    else:
        checked_arms = [f"arm_{idx + 1}" for idx in range(k_arms)]

    f_res = _compute_friedman_tie_corrected_stats(
        ordinal_rank_blocks,  # type: ignore[arg-type]
        arm_ids=checked_arms,
    )
    input_sha256 = canonical_json_sha256(
        {
            "domain": ORDINAL_RANK_DOMAIN,
            "method_convention": checked_method,
            "arm_ids": checked_arms,
            "ordinal_rank_blocks": f_res["ordinal_rank_blocks"],
        }
    )
    payload = {
        "schema": STAGE4_FRIEDMAN_RECEIPT_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "test_name": "friedman_full_denominator",
        "domain": ORDINAL_RANK_DOMAIN,
        "domain_kind": "ordinal_rank",
        "is_ordinal_rank_domain": True,
        "assesses_physical_ni_or_equivalence_margins": False,
        "physical_margin_assessment_forbidden_reason": (
            "Ordinal rank tests evaluate within-block rank ordering only and never "
            "test physical U03 Delta R_free non-inferiority, equivalence, or "
            "superiority margins."
        ),
        "method_convention": checked_method,
        "calibration_convention": (
            "tie_corrected_chi_square_df_k_minus_1_synthetic_approximation"
        ),
        "chi_square_approximation_is_synthetic_convention_only": True,
        "validated_live_small_sample_calibration": False,
        "is_selected_live_calibration": False,
        "implies_cluster_aware_live_calibration_for_repeated_humans": False,
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        "live_inference_authorized": False,
        "input_mode": "synthetic_ordinal_rank_blocks_fixture",
        "input_sha256": input_sha256,
        "schedule_id": None,
        "panel_receipt_sha256": None,
        "rank_receipt_sha256": None,
        "bound_completion_ledger_sha256": None,
        "analysis_gate": None,
        "tie_group_policy": None,
        "analysis_domain": None,
        "analysis_domain_sha256": None,
        "homogeneous_analysis_domain_enforced": True,
        "cluster_unit": None,
        "repeated_clusters_present": False,
        "arm_ids": checked_arms,
        "full_denominator_retained": True,
        "pending_imputed_as_failure": False,
        "pending_blocks_dropped": False,
        "total_block_count": len(ordinal_rank_blocks),
        "ready_block_count": len(ordinal_rank_blocks),
        "unready_pending_block_count": 0,
        **f_res,
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="friedman_receipt_sha256",
        context="friedman_full_denominator",
    )


def _validate_safe_walsh_scalar(value: Any, *, field_name: str) -> float:
    """Validate a finite numeric scalar within WALSH_MAX_SAFE_ABS_INPUT."""
    val = validate_finite_number(value, field_name=field_name)
    fval = float(val)
    if abs(fval) > WALSH_MAX_SAFE_ABS_INPUT:
        raise ValueError(
            f"{field_name} exceeds safe binary64 Walsh addition bound "
            f"(|x| <= {WALSH_MAX_SAFE_ABS_INPUT!r})."
        )
    return 0.0 if fval == 0.0 else fval


def _stable_finite_mean(
    values: Sequence[float],
    *,
    field_name: str = "values",
) -> float:
    """Compute exact-ratio binary64 arithmetic mean without summation overflow or cancellation (#1701)."""
    if len(values) == 0:
        raise ValueError(f"{field_name} requires at least one observation.")
    mean_val = float(statistics.mean(float(v) for v in values))
    if not math.isfinite(mean_val):
        raise ValueError(f"{field_name} mean is non-finite ({mean_val!r}).")
    return 0.0 if mean_val == 0.0 else mean_val


def _try_fraction_to_float64(
    frac: Fraction,
    *,
    kind: str,
) -> tuple[float | None, str | None]:
    """Convert an exact Fraction to binary64 float once, reporting overflow or non-zero underflow as (None, reason) (#1701)."""
    if frac == 0:
        return (0.0, None)
    try:
        fval = float(frac)
    except OverflowError:
        return (None, f"{kind}_overflow_in_float64")
    if not math.isfinite(fval):
        return (None, f"{kind}_overflow_in_float64")
    if fval == 0.0:
        return (None, f"{kind}_underflow_to_zero_in_float64")
    return (fval, None)


def _stable_sample_standard_deviation_1d(
    values: np.ndarray | Sequence[float],
) -> tuple[float | None, str | None]:
    """Compute sample standard deviation (ddof=1) via anchored max-abs-deviation scaling without squaring overflow/underflow (#1701)."""
    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 1 or int(arr.shape[0]) < 2:
        raise ValueError(
            f"_stable_sample_standard_deviation_1d requires a 1D array of length >= 2, "
            f"got shape {arr.shape}."
        )
    b_count = int(arr.shape[0])
    anchor = float(arr[0])
    diffs = arr - anchor
    if not bool(np.all(np.isfinite(diffs))):
        return (
            None,
            "bootstrap_standard_error_anchored_deviation_overflow_in_float64",
        )
    scale_d = float(np.max(np.abs(diffs)))
    if not math.isfinite(scale_d):
        return (None, "bootstrap_standard_error_scale_overflow_in_float64")
    if scale_d == 0.0:
        return (0.0, None)
    y = diffs / scale_d
    mean_y = float(math.fsum(y.tolist()) / float(b_count))
    centered_y = y - mean_y
    sum_sq_y = float(math.fsum((centered_y * centered_y).tolist()))
    if not math.isfinite(sum_sq_y) or sum_sq_y <= 0.0:
        return (None, "bootstrap_standard_error_normalized_variance_nonpositive")
    norm_sd = math.sqrt(sum_sq_y / float(b_count - 1))
    raw_sd = float(scale_d * norm_sd)
    if not math.isfinite(raw_sd):
        return (None, "bootstrap_standard_error_overflow_in_float64")
    if raw_sd <= 0.0:
        return (
            None,
            "bootstrap_standard_error_underflow_to_zero_in_float64",
        )
    return (raw_sd, None)


def _validate_bca_walsh_pair_ceiling(
    n: int,
    *,
    max_pair_floats_per_chunk: int | None = None,
    context: str = "BCa Hodges-Lehmann",
) -> tuple[int, int]:
    """Validate sample size n and single-row Walsh pair count n*(n+1)//2 <= max_pair_floats_per_chunk BEFORE triangular-index or Walsh allocation (#1699)."""
    effective_max = (
        MAX_BCA_WALSH_PAIR_FLOATS_PER_CHUNK
        if max_pair_floats_per_chunk is None
        else max_pair_floats_per_chunk
    )
    checked_max_floats = validate_strict_int(
        effective_max,
        field_name="max_pair_floats_per_chunk",
        min_value=1,
    )
    checked_n = validate_strict_int(n, field_name="n")
    if checked_n <= 0:
        raise ValueError(
            f"{context} requires at least one observation (n >= 1), got n={checked_n}."
        )
    if checked_n > MAX_WALSH_PAIR_SAMPLE_SIZE:
        raise ValueError(
            f"{context} sample size n={checked_n} exceeds "
            f"MAX_WALSH_PAIR_SAMPLE_SIZE={MAX_WALSH_PAIR_SAMPLE_SIZE}."
        )
    n_pairs = checked_n * (checked_n + 1) // 2
    if n_pairs > checked_max_floats:
        raise ValueError(
            f"{context} single-row Walsh pair count n_pairs={n_pairs} (for sample "
            f"size n={checked_n}) exceeds max_pair_floats_per_chunk={checked_max_floats} "
            f"(computational support bound; refusing to allocate a single row exceeding "
            f"the BCa Walsh pair ceiling or truncate observations)."
        )
    return (n_pairs, checked_max_floats)


def _fast_hl_1d(
    values: Sequence[float],
    *,
    max_pair_floats_per_chunk: int | None = None,
) -> float:
    """Compute exact Hodges-Lehmann Walsh pseudomedian on a validated non-empty 1D sequence after enforcing the BCa Walsh pair ceiling (#1699)."""
    n = len(values)
    _validate_bca_walsh_pair_ceiling(
        n,
        max_pair_floats_per_chunk=max_pair_floats_per_chunk,
        context="_fast_hl_1d",
    )
    arr = np.asarray(values, dtype=np.float64)
    triu_i, triu_j = np.triu_indices(n)
    walsh = 0.5 * (arr[triu_i] + arr[triu_j])
    return float(np.median(walsh))


def _fast_hl_2d(
    matrix: np.ndarray,
    *,
    max_pair_floats_per_chunk: int | None = None,
) -> np.ndarray:
    """Compute exact Hodges-Lehmann Walsh pseudomedian along axis=-1 of a 2D (B, n) float64 array in bounded-memory row chunks (#1699)."""
    raw_shape = getattr(matrix, "shape", None)
    if raw_shape is None:
        arr_check = np.asarray(matrix, dtype=np.float64)
        raw_shape = arr_check.shape
    else:
        arr_check = None
    if len(raw_shape) != 2:
        raise ValueError(
            f"_fast_hl_2d requires a 2D (B, n) array, got shape {raw_shape}."
        )
    n_rows, n = int(raw_shape[0]), int(raw_shape[1])
    n_pairs, checked_max_floats = _validate_bca_walsh_pair_ceiling(
        n,
        max_pair_floats_per_chunk=max_pair_floats_per_chunk,
        context="_fast_hl_2d",
    )
    if n_rows == 0:
        return np.empty((0,), dtype=np.float64)
    arr2d = (
        arr_check
        if arr_check is not None
        else np.asarray(matrix, dtype=np.float64)
    )
    chunk_rows = min(n_rows, checked_max_floats // n_pairs)
    if chunk_rows < 1 or chunk_rows * n_pairs > checked_max_floats:
        raise ValueError(
            f"_fast_hl_2d chunk sizing invariant failed: chunk_rows={chunk_rows}, "
            f"n_pairs={n_pairs}, max_pair_floats_per_chunk={checked_max_floats}."
        )
    triu_i, triu_j = np.triu_indices(n)
    out = np.empty((n_rows,), dtype=np.float64)
    for start in range(0, n_rows, chunk_rows):
        end = min(n_rows, start + chunk_rows)
        sub = arr2d[start:end]
        walsh_chunk = 0.5 * (sub[:, triu_i] + sub[:, triu_j])
        out[start:end] = np.median(walsh_chunk, axis=-1)
    return out


def _validate_tier_cluster_walsh_sample_size_bounds(
    canonical_tiers: Sequence[Mapping[str, Any]],
    *,
    max_pair_floats_per_chunk: int | None = None,
) -> None:
    """Verify pooled and worst-case resampled effective observation counts and Walsh pair counts stay within BCa support bounds (#1699)."""
    effective_max = (
        MAX_BCA_WALSH_PAIR_FLOATS_PER_CHUNK
        if max_pair_floats_per_chunk is None
        else max_pair_floats_per_chunk
    )
    checked_max_floats = validate_strict_int(
        effective_max,
        field_name="max_pair_floats_per_chunk",
        min_value=1,
    )
    pooled_n = sum(
        len(c["effective_values"])
        for t in canonical_tiers
        for c in t["clusters"]
        if c.get("effective_values") is not None
    )
    max_resampled_n = sum(
        int(t["cluster_count"])
        * max(
            (
                len(c["effective_values"])
                for c in t["clusters"]
                if c.get("effective_values") is not None
            ),
            default=0,
        )
        for t in canonical_tiers
    )
    pooled_pairs = pooled_n * (pooled_n + 1) // 2
    max_resampled_pairs = max_resampled_n * (max_resampled_n + 1) // 2
    if (
        pooled_n > MAX_WALSH_PAIR_SAMPLE_SIZE
        or max_resampled_n > MAX_WALSH_PAIR_SAMPLE_SIZE
        or pooled_pairs > checked_max_floats
        or max_resampled_pairs > checked_max_floats
    ):
        raise ValueError(
            f"Tier-stratified cluster sample size (pooled_n={pooled_n}, "
            f"pooled_walsh_pairs={pooled_pairs}, "
            f"max_resampled_n={max_resampled_n}, "
            f"max_resampled_walsh_pairs={max_resampled_pairs}) exceeds BCa "
            f"computational support bounds (MAX_WALSH_PAIR_SAMPLE_SIZE="
            f"{MAX_WALSH_PAIR_SAMPLE_SIZE}, max_pair_floats_per_chunk="
            f"{checked_max_floats})."
        )


def _canonicalize_synthetic_tier_clusters(
    tier_clusters: Any,
    *,
    cluster_repeat_convention: str,
) -> tuple[list[dict[str, Any]], bool]:
    """Validate and canonicalize synthetic tier_clusters into deterministic tier and cluster order."""
    if isinstance(tier_clusters, Mapping):
        assert_no_forged_status_claims(tier_clusters, context="tier_clusters")
        if len(tier_clusters) == 0:
            raise ValueError("tier_clusters mapping must be non-empty.")
        raw_tiers: list[tuple[str, Any]] = []
        seen_tier_lower: set[str] = set()
        for raw_tid, raw_clusters in tier_clusters.items():
            tid = _validate_safe_id(raw_tid, field_name="tier_clusters key")
            if tid.lower() in seen_tier_lower:
                raise ValueError(f"Duplicate or case-aliased tier_id {tid!r}.")
            seen_tier_lower.add(tid.lower())
            raw_tiers.append((tid, raw_clusters))
        raw_tiers.sort(
            key=lambda kv: (_TIER_ORDER_INDEX.get(kv[0], 999), kv[0])
        )
    elif (
        not isinstance(tier_clusters, (str, bytes, bytearray, set, frozenset))
        and isinstance(tier_clusters, Sequence)
        and len(tier_clusters) > 0
    ):
        raw_tiers = []
        for idx, item in enumerate(tier_clusters):
            tid = (
                CANONICAL_TIER_IDS[idx]
                if len(tier_clusters) == len(CANONICAL_TIER_IDS)
                else f"S{idx + 1:02d}"
            )
            raw_tiers.append((tid, item))
    else:
        raise ValueError(
            "tier_clusters must be a non-empty mapping of tier_id -> clusters or "
            "a non-empty sequence of tier cluster sequences."
        )

    canonical_tiers: list[dict[str, Any]] = []
    any_multi_row_cluster = False
    for tid, raw_clusters in raw_tiers:
        ctx = f"tier_clusters[{tid!r}]"
        if isinstance(raw_clusters, Mapping):
            assert_no_forged_status_claims(raw_clusters, context=ctx)
            if len(raw_clusters) == 0:
                raise ValueError(f"{ctx} must be non-empty.")
            cluster_items: list[tuple[str | None, Any]] = [
                (
                    _validate_safe_id(ck, field_name=f"{ctx} cluster key"),
                    cv,
                )
                for ck, cv in raw_clusters.items()
            ]
        elif (
            not isinstance(raw_clusters, (str, bytes, bytearray, set, frozenset))
            and isinstance(raw_clusters, Sequence)
            and len(raw_clusters) > 0
        ):
            cluster_items = [(None, item) for item in raw_clusters]
        else:
            raise ValueError(f"{ctx} must be a non-empty sequence or mapping of clusters.")

        parsed_clusters: list[dict[str, Any]] = []
        seen_cid_lower: set[str] = set()
        for c_idx, (explicit_cid, raw_c) in enumerate(cluster_items):
            c_ctx = f"{ctx}[{c_idx}]"
            cid = explicit_cid
            if isinstance(raw_c, Mapping):
                assert_no_forged_status_claims(raw_c, context=c_ctx)
                allowed_keys = {"cluster_id", "values"}
                if set(raw_c.keys()) != allowed_keys:
                    raise ValueError(
                        f"{c_ctx} mapping keys must be ['cluster_id', 'values'], "
                        f"got {sorted(raw_c.keys())}."
                    )
                inner_cid = _validate_safe_id(
                    raw_c["cluster_id"],
                    field_name=f"{c_ctx}.cluster_id",
                )
                if explicit_cid is not None and inner_cid != explicit_cid:
                    raise ValueError(
                        f"{c_ctx} outer cluster key {explicit_cid!r} disagrees with "
                        f"inner cluster_id {inner_cid!r}; both must match exactly when both are supplied."
                    )
                cid = inner_cid
                raw_vals = raw_c["values"]
                if (
                    isinstance(raw_vals, (str, bytes, bytearray, Mapping, set, frozenset))
                    or not isinstance(raw_vals, Sequence)
                    or len(raw_vals) == 0
                ):
                    raise ValueError(f"{c_ctx}.values must be a non-empty sequence.")
                vals = [
                    _validate_safe_walsh_scalar(
                        v,
                        field_name=f"{c_ctx}.values[{v_idx}]",
                    )
                    for v_idx, v in enumerate(raw_vals)
                ]
            elif (
                not isinstance(raw_c, (str, bytes, bytearray, set, frozenset))
                and isinstance(raw_c, Sequence)
            ):
                if len(raw_c) == 0:
                    raise ValueError(f"{c_ctx} cluster sequence must be non-empty.")
                vals = [
                    _validate_safe_walsh_scalar(
                        v,
                        field_name=f"{c_ctx}[{v_idx}]",
                    )
                    for v_idx, v in enumerate(raw_c)
                ]
            else:
                vals = [_validate_safe_walsh_scalar(raw_c, field_name=c_ctx)]

            if cid is not None:
                if cid.lower() in seen_cid_lower:
                    raise ValueError(
                        f"{ctx} contains duplicate or case-aliased cluster_id {cid!r}."
                    )
                seen_cid_lower.add(cid.lower())

            sorted_vals = sorted(vals)
            if len(sorted_vals) > 1:
                any_multi_row_cluster = True
            if (
                cluster_repeat_convention
                == BCA_CLUSTER_REPEAT_CONVENTION_WITHIN_CLUSTER_MEAN
            ):
                effective_vals = [
                    _stable_finite_mean(
                        sorted_vals,
                        field_name=f"{c_ctx}.within_cluster_mean",
                    )
                ]
            else:
                effective_vals = list(sorted_vals)

            parsed_clusters.append(
                {
                    "explicit_cluster_id": cid,
                    "raw_values": sorted_vals,
                    "effective_values": effective_vals,
                }
            )

        # Canonical sort within tier for input-order invariance:
        # If explicit cluster_ids are provided for all clusters in the tier, sort by cluster_id;
        # otherwise sort by (tuple(raw_values), explicit_cluster_id or "").
        if all(c["explicit_cluster_id"] is not None for c in parsed_clusters):
            parsed_clusters.sort(key=lambda c: str(c["explicit_cluster_id"]))
        else:
            parsed_clusters.sort(
                key=lambda c: (
                    tuple(c["raw_values"]),
                    "" if c["explicit_cluster_id"] is None else str(c["explicit_cluster_id"]),
                )
            )

        used_cid_lower: set[str] = {
            str(c["explicit_cluster_id"]).lower()
            for c in parsed_clusters
            if c["explicit_cluster_id"] is not None
        }
        final_seen_lower: set[str] = set()
        final_clusters: list[dict[str, Any]] = []
        gen_seq = 1
        for c in parsed_clusters:
            if c["explicit_cluster_id"] is not None:
                cid_final = str(c["explicit_cluster_id"])
                id_source = "explicit"
            else:
                while f"{tid}_C{gen_seq:03d}".lower() in used_cid_lower:
                    gen_seq += 1
                cid_final = f"{tid}_C{gen_seq:03d}"
                used_cid_lower.add(cid_final.lower())
                gen_seq += 1
                id_source = "generated_anonymous"

            if cid_final.lower() in final_seen_lower:
                raise ValueError(
                    f"{ctx} produced duplicate or case-aliased cluster_id {cid_final!r}."
                )
            final_seen_lower.add(cid_final.lower())
            final_clusters.append(
                {
                    "cluster_id": cid_final,
                    "cluster_identity_source": id_source,
                    "session_count": len(c["raw_values"]),
                    "completed_session_count": len(c["raw_values"]),
                    "pending_session_count": 0,
                    "failed_session_count": 0,
                    "cluster_ready": True,
                    "raw_values": list(c["raw_values"]),
                    "effective_values": list(c["effective_values"]),
                }
            )
        canonical_tiers.append(
            {
                "tier_id": tid,
                "cluster_count": len(final_clusters),
                "ready_cluster_count": len(final_clusters),
                "unready_cluster_count": 0,
                "clusters": final_clusters,
            }
        )
    _validate_tier_cluster_walsh_sample_size_bounds(canonical_tiers)
    return (canonical_tiers, any_multi_row_cluster)


def _compute_multi_stratum_jackknife_hl(
    canonical_tiers: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Compute multi-stratum within-tier-centered/scaled delete-one jackknife HL acceleration (SciPy _resampling.py:121-155)."""
    _validate_tier_cluster_walsh_sample_size_bounds(canonical_tiers)
    tier_effective_clusters: list[list[list[float]]] = [
        [list(c["effective_values"]) for c in t["clusters"]]
        for t in canonical_tiers
    ]
    pooled_values: list[float] = [
        v
        for tier in tier_effective_clusters
        for cluster_vals in tier
        for v in cluster_vals
    ]
    point_estimate = _fast_hl_1d(pooled_values)

    singleton_tiers = [
        str(t["tier_id"])
        for t in canonical_tiers
        if int(t["cluster_count"]) < 2
    ]
    if singleton_tiers:
        return {
            "singleton_tiers": singleton_tiers,
            "point_estimate": point_estimate,
            "delete_one_estimates_by_tier": None,
            "delete_one_estimates_flat": None,
            "within_stratum_jackknife_means": None,
            "within_stratum_scaled_cubic_sum": None,
            "within_stratum_scaled_square_sum": None,
            "jackknife_moment_normalization_convention": (
                BCA_JACKKNIFE_MOMENT_NORMALIZATION_CONVENTION
            ),
            "jackknife_moment_scale_d": None,
            "within_stratum_normalized_cubic_sum": None,
            "within_stratum_normalized_square_sum": None,
            "normalized_cubic_sum_unavailable_reason": "singleton_stratum",
            "normalized_square_sum_unavailable_reason": "singleton_stratum",
            "raw_moments_representable_in_float64": None,
            "raw_moments_unavailable_reason": "singleton_stratum",
            "jackknife_acceleration_unavailable_reason": "singleton_stratum",
            "acceleration_a": None,
            "zero_jackknife_denominator": False,
        }

    delete_one_by_tier: dict[str, list[float]] = {}
    delete_one_flat: list[float] = []
    jackknife_means_by_tier: dict[str, float] = {}
    anchored_frac_devs_by_tier: list[tuple[int, list[Fraction]]] = []

    for j, tier_meta in enumerate(canonical_tiers):
        tid = str(tier_meta["tier_id"])
        n_j = len(tier_effective_clusters[j])
        theta_ji: list[float] = []
        for i in range(n_j):
            leave_one_out_vals: list[float] = []
            for s_idx, stratum in enumerate(tier_effective_clusters):
                if s_idx == j:
                    for c_idx, c_vals in enumerate(stratum):
                        if c_idx != i:
                            leave_one_out_vals.extend(c_vals)
                else:
                    for c_vals in stratum:
                        leave_one_out_vals.extend(c_vals)
            est_ji = _fast_hl_1d(leave_one_out_vals)
            theta_ji.append(est_ji)
            delete_one_flat.append(est_ji)

        delete_one_by_tier[tid] = theta_ji
        theta_frac_j = [Fraction(float(v)) for v in theta_ji]
        mean_frac_j = sum(theta_frac_j, Fraction(0)) / Fraction(n_j)
        mean_j = float(mean_frac_j)
        if not math.isfinite(mean_j):
            raise ValueError(
                f"within_stratum_jackknife_means[{tid!r}] is non-finite ({mean_j!r})."
            )
        jackknife_means_by_tier[tid] = 0.0 if mean_j == 0.0 else mean_j
        anchor_frac_j = theta_frac_j[0]
        devs_frac_j = [tf - anchor_frac_j for tf in theta_frac_j]
        anchored_frac_devs_by_tier.append((n_j, devs_frac_j))

    # Single global exact scale D = max(abs(d_ji)) across all strata (preserves relative stratum weights; #1701):
    scale_d_frac = max(
        (abs(d) for _, devs_j in anchored_frac_devs_by_tier for d in devs_j),
        default=Fraction(0),
    )
    if scale_d_frac <= 0:
        return {
            "singleton_tiers": [],
            "point_estimate": point_estimate,
            "delete_one_estimates_by_tier": delete_one_by_tier,
            "delete_one_estimates_flat": delete_one_flat,
            "within_stratum_jackknife_means": jackknife_means_by_tier,
            "within_stratum_scaled_cubic_sum": 0.0,
            "within_stratum_scaled_square_sum": 0.0,
            "jackknife_moment_normalization_convention": (
                BCA_JACKKNIFE_MOMENT_NORMALIZATION_CONVENTION
            ),
            "jackknife_moment_scale_d": 0.0,
            "within_stratum_normalized_cubic_sum": 0.0,
            "within_stratum_normalized_square_sum": 0.0,
            "normalized_cubic_sum_unavailable_reason": None,
            "normalized_square_sum_unavailable_reason": None,
            "raw_moments_representable_in_float64": True,
            "raw_moments_unavailable_reason": None,
            "jackknife_acceleration_unavailable_reason": (
                "within_stratum_jackknife_variance_denominator_is_zero"
            ),
            "acceleration_a": None,
            "zero_jackknife_denominator": True,
        }

    scale_d, _ = _try_fraction_to_float64(
        scale_d_frac,
        kind="jackknife_moment_scale_d",
    )

    # Preserve exact ratios through centered within-stratum influence terms before common normalization (#1701, Task 5372):
    q_norm_frac = Fraction(0)
    c_norm_frac = Fraction(0)
    for n_j, devs_frac_j in anchored_frac_devs_by_tier:
        n_frac = Fraction(n_j)
        weight_j = Fraction(n_j - 1, n_j)
        mean_dev_frac_j = sum(devs_frac_j, Fraction(0)) / n_frac
        for d_ji in devs_frac_j:
            w_ji = weight_j * (mean_dev_frac_j - d_ji) / scale_d_frac
            w2 = w_ji * w_ji
            w3 = w2 * w_ji
            q_norm_frac += w2
            c_norm_frac += w3

    norm_q, norm_q_reason = _try_fraction_to_float64(
        q_norm_frac,
        kind="normalized_square_sum",
    )
    norm_c, norm_c_reason = _try_fraction_to_float64(
        c_norm_frac,
        kind="normalized_cubic_sum",
    )
    if norm_q is None or norm_q <= 0.0:
        nq_reason = norm_q_reason or "normalized_square_sum_nonpositive"
        return {
            "singleton_tiers": [],
            "point_estimate": point_estimate,
            "delete_one_estimates_by_tier": delete_one_by_tier,
            "delete_one_estimates_flat": delete_one_flat,
            "within_stratum_jackknife_means": jackknife_means_by_tier,
            "within_stratum_scaled_cubic_sum": None,
            "within_stratum_scaled_square_sum": None,
            "jackknife_moment_normalization_convention": (
                BCA_JACKKNIFE_MOMENT_NORMALIZATION_CONVENTION
            ),
            "jackknife_moment_scale_d": scale_d,
            "within_stratum_normalized_cubic_sum": norm_c,
            "within_stratum_normalized_square_sum": None,
            "normalized_cubic_sum_unavailable_reason": norm_c_reason,
            "normalized_square_sum_unavailable_reason": nq_reason,
            "raw_moments_representable_in_float64": False,
            "raw_moments_unavailable_reason": nq_reason,
            "jackknife_acceleration_unavailable_reason": nq_reason,
            "acceleration_a": None,
            "zero_jackknife_denominator": True,
        }

    # Evaluate exact acceleration ratio from exact c_norm_frac and q_norm_frac before single float64 conversion:
    if c_norm_frac == 0:
        a_hat: float | None = 0.0
        a_unavail_reason: str | None = None
    else:
        sqrt_q_norm = math.sqrt(norm_q)
        a_frac = c_norm_frac / (
            Fraction(6) * q_norm_frac * Fraction(sqrt_q_norm)
        )
        a_hat, a_unavail_reason = _try_fraction_to_float64(
            a_frac,
            kind="jackknife_acceleration_a",
        )

    # Evaluate complete raw moment products (D^2 * Q and D^3 * C) in exact rational arithmetic before single float64 conversion (#1701, Task 5372):
    d2_frac = scale_d_frac * scale_d_frac
    q_raw_frac = d2_frac * q_norm_frac
    c_raw_frac = (d2_frac * scale_d_frac) * c_norm_frac
    raw_square_sum, sq_unavail_reason = _try_fraction_to_float64(
        q_raw_frac,
        kind="raw_square_sum",
    )
    raw_cubic_sum, cub_unavail_reason = _try_fraction_to_float64(
        c_raw_frac,
        kind="raw_cubic_sum",
    )

    # Keep raw_moments_unavailable_reason strictly exclusive to raw moment failures (#1701 comment 7251899632):
    if sq_unavail_reason is not None and cub_unavail_reason is not None:
        if "overflow" in sq_unavail_reason and "overflow" in cub_unavail_reason:
            raw_unavail_reason: str | None = (
                "raw_cubic_and_square_sums_overflow_in_float64"
            )
        elif (
            "underflow" in sq_unavail_reason
            and "underflow" in cub_unavail_reason
        ):
            raw_unavail_reason = (
                "raw_cubic_and_square_sums_underflow_to_zero_in_float64"
            )
        else:
            raw_unavail_reason = f"{cub_unavail_reason}; {sq_unavail_reason}"
    elif cub_unavail_reason is not None:
        raw_unavail_reason = cub_unavail_reason
    elif sq_unavail_reason is not None:
        raw_unavail_reason = sq_unavail_reason
    else:
        raw_unavail_reason = None

    return {
        "singleton_tiers": [],
        "point_estimate": point_estimate,
        "delete_one_estimates_by_tier": delete_one_by_tier,
        "delete_one_estimates_flat": delete_one_flat,
        "within_stratum_jackknife_means": jackknife_means_by_tier,
        "within_stratum_scaled_cubic_sum": raw_cubic_sum,
        "within_stratum_scaled_square_sum": raw_square_sum,
        "jackknife_moment_normalization_convention": (
            BCA_JACKKNIFE_MOMENT_NORMALIZATION_CONVENTION
        ),
        "jackknife_moment_scale_d": scale_d,
        "within_stratum_normalized_cubic_sum": norm_c,
        "within_stratum_normalized_square_sum": norm_q,
        "normalized_cubic_sum_unavailable_reason": norm_c_reason,
        "normalized_square_sum_unavailable_reason": norm_q_reason,
        "raw_moments_representable_in_float64": (
            sq_unavail_reason is None and cub_unavail_reason is None
        ),
        "raw_moments_unavailable_reason": raw_unavail_reason,
        "jackknife_acceleration_unavailable_reason": a_unavail_reason,
        "acceleration_a": a_hat,
        "zero_jackknife_denominator": False,
    }


def tier_stratified_bca_jackknife_acceleration(
    tier_clusters: Any,
    *,
    domain: str,
    cluster_repeat_convention: str = BCA_CLUSTER_REPEAT_CONVENTION_KEEP_ALL_SESSION_ROWS,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Compute exact multi-stratum within-tier-centered/scaled delete-one jackknife HL acceleration without running 10,000 draws (Task 5215)."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="tier_stratified_bca_jackknife_acceleration",
    )
    checked_domain = _validate_hodges_lehmann_domain(domain)
    checked_repeat_conv = validate_non_empty_str(
        cluster_repeat_convention,
        field_name="cluster_repeat_convention",
    )
    if checked_repeat_conv not in SUPPORTED_BCA_CLUSTER_REPEAT_CONVENTIONS:
        raise ValueError(
            f"cluster_repeat_convention must be one of "
            f"{list(SUPPORTED_BCA_CLUSTER_REPEAT_CONVENTIONS)}, got {cluster_repeat_convention!r}."
        )
    canonical_tiers, any_multi_row = _canonicalize_synthetic_tier_clusters(
        tier_clusters,
        cluster_repeat_convention=checked_repeat_conv,
    )
    jk = _compute_multi_stratum_jackknife_hl(canonical_tiers)
    input_sha256 = canonical_json_sha256(
        {
            "domain": checked_domain,
            "cluster_repeat_convention": checked_repeat_conv,
            "tiers": canonical_tiers,
        }
    )
    available = (
        len(jk["singleton_tiers"]) == 0
        and not bool(jk["zero_jackknife_denominator"])
        and jk["acceleration_a"] is not None
    )
    if jk["singleton_tiers"]:
        status = "unavailable_singleton_stratum"
    elif jk["zero_jackknife_denominator"]:
        status = "unavailable_zero_jackknife_denominator"
    elif jk["acceleration_a"] is None:
        status = "unavailable_nonrepresentable_jackknife_acceleration"
    else:
        status = "completed_available"

    payload: dict[str, Any] = {
        "schema": STAGE4_BCA_JACKKNIFE_RECEIPT_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "domain": checked_domain,
        "domain_kind": "numerical",
        "is_ordinal_rank_domain": False,
        "cluster_repeat_convention": checked_repeat_conv,
        "multi_stratum_within_tier_centered_scaled_jackknife": True,
        "pooled_delete_one_jackknife_used": False,
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        "live_inference_authorized": False,
        "available": available,
        "jackknife_status": status,
        "any_multi_session_clusters": any_multi_row,
        "tiers": canonical_tiers,
        "input_sha256": input_sha256,
        **jk,
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="bca_jackknife_receipt_sha256",
        context="tier_stratified_bca_jackknife_acceleration",
    )


def _extract_panel_tier_clusters_for_bca(
    checked_panel: Mapping[str, Any],
    *,
    analysis_gate: str,
    candidate_arm_id: str,
    reference_arm_id: str,
    cluster_repeat_convention: str,
) -> tuple[
    dict[str, Any],
    str,
    str,
    dict[str, Any],
    dict[str, Any],
    list[dict[str, Any]],
    bool,
    str | None,
    str | None,
]:
    """Extract source-bound scheduled tier/cluster/session inventory and numeric differences from a validated panel (#1692, #1700)."""
    bound_ledger = _compute_completion_ledger_from_validated_panel(checked_panel)
    observations: list[dict[str, Any]] = list(checked_panel["observations"])
    ordered_slices, arm2_schedule_status, _, _ = _extract_validated_panel_slices(
        observations,
        context="panel.observations",
    )
    raw_blocks, gate_arm_ids = _extract_blocks_for_analysis_gate(
        ordered_slices,
        analysis_gate=analysis_gate,
        arm2_schedule_status=arm2_schedule_status,
    )
    if candidate_arm_id not in gate_arm_ids or reference_arm_id not in gate_arm_ids:
        raise ValueError(
            f"Contrast arms ({candidate_arm_id!r}, {reference_arm_id!r}) must belong to "
            f"gate arms {list(gate_arm_ids)} for analysis_gate={analysis_gate!r}."
        )
    analysis_domain, analysis_domain_sha256 = _extract_homogeneous_panel_test_domain(
        raw_blocks,
        context="tier_stratified_clustered_bca_bootstrap",
    )
    cluster_unit = (
        "target_x_refiner"
        if analysis_gate == ANALYSIS_GATE_B_STAGED_HUMAN
        else "target"
    )

    # Group scheduled contrast-pair block records by tier and typed (target_id, refiner_id) tuple
    # BEFORE checking numeric completion so unavailable receipts retain full scheduled inventory (#1700)
    # and Gate B never collides on '::' delimiters (#1692):
    clusters_by_tier_and_tuple: dict[
        str, dict[tuple[str, str | None], list[dict[str, Any]]]
    ] = {tid: {} for tid in CANONICAL_TIER_IDS}

    for blk in raw_blocks:
        tid = str(blk["tier_id"])
        target_id = str(blk["target_id"])
        refiner_id = (
            str(blk["refiner_id"])
            if (
                analysis_gate == ANALYSIS_GATE_B_STAGED_HUMAN
                and blk["refiner_id"] is not None
            )
            else None
        )
        session_id = (
            None if blk["session_id"] is None else str(blk["session_id"])
        )
        cluster_key = (target_id, refiner_id)
        by_arm = {str(r["arm_id"]): r for r in blk["rows"]}
        cand_row = by_arm[candidate_arm_id]
        ref_row = by_arm[reference_arm_id]

        if (
            cand_row["scheduled_disposition"] == PENDING_HUMAN_SESSION_DISPOSITION
            or ref_row["scheduled_disposition"] == PENDING_HUMAN_SESSION_DISPOSITION
        ):
            pair_status = "pending_human_session"
            paired_diff: float | None = None
        elif (
            cand_row["status_code"] != COMPLETED_STATUS_CODE
            or cand_row["delta_r_free"] is None
            or ref_row["status_code"] != COMPLETED_STATUS_CODE
            or ref_row["delta_r_free"] is None
        ):
            pair_status = "failed_or_incommensurable"
            paired_diff = None
        else:
            cand_v = _validate_safe_walsh_scalar(
                cand_row["delta_r_free"],
                field_name="candidate.delta_r_free",
            )
            ref_v = _validate_safe_walsh_scalar(
                ref_row["delta_r_free"],
                field_name="reference.delta_r_free",
            )
            paired_diff = _validate_safe_walsh_scalar(
                cand_v - ref_v,
                field_name="paired_delta_r_free",
            )
            pair_status = "completed_commensurable"

        clusters_by_tier_and_tuple[tid].setdefault(cluster_key, []).append(
            {
                "block_id": str(blk["block_id"]),
                "session_id": session_id,
                "pair_status": pair_status,
                "paired_delta_r_free": paired_diff,
            }
        )

    canonical_tiers: list[dict[str, Any]] = []
    any_multi_row = False
    total_clusters = 0
    ready_clusters = 0
    total_pairs = 0
    completed_pairs = 0
    pending_pairs = 0
    failed_pairs = 0
    multi_session_clusters = 0

    for tid in CANONICAL_TIER_IDS:
        c_map = clusters_by_tier_and_tuple[tid]
        if not c_map:
            continue
        sorted_keys = sorted(
            c_map.keys(),
            key=lambda k: (k[0], _typed_nullable_str_sort_key(k[1])),
        )
        tier_clusters_list: list[dict[str, Any]] = []
        seen_cid_lower: set[str] = set()
        tier_ready_count = 0

        for target_id, refiner_id in sorted_keys:
            session_records = sorted(
                c_map[(target_id, refiner_id)],
                key=lambda r: (
                    _typed_nullable_str_sort_key(r["session_id"]),
                    str(r["block_id"]),
                ),
            )
            s_count = len(session_records)
            comp_count = sum(
                1
                for r in session_records
                if r["pair_status"] == "completed_commensurable"
            )
            pend_count = sum(
                1
                for r in session_records
                if r["pair_status"] == "pending_human_session"
            )
            fail_count = sum(
                1
                for r in session_records
                if r["pair_status"] == "failed_or_incommensurable"
            )
            c_ready = comp_count == s_count and s_count > 0

            total_clusters += 1
            total_pairs += s_count
            completed_pairs += comp_count
            pending_pairs += pend_count
            failed_pairs += fail_count
            if s_count > 1:
                any_multi_row = True
                multi_session_clusters += 1

            cluster_identity = {
                "analysis_gate": analysis_gate,
                "tier_id": tid,
                "target_id": target_id,
                "refiner_id": _encode_typed_nullable_str(refiner_id),
            }
            cluster_identity_sha256 = canonical_json_sha256(cluster_identity)
            if analysis_gate == ANALYSIS_GATE_B_STAGED_HUMAN:
                cid = f"gate_b_cluster_{cluster_identity_sha256[:24]}"
            else:
                cid = target_id
            if cid.lower() in seen_cid_lower:
                raise ValueError(
                    f"Duplicate Gate B/A cluster_id {cid!r} in tier {tid!r}."
                )
            seen_cid_lower.add(cid.lower())

            if c_ready:
                ready_clusters += 1
                tier_ready_count += 1
                # Retain all session values with multiplicity (never deduplicate equal session deltas):
                raw_vals: list[float] | None = [
                    float(r["paired_delta_r_free"]) for r in session_records
                ]
                assert raw_vals is not None
                if (
                    cluster_repeat_convention
                    == BCA_CLUSTER_REPEAT_CONVENTION_WITHIN_CLUSTER_MEAN
                ):
                    eff_vals: list[float] | None = [
                        _stable_finite_mean(
                            raw_vals,
                            field_name=f"tier_clusters[{tid!r}][{cid!r}].within_cluster_mean",
                        )
                    ]
                else:
                    eff_vals = list(raw_vals)
            else:
                raw_vals = None
                eff_vals = None

            tier_clusters_list.append(
                {
                    "cluster_id": cid,
                    "target_id": target_id,
                    "refiner_id": refiner_id,
                    "cluster_identity": cluster_identity,
                    "cluster_identity_sha256": cluster_identity_sha256,
                    "session_ids": [r["session_id"] for r in session_records],
                    "session_count": s_count,
                    "completed_session_count": comp_count,
                    "pending_session_count": pend_count,
                    "failed_session_count": fail_count,
                    "cluster_ready": c_ready,
                    "raw_values": raw_vals,
                    "effective_values": eff_vals,
                }
            )
        canonical_tiers.append(
            {
                "tier_id": tid,
                "cluster_count": len(tier_clusters_list),
                "ready_cluster_count": tier_ready_count,
                "unready_cluster_count": len(tier_clusters_list) - tier_ready_count,
                "clusters": tier_clusters_list,
            }
        )

    contrast_pair_inventory: dict[str, Any] = {
        "denominator_scope": (
            "two_arm_paired_contrast_blocks_within_analysis_gate_not_full_schedule_observations"
        ),
        "full_schedule_observation_denominator": int(
            bound_ledger["overall"]["scheduled_count"]
        ),
        "scheduled_tier_count": len(canonical_tiers),
        "scheduled_cluster_count": total_clusters,
        "ready_cluster_count": ready_clusters,
        "unready_cluster_count": total_clusters - ready_clusters,
        "scheduled_contrast_pair_count": total_pairs,
        "completed_contrast_pair_count": completed_pairs,
        "pending_contrast_pair_count": pending_pairs,
        "failed_or_incommensurable_contrast_pair_count": failed_pairs,
        "repeated_session_cluster_count": multi_session_clusters,
    }

    if pending_pairs > 0:
        unavail_status: str | None = "unavailable_pending_human_session"
        unavail_reason: str | None = "pending_human_session_blocks_present"
    elif failed_pairs > 0:
        unavail_status = "unavailable_non_completed_numeric_outcomes"
        unavail_reason = (
            "contrast_has_failed_or_incommensurable_runs_complete_case_fallback_forbidden"
        )
    else:
        unavail_status = None
        unavail_reason = None

    _validate_tier_cluster_walsh_sample_size_bounds(canonical_tiers)

    return (
        analysis_domain,
        analysis_domain_sha256,
        cluster_unit,
        bound_ledger,
        contrast_pair_inventory,
        canonical_tiers,
        any_multi_row,
        unavail_status,
        unavail_reason,
    )


def _evaluate_cluster_id_resamples_hl(
    tier_effective_clusters: Sequence[Sequence[Sequence[float]]],
    *resampled_cluster_indices: np.ndarray,
    axis: int = -1,
    max_pair_floats_per_chunk: int | None = None,
) -> np.ndarray:
    """Evaluate pooled Hodges-Lehmann pseudomedian across tier-stratified resampled cluster indices in bounded-memory chunks (#1699)."""
    effective_max = (
        MAX_BCA_WALSH_PAIR_FLOATS_PER_CHUNK
        if max_pair_floats_per_chunk is None
        else max_pair_floats_per_chunk
    )
    checked_max_floats = validate_strict_int(
        effective_max,
        field_name="max_pair_floats_per_chunk",
        min_value=1,
    )
    first = np.asarray(resampled_cluster_indices[0])
    if first.ndim == 1:
        idx_1d_lists = [
            np.asarray(idx_arr, dtype=np.int64).tolist()
            for idx_arr in resampled_cluster_indices
        ]
        expanded_1d_n = sum(
            len(tier_effective_clusters[s_idx][int(c_idx)])
            for s_idx, idx_list in enumerate(idx_1d_lists)
            for c_idx in idx_list
        )
        _validate_bca_walsh_pair_ceiling(
            expanded_1d_n,
            max_pair_floats_per_chunk=checked_max_floats,
            context="_evaluate_cluster_id_resamples_hl(1d)",
        )
        pooled: list[float] = []
        for s_idx, idx_list in enumerate(idx_1d_lists):
            stratum = tier_effective_clusters[s_idx]
            for c_idx in idx_list:
                pooled.extend(stratum[int(c_idx)])
        return np.asarray(
            _fast_hl_1d(pooled, max_pair_floats_per_chunk=checked_max_floats),
            dtype=np.float64,
        )

    # Fast vectorized path when every cluster in every tier has exactly 1 effective value:
    all_single_scalar = all(
        len(c_vals) == 1
        for stratum in tier_effective_clusters
        for c_vals in stratum
    )
    if all_single_scalar:
        total_n = sum(
            int(np.asarray(arr).shape[-1]) for arr in resampled_cluster_indices
        )
        n_pairs, checked_max_floats = _validate_bca_walsh_pair_ceiling(
            total_n,
            max_pair_floats_per_chunk=checked_max_floats,
            context="_evaluate_cluster_id_resamples_hl(vectorized)",
        )
        batch_shape = first.shape[:-1]
        n_batches = int(np.prod(batch_shape))
        if n_batches == 0:
            return np.empty(batch_shape, dtype=np.float64)
        flat_indices = [
            np.asarray(arr, dtype=np.int64).reshape((n_batches, int(arr.shape[-1])))
            for arr in resampled_cluster_indices
        ]
        stratum_scalar_vecs = [
            np.asarray([c_vals[0] for c_vals in stratum], dtype=np.float64)
            for stratum in tier_effective_clusters
        ]
        chunk_rows = min(n_batches, checked_max_floats // n_pairs)
        out = np.empty((n_batches,), dtype=np.float64)
        for start in range(0, n_batches, chunk_rows):
            end = min(n_batches, start + chunk_rows)
            chunk_parts = [
                stratum_scalar_vecs[s_idx][flat_indices[s_idx][start:end]]
                for s_idx in range(len(flat_indices))
            ]
            chunk_2d = np.concatenate(chunk_parts, axis=-1)
            out[start:end] = _fast_hl_2d(
                chunk_2d,
                max_pair_floats_per_chunk=checked_max_floats,
            )
        return out.reshape(batch_shape)

    # General multi-session cluster path (preserves whole cluster session rows with multiplicity):
    max_draw_n = sum(
        int(np.asarray(arr).shape[-1])
        * max((len(c_vals) for c_vals in tier_effective_clusters[s_idx]), default=0)
        for s_idx, arr in enumerate(resampled_cluster_indices)
    )
    _validate_bca_walsh_pair_ceiling(
        max_draw_n,
        max_pair_floats_per_chunk=checked_max_floats,
        context="_evaluate_cluster_id_resamples_hl(repeated_clusters_worst_case)",
    )
    batch_shape = first.shape[:-1]
    n_batches = int(np.prod(batch_shape))
    flat_indices = [
        np.asarray(arr, dtype=np.int64).reshape((n_batches, int(arr.shape[-1])))
        for arr in resampled_cluster_indices
    ]
    out = np.empty(n_batches, dtype=np.float64)
    for b in range(n_batches):
        row_vals: list[float] = []
        for s_idx, idx_2d in enumerate(flat_indices):
            stratum = tier_effective_clusters[s_idx]
            for c_idx in idx_2d[b].tolist():
                row_vals.extend(stratum[int(c_idx)])
        out[b] = _fast_hl_1d(
            row_vals,
            max_pair_floats_per_chunk=checked_max_floats,
        )
    return out.reshape(batch_shape)


def tier_stratified_clustered_bca_bootstrap(
    *,
    domain: str,
    bca_convention: str = BCA_METHOD_TIER_STRATIFIED_CLUSTERED_SCIPY_V1,
    n_resamples: int = U08_BCA_BOOTSTRAP_RESAMPLES,
    seed: int | None = None,
    panel: Mapping[str, Any] | None = None,
    analysis_gate: str | None = None,
    candidate_arm_id: str | None = None,
    reference_arm_id: str | None = None,
    tier_clusters: Any = None,
    precomputed_bootstrap_distribution: Sequence[float | int] | None = None,
    missing_outcome_convention: str = BCA_MISSING_OUTCOME_CONVENTION_REQUIRE_ALL_COMPLETED,
    cluster_repeat_convention: str = BCA_CLUSTER_REPEAT_CONVENTION_KEEP_ALL_SESSION_ROWS,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Compute tier-stratified target/refiner-clustered Hodges-Lehmann BCa 95% confidence interval with exactly 10,000 resamples (Task 5215)."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="tier_stratified_clustered_bca_bootstrap",
    )
    checked_domain = _validate_hodges_lehmann_domain(domain)
    checked_bca_conv = validate_non_empty_str(
        bca_convention,
        field_name="bca_convention",
    )
    if checked_bca_conv not in SUPPORTED_BCA_METHOD_CONVENTIONS:
        raise ValueError(
            f"bca_convention must be an explicit supported convention in "
            f"{list(SUPPORTED_BCA_METHOD_CONVENTIONS)}, got {bca_convention!r}."
        )
    checked_n_resamples = validate_strict_int(
        n_resamples,
        field_name="n_resamples",
    )
    if checked_n_resamples != U08_BCA_BOOTSTRAP_RESAMPLES:
        raise ValueError(
            f"n_resamples must be exactly {U08_BCA_BOOTSTRAP_RESAMPLES} per U08 "
            f"(SciPy default 9999 or other counts are forbidden), got {n_resamples!r}."
        )
    checked_missing_conv = validate_non_empty_str(
        missing_outcome_convention,
        field_name="missing_outcome_convention",
    )
    if checked_missing_conv not in SUPPORTED_BCA_MISSING_OUTCOME_CONVENTIONS:
        raise ValueError(
            f"missing_outcome_convention must be one of "
            f"{list(SUPPORTED_BCA_MISSING_OUTCOME_CONVENTIONS)}, got {missing_outcome_convention!r}."
        )
    checked_repeat_conv = validate_non_empty_str(
        cluster_repeat_convention,
        field_name="cluster_repeat_convention",
    )
    if checked_repeat_conv not in SUPPORTED_BCA_CLUSTER_REPEAT_CONVENTIONS:
        raise ValueError(
            f"cluster_repeat_convention must be one of "
            f"{list(SUPPORTED_BCA_CLUSTER_REPEAT_CONVENTIONS)}, got {cluster_repeat_convention!r}."
        )

    # Validate and bind precomputed_bootstrap_distribution BEFORE any panel/tier extraction or early return (#1698):
    if checked_bca_conv == BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1:
        if (
            precomputed_bootstrap_distribution is None
            or isinstance(
                precomputed_bootstrap_distribution,
                (str, bytes, bytearray, Mapping, set, frozenset),
            )
            or not isinstance(precomputed_bootstrap_distribution, Sequence)
            or len(precomputed_bootstrap_distribution) != checked_n_resamples
        ):
            raise ValueError(
                f"bca_convention={checked_bca_conv!r} requires "
                f"precomputed_bootstrap_distribution to be a sequence of length "
                f"{checked_n_resamples}."
            )
        validated_precomputed_draws: list[float] | None = [
            _validate_safe_walsh_scalar(
                v,
                field_name=f"precomputed_bootstrap_distribution[{idx}]",
            )
            for idx, v in enumerate(precomputed_bootstrap_distribution)
        ]
        precomputed_bootstrap_distribution_sha256: str | None = (
            canonical_json_sha256(
                {
                    "precomputed_bootstrap_distribution": validated_precomputed_draws
                }
            )
        )
        checked_seed: int | None = (
            None
            if seed is None
            else validate_strict_int(seed, field_name="seed", min_value=0)
        )
    else:
        if precomputed_bootstrap_distribution is not None:
            raise ValueError(
                "precomputed_bootstrap_distribution is allowed only when "
                f"bca_convention={BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1!r}."
            )
        if seed is None:
            raise ValueError(
                "seed (non-negative int) is required for seeded 10,000-resample BCa bootstrap."
            )
        checked_seed = validate_strict_int(seed, field_name="seed", min_value=0)
        validated_precomputed_draws = None
        precomputed_bootstrap_distribution_sha256 = None

    if panel is not None:
        if tier_clusters is not None:
            raise ValueError("Specify either panel or tier_clusters, not both.")
        checked_panel = validate_admitted_panel_receipt(panel)
        checked_gate = _validate_analysis_gate(analysis_gate)
        checked_cand_arm = validate_non_empty_str(
            candidate_arm_id,
            field_name="candidate_arm_id",
        )
        checked_ref_arm = validate_non_empty_str(
            reference_arm_id,
            field_name="reference_arm_id",
        )
        if checked_cand_arm == checked_ref_arm:
            raise ValueError("candidate_arm_id and reference_arm_id must be distinct.")
        (
            analysis_domain,
            analysis_domain_sha256,
            cluster_unit,
            bound_ledger,
            contrast_pair_inventory,
            canonical_tiers,
            any_multi_row,
            unavail_status,
            unavail_reason,
        ) = _extract_panel_tier_clusters_for_bca(
            checked_panel,
            analysis_gate=checked_gate,
            candidate_arm_id=checked_cand_arm,
            reference_arm_id=checked_ref_arm,
            cluster_repeat_convention=checked_repeat_conv,
        )
        input_mode = "bound_admitted_panel"
        schedule_id = checked_panel["schedule_id"]
        panel_sha = checked_panel["panel_receipt_sha256"]
        bound_ledger_sha: str | None = str(bound_ledger["ledger_receipt_sha256"])
        bound_ledger_obj: dict[str, Any] | None = bound_ledger
    elif tier_clusters is not None:
        canonical_tiers, any_multi_row = _canonicalize_synthetic_tier_clusters(
            tier_clusters,
            cluster_repeat_convention=checked_repeat_conv,
        )
        checked_gate = (
            None if analysis_gate is None else _validate_analysis_gate(analysis_gate)
        )
        checked_cand_arm = candidate_arm_id
        checked_ref_arm = reference_arm_id
        cluster_unit = (
            "target_x_refiner"
            if checked_gate == ANALYSIS_GATE_B_STAGED_HUMAN
            else "target"
        )
        analysis_domain = None
        analysis_domain_sha256 = None
        unavail_status = None
        unavail_reason = None
        input_mode = "synthetic_tier_clusters_fixture"
        schedule_id = None
        panel_sha = None
        bound_ledger_sha = None
        bound_ledger_obj = None
        synth_total_clusters = sum(int(t["cluster_count"]) for t in canonical_tiers)
        synth_total_pairs = sum(
            int(c["session_count"])
            for t in canonical_tiers
            for c in t["clusters"]
        )
        synth_multi_clusters = sum(
            1
            for t in canonical_tiers
            for c in t["clusters"]
            if int(c["session_count"]) > 1
        )
        contrast_pair_inventory = {
            "denominator_scope": "synthetic_tier_cluster_pairs_only_no_panel_schedule",
            "full_schedule_observation_denominator": None,
            "scheduled_tier_count": len(canonical_tiers),
            "scheduled_cluster_count": synth_total_clusters,
            "ready_cluster_count": synth_total_clusters,
            "unready_cluster_count": 0,
            "scheduled_contrast_pair_count": synth_total_pairs,
            "completed_contrast_pair_count": synth_total_pairs,
            "pending_contrast_pair_count": 0,
            "failed_or_incommensurable_contrast_pair_count": 0,
            "repeated_session_cluster_count": synth_multi_clusters,
        }
    else:
        raise ValueError("Provide either panel or tier_clusters.")

    domain_digest = canonical_json_sha256(
        {
            "domain": checked_domain,
            "bca_convention": checked_bca_conv,
            "n_resamples": checked_n_resamples,
            "seed": checked_seed,
            "precomputed_bootstrap_distribution_sha256": (
                precomputed_bootstrap_distribution_sha256
            ),
            "missing_outcome_convention": checked_missing_conv,
            "cluster_repeat_convention": checked_repeat_conv,
            "panel_receipt_sha256": panel_sha,
            "bound_completion_ledger_sha256": bound_ledger_sha,
            "analysis_gate": checked_gate,
            "candidate_arm_id": checked_cand_arm,
            "reference_arm_id": checked_ref_arm,
            "tiers": canonical_tiers,
        }
    )

    base_meta: dict[str, Any] = {
        "schema": STAGE4_BCA_RECEIPT_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "estimator": "hodges_lehmann_walsh_pseudomedian",
        "walsh_convention": HODGES_LEHMANN_WALSH_CONVENTION,
        "bca_convention": checked_bca_conv,
        "rng_algorithm": (
            "fixed_draw_arithmetic_oracle_no_rng"
            if checked_bca_conv == BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1
            else "numpy_default_rng_pcg64_scipy_bootstrap_v1_17_1"
        ),
        "seed": checked_seed,
        "n_resamples": checked_n_resamples,
        "precomputed_bootstrap_distribution_sha256": (
            precomputed_bootstrap_distribution_sha256
        ),
        "max_walsh_pair_sample_size": MAX_WALSH_PAIR_SAMPLE_SIZE,
        "max_walsh_pair_floats_per_chunk": MAX_BCA_WALSH_PAIR_FLOATS_PER_CHUNK,
        "max_bca_sample_size_at_default_pair_ceiling": (
            MAX_BCA_WALSH_SAMPLE_SIZE_DEFAULT_CHUNK
        ),
        "single_row_exceeding_pair_ceiling_rejected": True,
        "pair_ceiling_enforced_before_triu_and_walsh_allocation": True,
        "pair_ceiling_scope": (
            "per_chunk_walsh_pair_float64_buffer_not_total_process_rss"
        ),
        "temporary_allocation_overhead_note": (
            BCA_WALSH_PAIR_CEILING_TEMPORARY_OVERHEAD_NOTE
        ),
        "computational_support_bound_not_scientific_threshold": True,
        "chunked_walsh_evaluation_preserves_rng_draw_order": True,
        "confidence_level_two_sided": U08_BCA_CONFIDENCE_LEVEL_TWO_SIDED,
        "alpha_two_sided_tail_each": 0.025,
        "upper_endpoint_one_sided_quantile": 0.975,
        "is_two_sided_97_5_interval": False,
        "fixed_draw_arithmetic_check_only_not_coverage": (
            checked_bca_conv == BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1
        ),
        "domain": checked_domain,
        "domain_kind": "numerical",
        "is_ordinal_rank_domain": False,
        "ordinal_rank_substitution_used": False,
        "complete_case_fallback_used": False,
        "percentile_fallback_used": False,
        "quantile_clipping_used": False,
        "within_tier_independent_resampling": True,
        "multi_stratum_within_tier_centered_scaled_jackknife": True,
        "pooled_delete_one_jackknife_used": False,
        "jackknife_moment_normalization_convention": (
            BCA_JACKKNIFE_MOMENT_NORMALIZATION_CONVENTION
        ),
        "standard_error_normalization_convention": (
            BCA_STANDARD_ERROR_NORMALIZATION_CONVENTION
        ),
        "bias_correction_uses_half_bootstrap_ties": True,
        "missing_outcome_convention": checked_missing_conv,
        "cluster_repeat_convention": checked_repeat_conv,
        "live_missing_outcome_estimand_selected": False,
        "live_human_repeat_weighting_selected": False,
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        "live_inference_authorized": False,
        "input_mode": input_mode,
        "schedule_id": schedule_id,
        "panel_receipt_sha256": panel_sha,
        "bound_completion_ledger_sha256": bound_ledger_sha,
        "bound_completion_ledger": bound_ledger_obj,
        "contrast_pair_inventory": contrast_pair_inventory,
        "analysis_gate": checked_gate,
        "analysis_domain": analysis_domain,
        "analysis_domain_sha256": analysis_domain_sha256,
        "cluster_unit": cluster_unit,
        "any_multi_session_clusters": any_multi_row,
        "candidate_arm_id": checked_cand_arm,
        "reference_arm_id": checked_ref_arm,
        "tier_count": len(canonical_tiers),
        "total_cluster_count": int(
            contrast_pair_inventory["scheduled_cluster_count"]
        ),
        "ready_cluster_count": int(
            contrast_pair_inventory["ready_cluster_count"]
        ),
        "unready_cluster_count": int(
            contrast_pair_inventory["unready_cluster_count"]
        ),
        "scheduled_contrast_pair_count": int(
            contrast_pair_inventory["scheduled_contrast_pair_count"]
        ),
        "completed_contrast_pair_count": int(
            contrast_pair_inventory["completed_contrast_pair_count"]
        ),
        "pending_contrast_pair_count": int(
            contrast_pair_inventory["pending_contrast_pair_count"]
        ),
        "failed_or_incommensurable_contrast_pair_count": int(
            contrast_pair_inventory[
                "failed_or_incommensurable_contrast_pair_count"
            ]
        ),
        "tiers": canonical_tiers,
        "domain_and_config_sha256": domain_digest,
    }

    if unavail_status is not None:
        payload = {
            **base_meta,
            "available": False,
            "interval_status": unavail_status,
            "unavailable_reason": unavail_reason,
            "point_estimate": None,
            "ci_low": None,
            "ci_high": None,
            "upper_97_5_ci_bound": None,
            "standard_error": None,
            "standard_error_unavailable_reason": unavail_reason,
            "bias_percentile": None,
            "z0_bias": None,
            "acceleration_a": None,
            "alpha_1_adjusted": None,
            "alpha_2_adjusted": None,
            "delete_one_estimates_by_tier": None,
            "delete_one_estimates_flat": None,
            "within_stratum_jackknife_means": None,
            "within_stratum_scaled_cubic_sum": None,
            "within_stratum_scaled_square_sum": None,
            "jackknife_moment_scale_d": None,
            "within_stratum_normalized_cubic_sum": None,
            "within_stratum_normalized_square_sum": None,
            "normalized_cubic_sum_unavailable_reason": unavail_reason,
            "normalized_square_sum_unavailable_reason": unavail_reason,
            "raw_moments_representable_in_float64": None,
            "raw_moments_unavailable_reason": unavail_reason,
            "jackknife_acceleration_unavailable_reason": unavail_reason,
        }
        return _stamp_and_validate_stage4_receipt(
            payload,
            digest_key="bca_receipt_sha256",
            context="tier_stratified_clustered_bca_bootstrap",
        )

    jk = _compute_multi_stratum_jackknife_hl(canonical_tiers)
    point_estimate = float(jk["point_estimate"])
    jk_moment_meta = {
        "delete_one_estimates_by_tier": jk["delete_one_estimates_by_tier"],
        "delete_one_estimates_flat": jk["delete_one_estimates_flat"],
        "within_stratum_jackknife_means": jk["within_stratum_jackknife_means"],
        "within_stratum_scaled_cubic_sum": jk["within_stratum_scaled_cubic_sum"],
        "within_stratum_scaled_square_sum": jk["within_stratum_scaled_square_sum"],
        "jackknife_moment_scale_d": jk["jackknife_moment_scale_d"],
        "within_stratum_normalized_cubic_sum": jk[
            "within_stratum_normalized_cubic_sum"
        ],
        "within_stratum_normalized_square_sum": jk[
            "within_stratum_normalized_square_sum"
        ],
        "normalized_cubic_sum_unavailable_reason": jk[
            "normalized_cubic_sum_unavailable_reason"
        ],
        "normalized_square_sum_unavailable_reason": jk[
            "normalized_square_sum_unavailable_reason"
        ],
        "raw_moments_representable_in_float64": jk[
            "raw_moments_representable_in_float64"
        ],
        "raw_moments_unavailable_reason": jk["raw_moments_unavailable_reason"],
        "jackknife_acceleration_unavailable_reason": jk[
            "jackknife_acceleration_unavailable_reason"
        ],
    }
    if jk["singleton_tiers"]:
        payload = {
            **base_meta,
            "available": False,
            "interval_status": "unavailable_singleton_stratum",
            "unavailable_reason": (
                f"stratum_has_fewer_than_two_clusters: {jk['singleton_tiers']}"
            ),
            "point_estimate": point_estimate,
            "ci_low": None,
            "ci_high": None,
            "upper_97_5_ci_bound": None,
            "standard_error": None,
            "standard_error_unavailable_reason": "singleton_stratum",
            "bias_percentile": None,
            "z0_bias": None,
            "acceleration_a": None,
            "alpha_1_adjusted": None,
            "alpha_2_adjusted": None,
            **jk_moment_meta,
        }
        return _stamp_and_validate_stage4_receipt(
            payload,
            digest_key="bca_receipt_sha256",
            context="tier_stratified_clustered_bca_bootstrap",
        )

    if jk["zero_jackknife_denominator"] or jk["acceleration_a"] is None:
        unavail_jk_status = (
            "unavailable_zero_jackknife_denominator"
            if jk["zero_jackknife_denominator"]
            else "unavailable_nonrepresentable_jackknife_acceleration"
        )
        unavail_jk_reason = (
            "within_stratum_jackknife_variance_denominator_is_zero"
            if jk["zero_jackknife_denominator"]
            else (
                jk["jackknife_acceleration_unavailable_reason"]
                or "jackknife_acceleration_a_underflow_to_zero_in_float64"
            )
        )
        payload = {
            **base_meta,
            "available": False,
            "interval_status": unavail_jk_status,
            "unavailable_reason": unavail_jk_reason,
            "point_estimate": point_estimate,
            "ci_low": None,
            "ci_high": None,
            "upper_97_5_ci_bound": None,
            "standard_error": None,
            "standard_error_unavailable_reason": unavail_jk_reason,
            "bias_percentile": None,
            "z0_bias": None,
            "acceleration_a": None,
            "alpha_1_adjusted": None,
            "alpha_2_adjusted": None,
            **jk_moment_meta,
        }
        return _stamp_and_validate_stage4_receipt(
            payload,
            digest_key="bca_receipt_sha256",
            context="tier_stratified_clustered_bca_bootstrap",
        )

    a_hat = float(jk["acceleration_a"])
    tier_effective_clusters: list[list[list[float]]] = [
        [list(c["effective_values"]) for c in t["clusters"]]
        for t in canonical_tiers
    ]

    if checked_bca_conv == BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1:
        assert validated_precomputed_draws is not None
        theta_hat_b = np.asarray(validated_precomputed_draws, dtype=np.float64)
    else:
        cluster_id_arrays = tuple(
            np.arange(len(stratum), dtype=np.int64)
            for stratum in tier_effective_clusters
        )

        def _stat_fn(*resampled_idx: np.ndarray, axis: int = -1) -> np.ndarray:
            return _evaluate_cluster_id_resamples_hl(
                tier_effective_clusters,
                *resampled_idx,
                axis=axis,
            )

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=scipy_stats.DegenerateDataWarning)
            warnings.simplefilter("ignore", category=RuntimeWarning)
            boot_res = scipy_stats.bootstrap(
                cluster_id_arrays,
                _stat_fn,
                n_resamples=checked_n_resamples,
                paired=False,
                vectorized=True,
                axis=-1,
                confidence_level=U08_BCA_CONFIDENCE_LEVEL_TWO_SIDED,
                alternative="two-sided",
                method="BCa",
                rng=np.random.default_rng(checked_seed),
            )
        theta_hat_b = np.asarray(boot_res.bootstrap_distribution, dtype=np.float64)

    if theta_hat_b.shape != (checked_n_resamples,):
        raise ValueError(
            f"Bootstrap distribution shape mismatch: expected ({checked_n_resamples},), "
            f"got {theta_hat_b.shape}."
        )
    standard_error, se_unavail_reason = _stable_sample_standard_deviation_1d(
        theta_hat_b
    )

    # Half-tie bias percentile per SciPy _percentile_of_score:
    less_count = int(np.count_nonzero(theta_hat_b < point_estimate))
    less_eq_count = int(np.count_nonzero(theta_hat_b <= point_estimate))
    percentile = float(less_count + less_eq_count) / float(2 * checked_n_resamples)

    if percentile <= 0.0 or percentile >= 1.0:
        payload = {
            **base_meta,
            "available": False,
            "interval_status": "unavailable_extreme_bias_proportion",
            "unavailable_reason": "bootstrap_bias_percentile_at_boundary_0_or_1",
            "point_estimate": point_estimate,
            "ci_low": None,
            "ci_high": None,
            "upper_97_5_ci_bound": None,
            "standard_error": standard_error,
            "standard_error_unavailable_reason": se_unavail_reason,
            "bias_percentile": percentile,
            "z0_bias": None,
            "acceleration_a": a_hat,
            "alpha_1_adjusted": None,
            "alpha_2_adjusted": None,
            **jk_moment_meta,
        }
        return _stamp_and_validate_stage4_receipt(
            payload,
            digest_key="bca_receipt_sha256",
            context="tier_stratified_clustered_bca_bootstrap",
        )

    z0_hat = float(ndtri(percentile))
    alpha_tail = (1.0 - U08_BCA_CONFIDENCE_LEVEL_TWO_SIDED) / 2.0
    z_alpha = float(ndtri(alpha_tail))
    z_1alpha = -z_alpha
    num1 = z0_hat + z_alpha
    num2 = z0_hat + z_1alpha
    denom1 = 1.0 - a_hat * num1
    denom2 = 1.0 - a_hat * num2
    if (
        not math.isfinite(z0_hat)
        or denom1 == 0.0
        or denom2 == 0.0
        or not math.isfinite(denom1)
        or not math.isfinite(denom2)
    ):
        payload = {
            **base_meta,
            "available": False,
            "interval_status": "unavailable_nonfinite_adjusted_quantiles",
            "unavailable_reason": (
                "bca_adjusted_quantile_denominators_zero_or_nonfinite"
            ),
            "point_estimate": point_estimate,
            "ci_low": None,
            "ci_high": None,
            "upper_97_5_ci_bound": None,
            "standard_error": standard_error,
            "standard_error_unavailable_reason": se_unavail_reason,
            "bias_percentile": percentile,
            "z0_bias": z0_hat if math.isfinite(z0_hat) else None,
            "acceleration_a": a_hat,
            "alpha_1_adjusted": None,
            "alpha_2_adjusted": None,
            **jk_moment_meta,
        }
        return _stamp_and_validate_stage4_receipt(
            payload,
            digest_key="bca_receipt_sha256",
            context="tier_stratified_clustered_bca_bootstrap",
        )

    alpha_1 = float(ndtr(z0_hat + num1 / denom1))
    alpha_2 = float(ndtr(z0_hat + num2 / denom2))
    if (
        not math.isfinite(alpha_1)
        or not math.isfinite(alpha_2)
        or alpha_1 <= 0.0
        or alpha_1 >= 1.0
        or alpha_2 <= 0.0
        or alpha_2 >= 1.0
        or alpha_1 >= alpha_2
    ):
        payload = {
            **base_meta,
            "available": False,
            "interval_status": "unavailable_nonfinite_adjusted_quantiles",
            "unavailable_reason": (
                "bca_adjusted_quantile_levels_degenerate_or_out_of_bounds"
            ),
            "point_estimate": point_estimate,
            "ci_low": None,
            "ci_high": None,
            "upper_97_5_ci_bound": None,
            "standard_error": standard_error,
            "standard_error_unavailable_reason": se_unavail_reason,
            "bias_percentile": percentile,
            "z0_bias": z0_hat,
            "acceleration_a": a_hat,
            "alpha_1_adjusted": alpha_1 if math.isfinite(alpha_1) else None,
            "alpha_2_adjusted": alpha_2 if math.isfinite(alpha_2) else None,
            **jk_moment_meta,
        }
        return _stamp_and_validate_stage4_receipt(
            payload,
            digest_key="bca_receipt_sha256",
            context="tier_stratified_clustered_bca_bootstrap",
        )

    ci_arr = np.asarray(
        scipy_stats.quantile(
            theta_hat_b,
            np.asarray([alpha_1, alpha_2], dtype=np.float64),
            axis=-1,
        ),
        dtype=np.float64,
    )
    ci_low = float(ci_arr[0])
    ci_high = float(ci_arr[1])
    if not (math.isfinite(ci_low) and math.isfinite(ci_high)):
        payload = {
            **base_meta,
            "available": False,
            "interval_status": "unavailable_nonfinite_adjusted_quantiles",
            "unavailable_reason": "bca_quantile_endpoints_nonfinite",
            "point_estimate": point_estimate,
            "ci_low": None,
            "ci_high": None,
            "upper_97_5_ci_bound": None,
            "standard_error": standard_error,
            "standard_error_unavailable_reason": se_unavail_reason,
            "bias_percentile": percentile,
            "z0_bias": z0_hat,
            "acceleration_a": a_hat,
            "alpha_1_adjusted": alpha_1,
            "alpha_2_adjusted": alpha_2,
            **jk_moment_meta,
        }
        return _stamp_and_validate_stage4_receipt(
            payload,
            digest_key="bca_receipt_sha256",
            context="tier_stratified_clustered_bca_bootstrap",
        )

    if standard_error is None:
        payload = {
            **base_meta,
            "available": False,
            "interval_status": "unavailable_nonrepresentable_standard_error",
            "unavailable_reason": se_unavail_reason,
            "point_estimate": point_estimate,
            "ci_low": None,
            "ci_high": None,
            "upper_97_5_ci_bound": None,
            "standard_error": None,
            "standard_error_unavailable_reason": se_unavail_reason,
            "bias_percentile": percentile,
            "z0_bias": z0_hat,
            "acceleration_a": a_hat,
            "alpha_1_adjusted": alpha_1,
            "alpha_2_adjusted": alpha_2,
            **jk_moment_meta,
        }
        return _stamp_and_validate_stage4_receipt(
            payload,
            digest_key="bca_receipt_sha256",
            context="tier_stratified_clustered_bca_bootstrap",
        )

    payload = {
        **base_meta,
        "available": True,
        "interval_status": "completed_available",
        "unavailable_reason": None,
        "point_estimate": point_estimate,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "upper_97_5_ci_bound": ci_high,
        "standard_error": standard_error,
        "standard_error_unavailable_reason": None,
        "bias_percentile": percentile,
        "z0_bias": z0_hat,
        "acceleration_a": a_hat,
        "alpha_1_adjusted": alpha_1,
        "alpha_2_adjusted": alpha_2,
        **jk_moment_meta,
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="bca_receipt_sha256",
        context="tier_stratified_clustered_bca_bootstrap",
    )


def _validate_natural_cubic_spline_knots_and_convention(
    spline_convention: Any,
    knots_angstrom: Any,
) -> tuple[str, tuple[float, ...], tuple[Fraction, ...]]:
    """Validate explicit synthetic natural cubic spline convention and the 6 approved U08 knots (Task 5216)."""
    if spline_convention is None:
        raise ValueError(
            "spline_convention is required (live spline regression parametrization is "
            "unresolved; specify an explicit synthetic convention in "
            f"{list(SUPPORTED_NATURAL_CUBIC_SPLINE_CONVENTIONS)})."
        )
    checked_conv = validate_non_empty_str(
        spline_convention,
        field_name="spline_convention",
    )
    if checked_conv not in SUPPORTED_NATURAL_CUBIC_SPLINE_CONVENTIONS:
        raise ValueError(
            f"spline_convention must be an explicit supported synthetic convention in "
            f"{list(SUPPORTED_NATURAL_CUBIC_SPLINE_CONVENTIONS)}, got {spline_convention!r}."
        )

    if (
        isinstance(knots_angstrom, (str, bytes, bytearray, Mapping, set, frozenset))
        or not isinstance(knots_angstrom, Sequence)
        or len(knots_angstrom) != len(U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM)
    ):
        raise ValueError(
            f"knots_angstrom must be a 6-knot sequence matching approved U08 knots "
            f"{list(U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM)}, got {knots_angstrom!r}."
        )
    parsed_knots: list[float] = []
    parsed_fracs: list[Fraction] = []
    for idx, raw_k in enumerate(knots_angstrom):
        k_val = float(
            validate_finite_number(
                raw_k,
                field_name=f"knots_angstrom[{idx}]",
                strictly_positive=True,
            )
        )
        parsed_knots.append(k_val)
        parsed_fracs.append(Fraction(str(k_val)))

    for idx in range(len(parsed_knots) - 1):
        if parsed_fracs[idx] >= parsed_fracs[idx + 1]:
            raise ValueError(
                f"knots_angstrom must be strictly increasing, got {parsed_knots!r}."
            )
    expected_fracs = tuple(
        Fraction(str(k)) for k in U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM
    )
    if tuple(parsed_fracs) != expected_fracs:
        raise ValueError(
            f"knots_angstrom must match approved U08 knots "
            f"{list(U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM)} exactly, got {parsed_knots!r}."
        )
    return (
        checked_conv,
        tuple(U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM),
        expected_fracs,
    )


def _solve_natural_cardinal_spline_system_fraction(
    knot_fracs: Sequence[Fraction],
) -> tuple[
    tuple[Fraction, ...],
    tuple[tuple[Fraction, ...], ...],
    tuple[tuple[Fraction, ...], ...],
    tuple[Fraction, ...],
    tuple[Fraction, ...],
]:
    """Solve the exact rational tridiagonal second-derivative system and endpoint slopes for the 6-knot cardinal natural cubic spline basis (Task 5216)."""
    k_count = len(knot_fracs)
    if k_count != 6:
        raise ValueError(f"Expected 6 knots, got {k_count}.")
    h_fracs = tuple(knot_fracs[i + 1] - knot_fracs[i] for i in range(k_count - 1))
    n_int = k_count - 2  # 4 interior knots: indices 1, 2, 3, 4

    diag = [
        Fraction(2) * (h_fracs[j - 1] + h_fracs[j]) for j in range(1, k_count - 1)
    ]
    sub = [
        h_fracs[j - 1] if j > 1 else Fraction(0) for j in range(1, k_count - 1)
    ]
    sup = [
        h_fracs[j] if j < k_count - 2 else Fraction(0)
        for j in range(1, k_count - 1)
    ]

    y_by_basis: list[tuple[Fraction, ...]] = []
    m_by_basis: list[tuple[Fraction, ...]] = []
    left_slopes: list[Fraction] = []
    right_slopes: list[Fraction] = []

    for basis_idx in range(k_count):
        y_vec = tuple(
            Fraction(1 if j == basis_idx else 0) for j in range(k_count)
        )
        rhs = [
            Fraction(6)
            * (
                (y_vec[j + 1] - y_vec[j]) / h_fracs[j]
                - (y_vec[j] - y_vec[j - 1]) / h_fracs[j - 1]
            )
            for j in range(1, k_count - 1)
        ]
        # Exact rational Thomas algorithm:
        c_prime: list[Fraction] = []
        d_prime: list[Fraction] = []
        for r in range(n_int):
            if r == 0:
                denom = diag[0]
                c_prime.append(sup[0] / denom)
                d_prime.append(rhs[0] / denom)
            else:
                denom = diag[r] - sub[r] * c_prime[r - 1]
                c_prime.append(sup[r] / denom if r < n_int - 1 else Fraction(0))
                d_prime.append((rhs[r] - sub[r] * d_prime[r - 1]) / denom)

        m_int = [Fraction(0)] * n_int
        m_int[n_int - 1] = d_prime[n_int - 1]
        for r in range(n_int - 2, -1, -1):
            m_int[r] = d_prime[r] - c_prime[r] * m_int[r + 1]

        m_vec = (Fraction(0), *m_int, Fraction(0))
        for j in range(1, k_count - 1):
            lhs_j = (
                h_fracs[j - 1] * m_vec[j - 1]
                + Fraction(2) * (h_fracs[j - 1] + h_fracs[j]) * m_vec[j]
                + h_fracs[j] * m_vec[j + 1]
            )
            if lhs_j != rhs[j - 1]:
                raise ValueError(
                    f"Internal natural spline tridiagonal conservation failure at "
                    f"basis={basis_idx}, knot={j}."
                )

        s_left = (y_vec[1] - y_vec[0]) / h_fracs[0] - (
            m_vec[1] * h_fracs[0]
        ) / Fraction(6)
        s_right = (y_vec[k_count - 1] - y_vec[k_count - 2]) / h_fracs[
            k_count - 2
        ] + (m_vec[k_count - 2] * h_fracs[k_count - 2]) / Fraction(6)

        y_by_basis.append(y_vec)
        m_by_basis.append(m_vec)
        left_slopes.append(s_left)
        right_slopes.append(s_right)

    return (
        h_fracs,
        tuple(y_by_basis),
        tuple(m_by_basis),
        tuple(left_slopes),
        tuple(right_slopes),
    )


def _evaluate_natural_cardinal_spline_point_fraction(
    x_frac: Fraction,
    *,
    knot_fracs: Sequence[Fraction],
    h_fracs: Sequence[Fraction],
    y_by_basis: Sequence[Sequence[Fraction]],
    m_by_basis: Sequence[Sequence[Fraction]],
    left_slopes: Sequence[Fraction],
    right_slopes: Sequence[Fraction],
) -> tuple[str, list[Fraction], list[Fraction], list[Fraction]]:
    """Evaluate exact rational B_k(x), B_k'(x), and B_k''(x) for k=0..5 at x_frac with explicit linear tails (Task 5216)."""
    k_count = len(knot_fracs)
    t_first = knot_fracs[0]
    t_last = knot_fracs[k_count - 1]

    if x_frac < t_first:
        dx = x_frac - t_first
        vals = [
            y_by_basis[k][0] + left_slopes[k] * dx for k in range(k_count)
        ]
        d1s = [left_slopes[k] for k in range(k_count)]
        d2s = [Fraction(0) for _ in range(k_count)]
        return ("left_linear_tail", vals, d1s, d2s)

    if x_frac > t_last:
        dx = x_frac - t_last
        vals = [
            y_by_basis[k][k_count - 1] + right_slopes[k] * dx
            for k in range(k_count)
        ]
        d1s = [right_slopes[k] for k in range(k_count)]
        d2s = [Fraction(0) for _ in range(k_count)]
        return ("right_linear_tail", vals, d1s, d2s)

    if x_frac == t_first:
        region = "left_boundary_knot"
        seg_idx = 0
    elif x_frac == t_last:
        region = "right_boundary_knot"
        seg_idx = k_count - 2
    else:
        region = "interior_knot" if x_frac in knot_fracs[1:-1] else "interior"
        seg_idx = 0
        for idx in range(k_count - 1):
            if knot_fracs[idx] <= x_frac <= knot_fracs[idx + 1]:
                seg_idx = idx
                break

    h_i = h_fracs[seg_idx]
    u = x_frac - knot_fracs[seg_idx]
    v = knot_fracs[seg_idx + 1] - x_frac
    u2 = u * u
    v2 = v * v
    u3 = u2 * u
    v3 = v2 * v
    six = Fraction(6)
    two = Fraction(2)

    vals = []
    d1s = []
    d2s = []
    for k in range(k_count):
        y_i = y_by_basis[k][seg_idx]
        y_ip1 = y_by_basis[k][seg_idx + 1]
        m_i = m_by_basis[k][seg_idx]
        m_ip1 = m_by_basis[k][seg_idx + 1]

        val_k = (
            (m_i * v3 + m_ip1 * u3) / (six * h_i)
            + (y_i / h_i - (m_i * h_i) / six) * v
            + (y_ip1 / h_i - (m_ip1 * h_i) / six) * u
        )
        d1_k = (
            (-m_i * v2 + m_ip1 * u2) / (two * h_i)
            + (y_ip1 - y_i) / h_i
            - ((m_ip1 - m_i) * h_i) / six
        )
        d2_k = (m_i * v + m_ip1 * u) / h_i
        vals.append(val_k)
        d1s.append(d1_k)
        d2s.append(d2_k)

    return (region, vals, d1s, d2s)


def _compute_synthetic_spline_linear_projection(
    basis_matrix: np.ndarray,
    d_min_values: Sequence[float],
    synthetic_response_values: Any,
    *,
    knot_fracs: Sequence[Fraction],
    h_fracs: Sequence[Fraction],
    y_by_basis: Sequence[Sequence[Fraction]],
    m_by_basis: Sequence[Sequence[Fraction]],
    left_slopes: Sequence[Fraction],
    right_slopes: Sequence[Fraction],
    eval_d_min_values: Sequence[float | int] | None = None,
    max_evaluation_points: int = MAX_SPLINE_EVALUATION_POINTS,
) -> dict[str, Any]:
    """Validate and compute a full-rank synthetic basis projection, rejecting study outcome carriers and rank-deficient design matrices (Task 5216)."""
    checked_max_pts = validate_strict_int(
        max_evaluation_points,
        field_name="max_evaluation_points",
        min_value=1,
        max_value=MAX_SPLINE_EVALUATION_POINTS,
    )
    if isinstance(synthetic_response_values, Mapping):
        assert_no_forged_status_claims(
            synthetic_response_values,
            context="synthetic_response_values",
        )
        raise ValueError(
            "synthetic_response_values must be a 1D sequence of synthetic numeric scalars "
            "(mappings, panel/observation records, and rank or Delta R_free outcome carriers "
            "are forbidden)."
        )
    if (
        isinstance(
            synthetic_response_values,
            (str, bytes, bytearray, set, frozenset),
        )
        or not isinstance(synthetic_response_values, Sequence)
        or len(synthetic_response_values) != len(d_min_values)
    ):
        raise ValueError(
            f"synthetic_response_values must be a sequence of length {len(d_min_values)} "
            "matching d_min_values."
        )
    y_vals: list[float] = []
    for idx, item in enumerate(synthetic_response_values):
        if isinstance(item, Mapping):
            raise ValueError(
                f"synthetic_response_values[{idx}] cannot be a mapping or study outcome record."
            )
        val = float(
            validate_finite_number(
                item,
                field_name=f"synthetic_response_values[{idx}]",
            )
        )
        y_vals.append(0.0 if val == 0.0 else val)

    n_obs, n_basis = int(basis_matrix.shape[0]), int(basis_matrix.shape[1])
    if n_obs < n_basis:
        raise ValueError(
            f"Spline basis design matrix is rank-deficient: sample_size={n_obs} < "
            f"basis_dimension={n_basis}."
        )
    _, singular_vals, _ = np.linalg.svd(basis_matrix, full_matrices=False)
    max_sv = float(singular_vals[0]) if singular_vals.size > 0 else 0.0
    min_sv = float(singular_vals[-1]) if singular_vals.size > 0 else 0.0
    rank = int(np.linalg.matrix_rank(basis_matrix))
    if (
        rank < n_basis
        or not math.isfinite(max_sv)
        or max_sv <= 0.0
        or min_sv <= 1e-11 * max_sv
    ):
        raise ValueError(
            f"Spline basis design matrix B(d_min) is rank-deficient "
            f"(rank={rank} < {n_basis}, min_singular_value={min_sv:.3e}, "
            f"max_singular_value={max_sv:.3e}); refusing rank-deficient spline fit."
        )

    y_arr = np.asarray(y_vals, dtype=np.float64)
    coeffs_arr, _, _, _ = np.linalg.lstsq(basis_matrix, y_arr, rcond=None)
    if not bool(np.all(np.isfinite(coeffs_arr))):
        raise ValueError("Fitted spline basis coefficients are non-finite.")
    fitted_arr = basis_matrix @ coeffs_arr
    residuals_arr = y_arr - fitted_arr
    max_abs_residual = float(np.max(np.abs(residuals_arr)))

    eval_points: list[float] | None = None
    eval_predictions: list[float] | None = None
    if eval_d_min_values is not None:
        if (
            isinstance(
                eval_d_min_values,
                (str, bytes, bytearray, Mapping, set, frozenset),
            )
            or not isinstance(eval_d_min_values, Sequence)
            or len(eval_d_min_values) == 0
        ):
            raise ValueError(
                "eval_d_min_values must be a non-empty sequence of positive d_min values."
            )
        if len(eval_d_min_values) > checked_max_pts:
            raise ValueError(
                f"len(eval_d_min_values)={len(eval_d_min_values)} exceeds "
                f"max_evaluation_points={checked_max_pts}."
            )
        eval_points = []
        eval_basis_rows: list[list[float]] = []
        for idx, raw_x in enumerate(eval_d_min_values):
            x_val = float(
                validate_finite_number(
                    raw_x,
                    field_name=f"eval_d_min_values[{idx}]",
                    strictly_positive=True,
                )
            )
            eval_points.append(x_val)
            _, vals_f, _, _ = _evaluate_natural_cardinal_spline_point_fraction(
                Fraction(str(x_val)),
                knot_fracs=knot_fracs,
                h_fracs=h_fracs,
                y_by_basis=y_by_basis,
                m_by_basis=m_by_basis,
                left_slopes=left_slopes,
                right_slopes=right_slopes,
            )
            eval_basis_rows.append(
                [0.0 if (fv := float(v)) == 0.0 else fv for v in vals_f]
            )
        eval_mat = np.asarray(eval_basis_rows, dtype=np.float64)
        pred_arr = eval_mat @ coeffs_arr
        eval_predictions = [
            0.0 if (pv := float(v)) == 0.0 else pv for v in pred_arr.tolist()
        ]

    return {
        "synthetic_test_projection_only_not_study_outcome_fit": True,
        "design_matrix_rank": rank,
        "min_singular_value": min_sv,
        "max_singular_value": max_sv,
        "condition_number": float(max_sv / min_sv),
        "fitted_basis_coefficients": [
            0.0 if (cv := float(v)) == 0.0 else cv for v in coeffs_arr.tolist()
        ],
        "fitted_values": [
            0.0 if (fv := float(v)) == 0.0 else fv for v in fitted_arr.tolist()
        ],
        "max_abs_fit_residual": 0.0 if max_abs_residual == 0.0 else max_abs_residual,
        "eval_d_min_values": eval_points,
        "eval_predicted_values": eval_predictions,
    }


def natural_cubic_spline_basis(
    d_min_values: Sequence[float | int] | None = None,
    *,
    spline_convention: str | None = None,
    knots_angstrom: Sequence[float | int] = U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM,
    panel: Mapping[str, Any] | None = None,
    synthetic_response_values: Sequence[float | int] | None = None,
    eval_d_min_values: Sequence[float | int] | None = None,
    max_evaluation_points: int = MAX_SPLINE_EVALUATION_POINTS,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Construct the 6-knot natural cubic cardinal spline regression basis at (0.9, 1.5, 1.7, 2.8, 3.0, 3.5) Å with explicit linear tails (Task 5216)."""
    _reject_extra_kwargs(extra_kwargs, context="natural_cubic_spline_basis")
    checked_conv, checked_knots, knot_fracs = (
        _validate_natural_cubic_spline_knots_and_convention(
            spline_convention,
            knots_angstrom,
        )
    )
    checked_max_pts = validate_strict_int(
        max_evaluation_points,
        field_name="max_evaluation_points",
        min_value=1,
        max_value=MAX_SPLINE_EVALUATION_POINTS,
    )

    if panel is not None:
        if d_min_values is not None:
            raise ValueError("Specify either d_min_values or panel, not both.")
        checked_panel = validate_admitted_panel_receipt(panel)
        raw_d_min_seq: Sequence[Any] = [
            t["d_min"] for t in checked_panel["targets"]
        ]
        input_mode = "bound_admitted_panel_targets"
        schedule_id: str | None = str(checked_panel["schedule_id"])
        panel_sha: str | None = str(checked_panel["panel_receipt_sha256"])
    elif d_min_values is not None:
        if isinstance(d_min_values, Mapping):
            assert_no_forged_status_claims(
                d_min_values,
                context="d_min_values",
            )
            raise ValueError(
                "d_min_values must be a non-empty sequence of positive resolution "
                "floats/ints (not a mapping or outcome record)."
            )
        if (
            isinstance(d_min_values, (str, bytes, bytearray, set, frozenset))
            or not isinstance(d_min_values, Sequence)
            or len(d_min_values) == 0
        ):
            raise ValueError(
                "d_min_values must be a non-empty sequence of finite strictly positive "
                "resolution values in Angstrom."
            )
        raw_d_min_seq = d_min_values
        input_mode = "explicit_d_min_sequence"
        schedule_id = None
        panel_sha = None
    else:
        raise ValueError("Provide either d_min_values or panel.")

    if len(raw_d_min_seq) > checked_max_pts:
        raise ValueError(
            f"len(d_min_values)={len(raw_d_min_seq)} exceeds "
            f"max_evaluation_points={checked_max_pts}."
        )

    checked_d_min: list[float] = []
    d_min_fracs: list[Fraction] = []
    for idx, raw_val in enumerate(raw_d_min_seq):
        if isinstance(raw_val, Mapping):
            raise ValueError(
                f"d_min_values[{idx}] must be a finite positive scalar (not a mapping)."
            )
        fval = float(
            validate_finite_number(
                raw_val,
                field_name=f"d_min_values[{idx}]",
                strictly_positive=True,
            )
        )
        checked_d_min.append(fval)
        d_min_fracs.append(Fraction(str(fval)))

    (
        h_fracs,
        y_by_basis,
        m_by_basis,
        left_slopes_frac,
        right_slopes_frac,
    ) = _solve_natural_cardinal_spline_system_fraction(knot_fracs)

    # Cross-check against scipy.interpolate.CubicSpline(knots, I_6, bc_type="natural", extrapolate=False):
    knots_arr = np.asarray(checked_knots, dtype=np.float64)
    scipy_cs = CubicSpline(
        knots_arr,
        np.eye(len(checked_knots), dtype=np.float64),
        axis=0,
        bc_type="natural",
        extrapolate=False,
    )

    point_regions: list[str] = []
    basis_rows: list[list[float]] = []
    d1_rows: list[list[float]] = []
    d2_rows: list[list[float]] = []
    row_sums: list[float] = []
    linear_x_repro: list[float] = []
    max_unity_err = 0.0
    max_linear_err = 0.0

    for x_float, x_frac in zip(checked_d_min, d_min_fracs):
        region, vals_f, d1s_f, d2s_f = (
            _evaluate_natural_cardinal_spline_point_fraction(
                x_frac,
                knot_fracs=knot_fracs,
                h_fracs=h_fracs,
                y_by_basis=y_by_basis,
                m_by_basis=m_by_basis,
                left_slopes=left_slopes_frac,
                right_slopes=right_slopes_frac,
            )
        )
        # Exact rational partition of unity and linear x reproduction invariants:
        sum_val_frac = sum(vals_f, Fraction(0))
        lin_x_frac = sum(
            (knot_fracs[k] * vals_f[k] for k in range(len(knot_fracs))),
            Fraction(0),
        )
        if sum_val_frac != Fraction(1):
            raise ValueError(
                f"Natural spline partition-of-unity failure at x={x_float!r}: "
                f"exact sum={sum_val_frac}."
            )
        if lin_x_frac != x_frac:
            raise ValueError(
                f"Natural spline linear reproduction failure at x={x_float!r}: "
                f"exact B(x) @ knots = {lin_x_frac} != {x_frac}."
            )

        row_v = [0.0 if (fv := float(v)) == 0.0 else fv for v in vals_f]
        row_d1 = [0.0 if (fv := float(v)) == 0.0 else fv for v in d1s_f]
        row_d2 = [0.0 if (fv := float(v)) == 0.0 else fv for v in d2s_f]

        # Verify CubicSpline(..., extrapolate=False) returns NaN on tails and matches interior:
        cs_val = np.asarray(scipy_cs(x_float), dtype=np.float64)
        if region in ("left_linear_tail", "right_linear_tail"):
            if not bool(np.all(np.isnan(cs_val))):
                raise ValueError(
                    f"CubicSpline(extrapolate=False) did not return NaN on tail point {x_float!r}."
                )
        else:
            cs_diff = float(np.max(np.abs(cs_val - np.asarray(row_v, dtype=np.float64))))
            if not math.isfinite(cs_diff) or cs_diff > 1e-12:
                raise ValueError(
                    f"CubicSpline vs exact rational tridiagonal mismatch at x={x_float!r}: "
                    f"max_abs_diff={cs_diff!r}."
                )

        r_sum = float(math.fsum(row_v))
        l_repro = float(
            math.fsum(
                checked_knots[k] * row_v[k] for k in range(len(checked_knots))
            )
        )
        max_unity_err = max(max_unity_err, abs(r_sum - 1.0))
        max_linear_err = max(max_linear_err, abs(l_repro - x_float))

        point_regions.append(region)
        basis_rows.append(row_v)
        d1_rows.append(row_d1)
        d2_rows.append(row_d2)
        row_sums.append(r_sum)
        linear_x_repro.append(l_repro)

    knot_m_rows = [
        [
            0.0 if (mv := float(m_by_basis[k][j])) == 0.0 else mv
            for k in range(len(checked_knots))
        ]
        for j in range(len(checked_knots))
    ]
    left_slopes = [
        0.0 if (sv := float(s)) == 0.0 else sv for s in left_slopes_frac
    ]
    right_slopes = [
        0.0 if (sv := float(s)) == 0.0 else sv for s in right_slopes_frac
    ]

    basis_arr = np.asarray(basis_rows, dtype=np.float64)
    design_rank = int(np.linalg.matrix_rank(basis_arr))

    fit_summary: dict[str, Any] | None = None
    if synthetic_response_values is not None:
        fit_summary = _compute_synthetic_spline_linear_projection(
            basis_arr,
            checked_d_min,
            synthetic_response_values,
            knot_fracs=knot_fracs,
            h_fracs=h_fracs,
            y_by_basis=y_by_basis,
            m_by_basis=m_by_basis,
            left_slopes=left_slopes_frac,
            right_slopes=right_slopes_frac,
            eval_d_min_values=eval_d_min_values,
            max_evaluation_points=checked_max_pts,
        )
    elif eval_d_min_values is not None:
        raise ValueError(
            "eval_d_min_values requires synthetic_response_values to be supplied."
        )

    input_sha256 = canonical_json_sha256(
        {
            "spline_convention": checked_conv,
            "knots_angstrom": list(checked_knots),
            "input_mode": input_mode,
            "panel_receipt_sha256": panel_sha,
            "d_min_values": checked_d_min,
            "synthetic_response_values": (
                None
                if synthetic_response_values is None
                else [float(v) for v in synthetic_response_values]
            ),
            "eval_d_min_values": (
                None
                if fit_summary is None
                else fit_summary["eval_d_min_values"]
            ),
        }
    )

    payload: dict[str, Any] = {
        "schema": STAGE4_NATURAL_CUBIC_SPLINE_RECEIPT_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "spline_convention": checked_conv,
        "predictor": "d_min_angstrom",
        "knots_angstrom": list(checked_knots),
        "knot_count": len(checked_knots),
        "basis_dimension": len(checked_knots),
        "boundary_knots_angstrom": list(
            U08_NATURAL_CUBIC_SPLINE_BOUNDARY_KNOTS_ANGSTROM
        ),
        "interior_knots_angstrom": list(
            U08_NATURAL_CUBIC_SPLINE_INTERIOR_KNOTS_ANGSTROM
        ),
        "faq_derived_knot_angstrom": 1.7,
        "natural_boundary_second_derivative_zero": True,
        "explicit_linear_tail_continuation": True,
        "scipy_cubic_spline_extrapolate_false_verified": True,
        "interpolates_study_outcomes": False,
        "live_spline_model_selected": False,
        "live_inference_authorized": False,
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        "input_mode": input_mode,
        "schedule_id": schedule_id,
        "panel_receipt_sha256": panel_sha,
        "sample_size": len(checked_d_min),
        "d_min_values": checked_d_min,
        "point_regions": point_regions,
        "basis_matrix": basis_rows,
        "first_derivative_matrix": d1_rows,
        "second_derivative_matrix": d2_rows,
        "knot_second_derivative_matrix": knot_m_rows,
        "left_boundary_first_derivatives": left_slopes,
        "right_boundary_first_derivatives": right_slopes,
        "partition_of_unity_row_sums": row_sums,
        "linear_knot_projection_values": linear_x_repro,
        "max_abs_partition_of_unity_error": max_unity_err,
        "max_abs_linear_identity_error": max_linear_err,
        "design_matrix_rank": design_rank,
        "design_matrix_full_column_rank": bool(
            design_rank == len(checked_knots)
        ),
        "synthetic_linear_projection": fit_summary,
        "input_sha256": input_sha256,
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="spline_receipt_sha256",
        context="natural_cubic_spline_basis",
    )


def fit_synthetic_natural_cubic_spline_basis_projection(
    d_min_values: Sequence[float | int],
    synthetic_response_values: Sequence[float | int],
    *,
    spline_convention: str | None = None,
    knots_angstrom: Sequence[float | int] = U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM,
    eval_d_min_values: Sequence[float | int] | None = None,
    max_evaluation_points: int = MAX_SPLINE_EVALUATION_POINTS,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Fit a full-rank synthetic response vector onto the 6-knot natural cubic spline basis, rejecting rank-deficient designs and study outcome carriers (Task 5216)."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="fit_synthetic_natural_cubic_spline_basis_projection",
    )
    checked_max_pts = validate_strict_int(
        max_evaluation_points,
        field_name="max_evaluation_points",
        min_value=1,
        max_value=MAX_SPLINE_EVALUATION_POINTS,
    )
    basis_receipt = natural_cubic_spline_basis(
        d_min_values,
        spline_convention=spline_convention,
        knots_angstrom=knots_angstrom,
        synthetic_response_values=synthetic_response_values,
        eval_d_min_values=eval_d_min_values,
        max_evaluation_points=checked_max_pts,
    )
    proj = basis_receipt["synthetic_linear_projection"]
    assert isinstance(proj, dict)
    payload: dict[str, Any] = {
        "schema": STAGE4_NATURAL_CUBIC_SPLINE_PROJECTION_RECEIPT_SCHEMA,
        "contract_version": STAGE4_STATS_CONTRACT_VERSION,
        "spline_convention": basis_receipt["spline_convention"],
        "knots_angstrom": basis_receipt["knots_angstrom"],
        "basis_receipt_sha256": basis_receipt["spline_receipt_sha256"],
        "interpolates_study_outcomes": False,
        "live_spline_model_selected": False,
        "live_inference_authorized": False,
        "synthetic": True,
        "synthetic_origin": OWNED_SYNTHETIC_ORIGIN,
        **proj,
    }
    return _stamp_and_validate_stage4_receipt(
        payload,
        digest_key="spline_projection_receipt_sha256",
        context="fit_synthetic_natural_cubic_spline_basis_projection",
    )


__all__ = [
    "ALLOWED_STUDY_TRACK_IDS",
    "ANALYSIS_GATE_A_COMPUTATIONAL",
    "ANALYSIS_GATE_B_STAGED_HUMAN",
    "ANALYSIS_GATE_SYNTHETIC_ALL6_TOY",
    "ARM2_SCHEDULE_STATUSES",
    "ARM2_SCHEDULE_STATUS_STAGED_ABSENT",
    "ARM2_SCHEDULE_STATUS_WITH_HUMAN",
    "ARM3A_AUTODETECT_MISMATCH_STATUS_CODE",
    "ARM3A_COMPARATIVE_DERIVATIVE_SOURCE_ROLE",
    "BCA_CLUSTER_REPEAT_CONVENTION_KEEP_ALL_SESSION_ROWS",
    "BCA_CLUSTER_REPEAT_CONVENTION_WITHIN_CLUSTER_MEAN",
    "BCA_JACKKNIFE_MOMENT_NORMALIZATION_CONVENTION",
    "BCA_METHOD_FIXED_DRAW_ARITHMETIC_ORACLE_V1",
    "BCA_METHOD_TIER_STRATIFIED_CLUSTERED_SCIPY_V1",
    "BCA_MISSING_OUTCOME_CONVENTION_REQUIRE_ALL_COMPLETED",
    "BCA_STANDARD_ERROR_NORMALIZATION_CONVENTION",
    "BCA_WALSH_PAIR_CEILING_TEMPORARY_OVERHEAD_NOTE",
    "CANONICAL_ARM_IDS",
    "CANONICAL_TIER_IDS",
    "COMPARATIVE_DERIVATIVE_SOURCE_ROLE",
    "COMPLETED_STATUS_CODE",
    "COMPUTATIONAL_ARM_IDS",
    "FORBIDDEN_COMPARATIVE_CONTROL_ROLES",
    "FRIEDMAN_METHOD_TIE_CORRECTED_CHI2",
    "GATE_A_PRIMARY_CONTRASTS",
    "GATE_A_RANK_ARM_IDS",
    "GATE_B_RANK_ARM_IDS",
    "GATE_B_STAGED_HUMAN_CONTRASTS",
    "HODGES_LEHMANN_WALSH_CONVENTION",
    "HOLM_DECISION_COMPARISON_RULE",
    "HOLM_HYPOTHESIS_SIDE_ONE_SIDED_NI",
    "HOLM_HYPOTHESIS_SIDE_TWO_SIDED",
    "HOLM_MEMBER_ID_NAMESPACE_POLICY",
    "HOLM_RESERVED_GOVERNANCE_MEMBER_IDS",
    "HOLM_RESERVED_GOVERNANCE_MEMBER_ID_CATEGORIES",
    "HOLM_STEP_DOWN_CONVENTION",
    "HUMAN_ARM_IDS",
    "IMPLEMENTED_NUMERICAL_INFERENTIAL_KERNELS",
    "MAX_BCA_WALSH_PAIR_FLOATS_PER_CHUNK",
    "MAX_BCA_WALSH_SAMPLE_SIZE_DEFAULT_CHUNK",
    "MAX_SPLINE_EVALUATION_POINTS",
    "MAX_WALSH_PAIR_SAMPLE_SIZE",
    "MAX_WILCOXON_EXACT_SAMPLE_SIZE",
    "NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1",
    "NUMERICAL_INFERENTIAL_KERNEL_SUITE_STATUS",
    "NUMERICAL_PAIRED_DELTA_R_FREE_DOMAIN",
    "NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN",
    "ORDINAL_RANK_DOMAIN",
    "OWNED_SYNTHETIC_ORIGIN",
    "PENDING_HUMAN_SESSION_DISPOSITION",
    "PENDING_NUMERICAL_INFERENTIAL_KERNELS",
    "REGISTRATION_STATUS",
    "RESULT_FREE_RECEIPT_FIELDS",
    "SCHEDULED_ACTIVE_DISPOSITION",
    "SCHEDULE_DISPOSITIONS",
    "SECONDARY_ARM3A_CONTRASTS",
    "STAGE4_ADMITTED_PANEL_SCHEMA",
    "STAGE4_BCA_JACKKNIFE_RECEIPT_SCHEMA",
    "STAGE4_BCA_RECEIPT_SCHEMA",
    "STAGE4_BLOCK_IDENTITY_SCHEMA",
    "STAGE4_COMPLETION_LEDGER_SCHEMA",
    "STAGE4_FRIEDMAN_RECEIPT_SCHEMA",
    "STAGE4_HODGES_LEHMANN_RECEIPT_SCHEMA",
    "STAGE4_HOLM_BONFERRONI_RECEIPT_SCHEMA",
    "STAGE4_NATURAL_CUBIC_SPLINE_PROJECTION_RECEIPT_SCHEMA",
    "STAGE4_NATURAL_CUBIC_SPLINE_RECEIPT_SCHEMA",
    "STAGE4_OBSERVATIONS_ENVELOPE_SCHEMA",
    "STAGE4_ORDINAL_RANK_RECEIPT_SCHEMA",
    "STAGE4_SCHEDULE_SCHEMA",
    "STAGE4_SLICE",
    "STAGE4_STATS_CONTRACT_SCHEMA",
    "STAGE4_STATS_CONTRACT_VERSION",
    "STAGE4_STATUS",
    "STAGE4_WILCOXON_RECEIPT_SCHEMA",
    "SUPPORTED_ANALYSIS_GATES",
    "SUPPORTED_BCA_CLUSTER_REPEAT_CONVENTIONS",
    "SUPPORTED_BCA_METHOD_CONVENTIONS",
    "SUPPORTED_BCA_MISSING_OUTCOME_CONVENTIONS",
    "SUPPORTED_FRIEDMAN_METHOD_CONVENTIONS",
    "SUPPORTED_HODGES_LEHMANN_NUMERICAL_DOMAINS",
    "SUPPORTED_HOLM_ALPHAS",
    "SUPPORTED_HOLM_HYPOTHESIS_SIDES",
    "SUPPORTED_NATURAL_CUBIC_SPLINE_CONVENTIONS",
    "SUPPORTED_SYNTHETIC_TIE_GROUP_POLICIES",
    "SUPPORTED_WILCOXON_METHOD_CONVENTIONS",
    "TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN",
    "TIE_GROUP_POLICY_SINGLE_LINKAGE_CHAIN",
    "U03_CLEAN_NULL_UPPER_97_5_CI_MAX",
    "U03_EQUIVALENCE_BOUNDS",
    "U03_NON_INFERIORITY_MARGIN",
    "U03_SUPERIORITY_POINT_ESTIMATE_MAX",
    "U03_SUPERIORITY_UPPER_97_5_CI_EXCLUSIVE_MAX",
    "U08_ALPHA_ONE_SIDED_NI",
    "U08_ALPHA_TWO_SIDED",
    "U08_BCA_BOOTSTRAP_RESAMPLES",
    "U08_BCA_CONFIDENCE_LEVEL_TWO_SIDED",
    "U08_FAILURE_STATUS_CODES",
    "U08_NATURAL_CUBIC_SPLINE_BOUNDARY_KNOTS_ANGSTROM",
    "U08_NATURAL_CUBIC_SPLINE_INTERIOR_KNOTS_ANGSTROM",
    "U08_NATURAL_CUBIC_SPLINE_KNOTS_ANGSTROM",
    "U08_RANK_TIE_TOLERANCE_DELTA_R_FREE",
    "U08_STATUS_CODES",
    "U08_WORST_RANK_FORMULA",
    "UNRESOLVED_LIVE_STUDY_CONVENTIONS",
    "UNRESOLVED_LIVE_STUDY_CONVENTION_SPECS",
    "WALSH_MAX_SAFE_ABS_INPUT",
    "WILCOXON_METHOD_ZSPLIT_EXACT_DP",
    "adapt_comparative_arm3a_source_role",
    "build_owned_synthetic_scheduled_cells",
    "build_owned_synthetic_target_catalog",
    "canonical_json_bytes",
    "canonical_json_sha256",
    "completion_ledger",
    "fit_synthetic_natural_cubic_spline_basis_projection",
    "friedman_full_denominator",
    "hodges_lehmann_pseudomedian",
    "holm_bonferroni_adjustment",
    "natural_cubic_spline_basis",
    "rank_scheduled_arms",
    "stats_contract",
    "tier_stratified_bca_jackknife_acceleration",
    "tier_stratified_clustered_bca_bootstrap",
    "validate_admitted_panel_receipt",
    "validate_completion_ledger_receipt",
    "validate_ordinal_rank_receipt",
    "validate_scheduled_panel",
    "wilcoxon_signed_rank_full_denominator",
]
