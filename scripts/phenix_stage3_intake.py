#!/usr/bin/env python3
"""Result-free Stage 3 local intake and cohort quota contracts for PHENIX refinement evaluation.

Scope and epistemic boundary:
- Registration status remains ``selected_decisions_recorded`` (never ``frozen_result_free``).
- Every public receipt produced by this module stamps:
  ``held_out_enrolled: False``,
  ``frozen_result_free: False``,
  ``execution_authorized: False``,
  ``outcomes_included: False``,
  ``selected_identifier: None``.
- Synthetic test fixtures are explicitly marked ``synthetic_fixture: True``; no receipt
  claims archive truth, refinement execution, sequence/fold deduplication completion,
  or scientific grading from caller-supplied metadata.
- Validation of a caller-supplied metadata contract is explicitly distinguished from
  independent verification of wwPDB/RCSB archive truth
  (``metadata_verification_scope = "supplied_metadata_contract_validated_not_archive_verified"``).
- :func:`load_development_exclusions` loads and verifies the committed 23-accession Stage 2
  exclusion manifest (``ref/research/data/phenix_stage2_2026-11-16/dev_exclusions.json``),
  checking its canonical payload SHA-256 and source roles. The 22 Round-2 negative controls
  carry ``source_attested`` input hashes (not locally byte-verified and not sequence/fold
  comparison evidence), and their ``input_hashes["cif"]`` digests identify deposited
  structural mmCIF coordinate files rather than ligand-restraint CIFs.
- :func:`audit_candidate` binds target/accession, raw parent model bytes, raw parent MTZ
  bytes, an explicit ligand-restraint CIF collection (which may be explicitly empty when no
  custom ligand restraint CIF is required), and raw UTF-8 archive/curation metadata JSON
  bytes. Non-empty ``ligand_cifs`` entries are parsed with the locked ``gemmi.cif`` parser
  to verify UTF-8/CIF syntax and enforce a bounded single-component chemical restraint
  dictionary shape across all blocks (separating ``data_comp_list`` / ``data_list``
  header-summary IDs from accepted component definition block IDs, requiring
  ``_chem_comp_atom.*`` plus supporting ``_chem_comp*`` categories with consistent
  single-component ``comp_id`` values across all present restraint categories, and
  rejecting structural coordinate/experimental mmCIF categories such as ``_atom_site.*``
  case-insensitively, multi-component/link categories, save frames, empty/unknown-role
  blocks, and malformed inputs; this syntax/category/identity check does not claim full
  chemical valence correctness or native PHENIX restraint usability). It derives
  resolution tiers strictly via :func:`scripts.phenix_stage2_profiles.resolution_tier`
  and audits MTZ reflection/free-flag admission strictly via
  :func:`scripts.t03_reflection_retention.audit_mtz_retention` and
  :func:`scripts.t03_reflection_retention.deposition_applicability`.
- :func:`validate_cohort_quotas` replays :func:`audit_candidate` from retained raw candidate
  inputs for all 48 distinct candidates and recomputes cohort and per-tier counts (12 per
  tier T1–T4, >=4 holo/metalloprotein per tier and >=16 total). Its receipt attests
  quota-contract validity only and never asserts that sequence/fold deduplication or
  held-out enrollment has occurred.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
import re
import sys
from typing import Any

import gemmi

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from phenix_stage2_profiles import resolution_tier  # noqa: E402
from phenix_stage3_contracts import (  # noqa: E402
    COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
    COMMITTED_DEV_EXCLUSIONS_RELPATH,
    COMMITTED_DEV_EXCLUSIONS_SCHEMA,
    REGISTRATION_STATUS,
    REPO_ROOT,
    assert_no_forged_status_claims,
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
from t03_reflection_retention import (  # noqa: E402
    audit_mtz_retention,
    deposition_applicability,
)

CANDIDATE_RECEIPT_SCHEMA = "phenix_stage3_candidate_intake_contract_v1"
COHORT_QUOTA_RECEIPT_SCHEMA = "phenix_stage3_cohort_quota_receipt_v1"
DEV_EXCLUSIONS_RECEIPT_SCHEMA = "phenix_stage3_bound_dev_exclusions_v1"

TIER_IDS: tuple[str, str, str, str] = ("T1", "T2", "T3", "T4")

ALLOWED_ARCHIVE_SOURCES: frozenset[str] = frozenset({"wwPDB", "RCSB", "wwPDB/RCSB"})
REQUIRED_EXPERIMENTAL_METHOD = "X-RAY DIFFRACTION"
REQUIRED_DATASET_COUNT = 1
MIN_COMPLETENESS_PERCENT = 90.0
MAX_COMPLETENESS_PERCENT = 100.0

MIN_FREE_REFLECTIONS = 50
MIN_WORK_REFLECTIONS = 1000
FREE_FRACTION_MIN_NUMERATOR = 45
FREE_FRACTION_MAX_NUMERATOR = 105
FREE_FRACTION_DENOMINATOR = 1000

COHORT_REQUIRED_TOTAL = 48
COHORT_REQUIRED_PER_TIER = 12
COHORT_MIN_HOLO_PER_TIER = 4
COHORT_MIN_HOLO_TOTAL = 16

ROUND2_EXPECTED_COUNT = 22
ONESAR_EXPECTED_COUNT = 1
TOTAL_EXCLUDED_ACCESSIONS = 23
ONESAR_RETAINED_SUBJECT_COUNT = 6
ONESAR_ACCESSION = "1SAR"

_ROUND2_HASH_KEYS: tuple[str, ...] = ("model", "mtz", "cif", "validation_xml")
_ONESAR_SUBJECT_ROLES: tuple[str, ...] = (
    "principal_starting_model",
    "packaged_round4_refinement_output",
    "retained_round5_intermediate_coordinate_model",
    "retained_round6_intermediate_coordinate_model",
    "original_input_reflection_mtz",
    "deposited_reference_only",
)

_METADATA_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "accession",
        "archive_source",
        "experimental_method",
        "diffraction_dataset_count",
        "overall_completeness_percent",
        "d_min",
        "polymer_evidence",
        "holo_metal_classification",
    }
)
_METADATA_OPTIONAL_KEYS: frozenset[str] = frozenset(
    {
        "target_id",
        "deposited_r_free",
        "refmac_r_free",
        "synthetic_fixture",
    }
)
_METADATA_ALLOWED_KEYS: frozenset[str] = (
    _METADATA_REQUIRED_KEYS | _METADATA_OPTIONAL_KEYS
)

_POLYMER_EVIDENCE_KEYS: frozenset[str] = frozenset(
    {
        "classification_status",
        "has_standard_polymer_chains",
        "ca_only",
        "unk_only",
        "polymer_chain_ids",
    }
)

_HOLO_CLASSIFICATION_KEYS: frozenset[str] = frozenset(
    {
        "is_holo_or_metalloprotein",
        "category",
        "bound_component_ids",
        "evidence_summary",
    }
)
_ALLOWED_HOLO_CATEGORIES: frozenset[str] = frozenset(
    {"holo", "metalloprotein", "holo_metalloprotein"}
)
_FORBIDDEN_LIGAND_IDS: frozenset[str] = frozenset({"HOH", "DOD", "WAT", "UNK", "UNL"})

_LIGAND_CIF_ENTRY_ALLOWED_KEYS: frozenset[str] = frozenset(
    {"path", "bytes", "expected_sha256", "comp_id"}
)

_TOKEN_SPLIT_RE = re.compile(r"[^A-Za-z0-9]+")


# #1047/#1048. Keep the archived Stage 2 inventory reproducible. Reserve every
# additional accession inspected, including the two discrepancy controls.
# Each tuple binds model CIF, diffraction CIF and any local observation MTZ.
SUPPLEMENTAL_DEVELOPMENT_INPUTS = {
    "3G7M": (
        "7a59a8d59d10f13a9133b6fd4e40fa54c9b270a5fd558c0e0bb9f2aec79169a3",
        "11ca8075850d5470d730a93014fd4515dbcf3360719ef472de787781a8b01db5",
    ),
    "6LE5": (
        "802dcd14ec43dddcdaf20ffb2b47c6bac7c11e583e575705c86e3e0b500744c6",
        "d53a6334fc2018c771165fd60ee409986ad4df1bac19e6e3e177464b686897a7",
        "ca6cc4c97d51c891506fb8c1f3e2fc936cc8f422c8480080d55ffa7d38b23196",
    ),
    "6QX0": (
        "aceae82bbe11372ed819db63f51d901c5e0518a13400f9327d8828e26cabe980",
        "ec0ce72324d4f270bb24a2fa5921122c117c1ae906f7f3e07729f48cae95d79c",
        "5e1d7b2973e047359ce43bcb1f52821e951da9c14bdb6df21fa86789567ca209",
    ),
    "6TPW": (
        "747e517decd9a7d69c05a13c4bdff73ee4c37c948f6531f0b9a4f8451d13ea90",
        "d1df0d80d562fb30366733442c7e8d51ef8019931aee1db85eeb6c7247bbb9b1",
        "d338dadb71dc76c1392d2ae10e98d6b9ec8263b8efbcefc434a063f0154cc16f",
    ),
}


def reject_supplemental_control(*, accession: str, target_id: str) -> None:
    tokens = {accession.upper(), *_TOKEN_SPLIT_RE.split(target_id.upper())}
    conflict = tokens.intersection(SUPPLEMENTAL_DEVELOPMENT_INPUTS)
    if conflict:
        raise ValueError(f"Reserved development accession {sorted(conflict)}")


def reject_supplemental_digest(digest: str) -> None:
    for accession, hashes in SUPPLEMENTAL_DEVELOPMENT_INPUTS.items():
        if digest in hashes:
            raise ValueError(f"Reserved development artifact for {accession}")


def _reject_extra_kwargs(extra_kwargs: Mapping[str, Any], *, context: str) -> None:
    if not extra_kwargs:
        return
    assert_no_forged_status_claims(extra_kwargs, context=context)
    unknown = sorted(str(k) for k in extra_kwargs.keys())
    raise ValueError(f"Unsupported keyword arguments in {context}: {unknown}.")


_DEV_EXCLUSIONS_VERIFIED_CONTENT_KEYS: tuple[str, ...] = (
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
    "held_out_enrolled",
    "frozen_result_free",
    "execution_authorized",
    "outcomes_included",
    "selected_identifier",
)
_ALLOWED_DEV_EXCLUSIONS_SOURCE_KINDS: frozenset[str] = frozenset(
    {
        "committed_repo_file",
        "supplied_bytes",
        "supplied_path",
        "supplied_mapping",
    }
)


def _load_committed_dev_exclusions_receipt(
    *,
    expected_manifest_sha256: str = COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
) -> dict[str, Any]:
    """Read, validate, and build the authoritative receipt from the pinned Stage 2 manifest on disk."""
    manifest_path = REPO_ROOT / COMMITTED_DEV_EXCLUSIONS_RELPATH
    try:
        raw_bytes = manifest_path.read_bytes()
    except OSError as exc:
        raise ValueError(
            f"Could not read committed development exclusion manifest at "
            f"{COMMITTED_DEV_EXCLUSIONS_RELPATH!r}: {exc}."
        ) from exc
    raw_file_sha256 = sha256_bytes(
        raw_bytes, field_name="dev_exclusions_file_bytes"
    )
    doc = parse_strict_json_bytes(
        raw_bytes, field_name="dev_exclusions_file_bytes"
    )
    return _build_dev_exclusions_receipt_from_doc(
        doc,
        source_kind="committed_repo_file",
        raw_file_sha256=raw_file_sha256,
        expected_manifest_sha256=expected_manifest_sha256,
    )


def _build_dev_exclusions_receipt_from_doc(
    doc: Mapping[str, Any],
    *,
    source_kind: str,
    raw_file_sha256: str | None,
    expected_manifest_sha256: str,
) -> dict[str, Any]:
    """Validate a raw Stage 2 exclusion manifest mapping and build its bound Stage 3 receipt."""
    assert_no_forged_status_claims(doc, context="dev_exclusions")

    if doc.get("schema") != COMMITTED_DEV_EXCLUSIONS_SCHEMA:
        raise ValueError(
            f"dev_exclusions.schema must be {COMMITTED_DEV_EXCLUSIONS_SCHEMA!r}, "
            f"got {doc.get('schema')!r}."
        )
    if doc.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"dev_exclusions.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {doc.get('registration_status')!r}."
        )
    for false_key in ("execution_authorized", "frozen_result_free", "outcomes_included"):
        validate_strict_bool(doc.get(false_key), field_name=f"dev_exclusions.{false_key}")
        if doc.get(false_key) is not False:
            raise ValueError(f"dev_exclusions.{false_key} must be False.")

    declared_manifest_sha = validate_sha256(
        doc.get("manifest_sha256"),
        field_name="dev_exclusions.manifest_sha256",
    )
    payload_without_sha = {k: v for k, v in doc.items() if k != "manifest_sha256"}
    recomputed_manifest_sha = canonical_json_sha256(payload_without_sha)
    if recomputed_manifest_sha != declared_manifest_sha:
        raise ValueError(
            f"dev_exclusions.manifest_sha256 mismatch: declared {declared_manifest_sha}, "
            f"recomputed canonical payload digest {recomputed_manifest_sha}."
        )
    if (
        recomputed_manifest_sha != expected_manifest_sha256
        or recomputed_manifest_sha != COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256
    ):
        raise ValueError(
            f"dev_exclusions canonical payload digest {recomputed_manifest_sha} does not "
            f"match expected pinned Stage 2 digest {expected_manifest_sha256}."
        )

    counts = doc.get("counts")
    if not isinstance(counts, Mapping):
        raise ValueError("dev_exclusions.counts must be a mapping.")
    r2_count = validate_strict_int(
        counts.get("round2_negative_control_accessions"),
        field_name="dev_exclusions.counts.round2_negative_control_accessions",
    )
    onesar_count = validate_strict_int(
        counts.get("separate_1sar_accessions"),
        field_name="dev_exclusions.counts.separate_1sar_accessions",
    )
    total_count = validate_strict_int(
        counts.get("total_excluded_accessions"),
        field_name="dev_exclusions.counts.total_excluded_accessions",
    )
    onesar_subj_count = validate_strict_int(
        counts.get("onesar_retained_subject_count"),
        field_name="dev_exclusions.counts.onesar_retained_subject_count",
    )
    if (
        r2_count != ROUND2_EXPECTED_COUNT
        or onesar_count != ONESAR_EXPECTED_COUNT
        or total_count != TOTAL_EXCLUDED_ACCESSIONS
        or onesar_subj_count != ONESAR_RETAINED_SUBJECT_COUNT
    ):
        raise ValueError(
            f"Unexpected dev_exclusions.counts: {dict(counts)!r}."
        )

    raw_accessions = doc.get("excluded_accessions")
    if not isinstance(raw_accessions, list) or len(raw_accessions) != TOTAL_EXCLUDED_ACCESSIONS:
        raise ValueError(
            f"dev_exclusions.excluded_accessions must be a list of "
            f"{TOTAL_EXCLUDED_ACCESSIONS} PDB IDs."
        )
    excluded_accessions: list[str] = []
    seen_accessions: set[str] = set()
    for idx, acc in enumerate(raw_accessions):
        norm_acc = validate_pdb_accession(
            acc, field_name=f"dev_exclusions.excluded_accessions[{idx}]"
        )
        if acc != norm_acc:
            raise ValueError(
                f"dev_exclusions.excluded_accessions[{idx}] must be uppercase, got {acc!r}."
            )
        if norm_acc in seen_accessions:
            raise ValueError(
                f"Duplicate accession {norm_acc!r} in dev_exclusions.excluded_accessions."
            )
        seen_accessions.add(norm_acc)
        excluded_accessions.append(norm_acc)

    r2_rows = doc.get("round2_negative_controls")
    if not isinstance(r2_rows, list) or len(r2_rows) != ROUND2_EXPECTED_COUNT:
        raise ValueError(
            f"dev_exclusions.round2_negative_controls must be a list of "
            f"{ROUND2_EXPECTED_COUNT} entries."
        )

    artifact_hash_index: dict[str, dict[str, str]] = {}
    round2_model_hashes: list[str] = []
    round2_mtz_hashes: list[str] = []
    round2_structural_mmcif_hashes: list[str] = []
    round2_validation_xml_hashes: list[str] = []
    r2_accessions: list[str] = []

    for idx, row in enumerate(r2_rows):
        if not isinstance(row, Mapping):
            raise ValueError(f"round2_negative_controls[{idx}] must be a mapping.")
        pdb_id = validate_pdb_accession(
            row.get("pdb_id"),
            field_name=f"round2_negative_controls[{idx}].pdb_id",
        )
        if pdb_id == ONESAR_ACCESSION:
            raise ValueError("1SAR cannot appear in round2_negative_controls.")
        if row.get("exclusion_group") != "negative_control_round2_enrolled":
            raise ValueError(
                f"round2_negative_controls[{idx}].exclusion_group invalid: "
                f"{row.get('exclusion_group')!r}."
            )
        if row.get("verification_mode") != "source_attested":
            raise ValueError(
                f"round2_negative_controls[{idx}].verification_mode must be "
                f"'source_attested', got {row.get('verification_mode')!r}."
            )
        if validate_strict_bool(
            row.get("local_bytes_verified"),
            field_name=f"round2_negative_controls[{idx}].local_bytes_verified",
        ) is not False:
            raise ValueError(
                f"round2_negative_controls[{idx}].local_bytes_verified must be False."
            )
        if validate_strict_bool(
            row.get("execution_ready_input_bundle"),
            field_name=f"round2_negative_controls[{idx}].execution_ready_input_bundle",
        ) is not False:
            raise ValueError(
                f"round2_negative_controls[{idx}].execution_ready_input_bundle must be False."
            )
        if row.get("cif_role") != "deposited_structural_mmcif_not_ligand_restraint_cif":
            raise ValueError(
                f"round2_negative_controls[{idx}].cif_role must be "
                f"'deposited_structural_mmcif_not_ligand_restraint_cif', "
                f"got {row.get('cif_role')!r}."
            )
        input_hashes = row.get("input_hashes")
        if not isinstance(input_hashes, Mapping) or set(input_hashes.keys()) != set(
            _ROUND2_HASH_KEYS
        ):
            raise ValueError(
                f"round2_negative_controls[{idx}].input_hashes must have exact keys "
                f"{list(_ROUND2_HASH_KEYS)}."
            )
        for hkey in _ROUND2_HASH_KEYS:
            hval = validate_sha256(
                input_hashes.get(hkey),
                field_name=f"round2_negative_controls[{idx}].input_hashes.{hkey}",
            )
            role_label = (
                "round2_structural_mmcif_not_ligand_restraint_cif"
                if hkey == "cif"
                else f"round2_{hkey}"
            )
            artifact_hash_index[hval] = {
                "pdb_id": pdb_id,
                "artifact_role": role_label,
                "verification_mode": "source_attested",
            }
            if hkey == "model":
                round2_model_hashes.append(hval)
            elif hkey == "mtz":
                round2_mtz_hashes.append(hval)
            elif hkey == "cif":
                round2_structural_mmcif_hashes.append(hval)
            elif hkey == "validation_xml":
                round2_validation_xml_hashes.append(hval)

        r2_accessions.append(pdb_id)

    onesar = doc.get("onesar_exclusion")
    if not isinstance(onesar, Mapping):
        raise ValueError("dev_exclusions.onesar_exclusion must be a mapping.")
    if onesar.get("pdb_id") != ONESAR_ACCESSION:
        raise ValueError(
            f"onesar_exclusion.pdb_id must be {ONESAR_ACCESSION!r}, "
            f"got {onesar.get('pdb_id')!r}."
        )
    if (
        onesar.get("exclusion_group")
        != "case_study_1sar_separate_accession_exclusion"
    ):
        raise ValueError(
            f"onesar_exclusion.exclusion_group must be "
            f"'case_study_1sar_separate_accession_exclusion', "
            f"got {onesar.get('exclusion_group')!r}."
        )
    if onesar.get("verification_mode") != "locally_byte_verified":
        raise ValueError(
            f"onesar_exclusion.verification_mode must be 'locally_byte_verified', "
            f"got {onesar.get('verification_mode')!r}."
        )
    if (
        validate_strict_bool(
            onesar.get("local_bytes_verified"),
            field_name="onesar_exclusion.local_bytes_verified",
        )
        is not True
    ):
        raise ValueError("onesar_exclusion.local_bytes_verified must be True.")
    if (
        validate_strict_bool(
            onesar.get("execution_ready_input_bundle"),
            field_name="onesar_exclusion.execution_ready_input_bundle",
        )
        is not False
    ):
        raise ValueError("onesar_exclusion.execution_ready_input_bundle must be False.")

    subjects = onesar.get("retained_subjects")
    if not isinstance(subjects, list) or len(subjects) != ONESAR_RETAINED_SUBJECT_COUNT:
        raise ValueError(
            f"onesar_exclusion.retained_subjects must be a list of "
            f"{ONESAR_RETAINED_SUBJECT_COUNT} entries."
        )
    onesar_model_hashes: list[str] = []
    onesar_mtz_hashes: list[str] = []
    seen_roles: list[str] = []
    for idx, subj in enumerate(subjects):
        if not isinstance(subj, Mapping):
            raise ValueError(f"onesar_exclusion.retained_subjects[{idx}] must be a mapping.")
        role = validate_non_empty_str(
            subj.get("role"),
            field_name=f"onesar_exclusion.retained_subjects[{idx}].role",
        )
        sha_val = validate_sha256(
            subj.get("sha256"),
            field_name=f"onesar_exclusion.retained_subjects[{idx}].sha256",
        )
        if (
            validate_strict_bool(
                subj.get("local_bytes_verified"),
                field_name=f"onesar_exclusion.retained_subjects[{idx}].local_bytes_verified",
            )
            is not True
        ):
            raise ValueError(
                f"onesar_exclusion.retained_subjects[{idx}].local_bytes_verified must be True."
            )
        seen_roles.append(role)
        artifact_hash_index[sha_val] = {
            "pdb_id": ONESAR_ACCESSION,
            "artifact_role": f"1sar_{role}",
            "verification_mode": "locally_byte_verified",
        }
        if role == "original_input_reflection_mtz":
            onesar_mtz_hashes.append(sha_val)
        else:
            onesar_model_hashes.append(sha_val)

    if tuple(seen_roles) != _ONESAR_SUBJECT_ROLES:
        raise ValueError(
            f"onesar_exclusion.retained_subjects roles must be "
            f"{list(_ONESAR_SUBJECT_ROLES)}, got {seen_roles}."
        )
    if excluded_accessions != [*r2_accessions, ONESAR_ACCESSION]:
        raise ValueError(
            "dev_exclusions.excluded_accessions order does not match "
            "round2_negative_controls + ['1SAR']."
        )

    payload: dict[str, Any] = {
        "schema": DEV_EXCLUSIONS_RECEIPT_SCHEMA,
        "stage3_status": "development_exclusions_bound_not_enrolled",
        "source_kind": source_kind,
        "source_manifest_schema": COMMITTED_DEV_EXCLUSIONS_SCHEMA,
        "manifest_sha256": recomputed_manifest_sha,
        "raw_file_sha256": raw_file_sha256,
        "excluded_accessions": excluded_accessions,
        "counts": {
            "round2_negative_control_accessions": ROUND2_EXPECTED_COUNT,
            "separate_1sar_accessions": ONESAR_EXPECTED_COUNT,
            "total_excluded_accessions": TOTAL_EXCLUDED_ACCESSIONS,
            "onesar_retained_subject_count": ONESAR_RETAINED_SUBJECT_COUNT,
            "total_indexed_exclusion_hashes": len(artifact_hash_index),
        },
        "source_roles": {
            "round2_verification_mode": "source_attested",
            "round2_local_bytes_verified": False,
            "round2_sequence_fold_dedup_evidence_present": False,
            "round2_cif_hash_role": (
                "deposited_structural_mmcif_not_ligand_restraint_cif"
            ),
            "onesar_verification_mode": "locally_byte_verified",
            "onesar_local_bytes_verified": True,
        },
        "round2_model_sha256s": sorted(round2_model_hashes),
        "round2_mtz_sha256s": sorted(round2_mtz_hashes),
        "round2_structural_mmcif_sha256s": sorted(round2_structural_mmcif_hashes),
        "round2_validation_xml_sha256s": sorted(round2_validation_xml_hashes),
        "onesar_model_sha256s": sorted(onesar_model_hashes),
        "onesar_mtz_sha256s": sorted(onesar_mtz_hashes),
        "artifact_hash_index": {
            k: artifact_hash_index[k] for k in sorted(artifact_hash_index.keys())
        },
        "sequence_fold_dedup_verified": False,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["bound_exclusions_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped


def load_development_exclusions(
    manifest_source: bytes | str | Path | Mapping[str, Any] | None = None,
    *,
    expected_manifest_sha256: str = COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Load, verify, and index the committed 23-accession Stage 2 development exclusion manifest.

    Verifies:
    - Canonical JSON payload SHA-256 matches both ``manifest["manifest_sha256"]`` and
      ``expected_manifest_sha256`` (pinned to ``COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256``).
    - Exactly 22 ``source_attested`` Round-2 negative controls plus 1 ``locally_byte_verified``
      ``1SAR`` exclusion with 6 retained subjects (23 excluded accessions total).
    - Records explicitly that Round-2 control hashes are ``source_attested`` (not sequence/fold
      deduplication comparison evidence) and that ``round2_negative_controls[*].input_hashes.cif``
      are deposited structural mmCIF coordinate hashes rather than ligand-restraint CIF hashes.
    - When passed an already-built ``phenix_stage3_dev_exclusions_receipt_v1`` mapping, rebuilds
      the authoritative receipt from the pinned committed Stage 2 manifest and verifies every
      derived content field before returning verified content.
    """
    _reject_extra_kwargs(extra_kwargs, context="load_development_exclusions")
    checked_expected_sha = validate_sha256(
        expected_manifest_sha256,
        field_name="expected_manifest_sha256",
    )
    if checked_expected_sha != COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256:
        raise ValueError(
            f"expected_manifest_sha256 {checked_expected_sha} does not match "
            f"expected pinned Stage 2 digest {COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256}."
        )

    if manifest_source is None:
        return _load_committed_dev_exclusions_receipt(
            expected_manifest_sha256=checked_expected_sha,
        )
    if isinstance(manifest_source, bytes):
        raw_file_sha256 = sha256_bytes(manifest_source, field_name="manifest_source")
        doc = parse_strict_json_bytes(manifest_source, field_name="manifest_source")
        return _build_dev_exclusions_receipt_from_doc(
            doc,
            source_kind="supplied_bytes",
            raw_file_sha256=raw_file_sha256,
            expected_manifest_sha256=checked_expected_sha,
        )
    if isinstance(manifest_source, (str, Path)):
        path_obj = Path(manifest_source)
        try:
            raw_bytes = path_obj.read_bytes()
        except OSError as exc:
            raise ValueError(
                f"Could not read development exclusion manifest at {str(path_obj)!r}: {exc}."
            ) from exc
        raw_file_sha256 = sha256_bytes(raw_bytes, field_name="manifest_source_file")
        doc = parse_strict_json_bytes(raw_bytes, field_name="manifest_source_file")
        return _build_dev_exclusions_receipt_from_doc(
            doc,
            source_kind="supplied_path",
            raw_file_sha256=raw_file_sha256,
            expected_manifest_sha256=checked_expected_sha,
        )
    if isinstance(manifest_source, Mapping):
        if manifest_source.get("schema") == DEV_EXCLUSIONS_RECEIPT_SCHEMA:
            return _reverify_bound_dev_exclusions_receipt(
                manifest_source,
                expected_manifest_sha256=checked_expected_sha,
            )
        return _build_dev_exclusions_receipt_from_doc(
            dict(manifest_source),
            source_kind="supplied_mapping",
            raw_file_sha256=None,
            expected_manifest_sha256=checked_expected_sha,
        )
    raise ValueError(
        f"manifest_source must be None, bytes, str, Path, or Mapping, "
        f"got {type(manifest_source).__name__}."
    )


