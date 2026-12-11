#!/usr/bin/env python3
"""Capture and replay one informational, local 1SAR refinement job.

This is a bounded operational integration check, not a refinement-benefit test.
The only supported native input is the registered archived 1SAR START pair.
Requested command arguments, initial vendor-effective parameters, continuation
parameters, and observed output files have different evidence roles.  Named
on-disk source identities are not runtime-image attestation.  Offline replay
opens retained artifacts only; historical installation paths are string joins.

Execution is opt-in.  The caller must first obtain static qualification, a
measured build, independent source review, the required gate, and a result-free
registration commit.  This module records that registration reference; a hash
string alone cannot prove that those workflow steps happened.  Scientific
enrollment, freeze, execution, outcomes, and criterion-binding holds remain
unchanged, including when the operational capture is complete.
"""

from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import sys
from typing import Any, Mapping
import zipfile

if __package__:
    from . import refinement_cache, toolchain
    from .t03_reflection_retention import _mtz_headers, audit_mtz_retention
else:
    import refinement_cache
    import toolchain
    from t03_reflection_retention import _mtz_headers, audit_mtz_retention


SCHEMA_VERSION = 1
SUBJECT = "1SAR"
SOURCE_KIND = "phenix_refine_capture_v1"
EXPECTED_BUILD = "2.0-5936"
ARCHIVE_SHA256 = "9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054"
ARCHIVE_BYTES = 5491709
INPUTS = {
    "starting_model": {
        "member": "data/1sar.pdb",
        "sha256": "6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4",
        "bytes": 118588,
        "artifact": "original.pdb",
    },
    "original_data": {
        "member": "data/1sar.mtz",
        "sha256": "f36d5fe685a3e524e8809d17d19ce12073acdf339eba2cfd3b0347a818850ab2",
        "bytes": 469312,
        "artifact": "original.mtz",
    },
}
QUALIFICATION_SHA256 = "ad88fbae84d0a07288b64d98c8721a2d53ed7a3918adc290f1bd59127ee1dab2"
PRIOR_QUALIFICATION = "ref/research/data/1sar_input_qualification_2026-12-08/qualification.json"
SITE_PACKAGES = "lib/python3.9/site-packages/"
SOURCE_ANCHORS = {
    "phenix/command_line/phenix_refine.py": "b76e16af89dfa745c01f1b5000d7a7fc2b2369bbc3a26e2f0f706b3584c0120c",
    "phenix/programs/phenix_refine.py": "b2d0eccacdb393929fe5706225307e28c253f7bfe69e6adbc3861e77b91a69fa",
    "phenix/refinement/__init__.params": "d13f3e21da067657cdd5440926212729656afcda8abf70dce96cbe2e2a05a95b",
    "phenix/refinement/driver.py": "10782c18028f56bff8e1faee0085599ec7c5c7497953a2ca3e971453b72f4510",
    "mmtbx/refinement/weights.py": "76de3f19482b233ac58bec449959eb608c3954955eb271b5d143700e0d1a5089",
    "mmtbx/monomer_library/server.py": "ee7c6d95d5d8ebf7fa055274935424914b53f18d92843045dd7a13ac0d029aaa",
    "iotbx/data_manager/miller_array.py": "7c240926ec5f504bcdf5de0dc4c0c9317ba67d954769359f1a73ef9b38dbde39",
    "iotbx/extract_xtal_data.py": "ae19ae6c380fcf4a080897a6820aac9e2b8a49eeabac973c5126b7d793980d5c",
}
NAMING_SOURCE = "phenix/refinement/fsr/io.py"
NAMING_SOURCE_SHA256 = "64dd35ea2735749f7b03f488d17a64c0ddb4ca56e1bc52c75847d149f9d033a3"
EXTRA_SOURCES = {
    NAMING_SOURCE: NAMING_SOURCE_SHA256,
    "iotbx/data_manager/model.py": "3ac6ed1368b36ee604aa40c4df6560d477f3607a279c7236f1a64083f84a0353",
    "libtbx/program_template.py": "9c4795ca6be24c87acda96923ab3b5a68d4ec029762bcc995cd65032f8d6a734",
    "libtbx/phil/__init__.py": "0eb65cfba816370a91b98b54198fb83cad2f542916681457b33e9cef1cbbe491",
}
STRATEGY_CHOICES = (
    "individual_sites", "individual_sites_real_space", "rigid_body", "individual_adp",
    "group_adp", "tls", "occupancies", "group_anomalous", "den",
)
FIXED_COMPONENTS = frozenset("ALA ARG ASN ASP CYS GLN GLU GLY HIS ILE LEU PHE PRO SER SO4 THR TYR VAL".split())
REQUESTED_PARAMETERS = (
    "refinement.refine.strategy=individual_sites",
    "refinement.main.number_of_macro_cycles=1",
    "refinement.main.ordered_solvent=False",
    "refinement.main.nqh_flips=False",
    "refinement.target_weights.optimize_xyz_weight=False",
    "refinement.target_weights.optimize_adp_weight=False",
    "data_manager.fmodel.xray_data.r_free_flags.generate=False",
    "data_manager.fmodel.xray_data.r_free_flags.test_flag_value=1",
    "miller_array.labels.name=F-obs,SIGF-obs",
    "miller_array.labels.name=R-free-flags",
    "output.prefix=reporting_pilot",
)
TIMEOUT_SECONDS = 1800
HOLDS = {
    "selected_identifier": None,
    "development_frozen": False,
    "held_out_enrolled": False,
    "frozen_result_free": False,
    "execution_authorized": False,
    "outcomes_included": False,
    "actual_outcomes": [],
    "pass_criterion_bindings": [],
    "refmac_followup": "held",
}
_HEX = re.compile(r"[0-9a-f]{64}\Z")


