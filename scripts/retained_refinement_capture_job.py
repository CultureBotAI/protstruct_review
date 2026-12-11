#!/usr/bin/env python3
"""Read a retained PHENIX refinement capture through the informational job API.

The descriptor and optional pair manifest live outside the immutable capture
directory. The manifest digest identifies a record; admission also replays every
retained capture check. Historical installation paths are never opened here.
An operationally complete capture is not an independent refinement-benefit
measurement, agent-client attestation, or release of scientific readiness holds.
"""

from __future__ import annotations

import copy
import datetime as dt
import json
from pathlib import Path

if __package__:
    from . import phenix_refinement_capture as capture
    from .retained_phenix_job import (
        JobEvidenceError, _artifact, _fields, _file_bytes, _json, _no_symlinks,
        _relative, _require, _rows, _sha, _snapshot, _text,
    )
else:
    import phenix_refinement_capture as capture
    from retained_phenix_job import (
        JobEvidenceError, _artifact, _fields, _file_bytes, _json, _no_symlinks,
        _relative, _require, _rows, _sha, _snapshot, _text,
    )


SOURCE_KIND = "phenix_refine_capture_v1"
DESCRIPTOR_FIELDS = {
    "schema_version", "import_id", "source_kind", "evidence_root",
    "source_manifest", "job_ref", "subject_ref", "pair_manifest",
    "pair_unavailable_reason",
}
PAIR_ABSENCE_COMPLETE = "no_separately_verified_pair_manifest"
PAIR_ABSENCE_INCOMPLETE = "capture_incomplete"


def _outside_capture(path: Path, capture_root: Path, label: str) -> None:
    _require(not path.is_relative_to(capture_root), f"{label} must be outside the immutable capture directory")


def _role(root, pin, snapshots, kind):
    _fields(pin, {"artifact", "sha256", "bytes"}, "capture artifact pin")
    reference = {"path": pin["artifact"], "sha256": pin["sha256"], "bytes": pin["bytes"]}
    raw = _artifact(root, reference, snapshots)
    return {"pin": copy.deepcopy(pin), "path": root.joinpath(*_relative(pin["artifact"]).parts),
            "raw": raw, "subject_ref": f"{kind}:sha256:{_sha(raw)}"}


def _source_roles(root, report, snapshots):
    inputs = _fields(report["inputs"], {"starting_model", "original_data"}, "capture input roles")
    roles = {
        "input_model": _role(root, inputs["starting_model"], snapshots, "pdb"),
        "input_data": _role(root, inputs["original_data"], snapshots, "data"),
    }
    output_roles = report["outputs"]["roles"]
    _require(type(output_roles) is dict, "capture output roles must be a mapping")
    for role, pin in output_roles.items():
        _require(role in {
            "final_model", "combined_reflection_export", "initial_effective_parameters",
            "continuation_parameters",
        }, "unsupported capture output role")
        kind = "pdb" if role == "final_model" else "data" if role == "combined_reflection_export" else "artifact"
        bound = _role(root, pin, snapshots, kind)
        if role == "final_model":
            roles["output_model"] = bound
        elif role == "combined_reflection_export":
            roles["output_data"] = bound
    return roles


def _implementation_sources(names, snapshots):
    """Snapshot direct reader/pair entry points, not loaded runtime images."""
    result = {}
    for name in names:
        raw = _snapshot(Path(__file__).with_name(name), snapshots)
        result[name] = {"sha256": _sha(raw), "bytes": len(raw)}
    return result


def _pair(root, reference, roles, snapshots, implementations):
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
        _require(manifest.get(field, []) == [], "capture pair context must come from retained source roles")
    datasets = _rows(manifest["datasets"], "pair datasets")
    _require(len(datasets) == 2, "pair must retain original and combined-output dataset roles in order")
    selected = [
        ("input_model", manifest["start"]), ("output_model", manifest["final"]),
        ("input_data", datasets[0]), ("output_data", datasets[1]),
    ]
    base = root.joinpath(*_relative(reference["path"]).parts).parent
    for role, declared in selected:
        _require(role in roles, f"capture has no admitted pair role: {role}")
        required_row = {"path", "sha256", "subject_ref"}
        if role.endswith("data"):
            required_row.add("description")
        _require(type(declared) is dict and required_row <= declared.keys() <= required_row | {"description"},
                 "pair artifact fields differ")
        expected = roles[role]
        _require(declared["sha256"] == expected["pin"]["sha256"]
                 and declared["subject_ref"] == expected["subject_ref"],
                 f"pair {role} does not join captured role")
        pair_path = base.joinpath(*_relative(declared["path"]).parts)
        _require(pair_path == expected["path"], f"pair {role} path does not name captured role")
        bound = _snapshot(pair_path, snapshots)
        _require(bound == expected["raw"], f"materialized pair {role} differs from retained capture")
    implementations.update(_implementation_sources(
        ("assess_pair.py", "assess_refinement.py", "audit_1sar_retained_evidence.py"), snapshots))
    try:
        report = assess_manifest(root.joinpath(*_relative(reference["path"]).parts))
    except (ValueError, OSError, UnicodeError) as exc:
        raise JobEvidenceError(f"requested pair refused: {exc}") from exc
    _require(report["manifest_sha256"] == reference["sha256"] and report["manifest"] == manifest,
             "pair report differs from admitted manifest")
    returned = [report["inputs"]["start"], report["inputs"]["final"], *report["datasets"]]
    _require(len(returned) == len(selected), "pair report lost artifact roles")
    for actual, (role, declared) in zip(returned, selected):
        _require(all(actual[key] == declared[key] for key in ("path", "sha256", "subject_ref"))
                 and actual["size_bytes"] == len(roles[role]["raw"]),
                 "pair report artifact identity differs")
    return report