def _reverify_bound_dev_exclusions_receipt(
    receipt: Mapping[str, Any],
    *,
    expected_manifest_sha256: str,
) -> dict[str, Any]:
    assert_no_forged_status_claims(receipt, context="dev_exclusions_receipt")
    if receipt.get("schema") != DEV_EXCLUSIONS_RECEIPT_SCHEMA:
        raise ValueError(
            f"dev_exclusions receipt schema must be {DEV_EXCLUSIONS_RECEIPT_SCHEMA!r}, "
            f"got {receipt.get('schema')!r}."
        )
    declared_receipt_sha = validate_sha256(
        receipt.get("bound_exclusions_receipt_sha256"),
        field_name="dev_exclusions.bound_exclusions_receipt_sha256",
    )
    without_receipt_sha = {
        k: v for k, v in receipt.items() if k != "bound_exclusions_receipt_sha256"
    }
    recomputed_receipt_sha = canonical_json_sha256(without_receipt_sha)
    if recomputed_receipt_sha != declared_receipt_sha:
        raise ValueError(
            f"Stale or tampered dev_exclusions receipt: declared "
            f"{declared_receipt_sha}, recomputed {recomputed_receipt_sha}."
        )
    manifest_sha = validate_sha256(
        receipt.get("manifest_sha256"),
        field_name="dev_exclusions.manifest_sha256",
    )
    if (
        manifest_sha != expected_manifest_sha256
        or manifest_sha != COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256
    ):
        raise ValueError(
            f"dev_exclusions.manifest_sha256 {manifest_sha} does not match "
            f"expected pinned digest {expected_manifest_sha256}."
        )

    authoritative = _load_committed_dev_exclusions_receipt(
        expected_manifest_sha256=expected_manifest_sha256,
    )
    if set(receipt.keys()) != set(authoritative.keys()):
        raise ValueError(
            f"Forged or modified dev_exclusions receipt keys {sorted(receipt.keys())} "
            f"do not match authoritative receipt keys {sorted(authoritative.keys())}."
        )
    source_kind = receipt.get("source_kind")
    if source_kind not in _ALLOWED_DEV_EXCLUSIONS_SOURCE_KINDS:
        raise ValueError(
            f"Forged or invalid dev_exclusions.source_kind: {source_kind!r}."
        )
    raw_file_sha = receipt.get("raw_file_sha256")
    if source_kind == "supplied_mapping":
        if raw_file_sha is not None:
            raise ValueError(
                "dev_exclusions.raw_file_sha256 must be None when source_kind is 'supplied_mapping'."
            )
    else:
        validate_sha256(
            raw_file_sha,
            field_name="dev_exclusions.raw_file_sha256",
        )
        if (
            source_kind == "committed_repo_file"
            and raw_file_sha != authoritative["raw_file_sha256"]
        ):
            raise ValueError(
                f"Forged or modified dev_exclusions.raw_file_sha256 {raw_file_sha} "
                f"does not match committed file digest {authoritative['raw_file_sha256']}."
            )

    for key in _DEV_EXCLUSIONS_VERIFIED_CONTENT_KEYS:
        if receipt.get(key) != authoritative[key]:
            raise ValueError(
                f"Forged or modified dev_exclusions receipt field {key!r} does not "
                f"match the pinned committed Stage 2 manifest "
                f"({COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256})."
            )

    return authoritative


