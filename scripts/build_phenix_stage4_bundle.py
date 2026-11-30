#!/usr/bin/env python3
"""Build/replay owned Stage 4 contracts, never real outcomes or a study freeze.

Every public build or verification replays each upstream bundle once, then uses
one byte-verified snapshot. All seven renderers replay their public source,
input and draw contracts. There is no production skip mode or caller-supplied
trusted-payload shortcut. Only the writer mutates its explicitly chosen output.

The four Stage 4 modules and their Stage 2 runtime dependency execute one
captured source generation under standard CPython. Public entry points reject
changed source, module origins and ordinary partial reloads. This is not a
hostile-interpreter sandbox: concurrent declared imports/source mutation during
bootstrap and direct interpreter tampering are
outside this contract. Output directories must be exclusively owned during a
write; hardlink preflight is not an atomic defense against concurrent replacement.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.abc
import importlib.machinery
import importlib.util
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any


def _generation_require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _generation_read(root: Path, relative: str) -> bytes:
    """Read one declared regular source without accepting symlink components."""
    cursor = root
    parts = Path(relative).parts
    for index, part in enumerate(parts):
        cursor = cursor / part
        observed = cursor.lstat()
        expected_kind = stat.S_ISREG if index == len(parts) - 1 else stat.S_ISDIR
        _generation_require(
            expected_kind(observed.st_mode) and not stat.S_ISLNK(observed.st_mode),
            f"Nonregular Stage 4 generation source: {relative}.",
        )
    before = cursor.stat()
    raw = cursor.read_bytes()
    after = cursor.lstat()
    _generation_require(
        (
            before.st_dev, before.st_ino, before.st_mode,
            before.st_size, before.st_mtime_ns,
        )
        == (
            after.st_dev, after.st_ino, after.st_mode,
            after.st_size, after.st_mtime_ns,
        ),
        f"Stage 4 generation source changed during read: {relative}.",
    )
    return raw


# A failed reload poisons the existing module too: old function objects share
# this namespace and must not continue after a partly executed replacement.
if globals().get("_STAGE4_BOOTSTRAP_STARTED", False):
    _STAGE4_BOOTSTRAP_POISONED = True
    raise ValueError("Stage 4 builder reload is not a fresh source generation.")
_STAGE4_BOOTSTRAP_STARTED = True
_STAGE4_BOOTSTRAP_POISONED = True
_STAGE4_BUILDER_NAME = __name__
_STAGE4_BUILDER_MODULE = sys.modules.get(__name__)
_STAGE4_BUILDER_SPEC = __spec__
_STAGE4_BUILDER_PATH = Path(__file__).absolute()
_STAGE4_GENERATION_ROOT = _STAGE4_BUILDER_PATH.resolve().parents[1]
_STAGE4_BUILDER_RELPATH = "scripts/build_phenix_stage4_bundle.py"
_generation_require(
    _STAGE4_BUILDER_PATH == _STAGE4_GENERATION_ROOT / _STAGE4_BUILDER_RELPATH,
    "Stage 4 builder must execute from its canonical source path.",
)
_STAGE4_MODULE_PATHS = {
    "phenix_stage2_runtime": "scripts/phenix_stage2_runtime.py",
    "phenix_stage4_manifest": "scripts/phenix_stage4_manifest.py",
    "phenix_stage4_stats": "scripts/phenix_stage4_stats.py",
    "phenix_stage4_plots": "scripts/phenix_stage4_plots.py",
}
for _module_id in _STAGE4_MODULE_PATHS:
    _generation_require(
        _module_id not in sys.modules and f"scripts.{_module_id}" not in sys.modules,
        f"A preloaded Stage 4 module cannot enter a fresh generation: {_module_id}.",
    )
_STAGE4_CAPTURED_SOURCE = {
    _STAGE4_BUILDER_RELPATH: _generation_read(
        _STAGE4_GENERATION_ROOT, _STAGE4_BUILDER_RELPATH
    ),
    **{
        relative: _generation_read(_STAGE4_GENERATION_ROOT, relative)
        for relative in _STAGE4_MODULE_PATHS.values()
    },
}
_STAGE4_EXECUTING_BUILDER_CODE = sys._getframe().f_code
_STAGE4_EXPECTED_BUILDER_CODE = compile(
    _STAGE4_CAPTURED_SOURCE[_STAGE4_BUILDER_RELPATH],
    _STAGE4_EXECUTING_BUILDER_CODE.co_filename,
    "exec",
    flags=0,
    dont_inherit=True,
    optimize=sys.flags.optimize,
)
_generation_require(
    _STAGE4_EXECUTING_BUILDER_CODE == _STAGE4_EXPECTED_BUILDER_CODE,
    "Stage 4 builder stale bytecode does not match current captured source.",
)


class _Stage4CapturedSourceLoader(importlib.machinery.SourceFileLoader):
    """Execute captured bytes directly, without accepting a cached code object."""

    def __init__(self, fullname: str, path: str, captured_source: bytes) -> None:
        super().__init__(fullname, path)
        self.captured_source = captured_source
        self.compiled_code_object: Any = None

    def get_data(self, path: str | bytes) -> bytes:
        _generation_require(
            Path(os.fsdecode(path)).resolve() == Path(self.path).resolve(),
            f"Stage 4 captured-source loader path mismatch: {self.name}.",
        )
        return self.captured_source

    def get_code(self, fullname: str) -> Any:
        _generation_require(
            fullname == self.name,
            f"Stage 4 captured-source loader name mismatch: {self.name}.",
        )
        self.compiled_code_object = compile(
            self.captured_source, self.path, "exec",
            flags=0, dont_inherit=True, optimize=sys.flags.optimize,
        )
        return self.compiled_code_object


class _Stage4CapturedSourceFinder(importlib.abc.MetaPathFinder):
    def __init__(self) -> None:
        self.loaders: dict[str, _Stage4CapturedSourceLoader] = {}

    def find_spec(
        self, fullname: str, path: Any = None, target: Any = None
    ) -> importlib.machinery.ModuleSpec | None:
        relative = _STAGE4_MODULE_PATHS.get(fullname)
        if relative is None:
            return None
        canonical_path = str(_STAGE4_GENERATION_ROOT / relative)
        loader = _Stage4CapturedSourceLoader(
            fullname, canonical_path, _STAGE4_CAPTURED_SOURCE[relative]
        )
        self.loaders[fullname] = loader
        spec = importlib.util.spec_from_file_location(
            fullname, canonical_path, loader=loader
        )
        _generation_require(spec is not None, f"Missing Stage 4 spec: {fullname}.")
        return spec


_STAGE4_CAPTURED_FINDER = _Stage4CapturedSourceFinder()
sys.meta_path.insert(0, _STAGE4_CAPTURED_FINDER)
try:
    # Stage 3 remains the first product import and owns its cold-import checks.
    # Its transitive runtime import must use our already-captured source bytes.
    import build_phenix_stage3_bundle as stage3

    import build_phenix_stage2_bundle as stage2
    import yaml
    from phenix_stage2_profiles import factorial_cells, sensitivity_cells
    from phenix_stage3_contracts import (
        canonical_json_bytes,
        canonical_json_sha256,
        parse_strict_json_bytes,
        validate_portable_relpath,
        validate_sha256,
        validate_strict_int,
    )
    from phenix_stage3_evaluators import extract_mtz_reciprocal_source_observations

    import phenix_stage4_plots as plots
    import phenix_stage4_stats as stats
    from phenix_stage4_manifest import (
        FREEZE_BLOCKERS,
        STAGE4_MANIFEST_SCHEMA,
        _build_join_receipt,
        _require,
        _result_free,
        _validate_manifest_shape,
        freeze_request_evidence,
    )
finally:
    sys.meta_path[:] = [
        finder for finder in sys.meta_path if finder is not _STAGE4_CAPTURED_FINDER
    ]

_STAGE4_MODULE_BINDINGS: dict[str, dict[str, Any]] = {}
for _module_id, _relative in _STAGE4_MODULE_PATHS.items():
    _module = sys.modules[_module_id]
    _loader = _STAGE4_CAPTURED_FINDER.loaders.get(_module_id)
    _generation_require(
        _loader is not None and _loader.compiled_code_object is not None,
        f"Stage 4 module was not executed from captured source: {_module_id}.",
    )
    _STAGE4_MODULE_BINDINGS[_module_id] = {
        "module": _module,
        "spec": _module.__spec__,
        "loader": _loader,
        "origin": str(_STAGE4_GENERATION_ROOT / _relative),
    }
_STAGE4_BOOTSTRAP_POISONED = False


def _verify_stage4_generation(repo_root: Path | str) -> Path:
    """Reject source drift and normal reloads; this is not interpreter isolation."""
    _generation_require(
        not _STAGE4_BOOTSTRAP_POISONED,
        "Stage 4 builder source generation was interrupted or reloaded.",
    )
    root = _regular_root(repo_root)
    _generation_require(
        root == _STAGE4_GENERATION_ROOT,
        "Stage 4 source generation belongs to a different repository root.",
    )
    _generation_require(
        sys.modules.get(_STAGE4_BUILDER_NAME) is _STAGE4_BUILDER_MODULE
        and _STAGE4_BUILDER_MODULE is not None
        and _STAGE4_BUILDER_MODULE.__spec__ is _STAGE4_BUILDER_SPEC
        and Path(_STAGE4_BUILDER_MODULE.__file__).absolute() == _STAGE4_BUILDER_PATH,
        "Stage 4 builder module identity or origin changed.",
    )
    if _STAGE4_BUILDER_SPEC is not None:
        _generation_require(
            _STAGE4_BUILDER_SPEC.origin == str(_STAGE4_BUILDER_PATH),
            "Stage 4 builder spec origin changed.",
        )
    for module_id, binding in _STAGE4_MODULE_BINDINGS.items():
        module = sys.modules.get(module_id)
        _generation_require(
            module is binding["module"]
            and module.__spec__ is binding["spec"]
            and module.__loader__ is binding["loader"]
            and module.__spec__.loader is binding["loader"]
            and module.__spec__.origin == binding["origin"]
            and module.__file__ == binding["origin"]
            and f"scripts.{module_id}" not in sys.modules,
            f"Stage 4 module generation or origin changed: {module_id}.",
        )
    for relative, captured in _STAGE4_CAPTURED_SOURCE.items():
        _generation_require(
            _generation_read(root, relative) == captured,
            f"Stage 4 source changed after import: {relative}.",
        )
    return root


def _stage4_generation_receipt() -> dict[str, Any]:
    return {
        "schema": "phenix_stage4_captured_source_generation_v1",
        "execution_binding": (
            "builder_top_level_code_equality_and_captured_source_dependency_loaders"
        ),
        "scope": "standard_cpython_no_concurrent_bootstrap_or_interpreter_tampering",
        "modules": {
            relative: {
                "relpath": relative,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "size_bytes": len(raw),
            }
            for relative, raw in sorted(_STAGE4_CAPTURED_SOURCE.items())
        },
    }


REPO_ROOT = Path(__file__).resolve().parents[1]
STAGE2_RELPATH = "ref/research/data/phenix_stage2_2026-11-16"
STAGE3_RELPATH = "ref/research/data/phenix_stage3_2026-11-17"
DEFAULT_BUNDLE_RELPATH = "ref/research/data/phenix_stage4_2026-11-28"
_SOURCE_RECORD_PATHS = {
    "cohort": "private/intake/cohort_quota_receipt.json",
    "pool": "private/source_pool/source_pool_summary.json",
    "schedules": "private/human/comparative_schedules_by_target.json",
    "humans": "private/human/private_human_allocation_and_schedule_contract.json",
    "u11": "private/active_site/u11_materialized_contracts_by_target.json",
    "reciprocal": "private/evaluators/reciprocal_evaluator_contracts_by_target.json",
    "plans": "private/rsleep/rsleep_partition_plans_by_target.json",
    "transforms": "private/rsleep/rsleep_transformation_manifests_by_target.json",
}
_ADDITIONAL_SOURCE_PATHS = (
    "ref/research/phenix_step1_user_selections_2026-11-15.md",
    "ref/research/phenix_evaluation_protocol_design_2026-11-09.md",
    "ref/research/phenix_resolution_profile_decisions_2026-11-09.md",
    "ref/research/phenix_stage2_profiles_guards_2026-11-16.md",
    "ref/research/phenix_stage3_contracts_readiness_2026-11-17.md",
    "ref/structural_criteria.yaml",
    "ref/catalog.yaml",
    "scripts/phenix_stage4_stats.py",
    "scripts/phenix_stage4_plots.py",
    "scripts/phenix_stage4_manifest.py",
    "scripts/build_phenix_stage4_bundle.py",
)
_MANIFEST_NAME = "bundle_manifest.json"


def _json_bytes(record: dict[str, Any]) -> bytes:
    return canonical_json_bytes(record) + b"\n"


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _check_root_ancestors(root: Path | str, *, allow_missing: bool) -> Path:
    candidate = Path(root).absolute()
    _require(all(part not in (".", "..") for part in candidate.parts),
             "A root cannot contain dot traversal components.")
    cursor = Path(candidate.anchor)
    for part in candidate.parts[1:]:
        cursor = cursor / part
        if not os.path.lexists(cursor):
            _require(allow_missing, "A required root ancestor is missing.")
            continue
        mode = cursor.lstat().st_mode
        _require(stat.S_ISDIR(mode) and not stat.S_ISLNK(mode),
                 "A root and every ancestor must be real directories, not symlinks.")
    return candidate


def _regular_root(root: Path | str) -> Path:
    candidate = _check_root_ancestors(root, allow_missing=False)
    _require(candidate.is_dir(), "A bundle/repository root must be a directory.")
    return candidate


def _checked_path(root: Path, relative_path: str, *, allow_missing: bool = False) -> Path:
    checked = validate_portable_relpath(relative_path, field_name="artifact path")
    cursor = root
    parts = Path(checked).parts
    for index, part in enumerate(parts):
        cursor = cursor / part
        if not os.path.lexists(cursor):
            _require(allow_missing, f"Missing required source/artifact: {checked}.")
            continue
        mode = cursor.lstat().st_mode
        _require(not stat.S_ISLNK(mode), f"Symlink path component: {checked}.")
        if index < len(parts) - 1:
            _require(stat.S_ISDIR(mode), f"Non-directory path component: {checked}.")
        else:
            _require(stat.S_ISREG(mode), f"Nonregular source/artifact: {checked}.")
    return cursor


def _read_regular(root: Path, relative_path: str) -> bytes:
    path = _checked_path(root, relative_path)
    before = path.stat()
    raw = path.read_bytes()
    after = _checked_path(root, relative_path).stat()
    def identity(value: os.stat_result) -> tuple[int, ...]:
        return (value.st_dev, value.st_ino, value.st_mode, value.st_size, value.st_mtime_ns)
    _require(identity(before) == identity(after), f"Source changed during read: {relative_path}.")
    return raw


def _capture_sources(repo_root: Path) -> dict[str, Any]:
    """Invoke each public upstream verifier once, then capture immutable bytes."""
    manifests = {
        "stage2": stage2.verify_stage2_bundle(repo_root / STAGE2_RELPATH, repo_root=repo_root),
        "stage3": stage3.verify_stage3_bundle(repo_root / STAGE3_RELPATH, repo_root=repo_root),
    }
    raw_by_path: dict[str, bytes] = {}
    pins: dict[str, dict[str, Any]] = {}

    def capture(path: str, expected: dict[str, Any] | None = None) -> bytes:
        raw = _read_regular(repo_root, path)
        descriptor = {"relpath": path, "sha256": _sha(raw), "size_bytes": len(raw)}
        if expected is not None:
            _require(
                descriptor["sha256"] == expected["sha256"]
                and descriptor["size_bytes"] == expected["size_bytes"],
                f"Source differs from its verified descriptor: {path}.",
            )
        if path in raw_by_path:
            _require(raw_by_path[path] == raw, f"Source drift while capturing: {path}.")
        raw_by_path[path] = raw
        pins[path] = descriptor
        return raw

    def nested_pins(value: Any) -> None:
        if type(value) is dict:
            if "relative_path" in value and "sha256" in value:
                path = validate_portable_relpath(value["relative_path"], field_name="source pin")
                validate_sha256(value["sha256"], field_name="source pin sha256")
                validate_strict_int(value.get("size_bytes"), field_name="source pin size", min_value=1)
                capture(path, value)
            for child in value.values():
                nested_pins(child)
        elif type(value) is list:
            for child in value:
                nested_pins(child)

    upstream_file_pins: dict[str, Any] = {}
    for stage_name, base in (("stage2", STAGE2_RELPATH), ("stage3", STAGE3_RELPATH)):
        manifest = manifests[stage_name]
        root_path = base + "/" + _MANIFEST_NAME
        raw_manifest = capture(root_path)
        parsed = parse_strict_json_bytes(raw_manifest, field_name=root_path)
        _require(parsed == manifest, f"{stage_name} manifest changed after public verification.")
        upstream_file_pins[stage_name] = {
            **pins[root_path],
            "internal_manifest_sha256": manifest["manifest_sha256"],
            "source_pins": copy.deepcopy(manifest["source_pins"]),
        }
        seen: set[str] = set()
        for descriptor in manifest["artifacts"]:
            relative = validate_portable_relpath(
                descriptor["relative_path"], field_name="upstream artifact relative_path",
            )
            _require(relative not in seen, "Duplicate upstream artifact path.")
            seen.add(relative)
            full_path = base + "/" + relative
            _require(descriptor["bundle_relpath"] == full_path,
                     "Upstream relative_path and bundle_relpath disagree.")
            capture(full_path, descriptor)
        nested_pins(manifest["source_pins"])
    for path in _ADDITIONAL_SOURCE_PATHS:
        capture(path)
    criteria = yaml.safe_load(raw_by_path["ref/structural_criteria.yaml"])
    _require(
        type(criteria) is dict and type(criteria.get("pass_criterion_bindings")) is list
        and not criteria["pass_criterion_bindings"],
        "Criterion bindings must remain empty.",
    )
    records: dict[str, dict[str, Any]] = {}
    descriptors: dict[str, dict[str, Any]] = {}
    for key, relative in _SOURCE_RECORD_PATHS.items():
        path = STAGE3_RELPATH + "/" + relative
        raw = raw_by_path[path]
        record = parse_strict_json_bytes(raw, field_name=path)
        records[key] = record
        descriptors[key] = {
            **pins[path], "canonical_json_sha256": canonical_json_sha256(record),
        }
    development_exclusions = parse_strict_json_bytes(
        raw_by_path[STAGE2_RELPATH + "/dev_exclusions.json"],
        field_name="Stage 2 development exclusions",
    )
    development_digest = validate_sha256(
        development_exclusions["manifest_sha256"], field_name="development exclusions internal digest",
    )
    _require(
        records["cohort"]["dev_exclusions_manifest_sha256"] == development_digest
        == records["pool"]["dev_exclusions_manifest_sha256"]
        == manifests["stage3"]["source_pins"]["stage2_dev_exclusions_manifest"]["manifest_sha256"],
        "Stage 2/3 development-exclusion internal digest join failed.",
    )
    boundary_schedules = []
    for descriptor in manifests["stage2"]["artifacts"]:
        if descriptor.get("artifact_kind") == "factorial_schedule_json":
            boundary_schedules.append({
                "descriptor": copy.deepcopy(descriptor),
                "schedule": parse_strict_json_bytes(
                    raw_by_path[descriptor["bundle_relpath"]],
                    field_name=descriptor["bundle_relpath"],
                ),
            })
    _require(
        sorted((row["schedule"]["d_min"], row["schedule"]["cell_count"])
               for row in boundary_schedules)
        == [(0.89, 16), (0.9, 16), (1.1, 16), (1.5, 16), (2.8, 8)],
        "The five retained Stage 2 boundary schedules must remain distinct.",
    )
    return {
        "raw_by_path": raw_by_path, "file_pins": pins, "records": records,
        "record_descriptors": descriptors, "upstream_file_pins": upstream_file_pins,
        "boundary_schedules": boundary_schedules,
        "development_exclusion_manifest": development_exclusions,
    }


def _recheck_snapshot(repo_root: Path, snapshot: dict[str, Any]) -> None:
    for relative_path, expected in snapshot["raw_by_path"].items():
        _require(
            _read_regular(repo_root, relative_path) == expected,
            f"Pinned source changed during Stage 4 replay: {relative_path}.",
        )


def _main_panel(join: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    cells, observations, observation_sources = [], [], []
    for row in join["schedule_lineage"]:
        entry, session = row["source_entry"], row["human_session"]
        source_arm = entry["arm_id"]
        if source_arm == "3a_derivative":
            arm_id, source_role = stats.adapt_comparative_arm3a_source_role(source_arm)
        else:
            arm_id, source_role = source_arm, "common_analysis_derivative"
        cell = {
            "target_id": row["target_id"], "tier_id": row["tier_id"],
            "d_min": row["d_min"], "arm_id": arm_id,
            "evaluator_id": "phenix_model_vs_data_wk1995",
            "study_track_id": entry["track_id"], "workflow_track_id": "comparative_6arm",
            "cell_id": None, "session_id": entry["session_id"],
            "refiner_id": None if session is None else session["refiner_id"],
            "source_role": source_role, "scheduled_disposition": entry["scheduled_disposition"],
        }
        pending = source_arm == "2"
        owned = {
            "schema": "phenix_stage4_owned_mathematical_observation_v1",
            "synthetic": True, "source_trajectory_id": entry["trajectory_id"],
            "scheduled_cell": copy.deepcopy(cell),
            "status_code": None if pending else stats.COMPLETED_STATUS_CODE,
            "delta_r_free": None if pending else 0.0,
            "native_execution_performed": False,
            "actual_trial_outcome": False,
        }
        cells.append(cell)
        observations.append({
            **cell, "status_code": owned["status_code"],
            "delta_r_free": owned["delta_r_free"],
            "observation_sha256": canonical_json_sha256(owned),
        })
        observation_sources.append(owned)
    schedule = {
        "schema": stats.STAGE4_SCHEDULE_SCHEMA,
        "schedule_id": "stage4_retained_clean_null_owned_zero_fixture",
        "synthetic": True, "synthetic_origin": stats.OWNED_SYNTHETIC_ORIGIN,
        "source_pins": {
            key: descriptor["sha256"]
            for key, descriptor in join["source_descriptors"].items()
        },
        "targets": copy.deepcopy(join["target_inventory"]), "scheduled_cells": cells,
    }
    panel = stats.validate_scheduled_panel(schedule, observations)
    return panel, {
        "schema": "phenix_stage4_owned_main_panel_sources_v1",
        "schedule": schedule, "observations": observation_sources,
        "meaning": (
            "Zero-valued mathematical terminal fixtures for computational rows only; "
            "the 84 retained human sessions remain pending. No scientific outcomes."
        ),
    }


def _numerical_receipts(panel: dict[str, Any], ledger: dict[str, Any]) -> dict[str, Any]:
    ranks = {
        gate: stats.rank_scheduled_arms(
            panel, analysis_gate=gate,
            tie_group_policy=stats.TIE_GROUP_POLICY_COMPLETE_LINKAGE_MAX_SPAN,
            completion_ledger_receipt=ledger,
        )
        for gate in (
            stats.ANALYSIS_GATE_A_COMPUTATIONAL, stats.ANALYSIS_GATE_B_STAGED_HUMAN,
        )
    }
    gate_a = ranks[stats.ANALYSIS_GATE_A_COMPUTATIONAL]
    gate_b = ranks[stats.ANALYSIS_GATE_B_STAGED_HUMAN]
    family = [
        "gate_a_1a_vs_3b_plus_readyset", "gate_a_1a_vs_3b_refine_only",
        "gate_a_1b_vs_3b_plus_readyset", "gate_a_1b_vs_3b_refine_only",
    ]
    return _result_free({
        "schema": "phenix_stage4_owned_numerical_receipts_v1",
        "synthetic": True, "ranks_by_analysis_gate": ranks,
        "hodges_lehmann": stats.hodges_lehmann_pseudomedian(
            [1, 2, 9], domain=stats.NUMERICAL_SYNTHETIC_PAIRED_DIFFERENCE_DOMAIN,
        ),
        "holm_synthetic_family": stats.holm_bonferroni_adjustment(
            family_id="synthetic_gate_a_primary_family_v1", declared_member_ids=family,
            raw_p_values=dict(zip(family, [0.04, 0.01, 0.03, 0.002], strict=True)),
            alpha=stats.U08_ALPHA_TWO_SIDED,
        ),
        "gate_a_wilcoxon": stats.wilcoxon_signed_rank_full_denominator(
            gate_a, panel=panel, candidate_arm_id="1a", reference_arm_id="3b-refine-only",
            method_convention=stats.WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        ),
        "gate_a_friedman": stats.friedman_full_denominator(
            gate_a, panel=panel, method_convention=stats.FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
        ),
        "gate_b_wilcoxon": stats.wilcoxon_signed_rank_full_denominator(
            gate_b, panel=panel, candidate_arm_id="1a", reference_arm_id="2",
            method_convention=stats.WILCOXON_METHOD_ZSPLIT_EXACT_DP,
        ),
        "gate_b_friedman": stats.friedman_full_denominator(
            gate_b, panel=panel, method_convention=stats.FRIEDMAN_METHOD_TIE_CORRECTED_CHI2,
        ),
        "spline_basis": stats.natural_cubic_spline_basis(
            [0.9],
            spline_convention=stats.NATURAL_CUBIC_SPLINE_CONVENTION_CARDINAL_6KNOT_V1,
        ),
        "live_synthesis_policy_selected": False,
    })


def _factorial_sources(targets: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    factorial, sensitivity = [], []
    selected = {row["target_id"]: row for row in targets}
    for target_id in ("T001", "T013", "T025", "T037"):
        target = selected[target_id]
        common = {
            "target_id": target_id, "tier_id": target["tier_id"],
            "d_min": target["d_min"], "arm_id": "1a",
        }
        observations = []
        for cell in factorial_cells(target["d_min"]):
            factors = copy.deepcopy(cell["factors"])
            a = -1 if factors["ready_set_h"] == "H_off" else 1
            b = -1 if factors["optimize_weights"] == "wt_fixed" else 1
            observations.append({
                "cell_id": cell["cell_id"], "factors": factors,
                "cell_status": plots.FACTORIAL_CELL_STATUS_AVAILABLE,
                "response_value": 0.125 + (2 * a + 3 * b + 5 * a * b) / 1024.0,
                "status_code": stats.COMPLETED_STATUS_CODE, "unavailable_reason": None,
            })
        factorial.append({**common, "cell_observations": observations})
        observations = []
        for index, cell in enumerate(sensitivity_cells(target["d_min"])):
            observations.append({
                "cell_id": cell["cell_id"], "arm_family": cell["arm_family"],
                "comparison_group": cell["comparison_group"],
                "cell_status": plots.FACTORIAL_CELL_STATUS_AVAILABLE,
                "response_value": 0.125 + index / 1024.0,
                "status_code": stats.COMPLETED_STATUS_CODE, "unavailable_reason": None,
            })
        sensitivity.append({**common, "cell_observations": observations})
    return factorial, sensitivity


def _trajectory_sources(targets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    target = next(row for row in targets if row["target_id"] == "T001")
    result = []
    for track in ("clean_null", "perturbation_recovery"):
        for cycle in (0, 1, 4):
            missing = track == "perturbation_recovery" and cycle == 1
            result.append({
                "target_id": target["target_id"], "tier_id": target["tier_id"],
                "arm_id": "1a", "refiner_id": None, "session_id": None,
                "study_track_id": track, "workflow_track_id": "comparative_6arm",
                "cell_id": None, "evaluator_id": "phenix_model_vs_data_wk1995",
                "metric_id": "T03_r-free", "metric_unit": "fraction",
                "checkpoint_cycle": cycle,
                "checkpoint_status": (
                    plots.D5B2_CHECKPOINT_STATUS_UNAVAILABLE if missing
                    else plots.D5B2_CHECKPOINT_STATUS_AVAILABLE
                ),
                "metric_value": None if missing else 0.125 + cycle / 1024.0,
                "unavailable_reason": (
                    "Owned hypothetical recovery checkpoint deliberately unavailable."
                    if missing else None
                ),
            })
    return result


def _site_sources(snapshot: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    entry = snapshot["records"]["u11"]["materialized_by_target_id"]["T001"]
    declaration = plots.extract_d5b4_target_registry_declaration_from_stage3_u11_entry(
        entry, target_id="T001",
    )
    observations = []
    for kind, selector, unavailable in (
        (plots.D5B4_SITE_KIND_LIGAND_RESIDUE,
         declaration["selected_ligand_residue_keys"][0], False),
        (plots.D5B4_SITE_KIND_METAL_ATOM,
         declaration["selected_metal_atom_keys"][0], True),
    ):
        observations.append({
            "target_id": "T001", "tier_id": declaration["tier_id"],
            "arm_id": "1a", "refiner_id": None, "session_id": None,
            "study_track_id": "clean_null", "workflow_track_id": "comparative_6arm",
            "cell_id": None, "model_num": declaration["model_num"],
            "parent_dataset_id": declaration["parent_dataset_id"],
            "registry_contract_sha256": declaration["registry_contract_sha256"],
            "site_kind": kind, "site_selector_key": copy.deepcopy(selector),
            "task_id": "T06", "catalog_metric_id": "T06_residue_rscc",
            "evaluator_id": "owned_synthetic_site_metric",
            "metric_unit": "dimensionless",
            "observation_status": (
                plots.D5B4_SITE_METRIC_STATUS_UNAVAILABLE if unavailable
                else plots.D5B4_SITE_METRIC_STATUS_AVAILABLE
            ),
            "metric_value": None if unavailable else 0.75,
            "unavailable_reason": (
                "Owned renderer fixture has no metal-density observation."
                if unavailable else None
            ),
        })
    return [declaration], observations


def _owned_monomeric_model(parent: bytes) -> bytes:
    """Retain an explicitly owned chain-A renderer scenario, not an assembly claim."""
    lines = parent.decode("ascii").splitlines()
    starts = [index for index, line in enumerate(lines) if line.startswith("MODEL ")]
    ends = [index for index, line in enumerate(lines) if line.startswith("ENDMDL")]
    _require((not starts and not ends) or (
        len(starts) == len(ends) == 1 and starts[0] < ends[0]
        and lines[starts[0]][10:14].strip() == "1"
        and all(starts[0] < index < ends[0] for index, line in enumerate(lines)
                if line.startswith(("ATOM  ", "HETATM")))
    ), "This bounded chain-A recipe requires one implicit model or explicit model 1.")
    atoms = [
        line for line in lines
        if line.startswith(("ATOM  ", "HETATM")) and len(line) > 21 and line[21] == "A"
    ]
    _require(bool(atoms), "Owned monomeric recipe found no chain-A coordinate records.")
    headers = [line for line in lines if line.startswith("CRYST1")]
    _require(len(headers) <= 1, "Ambiguous retained crystallographic header.")
    return ("\n".join(headers + atoms + ["END"]) + "\n").encode("ascii")


def _profile_sources(
    snapshot: dict[str, Any], declarations: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, bytes], dict[str, Any]]:
    target_id = "T001"
    registry = declarations[0]
    parent_model = snapshot["raw_by_path"][
        STAGE3_RELPATH + "/private/targets/T001/starting_model.pdb"
    ]
    parent_mtz = snapshot["raw_by_path"][
        STAGE3_RELPATH + "/private/targets/T001/parent_reflections.mtz"
    ]
    parent_model_sha = _sha(parent_model)
    _require(parent_model_sha == registry["parent_model_sha256"],
             "Retained registry and model bytes disagree.")
    monomeric = _owned_monomeric_model(parent_model)
    monomeric_sha = _sha(monomeric)
    plan = snapshot["records"]["plans"]["plans_by_target_id"][target_id]
    retained = snapshot["records"]["reciprocal"]["reciprocal_by_target_id"][target_id]
    contract = retained["contract_receipt"]
    selectors = contract["input_selectors"]
    parsed = extract_mtz_reciprocal_source_observations(
        parent_mtz, expected_parent_mtz_sha256=plan["parent_mtz_sha256"],
        input_labels=selectors["input_labels"], flag_values=selectors["flag_values"],
        free_value=selectors["free_value"],
    )
    channel = next(
        row for row in contract["channels"]
        if row["channel_id"] == "phenix_model_vs_data_wk1995"
    )
    spec_keys = (
        "channel_id", "tool_family", "oracle_family", "scattering_table",
        "r_probe_angstrom", "r_shrink_angstrom", "terminal_estimator_role",
        "post_rescale_mode", "terminal_fc_is_post_rescaled", "nbins",
        "bin_splitting_rule", "equal_width_shells_claimed",
        "registry_gradeability_role", "estimator_matched_benchmark_status",
    )
    reciprocal_context = {
        **{key: copy.deepcopy(channel[key]) for key in spec_keys},
        "cross_tool_averaging_claimed": False,
        "runtime_output_parser_compatibility_status": "unassessed",
        "native_execution_verified": False,
        "upstream_global_fit_domain_verification_status": "unassessed",
        "upstream_native_execution_proof_status": "declared_only_unverified_not_native_execution_proof",
        "stage3_contract_verification_status": "unassessed_single_channel_source_projection",
        "target_id": target_id, "dataset_id": registry["parent_dataset_id"],
        "model_num": registry["model_num"], "parent_mtz_sha256": plan["parent_mtz_sha256"],
        "input_selectors": copy.deepcopy(selectors),
        "crystallographic_context": copy.deepcopy(contract["crystallographic_context"]),
        "work_partition_role": "retained_work_hkls",
        "pre_withholding_work_hkls": copy.deepcopy(plan["work_hkls"]),
        "work_hkls": copy.deepcopy(plan["retained_work_hkls"]),
        "free_hkls": copy.deepcopy(plan["free_hkls"]),
        "sleep_hkls": copy.deepcopy(plan["sleep_hkls"]),
        "eligible_observations": copy.deepcopy(parsed["eligible_observations"]),
        "fc_provenance": None,
    }
    definitions = (
        ("t03", "T03", "T03_r-free", "phenix_model_vs_data_wk1995", "fraction",
         reciprocal_context, None, plots.P62_ENDPOINT_STATUS_UNAVAILABLE),
        ("t05", "T05", "T05_clashscore", "reduce_probe_as_output", "clashes_per_1000_atoms",
         {"t05_probe_branch": "as_output_coordinates", "cross_pipeline_equivalence_claimed": False},
         None, plots.P62_ENDPOINT_STATUS_UNAVAILABLE),
        ("t06", "T06", "T06_cc_work", "owned_cc_map_fixture", "dimensionless",
         {"map_kind": "2mFo-DFc", "map_computation_status": "not_computed_owned_fixture"},
         0.75, plots.P62_ENDPOINT_STATUS_AVAILABLE),
        ("t10", "T10", "T10_ligand_rscc", "owned_ligand_rscc_fixture", "dimensionless",
         {"site_selector": "A_201_LG1"}, 0.75, plots.P62_ENDPOINT_STATUS_AVAILABLE),
        ("t01", "T01", "T01_ca_rmsd_å", "owned_ca_identity_fixture", "angstrom",
         {"alignment_scope": "aligned_core_ca", "reference_model_sha256": parent_model_sha},
         0.0, plots.P62_ENDPOINT_STATUS_AVAILABLE),
        ("t16", "T16", "T16_interface_dockq_score", "owned_monomeric_fixture", "dimensionless",
         {"oligomeric_applicability": "monomeric_inapplicable"},
         None, plots.P62_ENDPOINT_STATUS_INAPPLICABLE_MONOMERIC_T16),
    )
    endpoints, pairs, owned_artifacts = [], [], []
    for slug, task, metric, evaluator, unit, context, value, status in definitions:
        endpoint_ids = []
        for suffix, role in (("before", plots.P62_ENDPOINT_ROLE_BEFORE),
                             ("after", plots.P62_ENDPOINT_ROLE_AFTER)):
            endpoint_id = "owned_" + slug + "_" + suffix
            endpoint_ids.append(endpoint_id)
            raw = _json_bytes({
                "schema": "phenix_stage4_owned_profile_artifact_v1",
                "endpoint_id": endpoint_id, "metric_id": metric, "metric_value": value,
                "endpoint_status": status, "synthetic": True, "native_execution": False,
            })
            owned_artifacts.append({
                "endpoint_id": endpoint_id, "source_bytes_utf8": raw.decode("utf-8"),
                "sha256": _sha(raw), "size_bytes": len(raw),
            })
            model_sha = monomeric_sha if task == "T16" else parent_model_sha
            readout = {**copy.deepcopy(context), "input_coordinate_sha256": model_sha}
            if task == "T03":
                readout["artifact_binding"] = {
                    "declared_producer_command_or_role": "phenix.model_vs_data_wk1995_declared_source",
                    "raw_source_bytes_verified": False, "raw_source_sha256": _sha(raw),
                }
            endpoints.append({
                "endpoint_id": endpoint_id, "target_id": target_id,
                "tier_id": registry["tier_id"], "arm_id": "1a",
                "refiner_id": None, "session_id": None,
                "study_track_id": "clean_null", "workflow_track_id": "comparative_6arm",
                "cell_id": None, "model_num": registry["model_num"],
                "dataset_id": (
                    "owned_t16_monomeric_renderer_scenario" if task == "T16"
                    else registry["parent_dataset_id"]
                ),
                "model_sha256": model_sha, "endpoint_role": role,
                "endpoint_status": status, "task_id": task,
                "catalog_metric_id": metric, "evaluator_id": evaluator,
                "metric_unit": unit, "metric_value": value, "readout_context": readout,
                "unavailable_or_inapplicable_reason": (
                    "Explicit owned chain-A monomeric renderer scenario; no parent assembly claim."
                    if task == "T16" else (
                        "Owned renderer fixture; scientific producer has not run."
                        if status == plots.P62_ENDPOINT_STATUS_UNAVAILABLE else None
                    )
                ),
            })
        pairs.append({
            "pair_id": "owned_" + slug,
            "before_endpoint_id": endpoint_ids[0], "after_endpoint_id": endpoint_ids[1],
        })
    return endpoints, pairs, {
        "owned_sources/t16-monomeric-chain-a.pdb": monomeric,
    }, {
        "schema": "phenix_stage4_owned_profile_source_records_v1",
        "artifacts": owned_artifacts, "retained_reciprocal_entry": copy.deepcopy(retained),
        "monomeric_scenario": {
            "parent_model_sha256": parent_model_sha, "owned_model_sha256": monomeric_sha,
            "owned_model_relpath": "owned_sources/t16-monomeric-chain-a.pdb",
            "selection_recipe": (
                "One implicit model or explicit model 1; retain original CRYST1 if present and ATOM/HETATM "
                "records whose fixed-column chain identifier is A; append END."
            ),
            "parent_biological_assembly_adjudicated": False,
            "synthetic_fixture_only": True,
        },
    }


def _build_figures(
    snapshot: dict[str, Any], join: dict[str, Any], panel: dict[str, Any],
    ledger: dict[str, Any], repo_root: Path,
) -> tuple[dict[str, bytes], dict[str, Any]]:
    base = plots.load_committed_p61_source_context(repo_root=repo_root)
    _require(base.targets == join["target_inventory"], "P6-1 target snapshot differs from verified joins.")
    for descriptor in base.source_pins.values():
        pinned = snapshot["file_pins"].get(descriptor["relpath"])
        _require(pinned is not None and pinned["sha256"] == descriptor["sha256"],
                 "P6-1 context read differs from the verified source snapshot.")
    factorial, sensitivity = _factorial_sources(join["target_inventory"])
    trajectories = _trajectory_sources(join["target_inventory"])
    declarations, site_metrics = _site_sources(snapshot)
    endpoints, pairs, extra_files, profile_sources = _profile_sources(snapshot, declarations)
    contrast_sources = [
        {
            "source_mode": "bound_admitted_panel",
            "contrast_id": "owned_gate_a_1a_vs_fixed",
            "analysis_gate": stats.ANALYSIS_GATE_A_COMPUTATIONAL,
            "candidate_arm_id": "1a", "reference_arm_id": "3b-refine-only",
            "panel": panel, "completion_ledger_receipt": ledger,
        },
        {
            "source_mode": "bound_admitted_panel",
            "contrast_id": "owned_gate_b_1a_vs_pending_human",
            "analysis_gate": stats.ANALYSIS_GATE_B_STAGED_HUMAN,
            "candidate_arm_id": "1a", "reference_arm_id": "2",
            "panel": panel, "completion_ledger_receipt": ledger,
        },
    ]
    contexts = {
        "P6-1": base,
        "D5b-1": plots.build_owned_synthetic_d5b1_source_context(
            "stage4_d5b1_owned", contrast_sources, base_source_context=base,
        ),
        "D5b-2": plots.build_owned_synthetic_d5b2_source_context(
            "stage4_d5b2_owned", trajectories, bound_panels=[panel], base_source_context=base,
        ),
        "D5b-3": plots.build_owned_synthetic_d5b3_source_context(
            "stage4_d5b3_owned", factorial, sensitivity, base_source_context=base,
        ),
        "D5b-4": plots.build_owned_synthetic_d5b4_source_context(
            "stage4_d5b4_owned", declarations, site_metrics, base_source_context=base,
        ),
        "P6-2": plots.build_owned_synthetic_p62_source_context(
            "stage4_p62_owned", endpoints, pairs, base_source_context=base,
        ),
        "P6-3": plots.build_owned_synthetic_p63_source_context(
            "stage4_p63_owned", factorial, sensitivity, base_source_context=base,
        ),
    }
    dispatch = {
        "P6-1": (
            plots.build_owned_synthetic_p61_input,
            plots.build_p61_resolution_distribution_draw_spec,
            plots.render_p61_target_dmin_distribution_and_cutoffs_svg,
            {"panel": panel, "completion_ledger_receipt": ledger, "repo_root": repo_root},
        ),
        "D5b-1": (
            plots.build_owned_synthetic_d5b1_paired_contrast_input,
            plots.build_d5b1_paired_contrast_draw_spec,
            plots.render_d5b1_paired_contrast_forest_raincloud_svg,
            {"panels_by_contrast_id": {
                source["contrast_id"]: panel for source in contrast_sources
            }},
        ),
        "D5b-2": (
            plots.build_owned_synthetic_d5b2_trajectory_input,
            plots.build_d5b2_trajectory_draw_spec,
            plots.render_d5b2_null_vs_recovery_trajectories_svg,
            {"bound_panels": [panel]},
        ),
        "D5b-3": (
            plots.build_owned_synthetic_d5b3_factorial_sensitivity_tiers_input,
            plots.build_d5b3_factorial_sensitivity_tiers_draw_spec,
            plots.render_d5b3_factorial_and_s1_s4_sensitivity_tiers_svg,
            {"bound_panels": None},
        ),
        "D5b-4": (
            plots.build_owned_synthetic_d5b4_active_site_cards_input,
            plots.build_d5b4_active_site_cards_draw_spec,
            plots.render_d5b4_u11_active_site_density_cards_svg,
            {"bound_panels": None},
        ),
        "P6-2": (
            plots.build_owned_synthetic_p62_multimetric_profiles_input,
            plots.build_p62_multimetric_profiles_draw_spec,
            plots.render_p62_multimetric_before_after_profiles_svg,
            {"bound_panels": None},
        ),
        "P6-3": (
            plots.build_owned_synthetic_p63_factorial_parameter_contrasts_input,
            plots.build_p63_factorial_parameter_contrasts_draw_spec,
            plots.render_p63_factorial_and_s1_s4_parameter_contrasts_svg,
            {"bound_panels": None},
        ),
    }
    contract = plots.figure_contracts()
    files = dict(extra_files)
    family_receipts: dict[str, Any] = {}
    for family in sorted(dispatch):
        input_builder, draw_builder, renderer, bindings = dispatch[family]
        context = contexts[family]
        payload = input_builder(expected_source_context=context, **bindings)
        draw = draw_builder(payload, expected_source_context=context, **bindings)
        svg = renderer(
            payload, expected_source_context=context, draw_spec=draw,
            output_svg_path=None, return_figure=False, **bindings,
        )
        _require(type(svg) is str and "<svg" in svg, "Renderer did not return SVG text.")
        path = "figures/" + family.lower() + ".svg"
        raw = svg.encode("utf-8")
        files[path] = raw
        panel_bindings = {}
        if family == "P6-1":
            panel_bindings["panel"] = panel["panel_receipt_sha256"]
        elif family == "D5b-1":
            panel_bindings = {
                key: value["panel_receipt_sha256"]
                for key, value in bindings["panels_by_contrast_id"].items()
            }
        elif family == "D5b-2":
            panel_bindings["bound_panels_0"] = panel["panel_receipt_sha256"]
        output_receipt = _result_free({
            "schema": "phenix_stage4_svg_output_receipt_v1",
            "synthetic": True, "family_id": family,
            "fixture_id": payload["fixture_id"], "render_entrypoint": renderer.__name__,
            "context_sha256": context.context_sha256,
            "figure_contracts_sha256": contract["figure_contracts_sha256"],
            "input_receipt_sha256": payload["input_receipt_sha256"],
            "draw_spec_sha256": draw["draw_spec_sha256"],
            "bound_panel_receipts": panel_bindings,
            "bound_completion_ledger_sha256": (
                ledger["ledger_receipt_sha256"] if family in ("P6-1", "D5b-1") else None
            ),
            "relative_path": path, "sha256": _sha(raw), "size_bytes": len(raw),
        })
        output_receipt["output_receipt_sha256"] = canonical_json_sha256(output_receipt)
        family_receipts[family] = {
            "context": context.to_dict(), "input": payload,
            "draw_spec": draw, "output_receipt": output_receipt,
        }
    _require(len(family_receipts) == 7, "All seven plot families must be rendered.")
    return files, _result_free({
        "schema": "phenix_stage4_owned_plot_records_v1", "synthetic": True,
        "families": family_receipts,
        "shared_factorial_sources": factorial, "shared_sensitivity_sources": sensitivity,
        "trajectory_sources": trajectories, "site_metric_sources": site_metrics,
        "retained_u11_entry": copy.deepcopy(
            snapshot["records"]["u11"]["materialized_by_target_id"]["T001"]
        ),
        "profile_source_records": profile_sources,
        "all_numbers_are_owned_synthetic_examples": True,
        "recovery_scope_is_separate_hypothetical_fixture": True,
    })


def build_stage4_bundle_payloads(repo_root: Path | str = REPO_ROOT) -> dict[str, bytes]:
    """Rebuild the complete trusted byte map with full upstream and SVG replay."""
    root = _verify_stage4_generation(repo_root)
    snapshot = _capture_sources(root)
    join = _build_join_receipt(snapshot["records"], snapshot["record_descriptors"])
    panel, panel_sources = _main_panel(join)
    ledger = stats.completion_ledger(panel)
    numerical = _numerical_receipts(panel, ledger)
    files, plot_records = _build_figures(snapshot, join, panel, ledger, root)
    contracts = _result_free({
        "schema": "phenix_stage4_contract_inventory_v1",
        "statistics": stats.stats_contract(), "figures": plots.figure_contracts(),
    })
    _require(
        contracts["statistics"]["all_numerical_inferential_kernels_implemented"] is False,
        "Synthetic assembly cannot promote the live numerical implementation boundary.",
    )
    payloads = {
        **files,
        "contracts.json": _json_bytes(contracts),
        "retained_joins.json": _json_bytes(join),
        "owned_panel_sources.json": _json_bytes(_result_free(panel_sources)),
        "panel_and_completion.json": _json_bytes(_result_free({
            "schema": "phenix_stage4_main_panel_and_completion_v1",
            "panel": panel, "completion_ledger": ledger,
        })),
        "numerical_receipts.json": _json_bytes(numerical),
        "plot_records.json": _json_bytes(plot_records),
        "source_snapshot.json": _json_bytes(_result_free({
            "schema": "phenix_stage4_verified_source_snapshot_v1",
            "executed_stage4_generation": _stage4_generation_receipt(),
            "file_pins": snapshot["file_pins"],
            "upstream_file_pins": snapshot["upstream_file_pins"],
            "stage2_boundary_schedules": snapshot["boundary_schedules"],
            "development_exclusion_manifest": snapshot["development_exclusion_manifest"],
        })),
        "freeze_refusal.json": _json_bytes(
            freeze_request_evidence({"frozen_result_free": False})
        ),
    }
    descriptors = [
        {
            "relative_path": path, "sha256": _sha(raw), "size_bytes": len(raw),
            "artifact_kind": (
                "owned_synthetic_svg" if path.endswith(".svg")
                else "owned_synthetic_coordinate_fixture" if path.endswith(".pdb")
                else "result_free_contract_json"
            ),
        }
        for path, raw in sorted(payloads.items())
    ]
    manifest = _result_free({
        "schema": STAGE4_MANIFEST_SCHEMA, "synthetic": True,
        "bundle_role": "owned_synthetic_contract_replay_not_real_freeze",
        "artifacts": descriptors, "artifact_count": len(descriptors),
        "svg_family_ids": sorted(plot_records["families"]),
        "retained_counts": copy.deepcopy(join["counts"]),
        "upstream_file_pins": snapshot["upstream_file_pins"],
        "source_file_pins": snapshot["file_pins"],
        "freeze_blocker_ids": list(FREEZE_BLOCKERS),
        "trajectory_packet_replay": {
            "issue": 1478, "resolved": False,
            "evidence_relpath": "ref/research/phenix_stage3_contracts_readiness_2026-11-17.md",
            "limitation": (
                "comparative_packet_audit_sha256 does not establish retained per-trajectory "
                "packet replay; a caller resolution flag or issue lookup is not evidence."
            ),
        },
        "refmac_f3_attempt05_status": (
            "HELD until real frozen_result_free Stage 4 lands on main "
            "and separate execution approval"
        ),
    })
    manifest["manifest_sha256"] = canonical_json_sha256(manifest)
    _validate_manifest_shape(manifest)
    payloads[_MANIFEST_NAME] = _json_bytes(manifest)
    _recheck_snapshot(root, snapshot)
    _verify_stage4_generation(root)
    return payloads


def _expected_directories(payloads: dict[str, bytes]) -> set[str]:
    expected: set[str] = set()
    for relative in payloads:
        validate_portable_relpath(relative, field_name="output relative_path")
        parent = Path(relative).parent
        while str(parent) != ".":
            expected.add(parent.as_posix())
            parent = parent.parent
    return expected


def _disk_inventory(root: Path) -> tuple[set[str], set[str]]:
    """Enumerate every entry, propagating all traversal and stat errors."""
    files, directories = set(), set()
    pending = [root]
    while pending:
        # os.walk suppresses enumeration errors by default and can also hide
        # entry classification errors. Keep both operations explicitly fatal.
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                path = Path(entry.path)
                observed = path.lstat()
                mode = observed.st_mode
                _require(not stat.S_ISLNK(mode), "Symlinks are not bundle artifacts.")
                relative = path.relative_to(root).as_posix()
                if stat.S_ISDIR(mode):
                    directories.add(relative)
                    pending.append(path)
                elif stat.S_ISREG(mode):
                    _require(
                        observed.st_nlink == 1,
                        f"Hardlinked output entry is not exclusively owned: {relative}.",
                    )
                    files.add(relative)
                else:
                    raise ValueError(f"Nonregular bundle entry: {relative}.")
    return files, directories


def _compare_payloads(bundle_dir: Path, payloads: dict[str, bytes]) -> None:
    root = _regular_root(bundle_dir)
    files, directories = _disk_inventory(root)
    _require(files == set(payloads), "Bundle file inventory differs from trusted replay.")
    _require(directories == _expected_directories(payloads),
             "Bundle directory inventory differs from trusted replay.")
    for path, expected in payloads.items():
        _require(_read_regular(root, path) == expected, f"Bundle bytes differ: {path}.")


def write_stage4_bundle(
    bundle_dir: Path | str, *, repo_root: Path | str = REPO_ROOT,
) -> dict[str, Any]:
    """Preflight all existing leaves before writing in an exclusively owned root.

    Any traversal or enumeration error aborts before directory/payload mutation.
    The caller excludes concurrent namespace writers for the entire operation.
    Link-count preflight rejects existing shared inodes, not replacements racing
    between the check and a write.
    """
    source_root = _verify_stage4_generation(repo_root)
    payloads = build_stage4_bundle_payloads(source_root)
    _verify_stage4_generation(source_root)
    output = _check_root_ancestors(bundle_dir, allow_missing=True)
    if output.exists():
        root = _regular_root(output)
        files, directories = _disk_inventory(root)
        _require(files <= set(payloads), "Refusing to overwrite an unrelated output inventory.")
        _require(directories <= _expected_directories(payloads),
                 "Unexpected output directories are retained and rejected.")
    else:
        output.mkdir(parents=True)
        root = _regular_root(output)
    for path in payloads:
        _checked_path(root, path, allow_missing=True)
    for relative, raw in payloads.items():
        path = _checked_path(root, relative, allow_missing=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        _checked_path(root, relative, allow_missing=True).write_bytes(raw)
    _compare_payloads(root, payloads)
    return parse_strict_json_bytes(payloads[_MANIFEST_NAME], field_name=_MANIFEST_NAME)


def verify_stage4_bundle(
    bundle_dir: Path | str, *, repo_root: Path | str = REPO_ROOT,
) -> dict[str, Any]:
    """Rebuild all sources and figures, then compare exact files and directories."""
    source_root = _verify_stage4_generation(repo_root)
    payloads = build_stage4_bundle_payloads(source_root)
    _verify_stage4_generation(source_root)
    _compare_payloads(Path(bundle_dir), payloads)
    return parse_strict_json_bytes(payloads[_MANIFEST_NAME], field_name=_MANIFEST_NAME)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--bundle-dir", type=Path, default=REPO_ROOT / DEFAULT_BUNDLE_RELPATH)
    args = parser.parse_args()
    manifest = (
        verify_stage4_bundle(args.bundle_dir) if args.check
        else write_stage4_bundle(args.bundle_dir)
    )
    print(json.dumps({
        "manifest_sha256": manifest["manifest_sha256"],
        "artifact_count": manifest["artifact_count"],
        "frozen_result_free": manifest["frozen_result_free"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