class CaptureError(ValueError):
    """Retained evidence is missing, unsupported, or contradictory."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CaptureError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _json(data: bytes, label: str) -> dict[str, Any]:
    try:
        value = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=lambda value: (_ for _ in ()).throw(
                CaptureError(f"Nonfinite JSON constant: {value}")
            ),
        )
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise CaptureError(f"Invalid {label} JSON") from exc
    if not isinstance(value, dict):
        raise CaptureError(f"{label} must be a JSON object")
    return value


def _write_json(path: Path, value: Any) -> None:
    with path.open("xb") as handle:
        handle.write(_json_bytes(value))


def _relative(value: Any) -> str:
    if not isinstance(value, str) or not value or "\\" in value or "\0" in value:
        raise CaptureError("Artifact path must be a nonempty relative POSIX path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in value.split("/")):
        raise CaptureError(f"Unsafe artifact path: {value}")
    return value


def _artifact_path(root: Path, relative: str) -> Path:
    relative = _relative(relative)
    current = root
    for part in PurePosixPath(relative).parts:
        current = current / part
        if current.is_symlink():
            raise CaptureError(f"Artifact symlink is unsupported: {relative}")
    return current


def _artifact(root: Path, relative: str) -> dict[str, Any]:
    path = _artifact_path(root, relative)
    try:
        mode = path.stat().st_mode
        if not stat.S_ISREG(mode):
            raise CaptureError(f"Artifact is not a regular file: {relative}")
        data = path.read_bytes()
    except OSError as exc:
        raise CaptureError(f"Unavailable artifact: {relative}") from exc
    return {"artifact": relative, "sha256": _sha(data), "bytes": len(data)}


def _bytes(root: Path, pin: Any) -> bytes:
    if not isinstance(pin, dict) or set(pin) != {"artifact", "sha256", "bytes"}:
        raise CaptureError("Artifact identity must contain path, SHA-256, and size")
    if not isinstance(pin["sha256"], str) or not _HEX.fullmatch(pin["sha256"]):
        raise CaptureError("Invalid artifact SHA-256")
    if type(pin["bytes"]) is not int or pin["bytes"] < 0:
        raise CaptureError("Invalid artifact size")
    observed = _artifact(root, pin["artifact"])
    if observed != pin:
        raise CaptureError(f"Artifact identity mismatch: {pin['artifact']}")
    return _artifact_path(root, pin["artifact"]).read_bytes()


def _read_json(root: Path, relative: str) -> dict[str, Any]:
    return _json(_bytes(root, _artifact(root, relative)), relative)


def _inventory(root: Path) -> list[dict[str, Any]]:
    result = []
    for directory, names, files in os.walk(root, followlinks=False):
        for name in names:
            path = Path(directory) / name
            if path.is_symlink():
                raise CaptureError(f"Retained directory symlink: {path.relative_to(root)}")
        for name in files:
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            if relative != "manifest.json":
                result.append(_artifact(root, relative))
    return sorted(result, key=lambda item: item["artifact"])


def _identity(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {
        "path": str(path),
        "resolved_path": str(path.resolve(strict=True)),
        "sha256": _sha(data),
        "bytes": len(data),
    }


def _validate_identity(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != {"path", "resolved_path", "sha256", "bytes"}:
        raise CaptureError(f"Invalid {label} identity")
    for key in ("path", "resolved_path"):
        if not isinstance(value[key], str) or not Path(value[key]).is_absolute() or "\0" in value[key]:
            raise CaptureError(f"Invalid {label} {key}")
    if not isinstance(value["sha256"], str) or not _HEX.fullmatch(value["sha256"]):
        raise CaptureError(f"Invalid {label} SHA-256")
    if type(value["bytes"]) is not int or value["bytes"] <= 0:
        raise CaptureError(f"Invalid {label} size")
    return value


def _within(path: str, prefix: str) -> bool:
    try:
        Path(path).relative_to(Path(prefix))
    except ValueError:
        return False
    return True


def _holds(record: Mapping[str, Any]) -> None:
    if _json_bytes(record.get("holds")) != _json_bytes(HOLDS):
        raise CaptureError("Scientific holds must remain unchanged")


def _expected_argv(recorded_root: str, executable: str) -> list[str]:
    return [
        executable,
        str(Path(recorded_root) / "original.pdb"),
        str(Path(recorded_root) / "original.mtz"),
        *REQUESTED_PARAMETERS,
    ]


def _owned_process(record: Any, expected_argv: list[str]) -> bool:
    if not isinstance(record, dict) or record.get("arguments") != expected_argv:
        raise CaptureError("Owned worker command does not match the retained request")
    pid = record.get("pid")
    cleanup = record.get("cleanup")
    if (
        type(pid) is not int
        or pid <= 0
        or record.get("pgid") != pid
        or record.get("start_new_session") is not True
        or not isinstance(cleanup, dict)
        or cleanup.get("status") != "group_absent"
        or cleanup.get("pgid") != pid
        or cleanup.get("group_absent_verified") is not True
    ):
        raise CaptureError("Worker process-group absence is not verified")
    if type(record.get("returncode")) is not int or type(record.get("timed_out")) is not bool:
        raise CaptureError("Invalid worker completion status")
    return (
        record["returncode"] == 0
        and record["timed_out"] is False
        and record.get("termination_signal") is None
    )


def _source_snapshot(prefix: Path, qualification: Mapping[str, Any]) -> dict[str, Any]:
    sources = {}
    for relative, expected in SOURCE_ANCHORS.items():
        identity = _identity(prefix / SITE_PACKAGES / relative)
        if identity["sha256"] != expected or not _within(identity["resolved_path"], str(prefix)):
            raise CaptureError(f"Unsupported installed source: {relative}")
        sources[relative] = identity
    chemistry = {}
    for item in qualification["chemistry"]:
        pin = item["source"]
        relative = _relative(pin["path"])
        identity = _identity(prefix / relative)
        if identity["sha256"] != pin["sha256"] or identity["bytes"] != pin["bytes"]:
            raise CaptureError(f"Static chemistry source changed: {relative}")
        if not _within(identity["resolved_path"], str(prefix)):
            raise CaptureError(f"Chemistry source escapes configured prefix: {relative}")
        chemistry[relative] = identity
    return {
        "prefix": str(prefix),
        "dispatcher": _identity(prefix / "phenix_bin/phenix.refine"),
        "python": _identity(prefix / "python.app/Contents/MacOS/python"),
        "version_setup": _identity(prefix / "phenix_env.sh"),
        "version_dispatcher": _identity(prefix / "phenix_bin/phenix.version"),
        "sources": sources,
        "capture_contract_sources": {
            relative: _identity(prefix / SITE_PACKAGES / relative) for relative in EXTRA_SOURCES
        },
        "chemistry": chemistry,
        "helper": _identity(Path(__file__).resolve()),
        "runtime_image_coverage": "not_assessed",
    }


def _validate_qualification(record: Any) -> dict[str, Any]:
    if not isinstance(record, dict) or type(record.get("schema_version")) is not int or record.get("schema_version") != 1:
        raise CaptureError("Missing static qualification")
    if (record.get("kind"), record.get("subject"), record.get("stage")) != (
        "phenix_reporting_static_qualification", SUBJECT, "archived_START"
    ):
        raise CaptureError("Unsupported qualification subject or kind")
    if record.get("before_after_identities_equal") is not True:
        raise CaptureError("Static qualification identity stability is unproven")
    if (
        record.get("native_launch_allowed") is not False
        or record.get("native_execution_performed") is not False
        or record.get("measured_build") is not None
    ):
        raise CaptureError("Static qualification must not claim native launch or execution")
    archive = record.get("archive", {})
    if archive.get("sha256") != ARCHIVE_SHA256 or archive.get("bytes") != ARCHIVE_BYTES:
        raise CaptureError("Qualification archive does not match registered START")
    for role, expected in INPUTS.items():
        if record.get("inputs", {}).get(role) != {k: expected[k] for k in ("member", "sha256", "bytes")}:
            raise CaptureError(f"Qualification input mismatch: {role}")
    previous = record.get("prior_qualification", {})
    if (
        previous.get("sha256") != QUALIFICATION_SHA256
        or previous.get("work_flag_value") != 0
        or previous.get("free_flag_value") != 1
        or previous.get("complete_raw_maps_equal") is not True
        or previous.get("complete_fresh_projected_ledger_equal") is not True
    ):
        raise CaptureError("Original reflection qualification is not bound")
    sources = record.get("installed_source")
    if not isinstance(sources, dict) or set(sources) != set(SOURCE_ANCHORS):
        raise CaptureError("Static source closure is incomplete")
    for relative, expected in SOURCE_ANCHORS.items():
        if sources[relative].get("sha256") != expected or type(sources[relative].get("bytes")) is not int or sources[relative]["bytes"] <= 0:
            raise CaptureError(f"Static source pin mismatch: {relative}")
    context = record.get("model_data_context", {})
    if (
        context.get("status") != "exact_fixed_input_context_match"
        or context.get("matched") is not True
        or context.get("cell_comparison") != "exact_Decimal_numeric_equality_no_tolerance"
        or not isinstance(context.get("cell_values_equal"), list)
        or len(context["cell_values_equal"]) != 6
        or any(value is not True for value in context["cell_values_equal"])
        or context.get("symbol_correspondence") != {"pdb": "P 21 21 21", "mtz": "P212121", "number": 19}
        or context.get("general_setting_or_operator_equivalence_evaluated") is not False
    ):
        raise CaptureError("Exact fixed-input model/data context is not qualified")
    for key, role in (("model_input", "starting_model"), ("data_input", "original_data")):
        if context.get(key) != {name: INPUTS[role][name] for name in ("member", "sha256", "bytes")}:
            raise CaptureError("Model/data context names a different input")
    if context.get("prior_qualification", {}).get("sha256") != QUALIFICATION_SHA256:
        raise CaptureError("Model/data context lacks the original qualification pin")
    if context.get("mtz_crystallographic_context") != previous.get("original_observation", {}).get("crystallographic_context"):
        raise CaptureError("Model/data context differs from the retained MTZ observation")
    chemistry = record.get("chemistry")
    if not isinstance(chemistry, list) or not chemistry:
        raise CaptureError("Static chemistry inventory is unavailable")
    names = [item.get("residue_name") if isinstance(item, dict) else None for item in chemistry]
    if any(not isinstance(name, str) for name in names):
        raise CaptureError("Static chemistry component coverage is not the complete fixed START set")
    if len(names) != len(set(names)):
        raise CaptureError("Static chemistry component coverage is not unique")
    if set(names) != FIXED_COMPONENTS:
        raise CaptureError("Static chemistry component coverage is not the complete fixed START set")
    for item in chemistry:
        if not isinstance(item, dict) or not isinstance(item.get("source"), dict):
            raise CaptureError("Invalid static chemistry source")
        pin = item["source"]
        residue = item["residue_name"]
        expected_path = SITE_PACKAGES + f"chem_data/geostd/{residue[0].lower()}/data_{residue}.cif"
        if pin.get("path") != expected_path:
            raise CaptureError(f"Static chemistry source path does not match component: {residue}")
        if pin.get("resolved_path") != expected_path:
            raise CaptureError(f"Static chemistry resolved path does not match component: {residue}")
        if (
            item.get("coverage") != "raw_component_atom_names_only"
            or item.get("terminal_modifications_and_links_applied") is not None
            or item.get("runtime_restraint_assignment") != "unavailable_not_executed"
        ):
            raise CaptureError("Static chemistry inventory must remain raw-name coverage only")
        _relative(pin.get("path"))
        if not isinstance(pin.get("sha256"), str) or not _HEX.fullmatch(pin["sha256"]):
            raise CaptureError("Invalid static chemistry digest")
        if type(pin.get("bytes")) is not int or pin["bytes"] <= 0:
            raise CaptureError("Invalid static chemistry source size")
    return record


def _validate_snapshot(record: Any, qualification: Mapping[str, Any]) -> dict[str, Any]:
    qualification = _validate_qualification(qualification)
    if not isinstance(record, dict) or record.get("runtime_image_coverage") != "not_assessed":
        raise CaptureError("Named sources must not claim runtime image attestation")
    prefix = record.get("prefix")
    if not isinstance(prefix, str) or not Path(prefix).is_absolute():
        raise CaptureError("Invalid configured prefix")
    for role, relative in (
        ("dispatcher", "phenix_bin/phenix.refine"),
        ("python", "python.app/Contents/MacOS/python"),
        ("version_setup", "phenix_env.sh"),
        ("version_dispatcher", "phenix_bin/phenix.version"),
    ):
        identity = _validate_identity(record.get(role), role)
        if identity["path"] != str(Path(prefix) / relative) or not _within(identity["resolved_path"], prefix):
            raise CaptureError(f"{role} is not from the configured installation")
    sources = record.get("sources")
    if not isinstance(sources, dict) or set(sources) != set(SOURCE_ANCHORS):
        raise CaptureError("Named installed source closure is incomplete")
    for relative, expected in SOURCE_ANCHORS.items():
        identity = _validate_identity(sources[relative], relative)
        if (
            identity["path"] != str(Path(prefix) / SITE_PACKAGES / relative)
            or identity["sha256"] != expected
            or identity["bytes"] != qualification["installed_source"][relative]["bytes"]
            or not _within(identity["resolved_path"], prefix)
        ):
            raise CaptureError(f"Named installed source mismatch: {relative}")
    extra = record.get("capture_contract_sources")
    if not isinstance(extra, dict) or set(extra) != set(EXTRA_SOURCES):
        raise CaptureError("Capture contract source closure is incomplete")
    for relative, expected in EXTRA_SOURCES.items():
        identity = _validate_identity(extra[relative], relative)
        if (
            identity["path"] != str(Path(prefix) / SITE_PACKAGES / relative)
            or identity["sha256"] != expected
            or not _within(identity["resolved_path"], prefix)
        ):
            raise CaptureError(f"Unsupported capture contract source: {relative}")
    expected_chemistry = {item["source"]["path"]: item["source"] for item in qualification["chemistry"]}
    chemistry = record.get("chemistry")
    if not isinstance(chemistry, dict) or set(chemistry) != set(expected_chemistry):
        raise CaptureError("Named chemistry closure is incomplete")
    for relative, expected in expected_chemistry.items():
        identity = _validate_identity(chemistry[relative], relative)
        if (
            identity["path"] != str(Path(prefix) / relative)
            or identity["sha256"] != expected["sha256"]
            or identity["bytes"] != expected["bytes"]
            or not _within(identity["resolved_path"], prefix)
        ):
            raise CaptureError(f"Named chemistry source mismatch: {relative}")
    _validate_identity(record.get("helper"), "capture helper")
    return record


def _validate_build(record: Any, snapshot: Mapping[str, Any]) -> None:
    if not isinstance(record, dict) or not refinement_cache._build_is_measured(record):
        raise CaptureError("PHENIX build is not measured")
    if record.get("parsed_build") != EXPECTED_BUILD or record.get("reported_version_source") != "vendor_setup_environment":
        raise CaptureError("Unsupported measured PHENIX build")
    probe = record.get("version_probe", {})
    prefix = snapshot["prefix"]
    if probe.get("resolved_prefix") != prefix or probe.get("configured_prefix") != prefix:
        raise CaptureError("Measured build belongs to another installation")
    setup = snapshot["version_setup"]
    dispatcher = snapshot["version_dispatcher"]
    if (
        probe.get("setup_configured_path") != setup["path"]
        or probe.get("setup_resolved_path") != setup["resolved_path"]
        or probe.get("setup_sha256") != setup["sha256"]
        or probe.get("configured_path") != dispatcher["path"]
        or probe.get("resolved_path") != dispatcher["resolved_path"]
        or probe.get("sha256") != dispatcher["sha256"]
    ):
        raise CaptureError("Measured version source identities do not match capture")


def _retention(input_bytes: bytes, output_bytes: bytes | None) -> dict[str, Any]:
    if output_bytes is None:
        return {"status": "unavailable", "reason": "No uniquely bound output reflection artifact"}
    try:
        audit = audit_mtz_retention(
            input_bytes,
            output_bytes,
            input_labels=("F-obs", "SIGF-obs", "R-free-flags"),
            output_labels=("F-obs", "SIGF-obs", "R-free-flags"),
            flag_values={0, 1},
            free_value=1,
        )
    except ValueError as exc:
        return {"status": "unavailable", "reason": str(exc)}
    # Auditor HKL tuples are retained as JSON arrays; compare that same strict
    # representation before and after persistence without changing audit values.
    audit = _json(_json_bytes(audit), "reflection-retention audit")
    return {"status": "assessed", "audit": audit}


def _without_comment(line: str) -> str:
    quote: str | None = None
    escaped = False
    for index, char in enumerate(line):
        if escaped:
            escaped = False
        elif char == "\\" and quote is not None:
            escaped = True
        elif char in {"'", '"'}:
            if quote == char:
                quote = None
            elif quote is None:
                quote = char
        elif char == "#" and quote is None:
            return line[:index].strip()
    if quote is not None:
        raise CaptureError("Unsupported multiline effective-PHIL string")
    return line.strip()


def _phil_scalar(value: str) -> str:
    if len(value) >= 2 and value[0] in {"'", '"'} and value[-1] == value[0]:
        value = value[1:-1]
    if not value or "\\" in value or "\0" in value:
        raise CaptureError("Unsupported effective-PHIL scalar")
    return value


def _logical_phil_lines(text: str) -> list[str]:
    """Join only the pinned vendor writer's space/backslash line wrapping."""
    lines = []
    pending = ""
    for physical in text.splitlines():
        line = physical.rstrip()
        if line.endswith(chr(92)):
            if not line.endswith(" " + chr(92)):
                raise CaptureError("Unsupported effective-PHIL continuation")
            pending += line[:-2] + " "
            continue
        lines.append(pending + line.lstrip() if pending else line)
        pending = ""
    if pending:
        raise CaptureError("Truncated effective-PHIL continuation")
    return lines