def _check_not_excluded_accession_or_target(
    *,
    normalized_accession: str,
    target_id: str,
    excluded_set: set[str],
) -> None:
    reject_supplemental_control(accession=normalized_accession, target_id=target_id)
    if normalized_accession in excluded_set:
        raise ValueError(
            f"Accession {normalized_accession!r} is excluded by the 23-accession "
            f"Stage 2 development exclusion manifest."
        )
    target_upper = target_id.upper()
    if target_upper in excluded_set:
        raise ValueError(
            f"target_id {target_id!r} matches excluded development accession "
            f"{target_upper!r}."
        )
    for token in _TOKEN_SPLIT_RE.split(target_upper):
        if token in excluded_set:
            raise ValueError(
                f"target_id {target_id!r} embeds excluded development accession "
                f"{token!r}."
            )


def _check_not_excluded_hash(
    sha256_hex: str,
    *,
    artifact_label: str,
    dev_exclusions_receipt: Mapping[str, Any],
) -> None:
    reject_supplemental_digest(sha256_hex)
    hash_index = dev_exclusions_receipt["artifact_hash_index"]
    mmcif_set = set(dev_exclusions_receipt["round2_structural_mmcif_sha256s"])
    if sha256_hex in mmcif_set and "ligand" in artifact_label:
        hit = hash_index[sha256_hex]
        raise ValueError(
            f"{artifact_label} SHA-256 {sha256_hex} matches Round-2 structural mmCIF "
            f"hash for excluded accession {hit['pdb_id']!r}; deposited structural mmCIF "
            f"hashes are coordinate files, not ligand-restraint CIFs."
        )
    if sha256_hex in hash_index:
        hit = hash_index[sha256_hex]
        raise ValueError(
            f"{artifact_label} SHA-256 {sha256_hex} matches excluded artifact "
            f"({hit['pdb_id']!r}, role={hit['artifact_role']!r}, "
            f"verification_mode={hit['verification_mode']!r})."
        )


_STRUCTURAL_OR_EXPERIMENTAL_MMCIF_CATEGORY_PREFIXES: tuple[str, ...] = (
    "_atom_site.",
    "_atom_site_anisotrop.",
    "_atom_sites.",
    "_entity.",
    "_entity_poly.",
    "_entity_poly_seq.",
    "_entity_src_gen.",
    "_entity_src_nat.",
    "_struct.",
    "_struct_asym.",
    "_struct_biol.",
    "_struct_conf.",
    "_struct_conn.",
    "_struct_keywords.",
    "_struct_mon_prot_cis.",
    "_struct_ref.",
    "_struct_ref_seq.",
    "_struct_sheet.",
    "_struct_site.",
    "_pdbx_poly_seq_scheme.",
    "_pdbx_nonpoly_scheme.",
    "_pdbx_struct_assembly.",
    "_pdbx_validate_",
    "_cell.",
    "_symmetry.",
    "_exptl.",
    "_diffrn.",
    "_reflns.",
    "_reflns_shell.",
    "_refine.",
    "_refine_hist.",
    "_refine_ls_shell.",
)

_ALLOWED_CHEM_COMP_CIF_CATEGORIES: frozenset[str] = frozenset(
    {
        "_chem_comp.",
        "_chem_comp_atom.",
        "_chem_comp_bond.",
        "_chem_comp_angle.",
        "_chem_comp_tor.",
        "_chem_comp_torsion.",
        "_chem_comp_chir.",
        "_chem_comp_chiral.",
        "_chem_comp_plane.",
        "_chem_comp_plane_atom.",
        "_chem_comp_alias.",
        "_chem_comp_descriptor.",
        "_chem_comp_identifier.",
        "_chem_comp_synonym.",
        "_chem_comp_audit.",
        "_chem_comp_rotamer.",
        "_pdbx_chem_comp_descriptor.",
        "_pdbx_chem_comp_identifier.",
        "_pdbx_chem_comp_audit.",
        "_pdbx_chem_comp_synonyms.",
        "_pdbx_chem_comp_model.",
        "_acedrg_chem_comp_descriptor.",
        "_lib.",
        "_lib_syn.",
    }
)

_HEADER_BLOCK_ALLOWED_CATEGORIES: frozenset[str] = frozenset(
    {
        "_chem_comp.",
        "_lib.",
        "_lib_syn.",
    }
)

_UNSUPPORTED_MULTI_COMPONENT_LINK_CATEGORIES: frozenset[str] = frozenset(
    {
        "_chem_comp_link.",
        "_chem_comp_mod.",
        "_lib_link.",
        "_lib_mod.",
        "_pdbx_chem_comp_link.",
    }
)

_UNSUPPORTED_MULTI_COMPONENT_ATTRS: frozenset[str] = frozenset(
    {
        "comp_id_1",
        "comp_id_2",
        "atom_comp_id_1",
        "atom_comp_id_2",
        "link_id",
        "mod_id",
    }
)

_SINGLE_COMPONENT_ID_TAGS: frozenset[str] = frozenset(
    {
        "_chem_comp.id",
        "_chem_comp.comp_id",
        "_chem_comp_atom.comp_id",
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
    }
)

