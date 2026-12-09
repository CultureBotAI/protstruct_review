#!/usr/bin/env python3
"""Read the exact retained 1SAR iter1 refinement request and archive, without writes.

Public API: report_refinement_job(descriptor_path: Path) -> dict. This repository
format preserves incomplete execution provenance; it is not an upstream job API.
Optional local pair copies are checked against the archive before assess_pair runs.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import io
import json
from pathlib import Path
import re
import stat
import sys
import zipfile

if __package__:
    from .retained_phenix_job import (
        JobEvidenceError, _artifact, _digest, _fields, _file_bytes, _json,
        _no_symlinks, _relative, _require, _rows, _sha, _snapshot, _text,
    )
else:
    from retained_phenix_job import (
        JobEvidenceError, _artifact, _digest, _fields, _file_bytes, _json,
        _no_symlinks, _relative, _require, _rows, _sha, _snapshot, _text,
    )

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_KIND = "onesar_iter1_archive_v1"
ARCHIVE_SHA256 = "9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054"
ARCHIVE_BYTES = 5491709
ARCHIVE_ID = "cdba2c07-daff-4f60-ae96-12452b3a5fbb"
TOOL_USE_ID = "toolu_01XtHYuju58eYjfYzKwcuGz3"
MEMBERS = {
    "input_model": {"member": "data/1sar.pdb", "bytes": 118588,
                    "sha256": "6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4"},
    "input_data": {"member": "data/1sar.mtz", "bytes": 469312,
                   "sha256": "f36d5fe685a3e524e8809d17d19ce12073acdf339eba2cfd3b0347a818850ab2"},
    "output_model": {"member": "data/1sar_refined.pdb", "bytes": 131997,
                     "sha256": "4f70ed7a2e0de7aadff8af9784ba9c196871d0886b7b47ec8db289bab417bac8"},
    "output_data": {"member": "data/1sar_refined.mtz", "bytes": 470208,
                    "sha256": "5313a436d8a81b0a905acef0023c329a7cff3dbe1f460a85e1c6ce9f3aac4926"},
    "request_transcript": {"member": "provenance/iter1_transcript.json", "bytes": 22007,
                           "sha256": "ccd857f8d00fb44fc2a174b12eb1cf60680a3682c1375af28cf46741018e2df1"},
}
JOB_REF = f"retained:sha256:{ARCHIVE_SHA256}#{MEMBERS['request_transcript']['member']}:{TOOL_USE_ID}"
DESCRIPTOR_FIELDS = {"schema_version", "import_id", "source_kind", "evidence_root",
                     "source_archive", "artifacts", "job_ref", "subject_ref",
                     "pair_manifest", "pair_unavailable_reason"}
REQUESTED_ARGUMENTS = {
    "xray_data.labels": "F-obs,SIGF-obs",
    "xray_data.r_free_flags.label": "R-free-flags",
    "refinement.refine.strategy": "individual_sites+individual_adp+occupancies",
    "refinement.refine.adp.individual.isotropic": "all",
    "refinement.main.number_of_macro_cycles": "5",
    "refinement.main.ordered_solvent": "true",
    "output.prefix": "1sar_refined",
}


def _subject(role, row):
    kind = "pdb" if role.endswith("model") else "data" if role.endswith("data") else "artifact"
    return f"{kind}:sha256:{row['sha256']}"


def _members(raw, pins):
    """Read bounded members in memory; never extract ZIP paths to the filesystem."""
    result = {}
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            names = archive.namelist()
            _require(len(names) == len(set(names)), "duplicate ZIP member names refused")
            for role, pin in pins.items():
                _fields(pin, {"member", "sha256", "bytes"}, "archive member")
                _relative(pin["member"])
                _digest(pin["sha256"])
                _require(type(pin["bytes"]) is int and pin["bytes"] >= 0, "invalid member byte count")
                _require(pin["member"] in names, f"missing archive member: {pin['member']}")
                info = archive.getinfo(pin["member"])
                mode = stat.S_IFMT(info.external_attr >> 16)
                _require(not info.is_dir() and mode in {0, stat.S_IFREG} and not info.flag_bits & 1,
                         "archive member must be an unencrypted regular file")
                _require(info.file_size == pin["bytes"], "archive member size differs")
                payload = archive.read(info)
                _require(len(payload) == pin["bytes"] and _sha(payload) == pin["sha256"],
                         f"archive member bytes differ: {pin['member']}")
                result[role] = payload
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        raise JobEvidenceError(f"archive refused: {exc}") from exc
    return result


def _request(raw, artifact):
    # Reuse the existing strict JSON decoder, including duplicate/nonfinite checks.
    messages = _rows(_json(b'{"messages":' + raw + b'}')["messages"], "transcript")
    _require(len(messages) == 42, "unsupported transcript record count")
    calls = []
    for index, message in enumerate(messages):
        _fields(message, {"type", "message"}, "transcript record")
        _require(message["type"] == "assistant", "supported transcript is assistant-only")
        content = _fields(message["message"], {"content"}, "transcript message")["content"]
        for block_index, block in enumerate(_rows(content, "transcript content")):
            _require(type(block) is dict, "transcript block must be an object")
            _require(block.get("type") in {"text", "tool_use"}, "unsupported transcript block type")
            if block.get("id") == TOOL_USE_ID:
                calls.append((index, block_index, block))
    _require(len(calls) == 1, "refinement request ID must occur exactly once")
    index, block_index, call = calls[0]
    _fields(call, {"type", "id", "name", "input"}, "refinement request")
    _require(call["type"] == "tool_use" and call["name"] == "mcp__openscientist-tools__run_phenix_tool",
             "unsupported refinement request tool")
    request = _fields(call["input"], {"tool_name", "input_files", "arguments", "description"}, "request input")
    _require(request["tool_name"] == "phenix.refine" and request["input_files"] == ["1sar.pdb", "1sar.mtz"],
             "request does not identify the pinned input roles")
    _require(request["arguments"] == REQUESTED_ARGUMENTS, "requested parameter map differs")
    _text(request["description"], "request description")
    return {
        "tool_use_id": TOOL_USE_ID, "transport_tool": call["name"],
        **copy.deepcopy(request),
        "status": "requested_only_not_executed_argv_or_effective_phil",
        "input_bindings": [{"requested_name": name, "role": role,
                            "member": MEMBERS[role]["member"], "sha256": MEMBERS[role]["sha256"]}
                           for name, role in zip(request["input_files"], ("input_model", "input_data"))],
        "output_binding": {"requested_prefix": request["arguments"]["output.prefix"],
                           "roles": ["output_model", "output_data"],
                           "status": "matching_retained_names_not_execution_receipt"},
        "source": {"artifact": copy.deepcopy(artifact),
                   "field": f"/{index}/message/content/{block_index}/input"},
        "transcript_scope": {"records": len(messages), "assistant_records": len(messages),
                             "matching_tool_result_records": 0},
    }


def _header(raw, artifact):
    """Preserve producer assertions with exact line locators, not oracle metrics."""
    lines = raw.decode("ascii").splitlines()
    specs = {
        "program": (r"REMARK   3   PROGRAM\s+: (.+)", None),
        "r_work": (r"REMARK   3   R VALUE\s+\(WORKING SET\) : ([0-9.]+)\s*", "fraction"),
        "r_free": (r"REMARK   3   FREE R VALUE\s+: ([0-9.]+)\s*", "fraction"),
        "r_work_and_free": (r"REMARK   3   R VALUE\s+\(WORKING \+ TEST SET\) : ([0-9.]+)\s*", "fraction"),
    }
    rows = []
    for name, (pattern, unit) in specs.items():
        matches = [(number, line, re.fullmatch(pattern, line))
                   for number, line in enumerate(lines, 1) if re.fullmatch(pattern, line)]
        _require(len(matches) == 1, f"producer header {name} must occur exactly once")
        number, line, match = matches[0]
        value = match.group(1).strip()
        rows.append({"name": name, "value": value if unit is None else float(value), "unit": unit,
                     "status": "producer_reported_not_independent_measurement",
                     "subject_ref": artifact["subject_ref"],
                     "source": {"artifact": copy.deepcopy(artifact), "line": number, "text": line}})
    _require(rows[0]["value"] == "PHENIX (1.21.2_5419: ???)", "producer program header differs")
    return rows


def _pair(root, reference, artifacts, snapshots):
    """Check exact archive-role joins, then use the unchanged local pair API."""
    if __package__:
        from .assess_pair import assess_manifest
    else:
        from assess_pair import assess_manifest

    raw = _artifact(root, reference, snapshots)
    manifest = _json(raw)
    required = {"schema_version", "assessment_id", "selection", "start", "final", "datasets"}
    _require(required <= manifest.keys() <= required | {"supplied_evidence", "reported_claims"},
             "pair manifest fields differ")
    for field in ("supplied_evidence", "reported_claims"):
        _require(manifest.get(field, []) == [], "pair context comes from the pinned archive; extra claims refused")
    datasets = _rows(manifest["datasets"], "pair datasets")
    _require(len(datasets) == 2, "pair must retain both input and output dataset roles in order")
    base = root.joinpath(*_relative(reference["path"]).parts).parent
    selected = [("input_model", manifest["start"]), ("output_model", manifest["final"]),
                ("input_data", datasets[0]), ("output_data", datasets[1])]
    for role, row in selected:
        required_row = {"path", "sha256", "subject_ref"}
        if role.endswith("data"):
            required_row.add("description")
        _require(type(row) is dict and required_row <= row.keys() <= required_row | {"description"},
                 "pair artifact fields differ")
        relative = _relative(row["path"])
        expected = artifacts[role]
        _require(row["sha256"] == expected["sha256"] and row["subject_ref"] == expected["subject_ref"],
                 f"pair {role} does not join archive role")
        bound = _snapshot(base.joinpath(*relative.parts), snapshots)
        _require(len(bound) == expected["bytes"] and _sha(bound) == expected["sha256"],
                 f"materialized pair {role} differs from archive member")
    for name in ("assess_pair.py", "assess_refinement.py", "audit_1sar_retained_evidence.py"):
        source_path = Path(__file__).with_name(name) if __package__ else REPO_ROOT / "scripts" / name
        _snapshot(source_path, snapshots)
    try:
        report = assess_manifest(root / reference["path"])
    except (ValueError, OSError, UnicodeError) as exc:
        raise JobEvidenceError(f"requested pair refused: {exc}") from exc
    _require(report["manifest_sha256"] == reference["sha256"] and report["manifest"] == manifest,
             "pair report differs from admitted manifest")
    returned = [report["inputs"]["start"], report["inputs"]["final"], *report["datasets"]]
    _require(len(returned) == len(selected), "pair report lost artifact roles")
    for actual, (role, declared) in zip(returned, selected):
        _require(all(actual[key] == declared[key] for key in ("path", "sha256", "subject_ref")) and
                 actual["size_bytes"] == artifacts[role]["bytes"], "pair report artifact identity differs")
    return report


def report_refinement_job(descriptor_path: Path) -> dict:
    """Return an informational historical report; never write or execute commands.

    Admission verifies stable file snapshots, not loaded-code/runtime attestation.
    An optional pair compares retained artifacts without asserting job completion.
    """
    snapshots = {}
    path = Path(descriptor_path).absolute()
    raw = _snapshot(path, snapshots)
    descriptor = _fields(_json(raw), DESCRIPTOR_FIELDS, "refinement descriptor")
    _require(descriptor["schema_version"] == "1" and descriptor["source_kind"] == SOURCE_KIND,
             "unsupported refinement descriptor schema or source_kind")
    _text(descriptor["import_id"], "import_id")
    _require(descriptor["job_ref"] == JOB_REF, "descriptor job_ref differs from retained request identity")
    _require(descriptor["subject_ref"] == _subject("input_model", MEMBERS["input_model"]),
             "descriptor subject differs from requested input model")
    pins = _fields(descriptor["artifacts"], set(MEMBERS), "artifact roles")
    _require(pins == MEMBERS, "descriptor artifact roles differ from pinned historical members")
    root_text = _text(descriptor["evidence_root"], "evidence_root")
    _require("://" not in root_text and "\x00" not in root_text, "evidence_root must be a local path")
    root = Path(root_text)
    if not root.is_absolute():
        root = path.parent / root
    _no_symlinks(root)
    root = root.resolve(strict=True)
    _require(root.is_dir(), "evidence_root must be a directory")
    archive_ref = _fields(descriptor["source_archive"], {"path", "sha256", "bytes"}, "source archive")
    _require(archive_ref["sha256"] == ARCHIVE_SHA256 and archive_ref["bytes"] == ARCHIVE_BYTES,
             "only the pinned historical archive is supported")
    members = _members(_artifact(root, archive_ref, snapshots), pins)
    artifacts = {role: {"role": role, **copy.deepcopy(pin),
                        "archive": copy.deepcopy(archive_ref), "subject_ref": _subject(role, pin),
                        "source_subject_ref": f"artifact:{ARCHIVE_ID}#{pin['member']}"}
                 for role, pin in MEMBERS.items()}
    request = _request(members["request_transcript"], artifacts["request_transcript"])
    header = _header(members["output_model"], artifacts["output_model"])
    pair_ref = descriptor["pair_manifest"]
    if pair_ref is None:
        _require(descriptor["pair_unavailable_reason"] == "no_materialized_pair_manifest",
                 "missing pair manifest requires its explicit unavailability reason")
        pair = None
    else:
        _require(descriptor["pair_unavailable_reason"] is None, "a requested pair cannot also be unavailable")
        pair = _pair(root, pair_ref, artifacts, snapshots)
    missing = ["actual_argv", "actual_cwd", "effective_phil", "exit_status", "stdout", "stderr",
               "executable_identity", "recorded_execution_at", "matching_tool_result"]
    result = {
        "schema_version": "1", "import_id": descriptor["import_id"],
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "descriptor_sha256": _sha(raw), "descriptor_bytes": len(raw),
        "source_archive": copy.deepcopy(archive_ref), "artifacts": list(artifacts.values()),
        "job": {"job_ref": JOB_REF, "source_kind": SOURCE_KIND, "synthetic": False,
                "kind": "historical_refinement_request_with_retained_outputs",
                "state": "unknown_no_execution_receipt", "completed_execution": None,
                "upstream_job_id": None, "upstream_job_id_status": "not_retained",
                "program_requested": "phenix.refine", "execution_provenance": "incomplete"},
        "requested": request,
        "observed": {"retained_output_roles": ["output_model", "output_data"],
                     "producer_header_fields": header,
                     "reported_version": "1.21.2_5419",
                     "version_status": "producer_header_not_executable_attestation",
                     "execution": {key: None for key in missing}},
        "requested_vs_observed": "Requested parameters and retained output/header bytes are distinct evidence; neither proves actual execution or effective settings.",
        "unavailable_fields": [{"field": f"observed.execution.{name}",
                                "reason": "not_retained_in_supported_evidence"} for name in missing],
        "retained_evidence_verification": {"status": "archive_and_five_members_verified",
                                           "artifacts_verified": len(artifacts),
                                           "independent_scientific_validation": False,
                                           "execution_attested": False},
        "pair_manifest": copy.deepcopy(pair_ref), "pair_assessment": pair,
        "dates": {"recorded_execution_at": None, "status": "not_recorded_no_archive_date_inference"},
        "coverage": {"pair": "available" if pair is not None else "unavailable",
                     "pair_unavailable_reason": descriptor["pair_unavailable_reason"],
                     "datasets": "archive_identity_only_not_reflection_or_free_mask_validation",
                     "experimental_fit": "unavailable_not_measured",
                     "independent_cross_tool_agreement": "unavailable_no_second_implementation",
                     "quality_or_improvement_verdict": "unavailable_no_criterion_evaluated"},
        "assessment_verdict_status": "informational", "pass_criterion_bindings": [],
        "scientific_admission": "unchanged_no_readiness_or_refinement_benefit_claim",
    }
    for file_path, expected in snapshots.items():
        _require(_file_bytes(file_path) == expected, "admitted source changed during report assembly")
    json.dumps(result, allow_nan=False)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("descriptor", type=Path)
    args = parser.parse_args(argv)
    try:
        result = report_refinement_job(args.descriptor)
    except (JobEvidenceError, OSError) as exc:
        result = {"schema_version": "1", "status": "refused", "error_type": type(exc).__name__, "reason": str(exc)}
        print(json.dumps(result, indent=2, allow_nan=False))
        print("retained refinement refused: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