def _extract_phil_fields(data: bytes, wanted: set[str]) -> dict[str, list[str]]:
    """Extract the caller's fixed field set without a native PHIL import.

    Only the ordinary multiline scope/assignment serialization emitted by the
    pinned vendor writer is supported.  Unknown assignments are retained in the
    raw .eff but are not interpreted.  This is neither a complete PHIL parser
    nor an assertion that every effective setting was audited.  Unsupported
    scope syntax and duplicate required scalars fail closed.
    """
    try:
        text = data.decode("utf-8")
    except UnicodeError as exc:
        raise CaptureError("Effective PHIL is not UTF-8") from exc
    stack: list[str] = []
    scope_lengths: list[int] = []
    result = {key: [] for key in wanted}
    for raw_line in _logical_phil_lines(text):
        line = _without_comment(raw_line)
        if not line:
            continue
        scope = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_.]*)\s*\{", line)
        if scope:
            parts = scope.group(1).split(".")
            if any(not part for part in parts):
                raise CaptureError("Ambiguous effective-PHIL scope")
            stack.extend(parts)
            scope_lengths.append(len(parts))
            continue
        if line == "}":
            if not scope_lengths:
                raise CaptureError("Unbalanced effective-PHIL scope")
            del stack[-scope_lengths.pop():]
            continue
        assignment = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_.]*)\s*=\s*(.*)", line)
        if assignment:
            key = ".".join([*stack, assignment.group(1)])
            if key in wanted:
                result[key].append(_phil_scalar(assignment.group(2).strip()))
            continue
        raise CaptureError("Unsupported effective-PHIL serialization")
    if stack:
        raise CaptureError("Unclosed effective-PHIL scope")
    return result