_REQUIRED_CHEM_COMP_SUPPORT_CATEGORIES: frozenset[str] = frozenset(
    {
        "_chem_comp.",
        "_chem_comp_bond.",
        "_chem_comp_angle.",
        "_chem_comp_tor.",
        "_chem_comp_torsion.",
        "_chem_comp_chir.",
        "_chem_comp_chiral.",
        "_chem_comp_plane.",
        "_chem_comp_plane_atom.",
    }
)
_MAX_CIF_FRAME_DEPTH = 16


def _is_structural_or_experimental_mmcif_tag(tag_lower: str) -> bool:
    return tag_lower.startswith("_atom_site") or any(
        tag_lower.startswith(prefix)
        for prefix in _STRUCTURAL_OR_EXPERIMENTAL_MMCIF_CATEGORY_PREFIXES
    )


def _collect_frame_tags(
    frame_block: gemmi.cif.Block,
    *,
    entry_label: str,
    depth: int = 1,
) -> list[str]:
    if depth > _MAX_CIF_FRAME_DEPTH:
        raise ValueError(
            f"{entry_label} exceeds maximum supported CIF save-frame nesting depth "
            f"({_MAX_CIF_FRAME_DEPTH})."
        )
    tags: list[str] = []
    for item in frame_block:
        if item.pair is not None:
            tags.append(str(item.pair[0]))
        elif item.loop is not None:
            tags.extend(str(t) for t in item.loop.tags)
        elif item.frame is not None:
            tags.extend(
                _collect_frame_tags(
                    item.frame,
                    entry_label=entry_label,
                    depth=depth + 1,
                )
            )
    return tags


def _validate_ligand_cif_content(
    raw_cif_bytes: bytes,
    *,
    entry_label: str,
    declared_comp_id: str | None,
) -> None:
    """Parse CIF bytes via locked ``gemmi.cif`` and enforce chemical-component restraint shape.

    Supported content shape and epistemic boundary:
    - Input must be valid UTF-8 text (no UTF-8 BOM, no NUL bytes) that parses cleanly via
      :func:`gemmi.cif.read_string` into one or more non-empty ``data_`` blocks.
    - Every ``item`` in every ``data_`` block is inspected directly (``item.pair``,
      ``item.loop``, and ``item.frame``), because :meth:`gemmi.cif.Block.get_mmcif_category_names`
      preserves original tag case and omits categories nested inside ``save_`` frames.
    - Structural coordinate, macromolecular model, unit-cell/symmetry, diffraction, and
      refinement mmCIF tags (including ``_atom_site.*`` in any upper/lower/mixed-case
      spelling) are rejected across all blocks and save frames.
    - Save frames (``save_...``) and multi-component link/modification restraint blocks or
      categories (``data_link_*``, ``data_mod_*``, ``_chem_comp_link.*``, ``comp_id_1``,
      ``comp_id_2``) are rejected explicitly rather than silently treated as single-component
      definitions.
    - Every tag must belong to the bounded single-component chemical restraint dictionary
      category allowlist (:data:`_ALLOWED_CHEM_COMP_CIF_CATEGORIES`).
    - Header summary blocks (``data_comp_list`` / ``data_list``) may carry only summary
      categories (:data:`_HEADER_BLOCK_ALLOWED_CATEGORIES`, e.g., ``_chem_comp.*`` or
      ``_lib.*``). Summary component IDs recorded in ``header_summary_comp_ids`` are tracked
      separately from accepted component definition block IDs (``defined_comp_ids``); a
      header summary is never treated as a component definition, and every header-listed
      component ID must have a corresponding component definition block in the file.
    - The document must contain at least one component definition block with
      ``_chem_comp_atom.*`` plus at least one supporting category from
      :data:`_REQUIRED_CHEM_COMP_SUPPORT_CATEGORIES`. Within each component definition block,
      every present component ID tag (:data:`_SINGLE_COMPONENT_ID_TAGS` or ``*.comp_id``
      across ``_chem_comp``, ``_chem_comp_atom``, ``_chem_comp_bond``, ``_chem_comp_angle``,
      ``_chem_comp_tor``, ``_chem_comp_torsion``, ``_chem_comp_chir``, ``_chem_comp_chiral``,
      ``_chem_comp_plane``, ``_chem_comp_plane_atom``, and descriptor/audit categories) must
      be non-null, non-empty, non-solvent/non-placeholder, and agree on a single component
      identity for that block.
    - When ``declared_comp_id`` is provided, it must belong to ``defined_comp_ids`` (an
      accepted component definition block), not merely ``header_summary_comp_ids``.
    - Comments and quoted string values containing ``_atom_site.`` are parsed as comments or
      values by ``gemmi.cif`` rather than tag names and are not falsely rejected.
    - This check validates bounded CIF syntax, category role, and component-ID consistency
      only; it does NOT prove archive authenticity, chemical valence correctness, or native
      PHENIX/cctbx restraint usability.
    """
    if raw_cif_bytes.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{entry_label} must not start with a UTF-8 BOM.")
    if b"\x00" in raw_cif_bytes:
        raise ValueError(f"{entry_label} must not contain NUL bytes.")
    try:
        cif_text = raw_cif_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{entry_label} is not valid UTF-8: {exc}.") from exc

    try:
        doc = gemmi.cif.read_string(cif_text)
    except (ValueError, RuntimeError) as exc:
        raise ValueError(
            f"{entry_label} is not valid CIF syntax: {exc}"
        ) from exc

    if len(doc) == 0:
        raise ValueError(f"{entry_label} contains no CIF data_ blocks.")

    header_summary_comp_ids: set[str] = set()
    defined_comp_ids: set[str] = set()
    component_block_count = 0

    for block in doc:
        block_name = block.name.strip() if isinstance(block.name, str) else ""
        if not block_name:
            raise ValueError(
                f"{entry_label} contains a CIF data_ block with an empty name."
            )
        block_name_lower = block_name.lower()
        if (
            block_name_lower in ("link_list", "mod_list")
            or block_name_lower.startswith("link_")
            or block_name_lower.startswith("mod_")
        ):
            raise ValueError(
                f"{entry_label} block 'data_{block_name}' is an unsupported "
                f"multi-component link/modification block; Stage 3 ligand-restraint "
                f"CIF validation supports single-component definitions only."
            )

        tag_columns: list[tuple[str, list[str]]] = []
        for item in block:
            if item.frame is not None:
                frame_name = item.frame.name
                frame_tags = _collect_frame_tags(
                    item.frame,
                    entry_label=entry_label,
                )
                for f_tag in frame_tags:
                    if _is_structural_or_experimental_mmcif_tag(f_tag.lower()):
                        raise ValueError(
                            f"{entry_label} save frame 'save_{frame_name}' contains "
                            f"structural coordinate/model mmCIF tag {f_tag!r}; "
                            f"structural coordinate mmCIFs cannot be supplied as "
                            f"ligand-restraint CIFs."
                        )
                raise ValueError(
                    f"{entry_label} block 'data_{block_name}' contains unsupported CIF "
                    f"save frame 'save_{frame_name}'; Stage 3 ligand-restraint CIFs "
                    f"must use flat chemical-component data_ blocks."
                )
            if item.pair is not None:
                raw_tag = str(item.pair[0])
                raw_val = str(item.pair[1])
                tag_columns.append((raw_tag, [raw_val]))
            elif item.loop is not None:
                loop_tags = [str(t) for t in item.loop.tags]
                loop_vals = [str(v) for v in item.loop.values]
                if not loop_tags or not loop_vals or (len(loop_vals) % len(loop_tags) != 0):
                    raise ValueError(
                        f"{entry_label} block 'data_{block_name}' contains a malformed "
                        f"CIF loop_."
                    )
                width = len(loop_tags)
                for col_idx, raw_tag in enumerate(loop_tags):
                    col_vals = [
                        loop_vals[row_start + col_idx]
                        for row_start in range(0, len(loop_vals), width)
                    ]
                    tag_columns.append((raw_tag, col_vals))
            else:
                raise ValueError(
                    f"{entry_label} block 'data_{block_name}' contains an unsupported "
                    f"CIF item structure."
                )

        if not tag_columns:
            raise ValueError(
                f"{entry_label} block 'data_{block_name}' is empty (contains no CIF tags)."
            )

        block_categories: set[str] = set()
        block_comp_ids: set[str] = set()

        for raw_tag, col_vals in tag_columns:
            tag_lower = raw_tag.lower()
            if _is_structural_or_experimental_mmcif_tag(tag_lower):
                raise ValueError(
                    f"{entry_label} block 'data_{block_name}' contains structural "
                    f"coordinate/model mmCIF tag {raw_tag!r}; structural coordinate "
                    f"mmCIFs cannot be supplied as ligand-restraint CIFs."
                )
            if not tag_lower.startswith("_") or "." not in tag_lower:
                raise ValueError(
                    f"{entry_label} block 'data_{block_name}' contains non-categorized "
                    f"CIF tag {raw_tag!r}; expected chemical-component dictionary "
                    f"category.attribute tags."
                )
            cat_prefix, _, attr_name = tag_lower.partition(".")
            cat_with_dot = f"{cat_prefix}."
            if not attr_name or cat_with_dot == "_.":
                raise ValueError(
                    f"{entry_label} block 'data_{block_name}' contains malformed "
                    f"CIF tag {raw_tag!r}."
                )
            if (
                cat_with_dot in _UNSUPPORTED_MULTI_COMPONENT_LINK_CATEGORIES
                or attr_name in _UNSUPPORTED_MULTI_COMPONENT_ATTRS
                or attr_name.startswith("comp_id_")
            ):
                raise ValueError(
                    f"{entry_label} block 'data_{block_name}' contains unsupported "
                    f"multi-component/link restraint tag {raw_tag!r}; Stage 3 "
                    f"ligand-restraint CIF validation supports single-component "
                    f"definitions only."
                )
            if cat_with_dot not in _ALLOWED_CHEM_COMP_CIF_CATEGORIES:
                raise ValueError(
                    f"{entry_label} block 'data_{block_name}' contains unsupported or "
                    f"unknown-role CIF category {cat_with_dot!r} (tag {raw_tag!r}); "
                    f"only bounded chemical-component restraint dictionary categories "
                    f"are permitted."
                )
            block_categories.add(cat_with_dot)

            if tag_lower in _SINGLE_COMPONENT_ID_TAGS or attr_name == "comp_id":
                for raw_val in col_vals:
                    if gemmi.cif.is_null(raw_val):
                        raise ValueError(
                            f"{entry_label} block 'data_{block_name}' has null/unknown "
                            f"CIF value {raw_val!r} for {raw_tag!r}."
                        )
                    unquoted = gemmi.cif.as_string(raw_val).strip().upper()
                    if not unquoted:
                        raise ValueError(
                            f"{entry_label} block 'data_{block_name}' has empty "
                            f"component ID for {raw_tag!r}."
                        )
                    if unquoted in _FORBIDDEN_LIGAND_IDS:
                        raise ValueError(
                            f"{entry_label} block 'data_{block_name}' declares forbidden "
                            f"solvent/unknown placeholder component {unquoted!r} in "
                            f"{raw_tag!r}."
                        )
                    block_comp_ids.add(unquoted)

        if block_name_lower in ("comp_list", "list"):
            disallowed_in_header = block_categories - _HEADER_BLOCK_ALLOWED_CATEGORIES
            if disallowed_in_header:
                raise ValueError(
                    f"{entry_label} header block 'data_{block_name}' contains "
                    f"component-definition categories {sorted(disallowed_in_header)} "
                    f"not permitted in a summary list block."
                )
            if not (block_categories & {"_chem_comp.", "_lib."}):
                raise ValueError(
                    f"{entry_label} header block 'data_{block_name}' must contain "
                    f"'_chem_comp.*' or '_lib.*' dictionary list tags."
                )
            header_summary_comp_ids.update(block_comp_ids)
        else:
            if "_chem_comp_atom." not in block_categories or not (
                block_categories & _REQUIRED_CHEM_COMP_SUPPORT_CATEGORIES
            ):
                raise ValueError(
                    f"{entry_label} block 'data_{block_name}' does not match the "
                    f"required chemical-component restraint dictionary shape "
                    f"(requires '_chem_comp_atom.*' plus at least one of "
                    f"{sorted(_REQUIRED_CHEM_COMP_SUPPORT_CATEGORIES)}, got "
                    f"{sorted(block_categories)})."
                )
            if not block_comp_ids:
                raise ValueError(
                    f"{entry_label} component block 'data_{block_name}' must declare "
                    f"a chemical component ID via '_chem_comp.id' or "
                    f"'_chem_comp_atom.comp_id'."
                )
            if len(block_comp_ids) > 1:
                raise ValueError(
                    f"{entry_label} component block 'data_{block_name}' declares "
                    f"inconsistent component IDs within a single component block: "
                    f"{sorted(block_comp_ids)}."
                )
            comp_identity = next(iter(block_comp_ids))
            if comp_identity in defined_comp_ids:
                raise ValueError(
                    f"{entry_label} contains duplicate component definition blocks "
                    f"for component ID {comp_identity!r}."
                )
            defined_comp_ids.add(comp_identity)
            component_block_count += 1

    if component_block_count < 1:
        raise ValueError(
            f"{entry_label} contains no chemical-component definition block with "
            f"'_chem_comp_atom.*' records."
        )

    if declared_comp_id is not None and declared_comp_id not in defined_comp_ids:
        if declared_comp_id in header_summary_comp_ids:
            raise ValueError(
                f"{entry_label} declared comp_id {declared_comp_id!r} appears only "
                f"in header summary block (header_summary_ids={sorted(header_summary_comp_ids)}) "
                f"and has no accepted component definition block "
                f"(defined_comp_ids={sorted(defined_comp_ids)})."
            )
        raise ValueError(
            f"{entry_label} declared comp_id {declared_comp_id!r} does not match "
            f"component IDs defined in the CIF dictionary "
            f"(defined_comp_ids={sorted(defined_comp_ids)})."
        )

    undefined_header_ids = sorted(header_summary_comp_ids - defined_comp_ids)
    if undefined_header_ids:
        raise ValueError(
            f"{entry_label} header summary block lists component IDs "
            f"{undefined_header_ids} that have no corresponding component "
            f"definition block (defined_comp_ids={sorted(defined_comp_ids)})."
        )


