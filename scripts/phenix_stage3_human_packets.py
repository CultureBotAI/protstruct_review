#!/usr/bin/env python3
"""Stage 3 private synthetic human allocation, comparative schedules, and blinded session packet projections (Tasks 2322 & 2323).

Scope and epistemic boundary (#1580):
- Implements independently sourced private synthetic human allocation validation,
  deterministic per-target 6-field comparative schedule construction, and per-session
  human executor delivery and blinded assessor packet projections under U13
  (``ref/research/phenix_step1_user_selections_2026-11-15.md`` lines 243-255).
- Binds actual synthetic target / starting-model / common-analysis-derivative / restraint-CIF
  byte tuples across 4 difficulty tiers (12 targets/tier = 48 targets total) and 3 pseudonymous
  refiners with pinned source qualification attestations.
- Qualification claims require source attestations and are NOT independently verified
  (``qualification_claims_independently_verified=False``, ``real_human_enrollment_verified=False``).
- Validates U13 allocation invariants:
  * 16 disjoint primary ownership targets per refiner covering all 48 targets,
  * 12 overlap targets (3 per tier across the 4 tiers) assessed by all 3 refiners,
  * 4 blinded same-refiner repeats per refiner (12 repeats total) of earlier sessions by the
    same refiner on the same target with identical frozen input bytes/hashes.
- Under the declared 84-session synthetic accounting convention (48 primary + 24 non-owner
  overlap participation + 12 repeats = 84 sessions), the primary owner's session on an overlap
  target counts once toward that target's 3-refiner overlap coverage. Does NOT impose unapproved
  equal total refiner workloads (e.g. 26/29/29 and 28/28/28 are both supported), 4 primary
  targets/tier/refiner, 1 repeat/tier/refiner, mandatory washout intervals, or track multipliers.
- Optional configuration ``None`` sentinels vs. copied declarations (#1579):
  Optional descriptor configuration keys ``starting_model_relpath=None``,
  ``common_analysis_derivative_relpath=None``, and ``allowed_restraints=None`` act as explicit
  configuration sentinels (inheriting bound target defaults for per-session overrides or
  default target descriptors). ``allowed_restraint_bytes_by_id=None`` means no supplied
  raw-byte map (empty restraint byte map) and does not inherit target restraint bytes, so it
  cannot satisfy a non-empty restraint descriptor set. By contrast, copied identity, tier,
  track, schema, byte-length, and SHA-256 digest declarations
  (``schema``, ``target_id``, ``tier``, ``track_id``, ``starting_model_byte_length``,
  ``common_analysis_derivative_mtz_byte_length``, ``starting_model_sha256``,
  ``common_analysis_derivative_mtz_sha256``, ``allowed_restraints_digest_sha256``,
  ``frozen_input_bundle_sha256``) reject a present ``None`` value and validate strict type
  and value whenever the key is present.
- Per-session executor and assessor packet projections (Task 2323):
  * Uses :func:`audit_rsleep_comparative_packet` internally against the Custodian seal,
    6-field comparative schedule, raw model/derivative/restraint/parent/control bytes, and a
    required non-empty independent ``forbidden_pdb_accessions`` identity set.
  * Retains full session/trajectory/refiner/role/repeat/metadata/readout provenance in the
    Custodian-private session audit record only; never publishes the full-study allocation
    manifest or copied private ``packet_metadata``.
  * ``executor_packet`` exposes only the opaque ``session_id``, anonymized ``target_id``,
    ``track_id``, the U13 toolkit/budget allowlist (``Coot`` plus 5 named PHENIX programs,
    7200 s, 25 cycles, no external database/homolog/AFDB search, no computational move/token
    rules), and verified artifact descriptors/digests.
  * ``assessor_packet`` additionally excludes ``arm_id``, ``refiner_id``, ``session_id``,
    ``trajectory_id``, ``role``, ``repeat_of``, and human toolkit/budget labels while
    preserving artifact content fingerprints and crystallographic data.
  * Explicitly disclaims structural/pretraining anonymity and unseen runtime/enclave isolation.
- Preserves ``full_study_allocation_reconciled=False`` on underlying ``rsleep`` comparative
  schedule receipts, keeps pending staged human sessions in
  ``all_comparative_lock_barrier_trajectory_ids``, and fabricates no runtime execution events.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import copy
import re
import shlex
from typing import Any

import gemmi

from phenix_stage3_contracts import (
    REGISTRATION_STATUS,
    assert_no_forged_status_claims,
    canonical_json_bytes,
    canonical_json_sha256,
    parse_strict_json_bytes,
    sha256_bytes,
    stamp_result_free_receipt,
    validate_finite_number,
    validate_non_empty_str,
    validate_pdb_accession,
    validate_portable_relpath,
    validate_sha256,
    validate_strict_bool,
    validate_strict_int,
    verify_optional_expected_sha256,
)
from phenix_stage3_rsleep import (
    RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS,
    RSLEEP_COMPARATIVE_HUMAN_ARM_IDS,
    RSLEEP_COMPARATIVE_PACKET_SCHEMA,
    RSLEEP_COMPARATIVE_TRACK_IDS,
    RSLEEP_CONVENTION_STATUS,
    RSLEEP_CONVENTION_VERSION,
    RSLEEP_SCHEDULE_DISPOSITIONS,
    _compute_domain_separated_hmac_hex,
    _extract_and_validate_mtz_transform_metadata,
    audit_rsleep_comparative_packet,
    freeze_rsleep_comparative_schedule,
    verify_rsleep_comparative_schedule,
)

HUMAN_ALLOCATION_CONTRACT_SCHEMA = (
    "phenix_stage3_private_human_allocation_and_schedule_contract_v1"
)
HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA = (
    "phenix_stage3_private_identity_authority_v1"
)
HUMAN_PUBLIC_ALIAS_HMAC_DOMAIN = (
    "phenix-stage3-public-projection-alias-v1"
)
HUMAN_REFINER_QUALIFICATION_SCHEMA = (
    "phenix_stage3_human_refiner_qualification_attestation_v1"
)
HUMAN_REFINER_SOURCE_ATTESTATION_SCHEMA = (
    "phenix_stage3_human_refiner_source_attestation_v1"
)
HUMAN_REFINER_MIN_REFINEMENT_YEARS = 3.0
HUMAN_REFINER_MIN_DEPOSITED_PDB_STRUCTURES = 5
HUMAN_REFINER_QUALIFICATION_EVIDENCE_SCOPE = (
    "synthetic_source_declaration_only_not_independently_verified"
)
HUMAN_TARGET_FROZEN_INPUT_TUPLE_SCHEMA = (
    "phenix_stage3_human_target_frozen_input_tuple_v1"
)
HUMAN_EXECUTOR_PACKET_SCHEMA = (
    "phenix_stage3_human_executor_session_packet_v1"
)
HUMAN_EXECUTOR_PACKET_STAGE3_STATUS = (
    "human_executor_session_packet_projected_result_free"
)
HUMAN_ASSESSOR_PACKET_SCHEMA = (
    "phenix_stage3_blinded_assessor_packet_v1"
)
ASSESSOR_BLINDED_PACKET_SCHEMA = HUMAN_ASSESSOR_PACKET_SCHEMA
ASSESSOR_PACKET_STAGE3_STATUS = (
    "blinded_assessor_packet_projected_result_free"
)
HUMAN_PRIVATE_SESSION_PACKET_AUDIT_SCHEMA = (
    "phenix_stage3_human_private_session_packet_audit_v1"
)
HUMAN_SUPPORTED_ARTIFACT_CARRIERS: tuple[str, ...] = (
    "mtz_common_analysis_derivative",
    "pdb_starting_model",
    "mmcif_starting_model",
    "cif_allowed_restraint",
)
HUMAN_PROJECTION_EPISTEMIC_LIMITS_NOTE = (
    "Synthetic Stage 3 per-session human executor and assessor packet projections only: "
    "(1) derived from independently verified Custodian-private allocation, schedule, identity, "
    "and seal authorities plus byte-inspected model/derivative/restraint artifacts via "
    "audit_rsleep_comparative_packet without exposing the full-study allocation manifest, "
    "refiner identities/qualifications, repeat linkage, private packet_metadata, or sealed "
    "parent/control/sleep artifacts; "
    "(2) executor_packet exposes only per-session HMAC-keyed public aliases for "
    "executor_packet_id, session_id, target_id, and track_id, the U13 toolkit/budget "
    "allowlist (Coot plus phenix.xtriage, phenix.ready_set, phenix.refine, phenix.ligandfit, "
    "phenix.pdbtools; 7200 s; 25 cycles; no external database/homolog/AFDB search; no "
    "computational outer-loop move/token rules), and verified neutral artifact "
    "descriptors/digests; "
    "(3) assessor_packet uses a separate arm-neutral schema, status, limitations note, and "
    "audience-separated HMAC-keyed public aliases excluding arm_id, refiner_id, session_id, "
    "trajectory_id, role, repeat_of, and human/U13/toolkit/budget labels while preserving "
    "content fingerprints and crystallographic data; "
    "(4) repeat_linkage_exposed=False and refiner_identity_or_qualification_exposed=False "
    "mean only that explicit allocation metadata is omitted from the projected packet and "
    "never imply that raw artifact content or cryptographic fingerprints cannot be matched "
    "across sessions, and bounded lexical/header/tag screening and independent forbidden "
    "identity sets cannot prove structural or pretraining anonymity "
    "(structural_or_pretraining_anonymity_proven=False) or unseen runtime/enclave isolation "
    "(unseen_runtime_or_enclave_isolation_proven=False); and "
    "(5) packaging a pending human session fabricates no runtime start/finish/lock events "
    "(runtime_execution_events_fabricated=False, session_started=False, session_completed=False)."
)
ASSESSOR_PROJECTION_EPISTEMIC_LIMITS_NOTE = (
    "Synthetic result-free blinded assessor packet projection only: "
    "artifact bytes and source custody records are replayed against sealed descriptors; "
    "false metadata-exposure flags mean only that explicit allocation metadata is "
    "omitted from the projected packet and never imply that raw artifact content or "
    "cryptographic fingerprints cannot be matched across packets; "
    "bounded lexical metadata checks cannot establish content, structural, or pretraining "
    "anonymity and cannot establish unseen runtime or enclave isolation; "
    "and packaging fabricates no runtime execution events and grants no study execution "
    "authorization."
)

HUMAN_CONVENTION_VERSION = RSLEEP_CONVENTION_VERSION
HUMAN_CONVENTION_STATUS = RSLEEP_CONVENTION_STATUS

HUMAN_PANEL_REFINER_COUNT = 3
HUMAN_DIFFICULTY_TIER_IDS: tuple[int, ...] = (1, 2, 3, 4)
HUMAN_TARGETS_PER_TIER = 12
HUMAN_TOTAL_TARGETS = 48
HUMAN_PRIMARY_TARGETS_PER_REFINER = 16
HUMAN_OVERLAP_TARGETS_PER_TIER = 3
HUMAN_TOTAL_OVERLAP_TARGETS = 12
HUMAN_BLINDED_REPEATS_PER_REFINER = 4
HUMAN_TOTAL_BLINDED_REPEATS = 12
HUMAN_NON_OWNER_OVERLAP_SESSIONS = 24
HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS = 84

HUMAN_SESSION_ROLES: tuple[str, ...] = ("primary", "overlap", "repeat")
HUMAN_PARTICIPATION_KINDS_BY_ROLE: dict[str, str] = {
    "primary": "primary_owner",
    "overlap": "overlap_participant",
    "repeat": "blinded_repeat",
}
_ROLE_ALIASES: dict[str, str] = {
    "primary": "primary",
    "primary_owner": "primary",
    "overlap": "overlap",
    "overlap_participant": "overlap",
    "repeat": "repeat",
    "blinded_repeat": "repeat",
}

HUMAN_ALLOWED_INTERACTIVE_MODEL_BUILDER = "Coot"
HUMAN_ALLOWED_PHENIX_PROGRAMS: tuple[str, ...] = (
    "phenix.xtriage",
    "phenix.ready_set",
    "phenix.refine",
    "phenix.ligandfit",
    "phenix.pdbtools",
)
HUMAN_ALLOWED_TOOLKIT: tuple[str, ...] = (
    HUMAN_ALLOWED_INTERACTIVE_MODEL_BUILDER,
    *HUMAN_ALLOWED_PHENIX_PROGRAMS,
)
HUMAN_MAX_WALL_CLOCK_SECONDS = 7200
HUMAN_MAX_REFINEMENT_CYCLES = 25

HUMAN_SYNTHETIC_ACCOUNTING_CONVENTION = (
    "single_counted_overlap_owner_primary_48_plus_24_plus_12_eq_84"
)
HUMAN_SYNTHETIC_ACCOUNTING_STATUS = (
    "synthetic_accounting_convention_not_separate_user_selected_sample_size"
)

HUMAN_ASCENDING_SOURCE_LIST_CHRONOLOGY_CONVENTION = (
    "ascending_sessions_list_index_v1"
)
HUMAN_SUPPORTED_CHRONOLOGY_CONVENTIONS: tuple[str, ...] = (
    HUMAN_ASCENDING_SOURCE_LIST_CHRONOLOGY_CONVENTION,
)
HUMAN_CHRONOLOGY_CONVENTION_STATUS = (
    "implementation_convention_not_user_selected_randomization_or_washout_rule"
)
HUMAN_AUTHORITY_DIGEST_SERIALIZATION_SCOPE = (
    "canonical_json_sha256_over_parsed_authority_mapping_not_raw_input_bytes"
)

HUMAN_ALLOCATION_EPISTEMIC_LIMITS_NOTE = (
    "Synthetic Stage 3 private human allocation and comparative schedule contract only: "
    "(1) records U13 result-free allocation and schedule invariants on synthetic fixtures "
    "without claiming real human enrollment, allocation approval, or study freeze "
    "(held_out_enrolled=False, frozen_result_free=False, execution_authorized=False, "
    "outcomes_included=False, real_human_enrollment_verified=False); "
    "(2) refiner qualification attestations are bound by source bytes/digests only and "
    "are not independently verified (qualification_claims_independently_verified=False); "
    "(3) the 84-session total (48 primary + 24 additional overlap + 12 repeats) is a "
    "synthetic accounting convention that counts an overlap target's primary owner session "
    "once toward 3-refiner overlap coverage, without imposing equal total refiner workloads, "
    "4 primary targets/tier/refiner, 1 repeat/tier/refiner, mandatory washout intervals, or "
    "track multipliers; "
    "(4) the U13 human toolkit is restricted to Coot plus the 5-program PHENIX 2.0-5936 toolkit "
    "(phenix.xtriage, phenix.ready_set, phenix.refine, phenix.ligandfit, phenix.pdbtools) with "
    "no external database, sequence/structure homolog, or AFDB searches, and computational "
    "outer-loop 8-move/token/checkpoint selector rules are not imported to human Arm 2 sessions "
    "(computational_move_or_token_rules_imported_to_humans=False); "
    "(5) underlying rsleep comparative schedule receipts retain "
    "full_study_allocation_reconciled=False, keep pending human sessions in "
    "all_comparative_lock_barrier_trajectory_ids, and fabricate no runtime execution events; and "
    "(6) public per-session executor and assessor packet projections remain unimplemented in "
    "Task 2322 (public_packets_projected=False, deferred to Task 2323)."
)

_CUSTODY_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_RAW_PDB_ACCESSION_RE = re.compile(r"^[1-9][A-Za-z0-9]{3}\Z")
_FORBIDDEN_BOOL_LIKE_ID_STRINGS: frozenset[str] = frozenset(
    {"true", "false", "null", "none", "yes", "no"}
)
_UNBLINDED_ROLE_TOKEN_RE = re.compile(
    r"(?:^|[_.:-])(primary|primary_owner|owner|overlap|overlap_participant|repeat|blinded_repeat|retest|duplicate|dup)(?:$|[_.:-])",
    re.IGNORECASE,
)
_FORBIDDEN_HUMAN_VERDICT_KEYS: frozenset[str] = frozenset(
    {
        "verified",
        "is_verified",
        "allocation_verified",
        "schedule_verified",
        "valid",
        "is_valid",
        "unlock_authorized",
        "freeze_authorized",
        "enrollment_approved",
        "allocation_approved",
        "hmac_key",
        "synthetic_hmac_key",
        "secret_key",
    }
)
_REQUIRED_PRIVATE_ALLOCATION_FALSE_FLAGS: tuple[str, ...] = (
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
_PACKET_ONLY_FORBIDDEN_TRUE_FLAGS: tuple[str, ...] = (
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
_FORBIDDEN_HUMAN_TRUE_FLAGS: tuple[str, ...] = (
    *_REQUIRED_PRIVATE_ALLOCATION_FALSE_FLAGS,
    *_PACKET_ONLY_FORBIDDEN_TRUE_FLAGS,
)


def _reject_extra_kwargs(extra_kwargs: Mapping[str, Any], *, context: str) -> None:
    if extra_kwargs:
        unexpected = ", ".join(sorted(str(k) for k in extra_kwargs))
        raise ValueError(f"{context} received unexpected keyword argument(s): {unexpected}.")


def _validate_custody_safe_id(
    value: Any,
    *,
    field_name: str,
    forbid_raw_pdb_accession: bool = False,
    forbidden_accessions_upper: set[str] | None = None,
) -> str:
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
            "anonymized custody/human identifiers are required."
        )
    if forbidden_accessions_upper:
        upper_val = checked.upper()
        for acc in sorted(forbidden_accessions_upper):
            if upper_val == acc or re.search(
                rf"(?<![A-Za-z0-9]){re.escape(acc)}(?![A-Za-z0-9])",
                upper_val,
            ):
                raise ValueError(
                    f"{field_name} ({value!r}) exposes forbidden PDB accession {acc!r}."
                )
    return checked


def _validate_opaque_session_or_trajectory_id(
    value: Any,
    *,
    field_name: str,
    refiner_ids: Sequence[str],
    repeat_of_session_id: str | None = None,
    forbidden_accessions_upper: set[str] | None = None,
) -> str:
    checked = _validate_custody_safe_id(
        value,
        field_name=field_name,
        forbid_raw_pdb_accession=True,
        forbidden_accessions_upper=forbidden_accessions_upper,
    )
    if _UNBLINDED_ROLE_TOKEN_RE.search(checked) is not None:
        raise ValueError(
            f"{field_name} ({value!r}) must be opaque and must not embed session role or "
            "repeat labels (primary/overlap/repeat/retest)."
        )
    lower_checked = checked.lower()
    for ref_id in refiner_ids:
        ref_lower = ref_id.lower()
        if lower_checked == ref_lower or re.search(
            rf"(?<![a-z0-9]){re.escape(ref_lower)}(?![a-z0-9])",
            lower_checked,
        ):
            raise ValueError(
                f"{field_name} ({value!r}) must be opaque and must not embed "
                f"refiner_id {ref_id!r}."
            )
    if repeat_of_session_id is not None:
        orig_lower = repeat_of_session_id.lower()
        if lower_checked == orig_lower or re.search(
            rf"(?<![a-z0-9]){re.escape(orig_lower)}(?![a-z0-9])",
            lower_checked,
        ):
            raise ValueError(
                f"{field_name} ({value!r}) for a blinded repeat session must not embed "
                f"its original repeat_of session_id {repeat_of_session_id!r}."
            )
    return checked


def _assert_no_forged_human_claims(obj: Any, *, context: str) -> None:
    if isinstance(obj, Mapping):
        assert_no_forged_status_claims(obj, context=context)
        for k, v in obj.items():
            if isinstance(k, str):
                k_lower = k.lower()
                if k_lower in _FORBIDDEN_HUMAN_VERDICT_KEYS:
                    raise ValueError(
                        f"{context} contains forbidden caller verdict or secret key {k!r}."
                    )
                if k in _FORBIDDEN_HUMAN_TRUE_FLAGS:
                    if not isinstance(v, bool) or v is not False:
                        raise ValueError(
                            f"{context} cannot assert {k}={v!r}; must be False in "
                            "Stage 3 result-free human allocation contracts."
                        )
            _assert_no_forged_human_claims(v, context=f"{context}.{k}")
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            _assert_no_forged_human_claims(item, context=f"{context}[{idx}]")


def _normalize_forbidden_pdb_accessions(
    forbidden_pdb_accessions: Sequence[str] | None,
) -> set[str]:
    out: set[str] = set()
    if forbidden_pdb_accessions is None:
        return out
    if isinstance(forbidden_pdb_accessions, (str, bytes)) or not isinstance(
        forbidden_pdb_accessions, Sequence
    ):
        raise ValueError(
            "forbidden_pdb_accessions must be a sequence of 4-character PDB accessions."
        )
    for raw_acc in forbidden_pdb_accessions:
        out.add(validate_pdb_accession(raw_acc, field_name="forbidden_pdb_accessions item"))
    return out


_REQUIRED_SOURCE_ATTESTATION_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "synthetic_fixture",
        "scope",
        "refiner_id",
        "attestation_id",
        "practicing_macromolecular_crystallographer",
        "crystallographic_refinement_experience_years",
        "deposited_pdb_structures_count",
        "declared_qualified_for_macromolecular_refinement",
    }
)
_ALLOWED_SOURCE_ATTESTATION_KEYS: frozenset[str] = _REQUIRED_SOURCE_ATTESTATION_KEYS | {
    "qualification_claims_independently_verified",
    "real_human_enrollment_verified",
}


def _parse_and_validate_refiner_source_attestation_bytes(
    attestation_bytes: Any,
    *,
    expected_refiner_id: str,
    expected_attestation_id: str,
    forbidden_accessions_upper: set[str],
) -> dict[str, Any]:
    """Parse and validate bounded machine-readable refiner qualification source attestation bytes."""
    ctx = f"refiner_qualifications[{expected_refiner_id}].attestation_bytes"
    parsed = parse_strict_json_bytes(attestation_bytes, field_name=ctx)
    _assert_no_forged_human_claims(parsed, context=ctx)

    unknown_keys = sorted(set(parsed.keys()) - _ALLOWED_SOURCE_ATTESTATION_KEYS)
    if unknown_keys:
        raise ValueError(
            f"{ctx} contains unsupported source attestation field(s): {unknown_keys}."
        )
    missing_keys = sorted(_REQUIRED_SOURCE_ATTESTATION_KEYS - set(parsed.keys()))
    if missing_keys:
        raise ValueError(
            f"{ctx} is missing required U13 source qualification field(s): "
            f"{missing_keys}; missing refiner qualification declarations block study freeze."
        )

    if parsed["schema"] != HUMAN_REFINER_SOURCE_ATTESTATION_SCHEMA:
        raise ValueError(
            f"{ctx}.schema must be {HUMAN_REFINER_SOURCE_ATTESTATION_SCHEMA!r}, "
            f"got {parsed['schema']!r}."
        )
    syn_bool = validate_strict_bool(
        parsed["synthetic_fixture"],
        field_name=f"{ctx}.synthetic_fixture",
    )
    if syn_bool is not True:
        raise ValueError(
            f"{ctx}.synthetic_fixture must be True for Stage 3 synthetic qualification attestations."
        )
    scope_str = validate_non_empty_str(
        parsed["scope"],
        field_name=f"{ctx}.scope",
    )
    if "synthetic" not in scope_str.lower():
        raise ValueError(
            f"{ctx}.scope must explicitly declare synthetic fixture scope, got {scope_str!r}."
        )

    src_refiner_id = _validate_custody_safe_id(
        parsed["refiner_id"],
        field_name=f"{ctx}.refiner_id",
        forbid_raw_pdb_accession=True,
        forbidden_accessions_upper=forbidden_accessions_upper,
    )
    if src_refiner_id != expected_refiner_id:
        raise ValueError(
            f"{ctx}.refiner_id ({src_refiner_id!r}) does not match caller refiner_id "
            f"({expected_refiner_id!r})."
        )
    src_attestation_id = _validate_custody_safe_id(
        parsed["attestation_id"],
        field_name=f"{ctx}.attestation_id",
        forbid_raw_pdb_accession=True,
        forbidden_accessions_upper=forbidden_accessions_upper,
    )
    if src_attestation_id != expected_attestation_id:
        raise ValueError(
            f"{ctx}.attestation_id ({src_attestation_id!r}) does not match caller "
            f"attestation_id ({expected_attestation_id!r})."
        )

    practicing = validate_strict_bool(
        parsed["practicing_macromolecular_crystallographer"],
        field_name=f"{ctx}.practicing_macromolecular_crystallographer",
    )
    if practicing is not True:
        raise ValueError(
            f"Refiner {expected_refiner_id!r} source attestation has "
            "practicing_macromolecular_crystallographer=False; U13 requires a "
            "practicing macromolecular crystallographer."
        )

    raw_years = parsed["crystallographic_refinement_experience_years"]
    validate_finite_number(
        raw_years,
        field_name=f"{ctx}.crystallographic_refinement_experience_years",
        min_value=HUMAN_REFINER_MIN_REFINEMENT_YEARS,
    )
    years_val: int | float = (
        int(raw_years)
        if isinstance(raw_years, int) and not isinstance(raw_years, bool)
        else float(raw_years)
    )

    structures_count = validate_strict_int(
        parsed["deposited_pdb_structures_count"],
        field_name=f"{ctx}.deposited_pdb_structures_count",
        min_value=HUMAN_REFINER_MIN_DEPOSITED_PDB_STRUCTURES,
    )

    qual_asserted = validate_strict_bool(
        parsed["declared_qualified_for_macromolecular_refinement"],
        field_name=f"{ctx}.declared_qualified_for_macromolecular_refinement",
    )
    if qual_asserted is not True:
        raise ValueError(
            f"Refiner {expected_refiner_id!r} source attestation has "
            "declared_qualified_for_macromolecular_refinement=False; "
            "unqualified refiner attestations block study freeze."
        )

    if "qualification_claims_independently_verified" in parsed:
        indep_ver = validate_strict_bool(
            parsed["qualification_claims_independently_verified"],
            field_name=f"{ctx}.qualification_claims_independently_verified",
        )
        if indep_ver is not False:
            raise ValueError(
                f"{ctx}.qualification_claims_independently_verified must be False."
            )
    if "real_human_enrollment_verified" in parsed:
        real_enr = validate_strict_bool(
            parsed["real_human_enrollment_verified"],
            field_name=f"{ctx}.real_human_enrollment_verified",
        )
        if real_enr is not False:
            raise ValueError(f"{ctx}.real_human_enrollment_verified must be False.")

    return {
        "schema": HUMAN_REFINER_SOURCE_ATTESTATION_SCHEMA,
        "synthetic_fixture": True,
        "scope": scope_str,
        "refiner_id": src_refiner_id,
        "attestation_id": src_attestation_id,
        "practicing_macromolecular_crystallographer": True,
        "crystallographic_refinement_experience_years": years_val,
        "deposited_pdb_structures_count": structures_count,
        "declared_qualified_for_macromolecular_refinement": True,
    }


def _validate_and_compare_copied_parsed_source_claims(
    copied_claims: Any,
    *,
    expected_claims: Mapping[str, Any],
    context: str,
) -> None:
    """Validate a caller-supplied parsed_source_claims copy with schema/type-aware comparison."""
    if not isinstance(copied_claims, Mapping):
        raise ValueError(
            f"{context} must be a mapping, got {type(copied_claims).__name__}."
        )
    _assert_no_forged_human_claims(copied_claims, context=context)

    expected_keys = set(expected_claims.keys())
    actual_keys = set(copied_claims.keys())
    if actual_keys != expected_keys:
        missing = sorted(expected_keys - actual_keys)
        extra = sorted(actual_keys - expected_keys)
        raise ValueError(
            f"{context} keys must match source claims schema exactly "
            f"(missing={missing}, extra={extra})."
        )

    for str_key in ("schema", "scope", "refiner_id", "attestation_id"):
        val_str = validate_non_empty_str(
            copied_claims[str_key],
            field_name=f"{context}.{str_key}",
        )
        if val_str != expected_claims[str_key]:
            raise ValueError(
                f"{context}.{str_key} ({val_str!r}) does not match independently parsed "
                f"source attestation ({expected_claims[str_key]!r})."
            )

    for bool_key in (
        "synthetic_fixture",
        "practicing_macromolecular_crystallographer",
        "declared_qualified_for_macromolecular_refinement",
    ):
        val_bool = validate_strict_bool(
            copied_claims[bool_key],
            field_name=f"{context}.{bool_key}",
        )
        if val_bool is not expected_claims[bool_key]:
            raise ValueError(
                f"{context}.{bool_key} ({val_bool!r}) does not match independently parsed "
                f"source attestation ({expected_claims[bool_key]!r})."
            )

    val_years = validate_finite_number(
        copied_claims["crystallographic_refinement_experience_years"],
        field_name=f"{context}.crystallographic_refinement_experience_years",
        min_value=HUMAN_REFINER_MIN_REFINEMENT_YEARS,
    )
    if val_years != float(expected_claims["crystallographic_refinement_experience_years"]):
        raise ValueError(
            f"{context}.crystallographic_refinement_experience_years "
            f"({copied_claims['crystallographic_refinement_experience_years']!r}) "
            "does not match independently parsed source attestation "
            f"({expected_claims['crystallographic_refinement_experience_years']!r})."
        )

    val_structs = validate_strict_int(
        copied_claims["deposited_pdb_structures_count"],
        field_name=f"{context}.deposited_pdb_structures_count",
        min_value=HUMAN_REFINER_MIN_DEPOSITED_PDB_STRUCTURES,
    )
    if val_structs != expected_claims["deposited_pdb_structures_count"]:
        raise ValueError(
            f"{context}.deposited_pdb_structures_count ({val_structs!r}) does not match "
            "independently parsed source attestation "
            f"({expected_claims['deposited_pdb_structures_count']!r})."
        )


def _validate_and_compare_copied_qualification_fields(
    raw_rec: Mapping[str, Any],
    *,
    built: Mapping[str, Any],
    context: str,
) -> None:
    """Validate optional copied fields on a refiner qualification record with strict type checks."""
    if "schema" in raw_rec:
        decl_schema = validate_non_empty_str(
            raw_rec["schema"],
            field_name=f"{context}.schema",
        )
        if decl_schema != built["schema"]:
            raise ValueError(
                f"{context}.schema ({decl_schema!r}) does not match "
                f"expected schema ({built['schema']!r})."
            )
    if "attestation_sha256" in raw_rec:
        decl_att_sha = validate_sha256(
            raw_rec["attestation_sha256"],
            field_name=f"{context}.attestation_sha256",
        )
        if decl_att_sha != built["attestation_sha256"]:
            raise ValueError(
                f"{context}.attestation_sha256 ({decl_att_sha!r}) does not match "
                f"recomputed attestation_sha256 ({built['attestation_sha256']!r})."
            )
    if "attestation_byte_length" in raw_rec:
        decl_len = validate_strict_int(
            raw_rec["attestation_byte_length"],
            field_name=f"{context}.attestation_byte_length",
            min_value=1,
        )
        if decl_len != built["attestation_byte_length"]:
            raise ValueError(
                f"{context}.attestation_byte_length ({decl_len}) does not match "
                f"actual attestation_bytes length ({built['attestation_byte_length']})."
            )
    if "source_attestation_schema" in raw_rec:
        decl_src_schema = validate_non_empty_str(
            raw_rec["source_attestation_schema"],
            field_name=f"{context}.source_attestation_schema",
        )
        if decl_src_schema != built["source_attestation_schema"]:
            raise ValueError(
                f"{context}.source_attestation_schema ({decl_src_schema!r}) does not match "
                f"source-bound qualification record ({built['source_attestation_schema']!r})."
            )
    if "source_attestation_canonical_sha256" in raw_rec:
        decl_src_sha = validate_sha256(
            raw_rec["source_attestation_canonical_sha256"],
            field_name=f"{context}.source_attestation_canonical_sha256",
        )
        if decl_src_sha != built["source_attestation_canonical_sha256"]:
            raise ValueError(
                f"{context}.source_attestation_canonical_sha256 ({decl_src_sha!r}) does not "
                "match source-bound qualification record "
                f"({built['source_attestation_canonical_sha256']!r})."
            )
    if "qualification_evidence_scope" in raw_rec:
        decl_scope = validate_non_empty_str(
            raw_rec["qualification_evidence_scope"],
            field_name=f"{context}.qualification_evidence_scope",
        )
        if decl_scope != built["qualification_evidence_scope"]:
            raise ValueError(
                f"{context}.qualification_evidence_scope ({decl_scope!r}) does not match "
                f"source-bound qualification record ({built['qualification_evidence_scope']!r})."
            )
    if "parsed_source_claims" in raw_rec:
        _validate_and_compare_copied_parsed_source_claims(
            raw_rec["parsed_source_claims"],
            expected_claims=built["parsed_source_claims"],
            context=f"{context}.parsed_source_claims",
        )
    if "practicing_macromolecular_crystallographer" in raw_rec:
        decl_practicing = validate_strict_bool(
            raw_rec["practicing_macromolecular_crystallographer"],
            field_name=f"{context}.practicing_macromolecular_crystallographer",
        )
        if decl_practicing is not built["practicing_macromolecular_crystallographer"]:
            raise ValueError(
                f"{context}.practicing_macromolecular_crystallographer ({decl_practicing!r}) "
                "does not match source-bound qualification record "
                f"({built['practicing_macromolecular_crystallographer']!r})."
            )
    if "crystallographic_refinement_experience_years" in raw_rec:
        decl_years = validate_finite_number(
            raw_rec["crystallographic_refinement_experience_years"],
            field_name=f"{context}.crystallographic_refinement_experience_years",
            min_value=HUMAN_REFINER_MIN_REFINEMENT_YEARS,
        )
        if decl_years != float(built["crystallographic_refinement_experience_years"]):
            raise ValueError(
                f"{context}.crystallographic_refinement_experience_years "
                f"({raw_rec['crystallographic_refinement_experience_years']!r}) "
                "does not match source-bound qualification record "
                f"({built['crystallographic_refinement_experience_years']!r})."
            )
    if "deposited_pdb_structures_count" in raw_rec:
        decl_structs = validate_strict_int(
            raw_rec["deposited_pdb_structures_count"],
            field_name=f"{context}.deposited_pdb_structures_count",
            min_value=HUMAN_REFINER_MIN_DEPOSITED_PDB_STRUCTURES,
        )
        if decl_structs != built["deposited_pdb_structures_count"]:
            raise ValueError(
                f"{context}.deposited_pdb_structures_count ({decl_structs!r}) "
                "does not match source-bound qualification record "
                f"({built['deposited_pdb_structures_count']!r})."
            )
    if "declared_qualified_for_macromolecular_refinement" in raw_rec:
        decl_qualified = validate_strict_bool(
            raw_rec["declared_qualified_for_macromolecular_refinement"],
            field_name=f"{context}.declared_qualified_for_macromolecular_refinement",
        )
        if (
            decl_qualified
            is not built["declared_qualified_for_macromolecular_refinement"]
        ):
            raise ValueError(
                f"{context}.declared_qualified_for_macromolecular_refinement "
                f"({decl_qualified!r}) does not match source-bound qualification record "
                f"({built['declared_qualified_for_macromolecular_refinement']!r})."
            )
    if "computational_move_or_token_rules_imported_to_humans" in raw_rec:
        decl_comp_imported = validate_strict_bool(
            raw_rec["computational_move_or_token_rules_imported_to_humans"],
            field_name=f"{context}.computational_move_or_token_rules_imported_to_humans",
        )
        if decl_comp_imported is not False:
            raise ValueError(
                f"{context}.computational_move_or_token_rules_imported_to_humans must be False."
            )
    if "qualification_record_sha256" in raw_rec:
        decl_rec_sha = validate_sha256(
            raw_rec["qualification_record_sha256"],
            field_name=f"{context}.qualification_record_sha256",
        )
        if decl_rec_sha != built["qualification_record_sha256"]:
            raise ValueError(
                f"{context}.qualification_record_sha256 ({decl_rec_sha!r}) does not match "
                f"source-bound qualification record ({built['qualification_record_sha256']!r})."
            )


def build_human_refiner_qualification_attestation(
    *,
    refiner_id: str,
    attestation_id: str,
    attestation_bytes: bytes,
    practicing_macromolecular_crystallographer: bool | None = None,
    crystallographic_refinement_experience_years: int | float | None = None,
    deposited_pdb_structures_count: int | None = None,
    declared_qualified_for_macromolecular_refinement: bool | None = None,
    parsed_source_claims: Mapping[str, Any] | None = None,
    attestation_byte_length: int | None = None,
    declared_allowed_toolkit: Sequence[str] = HUMAN_ALLOWED_TOOLKIT,
    declared_max_wall_clock_seconds: int = HUMAN_MAX_WALL_CLOCK_SECONDS,
    declared_max_refinement_cycles: int = HUMAN_MAX_REFINEMENT_CYCLES,
    qualification_claims_independently_verified: bool = False,
    real_human_enrollment_verified: bool = False,
    expected_attestation_sha256: str | None = None,
    forbidden_pdb_accessions: Sequence[str] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Build a pinned result-free pseudonymous human refiner qualification attestation record."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_human_refiner_qualification_attestation",
    )
    forbidden_acc = _normalize_forbidden_pdb_accessions(forbidden_pdb_accessions)
    checked_refiner_id = _validate_custody_safe_id(
        refiner_id,
        field_name="refiner_id",
        forbid_raw_pdb_accession=True,
        forbidden_accessions_upper=forbidden_acc,
    )
    if "@" in checked_refiner_id:
        raise ValueError("refiner_id must be a pseudonymous identifier without '@'.")
    checked_attestation_id = _validate_custody_safe_id(
        attestation_id,
        field_name="attestation_id",
        forbid_raw_pdb_accession=True,
        forbidden_accessions_upper=forbidden_acc,
    )

    verified_bool = validate_strict_bool(
        qualification_claims_independently_verified,
        field_name="qualification_claims_independently_verified",
    )
    if verified_bool is not False:
        raise ValueError(
            "qualification_claims_independently_verified must be False; "
            "refiner qualification claims are source-attested only and not independently verified."
        )
    enrolled_bool = validate_strict_bool(
        real_human_enrollment_verified,
        field_name="real_human_enrollment_verified",
    )
    if enrolled_bool is not False:
        raise ValueError(
            "real_human_enrollment_verified must be False in Stage 3 synthetic contracts."
        )

    if isinstance(declared_allowed_toolkit, (str, bytes)) or not isinstance(
        declared_allowed_toolkit, Sequence
    ):
        raise ValueError("declared_allowed_toolkit must be a sequence of tool names.")
    toolkit_tuple = tuple(
        validate_non_empty_str(t, field_name=f"declared_allowed_toolkit[{i}]")
        for i, t in enumerate(declared_allowed_toolkit)
    )
    if toolkit_tuple != HUMAN_ALLOWED_TOOLKIT:
        raise ValueError(
            f"declared_allowed_toolkit for {checked_refiner_id!r} must match U13 toolkit "
            f"{list(HUMAN_ALLOWED_TOOLKIT)}, got {list(toolkit_tuple)}."
        )

    wall_clock = validate_strict_int(
        declared_max_wall_clock_seconds,
        field_name="declared_max_wall_clock_seconds",
        min_value=1,
    )
    if wall_clock != HUMAN_MAX_WALL_CLOCK_SECONDS:
        raise ValueError(
            f"declared_max_wall_clock_seconds must be {HUMAN_MAX_WALL_CLOCK_SECONDS} under U13, "
            f"got {wall_clock}."
        )
    max_cycles = validate_strict_int(
        declared_max_refinement_cycles,
        field_name="declared_max_refinement_cycles",
        min_value=1,
    )
    if max_cycles != HUMAN_MAX_REFINEMENT_CYCLES:
        raise ValueError(
            f"declared_max_refinement_cycles must be {HUMAN_MAX_REFINEMENT_CYCLES} under U13, "
            f"got {max_cycles}."
        )

    attestation_sha = sha256_bytes(
        attestation_bytes,
        field_name=f"refiner_qualifications[{checked_refiner_id}].attestation_bytes",
    )
    verify_optional_expected_sha256(
        attestation_sha,
        expected_attestation_sha256,
        field_name=f"refiner_qualifications[{checked_refiner_id}].attestation_sha256",
    )

    parsed_source = _parse_and_validate_refiner_source_attestation_bytes(
        attestation_bytes,
        expected_refiner_id=checked_refiner_id,
        expected_attestation_id=checked_attestation_id,
        forbidden_accessions_upper=forbidden_acc,
    )

    if practicing_macromolecular_crystallographer is not None:
        caller_practicing = validate_strict_bool(
            practicing_macromolecular_crystallographer,
            field_name="practicing_macromolecular_crystallographer",
        )
        if caller_practicing != parsed_source["practicing_macromolecular_crystallographer"]:
            raise ValueError(
                f"Caller practicing_macromolecular_crystallographer ({caller_practicing!r}) "
                f"contradicts parsed source attestation ({parsed_source['practicing_macromolecular_crystallographer']!r})."
            )
    if crystallographic_refinement_experience_years is not None:
        caller_years = validate_finite_number(
            crystallographic_refinement_experience_years,
            field_name="crystallographic_refinement_experience_years",
        )
        if caller_years != float(
            parsed_source["crystallographic_refinement_experience_years"]
        ):
            raise ValueError(
                "Caller crystallographic_refinement_experience_years "
                f"({crystallographic_refinement_experience_years!r}) does not match "
                "parsed source attestation "
                f"({parsed_source['crystallographic_refinement_experience_years']!r})."
            )
    if deposited_pdb_structures_count is not None:
        caller_structures = validate_strict_int(
            deposited_pdb_structures_count,
            field_name="deposited_pdb_structures_count",
        )
        if caller_structures != parsed_source["deposited_pdb_structures_count"]:
            raise ValueError(
                f"Caller deposited_pdb_structures_count ({caller_structures!r}) does not "
                "match parsed source attestation "
                f"({parsed_source['deposited_pdb_structures_count']!r})."
            )
    if declared_qualified_for_macromolecular_refinement is not None:
        caller_qual = validate_strict_bool(
            declared_qualified_for_macromolecular_refinement,
            field_name="declared_qualified_for_macromolecular_refinement",
        )
        if (
            caller_qual
            != parsed_source["declared_qualified_for_macromolecular_refinement"]
        ):
            raise ValueError(
                "Caller declared_qualified_for_macromolecular_refinement "
                f"({caller_qual!r}) contradicts parsed source attestation "
                f"({parsed_source['declared_qualified_for_macromolecular_refinement']!r}); "
                "missing or unqualified refiner attestations block study freeze."
            )
    if attestation_byte_length is not None:
        caller_byte_len = validate_strict_int(
            attestation_byte_length,
            field_name="attestation_byte_length",
            min_value=1,
        )
        if caller_byte_len != len(attestation_bytes):
            raise ValueError(
                f"Caller attestation_byte_length ({caller_byte_len}) does not match "
                f"actual attestation_bytes length ({len(attestation_bytes)})."
            )
    if parsed_source_claims is not None:
        _validate_and_compare_copied_parsed_source_claims(
            parsed_source_claims,
            expected_claims=parsed_source,
            context="parsed_source_claims",
        )

    source_canonical_sha = canonical_json_sha256(parsed_source)

    record = {
        "schema": HUMAN_REFINER_QUALIFICATION_SCHEMA,
        "refiner_id": checked_refiner_id,
        "attestation_id": checked_attestation_id,
        "attestation_sha256": attestation_sha,
        "attestation_byte_length": len(attestation_bytes),
        "source_attestation_schema": HUMAN_REFINER_SOURCE_ATTESTATION_SCHEMA,
        "source_attestation_canonical_sha256": source_canonical_sha,
        "qualification_evidence_scope": HUMAN_REFINER_QUALIFICATION_EVIDENCE_SCOPE,
        "parsed_source_claims": copy.deepcopy(parsed_source),
        "practicing_macromolecular_crystallographer": parsed_source[
            "practicing_macromolecular_crystallographer"
        ],
        "crystallographic_refinement_experience_years": parsed_source[
            "crystallographic_refinement_experience_years"
        ],
        "deposited_pdb_structures_count": parsed_source[
            "deposited_pdb_structures_count"
        ],
        "declared_qualified_for_macromolecular_refinement": parsed_source[
            "declared_qualified_for_macromolecular_refinement"
        ],
        "declared_allowed_toolkit": list(HUMAN_ALLOWED_TOOLKIT),
        "declared_max_wall_clock_seconds": HUMAN_MAX_WALL_CLOCK_SECONDS,
        "declared_max_refinement_cycles": HUMAN_MAX_REFINEMENT_CYCLES,
        "computational_move_or_token_rules_imported_to_humans": False,
        "qualification_claims_independently_verified": False,
        "real_human_enrollment_verified": False,
    }
    record["qualification_record_sha256"] = canonical_json_sha256(record)
    return record


def _normalize_allowed_restraints_for_human_target(
    allowed_restraints: Sequence[Mapping[str, Any]] | None,
    *,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None,
    context: str,
) -> tuple[list[dict[str, Any]], str, dict[str, bytes]]:
    if allowed_restraint_bytes_by_id is None:
        restraint_bytes_map: dict[str, bytes] = {}
    elif isinstance(allowed_restraint_bytes_by_id, Mapping):
        restraint_bytes_map = {}
        seen_lower: set[str] = set()
        for raw_rid, raw_bytes in allowed_restraint_bytes_by_id.items():
            rid = _validate_custody_safe_id(
                raw_rid,
                field_name=f"{context}.allowed_restraint_bytes_by_id key",
                forbid_raw_pdb_accession=True,
            )
            if rid.lower() in seen_lower:
                raise ValueError(
                    f"{context}.allowed_restraint_bytes_by_id has duplicate/case-aliased "
                    f"restraint_id {rid!r}."
                )
            seen_lower.add(rid.lower())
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
                required_suffix=".cif",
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
                forbid_raw_pdb_accession=True,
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
                required_suffix=".cif",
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
    return normalized_entries, restraints_digest, restraint_bytes_map


def build_human_target_frozen_input_tuple(
    *,
    target_id: str,
    tier: int,
    track_id: str = "clean_null",
    starting_model_bytes: bytes,
    common_analysis_derivative_bytes: bytes,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None = None,
    allowed_restraints: Sequence[Mapping[str, Any]] | None = None,
    starting_model_relpath: str | None = None,
    common_analysis_derivative_relpath: str | None = None,
    expected_starting_model_sha256: str | None = None,
    expected_common_analysis_derivative_sha256: str | None = None,
    expected_allowed_restraints_digest_sha256: str | None = None,
    forbidden_pdb_accessions: Sequence[str] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Bind a synthetic target's starting model, common-analysis derivative MTZ, and sealed restraint CIF bytes."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_human_target_frozen_input_tuple",
    )
    forbidden_acc = _normalize_forbidden_pdb_accessions(forbidden_pdb_accessions)
    checked_target_id = _validate_custody_safe_id(
        target_id,
        field_name="target_id",
        forbid_raw_pdb_accession=True,
        forbidden_accessions_upper=forbidden_acc,
    )
    checked_tier = validate_strict_int(
        tier,
        field_name=f"target[{checked_target_id}].tier",
        min_value=1,
        max_value=4,
    )
    if checked_tier not in HUMAN_DIFFICULTY_TIER_IDS:
        raise ValueError(
            f"target[{checked_target_id}].tier must be in {HUMAN_DIFFICULTY_TIER_IDS}, "
            f"got {checked_tier}."
        )
    checked_track_id = validate_non_empty_str(
        track_id,
        field_name=f"target[{checked_target_id}].track_id",
    )
    if checked_track_id not in RSLEEP_COMPARATIVE_TRACK_IDS:
        raise ValueError(
            f"target[{checked_target_id}].track_id must be in {RSLEEP_COMPARATIVE_TRACK_IDS}, "
            f"got {checked_track_id!r}."
        )

    model_rel = (
        validate_portable_relpath(
            starting_model_relpath,
            field_name=f"target[{checked_target_id}].starting_model_relpath",
        )
        if starting_model_relpath is not None
        else validate_portable_relpath(
            f"models/{checked_target_id}_starting_model.pdb",
            field_name=f"target[{checked_target_id}].starting_model_relpath",
        )
    )
    if not model_rel.lower().endswith((".pdb", ".cif", ".mmcif")):
        raise ValueError(
            f"target[{checked_target_id}].starting_model_relpath ({model_rel!r}) must end with "
            ".pdb, .cif, or .mmcif."
        )
    deriv_rel = (
        validate_portable_relpath(
            common_analysis_derivative_relpath,
            field_name=f"target[{checked_target_id}].common_analysis_derivative_relpath",
            required_suffix=".mtz",
        )
        if common_analysis_derivative_relpath is not None
        else validate_portable_relpath(
            f"derivatives/{checked_target_id}_common_analysis.mtz",
            field_name=f"target[{checked_target_id}].common_analysis_derivative_relpath",
            required_suffix=".mtz",
        )
    )
    if model_rel.lower() == deriv_rel.lower():
        raise ValueError(
            f"target[{checked_target_id}] starting_model_relpath and "
            "common_analysis_derivative_relpath must be distinct."
        )

    model_sha = sha256_bytes(
        starting_model_bytes,
        field_name=f"target[{checked_target_id}].starting_model_bytes",
    )
    verify_optional_expected_sha256(
        model_sha,
        expected_starting_model_sha256,
        field_name=f"target[{checked_target_id}].starting_model_sha256",
    )
    deriv_sha = sha256_bytes(
        common_analysis_derivative_bytes,
        field_name=f"target[{checked_target_id}].common_analysis_derivative_bytes",
    )
    verify_optional_expected_sha256(
        deriv_sha,
        expected_common_analysis_derivative_sha256,
        field_name=f"target[{checked_target_id}].common_analysis_derivative_mtz_sha256",
    )
    if model_sha == deriv_sha:
        raise ValueError(
            f"target[{checked_target_id}] starting_model_bytes and "
            "common_analysis_derivative_bytes cannot be identical."
        )

    norm_restraints, restraints_digest, _ = _normalize_allowed_restraints_for_human_target(
        allowed_restraints,
        allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
        context=f"target[{checked_target_id}]",
    )
    verify_optional_expected_sha256(
        restraints_digest,
        expected_allowed_restraints_digest_sha256,
        field_name=f"target[{checked_target_id}].allowed_restraints_digest_sha256",
    )

    restraint_shas = {r["sha256"] for r in norm_restraints}
    if model_sha in restraint_shas or deriv_sha in restraint_shas:
        raise ValueError(
            f"target[{checked_target_id}] restraint CIF bytes cannot duplicate "
            "starting_model_bytes or common_analysis_derivative_bytes."
        )
    restraint_rels_lower = {r["relpath"].lower() for r in norm_restraints}
    if model_rel.lower() in restraint_rels_lower or deriv_rel.lower() in restraint_rels_lower:
        raise ValueError(
            f"target[{checked_target_id}] restraint CIF relpath collides with model or derivative relpath."
        )

    descriptor = {
        "schema": HUMAN_TARGET_FROZEN_INPUT_TUPLE_SCHEMA,
        "target_id": checked_target_id,
        "tier": checked_tier,
        "track_id": checked_track_id,
        "starting_model_relpath": model_rel,
        "starting_model_sha256": model_sha,
        "starting_model_byte_length": len(starting_model_bytes),
        "common_analysis_derivative_relpath": deriv_rel,
        "common_analysis_derivative_mtz_sha256": deriv_sha,
        "common_analysis_derivative_mtz_byte_length": len(
            common_analysis_derivative_bytes
        ),
        "allowed_restraints": norm_restraints,
        "allowed_restraints_digest_sha256": restraints_digest,
    }
    descriptor["frozen_input_bundle_sha256"] = canonical_json_sha256(descriptor)
    return descriptor


def build_target_comparative_schedule_from_human_allocation(
    *,
    schedule_id: str,
    target_id: str,
    track_id: str,
    allocated_human_sessions: Sequence[Mapping[str, Any]],
    computational_trajectory_ids_by_arm: Mapping[str, str] | None = None,
    human_scheduled_disposition: str = "pending_human_session",
    synthetic_fixture: bool = True,
    forbidden_pdb_accessions: Sequence[str] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Construct and verify a deterministic 6-field per-target comparative schedule receipt.

    Includes all 5 computational comparative arms (``1a``, ``1b``, ``3a_derivative``,
    ``3b-refine-only``, ``3b-plus-readyset``) as ``scheduled_active`` plus all allocated
    Arm 2 human sessions for ``target_id`` (default ``pending_human_session``).
    Pending staged human sessions remain in ``all_comparative_lock_barrier_trajectory_ids``
    while computational arms may proceed in staged execution mode.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_target_comparative_schedule_from_human_allocation",
    )
    forbidden_acc = _normalize_forbidden_pdb_accessions(forbidden_pdb_accessions)
    checked_schedule_id = _validate_custody_safe_id(
        schedule_id,
        field_name="schedule_id",
        forbid_raw_pdb_accession=True,
        forbidden_accessions_upper=forbidden_acc,
    )
    checked_target_id = _validate_custody_safe_id(
        target_id,
        field_name="target_id",
        forbid_raw_pdb_accession=True,
        forbidden_accessions_upper=forbidden_acc,
    )
    checked_track_id = validate_non_empty_str(track_id, field_name="track_id")
    if checked_track_id not in RSLEEP_COMPARATIVE_TRACK_IDS:
        raise ValueError(
            f"track_id must be in {RSLEEP_COMPARATIVE_TRACK_IDS}, got {checked_track_id!r}."
        )
    checked_human_disp = validate_non_empty_str(
        human_scheduled_disposition,
        field_name="human_scheduled_disposition",
    )
    if checked_human_disp not in RSLEEP_SCHEDULE_DISPOSITIONS:
        raise ValueError(
            f"human_scheduled_disposition must be in {RSLEEP_SCHEDULE_DISPOSITIONS}, "
            f"got {checked_human_disp!r}."
        )
    if (
        isinstance(allocated_human_sessions, (str, bytes, Mapping))
        or not isinstance(allocated_human_sessions, Sequence)
        or len(allocated_human_sessions) == 0
    ):
        raise ValueError(
            f"allocated_human_sessions for target {checked_target_id!r} must be a non-empty sequence."
        )

    comp_traj_map: dict[str, str] = {}
    if computational_trajectory_ids_by_arm is not None:
        if not isinstance(computational_trajectory_ids_by_arm, Mapping):
            raise ValueError("computational_trajectory_ids_by_arm must be a mapping.")
        expected_arms = set(RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS)
        if set(computational_trajectory_ids_by_arm.keys()) != expected_arms:
            raise ValueError(
                f"computational_trajectory_ids_by_arm keys must be {sorted(expected_arms)}, "
                f"got {sorted(computational_trajectory_ids_by_arm.keys())}."
            )
        for arm_id in RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS:
            comp_traj_map[arm_id] = _validate_custody_safe_id(
                computational_trajectory_ids_by_arm[arm_id],
                field_name=f"computational_trajectory_ids_by_arm[{arm_id}]",
                forbid_raw_pdb_accession=True,
                forbidden_accessions_upper=forbidden_acc,
            )
    else:
        for arm_id in RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS:
            comp_traj_map[arm_id] = f"traj_{checked_target_id}_arm_{arm_id}"

    entries: list[dict[str, Any]] = []
    for arm_id in RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS:
        entries.append(
            {
                "trajectory_id": comp_traj_map[arm_id],
                "target_id": checked_target_id,
                "arm_id": arm_id,
                "track_id": checked_track_id,
                "session_id": None,
                "scheduled_disposition": "scheduled_active",
            }
        )

    for idx, sess in enumerate(allocated_human_sessions):
        s_ctx = f"allocated_human_sessions[{idx}]"
        if not isinstance(sess, Mapping):
            raise ValueError(f"{s_ctx} must be a mapping.")
        s_target = _validate_custody_safe_id(
            sess.get("target_id"),
            field_name=f"{s_ctx}.target_id",
            forbid_raw_pdb_accession=True,
            forbidden_accessions_upper=forbidden_acc,
        )
        if s_target != checked_target_id:
            raise ValueError(
                f"{s_ctx}.target_id ({s_target!r}) does not match schedule target_id "
                f"({checked_target_id!r})."
            )
        s_id = _validate_custody_safe_id(
            sess.get("session_id"),
            field_name=f"{s_ctx}.session_id",
            forbid_raw_pdb_accession=True,
            forbidden_accessions_upper=forbidden_acc,
        )
        raw_traj = sess.get("trajectory_id")
        t_id = (
            _validate_custody_safe_id(
                raw_traj,
                field_name=f"{s_ctx}.trajectory_id",
                forbid_raw_pdb_accession=True,
                forbidden_accessions_upper=forbidden_acc,
            )
            if raw_traj is not None
            else f"traj_{checked_target_id}_arm2_{s_id}"
        )
        entries.append(
            {
                "trajectory_id": t_id,
                "target_id": checked_target_id,
                "arm_id": RSLEEP_COMPARATIVE_HUMAN_ARM_IDS[0],
                "track_id": checked_track_id,
                "session_id": s_id,
                "scheduled_disposition": checked_human_disp,
            }
        )

    frozen = freeze_rsleep_comparative_schedule(
        schedule_id=checked_schedule_id,
        target_id=checked_target_id,
        entries=entries,
        synthetic_fixture=synthetic_fixture,
    )
    return verify_rsleep_comparative_schedule(
        frozen,
        expected_target_id=checked_target_id,
        expected_schedule_sha256=frozen["schedule_sha256"],
    )


def _normalize_refiner_qualifications(
    refiner_qualifications: Sequence[Mapping[str, Any]] | Mapping[str, Mapping[str, Any]],
    *,
    forbidden_accessions_upper: set[str],
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    items: list[Mapping[str, Any]] = []
    if isinstance(refiner_qualifications, Mapping):
        for ref_key, rec in refiner_qualifications.items():
            if not isinstance(rec, Mapping):
                raise ValueError(
                    f"refiner_qualifications[{ref_key!r}] must be a mapping."
                )
            merged = dict(rec)
            if "refiner_id" in merged and merged["refiner_id"] != ref_key:
                raise ValueError(
                    f"refiner_qualifications key {ref_key!r} does not match inner "
                    f"refiner_id {merged['refiner_id']!r}."
                )
            merged.setdefault("refiner_id", ref_key)
            items.append(merged)
    elif isinstance(refiner_qualifications, Sequence) and not isinstance(
        refiner_qualifications, (str, bytes)
    ):
        for idx, rec in enumerate(refiner_qualifications):
            if not isinstance(rec, Mapping):
                raise ValueError(f"refiner_qualifications[{idx}] must be a mapping.")
            items.append(rec)
    else:
        raise ValueError(
            "refiner_qualifications must be a sequence or mapping of qualification records."
        )

    if len(items) != HUMAN_PANEL_REFINER_COUNT:
        raise ValueError(
            f"U13 requires exactly {HUMAN_PANEL_REFINER_COUNT} qualified human refiners, "
            f"got {len(items)}."
        )

    by_refiner: dict[str, dict[str, Any]] = {}
    seen_lower: set[str] = set()
    seen_attestation_ids_lower: set[str] = set()
    allowed_keys = {
        "schema",
        "refiner_id",
        "attestation_id",
        "attestation_bytes",
        "attestation_sha256",
        "attestation_byte_length",
        "source_attestation_schema",
        "source_attestation_canonical_sha256",
        "qualification_evidence_scope",
        "parsed_source_claims",
        "practicing_macromolecular_crystallographer",
        "crystallographic_refinement_experience_years",
        "deposited_pdb_structures_count",
        "declared_qualified_for_macromolecular_refinement",
        "declared_allowed_toolkit",
        "declared_max_wall_clock_seconds",
        "declared_max_refinement_cycles",
        "computational_move_or_token_rules_imported_to_humans",
        "qualification_claims_independently_verified",
        "real_human_enrollment_verified",
        "qualification_record_sha256",
    }

    for idx, raw_rec in enumerate(items):
        ctx = f"refiner_qualifications[{idx}]"
        _assert_no_forged_human_claims(raw_rec, context=ctx)
        unknown_keys = sorted(set(raw_rec.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f"{ctx} contains unsupported keys: {unknown_keys}.")
        if "attestation_bytes" not in raw_rec:
            raise ValueError(
                f"{ctx} must provide raw attestation_bytes to bind source qualification attestation."
            )
        built = build_human_refiner_qualification_attestation(
            refiner_id=raw_rec.get("refiner_id"),  # type: ignore[arg-type]
            attestation_id=raw_rec.get("attestation_id"),  # type: ignore[arg-type]
            attestation_bytes=raw_rec.get("attestation_bytes"),  # type: ignore[arg-type]
            practicing_macromolecular_crystallographer=raw_rec.get(
                "practicing_macromolecular_crystallographer"
            ),
            crystallographic_refinement_experience_years=raw_rec.get(
                "crystallographic_refinement_experience_years"
            ),
            deposited_pdb_structures_count=raw_rec.get(
                "deposited_pdb_structures_count"
            ),
            declared_qualified_for_macromolecular_refinement=raw_rec.get(
                "declared_qualified_for_macromolecular_refinement"
            ),
            declared_allowed_toolkit=raw_rec.get(
                "declared_allowed_toolkit", HUMAN_ALLOWED_TOOLKIT
            ),
            declared_max_wall_clock_seconds=raw_rec.get(
                "declared_max_wall_clock_seconds", HUMAN_MAX_WALL_CLOCK_SECONDS
            ),
            declared_max_refinement_cycles=raw_rec.get(
                "declared_max_refinement_cycles", HUMAN_MAX_REFINEMENT_CYCLES
            ),
            qualification_claims_independently_verified=raw_rec.get(
                "qualification_claims_independently_verified", False
            ),
            real_human_enrollment_verified=raw_rec.get(
                "real_human_enrollment_verified", False
            ),
            expected_attestation_sha256=raw_rec.get("attestation_sha256"),
            forbidden_pdb_accessions=tuple(sorted(forbidden_accessions_upper)),
        )
        _validate_and_compare_copied_qualification_fields(
            raw_rec,
            built=built,
            context=ctx,
        )

        rid = built["refiner_id"]
        if rid in by_refiner or rid.lower() in seen_lower:
            raise ValueError(f"Duplicate or case-aliased refiner_id {rid!r}.")
        seen_lower.add(rid.lower())
        att_id_lower = built["attestation_id"].lower()
        if att_id_lower in seen_attestation_ids_lower:
            raise ValueError(
                f"Duplicate or case-aliased attestation_id {built['attestation_id']!r}."
            )
        seen_attestation_ids_lower.add(att_id_lower)
        by_refiner[rid] = built

    sorted_records = [by_refiner[rid] for rid in sorted(by_refiner)]
    return by_refiner, sorted_records


_ALLOWED_FROZEN_INPUT_BUNDLE_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "target_id",
        "tier",
        "track_id",
        "starting_model_bytes",
        "starting_model_relpath",
        "starting_model_sha256",
        "starting_model_byte_length",
        "common_analysis_derivative_bytes",
        "common_analysis_derivative_relpath",
        "common_analysis_derivative_mtz_sha256",
        "common_analysis_derivative_mtz_byte_length",
        "allowed_restraint_bytes_by_id",
        "allowed_restraints",
        "allowed_restraints_digest_sha256",
        "frozen_input_bundle_sha256",
    }
)


def _normalize_and_validate_frozen_input_bundle_mapping(
    raw_in: Any,
    *,
    expected_target_id: str,
    expected_tier: int,
    expected_track_id: str,
    default_starting_model_relpath: str | None = None,
    default_common_analysis_derivative_relpath: str | None = None,
    default_allowed_restraints: Sequence[Mapping[str, Any]] | None = None,
    forbidden_accessions_upper: set[str],
    context: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate a target or per-session frozen input bundle mapping against authoritative metadata and actual bytes."""
    if not isinstance(raw_in, Mapping):
        raise ValueError(f"{context} must be a mapping.")
    _assert_no_forged_human_claims(raw_in, context=context)

    unknown_keys = sorted(set(raw_in.keys()) - _ALLOWED_FROZEN_INPUT_BUNDLE_KEYS)
    if unknown_keys:
        raise ValueError(f"{context} contains unsupported keys: {unknown_keys}.")

    if "schema" in raw_in:
        decl_schema = validate_non_empty_str(
            raw_in["schema"],
            field_name=f"{context}.schema",
        )
        if decl_schema != HUMAN_TARGET_FROZEN_INPUT_TUPLE_SCHEMA:
            raise ValueError(
                f"{context}.schema ({decl_schema!r}) must be "
                f"{HUMAN_TARGET_FROZEN_INPUT_TUPLE_SCHEMA!r}."
            )

    if "target_id" in raw_in:
        decl_tid = _validate_custody_safe_id(
            raw_in["target_id"],
            field_name=f"{context}.target_id",
            forbid_raw_pdb_accession=True,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        if decl_tid != expected_target_id:
            raise ValueError(
                f"{context}.target_id ({decl_tid!r}) does not match authoritative "
                f"target_id ({expected_target_id!r})."
            )

    if "tier" in raw_in:
        decl_tier = validate_strict_int(
            raw_in["tier"],
            field_name=f"{context}.tier",
            min_value=1,
            max_value=4,
        )
        if decl_tier != expected_tier:
            raise ValueError(
                f"{context}.tier ({decl_tier!r}) does not match authoritative tier "
                f"({expected_tier!r})."
            )

    if "track_id" in raw_in:
        decl_track = validate_non_empty_str(
            raw_in["track_id"],
            field_name=f"{context}.track_id",
        )
        if decl_track not in RSLEEP_COMPARATIVE_TRACK_IDS:
            raise ValueError(
                f"{context}.track_id must be in {RSLEEP_COMPARATIVE_TRACK_IDS}, "
                f"got {decl_track!r}."
            )
        if decl_track != expected_track_id:
            raise ValueError(
                f"{context}.track_id ({decl_track!r}) does not match authoritative "
                f"track_id ({expected_track_id!r})."
            )

    if (
        "starting_model_bytes" not in raw_in
        or "common_analysis_derivative_bytes" not in raw_in
    ):
        raise ValueError(
            f"{context} must supply both starting_model_bytes and "
            "common_analysis_derivative_bytes."
        )

    expected_model_sha: str | None = None
    if "starting_model_sha256" in raw_in:
        expected_model_sha = validate_sha256(
            raw_in["starting_model_sha256"],
            field_name=f"{context}.starting_model_sha256",
        )
    expected_deriv_sha: str | None = None
    if "common_analysis_derivative_mtz_sha256" in raw_in:
        expected_deriv_sha = validate_sha256(
            raw_in["common_analysis_derivative_mtz_sha256"],
            field_name=f"{context}.common_analysis_derivative_mtz_sha256",
        )
    expected_restraints_sha: str | None = None
    if "allowed_restraints_digest_sha256" in raw_in:
        expected_restraints_sha = validate_sha256(
            raw_in["allowed_restraints_digest_sha256"],
            field_name=f"{context}.allowed_restraints_digest_sha256",
        )

    resolved_model_relpath = (
        raw_in["starting_model_relpath"]
        if "starting_model_relpath" in raw_in
        and raw_in["starting_model_relpath"] is not None
        else default_starting_model_relpath
    )
    resolved_deriv_relpath = (
        raw_in["common_analysis_derivative_relpath"]
        if "common_analysis_derivative_relpath" in raw_in
        and raw_in["common_analysis_derivative_relpath"] is not None
        else default_common_analysis_derivative_relpath
    )
    resolved_allowed_restraints = (
        raw_in["allowed_restraints"]
        if "allowed_restraints" in raw_in and raw_in["allowed_restraints"] is not None
        else default_allowed_restraints
    )

    desc = build_human_target_frozen_input_tuple(
        target_id=expected_target_id,
        tier=expected_tier,
        track_id=expected_track_id,
        starting_model_bytes=raw_in["starting_model_bytes"],
        common_analysis_derivative_bytes=raw_in["common_analysis_derivative_bytes"],
        allowed_restraint_bytes_by_id=raw_in.get("allowed_restraint_bytes_by_id"),
        allowed_restraints=resolved_allowed_restraints,
        starting_model_relpath=resolved_model_relpath,
        common_analysis_derivative_relpath=resolved_deriv_relpath,
        expected_starting_model_sha256=expected_model_sha,
        expected_common_analysis_derivative_sha256=expected_deriv_sha,
        expected_allowed_restraints_digest_sha256=expected_restraints_sha,
        forbidden_pdb_accessions=tuple(sorted(forbidden_accessions_upper)),
    )

    if "starting_model_byte_length" in raw_in:
        decl_model_len = validate_strict_int(
            raw_in["starting_model_byte_length"],
            field_name=f"{context}.starting_model_byte_length",
            min_value=1,
        )
        if decl_model_len != desc["starting_model_byte_length"]:
            raise ValueError(f"{context}.starting_model_byte_length mismatch.")

    if "common_analysis_derivative_mtz_byte_length" in raw_in:
        decl_deriv_len = validate_strict_int(
            raw_in["common_analysis_derivative_mtz_byte_length"],
            field_name=f"{context}.common_analysis_derivative_mtz_byte_length",
            min_value=1,
        )
        if decl_deriv_len != desc["common_analysis_derivative_mtz_byte_length"]:
            raise ValueError(
                f"{context}.common_analysis_derivative_mtz_byte_length mismatch."
            )

    if "frozen_input_bundle_sha256" in raw_in:
        decl_bundle_sha = validate_sha256(
            raw_in["frozen_input_bundle_sha256"],
            field_name=f"{context}.frozen_input_bundle_sha256",
        )
        if decl_bundle_sha != desc["frozen_input_bundle_sha256"]:
            raise ValueError(f"{context}.frozen_input_bundle_sha256 mismatch.")

    restraint_map = (
        {
            k: bytes(v)
            for k, v in raw_in["allowed_restraint_bytes_by_id"].items()
        }
        if raw_in.get("allowed_restraint_bytes_by_id") is not None
        else {}
    )
    raw_bytes_bundle = {
        "starting_model_bytes": bytes(raw_in["starting_model_bytes"]),
        "common_analysis_derivative_bytes": bytes(
            raw_in["common_analysis_derivative_bytes"]
        ),
        "allowed_restraint_bytes_by_id": restraint_map,
    }
    return desc, raw_bytes_bundle


def _normalize_target_inputs_by_id(
    target_inputs_by_id: Mapping[str, Mapping[str, Any]],
    *,
    authority_targets_by_id: Mapping[str, Mapping[str, Any]],
    default_track_id: str,
    forbidden_accessions_upper: set[str],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    if not isinstance(target_inputs_by_id, Mapping):
        raise ValueError("target_inputs_by_id must be a mapping of target_id -> input bundle.")

    if set(target_inputs_by_id.keys()) != set(authority_targets_by_id.keys()):
        missing = sorted(set(authority_targets_by_id.keys()) - set(target_inputs_by_id.keys()))
        extra = sorted(set(target_inputs_by_id.keys()) - set(authority_targets_by_id.keys()))
        raise ValueError(
            f"target_inputs_by_id keys must match the 48 authority targets exactly "
            f"(missing={missing}, extra={extra})."
        )

    descriptors_by_id: dict[str, dict[str, Any]] = {}
    raw_bytes_by_id: dict[str, dict[str, Any]] = {}

    for target_id in sorted(authority_targets_by_id):
        auth_t = authority_targets_by_id[target_id]
        raw_in = target_inputs_by_id[target_id]
        ctx = f"target_inputs_by_id[{target_id}]"
        expected_track = auth_t.get("track_id", default_track_id)
        desc, raw_bytes_bundle = _normalize_and_validate_frozen_input_bundle_mapping(
            raw_in,
            expected_target_id=target_id,
            expected_tier=auth_t["tier"],
            expected_track_id=expected_track,
            forbidden_accessions_upper=forbidden_accessions_upper,
            context=ctx,
        )
        descriptors_by_id[target_id] = desc
        raw_bytes_by_id[target_id] = raw_bytes_bundle

    return descriptors_by_id, raw_bytes_by_id


def _parse_and_validate_independent_authority(
    independent_authority: bytes | Mapping[str, Any],
    *,
    verified_refiner_ids: Sequence[str],
    default_track_id: str,
    forbidden_accessions_upper: set[str],
) -> dict[str, Any]:
    if isinstance(independent_authority, bytes):
        auth_doc: dict[str, Any] = parse_strict_json_bytes(
            independent_authority,
            field_name="independent_authority",
        )
    elif isinstance(independent_authority, Mapping):
        auth_doc = copy.deepcopy(dict(independent_authority))
    else:
        raise ValueError(
            "independent_authority must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(independent_authority).__name__}."
        )

    _assert_no_forged_human_claims(auth_doc, context="independent_authority")

    if auth_doc.get("schema") == HUMAN_ALLOCATION_CONTRACT_SCHEMA or (
        "human_allocation_contract_sha256" in auth_doc
        or "schedules_by_target_id" in auth_doc
    ):
        raise ValueError(
            "independent_authority must be an independently sourced allocation/chronology "
            "authority, not the output contract receipt under test."
        )

    allowed_auth_keys = {
        "scope",
        "chronology_convention",
        "ordering_convention",
        "chronology_note",
        "targets",
        "overlap_target_ids",
        "sessions",
        "expected_total_sessions",
        "expected_sessions_per_refiner",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "selected_identifier",
    }
    unknown_auth_keys = sorted(set(auth_doc.keys()) - allowed_auth_keys)
    if unknown_auth_keys:
        raise ValueError(
            f"independent_authority contains unsupported keys: {unknown_auth_keys}."
        )

    scope_str = validate_non_empty_str(
        auth_doc.get("scope"),
        field_name="independent_authority.scope",
    )
    raw_conv = auth_doc.get(
        "chronology_convention", auth_doc.get("ordering_convention")
    )
    chronology_convention = validate_non_empty_str(
        raw_conv,
        field_name="independent_authority.chronology_convention",
    )
    if (
        "chronology_convention" in auth_doc
        and "ordering_convention" in auth_doc
        and auth_doc["chronology_convention"] != auth_doc["ordering_convention"]
    ):
        raise ValueError(
            "independent_authority.chronology_convention and ordering_convention disagree."
        )
    if chronology_convention not in HUMAN_SUPPORTED_CHRONOLOGY_CONVENTIONS:
        raise ValueError(
            "Unsupported independent_authority.chronology_convention "
            f"{chronology_convention!r}; only explicit operational convention(s) "
            f"{list(HUMAN_SUPPORTED_CHRONOLOGY_CONVENTIONS)} are supported "
            "(descriptive prose must use optional chronology_note)."
        )
    chronology_note: str | None = None
    if "chronology_note" in auth_doc:
        chronology_note = validate_non_empty_str(
            auth_doc["chronology_note"],
            field_name="independent_authority.chronology_note",
        )

    raw_targets = auth_doc.get("targets")
    if isinstance(raw_targets, (str, bytes, Mapping)) or not isinstance(
        raw_targets, Sequence
    ):
        raise ValueError("independent_authority.targets must be a sequence of mappings.")
    if len(raw_targets) != HUMAN_TOTAL_TARGETS:
        raise ValueError(
            f"U13 requires exactly {HUMAN_TOTAL_TARGETS} targets across 4 difficulty tiers, "
            f"got {len(raw_targets)}."
        )

    refiner_set = set(verified_refiner_ids)
    targets_by_id: dict[str, dict[str, Any]] = {}
    targets_list: list[dict[str, Any]] = []
    seen_target_lower: set[str] = set()
    tier_target_counts: dict[int, int] = {t: 0 for t in HUMAN_DIFFICULTY_TIER_IDS}
    primary_owner_target_counts: dict[str, int] = {r: 0 for r in verified_refiner_ids}

    allowed_target_keys = {"target_id", "tier", "primary_refiner_id", "track_id"}
    for idx, raw_t in enumerate(raw_targets):
        t_ctx = f"independent_authority.targets[{idx}]"
        if not isinstance(raw_t, Mapping):
            raise ValueError(f"{t_ctx} must be a mapping.")
        extra_t_keys = sorted(set(raw_t.keys()) - allowed_target_keys)
        if extra_t_keys:
            raise ValueError(f"{t_ctx} contains unsupported keys: {extra_t_keys}.")
        tid = _validate_custody_safe_id(
            raw_t.get("target_id"),
            field_name=f"{t_ctx}.target_id",
            forbid_raw_pdb_accession=True,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        if tid in targets_by_id or tid.lower() in seen_target_lower:
            raise ValueError(f"{t_ctx}.target_id {tid!r} is duplicated or case-aliased.")
        seen_target_lower.add(tid.lower())

        tier_val = validate_strict_int(
            raw_t.get("tier"),
            field_name=f"{t_ctx}.tier",
            min_value=1,
            max_value=4,
        )
        if tier_val not in HUMAN_DIFFICULTY_TIER_IDS:
            raise ValueError(
                f"{t_ctx}.tier must be in {HUMAN_DIFFICULTY_TIER_IDS}, got {tier_val}."
            )
        tier_target_counts[tier_val] += 1

        prim_ref = _validate_custody_safe_id(
            raw_t.get("primary_refiner_id"),
            field_name=f"{t_ctx}.primary_refiner_id",
            forbid_raw_pdb_accession=True,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        if prim_ref not in refiner_set:
            raise ValueError(
                f"{t_ctx}.primary_refiner_id {prim_ref!r} is not in verified refiner panel "
                f"{sorted(refiner_set)}."
            )
        primary_owner_target_counts[prim_ref] += 1

        t_track = validate_non_empty_str(
            raw_t.get("track_id", default_track_id),
            field_name=f"{t_ctx}.track_id",
        )
        if t_track not in RSLEEP_COMPARATIVE_TRACK_IDS:
            raise ValueError(
                f"{t_ctx}.track_id must be in {RSLEEP_COMPARATIVE_TRACK_IDS}, got {t_track!r}."
            )
        norm_t = {
            "target_id": tid,
            "tier": tier_val,
            "primary_refiner_id": prim_ref,
            "track_id": t_track,
        }
        targets_by_id[tid] = norm_t
        targets_list.append(norm_t)

    for tier_id in HUMAN_DIFFICULTY_TIER_IDS:
        if tier_target_counts[tier_id] != HUMAN_TARGETS_PER_TIER:
            raise ValueError(
                f"U13 requires {HUMAN_TARGETS_PER_TIER} targets in tier {tier_id}, "
                f"got {tier_target_counts[tier_id]}."
            )
    for ref_id in sorted(refiner_set):
        if primary_owner_target_counts[ref_id] != HUMAN_PRIMARY_TARGETS_PER_REFINER:
            raise ValueError(
                f"U13 requires {HUMAN_PRIMARY_TARGETS_PER_REFINER} disjoint primary "
                f"ownership targets for refiner {ref_id!r}, got "
                f"{primary_owner_target_counts[ref_id]}."
            )

    raw_overlaps = auth_doc.get("overlap_target_ids")
    if isinstance(raw_overlaps, (str, bytes, Mapping)) or not isinstance(
        raw_overlaps, Sequence
    ):
        raise ValueError(
            "independent_authority.overlap_target_ids must be a sequence of target IDs."
        )
    if len(raw_overlaps) != HUMAN_TOTAL_OVERLAP_TARGETS:
        raise ValueError(
            f"U13 requires {HUMAN_TOTAL_OVERLAP_TARGETS} overlap targets (3 per tier), "
            f"got {len(raw_overlaps)}."
        )
    overlap_target_ids: list[str] = []
    seen_overlaps: set[str] = set()
    overlap_counts_by_tier: dict[int, int] = {t: 0 for t in HUMAN_DIFFICULTY_TIER_IDS}
    for idx, raw_ov in enumerate(raw_overlaps):
        ov_tid = _validate_custody_safe_id(
            raw_ov,
            field_name=f"independent_authority.overlap_target_ids[{idx}]",
            forbid_raw_pdb_accession=True,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        if ov_tid not in targets_by_id:
            raise ValueError(
                f"overlap_target_ids[{idx}] ({ov_tid!r}) is not one of the 48 targets."
            )
        if ov_tid in seen_overlaps:
            raise ValueError(f"overlap_target_ids contains duplicate target_id {ov_tid!r}.")
        seen_overlaps.add(ov_tid)
        overlap_target_ids.append(ov_tid)
        overlap_counts_by_tier[targets_by_id[ov_tid]["tier"]] += 1

    for tier_id in HUMAN_DIFFICULTY_TIER_IDS:
        if overlap_counts_by_tier[tier_id] != HUMAN_OVERLAP_TARGETS_PER_TIER:
            raise ValueError(
                f"U13 requires exactly {HUMAN_OVERLAP_TARGETS_PER_TIER} overlap targets "
                f"in tier {tier_id}, got {overlap_counts_by_tier[tier_id]}."
            )

    if "expected_total_sessions" in auth_doc:
        exp_total = validate_strict_int(
            auth_doc["expected_total_sessions"],
            field_name="independent_authority.expected_total_sessions",
        )
        if exp_total != HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS:
            raise ValueError(
                "independent_authority.expected_total_sessions must be "
                f"{HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS}, got {exp_total}."
            )

    raw_exp_per_ref = auth_doc.get("expected_sessions_per_refiner")
    if not isinstance(raw_exp_per_ref, Mapping):
        raise ValueError(
            "independent_authority.expected_sessions_per_refiner must be a mapping "
            "for the 3 refiners."
        )
    if set(raw_exp_per_ref.keys()) != refiner_set:
        raise ValueError(
            f"expected_sessions_per_refiner keys must be {sorted(refiner_set)}, "
            f"got {sorted(raw_exp_per_ref.keys())}."
        )
    expected_sessions_per_refiner: dict[str, int] = {}
    for ref_id in sorted(refiner_set):
        cnt = validate_strict_int(
            raw_exp_per_ref[ref_id],
            field_name=f"independent_authority.expected_sessions_per_refiner[{ref_id}]",
            min_value=HUMAN_PRIMARY_TARGETS_PER_REFINER + HUMAN_BLINDED_REPEATS_PER_REFINER,
        )
        expected_sessions_per_refiner[ref_id] = cnt
    if sum(expected_sessions_per_refiner.values()) != HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS:
        raise ValueError(
            "expected_sessions_per_refiner values must sum to "
            f"{HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS}, got "
            f"{sum(expected_sessions_per_refiner.values())}."
        )

    raw_sessions = auth_doc.get("sessions")
    if isinstance(raw_sessions, (str, bytes, Mapping)) or not isinstance(
        raw_sessions, Sequence
    ):
        raise ValueError("independent_authority.sessions must be a sequence of mappings.")
    if len(raw_sessions) != HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS:
        raise ValueError(
            f"independent_authority.sessions must have exactly "
            f"{HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS} sessions "
            f"(48 primary + 24 non-owner overlap + 12 repeats), got {len(raw_sessions)}."
        )

    return {
        "scope": scope_str,
        "chronology_convention": chronology_convention,
        "chronology_note": chronology_note,
        "targets_list": targets_list,
        "targets_by_id": targets_by_id,
        "overlap_target_ids": overlap_target_ids,
        "overlap_target_set": seen_overlaps,
        "raw_sessions": list(raw_sessions),
        "expected_sessions_per_refiner": expected_sessions_per_refiner,
        "authority_sha256": canonical_json_sha256(auth_doc),
    }


def _validate_and_bind_sessions(
    *,
    raw_sessions: Sequence[Mapping[str, Any]],
    targets_by_id: Mapping[str, Mapping[str, Any]],
    overlap_target_set: set[str],
    verified_refiner_ids: Sequence[str],
    expected_sessions_per_refiner: Mapping[str, int],
    target_descriptors_by_id: Mapping[str, Mapping[str, Any]],
    target_raw_bytes_by_id: Mapping[str, Mapping[str, Any]],
    session_inputs_by_session_id: Mapping[str, Mapping[str, Any]] | None,
    forbidden_accessions_upper: set[str],
) -> tuple[
    list[dict[str, Any]],
    dict[str, list[dict[str, Any]]],
    dict[str, int],
    dict[str, dict[str, int]],
]:
    if session_inputs_by_session_id is not None and not isinstance(
        session_inputs_by_session_id, Mapping
    ):
        raise ValueError("session_inputs_by_session_id must be a mapping or None.")

    refiner_set = set(verified_refiner_ids)
    allowed_session_keys = {
        "session_id",
        "trajectory_id",
        "target_id",
        "refiner_id",
        "role",
        "participation_kind",
        "repeat_of",
        "chronology_index",
        "starting_model_sha256",
        "common_analysis_derivative_mtz_sha256",
        "allowed_restraints_digest_sha256",
        "frozen_input_bundle_sha256",
    }

    seen_session_ids: set[str] = set()
    seen_session_ids_lower: set[str] = set()
    seen_trajectory_ids: set[str] = set()
    seen_trajectory_ids_lower: set[str] = set()
    session_by_id: dict[str, dict[str, Any]] = {}
    session_desc_by_id: dict[str, dict[str, Any]] = {}
    session_raw_bytes_by_id: dict[str, dict[str, Any]] = {}
    sessions_by_target_id: dict[str, list[dict[str, Any]]] = {
        tid: [] for tid in targets_by_id
    }

    primary_session_by_target: dict[str, dict[str, Any]] = {}
    overlap_refiners_by_target: dict[str, set[str]] = {
        tid: set() for tid in overlap_target_set
    }
    repeat_sessions_by_refiner: dict[str, list[dict[str, Any]]] = {
        r: [] for r in verified_refiner_ids
    }
    seen_repeat_originals: set[str] = set()
    total_sessions_per_refiner: dict[str, int] = {r: 0 for r in verified_refiner_ids}
    role_counts_per_refiner: dict[str, dict[str, int]] = {
        r: {"primary": 0, "overlap": 0, "repeat": 0} for r in verified_refiner_ids
    }

    verified_sessions: list[dict[str, Any]] = []

    for idx, raw_s in enumerate(raw_sessions):
        s_ctx = f"sessions[{idx}]"
        if not isinstance(raw_s, Mapping):
            raise ValueError(f"{s_ctx} must be a mapping.")
        _assert_no_forged_human_claims(raw_s, context=s_ctx)
        unknown_s_keys = sorted(set(raw_s.keys()) - allowed_session_keys)
        if unknown_s_keys:
            raise ValueError(f"{s_ctx} contains unsupported keys: {unknown_s_keys}.")

        if "chronology_index" in raw_s:
            decl_idx = validate_strict_int(
                raw_s["chronology_index"],
                field_name=f"{s_ctx}.chronology_index",
                min_value=0,
            )
            if decl_idx != idx:
                raise ValueError(
                    f"{s_ctx}.chronology_index ({decl_idx}) does not match position ({idx})."
                )

        raw_role = validate_non_empty_str(raw_s.get("role"), field_name=f"{s_ctx}.role")
        if raw_role not in _ROLE_ALIASES:
            raise ValueError(
                f"{s_ctx}.role must be one of {list(HUMAN_SESSION_ROLES)}, got {raw_role!r}."
            )
        role = _ROLE_ALIASES[raw_role]
        expected_part_kind = HUMAN_PARTICIPATION_KINDS_BY_ROLE[role]
        if "participation_kind" in raw_s:
            decl_kind = validate_non_empty_str(
                raw_s["participation_kind"],
                field_name=f"{s_ctx}.participation_kind",
            )
            if decl_kind != expected_part_kind:
                raise ValueError(
                    f"{s_ctx}.participation_kind ({decl_kind!r}) does not match role "
                    f"{role!r} ({expected_part_kind!r})."
                )

        raw_repeat_of = raw_s.get("repeat_of")
        if role in ("primary", "overlap"):
            if raw_repeat_of is not None:
                raise ValueError(
                    f"{s_ctx} has role={role!r} and must have repeat_of=None, "
                    f"got {raw_repeat_of!r}."
                )
            repeat_of: str | None = None
        else:
            if raw_repeat_of is None:
                raise ValueError(
                    f"{s_ctx} has role='repeat' and must specify earlier repeat_of session_id."
                )
            repeat_of = _validate_custody_safe_id(
                raw_repeat_of,
                field_name=f"{s_ctx}.repeat_of",
                forbid_raw_pdb_accession=True,
                forbidden_accessions_upper=forbidden_accessions_upper,
            )

        sid = _validate_opaque_session_or_trajectory_id(
            raw_s.get("session_id"),
            field_name=f"{s_ctx}.session_id",
            refiner_ids=verified_refiner_ids,
            repeat_of_session_id=repeat_of,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        if sid in seen_session_ids or sid.lower() in seen_session_ids_lower:
            raise ValueError(f"{s_ctx}.session_id {sid!r} is duplicated or case-aliased.")

        tid = _validate_custody_safe_id(
            raw_s.get("target_id"),
            field_name=f"{s_ctx}.target_id",
            forbid_raw_pdb_accession=True,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        if tid not in targets_by_id:
            raise ValueError(
                f"{s_ctx}.target_id {tid!r} is not in the 48 authority targets."
            )
        target_info = targets_by_id[tid]
        target_desc = target_descriptors_by_id[tid]

        ref_id = _validate_custody_safe_id(
            raw_s.get("refiner_id"),
            field_name=f"{s_ctx}.refiner_id",
            forbid_raw_pdb_accession=True,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        if ref_id not in refiner_set:
            raise ValueError(
                f"{s_ctx}.refiner_id {ref_id!r} is not in verified refiner panel "
                f"{sorted(refiner_set)}."
            )

        raw_traj_id = raw_s.get("trajectory_id")
        traj_id = (
            _validate_opaque_session_or_trajectory_id(
                raw_traj_id,
                field_name=f"{s_ctx}.trajectory_id",
                refiner_ids=verified_refiner_ids,
                repeat_of_session_id=repeat_of,
                forbidden_accessions_upper=forbidden_accessions_upper,
            )
            if raw_traj_id is not None
            else _validate_opaque_session_or_trajectory_id(
                f"traj_{tid}_arm2_{sid}",
                field_name=f"{s_ctx}.trajectory_id",
                refiner_ids=verified_refiner_ids,
                repeat_of_session_id=repeat_of,
                forbidden_accessions_upper=forbidden_accessions_upper,
            )
        )
        if traj_id in seen_trajectory_ids or traj_id.lower() in seen_trajectory_ids_lower:
            raise ValueError(
                f"{s_ctx}.trajectory_id {traj_id!r} is duplicated or case-aliased."
            )

        # Resolve and validate session-bound frozen input bytes/hashes
        if session_inputs_by_session_id is not None and sid in session_inputs_by_session_id:
            s_in = session_inputs_by_session_id[sid]
            s_in_ctx = f"session_inputs_by_session_id[{sid}]"
            s_desc, s_raw_bytes = _normalize_and_validate_frozen_input_bundle_mapping(
                s_in,
                expected_target_id=tid,
                expected_tier=target_info["tier"],
                expected_track_id=target_info["track_id"],
                default_starting_model_relpath=target_desc["starting_model_relpath"],
                default_common_analysis_derivative_relpath=target_desc[
                    "common_analysis_derivative_relpath"
                ],
                default_allowed_restraints=target_desc["allowed_restraints"],
                forbidden_accessions_upper=forbidden_accessions_upper,
                context=s_in_ctx,
            )
        else:
            s_desc = dict(target_desc)
            s_raw_bytes = target_raw_bytes_by_id[tid]

        # Verify optional inline session digest declarations (present null is rejected)
        for digest_key in (
            "starting_model_sha256",
            "common_analysis_derivative_mtz_sha256",
            "allowed_restraints_digest_sha256",
            "frozen_input_bundle_sha256",
        ):
            if digest_key in raw_s:
                decl_inline_sha = validate_sha256(
                    raw_s[digest_key],
                    field_name=f"{s_ctx}.{digest_key}",
                )
                if decl_inline_sha != s_desc[digest_key]:
                    raise ValueError(
                        f"{s_ctx}.{digest_key} mismatch: expected {decl_inline_sha}, "
                        f"recomputed {s_desc[digest_key]} from supplied bytes."
                    )

        # Role-specific validation (including direct repeat-vs-original raw/digest comparison)
        if role == "primary":
            if tid in primary_session_by_target:
                raise ValueError(
                    f"Target {tid!r} has multiple primary ownership sessions "
                    f"({primary_session_by_target[tid]['session_id']!r} and {sid!r})."
                )
            if ref_id != target_info["primary_refiner_id"]:
                raise ValueError(
                    f"{s_ctx} ({sid!r}) assigns primary session on {tid!r} to {ref_id!r}, "
                    f"but target primary_refiner_id is {target_info['primary_refiner_id']!r}."
                )
        elif role == "overlap":
            if tid not in overlap_target_set:
                raise ValueError(
                    f"{s_ctx} ({sid!r}) has role='overlap' on non-overlap target {tid!r}."
                )
            if ref_id == target_info["primary_refiner_id"]:
                raise ValueError(
                    f"{s_ctx} ({sid!r}) assigns an additional 'overlap' session on {tid!r} "
                    f"to its primary owner {ref_id!r}; under the 84-session convention the "
                    "primary owner's session is counted once as role='primary'."
                )
            if ref_id in overlap_refiners_by_target[tid]:
                raise ValueError(
                    f"{s_ctx} ({sid!r}) duplicates overlap participation by refiner "
                    f"{ref_id!r} on overlap target {tid!r}."
                )
            overlap_refiners_by_target[tid].add(ref_id)
        else:
            assert repeat_of is not None
            if repeat_of == sid:
                raise ValueError(
                    f"{s_ctx} ({sid!r}) cannot reference itself as repeat_of."
                )
            if repeat_of not in session_by_id:
                raise ValueError(
                    f"{s_ctx} ({sid!r}) references repeat_of={repeat_of!r} which is not "
                    "an earlier session in chronological order."
                )
            orig_sess = session_by_id[repeat_of]
            if orig_sess["chronology_index"] >= idx:
                raise ValueError(
                    f"{s_ctx} ({sid!r}) must occur strictly after original session "
                    f"{repeat_of!r} in chronology."
                )
            if orig_sess["role"] not in ("primary", "overlap"):
                raise ValueError(
                    f"{s_ctx} ({sid!r}) repeat_of={repeat_of!r} must reference an earlier "
                    f"non-repeat session, got role={orig_sess['role']!r}."
                )
            if repeat_of in seen_repeat_originals:
                raise ValueError(
                    f"{s_ctx} ({sid!r}) repeats original session {repeat_of!r} more than once."
                )
            seen_repeat_originals.add(repeat_of)
            if orig_sess["refiner_id"] != ref_id:
                raise ValueError(
                    f"{s_ctx} ({sid!r}) is a repeat by refiner {ref_id!r}, but original "
                    f"session {repeat_of!r} was performed by {orig_sess['refiner_id']!r}; "
                    "U13 requires same-refiner repeats."
                )
            if orig_sess["target_id"] != tid:
                raise ValueError(
                    f"{s_ctx} ({sid!r}) targets {tid!r}, but original session {repeat_of!r} "
                    f"targeted {orig_sess['target_id']!r}; repeat must use the same target."
                )
            orig_desc = session_desc_by_id[repeat_of]
            orig_bytes = session_raw_bytes_by_id[repeat_of]
            if (
                orig_desc != s_desc
                or orig_sess["starting_model_sha256"] != s_desc["starting_model_sha256"]
                or orig_sess["common_analysis_derivative_mtz_sha256"]
                != s_desc["common_analysis_derivative_mtz_sha256"]
                or orig_sess["allowed_restraints_digest_sha256"]
                != s_desc["allowed_restraints_digest_sha256"]
                or orig_sess["frozen_input_bundle_sha256"]
                != s_desc["frozen_input_bundle_sha256"]
                or orig_bytes != s_raw_bytes
            ):
                raise ValueError(
                    f"{s_ctx} ({sid!r}) repeat frozen input bytes/hashes do not match "
                    f"original session {repeat_of!r} ({tid!r} frozen input tuple)."
                )

        # Session input must match the target's frozen input bundle
        if (
            s_desc != target_desc
            or s_desc["starting_model_sha256"] != target_desc["starting_model_sha256"]
            or s_desc["common_analysis_derivative_mtz_sha256"]
            != target_desc["common_analysis_derivative_mtz_sha256"]
            or s_desc["allowed_restraints_digest_sha256"]
            != target_desc["allowed_restraints_digest_sha256"]
            or s_desc["frozen_input_bundle_sha256"]
            != target_desc["frozen_input_bundle_sha256"]
            or s_raw_bytes != target_raw_bytes_by_id[tid]
        ):
            raise ValueError(
                f"{s_ctx} ({sid!r}) frozen input bytes/hashes do not match target "
                f"{tid!r} frozen input tuple."
            )

        norm_session: dict[str, Any] = {
            "chronology_index": idx,
            "session_id": sid,
            "trajectory_id": traj_id,
            "target_id": tid,
            "tier": target_info["tier"],
            "track_id": target_info["track_id"],
            "refiner_id": ref_id,
            "role": role,
            "participation_kind": expected_part_kind,
            "repeat_of": repeat_of,
            "original_chronology_index": (
                session_by_id[repeat_of]["chronology_index"]
                if repeat_of is not None
                else None
            ),
            "starting_model_sha256": s_desc["starting_model_sha256"],
            "common_analysis_derivative_mtz_sha256": s_desc[
                "common_analysis_derivative_mtz_sha256"
            ],
            "allowed_restraints_digest_sha256": s_desc[
                "allowed_restraints_digest_sha256"
            ],
            "frozen_input_bundle_sha256": s_desc["frozen_input_bundle_sha256"],
        }

        seen_session_ids.add(sid)
        seen_session_ids_lower.add(sid.lower())
        seen_trajectory_ids.add(traj_id)
        seen_trajectory_ids_lower.add(traj_id.lower())
        session_by_id[sid] = norm_session
        session_desc_by_id[sid] = copy.deepcopy(s_desc)
        session_raw_bytes_by_id[sid] = s_raw_bytes
        sessions_by_target_id[tid].append(norm_session)
        verified_sessions.append(norm_session)
        total_sessions_per_refiner[ref_id] += 1
        role_counts_per_refiner[ref_id][role] += 1

        if role == "primary":
            primary_session_by_target[tid] = norm_session
        elif role == "repeat":
            repeat_sessions_by_refiner[ref_id].append(norm_session)

    if session_inputs_by_session_id is not None:
        unknown_session_inputs = sorted(
            set(session_inputs_by_session_id.keys()) - seen_session_ids
        )
        if unknown_session_inputs:
            raise ValueError(
                "session_inputs_by_session_id contains unknown session IDs: "
                f"{unknown_session_inputs}."
            )

    if len(primary_session_by_target) != HUMAN_TOTAL_TARGETS:
        missing_prim = sorted(set(targets_by_id.keys()) - set(primary_session_by_target.keys()))
        raise ValueError(
            f"Every target must have exactly 1 primary session; missing for {missing_prim}."
        )

    for ov_tid in sorted(overlap_target_set):
        owner_ref = targets_by_id[ov_tid]["primary_refiner_id"]
        participants = {owner_ref} | overlap_refiners_by_target[ov_tid]
        if len(overlap_refiners_by_target[ov_tid]) != 2 or participants != refiner_set:
            raise ValueError(
                f"Overlap target {ov_tid!r} must be assessed by all 3 refiners "
                f"(1 primary owner + 2 overlap participants), got participants "
                f"{sorted(participants)}."
            )

    total_overlap_sessions = sum(
        role_counts_per_refiner[r]["overlap"] for r in verified_refiner_ids
    )
    if total_overlap_sessions != HUMAN_NON_OWNER_OVERLAP_SESSIONS:
        raise ValueError(
            f"Expected {HUMAN_NON_OWNER_OVERLAP_SESSIONS} non-owner overlap sessions, "
            f"got {total_overlap_sessions}."
        )

    for ref_id in sorted(refiner_set):
        if role_counts_per_refiner[ref_id]["primary"] != HUMAN_PRIMARY_TARGETS_PER_REFINER:
            raise ValueError(
                f"Refiner {ref_id!r} must have {HUMAN_PRIMARY_TARGETS_PER_REFINER} "
                f"primary sessions, got {role_counts_per_refiner[ref_id]['primary']}."
            )
        if (
            len(repeat_sessions_by_refiner[ref_id]) != HUMAN_BLINDED_REPEATS_PER_REFINER
            or role_counts_per_refiner[ref_id]["repeat"] != HUMAN_BLINDED_REPEATS_PER_REFINER
        ):
            raise ValueError(
                f"U13 requires exactly {HUMAN_BLINDED_REPEATS_PER_REFINER} blinded "
                f"same-refiner repeats for refiner {ref_id!r}, got "
                f"{role_counts_per_refiner[ref_id]['repeat']}."
            )
        if total_sessions_per_refiner[ref_id] != expected_sessions_per_refiner[ref_id]:
            raise ValueError(
                f"Refiner {ref_id!r} total sessions ({total_sessions_per_refiner[ref_id]}) "
                f"does not match authority expected_sessions_per_refiner "
                f"({expected_sessions_per_refiner[ref_id]})."
            )

    return (
        verified_sessions,
        sessions_by_target_id,
        total_sessions_per_refiner,
        role_counts_per_refiner,
    )


def build_private_human_allocation_and_schedule_contract(
    *,
    contract_id: str,
    independent_authority: bytes | Mapping[str, Any],
    target_inputs_by_id: Mapping[str, Mapping[str, Any]],
    refiner_qualifications: Sequence[Mapping[str, Any]] | Mapping[str, Mapping[str, Any]],
    session_inputs_by_session_id: Mapping[str, Mapping[str, Any]] | None = None,
    default_track_id: str = "clean_null",
    human_scheduled_disposition: str = "pending_human_session",
    computational_trajectory_ids_by_target_and_arm: (
        Mapping[str, Mapping[str, str]] | None
    ) = None,
    schedule_id_prefix: str = "sched_stage3",
    synthetic_fixture: bool = True,
    forbidden_pdb_accessions: Sequence[str] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Validate an independent private human allocation authority and construct deterministic per-target comparative schedules.

    Optional configuration ``None`` sentinels vs. copied declarations (#1579):
    In ``target_inputs_by_id`` and ``session_inputs_by_session_id``, optional descriptor
    configuration keys ``starting_model_relpath=None``,
    ``common_analysis_derivative_relpath=None``, and ``allowed_restraints=None`` act as
    explicit sentinels that inherit bound target defaults (for per-session overrides) or
    default target relpath/restraint descriptors. ``allowed_restraint_bytes_by_id=None``
    means no supplied raw-byte map (empty restraint byte map) and does not inherit target
    restraint bytes, so it cannot satisfy a non-empty restraint descriptor set. By contrast,
    copied identity, tier, track, schema, byte-length, and SHA-256 digest declarations
    (``schema``, ``target_id``, ``tier``, ``track_id``, ``starting_model_byte_length``,
    ``common_analysis_derivative_mtz_byte_length``, ``starting_model_sha256``,
    ``common_analysis_derivative_mtz_sha256``, ``allowed_restraints_digest_sha256``,
    ``frozen_input_bundle_sha256``) reject a present ``None`` value and validate strict
    type and value whenever the key is present.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_private_human_allocation_and_schedule_contract",
    )
    if validate_strict_bool(synthetic_fixture, field_name="synthetic_fixture") is not True:
        raise ValueError(
            "Stage 3 human allocation contract is synthetic-only before held-out enrollment; "
            "synthetic_fixture must be True."
        )

    forbidden_acc = _normalize_forbidden_pdb_accessions(forbidden_pdb_accessions)
    checked_contract_id = _validate_custody_safe_id(
        contract_id,
        field_name="contract_id",
        forbid_raw_pdb_accession=True,
        forbidden_accessions_upper=forbidden_acc,
    )
    checked_schedule_prefix = _validate_custody_safe_id(
        schedule_id_prefix,
        field_name="schedule_id_prefix",
        forbid_raw_pdb_accession=True,
        forbidden_accessions_upper=forbidden_acc,
    )
    checked_default_track = validate_non_empty_str(
        default_track_id,
        field_name="default_track_id",
    )
    if checked_default_track not in RSLEEP_COMPARATIVE_TRACK_IDS:
        raise ValueError(
            f"default_track_id must be in {RSLEEP_COMPARATIVE_TRACK_IDS}, "
            f"got {checked_default_track!r}."
        )

    refiners_by_id, sorted_refiner_records = _normalize_refiner_qualifications(
        refiner_qualifications,
        forbidden_accessions_upper=forbidden_acc,
    )
    verified_refiner_ids = tuple(sorted(refiners_by_id.keys()))

    parsed_auth = _parse_and_validate_independent_authority(
        independent_authority,
        verified_refiner_ids=verified_refiner_ids,
        default_track_id=checked_default_track,
        forbidden_accessions_upper=forbidden_acc,
    )

    target_descriptors_by_id, target_raw_bytes_by_id = _normalize_target_inputs_by_id(
        target_inputs_by_id,
        authority_targets_by_id=parsed_auth["targets_by_id"],
        default_track_id=checked_default_track,
        forbidden_accessions_upper=forbidden_acc,
    )

    (
        verified_sessions,
        sessions_by_target_id,
        total_sessions_per_refiner,
        role_counts_per_refiner,
    ) = _validate_and_bind_sessions(
        raw_sessions=parsed_auth["raw_sessions"],
        targets_by_id=parsed_auth["targets_by_id"],
        overlap_target_set=parsed_auth["overlap_target_set"],
        verified_refiner_ids=verified_refiner_ids,
        expected_sessions_per_refiner=parsed_auth["expected_sessions_per_refiner"],
        target_descriptors_by_id=target_descriptors_by_id,
        target_raw_bytes_by_id=target_raw_bytes_by_id,
        session_inputs_by_session_id=session_inputs_by_session_id,
        forbidden_accessions_upper=forbidden_acc,
    )

    if computational_trajectory_ids_by_target_and_arm is not None:
        if not isinstance(computational_trajectory_ids_by_target_and_arm, Mapping):
            raise ValueError(
                "computational_trajectory_ids_by_target_and_arm must be a mapping."
            )
        unknown_comp_targets = sorted(
            set(computational_trajectory_ids_by_target_and_arm.keys())
            - set(parsed_auth["targets_by_id"].keys())
        )
        if unknown_comp_targets:
            raise ValueError(
                "computational_trajectory_ids_by_target_and_arm has unknown targets: "
                f"{unknown_comp_targets}."
            )

    schedules_by_target_id: dict[str, dict[str, Any]] = {}
    schedule_sha256_by_target_id: dict[str, str] = {}
    all_global_trajectory_ids: set[str] = set()
    all_global_trajectory_ids_lower: set[str] = set()

    for tid in sorted(parsed_auth["targets_by_id"]):
        t_info = parsed_auth["targets_by_id"][tid]
        comp_map = (
            computational_trajectory_ids_by_target_and_arm.get(tid)
            if computational_trajectory_ids_by_target_and_arm is not None
            else None
        )
        sched_doc = build_target_comparative_schedule_from_human_allocation(
            schedule_id=f"{checked_schedule_prefix}_{tid}",
            target_id=tid,
            track_id=t_info["track_id"],
            allocated_human_sessions=sessions_by_target_id[tid],
            computational_trajectory_ids_by_arm=comp_map,
            human_scheduled_disposition=human_scheduled_disposition,
            synthetic_fixture=True,
            forbidden_pdb_accessions=tuple(sorted(forbidden_acc)),
        )
        for entry in sched_doc["entries"]:
            tr_id = entry["trajectory_id"]
            if (
                tr_id in all_global_trajectory_ids
                or tr_id.lower() in all_global_trajectory_ids_lower
            ):
                raise ValueError(
                    f"Global trajectory_id collision across target schedules: {tr_id!r}."
                )
            all_global_trajectory_ids.add(tr_id)
            all_global_trajectory_ids_lower.add(tr_id.lower())
        schedules_by_target_id[tid] = sched_doc
        schedule_sha256_by_target_id[tid] = sched_doc["schedule_sha256"]

    verified_targets_list: list[dict[str, Any]] = []
    for t_entry in parsed_auth["targets_list"]:
        tid = t_entry["target_id"]
        t_desc = target_descriptors_by_id[tid]
        t_sessions = sessions_by_target_id[tid]
        verified_targets_list.append(
            {
                "target_id": tid,
                "tier": t_entry["tier"],
                "track_id": t_entry["track_id"],
                "primary_refiner_id": t_entry["primary_refiner_id"],
                "is_overlap_target": tid in parsed_auth["overlap_target_set"],
                "allocated_human_session_ids": [s["session_id"] for s in t_sessions],
                "allocated_human_trajectory_ids": [
                    s["trajectory_id"] for s in t_sessions
                ],
                "starting_model_relpath": t_desc["starting_model_relpath"],
                "starting_model_sha256": t_desc["starting_model_sha256"],
                "starting_model_byte_length": t_desc["starting_model_byte_length"],
                "common_analysis_derivative_relpath": t_desc[
                    "common_analysis_derivative_relpath"
                ],
                "common_analysis_derivative_mtz_sha256": t_desc[
                    "common_analysis_derivative_mtz_sha256"
                ],
                "common_analysis_derivative_mtz_byte_length": t_desc[
                    "common_analysis_derivative_mtz_byte_length"
                ],
                "allowed_restraints": copy.deepcopy(t_desc["allowed_restraints"]),
                "allowed_restraints_digest_sha256": t_desc[
                    "allowed_restraints_digest_sha256"
                ],
                "frozen_input_bundle_sha256": t_desc["frozen_input_bundle_sha256"],
                "schedule_id": schedules_by_target_id[tid]["schedule_id"],
                "schedule_sha256": schedule_sha256_by_target_id[tid],
            }
        )

    schedules_aggregate_sha256 = canonical_json_sha256(
        {"schedule_sha256_by_target_id": schedule_sha256_by_target_id}
    )

    payload: dict[str, Any] = {
        "schema": HUMAN_ALLOCATION_CONTRACT_SCHEMA,
        "stage3_status": (
            "private_synthetic_human_allocation_and_comparative_schedules_bound_result_free"
        ),
        "convention_version": HUMAN_CONVENTION_VERSION,
        "convention_status": HUMAN_CONVENTION_STATUS,
        "epistemic_limits_note": HUMAN_ALLOCATION_EPISTEMIC_LIMITS_NOTE,
        "synthetic_fixture": True,
        "contract_id": checked_contract_id,
        "authority_scope": parsed_auth["scope"],
        "chronology_convention": parsed_auth["chronology_convention"],
        "chronology_convention_status": HUMAN_CHRONOLOGY_CONVENTION_STATUS,
        "chronology_note": parsed_auth["chronology_note"],
        "authority_sha256": parsed_auth["authority_sha256"],
        "authority_digest_serialization_scope": (
            HUMAN_AUTHORITY_DIGEST_SERIALIZATION_SCOPE
        ),
        "accounting_convention": HUMAN_SYNTHETIC_ACCOUNTING_CONVENTION,
        "accounting_convention_status": HUMAN_SYNTHETIC_ACCOUNTING_STATUS,
        "panel_refiner_count": HUMAN_PANEL_REFINER_COUNT,
        "refiner_ids": list(verified_refiner_ids),
        "refiner_qualifications": sorted_refiner_records,
        "difficulty_tier_ids": list(HUMAN_DIFFICULTY_TIER_IDS),
        "targets_per_tier": HUMAN_TARGETS_PER_TIER,
        "total_targets": HUMAN_TOTAL_TARGETS,
        "primary_targets_per_refiner": HUMAN_PRIMARY_TARGETS_PER_REFINER,
        "overlap_targets_per_tier": HUMAN_OVERLAP_TARGETS_PER_TIER,
        "total_overlap_targets": HUMAN_TOTAL_OVERLAP_TARGETS,
        "overlap_target_ids": list(parsed_auth["overlap_target_ids"]),
        "blinded_repeats_per_refiner": HUMAN_BLINDED_REPEATS_PER_REFINER,
        "total_blinded_repeats": HUMAN_TOTAL_BLINDED_REPEATS,
        "non_owner_overlap_sessions": HUMAN_NON_OWNER_OVERLAP_SESSIONS,
        "total_human_sessions": HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS,
        "sessions_per_refiner": {
            r: total_sessions_per_refiner[r] for r in verified_refiner_ids
        },
        "session_role_counts_per_refiner": {
            r: dict(role_counts_per_refiner[r]) for r in verified_refiner_ids
        },
        "allowed_toolkit": list(HUMAN_ALLOWED_TOOLKIT),
        "max_wall_clock_seconds": HUMAN_MAX_WALL_CLOCK_SECONDS,
        "max_refinement_cycles": HUMAN_MAX_REFINEMENT_CYCLES,
        "default_track_id": checked_default_track,
        "human_scheduled_disposition": human_scheduled_disposition,
        "schedule_id_prefix": checked_schedule_prefix,
        "verified_targets": verified_targets_list,
        "verified_sessions": verified_sessions,
        "schedule_sha256_by_target_id": schedule_sha256_by_target_id,
        "schedules_by_target_id": schedules_by_target_id,
        "schedules_aggregate_sha256": schedules_aggregate_sha256,
        "qualification_claims_independently_verified": False,
        "real_human_enrollment_verified": False,
        "allocation_approved_for_live_panel": False,
        "full_study_allocation_reconciled": False,
        "washout_policy_selected": False,
        "equal_refiner_workload_required": False,
        "per_refiner_tier_primary_quota_required": False,
        "per_refiner_tier_repeat_quota_required": False,
        "track_multiplier_applied": False,
        "computational_move_or_token_rules_imported_to_humans": False,
        "runtime_execution_events_fabricated": False,
        "public_packets_projected": False,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["human_allocation_contract_sha256"] = canonical_json_sha256(stamped)
    return stamped


def verify_private_human_allocation_and_schedule_contract(
    contract_doc: bytes | Mapping[str, Any],
    *,
    independent_authority: bytes | Mapping[str, Any],
    target_inputs_by_id: Mapping[str, Mapping[str, Any]],
    refiner_qualifications: Sequence[Mapping[str, Any]] | Mapping[str, Mapping[str, Any]],
    session_inputs_by_session_id: Mapping[str, Mapping[str, Any]] | None = None,
    expected_schedules_by_target_id: (
        Mapping[str, bytes | Mapping[str, Any]] | None
    ) = None,
    expected_contract_id: str | None = None,
    default_track_id: str = "clean_null",
    human_scheduled_disposition: str = "pending_human_session",
    schedule_id_prefix: str = "sched_stage3",
    computational_trajectory_ids_by_target_and_arm: (
        Mapping[str, Mapping[str, str]] | None
    ) = None,
    forbidden_pdb_accessions: Sequence[str] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a private human allocation and comparative schedule contract via full source replay."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_private_human_allocation_and_schedule_contract",
    )

    if isinstance(contract_doc, bytes):
        doc: dict[str, Any] = parse_strict_json_bytes(
            contract_doc,
            field_name="contract_doc",
        )
    elif isinstance(contract_doc, Mapping):
        doc = copy.deepcopy(dict(contract_doc))
    else:
        raise ValueError(
            "contract_doc must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(contract_doc).__name__}."
        )

    _assert_no_forged_human_claims(doc, context="contract_doc")

    if doc.get("schema") != HUMAN_ALLOCATION_CONTRACT_SCHEMA:
        raise ValueError(
            f"contract_doc.schema must be {HUMAN_ALLOCATION_CONTRACT_SCHEMA!r}, "
            f"got {doc.get('schema')!r}."
        )
    if doc.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"contract_doc.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {doc.get('registration_status')!r}."
        )
    if doc.get("selected_identifier") is not None:
        raise ValueError("contract_doc.selected_identifier must be None.")

    for false_flag in (
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        *_REQUIRED_PRIVATE_ALLOCATION_FALSE_FLAGS,
    ):
        val = validate_strict_bool(
            doc.get(false_flag),
            field_name=f"contract_doc.{false_flag}",
        )
        if val is not False:
            raise ValueError(f"contract_doc.{false_flag} must be False, got {val!r}.")

    if (
        validate_strict_bool(
            doc.get("synthetic_fixture"),
            field_name="contract_doc.synthetic_fixture",
        )
        is not True
    ):
        raise ValueError("contract_doc.synthetic_fixture must be True.")

    declared_contract_sha = validate_sha256(
        doc.get("human_allocation_contract_sha256"),
        field_name="contract_doc.human_allocation_contract_sha256",
    )
    unsigned_doc = {
        k: v for k, v in doc.items() if k != "human_allocation_contract_sha256"
    }
    recomputed_doc_sha = canonical_json_sha256(unsigned_doc)
    if recomputed_doc_sha != declared_contract_sha:
        raise ValueError(
            "contract_doc.human_allocation_contract_sha256 does not match "
            "canonical_json_sha256(contract_doc)."
        )

    doc_contract_id = validate_non_empty_str(
        doc.get("contract_id"),
        field_name="contract_doc.contract_id",
    )
    if expected_contract_id is not None:
        checked_expected_cid = _validate_custody_safe_id(
            expected_contract_id,
            field_name="expected_contract_id",
            forbid_raw_pdb_accession=True,
        )
        if doc_contract_id != checked_expected_cid:
            raise ValueError(
                f"contract_doc.contract_id ({doc_contract_id!r}) does not match "
                f"expected_contract_id ({checked_expected_cid!r})."
            )

    rebuilt = build_private_human_allocation_and_schedule_contract(
        contract_id=doc_contract_id,
        independent_authority=independent_authority,
        target_inputs_by_id=target_inputs_by_id,
        refiner_qualifications=refiner_qualifications,
        session_inputs_by_session_id=session_inputs_by_session_id,
        default_track_id=default_track_id,
        human_scheduled_disposition=human_scheduled_disposition,
        computational_trajectory_ids_by_target_and_arm=(
            computational_trajectory_ids_by_target_and_arm
        ),
        schedule_id_prefix=schedule_id_prefix,
        synthetic_fixture=True,
        forbidden_pdb_accessions=forbidden_pdb_accessions,
    )

    if doc.get("authority_sha256") != rebuilt["authority_sha256"]:
        raise ValueError(
            "contract_doc.authority_sha256 does not match independently supplied authority."
        )
    if doc.get("verified_sessions") != rebuilt["verified_sessions"]:
        raise ValueError(
            "contract_doc.verified_sessions does not match authoritative source replay "
            "(omitted, duplicated, reordered, or altered session/ownership/overlap/repeat/input detected)."
        )
    if doc.get("verified_targets") != rebuilt["verified_targets"]:
        raise ValueError(
            "contract_doc.verified_targets does not match authoritative source replay "
            "(altered target tier, primary owner, overlap membership, or frozen input bundle detected)."
        )
    if doc.get("refiner_qualifications") != rebuilt["refiner_qualifications"]:
        raise ValueError(
            "contract_doc.refiner_qualifications does not match authoritative source replay."
        )
    if (
        doc.get("schedules_by_target_id") != rebuilt["schedules_by_target_id"]
        or doc.get("schedule_sha256_by_target_id")
        != rebuilt["schedule_sha256_by_target_id"]
    ):
        raise ValueError(
            "contract_doc per-target comparative schedules do not match authoritative source replay."
        )
    if (
        rebuilt["human_allocation_contract_sha256"] != declared_contract_sha
        or doc != rebuilt
    ):
        raise ValueError(
            "contract_doc content or human_allocation_contract_sha256 does not match "
            "authoritative recomputed human allocation contract."
        )

    if expected_schedules_by_target_id is not None:
        if not isinstance(expected_schedules_by_target_id, Mapping):
            raise ValueError("expected_schedules_by_target_id must be a mapping.")
        if set(expected_schedules_by_target_id.keys()) != set(
            rebuilt["schedules_by_target_id"].keys()
        ):
            raise ValueError(
                "expected_schedules_by_target_id keys must match all 48 target IDs."
            )
        for tid, raw_sched in expected_schedules_by_target_id.items():
            verified_sched = verify_rsleep_comparative_schedule(
                raw_sched,
                expected_target_id=tid,
                expected_schedule_sha256=rebuilt["schedule_sha256_by_target_id"][tid],
            )
            if verified_sched != rebuilt["schedules_by_target_id"][tid]:
                raise ValueError(
                    f"expected_schedules_by_target_id[{tid!r}] does not match "
                    "rebuilt comparative schedule."
                )

    return rebuilt


_FORBIDDEN_BLACKLIST_SELF_REPORT_KEYS: frozenset[str] = frozenset(
    {
        "forbidden_pdb_accessions",
        "forbidden_accessions",
        "pdb_blacklist",
        "blacklist",
        "packet_supplied_blacklist",
        "independent_identity_authority",
        "identity_authority",
        "expected_identity_authority_sha256",
    }
)

_FORBIDDEN_EXECUTOR_PACKET_KEYS: frozenset[str] = frozenset(
    {
        "arm_id",
        "trajectory_id",
        "tier",
        "frozen_input_bundle_sha256",
        "refiner_id",
        "refiner_ids",
        "refiner_qualifications",
        "refiner_qualification_record_sha256",
        "role",
        "participation_kind",
        "repeat_of",
        "chronology_index",
        "original_chronology_index",
        "packet_metadata",
        "private_packet_metadata",
        "private_packet_metadata_sha256",
        "readout_contract",
        "readout_contract_sha256",
        "authority_sha256",
        "human_allocation_contract_sha256",
        "schedules_by_target_id",
        "verified_sessions",
        "verified_targets",
        "custodian_seal",
        "custodian_seal_sha256",
        "parent_mtz_bytes",
        "sleep_mask_bytes",
        "control_artifact_bytes",
        "identity_authority_source_carrier_kind",
        "identity_authority_source_sha256",
        "identity_authority_normalized_sha256",
        "identity_authority_private_source_json_text",
        "private_source_json_text",
        "normalized_identity_authority",
        "private_identity_authority_audit",
        "artifact_identity_screening",
        "derived_forbidden_identity_tokens",
        "derived_forbidden_pdb_accessions",
        "derived_target_known_labels",
        "derived_refiner_known_labels",
        "derived_refiner_qualification_attestation_ids",
        "derived_allocation_target_ids",
        "derived_allocation_refiner_ids",
        "derived_allocation_session_ids",
        "derived_allocation_repeat_of_session_ids",
        "derived_allocation_track_ids",
        "derived_scheduled_trajectory_ids",
        "derived_computational_trajectory_ids",
        "derived_human_trajectory_ids",
        "public_alias_bindings",
        "executor_public_session_id",
        "executor_public_target_id",
        "executor_public_track_id",
        "assessor_private_session_alias_id",
        "assessor_public_target_id",
        "assessor_public_track_id",
        "original_private_starting_model_relpath",
        "original_private_common_analysis_derivative_relpath",
        "original_private_allowed_restraints",
        "original_private_allowed_restraints_digest_sha256",
        "original_private_artifacts",
        "public_starting_model_relpath",
        "public_common_analysis_derivative_relpath",
        "public_allowed_restraints",
        "public_allowed_restraints_digest_sha256",
        "public_projected_artifacts",
        "private_to_public_artifact_bindings",
        *_FORBIDDEN_BLACKLIST_SELF_REPORT_KEYS,
    }
)

_FORBIDDEN_ASSESSOR_PACKET_KEYS: frozenset[str] = _FORBIDDEN_EXECUTOR_PACKET_KEYS | {
    "session_id",
    "executor_packet_id",
    "executor_packet_sha256",
    "scheduled_disposition",
    "allowed_interactive_model_builder",
    "allowed_phenix_programs",
    "allowed_toolkit",
    "max_wall_clock_seconds",
    "max_refinement_cycles",
    "external_database_or_homolog_or_afdb_search_allowed",
    "computational_move_or_token_rules_imported_to_humans",
}

_REQUIRED_EXECUTOR_FALSE_FLAGS: tuple[str, ...] = (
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
)

_REQUIRED_ASSESSOR_FALSE_FLAGS: tuple[str, ...] = (
    "held_out_enrolled",
    "frozen_result_free",
    "execution_authorized",
    "outcomes_included",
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
)

_ALLOWED_EXECUTOR_PACKET_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "stage3_status",
        "convention_version",
        "convention_status",
        "epistemic_limits_note",
        "synthetic_fixture",
        "executor_packet_id",
        "session_id",
        "target_id",
        "track_id",
        "scheduled_disposition",
        "allowed_interactive_model_builder",
        "allowed_phenix_programs",
        "allowed_toolkit",
        "max_wall_clock_seconds",
        "max_refinement_cycles",
        "supported_artifact_carriers",
        "artifacts",
        "starting_model_relpath",
        "starting_model_sha256",
        "starting_model_byte_length",
        "common_analysis_derivative_relpath",
        "common_analysis_derivative_mtz_sha256",
        "common_analysis_derivative_mtz_byte_length",
        "allowed_restraints",
        "allowed_restraints_digest_sha256",
        "redaction_obligations",
        "standard_r_free_score_redaction",
        "r_sleep_score_and_holdout_redaction",
        "identifying_pdb_and_header_masking",
        "registration_status",
        "selected_identifier",
        "executor_packet_sha256",
        *_REQUIRED_EXECUTOR_FALSE_FLAGS,
    }
)

_ALLOWED_ASSESSOR_PACKET_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "stage3_status",
        "convention_version",
        "convention_status",
        "epistemic_limits_note",
        "synthetic_fixture",
        "assessor_packet_id",
        "target_id",
        "track_id",
        "supported_artifact_carriers",
        "artifacts",
        "starting_model_relpath",
        "starting_model_sha256",
        "starting_model_byte_length",
        "common_analysis_derivative_relpath",
        "common_analysis_derivative_mtz_sha256",
        "common_analysis_derivative_mtz_byte_length",
        "allowed_restraints",
        "allowed_restraints_digest_sha256",
        "redaction_obligations",
        "standard_r_free_score_redaction",
        "r_sleep_score_and_holdout_redaction",
        "identifying_pdb_and_header_masking",
        "registration_status",
        "selected_identifier",
        "assessor_packet_sha256",
        *_REQUIRED_ASSESSOR_FALSE_FLAGS,
    }
)


def _require_non_empty_forbidden_pdb_accessions(
    forbidden_pdb_accessions: Sequence[str] | None,
) -> tuple[tuple[str, ...], set[str]]:
    if forbidden_pdb_accessions is None:
        raise ValueError(
            "forbidden_pdb_accessions must be an independently supplied non-empty sequence "
            "of 4-character PDB accessions for human session packet projections."
        )
    normalized = _normalize_forbidden_pdb_accessions(forbidden_pdb_accessions)
    if not normalized:
        raise ValueError(
            "forbidden_pdb_accessions cannot be empty; an empty or packet-supplied blacklist "
            "cannot verify human packet blinding."
        )
    return tuple(sorted(normalized)), normalized


def _value_contains_unblinded_role_token(value: str) -> bool:
    for segment in value.split("/"):
        if _UNBLINDED_ROLE_TOKEN_RE.search(segment) is not None:
            return True
    return False


def _is_verified_cryptographic_field_value(
    value: str,
    *,
    path: tuple[str | int, ...],
    allowed_fingerprint_values_by_path: (
        Mapping[tuple[str | int, ...], frozenset[str]] | None
    ),
) -> bool:
    if not allowed_fingerprint_values_by_path:
        return False
    allowed_vals = allowed_fingerprint_values_by_path.get(path)
    return allowed_vals is not None and value in allowed_vals


def _screen_no_leaked_tokens_in_value(
    obj: Any,
    *,
    forbidden_accessions_upper: set[str],
    forbidden_tokens: Sequence[str],
    forbidden_substring_tokens: Sequence[str] = (),
    forbidden_exact_strings: Sequence[str] = (),
    allowed_fingerprint_values_by_path: (
        Mapping[tuple[str | int, ...], frozenset[str]] | None
    ) = None,
    path: tuple[str | int, ...] = (),
    forbid_role_tokens: bool,
    context: str,
) -> None:
    if isinstance(obj, Mapping):
        for k, v in obj.items():
            if isinstance(k, str):
                k_lower = k.lower()
                if k_lower in _FORBIDDEN_BLACKLIST_SELF_REPORT_KEYS:
                    raise ValueError(
                        f"{context} contains self-reported blacklist key {k!r}; "
                        "forbidden_pdb_accessions must be supplied independently."
                    )
                _screen_no_leaked_tokens_in_value(
                    k,
                    forbidden_accessions_upper=forbidden_accessions_upper,
                    forbidden_tokens=forbidden_tokens,
                    forbidden_substring_tokens=forbidden_substring_tokens,
                    forbidden_exact_strings=forbidden_exact_strings,
                    allowed_fingerprint_values_by_path=None,
                    path=(*path, f"<key:{k}>"),
                    forbid_role_tokens=False,
                    context=f"{context}.<key:{k}>",
                )
            _screen_no_leaked_tokens_in_value(
                v,
                forbidden_accessions_upper=forbidden_accessions_upper,
                forbidden_tokens=forbidden_tokens,
                forbidden_substring_tokens=forbidden_substring_tokens,
                forbidden_exact_strings=forbidden_exact_strings,
                allowed_fingerprint_values_by_path=(
                    allowed_fingerprint_values_by_path
                ),
                path=(*path, k),
                forbid_role_tokens=forbid_role_tokens,
                context=f"{context}.{k}",
            )
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            _screen_no_leaked_tokens_in_value(
                item,
                forbidden_accessions_upper=forbidden_accessions_upper,
                forbidden_tokens=forbidden_tokens,
                forbidden_substring_tokens=forbidden_substring_tokens,
                forbidden_exact_strings=forbidden_exact_strings,
                allowed_fingerprint_values_by_path=(
                    allowed_fingerprint_values_by_path
                ),
                path=(*path, idx),
                forbid_role_tokens=forbid_role_tokens,
                context=f"{context}[{idx}]",
            )
    elif isinstance(obj, str):
        obj_casefold = obj.casefold()
        for forbidden_exact in forbidden_exact_strings:
            if forbidden_exact and forbidden_exact.casefold() in obj_casefold:
                raise ValueError(
                    f"{context} ({obj!r}) exposes forbidden private digest or token "
                    f"{forbidden_exact!r}."
                )
        is_verified_crypto_val = _is_verified_cryptographic_field_value(
            obj,
            path=path,
            allowed_fingerprint_values_by_path=(
                allowed_fingerprint_values_by_path
            ),
        )
        if not is_verified_crypto_val:
            for acc in sorted(forbidden_accessions_upper):
                if acc.casefold() in obj_casefold:
                    raise ValueError(
                        f"{context} ({obj!r}) exposes forbidden PDB accession {acc!r}."
                    )
        for sub_tok in forbidden_substring_tokens:
            if not sub_tok:
                continue
            if is_verified_crypto_val and sub_tok.upper() in forbidden_accessions_upper:
                continue
            if sub_tok.casefold() in obj_casefold:
                if sub_tok.upper() in forbidden_accessions_upper:
                    raise ValueError(
                        f"{context} ({obj!r}) exposes forbidden PDB accession {sub_tok.upper()!r}."
                    )
                raise ValueError(
                    f"{context} ({obj!r}) leaks forbidden identifier or label {sub_tok!r}."
                )
        if not is_verified_crypto_val:
            for tok in forbidden_tokens:
                if not tok:
                    continue
                tok_cf = tok.casefold()
                if obj_casefold == tok_cf or re.search(
                    rf"(?<![a-z0-9]){re.escape(tok_cf)}(?![a-z0-9])",
                    obj_casefold,
                ):
                    raise ValueError(
                        f"{context} ({obj!r}) leaks forbidden identifier or label {tok!r}."
                    )
        if forbid_role_tokens and _value_contains_unblinded_role_token(obj):
            raise ValueError(
                f"{context} ({obj!r}) embeds unblinded session role or repeat token."
            )


def _validate_private_mapping_field(
    raw_map: Mapping[str, Any] | None,
    *,
    field_name: str,
    forbidden_accessions_upper: set[str],
) -> dict[str, Any]:
    if raw_map is None:
        return {}
    if not isinstance(raw_map, Mapping):
        raise ValueError(
            f"{field_name} must be a mapping when provided, got {type(raw_map).__name__}."
        )
    copied = copy.deepcopy(dict(raw_map))
    _assert_no_forged_human_claims(copied, context=field_name)
    _screen_no_leaked_tokens_in_value(
        copied,
        forbidden_accessions_upper=forbidden_accessions_upper,
        forbidden_tokens=(),
        forbid_role_tokens=False,
        context=field_name,
    )
    canonical_json_bytes(copied)
    return copied


def _validate_redaction_obligation_dicts_on_projection(
    doc: Mapping[str, Any],
    *,
    context: str,
) -> None:
    red_obs = doc.get("redaction_obligations")
    if not isinstance(red_obs, Mapping):
        raise ValueError(f"{context}.redaction_obligations must be a mapping.")
    expected_ob_keys = {
        "standard_r_free_score_redaction",
        "r_sleep_score_and_holdout_redaction",
        "identifying_pdb_and_header_masking",
    }
    if set(red_obs.keys()) != expected_ob_keys:
        raise ValueError(
            f"{context}.redaction_obligations must keep the three separate obligations "
            f"{sorted(expected_ob_keys)}, got {sorted(red_obs.keys())}."
        )
    for ob_key in (
        "standard_r_free_score_redaction",
        "r_sleep_score_and_holdout_redaction",
        "identifying_pdb_and_header_masking",
    ):
        top_ob = doc.get(ob_key)
        if not isinstance(top_ob, Mapping):
            raise ValueError(f"{context}.{ob_key} must be a mapping.")
        if top_ob != red_obs.get(ob_key):
            raise ValueError(
                f"{context}.{ob_key} does not match {context}.redaction_obligations[{ob_key!r}]."
            )
        if (
            validate_strict_bool(
                top_ob.get("passed"),
                field_name=f"{context}.{ob_key}.passed",
            )
            is not True
        ):
            raise ValueError(f"{context}.{ob_key}.passed must be True.")
        scopes = top_ob.get("checked_scopes")
        if (
            isinstance(scopes, (str, bytes))
            or not isinstance(scopes, Sequence)
            or len(scopes) == 0
        ):
            raise ValueError(
                f"{context}.{ob_key}.checked_scopes must be a non-empty sequence."
            )

    id_mask = doc["identifying_pdb_and_header_masking"]
    if (
        id_mask.get("unsupported_raw_byte_masking_status")
        != "unassessed_not_proven_from_hashes"
    ):
        raise ValueError(
            f"{context}.identifying_pdb_and_header_masking.unsupported_raw_byte_masking_status "
            "must be 'unassessed_not_proven_from_hashes'."
        )


_ASSESSOR_NEUTRAL_FORBIDDEN_MARKERS: tuple[str, ...] = (
    "human",
    "u13",
    "arm1",
    "arm2",
    "arm3",
    "toolkit",
    "budget",
    "7200",
    "pending_human_session",
    *RSLEEP_COMPARATIVE_HUMAN_ARM_IDS,
    *RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS,
    *HUMAN_ALLOWED_TOOLKIT,
)


def _build_verified_projection_fingerprint_allowlist(
    rebuilt_packet: Mapping[str, Any],
    *,
    packet_sha_field: str,
    alias_fields: Sequence[str],
    declared_self_consistent_packet_sha256: str | None = None,
) -> dict[tuple[str | int, ...], frozenset[str]]:
    allowlist: dict[tuple[str | int, ...], frozenset[str]] = {
        ("starting_model_sha256",): frozenset(
            {str(rebuilt_packet["starting_model_sha256"])}
        ),
        ("common_analysis_derivative_mtz_sha256",): frozenset(
            {str(rebuilt_packet["common_analysis_derivative_mtz_sha256"])}
        ),
        ("allowed_restraints_digest_sha256",): frozenset(
            {str(rebuilt_packet["allowed_restraints_digest_sha256"])}
        ),
    }
    for idx, art in enumerate(rebuilt_packet.get("artifacts", ())):
        if isinstance(art, Mapping) and isinstance(art.get("sha256"), str):
            allowlist[("artifacts", idx, "sha256")] = frozenset(
                {str(art["sha256"])}
            )
    for idx, rest in enumerate(rebuilt_packet.get("allowed_restraints", ())):
        if isinstance(rest, Mapping) and isinstance(rest.get("sha256"), str):
            allowlist[("allowed_restraints", idx, "sha256")] = frozenset(
                {str(rest["sha256"])}
            )
    pkt_shas: set[str] = set()
    if isinstance(rebuilt_packet.get(packet_sha_field), str):
        pkt_shas.add(str(rebuilt_packet[packet_sha_field]))
    if declared_self_consistent_packet_sha256 is not None:
        pkt_shas.add(declared_self_consistent_packet_sha256)
    if pkt_shas:
        allowlist[(packet_sha_field,)] = frozenset(pkt_shas)
    for alias_field in alias_fields:
        if isinstance(rebuilt_packet.get(alias_field), str):
            allowlist[(alias_field,)] = frozenset(
                {str(rebuilt_packet[alias_field])}
            )
    return allowlist


def _screen_executor_packet_content(
    executor_doc: Mapping[str, Any],
    *,
    refiner_ids: Sequence[str],
    trajectory_id: str,
    repeat_of: str | None,
    frozen_input_bundle_sha256: str,
    forbidden_identity_tokens: Sequence[str] = (),
    assessor_alias_tokens: Sequence[str] = (),
    private_exact_digests: Sequence[str] = (),
    allowed_fingerprint_values_by_path: (
        Mapping[tuple[str | int, ...], frozenset[str]] | None
    ) = None,
    forbidden_accessions_upper: set[str],
    context: str,
) -> None:
    exec_substring_tokens: list[str] = [
        *forbidden_identity_tokens,
        *assessor_alias_tokens,
        *refiner_ids,
        trajectory_id,
    ]
    if repeat_of is not None:
        exec_substring_tokens.append(repeat_of)
    _screen_no_leaked_tokens_in_value(
        executor_doc,
        forbidden_accessions_upper=forbidden_accessions_upper,
        forbidden_tokens=(),
        forbidden_substring_tokens=exec_substring_tokens,
        forbidden_exact_strings=(
            frozen_input_bundle_sha256,
            *private_exact_digests,
        ),
        allowed_fingerprint_values_by_path=(
            allowed_fingerprint_values_by_path
        ),
        forbid_role_tokens=False,
        context=context,
    )

    exec_forbidden_tokens: list[str] = [
        *refiner_ids,
        trajectory_id,
        *RSLEEP_COMPARATIVE_HUMAN_ARM_IDS,
        *RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS,
    ]
    if repeat_of is not None:
        exec_forbidden_tokens.append(repeat_of)
    _screen_no_leaked_tokens_in_value(
        {
            k: v
            for k, v in executor_doc.items()
            if k not in ("epistemic_limits_note", "stage3_status", "schema")
        },
        forbidden_accessions_upper=set(),
        forbidden_tokens=exec_forbidden_tokens,
        forbidden_substring_tokens=(),
        forbidden_exact_strings=(),
        allowed_fingerprint_values_by_path=(
            allowed_fingerprint_values_by_path
        ),
        forbid_role_tokens=True,
        context=context,
    )


def _screen_assessor_packet_content(
    assessor_doc: Mapping[str, Any],
    *,
    session_id: str,
    trajectory_id: str,
    executor_packet_id: str,
    refiner_ids: Sequence[str],
    arm_id: str,
    repeat_of: str | None,
    frozen_input_bundle_sha256: str,
    forbidden_identity_tokens: Sequence[str] = (),
    executor_alias_tokens: Sequence[str] = (),
    private_exact_digests: Sequence[str] = (),
    allowed_fingerprint_values_by_path: (
        Mapping[tuple[str | int, ...], frozenset[str]] | None
    ) = None,
    forbidden_accessions_upper: set[str],
    context: str,
) -> None:
    assessor_forbidden_tokens: list[str] = [
        session_id,
        trajectory_id,
        executor_packet_id,
        *refiner_ids,
        arm_id,
        *_ASSESSOR_NEUTRAL_FORBIDDEN_MARKERS,
    ]
    if repeat_of is not None:
        assessor_forbidden_tokens.append(repeat_of)
    assessor_substring_tokens: list[str] = [
        *forbidden_identity_tokens,
        session_id,
        trajectory_id,
        executor_packet_id,
        *executor_alias_tokens,
        *refiner_ids,
    ]
    if repeat_of is not None:
        assessor_substring_tokens.append(repeat_of)
    _screen_no_leaked_tokens_in_value(
        assessor_doc,
        forbidden_accessions_upper=forbidden_accessions_upper,
        forbidden_tokens=assessor_forbidden_tokens,
        forbidden_substring_tokens=assessor_substring_tokens,
        forbidden_exact_strings=(
            frozen_input_bundle_sha256,
            *private_exact_digests,
        ),
        allowed_fingerprint_values_by_path=(
            allowed_fingerprint_values_by_path
        ),
        forbid_role_tokens=True,
        context=context,
    )


_IDENTITY_AUTHORITY_TOP_KEYS: frozenset[str] = frozenset(
    {"schema", "synthetic_fixture", "targets", "refiners"}
)
_IDENTITY_AUTHORITY_TARGET_KEYS: frozenset[str] = frozenset(
    {"target_id", "known_labels", "pdb_accessions"}
)
_IDENTITY_AUTHORITY_REFINER_KEYS: frozenset[str] = frozenset(
    {"refiner_id", "known_labels"}
)


def _validate_non_empty_unique_label_sequence(
    raw_labels: Any,
    *,
    field_name: str,
) -> list[str]:
    if (
        isinstance(raw_labels, (str, bytes, bytearray, Mapping))
        or not isinstance(raw_labels, Sequence)
        or len(raw_labels) == 0
    ):
        raise ValueError(
            f"{field_name} must be a non-empty sequence of non-empty strings."
        )
    out: list[str] = []
    seen_folded: set[str] = set()
    for idx, raw_lbl in enumerate(raw_labels):
        checked = validate_non_empty_str(
            raw_lbl,
            field_name=f"{field_name}[{idx}]",
        )
        folded = checked.casefold()
        if folded in seen_folded:
            raise ValueError(
                f"{field_name} contains duplicate or case-aliased label {checked!r}."
            )
        seen_folded.add(folded)
        out.append(checked)
    return out


def _validate_unique_pdb_accession_sequence(
    raw_accessions: Any,
    *,
    field_name: str,
) -> list[str]:
    if isinstance(raw_accessions, (str, bytes, bytearray, Mapping)) or not isinstance(
        raw_accessions, Sequence
    ):
        raise ValueError(
            f"{field_name} must be a sequence of 4-character PDB accessions "
            "(an explicit empty list/tuple is allowed when none are declared)."
        )
    out: list[str] = []
    seen_upper: set[str] = set()
    for idx, raw_acc in enumerate(raw_accessions):
        checked = validate_pdb_accession(
            raw_acc,
            field_name=f"{field_name}[{idx}]",
        )
        if checked in seen_upper:
            raise ValueError(
                f"{field_name} contains duplicate or case-aliased PDB accession {raw_acc!r}."
            )
        seen_upper.add(checked)
        out.append(checked)
    return out


def _validate_and_derive_human_identity_authority(
    independent_identity_authority: bytes | Mapping[str, Any],
    *,
    verified_allocation_contract: Mapping[str, Any],
    expected_identity_authority_sha256: str | None = None,
    supplementary_forbidden_pdb_accessions: Sequence[str] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Validate a Custodian-private independent identity authority against a verified allocation contract and derive the complete identity denylist (#1585 / Task 3386).

    Source-pin convention:
    - When ``independent_identity_authority`` is raw UTF-8 JSON ``bytes``,
      ``identity_authority_source_sha256`` is the SHA-256 of the actual supplied bytes
      (parsed via ``parse_strict_json_bytes`` with duplicate-key rejection), and
      ``private_source_json_text`` stores the exact UTF-8 JSON text.
    - When ``independent_identity_authority`` is a ``Mapping``,
      ``identity_authority_source_sha256`` is the SHA-256 of ``canonical_json_bytes(raw_doc)``,
      and ``private_source_json_text`` stores that canonical UTF-8 JSON text.
    - ``expected_identity_authority_sha256`` (when supplied) pins
      ``identity_authority_source_sha256``.
    - ``identity_authority_normalized_sha256`` is computed separately over the normalized
      canonical authority mapping (format-independent content digest for downstream alias HMAC
      derivation).
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="_validate_and_derive_human_identity_authority",
    )
    if (
        not isinstance(verified_allocation_contract, Mapping)
        or verified_allocation_contract.get("schema") != HUMAN_ALLOCATION_CONTRACT_SCHEMA
    ):
        raise ValueError(
            "verified_allocation_contract must be a verified private human allocation contract "
            f"with schema {HUMAN_ALLOCATION_CONTRACT_SCHEMA!r}."
        )

    raw_verified_targets = verified_allocation_contract.get("verified_targets")
    raw_verified_refiners = verified_allocation_contract.get("refiner_ids")
    raw_refiner_qualifications = verified_allocation_contract.get(
        "refiner_qualifications"
    )
    raw_verified_sessions = verified_allocation_contract.get("verified_sessions")
    raw_schedules_by_tid = verified_allocation_contract.get("schedules_by_target_id")
    if (
        not isinstance(raw_verified_targets, Sequence)
        or len(raw_verified_targets) == 0
        or not isinstance(raw_verified_refiners, Sequence)
        or len(raw_verified_refiners) == 0
        or isinstance(raw_refiner_qualifications, (str, bytes, bytearray, Mapping))
        or not isinstance(raw_refiner_qualifications, Sequence)
        or len(raw_refiner_qualifications) == 0
        or not isinstance(raw_verified_sessions, Sequence)
        or len(raw_verified_sessions) == 0
        or not isinstance(raw_schedules_by_tid, Mapping)
        or len(raw_schedules_by_tid) == 0
    ):
        raise ValueError(
            "verified_allocation_contract is missing required verified_targets, refiner_ids, "
            "refiner_qualifications, verified_sessions, or schedules_by_target_id."
        )

    expected_target_ids: list[str] = [
        validate_non_empty_str(
            t.get("target_id") if isinstance(t, Mapping) else None,
            field_name="verified_allocation_contract.verified_targets[].target_id",
        )
        for t in raw_verified_targets
    ]
    expected_refiner_ids: list[str] = [
        validate_non_empty_str(
            r,
            field_name="verified_allocation_contract.refiner_ids[]",
        )
        for r in raw_verified_refiners
    ]
    expected_target_id_set = set(expected_target_ids)
    expected_refiner_id_set = set(expected_refiner_ids)

    refiner_attestation_ids_by_folded: dict[str, str] = {}
    for q_idx, q_rec in enumerate(raw_refiner_qualifications):
        if not isinstance(q_rec, Mapping):
            raise ValueError(
                f"verified_allocation_contract.refiner_qualifications[{q_idx}] must be a mapping."
            )
        att_id = validate_non_empty_str(
            q_rec.get("attestation_id"),
            field_name=(
                f"verified_allocation_contract.refiner_qualifications[{q_idx}].attestation_id"
            ),
        )
        folded_att = att_id.casefold()
        if folded_att not in refiner_attestation_ids_by_folded:
            refiner_attestation_ids_by_folded[folded_att] = att_id
    sorted_refiner_attestation_ids = [
        refiner_attestation_ids_by_folded[k]
        for k in sorted(refiner_attestation_ids_by_folded)
    ]

    if isinstance(independent_identity_authority, bytes):
        source_carrier_kind = "raw_utf8_json_bytes"
        raw_carrier_bytes = bytes(independent_identity_authority)
        identity_authority_source_sha256 = sha256_bytes(
            raw_carrier_bytes,
            field_name="independent_identity_authority",
        )
        raw_doc: dict[str, Any] = parse_strict_json_bytes(
            raw_carrier_bytes,
            field_name="independent_identity_authority",
        )
        private_source_json_text = raw_carrier_bytes.decode("utf-8")
    elif isinstance(independent_identity_authority, Mapping):
        source_carrier_kind = "mapping_canonical_json_bytes"
        raw_doc = copy.deepcopy(dict(independent_identity_authority))
        _assert_no_forged_human_claims(
            raw_doc,
            context="independent_identity_authority",
        )
        raw_carrier_bytes = canonical_json_bytes(raw_doc)
        identity_authority_source_sha256 = sha256_bytes(
            raw_carrier_bytes,
            field_name="independent_identity_authority",
        )
        private_source_json_text = raw_carrier_bytes.decode("utf-8")
    else:
        raise ValueError(
            "independent_identity_authority must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(independent_identity_authority).__name__}."
        )

    verify_optional_expected_sha256(
        identity_authority_source_sha256,
        expected_identity_authority_sha256,
        field_name="identity_authority_source_sha256",
    )

    _assert_no_forged_human_claims(
        raw_doc,
        context="independent_identity_authority",
    )

    unknown_top = sorted(set(raw_doc.keys()) - _IDENTITY_AUTHORITY_TOP_KEYS)
    if unknown_top:
        raise ValueError(
            f"independent_identity_authority contains unsupported field(s): {unknown_top}."
        )
    missing_top = sorted(_IDENTITY_AUTHORITY_TOP_KEYS - set(raw_doc.keys()))
    if missing_top:
        raise ValueError(
            f"independent_identity_authority is missing required field(s): {missing_top}."
        )

    if raw_doc.get("schema") != HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA:
        raise ValueError(
            "independent_identity_authority.schema must be "
            f"{HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA!r}, got {raw_doc.get('schema')!r}."
        )
    if (
        validate_strict_bool(
            raw_doc.get("synthetic_fixture"),
            field_name="independent_identity_authority.synthetic_fixture",
        )
        is not True
    ):
        raise ValueError(
            "independent_identity_authority.synthetic_fixture must be True."
        )

    raw_targets = raw_doc.get("targets")
    if isinstance(raw_targets, (str, bytes, bytearray, Mapping)) or not isinstance(
        raw_targets, Sequence
    ):
        raise ValueError(
            "independent_identity_authority.targets must be a sequence of target mappings."
        )

    normalized_targets_by_id: dict[str, dict[str, Any]] = {}
    seen_target_folded: set[str] = set()
    all_target_labels: list[str] = []
    all_pdb_accessions_set: set[str] = _normalize_forbidden_pdb_accessions(
        supplementary_forbidden_pdb_accessions
    )

    for idx, raw_t in enumerate(raw_targets):
        t_ctx = f"independent_identity_authority.targets[{idx}]"
        if not isinstance(raw_t, Mapping):
            raise ValueError(f"{t_ctx} must be a mapping.")
        _assert_no_forged_human_claims(raw_t, context=t_ctx)
        unknown_t = sorted(set(raw_t.keys()) - _IDENTITY_AUTHORITY_TARGET_KEYS)
        if unknown_t:
            raise ValueError(f"{t_ctx} contains unsupported field(s): {unknown_t}.")
        missing_t = sorted(_IDENTITY_AUTHORITY_TARGET_KEYS - set(raw_t.keys()))
        if missing_t:
            raise ValueError(f"{t_ctx} is missing required field(s): {missing_t}.")

        tid = _validate_custody_safe_id(
            raw_t.get("target_id"),
            field_name=f"{t_ctx}.target_id",
            forbid_raw_pdb_accession=True,
        )
        if tid in normalized_targets_by_id or tid.casefold() in seen_target_folded:
            raise ValueError(
                f"{t_ctx}.target_id {tid!r} is duplicated or case-aliased."
            )
        seen_target_folded.add(tid.casefold())

        known_labels = _validate_non_empty_unique_label_sequence(
            raw_t.get("known_labels"),
            field_name=f"{t_ctx}.known_labels",
        )
        pdb_accessions = _validate_unique_pdb_accession_sequence(
            raw_t.get("pdb_accessions"),
            field_name=f"{t_ctx}.pdb_accessions",
        )
        normalized_targets_by_id[tid] = {
            "target_id": tid,
            "known_labels": known_labels,
            "pdb_accessions": pdb_accessions,
        }
        all_target_labels.extend(known_labels)
        all_pdb_accessions_set.update(pdb_accessions)

    if set(normalized_targets_by_id.keys()) != expected_target_id_set:
        missing_tids = sorted(
            expected_target_id_set - set(normalized_targets_by_id.keys())
        )
        extra_tids = sorted(
            set(normalized_targets_by_id.keys()) - expected_target_id_set
        )
        raise ValueError(
            "independent_identity_authority.targets must cover the exact verified "
            f"allocation target_id set (missing={missing_tids}, extra={extra_tids})."
        )

    raw_refiners = raw_doc.get("refiners")
    if isinstance(raw_refiners, (str, bytes, bytearray, Mapping)) or not isinstance(
        raw_refiners, Sequence
    ):
        raise ValueError(
            "independent_identity_authority.refiners must be a sequence of refiner mappings."
        )

    normalized_refiners_by_id: dict[str, dict[str, Any]] = {}
    seen_refiner_folded: set[str] = set()
    all_refiner_labels: list[str] = []

    for idx, raw_r in enumerate(raw_refiners):
        r_ctx = f"independent_identity_authority.refiners[{idx}]"
        if not isinstance(raw_r, Mapping):
            raise ValueError(f"{r_ctx} must be a mapping.")
        _assert_no_forged_human_claims(raw_r, context=r_ctx)
        unknown_r = sorted(set(raw_r.keys()) - _IDENTITY_AUTHORITY_REFINER_KEYS)
        if unknown_r:
            raise ValueError(f"{r_ctx} contains unsupported field(s): {unknown_r}.")
        missing_r = sorted(_IDENTITY_AUTHORITY_REFINER_KEYS - set(raw_r.keys()))
        if missing_r:
            raise ValueError(f"{r_ctx} is missing required field(s): {missing_r}.")

        rid = _validate_custody_safe_id(
            raw_r.get("refiner_id"),
            field_name=f"{r_ctx}.refiner_id",
            forbid_raw_pdb_accession=True,
        )
        if rid in normalized_refiners_by_id or rid.casefold() in seen_refiner_folded:
            raise ValueError(
                f"{r_ctx}.refiner_id {rid!r} is duplicated or case-aliased."
            )
        seen_refiner_folded.add(rid.casefold())

        r_labels = _validate_non_empty_unique_label_sequence(
            raw_r.get("known_labels"),
            field_name=f"{r_ctx}.known_labels",
        )
        normalized_refiners_by_id[rid] = {
            "refiner_id": rid,
            "known_labels": r_labels,
        }
        all_refiner_labels.extend(r_labels)

    if set(normalized_refiners_by_id.keys()) != expected_refiner_id_set:
        missing_rids = sorted(
            expected_refiner_id_set - set(normalized_refiners_by_id.keys())
        )
        extra_rids = sorted(
            set(normalized_refiners_by_id.keys()) - expected_refiner_id_set
        )
        raise ValueError(
            "independent_identity_authority.refiners must cover the exact verified "
            f"allocation refiner_id set (missing={missing_rids}, extra={extra_rids})."
        )

    normalized_identity_authority: dict[str, Any] = {
        "schema": HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA,
        "synthetic_fixture": True,
        "targets": [
            copy.deepcopy(normalized_targets_by_id[tid])
            for tid in sorted(normalized_targets_by_id)
        ],
        "refiners": [
            copy.deepcopy(normalized_refiners_by_id[rid])
            for rid in sorted(normalized_refiners_by_id)
        ],
    }
    identity_authority_normalized_sha256 = canonical_json_sha256(
        normalized_identity_authority
    )

    # Derive complete private identity denylist across authority, allocation, and all comparative schedules
    session_ids_set: set[str] = set()
    repeat_of_ids_set: set[str] = set()
    track_ids_set: set[str] = set()
    human_trajectory_ids_set: set[str] = set()
    computational_trajectory_ids_set: set[str] = set()
    all_scheduled_trajectory_ids_set: set[str] = set()

    default_track = verified_allocation_contract.get("default_track_id")
    if isinstance(default_track, str) and default_track:
        track_ids_set.add(default_track)

    for t in raw_verified_targets:
        if isinstance(t, Mapping):
            t_track = t.get("track_id")
            if isinstance(t_track, str) and t_track:
                track_ids_set.add(t_track)

    for sess in raw_verified_sessions:
        if not isinstance(sess, Mapping):
            raise ValueError(
                "verified_allocation_contract.verified_sessions entry must be a mapping."
            )
        sid = validate_non_empty_str(
            sess.get("session_id"),
            field_name="verified_allocation_contract.verified_sessions[].session_id",
        )
        session_ids_set.add(sid)
        s_traj = validate_non_empty_str(
            sess.get("trajectory_id"),
            field_name="verified_allocation_contract.verified_sessions[].trajectory_id",
        )
        human_trajectory_ids_set.add(s_traj)
        all_scheduled_trajectory_ids_set.add(s_traj)
        s_track = validate_non_empty_str(
            sess.get("track_id"),
            field_name="verified_allocation_contract.verified_sessions[].track_id",
        )
        track_ids_set.add(s_track)
        rep_of = sess.get("repeat_of")
        if rep_of is not None:
            repeat_of_ids_set.add(
                validate_non_empty_str(
                    rep_of,
                    field_name="verified_allocation_contract.verified_sessions[].repeat_of",
                )
            )

    for tid in sorted(expected_target_id_set):
        if tid not in raw_schedules_by_tid:
            raise ValueError(
                f"verified_allocation_contract.schedules_by_target_id is missing target {tid!r}."
            )
        sched_doc = raw_schedules_by_tid[tid]
        if not isinstance(sched_doc, Mapping) or not isinstance(
            sched_doc.get("entries"), Sequence
        ):
            raise ValueError(
                f"verified_allocation_contract.schedules_by_target_id[{tid!r}] must be a schedule mapping."
            )
        for entry in sched_doc["entries"]:
            if not isinstance(entry, Mapping):
                raise ValueError(
                    f"verified_allocation_contract.schedules_by_target_id[{tid!r}].entries[] must be a mapping."
                )
            e_traj = validate_non_empty_str(
                entry.get("trajectory_id"),
                field_name=f"schedules_by_target_id[{tid}].entries[].trajectory_id",
            )
            all_scheduled_trajectory_ids_set.add(e_traj)
            e_arm = entry.get("arm_id")
            if e_arm in RSLEEP_COMPARATIVE_HUMAN_ARM_IDS:
                human_trajectory_ids_set.add(e_traj)
            else:
                computational_trajectory_ids_set.add(e_traj)
            e_track = entry.get("track_id")
            if isinstance(e_track, str) and e_track:
                track_ids_set.add(e_track)
            e_sess = entry.get("session_id")
            if isinstance(e_sess, str) and e_sess:
                session_ids_set.add(e_sess)

    sorted_pdb_accessions = sorted(all_pdb_accessions_set)
    target_labels_by_folded: dict[str, str] = {}
    for lbl in sorted(all_target_labels, key=lambda s: (s.casefold(), s)):
        folded_lbl = lbl.casefold()
        if folded_lbl not in target_labels_by_folded:
            target_labels_by_folded[folded_lbl] = lbl
    sorted_target_labels = [
        target_labels_by_folded[k] for k in sorted(target_labels_by_folded)
    ]

    refiner_labels_by_folded: dict[str, str] = {}
    for lbl in sorted(all_refiner_labels, key=lambda s: (s.casefold(), s)):
        folded_lbl = lbl.casefold()
        if folded_lbl not in refiner_labels_by_folded:
            refiner_labels_by_folded[folded_lbl] = lbl
    sorted_refiner_labels = [
        refiner_labels_by_folded[k] for k in sorted(refiner_labels_by_folded)
    ]

    sorted_session_ids = sorted(session_ids_set)
    sorted_repeat_of_ids = sorted(repeat_of_ids_set)
    sorted_track_ids = sorted(track_ids_set)
    sorted_all_trajectory_ids = sorted(all_scheduled_trajectory_ids_set)
    sorted_comp_trajectory_ids = sorted(computational_trajectory_ids_set)
    sorted_human_trajectory_ids = sorted(human_trajectory_ids_set)
    sorted_identity_authority_digests = sorted(
        {
            identity_authority_source_sha256,
            identity_authority_normalized_sha256,
        }
    )

    combined_tokens_by_folded: dict[str, str] = {}
    for token_group in (
        sorted_target_labels,
        sorted_refiner_labels,
        sorted_pdb_accessions,
        sorted(expected_target_id_set),
        sorted(expected_refiner_id_set),
        sorted_refiner_attestation_ids,
        sorted_session_ids,
        sorted_repeat_of_ids,
        sorted_track_ids,
        sorted_all_trajectory_ids,
        sorted_identity_authority_digests,
    ):
        for tok in token_group:
            folded_tok = tok.casefold()
            if folded_tok not in combined_tokens_by_folded:
                combined_tokens_by_folded[folded_tok] = tok

    sorted_all_forbidden_tokens = [
        combined_tokens_by_folded[k] for k in sorted(combined_tokens_by_folded)
    ]

    return {
        "schema": HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA,
        "synthetic_fixture": True,
        "source_carrier_kind": source_carrier_kind,
        "identity_authority_source_sha256": identity_authority_source_sha256,
        "identity_authority_normalized_sha256": identity_authority_normalized_sha256,
        "private_source_json_text": private_source_json_text,
        "normalized_identity_authority": normalized_identity_authority,
        "targets_by_id": normalized_targets_by_id,
        "refiners_by_id": normalized_refiners_by_id,
        "derived_forbidden_pdb_accessions": sorted_pdb_accessions,
        "derived_target_known_labels": sorted_target_labels,
        "derived_refiner_known_labels": sorted_refiner_labels,
        "derived_allocation_target_ids": sorted(expected_target_id_set),
        "derived_allocation_refiner_ids": sorted(expected_refiner_id_set),
        "derived_refiner_qualification_attestation_ids": (
            sorted_refiner_attestation_ids
        ),
        "derived_allocation_session_ids": sorted_session_ids,
        "derived_allocation_repeat_of_session_ids": sorted_repeat_of_ids,
        "derived_allocation_track_ids": sorted_track_ids,
        "derived_scheduled_trajectory_ids": sorted_all_trajectory_ids,
        "derived_computational_trajectory_ids": sorted_comp_trajectory_ids,
        "derived_human_trajectory_ids": sorted_human_trajectory_ids,
        "derived_identity_authority_digests": (
            sorted_identity_authority_digests
        ),
        "derived_forbidden_identity_tokens": sorted_all_forbidden_tokens,
        "real_world_identity_or_anonymity_verified": False,
    }


validate_and_derive_human_identity_authority = (
    _validate_and_derive_human_identity_authority
)


def _assert_text_free_of_identity_denylist(
    text: str,
    *,
    normalized_tokens: Sequence[tuple[str, str]],
    artifact_label: str,
    carrier_kind: str,
) -> None:
    text_folded = text.casefold()
    for orig_tok, folded_tok in normalized_tokens:
        if folded_tok in text_folded:
            raise ValueError(
                f"artifact_identity_screening violation in {artifact_label} "
                f"({carrier_kind}): raw artifact text/metadata exposes forbidden "
                f"identity token {orig_tok!r}."
            )


_ARTIFACT_OPT_QUOTES_RE_FRAGMENT = r"[\x22\x27\x60\\]*"
_ARTIFACT_KEY_VAL_SEP_RE_FRAGMENT = (
    rf"(?:\s*{_ARTIFACT_OPT_QUOTES_RE_FRAGMENT}\s*[:=]\s*{_ARTIFACT_OPT_QUOTES_RE_FRAGMENT}\s*"
    rf"|\s*{_ARTIFACT_OPT_QUOTES_RE_FRAGMENT}\s+[_\s-]*{_ARTIFACT_OPT_QUOTES_RE_FRAGMENT}"
    rf"|[_\s-]+)"
)

_ARTIFACT_EXPLICIT_ARM_DISCLOSURE_RE = re.compile(
    rf"(?<![a-z0-9])(?:comparative[_\s-]*)?arm"
    rf"(?:(?:[_\s-]*id)?{_ARTIFACT_KEY_VAL_SEP_RE_FRAGMENT}|(?=[0-9]))"
    r"(?:1a|1b|3a|3b|3c|1|2|3)(?![a-z0-9])",
    re.IGNORECASE,
)

_ARTIFACT_TOOLKIT_OR_HUMAN_MARKER_RE = re.compile(
    rf"(?<![a-z0-9])(?:"
    r"pending[_\s-]+human[_\s-]+session"
    r"|allowed[_\s-]+toolkit"
    r"|phenix(?:\.|[_\s-]+)(?:xtriage|ready[_\s-]*set|refine|ligandfit|pdbtools)"
    r"|human"
    r"|u13"
    r"|coot"
    rf"|(?:wall[_\s-]*clock(?:[_\s-]*seconds)?|time[_\s-]*budget)\s*{_ARTIFACT_OPT_QUOTES_RE_FRAGMENT}\s*[:=]\s*{_ARTIFACT_OPT_QUOTES_RE_FRAGMENT}\s*7200"
    r")(?![a-z0-9])",
    re.IGNORECASE,
)

_ARTIFACT_ROLE_OR_PARTICIPATION_DISCLOSURE_RE = re.compile(
    rf"(?<![a-z0-9])(?:"
    r"primary[_\s-]+owner"
    r"|overlap[_\s-]+participant"
    r"|blinded[_\s-]+repeat"
    rf"|(?:session[_\s-]*)?role{_ARTIFACT_KEY_VAL_SEP_RE_FRAGMENT}"
    r"(?:primary(?:[_\s-]+owner)?|overlap(?:[_\s-]+participant)?|repeat|blinded[_\s-]+repeat)"
    rf"|participation(?:[_\s-]*kind)?{_ARTIFACT_KEY_VAL_SEP_RE_FRAGMENT}"
    r"(?:primary(?:[_\s-]+owner)?|overlap(?:[_\s-]+participant)?|repeat|blinded[_\s-]+repeat)"
    rf"|repeat_of(?:\s*{_ARTIFACT_OPT_QUOTES_RE_FRAGMENT}\s*[:=]\s*{_ARTIFACT_OPT_QUOTES_RE_FRAGMENT}\s*[a-z0-9_-]+)?"
    rf"|repeat[_\s-]+of\s*{_ARTIFACT_OPT_QUOTES_RE_FRAGMENT}\s*[:=]\s*{_ARTIFACT_OPT_QUOTES_RE_FRAGMENT}\s*[a-z0-9_-]+"
    r")(?![a-z0-9])",
    re.IGNORECASE,
)

_ARTIFACT_ALLOCATION_OR_TOOLKIT_DISCLOSURE_PATTERNS: tuple[
    tuple[str, re.Pattern[str]], ...
] = (
    ("comparative_arm_assignment", _ARTIFACT_EXPLICIT_ARM_DISCLOSURE_RE),
    ("toolkit_or_human_arm_marker", _ARTIFACT_TOOLKIT_OR_HUMAN_MARKER_RE),
    (
        "role_or_participation_assignment",
        _ARTIFACT_ROLE_OR_PARTICIPATION_DISCLOSURE_RE,
    ),
)

_CIF_ASSIGNMENT_TAG_SUFFIX_RE = re.compile(
    r"(?:arm(?:[_\s-]*id)?|role|participation(?:[_\s-]*kind)?|"
    r"repeat[_\s-]*of|wall[_\s-]*clock(?:[_\s-]*seconds)?|time[_\s-]*budget)\Z",
    re.IGNORECASE,
)

_CIF_PURE_NUMERIC_VALUE_RE = re.compile(
    r"\A[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?(?:\(\d+\))?\Z"
)

_CIF_DESCRIPTIVE_OR_METADATA_FIELDS: frozenset[str] = frozenset(
    {
        "details",
        "description",
        "name",
        "common_name",
        "systematic_name",
        "text",
        "comment",
        "comments",
        "note",
        "notes",
        "title",
        "synonym",
        "synonyms",
        "pdbx_synonyms",
        "method",
        "creation_method",
        "software",
        "program",
        "toolkit",
        "history",
        "remark",
        "remarks",
        "author",
        "authors",
        "status",
        "disposition",
        "panel",
        "track",
        "session",
        "trajectory",
        "summary",
        "keywords",
        "descriptor",
        "pdbx_descriptor",
    }
)

_CIF_SCIENTIFIC_IDENTIFIER_CATEGORIES: frozenset[str] = frozenset(
    {
        "_atom_site",
        "_atom_site_anisotrop",
        "_chem_comp",
        "_chem_comp_atom",
        "_chem_comp_bond",
        "_chem_comp_angle",
        "_chem_comp_tor",
        "_chem_comp_tor_value",
        "_chem_comp_chir",
        "_chem_comp_chir_atom",
        "_chem_comp_plane",
        "_chem_comp_plane_atom",
        "_chem_link",
        "_chem_link_bond",
        "_chem_link_angle",
        "_chem_link_tor",
        "_chem_link_chir",
        "_chem_link_plane",
        "_entity",
        "_entity_poly",
        "_entity_poly_seq",
        "_pdbx_poly_seq_scheme",
        "_pdbx_nonpoly_scheme",
        "_struct_asym",
        "_struct_conn",
        "_struct_site",
        "_struct_site_gen",
        "_atom_type",
    }
)

_CIF_SCIENTIFIC_IDENTIFIER_FIELDS: frozenset[str] = frozenset(
    {
        "id",
        "comp_id",
        "atom_id",
        "alt_atom_id",
        "atom_id_1",
        "atom_id_2",
        "atom_id_3",
        "atom_id_4",
        "atom_id_centre",
        "label_atom_id",
        "auth_atom_id",
        "label_alt_id",
        "label_comp_id",
        "auth_comp_id",
        "mon_id",
        "three_letter_code",
        "one_letter_code",
        "label_asym_id",
        "auth_asym_id",
        "asym_id",
        "label_entity_id",
        "entity_id",
        "label_seq_id",
        "auth_seq_id",
        "seq_id",
        "num",
        "pdbx_pdb_ins_code",
        "ins_code",
        "type_symbol",
        "symbol",
        "formula",
        "plane_id",
        "chir_id",
        "tor_id",
        "link_id",
        "group_pdb",
        "value_order",
        "volume_sign",
        "pdbx_stereo_config",
        "pdbx_aromatic_flag",
        "pdbx_leaving_atom_flag",
        "mon_nstd_flag",
        "ptnr1_label_atom_id",
        "ptnr2_label_atom_id",
        "ptnr1_auth_atom_id",
        "ptnr2_auth_atom_id",
        "ptnr1_label_comp_id",
        "ptnr2_label_comp_id",
        "ptnr1_auth_comp_id",
        "ptnr2_auth_comp_id",
        "ptnr1_label_asym_id",
        "ptnr2_label_asym_id",
        "ptnr1_auth_asym_id",
        "ptnr2_auth_asym_id",
    }
)

_CIF_SCIENTIFIC_IDENTIFIER_TOKEN_RE = re.compile(
    r"\A[A-Za-z0-9'*+-]{1,6}\Z"
)

_PDB_COORDINATE_RECORD_PREFIXES: tuple[str, ...] = (
    "ATOM  ",
    "HETATM",
    "ANISOU",
    "SIGATM",
    "SIGUIJ",
)

_PDB_FIXED_SCIENTIFIC_ID_SLOTS_BY_RECORD: dict[
    str, tuple[tuple[int, int], ...]
] = {
    "TER   ": ((17, 20), (21, 22)),
    "HET   ": ((7, 10), (12, 13)),
    "HETNAM": ((11, 14),),
    "HETSYN": ((11, 14),),
    "FORMUL": ((12, 15),),
    "SEQRES": ((11, 12), *((pos, pos + 3) for pos in range(19, 70, 4))),
    "MODRES": ((12, 15), (16, 17), (24, 27)),
    "LINK  ": ((12, 16), (17, 20), (21, 22), (42, 46), (47, 50), (51, 52)),
    "SSBOND": ((11, 14), (15, 16), (25, 28), (29, 30)),
    "CISPEP": ((11, 14), (15, 16), (25, 28), (29, 30)),
    "SITE  ": (
        (11, 14),
        (18, 21),
        (22, 23),
        (29, 32),
        (33, 34),
        (40, 43),
        (44, 45),
        (51, 54),
        (55, 56),
    ),
    "HELIX ": ((15, 18), (19, 20), (27, 30), (31, 32)),
    "SHEET ": (
        (17, 20),
        (21, 22),
        (28, 31),
        (32, 33),
        (45, 48),
        (49, 50),
        (60, 63),
        (64, 65),
    ),
}


def _is_pdb_or_cif_scientific_identifier_token(token: str) -> bool:
    if _CIF_SCIENTIFIC_IDENTIFIER_TOKEN_RE.fullmatch(token) is None:
        return False
    if token.casefold() in {"human", "coot"}:
        return False
    if _ARTIFACT_EXPLICIT_ARM_DISCLOSURE_RE.search(token) is not None:
        return False
    if _ARTIFACT_ROLE_OR_PARTICIPATION_DISCLOSURE_RE.search(token) is not None:
        return False
    return True


_CIF_PDBX_SCHEME_MONOMER_ALIAS_CATEGORIES: frozenset[str] = frozenset(
    {
        "_pdbx_nonpoly_scheme",
        "_pdbx_poly_seq_scheme",
    }
)

_CIF_PDBX_SCHEME_MONOMER_ALIAS_FIELDS: frozenset[str] = frozenset(
    {
        "pdb_mon_id",
        "auth_mon_id",
    }
)


def _is_cif_scientific_identifier_value(tag: str, val_str: str) -> bool:
    """Return True iff ``(tag, val_str)`` is an explicitly supported scientific identifier category+field and short identifier token (such as atom/comp ID ``U13``) rather than descriptive, unknown, or assignment metadata (#1583)."""
    tag_low = str(tag).strip().lower()
    category, sep, field = tag_low.partition(".")
    if sep != ".":
        return False
    if (
        _CIF_ASSIGNMENT_TAG_SUFFIX_RE.search(tag) is not None
        or field in _CIF_DESCRIPTIVE_OR_METADATA_FIELDS
    ):
        return False
    is_supported_sci_field = (
        category in _CIF_SCIENTIFIC_IDENTIFIER_CATEGORIES
        and field in _CIF_SCIENTIFIC_IDENTIFIER_FIELDS
    ) or (
        category in _CIF_PDBX_SCHEME_MONOMER_ALIAS_CATEGORIES
        and field in _CIF_PDBX_SCHEME_MONOMER_ALIAS_FIELDS
    )
    if not is_supported_sci_field:
        return False
    return _is_pdb_or_cif_scientific_identifier_token(val_str)


def _mask_pdb_fixed_column_scientific_identifiers(raw_line: str) -> str:
    """Mask validated fixed-column scientific component/residue/atom/chain identifiers on standard PDB records while preserving descriptive text and trailing columns (#1583)."""
    if len(raw_line) < 6:
        return raw_line
    rec_prefix = raw_line[:6]
    slots = _PDB_FIXED_SCIENTIFIC_ID_SLOTS_BY_RECORD.get(rec_prefix)
    if slots is None:
        return raw_line
    chars = list(raw_line)
    line_len = len(raw_line)
    for start, end in slots:
        if start >= line_len:
            continue
        eff_end = min(end, line_len)
        if start > 0 and raw_line[start - 1] != " ":
            continue
        if eff_end < line_len and raw_line[eff_end] != " ":
            continue
        slot_token = raw_line[start:eff_end].strip()
        if slot_token and _is_pdb_or_cif_scientific_identifier_token(slot_token):
            for idx in range(start, eff_end):
                chars[idx] = " "
    return "".join(chars)


def _first_non_comment_line_lower(text: str) -> str:
    """Return the lowercased first non-empty, non-``#``-comment line of ``text``."""
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        return stripped.lower()
    return ""


def _find_artifact_allocation_or_toolkit_disclosure(
    text: str,
) -> tuple[str, str] | None:
    """Return ``(disclosure_category, matched_marker)`` if ``text`` discloses arm, toolkit, or session role (#1583).

    Designed for descriptive metadata on delivered public artifacts so that:
    - Explicit arm assignments (``arm_id=2``, ``arm:2``, ``arm_2``, ``arm 2``, ``arm1``..``arm3``,
      ``arm=1a``..``3c``, and quoted JSON/key-value forms ``"arm_id": "2"``), human/U13/toolkit
      markers (``human``, ``U13``, ``Coot``, ``phenix.xtriage``, ``phenix.ready_set``,
      ``phenix.refine``, ``phenix.ligandfit``, ``phenix.pdbtools``, ``pending_human_session``),
      and explicit session role/participation markers (``role=primary``, ``role:overlap``,
      ``role=repeat``, ``"role": "primary"``, ``participation_kind=overlap``, ``primary_owner``,
      ``overlap_participant``, ``blinded_repeat``, ``repeat_of=...``) fail closed.
    - Bare scientific numbers (``2``, ``7200``), chain/atom/insertion identifiers (``1a`` without
      ``arm``), and benign scientific phrases (``primary amine``, ``repeat unit``,
      ``overlap integral``) remain admissible.
    """
    best_match: tuple[int, int, str, str] | None = None
    for pat_idx, (category, pattern) in enumerate(
        _ARTIFACT_ALLOCATION_OR_TOOLKIT_DISCLOSURE_PATTERNS
    ):
        m = pattern.search(text)
        if m is not None:
            candidate = (m.start(), pat_idx, category, m.group(0))
            if best_match is None or candidate[:2] < best_match[:2]:
                best_match = candidate
    if best_match is None:
        return None
    return best_match[2], best_match[3]


def _assert_text_free_of_allocation_or_toolkit_disclosure(
    text: str,
    *,
    artifact_label: str,
    carrier_kind: str,
) -> None:
    found = _find_artifact_allocation_or_toolkit_disclosure(text)
    if found is not None:
        category, matched_marker = found
        raise ValueError(
            f"artifact_identity_screening violation in {artifact_label} "
            f"({carrier_kind}): delivered artifact descriptive metadata exposes "
            f"forbidden {category} marker {matched_marker!r}."
        )


def _screen_pdb_text_for_allocation_or_toolkit_disclosure(
    model_text: str,
    *,
    artifact_label: str,
) -> None:
    """Screen non-coordinate PDB descriptive records (such as REMARK/header lines) while masking fixed-column scientific component/residue/atom IDs on standard records and skipping numeric ATOM/HETATM columns (#1583)."""
    for line_no, raw_line in enumerate(model_text.splitlines(), start=1):
        if raw_line.startswith(_PDB_COORDINATE_RECORD_PREFIXES):
            if len(raw_line) > 80 and raw_line[80:].strip():
                _assert_text_free_of_allocation_or_toolkit_disclosure(
                    raw_line[80:],
                    artifact_label=artifact_label,
                    carrier_kind=f"pdb_coordinate_trailing_text[line {line_no}]",
                )
            continue
        screened_line = _mask_pdb_fixed_column_scientific_identifiers(raw_line)
        _assert_text_free_of_allocation_or_toolkit_disclosure(
            screened_line,
            artifact_label=artifact_label,
            carrier_kind=f"pdb_descriptive_line[{line_no}]",
        )


def _screen_cif_block_for_allocation_or_toolkit_disclosure(
    block: gemmi.cif.Block,
    *,
    artifact_label: str,
    is_save_frame: bool = False,
) -> None:
    header_carrier = (
        f"cif_save_frame_header[{block.name}]"
        if is_save_frame
        else f"cif_data_block_header[{block.name}]"
    )
    _assert_text_free_of_allocation_or_toolkit_disclosure(
        str(block.name),
        artifact_label=artifact_label,
        carrier_kind=header_carrier,
    )
    for item in block:
        pair = item.pair
        if pair is not None:
            tag = str(pair[0])
            raw_val = str(pair[1])
            val_str = gemmi.cif.as_string(raw_val)
            _assert_text_free_of_allocation_or_toolkit_disclosure(
                tag,
                artifact_label=artifact_label,
                carrier_kind=f"cif_tag[{tag}]",
            )
            if (
                val_str not in {".", "?"}
                and _CIF_PURE_NUMERIC_VALUE_RE.fullmatch(val_str) is None
                and not _is_cif_scientific_identifier_value(tag, val_str)
            ):
                _assert_text_free_of_allocation_or_toolkit_disclosure(
                    val_str,
                    artifact_label=artifact_label,
                    carrier_kind=f"cif_tag_value[{tag}]",
                )
            if _CIF_ASSIGNMENT_TAG_SUFFIX_RE.search(tag) is not None:
                _assert_text_free_of_allocation_or_toolkit_disclosure(
                    f"{tag}={val_str.strip()}",
                    artifact_label=artifact_label,
                    carrier_kind=f"cif_tag_value[{tag}]",
                )
        loop = item.loop
        if loop is not None:
            tags = [str(t) for t in loop.tags]
            assignment_col_indices: list[tuple[int, str]] = []
            for col_idx, tag in enumerate(tags):
                _assert_text_free_of_allocation_or_toolkit_disclosure(
                    tag,
                    artifact_label=artifact_label,
                    carrier_kind=f"cif_loop_tag[{tag}]",
                )
                if _CIF_ASSIGNMENT_TAG_SUFFIX_RE.search(tag) is not None:
                    assignment_col_indices.append((col_idx, tag))
            width = len(tags)
            if width > 0:
                vals = loop.values
                for val_idx, raw_cell in enumerate(vals):
                    col_idx = val_idx % width
                    tag = tags[col_idx]
                    cell_str = gemmi.cif.as_string(str(raw_cell))
                    if (
                        cell_str not in {".", "?"}
                        and _CIF_PURE_NUMERIC_VALUE_RE.fullmatch(cell_str) is None
                        and not _is_cif_scientific_identifier_value(tag, cell_str)
                    ):
                        _assert_text_free_of_allocation_or_toolkit_disclosure(
                            cell_str,
                            artifact_label=artifact_label,
                            carrier_kind=f"cif_loop_value[{tag}]",
                        )
                if assignment_col_indices:
                    row_count = len(vals) // width
                    for row_idx in range(row_count):
                        row_base = row_idx * width
                        for col_idx, tag in assignment_col_indices:
                            cell_str = gemmi.cif.as_string(
                                str(vals[row_base + col_idx])
                            )
                            _assert_text_free_of_allocation_or_toolkit_disclosure(
                                f"{tag}={cell_str.strip()}",
                                artifact_label=artifact_label,
                                carrier_kind=f"cif_loop_value[{tag}]",
                            )
        frame = item.frame
        if frame is not None:
            _screen_cif_block_for_allocation_or_toolkit_disclosure(
                frame,
                artifact_label=artifact_label,
                is_save_frame=True,
            )


def _screen_cif_text_for_allocation_or_toolkit_disclosure(
    cif_text: str,
    *,
    artifact_label: str,
) -> None:
    """Screen CIF comments, data_/save_ headers, tags, and descriptive values for arm/toolkit/role disclosure (#1583)."""
    for line_no, raw_line in enumerate(cif_text.splitlines(), start=1):
        comment_match = re.search(r"(?:^|(?<=\s))#(.*)$", raw_line)
        if comment_match is not None:
            _assert_text_free_of_allocation_or_toolkit_disclosure(
                comment_match.group(1),
                artifact_label=artifact_label,
                carrier_kind=f"cif_comment_line[{line_no}]",
            )
    try:
        parsed_doc = gemmi.cif.read_string(cif_text)
    except (ValueError, RuntimeError):
        parsed_doc = None
    if parsed_doc is not None and len(parsed_doc) > 0:
        for block in parsed_doc:
            _screen_cif_block_for_allocation_or_toolkit_disclosure(
                block,
                artifact_label=artifact_label,
                is_save_frame=False,
            )
        return
    non_comment_lines: list[str] = []
    for line_no, raw_line in enumerate(cif_text.splitlines(), start=1):
        _assert_text_free_of_allocation_or_toolkit_disclosure(
            raw_line,
            artifact_label=artifact_label,
            carrier_kind=f"utf8_cif_line[{line_no}]",
        )
        code_part = re.sub(r"(?:^|(?<=\s))#.*$", "", raw_line).strip()
        if code_part:
            non_comment_lines.append(code_part)
    if non_comment_lines:
        _assert_text_free_of_allocation_or_toolkit_disclosure(
            " ".join(non_comment_lines),
            artifact_label=artifact_label,
            carrier_kind="utf8_cif_text",
        )


def _screen_delivered_artifacts_against_identity_denylist(
    *,
    common_analysis_derivative_bytes: bytes,
    starting_model_bytes: bytes,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None = None,
    forbidden_identity_tokens: Sequence[str],
    forbidden_pdb_accessions: Sequence[str] | None = None,
    starting_model_relpath: str = "starting_model",
    common_analysis_derivative_relpath: str = "common_analysis_derivative.mtz",
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Screen delivered starting-model, restraint CIF, and derivative MTZ textual metadata against the derived identity denylist (#1586 / Task 3386) and contextual arm/toolkit/role disclosure (#1583).

    - Starting-model and restraint CIF artifacts are decoded as strict UTF-8 and scanned
      across their full original text (including PDB ``REMARK`` lines, CIF ``#`` comments,
      quoted string values, ``data_`` block headers, and ``save_`` frame headers) using
      explicit case-insensitive substring matching against ``forbidden_identity_tokens`` and
      ``forbidden_pdb_accessions``.
    - Descriptive metadata in starting models (non-coordinate PDB lines or CIF comments/headers/values),
      restraint CIFs, and decoded MTZ headers/datasets/columns are additionally screened for
      explicit comparative arm assignments (``arm_id=2``, ``arm:2``, ``arm_2``, ``arm1``..``arm3``,
      ``arm=1a``..``3c``, ``"arm_id": "2"``), human/U13/toolkit markers (``human``, ``U13``, ``Coot``,
      ``phenix.xtriage``, ``phenix.ready_set``, ``phenix.refine``, ``phenix.ligandfit``,
      ``phenix.pdbtools``, ``pending_human_session``), and explicit session role/participation
      markers (``role=primary``, ``"role": "primary"``, ``participation_kind=overlap``,
      ``primary_owner``, ``overlap_participant``, ``blinded_repeat``, ``repeat_of=...``) without
      matching bare scientific numbers (``2``, ``7200``), scientific CIF atom/component
      identifiers (such as ``U13`` or ``1a`` in coordinate/restraint identifier columns), or
      benign scientific terms (``primary amine``, ``repeat unit``, ``overlap integral``).
    - ``common_analysis_derivative_bytes`` is decoded via
      ``_extract_and_validate_mtz_transform_metadata`` from ``phenix_stage3_rsleep``, and
      every raw header card in ``meta["headers"]`` plus parsed textual dataset names
      (``project_name``, ``crystal_name``, ``dataset_name`` in ``meta["datasets_by_id"]``),
      column labels (``label`` in ``meta["columns"]``), and ``shlex``-unquoted header tokens
      are screened without decoding binary32 reflection words as text.
    """
    _reject_extra_kwargs(
        extra_kwargs,
        context="_screen_delivered_artifacts_against_identity_denylist",
    )
    if (
        isinstance(forbidden_identity_tokens, (str, bytes, bytearray, Mapping))
        or not isinstance(forbidden_identity_tokens, Sequence)
        or len(forbidden_identity_tokens) == 0
    ):
        raise ValueError(
            "forbidden_identity_tokens must be a non-empty sequence of non-empty strings."
        )

    normalized_accessions = sorted(
        _normalize_forbidden_pdb_accessions(forbidden_pdb_accessions)
    )
    seen_token_folded: dict[str, str] = {}
    for idx, raw_tok in enumerate(forbidden_identity_tokens):
        checked_tok = validate_non_empty_str(
            raw_tok,
            field_name=f"forbidden_identity_tokens[{idx}]",
        )
        folded_tok = checked_tok.casefold()
        if folded_tok not in seen_token_folded:
            seen_token_folded[folded_tok] = checked_tok
    for acc in normalized_accessions:
        folded_acc = acc.casefold()
        if folded_acc not in seen_token_folded:
            seen_token_folded[folded_acc] = acc

    normalized_token_pairs: list[tuple[str, str]] = [
        (seen_token_folded[k], k) for k in sorted(seen_token_folded)
    ]

    if not isinstance(starting_model_bytes, bytes) or len(starting_model_bytes) == 0:
        raise ValueError("starting_model_bytes must be non-empty bytes.")
    try:
        model_text = starting_model_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(
            f"starting_model ({starting_model_relpath!r}) must be valid strict UTF-8 text."
        ) from exc
    starting_model_label = f"starting_model[{starting_model_relpath}]"
    _assert_text_free_of_identity_denylist(
        model_text,
        normalized_tokens=normalized_token_pairs,
        artifact_label=starting_model_label,
        carrier_kind="utf8_coordinate_text",
    )
    first_non_comment_low = _first_non_comment_line_lower(model_text)
    if str(starting_model_relpath).lower().endswith(
        (".cif", ".mmcif")
    ) or first_non_comment_low.startswith(("data_", "loop_", "save_", "_")):
        _screen_cif_text_for_allocation_or_toolkit_disclosure(
            model_text,
            artifact_label=starting_model_label,
        )
    else:
        _screen_pdb_text_for_allocation_or_toolkit_disclosure(
            model_text,
            artifact_label=starting_model_label,
        )

    sorted_restraint_ids: list[str] = []
    if allowed_restraint_bytes_by_id is not None:
        if not isinstance(allowed_restraint_bytes_by_id, Mapping):
            raise ValueError("allowed_restraint_bytes_by_id must be a mapping when provided.")
        for r_id in sorted(allowed_restraint_bytes_by_id):
            checked_rid = validate_non_empty_str(
                r_id,
                field_name="allowed_restraint_bytes_by_id key",
            )
            r_bytes = allowed_restraint_bytes_by_id[r_id]
            if not isinstance(r_bytes, bytes) or len(r_bytes) == 0:
                raise ValueError(
                    f"allowed_restraint_bytes_by_id[{checked_rid!r}] must be non-empty bytes."
                )
            try:
                cif_text = r_bytes.decode("utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                raise ValueError(
                    f"allowed_restraint[{checked_rid}] must be valid strict UTF-8 CIF text."
                ) from exc
            restraint_label = f"allowed_restraint[{checked_rid}]"
            _assert_text_free_of_identity_denylist(
                cif_text,
                normalized_tokens=normalized_token_pairs,
                artifact_label=restraint_label,
                carrier_kind="utf8_cif_text",
            )
            _screen_cif_text_for_allocation_or_toolkit_disclosure(
                cif_text,
                artifact_label=restraint_label,
            )
            sorted_restraint_ids.append(checked_rid)

    if (
        not isinstance(common_analysis_derivative_bytes, bytes)
        or len(common_analysis_derivative_bytes) == 0
    ):
        raise ValueError("common_analysis_derivative_bytes must be non-empty bytes.")

    mtz_meta = _extract_and_validate_mtz_transform_metadata(
        common_analysis_derivative_bytes,
        role_label="common_analysis_derivative",
    )
    raw_headers = mtz_meta["headers"]
    datasets_by_id = mtz_meta["datasets_by_id"]
    columns = mtz_meta["columns"]
    mtz_artifact_label = (
        f"common_analysis_derivative[{common_analysis_derivative_relpath}]"
    )

    for card_idx, card_str in enumerate(raw_headers):
        _assert_text_free_of_identity_denylist(
            card_str,
            normalized_tokens=normalized_token_pairs,
            artifact_label=mtz_artifact_label,
            carrier_kind=f"mtz_header_card[{card_idx}]",
        )
        _assert_text_free_of_allocation_or_toolkit_disclosure(
            card_str,
            artifact_label=mtz_artifact_label,
            carrier_kind=f"mtz_header_card[{card_idx}]",
        )
        try:
            unquoted_tokens = shlex.split(card_str)
        except ValueError as exc:
            raise ValueError(
                f"common_analysis_derivative MTZ header card {card_str!r} failed "
                f"shlex token decoding: {exc}"
            ) from exc
        for tok_piece in unquoted_tokens:
            _assert_text_free_of_identity_denylist(
                tok_piece,
                normalized_tokens=normalized_token_pairs,
                artifact_label=mtz_artifact_label,
                carrier_kind=f"mtz_header_decoded_token[{card_idx}]",
            )
            _assert_text_free_of_allocation_or_toolkit_disclosure(
                tok_piece,
                artifact_label=mtz_artifact_label,
                carrier_kind=f"mtz_header_decoded_token[{card_idx}]",
            )
        rejoined_unquoted = " ".join(unquoted_tokens)
        if rejoined_unquoted != card_str:
            _assert_text_free_of_allocation_or_toolkit_disclosure(
                rejoined_unquoted,
                artifact_label=mtz_artifact_label,
                carrier_kind=f"mtz_header_decoded_token[{card_idx}]",
            )

    for ds_id in sorted(datasets_by_id):
        ds_info = datasets_by_id[ds_id]
        for ds_field in (
            "project_name",
            "crystal_name",
            "dataset_name",
            "project_card",
            "crystal_card",
            "dataset_card",
        ):
            val_str = str(ds_info[ds_field])
            _assert_text_free_of_identity_denylist(
                val_str,
                normalized_tokens=normalized_token_pairs,
                artifact_label=mtz_artifact_label,
                carrier_kind=f"mtz_datasets_by_id[{ds_id}].{ds_field}",
            )
            _assert_text_free_of_allocation_or_toolkit_disclosure(
                val_str,
                artifact_label=mtz_artifact_label,
                carrier_kind=f"mtz_datasets_by_id[{ds_id}].{ds_field}",
            )

    for col_info in columns:
        col_label = str(col_info["label"])
        _assert_text_free_of_identity_denylist(
            col_label,
            normalized_tokens=normalized_token_pairs,
            artifact_label=mtz_artifact_label,
            carrier_kind=f"mtz_column[{col_info['column_index']}].label",
        )
        _assert_text_free_of_allocation_or_toolkit_disclosure(
            col_label,
            artifact_label=mtz_artifact_label,
            carrier_kind=f"mtz_column[{col_info['column_index']}].label",
        )

    return {
        "passed": True,
        "matching_policy": (
            "case_insensitive_substring_on_utf8_text_and_decoded_mtz_headers_datasets_columns_v1"
        ),
        "screened_mtz_header_card_count": len(raw_headers),
        "screened_mtz_dataset_count": len(datasets_by_id),
        "screened_mtz_column_count": len(columns),
        "starting_model_utf8_char_length": len(model_text),
        "screened_allowed_restraint_ids": sorted_restraint_ids,
        "checked_forbidden_identity_token_count": len(normalized_token_pairs),
        "checked_forbidden_pdb_accession_count": len(normalized_accessions),
        "binary_reflection_table_decoded_as_text": False,
        "structural_or_pretraining_anonymity_proven": False,
    }


screen_delivered_artifacts_against_identity_denylist = (
    _screen_delivered_artifacts_against_identity_denylist
)


def _string_contains_identity_or_role_token(
    value: str,
    *,
    forbidden_identity_tokens: Sequence[str],
    forbidden_accessions_upper: set[str],
) -> bool:
    upper_val = value.upper()
    for acc in forbidden_accessions_upper:
        if upper_val == acc or re.search(
            rf"(?<![A-Za-z0-9]){re.escape(acc)}(?![A-Za-z0-9])",
            upper_val,
        ):
            return True
    val_casefold = value.casefold()
    for tok in forbidden_identity_tokens:
        if tok and tok.casefold() in val_casefold:
            return True
    if _value_contains_unblinded_role_token(value):
        return True
    return False


def _derive_session_public_projection_aliases(
    *,
    expected_synthetic_hmac_key: bytes,
    identity_authority_normalized_sha256: str,
    session_provenance_sha256: str,
    session_provenance: Mapping[str, Any],
    session_id: str,
    target_id: str,
    track_id: str,
) -> dict[str, Any]:
    alias_specs: tuple[tuple[str, str, str, str], ...] = (
        ("executor", "packet_id", "exec_pkt", f"exec_pkt_{session_id}"),
        ("executor", "session_id", "exec_sess", session_id),
        ("executor", "target_id", "exec_tgt", target_id),
        ("executor", "track_id", "exec_trk", track_id),
        ("assessor", "packet_id", "assessor_pkt", f"assessor_pkt_{session_id}"),
        ("assessor", "session_id", "assessor_sess", session_id),
        ("assessor", "target_id", "assessor_tgt", target_id),
        ("assessor", "track_id", "assessor_trk", track_id),
    )
    envelopes: dict[str, dict[str, dict[str, Any]]] = {
        "executor": {},
        "assessor": {},
    }
    seen_aliases: set[str] = set()
    for audience, purpose, prefix, original_id in alias_specs:
        alias_payload: dict[str, Any] = {
            "audience": audience,
            "purpose": purpose,
            "identity_authority_normalized_sha256": (
                identity_authority_normalized_sha256
            ),
            "session_provenance_sha256": session_provenance_sha256,
            "session_provenance": copy.deepcopy(dict(session_provenance)),
        }
        full_hmac_hex = _compute_domain_separated_hmac_hex(
            synthetic_hmac_key=expected_synthetic_hmac_key,
            domain=HUMAN_PUBLIC_ALIAS_HMAC_DOMAIN,
            payload=alias_payload,
        )
        alias_id = f"{prefix}_{full_hmac_hex[:24]}"
        if alias_id in seen_aliases:
            raise ValueError(
                f"Collision in derived public projection alias {alias_id!r}."
            )
        seen_aliases.add(alias_id)
        envelopes[audience][purpose] = {
            "domain": HUMAN_PUBLIC_ALIAS_HMAC_DOMAIN,
            "audience": audience,
            "purpose": purpose,
            "prefix": prefix,
            "hex_chars": 24,
            "original_id": original_id,
            "payload": alias_payload,
            "hmac_sha256": full_hmac_hex,
            "alias_id": alias_id,
        }
    return {
        "schema": "phenix_stage3_public_projection_alias_bindings_v1",
        "hmac_domain": HUMAN_PUBLIC_ALIAS_HMAC_DOMAIN,
        "hex_chars": 24,
        "identity_authority_normalized_sha256": (
            identity_authority_normalized_sha256
        ),
        "session_provenance_sha256": session_provenance_sha256,
        "executor_packet_id": envelopes["executor"]["packet_id"]["alias_id"],
        "executor_session_id": envelopes["executor"]["session_id"]["alias_id"],
        "executor_target_id": envelopes["executor"]["target_id"]["alias_id"],
        "executor_track_id": envelopes["executor"]["track_id"]["alias_id"],
        "assessor_packet_id": envelopes["assessor"]["packet_id"]["alias_id"],
        "assessor_private_session_alias_id": envelopes["assessor"][
            "session_id"
        ]["alias_id"],
        "assessor_target_id": envelopes["assessor"]["target_id"]["alias_id"],
        "assessor_track_id": envelopes["assessor"]["track_id"]["alias_id"],
        "envelopes": envelopes,
    }


def _project_and_bind_public_artifact_descriptors(
    *,
    verified_target: Mapping[str, Any],
    verified_session: Mapping[str, Any],
    forbidden_identity_tokens: Sequence[str],
    forbidden_accessions_upper: set[str],
) -> dict[str, Any]:
    orig_deriv_relpath = str(
        verified_target["common_analysis_derivative_relpath"]
    )
    orig_deriv_sha = str(
        verified_session["common_analysis_derivative_mtz_sha256"]
    )
    orig_deriv_len = int(
        verified_target["common_analysis_derivative_mtz_byte_length"]
    )
    deriv_needs_alias = _string_contains_identity_or_role_token(
        orig_deriv_relpath,
        forbidden_identity_tokens=forbidden_identity_tokens,
        forbidden_accessions_upper=forbidden_accessions_upper,
    )

    orig_model_relpath = str(verified_target["starting_model_relpath"])
    orig_model_sha = str(verified_session["starting_model_sha256"])
    orig_model_len = int(verified_target["starting_model_byte_length"])
    model_needs_alias = _string_contains_identity_or_role_token(
        orig_model_relpath,
        forbidden_identity_tokens=forbidden_identity_tokens,
        forbidden_accessions_upper=forbidden_accessions_upper,
    )

    orig_restraints: list[dict[str, Any]] = [
        copy.deepcopy(dict(r)) for r in verified_target["allowed_restraints"]
    ]
    preserved_restraint_ids_cf: set[str] = set()
    preserved_restraint_relpaths_cf: set[str] = set()
    if not deriv_needs_alias:
        preserved_restraint_relpaths_cf.add(orig_deriv_relpath.casefold())
    if not model_needs_alias:
        preserved_restraint_relpaths_cf.add(orig_model_relpath.casefold())
    for r_desc in orig_restraints:
        orig_rid = str(r_desc["restraint_id"])
        orig_rpath = str(r_desc["relpath"])
        rid_needs = _string_contains_identity_or_role_token(
            orig_rid,
            forbidden_identity_tokens=forbidden_identity_tokens,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        rpath_needs = _string_contains_identity_or_role_token(
            orig_rpath,
            forbidden_identity_tokens=forbidden_identity_tokens,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        if not rid_needs:
            preserved_restraint_ids_cf.add(orig_rid.casefold())
        if not rpath_needs:
            preserved_restraint_relpaths_cf.add(orig_rpath.casefold())

    used_public_restraint_ids_cf: set[str] = set()
    used_public_restraint_relpaths_cf: set[str] = set()

    if not deriv_needs_alias:
        public_deriv_relpath = orig_deriv_relpath
    else:
        preferred_deriv = "derivatives/common_analysis_derivative.mtz"
        if (
            preferred_deriv.casefold() not in preserved_restraint_relpaths_cf
            and preferred_deriv.casefold()
            not in used_public_restraint_relpaths_cf
        ):
            public_deriv_relpath = preferred_deriv
        else:
            deriv_alias_counter = 1
            while True:
                cand_deriv = (
                    f"derivatives/common_analysis_derivative_{deriv_alias_counter:03d}.mtz"
                )
                deriv_alias_counter += 1
                cand_deriv_cf = cand_deriv.casefold()
                if (
                    cand_deriv_cf not in preserved_restraint_relpaths_cf
                    and cand_deriv_cf not in used_public_restraint_relpaths_cf
                ):
                    public_deriv_relpath = cand_deriv
                    break
    validate_portable_relpath(
        public_deriv_relpath,
        field_name="public_common_analysis_derivative_relpath",
    )
    preserved_restraint_relpaths_cf.add(public_deriv_relpath.casefold())
    used_public_restraint_relpaths_cf.add(public_deriv_relpath.casefold())

    if not model_needs_alias:
        public_model_relpath = orig_model_relpath
    else:
        lower_model_path = orig_model_relpath.lower()
        if lower_model_path.endswith(".mmcif"):
            model_ext = ".mmcif"
        elif lower_model_path.endswith(".cif"):
            model_ext = ".cif"
        else:
            model_ext = ".pdb"
        preferred_model = f"models/starting_model{model_ext}"
        if (
            preferred_model.casefold() not in preserved_restraint_relpaths_cf
            and preferred_model.casefold()
            not in used_public_restraint_relpaths_cf
        ):
            public_model_relpath = preferred_model
        else:
            model_alias_counter = 1
            while True:
                cand_model = (
                    f"models/starting_model_{model_alias_counter:03d}{model_ext}"
                )
                model_alias_counter += 1
                cand_model_cf = cand_model.casefold()
                if (
                    cand_model_cf not in preserved_restraint_relpaths_cf
                    and cand_model_cf not in used_public_restraint_relpaths_cf
                ):
                    public_model_relpath = cand_model
                    break
    validate_portable_relpath(
        public_model_relpath,
        field_name="public_starting_model_relpath",
    )
    preserved_restraint_relpaths_cf.add(public_model_relpath.casefold())
    used_public_restraint_relpaths_cf.add(public_model_relpath.casefold())
    alias_counter = 1
    restraint_bindings: list[dict[str, Any]] = []
    public_allowed_restraints: list[dict[str, Any]] = []

    for r_desc in orig_restraints:
        orig_rid = str(r_desc["restraint_id"])
        orig_rpath = str(r_desc["relpath"])
        r_sha = str(r_desc["sha256"])
        r_len = int(r_desc["byte_length"])
        rid_needs_alias = _string_contains_identity_or_role_token(
            orig_rid,
            forbidden_identity_tokens=forbidden_identity_tokens,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        rpath_needs_alias = _string_contains_identity_or_role_token(
            orig_rpath,
            forbidden_identity_tokens=forbidden_identity_tokens,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        if not rid_needs_alias and not rpath_needs_alias:
            pub_rid = orig_rid
            pub_rpath = orig_rpath
        elif not rid_needs_alias and rpath_needs_alias:
            preferred_rpath = f"restraints/{orig_rid}.cif"
            preferred_rpath_cf = preferred_rpath.casefold()
            if (
                preferred_rpath_cf not in preserved_restraint_relpaths_cf
                and preferred_rpath_cf not in used_public_restraint_relpaths_cf
            ):
                pub_rid = orig_rid
                pub_rpath = preferred_rpath
            else:
                pub_rid = orig_rid
                while True:
                    fallback_idx = alias_counter
                    alias_counter += 1
                    cand_rpath = f"restraints/lig_{fallback_idx:03d}.cif"
                    cand_rpath_cf = cand_rpath.casefold()
                    if (
                        cand_rpath_cf not in preserved_restraint_relpaths_cf
                        and cand_rpath_cf
                        not in used_public_restraint_relpaths_cf
                    ):
                        pub_rpath = cand_rpath
                        break
        else:
            while True:
                fallback_idx = alias_counter
                alias_counter += 1
                cand_rid = f"lig_{fallback_idx:03d}"
                cand_rid_cf = cand_rid.casefold()
                cand_rpath = (
                    f"restraints/{cand_rid}.cif"
                    if rpath_needs_alias
                    else orig_rpath
                )
                cand_rpath_cf = cand_rpath.casefold()
                rid_ok = (
                    cand_rid_cf not in preserved_restraint_ids_cf
                    and cand_rid_cf not in used_public_restraint_ids_cf
                )
                rpath_ok = not rpath_needs_alias or (
                    cand_rpath_cf not in preserved_restraint_relpaths_cf
                    and cand_rpath_cf not in used_public_restraint_relpaths_cf
                )
                if rid_ok and rpath_ok:
                    pub_rid = cand_rid
                    pub_rpath = cand_rpath
                    break

        _validate_custody_safe_id(
            pub_rid,
            field_name="public_allowed_restraints.restraint_id",
            forbid_raw_pdb_accession=True,
            forbidden_accessions_upper=forbidden_accessions_upper,
        )
        validate_portable_relpath(
            pub_rpath,
            field_name="public_allowed_restraints.relpath",
        )
        used_public_restraint_ids_cf.add(pub_rid.casefold())
        used_public_restraint_relpaths_cf.add(pub_rpath.casefold())

        restraint_bindings.append(
            {
                "role": "allowed_restraint",
                "original_restraint_id": orig_rid,
                "public_restraint_id": pub_rid,
                "original_relpath": orig_rpath,
                "public_relpath": pub_rpath,
                "sha256": r_sha,
                "byte_length": r_len,
                "path_aliased": pub_rpath != orig_rpath,
                "restraint_id_aliased": pub_rid != orig_rid,
            }
        )
        public_allowed_restraints.append(
            {
                "restraint_id": pub_rid,
                "relpath": pub_rpath,
                "sha256": r_sha,
                "byte_length": r_len,
            }
        )

    restraint_bindings.sort(key=lambda b: str(b["public_restraint_id"]))
    public_allowed_restraints.sort(key=lambda r: str(r["restraint_id"]))
    public_allowed_restraints_digest_sha256 = canonical_json_sha256(
        {"restraints": public_allowed_restraints}
    )

    private_to_public_artifact_bindings: list[dict[str, Any]] = [
        {
            "binding_index": 0,
            "role": "common_analysis_derivative",
            "original_restraint_id": None,
            "public_restraint_id": None,
            "original_relpath": orig_deriv_relpath,
            "public_relpath": public_deriv_relpath,
            "sha256": orig_deriv_sha,
            "byte_length": orig_deriv_len,
            "path_aliased": public_deriv_relpath != orig_deriv_relpath,
            "restraint_id_aliased": False,
        },
        {
            "binding_index": 1,
            "role": "starting_model",
            "original_restraint_id": None,
            "public_restraint_id": None,
            "original_relpath": orig_model_relpath,
            "public_relpath": public_model_relpath,
            "sha256": orig_model_sha,
            "byte_length": orig_model_len,
            "path_aliased": public_model_relpath != orig_model_relpath,
            "restraint_id_aliased": False,
        },
    ]
    for idx, rb in enumerate(restraint_bindings, start=2):
        entry = copy.deepcopy(rb)
        entry["binding_index"] = idx
        private_to_public_artifact_bindings.append(entry)

    original_private_artifacts: list[dict[str, Any]] = [
        {
            "role": "common_analysis_derivative",
            "relpath": orig_deriv_relpath,
            "sha256": orig_deriv_sha,
            "byte_length": orig_deriv_len,
        },
        {
            "role": "starting_model",
            "relpath": orig_model_relpath,
            "sha256": orig_model_sha,
            "byte_length": orig_model_len,
        },
    ]
    for r_desc in orig_restraints:
        original_private_artifacts.append(
            {
                "role": "allowed_restraint",
                "restraint_id": str(r_desc["restraint_id"]),
                "relpath": str(r_desc["relpath"]),
                "sha256": str(r_desc["sha256"]),
                "byte_length": int(r_desc["byte_length"]),
            }
        )

    public_projected_artifacts: list[dict[str, Any]] = [
        {
            "role": "common_analysis_derivative",
            "relpath": public_deriv_relpath,
            "sha256": orig_deriv_sha,
            "byte_length": orig_deriv_len,
        },
        {
            "role": "starting_model",
            "relpath": public_model_relpath,
            "sha256": orig_model_sha,
            "byte_length": orig_model_len,
        },
    ]
    for pub_r in public_allowed_restraints:
        public_projected_artifacts.append(
            {
                "role": "allowed_restraint",
                "restraint_id": str(pub_r["restraint_id"]),
                "relpath": str(pub_r["relpath"]),
                "sha256": str(pub_r["sha256"]),
                "byte_length": int(pub_r["byte_length"]),
            }
        )

    if len(private_to_public_artifact_bindings) != len(
        original_private_artifacts
    ) or len(private_to_public_artifact_bindings) != len(
        public_projected_artifacts
    ):
        raise ValueError(
            "private_to_public_artifact_bindings must be a 1-to-1 bijection between "
            "original_private_artifacts and public_projected_artifacts."
        )
    orig_relpaths = [
        str(b["original_relpath"])
        for b in private_to_public_artifact_bindings
    ]
    pub_relpaths = [
        str(b["public_relpath"]).casefold()
        for b in private_to_public_artifact_bindings
    ]
    if len(set(orig_relpaths)) != len(orig_relpaths) or len(
        set(pub_relpaths)
    ) != len(pub_relpaths):
        raise ValueError(
            "private_to_public_artifact_bindings contains duplicate original_relpath "
            "or duplicate/case-colliding public_relpath entries; 1-to-1 descriptor bijection required."
        )
    orig_rids = [
        str(b["original_restraint_id"]).casefold()
        for b in private_to_public_artifact_bindings
        if b["role"] == "allowed_restraint"
    ]
    pub_rids = [
        str(b["public_restraint_id"]).casefold()
        for b in private_to_public_artifact_bindings
        if b["role"] == "allowed_restraint"
    ]
    if len(set(orig_rids)) != len(orig_rids) or len(set(pub_rids)) != len(
        pub_rids
    ):
        raise ValueError(
            "private_to_public_artifact_bindings contains duplicate or case-colliding "
            "original_restraint_id or public_restraint_id entries; 1-to-1 restraint bijection required."
        )

    return {
        "original_private_starting_model_relpath": orig_model_relpath,
        "original_private_common_analysis_derivative_relpath": (
            orig_deriv_relpath
        ),
        "original_private_allowed_restraints": orig_restraints,
        "original_private_allowed_restraints_digest_sha256": str(
            verified_session["allowed_restraints_digest_sha256"]
        ),
        "original_private_artifacts": original_private_artifacts,
        "public_starting_model_relpath": public_model_relpath,
        "public_common_analysis_derivative_relpath": public_deriv_relpath,
        "public_allowed_restraints": public_allowed_restraints,
        "public_allowed_restraints_digest_sha256": (
            public_allowed_restraints_digest_sha256
        ),
        "public_projected_artifacts": public_projected_artifacts,
        "private_to_public_artifact_bindings": (
            private_to_public_artifact_bindings
        ),
    }


def _verify_private_to_public_artifact_descriptor_bindings(
    audit_doc: Mapping[str, Any],
    *,
    rebuilt_private_audit: Mapping[str, Any],
) -> None:
    raw_bindings = audit_doc.get("private_to_public_artifact_bindings")
    if isinstance(raw_bindings, (str, bytes)) or not isinstance(
        raw_bindings, Sequence
    ):
        raise ValueError(
            "projections_bundle.private_session_audit.private_to_public_artifact_bindings "
            "must be a sequence of 1-to-1 artifact descriptor binding mappings "
            "(does not match authoritative recomputed private_session_audit)."
        )
    expected_bindings = rebuilt_private_audit[
        "private_to_public_artifact_bindings"
    ]
    if len(raw_bindings) != len(expected_bindings):
        raise ValueError(
            "projections_bundle.private_session_audit.private_to_public_artifact_bindings "
            f"count ({len(raw_bindings)}) does not match authoritative artifact count "
            f"({len(expected_bindings)}); missing or extra artifact binding detected "
            "(does not match authoritative recomputed private_session_audit)."
        )

    seen_orig_relpaths: set[str] = set()
    seen_pub_relpaths: set[str] = set()
    seen_orig_rids: set[str] = set()
    seen_pub_rids: set[str] = set()
    for idx, item in enumerate(raw_bindings):
        if not isinstance(item, Mapping):
            raise ValueError(
                f"private_to_public_artifact_bindings[{idx}] must be a mapping "
                "(does not match authoritative recomputed private_session_audit)."
            )
        orig_rel = validate_portable_relpath(
            item.get("original_relpath"),
            field_name=(
                f"private_to_public_artifact_bindings[{idx}].original_relpath"
            ),
        )
        pub_rel = validate_portable_relpath(
            item.get("public_relpath"),
            field_name=(
                f"private_to_public_artifact_bindings[{idx}].public_relpath"
            ),
        )
        if orig_rel in seen_orig_relpaths:
            raise ValueError(
                "private_to_public_artifact_bindings violates 1-to-1 bijection: "
                f"duplicate original_relpath {orig_rel!r} bound to multiple public "
                "descriptors (does not match authoritative recomputed private_session_audit)."
            )
        if pub_rel in seen_pub_relpaths:
            raise ValueError(
                "private_to_public_artifact_bindings violates 1-to-1 bijection: "
                f"duplicate public_relpath {pub_rel!r} bound to multiple original "
                "descriptors (does not match authoritative recomputed private_session_audit)."
            )
        seen_orig_relpaths.add(orig_rel)
        seen_pub_relpaths.add(pub_rel)

        role = item.get("role")
        if role == "allowed_restraint":
            orig_rid = validate_non_empty_str(
                item.get("original_restraint_id"),
                field_name=(
                    f"private_to_public_artifact_bindings[{idx}].original_restraint_id"
                ),
            )
            pub_rid = validate_non_empty_str(
                item.get("public_restraint_id"),
                field_name=(
                    f"private_to_public_artifact_bindings[{idx}].public_restraint_id"
                ),
            )
            if orig_rid in seen_orig_rids:
                raise ValueError(
                    "private_to_public_artifact_bindings violates 1-to-1 bijection: "
                    f"duplicate original_restraint_id {orig_rid!r} bound to multiple "
                    "public restraints (does not match authoritative recomputed private_session_audit)."
                )
            if pub_rid in seen_pub_rids:
                raise ValueError(
                    "private_to_public_artifact_bindings violates 1-to-1 bijection: "
                    f"duplicate public_restraint_id {pub_rid!r} bound to multiple "
                    "original restraints (does not match authoritative recomputed private_session_audit)."
                )
            seen_orig_rids.add(orig_rid)
            seen_pub_rids.add(pub_rid)

        exp_item = expected_bindings[idx]
        for inv_field in ("role", "sha256", "byte_length"):
            if item.get(inv_field) != exp_item[inv_field]:
                raise ValueError(
                    f"private_to_public_artifact_bindings[{idx}].{inv_field} "
                    f"({item.get(inv_field)!r}) does not match authoritative "
                    f"{exp_item[inv_field]!r} (does not match authoritative recomputed "
                    "private_session_audit)."
                )

    if list(raw_bindings) != expected_bindings:
        raise ValueError(
            "projections_bundle.private_session_audit.private_to_public_artifact_bindings "
            "does not match authoritative 1-to-1 private-to-public artifact descriptor "
            "bijection (swapped or altered descriptor binding; does not match authoritative "
            "recomputed private_session_audit)."
        )


def build_human_session_packet_projections(
    *,
    session_id: str,
    allocation_contract: bytes | Mapping[str, Any],
    independent_authority: bytes | Mapping[str, Any],
    independent_identity_authority: bytes | Mapping[str, Any],
    expected_identity_authority_sha256: str,
    target_inputs_by_id: Mapping[str, Mapping[str, Any]],
    refiner_qualifications: Sequence[Mapping[str, Any]] | Mapping[str, Mapping[str, Any]],
    custodian_seal: bytes | Mapping[str, Any],
    expected_custodian_id: str,
    expected_synthetic_hmac_key: bytes,
    parent_mtz_bytes: bytes,
    forbidden_pdb_accessions: Sequence[str],
    session_inputs_by_session_id: Mapping[str, Mapping[str, Any]] | None = None,
    common_analysis_derivative_bytes: bytes | None = None,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    starting_model_bytes: bytes | None = None,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None = None,
    artifact_bytes_by_relpath: Mapping[str, bytes] | None = None,
    candidate_packet_artifacts: Sequence[Mapping[str, Any]] | None = None,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    transformation_manifest: bytes | Mapping[str, Any] | None = None,
    private_packet_metadata: Mapping[str, Any] | None = None,
    readout_contract: Mapping[str, Any] | None = None,
    expected_schedules_by_target_id: (
        Mapping[str, bytes | Mapping[str, Any]] | None
    ) = None,
    expected_contract_id: str | None = None,
    default_track_id: str = "clean_null",
    human_scheduled_disposition: str = "pending_human_session",
    schedule_id_prefix: str = "sched_stage3",
    computational_trajectory_ids_by_target_and_arm: (
        Mapping[str, Mapping[str, str]] | None
    ) = None,
    synthetic_fixture: bool = True,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Build per-session human executor and blinded assessor packet projections plus a Custodian-private session audit record."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="build_human_session_packet_projections",
    )
    if validate_strict_bool(synthetic_fixture, field_name="synthetic_fixture") is not True:
        raise ValueError(
            "Stage 3 human session packet projections are synthetic-only before held-out "
            "enrollment; synthetic_fixture must be True."
        )

    forbidden_acc_tuple, _ = _require_non_empty_forbidden_pdb_accessions(
        forbidden_pdb_accessions
    )

    verified_contract = verify_private_human_allocation_and_schedule_contract(
        allocation_contract,
        independent_authority=independent_authority,
        target_inputs_by_id=target_inputs_by_id,
        refiner_qualifications=refiner_qualifications,
        session_inputs_by_session_id=session_inputs_by_session_id,
        expected_schedules_by_target_id=expected_schedules_by_target_id,
        expected_contract_id=expected_contract_id,
        default_track_id=default_track_id,
        human_scheduled_disposition=human_scheduled_disposition,
        schedule_id_prefix=schedule_id_prefix,
        computational_trajectory_ids_by_target_and_arm=(
            computational_trajectory_ids_by_target_and_arm
        ),
        forbidden_pdb_accessions=forbidden_acc_tuple,
    )

    checked_expected_identity_sha = validate_sha256(
        expected_identity_authority_sha256,
        field_name="expected_identity_authority_sha256",
    )
    derived_identity_authority = _validate_and_derive_human_identity_authority(
        independent_identity_authority,
        verified_allocation_contract=verified_contract,
        expected_identity_authority_sha256=checked_expected_identity_sha,
        supplementary_forbidden_pdb_accessions=forbidden_acc_tuple,
    )
    combined_forbidden_acc_tuple = tuple(
        derived_identity_authority["derived_forbidden_pdb_accessions"]
    )
    combined_forbidden_acc_upper = set(combined_forbidden_acc_tuple)
    derived_forbidden_identity_tokens = tuple(
        derived_identity_authority["derived_forbidden_identity_tokens"]
    )

    refiner_ids = tuple(verified_contract["refiner_ids"])
    refiner_qual_by_id = {
        rec["refiner_id"]: rec for rec in verified_contract["refiner_qualifications"]
    }
    verified_sessions_by_id = {
        sess["session_id"]: sess for sess in verified_contract["verified_sessions"]
    }
    verified_targets_by_id = {
        t["target_id"]: t for t in verified_contract["verified_targets"]
    }

    checked_session_id = _validate_custody_safe_id(
        session_id,
        field_name="session_id",
        forbid_raw_pdb_accession=True,
        forbidden_accessions_upper=combined_forbidden_acc_upper,
    )
    if checked_session_id not in verified_sessions_by_id:
        raise ValueError(
            f"session_id {checked_session_id!r} is not present in verified_sessions of "
            f"allocation_contract {verified_contract['contract_id']!r}."
        )

    verified_session = verified_sessions_by_id[checked_session_id]
    target_id = verified_session["target_id"]
    track_id = verified_session["track_id"]
    trajectory_id = verified_session["trajectory_id"]
    refiner_id = verified_session["refiner_id"]
    repeat_of = verified_session["repeat_of"]
    verified_target = verified_targets_by_id[target_id]
    target_schedule = verified_contract["schedules_by_target_id"][target_id]

    if trajectory_id not in target_schedule["all_comparative_lock_barrier_trajectory_ids"]:
        raise ValueError(
            f"Session {checked_session_id!r} trajectory_id {trajectory_id!r} is missing from "
            f"target {target_id!r} all_comparative_lock_barrier_trajectory_ids."
        )

    raw_session_input = (
        session_inputs_by_session_id[checked_session_id]
        if session_inputs_by_session_id is not None
        and checked_session_id in session_inputs_by_session_id
        else target_inputs_by_id[target_id]
    )

    eff_deriv_bytes = (
        common_analysis_derivative_bytes
        if common_analysis_derivative_bytes is not None
        else raw_session_input["common_analysis_derivative_bytes"]
    )
    eff_model_bytes = (
        starting_model_bytes
        if starting_model_bytes is not None
        else raw_session_input["starting_model_bytes"]
    )
    if allowed_restraint_bytes_by_id is not None:
        if not isinstance(allowed_restraint_bytes_by_id, Mapping):
            raise ValueError("allowed_restraint_bytes_by_id must be a mapping when provided.")
        eff_restraint_bytes: dict[str, bytes] = dict(allowed_restraint_bytes_by_id)
    elif raw_session_input.get("allowed_restraint_bytes_by_id") is not None:
        eff_restraint_bytes = dict(raw_session_input["allowed_restraint_bytes_by_id"])
    else:
        eff_restraint_bytes = {}

    parent_mtz_sha = sha256_bytes(parent_mtz_bytes, field_name="parent_mtz_bytes")
    ctrl_mtz_sha = (
        sha256_bytes(
            hygiene_matched_pre_rsleep_control_bytes,
            field_name="hygiene_matched_pre_rsleep_control_bytes",
        )
        if hygiene_matched_pre_rsleep_control_bytes is not None
        else None
    )
    actual_deriv_sha = sha256_bytes(
        eff_deriv_bytes,
        field_name="common_analysis_derivative_bytes",
    )
    actual_model_sha = sha256_bytes(
        eff_model_bytes,
        field_name="starting_model_bytes",
    )
    if actual_deriv_sha == parent_mtz_sha or (
        ctrl_mtz_sha is not None and actual_deriv_sha == ctrl_mtz_sha
    ):
        raise ValueError(
            "r_sleep_score_and_holdout_redaction violation: common_analysis_derivative_bytes "
            "cannot be unmodified parent_mtz_bytes or hygiene_matched_pre_rsleep_control_bytes."
        )
    if actual_model_sha == parent_mtz_sha or (
        ctrl_mtz_sha is not None and actual_model_sha == ctrl_mtz_sha
    ):
        raise ValueError(
            "r_sleep_score_and_holdout_redaction violation: starting_model_bytes "
            "cannot be parent_mtz_bytes or hygiene_matched_pre_rsleep_control_bytes."
        )
    if actual_deriv_sha != verified_session["common_analysis_derivative_mtz_sha256"]:
        raise ValueError(
            f"Session {checked_session_id!r} common_analysis_derivative_bytes SHA-256 "
            f"({actual_deriv_sha!r}) does not match verified session frozen input "
            f"common_analysis_derivative_mtz_sha256 "
            f"({verified_session['common_analysis_derivative_mtz_sha256']!r})."
        )
    if actual_model_sha != verified_session["starting_model_sha256"]:
        raise ValueError(
            f"Session {checked_session_id!r} starting_model_bytes SHA-256 "
            f"({actual_model_sha!r}) does not match verified session frozen input "
            f"starting_model_sha256 ({verified_session['starting_model_sha256']!r})."
        )

    expected_restraint_ids = {
        r["restraint_id"] for r in verified_target["allowed_restraints"]
    }
    if set(eff_restraint_bytes.keys()) != expected_restraint_ids:
        raise ValueError(
            f"Session {checked_session_id!r} allowed_restraint_bytes_by_id keys "
            f"{sorted(eff_restraint_bytes.keys())} do not match verified target "
            f"allowed_restraints {sorted(expected_restraint_ids)}."
        )
    for r_desc in verified_target["allowed_restraints"]:
        r_id = r_desc["restraint_id"]
        r_raw = eff_restraint_bytes[r_id]
        r_sha = sha256_bytes(
            r_raw,
            field_name=f"allowed_restraint_bytes_by_id[{r_id}]",
        )
        if r_sha == parent_mtz_sha or (
            ctrl_mtz_sha is not None and r_sha == ctrl_mtz_sha
        ):
            raise ValueError(
                "r_sleep_score_and_holdout_redaction violation: allowed_restraint "
                f"{r_id!r} bytes cannot be parent_mtz_bytes or control MTZ bytes."
            )
        if r_sha != r_desc["sha256"] or len(r_raw) != r_desc["byte_length"]:
            raise ValueError(
                f"Session {checked_session_id!r} allowed_restraint {r_id!r} bytes/hash "
                "do not match verified target restraint descriptor."
            )

    normalized_private_metadata = _validate_private_mapping_field(
        private_packet_metadata,
        field_name="private_packet_metadata",
        forbidden_accessions_upper=combined_forbidden_acc_upper,
    )
    normalized_readout_contract = _validate_private_mapping_field(
        readout_contract,
        field_name="readout_contract",
        forbidden_accessions_upper=combined_forbidden_acc_upper,
    )

    projected_artifact_bundle = _project_and_bind_public_artifact_descriptors(
        verified_target=verified_target,
        verified_session=verified_session,
        forbidden_identity_tokens=derived_forbidden_identity_tokens,
        forbidden_accessions_upper=combined_forbidden_acc_upper,
    )
    canonical_artifacts = projected_artifact_bundle["original_private_artifacts"]
    public_projected_artifacts = projected_artifact_bundle[
        "public_projected_artifacts"
    ]
    private_to_public_artifact_bindings = projected_artifact_bundle[
        "private_to_public_artifact_bindings"
    ]

    default_original_bytes_by_relpath: dict[str, bytes] = {
        verified_target["common_analysis_derivative_relpath"]: eff_deriv_bytes,
        verified_target["starting_model_relpath"]: eff_model_bytes,
    }
    default_public_bytes_by_relpath: dict[str, bytes] = {
        projected_artifact_bundle[
            "public_common_analysis_derivative_relpath"
        ]: eff_deriv_bytes,
        projected_artifact_bundle["public_starting_model_relpath"]: (
            eff_model_bytes
        ),
    }
    for b_entry in private_to_public_artifact_bindings:
        if b_entry["role"] == "allowed_restraint":
            orig_rid = b_entry["original_restraint_id"]
            if orig_rid in eff_restraint_bytes:
                default_original_bytes_by_relpath[
                    b_entry["original_relpath"]
                ] = eff_restraint_bytes[orig_rid]
                default_public_bytes_by_relpath[b_entry["public_relpath"]] = (
                    eff_restraint_bytes[orig_rid]
                )

    if artifact_bytes_by_relpath is not None:
        if (
            not isinstance(artifact_bytes_by_relpath, Mapping)
            or len(artifact_bytes_by_relpath) == 0
        ):
            raise ValueError(
                "artifact_bytes_by_relpath must be a non-empty mapping of relpath -> bytes."
            )
        valid_orig_paths = set(default_original_bytes_by_relpath.keys())
        valid_pub_paths = set(default_public_bytes_by_relpath.keys())
        allowed_map_keys = valid_orig_paths | valid_pub_paths
        extra_map_keys = [
            k for k in artifact_bytes_by_relpath if k not in allowed_map_keys
        ]
        if extra_map_keys:
            raise ValueError(
                "artifact_bytes_by_relpath contains unlisted file(s) not declared in "
                f"session original or public artifact bindings: {sorted(str(k) for k in extra_map_keys)}."
            )
        eff_bytes_by_relpath = {}
        for b_entry in private_to_public_artifact_bindings:
            orig_rel = str(b_entry["original_relpath"])
            pub_rel = str(b_entry["public_relpath"])
            expected_b = default_original_bytes_by_relpath[orig_rel]
            has_orig = orig_rel in artifact_bytes_by_relpath
            has_pub = pub_rel in artifact_bytes_by_relpath
            if not has_orig and not has_pub:
                raise ValueError(
                    "artifact_bytes_by_relpath is missing required artifact entry for "
                    f"original_relpath {orig_rel!r} (public_relpath {pub_rel!r})."
                )
            if has_orig and has_pub and orig_rel != pub_rel:
                if (
                    artifact_bytes_by_relpath[orig_rel]
                    != artifact_bytes_by_relpath[pub_rel]
                ):
                    raise ValueError(
                        "artifact_bytes_by_relpath has conflicting bytes between "
                        f"original_relpath {orig_rel!r} and public_relpath {pub_rel!r}."
                    )
            for supplied_key in (
                (orig_rel, pub_rel)
                if (has_orig and has_pub and orig_rel != pub_rel)
                else ((orig_rel,) if has_orig else (pub_rel,))
            ):
                supplied_b = artifact_bytes_by_relpath[supplied_key]
                if not isinstance(supplied_b, bytes) or len(supplied_b) == 0:
                    raise ValueError(
                        f"artifact_bytes_by_relpath[{supplied_key!r}] must be non-empty bytes."
                    )
                if (
                    supplied_b != expected_b
                    or sha256_bytes(
                        supplied_b,
                        field_name=f"artifact_bytes_by_relpath[{supplied_key}]",
                    )
                    != b_entry["sha256"]
                    or len(supplied_b) != b_entry["byte_length"]
                ):
                    raise ValueError(
                        f"artifact_bytes_by_relpath[{supplied_key!r}] bytes/digest do not "
                        f"match verified {b_entry['role']!r} artifact binding."
                    )
            eff_bytes_by_relpath[orig_rel] = expected_b
    else:
        eff_bytes_by_relpath = dict(default_original_bytes_by_relpath)

    packet_artifacts_for_audit: list[dict[str, Any]]
    candidate_order_is_canonical = True
    if candidate_packet_artifacts is not None:
        if isinstance(candidate_packet_artifacts, (str, bytes)) or not isinstance(
            candidate_packet_artifacts, Sequence
        ):
            raise ValueError("candidate_packet_artifacts must be a sequence of mappings.")
        raw_candidates: list[dict[str, Any]] = []
        for idx, raw_cand in enumerate(candidate_packet_artifacts):
            if not isinstance(raw_cand, Mapping):
                raise ValueError(
                    f"candidate_packet_artifacts[{idx}] must be a mapping, "
                    f"got {type(raw_cand).__name__}."
                )
            cand_copy = copy.deepcopy(dict(raw_cand))
            if "byte_length" in cand_copy:
                validate_strict_int(
                    cand_copy.get("byte_length"),
                    field_name=f"candidate_packet_artifacts[{idx}].byte_length",
                    min_value=1,
                )
            for str_field in ("role", "relpath", "sha256"):
                if str_field in cand_copy:
                    validate_non_empty_str(
                        cand_copy.get(str_field),
                        field_name=f"candidate_packet_artifacts[{idx}].{str_field}",
                    )
            if (
                "restraint_id" in cand_copy
                and cand_copy.get("restraint_id") is not None
            ):
                validate_non_empty_str(
                    cand_copy.get("restraint_id"),
                    field_name=f"candidate_packet_artifacts[{idx}].restraint_id",
                )
            raw_candidates.append(cand_copy)
        if (
            raw_candidates == canonical_artifacts
            or raw_candidates == public_projected_artifacts
        ):
            packet_artifacts_for_audit = copy.deepcopy(canonical_artifacts)
            candidate_order_is_canonical = True
        else:
            candidate_order_is_canonical = False
            priv_by_orig_key: dict[tuple[Any, ...], tuple[int, dict[str, Any]]] = {}
            priv_by_pub_key: dict[tuple[Any, ...], tuple[int, dict[str, Any]]] = {}
            for b_entry in private_to_public_artifact_bindings:
                b_idx = int(b_entry["binding_index"])
                orig_art_for_binding = (
                    {
                        "role": "allowed_restraint",
                        "restraint_id": str(b_entry["original_restraint_id"]),
                        "relpath": str(b_entry["original_relpath"]),
                        "sha256": str(b_entry["sha256"]),
                        "byte_length": int(b_entry["byte_length"]),
                    }
                    if b_entry["role"] == "allowed_restraint"
                    else {
                        "role": str(b_entry["role"]),
                        "relpath": str(b_entry["original_relpath"]),
                        "sha256": str(b_entry["sha256"]),
                        "byte_length": int(b_entry["byte_length"]),
                    }
                )
                orig_key = (
                    b_entry["role"],
                    b_entry["original_restraint_id"],
                    b_entry["original_relpath"],
                    b_entry["sha256"],
                    b_entry["byte_length"],
                )
                pub_key = (
                    b_entry["role"],
                    b_entry["public_restraint_id"],
                    b_entry["public_relpath"],
                    b_entry["sha256"],
                    b_entry["byte_length"],
                )
                priv_by_orig_key[orig_key] = (b_idx, orig_art_for_binding)
                priv_by_pub_key[pub_key] = (b_idx, orig_art_for_binding)

            used_binding_indices: set[int] = set()
            packet_artifacts_for_audit = []
            for cand_item in raw_candidates:
                if isinstance(cand_item, Mapping) and set(cand_item.keys()) <= {
                    "role",
                    "restraint_id",
                    "relpath",
                    "sha256",
                    "byte_length",
                }:
                    cand_key = (
                        cand_item.get("role"),
                        cand_item.get("restraint_id"),
                        cand_item.get("relpath"),
                        cand_item.get("sha256"),
                        cand_item.get("byte_length"),
                    )
                    matched_binding: tuple[int, dict[str, Any]] | None = None
                    if cand_key in priv_by_orig_key:
                        matched_binding = priv_by_orig_key[cand_key]
                    elif cand_key in priv_by_pub_key:
                        matched_binding = priv_by_pub_key[cand_key]
                    if (
                        matched_binding is not None
                        and matched_binding[0] not in used_binding_indices
                    ):
                        used_binding_indices.add(matched_binding[0])
                        packet_artifacts_for_audit.append(
                            copy.deepcopy(matched_binding[1])
                        )
                    else:
                        packet_artifacts_for_audit.append(
                            copy.deepcopy(dict(cand_item))
                        )
                elif isinstance(cand_item, Mapping):
                    packet_artifacts_for_audit.append(
                        copy.deepcopy(dict(cand_item))
                    )
                else:
                    packet_artifacts_for_audit.append(cand_item)  # type: ignore[arg-type]
    else:
        packet_artifacts_for_audit = copy.deepcopy(canonical_artifacts)

    comparative_packet_doc: dict[str, Any] = {
        "schema": RSLEEP_COMPARATIVE_PACKET_SCHEMA,
        "packet_id": f"pkt_arm2_{checked_session_id}",
        "target_id": target_id,
        "arm_id": RSLEEP_COMPARATIVE_HUMAN_ARM_IDS[0],
        "track_id": track_id,
        "session_id": checked_session_id,
        "trajectory_id": trajectory_id,
        "artifacts": packet_artifacts_for_audit,
        "packet_metadata": {
            "private_packet_metadata": copy.deepcopy(normalized_private_metadata),
            "readout_contract": copy.deepcopy(normalized_readout_contract),
        },
    }

    rsleep_audit = audit_rsleep_comparative_packet(
        comparative_packet_doc,
        artifact_bytes_by_relpath=eff_bytes_by_relpath,
        custodian_seal=custodian_seal,
        expected_custodian_id=expected_custodian_id,
        expected_synthetic_hmac_key=expected_synthetic_hmac_key,
        expected_schedule=target_schedule,
        parent_mtz_bytes=parent_mtz_bytes,
        common_analysis_derivative_bytes=eff_deriv_bytes,
        hygiene_matched_pre_rsleep_control_bytes=(
            hygiene_matched_pre_rsleep_control_bytes
        ),
        starting_model_bytes=eff_model_bytes,
        allowed_restraint_bytes_by_id=eff_restraint_bytes,
        plan_receipt=plan_receipt,
        transformation_manifest=transformation_manifest,
        readout_contract=None,
        forbidden_pdb_accessions=combined_forbidden_acc_tuple,
    )

    if rsleep_audit["verified_artifacts"] != canonical_artifacts:
        raise ValueError(
            f"Session {checked_session_id!r} verified comparative packet artifacts do not "
            "match the session's canonical frozen input artifact descriptors."
        )
    if (
        not candidate_order_is_canonical
        or packet_artifacts_for_audit != canonical_artifacts
    ):
        raise ValueError(
            f"Session {checked_session_id!r} candidate_packet_artifacts must be in "
            "canonical artifact order (common_analysis_derivative, starting_model, "
            "then allowed_restraint sorted by restraint_id)."
        )

    artifact_identity_screening = (
        _screen_delivered_artifacts_against_identity_denylist(
            common_analysis_derivative_bytes=eff_deriv_bytes,
            starting_model_bytes=eff_model_bytes,
            allowed_restraint_bytes_by_id=eff_restraint_bytes,
            forbidden_identity_tokens=(
                *derived_forbidden_identity_tokens,
                derived_identity_authority["identity_authority_source_sha256"],
                derived_identity_authority[
                    "identity_authority_normalized_sha256"
                ],
            ),
            forbidden_pdb_accessions=combined_forbidden_acc_tuple,
            starting_model_relpath=verified_target["starting_model_relpath"],
            common_analysis_derivative_relpath=verified_target[
                "common_analysis_derivative_relpath"
            ],
        )
    )

    # Ensure public projected artifact relpaths and restraint_ids do not leak any known identity or role tokens
    _screen_no_leaked_tokens_in_value(
        public_projected_artifacts,
        forbidden_accessions_upper=combined_forbidden_acc_upper,
        forbidden_tokens=(
            *refiner_ids,
            checked_session_id,
            trajectory_id,
            *(
                (repeat_of,)
                if repeat_of is not None
                else ()
            ),
            *RSLEEP_COMPARATIVE_HUMAN_ARM_IDS,
            *RSLEEP_COMPARATIVE_COMPUTATIONAL_ARM_IDS,
        ),
        forbidden_substring_tokens=derived_forbidden_identity_tokens,
        allowed_fingerprint_values_by_path={
            (idx, "sha256"): frozenset({str(a["sha256"])})
            for idx, a in enumerate(public_projected_artifacts)
        },
        forbid_role_tokens=True,
        context=f"session[{checked_session_id}].public_projected_artifacts",
    )

    session_provenance_payload: dict[str, Any] = {
        "human_allocation_contract_sha256": verified_contract[
            "human_allocation_contract_sha256"
        ],
        "schedule_sha256": target_schedule["schedule_sha256"],
        "custodian_seal_sha256": rsleep_audit["custodian_seal_sha256"],
        "session_id": checked_session_id,
        "trajectory_id": trajectory_id,
        "target_id": target_id,
        "track_id": track_id,
        "frozen_input_bundle_sha256": verified_session["frozen_input_bundle_sha256"],
    }
    session_provenance_sha256 = canonical_json_sha256(
        session_provenance_payload
    )

    public_alias_bindings = _derive_session_public_projection_aliases(
        expected_synthetic_hmac_key=expected_synthetic_hmac_key,
        identity_authority_normalized_sha256=derived_identity_authority[
            "identity_authority_normalized_sha256"
        ],
        session_provenance_sha256=session_provenance_sha256,
        session_provenance=session_provenance_payload,
        session_id=checked_session_id,
        target_id=target_id,
        track_id=track_id,
    )

    red_obs = rsleep_audit["redaction_obligations"]

    executor_payload: dict[str, Any] = {
        "schema": HUMAN_EXECUTOR_PACKET_SCHEMA,
        "stage3_status": HUMAN_EXECUTOR_PACKET_STAGE3_STATUS,
        "convention_version": HUMAN_CONVENTION_VERSION,
        "convention_status": HUMAN_CONVENTION_STATUS,
        "epistemic_limits_note": HUMAN_PROJECTION_EPISTEMIC_LIMITS_NOTE,
        "synthetic_fixture": True,
        "executor_packet_id": public_alias_bindings["executor_packet_id"],
        "session_id": public_alias_bindings["executor_session_id"],
        "target_id": public_alias_bindings["executor_target_id"],
        "track_id": public_alias_bindings["executor_track_id"],
        "scheduled_disposition": verified_contract["human_scheduled_disposition"],
        "allowed_interactive_model_builder": HUMAN_ALLOWED_INTERACTIVE_MODEL_BUILDER,
        "allowed_phenix_programs": list(HUMAN_ALLOWED_PHENIX_PROGRAMS),
        "allowed_toolkit": list(HUMAN_ALLOWED_TOOLKIT),
        "max_wall_clock_seconds": HUMAN_MAX_WALL_CLOCK_SECONDS,
        "max_refinement_cycles": HUMAN_MAX_REFINEMENT_CYCLES,
        "supported_artifact_carriers": list(HUMAN_SUPPORTED_ARTIFACT_CARRIERS),
        "artifacts": copy.deepcopy(public_projected_artifacts),
        "starting_model_relpath": projected_artifact_bundle[
            "public_starting_model_relpath"
        ],
        "starting_model_sha256": verified_session["starting_model_sha256"],
        "starting_model_byte_length": verified_target["starting_model_byte_length"],
        "common_analysis_derivative_relpath": projected_artifact_bundle[
            "public_common_analysis_derivative_relpath"
        ],
        "common_analysis_derivative_mtz_sha256": verified_session[
            "common_analysis_derivative_mtz_sha256"
        ],
        "common_analysis_derivative_mtz_byte_length": verified_target[
            "common_analysis_derivative_mtz_byte_length"
        ],
        "allowed_restraints": copy.deepcopy(
            projected_artifact_bundle["public_allowed_restraints"]
        ),
        "allowed_restraints_digest_sha256": projected_artifact_bundle[
            "public_allowed_restraints_digest_sha256"
        ],
        "redaction_obligations": copy.deepcopy(red_obs),
        "standard_r_free_score_redaction": copy.deepcopy(
            red_obs["standard_r_free_score_redaction"]
        ),
        "r_sleep_score_and_holdout_redaction": copy.deepcopy(
            red_obs["r_sleep_score_and_holdout_redaction"]
        ),
        "identifying_pdb_and_header_masking": copy.deepcopy(
            red_obs["identifying_pdb_and_header_masking"]
        ),
        "external_database_or_homolog_or_afdb_search_allowed": False,
        "computational_move_or_token_rules_imported_to_humans": False,
        "full_allocation_manifest_exposed": False,
        "repeat_linkage_exposed": False,
        "refiner_identity_or_qualification_exposed": False,
        "private_metadata_exposed": False,
        "structural_or_pretraining_anonymity_proven": False,
        "unseen_runtime_or_enclave_isolation_proven": False,
        "packet_supplied_blacklist_sufficient": False,
        "runtime_execution_events_fabricated": False,
        "session_started": False,
        "session_completed": False,
    }
    executor_packet = stamp_result_free_receipt(executor_payload)
    executor_packet["executor_packet_sha256"] = canonical_json_sha256(executor_packet)

    assessor_payload: dict[str, Any] = {
        "schema": HUMAN_ASSESSOR_PACKET_SCHEMA,
        "stage3_status": ASSESSOR_PACKET_STAGE3_STATUS,
        "convention_version": HUMAN_CONVENTION_VERSION,
        "convention_status": HUMAN_CONVENTION_STATUS,
        "epistemic_limits_note": ASSESSOR_PROJECTION_EPISTEMIC_LIMITS_NOTE,
        "synthetic_fixture": True,
        "assessor_packet_id": public_alias_bindings["assessor_packet_id"],
        "target_id": public_alias_bindings["assessor_target_id"],
        "track_id": public_alias_bindings["assessor_track_id"],
        "supported_artifact_carriers": list(HUMAN_SUPPORTED_ARTIFACT_CARRIERS),
        "artifacts": copy.deepcopy(public_projected_artifacts),
        "starting_model_relpath": projected_artifact_bundle[
            "public_starting_model_relpath"
        ],
        "starting_model_sha256": verified_session["starting_model_sha256"],
        "starting_model_byte_length": verified_target["starting_model_byte_length"],
        "common_analysis_derivative_relpath": projected_artifact_bundle[
            "public_common_analysis_derivative_relpath"
        ],
        "common_analysis_derivative_mtz_sha256": verified_session[
            "common_analysis_derivative_mtz_sha256"
        ],
        "common_analysis_derivative_mtz_byte_length": verified_target[
            "common_analysis_derivative_mtz_byte_length"
        ],
        "allowed_restraints": copy.deepcopy(
            projected_artifact_bundle["public_allowed_restraints"]
        ),
        "allowed_restraints_digest_sha256": projected_artifact_bundle[
            "public_allowed_restraints_digest_sha256"
        ],
        "redaction_obligations": copy.deepcopy(red_obs),
        "standard_r_free_score_redaction": copy.deepcopy(
            red_obs["standard_r_free_score_redaction"]
        ),
        "r_sleep_score_and_holdout_redaction": copy.deepcopy(
            red_obs["r_sleep_score_and_holdout_redaction"]
        ),
        "identifying_pdb_and_header_masking": copy.deepcopy(
            red_obs["identifying_pdb_and_header_masking"]
        ),
        "full_allocation_manifest_exposed": False,
        "repeat_linkage_exposed": False,
        "refiner_identity_or_qualification_exposed": False,
        "private_metadata_exposed": False,
        "structural_or_pretraining_anonymity_proven": False,
        "unseen_runtime_or_enclave_isolation_proven": False,
        "packet_supplied_blacklist_sufficient": False,
        "runtime_execution_events_fabricated": False,
        "session_started": False,
        "session_completed": False,
    }
    assessor_packet = stamp_result_free_receipt(assessor_payload)
    assessor_packet["assessor_packet_sha256"] = canonical_json_sha256(assessor_packet)

    private_authority_digests = (
        derived_identity_authority["identity_authority_source_sha256"],
        derived_identity_authority["identity_authority_normalized_sha256"],
    )
    exec_fp_allowlist = _build_verified_projection_fingerprint_allowlist(
        executor_packet,
        packet_sha_field="executor_packet_sha256",
        alias_fields=("executor_packet_id", "session_id", "target_id", "track_id"),
    )
    assessor_fp_allowlist = _build_verified_projection_fingerprint_allowlist(
        assessor_packet,
        packet_sha_field="assessor_packet_sha256",
        alias_fields=("assessor_packet_id", "target_id", "track_id"),
    )
    _screen_executor_packet_content(
        executor_packet,
        refiner_ids=refiner_ids,
        trajectory_id=trajectory_id,
        repeat_of=repeat_of,
        frozen_input_bundle_sha256=verified_session["frozen_input_bundle_sha256"],
        forbidden_identity_tokens=derived_forbidden_identity_tokens,
        assessor_alias_tokens=(
            public_alias_bindings["assessor_packet_id"],
            public_alias_bindings["assessor_private_session_alias_id"],
            public_alias_bindings["assessor_target_id"],
            public_alias_bindings["assessor_track_id"],
        ),
        private_exact_digests=private_authority_digests,
        allowed_fingerprint_values_by_path=exec_fp_allowlist,
        forbidden_accessions_upper=combined_forbidden_acc_upper,
        context=f"session[{checked_session_id}].executor_packet",
    )
    _screen_assessor_packet_content(
        assessor_packet,
        session_id=checked_session_id,
        trajectory_id=trajectory_id,
        executor_packet_id=executor_packet["executor_packet_id"],
        refiner_ids=refiner_ids,
        arm_id=RSLEEP_COMPARATIVE_HUMAN_ARM_IDS[0],
        repeat_of=repeat_of,
        frozen_input_bundle_sha256=verified_session["frozen_input_bundle_sha256"],
        forbidden_identity_tokens=derived_forbidden_identity_tokens,
        executor_alias_tokens=(
            public_alias_bindings["executor_packet_id"],
            public_alias_bindings["executor_session_id"],
            public_alias_bindings["executor_target_id"],
            public_alias_bindings["executor_track_id"],
            public_alias_bindings["assessor_private_session_alias_id"],
        ),
        private_exact_digests=private_authority_digests,
        allowed_fingerprint_values_by_path=assessor_fp_allowlist,
        forbidden_accessions_upper=combined_forbidden_acc_upper,
        context=f"session[{checked_session_id}].assessor_packet",
    )

    private_audit_payload: dict[str, Any] = {
        "schema": HUMAN_PRIVATE_SESSION_PACKET_AUDIT_SCHEMA,
        "stage3_status": "human_private_session_packet_audit_bound_result_free",
        "convention_version": HUMAN_CONVENTION_VERSION,
        "convention_status": HUMAN_CONVENTION_STATUS,
        "epistemic_limits_note": HUMAN_PROJECTION_EPISTEMIC_LIMITS_NOTE,
        "synthetic_fixture": True,
        "contract_id": verified_contract["contract_id"],
        "human_allocation_contract_sha256": verified_contract[
            "human_allocation_contract_sha256"
        ],
        "authority_sha256": verified_contract["authority_sha256"],
        "identity_authority_source_carrier_kind": derived_identity_authority[
            "source_carrier_kind"
        ],
        "identity_authority_source_sha256": derived_identity_authority[
            "identity_authority_source_sha256"
        ],
        "identity_authority_normalized_sha256": derived_identity_authority[
            "identity_authority_normalized_sha256"
        ],
        "identity_authority_private_source_json_text": derived_identity_authority[
            "private_source_json_text"
        ],
        "private_identity_authority_audit": copy.deepcopy(
            derived_identity_authority
        ),
        "artifact_identity_screening": copy.deepcopy(
            artifact_identity_screening
        ),
        "schedule_id": target_schedule["schedule_id"],
        "schedule_sha256": target_schedule["schedule_sha256"],
        "custodian_seal_sha256": rsleep_audit["custodian_seal_sha256"],
        "session_id": checked_session_id,
        "trajectory_id": trajectory_id,
        "target_id": target_id,
        "tier": verified_session["tier"],
        "track_id": track_id,
        "arm_id": RSLEEP_COMPARATIVE_HUMAN_ARM_IDS[0],
        "refiner_id": refiner_id,
        "refiner_ids": list(refiner_ids),
        "refiner_qualification_record_sha256": refiner_qual_by_id[refiner_id][
            "qualification_record_sha256"
        ],
        "role": verified_session["role"],
        "participation_kind": verified_session["participation_kind"],
        "repeat_of": repeat_of,
        "chronology_index": verified_session["chronology_index"],
        "original_chronology_index": verified_session["original_chronology_index"],
        "scheduled_disposition": verified_contract["human_scheduled_disposition"],
        "in_all_comparative_lock_barrier": True,
        "all_comparative_lock_barrier_trajectory_ids": list(
            target_schedule["all_comparative_lock_barrier_trajectory_ids"]
        ),
        "frozen_input_bundle_sha256": verified_session["frozen_input_bundle_sha256"],
        "session_provenance_sha256": session_provenance_sha256,
        "executor_packet_id": executor_packet["executor_packet_id"],
        "executor_public_session_id": executor_packet["session_id"],
        "executor_public_target_id": executor_packet["target_id"],
        "executor_public_track_id": executor_packet["track_id"],
        "executor_packet_sha256": executor_packet["executor_packet_sha256"],
        "assessor_packet_id": assessor_packet["assessor_packet_id"],
        "assessor_private_session_alias_id": public_alias_bindings[
            "assessor_private_session_alias_id"
        ],
        "assessor_public_target_id": assessor_packet["target_id"],
        "assessor_public_track_id": assessor_packet["track_id"],
        "assessor_packet_sha256": assessor_packet["assessor_packet_sha256"],
        "public_alias_bindings": copy.deepcopy(public_alias_bindings),
        "original_private_starting_model_relpath": projected_artifact_bundle[
            "original_private_starting_model_relpath"
        ],
        "original_private_common_analysis_derivative_relpath": (
            projected_artifact_bundle[
                "original_private_common_analysis_derivative_relpath"
            ]
        ),
        "original_private_allowed_restraints": copy.deepcopy(
            projected_artifact_bundle["original_private_allowed_restraints"]
        ),
        "original_private_allowed_restraints_digest_sha256": (
            projected_artifact_bundle[
                "original_private_allowed_restraints_digest_sha256"
            ]
        ),
        "original_private_artifacts": copy.deepcopy(canonical_artifacts),
        "public_starting_model_relpath": projected_artifact_bundle[
            "public_starting_model_relpath"
        ],
        "public_common_analysis_derivative_relpath": projected_artifact_bundle[
            "public_common_analysis_derivative_relpath"
        ],
        "public_allowed_restraints": copy.deepcopy(
            projected_artifact_bundle["public_allowed_restraints"]
        ),
        "public_allowed_restraints_digest_sha256": projected_artifact_bundle[
            "public_allowed_restraints_digest_sha256"
        ],
        "public_projected_artifacts": copy.deepcopy(public_projected_artifacts),
        "private_to_public_artifact_bindings": copy.deepcopy(
            private_to_public_artifact_bindings
        ),
        "rsleep_packet_audit_sha256": rsleep_audit["comparative_packet_audit_sha256"],
        "rsleep_packet_audit": rsleep_audit,
        "private_packet_metadata": normalized_private_metadata,
        "private_packet_metadata_sha256": canonical_json_sha256(
            normalized_private_metadata
        ),
        "readout_contract": normalized_readout_contract,
        "readout_contract_sha256": canonical_json_sha256(normalized_readout_contract),
        "checked_forbidden_identity_token_count": artifact_identity_screening[
            "checked_forbidden_identity_token_count"
        ],
        "checked_forbidden_pdb_accession_count": len(combined_forbidden_acc_tuple),
        "real_world_identity_or_anonymity_verified": False,
        "qualification_claims_independently_verified": False,
        "real_human_enrollment_verified": False,
        "full_study_allocation_reconciled": False,
        "full_allocation_manifest_exposed": False,
        "repeat_linkage_exposed": False,
        "refiner_identity_or_qualification_exposed": False,
        "private_metadata_exposed": False,
        "structural_or_pretraining_anonymity_proven": False,
        "unseen_runtime_or_enclave_isolation_proven": False,
        "packet_supplied_blacklist_sufficient": False,
        "runtime_execution_events_fabricated": False,
        "session_started": False,
        "session_completed": False,
    }
    private_session_audit = stamp_result_free_receipt(private_audit_payload)
    private_session_audit["private_session_audit_sha256"] = canonical_json_sha256(
        private_session_audit
    )

    return {
        "executor_packet": executor_packet,
        "assessor_packet": assessor_packet,
        "private_session_audit": private_session_audit,
    }


def verify_human_executor_packet_projection(
    executor_packet_doc: bytes | Mapping[str, Any],
    *,
    session_id: str,
    allocation_contract: bytes | Mapping[str, Any],
    independent_authority: bytes | Mapping[str, Any],
    independent_identity_authority: bytes | Mapping[str, Any],
    expected_identity_authority_sha256: str,
    target_inputs_by_id: Mapping[str, Mapping[str, Any]],
    refiner_qualifications: Sequence[Mapping[str, Any]] | Mapping[str, Mapping[str, Any]],
    custodian_seal: bytes | Mapping[str, Any],
    expected_custodian_id: str,
    expected_synthetic_hmac_key: bytes,
    parent_mtz_bytes: bytes,
    forbidden_pdb_accessions: Sequence[str],
    session_inputs_by_session_id: Mapping[str, Mapping[str, Any]] | None = None,
    common_analysis_derivative_bytes: bytes | None = None,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    starting_model_bytes: bytes | None = None,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None = None,
    artifact_bytes_by_relpath: Mapping[str, bytes] | None = None,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    transformation_manifest: bytes | Mapping[str, Any] | None = None,
    private_packet_metadata: Mapping[str, Any] | None = None,
    readout_contract: Mapping[str, Any] | None = None,
    expected_executor_packet_sha256: str | None = None,
    expected_schedules_by_target_id: (
        Mapping[str, bytes | Mapping[str, Any]] | None
    ) = None,
    expected_contract_id: str | None = None,
    default_track_id: str = "clean_null",
    human_scheduled_disposition: str = "pending_human_session",
    schedule_id_prefix: str = "sched_stage3",
    computational_trajectory_ids_by_target_and_arm: (
        Mapping[str, Mapping[str, str]] | None
    ) = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a human executor session packet projection via full authoritative source replay."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_human_executor_packet_projection",
    )
    forbidden_acc_tuple, _ = _require_non_empty_forbidden_pdb_accessions(
        forbidden_pdb_accessions
    )
    checked_expected_identity_sha = validate_sha256(
        expected_identity_authority_sha256,
        field_name="expected_identity_authority_sha256",
    )

    if isinstance(executor_packet_doc, bytes):
        doc: dict[str, Any] = parse_strict_json_bytes(
            executor_packet_doc,
            field_name="executor_packet_doc",
        )
    elif isinstance(executor_packet_doc, Mapping):
        doc = copy.deepcopy(dict(executor_packet_doc))
    else:
        raise ValueError(
            "executor_packet_doc must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(executor_packet_doc).__name__}."
        )

    _assert_no_forged_human_claims(doc, context="executor_packet_doc")

    forbidden_present = sorted(set(doc.keys()) & _FORBIDDEN_EXECUTOR_PACKET_KEYS)
    if forbidden_present:
        raise ValueError(
            "executor_packet_doc leaks forbidden Custodian-private or unblinded field(s): "
            f"{forbidden_present}."
        )
    unknown_keys = sorted(set(doc.keys()) - _ALLOWED_EXECUTOR_PACKET_KEYS)
    if unknown_keys:
        raise ValueError(
            f"executor_packet_doc contains unsupported field(s): {unknown_keys}."
        )
    missing_keys = sorted(_ALLOWED_EXECUTOR_PACKET_KEYS - set(doc.keys()))
    if missing_keys:
        raise ValueError(
            f"executor_packet_doc is missing required field(s): {missing_keys}."
        )

    if doc.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"executor_packet_doc.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {doc.get('registration_status')!r}."
        )
    if doc.get("selected_identifier") is not None:
        raise ValueError("executor_packet_doc.selected_identifier must be None.")
    if (
        validate_strict_bool(
            doc.get("synthetic_fixture"),
            field_name="executor_packet_doc.synthetic_fixture",
        )
        is not True
    ):
        raise ValueError("executor_packet_doc.synthetic_fixture must be True.")

    for false_flag in _REQUIRED_EXECUTOR_FALSE_FLAGS:
        val = validate_strict_bool(
            doc.get(false_flag),
            field_name=f"executor_packet_doc.{false_flag}",
        )
        if val is not False:
            raise ValueError(
                f"executor_packet_doc.{false_flag} must be False, got {val!r}."
            )

    if doc.get("allowed_interactive_model_builder") != HUMAN_ALLOWED_INTERACTIVE_MODEL_BUILDER:
        raise ValueError(
            "executor_packet_doc.allowed_interactive_model_builder must be "
            f"{HUMAN_ALLOWED_INTERACTIVE_MODEL_BUILDER!r}, got "
            f"{doc.get('allowed_interactive_model_builder')!r}."
        )
    if doc.get("allowed_phenix_programs") != list(HUMAN_ALLOWED_PHENIX_PROGRAMS):
        raise ValueError(
            "executor_packet_doc.allowed_phenix_programs must match U13 allowlist "
            f"{list(HUMAN_ALLOWED_PHENIX_PROGRAMS)}, got {doc.get('allowed_phenix_programs')!r}."
        )
    if doc.get("allowed_toolkit") != list(HUMAN_ALLOWED_TOOLKIT):
        raise ValueError(
            "executor_packet_doc.allowed_toolkit must match U13 toolkit "
            f"{list(HUMAN_ALLOWED_TOOLKIT)}, got {doc.get('allowed_toolkit')!r}."
        )
    if (
        validate_strict_int(
            doc.get("max_wall_clock_seconds"),
            field_name="executor_packet_doc.max_wall_clock_seconds",
            min_value=1,
        )
        != HUMAN_MAX_WALL_CLOCK_SECONDS
    ):
        raise ValueError(
            f"executor_packet_doc.max_wall_clock_seconds must be {HUMAN_MAX_WALL_CLOCK_SECONDS}."
        )
    if (
        validate_strict_int(
            doc.get("max_refinement_cycles"),
            field_name="executor_packet_doc.max_refinement_cycles",
            min_value=1,
        )
        != HUMAN_MAX_REFINEMENT_CYCLES
    ):
        raise ValueError(
            f"executor_packet_doc.max_refinement_cycles must be {HUMAN_MAX_REFINEMENT_CYCLES}."
        )

    _validate_redaction_obligation_dicts_on_projection(
        doc,
        context="executor_packet_doc",
    )

    declared_sha = validate_sha256(
        doc.get("executor_packet_sha256"),
        field_name="executor_packet_doc.executor_packet_sha256",
    )
    verify_optional_expected_sha256(
        declared_sha,
        expected_executor_packet_sha256,
        field_name="executor_packet_doc.executor_packet_sha256",
    )
    unsigned_doc = {k: v for k, v in doc.items() if k != "executor_packet_sha256"}
    if canonical_json_sha256(unsigned_doc) != declared_sha:
        raise ValueError(
            "executor_packet_doc.executor_packet_sha256 does not match "
            "canonical_json_sha256(executor_packet_doc)."
        )

    rebuilt_bundle = build_human_session_packet_projections(
        session_id=session_id,
        allocation_contract=allocation_contract,
        independent_authority=independent_authority,
        independent_identity_authority=independent_identity_authority,
        expected_identity_authority_sha256=checked_expected_identity_sha,
        target_inputs_by_id=target_inputs_by_id,
        refiner_qualifications=refiner_qualifications,
        custodian_seal=custodian_seal,
        expected_custodian_id=expected_custodian_id,
        expected_synthetic_hmac_key=expected_synthetic_hmac_key,
        parent_mtz_bytes=parent_mtz_bytes,
        forbidden_pdb_accessions=forbidden_acc_tuple,
        session_inputs_by_session_id=session_inputs_by_session_id,
        common_analysis_derivative_bytes=common_analysis_derivative_bytes,
        hygiene_matched_pre_rsleep_control_bytes=(
            hygiene_matched_pre_rsleep_control_bytes
        ),
        starting_model_bytes=starting_model_bytes,
        allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
        artifact_bytes_by_relpath=artifact_bytes_by_relpath,
        plan_receipt=plan_receipt,
        transformation_manifest=transformation_manifest,
        private_packet_metadata=private_packet_metadata,
        readout_contract=readout_contract,
        expected_schedules_by_target_id=expected_schedules_by_target_id,
        expected_contract_id=expected_contract_id,
        default_track_id=default_track_id,
        human_scheduled_disposition=human_scheduled_disposition,
        schedule_id_prefix=schedule_id_prefix,
        computational_trajectory_ids_by_target_and_arm=(
            computational_trajectory_ids_by_target_and_arm
        ),
        synthetic_fixture=True,
    )
    rebuilt_exec = rebuilt_bundle["executor_packet"]
    private_audit = rebuilt_bundle["private_session_audit"]
    alias_bindings = private_audit["public_alias_bindings"]

    exec_fp_allowlist = _build_verified_projection_fingerprint_allowlist(
        rebuilt_exec,
        packet_sha_field="executor_packet_sha256",
        alias_fields=("executor_packet_id", "session_id", "target_id", "track_id"),
        declared_self_consistent_packet_sha256=declared_sha,
    )
    _screen_executor_packet_content(
        doc,
        refiner_ids=private_audit["refiner_ids"],
        trajectory_id=private_audit["trajectory_id"],
        repeat_of=private_audit["repeat_of"],
        frozen_input_bundle_sha256=private_audit["frozen_input_bundle_sha256"],
        forbidden_identity_tokens=private_audit[
            "private_identity_authority_audit"
        ]["derived_forbidden_identity_tokens"],
        assessor_alias_tokens=(
            alias_bindings["assessor_packet_id"],
            alias_bindings["assessor_private_session_alias_id"],
            alias_bindings["assessor_target_id"],
            alias_bindings["assessor_track_id"],
        ),
        private_exact_digests=(
            private_audit["identity_authority_source_sha256"],
            private_audit["identity_authority_normalized_sha256"],
        ),
        allowed_fingerprint_values_by_path=exec_fp_allowlist,
        forbidden_accessions_upper=set(
            private_audit["private_identity_authority_audit"][
                "derived_forbidden_pdb_accessions"
            ]
        ),
        context="executor_packet_doc",
    )

    if doc.get("schema") != HUMAN_EXECUTOR_PACKET_SCHEMA:
        raise ValueError(
            f"executor_packet_doc.schema must be {HUMAN_EXECUTOR_PACKET_SCHEMA!r}, "
            f"got {doc.get('schema')!r}."
        )
    if (
        doc.get("stage3_status")
        != "human_executor_session_packet_projected_result_free"
    ):
        raise ValueError(
            "executor_packet_doc.stage3_status must be "
            "'human_executor_session_packet_projected_result_free', "
            f"got {doc.get('stage3_status')!r}."
        )
    if doc.get("epistemic_limits_note") != HUMAN_PROJECTION_EPISTEMIC_LIMITS_NOTE:
        raise ValueError(
            "executor_packet_doc.epistemic_limits_note does not match "
            "HUMAN_PROJECTION_EPISTEMIC_LIMITS_NOTE."
        )

    if doc.get("session_id") != rebuilt_exec["session_id"]:
        raise ValueError(
            f"executor_packet_doc.session_id ({doc.get('session_id')!r}) does not match "
            f"authoritative session_id ({rebuilt_exec['session_id']!r})."
        )
    if doc.get("target_id") != rebuilt_exec["target_id"]:
        raise ValueError(
            f"executor_packet_doc.target_id ({doc.get('target_id')!r}) does not match "
            f"authoritative target_id ({rebuilt_exec['target_id']!r})."
        )
    if doc.get("track_id") != rebuilt_exec["track_id"]:
        raise ValueError(
            f"executor_packet_doc.track_id ({doc.get('track_id')!r}) does not match "
            f"authoritative track_id ({rebuilt_exec['track_id']!r})."
        )
    if doc.get("executor_packet_id") != rebuilt_exec["executor_packet_id"]:
        raise ValueError(
            f"executor_packet_doc.executor_packet_id ({doc.get('executor_packet_id')!r}) "
            "does not match authoritative session-bound executor_packet_id "
            f"({rebuilt_exec['executor_packet_id']!r})."
        )
    if doc.get("artifacts") != rebuilt_exec["artifacts"]:
        raise ValueError(
            "executor_packet_doc.artifacts does not match authoritative source replay."
        )
    if (
        doc.get("executor_packet_sha256") != rebuilt_exec["executor_packet_sha256"]
        or doc != rebuilt_exec
    ):
        raise ValueError(
            "executor_packet_doc content or executor_packet_sha256 does not match "
            "authoritative recomputed executor packet projection."
        )
    return rebuilt_exec


def verify_human_assessor_packet_projection(
    assessor_packet_doc: bytes | Mapping[str, Any],
    *,
    session_id: str,
    allocation_contract: bytes | Mapping[str, Any],
    independent_authority: bytes | Mapping[str, Any],
    independent_identity_authority: bytes | Mapping[str, Any],
    expected_identity_authority_sha256: str,
    target_inputs_by_id: Mapping[str, Mapping[str, Any]],
    refiner_qualifications: Sequence[Mapping[str, Any]] | Mapping[str, Mapping[str, Any]],
    custodian_seal: bytes | Mapping[str, Any],
    expected_custodian_id: str,
    expected_synthetic_hmac_key: bytes,
    parent_mtz_bytes: bytes,
    forbidden_pdb_accessions: Sequence[str],
    session_inputs_by_session_id: Mapping[str, Mapping[str, Any]] | None = None,
    common_analysis_derivative_bytes: bytes | None = None,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    starting_model_bytes: bytes | None = None,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None = None,
    artifact_bytes_by_relpath: Mapping[str, bytes] | None = None,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    transformation_manifest: bytes | Mapping[str, Any] | None = None,
    private_packet_metadata: Mapping[str, Any] | None = None,
    readout_contract: Mapping[str, Any] | None = None,
    expected_assessor_packet_sha256: str | None = None,
    expected_schedules_by_target_id: (
        Mapping[str, bytes | Mapping[str, Any]] | None
    ) = None,
    expected_contract_id: str | None = None,
    default_track_id: str = "clean_null",
    human_scheduled_disposition: str = "pending_human_session",
    schedule_id_prefix: str = "sched_stage3",
    computational_trajectory_ids_by_target_and_arm: (
        Mapping[str, Mapping[str, str]] | None
    ) = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify a blinded assessor packet projection via full authoritative source replay."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_human_assessor_packet_projection",
    )
    forbidden_acc_tuple, _ = _require_non_empty_forbidden_pdb_accessions(
        forbidden_pdb_accessions
    )
    checked_expected_identity_sha = validate_sha256(
        expected_identity_authority_sha256,
        field_name="expected_identity_authority_sha256",
    )

    if isinstance(assessor_packet_doc, bytes):
        doc: dict[str, Any] = parse_strict_json_bytes(
            assessor_packet_doc,
            field_name="assessor_packet_doc",
        )
    elif isinstance(assessor_packet_doc, Mapping):
        doc = copy.deepcopy(dict(assessor_packet_doc))
    else:
        raise ValueError(
            "assessor_packet_doc must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(assessor_packet_doc).__name__}."
        )

    _assert_no_forged_human_claims(doc, context="assessor_packet_doc")

    forbidden_present = sorted(set(doc.keys()) & _FORBIDDEN_ASSESSOR_PACKET_KEYS)
    if forbidden_present:
        raise ValueError(
            "assessor_packet_doc leaks forbidden unblinded or toolkit/session/arm field(s): "
            f"{forbidden_present}."
        )
    unknown_keys = sorted(set(doc.keys()) - _ALLOWED_ASSESSOR_PACKET_KEYS)
    if unknown_keys:
        raise ValueError(
            f"assessor_packet_doc contains unsupported field(s): {unknown_keys}."
        )
    missing_keys = sorted(_ALLOWED_ASSESSOR_PACKET_KEYS - set(doc.keys()))
    if missing_keys:
        raise ValueError(
            f"assessor_packet_doc is missing required field(s): {missing_keys}."
        )

    if doc.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"assessor_packet_doc.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {doc.get('registration_status')!r}."
        )
    if doc.get("selected_identifier") is not None:
        raise ValueError("assessor_packet_doc.selected_identifier must be None.")
    if (
        validate_strict_bool(
            doc.get("synthetic_fixture"),
            field_name="assessor_packet_doc.synthetic_fixture",
        )
        is not True
    ):
        raise ValueError("assessor_packet_doc.synthetic_fixture must be True.")

    for false_flag in _REQUIRED_ASSESSOR_FALSE_FLAGS:
        val = validate_strict_bool(
            doc.get(false_flag),
            field_name=f"assessor_packet_doc.{false_flag}",
        )
        if val is not False:
            raise ValueError(
                f"assessor_packet_doc.{false_flag} must be False, got {val!r}."
            )

    _validate_redaction_obligation_dicts_on_projection(
        doc,
        context="assessor_packet_doc",
    )

    declared_sha = validate_sha256(
        doc.get("assessor_packet_sha256"),
        field_name="assessor_packet_doc.assessor_packet_sha256",
    )
    verify_optional_expected_sha256(
        declared_sha,
        expected_assessor_packet_sha256,
        field_name="assessor_packet_doc.assessor_packet_sha256",
    )
    unsigned_doc = {k: v for k, v in doc.items() if k != "assessor_packet_sha256"}
    if canonical_json_sha256(unsigned_doc) != declared_sha:
        raise ValueError(
            "assessor_packet_doc.assessor_packet_sha256 does not match "
            "canonical_json_sha256(assessor_packet_doc)."
        )

    rebuilt_bundle = build_human_session_packet_projections(
        session_id=session_id,
        allocation_contract=allocation_contract,
        independent_authority=independent_authority,
        independent_identity_authority=independent_identity_authority,
        expected_identity_authority_sha256=checked_expected_identity_sha,
        target_inputs_by_id=target_inputs_by_id,
        refiner_qualifications=refiner_qualifications,
        custodian_seal=custodian_seal,
        expected_custodian_id=expected_custodian_id,
        expected_synthetic_hmac_key=expected_synthetic_hmac_key,
        parent_mtz_bytes=parent_mtz_bytes,
        forbidden_pdb_accessions=forbidden_acc_tuple,
        session_inputs_by_session_id=session_inputs_by_session_id,
        common_analysis_derivative_bytes=common_analysis_derivative_bytes,
        hygiene_matched_pre_rsleep_control_bytes=(
            hygiene_matched_pre_rsleep_control_bytes
        ),
        starting_model_bytes=starting_model_bytes,
        allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
        artifact_bytes_by_relpath=artifact_bytes_by_relpath,
        plan_receipt=plan_receipt,
        transformation_manifest=transformation_manifest,
        private_packet_metadata=private_packet_metadata,
        readout_contract=readout_contract,
        expected_schedules_by_target_id=expected_schedules_by_target_id,
        expected_contract_id=expected_contract_id,
        default_track_id=default_track_id,
        human_scheduled_disposition=human_scheduled_disposition,
        schedule_id_prefix=schedule_id_prefix,
        computational_trajectory_ids_by_target_and_arm=(
            computational_trajectory_ids_by_target_and_arm
        ),
        synthetic_fixture=True,
    )
    rebuilt_assessor = rebuilt_bundle["assessor_packet"]
    private_audit = rebuilt_bundle["private_session_audit"]
    alias_bindings = private_audit["public_alias_bindings"]

    assessor_fp_allowlist = _build_verified_projection_fingerprint_allowlist(
        rebuilt_assessor,
        packet_sha_field="assessor_packet_sha256",
        alias_fields=("assessor_packet_id", "target_id", "track_id"),
        declared_self_consistent_packet_sha256=declared_sha,
    )
    _screen_assessor_packet_content(
        doc,
        session_id=private_audit["session_id"],
        trajectory_id=private_audit["trajectory_id"],
        executor_packet_id=private_audit["executor_packet_id"],
        refiner_ids=private_audit["refiner_ids"],
        arm_id=private_audit["arm_id"],
        repeat_of=private_audit["repeat_of"],
        frozen_input_bundle_sha256=private_audit["frozen_input_bundle_sha256"],
        forbidden_identity_tokens=private_audit[
            "private_identity_authority_audit"
        ]["derived_forbidden_identity_tokens"],
        executor_alias_tokens=(
            alias_bindings["executor_packet_id"],
            alias_bindings["executor_session_id"],
            alias_bindings["executor_target_id"],
            alias_bindings["executor_track_id"],
            alias_bindings["assessor_private_session_alias_id"],
        ),
        private_exact_digests=(
            private_audit["identity_authority_source_sha256"],
            private_audit["identity_authority_normalized_sha256"],
        ),
        allowed_fingerprint_values_by_path=assessor_fp_allowlist,
        forbidden_accessions_upper=set(
            private_audit["private_identity_authority_audit"][
                "derived_forbidden_pdb_accessions"
            ]
        ),
        context="assessor_packet_doc",
    )

    if doc.get("schema") != HUMAN_ASSESSOR_PACKET_SCHEMA:
        raise ValueError(
            f"assessor_packet_doc.schema must be {HUMAN_ASSESSOR_PACKET_SCHEMA!r}, "
            f"got {doc.get('schema')!r}."
        )
    if doc.get("stage3_status") != ASSESSOR_PACKET_STAGE3_STATUS:
        raise ValueError(
            f"assessor_packet_doc.stage3_status must be {ASSESSOR_PACKET_STAGE3_STATUS!r}, "
            f"got {doc.get('stage3_status')!r}."
        )
    if doc.get("epistemic_limits_note") != ASSESSOR_PROJECTION_EPISTEMIC_LIMITS_NOTE:
        raise ValueError(
            "assessor_packet_doc.epistemic_limits_note does not match "
            "ASSESSOR_PROJECTION_EPISTEMIC_LIMITS_NOTE."
        )

    if doc.get("assessor_packet_id") != rebuilt_assessor["assessor_packet_id"]:
        raise ValueError(
            f"assessor_packet_doc.assessor_packet_id ({doc.get('assessor_packet_id')!r}) "
            "and/or session-keyed target_id/track_id alias does not match authoritative "
            f"session-bound assessor_packet_id ({rebuilt_assessor['assessor_packet_id']!r}); "
            "another-session or another-target projection swap detected."
        )
    if doc.get("target_id") != rebuilt_assessor["target_id"]:
        raise ValueError(
            f"assessor_packet_doc.target_id ({doc.get('target_id')!r}) does not match "
            f"authoritative target_id ({rebuilt_assessor['target_id']!r})."
        )
    if doc.get("track_id") != rebuilt_assessor["track_id"]:
        raise ValueError(
            f"assessor_packet_doc.track_id ({doc.get('track_id')!r}) does not match "
            f"authoritative track_id ({rebuilt_assessor['track_id']!r})."
        )
    if doc.get("artifacts") != rebuilt_assessor["artifacts"]:
        raise ValueError(
            "assessor_packet_doc.artifacts does not match authoritative source replay."
        )
    if (
        doc.get("assessor_packet_sha256") != rebuilt_assessor["assessor_packet_sha256"]
        or doc != rebuilt_assessor
    ):
        raise ValueError(
            "assessor_packet_doc content or assessor_packet_sha256 does not match "
            "authoritative recomputed assessor packet projection."
        )
    return rebuilt_assessor


def verify_human_session_packet_projections(
    projections_bundle: bytes | Mapping[str, Any],
    *,
    session_id: str,
    allocation_contract: bytes | Mapping[str, Any],
    independent_authority: bytes | Mapping[str, Any],
    independent_identity_authority: bytes | Mapping[str, Any],
    expected_identity_authority_sha256: str,
    target_inputs_by_id: Mapping[str, Mapping[str, Any]],
    refiner_qualifications: Sequence[Mapping[str, Any]] | Mapping[str, Mapping[str, Any]],
    custodian_seal: bytes | Mapping[str, Any],
    expected_custodian_id: str,
    expected_synthetic_hmac_key: bytes,
    parent_mtz_bytes: bytes,
    forbidden_pdb_accessions: Sequence[str],
    session_inputs_by_session_id: Mapping[str, Mapping[str, Any]] | None = None,
    common_analysis_derivative_bytes: bytes | None = None,
    hygiene_matched_pre_rsleep_control_bytes: bytes | None = None,
    starting_model_bytes: bytes | None = None,
    allowed_restraint_bytes_by_id: Mapping[str, bytes] | None = None,
    artifact_bytes_by_relpath: Mapping[str, bytes] | None = None,
    plan_receipt: bytes | Mapping[str, Any] | None = None,
    transformation_manifest: bytes | Mapping[str, Any] | None = None,
    private_packet_metadata: Mapping[str, Any] | None = None,
    readout_contract: Mapping[str, Any] | None = None,
    expected_schedules_by_target_id: (
        Mapping[str, bytes | Mapping[str, Any]] | None
    ) = None,
    expected_contract_id: str | None = None,
    default_track_id: str = "clean_null",
    human_scheduled_disposition: str = "pending_human_session",
    schedule_id_prefix: str = "sched_stage3",
    computational_trajectory_ids_by_target_and_arm: (
        Mapping[str, Mapping[str, str]] | None
    ) = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Verify the complete {executor_packet, assessor_packet, private_session_audit} session bundle via full source replay."""
    _reject_extra_kwargs(
        extra_kwargs,
        context="verify_human_session_packet_projections",
    )
    forbidden_acc_tuple, _ = _require_non_empty_forbidden_pdb_accessions(
        forbidden_pdb_accessions
    )
    checked_expected_identity_sha = validate_sha256(
        expected_identity_authority_sha256,
        field_name="expected_identity_authority_sha256",
    )

    if isinstance(projections_bundle, bytes):
        bundle: dict[str, Any] = parse_strict_json_bytes(
            projections_bundle,
            field_name="projections_bundle",
        )
    elif isinstance(projections_bundle, Mapping):
        bundle = copy.deepcopy(dict(projections_bundle))
    else:
        raise ValueError(
            "projections_bundle must be raw UTF-8 JSON bytes or a mapping, "
            f"got {type(projections_bundle).__name__}."
        )

    expected_bundle_keys = {
        "executor_packet",
        "assessor_packet",
        "private_session_audit",
    }
    if set(bundle.keys()) != expected_bundle_keys:
        raise ValueError(
            f"projections_bundle keys must be {sorted(expected_bundle_keys)}, "
            f"got {sorted(bundle.keys())}."
        )

    verified_exec = verify_human_executor_packet_projection(
        bundle["executor_packet"],
        session_id=session_id,
        allocation_contract=allocation_contract,
        independent_authority=independent_authority,
        independent_identity_authority=independent_identity_authority,
        expected_identity_authority_sha256=checked_expected_identity_sha,
        target_inputs_by_id=target_inputs_by_id,
        refiner_qualifications=refiner_qualifications,
        custodian_seal=custodian_seal,
        expected_custodian_id=expected_custodian_id,
        expected_synthetic_hmac_key=expected_synthetic_hmac_key,
        parent_mtz_bytes=parent_mtz_bytes,
        forbidden_pdb_accessions=forbidden_acc_tuple,
        session_inputs_by_session_id=session_inputs_by_session_id,
        common_analysis_derivative_bytes=common_analysis_derivative_bytes,
        hygiene_matched_pre_rsleep_control_bytes=(
            hygiene_matched_pre_rsleep_control_bytes
        ),
        starting_model_bytes=starting_model_bytes,
        allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
        artifact_bytes_by_relpath=artifact_bytes_by_relpath,
        plan_receipt=plan_receipt,
        transformation_manifest=transformation_manifest,
        private_packet_metadata=private_packet_metadata,
        readout_contract=readout_contract,
        expected_schedules_by_target_id=expected_schedules_by_target_id,
        expected_contract_id=expected_contract_id,
        default_track_id=default_track_id,
        human_scheduled_disposition=human_scheduled_disposition,
        schedule_id_prefix=schedule_id_prefix,
        computational_trajectory_ids_by_target_and_arm=(
            computational_trajectory_ids_by_target_and_arm
        ),
    )
    verified_assessor = verify_human_assessor_packet_projection(
        bundle["assessor_packet"],
        session_id=session_id,
        allocation_contract=allocation_contract,
        independent_authority=independent_authority,
        independent_identity_authority=independent_identity_authority,
        expected_identity_authority_sha256=checked_expected_identity_sha,
        target_inputs_by_id=target_inputs_by_id,
        refiner_qualifications=refiner_qualifications,
        custodian_seal=custodian_seal,
        expected_custodian_id=expected_custodian_id,
        expected_synthetic_hmac_key=expected_synthetic_hmac_key,
        parent_mtz_bytes=parent_mtz_bytes,
        forbidden_pdb_accessions=forbidden_acc_tuple,
        session_inputs_by_session_id=session_inputs_by_session_id,
        common_analysis_derivative_bytes=common_analysis_derivative_bytes,
        hygiene_matched_pre_rsleep_control_bytes=(
            hygiene_matched_pre_rsleep_control_bytes
        ),
        starting_model_bytes=starting_model_bytes,
        allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
        artifact_bytes_by_relpath=artifact_bytes_by_relpath,
        plan_receipt=plan_receipt,
        transformation_manifest=transformation_manifest,
        private_packet_metadata=private_packet_metadata,
        readout_contract=readout_contract,
        expected_schedules_by_target_id=expected_schedules_by_target_id,
        expected_contract_id=expected_contract_id,
        default_track_id=default_track_id,
        human_scheduled_disposition=human_scheduled_disposition,
        schedule_id_prefix=schedule_id_prefix,
        computational_trajectory_ids_by_target_and_arm=(
            computational_trajectory_ids_by_target_and_arm
        ),
    )

    raw_audit = bundle["private_session_audit"]
    if not isinstance(raw_audit, Mapping):
        raise ValueError("projections_bundle.private_session_audit must be a mapping.")
    audit_doc = copy.deepcopy(dict(raw_audit))
    _assert_no_forged_human_claims(
        audit_doc,
        context="projections_bundle.private_session_audit",
    )
    if audit_doc.get("schema") != HUMAN_PRIVATE_SESSION_PACKET_AUDIT_SCHEMA:
        raise ValueError(
            "projections_bundle.private_session_audit.schema must be "
            f"{HUMAN_PRIVATE_SESSION_PACKET_AUDIT_SCHEMA!r}."
        )
    declared_audit_sha = validate_sha256(
        audit_doc.get("private_session_audit_sha256"),
        field_name="projections_bundle.private_session_audit.private_session_audit_sha256",
    )
    unsigned_audit = {
        k: v for k, v in audit_doc.items() if k != "private_session_audit_sha256"
    }
    if canonical_json_sha256(unsigned_audit) != declared_audit_sha:
        raise ValueError(
            "projections_bundle.private_session_audit.private_session_audit_sha256 "
            "does not match canonical_json_sha256(private_session_audit)."
        )

    rebuilt_bundle = build_human_session_packet_projections(
        session_id=session_id,
        allocation_contract=allocation_contract,
        independent_authority=independent_authority,
        independent_identity_authority=independent_identity_authority,
        expected_identity_authority_sha256=checked_expected_identity_sha,
        target_inputs_by_id=target_inputs_by_id,
        refiner_qualifications=refiner_qualifications,
        custodian_seal=custodian_seal,
        expected_custodian_id=expected_custodian_id,
        expected_synthetic_hmac_key=expected_synthetic_hmac_key,
        parent_mtz_bytes=parent_mtz_bytes,
        forbidden_pdb_accessions=forbidden_acc_tuple,
        session_inputs_by_session_id=session_inputs_by_session_id,
        common_analysis_derivative_bytes=common_analysis_derivative_bytes,
        hygiene_matched_pre_rsleep_control_bytes=(
            hygiene_matched_pre_rsleep_control_bytes
        ),
        starting_model_bytes=starting_model_bytes,
        allowed_restraint_bytes_by_id=allowed_restraint_bytes_by_id,
        artifact_bytes_by_relpath=artifact_bytes_by_relpath,
        plan_receipt=plan_receipt,
        transformation_manifest=transformation_manifest,
        private_packet_metadata=private_packet_metadata,
        readout_contract=readout_contract,
        expected_schedules_by_target_id=expected_schedules_by_target_id,
        expected_contract_id=expected_contract_id,
        default_track_id=default_track_id,
        human_scheduled_disposition=human_scheduled_disposition,
        schedule_id_prefix=schedule_id_prefix,
        computational_trajectory_ids_by_target_and_arm=(
            computational_trajectory_ids_by_target_and_arm
        ),
        synthetic_fixture=True,
    )
    _verify_private_to_public_artifact_descriptor_bindings(
        audit_doc,
        rebuilt_private_audit=rebuilt_bundle["private_session_audit"],
    )
    if (
        audit_doc != rebuilt_bundle["private_session_audit"]
        or verified_exec != rebuilt_bundle["executor_packet"]
        or verified_assessor != rebuilt_bundle["assessor_packet"]
    ):
        raise ValueError(
            "projections_bundle does not match authoritative recomputed session packet projections."
        )
    return rebuilt_bundle


__all__ = [
    "ASSESSOR_BLINDED_PACKET_SCHEMA",
    "ASSESSOR_PACKET_STAGE3_STATUS",
    "ASSESSOR_PROJECTION_EPISTEMIC_LIMITS_NOTE",
    "HUMAN_ALLOCATION_CONTRACT_SCHEMA",
    "HUMAN_ALLOCATION_EPISTEMIC_LIMITS_NOTE",
    "HUMAN_ALLOWED_INTERACTIVE_MODEL_BUILDER",
    "HUMAN_ALLOWED_PHENIX_PROGRAMS",
    "HUMAN_ALLOWED_TOOLKIT",
    "HUMAN_ASCENDING_SOURCE_LIST_CHRONOLOGY_CONVENTION",
    "HUMAN_ASSESSOR_PACKET_SCHEMA",
    "HUMAN_AUTHORITY_DIGEST_SERIALIZATION_SCOPE",
    "HUMAN_BLINDED_REPEATS_PER_REFINER",
    "HUMAN_CHRONOLOGY_CONVENTION_STATUS",
    "HUMAN_CONVENTION_STATUS",
    "HUMAN_CONVENTION_VERSION",
    "HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS",
    "HUMAN_DIFFICULTY_TIER_IDS",
    "HUMAN_EXECUTOR_PACKET_SCHEMA",
    "HUMAN_EXECUTOR_PACKET_STAGE3_STATUS",
    "HUMAN_MAX_REFINEMENT_CYCLES",
    "HUMAN_MAX_WALL_CLOCK_SECONDS",
    "HUMAN_NON_OWNER_OVERLAP_SESSIONS",
    "HUMAN_OVERLAP_TARGETS_PER_TIER",
    "HUMAN_PANEL_REFINER_COUNT",
    "HUMAN_PARTICIPATION_KINDS_BY_ROLE",
    "HUMAN_PRIMARY_TARGETS_PER_REFINER",
    "HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA",
    "HUMAN_PRIVATE_SESSION_PACKET_AUDIT_SCHEMA",
    "HUMAN_PROJECTION_EPISTEMIC_LIMITS_NOTE",
    "HUMAN_PUBLIC_ALIAS_HMAC_DOMAIN",
    "HUMAN_REFINER_MIN_DEPOSITED_PDB_STRUCTURES",
    "HUMAN_REFINER_MIN_REFINEMENT_YEARS",
    "HUMAN_REFINER_QUALIFICATION_EVIDENCE_SCOPE",
    "HUMAN_REFINER_QUALIFICATION_SCHEMA",
    "HUMAN_REFINER_SOURCE_ATTESTATION_SCHEMA",
    "HUMAN_SESSION_ROLES",
    "HUMAN_SUPPORTED_ARTIFACT_CARRIERS",
    "HUMAN_SUPPORTED_CHRONOLOGY_CONVENTIONS",
    "HUMAN_SYNTHETIC_ACCOUNTING_CONVENTION",
    "HUMAN_SYNTHETIC_ACCOUNTING_STATUS",
    "HUMAN_TARGETS_PER_TIER",
    "HUMAN_TARGET_FROZEN_INPUT_TUPLE_SCHEMA",
    "HUMAN_TOTAL_BLINDED_REPEATS",
    "HUMAN_TOTAL_OVERLAP_TARGETS",
    "HUMAN_TOTAL_TARGETS",
    "build_human_refiner_qualification_attestation",
    "build_human_session_packet_projections",
    "build_human_target_frozen_input_tuple",
    "build_private_human_allocation_and_schedule_contract",
    "build_target_comparative_schedule_from_human_allocation",
    "screen_delivered_artifacts_against_identity_denylist",
    "validate_and_derive_human_identity_authority",
    "verify_human_assessor_packet_projection",
    "verify_human_executor_packet_projection",
    "verify_human_session_packet_projections",
    "verify_private_human_allocation_and_schedule_contract",
]