def extract_effective_fields(data: bytes) -> dict[str, list[str]]:
    """Require only the initial fields admitted by this bounded capture."""
    wanted = {
        "refinement.refine.strategy",
        "refinement.main.number_of_macro_cycles",
        "refinement.main.ordered_solvent",
        "refinement.main.nqh_flips",
        "refinement.target_weights.optimize_xyz_weight",
        "refinement.target_weights.optimize_adp_weight",
        "data_manager.fmodel.xray_data.r_free_flags.generate",
        "data_manager.fmodel.xray_data.r_free_flags.test_flag_value",
        "data_manager.model.file",
        "data_manager.miller_array.file",
        "data_manager.miller_array.user_selected_labels",
        "output.prefix",
        "output.serial",
        "output.serial_format",
        "refinement.output.write_map_coefficients_only",
    }
    result = _extract_phil_fields(data, wanted)
    for key, values in result.items():
        expected_count = 2 if key == "data_manager.miller_array.user_selected_labels" else 1
        if len(values) != expected_count:
            raise CaptureError(f"Missing or duplicate effective-PHIL field: {key}")
    return result


def _effective_contract(data: bytes, recorded_root: str) -> dict[str, Any]:
    fields = extract_effective_fields(data)
    required = {
        "refinement.main.number_of_macro_cycles": "1",
        "refinement.main.ordered_solvent": "False",
        "refinement.main.nqh_flips": "False",
        "refinement.target_weights.optimize_xyz_weight": "False",
        "refinement.target_weights.optimize_adp_weight": "False",
        "data_manager.fmodel.xray_data.r_free_flags.generate": "False",
        "data_manager.fmodel.xray_data.r_free_flags.test_flag_value": "1",
        "data_manager.model.file": str(Path(recorded_root) / "original.pdb"),
        "data_manager.miller_array.file": str(Path(recorded_root) / "original.mtz"),
        "output.prefix": "reporting_pilot",
        "refinement.output.write_map_coefficients_only": "False",
    }
    for key, expected in required.items():
        if fields[key] != [expected]:
            raise CaptureError(f"Effective PHIL contradicts the supported request: {key}")
    strategy = fields["refinement.refine.strategy"][0].split()
    vendor_strategy = ["*individual_sites", *STRATEGY_CHOICES[1:]]
    if strategy not in (["individual_sites"], vendor_strategy):
        raise CaptureError("Effective refinement strategy differs from the fixed coordinate-only request")
    if sorted(fields["data_manager.miller_array.user_selected_labels"]) != ["F-obs,SIGF-obs", "R-free-flags"]:
        raise CaptureError("Effective reflection selectors differ from the supported request")
    serial_text = fields["output.serial"][0]
    serial_format = fields["output.serial_format"][0]
    if not re.fullmatch(r"[1-9][0-9]*", serial_text) or not re.fullmatch(r"%0?[1-8]?d", serial_format):
        raise CaptureError("Unsupported effective output serial")
    serial = int(serial_text)
    if serial > 99999999:
        raise CaptureError("Effective output serial is out of bounds")
    stem = "reporting_pilot_" + serial_format % serial
    next_stem = "reporting_pilot_" + serial_format % (serial + 1)
    return {
        "fields": fields,
        "interpretation": "fixed_request_fields_only_not_full_runtime_attestation",
        "expected_output_names": {
            "final_model": stem + ".pdb",
            "combined_reflection_export": stem + ".mtz",
            "initial_effective_parameters": stem + ".eff",
            "continuation_parameters": next_stem + ".def",
        },
    }