def _validate_ligand_cifs(
    ligand_cifs: Any,
    *,
    parent_model_sha256: str,
    parent_mtz_sha256: str,
    dev_exclusions_receipt: Mapping[str, Any],
    expected_ligand_bundle_sha256: str | None,
) -> dict[str, Any]:
    if ligand_cifs is None:
        raise ValueError(
            "ligand_cifs must be explicitly provided (use an empty sequence/mapping "
            "when no custom ligand-restraint CIF is required; None is rejected)."
        )

    normalized_entries: list[dict[str, Any]] = []
    if isinstance(ligand_cifs, Mapping):
        raw_items: list[Mapping[str, Any]] = [
            {"path": k, "bytes": v} for k, v in ligand_cifs.items()
        ]
    elif isinstance(ligand_cifs, Sequence) and not isinstance(
        ligand_cifs, (str, bytes, bytearray)
    ):
        raw_items = list(ligand_cifs)
    else:
        raise ValueError(
            f"ligand_cifs must be a Sequence of mappings or Mapping[path, bytes], "
            f"got {type(ligand_cifs).__name__}."
        )

    seen_paths_lower: set[str] = set()
    seen_sha256s: set[str] = set()

    for idx, entry in enumerate(raw_items):
        if not isinstance(entry, Mapping):
            raise ValueError(
                f"ligand_cifs[{idx}] must be a mapping, got {type(entry).__name__}."
            )
        assert_no_forged_status_claims(entry, context=f"ligand_cifs[{idx}]")
        unknown_keys = set(entry.keys()) - _LIGAND_CIF_ENTRY_ALLOWED_KEYS
        if unknown_keys:
            raise ValueError(
                f"ligand_cifs[{idx}] has unknown keys: {sorted(unknown_keys)}."
            )
        if "path" not in entry or "bytes" not in entry:
            raise ValueError(
                f"ligand_cifs[{idx}] must include both 'path' and 'bytes'."
            )
        rel_path = validate_portable_relpath(
            entry["path"],
            field_name=f"ligand_cifs[{idx}].path",
            required_suffix=".cif",
        )
        path_lower = rel_path.lower()
        if path_lower in seen_paths_lower:
            raise ValueError(
                f"Duplicate ligand CIF path {rel_path!r} in ligand_cifs."
            )
        seen_paths_lower.add(path_lower)

        raw_cif_bytes = entry["bytes"]
        cif_sha = sha256_bytes(
            raw_cif_bytes,
            field_name=f"ligand_cifs[{idx}].bytes",
        )
        expected_cif_sha = entry.get("expected_sha256")
        if expected_cif_sha is not None:
            checked_expected_cif_sha = validate_sha256(
                expected_cif_sha,
                field_name=f"ligand_cifs[{idx}].expected_sha256",
            )
            _check_not_excluded_hash(
                checked_expected_cif_sha,
                artifact_label=f"ligand_cifs[{idx}] ({rel_path})",
                dev_exclusions_receipt=dev_exclusions_receipt,
            )
        verify_optional_expected_sha256(
            cif_sha,
            expected_cif_sha,
            field_name=f"ligand_cifs[{idx}].expected_sha256",
        )
        if cif_sha in seen_sha256s:
            raise ValueError(
                f"Duplicate ligand CIF content SHA-256 {cif_sha} in ligand_cifs."
            )
        seen_sha256s.add(cif_sha)

        if cif_sha == parent_model_sha256 or cif_sha == parent_mtz_sha256:
            raise ValueError(
                f"ligand_cifs[{idx}] ({rel_path!r}) SHA-256 collides with parent "
                f"model or MTZ bytes."
            )
        _check_not_excluded_hash(
            cif_sha,
            artifact_label=f"ligand_cifs[{idx}] ({rel_path})",
            dev_exclusions_receipt=dev_exclusions_receipt,
        )

        comp_id: str | None = None
        if entry.get("comp_id") is not None:
            comp_id = validate_non_empty_str(
                entry["comp_id"],
                field_name=f"ligand_cifs[{idx}].comp_id",
            ).upper()
            if comp_id in _FORBIDDEN_LIGAND_IDS:
                raise ValueError(
                    f"ligand_cifs[{idx}].comp_id cannot be solvent/unknown placeholder "
                    f"{comp_id!r}."
                )

        _validate_ligand_cif_content(
            raw_cif_bytes,
            entry_label=f"ligand_cifs[{idx}] ({rel_path!r})",
            declared_comp_id=comp_id,
        )

        item_record: dict[str, Any] = {
            "path": rel_path,
            "sha256": cif_sha,
            "byte_length": len(raw_cif_bytes),
            "artifact_role": "ligand_restraint_cif",
        }
        if comp_id is not None:
            item_record["comp_id"] = comp_id
        normalized_entries.append(item_record)

    normalized_entries.sort(key=lambda x: x["path"])
    bundle_payload = {
        "schema": "phenix_stage3_ligand_restraint_cif_collection_v1",
        "count": len(normalized_entries),
        "files": normalized_entries,
    }
    bundle_sha256 = canonical_json_sha256(bundle_payload)
    verify_optional_expected_sha256(
        bundle_sha256,
        expected_ligand_bundle_sha256,
        field_name="expected_ligand_bundle_sha256",
    )
    return {
        "count": len(normalized_entries),
        "files": normalized_entries,
        "bundle_sha256": bundle_sha256,
    }