def report_capture_job(descriptor_path: Path) -> dict:
    """Replay stable local capture bytes and optionally assess their exact pair.

    A valid failed/incomplete capture remains an informational report. A
    contradictory descriptor, changed artifact or unsupported attachment is a
    refusal. Direct source-file snapshots are not runtime-image attestation.
    """
    snapshots = {}
    path = Path(descriptor_path).absolute()
    raw = _snapshot(path, snapshots)
    descriptor = _fields(_json(raw), DESCRIPTOR_FIELDS, "capture descriptor")
    _require(descriptor["schema_version"] == "1" and descriptor["source_kind"] == SOURCE_KIND,
             "unsupported capture descriptor schema or source_kind")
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
    manifest_raw = _artifact(root, reference, snapshots)
    manifest_path = root.joinpath(*_relative(reference["path"]).parts)
    _require(manifest_path.name == "manifest.json", "capture source must name its retained manifest.json")
    capture_root = manifest_path.parent
    _outside_capture(path.resolve(strict=True), capture_root, "descriptor")
    pair_ref = descriptor["pair_manifest"]
    if pair_ref is not None:
        _fields(pair_ref, {"path", "sha256", "bytes"}, "pair manifest reference")
        pair_path = root.joinpath(*_relative(pair_ref["path"]).parts)
        _outside_capture(pair_path, capture_root, "pair manifest")
    _require(descriptor["job_ref"] == f"retained:sha256:{_sha(manifest_raw)}#phenix-refine",
             "descriptor job_ref differs from the capture manifest identity")
    implementations = _implementation_sources(
        ("retained_refinement_capture_job.py", "phenix_refinement_capture.py", "retained_phenix_job.py"), snapshots)
    try:
        captured = capture.replay_capture(capture_root)
    except capture.CaptureError as exc:
        raise JobEvidenceError(f"retained capture refused: {exc}") from exc
    _require(captured.get("source_kind") == SOURCE_KIND and captured.get("subject") == "1SAR"
             and type(captured.get("complete")) is bool,
             "unsupported replayed capture identity")
    roles = _source_roles(capture_root, captured, snapshots)
    _require(descriptor["subject_ref"] == roles["input_model"]["subject_ref"],
             "descriptor subject differs from captured starting model")
    if pair_ref is None:
        expected_reason = PAIR_ABSENCE_COMPLETE if captured["complete"] else PAIR_ABSENCE_INCOMPLETE
        _require(descriptor["pair_unavailable_reason"] == expected_reason,
                 "pair absence reason differs from capture completion state")
        pair = None
    else:
        _require(descriptor["pair_unavailable_reason"] is None, "a pair cannot also be unavailable")
        _require(captured["complete"], "an incomplete capture has no admitted final pair")
        pair = _pair(root, pair_ref, roles, snapshots, implementations)
    for file_path, expected in snapshots.items():
        _require(_file_bytes(file_path) == expected, "admitted source changed during capture report assembly")
    result = {
        "schema_version": "1", "import_id": descriptor["import_id"],
        "source_kind": SOURCE_KIND, "job_ref": descriptor["job_ref"],
        "subject_ref": descriptor["subject_ref"],
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "descriptor_sha256": _sha(raw), "descriptor_bytes": len(raw),
        "source_manifest": copy.deepcopy(reference), "capture_report": captured,
        "pair_manifest": copy.deepcopy(pair_ref), "pair_assessment": pair,
        "coverage": {
            "pair": "available" if pair is not None else "unavailable",
            "pair_unavailable_reason": descriptor["pair_unavailable_reason"],
            "quality_or_improvement_verdict": "unavailable_no_criterion_evaluated",
            "agent_host_interoperability": "unavailable_no_agent_client_executed",
        },
        "implementation_sources": implementations,
        "implementation_source_scope": "direct_reader_and_pair_entrypoints_not_runtime_attestation",
        "assessment_verdict_status": "informational", "pass_criterion_bindings": [],
    }
    json.dumps(result, allow_nan=False)
    try:
        final_inventory = capture._inventory(capture_root)
    except (capture.CaptureError, OSError) as exc:
        raise JobEvidenceError("capture inventory changed during report assembly") from exc
    _require(final_inventory == _json(manifest_raw)["artifacts"],
             "capture inventory changed during report assembly")
    return result