def _role_content(role: str, data: bytes, effective: Mapping[str, Any]) -> dict[str, Any]:
    """Check output form, separately from scientific applicability or quality."""
    if not data:
        raise CaptureError(f"Empty {role} artifact")
    if role == "final_model":
        text = data.decode("ascii")
        coordinates = [line for line in text.splitlines() if line.startswith(("ATOM  ", "HETATM"))]
        if not coordinates:
            raise CaptureError("Final model has no PDB coordinate records")
        for line in coordinates:
            if len(line) < 54 or not line[12:16].strip() or not line[17:20].strip():
                raise CaptureError("Final model has an incomplete PDB coordinate record")
            values = [float(line[left:right]) for left, right in ((30, 38), (38, 46), (46, 54))]
            if not all(math.isfinite(value) for value in values):
                raise CaptureError("Final model has nonfinite PDB coordinates")
        return {"format": "pdb", "coordinate_records": len(coordinates), "scope": "coordinate_record_form_only"}
    if role == "combined_reflection_export":
        offset, headers = _mtz_headers(data)
        dimensions = [line.split() for line in headers if line.startswith("NCOL ")]
        columns = [line.split() for line in headers if line.startswith("COLUMN ")]
        if len(dimensions) != 1 or len(dimensions[0]) != 4:
            raise CaptureError("Output MTZ requires one complete NCOL record")
        ncols, nrows, nbatches = map(int, dimensions[0][1:])
        if ncols <= 0 or nrows <= 0 or nbatches < 0 or len(columns) != ncols:
            raise CaptureError("Output MTZ column inventory contradicts its dimensions")
        if any(len(column) != 6 or len(column[2]) != 1 for column in columns):
            raise CaptureError("Output MTZ has an incomplete COLUMN record")
        if offset != 80 + 4 * ncols * nrows:
            raise CaptureError("Output MTZ physical table extent contradicts its dimensions")
        return {
            "format": "mtz", "columns": ncols, "rows": nrows,
            "scope": "header_and_table_extent_only_not_selected_column_or_retention_admission",
        }
    if role == "continuation_parameters":
        text = data.decode("utf-8")
        if not any(line.lstrip("# ").strip() == "Default parameters for subsequent refinement" for line in text.splitlines()):
            raise CaptureError("Continuation parameters lack the vendor continuation title")
        fields = _extract_phil_fields(data, {"output.prefix", "output.serial", "output.serial_format"})
        expected = {
            "output.prefix": effective["fields"]["output.prefix"],
            "output.serial": [str(int(effective["fields"]["output.serial"][0]) + 1)],
            "output.serial_format": effective["fields"]["output.serial_format"],
        }
        if fields != expected:
            raise CaptureError("Continuation output scope differs from its separately named next run")
        return {"format": "phil", "scope": "continuation_title_and_output_scope_only_not_initial_settings"}
    raise CaptureError("Unsupported output content role")


def _output_roles(root: Path, recorded_root: str, files: list[dict[str, Any]]) -> dict[str, Any]:
    work_prefix = "jobs/refine/work/"
    by_name = {item["artifact"]: item for item in files}
    candidates = [
        item for item in files
        if item["artifact"].startswith(work_prefix)
        and "/" not in item["artifact"][len(work_prefix):]
        and item["artifact"].endswith(".eff")
    ]
    if len(candidates) != 1:
        return {"status": "unavailable", "reason": "Initial effective PHIL is missing or ambiguous", "roles": {}}
    try:
        effective = _effective_contract(_bytes(root, candidates[0]), recorded_root)
    except CaptureError as exc:
        return {"status": "contradictory", "reason": str(exc), "roles": {}}
    roles = {}
    missing = []
    for role, filename in effective["expected_output_names"].items():
        pin = by_name.get(work_prefix + filename)
        if pin is None:
            missing.append(role)
        else:
            _bytes(root, pin)
            roles[role] = pin
    if roles.get("initial_effective_parameters") != candidates[0]:
        return {"status": "contradictory", "reason": "Effective PHIL filename disagrees with its output settings", "roles": roles}
    content = {}
    invalid = {}
    for role, pin in roles.items():
        if role == "initial_effective_parameters":
            continue
        try:
            content[role] = _role_content(role, _bytes(root, pin), effective)
        except (ValueError, struct.error) as exc:
            invalid[role] = str(exc)
    return {
        "status": "invalid" if invalid else "unavailable" if missing else "complete",
        "missing": missing,
        "invalid_roles": invalid,
        "role_content": content,
        "roles": roles,
        "initial_effective_contract": effective,
        "continuation_role": "subsequent_run_defaults_not_initial_executed_parameters",
        "reflection_export_role": "combined_original_data_and_calculated_map_columns",
    }