def _validate_metadata_contract(
    metadata_bytes: bytes,
    *,
    expected_accession: str,
    expected_target_id: str,
    expected_metadata_sha256: str | None,
) -> tuple[str, dict[str, Any]]:
    """Validate candidate archive/curation metadata JSON bytes.

    Metadata JSON schema and evidence boundary:
    - Required top-level keys:
      - ``accession``: 4-character PDB accession matching the candidate's ``accession``.
      - ``archive_source``: one of ``"wwPDB"``, ``"RCSB"``, ``"wwPDB/RCSB"``.
      - ``experimental_method``: must be ``"X-RAY DIFFRACTION"``.
      - ``diffraction_dataset_count``: strict ``int == 1`` (single diffraction dataset).
      - ``overall_completeness_percent``: finite number in ``[90.0, 100.0]``.
      - ``d_min``: finite positive number ``> 0.0`` (Angstroms).
      - ``polymer_evidence``: mapping with exact keys:
        - ``classification_status``: must be ``"resolved"`` (``"unresolved"`` is rejected as
          unevaluable).
        - ``has_standard_polymer_chains``: strict ``bool == True``.
        - ``ca_only``: strict ``bool == False``.
        - ``unk_only``: strict ``bool == False``.
        - ``polymer_chain_ids``: non-empty list of unique non-empty chain ID strings.
      - ``holo_metal_classification``: mapping with exact keys:
        - ``is_holo_or_metalloprotein``: strict ``bool``.
        - ``category``: ``"apo"`` when ``False``; one of
          ``{"holo", "metalloprotein", "holo_metalloprotein"}`` when ``True``.
        - ``bound_component_ids``: ``[]`` when ``False``; non-empty list of non-water/non-UNK
          chemical component IDs when ``True``.
        - ``evidence_summary``: non-empty string.
    - Optional top-level keys:
      - ``target_id``: if present, must equal ``expected_target_id``.
      - ``deposited_r_free``: ``None`` or finite number in ``(0.0, 1.0]``.
      - ``refmac_r_free``: ``None`` or finite number in ``(0.0, 1.0]``.
      - ``synthetic_fixture``: strict ``bool`` (defaults to ``False``).
    - Validation of this JSON contract checks internal structural and threshold rules on
      the supplied bytes; it does not claim live wwPDB/RCSB network verification.
    """
    metadata_sha256 = sha256_bytes(metadata_bytes, field_name="metadata_bytes")
    verify_optional_expected_sha256(
        metadata_sha256,
        expected_metadata_sha256,
        field_name="expected_metadata_sha256",
    )
    meta = parse_strict_json_bytes(metadata_bytes, field_name="metadata_bytes")
    assert_no_forged_status_claims(meta, context="metadata_bytes")

    unknown_top = set(meta.keys()) - _METADATA_ALLOWED_KEYS
    if unknown_top:
        raise ValueError(
            f"metadata_bytes contains unknown or forbidden keys: {sorted(unknown_top)}."
        )
    missing_top = _METADATA_REQUIRED_KEYS - set(meta.keys())
    if missing_top:
        raise ValueError(
            f"metadata_bytes is missing required keys: {sorted(missing_top)}."
        )

    meta_acc = validate_pdb_accession(
        meta["accession"], field_name="metadata_bytes.accession"
    )
    if meta_acc != expected_accession:
        raise ValueError(
            f"metadata_bytes.accession {meta_acc!r} does not match candidate "
            f"accession {expected_accession!r}."
        )

    if "target_id" in meta and meta["target_id"] is not None:
        meta_tid = validate_non_empty_str(
            meta["target_id"], field_name="metadata_bytes.target_id"
        )
        if meta_tid != expected_target_id:
            raise ValueError(
                f"metadata_bytes.target_id {meta_tid!r} does not match candidate "
                f"target_id {expected_target_id!r}."
            )

    archive_source = validate_non_empty_str(
        meta["archive_source"], field_name="metadata_bytes.archive_source"
    )
    if archive_source not in ALLOWED_ARCHIVE_SOURCES:
        raise ValueError(
            f"metadata_bytes.archive_source must be one of "
            f"{sorted(ALLOWED_ARCHIVE_SOURCES)}, got {archive_source!r}."
        )

    exp_method = validate_non_empty_str(
        meta["experimental_method"],
        field_name="metadata_bytes.experimental_method",
    )
    if exp_method != REQUIRED_EXPERIMENTAL_METHOD:
        raise ValueError(
            f"metadata_bytes.experimental_method must be "
            f"{REQUIRED_EXPERIMENTAL_METHOD!r}, got {exp_method!r}."
        )

    dataset_count = validate_strict_int(
        meta["diffraction_dataset_count"],
        field_name="metadata_bytes.diffraction_dataset_count",
    )
    if dataset_count != REQUIRED_DATASET_COUNT:
        raise ValueError(
            f"metadata_bytes.diffraction_dataset_count must be "
            f"{REQUIRED_DATASET_COUNT} (single diffraction dataset), got {dataset_count}."
        )

    completeness = validate_finite_number(
        meta["overall_completeness_percent"],
        field_name="metadata_bytes.overall_completeness_percent",
        min_value=MIN_COMPLETENESS_PERCENT,
        max_value=MAX_COMPLETENESS_PERCENT,
    )

    d_min = validate_finite_number(
        meta["d_min"],
        field_name="metadata_bytes.d_min",
        strictly_positive=True,
    )

    poly = meta["polymer_evidence"]
    if not isinstance(poly, Mapping):
        raise ValueError("metadata_bytes.polymer_evidence must be a mapping.")
    assert_no_forged_status_claims(poly, context="metadata_bytes.polymer_evidence")
    if set(poly.keys()) != _POLYMER_EVIDENCE_KEYS:
        unknown_poly = set(poly.keys()) - _POLYMER_EVIDENCE_KEYS
        missing_poly = _POLYMER_EVIDENCE_KEYS - set(poly.keys())
        raise ValueError(
            f"metadata_bytes.polymer_evidence key mismatch: "
            f"missing={sorted(missing_poly)}, unknown={sorted(unknown_poly)}."
        )
    poly_status = validate_non_empty_str(
        poly["classification_status"],
        field_name="metadata_bytes.polymer_evidence.classification_status",
    )
    if poly_status != "resolved":
        raise ValueError(
            f"metadata_bytes.polymer_evidence.classification_status must be 'resolved' "
            f"(unresolved polymer classification is unevaluable), got {poly_status!r}."
        )
    has_std_poly = validate_strict_bool(
        poly["has_standard_polymer_chains"],
        field_name="metadata_bytes.polymer_evidence.has_standard_polymer_chains",
    )
    if has_std_poly is not True:
        raise ValueError(
            "metadata_bytes.polymer_evidence.has_standard_polymer_chains must be True."
        )
    ca_only = validate_strict_bool(
        poly["ca_only"],
        field_name="metadata_bytes.polymer_evidence.ca_only",
    )
    if ca_only is not False:
        raise ValueError("CA-only models are excluded by U01 (ca_only must be False).")
    unk_only = validate_strict_bool(
        poly["unk_only"],
        field_name="metadata_bytes.polymer_evidence.unk_only",
    )
    if unk_only is not False:
        raise ValueError(
            "UNK-only models are excluded by U01 (unk_only must be False)."
        )
    raw_chains = poly["polymer_chain_ids"]
    if not isinstance(raw_chains, list) or len(raw_chains) == 0:
        raise ValueError(
            "metadata_bytes.polymer_evidence.polymer_chain_ids must be a non-empty list."
        )
    chain_ids: list[str] = []
    seen_chains: set[str] = set()
    for idx, ch in enumerate(raw_chains):
        ch_str = validate_non_empty_str(
            ch,
            field_name=f"metadata_bytes.polymer_evidence.polymer_chain_ids[{idx}]",
        )
        if ch_str in seen_chains:
            raise ValueError(
                f"Duplicate chain ID {ch_str!r} in polymer_chain_ids."
            )
        seen_chains.add(ch_str)
        chain_ids.append(ch_str)

    holo = meta["holo_metal_classification"]
    if not isinstance(holo, Mapping):
        raise ValueError("metadata_bytes.holo_metal_classification must be a mapping.")
    assert_no_forged_status_claims(
        holo, context="metadata_bytes.holo_metal_classification"
    )
    if set(holo.keys()) != _HOLO_CLASSIFICATION_KEYS:
        unknown_holo = set(holo.keys()) - _HOLO_CLASSIFICATION_KEYS
        missing_holo = _HOLO_CLASSIFICATION_KEYS - set(holo.keys())
        raise ValueError(
            f"metadata_bytes.holo_metal_classification key mismatch: "
            f"missing={sorted(missing_holo)}, unknown={sorted(unknown_holo)}."
        )
    is_holo = validate_strict_bool(
        holo["is_holo_or_metalloprotein"],
        field_name="metadata_bytes.holo_metal_classification.is_holo_or_metalloprotein",
    )
    holo_cat = validate_non_empty_str(
        holo["category"],
        field_name="metadata_bytes.holo_metal_classification.category",
    )
    raw_comps = holo["bound_component_ids"]
    if not isinstance(raw_comps, list):
        raise ValueError(
            "metadata_bytes.holo_metal_classification.bound_component_ids must be a list."
        )
    comp_ids: list[str] = []
    seen_comps: set[str] = set()
    for idx, comp in enumerate(raw_comps):
        comp_str = validate_non_empty_str(
            comp,
            field_name=(
                f"metadata_bytes.holo_metal_classification.bound_component_ids[{idx}]"
            ),
        ).upper()
        if comp_str in _FORBIDDEN_LIGAND_IDS:
            raise ValueError(
                f"bound_component_ids[{idx}] cannot be solvent/unknown placeholder "
                f"{comp_str!r}."
            )
        if comp_str in seen_comps:
            raise ValueError(
                f"Duplicate chemical component ID {comp_str!r} in bound_component_ids."
            )
        seen_comps.add(comp_str)
        comp_ids.append(comp_str)

    evidence_summary = validate_non_empty_str(
        holo["evidence_summary"],
        field_name="metadata_bytes.holo_metal_classification.evidence_summary",
    )
    if is_holo:
        if holo_cat not in _ALLOWED_HOLO_CATEGORIES:
            raise ValueError(
                f"When is_holo_or_metalloprotein is True, category must be one of "
                f"{sorted(_ALLOWED_HOLO_CATEGORIES)}, got {holo_cat!r}."
            )
        if len(comp_ids) == 0:
            raise ValueError(
                "When is_holo_or_metalloprotein is True, bound_component_ids must be "
                "non-empty."
            )
    else:
        if holo_cat != "apo":
            raise ValueError(
                f"When is_holo_or_metalloprotein is False, category must be 'apo', "
                f"got {holo_cat!r}."
            )
        if len(comp_ids) != 0:
            raise ValueError(
                f"When is_holo_or_metalloprotein is False, bound_component_ids must be "
                f"empty, got {comp_ids!r}."
            )

    deposited_r_free: float | None = None
    if meta.get("deposited_r_free") is not None:
        deposited_r_free = validate_finite_number(
            meta["deposited_r_free"],
            field_name="metadata_bytes.deposited_r_free",
            strictly_positive=True,
            max_value=1.0,
        )

    refmac_r_free: float | None = None
    if meta.get("refmac_r_free") is not None:
        refmac_r_free = validate_finite_number(
            meta["refmac_r_free"],
            field_name="metadata_bytes.refmac_r_free",
            strictly_positive=True,
            max_value=1.0,
        )

    synthetic_fixture = False
    if "synthetic_fixture" in meta:
        synthetic_fixture = validate_strict_bool(
            meta["synthetic_fixture"],
            field_name="metadata_bytes.synthetic_fixture",
        )

    applicability = deposition_applicability(deposited_r_free, refmac_r_free)

    validated_meta = {
        "accession": meta_acc,
        "archive_source": archive_source,
        "experimental_method": exp_method,
        "diffraction_dataset_count": dataset_count,
        "overall_completeness_percent": completeness,
        "d_min": d_min,
        "polymer_evidence": {
            "classification_status": poly_status,
            "has_standard_polymer_chains": has_std_poly,
            "ca_only": ca_only,
            "unk_only": unk_only,
            "polymer_chain_ids": chain_ids,
        },
        "holo_metal_classification": {
            "is_holo_or_metalloprotein": is_holo,
            "category": holo_cat,
            "bound_component_ids": comp_ids,
            "evidence_summary": evidence_summary,
        },
        "deposition_r_free": {
            "deposited_r_free": deposited_r_free,
            "refmac_r_free": refmac_r_free,
            "applicability": applicability,
            "refmac_substituted_for_deposited_r_free": False,
        },
        "synthetic_fixture": synthetic_fixture,
    }
    return metadata_sha256, validated_meta


def _normalize_mtz_selectors(
    mtz_selectors: Any,
) -> tuple[str, str, str, list[int], int]:
    if not isinstance(mtz_selectors, Mapping):
        raise ValueError(
            f"mtz_selectors must be a mapping, got {type(mtz_selectors).__name__}."
        )
    assert_no_forged_status_claims(mtz_selectors, context="mtz_selectors")

    canonical_keys = {
        "f_label",
        "sigf_label",
        "free_flag_label",
        "valid_flag_set",
        "test_flag_value",
    }
    alias_keys = {
        "obs_f",
        "obs_sigf",
        "free_flag",
        "flag_values",
        "free_value",
    }
    unknown = set(mtz_selectors.keys()) - (canonical_keys | alias_keys)
    if unknown:
        raise ValueError(
            f"mtz_selectors contains unknown keys: {sorted(unknown)}."
        )

    def _pick(primary: str, alias: str) -> Any:
        has_p = primary in mtz_selectors
        has_a = alias in mtz_selectors
        if has_p and has_a:
            raise ValueError(
                f"mtz_selectors cannot specify both {primary!r} and alias {alias!r}."
            )
        if not has_p and not has_a:
            raise ValueError(
                f"mtz_selectors is missing required selector {primary!r}."
            )
        return mtz_selectors[primary] if has_p else mtz_selectors[alias]

    f_label = validate_non_empty_str(
        _pick("f_label", "obs_f"), field_name="mtz_selectors.f_label"
    )
    sigf_label = validate_non_empty_str(
        _pick("sigf_label", "obs_sigf"), field_name="mtz_selectors.sigf_label"
    )
    free_label = validate_non_empty_str(
        _pick("free_flag_label", "free_flag"),
        field_name="mtz_selectors.free_flag_label",
    )
    if len({f_label, sigf_label, free_label}) != 3:
        raise ValueError(
            f"MTZ column selectors (f_label, sigf_label, free_flag_label) must be "
            f"distinct, got {(f_label, sigf_label, free_label)!r}."
        )

    raw_flags = _pick("valid_flag_set", "flag_values")
    if isinstance(raw_flags, (str, bytes, bytearray, Mapping)) or not isinstance(
        raw_flags, (Sequence, set, frozenset)
    ):
        raise ValueError(
            "mtz_selectors.valid_flag_set must be a sequence or set of >= 2 strict ints."
        )
    flag_list: list[int] = []
    seen_flags: set[int] = set()
    for idx, val in enumerate(raw_flags):
        checked_flag = validate_strict_int(
            val, field_name=f"mtz_selectors.valid_flag_set[{idx}]"
        )
        if checked_flag in seen_flags:
            raise ValueError(
                f"Duplicate flag value {checked_flag} in mtz_selectors.valid_flag_set."
            )
        seen_flags.add(checked_flag)
        flag_list.append(checked_flag)

    if len(flag_list) < 2:
        raise ValueError(
            f"mtz_selectors.valid_flag_set must contain at least 2 distinct ints, "
            f"got {flag_list!r}."
        )
    flag_list.sort()

    test_val = validate_strict_int(
        _pick("test_flag_value", "free_value"),
        field_name="mtz_selectors.test_flag_value",
    )
    if test_val not in seen_flags:
        raise ValueError(
            f"mtz_selectors.test_flag_value {test_val} is not in "
            f"valid_flag_set {flag_list}."
        )
    return f_label, sigf_label, free_label, flag_list, test_val


