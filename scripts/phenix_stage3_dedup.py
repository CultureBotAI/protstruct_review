#!/usr/bin/env python3
"""Result-free Stage 3 sequence/fold deduplication inventory-binding and comparison-plan contracts (U02).

Scope and epistemic boundary:
- Registration status remains ``selected_decisions_recorded`` (never ``frozen_result_free``).
- Every receipt produced by this module stamps:
  ``held_out_enrolled: False``,
  ``frozen_result_free: False``,
  ``execution_authorized: False``,
  ``outcomes_included: False``,
  ``sequence_fold_dedup_verified: False``,
  ``selected_identifier: None``.
- This module implements:
  1. The result-free **inventory-binding** layer (:func:`bind_dedup_inventory`),
  2. The result-free **comparison-plan** layer (:func:`plan_dedup_comparisons` and
     :func:`verify_dedup_comparison_plan`),
  3. The bounded **MMseqs2 sequence-screen TSV evidence parser and verifier**
     (:func:`parse_mmseqs2_tsv_bytes`, :func:`evaluate_mmseqs2_sequence_screen`,
     and :func:`verify_mmseqs2_sequence_screen_receipt`),
  4. The bounded **US-align dual-normalization raw-output parser and single-comparison
     receipt verifier** (:func:`compute_usalign_tm_pair_blocks_disjointness`,
     :func:`parse_usalign_raw_output_bytes`,
     :func:`evaluate_usalign_structural_comparison`, and
     :func:`verify_usalign_comparison_receipt`), and
  5. The result-free **dedup lineage aggregate evaluator and verifier**
     (:func:`evaluate_dedup_lineage` and :func:`verify_dedup_lineage_receipt`),
     which rebuilds the comparison plan from raw inventory bytes, re-parses and
     re-evaluates every MMseqs2 invocation and US-align structural comparison from
     raw screen evidence without trusting child booleans, counts, or self-hashes,
     enforces exact canonical planned == observed coverage across all 23 Stage 2
     development exclusions and in-cohort pairs, all three MMseqs2 mode/direction
     slots (``primary_bidirectional``/``bidirectional``,
     ``domain_coverage_guard``/``left_to_right``, and
     ``domain_coverage_guard``/``right_to_left``), and both ``chain_chain`` and
     ``domain_domain`` US-align structural levels, and keeps ``contract_valid``,
     ``comparison_evidence_complete``, ``source_inventory_complete`` (``False``),
     ``screen_result`` (``"blocked_by_sequence_or_structural_similarity"`` or
     ``"unevaluable_pending_source_completeness_and_execution_verification"``),
     ``execution_verified`` (``False``), and ``native_format_verified`` (``False``)
     strictly distinct and derived.
  It does NOT execute native tools or assert aggregate cohort disjointness.
- Native ``MMseqs2`` and ``US-align`` output-layout witness status: an
  ignored-inclusive search of ``ref/``, ``data/``, and ``scripts/`` across ``main``
  and the active worktree (excluding virtualenv/cache) found no committed native
  ``MMseqs2`` or ``US-align`` output-layout producer witness
  (``scripts/bench_t01_superposition.py`` invokes ``TMalign`` with single-side
  ``Chain_2``-only regex parsing and is not reused). Accordingly,
  ``native_format_verified``, ``producer_format_verified``, and
  ``execution_verified`` remain ``False`` and ``native_output_witness_status`` is
  recorded as ``"unresolved_no_committed_native_mmseqs2_output_witness"`` or
  ``"unresolved_no_committed_native_usalign_output_witness"``. Synthetic layout
  tests validate the parser contracts only and do not verify real tool execution.
  Matching raw ``US-align`` length labels to declared chain ``sequence_length`` or
  ``domain_residue_count`` is recorded as
  ``"matched_to_source_attested_inventory_declaration_not_extracted_from_coordinates"``
  with ``independent_coordinate_length_extracted = False``. Normalized JSON scores
  paired with a raw hash remain ``"source_attested_normalization"`` until actual raw
  parsing matches both TM-score values and their ``Chain_1`` (query) and ``Chain_2``
  (target) normalization associations
  (``normalization_verification_status = "raw_output_dual_normalization_verified"``).
- Completeness-affecting ``MMseqs2`` search settings (sensitivity ``-s``, E-value
  threshold ``-e``, hit limit ``--max-seqs``, alignment/prefilter modes) are not
  locked in ``U02``; this module never invents user choices for them and keeps
  ``mmseqs2_search_settings_status = "unresolved_pending_freeze"`` and
  ``search_completeness_verified = False``.
- Supplied parent-model chain/domain inventories are explicitly labeled
  ``source_attested`` or ``unassessed`` (never ``verified`` or ``complete``),
  preserving a hard distinction between caller-supplied inventory declarations and
  verified complete parent-model extraction. Entirely omitted parent-model chains
  cannot be detected from an inventory declaration alone; therefore
  ``parent_model_coverage_verified`` and ``inventory_completeness_verified`` remain
  ``False`` and ``unassessed`` / ``source_attested`` coverage attestations are
  strictly preserved.
- Missing or unresolved domain decomposition and development-reference bindings
  (including the 5 coordinate-model retained subjects for ``1SAR`` and the 22
  ``source_attested`` Round-2 negative controls) remain explicit in
  ``unresolved_bindings``; this module never silently chooses a ``1SAR`` model or
  invents domain boundaries or cross-level ``chain_domain`` comparisons.
- Because the accession-owned inventory schema
  (``phenix_stage3_dedup_inventory_input_v1``) keys ``polymer_chains`` and
  ``structural_domains`` by ``<accession>:<chain_id>`` without a per-model owner,
  ``explicit_bound`` ``1SAR`` reference bindings support at most one bound
  coordinate subject role at a time (each of the 5 coordinate-model ``1SAR`` roles
  remains individually representable with its matching authoritative SHA-256);
  supplying multiple bound ``1SAR`` roles or coordinate hashes is rejected as
  unsupported per-model ownership rather than collapsing multiple models onto one
  ``1SAR:<chain_id>`` inventory.
- Structural coordinate chain identifiers (``chain_id``) and derived
  ``structural_chain_id`` / ``domain_id`` values preserve exact case sensitivity
  (matching PDB/mmCIF and Gemmi coordinate chain semantics where ``A`` and ``a``
  are distinct chains), while exact duplicate chain/domain identifiers and
  case-aliased candidate ``target_id`` / PDB accession collisions are rejected.
- Polymer chains carry an ordered ``residue_position_map`` of length
  ``sequence_length`` mapping each 1-based sequence position (``seq_position``,
  derived strictly from ``residue_position_map`` list order rather than sorting
  author numbers) to a unique structural residue identity
  ``(auth_seq_id, insertion_code)`` where ``auth_seq_id`` is a signed integer
  (supporting offset, negative, or gapped numbering) and ``insertion_code`` is
  either ``""`` (blank) or a single case-sensitive ASCII alphanumeric character
  ``[A-Za-z0-9]``, together with an injective colon-delimited ``residue_id``
  string ``f"{auth_seq_id}:{insertion_code}"`` (with an empty suffix after ``:``
  when ``insertion_code == ""``, keeping e.g. ``(1, "2") -> "1:2"`` and
  ``(12, "") -> "12:"`` or ``(-1, "2") -> "-1:2"`` and ``(-12, "") -> "-12:"``
  unambiguous across chain maps, domain ``mapped_residues``, and range
  ``start_residue`` / ``end_residue`` endpoints). Domain ``residue_ranges`` use
  explicit 1-based ``start_seq_position`` / ``end_seq_position`` keys to select
  mapped chain residues, deriving ``domain_residue_count`` and ``mapped_residues``
  from the selected ``residue_position_map`` members while rejecting legacy
  ``start_resseq`` / ``end_resseq`` keys. The mapping remains ``source_attested``
  (``residue_position_map_verified: False``), never claimed extracted or
  verified against parent coordinates.
- Identifier admission namespace reservation (:data:`RESERVED_DEDUP_STATUS_AND_SELECTION_KEYS`):
  because candidate ``target_id`` values and MMseqs2 ``invocation_id`` values become
  keys in generated receipt mappings
  (``coverage_and_verification_scope.candidate_parent_model_coverage_by_target`` and
  ``search_settings_provenance.observed_completeness_affecting_flags_by_invocation``),
  the exact Stage 3 result-free status/selection key namespace and local dedup
  readiness flag namespace (:data:`RESERVED_DEDUP_STATUS_AND_SELECTION_KEYS`) is
  reserved and rejected at ``target_id`` and ``invocation_id`` admission so every
  admitted producer receipt replays cleanly through strict recursive status guards
  without renaming caller identities or loosening recursive status enforcement.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import copy
from decimal import Decimal, InvalidOperation
import math
from pathlib import Path
import re
import sys
from typing import Any

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from phenix_stage3_contracts import (  # noqa: E402
    COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
    COMMITTED_DEV_EXCLUSIONS_RELPATH,
    COMMITTED_DEV_EXCLUSIONS_SCHEMA,
    REGISTRATION_STATUS,
    REPO_ROOT,
    _RESERVED_FALSE_STATUS_FLAGS,
    _RESERVED_NULL_SELECTION_KEYS,
    assert_no_forged_status_claims,
    canonical_json_bytes,
    canonical_json_sha256,
    parse_strict_json_bytes,
    sha256_bytes,
    stamp_result_free_receipt,
    validate_non_empty_str,
    validate_pdb_accession,
    validate_sha256,
    validate_strict_bool,
    validate_strict_int,
    verify_optional_expected_sha256,
)
from phenix_stage3_intake import (  # noqa: E402
    ONESAR_ACCESSION,
    ONESAR_EXPECTED_COUNT,
    ROUND2_EXPECTED_COUNT,
    TIER_IDS,
    TOTAL_EXCLUDED_ACCESSIONS,
    load_development_exclusions,
    reject_supplemental_control,
    reject_supplemental_digest,
)

DEDUP_INVENTORY_INPUT_SCHEMA = "phenix_stage3_dedup_inventory_input_v1"
DEDUP_INVENTORY_RECEIPT_SCHEMA = "phenix_stage3_dedup_inventory_binding_v1"
DEDUP_PAIR_PLAN_SCHEMA = "phenix_stage3_dedup_pair_plan_v1"
DEDUP_COMPARISON_PLAN_SCHEMA = DEDUP_PAIR_PLAN_SCHEMA

DEDUP_PAIR_PLAN_STAGE3_STATUS = (
    "dedup_pair_plan_derived_from_source_attested_inventory_not_screened_not_enrolled"
)
DEDUP_COMPARISON_PLAN_STATUS = "comparison_plan_derived_not_executed"

MMSEQS2_EVIDENCE_BUNDLE_SCHEMA = "phenix_stage3_mmseqs2_evidence_bundle_v1"
MMSEQS2_SCREEN_RECEIPT_SCHEMA = "phenix_stage3_mmseqs2_screen_receipt_v1"
MMSEQS2_TSV_FORMAT_CONTRACT = (
    "mmseqs2_convertalis_tsv_query_target_fident_qcov_tcov_fractional_v1"
)
MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC = "query,target,fident,qcov,tcov"
MMSEQS2_REQUIRED_VALUE_SCALE = "fractional_0_to_1"
MMSEQS2_NATIVE_OUTPUT_WITNESS_STATUS = (
    "unresolved_no_committed_native_mmseqs2_output_witness"
)
MMSEQS2_PARSER_STAGE3_STATUS = (
    "mmseqs2_sequence_screen_evidence_parsed_from_declared_tsv_not_execution_verified_not_enrolled"
)
MMSEQS2_PARSER_STATUS = (
    "mmseqs2_tsv_evidence_parsed_not_execution_verified"
)
MMSEQS2_EMPTY_DOMAIN_STAGE3_STATUS = (
    "mmseqs2_sequence_screen_not_applicable_empty_eligible_sequence_domain_not_enrolled"
)
MMSEQS2_EMPTY_DOMAIN_PARSER_STATUS = (
    "not_applicable_empty_eligible_sequence_domain_no_tsv_invocations"
)
MMSEQS2_EMPTY_DOMAIN_COVERAGE_STATUS = (
    "not_applicable_zero_eligible_sequence_comparisons_planned"
)
MMSEQS2_EMPTY_DOMAIN_OVERALL_STATUS = (
    "not_applicable_zero_eligible_sequence_comparisons_requires_usalign"
)
MMSEQS2_SEARCH_SETTINGS_STATUS = "unresolved_pending_freeze"

USALIGN_COMPARISON_EVIDENCE_SCHEMA = (
    "phenix_stage3_usalign_comparison_evidence_v1"
)
USALIGN_COMPARISON_RECEIPT_SCHEMA = (
    "phenix_stage3_usalign_comparison_receipt_v1"
)
USALIGN_RAW_OUTPUT_CONTRACT = "usalign_pairwise_dual_tm_text_v1"
USALIGN_NATIVE_OUTPUT_WITNESS_STATUS = (
    "unresolved_no_committed_native_usalign_output_witness"
)
USALIGN_PARSER_STAGE3_STATUS = (
    "usalign_structural_comparison_parsed_from_declared_raw_output_not_execution_verified_not_enrolled"
)
USALIGN_PARSER_STATUS = (
    "usalign_dual_normalization_raw_output_parsed_not_execution_verified"
)
USALIGN_LENGTH_LABEL_VERIFICATION_SCOPE = (
    "matched_to_source_attested_inventory_declaration_not_extracted_from_coordinates"
)
ALLOWED_USALIGN_NORMALIZATION_STATUSES: frozenset[str] = frozenset(
    {
        "source_attested_normalization",
        "raw_output_dual_normalization_verified",
    }
)

DEDUP_LINEAGE_EVIDENCE_SCHEMA = "phenix_stage3_dedup_lineage_evidence_v1"
DEDUP_LINEAGE_RECEIPT_SCHEMA = "phenix_stage3_dedup_lineage_receipt_v1"
DEDUP_LINEAGE_SCHEMA = DEDUP_LINEAGE_RECEIPT_SCHEMA
DEDUP_LINEAGE_STAGE3_STATUS = (
    "dedup_lineage_evaluated_from_declared_raw_evidence_not_execution_verified_not_source_complete_not_enrolled"
)
DEDUP_LINEAGE_STATUS = (
    "dedup_lineage_contract_evaluated_not_execution_verified"
)
ALLOWED_DEDUP_LINEAGE_SCREEN_RESULTS: frozenset[str] = frozenset(
    {
        "blocked_by_sequence_or_structural_similarity",
        "unevaluable_pending_source_completeness_and_execution_verification",
    }
)

# Explicit engineering parser bounds (input-validation limits, NOT scientific thresholds)
MAX_MMSEQS2_INVOCATIONS = 64
MAX_MMSEQS2_TSV_RAW_BYTES = 16 * 1024 * 1024
MAX_MMSEQS2_TSV_ROWS = 250_000
MAX_MMSEQS2_TSV_LINE_CHARS = 1_024
MAX_MMSEQS2_TSV_FIELD_CHARS = 256

MAX_USALIGN_RAW_OUTPUT_BYTES = 256 * 1024
MAX_USALIGN_RAW_OUTPUT_LINES = 512
MAX_USALIGN_RAW_LINE_CHARS = 512
MAX_USALIGN_FIELD_CHARS = 256
MAX_USALIGN_ARGV_TOKENS = 32
MAX_USALIGN_ARGV_TOKEN_CHARS = 256
MAX_DEDUP_SUBJECT_ID_CHARS = MAX_USALIGN_FIELD_CHARS

MIN_SEQUENCE_CHAIN_LENGTH = 25

MAX_PLAN_CANDIDATE_TARGETS = 48
EXPECTED_PLAN_DEVELOPMENT_EXCLUSIONS = TOTAL_EXCLUDED_ACCESSIONS
MAX_PLAN_CHAINS_PER_OWNER = 32
MAX_PLAN_DOMAINS_PER_OWNER = 64
MAX_TARGET_TO_DEV_ACCESSION_PAIRS = (
    MAX_PLAN_CANDIDATE_TARGETS * EXPECTED_PLAN_DEVELOPMENT_EXCLUSIONS
)
MAX_IN_COHORT_ACCESSION_PAIRS = (
    MAX_PLAN_CANDIDATE_TARGETS * (MAX_PLAN_CANDIDATE_TARGETS - 1)
) // 2
MAX_MMSEQS2_SEQUENCE_COMPARISONS = 150_000
MAX_USALIGN_CHAIN_CHAIN_COMPARISONS = 100_000
MAX_USALIGN_DOMAIN_DOMAIN_COMPARISONS = 200_000
MAX_TOTAL_COMPARISON_PRODUCTS = 450_000

ALLOWED_PAIR_SCOPES: frozenset[str] = frozenset(
    {"target_to_development", "in_cohort"}
)
ALLOWED_MMSEQS2_SCREEN_MODES: tuple[str, ...] = (
    "primary_bidirectional",
    "domain_coverage_guard",
)
ALLOWED_MMSEQS2_DIRECTIONS_BY_SCREEN: dict[str, tuple[str, ...]] = {
    "primary_bidirectional": ("bidirectional",),
    "domain_coverage_guard": ("left_to_right", "right_to_left"),
}
ALLOWED_STRUCTURAL_COMPARISON_LEVELS: tuple[str, ...] = (
    "chain_chain",
    "domain_domain",
)

STEP1_USER_SELECTIONS_RELPATH = (
    "ref/research/phenix_step1_user_selections_2026-11-15.md"
)
STEP1_USER_SELECTIONS_SHA256 = (
    "14bbb0c9dc1883c2404f40193e135a4aaa974d8ab605fe95bb78d44c6a704a7b"
)

DEDUP_SOURCE_PINS: dict[str, Any] = {
    "approved_policy_selections": {
        "path": STEP1_USER_SELECTIONS_RELPATH,
        "section": "U02",
        "sha256": STEP1_USER_SELECTIONS_SHA256,
    },
    "committed_dev_exclusions": {
        "path": COMMITTED_DEV_EXCLUSIONS_RELPATH,
        "schema": COMMITTED_DEV_EXCLUSIONS_SCHEMA,
        "manifest_sha256": COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
    },
}

U02_POLICY_PARAMETERS: dict[str, Any] = {
    "mmseqs2_sequence_screen": {
        "max_allowed_seq_id_exclusive": 0.30,
        "min_polymer_chain_length": MIN_SEQUENCE_CHAIN_LENGTH,
        "primary_bidirectional_mode": {
            "min_seq_id": 0.30,
            "coverage": 0.80,
            "cov_mode": 0,
            "cli_flags": "--min-seq-id 0.30 -c 0.80 --cov-mode 0",
        },
        "domain_coverage_guard_mode": {
            "min_seq_id": 0.30,
            "coverage": 0.50,
            "cov_mode": 1,
            "cli_flags": "--min-seq-id 0.30 -c 0.50 --cov-mode 1",
        },
    },
    "usalign_structural_screen": {
        "max_allowed_tm_score_exclusive": 0.50,
        "comparison_levels": ["chain_chain", "domain_domain"],
    },
}

ALLOWED_COVERAGE_ATTESTATIONS: frozenset[str] = frozenset(
    {"source_attested", "unassessed"}
)
ALLOWED_BINDING_POLICY_STATUSES: frozenset[str] = frozenset(
    {"explicit_bound", "unresolved_pending_freeze"}
)
ALLOWED_ROUND2_COORDINATE_ROLES: frozenset[str] = frozenset(
    {"model", "deposited_structural_mmcif_not_ligand_restraint_cif"}
)
ALLOWED_ONESAR_COORDINATE_SUBJECT_ROLES: tuple[str, ...] = (
    "principal_starting_model",
    "packaged_round4_refinement_output",
    "retained_round5_intermediate_coordinate_model",
    "retained_round6_intermediate_coordinate_model",
    "deposited_reference_only",
)

_FORBIDDEN_DEDUP_READINESS_FLAGS: tuple[str, ...] = (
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
    "scores_parsed",
    "mmseqs2_scores_parsed",
    "usalign_scores_parsed",
    "lineage_verified",
    "dedup_lineage_verified",
    "all_pairs_passed",
    "omitted_parent_chains_detectable_from_inventory_only",
    "execution_verified",
    "native_format_verified",
    "producer_format_verified",
    "independent_coordinate_length_extracted",
    "search_completeness_verified",
    "source_inventory_complete",
)

RESERVED_DEDUP_STATUS_AND_SELECTION_KEYS: frozenset[str] = frozenset(
    {
        *_RESERVED_FALSE_STATUS_FLAGS,
        *_RESERVED_NULL_SELECTION_KEYS,
        "registration_status",
        *_FORBIDDEN_DEDUP_READINESS_FLAGS,
    }
)


def _validate_non_reserved_dedup_identifier(
    value: Any,
    *,
    field_name: str,
) -> str:
    """Validate a non-empty identifier and reject reserved Stage 3 status/readiness key names.

    Candidate ``target_id`` values and MMseqs2 ``invocation_id`` values become mapping
    keys in generated receipt dictionaries
    (``coverage_and_verification_scope.candidate_parent_model_coverage_by_target`` and
    ``search_settings_provenance.observed_completeness_affecting_flags_by_invocation``).
    Reserving :data:`RESERVED_DEDUP_STATUS_AND_SELECTION_KEYS` at admission prevents
    generated receipts from colliding with recursive result-free status and readiness
    guards on replay without renaming caller identities or loosening recursive status
    enforcement.
    """
    ident = validate_non_empty_str(value, field_name=field_name)
    if ident in RESERVED_DEDUP_STATUS_AND_SELECTION_KEYS:
        raise ValueError(
            f"{field_name} {ident!r} is a reserved Stage 3 status/readiness key name "
            f"(in RESERVED_DEDUP_STATUS_AND_SELECTION_KEYS) and cannot be used as a "
            f"dedup target_id or invocation_id because it becomes a mapping key in "
            f"generated receipts."
        )
    return ident

_TOP_LEVEL_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "domain_decomposition_policy",
        "development_reference_policy",
        "candidate_targets",
        "development_exclusions",
    }
)
_TOP_LEVEL_OPTIONAL_KEYS: frozenset[str] = frozenset(
    {
        "synthetic_fixture",
        "parent_model_coverage_attestation",
        "inventory_sha256",
    }
)
_TOP_LEVEL_ALLOWED_KEYS: frozenset[str] = (
    _TOP_LEVEL_REQUIRED_KEYS | _TOP_LEVEL_OPTIONAL_KEYS
)

_DOMAIN_POLICY_ALLOWED_KEYS: frozenset[str] = frozenset(
    {
        "policy_status",
        "method_name",
        "method_version_or_pin",
        "parameters_sha256",
        "unresolved_reason",
    }
)
_DEV_REF_POLICY_REQUIRED_KEYS: frozenset[str] = frozenset(
    {"round2_reference_policy", "onesar_reference_policy"}
)
_ROUND2_REF_POLICY_ALLOWED_KEYS: frozenset[str] = frozenset(
    {
        "policy_status",
        "coordinate_hash_role",
        "verification_scope",
        "unresolved_reason",
    }
)
_ONESAR_REF_POLICY_ALLOWED_KEYS: frozenset[str] = frozenset(
    {
        "policy_status",
        "selected_subject_roles",
        "unresolved_reason",
    }
)

_CANDIDATE_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "target_id",
        "accession",
        "tier_id",
        "parent_model_sha256",
        "polymer_chains",
        "domain_assignment_status",
        "structural_domains",
    }
)
_CANDIDATE_OPTIONAL_KEYS: frozenset[str] = frozenset(
    {
        "parent_model_coverage",
        "unresolved_domain_reason",
    }
)
_CANDIDATE_ALLOWED_KEYS: frozenset[str] = (
    _CANDIDATE_REQUIRED_KEYS | _CANDIDATE_OPTIONAL_KEYS
)

_DEV_ENTRY_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "accession",
        "exclusion_group",
        "reference_binding_status",
        "declared_coordinate_sha256s",
        "polymer_chains",
        "domain_assignment_status",
        "structural_domains",
    }
)
_DEV_ENTRY_OPTIONAL_KEYS: frozenset[str] = frozenset(
    {
        "selected_1sar_subject_roles",
        "unresolved_reference_reason",
        "unresolved_domain_reason",
        "parent_model_coverage",
    }
)
_DEV_ENTRY_ALLOWED_KEYS: frozenset[str] = (
    _DEV_ENTRY_REQUIRED_KEYS | _DEV_ENTRY_OPTIONAL_KEYS
)

_CHAIN_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "chain_id",
        "structural_chain_id",
        "sequence",
        "sequence_length",
        "sequence_sha256",
        "residue_position_map",
        "chain_coord_sha256",
    }
)
_CHAIN_OPTIONAL_KEYS: frozenset[str] = frozenset(
    {"mmseqs2_sequence_screen_eligible"}
)
_CHAIN_ALLOWED_KEYS: frozenset[str] = _CHAIN_REQUIRED_KEYS | _CHAIN_OPTIONAL_KEYS

_RESIDUE_POSITION_MAP_REQUIRED_KEYS: frozenset[str] = frozenset(
    {"auth_seq_id", "insertion_code"}
)
_RESIDUE_POSITION_MAP_OPTIONAL_KEYS: frozenset[str] = frozenset(
    {"seq_position"}
)
_RESIDUE_POSITION_MAP_ALLOWED_KEYS: frozenset[str] = (
    _RESIDUE_POSITION_MAP_REQUIRED_KEYS | _RESIDUE_POSITION_MAP_OPTIONAL_KEYS
)

_DOMAIN_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "domain_id",
        "chain_id",
        "residue_ranges",
        "domain_coord_sha256",
        "boundary_method",
    }
)
_SEQUENCE_POSITION_RANGE_REQUIRED_KEYS: frozenset[str] = frozenset(
    {"start_seq_position", "end_seq_position"}
)
_LEGACY_RESSEQ_RANGE_KEYS: frozenset[str] = frozenset(
    {"start_resseq", "end_resseq"}
)

_CHAIN_ID_RE = re.compile(r"^[A-Za-z0-9_.\-]{1,16}\Z", re.ASCII)
_DEDUP_SUBJECT_TOKEN_RE = re.compile(r"^\S+\Z", re.ASCII)
_INSERTION_CODE_RE = re.compile(r"^[A-Za-z0-9]?\Z", re.ASCII)
_POLYMER_SEQUENCE_RE = re.compile(r"^[A-Z]+\Z", re.ASCII)
_TOKEN_SPLIT_RE = re.compile(r"[^A-Za-z0-9]+")
_MAX_NESTING_DEPTH = 32


def _validate_dedup_subject_token(
    value: Any,
    *,
    field_name: str,
) -> str:
    """Validate that a dedup subject identifier (`structural_chain_id` or `domain_id`) is a single printable non-whitespace token of at most 256 characters (`MAX_USALIGN_FIELD_CHARS`) without leading `'#'`, `U+FEFF`, or `'-'` markers forbidden by the downstream MMseqs2 TSV and US-align CLI/output parser contracts."""
    token = validate_non_empty_str(value, field_name=field_name)
    if _DEDUP_SUBJECT_TOKEN_RE.fullmatch(token) is None or any(
        ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in token
    ):
        raise ValueError(
            f"{field_name} must be a single non-whitespace printable token "
            f"matching ^\\S+\\Z without spaces or control characters, got {token!r}."
        )
    if token.startswith("#"):
        raise ValueError(
            f"{field_name} must not start with leading '#' ({token!r}): "
            f"parse_mmseqs2_tsv_bytes forbids first-column '#' comment lines "
            f"in the strict MMseqs2 TSV contract."
        )
    if token.startswith("\ufeff"):
        raise ValueError(
            f"{field_name} must not start with leading UTF-8 BOM U+FEFF ({token!r}): "
            f"parse_mmseqs2_tsv_bytes forbids leading UTF-8 BOM bytes on first-column "
            f"MMseqs2 TSV rows."
        )
    if token.startswith("-"):
        raise ValueError(
            f"{field_name} must not start with leading '-' ({token!r}): "
            f"_validate_and_parse_usalign_command_provenance requires literal "
            f"subject operands in command_provenance.argv (aliases are forbidden) "
            f"and interprets leading '-' tokens as US-align CLI options."
        )
    if len(token) > MAX_DEDUP_SUBJECT_ID_CHARS:
        raise ValueError(
            f"{field_name} length ({len(token)}) exceeds maximum supported "
            f"subject identifier token length ({MAX_DEDUP_SUBJECT_ID_CHARS} == MAX_USALIGN_FIELD_CHARS)."
        )
    return token


def _assert_no_forged_dedup_readiness_node(
    node: Any,
    *,
    context: str,
    depth: int,
    active_ids: set[int],
) -> None:
    if depth > _MAX_NESTING_DEPTH:
        raise ValueError(
            f"{context} exceeds maximum supported nesting depth ({_MAX_NESTING_DEPTH})."
        )
    if node is None or isinstance(node, (bool, int, float, str, bytes, bytearray)):
        return
    node_id = id(node)
    if node_id in active_ids:
        raise ValueError(f"{context} contains a cyclic container reference.")

    if isinstance(node, Mapping):
        active_ids.add(node_id)
        try:
            for flag_key in _FORBIDDEN_DEDUP_READINESS_FLAGS:
                if flag_key in node:
                    val = node[flag_key]
                    if not isinstance(val, bool) or val is not False:
                        raise ValueError(
                            f"{context} cannot assert {flag_key}={val!r}; Stage 3 dedup "
                            f"inventory binding is result-free and must have {flag_key}=False."
                        )
            for k, v in node.items():
                child_ctx = f"{context}.{k}" if isinstance(k, str) else f"{context}[{k!r}]"
                _assert_no_forged_dedup_readiness_node(
                    v,
                    context=child_ctx,
                    depth=depth + 1,
                    active_ids=active_ids,
                )
        finally:
            active_ids.remove(node_id)
        return

    if isinstance(node, Sequence) and not isinstance(
        node, (str, bytes, bytearray, memoryview)
    ):
        active_ids.add(node_id)
        try:
            for idx, item in enumerate(node):
                _assert_no_forged_dedup_readiness_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                )
        finally:
            active_ids.remove(node_id)
        return

    if isinstance(node, (set, frozenset)):
        active_ids.add(node_id)
        try:
            for idx, item in enumerate(node):
                _assert_no_forged_dedup_readiness_node(
                    item,
                    context=f"{context}[{idx}]",
                    depth=depth + 1,
                    active_ids=active_ids,
                )
        finally:
            active_ids.remove(node_id)
        return

    raise ValueError(
        f"{context} contains unsupported container or value type {type(node).__name__}."
    )


def _assert_no_forged_dedup_claims(mapping: Mapping[str, Any], *, context: str) -> None:
    assert_no_forged_status_claims(mapping, context=context)
    _assert_no_forged_dedup_readiness_node(
        mapping,
        context=context,
        depth=0,
        active_ids=set(),
    )


def _reject_extra_kwargs(extra_kwargs: Mapping[str, Any], *, context: str) -> None:
    if not extra_kwargs:
        return
    _assert_no_forged_dedup_claims(extra_kwargs, context=context)
    unknown = sorted(str(k) for k in extra_kwargs.keys())
    raise ValueError(f"Unsupported keyword arguments in {context}: {unknown}.")


def _verify_pinned_u02_source() -> None:
    u02_path = REPO_ROOT / STEP1_USER_SELECTIONS_RELPATH
    try:
        raw_bytes = u02_path.read_bytes()
    except OSError as exc:
        raise ValueError(
            f"Could not read pinned Step 1 policy selections at "
            f"{STEP1_USER_SELECTIONS_RELPATH!r}: {exc}."
        ) from exc
    actual_sha = sha256_bytes(raw_bytes, field_name="step1_user_selections_bytes")
    if actual_sha != STEP1_USER_SELECTIONS_SHA256:
        raise ValueError(
            f"Pinned Step 1 policy selections SHA-256 mismatch at "
            f"{STEP1_USER_SELECTIONS_RELPATH!r}: expected "
            f"{STEP1_USER_SELECTIONS_SHA256}, recomputed {actual_sha}."
        )


def _load_and_verify_authoritative_exclusions(
    dev_exclusions: Any,
) -> dict[str, Any]:
    """Load the committed 23-accession Stage 2 exclusions and reject any caller divergence."""
    authoritative = load_development_exclusions(None)
    if dev_exclusions is None:
        return authoritative
    supplied = load_development_exclusions(dev_exclusions)
    for key in (
        "schema",
        "stage3_status",
        "source_manifest_schema",
        "manifest_sha256",
        "excluded_accessions",
        "counts",
        "source_roles",
        "round2_model_sha256s",
        "round2_mtz_sha256s",
        "round2_structural_mmcif_sha256s",
        "round2_validation_xml_sha256s",
        "onesar_model_sha256s",
        "onesar_mtz_sha256s",
        "artifact_hash_index",
        "sequence_fold_dedup_verified",
        "registration_status",
    ):
        if supplied.get(key) != authoritative.get(key):
            raise ValueError(
                f"Supplied dev_exclusions diverges from the authoritative committed "
                f"Stage 2 exclusion manifest on field {key!r}."
            )
    return authoritative


def _validate_coverage_attestation(
    value: Any,
    *,
    field_name: str,
    default: str = "source_attested",
) -> str:
    if value is None:
        return default
    raw = validate_non_empty_str(value, field_name=field_name)
    if raw not in ALLOWED_COVERAGE_ATTESTATIONS:
        raise ValueError(
            f"{field_name} must be one of {sorted(ALLOWED_COVERAGE_ATTESTATIONS)} "
            f"(never 'verified' or 'complete'), got {value!r}."
        )
    return raw


def _validate_domain_decomposition_policy(
    policy: Any,
) -> dict[str, Any]:
    if not isinstance(policy, Mapping):
        raise ValueError(
            f"domain_decomposition_policy must be a mapping, got {type(policy).__name__}."
        )
    _assert_no_forged_dedup_claims(policy, context="domain_decomposition_policy")
    unknown = set(policy.keys()) - _DOMAIN_POLICY_ALLOWED_KEYS
    if unknown:
        raise ValueError(
            f"Unsupported keys in domain_decomposition_policy: {sorted(unknown)}."
        )
    status = validate_non_empty_str(
        policy.get("policy_status"),
        field_name="domain_decomposition_policy.policy_status",
    )
    if status not in ALLOWED_BINDING_POLICY_STATUSES:
        raise ValueError(
            f"domain_decomposition_policy.policy_status must be one of "
            f"{sorted(ALLOWED_BINDING_POLICY_STATUSES)}, got {status!r}."
        )

    raw_method = policy.get("method_name")
    raw_version = policy.get("method_version_or_pin")
    raw_params_sha = policy.get("parameters_sha256")
    raw_reason = policy.get("unresolved_reason")

    if status == "explicit_bound":
        method_name = validate_non_empty_str(
            raw_method,
            field_name="domain_decomposition_policy.method_name",
        )
        method_version = validate_non_empty_str(
            raw_version,
            field_name="domain_decomposition_policy.method_version_or_pin",
        )
        params_sha = validate_sha256(
            raw_params_sha,
            field_name="domain_decomposition_policy.parameters_sha256",
        )
        if raw_reason is not None:
            raise ValueError(
                "domain_decomposition_policy.unresolved_reason must be None when "
                "policy_status is 'explicit_bound'."
            )
        unresolved_reason = None
    else:
        method_name = (
            None
            if raw_method is None
            else validate_non_empty_str(
                raw_method, field_name="domain_decomposition_policy.method_name"
            )
        )
        method_version = (
            None
            if raw_version is None
            else validate_non_empty_str(
                raw_version,
                field_name="domain_decomposition_policy.method_version_or_pin",
            )
        )
        params_sha = (
            None
            if raw_params_sha is None
            else validate_sha256(
                raw_params_sha,
                field_name="domain_decomposition_policy.parameters_sha256",
            )
        )
        unresolved_reason = validate_non_empty_str(
            raw_reason,
            field_name="domain_decomposition_policy.unresolved_reason",
        )

    return {
        "policy_status": status,
        "method_name": method_name,
        "method_version_or_pin": method_version,
        "parameters_sha256": params_sha,
        "unresolved_reason": unresolved_reason,
    }


def _validate_development_reference_policy(
    policy: Any,
) -> dict[str, Any]:
    if not isinstance(policy, Mapping):
        raise ValueError(
            f"development_reference_policy must be a mapping, got {type(policy).__name__}."
        )
    _assert_no_forged_dedup_claims(policy, context="development_reference_policy")
    if set(policy.keys()) != _DEV_REF_POLICY_REQUIRED_KEYS:
        raise ValueError(
            f"development_reference_policy must have exact keys "
            f"{sorted(_DEV_REF_POLICY_REQUIRED_KEYS)}, got {sorted(policy.keys())}."
        )

    r2 = policy.get("round2_reference_policy")
    if not isinstance(r2, Mapping):
        raise ValueError(
            "development_reference_policy.round2_reference_policy must be a mapping."
        )
    _assert_no_forged_dedup_claims(
        r2, context="development_reference_policy.round2_reference_policy"
    )
    unknown_r2 = set(r2.keys()) - _ROUND2_REF_POLICY_ALLOWED_KEYS
    if unknown_r2:
        raise ValueError(
            f"Unsupported keys in round2_reference_policy: {sorted(unknown_r2)}."
        )
    r2_status = validate_non_empty_str(
        r2.get("policy_status"),
        field_name="round2_reference_policy.policy_status",
    )
    if r2_status not in ALLOWED_BINDING_POLICY_STATUSES:
        raise ValueError(
            f"round2_reference_policy.policy_status must be one of "
            f"{sorted(ALLOWED_BINDING_POLICY_STATUSES)}, got {r2_status!r}."
        )
    r2_scope = validate_non_empty_str(
        r2.get("verification_scope"),
        field_name="round2_reference_policy.verification_scope",
    )
    if r2_scope != "source_attested":
        raise ValueError(
            f"round2_reference_policy.verification_scope must be 'source_attested' "
            f"(Round-2 exclusion hashes are not locally byte-verified), got {r2_scope!r}."
        )
    r2_role = validate_non_empty_str(
        r2.get("coordinate_hash_role"),
        field_name="round2_reference_policy.coordinate_hash_role",
    )
    raw_r2_reason = r2.get("unresolved_reason")
    if r2_status == "explicit_bound":
        if r2_role not in ALLOWED_ROUND2_COORDINATE_ROLES:
            raise ValueError(
                f"round2_reference_policy.coordinate_hash_role must be one of "
                f"{sorted(ALLOWED_ROUND2_COORDINATE_ROLES)} when policy_status is "
                f"'explicit_bound', got {r2_role!r}."
            )
        if raw_r2_reason is not None:
            raise ValueError(
                "round2_reference_policy.unresolved_reason must be None when "
                "policy_status is 'explicit_bound'."
            )
        r2_reason = None
    else:
        if r2_role not in (ALLOWED_ROUND2_COORDINATE_ROLES | {"unresolved"}):
            raise ValueError(
                f"round2_reference_policy.coordinate_hash_role must be one of "
                f"{sorted(ALLOWED_ROUND2_COORDINATE_ROLES | {'unresolved'})}, "
                f"got {r2_role!r}."
            )
        r2_reason = validate_non_empty_str(
            raw_r2_reason,
            field_name="round2_reference_policy.unresolved_reason",
        )

    onesar = policy.get("onesar_reference_policy")
    if not isinstance(onesar, Mapping):
        raise ValueError(
            "development_reference_policy.onesar_reference_policy must be a mapping."
        )
    _assert_no_forged_dedup_claims(
        onesar, context="development_reference_policy.onesar_reference_policy"
    )
    unknown_onesar = set(onesar.keys()) - _ONESAR_REF_POLICY_ALLOWED_KEYS
    if unknown_onesar:
        raise ValueError(
            f"Unsupported keys in onesar_reference_policy: {sorted(unknown_onesar)}."
        )
    onesar_status = validate_non_empty_str(
        onesar.get("policy_status"),
        field_name="onesar_reference_policy.policy_status",
    )
    if onesar_status not in ALLOWED_BINDING_POLICY_STATUSES:
        raise ValueError(
            f"onesar_reference_policy.policy_status must be one of "
            f"{sorted(ALLOWED_BINDING_POLICY_STATUSES)}, got {onesar_status!r}."
        )
    raw_roles = onesar.get("selected_subject_roles")
    if not isinstance(raw_roles, list):
        raise ValueError(
            "onesar_reference_policy.selected_subject_roles must be a list."
        )
    raw_onesar_reason = onesar.get("unresolved_reason")
    selected_roles: list[str] = []
    seen_roles: set[str] = set()
    for idx, role in enumerate(raw_roles):
        role_str = validate_non_empty_str(
            role,
            field_name=f"onesar_reference_policy.selected_subject_roles[{idx}]",
        )
        if role_str not in ALLOWED_ONESAR_COORDINATE_SUBJECT_ROLES:
            raise ValueError(
                f"onesar_reference_policy.selected_subject_roles[{idx}] must be one "
                f"of the 5 coordinate-model 1SAR roles "
                f"{list(ALLOWED_ONESAR_COORDINATE_SUBJECT_ROLES)}, got {role_str!r}."
            )
        if role_str in seen_roles:
            raise ValueError(
                f"Duplicate 1SAR subject role {role_str!r} in "
                f"onesar_reference_policy.selected_subject_roles."
            )
        seen_roles.add(role_str)
        selected_roles.append(role_str)

    if onesar_status == "explicit_bound":
        if not selected_roles:
            raise ValueError(
                "onesar_reference_policy.selected_subject_roles must be non-empty "
                "when policy_status is 'explicit_bound'."
            )
        if len(selected_roles) > 1:
            raise ValueError(
                f"onesar_reference_policy.selected_subject_roles supports only a single "
                f"bound 1SAR coordinate subject role in the accession-owned inventory "
                f"schema ({DEDUP_INVENTORY_INPUT_SCHEMA}, where polymer_chains and "
                f"structural_domains are keyed by '1SAR:<chain_id>' without per-model "
                f"ownership); got {len(selected_roles)} roles {selected_roles}. "
                f"Multiple bound 1SAR coordinate models require separate role/hash-owned "
                f"chain and domain inventories or policy_status='unresolved_pending_freeze'."
            )
        if raw_onesar_reason is not None:
            raise ValueError(
                "onesar_reference_policy.unresolved_reason must be None when "
                "policy_status is 'explicit_bound'."
            )
        onesar_reason = None
    else:
        if selected_roles:
            raise ValueError(
                "onesar_reference_policy.selected_subject_roles must be empty [] "
                "when policy_status is 'unresolved_pending_freeze' (do not choose "
                "a 1SAR model when reference policy is unresolved)."
            )
        onesar_reason = validate_non_empty_str(
            raw_onesar_reason,
            field_name="onesar_reference_policy.unresolved_reason",
        )

    return {
        "round2_reference_policy": {
            "policy_status": r2_status,
            "coordinate_hash_role": r2_role,
            "verification_scope": r2_scope,
            "unresolved_reason": r2_reason,
        },
        "onesar_reference_policy": {
            "policy_status": onesar_status,
            "selected_subject_roles": selected_roles,
            "unresolved_reason": onesar_reason,
        },
    }


def _validate_polymer_chains(
    raw_chains: Any,
    *,
    owner_id: str,
    context: str,
    allow_empty: bool,
    global_structural_chain_ids: set[str],
    global_domain_ids: set[str],
    forbidden_non_coord_hashes: set[str],
) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    if not isinstance(raw_chains, list):
        raise ValueError(f"{context}.polymer_chains must be a list.")
    if not allow_empty and len(raw_chains) == 0:
        raise ValueError(f"{context}.polymer_chains must be a non-empty list.")

    normalized_chains: list[dict[str, Any]] = []
    chain_pos_maps_by_id: dict[str, list[dict[str, Any]]] = {}
    seen_chain_ids: set[str] = set()

    for idx, entry in enumerate(raw_chains):
        c_ctx = f"{context}.polymer_chains[{idx}]"
        if not isinstance(entry, Mapping):
            raise ValueError(f"{c_ctx} must be a mapping.")
        _assert_no_forged_dedup_claims(entry, context=c_ctx)
        unknown = set(entry.keys()) - _CHAIN_ALLOWED_KEYS
        if unknown:
            raise ValueError(f"Unsupported keys in {c_ctx}: {sorted(unknown)}.")
        missing = _CHAIN_REQUIRED_KEYS - set(entry.keys())
        if missing:
            raise ValueError(f"Missing required keys in {c_ctx}: {sorted(missing)}.")

        chain_id = validate_non_empty_str(
            entry.get("chain_id"), field_name=f"{c_ctx}.chain_id"
        )
        if _CHAIN_ID_RE.fullmatch(chain_id) is None:
            raise ValueError(
                f"{c_ctx}.chain_id must be a 1-16 character ASCII chain identifier "
                f"matching [A-Za-z0-9_.\\-]+, got {chain_id!r}."
            )
        if chain_id in seen_chain_ids:
            raise ValueError(
                f"Duplicate chain_id {chain_id!r} in {context}."
            )
        seen_chain_ids.add(chain_id)

        structural_chain_id = _validate_dedup_subject_token(
            entry.get("structural_chain_id"),
            field_name=f"{c_ctx}.structural_chain_id",
        )
        expected_structural_id = _validate_dedup_subject_token(
            f"{owner_id}:{chain_id}",
            field_name=f"{c_ctx}.structural_chain_id",
        )
        if structural_chain_id != expected_structural_id:
            raise ValueError(
                f"{c_ctx}.structural_chain_id must equal canonical '{expected_structural_id}', "
                f"got {structural_chain_id!r}."
            )
        if (
            structural_chain_id in global_structural_chain_ids
            or structural_chain_id in global_domain_ids
        ):
            raise ValueError(
                f"Duplicate or colliding structural_chain_id {structural_chain_id!r} "
                f"at {c_ctx}."
            )
        global_structural_chain_ids.add(structural_chain_id)

        seq = validate_non_empty_str(
            entry.get("sequence"), field_name=f"{c_ctx}.sequence"
        )
        if _POLYMER_SEQUENCE_RE.fullmatch(seq) is None:
            raise ValueError(
                f"{c_ctx}.sequence must be a non-empty uppercase ASCII one-letter "
                f"residue sequence ([A-Z]+), got {seq!r}."
            )
        seq_len = validate_strict_int(
            entry.get("sequence_length"),
            field_name=f"{c_ctx}.sequence_length",
            min_value=1,
        )
        if seq_len != len(seq):
            raise ValueError(
                f"{c_ctx}.sequence_length ({seq_len}) does not match actual sequence "
                f"length ({len(seq)})."
            )
        seq_sha = validate_sha256(
            entry.get("sequence_sha256"),
            field_name=f"{c_ctx}.sequence_sha256",
        )
        recomputed_seq_sha = sha256_bytes(
            seq.encode("ascii"), field_name=f"{c_ctx}.sequence"
        )
        if seq_sha != recomputed_seq_sha:
            raise ValueError(
                f"{c_ctx}.sequence_sha256 mismatch: declared {seq_sha}, "
                f"recomputed {recomputed_seq_sha} from sequence."
            )

        raw_pos_map = entry.get("residue_position_map")
        if not isinstance(raw_pos_map, list):
            raise ValueError(
                f"{c_ctx}.residue_position_map must be a list."
            )
        if len(raw_pos_map) != seq_len:
            raise ValueError(
                f"{c_ctx}.residue_position_map length ({len(raw_pos_map)}) must "
                f"equal sequence_length ({seq_len})."
            )
        normalized_pos_map: list[dict[str, Any]] = []
        seen_residue_identities: set[tuple[int, str]] = set()
        seen_residue_ids: set[str] = set()
        for p_idx, pos_item in enumerate(raw_pos_map):
            p_ctx = f"{c_ctx}.residue_position_map[{p_idx}]"
            if not isinstance(pos_item, Mapping):
                raise ValueError(f"{p_ctx} must be a mapping.")
            _assert_no_forged_dedup_claims(pos_item, context=p_ctx)
            unknown_pos = set(pos_item.keys()) - _RESIDUE_POSITION_MAP_ALLOWED_KEYS
            if unknown_pos:
                raise ValueError(
                    f"Unsupported keys in {p_ctx}: {sorted(unknown_pos)}."
                )
            missing_pos = _RESIDUE_POSITION_MAP_REQUIRED_KEYS - set(pos_item.keys())
            if missing_pos:
                raise ValueError(
                    f"Missing required keys in {p_ctx}: {sorted(missing_pos)}."
                )
            expected_seq_pos = p_idx + 1
            if "seq_position" in pos_item:
                declared_seq_pos = validate_strict_int(
                    pos_item.get("seq_position"),
                    field_name=f"{p_ctx}.seq_position",
                    min_value=1,
                )
                if declared_seq_pos != expected_seq_pos:
                    raise ValueError(
                        f"{p_ctx}.seq_position ({declared_seq_pos}) must equal "
                        f"1-based mapping index ({expected_seq_pos}); position "
                        f"order is derived strictly from residue_position_map order."
                    )
            auth_seq_id = validate_strict_int(
                pos_item.get("auth_seq_id"),
                field_name=f"{p_ctx}.auth_seq_id",
                min_value=None,
            )
            raw_ins = pos_item.get("insertion_code")
            if (
                not isinstance(raw_ins, str)
                or _INSERTION_CODE_RE.fullmatch(raw_ins) is None
            ):
                raise ValueError(
                    f"{p_ctx}.insertion_code must be '' (blank) or a single "
                    f"ASCII alphanumeric character [A-Za-z0-9] (case-sensitive), "
                    f"got {raw_ins!r}."
                )
            res_identity = (auth_seq_id, raw_ins)
            residue_id = f"{auth_seq_id}:{raw_ins}"
            if res_identity in seen_residue_identities or residue_id in seen_residue_ids:
                raise ValueError(
                    f"Duplicate structural residue identity "
                    f"(auth_seq_id={auth_seq_id}, insertion_code={raw_ins!r}) "
                    f"in {c_ctx}.residue_position_map at {p_ctx}."
                )
            seen_residue_identities.add(res_identity)
            seen_residue_ids.add(residue_id)
            normalized_pos_map.append(
                {
                    "seq_position": expected_seq_pos,
                    "auth_seq_id": auth_seq_id,
                    "insertion_code": raw_ins,
                    "residue_id": residue_id,
                }
            )

        coord_sha = validate_sha256(
            entry.get("chain_coord_sha256"),
            field_name=f"{c_ctx}.chain_coord_sha256",
        )
        if coord_sha in forbidden_non_coord_hashes:
            raise ValueError(
                f"{c_ctx}.chain_coord_sha256 {coord_sha} matches a non-coordinate "
                f"artifact hash (MTZ or validation XML)."
            )

        eligible = seq_len >= MIN_SEQUENCE_CHAIN_LENGTH
        if "mmseqs2_sequence_screen_eligible" in entry:
            declared_eligible = validate_strict_bool(
                entry.get("mmseqs2_sequence_screen_eligible"),
                field_name=f"{c_ctx}.mmseqs2_sequence_screen_eligible",
            )
            if declared_eligible != eligible:
                raise ValueError(
                    f"{c_ctx}.mmseqs2_sequence_screen_eligible ({declared_eligible}) "
                    f"contradicts sequence_length={seq_len} (floor >= {MIN_SEQUENCE_CHAIN_LENGTH})."
                )

        disposition = (
            "eligible_for_mmseqs2_sequence_screen"
            if eligible
            else "excluded_below_25_residue_floor_retained_for_structural_screen"
        )
        normalized_chains.append(
            {
                "chain_id": chain_id,
                "structural_chain_id": structural_chain_id,
                "sequence": seq,
                "sequence_length": seq_len,
                "sequence_sha256": seq_sha,
                "residue_position_map": normalized_pos_map,
                "residue_position_map_verification": "source_attested",
                "chain_coord_sha256": coord_sha,
                "mmseqs2_sequence_screen_eligible": eligible,
                "retained_in_structural_inventory": True,
                "sequence_screen_disposition": disposition,
            }
        )
        chain_pos_maps_by_id[chain_id] = normalized_pos_map

    return normalized_chains, chain_pos_maps_by_id


def _validate_structural_domains(
    raw_domains: Any,
    *,
    owner_id: str,
    context: str,
    domain_assignment_status: str,
    unresolved_domain_reason: Any,
    chain_pos_maps_by_id: Mapping[str, Sequence[Mapping[str, Any]]],
    global_structural_chain_ids: set[str],
    global_domain_ids: set[str],
    forbidden_non_coord_hashes: set[str],
) -> tuple[list[dict[str, Any]], str | None]:
    if domain_assignment_status not in ALLOWED_BINDING_POLICY_STATUSES:
        raise ValueError(
            f"{context}.domain_assignment_status must be one of "
            f"{sorted(ALLOWED_BINDING_POLICY_STATUSES)}, got {domain_assignment_status!r}."
        )
    if not isinstance(raw_domains, list):
        raise ValueError(f"{context}.structural_domains must be a list.")

    if domain_assignment_status == "unresolved_pending_freeze":
        if len(raw_domains) != 0:
            raise ValueError(
                f"{context}.structural_domains must be empty [] when "
                f"domain_assignment_status is 'unresolved_pending_freeze' "
                f"(do not invent or partially populate domain boundaries)."
            )
        reason = validate_non_empty_str(
            unresolved_domain_reason,
            field_name=f"{context}.unresolved_domain_reason",
        )
        return [], reason

    if unresolved_domain_reason is not None:
        raise ValueError(
            f"{context}.unresolved_domain_reason must be None when "
            f"domain_assignment_status is 'explicit_bound'."
        )
    if len(raw_domains) == 0:
        raise ValueError(
            f"{context}.structural_domains must be non-empty when "
            f"domain_assignment_status is 'explicit_bound'."
        )

    normalized_domains: list[dict[str, Any]] = []
    for idx, dom in enumerate(raw_domains):
        d_ctx = f"{context}.structural_domains[{idx}]"
        if not isinstance(dom, Mapping):
            raise ValueError(f"{d_ctx} must be a mapping.")
        _assert_no_forged_dedup_claims(dom, context=d_ctx)
        if set(dom.keys()) != _DOMAIN_REQUIRED_KEYS:
            raise ValueError(
                f"{d_ctx} must have exact keys {sorted(_DOMAIN_REQUIRED_KEYS)}, "
                f"got {sorted(dom.keys())}."
            )
        chain_id = validate_non_empty_str(
            dom.get("chain_id"), field_name=f"{d_ctx}.chain_id"
        )
        if chain_id not in chain_pos_maps_by_id:
            raise ValueError(
                f"{d_ctx}.chain_id {chain_id!r} is not present in "
                f"{context}.polymer_chains ({sorted(chain_pos_maps_by_id.keys())})."
            )
        chain_pos_map = chain_pos_maps_by_id[chain_id]
        chain_len = len(chain_pos_map)

        domain_id = _validate_dedup_subject_token(
            dom.get("domain_id"), field_name=f"{d_ctx}.domain_id"
        )
        required_prefix = f"{owner_id}:{chain_id}:"
        if not domain_id.startswith(required_prefix) or len(domain_id) <= len(
            required_prefix
        ):
            raise ValueError(
                f"{d_ctx}.domain_id must start with canonical prefix "
                f"{required_prefix!r}, got {domain_id!r}."
            )
        if (
            domain_id in global_domain_ids
            or domain_id in global_structural_chain_ids
        ):
            raise ValueError(
                f"Duplicate or colliding domain_id {domain_id!r} at {d_ctx}."
            )
        global_domain_ids.add(domain_id)

        raw_ranges = dom.get("residue_ranges")
        if not isinstance(raw_ranges, list) or len(raw_ranges) == 0:
            raise ValueError(f"{d_ctx}.residue_ranges must be a non-empty list.")
        normalized_ranges: list[dict[str, Any]] = []
        domain_selected_members: list[dict[str, Any]] = []
        prev_end = 0
        for r_idx, r_item in enumerate(raw_ranges):
            r_ctx = f"{d_ctx}.residue_ranges[{r_idx}]"
            if not isinstance(r_item, Mapping):
                raise ValueError(f"{r_ctx} must be a mapping.")
            _assert_no_forged_dedup_claims(r_item, context=r_ctx)
            legacy_keys = sorted(set(r_item.keys()) & _LEGACY_RESSEQ_RANGE_KEYS)
            if legacy_keys:
                raise ValueError(
                    f"{r_ctx} uses legacy ambiguous resseq range keys {legacy_keys}; "
                    f"use explicit 1-based sequence position keys "
                    f"{sorted(_SEQUENCE_POSITION_RANGE_REQUIRED_KEYS)} indexing "
                    f"into chain.residue_position_map."
                )
            if set(r_item.keys()) != _SEQUENCE_POSITION_RANGE_REQUIRED_KEYS:
                raise ValueError(
                    f"{r_ctx} must have exact keys "
                    f"{sorted(_SEQUENCE_POSITION_RANGE_REQUIRED_KEYS)}, "
                    f"got {sorted(r_item.keys())}."
                )
            start_pos = validate_strict_int(
                r_item.get("start_seq_position"),
                field_name=f"{r_ctx}.start_seq_position",
                min_value=1,
            )
            end_pos = validate_strict_int(
                r_item.get("end_seq_position"),
                field_name=f"{r_ctx}.end_seq_position",
                min_value=start_pos,
            )
            if start_pos <= prev_end:
                raise ValueError(
                    f"{r_ctx} overlaps or is not strictly ordered after previous "
                    f"segment ending at sequence position {prev_end}."
                )
            if end_pos > chain_len:
                raise ValueError(
                    f"{r_ctx}.end_seq_position ({end_pos}) exceeds chain {chain_id!r} "
                    f"sequence_length ({chain_len})."
                )
            prev_end = end_pos
            selected_members = [
                copy.deepcopy(dict(m))
                for m in chain_pos_map[start_pos - 1 : end_pos]
            ]
            domain_selected_members.extend(selected_members)
            normalized_ranges.append(
                {
                    "start_seq_position": start_pos,
                    "end_seq_position": end_pos,
                    "start_residue": copy.deepcopy(selected_members[0]),
                    "end_residue": copy.deepcopy(selected_members[-1]),
                    "residue_count": len(selected_members),
                }
            )

        dom_coord_sha = validate_sha256(
            dom.get("domain_coord_sha256"),
            field_name=f"{d_ctx}.domain_coord_sha256",
        )
        if dom_coord_sha in forbidden_non_coord_hashes:
            raise ValueError(
                f"{d_ctx}.domain_coord_sha256 {dom_coord_sha} matches a non-coordinate "
                f"artifact hash (MTZ or validation XML)."
            )
        boundary_method = validate_non_empty_str(
            dom.get("boundary_method"),
            field_name=f"{d_ctx}.boundary_method",
        )

        normalized_domains.append(
            {
                "domain_id": domain_id,
                "chain_id": chain_id,
                "residue_ranges": normalized_ranges,
                "mapped_residues": [
                    copy.deepcopy(m) for m in domain_selected_members
                ],
                "domain_residue_count": len(domain_selected_members),
                "domain_coord_sha256": dom_coord_sha,
                "boundary_method": boundary_method,
            }
        )

    return normalized_domains, None


def bind_dedup_inventory(
    inventory_source: bytes | Mapping[str, Any],
    *,
    expected_inventory_sha256: str | None = None,
    dev_exclusions: bytes | str | Path | Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Validate and bind a Stage 3 sequence/fold deduplication inventory without executing screens.

    Verifies:
    - Pinned Step 1 ``U02`` policy source and authoritative 23-accession Stage 2
      development exclusion manifest via :func:`load_development_exclusions`.
    - Canonical JSON inventory digest and optional ``expected_inventory_sha256``.
    - Disjointness of candidate identifiers/accessions/hashes from all 23 development
      exclusions, absence of duplicate or case-aliased candidate ``target_id``s, and
      exact case-sensitive uniqueness of ``chain_id``, ``structural_chain_id``, and
      ``domain_id`` records (preserving distinct ``A`` and ``a`` coordinate chains).
    - Exact 23-accession development exclusion coverage (22 Round-2 negative controls +
      ``1SAR``) with coordinate hash bindings verified against the committed Stage 2
      exclusion manifest.
    - Polymer chain sequences, lengths, SHA-256 digests, and ordered per-position
      structural residue identity mappings (``residue_position_map`` of length
      ``sequence_length`` with unique ``(auth_seq_id, insertion_code)`` tuples),
      recording ``MMseqs2`` eligibility for chains with ``sequence_length >= 25``
      while retaining shorter chains (`< 25`) in the structural inventory, and
      resolving domain ``start_seq_position`` / ``end_seq_position`` ranges against
      each chain's ``residue_position_map``.
    - Explicit unresolved status for any unfinalized domain decomposition or
      development-reference policy (never choosing a ``1SAR`` model or inventing
      domain boundaries), and single-subject ownership enforcement for
      ``explicit_bound`` ``1SAR`` references in the accession-owned
      ``1SAR:<chain_id>`` schema (rejecting multi-role ``1SAR`` bindings that lack
      per-model chain/domain ownership while allowing each of the 5 coordinate
      roles individually).
    """
    _reject_extra_kwargs(extra_kwargs, context="bind_dedup_inventory")
    _verify_pinned_u02_source()
    authoritative_exclusions = _load_and_verify_authoritative_exclusions(dev_exclusions)

    if isinstance(inventory_source, bytes):
        raw_inventory_sha256 = sha256_bytes(
            inventory_source, field_name="inventory_source"
        )
        doc = parse_strict_json_bytes(
            inventory_source, field_name="inventory_source"
        )
        if inventory_source != canonical_json_bytes(doc):
            raise ValueError(
                "inventory_source raw bytes must be canonical UTF-8 JSON bytes "
                "(sorted keys, compact separators)."
            )
        inventory_source_kind = "raw_json_bytes"
    elif isinstance(inventory_source, Mapping):
        _assert_no_forged_dedup_claims(inventory_source, context="inventory_source")
        doc = parse_strict_json_bytes(
            canonical_json_bytes(inventory_source),
            field_name="inventory_source",
        )
        raw_inventory_sha256 = None
        inventory_source_kind = "mapping"
    else:
        raise ValueError(
            f"inventory_source must be canonical UTF-8 JSON bytes or a Mapping, "
            f"got {type(inventory_source).__name__}."
        )

    _assert_no_forged_dedup_claims(doc, context="inventory_source")
    unknown_top = set(doc.keys()) - _TOP_LEVEL_ALLOWED_KEYS
    if unknown_top:
        raise ValueError(
            f"Unsupported top-level keys in inventory_source: {sorted(unknown_top)}."
        )
    missing_top = _TOP_LEVEL_REQUIRED_KEYS - set(doc.keys())
    if missing_top:
        raise ValueError(
            f"Missing required top-level keys in inventory_source: {sorted(missing_top)}."
        )

    if doc.get("schema") != DEDUP_INVENTORY_INPUT_SCHEMA:
        raise ValueError(
            f"inventory_source.schema must be {DEDUP_INVENTORY_INPUT_SCHEMA!r}, "
            f"got {doc.get('schema')!r}."
        )

    payload_without_self_sha = {
        k: v for k, v in doc.items() if k != "inventory_sha256"
    }
    canonical_inventory_sha256 = canonical_json_sha256(payload_without_self_sha)
    if "inventory_sha256" in doc:
        declared_inv_sha = validate_sha256(
            doc.get("inventory_sha256"),
            field_name="inventory_source.inventory_sha256",
        )
        if declared_inv_sha != canonical_inventory_sha256:
            raise ValueError(
                f"inventory_source.inventory_sha256 mismatch: declared "
                f"{declared_inv_sha}, recomputed {canonical_inventory_sha256}."
            )
    if expected_inventory_sha256 is not None:
        checked_expected = validate_sha256(
            expected_inventory_sha256,
            field_name="expected_inventory_sha256",
        )
        if checked_expected != canonical_inventory_sha256:
            raise ValueError(
                f"expected_inventory_sha256 mismatch: expected {checked_expected}, "
                f"recomputed canonical digest {canonical_inventory_sha256}."
            )

    synthetic_fixture = (
        False
        if "synthetic_fixture" not in doc
        else validate_strict_bool(
            doc.get("synthetic_fixture"),
            field_name="inventory_source.synthetic_fixture",
        )
    )
    parent_model_coverage_attestation = _validate_coverage_attestation(
        doc.get("parent_model_coverage_attestation"),
        field_name="inventory_source.parent_model_coverage_attestation",
    )

    domain_policy = _validate_domain_decomposition_policy(
        doc.get("domain_decomposition_policy")
    )
    dev_ref_policy = _validate_development_reference_policy(
        doc.get("development_reference_policy")
    )

    excluded_accessions_order: list[str] = list(
        authoritative_exclusions["excluded_accessions"]
    )
    excluded_accessions_set: set[str] = set(excluded_accessions_order)
    artifact_hash_index: Mapping[str, Mapping[str, str]] = authoritative_exclusions[
        "artifact_hash_index"
    ]
    forbidden_non_coord_hashes: set[str] = (
        set(authoritative_exclusions["round2_mtz_sha256s"])
        | set(authoritative_exclusions["round2_validation_xml_sha256s"])
        | set(authoritative_exclusions["onesar_mtz_sha256s"])
    )

    # Index authoritative coordinate hashes per excluded accession and role.
    auth_coord_hashes_by_acc: dict[str, dict[str, str]] = {
        acc: {} for acc in excluded_accessions_order
    }
    for h_sha, meta in artifact_hash_index.items():
        pdb_id = meta["pdb_id"]
        role = meta["artifact_role"]
        if h_sha not in forbidden_non_coord_hashes:
            auth_coord_hashes_by_acc[pdb_id][role] = h_sha

    raw_candidates = doc.get("candidate_targets")
    if not isinstance(raw_candidates, list) or len(raw_candidates) == 0:
        raise ValueError(
            "inventory_source.candidate_targets must be a non-empty list."
        )

    raw_dev_entries = doc.get("development_exclusions")
    if (
        not isinstance(raw_dev_entries, list)
        or len(raw_dev_entries) != TOTAL_EXCLUDED_ACCESSIONS
    ):
        raise ValueError(
            f"inventory_source.development_exclusions must be a list of "
            f"{TOTAL_EXCLUDED_ACCESSIONS} entries, got "
            f"{len(raw_dev_entries) if isinstance(raw_dev_entries, list) else type(raw_dev_entries).__name__}."
        )

    global_structural_chain_ids: set[str] = set()
    global_domain_ids: set[str] = set()

    seen_candidate_target_ids_upper: set[str] = set()
    seen_candidate_accessions: set[str] = set()
    seen_candidate_model_shas: set[str] = set()

    normalized_candidates: list[dict[str, Any]] = []
    candidate_unresolved_domains: list[str] = []

    candidate_total_chains = 0
    candidate_seq_eligible_chains = 0
    candidate_short_chains = 0
    candidate_total_domains = 0

    for idx, cand in enumerate(raw_candidates):
        c_ctx = f"candidate_targets[{idx}]"
        if not isinstance(cand, Mapping):
            raise ValueError(f"{c_ctx} must be a mapping.")
        _assert_no_forged_dedup_claims(cand, context=c_ctx)
        unknown = set(cand.keys()) - _CANDIDATE_ALLOWED_KEYS
        if unknown:
            raise ValueError(f"Unsupported keys in {c_ctx}: {sorted(unknown)}.")
        missing = _CANDIDATE_REQUIRED_KEYS - set(cand.keys())
        if missing:
            raise ValueError(f"Missing required keys in {c_ctx}: {sorted(missing)}.")

        target_id = _validate_non_reserved_dedup_identifier(
            cand.get("target_id"), field_name=f"{c_ctx}.target_id"
        )
        accession = validate_pdb_accession(
            cand.get("accession"), field_name=f"{c_ctx}.accession"
        )
        if cand.get("accession") != accession:
            raise ValueError(
                f"{c_ctx}.accession must be uppercase, got {cand.get('accession')!r}."
            )

        reject_supplemental_control(accession=accession, target_id=target_id)
        if accession in excluded_accessions_set:
            raise ValueError(
                f"{c_ctx}.accession {accession!r} is an excluded Stage 2 development accession."
            )
        target_upper = target_id.upper()
        if target_upper in excluded_accessions_set:
            raise ValueError(
                f"{c_ctx}.target_id {target_id!r} matches excluded development accession."
            )
        for token in _TOKEN_SPLIT_RE.split(target_upper):
            if token in excluded_accessions_set:
                raise ValueError(
                    f"{c_ctx}.target_id {target_id!r} embeds excluded development "
                    f"accession {token!r}."
                )

        if target_upper in seen_candidate_target_ids_upper:
            raise ValueError(
                f"Duplicate or case-aliased candidate target_id {target_id!r}."
            )
        if accession in seen_candidate_accessions:
            raise ValueError(
                f"Duplicate candidate accession {accession!r} at {c_ctx}."
            )
        if target_upper in seen_candidate_accessions or accession in seen_candidate_target_ids_upper:
            raise ValueError(
                f"Candidate target_id/accession cross-aliasing detected at {c_ctx} "
                f"(target_id={target_id!r}, accession={accession!r})."
            )
        for prev_acc in seen_candidate_accessions:
            if prev_acc in _TOKEN_SPLIT_RE.split(target_upper):
                raise ValueError(
                    f"{c_ctx}.target_id {target_id!r} embeds another candidate's "
                    f"accession {prev_acc!r}."
                )

        seen_candidate_target_ids_upper.add(target_upper)
        seen_candidate_accessions.add(accession)

        tier_id = validate_non_empty_str(
            cand.get("tier_id"), field_name=f"{c_ctx}.tier_id"
        )
        if tier_id not in TIER_IDS:
            raise ValueError(
                f"{c_ctx}.tier_id must be one of {list(TIER_IDS)}, got {tier_id!r}."
            )

        model_sha = validate_sha256(
            cand.get("parent_model_sha256"),
            field_name=f"{c_ctx}.parent_model_sha256",
        )
        reject_supplemental_digest(model_sha)
        if model_sha in artifact_hash_index:
            hit = artifact_hash_index[model_sha]
            raise ValueError(
                f"{c_ctx}.parent_model_sha256 {model_sha} matches excluded Stage 2 "
                f"artifact ({hit['pdb_id']!r}, role={hit['artifact_role']!r})."
            )
        if model_sha in seen_candidate_model_shas:
            raise ValueError(
                f"Duplicate parent_model_sha256 {model_sha} across candidate targets."
            )
        seen_candidate_model_shas.add(model_sha)

        cand_coverage = _validate_coverage_attestation(
            cand.get("parent_model_coverage"),
            field_name=f"{c_ctx}.parent_model_coverage",
            default=parent_model_coverage_attestation,
        )

        chains, chain_pos_maps_by_id = _validate_polymer_chains(
            cand.get("polymer_chains"),
            owner_id=target_id,
            context=c_ctx,
            allow_empty=False,
            global_structural_chain_ids=global_structural_chain_ids,
            global_domain_ids=global_domain_ids,
            forbidden_non_coord_hashes=forbidden_non_coord_hashes,
        )

        dom_status = validate_non_empty_str(
            cand.get("domain_assignment_status"),
            field_name=f"{c_ctx}.domain_assignment_status",
        )
        if (
            domain_policy["policy_status"] == "unresolved_pending_freeze"
            and dom_status == "explicit_bound"
        ):
            raise ValueError(
                f"{c_ctx}.domain_assignment_status cannot be 'explicit_bound' when "
                f"top-level domain_decomposition_policy.policy_status is "
                f"'unresolved_pending_freeze'."
            )
        domains, unresolved_dom_reason = _validate_structural_domains(
            cand.get("structural_domains"),
            owner_id=target_id,
            context=c_ctx,
            domain_assignment_status=dom_status,
            unresolved_domain_reason=cand.get("unresolved_domain_reason"),
            chain_pos_maps_by_id=chain_pos_maps_by_id,
            global_structural_chain_ids=global_structural_chain_ids,
            global_domain_ids=global_domain_ids,
            forbidden_non_coord_hashes=forbidden_non_coord_hashes,
        )
        if dom_status == "unresolved_pending_freeze":
            candidate_unresolved_domains.append(target_id)

        c_eligible = sum(
            1 for ch in chains if ch["mmseqs2_sequence_screen_eligible"]
        )
        c_short = len(chains) - c_eligible
        candidate_total_chains += len(chains)
        candidate_seq_eligible_chains += c_eligible
        candidate_short_chains += c_short
        candidate_total_domains += len(domains)

        normalized_candidates.append(
            {
                "target_id": target_id,
                "accession": accession,
                "tier_id": tier_id,
                "parent_model_sha256": model_sha,
                "parent_model_coverage": cand_coverage,
                "polymer_chains": chains,
                "domain_assignment_status": dom_status,
                "unresolved_domain_reason": unresolved_dom_reason,
                "structural_domains": domains,
            }
        )

    # Check that no candidate target_id embeds any other candidate accession now that all are known.
    for cand in normalized_candidates:
        t_upper = cand["target_id"].upper()
        for other_acc in seen_candidate_accessions:
            if other_acc != cand["accession"] and other_acc in _TOKEN_SPLIT_RE.split(
                t_upper
            ):
                raise ValueError(
                    f"Candidate target_id {cand['target_id']!r} embeds another "
                    f"candidate's accession {other_acc!r}."
                )

    dev_entries_by_acc: dict[str, dict[str, Any]] = {}
    seen_dev_accessions: set[str] = set()
    dev_unresolved_references: list[str] = []
    dev_unresolved_domains: list[str] = []

    dev_total_chains = 0
    dev_seq_eligible_chains = 0
    dev_short_chains = 0
    dev_total_domains = 0

    r2_policy = dev_ref_policy["round2_reference_policy"]
    onesar_policy = dev_ref_policy["onesar_reference_policy"]

    for idx, dev_item in enumerate(raw_dev_entries):
        d_ctx = f"development_exclusions[{idx}]"
        if not isinstance(dev_item, Mapping):
            raise ValueError(f"{d_ctx} must be a mapping.")
        _assert_no_forged_dedup_claims(dev_item, context=d_ctx)
        unknown = set(dev_item.keys()) - _DEV_ENTRY_ALLOWED_KEYS
        if unknown:
            raise ValueError(f"Unsupported keys in {d_ctx}: {sorted(unknown)}.")
        missing = _DEV_ENTRY_REQUIRED_KEYS - set(dev_item.keys())
        if missing:
            raise ValueError(f"Missing required keys in {d_ctx}: {sorted(missing)}.")

        acc = validate_pdb_accession(
            dev_item.get("accession"), field_name=f"{d_ctx}.accession"
        )
        if dev_item.get("accession") != acc:
            raise ValueError(
                f"{d_ctx}.accession must be uppercase, got {dev_item.get('accession')!r}."
            )
        if acc in seen_dev_accessions:
            raise ValueError(
                f"Duplicate development exclusion accession {acc!r} at {d_ctx}."
            )
        if acc not in excluded_accessions_set:
            raise ValueError(
                f"{d_ctx}.accession {acc!r} is not in the authoritative 23-accession "
                f"Stage 2 development exclusion manifest."
            )
        seen_dev_accessions.add(acc)

        expected_group = (
            "case_study_1sar_separate_accession_exclusion"
            if acc == ONESAR_ACCESSION
            else "negative_control_round2_enrolled"
        )
        excl_group = validate_non_empty_str(
            dev_item.get("exclusion_group"),
            field_name=f"{d_ctx}.exclusion_group",
        )
        if excl_group != expected_group:
            raise ValueError(
                f"{d_ctx}.exclusion_group for {acc!r} must be {expected_group!r}, "
                f"got {excl_group!r}."
            )

        ref_status = validate_non_empty_str(
            dev_item.get("reference_binding_status"),
            field_name=f"{d_ctx}.reference_binding_status",
        )
        if ref_status not in ALLOWED_BINDING_POLICY_STATUSES:
            raise ValueError(
                f"{d_ctx}.reference_binding_status must be one of "
                f"{sorted(ALLOWED_BINDING_POLICY_STATUSES)}, got {ref_status!r}."
            )

        raw_coord_shas = dev_item.get("declared_coordinate_sha256s")
        if not isinstance(raw_coord_shas, list):
            raise ValueError(
                f"{d_ctx}.declared_coordinate_sha256s must be a list."
            )
        declared_coord_shas: list[str] = []
        seen_coord_shas: set[str] = set()
        for s_idx, raw_sha in enumerate(raw_coord_shas):
            checked_sha = validate_sha256(
                raw_sha,
                field_name=f"{d_ctx}.declared_coordinate_sha256s[{s_idx}]",
            )
            if checked_sha in seen_coord_shas:
                raise ValueError(
                    f"Duplicate coordinate SHA-256 {checked_sha} in "
                    f"{d_ctx}.declared_coordinate_sha256s."
                )
            seen_coord_shas.add(checked_sha)
            declared_coord_shas.append(checked_sha)

        raw_1sar_roles = dev_item.get("selected_1sar_subject_roles")
        raw_unref_reason = dev_item.get("unresolved_reference_reason")

        if acc == ONESAR_ACCESSION:
            if raw_1sar_roles is None or not isinstance(raw_1sar_roles, list):
                raise ValueError(
                    f"{d_ctx}.selected_1sar_subject_roles must be an explicit list for 1SAR."
                )
            norm_1sar_roles: list[str] = []
            for r_idx, r_val in enumerate(raw_1sar_roles):
                r_str = validate_non_empty_str(
                    r_val,
                    field_name=f"{d_ctx}.selected_1sar_subject_roles[{r_idx}]",
                )
                if r_str not in ALLOWED_ONESAR_COORDINATE_SUBJECT_ROLES:
                    raise ValueError(
                        f"{d_ctx}.selected_1sar_subject_roles[{r_idx}] invalid role {r_str!r}."
                    )
                norm_1sar_roles.append(r_str)

            if ref_status == "explicit_bound":
                if onesar_policy["policy_status"] != "explicit_bound":
                    raise ValueError(
                        f"{d_ctx}.reference_binding_status cannot be 'explicit_bound' "
                        f"when onesar_reference_policy.policy_status is "
                        f"{onesar_policy['policy_status']!r}."
                    )
                if len(norm_1sar_roles) > 1 or len(declared_coord_shas) > 1:
                    raise ValueError(
                        f"{d_ctx} for 1SAR supports only a single bound coordinate "
                        f"subject role and hash in the accession-owned inventory "
                        f"schema ({DEDUP_INVENTORY_INPUT_SCHEMA}, where polymer_chains "
                        f"and structural_domains are keyed by '1SAR:<chain_id>' "
                        f"without per-model ownership); got roles={norm_1sar_roles} "
                        f"and declared_coordinate_sha256s={declared_coord_shas}. "
                        f"Multiple bound 1SAR coordinate models require separate "
                        f"role/hash-owned chain and domain inventories or "
                        f"reference_binding_status='unresolved_pending_freeze'."
                    )
                if norm_1sar_roles != onesar_policy["selected_subject_roles"]:
                    raise ValueError(
                        f"{d_ctx}.selected_1sar_subject_roles {norm_1sar_roles} must match "
                        f"onesar_reference_policy.selected_subject_roles "
                        f"{onesar_policy['selected_subject_roles']}."
                    )
                expected_1sar_shas = [
                    auth_coord_hashes_by_acc[ONESAR_ACCESSION][f"1sar_{role}"]
                    for role in norm_1sar_roles
                ]
                if declared_coord_shas != expected_1sar_shas:
                    raise ValueError(
                        f"{d_ctx}.declared_coordinate_sha256s {declared_coord_shas} "
                        f"do not match committed 1SAR coordinate hashes {expected_1sar_shas} "
                        f"for roles {norm_1sar_roles}."
                    )
                if raw_unref_reason is not None:
                    raise ValueError(
                        f"{d_ctx}.unresolved_reference_reason must be None when "
                        f"reference_binding_status is 'explicit_bound'."
                    )
                unref_reason = None
            else:
                if norm_1sar_roles:
                    raise ValueError(
                        f"{d_ctx}.selected_1sar_subject_roles must be [] when 1SAR "
                        f"reference_binding_status is 'unresolved_pending_freeze' "
                        f"(do not choose a 1SAR model when unresolved)."
                    )
                if declared_coord_shas:
                    raise ValueError(
                        f"{d_ctx}.declared_coordinate_sha256s must be [] when 1SAR "
                        f"reference_binding_status is 'unresolved_pending_freeze'."
                    )
                unref_reason = validate_non_empty_str(
                    raw_unref_reason,
                    field_name=f"{d_ctx}.unresolved_reference_reason",
                )
                dev_unresolved_references.append(acc)
        else:
            if raw_1sar_roles is not None:
                raise ValueError(
                    f"{d_ctx}.selected_1sar_subject_roles is only permitted for '1SAR', "
                    f"not {acc!r}."
                )
            norm_1sar_roles = None
            if ref_status == "explicit_bound":
                if r2_policy["policy_status"] != "explicit_bound":
                    raise ValueError(
                        f"{d_ctx}.reference_binding_status cannot be 'explicit_bound' "
                        f"when round2_reference_policy.policy_status is "
                        f"{r2_policy['policy_status']!r}."
                    )
                expected_role_key = (
                    "round2_model"
                    if r2_policy["coordinate_hash_role"] == "model"
                    else "round2_structural_mmcif_not_ligand_restraint_cif"
                )
                expected_r2_sha = auth_coord_hashes_by_acc[acc][expected_role_key]
                if declared_coord_shas != [expected_r2_sha]:
                    raise ValueError(
                        f"{d_ctx}.declared_coordinate_sha256s for {acc!r} must be "
                        f"[{expected_r2_sha!r}] for role {expected_role_key!r}, "
                        f"got {declared_coord_shas}."
                    )
                if raw_unref_reason is not None:
                    raise ValueError(
                        f"{d_ctx}.unresolved_reference_reason must be None when "
                        f"reference_binding_status is 'explicit_bound'."
                    )
                unref_reason = None
            else:
                allowed_acc_shas = set(auth_coord_hashes_by_acc[acc].values())
                for s_val in declared_coord_shas:
                    if s_val not in allowed_acc_shas:
                        raise ValueError(
                            f"{d_ctx}.declared_coordinate_sha256s contains hash {s_val} "
                            f"not belonging to coordinate artifacts of {acc!r}."
                        )
                unref_reason = validate_non_empty_str(
                    raw_unref_reason,
                    field_name=f"{d_ctx}.unresolved_reference_reason",
                )
                dev_unresolved_references.append(acc)

        dev_coverage = _validate_coverage_attestation(
            dev_item.get("parent_model_coverage"),
            field_name=f"{d_ctx}.parent_model_coverage",
            default=(
                "unassessed"
                if ref_status == "unresolved_pending_freeze"
                else parent_model_coverage_attestation
            ),
        )

        chains, chain_pos_maps_by_id = _validate_polymer_chains(
            dev_item.get("polymer_chains"),
            owner_id=acc,
            context=d_ctx,
            allow_empty=(ref_status == "unresolved_pending_freeze"),
            global_structural_chain_ids=global_structural_chain_ids,
            global_domain_ids=global_domain_ids,
            forbidden_non_coord_hashes=forbidden_non_coord_hashes,
        )
        if ref_status == "unresolved_pending_freeze" and len(chains) > 0:
            raise ValueError(
                f"{d_ctx}.polymer_chains must be empty [] when "
                f"reference_binding_status is 'unresolved_pending_freeze'."
            )

        dom_status = validate_non_empty_str(
            dev_item.get("domain_assignment_status"),
            field_name=f"{d_ctx}.domain_assignment_status",
        )
        if ref_status == "unresolved_pending_freeze" and dom_status == "explicit_bound":
            raise ValueError(
                f"{d_ctx}.domain_assignment_status cannot be 'explicit_bound' when "
                f"reference_binding_status is 'unresolved_pending_freeze'."
            )
        if (
            domain_policy["policy_status"] == "unresolved_pending_freeze"
            and dom_status == "explicit_bound"
        ):
            raise ValueError(
                f"{d_ctx}.domain_assignment_status cannot be 'explicit_bound' when "
                f"top-level domain_decomposition_policy.policy_status is "
                f"'unresolved_pending_freeze'."
            )
        domains, unresolved_dom_reason = _validate_structural_domains(
            dev_item.get("structural_domains"),
            owner_id=acc,
            context=d_ctx,
            domain_assignment_status=dom_status,
            unresolved_domain_reason=dev_item.get("unresolved_domain_reason"),
            chain_pos_maps_by_id=chain_pos_maps_by_id,
            global_structural_chain_ids=global_structural_chain_ids,
            global_domain_ids=global_domain_ids,
            forbidden_non_coord_hashes=forbidden_non_coord_hashes,
        )
        if dom_status == "unresolved_pending_freeze":
            dev_unresolved_domains.append(acc)

        d_eligible = sum(
            1 for ch in chains if ch["mmseqs2_sequence_screen_eligible"]
        )
        d_short = len(chains) - d_eligible
        dev_total_chains += len(chains)
        dev_seq_eligible_chains += d_eligible
        dev_short_chains += d_short
        dev_total_domains += len(domains)

        dev_record: dict[str, Any] = {
            "accession": acc,
            "exclusion_group": excl_group,
            "reference_binding_status": ref_status,
            "unresolved_reference_reason": unref_reason,
            "declared_coordinate_sha256s": declared_coord_shas,
            "parent_model_coverage": dev_coverage,
            "polymer_chains": chains,
            "domain_assignment_status": dom_status,
            "unresolved_domain_reason": unresolved_dom_reason,
            "structural_domains": domains,
        }
        if acc == ONESAR_ACCESSION:
            dev_record["selected_1sar_subject_roles"] = norm_1sar_roles
        dev_entries_by_acc[acc] = dev_record

    missing_dev = sorted(excluded_accessions_set - seen_dev_accessions)
    if missing_dev:
        raise ValueError(
            f"Missing required Stage 2 development exclusion accessions in "
            f"development_exclusions: {missing_dev}."
        )

    ordered_dev_records = [
        dev_entries_by_acc[acc] for acc in excluded_accessions_order
    ]

    domain_policy_unresolved = (
        domain_policy["policy_status"] != "explicit_bound"
    )
    r2_policy_unresolved = r2_policy["policy_status"] != "explicit_bound"
    onesar_policy_unresolved = (
        onesar_policy["policy_status"] != "explicit_bound"
    )
    has_unresolved_bindings = bool(
        domain_policy_unresolved
        or r2_policy_unresolved
        or onesar_policy_unresolved
        or candidate_unresolved_domains
        or dev_unresolved_references
        or dev_unresolved_domains
    )

    total_chains = candidate_total_chains + dev_total_chains
    total_seq_eligible = candidate_seq_eligible_chains + dev_seq_eligible_chains
    total_short_chains = candidate_short_chains + dev_short_chains
    total_domains = candidate_total_domains + dev_total_domains

    source_pins = copy.deepcopy(DEDUP_SOURCE_PINS)
    source_pins["bound_exclusions_receipt_sha256"] = authoritative_exclusions[
        "bound_exclusions_receipt_sha256"
    ]

    receipt_payload: dict[str, Any] = {
        "schema": DEDUP_INVENTORY_RECEIPT_SCHEMA,
        "stage3_status": "dedup_inventory_source_attested_not_screened_not_enrolled",
        "inventory_source_kind": inventory_source_kind,
        "raw_inventory_sha256": raw_inventory_sha256,
        "canonical_inventory_sha256": canonical_inventory_sha256,
        "synthetic_fixture": synthetic_fixture,
        "coverage_and_verification_scope": {
            "parent_model_coverage_attestation": parent_model_coverage_attestation,
            "parent_model_coverage_verified": False,
            "inventory_completeness_verified": False,
            "residue_position_map_verified": False,
            "mmseqs2_screen_executed": False,
            "usalign_screen_executed": False,
            "cartesian_pair_products_built": False,
            "cohort_disjointness_verified": False,
        },
        "source_pins": source_pins,
        "u02_policy_parameters": copy.deepcopy(U02_POLICY_PARAMETERS),
        "domain_decomposition_policy": domain_policy,
        "development_reference_policy": dev_ref_policy,
        "unresolved_bindings": {
            "has_unresolved_bindings": has_unresolved_bindings,
            "domain_decomposition_policy_unresolved": domain_policy_unresolved,
            "round2_reference_policy_unresolved": r2_policy_unresolved,
            "onesar_reference_policy_unresolved": onesar_policy_unresolved,
            "candidate_targets_with_unresolved_domains": sorted(
                candidate_unresolved_domains
            ),
            "development_exclusions_with_unresolved_references": sorted(
                dev_unresolved_references
            ),
            "development_exclusions_with_unresolved_domains": sorted(
                dev_unresolved_domains
            ),
        },
        "counts": {
            "candidate_target_count": len(normalized_candidates),
            "development_exclusion_count": TOTAL_EXCLUDED_ACCESSIONS,
            "round2_development_exclusion_count": ROUND2_EXPECTED_COUNT,
            "onesar_development_exclusion_count": ONESAR_EXPECTED_COUNT,
            "candidate_total_polymer_chains": candidate_total_chains,
            "candidate_sequence_eligible_chains_ge_25": candidate_seq_eligible_chains,
            "candidate_short_chains_lt_25_structural_only": candidate_short_chains,
            "candidate_structural_chains_retained": candidate_total_chains,
            "candidate_declared_domains": candidate_total_domains,
            "development_total_polymer_chains": dev_total_chains,
            "development_sequence_eligible_chains_ge_25": dev_seq_eligible_chains,
            "development_short_chains_lt_25_structural_only": dev_short_chains,
            "development_structural_chains_retained": dev_total_chains,
            "development_declared_domains": dev_total_domains,
            "total_polymer_chains": total_chains,
            "total_sequence_eligible_chains_ge_25": total_seq_eligible,
            "total_short_chains_lt_25_structural_only": total_short_chains,
            "total_structural_chains_retained": total_chains,
            "total_declared_domains": total_domains,
        },
        "candidate_targets": normalized_candidates,
        "development_exclusions": ordered_dev_records,
        "sequence_fold_dedup_verified": False,
        "registration_status": REGISTRATION_STATUS,
    }
    stamped = stamp_result_free_receipt(receipt_payload)
    stamped["dedup_inventory_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


_PLAN_RECEIPT_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "stage3_status",
        "comparison_plan_status",
        "domain_comparison_plan_status",
        "inventory_source_kind",
        "raw_inventory_sha256",
        "canonical_inventory_sha256",
        "dedup_inventory_receipt_sha256",
        "synthetic_fixture",
        "coverage_and_verification_scope",
        "operational_bounds",
        "source_pins",
        "u02_policy_parameters",
        "domain_decomposition_policy",
        "development_reference_policy",
        "unresolved_bindings",
        "counts",
        "product_set_digests",
        "target_to_development_pairs",
        "in_cohort_target_pairs",
        "mmseqs2_sequence_comparisons",
        "usalign_chain_chain_comparisons",
        "usalign_domain_domain_comparisons",
        "sequence_fold_dedup_verified",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "selected_identifier",
        "dedup_pair_plan_receipt_sha256",
    }
)


def _compute_and_check_pair_plan_sizes(
    bound_inventory: Mapping[str, Any],
) -> dict[str, int]:
    """Compute exact Cartesian comparison counts before allocation and enforce operational bounds."""
    unresolved = bound_inventory["unresolved_bindings"]
    if (
        unresolved["round2_reference_policy_unresolved"]
        or unresolved["onesar_reference_policy_unresolved"]
        or unresolved["development_exclusions_with_unresolved_references"]
    ):
        raise ValueError(
            "Cannot derive Stage 3 dedup comparison plan while development_exclusions "
            "have unresolved reference bindings: "
            f"round2_unresolved={unresolved['round2_reference_policy_unresolved']}, "
            f"onesar_unresolved={unresolved['onesar_reference_policy_unresolved']}, "
            f"unresolved_accessions={unresolved['development_exclusions_with_unresolved_references']}."
        )

    candidates: Sequence[Mapping[str, Any]] = bound_inventory["candidate_targets"]
    dev_entries: Sequence[Mapping[str, Any]] = bound_inventory[
        "development_exclusions"
    ]

    n_cand = len(candidates)
    n_dev = len(dev_entries)
    if n_cand < 1 or n_cand > MAX_PLAN_CANDIDATE_TARGETS:
        raise ValueError(
            f"candidate_targets count ({n_cand}) exceeds operational bound "
            f"1..{MAX_PLAN_CANDIDATE_TARGETS} (MAX_PLAN_CANDIDATE_TARGETS={MAX_PLAN_CANDIDATE_TARGETS}); "
            f"refusing to allocate oversized comparison plan without scientific filtering."
        )
    if n_dev != EXPECTED_PLAN_DEVELOPMENT_EXCLUSIONS:
        raise ValueError(
            f"development_exclusions count ({n_dev}) must equal "
            f"{EXPECTED_PLAN_DEVELOPMENT_EXCLUSIONS}."
        )

    cand_total_chains_by_idx: list[int] = []
    cand_elig_chains_by_idx: list[int] = []
    cand_domains_by_idx: list[int] = []

    for cand in candidates:
        t_id = cand["target_id"]
        c_chains = cand["polymer_chains"]
        c_doms = cand["structural_domains"]
        if len(c_chains) > MAX_PLAN_CHAINS_PER_OWNER:
            raise ValueError(
                f"Candidate {t_id!r} polymer_chains count ({len(c_chains)}) exceeds "
                f"operational bound MAX_PLAN_CHAINS_PER_OWNER ({MAX_PLAN_CHAINS_PER_OWNER})."
            )
        if len(c_doms) > MAX_PLAN_DOMAINS_PER_OWNER:
            raise ValueError(
                f"Candidate {t_id!r} structural_domains count ({len(c_doms)}) exceeds "
                f"operational bound MAX_PLAN_DOMAINS_PER_OWNER ({MAX_PLAN_DOMAINS_PER_OWNER})."
            )
        cand_total_chains_by_idx.append(len(c_chains))
        cand_elig_chains_by_idx.append(
            sum(1 for ch in c_chains if ch["mmseqs2_sequence_screen_eligible"])
        )
        cand_domains_by_idx.append(len(c_doms))

    dev_total_chains_by_idx: list[int] = []
    dev_elig_chains_by_idx: list[int] = []
    dev_domains_by_idx: list[int] = []

    for dev in dev_entries:
        acc = dev["accession"]
        d_chains = dev["polymer_chains"]
        d_doms = dev["structural_domains"]
        if len(d_chains) > MAX_PLAN_CHAINS_PER_OWNER:
            raise ValueError(
                f"Development exclusion {acc!r} polymer_chains count ({len(d_chains)}) "
                f"exceeds operational bound MAX_PLAN_CHAINS_PER_OWNER ({MAX_PLAN_CHAINS_PER_OWNER})."
            )
        if len(d_doms) > MAX_PLAN_DOMAINS_PER_OWNER:
            raise ValueError(
                f"Development exclusion {acc!r} structural_domains count ({len(d_doms)}) "
                f"exceeds operational bound MAX_PLAN_DOMAINS_PER_OWNER ({MAX_PLAN_DOMAINS_PER_OWNER})."
            )
        dev_total_chains_by_idx.append(len(d_chains))
        dev_elig_chains_by_idx.append(
            sum(1 for ch in d_chains if ch["mmseqs2_sequence_screen_eligible"])
        )
        dev_domains_by_idx.append(len(d_doms))

    target_to_dev_accession_pairs = n_cand * n_dev
    in_cohort_accession_pairs = (n_cand * (n_cand - 1)) // 2
    total_accession_pairs = (
        target_to_dev_accession_pairs + in_cohort_accession_pairs
    )

    if target_to_dev_accession_pairs > MAX_TARGET_TO_DEV_ACCESSION_PAIRS:
        raise ValueError(
            f"Pre-allocation target_to_development_pairs count "
            f"({target_to_dev_accession_pairs}) exceeds operational bound "
            f"({MAX_TARGET_TO_DEV_ACCESSION_PAIRS})."
        )
    if in_cohort_accession_pairs > MAX_IN_COHORT_ACCESSION_PAIRS:
        raise ValueError(
            f"Pre-allocation in_cohort_target_pairs count "
            f"({in_cohort_accession_pairs}) exceeds operational bound "
            f"({MAX_IN_COHORT_ACCESSION_PAIRS})."
        )

    sum_cand_elig = sum(cand_elig_chains_by_idx)
    sum_dev_elig = sum(dev_elig_chains_by_idx)
    sum_cand_chains = sum(cand_total_chains_by_idx)
    sum_dev_chains = sum(dev_total_chains_by_idx)
    sum_cand_domains = sum(cand_domains_by_idx)
    sum_dev_domains = sum(dev_domains_by_idx)

    t2d_elig_chain_pairs = sum_cand_elig * sum_dev_elig
    inc_elig_chain_pairs = 0
    for i in range(n_cand):
        for k in range(i + 1, n_cand):
            inc_elig_chain_pairs += (
                cand_elig_chains_by_idx[i] * cand_elig_chains_by_idx[k]
            )
    total_elig_chain_pairs = t2d_elig_chain_pairs + inc_elig_chain_pairs

    mmseqs2_primary_bidirectional_count = total_elig_chain_pairs
    mmseqs2_domain_guard_ltr_count = total_elig_chain_pairs
    mmseqs2_domain_guard_rtl_count = total_elig_chain_pairs
    mmseqs2_domain_guard_total_count = 2 * total_elig_chain_pairs
    mmseqs2_total_count = 3 * total_elig_chain_pairs

    if mmseqs2_total_count > MAX_MMSEQS2_SEQUENCE_COMPARISONS:
        raise ValueError(
            f"Pre-allocation mmseqs2_sequence_comparisons count ({mmseqs2_total_count}) "
            f"exceeds operational bound MAX_MMSEQS2_SEQUENCE_COMPARISONS "
            f"({MAX_MMSEQS2_SEQUENCE_COMPARISONS})."
        )

    usalign_cc_t2d_count = sum_cand_chains * sum_dev_chains
    usalign_cc_inc_count = 0
    for i in range(n_cand):
        for k in range(i + 1, n_cand):
            usalign_cc_inc_count += (
                cand_total_chains_by_idx[i] * cand_total_chains_by_idx[k]
            )
    usalign_cc_total_count = usalign_cc_t2d_count + usalign_cc_inc_count

    if usalign_cc_total_count > MAX_USALIGN_CHAIN_CHAIN_COMPARISONS:
        raise ValueError(
            f"Pre-allocation usalign_chain_chain_comparisons count ({usalign_cc_total_count}) "
            f"exceeds operational bound MAX_USALIGN_CHAIN_CHAIN_COMPARISONS "
            f"({MAX_USALIGN_CHAIN_CHAIN_COMPARISONS})."
        )

    usalign_dd_t2d_count = sum_cand_domains * sum_dev_domains
    usalign_dd_inc_count = 0
    for i in range(n_cand):
        for k in range(i + 1, n_cand):
            usalign_dd_inc_count += (
                cand_domains_by_idx[i] * cand_domains_by_idx[k]
            )
    usalign_dd_total_count = usalign_dd_t2d_count + usalign_dd_inc_count

    if usalign_dd_total_count > MAX_USALIGN_DOMAIN_DOMAIN_COMPARISONS:
        raise ValueError(
            f"Pre-allocation usalign_domain_domain_comparisons count ({usalign_dd_total_count}) "
            f"exceeds operational bound MAX_USALIGN_DOMAIN_DOMAIN_COMPARISONS "
            f"({MAX_USALIGN_DOMAIN_DOMAIN_COMPARISONS})."
        )

    total_comparison_products = (
        mmseqs2_total_count + usalign_cc_total_count + usalign_dd_total_count
    )
    if total_comparison_products > MAX_TOTAL_COMPARISON_PRODUCTS:
        raise ValueError(
            f"Pre-allocation total_comparison_products count ({total_comparison_products}) "
            f"exceeds operational bound MAX_TOTAL_COMPARISON_PRODUCTS "
            f"({MAX_TOTAL_COMPARISON_PRODUCTS})."
        )

    return {
        "target_to_development_accession_pairs": target_to_dev_accession_pairs,
        "in_cohort_accession_pairs": in_cohort_accession_pairs,
        "total_accession_pairs": total_accession_pairs,
        "target_to_development_eligible_chain_pairs": t2d_elig_chain_pairs,
        "in_cohort_eligible_chain_pairs": inc_elig_chain_pairs,
        "total_eligible_chain_pairs": total_elig_chain_pairs,
        "mmseqs2_primary_bidirectional_comparisons": mmseqs2_primary_bidirectional_count,
        "mmseqs2_domain_coverage_guard_left_to_right_comparisons": mmseqs2_domain_guard_ltr_count,
        "mmseqs2_domain_coverage_guard_right_to_left_comparisons": mmseqs2_domain_guard_rtl_count,
        "mmseqs2_domain_coverage_guard_comparisons": mmseqs2_domain_guard_total_count,
        "mmseqs2_sequence_comparisons": mmseqs2_total_count,
        "usalign_chain_chain_target_to_development_comparisons": usalign_cc_t2d_count,
        "usalign_chain_chain_in_cohort_comparisons": usalign_cc_inc_count,
        "usalign_chain_chain_comparisons": usalign_cc_total_count,
        "usalign_domain_domain_target_to_development_comparisons": usalign_dd_t2d_count,
        "usalign_domain_domain_in_cohort_comparisons": usalign_dd_inc_count,
        "usalign_domain_domain_comparisons": usalign_dd_total_count,
        "usalign_chain_domain_comparisons": 0,
        "total_comparison_products": total_comparison_products,
    }


def _build_mmseqs2_comparison_records_for_chain_pair(
    *,
    pair_scope: str,
    left_owner_id: str,
    left_accession: str,
    left_chain: Mapping[str, Any],
    right_owner_id: str,
    right_accession: str,
    right_chain: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Expand an eligible (left_chain, right_chain) pair into the 3 U02 MMseqs2 comparisons."""
    left_sc_id = str(left_chain["structural_chain_id"])
    right_sc_id = str(right_chain["structural_chain_id"])

    mmseqs_params = U02_POLICY_PARAMETERS["mmseqs2_sequence_screen"]
    primary_cfg = mmseqs_params["primary_bidirectional_mode"]
    guard_cfg = mmseqs_params["domain_coverage_guard_mode"]

    records: list[dict[str, Any]] = []

    # 1. Primary bidirectional coverage screen (--min-seq-id 0.30 -c 0.80 --cov-mode 0)
    primary_key = [
        "mmseqs2_sequence",
        pair_scope,
        "primary_bidirectional",
        "bidirectional",
        left_sc_id,
        right_sc_id,
        left_sc_id,
        right_sc_id,
    ]
    records.append(
        {
            "comparison_key": primary_key,
            "pair_scope": pair_scope,
            "comparison_level": "polymer_chain_sequence",
            "screen_mode": "primary_bidirectional",
            "direction": "bidirectional",
            "left_owner_id": left_owner_id,
            "left_accession": left_accession,
            "left_chain_id": str(left_chain["chain_id"]),
            "left_structural_chain_id": left_sc_id,
            "left_sequence_length": int(left_chain["sequence_length"]),
            "left_sequence_sha256": str(left_chain["sequence_sha256"]),
            "right_owner_id": right_owner_id,
            "right_accession": right_accession,
            "right_chain_id": str(right_chain["chain_id"]),
            "right_structural_chain_id": right_sc_id,
            "right_sequence_length": int(right_chain["sequence_length"]),
            "right_sequence_sha256": str(right_chain["sequence_sha256"]),
            "query_owner_id": left_owner_id,
            "query_accession": left_accession,
            "query_chain_id": str(left_chain["chain_id"]),
            "query_structural_chain_id": left_sc_id,
            "query_sequence_length": int(left_chain["sequence_length"]),
            "query_sequence_sha256": str(left_chain["sequence_sha256"]),
            "target_owner_id": right_owner_id,
            "target_accession": right_accession,
            "target_chain_id": str(right_chain["chain_id"]),
            "target_structural_chain_id": right_sc_id,
            "target_sequence_length": int(right_chain["sequence_length"]),
            "target_sequence_sha256": str(right_chain["sequence_sha256"]),
            "min_seq_id": float(primary_cfg["min_seq_id"]),
            "coverage": float(primary_cfg["coverage"]),
            "cov_mode": int(primary_cfg["cov_mode"]),
            "cli_flags": str(primary_cfg["cli_flags"]),
        }
    )

    # 2. Domain-coverage guard mode (--min-seq-id 0.30 -c 0.50 --cov-mode 1) in BOTH directions
    for direction, q_owner, q_acc, q_ch, t_owner, t_acc, t_ch in (
        (
            "left_to_right",
            left_owner_id,
            left_accession,
            left_chain,
            right_owner_id,
            right_accession,
            right_chain,
        ),
        (
            "right_to_left",
            right_owner_id,
            right_accession,
            right_chain,
            left_owner_id,
            left_accession,
            left_chain,
        ),
    ):
        q_sc_id = str(q_ch["structural_chain_id"])
        t_sc_id = str(t_ch["structural_chain_id"])
        guard_key = [
            "mmseqs2_sequence",
            pair_scope,
            "domain_coverage_guard",
            direction,
            left_sc_id,
            right_sc_id,
            q_sc_id,
            t_sc_id,
        ]
        records.append(
            {
                "comparison_key": guard_key,
                "pair_scope": pair_scope,
                "comparison_level": "polymer_chain_sequence",
                "screen_mode": "domain_coverage_guard",
                "direction": direction,
                "left_owner_id": left_owner_id,
                "left_accession": left_accession,
                "left_chain_id": str(left_chain["chain_id"]),
                "left_structural_chain_id": left_sc_id,
                "left_sequence_length": int(left_chain["sequence_length"]),
                "left_sequence_sha256": str(left_chain["sequence_sha256"]),
                "right_owner_id": right_owner_id,
                "right_accession": right_accession,
                "right_chain_id": str(right_chain["chain_id"]),
                "right_structural_chain_id": right_sc_id,
                "right_sequence_length": int(right_chain["sequence_length"]),
                "right_sequence_sha256": str(right_chain["sequence_sha256"]),
                "query_owner_id": q_owner,
                "query_accession": q_acc,
                "query_chain_id": str(q_ch["chain_id"]),
                "query_structural_chain_id": q_sc_id,
                "query_sequence_length": int(q_ch["sequence_length"]),
                "query_sequence_sha256": str(q_ch["sequence_sha256"]),
                "target_owner_id": t_owner,
                "target_accession": t_acc,
                "target_chain_id": str(t_ch["chain_id"]),
                "target_structural_chain_id": t_sc_id,
                "target_sequence_length": int(t_ch["sequence_length"]),
                "target_sequence_sha256": str(t_ch["sequence_sha256"]),
                "min_seq_id": float(guard_cfg["min_seq_id"]),
                "coverage": float(guard_cfg["coverage"]),
                "cov_mode": int(guard_cfg["cov_mode"]),
                "cli_flags": str(guard_cfg["cli_flags"]),
            }
        )

    return records


def _build_usalign_chain_chain_record(
    *,
    pair_scope: str,
    left_owner_id: str,
    left_accession: str,
    left_chain: Mapping[str, Any],
    right_owner_id: str,
    right_accession: str,
    right_chain: Mapping[str, Any],
) -> dict[str, Any]:
    left_sc_id = str(left_chain["structural_chain_id"])
    right_sc_id = str(right_chain["structural_chain_id"])
    max_tm = float(
        U02_POLICY_PARAMETERS["usalign_structural_screen"][
            "max_allowed_tm_score_exclusive"
        ]
    )
    return {
        "comparison_key": [
            "usalign_chain_chain",
            pair_scope,
            "chain_chain",
            left_sc_id,
            right_sc_id,
        ],
        "pair_scope": pair_scope,
        "comparison_level": "chain_chain",
        "left_owner_id": left_owner_id,
        "left_accession": left_accession,
        "left_chain_id": str(left_chain["chain_id"]),
        "left_structural_chain_id": left_sc_id,
        "left_sequence_length": int(left_chain["sequence_length"]),
        "left_mmseqs2_sequence_screen_eligible": bool(
            left_chain["mmseqs2_sequence_screen_eligible"]
        ),
        "left_chain_coord_sha256": str(left_chain["chain_coord_sha256"]),
        "right_owner_id": right_owner_id,
        "right_accession": right_accession,
        "right_chain_id": str(right_chain["chain_id"]),
        "right_structural_chain_id": right_sc_id,
        "right_sequence_length": int(right_chain["sequence_length"]),
        "right_mmseqs2_sequence_screen_eligible": bool(
            right_chain["mmseqs2_sequence_screen_eligible"]
        ),
        "right_chain_coord_sha256": str(right_chain["chain_coord_sha256"]),
        "max_allowed_tm_score_exclusive": max_tm,
    }


def _build_usalign_domain_domain_record(
    *,
    pair_scope: str,
    left_owner_id: str,
    left_accession: str,
    left_domain: Mapping[str, Any],
    right_owner_id: str,
    right_accession: str,
    right_domain: Mapping[str, Any],
) -> dict[str, Any]:
    left_dom_id = str(left_domain["domain_id"])
    right_dom_id = str(right_domain["domain_id"])
    max_tm = float(
        U02_POLICY_PARAMETERS["usalign_structural_screen"][
            "max_allowed_tm_score_exclusive"
        ]
    )
    return {
        "comparison_key": [
            "usalign_domain_domain",
            pair_scope,
            "domain_domain",
            left_dom_id,
            right_dom_id,
        ],
        "pair_scope": pair_scope,
        "comparison_level": "domain_domain",
        "left_owner_id": left_owner_id,
        "left_accession": left_accession,
        "left_chain_id": str(left_domain["chain_id"]),
        "left_domain_id": left_dom_id,
        "left_domain_residue_count": int(left_domain["domain_residue_count"]),
        "left_domain_coord_sha256": str(left_domain["domain_coord_sha256"]),
        "left_boundary_method": str(left_domain["boundary_method"]),
        "right_owner_id": right_owner_id,
        "right_accession": right_accession,
        "right_chain_id": str(right_domain["chain_id"]),
        "right_domain_id": right_dom_id,
        "right_domain_residue_count": int(right_domain["domain_residue_count"]),
        "right_domain_coord_sha256": str(right_domain["domain_coord_sha256"]),
        "right_boundary_method": str(right_domain["boundary_method"]),
        "max_allowed_tm_score_exclusive": max_tm,
    }


def plan_dedup_comparisons(
    inventory_source: bytes | Mapping[str, Any],
    *,
    expected_inventory_sha256: str | None = None,
    dev_exclusions: bytes | str | Path | Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Derive the deterministic Stage 3 U02 comparison plan from a validated dedup inventory.

    Revalidates ``inventory_source`` and ``expected_inventory_sha256`` through
    :func:`bind_dedup_inventory`, computes exact product sizes before allocating
    against explicit operational bounds supporting up to 48 candidate targets and
    all 23 Stage 2 development exclusions, and expands:
    - Target-to-all-23-development accession pairs (``target_to_development_pairs``)
      and unordered in-cohort candidate accession pairs (``in_cohort_target_pairs``).
    - ``MMseqs2`` sequence comparisons (``mmseqs2_sequence_comparisons``) over
      polymer chains with ``sequence_length >= 25`` for both U02 screens:
      ``primary_bidirectional`` (``--min-seq-id 0.30 -c 0.80 --cov-mode 0``,
      ``direction='bidirectional'``) and ``domain_coverage_guard``
      (``--min-seq-id 0.30 -c 0.50 --cov-mode 1``, expanded in both
      ``direction='left_to_right'`` and ``direction='right_to_left'``).
    - Separate ``US-align`` structural comparison products at ``chain_chain``
      (``usalign_chain_chain_comparisons``, retaining short chains with
      ``sequence_length < 25``) and ``domain_domain``
      (``usalign_domain_domain_comparisons``, using only declared
      ``structural_domains`` without inventing ``chain_domain`` comparisons or
      domain boundaries).
    """
    _reject_extra_kwargs(extra_kwargs, context="plan_dedup_comparisons")
    if isinstance(inventory_source, Mapping):
        _assert_no_forged_dedup_claims(
            inventory_source, context="inventory_source"
        )
        normalized_inventory_source: bytes | Mapping[str, Any] = (
            canonical_json_bytes(inventory_source)
        )
    else:
        normalized_inventory_source = inventory_source

    bound_inventory = bind_dedup_inventory(
        normalized_inventory_source,
        expected_inventory_sha256=expected_inventory_sha256,
        dev_exclusions=dev_exclusions,
    )
    precomputed_sizes = _compute_and_check_pair_plan_sizes(bound_inventory)

    sorted_candidates = sorted(
        bound_inventory["candidate_targets"],
        key=lambda c: (str(c["accession"]), str(c["target_id"])),
    )
    sorted_dev_entries = sorted(
        bound_inventory["development_exclusions"],
        key=lambda d: str(d["accession"]),
    )

    target_to_development_pairs: list[dict[str, Any]] = []
    in_cohort_target_pairs: list[dict[str, Any]] = []
    mmseqs2_sequence_comparisons: list[dict[str, Any]] = []
    usalign_chain_chain_comparisons: list[dict[str, Any]] = []
    usalign_domain_domain_comparisons: list[dict[str, Any]] = []

    # 1. Target-to-all-23-development pairs and products
    for cand in sorted_candidates:
        c_tid = str(cand["target_id"])
        c_acc = str(cand["accession"])
        c_chains = sorted(
            cand["polymer_chains"],
            key=lambda ch: str(ch["structural_chain_id"]),
        )
        c_domains = sorted(
            cand["structural_domains"],
            key=lambda dm: str(dm["domain_id"]),
        )
        for dev in sorted_dev_entries:
            d_acc = str(dev["accession"])
            d_chains = sorted(
                dev["polymer_chains"],
                key=lambda ch: str(ch["structural_chain_id"]),
            )
            d_domains = sorted(
                dev["structural_domains"],
                key=lambda dm: str(dm["domain_id"]),
            )
            t2d_key = ["target_to_development", c_tid, c_acc, d_acc]
            target_to_development_pairs.append(
                {
                    "pair_scope": "target_to_development",
                    "pair_key": t2d_key,
                    "candidate_target_id": c_tid,
                    "candidate_accession": c_acc,
                    "candidate_tier_id": str(cand["tier_id"]),
                    "candidate_parent_model_sha256": str(
                        cand["parent_model_sha256"]
                    ),
                    "development_accession": d_acc,
                    "development_exclusion_group": str(dev["exclusion_group"]),
                    "development_reference_binding_status": str(
                        dev["reference_binding_status"]
                    ),
                    "development_declared_coordinate_sha256s": list(
                        dev["declared_coordinate_sha256s"]
                    ),
                }
            )

            for l_ch in c_chains:
                for r_ch in d_chains:
                    usalign_chain_chain_comparisons.append(
                        _build_usalign_chain_chain_record(
                            pair_scope="target_to_development",
                            left_owner_id=c_tid,
                            left_accession=c_acc,
                            left_chain=l_ch,
                            right_owner_id=d_acc,
                            right_accession=d_acc,
                            right_chain=r_ch,
                        )
                    )
                    if (
                        l_ch["mmseqs2_sequence_screen_eligible"]
                        and r_ch["mmseqs2_sequence_screen_eligible"]
                    ):
                        mmseqs2_sequence_comparisons.extend(
                            _build_mmseqs2_comparison_records_for_chain_pair(
                                pair_scope="target_to_development",
                                left_owner_id=c_tid,
                                left_accession=c_acc,
                                left_chain=l_ch,
                                right_owner_id=d_acc,
                                right_accession=d_acc,
                                right_chain=r_ch,
                            )
                        )

            for l_dom in c_domains:
                for r_dom in d_domains:
                    usalign_domain_domain_comparisons.append(
                        _build_usalign_domain_domain_record(
                            pair_scope="target_to_development",
                            left_owner_id=c_tid,
                            left_accession=c_acc,
                            left_domain=l_dom,
                            right_owner_id=d_acc,
                            right_accession=d_acc,
                            right_domain=r_dom,
                        )
                    )

    # 2. Unordered in-cohort candidate pairs and products
    for i in range(len(sorted_candidates)):
        left_cand = sorted_candidates[i]
        l_tid = str(left_cand["target_id"])
        l_acc = str(left_cand["accession"])
        l_chains = sorted(
            left_cand["polymer_chains"],
            key=lambda ch: str(ch["structural_chain_id"]),
        )
        l_domains = sorted(
            left_cand["structural_domains"],
            key=lambda dm: str(dm["domain_id"]),
        )
        for k in range(i + 1, len(sorted_candidates)):
            right_cand = sorted_candidates[k]
            r_tid = str(right_cand["target_id"])
            r_acc = str(right_cand["accession"])
            r_chains = sorted(
                right_cand["polymer_chains"],
                key=lambda ch: str(ch["structural_chain_id"]),
            )
            r_domains = sorted(
                right_cand["structural_domains"],
                key=lambda dm: str(dm["domain_id"]),
            )
            inc_key = ["in_cohort", l_tid, l_acc, r_tid, r_acc]
            in_cohort_target_pairs.append(
                {
                    "pair_scope": "in_cohort",
                    "pair_key": inc_key,
                    "left_target_id": l_tid,
                    "left_accession": l_acc,
                    "left_tier_id": str(left_cand["tier_id"]),
                    "left_parent_model_sha256": str(
                        left_cand["parent_model_sha256"]
                    ),
                    "right_target_id": r_tid,
                    "right_accession": r_acc,
                    "right_tier_id": str(right_cand["tier_id"]),
                    "right_parent_model_sha256": str(
                        right_cand["parent_model_sha256"]
                    ),
                }
            )

            for l_ch in l_chains:
                for r_ch in r_chains:
                    usalign_chain_chain_comparisons.append(
                        _build_usalign_chain_chain_record(
                            pair_scope="in_cohort",
                            left_owner_id=l_tid,
                            left_accession=l_acc,
                            left_chain=l_ch,
                            right_owner_id=r_tid,
                            right_accession=r_acc,
                            right_chain=r_ch,
                        )
                    )
                    if (
                        l_ch["mmseqs2_sequence_screen_eligible"]
                        and r_ch["mmseqs2_sequence_screen_eligible"]
                    ):
                        mmseqs2_sequence_comparisons.extend(
                            _build_mmseqs2_comparison_records_for_chain_pair(
                                pair_scope="in_cohort",
                                left_owner_id=l_tid,
                                left_accession=l_acc,
                                left_chain=l_ch,
                                right_owner_id=r_tid,
                                right_accession=r_acc,
                                right_chain=r_ch,
                            )
                        )

            for l_dom in l_domains:
                for r_dom in r_domains:
                    usalign_domain_domain_comparisons.append(
                        _build_usalign_domain_domain_record(
                            pair_scope="in_cohort",
                            left_owner_id=l_tid,
                            left_accession=l_acc,
                            left_domain=l_dom,
                            right_owner_id=r_tid,
                            right_accession=r_acc,
                            right_domain=r_dom,
                        )
                    )

    target_to_development_pairs.sort(key=lambda item: tuple(item["pair_key"]))
    in_cohort_target_pairs.sort(key=lambda item: tuple(item["pair_key"]))
    mmseqs2_sequence_comparisons.sort(
        key=lambda item: tuple(item["comparison_key"])
    )
    usalign_chain_chain_comparisons.sort(
        key=lambda item: tuple(item["comparison_key"])
    )
    usalign_domain_domain_comparisons.sort(
        key=lambda item: tuple(item["comparison_key"])
    )

    if (
        len(target_to_development_pairs)
        != precomputed_sizes["target_to_development_accession_pairs"]
    ):
        raise AssertionError("target_to_development_pairs count mismatch.")
    if (
        len(in_cohort_target_pairs)
        != precomputed_sizes["in_cohort_accession_pairs"]
    ):
        raise AssertionError("in_cohort_target_pairs count mismatch.")
    if (
        len(mmseqs2_sequence_comparisons)
        != precomputed_sizes["mmseqs2_sequence_comparisons"]
    ):
        raise AssertionError("mmseqs2_sequence_comparisons count mismatch.")
    if (
        len(usalign_chain_chain_comparisons)
        != precomputed_sizes["usalign_chain_chain_comparisons"]
    ):
        raise AssertionError("usalign_chain_chain_comparisons count mismatch.")
    if (
        len(usalign_domain_domain_comparisons)
        != precomputed_sizes["usalign_domain_domain_comparisons"]
    ):
        raise AssertionError("usalign_domain_domain_comparisons count mismatch.")

    unresolved_bindings = copy.deepcopy(bound_inventory["unresolved_bindings"])
    domain_plan_unresolved = bool(
        unresolved_bindings["domain_decomposition_policy_unresolved"]
        or unresolved_bindings["candidate_targets_with_unresolved_domains"]
        or unresolved_bindings["development_exclusions_with_unresolved_domains"]
    )
    domain_comparison_plan_status = (
        "unresolved_pending_freeze"
        if domain_plan_unresolved
        else "explicit_bound"
    )

    top_cov = str(
        bound_inventory["coverage_and_verification_scope"][
            "parent_model_coverage_attestation"
        ]
    )
    cand_cov_by_target = {
        _validate_non_reserved_dedup_identifier(
            c["target_id"], field_name="candidate_targets[].target_id"
        ): str(c["parent_model_coverage"])
        for c in sorted_candidates
    }
    dev_cov_by_acc = {
        str(d["accession"]): str(d["parent_model_coverage"])
        for d in sorted_dev_entries
    }
    has_unassessed_coverage = (
        top_cov == "unassessed"
        or any(v == "unassessed" for v in cand_cov_by_target.values())
        or any(v == "unassessed" for v in dev_cov_by_acc.values())
    )
    effective_cov = (
        "unassessed" if has_unassessed_coverage else "source_attested"
    )

    merged_counts = copy.deepcopy(bound_inventory["counts"])
    merged_counts.update(precomputed_sizes)

    product_set_digests = {
        "target_to_development_pairs_sha256": canonical_json_sha256(
            {"items": target_to_development_pairs}
        ),
        "in_cohort_target_pairs_sha256": canonical_json_sha256(
            {"items": in_cohort_target_pairs}
        ),
        "mmseqs2_sequence_comparisons_sha256": canonical_json_sha256(
            {"items": mmseqs2_sequence_comparisons}
        ),
        "usalign_chain_chain_comparisons_sha256": canonical_json_sha256(
            {"items": usalign_chain_chain_comparisons}
        ),
        "usalign_domain_domain_comparisons_sha256": canonical_json_sha256(
            {"items": usalign_domain_domain_comparisons}
        ),
    }

    plan_payload: dict[str, Any] = {
        "schema": DEDUP_PAIR_PLAN_SCHEMA,
        "stage3_status": DEDUP_PAIR_PLAN_STAGE3_STATUS,
        "comparison_plan_status": DEDUP_COMPARISON_PLAN_STATUS,
        "domain_comparison_plan_status": domain_comparison_plan_status,
        "inventory_source_kind": bound_inventory["inventory_source_kind"],
        "raw_inventory_sha256": bound_inventory["raw_inventory_sha256"],
        "canonical_inventory_sha256": bound_inventory[
            "canonical_inventory_sha256"
        ],
        "dedup_inventory_receipt_sha256": bound_inventory[
            "dedup_inventory_receipt_sha256"
        ],
        "synthetic_fixture": bound_inventory["synthetic_fixture"],
        "coverage_and_verification_scope": {
            "parent_model_coverage_attestation": top_cov,
            "effective_parent_model_coverage": effective_cov,
            "has_unassessed_parent_model_coverage": has_unassessed_coverage,
            "candidate_parent_model_coverage_by_target": cand_cov_by_target,
            "development_parent_model_coverage_by_accession": dev_cov_by_acc,
            "parent_model_coverage_verified": False,
            "inventory_completeness_verified": False,
            "omitted_parent_chains_detectable_from_inventory_only": False,
            "residue_position_map_verified": False,
            "mmseqs2_screen_executed": False,
            "usalign_screen_executed": False,
            "scores_parsed": False,
            "cohort_disjointness_verified": False,
            "disjointness_verified": False,
            "dedup_passed": False,
            "screen_passed": False,
            "ready_for_enrollment": False,
        },
        "operational_bounds": {
            "max_candidate_targets": MAX_PLAN_CANDIDATE_TARGETS,
            "expected_development_exclusions": EXPECTED_PLAN_DEVELOPMENT_EXCLUSIONS,
            "max_chains_per_owner": MAX_PLAN_CHAINS_PER_OWNER,
            "max_domains_per_owner": MAX_PLAN_DOMAINS_PER_OWNER,
            "max_target_to_dev_accession_pairs": MAX_TARGET_TO_DEV_ACCESSION_PAIRS,
            "max_in_cohort_accession_pairs": MAX_IN_COHORT_ACCESSION_PAIRS,
            "max_mmseqs2_sequence_comparisons": MAX_MMSEQS2_SEQUENCE_COMPARISONS,
            "max_usalign_chain_chain_comparisons": MAX_USALIGN_CHAIN_CHAIN_COMPARISONS,
            "max_usalign_domain_domain_comparisons": MAX_USALIGN_DOMAIN_DOMAIN_COMPARISONS,
            "max_total_comparison_products": MAX_TOTAL_COMPARISON_PRODUCTS,
        },
        "source_pins": copy.deepcopy(bound_inventory["source_pins"]),
        "u02_policy_parameters": copy.deepcopy(U02_POLICY_PARAMETERS),
        "domain_decomposition_policy": copy.deepcopy(
            bound_inventory["domain_decomposition_policy"]
        ),
        "development_reference_policy": copy.deepcopy(
            bound_inventory["development_reference_policy"]
        ),
        "unresolved_bindings": unresolved_bindings,
        "counts": merged_counts,
        "product_set_digests": product_set_digests,
        "target_to_development_pairs": target_to_development_pairs,
        "in_cohort_target_pairs": in_cohort_target_pairs,
        "mmseqs2_sequence_comparisons": mmseqs2_sequence_comparisons,
        "usalign_chain_chain_comparisons": usalign_chain_chain_comparisons,
        "usalign_domain_domain_comparisons": usalign_domain_domain_comparisons,
        "sequence_fold_dedup_verified": False,
        "registration_status": REGISTRATION_STATUS,
    }
    stamped = stamp_result_free_receipt(plan_payload)
    stamped["dedup_pair_plan_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def _validate_product_key_tuple(
    raw_key: Any,
    *,
    field_name: str,
    expected_len: int,
) -> tuple[str, ...]:
    """Validate that a product key is a list of exactly `expected_len` non-empty strings."""
    if not isinstance(raw_key, list) or not all(
        isinstance(x, str) for x in raw_key
    ):
        raise ValueError(
            f"{field_name} must be a {expected_len}-element list of non-empty strings."
        )
    if len(raw_key) != expected_len:
        raise ValueError(
            f"{field_name} must have exactly {expected_len} string fields, got {len(raw_key)}: {raw_key!r}."
        )
    for elem_idx, elem in enumerate(raw_key):
        validate_non_empty_str(elem, field_name=f"{field_name}[{elem_idx}]")
    return tuple(raw_key)


def _extract_and_validate_observed_product_key(
    item: Any,
    *,
    list_name: str,
    idx: int,
    expected_key_set: set[tuple[str, ...]],
) -> tuple[str, ...]:
    """Extract canonical collision-free tuple key from an observed product item and detect reversed aliases."""
    ctx = f"plan_receipt.{list_name}[{idx}]"
    if not isinstance(item, Mapping):
        raise ValueError(f"{ctx} must be a mapping.")
    _assert_no_forged_dedup_claims(item, context=ctx)

    if list_name == "target_to_development_pairs":
        scope = validate_non_empty_str(
            item.get("pair_scope"), field_name=f"{ctx}.pair_scope"
        )
        if scope != "target_to_development":
            raise ValueError(
                f"{ctx}.pair_scope must be 'target_to_development', got {scope!r}."
            )
        c_tid = validate_non_empty_str(
            item.get("candidate_target_id"),
            field_name=f"{ctx}.candidate_target_id",
        )
        c_acc = validate_non_empty_str(
            item.get("candidate_accession"),
            field_name=f"{ctx}.candidate_accession",
        )
        d_acc = validate_non_empty_str(
            item.get("development_accession"),
            field_name=f"{ctx}.development_accession",
        )
        semantic_key = ("target_to_development", c_tid, c_acc, d_acc)
        declared_key = _validate_product_key_tuple(
            item.get("pair_key"),
            field_name=f"{ctx}.pair_key",
            expected_len=4,
        )
        for cand_key in (semantic_key, declared_key):
            if len(cand_key) == 4 and cand_key not in expected_key_set:
                # Check if candidate and development sides were swapped (reversed alias)
                swapped_candidates = [
                    ek
                    for ek in expected_key_set
                    if len(ek) == 4
                    and (ek[3] == cand_key[1] or ek[3] == cand_key[2])
                    and (ek[1] == cand_key[3] or ek[2] == cand_key[3])
                ]
                if swapped_candidates:
                    raise ValueError(
                        f"{ctx} is a reversed-alias product {list(cand_key)} "
                        f"for canonical target_to_development pair {list(swapped_candidates[0])}."
                    )
        if declared_key != semantic_key:
            raise ValueError(
                f"{ctx}.pair_key {list(declared_key)} does not match semantic fields {list(semantic_key)}."
            )
        return semantic_key

    if list_name == "in_cohort_target_pairs":
        scope = validate_non_empty_str(
            item.get("pair_scope"), field_name=f"{ctx}.pair_scope"
        )
        if scope != "in_cohort":
            raise ValueError(
                f"{ctx}.pair_scope must be 'in_cohort', got {scope!r}."
            )
        l_tid = validate_non_empty_str(
            item.get("left_target_id"), field_name=f"{ctx}.left_target_id"
        )
        l_acc = validate_non_empty_str(
            item.get("left_accession"), field_name=f"{ctx}.left_accession"
        )
        r_tid = validate_non_empty_str(
            item.get("right_target_id"), field_name=f"{ctx}.right_target_id"
        )
        r_acc = validate_non_empty_str(
            item.get("right_accession"), field_name=f"{ctx}.right_accession"
        )
        semantic_key = ("in_cohort", l_tid, l_acc, r_tid, r_acc)
        declared_key = _validate_product_key_tuple(
            item.get("pair_key"),
            field_name=f"{ctx}.pair_key",
            expected_len=5,
        )
        for cand_key in (semantic_key, declared_key):
            if len(cand_key) == 5 and cand_key not in expected_key_set:
                reversed_key = (
                    "in_cohort",
                    cand_key[3],
                    cand_key[4],
                    cand_key[1],
                    cand_key[2],
                )
                if reversed_key in expected_key_set or (
                    cand_key[2],
                    cand_key[1],
                ) > (cand_key[4], cand_key[3]):
                    raise ValueError(
                        f"{ctx} is a reversed-alias product {list(cand_key)} "
                        f"for canonical in_cohort pair {list(reversed_key)}."
                    )
        if declared_key != semantic_key:
            raise ValueError(
                f"{ctx}.pair_key {list(declared_key)} does not match semantic fields {list(semantic_key)}."
            )
        return semantic_key

    if list_name == "mmseqs2_sequence_comparisons":
        scope = validate_non_empty_str(
            item.get("pair_scope"), field_name=f"{ctx}.pair_scope"
        )
        if scope not in ALLOWED_PAIR_SCOPES:
            raise ValueError(
                f"{ctx}.pair_scope must be one of {sorted(ALLOWED_PAIR_SCOPES)}, got {scope!r}."
            )
        level = validate_non_empty_str(
            item.get("comparison_level"), field_name=f"{ctx}.comparison_level"
        )
        if level != "polymer_chain_sequence":
            raise ValueError(
                f"{ctx}.comparison_level must be 'polymer_chain_sequence', got {level!r}."
            )
        screen_mode = validate_non_empty_str(
            item.get("screen_mode"), field_name=f"{ctx}.screen_mode"
        )
        if screen_mode not in ALLOWED_MMSEQS2_SCREEN_MODES:
            raise ValueError(
                f"{ctx}.screen_mode must be one of {list(ALLOWED_MMSEQS2_SCREEN_MODES)}, "
                f"got {screen_mode!r}."
            )
        direction = validate_non_empty_str(
            item.get("direction"), field_name=f"{ctx}.direction"
        )
        l_sc = validate_non_empty_str(
            item.get("left_structural_chain_id"),
            field_name=f"{ctx}.left_structural_chain_id",
        )
        r_sc = validate_non_empty_str(
            item.get("right_structural_chain_id"),
            field_name=f"{ctx}.right_structural_chain_id",
        )
        q_sc = validate_non_empty_str(
            item.get("query_structural_chain_id"),
            field_name=f"{ctx}.query_structural_chain_id",
        )
        t_sc = validate_non_empty_str(
            item.get("target_structural_chain_id"),
            field_name=f"{ctx}.target_structural_chain_id",
        )
        semantic_key = (
            "mmseqs2_sequence",
            scope,
            screen_mode,
            direction,
            l_sc,
            r_sc,
            q_sc,
            t_sc,
        )
        declared_key = _validate_product_key_tuple(
            item.get("comparison_key"),
            field_name=f"{ctx}.comparison_key",
            expected_len=8,
        )

        for cand_key in (semantic_key, declared_key):
            if len(cand_key) == 8 and cand_key not in expected_key_set:
                _, c_scope, c_mode, c_dir, c_l, c_r, c_q, c_t = cand_key
                # Detect reversed alias on primary_bidirectional or swapped left/right
                swapped_lr_bidirectional = (
                    "mmseqs2_sequence",
                    c_scope,
                    "primary_bidirectional",
                    "bidirectional",
                    c_r,
                    c_l,
                    c_r,
                    c_l,
                )
                swapped_qt_bidirectional = (
                    "mmseqs2_sequence",
                    c_scope,
                    "primary_bidirectional",
                    "bidirectional",
                    c_l,
                    c_r,
                    c_t,
                    c_q,
                )
                swapped_lr_guard_ltr = (
                    "mmseqs2_sequence",
                    c_scope,
                    c_mode,
                    "left_to_right",
                    c_r,
                    c_l,
                    c_r,
                    c_l,
                )
                swapped_lr_guard_rtl = (
                    "mmseqs2_sequence",
                    c_scope,
                    c_mode,
                    "right_to_left",
                    c_r,
                    c_l,
                    c_l,
                    c_r,
                )
                for rev_candidate in (
                    swapped_lr_bidirectional,
                    swapped_qt_bidirectional,
                    swapped_lr_guard_ltr,
                    swapped_lr_guard_rtl,
                ):
                    if rev_candidate in expected_key_set:
                        raise ValueError(
                            f"{ctx} is a reversed-alias product {list(cand_key)} "
                            f"for canonical MMseqs2 comparison {list(rev_candidate)}."
                        )
        if direction not in ALLOWED_MMSEQS2_DIRECTIONS_BY_SCREEN[screen_mode]:
            raise ValueError(
                f"{ctx}.direction for screen_mode={screen_mode!r} must be one of "
                f"{list(ALLOWED_MMSEQS2_DIRECTIONS_BY_SCREEN[screen_mode])}, got {direction!r}."
            )
        if declared_key != semantic_key:
            raise ValueError(
                f"{ctx}.comparison_key {list(declared_key)} does not match semantic fields {list(semantic_key)}."
            )
        return semantic_key

    if list_name == "usalign_chain_chain_comparisons":
        scope = validate_non_empty_str(
            item.get("pair_scope"), field_name=f"{ctx}.pair_scope"
        )
        if scope not in ALLOWED_PAIR_SCOPES:
            raise ValueError(
                f"{ctx}.pair_scope must be one of {sorted(ALLOWED_PAIR_SCOPES)}, got {scope!r}."
            )
        level = validate_non_empty_str(
            item.get("comparison_level"), field_name=f"{ctx}.comparison_level"
        )
        if level != "chain_chain":
            raise ValueError(
                f"{ctx}.comparison_level must be 'chain_chain' (do not invent "
                f"cross-level chain_domain comparisons), got {level!r}."
            )
        l_sc = validate_non_empty_str(
            item.get("left_structural_chain_id"),
            field_name=f"{ctx}.left_structural_chain_id",
        )
        r_sc = validate_non_empty_str(
            item.get("right_structural_chain_id"),
            field_name=f"{ctx}.right_structural_chain_id",
        )
        semantic_key = ("usalign_chain_chain", scope, "chain_chain", l_sc, r_sc)
        declared_key = _validate_product_key_tuple(
            item.get("comparison_key"),
            field_name=f"{ctx}.comparison_key",
            expected_len=5,
        )
        for cand_key in (semantic_key, declared_key):
            if len(cand_key) == 5 and cand_key not in expected_key_set:
                reversed_key = (
                    "usalign_chain_chain",
                    cand_key[1],
                    "chain_chain",
                    cand_key[4],
                    cand_key[3],
                )
                if reversed_key in expected_key_set:
                    raise ValueError(
                        f"{ctx} is a reversed-alias product {list(cand_key)} "
                        f"for canonical chain_chain comparison {list(reversed_key)}."
                    )
        if declared_key != semantic_key:
            raise ValueError(
                f"{ctx}.comparison_key {list(declared_key)} does not match semantic fields {list(semantic_key)}."
            )
        return semantic_key

    if list_name == "usalign_domain_domain_comparisons":
        scope = validate_non_empty_str(
            item.get("pair_scope"), field_name=f"{ctx}.pair_scope"
        )
        if scope not in ALLOWED_PAIR_SCOPES:
            raise ValueError(
                f"{ctx}.pair_scope must be one of {sorted(ALLOWED_PAIR_SCOPES)}, got {scope!r}."
            )
        level = validate_non_empty_str(
            item.get("comparison_level"), field_name=f"{ctx}.comparison_level"
        )
        if level != "domain_domain":
            raise ValueError(
                f"{ctx}.comparison_level must be 'domain_domain' (do not invent "
                f"cross-level chain_domain comparisons), got {level!r}."
            )
        l_dom = validate_non_empty_str(
            item.get("left_domain_id"), field_name=f"{ctx}.left_domain_id"
        )
        r_dom = validate_non_empty_str(
            item.get("right_domain_id"), field_name=f"{ctx}.right_domain_id"
        )
        semantic_key = (
            "usalign_domain_domain",
            scope,
            "domain_domain",
            l_dom,
            r_dom,
        )
        declared_key = _validate_product_key_tuple(
            item.get("comparison_key"),
            field_name=f"{ctx}.comparison_key",
            expected_len=5,
        )
        for cand_key in (semantic_key, declared_key):
            if len(cand_key) == 5 and cand_key not in expected_key_set:
                reversed_key = (
                    "usalign_domain_domain",
                    cand_key[1],
                    "domain_domain",
                    cand_key[4],
                    cand_key[3],
                )
                if reversed_key in expected_key_set:
                    raise ValueError(
                        f"{ctx} is a reversed-alias product {list(cand_key)} "
                        f"for canonical domain_domain comparison {list(reversed_key)}."
                    )
        if declared_key != semantic_key:
            raise ValueError(
                f"{ctx}.comparison_key {list(declared_key)} does not match semantic fields {list(semantic_key)}."
            )
        return semantic_key

    raise AssertionError(f"Unexpected product list_name {list_name!r}.")


def _verify_product_list_membership_and_order(
    observed_raw: Any,
    expected_list: Sequence[Mapping[str, Any]],
    *,
    list_name: str,
    key_field: str,
) -> None:
    if not isinstance(observed_raw, list):
        raise ValueError(f"plan_receipt.{list_name} must be a list.")

    expected_keys_in_order = [
        tuple(str(x) for x in item[key_field]) for item in expected_list
    ]
    expected_key_set = set(expected_keys_in_order)

    observed_keys_in_order: list[tuple[str, ...]] = []
    seen_observed_keys: set[tuple[str, ...]] = set()
    for idx, item in enumerate(observed_raw):
        key_tuple = _extract_and_validate_observed_product_key(
            item,
            list_name=list_name,
            idx=idx,
            expected_key_set=expected_key_set,
        )
        if key_tuple in seen_observed_keys:
            raise ValueError(
                f"plan_receipt.{list_name} contains duplicate comparison product "
                f"key {list(key_tuple)} at index {idx}."
            )
        seen_observed_keys.add(key_tuple)
        observed_keys_in_order.append(key_tuple)

    missing_keys = sorted(expected_key_set - seen_observed_keys)
    if missing_keys:
        raise ValueError(
            f"plan_receipt.{list_name} is missing {len(missing_keys)} expected "
            f"comparison product(s); first omitted key: {list(missing_keys[0])}."
        )

    extra_keys = sorted(seen_observed_keys - expected_key_set)
    if extra_keys:
        raise ValueError(
            f"plan_receipt.{list_name} contains {len(extra_keys)} extra unexpected "
            f"comparison product(s); first extra key: {list(extra_keys[0])}."
        )

    if observed_keys_in_order != expected_keys_in_order:
        raise ValueError(
            f"plan_receipt.{list_name} keys are not in canonical deterministic order."
        )

    if observed_raw != list(expected_list):
        raise ValueError(
            f"plan_receipt.{list_name} record contents do not match deterministic "
            f"replanning from inventory_source."
        )


def verify_dedup_comparison_plan(
    plan_receipt: bytes | Mapping[str, Any],
    *,
    inventory_source: bytes | Mapping[str, Any],
    expected_inventory_sha256: str | None = None,
    dev_exclusions: bytes | str | Path | Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a Stage 3 dedup comparison-plan receipt by rebuilding from ``inventory_source``.

    Revalidates ``inventory_source`` and ``expected_inventory_sha256`` through
    :func:`bind_dedup_inventory` and :func:`plan_dedup_comparisons`, enforces
    strict non-caller-authoritative status fields, checks exact expected/observed
    membership equality on canonical collision-free tuple keys, rejects omitted,
    extra, duplicate, or reversed-alias comparison products, and verifies the
    recomputed receipt SHA-256 digest without trusting caller counts or self-hashes.
    """
    _reject_extra_kwargs(extra_kwargs, context="verify_dedup_comparison_plan")

    if isinstance(plan_receipt, bytes):
        parsed_receipt = parse_strict_json_bytes(
            plan_receipt, field_name="plan_receipt"
        )
        if plan_receipt != canonical_json_bytes(parsed_receipt):
            raise ValueError(
                "plan_receipt raw bytes must be canonical UTF-8 JSON bytes "
                "(sorted keys, compact separators)."
            )
    elif isinstance(plan_receipt, Mapping):
        _assert_no_forged_dedup_claims(plan_receipt, context="plan_receipt")
        parsed_receipt = parse_strict_json_bytes(
            canonical_json_bytes(plan_receipt),
            field_name="plan_receipt",
        )
    else:
        raise ValueError(
            f"plan_receipt must be canonical UTF-8 JSON bytes or a Mapping, "
            f"got {type(plan_receipt).__name__}."
        )

    _assert_no_forged_dedup_claims(parsed_receipt, context="plan_receipt")
    unknown_keys = set(parsed_receipt.keys()) - _PLAN_RECEIPT_REQUIRED_KEYS
    if unknown_keys:
        raise ValueError(
            f"Unsupported top-level keys in plan_receipt: {sorted(unknown_keys)}."
        )
    missing_keys = _PLAN_RECEIPT_REQUIRED_KEYS - set(parsed_receipt.keys())
    if missing_keys:
        raise ValueError(
            f"Missing required top-level keys in plan_receipt: {sorted(missing_keys)}."
        )

    if parsed_receipt.get("schema") != DEDUP_PAIR_PLAN_SCHEMA:
        raise ValueError(
            f"plan_receipt.schema must be {DEDUP_PAIR_PLAN_SCHEMA!r}, "
            f"got {parsed_receipt.get('schema')!r}."
        )

    declared_plan_sha = validate_sha256(
        parsed_receipt.get("dedup_pair_plan_receipt_sha256"),
        field_name="plan_receipt.dedup_pair_plan_receipt_sha256",
    )

    expected_plan = plan_dedup_comparisons(
        inventory_source,
        expected_inventory_sha256=expected_inventory_sha256,
        dev_exclusions=dev_exclusions,
    )

    # Derived status fields are strictly non-caller-authoritative.
    for status_key in (
        "stage3_status",
        "comparison_plan_status",
        "domain_comparison_plan_status",
        "coverage_and_verification_scope",
        "unresolved_bindings",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "sequence_fold_dedup_verified",
        "selected_identifier",
    ):
        if parsed_receipt.get(status_key) != expected_plan.get(status_key):
            raise ValueError(
                f"plan_receipt.{status_key} is derived and not caller-authoritative: "
                f"observed {parsed_receipt.get(status_key)!r}, "
                f"expected {expected_plan.get(status_key)!r}."
            )

    # Verify all 5 product lists for duplicates, reversed aliases, omitted/extra keys, and order.
    for list_name, key_field in (
        ("target_to_development_pairs", "pair_key"),
        ("in_cohort_target_pairs", "pair_key"),
        ("mmseqs2_sequence_comparisons", "comparison_key"),
        ("usalign_chain_chain_comparisons", "comparison_key"),
        ("usalign_domain_domain_comparisons", "comparison_key"),
    ):
        _verify_product_list_membership_and_order(
            parsed_receipt.get(list_name),
            expected_plan[list_name],
            list_name=list_name,
            key_field=key_field,
        )

    for meta_key in (
        "inventory_source_kind",
        "raw_inventory_sha256",
        "canonical_inventory_sha256",
        "dedup_inventory_receipt_sha256",
        "synthetic_fixture",
        "operational_bounds",
        "source_pins",
        "u02_policy_parameters",
        "domain_decomposition_policy",
        "development_reference_policy",
        "counts",
        "product_set_digests",
    ):
        if parsed_receipt.get(meta_key) != expected_plan.get(meta_key):
            raise ValueError(
                f"plan_receipt.{meta_key} does not match deterministic replanning "
                f"from inventory_source."
            )

    without_self_sha = {
        k: v
        for k, v in parsed_receipt.items()
        if k != "dedup_pair_plan_receipt_sha256"
    }
    recomputed_plan_sha = canonical_json_sha256(without_self_sha)
    if (
        declared_plan_sha != recomputed_plan_sha
        or declared_plan_sha != expected_plan["dedup_pair_plan_receipt_sha256"]
    ):
        raise ValueError(
            f"plan_receipt.dedup_pair_plan_receipt_sha256 mismatch: declared "
            f"{declared_plan_sha}, recomputed {recomputed_plan_sha}, expected "
            f"{expected_plan['dedup_pair_plan_receipt_sha256']}."
        )

    return expected_plan


build_dedup_pair_plan = plan_dedup_comparisons
plan_dedup_pair_comparisons = plan_dedup_comparisons
verify_dedup_pair_plan = verify_dedup_comparison_plan


_MMSEQS2_EVIDENCE_BUNDLE_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "dedup_pair_plan_receipt_sha256",
        "synthetic_fixture",
        "invocations",
    }
)
_MMSEQS2_INVOCATION_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "invocation_id",
        "screen_mode",
        "direction",
        "pair_scope",
        "query_subject_inventory",
        "query_subject_inventory_sha256",
        "target_subject_inventory",
        "target_subject_inventory_sha256",
        "search_command_provenance",
        "conversion_command_provenance",
        "raw_tsv_bytes",
        "raw_tsv_sha256",
    }
)
_MMSEQS2_INVOCATION_OPTIONAL_KEYS: frozenset[str] = frozenset(
    {
        "declared_row_count",
        "declared_blocking_hit_count",
    }
)
_MMSEQS2_INVOCATION_ALLOWED_KEYS: frozenset[str] = (
    _MMSEQS2_INVOCATION_REQUIRED_KEYS | _MMSEQS2_INVOCATION_OPTIONAL_KEYS
)
_MMSEQS2_SUBJECT_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "structural_chain_id",
        "sequence_length",
        "sequence_sha256",
        "chain_coord_sha256",
    }
)
_MMSEQS2_SEARCH_PROVENANCE_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "argv",
        "binary_sha256",
        "binary_version",
        "completion_receipt",
    }
)
_MMSEQS2_SEARCH_COMPLETION_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "completed",
        "return_code",
        "result_db_or_output_sha256",
    }
)
_MMSEQS2_CONVERSION_PROVENANCE_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "conversion_mode",
        "argv",
        "binary_sha256",
        "binary_version",
        "input_search_result_sha256",
        "format_contract",
        "value_scale",
        "completion_receipt",
    }
)
_MMSEQS2_CONVERSION_COMPLETION_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "completed",
        "return_code",
        "output_tsv_sha256",
    }
)
_ALLOWED_MMSEQS2_INVOCATION_PAIR_SCOPES: frozenset[str] = frozenset(
    {"target_to_development", "in_cohort", "all_planned_scopes"}
)
_ALLOWED_MMSEQS2_CONVERSION_MODES: frozenset[str] = frozenset(
    {"separate_convertalis", "integrated_easy_search"}
)
_MMSEQS2_COMPLETENESS_AFFECTING_SEARCH_FLAGS: frozenset[str] = frozenset(
    {
        "-s",
        "-e",
        "--max-seqs",
        "--alignment-mode",
        "--prefilter-mode",
        "-k",
        "--k-score",
        "--zdrop",
        "--max-rejected",
        "--max-accept",
    }
)
_MMSEQS2_ALLOWED_SEPARATE_SEARCH_FLAGS: frozenset[str] = (
    frozenset(
        {
            "--min-seq-id",
            "-c",
            "--cov-mode",
            "--threads",
        }
    )
    | _MMSEQS2_COMPLETENESS_AFFECTING_SEARCH_FLAGS
)
_MMSEQS2_ALLOWED_EASY_SEARCH_FLAGS: frozenset[str] = (
    _MMSEQS2_ALLOWED_SEPARATE_SEARCH_FLAGS
    | frozenset(
        {
            "--format-output",
            "--format-mode",
        }
    )
)
_MMSEQS2_ALLOWED_SEARCH_FLAGS: frozenset[str] = _MMSEQS2_ALLOWED_EASY_SEARCH_FLAGS
_MMSEQS2_ALLOWED_CONVERTALIS_FLAGS: frozenset[str] = frozenset(
    {
        "--format-output",
        "--format-mode",
        "--threads",
    }
)
_MMSEQS2_POSITIONAL_ROLE_NAMES: dict[str, tuple[str, str, str, str]] = {
    "search": ("query_db", "target_db", "result_db", "tmp_dir"),
    "convertalis": ("query_db", "target_db", "result_db", "output_tsv"),
    "easy-search": ("query_input", "target_input", "output_tsv", "tmp_dir"),
}
_MMSEQS2_SCREEN_RECEIPT_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "stage3_status",
        "mmseqs2_parser_status",
        "mmseqs2_screen_coverage_status",
        "mmseqs2_overall_assessment_status",
        "mmseqs2_search_settings_status",
        "dedup_pair_plan_receipt_sha256",
        "dedup_inventory_receipt_sha256",
        "raw_inventory_sha256",
        "canonical_inventory_sha256",
        "evidence_bundle_sha256",
        "synthetic_fixture",
        "coverage_and_verification_scope",
        "native_output_format_contract",
        "search_settings_provenance",
        "unresolved_bindings",
        "source_pins",
        "u02_policy_parameters",
        "invocation_summaries",
        "counts",
        "comparison_key_set_digests",
        "blocking_comparison_keys",
        "unassessed_comparison_keys",
        "pair_screen_summaries",
        "sequence_fold_dedup_verified",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "selected_identifier",
        "mmseqs2_screen_receipt_sha256",
    }
)

_DECIMAL_FRACTION_TOKEN_RE = re.compile(
    r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z",
    re.ASCII,
)
_DEC_ZERO = Decimal("0")
_DEC_ONE = Decimal("1")
_U02_MIN_SEQ_ID_CUTOFF = Decimal("0.30")
_U02_PRIMARY_COV_CUTOFF = Decimal("0.80")
_U02_DOMAIN_GUARD_COV_CUTOFF = Decimal("0.50")


def _parse_strict_decimal_token(
    raw_token: Any,
    *,
    field_name: str,
) -> Decimal:
    """Parse a strict finite ASCII decimal token without routing through binary float."""
    if not isinstance(raw_token, str) or not raw_token or raw_token != raw_token.strip():
        raise ValueError(
            f"{field_name} must be a non-empty stripped numeric token, got {raw_token!r}."
        )
    if len(raw_token) > MAX_MMSEQS2_TSV_FIELD_CHARS:
        raise ValueError(
            f"{field_name} length ({len(raw_token)}) exceeds engineering limit "
            f"MAX_MMSEQS2_TSV_FIELD_CHARS ({MAX_MMSEQS2_TSV_FIELD_CHARS})."
        )
    if "%" in raw_token:
        raise ValueError(
            f"{field_name} must be a fractional number in [0.0, 1.0], not percent form {raw_token!r}."
        )
    lowered = raw_token.lower()
    if lowered in (
        "nan",
        "+nan",
        "-nan",
        "snan",
        "+snan",
        "-snan",
        "inf",
        "+inf",
        "-inf",
        "infinity",
        "+infinity",
        "-infinity",
    ):
        raise ValueError(
            f"{field_name} must be finite (not NaN or Inf), got {raw_token!r}."
        )
    if _DECIMAL_FRACTION_TOKEN_RE.fullmatch(raw_token) is None:
        raise ValueError(
            f"{field_name} is not a valid decimal number token: {raw_token!r}."
        )
    try:
        dec_val = Decimal(raw_token)
    except (InvalidOperation, ValueError, OverflowError) as exc:
        raise ValueError(
            f"{field_name} could not be parsed as a finite decimal: {raw_token!r}."
        ) from exc
    if not dec_val.is_finite():
        raise ValueError(
            f"{field_name} must be finite (not NaN or Inf), got {raw_token!r}."
        )
    return dec_val


def _parse_strict_fractional_decimal(
    raw_token: Any,
    *,
    field_name: str,
) -> Decimal:
    """Parse a strict finite fractional score in [0, 1] as an exact Decimal from an ASCII token."""
    dec_val = _parse_strict_decimal_token(raw_token, field_name=field_name)
    if raw_token.startswith("-") or dec_val.is_signed() or dec_val < _DEC_ZERO:
        raise ValueError(
            f"{field_name} must be in fractional range [0.0, 1.0], got negative value {raw_token!r}."
        )
    if dec_val > _DEC_ONE:
        raise ValueError(
            f"{field_name} must be in fractional range [0.0, 1.0] (percent-scaled or >1 values are forbidden), got {raw_token!r}."
        )
    return dec_val


def _parse_strict_positive_decimal_token(
    raw_token: Any,
    *,
    field_name: str,
) -> Decimal:
    """Parse a strict positive finite ASCII decimal token (> 0) without binary float underflow/overflow."""
    dec_val = _parse_strict_decimal_token(raw_token, field_name=field_name)
    if raw_token.startswith("-") or dec_val.is_signed() or dec_val <= _DEC_ZERO:
        raise ValueError(
            f"{field_name} must be a positive finite float, got {raw_token!r}."
        )
    return dec_val


def _parse_strict_fractional_score(
    raw_token: str,
    *,
    field_name: str,
) -> float:
    """Parse a strict finite fractional score in [0.0, 1.0] after exact Decimal range validation."""
    dec_val = _parse_strict_fractional_decimal(raw_token, field_name=field_name)
    return float(dec_val)


def _coerce_strict_fractional_decimal(
    value: Any,
    *,
    field_name: str,
) -> Decimal:
    """Coerce a raw string token, Decimal, int, or float to an exact validated Decimal in [0, 1]."""
    if isinstance(value, str):
        return _parse_strict_fractional_decimal(value, field_name=field_name)
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError(
                f"{field_name} must be finite (not NaN or Inf), got {value!r}."
            )
        if value.is_signed() or value < _DEC_ZERO:
            raise ValueError(
                f"{field_name} must be in fractional range [0.0, 1.0], got negative value {value!r}."
            )
        if value > _DEC_ONE:
            raise ValueError(
                f"{field_name} must be in fractional range [0.0, 1.0] (percent-scaled or >1 values are forbidden), got {value!r}."
            )
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if isinstance(value, float):
            if not math.isfinite(value):
                raise ValueError(
                    f"{field_name} must be finite (not NaN or Inf), got {value!r}."
                )
            if value < 0.0 or math.copysign(1.0, value) < 0.0:
                raise ValueError(
                    f"{field_name} must be in fractional range [0.0, 1.0], got negative value {value!r}."
                )
        else:
            if value < 0:
                raise ValueError(
                    f"{field_name} must be in fractional range [0.0, 1.0], got negative value {value!r}."
                )
        dec_val = Decimal(str(value))
        if dec_val > _DEC_ONE:
            raise ValueError(
                f"{field_name} must be in fractional range [0.0, 1.0] (percent-scaled or >1 values are forbidden), got {value!r}."
            )
        return dec_val
    raise ValueError(
        f"{field_name} must be a fractional numeric token, Decimal, int, or float in [0.0, 1.0], got {value!r}."
    )


def compute_mmseqs2_row_blocks_disjointness(
    *,
    screen_mode: str,
    fident: str | Decimal | int | float,
    qcov: str | Decimal | int | float,
    tcov: str | Decimal | int | float,
) -> bool:
    """Evaluate the authoritative U02 MMseqs2 blocking predicate using exact Decimal comparisons."""
    f_val = _coerce_strict_fractional_decimal(fident, field_name="fident")
    q_val = _coerce_strict_fractional_decimal(qcov, field_name="qcov")
    t_val = _coerce_strict_fractional_decimal(tcov, field_name="tcov")
    if screen_mode == "primary_bidirectional":
        return bool(
            f_val >= _U02_MIN_SEQ_ID_CUTOFF
            and q_val >= _U02_PRIMARY_COV_CUTOFF
            and t_val >= _U02_PRIMARY_COV_CUTOFF
        )
    if screen_mode == "domain_coverage_guard":
        return bool(
            f_val >= _U02_MIN_SEQ_ID_CUTOFF
            and t_val >= _U02_DOMAIN_GUARD_COV_CUTOFF
        )
    raise ValueError(
        f"screen_mode must be one of {list(ALLOWED_MMSEQS2_SCREEN_MODES)}, got {screen_mode!r}."
    )


def parse_mmseqs2_tsv_bytes(
    raw_tsv_bytes: Any,
    *,
    expected_tsv_sha256: str | None = None,
    allowed_query_chain_ids: set[str] | frozenset[str],
    allowed_target_chain_ids: set[str] | frozenset[str],
    allowed_planned_pairs: set[tuple[str, str]] | frozenset[tuple[str, str]] | None = None,
    screen_mode: str,
    field_name: str = "raw_tsv_bytes",
) -> dict[str, Any]:
    """Parse and validate bounded 5-column fractional MMseqs2 TSV bytes.

    Enforces explicit engineering raw-byte, row, line, and field size bounds before
    expensive parsing, verifies the raw SHA-256 digest (allowing empty ``b""`` with
    ``allow_empty=True``), validates ``query`` and ``target`` against declared
    eligible chain inventories and planned pairs, rejects duplicate ``(query, target)``
    rows, rejects percent-scaled or out-of-range scores, and recomputes the U02
    blocking predicate for every row.
    """
    if screen_mode not in ALLOWED_MMSEQS2_SCREEN_MODES:
        raise ValueError(
            f"{field_name}: screen_mode must be one of {list(ALLOWED_MMSEQS2_SCREEN_MODES)}, "
            f"got {screen_mode!r}."
        )
    if not isinstance(raw_tsv_bytes, bytes):
        raise ValueError(
            f"{field_name} must be raw bytes, got {type(raw_tsv_bytes).__name__}."
        )
    if len(raw_tsv_bytes) > MAX_MMSEQS2_TSV_RAW_BYTES:
        raise ValueError(
            f"{field_name} length ({len(raw_tsv_bytes)} bytes) exceeds engineering limit "
            f"MAX_MMSEQS2_TSV_RAW_BYTES ({MAX_MMSEQS2_TSV_RAW_BYTES})."
        )
    actual_sha256 = sha256_bytes(
        raw_tsv_bytes, field_name=field_name, allow_empty=True
    )
    verify_optional_expected_sha256(
        actual_sha256,
        expected_tsv_sha256,
        field_name=f"{field_name}_sha256",
    )

    if raw_tsv_bytes.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{field_name} must not start with a UTF-8 BOM.")
    if b"\x00" in raw_tsv_bytes:
        raise ValueError(f"{field_name} must not contain NUL bytes.")
    if b"\r" in raw_tsv_bytes:
        raise ValueError(
            f"{field_name} must use LF ('\\n') line endings only (CR '\\r' is forbidden)."
        )

    if len(raw_tsv_bytes) == 0:
        return {
            "raw_tsv_sha256": actual_sha256,
            "raw_byte_length": 0,
            "row_count": 0,
            "blocking_hit_count": 0,
            "rows": [],
        }

    if not raw_tsv_bytes.endswith(b"\n"):
        raise ValueError(
            f"{field_name} must end with a trailing newline ('\\n') when non-empty."
        )
    try:
        decoded = raw_tsv_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{field_name} is not valid UTF-8: {exc}.") from exc

    raw_lines = decoded[:-1].split("\n")
    if len(raw_lines) > MAX_MMSEQS2_TSV_ROWS:
        raise ValueError(
            f"{field_name} row count ({len(raw_lines)}) exceeds engineering limit "
            f"MAX_MMSEQS2_TSV_ROWS ({MAX_MMSEQS2_TSV_ROWS})."
        )

    parsed_rows: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str]] = set()
    blocking_hit_count = 0

    for row_idx, line in enumerate(raw_lines):
        row_ctx = f"{field_name}[row {row_idx}]"
        if not line:
            raise ValueError(f"{row_ctx} must not be an empty line.")
        if len(line) > MAX_MMSEQS2_TSV_LINE_CHARS:
            raise ValueError(
                f"{row_ctx} length ({len(line)}) exceeds engineering limit "
                f"MAX_MMSEQS2_TSV_LINE_CHARS ({MAX_MMSEQS2_TSV_LINE_CHARS})."
            )
        if line.startswith("#"):
            raise ValueError(
                f"{row_ctx} comment lines ('#') are forbidden in strict MMseqs2 TSV contract."
            )
        cols = line.split("\t")
        if len(cols) != 5:
            raise ValueError(
                f"{row_ctx} must have exactly 5 tab-separated columns "
                f"(query, target, fident, qcov, tcov), got {len(cols)}."
            )
        for col_idx, col_val in enumerate(cols):
            if not col_val or col_val != col_val.strip():
                raise ValueError(
                    f"{row_ctx}[col {col_idx}] must be a non-empty stripped field, got {col_val!r}."
                )
            if len(col_val) > MAX_MMSEQS2_TSV_FIELD_CHARS:
                raise ValueError(
                    f"{row_ctx}[col {col_idx}] length ({len(col_val)}) exceeds engineering limit "
                    f"MAX_MMSEQS2_TSV_FIELD_CHARS ({MAX_MMSEQS2_TSV_FIELD_CHARS})."
                )

        query_id, target_id, fident_tok, qcov_tok, tcov_tok = cols
        if query_id.lower() == "query" and target_id.lower() == "target":
            raise ValueError(
                f"{row_ctx} header row is forbidden in strict headerless MMseqs2 TSV contract."
            )
        if query_id not in allowed_query_chain_ids:
            raise ValueError(
                f"{row_ctx} query subject {query_id!r} is not in the invocation's "
                f"declared query_subject_inventory."
            )
        if target_id not in allowed_target_chain_ids:
            raise ValueError(
                f"{row_ctx} target subject {target_id!r} is not in the invocation's "
                f"declared target_subject_inventory."
            )
        pair_tuple = (query_id, target_id)
        if (
            allowed_planned_pairs is not None
            and pair_tuple not in allowed_planned_pairs
        ):
            raise ValueError(
                f"{row_ctx} subject pair {list(pair_tuple)} is not a planned comparison "
                f"for this invocation's screen_mode/direction/pair_scope."
            )
        if pair_tuple in seen_pairs:
            raise ValueError(
                f"{row_ctx} duplicate alignment row for (query, target) pair {list(pair_tuple)}."
            )
        seen_pairs.add(pair_tuple)

        fident_dec = _parse_strict_fractional_decimal(
            fident_tok, field_name=f"{row_ctx}.fident"
        )
        qcov_dec = _parse_strict_fractional_decimal(
            qcov_tok, field_name=f"{row_ctx}.qcov"
        )
        tcov_dec = _parse_strict_fractional_decimal(
            tcov_tok, field_name=f"{row_ctx}.tcov"
        )
        blocks = compute_mmseqs2_row_blocks_disjointness(
            screen_mode=screen_mode,
            fident=fident_dec,
            qcov=qcov_dec,
            tcov=tcov_dec,
        )
        if blocks:
            blocking_hit_count += 1
        parsed_rows.append(
            {
                "query_structural_chain_id": query_id,
                "target_structural_chain_id": target_id,
                "fident": float(fident_dec),
                "qcov": float(qcov_dec),
                "tcov": float(tcov_dec),
                "fident_token": fident_tok,
                "qcov_token": qcov_tok,
                "tcov_token": tcov_tok,
                "blocks_disjointness": blocks,
            }
        )

    return {
        "raw_tsv_sha256": actual_sha256,
        "raw_byte_length": len(raw_tsv_bytes),
        "row_count": len(parsed_rows),
        "blocking_hit_count": blocking_hit_count,
        "rows": parsed_rows,
    }


def _tokenize_mmseqs2_cli_options(
    argv: Any,
    *,
    expected_subcommand: str,
    allowed_flags: frozenset[str],
    context: str,
) -> tuple[list[str], dict[str, str], dict[str, str]]:
    """Validate an MMseqs2 argv list and extract unique option->value and 4-role positional bindings."""
    if expected_subcommand not in _MMSEQS2_POSITIONAL_ROLE_NAMES:
        raise ValueError(
            f"Unsupported MMseqs2 subcommand {expected_subcommand!r} for {context}."
        )
    role_names = _MMSEQS2_POSITIONAL_ROLE_NAMES[expected_subcommand]
    if (
        not isinstance(argv, list)
        or len(argv) < 6
        or not all(isinstance(tok, str) for tok in argv)
    ):
        raise ValueError(
            f"{context} must be a list of at least 6 non-empty string tokens "
            f"(mmseqs {expected_subcommand} plus 4 positional roles {list(role_names)})."
        )
    normalized_argv = [
        validate_non_empty_str(tok, field_name=f"{context}[{idx}]")
        for idx, tok in enumerate(argv)
    ]
    exe_name = Path(normalized_argv[0]).name
    if exe_name != "mmseqs":
        raise ValueError(
            f"{context}[0] must be 'mmseqs' (or a path ending in 'mmseqs'), got {normalized_argv[0]!r}."
        )
    if normalized_argv[1] != expected_subcommand:
        raise ValueError(
            f"{context}[1] must be subcommand {expected_subcommand!r}, got {normalized_argv[1]!r}."
        )

    options: dict[str, str] = {}
    positional_args: list[str] = []
    idx = 2
    while idx < len(normalized_argv):
        tok = normalized_argv[idx]
        if tok.startswith("-"):
            if "=" in tok:
                opt_name, opt_val = tok.split("=", 1)
                if not opt_val:
                    raise ValueError(
                        f"{context} option {tok!r} has an empty value."
                    )
                idx += 1
            else:
                opt_name = tok
                if opt_name not in allowed_flags:
                    raise ValueError(
                        f"{context} contains unsupported or unrecognized MMseqs2 CLI option {opt_name!r}."
                    )
                if idx + 1 >= len(normalized_argv):
                    raise ValueError(
                        f"{context} option {opt_name!r} is missing its value argument."
                    )
                opt_val = normalized_argv[idx + 1]
                idx += 2
            if opt_name not in allowed_flags:
                raise ValueError(
                    f"{context} contains unsupported or unrecognized MMseqs2 CLI option {opt_name!r}."
                )
            if opt_val.startswith("-"):
                raise ValueError(
                    f"{context} option {opt_name!r} has option-like value token {opt_val!r} "
                    f"(missing or swallowed option argument)."
                )
            if opt_name in options:
                raise ValueError(
                    f"{context} contains duplicate or contradictory CLI option {opt_name!r}."
                )
            if opt_name == "--threads":
                if not opt_val.isdigit() or int(opt_val) <= 0:
                    raise ValueError(
                        f"{context}[--threads] must be a positive integer token, got {opt_val!r}."
                    )
            options[opt_name] = opt_val
        else:
            positional_args.append(tok)
            idx += 1

    if len(positional_args) != 4:
        raise ValueError(
            f"{context} for subcommand {expected_subcommand!r} must have exactly 4 positional arguments "
            f"{list(role_names)}, got {len(positional_args)}: {positional_args!r}."
        )
    positional_roles = dict(zip(role_names, positional_args))
    q_role_name, t_role_name, third_role_name, fourth_role_name = role_names
    if positional_roles[third_role_name] in (
        positional_roles[q_role_name],
        positional_roles[t_role_name],
    ):
        raise ValueError(
            f"{context} positional role {third_role_name!r} ({positional_roles[third_role_name]!r}) "
            f"must not collide with {q_role_name!r} or {t_role_name!r}."
        )
    if positional_roles[fourth_role_name] in (
        positional_roles[q_role_name],
        positional_roles[t_role_name],
        positional_roles[third_role_name],
    ):
        raise ValueError(
            f"{context} positional role {fourth_role_name!r} ({positional_roles[fourth_role_name]!r}) "
            f"must not collide with {q_role_name!r}, {t_role_name!r}, or {third_role_name!r}."
        )
    return normalized_argv, options, positional_roles


def _validate_and_parse_mmseqs2_command_provenances(
    search_prov: Any,
    conv_prov: Any,
    *,
    screen_mode: str,
    raw_tsv_sha256: str,
    context: str,
) -> dict[str, Any]:
    """Validate search and conversion command provenances, full argv, positional roles, and completion receipts."""
    search_ctx = f"{context}.search_command_provenance"
    if not isinstance(search_prov, Mapping):
        raise ValueError(f"{search_ctx} must be a mapping.")
    unknown_s = set(search_prov.keys()) - _MMSEQS2_SEARCH_PROVENANCE_REQUIRED_KEYS
    if unknown_s:
        raise ValueError(
            f"Unsupported keys in {search_ctx}: {sorted(unknown_s)}."
        )
    missing_s = _MMSEQS2_SEARCH_PROVENANCE_REQUIRED_KEYS - set(search_prov.keys())
    if missing_s:
        raise ValueError(
            f"Missing required keys in {search_ctx}: {sorted(missing_s)}."
        )

    conv_ctx = f"{context}.conversion_command_provenance"
    if not isinstance(conv_prov, Mapping):
        raise ValueError(f"{conv_ctx} must be a mapping.")
    unknown_c = set(conv_prov.keys()) - _MMSEQS2_CONVERSION_PROVENANCE_REQUIRED_KEYS
    if unknown_c:
        raise ValueError(
            f"Unsupported keys in {conv_ctx}: {sorted(unknown_c)}."
        )
    missing_c = _MMSEQS2_CONVERSION_PROVENANCE_REQUIRED_KEYS - set(conv_prov.keys())
    if missing_c:
        raise ValueError(
            f"Missing required keys in {conv_ctx}: {sorted(missing_c)}."
        )

    conversion_mode = validate_non_empty_str(
        conv_prov.get("conversion_mode"),
        field_name=f"{conv_ctx}.conversion_mode",
    )
    if conversion_mode not in _ALLOWED_MMSEQS2_CONVERSION_MODES:
        raise ValueError(
            f"{conv_ctx}.conversion_mode must be one of {sorted(_ALLOWED_MMSEQS2_CONVERSION_MODES)}, "
            f"got {conversion_mode!r}."
        )
    format_contract = validate_non_empty_str(
        conv_prov.get("format_contract"),
        field_name=f"{conv_ctx}.format_contract",
    )
    if format_contract != MMSEQS2_TSV_FORMAT_CONTRACT:
        raise ValueError(
            f"{conv_ctx}.format_contract must be {MMSEQS2_TSV_FORMAT_CONTRACT!r}, "
            f"got {format_contract!r}."
        )
    value_scale = validate_non_empty_str(
        conv_prov.get("value_scale"),
        field_name=f"{conv_ctx}.value_scale",
    )
    if value_scale != MMSEQS2_REQUIRED_VALUE_SCALE:
        raise ValueError(
            f"{conv_ctx}.value_scale must be {MMSEQS2_REQUIRED_VALUE_SCALE!r} "
            f"(percent-scaled outputs are forbidden), got {value_scale!r}."
        )

    search_bin_sha = validate_sha256(
        search_prov.get("binary_sha256"),
        field_name=f"{search_ctx}.binary_sha256",
    )
    search_bin_ver = validate_non_empty_str(
        search_prov.get("binary_version"),
        field_name=f"{search_ctx}.binary_version",
    )
    conv_bin_sha = validate_sha256(
        conv_prov.get("binary_sha256"),
        field_name=f"{conv_ctx}.binary_sha256",
    )
    conv_bin_ver = validate_non_empty_str(
        conv_prov.get("binary_version"),
        field_name=f"{conv_ctx}.binary_version",
    )
    if conv_bin_sha != search_bin_sha or conv_bin_ver != search_bin_ver:
        raise ValueError(
            f"{conv_ctx} binary_sha256/binary_version must match {search_ctx}."
        )

    expected_search_subcommand = (
        "search" if conversion_mode == "separate_convertalis" else "easy-search"
    )
    allowed_search_flags = (
        _MMSEQS2_ALLOWED_SEPARATE_SEARCH_FLAGS
        if conversion_mode == "separate_convertalis"
        else _MMSEQS2_ALLOWED_EASY_SEARCH_FLAGS
    )
    search_argv, search_opts, search_roles = _tokenize_mmseqs2_cli_options(
        search_prov.get("argv"),
        expected_subcommand=expected_search_subcommand,
        allowed_flags=allowed_search_flags,
        context=f"{search_ctx}.argv",
    )

    # Validate required U02 screen options in search argv
    for req_opt in ("--min-seq-id", "-c", "--cov-mode"):
        if req_opt not in search_opts:
            raise ValueError(
                f"{search_ctx}.argv is missing required U02 option {req_opt!r}."
            )
    min_seq_id_dec = _parse_strict_fractional_decimal(
        search_opts["--min-seq-id"],
        field_name=f"{search_ctx}.argv[--min-seq-id]",
    )
    if min_seq_id_dec != _U02_MIN_SEQ_ID_CUTOFF:
        raise ValueError(
            f"{search_ctx}.argv --min-seq-id must be 0.30 for U02, got {search_opts['--min-seq-id']!r}."
        )
    cov_dec = _parse_strict_fractional_decimal(
        search_opts["-c"],
        field_name=f"{search_ctx}.argv[-c]",
    )
    cov_mode_tok = search_opts["--cov-mode"]
    if screen_mode == "primary_bidirectional":
        if cov_dec != _U02_PRIMARY_COV_CUTOFF or cov_mode_tok != "0":
            raise ValueError(
                f"{search_ctx}.argv for screen_mode='primary_bidirectional' must specify "
                f"-c 0.80 --cov-mode 0, got -c {search_opts['-c']!r} --cov-mode {cov_mode_tok!r}."
            )
    elif screen_mode == "domain_coverage_guard":
        if cov_dec != _U02_DOMAIN_GUARD_COV_CUTOFF or cov_mode_tok != "1":
            raise ValueError(
                f"{search_ctx}.argv for screen_mode='domain_coverage_guard' must specify "
                f"-c 0.50 --cov-mode 1, got -c {search_opts['-c']!r} --cov-mode {cov_mode_tok!r}."
            )

    # Validate any completeness-affecting search flags if supplied
    observed_completeness_flags: dict[str, str] = {}
    for flag in sorted(_MMSEQS2_COMPLETENESS_AFFECTING_SEARCH_FLAGS):
        if flag in search_opts:
            raw_flag_val = search_opts[flag]
            if flag in ("-s", "-e"):
                _parse_strict_positive_decimal_token(
                    raw_flag_val,
                    field_name=f"{search_ctx}.argv[{flag}]",
                )
            else:
                if not raw_flag_val.isdigit() or int(raw_flag_val) <= 0:
                    raise ValueError(
                        f"{search_ctx}.argv[{flag}] must be a positive integer token, got {raw_flag_val!r}."
                    )
            observed_completeness_flags[flag] = raw_flag_val

    if conversion_mode == "integrated_easy_search":
        conv_argv, conv_opts, conv_roles = _tokenize_mmseqs2_cli_options(
            conv_prov.get("argv"),
            expected_subcommand="easy-search",
            allowed_flags=_MMSEQS2_ALLOWED_EASY_SEARCH_FLAGS,
            context=f"{conv_ctx}.argv",
        )
        if conv_argv != search_argv:
            raise ValueError(
                f"{conv_ctx}.argv must match {search_ctx}.argv when conversion_mode='integrated_easy_search'."
            )
        query_role_name = "query_input"
        target_role_name = "target_input"
        query_role_token = search_roles["query_input"]
        target_role_token = search_roles["target_input"]
        non_subject_role_tokens = frozenset(
            {search_roles["output_tsv"], search_roles["tmp_dir"]}
        )
    else:
        conv_argv, conv_opts, conv_roles = _tokenize_mmseqs2_cli_options(
            conv_prov.get("argv"),
            expected_subcommand="convertalis",
            allowed_flags=_MMSEQS2_ALLOWED_CONVERTALIS_FLAGS,
            context=f"{conv_ctx}.argv",
        )
        for shared_role in ("query_db", "target_db", "result_db"):
            if conv_roles[shared_role] != search_roles[shared_role]:
                raise ValueError(
                    f"{conv_ctx}.argv positional role {shared_role!r} ({conv_roles[shared_role]!r}) "
                    f"must literally match {search_ctx}.argv {shared_role!r} ({search_roles[shared_role]!r})."
                )
        if conv_roles["output_tsv"] == search_roles["tmp_dir"]:
            raise ValueError(
                f"{conv_ctx}.argv positional role 'output_tsv' ({conv_roles['output_tsv']!r}) "
                f"must not collide with {search_ctx}.argv 'tmp_dir' ({search_roles['tmp_dir']!r})."
            )
        query_role_name = "query_db"
        target_role_name = "target_db"
        query_role_token = search_roles["query_db"]
        target_role_token = search_roles["target_db"]
        non_subject_role_tokens = frozenset(
            {
                search_roles["result_db"],
                search_roles["tmp_dir"],
                conv_roles["output_tsv"],
            }
        )

    fmt_out = conv_opts.get("--format-output")
    if fmt_out != MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC:
        raise ValueError(
            f"{conv_ctx}.argv must include --format-output {MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC!r}, "
            f"got {fmt_out!r}."
        )
    if "--format-mode" in conv_opts and conv_opts["--format-mode"] not in ("0", "4"):
        raise ValueError(
            f"{conv_ctx}.argv --format-mode must be omitted or '0'/'4' with explicit "
            f"--format-output {MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC!r}, got {conv_opts['--format-mode']!r}."
        )

    # Validate completion receipts
    s_cr = search_prov.get("completion_receipt")
    if not isinstance(s_cr, Mapping):
        raise ValueError(f"{search_ctx}.completion_receipt must be a mapping.")
    if set(s_cr.keys()) != _MMSEQS2_SEARCH_COMPLETION_REQUIRED_KEYS:
        raise ValueError(
            f"{search_ctx}.completion_receipt must have exact keys "
            f"{sorted(_MMSEQS2_SEARCH_COMPLETION_REQUIRED_KEYS)}, got {sorted(s_cr.keys())}."
        )
    s_completed = validate_strict_bool(
        s_cr.get("completed"),
        field_name=f"{search_ctx}.completion_receipt.completed",
    )
    s_rc = validate_strict_int(
        s_cr.get("return_code"),
        field_name=f"{search_ctx}.completion_receipt.return_code",
    )
    if s_completed != (s_rc == 0):
        raise ValueError(
            f"{search_ctx}.completion_receipt has contradictory completed={s_completed} "
            f"and return_code={s_rc}."
        )
    s_res_sha_raw = s_cr.get("result_db_or_output_sha256")
    if s_completed:
        s_res_sha: str | None = validate_sha256(
            s_res_sha_raw,
            field_name=f"{search_ctx}.completion_receipt.result_db_or_output_sha256",
        )
    else:
        if s_res_sha_raw is not None:
            s_res_sha = validate_sha256(
                s_res_sha_raw,
                field_name=f"{search_ctx}.completion_receipt.result_db_or_output_sha256",
            )
        else:
            s_res_sha = None

    c_cr = conv_prov.get("completion_receipt")
    if not isinstance(c_cr, Mapping):
        raise ValueError(f"{conv_ctx}.completion_receipt must be a mapping.")
    if set(c_cr.keys()) != _MMSEQS2_CONVERSION_COMPLETION_REQUIRED_KEYS:
        raise ValueError(
            f"{conv_ctx}.completion_receipt must have exact keys "
            f"{sorted(_MMSEQS2_CONVERSION_COMPLETION_REQUIRED_KEYS)}, got {sorted(c_cr.keys())}."
        )
    c_completed = validate_strict_bool(
        c_cr.get("completed"),
        field_name=f"{conv_ctx}.completion_receipt.completed",
    )
    c_rc = validate_strict_int(
        c_cr.get("return_code"),
        field_name=f"{conv_ctx}.completion_receipt.return_code",
    )
    if c_completed != (c_rc == 0):
        raise ValueError(
            f"{conv_ctx}.completion_receipt has contradictory completed={c_completed} "
            f"and return_code={c_rc}."
        )
    c_out_sha = validate_sha256(
        c_cr.get("output_tsv_sha256"),
        field_name=f"{conv_ctx}.completion_receipt.output_tsv_sha256",
    )
    if c_out_sha != raw_tsv_sha256:
        raise ValueError(
            f"{conv_ctx}.completion_receipt.output_tsv_sha256 ({c_out_sha}) does not "
            f"match recomputed raw_tsv_sha256 ({raw_tsv_sha256})."
        )

    in_search_sha_raw = conv_prov.get("input_search_result_sha256")
    if in_search_sha_raw is not None:
        in_search_sha: str | None = validate_sha256(
            in_search_sha_raw,
            field_name=f"{conv_ctx}.input_search_result_sha256",
        )
    else:
        in_search_sha = None

    if conversion_mode == "integrated_easy_search":
        if s_completed != c_completed or s_rc != c_rc:
            raise ValueError(
                f"{conv_ctx} with conversion_mode='integrated_easy_search' represents a single "
                f"'mmseqs easy-search' command and must have identical completion status and "
                f"return_code in {search_ctx}.completion_receipt "
                f"(completed={s_completed}, return_code={s_rc}) and {conv_ctx}.completion_receipt "
                f"(completed={c_completed}, return_code={c_rc})."
            )
        if s_completed:
            if s_res_sha != raw_tsv_sha256:
                raise ValueError(
                    f"{search_ctx}.completion_receipt.result_db_or_output_sha256 ({s_res_sha!r}) "
                    f"for conversion_mode='integrated_easy_search' must equal raw_tsv_sha256 "
                    f"({raw_tsv_sha256!r}); easy-search produces the output TSV directly with no "
                    f"separate resultDB witness."
                )
            if in_search_sha != raw_tsv_sha256:
                raise ValueError(
                    f"{conv_ctx}.input_search_result_sha256 ({in_search_sha!r}) for "
                    f"conversion_mode='integrated_easy_search' must equal raw_tsv_sha256 "
                    f"({raw_tsv_sha256!r})."
                )
        else:
            if s_res_sha is not None and s_res_sha != raw_tsv_sha256:
                raise ValueError(
                    f"{search_ctx}.completion_receipt.result_db_or_output_sha256 ({s_res_sha!r}) "
                    f"for conversion_mode='integrated_easy_search' must equal raw_tsv_sha256 "
                    f"({raw_tsv_sha256!r}) when supplied on an incomplete run."
                )
            if in_search_sha is not None and in_search_sha != raw_tsv_sha256:
                raise ValueError(
                    f"{conv_ctx}.input_search_result_sha256 ({in_search_sha!r}) for "
                    f"conversion_mode='integrated_easy_search' must equal raw_tsv_sha256 "
                    f"({raw_tsv_sha256!r}) when supplied on an incomplete run."
                )
    else:
        if s_completed and c_completed:
            if in_search_sha != s_res_sha:
                raise ValueError(
                    f"{conv_ctx}.input_search_result_sha256 ({in_search_sha!r}) does not "
                    f"match {search_ctx}.completion_receipt.result_db_or_output_sha256 ({s_res_sha!r})."
                )
        elif s_res_sha is not None and in_search_sha is not None and in_search_sha != s_res_sha:
            raise ValueError(
                f"{conv_ctx}.input_search_result_sha256 ({in_search_sha!r}) does not "
                f"match {search_ctx}.completion_receipt.result_db_or_output_sha256 ({s_res_sha!r})."
            )

    invocation_completed = bool(s_completed and c_completed)
    return {
        "conversion_mode": conversion_mode,
        "format_contract": format_contract,
        "value_scale": value_scale,
        "binary_sha256": search_bin_sha,
        "binary_version": search_bin_ver,
        "search_argv": search_argv,
        "conversion_argv": conv_argv,
        "search_positional_roles": search_roles,
        "conversion_positional_roles": conv_roles,
        "query_role_name": query_role_name,
        "target_role_name": target_role_name,
        "query_role_token": query_role_token,
        "target_role_token": target_role_token,
        "non_subject_role_tokens": non_subject_role_tokens,
        "search_completed": s_completed,
        "search_return_code": s_rc,
        "search_result_sha256": s_res_sha,
        "conversion_completed": c_completed,
        "conversion_return_code": c_rc,
        "input_search_result_sha256": in_search_sha,
        "output_tsv_sha256": c_out_sha,
        "invocation_completed": invocation_completed,
        "observed_completeness_affecting_search_flags": observed_completeness_flags,
    }


def _validate_mmseqs2_subject_inventory(
    raw_subjects: Any,
    declared_sha256: Any,
    *,
    eligible_chains_by_id: Mapping[str, Mapping[str, Any]],
    all_chains_by_id: Mapping[str, Mapping[str, Any]],
    field_name: str,
) -> tuple[list[dict[str, Any]], set[str], str]:
    """Validate an invocation's query or target subject inventory against bound eligible chains."""
    if not isinstance(raw_subjects, list) or len(raw_subjects) == 0:
        raise ValueError(f"{field_name} must be a non-empty list of subject mappings.")
    checked_declared_sha = validate_sha256(
        declared_sha256, field_name=f"{field_name}_sha256"
    )
    normalized_subjects: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for idx, entry in enumerate(raw_subjects):
        s_ctx = f"{field_name}[{idx}]"
        if not isinstance(entry, Mapping):
            raise ValueError(f"{s_ctx} must be a mapping.")
        if set(entry.keys()) != _MMSEQS2_SUBJECT_REQUIRED_KEYS:
            raise ValueError(
                f"{s_ctx} must have exact keys {sorted(_MMSEQS2_SUBJECT_REQUIRED_KEYS)}, "
                f"got {sorted(entry.keys())}."
            )
        sc_id = validate_non_empty_str(
            entry.get("structural_chain_id"),
            field_name=f"{s_ctx}.structural_chain_id",
        )
        if sc_id in seen_ids:
            raise ValueError(
                f"{field_name} contains duplicate structural_chain_id {sc_id!r}."
            )
        seen_ids.add(sc_id)
        if sc_id not in eligible_chains_by_id:
            if sc_id in all_chains_by_id:
                actual_len = all_chains_by_id[sc_id]["sequence_length"]
                raise ValueError(
                    f"{s_ctx}.structural_chain_id {sc_id!r} has sequence_length={actual_len} "
                    f"(< {MIN_SEQUENCE_CHAIN_LENGTH}) and is ineligible for MMseqs2 screening."
                )
            raise ValueError(
                f"{s_ctx}.structural_chain_id {sc_id!r} is not present in the bound dedup inventory."
            )
        bound_chain = eligible_chains_by_id[sc_id]
        seq_len = validate_strict_int(
            entry.get("sequence_length"),
            field_name=f"{s_ctx}.sequence_length",
            min_value=MIN_SEQUENCE_CHAIN_LENGTH,
        )
        seq_sha = validate_sha256(
            entry.get("sequence_sha256"),
            field_name=f"{s_ctx}.sequence_sha256",
        )
        coord_sha = validate_sha256(
            entry.get("chain_coord_sha256"),
            field_name=f"{s_ctx}.chain_coord_sha256",
        )
        if seq_len != bound_chain["sequence_length"]:
            raise ValueError(
                f"{s_ctx}.sequence_length ({seq_len}) does not match bound inventory "
                f"({bound_chain['sequence_length']}) for {sc_id!r}."
            )
        if seq_sha != bound_chain["sequence_sha256"]:
            raise ValueError(
                f"{s_ctx}.sequence_sha256 ({seq_sha}) does not match bound inventory "
                f"({bound_chain['sequence_sha256']}) for {sc_id!r}."
            )
        if coord_sha != bound_chain["chain_coord_sha256"]:
            raise ValueError(
                f"{s_ctx}.chain_coord_sha256 ({coord_sha}) does not match bound inventory "
                f"({bound_chain['chain_coord_sha256']}) for {sc_id!r}."
            )
        normalized_subjects.append(
            {
                "structural_chain_id": sc_id,
                "sequence_length": seq_len,
                "sequence_sha256": seq_sha,
                "chain_coord_sha256": coord_sha,
            }
        )

    recomputed_sha = canonical_json_sha256({"subjects": normalized_subjects})
    if checked_declared_sha != recomputed_sha:
        raise ValueError(
            f"{field_name}_sha256 mismatch: declared {checked_declared_sha}, "
            f"recomputed {recomputed_sha}."
        )
    return normalized_subjects, seen_ids, recomputed_sha


def _evaluate_mmseqs2_sequence_screen_against_verified_plan(
    evidence_bundle: Mapping[str, Any],
    *,
    verified_plan: Mapping[str, Any],
    bound_inventory: Mapping[str, Any],
    context: str = "evidence_bundle",
) -> dict[str, Any]:
    """Internal helper: evaluate MMseqs2 TSV evidence against an already-revalidated plan and bound inventory."""
    if not isinstance(evidence_bundle, Mapping):
        raise ValueError(
            f"{context} must be a Mapping, got {type(evidence_bundle).__name__}."
        )
    _assert_no_forged_dedup_claims(evidence_bundle, context=context)

    unknown_top = set(evidence_bundle.keys()) - _MMSEQS2_EVIDENCE_BUNDLE_REQUIRED_KEYS
    if unknown_top:
        raise ValueError(
            f"Unsupported top-level keys in {context}: {sorted(unknown_top)}."
        )
    missing_top = _MMSEQS2_EVIDENCE_BUNDLE_REQUIRED_KEYS - set(evidence_bundle.keys())
    if missing_top:
        raise ValueError(
            f"Missing required top-level keys in {context}: {sorted(missing_top)}."
        )
    if evidence_bundle.get("schema") != MMSEQS2_EVIDENCE_BUNDLE_SCHEMA:
        raise ValueError(
            f"{context}.schema must be {MMSEQS2_EVIDENCE_BUNDLE_SCHEMA!r}, "
            f"got {evidence_bundle.get('schema')!r}."
        )

    bundle_plan_sha = validate_sha256(
        evidence_bundle.get("dedup_pair_plan_receipt_sha256"),
        field_name=f"{context}.dedup_pair_plan_receipt_sha256",
    )
    if bundle_plan_sha != verified_plan["dedup_pair_plan_receipt_sha256"]:
        raise ValueError(
            f"{context}.dedup_pair_plan_receipt_sha256 ({bundle_plan_sha}) "
            f"does not match verified plan receipt ({verified_plan['dedup_pair_plan_receipt_sha256']})."
        )

    bundle_synth = validate_strict_bool(
        evidence_bundle.get("synthetic_fixture"),
        field_name=f"{context}.synthetic_fixture",
    )
    if bundle_synth != verified_plan["synthetic_fixture"]:
        raise ValueError(
            f"{context}.synthetic_fixture ({bundle_synth}) must match "
            f"verified_plan.synthetic_fixture ({verified_plan['synthetic_fixture']})."
        )

    raw_invocations = evidence_bundle.get("invocations")
    if not isinstance(raw_invocations, list):
        raise ValueError(
            f"{context}.invocations must be a list of 1..{MAX_MMSEQS2_INVOCATIONS} "
            f"invocation mappings."
        )
    planned_mmseqs_count = len(verified_plan["mmseqs2_sequence_comparisons"])
    if planned_mmseqs_count == 0:
        if len(raw_invocations) != 0:
            raise ValueError(
                f"{context}.invocations must be empty ([]) when verified_plan.mmseqs2_sequence_comparisons "
                f"is empty (0 eligible sequence comparisons planned), got {len(raw_invocations)} extraneous invocation(s)."
            )
    else:
        if (
            len(raw_invocations) < 1
            or len(raw_invocations) > MAX_MMSEQS2_INVOCATIONS
        ):
            raise ValueError(
                f"{context}.invocations must be a list of 1..{MAX_MMSEQS2_INVOCATIONS} "
                f"invocation mappings."
            )

    all_chains_by_id: dict[str, dict[str, Any]] = {}
    eligible_chains_by_id: dict[str, dict[str, Any]] = {}
    for owner_list in (
        bound_inventory["candidate_targets"],
        bound_inventory["development_exclusions"],
    ):
        for owner in owner_list:
            for ch in owner["polymer_chains"]:
                sc_id = str(ch["structural_chain_id"])
                seq_str = str(ch["sequence"])
                ch_info = {
                    "structural_chain_id": sc_id,
                    "sequence_length": int(ch["sequence_length"]),
                    "sequence_sha256": sha256_bytes(
                        seq_str.encode("ascii"),
                        field_name=f"sequence[{sc_id}]",
                    ),
                    "chain_coord_sha256": str(ch["chain_coord_sha256"]),
                    "mmseqs2_sequence_screen_eligible": bool(
                        ch["mmseqs2_sequence_screen_eligible"]
                    ),
                }
                all_chains_by_id[sc_id] = ch_info
                if ch_info["mmseqs2_sequence_screen_eligible"]:
                    eligible_chains_by_id[sc_id] = ch_info

    planned_mmseqs_by_key: dict[tuple[str, ...], dict[str, Any]] = {}
    for comp in verified_plan["mmseqs2_sequence_comparisons"]:
        ck = tuple(str(x) for x in comp["comparison_key"])
        planned_mmseqs_by_key[ck] = comp

    seen_invocation_ids: set[str] = set()
    targeted_by_invocation: dict[tuple[str, ...], str] = {}
    covered_by_invocation: dict[tuple[str, ...], str] = {}
    blocking_by_comparison_key: dict[tuple[str, ...], bool] = {}
    reported_row_by_comparison_key: dict[tuple[str, ...], dict[str, Any]] = {}
    role_token_to_subject_sha256: dict[str, tuple[str, str]] = {}
    seen_non_subject_role_tokens: dict[str, str] = {}

    invocation_summaries: list[dict[str, Any]] = []
    observed_flags_by_invocation: dict[str, dict[str, str]] = {}

    for inv_idx, inv in enumerate(raw_invocations):
        inv_ctx = f"evidence_bundle.invocations[{inv_idx}]"
        if not isinstance(inv, Mapping):
            raise ValueError(f"{inv_ctx} must be a mapping.")
        _assert_no_forged_dedup_claims(inv, context=inv_ctx)

        unknown_inv = set(inv.keys()) - _MMSEQS2_INVOCATION_ALLOWED_KEYS
        if unknown_inv:
            raise ValueError(
                f"Unsupported keys in {inv_ctx}: {sorted(unknown_inv)}."
            )
        missing_inv = _MMSEQS2_INVOCATION_REQUIRED_KEYS - set(inv.keys())
        if missing_inv:
            raise ValueError(
                f"Missing required keys in {inv_ctx}: {sorted(missing_inv)}."
            )

        inv_id = _validate_non_reserved_dedup_identifier(
            inv.get("invocation_id"), field_name=f"{inv_ctx}.invocation_id"
        )
        if inv_id in seen_invocation_ids:
            raise ValueError(
                f"Duplicate invocation_id {inv_id!r} in evidence_bundle.invocations."
            )
        seen_invocation_ids.add(inv_id)

        screen_mode = validate_non_empty_str(
            inv.get("screen_mode"), field_name=f"{inv_ctx}.screen_mode"
        )
        if screen_mode not in ALLOWED_MMSEQS2_SCREEN_MODES:
            raise ValueError(
                f"{inv_ctx}.screen_mode must be one of {list(ALLOWED_MMSEQS2_SCREEN_MODES)}, "
                f"got {screen_mode!r}."
            )
        direction = validate_non_empty_str(
            inv.get("direction"), field_name=f"{inv_ctx}.direction"
        )
        if direction not in ALLOWED_MMSEQS2_DIRECTIONS_BY_SCREEN[screen_mode]:
            raise ValueError(
                f"{inv_ctx}.direction for screen_mode={screen_mode!r} must be one of "
                f"{list(ALLOWED_MMSEQS2_DIRECTIONS_BY_SCREEN[screen_mode])}, got {direction!r}."
            )
        pair_scope = validate_non_empty_str(
            inv.get("pair_scope"), field_name=f"{inv_ctx}.pair_scope"
        )
        if pair_scope not in _ALLOWED_MMSEQS2_INVOCATION_PAIR_SCOPES:
            raise ValueError(
                f"{inv_ctx}.pair_scope must be one of "
                f"{sorted(_ALLOWED_MMSEQS2_INVOCATION_PAIR_SCOPES)}, got {pair_scope!r}."
            )

        q_subjects, q_ids, q_inv_sha = _validate_mmseqs2_subject_inventory(
            inv.get("query_subject_inventory"),
            inv.get("query_subject_inventory_sha256"),
            eligible_chains_by_id=eligible_chains_by_id,
            all_chains_by_id=all_chains_by_id,
            field_name=f"{inv_ctx}.query_subject_inventory",
        )
        t_subjects, t_ids, t_inv_sha = _validate_mmseqs2_subject_inventory(
            inv.get("target_subject_inventory"),
            inv.get("target_subject_inventory_sha256"),
            eligible_chains_by_id=eligible_chains_by_id,
            all_chains_by_id=all_chains_by_id,
            field_name=f"{inv_ctx}.target_subject_inventory",
        )

        # Determine which planned comparison keys fall in this invocation's Cartesian product
        matching_planned_keys: dict[tuple[str, str], tuple[str, ...]] = {}
        for ck, comp in planned_mmseqs_by_key.items():
            if comp["screen_mode"] != screen_mode or comp["direction"] != direction:
                continue
            if pair_scope != "all_planned_scopes" and comp["pair_scope"] != pair_scope:
                continue
            q_sc = str(comp["query_structural_chain_id"])
            t_sc = str(comp["target_structural_chain_id"])
            if q_sc in q_ids and t_sc in t_ids:
                qt_pair = (q_sc, t_sc)
                if qt_pair in matching_planned_keys:
                    raise ValueError(
                        f"{inv_ctx} ambiguously matches multiple planned comparisons for "
                        f"query/target pair {list(qt_pair)}."
                    )
                matching_planned_keys[qt_pair] = ck

        if not matching_planned_keys:
            raise ValueError(
                f"{inv_ctx} ({inv_id!r}) does not match any planned MMseqs2 comparisons "
                f"in verified_plan."
            )

        for ck in matching_planned_keys.values():
            if ck in targeted_by_invocation:
                raise ValueError(
                    f"{inv_ctx} ({inv_id!r}) duplicates planned comparison {list(ck)} "
                    f"already targeted by invocation {targeted_by_invocation[ck]!r}."
                )
            targeted_by_invocation[ck] = inv_id

        declared_tsv_sha = validate_sha256(
            inv.get("raw_tsv_sha256"), field_name=f"{inv_ctx}.raw_tsv_sha256"
        )
        parsed_tsv = parse_mmseqs2_tsv_bytes(
            inv.get("raw_tsv_bytes"),
            expected_tsv_sha256=declared_tsv_sha,
            allowed_query_chain_ids=q_ids,
            allowed_target_chain_ids=t_ids,
            allowed_planned_pairs=set(matching_planned_keys.keys()),
            screen_mode=screen_mode,
            field_name=f"{inv_ctx}.raw_tsv_bytes",
        )

        if "declared_row_count" in inv:
            dec_rows = validate_strict_int(
                inv.get("declared_row_count"),
                field_name=f"{inv_ctx}.declared_row_count",
                min_value=0,
            )
            if dec_rows != parsed_tsv["row_count"]:
                raise ValueError(
                    f"{inv_ctx}.declared_row_count ({dec_rows}) does not match "
                    f"recomputed TSV row_count ({parsed_tsv['row_count']})."
                )
        if "declared_blocking_hit_count" in inv:
            dec_blocks = validate_strict_int(
                inv.get("declared_blocking_hit_count"),
                field_name=f"{inv_ctx}.declared_blocking_hit_count",
                min_value=0,
            )
            if dec_blocks != parsed_tsv["blocking_hit_count"]:
                raise ValueError(
                    f"{inv_ctx}.declared_blocking_hit_count ({dec_blocks}) does not match "
                    f"recomputed TSV blocking_hit_count ({parsed_tsv['blocking_hit_count']})."
                )

        cmd_prov = _validate_and_parse_mmseqs2_command_provenances(
            inv.get("search_command_provenance"),
            inv.get("conversion_command_provenance"),
            screen_mode=screen_mode,
            raw_tsv_sha256=parsed_tsv["raw_tsv_sha256"],
            context=inv_ctx,
        )
        q_role_name = str(cmd_prov["query_role_name"])
        t_role_name = str(cmd_prov["target_role_name"])
        q_role_tok = str(cmd_prov["query_role_token"])
        t_role_tok = str(cmd_prov["target_role_token"])
        non_subj_toks: frozenset[str] = cmd_prov["non_subject_role_tokens"]

        if q_role_tok == t_role_tok and q_inv_sha != t_inv_sha:
            raise ValueError(
                f"{inv_ctx} ({inv_id!r}) uses identical {q_role_name!r} and {t_role_name!r} "
                f"positional role token {q_role_tok!r} for distinct "
                f"query_subject_inventory_sha256 ({q_inv_sha}) and "
                f"target_subject_inventory_sha256 ({t_inv_sha})."
            )
        for non_subj_tok in sorted(non_subj_toks):
            if non_subj_tok in role_token_to_subject_sha256:
                prev_inv_id, _ = role_token_to_subject_sha256[non_subj_tok]
                raise ValueError(
                    f"{inv_ctx} ({inv_id!r}) non-subject positional role token {non_subj_tok!r} "
                    f"collides with query/target subject role token from invocation {prev_inv_id!r}."
                )
            seen_non_subject_role_tokens.setdefault(non_subj_tok, inv_id)

        for subj_role_label, subj_tok, subj_sha in (
            (q_role_name, q_role_tok, q_inv_sha),
            (t_role_name, t_role_tok, t_inv_sha),
        ):
            if subj_tok in seen_non_subject_role_tokens:
                prev_inv_id = seen_non_subject_role_tokens[subj_tok]
                raise ValueError(
                    f"{inv_ctx} ({inv_id!r}) {subj_role_label!r} positional role token {subj_tok!r} "
                    f"collides with non-subject positional role token from invocation {prev_inv_id!r}."
                )
            if subj_tok in role_token_to_subject_sha256:
                prev_inv_id, prev_sha = role_token_to_subject_sha256[subj_tok]
                if prev_sha != subj_sha:
                    raise ValueError(
                        f"{inv_ctx} ({inv_id!r}) binds positional role {subj_role_label!r} token "
                        f"{subj_tok!r} to subject_inventory_sha256 {subj_sha}, conflicting with "
                        f"invocation {prev_inv_id!r} binding to {prev_sha}."
                    )
            else:
                role_token_to_subject_sha256[subj_tok] = (inv_id, subj_sha)

        if not cmd_prov["invocation_completed"] and parsed_tsv["row_count"] > 0:
            raise ValueError(
                f"{inv_ctx} ({inv_id!r}) has incomplete command provenance "
                f"(search_completed={cmd_prov['search_completed']}, "
                f"conversion_completed={cmd_prov['conversion_completed']}) "
                f"but reports {parsed_tsv['row_count']} alignment rows."
            )

        observed_flags_by_invocation[inv_id] = cmd_prov[
            "observed_completeness_affecting_search_flags"
        ]

        rows_by_qt = {
            (
                r["query_structural_chain_id"],
                r["target_structural_chain_id"],
            ): r
            for r in parsed_tsv["rows"]
        }
        covered_count_for_inv = 0
        if cmd_prov["invocation_completed"]:
            for qt_pair, ck in matching_planned_keys.items():
                covered_by_invocation[ck] = inv_id
                covered_count_for_inv += 1
                if qt_pair in rows_by_qt:
                    row_rec = rows_by_qt[qt_pair]
                    reported_row_by_comparison_key[ck] = row_rec
                    blocking_by_comparison_key[ck] = bool(
                        row_rec["blocks_disjointness"]
                    )
                else:
                    blocking_by_comparison_key[ck] = False

        invocation_summaries.append(
            {
                "invocation_id": inv_id,
                "screen_mode": screen_mode,
                "direction": direction,
                "pair_scope": pair_scope,
                "query_subject_count": len(q_subjects),
                "query_subject_inventory_sha256": q_inv_sha,
                "target_subject_count": len(t_subjects),
                "target_subject_inventory_sha256": t_inv_sha,
                "conversion_mode": cmd_prov["conversion_mode"],
                "format_contract": cmd_prov["format_contract"],
                "value_scale": cmd_prov["value_scale"],
                "binary_sha256": cmd_prov["binary_sha256"],
                "binary_version": cmd_prov["binary_version"],
                "search_argv": cmd_prov["search_argv"],
                "conversion_argv": cmd_prov["conversion_argv"],
                "search_positional_roles": cmd_prov["search_positional_roles"],
                "conversion_positional_roles": cmd_prov[
                    "conversion_positional_roles"
                ],
                "subject_role_bindings": {
                    q_role_name: {
                        "role_token": q_role_tok,
                        "subject_inventory_sha256": q_inv_sha,
                    },
                    t_role_name: {
                        "role_token": t_role_tok,
                        "subject_inventory_sha256": t_inv_sha,
                    },
                },
                "search_completed": cmd_prov["search_completed"],
                "search_return_code": cmd_prov["search_return_code"],
                "search_result_sha256": cmd_prov["search_result_sha256"],
                "conversion_completed": cmd_prov["conversion_completed"],
                "conversion_return_code": cmd_prov["conversion_return_code"],
                "input_search_result_sha256": cmd_prov[
                    "input_search_result_sha256"
                ],
                "raw_tsv_sha256": parsed_tsv["raw_tsv_sha256"],
                "raw_tsv_byte_length": parsed_tsv["raw_byte_length"],
                "invocation_completed": cmd_prov["invocation_completed"],
                "targeted_planned_comparison_count": len(matching_planned_keys),
                "covered_planned_comparison_count": covered_count_for_inv,
                "reported_row_count": parsed_tsv["row_count"],
                "blocking_hit_count": parsed_tsv["blocking_hit_count"],
                "observed_completeness_affecting_search_flags": cmd_prov[
                    "observed_completeness_affecting_search_flags"
                ],
                "rows": parsed_tsv["rows"],
            }
        )

    # Compute overall comparison key classifications in canonical order
    all_planned_keys_sorted = sorted(planned_mmseqs_by_key.keys())
    covered_keys_sorted = [
        list(ck) for ck in all_planned_keys_sorted if ck in covered_by_invocation
    ]
    unassessed_keys_sorted = [
        list(ck)
        for ck in all_planned_keys_sorted
        if ck not in covered_by_invocation
    ]
    blocking_keys_sorted = [
        list(ck)
        for ck in all_planned_keys_sorted
        if blocking_by_comparison_key.get(ck, False)
    ]

    # Build per-accession-pair summaries across primary_bidirectional and both domain_coverage_guard directions
    pair_screen_summaries: list[dict[str, Any]] = []
    blocked_accession_pair_count = 0
    unassessed_accession_pair_count = 0
    covered_no_blocking_accession_pair_count = 0
    no_eligible_chains_accession_pair_count = 0

    all_accession_pairs: list[tuple[str, list[str], str, str]] = []
    for p in verified_plan["target_to_development_pairs"]:
        all_accession_pairs.append(
            (
                "target_to_development",
                list(p["pair_key"]),
                str(p["candidate_target_id"]),
                str(p["development_accession"]),
            )
        )
    for p in verified_plan["in_cohort_target_pairs"]:
        all_accession_pairs.append(
            (
                "in_cohort",
                list(p["pair_key"]),
                str(p["left_target_id"]),
                str(p["right_target_id"]),
            )
        )

    for p_scope, p_key, left_owner, right_owner in all_accession_pairs:
        pair_comps = [
            (tuple(str(x) for x in c["comparison_key"]), c)
            for c in verified_plan["mmseqs2_sequence_comparisons"]
            if c["pair_scope"] == p_scope
            and str(c["left_owner_id"]) == left_owner
            and str(c["right_owner_id"]) == right_owner
        ]
        if not pair_comps:
            # Counts accession pairs with zero planned MMseqs2 sequence comparison
            # products (planned_mmseqs2_comparisons == 0, which occurs whenever at
            # least one endpoint of the accession pair has no polymer chains with
            # sequence_length >= 25; does not assert that neither endpoint has
            # eligible chains).
            no_eligible_chains_accession_pair_count += 1
            pair_screen_summaries.append(
                {
                    "pair_scope": p_scope,
                    "pair_key": p_key,
                    "planned_mmseqs2_comparisons": 0,
                    "covered_mmseqs2_comparisons": 0,
                    "unassessed_mmseqs2_comparisons": 0,
                    "blocking_mmseqs2_comparisons": 0,
                    "primary_bidirectional_status": "zero_eligible_sequence_comparisons",
                    "domain_coverage_guard_left_to_right_status": "zero_eligible_sequence_comparisons",
                    "domain_coverage_guard_right_to_left_status": "zero_eligible_sequence_comparisons",
                    "pair_mmseqs2_status": "zero_eligible_sequence_comparisons_requires_usalign",
                }
            )
            continue

        def _slot_status(mode_name: str, dir_name: str) -> str:
            slot_cks = [
                ck
                for ck, c in pair_comps
                if c["screen_mode"] == mode_name and c["direction"] == dir_name
            ]
            if any(blocking_by_comparison_key.get(ck, False) for ck in slot_cks):
                return "blocked_by_hit"
            if any(ck not in covered_by_invocation for ck in slot_cks):
                return "unassessed_incomplete_coverage"
            return "covered_no_blocking_hit"

        prim_st = _slot_status("primary_bidirectional", "bidirectional")
        guard_ltr_st = _slot_status("domain_coverage_guard", "left_to_right")
        guard_rtl_st = _slot_status("domain_coverage_guard", "right_to_left")

        p_planned = len(pair_comps)
        p_covered = sum(1 for ck, _ in pair_comps if ck in covered_by_invocation)
        p_unassessed = p_planned - p_covered
        p_blocking = sum(
            1
            for ck, _ in pair_comps
            if blocking_by_comparison_key.get(ck, False)
        )

        if p_blocking > 0:
            pair_status = "blocked_by_mmseqs2_hit"
            blocked_accession_pair_count += 1
        elif p_unassessed > 0:
            pair_status = "unassessed_incomplete_coverage"
            unassessed_accession_pair_count += 1
        else:
            pair_status = "covered_no_blocking_hit_unverified_pending_search_settings_and_usalign"
            covered_no_blocking_accession_pair_count += 1

        pair_screen_summaries.append(
            {
                "pair_scope": p_scope,
                "pair_key": p_key,
                "planned_mmseqs2_comparisons": p_planned,
                "covered_mmseqs2_comparisons": p_covered,
                "unassessed_mmseqs2_comparisons": p_unassessed,
                "blocking_mmseqs2_comparisons": p_blocking,
                "primary_bidirectional_status": prim_st,
                "domain_coverage_guard_left_to_right_status": guard_ltr_st,
                "domain_coverage_guard_right_to_left_status": guard_rtl_st,
                "pair_mmseqs2_status": pair_status,
            }
        )

    total_planned = len(all_planned_keys_sorted)
    total_covered = len(covered_keys_sorted)
    total_unassessed = len(unassessed_keys_sorted)
    total_blocking = len(blocking_keys_sorted)

    if total_planned == 0:
        stage3_status = MMSEQS2_EMPTY_DOMAIN_STAGE3_STATUS
        mmseqs2_parser_status = MMSEQS2_EMPTY_DOMAIN_PARSER_STATUS
        coverage_status = MMSEQS2_EMPTY_DOMAIN_COVERAGE_STATUS
        overall_status = MMSEQS2_EMPTY_DOMAIN_OVERALL_STATUS
    else:
        stage3_status = MMSEQS2_PARSER_STAGE3_STATUS
        mmseqs2_parser_status = MMSEQS2_PARSER_STATUS
        if total_unassessed == 0:
            coverage_status = "declared_complete_all_planned_comparisons_covered"
        else:
            coverage_status = "incomplete_missing_planned_comparisons"

        if total_blocking > 0:
            overall_status = "blocked_by_mmseqs2_sequence_similarity"
        elif total_unassessed > 0:
            overall_status = "unassessed_incomplete_screen_coverage"
        else:
            overall_status = (
                "no_blocking_hits_in_declared_completed_invocations_"
                "unverified_pending_search_settings_and_usalign"
            )

    # Compute canonical digest of the evidence bundle (replacing raw_tsv_bytes with raw_tsv_sha256)
    serializable_invocations_for_digest = []
    for inv in raw_invocations:
        inv_copy = {k: v for k, v in inv.items() if k != "raw_tsv_bytes"}
        serializable_invocations_for_digest.append(inv_copy)
    evidence_bundle_sha256 = canonical_json_sha256(
        {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": bundle_plan_sha,
            "synthetic_fixture": bundle_synth,
            "invocations": serializable_invocations_for_digest,
        }
    )

    plan_scope = copy.deepcopy(verified_plan["coverage_and_verification_scope"])
    plan_scope.update(
        {
            "execution_verified": False,
            "native_format_verified": False,
            "search_completeness_verified": False,
            "mmseqs2_screen_executed": False,
            "usalign_screen_executed": False,
            "scores_parsed": False,
            "cohort_disjointness_verified": False,
            "disjointness_verified": False,
            "dedup_passed": False,
            "screen_passed": False,
            "ready_for_enrollment": False,
        }
    )

    receipt_payload: dict[str, Any] = {
        "schema": MMSEQS2_SCREEN_RECEIPT_SCHEMA,
        "stage3_status": stage3_status,
        "mmseqs2_parser_status": mmseqs2_parser_status,
        "mmseqs2_screen_coverage_status": coverage_status,
        "mmseqs2_overall_assessment_status": overall_status,
        "mmseqs2_search_settings_status": MMSEQS2_SEARCH_SETTINGS_STATUS,
        "dedup_pair_plan_receipt_sha256": verified_plan[
            "dedup_pair_plan_receipt_sha256"
        ],
        "dedup_inventory_receipt_sha256": verified_plan[
            "dedup_inventory_receipt_sha256"
        ],
        "raw_inventory_sha256": verified_plan["raw_inventory_sha256"],
        "canonical_inventory_sha256": verified_plan[
            "canonical_inventory_sha256"
        ],
        "evidence_bundle_sha256": evidence_bundle_sha256,
        "synthetic_fixture": bundle_synth,
        "coverage_and_verification_scope": plan_scope,
        "native_output_format_contract": {
            "format_contract": MMSEQS2_TSV_FORMAT_CONTRACT,
            "required_format_output_spec": MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC,
            "required_value_scale": MMSEQS2_REQUIRED_VALUE_SCALE,
            "native_format_verified": False,
            "native_output_witness_status": MMSEQS2_NATIVE_OUTPUT_WITNESS_STATUS,
            "engineering_parser_bounds": {
                "max_invocations": MAX_MMSEQS2_INVOCATIONS,
                "max_tsv_raw_bytes": MAX_MMSEQS2_TSV_RAW_BYTES,
                "max_tsv_rows": MAX_MMSEQS2_TSV_ROWS,
                "max_tsv_line_chars": MAX_MMSEQS2_TSV_LINE_CHARS,
                "max_tsv_field_chars": MAX_MMSEQS2_TSV_FIELD_CHARS,
            },
        },
        "search_settings_provenance": {
            "mmseqs2_search_settings_status": MMSEQS2_SEARCH_SETTINGS_STATUS,
            "search_completeness_verified": False,
            "observed_completeness_affecting_flags_by_invocation": observed_flags_by_invocation,
            "unresolved_reason": (
                "U02 locks --min-seq-id 0.30 -c 0.80 --cov-mode 0 and "
                "--min-seq-id 0.30 -c 0.50 --cov-mode 1, but sensitivity (-s), "
                "E-value (-e), and hit-limit (--max-seqs) search-completeness "
                "parameters are not yet frozen."
            ),
        },
        "unresolved_bindings": copy.deepcopy(verified_plan["unresolved_bindings"]),
        "source_pins": copy.deepcopy(verified_plan["source_pins"]),
        "u02_policy_parameters": copy.deepcopy(U02_POLICY_PARAMETERS),
        "invocation_summaries": invocation_summaries,
        "counts": {
            "invocation_count": len(invocation_summaries),
            "completed_invocation_count": sum(
                1 for s in invocation_summaries if s["invocation_completed"]
            ),
            "incomplete_invocation_count": sum(
                1 for s in invocation_summaries if not s["invocation_completed"]
            ),
            "planned_mmseqs2_comparisons": total_planned,
            "covered_mmseqs2_comparisons": total_covered,
            "unassessed_mmseqs2_comparisons": total_unassessed,
            "reported_alignment_rows": len(reported_row_by_comparison_key),
            "blocking_mmseqs2_comparisons": total_blocking,
            "covered_non_blocking_mmseqs2_comparisons": total_covered
            - total_blocking,
            "total_accession_pairs": len(all_accession_pairs),
            "blocked_accession_pairs": blocked_accession_pair_count,
            "unassessed_accession_pairs": unassessed_accession_pair_count,
            "covered_no_blocking_accession_pairs": covered_no_blocking_accession_pair_count,
            # Historical counter key preserved: counts accession pairs whose
            # eligible sequence comparison product is empty
            # (planned_mmseqs2_comparisons == 0 because at least one endpoint
            # has no polymer chains with sequence_length >= 25), not only pairs
            # where both endpoints lack eligible chains.
            "no_eligible_chains_accession_pairs": no_eligible_chains_accession_pair_count,
        },
        "comparison_key_set_digests": {
            "covered_comparison_keys_sha256": canonical_json_sha256(
                {"keys": covered_keys_sorted}
            ),
            "unassessed_comparison_keys_sha256": canonical_json_sha256(
                {"keys": unassessed_keys_sorted}
            ),
            "blocking_comparison_keys_sha256": canonical_json_sha256(
                {"keys": blocking_keys_sorted}
            ),
        },
        "blocking_comparison_keys": blocking_keys_sorted,
        "unassessed_comparison_keys": unassessed_keys_sorted,
        "pair_screen_summaries": pair_screen_summaries,
        "sequence_fold_dedup_verified": False,
        "registration_status": REGISTRATION_STATUS,
    }
    stamped = stamp_result_free_receipt(receipt_payload)
    stamped["mmseqs2_screen_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def evaluate_mmseqs2_sequence_screen(
    evidence_bundle: Mapping[str, Any],
    *,
    plan_receipt: bytes | Mapping[str, Any],
    inventory_source: bytes | Mapping[str, Any],
    expected_inventory_sha256: str | None = None,
    dev_exclusions: bytes | str | Path | Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Parse and evaluate bounded MMseqs2 sequence-screen TSV evidence against a verified pair plan.

    Revalidates ``plan_receipt`` and ``inventory_source`` through
    :func:`verify_dedup_comparison_plan` and :func:`bind_dedup_inventory`, binds
    search and conversion command provenances, subject inventories, and raw TSV
    digests, derives planned-comparison coverage strictly from completed invocation
    subject Cartesian products (distinct from reported hits), and recomputes all
    U02 hit predicates from raw fractional TSV rows without promoting unverified
    execution, native output layout, or unresolved search-completeness settings.
    Note: ``counts["no_eligible_chains_accession_pairs"]`` preserves its existing
    key name and counts accession pairs with zero planned MMseqs2 sequence
    comparisons (``planned_mmseqs2_comparisons == 0``, which occurs whenever at
    least one endpoint of the pair has no polymer chains with
    ``sequence_length >= 25``, not only when both endpoints have zero eligible
    chains).
    """
    _reject_extra_kwargs(extra_kwargs, context="evaluate_mmseqs2_sequence_screen")
    if not isinstance(evidence_bundle, Mapping):
        raise ValueError(
            f"evidence_bundle must be a Mapping, got {type(evidence_bundle).__name__}."
        )
    _assert_no_forged_dedup_claims(evidence_bundle, context="evidence_bundle")

    unknown_top = set(evidence_bundle.keys()) - _MMSEQS2_EVIDENCE_BUNDLE_REQUIRED_KEYS
    if unknown_top:
        raise ValueError(
            f"Unsupported top-level keys in evidence_bundle: {sorted(unknown_top)}."
        )
    missing_top = _MMSEQS2_EVIDENCE_BUNDLE_REQUIRED_KEYS - set(evidence_bundle.keys())
    if missing_top:
        raise ValueError(
            f"Missing required top-level keys in evidence_bundle: {sorted(missing_top)}."
        )
    if evidence_bundle.get("schema") != MMSEQS2_EVIDENCE_BUNDLE_SCHEMA:
        raise ValueError(
            f"evidence_bundle.schema must be {MMSEQS2_EVIDENCE_BUNDLE_SCHEMA!r}, "
            f"got {evidence_bundle.get('schema')!r}."
        )

    verified_plan = verify_dedup_comparison_plan(
        plan_receipt,
        inventory_source=inventory_source,
        expected_inventory_sha256=expected_inventory_sha256,
        dev_exclusions=dev_exclusions,
    )
    normalized_inv_src: bytes | Mapping[str, Any] = (
        canonical_json_bytes(inventory_source)
        if isinstance(inventory_source, Mapping)
        else inventory_source
    )
    bound_inventory = bind_dedup_inventory(
        normalized_inv_src,
        expected_inventory_sha256=expected_inventory_sha256,
        dev_exclusions=dev_exclusions,
    )
    return _evaluate_mmseqs2_sequence_screen_against_verified_plan(
        evidence_bundle,
        verified_plan=verified_plan,
        bound_inventory=bound_inventory,
        context="evidence_bundle",
    )


def _verify_mmseqs2_screen_receipt_against_expected(
    screen_receipt: bytes | Mapping[str, Any],
    *,
    expected_receipt: Mapping[str, Any],
    context: str = "screen_receipt",
) -> dict[str, Any]:
    """Internal helper: verify an MMseqs2 screen receipt against a freshly recomputed expected_receipt."""
    if isinstance(screen_receipt, bytes):
        parsed_receipt = parse_strict_json_bytes(
            screen_receipt, field_name=context
        )
        if screen_receipt != canonical_json_bytes(parsed_receipt):
            raise ValueError(
                f"{context} raw bytes must be canonical UTF-8 JSON bytes "
                f"(sorted keys, compact separators)."
            )
    elif isinstance(screen_receipt, Mapping):
        _assert_no_forged_dedup_claims(screen_receipt, context=context)
        parsed_receipt = parse_strict_json_bytes(
            canonical_json_bytes(screen_receipt),
            field_name=context,
        )
    else:
        raise ValueError(
            f"{context} must be canonical UTF-8 JSON bytes or a Mapping, "
            f"got {type(screen_receipt).__name__}."
        )

    _assert_no_forged_dedup_claims(parsed_receipt, context=context)
    unknown_keys = set(parsed_receipt.keys()) - _MMSEQS2_SCREEN_RECEIPT_REQUIRED_KEYS
    if unknown_keys:
        raise ValueError(
            f"Unsupported top-level keys in {context}: {sorted(unknown_keys)}."
        )
    missing_keys = _MMSEQS2_SCREEN_RECEIPT_REQUIRED_KEYS - set(
        parsed_receipt.keys()
    )
    if missing_keys:
        raise ValueError(
            f"Missing required top-level keys in {context}: {sorted(missing_keys)}."
        )
    if parsed_receipt.get("schema") != MMSEQS2_SCREEN_RECEIPT_SCHEMA:
        raise ValueError(
            f"{context}.schema must be {MMSEQS2_SCREEN_RECEIPT_SCHEMA!r}, "
            f"got {parsed_receipt.get('schema')!r}."
        )

    declared_receipt_sha = validate_sha256(
        parsed_receipt.get("mmseqs2_screen_receipt_sha256"),
        field_name=f"{context}.mmseqs2_screen_receipt_sha256",
    )

    for status_key in (
        "stage3_status",
        "mmseqs2_parser_status",
        "mmseqs2_screen_coverage_status",
        "mmseqs2_overall_assessment_status",
        "mmseqs2_search_settings_status",
        "coverage_and_verification_scope",
        "native_output_format_contract",
        "search_settings_provenance",
        "unresolved_bindings",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "sequence_fold_dedup_verified",
        "selected_identifier",
    ):
        if parsed_receipt.get(status_key) != expected_receipt.get(status_key):
            raise ValueError(
                f"{context}.{status_key} is derived and not caller-authoritative: "
                f"observed {parsed_receipt.get(status_key)!r}, "
                f"expected {expected_receipt.get(status_key)!r}."
            )

    for content_key in (
        "dedup_pair_plan_receipt_sha256",
        "dedup_inventory_receipt_sha256",
        "raw_inventory_sha256",
        "canonical_inventory_sha256",
        "evidence_bundle_sha256",
        "synthetic_fixture",
        "source_pins",
        "u02_policy_parameters",
        "invocation_summaries",
        "counts",
        "comparison_key_set_digests",
        "blocking_comparison_keys",
        "unassessed_comparison_keys",
        "pair_screen_summaries",
    ):
        if parsed_receipt.get(content_key) != expected_receipt.get(content_key):
            raise ValueError(
                f"{context}.{content_key} does not match deterministic "
                f"re-evaluation from raw TSV evidence and verified pair plan."
            )

    without_self_sha = {
        k: v
        for k, v in parsed_receipt.items()
        if k != "mmseqs2_screen_receipt_sha256"
    }
    recomputed_sha = canonical_json_sha256(without_self_sha)
    if (
        declared_receipt_sha != recomputed_sha
        or declared_receipt_sha != expected_receipt["mmseqs2_screen_receipt_sha256"]
    ):
        raise ValueError(
            f"{context}.mmseqs2_screen_receipt_sha256 mismatch: declared "
            f"{declared_receipt_sha}, recomputed {recomputed_sha}, expected "
            f"{expected_receipt['mmseqs2_screen_receipt_sha256']}."
        )

    return dict(expected_receipt)


def verify_mmseqs2_sequence_screen_receipt(
    screen_receipt: bytes | Mapping[str, Any],
    *,
    evidence_bundle: Mapping[str, Any],
    plan_receipt: bytes | Mapping[str, Any],
    inventory_source: bytes | Mapping[str, Any],
    expected_inventory_sha256: str | None = None,
    dev_exclusions: bytes | str | Path | Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify an MMseqs2 sequence-screen receipt by rebuilding from raw TSV evidence, pair plan, and inventory."""
    _reject_extra_kwargs(
        extra_kwargs, context="verify_mmseqs2_sequence_screen_receipt"
    )
    # Validate receipt shape and status guards first before expensive re-evaluation
    if isinstance(screen_receipt, bytes):
        parsed_receipt = parse_strict_json_bytes(
            screen_receipt, field_name="screen_receipt"
        )
        if screen_receipt != canonical_json_bytes(parsed_receipt):
            raise ValueError(
                "screen_receipt raw bytes must be canonical UTF-8 JSON bytes "
                "(sorted keys, compact separators)."
            )
    elif isinstance(screen_receipt, Mapping):
        _assert_no_forged_dedup_claims(screen_receipt, context="screen_receipt")
        parsed_receipt = parse_strict_json_bytes(
            canonical_json_bytes(screen_receipt),
            field_name="screen_receipt",
        )
    else:
        raise ValueError(
            f"screen_receipt must be canonical UTF-8 JSON bytes or a Mapping, "
            f"got {type(screen_receipt).__name__}."
        )
    _assert_no_forged_dedup_claims(parsed_receipt, context="screen_receipt")
    unknown_keys = set(parsed_receipt.keys()) - _MMSEQS2_SCREEN_RECEIPT_REQUIRED_KEYS
    if unknown_keys:
        raise ValueError(
            f"Unsupported top-level keys in screen_receipt: {sorted(unknown_keys)}."
        )
    missing_keys = _MMSEQS2_SCREEN_RECEIPT_REQUIRED_KEYS - set(
        parsed_receipt.keys()
    )
    if missing_keys:
        raise ValueError(
            f"Missing required top-level keys in screen_receipt: {sorted(missing_keys)}."
        )
    if parsed_receipt.get("schema") != MMSEQS2_SCREEN_RECEIPT_SCHEMA:
        raise ValueError(
            f"screen_receipt.schema must be {MMSEQS2_SCREEN_RECEIPT_SCHEMA!r}, "
            f"got {parsed_receipt.get('schema')!r}."
        )
    validate_sha256(
        parsed_receipt.get("mmseqs2_screen_receipt_sha256"),
        field_name="screen_receipt.mmseqs2_screen_receipt_sha256",
    )

    expected_receipt = evaluate_mmseqs2_sequence_screen(
        evidence_bundle,
        plan_receipt=plan_receipt,
        inventory_source=inventory_source,
        expected_inventory_sha256=expected_inventory_sha256,
        dev_exclusions=dev_exclusions,
    )
    return _verify_mmseqs2_screen_receipt_against_expected(
        parsed_receipt,
        expected_receipt=expected_receipt,
        context="screen_receipt",
    )


_U02_MAX_ALLOWED_TM_SCORE_EXCLUSIVE = Decimal("0.50")

_USALIGN_DIVIDER_LINE_RE = re.compile(r"^\*{10,120}\Z", re.ASCII)
_USALIGN_NAME_LINE_RE = re.compile(
    r"^Name of (Chain|Structure)_([^:\s]+):\s+(\S+)\Z", re.ASCII
)
_USALIGN_LENGTH_LINE_RE = re.compile(
    r"^Length of (Chain|Structure)_([^:\s]+):\s+(\S+)\s+residues\Z", re.ASCII
)
_USALIGN_ALIGNED_LINE_RE = re.compile(
    r"^Aligned length=\s*(\S+),\s*RMSD=\s*(\S+),\s*Seq_ID=n_identical/n_aligned=\s*(\S+)\Z",
    re.ASCII,
)
_USALIGN_TM_LINE_RE = re.compile(
    r"^TM-score=\s*(\S+)\s*\((?:normalized by length of (Chain|Structure)_([^:\s]+):\s*L=([^,\s]+),\s*d0=([^)\s]+)|if normalized by length of (Chain|Structure)_([^,\s]+),\s*i\.e\.,\s*LN=([^,\s]+),\s*d0=([^)\s]+))\)\Z",
    re.ASCII,
)

_USALIGN_COMPARISON_EVIDENCE_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "dedup_pair_plan_receipt_sha256",
        "synthetic_fixture",
        "comparison_level",
        "pair_scope",
        "comparison_key",
        "query_subject",
        "target_subject",
        "command_provenance",
        "raw_output_bytes",
        "raw_output_sha256",
        "declared_normalized_scores",
    }
)
_USALIGN_CHAIN_SUBJECT_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "owner_id",
        "accession",
        "chain_id",
        "structural_chain_id",
        "sequence_length",
        "chain_coord_sha256",
    }
)
_USALIGN_DOMAIN_SUBJECT_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "owner_id",
        "accession",
        "chain_id",
        "domain_id",
        "domain_residue_count",
        "domain_coord_sha256",
        "boundary_method",
    }
)
_USALIGN_COMMAND_PROVENANCE_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "argv",
        "binary_sha256",
        "binary_version",
        "parser_contract",
        "completion_receipt",
    }
)
_USALIGN_COMPLETION_RECEIPT_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "completed",
        "return_code",
        "raw_output_sha256",
    }
)
_USALIGN_DECLARED_SCORES_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "tm_score_query_norm",
        "tm_score_target_norm",
    }
)
_USALIGN_DECLARED_SCORES_OPTIONAL_KEYS: frozenset[str] = frozenset(
    {
        "max_tm_score",
        "blocks_disjointness",
        "aligned_length",
        "rmsd",
        "seq_id",
        "normalization_status",
    }
)
_USALIGN_DECLARED_SCORES_ALLOWED_KEYS: frozenset[str] = (
    _USALIGN_DECLARED_SCORES_REQUIRED_KEYS
    | _USALIGN_DECLARED_SCORES_OPTIONAL_KEYS
)
_USALIGN_ALLOWED_CLI_FLAGS: frozenset[str] = frozenset(
    {
        "-mol",
        "-ter",
        "-mm",
        "-outfmt",
    }
)
_USALIGN_COMPARISON_RECEIPT_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "stage3_status",
        "usalign_parser_status",
        "declared_normalization_status",
        "normalization_verification_status",
        "comparison_assessment_status",
        "dedup_pair_plan_receipt_sha256",
        "dedup_inventory_receipt_sha256",
        "raw_inventory_sha256",
        "canonical_inventory_sha256",
        "comparison_evidence_sha256",
        "synthetic_fixture",
        "comparison_level",
        "pair_scope",
        "comparison_key",
        "planned_comparison_binding",
        "command_provenance_summary",
        "parsed_alignment",
        "coverage_and_verification_scope",
        "native_output_format_contract",
        "unresolved_bindings",
        "source_pins",
        "u02_policy_parameters",
        "sequence_fold_dedup_verified",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "selected_identifier",
        "usalign_comparison_receipt_sha256",
    }
)


def _parse_strict_non_negative_decimal_token(
    raw_token: Any,
    *,
    field_name: str,
) -> Decimal:
    """Parse a strict non-negative finite ASCII decimal token (>= 0) without routing through binary float."""
    dec_val = _parse_strict_decimal_token(raw_token, field_name=field_name)
    if raw_token.startswith("-") or dec_val.is_signed() or dec_val < _DEC_ZERO:
        raise ValueError(
            f"{field_name} must be a non-negative finite decimal (>= 0), got {raw_token!r}."
        )
    return dec_val


def _decimal_to_checked_presentation_float(
    dec_val: Decimal,
    *,
    raw_token: Any,
    field_name: str,
    require_positive: bool = False,
) -> float:
    """Convert an exact Decimal to an IEEE-754 binary64 presentation float.

    Fails closed with ``ValueError`` if:
    - ``require_positive`` is True and ``dec_val <= 0``,
    - ``float(dec_val)`` overflows to ``inf`` / ``-inf`` or ``NaN`` (not finite), or
    - ``dec_val > 0`` underflows to ``0.0`` in binary64 ``float``.
    """
    if require_positive and dec_val <= _DEC_ZERO:
        raise ValueError(
            f"{field_name} must be strictly positive (> 0), got {raw_token!r}."
        )
    flt_val = float(dec_val)
    if not math.isfinite(flt_val):
        raise ValueError(
            f"{field_name} ({raw_token!r}) overflows IEEE-754 binary64 presentation float range."
        )
    if dec_val > _DEC_ZERO and flt_val <= 0.0:
        raise ValueError(
            f"{field_name} ({raw_token!r}) underflows to 0.0 in IEEE-754 binary64 presentation float."
        )
    return 0.0 if dec_val == _DEC_ZERO else flt_val


def _coerce_strict_non_negative_decimal(
    value: Any,
    *,
    field_name: str,
) -> Decimal:
    """Coerce a raw string token, Decimal, int, or float to an exact validated non-negative Decimal with checked binary64 presentation representability."""
    if isinstance(value, str):
        dec_val = _parse_strict_non_negative_decimal_token(
            value, field_name=field_name
        )
        _decimal_to_checked_presentation_float(
            dec_val,
            raw_token=value,
            field_name=field_name,
            require_positive=False,
        )
        return dec_val
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError(
                f"{field_name} must be finite (not NaN or Inf), got {value!r}."
            )
        if value.is_signed() or value < _DEC_ZERO:
            raise ValueError(
                f"{field_name} must be non-negative (>= 0), got {value!r}."
            )
        _decimal_to_checked_presentation_float(
            value,
            raw_token=str(value),
            field_name=field_name,
            require_positive=False,
        )
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if isinstance(value, float):
            if not math.isfinite(value):
                raise ValueError(
                    f"{field_name} must be finite (not NaN or Inf), got {value!r}."
                )
            if value < 0.0 or math.copysign(1.0, value) < 0.0:
                raise ValueError(
                    f"{field_name} must be non-negative (>= 0), got {value!r}."
                )
        else:
            if value < 0:
                raise ValueError(
                    f"{field_name} must be non-negative (>= 0), got {value!r}."
                )
        dec_val = Decimal(str(value))
        _decimal_to_checked_presentation_float(
            dec_val,
            raw_token=value,
            field_name=field_name,
            require_positive=False,
        )
        return dec_val
    raise ValueError(
        f"{field_name} must be a non-negative numeric token, Decimal, int, or float, got {value!r}."
    )


def _parse_strict_positive_int_token(
    raw_token: str,
    *,
    field_name: str,
) -> int:
    """Parse a strict positive base-10 ASCII integer token (>= 1)."""
    if (
        not isinstance(raw_token, str)
        or not raw_token
        or raw_token != raw_token.strip()
        or len(raw_token) > MAX_USALIGN_FIELD_CHARS
        or not raw_token.isascii()
        or not raw_token.isdigit()
    ):
        raise ValueError(
            f"{field_name} must be a positive base-10 integer token, got {raw_token!r}."
        )
    val = int(raw_token)
    if val < 1:
        raise ValueError(
            f"{field_name} must be a positive integer (>= 1), got {raw_token!r}."
        )
    return val


def compute_usalign_tm_pair_blocks_disjointness(
    *,
    tm_score_query_norm: str | Decimal | int | float,
    tm_score_target_norm: str | Decimal | int | float,
) -> bool:
    """Evaluate the authoritative U02 US-align blocking predicate max(TM_q, TM_t) >= 0.50 using exact Decimal comparisons."""
    tm_q = _coerce_strict_fractional_decimal(
        tm_score_query_norm, field_name="tm_score_query_norm"
    )
    tm_t = _coerce_strict_fractional_decimal(
        tm_score_target_norm, field_name="tm_score_target_norm"
    )
    max_tm = tm_q if tm_q >= tm_t else tm_t
    return bool(max_tm >= _U02_MAX_ALLOWED_TM_SCORE_EXCLUSIVE)


def parse_usalign_raw_output_bytes(
    raw_output_bytes: Any,
    *,
    expected_output_sha256: str | None = None,
    expected_query_subject_id: str | None = None,
    expected_target_subject_id: str | None = None,
    expected_query_length: int | None = None,
    expected_target_length: int | None = None,
    parser_contract: str = USALIGN_RAW_OUTPUT_CONTRACT,
    field_name: str = "raw_output_bytes",
) -> dict[str, Any]:
    """Parse and validate a single bounded pairwise US-align raw text output with dual TM-score normalizations.

    Enforces explicit byte, line, and field bounds before parsing, verifies the raw
    SHA-256 digest, binds the exact query (``Chain_1`` / ``Structure_1``) and target
    (``Chain_2`` / ``Structure_2``) subject labels and residue lengths, parses
    exactly one TM-score associated with each named normalization, verifies internal
    length consistency between ``Length of Chain_k`` and ``L=<int>`` / ``LN=<int>``,
    and evaluates ``max(TM_q, TM_t) >= 0.50`` on exact source Decimal tokens before
    any presentation float conversion.
    """
    contract_val = validate_non_empty_str(
        parser_contract, field_name=f"{field_name}.parser_contract"
    )
    if contract_val != USALIGN_RAW_OUTPUT_CONTRACT:
        raise ValueError(
            f"{field_name}: unsupported parser_contract {contract_val!r}; "
            f"expected {USALIGN_RAW_OUTPUT_CONTRACT!r}."
        )
    if expected_query_subject_id is not None:
        validate_non_empty_str(
            expected_query_subject_id,
            field_name="expected_query_subject_id",
        )
    if expected_target_subject_id is not None:
        validate_non_empty_str(
            expected_target_subject_id,
            field_name="expected_target_subject_id",
        )
    if expected_query_length is not None:
        validate_strict_int(
            expected_query_length,
            field_name="expected_query_length",
            min_value=1,
        )
    if expected_target_length is not None:
        validate_strict_int(
            expected_target_length,
            field_name="expected_target_length",
            min_value=1,
        )

    if not isinstance(raw_output_bytes, bytes):
        raise ValueError(
            f"{field_name} must be raw bytes, got {type(raw_output_bytes).__name__}."
        )
    if len(raw_output_bytes) == 0:
        raise ValueError(f"{field_name} must not be empty.")
    if len(raw_output_bytes) > MAX_USALIGN_RAW_OUTPUT_BYTES:
        raise ValueError(
            f"{field_name} length ({len(raw_output_bytes)} bytes) exceeds engineering limit "
            f"MAX_USALIGN_RAW_OUTPUT_BYTES ({MAX_USALIGN_RAW_OUTPUT_BYTES})."
        )

    actual_sha256 = sha256_bytes(raw_output_bytes, field_name=field_name)
    verify_optional_expected_sha256(
        actual_sha256,
        expected_output_sha256,
        field_name=f"{field_name}_sha256",
    )

    if raw_output_bytes.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{field_name} must not start with a UTF-8 BOM.")
    if b"\x00" in raw_output_bytes:
        raise ValueError(f"{field_name} must not contain NUL bytes.")
    if b"\r" in raw_output_bytes:
        raise ValueError(
            f"{field_name} must use LF ('\\n') line endings only (CR '\\r' is forbidden)."
        )
    if not raw_output_bytes.endswith(b"\n"):
        raise ValueError(
            f"{field_name} must end with a trailing newline ('\\n')."
        )

    try:
        decoded = raw_output_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{field_name} is not valid UTF-8: {exc}.") from exc

    raw_lines = decoded[:-1].split("\n")
    if len(raw_lines) > MAX_USALIGN_RAW_OUTPUT_LINES:
        raise ValueError(
            f"{field_name} line count ({len(raw_lines)}) exceeds engineering limit "
            f"MAX_USALIGN_RAW_OUTPUT_LINES ({MAX_USALIGN_RAW_OUTPUT_LINES})."
        )

    label_prefix: str | None = None
    name_by_slot: dict[str, str] = {}
    length_by_slot: dict[str, int] = {}
    aligned_metrics: dict[str, Any] | None = None
    tm_by_slot: dict[str, dict[str, Any]] = {}

    def _bind_prefix(observed_prefix: str, *, line_ctx: str) -> None:
        nonlocal label_prefix
        if label_prefix is None:
            label_prefix = observed_prefix
        elif label_prefix != observed_prefix:
            raise ValueError(
                f"{line_ctx} mixes label prefix {observed_prefix!r} with earlier "
                f"{label_prefix!r}; all lines in one US-align block must use the same prefix."
            )

    for line_idx, line in enumerate(raw_lines):
        line_ctx = f"{field_name}[line {line_idx}]"
        if len(line) > MAX_USALIGN_RAW_LINE_CHARS:
            raise ValueError(
                f"{line_ctx} length ({len(line)}) exceeds engineering limit "
                f"MAX_USALIGN_RAW_LINE_CHARS ({MAX_USALIGN_RAW_LINE_CHARS})."
            )
        if not line or _USALIGN_DIVIDER_LINE_RE.fullmatch(line) is not None:
            continue

        m_name = _USALIGN_NAME_LINE_RE.fullmatch(line)
        if m_name is not None:
            pfx, slot, subj_tok = m_name.group(1), m_name.group(2), m_name.group(3)
            _bind_prefix(pfx, line_ctx=line_ctx)
            if slot not in ("1", "2"):
                raise ValueError(
                    f"{line_ctx} has unsupported subject slot '{pfx}_{slot}'; "
                    f"only '{pfx}_1' and '{pfx}_2' are supported."
                )
            if aligned_metrics is not None or tm_by_slot:
                raise ValueError(
                    f"{line_ctx} unexpected subject header after alignment metrics/scores "
                    f"(split or concatenated multi-pair output blocks are forbidden)."
                )
            if slot in name_by_slot:
                raise ValueError(
                    f"{line_ctx} duplicate 'Name of {pfx}_{slot}' line."
                )
            if slot == "2" and "1" not in name_by_slot:
                raise ValueError(
                    f"{line_ctx} 'Name of {pfx}_2' must appear after 'Name of {pfx}_1'."
                )
            if len(subj_tok) > MAX_USALIGN_FIELD_CHARS:
                raise ValueError(
                    f"{line_ctx} subject token length ({len(subj_tok)}) exceeds "
                    f"MAX_USALIGN_FIELD_CHARS ({MAX_USALIGN_FIELD_CHARS})."
                )
            name_by_slot[slot] = subj_tok
            continue

        m_len = _USALIGN_LENGTH_LINE_RE.fullmatch(line)
        if m_len is not None:
            pfx, slot, len_tok = m_len.group(1), m_len.group(2), m_len.group(3)
            _bind_prefix(pfx, line_ctx=line_ctx)
            if slot not in ("1", "2"):
                raise ValueError(
                    f"{line_ctx} has unsupported length slot '{pfx}_{slot}'; "
                    f"only '{pfx}_1' and '{pfx}_2' are supported."
                )
            if slot not in name_by_slot:
                raise ValueError(
                    f"{line_ctx} 'Length of {pfx}_{slot}' appears before 'Name of {pfx}_{slot}'."
                )
            if aligned_metrics is not None or tm_by_slot:
                raise ValueError(
                    f"{line_ctx} unexpected length header after alignment metrics/scores "
                    f"(split or concatenated multi-pair output blocks are forbidden)."
                )
            if slot in length_by_slot:
                raise ValueError(
                    f"{line_ctx} duplicate 'Length of {pfx}_{slot}' line."
                )
            if slot == "2" and "1" not in length_by_slot:
                raise ValueError(
                    f"{line_ctx} 'Length of {pfx}_2' must appear after 'Length of {pfx}_1'."
                )
            length_by_slot[slot] = _parse_strict_positive_int_token(
                len_tok, field_name=f"{line_ctx}.length_{slot}"
            )
            continue

        m_aligned = _USALIGN_ALIGNED_LINE_RE.fullmatch(line)
        if m_aligned is not None:
            if set(name_by_slot.keys()) != {"1", "2"} or set(
                length_by_slot.keys()
            ) != {"1", "2"}:
                raise ValueError(
                    f"{line_ctx} 'Aligned length=' line must appear after both Name and Length headers."
                )
            if aligned_metrics is not None or tm_by_slot:
                raise ValueError(
                    f"{line_ctx} duplicate or out-of-order 'Aligned length=' line."
                )
            al_tok, rmsd_tok, seq_id_tok = (
                m_aligned.group(1),
                m_aligned.group(2),
                m_aligned.group(3),
            )
            aligned_len = _parse_strict_positive_int_token(
                al_tok, field_name=f"{line_ctx}.aligned_length"
            )
            max_possible_aligned = min(length_by_slot["1"], length_by_slot["2"])
            if aligned_len > max_possible_aligned:
                raise ValueError(
                    f"{line_ctx} aligned_length ({aligned_len}) cannot exceed "
                    f"min(Length_1={length_by_slot['1']}, Length_2={length_by_slot['2']}) "
                    f"({max_possible_aligned})."
                )
            rmsd_dec = _parse_strict_non_negative_decimal_token(
                rmsd_tok, field_name=f"{line_ctx}.rmsd"
            )
            rmsd_flt = _decimal_to_checked_presentation_float(
                rmsd_dec,
                raw_token=rmsd_tok,
                field_name=f"{line_ctx}.rmsd",
                require_positive=False,
            )
            seq_id_dec = _parse_strict_fractional_decimal(
                seq_id_tok, field_name=f"{line_ctx}.seq_id"
            )
            aligned_metrics = {
                "aligned_length": aligned_len,
                "rmsd_decimal": rmsd_dec,
                "rmsd": rmsd_flt,
                "rmsd_token": rmsd_tok,
                "seq_id_decimal": seq_id_dec,
                "seq_id": float(seq_id_dec),
                "seq_id_token": seq_id_tok,
            }
            continue

        m_tm = _USALIGN_TM_LINE_RE.fullmatch(line)
        if m_tm is not None:
            if aligned_metrics is None:
                raise ValueError(
                    f"{line_ctx} 'TM-score=' line must appear after 'Aligned length=' line."
                )
            tm_tok = m_tm.group(1)
            if m_tm.group(2) is not None:
                pfx = m_tm.group(2)
                slot = m_tm.group(3)
                norm_len_tok = m_tm.group(4)
                d0_tok = m_tm.group(5)
            else:
                pfx = m_tm.group(6)
                slot = m_tm.group(7)
                norm_len_tok = m_tm.group(8)
                d0_tok = m_tm.group(9)
            _bind_prefix(pfx, line_ctx=line_ctx)
            if slot not in ("1", "2"):
                raise ValueError(
                    f"{line_ctx} has unsupported TM-score normalization slot '{pfx}_{slot}'; "
                    f"only '{pfx}_1' and '{pfx}_2' are supported."
                )
            if slot in tm_by_slot:
                raise ValueError(
                    f"{line_ctx} duplicate TM-score normalization line for '{pfx}_{slot}'."
                )
            tm_dec = _parse_strict_fractional_decimal(
                tm_tok, field_name=f"{line_ctx}.tm_score_{slot}"
            )
            norm_len = _parse_strict_positive_int_token(
                norm_len_tok, field_name=f"{line_ctx}.norm_length_{slot}"
            )
            if norm_len != length_by_slot[slot]:
                other_slot = "2" if slot == "1" else "1"
                if (
                    other_slot in length_by_slot
                    and norm_len == length_by_slot[other_slot]
                    and length_by_slot["1"] != length_by_slot["2"]
                ):
                    raise ValueError(
                        f"{line_ctx} TM-score normalization length L={norm_len} for "
                        f"'{pfx}_{slot}' matches '{pfx}_{other_slot}' length "
                        f"({length_by_slot[other_slot]}) instead of '{pfx}_{slot}' length "
                        f"({length_by_slot[slot]}) (normalization association swap in raw output)."
                    )
                raise ValueError(
                    f"{line_ctx} TM-score normalization length L={norm_len} for '{pfx}_{slot}' "
                    f"contradicts declared 'Length of {pfx}_{slot}: {length_by_slot[slot]} residues'."
                )
            d0_dec = _parse_strict_positive_decimal_token(
                d0_tok, field_name=f"{line_ctx}.d0_{slot}"
            )
            d0_flt = _decimal_to_checked_presentation_float(
                d0_dec,
                raw_token=d0_tok,
                field_name=f"{line_ctx}.d0_{slot}",
                require_positive=True,
            )
            tm_by_slot[slot] = {
                "tm_score_decimal": tm_dec,
                "tm_score": float(tm_dec),
                "tm_score_token": tm_tok,
                "norm_length": norm_len,
                "d0_decimal": d0_dec,
                "d0": d0_flt,
                "d0_token": d0_tok,
            }
            continue

        raise ValueError(
            f"{line_ctx} unsupported or unrecognized line in US-align raw output "
            f"contract {USALIGN_RAW_OUTPUT_CONTRACT!r}: {line!r}."
        )

    if set(name_by_slot.keys()) != {"1", "2"}:
        missing_n = sorted({"1", "2"} - set(name_by_slot.keys()))
        raise ValueError(
            f"{field_name} is missing required subject Name header(s) for slot(s) {missing_n}."
        )
    if set(length_by_slot.keys()) != {"1", "2"}:
        missing_l = sorted({"1", "2"} - set(length_by_slot.keys()))
        raise ValueError(
            f"{field_name} is missing required residue Length header(s) for slot(s) {missing_l}."
        )
    if aligned_metrics is None:
        raise ValueError(
            f"{field_name} is missing required 'Aligned length= ..., RMSD= ..., Seq_ID=...' summary line."
        )
    if set(tm_by_slot.keys()) != {"1", "2"}:
        missing_tm = sorted({"1", "2"} - set(tm_by_slot.keys()))
        raise ValueError(
            f"{field_name} is missing required TM-score normalization line(s) for slot(s) "
            f"{missing_tm}; both query (_1) and target (_2) normalizations are required."
        )

    assert label_prefix is not None
    query_subj = name_by_slot["1"]
    target_subj = name_by_slot["2"]
    if query_subj == target_subj:
        raise ValueError(
            f"{field_name} has identical query and target subject identifier {query_subj!r}."
        )

    if (
        expected_query_subject_id is not None
        and expected_target_subject_id is not None
        and query_subj == expected_target_subject_id
        and target_subj == expected_query_subject_id
    ):
        raise ValueError(
            f"{field_name} swaps query ({label_prefix}_1={query_subj!r}) and target "
            f"({label_prefix}_2={target_subj!r}) subjects relative to planned comparison "
            f"(query={expected_query_subject_id!r}, target={expected_target_subject_id!r})."
        )
    if (
        expected_query_subject_id is not None
        and query_subj != expected_query_subject_id
    ):
        raise ValueError(
            f"{field_name} 'Name of {label_prefix}_1' ({query_subj!r}) does not match "
            f"expected query subject ({expected_query_subject_id!r})."
        )
    if (
        expected_target_subject_id is not None
        and target_subj != expected_target_subject_id
    ):
        raise ValueError(
            f"{field_name} 'Name of {label_prefix}_2' ({target_subj!r}) does not match "
            f"expected target subject ({expected_target_subject_id!r})."
        )
    if (
        expected_query_length is not None
        and length_by_slot["1"] != expected_query_length
    ):
        raise ValueError(
            f"{field_name} 'Length of {label_prefix}_1' ({length_by_slot['1']}) does not "
            f"match expected query length ({expected_query_length})."
        )
    if (
        expected_target_length is not None
        and length_by_slot["2"] != expected_target_length
    ):
        raise ValueError(
            f"{field_name} 'Length of {label_prefix}_2' ({length_by_slot['2']}) does not "
            f"match expected target length ({expected_target_length})."
        )

    tm_q_entry = tm_by_slot["1"]
    tm_t_entry = tm_by_slot["2"]
    tm_q_dec: Decimal = tm_q_entry["tm_score_decimal"]
    tm_t_dec: Decimal = tm_t_entry["tm_score_decimal"]
    if tm_q_dec >= tm_t_dec:
        max_tm_dec = tm_q_dec
        max_tm_tok = str(tm_q_entry["tm_score_token"])
    else:
        max_tm_dec = tm_t_dec
        max_tm_tok = str(tm_t_entry["tm_score_token"])

    blocks = compute_usalign_tm_pair_blocks_disjointness(
        tm_score_query_norm=tm_q_dec,
        tm_score_target_norm=tm_t_dec,
    )

    return {
        "parser_contract": contract_val,
        "raw_output_sha256": actual_sha256,
        "raw_byte_length": len(raw_output_bytes),
        "label_prefix": label_prefix,
        "query_subject_id": query_subj,
        "target_subject_id": target_subj,
        "query_length": length_by_slot["1"],
        "target_length": length_by_slot["2"],
        "aligned_length": int(aligned_metrics["aligned_length"]),
        "rmsd": float(aligned_metrics["rmsd"]),
        "rmsd_token": str(aligned_metrics["rmsd_token"]),
        "seq_id": float(aligned_metrics["seq_id"]),
        "seq_id_token": str(aligned_metrics["seq_id_token"]),
        "tm_score_query_norm": float(tm_q_entry["tm_score"]),
        "tm_score_query_norm_token": str(tm_q_entry["tm_score_token"]),
        "query_norm_length": int(tm_q_entry["norm_length"]),
        "d0_query_norm": float(tm_q_entry["d0"]),
        "d0_query_norm_token": str(tm_q_entry["d0_token"]),
        "tm_score_target_norm": float(tm_t_entry["tm_score"]),
        "tm_score_target_norm_token": str(tm_t_entry["tm_score_token"]),
        "target_norm_length": int(tm_t_entry["norm_length"]),
        "d0_target_norm": float(tm_t_entry["d0"]),
        "d0_target_norm_token": str(tm_t_entry["d0_token"]),
        "max_tm_score": float(max_tm_dec),
        "max_tm_score_token": max_tm_tok,
        "max_allowed_tm_score_exclusive": float(
            _U02_MAX_ALLOWED_TM_SCORE_EXCLUSIVE
        ),
        "passes_tm_threshold": not blocks,
        "blocks_disjointness": blocks,
    }


def _validate_and_parse_usalign_command_provenance(
    cmd_prov: Any,
    *,
    expected_raw_output_sha256: str,
    query_subject_id: str,
    target_subject_id: str,
    context: str,
) -> dict[str, Any]:
    """Validate US-align command provenance, bounded argv, literal positional operand binding, and completion receipt.

    Under the bounded result-free parser contract (where native coordinate files are
    neither opened nor hashed), the two positional operands in ``command_provenance.argv``
    must literally equal ``[query_subject_id, target_subject_id]``. This enforces
    declared logical operand consistency in ``command_provenance.argv`` only; native
    coordinate-file identity remains unverified.
    """
    prov_ctx = f"{context}.command_provenance"
    if not isinstance(cmd_prov, Mapping):
        raise ValueError(f"{prov_ctx} must be a mapping.")
    unknown_keys = (
        set(cmd_prov.keys()) - _USALIGN_COMMAND_PROVENANCE_REQUIRED_KEYS
    )
    if unknown_keys:
        raise ValueError(
            f"Unsupported keys in {prov_ctx}: {sorted(unknown_keys)}."
        )
    missing_keys = _USALIGN_COMMAND_PROVENANCE_REQUIRED_KEYS - set(
        cmd_prov.keys()
    )
    if missing_keys:
        raise ValueError(
            f"Missing required keys in {prov_ctx}: {sorted(missing_keys)}."
        )

    parser_contract = validate_non_empty_str(
        cmd_prov.get("parser_contract"),
        field_name=f"{prov_ctx}.parser_contract",
    )
    if parser_contract != USALIGN_RAW_OUTPUT_CONTRACT:
        raise ValueError(
            f"{prov_ctx}.parser_contract must be {USALIGN_RAW_OUTPUT_CONTRACT!r}, "
            f"got {parser_contract!r}."
        )

    binary_sha256 = validate_sha256(
        cmd_prov.get("binary_sha256"),
        field_name=f"{prov_ctx}.binary_sha256",
    )
    binary_version = validate_non_empty_str(
        cmd_prov.get("binary_version"),
        field_name=f"{prov_ctx}.binary_version",
    )

    raw_argv = cmd_prov.get("argv")
    argv_ctx = f"{prov_ctx}.argv"
    if not isinstance(raw_argv, list) or not (
        3 <= len(raw_argv) <= MAX_USALIGN_ARGV_TOKENS
    ):
        raise ValueError(
            f"{argv_ctx} must be a list of 3..{MAX_USALIGN_ARGV_TOKENS} string tokens."
        )
    normalized_argv: list[str] = []
    for idx, tok in enumerate(raw_argv):
        s_tok = validate_non_empty_str(tok, field_name=f"{argv_ctx}[{idx}]")
        if len(s_tok) > MAX_USALIGN_ARGV_TOKEN_CHARS:
            raise ValueError(
                f"{argv_ctx}[{idx}] length ({len(s_tok)}) exceeds engineering limit "
                f"MAX_USALIGN_ARGV_TOKEN_CHARS ({MAX_USALIGN_ARGV_TOKEN_CHARS})."
            )
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in s_tok):
            raise ValueError(
                f"{argv_ctx}[{idx}] must not contain control characters."
            )
        normalized_argv.append(s_tok)

    exe_base = normalized_argv[0].rsplit("/", 1)[-1]
    if exe_base not in ("USalign", "usalign"):
        raise ValueError(
            f"{argv_ctx}[0] executable basename must be 'USalign' or 'usalign', "
            f"got {normalized_argv[0]!r}."
        )

    options: dict[str, str] = {}
    positional_args: list[str] = []
    idx = 1
    while idx < len(normalized_argv):
        tok = normalized_argv[idx]
        if tok.startswith("-"):
            opt_name = tok.split("=", 1)[0] if "=" in tok else tok
            if opt_name not in _USALIGN_ALLOWED_CLI_FLAGS:
                raise ValueError(
                    f"{argv_ctx} contains unsupported or unrecognized US-align CLI option "
                    f"{opt_name!r}; allowed options: {sorted(_USALIGN_ALLOWED_CLI_FLAGS)}."
                )
            if opt_name in options:
                raise ValueError(
                    f"{argv_ctx} contains duplicate US-align CLI option {opt_name!r}."
                )
            if "=" in tok:
                _, opt_val = tok.split("=", 1)
                if not opt_val:
                    raise ValueError(
                        f"{argv_ctx} option {tok!r} is missing its value after '='."
                    )
                idx += 1
            else:
                if idx + 1 >= len(normalized_argv):
                    raise ValueError(
                        f"{argv_ctx} option {opt_name!r} is missing its value argument."
                    )
                opt_val = normalized_argv[idx + 1]
                idx += 2
            if opt_val.startswith("-"):
                raise ValueError(
                    f"{argv_ctx} option {opt_name!r} has option-like value token "
                    f"{opt_val!r} (missing or swallowed option argument)."
                )
            options[opt_name] = opt_val
        else:
            positional_args.append(tok)
            idx += 1

    if "-mol" in options and options["-mol"] != "prot":
        raise ValueError(
            f"{argv_ctx} option '-mol' must be 'prot' when supplied, got {options['-mol']!r}."
        )
    if "-ter" in options and options["-ter"] not in ("0", "1", "2", "3"):
        raise ValueError(
            f"{argv_ctx} option '-ter' must be one of ('0', '1', '2', '3'), got {options['-ter']!r}."
        )
    if "-mm" in options and options["-mm"] != "0":
        raise ValueError(
            f"{argv_ctx} option '-mm' must be '0' (pairwise alignment), got {options['-mm']!r}."
        )
    if "-outfmt" in options and options["-outfmt"] != "0":
        raise ValueError(
            f"{argv_ctx} option '-outfmt' must be '0' (or omitted) for contract "
            f"{USALIGN_RAW_OUTPUT_CONTRACT!r}, got {options['-outfmt']!r}."
        )

    if len(positional_args) != 2:
        raise ValueError(
            f"{argv_ctx} must have exactly 2 positional arguments "
            f"['query_structure', 'target_structure'], got {len(positional_args)}: {positional_args!r}."
        )
    q_arg, t_arg = positional_args
    if q_arg == t_arg:
        raise ValueError(
            f"{argv_ctx} query_structure and target_structure positional arguments "
            f"must be distinct, got {q_arg!r}."
        )
    if q_arg == target_subject_id or t_arg == query_subject_id:
        raise ValueError(
            f"{argv_ctx} positional arguments {positional_args!r} swap query ({query_subject_id!r}) "
            f"and target ({target_subject_id!r}) subjects."
        )
    if q_arg != query_subject_id or t_arg != target_subject_id:
        raise ValueError(
            f"{argv_ctx} positional arguments {positional_args!r} must literally equal "
            f"bound [query_subject_id, target_subject_id] "
            f"({[query_subject_id, target_subject_id]!r}); "
            f"path aliases and unbound operand tokens are not permitted."
        )

    cr = cmd_prov.get("completion_receipt")
    cr_ctx = f"{prov_ctx}.completion_receipt"
    if not isinstance(cr, Mapping):
        raise ValueError(f"{cr_ctx} must be a mapping.")
    if set(cr.keys()) != _USALIGN_COMPLETION_RECEIPT_REQUIRED_KEYS:
        raise ValueError(
            f"{cr_ctx} must have exact keys "
            f"{sorted(_USALIGN_COMPLETION_RECEIPT_REQUIRED_KEYS)}, got {sorted(cr.keys())}."
        )
    completed = validate_strict_bool(
        cr.get("completed"), field_name=f"{cr_ctx}.completed"
    )
    return_code = validate_strict_int(
        cr.get("return_code"), field_name=f"{cr_ctx}.return_code"
    )
    if completed != (return_code == 0):
        raise ValueError(
            f"{cr_ctx} has contradictory completed={completed} and return_code={return_code}."
        )
    if not completed:
        raise ValueError(
            f"{cr_ctx} must record completed=True and return_code=0 for a parsed US-align comparison receipt."
        )
    cr_sha = validate_sha256(
        cr.get("raw_output_sha256"), field_name=f"{cr_ctx}.raw_output_sha256"
    )
    if cr_sha != expected_raw_output_sha256:
        raise ValueError(
            f"{cr_ctx}.raw_output_sha256 ({cr_sha}) does not match recomputed "
            f"raw_output_sha256 ({expected_raw_output_sha256})."
        )

    return {
        "parser_contract": parser_contract,
        "binary_sha256": binary_sha256,
        "binary_version": binary_version,
        "argv": normalized_argv,
        "positional_roles": {
            "query_structure": q_arg,
            "target_structure": t_arg,
        },
        "options": options,
        "completed": completed,
        "return_code": return_code,
        "raw_output_sha256": cr_sha,
    }


def _validate_usalign_subject_binding(
    subject_map: Any,
    *,
    comparison_level: str,
    planned_comp: Mapping[str, Any],
    side_prefix: str,
    context: str,
) -> dict[str, Any]:
    """Validate query_subject (left) or target_subject (right) against the exact revalidated planned comparison."""
    if not isinstance(subject_map, Mapping):
        raise ValueError(f"{context} must be a mapping.")

    if comparison_level == "chain_chain":
        if "domain_residue_count" in subject_map or "domain_id" in subject_map or "domain_coord_sha256" in subject_map:
            raise ValueError(
                f"{context} for comparison_level='chain_chain' must use chain fields "
                f"('structural_chain_id', 'sequence_length', 'chain_coord_sha256'), "
                f"not domain fields ('domain_id', 'domain_residue_count', 'domain_coord_sha256')."
            )
        unknown = set(subject_map.keys()) - _USALIGN_CHAIN_SUBJECT_REQUIRED_KEYS
        if unknown:
            raise ValueError(
                f"Unsupported keys in {context}: {sorted(unknown)}."
            )
        missing = _USALIGN_CHAIN_SUBJECT_REQUIRED_KEYS - set(subject_map.keys())
        if missing:
            raise ValueError(
                f"Missing required keys in {context}: {sorted(missing)}."
            )

        owner_id = validate_non_empty_str(
            subject_map.get("owner_id"), field_name=f"{context}.owner_id"
        )
        accession = validate_pdb_accession(
            subject_map.get("accession"), field_name=f"{context}.accession"
        )
        chain_id = validate_non_empty_str(
            subject_map.get("chain_id"), field_name=f"{context}.chain_id"
        )
        sc_id = validate_non_empty_str(
            subject_map.get("structural_chain_id"),
            field_name=f"{context}.structural_chain_id",
        )
        seq_len = validate_strict_int(
            subject_map.get("sequence_length"),
            field_name=f"{context}.sequence_length",
            min_value=1,
        )
        coord_sha = validate_sha256(
            subject_map.get("chain_coord_sha256"),
            field_name=f"{context}.chain_coord_sha256",
        )

        exp_owner = str(planned_comp[f"{side_prefix}_owner_id"])
        exp_acc = str(planned_comp[f"{side_prefix}_accession"])
        exp_chain = str(planned_comp[f"{side_prefix}_chain_id"])
        exp_sc = str(planned_comp[f"{side_prefix}_structural_chain_id"])
        exp_len = int(planned_comp[f"{side_prefix}_sequence_length"])
        exp_sha = str(planned_comp[f"{side_prefix}_chain_coord_sha256"])

        if (
            owner_id != exp_owner
            or accession != exp_acc
            or chain_id != exp_chain
            or sc_id != exp_sc
        ):
            raise ValueError(
                f"{context} identity (owner_id={owner_id!r}, accession={accession!r}, "
                f"chain_id={chain_id!r}, structural_chain_id={sc_id!r}) does not match "
                f"planned {side_prefix} chain (owner_id={exp_owner!r}, accession={exp_acc!r}, "
                f"chain_id={exp_chain!r}, structural_chain_id={exp_sc!r})."
            )
        if seq_len != exp_len:
            raise ValueError(
                f"{context}.sequence_length ({seq_len}) does not match planned "
                f"{side_prefix}_sequence_length ({exp_len})."
            )
        if coord_sha != exp_sha:
            raise ValueError(
                f"{context}.chain_coord_sha256 ({coord_sha}) does not match planned "
                f"{side_prefix}_chain_coord_sha256 ({exp_sha})."
            )
        return {
            "subject_id": sc_id,
            "declared_length": seq_len,
            "length_field_kind": "sequence_length",
            "coord_sha256": coord_sha,
        }

    if comparison_level == "domain_domain":
        if "sequence_length" in subject_map or "structural_chain_id" in subject_map or "chain_coord_sha256" in subject_map:
            raise ValueError(
                f"{context} for comparison_level='domain_domain' must use domain fields "
                f"('domain_id', 'domain_residue_count', 'domain_coord_sha256'), "
                f"not chain fields ('structural_chain_id', 'sequence_length', 'chain_coord_sha256')."
            )
        unknown = (
            set(subject_map.keys()) - _USALIGN_DOMAIN_SUBJECT_REQUIRED_KEYS
        )
        if unknown:
            raise ValueError(
                f"Unsupported keys in {context}: {sorted(unknown)}."
            )
        missing = _USALIGN_DOMAIN_SUBJECT_REQUIRED_KEYS - set(
            subject_map.keys()
        )
        if missing:
            raise ValueError(
                f"Missing required keys in {context}: {sorted(missing)}."
            )

        owner_id = validate_non_empty_str(
            subject_map.get("owner_id"), field_name=f"{context}.owner_id"
        )
        accession = validate_pdb_accession(
            subject_map.get("accession"), field_name=f"{context}.accession"
        )
        chain_id = validate_non_empty_str(
            subject_map.get("chain_id"), field_name=f"{context}.chain_id"
        )
        dom_id = validate_non_empty_str(
            subject_map.get("domain_id"), field_name=f"{context}.domain_id"
        )
        dom_res_count = validate_strict_int(
            subject_map.get("domain_residue_count"),
            field_name=f"{context}.domain_residue_count",
            min_value=1,
        )
        dom_sha = validate_sha256(
            subject_map.get("domain_coord_sha256"),
            field_name=f"{context}.domain_coord_sha256",
        )
        boundary_method = validate_non_empty_str(
            subject_map.get("boundary_method"),
            field_name=f"{context}.boundary_method",
        )

        exp_owner = str(planned_comp[f"{side_prefix}_owner_id"])
        exp_acc = str(planned_comp[f"{side_prefix}_accession"])
        exp_chain = str(planned_comp[f"{side_prefix}_chain_id"])
        exp_dom = str(planned_comp[f"{side_prefix}_domain_id"])
        exp_len = int(planned_comp[f"{side_prefix}_domain_residue_count"])
        exp_sha = str(planned_comp[f"{side_prefix}_domain_coord_sha256"])
        exp_method = str(planned_comp[f"{side_prefix}_boundary_method"])

        if (
            owner_id != exp_owner
            or accession != exp_acc
            or chain_id != exp_chain
            or dom_id != exp_dom
        ):
            raise ValueError(
                f"{context} identity (owner_id={owner_id!r}, accession={accession!r}, "
                f"chain_id={chain_id!r}, domain_id={dom_id!r}) does not match planned "
                f"{side_prefix} domain (owner_id={exp_owner!r}, accession={exp_acc!r}, "
                f"chain_id={exp_chain!r}, domain_id={exp_dom!r})."
            )
        if dom_res_count != exp_len:
            raise ValueError(
                f"{context}.domain_residue_count ({dom_res_count}) does not match planned "
                f"{side_prefix}_domain_residue_count ({exp_len})."
            )
        if dom_sha != exp_sha:
            raise ValueError(
                f"{context}.domain_coord_sha256 ({dom_sha}) does not match planned "
                f"{side_prefix}_domain_coord_sha256 ({exp_sha})."
            )
        if boundary_method != exp_method:
            raise ValueError(
                f"{context}.boundary_method ({boundary_method!r}) does not match planned "
                f"{side_prefix}_boundary_method ({exp_method!r})."
            )
        return {
            "subject_id": dom_id,
            "declared_length": dom_res_count,
            "length_field_kind": "domain_residue_count",
            "coord_sha256": dom_sha,
        }

    raise AssertionError(f"Unexpected comparison_level {comparison_level!r}.")


def _evaluate_usalign_comparison_against_verified_plan(
    comparison_evidence: Mapping[str, Any],
    *,
    verified_plan: Mapping[str, Any],
    planned_cc_by_key: Mapping[tuple[str, ...], Mapping[str, Any]] | None = None,
    planned_dd_by_key: Mapping[tuple[str, ...], Mapping[str, Any]] | None = None,
    context: str = "comparison_evidence",
) -> dict[str, Any]:
    """Internal helper: evaluate a single US-align structural comparison against an already-revalidated pair plan."""
    if not isinstance(comparison_evidence, Mapping):
        raise ValueError(
            f"{context} must be a Mapping, got {type(comparison_evidence).__name__}."
        )
    _assert_no_forged_dedup_claims(
        comparison_evidence, context=context
    )

    unknown_top = (
        set(comparison_evidence.keys())
        - _USALIGN_COMPARISON_EVIDENCE_REQUIRED_KEYS
    )
    if unknown_top:
        raise ValueError(
            f"Unsupported top-level keys in {context}: {sorted(unknown_top)}."
        )
    missing_top = _USALIGN_COMPARISON_EVIDENCE_REQUIRED_KEYS - set(
        comparison_evidence.keys()
    )
    if missing_top:
        raise ValueError(
            f"Missing required top-level keys in {context}: {sorted(missing_top)}."
        )

    if comparison_evidence.get("schema") != USALIGN_COMPARISON_EVIDENCE_SCHEMA:
        raise ValueError(
            f"{context}.schema must be {USALIGN_COMPARISON_EVIDENCE_SCHEMA!r}, "
            f"got {comparison_evidence.get('schema')!r}."
        )

    ev_plan_sha = validate_sha256(
        comparison_evidence.get("dedup_pair_plan_receipt_sha256"),
        field_name=f"{context}.dedup_pair_plan_receipt_sha256",
    )
    if ev_plan_sha != verified_plan["dedup_pair_plan_receipt_sha256"]:
        raise ValueError(
            f"{context}.dedup_pair_plan_receipt_sha256 ({ev_plan_sha}) does not "
            f"match verified plan_receipt digest ({verified_plan['dedup_pair_plan_receipt_sha256']})."
        )

    ev_synth = validate_strict_bool(
        comparison_evidence.get("synthetic_fixture"),
        field_name=f"{context}.synthetic_fixture",
    )
    if ev_synth != verified_plan["synthetic_fixture"]:
        raise ValueError(
            f"{context}.synthetic_fixture ({ev_synth}) does not match "
            f"verified plan_receipt.synthetic_fixture ({verified_plan['synthetic_fixture']})."
        )

    comp_level = validate_non_empty_str(
        comparison_evidence.get("comparison_level"),
        field_name=f"{context}.comparison_level",
    )
    if comp_level not in ALLOWED_STRUCTURAL_COMPARISON_LEVELS:
        raise ValueError(
            f"{context}.comparison_level must be one of "
            f"{list(ALLOWED_STRUCTURAL_COMPARISON_LEVELS)} (cross-level 'chain_domain' is forbidden), "
            f"got {comp_level!r}."
        )

    pair_scope = validate_non_empty_str(
        comparison_evidence.get("pair_scope"),
        field_name=f"{context}.pair_scope",
    )
    if pair_scope not in ALLOWED_PAIR_SCOPES:
        raise ValueError(
            f"{context}.pair_scope must be one of {sorted(ALLOWED_PAIR_SCOPES)}, "
            f"got {pair_scope!r}."
        )

    comp_key_tuple = _validate_product_key_tuple(
        comparison_evidence.get("comparison_key"),
        field_name=f"{context}.comparison_key",
        expected_len=5,
    )
    expected_prefix = (
        "usalign_chain_chain"
        if comp_level == "chain_chain"
        else "usalign_domain_domain"
    )
    plan_list_name = (
        "usalign_chain_chain_comparisons"
        if comp_level == "chain_chain"
        else "usalign_domain_domain_comparisons"
    )
    if comp_level == "chain_chain" and planned_cc_by_key is not None:
        planned_by_key: Mapping[tuple[str, ...], Mapping[str, Any]] = planned_cc_by_key
    elif comp_level == "domain_domain" and planned_dd_by_key is not None:
        planned_by_key = planned_dd_by_key
    else:
        planned_by_key = {
            tuple(str(x) for x in item["comparison_key"]): item
            for item in verified_plan[plan_list_name]
        }
    if comp_key_tuple not in planned_by_key:
        reversed_candidate = (
            expected_prefix,
            pair_scope,
            comp_level,
            comp_key_tuple[4],
            comp_key_tuple[3],
        )
        if reversed_candidate in planned_by_key:
            raise ValueError(
                f"{context}.comparison_key {list(comp_key_tuple)} is a "
                f"reversed-alias key for canonical planned comparison {list(reversed_candidate)}."
            )
        raise ValueError(
            f"{context}.comparison_key {list(comp_key_tuple)} is not a "
            f"planned comparison in verified_plan.{plan_list_name}."
        )

    planned_comp = planned_by_key[comp_key_tuple]
    if str(planned_comp["pair_scope"]) != pair_scope or str(
        planned_comp["comparison_level"]
    ) != comp_level:
        raise ValueError(
            f"{context} pair_scope/comparison_level ({pair_scope!r}, {comp_level!r}) "
            f"does not match planned comparison {list(comp_key_tuple)}."
        )

    q_binding = _validate_usalign_subject_binding(
        comparison_evidence.get("query_subject"),
        comparison_level=comp_level,
        planned_comp=planned_comp,
        side_prefix="left",
        context=f"{context}.query_subject",
    )
    t_binding = _validate_usalign_subject_binding(
        comparison_evidence.get("target_subject"),
        comparison_level=comp_level,
        planned_comp=planned_comp,
        side_prefix="right",
        context=f"{context}.target_subject",
    )

    declared_raw_sha = validate_sha256(
        comparison_evidence.get("raw_output_sha256"),
        field_name=f"{context}.raw_output_sha256",
    )

    cmd_summary = _validate_and_parse_usalign_command_provenance(
        comparison_evidence.get("command_provenance"),
        expected_raw_output_sha256=declared_raw_sha,
        query_subject_id=q_binding["subject_id"],
        target_subject_id=t_binding["subject_id"],
        context=context,
    )

    # Validate declared_normalized_scores (which remains 'source_attested_normalization'
    # until raw_output_bytes is parsed and matches both values and their Chain_1/Chain_2 associations).
    decl_scores = comparison_evidence.get("declared_normalized_scores")
    decl_ctx = f"{context}.declared_normalized_scores"
    if not isinstance(decl_scores, Mapping):
        raise ValueError(f"{decl_ctx} must be a mapping.")
    unknown_decl = (
        set(decl_scores.keys()) - _USALIGN_DECLARED_SCORES_ALLOWED_KEYS
    )
    if unknown_decl:
        raise ValueError(
            f"Unsupported keys in {decl_ctx}: {sorted(unknown_decl)}."
        )
    missing_decl = _USALIGN_DECLARED_SCORES_REQUIRED_KEYS - set(
        decl_scores.keys()
    )
    if missing_decl:
        raise ValueError(
            f"Missing required keys in {decl_ctx}: {sorted(missing_decl)}."
        )
    if "normalization_status" in decl_scores:
        decl_norm_st = validate_non_empty_str(
            decl_scores.get("normalization_status"),
            field_name=f"{decl_ctx}.normalization_status",
        )
        if decl_norm_st != "source_attested_normalization":
            raise ValueError(
                f"{decl_ctx}.normalization_status must be 'source_attested_normalization' "
                f"(caller cannot pre-assert {decl_norm_st!r} before raw output parsing)."
            )

    decl_tm_q = _coerce_strict_fractional_decimal(
        decl_scores.get("tm_score_query_norm"),
        field_name=f"{decl_ctx}.tm_score_query_norm",
    )
    decl_tm_t = _coerce_strict_fractional_decimal(
        decl_scores.get("tm_score_target_norm"),
        field_name=f"{decl_ctx}.tm_score_target_norm",
    )

    parsed_raw = parse_usalign_raw_output_bytes(
        comparison_evidence.get("raw_output_bytes"),
        expected_output_sha256=declared_raw_sha,
        expected_query_subject_id=q_binding["subject_id"],
        expected_target_subject_id=t_binding["subject_id"],
        expected_query_length=q_binding["declared_length"],
        expected_target_length=t_binding["declared_length"],
        parser_contract=cmd_summary["parser_contract"],
        field_name=f"{context}.raw_output_bytes",
    )

    raw_tm_q = _parse_strict_fractional_decimal(
        parsed_raw["tm_score_query_norm_token"],
        field_name="parsed_raw.tm_score_query_norm_token",
    )
    raw_tm_t = _parse_strict_fractional_decimal(
        parsed_raw["tm_score_target_norm_token"],
        field_name="parsed_raw.tm_score_target_norm_token",
    )
    raw_max_tm = _parse_strict_fractional_decimal(
        parsed_raw["max_tm_score_token"],
        field_name="parsed_raw.max_tm_score_token",
    )

    if (
        decl_tm_q == raw_tm_t
        and decl_tm_t == raw_tm_q
        and raw_tm_q != raw_tm_t
    ):
        raise ValueError(
            f"{decl_ctx} swaps query (Chain_1={parsed_raw['tm_score_query_norm_token']!r}) "
            f"and target (Chain_2={parsed_raw['tm_score_target_norm_token']!r}) TM-score "
            f"normalizations relative to raw_output_bytes (normalization association swap)."
        )
    if decl_tm_q != raw_tm_q:
        raise ValueError(
            f"{decl_ctx}.tm_score_query_norm ({decl_scores.get('tm_score_query_norm')!r}) "
            f"does not match raw_output_bytes query-normalized TM-score "
            f"({parsed_raw['tm_score_query_norm_token']!r}) (altered normalized score with unchanged raw output)."
        )
    if decl_tm_t != raw_tm_t:
        raise ValueError(
            f"{decl_ctx}.tm_score_target_norm ({decl_scores.get('tm_score_target_norm')!r}) "
            f"does not match raw_output_bytes target-normalized TM-score "
            f"({parsed_raw['tm_score_target_norm_token']!r}) (altered normalized score with unchanged raw output)."
        )

    if "max_tm_score" in decl_scores:
        decl_max = _coerce_strict_fractional_decimal(
            decl_scores.get("max_tm_score"),
            field_name=f"{decl_ctx}.max_tm_score",
        )
        if decl_max != raw_max_tm:
            raise ValueError(
                f"{decl_ctx}.max_tm_score ({decl_scores.get('max_tm_score')!r}) does not "
                f"match recomputed max(tm_score_query_norm, tm_score_target_norm) "
                f"({parsed_raw['max_tm_score_token']!r})."
            )

    if "blocks_disjointness" in decl_scores:
        decl_blocks = validate_strict_bool(
            decl_scores.get("blocks_disjointness"),
            field_name=f"{decl_ctx}.blocks_disjointness",
        )
        if decl_blocks != parsed_raw["blocks_disjointness"]:
            raise ValueError(
                f"{decl_ctx}.blocks_disjointness ({decl_blocks}) does not match "
                f"recomputed U02 blocking decision ({parsed_raw['blocks_disjointness']})."
            )

    if "aligned_length" in decl_scores:
        decl_al = validate_strict_int(
            decl_scores.get("aligned_length"),
            field_name=f"{decl_ctx}.aligned_length",
            min_value=1,
        )
        if decl_al != parsed_raw["aligned_length"]:
            raise ValueError(
                f"{decl_ctx}.aligned_length ({decl_al}) does not match raw_output_bytes "
                f"aligned_length ({parsed_raw['aligned_length']})."
            )

    if "rmsd" in decl_scores:
        decl_rmsd = _coerce_strict_non_negative_decimal(
            decl_scores.get("rmsd"), field_name=f"{decl_ctx}.rmsd"
        )
        raw_rmsd = _parse_strict_non_negative_decimal_token(
            parsed_raw["rmsd_token"], field_name="parsed_raw.rmsd_token"
        )
        if decl_rmsd != raw_rmsd:
            raise ValueError(
                f"{decl_ctx}.rmsd ({decl_scores.get('rmsd')!r}) does not match "
                f"raw_output_bytes RMSD ({parsed_raw['rmsd_token']!r})."
            )

    if "seq_id" in decl_scores:
        decl_seq_id = _coerce_strict_fractional_decimal(
            decl_scores.get("seq_id"), field_name=f"{decl_ctx}.seq_id"
        )
        raw_seq_id = _parse_strict_fractional_decimal(
            parsed_raw["seq_id_token"], field_name="parsed_raw.seq_id_token"
        )
        if decl_seq_id != raw_seq_id:
            raise ValueError(
                f"{decl_ctx}.seq_id ({decl_scores.get('seq_id')!r}) does not match "
                f"raw_output_bytes Seq_ID ({parsed_raw['seq_id_token']!r})."
            )

    serializable_evidence_for_digest = {
        k: copy.deepcopy(v)
        for k, v in comparison_evidence.items()
        if k != "raw_output_bytes"
    }
    comparison_evidence_sha256 = canonical_json_sha256(
        serializable_evidence_for_digest
    )

    planned_binding = copy.deepcopy(planned_comp)
    planned_binding.update(
        {
            "query_subject_id": q_binding["subject_id"],
            "target_subject_id": t_binding["subject_id"],
            "query_coord_sha256": q_binding["coord_sha256"],
            "target_coord_sha256": t_binding["coord_sha256"],
            "length_field_kind": q_binding["length_field_kind"],
            "query_declared_length": q_binding["declared_length"],
            "target_declared_length": t_binding["declared_length"],
        }
    )

    cmd_provenance_summary = copy.deepcopy(cmd_summary)
    cmd_provenance_summary["raw_byte_length"] = parsed_raw["raw_byte_length"]

    plan_scope = copy.deepcopy(
        verified_plan["coverage_and_verification_scope"]
    )
    plan_scope.update(
        {
            "execution_verified": False,
            "producer_format_verified": False,
            "native_format_verified": False,
            "independent_coordinate_length_extracted": False,
            "length_label_verification_scope": USALIGN_LENGTH_LABEL_VERIFICATION_SCOPE,
            "mmseqs2_screen_executed": False,
            "usalign_screen_executed": False,
            "scores_parsed": False,
            "usalign_scores_parsed": False,
            "cohort_disjointness_verified": False,
            "disjointness_verified": False,
            "dedup_passed": False,
            "screen_passed": False,
            "ready_for_enrollment": False,
        }
    )

    assessment_status = (
        "blocked_by_usalign_tm_score_ge_0_50"
        if parsed_raw["blocks_disjointness"]
        else "below_usalign_tm_cutoff_unverified_pending_execution_and_aggregate_screen"
    )

    receipt_payload: dict[str, Any] = {
        "schema": USALIGN_COMPARISON_RECEIPT_SCHEMA,
        "stage3_status": USALIGN_PARSER_STAGE3_STATUS,
        "usalign_parser_status": USALIGN_PARSER_STATUS,
        "declared_normalization_status": "source_attested_normalization",
        "normalization_verification_status": "raw_output_dual_normalization_verified",
        "comparison_assessment_status": assessment_status,
        "dedup_pair_plan_receipt_sha256": verified_plan[
            "dedup_pair_plan_receipt_sha256"
        ],
        "dedup_inventory_receipt_sha256": verified_plan[
            "dedup_inventory_receipt_sha256"
        ],
        "raw_inventory_sha256": verified_plan["raw_inventory_sha256"],
        "canonical_inventory_sha256": verified_plan[
            "canonical_inventory_sha256"
        ],
        "comparison_evidence_sha256": comparison_evidence_sha256,
        "synthetic_fixture": ev_synth,
        "comparison_level": comp_level,
        "pair_scope": pair_scope,
        "comparison_key": list(comp_key_tuple),
        "planned_comparison_binding": planned_binding,
        "command_provenance_summary": cmd_provenance_summary,
        "parsed_alignment": parsed_raw,
        "coverage_and_verification_scope": plan_scope,
        "native_output_format_contract": {
            "parser_contract": USALIGN_RAW_OUTPUT_CONTRACT,
            "producer_format_verified": False,
            "execution_verified": False,
            "native_format_verified": False,
            "native_output_witness_status": USALIGN_NATIVE_OUTPUT_WITNESS_STATUS,
            "length_label_verification_scope": USALIGN_LENGTH_LABEL_VERIFICATION_SCOPE,
            "engineering_parser_bounds": {
                "max_raw_output_bytes": MAX_USALIGN_RAW_OUTPUT_BYTES,
                "max_raw_output_lines": MAX_USALIGN_RAW_OUTPUT_LINES,
                "max_raw_line_chars": MAX_USALIGN_RAW_LINE_CHARS,
                "max_field_chars": MAX_USALIGN_FIELD_CHARS,
                "max_argv_tokens": MAX_USALIGN_ARGV_TOKENS,
                "max_argv_token_chars": MAX_USALIGN_ARGV_TOKEN_CHARS,
            },
        },
        "unresolved_bindings": copy.deepcopy(
            verified_plan["unresolved_bindings"]
        ),
        "source_pins": copy.deepcopy(verified_plan["source_pins"]),
        "u02_policy_parameters": copy.deepcopy(U02_POLICY_PARAMETERS),
        "sequence_fold_dedup_verified": False,
        "registration_status": REGISTRATION_STATUS,
    }
    stamped = stamp_result_free_receipt(receipt_payload)
    stamped["usalign_comparison_receipt_sha256"] = canonical_json_sha256(
        stamped
    )
    return stamped


def evaluate_usalign_structural_comparison(
    comparison_evidence: Mapping[str, Any],
    *,
    plan_receipt: bytes | Mapping[str, Any],
    inventory_source: bytes | Mapping[str, Any],
    expected_inventory_sha256: str | None = None,
    dev_exclusions: bytes | str | Path | Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Evaluate a single pairwise US-align structural comparison against the revalidated U02 pair plan.

    Rebuilds and verifies ``plan_receipt`` from ``inventory_source`` via
    :func:`verify_dedup_comparison_plan`, binds the exact planned comparison
    (``chain_chain`` or ``domain_domain``) including case-sensitive IDs, per-side
    coordinate SHA-256 digests, and ``sequence_length`` vs ``domain_residue_count``,
    parses ``raw_output_bytes`` with :func:`parse_usalign_raw_output_bytes`, verifies
    both query and target TM-score normalizations against ``declared_normalized_scores``,
    and returns a canonical result-free receipt.
    """
    _reject_extra_kwargs(
        extra_kwargs, context="evaluate_usalign_structural_comparison"
    )
    if not isinstance(comparison_evidence, Mapping):
        raise ValueError(
            f"comparison_evidence must be a Mapping, got {type(comparison_evidence).__name__}."
        )
    _assert_no_forged_dedup_claims(
        comparison_evidence, context="comparison_evidence"
    )

    unknown_top = (
        set(comparison_evidence.keys())
        - _USALIGN_COMPARISON_EVIDENCE_REQUIRED_KEYS
    )
    if unknown_top:
        raise ValueError(
            f"Unsupported top-level keys in comparison_evidence: {sorted(unknown_top)}."
        )
    missing_top = _USALIGN_COMPARISON_EVIDENCE_REQUIRED_KEYS - set(
        comparison_evidence.keys()
    )
    if missing_top:
        raise ValueError(
            f"Missing required top-level keys in comparison_evidence: {sorted(missing_top)}."
        )

    if comparison_evidence.get("schema") != USALIGN_COMPARISON_EVIDENCE_SCHEMA:
        raise ValueError(
            f"comparison_evidence.schema must be {USALIGN_COMPARISON_EVIDENCE_SCHEMA!r}, "
            f"got {comparison_evidence.get('schema')!r}."
        )

    verified_plan = verify_dedup_comparison_plan(
        plan_receipt,
        inventory_source=inventory_source,
        expected_inventory_sha256=expected_inventory_sha256,
        dev_exclusions=dev_exclusions,
    )
    return _evaluate_usalign_comparison_against_verified_plan(
        comparison_evidence,
        verified_plan=verified_plan,
        context="comparison_evidence",
    )


def _verify_usalign_comparison_receipt_against_expected(
    comparison_receipt: bytes | Mapping[str, Any],
    *,
    expected_receipt: Mapping[str, Any],
    context: str = "comparison_receipt",
) -> dict[str, Any]:
    """Internal helper: verify a US-align comparison receipt against a freshly recomputed expected_receipt."""
    if isinstance(comparison_receipt, bytes):
        parsed_receipt = parse_strict_json_bytes(
            comparison_receipt, field_name=context
        )
        if comparison_receipt != canonical_json_bytes(parsed_receipt):
            raise ValueError(
                f"{context} raw bytes must be canonical UTF-8 JSON bytes "
                f"(sorted keys, compact separators)."
            )
    elif isinstance(comparison_receipt, Mapping):
        _assert_no_forged_dedup_claims(
            comparison_receipt, context=context
        )
        parsed_receipt = parse_strict_json_bytes(
            canonical_json_bytes(comparison_receipt),
            field_name=context,
        )
    else:
        raise ValueError(
            f"{context} must be canonical UTF-8 JSON bytes or a Mapping, "
            f"got {type(comparison_receipt).__name__}."
        )

    _assert_no_forged_dedup_claims(
        parsed_receipt, context=context
    )
    unknown_keys = (
        set(parsed_receipt.keys()) - _USALIGN_COMPARISON_RECEIPT_REQUIRED_KEYS
    )
    if unknown_keys:
        raise ValueError(
            f"Unsupported top-level keys in {context}: {sorted(unknown_keys)}."
        )
    missing_keys = _USALIGN_COMPARISON_RECEIPT_REQUIRED_KEYS - set(
        parsed_receipt.keys()
    )
    if missing_keys:
        raise ValueError(
            f"Missing required top-level keys in {context}: {sorted(missing_keys)}."
        )
    if parsed_receipt.get("schema") != USALIGN_COMPARISON_RECEIPT_SCHEMA:
        raise ValueError(
            f"{context}.schema must be {USALIGN_COMPARISON_RECEIPT_SCHEMA!r}, "
            f"got {parsed_receipt.get('schema')!r}."
        )

    declared_receipt_sha = validate_sha256(
        parsed_receipt.get("usalign_comparison_receipt_sha256"),
        field_name=f"{context}.usalign_comparison_receipt_sha256",
    )

    for status_key in (
        "stage3_status",
        "usalign_parser_status",
        "declared_normalization_status",
        "normalization_verification_status",
        "comparison_assessment_status",
        "coverage_and_verification_scope",
        "native_output_format_contract",
        "unresolved_bindings",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "sequence_fold_dedup_verified",
        "selected_identifier",
    ):
        if parsed_receipt.get(status_key) != expected_receipt.get(status_key):
            raise ValueError(
                f"{context}.{status_key} is derived and not caller-authoritative: "
                f"observed {parsed_receipt.get(status_key)!r}, "
                f"expected {expected_receipt.get(status_key)!r}."
            )

    for content_key in (
        "dedup_pair_plan_receipt_sha256",
        "dedup_inventory_receipt_sha256",
        "raw_inventory_sha256",
        "canonical_inventory_sha256",
        "comparison_evidence_sha256",
        "synthetic_fixture",
        "comparison_level",
        "pair_scope",
        "comparison_key",
        "planned_comparison_binding",
        "command_provenance_summary",
        "parsed_alignment",
        "source_pins",
        "u02_policy_parameters",
    ):
        if parsed_receipt.get(content_key) != expected_receipt.get(content_key):
            raise ValueError(
                f"{context}.{content_key} does not match deterministic "
                f"re-evaluation from raw US-align output evidence and verified pair plan."
            )

    without_self_sha = {
        k: v
        for k, v in parsed_receipt.items()
        if k != "usalign_comparison_receipt_sha256"
    }
    recomputed_sha = canonical_json_sha256(without_self_sha)
    if (
        declared_receipt_sha != recomputed_sha
        or declared_receipt_sha
        != expected_receipt["usalign_comparison_receipt_sha256"]
    ):
        raise ValueError(
            f"{context}.usalign_comparison_receipt_sha256 mismatch: declared "
            f"{declared_receipt_sha}, recomputed {recomputed_sha}, expected "
            f"{expected_receipt['usalign_comparison_receipt_sha256']}."
        )

    return dict(expected_receipt)


def verify_usalign_comparison_receipt(
    comparison_receipt: bytes | Mapping[str, Any],
    *,
    comparison_evidence: Mapping[str, Any],
    plan_receipt: bytes | Mapping[str, Any],
    inventory_source: bytes | Mapping[str, Any],
    expected_inventory_sha256: str | None = None,
    dev_exclusions: bytes | str | Path | Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a US-align comparison receipt by rebuilding from raw output evidence, pair plan, and inventory."""
    _reject_extra_kwargs(
        extra_kwargs, context="verify_usalign_comparison_receipt"
    )
    if isinstance(comparison_receipt, bytes):
        parsed_receipt = parse_strict_json_bytes(
            comparison_receipt, field_name="comparison_receipt"
        )
        if comparison_receipt != canonical_json_bytes(parsed_receipt):
            raise ValueError(
                "comparison_receipt raw bytes must be canonical UTF-8 JSON bytes "
                "(sorted keys, compact separators)."
            )
    elif isinstance(comparison_receipt, Mapping):
        _assert_no_forged_dedup_claims(
            comparison_receipt, context="comparison_receipt"
        )
        parsed_receipt = parse_strict_json_bytes(
            canonical_json_bytes(comparison_receipt),
            field_name="comparison_receipt",
        )
    else:
        raise ValueError(
            f"comparison_receipt must be canonical UTF-8 JSON bytes or a Mapping, "
            f"got {type(comparison_receipt).__name__}."
        )

    _assert_no_forged_dedup_claims(
        parsed_receipt, context="comparison_receipt"
    )
    unknown_keys = (
        set(parsed_receipt.keys()) - _USALIGN_COMPARISON_RECEIPT_REQUIRED_KEYS
    )
    if unknown_keys:
        raise ValueError(
            f"Unsupported top-level keys in comparison_receipt: {sorted(unknown_keys)}."
        )
    missing_keys = _USALIGN_COMPARISON_RECEIPT_REQUIRED_KEYS - set(
        parsed_receipt.keys()
    )
    if missing_keys:
        raise ValueError(
            f"Missing required top-level keys in comparison_receipt: {sorted(missing_keys)}."
        )
    if parsed_receipt.get("schema") != USALIGN_COMPARISON_RECEIPT_SCHEMA:
        raise ValueError(
            f"comparison_receipt.schema must be {USALIGN_COMPARISON_RECEIPT_SCHEMA!r}, "
            f"got {parsed_receipt.get('schema')!r}."
        )
    validate_sha256(
        parsed_receipt.get("usalign_comparison_receipt_sha256"),
        field_name="comparison_receipt.usalign_comparison_receipt_sha256",
    )

    expected_receipt = evaluate_usalign_structural_comparison(
        comparison_evidence,
        plan_receipt=plan_receipt,
        inventory_source=inventory_source,
        expected_inventory_sha256=expected_inventory_sha256,
        dev_exclusions=dev_exclusions,
    )
    return _verify_usalign_comparison_receipt_against_expected(
        parsed_receipt,
        expected_receipt=expected_receipt,
        context="comparison_receipt",
    )


_DEDUP_LINEAGE_EVIDENCE_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "synthetic_fixture",
        "mmseqs2_evidence_bundle",
        "usalign_comparison_evidences",
    }
)
_DEDUP_LINEAGE_EVIDENCE_OPTIONAL_KEYS: frozenset[str] = frozenset(
    {
        "inventory_source",
        "raw_inventory_sha256",
        "canonical_inventory_sha256",
        "dedup_inventory_receipt_sha256",
        "dedup_pair_plan_receipt_sha256",
        "plan_receipt",
        "mmseqs2_screen_receipt",
        "usalign_comparison_receipts",
    }
)
_DEDUP_LINEAGE_EVIDENCE_ALLOWED_KEYS: frozenset[str] = (
    _DEDUP_LINEAGE_EVIDENCE_REQUIRED_KEYS
    | _DEDUP_LINEAGE_EVIDENCE_OPTIONAL_KEYS
)

_DEDUP_LINEAGE_RECEIPT_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "stage3_status",
        "dedup_lineage_status",
        "contract_valid",
        "comparison_evidence_complete",
        "source_inventory_complete",
        "screen_result",
        "blocking_hit_present",
        "execution_verified",
        "native_format_verified",
        "producer_format_verified",
        "search_completeness_verified",
        "native_format_verification",
        "raw_inventory_sha256",
        "canonical_inventory_sha256",
        "dedup_inventory_receipt_sha256",
        "dedup_pair_plan_receipt_sha256",
        "mmseqs2_evidence_bundle_sha256",
        "mmseqs2_screen_receipt_sha256",
        "usalign_evidence_bundle_sha256",
        "usalign_comparison_receipt_sha256s",
        "dedup_lineage_evidence_sha256",
        "synthetic_fixture",
        "coverage_and_verification_scope",
        "source_pins",
        "u02_policy_parameters",
        "domain_decomposition_policy",
        "development_reference_policy",
        "search_settings_provenance",
        "unresolved_bindings",
        "unevaluable_reasons",
        "counts",
        "comparison_key_set_digests",
        "blocking_summary",
        "mmseqs2_screen_summary",
        "usalign_chain_chain_summaries",
        "usalign_domain_domain_summaries",
        "accession_pair_lineage_summaries",
        "sequence_fold_dedup_verified",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "selected_identifier",
        "dedup_lineage_receipt_sha256",
    }
)


def _canonicalize_inventory_source_bytes(
    inv_src: bytes | Mapping[str, Any],
    *,
    context: str,
) -> bytes:
    if isinstance(inv_src, bytes):
        return inv_src
    if isinstance(inv_src, Mapping):
        _assert_no_forged_dedup_claims(inv_src, context=context)
        return canonical_json_bytes(inv_src)
    raise ValueError(
        f"{context} must be raw UTF-8 JSON bytes or a Mapping, got {type(inv_src).__name__}."
    )


def evaluate_dedup_lineage(
    lineage_evidence: Mapping[str, Any] | None = None,
    *,
    inventory_source: bytes | Mapping[str, Any] | None = None,
    mmseqs2_evidence_bundle: Mapping[str, Any] | None = None,
    usalign_comparison_evidences: Sequence[Mapping[str, Any]] | None = None,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    mmseqs2_screen_receipt: bytes | Mapping[str, Any] | None = None,
    usalign_comparison_receipts: Sequence[bytes | Mapping[str, Any]] | None = None,
    expected_inventory_sha256: str | None = None,
    dev_exclusions: bytes | str | Path | Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Evaluate and integrate the Stage 3 U02 sequence/fold deduplication lineage from raw inventory and raw screen evidence.

    Versioned schema contract:
    - Input bundle schema (when ``lineage_evidence`` mapping is supplied):
      ``phenix_stage3_dedup_lineage_evidence_v1`` (:data:`DEDUP_LINEAGE_EVIDENCE_SCHEMA`).
    - Output receipt schema:
      ``phenix_stage3_dedup_lineage_receipt_v1`` (:data:`DEDUP_LINEAGE_RECEIPT_SCHEMA`).

    Epistemic and verification guarantees:
    1. Rebuilds the inventory binding (:func:`bind_dedup_inventory`) and comparison plan
       (:func:`plan_dedup_comparisons` / :func:`verify_dedup_comparison_plan`) directly
       from ``inventory_source`` and re-parses every MMseqs2 invocation's ``raw_tsv_bytes``
       and every US-align comparison's ``raw_output_bytes``. Child booleans, counts, and
       self-hashes are never accepted as proof; if optional child receipts
       (``plan_receipt``, ``mmseqs2_screen_receipt``, ``usalign_comparison_receipts``)
       are supplied, each is cross-verified against the freshly recomputed child receipt.
    2. Enforces exact canonical planned == observed comparison-key membership across:
       - All 23 Stage 2 development exclusions (``target_to_development``) and all
         unordered ``in_cohort`` candidate pairs,
       - All three U02 MMseqs2 sequence-screen mode/direction slots per eligible chain
         pair (``primary_bidirectional``/``bidirectional``,
         ``domain_coverage_guard``/``left_to_right``, and
         ``domain_coverage_guard``/``right_to_left``), where coverage derives strictly
         from completed invocation subject products (not reported hit rows), and
       - Both ``chain_chain`` (retaining short chains ``< 25`` residues) and
         ``domain_domain`` US-align structural comparison levels.
       Extra, duplicate, reversed-alias, cross-level ``chain_domain``, or missing
       comparisons/directions/levels fail closed with ``ValueError``.
    3. Keeps ``contract_valid``, ``comparison_evidence_complete``,
       ``source_inventory_complete``, ``screen_result``, ``execution_verified``, and
       ``native_format_verified`` / ``native_format_verification`` distinct and derived:
       - Complete coverage of the supplied inventory sets
         ``comparison_evidence_complete = True`` but NEVER promotes
         ``source_inventory_complete`` (which remains ``False`` because parent-model
         chain/domain inventories are ``source_attested`` / ``unassessed``, and omitted
         whole chains or domains in a parent coordinate model cannot be detected from an
         inventory declaration alone).
       - Any blocking MMseqs2 or US-align hit sets ``blocking_hit_present = True`` and
         ``screen_result = "blocked_by_sequence_or_structural_similarity"``.
       - Even when all observed sequence and structural scores are below the U02
         thresholds (``blocking_hit_present = False``), ``screen_result`` is derived as
         ``"unevaluable_pending_source_completeness_and_execution_verification"``
         because source inventory completeness, domain decomposition coordinate
         extraction, development-reference multi-model completeness, native/producer
         output format witnesses, and MMseqs2 search-completeness settings remain
         unverified/unresolved.
    """
    _reject_extra_kwargs(extra_kwargs, context="evaluate_dedup_lineage")

    bundle_synth: bool | None = None
    bundle_raw_inv_sha: str | None = None
    bundle_canon_inv_sha: str | None = None
    bundle_inv_rec_sha: str | None = None
    bundle_plan_rec_sha: str | None = None

    eff_inventory_source = inventory_source
    eff_mmseqs_bundle = mmseqs2_evidence_bundle
    eff_usalign_evidences = usalign_comparison_evidences
    eff_plan_receipt = plan_receipt
    eff_mmseqs_receipt = mmseqs2_screen_receipt
    eff_usalign_receipts = usalign_comparison_receipts

    if lineage_evidence is not None:
        if not isinstance(lineage_evidence, Mapping):
            raise ValueError(
                f"lineage_evidence must be a Mapping when supplied, got {type(lineage_evidence).__name__}."
            )
        _assert_no_forged_dedup_claims(
            lineage_evidence, context="lineage_evidence"
        )
        for derived_key in (
            "contract_valid",
            "comparison_evidence_complete",
            "source_inventory_complete",
            "screen_result",
            "blocking_hit_present",
            "dedup_lineage_status",
            "dedup_lineage_receipt_sha256",
        ):
            if derived_key in lineage_evidence:
                raise ValueError(
                    f"lineage_evidence.{derived_key} is a derived lineage receipt field "
                    f"and cannot be pre-asserted by the caller."
                )
        unknown_le = (
            set(lineage_evidence.keys()) - _DEDUP_LINEAGE_EVIDENCE_ALLOWED_KEYS
        )
        if unknown_le:
            raise ValueError(
                f"Unsupported keys in lineage_evidence: {sorted(unknown_le)}."
            )
        missing_le = _DEDUP_LINEAGE_EVIDENCE_REQUIRED_KEYS - set(
            lineage_evidence.keys()
        )
        if missing_le:
            raise ValueError(
                f"Missing required keys in lineage_evidence: {sorted(missing_le)}."
            )
        if lineage_evidence.get("schema") != DEDUP_LINEAGE_EVIDENCE_SCHEMA:
            raise ValueError(
                f"lineage_evidence.schema must be {DEDUP_LINEAGE_EVIDENCE_SCHEMA!r}, "
                f"got {lineage_evidence.get('schema')!r}."
            )
        bundle_synth = validate_strict_bool(
            lineage_evidence.get("synthetic_fixture"),
            field_name="lineage_evidence.synthetic_fixture",
        )
        if "raw_inventory_sha256" in lineage_evidence:
            bundle_raw_inv_sha = validate_sha256(
                lineage_evidence.get("raw_inventory_sha256"),
                field_name="lineage_evidence.raw_inventory_sha256",
            )
        if "canonical_inventory_sha256" in lineage_evidence:
            bundle_canon_inv_sha = validate_sha256(
                lineage_evidence.get("canonical_inventory_sha256"),
                field_name="lineage_evidence.canonical_inventory_sha256",
            )
        if "dedup_inventory_receipt_sha256" in lineage_evidence:
            bundle_inv_rec_sha = validate_sha256(
                lineage_evidence.get("dedup_inventory_receipt_sha256"),
                field_name="lineage_evidence.dedup_inventory_receipt_sha256",
            )
        if "dedup_pair_plan_receipt_sha256" in lineage_evidence:
            bundle_plan_rec_sha = validate_sha256(
                lineage_evidence.get("dedup_pair_plan_receipt_sha256"),
                field_name="lineage_evidence.dedup_pair_plan_receipt_sha256",
            )

        if "inventory_source" in lineage_evidence:
            le_inv_src = lineage_evidence["inventory_source"]
            if eff_inventory_source is not None:
                if _canonicalize_inventory_source_bytes(
                    le_inv_src, context="lineage_evidence.inventory_source"
                ) != _canonicalize_inventory_source_bytes(
                    eff_inventory_source, context="inventory_source"
                ):
                    raise ValueError(
                        "lineage_evidence.inventory_source does not match keyword inventory_source."
                    )
            else:
                eff_inventory_source = le_inv_src

        le_mmseqs = lineage_evidence.get("mmseqs2_evidence_bundle")
        if eff_mmseqs_bundle is not None and eff_mmseqs_bundle != le_mmseqs:
            raise ValueError(
                "lineage_evidence.mmseqs2_evidence_bundle does not match keyword mmseqs2_evidence_bundle."
            )
        eff_mmseqs_bundle = le_mmseqs

        le_usalign = lineage_evidence.get("usalign_comparison_evidences")
        if (
            eff_usalign_evidences is not None
            and list(eff_usalign_evidences) != le_usalign
        ):
            raise ValueError(
                "lineage_evidence.usalign_comparison_evidences does not match keyword usalign_comparison_evidences."
            )
        eff_usalign_evidences = le_usalign

        if "plan_receipt" in lineage_evidence:
            le_plan_rec = lineage_evidence["plan_receipt"]
            if eff_plan_receipt is not None and eff_plan_receipt != le_plan_rec:
                raise ValueError(
                    "lineage_evidence.plan_receipt does not match keyword plan_receipt."
                )
            eff_plan_receipt = le_plan_rec

        if "mmseqs2_screen_receipt" in lineage_evidence:
            le_mm_rec = lineage_evidence["mmseqs2_screen_receipt"]
            if (
                eff_mmseqs_receipt is not None
                and eff_mmseqs_receipt != le_mm_rec
            ):
                raise ValueError(
                    "lineage_evidence.mmseqs2_screen_receipt does not match keyword mmseqs2_screen_receipt."
                )
            eff_mmseqs_receipt = le_mm_rec

        if "usalign_comparison_receipts" in lineage_evidence:
            le_us_recs = lineage_evidence["usalign_comparison_receipts"]
            if (
                eff_usalign_receipts is not None
                and list(eff_usalign_receipts) != le_us_recs
            ):
                raise ValueError(
                    "lineage_evidence.usalign_comparison_receipts does not match keyword usalign_comparison_receipts."
                )
            eff_usalign_receipts = le_us_recs

    if eff_inventory_source is None:
        raise ValueError(
            "inventory_source is required in evaluate_dedup_lineage; child receipts cannot be evaluated without raw inventory source."
        )
    if eff_mmseqs_bundle is None:
        raise ValueError(
            "mmseqs2_evidence_bundle is required in evaluate_dedup_lineage; child receipts cannot substitute for raw MMseqs2 TSV evidence."
        )
    if eff_usalign_evidences is None:
        raise ValueError(
            "usalign_comparison_evidences is required in evaluate_dedup_lineage; child receipts cannot substitute for raw US-align output evidence."
        )

    if isinstance(eff_inventory_source, Mapping):
        _assert_no_forged_dedup_claims(
            eff_inventory_source, context="inventory_source"
        )
        normalized_inv_src: bytes | Mapping[str, Any] = canonical_json_bytes(
            eff_inventory_source
        )
    else:
        normalized_inv_src = eff_inventory_source

    bound_inventory = bind_dedup_inventory(
        normalized_inv_src,
        expected_inventory_sha256=expected_inventory_sha256,
        dev_exclusions=dev_exclusions,
    )
    if eff_plan_receipt is not None:
        verified_plan = verify_dedup_comparison_plan(
            eff_plan_receipt,
            inventory_source=normalized_inv_src,
            expected_inventory_sha256=expected_inventory_sha256,
            dev_exclusions=dev_exclusions,
        )
    else:
        verified_plan = plan_dedup_comparisons(
            normalized_inv_src,
            expected_inventory_sha256=expected_inventory_sha256,
            dev_exclusions=dev_exclusions,
        )

    if (
        bundle_raw_inv_sha is not None
        and bundle_raw_inv_sha != bound_inventory["raw_inventory_sha256"]
    ):
        raise ValueError(
            f"lineage_evidence.raw_inventory_sha256 ({bundle_raw_inv_sha}) does not match "
            f"recomputed raw_inventory_sha256 ({bound_inventory['raw_inventory_sha256']})."
        )
    if (
        bundle_canon_inv_sha is not None
        and bundle_canon_inv_sha
        != bound_inventory["canonical_inventory_sha256"]
    ):
        raise ValueError(
            f"lineage_evidence.canonical_inventory_sha256 ({bundle_canon_inv_sha}) does not match "
            f"recomputed canonical_inventory_sha256 ({bound_inventory['canonical_inventory_sha256']})."
        )
    if (
        bundle_inv_rec_sha is not None
        and bundle_inv_rec_sha
        != bound_inventory["dedup_inventory_receipt_sha256"]
    ):
        raise ValueError(
            f"lineage_evidence.dedup_inventory_receipt_sha256 ({bundle_inv_rec_sha}) does not match "
            f"recomputed dedup_inventory_receipt_sha256 ({bound_inventory['dedup_inventory_receipt_sha256']})."
        )
    if (
        bundle_plan_rec_sha is not None
        and bundle_plan_rec_sha
        != verified_plan["dedup_pair_plan_receipt_sha256"]
    ):
        raise ValueError(
            f"lineage_evidence.dedup_pair_plan_receipt_sha256 ({bundle_plan_rec_sha}) does not match "
            f"recomputed dedup_pair_plan_receipt_sha256 ({verified_plan['dedup_pair_plan_receipt_sha256']})."
        )
    if (
        bundle_synth is not None
        and bundle_synth != verified_plan["synthetic_fixture"]
    ):
        raise ValueError(
            f"lineage_evidence.synthetic_fixture ({bundle_synth}) does not match "
            f"verified_plan.synthetic_fixture ({verified_plan['synthetic_fixture']})."
        )

    # Require explicit_bound domain decomposition and non-empty planned structural products across all levels
    if verified_plan["domain_comparison_plan_status"] != "explicit_bound":
        raise ValueError(
            f"evaluate_dedup_lineage requires domain_comparison_plan_status='explicit_bound' "
            f"so both chain_chain and domain_domain structural comparison levels are planned, "
            f"got {verified_plan['domain_comparison_plan_status']!r}."
        )
    if len(verified_plan["usalign_chain_chain_comparisons"]) == 0:
        raise ValueError(
            "evaluate_dedup_lineage requires non-empty planned usalign_chain_chain_comparisons."
        )
    if len(verified_plan["usalign_domain_domain_comparisons"]) == 0:
        raise ValueError(
            "evaluate_dedup_lineage requires non-empty planned usalign_domain_domain_comparisons."
        )

    # Re-evaluate MMseqs2 sequence screen from raw TSV bytes (or empty eligible sequence domain)
    mmseqs_receipt = _evaluate_mmseqs2_sequence_screen_against_verified_plan(
        eff_mmseqs_bundle,
        verified_plan=verified_plan,
        bound_inventory=bound_inventory,
        context="mmseqs2_evidence_bundle",
    )
    if eff_mmseqs_receipt is not None:
        _verify_mmseqs2_screen_receipt_against_expected(
            eff_mmseqs_receipt,
            expected_receipt=mmseqs_receipt,
            context="mmseqs2_screen_receipt",
        )

    for inv_sum in mmseqs_receipt["invocation_summaries"]:
        if not inv_sum["invocation_completed"]:
            raise ValueError(
                f"MMseqs2 invocation {inv_sum['invocation_id']!r} is incomplete "
                f"(search_completed={inv_sum['search_completed']}, "
                f"conversion_completed={inv_sum['conversion_completed']}); "
                f"evaluate_dedup_lineage requires completed evidence across all planned sequence comparisons."
            )

    planned_mmseqs_by_key: dict[tuple[str, ...], dict[str, Any]] = {
        tuple(str(x) for x in c["comparison_key"]): c
        for c in verified_plan["mmseqs2_sequence_comparisons"]
    }
    unassessed_mmseqs_keys = {
        tuple(str(x) for x in ck)
        for ck in mmseqs_receipt["unassessed_comparison_keys"]
    }
    covered_mmseqs_keys = set(planned_mmseqs_by_key.keys()) - unassessed_mmseqs_keys
    if len(planned_mmseqs_by_key) == 0:
        if (
            unassessed_mmseqs_keys
            or covered_mmseqs_keys
            or mmseqs_receipt["invocation_summaries"]
            or mmseqs_receipt["mmseqs2_screen_coverage_status"]
            != MMSEQS2_EMPTY_DOMAIN_COVERAGE_STATUS
        ):
            raise ValueError(
                "Empty planned MMseqs2 sequence comparison domain in dedup_lineage "
                "requires 0 invocations and empty-domain sequence coverage status."
            )
    elif (
        unassessed_mmseqs_keys
        or covered_mmseqs_keys != set(planned_mmseqs_by_key.keys())
        or mmseqs_receipt["mmseqs2_screen_coverage_status"]
        != "declared_complete_all_planned_comparisons_covered"
    ):
        missing_mmseqs_sorted = sorted(
            set(planned_mmseqs_by_key.keys()) - covered_mmseqs_keys
        )
        missing_modes = sorted({ck[2] for ck in missing_mmseqs_sorted})
        missing_dirs = sorted({ck[3] for ck in missing_mmseqs_sorted})
        missing_scopes = sorted({ck[1] for ck in missing_mmseqs_sorted})
        first_missing = (
            list(missing_mmseqs_sorted[0]) if missing_mmseqs_sorted else []
        )
        raise ValueError(
            f"MMseqs2 sequence screen coverage is incomplete in dedup_lineage: "
            f"missing {len(missing_mmseqs_sorted)} of {len(planned_mmseqs_by_key)} planned "
            f"comparison(s) across screen_modes={missing_modes}, directions={missing_dirs}, "
            f"pair_scopes={missing_scopes}; first missing comparison_key: {first_missing}."
        )

    # Re-evaluate all US-align structural comparisons (chain_chain and domain_domain) from raw output bytes
    if not isinstance(eff_usalign_evidences, (list, tuple)):
        raise ValueError(
            f"usalign_comparison_evidences must be a list or tuple of comparison evidence mappings, "
            f"got {type(eff_usalign_evidences).__name__}."
        )
    max_usalign_items = (
        MAX_USALIGN_CHAIN_CHAIN_COMPARISONS
        + MAX_USALIGN_DOMAIN_DOMAIN_COMPARISONS
    )
    if len(eff_usalign_evidences) == 0 or len(eff_usalign_evidences) > max_usalign_items:
        raise ValueError(
            f"usalign_comparison_evidences must contain 1..{max_usalign_items} items, "
            f"got {len(eff_usalign_evidences)}."
        )

    planned_cc_by_key: dict[tuple[str, ...], dict[str, Any]] = {
        tuple(str(x) for x in c["comparison_key"]): c
        for c in verified_plan["usalign_chain_chain_comparisons"]
    }
    planned_dd_by_key: dict[tuple[str, ...], dict[str, Any]] = {
        tuple(str(x) for x in c["comparison_key"]): c
        for c in verified_plan["usalign_domain_domain_comparisons"]
    }

    evaluated_usalign_by_key: dict[tuple[str, ...], dict[str, Any]] = {}
    observed_cc_keys: set[tuple[str, ...]] = set()
    observed_dd_keys: set[tuple[str, ...]] = set()

    for idx, comp_ev in enumerate(eff_usalign_evidences):
        ev_ctx = f"usalign_comparison_evidences[{idx}]"
        comp_rec = _evaluate_usalign_comparison_against_verified_plan(
            comp_ev,
            verified_plan=verified_plan,
            planned_cc_by_key=planned_cc_by_key,
            planned_dd_by_key=planned_dd_by_key,
            context=ev_ctx,
        )
        ck = tuple(str(x) for x in comp_rec["comparison_key"])
        if ck in evaluated_usalign_by_key:
            raise ValueError(
                f"{ev_ctx} duplicates US-align comparison_key {list(ck)}."
            )
        evaluated_usalign_by_key[ck] = comp_rec
        if comp_rec["comparison_level"] == "chain_chain":
            observed_cc_keys.add(ck)
        elif comp_rec["comparison_level"] == "domain_domain":
            observed_dd_keys.add(ck)
        else:
            raise AssertionError(
                f"Unexpected comparison_level {comp_rec['comparison_level']!r}."
            )

    expected_cc_keys = set(planned_cc_by_key.keys())
    if observed_cc_keys != expected_cc_keys:
        missing_cc = sorted(expected_cc_keys - observed_cc_keys)
        extra_cc = sorted(observed_cc_keys - expected_cc_keys)
        if missing_cc:
            missing_cc_scopes = sorted({ck[1] for ck in missing_cc})
            raise ValueError(
                f"US-align chain_chain structural comparison coverage is incomplete in dedup_lineage: "
                f"missing {len(missing_cc)} of {len(expected_cc_keys)} planned chain_chain "
                f"comparison(s) across pair_scopes={missing_cc_scopes}; "
                f"first missing comparison_key: {list(missing_cc[0])}."
            )
        raise ValueError(
            f"US-align chain_chain structural comparisons contain {len(extra_cc)} unexpected "
            f"extra key(s); first extra comparison_key: {list(extra_cc[0])}."
        )

    expected_dd_keys = set(planned_dd_by_key.keys())
    if observed_dd_keys != expected_dd_keys:
        missing_dd = sorted(expected_dd_keys - observed_dd_keys)
        extra_dd = sorted(observed_dd_keys - expected_dd_keys)
        if missing_dd:
            missing_dd_scopes = sorted({ck[1] for ck in missing_dd})
            raise ValueError(
                f"US-align domain_domain structural comparison coverage is incomplete in dedup_lineage: "
                f"missing {len(missing_dd)} of {len(expected_dd_keys)} planned domain_domain "
                f"comparison(s) across pair_scopes={missing_dd_scopes}; "
                f"first missing comparison_key: {list(missing_dd[0])}."
            )
        raise ValueError(
            f"US-align domain_domain structural comparisons contain {len(extra_dd)} unexpected "
            f"extra key(s); first extra comparison_key: {list(extra_dd[0])}."
        )

    if eff_usalign_receipts is not None:
        if not isinstance(eff_usalign_receipts, (list, tuple)):
            raise ValueError(
                f"usalign_comparison_receipts must be a list or tuple when supplied, "
                f"got {type(eff_usalign_receipts).__name__}."
            )
        seen_receipt_keys: set[tuple[str, ...]] = set()
        for r_idx, raw_rec in enumerate(eff_usalign_receipts):
            r_ctx = f"usalign_comparison_receipts[{r_idx}]"
            if isinstance(raw_rec, bytes):
                parsed_r = parse_strict_json_bytes(raw_rec, field_name=r_ctx)
            elif isinstance(raw_rec, Mapping):
                _assert_no_forged_dedup_claims(raw_rec, context=r_ctx)
                parsed_r = dict(raw_rec)
            else:
                raise ValueError(
                    f"{r_ctx} must be canonical UTF-8 JSON bytes or a Mapping, "
                    f"got {type(raw_rec).__name__}."
                )
            r_ck = _validate_product_key_tuple(
                parsed_r.get("comparison_key"),
                field_name=f"{r_ctx}.comparison_key",
                expected_len=5,
            )
            if r_ck in seen_receipt_keys:
                raise ValueError(
                    f"{r_ctx} duplicates US-align receipt comparison_key {list(r_ck)}."
                )
            if r_ck not in evaluated_usalign_by_key:
                raise ValueError(
                    f"{r_ctx}.comparison_key {list(r_ck)} is not in the evaluated planned US-align comparisons."
                )
            _verify_usalign_comparison_receipt_against_expected(
                raw_rec,
                expected_receipt=evaluated_usalign_by_key[r_ck],
                context=r_ctx,
            )
            seen_receipt_keys.add(r_ck)
        if seen_receipt_keys != set(evaluated_usalign_by_key.keys()):
            missing_rec_keys = sorted(
                set(evaluated_usalign_by_key.keys()) - seen_receipt_keys
            )
            raise ValueError(
                f"usalign_comparison_receipts is missing {len(missing_rec_keys)} expected "
                f"receipt(s); first missing comparison_key: {list(missing_rec_keys[0])}."
            )

    # Build deterministic summaries in canonical comparison_key order
    cc_keys_sorted = sorted(expected_cc_keys)
    dd_keys_sorted = sorted(expected_dd_keys)
    mmseqs_keys_sorted = sorted(planned_mmseqs_by_key.keys())

    usalign_cc_summaries: list[dict[str, Any]] = []
    blocking_cc_keys: list[list[str]] = []
    for ck in cc_keys_sorted:
        rec = evaluated_usalign_by_key[ck]
        pa = rec["parsed_alignment"]
        pb = rec["planned_comparison_binding"]
        blocks = bool(pa["blocks_disjointness"])
        if blocks:
            blocking_cc_keys.append(list(ck))
        usalign_cc_summaries.append(
            {
                "comparison_key": list(ck),
                "pair_scope": str(rec["pair_scope"]),
                "comparison_level": "chain_chain",
                "left_owner_id": str(pb["left_owner_id"]),
                "right_owner_id": str(pb["right_owner_id"]),
                "query_subject_id": str(pb["query_subject_id"]),
                "target_subject_id": str(pb["target_subject_id"]),
                "query_declared_length": int(pb["query_declared_length"]),
                "target_declared_length": int(pb["target_declared_length"]),
                "query_coord_sha256": str(pb["query_coord_sha256"]),
                "target_coord_sha256": str(pb["target_coord_sha256"]),
                "raw_output_sha256": str(pa["raw_output_sha256"]),
                "comparison_evidence_sha256": str(
                    rec["comparison_evidence_sha256"]
                ),
                "usalign_comparison_receipt_sha256": str(
                    rec["usalign_comparison_receipt_sha256"]
                ),
                "tm_score_query_norm_token": str(
                    pa["tm_score_query_norm_token"]
                ),
                "tm_score_target_norm_token": str(
                    pa["tm_score_target_norm_token"]
                ),
                "max_tm_score_token": str(pa["max_tm_score_token"]),
                "rmsd_token": str(pa["rmsd_token"]),
                "seq_id_token": str(pa["seq_id_token"]),
                "aligned_length": int(pa["aligned_length"]),
                "blocks_disjointness": blocks,
                "normalization_verification_status": str(
                    rec["normalization_verification_status"]
                ),
                "comparison_assessment_status": str(
                    rec["comparison_assessment_status"]
                ),
            }
        )

    usalign_dd_summaries: list[dict[str, Any]] = []
    blocking_dd_keys: list[list[str]] = []
    for ck in dd_keys_sorted:
        rec = evaluated_usalign_by_key[ck]
        pa = rec["parsed_alignment"]
        pb = rec["planned_comparison_binding"]
        blocks = bool(pa["blocks_disjointness"])
        if blocks:
            blocking_dd_keys.append(list(ck))
        usalign_dd_summaries.append(
            {
                "comparison_key": list(ck),
                "pair_scope": str(rec["pair_scope"]),
                "comparison_level": "domain_domain",
                "left_owner_id": str(pb["left_owner_id"]),
                "right_owner_id": str(pb["right_owner_id"]),
                "query_subject_id": str(pb["query_subject_id"]),
                "target_subject_id": str(pb["target_subject_id"]),
                "query_declared_length": int(pb["query_declared_length"]),
                "target_declared_length": int(pb["target_declared_length"]),
                "query_coord_sha256": str(pb["query_coord_sha256"]),
                "target_coord_sha256": str(pb["target_coord_sha256"]),
                "raw_output_sha256": str(pa["raw_output_sha256"]),
                "comparison_evidence_sha256": str(
                    rec["comparison_evidence_sha256"]
                ),
                "usalign_comparison_receipt_sha256": str(
                    rec["usalign_comparison_receipt_sha256"]
                ),
                "tm_score_query_norm_token": str(
                    pa["tm_score_query_norm_token"]
                ),
                "tm_score_target_norm_token": str(
                    pa["tm_score_target_norm_token"]
                ),
                "max_tm_score_token": str(pa["max_tm_score_token"]),
                "rmsd_token": str(pa["rmsd_token"]),
                "seq_id_token": str(pa["seq_id_token"]),
                "aligned_length": int(pa["aligned_length"]),
                "blocks_disjointness": blocks,
                "normalization_verification_status": str(
                    rec["normalization_verification_status"]
                ),
                "comparison_assessment_status": str(
                    rec["comparison_assessment_status"]
                ),
            }
        )

    blocking_mmseqs_keys: list[list[str]] = [
        list(ck) for ck in mmseqs_receipt["blocking_comparison_keys"]
    ]
    blocking_mmseqs_set = {tuple(ck) for ck in blocking_mmseqs_keys}
    blocking_cc_set = {tuple(ck) for ck in blocking_cc_keys}
    blocking_dd_set = {tuple(ck) for ck in blocking_dd_keys}

    # Build per-accession-pair lineage summaries across all 23 target_to_development and all in_cohort pairs
    all_accession_pairs: list[tuple[str, list[str], str, str]] = []
    for p in verified_plan["target_to_development_pairs"]:
        all_accession_pairs.append(
            (
                "target_to_development",
                list(p["pair_key"]),
                str(p["candidate_target_id"]),
                str(p["development_accession"]),
            )
        )
    for p in verified_plan["in_cohort_target_pairs"]:
        all_accession_pairs.append(
            (
                "in_cohort",
                list(p["pair_key"]),
                str(p["left_target_id"]),
                str(p["right_target_id"]),
            )
        )

    accession_pair_lineage_summaries: list[dict[str, Any]] = []
    blocked_accession_pair_keys: list[list[str]] = []

    for p_scope, p_key, left_owner, right_owner in all_accession_pairs:
        pair_mmseqs = [
            tuple(str(x) for x in c["comparison_key"])
            for c in verified_plan["mmseqs2_sequence_comparisons"]
            if c["pair_scope"] == p_scope
            and str(c["left_owner_id"]) == left_owner
            and str(c["right_owner_id"]) == right_owner
        ]
        pair_mmseqs_prim = [
            ck
            for ck in pair_mmseqs
            if ck[2] == "primary_bidirectional" and ck[3] == "bidirectional"
        ]
        pair_mmseqs_ltr = [
            ck
            for ck in pair_mmseqs
            if ck[2] == "domain_coverage_guard" and ck[3] == "left_to_right"
        ]
        pair_mmseqs_rtl = [
            ck
            for ck in pair_mmseqs
            if ck[2] == "domain_coverage_guard" and ck[3] == "right_to_left"
        ]
        pair_cc = [
            tuple(str(x) for x in c["comparison_key"])
            for c in verified_plan["usalign_chain_chain_comparisons"]
            if c["pair_scope"] == p_scope
            and str(c["left_owner_id"]) == left_owner
            and str(c["right_owner_id"]) == right_owner
        ]
        pair_dd = [
            tuple(str(x) for x in c["comparison_key"])
            for c in verified_plan["usalign_domain_domain_comparisons"]
            if c["pair_scope"] == p_scope
            and str(c["left_owner_id"]) == left_owner
            and str(c["right_owner_id"]) == right_owner
        ]

        p_mm_blocking = sum(1 for ck in pair_mmseqs if ck in blocking_mmseqs_set)
        p_cc_blocking = sum(1 for ck in pair_cc if ck in blocking_cc_set)
        p_dd_blocking = sum(1 for ck in pair_dd if ck in blocking_dd_set)
        p_blocked = (p_mm_blocking + p_cc_blocking + p_dd_blocking) > 0
        if p_blocked:
            blocked_accession_pair_keys.append(p_key)
            p_screen_result = "blocked_by_sequence_or_structural_similarity"
        else:
            p_screen_result = (
                "unevaluable_pending_source_completeness_and_execution_verification"
            )

        accession_pair_lineage_summaries.append(
            {
                "pair_scope": p_scope,
                "pair_key": p_key,
                "left_owner_id": left_owner,
                "right_owner_id": right_owner,
                "planned_mmseqs2_primary_bidirectional": len(pair_mmseqs_prim),
                "covered_mmseqs2_primary_bidirectional": len(pair_mmseqs_prim),
                "planned_mmseqs2_domain_guard_left_to_right": len(
                    pair_mmseqs_ltr
                ),
                "covered_mmseqs2_domain_guard_left_to_right": len(
                    pair_mmseqs_ltr
                ),
                "planned_mmseqs2_domain_guard_right_to_left": len(
                    pair_mmseqs_rtl
                ),
                "covered_mmseqs2_domain_guard_right_to_left": len(
                    pair_mmseqs_rtl
                ),
                "planned_mmseqs2_comparisons": len(pair_mmseqs),
                "covered_mmseqs2_comparisons": len(pair_mmseqs),
                "blocking_mmseqs2_comparisons": p_mm_blocking,
                "planned_usalign_chain_chain_comparisons": len(pair_cc),
                "covered_usalign_chain_chain_comparisons": len(pair_cc),
                "blocking_usalign_chain_chain_comparisons": p_cc_blocking,
                "planned_usalign_domain_domain_comparisons": len(pair_dd),
                "covered_usalign_domain_domain_comparisons": len(pair_dd),
                "blocking_usalign_domain_domain_comparisons": p_dd_blocking,
                "blocking_hit_present": p_blocked,
                "pair_screen_result": p_screen_result,
            }
        )

    blocked_by_mmseqs2 = len(blocking_mmseqs_keys) > 0
    blocked_by_usalign_cc = len(blocking_cc_keys) > 0
    blocked_by_usalign_dd = len(blocking_dd_keys) > 0
    blocking_hit_present = bool(
        blocked_by_mmseqs2 or blocked_by_usalign_cc or blocked_by_usalign_dd
    )

    # Distinct, derived lineage status fields
    contract_valid = True
    comparison_evidence_complete = True
    source_inventory_complete = False
    execution_verified = False
    native_format_verified = False
    producer_format_verified = False
    search_completeness_verified = False

    if blocking_hit_present:
        screen_result = "blocked_by_sequence_or_structural_similarity"
    else:
        screen_result = (
            "unevaluable_pending_source_completeness_and_execution_verification"
        )

    unevaluable_reasons = [
        "source_inventory_completeness_unverified_parent_model_coverage_is_source_attested_or_unassessed",
        "domain_decomposition_boundaries_and_residue_position_maps_are_source_attested_not_coordinate_extracted",
        "development_reference_completeness_unverified_round2_source_attested_and_1sar_single_role_per_inventory",
        "native_and_producer_output_formats_unverified_no_committed_mmseqs2_or_usalign_output_witness",
        "mmseqs2_search_completeness_settings_unresolved_pending_freeze",
    ]

    usalign_receipt_sha256s = [
        str(evaluated_usalign_by_key[ck]["usalign_comparison_receipt_sha256"])
        for ck in (cc_keys_sorted + dd_keys_sorted)
    ]
    usalign_evidence_bundle_sha256 = canonical_json_sha256(
        {
            "chain_chain": [
                {
                    "comparison_key": list(ck),
                    "comparison_evidence_sha256": str(
                        evaluated_usalign_by_key[ck][
                            "comparison_evidence_sha256"
                        ]
                    ),
                    "raw_output_sha256": str(
                        evaluated_usalign_by_key[ck]["parsed_alignment"][
                            "raw_output_sha256"
                        ]
                    ),
                }
                for ck in cc_keys_sorted
            ],
            "domain_domain": [
                {
                    "comparison_key": list(ck),
                    "comparison_evidence_sha256": str(
                        evaluated_usalign_by_key[ck][
                            "comparison_evidence_sha256"
                        ]
                    ),
                    "raw_output_sha256": str(
                        evaluated_usalign_by_key[ck]["parsed_alignment"][
                            "raw_output_sha256"
                        ]
                    ),
                }
                for ck in dd_keys_sorted
            ],
        }
    )
    dedup_lineage_evidence_sha256 = canonical_json_sha256(
        {
            "schema": DEDUP_LINEAGE_EVIDENCE_SCHEMA,
            "raw_inventory_sha256": verified_plan["raw_inventory_sha256"],
            "canonical_inventory_sha256": verified_plan[
                "canonical_inventory_sha256"
            ],
            "dedup_inventory_receipt_sha256": verified_plan[
                "dedup_inventory_receipt_sha256"
            ],
            "dedup_pair_plan_receipt_sha256": verified_plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "synthetic_fixture": verified_plan["synthetic_fixture"],
            "mmseqs2_evidence_bundle_sha256": mmseqs_receipt[
                "evidence_bundle_sha256"
            ],
            "usalign_evidence_bundle_sha256": usalign_evidence_bundle_sha256,
        }
    )

    plan_scope = copy.deepcopy(
        verified_plan["coverage_and_verification_scope"]
    )
    plan_scope.update(
        {
            "contract_valid": contract_valid,
            "comparison_evidence_complete": comparison_evidence_complete,
            "source_inventory_complete": source_inventory_complete,
            "parent_model_coverage_verified": False,
            "inventory_completeness_verified": False,
            "omitted_parent_chains_detectable_from_inventory_only": False,
            "residue_position_map_verified": False,
            "independent_coordinate_length_extracted": False,
            "length_label_verification_scope": USALIGN_LENGTH_LABEL_VERIFICATION_SCOPE,
            "execution_verified": execution_verified,
            "producer_format_verified": producer_format_verified,
            "native_format_verified": native_format_verified,
            "search_completeness_verified": search_completeness_verified,
            "mmseqs2_screen_executed": False,
            "usalign_screen_executed": False,
            "scores_parsed": False,
            "mmseqs2_scores_parsed": False,
            "usalign_scores_parsed": False,
            "lineage_verified": False,
            "dedup_lineage_verified": False,
            "all_pairs_passed": False,
            "cohort_disjointness_verified": False,
            "disjointness_verified": False,
            "dedup_passed": False,
            "screen_passed": False,
            "ready_for_enrollment": False,
        }
    )

    unresolved_bindings = copy.deepcopy(verified_plan["unresolved_bindings"])
    unresolved_bindings.update(
        {
            "source_inventory_completeness_unverified": True,
            "mmseqs2_search_settings_unresolved": True,
            "mmseqs2_native_output_witness_unresolved": True,
            "usalign_native_output_witness_unresolved": True,
        }
    )
    unresolved_bindings["has_unresolved_bindings"] = any(
        bool(v)
        for k, v in unresolved_bindings.items()
        if k != "has_unresolved_bindings"
    )

    mmseqs_keys_as_lists = [list(ck) for ck in mmseqs_keys_sorted]
    cc_keys_as_lists = [list(ck) for ck in cc_keys_sorted]
    dd_keys_as_lists = [list(ck) for ck in dd_keys_sorted]

    comparison_key_set_digests = {
        "planned_mmseqs2_comparison_keys_sha256": canonical_json_sha256(
            {"keys": mmseqs_keys_as_lists}
        ),
        "observed_mmseqs2_comparison_keys_sha256": canonical_json_sha256(
            {"keys": mmseqs_keys_as_lists}
        ),
        "blocking_mmseqs2_comparison_keys_sha256": canonical_json_sha256(
            {"keys": blocking_mmseqs_keys}
        ),
        "planned_usalign_chain_chain_comparison_keys_sha256": canonical_json_sha256(
            {"keys": cc_keys_as_lists}
        ),
        "observed_usalign_chain_chain_comparison_keys_sha256": canonical_json_sha256(
            {"keys": cc_keys_as_lists}
        ),
        "blocking_usalign_chain_chain_comparison_keys_sha256": canonical_json_sha256(
            {"keys": blocking_cc_keys}
        ),
        "planned_usalign_domain_domain_comparison_keys_sha256": canonical_json_sha256(
            {"keys": dd_keys_as_lists}
        ),
        "observed_usalign_domain_domain_comparison_keys_sha256": canonical_json_sha256(
            {"keys": dd_keys_as_lists}
        ),
        "blocking_usalign_domain_domain_comparison_keys_sha256": canonical_json_sha256(
            {"keys": blocking_dd_keys}
        ),
    }

    total_planned_products = (
        len(mmseqs_keys_sorted) + len(cc_keys_sorted) + len(dd_keys_sorted)
    )
    total_blocking_comparisons = (
        len(blocking_mmseqs_keys)
        + len(blocking_cc_keys)
        + len(blocking_dd_keys)
    )

    lineage_counts = copy.deepcopy(verified_plan["counts"])
    lineage_counts.update(
        {
            "mmseqs2_invocation_count": mmseqs_receipt["counts"][
                "invocation_count"
            ],
            "mmseqs2_completed_invocation_count": mmseqs_receipt["counts"][
                "completed_invocation_count"
            ],
            "planned_mmseqs2_comparisons": len(mmseqs_keys_sorted),
            "observed_mmseqs2_comparisons": len(mmseqs_keys_sorted),
            "unassessed_mmseqs2_comparisons": 0,
            "blocking_mmseqs2_comparisons": len(blocking_mmseqs_keys),
            "planned_usalign_chain_chain_comparisons": len(cc_keys_sorted),
            "observed_usalign_chain_chain_comparisons": len(cc_keys_sorted),
            "unassessed_usalign_chain_chain_comparisons": 0,
            "blocking_usalign_chain_chain_comparisons": len(blocking_cc_keys),
            "planned_usalign_domain_domain_comparisons": len(dd_keys_sorted),
            "observed_usalign_domain_domain_comparisons": len(dd_keys_sorted),
            "unassessed_usalign_domain_domain_comparisons": 0,
            "blocking_usalign_domain_domain_comparisons": len(blocking_dd_keys),
            "planned_total_comparison_products": total_planned_products,
            "observed_total_comparison_products": total_planned_products,
            "unassessed_total_comparison_products": 0,
            "total_blocking_comparisons": total_blocking_comparisons,
            "blocked_accession_pairs": len(blocked_accession_pair_keys),
            "unevaluable_non_blocking_accession_pairs": len(all_accession_pairs)
            - len(blocked_accession_pair_keys),
        }
    )

    receipt_payload: dict[str, Any] = {
        "schema": DEDUP_LINEAGE_RECEIPT_SCHEMA,
        "stage3_status": DEDUP_LINEAGE_STAGE3_STATUS,
        "dedup_lineage_status": DEDUP_LINEAGE_STATUS,
        "contract_valid": contract_valid,
        "comparison_evidence_complete": comparison_evidence_complete,
        "source_inventory_complete": source_inventory_complete,
        "screen_result": screen_result,
        "blocking_hit_present": blocking_hit_present,
        "execution_verified": execution_verified,
        "native_format_verified": native_format_verified,
        "producer_format_verified": producer_format_verified,
        "search_completeness_verified": search_completeness_verified,
        "native_format_verification": {
            "native_format_verified": False,
            "producer_format_verified": False,
            "mmseqs2_format_contract": MMSEQS2_TSV_FORMAT_CONTRACT,
            "mmseqs2_required_format_output_spec": MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC,
            "mmseqs2_required_value_scale": MMSEQS2_REQUIRED_VALUE_SCALE,
            "mmseqs2_native_format_verified": False,
            "mmseqs2_native_output_witness_status": MMSEQS2_NATIVE_OUTPUT_WITNESS_STATUS,
            "usalign_parser_contract": USALIGN_RAW_OUTPUT_CONTRACT,
            "usalign_producer_format_verified": False,
            "usalign_native_format_verified": False,
            "usalign_native_output_witness_status": USALIGN_NATIVE_OUTPUT_WITNESS_STATUS,
            "usalign_length_label_verification_scope": USALIGN_LENGTH_LABEL_VERIFICATION_SCOPE,
            "independent_coordinate_length_extracted": False,
        },
        "raw_inventory_sha256": verified_plan["raw_inventory_sha256"],
        "canonical_inventory_sha256": verified_plan[
            "canonical_inventory_sha256"
        ],
        "dedup_inventory_receipt_sha256": verified_plan[
            "dedup_inventory_receipt_sha256"
        ],
        "dedup_pair_plan_receipt_sha256": verified_plan[
            "dedup_pair_plan_receipt_sha256"
        ],
        "mmseqs2_evidence_bundle_sha256": mmseqs_receipt[
            "evidence_bundle_sha256"
        ],
        "mmseqs2_screen_receipt_sha256": mmseqs_receipt[
            "mmseqs2_screen_receipt_sha256"
        ],
        "usalign_evidence_bundle_sha256": usalign_evidence_bundle_sha256,
        "usalign_comparison_receipt_sha256s": usalign_receipt_sha256s,
        "dedup_lineage_evidence_sha256": dedup_lineage_evidence_sha256,
        "synthetic_fixture": verified_plan["synthetic_fixture"],
        "coverage_and_verification_scope": plan_scope,
        "source_pins": copy.deepcopy(verified_plan["source_pins"]),
        "u02_policy_parameters": copy.deepcopy(U02_POLICY_PARAMETERS),
        "domain_decomposition_policy": copy.deepcopy(
            verified_plan["domain_decomposition_policy"]
        ),
        "development_reference_policy": copy.deepcopy(
            verified_plan["development_reference_policy"]
        ),
        "search_settings_provenance": copy.deepcopy(
            mmseqs_receipt["search_settings_provenance"]
        ),
        "unresolved_bindings": unresolved_bindings,
        "unevaluable_reasons": unevaluable_reasons,
        "counts": lineage_counts,
        "comparison_key_set_digests": comparison_key_set_digests,
        "blocking_summary": {
            "blocking_hit_present": blocking_hit_present,
            "blocked_by_mmseqs2": blocked_by_mmseqs2,
            "blocked_by_usalign_chain_chain": blocked_by_usalign_cc,
            "blocked_by_usalign_domain_domain": blocked_by_usalign_dd,
            "blocking_mmseqs2_comparison_keys": blocking_mmseqs_keys,
            "blocking_usalign_chain_chain_comparison_keys": blocking_cc_keys,
            "blocking_usalign_domain_domain_comparison_keys": blocking_dd_keys,
            "blocked_accession_pair_keys": blocked_accession_pair_keys,
        },
        "mmseqs2_screen_summary": {
            "mmseqs2_screen_receipt_sha256": mmseqs_receipt[
                "mmseqs2_screen_receipt_sha256"
            ],
            "mmseqs2_evidence_bundle_sha256": mmseqs_receipt[
                "evidence_bundle_sha256"
            ],
            "mmseqs2_screen_coverage_status": mmseqs_receipt[
                "mmseqs2_screen_coverage_status"
            ],
            "mmseqs2_overall_assessment_status": mmseqs_receipt[
                "mmseqs2_overall_assessment_status"
            ],
            "mmseqs2_search_settings_status": mmseqs_receipt[
                "mmseqs2_search_settings_status"
            ],
            "counts": copy.deepcopy(mmseqs_receipt["counts"]),
            "blocking_comparison_keys": blocking_mmseqs_keys,
            "unassessed_comparison_keys": [],
            "invocation_digests": [
                {
                    "invocation_id": str(s["invocation_id"]),
                    "screen_mode": str(s["screen_mode"]),
                    "direction": str(s["direction"]),
                    "pair_scope": str(s["pair_scope"]),
                    "query_subject_inventory_sha256": str(
                        s["query_subject_inventory_sha256"]
                    ),
                    "target_subject_inventory_sha256": str(
                        s["target_subject_inventory_sha256"]
                    ),
                    "raw_tsv_sha256": str(s["raw_tsv_sha256"]),
                    "covered_planned_comparison_count": int(
                        s["covered_planned_comparison_count"]
                    ),
                    "blocking_hit_count": int(s["blocking_hit_count"]),
                }
                for s in mmseqs_receipt["invocation_summaries"]
            ],
        },
        "usalign_chain_chain_summaries": usalign_cc_summaries,
        "usalign_domain_domain_summaries": usalign_dd_summaries,
        "accession_pair_lineage_summaries": accession_pair_lineage_summaries,
        "sequence_fold_dedup_verified": False,
        "registration_status": REGISTRATION_STATUS,
    }
    stamped = stamp_result_free_receipt(receipt_payload)
    stamped["dedup_lineage_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_dedup_lineage_receipt(
    lineage_receipt: bytes | Mapping[str, Any],
    lineage_evidence: Mapping[str, Any] | None = None,
    *,
    inventory_source: bytes | Mapping[str, Any] | None = None,
    mmseqs2_evidence_bundle: Mapping[str, Any] | None = None,
    usalign_comparison_evidences: Sequence[Mapping[str, Any]] | None = None,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    mmseqs2_screen_receipt: bytes | Mapping[str, Any] | None = None,
    usalign_comparison_receipts: Sequence[bytes | Mapping[str, Any]] | None = None,
    expected_inventory_sha256: str | None = None,
    dev_exclusions: bytes | str | Path | Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a Stage 3 dedup lineage receipt by rebuilding the pair plan and re-evaluating all raw screen evidence."""
    _reject_extra_kwargs(extra_kwargs, context="verify_dedup_lineage_receipt")
    if isinstance(lineage_receipt, bytes):
        parsed_receipt = parse_strict_json_bytes(
            lineage_receipt, field_name="lineage_receipt"
        )
        if lineage_receipt != canonical_json_bytes(parsed_receipt):
            raise ValueError(
                "lineage_receipt raw bytes must be canonical UTF-8 JSON bytes "
                "(sorted keys, compact separators)."
            )
    elif isinstance(lineage_receipt, Mapping):
        _assert_no_forged_dedup_claims(
            lineage_receipt, context="lineage_receipt"
        )
        parsed_receipt = parse_strict_json_bytes(
            canonical_json_bytes(lineage_receipt),
            field_name="lineage_receipt",
        )
    else:
        raise ValueError(
            f"lineage_receipt must be canonical UTF-8 JSON bytes or a Mapping, "
            f"got {type(lineage_receipt).__name__}."
        )

    _assert_no_forged_dedup_claims(parsed_receipt, context="lineage_receipt")
    unknown_keys = (
        set(parsed_receipt.keys()) - _DEDUP_LINEAGE_RECEIPT_REQUIRED_KEYS
    )
    if unknown_keys:
        raise ValueError(
            f"Unsupported top-level keys in lineage_receipt: {sorted(unknown_keys)}."
        )
    missing_keys = _DEDUP_LINEAGE_RECEIPT_REQUIRED_KEYS - set(
        parsed_receipt.keys()
    )
    if missing_keys:
        raise ValueError(
            f"Missing required top-level keys in lineage_receipt: {sorted(missing_keys)}."
        )
    if parsed_receipt.get("schema") != DEDUP_LINEAGE_RECEIPT_SCHEMA:
        raise ValueError(
            f"lineage_receipt.schema must be {DEDUP_LINEAGE_RECEIPT_SCHEMA!r}, "
            f"got {parsed_receipt.get('schema')!r}."
        )

    screen_res = parsed_receipt.get("screen_result")
    if screen_res not in ALLOWED_DEDUP_LINEAGE_SCREEN_RESULTS:
        raise ValueError(
            f"lineage_receipt.screen_result must be one of "
            f"{sorted(ALLOWED_DEDUP_LINEAGE_SCREEN_RESULTS)} "
            f"(permissive full-source disjointness values are forbidden), got {screen_res!r}."
        )

    declared_receipt_sha = validate_sha256(
        parsed_receipt.get("dedup_lineage_receipt_sha256"),
        field_name="lineage_receipt.dedup_lineage_receipt_sha256",
    )

    expected_receipt = evaluate_dedup_lineage(
        lineage_evidence,
        inventory_source=inventory_source,
        mmseqs2_evidence_bundle=mmseqs2_evidence_bundle,
        usalign_comparison_evidences=usalign_comparison_evidences,
        plan_receipt=plan_receipt,
        mmseqs2_screen_receipt=mmseqs2_screen_receipt,
        usalign_comparison_receipts=usalign_comparison_receipts,
        expected_inventory_sha256=expected_inventory_sha256,
        dev_exclusions=dev_exclusions,
    )

    for status_key in (
        "stage3_status",
        "dedup_lineage_status",
        "contract_valid",
        "comparison_evidence_complete",
        "source_inventory_complete",
        "screen_result",
        "blocking_hit_present",
        "execution_verified",
        "native_format_verified",
        "producer_format_verified",
        "search_completeness_verified",
        "native_format_verification",
        "coverage_and_verification_scope",
        "search_settings_provenance",
        "unresolved_bindings",
        "unevaluable_reasons",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "sequence_fold_dedup_verified",
        "selected_identifier",
    ):
        if parsed_receipt.get(status_key) != expected_receipt.get(status_key):
            raise ValueError(
                f"lineage_receipt.{status_key} is derived and not caller-authoritative: "
                f"observed {parsed_receipt.get(status_key)!r}, "
                f"expected {expected_receipt.get(status_key)!r}."
            )

    for content_key in (
        "raw_inventory_sha256",
        "canonical_inventory_sha256",
        "dedup_inventory_receipt_sha256",
        "dedup_pair_plan_receipt_sha256",
        "mmseqs2_evidence_bundle_sha256",
        "mmseqs2_screen_receipt_sha256",
        "usalign_evidence_bundle_sha256",
        "usalign_comparison_receipt_sha256s",
        "dedup_lineage_evidence_sha256",
        "synthetic_fixture",
        "source_pins",
        "u02_policy_parameters",
        "domain_decomposition_policy",
        "development_reference_policy",
        "counts",
        "comparison_key_set_digests",
        "blocking_summary",
        "mmseqs2_screen_summary",
        "usalign_chain_chain_summaries",
        "usalign_domain_domain_summaries",
        "accession_pair_lineage_summaries",
    ):
        if parsed_receipt.get(content_key) != expected_receipt.get(content_key):
            raise ValueError(
                f"lineage_receipt.{content_key} does not match deterministic "
                f"re-evaluation from raw inventory and raw screen evidence."
            )

    without_self_sha = {
        k: v
        for k, v in parsed_receipt.items()
        if k != "dedup_lineage_receipt_sha256"
    }
    recomputed_sha = canonical_json_sha256(without_self_sha)
    if (
        declared_receipt_sha != recomputed_sha
        or declared_receipt_sha
        != expected_receipt["dedup_lineage_receipt_sha256"]
    ):
        raise ValueError(
            f"lineage_receipt.dedup_lineage_receipt_sha256 mismatch: declared "
            f"{declared_receipt_sha}, recomputed {recomputed_sha}, expected "
            f"{expected_receipt['dedup_lineage_receipt_sha256']}."
        )

    return expected_receipt


build_dedup_lineage = evaluate_dedup_lineage
integrate_dedup_lineage = evaluate_dedup_lineage
verify_dedup_lineage = verify_dedup_lineage_receipt


__all__ = [
    "ALLOWED_BINDING_POLICY_STATUSES",
    "ALLOWED_COVERAGE_ATTESTATIONS",
    "ALLOWED_DEDUP_LINEAGE_SCREEN_RESULTS",
    "ALLOWED_MMSEQS2_DIRECTIONS_BY_SCREEN",
    "ALLOWED_MMSEQS2_SCREEN_MODES",
    "ALLOWED_ONESAR_COORDINATE_SUBJECT_ROLES",
    "ALLOWED_PAIR_SCOPES",
    "ALLOWED_ROUND2_COORDINATE_ROLES",
    "ALLOWED_STRUCTURAL_COMPARISON_LEVELS",
    "ALLOWED_USALIGN_NORMALIZATION_STATUSES",
    "DEDUP_COMPARISON_PLAN_SCHEMA",
    "DEDUP_COMPARISON_PLAN_STATUS",
    "DEDUP_INVENTORY_INPUT_SCHEMA",
    "DEDUP_INVENTORY_RECEIPT_SCHEMA",
    "DEDUP_LINEAGE_EVIDENCE_SCHEMA",
    "DEDUP_LINEAGE_RECEIPT_SCHEMA",
    "DEDUP_LINEAGE_SCHEMA",
    "DEDUP_LINEAGE_STAGE3_STATUS",
    "DEDUP_LINEAGE_STATUS",
    "DEDUP_PAIR_PLAN_SCHEMA",
    "DEDUP_PAIR_PLAN_STAGE3_STATUS",
    "DEDUP_SOURCE_PINS",
    "EXPECTED_PLAN_DEVELOPMENT_EXCLUSIONS",
    "MAX_IN_COHORT_ACCESSION_PAIRS",
    "MAX_MMSEQS2_INVOCATIONS",
    "MAX_MMSEQS2_SEQUENCE_COMPARISONS",
    "MAX_MMSEQS2_TSV_FIELD_CHARS",
    "MAX_MMSEQS2_TSV_LINE_CHARS",
    "MAX_MMSEQS2_TSV_RAW_BYTES",
    "MAX_MMSEQS2_TSV_ROWS",
    "MAX_PLAN_CANDIDATE_TARGETS",
    "MAX_PLAN_CHAINS_PER_OWNER",
    "MAX_PLAN_DOMAINS_PER_OWNER",
    "MAX_TARGET_TO_DEV_ACCESSION_PAIRS",
    "MAX_TOTAL_COMPARISON_PRODUCTS",
    "MAX_USALIGN_ARGV_TOKENS",
    "MAX_USALIGN_ARGV_TOKEN_CHARS",
    "MAX_USALIGN_CHAIN_CHAIN_COMPARISONS",
    "MAX_USALIGN_DOMAIN_DOMAIN_COMPARISONS",
    "MAX_USALIGN_FIELD_CHARS",
    "MAX_USALIGN_RAW_LINE_CHARS",
    "MAX_USALIGN_RAW_OUTPUT_BYTES",
    "MAX_USALIGN_RAW_OUTPUT_LINES",
    "MIN_SEQUENCE_CHAIN_LENGTH",
    "MMSEQS2_EMPTY_DOMAIN_COVERAGE_STATUS",
    "MMSEQS2_EMPTY_DOMAIN_OVERALL_STATUS",
    "MMSEQS2_EMPTY_DOMAIN_PARSER_STATUS",
    "MMSEQS2_EMPTY_DOMAIN_STAGE3_STATUS",
    "MMSEQS2_EVIDENCE_BUNDLE_SCHEMA",
    "MMSEQS2_NATIVE_OUTPUT_WITNESS_STATUS",
    "MMSEQS2_PARSER_STAGE3_STATUS",
    "MMSEQS2_PARSER_STATUS",
    "MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC",
    "MMSEQS2_REQUIRED_VALUE_SCALE",
    "MMSEQS2_SCREEN_RECEIPT_SCHEMA",
    "MMSEQS2_SEARCH_SETTINGS_STATUS",
    "MMSEQS2_TSV_FORMAT_CONTRACT",
    "RESERVED_DEDUP_STATUS_AND_SELECTION_KEYS",
    "STEP1_USER_SELECTIONS_RELPATH",
    "STEP1_USER_SELECTIONS_SHA256",
    "U02_POLICY_PARAMETERS",
    "USALIGN_COMPARISON_EVIDENCE_SCHEMA",
    "USALIGN_COMPARISON_RECEIPT_SCHEMA",
    "USALIGN_LENGTH_LABEL_VERIFICATION_SCOPE",
    "USALIGN_NATIVE_OUTPUT_WITNESS_STATUS",
    "USALIGN_PARSER_STAGE3_STATUS",
    "USALIGN_PARSER_STATUS",
    "USALIGN_RAW_OUTPUT_CONTRACT",
    "bind_dedup_inventory",
    "build_dedup_lineage",
    "build_dedup_pair_plan",
    "compute_mmseqs2_row_blocks_disjointness",
    "compute_usalign_tm_pair_blocks_disjointness",
    "evaluate_dedup_lineage",
    "evaluate_mmseqs2_sequence_screen",
    "evaluate_usalign_structural_comparison",
    "integrate_dedup_lineage",
    "parse_mmseqs2_tsv_bytes",
    "parse_usalign_raw_output_bytes",
    "plan_dedup_comparisons",
    "plan_dedup_pair_comparisons",
    "verify_dedup_comparison_plan",
    "verify_dedup_lineage",
    "verify_dedup_lineage_receipt",
    "verify_dedup_pair_plan",
    "verify_mmseqs2_sequence_screen_receipt",
    "verify_usalign_comparison_receipt",
]