def _request(root: Path, snapshot: Mapping[str, Any], qualification_pin: dict[str, Any], build_pin: dict[str, Any], registration_commit: str) -> dict[str, Any]:
    recorded_root = str(root)
    environment = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "LC_ALL": "C",
        "LANG": "C",
        "HOME": os.environ.get("HOME", str(Path.home())),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "source_kind": SOURCE_KIND,
        "subject": SUBJECT,
        "evidence_origin": "captured_native",
        "recorded_root": recorded_root,
        "registration_commit": registration_commit,
        "qualification": qualification_pin,
        "original_input_qualification": _artifact(root, "original-input-qualification.json"),
        "build_evidence": build_pin,
        "snapshot_before": _artifact(root, "identities-before.json"),
        "inputs": {role: _artifact(root, expected["artifact"]) for role, expected in INPUTS.items()},
        "argv": _expected_argv(recorded_root, snapshot["dispatcher"]["path"]),
        "cwd": str(root / "jobs/refine/work"),
        "environment": environment,
        "timeout_seconds": TIMEOUT_SECONDS,
        "worker_argv": [sys.executable, str(Path(__file__).resolve()), "--worker", str(root / "request.json")],
        "worker_python": _identity(Path(sys.executable)),
        "holds": HOLDS,
    }


