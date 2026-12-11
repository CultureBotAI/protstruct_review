#!/usr/bin/env python3
"""Import two explicit retained job formats; return informational JSON, without writes.

Public API: report_retained_job(descriptor_path: Path) -> dict.
The schema-1 descriptor is repository-owned, not an upstream PHENIX/MCP schema.
Recorded argv is provenance only. This module never executes a recorded command.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
DESCRIPTOR_FIELDS = {"schema_version", "import_id", "source_kind", "evidence_root",
                     "source_manifest", "job_ref", "subject_ref", "pair_manifest",
                     "pair_unavailable_reason"}
ARTIFACT_FIELDS = {"path", "sha256", "bytes"}
UNAVAILABLE_REASONS = {"validation_only", "missing_start", "missing_final",
                       "failed_job_no_admitted_final", "unsupported_pair_input"}
START_SHA256 = "6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4"
START_ALIAS = "artifact:cdba2c07-daff-4f60-ae96-12452b3a5fbb#data/1sar.pdb"
START_ARCHIVE_SHA256 = "9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054"
COMPLETE_T05_MANIFEST = "ef54a865cc9671ca21c64189111a9b4e05ed2a4e6814c2210e40ea37c8251979"
PRE_PHENIX_FAILURE_MANIFEST = "221c3e0249b8b2fa14c04f7a83eccea69a1916006e699b54d2f6b06d95f3afd2"


class JobEvidenceError(ValueError):
    """The declared descriptor or retained evidence cannot be admitted."""


def _require(condition, message):
    if not condition:
        raise JobEvidenceError(message)


def _fields(value, names, label):
    _require(type(value) is dict and set(value) == set(names),
             f"{label}: expected exactly {sorted(names)}")
    return value


def _text(value, label):
    _require(type(value) is str and bool(value.strip()), f"{label}: nonempty string required")
    return value


def _rows(value, label):
    _require(type(value) is list, f"{label}: list required")
    return value


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _digest(value):
    _require(type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None,
             "sha256 must be 64 lowercase hexadecimal characters")
    return value


def _object(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _finite_float(text):
    value = float(text)
    _require(math.isfinite(value), "nonfinite JSON number")
    return value


def _bad_constant(text):
    raise JobEvidenceError(f"nonfinite JSON constant {text}")


def _json(raw):
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_object,
                           parse_float=_finite_float, parse_constant=_bad_constant)
    except (UnicodeError, ValueError) as exc:
        raise JobEvidenceError(f"invalid UTF-8 JSON: {exc}") from exc
    _require(type(value) is dict, "JSON object required")
    return value


def _no_symlinks(path):
    for component in reversed((path, *path.parents)):
        _require(not stat.S_ISLNK(component.lstat().st_mode), "symlink path component refused")


def _file_bytes(path):
    """Read a regular file, refusing symlink components and changed read snapshots."""
    _no_symlinks(path)
    before = path.lstat()
    _require(stat.S_ISREG(before.st_mode), f"regular file required: {path.name}")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as handle:
        opened = os.fstat(handle.fileno())
        _require(stat.S_ISREG(opened.st_mode), "opened file is not regular")
        raw = handle.read()
        after = os.fstat(handle.fileno())
    final = path.lstat()
    def identity(item):
        return item.st_dev, item.st_ino, item.st_size, item.st_mtime_ns, item.st_ctime_ns
    _require(identity(before) == identity(opened) == identity(after) == identity(final),
             "file changed while reading")
    return raw


def _snapshot(path, snapshots):
    raw = _file_bytes(path)
    _require(path not in snapshots or snapshots[path] == raw, "inconsistent repeated file read")
    snapshots[path] = raw
    return raw


def _relative(value):
    text = _text(value, "artifact path")
    path = PurePosixPath(text)
    _require(not path.is_absolute() and path.as_posix() == text and
             not any(part in {".", ".."} for part in path.parts) and
             "\\" not in text and ":" not in text and "\x00" not in text,
             "artifact path must be a relative POSIX path without traversal or URI")
    _require(bool(path.parts), "empty artifact path")
    return path


def _artifact(root, reference, snapshots):
    _fields(reference, ARTIFACT_FIELDS, "ArtifactRef")
    relative = _relative(reference["path"])
    _digest(reference["sha256"])
    _require(type(reference["bytes"]) is int and reference["bytes"] >= 0,
             "artifact bytes must be a nonnegative integer")
    path = root.joinpath(*relative.parts)
    raw = _snapshot(path, snapshots)
    _require(len(raw) == reference["bytes"] and _sha(raw) == reference["sha256"],
             f"artifact bytes differ: {reference['path']}")
    return raw


def _locator(reference, field):
    return {"artifact": copy.deepcopy(reference), "field": field}


def _model_or_data(root, row, snapshots, roles, kind):
    _fields(row, ARTIFACT_FIELDS | {"subject_ref", "role"}, "model/data entry")
    _require(_text(row["role"], "model/data role") in roles, "unsupported model/data role")
    reference = {key: row[key] for key in ARTIFACT_FIELDS}
    _artifact(root, reference, snapshots)
    _require(row["subject_ref"] == f"{kind}:sha256:{row['sha256']}",
             "model/data subject does not bind its bytes")
    return copy.deepcopy(row)


def _read_owned_fixture(root, reference, source, snapshots):
    _fields(source, {"schema_version", "synthetic", "job_id", "job_kind", "program", "state",
                     "input_models", "output_models", "datasets", "command", "tool",
                     "reported_results", "failure"}, "owned source")
    _require(source["schema_version"] == "1" and source["synthetic"] is True,
             "owned source must declare schema 1 and synthetic=true")
    _require(source["program"] == "owned.synthetic_job", "owned fixture program is not PHENIX")
    _require(_text(source["job_kind"], "job_kind") in {"refinement", "validation_preparation"},
             "unsupported fixture kind")
    _require(_text(source["state"], "state") in {"complete", "failed", "incomplete"},
             "unsupported fixture state")
    _text(source["job_id"], "job_id")
    inputs = [_model_or_data(root, row, snapshots, {"input"}, "pdb")
              for row in _rows(source["input_models"], "input_models")]
    outputs = [_model_or_data(root, row, snapshots, {"final", "prepared_intermediate"}, "pdb")
               for row in _rows(source["output_models"], "output_models")]
    _require(len(inputs) == 1, "one retained submitted model is required")
    _require(len({row['role'] for row in outputs}) == len(outputs), "duplicate output role")
    datasets = [_model_or_data(root, row, snapshots, {"input_data"}, "data")
                for row in _rows(source["datasets"], "datasets")]
    _require(len({row['path'] for row in datasets}) == len(datasets), "duplicate dataset path")
    if source["job_kind"] == "validation_preparation":
        _require(not any(row['role'] == 'final' for row in outputs), "validation has no refined final")
    if source["state"] != "complete":
        _fields(source["failure"], {"type", "message"}, "fixture failure")
        for value in source["failure"].values():
            _text(value, "failure field")
        _require(not any(row['role'] == 'final' for row in outputs), "failed job cannot admit a final")
    else:
        _require(source["failure"] is None, "complete fixture cannot carry a failure")
    command = _fields(source["command"], {"recorded_argv", "executed"}, "fixture command")
    _require(command["executed"] is False, "owned fixture must not claim execution")
    for argument in _rows(command["recorded_argv"], "recorded_argv"):
        _text(argument, "argv item")
    expected_argv = ["owned_fixture_not_executed", inputs[0]["path"]]
    expected_argv += [row["path"] for row in outputs + datasets]
    _require(command["recorded_argv"] == expected_argv,
             "fixture argv does not exactly join declared model/data paths")
    tool = _fields(source["tool"], {"reported_version", "identity_scope"}, "fixture tool")
    _require(tool == {"reported_version": "owned_fixture_v1", "identity_scope": "owned_synthetic_no_execution"},
             "unsupported fixture tool identity")
    subjects = {row['subject_ref'] for row in inputs + outputs + datasets}
    results, supplied = [], {}
    for index, row in enumerate(_rows(source["reported_results"], "reported_results")):
        _fields(row, {"name", "value", "unit", "subject_ref", "evidence"}, "fixture result")
        _text(row["name"], "result name")
        _text(row["unit"], "result unit")
        _require(type(row["value"]) is int or
                 (type(row["value"]) is float and math.isfinite(row["value"])),
                 "reported value must be finite numeric, not bool")
        _require(_text(row["subject_ref"], "result subject_ref") in subjects,
                 "reported result has a foreign subject")
        _artifact(root, row["evidence"], snapshots)
        bound = {**row["evidence"], "subject_ref": row["subject_ref"]}
        key = bound["path"]
        _require(key not in supplied or supplied[key] == bound, "ambiguous reported evidence subject")
        supplied[key] = bound
        results.append({**copy.deepcopy(row), "status": "fabricated_owned_fixture_claim",
                        "producer": source["program"], "source": _locator(reference, f"/reported_results/{index}")})
    return {
        "job": {"job_ref": "fixture:" + source["job_id"], "source_kind": "owned_synthetic_v1",
                "synthetic": True, "upstream_job_id": None, "upstream_job_id_status": "not_applicable_owned_fixture",
                "program": source["program"], "kind": source["job_kind"], "state": source["state"],
                "failure": copy.deepcopy(source["failure"]), "source": _locator(reference, "/")},
        "models": inputs + outputs, "datasets": datasets,
        "command": {**copy.deepcopy(command), "native_calls": [], "primary_proposal": None,
                    "backup_proposal": None, "effective_phil": None, "unavailable_reason": None,
                    "proposal_and_effective_phil_status": "not_retained",
                    "source": _locator(reference, "/command")},
        "tool": {**copy.deepcopy(tool), "source": _locator(reference, "/tool")},
        "job_reported_results": results,
        "retained_evidence_verification": {"status": "owned_fixture_bytes_verified_not_executed",
                                           "independent_scientific_validation": False},
        "scientific_holds": None, "_supplied": list(supplied.values()),
    }


def _read_t05_capture(root, reference, source, snapshots):
    """The exact retained START success and pre-PHENIX failure; no generic log reader."""
    if __package__:
        from .onesar_t05_diagnostic import replay
    else:
        from onesar_t05_diagnostic import replay

    _require(reference["path"] == "manifest.json" and reference["sha256"] in
             {COMPLETE_T05_MANIFEST, PRE_PHENIX_FAILURE_MANIFEST},
             "only the pinned START attempt04 and pre-PHENIX attempt01 are supported")
    complete = reference["sha256"] == COMPLETE_T05_MANIFEST
    _require(type(source["schema_version"]) is int and source["schema_version"] == 1 and
             source["complete"] is complete and source["subject"] == "archived_1sar_START",
             "unsupported native diagnostic schema or subject")
    _require(source["input_origin"] == {"archive_sha256": START_ARCHIVE_SHA256,
             "member": "data/1sar.pdb", "member_sha256": START_SHA256}, "START archive/member binding differs")
    artifacts = source["artifacts"]
    _require(type(artifacts) is dict, "native artifact inventory required")
    for path, item in artifacts.items():
        _require(path == item.get("path"), "native artifact inventory key/path mismatch")
        _artifact(root, item, snapshots)
    try:
        replayed = replay(root)
    except (ValueError, OSError) as exc:
        raise JobEvidenceError(f"retained T05 replay refused: {exc}") from exc
    _require(replayed["complete"] is complete and replayed["artifacts_verified"] == len(artifacts),
             "native replay disagrees with admitted manifest")
    input_ref = artifacts["original.pdb"]
    _require(input_ref["sha256"] == START_SHA256, "native submitted model differs")
    model = {**copy.deepcopy(input_ref), "role": "input", "subject_ref": "pdb:sha256:" + START_SHA256,
             "source_subject_ref": START_ALIAS, "source": _locator(reference, "/input_origin")}
    version_ref = artifacts["versions/versions.json"]
    version = _json(_artifact(root, version_ref, snapshots))["phenix"]
    _require(version["parsed_build"] == "2.0-5936" and
             version["reported_version_source"] == "vendor_setup_environment", "unsupported version evidence")
    implementation = Path(__file__).with_name("onesar_t05_diagnostic.py")
    verification = {key: copy.deepcopy(replayed[key]) for key in
                    ("status", "complete", "artifacts_verified", "scientific_holds")}
    verification.update(subject=source["subject"], source_manifest=copy.deepcopy(reference),
                        replay_implementation_sha256=_sha(_snapshot(implementation, snapshots)),
                        execution_helper_receipts=copy.deepcopy(source["helpers_before"]),
                        independent_scientific_validation=False)
    result = {
        "job": {"job_ref": "retained:sha256:" + reference["sha256"] + "#phenix-stock",
                "source_kind": "onesar_t05_capture_v1", "synthetic": False,
                "upstream_job_id": None, "upstream_job_id_status": "not_recorded",
                "program": "mmtbx.validation.clashscore.clashscore", "cli_equivalent": "phenix.clashscore",
                "kind": "validation_preparation", "state": "complete" if complete else "not_started",
                "parent_diagnostic_state": "complete" if complete else "failed",
                "failure": copy.deepcopy(source.get("failure")),
                "failure_scope": None if complete else "parent_diagnostic_before_phenix_launch",
                "source": _locator(reference, "/")},
        "models": [model], "datasets": [],
        "command": {"recorded_argv": None, "native_calls": [], "primary_proposal": None,
                    "backup_proposal": None, "effective_phil": None, "cli_options": None,
                    "unavailable_reason": "phenix_not_started" if not complete else None,
                    "proposal_and_effective_phil_status": "not_retained",
                    "source": _locator(reference, "/artifacts")},
        "tool": {"reported_version": version["parsed_build"],
                 "reported_version_source": version["reported_version_source"],
                 "version_evidence": copy.deepcopy(version["version_probe"]),
                 "source": _locator(version_ref, "/phenix"),
                 "native_identities": None, "source_identities": None,
                 "identity_scope": "source_and_file_receipts_not_runtime_attestation"},
        "job_reported_results": [], "retained_evidence_verification": verification,
        "scientific_holds": copy.deepcopy(source["scientific_holds"]), "_supplied": [],
    }
    if not complete:
        _require("phenix-stock/capture.json" not in artifacts and "phenix-stock-process.json" not in artifacts,
                 "pre-PHENIX failure unexpectedly contains a PHENIX run")
        return result
    capture_ref = artifacts["phenix-stock/capture.json"]
    process_ref = artifacts["phenix-stock-process.json"]
    capture = _json(_artifact(root, capture_ref, snapshots))
    process = _json(_artifact(root, process_ref, snapshots))
    prepared = artifacts["phenix-stock/prepared.pdb"]
    _require(capture["complete"] is True and process["returncode"] == 0 and
             process["timed_out"] is False and process["cleanup"]["group_absent_verified"] is True,
             "complete PHENIX capture lacks owned successful completion")
    for identity, artifact in ((capture["input"], input_ref), (capture["prepared_pdb"], prepared)):
        _require(identity["sha256"] == artifact["sha256"] and identity["size_bytes"] == artifact["bytes"],
                 "PHENIX model identity join differs")
    _require([call["role"] for call in capture["calls"]] == ["trim", "build", "primary", "printable", "count"],
             "unsupported PHENIX native call order")
    result["models"].append({**copy.deepcopy(prepared), "role": "prepared_intermediate",
                             "subject_ref": "pdb:sha256:" + prepared["sha256"],
                             "source_subject_ref": None, "source": _locator(capture_ref, "/prepared_pdb")})
    result["command"].update(recorded_argv=copy.deepcopy(process["arguments"]),
                             source=_locator(process_ref, "/arguments"),
                             owning_process_receipt=copy.deepcopy(process),
                             cli_options=copy.deepcopy(capture["cli_options"]),
                             cli_options_source=_locator(capture_ref, "/cli_options"),
                             native_calls=[{**copy.deepcopy(call), "source": _locator(capture_ref, f"/calls/{i}")}
                                           for i, call in enumerate(capture["calls"])])
    result["tool"].update(native_identities=copy.deepcopy(capture["native_identities"]),
                          source_identities={"before": copy.deepcopy(capture["sources_before"]),
                                             "after": copy.deepcopy(capture["sources_after"])},
                          identity_evidence=_locator(capture_ref, "/native_identities"),
                          source_identity_evidence=_locator(capture_ref, "/sources_before"))
    meanings = {"clashscore": ("serious_clashes_per_1000_denominator_atoms", "PHENIX native-reported clashscore"),
                "n_atoms": ("count", "PHENIX score denominator, not a heavy-atom inventory"),
                "n_clashes": ("count", "PHENIX native serious clash label-pair count")}
    _fields(capture["native_reported"], set(meanings), "native_reported")
    result["job_reported_results"] = [
        {"name": name, "value": value, "unit": meanings[name][0], "meaning": meanings[name][1],
         "status": "native_reported_not_independent_measurement", "producer": result["job"]["program"],
         "subject_ref": model["subject_ref"], "prepared_input_sha256": prepared["sha256"],
         "cli_options": copy.deepcopy(capture["cli_options"]),
         "probe_occupancy_selector_percent": capture["probe_occupancy_selector_percent"],
         "source": _locator(capture_ref, "/native_reported/" + name)}
        for name, value in capture["native_reported"].items()]
    return result


def _check_pair_bindings(root, reference, manifest, source, snapshots):
    """Admit paths and exact source-role joins before calling the unchanged W2 API."""
    _require(source["job"]["state"] == "complete" and source["job"]["kind"] == "refinement",
             "only a complete declared refinement pair can request pair assessment")
    base = root.joinpath(*_relative(reference["path"]).parts).parent
    selected = {row["role"]: row for row in source["models"]}
    _require("final" in selected, "requested pair has no source-admitted final model")
    admitted = {}
    for collection, rows in (("inputs", [("start", manifest.get("start")), ("final", manifest.get("final"))]),
                             ("datasets", list(enumerate(manifest.get("datasets", [])))),
                             ("evidence", list(enumerate(manifest.get("supplied_evidence", []))))):
        admitted[collection] = []
        for key, row in rows:
            _require(type(row) is dict, "pair reference must be an object")
            relative = _relative(row.get("path"))
            path = base.joinpath(*relative.parts)
            try:
                location = path.relative_to(root).as_posix()
            except ValueError as exc:
                raise JobEvidenceError("pair reference escapes evidence root") from exc
            raw = _snapshot(path, snapshots)
            _require(_sha(raw) == _digest(row.get("sha256")), "pair reference bytes differ")
            current = {"path": location, "sha256": _sha(raw), "bytes": len(raw),
                       "subject_ref": row.get("subject_ref")}
            if collection == "inputs":
                expected = selected["input" if key == "start" else "final"]
                _require(current == {field: expected[field] for field in current},
                         f"pair {key} does not join the source model role")
            admitted[collection].append({**current, "pair_path": row["path"]})
    for collection, expected in (("datasets", source["datasets"]), ("evidence", source["_supplied"])):
        actual = [{k: v for k, v in row.items() if k != "pair_path"} for row in admitted[collection]]
        expected = [{k: row[k] for k in ("path", "sha256", "bytes", "subject_ref")} for row in expected]
        _require(sorted(actual, key=lambda row: row["path"]) == sorted(expected, key=lambda row: row["path"]),
                 f"pair {collection} does not exactly join the source evidence")
    return admitted


def _assess_pair(root, reference, source, snapshots):
    if __package__:
        from .assess_pair import assess_manifest
    else:
        from assess_pair import assess_manifest

    raw = _artifact(root, reference, snapshots)
    manifest = _json(raw)
    for key in ("datasets", "supplied_evidence", "reported_claims"):
        _rows(manifest.get(key, []), "pair " + key)
    admitted = _check_pair_bindings(root, reference, manifest, source, snapshots)
    try:
        report = assess_manifest(root / reference["path"])
    except (ValueError, OSError, UnicodeError) as exc:
        raise JobEvidenceError(f"requested pair refused: {exc}") from exc
    _require(report["manifest_sha256"] == reference["sha256"] and report["manifest"] == manifest,
             "pair report differs from admitted manifest snapshot")
    returned = {"inputs": [report["inputs"][role] for role in ("start", "final")],
                "datasets": report["datasets"], "evidence": report["supplied_context"]["evidence"]}
    for collection, expected in admitted.items():
        _require(len(returned[collection]) == len(expected), "pair report lost input/evidence rows")
        for row, bound in zip(returned[collection], expected):
            _require(row["path"] == bound["pair_path"] and row["sha256"] == bound["sha256"] and
                     row["size_bytes"] == bound["bytes"] and row["subject_ref"] == bound["subject_ref"],
                     "pair report identity differs from admitted input/evidence")
    _require(report["assessment_verdict_status"] == "informational" and report["pass_criterion_bindings"] == []
             and report["supplied_context"]["status"] == "unaudited_context_only", "pair report changed evidence status")
    return report


def _unavailable(reason, source):
    _require(_text(reason, "pair_unavailable_reason") in UNAVAILABLE_REASONS,
             "explicit supported pair-unavailable reason required")
    job = source["job"]
    finals = [row for row in source["models"] if row["role"] == "final"]
    if job["state"] != "complete":
        _require(reason == "failed_job_no_admitted_final", "noncompleted job requires failure-scoped pair absence")
    elif job["kind"] == "validation_preparation":
        _require(reason == "validation_only", "validation-only job has no refinement pair")
    elif not finals:
        _require(reason == "missing_final", "missing source final must remain explicit")
    else:
        _require(reason == "unsupported_pair_input", "complete pair omission must explicitly declare unsupported input")


def report_retained_job(descriptor_path: Path) -> dict:
    """Return a no-write informational report, or raise JobEvidenceError/OSError.

    Files must remain stable during this operation. Snapshot checks are not a
    hostile-process sandbox and do not attest to installed executable internals.
    """
    snapshots = {}
    path = Path(descriptor_path).absolute()
    descriptor_raw = _snapshot(path, snapshots)
    descriptor_value = _json(descriptor_raw)
    if type(descriptor_value) is dict and descriptor_value.get("source_kind") == "onesar_iter1_archive_v1":
        if __package__:
            from .retained_refinement_job import report_refinement_job
        else:
            from retained_refinement_job import report_refinement_job
        return report_refinement_job(path)
    if type(descriptor_value) is dict and descriptor_value.get("source_kind") == "phenix_refine_capture_v1":
        if __package__:
            from .retained_refinement_capture_job import report_capture_job
        else:
            from retained_refinement_capture_job import report_capture_job
        return report_capture_job(path)
    descriptor = _fields(descriptor_value, DESCRIPTOR_FIELDS, "descriptor")
    _require(descriptor["schema_version"] == "1", "unsupported descriptor schema_version")
    _text(descriptor["import_id"], "import_id")
    _text(descriptor["job_ref"], "job_ref")
    _text(descriptor["subject_ref"], "subject_ref")
    root_text = _text(descriptor["evidence_root"], "evidence_root")
    _require("://" not in root_text and "\x00" not in root_text, "evidence_root must be a local path")
    root = Path(root_text)
    if not root.is_absolute():
        root = path.parent / root
    _no_symlinks(root)
    root = root.resolve(strict=True)
    _require(root.is_dir(), "evidence_root must be a directory")
    reference = descriptor["source_manifest"]
    source_raw = _artifact(root, reference, snapshots)
    source = _json(source_raw)
    if descriptor["source_kind"] == "owned_synthetic_v1":
        imported = _read_owned_fixture(root, reference, source, snapshots)
    elif descriptor["source_kind"] == "onesar_t05_capture_v1":
        imported = _read_t05_capture(root, reference, source, snapshots)
    else:
        raise JobEvidenceError("unsupported source_kind")
    submitted = next(row for row in imported["models"] if row["role"] == "input")
    _require(descriptor["job_ref"] == imported["job"]["job_ref"], "descriptor job_ref differs from source identity")
    _require(descriptor["subject_ref"] == submitted["subject_ref"], "descriptor subject differs from submitted model")
    pair_ref = descriptor["pair_manifest"]
    if pair_ref is None:
        _unavailable(descriptor["pair_unavailable_reason"], imported)
        pair = None
    else:
        _require(descriptor["pair_unavailable_reason"] is None, "a pair cannot also be unavailable")
        pair = _assess_pair(root, pair_ref, imported, snapshots)
    for file_path, expected in snapshots.items():
        _require(_file_bytes(file_path) == expected, "admitted source changed during report assembly")
    imported.pop("_supplied")
    result = {"schema_version": "1", "import_id": descriptor["import_id"],
              "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "descriptor_sha256": _sha(descriptor_raw), "descriptor_bytes": len(descriptor_raw),
              "source_manifest": copy.deepcopy(reference), "pair_manifest": copy.deepcopy(pair_ref),
              **imported, "pair_assessment": pair,
              "dates": {"recorded_execution_at": None, "status": "not_recorded_no_directory_date_inference"},
              "coverage": {"pair": "available" if pair is not None else "unavailable",
                           "pair_unavailable_reason": descriptor["pair_unavailable_reason"],
                           "datasets": "declared_context_only" if imported["datasets"] else
                           ("not_required_for_declared_job" if imported["job"]["kind"] == "validation_preparation"
                            else "unavailable_no_experimental_data"),
                           "experimental_fit": "unavailable_not_measured",
                           "independent_cross_tool_agreement": "unavailable_no_second_implementation",
                           "quality_or_improvement_verdict": "unavailable_no_criterion_evaluated"},
              "assessment_verdict_status": "informational", "pass_criterion_bindings": []}
    json.dumps(result, allow_nan=False)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("descriptor", type=Path)
    args = parser.parse_args(argv)
    try:
        result = report_retained_job(args.descriptor)
    except (JobEvidenceError, OSError) as exc:
        result = {"schema_version": "1", "status": "refused", "error_type": type(exc).__name__, "reason": str(exc)}
        print(json.dumps(result, indent=2, allow_nan=False))
        print("retained job refused: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
