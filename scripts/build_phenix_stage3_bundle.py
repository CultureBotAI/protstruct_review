#!/usr/bin/env python3
"""Deterministic Stage 3 source-contract assemblies and result-free bundle builder/verifier (Tasks 3611 & 3612).

Scope and epistemic boundary:
- This module provides deterministic Stage 3 source-contract assemblies and on-disk bundle
  generation/verification under ``ref/research/data/phenix_stage3_2026-11-17`` (or a
  caller-supplied ``--output-dir``) built on top of the accepted Stage 3 modules and the
  48-target synthetic source pool (:mod:`phenix_stage3_synthetic`):
  1. Intake candidate receipts, cohort quota receipt, and 23-accession Stage 2
     development-exclusion source/receipt (:func:`assemble_stage3_intake_and_quota_contracts`).
  2. Full 48-candidate + 23-development-exclusion deduplication inventory and comparison
     plan, kept strictly separate from a bounded 2-candidate (``T003``, ``T015``) +
     23-development-exclusion synthetic parser-example lineage assembly
     (:func:`assemble_stage3_dedup_contracts`).
  3. Materialized ``R_sleep`` partition plans, physical derivative and hygienic control
     MTZ bytes, byte-audit receipts, and verified transformation manifests across all 48
     targets (:func:`assemble_stage3_rsleep_contracts`).
  4. Representative ``U11`` active-site inventories, reviewed annotations, selections,
     separate U11 target-metadata contracts joined to intake ``d_min`` and
     ``parent_mtz_sha256``, result-free registries, and a cohort-wide 20-target
     holo/metalloprotein coverage ledger (:func:`assemble_stage3_active_site_contracts`).
  5. Representative reciprocal-space (``bin_domain_declaration=None``, 3-key intake flag
     selector binding), heavy-atom ``U07`` population projection, dual-``T05`` and
     co-reported covalent geometry (with retained restraint dictionary source bytes),
     and ``T16`` multimer interface/assembly evaluator contracts (including both the 9
     representative multi-chain pool targets and a distinct synthetic symmetric homodimer
     requiring ``AB:AB`` and ``AB:BA``)
     (:func:`assemble_stage3_evaluator_contracts`).
  6. Private human refiner qualifications, 48-target / 84-session allocation authority,
     independent private identity authority (canonical UTF-8 JSON bytes), 48 per-target
     comparative trajectory schedules, 48 Custodian seals, bounded representative public
     executor/assessor session packet projections and private session audits (``S001``,
     ``S002``, ``S006``, ``S049``, ``S073``), explicit non-materialized session coverage
     ledger (79 remaining scheduled sessions), and explicit unmaterialized runtime custody
     ordering status (:func:`assemble_stage3_human_and_custody_contracts`).
  7. In-memory payload assembly (:func:`build_stage3_bundle_payloads`), recursive safe
     directory preflight and bundle writer (:func:`write_stage3_bundle`), read-only
     verifier (:func:`verify_stage3_bundle`), and CLI (``--output-dir``, ``--check``).
- Every receipt, manifest, and summary preserves the common readiness fields:
  ``registration_status = "selected_decisions_recorded"``,
  ``held_out_enrolled = False``,
  ``frozen_result_free = False``,
  ``execution_authorized = False``,
  ``outcomes_included = False``,
  ``selected_identifier = None``;
  and the root bundle manifest (`bundle_manifest.json`) additionally preserves the
  root-manifest-only field ``development_frozen = False``.
- Loaded-generation contract and explicit interpreter boundary:
  - Supported cold-import contract: :mod:`build_phenix_stage3_bundle` requires a cold import
    in which none of the 13 declared ``STAGE3_MODULE_SPECS`` modules are preloaded in
    :data:`sys.modules`. Before importing any Stage 3 dependency, the module inspects
    :data:`sys.modules`, snapshots the canonical regular-file bytes of the builder script,
    all 13 declared Stage 3 modules, and all 4 retained policy/exclusion inputs, and verifies
    that its own top-level executing code object (``sys._getframe().f_code``) equals
    ``compile(captured_builder_bytes, actual_code.co_filename, "exec", flags=0, dont_inherit=True, optimize=sys.flags.optimize)``.
    It then loads the 13 declared ``STAGE3_MODULE_SPECS`` modules through a temporary
    declared-name-only source finder/loader (:class:`_Stage3DeclaredModuleSourceFinder` /
    :class:`_Stage3CapturedSourceLoader`) that compiles the already-captured raw source bytes
    with ``dont_inherit=True`` and ``optimize=sys.flags.optimize`` (bypassing ``.pyc`` bytecode
    cache reads and writes without deleting or modifying existing cache files) and removes the
    exact finder from :data:`sys.meta_path` in ``finally``. Immediately after import it
    verifies that on-disk bytes did not change during import, binds the exact loaded module
    objects, loaders, compiled code objects, resolved paths, ``__spec__.origin`` paths,
    generation token, and non-dunder module attribute identity snapshots privately, and
    rejects preloaded declared modules, builder-only or dependency-only partial reloads,
    module object/path/loader replacement, stale builder bytecode execution, and post-import
    on-disk source drift.
  - Explicit bootstrap limit: an internal self-check only executes in guard-bearing builder
    revisions; a pre-protocol historical ``.pyc`` cache that lacks the self-check cannot
    execute a check it does not contain. This first unpublished Stage 3 implementation covers
    guard-bearing builder generations; pre-protocol cached development versions are
    unassessed, and verified materialization uses direct-source CLI execution
    (``python scripts/build_phenix_stage3_bundle.py ...``).
  - Explicit unassessed interpreter limits: assumes standard CPython import machinery and no
    concurrent declared-module import or mutation during bootstrap; CPython does not provide
    an enclave against arbitrary in-process memory/ctypes/bytecode/frame monkeypatching or
    direct mutation of nested mutable containers inside an already-imported module when module
    attribute bindings and on-disk files remain unchanged.
"""

from __future__ import annotations

import argparse
import base64
import binascii
from collections.abc import Mapping, Sequence
import copy
from decimal import Decimal
from functools import lru_cache
import hashlib
import importlib.abc
import importlib.machinery
import importlib.util
import math
import os
from pathlib import Path
import re
import sys
from typing import Any

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

# ---------------------------------------------------------------------------
# 0. Cold-Import Generation Protocol, Source Pins, and Repository File Readers
# ---------------------------------------------------------------------------

BUILDER_RELPATH = "scripts/build_phenix_stage3_bundle.py"
EXECUTING_BUILDER_PATH = Path(__file__)

APPROVED_NOTE_RELPATH = "ref/research/phenix_step1_user_selections_2026-11-15.md"
APPROVED_NOTE_EXPECTED_SHA256 = (
    "14bbb0c9dc1883c2404f40193e135a4aaa974d8ab605fe95bb78d44c6a704a7b"
)
_BOOTSTRAP_COMMITTED_DEV_EXCLUSIONS_RELPATH = (
    "ref/research/data/phenix_stage2_2026-11-16/dev_exclusions.json"
)

STAGE3_MODULE_SPECS: tuple[tuple[str, str, str], ...] = (
    (
        "phenix_stage3_contracts",
        "scripts/phenix_stage3_contracts.py",
        "Shared Stage 3 strict type, JSON, digest, portable path, and result-free receipt helpers.",
    ),
    (
        "phenix_stage3_intake",
        "scripts/phenix_stage3_intake.py",
        "U01/U02/U03/U06/U09 candidate intake, MTZ observation/flag selector audit, and 48-target cohort quota validator.",
    ),
    (
        "phenix_stage3_dedup",
        "scripts/phenix_stage3_dedup.py",
        "U02 sequence and fold deduplication inventory, pair comparison planner, and MMseqs2/US-align lineage verifier.",
    ),
    (
        "phenix_stage3_rsleep",
        "scripts/phenix_stage3_rsleep.py",
        "U09 R_sleep reflection holdout planner, physical MTZ derivative transformer, byte-audit verifier, comparative schedule, and Custodian seal contract.",
    ),
    (
        "phenix_stage3_active_site",
        "scripts/phenix_stage3_active_site.py",
        "U07/U11 parent atom inventory, reviewed classification annotation, active-site selection, local geometry, and result-free registry contract.",
    ),
    (
        "phenix_stage3_evaluators",
        "scripts/phenix_stage3_evaluators.py",
        "U07/U08/U11 reciprocal-space, heavy-atom projection, dual-T05/covalent geometry, and T16 multimer interface/assembly evaluator contracts.",
    ),
    (
        "phenix_stage3_human_packets",
        "scripts/phenix_stage3_human_packets.py",
        "U09/U11/U13 human refiner qualification, 84-session private allocation, identity authority, and blinded executor/assessor session packet projections.",
    ),
    (
        "phenix_stage3_synthetic",
        "scripts/phenix_stage3_synthetic.py",
        "Deterministic 48-target synthetic Stage 3 source pool generator (12 targets per resolution tier, 20 holo/metalloprotein targets).",
    ),
    (
        "phenix_stage2_profiles",
        "scripts/phenix_stage2_profiles.py",
        "U01/U04 resolution tier boundaries and Stage 2 fixed/factorial profile specifications.",
    ),
    (
        "audit_1sar_retained_evidence",
        "scripts/audit_1sar_retained_evidence.py",
        "Independent binary MTZ header, crystallographic context, and observation reader.",
    ),
    (
        "checkmymetal_local",
        "scripts/checkmymetal_local.py",
        "U11 metal-site coordination geometry and inner-sphere cutoff definitions.",
    ),
    (
        "t03_reflection_retention",
        "scripts/t03_reflection_retention.py",
        "T03/U09 MTZ reflection-retention and supported-MTZ structure auditor.",
    ),
    (
        "t16_interface_quality",
        "scripts/t16_interface_quality.py",
        "T16/U07 multimer interface sequence-equivalence mapping and buried-surface-area helper.",
    ),
)

DEV_EXCLUSION_SOURCE_SPECS: tuple[tuple[str, str, str, str], ...] = (
    (
        "negative_control_round2_enrolled",
        "ref/research/data/negative_control_round2_enrolled.json",
        "02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da",
        "Committed 22-entry sub-angstrom Round-2 negative-control development exclusion source.",
    ),
    (
        "refinement_assessment_1sar_and_controls",
        "ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json",
        "db100e926bfcf6331c303087846c4d51117a4411c6afdf58877aada5dbf14245",
        "Committed 1SAR development case-study exclusion source with 6 retained subject artifacts.",
    ),
)


def _read_regular_file_bytes(path: Path, *, label: str) -> bytes:
    if path.is_symlink():
        raise ValueError(
            f"Required {label} must be a regular non-symlink file: {path}"
        )
    if not path.exists():
        raise ValueError(f"Missing required {label}: {path}")
    if not path.is_file():
        raise ValueError(
            f"Required {label} must be a regular non-symlink file: {path}"
        )
    return path.read_bytes()


def _validate_repo_root(repo_root: Path | str) -> Path:
    raw_root = Path(repo_root)
    if raw_root.is_symlink():
        raise ValueError(
            f"Repository root must be a regular non-symlink directory: {raw_root}"
        )
    if not raw_root.exists():
        raise ValueError(f"Repository root does not exist: {raw_root}")
    if not raw_root.is_dir():
        raise ValueError(
            f"Repository root must be a regular non-symlink directory: {raw_root}"
        )
    return raw_root


def _read_repo_regular_file_bytes(
    raw_repo_root: Path, relpath: str, *, label: str
) -> bytes:
    current = raw_repo_root
    parts = Path(relpath).parts
    if not parts:
        raise ValueError(f"Invalid empty relative path for {label}.")
    for part in parts[:-1]:
        current = current / part
        if current.is_symlink():
            raise ValueError(
                f"Required {label} traverses symlinked directory component: {current}"
            )
        if not current.exists() or not current.is_dir():
            raise ValueError(
                f"Missing or non-directory parent for {label}: {current}"
            )
    leaf = current / parts[-1]
    return _read_regular_file_bytes(leaf, label=label)


def _snapshot_module_non_dunder_attr_ids(mod_obj: Any) -> dict[str, int]:
    mod_dict = getattr(mod_obj, "__dict__", None)
    if not isinstance(mod_dict, Mapping):
        raise ValueError(f"Module {mod_obj!r} is missing a valid __dict__.")
    return {
        str(k): id(v)
        for k, v in mod_dict.items()
        if isinstance(k, str)
        and not k.startswith("__")
        and k != "_STAGE3_LOADED_GENERATION_TOKEN"
    }


if "_STAGE3_LOADED_GENERATION_TOKEN" in globals():
    _reload_err = (
        "Partial reload of build_phenix_stage3_bundle is not supported: "
        "Stage 3 requires a fresh cold import of build_phenix_stage3_bundle and all "
        "13 declared Stage 3 modules; restart/reimport is required to accept a changed implementation."
    )
    globals()["_STAGE3_GENERATION_POISON_ERROR"] = _reload_err
    raise ValueError(_reload_err)

_PRELOADED_DECLARED_STAGE3_MODULES: tuple[str, ...] = tuple(
    f"{mod_id} ({relpath})"
    for mod_id, relpath, _role in STAGE3_MODULE_SPECS
    if mod_id in sys.modules
)
if _PRELOADED_DECLARED_STAGE3_MODULES:
    _preload_err = (
        "Cannot establish coherent Stage 3 loaded-implementation baseline: "
        "declared Stage 3 modules were already preloaded in sys.modules before "
        f"build_phenix_stage3_bundle cold import [{', '.join(_PRELOADED_DECLARED_STAGE3_MODULES)}]; "
        "unverified preloaded or partially reloaded module generations are rejected — "
        "restart/reimport from a clean cold Stage 3 module state is required."
    )
    globals()["_STAGE3_GENERATION_POISON_ERROR"] = _preload_err
    raise ValueError(_preload_err)

_BOOTSTRAP_REPO_ROOT = _validate_repo_root(_SCRIPTS_DIR.parent)
_PRE_IMPORT_BUILDER_BYTES = _read_regular_file_bytes(
    EXECUTING_BUILDER_PATH, label="executing builder script"
)
if (
    EXECUTING_BUILDER_PATH.resolve()
    != (_BOOTSTRAP_REPO_ROOT / BUILDER_RELPATH).resolve()
):
    raise ValueError(
        f"Executing builder script path ({EXECUTING_BUILDER_PATH.resolve()}) "
        f"does not match canonical repository builder path ({(_BOOTSTRAP_REPO_ROOT / BUILDER_RELPATH).resolve()})."
    )
if (
    _read_repo_regular_file_bytes(
        _BOOTSTRAP_REPO_ROOT, BUILDER_RELPATH, label="canonical builder script"
    )
    != _PRE_IMPORT_BUILDER_BYTES
):
    raise ValueError(
        "Canonical repository builder script bytes differ from executing builder script bytes before import."
    )

_EXECUTING_BUILDER_CODE_OBJECT = sys._getframe().f_code
try:
    _EXPECTED_BUILDER_CODE_OBJECT = compile(
        _PRE_IMPORT_BUILDER_BYTES,
        _EXECUTING_BUILDER_CODE_OBJECT.co_filename,
        "exec",
        flags=0,
        dont_inherit=True,
        optimize=sys.flags.optimize,
    )
except Exception as _compile_exc:
    _compile_err = (
        f"Failed to compile on-disk builder script ({EXECUTING_BUILDER_PATH}) "
        f"for cold-import bytecode verification: {_compile_exc}"
    )
    globals()["_STAGE3_GENERATION_POISON_ERROR"] = _compile_err
    raise ValueError(_compile_err) from _compile_exc

if _EXECUTING_BUILDER_CODE_OBJECT != _EXPECTED_BUILDER_CODE_OBJECT:
    _bytecode_err = (
        f"Executing build_phenix_stage3_bundle top-level code object from "
        f"{_EXECUTING_BUILDER_CODE_OBJECT.co_filename!r} does not match compiled "
        f"on-disk builder source bytes ({EXECUTING_BUILDER_PATH}, SHA-256 "
        f"{hashlib.sha256(_PRE_IMPORT_BUILDER_BYTES).hexdigest()}); stale bytecode "
        f"cache execution is rejected — restart/reimport from current source is required."
    )
    globals()["_STAGE3_GENERATION_POISON_ERROR"] = _bytecode_err
    raise ValueError(_bytecode_err)

_STAGE3_RELPATH_BY_MODULE_ID: dict[str, str] = {
    mod_id: relpath for mod_id, relpath, _role in STAGE3_MODULE_SPECS
}
_PRE_IMPORT_STAGE3_MODULE_BYTES: dict[str, bytes] = {
    mod_id: _read_repo_regular_file_bytes(
        _BOOTSTRAP_REPO_ROOT, relpath, label=f"Stage 3 module {mod_id}"
    )
    for mod_id, relpath, _role in STAGE3_MODULE_SPECS
}
_PRE_IMPORT_RETAINED_INPUT_BYTES: dict[str, bytes] = {
    APPROVED_NOTE_RELPATH: _read_repo_regular_file_bytes(
        _BOOTSTRAP_REPO_ROOT,
        APPROVED_NOTE_RELPATH,
        label="approved Step 1 policy note",
    ),
    _BOOTSTRAP_COMMITTED_DEV_EXCLUSIONS_RELPATH: _read_repo_regular_file_bytes(
        _BOOTSTRAP_REPO_ROOT,
        _BOOTSTRAP_COMMITTED_DEV_EXCLUSIONS_RELPATH,
        label="Stage 2 committed dev_exclusions.json",
    ),
    **{
        relpath: _read_repo_regular_file_bytes(
            _BOOTSTRAP_REPO_ROOT,
            relpath,
            label=f"development exclusion source {src_id}",
        )
        for src_id, relpath, _expected_sha, _role in DEV_EXCLUSION_SOURCE_SPECS
    },
}


class _Stage3CapturedSourceLoader(importlib.machinery.SourceFileLoader):
    """Source-only loader compiling already-captured raw bytes without reading or writing .pyc caches."""

    def __init__(
        self,
        fullname: str,
        path: str,
        *,
        captured_source_bytes: bytes,
    ) -> None:
        super().__init__(fullname, path)
        self._captured_source_bytes = captured_source_bytes
        self.compiled_code_object: Any = None

    def get_data(self, path: str | bytes) -> bytes:
        if Path(os.fsdecode(path)).resolve() != Path(self.path).resolve():
            raise ValueError(
                f"Stage 3 captured-source loader path mismatch for {self.name!r}: "
                f"requested {path!r} != canonical {self.path!r}."
            )
        return self._captured_source_bytes

    def get_code(self, fullname: str) -> Any:
        if fullname != self.name:
            raise ImportError(
                f"Stage 3 captured-source loader for {self.name!r} cannot load {fullname!r}."
            )
        code_obj = compile(
            self._captured_source_bytes,
            self.path,
            "exec",
            flags=0,
            dont_inherit=True,
            optimize=sys.flags.optimize,
        )
        self.compiled_code_object = code_obj
        return code_obj


class _Stage3DeclaredModuleSourceFinder(importlib.abc.MetaPathFinder):
    """Temporary meta_path finder restricted strictly to the 13 declared Stage 3 modules."""

    def __init__(
        self,
        *,
        canonical_repo_root: Path,
        relpath_by_mod_id: Mapping[str, str],
        captured_bytes_by_mod_id: Mapping[str, bytes],
    ) -> None:
        self._canonical_repo_root = canonical_repo_root
        self._relpath_by_mod_id = dict(relpath_by_mod_id)
        self._captured_bytes_by_mod_id = dict(captured_bytes_by_mod_id)
        self.loaders_by_mod_id: dict[str, _Stage3CapturedSourceLoader] = {}

    def find_spec(
        self,
        fullname: str,
        path: Sequence[str] | None = None,
        target: Any = None,
    ) -> importlib.machinery.ModuleSpec | None:
        relpath = self._relpath_by_mod_id.get(fullname)
        if relpath is None:
            return None
        canonical_path = (self._canonical_repo_root / relpath).resolve()
        loader = _Stage3CapturedSourceLoader(
            fullname,
            str(canonical_path),
            captured_source_bytes=self._captured_bytes_by_mod_id[fullname],
        )
        self.loaders_by_mod_id[fullname] = loader
        spec = importlib.util.spec_from_file_location(
            fullname,
            str(canonical_path),
            loader=loader,
        )
        if spec is None:
            raise ImportError(
                f"Failed to construct ModuleSpec for declared Stage 3 module {fullname!r} at {canonical_path}."
            )
        return spec


_stage3_source_finder = _Stage3DeclaredModuleSourceFinder(
    canonical_repo_root=_BOOTSTRAP_REPO_ROOT,
    relpath_by_mod_id=_STAGE3_RELPATH_BY_MODULE_ID,
    captured_bytes_by_mod_id=_PRE_IMPORT_STAGE3_MODULE_BYTES,
)
sys.meta_path.insert(0, _stage3_source_finder)
try:
    from phenix_stage3_active_site import (  # noqa: E402
        ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
        ACTIVE_SITE_TARGET_METADATA_SCHEMA,
        ANOMALOUS_STATUS_UNAVAILABLE,
        INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
        PDB_RECORD_CATEGORY_ATOM,
        PDB_RECORD_CATEGORY_WATER_HETATM,
        U11_FIXED_SELECTION_PARAMETERS,
        classify_parent_atom_inventory,
        derive_active_site_local_geometry,
        derive_active_site_result_free_registry,
        derive_parent_atom_inventory_from_pdb_bytes,
        validate_active_site_selection_contract,
        validate_active_site_target_metadata_contract,
        verify_active_site_result_free_registry_record,
    )
    from phenix_stage3_contracts import (  # noqa: E402
        COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
        COMMITTED_DEV_EXCLUSIONS_RELPATH,
        REGISTRATION_STATUS,
        REPO_ROOT,
        assert_no_forged_status_claims,
        canonical_json_bytes,
        canonical_json_sha256,
        parse_strict_json_bytes,
        sha256_bytes,
        stamp_result_free_receipt,
        validate_non_empty_str,
        validate_portable_relpath,
        validate_sha256,
        validate_strict_bool,
        validate_strict_int,
    )
    from phenix_stage3_dedup import (  # noqa: E402
        DEDUP_INVENTORY_INPUT_SCHEMA,
        DEDUP_LINEAGE_EVIDENCE_SCHEMA,
        MAX_MMSEQS2_INVOCATIONS,
        MAX_MMSEQS2_TSV_RAW_BYTES,
        MAX_USALIGN_RAW_OUTPUT_BYTES,
        MIN_SEQUENCE_CHAIN_LENGTH,
        MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
        MMSEQS2_REQUIRED_FORMAT_OUTPUT_SPEC,
        MMSEQS2_REQUIRED_VALUE_SCALE,
        MMSEQS2_TSV_FORMAT_CONTRACT,
        USALIGN_COMPARISON_EVIDENCE_SCHEMA,
        USALIGN_RAW_OUTPUT_CONTRACT,
        bind_dedup_inventory,
        evaluate_dedup_lineage,
        evaluate_mmseqs2_sequence_screen,
        evaluate_usalign_structural_comparison,
        plan_dedup_comparisons,
        verify_dedup_comparison_plan,
        verify_dedup_lineage_receipt,
    )
    from phenix_stage3_evaluators import (  # noqa: E402
        BIN_DOMAIN_LAYOUT_STATUS_UNASSESSED,
        BIN_DOMAIN_POLICY_STATUS_UNSELECTED,
        COVALENT_CHANNEL_GEMMI_CLIBD_MON,
        COVALENT_CHANNEL_PHENIX_CDL,
        FLIP_CONFLICT_CRITERION_ID,
        FLIP_CONFLICT_EVIDENCE_STATE,
        FLIP_CONFLICT_GRADEABLE,
        FLIP_CONFLICT_POLICY_STATE,
        FLIP_CONFLICT_SHORT_ID,
        PROBE_PINNED_VERSION,
        PROBE_TOOL_NAME,
        RECIPROCAL_SPACE_EVALUATORS_VERIFY_RECEIPT_SCHEMA,
        REDUCE_PINNED_FLAGS,
        REDUCE_PINNED_VERSION,
        REDUCE_TOOL_NAME,
        RESTRAINT_LIBRARY_CDL,
        RESTRAINT_LIBRARY_CLIBD_MON,
        T05_BRANCH_AS_OUTPUT_COORDINATES,
        T05_BRANCH_STANDARDIZED_REDUCE_PROBE,
        T16_IDENTITY_SYMMETRY_OPERATOR,
        T16_INTERFACE_SELECTION_SCOPE_PROTEIN_ONLY,
        build_heavy_atom_population_projection,
        build_reciprocal_space_evaluator_contract,
        build_t05_and_covalent_geometry_evaluator_contract,
        build_t16_bsa_pisa_population_and_arithmetic_contract,
        build_t16_independent_headline_selection_source_record,
        build_t16_interface_and_assembly_evaluator_contract,
        build_t16_symmetric_mapping_and_headline_contract,
        compute_t16_expected_sequence_equivalent_mappings,
        derive_t16_chain_sequence_inventory,
        verify_heavy_atom_population_projection_record,
        verify_reciprocal_space_evaluator_contract,
        verify_t05_and_covalent_geometry_evaluator_contract,
        verify_t16_bsa_pisa_population_and_arithmetic_contract,
        verify_t16_chain_sequence_inventory_record,
        verify_t16_independent_headline_selection_source_record,
        verify_t16_interface_and_assembly_evaluator_contract,
        verify_t16_symmetric_mapping_and_headline_contract,
    )
    from phenix_stage3_human_packets import (  # noqa: E402
        HUMAN_ALLOCATION_CONTRACT_SCHEMA,
        HUMAN_ASCENDING_SOURCE_LIST_CHRONOLOGY_CONVENTION,
        HUMAN_ASSESSOR_PACKET_SCHEMA,
        HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS,
        HUMAN_EXECUTOR_PACKET_SCHEMA,
        HUMAN_PANEL_REFINER_COUNT,
        HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA,
        HUMAN_PRIVATE_SESSION_PACKET_AUDIT_SCHEMA,
        HUMAN_REFINER_SOURCE_ATTESTATION_SCHEMA,
        build_human_refiner_qualification_attestation,
        build_human_session_packet_projections,
        build_human_target_frozen_input_tuple,
        build_private_human_allocation_and_schedule_contract,
        validate_and_derive_human_identity_authority,
        verify_human_session_packet_projections,
        verify_private_human_allocation_and_schedule_contract,
    )
    from phenix_stage3_intake import (  # noqa: E402
        ONESAR_ACCESSION,
        TIER_IDS,
        TOTAL_EXCLUDED_ACCESSIONS,
        audit_candidate,
        load_development_exclusions,
        validate_cohort_quotas,
    )
    from phenix_stage3_rsleep import (  # noqa: E402
        _normalize_and_validate_allowed_restraints,
        audit_rsleep_mtz_derivative,
        build_rsleep_custodian_seal,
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
        SYNTHETIC_POOL_HOLO_TARGETS_PER_TIER,
        SYNTHETIC_POOL_TARGET_COUNT,
        SYNTHETIC_POOL_TARGETS_PER_TIER,
        SYNTHETIC_POOL_TOTAL_HOLO_TARGETS,
        SYNTHETIC_SOURCE_POOL_SCHEMA,
        SYNTHETIC_TARGET_SOURCE_TUPLE_SCHEMA,
        _cached_synthetic_stage3_source_pool,
        _cached_synthetic_target_source_tuple,
        build_synthetic_stage3_source_pool,
        extract_intake_cohort_candidates,
        extract_serialized_mtz_resolution_summary,
        pdb_atom_card,
        pdb_ter_card,
    )
except BaseException as _import_exc:
    globals()["_STAGE3_GENERATION_POISON_ERROR"] = (
        f"Controlled cold import of declared Stage 3 modules failed: {_import_exc}"
    )
    raise
finally:
    while _stage3_source_finder in sys.meta_path:
        sys.meta_path.remove(_stage3_source_finder)

STAGE3_INTAKE_ASSEMBLY_SCHEMA = "phenix_stage3_intake_and_quota_assembly_v1"
STAGE3_DEDUP_ASSEMBLY_SCHEMA = "phenix_stage3_dedup_contracts_assembly_v1"
PACKAGED_RAW_BYTES_CARRIER_SCHEMA = (
    "phenix_stage3_packaged_raw_bytes_carrier_v1"
)
PACKAGED_MMSEQS2_EVIDENCE_BUNDLE_SCHEMA = (
    "phenix_stage3_packaged_mmseqs2_evidence_bundle_v1"
)
PACKAGED_BOUNDED_USALIGN_EVIDENCES_SCHEMA = (
    "phenix_stage3_packaged_bounded_usalign_evidences_v1"
)
STAGE3_RSLEEP_ASSEMBLY_SCHEMA = "phenix_stage3_rsleep_contracts_assembly_v1"
STAGE3_ACTIVE_SITE_ASSEMBLY_SCHEMA = (
    "phenix_stage3_active_site_contracts_assembly_v1"
)
STAGE3_HOLO_COVERAGE_LEDGER_SCHEMA = (
    "phenix_stage3_active_site_holo_coverage_ledger_v1"
)
STAGE3_EVALUATORS_ASSEMBLY_SCHEMA = (
    "phenix_stage3_evaluator_contracts_assembly_v1"
)
RETAINED_EVALUATOR_SOURCES_INDEX_SCHEMA = (
    "phenix_stage3_retained_evaluator_sources_v1"
)
RETAINED_EVALUATOR_SOURCES_RELPATH = (
    "private/evaluators/retained_evaluator_sources.json"
)
STAGE3_HUMAN_AND_CUSTODY_ASSEMBLY_SCHEMA = (
    "phenix_stage3_human_and_custody_contracts_assembly_v1"
)
STAGE3_HUMAN_SESSION_COVERAGE_LEDGER_SCHEMA = (
    "phenix_stage3_human_session_coverage_ledger_v1"
)
STAGE3_RUNTIME_CUSTODY_UNMATERIALIZED_STATUS_SCHEMA = (
    "phenix_stage3_runtime_custody_unmaterialized_status_v1"
)
STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA = (
    "phenix_stage3_source_contract_assemblies_v1"
)
STAGE3_BUNDLE_MANIFEST_SCHEMA_ID = (
    "protstruct_review.phenix_stage3_bundle_manifest.v1"
)
STAGE3_BUNDLE_STATUS = (
    "prospective_synthetic_stage3_intake_and_custody_not_enrolled_or_frozen"
)

DEFAULT_OUTPUT_RELPATH = "ref/research/data/phenix_stage3_2026-11-17"
BUNDLE_MANIFEST_FILENAME = "bundle_manifest.json"
DEVELOPMENT_FROZEN = False
HELD_OUT_ENROLLED = False
FROZEN_RESULT_FREE = False
EXECUTION_AUTHORIZED = False
OUTCOMES_INCLUDED = False
PASS_CRITERION_BINDINGS_MODIFIED = False
SELECTED_IDENTIFIER = None

HUMAN_ALLOCATION_CONTRACT_ID = "stage3_synthetic_human_allocation_v1"
HUMAN_SCHEDULE_ID_PREFIX = "sched_stage3"
SYNTHETIC_CUSTODIAN_ID = "custodian_stage3_synthetic_v1"
SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES = b"protstruct_stage3_synth_hmac_v01"
SYNTHETIC_REFINER_IDS: tuple[str, str, str] = ("R01", "R02", "R03")
OVERLAP_TARGET_IDS_48_COHORT: tuple[str, ...] = (
    "T001",
    "T005",
    "T009",
    "T013",
    "T017",
    "T021",
    "T025",
    "T029",
    "T033",
    "T037",
    "T041",
    "T045",
)
REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS: tuple[str, ...] = (
    "S001",
    "S002",
    "S006",
    "S049",
    "S073",
)
REPRESENTATIVE_PRIVATE_ARTIFACT_TARGET_IDS: tuple[str, ...] = (
    "T001",
    "T002",
    "T006",
    "T013",
)

BOUNDED_DEDUP_EXAMPLE_CANDIDATE_TARGET_IDS: tuple[str, str] = ("T003", "T015")
REPRESENTATIVE_RECIPROCAL_EVALUATOR_TARGET_IDS: tuple[str, ...] = (
    "T001",
    "T002",
    "T013",
    "T025",
    "T037",
)
REPRESENTATIVE_HEAVY_ATOM_EVALUATOR_TARGET_IDS: tuple[str, ...] = (
    "T001",
    "T013",
    "T025",
    "T037",
)
REPRESENTATIVE_T05_COVALENT_EVALUATOR_TARGET_IDS: tuple[str, ...] = (
    "T001",
    "T013",
    "T025",
    "T037",
)
HOMODIMER_T16_EXAMPLE_TARGET_ID = "T002_HOMODIMER"

_DEV_EXCLUSIONS_PATH = REPO_ROOT / COMMITTED_DEV_EXCLUSIONS_RELPATH
_SYNTHETIC_DEV_BASE_SEQ_25 = "ACDEFGHIKLMNPQRSTVWYACDEF"


def _sha256_ascii(text: str) -> str:
    return hashlib.sha256(text.encode("ascii")).hexdigest()


if _stage3_source_finder in sys.meta_path:
    raise ValueError(
        "Temporary Stage 3 source finder remained in sys.meta_path after controlled import block."
    )
if REPO_ROOT.resolve() != _BOOTSTRAP_REPO_ROOT.resolve():
    raise ValueError(
        f"Stage 3 contracts REPO_ROOT ({REPO_ROOT.resolve()}) disagrees with "
        f"builder bootstrap repository root ({_BOOTSTRAP_REPO_ROOT.resolve()})."
    )
if COMMITTED_DEV_EXCLUSIONS_RELPATH != _BOOTSTRAP_COMMITTED_DEV_EXCLUSIONS_RELPATH:
    raise ValueError(
        f"COMMITTED_DEV_EXCLUSIONS_RELPATH ({COMMITTED_DEV_EXCLUSIONS_RELPATH!r}) "
        f"disagrees with bootstrap path ({_BOOTSTRAP_COMMITTED_DEV_EXCLUSIONS_RELPATH!r})."
    )

_STAGE3_LOADED_GENERATION_TOKEN: object = object()
_STAGE3_GENERATION_POISON_ERROR: str | None = None
_BOUND_BUILDER_MODULE_OBJECT: Any = sys.modules.get(__name__)
if _BOUND_BUILDER_MODULE_OBJECT is None:
    raise ValueError(
        f"Builder module {__name__!r} is missing from sys.modules during cold import."
    )
_BOUND_BUILDER_RESOLVED_PATH: Path = EXECUTING_BUILDER_PATH.resolve()
_BOUND_BUILDER_CODE_OBJECT: Any = _EXECUTING_BUILDER_CODE_OBJECT
if (
    _read_regular_file_bytes(
        EXECUTING_BUILDER_PATH, label="executing builder script"
    )
    != _PRE_IMPORT_BUILDER_BYTES
):
    raise ValueError(
        "Builder script bytes changed on disk while Stage 3 dependencies were being imported."
    )

_BOUND_STAGE3_MODULE_OBJECTS: dict[str, Any] = {}
_BOUND_STAGE3_MODULE_LOADERS: dict[str, _Stage3CapturedSourceLoader] = {}
_BOUND_STAGE3_MODULE_CODE_OBJECTS: dict[str, Any] = {}
_BOUND_STAGE3_MODULE_RESOLVED_PATHS: dict[str, Path] = {}
_BOUND_STAGE3_MODULE_ATTR_SNAPSHOTS: dict[str, dict[str, int]] = {}

for _mod_id, _relpath, _role in STAGE3_MODULE_SPECS:
    _loaded_mod = sys.modules.get(_mod_id)
    if _loaded_mod is None:
        raise ValueError(
            f"Required Stage 3 module {_mod_id!r} ({_relpath}) was not loaded during cold import."
        )
    if hasattr(_loaded_mod, "_STAGE3_LOADED_GENERATION_TOKEN"):
        raise ValueError(
            f"Stage 3 module {_mod_id!r} ({_relpath}) already carries a generation token from an earlier import."
        )
    _expected_loader = _stage3_source_finder.loaders_by_mod_id.get(_mod_id)
    if _expected_loader is None:
        raise ValueError(
            f"Stage 3 module {_mod_id!r} ({_relpath}) was not loaded through _Stage3DeclaredModuleSourceFinder."
        )
    if getattr(_loaded_mod, "__loader__", None) is not _expected_loader:
        raise ValueError(
            f"Stage 3 module {_mod_id!r} ({_relpath}) __loader__ does not match captured-source loader."
        )
    _loaded_file = getattr(_loaded_mod, "__file__", None)
    if not isinstance(_loaded_file, str) or not _loaded_file.strip():
        raise ValueError(
            f"Loaded Stage 3 module {_mod_id!r} is missing a valid __file__ path."
        )
    _imported_path = Path(_loaded_file)
    _expected_mod_path = (REPO_ROOT / _relpath).resolve()
    if _imported_path.resolve() != _expected_mod_path:
        raise ValueError(
            f"Loaded Stage 3 module {_mod_id} imported path ({_imported_path.resolve()}) "
            f"does not match canonical declared source path ({_expected_mod_path})."
        )
    _mod_spec = getattr(_loaded_mod, "__spec__", None)
    if _mod_spec is None or getattr(_mod_spec, "loader", None) is not _expected_loader:
        raise ValueError(
            f"Loaded Stage 3 module {_mod_id!r} __spec__.loader does not match captured-source loader."
        )
    _spec_origin = getattr(_mod_spec, "origin", None)
    if isinstance(_spec_origin, str) and _spec_origin.strip():
        if Path(_spec_origin).resolve() != _expected_mod_path:
            raise ValueError(
                f"Loaded Stage 3 module {_mod_id} __spec__.origin ({Path(_spec_origin).resolve()}) "
                f"does not match canonical declared source path ({_expected_mod_path})."
            )
    _expected_mod_code = compile(
        _PRE_IMPORT_STAGE3_MODULE_BYTES[_mod_id],
        str(_expected_mod_path),
        "exec",
        flags=0,
        dont_inherit=True,
        optimize=sys.flags.optimize,
    )
    if (
        _expected_loader.compiled_code_object is None
        or _expected_loader.compiled_code_object != _expected_mod_code
    ):
        raise ValueError(
            f"Loaded Stage 3 module {_mod_id!r} ({_relpath}) compiled code object does not match captured source bytes."
        )
    _post_import_mod_bytes = _read_regular_file_bytes(
        _imported_path, label=f"imported Stage 3 module {_mod_id}"
    )
    _canonical_post_bytes = _read_repo_regular_file_bytes(
        REPO_ROOT, _relpath, label=f"canonical Stage 3 module {_mod_id}"
    )
    if (
        _post_import_mod_bytes != _PRE_IMPORT_STAGE3_MODULE_BYTES[_mod_id]
        or _canonical_post_bytes != _PRE_IMPORT_STAGE3_MODULE_BYTES[_mod_id]
    ):
        raise ValueError(
            f"Stage 3 module {_mod_id} ({_relpath}) bytes changed on disk during cold import."
        )
    setattr(
        _loaded_mod,
        "_STAGE3_LOADED_GENERATION_TOKEN",
        _STAGE3_LOADED_GENERATION_TOKEN,
    )
    _BOUND_STAGE3_MODULE_OBJECTS[_mod_id] = _loaded_mod
    _BOUND_STAGE3_MODULE_LOADERS[_mod_id] = _expected_loader
    _BOUND_STAGE3_MODULE_CODE_OBJECTS[_mod_id] = (
        _expected_loader.compiled_code_object
    )
    _BOUND_STAGE3_MODULE_RESOLVED_PATHS[_mod_id] = _expected_mod_path
    _BOUND_STAGE3_MODULE_ATTR_SNAPSHOTS[_mod_id] = (
        _snapshot_module_non_dunder_attr_ids(_loaded_mod)
    )

for _ret_relpath, _pre_ret_bytes in _PRE_IMPORT_RETAINED_INPUT_BYTES.items():
    _post_ret_bytes = _read_repo_regular_file_bytes(
        REPO_ROOT,
        _ret_relpath,
        label=f"retained Stage 3 input {_ret_relpath}",
    )
    if _post_ret_bytes != _pre_ret_bytes:
        raise ValueError(
            f"Retained Stage 3 input {_ret_relpath} bytes changed on disk during cold import."
        )


def _collect_current_disk_stage3_source_pins(
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Read and validate current on-disk source pins and verify the coherent cold-imported module generation."""
    if _STAGE3_GENERATION_POISON_ERROR is not None:
        raise ValueError(_STAGE3_GENERATION_POISON_ERROR)
    if _stage3_source_finder in sys.meta_path:
        raise ValueError(
            "Temporary Stage 3 source finder remained in sys.meta_path after cold import."
        )
    if (
        _BOUND_BUILDER_MODULE_OBJECT is None
        or sys.modules.get(__name__) is not _BOUND_BUILDER_MODULE_OBJECT
    ):
        raise ValueError(
            "Loaded Stage 3 builder module in sys.modules was replaced or unloaded after cold import; "
            "restart/reimport is required to accept a changed implementation."
        )

    raw_repo_root = _validate_repo_root(repo_root)
    canonical_repo_root = _validate_repo_root(REPO_ROOT)

    executing_builder_bytes = _read_regular_file_bytes(
        EXECUTING_BUILDER_PATH, label="executing builder script"
    )
    canonical_builder_path = canonical_repo_root / BUILDER_RELPATH
    canonical_builder_bytes = _read_repo_regular_file_bytes(
        canonical_repo_root,
        BUILDER_RELPATH,
        label="canonical builder script",
    )
    if (
        EXECUTING_BUILDER_PATH.resolve() != canonical_builder_path.resolve()
        or EXECUTING_BUILDER_PATH.resolve() != _BOUND_BUILDER_RESOLVED_PATH
    ):
        raise ValueError(
            f"Executing builder script path ({EXECUTING_BUILDER_PATH.resolve()}) "
            f"does not match canonical repository builder path ({canonical_builder_path.resolve()})."
        )
    builder_bytes = _read_repo_regular_file_bytes(
        raw_repo_root, BUILDER_RELPATH, label="builder script"
    )
    if (
        builder_bytes != executing_builder_bytes
        or builder_bytes != canonical_builder_bytes
    ):
        raise ValueError(
            f"Alternate repo_root builder script ({raw_repo_root / BUILDER_RELPATH}) bytes "
            f"(SHA-256 {sha256_bytes(builder_bytes)}) differ from actual executing builder "
            f"script ({EXECUTING_BUILDER_PATH}, SHA-256 {sha256_bytes(executing_builder_bytes)})."
        )
    builder_pin = {
        "relative_path": BUILDER_RELPATH,
        "sha256": sha256_bytes(executing_builder_bytes),
        "size_bytes": len(executing_builder_bytes),
        "role": (
            "Deterministic Stage 3 source-contract assemblies and result-free bundle builder/verifier."
        ),
    }

    module_pins: dict[str, dict[str, Any]] = {}
    for mod_id, relpath, role in STAGE3_MODULE_SPECS:
        raw = _read_repo_regular_file_bytes(
            raw_repo_root, relpath, label=f"Stage 3 module {mod_id}"
        )
        canonical_mod_bytes = _read_repo_regular_file_bytes(
            canonical_repo_root,
            relpath,
            label=f"canonical Stage 3 module {mod_id}",
        )
        if raw != canonical_mod_bytes:
            raise ValueError(
                f"Alternate repo_root Stage 3 module {mod_id} ({raw_repo_root / relpath}) bytes "
                f"(SHA-256 {sha256_bytes(raw)}) differ from executing repository module "
                f"({canonical_repo_root / relpath}, SHA-256 {sha256_bytes(canonical_mod_bytes)})."
            )
        loaded_mod = sys.modules.get(mod_id)
        if loaded_mod is None:
            raise ValueError(
                f"Required Stage 3 module {mod_id!r} ({relpath}) is not loaded in sys.modules."
            )
        if loaded_mod is not _BOUND_STAGE3_MODULE_OBJECTS.get(mod_id):
            raise ValueError(
                f"Loaded Stage 3 module {mod_id!r} ({relpath}) object in sys.modules was replaced "
                f"after cold import; restart/reimport is required to accept a changed implementation."
            )
        loaded_file = getattr(loaded_mod, "__file__", None)
        if not isinstance(loaded_file, str) or not loaded_file.strip():
            raise ValueError(
                f"Loaded Stage 3 module {mod_id!r} is missing a valid __file__ path."
            )
        imported_path = Path(loaded_file)
        imported_bytes = _read_regular_file_bytes(
            imported_path, label=f"imported Stage 3 module {mod_id}"
        )
        expected_canonical_mod_path = (canonical_repo_root / relpath).resolve()
        if (
            imported_path.resolve() != expected_canonical_mod_path
            or expected_canonical_mod_path
            != _BOUND_STAGE3_MODULE_RESOLVED_PATHS.get(mod_id)
        ):
            raise ValueError(
                f"Loaded Stage 3 module {mod_id} imported path ({imported_path.resolve()}) "
                f"does not match canonical declared source path ({expected_canonical_mod_path})."
            )
        mod_spec = getattr(loaded_mod, "__spec__", None)
        spec_origin = (
            getattr(mod_spec, "origin", None) if mod_spec is not None else None
        )
        if isinstance(spec_origin, str) and spec_origin.strip():
            if Path(spec_origin).resolve() != expected_canonical_mod_path:
                raise ValueError(
                    f"Loaded Stage 3 module {mod_id} __spec__.origin ({Path(spec_origin).resolve()}) "
                    f"does not match canonical declared source path ({expected_canonical_mod_path})."
                )
        expected_loader = _BOUND_STAGE3_MODULE_LOADERS.get(mod_id)
        if (
            expected_loader is None
            or getattr(loaded_mod, "__loader__", None) is not expected_loader
            or mod_spec is None
            or getattr(mod_spec, "loader", None) is not expected_loader
        ):
            raise ValueError(
                f"Loaded Stage 3 module {mod_id!r} ({relpath}) loader binding drifted from cold-import generation; "
                f"restart/reimport is required to accept a changed implementation."
            )
        if (
            getattr(loaded_mod, "_STAGE3_LOADED_GENERATION_TOKEN", None)
            is not _STAGE3_LOADED_GENERATION_TOKEN
            or _snapshot_module_non_dunder_attr_ids(loaded_mod)
            != _BOUND_STAGE3_MODULE_ATTR_SNAPSHOTS.get(mod_id)
        ):
            raise ValueError(
                f"Loaded Stage 3 module {mod_id!r} ({relpath}) namespace or generation bindings "
                f"drifted from cold-import generation (partial reload or in-process rebinding detected); "
                f"restart/reimport is required to accept a changed implementation."
            )
        if raw != imported_bytes:
            raise ValueError(
                f"Stage 3 module {mod_id} ({raw_repo_root / relpath}) bytes "
                f"(SHA-256 {sha256_bytes(raw)}) differ from actual imported module "
                f"({imported_path}, SHA-256 {sha256_bytes(imported_bytes)})."
            )
        module_pins[mod_id] = {
            "relative_path": relpath,
            "sha256": sha256_bytes(raw),
            "size_bytes": len(raw),
            "role": role,
        }

    note_bytes = _read_repo_regular_file_bytes(
        raw_repo_root,
        APPROVED_NOTE_RELPATH,
        label="approved Step 1 policy note",
    )
    canonical_note_bytes = _read_repo_regular_file_bytes(
        canonical_repo_root,
        APPROVED_NOTE_RELPATH,
        label="canonical approved Step 1 policy note",
    )
    if note_bytes != canonical_note_bytes:
        raise ValueError(
            f"Alternate repo_root approved policy note ({raw_repo_root / APPROVED_NOTE_RELPATH}) bytes "
            f"differ from canonical repository policy note ({canonical_repo_root / APPROVED_NOTE_RELPATH})."
        )
    note_sha = sha256_bytes(note_bytes)
    if note_sha != APPROVED_NOTE_EXPECTED_SHA256:
        raise ValueError(
            f"Approved policy note {APPROVED_NOTE_RELPATH} SHA-256 mismatch: "
            f"expected {APPROVED_NOTE_EXPECTED_SHA256}, got {note_sha}."
        )
    approved_note_pin = {
        "relative_path": APPROVED_NOTE_RELPATH,
        "sha256": note_sha,
        "size_bytes": len(note_bytes),
        "registration_status": REGISTRATION_STATUS,
        "role": "Approved Step 1 PHENIX scientific policy selections (U01-U14).",
    }

    dev_excl_bytes = _read_repo_regular_file_bytes(
        raw_repo_root,
        COMMITTED_DEV_EXCLUSIONS_RELPATH,
        label="Stage 2 committed dev_exclusions.json",
    )
    canonical_dev_excl_bytes = _read_repo_regular_file_bytes(
        canonical_repo_root,
        COMMITTED_DEV_EXCLUSIONS_RELPATH,
        label="canonical Stage 2 committed dev_exclusions.json",
    )
    if dev_excl_bytes != canonical_dev_excl_bytes:
        raise ValueError(
            f"Alternate repo_root {COMMITTED_DEV_EXCLUSIONS_RELPATH} bytes "
            f"differ from canonical repository {COMMITTED_DEV_EXCLUSIONS_RELPATH}."
        )
    dev_excl_receipt = load_development_exclusions(dev_excl_bytes)
    if (
        dev_excl_receipt["manifest_sha256"]
        != COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256
    ):
        raise ValueError(
            f"Committed {COMMITTED_DEV_EXCLUSIONS_RELPATH} manifest_sha256 mismatch: "
            f"expected {COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256}, "
            f"got {dev_excl_receipt['manifest_sha256']}."
        )
    dev_exclusions_manifest_pin = {
        "relative_path": COMMITTED_DEV_EXCLUSIONS_RELPATH,
        "sha256": sha256_bytes(dev_excl_bytes),
        "manifest_sha256": dev_excl_receipt["manifest_sha256"],
        "size_bytes": len(dev_excl_bytes),
        "role": (
            "Committed 23-accession Stage 2 development exclusion manifest (22 Round-2 negative controls + 1SAR)."
        ),
    }

    dev_source_pins: dict[str, dict[str, Any]] = {}
    for src_id, relpath, expected_sha, role in DEV_EXCLUSION_SOURCE_SPECS:
        raw = _read_repo_regular_file_bytes(
            raw_repo_root,
            relpath,
            label=f"development exclusion source {src_id}",
        )
        canonical_src_bytes = _read_repo_regular_file_bytes(
            canonical_repo_root,
            relpath,
            label=f"canonical development exclusion source {src_id}",
        )
        if raw != canonical_src_bytes:
            raise ValueError(
                f"Alternate repo_root development exclusion source {src_id} ({raw_repo_root / relpath}) bytes "
                f"differ from canonical repository source ({canonical_repo_root / relpath})."
            )
        sha = sha256_bytes(raw)
        if sha != expected_sha:
            raise ValueError(
                f"Development exclusion source {relpath} SHA-256 mismatch: "
                f"expected {expected_sha}, got {sha}."
            )
        dev_source_pins[src_id] = {
            "relative_path": relpath,
            "sha256": sha,
            "size_bytes": len(raw),
            "role": role,
        }

    return {
        "builder_script": builder_pin,
        "stage3_modules": module_pins,
        "approved_policy_note": approved_note_pin,
        "stage2_dev_exclusions_manifest": dev_exclusions_manifest_pin,
        "development_exclusion_sources": dev_source_pins,
    }


_LOADED_IMPLEMENTATION_SOURCE_PINS: dict[str, Any] = copy.deepcopy(
    _collect_current_disk_stage3_source_pins(REPO_ROOT)
)
_LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256: str = canonical_json_sha256(
    _LOADED_IMPLEMENTATION_SOURCE_PINS
)


def _collect_stage3_source_pins(
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Read, validate, and verify that current on-disk source pins match the loaded in-process implementation."""
    current_pins = _collect_current_disk_stage3_source_pins(repo_root)
    current_pins_sha256 = canonical_json_sha256(current_pins)
    if (
        current_pins != _LOADED_IMPLEMENTATION_SOURCE_PINS
        or current_pins_sha256 != _LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256
    ):
        changed_components: list[str] = []
        if (
            current_pins.get("builder_script")
            != _LOADED_IMPLEMENTATION_SOURCE_PINS.get("builder_script")
        ):
            changed_components.append(BUILDER_RELPATH)
        curr_mods = current_pins.get("stage3_modules", {})
        loaded_mods = _LOADED_IMPLEMENTATION_SOURCE_PINS.get(
            "stage3_modules", {}
        )
        for mod_id, relpath, _role in STAGE3_MODULE_SPECS:
            if curr_mods.get(mod_id) != loaded_mods.get(mod_id):
                changed_components.append(f"{mod_id} ({relpath})")
        if (
            current_pins.get("approved_policy_note")
            != _LOADED_IMPLEMENTATION_SOURCE_PINS.get("approved_policy_note")
        ):
            changed_components.append(APPROVED_NOTE_RELPATH)
        if (
            current_pins.get("stage2_dev_exclusions_manifest")
            != _LOADED_IMPLEMENTATION_SOURCE_PINS.get(
                "stage2_dev_exclusions_manifest"
            )
        ):
            changed_components.append(COMMITTED_DEV_EXCLUSIONS_RELPATH)
        curr_dev_srcs = current_pins.get("development_exclusion_sources", {})
        loaded_dev_srcs = _LOADED_IMPLEMENTATION_SOURCE_PINS.get(
            "development_exclusion_sources", {}
        )
        for src_id, relpath, _expected_sha, _role in DEV_EXCLUSION_SOURCE_SPECS:
            if curr_dev_srcs.get(src_id) != loaded_dev_srcs.get(src_id):
                changed_components.append(f"{src_id} ({relpath})")
        detail = (
            ", ".join(changed_components)
            if changed_components
            else "source_pins digest mismatch"
        )
        raise ValueError(
            f"Stage 3 on-disk source pins ({current_pins_sha256}) drifted from the "
            f"loaded in-process implementation ({_LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256}) "
            f"for [{detail}]; cached or in-process assembly cannot represent modified on-disk "
            f"sources — restart/reimport is required to accept a changed implementation."
        )
    return copy.deepcopy(current_pins)


# ---------------------------------------------------------------------------
# 1. Intake, Cohort Quota, and 23-Accession Development Exclusions Assembly
# ---------------------------------------------------------------------------


def assemble_stage3_intake_and_quota_contracts(
    pool: Mapping[str, Any] | None = None,
    *,
    dev_exclusions_path: Path | str | None = None,
) -> dict[str, Any]:
    """Assemble and verify all 48 raw candidate intake receipts, cohort quota receipt, and 23 dev exclusions."""
    active_pool = (
        build_synthetic_stage3_source_pool()
        if pool is None
        else pool
    )
    if dev_exclusions_path is None:
        dev_exclusions_source_bytes = _read_repo_regular_file_bytes(
            _validate_repo_root(REPO_ROOT),
            COMMITTED_DEV_EXCLUSIONS_RELPATH,
            label="Stage 2 committed dev_exclusions.json",
        )
    else:
        dev_exclusions_source_bytes = _read_regular_file_bytes(
            Path(dev_exclusions_path),
            label="Stage 2 committed dev_exclusions.json",
        )
    dev_exclusions_source_sha256 = sha256_bytes(
        dev_exclusions_source_bytes,
        field_name="dev_exclusions_source_bytes",
    )
    dev_exclusions_receipt = load_development_exclusions(
        dev_exclusions_source_bytes
    )
    if (
        dev_exclusions_receipt["manifest_sha256"]
        != COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256
    ):
        raise ValueError(
            f"dev_exclusions_receipt.manifest_sha256 ({dev_exclusions_receipt['manifest_sha256']}) "
            f"disagrees with expected pinned manifest SHA-256 "
            f"({COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256})."
        )
    if (
        dev_exclusions_receipt.get("raw_file_sha256")
        != dev_exclusions_source_sha256
    ):
        raise ValueError(
            f"dev_exclusions_receipt.raw_file_sha256 ({dev_exclusions_receipt.get('raw_file_sha256')}) "
            f"disagrees with raw source file SHA-256 ({dev_exclusions_source_sha256})."
        )
    if (
        len(dev_exclusions_receipt["excluded_accessions"])
        != TOTAL_EXCLUDED_ACCESSIONS
    ):
        raise ValueError(
            f"Expected {TOTAL_EXCLUDED_ACCESSIONS} development exclusions, "
            f"got {len(dev_exclusions_receipt['excluded_accessions'])}."
        )

    candidate_receipts: list[dict[str, Any]] = []
    candidate_receipts_by_target_id: dict[str, dict[str, Any]] = {}
    for tup in active_pool["targets"]:
        tid = validate_non_empty_str(
            tup.get("target_id"), field_name="target.target_id"
        )
        receipt = audit_candidate(
            target_id=tid,
            accession=tup["private_accession"],
            model_bytes=tup["model_bytes"],
            mtz_bytes=tup["mtz_bytes"],
            metadata_bytes=tup["metadata_bytes"],
            ligand_cifs=tup["ligand_cifs"],
            mtz_selectors=tup["mtz_selectors"],
            dev_exclusions=dev_exclusions_receipt,
            expected_model_sha256=tup["parent_model_sha256"],
            expected_mtz_sha256=tup["parent_mtz_sha256"],
            expected_metadata_sha256=tup["metadata_sha256"],
        )
        candidate_receipts.append(receipt)
        candidate_receipts_by_target_id[tid] = receipt

    if len(candidate_receipts) != SYNTHETIC_POOL_TARGET_COUNT:
        raise ValueError(
            f"Expected {SYNTHETIC_POOL_TARGET_COUNT} candidate intake receipts, "
            f"got {len(candidate_receipts)}."
        )

    raw_cohort_candidates = extract_intake_cohort_candidates(active_pool)
    cohort_quota_receipt = validate_cohort_quotas(
        raw_cohort_candidates,
        dev_exclusions=dev_exclusions_receipt,
    )
    if (
        cohort_quota_receipt["total_candidates"] != SYNTHETIC_POOL_TARGET_COUNT
        or cohort_quota_receipt["tier_counts"]
        != {tier: SYNTHETIC_POOL_TARGETS_PER_TIER for tier in TIER_IDS}
        or cohort_quota_receipt["tier_holo_or_metalloprotein_counts"]
        != {tier: SYNTHETIC_POOL_HOLO_TARGETS_PER_TIER for tier in TIER_IDS}
        or cohort_quota_receipt["total_holo_or_metalloprotein_count"]
        != SYNTHETIC_POOL_TOTAL_HOLO_TARGETS
    ):
        raise ValueError(
            "Cohort quota receipt counts do not match the 48-target pool contract."
        )

    for rec, q_entry in zip(
        candidate_receipts, cohort_quota_receipt["candidates"], strict=True
    ):
        if (
            rec["target_id"] != q_entry["target_id"]
            or rec["accession"] != q_entry["accession"]
            or rec["resolution_tier"] != q_entry["resolution_tier"]
            or rec["d_min"] != q_entry["d_min"]
            or rec["parent_model_sha256"] != q_entry["parent_model_sha256"]
            or rec["parent_mtz_sha256"] != q_entry["parent_mtz_sha256"]
            or rec["parent_ligand_cif_sha256"]
            != q_entry["parent_ligand_cif_sha256"]
            or rec["metadata_sha256"] != q_entry["metadata_sha256"]
            or rec["candidate_contract_sha256"]
            != q_entry["candidate_contract_sha256"]
        ):
            raise ValueError(
                f"Candidate intake receipt for {rec['target_id']!r} disagreed with "
                f"cohort_quota_receipt candidate summary."
            )

    summary_receipt = stamp_result_free_receipt(
        {
            "schema": STAGE3_INTAKE_ASSEMBLY_SCHEMA,
            "synthetic_fixture": True,
            "source_pool_manifest_sha256": active_pool[
                "source_pool_manifest_sha256"
            ],
            "dev_exclusions_source_sha256": dev_exclusions_source_sha256,
            "dev_exclusions_raw_file_sha256": dev_exclusions_source_sha256,
            "dev_exclusions_manifest_sha256": dev_exclusions_receipt[
                "manifest_sha256"
            ],
            "excluded_accession_count": len(
                dev_exclusions_receipt["excluded_accessions"]
            ),
            "candidate_count": len(candidate_receipts),
            "candidate_contract_sha256s": [
                r["candidate_contract_sha256"] for r in candidate_receipts
            ],
            "cohort_quota_receipt_sha256": cohort_quota_receipt[
                "cohort_quota_receipt_sha256"
            ],
        }
    )
    summary_receipt["intake_assembly_sha256"] = canonical_json_sha256(
        summary_receipt
    )
    return {
        "schema": STAGE3_INTAKE_ASSEMBLY_SCHEMA,
        "synthetic_fixture": True,
        "dev_exclusions_source_bytes": dev_exclusions_source_bytes,
        "dev_exclusions_source_sha256": dev_exclusions_source_sha256,
        "dev_exclusions_raw_file_sha256": dev_exclusions_source_sha256,
        "dev_exclusions_manifest_sha256": dev_exclusions_receipt[
            "manifest_sha256"
        ],
        "dev_exclusions_receipt": dev_exclusions_receipt,
        "candidate_receipts": candidate_receipts,
        "candidate_receipts_by_target_id": candidate_receipts_by_target_id,
        "cohort_quota_receipt": cohort_quota_receipt,
        "summary_receipt": summary_receipt,
        **{
            k: summary_receipt[k]
            for k in (
                "registration_status",
                "held_out_enrolled",
                "frozen_result_free",
                "execution_authorized",
                "outcomes_included",
                "selected_identifier",
            )
        },
    }


# ---------------------------------------------------------------------------
# 2. Dedup Full 48+23 Plan and Bounded 2+23 Parser-Example Lineage Assembly
# ---------------------------------------------------------------------------


def _project_pool_chain_to_raw_dedup_chain(
    raw_chain: Mapping[str, Any],
) -> dict[str, Any]:
    """Project a pool polymer chain to the strict raw dedup chain schema (stripping residue_id)."""
    raw_pos_map = [
        {
            "seq_position": int(item["seq_position"]),
            "auth_seq_id": int(item["auth_seq_id"]),
            "insertion_code": str(item["insertion_code"]),
        }
        for item in raw_chain["residue_position_map"]
    ]
    return {
        "chain_id": str(raw_chain["chain_id"]),
        "structural_chain_id": str(raw_chain["structural_chain_id"]),
        "sequence": str(raw_chain["sequence"]),
        "sequence_length": int(raw_chain["sequence_length"]),
        "sequence_sha256": str(raw_chain["sequence_sha256"]),
        "residue_position_map": raw_pos_map,
        "chain_coord_sha256": str(raw_chain["chain_coord_sha256"]),
        "mmseqs2_sequence_screen_eligible": bool(
            raw_chain["mmseqs2_sequence_screen_eligible"]
        ),
    }


def _make_full_chain_synthetic_domain(
    owner_id: str,
    chain_id: str,
    sequence_length: int,
) -> dict[str, Any]:
    return {
        "domain_id": f"{owner_id}:{chain_id}:d1",
        "chain_id": chain_id,
        "residue_ranges": [
            {
                "start_seq_position": 1,
                "end_seq_position": int(sequence_length),
            }
        ],
        "domain_coord_sha256": _sha256_ascii(
            f"synthetic_dom_coord:{owner_id}:{chain_id}:d1:1-{sequence_length}"
        ),
        "boundary_method": "synthetic_domain_parser_v1",
    }


def _build_dev_exclusion_dedup_entries(
    dev_exclusions_receipt: Mapping[str, Any],
    *,
    explicit_synthetic_domains: bool,
) -> list[dict[str, Any]]:
    excluded_accessions: list[str] = list(
        dev_exclusions_receipt["excluded_accessions"]
    )
    hash_index = dev_exclusions_receipt["artifact_hash_index"]
    r2_model_sha_by_acc: dict[str, str] = {}
    onesar_starting_sha: str | None = None
    for sha_hex, meta in hash_index.items():
        if meta["artifact_role"] == "round2_model":
            r2_model_sha_by_acc[meta["pdb_id"]] = sha_hex
        elif meta["artifact_role"] == "1sar_principal_starting_model":
            onesar_starting_sha = sha_hex
    if onesar_starting_sha is None:
        raise ValueError("Missing 1sar_principal_starting_model hash in dev_exclusions.")

    dev_entries: list[dict[str, Any]] = []
    for idx, acc in enumerate(excluded_accessions):
        # Deterministic source-attested sequence per excluded accession (>= 25 residues for first 22, 24 for last)
        seq = (
            _SYNTHETIC_DEV_BASE_SEQ_25
            if idx < 22
            else _SYNTHETIC_DEV_BASE_SEQ_25[:24]
        )
        pos_map = [
            {
                "seq_position": pos_idx + 1,
                "auth_seq_id": pos_idx + 1,
                "insertion_code": "",
            }
            for pos_idx in range(len(seq))
        ]
        chain_entry = {
            "chain_id": "A",
            "structural_chain_id": f"{acc}:A",
            "sequence": seq,
            "sequence_length": len(seq),
            "sequence_sha256": _sha256_ascii(seq),
            "residue_position_map": pos_map,
            "chain_coord_sha256": _sha256_ascii(
                f"source_attested_dev_coord:{acc}:A"
            ),
            "mmseqs2_sequence_screen_eligible": len(seq) >= MIN_SEQUENCE_CHAIN_LENGTH,
        }
        if explicit_synthetic_domains:
            dom_fields: dict[str, Any] = {
                "domain_assignment_status": "explicit_bound",
                "structural_domains": [
                    _make_full_chain_synthetic_domain(acc, "A", len(seq))
                ],
            }
        else:
            dom_fields = {
                "domain_assignment_status": "unresolved_pending_freeze",
                "unresolved_domain_reason": (
                    "Domain boundaries unresolved pending Stage 3 domain decomposition freeze."
                ),
                "structural_domains": [],
            }

        if acc == ONESAR_ACCESSION:
            dev_entries.append(
                {
                    "accession": acc,
                    "exclusion_group": "case_study_1sar_separate_accession_exclusion",
                    "reference_binding_status": "explicit_bound",
                    "selected_1sar_subject_roles": ["principal_starting_model"],
                    "declared_coordinate_sha256s": [onesar_starting_sha],
                    "parent_model_coverage": "source_attested",
                    "polymer_chains": [chain_entry],
                    **dom_fields,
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
                    "polymer_chains": [chain_entry],
                    **dom_fields,
                }
            )
    return dev_entries


def build_dedup_inventory_source_dict(
    pool: Mapping[str, Any],
    dev_exclusions_receipt: Mapping[str, Any],
    *,
    candidate_target_ids: Sequence[str] | None = None,
    explicit_synthetic_domains: bool = False,
) -> dict[str, Any]:
    """Build a raw Stage 3 dedup inventory source dictionary from the shared pool and 23 dev exclusions."""
    targets_by_id = pool["targets_by_id"]
    selected_tids = (
        [t["target_id"] for t in pool["targets"]]
        if candidate_target_ids is None
        else [str(tid) for tid in candidate_target_ids]
    )
    candidate_targets: list[dict[str, Any]] = []
    for tid in selected_tids:
        if tid not in targets_by_id:
            raise ValueError(f"Unknown candidate target_id {tid!r} for dedup inventory.")
        tup = targets_by_id[tid]
        projected_chains = [
            _project_pool_chain_to_raw_dedup_chain(ch)
            for ch in tup["polymer_chains"]
        ]
        if explicit_synthetic_domains:
            dom_fields: dict[str, Any] = {
                "domain_assignment_status": "explicit_bound",
                "structural_domains": [
                    _make_full_chain_synthetic_domain(
                        tid,
                        ch["chain_id"],
                        ch["sequence_length"],
                    )
                    for ch in projected_chains
                ],
            }
        else:
            dom_fields = {
                "domain_assignment_status": "unresolved_pending_freeze",
                "unresolved_domain_reason": (
                    "Domain boundaries unresolved pending Stage 3 domain decomposition freeze."
                ),
                "structural_domains": [],
            }
        candidate_targets.append(
            {
                "target_id": tid,
                "accession": str(tup["private_accession"]),
                "tier_id": str(tup["tier_id"]),
                "parent_model_sha256": str(tup["parent_model_sha256"]),
                "parent_model_coverage": "source_attested",
                "polymer_chains": projected_chains,
                **dom_fields,
            }
        )

    dev_entries = _build_dev_exclusion_dedup_entries(
        dev_exclusions_receipt,
        explicit_synthetic_domains=explicit_synthetic_domains,
    )
    if explicit_synthetic_domains:
        domain_policy = {
            "policy_status": "explicit_bound",
            "method_name": "synthetic_domain_parser",
            "method_version_or_pin": "v1.0-synthetic",
            "parameters_sha256": _sha256_ascii("synthetic_domain_params_v1"),
            "unresolved_reason": None,
        }
    else:
        domain_policy = {
            "policy_status": "unresolved_pending_freeze",
            "method_name": None,
            "method_version_or_pin": None,
            "parameters_sha256": None,
            "unresolved_reason": (
                "Scientific domain decomposition tool/version/parameters not yet frozen for the 48-target cohort."
            ),
        }

    return {
        "schema": DEDUP_INVENTORY_INPUT_SCHEMA,
        "synthetic_fixture": True,
        "parent_model_coverage_attestation": "source_attested",
        "domain_decomposition_policy": domain_policy,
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


def _build_mmseqs2_subject_inventory(
    inventory_dict: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], str]:
    subjects: list[dict[str, Any]] = []
    for owner_list in (
        inventory_dict["candidate_targets"],
        inventory_dict["development_exclusions"],
    ):
        for owner in owner_list:
            for ch in owner["polymer_chains"]:
                seq = str(ch["sequence"])
                if len(seq) < MIN_SEQUENCE_CHAIN_LENGTH:
                    continue
                subjects.append(
                    {
                        "structural_chain_id": str(ch["structural_chain_id"]),
                        "sequence_length": len(seq),
                        "sequence_sha256": _sha256_ascii(seq),
                        "chain_coord_sha256": str(ch["chain_coord_sha256"]),
                    }
                )
    subjects_sha = canonical_json_sha256({"subjects": subjects})
    return subjects, subjects_sha


def build_synthetic_mmseqs2_invocation(
    *,
    invocation_id: str,
    screen_mode: str,
    direction: str,
    subjects: Sequence[Mapping[str, Any]],
    subjects_sha: str,
    raw_tsv_bytes: bytes = b"",
    pair_scope: str = "all_planned_scopes",
    conversion_mode: str = "separate_convertalis",
) -> dict[str, Any]:
    """Construct a complete synthetic MMseqs2 invocation evidence record."""
    cov_str = "0.80" if screen_mode == "primary_bidirectional" else "0.50"
    cov_mode_str = "0" if screen_mode == "primary_bidirectional" else "1"
    bin_sha = _sha256_ascii("mmseqs2_binary_pin_v1")
    raw_tsv_sha = hashlib.sha256(raw_tsv_bytes).hexdigest()
    search_res_sha = (
        raw_tsv_sha
        if conversion_mode == "integrated_easy_search"
        else _sha256_ascii(f"search_result_db:{invocation_id}")
    )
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
        ]
        conv_argv = list(search_argv)

    subj_list = [copy.deepcopy(dict(s)) for s in subjects]
    return {
        "invocation_id": invocation_id,
        "screen_mode": screen_mode,
        "direction": direction,
        "pair_scope": pair_scope,
        "query_subject_inventory": copy.deepcopy(subj_list),
        "query_subject_inventory_sha256": subjects_sha,
        "target_subject_inventory": copy.deepcopy(subj_list),
        "target_subject_inventory_sha256": subjects_sha,
        "search_command_provenance": {
            "argv": search_argv,
            "binary_sha256": bin_sha,
            "binary_version": "MMseqs2-15.6f452",
            "completion_receipt": {
                "completed": True,
                "return_code": 0,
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
                "completed": True,
                "return_code": 0,
                "output_tsv_sha256": raw_tsv_sha,
            },
        },
        "raw_tsv_bytes": raw_tsv_bytes,
        "raw_tsv_sha256": raw_tsv_sha,
    }


def _build_raw_usalign_bytes(
    *,
    query_subject_id: str,
    target_subject_id: str,
    query_length: int,
    target_length: int,
    tm_query_token: str,
    tm_target_token: str,
    label_prefix: str = "Chain",
    use_ln_form: bool = False,
) -> bytes:
    al_len = min(query_length, target_length)
    if use_ln_form:
        tm_line_1 = (
            f"TM-score= {tm_query_token} "
            f"(if normalized by length of {label_prefix}_1, i.e., LN={query_length}, d0=2.85)"
        )
        tm_line_2 = (
            f"TM-score= {tm_target_token} "
            f"(if normalized by length of {label_prefix}_2, i.e., LN={target_length}, d0=2.85)"
        )
    else:
        tm_line_1 = (
            f"TM-score= {tm_query_token} "
            f"(normalized by length of {label_prefix}_1: L={query_length}, d0=2.85)"
        )
        tm_line_2 = (
            f"TM-score= {tm_target_token} "
            f"(normalized by length of {label_prefix}_2: L={target_length}, d0=2.85)"
        )
    lines = [
        "*" * 74,
        f"Name of {label_prefix}_1: {query_subject_id}",
        f"Name of {label_prefix}_2: {target_subject_id}",
        f"Length of {label_prefix}_1: {query_length} residues",
        f"Length of {label_prefix}_2: {target_length} residues",
        "",
        f"Aligned length= {al_len}, RMSD=   2.45, Seq_ID=n_identical/n_aligned= 0.180",
        tm_line_1,
        tm_line_2,
        "*" * 74,
    ]
    return ("\n".join(lines) + "\n").encode("utf-8")


def build_synthetic_usalign_chain_evidence(
    *,
    plan: Mapping[str, Any],
    planned_comp: Mapping[str, Any],
    tm_query_token: str = "0.29100",
    tm_target_token: str = "0.38400",
) -> dict[str, Any]:
    """Construct a synthetic US-align chain-chain comparison evidence record."""
    q_id = str(planned_comp["left_structural_chain_id"])
    t_id = str(planned_comp["right_structural_chain_id"])
    q_len = int(planned_comp["left_sequence_length"])
    t_len = int(planned_comp["right_sequence_length"])
    raw_bytes = _build_raw_usalign_bytes(
        query_subject_id=q_id,
        target_subject_id=t_id,
        query_length=q_len,
        target_length=t_len,
        tm_query_token=tm_query_token,
        tm_target_token=tm_target_token,
        label_prefix="Chain",
        use_ln_form=False,
    )
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()
    tm_q_dec = Decimal(tm_query_token)
    tm_t_dec = Decimal(tm_target_token)
    max_tm_tok = tm_query_token if tm_q_dec >= tm_t_dec else tm_target_token
    blocks = bool(max(tm_q_dec, tm_t_dec) >= Decimal("0.50"))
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
            "chain_coord_sha256": str(planned_comp["left_chain_coord_sha256"]),
        },
        "target_subject": {
            "owner_id": str(planned_comp["right_owner_id"]),
            "accession": str(planned_comp["right_accession"]),
            "chain_id": str(planned_comp["right_chain_id"]),
            "structural_chain_id": t_id,
            "sequence_length": t_len,
            "chain_coord_sha256": str(planned_comp["right_chain_coord_sha256"]),
        },
        "command_provenance": {
            "argv": ["USalign", q_id, t_id, "-mol", "prot", "-ter", "1"],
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
            "aligned_length": min(q_len, t_len),
            "rmsd": "2.45",
            "seq_id": "0.180",
            "normalization_status": "source_attested_normalization",
        },
    }


def build_synthetic_usalign_domain_evidence(
    *,
    plan: Mapping[str, Any],
    planned_comp: Mapping[str, Any],
    tm_query_token: str = "0.26400",
    tm_target_token: str = "0.39200",
) -> dict[str, Any]:
    """Construct a synthetic US-align domain-domain comparison evidence record."""
    q_id = str(planned_comp["left_domain_id"])
    t_id = str(planned_comp["right_domain_id"])
    q_len = int(planned_comp["left_domain_residue_count"])
    t_len = int(planned_comp["right_domain_residue_count"])
    raw_bytes = _build_raw_usalign_bytes(
        query_subject_id=q_id,
        target_subject_id=t_id,
        query_length=q_len,
        target_length=t_len,
        tm_query_token=tm_query_token,
        tm_target_token=tm_target_token,
        label_prefix="Structure",
        use_ln_form=True,
    )
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()
    tm_q_dec = Decimal(tm_query_token)
    tm_t_dec = Decimal(tm_target_token)
    max_tm_tok = tm_query_token if tm_q_dec >= tm_t_dec else tm_target_token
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


def assemble_stage3_dedup_contracts(
    pool: Mapping[str, Any] | None = None,
    *,
    intake_assembly: Mapping[str, Any] | None = None,
    bounded_candidate_target_ids: Sequence[str] = BOUNDED_DEDUP_EXAMPLE_CANDIDATE_TARGET_IDS,
) -> dict[str, Any]:
    """Assemble full 48+23 dedup inventory/plan and bounded 2+23 parser-example lineage."""
    active_pool = (
        build_synthetic_stage3_source_pool()
        if pool is None
        else pool
    )
    active_intake = (
        assemble_stage3_intake_and_quota_contracts(active_pool)
        if intake_assembly is None
        else intake_assembly
    )
    dev_exclusions_receipt = active_intake["dev_exclusions_receipt"]

    # 2A. Full 48-candidate + 23-dev inventory & comparison plan (unresolved domain policy)
    full_inv_dict = build_dedup_inventory_source_dict(
        active_pool,
        dev_exclusions_receipt,
        candidate_target_ids=None,
        explicit_synthetic_domains=False,
    )
    full_inv_bytes = canonical_json_bytes(full_inv_dict)
    full_inv_sha = sha256_bytes(full_inv_bytes, field_name="full_inv_bytes")
    full_bound_receipt = bind_dedup_inventory(
        full_inv_bytes,
        expected_inventory_sha256=full_inv_sha,
        dev_exclusions=dev_exclusions_receipt,
    )
    full_plan_receipt = plan_dedup_comparisons(
        full_inv_bytes,
        expected_inventory_sha256=full_inv_sha,
        dev_exclusions=dev_exclusions_receipt,
    )
    verified_full_plan = verify_dedup_comparison_plan(
        full_plan_receipt,
        inventory_source=full_inv_bytes,
        expected_inventory_sha256=full_inv_sha,
        dev_exclusions=dev_exclusions_receipt,
    )
    if verified_full_plan != full_plan_receipt:
        raise ValueError("Full 48+23 dedup comparison plan failed replay verification.")

    # Cross-check full 48 candidate identities against intake_assembly
    for cand_entry in full_inv_dict["candidate_targets"]:
        tid = cand_entry["target_id"]
        intake_rec = active_intake["candidate_receipts_by_target_id"][tid]
        if (
            cand_entry["accession"] != intake_rec["accession"]
            or cand_entry["tier_id"] != intake_rec["resolution_tier"]
            or cand_entry["parent_model_sha256"]
            != intake_rec["parent_model_sha256"]
        ):
            raise ValueError(
                f"Full dedup inventory candidate {tid!r} disagrees with intake receipt."
            )

    # 2B. Bounded 2-candidate (T003, T015) + 23-dev synthetic parser example
    bounded_inv_dict = build_dedup_inventory_source_dict(
        active_pool,
        dev_exclusions_receipt,
        candidate_target_ids=bounded_candidate_target_ids,
        explicit_synthetic_domains=True,
    )
    bounded_inv_bytes = canonical_json_bytes(bounded_inv_dict)
    bounded_inv_sha = sha256_bytes(
        bounded_inv_bytes, field_name="bounded_inv_bytes"
    )
    bounded_bound_receipt = bind_dedup_inventory(
        bounded_inv_bytes,
        expected_inventory_sha256=bounded_inv_sha,
        dev_exclusions=dev_exclusions_receipt,
    )
    bounded_plan_receipt = plan_dedup_comparisons(
        bounded_inv_bytes,
        expected_inventory_sha256=bounded_inv_sha,
        dev_exclusions=dev_exclusions_receipt,
    )

    subjects, subjects_sha = _build_mmseqs2_subject_inventory(bounded_inv_dict)
    mmseqs2_bundle: dict[str, Any] = {
        "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
        "dedup_pair_plan_receipt_sha256": bounded_plan_receipt[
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
    mmseqs2_receipt = evaluate_mmseqs2_sequence_screen(
        mmseqs2_bundle,
        plan_receipt=bounded_plan_receipt,
        inventory_source=bounded_inv_bytes,
        expected_inventory_sha256=bounded_inv_sha,
        dev_exclusions=dev_exclusions_receipt,
    )

    usalign_evidences: list[dict[str, Any]] = []
    for comp in bounded_plan_receipt["usalign_chain_chain_comparisons"]:
        usalign_evidences.append(
            build_synthetic_usalign_chain_evidence(
                plan=bounded_plan_receipt,
                planned_comp=comp,
            )
        )
    for comp in bounded_plan_receipt["usalign_domain_domain_comparisons"]:
        usalign_evidences.append(
            build_synthetic_usalign_domain_evidence(
                plan=bounded_plan_receipt,
                planned_comp=comp,
            )
        )
    usalign_receipts = [
        evaluate_usalign_structural_comparison(
            ev,
            plan_receipt=bounded_plan_receipt,
            inventory_source=bounded_inv_bytes,
            expected_inventory_sha256=bounded_inv_sha,
            dev_exclusions=dev_exclusions_receipt,
        )
        for ev in usalign_evidences
    ]

    lineage_evidence: dict[str, Any] = {
        "schema": DEDUP_LINEAGE_EVIDENCE_SCHEMA,
        "synthetic_fixture": True,
        "raw_inventory_sha256": bounded_bound_receipt["raw_inventory_sha256"],
        "canonical_inventory_sha256": bounded_bound_receipt[
            "canonical_inventory_sha256"
        ],
        "dedup_inventory_receipt_sha256": bounded_bound_receipt[
            "dedup_inventory_receipt_sha256"
        ],
        "dedup_pair_plan_receipt_sha256": bounded_plan_receipt[
            "dedup_pair_plan_receipt_sha256"
        ],
        "inventory_source": copy.deepcopy(bounded_inv_dict),
        "mmseqs2_evidence_bundle": mmseqs2_bundle,
        "usalign_comparison_evidences": usalign_evidences,
        "plan_receipt": copy.deepcopy(bounded_plan_receipt),
        "mmseqs2_screen_receipt": mmseqs2_receipt,
        "usalign_comparison_receipts": usalign_receipts,
    }
    lineage_receipt = evaluate_dedup_lineage(
        lineage_evidence,
        expected_inventory_sha256=bounded_inv_sha,
        dev_exclusions=dev_exclusions_receipt,
    )
    replayed_lineage_receipt = verify_dedup_lineage_receipt(
        lineage_receipt,
        lineage_evidence,
        inventory_source=bounded_inv_bytes,
        mmseqs2_evidence_bundle=mmseqs2_bundle,
        usalign_comparison_evidences=usalign_evidences,
        plan_receipt=bounded_plan_receipt,
        mmseqs2_screen_receipt=mmseqs2_receipt,
        usalign_comparison_receipts=usalign_receipts,
        expected_inventory_sha256=bounded_inv_sha,
        dev_exclusions=dev_exclusions_receipt,
    )
    if replayed_lineage_receipt != lineage_receipt:
        raise ValueError(
            "Bounded 2+23 dedup lineage receipt failed replay verification."
        )
    if (
        lineage_receipt["comparison_evidence_complete"] is not True
        or lineage_receipt["source_inventory_complete"] is not False
        or lineage_receipt["sequence_fold_dedup_verified"] is not False
    ):
        raise ValueError(
            "Bounded dedup lineage receipt violated source_inventory_complete=False / "
            "sequence_fold_dedup_verified=False epistemic boundary."
        )

    summary_receipt = stamp_result_free_receipt(
        {
            "schema": STAGE3_DEDUP_ASSEMBLY_SCHEMA,
            "synthetic_fixture": True,
            "full_cohort_inventory_sha256": full_inv_sha,
            "full_cohort_inventory_receipt_sha256": full_bound_receipt[
                "dedup_inventory_receipt_sha256"
            ],
            "full_cohort_pair_plan_receipt_sha256": full_plan_receipt[
                "dedup_pair_plan_receipt_sha256"
            ],
            "full_cohort_candidate_count": len(
                full_inv_dict["candidate_targets"]
            ),
            "full_cohort_dev_exclusion_count": len(
                full_inv_dict["development_exclusions"]
            ),
            "bounded_example_candidate_target_ids": list(
                bounded_candidate_target_ids
            ),
            "bounded_example_inventory_sha256": bounded_inv_sha,
            "bounded_example_pair_plan_receipt_sha256": bounded_plan_receipt[
                "dedup_pair_plan_receipt_sha256"
            ],
            "bounded_example_mmseqs2_screen_receipt_sha256": mmseqs2_receipt[
                "mmseqs2_screen_receipt_sha256"
            ],
            "bounded_example_lineage_receipt_sha256": lineage_receipt[
                "dedup_lineage_receipt_sha256"
            ],
            "bounded_example_scope": (
                "synthetic_parser_contract_example_2_candidates_plus_23_dev_not_full_cohort_disjointness"
            ),
            "sequence_fold_dedup_verified": False,
        }
    )
    summary_receipt["dedup_assembly_sha256"] = canonical_json_sha256(
        summary_receipt
    )
    return {
        "schema": STAGE3_DEDUP_ASSEMBLY_SCHEMA,
        "synthetic_fixture": True,
        "full_cohort_plan_assembly": {
            "inventory_source_dict": full_inv_dict,
            "inventory_source_bytes": full_inv_bytes,
            "inventory_source_sha256": full_inv_sha,
            "inventory_binding_receipt": full_bound_receipt,
            "pair_plan_receipt": full_plan_receipt,
        },
        "bounded_parser_example_assembly": {
            "candidate_target_ids": list(bounded_candidate_target_ids),
            "inventory_source_dict": bounded_inv_dict,
            "inventory_source_bytes": bounded_inv_bytes,
            "inventory_source_sha256": bounded_inv_sha,
            "inventory_binding_receipt": bounded_bound_receipt,
            "pair_plan_receipt": bounded_plan_receipt,
            "mmseqs2_evidence_bundle": mmseqs2_bundle,
            "mmseqs2_screen_receipt": mmseqs2_receipt,
            "usalign_comparison_evidences": usalign_evidences,
            "usalign_comparison_receipts": usalign_receipts,
            "lineage_evidence": lineage_evidence,
            "lineage_receipt": lineage_receipt,
        },
        "summary_receipt": summary_receipt,
        **{
            k: summary_receipt[k]
            for k in (
                "registration_status",
                "held_out_enrolled",
                "frozen_result_free",
                "execution_authorized",
                "outcomes_included",
                "selected_identifier",
            )
        },
    }


_CANONICAL_BASE64_RE = re.compile(
    r"^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?\Z",
    re.ASCII,
)

_PACKAGED_RAW_BYTES_CARRIER_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "field_name",
        "encoding",
        "byte_length",
        "raw_sha256",
        "base64_ascii",
    }
)

_PACKAGED_MMSEQS2_SOURCE_BUNDLE_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "dedup_pair_plan_receipt_sha256",
        "synthetic_fixture",
        "invocations",
    }
)
_PACKAGED_MMSEQS2_SOURCE_INVOCATION_REQUIRED_KEYS: frozenset[str] = frozenset(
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
_PACKAGED_MMSEQS2_SOURCE_INVOCATION_OPTIONAL_KEYS: frozenset[str] = frozenset(
    {
        "declared_row_count",
        "declared_blocking_hit_count",
    }
)
_PACKAGED_MMSEQS2_SOURCE_INVOCATION_ALLOWED_KEYS: frozenset[str] = (
    _PACKAGED_MMSEQS2_SOURCE_INVOCATION_REQUIRED_KEYS
    | _PACKAGED_MMSEQS2_SOURCE_INVOCATION_OPTIONAL_KEYS
)
_PACKAGED_MMSEQS2_CARRIER_INVOCATION_REQUIRED_KEYS: frozenset[str] = (
    _PACKAGED_MMSEQS2_SOURCE_INVOCATION_REQUIRED_KEYS - {"raw_tsv_bytes"}
) | {"raw_tsv_bytes_carrier"}
_PACKAGED_MMSEQS2_CARRIER_INVOCATION_ALLOWED_KEYS: frozenset[str] = (
    _PACKAGED_MMSEQS2_CARRIER_INVOCATION_REQUIRED_KEYS
    | _PACKAGED_MMSEQS2_SOURCE_INVOCATION_OPTIONAL_KEYS
)
_PACKAGED_MMSEQS2_BUNDLE_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "embedded_schema",
        "dedup_pair_plan_receipt_sha256",
        "evidence_bundle_sha256",
        "synthetic_fixture",
        "invocation_count",
        "invocations",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "selected_identifier",
        "packaged_mmseqs2_evidence_bundle_sha256",
    }
)

_PACKAGED_USALIGN_SOURCE_EVIDENCE_REQUIRED_KEYS: frozenset[str] = frozenset(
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
_PACKAGED_USALIGN_CARRIER_EVIDENCE_REQUIRED_KEYS: frozenset[str] = (
    _PACKAGED_USALIGN_SOURCE_EVIDENCE_REQUIRED_KEYS - {"raw_output_bytes"}
) | {"comparison_evidence_sha256", "raw_output_bytes_carrier"}
_PACKAGED_USALIGN_BUNDLE_REQUIRED_KEYS: frozenset[str] = frozenset(
    {
        "schema",
        "embedded_schema",
        "dedup_pair_plan_receipt_sha256",
        "synthetic_fixture",
        "comparison_count",
        "usalign_comparison_evidences",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "selected_identifier",
        "packaged_bounded_usalign_evidences_sha256",
    }
)


def _assert_no_raw_bytes_anywhere(
    node: Any,
    *,
    context: str,
    _active_ids: set[int] | None = None,
) -> None:
    """Fail closed if any raw bytes-like object or non-list sequence (such as tuple) appears in metadata."""
    if isinstance(node, (bytes, bytearray, memoryview)):
        raise ValueError(
            f"{context} must not contain raw bytes-like object ({type(node).__name__}); "
            "only explicit recognized raw-evidence byte fields may carry bytes."
        )
    if isinstance(node, tuple):
        raise ValueError(
            f"{context} must be a list, not tuple (packaging carrier forbids silent tuple-to-list coercion)."
        )
    if node is None or isinstance(node, (bool, int, str)):
        return
    if isinstance(node, float):
        if not math.isfinite(node):
            raise ValueError(f"{context} contains non-finite float {node!r}.")
        return
    active = set() if _active_ids is None else _active_ids
    node_id = id(node)
    if node_id in active:
        raise ValueError(f"{context} contains a cyclic container reference.")
    if isinstance(node, Mapping):
        active.add(node_id)
        try:
            for k, v in node.items():
                if isinstance(k, (bytes, bytearray, memoryview)):
                    raise ValueError(
                        f"{context} mapping key must not be a raw bytes-like object ({type(k).__name__})."
                    )
                if not isinstance(k, str):
                    raise ValueError(
                        f"{context} mapping key must be a string, got {type(k).__name__}."
                    )
                child_ctx = f"{context}.{k}"
                _assert_no_raw_bytes_anywhere(
                    v, context=child_ctx, _active_ids=active
                )
        finally:
            active.remove(node_id)
        return
    if isinstance(node, list):
        active.add(node_id)
        try:
            for idx, item in enumerate(node):
                _assert_no_raw_bytes_anywhere(
                    item, context=f"{context}[{idx}]", _active_ids=active
                )
        finally:
            active.remove(node_id)
        return
    raise ValueError(
        f"{context} contains unsupported non-JSON value of type {type(node).__name__}."
    )


def _validate_packaged_result_free_status_fields(
    doc: Mapping[str, Any], *, context: str
) -> None:
    if doc.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"{context}.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {doc.get('registration_status')!r}."
        )
    for flag_key in (
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
    ):
        flag_val = validate_strict_bool(
            doc.get(flag_key), field_name=f"{context}.{flag_key}"
        )
        if flag_val is not False:
            raise ValueError(
                f"{context}.{flag_key} must be False, got {flag_val!r}."
            )
    if "selected_identifier" not in doc or doc.get("selected_identifier") is not None:
        raise ValueError(
            f"{context}.selected_identifier must be None, got {doc.get('selected_identifier')!r}."
        )


def encode_packaged_raw_bytes_carrier(
    raw_bytes: Any,
    *,
    expected_field_name: str,
    expected_sha256: str,
    min_byte_length: int = 0,
    max_byte_length: int = MAX_MMSEQS2_TSV_RAW_BYTES,
    context: str = "raw_bytes_carrier",
) -> dict[str, Any]:
    """Encode a recognized raw-evidence byte field into a versioned canonical base64 carrier mapping."""
    checked_field_name = validate_non_empty_str(
        expected_field_name, field_name=f"{context}.expected_field_name"
    )
    checked_expected_sha = validate_sha256(
        expected_sha256, field_name=f"{context}.expected_sha256"
    )
    checked_min_len = validate_strict_int(
        min_byte_length,
        field_name=f"{context}.min_byte_length",
        min_value=0,
    )
    checked_max_len = validate_strict_int(
        max_byte_length,
        field_name=f"{context}.max_byte_length",
        min_value=checked_min_len,
    )
    if not isinstance(raw_bytes, bytes):
        raise ValueError(
            f"{context} ({checked_field_name}) must be exact raw bytes, "
            f"got {type(raw_bytes).__name__}."
        )
    byte_len = len(raw_bytes)
    if byte_len < checked_min_len:
        raise ValueError(
            f"{context} ({checked_field_name}) byte_length ({byte_len}) must be >= {checked_min_len}."
        )
    if byte_len > checked_max_len:
        raise ValueError(
            f"{context} ({checked_field_name}) byte_length ({byte_len}) exceeds engineering bound {checked_max_len}."
        )
    actual_sha = sha256_bytes(
        raw_bytes,
        field_name=context,
        allow_empty=(checked_min_len == 0),
    )
    if actual_sha != checked_expected_sha:
        raise ValueError(
            f"{context} ({checked_field_name}) SHA-256 mismatch: raw bytes digest {actual_sha} "
            f"!= declared {checked_expected_sha}."
        )
    b64_ascii = base64.b64encode(raw_bytes).decode("ascii")
    return {
        "schema": PACKAGED_RAW_BYTES_CARRIER_SCHEMA,
        "field_name": checked_field_name,
        "encoding": "base64_ascii",
        "byte_length": byte_len,
        "raw_sha256": actual_sha,
        "base64_ascii": b64_ascii,
    }


def decode_packaged_raw_bytes_carrier(
    carrier: Any,
    *,
    expected_field_name: str,
    expected_sha256: str,
    min_byte_length: int = 0,
    max_byte_length: int = MAX_MMSEQS2_TSV_RAW_BYTES,
    context: str = "raw_bytes_carrier",
) -> bytes:
    """Decode and strictly verify a versioned canonical base64 carrier mapping back to raw bytes."""
    checked_field_name = validate_non_empty_str(
        expected_field_name, field_name=f"{context}.expected_field_name"
    )
    checked_expected_sha = validate_sha256(
        expected_sha256, field_name=f"{context}.expected_sha256"
    )
    checked_min_len = validate_strict_int(
        min_byte_length,
        field_name=f"{context}.min_byte_length",
        min_value=0,
    )
    checked_max_len = validate_strict_int(
        max_byte_length,
        field_name=f"{context}.max_byte_length",
        min_value=checked_min_len,
    )
    if not isinstance(carrier, Mapping):
        raise ValueError(
            f"{context} must be a carrier mapping, got {type(carrier).__name__}."
        )
    _assert_no_raw_bytes_anywhere(carrier, context=context)

    unknown_keys = (
        set(carrier.keys()) - _PACKAGED_RAW_BYTES_CARRIER_REQUIRED_KEYS
    )
    if unknown_keys:
        raise ValueError(
            f"Unsupported keys in {context}: {sorted(unknown_keys)}."
        )
    missing_keys = _PACKAGED_RAW_BYTES_CARRIER_REQUIRED_KEYS - set(
        carrier.keys()
    )
    if missing_keys:
        raise ValueError(
            f"Missing required keys in {context}: {sorted(missing_keys)}."
        )

    if carrier.get("schema") != PACKAGED_RAW_BYTES_CARRIER_SCHEMA:
        raise ValueError(
            f"{context}.schema must be {PACKAGED_RAW_BYTES_CARRIER_SCHEMA!r}, "
            f"got {carrier.get('schema')!r}."
        )
    if carrier.get("field_name") != checked_field_name:
        raise ValueError(
            f"{context}.field_name must be {checked_field_name!r}, "
            f"got {carrier.get('field_name')!r}."
        )
    if carrier.get("encoding") != "base64_ascii":
        raise ValueError(
            f"{context}.encoding must be 'base64_ascii', got {carrier.get('encoding')!r}."
        )

    byte_length = validate_strict_int(
        carrier.get("byte_length"),
        field_name=f"{context}.byte_length",
        min_value=checked_min_len,
        max_value=checked_max_len,
    )
    raw_sha = validate_sha256(
        carrier.get("raw_sha256"), field_name=f"{context}.raw_sha256"
    )
    if raw_sha != checked_expected_sha:
        raise ValueError(
            f"{context}.raw_sha256 ({raw_sha}) does not match sibling SHA-256 ({checked_expected_sha})."
        )

    b64_str = carrier.get("base64_ascii")
    if not isinstance(b64_str, str) or not b64_str.isascii():
        raise ValueError(
            f"{context}.base64_ascii must be an ASCII string, got {type(b64_str).__name__}."
        )
    max_b64_chars = 4 * ((checked_max_len + 2) // 3)
    if len(b64_str) > max_b64_chars:
        raise ValueError(
            f"{context}.base64_ascii length ({len(b64_str)}) exceeds engineering bound {max_b64_chars}."
        )
    if _CANONICAL_BASE64_RE.fullmatch(b64_str) is None:
        raise ValueError(
            f"{context}.base64_ascii is not valid padded standard ASCII base64."
        )
    try:
        decoded = base64.b64decode(b64_str.encode("ascii"), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(
            f"{context}.base64_ascii failed strict base64 decoding: {exc}."
        ) from exc

    if base64.b64encode(decoded).decode("ascii") != b64_str:
        raise ValueError(
            f"{context}.base64_ascii is non-canonical base64 (non-zero trailing pad bits or non-canonical representation)."
        )
    if len(decoded) != byte_length:
        raise ValueError(
            f"{context}.byte_length mismatch: declared {byte_length}, decoded {len(decoded)} bytes."
        )
    actual_sha = sha256_bytes(
        decoded,
        field_name=context,
        allow_empty=(checked_min_len == 0),
    )
    if actual_sha != raw_sha:
        raise ValueError(
            f"{context} decoded bytes SHA-256 mismatch: decoded {actual_sha} != declared {raw_sha}."
        )
    return decoded


def encode_packaged_mmseqs2_evidence_bundle(
    evidence_bundle: Mapping[str, Any],
) -> dict[str, Any]:
    """Encode an in-memory MMseqs2 evidence bundle into a JSON-serializable packaging carrier document."""
    ctx = "mmseqs2_evidence_bundle"
    if not isinstance(evidence_bundle, Mapping):
        raise ValueError(
            f"{ctx} must be a Mapping, got {type(evidence_bundle).__name__}."
        )
    assert_no_forged_status_claims(evidence_bundle, context=ctx)

    unknown_top = (
        set(evidence_bundle.keys())
        - _PACKAGED_MMSEQS2_SOURCE_BUNDLE_REQUIRED_KEYS
    )
    if unknown_top:
        raise ValueError(
            f"Unsupported top-level keys in {ctx}: {sorted(unknown_top)}."
        )
    missing_top = _PACKAGED_MMSEQS2_SOURCE_BUNDLE_REQUIRED_KEYS - set(
        evidence_bundle.keys()
    )
    if missing_top:
        raise ValueError(
            f"Missing required top-level keys in {ctx}: {sorted(missing_top)}."
        )
    if evidence_bundle.get("schema") != MMSEQS2_EVIDENCE_BUNDLE_SCHEMA:
        raise ValueError(
            f"{ctx}.schema must be {MMSEQS2_EVIDENCE_BUNDLE_SCHEMA!r}, "
            f"got {evidence_bundle.get('schema')!r}."
        )

    bundle_plan_sha = validate_sha256(
        evidence_bundle.get("dedup_pair_plan_receipt_sha256"),
        field_name=f"{ctx}.dedup_pair_plan_receipt_sha256",
    )
    bundle_synth = validate_strict_bool(
        evidence_bundle.get("synthetic_fixture"),
        field_name=f"{ctx}.synthetic_fixture",
    )
    raw_invocations = evidence_bundle.get("invocations")
    if isinstance(raw_invocations, tuple):
        raise ValueError(
            f"{ctx}.invocations must be a list, not tuple (packaging carrier forbids silent tuple-to-list coercion)."
        )
    if (
        not isinstance(raw_invocations, list)
        or len(raw_invocations) > MAX_MMSEQS2_INVOCATIONS
    ):
        raise ValueError(
            f"{ctx}.invocations must be a list of 0..{MAX_MMSEQS2_INVOCATIONS} invocation mappings."
        )

    packaged_invocations: list[dict[str, Any]] = []
    serializable_invocations_for_digest: list[dict[str, Any]] = []

    for idx, inv in enumerate(raw_invocations):
        inv_ctx = f"{ctx}.invocations[{idx}]"
        if not isinstance(inv, Mapping):
            raise ValueError(f"{inv_ctx} must be a Mapping.")
        assert_no_forged_status_claims(inv, context=inv_ctx)

        unknown_inv = (
            set(inv.keys()) - _PACKAGED_MMSEQS2_SOURCE_INVOCATION_ALLOWED_KEYS
        )
        if unknown_inv:
            raise ValueError(
                f"Unsupported keys in {inv_ctx}: {sorted(unknown_inv)}."
            )
        missing_inv = _PACKAGED_MMSEQS2_SOURCE_INVOCATION_REQUIRED_KEYS - set(
            inv.keys()
        )
        if missing_inv:
            raise ValueError(
                f"Missing required keys in {inv_ctx}: {sorted(missing_inv)}."
            )

        raw_tsv_sha = validate_sha256(
            inv.get("raw_tsv_sha256"), field_name=f"{inv_ctx}.raw_tsv_sha256"
        )
        conv_prov = inv.get("conversion_command_provenance")
        if not isinstance(conv_prov, Mapping):
            raise ValueError(
                f"{inv_ctx}.conversion_command_provenance must be a Mapping."
            )
        conv_comp = conv_prov.get("completion_receipt")
        if not isinstance(conv_comp, Mapping):
            raise ValueError(
                f"{inv_ctx}.conversion_command_provenance.completion_receipt must be a Mapping."
            )
        conv_completed = validate_strict_bool(
            conv_comp.get("completed"),
            field_name=f"{inv_ctx}.conversion_command_provenance.completion_receipt.completed",
        )
        raw_out_tsv_sha = conv_comp.get("output_tsv_sha256")
        if conv_completed or raw_out_tsv_sha is not None:
            out_tsv_sha = validate_sha256(
                raw_out_tsv_sha,
                field_name=f"{inv_ctx}.conversion_command_provenance.completion_receipt.output_tsv_sha256",
            )
            if out_tsv_sha != raw_tsv_sha:
                raise ValueError(
                    f"{inv_ctx}.conversion_command_provenance.completion_receipt.output_tsv_sha256 "
                    f"({out_tsv_sha}) does not match raw_tsv_sha256 ({raw_tsv_sha})."
                )

        carrier = encode_packaged_raw_bytes_carrier(
            inv.get("raw_tsv_bytes"),
            expected_field_name="raw_tsv_bytes",
            expected_sha256=raw_tsv_sha,
            min_byte_length=0,
            max_byte_length=MAX_MMSEQS2_TSV_RAW_BYTES,
            context=f"{inv_ctx}.raw_tsv_bytes",
        )
        inv_without_bytes = {
            k: copy.deepcopy(v) for k, v in inv.items() if k != "raw_tsv_bytes"
        }
        _assert_no_raw_bytes_anywhere(inv_without_bytes, context=inv_ctx)

        serializable_invocations_for_digest.append(inv_without_bytes)
        packaged_invocations.append(
            {
                **copy.deepcopy(inv_without_bytes),
                "raw_tsv_bytes_carrier": carrier,
            }
        )

    evidence_bundle_sha256 = canonical_json_sha256(
        {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": bundle_plan_sha,
            "synthetic_fixture": bundle_synth,
            "invocations": serializable_invocations_for_digest,
        }
    )
    packaged_doc = stamp_result_free_receipt(
        {
            "schema": PACKAGED_MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "embedded_schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": bundle_plan_sha,
            "evidence_bundle_sha256": evidence_bundle_sha256,
            "synthetic_fixture": bundle_synth,
            "invocation_count": len(packaged_invocations),
            "invocations": packaged_invocations,
        }
    )
    packaged_doc["packaged_mmseqs2_evidence_bundle_sha256"] = (
        canonical_json_sha256(packaged_doc)
    )
    return packaged_doc


def decode_packaged_mmseqs2_evidence_bundle(
    packaged_payload: bytes | Mapping[str, Any],
) -> dict[str, Any]:
    """Decode and strictly verify a packaged MMseqs2 evidence bundle back to its exact in-memory contract structure."""
    ctx = "packaged_mmseqs2_evidence_bundle"
    if isinstance(packaged_payload, bytes):
        parsed = parse_strict_json_bytes(packaged_payload, field_name=ctx)
        if packaged_payload != canonical_json_bytes(parsed):
            raise ValueError(
                f"{ctx} raw bytes must be canonical UTF-8 JSON bytes (sorted keys, compact separators)."
            )
    elif isinstance(packaged_payload, Mapping):
        assert_no_forged_status_claims(packaged_payload, context=ctx)
        _assert_no_raw_bytes_anywhere(packaged_payload, context=ctx)
        parsed = parse_strict_json_bytes(
            canonical_json_bytes(packaged_payload), field_name=ctx
        )
    else:
        raise ValueError(
            f"{ctx} must be canonical UTF-8 JSON bytes or a Mapping, "
            f"got {type(packaged_payload).__name__}."
        )

    assert_no_forged_status_claims(parsed, context=ctx)
    unknown_top = set(parsed.keys()) - _PACKAGED_MMSEQS2_BUNDLE_REQUIRED_KEYS
    if unknown_top:
        raise ValueError(
            f"Unsupported top-level keys in {ctx}: {sorted(unknown_top)}."
        )
    missing_top = _PACKAGED_MMSEQS2_BUNDLE_REQUIRED_KEYS - set(parsed.keys())
    if missing_top:
        raise ValueError(
            f"Missing required top-level keys in {ctx}: {sorted(missing_top)}."
        )

    if parsed.get("schema") != PACKAGED_MMSEQS2_EVIDENCE_BUNDLE_SCHEMA:
        raise ValueError(
            f"{ctx}.schema must be {PACKAGED_MMSEQS2_EVIDENCE_BUNDLE_SCHEMA!r}, "
            f"got {parsed.get('schema')!r}."
        )
    if parsed.get("embedded_schema") != MMSEQS2_EVIDENCE_BUNDLE_SCHEMA:
        raise ValueError(
            f"{ctx}.embedded_schema must be {MMSEQS2_EVIDENCE_BUNDLE_SCHEMA!r}, "
            f"got {parsed.get('embedded_schema')!r}."
        )
    _validate_packaged_result_free_status_fields(parsed, context=ctx)

    declared_self_sha = validate_sha256(
        parsed.get("packaged_mmseqs2_evidence_bundle_sha256"),
        field_name=f"{ctx}.packaged_mmseqs2_evidence_bundle_sha256",
    )
    without_self_sha = {
        k: v
        for k, v in parsed.items()
        if k != "packaged_mmseqs2_evidence_bundle_sha256"
    }
    recomputed_self_sha = canonical_json_sha256(without_self_sha)
    if declared_self_sha != recomputed_self_sha:
        raise ValueError(
            f"{ctx}.packaged_mmseqs2_evidence_bundle_sha256 mismatch: declared "
            f"{declared_self_sha} != recomputed {recomputed_self_sha}."
        )

    bundle_plan_sha = validate_sha256(
        parsed.get("dedup_pair_plan_receipt_sha256"),
        field_name=f"{ctx}.dedup_pair_plan_receipt_sha256",
    )
    declared_ev_bundle_sha = validate_sha256(
        parsed.get("evidence_bundle_sha256"),
        field_name=f"{ctx}.evidence_bundle_sha256",
    )
    bundle_synth = validate_strict_bool(
        parsed.get("synthetic_fixture"),
        field_name=f"{ctx}.synthetic_fixture",
    )
    inv_count = validate_strict_int(
        parsed.get("invocation_count"),
        field_name=f"{ctx}.invocation_count",
        min_value=0,
        max_value=MAX_MMSEQS2_INVOCATIONS,
    )
    raw_invocations = parsed.get("invocations")
    if not isinstance(raw_invocations, list) or len(raw_invocations) != inv_count:
        raise ValueError(
            f"{ctx}.invocations must be a list of length invocation_count ({inv_count})."
        )

    decoded_invocations: list[dict[str, Any]] = []
    serializable_invocations_for_digest: list[dict[str, Any]] = []

    for idx, pkg_inv in enumerate(raw_invocations):
        inv_ctx = f"{ctx}.invocations[{idx}]"
        if not isinstance(pkg_inv, Mapping):
            raise ValueError(f"{inv_ctx} must be a Mapping.")
        assert_no_forged_status_claims(pkg_inv, context=inv_ctx)

        if "raw_tsv_bytes" in pkg_inv:
            raise ValueError(
                f"{inv_ctx} must use 'raw_tsv_bytes_carrier', not unencoded 'raw_tsv_bytes'."
            )
        unknown_inv = (
            set(pkg_inv.keys())
            - _PACKAGED_MMSEQS2_CARRIER_INVOCATION_ALLOWED_KEYS
        )
        if unknown_inv:
            raise ValueError(
                f"Unsupported keys in {inv_ctx}: {sorted(unknown_inv)}."
            )
        missing_inv = (
            _PACKAGED_MMSEQS2_CARRIER_INVOCATION_REQUIRED_KEYS
            - set(pkg_inv.keys())
        )
        if missing_inv:
            raise ValueError(
                f"Missing required keys in {inv_ctx}: {sorted(missing_inv)}."
            )

        raw_tsv_sha = validate_sha256(
            pkg_inv.get("raw_tsv_sha256"),
            field_name=f"{inv_ctx}.raw_tsv_sha256",
        )
        conv_prov = pkg_inv.get("conversion_command_provenance")
        if not isinstance(conv_prov, Mapping):
            raise ValueError(
                f"{inv_ctx}.conversion_command_provenance must be a Mapping."
            )
        conv_comp = conv_prov.get("completion_receipt")
        if not isinstance(conv_comp, Mapping):
            raise ValueError(
                f"{inv_ctx}.conversion_command_provenance.completion_receipt must be a Mapping."
            )
        conv_completed = validate_strict_bool(
            conv_comp.get("completed"),
            field_name=f"{inv_ctx}.conversion_command_provenance.completion_receipt.completed",
        )
        raw_out_tsv_sha = conv_comp.get("output_tsv_sha256")
        if conv_completed or raw_out_tsv_sha is not None:
            out_tsv_sha = validate_sha256(
                raw_out_tsv_sha,
                field_name=f"{inv_ctx}.conversion_command_provenance.completion_receipt.output_tsv_sha256",
            )
            if out_tsv_sha != raw_tsv_sha:
                raise ValueError(
                    f"{inv_ctx}.conversion_command_provenance.completion_receipt.output_tsv_sha256 "
                    f"({out_tsv_sha}) does not match raw_tsv_sha256 ({raw_tsv_sha})."
                )

        decoded_tsv_bytes = decode_packaged_raw_bytes_carrier(
            pkg_inv.get("raw_tsv_bytes_carrier"),
            expected_field_name="raw_tsv_bytes",
            expected_sha256=raw_tsv_sha,
            min_byte_length=0,
            max_byte_length=MAX_MMSEQS2_TSV_RAW_BYTES,
            context=f"{inv_ctx}.raw_tsv_bytes_carrier",
        )
        inv_without_bytes = {
            k: copy.deepcopy(v)
            for k, v in pkg_inv.items()
            if k != "raw_tsv_bytes_carrier"
        }
        _assert_no_raw_bytes_anywhere(inv_without_bytes, context=inv_ctx)

        serializable_invocations_for_digest.append(inv_without_bytes)
        decoded_invocations.append(
            {
                **copy.deepcopy(inv_without_bytes),
                "raw_tsv_bytes": decoded_tsv_bytes,
            }
        )

    recomputed_ev_bundle_sha = canonical_json_sha256(
        {
            "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": bundle_plan_sha,
            "synthetic_fixture": bundle_synth,
            "invocations": serializable_invocations_for_digest,
        }
    )
    if recomputed_ev_bundle_sha != declared_ev_bundle_sha:
        raise ValueError(
            f"{ctx}.evidence_bundle_sha256 mismatch: declared {declared_ev_bundle_sha} "
            f"!= recomputed {recomputed_ev_bundle_sha}."
        )

    return {
        "schema": MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
        "dedup_pair_plan_receipt_sha256": bundle_plan_sha,
        "synthetic_fixture": bundle_synth,
        "invocations": decoded_invocations,
    }


def encode_packaged_usalign_comparison_evidences(
    comparison_evidences: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Encode in-memory US-align comparison evidence records into a JSON-serializable packaging carrier document."""
    ctx = "usalign_comparison_evidences"
    if isinstance(comparison_evidences, tuple):
        raise ValueError(
            f"{ctx} must be a list, not tuple (packaging carrier forbids silent tuple-to-list coercion)."
        )
    if (
        not isinstance(comparison_evidences, list)
        or len(comparison_evidences) == 0
    ):
        raise ValueError(
            f"{ctx} must be a non-empty list of US-align comparison evidence mappings."
        )

    shared_plan_sha: str | None = None
    shared_synth: bool | None = None
    packaged_evidences: list[dict[str, Any]] = []

    for idx, ev in enumerate(comparison_evidences):
        ev_ctx = f"{ctx}[{idx}]"
        if not isinstance(ev, Mapping):
            raise ValueError(f"{ev_ctx} must be a Mapping.")
        assert_no_forged_status_claims(ev, context=ev_ctx)

        unknown_ev = (
            set(ev.keys()) - _PACKAGED_USALIGN_SOURCE_EVIDENCE_REQUIRED_KEYS
        )
        if unknown_ev:
            raise ValueError(
                f"Unsupported keys in {ev_ctx}: {sorted(unknown_ev)}."
            )
        missing_ev = _PACKAGED_USALIGN_SOURCE_EVIDENCE_REQUIRED_KEYS - set(
            ev.keys()
        )
        if missing_ev:
            raise ValueError(
                f"Missing required keys in {ev_ctx}: {sorted(missing_ev)}."
            )

        if ev.get("schema") != USALIGN_COMPARISON_EVIDENCE_SCHEMA:
            raise ValueError(
                f"{ev_ctx}.schema must be {USALIGN_COMPARISON_EVIDENCE_SCHEMA!r}, "
                f"got {ev.get('schema')!r}."
            )
        ev_plan_sha = validate_sha256(
            ev.get("dedup_pair_plan_receipt_sha256"),
            field_name=f"{ev_ctx}.dedup_pair_plan_receipt_sha256",
        )
        ev_synth = validate_strict_bool(
            ev.get("synthetic_fixture"),
            field_name=f"{ev_ctx}.synthetic_fixture",
        )
        if shared_plan_sha is None:
            shared_plan_sha = ev_plan_sha
            shared_synth = ev_synth
        else:
            if ev_plan_sha != shared_plan_sha:
                raise ValueError(
                    f"{ev_ctx}.dedup_pair_plan_receipt_sha256 ({ev_plan_sha}) disagrees with "
                    f"earlier item ({shared_plan_sha})."
                )
            if ev_synth != shared_synth:
                raise ValueError(
                    f"{ev_ctx}.synthetic_fixture ({ev_synth}) disagrees with earlier item ({shared_synth})."
                )

        raw_out_sha = validate_sha256(
            ev.get("raw_output_sha256"),
            field_name=f"{ev_ctx}.raw_output_sha256",
        )
        cmd_prov = ev.get("command_provenance")
        if not isinstance(cmd_prov, Mapping):
            raise ValueError(f"{ev_ctx}.command_provenance must be a Mapping.")
        comp_rec = cmd_prov.get("completion_receipt")
        if not isinstance(comp_rec, Mapping):
            raise ValueError(
                f"{ev_ctx}.command_provenance.completion_receipt must be a Mapping."
            )
        cmd_completed = validate_strict_bool(
            comp_rec.get("completed"),
            field_name=f"{ev_ctx}.command_provenance.completion_receipt.completed",
        )
        comp_raw_sha_val = comp_rec.get("raw_output_sha256")
        if cmd_completed or comp_raw_sha_val is not None:
            comp_raw_sha = validate_sha256(
                comp_raw_sha_val,
                field_name=f"{ev_ctx}.command_provenance.completion_receipt.raw_output_sha256",
            )
            if comp_raw_sha != raw_out_sha:
                raise ValueError(
                    f"{ev_ctx}.command_provenance.completion_receipt.raw_output_sha256 "
                    f"({comp_raw_sha}) does not match raw_output_sha256 ({raw_out_sha})."
                )

        carrier = encode_packaged_raw_bytes_carrier(
            ev.get("raw_output_bytes"),
            expected_field_name="raw_output_bytes",
            expected_sha256=raw_out_sha,
            min_byte_length=1,
            max_byte_length=MAX_USALIGN_RAW_OUTPUT_BYTES,
            context=f"{ev_ctx}.raw_output_bytes",
        )
        ev_without_bytes = {
            k: copy.deepcopy(v)
            for k, v in ev.items()
            if k != "raw_output_bytes"
        }
        _assert_no_raw_bytes_anywhere(ev_without_bytes, context=ev_ctx)

        comparison_evidence_sha256 = canonical_json_sha256(ev_without_bytes)
        packaged_evidences.append(
            {
                **ev_without_bytes,
                "comparison_evidence_sha256": comparison_evidence_sha256,
                "raw_output_bytes_carrier": carrier,
            }
        )

    assert shared_plan_sha is not None and shared_synth is not None
    packaged_doc = stamp_result_free_receipt(
        {
            "schema": PACKAGED_BOUNDED_USALIGN_EVIDENCES_SCHEMA,
            "embedded_schema": USALIGN_COMPARISON_EVIDENCE_SCHEMA,
            "dedup_pair_plan_receipt_sha256": shared_plan_sha,
            "synthetic_fixture": shared_synth,
            "comparison_count": len(packaged_evidences),
            "usalign_comparison_evidences": packaged_evidences,
        }
    )
    packaged_doc["packaged_bounded_usalign_evidences_sha256"] = (
        canonical_json_sha256(packaged_doc)
    )
    return packaged_doc


def decode_packaged_usalign_comparison_evidences(
    packaged_payload: bytes | Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Decode and strictly verify packaged US-align comparison evidences back to their exact in-memory contract list."""
    ctx = "packaged_bounded_usalign_evidences"
    if isinstance(packaged_payload, bytes):
        parsed = parse_strict_json_bytes(packaged_payload, field_name=ctx)
        if packaged_payload != canonical_json_bytes(parsed):
            raise ValueError(
                f"{ctx} raw bytes must be canonical UTF-8 JSON bytes (sorted keys, compact separators)."
            )
    elif isinstance(packaged_payload, Mapping):
        assert_no_forged_status_claims(packaged_payload, context=ctx)
        _assert_no_raw_bytes_anywhere(packaged_payload, context=ctx)
        parsed = parse_strict_json_bytes(
            canonical_json_bytes(packaged_payload), field_name=ctx
        )
    else:
        raise ValueError(
            f"{ctx} must be canonical UTF-8 JSON bytes or a Mapping, "
            f"got {type(packaged_payload).__name__}."
        )

    assert_no_forged_status_claims(parsed, context=ctx)
    unknown_top = set(parsed.keys()) - _PACKAGED_USALIGN_BUNDLE_REQUIRED_KEYS
    if unknown_top:
        raise ValueError(
            f"Unsupported top-level keys in {ctx}: {sorted(unknown_top)}."
        )
    missing_top = _PACKAGED_USALIGN_BUNDLE_REQUIRED_KEYS - set(parsed.keys())
    if missing_top:
        raise ValueError(
            f"Missing required top-level keys in {ctx}: {sorted(missing_top)}."
        )

    if parsed.get("schema") != PACKAGED_BOUNDED_USALIGN_EVIDENCES_SCHEMA:
        raise ValueError(
            f"{ctx}.schema must be {PACKAGED_BOUNDED_USALIGN_EVIDENCES_SCHEMA!r}, "
            f"got {parsed.get('schema')!r}."
        )
    if parsed.get("embedded_schema") != USALIGN_COMPARISON_EVIDENCE_SCHEMA:
        raise ValueError(
            f"{ctx}.embedded_schema must be {USALIGN_COMPARISON_EVIDENCE_SCHEMA!r}, "
            f"got {parsed.get('embedded_schema')!r}."
        )
    _validate_packaged_result_free_status_fields(parsed, context=ctx)

    declared_self_sha = validate_sha256(
        parsed.get("packaged_bounded_usalign_evidences_sha256"),
        field_name=f"{ctx}.packaged_bounded_usalign_evidences_sha256",
    )
    without_self_sha = {
        k: v
        for k, v in parsed.items()
        if k != "packaged_bounded_usalign_evidences_sha256"
    }
    recomputed_self_sha = canonical_json_sha256(without_self_sha)
    if declared_self_sha != recomputed_self_sha:
        raise ValueError(
            f"{ctx}.packaged_bounded_usalign_evidences_sha256 mismatch: declared "
            f"{declared_self_sha} != recomputed {recomputed_self_sha}."
        )

    shared_plan_sha = validate_sha256(
        parsed.get("dedup_pair_plan_receipt_sha256"),
        field_name=f"{ctx}.dedup_pair_plan_receipt_sha256",
    )
    shared_synth = validate_strict_bool(
        parsed.get("synthetic_fixture"),
        field_name=f"{ctx}.synthetic_fixture",
    )
    comp_count = validate_strict_int(
        parsed.get("comparison_count"),
        field_name=f"{ctx}.comparison_count",
        min_value=1,
    )
    raw_evidences = parsed.get("usalign_comparison_evidences")
    if not isinstance(raw_evidences, list) or len(raw_evidences) != comp_count:
        raise ValueError(
            f"{ctx}.usalign_comparison_evidences must be a list of length comparison_count ({comp_count})."
        )

    decoded_evidences: list[dict[str, Any]] = []
    for idx, pkg_ev in enumerate(raw_evidences):
        ev_ctx = f"{ctx}.usalign_comparison_evidences[{idx}]"
        if not isinstance(pkg_ev, Mapping):
            raise ValueError(f"{ev_ctx} must be a Mapping.")
        assert_no_forged_status_claims(pkg_ev, context=ev_ctx)

        if "raw_output_bytes" in pkg_ev:
            raise ValueError(
                f"{ev_ctx} must use 'raw_output_bytes_carrier', not unencoded 'raw_output_bytes'."
            )
        unknown_ev = (
            set(pkg_ev.keys())
            - _PACKAGED_USALIGN_CARRIER_EVIDENCE_REQUIRED_KEYS
        )
        if unknown_ev:
            raise ValueError(
                f"Unsupported keys in {ev_ctx}: {sorted(unknown_ev)}."
            )
        missing_ev = _PACKAGED_USALIGN_CARRIER_EVIDENCE_REQUIRED_KEYS - set(
            pkg_ev.keys()
        )
        if missing_ev:
            raise ValueError(
                f"Missing required keys in {ev_ctx}: {sorted(missing_ev)}."
            )

        if pkg_ev.get("schema") != USALIGN_COMPARISON_EVIDENCE_SCHEMA:
            raise ValueError(
                f"{ev_ctx}.schema must be {USALIGN_COMPARISON_EVIDENCE_SCHEMA!r}, "
                f"got {pkg_ev.get('schema')!r}."
            )
        ev_plan_sha = validate_sha256(
            pkg_ev.get("dedup_pair_plan_receipt_sha256"),
            field_name=f"{ev_ctx}.dedup_pair_plan_receipt_sha256",
        )
        if ev_plan_sha != shared_plan_sha:
            raise ValueError(
                f"{ev_ctx}.dedup_pair_plan_receipt_sha256 ({ev_plan_sha}) does not match "
                f"bundle dedup_pair_plan_receipt_sha256 ({shared_plan_sha})."
            )
        ev_synth = validate_strict_bool(
            pkg_ev.get("synthetic_fixture"),
            field_name=f"{ev_ctx}.synthetic_fixture",
        )
        if ev_synth != shared_synth:
            raise ValueError(
                f"{ev_ctx}.synthetic_fixture ({ev_synth}) does not match "
                f"bundle synthetic_fixture ({shared_synth})."
            )

        raw_out_sha = validate_sha256(
            pkg_ev.get("raw_output_sha256"),
            field_name=f"{ev_ctx}.raw_output_sha256",
        )
        declared_ev_sha = validate_sha256(
            pkg_ev.get("comparison_evidence_sha256"),
            field_name=f"{ev_ctx}.comparison_evidence_sha256",
        )
        cmd_prov = pkg_ev.get("command_provenance")
        if not isinstance(cmd_prov, Mapping):
            raise ValueError(f"{ev_ctx}.command_provenance must be a Mapping.")
        comp_rec = cmd_prov.get("completion_receipt")
        if not isinstance(comp_rec, Mapping):
            raise ValueError(
                f"{ev_ctx}.command_provenance.completion_receipt must be a Mapping."
            )
        cmd_completed = validate_strict_bool(
            comp_rec.get("completed"),
            field_name=f"{ev_ctx}.command_provenance.completion_receipt.completed",
        )
        comp_raw_sha_val = comp_rec.get("raw_output_sha256")
        if cmd_completed or comp_raw_sha_val is not None:
            comp_raw_sha = validate_sha256(
                comp_raw_sha_val,
                field_name=f"{ev_ctx}.command_provenance.completion_receipt.raw_output_sha256",
            )
            if comp_raw_sha != raw_out_sha:
                raise ValueError(
                    f"{ev_ctx}.command_provenance.completion_receipt.raw_output_sha256 "
                    f"({comp_raw_sha}) does not match raw_output_sha256 ({raw_out_sha})."
                )

        decoded_raw_bytes = decode_packaged_raw_bytes_carrier(
            pkg_ev.get("raw_output_bytes_carrier"),
            expected_field_name="raw_output_bytes",
            expected_sha256=raw_out_sha,
            min_byte_length=1,
            max_byte_length=MAX_USALIGN_RAW_OUTPUT_BYTES,
            context=f"{ev_ctx}.raw_output_bytes_carrier",
        )
        ev_without_bytes = {
            k: copy.deepcopy(v)
            for k, v in pkg_ev.items()
            if k
            not in {
                "raw_output_bytes_carrier",
                "comparison_evidence_sha256",
            }
        }
        _assert_no_raw_bytes_anywhere(ev_without_bytes, context=ev_ctx)

        recomputed_ev_sha = canonical_json_sha256(ev_without_bytes)
        if recomputed_ev_sha != declared_ev_sha:
            raise ValueError(
                f"{ev_ctx}.comparison_evidence_sha256 mismatch: declared {declared_ev_sha} "
                f"!= recomputed {recomputed_ev_sha}."
            )
        decoded_evidences.append(
            {
                **ev_without_bytes,
                "raw_output_bytes": decoded_raw_bytes,
            }
        )

    return decoded_evidences


# ---------------------------------------------------------------------------
# 3. R_sleep Partition Plans, Physical Derivatives, Controls, and Audits
# ---------------------------------------------------------------------------


@lru_cache(maxsize=64)
def _cached_target_rsleep_bundle_for_fingerprint(
    target_index: int, source_pins_sha256: str
) -> dict[str, Any]:
    checked_sha = validate_sha256(
        source_pins_sha256, field_name="source_pins_sha256"
    )
    if checked_sha != _LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256:
        raise ValueError(
            f"R_sleep cache fingerprint ({checked_sha}) does not match loaded "
            f"implementation fingerprint ({_LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256}); "
            f"restart/reimport is required to accept a changed implementation."
        )
    pool = build_synthetic_stage3_source_pool()
    tup = pool["targets"][target_index - 1]
    tid = tup["target_id"]
    sel = tup["mtz_selectors"]
    parent_mtz_bytes = tup["mtz_bytes"]
    parent_mtz_sha256 = tup["parent_mtz_sha256"]

    plan = plan_rsleep_partition(
        parent_mtz_bytes,
        expected_parent_mtz_sha256=parent_mtz_sha256,
        input_labels=(
            sel["f_label"],
            sel["sigf_label"],
            sel["free_flag_label"],
        ),
        flag_values=sel["valid_flag_set"],
        free_value=sel["test_flag_value"],
        synthetic_fixture=True,
    )
    if plan["physical_derivative_created"] is not False:
        raise ValueError(
            f"{tid}: plan_receipt.physical_derivative_created must remain False."
        )

    tx = transform_rsleep_mtz_derivative(
        parent_mtz_bytes,
        plan,
        expected_parent_mtz_sha256=parent_mtz_sha256,
    )
    deriv_bytes = tx["common_analysis_derivative_bytes"]
    ctrl_bytes = tx["hygiene_matched_pre_rsleep_control_bytes"]
    manifest = tx["transformation_manifest"]
    audit_rec = audit_rsleep_mtz_derivative(
        parent_mtz_bytes,
        deriv_bytes,
        ctrl_bytes,
        plan_receipt=plan,
        expected_parent_mtz_sha256=parent_mtz_sha256,
        transformation_manifest=manifest,
    )
    verified_manifest = verify_rsleep_transformation_manifest(
        manifest,
        parent_mtz_bytes=parent_mtz_bytes,
        common_analysis_derivative_bytes=deriv_bytes,
        hygiene_matched_pre_rsleep_control_bytes=ctrl_bytes,
        plan_receipt=plan,
        expected_parent_mtz_sha256=parent_mtz_sha256,
    )
    if verified_manifest != manifest:
        raise ValueError(
            f"{tid}: verify_rsleep_transformation_manifest disagreed with transformation_manifest."
        )
    return {
        "target_id": tid,
        "tier_id": tup["tier_id"],
        "include_ancillary_mtz_columns": bool(
            tup["include_ancillary_mtz_columns"]
        ),
        "parent_mtz_bytes": parent_mtz_bytes,
        "parent_mtz_sha256": parent_mtz_sha256,
        "common_analysis_derivative_bytes": deriv_bytes,
        "common_analysis_derivative_mtz_sha256": manifest[
            "common_analysis_derivative_mtz_sha256"
        ],
        "hygiene_matched_pre_rsleep_control_bytes": ctrl_bytes,
        "hygiene_matched_pre_rsleep_control_mtz_sha256": manifest[
            "hygiene_matched_pre_rsleep_control_mtz_sha256"
        ],
        "effective_hygienic_pre_rsleep_reference_mtz_sha256": manifest[
            "effective_hygienic_pre_rsleep_reference_mtz_sha256"
        ],
        "plan_receipt": plan,
        "audit_receipt": audit_rec,
        "transformation_manifest": manifest,
    }


def _cached_target_rsleep_bundle(target_index: int) -> dict[str, Any]:
    current_pins = _collect_stage3_source_pins(REPO_ROOT)
    current_sha = canonical_json_sha256(current_pins)
    return _cached_target_rsleep_bundle_for_fingerprint(
        target_index, current_sha
    )


_cached_target_rsleep_bundle.cache_clear = (  # type: ignore[attr-defined]
    _cached_target_rsleep_bundle_for_fingerprint.cache_clear
)
_cached_target_rsleep_bundle.cache_info = (  # type: ignore[attr-defined]
    _cached_target_rsleep_bundle_for_fingerprint.cache_info
)


def assemble_stage3_rsleep_contracts(
    pool: Mapping[str, Any] | None = None,
    *,
    intake_assembly: Mapping[str, Any] | None = None,
    target_ids: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Materialize R_sleep plans, physical derivatives, controls, audits, and manifests."""
    active_pool = (
        build_synthetic_stage3_source_pool()
        if pool is None
        else pool
    )
    active_intake = (
        assemble_stage3_intake_and_quota_contracts(active_pool)
        if intake_assembly is None
        else intake_assembly
    )
    targets_by_id = active_pool["targets_by_id"]
    selected_tids = (
        [t["target_id"] for t in active_pool["targets"]]
        if target_ids is None
        else [str(tid) for tid in target_ids]
    )

    by_target_id: dict[str, dict[str, Any]] = {}
    ordered_bundles: list[dict[str, Any]] = []
    ancillary_target_ids: list[str] = []
    already_hygienic_target_ids: list[str] = []

    for tid in selected_tids:
        if tid not in targets_by_id:
            raise ValueError(f"Unknown target_id {tid!r} for R_sleep assembly.")
        tup = targets_by_id[tid]
        intake_rec = active_intake["candidate_receipts_by_target_id"][tid]
        if tup["parent_mtz_sha256"] != intake_rec["parent_mtz_sha256"]:
            raise ValueError(
                f"{tid}: pool parent_mtz_sha256 disagrees with intake receipt."
            )

        if pool is None:
            bundle = copy.deepcopy(
                _cached_target_rsleep_bundle(int(tup["target_index"]))
            )
        else:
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
            tx = transform_rsleep_mtz_derivative(
                tup["mtz_bytes"],
                plan,
                expected_parent_mtz_sha256=tup["parent_mtz_sha256"],
            )
            manifest = tx["transformation_manifest"]
            audit_rec = audit_rsleep_mtz_derivative(
                tup["mtz_bytes"],
                tx["common_analysis_derivative_bytes"],
                tx["hygiene_matched_pre_rsleep_control_bytes"],
                plan_receipt=plan,
                expected_parent_mtz_sha256=tup["parent_mtz_sha256"],
                transformation_manifest=manifest,
            )
            verify_rsleep_transformation_manifest(
                manifest,
                parent_mtz_bytes=tup["mtz_bytes"],
                common_analysis_derivative_bytes=tx[
                    "common_analysis_derivative_bytes"
                ],
                hygiene_matched_pre_rsleep_control_bytes=tx[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                plan_receipt=plan,
                expected_parent_mtz_sha256=tup["parent_mtz_sha256"],
            )
            bundle = {
                "target_id": tid,
                "tier_id": tup["tier_id"],
                "include_ancillary_mtz_columns": bool(
                    tup["include_ancillary_mtz_columns"]
                ),
                "parent_mtz_bytes": tup["mtz_bytes"],
                "parent_mtz_sha256": tup["parent_mtz_sha256"],
                "common_analysis_derivative_bytes": tx[
                    "common_analysis_derivative_bytes"
                ],
                "common_analysis_derivative_mtz_sha256": manifest[
                    "common_analysis_derivative_mtz_sha256"
                ],
                "hygiene_matched_pre_rsleep_control_bytes": tx[
                    "hygiene_matched_pre_rsleep_control_bytes"
                ],
                "hygiene_matched_pre_rsleep_control_mtz_sha256": manifest[
                    "hygiene_matched_pre_rsleep_control_mtz_sha256"
                ],
                "effective_hygienic_pre_rsleep_reference_mtz_sha256": manifest[
                    "effective_hygienic_pre_rsleep_reference_mtz_sha256"
                ],
                "plan_receipt": plan,
                "audit_receipt": audit_rec,
                "transformation_manifest": manifest,
            }

        if bundle["transformation_manifest"]["parent_already_hygienic"]:
            already_hygienic_target_ids.append(tid)
        else:
            ancillary_target_ids.append(tid)

        by_target_id[tid] = bundle
        ordered_bundles.append(bundle)

    if not ancillary_target_ids:
        raise ValueError(
            "R_sleep assembly must include at least one ancillary-column hygiene target."
        )

    summary_receipt = stamp_result_free_receipt(
        {
            "schema": STAGE3_RSLEEP_ASSEMBLY_SCHEMA,
            "synthetic_fixture": True,
            "materialized_target_count": len(ordered_bundles),
            "materialized_target_ids": selected_tids,
            "ancillary_hygiene_target_ids": ancillary_target_ids,
            "already_hygienic_target_ids": already_hygienic_target_ids,
            "transformation_manifest_sha256_by_target": {
                b["target_id"]: b["transformation_manifest"][
                    "transformation_manifest_sha256"
                ]
                for b in ordered_bundles
            },
        }
    )
    summary_receipt["rsleep_assembly_sha256"] = canonical_json_sha256(
        summary_receipt
    )
    return {
        "schema": STAGE3_RSLEEP_ASSEMBLY_SCHEMA,
        "synthetic_fixture": True,
        "targets": ordered_bundles,
        "targets_by_id": by_target_id,
        "ancillary_hygiene_target_ids": ancillary_target_ids,
        "already_hygienic_target_ids": already_hygienic_target_ids,
        "summary_receipt": summary_receipt,
        **{
            k: summary_receipt[k]
            for k in (
                "registration_status",
                "held_out_enrolled",
                "frozen_result_free",
                "execution_authorized",
                "outcomes_included",
                "selected_identifier",
            )
        },
    }


# ---------------------------------------------------------------------------
# 4. Active-Site (U11) Source Docs, Inventories, Registries, and Holo Ledger
# ---------------------------------------------------------------------------


def _build_u11_resolved_asu_conventions() -> dict[str, str]:
    return {
        "ligand_centroid_convention": "unweighted_unique_heavy_atoms",
        "receptor_residue_distance_mode": "any_heavy_atom_within_cutoff",
        "distance_boundary_operator": "<=",
        "solvent_and_other_hetatm_eligibility_policy": (
            "exclude_water_and_other_hetatm"
        ),
        "symmetry_mate_inclusion_policy": "asu_only",
        "altloc_conformer_selection_policy": (
            "retain_all_altlocs_with_u07_occ_max_tie_a_projection"
        ),
        "flexible_terminal_tail_policy": "reviewed_explicit_residue_selection",
        "catalytic_and_hetatm_classification_authority": (
            "reviewed_annotation_evidence_bound"
        ),
    }


def _index_inventory_atoms_by_residue(
    inv: Mapping[str, Any],
) -> dict[str, Any]:
    """Derive residue-grouped 7-tuple atom identity keys, attested polymer residue 5-keys, and atom/water counts from inv['atoms']."""
    atom_keys_by_residue: dict[tuple[Any, ...], list[list[Any]]] = {}
    atom_record_residue_keys_set: set[tuple[Any, ...]] = set()
    water_atom_count = 0
    for atom in inv["atoms"]:
        r_key = (
            int(atom["model_num"]),
            str(atom["chain_id"]),
            int(atom["resseq"]),
            str(atom["icode"]),
            str(atom["resname"]),
        )
        a_key = [
            int(atom["model_num"]),
            str(atom["chain_id"]),
            int(atom["resseq"]),
            str(atom["icode"]),
            str(atom["resname"]),
            str(atom["atom_name"]),
            str(atom["altloc"]),
        ]
        atom_keys_by_residue.setdefault(r_key, []).append(a_key)
        rec_cat = atom["pdb_record_category"]
        if rec_cat == PDB_RECORD_CATEGORY_ATOM:
            atom_record_residue_keys_set.add(r_key)
        elif rec_cat == PDB_RECORD_CATEGORY_WATER_HETATM:
            water_atom_count += 1
    attested_polymer_residue_keys = [
        list(rk) for rk in sorted(atom_record_residue_keys_set)
    ]
    total_atom_count = int(inv["atom_count"])
    return {
        "atom_keys_by_residue": atom_keys_by_residue,
        "attested_polymer_residue_keys": attested_polymer_residue_keys,
        "total_atom_count": total_atom_count,
        "water_atom_count": water_atom_count,
        "non_water_atom_count": total_atom_count - water_atom_count,
    }


def materialize_single_target_active_site_bundle(
    tup: Mapping[str, Any],
    *,
    intake_receipt: Mapping[str, Any],
    d_min_override: float | None = None,
) -> dict[str, Any]:
    """Materialize and verify the full U11 active-site stack for one target."""
    tid = str(tup["target_id"])
    if tid != intake_receipt["target_id"]:
        raise ValueError(
            f"Target ID mismatch between pool tuple ({tid!r}) and intake receipt "
            f"({intake_receipt['target_id']!r})."
        )
    model_bytes = bytes(tup["model_bytes"])
    model_sha = str(tup["parent_model_sha256"])
    mtz_sha = str(tup["parent_mtz_sha256"])
    if (
        model_sha != intake_receipt["parent_model_sha256"]
        or mtz_sha != intake_receipt["parent_mtz_sha256"]
    ):
        raise ValueError(
            f"{tid}: parent model or MTZ SHA-256 disagrees with intake_receipt."
        )

    inv = derive_parent_atom_inventory_from_pdb_bytes(
        model_bytes,
        model_format="pdb",
        expected_parent_model_sha256=model_sha,
    )
    inv_sha = str(inv["inventory_sha256"])
    inv_idx = _index_inventory_atoms_by_residue(inv)
    atom_keys_by_res = inv_idx["atom_keys_by_residue"]

    residue_annotations: list[dict[str, Any]] = []
    for res in inv["nonwater_hetatm_residues"]:
        r_key = list(res["residue_identity_key"])
        r_key_tuple = (
            int(r_key[0]),
            str(r_key[1]),
            int(r_key[2]),
            str(r_key[3]),
            str(r_key[4]),
        )
        if r_key_tuple not in atom_keys_by_res:
            raise ValueError(
                f"{tid}: nonwater_hetatm_residue {r_key!r} has no matching atoms in inv['atoms']."
            )
        a_keys = [list(ak) for ak in atom_keys_by_res[r_key_tuple]]
        if res["is_single_heavy_atom_metal_hetatm"]:
            residue_annotations.append(
                {
                    "residue_key": r_key,
                    "classification": "metal_site",
                    "declared_unique_heavy_atom_count": 1,
                    "atom_identity_keys": a_keys,
                }
            )
        else:
            residue_annotations.append(
                {
                    "residue_key": r_key,
                    "classification": "standalone_ligand",
                    "declared_unique_heavy_atom_count": int(
                        res["unique_heavy_atom_count"]
                    ),
                    "expected_included": True,
                    "atom_identity_keys": a_keys,
                }
            )

    ann_doc: dict[str, Any] = {
        "schema": INVENTORY_CLASSIFICATION_ANNOTATION_SCHEMA,
        "contract_version": "1.0.0",
        "target_id": tid,
        "parent_model_sha256": model_sha,
        "inventory_sha256": inv_sha,
        "review_citation": f"Synthetic reviewed U11 active-site annotation for {tid}.",
        "synthetic_example_only": True,
        "polymer_attestation_citation": (
            f"Reviewed synthetic polymer chain attestation for {tid}."
        ),
        "attested_polymer_residue_keys": inv_idx[
            "attested_polymer_residue_keys"
        ],
        "residue_annotations": residue_annotations,
    }
    ann_bytes = canonical_json_bytes(ann_doc)
    ann_sha = sha256_bytes(ann_bytes, field_name=f"{tid}.annotation_document")

    cls_rec = classify_parent_atom_inventory(
        inv,
        ann_bytes,
        parent_model_bytes=model_bytes,
        require_parent_bytes_verified=True,
        expected_annotation_document_sha256=ann_sha,
        expected_target_id=tid,
        expected_parent_model_sha256=model_sha,
        expected_inventory_sha256=inv_sha,
    )
    cls_sha = str(cls_rec["classification_contract_sha256"])

    parent_dataset_id = f"{tid}_DS01"
    sel_doc: dict[str, Any] = {
        "schema": ACTIVE_SITE_SELECTION_DOCUMENT_SCHEMA,
        "contract_version": "1.0.0",
        "target_id": tid,
        "parent_model_sha256": model_sha,
        "inventory_sha256": inv_sha,
        "annotation_document_sha256": ann_sha,
        "classification_contract_sha256": cls_sha,
        "parent_dataset_id": parent_dataset_id,
        "parent_mtz_sha256": mtz_sha,
        "synthetic_example_convention_only": True,
        "user_selected_for_future_trials": False,
        "u11_fixed_parameters": copy.deepcopy(U11_FIXED_SELECTION_PARAMETERS),
        "conventions": _build_u11_resolved_asu_conventions(),
        "flexible_terminal_tail_residues": [],
        "selected_ligand_residue_keys": [
            list(rk) for rk in tup["ligand_residue_keys"]
        ],
        "selected_metal_atom_keys": [
            list(mk) for mk in tup["metal_atom_keys"]
        ],
    }
    sel_bytes = canonical_json_bytes(sel_doc)
    sel_sha = sha256_bytes(sel_bytes, field_name=f"{tid}.selection_document")

    sel_rec = validate_active_site_selection_contract(
        sel_bytes,
        inventory_record=inv,
        classification_record=cls_rec,
        annotation_document=ann_bytes,
        parent_model_bytes=model_bytes,
        require_parent_bytes_verified=True,
        require_resolved=True,
        expected_selection_document_sha256=sel_sha,
        expected_classification_contract_sha256=cls_sha,
        expected_annotation_document_sha256=ann_sha,
        expected_target_id=tid,
        expected_parent_model_sha256=model_sha,
        expected_inventory_sha256=inv_sha,
        expected_parent_dataset_id=parent_dataset_id,
        expected_parent_mtz_sha256=mtz_sha,
    )
    sel_contract_sha = str(sel_rec["selection_contract_sha256"])

    doc_d_min = (
        float(intake_receipt["d_min"])
        if d_min_override is None
        else float(d_min_override)
    )
    meta_doc: dict[str, Any] = {
        "schema": ACTIVE_SITE_TARGET_METADATA_SCHEMA,
        "contract_version": "1.0.0",
        "target_id": tid,
        "parent_model_sha256": model_sha,
        "inventory_sha256": inv_sha,
        "parent_dataset_id": parent_dataset_id,
        "parent_mtz_sha256": mtz_sha,
        "d_min": doc_d_min,
        "dataset_d_min": doc_d_min,
        "model_header_d_min": doc_d_min,
        "anomalous_status": ANOMALOUS_STATUS_UNAVAILABLE,
        "wavelength_a": 0.9795,
        "unavailable_reason": (
            "Merged amplitudes FOBS/SIGFOBS only; Friedel Bijvoet pair arrays absent in parent MTZ."
        ),
    }
    meta_bytes = canonical_json_bytes(meta_doc)
    meta_sha = sha256_bytes(
        meta_bytes, field_name=f"{tid}.target_metadata_document"
    )

    # Explicitly join U11 metadata d_min and parent_mtz_sha256 to intake_receipt
    meta_rec = validate_active_site_target_metadata_contract(
        meta_bytes,
        inventory_record=inv,
        selection_contract_record=sel_rec,
        expected_target_metadata_sha256=meta_sha,
        expected_target_id=tid,
        expected_parent_model_sha256=model_sha,
        expected_inventory_sha256=inv_sha,
        expected_parent_dataset_id=parent_dataset_id,
        expected_parent_mtz_sha256= str(intake_receipt["parent_mtz_sha256"]),
        expected_d_min=float(intake_receipt["d_min"]),
    )
    meta_contract_sha = str(meta_rec["target_metadata_contract_sha256"])

    local_geom_rec = derive_active_site_local_geometry(
        parent_model_bytes=model_bytes,
        annotation_document=ann_bytes,
        selection_document=sel_bytes,
        inventory_record=inv,
        classification_record=cls_rec,
        selection_contract_record=sel_rec,
        require_usable_frames=False,
        expected_parent_model_sha256=model_sha,
        expected_inventory_sha256=inv_sha,
        expected_annotation_document_sha256=ann_sha,
        expected_classification_contract_sha256=cls_sha,
        expected_selection_document_sha256=sel_sha,
        expected_selection_contract_sha256=sel_contract_sha,
        expected_target_id=tid,
    )
    local_geom_sha = str(local_geom_rec["local_geometry_contract_sha256"])

    reg_rec = derive_active_site_result_free_registry(
        parent_model_bytes=model_bytes,
        annotation_document=ann_bytes,
        selection_document=sel_bytes,
        target_metadata_document=meta_bytes,
        inventory_record=inv,
        classification_record=cls_rec,
        selection_contract_record=sel_rec,
        target_metadata_contract_record=meta_rec,
        local_geometry_record=local_geom_rec,
        require_usable_frames=False,
        expected_parent_model_sha256=model_sha,
        expected_inventory_sha256=inv_sha,
        expected_annotation_document_sha256=ann_sha,
        expected_classification_contract_sha256=cls_sha,
        expected_selection_document_sha256=sel_sha,
        expected_selection_contract_sha256=sel_contract_sha,
        expected_target_metadata_sha256=meta_sha,
        expected_target_metadata_contract_sha256=meta_contract_sha,
        expected_local_geometry_contract_sha256=local_geom_sha,
        expected_target_id=tid,
        expected_parent_dataset_id=parent_dataset_id,
        expected_parent_mtz_sha256=mtz_sha,
    )
    verified_reg = verify_active_site_result_free_registry_record(
        reg_rec,
        parent_model_bytes=model_bytes,
        annotation_document=ann_bytes,
        selection_document=sel_bytes,
        target_metadata_document=meta_bytes,
        inventory_record=inv,
        classification_record=cls_rec,
        selection_contract_record=sel_rec,
        target_metadata_contract_record=meta_rec,
        local_geometry_record=local_geom_rec,
        require_usable_frames=False,
        expected_parent_model_sha256=model_sha,
        expected_inventory_sha256=inv_sha,
        expected_annotation_document_sha256=ann_sha,
        expected_classification_contract_sha256=cls_sha,
        expected_selection_document_sha256=sel_sha,
        expected_selection_contract_sha256=sel_contract_sha,
        expected_target_metadata_sha256=meta_sha,
        expected_target_metadata_contract_sha256=meta_contract_sha,
        expected_local_geometry_contract_sha256=local_geom_sha,
        expected_target_id=tid,
        expected_parent_dataset_id=parent_dataset_id,
        expected_parent_mtz_sha256=mtz_sha,
    )
    if verified_reg != reg_rec:
        raise ValueError(
            f"{tid}: active-site result-free registry failed replay verification."
        )

    return {
        "target_id": tid,
        "tier_id": str(tup["tier_id"]),
        "parent_dataset_id": parent_dataset_id,
        "parent_model_bytes": model_bytes,
        "parent_model_sha256": model_sha,
        "parent_mtz_sha256": mtz_sha,
        "d_min": float(intake_receipt["d_min"]),
        "inventory_record": inv,
        "annotation_document": ann_doc,
        "annotation_document_bytes": ann_bytes,
        "annotation_document_sha256": ann_sha,
        "classification_record": cls_rec,
        "selection_document": sel_doc,
        "selection_document_bytes": sel_bytes,
        "selection_document_sha256": sel_sha,
        "selection_contract_record": sel_rec,
        "target_metadata_document": meta_doc,
        "target_metadata_document_bytes": meta_bytes,
        "target_metadata_sha256": meta_sha,
        "target_metadata_contract_record": meta_rec,
        "local_geometry_record": local_geom_rec,
        "registry_record": reg_rec,
    }


def verify_active_site_holo_coverage_ledger(
    coverage_ledger: Mapping[str, Any],
    *,
    cohort_quota_receipt: Mapping[str, Any],
    materialized_by_target_id: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Verify that every quota holo/metalloprotein target is explicitly accounted for as materialized or unresolved."""
    assert_no_forged_status_claims(
        coverage_ledger, context="active_site_holo_coverage_ledger"
    )
    if coverage_ledger.get("schema") != STAGE3_HOLO_COVERAGE_LEDGER_SCHEMA:
        raise ValueError(
            f"coverage_ledger.schema must be {STAGE3_HOLO_COVERAGE_LEDGER_SCHEMA!r}."
        )
    expected_holo_candidates = [
        c
        for c in cohort_quota_receipt["candidates"]
        if c["is_holo_or_metalloprotein"] is True
    ]
    expected_holo_ids = [c["target_id"] for c in expected_holo_candidates]
    expected_by_tid = {c["target_id"]: c for c in expected_holo_candidates}

    entries = coverage_ledger.get("entries")
    if not isinstance(entries, list):
        raise ValueError("coverage_ledger.entries must be a list.")

    seen_tids: list[str] = []
    seen_materialized_holo_ids: list[str] = []
    seen_unresolved_holo_ids: list[str] = []
    materialized_count = 0
    unresolved_count = 0
    for idx, entry in enumerate(entries):
        if not isinstance(entry, Mapping):
            raise ValueError(f"coverage_ledger.entries[{idx}] must be a mapping.")
        tid = validate_non_empty_str(
            entry.get("target_id"),
            field_name=f"coverage_ledger.entries[{idx}].target_id",
        )
        if tid in seen_tids:
            raise ValueError(
                f"Duplicate target_id {tid!r} in active_site_holo_coverage_ledger."
            )
        if tid not in expected_by_tid:
            raise ValueError(
                f"Target {tid!r} in active_site_holo_coverage_ledger is not a quota "
                f"holo/metalloprotein target."
            )
        seen_tids.append(tid)
        q_cand = expected_by_tid[tid]
        if (
            entry.get("resolution_tier") != q_cand["resolution_tier"]
            or entry.get("d_min") != q_cand["d_min"]
            or entry.get("parent_model_sha256") != q_cand["parent_model_sha256"]
            or entry.get("parent_mtz_sha256") != q_cand["parent_mtz_sha256"]
            or entry.get("candidate_contract_sha256")
            != q_cand["candidate_contract_sha256"]
        ):
            raise ValueError(
                f"Holo coverage ledger entry for {tid!r} disagrees with cohort_quota_receipt."
            )
        status = validate_non_empty_str(
            entry.get("coverage_status"),
            field_name=f"coverage_ledger.entries[{idx}].coverage_status",
        )
        if status == "materialized_representative_example":
            if tid not in materialized_by_target_id:
                raise ValueError(
                    f"Holo coverage ledger claims {tid!r} is materialized, but no "
                    f"active-site bundle is present in materialized_by_target_id."
                )
            mat_bundle = materialized_by_target_id[tid]
            reg_sha = validate_sha256(
                entry.get("registry_contract_sha256"),
                field_name=f"coverage_ledger.entries[{idx}].registry_contract_sha256",
            )
            meta_contract_sha = validate_sha256(
                entry.get("target_metadata_contract_sha256"),
                field_name=f"coverage_ledger.entries[{idx}].target_metadata_contract_sha256",
            )
            if (
                reg_sha
                != mat_bundle["registry_record"]["registry_contract_sha256"]
                or meta_contract_sha
                != mat_bundle["target_metadata_contract_record"][
                    "target_metadata_contract_sha256"
                ]
            ):
                raise ValueError(
                    f"Holo coverage ledger digests for {tid!r} disagree with materialized active-site bundle."
                )
            if entry.get("unresolved_reason") is not None:
                raise ValueError(
                    f"Materialized holo target {tid!r} must have unresolved_reason=None."
                )
            materialized_count += 1
            seen_materialized_holo_ids.append(tid)
        elif status == "unresolved_pending_full_cohort_freeze":
            if tid in materialized_by_target_id:
                raise ValueError(
                    f"Holo target {tid!r} is materialized in materialized_by_target_id "
                    f"but marked unresolved in coverage_ledger."
                )
            validate_non_empty_str(
                entry.get("unresolved_reason"),
                field_name=f"coverage_ledger.entries[{idx}].unresolved_reason",
            )
            if (
                entry.get("registry_contract_sha256") is not None
                or entry.get("target_metadata_contract_sha256") is not None
            ):
                raise ValueError(
                    f"Unresolved holo target {tid!r} must have None contract digests."
                )
            unresolved_count += 1
            seen_unresolved_holo_ids.append(tid)
        else:
            raise ValueError(
                f"Unsupported coverage_status {status!r} for {tid!r}."
            )

    missing_holo = [tid for tid in expected_holo_ids if tid not in seen_tids]
    if missing_holo or seen_tids != expected_holo_ids:
        raise ValueError(
            f"Holo coverage ledger failed to enumerate all {len(expected_holo_ids)} "
            f"quota holo/metalloprotein targets in canonical order; missing={missing_holo}."
        )
    if (
        coverage_ledger.get("total_quota_holo_or_metalloprotein_targets")
        != len(expected_holo_ids)
        or coverage_ledger.get("materialized_count") != materialized_count
        or coverage_ledger.get("unresolved_count") != unresolved_count
        or materialized_count + unresolved_count != len(expected_holo_ids)
        or coverage_ledger.get("materialized_target_ids")
        != seen_materialized_holo_ids
        or coverage_ledger.get("unresolved_target_ids")
        != seen_unresolved_holo_ids
    ):
        raise ValueError("Holo coverage ledger summary counts or target ID lists mismatch.")
    expected_apo_materialized_ids = [
        tid for tid in materialized_by_target_id if tid not in expected_by_tid
    ]
    if (
        "materialized_apo_target_ids" in coverage_ledger
        and coverage_ledger.get("materialized_apo_target_ids")
        != expected_apo_materialized_ids
    ):
        raise ValueError(
            f"Holo coverage ledger materialized_apo_target_ids "
            f"{coverage_ledger.get('materialized_apo_target_ids')!r} disagrees with "
            f"expected apo materialized targets {expected_apo_materialized_ids!r}."
        )
    if (
        coverage_ledger.get("cohort_quota_receipt_sha256")
        != cohort_quota_receipt["cohort_quota_receipt_sha256"]
    ):
        raise ValueError(
            "Holo coverage ledger cohort_quota_receipt_sha256 disagrees with cohort_quota_receipt."
        )
    declared_ledger_sha = validate_sha256(
        coverage_ledger.get("holo_coverage_ledger_sha256"),
        field_name="coverage_ledger.holo_coverage_ledger_sha256",
    )
    recomputed_ledger_sha = canonical_json_sha256(
        {
            k: v
            for k, v in coverage_ledger.items()
            if k != "holo_coverage_ledger_sha256"
        }
    )
    if declared_ledger_sha != recomputed_ledger_sha:
        raise ValueError(
            f"Holo coverage ledger holo_coverage_ledger_sha256 mismatch: "
            f"declared {declared_ledger_sha}, recomputed {recomputed_ledger_sha}."
        )
    return copy.deepcopy(dict(coverage_ledger))


def assemble_stage3_active_site_contracts(
    pool: Mapping[str, Any] | None = None,
    *,
    intake_assembly: Mapping[str, Any] | None = None,
    materialized_target_ids: Sequence[str] = REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS,
) -> dict[str, Any]:
    """Assemble representative U11 active-site contracts and the 20-target holo/metal coverage ledger."""
    active_pool = (
        build_synthetic_stage3_source_pool()
        if pool is None
        else pool
    )
    active_intake = (
        assemble_stage3_intake_and_quota_contracts(active_pool)
        if intake_assembly is None
        else intake_assembly
    )
    targets_by_id = active_pool["targets_by_id"]
    materialized_by_tid: dict[str, dict[str, Any]] = {}
    ordered_materialized: list[dict[str, Any]] = []

    for tid in materialized_target_ids:
        tid_str = str(tid)
        if tid_str not in targets_by_id:
            raise ValueError(
                f"Unknown target_id {tid_str!r} for active-site assembly."
            )
        tup = targets_by_id[tid_str]
        intake_rec = active_intake["candidate_receipts_by_target_id"][tid_str]
        bundle = materialize_single_target_active_site_bundle(
            tup,
            intake_receipt=intake_rec,
        )
        materialized_by_tid[tid_str] = bundle
        ordered_materialized.append(bundle)

    cohort_quota_receipt = active_intake["cohort_quota_receipt"]
    ledger_entries: list[dict[str, Any]] = []
    for q_cand in cohort_quota_receipt["candidates"]:
        if not q_cand["is_holo_or_metalloprotein"]:
            continue
        tid = q_cand["target_id"]
        if tid in materialized_by_tid:
            mat = materialized_by_tid[tid]
            ledger_entries.append(
                {
                    "target_id": tid,
                    "resolution_tier": q_cand["resolution_tier"],
                    "d_min": q_cand["d_min"],
                    "parent_model_sha256": q_cand["parent_model_sha256"],
                    "parent_mtz_sha256": q_cand["parent_mtz_sha256"],
                    "candidate_contract_sha256": q_cand[
                        "candidate_contract_sha256"
                    ],
                    "coverage_status": "materialized_representative_example",
                    "registry_contract_sha256": mat["registry_record"][
                        "registry_contract_sha256"
                    ],
                    "target_metadata_contract_sha256": mat[
                        "target_metadata_contract_record"
                    ]["target_metadata_contract_sha256"],
                    "unresolved_reason": None,
                }
            )
        else:
            ledger_entries.append(
                {
                    "target_id": tid,
                    "resolution_tier": q_cand["resolution_tier"],
                    "d_min": q_cand["d_min"],
                    "parent_model_sha256": q_cand["parent_model_sha256"],
                    "parent_mtz_sha256": q_cand["parent_mtz_sha256"],
                    "candidate_contract_sha256": q_cand[
                        "candidate_contract_sha256"
                    ],
                    "coverage_status": "unresolved_pending_full_cohort_freeze",
                    "registry_contract_sha256": None,
                    "target_metadata_contract_sha256": None,
                    "unresolved_reason": (
                        f"Holo/metalloprotein target {tid} active-site selection and symmetry-mate "
                        f"expansion not yet materialized in bounded representative example set."
                    ),
                }
            )

    materialized_holo_target_ids = [
        e["target_id"]
        for e in ledger_entries
        if e["coverage_status"] == "materialized_representative_example"
    ]
    unresolved_holo_target_ids = [
        e["target_id"]
        for e in ledger_entries
        if e["coverage_status"] == "unresolved_pending_full_cohort_freeze"
    ]
    holo_tid_set = {e["target_id"] for e in ledger_entries}
    materialized_apo_target_ids = [
        b["target_id"]
        for b in ordered_materialized
        if b["target_id"] not in holo_tid_set
    ]

    coverage_ledger = stamp_result_free_receipt(
        {
            "schema": STAGE3_HOLO_COVERAGE_LEDGER_SCHEMA,
            "synthetic_fixture": True,
            "cohort_quota_receipt_sha256": cohort_quota_receipt[
                "cohort_quota_receipt_sha256"
            ],
            "total_quota_holo_or_metalloprotein_targets": len(ledger_entries),
            "materialized_count": len(materialized_holo_target_ids),
            "unresolved_count": len(unresolved_holo_target_ids),
            "materialized_target_ids": materialized_holo_target_ids,
            "unresolved_target_ids": unresolved_holo_target_ids,
            "materialized_apo_target_ids": materialized_apo_target_ids,
            "entries": ledger_entries,
        }
    )
    coverage_ledger["holo_coverage_ledger_sha256"] = canonical_json_sha256(
        coverage_ledger
    )
    verify_active_site_holo_coverage_ledger(
        coverage_ledger,
        cohort_quota_receipt=cohort_quota_receipt,
        materialized_by_target_id=materialized_by_tid,
    )

    summary_receipt = stamp_result_free_receipt(
        {
            "schema": STAGE3_ACTIVE_SITE_ASSEMBLY_SCHEMA,
            "synthetic_fixture": True,
            "materialized_target_ids": [
                b["target_id"] for b in ordered_materialized
            ],
            "materialized_holo_target_ids": materialized_holo_target_ids,
            "materialized_apo_target_ids": materialized_apo_target_ids,
            "registry_contract_sha256_by_target": {
                b["target_id"]: b["registry_record"]["registry_contract_sha256"]
                for b in ordered_materialized
            },
            "holo_coverage_ledger_sha256": coverage_ledger[
                "holo_coverage_ledger_sha256"
            ],
        }
    )
    summary_receipt["active_site_assembly_sha256"] = canonical_json_sha256(
        summary_receipt
    )
    return {
        "schema": STAGE3_ACTIVE_SITE_ASSEMBLY_SCHEMA,
        "synthetic_fixture": True,
        "materialized_targets": ordered_materialized,
        "materialized_by_target_id": materialized_by_tid,
        "materialized_holo_target_ids": materialized_holo_target_ids,
        "materialized_apo_target_ids": materialized_apo_target_ids,
        "holo_coverage_ledger": coverage_ledger,
        "summary_receipt": summary_receipt,
        **{
            k: summary_receipt[k]
            for k in (
                "registration_status",
                "held_out_enrolled",
                "frozen_result_free",
                "execution_authorized",
                "outcomes_included",
                "selected_identifier",
            )
        },
    }


# ---------------------------------------------------------------------------
# 5. Representative Reciprocal, Heavy-Atom (U07), T05/Covalent, and T16 Contracts
# ---------------------------------------------------------------------------


def _build_standardized_nuclear_h_pdb_from_precursor(
    as_output_pdb_bytes: bytes,
) -> bytes:
    """Insert 3 nuclear H ATOM cards into chain A residue 1 before TER and renumber serials 1..N."""
    raw_lines = as_output_pdb_bytes.decode("ascii").splitlines()
    insert_idx: int | None = None
    first_resname = "HIS"
    first_resseq = 1
    for idx, line in enumerate(raw_lines):
        if (
            line.startswith("ATOM  ")
            and line[21:22] == "A"
            and int(line[22:26].strip()) == 1
        ):
            first_resname = line[17:20].strip()
            first_resseq = int(line[22:26].strip())
            insert_idx = idx + 1
    if insert_idx is None:
        raise ValueError(
            "Precursor PDB bytes lacked chain A residue 1 ATOM cards for nuclear-H preparation."
        )
    h_cards = [
        pdb_atom_card(
            record_type="ATOM",
            serial=1,
            atom_name=h_name,
            altloc=" ",
            resname=first_resname,
            chain_id="A",
            resseq=first_resseq,
            icode=" ",
            x=12.15 + 0.12 * h_idx,
            y=10.35 + 0.08 * h_idx,
            z=9.85 + 0.10 * h_idx,
            occ=1.00,
            b_iso=18.20,
            element="H",
        )
        for h_idx, h_name in enumerate(("H", "HD1", "HE2"), start=1)
    ]
    combined = [*raw_lines[:insert_idx], *h_cards, *raw_lines[insert_idx:]]
    renumbered: list[str] = []
    next_serial = 1
    for line in combined:
        if line[:6] in ("ATOM  ", "HETATM") or line[:3] == "TER":
            renumbered.append(f"{line[:6]}{next_serial:>5d}{line[11:]}")
            next_serial += 1
        else:
            renumbered.append(line)
    return ("\n".join(renumbered) + "\n").encode("ascii")


def _build_t16_homodimer_pdb_from_single_chain_a(
    source_pdb_bytes: bytes,
) -> bytes:
    """Build a 2-chain symmetric homodimer PDB (chains A and B with identical sequences) from chain A of source_pdb_bytes."""
    raw_lines = source_pdb_bytes.decode("ascii").splitlines()
    cryst_lines = [line for line in raw_lines if line.startswith("CRYST1")]
    chain_a_atom_lines = [
        line
        for line in raw_lines
        if line.startswith("ATOM  ") and line[21:22] == "A"
    ]
    if not chain_a_atom_lines:
        raise ValueError("Source PDB bytes contain no chain A ATOM records.")

    out_lines: list[str] = list(cryst_lines)
    serial = 1
    last_resname = "ALA"
    last_resseq = 1
    for line in chain_a_atom_lines:
        last_resname = line[17:20].strip()
        last_resseq = int(line[22:26].strip())
        out_lines.append(f"{line[:6]}{serial:>5d}{line[11:]}")
        serial += 1
    out_lines.append(
        pdb_ter_card(
            serial=serial,
            resname=last_resname,
            chain_id="A",
            resseq=last_resseq,
        )
    )
    serial += 1

    # Duplicate chain A onto chain B with a +12.0 A Y-translation
    for line in chain_a_atom_lines:
        atom_name = line[12:16].strip()
        resname = line[17:20].strip()
        resseq = int(line[22:26].strip())
        x_val = float(line[30:38].strip())
        y_val = float(line[38:46].strip()) + 12.0
        z_val = float(line[46:54].strip())
        occ_val = float(line[54:60].strip())
        b_val = float(line[60:66].strip())
        elem = line[76:78].strip()
        out_lines.append(
            pdb_atom_card(
                record_type="ATOM",
                serial=serial,
                atom_name=atom_name,
                altloc=" ",
                resname=resname,
                chain_id="B",
                resseq=resseq,
                icode=" ",
                x=x_val,
                y=y_val,
                z=z_val,
                occ=occ_val,
                b_iso=b_val,
                element=elem,
            )
        )
        serial += 1
    out_lines.append(
        pdb_ter_card(
            serial=serial,
            resname=last_resname,
            chain_id="B",
            resseq=last_resseq,
        )
    )
    out_lines.append(f"{'END':<80s}")
    return ("\n".join(out_lines) + "\n").encode("ascii")


def materialize_single_target_t16_bundle(
    *,
    target_id: str,
    reference_model_bytes: bytes,
    candidate_model_bytes: bytes,
    expected_reference_model_sha256: str | None = None,
    expected_candidate_model_sha256: str | None = None,
) -> dict[str, Any]:
    """Materialize and verify the full T16 evaluator contract stack for a 2-chain target."""
    ref_inv = derive_t16_chain_sequence_inventory(
        model_role="reference",
        model_bytes=reference_model_bytes,
        expected_model_sha256=expected_reference_model_sha256,
        require_byte_verified_completeness=True,
    )
    verify_t16_chain_sequence_inventory_record(
        ref_inv,
        model_bytes=reference_model_bytes,
        require_byte_verified_completeness=True,
    )
    cand_inv = derive_t16_chain_sequence_inventory(
        model_role="candidate",
        model_bytes=candidate_model_bytes,
        expected_model_sha256=expected_candidate_model_sha256,
        require_byte_verified_completeness=True,
    )
    verify_t16_chain_sequence_inventory_record(
        cand_inv,
        model_bytes=candidate_model_bytes,
        require_byte_verified_completeness=True,
    )

    expected_enum = compute_t16_expected_sequence_equivalent_mappings(
        reference_chain_sequences=ref_inv["chain_residue_sequences"],
        reference_observed_protein_chains=ref_inv["observed_protein_chains"],
        selected_candidate_chains=["A", "B"],
        baseline_reference_chains=["A", "B"],
    )
    expected_mappings: list[str] = list(
        expected_enum["expected_canonical_mappings"]
    )
    headline_iface_id = f"{target_id}_iface_AB_canonical"
    submitted_controls: list[dict[str, str]] = []
    for mapping_str in reversed(expected_mappings):
        if mapping_str == "AB:AB":
            submitted_controls.append(
                {
                    "interface_id": headline_iface_id,
                    "mapping": "AB:AB",
                }
            )
        else:
            suffix = mapping_str.replace(":", "_")
            submitted_controls.append(
                {
                    "interface_id": f"{target_id}_iface_{suffix}",
                    "mapping": mapping_str,
                }
            )

    headline_src = build_t16_independent_headline_selection_source_record(
        target_id=target_id,
        selected_candidate_chains=["A", "B"],
        headline_interface_id=headline_iface_id,
        headline_mapping="AB:AB",
        selection_reason_kind="prerecorded_target_manifest_binding",
        selection_reason=(
            f"Prerecorded canonical biological dimer order AB:AB in target manifest for {target_id}."
        ),
        prerecorded_provenance_id=f"target_manifest_{target_id}_v1",
    )
    verify_t16_independent_headline_selection_source_record(headline_src)

    mapping_contract = build_t16_symmetric_mapping_and_headline_contract(
        target_id=target_id,
        reference_sequence_inventory=ref_inv,
        candidate_sequence_inventory=cand_inv,
        reference_model_bytes=reference_model_bytes,
        candidate_model_bytes=candidate_model_bytes,
        selected_candidate_chains=["A", "B"],
        baseline_reference_chains=["A", "B"],
        submitted_mapping_controls=submitted_controls,
        headline_interface_id=headline_iface_id,
        headline_mapping="AB:AB",
        headline_selection_reason_kind="prerecorded_target_manifest_binding",
        headline_selection_reason=(
            f"Prerecorded canonical biological dimer order AB:AB in target manifest for {target_id}."
        ),
        independent_headline_source_record=headline_src,
        require_byte_verified_completeness=True,
    )
    verify_t16_symmetric_mapping_and_headline_contract(
        mapping_contract,
        reference_sequence_inventory=ref_inv,
        candidate_sequence_inventory=cand_inv,
        reference_model_bytes=reference_model_bytes,
        candidate_model_bytes=candidate_model_bytes,
        require_byte_verified_completeness=True,
        require_complete_mapping_coverage=True,
    )

    pair_ab_5keys = [
        *cand_inv["protein_heavy_5keys_by_chain"]["A"],
        *cand_inv["protein_heavy_5keys_by_chain"]["B"],
    ]
    pop_desc: dict[str, Any] = {
        "input_model_sha256": str(cand_inv["parent_model_sha256"]),
        "bound_model_num": 1,
        "chains": ["A", "B"],
        "assembly_instance_id": f"{target_id}_asu_dimer_1",
        "chain_1_symmetry_operator": T16_IDENTITY_SYMMETRY_OPERATOR,
        "chain_2_symmetry_operator": T16_IDENTITY_SYMMETRY_OPERATOR,
        "requires_symmetry_expansion": False,
        "is_same_molecule_fragment_pair": False,
        "selection_scope": T16_INTERFACE_SELECTION_SCOPE_PROTEIN_ONLY,
        "included_heterogen_residue_keys": [],
        "included_water_residue_keys": [],
        "included_atom_5keys": pair_ab_5keys,
    }
    bsa_contract = build_t16_bsa_pisa_population_and_arithmetic_contract(
        target_id=target_id,
        interface_id=headline_iface_id,
        biotite_population=pop_desc,
        pisa_population=pop_desc,
        candidate_sequence_inventory=cand_inv,
        candidate_model_bytes=candidate_model_bytes,
        arithmetic_verification_inputs=None,
        require_matched_population=True,
        require_byte_verified_population=True,
    )
    verify_t16_bsa_pisa_population_and_arithmetic_contract(
        bsa_contract,
        candidate_sequence_inventory=cand_inv,
        candidate_model_bytes=candidate_model_bytes,
        require_matched_population=True,
        require_byte_verified_population=True,
    )

    unified_contract = build_t16_interface_and_assembly_evaluator_contract(
        target_id=target_id,
        reference_sequence_inventory=ref_inv,
        candidate_sequence_inventory=cand_inv,
        symmetric_mapping_and_headline_contract=mapping_contract,
        bsa_pisa_population_and_arithmetic_contract=bsa_contract,
        reference_model_bytes=reference_model_bytes,
        candidate_model_bytes=candidate_model_bytes,
        stage2_readout_contract=None,
        require_byte_verified_completeness=True,
        require_matched_bsa_pisa_population=True,
        require_complete_mapping_coverage=True,
    )
    verify_receipt = verify_t16_interface_and_assembly_evaluator_contract(
        unified_contract,
        reference_model_bytes=reference_model_bytes,
        candidate_model_bytes=candidate_model_bytes,
        stage2_readout_contract=None,
        require_byte_verified_completeness=True,
        require_matched_bsa_pisa_population=True,
        require_complete_mapping_coverage=True,
    )
    return {
        "target_id": target_id,
        "reference_model_bytes": reference_model_bytes,
        "candidate_model_bytes": candidate_model_bytes,
        "reference_sequence_inventory": ref_inv,
        "candidate_sequence_inventory": cand_inv,
        "independent_headline_source_record": headline_src,
        "symmetric_mapping_and_headline_contract": mapping_contract,
        "bsa_pisa_population_and_arithmetic_contract": bsa_contract,
        "unified_contract": unified_contract,
        "verification_receipt": verify_receipt,
    }


def assemble_stage3_evaluator_contracts(
    pool: Mapping[str, Any] | None = None,
    *,
    intake_assembly: Mapping[str, Any] | None = None,
    rsleep_assembly: Mapping[str, Any] | None = None,
    active_site_assembly: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble representative reciprocal, heavy-atom (U07), T05/covalent, and T16 evaluator contracts."""
    active_pool = (
        build_synthetic_stage3_source_pool()
        if pool is None
        else pool
    )
    active_intake = (
        assemble_stage3_intake_and_quota_contracts(active_pool)
        if intake_assembly is None
        else intake_assembly
    )
    active_rsleep = (
        assemble_stage3_rsleep_contracts(
            active_pool, intake_assembly=active_intake
        )
        if rsleep_assembly is None
        else rsleep_assembly
    )
    active_u11 = (
        assemble_stage3_active_site_contracts(
            active_pool, intake_assembly=active_intake
        )
        if active_site_assembly is None
        else active_site_assembly
    )
    targets_by_id = active_pool["targets_by_id"]

    # 5A. Representative reciprocal-space evaluator contracts (bin_domain_declaration=None, 3-key flag binding)
    reciprocal_by_tid: dict[str, dict[str, Any]] = {}
    for tid in REPRESENTATIVE_RECIPROCAL_EVALUATOR_TARGET_IDS:
        tup = targets_by_id[tid]
        rsleep_b = active_rsleep["targets_by_id"][tid]
        sel = tup["mtz_selectors"]
        flag_binding_3key = {
            "free_flag_label": str(sel["free_flag_label"]),
            "valid_flag_set": list(sel["valid_flag_set"]),
            "test_flag_value": int(sel["test_flag_value"]),
        }
        contract = build_reciprocal_space_evaluator_contract(
            plan_receipt=rsleep_b["plan_receipt"],
            parent_mtz_bytes=rsleep_b["parent_mtz_bytes"],
            expected_parent_mtz_sha256=rsleep_b["parent_mtz_sha256"],
            transformation_manifest=rsleep_b["transformation_manifest"],
            common_analysis_derivative_bytes=rsleep_b[
                "common_analysis_derivative_bytes"
            ],
            hygiene_matched_pre_rsleep_control_bytes=rsleep_b[
                "hygiene_matched_pre_rsleep_control_bytes"
            ],
            intake_flag_selector_binding=flag_binding_3key,
            bin_domain_declaration=None,
        )
        verification_receipt = verify_reciprocal_space_evaluator_contract(
            contract,
            plan_receipt=rsleep_b["plan_receipt"],
            parent_mtz_bytes=rsleep_b["parent_mtz_bytes"],
            expected_parent_mtz_sha256=rsleep_b["parent_mtz_sha256"],
            transformation_manifest=rsleep_b["transformation_manifest"],
            common_analysis_derivative_bytes=rsleep_b[
                "common_analysis_derivative_bytes"
            ],
            hygiene_matched_pre_rsleep_control_bytes=rsleep_b[
                "hygiene_matched_pre_rsleep_control_bytes"
            ],
            bin_domain_declaration=None,
        )
        if (
            verification_receipt.get("schema")
            != RECIPROCAL_SPACE_EVALUATORS_VERIFY_RECEIPT_SCHEMA
            or verification_receipt.get("contract_receipt_sha256")
            != contract["contract_receipt_sha256"]
        ):
            raise ValueError(
                f"{tid}: reciprocal-space evaluator contract failed replay verification."
            )
        reciprocal_by_tid[tid] = {
            "target_id": tid,
            "parent_mtz_bytes": rsleep_b["parent_mtz_bytes"],
            "parent_mtz_sha256": rsleep_b["parent_mtz_sha256"],
            "common_analysis_derivative_bytes": rsleep_b[
                "common_analysis_derivative_bytes"
            ],
            "hygiene_matched_pre_rsleep_control_bytes": rsleep_b[
                "hygiene_matched_pre_rsleep_control_bytes"
            ],
            "plan_receipt": rsleep_b["plan_receipt"],
            "transformation_manifest": rsleep_b["transformation_manifest"],
            "intake_flag_selector_binding": flag_binding_3key,
            "contract_receipt": contract,
            "verification_receipt": verification_receipt,
        }

    # 5B. Representative heavy-atom population projection contracts (U07 item 1)
    heavy_atom_by_tid: dict[str, dict[str, Any]] = {}
    for tid in REPRESENTATIVE_HEAVY_ATOM_EVALUATOR_TARGET_IDS:
        tup = targets_by_id[tid]
        u11_b = active_u11["materialized_by_target_id"][tid]
        inv = u11_b["inventory_record"]
        ref_proj = build_heavy_atom_population_projection(
            model_bytes=tup["model_bytes"],
            inventory_record=inv,
            model_role="reference",
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=tup["parent_model_sha256"],
            expected_inventory_sha256=inv["inventory_sha256"],
        )
        verify_heavy_atom_population_projection_record(
            ref_proj,
            model_bytes=tup["model_bytes"],
            inventory_record=inv,
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=tup["parent_model_sha256"],
            expected_inventory_sha256=inv["inventory_sha256"],
        )
        cand_proj = build_heavy_atom_population_projection(
            model_bytes=tup["model_bytes"],
            inventory_record=inv,
            model_role="candidate",
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=tup["parent_model_sha256"],
            expected_inventory_sha256=inv["inventory_sha256"],
        )
        verify_heavy_atom_population_projection_record(
            cand_proj,
            model_bytes=tup["model_bytes"],
            inventory_record=inv,
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=tup["parent_model_sha256"],
            expected_inventory_sha256=inv["inventory_sha256"],
        )
        heavy_atom_by_tid[tid] = {
            "target_id": tid,
            "model_bytes": tup["model_bytes"],
            "parent_model_sha256": tup["parent_model_sha256"],
            "inventory_sha256": inv["inventory_sha256"],
            "reference_projection": ref_proj,
            "candidate_projection": cand_proj,
        }

    # 5C. Representative dual-T05, co-reported covalent geometry, and suspended flip_conflict contracts
    restraint_dictionary_sources_by_id: dict[str, dict[str, Any]] = {}
    for dict_id, raw_text in (
        (
            "phenix_cdl_v1",
            "synthetic_restraint_dictionary:phenix_cdl_v1:conformation_dependent_library\n",
        ),
        (
            "ccp4_clibd_mon_v1",
            "synthetic_restraint_dictionary:ccp4_clibd_mon_v1:static_ccp4_monomer_library\n",
        ),
        (
            "phenix_mon_lib_nuclear_v1",
            "synthetic_restraint_dictionary:phenix_mon_lib_nuclear_v1:reduce_nuclear_noflip\n",
        ),
        (
            "phenix_mon_lib_as_output_v1",
            "synthetic_restraint_dictionary:phenix_mon_lib_as_output_v1:as_output_unmodified\n",
        ),
    ):
        raw_b = raw_text.encode("utf-8")
        restraint_dictionary_sources_by_id[dict_id] = {
            "restraint_dictionary_id": dict_id,
            "source_bytes": raw_b,
            "sha256": sha256_bytes(raw_b, field_name=dict_id),
            "byte_length": len(raw_b),
        }

    t05_covalent_by_tid: dict[str, dict[str, Any]] = {}
    for tid in REPRESENTATIVE_T05_COVALENT_EVALUATOR_TARGET_IDS:
        tup = targets_by_id[tid]
        as_out_bytes = bytes(tup["model_bytes"])
        as_out_sha = str(tup["parent_model_sha256"])
        std_bytes = _build_standardized_nuclear_h_pdb_from_precursor(
            as_out_bytes
        )
        std_sha = sha256_bytes(
            std_bytes, field_name=f"{tid}.standardized_coordinate_bytes"
        )
        as_out_inv = active_u11["materialized_by_target_id"][tid][
            "inventory_record"
        ]
        std_inv = derive_parent_atom_inventory_from_pdb_bytes(
            std_bytes,
            model_format="pdb",
            expected_parent_model_sha256=std_sha,
        )
        as_out_idx = _index_inventory_atoms_by_residue(as_out_inv)
        std_idx = _index_inventory_atoms_by_residue(std_inv)
        as_out_tot = as_out_idx["total_atom_count"]
        as_out_wat = as_out_idx["water_atom_count"]
        as_out_inc = as_out_idx["non_water_atom_count"]

        std_tot = std_idx["total_atom_count"]
        std_wat = std_idx["water_atom_count"]
        std_inc = std_idx["non_water_atom_count"]

        t05_branches = {
            T05_BRANCH_STANDARDIZED_REDUCE_PROBE: {
                "input_coordinate_sha256": std_sha,
                "transformation_input_coordinate_sha256": as_out_sha,
                "transformation_output_coordinate_sha256": std_sha,
                "reprotonation_applied": True,
                "reprotonation_tool": REDUCE_TOOL_NAME,
                "reprotonation_version": REDUCE_PINNED_VERSION,
                "reprotonation_flags": list(REDUCE_PINNED_FLAGS),
                "contact_tool": PROBE_TOOL_NAME,
                "contact_tool_version": PROBE_PINNED_VERSION,
                "contact_flags": ["-u", "-Explicit"],
                "restraint_dictionary_id": "phenix_mon_lib_nuclear_v1",
                "restraint_dictionary_sha256": restraint_dictionary_sources_by_id[
                    "phenix_mon_lib_nuclear_v1"
                ]["sha256"],
                "atom_classifier_scope": (
                    "all_non_water_atoms_with_standardized_nuclear_h"
                ),
                "contact_atom_denominator": std_inc,
                "included_atom_count": std_inc,
                "excluded_atom_count": std_wat,
                "total_model_atom_count": std_tot,
            },
            T05_BRANCH_AS_OUTPUT_COORDINATES: {
                "input_coordinate_sha256": as_out_sha,
                "reprotonation_applied": False,
                "reprotonation_tool": None,
                "reprotonation_version": None,
                "reprotonation_flags": [],
                "contact_tool": PROBE_TOOL_NAME,
                "contact_tool_version": PROBE_PINNED_VERSION,
                "contact_flags": ["-u", "-Explicit"],
                "restraint_dictionary_id": "phenix_mon_lib_as_output_v1",
                "restraint_dictionary_sha256": restraint_dictionary_sources_by_id[
                    "phenix_mon_lib_as_output_v1"
                ]["sha256"],
                "atom_classifier_scope": "all_non_water_atoms_as_output",
                "contact_atom_denominator": as_out_inc,
                "included_atom_count": as_out_inc,
                "excluded_atom_count": as_out_wat,
                "total_model_atom_count": as_out_tot,
            },
        }
        covalent_channels = {
            COVALENT_CHANNEL_PHENIX_CDL: {
                "tool_version": "2.0-5936",
                "restraint_library_id": RESTRAINT_LIBRARY_CDL,
                "restraint_dictionary_id": "phenix_cdl_v1",
                "restraint_dictionary_sha256": restraint_dictionary_sources_by_id[
                    "phenix_cdl_v1"
                ]["sha256"],
                "input_coordinate_sha256": as_out_sha,
            },
            COVALENT_CHANNEL_GEMMI_CLIBD_MON: {
                "tool_version": "0.7.5",
                "restraint_library_id": RESTRAINT_LIBRARY_CLIBD_MON,
                "restraint_dictionary_id": "ccp4_clibd_mon_v1",
                "restraint_dictionary_sha256": restraint_dictionary_sources_by_id[
                    "ccp4_clibd_mon_v1"
                ]["sha256"],
                "input_coordinate_sha256": as_out_sha,
            },
        }
        contract = build_t05_and_covalent_geometry_evaluator_contract(
            target_id=tid,
            t05_branches=t05_branches,
            covalent_geometry_channels=covalent_channels,
            stage2_readout_contract=None,
            standardized_coordinate_bytes=std_bytes,
            as_output_coordinate_bytes=as_out_bytes,
            require_covalent_and_as_output_coordinate_match=True,
        )
        verify_rec = verify_t05_and_covalent_geometry_evaluator_contract(
            contract,
            standardized_coordinate_bytes=std_bytes,
            as_output_coordinate_bytes=as_out_bytes,
            expected_target_id=tid,
        )
        t05_covalent_by_tid[tid] = {
            "target_id": tid,
            "as_output_coordinate_bytes": as_out_bytes,
            "as_output_coordinate_sha256": as_out_sha,
            "standardized_coordinate_bytes": std_bytes,
            "standardized_coordinate_sha256": std_sha,
            "t05_branches_input": t05_branches,
            "covalent_geometry_channels_input": covalent_channels,
            "contract_receipt": contract,
            "verification_receipt": verify_rec,
        }

    # 5D. Representative T16 multimer interface & assembly evaluator contracts
    t16_by_tid: dict[str, dict[str, Any]] = {}
    for tid in REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS:
        tup = targets_by_id[tid]
        t16_by_tid[tid] = materialize_single_target_t16_bundle(
            target_id=tid,
            reference_model_bytes=tup["model_bytes"],
            candidate_model_bytes=tup["model_bytes"],
            expected_reference_model_sha256=tup["parent_model_sha256"],
            expected_candidate_model_sha256=tup["parent_model_sha256"],
        )

    # Also materialize a symmetric homodimer T16 example derived from T002 chain A
    # so both AB:AB and AB:BA equivalent mappings are required and verified.
    t2_tup = targets_by_id["T002"]
    t2_in_rec = active_intake["candidate_receipts_by_target_id"]["T002"]
    homodimer_pdb_bytes = _build_t16_homodimer_pdb_from_single_chain_a(
        t2_tup["model_bytes"]
    )
    homodimer_pdb_sha = sha256_bytes(
        homodimer_pdb_bytes, field_name="T002_HOMODIMER.model_bytes"
    )
    homodimer_bundle = materialize_single_target_t16_bundle(
        target_id=HOMODIMER_T16_EXAMPLE_TARGET_ID,
        reference_model_bytes=homodimer_pdb_bytes,
        candidate_model_bytes=homodimer_pdb_bytes,
        expected_reference_model_sha256=homodimer_pdb_sha,
        expected_candidate_model_sha256=homodimer_pdb_sha,
    )
    if homodimer_bundle["symmetric_mapping_and_headline_contract"][
        "expected_canonical_mappings"
    ] != ["AB:AB", "AB:BA"]:
        raise ValueError(
            "T002_HOMODIMER must require both AB:AB and AB:BA canonical mappings."
        )
    homodimer_bundle["synthetic_homodimer_derivation_lineage"] = {
        "derived_from_pool_target_id": "T002",
        "derived_from_parent_model_sha256": str(
            t2_in_rec["parent_model_sha256"]
        ),
        "derived_homodimer_model_sha256": homodimer_pdb_sha,
        "derivation_method": (
            "duplicate_chain_A_to_chain_B_with_plus_12A_Y_translation_synthetic_example_only"
        ),
        "enrolled_cohort_target": False,
    }
    t16_by_tid[HOMODIMER_T16_EXAMPLE_TARGET_ID] = homodimer_bundle

    summary_receipt = stamp_result_free_receipt(
        {
            "schema": STAGE3_EVALUATORS_ASSEMBLY_SCHEMA,
            "synthetic_fixture": True,
            "reciprocal_target_ids": list(reciprocal_by_tid.keys()),
            "reciprocal_contract_sha256_by_target": {
                tid: b["contract_receipt"]["contract_receipt_sha256"]
                for tid, b in reciprocal_by_tid.items()
            },
            "heavy_atom_target_ids": list(heavy_atom_by_tid.keys()),
            "heavy_atom_reference_projection_sha256_by_target": {
                tid: b["reference_projection"]["projection_receipt_sha256"]
                for tid, b in heavy_atom_by_tid.items()
            },
            "t05_covalent_target_ids": list(t05_covalent_by_tid.keys()),
            "t05_covalent_contract_sha256_by_target": {
                tid: b["contract_receipt"]["contract_receipt_sha256"]
                for tid, b in t05_covalent_by_tid.items()
            },
            "t16_target_ids": list(t16_by_tid.keys()),
            "t16_unified_contract_sha256_by_target": {
                tid: b["unified_contract"]["contract_receipt_sha256"]
                for tid, b in t16_by_tid.items()
            },
        }
    )
    summary_receipt["evaluators_assembly_sha256"] = canonical_json_sha256(
        summary_receipt
    )
    return {
        "schema": STAGE3_EVALUATORS_ASSEMBLY_SCHEMA,
        "synthetic_fixture": True,
        "reciprocal_by_target_id": reciprocal_by_tid,
        "heavy_atom_by_target_id": heavy_atom_by_tid,
        "restraint_dictionary_sources_by_id": restraint_dictionary_sources_by_id,
        "t05_covalent_by_target_id": t05_covalent_by_tid,
        "t16_by_target_id": t16_by_tid,
        "summary_receipt": summary_receipt,
        **{
            k: summary_receipt[k]
            for k in (
                "registration_status",
                "held_out_enrolled",
                "frozen_result_free",
                "execution_authorized",
                "outcomes_included",
                "selected_identifier",
            )
        },
    }


# ---------------------------------------------------------------------------
# 6. Human Allocation, Custodian Seals, and Session Packet Projections Assembly
# ---------------------------------------------------------------------------


def _primary_refiner_for_within_tier_index(within_tier_index: Any) -> str:
    checked_idx = validate_strict_int(
        within_tier_index,
        field_name="within_tier_index",
        min_value=0,
        max_value=SYNTHETIC_POOL_TARGETS_PER_TIER - 1,
    )
    if checked_idx <= 3:
        return "R01"
    if checked_idx <= 7:
        return "R02"
    return "R03"


def build_human_target_inputs_from_sources(
    pool: Mapping[str, Any],
    rsleep_assembly: Mapping[str, Any],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Project all 48 pool and R_sleep target artifacts into strict human frozen-input bundles."""
    target_inputs_by_id: dict[str, dict[str, Any]] = {}
    frozen_input_tuples_by_id: dict[str, dict[str, Any]] = {}
    rsleep_by_id = rsleep_assembly["targets_by_id"]

    for tup in pool["targets"]:
        tid = validate_non_empty_str(
            tup.get("target_id"), field_name="pool.target.target_id"
        )
        if tid not in rsleep_by_id:
            raise ValueError(
                f"rsleep_assembly.targets_by_id is missing target {tid!r}."
            )
        rs_b = rsleep_by_id[tid]
        tx_man = rs_b["transformation_manifest"]
        tier_num = validate_strict_int(
            tup.get("difficulty_tier"),
            field_name=f"pool.{tid}.difficulty_tier",
            min_value=1,
            max_value=4,
        )
        frozen_tuple = build_human_target_frozen_input_tuple(
            target_id=tid,
            tier=tier_num,
            track_id="clean_null",
            starting_model_bytes=tup["model_bytes"],
            starting_model_relpath=tup["starting_model_relpath"],
            common_analysis_derivative_bytes=rs_b[
                "common_analysis_derivative_bytes"
            ],
            common_analysis_derivative_relpath=tup[
                "common_analysis_derivative_relpath"
            ],
            allowed_restraint_bytes_by_id=tup["allowed_restraint_bytes_by_id"],
            allowed_restraints=tup["allowed_restraints"],
            expected_starting_model_sha256=tup["parent_model_sha256"],
            expected_common_analysis_derivative_sha256=tx_man[
                "common_analysis_derivative_mtz_sha256"
            ],
            expected_allowed_restraints_digest_sha256=tup[
                "allowed_restraints_digest_sha256"
            ],
        )
        frozen_input_tuples_by_id[tid] = frozen_tuple
        target_inputs_by_id[tid] = {
            "schema": frozen_tuple["schema"],
            "target_id": tid,
            "tier": tier_num,
            "track_id": "clean_null",
            "starting_model_bytes": tup["model_bytes"],
            "starting_model_relpath": frozen_tuple["starting_model_relpath"],
            "starting_model_sha256": frozen_tuple["starting_model_sha256"],
            "starting_model_byte_length": frozen_tuple[
                "starting_model_byte_length"
            ],
            "common_analysis_derivative_bytes": rs_b[
                "common_analysis_derivative_bytes"
            ],
            "common_analysis_derivative_relpath": frozen_tuple[
                "common_analysis_derivative_relpath"
            ],
            "common_analysis_derivative_mtz_sha256": frozen_tuple[
                "common_analysis_derivative_mtz_sha256"
            ],
            "common_analysis_derivative_mtz_byte_length": frozen_tuple[
                "common_analysis_derivative_mtz_byte_length"
            ],
            "allowed_restraint_bytes_by_id": copy.deepcopy(
                tup["allowed_restraint_bytes_by_id"]
            ),
            "allowed_restraints": copy.deepcopy(
                frozen_tuple["allowed_restraints"]
            ),
            "allowed_restraints_digest_sha256": frozen_tuple[
                "allowed_restraints_digest_sha256"
            ],
            "frozen_input_bundle_sha256": frozen_tuple[
                "frozen_input_bundle_sha256"
            ],
        }

    if len(target_inputs_by_id) != SYNTHETIC_POOL_TARGET_COUNT:
        raise ValueError(
            f"Expected {SYNTHETIC_POOL_TARGET_COUNT} target frozen-input bundles, "
            f"got {len(target_inputs_by_id)}."
        )
    return target_inputs_by_id, frozen_input_tuples_by_id


_SYNTHETIC_REFINER_QUALIFICATION_SPECS: tuple[tuple[str, int, int], ...] = (
    ("R01", 8, 14),
    ("R02", 6, 9),
    ("R03", 11, 19),
)


def build_synthetic_refiner_qualifications() -> tuple[
    list[dict[str, Any]],
    dict[str, bytes],
    dict[str, dict[str, Any]],
]:
    """Construct source-bound synthetic refiner qualification attestations for R01, R02, and R03."""
    qualifications_input: list[dict[str, Any]] = []
    attestation_bytes_by_id: dict[str, bytes] = {}
    qualification_receipts_by_id: dict[str, dict[str, Any]] = {}

    for rid, exp_years, pdb_count in _SYNTHETIC_REFINER_QUALIFICATION_SPECS:
        att_id = f"qual_attest_{rid}_stage3_synthetic_v1"
        att_doc = {
            "schema": HUMAN_REFINER_SOURCE_ATTESTATION_SCHEMA,
            "synthetic_fixture": True,
            "scope": (
                "stage3_synthetic_fixture_only_not_real_human_qualification"
            ),
            "refiner_id": rid,
            "attestation_id": att_id,
            "practicing_macromolecular_crystallographer": True,
            "crystallographic_refinement_experience_years": exp_years,
            "deposited_pdb_structures_count": pdb_count,
            "declared_qualified_for_macromolecular_refinement": True,
        }
        att_bytes = canonical_json_bytes(att_doc)
        qual_receipt = build_human_refiner_qualification_attestation(
            refiner_id=rid,
            attestation_id=att_id,
            practicing_macromolecular_crystallographer=True,
            crystallographic_refinement_experience_years=exp_years,
            deposited_pdb_structures_count=pdb_count,
            attestation_bytes=att_bytes,
        )
        attestation_bytes_by_id[rid] = att_bytes
        qualification_receipts_by_id[rid] = qual_receipt
        qualifications_input.append(
            {
                **copy.deepcopy(qual_receipt),
                "attestation_bytes": att_bytes,
            }
        )

    return (
        qualifications_input,
        attestation_bytes_by_id,
        qualification_receipts_by_id,
    )


_REPEAT_ORIGINAL_SESSION_IDS_BY_REFINER: tuple[
    tuple[str, tuple[str, str, str, str]], ...
] = (
    ("R01", ("S001", "S013", "S025", "S037")),
    ("R02", ("S005", "S017", "S029", "S041")),
    ("R03", ("S009", "S021", "S033", "S045")),
)


def build_synthetic_human_allocation_authority_dict(
    pool: Mapping[str, Any],
    target_inputs_by_id: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Construct the deterministic 48-target / 84-session private human allocation authority."""
    targets_list: list[dict[str, Any]] = []
    primary_owner_by_tid: dict[str, str] = {}
    for tup in pool["targets"]:
        tid = validate_non_empty_str(
            tup.get("target_id"), field_name="pool.target.target_id"
        )
        tier_num = validate_strict_int(
            tup.get("difficulty_tier"),
            field_name=f"pool.{tid}.difficulty_tier",
            min_value=1,
            max_value=4,
        )
        prim_ref = _primary_refiner_for_within_tier_index(
            tup.get("within_tier_index")
        )
        primary_owner_by_tid[tid] = prim_ref
        targets_list.append(
            {
                "target_id": tid,
                "tier": tier_num,
                "primary_refiner_id": prim_ref,
                "track_id": "clean_null",
            }
        )

    sessions_list: list[dict[str, Any]] = []
    session_target_by_sid: dict[str, str] = {}
    session_counter = 1

    # 1. 48 primary ownership sessions (S001..S048, chronology_index 0..47)
    for t_entry in targets_list:
        tid = t_entry["target_id"]
        prim_ref = t_entry["primary_refiner_id"]
        sid = f"S{session_counter:03d}"
        chron_idx = session_counter - 1
        session_counter += 1
        t_in = target_inputs_by_id[tid]
        session_target_by_sid[sid] = tid
        sessions_list.append(
            {
                "chronology_index": chron_idx,
                "session_id": sid,
                "trajectory_id": f"traj_{tid}_arm2_{sid}",
                "target_id": tid,
                "refiner_id": prim_ref,
                "role": "primary",
                "participation_kind": "primary_owner",
                "repeat_of": None,
                "starting_model_sha256": str(t_in["starting_model_sha256"]),
                "common_analysis_derivative_mtz_sha256": str(
                    t_in["common_analysis_derivative_mtz_sha256"]
                ),
                "allowed_restraints_digest_sha256": str(
                    t_in["allowed_restraints_digest_sha256"]
                ),
                "frozen_input_bundle_sha256": str(
                    t_in["frozen_input_bundle_sha256"]
                ),
            }
        )

    # 2. 24 non-owner overlap sessions across 12 overlap targets (S049..S072, chronology_index 48..71)
    for ov_tid in OVERLAP_TARGET_IDS_48_COHORT:
        prim_ref = primary_owner_by_tid[ov_tid]
        t_in = target_inputs_by_id[ov_tid]
        for non_owner_ref in SYNTHETIC_REFINER_IDS:
            if non_owner_ref == prim_ref:
                continue
            sid = f"S{session_counter:03d}"
            chron_idx = session_counter - 1
            session_counter += 1
            session_target_by_sid[sid] = ov_tid
            sessions_list.append(
                {
                    "chronology_index": chron_idx,
                    "session_id": sid,
                    "trajectory_id": f"traj_{ov_tid}_arm2_{sid}",
                    "target_id": ov_tid,
                    "refiner_id": non_owner_ref,
                    "role": "overlap",
                    "participation_kind": "overlap_participant",
                    "repeat_of": None,
                    "starting_model_sha256": str(t_in["starting_model_sha256"]),
                    "common_analysis_derivative_mtz_sha256": str(
                        t_in["common_analysis_derivative_mtz_sha256"]
                    ),
                    "allowed_restraints_digest_sha256": str(
                        t_in["allowed_restraints_digest_sha256"]
                    ),
                    "frozen_input_bundle_sha256": str(
                        t_in["frozen_input_bundle_sha256"]
                    ),
                }
            )

    # 3. 12 blinded same-refiner repeat sessions (S073..S084, chronology_index 72..83)
    for ref_id, orig_sids in _REPEAT_ORIGINAL_SESSION_IDS_BY_REFINER:
        for orig_sid in orig_sids:
            tid = session_target_by_sid[orig_sid]
            t_in = target_inputs_by_id[tid]
            sid = f"S{session_counter:03d}"
            chron_idx = session_counter - 1
            session_counter += 1
            sessions_list.append(
                {
                    "chronology_index": chron_idx,
                    "session_id": sid,
                    "trajectory_id": f"traj_{tid}_arm2_{sid}",
                    "target_id": tid,
                    "refiner_id": ref_id,
                    "role": "repeat",
                    "participation_kind": "blinded_repeat",
                    "repeat_of": orig_sid,
                    "starting_model_sha256": str(t_in["starting_model_sha256"]),
                    "common_analysis_derivative_mtz_sha256": str(
                        t_in["common_analysis_derivative_mtz_sha256"]
                    ),
                    "allowed_restraints_digest_sha256": str(
                        t_in["allowed_restraints_digest_sha256"]
                    ),
                    "frozen_input_bundle_sha256": str(
                        t_in["frozen_input_bundle_sha256"]
                    ),
                }
            )

    if len(sessions_list) != HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS:
        raise ValueError(
            f"Expected {HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS} scheduled human sessions, "
            f"got {len(sessions_list)}."
        )

    return {
        "scope": (
            "stage3_synthetic_48_target_84_session_human_allocation_authority_v1"
        ),
        "chronology_convention": (
            HUMAN_ASCENDING_SOURCE_LIST_CHRONOLOGY_CONVENTION
        ),
        "chronology_note": (
            "Deterministic synthetic 84-session ascending source-list chronology "
            "(48 primary + 24 non-owner overlap + 12 blinded same-refiner repeats)."
        ),
        "targets": targets_list,
        "overlap_target_ids": list(OVERLAP_TARGET_IDS_48_COHORT),
        "sessions": sessions_list,
        "expected_total_sessions": HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS,
        "expected_sessions_per_refiner": {
            "R01": 28,
            "R02": 28,
            "R03": 28,
        },
        "registration_status": REGISTRATION_STATUS,
        "held_out_enrolled": False,
        "frozen_result_free": False,
        "execution_authorized": False,
        "outcomes_included": False,
        "selected_identifier": None,
    }


def build_synthetic_human_identity_authority_bytes(
    pool: Mapping[str, Any],
) -> tuple[dict[str, Any], bytes, str]:
    """Build the Custodian-private independent identity authority mapping and canonical UTF-8 JSON bytes."""
    identity_authority_dict: dict[str, Any] = {
        "schema": HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA,
        "synthetic_fixture": True,
        "targets": [
            {
                "target_id": str(tup["target_id"]),
                "known_labels": [
                    f"private_target_label_{tup['target_id']}",
                    f"deposition_entry_{tup['private_accession']}",
                ],
                "pdb_accessions": [str(tup["private_accession"])],
            }
            for tup in pool["targets"]
        ],
        "refiners": [
            {
                "refiner_id": rid,
                "known_labels": [
                    f"private_refiner_label_{rid}",
                    f"crystallographer_panel_member_{rid}",
                ],
            }
            for rid in SYNTHETIC_REFINER_IDS
        ],
    }
    identity_authority_bytes = canonical_json_bytes(identity_authority_dict)
    identity_authority_sha256 = sha256_bytes(
        identity_authority_bytes,
        field_name="independent_identity_authority_bytes",
    )
    return (
        identity_authority_dict,
        identity_authority_bytes,
        identity_authority_sha256,
    )


def _build_human_session_coverage_ledger(
    *,
    contract_id: str,
    human_allocation_contract_sha256: str,
    verified_sessions: Sequence[Mapping[str, Any]],
    materialized_session_ids: Sequence[str],
    materialized_projections_by_id: Mapping[str, Mapping[str, Any]],
) -> tuple[dict[str, Any], list[str]]:
    """Construct the authoritative 84-session human schedule coverage ledger from verified sessions and materialized projections."""
    checked_contract_id = validate_non_empty_str(
        contract_id, field_name="session_coverage_ledger.contract_id"
    )
    checked_alloc_sha = validate_sha256(
        human_allocation_contract_sha256,
        field_name="session_coverage_ledger.human_allocation_contract_sha256",
    )
    mat_ids_list = [
        validate_non_empty_str(
            sid, field_name="materialized_session_ids[]"
        )
        for sid in materialized_session_ids
    ]
    if mat_ids_list != list(REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS):
        raise ValueError(
            "materialized_session_ids must equal REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS."
        )
    if (
        not isinstance(materialized_projections_by_id, Mapping)
        or list(materialized_projections_by_id.keys()) != mat_ids_list
    ):
        raise ValueError(
            "materialized_projections_by_id keys must match REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS in order."
        )
    if (
        isinstance(verified_sessions, (str, bytes, Mapping))
        or not isinstance(verified_sessions, Sequence)
        or len(verified_sessions) != HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS
    ):
        raise ValueError(
            f"verified_sessions must have {HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS} entries."
        )

    materialized_set = set(mat_ids_list)
    seen_mat_in_schedule: set[str] = set()
    non_materialized_session_ids: list[str] = []
    coverage_entries: list[dict[str, Any]] = []

    for expected_idx, v_sess in enumerate(verified_sessions):
        if not isinstance(v_sess, Mapping):
            raise ValueError(
                f"verified_sessions[{expected_idx}] must be a mapping."
            )
        chron_idx = validate_strict_int(
            v_sess.get("chronology_index"),
            field_name=f"verified_sessions[{expected_idx}].chronology_index",
            min_value=expected_idx,
            max_value=expected_idx,
        )
        sid = validate_non_empty_str(
            v_sess.get("session_id"),
            field_name=f"verified_sessions[{expected_idx}].session_id",
        )
        traj_id = validate_non_empty_str(
            v_sess.get("trajectory_id"),
            field_name=f"verified_sessions[{expected_idx}].trajectory_id",
        )
        tid = validate_non_empty_str(
            v_sess.get("target_id"),
            field_name=f"verified_sessions[{expected_idx}].target_id",
        )
        tier_val = validate_strict_int(
            v_sess.get("tier"),
            field_name=f"verified_sessions[{expected_idx}].tier",
            min_value=1,
            max_value=4,
        )
        ref_id = validate_non_empty_str(
            v_sess.get("refiner_id"),
            field_name=f"verified_sessions[{expected_idx}].refiner_id",
        )
        role_val = validate_non_empty_str(
            v_sess.get("role"),
            field_name=f"verified_sessions[{expected_idx}].role",
        )
        part_kind = validate_non_empty_str(
            v_sess.get("participation_kind"),
            field_name=f"verified_sessions[{expected_idx}].participation_kind",
        )
        raw_rep = v_sess.get("repeat_of")
        rep_of = (
            None
            if raw_rep is None
            else validate_non_empty_str(
                raw_rep,
                field_name=f"verified_sessions[{expected_idx}].repeat_of",
            )
        )
        is_mat = sid in materialized_set
        if is_mat:
            seen_mat_in_schedule.add(sid)
            proj_b = materialized_projections_by_id[sid]
            priv_audit = (
                proj_b.get("private_session_audit")
                if isinstance(proj_b, Mapping)
                else None
            )
            if (
                not isinstance(priv_audit, Mapping)
                or priv_audit.get("session_id") != sid
                or priv_audit.get("trajectory_id") != traj_id
                or priv_audit.get("target_id") != tid
                or priv_audit.get("tier") != tier_val
                or priv_audit.get("refiner_id") != ref_id
                or priv_audit.get("role") != role_val
                or priv_audit.get("participation_kind") != part_kind
                or priv_audit.get("repeat_of") != rep_of
                or priv_audit.get("chronology_index") != chron_idx
            ):
                raise ValueError(
                    f"materialized_projections_by_id[{sid!r}].private_session_audit disagrees with verified_session."
                )
        else:
            non_materialized_session_ids.append(sid)

        coverage_entries.append(
            {
                "chronology_index": chron_idx,
                "session_id": sid,
                "trajectory_id": traj_id,
                "target_id": tid,
                "tier": tier_val,
                "refiner_id": ref_id,
                "role": role_val,
                "participation_kind": part_kind,
                "repeat_of": rep_of,
                "packet_projections_materialized": is_mat,
                "projection_status": (
                    "representative_public_and_private_projections_materialized"
                    if is_mat
                    else "scheduled_in_allocation_and_target_comparative_schedule_only_not_materialized"
                ),
            }
        )

    if seen_mat_in_schedule != materialized_set:
        raise ValueError(
            "Not all materialized_session_ids were found in verified_sessions."
        )

    ledger = stamp_result_free_receipt(
        {
            "schema": STAGE3_HUMAN_SESSION_COVERAGE_LEDGER_SCHEMA,
            "synthetic_fixture": True,
            "contract_id": checked_contract_id,
            "human_allocation_contract_sha256": checked_alloc_sha,
            "total_scheduled_sessions": len(coverage_entries),
            "materialized_session_count": len(mat_ids_list),
            "non_materialized_session_count": len(
                non_materialized_session_ids
            ),
            "materialized_session_ids": mat_ids_list,
            "non_materialized_session_ids": non_materialized_session_ids,
            "entries": coverage_entries,
        }
    )
    ledger["session_coverage_ledger_sha256"] = canonical_json_sha256(ledger)
    return ledger, non_materialized_session_ids


def _build_unmaterialized_runtime_custody_status(
    *,
    custodian_id: str,
    verified_seals_by_target_id: Mapping[str, Mapping[str, Any]],
    schedules_aggregate_sha256: str,
) -> dict[str, Any]:
    """Construct the authoritative pre-execution runtime custody status receipt from verified Custodian seals and schedule digest."""
    checked_custodian_id = validate_non_empty_str(
        custodian_id, field_name="runtime_custody_status.custodian_id"
    )
    if checked_custodian_id != SYNTHETIC_CUSTODIAN_ID:
        raise ValueError(
            f"runtime_custody_status.custodian_id must be {SYNTHETIC_CUSTODIAN_ID!r}, got {checked_custodian_id!r}."
        )
    checked_sched_agg_sha = validate_sha256(
        schedules_aggregate_sha256,
        field_name="runtime_custody_status.schedules_aggregate_sha256",
    )
    if (
        not isinstance(verified_seals_by_target_id, Mapping)
        or len(verified_seals_by_target_id) != SYNTHETIC_POOL_TARGET_COUNT
    ):
        raise ValueError(
            f"verified_seals_by_target_id must contain all {SYNTHETIC_POOL_TARGET_COUNT} target seals."
        )
    for tid, seal_doc in verified_seals_by_target_id.items():
        if (
            not isinstance(seal_doc, Mapping)
            or seal_doc.get("target_id") != tid
            or seal_doc.get("custodian_id") != checked_custodian_id
            or validate_strict_bool(
                seal_doc.get("custodian_enclave_locked"),
                field_name=f"verified_seals_by_target_id[{tid}].custodian_enclave_locked",
            )
            is not False
        ):
            raise ValueError(
                f"verified_seals_by_target_id[{tid!r}] is not a valid pre-execution Custodian seal for {checked_custodian_id!r}."
            )

    rt_status = stamp_result_free_receipt(
        {
            "schema": STAGE3_RUNTIME_CUSTODY_UNMATERIALIZED_STATUS_SCHEMA,
            "synthetic_fixture": True,
            "stage3_status": (
                "pre_execution_schedules_and_custodian_seals_bound_runtime_ordering_not_materialized"
            ),
            "custodian_id": checked_custodian_id,
            "custodian_sealed_target_count": len(verified_seals_by_target_id),
            "schedules_aggregate_sha256": checked_sched_agg_sha,
            "runtime_ordering_materialized": False,
            "start_receipts_materialized": False,
            "terminal_events_materialized": False,
            "unlock_authorizations_materialized": False,
            "runtime_execution_events_fabricated": False,
            "start_receipt_count": 0,
            "terminal_event_count": 0,
            "unlock_authorization_count": 0,
        }
    )
    rt_status["runtime_custody_status_sha256"] = canonical_json_sha256(
        rt_status
    )
    return rt_status
def _collect_forbidden_pdb_accessions(
    pool: Mapping[str, Any],
    intake_assembly: Mapping[str, Any],
) -> tuple[str, ...]:
    acc_set: set[str] = set()
    for tup in pool["targets"]:
        acc_set.add(str(tup["private_accession"]).upper())
    for excl_acc in intake_assembly["dev_exclusions_receipt"][
        "excluded_accessions"
    ]:
        acc_set.add(str(excl_acc).upper())
    return tuple(sorted(acc_set))


def assemble_stage3_human_and_custody_contracts(
    pool: Mapping[str, Any] | None = None,
    *,
    intake_assembly: Mapping[str, Any] | None = None,
    rsleep_assembly: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble and verify 48-target human allocation, qualifications, identity authority, schedules, Custodian seals, and bounded session packet projections."""
    active_pool = (
        build_synthetic_stage3_source_pool()
        if pool is None
        else pool
    )
    active_intake = (
        assemble_stage3_intake_and_quota_contracts(active_pool)
        if intake_assembly is None
        else intake_assembly
    )
    active_rsleep = (
        assemble_stage3_rsleep_contracts(
            active_pool, intake_assembly=active_intake
        )
        if rsleep_assembly is None
        else rsleep_assembly
    )

    forbidden_pdb_accessions = _collect_forbidden_pdb_accessions(
        active_pool, active_intake
    )
    target_inputs_by_id, frozen_input_tuples_by_id = (
        build_human_target_inputs_from_sources(active_pool, active_rsleep)
    )
    (
        refiner_qualifications_input,
        refiner_source_attestation_bytes_by_id,
        refiner_qualification_receipts_by_id,
    ) = build_synthetic_refiner_qualifications()

    allocation_authority_dict = build_synthetic_human_allocation_authority_dict(
        active_pool, target_inputs_by_id
    )
    allocation_authority_bytes = canonical_json_bytes(allocation_authority_dict)
    allocation_authority_sha256 = sha256_bytes(
        allocation_authority_bytes,
        field_name="independent_allocation_authority_bytes",
    )

    allocation_contract = build_private_human_allocation_and_schedule_contract(
        contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
        independent_authority=allocation_authority_bytes,
        target_inputs_by_id=target_inputs_by_id,
        refiner_qualifications=refiner_qualifications_input,
        default_track_id="clean_null",
        human_scheduled_disposition="pending_human_session",
        schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
        synthetic_fixture=True,
        forbidden_pdb_accessions=forbidden_pdb_accessions,
    )
    verified_allocation = verify_private_human_allocation_and_schedule_contract(
        allocation_contract,
        independent_authority=allocation_authority_bytes,
        target_inputs_by_id=target_inputs_by_id,
        refiner_qualifications=refiner_qualifications_input,
        expected_schedules_by_target_id=allocation_contract[
            "schedules_by_target_id"
        ],
        expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
        default_track_id="clean_null",
        human_scheduled_disposition="pending_human_session",
        schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
        forbidden_pdb_accessions=forbidden_pdb_accessions,
    )
    if (
        verified_allocation != allocation_contract
        or allocation_contract.get("public_packets_projected") is not False
    ):
        raise ValueError(
            "allocation_contract failed replay verification or modified public_packets_projected."
        )

    (
        identity_authority_dict,
        identity_authority_bytes,
        identity_authority_source_sha256,
    ) = build_synthetic_human_identity_authority_bytes(active_pool)

    derived_identity_authority = validate_and_derive_human_identity_authority(
        identity_authority_bytes,
        verified_allocation_contract=allocation_contract,
        expected_identity_authority_sha256=identity_authority_source_sha256,
        supplementary_forbidden_pdb_accessions=forbidden_pdb_accessions,
    )
    if (
        derived_identity_authority.get("source_carrier_kind")
        != "raw_utf8_json_bytes"
        or derived_identity_authority.get("identity_authority_source_sha256")
        != identity_authority_source_sha256
    ):
        raise ValueError(
            "derived_identity_authority carrier kind or source SHA-256 mismatch."
        )

    custodian_seals_by_target_id: dict[str, dict[str, Any]] = {}
    custodian_seal_sha256_by_target_id: dict[str, str] = {}
    for tup in active_pool["targets"]:
        tid = str(tup["target_id"])
        rs_b = active_rsleep["targets_by_id"][tid]
        sched = allocation_contract["schedules_by_target_id"][tid]
        verify_rsleep_comparative_schedule(
            sched,
            expected_target_id=tid,
            expected_schedule_sha256=allocation_contract[
                "schedule_sha256_by_target_id"
            ][tid],
        )
        seal = build_rsleep_custodian_seal(
            seal_id=f"seal_stage3_{tid}",
            target_id=tid,
            custodian_id=SYNTHETIC_CUSTODIAN_ID,
            seal_nonce=f"nonce_stage3_seal_{tid}_v1",
            synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
            comparative_schedule=sched,
            parent_mtz_bytes=rs_b["parent_mtz_bytes"],
            common_analysis_derivative_bytes=rs_b[
                "common_analysis_derivative_bytes"
            ],
            hygiene_matched_pre_rsleep_control_bytes=rs_b[
                "hygiene_matched_pre_rsleep_control_bytes"
            ],
            starting_model_bytes=tup["model_bytes"],
            allowed_restraints=tup["allowed_restraints"],
            allowed_restraint_bytes_by_id=tup["allowed_restraint_bytes_by_id"],
            plan_receipt=rs_b["plan_receipt"],
            transformation_manifest=rs_b["transformation_manifest"],
        )
        verified_seal = verify_rsleep_custodian_seal(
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
            allowed_restraint_bytes_by_id=tup["allowed_restraint_bytes_by_id"],
            plan_receipt=rs_b["plan_receipt"],
            transformation_manifest=rs_b["transformation_manifest"],
            expected_target_id=tid,
        )
        if (
            verified_seal != seal
            or verified_seal.get("parent_mtz_sha256")
            != rs_b["parent_mtz_sha256"]
        ):
            raise ValueError(
                f"{tid}: Custodian seal failed replay verification."
            )
        custodian_seals_by_target_id[tid] = seal
        custodian_seal_sha256_by_target_id[tid] = seal["custodian_seal_sha256"]

    verified_sessions_by_id = {
        str(s["session_id"]): s for s in allocation_contract["verified_sessions"]
    }
    materialized_session_projections_by_id: dict[str, dict[str, Any]] = {}
    materialized_session_delivery_by_id: dict[str, dict[str, Any]] = {}
    executor_packet_sha256_by_session_id: dict[str, str] = {}
    assessor_packet_sha256_by_session_id: dict[str, str] = {}
    private_session_audit_sha256_by_session_id: dict[str, str] = {}

    for sid in REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS:
        if sid not in verified_sessions_by_id:
            raise ValueError(
                f"Representative human session {sid!r} is missing from verified_sessions."
            )
        v_sess = verified_sessions_by_id[sid]
        tid = str(v_sess["target_id"])
        tup = active_pool["targets_by_id"][tid]
        rs_b = active_rsleep["targets_by_id"][tid]
        seal = custodian_seals_by_target_id[tid]
        priv_meta = {
            "custodian_intake_note": f"private_intake_note_{sid}_{tid}",
            "internal_review_tag": f"internal_review_{sid}",
        }
        readout_spec = {
            "readout_contract_id": f"private_readout_{sid}_{tid}",
            "sleep_evaluation_deferred": True,
        }
        proj_bundle = build_human_session_packet_projections(
            session_id=sid,
            allocation_contract=allocation_contract,
            independent_authority=allocation_authority_bytes,
            independent_identity_authority=identity_authority_bytes,
            expected_identity_authority_sha256=identity_authority_source_sha256,
            target_inputs_by_id=target_inputs_by_id,
            refiner_qualifications=refiner_qualifications_input,
            custodian_seal=seal,
            expected_custodian_id=SYNTHETIC_CUSTODIAN_ID,
            expected_synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
            parent_mtz_bytes=rs_b["parent_mtz_bytes"],
            forbidden_pdb_accessions=forbidden_pdb_accessions,
            common_analysis_derivative_bytes=rs_b[
                "common_analysis_derivative_bytes"
            ],
            hygiene_matched_pre_rsleep_control_bytes=rs_b[
                "hygiene_matched_pre_rsleep_control_bytes"
            ],
            starting_model_bytes=tup["model_bytes"],
            allowed_restraint_bytes_by_id=tup["allowed_restraint_bytes_by_id"],
            plan_receipt=rs_b["plan_receipt"],
            transformation_manifest=rs_b["transformation_manifest"],
            private_packet_metadata=priv_meta,
            readout_contract=readout_spec,
            expected_schedules_by_target_id=allocation_contract[
                "schedules_by_target_id"
            ],
            expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
            default_track_id="clean_null",
            human_scheduled_disposition="pending_human_session",
            schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
            synthetic_fixture=True,
        )
        reverified_bundle = verify_human_session_packet_projections(
            proj_bundle,
            session_id=sid,
            allocation_contract=allocation_contract,
            independent_authority=allocation_authority_bytes,
            independent_identity_authority=identity_authority_bytes,
            expected_identity_authority_sha256=identity_authority_source_sha256,
            target_inputs_by_id=target_inputs_by_id,
            refiner_qualifications=refiner_qualifications_input,
            custodian_seal=seal,
            expected_custodian_id=SYNTHETIC_CUSTODIAN_ID,
            expected_synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
            parent_mtz_bytes=rs_b["parent_mtz_bytes"],
            forbidden_pdb_accessions=forbidden_pdb_accessions,
            common_analysis_derivative_bytes=rs_b[
                "common_analysis_derivative_bytes"
            ],
            hygiene_matched_pre_rsleep_control_bytes=rs_b[
                "hygiene_matched_pre_rsleep_control_bytes"
            ],
            starting_model_bytes=tup["model_bytes"],
            allowed_restraint_bytes_by_id=tup["allowed_restraint_bytes_by_id"],
            plan_receipt=rs_b["plan_receipt"],
            transformation_manifest=rs_b["transformation_manifest"],
            private_packet_metadata=priv_meta,
            readout_contract=readout_spec,
            expected_schedules_by_target_id=allocation_contract[
                "schedules_by_target_id"
            ],
            expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
            default_track_id="clean_null",
            human_scheduled_disposition="pending_human_session",
            schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
        )
        if reverified_bundle != proj_bundle:
            raise ValueError(
                f"{sid}: session packet projections failed replay verification."
            )
        exec_pkt = proj_bundle["executor_packet"]
        ass_pkt = proj_bundle["assessor_packet"]
        priv_audit = proj_bundle["private_session_audit"]
        exec_id = str(exec_pkt["executor_packet_id"])
        ass_id = str(ass_pkt["assessor_packet_id"])
        exec_dir_rel = f"public_packets/executor/{exec_id}"
        ass_dir_rel = f"public_packets/assessor/{ass_id}"
        exec_art_relpaths: dict[str, str] = {}
        ass_art_relpaths: dict[str, str] = {}
        for b_entry in priv_audit["private_to_public_artifact_bindings"]:
            role_key = (
                f"allowed_restraint:{b_entry['public_restraint_id']}"
                if b_entry["role"] == "allowed_restraint"
                else str(b_entry["role"])
            )
            pub_rel = str(b_entry["public_relpath"])
            exec_art_relpaths[role_key] = f"{exec_dir_rel}/{pub_rel}"
            ass_art_relpaths[role_key] = f"{ass_dir_rel}/{pub_rel}"

        materialized_session_projections_by_id[sid] = proj_bundle
        executor_packet_sha256_by_session_id[sid] = str(
            exec_pkt["executor_packet_sha256"]
        )
        assessor_packet_sha256_by_session_id[sid] = str(
            ass_pkt["assessor_packet_sha256"]
        )
        private_session_audit_sha256_by_session_id[sid] = str(
            priv_audit["private_session_audit_sha256"]
        )
        materialized_session_delivery_by_id[sid] = {
            "session_id": sid,
            "target_id": tid,
            "refiner_id": str(v_sess["refiner_id"]),
            "role": str(v_sess["role"]),
            "participation_kind": str(v_sess["participation_kind"]),
            "repeat_of": v_sess["repeat_of"],
            "executor_packet_id": exec_id,
            "executor_bundle_dir_relpath": exec_dir_rel,
            "executor_packet_json_relpath": (
                f"{exec_dir_rel}/executor_packet.json"
            ),
            "executor_delivered_artifact_relpaths_by_role": exec_art_relpaths,
            "assessor_packet_id": ass_id,
            "assessor_bundle_dir_relpath": ass_dir_rel,
            "assessor_packet_json_relpath": (
                f"{ass_dir_rel}/assessor_packet.json"
            ),
            "assessor_delivered_artifact_relpaths_by_role": ass_art_relpaths,
            "private_session_audit_relpath": (
                f"private/human/session_audits/{sid}_private_session_audit.json"
            ),
            "private_packet_metadata": priv_meta,
            "readout_contract": readout_spec,
        }

    session_coverage_ledger, non_materialized_session_ids = (
        _build_human_session_coverage_ledger(
            contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
            human_allocation_contract_sha256=allocation_contract[
                "human_allocation_contract_sha256"
            ],
            verified_sessions=allocation_contract["verified_sessions"],
            materialized_session_ids=REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS,
            materialized_projections_by_id=(
                materialized_session_projections_by_id
            ),
        )
    )

    runtime_custody_status = _build_unmaterialized_runtime_custody_status(
        custodian_id=SYNTHETIC_CUSTODIAN_ID,
        verified_seals_by_target_id=custodian_seals_by_target_id,
        schedules_aggregate_sha256=allocation_contract[
            "schedules_aggregate_sha256"
        ],
    )

    summary_receipt = stamp_result_free_receipt(
        {
            "schema": STAGE3_HUMAN_AND_CUSTODY_ASSEMBLY_SCHEMA,
            "synthetic_fixture": True,
            "contract_id": HUMAN_ALLOCATION_CONTRACT_ID,
            "human_allocation_contract_sha256": allocation_contract[
                "human_allocation_contract_sha256"
            ],
            "allocation_authority_sha256": allocation_authority_sha256,
            "identity_authority_source_carrier_kind": "raw_utf8_json_bytes",
            "identity_authority_source_sha256": (
                identity_authority_source_sha256
            ),
            "identity_authority_normalized_sha256": derived_identity_authority[
                "identity_authority_normalized_sha256"
            ],
            "schedules_aggregate_sha256": allocation_contract[
                "schedules_aggregate_sha256"
            ],
            "custodian_seal_sha256_by_target_id": (
                custodian_seal_sha256_by_target_id
            ),
            "materialized_session_ids": list(
                REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS
            ),
            "non_materialized_session_count": len(
                non_materialized_session_ids
            ),
            "executor_packet_sha256_by_session_id": (
                executor_packet_sha256_by_session_id
            ),
            "assessor_packet_sha256_by_session_id": (
                assessor_packet_sha256_by_session_id
            ),
            "private_session_audit_sha256_by_session_id": (
                private_session_audit_sha256_by_session_id
            ),
            "session_coverage_ledger_sha256": session_coverage_ledger[
                "session_coverage_ledger_sha256"
            ],
            "runtime_custody_status_sha256": runtime_custody_status[
                "runtime_custody_status_sha256"
            ],
            "runtime_ordering_materialized": False,
        }
    )
    summary_receipt["human_and_custody_assembly_sha256"] = (
        canonical_json_sha256(summary_receipt)
    )

    return {
        "schema": STAGE3_HUMAN_AND_CUSTODY_ASSEMBLY_SCHEMA,
        "synthetic_fixture": True,
        "forbidden_pdb_accessions": list(forbidden_pdb_accessions),
        "target_inputs_by_id": target_inputs_by_id,
        "frozen_input_tuples_by_id": frozen_input_tuples_by_id,
        "refiner_source_attestation_bytes_by_id": (
            refiner_source_attestation_bytes_by_id
        ),
        "refiner_qualification_receipts_by_id": (
            refiner_qualification_receipts_by_id
        ),
        "refiner_qualifications_input": refiner_qualifications_input,
        "independent_allocation_authority_dict": allocation_authority_dict,
        "independent_allocation_authority_bytes": allocation_authority_bytes,
        "independent_allocation_authority_sha256": allocation_authority_sha256,
        "independent_identity_authority_dict": identity_authority_dict,
        "independent_identity_authority_bytes": identity_authority_bytes,
        "identity_authority_source_sha256": identity_authority_source_sha256,
        "derived_identity_authority": derived_identity_authority,
        "allocation_contract": allocation_contract,
        "custodian_id": SYNTHETIC_CUSTODIAN_ID,
        "synthetic_hmac_key": SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
        "custodian_seals_by_target_id": custodian_seals_by_target_id,
        "custodian_seal_sha256_by_target_id": (
            custodian_seal_sha256_by_target_id
        ),
        "materialized_session_ids": list(
            REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS
        ),
        "non_materialized_session_ids": non_materialized_session_ids,
        "materialized_session_projections_by_id": (
            materialized_session_projections_by_id
        ),
        "materialized_session_delivery_by_id": (
            materialized_session_delivery_by_id
        ),
        "session_coverage_ledger": session_coverage_ledger,
        "runtime_custody_status": runtime_custody_status,
        "summary_receipt": summary_receipt,
        **{
            k: summary_receipt[k]
            for k in (
                "registration_status",
                "held_out_enrolled",
                "frozen_result_free",
                "execution_authorized",
                "outcomes_included",
                "selected_identifier",
            )
        },
    }


def verify_stage3_human_and_custody_contracts(
    human_and_custody: Mapping[str, Any],
    *,
    pool: Mapping[str, Any],
    intake_assembly: Mapping[str, Any],
    rsleep_assembly: Mapping[str, Any],
) -> dict[str, Any]:
    """Verify the Stage 3 human allocation, qualification, identity authority, comparative schedules, Custodian seals, and bounded session packet projections via full source replay."""
    if not isinstance(human_and_custody, Mapping):
        raise ValueError("assemblies.human_and_custody must be a mapping.")
    assert_no_forged_status_claims(
        human_and_custody, context="assemblies.human_and_custody"
    )

    expected_forbidden_accessions = _collect_forbidden_pdb_accessions(
        pool, intake_assembly
    )
    raw_forbidden = human_and_custody.get("forbidden_pdb_accessions")
    if (
        not isinstance(raw_forbidden, list)
        or tuple(raw_forbidden) != expected_forbidden_accessions
    ):
        raise ValueError(
            "human_and_custody.forbidden_pdb_accessions disagrees with pool + intake dev_exclusions."
        )

    expected_target_inputs_by_id, expected_frozen_tuples_by_id = (
        build_human_target_inputs_from_sources(pool, rsleep_assembly)
    )
    raw_target_inputs = human_and_custody.get("target_inputs_by_id")
    raw_frozen_tuples = human_and_custody.get("frozen_input_tuples_by_id")
    if (
        not isinstance(raw_target_inputs, Mapping)
        or not isinstance(raw_frozen_tuples, Mapping)
        or set(raw_target_inputs.keys())
        != set(expected_target_inputs_by_id.keys())
        or set(raw_frozen_tuples.keys())
        != set(expected_frozen_tuples_by_id.keys())
    ):
        raise ValueError(
            "human_and_custody target_inputs_by_id or frozen_input_tuples_by_id keys do not cover all 48 targets."
        )
    for tid, exp_in in expected_target_inputs_by_id.items():
        got_in = raw_target_inputs[tid]
        got_tup = raw_frozen_tuples[tid]
        exp_tup = expected_frozen_tuples_by_id[tid]
        if (
            got_in != exp_in
            or not _strict_value_and_type_equal(got_in, exp_in)
            or got_tup != exp_tup
            or not _strict_value_and_type_equal(got_tup, exp_tup)
            or canonical_json_bytes(got_tup) != canonical_json_bytes(exp_tup)
        ):
            raise ValueError(
                f"human_and_custody.{tid}: target_inputs_by_id or frozen_input_tuples_by_id disagrees with source_pool and rsleep."
            )

    (
        expected_quals_input,
        expected_att_bytes_by_id,
        expected_qual_receipts_by_id,
    ) = build_synthetic_refiner_qualifications()
    raw_att_bytes_by_id = human_and_custody.get(
        "refiner_source_attestation_bytes_by_id"
    )
    raw_qual_receipts_by_id = human_and_custody.get(
        "refiner_qualification_receipts_by_id"
    )
    raw_quals_input = human_and_custody.get("refiner_qualifications_input")
    if (
        not isinstance(raw_att_bytes_by_id, Mapping)
        or not isinstance(raw_qual_receipts_by_id, Mapping)
        or not isinstance(raw_quals_input, list)
        or raw_att_bytes_by_id != expected_att_bytes_by_id
        or not _strict_value_and_type_equal(
            raw_att_bytes_by_id, expected_att_bytes_by_id
        )
        or raw_qual_receipts_by_id != expected_qual_receipts_by_id
        or not _strict_value_and_type_equal(
            raw_qual_receipts_by_id, expected_qual_receipts_by_id
        )
        or raw_quals_input != expected_quals_input
        or not _strict_value_and_type_equal(
            raw_quals_input, expected_quals_input
        )
    ):
        raise ValueError(
            "human_and_custody refiner qualification source attestations or receipts disagree with expected source replay."
        )

    expected_alloc_auth_dict = build_synthetic_human_allocation_authority_dict(
        pool, expected_target_inputs_by_id
    )
    expected_alloc_auth_bytes = canonical_json_bytes(expected_alloc_auth_dict)
    expected_alloc_auth_sha = sha256_bytes(
        expected_alloc_auth_bytes,
        field_name="expected_alloc_auth_bytes",
    )
    raw_alloc_auth_dict = human_and_custody.get(
        "independent_allocation_authority_dict"
    )
    raw_alloc_auth_bytes = human_and_custody.get(
        "independent_allocation_authority_bytes"
    )
    raw_alloc_auth_sha = human_and_custody.get(
        "independent_allocation_authority_sha256"
    )
    if (
        not isinstance(raw_alloc_auth_dict, Mapping)
        or not isinstance(raw_alloc_auth_bytes, bytes)
        or raw_alloc_auth_dict != expected_alloc_auth_dict
        or not _strict_value_and_type_equal(
            raw_alloc_auth_dict, expected_alloc_auth_dict
        )
        or raw_alloc_auth_bytes != expected_alloc_auth_bytes
        or raw_alloc_auth_sha != expected_alloc_auth_sha
    ):
        raise ValueError(
            "human_and_custody independent_allocation_authority dict, bytes, or SHA-256 disagrees with source replay."
        )

    raw_alloc_contract = human_and_custody.get("allocation_contract")
    if not isinstance(raw_alloc_contract, Mapping):
        raise ValueError(
            "human_and_custody.allocation_contract must be a mapping."
        )
    if (
        validate_strict_bool(
            raw_alloc_contract.get("public_packets_projected"),
            field_name="human_and_custody.allocation_contract.public_packets_projected",
        )
        is not False
    ):
        raise ValueError(
            "human_and_custody.allocation_contract.public_packets_projected must remain False."
        )
    reverified_alloc = verify_private_human_allocation_and_schedule_contract(
        raw_alloc_contract,
        independent_authority=raw_alloc_auth_bytes,
        target_inputs_by_id=raw_target_inputs,
        refiner_qualifications=raw_quals_input,
        expected_schedules_by_target_id=raw_alloc_contract.get(
            "schedules_by_target_id"
        ),
        expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
        default_track_id="clean_null",
        human_scheduled_disposition="pending_human_session",
        schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
        forbidden_pdb_accessions=expected_forbidden_accessions,
    )
    if (
        reverified_alloc != raw_alloc_contract
        or not _strict_value_and_type_equal(
            raw_alloc_contract, reverified_alloc
        )
        or canonical_json_bytes(raw_alloc_contract)
        != canonical_json_bytes(reverified_alloc)
    ):
        raise ValueError(
            "human_and_custody.allocation_contract disagrees with verify_private_human_allocation_and_schedule_contract replay."
        )

    (
        expected_id_auth_dict,
        expected_id_auth_bytes,
        expected_id_auth_sha,
    ) = build_synthetic_human_identity_authority_bytes(pool)
    raw_id_auth_dict = human_and_custody.get(
        "independent_identity_authority_dict"
    )
    raw_id_auth_bytes = human_and_custody.get(
        "independent_identity_authority_bytes"
    )
    raw_id_auth_sha = human_and_custody.get(
        "identity_authority_source_sha256"
    )
    if not isinstance(raw_id_auth_bytes, bytes):
        raise ValueError(
            "human_and_custody.independent_identity_authority_bytes must be raw UTF-8 JSON bytes."
        )
    if (
        not isinstance(raw_id_auth_dict, Mapping)
        or raw_id_auth_dict != expected_id_auth_dict
        or not _strict_value_and_type_equal(
            raw_id_auth_dict, expected_id_auth_dict
        )
        or raw_id_auth_bytes != expected_id_auth_bytes
        or raw_id_auth_sha != expected_id_auth_sha
    ):
        raise ValueError(
            "human_and_custody independent_identity_authority dict, bytes, or SHA-256 disagrees with pool source replay."
        )

    reverified_derived_id_auth = validate_and_derive_human_identity_authority(
        raw_id_auth_bytes,
        verified_allocation_contract=reverified_alloc,
        expected_identity_authority_sha256=expected_id_auth_sha,
        supplementary_forbidden_pdb_accessions=expected_forbidden_accessions,
    )
    raw_derived_id_auth = human_and_custody.get("derived_identity_authority")
    if (
        not isinstance(raw_derived_id_auth, Mapping)
        or raw_derived_id_auth.get("source_carrier_kind")
        != "raw_utf8_json_bytes"
        or raw_derived_id_auth != reverified_derived_id_auth
        or not _strict_value_and_type_equal(
            raw_derived_id_auth, reverified_derived_id_auth
        )
        or canonical_json_bytes(raw_derived_id_auth)
        != canonical_json_bytes(reverified_derived_id_auth)
    ):
        raise ValueError(
            "human_and_custody.derived_identity_authority disagrees with validate_and_derive_human_identity_authority replay."
        )

    if (
        human_and_custody.get("custodian_id") != SYNTHETIC_CUSTODIAN_ID
        or human_and_custody.get("synthetic_hmac_key")
        != SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES
    ):
        raise ValueError(
            "human_and_custody custodian_id or synthetic_hmac_key disagrees with expected synthetic Custodian credentials."
        )

    raw_seals_by_tid = human_and_custody.get("custodian_seals_by_target_id")
    raw_seal_shas_by_tid = human_and_custody.get(
        "custodian_seal_sha256_by_target_id"
    )
    expected_tids = [str(t["target_id"]) for t in pool["targets"]]
    if (
        not isinstance(raw_seals_by_tid, Mapping)
        or not isinstance(raw_seal_shas_by_tid, Mapping)
        or list(raw_seals_by_tid.keys()) != expected_tids
        or list(raw_seal_shas_by_tid.keys()) != expected_tids
    ):
        raise ValueError(
            "human_and_custody custodian_seals_by_target_id or custodian_seal_sha256_by_target_id must cover all 48 targets in order."
        )

    expected_seal_shas_by_tid: dict[str, str] = {}
    reverified_seals_by_tid: dict[str, dict[str, Any]] = {}
    for tup in pool["targets"]:
        tid = str(tup["target_id"])
        rs_b = rsleep_assembly["targets_by_id"][tid]
        sched = reverified_alloc["schedules_by_target_id"][tid]
        verify_rsleep_comparative_schedule(
            sched,
            expected_target_id=tid,
            expected_schedule_sha256=reverified_alloc[
                "schedule_sha256_by_target_id"
            ][tid],
        )
        raw_seal = raw_seals_by_tid[tid]
        reverified_seal = verify_rsleep_custodian_seal(
            raw_seal,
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
            allowed_restraint_bytes_by_id=tup["allowed_restraint_bytes_by_id"],
            plan_receipt=rs_b["plan_receipt"],
            transformation_manifest=rs_b["transformation_manifest"],
            expected_target_id=tid,
        )
        if (
            reverified_seal != raw_seal
            or not _strict_value_and_type_equal(raw_seal, reverified_seal)
            or canonical_json_bytes(raw_seal)
            != canonical_json_bytes(reverified_seal)
            or raw_seal_shas_by_tid[tid]
            != reverified_seal["custodian_seal_sha256"]
            or reverified_seal.get("parent_mtz_sha256")
            != rs_b["parent_mtz_sha256"]
        ):
            raise ValueError(
                f"human_and_custody.{tid}: custodian_seal disagrees with verify_rsleep_custodian_seal replay."
            )
        reverified_seals_by_tid[tid] = reverified_seal
        expected_seal_shas_by_tid[tid] = reverified_seal[
            "custodian_seal_sha256"
        ]

    raw_mat_sids = human_and_custody.get("materialized_session_ids")
    raw_mat_projs = human_and_custody.get(
        "materialized_session_projections_by_id"
    )
    raw_mat_delivery = human_and_custody.get(
        "materialized_session_delivery_by_id"
    )
    if (
        raw_mat_sids != list(REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS)
        or not isinstance(raw_mat_projs, Mapping)
        or not isinstance(raw_mat_delivery, Mapping)
        or list(raw_mat_projs.keys())
        != list(REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS)
        or list(raw_mat_delivery.keys())
        != list(REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS)
    ):
        raise ValueError(
            "human_and_custody materialized_session_ids, projections, or delivery descriptors do not match REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS."
        )

    verified_sessions_by_id = {
        str(s["session_id"]): s for s in reverified_alloc["verified_sessions"]
    }
    expected_exec_shas: dict[str, str] = {}
    expected_ass_shas: dict[str, str] = {}
    expected_audit_shas: dict[str, str] = {}

    for sid in REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS:
        v_sess = verified_sessions_by_id[sid]
        tid = str(v_sess["target_id"])
        tup = pool["targets_by_id"][tid]
        rs_b = rsleep_assembly["targets_by_id"][tid]
        seal = raw_seals_by_tid[tid]
        expected_priv_meta = {
            "custodian_intake_note": f"private_intake_note_{sid}_{tid}",
            "internal_review_tag": f"internal_review_{sid}",
        }
        expected_readout_spec = {
            "readout_contract_id": f"private_readout_{sid}_{tid}",
            "sleep_evaluation_deferred": True,
        }
        raw_proj = raw_mat_projs[sid]
        reverified_proj = verify_human_session_packet_projections(
            raw_proj,
            session_id=sid,
            allocation_contract=reverified_alloc,
            independent_authority=raw_alloc_auth_bytes,
            independent_identity_authority=raw_id_auth_bytes,
            expected_identity_authority_sha256=expected_id_auth_sha,
            target_inputs_by_id=raw_target_inputs,
            refiner_qualifications=raw_quals_input,
            custodian_seal=seal,
            expected_custodian_id=SYNTHETIC_CUSTODIAN_ID,
            expected_synthetic_hmac_key=SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES,
            parent_mtz_bytes=rs_b["parent_mtz_bytes"],
            forbidden_pdb_accessions=expected_forbidden_accessions,
            common_analysis_derivative_bytes=rs_b[
                "common_analysis_derivative_bytes"
            ],
            hygiene_matched_pre_rsleep_control_bytes=rs_b[
                "hygiene_matched_pre_rsleep_control_bytes"
            ],
            starting_model_bytes=tup["model_bytes"],
            allowed_restraint_bytes_by_id=tup["allowed_restraint_bytes_by_id"],
            plan_receipt=rs_b["plan_receipt"],
            transformation_manifest=rs_b["transformation_manifest"],
            private_packet_metadata=expected_priv_meta,
            readout_contract=expected_readout_spec,
            expected_schedules_by_target_id=reverified_alloc[
                "schedules_by_target_id"
            ],
            expected_contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
            default_track_id="clean_null",
            human_scheduled_disposition="pending_human_session",
            schedule_id_prefix=HUMAN_SCHEDULE_ID_PREFIX,
        )
        if (
            reverified_proj != raw_proj
            or not _strict_value_and_type_equal(raw_proj, reverified_proj)
            or canonical_json_bytes(raw_proj)
            != canonical_json_bytes(reverified_proj)
        ):
            raise ValueError(
                f"human_and_custody.{sid}: session packet projections disagree with verify_human_session_packet_projections replay."
            )
        exec_pkt = reverified_proj["executor_packet"]
        ass_pkt = reverified_proj["assessor_packet"]
        priv_audit = reverified_proj["private_session_audit"]
        exec_id = str(exec_pkt["executor_packet_id"])
        ass_id = str(ass_pkt["assessor_packet_id"])
        exec_dir_rel = f"public_packets/executor/{exec_id}"
        ass_dir_rel = f"public_packets/assessor/{ass_id}"
        expected_exec_art_rels: dict[str, str] = {}
        expected_ass_art_rels: dict[str, str] = {}
        for b_entry in priv_audit["private_to_public_artifact_bindings"]:
            role_key = (
                f"allowed_restraint:{b_entry['public_restraint_id']}"
                if b_entry["role"] == "allowed_restraint"
                else str(b_entry["role"])
            )
            pub_rel = str(b_entry["public_relpath"])
            expected_exec_art_rels[role_key] = f"{exec_dir_rel}/{pub_rel}"
            expected_ass_art_rels[role_key] = f"{ass_dir_rel}/{pub_rel}"
        expected_delivery = {
            "session_id": sid,
            "target_id": tid,
            "refiner_id": str(v_sess["refiner_id"]),
            "role": str(v_sess["role"]),
            "participation_kind": str(v_sess["participation_kind"]),
            "repeat_of": v_sess["repeat_of"],
            "executor_packet_id": exec_id,
            "executor_bundle_dir_relpath": exec_dir_rel,
            "executor_packet_json_relpath": (
                f"{exec_dir_rel}/executor_packet.json"
            ),
            "executor_delivered_artifact_relpaths_by_role": (
                expected_exec_art_rels
            ),
            "assessor_packet_id": ass_id,
            "assessor_bundle_dir_relpath": ass_dir_rel,
            "assessor_packet_json_relpath": (
                f"{ass_dir_rel}/assessor_packet.json"
            ),
            "assessor_delivered_artifact_relpaths_by_role": (
                expected_ass_art_rels
            ),
            "private_session_audit_relpath": (
                f"private/human/session_audits/{sid}_private_session_audit.json"
            ),
            "private_packet_metadata": expected_priv_meta,
            "readout_contract": expected_readout_spec,
        }
        got_delivery = raw_mat_delivery[sid]
        if (
            got_delivery != expected_delivery
            or not _strict_value_and_type_equal(
                got_delivery, expected_delivery
            )
            or canonical_json_bytes(got_delivery)
            != canonical_json_bytes(expected_delivery)
        ):
            raise ValueError(
                f"human_and_custody.{sid}: delivery descriptor disagrees with verified session projection."
            )
        expected_exec_shas[sid] = str(exec_pkt["executor_packet_sha256"])
        expected_ass_shas[sid] = str(ass_pkt["assessor_packet_sha256"])
        expected_audit_shas[sid] = str(
            priv_audit["private_session_audit_sha256"]
        )

    expected_cov_ledger, expected_non_mat_sids = (
        _build_human_session_coverage_ledger(
            contract_id=HUMAN_ALLOCATION_CONTRACT_ID,
            human_allocation_contract_sha256=reverified_alloc[
                "human_allocation_contract_sha256"
            ],
            verified_sessions=reverified_alloc["verified_sessions"],
            materialized_session_ids=REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS,
            materialized_projections_by_id=raw_mat_projs,
        )
    )
    if (
        human_and_custody.get("non_materialized_session_ids")
        != expected_non_mat_sids
    ):
        raise ValueError(
            "human_and_custody.non_materialized_session_ids disagrees with verified_sessions."
        )

    raw_cov_ledger = human_and_custody.get("session_coverage_ledger")
    if not isinstance(raw_cov_ledger, Mapping):
        raise ValueError(
            "human_and_custody.session_coverage_ledger must be a mapping."
        )
    assert_no_forged_status_claims(
        raw_cov_ledger,
        context="human_and_custody.session_coverage_ledger",
    )
    _verify_result_free_status_fields(
        raw_cov_ledger,
        context="human_and_custody.session_coverage_ledger",
    )
    cov_sha = validate_sha256(
        raw_cov_ledger.get("session_coverage_ledger_sha256"),
        field_name="session_coverage_ledger.session_coverage_ledger_sha256",
    )
    cov_without_sha = {
        k: v
        for k, v in raw_cov_ledger.items()
        if k != "session_coverage_ledger_sha256"
    }
    if canonical_json_sha256(cov_without_sha) != cov_sha:
        raise ValueError(
            "human_and_custody.session_coverage_ledger self-digest session_coverage_ledger_sha256 mismatch."
        )
    if (
        raw_cov_ledger != expected_cov_ledger
        or not _strict_value_and_type_equal(
            raw_cov_ledger, expected_cov_ledger
        )
        or canonical_json_bytes(raw_cov_ledger)
        != canonical_json_bytes(expected_cov_ledger)
        or cov_sha != expected_cov_ledger["session_coverage_ledger_sha256"]
    ):
        raise ValueError(
            "human_and_custody.session_coverage_ledger disagrees with authoritative source replay from verified_sessions and materialized projections."
        )

    raw_rt_status = human_and_custody.get("runtime_custody_status")
    if not isinstance(raw_rt_status, Mapping):
        raise ValueError(
            "human_and_custody.runtime_custody_status must be a mapping."
        )
    assert_no_forged_status_claims(
        raw_rt_status,
        context="human_and_custody.runtime_custody_status",
    )
    _verify_result_free_status_fields(
        raw_rt_status,
        context="human_and_custody.runtime_custody_status",
    )
    for rt_false_key in (
        "runtime_ordering_materialized",
        "start_receipts_materialized",
        "terminal_events_materialized",
        "unlock_authorizations_materialized",
        "runtime_execution_events_fabricated",
    ):
        if (
            validate_strict_bool(
                raw_rt_status.get(rt_false_key),
                field_name=f"runtime_custody_status.{rt_false_key}",
            )
            is not False
        ):
            raise ValueError(
                f"runtime_custody_status.{rt_false_key} must be False."
            )
    for rt_zero_key in (
        "start_receipt_count",
        "terminal_event_count",
        "unlock_authorization_count",
    ):
        if (
            validate_strict_int(
                raw_rt_status.get(rt_zero_key),
                field_name=f"runtime_custody_status.{rt_zero_key}",
                min_value=0,
                max_value=0,
            )
            != 0
        ):
            raise ValueError(f"runtime_custody_status.{rt_zero_key} must be 0.")
    rt_sha = validate_sha256(
        raw_rt_status.get("runtime_custody_status_sha256"),
        field_name="runtime_custody_status.runtime_custody_status_sha256",
    )
    rt_without_sha = {
        k: v
        for k, v in raw_rt_status.items()
        if k != "runtime_custody_status_sha256"
    }
    if canonical_json_sha256(rt_without_sha) != rt_sha:
        raise ValueError(
            "human_and_custody.runtime_custody_status self-digest runtime_custody_status_sha256 mismatch."
        )
    expected_rt_status = _build_unmaterialized_runtime_custody_status(
        custodian_id=SYNTHETIC_CUSTODIAN_ID,
        verified_seals_by_target_id=reverified_seals_by_tid,
        schedules_aggregate_sha256=reverified_alloc[
            "schedules_aggregate_sha256"
        ],
    )
    if (
        raw_rt_status != expected_rt_status
        or not _strict_value_and_type_equal(raw_rt_status, expected_rt_status)
        or canonical_json_bytes(raw_rt_status)
        != canonical_json_bytes(expected_rt_status)
        or rt_sha != expected_rt_status["runtime_custody_status_sha256"]
    ):
        raise ValueError(
            "human_and_custody.runtime_custody_status disagrees with authoritative source replay from verified Custodian seals and schedules."
        )

    return _verify_carrier_and_summary_receipt(
        human_and_custody,
        context="assemblies.human_and_custody",
        expected_schema=STAGE3_HUMAN_AND_CUSTODY_ASSEMBLY_SCHEMA,
        summary_sha_key="human_and_custody_assembly_sha256",
        expected_summary_fields={
            "contract_id": HUMAN_ALLOCATION_CONTRACT_ID,
            "human_allocation_contract_sha256": reverified_alloc[
                "human_allocation_contract_sha256"
            ],
            "allocation_authority_sha256": expected_alloc_auth_sha,
            "identity_authority_source_carrier_kind": "raw_utf8_json_bytes",
            "identity_authority_source_sha256": expected_id_auth_sha,
            "identity_authority_normalized_sha256": reverified_derived_id_auth[
                "identity_authority_normalized_sha256"
            ],
            "schedules_aggregate_sha256": reverified_alloc[
                "schedules_aggregate_sha256"
            ],
            "custodian_seal_sha256_by_target_id": expected_seal_shas_by_tid,
            "materialized_session_ids": list(
                REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS
            ),
            "non_materialized_session_count": len(expected_non_mat_sids),
            "executor_packet_sha256_by_session_id": expected_exec_shas,
            "assessor_packet_sha256_by_session_id": expected_ass_shas,
            "private_session_audit_sha256_by_session_id": expected_audit_shas,
            "session_coverage_ledger_sha256": cov_sha,
            "runtime_custody_status_sha256": rt_sha,
            "runtime_ordering_materialized": False,
        },
    )


# ---------------------------------------------------------------------------
# 7. Unified Internal Source-Contract Assemblies Coordinator & Verifier
# ---------------------------------------------------------------------------


def _verify_result_free_status_fields(
    mapping: Mapping[str, Any],
    *,
    context: str,
) -> None:
    """Verify required result-free status invariants and null provider/identifier selection on a mapping."""
    if not isinstance(mapping, Mapping):
        raise ValueError(f"{context} must be a mapping.")
    if mapping.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"{context}.registration_status must be {REGISTRATION_STATUS!r}, "
            f"got {mapping.get('registration_status')!r}."
        )
    for false_flag in (
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
    ):
        if (
            validate_strict_bool(
                mapping.get(false_flag),
                field_name=f"{context}.{false_flag}",
            )
            is not False
        ):
            raise ValueError(f"{context}.{false_flag} must be False.")
    if (
        "selected_identifier" not in mapping
        or mapping.get("selected_identifier") is not None
    ):
        raise ValueError(
            f"{context}.selected_identifier must be present and None, "
            f"got {mapping.get('selected_identifier')!r}."
        )


def _verify_target_category_and_representative_booleans(
    target_view: Mapping[str, Any],
    *,
    tid: str,
    context: str,
) -> tuple[bool, str]:
    """Verify strict boolean types and category/representative bindings on a target view or summary receipt."""
    validate_strict_bool(
        target_view.get("include_ancillary_mtz_columns"),
        field_name=f"{context}.include_ancillary_mtz_columns",
    )
    holo_spec = target_view.get("holo_metal_spec")
    if not isinstance(holo_spec, Mapping):
        raise ValueError(f"{context}.holo_metal_spec must be a mapping.")
    is_holo_flag = validate_strict_bool(
        holo_spec.get("is_holo_or_metalloprotein"),
        field_name=f"{context}.holo_metal_spec.is_holo_or_metalloprotein",
    )
    has_org_lig_flag = validate_strict_bool(
        holo_spec.get("has_organic_ligand"),
        field_name=f"{context}.holo_metal_spec.has_organic_ligand",
    )
    has_metal_site_flag = validate_strict_bool(
        holo_spec.get("has_metal_site"),
        field_name=f"{context}.holo_metal_spec.has_metal_site",
    )
    holo_cat = validate_non_empty_str(
        holo_spec.get("category"),
        field_name=f"{context}.holo_metal_spec.category",
    )
    expected_holo_booleans_by_category: dict[str, tuple[bool, bool, bool]] = {
        "holo_metalloprotein": (True, True, True),
        "holo": (True, True, False),
        "metalloprotein": (True, False, True),
        "apo": (False, False, False),
    }
    if holo_cat not in expected_holo_booleans_by_category:
        raise ValueError(
            f"{context}.holo_metal_spec.category {holo_cat!r} is unsupported."
        )
    exp_is_holo, exp_has_org, exp_has_metal = (
        expected_holo_booleans_by_category[holo_cat]
    )
    if (
        is_holo_flag is not exp_is_holo
        or has_org_lig_flag is not exp_has_org
        or has_metal_site_flag is not exp_has_metal
    ):
        raise ValueError(
            f"{context}.holo_metal_spec boolean flags "
            f"(is_holo_or_metalloprotein={is_holo_flag!r}, "
            f"has_organic_ligand={has_org_lig_flag!r}, "
            f"has_metal_site={has_metal_site_flag!r}) disagree with "
            f"category {holo_cat!r}."
        )
    is_t16_rep_flag = validate_strict_bool(
        target_view.get("is_multi_chain_t16_representative"),
        field_name=f"{context}.is_multi_chain_t16_representative",
    )
    expected_is_t16_rep = tid in REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS
    if is_t16_rep_flag is not expected_is_t16_rep:
        raise ValueError(
            f"{context}.is_multi_chain_t16_representative={is_t16_rep_flag!r} "
            f"disagrees with REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS membership ({expected_is_t16_rep!r})."
        )
    is_active_site_rep_flag = validate_strict_bool(
        target_view.get("is_active_site_representative"),
        field_name=f"{context}.is_active_site_representative",
    )
    expected_is_active_site_rep = tid in REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS
    if is_active_site_rep_flag is not expected_is_active_site_rep:
        raise ValueError(
            f"{context}.is_active_site_representative={is_active_site_rep_flag!r} "
            f"disagrees with REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS membership ({expected_is_active_site_rep!r})."
        )
    return is_holo_flag, holo_cat


def _strict_value_and_type_equal(left: Any, right: Any) -> bool:
    """Recursively verify value and exact runtime type equality across mappings, lists, tuples, bytes, and scalars."""
    if type(left) is not type(right):
        return False
    if isinstance(left, Mapping):
        if set(left.keys()) != set(right.keys()):
            return False
        return all(
            _strict_value_and_type_equal(left[k], right[k]) for k in left
        )
    if isinstance(left, (list, tuple)):
        if len(left) != len(right):
            return False
        return all(
            _strict_value_and_type_equal(l_item, r_item)
            for l_item, r_item in zip(left, right, strict=True)
        )
    if isinstance(left, float):
        if not math.isfinite(left) or not math.isfinite(right):
            return False
        return bool(
            left == right
            and math.copysign(1.0, left) == math.copysign(1.0, right)
        )
    return bool(left == right)


def _verify_carrier_and_summary_receipt(
    carrier: Mapping[str, Any],
    *,
    context: str,
    expected_schema: str,
    summary_sha_key: str,
    expected_summary_fields: Mapping[str, Any],
    excluded_from_summary_hash: Sequence[str] = (),
) -> dict[str, Any]:
    """Verify schema, result-free status invariants, expected summary fields, and self-digest on a carrier and its summary_receipt."""
    if not isinstance(carrier, Mapping):
        raise ValueError(f"{context} must be a mapping.")
    assert_no_forged_status_claims(carrier, context=context)
    if carrier.get("schema") != expected_schema:
        raise ValueError(
            f"{context}.schema must be {expected_schema!r}, got {carrier.get('schema')!r}."
        )
    if (
        validate_strict_bool(
            carrier.get("synthetic_fixture"),
            field_name=f"{context}.synthetic_fixture",
        )
        is not True
    ):
        raise ValueError(f"{context}.synthetic_fixture must be True.")
    _verify_result_free_status_fields(carrier, context=context)

    summary = carrier.get("summary_receipt")
    if not isinstance(summary, Mapping):
        raise ValueError(f"{context}.summary_receipt must be a mapping.")
    assert_no_forged_status_claims(summary, context=f"{context}.summary_receipt")
    if summary.get("schema") != expected_schema:
        raise ValueError(
            f"{context}.summary_receipt.schema must be {expected_schema!r}, "
            f"got {summary.get('schema')!r}."
        )
    if (
        validate_strict_bool(
            summary.get("synthetic_fixture"),
            field_name=f"{context}.summary_receipt.synthetic_fixture",
        )
        is not True
    ):
        raise ValueError(
            f"{context}.summary_receipt.synthetic_fixture must be True."
        )
    _verify_result_free_status_fields(
        summary, context=f"{context}.summary_receipt"
    )
    for k, expected_val in expected_summary_fields.items():
        if (
            k not in summary
            or summary[k] != expected_val
            or canonical_json_bytes({k: summary[k]})
            != canonical_json_bytes({k: expected_val})
        ):
            raise ValueError(
                f"{context}.summary_receipt.{k} mismatch: observed {summary.get(k)!r}, "
                f"expected {expected_val!r}."
            )
    declared_sha = validate_sha256(
        summary.get(summary_sha_key),
        field_name=f"{context}.summary_receipt.{summary_sha_key}",
    )
    excluded_keys = {summary_sha_key, *excluded_from_summary_hash}
    recomputed_sha = canonical_json_sha256(
        {k: v for k, v in summary.items() if k not in excluded_keys}
    )
    if declared_sha != recomputed_sha:
        raise ValueError(
            f"Stale or tampered {context}.summary_receipt.{summary_sha_key}: "
            f"declared {declared_sha}, recomputed {recomputed_sha}."
        )
    return dict(summary)


def verify_stage3_source_contract_assemblies(
    assemblies: Mapping[str, Any],
) -> dict[str, Any]:
    """Verify cross-component joins, source digests, coverage ledgers, and result-free invariants across all assemblies."""
    if not isinstance(assemblies, Mapping):
        raise ValueError("assemblies must be a mapping.")
    # #1624: Recursively check the entire assemblies hierarchy (outer + all nested component carriers and receipts)
    assert_no_forged_status_claims(assemblies, context="assemblies")
    if assemblies.get("schema") != STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA:
        raise ValueError(
            f"assemblies.schema must be {STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA!r}."
        )
    _verify_result_free_status_fields(assemblies, context="assemblies")

    pool = assemblies.get("source_pool")
    intake = assemblies.get("intake_and_quota")
    dedup = assemblies.get("dedup")
    rsleep = assemblies.get("rsleep")
    active_site = assemblies.get("active_site")
    evaluators = assemblies.get("evaluators")
    for comp_name, comp_obj in (
        ("source_pool", pool),
        ("intake_and_quota", intake),
        ("dedup", dedup),
        ("rsleep", rsleep),
        ("active_site", active_site),
        ("evaluators", evaluators),
    ):
        if not isinstance(comp_obj, Mapping):
            raise ValueError(f"assemblies.{comp_name} must be a mapping.")

    expected_target_ids = [
        f"T{idx:03d}" for idx in range(1, SYNTHETIC_POOL_TARGET_COUNT + 1)
    ]

    # 1. #1623: Replay raw pool, development exclusions, 48 candidate intake receipts, and cohort quota receipt
    if (
        not isinstance(pool.get("targets"), list)
        or not isinstance(pool.get("targets_by_id"), Mapping)
        or len(pool["targets"]) != SYNTHETIC_POOL_TARGET_COUNT
        or len(pool["targets_by_id"]) != SYNTHETIC_POOL_TARGET_COUNT
        or [t.get("target_id") for t in pool["targets"]] != expected_target_ids
        or list(pool["targets_by_id"].keys()) != expected_target_ids
    ):
        raise ValueError(
            "source_pool targets list and targets_by_id map must both enumerate all 48 targets in canonical T001..T048 order."
        )

    expected_pool_target_digests: list[dict[str, Any]] = []
    expected_private_acc_by_tid: dict[str, str] = {}
    expected_tid_by_private_acc: dict[str, str] = {}
    recomputed_mtz_reso_by_tid: dict[str, dict[str, Any]] = {}
    expected_tier_counts: dict[str, int] = {tier: 0 for tier in TIER_IDS}
    expected_tier_holo_counts: dict[str, int] = {tier: 0 for tier in TIER_IDS}
    all_chain_lengths: list[int] = []
    all_completeness_pcts: list[float] = []
    for tup in pool["targets"]:
        tid = str(tup["target_id"])
        map_tup = pool["targets_by_id"].get(tid)
        if not isinstance(map_tup, Mapping) or map_tup != tup:
            raise ValueError(
                f"source_pool.targets_by_id[{tid!r}] disagrees with source_pool.targets entry."
            )
        # #1624: Verify result-free status and explicit null selected_identifier on target carrier before comparing to summary
        _verify_result_free_status_fields(tup, context=f"source_pool.{tid}")
        _verify_result_free_status_fields(
            map_tup, context=f"source_pool.targets_by_id.{tid}"
        )
        if (
            validate_strict_bool(
                tup.get("synthetic_fixture"),
                field_name=f"source_pool.{tid}.synthetic_fixture",
            )
            is not True
        ):
            raise ValueError(
                f"source_pool.{tid}.synthetic_fixture must be True."
            )
        if (
            validate_strict_bool(
                map_tup.get("synthetic_fixture"),
                field_name=f"source_pool.targets_by_id.{tid}.synthetic_fixture",
            )
            is not True
        ):
            raise ValueError(
                f"source_pool.targets_by_id.{tid}.synthetic_fixture must be True."
            )
        recomputed_model_sha = sha256_bytes(
            tup.get("model_bytes"),
            field_name=f"source_pool.{tid}.model_bytes",
        )
        recomputed_mtz_sha = sha256_bytes(
            tup.get("mtz_bytes"),
            field_name=f"source_pool.{tid}.mtz_bytes",
        )
        recomputed_meta_sha = sha256_bytes(
            tup.get("metadata_bytes"),
            field_name=f"source_pool.{tid}.metadata_bytes",
        )
        if (
            recomputed_model_sha != tup.get("parent_model_sha256")
            or recomputed_mtz_sha != tup.get("parent_mtz_sha256")
            or recomputed_meta_sha != tup.get("metadata_sha256")
            or tup.get("parent_model_byte_length") != len(tup["model_bytes"])
            or tup.get("parent_mtz_byte_length") != len(tup["mtz_bytes"])
            or tup.get("metadata_byte_length") != len(tup["metadata_bytes"])
            or canonical_json_bytes(tup.get("metadata_dict"))
            != tup.get("metadata_bytes")
        ):
            raise ValueError(
                f"source_pool.{tid}: raw model/MTZ/metadata bytes or byte lengths disagree with tuple SHA-256 or metadata_dict."
            )

        raw_poly_chains = tup.get("polymer_chains")
        if not isinstance(raw_poly_chains, list) or len(raw_poly_chains) == 0:
            raise ValueError(
                f"source_pool.{tid}.polymer_chains must be a non-empty list."
            )
        declared_chain_ids = [str(ch["chain_id"]) for ch in raw_poly_chains]
        if tup.get("polymer_chain_ids") != declared_chain_ids:
            raise ValueError(
                f"source_pool.{tid}.polymer_chain_ids {tup.get('polymer_chain_ids')!r} "
                f"disagrees with polymer_chains IDs {declared_chain_ids!r}."
            )
        for ch in raw_poly_chains:
            all_chain_lengths.append(int(ch["sequence_length"]))

        is_holo_flag, holo_cat = (
            _verify_target_category_and_representative_booleans(
                tup,
                tid=tid,
                context=f"source_pool.{tid}",
            )
        )
        _verify_target_category_and_representative_booleans(
            map_tup,
            tid=tid,
            context=f"source_pool.targets_by_id.{tid}",
        )
        holo_spec = tup["holo_metal_spec"]

        # #1623 item 2: Validate allowed_restraints and allowed_restraint_bytes_by_id and bind to ligand_cifs / descriptors
        norm_restraints, recomputed_restraints_digest = (
            _normalize_and_validate_allowed_restraints(
                tup.get("allowed_restraints"),
                allowed_restraint_bytes_by_id=tup.get(
                    "allowed_restraint_bytes_by_id"
                ),
                context=f"source_pool.{tid}",
            )
        )
        restraint_bytes_map = tup.get("allowed_restraint_bytes_by_id")
        if (
            norm_restraints != tup.get("allowed_restraints")
            or recomputed_restraints_digest
            != tup.get("allowed_restraints_digest_sha256")
            or not isinstance(restraint_bytes_map, Mapping)
            or set(restraint_bytes_map.keys())
            != {r["restraint_id"] for r in norm_restraints}
        ):
            raise ValueError(
                f"source_pool.{tid}: allowed_restraints or allowed_restraints_digest_sha256 disagrees with normalized restraint bytes."
            )
        raw_lig_cifs = tup.get("ligand_cifs")
        raw_lig_descs = tup.get("ligand_cif_descriptors")
        if (
            not isinstance(raw_lig_cifs, list)
            or not isinstance(raw_lig_descs, list)
            or len(raw_lig_cifs) != len(raw_lig_descs)
            or len(raw_lig_cifs) != len(norm_restraints)
        ):
            raise ValueError(
                f"source_pool.{tid}: ligand_cifs, ligand_cif_descriptors, and allowed_restraints counts disagree."
            )
        expected_lig_descs: list[dict[str, Any]] = []
        for idx_c, (cif_item, rest_item) in enumerate(
            zip(raw_lig_cifs, norm_restraints, strict=True)
        ):
            cif_b = cif_item.get("bytes")
            cif_sha = sha256_bytes(
                cif_b,
                field_name=f"source_pool.{tid}.ligand_cifs[{idx_c}].bytes",
            )
            if (
                cif_item.get("expected_sha256") != cif_sha
                or rest_item["relpath"] != cif_item.get("path")
                or rest_item["sha256"] != cif_sha
                or rest_item["byte_length"] != len(cif_b)
                or restraint_bytes_map.get(rest_item["restraint_id"]) != cif_b
            ):
                raise ValueError(
                    f"source_pool.{tid}: allowed_restraint_bytes_by_id or descriptor binding disagrees with ligand_cifs[{idx_c}]."
                )
            expected_lig_descs.append(
                {
                    "path": cif_item["path"],
                    "sha256": cif_sha,
                    "byte_length": len(cif_b),
                    "comp_id": cif_item["comp_id"],
                }
            )
        if raw_lig_descs != expected_lig_descs:
            raise ValueError(
                f"source_pool.{tid}: ligand_cif_descriptors disagrees with raw ligand_cifs."
            )

        # #1623 item 3: Derive actual MTZ resolution summary and join d_min/d_max/tier/completeness to tuple and metadata
        mtz_sel = tup.get("mtz_selectors")
        if not isinstance(mtz_sel, Mapping):
            raise ValueError(
                f"source_pool.{tid}.mtz_selectors must be a mapping."
            )
        recomputed_mtz_reso = extract_serialized_mtz_resolution_summary(
            tup["mtz_bytes"],
            f_label=str(mtz_sel.get("f_label", "FOBS")),
            sigf_label=str(mtz_sel.get("sigf_label", "SIGFOBS")),
        )
        recomputed_mtz_reso_by_tid[tid] = recomputed_mtz_reso
        resolved_tier = str(recomputed_mtz_reso["resolution_tier"])
        if (
            tup.get("mtz_resolution_summary") != recomputed_mtz_reso
            or tup.get("d_min") != recomputed_mtz_reso["d_min"]
            or tup.get("d_max") != recomputed_mtz_reso["d_max"]
            or tup.get("tier_id") != resolved_tier
            or tup.get("difficulty_tier") != int(resolved_tier[1:])
            or tup.get("expected_unique_asu_count")
            != recomputed_mtz_reso["expected_unique_asu_count"]
            or tup.get("observed_unique_asu_count")
            != recomputed_mtz_reso["observed_unique_asu_count"]
            or tup.get("missing_unique_asu_count")
            != recomputed_mtz_reso["missing_unique_asu_count"]
            or tup.get("overall_completeness_percent")
            != recomputed_mtz_reso["overall_completeness_percent"]
            or tup["metadata_dict"].get("d_min") != recomputed_mtz_reso["d_min"]
            or tup["metadata_dict"].get("overall_completeness_percent")
            != recomputed_mtz_reso["overall_completeness_percent"]
        ):
            raise ValueError(
                f"source_pool.{tid}: tuple or metadata resolution/completeness fields disagree with serialized MTZ summary."
            )
        expected_tier_counts[resolved_tier] += 1
        if is_holo_flag:
            expected_tier_holo_counts[resolved_tier] += 1
        all_completeness_pcts.append(
            float(recomputed_mtz_reso["overall_completeness_percent"])
        )

        t_sum = tup.get("target_summary_receipt")
        map_t_sum = map_tup.get("target_summary_receipt")
        if (
            not isinstance(t_sum, Mapping)
            or t_sum.get("schema") != SYNTHETIC_TARGET_SOURCE_TUPLE_SCHEMA
        ):
            raise ValueError(
                f"source_pool.{tid}.target_summary_receipt is missing or has invalid schema."
            )
        if (
            not isinstance(map_t_sum, Mapping)
            or map_t_sum.get("schema") != SYNTHETIC_TARGET_SOURCE_TUPLE_SCHEMA
        ):
            raise ValueError(
                f"source_pool.targets_by_id.{tid}.target_summary_receipt is missing or has invalid schema."
            )
        if (
            validate_strict_bool(
                t_sum.get("synthetic_fixture"),
                field_name=f"source_pool.{tid}.target_summary_receipt.synthetic_fixture",
            )
            is not True
        ):
            raise ValueError(
                f"source_pool.{tid}.target_summary_receipt.synthetic_fixture must be True."
            )
        if (
            validate_strict_bool(
                map_t_sum.get("synthetic_fixture"),
                field_name=f"source_pool.targets_by_id.{tid}.target_summary_receipt.synthetic_fixture",
            )
            is not True
        ):
            raise ValueError(
                f"source_pool.targets_by_id.{tid}.target_summary_receipt.synthetic_fixture must be True."
            )
        _verify_result_free_status_fields(
            t_sum, context=f"source_pool.{tid}.target_summary_receipt"
        )
        _verify_result_free_status_fields(
            map_t_sum,
            context=f"source_pool.targets_by_id.{tid}.target_summary_receipt",
        )
        _verify_target_category_and_representative_booleans(
            t_sum,
            tid=tid,
            context=f"source_pool.{tid}.target_summary_receipt",
        )
        _verify_target_category_and_representative_booleans(
            map_t_sum,
            tid=tid,
            context=f"source_pool.targets_by_id.{tid}.target_summary_receipt",
        )
        declared_t_sum_sha = validate_sha256(
            t_sum.get("target_source_summary_sha256"),
            field_name=f"source_pool.{tid}.target_source_summary_sha256",
        )
        recomputed_t_sum_sha = canonical_json_sha256(
            {
                k: v
                for k, v in t_sum.items()
                if k != "target_source_summary_sha256"
            }
        )
        if (
            declared_t_sum_sha != recomputed_t_sum_sha
            or tup.get("target_source_summary_sha256") != recomputed_t_sum_sha
            or map_tup.get("target_source_summary_sha256")
            != recomputed_t_sum_sha
            or map_t_sum.get("target_source_summary_sha256")
            != recomputed_t_sum_sha
        ):
            raise ValueError(
                f"source_pool.{tid}: stale or mismatched target_source_summary_sha256."
            )
        for k, v in t_sum.items():
            if (
                k not in tup
                or tup[k] != v
                or canonical_json_bytes({k: tup[k]})
                != canonical_json_bytes({k: v})
            ):
                raise ValueError(
                    f"source_pool.{tid}.{k} disagrees with target_summary_receipt.{k}."
                )
            if (
                k not in map_tup
                or k not in map_t_sum
                or map_tup[k] != v
                or map_t_sum[k] != v
                or canonical_json_bytes({k: map_tup[k]})
                != canonical_json_bytes({k: v})
                or canonical_json_bytes({k: map_t_sum[k]})
                != canonical_json_bytes({k: v})
            ):
                raise ValueError(
                    f"source_pool.targets_by_id[{tid!r}].{k} disagrees with source_pool.{tid}.{k}."
                )
        priv_acc = validate_non_empty_str(
            tup.get("private_accession"),
            field_name=f"source_pool.{tid}.private_accession",
        )
        if priv_acc in expected_tid_by_private_acc:
            raise ValueError(
                f"Duplicate private_accession {priv_acc!r} in source_pool."
            )
        expected_private_acc_by_tid[tid] = priv_acc
        expected_tid_by_private_acc[priv_acc] = tid
        expected_pool_target_digests.append(
            {
                "target_id": tid,
                "tier_id": tup["tier_id"],
                "d_min": tup["d_min"],
                "d_max": tup["d_max"],
                "expected_unique_asu_count": tup["expected_unique_asu_count"],
                "observed_unique_asu_count": tup["observed_unique_asu_count"],
                "missing_unique_asu_count": tup["missing_unique_asu_count"],
                "overall_completeness_percent": tup[
                    "overall_completeness_percent"
                ],
                "is_holo_or_metalloprotein": is_holo_flag,
                "holo_category": holo_spec["category"],
                "parent_model_sha256": tup["parent_model_sha256"],
                "parent_mtz_sha256": tup["parent_mtz_sha256"],
                "metadata_sha256": tup["metadata_sha256"],
                "allowed_restraints_digest_sha256": tup[
                    "allowed_restraints_digest_sha256"
                ],
                "target_source_summary_sha256": recomputed_t_sum_sha,
                "polymer_chain_ids": tup["polymer_chain_ids"],
                "polymer_chain_lengths": {
                    ch["chain_id"]: ch["sequence_length"]
                    for ch in tup["polymer_chains"]
                },
            }
        )

    verified_pool_summary = _verify_carrier_and_summary_receipt(
        pool,
        context="assemblies.source_pool",
        expected_schema=SYNTHETIC_SOURCE_POOL_SCHEMA,
        summary_sha_key="source_pool_manifest_sha256",
        expected_summary_fields={
            "dev_exclusions_manifest_sha256": COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
            "target_count": SYNTHETIC_POOL_TARGET_COUNT,
            "tier_counts": expected_tier_counts,
            "tier_holo_or_metalloprotein_counts": expected_tier_holo_counts,
            "total_holo_or_metalloprotein_count": sum(
                expected_tier_holo_counts.values()
            ),
            "min_polymer_chain_residues": min(all_chain_lengths),
            "min_overall_completeness_percent": min(all_completeness_pcts),
            "max_overall_completeness_percent": max(all_completeness_pcts),
            "representative_ancillary_mtz_target_ids": list(
                REPRESENTATIVE_ANCILLARY_MTZ_TARGET_IDS
            ),
            "representative_multi_chain_t16_target_ids": list(
                REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS
            ),
            "representative_active_site_target_ids": list(
                REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS
            ),
            "target_digests": expected_pool_target_digests,
            "private_accession_by_target_id": expected_private_acc_by_tid,
            "target_id_by_private_accession": expected_tid_by_private_acc,
        },
        excluded_from_summary_hash=(
            "private_accession_by_target_id",
            "target_id_by_private_accession",
        ),
    )
    for k, v in verified_pool_summary.items():
        if (
            k not in pool
            or pool[k] != v
            or canonical_json_bytes({k: pool[k]})
            != canonical_json_bytes({k: v})
        ):
            raise ValueError(
                f"source_pool.{k} disagrees with source_pool.summary_receipt.{k}."
            )

    dev_excl_bytes = intake.get("dev_exclusions_source_bytes")
    recomputed_excl_raw_sha = sha256_bytes(
        dev_excl_bytes,
        field_name="intake_and_quota.dev_exclusions_source_bytes",
    )
    committed_excl_raw_sha = sha256_bytes(
        _DEV_EXCLUSIONS_PATH.read_bytes(),
        field_name="committed_dev_exclusions_bytes",
    )
    if (
        recomputed_excl_raw_sha != committed_excl_raw_sha
        or intake.get("dev_exclusions_source_sha256") != recomputed_excl_raw_sha
        or intake.get("dev_exclusions_raw_file_sha256")
        != recomputed_excl_raw_sha
    ):
        raise ValueError(
            "intake_and_quota: dev_exclusions_source_bytes or raw file SHA-256 disagrees with committed Stage 2 manifest bytes."
        )
    replayed_dev_excl = load_development_exclusions(dev_excl_bytes)
    reverified_stored_dev_excl = load_development_exclusions(
        intake.get("dev_exclusions_receipt")
    )
    if (
        not _strict_value_and_type_equal(
            intake.get("dev_exclusions_receipt"), replayed_dev_excl
        )
        or reverified_stored_dev_excl["manifest_sha256"]
        != COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256
        or intake.get("dev_exclusions_manifest_sha256")
        != COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256
        or replayed_dev_excl.get("raw_file_sha256") != recomputed_excl_raw_sha
    ):
        raise ValueError(
            "intake_and_quota: dev_exclusions_receipt disagrees with replayed dev_exclusions_source_bytes."
        )

    if (
        not isinstance(intake.get("candidate_receipts"), list)
        or not isinstance(
            intake.get("candidate_receipts_by_target_id"), Mapping
        )
        or len(intake["candidate_receipts"]) != SYNTHETIC_POOL_TARGET_COUNT
        or len(intake["candidate_receipts_by_target_id"])
        != SYNTHETIC_POOL_TARGET_COUNT
        or [r.get("target_id") for r in intake["candidate_receipts"]]
        != expected_target_ids
        or list(intake["candidate_receipts_by_target_id"].keys())
        != expected_target_ids
    ):
        raise ValueError(
            "intake_and_quota candidate_receipts list and candidate_receipts_by_target_id map must both enumerate all 48 targets in canonical T001..T048 order."
        )

    replayed_quota_receipt = validate_cohort_quotas(
        extract_intake_cohort_candidates(pool),
        dev_exclusions=replayed_dev_excl,
    )
    if not _strict_value_and_type_equal(
        intake.get("cohort_quota_receipt"), replayed_quota_receipt
    ):
        raise ValueError(
            "intake_and_quota.cohort_quota_receipt disagrees with replay from source_pool and dev_exclusions."
        )
    quota_by_tid = {
        c["target_id"]: c for c in replayed_quota_receipt["candidates"]
    }

    for tup, in_rec in zip(
        pool["targets"], intake["candidate_receipts"], strict=True
    ):
        tid = tup["target_id"]
        if not _strict_value_and_type_equal(
            intake["candidate_receipts_by_target_id"].get(tid), in_rec
        ):
            raise ValueError(
                f"intake_and_quota.candidate_receipts_by_target_id[{tid!r}] disagrees with candidate_receipts list entry."
            )
        replayed_in_rec = audit_candidate(
            target_id=tid,
            accession=tup["private_accession"],
            model_bytes=tup["model_bytes"],
            mtz_bytes=tup["mtz_bytes"],
            metadata_bytes=tup["metadata_bytes"],
            ligand_cifs=tup["ligand_cifs"],
            mtz_selectors=tup["mtz_selectors"],
            dev_exclusions=replayed_dev_excl,
            expected_model_sha256=tup["parent_model_sha256"],
            expected_mtz_sha256=tup["parent_mtz_sha256"],
            expected_metadata_sha256=tup["metadata_sha256"],
            expected_ligand_bundle_sha256=in_rec.get(
                "parent_ligand_cif_sha256"
            ),
        )
        if not _strict_value_and_type_equal(replayed_in_rec, in_rec):
            raise ValueError(
                f"intake_and_quota candidate receipt for {tid!r} disagrees with audit_candidate replay from raw source bytes."
            )
        if (
            validate_strict_bool(
                in_rec.get("synthetic_fixture"),
                field_name=f"intake_and_quota.{tid}.synthetic_fixture",
            )
            is not True
            or validate_strict_bool(
                replayed_in_rec.get("synthetic_fixture"),
                field_name=f"intake_and_quota.{tid}.replayed_synthetic_fixture",
            )
            is not True
        ):
            raise ValueError(
                f"intake_and_quota.{tid}.synthetic_fixture must be True."
            )
        holo_spec = tup["holo_metal_spec"]
        in_holo = replayed_in_rec["holo_metal_classification"]
        in_poly = replayed_in_rec["polymer_evidence"]
        if (
            not _strict_value_and_type_equal(
                tup.get("polymer_chain_ids"), in_poly.get("polymer_chain_ids")
            )
            or not _strict_value_and_type_equal(
                holo_spec.get("is_holo_or_metalloprotein"),
                in_holo.get("is_holo_or_metalloprotein"),
            )
            or not _strict_value_and_type_equal(
                holo_spec.get("category"), in_holo.get("category")
            )
            or not _strict_value_and_type_equal(
                holo_spec.get("bound_component_ids"),
                in_holo.get("bound_component_ids"),
            )
            or not _strict_value_and_type_equal(
                holo_spec.get("evidence_summary"),
                in_holo.get("evidence_summary"),
            )
            or holo_spec.get("has_organic_ligand")
            is not (
                in_holo.get("category") in ("holo", "holo_metalloprotein")
            )
            or holo_spec.get("has_metal_site")
            is not (
                in_holo.get("category")
                in ("metalloprotein", "holo_metalloprotein")
            )
        ):
            raise ValueError(
                f"source_pool.{tid}: polymer_chain_ids or holo_metal_spec disagrees with replayed intake metadata classification."
            )
        mtz_reso = recomputed_mtz_reso_by_tid[tid]
        q_rec = quota_by_tid[tid]
        if (
            not _strict_value_and_type_equal(
                in_rec["accession"], expected_private_acc_by_tid[tid]
            )
            or not _strict_value_and_type_equal(
                in_rec["d_min"], mtz_reso["d_min"]
            )
            or not _strict_value_and_type_equal(
                in_rec["resolution_tier"], mtz_reso["resolution_tier"]
            )
            or not _strict_value_and_type_equal(
                in_rec["parent_model_sha256"], tup["parent_model_sha256"]
            )
            or not _strict_value_and_type_equal(
                in_rec["parent_mtz_sha256"], tup["parent_mtz_sha256"]
            )
            or not _strict_value_and_type_equal(
                in_rec["metadata_sha256"], tup["metadata_sha256"]
            )
            or not _strict_value_and_type_equal(
                in_rec["parent_ligand_cif_sha256"],
                q_rec["parent_ligand_cif_sha256"],
            )
            or not _strict_value_and_type_equal(
                in_rec["candidate_contract_sha256"],
                q_rec["candidate_contract_sha256"],
            )
        ):
            raise ValueError(
                f"Cross-component SHA-256 join mismatch on target {tid!r}."
            )

    _verify_carrier_and_summary_receipt(
        intake,
        context="assemblies.intake_and_quota",
        expected_schema=STAGE3_INTAKE_ASSEMBLY_SCHEMA,
        summary_sha_key="intake_assembly_sha256",
        expected_summary_fields={
            "source_pool_manifest_sha256": pool["source_pool_manifest_sha256"],
            "dev_exclusions_source_sha256": recomputed_excl_raw_sha,
            "dev_exclusions_raw_file_sha256": recomputed_excl_raw_sha,
            "dev_exclusions_manifest_sha256": COMMITTED_DEV_EXCLUSIONS_MANIFEST_SHA256,
            "excluded_accession_count": TOTAL_EXCLUDED_ACCESSIONS,
            "candidate_count": SYNTHETIC_POOL_TARGET_COUNT,
            "candidate_contract_sha256s": [
                r["candidate_contract_sha256"]
                for r in intake["candidate_receipts"]
            ],
            "cohort_quota_receipt_sha256": replayed_quota_receipt[
                "cohort_quota_receipt_sha256"
            ],
        },
    )

    # 2. #1622: Verify full 48+23 dedup inventory/plan joins to exact 48 intake identities and keep bounded 2+23 example distinct
    full_plan_asm = dedup.get("full_cohort_plan_assembly")
    bounded_asm = dedup.get("bounded_parser_example_assembly")
    if not isinstance(full_plan_asm, Mapping) or not isinstance(
        bounded_asm, Mapping
    ):
        raise ValueError(
            "dedup must contain both full_cohort_plan_assembly and bounded_parser_example_assembly mappings."
        )
    raw_full_inv_dict = full_plan_asm.get("inventory_source_dict")
    if not isinstance(raw_full_inv_dict, Mapping) or not isinstance(
        raw_full_inv_dict.get("candidate_targets"), list
    ):
        raise ValueError(
            "full_cohort_plan_assembly.inventory_source_dict.candidate_targets must be a list."
        )
    if (
        len(raw_full_inv_dict["candidate_targets"])
        != SYNTHETIC_POOL_TARGET_COUNT
        or [c.get("target_id") for c in raw_full_inv_dict["candidate_targets"]]
        != expected_target_ids
    ):
        raise ValueError(
            "Full-cohort dedup inventory candidate_targets must enumerate all 48 targets in canonical T001..T048 order."
        )
    for cand_entry in raw_full_inv_dict["candidate_targets"]:
        c_tid = str(cand_entry["target_id"])
        in_rec = intake["candidate_receipts_by_target_id"][c_tid]
        if (
            cand_entry.get("accession") != in_rec["accession"]
            or cand_entry.get("tier_id") != in_rec["resolution_tier"]
            or cand_entry.get("parent_model_sha256")
            != in_rec["parent_model_sha256"]
        ):
            raise ValueError(
                f"Full-cohort dedup candidate {c_tid!r} accession/tier/model SHA-256 disagrees with intake receipt."
            )
    expected_full_inv_dict = build_dedup_inventory_source_dict(
        pool,
        replayed_dev_excl,
        candidate_target_ids=None,
        explicit_synthetic_domains=False,
    )
    expected_full_inv_bytes = canonical_json_bytes(expected_full_inv_dict)
    expected_full_inv_sha = sha256_bytes(
        expected_full_inv_bytes,
        field_name="dedup.full_cohort_plan_assembly.inventory_source_bytes",
    )
    if (
        full_plan_asm.get("inventory_source_dict") != expected_full_inv_dict
        or full_plan_asm.get("inventory_source_bytes")
        != expected_full_inv_bytes
        or full_plan_asm.get("inventory_source_sha256") != expected_full_inv_sha
    ):
        raise ValueError(
            "Full-cohort dedup inventory source disagrees with the 48-target pool and 23 development exclusions."
        )
    replayed_full_bound = bind_dedup_inventory(
        full_plan_asm["inventory_source_bytes"],
        expected_inventory_sha256=expected_full_inv_sha,
        dev_exclusions=replayed_dev_excl,
    )
    if full_plan_asm.get("inventory_binding_receipt") != replayed_full_bound:
        raise ValueError(
            "Full-cohort dedup inventory_binding_receipt disagrees with bind_dedup_inventory replay."
        )
    replayed_full_plan = verify_dedup_comparison_plan(
        full_plan_asm["pair_plan_receipt"],
        inventory_source=full_plan_asm["inventory_source_bytes"],
        expected_inventory_sha256=expected_full_inv_sha,
        dev_exclusions=replayed_dev_excl,
    )
    if (
        replayed_full_plan != full_plan_asm.get("pair_plan_receipt")
        or replayed_full_plan["counts"]["candidate_target_count"]
        != SYNTHETIC_POOL_TARGET_COUNT
        or replayed_full_plan["domain_comparison_plan_status"]
        != "unresolved_pending_freeze"
    ):
        raise ValueError(
            "Full-cohort dedup pair_plan_receipt failed 48-target replay verification."
        )

    if bounded_asm.get("candidate_target_ids") != list(
        BOUNDED_DEDUP_EXAMPLE_CANDIDATE_TARGET_IDS
    ):
        raise ValueError(
            f"bounded_parser_example_assembly.candidate_target_ids must equal "
            f"{list(BOUNDED_DEDUP_EXAMPLE_CANDIDATE_TARGET_IDS)}."
        )
    expected_bounded_inv_dict = build_dedup_inventory_source_dict(
        pool,
        replayed_dev_excl,
        candidate_target_ids=BOUNDED_DEDUP_EXAMPLE_CANDIDATE_TARGET_IDS,
        explicit_synthetic_domains=True,
    )
    expected_bounded_inv_bytes = canonical_json_bytes(expected_bounded_inv_dict)
    expected_bounded_inv_sha = sha256_bytes(
        expected_bounded_inv_bytes,
        field_name="dedup.bounded_parser_example_assembly.inventory_source_bytes",
    )
    if (
        bounded_asm.get("inventory_source_dict") != expected_bounded_inv_dict
        or bounded_asm.get("inventory_source_bytes")
        != expected_bounded_inv_bytes
        or bounded_asm.get("inventory_source_sha256")
        != expected_bounded_inv_sha
    ):
        raise ValueError(
            "Bounded dedup parser-example inventory source disagrees with expected 2+23 inventory."
        )
    replayed_bounded_bound = bind_dedup_inventory(
        bounded_asm["inventory_source_bytes"],
        expected_inventory_sha256=expected_bounded_inv_sha,
        dev_exclusions=replayed_dev_excl,
    )
    if bounded_asm.get("inventory_binding_receipt") != replayed_bounded_bound:
        raise ValueError(
            "Bounded dedup inventory_binding_receipt disagrees with bind_dedup_inventory replay."
        )
    replayed_bounded_plan = verify_dedup_comparison_plan(
        bounded_asm["pair_plan_receipt"],
        inventory_source=bounded_asm["inventory_source_bytes"],
        expected_inventory_sha256=expected_bounded_inv_sha,
        dev_exclusions=replayed_dev_excl,
    )
    if replayed_bounded_plan != bounded_asm.get("pair_plan_receipt"):
        raise ValueError(
            "Bounded dedup pair_plan_receipt disagrees with verify_dedup_comparison_plan replay."
        )
    replayed_bounded_lineage = verify_dedup_lineage_receipt(
        bounded_asm["lineage_receipt"],
        bounded_asm["lineage_evidence"],
        inventory_source=bounded_asm["inventory_source_bytes"],
        mmseqs2_evidence_bundle=bounded_asm["mmseqs2_evidence_bundle"],
        usalign_comparison_evidences=bounded_asm[
            "usalign_comparison_evidences"
        ],
        plan_receipt=bounded_asm["pair_plan_receipt"],
        mmseqs2_screen_receipt=bounded_asm["mmseqs2_screen_receipt"],
        usalign_comparison_receipts=bounded_asm["usalign_comparison_receipts"],
        expected_inventory_sha256=expected_bounded_inv_sha,
        dev_exclusions=replayed_dev_excl,
    )
    if replayed_bounded_lineage != bounded_asm.get("lineage_receipt"):
        raise ValueError(
            "Bounded dedup lineage_receipt disagrees with verify_dedup_lineage_receipt replay."
        )

    _verify_carrier_and_summary_receipt(
        dedup,
        context="assemblies.dedup",
        expected_schema=STAGE3_DEDUP_ASSEMBLY_SCHEMA,
        summary_sha_key="dedup_assembly_sha256",
        expected_summary_fields={
            "full_cohort_inventory_sha256": expected_full_inv_sha,
            "full_cohort_inventory_receipt_sha256": replayed_full_bound[
                "dedup_inventory_receipt_sha256"
            ],
            "full_cohort_pair_plan_receipt_sha256": replayed_full_plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "full_cohort_candidate_count": SYNTHETIC_POOL_TARGET_COUNT,
            "full_cohort_dev_exclusion_count": TOTAL_EXCLUDED_ACCESSIONS,
            "bounded_example_candidate_target_ids": list(
                BOUNDED_DEDUP_EXAMPLE_CANDIDATE_TARGET_IDS
            ),
            "bounded_example_inventory_sha256": expected_bounded_inv_sha,
            "bounded_example_pair_plan_receipt_sha256": replayed_bounded_plan[
                "dedup_pair_plan_receipt_sha256"
            ],
            "bounded_example_mmseqs2_screen_receipt_sha256": bounded_asm[
                "mmseqs2_screen_receipt"
            ]["mmseqs2_screen_receipt_sha256"],
            "bounded_example_lineage_receipt_sha256": replayed_bounded_lineage[
                "dedup_lineage_receipt_sha256"
            ],
            "bounded_example_scope": (
                "synthetic_parser_contract_example_2_candidates_plus_23_dev_not_full_cohort_disjointness"
            ),
            "sequence_fold_dedup_verified": False,
        },
    )

    # 3. #1621: Replay physical R_sleep byte/plan/manifest/audit evidence across all 48 targets
    if (
        not isinstance(rsleep.get("targets"), list)
        or not isinstance(rsleep.get("targets_by_id"), Mapping)
        or len(rsleep["targets"]) != SYNTHETIC_POOL_TARGET_COUNT
        or len(rsleep["targets_by_id"]) != SYNTHETIC_POOL_TARGET_COUNT
        or [b.get("target_id") for b in rsleep["targets"]]
        != expected_target_ids
        or list(rsleep["targets_by_id"].keys()) != expected_target_ids
    ):
        raise ValueError(
            "rsleep targets list and targets_by_id map must both enumerate all 48 targets in canonical T001..T048 order."
        )
    if rsleep.get("ancillary_hygiene_target_ids") != list(
        REPRESENTATIVE_ANCILLARY_MTZ_TARGET_IDS
    ):
        raise ValueError(
            f"R_sleep ancillary_hygiene_target_ids {rsleep.get('ancillary_hygiene_target_ids')} "
            f"!= expected {list(REPRESENTATIVE_ANCILLARY_MTZ_TARGET_IDS)}."
        )

    observed_ancillary_tids: list[str] = []
    observed_hygienic_tids: list[str] = []
    expected_manifest_sha_by_tid: dict[str, str] = {}
    for tup, rs_b in zip(pool["targets"], rsleep["targets"], strict=True):
        tid = tup["target_id"]
        in_rec = intake["candidate_receipts_by_target_id"][tid]
        if rsleep["targets_by_id"].get(tid) != rs_b:
            raise ValueError(
                f"rsleep.targets_by_id[{tid!r}] disagrees with rsleep.targets list entry."
            )
        if (
            rs_b.get("parent_mtz_bytes") != tup["mtz_bytes"]
            or rs_b.get("parent_mtz_sha256") != in_rec["parent_mtz_sha256"]
            or rs_b["plan_receipt"]["parent_mtz_sha256"]
            != in_rec["parent_mtz_sha256"]
            or rs_b["transformation_manifest"]["parent_mtz_sha256"]
            != in_rec["parent_mtz_sha256"]
        ):
            raise ValueError(
                f"Cross-component SHA-256 join mismatch on target {tid!r}."
            )
        sel = tup["mtz_selectors"]
        replayed_plan = plan_rsleep_partition(
            rs_b["parent_mtz_bytes"],
            expected_parent_mtz_sha256=in_rec["parent_mtz_sha256"],
            input_labels=(
                sel["f_label"],
                sel["sigf_label"],
                sel["free_flag_label"],
            ),
            flag_values=sel["valid_flag_set"],
            free_value=sel["test_flag_value"],
            synthetic_fixture=True,
        )
        if replayed_plan != rs_b.get("plan_receipt"):
            raise ValueError(
                f"{tid}: rsleep.plan_receipt disagrees with plan_rsleep_partition replay."
            )
        replayed_manifest = verify_rsleep_transformation_manifest(
            rs_b["transformation_manifest"],
            parent_mtz_bytes=rs_b["parent_mtz_bytes"],
            common_analysis_derivative_bytes=rs_b[
                "common_analysis_derivative_bytes"
            ],
            hygiene_matched_pre_rsleep_control_bytes=rs_b[
                "hygiene_matched_pre_rsleep_control_bytes"
            ],
            plan_receipt=rs_b["plan_receipt"],
            expected_parent_mtz_sha256=in_rec["parent_mtz_sha256"],
        )
        if replayed_manifest != rs_b.get("transformation_manifest"):
            raise ValueError(
                f"{tid}: rsleep.transformation_manifest disagrees with verify_rsleep_transformation_manifest replay."
            )
        replayed_audit = audit_rsleep_mtz_derivative(
            rs_b["parent_mtz_bytes"],
            rs_b["common_analysis_derivative_bytes"],
            rs_b["hygiene_matched_pre_rsleep_control_bytes"],
            plan_receipt=rs_b["plan_receipt"],
            expected_parent_mtz_sha256=in_rec["parent_mtz_sha256"],
            transformation_manifest=rs_b["transformation_manifest"],
        )
        if replayed_audit != rs_b.get("audit_receipt"):
            raise ValueError(
                f"{tid}: rsleep.audit_receipt disagrees with audit_rsleep_mtz_derivative replay."
            )
        tup_ancillary = validate_strict_bool(
            tup.get("include_ancillary_mtz_columns"),
            field_name=f"source_pool.{tid}.include_ancillary_mtz_columns",
        )
        rs_ancillary = validate_strict_bool(
            rs_b.get("include_ancillary_mtz_columns"),
            field_name=f"rsleep.{tid}.include_ancillary_mtz_columns",
        )
        expected_ancillary = not bool(
            replayed_manifest["parent_already_hygienic"]
        )
        if (
            rs_b.get("tier_id") != in_rec["resolution_tier"]
            or rs_b.get("tier_id") != tup["tier_id"]
            or tup_ancillary != expected_ancillary
            or rs_ancillary != expected_ancillary
        ):
            raise ValueError(
                f"{tid}: rsleep or source_pool tier_id / include_ancillary_mtz_columns disagrees with intake tier or transformation_manifest."
            )
        if (
            rs_b.get("common_analysis_derivative_mtz_sha256")
            != replayed_manifest["common_analysis_derivative_mtz_sha256"]
            or rs_b.get("hygiene_matched_pre_rsleep_control_mtz_sha256")
            != replayed_manifest[
                "hygiene_matched_pre_rsleep_control_mtz_sha256"
            ]
            or rs_b.get("effective_hygienic_pre_rsleep_reference_mtz_sha256")
            != replayed_manifest[
                "effective_hygienic_pre_rsleep_reference_mtz_sha256"
            ]
        ):
            raise ValueError(
                f"{tid}: rsleep bundle derivative/control SHA-256 fields disagree with verified transformation_manifest."
            )
        if replayed_manifest["parent_already_hygienic"]:
            observed_hygienic_tids.append(tid)
        else:
            observed_ancillary_tids.append(tid)
        expected_manifest_sha_by_tid[tid] = replayed_manifest[
            "transformation_manifest_sha256"
        ]

    if (
        observed_ancillary_tids != rsleep.get("ancillary_hygiene_target_ids")
        or observed_hygienic_tids != rsleep.get("already_hygienic_target_ids")
    ):
        raise ValueError(
            "rsleep ancillary_hygiene_target_ids / already_hygienic_target_ids disagree with verified manifests."
        )

    _verify_carrier_and_summary_receipt(
        rsleep,
        context="assemblies.rsleep",
        expected_schema=STAGE3_RSLEEP_ASSEMBLY_SCHEMA,
        summary_sha_key="rsleep_assembly_sha256",
        expected_summary_fields={
            "materialized_target_count": SYNTHETIC_POOL_TARGET_COUNT,
            "materialized_target_ids": expected_target_ids,
            "ancillary_hygiene_target_ids": observed_ancillary_tids,
            "already_hygienic_target_ids": observed_hygienic_tids,
            "transformation_manifest_sha256_by_target": expected_manifest_sha_by_tid,
        },
    )

    # 4. #1625 & #1626: Verify representative active-site coverage, holo coverage ledger, and full U11 model/annotation/selection/metadata/registry replay joined to intake
    expected_u11_tids = list(REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS)
    if (
        not isinstance(active_site.get("materialized_targets"), list)
        or not isinstance(active_site.get("materialized_by_target_id"), Mapping)
        or len(active_site["materialized_targets"]) != len(expected_u11_tids)
        or len(active_site["materialized_by_target_id"])
        != len(expected_u11_tids)
        or [b.get("target_id") for b in active_site["materialized_targets"]]
        != expected_u11_tids
        or list(active_site["materialized_by_target_id"].keys())
        != expected_u11_tids
    ):
        raise ValueError(
            f"active_site materialized_targets and materialized_by_target_id must both enumerate exact representative targets {expected_u11_tids}."
        )
    verified_holo_ledger = verify_active_site_holo_coverage_ledger(
        active_site["holo_coverage_ledger"],
        cohort_quota_receipt=intake["cohort_quota_receipt"],
        materialized_by_target_id=active_site["materialized_by_target_id"],
    )
    if (
        active_site.get("materialized_holo_target_ids")
        != verified_holo_ledger["materialized_target_ids"]
        or active_site.get("materialized_apo_target_ids")
        != verified_holo_ledger["materialized_apo_target_ids"]
    ):
        raise ValueError(
            "active_site materialized_holo_target_ids or materialized_apo_target_ids disagrees with verified holo_coverage_ledger."
        )
    expected_active_site_reg_sha_by_tid: dict[str, str] = {}
    for mat_list_entry in active_site["materialized_targets"]:
        if not isinstance(mat_list_entry, Mapping):
            raise ValueError(
                "active_site.materialized_targets entries must be mappings."
            )
        tid = str(mat_list_entry.get("target_id"))
        mat = active_site["materialized_by_target_id"].get(tid)
        if (
            not isinstance(mat, Mapping)
            or mat != mat_list_entry
            or not _strict_value_and_type_equal(mat, mat_list_entry)
        ):
            raise ValueError(
                f"active_site.materialized_by_target_id[{tid!r}] disagrees with materialized_targets entry."
            )
        tup = pool["targets_by_id"][tid]
        in_rec = intake["candidate_receipts_by_target_id"][tid]
        expected_ds_id = f"{tid}_DS01"
        if (
            mat.get("target_id") != tid
            or mat.get("tier_id") != in_rec["resolution_tier"]
            or mat.get("tier_id") != tup["tier_id"]
            or mat.get("parent_dataset_id") != expected_ds_id
            or mat.get("parent_model_bytes") != tup["model_bytes"]
            or mat.get("parent_model_sha256") != in_rec["parent_model_sha256"]
            or mat.get("parent_mtz_sha256") != in_rec["parent_mtz_sha256"]
            or mat.get("d_min") != in_rec["d_min"]
        ):
            raise ValueError(
                f"active_site.{tid}: parent model/MTZ/d_min/tier/dataset fields disagree with source_pool and intake_and_quota."
            )
        ann_doc = mat.get("annotation_document")
        ann_bytes = mat.get("annotation_document_bytes")
        sel_doc = mat.get("selection_document")
        sel_bytes = mat.get("selection_document_bytes")
        meta_doc = mat.get("target_metadata_document")
        meta_bytes = mat.get("target_metadata_document_bytes")
        if (
            not isinstance(ann_doc, Mapping)
            or not isinstance(ann_bytes, bytes)
            or canonical_json_bytes(ann_doc) != ann_bytes
            or sha256_bytes(
                ann_bytes,
                field_name=f"active_site.{tid}.annotation_document_bytes",
            )
            != mat.get("annotation_document_sha256")
            or not isinstance(sel_doc, Mapping)
            or not isinstance(sel_bytes, bytes)
            or canonical_json_bytes(sel_doc) != sel_bytes
            or sha256_bytes(
                sel_bytes,
                field_name=f"active_site.{tid}.selection_document_bytes",
            )
            != mat.get("selection_document_sha256")
            or sel_doc.get("selected_ligand_residue_keys")
            != [list(rk) for rk in tup["ligand_residue_keys"]]
            or sel_doc.get("selected_metal_atom_keys")
            != [list(mk) for mk in tup["metal_atom_keys"]]
            or not isinstance(meta_doc, Mapping)
            or not isinstance(meta_bytes, bytes)
            or canonical_json_bytes(meta_doc) != meta_bytes
            or sha256_bytes(
                meta_bytes,
                field_name=f"active_site.{tid}.target_metadata_document_bytes",
            )
            != mat.get("target_metadata_sha256")
        ):
            raise ValueError(
                f"active_site.{tid}: annotation/selection/metadata document dicts, bytes, or SHA-256 pins disagree with source_pool."
            )
        if (
            not isinstance(mat.get("inventory_record"), Mapping)
            or not isinstance(mat.get("classification_record"), Mapping)
            or not isinstance(mat.get("selection_contract_record"), Mapping)
            or not isinstance(
                mat.get("target_metadata_contract_record"), Mapping
            )
            or not isinstance(mat.get("local_geometry_record"), Mapping)
            or not isinstance(mat.get("registry_record"), Mapping)
        ):
            raise ValueError(
                f"active_site.{tid}: missing required U11 contract/registry record mappings."
            )
        reverified_meta = validate_active_site_target_metadata_contract(
            meta_bytes,
            inventory_record=mat["inventory_record"],
            selection_contract_record=mat["selection_contract_record"],
            expected_target_metadata_sha256=mat["target_metadata_sha256"],
            expected_target_metadata_contract_sha256=mat[
                "target_metadata_contract_record"
            ]["target_metadata_contract_sha256"],
            expected_target_id=tid,
            expected_parent_model_sha256=in_rec["parent_model_sha256"],
            expected_inventory_sha256=mat["inventory_record"][
                "inventory_sha256"
            ],
            expected_parent_dataset_id=expected_ds_id,
            expected_parent_mtz_sha256=in_rec["parent_mtz_sha256"],
            expected_d_min=in_rec["d_min"],
        )
        if (
            reverified_meta != mat["target_metadata_contract_record"]
            or not _strict_value_and_type_equal(
                mat["target_metadata_contract_record"], reverified_meta
            )
            or canonical_json_bytes(mat["target_metadata_contract_record"])
            != canonical_json_bytes(reverified_meta)
        ):
            raise ValueError(
                f"active_site.{tid}: target_metadata_contract_record disagrees with replay verification."
            )
        reverified_reg = verify_active_site_result_free_registry_record(
            mat["registry_record"],
            parent_model_bytes=mat["parent_model_bytes"],
            annotation_document=ann_bytes,
            selection_document=sel_bytes,
            target_metadata_document=meta_bytes,
            inventory_record=mat["inventory_record"],
            classification_record=mat["classification_record"],
            selection_contract_record=mat["selection_contract_record"],
            target_metadata_contract_record=mat[
                "target_metadata_contract_record"
            ],
            local_geometry_record=mat["local_geometry_record"],
            require_usable_frames=False,
            expected_parent_model_sha256=in_rec["parent_model_sha256"],
            expected_inventory_sha256=mat["inventory_record"][
                "inventory_sha256"
            ],
            expected_annotation_document_sha256=mat[
                "annotation_document_sha256"
            ],
            expected_classification_contract_sha256=mat[
                "classification_record"
            ]["classification_contract_sha256"],
            expected_selection_document_sha256=mat["selection_document_sha256"],
            expected_selection_contract_sha256=mat["selection_contract_record"][
                "selection_contract_sha256"
            ],
            expected_target_metadata_sha256=mat["target_metadata_sha256"],
            expected_target_metadata_contract_sha256=reverified_meta[
                "target_metadata_contract_sha256"
            ],
            expected_local_geometry_contract_sha256=mat[
                "local_geometry_record"
            ]["local_geometry_contract_sha256"],
            expected_registry_contract_sha256=mat["registry_record"][
                "registry_contract_sha256"
            ],
            expected_target_id=tid,
            expected_parent_dataset_id=expected_ds_id,
            expected_parent_mtz_sha256=in_rec["parent_mtz_sha256"],
        )
        if (
            reverified_reg != mat["registry_record"]
            or not _strict_value_and_type_equal(
                mat["registry_record"], reverified_reg
            )
            or canonical_json_bytes(mat["registry_record"])
            != canonical_json_bytes(reverified_reg)
            or reverified_reg.get("d_min") != in_rec["d_min"]
        ):
            raise ValueError(
                f"active_site.{tid}: registry_record disagrees with full U11 source replay."
            )
        expected_active_site_reg_sha_by_tid[tid] = reverified_reg[
            "registry_contract_sha256"
        ]

    _verify_carrier_and_summary_receipt(
        active_site,
        context="assemblies.active_site",
        expected_schema=STAGE3_ACTIVE_SITE_ASSEMBLY_SCHEMA,
        summary_sha_key="active_site_assembly_sha256",
        expected_summary_fields={
            "materialized_target_ids": expected_u11_tids,
            "materialized_holo_target_ids": verified_holo_ledger[
                "materialized_target_ids"
            ],
            "materialized_apo_target_ids": verified_holo_ledger[
                "materialized_apo_target_ids"
            ],
            "registry_contract_sha256_by_target": (
                expected_active_site_reg_sha_by_tid
            ),
            "holo_coverage_ledger_sha256": verified_holo_ledger[
                "holo_coverage_ledger_sha256"
            ],
        },
    )

    # 5. #1626, #1627, & #1628: Verify exact representative evaluator map coverage and full reciprocal, heavy-atom, T05/covalent, and T16 source joins
    expected_reciprocal_tids = list(
        REPRESENTATIVE_RECIPROCAL_EVALUATOR_TARGET_IDS
    )
    expected_heavy_tids = list(REPRESENTATIVE_HEAVY_ATOM_EVALUATOR_TARGET_IDS)
    expected_t05_tids = list(REPRESENTATIVE_T05_COVALENT_EVALUATOR_TARGET_IDS)
    expected_t16_tids = [
        *REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS,
        HOMODIMER_T16_EXAMPLE_TARGET_ID,
    ]
    if (
        not isinstance(evaluators.get("reciprocal_by_target_id"), Mapping)
        or list(evaluators["reciprocal_by_target_id"].keys())
        != expected_reciprocal_tids
    ):
        raise ValueError(
            f"evaluators.reciprocal_by_target_id must enumerate exact representative targets {expected_reciprocal_tids}."
        )
    if (
        not isinstance(evaluators.get("heavy_atom_by_target_id"), Mapping)
        or list(evaluators["heavy_atom_by_target_id"].keys())
        != expected_heavy_tids
    ):
        raise ValueError(
            f"evaluators.heavy_atom_by_target_id must enumerate exact representative targets {expected_heavy_tids}."
        )
    if (
        not isinstance(evaluators.get("t05_covalent_by_target_id"), Mapping)
        or list(evaluators["t05_covalent_by_target_id"].keys())
        != expected_t05_tids
    ):
        raise ValueError(
            f"evaluators.t05_covalent_by_target_id must enumerate exact representative targets {expected_t05_tids}."
        )
    if (
        not isinstance(evaluators.get("t16_by_target_id"), Mapping)
        or list(evaluators["t16_by_target_id"].keys()) != expected_t16_tids
    ):
        raise ValueError(
            f"evaluators.t16_by_target_id must enumerate exact representative targets {expected_t16_tids}."
        )

    expected_reciprocal_sha_by_tid: dict[str, str] = {}
    for tid, rec_b in evaluators["reciprocal_by_target_id"].items():
        if not isinstance(rec_b, Mapping):
            raise ValueError(
                f"evaluators.reciprocal_by_target_id[{tid!r}] must be a mapping."
            )
        rs_b = rsleep["targets_by_id"][tid]
        in_rec = intake["candidate_receipts_by_target_id"][tid]
        reverified_rec = verify_reciprocal_space_evaluator_contract(
            rec_b.get("contract_receipt"),
            plan_receipt=rec_b.get("plan_receipt"),
            parent_mtz_bytes=rec_b.get("parent_mtz_bytes"),
            expected_parent_mtz_sha256=in_rec["parent_mtz_sha256"],
            transformation_manifest=rec_b.get("transformation_manifest"),
            common_analysis_derivative_bytes=rec_b.get(
                "common_analysis_derivative_bytes"
            ),
            hygiene_matched_pre_rsleep_control_bytes=rec_b.get(
                "hygiene_matched_pre_rsleep_control_bytes"
            ),
            bin_domain_declaration=None,
        )
        if (
            rec_b.get("target_id") != tid
            or rec_b.get("parent_mtz_bytes") != rs_b["parent_mtz_bytes"]
            or rec_b.get("parent_mtz_sha256") != in_rec["parent_mtz_sha256"]
            or rec_b.get("common_analysis_derivative_bytes")
            != rs_b["common_analysis_derivative_bytes"]
            or rec_b.get("hygiene_matched_pre_rsleep_control_bytes")
            != rs_b["hygiene_matched_pre_rsleep_control_bytes"]
            or rec_b.get("plan_receipt") != rs_b["plan_receipt"]
            or rec_b.get("transformation_manifest")
            != rs_b["transformation_manifest"]
            or rec_b.get("intake_flag_selector_binding")
            != rec_b["contract_receipt"].get("intake_flag_selector_binding")
        ):
            raise ValueError(
                f"{tid}: reciprocal-space evaluator bundle outer fields disagree with rsleep and intake."
            )
        if (
            reverified_rec.get("schema")
            != RECIPROCAL_SPACE_EVALUATORS_VERIFY_RECEIPT_SCHEMA
            or reverified_rec.get("contract_receipt_sha256")
            != rec_b["contract_receipt"]["contract_receipt_sha256"]
        ):
            raise ValueError(
                f"{tid}: reciprocal-space verification receipt schema or contract digest mismatch."
            )
        if rec_b.get("verification_receipt") != reverified_rec:
            raise ValueError(
                f"{tid}: stored reciprocal-space verification_receipt disagrees with replay verification."
            )
        expected_reciprocal_sha_by_tid[tid] = rec_b["contract_receipt"][
            "contract_receipt_sha256"
        ]

    expected_heavy_ref_sha_by_tid: dict[str, str] = {}
    for tid, ha_b in evaluators["heavy_atom_by_target_id"].items():
        if not isinstance(ha_b, Mapping):
            raise ValueError(
                f"evaluators.heavy_atom_by_target_id[{tid!r}] must be a mapping."
            )
        tup = pool["targets_by_id"][tid]
        in_rec = intake["candidate_receipts_by_target_id"][tid]
        u11_inv = active_site["materialized_by_target_id"][tid][
            "inventory_record"
        ]
        if (
            ha_b.get("target_id") != tid
            or ha_b.get("model_bytes") != tup["model_bytes"]
            or ha_b.get("parent_model_sha256") != in_rec["parent_model_sha256"]
            or ha_b.get("inventory_sha256") != u11_inv["inventory_sha256"]
        ):
            raise ValueError(
                f"{tid}: heavy-atom evaluator bundle outer model_bytes or SHA-256 pins disagree with source_pool, intake, or U11 inventory."
            )
        reverified_ref_proj = verify_heavy_atom_population_projection_record(
            ha_b.get("reference_projection"),
            model_bytes=ha_b["model_bytes"],
            inventory_record=u11_inv,
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=in_rec["parent_model_sha256"],
            expected_inventory_sha256=u11_inv["inventory_sha256"],
        )
        if reverified_ref_proj.get("model_role") != "reference":
            raise ValueError(
                f"{tid}: heavy-atom reference_projection.model_role must be 'reference', got {reverified_ref_proj.get('model_role')!r}."
            )
        reverified_cand_proj = verify_heavy_atom_population_projection_record(
            ha_b.get("candidate_projection"),
            model_bytes=ha_b["model_bytes"],
            inventory_record=u11_inv,
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=in_rec["parent_model_sha256"],
            expected_inventory_sha256=u11_inv["inventory_sha256"],
        )
        if reverified_cand_proj.get("model_role") != "candidate":
            raise ValueError(
                f"{tid}: heavy-atom candidate_projection.model_role must be 'candidate', got {reverified_cand_proj.get('model_role')!r}."
            )
        expected_heavy_ref_sha_by_tid[tid] = reverified_ref_proj[
            "projection_receipt_sha256"
        ]

    dict_sources = evaluators.get("restraint_dictionary_sources_by_id")
    if not isinstance(dict_sources, Mapping) or len(dict_sources) == 0:
        raise ValueError(
            "evaluators.restraint_dictionary_sources_by_id must be a non-empty mapping."
        )
    for d_id, d_entry in dict_sources.items():
        if (
            not isinstance(d_entry, Mapping)
            or d_entry.get("restraint_dictionary_id") != d_id
            or not isinstance(d_entry.get("source_bytes"), bytes)
            or sha256_bytes(
                d_entry["source_bytes"],
                field_name=f"restraint_dictionary_sources_by_id.{d_id}.source_bytes",
            )
            != d_entry.get("sha256")
            or d_entry.get("byte_length") != len(d_entry["source_bytes"])
        ):
            raise ValueError(
                f"Invalid restraint_dictionary_sources_by_id entry for {d_id!r}."
            )

    expected_t05_sha_by_tid: dict[str, str] = {}
    for tid, t05_b in evaluators["t05_covalent_by_target_id"].items():
        if not isinstance(t05_b, Mapping):
            raise ValueError(
                f"evaluators.t05_covalent_by_target_id[{tid!r}] must be a mapping."
            )
        tup = pool["targets_by_id"][tid]
        in_rec = intake["candidate_receipts_by_target_id"][tid]
        t05_contract = t05_b.get("contract_receipt")
        if not isinstance(t05_contract, Mapping):
            raise ValueError(f"{tid}: T05 contract_receipt must be a mapping.")
        for br in t05_contract.get("t05_branches", []):
            d_id = br.get("restraint_dictionary_id")
            if (
                d_id not in dict_sources
                or sha256_bytes(dict_sources[d_id]["source_bytes"])
                != br.get("restraint_dictionary_sha256")
            ):
                raise ValueError(
                    f"{tid}: missing or mismatched restraint dictionary source bytes for {d_id!r}."
                )
        for ch in t05_contract.get("covalent_geometry_channels", []):
            d_id = ch.get("restraint_dictionary_id")
            if (
                d_id not in dict_sources
                or sha256_bytes(dict_sources[d_id]["source_bytes"])
                != ch.get("restraint_dictionary_sha256")
            ):
                raise ValueError(
                    f"{tid}: missing or mismatched restraint dictionary source bytes for {d_id!r}."
                )
        reverified_t05 = verify_t05_and_covalent_geometry_evaluator_contract(
            t05_contract,
            standardized_coordinate_bytes=t05_b.get(
                "standardized_coordinate_bytes"
            ),
            as_output_coordinate_bytes=t05_b.get("as_output_coordinate_bytes"),
            expected_target_id=tid,
        )
        expected_std_bytes = _build_standardized_nuclear_h_pdb_from_precursor(
            tup["model_bytes"]
        )
        expected_std_sha = sha256_bytes(
            expected_std_bytes,
            field_name=f"evaluators.t05_covalent.{tid}.standardized_coordinate_bytes",
        )
        actual_as_out_sha = sha256_bytes(
            t05_b.get("as_output_coordinate_bytes"),
            field_name=f"evaluators.t05_covalent.{tid}.as_output_coordinate_bytes",
        )
        actual_std_sha = sha256_bytes(
            t05_b.get("standardized_coordinate_bytes"),
            field_name=f"evaluators.t05_covalent.{tid}.standardized_coordinate_bytes",
        )
        lineage = t05_contract["t05_precursor_lineage"]
        std_branch = t05_contract["t05_branches"][0]
        as_out_branch = t05_contract["t05_branches"][1]
        if (
            t05_b.get("target_id") != tid
            or t05_b.get("as_output_coordinate_bytes") != tup["model_bytes"]
            or actual_as_out_sha != in_rec["parent_model_sha256"]
            or t05_b.get("as_output_coordinate_sha256")
            != in_rec["parent_model_sha256"]
            or t05_b.get("standardized_coordinate_bytes") != expected_std_bytes
            or actual_std_sha != expected_std_sha
            or t05_b.get("standardized_coordinate_sha256") != expected_std_sha
            or lineage.get("common_precursor_coordinate_sha256")
            != in_rec["parent_model_sha256"]
            or lineage.get("as_output_branch_input_coordinate_sha256")
            != in_rec["parent_model_sha256"]
            or lineage.get(
                "standardized_branch_transformation_input_coordinate_sha256"
            )
            != in_rec["parent_model_sha256"]
            or lineage.get(
                "standardized_branch_transformation_output_coordinate_sha256"
            )
            != expected_std_sha
            or lineage.get("standardized_branch_probe_input_coordinate_sha256")
            != expected_std_sha
            or as_out_branch.get("input_coordinate_sha256")
            != in_rec["parent_model_sha256"]
            or std_branch.get("input_coordinate_sha256") != expected_std_sha
            or std_branch.get("transformation_input_coordinate_sha256")
            != in_rec["parent_model_sha256"]
            or std_branch.get("transformation_output_coordinate_sha256")
            != expected_std_sha
            or any(
                ch.get("input_coordinate_sha256")
                != in_rec["parent_model_sha256"]
                for ch in t05_contract["covalent_geometry_channels"]
            )
        ):
            raise ValueError(
                f"{tid}: T05/covalent coordinate bytes or branch/precursor/channel coordinate SHA-256 disagrees with source_pool and intake parent_model_sha256."
            )
        if t05_b.get("verification_receipt") != reverified_t05:
            raise ValueError(
                f"{tid}: stored T05/covalent verification_receipt disagrees with replay verification."
            )
        expected_t05_sha_by_tid[tid] = t05_contract["contract_receipt_sha256"]

    expected_homodimer_bytes = _build_t16_homodimer_pdb_from_single_chain_a(
        pool["targets_by_id"]["T002"]["model_bytes"]
    )
    expected_homodimer_sha = sha256_bytes(
        expected_homodimer_bytes,
        field_name="evaluators.t16.T002_HOMODIMER.expected_model_bytes",
    )
    expected_homodimer_lineage = {
        "derived_from_pool_target_id": "T002",
        "derived_from_parent_model_sha256": str(
            intake["candidate_receipts_by_target_id"]["T002"][
                "parent_model_sha256"
            ]
        ),
        "derived_homodimer_model_sha256": expected_homodimer_sha,
        "derivation_method": (
            "duplicate_chain_A_to_chain_B_with_plus_12A_Y_translation_synthetic_example_only"
        ),
        "enrolled_cohort_target": False,
    }
    expected_t16_sha_by_tid: dict[str, str] = {}
    for tid, t16_b in evaluators["t16_by_target_id"].items():
        if not isinstance(t16_b, Mapping):
            raise ValueError(
                f"evaluators.t16_by_target_id[{tid!r}] must be a mapping."
            )
        unified = t16_b.get("unified_contract")
        if not isinstance(unified, Mapping):
            raise ValueError(f"{tid}: T16 unified_contract must be a mapping.")
        if t16_b.get("target_id") != tid or unified.get("target_id") != tid:
            raise ValueError(
                f"{tid}: T16 bundle target_id ({t16_b.get('target_id')!r}) or unified_contract.target_id ({unified.get('target_id')!r}) disagrees with map key {tid!r}."
            )
        reverified_t16 = verify_t16_interface_and_assembly_evaluator_contract(
            unified,
            reference_model_bytes=t16_b.get("reference_model_bytes"),
            candidate_model_bytes=t16_b.get("candidate_model_bytes"),
            stage2_readout_contract=None,
            require_byte_verified_completeness=True,
            require_matched_bsa_pisa_population=True,
            require_complete_mapping_coverage=True,
        )
        if (
            t16_b.get("verification_receipt") != reverified_t16
            or not _strict_value_and_type_equal(
                t16_b.get("verification_receipt"), reverified_t16
            )
            or canonical_json_bytes(t16_b.get("verification_receipt"))
            != canonical_json_bytes(reverified_t16)
        ):
            raise ValueError(
                f"{tid}: stored T16 verification_receipt disagrees with replay verification."
            )
        raw_hl_src = t16_b.get("independent_headline_source_record")
        reverified_hl_src = (
            verify_t16_independent_headline_selection_source_record(raw_hl_src)
        )
        hl_src_sha = validate_sha256(
            reverified_hl_src.get("headline_source_receipt_sha256"),
            field_name=f"evaluators.t16.{tid}.independent_headline_source_record.headline_source_receipt_sha256",
        )
        emb_map_contract = unified["symmetric_mapping_and_headline_contract"]
        emb_hl_sel = emb_map_contract["headline_selection"]
        emb_hl_src_sha = validate_sha256(
            emb_hl_sel.get("independent_headline_source_sha256"),
            field_name=f"evaluators.t16.{tid}.unified_contract.symmetric_mapping_and_headline_contract.headline_selection.independent_headline_source_sha256",
        )
        emb_hl_src_rec = emb_map_contract.get(
            "independent_headline_source_record"
        )
        if (
            reverified_hl_src != raw_hl_src
            or not _strict_value_and_type_equal(raw_hl_src, reverified_hl_src)
            or canonical_json_bytes(raw_hl_src)
            != canonical_json_bytes(reverified_hl_src)
            or reverified_hl_src.get("target_id") != tid
            or hl_src_sha != emb_hl_src_sha
            or (
                emb_hl_src_rec is not None
                and (
                    not _strict_value_and_type_equal(
                        raw_hl_src, emb_hl_src_rec
                    )
                    or canonical_json_bytes(raw_hl_src)
                    != canonical_json_bytes(emb_hl_src_rec)
                )
            )
        ):
            raise ValueError(
                f"{tid}: T16 independent_headline_source_record disagrees with unified_contract."
            )
        for outer_key in (
            "reference_sequence_inventory",
            "candidate_sequence_inventory",
            "symmetric_mapping_and_headline_contract",
            "bsa_pisa_population_and_arithmetic_contract",
        ):
            outer_obj = t16_b.get(outer_key)
            emb_obj = unified.get(outer_key)
            if (
                not isinstance(outer_obj, Mapping)
                or outer_obj != emb_obj
                or not _strict_value_and_type_equal(outer_obj, emb_obj)
                or canonical_json_bytes(outer_obj)
                != canonical_json_bytes(emb_obj)
            ):
                raise ValueError(
                    f"{tid}: T16 outer sequence inventory, mapping contract, or BSA/PISA contract disagrees with embedded unified_contract."
                )
        if tid in intake["candidate_receipts_by_target_id"]:
            tup = pool["targets_by_id"][tid]
            in_rec = intake["candidate_receipts_by_target_id"][tid]
            expected_t16_bytes = tup["model_bytes"]
            expected_t16_sha = in_rec["parent_model_sha256"]
        else:
            if tid != HOMODIMER_T16_EXAMPLE_TARGET_ID:
                raise ValueError(f"Unsupported non-pool T16 target {tid!r}.")
            expected_t16_bytes = expected_homodimer_bytes
            expected_t16_sha = expected_homodimer_sha
            if unified["symmetric_mapping_and_headline_contract"].get(
                "expected_canonical_mappings"
            ) != ["AB:AB", "AB:BA"]:
                raise ValueError(
                    "T002_HOMODIMER must require both AB:AB and AB:BA canonical mappings."
                )
            raw_hd_lineage = t16_b.get("synthetic_homodimer_derivation_lineage")
            if (
                not isinstance(raw_hd_lineage, Mapping)
                or validate_strict_bool(
                    raw_hd_lineage.get("enrolled_cohort_target"),
                    field_name="evaluators.t16.T002_HOMODIMER.synthetic_homodimer_derivation_lineage.enrolled_cohort_target",
                )
                is not False
                or raw_hd_lineage != expected_homodimer_lineage
                or not _strict_value_and_type_equal(
                    raw_hd_lineage, expected_homodimer_lineage
                )
                or canonical_json_bytes(raw_hd_lineage)
                != canonical_json_bytes(expected_homodimer_lineage)
            ):
                raise ValueError(
                    "T002_HOMODIMER.synthetic_homodimer_derivation_lineage disagrees with verified T002 derivation lineage."
                )
        actual_ref_sha = sha256_bytes(
            t16_b.get("reference_model_bytes"),
            field_name=f"evaluators.t16.{tid}.reference_model_bytes",
        )
        actual_cand_sha = sha256_bytes(
            t16_b.get("candidate_model_bytes"),
            field_name=f"evaluators.t16.{tid}.candidate_model_bytes",
        )
        emb_ref_inv = unified["reference_sequence_inventory"]
        emb_cand_inv = unified["candidate_sequence_inventory"]
        emb_bsa = unified["bsa_pisa_population_and_arithmetic_contract"]
        if (
            t16_b.get("reference_model_bytes") != expected_t16_bytes
            or t16_b.get("candidate_model_bytes") != expected_t16_bytes
            or actual_ref_sha != expected_t16_sha
            or actual_cand_sha != expected_t16_sha
            or t16_b["reference_sequence_inventory"].get("parent_model_sha256")
            != expected_t16_sha
            or t16_b["candidate_sequence_inventory"].get("parent_model_sha256")
            != expected_t16_sha
            or emb_ref_inv.get("parent_model_sha256") != expected_t16_sha
            or emb_cand_inv.get("parent_model_sha256") != expected_t16_sha
            or emb_bsa["biotite_population"].get("input_model_sha256")
            != expected_t16_sha
            or emb_bsa["pisa_population"].get("input_model_sha256")
            != expected_t16_sha
        ):
            raise ValueError(
                f"{tid}: T16 model bytes or outer/embedded sequence/population parent_model_sha256 disagrees with expected source ({expected_t16_sha})."
            )
        expected_t16_sha_by_tid[tid] = unified["contract_receipt_sha256"]

    _verify_carrier_and_summary_receipt(
        evaluators,
        context="assemblies.evaluators",
        expected_schema=STAGE3_EVALUATORS_ASSEMBLY_SCHEMA,
        summary_sha_key="evaluators_assembly_sha256",
        expected_summary_fields={
            "reciprocal_target_ids": expected_reciprocal_tids,
            "reciprocal_contract_sha256_by_target": (
                expected_reciprocal_sha_by_tid
            ),
            "heavy_atom_target_ids": expected_heavy_tids,
            "heavy_atom_reference_projection_sha256_by_target": (
                expected_heavy_ref_sha_by_tid
            ),
            "t05_covalent_target_ids": expected_t05_tids,
            "t05_covalent_contract_sha256_by_target": expected_t05_sha_by_tid,
            "t16_target_ids": expected_t16_tids,
            "t16_unified_contract_sha256_by_target": expected_t16_sha_by_tid,
        },
    )

    human_and_custody = assemblies.get("human_and_custody")
    if not isinstance(human_and_custody, Mapping):
        raise ValueError("assemblies.human_and_custody must be a mapping.")
    verify_stage3_human_and_custody_contracts(
        human_and_custody,
        pool=pool,
        intake_assembly=intake,
        rsleep_assembly=rsleep,
    )

    verified_outer_summary = _verify_carrier_and_summary_receipt(
        assemblies,
        context="assemblies",
        expected_schema=STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA,
        summary_sha_key="source_contract_assemblies_sha256",
        expected_summary_fields={
            "source_pool_manifest_sha256": pool["source_pool_manifest_sha256"],
            "intake_assembly_sha256": intake["summary_receipt"][
                "intake_assembly_sha256"
            ],
            "dedup_assembly_sha256": dedup["summary_receipt"][
                "dedup_assembly_sha256"
            ],
            "rsleep_assembly_sha256": rsleep["summary_receipt"][
                "rsleep_assembly_sha256"
            ],
            "active_site_assembly_sha256": active_site["summary_receipt"][
                "active_site_assembly_sha256"
            ],
            "evaluators_assembly_sha256": evaluators["summary_receipt"][
                "evaluators_assembly_sha256"
            ],
            "human_and_custody_assembly_sha256": human_and_custody[
                "summary_receipt"
            ]["human_and_custody_assembly_sha256"],
            "human_packet_and_runtime_custody_status": (
                "synthetic_human_allocation_seals_and_bounded_session_packets_materialized_runtime_ordering_unmaterialized"
            ),
        },
    )
    return copy.deepcopy(verified_outer_summary)


@lru_cache(maxsize=1)
def _cached_stage3_source_contract_assemblies_for_fingerprint(
    source_pins_sha256: str,
) -> dict[str, Any]:
    checked_sha = validate_sha256(
        source_pins_sha256, field_name="source_pins_sha256"
    )
    if checked_sha != _LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256:
        raise ValueError(
            f"Stage 3 assemblies cache fingerprint ({checked_sha}) does not match loaded "
            f"implementation fingerprint ({_LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256}); "
            f"restart/reimport is required to accept a changed implementation."
        )
    pool = build_synthetic_stage3_source_pool()
    intake = assemble_stage3_intake_and_quota_contracts(pool)
    dedup = assemble_stage3_dedup_contracts(pool, intake_assembly=intake)
    rsleep = assemble_stage3_rsleep_contracts(pool, intake_assembly=intake)
    active_site = assemble_stage3_active_site_contracts(
        pool, intake_assembly=intake
    )
    evaluators = assemble_stage3_evaluator_contracts(
        pool,
        intake_assembly=intake,
        rsleep_assembly=rsleep,
        active_site_assembly=active_site,
    )
    human_and_custody = assemble_stage3_human_and_custody_contracts(
        pool,
        intake_assembly=intake,
        rsleep_assembly=rsleep,
    )
    summary_receipt = stamp_result_free_receipt(
        {
            "schema": STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA,
            "synthetic_fixture": True,
            "source_pool_manifest_sha256": pool["source_pool_manifest_sha256"],
            "intake_assembly_sha256": intake["summary_receipt"][
                "intake_assembly_sha256"
            ],
            "dedup_assembly_sha256": dedup["summary_receipt"][
                "dedup_assembly_sha256"
            ],
            "rsleep_assembly_sha256": rsleep["summary_receipt"][
                "rsleep_assembly_sha256"
            ],
            "active_site_assembly_sha256": active_site["summary_receipt"][
                "active_site_assembly_sha256"
            ],
            "evaluators_assembly_sha256": evaluators["summary_receipt"][
                "evaluators_assembly_sha256"
            ],
            "human_and_custody_assembly_sha256": human_and_custody[
                "summary_receipt"
            ]["human_and_custody_assembly_sha256"],
            "human_packet_and_runtime_custody_status": (
                "synthetic_human_allocation_seals_and_bounded_session_packets_materialized_runtime_ordering_unmaterialized"
            ),
        }
    )
    summary_receipt["source_contract_assemblies_sha256"] = (
        canonical_json_sha256(summary_receipt)
    )
    result = {
        "schema": STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA,
        "synthetic_fixture": True,
        "source_pool": pool,
        "intake_and_quota": intake,
        "dedup": dedup,
        "rsleep": rsleep,
        "active_site": active_site,
        "evaluators": evaluators,
        "human_and_custody": human_and_custody,
        "summary_receipt": summary_receipt,
        **{
            k: summary_receipt[k]
            for k in (
                "registration_status",
                "held_out_enrolled",
                "frozen_result_free",
                "execution_authorized",
                "outcomes_included",
                "selected_identifier",
            )
        },
    }
    verify_stage3_source_contract_assemblies(result)
    return result


def _cached_stage3_source_contract_assemblies() -> dict[str, Any]:
    current_pins = _collect_stage3_source_pins(REPO_ROOT)
    current_sha = canonical_json_sha256(current_pins)
    return _cached_stage3_source_contract_assemblies_for_fingerprint(
        current_sha
    )


_cached_stage3_source_contract_assemblies.cache_clear = (  # type: ignore[attr-defined]
    _cached_stage3_source_contract_assemblies_for_fingerprint.cache_clear
)
_cached_stage3_source_contract_assemblies.cache_info = (  # type: ignore[attr-defined]
    _cached_stage3_source_contract_assemblies_for_fingerprint.cache_info
)


def assemble_all_stage3_source_contracts(
    pool: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble and verify all internal Stage 3 source-contract assemblies (Tasks 3611 & 3612)."""
    current_pins = _collect_stage3_source_pins(REPO_ROOT)
    current_sha = canonical_json_sha256(current_pins)
    if pool is None:
        return copy.deepcopy(
            _cached_stage3_source_contract_assemblies_for_fingerprint(
                current_sha
            )
        )
    intake = assemble_stage3_intake_and_quota_contracts(pool)
    dedup = assemble_stage3_dedup_contracts(pool, intake_assembly=intake)
    rsleep = assemble_stage3_rsleep_contracts(pool, intake_assembly=intake)
    active_site = assemble_stage3_active_site_contracts(
        pool, intake_assembly=intake
    )
    evaluators = assemble_stage3_evaluator_contracts(
        pool,
        intake_assembly=intake,
        rsleep_assembly=rsleep,
        active_site_assembly=active_site,
    )
    human_and_custody = assemble_stage3_human_and_custody_contracts(
        pool,
        intake_assembly=intake,
        rsleep_assembly=rsleep,
    )
    summary_receipt = stamp_result_free_receipt(
        {
            "schema": STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA,
            "synthetic_fixture": True,
            "source_pool_manifest_sha256": pool["source_pool_manifest_sha256"],
            "intake_assembly_sha256": intake["summary_receipt"][
                "intake_assembly_sha256"
            ],
            "dedup_assembly_sha256": dedup["summary_receipt"][
                "dedup_assembly_sha256"
            ],
            "rsleep_assembly_sha256": rsleep["summary_receipt"][
                "rsleep_assembly_sha256"
            ],
            "active_site_assembly_sha256": active_site["summary_receipt"][
                "active_site_assembly_sha256"
            ],
            "evaluators_assembly_sha256": evaluators["summary_receipt"][
                "evaluators_assembly_sha256"
            ],
            "human_and_custody_assembly_sha256": human_and_custody[
                "summary_receipt"
            ]["human_and_custody_assembly_sha256"],
            "human_packet_and_runtime_custody_status": (
                "synthetic_human_allocation_seals_and_bounded_session_packets_materialized_runtime_ordering_unmaterialized"
            ),
        }
    )
    summary_receipt["source_contract_assemblies_sha256"] = (
        canonical_json_sha256(summary_receipt)
    )
    result = {
        "schema": STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA,
        "synthetic_fixture": True,
        "source_pool": pool,
        "intake_and_quota": intake,
        "dedup": dedup,
        "rsleep": rsleep,
        "active_site": active_site,
        "evaluators": evaluators,
        "human_and_custody": human_and_custody,
        "summary_receipt": summary_receipt,
        **{
            k: summary_receipt[k]
            for k in (
                "registration_status",
                "held_out_enrolled",
                "frozen_result_free",
                "execution_authorized",
                "outcomes_included",
                "selected_identifier",
            )
        },
    }
    verify_stage3_source_contract_assemblies(result)
    return result


# ---------------------------------------------------------------------------
# 8. Stage 3 Bundle Payloads, Recursive Safe Writer, Verifier, and CLI
# ---------------------------------------------------------------------------


def _register_bundle_artifact(
    files_by_relpath: dict[str, bytes],
    artifact_entries: list[dict[str, Any]],
    *,
    relative_path: str,
    raw_bytes: bytes,
    artifact_kind: str,
    visibility_scope: str,
    schema: str | None,
    purpose: str,
    source_policy: str,
) -> str:
    checked_rel = validate_portable_relpath(
        relative_path, field_name="artifact.relative_path"
    )
    if checked_rel == BUNDLE_MANIFEST_FILENAME:
        raise ValueError(
            f"Cannot register {BUNDLE_MANIFEST_FILENAME} as a sibling artifact."
        )
    if checked_rel in files_by_relpath:
        raise ValueError(
            f"Duplicate bundle artifact relative_path: {checked_rel!r}."
        )
    if visibility_scope not in {
        "public_executor_packet",
        "public_assessor_packet",
        "private_custodian",
    }:
        raise ValueError(
            f"Unsupported artifact visibility_scope: {visibility_scope!r}."
        )
    if visibility_scope in {
        "public_executor_packet",
        "public_assessor_packet",
    } and not checked_rel.startswith("public_packets/"):
        raise ValueError(
            f"Public packet artifact {checked_rel!r} must live under public_packets/."
        )
    if visibility_scope == "private_custodian" and not checked_rel.startswith(
        "private/"
    ):
        raise ValueError(
            f"Private Custodian artifact {checked_rel!r} must live under private/."
        )
    art_sha = sha256_bytes(raw_bytes, field_name=checked_rel)
    files_by_relpath[checked_rel] = raw_bytes
    artifact_entries.append(
        {
            "relative_path": checked_rel,
            "bundle_relpath": f"{DEFAULT_OUTPUT_RELPATH}/{checked_rel}",
            "artifact_kind": artifact_kind,
            "visibility_scope": visibility_scope,
            "schema": schema,
            "sha256": art_sha,
            "size_bytes": len(raw_bytes),
            "purpose": purpose,
            "source_policy": source_policy,
        }
    )
    return art_sha


def _register_or_reuse_private_bundle_artifact_descriptor(
    files_by_relpath: dict[str, bytes],
    artifact_entries: list[dict[str, Any]],
    *,
    relative_path: str,
    raw_bytes: bytes,
    artifact_kind: str,
    schema: str | None,
    purpose: str,
    source_policy: str,
    expected_sha256: str | None = None,
    expected_byte_length: int | None = None,
    context: str = "retained_evaluator_source",
) -> dict[str, Any]:
    """Register a private_custodian bundle artifact or reuse an already-registered path after verifying exact byte equality and matching metadata, returning a portable descriptor."""
    checked_rel = validate_portable_relpath(
        relative_path, field_name=f"{context}.relative_path"
    )
    if not checked_rel.startswith("private/"):
        raise ValueError(
            f"{context}: private Custodian artifact {checked_rel!r} must live under private/."
        )
    if not isinstance(raw_bytes, bytes) or len(raw_bytes) == 0:
        raise ValueError(
            f"{context} ({checked_rel}) raw_bytes must be non-empty bytes."
        )
    actual_sha = sha256_bytes(raw_bytes, field_name=checked_rel)
    actual_size = len(raw_bytes)
    if expected_sha256 is not None:
        checked_exp_sha = validate_sha256(
            expected_sha256, field_name=f"{context}.expected_sha256"
        )
        if actual_sha != checked_exp_sha:
            raise ValueError(
                f"{context} ({checked_rel}) SHA-256 mismatch: raw bytes digest "
                f"{actual_sha} != expected {checked_exp_sha}."
            )
    if expected_byte_length is not None:
        checked_exp_len = validate_strict_int(
            expected_byte_length,
            field_name=f"{context}.expected_byte_length",
            min_value=1,
        )
        if actual_size != checked_exp_len:
            raise ValueError(
                f"{context} ({checked_rel}) byte length mismatch: raw bytes length "
                f"{actual_size} != expected {checked_exp_len}."
            )

    if checked_rel in files_by_relpath:
        existing_bytes = files_by_relpath[checked_rel]
        if existing_bytes != raw_bytes:
            raise ValueError(
                f"{context}: existing bundle artifact at {checked_rel!r} has conflicting raw bytes "
                f"(existing SHA-256 {sha256_bytes(existing_bytes, field_name=checked_rel)} != {actual_sha})."
            )
        matching_entries = [
            entry
            for entry in artifact_entries
            if entry.get("relative_path") == checked_rel
        ]
        if len(matching_entries) != 1:
            raise ValueError(
                f"{context}: expected exactly 1 artifact_entries record for {checked_rel!r}, "
                f"found {len(matching_entries)}."
            )
        existing_entry = matching_entries[0]
        if (
            existing_entry.get("visibility_scope") != "private_custodian"
            or existing_entry.get("artifact_kind") != artifact_kind
            or existing_entry.get("schema") != schema
            or existing_entry.get("sha256") != actual_sha
            or existing_entry.get("size_bytes") != actual_size
            or existing_entry.get("source_policy") != source_policy
        ):
            raise ValueError(
                f"{context}: existing bundle artifact metadata at {checked_rel!r} "
                f"conflicts with requested private metadata."
            )
    else:
        registered_sha = _register_bundle_artifact(
            files_by_relpath,
            artifact_entries,
            relative_path=checked_rel,
            raw_bytes=raw_bytes,
            artifact_kind=artifact_kind,
            visibility_scope="private_custodian",
            schema=schema,
            purpose=purpose,
            source_policy=source_policy,
        )
        if registered_sha != actual_sha:
            raise ValueError(
                f"{context}: registered SHA-256 ({registered_sha}) disagreed with {actual_sha}."
            )

    return {
        "relative_path": checked_rel,
        "sha256": actual_sha,
        "size_bytes": actual_size,
    }


@lru_cache(maxsize=1)
def _cached_default_stage3_bundle_payloads_for_fingerprint(
    source_pins_sha256: str,
) -> dict[str, bytes]:
    checked_sha = validate_sha256(
        source_pins_sha256, field_name="source_pins_sha256"
    )
    if checked_sha != _LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256:
        raise ValueError(
            f"Stage 3 bundle payload cache fingerprint ({checked_sha}) does not match loaded "
            f"implementation fingerprint ({_LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256}); "
            f"restart/reimport is required to accept a changed implementation."
        )
    return _build_stage3_bundle_payloads_uncached(REPO_ROOT)


def _cached_default_stage3_bundle_payloads() -> dict[str, bytes]:
    current_pins = _collect_stage3_source_pins(REPO_ROOT)
    current_sha = canonical_json_sha256(current_pins)
    return _cached_default_stage3_bundle_payloads_for_fingerprint(current_sha)


_cached_default_stage3_bundle_payloads.cache_clear = (  # type: ignore[attr-defined]
    _cached_default_stage3_bundle_payloads_for_fingerprint.cache_clear
)
_cached_default_stage3_bundle_payloads.cache_info = (  # type: ignore[attr-defined]
    _cached_default_stage3_bundle_payloads_for_fingerprint.cache_info
)


def clear_stage3_bundle_caches(
    *, include_synthetic_pool: bool = False
) -> None:
    """Clear in-process Stage 3 bundle, source-contract assembly, and R_sleep caches."""
    _cached_default_stage3_bundle_payloads.cache_clear()
    _cached_stage3_source_contract_assemblies.cache_clear()
    _cached_target_rsleep_bundle.cache_clear()
    if include_synthetic_pool:
        _cached_synthetic_stage3_source_pool.cache_clear()
        _cached_synthetic_target_source_tuple.cache_clear()


def _build_stage3_bundle_payloads_uncached(
    repo_root: Path = REPO_ROOT,
    *,
    precollected_source_pins: Mapping[str, Any] | None = None,
) -> dict[str, bytes]:
    raw_repo_root = _validate_repo_root(repo_root)
    if precollected_source_pins is None:
        source_pins = _collect_stage3_source_pins(raw_repo_root)
    else:
        source_pins = copy.deepcopy(dict(precollected_source_pins))
        if (
            canonical_json_sha256(source_pins)
            != _LOADED_IMPLEMENTATION_SOURCE_PINS_SHA256
        ):
            raise ValueError(
                "Precollected source_pins do not match loaded in-process implementation; "
                "restart/reimport is required to accept a changed implementation."
            )
    assemblies = assemble_all_stage3_source_contracts()

    pool = assemblies["source_pool"]
    intake = assemblies["intake_and_quota"]
    dedup = assemblies["dedup"]
    rsleep = assemblies["rsleep"]
    active_site = assemblies["active_site"]
    evaluators = assemblies["evaluators"]
    human_and_custody = assemblies["human_and_custody"]

    repo_dev_excl_bytes = _read_repo_regular_file_bytes(
        raw_repo_root,
        COMMITTED_DEV_EXCLUSIONS_RELPATH,
        label="Stage 2 committed dev_exclusions.json",
    )
    if repo_dev_excl_bytes != intake["dev_exclusions_source_bytes"]:
        raise ValueError(
            f"Repository {COMMITTED_DEV_EXCLUSIONS_RELPATH} bytes disagree with intake assembly dev_exclusions_source_bytes."
        )

    files_by_relpath: dict[str, bytes] = {}
    artifact_entries: list[dict[str, Any]] = []

    # 1. Public executor and assessor session packets and delivered artifacts
    for sid in REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS:
        proj = human_and_custody["materialized_session_projections_by_id"][sid]
        delivery = human_and_custody["materialized_session_delivery_by_id"][sid]
        tid = str(delivery["target_id"])
        tup = pool["targets_by_id"][tid]
        rs_b = rsleep["targets_by_id"][tid]
        exec_pkt = proj["executor_packet"]
        ass_pkt = proj["assessor_packet"]
        priv_audit = proj["private_session_audit"]
        exec_id = str(exec_pkt["executor_packet_id"])
        ass_id = str(ass_pkt["assessor_packet_id"])
        exec_dir_rel = str(delivery["executor_bundle_dir_relpath"])
        ass_dir_rel = str(delivery["assessor_bundle_dir_relpath"])

        _register_bundle_artifact(
            files_by_relpath,
            artifact_entries,
            relative_path=f"{exec_dir_rel}/executor_packet.json",
            raw_bytes=canonical_json_bytes(exec_pkt),
            artifact_kind="public_human_executor_packet_json",
            visibility_scope="public_executor_packet",
            schema=HUMAN_EXECUTOR_PACKET_SCHEMA,
            purpose=(
                f"Blinded public human executor packet {exec_id} with opaque session/target/track aliases and redacted scores/holdouts."
            ),
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
        )
        _register_bundle_artifact(
            files_by_relpath,
            artifact_entries,
            relative_path=f"{ass_dir_rel}/assessor_packet.json",
            raw_bytes=canonical_json_bytes(ass_pkt),
            artifact_kind="public_assessor_packet_json",
            visibility_scope="public_assessor_packet",
            schema=HUMAN_ASSESSOR_PACKET_SCHEMA,
            purpose=(
                f"Blinded public assessor packet {ass_id} with arm/session/trajectory/refiner provenance stripped."
            ),
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
        )

        exec_art_by_rel = {
            str(a["relpath"]): a for a in exec_pkt["artifacts"]
        }
        ass_art_by_rel = {
            str(a["relpath"]): a for a in ass_pkt["artifacts"]
        }
        for b_entry in priv_audit["private_to_public_artifact_bindings"]:
            role = str(b_entry["role"])
            pub_rel = validate_portable_relpath(
                b_entry["public_relpath"],
                field_name=f"{sid}.binding.public_relpath",
            )
            if role == "common_analysis_derivative":
                art_bytes = rs_b["common_analysis_derivative_bytes"]
                art_kind = "public_delivered_common_analysis_derivative_mtz"
            elif role == "starting_model":
                art_bytes = tup["model_bytes"]
                art_kind = "public_delivered_starting_model_pdb"
            elif role == "allowed_restraint":
                orig_rid = str(b_entry["original_restraint_id"])
                art_bytes = tup["allowed_restraint_bytes_by_id"][orig_rid]
                art_kind = "public_delivered_allowed_restraint_cif"
            else:
                raise ValueError(
                    f"Unsupported private_to_public_artifact_bindings role {role!r}."
                )

            actual_sha = sha256_bytes(art_bytes, field_name=pub_rel)
            if (
                actual_sha != b_entry["sha256"]
                or len(art_bytes) != b_entry["byte_length"]
                or pub_rel not in exec_art_by_rel
                or pub_rel not in ass_art_by_rel
                or exec_art_by_rel[pub_rel]["sha256"] != actual_sha
                or ass_art_by_rel[pub_rel]["sha256"] != actual_sha
                or exec_art_by_rel[pub_rel]["byte_length"] != len(art_bytes)
                or ass_art_by_rel[pub_rel]["byte_length"] != len(art_bytes)
            ):
                raise ValueError(
                    f"{sid}: public delivered artifact {pub_rel!r} bytes/digest mismatch against private_to_public_artifact_bindings."
                )

            _register_bundle_artifact(
                files_by_relpath,
                artifact_entries,
                relative_path=f"{exec_dir_rel}/{pub_rel}",
                raw_bytes=art_bytes,
                artifact_kind=art_kind,
                visibility_scope="public_executor_packet",
                schema=None,
                purpose=(
                    f"Delivered {role} artifact for public executor packet {exec_id} ({pub_rel})."
                ),
                source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
            )
            _register_bundle_artifact(
                files_by_relpath,
                artifact_entries,
                relative_path=f"{ass_dir_rel}/{pub_rel}",
                raw_bytes=art_bytes,
                artifact_kind=art_kind,
                visibility_scope="public_assessor_packet",
                schema=None,
                purpose=(
                    f"Delivered {role} artifact for public assessor packet {ass_id} ({pub_rel})."
                ),
                source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
            )

    # 2. Private source pool & intake artifacts
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/source_pool/source_pool_summary.json",
        raw_bytes=canonical_json_bytes(pool["summary_receipt"]),
        artifact_kind="private_source_pool_summary_json",
        visibility_scope="private_custodian",
        schema=SYNTHETIC_SOURCE_POOL_SCHEMA,
        purpose="Private 48-target synthetic source pool summary and target digest manifest.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u01",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/intake/dev_exclusions.json",
        raw_bytes=intake["dev_exclusions_source_bytes"],
        artifact_kind="private_dev_exclusions_source_json",
        visibility_scope="private_custodian",
        schema="phenix_stage2_development_exclusions_v1",
        purpose="Committed 23-accession Stage 2 development exclusion source file.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/intake/dev_exclusions_receipt.json",
        raw_bytes=canonical_json_bytes(intake["dev_exclusions_receipt"]),
        artifact_kind="private_dev_exclusions_receipt_json",
        visibility_scope="private_custodian",
        schema=str(intake["dev_exclusions_receipt"]["schema"]),
        purpose="Verified 23-accession Stage 3 development exclusion intake receipt.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )
    candidate_receipts_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_candidate_intake_receipts_bundle_v1",
            "synthetic_fixture": True,
            "candidate_count": len(intake["candidate_receipts"]),
            "candidate_receipts": intake["candidate_receipts"],
        }
    )
    candidate_receipts_doc["candidate_intake_receipts_bundle_sha256"] = (
        canonical_json_sha256(candidate_receipts_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/intake/candidate_intake_receipts.json",
        raw_bytes=canonical_json_bytes(candidate_receipts_doc),
        artifact_kind="private_candidate_intake_receipts_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_candidate_intake_receipts_bundle_v1",
        purpose="All 48 verified candidate intake receipts (T001..T048).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u01",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/intake/cohort_quota_receipt.json",
        raw_bytes=canonical_json_bytes(intake["cohort_quota_receipt"]),
        artifact_kind="private_cohort_quota_receipt_json",
        visibility_scope="private_custodian",
        schema=str(intake["cohort_quota_receipt"]["schema"]),
        purpose="Verified 48-target cohort quota receipt (12 per tier, 20 holo/metalloprotein targets).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u01",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/intake/intake_summary_receipt.json",
        raw_bytes=canonical_json_bytes(intake["summary_receipt"]),
        artifact_kind="private_intake_summary_receipt_json",
        visibility_scope="private_custodian",
        schema=STAGE3_INTAKE_ASSEMBLY_SCHEMA,
        purpose="Summary receipt for Stage 3 intake, cohort quota, and development exclusions.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u01",
    )

    # 3. Private deduplication artifacts (full 48+23 plan vs bounded 2+23 parser example)
    full_dedup = dedup["full_cohort_plan_assembly"]
    bounded_dedup = dedup["bounded_parser_example_assembly"]
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/dedup/full_cohort_dedup_inventory_source.json",
        raw_bytes=full_dedup["inventory_source_bytes"],
        artifact_kind="private_dedup_inventory_source_json",
        visibility_scope="private_custodian",
        schema=DEDUP_INVENTORY_INPUT_SCHEMA,
        purpose="Full 48-candidate + 23-development-exclusion deduplication inventory source.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/dedup/full_cohort_dedup_inventory_receipt.json",
        raw_bytes=canonical_json_bytes(full_dedup["inventory_binding_receipt"]),
        artifact_kind="private_dedup_inventory_receipt_json",
        visibility_scope="private_custodian",
        schema=str(full_dedup["inventory_binding_receipt"]["schema"]),
        purpose="Bound deduplication inventory receipt for full 48+23 cohort.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/dedup/full_cohort_dedup_pair_plan_receipt.json",
        raw_bytes=canonical_json_bytes(full_dedup["pair_plan_receipt"]),
        artifact_kind="private_dedup_pair_plan_receipt_json",
        visibility_scope="private_custodian",
        schema=str(full_dedup["pair_plan_receipt"]["schema"]),
        purpose="Verified deduplication pair comparison plan for full 48+23 cohort (domain policy unresolved).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/dedup/bounded_example_dedup_inventory_source.json",
        raw_bytes=bounded_dedup["inventory_source_bytes"],
        artifact_kind="private_bounded_dedup_inventory_source_json",
        visibility_scope="private_custodian",
        schema=DEDUP_INVENTORY_INPUT_SCHEMA,
        purpose="Bounded 2-candidate (T003, T015) + 23-development-exclusion parser-example inventory source.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/dedup/bounded_example_dedup_inventory_receipt.json",
        raw_bytes=canonical_json_bytes(
            bounded_dedup["inventory_binding_receipt"]
        ),
        artifact_kind="private_bounded_dedup_inventory_receipt_json",
        visibility_scope="private_custodian",
        schema=str(bounded_dedup["inventory_binding_receipt"]["schema"]),
        purpose="Bound deduplication inventory receipt for bounded 2+23 parser-example lineage.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/dedup/bounded_example_dedup_pair_plan_receipt.json",
        raw_bytes=canonical_json_bytes(bounded_dedup["pair_plan_receipt"]),
        artifact_kind="private_bounded_dedup_pair_plan_receipt_json",
        visibility_scope="private_custodian",
        schema=str(bounded_dedup["pair_plan_receipt"]["schema"]),
        purpose="Verified deduplication pair plan for bounded 2+23 parser-example lineage.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )
    mmseqs2_packaged_doc = encode_packaged_mmseqs2_evidence_bundle(
        bounded_dedup["mmseqs2_evidence_bundle"]
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/dedup/bounded_example_mmseqs2_evidence_bundle.json",
        raw_bytes=canonical_json_bytes(mmseqs2_packaged_doc),
        artifact_kind="private_bounded_mmseqs2_evidence_bundle_json",
        visibility_scope="private_custodian",
        schema=PACKAGED_MMSEQS2_EVIDENCE_BUNDLE_SCHEMA,
        purpose="Synthetic MMseqs2 3-invocation evidence bundle for bounded 2+23 parser example (reversible base64 byte carrier for raw_tsv_bytes).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )
    usalign_bundle_doc = encode_packaged_usalign_comparison_evidences(
        bounded_dedup["usalign_comparison_evidences"]
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/dedup/bounded_example_usalign_evidences.json",
        raw_bytes=canonical_json_bytes(usalign_bundle_doc),
        artifact_kind="private_bounded_usalign_evidences_json",
        visibility_scope="private_custodian",
        schema=PACKAGED_BOUNDED_USALIGN_EVIDENCES_SCHEMA,
        purpose="Synthetic US-align chain/domain comparison evidences for bounded 2+23 parser example (reversible base64 byte carrier for raw_output_bytes).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/dedup/bounded_example_lineage_receipt.json",
        raw_bytes=canonical_json_bytes(bounded_dedup["lineage_receipt"]),
        artifact_kind="private_bounded_dedup_lineage_receipt_json",
        visibility_scope="private_custodian",
        schema=str(bounded_dedup["lineage_receipt"]["schema"]),
        purpose="Verified bounded 2+23 deduplication lineage receipt (source_inventory_complete=False).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/dedup/dedup_summary_receipt.json",
        raw_bytes=canonical_json_bytes(dedup["summary_receipt"]),
        artifact_kind="private_dedup_summary_receipt_json",
        visibility_scope="private_custodian",
        schema=STAGE3_DEDUP_ASSEMBLY_SCHEMA,
        purpose="Summary receipt for Stage 3 deduplication assemblies.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u02",
    )

    # 4. Private R_sleep partition plans, transformation manifests, byte audits, and representative target artifacts
    rs_plans_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_rsleep_partition_plans_by_target_v1",
            "synthetic_fixture": True,
            "target_count": len(rsleep["targets_by_id"]),
            "plans_by_target_id": {
                tid: b["plan_receipt"]
                for tid, b in rsleep["targets_by_id"].items()
            },
        }
    )
    rs_plans_doc["rsleep_partition_plans_by_target_sha256"] = (
        canonical_json_sha256(rs_plans_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/rsleep/rsleep_partition_plans_by_target.json",
        raw_bytes=canonical_json_bytes(rs_plans_doc),
        artifact_kind="private_rsleep_partition_plans_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_rsleep_partition_plans_by_target_v1",
        purpose="All 48 R_sleep partition plan receipts (physical_derivative_created=False).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
    )

    rs_manifests_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_rsleep_transformation_manifests_by_target_v1",
            "synthetic_fixture": True,
            "target_count": len(rsleep["targets_by_id"]),
            "transformation_manifests_by_target_id": {
                tid: b["transformation_manifest"]
                for tid, b in rsleep["targets_by_id"].items()
            },
        }
    )
    rs_manifests_doc["rsleep_transformation_manifests_by_target_sha256"] = (
        canonical_json_sha256(rs_manifests_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/rsleep/rsleep_transformation_manifests_by_target.json",
        raw_bytes=canonical_json_bytes(rs_manifests_doc),
        artifact_kind="private_rsleep_transformation_manifests_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_rsleep_transformation_manifests_by_target_v1",
        purpose="All 48 verified R_sleep transformation manifests (physical_derivative_created=True).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
    )

    rs_audits_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_rsleep_byte_audit_receipts_by_target_v1",
            "synthetic_fixture": True,
            "target_count": len(rsleep["targets_by_id"]),
            "byte_audit_receipts_by_target_id": {
                tid: b["audit_receipt"]
                for tid, b in rsleep["targets_by_id"].items()
            },
        }
    )
    rs_audits_doc["rsleep_byte_audit_receipts_by_target_sha256"] = (
        canonical_json_sha256(rs_audits_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/rsleep/rsleep_byte_audit_receipts_by_target.json",
        raw_bytes=canonical_json_bytes(rs_audits_doc),
        artifact_kind="private_rsleep_byte_audit_receipts_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_rsleep_byte_audit_receipts_by_target_v1",
        purpose="All 48 R_sleep derivative and hygiene-matched control byte-audit receipts.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/rsleep/rsleep_summary_receipt.json",
        raw_bytes=canonical_json_bytes(rsleep["summary_receipt"]),
        artifact_kind="private_rsleep_summary_receipt_json",
        visibility_scope="private_custodian",
        schema=STAGE3_RSLEEP_ASSEMBLY_SCHEMA,
        purpose="Summary receipt for all 48 Stage 3 R_sleep contracts.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
    )

    for tid in REPRESENTATIVE_PRIVATE_ARTIFACT_TARGET_IDS:
        tup = pool["targets_by_id"][tid]
        rs_b = rsleep["targets_by_id"][tid]
        _register_bundle_artifact(
            files_by_relpath,
            artifact_entries,
            relative_path=f"private/targets/{tid}/parent_reflections.mtz",
            raw_bytes=rs_b["parent_mtz_bytes"],
            artifact_kind="private_target_parent_mtz",
            visibility_scope="private_custodian",
            schema=None,
            purpose=f"Private unredacted parent reflection MTZ for {tid}.",
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
        )
        _register_bundle_artifact(
            files_by_relpath,
            artifact_entries,
            relative_path=(
                f"private/targets/{tid}/hygiene_matched_pre_rsleep_control.mtz"
            ),
            raw_bytes=rs_b["hygiene_matched_pre_rsleep_control_bytes"],
            artifact_kind="private_target_hygiene_matched_control_mtz",
            visibility_scope="private_custodian",
            schema=None,
            purpose=(
                f"Private hygiene-matched pre-R_sleep control MTZ for {tid}."
            ),
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
        )
        _register_bundle_artifact(
            files_by_relpath,
            artifact_entries,
            relative_path=(
                f"private/targets/{tid}/common_analysis_derivative.mtz"
            ),
            raw_bytes=rs_b["common_analysis_derivative_bytes"],
            artifact_kind="private_target_common_analysis_derivative_mtz",
            visibility_scope="private_custodian",
            schema=None,
            purpose=(
                f"Private Custodian copy of R_sleep-withheld common analysis derivative MTZ for {tid}."
            ),
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
        )
        _register_bundle_artifact(
            files_by_relpath,
            artifact_entries,
            relative_path=f"private/targets/{tid}/starting_model.pdb",
            raw_bytes=tup["model_bytes"],
            artifact_kind="private_target_starting_model_pdb",
            visibility_scope="private_custodian",
            schema=None,
            purpose=f"Private Custodian copy of starting model PDB for {tid}.",
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u01",
        )
        _register_bundle_artifact(
            files_by_relpath,
            artifact_entries,
            relative_path=f"private/targets/{tid}/intake_metadata.json",
            raw_bytes=tup["metadata_bytes"],
            artifact_kind="private_target_intake_metadata_json",
            visibility_scope="private_custodian",
            schema=None,
            purpose=f"Private candidate intake metadata JSON for {tid}.",
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u01",
        )
        for lig in tup["ligand_cifs"]:
            lig_rel = validate_portable_relpath(
                lig["path"], field_name=f"{tid}.ligand_cif.path"
            )
            _register_bundle_artifact(
                files_by_relpath,
                artifact_entries,
                relative_path=f"private/targets/{tid}/{lig_rel}",
                raw_bytes=lig["bytes"],
                artifact_kind="private_target_ligand_restraint_cif",
                visibility_scope="private_custodian",
                schema=None,
                purpose=f"Private ligand restraint CIF ({lig_rel}) for {tid}.",
                source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u06",
            )

    # 5. Private U11 active-site contracts and 20-target holo coverage ledger
    u11_json_by_tid: dict[str, dict[str, Any]] = {}
    for tid, mat in active_site["materialized_by_target_id"].items():
        u11_json_by_tid[tid] = {
            "target_id": tid,
            "tier_id": mat["tier_id"],
            "d_min": mat["d_min"],
            "parent_model_sha256": mat["parent_model_sha256"],
            "parent_mtz_sha256": mat["parent_mtz_sha256"],
            "inventory_record": mat["inventory_record"],
            "annotation_document": mat["annotation_document"],
            "annotation_document_sha256": mat["annotation_document_sha256"],
            "classification_record": mat["classification_record"],
            "selection_document": mat["selection_document"],
            "selection_document_sha256": mat["selection_document_sha256"],
            "selection_contract_record": mat["selection_contract_record"],
            "target_metadata_document": mat["target_metadata_document"],
            "target_metadata_sha256": mat["target_metadata_sha256"],
            "target_metadata_contract_record": mat[
                "target_metadata_contract_record"
            ],
            "local_geometry_record": mat["local_geometry_record"],
            "registry_record": mat["registry_record"],
        }

    u11_contracts_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_u11_materialized_contracts_by_target_v1",
            "synthetic_fixture": True,
            "materialized_target_ids": list(u11_json_by_tid.keys()),
            "materialized_by_target_id": u11_json_by_tid,
        }
    )
    u11_contracts_doc["u11_materialized_contracts_by_target_sha256"] = (
        canonical_json_sha256(u11_contracts_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path=(
            "private/active_site/u11_materialized_contracts_by_target.json"
        ),
        raw_bytes=canonical_json_bytes(u11_contracts_doc),
        artifact_kind="private_u11_materialized_contracts_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_u11_materialized_contracts_by_target_v1",
        purpose="Representative 7-target U11 active-site inventories, annotations, selections, metadata contracts, and result-free registries.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u11",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/active_site/u11_holo_coverage_ledger.json",
        raw_bytes=canonical_json_bytes(active_site["holo_coverage_ledger"]),
        artifact_kind="private_u11_holo_coverage_ledger_json",
        visibility_scope="private_custodian",
        schema=STAGE3_HOLO_COVERAGE_LEDGER_SCHEMA,
        purpose="20-target quota holo/metalloprotein coverage ledger (6 materialized, 14 explicitly unresolved).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u11",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/active_site/active_site_summary_receipt.json",
        raw_bytes=canonical_json_bytes(active_site["summary_receipt"]),
        artifact_kind="private_active_site_summary_receipt_json",
        visibility_scope="private_custodian",
        schema=STAGE3_ACTIVE_SITE_ASSEMBLY_SCHEMA,
        purpose="Summary receipt for Stage 3 U11 active-site contracts.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u11",
    )

    # 6. Private evaluator contracts (reciprocal, heavy-atom, T05/covalent, T16) and retained source artifacts/index
    retained_reciprocal_by_tid: dict[str, dict[str, Any]] = {}
    for tid, rec_b in evaluators["reciprocal_by_target_id"].items():
        rs_b = rsleep["targets_by_id"][tid]
        if (
            rec_b["parent_mtz_bytes"] != rs_b["parent_mtz_bytes"]
            or rec_b["hygiene_matched_pre_rsleep_control_bytes"]
            != rs_b["hygiene_matched_pre_rsleep_control_bytes"]
            or rec_b["common_analysis_derivative_bytes"]
            != rs_b["common_analysis_derivative_bytes"]
        ):
            raise ValueError(
                f"{tid}: reciprocal evaluator MTZ bytes disagree with R_sleep assembly bytes."
            )
        tx_man = rec_b["transformation_manifest"]
        parent_mtz_desc = _register_or_reuse_private_bundle_artifact_descriptor(
            files_by_relpath,
            artifact_entries,
            relative_path=f"private/targets/{tid}/parent_reflections.mtz",
            raw_bytes=rec_b["parent_mtz_bytes"],
            artifact_kind="private_target_parent_mtz",
            schema=None,
            purpose=f"Private unredacted parent reflection MTZ for {tid}.",
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
            expected_sha256=str(rec_b["parent_mtz_sha256"]),
            context=f"retained_evaluator_sources.reciprocal.{tid}.parent_mtz_bytes",
        )
        ctrl_mtz_desc = _register_or_reuse_private_bundle_artifact_descriptor(
            files_by_relpath,
            artifact_entries,
            relative_path=(
                f"private/targets/{tid}/hygiene_matched_pre_rsleep_control.mtz"
            ),
            raw_bytes=rec_b["hygiene_matched_pre_rsleep_control_bytes"],
            artifact_kind="private_target_hygiene_matched_control_mtz",
            schema=None,
            purpose=(
                f"Private hygiene-matched pre-R_sleep control MTZ for {tid}."
            ),
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
            expected_sha256=str(
                tx_man["hygiene_matched_pre_rsleep_control_mtz_sha256"]
            ),
            context=f"retained_evaluator_sources.reciprocal.{tid}.hygiene_matched_pre_rsleep_control_bytes",
        )
        deriv_mtz_desc = _register_or_reuse_private_bundle_artifact_descriptor(
            files_by_relpath,
            artifact_entries,
            relative_path=(
                f"private/targets/{tid}/common_analysis_derivative.mtz"
            ),
            raw_bytes=rec_b["common_analysis_derivative_bytes"],
            artifact_kind="private_target_common_analysis_derivative_mtz",
            schema=None,
            purpose=(
                f"Private Custodian copy of R_sleep-withheld common analysis derivative MTZ for {tid}."
            ),
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
            expected_sha256=str(
                tx_man["common_analysis_derivative_mtz_sha256"]
            ),
            context=f"retained_evaluator_sources.reciprocal.{tid}.common_analysis_derivative_bytes",
        )
        retained_reciprocal_by_tid[tid] = {
            "parent_mtz_bytes": parent_mtz_desc,
            "hygiene_matched_pre_rsleep_control_bytes": ctrl_mtz_desc,
            "common_analysis_derivative_bytes": deriv_mtz_desc,
        }

    retained_heavy_by_tid: dict[str, dict[str, Any]] = {}
    for tid, ha_b in evaluators["heavy_atom_by_target_id"].items():
        tup = pool["targets_by_id"][tid]
        if ha_b["model_bytes"] != tup["model_bytes"]:
            raise ValueError(
                f"{tid}: heavy-atom evaluator model_bytes disagrees with source_pool model_bytes."
            )
        ha_model_desc = _register_or_reuse_private_bundle_artifact_descriptor(
            files_by_relpath,
            artifact_entries,
            relative_path=f"private/targets/{tid}/starting_model.pdb",
            raw_bytes=ha_b["model_bytes"],
            artifact_kind="private_target_starting_model_pdb",
            schema=None,
            purpose=f"Private Custodian copy of starting model PDB for {tid}.",
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u01",
            expected_sha256=str(ha_b["parent_model_sha256"]),
            expected_byte_length=int(tup["parent_model_byte_length"]),
            context=f"retained_evaluator_sources.heavy_atom.{tid}.model_bytes",
        )
        retained_heavy_by_tid[tid] = {
            "model_bytes": copy.deepcopy(ha_model_desc),
            "reference_model_bytes": copy.deepcopy(ha_model_desc),
            "candidate_model_bytes": copy.deepcopy(ha_model_desc),
        }

    retained_dict_sources_by_id: dict[str, dict[str, Any]] = {}
    for dict_id, d_entry in evaluators[
        "restraint_dictionary_sources_by_id"
    ].items():
        if d_entry.get("restraint_dictionary_id") != dict_id:
            raise ValueError(
                f"restraint_dictionary_sources_by_id[{dict_id!r}] ID mismatch."
            )
        dict_desc = _register_or_reuse_private_bundle_artifact_descriptor(
            files_by_relpath,
            artifact_entries,
            relative_path=(
                f"private/evaluators/restraint_dictionary_sources/{dict_id}.txt"
            ),
            raw_bytes=d_entry["source_bytes"],
            artifact_kind="private_synthetic_restraint_dictionary_source_txt",
            schema=None,
            purpose=(
                f"Explicitly synthetic restraint dictionary source text ({dict_id}) for Stage 3 T05/covalent evaluator contracts (not a vendor monomer library CIF)."
            ),
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u07",
            expected_sha256=str(d_entry["sha256"]),
            expected_byte_length=int(d_entry["byte_length"]),
            context=f"retained_evaluator_sources.restraint_dictionary_sources_by_id.{dict_id}",
        )
        retained_dict_sources_by_id[dict_id] = dict_desc

    retained_t05_by_tid: dict[str, dict[str, Any]] = {}
    for tid, t05_b in evaluators["t05_covalent_by_target_id"].items():
        tup = pool["targets_by_id"][tid]
        if t05_b["as_output_coordinate_bytes"] != tup["model_bytes"]:
            raise ValueError(
                f"{tid}: T05 as_output_coordinate_bytes disagrees with source_pool model_bytes."
            )
        as_out_desc = _register_or_reuse_private_bundle_artifact_descriptor(
            files_by_relpath,
            artifact_entries,
            relative_path=f"private/targets/{tid}/starting_model.pdb",
            raw_bytes=t05_b["as_output_coordinate_bytes"],
            artifact_kind="private_target_starting_model_pdb",
            schema=None,
            purpose=f"Private Custodian copy of starting model PDB for {tid}.",
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u01",
            expected_sha256=str(t05_b["as_output_coordinate_sha256"]),
            expected_byte_length=int(tup["parent_model_byte_length"]),
            context=f"retained_evaluator_sources.t05_covalent.{tid}.as_output_coordinate_bytes",
        )
        std_desc = _register_or_reuse_private_bundle_artifact_descriptor(
            files_by_relpath,
            artifact_entries,
            relative_path=(
                f"private/targets/{tid}/t05_standardized_nuclear_h_model.pdb"
            ),
            raw_bytes=t05_b["standardized_coordinate_bytes"],
            artifact_kind="private_t05_standardized_nuclear_h_model_pdb",
            schema=None,
            purpose=(
                f"Private standardized nuclear-H coordinate model PDB for T05 evaluation of {tid}."
            ),
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u07",
            expected_sha256=str(t05_b["standardized_coordinate_sha256"]),
            context=f"retained_evaluator_sources.t05_covalent.{tid}.standardized_coordinate_bytes",
        )
        retained_t05_by_tid[tid] = {
            "as_output_coordinate_bytes": as_out_desc,
            "standardized_coordinate_bytes": std_desc,
        }

    retained_t16_by_tid: dict[str, dict[str, Any]] = {}
    for tid, t16_b in evaluators["t16_by_target_id"].items():
        if tid != HOMODIMER_T16_EXAMPLE_TARGET_ID:
            tup = pool["targets_by_id"][tid]
            if (
                t16_b["reference_model_bytes"] != tup["model_bytes"]
                or t16_b["candidate_model_bytes"] != tup["model_bytes"]
            ):
                raise ValueError(
                    f"{tid}: T16 reference/candidate model_bytes disagree with source_pool model_bytes."
                )
            t16_ref_desc = _register_or_reuse_private_bundle_artifact_descriptor(
                files_by_relpath,
                artifact_entries,
                relative_path=f"private/targets/{tid}/starting_model.pdb",
                raw_bytes=t16_b["reference_model_bytes"],
                artifact_kind="private_target_starting_model_pdb",
                schema=None,
                purpose=(
                    f"Private Custodian copy of starting model PDB for {tid}."
                ),
                source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u01",
                expected_sha256=str(
                    t16_b["reference_sequence_inventory"][
                        "parent_model_sha256"
                    ]
                ),
                expected_byte_length=int(tup["parent_model_byte_length"]),
                context=f"retained_evaluator_sources.t16.{tid}.reference_model_bytes",
            )
            t16_cand_desc = _register_or_reuse_private_bundle_artifact_descriptor(
                files_by_relpath,
                artifact_entries,
                relative_path=f"private/targets/{tid}/starting_model.pdb",
                raw_bytes=t16_b["candidate_model_bytes"],
                artifact_kind="private_target_starting_model_pdb",
                schema=None,
                purpose=(
                    f"Private Custodian copy of starting model PDB for {tid}."
                ),
                source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u01",
                expected_sha256=str(
                    t16_b["candidate_sequence_inventory"][
                        "parent_model_sha256"
                    ]
                ),
                expected_byte_length=int(tup["parent_model_byte_length"]),
                context=f"retained_evaluator_sources.t16.{tid}.candidate_model_bytes",
            )
            retained_t16_by_tid[tid] = {
                "reference_model_bytes": t16_ref_desc,
                "candidate_model_bytes": t16_cand_desc,
            }
        else:
            hd_lineage = t16_b["synthetic_homodimer_derivation_lineage"]
            parent_tid = str(hd_lineage["derived_from_pool_target_id"])
            parent_tup = pool["targets_by_id"][parent_tid]
            if (
                t16_b["reference_model_bytes"] == parent_tup["model_bytes"]
                or t16_b["candidate_model_bytes"] == parent_tup["model_bytes"]
            ):
                raise ValueError(
                    "T002_HOMODIMER model_bytes must be distinct from parent T002 starting_model.pdb bytes."
                )
            parent_t2_desc = _register_or_reuse_private_bundle_artifact_descriptor(
                files_by_relpath,
                artifact_entries,
                relative_path=(
                    f"private/targets/{parent_tid}/starting_model.pdb"
                ),
                raw_bytes=parent_tup["model_bytes"],
                artifact_kind="private_target_starting_model_pdb",
                schema=None,
                purpose=(
                    f"Private Custodian copy of starting model PDB for {parent_tid}."
                ),
                source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u01",
                expected_sha256=str(
                    hd_lineage["derived_from_parent_model_sha256"]
                ),
                expected_byte_length=int(
                    parent_tup["parent_model_byte_length"]
                ),
                context="retained_evaluator_sources.t16.T002_HOMODIMER.derived_from_parent_model_bytes",
            )
            hd_relpath = (
                "private/evaluators/t16_models/T002_HOMODIMER_model.pdb"
            )
            hd_ref_desc = _register_or_reuse_private_bundle_artifact_descriptor(
                files_by_relpath,
                artifact_entries,
                relative_path=hd_relpath,
                raw_bytes=t16_b["reference_model_bytes"],
                artifact_kind="private_t16_synthetic_homodimer_model_pdb",
                schema=None,
                purpose=(
                    "Private synthetic 2-chain symmetric homodimer model PDB derived from T002 chain A for T16 AB:AB and AB:BA mapping evaluation (enrolled_cohort_target=False)."
                ),
                source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u07",
                expected_sha256=str(
                    hd_lineage["derived_homodimer_model_sha256"]
                ),
                context="retained_evaluator_sources.t16.T002_HOMODIMER.reference_model_bytes",
            )
            hd_cand_desc = _register_or_reuse_private_bundle_artifact_descriptor(
                files_by_relpath,
                artifact_entries,
                relative_path=hd_relpath,
                raw_bytes=t16_b["candidate_model_bytes"],
                artifact_kind="private_t16_synthetic_homodimer_model_pdb",
                schema=None,
                purpose=(
                    "Private synthetic 2-chain symmetric homodimer model PDB derived from T002 chain A for T16 AB:AB and AB:BA mapping evaluation (enrolled_cohort_target=False)."
                ),
                source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u07",
                expected_sha256=str(
                    t16_b["candidate_sequence_inventory"][
                        "parent_model_sha256"
                    ]
                ),
                context="retained_evaluator_sources.t16.T002_HOMODIMER.candidate_model_bytes",
            )
            retained_t16_by_tid[tid] = {
                "reference_model_bytes": hd_ref_desc,
                "candidate_model_bytes": hd_cand_desc,
                "derived_from_parent_model_bytes": parent_t2_desc,
            }

    retained_eval_sources_doc = stamp_result_free_receipt(
        {
            "schema": RETAINED_EVALUATOR_SOURCES_INDEX_SCHEMA,
            "synthetic_fixture": True,
            "reciprocal_target_ids": list(retained_reciprocal_by_tid.keys()),
            "heavy_atom_target_ids": list(retained_heavy_by_tid.keys()),
            "t05_covalent_target_ids": list(retained_t05_by_tid.keys()),
            "restraint_dictionary_ids": list(
                retained_dict_sources_by_id.keys()
            ),
            "t16_target_ids": list(retained_t16_by_tid.keys()),
            "reciprocal_by_target_id": retained_reciprocal_by_tid,
            "heavy_atom_by_target_id": retained_heavy_by_tid,
            "t05_covalent_by_target_id": retained_t05_by_tid,
            "restraint_dictionary_sources_by_id": retained_dict_sources_by_id,
            "t16_by_target_id": retained_t16_by_tid,
        }
    )
    retained_eval_sources_doc["retained_evaluator_sources_sha256"] = (
        canonical_json_sha256(retained_eval_sources_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path=RETAINED_EVALUATOR_SOURCES_RELPATH,
        raw_bytes=canonical_json_bytes(retained_eval_sources_doc),
        artifact_kind="private_retained_evaluator_sources_index_json",
        visibility_scope="private_custodian",
        schema=RETAINED_EVALUATOR_SOURCES_INDEX_SCHEMA,
        purpose=(
            "Index binding Stage 3 representative evaluator families, targets, input roles, and synthetic restraint dictionary IDs to retained private Custodian source artifact descriptors."
        ),
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u07",
    )

    recip_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_reciprocal_evaluator_contracts_by_target_v1",
            "synthetic_fixture": True,
            "target_ids": list(evaluators["reciprocal_by_target_id"].keys()),
            "reciprocal_by_target_id": {
                tid: {
                    "target_id": tid,
                    "parent_mtz_sha256": b["parent_mtz_sha256"],
                    "intake_flag_selector_binding": b[
                        "intake_flag_selector_binding"
                    ],
                    "contract_receipt": b["contract_receipt"],
                    "verification_receipt": b["verification_receipt"],
                }
                for tid, b in evaluators["reciprocal_by_target_id"].items()
            },
        }
    )
    recip_doc["reciprocal_evaluator_contracts_by_target_sha256"] = (
        canonical_json_sha256(recip_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path=(
            "private/evaluators/reciprocal_evaluator_contracts_by_target.json"
        ),
        raw_bytes=canonical_json_bytes(recip_doc),
        artifact_kind="private_reciprocal_evaluator_contracts_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_reciprocal_evaluator_contracts_by_target_v1",
        purpose="Representative reciprocal-space evaluator contracts and verification receipts.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u08",
    )

    heavy_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_heavy_atom_projections_by_target_v1",
            "synthetic_fixture": True,
            "target_ids": list(evaluators["heavy_atom_by_target_id"].keys()),
            "heavy_atom_by_target_id": {
                tid: {
                    "target_id": tid,
                    "parent_model_sha256": b["parent_model_sha256"],
                    "inventory_sha256": b["inventory_sha256"],
                    "reference_projection": b["reference_projection"],
                    "candidate_projection": b["candidate_projection"],
                }
                for tid, b in evaluators["heavy_atom_by_target_id"].items()
            },
        }
    )
    heavy_doc["heavy_atom_projections_by_target_sha256"] = (
        canonical_json_sha256(heavy_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path=(
            "private/evaluators/heavy_atom_projections_by_target.json"
        ),
        raw_bytes=canonical_json_bytes(heavy_doc),
        artifact_kind="private_heavy_atom_projections_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_heavy_atom_projections_by_target_v1",
        purpose="Representative U07 heavy-atom reference and candidate population projections.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u07",
    )

    t05_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_t05_covalent_contracts_by_target_v1",
            "synthetic_fixture": True,
            "target_ids": list(evaluators["t05_covalent_by_target_id"].keys()),
            "t05_covalent_by_target_id": {
                tid: {
                    "target_id": tid,
                    "as_output_coordinate_sha256": b[
                        "as_output_coordinate_sha256"
                    ],
                    "standardized_coordinate_sha256": b[
                        "standardized_coordinate_sha256"
                    ],
                    "contract_receipt": b["contract_receipt"],
                    "verification_receipt": b["verification_receipt"],
                }
                for tid, b in evaluators["t05_covalent_by_target_id"].items()
            },
        }
    )
    t05_doc["t05_covalent_contracts_by_target_sha256"] = canonical_json_sha256(
        t05_doc
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path=(
            "private/evaluators/t05_covalent_contracts_by_target.json"
        ),
        raw_bytes=canonical_json_bytes(t05_doc),
        artifact_kind="private_t05_covalent_contracts_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_t05_covalent_contracts_by_target_v1",
        purpose="Representative dual-T05 and co-reported covalent geometry evaluator contracts.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u07",
    )

    t16_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_t16_interface_contracts_by_target_v1",
            "synthetic_fixture": True,
            "target_ids": list(evaluators["t16_by_target_id"].keys()),
            "t16_by_target_id": {
                tid: {
                    "target_id": tid,
                    "reference_sequence_inventory": b[
                        "reference_sequence_inventory"
                    ],
                    "candidate_sequence_inventory": b[
                        "candidate_sequence_inventory"
                    ],
                    "independent_headline_source_record": b[
                        "independent_headline_source_record"
                    ],
                    "symmetric_mapping_and_headline_contract": b[
                        "symmetric_mapping_and_headline_contract"
                    ],
                    "bsa_pisa_population_and_arithmetic_contract": b[
                        "bsa_pisa_population_and_arithmetic_contract"
                    ],
                    "unified_contract": b["unified_contract"],
                    "verification_receipt": b["verification_receipt"],
                    **(
                        {
                            "synthetic_homodimer_derivation_lineage": b[
                                "synthetic_homodimer_derivation_lineage"
                            ]
                        }
                        if "synthetic_homodimer_derivation_lineage" in b
                        else {}
                    ),
                }
                for tid, b in evaluators["t16_by_target_id"].items()
            },
        }
    )
    t16_doc["t16_interface_contracts_by_target_sha256"] = (
        canonical_json_sha256(t16_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path=(
            "private/evaluators/t16_interface_contracts_by_target.json"
        ),
        raw_bytes=canonical_json_bytes(t16_doc),
        artifact_kind="private_t16_interface_contracts_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_t16_interface_contracts_by_target_v1",
        purpose="Representative T16 multimer interface/assembly evaluator contracts (including T002_HOMODIMER).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u07",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/evaluators/evaluators_summary_receipt.json",
        raw_bytes=canonical_json_bytes(evaluators["summary_receipt"]),
        artifact_kind="private_evaluators_summary_receipt_json",
        visibility_scope="private_custodian",
        schema=STAGE3_EVALUATORS_ASSEMBLY_SCHEMA,
        purpose="Summary receipt for Stage 3 evaluator contracts.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u07",
    )

    # 7. Private human allocation, qualifications, identity authority, schedules, Custodian seals, and session audits
    for rid in SYNTHETIC_REFINER_IDS:
        _register_bundle_artifact(
            files_by_relpath,
            artifact_entries,
            relative_path=(
                f"private/human/refiner_source_attestations/{rid}_source_attestation.json"
            ),
            raw_bytes=human_and_custody[
                "refiner_source_attestation_bytes_by_id"
            ][rid],
            artifact_kind="private_refiner_source_attestation_json",
            visibility_scope="private_custodian",
            schema=HUMAN_REFINER_SOURCE_ATTESTATION_SCHEMA,
            purpose=(
                f"Private synthetic refiner qualification source attestation for {rid}."
            ),
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
        )

    qual_receipts_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_refiner_qualification_receipts_bundle_v1",
            "synthetic_fixture": True,
            "refiner_ids": list(SYNTHETIC_REFINER_IDS),
            "refiner_qualifications": human_and_custody["allocation_contract"][
                "refiner_qualifications"
            ],
        }
    )
    qual_receipts_doc["refiner_qualification_receipts_bundle_sha256"] = (
        canonical_json_sha256(qual_receipts_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/human/refiner_qualification_receipts.json",
        raw_bytes=canonical_json_bytes(qual_receipts_doc),
        artifact_kind="private_refiner_qualification_receipts_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_refiner_qualification_receipts_bundle_v1",
        purpose="Verified refiner qualification receipts for R01, R02, and R03.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/human/independent_allocation_authority.json",
        raw_bytes=human_and_custody["independent_allocation_authority_bytes"],
        artifact_kind="private_independent_allocation_authority_json",
        visibility_scope="private_custodian",
        schema=None,
        purpose="Independent private 48-target / 84-session human allocation and chronology authority.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/human/independent_identity_authority.json",
        raw_bytes=human_and_custody["independent_identity_authority_bytes"],
        artifact_kind="private_independent_identity_authority_json",
        visibility_scope="private_custodian",
        schema=HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA,
        purpose="Independent Custodian-private identity authority (raw UTF-8 JSON bytes carrier).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/human/derived_identity_authority_audit.json",
        raw_bytes=canonical_json_bytes(
            human_and_custody["derived_identity_authority"]
        ),
        artifact_kind="private_derived_identity_authority_audit_json",
        visibility_scope="private_custodian",
        schema=HUMAN_PRIVATE_IDENTITY_AUTHORITY_SCHEMA,
        purpose="Validated identity authority audit and derived forbidden identity token denylist.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
    )

    frozen_tuples_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_target_frozen_input_tuples_by_target_v1",
            "synthetic_fixture": True,
            "target_count": len(
                human_and_custody["frozen_input_tuples_by_id"]
            ),
            "frozen_input_tuples_by_id": human_and_custody[
                "frozen_input_tuples_by_id"
            ],
        }
    )
    frozen_tuples_doc["target_frozen_input_tuples_by_target_sha256"] = (
        canonical_json_sha256(frozen_tuples_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path=(
            "private/human/target_frozen_input_tuples_by_target.json"
        ),
        raw_bytes=canonical_json_bytes(frozen_tuples_doc),
        artifact_kind="private_target_frozen_input_tuples_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_target_frozen_input_tuples_by_target_v1",
        purpose="All 48 verified target frozen-input tuple receipts.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path=(
            "private/human/private_human_allocation_and_schedule_contract.json"
        ),
        raw_bytes=canonical_json_bytes(
            human_and_custody["allocation_contract"]
        ),
        artifact_kind="private_human_allocation_contract_json",
        visibility_scope="private_custodian",
        schema=HUMAN_ALLOCATION_CONTRACT_SCHEMA,
        purpose="Verified private human allocation and comparative schedule contract (48 targets, 84 sessions).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
    )

    schedules_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_comparative_schedules_by_target_v1",
            "synthetic_fixture": True,
            "target_count": len(
                human_and_custody["allocation_contract"][
                    "schedules_by_target_id"
                ]
            ),
            "schedules_aggregate_sha256": human_and_custody[
                "allocation_contract"
            ]["schedules_aggregate_sha256"],
            "schedules_by_target_id": human_and_custody["allocation_contract"][
                "schedules_by_target_id"
            ],
        }
    )
    schedules_doc["comparative_schedules_by_target_sha256"] = (
        canonical_json_sha256(schedules_doc)
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/human/comparative_schedules_by_target.json",
        raw_bytes=canonical_json_bytes(schedules_doc),
        artifact_kind="private_comparative_schedules_by_target_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_comparative_schedules_by_target_v1",
        purpose="All 48 per-target comparative trajectory schedules reconciling computational arms and Arm 2 human sessions.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
    )

    seals_doc = stamp_result_free_receipt(
        {
            "schema": "phenix_stage3_custodian_seals_by_target_v1",
            "synthetic_fixture": True,
            "custodian_id": SYNTHETIC_CUSTODIAN_ID,
            "target_count": len(
                human_and_custody["custodian_seals_by_target_id"]
            ),
            "custodian_seal_sha256_by_target_id": human_and_custody[
                "custodian_seal_sha256_by_target_id"
            ],
            "custodian_seals_by_target_id": human_and_custody[
                "custodian_seals_by_target_id"
            ],
        }
    )
    seals_doc["custodian_seals_by_target_sha256"] = canonical_json_sha256(
        seals_doc
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/human/custodian_seals_by_target.json",
        raw_bytes=canonical_json_bytes(seals_doc),
        artifact_kind="private_custodian_seals_by_target_json",
        visibility_scope="private_custodian",
        schema="phenix_stage3_custodian_seals_by_target_v1",
        purpose="All 48 verified R_sleep Custodian seals bound to per-target comparative schedules and source artifacts.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
    )

    for sid in REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS:
        priv_audit = human_and_custody[
            "materialized_session_projections_by_id"
        ][sid]["private_session_audit"]
        _register_bundle_artifact(
            files_by_relpath,
            artifact_entries,
            relative_path=(
                f"private/human/session_audits/{sid}_private_session_audit.json"
            ),
            raw_bytes=canonical_json_bytes(priv_audit),
            artifact_kind="private_human_session_audit_json",
            visibility_scope="private_custodian",
            schema=HUMAN_PRIVATE_SESSION_PACKET_AUDIT_SCHEMA,
            purpose=(
                f"Custodian-private session packet audit and private-to-public alias/artifact binding for {sid}."
            ),
            source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
        )

    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/human/session_coverage_ledger.json",
        raw_bytes=canonical_json_bytes(
            human_and_custody["session_coverage_ledger"]
        ),
        artifact_kind="private_human_session_coverage_ledger_json",
        visibility_scope="private_custodian",
        schema=STAGE3_HUMAN_SESSION_COVERAGE_LEDGER_SCHEMA,
        purpose="84-session human schedule coverage ledger (5 representative sessions materialized, 79 scheduled-only).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/human/runtime_custody_unmaterialized_status.json",
        raw_bytes=canonical_json_bytes(
            human_and_custody["runtime_custody_status"]
        ),
        artifact_kind="private_runtime_custody_unmaterialized_status_json",
        visibility_scope="private_custodian",
        schema=STAGE3_RUNTIME_CUSTODY_UNMATERIALIZED_STATUS_SCHEMA,
        purpose="Explicit pre-execution runtime custody status receipt (runtime_ordering_materialized=False, 0 runtime events).",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u09",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/human/human_and_custody_summary_receipt.json",
        raw_bytes=canonical_json_bytes(human_and_custody["summary_receipt"]),
        artifact_kind="private_human_and_custody_summary_receipt_json",
        visibility_scope="private_custodian",
        schema=STAGE3_HUMAN_AND_CUSTODY_ASSEMBLY_SCHEMA,
        purpose="Summary receipt for Stage 3 human allocation, Custodian seals, and bounded session packet projections.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md#u13",
    )
    _register_bundle_artifact(
        files_by_relpath,
        artifact_entries,
        relative_path="private/assemblies_summary_receipt.json",
        raw_bytes=canonical_json_bytes(assemblies["summary_receipt"]),
        artifact_kind="private_assemblies_summary_receipt_json",
        visibility_scope="private_custodian",
        schema=STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA,
        purpose="Top-level internal Stage 3 source-contract assemblies summary receipt.",
        source_policy="ref/research/phenix_step1_user_selections_2026-11-15.md",
    )

    artifact_entries.sort(key=lambda item: str(item["relative_path"]))

    public_exec_files = sum(
        1
        for item in artifact_entries
        if item["visibility_scope"] == "public_executor_packet"
    )
    public_ass_files = sum(
        1
        for item in artifact_entries
        if item["visibility_scope"] == "public_assessor_packet"
    )
    private_files = sum(
        1
        for item in artifact_entries
        if item["visibility_scope"] == "private_custodian"
    )

    manifest_payload: dict[str, Any] = {
        "schema_id": STAGE3_BUNDLE_MANIFEST_SCHEMA_ID,
        "registration_status": REGISTRATION_STATUS,
        "stage3_status": STAGE3_BUNDLE_STATUS,
        "synthetic_fixture": True,
        "development_frozen": DEVELOPMENT_FROZEN,
        "held_out_enrolled": HELD_OUT_ENROLLED,
        "frozen_result_free": FROZEN_RESULT_FREE,
        "execution_authorized": EXECUTION_AUTHORIZED,
        "outcomes_included": OUTCOMES_INCLUDED,
        "pass_criterion_bindings_modified": PASS_CRITERION_BINDINGS_MODIFIED,
        "selected_identifier": SELECTED_IDENTIFIER,
        "runtime_ordering_materialized": False,
        "bundle_directory": DEFAULT_OUTPUT_RELPATH,
        "summary_counts": {
            "cohort_targets": SYNTHETIC_POOL_TARGET_COUNT,
            "targets_per_tier": SYNTHETIC_POOL_TARGETS_PER_TIER,
            "quota_holo_or_metalloprotein_targets": (
                SYNTHETIC_POOL_TOTAL_HOLO_TARGETS
            ),
            "dev_exclusion_accessions": TOTAL_EXCLUDED_ACCESSIONS,
            "full_dedup_inventory_entries": (
                SYNTHETIC_POOL_TARGET_COUNT + TOTAL_EXCLUDED_ACCESSIONS
            ),
            "bounded_dedup_example_candidates": len(
                BOUNDED_DEDUP_EXAMPLE_CANDIDATE_TARGET_IDS
            ),
            "rsleep_materialized_targets": SYNTHETIC_POOL_TARGET_COUNT,
            "u11_materialized_targets": len(
                REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS
            ),
            "u11_unresolved_holo_targets": (
                active_site["holo_coverage_ledger"]["unresolved_count"]
            ),
            "reciprocal_evaluator_targets": len(
                REPRESENTATIVE_RECIPROCAL_EVALUATOR_TARGET_IDS
            ),
            "heavy_atom_evaluator_targets": len(
                REPRESENTATIVE_HEAVY_ATOM_EVALUATOR_TARGET_IDS
            ),
            "t05_covalent_evaluator_targets": len(
                REPRESENTATIVE_T05_COVALENT_EVALUATOR_TARGET_IDS
            ),
            "t16_evaluator_targets": (
                len(REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS) + 1
            ),
            "human_panel_refiners": HUMAN_PANEL_REFINER_COUNT,
            "total_scheduled_human_sessions": (
                HUMAN_DECLARED_SYNTHETIC_TOTAL_SESSIONS
            ),
            "materialized_human_sessions": len(
                REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS
            ),
            "non_materialized_human_sessions": len(
                human_and_custody["non_materialized_session_ids"]
            ),
            "custodian_sealed_targets": SYNTHETIC_POOL_TARGET_COUNT,
            "public_executor_packet_files": public_exec_files,
            "public_assessor_packet_files": public_ass_files,
            "private_custodian_files": private_files,
            "governed_sibling_artifacts": len(artifact_entries),
            "total_bundle_files_including_manifest": len(artifact_entries) + 1,
        },
        "source_pins": source_pins,
        "component_summary_digests": {
            "source_pool_manifest_sha256": pool["source_pool_manifest_sha256"],
            "intake_assembly_sha256": intake["summary_receipt"][
                "intake_assembly_sha256"
            ],
            "dedup_assembly_sha256": dedup["summary_receipt"][
                "dedup_assembly_sha256"
            ],
            "rsleep_assembly_sha256": rsleep["summary_receipt"][
                "rsleep_assembly_sha256"
            ],
            "active_site_assembly_sha256": active_site["summary_receipt"][
                "active_site_assembly_sha256"
            ],
            "evaluators_assembly_sha256": evaluators["summary_receipt"][
                "evaluators_assembly_sha256"
            ],
            "human_and_custody_assembly_sha256": human_and_custody[
                "summary_receipt"
            ]["human_and_custody_assembly_sha256"],
            "source_contract_assemblies_sha256": assemblies["summary_receipt"][
                "source_contract_assemblies_sha256"
            ],
        },
        "materialized_human_session_deliveries": [
            human_and_custody["materialized_session_delivery_by_id"][sid]
            for sid in REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS
        ],
        "artifacts": artifact_entries,
    }
    manifest_payload["manifest_sha256"] = canonical_json_sha256(
        manifest_payload
    )
    files_by_relpath[BUNDLE_MANIFEST_FILENAME] = canonical_json_bytes(
        manifest_payload
    )
    return files_by_relpath


def build_stage3_bundle_payloads(
    repo_root: Path = REPO_ROOT,
) -> dict[str, bytes]:
    """Build all deterministic Stage 3 bundle files in memory without writing to disk."""
    raw_repo_root = _validate_repo_root(repo_root)
    current_pins = _collect_stage3_source_pins(raw_repo_root)
    current_pins_sha256 = canonical_json_sha256(current_pins)
    if raw_repo_root.resolve() == REPO_ROOT.resolve():
        repo_dev_excl = _read_repo_regular_file_bytes(
            raw_repo_root,
            COMMITTED_DEV_EXCLUSIONS_RELPATH,
            label="Stage 2 committed dev_exclusions.json",
        )
        cached_assemblies = (
            _cached_stage3_source_contract_assemblies_for_fingerprint(
                current_pins_sha256
            )
        )
        if (
            sha256_bytes(repo_dev_excl)
            == cached_assemblies["intake_and_quota"][
                "dev_exclusions_source_sha256"
            ]
        ):
            cached_payloads = (
                _cached_default_stage3_bundle_payloads_for_fingerprint(
                    current_pins_sha256
                )
            )
            cached_manifest = parse_strict_json_bytes(
                cached_payloads[BUNDLE_MANIFEST_FILENAME],
                field_name="cached_bundle_manifest",
            )
            if cached_manifest.get("source_pins") == current_pins:
                return dict(cached_payloads)
    return _build_stage3_bundle_payloads_uncached(
        raw_repo_root,
        precollected_source_pins=current_pins,
    )


def _compute_expected_dir_relpaths(expected_file_relpaths: set[str]) -> set[str]:
    expected_dirs: set[str] = set()
    for rel_file in expected_file_relpaths:
        checked = validate_portable_relpath(
            rel_file, field_name="expected_file_relpath"
        )
        parts = checked.split("/")
        for depth in range(1, len(parts)):
            expected_dirs.add("/".join(parts[:depth]))
    overlap = expected_dirs & expected_file_relpaths
    if overlap:
        raise ValueError(
            f"Bundle path conflict between directory and file relpaths: {sorted(overlap)}."
        )
    return expected_dirs


def _walk_existing_bundle_tree_strict(
    root_dir: Path,
) -> tuple[set[str], set[str]]:
    """Walk ``root_dir`` without following symlinks, returning ``(dir_relpaths, file_relpaths)``."""
    seen_dirs: set[str] = set()
    seen_files: set[str] = set()

    def _visit(curr_dir: Path, rel_prefix: str) -> None:
        for entry in sorted(curr_dir.iterdir(), key=lambda p: p.name):
            rel = f"{rel_prefix}/{entry.name}" if rel_prefix else entry.name
            if entry.is_symlink():
                raise ValueError(
                    f"Refusing symlink or dangling symlink in Stage 3 bundle tree: {entry}"
                )
            if entry.is_dir():
                seen_dirs.add(rel)
                _visit(entry, rel)
            elif entry.is_file():
                seen_files.add(rel)
            else:
                raise ValueError(
                    f"Refusing non-regular file entry in Stage 3 bundle tree: {entry}"
                )

    _visit(root_dir, "")
    return seen_dirs, seen_files


def _preflight_stage3_output_directory(
    out_path: Path, expected_file_relpaths: set[str]
) -> set[str]:
    """Recursive static preflight for ``out_path`` and all intended destination directories and files."""
    if out_path.is_symlink():
        raise ValueError(
            f"Refusing to write Stage 3 bundle to symlinked directory: {out_path}"
        )
    for anc in out_path.parents:
        if anc.is_symlink() and str(anc) not in {"/tmp", "/var", "/etc"}:
            raise ValueError(
                f"Refusing to write Stage 3 bundle under symlinked parent directory: {anc}"
            )
        if anc.is_symlink() and (not anc.exists() or not anc.is_dir()):
            raise ValueError(
                f"Output directory parent is a dangling or non-directory symlink: {anc}"
            )
        if not anc.is_symlink() and anc.exists() and not anc.is_dir():
            raise ValueError(
                f"Output directory parent exists and is not a directory: {anc}"
            )

    expected_dir_relpaths = _compute_expected_dir_relpaths(
        expected_file_relpaths
    )

    if out_path.exists():
        if not out_path.is_dir():
            raise ValueError(
                f"Output path exists and is not a directory: {out_path}"
            )
        existing_dirs, existing_files = _walk_existing_bundle_tree_strict(
            out_path
        )
        unexpected_dirs = sorted(existing_dirs - expected_dir_relpaths)
        if unexpected_dirs:
            raise ValueError(
                f"Output directory {out_path} contains unexpected extra directories: {unexpected_dirs}"
            )
        unexpected_files = sorted(existing_files - expected_file_relpaths)
        if unexpected_files:
            raise ValueError(
                f"Output directory {out_path} contains unexpected extra files: {unexpected_files}"
            )

    for rel_dir in sorted(expected_dir_relpaths):
        target_dir = out_path / rel_dir
        if target_dir.is_symlink():
            raise ValueError(
                f"Refusing symlinked subdirectory in Stage 3 bundle: {target_dir}"
            )
        if target_dir.exists() and not target_dir.is_dir():
            raise ValueError(
                f"Expected subdirectory path exists as non-directory: {target_dir}"
            )

    for rel_file in sorted(expected_file_relpaths):
        target_file = out_path / rel_file
        if target_file.is_symlink():
            raise ValueError(
                f"Refusing to overwrite symlink in Stage 3 bundle directory: {target_file}"
            )
        if target_file.exists() and not target_file.is_file():
            raise ValueError(
                f"Refusing to overwrite non-regular file in Stage 3 bundle directory: {target_file}"
            )

    return expected_dir_relpaths


def write_stage3_bundle(
    output_dir: Path | str, *, repo_root: Path = REPO_ROOT
) -> dict[str, Any]:
    """Write the deterministic Stage 3 bundle to ``output_dir`` and verify its inventory."""
    raw_repo_root = _validate_repo_root(repo_root)
    out_path = Path(output_dir)
    if out_path.is_symlink():
        raise ValueError(
            f"Refusing to write Stage 3 bundle to symlinked directory: {out_path}"
        )
    if out_path.exists() and not out_path.is_dir():
        raise ValueError(
            f"Output path exists and is not a directory: {out_path}"
        )

    payloads = build_stage3_bundle_payloads(raw_repo_root)
    expected_file_relpaths = set(payloads.keys())
    expected_dir_relpaths = _preflight_stage3_output_directory(
        out_path, expected_file_relpaths
    )

    if not out_path.exists():
        out_path.mkdir(parents=True, exist_ok=True)
        if out_path.is_symlink() or not out_path.is_dir():
            raise ValueError(
                f"Output path must be a regular non-symlink directory: {out_path}"
            )

    for rel_dir in sorted(expected_dir_relpaths):
        dpath = out_path / rel_dir
        if dpath.is_symlink():
            raise ValueError(
                f"Refusing symlinked subdirectory in Stage 3 bundle: {dpath}"
            )
        dpath.mkdir(parents=True, exist_ok=True)
        if dpath.is_symlink() or not dpath.is_dir():
            raise ValueError(
                f"Subdirectory must be a regular non-symlink directory: {dpath}"
            )

    _preflight_stage3_output_directory(out_path, expected_file_relpaths)

    for rel_file in sorted(payloads.keys()):
        target = out_path / rel_file
        if target.is_symlink() or (target.exists() and not target.is_file()):
            raise ValueError(
                f"Refusing to overwrite non-regular file or symlink in Stage 3 bundle: {target}"
            )
        target.write_bytes(payloads[rel_file])

    return verify_stage3_bundle(out_path, repo_root=raw_repo_root)


def _verify_retained_evaluator_inputs(
    bundle_dir: Path | str,
    recorded_by_path: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Verify retained evaluator source inputs on disk and replay all four evaluator families."""
    bdir = Path(bundle_dir)
    if not isinstance(recorded_by_path, Mapping):
        raise ValueError("recorded_by_path must be a mapping.")

    def _read_verified_bundle_json_carrier(
        relpath: str,
        *,
        expected_artifact_kind: str,
        expected_schema: str,
        self_sha_key: str,
    ) -> dict[str, Any]:
        checked_relpath = validate_portable_relpath(
            relpath, field_name="carrier.relative_path"
        )
        if not checked_relpath.startswith("private/"):
            raise ValueError(
                f"Retained evaluator carrier {checked_relpath!r} must reside under private/."
            )
        manifest_entry = recorded_by_path.get(checked_relpath)
        if not isinstance(manifest_entry, Mapping):
            raise ValueError(
                f"bundle_manifest.json is missing required private carrier {checked_relpath!r}."
            )
        if manifest_entry.get("visibility_scope") != "private_custodian":
            raise ValueError(
                f"bundle_manifest.json entry {checked_relpath!r} must keep "
                f"visibility_scope='private_custodian', got {manifest_entry.get('visibility_scope')!r}."
            )
        if manifest_entry.get("artifact_kind") != expected_artifact_kind:
            raise ValueError(
                f"bundle_manifest.json entry {checked_relpath!r} artifact_kind mismatch: "
                f"expected {expected_artifact_kind!r}, got {manifest_entry.get('artifact_kind')!r}."
            )
        if manifest_entry.get("schema") != expected_schema:
            raise ValueError(
                f"bundle_manifest.json entry {checked_relpath!r} schema mismatch: "
                f"expected {expected_schema!r}, got {manifest_entry.get('schema')!r}."
            )
        manifest_sha = validate_sha256(
            manifest_entry.get("sha256"),
            field_name=f"bundle_manifest.{checked_relpath}.sha256",
        )
        manifest_size = validate_strict_int(
            manifest_entry.get("size_bytes"),
            field_name=f"bundle_manifest.{checked_relpath}.size_bytes",
            min_value=1,
        )
        raw_bytes = _read_regular_file_bytes(
            bdir / checked_relpath, label=f"bundle file {checked_relpath}"
        )
        actual_sha = sha256_bytes(raw_bytes, field_name=checked_relpath)
        actual_size = len(raw_bytes)
        if actual_sha != manifest_sha or actual_size != manifest_size:
            raise ValueError(
                f"On-disk carrier {checked_relpath!r} SHA-256/size ({actual_sha}, {actual_size}) "
                f"disagrees with bundle_manifest.json ({manifest_sha}, {manifest_size})."
            )
        doc = parse_strict_json_bytes(raw_bytes, field_name=checked_relpath)
        if raw_bytes != canonical_json_bytes(doc):
            raise ValueError(
                f"On-disk carrier {checked_relpath!r} is not serialized as canonical JSON bytes."
            )
        assert_no_forged_status_claims(doc, context=checked_relpath)
        _verify_result_free_status_fields(doc, context=checked_relpath)
        if (
            validate_strict_bool(
                doc.get("synthetic_fixture"),
                field_name=f"{checked_relpath}.synthetic_fixture",
            )
            is not True
        ):
            raise ValueError(
                f"{checked_relpath}.synthetic_fixture must be True."
            )
        if doc.get("schema") != expected_schema:
            raise ValueError(
                f"{checked_relpath}.schema must be {expected_schema!r}, "
                f"got {doc.get('schema')!r}."
            )
        declared_self_sha = validate_sha256(
            doc.get(self_sha_key),
            field_name=f"{checked_relpath}.{self_sha_key}",
        )
        recomputed_self_sha = canonical_json_sha256(
            {k: v for k, v in doc.items() if k != self_sha_key}
        )
        if recomputed_self_sha != declared_self_sha:
            raise ValueError(
                f"{checked_relpath}.{self_sha_key} mismatch: declared {declared_self_sha} "
                f"!= recomputed {recomputed_self_sha}."
            )
        return doc

    def _read_verified_retained_source_bytes(
        desc: Any,
        *,
        context: str,
        expected_relpath: str,
        expected_artifact_kind: str,
    ) -> tuple[bytes, str, int]:
        if not isinstance(desc, Mapping):
            raise ValueError(f"{context} must be a descriptor mapping.")
        expected_desc_keys = {"relative_path", "sha256", "size_bytes"}
        if set(desc.keys()) != expected_desc_keys:
            raise ValueError(
                f"{context} keys must be {sorted(expected_desc_keys)}, "
                f"got {sorted(desc.keys())}."
            )
        relpath = validate_portable_relpath(
            desc.get("relative_path"), field_name=f"{context}.relative_path"
        )
        if not relpath.startswith("private/"):
            raise ValueError(
                f"{context}.relative_path ({relpath!r}) must reside under private/."
            )
        if relpath != expected_relpath:
            raise ValueError(
                f"{context}.relative_path must be {expected_relpath!r}, got {relpath!r}."
            )
        desc_sha = validate_sha256(
            desc.get("sha256"), field_name=f"{context}.sha256"
        )
        desc_size = validate_strict_int(
            desc.get("size_bytes"),
            field_name=f"{context}.size_bytes",
            min_value=1,
        )
        manifest_entry = recorded_by_path.get(relpath)
        if not isinstance(manifest_entry, Mapping):
            raise ValueError(
                f"{context} references {relpath!r} missing from bundle_manifest.json."
            )
        if manifest_entry.get("visibility_scope") != "private_custodian":
            raise ValueError(
                f"bundle_manifest.json entry {relpath!r} must have "
                f"visibility_scope='private_custodian', got {manifest_entry.get('visibility_scope')!r}."
            )
        if manifest_entry.get("artifact_kind") != expected_artifact_kind:
            raise ValueError(
                f"bundle_manifest.json entry {relpath!r} artifact_kind mismatch: "
                f"expected {expected_artifact_kind!r}, got {manifest_entry.get('artifact_kind')!r}."
            )
        if manifest_entry.get("schema") is not None:
            raise ValueError(
                f"bundle_manifest.json raw source entry {relpath!r} must have schema=None, "
                f"got {manifest_entry.get('schema')!r}."
            )
        manifest_sha = validate_sha256(
            manifest_entry.get("sha256"),
            field_name=f"bundle_manifest.{relpath}.sha256",
        )
        manifest_size = validate_strict_int(
            manifest_entry.get("size_bytes"),
            field_name=f"bundle_manifest.{relpath}.size_bytes",
            min_value=1,
        )
        raw_bytes = _read_regular_file_bytes(
            bdir / relpath, label=f"bundle file {relpath}"
        )
        actual_sha = sha256_bytes(raw_bytes, field_name=relpath)
        actual_size = len(raw_bytes)
        if actual_sha != desc_sha or actual_sha != manifest_sha:
            raise ValueError(
                f"{context} ({relpath}) SHA-256 mismatch: on-disk {actual_sha}, "
                f"descriptor {desc_sha}, bundle_manifest {manifest_sha}."
            )
        if actual_size != desc_size or actual_size != manifest_size:
            raise ValueError(
                f"{context} ({relpath}) size_bytes mismatch: on-disk {actual_size}, "
                f"descriptor {desc_size}, bundle_manifest {manifest_size}."
            )
        return raw_bytes, actual_sha, actual_size

    index_doc = _read_verified_bundle_json_carrier(
        RETAINED_EVALUATOR_SOURCES_RELPATH,
        expected_artifact_kind="private_retained_evaluator_sources_index_json",
        expected_schema=RETAINED_EVALUATOR_SOURCES_INDEX_SCHEMA,
        self_sha_key="retained_evaluator_sources_sha256",
    )
    expected_index_keys = {
        "schema",
        "synthetic_fixture",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "selected_identifier",
        "reciprocal_target_ids",
        "heavy_atom_target_ids",
        "t05_covalent_target_ids",
        "restraint_dictionary_ids",
        "t16_target_ids",
        "reciprocal_by_target_id",
        "heavy_atom_by_target_id",
        "t05_covalent_by_target_id",
        "restraint_dictionary_sources_by_id",
        "t16_by_target_id",
        "retained_evaluator_sources_sha256",
    }
    if set(index_doc.keys()) != expected_index_keys:
        raise ValueError(
            f"{RETAINED_EVALUATOR_SOURCES_RELPATH} keys must be {sorted(expected_index_keys)}, "
            f"got {sorted(index_doc.keys())}."
        )

    expected_all_pool_tids = [
        f"T{i:03d}" for i in range(1, SYNTHETIC_POOL_TARGET_COUNT + 1)
    ]
    expected_reciprocal_tids = list(
        REPRESENTATIVE_RECIPROCAL_EVALUATOR_TARGET_IDS
    )
    expected_heavy_tids = list(REPRESENTATIVE_HEAVY_ATOM_EVALUATOR_TARGET_IDS)
    expected_t05_tids = list(REPRESENTATIVE_T05_COVALENT_EVALUATOR_TARGET_IDS)
    expected_dict_ids = [
        "phenix_cdl_v1",
        "ccp4_clibd_mon_v1",
        "phenix_mon_lib_nuclear_v1",
        "phenix_mon_lib_as_output_v1",
    ]
    expected_t16_tids = [
        *REPRESENTATIVE_MULTI_CHAIN_T16_TARGET_IDS,
        HOMODIMER_T16_EXAMPLE_TARGET_ID,
    ]

    for list_key, map_key, expected_ids in (
        (
            "reciprocal_target_ids",
            "reciprocal_by_target_id",
            expected_reciprocal_tids,
        ),
        (
            "heavy_atom_target_ids",
            "heavy_atom_by_target_id",
            expected_heavy_tids,
        ),
        (
            "t05_covalent_target_ids",
            "t05_covalent_by_target_id",
            expected_t05_tids,
        ),
        (
            "restraint_dictionary_ids",
            "restraint_dictionary_sources_by_id",
            expected_dict_ids,
        ),
        ("t16_target_ids", "t16_by_target_id", expected_t16_tids),
    ):
        raw_id_list = index_doc.get(list_key)
        raw_map = index_doc.get(map_key)
        if raw_id_list != expected_ids:
            raise ValueError(
                f"{RETAINED_EVALUATOR_SOURCES_RELPATH}.{list_key} must equal "
                f"{expected_ids}, got {raw_id_list!r}."
            )
        if (
            not isinstance(raw_map, Mapping)
            or set(raw_map.keys()) != set(expected_ids)
            or len(raw_map) != len(expected_ids)
        ):
            raise ValueError(
                f"{RETAINED_EVALUATOR_SOURCES_RELPATH}.{map_key} keys must equal "
                f"{sorted(expected_ids)}."
            )

    intake_bundle_doc = _read_verified_bundle_json_carrier(
        "private/intake/candidate_intake_receipts.json",
        expected_artifact_kind="private_candidate_intake_receipts_json",
        expected_schema="phenix_stage3_candidate_intake_receipts_bundle_v1",
        self_sha_key="candidate_intake_receipts_bundle_sha256",
    )
    if (
        validate_strict_int(
            intake_bundle_doc.get("candidate_count"),
            field_name="candidate_intake_receipts.candidate_count",
            min_value=1,
        )
        != SYNTHETIC_POOL_TARGET_COUNT
    ):
        raise ValueError(
            f"candidate_intake_receipts.json candidate_count must be {SYNTHETIC_POOL_TARGET_COUNT}."
        )
    raw_intake_receipts = intake_bundle_doc.get("candidate_receipts")
    if (
        not isinstance(raw_intake_receipts, list)
        or len(raw_intake_receipts) != SYNTHETIC_POOL_TARGET_COUNT
    ):
        raise ValueError(
            f"candidate_intake_receipts.json candidate_receipts must be a list of {SYNTHETIC_POOL_TARGET_COUNT} records."
        )
    intake_by_tid: dict[str, Mapping[str, Any]] = {}
    for idx, rec in enumerate(raw_intake_receipts):
        rec_ctx = f"candidate_intake_receipts[{idx}]"
        if not isinstance(rec, Mapping):
            raise ValueError(f"{rec_ctx} must be a mapping.")
        assert_no_forged_status_claims(rec, context=rec_ctx)
        _verify_result_free_status_fields(rec, context=rec_ctx)
        if (
            validate_strict_bool(
                rec.get("synthetic_fixture"),
                field_name=f"{rec_ctx}.synthetic_fixture",
            )
            is not True
        ):
            raise ValueError(f"{rec_ctx}.synthetic_fixture must be True.")
        declared_cand_sha = validate_sha256(
            rec.get("candidate_contract_sha256"),
            field_name=f"{rec_ctx}.candidate_contract_sha256",
        )
        recomputed_cand_sha = canonical_json_sha256(
            {k: v for k, v in rec.items() if k != "candidate_contract_sha256"}
        )
        if recomputed_cand_sha != declared_cand_sha:
            raise ValueError(f"{rec_ctx}.candidate_contract_sha256 mismatch.")
        tid = validate_non_empty_str(
            rec.get("target_id"), field_name=f"{rec_ctx}.target_id"
        )
        if tid in intake_by_tid:
            raise ValueError(
                f"Duplicate target_id {tid!r} in candidate_intake_receipts.json."
            )
        intake_by_tid[tid] = rec
    if list(intake_by_tid.keys()) != expected_all_pool_tids:
        raise ValueError(
            "candidate_intake_receipts.json must enumerate T001..T048 in canonical order."
        )

    rsleep_plans_doc = _read_verified_bundle_json_carrier(
        "private/rsleep/rsleep_partition_plans_by_target.json",
        expected_artifact_kind="private_rsleep_partition_plans_json",
        expected_schema="phenix_stage3_rsleep_partition_plans_by_target_v1",
        self_sha_key="rsleep_partition_plans_by_target_sha256",
    )
    if (
        validate_strict_int(
            rsleep_plans_doc.get("target_count"),
            field_name="rsleep_partition_plans_by_target.target_count",
            min_value=1,
        )
        != SYNTHETIC_POOL_TARGET_COUNT
    ):
        raise ValueError(
            f"rsleep_partition_plans_by_target.json target_count must be {SYNTHETIC_POOL_TARGET_COUNT}."
        )
    plans_by_tid = rsleep_plans_doc.get("plans_by_target_id")
    if (
        not isinstance(plans_by_tid, Mapping)
        or set(plans_by_tid.keys()) != set(expected_all_pool_tids)
        or len(plans_by_tid) != len(expected_all_pool_tids)
    ):
        raise ValueError(
            "rsleep_partition_plans_by_target.json plans_by_target_id must enumerate T001..T048."
        )

    rsleep_tx_doc = _read_verified_bundle_json_carrier(
        "private/rsleep/rsleep_transformation_manifests_by_target.json",
        expected_artifact_kind="private_rsleep_transformation_manifests_json",
        expected_schema="phenix_stage3_rsleep_transformation_manifests_by_target_v1",
        self_sha_key="rsleep_transformation_manifests_by_target_sha256",
    )
    if (
        validate_strict_int(
            rsleep_tx_doc.get("target_count"),
            field_name="rsleep_transformation_manifests_by_target.target_count",
            min_value=1,
        )
        != SYNTHETIC_POOL_TARGET_COUNT
    ):
        raise ValueError(
            f"rsleep_transformation_manifests_by_target.json target_count must be {SYNTHETIC_POOL_TARGET_COUNT}."
        )
    tx_by_tid = rsleep_tx_doc.get("transformation_manifests_by_target_id")
    if (
        not isinstance(tx_by_tid, Mapping)
        or set(tx_by_tid.keys()) != set(expected_all_pool_tids)
        or len(tx_by_tid) != len(expected_all_pool_tids)
    ):
        raise ValueError(
            "rsleep_transformation_manifests_by_target.json transformation_manifests_by_target_id must enumerate T001..T048."
        )

    u11_mat_doc = _read_verified_bundle_json_carrier(
        "private/active_site/u11_materialized_contracts_by_target.json",
        expected_artifact_kind="private_u11_materialized_contracts_json",
        expected_schema="phenix_stage3_u11_materialized_contracts_by_target_v1",
        self_sha_key="u11_materialized_contracts_by_target_sha256",
    )
    expected_u11_tids = list(REPRESENTATIVE_ACTIVE_SITE_TARGET_IDS)
    u11_by_tid = u11_mat_doc.get("materialized_by_target_id")
    if (
        u11_mat_doc.get("materialized_target_ids") != expected_u11_tids
        or not isinstance(u11_by_tid, Mapping)
        or set(u11_by_tid.keys()) != set(expected_u11_tids)
        or len(u11_by_tid) != len(expected_u11_tids)
    ):
        raise ValueError(
            f"u11_materialized_contracts_by_target.json must enumerate {expected_u11_tids}."
        )

    base_result_free_carrier_keys = {
        "schema",
        "synthetic_fixture",
        "registration_status",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "selected_identifier",
    }

    reciprocal_carrier_doc = _read_verified_bundle_json_carrier(
        "private/evaluators/reciprocal_evaluator_contracts_by_target.json",
        expected_artifact_kind="private_reciprocal_evaluator_contracts_json",
        expected_schema="phenix_stage3_reciprocal_evaluator_contracts_by_target_v1",
        self_sha_key="reciprocal_evaluator_contracts_by_target_sha256",
    )
    expected_reciprocal_carrier_keys = base_result_free_carrier_keys | {
        "target_ids",
        "reciprocal_by_target_id",
        "reciprocal_evaluator_contracts_by_target_sha256",
    }
    reciprocal_carrier_by_tid = reciprocal_carrier_doc.get(
        "reciprocal_by_target_id"
    )
    if (
        set(reciprocal_carrier_doc.keys()) != expected_reciprocal_carrier_keys
        or reciprocal_carrier_doc.get("target_ids") != expected_reciprocal_tids
        or not isinstance(reciprocal_carrier_by_tid, Mapping)
        or set(reciprocal_carrier_by_tid.keys())
        != set(expected_reciprocal_tids)
        or len(reciprocal_carrier_by_tid) != len(expected_reciprocal_tids)
    ):
        raise ValueError(
            f"reciprocal_evaluator_contracts_by_target.json must enumerate {expected_reciprocal_tids} with exact carrier keys."
        )

    heavy_carrier_doc = _read_verified_bundle_json_carrier(
        "private/evaluators/heavy_atom_projections_by_target.json",
        expected_artifact_kind="private_heavy_atom_projections_json",
        expected_schema="phenix_stage3_heavy_atom_projections_by_target_v1",
        self_sha_key="heavy_atom_projections_by_target_sha256",
    )
    expected_heavy_carrier_keys = base_result_free_carrier_keys | {
        "target_ids",
        "heavy_atom_by_target_id",
        "heavy_atom_projections_by_target_sha256",
    }
    heavy_carrier_by_tid = heavy_carrier_doc.get("heavy_atom_by_target_id")
    if (
        set(heavy_carrier_doc.keys()) != expected_heavy_carrier_keys
        or heavy_carrier_doc.get("target_ids") != expected_heavy_tids
        or not isinstance(heavy_carrier_by_tid, Mapping)
        or set(heavy_carrier_by_tid.keys()) != set(expected_heavy_tids)
        or len(heavy_carrier_by_tid) != len(expected_heavy_tids)
    ):
        raise ValueError(
            f"heavy_atom_projections_by_target.json must enumerate {expected_heavy_tids} with exact carrier keys."
        )

    t05_carrier_doc = _read_verified_bundle_json_carrier(
        "private/evaluators/t05_covalent_contracts_by_target.json",
        expected_artifact_kind="private_t05_covalent_contracts_json",
        expected_schema="phenix_stage3_t05_covalent_contracts_by_target_v1",
        self_sha_key="t05_covalent_contracts_by_target_sha256",
    )
    expected_t05_carrier_keys = base_result_free_carrier_keys | {
        "target_ids",
        "t05_covalent_by_target_id",
        "t05_covalent_contracts_by_target_sha256",
    }
    t05_carrier_by_tid = t05_carrier_doc.get("t05_covalent_by_target_id")
    if (
        set(t05_carrier_doc.keys()) != expected_t05_carrier_keys
        or t05_carrier_doc.get("target_ids") != expected_t05_tids
        or not isinstance(t05_carrier_by_tid, Mapping)
        or set(t05_carrier_by_tid.keys()) != set(expected_t05_tids)
        or len(t05_carrier_by_tid) != len(expected_t05_tids)
    ):
        raise ValueError(
            f"t05_covalent_contracts_by_target.json must enumerate {expected_t05_tids} with exact carrier keys."
        )

    t16_carrier_doc = _read_verified_bundle_json_carrier(
        "private/evaluators/t16_interface_contracts_by_target.json",
        expected_artifact_kind="private_t16_interface_contracts_json",
        expected_schema="phenix_stage3_t16_interface_contracts_by_target_v1",
        self_sha_key="t16_interface_contracts_by_target_sha256",
    )
    expected_t16_carrier_keys = base_result_free_carrier_keys | {
        "target_ids",
        "t16_by_target_id",
        "t16_interface_contracts_by_target_sha256",
    }
    t16_carrier_by_tid = t16_carrier_doc.get("t16_by_target_id")
    if (
        set(t16_carrier_doc.keys()) != expected_t16_carrier_keys
        or t16_carrier_doc.get("target_ids") != expected_t16_tids
        or not isinstance(t16_carrier_by_tid, Mapping)
        or set(t16_carrier_by_tid.keys()) != set(expected_t16_tids)
        or len(t16_carrier_by_tid) != len(expected_t16_tids)
    ):
        raise ValueError(
            f"t16_interface_contracts_by_target.json must enumerate {expected_t16_tids} with exact carrier keys."
        )

    eval_summary_doc = _read_verified_bundle_json_carrier(
        "private/evaluators/evaluators_summary_receipt.json",
        expected_artifact_kind="private_evaluators_summary_receipt_json",
        expected_schema=STAGE3_EVALUATORS_ASSEMBLY_SCHEMA,
        self_sha_key="evaluators_assembly_sha256",
    )

    # 1. Reciprocal evaluator contracts replay from retained on-disk MTZ and R_sleep artifacts
    expected_rec_entry_keys = {
        "target_id",
        "parent_mtz_sha256",
        "intake_flag_selector_binding",
        "contract_receipt",
        "verification_receipt",
    }
    expected_rec_role_keys = {
        "parent_mtz_bytes",
        "hygiene_matched_pre_rsleep_control_bytes",
        "common_analysis_derivative_bytes",
    }
    for tid in expected_reciprocal_tids:
        rec_desc_map = index_doc["reciprocal_by_target_id"][tid]
        if (
            not isinstance(rec_desc_map, Mapping)
            or set(rec_desc_map.keys()) != expected_rec_role_keys
        ):
            raise ValueError(
                f"retained_evaluator_sources.reciprocal_by_target_id[{tid!r}] must have exact keys "
                f"{sorted(expected_rec_role_keys)}."
            )
        parent_mtz_bytes, parent_mtz_sha, _ = (
            _read_verified_retained_source_bytes(
                rec_desc_map["parent_mtz_bytes"],
                context=f"retained_evaluator_sources.reciprocal.{tid}.parent_mtz_bytes",
                expected_relpath=f"private/targets/{tid}/parent_reflections.mtz",
                expected_artifact_kind="private_target_parent_mtz",
            )
        )
        ctrl_mtz_bytes, ctrl_mtz_sha, _ = _read_verified_retained_source_bytes(
            rec_desc_map["hygiene_matched_pre_rsleep_control_bytes"],
            context=(
                f"retained_evaluator_sources.reciprocal.{tid}.hygiene_matched_pre_rsleep_control_bytes"
            ),
            expected_relpath=(
                f"private/targets/{tid}/hygiene_matched_pre_rsleep_control.mtz"
            ),
            expected_artifact_kind="private_target_hygiene_matched_control_mtz",
        )
        deriv_mtz_bytes, deriv_mtz_sha, _ = (
            _read_verified_retained_source_bytes(
                rec_desc_map["common_analysis_derivative_bytes"],
                context=(
                    f"retained_evaluator_sources.reciprocal.{tid}.common_analysis_derivative_bytes"
                ),
                expected_relpath=(
                    f"private/targets/{tid}/common_analysis_derivative.mtz"
                ),
                expected_artifact_kind="private_target_common_analysis_derivative_mtz",
            )
        )
        in_rec = intake_by_tid[tid]
        plan_rec = plans_by_tid[tid]
        tx_man = tx_by_tid[tid]
        if not isinstance(plan_rec, Mapping) or not isinstance(tx_man, Mapping):
            raise ValueError(
                f"Retained R_sleep plan/manifest for {tid!r} must be mappings."
            )
        rec_entry = reciprocal_carrier_by_tid[tid]
        if (
            not isinstance(rec_entry, Mapping)
            or set(rec_entry.keys()) != expected_rec_entry_keys
        ):
            raise ValueError(
                f"reciprocal_evaluator_contracts_by_target[{tid!r}] must have exact keys "
                f"{sorted(expected_rec_entry_keys)}."
            )
        if rec_entry.get("target_id") != tid:
            raise ValueError(
                f"reciprocal_evaluator_contracts_by_target[{tid!r}].target_id mismatch."
            )
        in_parent_mtz_sha = validate_sha256(
            in_rec.get("parent_mtz_sha256"),
            field_name=f"intake.{tid}.parent_mtz_sha256",
        )
        if (
            parent_mtz_sha != in_parent_mtz_sha
            or parent_mtz_sha != rec_entry.get("parent_mtz_sha256")
            or parent_mtz_sha != plan_rec.get("parent_mtz_sha256")
            or parent_mtz_sha != tx_man.get("parent_mtz_sha256")
            or ctrl_mtz_sha
            != tx_man.get("hygiene_matched_pre_rsleep_control_mtz_sha256")
            or deriv_mtz_sha
            != tx_man.get("common_analysis_derivative_mtz_sha256")
        ):
            raise ValueError(
                f"Reciprocal evaluator MTZ SHA-256 join mismatch on target {tid!r}."
            )
        in_sel = in_rec.get("mtz_selectors")
        plan_sel = plan_rec.get("input_selectors")
        if not isinstance(in_sel, Mapping) or not isinstance(plan_sel, Mapping):
            raise ValueError(
                f"Missing mtz_selectors or input_selectors for target {tid!r}."
            )
        expected_in_sel_keys = {
            "f_label",
            "sigf_label",
            "free_flag_label",
            "valid_flag_set",
            "test_flag_value",
        }
        if set(in_sel.keys()) != expected_in_sel_keys:
            raise ValueError(
                f"intake.{tid}.mtz_selectors keys must be {sorted(expected_in_sel_keys)}, "
                f"got {sorted(in_sel.keys())}."
            )
        in_f_label = validate_non_empty_str(
            in_sel.get("f_label"),
            field_name=f"intake.{tid}.mtz_selectors.f_label",
        )
        in_sigf_label = validate_non_empty_str(
            in_sel.get("sigf_label"),
            field_name=f"intake.{tid}.mtz_selectors.sigf_label",
        )
        in_free_flag_label = validate_non_empty_str(
            in_sel.get("free_flag_label"),
            field_name=f"intake.{tid}.mtz_selectors.free_flag_label",
        )
        if len({in_f_label, in_sigf_label, in_free_flag_label}) != 3:
            raise ValueError(
                f"intake.{tid}.mtz_selectors labels must be distinct."
            )
        raw_in_valid_flags = in_sel.get("valid_flag_set")
        if not isinstance(raw_in_valid_flags, list) or len(raw_in_valid_flags) < 2:
            raise ValueError(
                f"intake.{tid}.mtz_selectors.valid_flag_set must be a list of >= 2 strict ints."
            )
        in_valid_flag_set: list[int] = []
        seen_in_flags: set[int] = set()
        for f_idx, raw_flag in enumerate(raw_in_valid_flags):
            checked_flag = validate_strict_int(
                raw_flag,
                field_name=f"intake.{tid}.mtz_selectors.valid_flag_set[{f_idx}]",
            )
            if checked_flag in seen_in_flags:
                raise ValueError(
                    f"Duplicate flag {checked_flag} in intake.{tid}.mtz_selectors.valid_flag_set."
                )
            seen_in_flags.add(checked_flag)
            in_valid_flag_set.append(checked_flag)
        if in_valid_flag_set != sorted(in_valid_flag_set):
            raise ValueError(
                f"intake.{tid}.mtz_selectors.valid_flag_set must be sorted in ascending order."
            )
        in_test_flag_value = validate_strict_int(
            in_sel.get("test_flag_value"),
            field_name=f"intake.{tid}.mtz_selectors.test_flag_value",
        )
        if in_test_flag_value not in seen_in_flags:
            raise ValueError(
                f"intake.{tid}.mtz_selectors.test_flag_value ({in_test_flag_value}) is not in valid_flag_set."
            )
        expected_input_labels = [in_f_label, in_sigf_label, in_free_flag_label]
        expected_flag_binding = {
            "free_flag_label": in_free_flag_label,
            "valid_flag_set": in_valid_flag_set,
            "test_flag_value": in_test_flag_value,
        }
        rec_contract = rec_entry.get("contract_receipt")
        rec_ver = rec_entry.get("verification_receipt")
        if not isinstance(rec_contract, Mapping) or not isinstance(
            rec_ver, Mapping
        ):
            raise ValueError(
                f"reciprocal_evaluator_contracts_by_target[{tid!r}] contract_receipt and verification_receipt must be mappings."
            )
        assert_no_forged_status_claims(
            rec_contract, context=f"reciprocal.{tid}.contract_receipt"
        )
        assert_no_forged_status_claims(
            rec_ver, context=f"reciprocal.{tid}.verification_receipt"
        )
        _verify_result_free_status_fields(
            rec_contract, context=f"reciprocal.{tid}.contract_receipt"
        )
        _verify_result_free_status_fields(
            rec_ver, context=f"reciprocal.{tid}.verification_receipt"
        )
        if (
            validate_strict_bool(
                rec_contract.get("synthetic_fixture"),
                field_name=f"reciprocal.{tid}.contract_receipt.synthetic_fixture",
            )
            is not True
        ):
            raise ValueError(
                f"reciprocal.{tid}.contract_receipt must keep synthetic_fixture=True."
            )
        rec_sel = rec_contract.get("input_selectors")
        if not isinstance(rec_sel, Mapping):
            raise ValueError(
                f"reciprocal.{tid}.contract_receipt.input_selectors must be a mapping."
            )
        outer_flag_binding = rec_entry.get("intake_flag_selector_binding")
        contract_flag_binding = rec_contract.get(
            "intake_flag_selector_binding"
        )
        if (
            not isinstance(outer_flag_binding, Mapping)
            or not isinstance(contract_flag_binding, Mapping)
            or not _strict_value_and_type_equal(
                outer_flag_binding, expected_flag_binding
            )
            or not _strict_value_and_type_equal(
                contract_flag_binding, expected_flag_binding
            )
            or not _strict_value_and_type_equal(
                plan_sel.get("f_label"), in_f_label
            )
            or not _strict_value_and_type_equal(
                plan_sel.get("sigf_label"), in_sigf_label
            )
            or not _strict_value_and_type_equal(
                plan_sel.get("flag_label"), in_free_flag_label
            )
            or not _strict_value_and_type_equal(
                plan_sel.get("input_labels"), expected_input_labels
            )
            or not _strict_value_and_type_equal(
                plan_sel.get("flag_values"), in_valid_flag_set
            )
            or not _strict_value_and_type_equal(
                plan_sel.get("free_value"), in_test_flag_value
            )
            or not _strict_value_and_type_equal(
                rec_sel.get("f_label"), in_f_label
            )
            or not _strict_value_and_type_equal(
                rec_sel.get("sigf_label"), in_sigf_label
            )
            or not _strict_value_and_type_equal(
                rec_sel.get("flag_label"), in_free_flag_label
            )
            or not _strict_value_and_type_equal(
                rec_sel.get("input_labels"), expected_input_labels
            )
            or not _strict_value_and_type_equal(
                rec_sel.get("flag_values"), in_valid_flag_set
            )
            or not _strict_value_and_type_equal(
                rec_sel.get("free_value"), in_test_flag_value
            )
        ):
            raise ValueError(
                f"Reciprocal evaluator MTZ f_label/sigf_label/flag selector binding mismatch on target {tid!r}."
            )
        bin_layout = rec_contract.get("gemmi_post_rescale_bin_domain_layout")
        if (
            "bin_domain_declaration" not in rec_contract
            or rec_contract.get("bin_domain_declaration") is not None
            or not isinstance(bin_layout, Mapping)
            or bin_layout.get("bin_domain_policy_status")
            != BIN_DOMAIN_POLICY_STATUS_UNSELECTED
            or bin_layout.get("bin_domain_layout_status")
            != BIN_DOMAIN_LAYOUT_STATUS_UNASSESSED
            or "bin_domain_declaration" not in bin_layout
            or bin_layout.get("bin_domain_declaration") is not None
            or validate_strict_bool(
                bin_layout.get("approved_study_freeze"),
                field_name=f"reciprocal.{tid}.gemmi_post_rescale_bin_domain_layout.approved_study_freeze",
            )
            is not False
            or rec_ver.get("bin_domain_policy_status")
            != BIN_DOMAIN_POLICY_STATUS_UNSELECTED
            or rec_ver.get("bin_domain_layout_status")
            != BIN_DOMAIN_LAYOUT_STATUS_UNASSESSED
            or validate_strict_bool(
                rec_ver.get("approved_study_freeze"),
                field_name=f"reciprocal.{tid}.verification_receipt.approved_study_freeze",
            )
            is not False
        ):
            raise ValueError(
                f"reciprocal.{tid} must keep gemmi_post_rescale_bin_domain_layout unselected/unassessed with bin_domain_declaration=None."
            )
        replayed_rec_ver = verify_reciprocal_space_evaluator_contract(
            rec_contract,
            plan_receipt=plan_rec,
            parent_mtz_bytes=parent_mtz_bytes,
            expected_parent_mtz_sha256=in_parent_mtz_sha,
            transformation_manifest=tx_man,
            common_analysis_derivative_bytes=deriv_mtz_bytes,
            hygiene_matched_pre_rsleep_control_bytes=ctrl_mtz_bytes,
            bin_domain_declaration=None,
        )
        if (
            not _strict_value_and_type_equal(replayed_rec_ver, rec_ver)
            or canonical_json_bytes(replayed_rec_ver)
            != canonical_json_bytes(rec_ver)
            or replayed_rec_ver.get("contract_receipt_sha256")
            != rec_contract.get("contract_receipt_sha256")
        ):
            raise ValueError(
                f"On-disk reciprocal evaluator contract for {tid!r} failed replay verification."
            )

    # 2. Heavy-atom population projection contracts replay from retained on-disk PDB and U11 inventory
    expected_ha_entry_keys = {
        "target_id",
        "parent_model_sha256",
        "inventory_sha256",
        "reference_projection",
        "candidate_projection",
    }
    expected_ha_role_keys = {
        "model_bytes",
        "reference_model_bytes",
        "candidate_model_bytes",
    }
    for tid in expected_heavy_tids:
        ha_desc_map = index_doc["heavy_atom_by_target_id"][tid]
        if (
            not isinstance(ha_desc_map, Mapping)
            or set(ha_desc_map.keys()) != expected_ha_role_keys
        ):
            raise ValueError(
                f"retained_evaluator_sources.heavy_atom_by_target_id[{tid!r}] must have exact keys "
                f"{sorted(expected_ha_role_keys)}."
            )
        expected_ha_relpath = f"private/targets/{tid}/starting_model.pdb"
        model_bytes, model_sha, _ = _read_verified_retained_source_bytes(
            ha_desc_map["model_bytes"],
            context=f"retained_evaluator_sources.heavy_atom.{tid}.model_bytes",
            expected_relpath=expected_ha_relpath,
            expected_artifact_kind="private_target_starting_model_pdb",
        )
        ref_bytes, ref_sha, _ = _read_verified_retained_source_bytes(
            ha_desc_map["reference_model_bytes"],
            context=f"retained_evaluator_sources.heavy_atom.{tid}.reference_model_bytes",
            expected_relpath=expected_ha_relpath,
            expected_artifact_kind="private_target_starting_model_pdb",
        )
        cand_bytes, cand_sha, _ = _read_verified_retained_source_bytes(
            ha_desc_map["candidate_model_bytes"],
            context=f"retained_evaluator_sources.heavy_atom.{tid}.candidate_model_bytes",
            expected_relpath=expected_ha_relpath,
            expected_artifact_kind="private_target_starting_model_pdb",
        )
        if (
            ha_desc_map["model_bytes"] != ha_desc_map["reference_model_bytes"]
            or ha_desc_map["model_bytes"]
            != ha_desc_map["candidate_model_bytes"]
            or model_bytes != ref_bytes
            or model_bytes != cand_bytes
            or model_sha != ref_sha
            or model_sha != cand_sha
        ):
            raise ValueError(
                f"retained_evaluator_sources.heavy_atom.{tid} model/reference/candidate descriptors must agree."
            )
        in_rec = intake_by_tid[tid]
        in_parent_model_sha = validate_sha256(
            in_rec.get("parent_model_sha256"),
            field_name=f"intake.{tid}.parent_model_sha256",
        )
        if tid not in u11_by_tid:
            raise ValueError(
                f"Heavy-atom target {tid!r} is missing from u11_materialized_contracts_by_target.json."
            )
        u11_mat = u11_by_tid[tid]
        if not isinstance(u11_mat, Mapping):
            raise ValueError(
                f"u11_materialized_contracts_by_target[{tid!r}] must be a mapping."
            )
        u11_inv = u11_mat.get("inventory_record")
        if not isinstance(u11_inv, Mapping):
            raise ValueError(
                f"u11_materialized_contracts_by_target[{tid!r}].inventory_record must be a mapping."
            )
        assert_no_forged_status_claims(
            u11_inv, context=f"u11.{tid}.inventory_record"
        )
        _verify_result_free_status_fields(
            u11_inv, context=f"u11.{tid}.inventory_record"
        )
        u11_inv_sha = validate_sha256(
            u11_inv.get("inventory_sha256"),
            field_name=f"u11.{tid}.inventory_record.inventory_sha256",
        )
        ha_entry = heavy_carrier_by_tid[tid]
        if (
            not isinstance(ha_entry, Mapping)
            or set(ha_entry.keys()) != expected_ha_entry_keys
        ):
            raise ValueError(
                f"heavy_atom_projections_by_target[{tid!r}] must have exact keys "
                f"{sorted(expected_ha_entry_keys)}."
            )
        if (
            ha_entry.get("target_id") != tid
            or u11_mat.get("target_id") != tid
            or model_sha != in_parent_model_sha
            or ha_entry.get("parent_model_sha256") != model_sha
            or u11_mat.get("parent_model_sha256") != model_sha
            or u11_inv.get("parent_model_sha256") != model_sha
            or ha_entry.get("inventory_sha256") != u11_inv_sha
        ):
            raise ValueError(
                f"Heavy-atom evaluator model/inventory SHA-256 join mismatch on target {tid!r}."
            )
        ref_proj = ha_entry.get("reference_projection")
        cand_proj = ha_entry.get("candidate_projection")
        if not isinstance(ref_proj, Mapping) or not isinstance(
            cand_proj, Mapping
        ):
            raise ValueError(
                f"heavy_atom_projections_by_target[{tid!r}] reference_projection and candidate_projection must be mappings."
            )
        assert_no_forged_status_claims(
            ref_proj, context=f"heavy_atom.{tid}.reference_projection"
        )
        assert_no_forged_status_claims(
            cand_proj, context=f"heavy_atom.{tid}.candidate_projection"
        )
        _verify_result_free_status_fields(
            ref_proj, context=f"heavy_atom.{tid}.reference_projection"
        )
        _verify_result_free_status_fields(
            cand_proj, context=f"heavy_atom.{tid}.candidate_projection"
        )
        replayed_ha_ref = verify_heavy_atom_population_projection_record(
            ref_proj,
            model_bytes=ref_bytes,
            inventory_record=u11_inv,
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=in_parent_model_sha,
            expected_inventory_sha256=u11_inv_sha,
        )
        replayed_ha_cand = verify_heavy_atom_population_projection_record(
            cand_proj,
            model_bytes=cand_bytes,
            inventory_record=u11_inv,
            require_byte_verified_completeness=True,
            require_resolved_u07=True,
            expected_model_sha256=in_parent_model_sha,
            expected_inventory_sha256=u11_inv_sha,
        )
        if (
            replayed_ha_ref.get("model_role") != "reference"
            or replayed_ha_cand.get("model_role") != "candidate"
            or not _strict_value_and_type_equal(replayed_ha_ref, ref_proj)
            or canonical_json_bytes(replayed_ha_ref)
            != canonical_json_bytes(ref_proj)
            or not _strict_value_and_type_equal(replayed_ha_cand, cand_proj)
            or canonical_json_bytes(replayed_ha_cand)
            != canonical_json_bytes(cand_proj)
        ):
            raise ValueError(
                f"On-disk heavy-atom projections for {tid!r} failed replay verification."
            )

    # 3. T05 and covalent geometry contracts replay from retained on-disk PDBs and restraint dictionaries
    verified_dict_sha_by_id: dict[str, str] = {}
    for dict_id in expected_dict_ids:
        dict_desc = index_doc["restraint_dictionary_sources_by_id"][dict_id]
        _, dict_sha, _ = _read_verified_retained_source_bytes(
            dict_desc,
            context=(
                f"retained_evaluator_sources.restraint_dictionary_sources_by_id.{dict_id}"
            ),
            expected_relpath=(
                f"private/evaluators/restraint_dictionary_sources/{dict_id}.txt"
            ),
            expected_artifact_kind="private_synthetic_restraint_dictionary_source_txt",
        )
        verified_dict_sha_by_id[dict_id] = dict_sha

    expected_t05_entry_keys = {
        "target_id",
        "as_output_coordinate_sha256",
        "standardized_coordinate_sha256",
        "contract_receipt",
        "verification_receipt",
    }
    expected_t05_role_keys = {
        "as_output_coordinate_bytes",
        "standardized_coordinate_bytes",
    }
    for tid in expected_t05_tids:
        t05_desc_map = index_doc["t05_covalent_by_target_id"][tid]
        if (
            not isinstance(t05_desc_map, Mapping)
            or set(t05_desc_map.keys()) != expected_t05_role_keys
        ):
            raise ValueError(
                f"retained_evaluator_sources.t05_covalent_by_target_id[{tid!r}] must have exact keys "
                f"{sorted(expected_t05_role_keys)}."
            )
        as_out_bytes, as_out_sha, _ = _read_verified_retained_source_bytes(
            t05_desc_map["as_output_coordinate_bytes"],
            context=(
                f"retained_evaluator_sources.t05_covalent.{tid}.as_output_coordinate_bytes"
            ),
            expected_relpath=f"private/targets/{tid}/starting_model.pdb",
            expected_artifact_kind="private_target_starting_model_pdb",
        )
        std_bytes, std_sha, _ = _read_verified_retained_source_bytes(
            t05_desc_map["standardized_coordinate_bytes"],
            context=(
                f"retained_evaluator_sources.t05_covalent.{tid}.standardized_coordinate_bytes"
            ),
            expected_relpath=(
                f"private/targets/{tid}/t05_standardized_nuclear_h_model.pdb"
            ),
            expected_artifact_kind="private_t05_standardized_nuclear_h_model_pdb",
        )
        in_rec = intake_by_tid[tid]
        in_parent_model_sha = validate_sha256(
            in_rec.get("parent_model_sha256"),
            field_name=f"intake.{tid}.parent_model_sha256",
        )
        t05_entry = t05_carrier_by_tid[tid]
        if (
            not isinstance(t05_entry, Mapping)
            or set(t05_entry.keys()) != expected_t05_entry_keys
        ):
            raise ValueError(
                f"t05_covalent_contracts_by_target[{tid!r}] must have exact keys "
                f"{sorted(expected_t05_entry_keys)}."
            )
        expected_std_bytes = _build_standardized_nuclear_h_pdb_from_precursor(
            as_out_bytes
        )
        if (
            t05_entry.get("target_id") != tid
            or as_out_sha != in_parent_model_sha
            or t05_entry.get("as_output_coordinate_sha256") != as_out_sha
            or t05_entry.get("standardized_coordinate_sha256") != std_sha
            or std_sha == as_out_sha
            or std_bytes != expected_std_bytes
        ):
            raise ValueError(
                f"T05/covalent coordinate SHA-256 or precursor derivation mismatch on target {tid!r}."
            )
        t05_contract = t05_entry.get("contract_receipt")
        t05_ver = t05_entry.get("verification_receipt")
        if not isinstance(t05_contract, Mapping) or not isinstance(
            t05_ver, Mapping
        ):
            raise ValueError(
                f"t05_covalent_contracts_by_target[{tid!r}] contract_receipt and verification_receipt must be mappings."
            )
        assert_no_forged_status_claims(
            t05_contract, context=f"t05_covalent.{tid}.contract_receipt"
        )
        assert_no_forged_status_claims(
            t05_ver, context=f"t05_covalent.{tid}.verification_receipt"
        )
        _verify_result_free_status_fields(
            t05_contract, context=f"t05_covalent.{tid}.contract_receipt"
        )
        _verify_result_free_status_fields(
            t05_ver, context=f"t05_covalent.{tid}.verification_receipt"
        )
        t05_branches = t05_contract.get("t05_branches")
        cov_channels = t05_contract.get("covalent_geometry_channels")
        flip_decl = t05_contract.get("flip_conflict_declaration")
        lineage = t05_contract.get("t05_precursor_lineage")
        if (
            not isinstance(t05_branches, list)
            or len(t05_branches) != 2
            or not isinstance(cov_channels, list)
            or len(cov_channels) != 2
            or not isinstance(flip_decl, Mapping)
            or not isinstance(lineage, Mapping)
        ):
            raise ValueError(
                f"t05_covalent.{tid} contract_receipt is missing required 2-element t05_branches, covalent_geometry_channels, flip_conflict_declaration, or t05_precursor_lineage."
            )
        branches_by_id: dict[str, Mapping[str, Any]] = {}
        for idx, br in enumerate(t05_branches):
            if not isinstance(br, Mapping):
                raise ValueError(
                    f"t05_covalent.{tid}.t05_branches[{idx}] must be a mapping."
                )
            b_id = validate_non_empty_str(
                br.get("branch_id"),
                field_name=f"t05_covalent.{tid}.t05_branches[{idx}].branch_id",
            )
            if b_id in branches_by_id:
                raise ValueError(
                    f"Duplicate branch_id {b_id!r} in t05_covalent.{tid}.t05_branches."
                )
            branches_by_id[b_id] = br
        if set(branches_by_id.keys()) != {
            T05_BRANCH_STANDARDIZED_REDUCE_PROBE,
            T05_BRANCH_AS_OUTPUT_COORDINATES,
        }:
            raise ValueError(
                f"t05_covalent.{tid}.t05_branches must contain exact branch_ids "
                f"{[T05_BRANCH_STANDARDIZED_REDUCE_PROBE, T05_BRANCH_AS_OUTPUT_COORDINATES]}."
            )
        channels_by_id: dict[str, Mapping[str, Any]] = {}
        for idx, ch in enumerate(cov_channels):
            if not isinstance(ch, Mapping):
                raise ValueError(
                    f"t05_covalent.{tid}.covalent_geometry_channels[{idx}] must be a mapping."
                )
            c_id = validate_non_empty_str(
                ch.get("channel_id"),
                field_name=f"t05_covalent.{tid}.covalent_geometry_channels[{idx}].channel_id",
            )
            if c_id in channels_by_id:
                raise ValueError(
                    f"Duplicate channel_id {c_id!r} in t05_covalent.{tid}.covalent_geometry_channels."
                )
            channels_by_id[c_id] = ch
        if set(channels_by_id.keys()) != {
            COVALENT_CHANNEL_PHENIX_CDL,
            COVALENT_CHANNEL_GEMMI_CLIBD_MON,
        }:
            raise ValueError(
                f"t05_covalent.{tid}.covalent_geometry_channels must contain exact channel_ids "
                f"{[COVALENT_CHANNEL_PHENIX_CDL, COVALENT_CHANNEL_GEMMI_CLIBD_MON]}."
            )
        std_branch = branches_by_id[T05_BRANCH_STANDARDIZED_REDUCE_PROBE]
        as_out_branch = branches_by_id[T05_BRANCH_AS_OUTPUT_COORDINATES]
        cdl_channel = channels_by_id[COVALENT_CHANNEL_PHENIX_CDL]
        clibd_channel = channels_by_id[COVALENT_CHANNEL_GEMMI_CLIBD_MON]
        if (
            std_branch.get("restraint_dictionary_id")
            != "phenix_mon_lib_nuclear_v1"
            or std_branch.get("restraint_dictionary_sha256")
            != verified_dict_sha_by_id["phenix_mon_lib_nuclear_v1"]
            or as_out_branch.get("restraint_dictionary_id")
            != "phenix_mon_lib_as_output_v1"
            or as_out_branch.get("restraint_dictionary_sha256")
            != verified_dict_sha_by_id["phenix_mon_lib_as_output_v1"]
            or cdl_channel.get("restraint_dictionary_id") != "phenix_cdl_v1"
            or cdl_channel.get("restraint_dictionary_sha256")
            != verified_dict_sha_by_id["phenix_cdl_v1"]
            or clibd_channel.get("restraint_dictionary_id")
            != "ccp4_clibd_mon_v1"
            or clibd_channel.get("restraint_dictionary_sha256")
            != verified_dict_sha_by_id["ccp4_clibd_mon_v1"]
        ):
            raise ValueError(
                f"t05_covalent.{tid} restraint_dictionary_id or restraint_dictionary_sha256 disagrees with retained on-disk dictionary files."
            )
        if (
            std_branch.get("input_coordinate_sha256") != std_sha
            or std_branch.get("precursor_coordinate_sha256") != as_out_sha
            or std_branch.get("transformation_input_coordinate_sha256")
            != as_out_sha
            or std_branch.get("transformation_output_coordinate_sha256")
            != std_sha
            or as_out_branch.get("input_coordinate_sha256") != as_out_sha
            or as_out_branch.get("precursor_coordinate_sha256") != as_out_sha
            or cdl_channel.get("input_coordinate_sha256") != as_out_sha
            or clibd_channel.get("input_coordinate_sha256") != as_out_sha
            or lineage.get("common_precursor_coordinate_sha256") != as_out_sha
            or lineage.get("as_output_branch_input_coordinate_sha256")
            != as_out_sha
            or lineage.get(
                "standardized_branch_transformation_input_coordinate_sha256"
            )
            != as_out_sha
            or lineage.get(
                "standardized_branch_transformation_output_coordinate_sha256"
            )
            != std_sha
            or lineage.get("standardized_branch_probe_input_coordinate_sha256")
            != std_sha
        ):
            raise ValueError(
                f"t05_covalent.{tid} branch/channel/precursor coordinate SHA-256 binding mismatch."
            )
        if (
            flip_decl.get("criterion_id") != FLIP_CONFLICT_CRITERION_ID
            or flip_decl.get("short_id") != FLIP_CONFLICT_SHORT_ID
            or flip_decl.get("policy_state") != FLIP_CONFLICT_POLICY_STATE
            or flip_decl.get("evidence_state") != FLIP_CONFLICT_EVIDENCE_STATE
            or validate_strict_bool(
                flip_decl.get("gradeable"),
                field_name=f"t05_covalent.{tid}.flip_conflict_declaration.gradeable",
            )
            is not FLIP_CONFLICT_GRADEABLE
            or flip_decl.get("pass_criterion_bindings") != []
            or "stage2_readout_contract" not in t05_contract
            or t05_contract.get("stage2_readout_contract") is not None
            or "stage2_readout_contract_sha256" not in t05_contract
            or t05_contract.get("stage2_readout_contract_sha256") is not None
            or validate_strict_bool(
                t05_ver.get("stage2_readout_contract_bound"),
                field_name=f"t05_covalent.{tid}.verification_receipt.stage2_readout_contract_bound",
            )
            is not False
            or "stage2_readout_contract_sha256" not in t05_ver
            or t05_ver.get("stage2_readout_contract_sha256") is not None
        ):
            raise ValueError(
                f"t05_covalent.{tid} must keep flip_conflict_declaration suspended/ungradeable and stage2_readout_contract unbound."
            )
        replayed_t05_ver = verify_t05_and_covalent_geometry_evaluator_contract(
            t05_contract,
            standardized_coordinate_bytes=std_bytes,
            as_output_coordinate_bytes=as_out_bytes,
            expected_target_id=tid,
        )
        if (
            not _strict_value_and_type_equal(replayed_t05_ver, t05_ver)
            or canonical_json_bytes(replayed_t05_ver)
            != canonical_json_bytes(t05_ver)
            or replayed_t05_ver.get("contract_receipt_sha256")
            != t05_contract.get("contract_receipt_sha256")
        ):
            raise ValueError(
                f"On-disk T05/covalent contract for {tid!r} failed replay verification."
            )

    # 4. T16 interface and assembly evaluator contracts replay from retained on-disk PDBs
    base_t16_entry_keys = {
        "target_id",
        "reference_sequence_inventory",
        "candidate_sequence_inventory",
        "independent_headline_source_record",
        "symmetric_mapping_and_headline_contract",
        "bsa_pisa_population_and_arithmetic_contract",
        "unified_contract",
        "verification_receipt",
    }
    expected_homodimer_lineage_keys = {
        "derived_from_pool_target_id",
        "derived_from_parent_model_sha256",
        "derived_homodimer_model_sha256",
        "derivation_method",
        "enrolled_cohort_target",
    }
    for tid in expected_t16_tids:
        t16_desc_map = index_doc["t16_by_target_id"][tid]
        if not isinstance(t16_desc_map, Mapping):
            raise ValueError(
                f"retained_evaluator_sources.t16_by_target_id[{tid!r}] must be a mapping."
            )
        t16_entry = t16_carrier_by_tid[tid]
        if not isinstance(t16_entry, Mapping):
            raise ValueError(
                f"t16_interface_contracts_by_target[{tid!r}] must be a mapping."
            )
        if tid == HOMODIMER_T16_EXAMPLE_TARGET_ID:
            expected_roles = {
                "reference_model_bytes",
                "candidate_model_bytes",
                "derived_from_parent_model_bytes",
            }
            expected_entry_keys = base_t16_entry_keys | {
                "synthetic_homodimer_derivation_lineage"
            }
            if set(t16_desc_map.keys()) != expected_roles:
                raise ValueError(
                    f"retained_evaluator_sources.t16_by_target_id[{tid!r}] must have exact keys "
                    f"{sorted(expected_roles)}."
                )
            if set(t16_entry.keys()) != expected_entry_keys:
                raise ValueError(
                    f"t16_interface_contracts_by_target[{tid!r}] must have exact keys "
                    f"{sorted(expected_entry_keys)}."
                )
            hom_relpath = (
                "private/evaluators/t16_models/T002_HOMODIMER_model.pdb"
            )
            ref_bytes, ref_sha, _ = _read_verified_retained_source_bytes(
                t16_desc_map["reference_model_bytes"],
                context=f"retained_evaluator_sources.t16.{tid}.reference_model_bytes",
                expected_relpath=hom_relpath,
                expected_artifact_kind="private_t16_synthetic_homodimer_model_pdb",
            )
            cand_bytes, cand_sha, _ = _read_verified_retained_source_bytes(
                t16_desc_map["candidate_model_bytes"],
                context=f"retained_evaluator_sources.t16.{tid}.candidate_model_bytes",
                expected_relpath=hom_relpath,
                expected_artifact_kind="private_t16_synthetic_homodimer_model_pdb",
            )
            parent_t2_bytes, parent_t2_sha, _ = (
                _read_verified_retained_source_bytes(
                    t16_desc_map["derived_from_parent_model_bytes"],
                    context=(
                        f"retained_evaluator_sources.t16.{tid}.derived_from_parent_model_bytes"
                    ),
                    expected_relpath="private/targets/T002/starting_model.pdb",
                    expected_artifact_kind="private_target_starting_model_pdb",
                )
            )
            in_t2_model_sha = validate_sha256(
                intake_by_tid["T002"].get("parent_model_sha256"),
                field_name="intake.T002.parent_model_sha256",
            )
            expected_hom_bytes = _build_t16_homodimer_pdb_from_single_chain_a(
                parent_t2_bytes
            )
            hom_lin = t16_entry.get("synthetic_homodimer_derivation_lineage")
            if (
                t16_desc_map["reference_model_bytes"]
                != t16_desc_map["candidate_model_bytes"]
                or ref_bytes != cand_bytes
                or ref_sha != cand_sha
                or parent_t2_sha != in_t2_model_sha
                or ref_sha == parent_t2_sha
                or ref_bytes != expected_hom_bytes
                or not isinstance(hom_lin, Mapping)
                or set(hom_lin.keys()) != expected_homodimer_lineage_keys
                or hom_lin.get("derived_from_pool_target_id") != "T002"
                or hom_lin.get("derived_from_parent_model_sha256")
                != parent_t2_sha
                or hom_lin.get("derived_homodimer_model_sha256") != ref_sha
                or hom_lin.get("derivation_method")
                != "duplicate_chain_A_to_chain_B_with_plus_12A_Y_translation_synthetic_example_only"
                or validate_strict_bool(
                    hom_lin.get("enrolled_cohort_target"),
                    field_name=f"t16.{tid}.enrolled_cohort_target",
                )
                is not False
            ):
                raise ValueError(
                    "T002_HOMODIMER derivation lineage or model bytes disagree with T002 starting_model.pdb."
                )
        else:
            expected_roles = {
                "reference_model_bytes",
                "candidate_model_bytes",
            }
            if set(t16_desc_map.keys()) != expected_roles:
                raise ValueError(
                    f"retained_evaluator_sources.t16_by_target_id[{tid!r}] must have exact keys "
                    f"{sorted(expected_roles)}."
                )
            if set(t16_entry.keys()) != base_t16_entry_keys:
                raise ValueError(
                    f"t16_interface_contracts_by_target[{tid!r}] must have exact keys "
                    f"{sorted(base_t16_entry_keys)}."
                )
            ord_relpath = f"private/targets/{tid}/starting_model.pdb"
            ref_bytes, ref_sha, _ = _read_verified_retained_source_bytes(
                t16_desc_map["reference_model_bytes"],
                context=f"retained_evaluator_sources.t16.{tid}.reference_model_bytes",
                expected_relpath=ord_relpath,
                expected_artifact_kind="private_target_starting_model_pdb",
            )
            cand_bytes, cand_sha, _ = _read_verified_retained_source_bytes(
                t16_desc_map["candidate_model_bytes"],
                context=f"retained_evaluator_sources.t16.{tid}.candidate_model_bytes",
                expected_relpath=ord_relpath,
                expected_artifact_kind="private_target_starting_model_pdb",
            )
            in_rec = intake_by_tid[tid]
            in_parent_model_sha = validate_sha256(
                in_rec.get("parent_model_sha256"),
                field_name=f"intake.{tid}.parent_model_sha256",
            )
            if (
                t16_desc_map["reference_model_bytes"]
                != t16_desc_map["candidate_model_bytes"]
                or ref_bytes != cand_bytes
                or ref_sha != cand_sha
                or ref_sha != in_parent_model_sha
            ):
                raise ValueError(
                    f"T16 target {tid!r} reference/candidate model descriptors or SHA-256 disagree with intake."
                )

        if t16_entry.get("target_id") != tid:
            raise ValueError(
                f"t16_interface_contracts_by_target[{tid!r}].target_id mismatch."
            )
        ref_inv = t16_entry.get("reference_sequence_inventory")
        cand_inv = t16_entry.get("candidate_sequence_inventory")
        headline_src = t16_entry.get("independent_headline_source_record")
        map_contract = t16_entry.get("symmetric_mapping_and_headline_contract")
        bsa_contract = t16_entry.get(
            "bsa_pisa_population_and_arithmetic_contract"
        )
        unified = t16_entry.get("unified_contract")
        ver_rec = t16_entry.get("verification_receipt")
        for sub_name, sub_doc in (
            ("reference_sequence_inventory", ref_inv),
            ("candidate_sequence_inventory", cand_inv),
            ("independent_headline_source_record", headline_src),
            ("symmetric_mapping_and_headline_contract", map_contract),
            ("bsa_pisa_population_and_arithmetic_contract", bsa_contract),
            ("unified_contract", unified),
            ("verification_receipt", ver_rec),
        ):
            sub_ctx = f"t16.{tid}.{sub_name}"
            if not isinstance(sub_doc, Mapping):
                raise ValueError(f"{sub_ctx} must be a mapping.")
            assert_no_forged_status_claims(sub_doc, context=sub_ctx)
            _verify_result_free_status_fields(sub_doc, context=sub_ctx)

        assert isinstance(ref_inv, Mapping)
        assert isinstance(cand_inv, Mapping)
        assert isinstance(headline_src, Mapping)
        assert isinstance(map_contract, Mapping)
        assert isinstance(bsa_contract, Mapping)
        assert isinstance(unified, Mapping)
        assert isinstance(ver_rec, Mapping)

        ref_inv_model_sha = validate_sha256(
            ref_inv.get("parent_model_sha256"),
            field_name=f"t16.{tid}.reference_sequence_inventory.parent_model_sha256",
        )
        cand_inv_model_sha = validate_sha256(
            cand_inv.get("parent_model_sha256"),
            field_name=f"t16.{tid}.candidate_sequence_inventory.parent_model_sha256",
        )
        ref_inv_receipt_sha = validate_sha256(
            ref_inv.get("inventory_receipt_sha256"),
            field_name=f"t16.{tid}.reference_sequence_inventory.inventory_receipt_sha256",
        )
        cand_inv_receipt_sha = validate_sha256(
            cand_inv.get("inventory_receipt_sha256"),
            field_name=f"t16.{tid}.candidate_sequence_inventory.inventory_receipt_sha256",
        )
        map_ref_model_sha = validate_sha256(
            map_contract.get("reference_parent_model_sha256"),
            field_name=f"t16.{tid}.symmetric_mapping_and_headline_contract.reference_parent_model_sha256",
        )
        map_cand_model_sha = validate_sha256(
            map_contract.get("candidate_parent_model_sha256"),
            field_name=f"t16.{tid}.symmetric_mapping_and_headline_contract.candidate_parent_model_sha256",
        )
        map_ref_inv_sha = validate_sha256(
            map_contract.get("reference_sequence_inventory_sha256"),
            field_name=f"t16.{tid}.symmetric_mapping_and_headline_contract.reference_sequence_inventory_sha256",
        )
        map_cand_inv_sha = validate_sha256(
            map_contract.get("candidate_sequence_inventory_sha256"),
            field_name=f"t16.{tid}.symmetric_mapping_and_headline_contract.candidate_sequence_inventory_sha256",
        )
        map_receipt_sha = validate_sha256(
            map_contract.get("mapping_contract_receipt_sha256"),
            field_name=f"t16.{tid}.symmetric_mapping_and_headline_contract.mapping_contract_receipt_sha256",
        )
        bsa_cand_inv_sha = validate_sha256(
            bsa_contract.get("candidate_sequence_inventory_sha256"),
            field_name=f"t16.{tid}.bsa_pisa_population_and_arithmetic_contract.candidate_sequence_inventory_sha256",
        )
        bsa_receipt_sha = validate_sha256(
            bsa_contract.get("bsa_pisa_contract_receipt_sha256"),
            field_name=f"t16.{tid}.bsa_pisa_population_and_arithmetic_contract.bsa_pisa_contract_receipt_sha256",
        )
        bsa_biotite_pop = bsa_contract.get("biotite_population")
        bsa_pisa_pop = bsa_contract.get("pisa_population")
        if not isinstance(bsa_biotite_pop, Mapping) or not isinstance(
            bsa_pisa_pop, Mapping
        ):
            raise ValueError(
                f"t16.{tid}.bsa_pisa_population_and_arithmetic_contract populations must be mappings."
            )
        bsa_biotite_model_sha = validate_sha256(
            bsa_biotite_pop.get("input_model_sha256"),
            field_name=f"t16.{tid}.bsa_pisa_population_and_arithmetic_contract.biotite_population.input_model_sha256",
        )
        bsa_pisa_model_sha = validate_sha256(
            bsa_pisa_pop.get("input_model_sha256"),
            field_name=f"t16.{tid}.bsa_pisa_population_and_arithmetic_contract.pisa_population.input_model_sha256",
        )
        unified_ref_inv_sha = validate_sha256(
            unified.get("reference_sequence_inventory_sha256"),
            field_name=f"t16.{tid}.unified_contract.reference_sequence_inventory_sha256",
        )
        unified_cand_inv_sha = validate_sha256(
            unified.get("candidate_sequence_inventory_sha256"),
            field_name=f"t16.{tid}.unified_contract.candidate_sequence_inventory_sha256",
        )
        unified_map_sha = validate_sha256(
            unified.get("symmetric_mapping_and_headline_contract_sha256"),
            field_name=f"t16.{tid}.unified_contract.symmetric_mapping_and_headline_contract_sha256",
        )
        unified_bsa_sha = validate_sha256(
            unified.get("bsa_pisa_population_and_arithmetic_contract_sha256"),
            field_name=f"t16.{tid}.unified_contract.bsa_pisa_population_and_arithmetic_contract_sha256",
        )

        verified_headline_src = (
            verify_t16_independent_headline_selection_source_record(
                headline_src
            )
        )
        hl_src_receipt_sha = validate_sha256(
            verified_headline_src.get("headline_source_receipt_sha256"),
            field_name=f"t16.{tid}.independent_headline_source_record.headline_source_receipt_sha256",
        )
        hl_sel = map_contract.get("headline_selection")
        map_hl_src_rec = map_contract.get("independent_headline_source_record")
        if not isinstance(hl_sel, Mapping) or not isinstance(
            map_hl_src_rec, Mapping
        ):
            raise ValueError(
                f"t16.{tid}.symmetric_mapping_and_headline_contract is missing headline_selection or independent_headline_source_record."
            )
        hl_sel_src_sha = validate_sha256(
            hl_sel.get("independent_headline_source_sha256"),
            field_name=f"t16.{tid}.symmetric_mapping_and_headline_contract.headline_selection.independent_headline_source_sha256",
        )
        if (
            not _strict_value_and_type_equal(
                verified_headline_src, headline_src
            )
            or canonical_json_bytes(verified_headline_src)
            != canonical_json_bytes(headline_src)
            or verified_headline_src.get("target_id") != tid
            or not _strict_value_and_type_equal(headline_src, map_hl_src_rec)
            or canonical_json_bytes(headline_src)
            != canonical_json_bytes(map_hl_src_rec)
            or hl_sel_src_sha != hl_src_receipt_sha
        ):
            raise ValueError(
                f"t16.{tid} independent_headline_source_record failed verification or join checks."
            )
        if (
            unified.get("target_id") != tid
            or map_contract.get("target_id") != tid
            or bsa_contract.get("target_id") != tid
            or ver_rec.get("target_id") != tid
            or ref_inv_model_sha != ref_sha
            or cand_inv_model_sha != cand_sha
            or map_ref_model_sha != ref_sha
            or map_cand_model_sha != cand_sha
            or bsa_biotite_model_sha != cand_sha
            or bsa_pisa_model_sha != cand_sha
            or map_ref_inv_sha != ref_inv_receipt_sha
            or map_cand_inv_sha != cand_inv_receipt_sha
            or bsa_cand_inv_sha != cand_inv_receipt_sha
            or unified_ref_inv_sha != ref_inv_receipt_sha
            or unified_cand_inv_sha != cand_inv_receipt_sha
            or unified_map_sha != map_receipt_sha
            or unified_bsa_sha != bsa_receipt_sha
            or not _strict_value_and_type_equal(
                ref_inv, unified.get("reference_sequence_inventory")
            )
            or canonical_json_bytes(ref_inv)
            != canonical_json_bytes(
                unified.get("reference_sequence_inventory")
            )
            or not _strict_value_and_type_equal(
                cand_inv, unified.get("candidate_sequence_inventory")
            )
            or canonical_json_bytes(cand_inv)
            != canonical_json_bytes(
                unified.get("candidate_sequence_inventory")
            )
            or not _strict_value_and_type_equal(
                map_contract,
                unified.get("symmetric_mapping_and_headline_contract"),
            )
            or canonical_json_bytes(map_contract)
            != canonical_json_bytes(
                unified.get("symmetric_mapping_and_headline_contract")
            )
            or not _strict_value_and_type_equal(
                bsa_contract,
                unified.get("bsa_pisa_population_and_arithmetic_contract"),
            )
            or canonical_json_bytes(bsa_contract)
            != canonical_json_bytes(
                unified.get("bsa_pisa_population_and_arithmetic_contract")
            )
        ):
            raise ValueError(
                f"t16.{tid} outer/embedded component, inventory receipt digest, or model SHA-256 join mismatch."
            )
        if (
            tid == HOMODIMER_T16_EXAMPLE_TARGET_ID
            and map_contract.get("expected_canonical_mappings")
            != ["AB:AB", "AB:BA"]
        ):
            raise ValueError(
                "T002_HOMODIMER must require both AB:AB and AB:BA canonical mappings."
            )
        if (
            "stage2_readout_contract" not in unified
            or unified.get("stage2_readout_contract") is not None
            or "stage2_readout_contract_sha256" not in unified
            or unified.get("stage2_readout_contract_sha256") is not None
            or "stage2_readout_contract_bound" not in ver_rec
            or validate_strict_bool(
                ver_rec.get("stage2_readout_contract_bound"),
                field_name=f"t16.{tid}.verification_receipt.stage2_readout_contract_bound",
            )
            is not False
            or "stage2_readout_contract_sha256" not in ver_rec
            or ver_rec.get("stage2_readout_contract_sha256") is not None
        ):
            raise ValueError(
                f"t16.{tid} must keep stage2_readout_contract unbound (None) and stage2_readout_contract_bound=False."
            )
        replayed_t16_ver = verify_t16_interface_and_assembly_evaluator_contract(
            unified,
            reference_model_bytes=ref_bytes,
            candidate_model_bytes=cand_bytes,
            stage2_readout_contract=None,
            require_byte_verified_completeness=True,
            require_matched_bsa_pisa_population=True,
            require_complete_mapping_coverage=True,
        )
        if (
            not _strict_value_and_type_equal(replayed_t16_ver, ver_rec)
            or canonical_json_bytes(replayed_t16_ver)
            != canonical_json_bytes(ver_rec)
            or replayed_t16_ver.get("contract_receipt_sha256")
            != unified.get("contract_receipt_sha256")
        ):
            raise ValueError(
                f"On-disk T16 evaluator contract for {tid!r} failed replay verification."
            )

    expected_eval_summary_fields = {
        "reciprocal_target_ids": expected_reciprocal_tids,
        "reciprocal_contract_sha256_by_target": {
            tid: reciprocal_carrier_by_tid[tid]["contract_receipt"][
                "contract_receipt_sha256"
            ]
            for tid in expected_reciprocal_tids
        },
        "heavy_atom_target_ids": expected_heavy_tids,
        "heavy_atom_reference_projection_sha256_by_target": {
            tid: heavy_carrier_by_tid[tid]["reference_projection"][
                "projection_receipt_sha256"
            ]
            for tid in expected_heavy_tids
        },
        "t05_covalent_target_ids": expected_t05_tids,
        "t05_covalent_contract_sha256_by_target": {
            tid: t05_carrier_by_tid[tid]["contract_receipt"][
                "contract_receipt_sha256"
            ]
            for tid in expected_t05_tids
        },
        "t16_target_ids": expected_t16_tids,
        "t16_unified_contract_sha256_by_target": {
            tid: t16_carrier_by_tid[tid]["unified_contract"][
                "contract_receipt_sha256"
            ]
            for tid in expected_t16_tids
        },
    }
    for s_key, expected_val in expected_eval_summary_fields.items():
        if eval_summary_doc.get(s_key) != expected_val:
            raise ValueError(
                f"evaluators_summary_receipt.json.{s_key} mismatch against replayed evaluator contracts."
            )

    return index_doc


def verify_stage3_bundle(
    bundle_dir: Path | str, *, repo_root: Path = REPO_ROOT
) -> dict[str, Any]:
    """Verify an existing Stage 3 bundle directory against deterministic payloads, source pins, and public/private boundaries."""
    raw_repo_root = _validate_repo_root(repo_root)
    bdir = Path(bundle_dir)
    if bdir.is_symlink():
        raise ValueError(
            f"Stage 3 bundle path must be a regular non-symlink directory: {bdir}"
        )
    if not bdir.exists():
        raise ValueError(f"Stage 3 bundle directory does not exist: {bdir}")
    if not bdir.is_dir():
        raise ValueError(
            f"Stage 3 bundle path must be a regular non-symlink directory: {bdir}"
        )
    for anc in bdir.parents:
        if anc.is_symlink() and str(anc) not in {"/tmp", "/var", "/etc"}:
            raise ValueError(
                f"Stage 3 bundle path traverses symlinked parent directory: {anc}"
            )

    expected_payloads = build_stage3_bundle_payloads(raw_repo_root)
    expected_file_relpaths = set(expected_payloads.keys())
    expected_dir_relpaths = _compute_expected_dir_relpaths(
        expected_file_relpaths
    )

    actual_dirs, actual_files = _walk_existing_bundle_tree_strict(bdir)

    extra_dirs = sorted(actual_dirs - expected_dir_relpaths)
    if extra_dirs:
        raise ValueError(
            f"Stage 3 bundle directory {bdir} contains unexpected extra directories: {extra_dirs}"
        )

    missing_files = sorted(expected_file_relpaths - actual_files)
    if missing_files:
        raise ValueError(
            f"Stage 3 bundle directory {bdir} is missing required files: {missing_files}"
        )

    extra_files = sorted(actual_files - expected_file_relpaths)
    if extra_files:
        raise ValueError(
            f"Stage 3 bundle directory {bdir} contains unexpected extra files: {extra_files}"
        )

    manifest_path = bdir / BUNDLE_MANIFEST_FILENAME
    manifest_raw = _read_regular_file_bytes(
        manifest_path, label=BUNDLE_MANIFEST_FILENAME
    )
    manifest_doc = parse_strict_json_bytes(
        manifest_raw, field_name=BUNDLE_MANIFEST_FILENAME
    )
    assert_no_forged_status_claims(
        manifest_doc, context=BUNDLE_MANIFEST_FILENAME
    )

    if manifest_doc.get("schema_id") != STAGE3_BUNDLE_MANIFEST_SCHEMA_ID:
        raise ValueError(
            f"Invalid schema_id in {manifest_path}: {manifest_doc.get('schema_id')!r}"
        )
    if manifest_doc.get("registration_status") != REGISTRATION_STATUS:
        raise ValueError(
            f"Invalid registration_status in {manifest_path}: {manifest_doc.get('registration_status')!r}"
        )
    if (
        "selected_identifier" not in manifest_doc
        or manifest_doc.get("selected_identifier") is not None
    ):
        raise ValueError(
            f"{manifest_path} must keep selected_identifier=None, got {manifest_doc.get('selected_identifier')!r}."
        )
    for flag_key in (
        "development_frozen",
        "held_out_enrolled",
        "frozen_result_free",
        "execution_authorized",
        "outcomes_included",
        "pass_criterion_bindings_modified",
        "runtime_ordering_materialized",
    ):
        if (
            validate_strict_bool(
                manifest_doc.get(flag_key),
                field_name=f"{BUNDLE_MANIFEST_FILENAME}.{flag_key}",
            )
            is not False
        ):
            raise ValueError(
                f"{manifest_path} must keep {flag_key}=False, got {manifest_doc.get(flag_key)!r}."
            )

    manifest_without_self = {
        k: v for k, v in manifest_doc.items() if k != "manifest_sha256"
    }
    computed_manifest_sha = canonical_json_sha256(manifest_without_self)
    if manifest_doc.get("manifest_sha256") != computed_manifest_sha:
        raise ValueError(
            f"{manifest_path} manifest_sha256 mismatch: recorded "
            f"{manifest_doc.get('manifest_sha256')!r} != computed {computed_manifest_sha!r}."
        )

    expected_manifest_doc = parse_strict_json_bytes(
        expected_payloads[BUNDLE_MANIFEST_FILENAME],
        field_name="expected_bundle_manifest",
    )
    if manifest_doc.get("source_pins") != expected_manifest_doc["source_pins"]:
        raise ValueError(
            f"{manifest_path} source_pins are stale or do not match current repository sources."
        )

    recorded_artifacts = manifest_doc.get("artifacts")
    if not isinstance(recorded_artifacts, list):
        raise ValueError(f"{manifest_path} artifacts field must be a list.")
    recorded_by_path: dict[str, Mapping[str, Any]] = {}
    for item in recorded_artifacts:
        if not isinstance(item, Mapping) or not isinstance(
            item.get("relative_path"), str
        ):
            raise ValueError(
                f"Malformed artifact entry in {manifest_path}: {item!r}"
            )
        rel = item["relative_path"]
        if rel in recorded_by_path:
            raise ValueError(
                f"Duplicate artifact relative_path in {manifest_path}: {rel!r}"
            )
        recorded_by_path[rel] = item

    expected_sibling_names = expected_file_relpaths - {BUNDLE_MANIFEST_FILENAME}
    if set(recorded_by_path.keys()) != expected_sibling_names:
        raise ValueError(
            f"{manifest_path} artifact inventory mismatch: expected {sorted(expected_sibling_names)}, "
            f"got {sorted(recorded_by_path.keys())}."
        )

    for relpath, expected_bytes in sorted(expected_payloads.items()):
        actual_bytes = _read_regular_file_bytes(
            bdir / relpath, label=f"bundle file {relpath}"
        )
        actual_sha = sha256_bytes(actual_bytes, field_name=relpath)
        expected_sha = sha256_bytes(expected_bytes, field_name=relpath)
        if relpath != BUNDLE_MANIFEST_FILENAME:
            rec = recorded_by_path[relpath]
            if (
                rec.get("sha256") != actual_sha
                or rec.get("size_bytes") != len(actual_bytes)
            ):
                raise ValueError(
                    f"Artifact {relpath} on-disk SHA-256/size ({actual_sha}, {len(actual_bytes)}) "
                    f"disagrees with bundle_manifest.json ({rec.get('sha256')!r}, {rec.get('size_bytes')!r})."
                )
        if actual_bytes != expected_bytes:
            raise ValueError(
                f"Stage 3 bundle file {relpath} bytes are stale or modified "
                f"(expected SHA-256 {expected_sha}, got {actual_sha})."
            )

    on_disk_dev_excl = load_development_exclusions(
        _read_regular_file_bytes(
            bdir / "private/intake/dev_exclusions.json",
            label="bundle file private/intake/dev_exclusions.json",
        )
    )
    on_disk_bounded_inv_bytes = _read_regular_file_bytes(
        bdir / "private/dedup/bounded_example_dedup_inventory_source.json",
        label="bundle file private/dedup/bounded_example_dedup_inventory_source.json",
    )
    on_disk_bounded_inv_sha = sha256_bytes(
        on_disk_bounded_inv_bytes,
        field_name="private/dedup/bounded_example_dedup_inventory_source.json",
    )
    on_disk_bounded_inv_rec = parse_strict_json_bytes(
        _read_regular_file_bytes(
            bdir / "private/dedup/bounded_example_dedup_inventory_receipt.json",
            label="bundle file private/dedup/bounded_example_dedup_inventory_receipt.json",
        ),
        field_name="private/dedup/bounded_example_dedup_inventory_receipt.json",
    )
    on_disk_bounded_plan_rec = parse_strict_json_bytes(
        _read_regular_file_bytes(
            bdir / "private/dedup/bounded_example_dedup_pair_plan_receipt.json",
            label="bundle file private/dedup/bounded_example_dedup_pair_plan_receipt.json",
        ),
        field_name="private/dedup/bounded_example_dedup_pair_plan_receipt.json",
    )
    decoded_mmseqs2_bundle = decode_packaged_mmseqs2_evidence_bundle(
        _read_regular_file_bytes(
            bdir / "private/dedup/bounded_example_mmseqs2_evidence_bundle.json",
            label="bundle file private/dedup/bounded_example_mmseqs2_evidence_bundle.json",
        )
    )
    decoded_usalign_evidences = decode_packaged_usalign_comparison_evidences(
        _read_regular_file_bytes(
            bdir / "private/dedup/bounded_example_usalign_evidences.json",
            label="bundle file private/dedup/bounded_example_usalign_evidences.json",
        )
    )
    on_disk_lineage_rec = parse_strict_json_bytes(
        _read_regular_file_bytes(
            bdir / "private/dedup/bounded_example_lineage_receipt.json",
            label="bundle file private/dedup/bounded_example_lineage_receipt.json",
        ),
        field_name="private/dedup/bounded_example_lineage_receipt.json",
    )
    replayed_mmseqs2_rec = evaluate_mmseqs2_sequence_screen(
        decoded_mmseqs2_bundle,
        plan_receipt=on_disk_bounded_plan_rec,
        inventory_source=on_disk_bounded_inv_bytes,
        expected_inventory_sha256=on_disk_bounded_inv_sha,
        dev_exclusions=on_disk_dev_excl,
    )
    replayed_usalign_recs = [
        evaluate_usalign_structural_comparison(
            ev,
            plan_receipt=on_disk_bounded_plan_rec,
            inventory_source=on_disk_bounded_inv_bytes,
            expected_inventory_sha256=on_disk_bounded_inv_sha,
            dev_exclusions=on_disk_dev_excl,
        )
        for ev in decoded_usalign_evidences
    ]
    replayed_lineage_ev = {
        "schema": DEDUP_LINEAGE_EVIDENCE_SCHEMA,
        "synthetic_fixture": True,
        "raw_inventory_sha256": on_disk_bounded_inv_rec["raw_inventory_sha256"],
        "canonical_inventory_sha256": on_disk_bounded_inv_rec[
            "canonical_inventory_sha256"
        ],
        "dedup_inventory_receipt_sha256": on_disk_bounded_inv_rec[
            "dedup_inventory_receipt_sha256"
        ],
        "dedup_pair_plan_receipt_sha256": on_disk_bounded_plan_rec[
            "dedup_pair_plan_receipt_sha256"
        ],
        "inventory_source": parse_strict_json_bytes(
            on_disk_bounded_inv_bytes,
            field_name="private/dedup/bounded_example_dedup_inventory_source.json",
        ),
        "mmseqs2_evidence_bundle": decoded_mmseqs2_bundle,
        "usalign_comparison_evidences": decoded_usalign_evidences,
        "plan_receipt": on_disk_bounded_plan_rec,
        "mmseqs2_screen_receipt": replayed_mmseqs2_rec,
        "usalign_comparison_receipts": replayed_usalign_recs,
    }
    verified_on_disk_lineage = verify_dedup_lineage_receipt(
        on_disk_lineage_rec,
        replayed_lineage_ev,
        inventory_source=on_disk_bounded_inv_bytes,
        mmseqs2_evidence_bundle=decoded_mmseqs2_bundle,
        usalign_comparison_evidences=decoded_usalign_evidences,
        plan_receipt=on_disk_bounded_plan_rec,
        mmseqs2_screen_receipt=replayed_mmseqs2_rec,
        usalign_comparison_receipts=replayed_usalign_recs,
        expected_inventory_sha256=on_disk_bounded_inv_sha,
        dev_exclusions=on_disk_dev_excl,
    )
    if verified_on_disk_lineage != on_disk_lineage_rec:
        raise ValueError(
            "On-disk bounded dedup lineage receipt failed replay verification against decoded byte-carrier evidence."
        )

    _verify_retained_evaluator_inputs(bdir, recorded_by_path)

    return dict(manifest_doc)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate or verify the deterministic result-free Stage 3 PHENIX artifact bundle."
        )
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / DEFAULT_OUTPUT_RELPATH,
        help=(
            "Target directory for generating or checking the Stage 3 bundle "
            f"(default: {DEFAULT_OUTPUT_RELPATH})."
        ),
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root directory containing Stage 3 modules and exclusion sources.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify that --output-dir matches the deterministic Stage 3 bundle without writing.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    if args.check:
        verify_stage3_bundle(args.output_dir, repo_root=args.repo_root)
    else:
        write_stage3_bundle(args.output_dir, repo_root=args.repo_root)
    return 0


__all__ = [
    "APPROVED_NOTE_EXPECTED_SHA256",
    "APPROVED_NOTE_RELPATH",
    "BOUNDED_DEDUP_EXAMPLE_CANDIDATE_TARGET_IDS",
    "BUILDER_RELPATH",
    "BUNDLE_MANIFEST_FILENAME",
    "DEFAULT_OUTPUT_RELPATH",
    "DEVELOPMENT_FROZEN",
    "EXECUTION_AUTHORIZED",
    "FROZEN_RESULT_FREE",
    "HELD_OUT_ENROLLED",
    "HOMODIMER_T16_EXAMPLE_TARGET_ID",
    "HUMAN_ALLOCATION_CONTRACT_ID",
    "HUMAN_SCHEDULE_ID_PREFIX",
    "OUTCOMES_INCLUDED",
    "OVERLAP_TARGET_IDS_48_COHORT",
    "PACKAGED_BOUNDED_USALIGN_EVIDENCES_SCHEMA",
    "PACKAGED_MMSEQS2_EVIDENCE_BUNDLE_SCHEMA",
    "PACKAGED_RAW_BYTES_CARRIER_SCHEMA",
    "PASS_CRITERION_BINDINGS_MODIFIED",
    "REPRESENTATIVE_HEAVY_ATOM_EVALUATOR_TARGET_IDS",
    "REPRESENTATIVE_MATERIALIZED_HUMAN_SESSION_IDS",
    "REPRESENTATIVE_PRIVATE_ARTIFACT_TARGET_IDS",
    "REPRESENTATIVE_RECIPROCAL_EVALUATOR_TARGET_IDS",
    "REPRESENTATIVE_T05_COVALENT_EVALUATOR_TARGET_IDS",
    "RETAINED_EVALUATOR_SOURCES_INDEX_SCHEMA",
    "RETAINED_EVALUATOR_SOURCES_RELPATH",
    "SELECTED_IDENTIFIER",
    "STAGE3_ACTIVE_SITE_ASSEMBLY_SCHEMA",
    "STAGE3_BUNDLE_MANIFEST_SCHEMA_ID",
    "STAGE3_BUNDLE_STATUS",
    "STAGE3_DEDUP_ASSEMBLY_SCHEMA",
    "STAGE3_EVALUATORS_ASSEMBLY_SCHEMA",
    "STAGE3_HOLO_COVERAGE_LEDGER_SCHEMA",
    "STAGE3_HUMAN_AND_CUSTODY_ASSEMBLY_SCHEMA",
    "STAGE3_HUMAN_SESSION_COVERAGE_LEDGER_SCHEMA",
    "STAGE3_INTAKE_ASSEMBLY_SCHEMA",
    "STAGE3_MODULE_SPECS",
    "STAGE3_RSLEEP_ASSEMBLY_SCHEMA",
    "STAGE3_RUNTIME_CUSTODY_UNMATERIALIZED_STATUS_SCHEMA",
    "STAGE3_SOURCE_CONTRACT_ASSEMBLIES_SCHEMA",
    "SYNTHETIC_CUSTODIAN_HMAC_KEY_BYTES",
    "SYNTHETIC_CUSTODIAN_ID",
    "SYNTHETIC_REFINER_IDS",
    "_primary_refiner_for_within_tier_index",
    "_verify_retained_evaluator_inputs",
    "assemble_all_stage3_source_contracts",
    "assemble_stage3_active_site_contracts",
    "assemble_stage3_dedup_contracts",
    "assemble_stage3_evaluator_contracts",
    "assemble_stage3_human_and_custody_contracts",
    "assemble_stage3_intake_and_quota_contracts",
    "assemble_stage3_rsleep_contracts",
    "build_dedup_inventory_source_dict",
    "build_human_target_inputs_from_sources",
    "build_stage3_bundle_payloads",
    "build_synthetic_human_allocation_authority_dict",
    "build_synthetic_human_identity_authority_bytes",
    "build_synthetic_mmseqs2_invocation",
    "build_synthetic_refiner_qualifications",
    "build_synthetic_usalign_chain_evidence",
    "build_synthetic_usalign_domain_evidence",
    "clear_stage3_bundle_caches",
    "decode_packaged_mmseqs2_evidence_bundle",
    "decode_packaged_raw_bytes_carrier",
    "decode_packaged_usalign_comparison_evidences",
    "encode_packaged_mmseqs2_evidence_bundle",
    "encode_packaged_raw_bytes_carrier",
    "encode_packaged_usalign_comparison_evidences",
    "main",
    "materialize_single_target_active_site_bundle",
    "materialize_single_target_t16_bundle",
    "verify_active_site_holo_coverage_ledger",
    "verify_stage3_bundle",
    "verify_stage3_human_and_custody_contracts",
    "verify_stage3_source_contract_assemblies",
    "write_stage3_bundle",
]


if __name__ == "__main__":
    raise SystemExit(main())