def _validate_reflection_gates(
    *,
    total_rows: int,
    eligible_rows: int,
    free_rows: int,
    work_rows: int,
    invalid_flag_rows: int,
) -> None:
    if invalid_flag_rows != 0:
        raise ValueError(
            f"MTZ has {invalid_flag_rows} usable reflections with invalid free-flag values."
        )
    if total_rows < 1 or eligible_rows < 1:
        raise ValueError(
            f"MTZ must have positive total and eligible reflections, got "
            f"total_rows={total_rows}, eligible_rows={eligible_rows}."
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


def audit_candidate(
    *,
    target_id: str,
    accession: str,
    model_bytes: bytes,
    mtz_bytes: bytes,
    metadata_bytes: bytes,
    ligand_cifs: Sequence[Mapping[str, Any]] | Mapping[str, bytes],
    mtz_selectors: Mapping[str, Any],
    dev_exclusions: Mapping[str, Any] | None = None,
    expected_model_sha256: str | None = None,
    expected_mtz_sha256: str | None = None,
    expected_metadata_sha256: str | None = None,
    expected_ligand_bundle_sha256: str | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Audit a single candidate target's local bytes, metadata contract, and MTZ reflections.

    Returns a deterministic, result-free local-byte intake contract receipt.
    """
    _reject_extra_kwargs(extra_kwargs, context="audit_candidate")

    checked_target_id = validate_non_empty_str(target_id, field_name="target_id")
    normalized_accession = validate_pdb_accession(accession, field_name="accession")

    bound_exclusions = (
        load_development_exclusions()
        if dev_exclusions is None
        else load_development_exclusions(dev_exclusions)
    )
    excluded_set = set(bound_exclusions["excluded_accessions"])
    _check_not_excluded_accession_or_target(
        normalized_accession=normalized_accession,
        target_id=checked_target_id,
        excluded_set=excluded_set,
    )

    if expected_model_sha256 is not None:
        checked_exp_model_sha = validate_sha256(
            expected_model_sha256,
            field_name="expected_model_sha256",
        )
        _check_not_excluded_hash(
            checked_exp_model_sha,
            artifact_label="model_bytes",
            dev_exclusions_receipt=bound_exclusions,
        )
    parent_model_sha256 = sha256_bytes(model_bytes, field_name="model_bytes")
    verify_optional_expected_sha256(
        parent_model_sha256,
        expected_model_sha256,
        field_name="expected_model_sha256",
    )
    if expected_mtz_sha256 is not None:
        checked_exp_mtz_sha = validate_sha256(
            expected_mtz_sha256,
            field_name="expected_mtz_sha256",
        )
        _check_not_excluded_hash(
            checked_exp_mtz_sha,
            artifact_label="mtz_bytes",
            dev_exclusions_receipt=bound_exclusions,
        )
    parent_mtz_sha256 = sha256_bytes(mtz_bytes, field_name="mtz_bytes")
    verify_optional_expected_sha256(
        parent_mtz_sha256,
        expected_mtz_sha256,
        field_name="expected_mtz_sha256",
    )
    if parent_model_sha256 == parent_mtz_sha256:
        raise ValueError(
            "model_bytes and mtz_bytes cannot have identical SHA-256 digests."
        )

    _check_not_excluded_hash(
        parent_model_sha256,
        artifact_label="model_bytes",
        dev_exclusions_receipt=bound_exclusions,
    )
    _check_not_excluded_hash(
        parent_mtz_sha256,
        artifact_label="mtz_bytes",
        dev_exclusions_receipt=bound_exclusions,
    )

    ligand_bundle = _validate_ligand_cifs(
        ligand_cifs,
        parent_model_sha256=parent_model_sha256,
        parent_mtz_sha256=parent_mtz_sha256,
        dev_exclusions_receipt=bound_exclusions,
        expected_ligand_bundle_sha256=expected_ligand_bundle_sha256,
    )

    if expected_metadata_sha256 is not None:
        checked_exp_meta_sha = validate_sha256(
            expected_metadata_sha256,
            field_name="expected_metadata_sha256",
        )
        _check_not_excluded_hash(
            checked_exp_meta_sha,
            artifact_label="metadata_bytes",
            dev_exclusions_receipt=bound_exclusions,
        )
    metadata_sha256, validated_meta = _validate_metadata_contract(
        metadata_bytes,
        expected_accession=normalized_accession,
        expected_target_id=checked_target_id,
        expected_metadata_sha256=expected_metadata_sha256,
    )
    if (
        metadata_sha256 == parent_model_sha256
        or metadata_sha256 == parent_mtz_sha256
    ):
        raise ValueError(
            "metadata_bytes SHA-256 cannot collide with model_bytes or mtz_bytes."
        )
    _check_not_excluded_hash(
        metadata_sha256,
        artifact_label="metadata_bytes",
        dev_exclusions_receipt=bound_exclusions,
    )

    tier = str(resolution_tier(validated_meta["d_min"]))

    f_label, sigf_label, free_label, valid_flag_list, test_flag_val = (
        _normalize_mtz_selectors(mtz_selectors)
    )
    mtz_audit = audit_mtz_retention(
        mtz_bytes,
        mtz_bytes,
        input_labels=(f_label, sigf_label, free_label),
        output_labels=(f_label, sigf_label, free_label),
        flag_values=set(valid_flag_list),
        free_value=test_flag_val,
    )
    if mtz_audit.get("audit_status") != "preserved":
        raise ValueError(
            f"MTZ reflection retention audit failed with status "
            f"{mtz_audit.get('audit_status')!r}."
        )
    mtz_in = mtz_audit["input"]
    raw_rows = validate_strict_int(
        mtz_in["raw_rows"], field_name="mtz_audit.input.raw_rows", min_value=1
    )
    eligible_rows = validate_strict_int(
        mtz_in["eligible_rows"], field_name="mtz_audit.input.eligible_rows", min_value=1
    )
    free_rows = validate_strict_int(
        mtz_in["free_rows"], field_name="mtz_audit.input.free_rows", min_value=0
    )
    work_rows = validate_strict_int(
        mtz_in["work_rows"], field_name="mtz_audit.input.work_rows", min_value=0
    )
    zero_f_rows = validate_strict_int(
        mtz_in["zero_f"], field_name="mtz_audit.input.zero_f", min_value=0
    )
    negative_f_rows = validate_strict_int(
        mtz_in["negative_f"], field_name="mtz_audit.input.negative_f", min_value=0
    )
    excluded_nonfinite_f = validate_strict_int(
        mtz_in["excluded_nonfinite_f"],
        field_name="mtz_audit.input.excluded_nonfinite_f",
        min_value=0,
    )
    excluded_nonpositive_or_nonfinite_sigf = validate_strict_int(
        mtz_in["excluded_nonpositive_or_nonfinite_sigf"],
        field_name="mtz_audit.input.excluded_nonpositive_or_nonfinite_sigf",
        min_value=0,
    )
    invalid_flag_rows = validate_strict_int(
        mtz_in["observed_rows_with_invalid_flags"],
        field_name="mtz_audit.input.observed_rows_with_invalid_flags",
        min_value=0,
    )

    _validate_reflection_gates(
        total_rows=raw_rows,
        eligible_rows=eligible_rows,
        free_rows=free_rows,
        work_rows=work_rows,
        invalid_flag_rows=invalid_flag_rows,
    )

    payload: dict[str, Any] = {
        "schema": CANDIDATE_RECEIPT_SCHEMA,
        "stage3_status": "candidate_local_contract_validated_not_enrolled",
        "metadata_verification_scope": (
            "supplied_metadata_contract_validated_not_archive_verified"
        ),
        "synthetic_fixture": validated_meta["synthetic_fixture"],
        "target_id": checked_target_id,
        "accession": normalized_accession,
        "archive_source": validated_meta["archive_source"],
        "experimental_method": validated_meta["experimental_method"],
        "diffraction_dataset_count": validated_meta["diffraction_dataset_count"],
        "overall_completeness_percent": validated_meta["overall_completeness_percent"],
        "d_min": validated_meta["d_min"],
        "resolution_tier": tier,
        "parent_model_sha256": parent_model_sha256,
        "parent_model_byte_length": len(model_bytes),
        "parent_mtz_sha256": parent_mtz_sha256,
        "parent_mtz_byte_length": len(mtz_bytes),
        "parent_ligand_cif_sha256": ligand_bundle["bundle_sha256"],
        "ligand_cifs": ligand_bundle["files"],
        "metadata_sha256": metadata_sha256,
        "metadata_byte_length": len(metadata_bytes),
        "dev_exclusions_manifest_sha256": bound_exclusions["manifest_sha256"],
        "polymer_evidence": validated_meta["polymer_evidence"],
        "holo_metal_classification": validated_meta["holo_metal_classification"],
        "deposition_r_free": validated_meta["deposition_r_free"],
        "mtz_selectors": {
            "f_label": f_label,
            "sigf_label": sigf_label,
            "free_flag_label": free_label,
            "valid_flag_set": valid_flag_list,
            "test_flag_value": test_flag_val,
        },
        "mtz_reflection_audit": {
            "audit_status": "preserved",
            "raw_rows": raw_rows,
            "total_rows": raw_rows,
            "eligible_rows": eligible_rows,
            "free_rows": free_rows,
            "work_rows": work_rows,
            "zero_f": zero_f_rows,
            "zero_f_rows": zero_f_rows,
            "negative_f": negative_f_rows,
            "negative_f_rows": negative_f_rows,
            "excluded_nonfinite_f": excluded_nonfinite_f,
            "excluded_nonpositive_or_nonfinite_sigf": (
                excluded_nonpositive_or_nonfinite_sigf
            ),
            "observed_rows_with_invalid_flags": invalid_flag_rows,
            "invalid_flag_rows": invalid_flag_rows,
            "free_fraction_permille_numerator": FREE_FRACTION_DENOMINATOR * free_rows,
            "free_fraction_permille_denominator": eligible_rows,
        },
        "sequence_fold_dedup_verified": False,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["candidate_contract_sha256"] = canonical_json_sha256(stamped)
    return stamped


_COHORT_CANDIDATE_REQUIRED_RAW_KEYS: tuple[str, ...] = (
    "target_id",
    "accession",
    "model_bytes",
    "mtz_bytes",
    "metadata_bytes",
    "ligand_cifs",
    "mtz_selectors",
)
_COHORT_CANDIDATE_OPTIONAL_EXPECTED_HASH_KEYS: frozenset[str] = frozenset(
    {
        "expected_model_sha256",
        "expected_mtz_sha256",
        "expected_metadata_sha256",
        "expected_ligand_bundle_sha256",
    }
)
_COHORT_CANDIDATE_RECEIPT_COMPARE_KEYS: tuple[str, ...] = (
    "schema",
    "stage3_status",
    "metadata_verification_scope",
    "synthetic_fixture",
    "target_id",
    "archive_source",
    "experimental_method",
    "diffraction_dataset_count",
    "overall_completeness_percent",
    "d_min",
    "resolution_tier",
    "parent_model_sha256",
    "parent_model_byte_length",
    "parent_mtz_sha256",
    "parent_mtz_byte_length",
    "parent_ligand_cif_sha256",
    "metadata_sha256",
    "metadata_byte_length",
    "dev_exclusions_manifest_sha256",
    "polymer_evidence",
    "holo_metal_classification",
    "deposition_r_free",
    "mtz_reflection_audit",
    "sequence_fold_dedup_verified",
    "registration_status",
    "held_out_enrolled",
    "frozen_result_free",
    "execution_authorized",
    "outcomes_included",
    "selected_identifier",
)
_COHORT_CANDIDATE_ALLOWED_KEYS: frozenset[str] = (
    frozenset(_COHORT_CANDIDATE_REQUIRED_RAW_KEYS)
    | _COHORT_CANDIDATE_OPTIONAL_EXPECTED_HASH_KEYS
    | frozenset(_COHORT_CANDIDATE_RECEIPT_COMPARE_KEYS)
    | {"candidate_contract_sha256", "candidate_receipt"}
)


def _resolve_cohort_expected_sha256(
    candidate: Mapping[str, Any],
    *,
    idx: int,
    explicit_key: str,
    receipt_key: str,
) -> str | None:
    has_exp = candidate.get(explicit_key) is not None
    has_rec = candidate.get(receipt_key) is not None
    if has_exp and has_rec:
        exp_sha = validate_sha256(
            candidate[explicit_key],
            field_name=f"candidates[{idx}].{explicit_key}",
        )
        rec_sha = validate_sha256(
            candidate[receipt_key],
            field_name=f"candidates[{idx}].{receipt_key}",
        )
        if exp_sha != rec_sha:
            raise ValueError(
                f"candidates[{idx}].{explicit_key} ({exp_sha}) conflicts with "
                f"{receipt_key} ({rec_sha})."
            )
        return exp_sha
    if has_exp:
        return validate_sha256(
            candidate[explicit_key],
            field_name=f"candidates[{idx}].{explicit_key}",
        )
    if has_rec:
        return validate_sha256(
            candidate[receipt_key],
            field_name=f"candidates[{idx}].{receipt_key}",
        )
    return None


def _verify_candidate_for_cohort(
    candidate: Mapping[str, Any],
    *,
    idx: int,
    bound_exclusions: Mapping[str, Any],
) -> dict[str, Any]:
    if not isinstance(candidate, Mapping):
        raise ValueError(
            f"candidates[{idx}] must be a mapping, got {type(candidate).__name__}."
        )
    assert_no_forged_status_claims(candidate, context=f"candidates[{idx}]")

    unknown_keys = set(candidate.keys()) - _COHORT_CANDIDATE_ALLOWED_KEYS
    if unknown_keys:
        raise ValueError(
            f"candidates[{idx}] contains unknown keys: {sorted(unknown_keys)}."
        )

    for req_raw in _COHORT_CANDIDATE_REQUIRED_RAW_KEYS:
        if req_raw not in candidate:
            raise ValueError(
                f"candidates[{idx}] is missing required raw intake input {req_raw!r}; "
                f"cohort validation requires raw-byte replay via audit_candidate."
            )

    expected_model_sha = _resolve_cohort_expected_sha256(
        candidate,
        idx=idx,
        explicit_key="expected_model_sha256",
        receipt_key="parent_model_sha256",
    )
    expected_mtz_sha = _resolve_cohort_expected_sha256(
        candidate,
        idx=idx,
        explicit_key="expected_mtz_sha256",
        receipt_key="parent_mtz_sha256",
    )
    expected_meta_sha = _resolve_cohort_expected_sha256(
        candidate,
        idx=idx,
        explicit_key="expected_metadata_sha256",
        receipt_key="metadata_sha256",
    )
    expected_ligand_bundle_sha = _resolve_cohort_expected_sha256(
        candidate,
        idx=idx,
        explicit_key="expected_ligand_bundle_sha256",
        receipt_key="parent_ligand_cif_sha256",
    )

    recomputed = audit_candidate(
        target_id=candidate["target_id"],
        accession=candidate["accession"],
        model_bytes=candidate["model_bytes"],
        mtz_bytes=candidate["mtz_bytes"],
        metadata_bytes=candidate["metadata_bytes"],
        ligand_cifs=candidate["ligand_cifs"],
        mtz_selectors=candidate["mtz_selectors"],
        dev_exclusions=bound_exclusions,
        expected_model_sha256=expected_model_sha,
        expected_mtz_sha256=expected_mtz_sha,
        expected_metadata_sha256=expected_meta_sha,
        expected_ligand_bundle_sha256=expected_ligand_bundle_sha,
    )

    if candidate.get("candidate_receipt") is not None:
        cand_receipt = candidate["candidate_receipt"]
        if not isinstance(cand_receipt, Mapping):
            raise ValueError(
                f"candidates[{idx}].candidate_receipt must be a mapping, "
                f"got {type(cand_receipt).__name__}."
            )
        assert_no_forged_status_claims(
            cand_receipt, context=f"candidates[{idx}].candidate_receipt"
        )
        declared_nested_sha = validate_sha256(
            cand_receipt.get("candidate_contract_sha256"),
            field_name=f"candidates[{idx}].candidate_receipt.candidate_contract_sha256",
        )
        nested_without_sha = {
            k: v for k, v in cand_receipt.items() if k != "candidate_contract_sha256"
        }
        recomputed_nested_sha = canonical_json_sha256(nested_without_sha)
        if recomputed_nested_sha != declared_nested_sha:
            raise ValueError(
                f"candidates[{idx}].candidate_receipt has a stale or tampered "
                f"candidate_contract_sha256: declared {declared_nested_sha}, "
                f"recomputed {recomputed_nested_sha}."
            )
        if set(cand_receipt.keys()) != set(recomputed.keys()):
            raise ValueError(
                f"candidates[{idx}].candidate_receipt keys do not match "
                f"replayed audit_candidate receipt keys."
            )
        for rkey, rval in recomputed.items():
            if cand_receipt.get(rkey) != rval:
                raise ValueError(
                    f"candidates[{idx}].candidate_receipt.{rkey} does not match "
                    f"replayed audit_candidate value: declared {cand_receipt.get(rkey)!r}, "
                    f"replayed {rval!r} (stale or tampered candidate_contract_sha256)."
                )

    has_receipt_claims = (
        "schema" in candidate or "candidate_contract_sha256" in candidate
    )
    if has_receipt_claims and candidate["accession"] != recomputed["accession"]:
        raise ValueError(
            f"candidates[{idx}].accession must be normalized uppercase "
            f"{recomputed['accession']!r}, got {candidate['accession']!r}."
        )

    for key in _COHORT_CANDIDATE_RECEIPT_COMPARE_KEYS:
        if key in candidate and candidate[key] != recomputed[key]:
            raise ValueError(
                f"candidates[{idx}].{key} does not match replayed audit_candidate "
                f"value: declared {candidate[key]!r}, replayed {recomputed[key]!r} "
                f"(stale or tampered candidate_contract_sha256)."
            )

    if "candidate_contract_sha256" in candidate:
        declared_contract_sha = validate_sha256(
            candidate["candidate_contract_sha256"],
            field_name=f"candidates[{idx}].candidate_contract_sha256",
        )
        if declared_contract_sha != recomputed["candidate_contract_sha256"]:
            raise ValueError(
                f"candidates[{idx}] has a stale or tampered candidate_contract_sha256: "
                f"declared {declared_contract_sha}, replayed "
                f"{recomputed['candidate_contract_sha256']}."
            )

    return recomputed


def validate_cohort_quotas(
    candidates: Sequence[Mapping[str, Any]],
    *,
    dev_exclusions: Mapping[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Replay byte-backed candidate intake and validate Stage 3 cohort and per-tier quotas.

    Enforces:
    - Every candidate entry must supply retained raw inputs (``target_id``, ``accession``,
      ``model_bytes``, ``mtz_bytes``, ``metadata_bytes``, ``ligand_cifs``, ``mtz_selectors``)
      and is replayed through :func:`audit_candidate` before cohort admission; any supplied
      receipt fields or ``candidate_contract_sha256`` are verified against the replayed receipt.
    - Exactly 48 distinct candidates (no duplicate accession, target_id, model SHA-256,
      MTZ SHA-256, or metadata SHA-256).
    - Exactly 12 candidates in each resolution tier ``T1``, ``T2``, ``T3``, ``T4``
      (recomputed via :func:`scripts.phenix_stage2_profiles.resolution_tier`).
    - At least 4 holo/metalloprotein candidates in EVERY tier ``T1``, ``T2``, ``T3``, ``T4``
      and at least 16 total across the cohort.
    - All candidates bound to the same verified Stage 2 development exclusion manifest.
    - Output attests quota-contract validity only; ``sequence_fold_dedup_verified`` and
      ``held_out_enrolled`` remain ``False``.
    """
    _reject_extra_kwargs(extra_kwargs, context="validate_cohort_quotas")
    if isinstance(candidates, (str, bytes, bytearray, Mapping)) or not isinstance(
        candidates, Sequence
    ):
        raise ValueError(
            f"candidates must be a Sequence of candidate mappings, "
            f"got {type(candidates).__name__}."
        )

    bound_exclusions = (
        load_development_exclusions()
        if dev_exclusions is None
        else load_development_exclusions(dev_exclusions)
    )

    if len(candidates) != COHORT_REQUIRED_TOTAL:
        raise ValueError(
            f"Stage 3 cohort quota requires exactly {COHORT_REQUIRED_TOTAL} candidates, "
            f"got {len(candidates)}."
        )

    verified_candidates: list[dict[str, Any]] = []
    seen_accessions: set[str] = set()
    seen_target_ids_upper: set[str] = set()
    seen_model_shas: set[str] = set()
    seen_mtz_shas: set[str] = set()
    seen_metadata_shas: set[str] = set()
    seen_all_primary_shas: set[str] = set()

    tier_total_counts: dict[str, int] = {tier: 0 for tier in TIER_IDS}
    tier_holo_counts: dict[str, int] = {tier: 0 for tier in TIER_IDS}
    any_synthetic = False

    for idx, raw_cand in enumerate(candidates):
        cand = _verify_candidate_for_cohort(
            raw_cand,
            idx=idx,
            bound_exclusions=bound_exclusions,
        )
        acc = cand["accession"]
        tid = cand["target_id"]
        tid_upper = tid.upper()
        model_sha = cand["parent_model_sha256"]
        mtz_sha = cand["parent_mtz_sha256"]
        meta_sha = cand["metadata_sha256"]

        if acc in seen_accessions:
            raise ValueError(
                f"Duplicate accession {acc!r} in cohort at index {idx}."
            )
        seen_accessions.add(acc)

        if tid_upper in seen_target_ids_upper:
            raise ValueError(
                f"Duplicate target_id {tid!r} in cohort at index {idx}."
            )
        seen_target_ids_upper.add(tid_upper)

        if model_sha in seen_model_shas or model_sha in seen_all_primary_shas:
            raise ValueError(
                f"Duplicate or colliding parent_model_sha256 {model_sha} in cohort "
                f"at index {idx} ({acc!r})."
            )
        seen_model_shas.add(model_sha)
        seen_all_primary_shas.add(model_sha)

        if mtz_sha in seen_mtz_shas or mtz_sha in seen_all_primary_shas:
            raise ValueError(
                f"Duplicate or colliding parent_mtz_sha256 {mtz_sha} in cohort "
                f"at index {idx} ({acc!r})."
            )
        seen_mtz_shas.add(mtz_sha)
        seen_all_primary_shas.add(mtz_sha)

        if meta_sha in seen_metadata_shas or meta_sha in seen_all_primary_shas:
            raise ValueError(
                f"Duplicate or colliding metadata_sha256 {meta_sha} in cohort "
                f"at index {idx} ({acc!r})."
            )
        seen_metadata_shas.add(meta_sha)
        seen_all_primary_shas.add(meta_sha)

        tier = str(resolution_tier(cand["d_min"]))
        tier_total_counts[tier] += 1
        if cand["holo_metal_classification"]["is_holo_or_metalloprotein"]:
            tier_holo_counts[tier] += 1
        if cand.get("synthetic_fixture") is True:
            any_synthetic = True

        verified_candidates.append(cand)

    for tier in TIER_IDS:
        if tier_total_counts[tier] != COHORT_REQUIRED_PER_TIER:
            raise ValueError(
                f"Stage 3 cohort requires exactly {COHORT_REQUIRED_PER_TIER} targets per "
                f"tier; got tier_counts={tier_total_counts}."
            )

    total_holo = sum(tier_holo_counts.values())
    for tier in TIER_IDS:
        if tier_holo_counts[tier] < COHORT_MIN_HOLO_PER_TIER:
            raise ValueError(
                f"Stage 3 cohort requires >= {COHORT_MIN_HOLO_PER_TIER} "
                f"holo/metalloprotein targets in every tier; got "
                f"tier_holo_counts={tier_holo_counts} (total_holo={total_holo})."
            )
    if total_holo < COHORT_MIN_HOLO_TOTAL:
        raise ValueError(
            f"Stage 3 cohort requires >= {COHORT_MIN_HOLO_TOTAL} total "
            f"holo/metalloprotein targets; got {total_holo}."
        )

    ordered_summaries = [
        {
            "target_id": c["target_id"],
            "accession": c["accession"],
            "resolution_tier": c["resolution_tier"],
            "d_min": c["d_min"],
            "is_holo_or_metalloprotein": c["holo_metal_classification"][
                "is_holo_or_metalloprotein"
            ],
            "parent_model_sha256": c["parent_model_sha256"],
            "parent_mtz_sha256": c["parent_mtz_sha256"],
            "parent_ligand_cif_sha256": c["parent_ligand_cif_sha256"],
            "metadata_sha256": c["metadata_sha256"],
            "candidate_contract_sha256": c["candidate_contract_sha256"],
        }
        for c in verified_candidates
    ]

    payload: dict[str, Any] = {
        "schema": COHORT_QUOTA_RECEIPT_SCHEMA,
        "stage3_status": "quota_contract_validated_not_deduped_not_enrolled",
        "quota_contract_valid": True,
        "sequence_fold_dedup_verified": False,
        "dedup_status": "not_assessed_requires_separate_stage3_dedup_validator",
        "metadata_verification_scope": (
            "supplied_metadata_contract_validated_not_archive_verified"
        ),
        "synthetic_fixture": any_synthetic,
        "dev_exclusions_manifest_sha256": bound_exclusions["manifest_sha256"],
        "total_candidates": len(verified_candidates),
        "tier_counts": tier_total_counts,
        "tier_holo_or_metalloprotein_counts": tier_holo_counts,
        "total_holo_or_metalloprotein_count": total_holo,
        "candidates": ordered_summaries,
    }
    stamped = stamp_result_free_receipt(payload)
    stamped["cohort_quota_receipt_sha256"] = canonical_json_sha256(stamped)
    return stamped