def _validate_request(root: Path, request: Any, snapshot: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(request, dict) or type(request.get("schema_version")) is not int or (
        request.get("schema_version"), request.get("source_kind"), request.get("subject")
    ) != (SCHEMA_VERSION, SOURCE_KIND, SUBJECT):
        raise CaptureError("Unsupported capture request")
    _holds(request)
    if request.get("evidence_origin") not in {"captured_native", "owned_synthetic_fixture"}:
        raise CaptureError("Missing native-versus-synthetic evidence designation")
    for role, relative in (
        ("qualification", "qualification.json"),
        ("original_input_qualification", "original-input-qualification.json"),
        ("build_evidence", "build-evidence.json"),
        ("snapshot_before", "identities-before.json"),
    ):
        if request.get(role, {}).get("artifact") != relative:
            raise CaptureError(f"Capture prerequisite role mismatch: {role}")
        _bytes(root, request[role])
    original_qualification_bytes = _bytes(root, request["original_input_qualification"])
    if _sha(original_qualification_bytes) != QUALIFICATION_SHA256:
        raise CaptureError("Original input qualification bytes changed")
    original_qualification = _json(original_qualification_bytes, "original input qualification")
    qualification = _validate_qualification(_json(_bytes(root, request["qualification"]), "static qualification"))
    if qualification["prior_qualification"].get("original_observation") != original_qualification.get("original_observation"):
        raise CaptureError("Copied original MTZ observation contradicts its retained source")
    recorded_root = request.get("recorded_root")
    if not isinstance(recorded_root, str) or not Path(recorded_root).is_absolute():
        raise CaptureError("Invalid recorded capture root")
    if not isinstance(request.get("registration_commit"), str) or not re.fullmatch(r"[0-9a-f]{40}", request["registration_commit"]):
        raise CaptureError("Missing result-free registration reference")
    if request.get("argv") != _expected_argv(recorded_root, snapshot["dispatcher"]["path"]):
        raise CaptureError("Native argv differs from the supported input and request")
    if request.get("cwd") != str(Path(recorded_root) / "jobs/refine/work"):
        raise CaptureError("Native working directory does not match the capture root")
    if request.get("timeout_seconds") != TIMEOUT_SECONDS:
        raise CaptureError("Unsupported parent timeout")
    environment = request.get("environment")
    if not isinstance(environment, dict) or set(environment) != {"PATH", "LC_ALL", "LANG", "HOME", "PYTHONDONTWRITEBYTECODE"}:
        raise CaptureError("Unsupported native environment")
    if any(not isinstance(value, str) or "\0" in value for value in environment.values()):
        raise CaptureError("Invalid native environment value")
    if {key: environment[key] for key in environment if key != "HOME"} != {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C", "LANG": "C", "PYTHONDONTWRITEBYTECODE": "1"
    } or not Path(environment["HOME"]).is_absolute():
        raise CaptureError("Native environment differs from the supported contract")
    python = _validate_identity(request.get("worker_python"), "worker Python")
    expected_worker = [python["path"], snapshot["helper"]["path"], "--worker", str(Path(recorded_root) / "request.json")]
    if request.get("worker_argv") != expected_worker:
        raise CaptureError("Worker command does not match its retained identities")
    inputs = request.get("inputs")
    if not isinstance(inputs, dict) or set(inputs) != set(INPUTS):
        raise CaptureError("Input role inventory is incomplete")
    for role, expected in INPUTS.items():
        data = _bytes(root, inputs[role])
        if inputs[role]["artifact"] != expected["artifact"] or _sha(data) != expected["sha256"] or len(data) != expected["bytes"]:
            raise CaptureError(f"Capture input is not the registered START: {role}")
    model = _bytes(root, inputs["starting_model"]).decode("ascii")
    cryst1 = [(index + 1, line) for index, line in enumerate(model.splitlines()) if line.startswith("CRYST1")]
    context = qualification["model_data_context"]["pdb_cryst1"]
    if len(cryst1) != 1 or context.get("line_number") != cryst1[0][0] or context.get("raw_line") != cryst1[0][1]:
        raise CaptureError("Model context witness is not the retained CRYST1 record")
    line = cryst1[0][1]
    raw_fields = [line[left:right] for left, right in ((6, 15), (15, 24), (24, 33), (33, 40), (40, 47), (47, 54))]
    if context.get("cell_fields_raw") != raw_fields or context.get("space_group_field_raw") != line[55:66]:
        raise CaptureError("Model context fields differ from the retained CRYST1 columns")
    try:
        observed = [Decimal(value.strip()) for value in raw_fields]
        declared = [Decimal(value) for value in context["cell_decimal_values"]]
    except (InvalidOperation, KeyError, TypeError) as exc:
        raise CaptureError("Invalid model context numeric witness") from exc
    if observed != declared:
        raise CaptureError("Model context numeric witness differs from input bytes")
    return request


def _work_inventory(root: Path) -> list[dict[str, Any]]:
    return [item for item in _inventory(root) if item["artifact"].startswith("jobs/refine/work/")]


def _worker(request_path: Path) -> int:
    """Run only the fixed command inside the parent's existing owned session."""
    root = request_path.parent.resolve()
    request = _read_json(root, "request.json")
    qualification = _validate_qualification(_json(_bytes(root, request["qualification"]), "qualification"))
    before = _validate_snapshot(_json(_bytes(root, request["snapshot_before"]), "source snapshot"), qualification)
    _validate_request(root, request, before)
    if request["recorded_root"] != str(root):
        raise CaptureError("Execution cannot use a relocated request")
    if request["evidence_origin"] != "captured_native":
        raise CaptureError("Synthetic fixtures are never executable requests")
    _validate_build(_json(_bytes(root, request["build_evidence"]), "build evidence"), before)
    current = _source_snapshot(Path(before["prefix"]), qualification)
    if current != before or _identity(Path(sys.executable)) != request["worker_python"]:
        raise CaptureError("Source, executable, or worker Python changed before execution")
    work = root / "jobs/refine/work"
    work.mkdir()
    stdout = root / "jobs/refine/native-stdout.txt"
    stderr = root / "jobs/refine/native-stderr.txt"
    native_returncode = None
    error = None
    try:
        with stderr.open("x") as handle:
            result = toolchain.run_to_file(
                request["argv"], stdout, cwd=work, env=request["environment"], stderr=handle, timeout=None
            )
        native_returncode = result.returncode
    except BaseException as exc:
        error = {"type": type(exc).__name__, "message": str(exc)}
    after = _source_snapshot(Path(before["prefix"]), qualification)
    record = {
        "schema_version": SCHEMA_VERSION,
        "request": _artifact(root, "request.json"),
        "argv": request["argv"],
        "cwd": request["cwd"],
        "environment": request["environment"],
        "native_returncode": native_returncode,
        "error": error,
        "stdout": _artifact(root, "jobs/refine/native-stdout.txt") if stdout.exists() else None,
        "stderr": _artifact(root, "jobs/refine/native-stderr.txt") if stderr.exists() else None,
        "inputs_after": {role: _artifact(root, expected["artifact"]) for role, expected in INPUTS.items()},
        "snapshot_before": before,
        "snapshot_after": after,
        "output_inventory": _work_inventory(root),
        "start_new_session": False,
        "process_group_owner": "parent_EntrySandbox",
    }
    _write_json(root / "jobs/refine/native-result.json", record)
    return 0


def _native_record(root: Path, request: Mapping[str, Any], snapshot: Mapping[str, Any]) -> dict[str, Any] | None:
    path = _artifact_path(root, "jobs/refine/native-result.json")
    if not path.exists():
        return None
    record = _read_json(root, "jobs/refine/native-result.json")
    if type(record.get("schema_version")) is not int or record.get("schema_version") != SCHEMA_VERSION or record.get("request") != _artifact(root, "request.json"):
        raise CaptureError("Native receipt does not bind the actual request")
    for key in ("argv", "cwd", "environment"):
        if record.get(key) != request[key]:
            raise CaptureError(f"Native receipt contradicts request: {key}")
    if record.get("inputs_after") != request["inputs"]:
        raise CaptureError("Native inputs changed during execution")
    if record.get("snapshot_before") != snapshot or record.get("snapshot_after") != snapshot:
        raise CaptureError("Native source or executable identity changed")
    if record.get("output_inventory") != _work_inventory(root):
        raise CaptureError("Native output inventory differs from retained output bytes")
    if record.get("start_new_session") is not False or record.get("process_group_owner") != "parent_EntrySandbox":
        raise CaptureError("Native child must remain inside its parent's owned group")
    for role in ("stdout", "stderr"):
        pin = record.get(role)
        if pin is not None:
            _bytes(root, pin)
            if pin["artifact"] != f"jobs/refine/native-{role}.txt":
                raise CaptureError("Native stream role mismatch")
    if record.get("native_returncode") is not None and type(record["native_returncode"]) is not int:
        raise CaptureError("Invalid native return status")
    return record


def _derive_report(root: Path, manifest: Mapping[str, Any]) -> dict[str, Any]:
    request = _read_json(root, "request.json")
    qualification = _validate_qualification(_json(_bytes(root, request["qualification"]), "qualification"))
    before = _validate_snapshot(_json(_bytes(root, request["snapshot_before"]), "snapshot"), qualification)
    _validate_request(root, request, before)
    build = _json(_bytes(root, request["build_evidence"]), "build evidence")
    _validate_build(build, before)
    if manifest.get("recorded_root") != request["recorded_root"] or manifest.get("registration_commit") != request["registration_commit"]:
        raise CaptureError("Manifest context differs from the actual request")
    if manifest.get("evidence_origin") != request["evidence_origin"]:
        raise CaptureError("Manifest evidence origin differs from the actual request")
    after = _read_json(root, "identities-after.json")
    if before != after:
        raise CaptureError("Capture postflight identity changed")
    process = _read_json(root, "process.json")
    process_complete = _owned_process(process, request["worker_argv"])
    native = _native_record(root, request, before)
    outputs = _output_roles(root, request["recorded_root"], _work_inventory(root))
    native_complete = (
        native is not None
        and native.get("native_returncode") == 0
        and native.get("error") is None
        and native.get("stdout") is not None
        and native.get("stderr") is not None
    )
    complete = process_complete and native_complete and outputs["status"] == "complete"
    roles = outputs["roles"]
    invalid_roles = outputs.get("invalid_roles", {})
    mtz = _bytes(root, roles["combined_reflection_export"]) if "combined_reflection_export" in roles and "combined_reflection_export" not in invalid_roles else None
    retention = _retention(_bytes(root, request["inputs"]["original_data"]), mtz)
    if "combined_reflection_export" in invalid_roles:
        retention = {"status": "unavailable", "reason": "Output reflection artifact failed structural validation"}
    claims = []
    if "final_model" in roles and "final_model" not in invalid_roles:
        try:
            model_text = _bytes(root, roles["final_model"]).decode("ascii")
        except UnicodeError as exc:
            raise CaptureError("Final model is not ASCII PDB") from exc
        remarks = [line for line in model_text.splitlines() if line.startswith("REMARK   3")]
        claims.append({
            "kind": "unparsed_refinement_header",
            "raw_lines": remarks,
            "artifact": roles["final_model"],
            "producer": before["dispatcher"],
            "measured_build": EXPECTED_BUILD,
            "interpretation": "producer_reported_not_independently_remeasured",
        })
    return {
        "schema_version": SCHEMA_VERSION,
        "source_kind": SOURCE_KIND,
        "subject": SUBJECT,
        "evidence_origin": request["evidence_origin"],
        "complete": bool(complete),
        "status": "operational_capture_complete" if complete else "retained_incomplete_capture",
        "scientific_status": "informational_only",
        "execution_evidence": {
            "worker": process,
            "native_returncode": None if native is None else native["native_returncode"],
            "native_error": "missing_native_receipt" if native is None else native.get("error"),
            "requested_argv": request["argv"],
            "requested_parameters": list(REQUESTED_PARAMETERS),
            "requested_cwd": request["cwd"],
            "environment": request["environment"],
            "runtime_image_coverage": "not_assessed",
        },
        "inputs": request["inputs"],
        "outputs": outputs,
        "producer": {"build": build, "identities": before},
        "reflection_retention": retention,
        "claims": claims,
        "pair_assessment": None,
        "unavailable": {
            "independent_refinement_benefit": "No independent outcome evaluation is authorized or implied by this operational pilot",
            "pair_assessment": "No separately verified pair-assessment attachment was supplied",
            "agent_host_interoperability": "No PHENIX agent controller or client was executed",
            "runtime_image_attestation": "Named on-disk identities do not attest loaded runtime images",
        },
        "holds": HOLDS,
    }


def _replay_capture(root: Path) -> dict[str, Any]:
    if root.is_symlink():
        raise CaptureError("Capture root must not be a symlink")
    root = root.resolve(strict=True)
    manifest = _read_json(root, "manifest.json")
    if type(manifest.get("schema_version")) is not int or (manifest.get("schema_version"), manifest.get("source_kind"), manifest.get("subject")) != (
        SCHEMA_VERSION, SOURCE_KIND, SUBJECT
    ):
        raise CaptureError("Unsupported retained capture manifest")
    _holds(manifest)
    if manifest.get("artifacts") != _inventory(root):
        raise CaptureError("Complete retained artifact inventory mismatch")
    report = _derive_report(root, manifest)
    if manifest.get("report") != report:
        raise CaptureError("Persisted report contradicts the replayed evidence")
    return report


def replay_capture(root: Path) -> dict[str, Any]:
    """Reopen retained bytes, without consulting an installed producer.

    Operational completion and the full MTZ retention audit are separate fields.
    Malformed nested receipt shapes are refusals, never missing-value defaults.
    """
    try:
        return _replay_capture(root)
    except (KeyError, TypeError, AttributeError, IndexError, UnicodeError) as exc:
        raise CaptureError("Malformed retained capture receipt") from exc


def execute_capture(archive: Path, qualification_path: Path, phenix_prefix: Path, root: Path, registration_commit: str) -> dict[str, Any]:
    """Execute the fixed opt-in pilot after PRIMARY's workflow prerequisites.

    A new destination is required.  Scientific subprocesses inherit the parent
    EntrySandbox group; they do not acquire an independently escaping session.
    The 1800-second parent timeout is an operational bound, not a runtime
    estimate.  Failure artifacts are retained and the directory is never reused.
    """
    from entry_sandbox import EntrySandbox

    if not re.fullmatch(r"[0-9a-f]{40}", registration_commit):
        raise CaptureError("A result-free registration commit reference is required")
    if root.exists() or root.is_symlink():
        raise CaptureError("Capture destination must be new")
    prefix = phenix_prefix.resolve(strict=True)
    qualification_bytes = qualification_path.read_bytes()
    qualification = _validate_qualification(_json(qualification_bytes, "qualification"))
    archive_bytes = archive.read_bytes()
    if _sha(archive_bytes) != ARCHIVE_SHA256 or len(archive_bytes) != ARCHIVE_BYTES:
        raise CaptureError("Unsupported input archive")
    root = root.parent.resolve(strict=True) / root.name
    root.mkdir()
    (root / "qualification.json").write_bytes(qualification_bytes)
    original_qualification = (Path(__file__).resolve().parents[1] / PRIOR_QUALIFICATION).read_bytes()
    if _sha(original_qualification) != QUALIFICATION_SHA256:
        raise CaptureError("Original input qualification source changed")
    (root / "original-input-qualification.json").write_bytes(original_qualification)
    with zipfile.ZipFile(archive) as source:
        names = source.namelist()
        for expected in INPUTS.values():
            if names.count(expected["member"]) != 1:
                raise CaptureError("Ambiguous registered archive member")
            data = source.read(expected["member"])
            if _sha(data) != expected["sha256"] or len(data) != expected["bytes"]:
                raise CaptureError("Registered archive member mismatch")
            (root / expected["artifact"]).write_bytes(data)
    before = _source_snapshot(prefix, qualification)
    _validate_snapshot(before, qualification)
    _write_json(root / "identities-before.json", before)
    build = toolchain.phenix_build_evidence(configured_bin=prefix / "phenix_bin")
    _write_json(root / "build-evidence.json", build)
    _validate_build(build, before)
    request = _request(root, before, _artifact(root, "qualification.json"), _artifact(root, "build-evidence.json"), registration_commit)
    _validate_request(root, request, before)
    _write_json(root / "request.json", request)
    sandbox = EntrySandbox(root / "jobs", "refine")
    try:
        result = sandbox.run_logged(request["worker_argv"], "worker.log", timeout=TIMEOUT_SECONDS, env=request["environment"])
        process = result.to_record()
    except BaseException as exc:
        _write_json(root / "process-exception.json", {
            "arguments": request["worker_argv"],
            "type": type(exc).__name__,
            "message": str(exc),
            "group_absence": "unavailable_do_not_infer",
            "holds": HOLDS,
        })
        raise
    _write_json(root / "process.json", process)
    _write_json(root / "identities-after.json", _source_snapshot(prefix, qualification))
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "source_kind": SOURCE_KIND,
        "subject": SUBJECT,
        "evidence_origin": "captured_native",
        "recorded_root": str(root),
        "registration_commit": registration_commit,
        "holds": HOLDS,
    }
    manifest["report"] = _derive_report(root, manifest)
    manifest["artifacts"] = _inventory(root)
    _write_json(root / "manifest.json", manifest)
    return replay_capture(root)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    subparsers = parser.add_subparsers(dest="command")
    execute = subparsers.add_parser("execute", help="Run the explicitly authorized one-job operational pilot")
    execute.add_argument("--archive", type=Path, required=True)
    execute.add_argument("--qualification", type=Path, required=True)
    execute.add_argument("--phenix-prefix", type=Path, required=True)
    execute.add_argument("--output", type=Path, required=True)
    execute.add_argument("--registration-commit", required=True)
    replay = subparsers.add_parser("replay", help="Reopen retained evidence without native execution")
    replay.add_argument("root", type=Path)
    replay.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.worker is not None:
            if args.command is not None:
                raise CaptureError("Worker and public command modes are separate")
            return _worker(args.worker)
        if args.command == "execute":
            report = execute_capture(args.archive, args.qualification, args.phenix_prefix, args.output, args.registration_commit)
        elif args.command == "replay":
            report = replay_capture(args.root)
            if args.output is not None:
                _write_json(args.output, report)
        else:
            parser.error("Choose execute or replay")
        print(json.dumps(report, sort_keys=True, allow_nan=False))
        return 0 if report["complete"] else 1
    except (CaptureError, OSError, zipfile.BadZipFile) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
