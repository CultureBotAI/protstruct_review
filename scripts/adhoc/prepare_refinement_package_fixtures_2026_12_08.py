#!/usr/bin/env python3
"""Prepare explicit local fixtures for separate installed reporting acceptance.

This checkout-only preparation imports an existing owned test fixture. It is
not installed-package acceptance, native execution, or evidence of refinement
benefit. The later acceptance process must use its isolated installed interpreter
and these explicit descriptor paths. No provider or structural tool is launched.
"""

import sys

sys.dont_write_bytecode = True

import argparse
import hashlib
import importlib
import json
from pathlib import Path
import stat
import tempfile
import traceback
from unittest import mock
import zipfile


REPO_ROOT = Path(__file__).resolve().parents[2]
DESCRIPTOR = Path("data/examples/retained_refinement_job/onesar_iter1.json")
SOURCE_PATHS = (
    "scripts/adhoc/prepare_refinement_package_fixtures_2026_12_08.py",
    "scripts/test_phenix_refinement_capture.py",
    "scripts/phenix_refinement_capture.py",
    "scripts/retained_refinement_capture_job.py",
    "scripts/retained_refinement_job.py",
    DESCRIPTOR.as_posix(),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(raw):
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def read_regular(path, root):
    resolved = path.resolve(strict=True)
    require(not path.is_symlink() and resolved.is_relative_to(root),
            f"Source is a symlink or outside its declared root: {path}")
    require(stat.S_ISREG(path.stat().st_mode), f"Source is not regular: {path}")
    return path.read_bytes()


def save(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def pin(path, root):
    return {"path": path.relative_to(root).as_posix(), **identity(read_regular(path, root))}


def sources(root):
    return {relative: identity(read_regular(root / relative, root)) for relative in SOURCE_PATHS}


def pair_document(start, final, datasets, assessment_id):
    return {
        "schema_version": "1", "assessment_id": assessment_id,
        "selection": "all_supported_heavy_atoms", "start": start, "final": final,
        "datasets": datasets, "supplied_evidence": [], "reported_claims": [],
    }


def pair_row(relative, digest, kind, description=None):
    row = {"path": relative, "sha256": digest, "subject_ref": f"{kind}:sha256:{digest}"}
    if description is not None:
        row["description"] = description
    return row


def load_source_module(name, root):
    module = importlib.import_module(name)
    require(Path(module.__file__).resolve() == root / "scripts" / f"{name}.py",
            f"Preparation imported a different checkout module: {name}")
    return module


def prepare_capture(parent, fixture, capture, reader, *, incomplete):
    parent.mkdir()
    root = parent / "capture"
    fixture._fixture(root)
    if incomplete:
        native_path = root / "jobs/refine/native-result.json"
        native = fixture._read(native_path)
        native["native_returncode"] = 1
        fixture._write(native_path, native)
        fixture._reseal_inventory(root, derive=True)
    replay = capture.replay_capture(root)
    require(replay["evidence_origin"] == "owned_synthetic_fixture", "Fixture lost synthetic origin")
    require(replay["holds"] == capture.HOLDS, "Fixture changed scientific holds")
    require(replay["complete"] is (not incomplete), "Fixture completion state differs")
    require(replay["status"] == ("retained_incomplete_capture" if incomplete
                                  else "operational_capture_complete"), "Fixture status differs")
    require(replay["execution_evidence"]["native_returncode"] == (1 if incomplete else 0),
            "Fixture native status differs")
    source_manifest = pin(root / "manifest.json", parent)
    start = replay["inputs"]["starting_model"]
    descriptor = {
        "schema_version": "1", "import_id": f"owned-package-{'incomplete' if incomplete else 'complete'}",
        "source_kind": "phenix_refine_capture_v1", "evidence_root": ".",
        "source_manifest": source_manifest,
        "job_ref": f"retained:sha256:{source_manifest['sha256']}#phenix-refine",
        "subject_ref": f"pdb:sha256:{start['sha256']}",
        "pair_manifest": None, "pair_unavailable_reason": "capture_incomplete" if incomplete else None,
    }
    if not incomplete:
        final = replay["outputs"]["roles"]["final_model"]
        data_input = replay["inputs"]["original_data"]
        data_output = replay["outputs"]["roles"]["combined_reflection_export"]

        def bound_row(role, kind, description=None):
            raw = read_regular(root / role["artifact"], root)
            require(identity(raw) == {"sha256": role["sha256"], "bytes": role["bytes"]},
                    "Capture role differs from retained bytes")
            return pair_row("capture/" + role["artifact"], role["sha256"], kind, description)

        save(parent / "pair.json", pair_document(
            bound_row(start, "pdb"), bound_row(final, "pdb"),
            [bound_row(data_input, "data", "Owned original-data fixture"),
             bound_row(data_output, "data", "Owned combined-reflection export fixture")],
            "owned-package-refinement-pair",
        ))
        descriptor["pair_manifest"] = pin(parent / "pair.json", parent)
    save(parent / "descriptor.json", descriptor)
    report = reader.report_capture_job(parent / "descriptor.json")
    require(report["source_kind"] == "phenix_refine_capture_v1", "Capture report source kind differs")
    require(report["capture_report"] == replay, "Capture reader changed replay evidence")
    require(report["assessment_verdict_status"] == "informational", "Capture report promoted a verdict")
    require(report["pass_criterion_bindings"] == [], "Capture report added criterion bindings")
    if incomplete:
        require(report["pair_assessment"] is None, "Incomplete fixture acquired a pair")
        require(report["coverage"]["pair"] == "unavailable"
                and report["coverage"]["pair_unavailable_reason"] == "capture_incomplete",
                "Incomplete fixture lost its unavailable-pair reason")
    else:
        require(isinstance(report["pair_assessment"], dict) and report["pair_assessment"],
                "Complete owned fixture has no pair report")
        require(report["coverage"]["pair"] == "available", "Complete fixture pair is unavailable")
    save(parent / "preparation-sanity-report.json", report)
    return pin(parent / "descriptor.json", parent.parent)


def prepare_history(parent, source, historical, original_descriptor):
    parent.mkdir()
    descriptor = json.loads(json.dumps(original_descriptor))
    archive_path = source / descriptor["source_archive"]["path"]
    archive_raw = read_regular(archive_path, source)
    archive_pin = {"sha256": historical.ARCHIVE_SHA256, "bytes": historical.ARCHIVE_BYTES}
    require(identity(archive_raw) == archive_pin, "Historical archive differs from the fixed reader identity")
    require(descriptor["source_archive"]["sha256"] == archive_pin["sha256"]
            and descriptor["source_archive"]["bytes"] == archive_pin["bytes"],
            "Historical descriptor and archive identity disagree")
    require(descriptor["artifacts"] == historical.MEMBERS, "Historical descriptor member identities differ")
    with (parent / "archive.zip").open("xb") as stream:
        stream.write(archive_raw)
    require(read_regular(parent / "archive.zip", parent) == archive_raw, "Historical archive copy changed")
    outputs = {
        "input_model": "input_model.pdb", "input_data": "input_data.mtz",
        "output_model": "output_model.pdb", "output_data": "output_data.mtz",
    }
    with zipfile.ZipFile(parent / "archive.zip") as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "Historical archive has duplicate member names")
        for role, destination in outputs.items():
            expected = historical.MEMBERS[role]
            entry = archive.getinfo(expected["member"])
            mode = stat.S_IFMT(entry.external_attr >> 16)
            require(mode in (0, stat.S_IFREG) and not entry.flag_bits & 1,
                    f"Historical member is nonregular or encrypted: {role}")
            require(entry.file_size == expected["bytes"], f"Historical member size differs: {role}")
            raw = archive.read(entry)
            require(identity(raw) == {"sha256": expected["sha256"], "bytes": expected["bytes"]},
                    f"Historical member bytes differ: {role}")
            with (parent / destination).open("xb") as stream:
                stream.write(raw)
            require(read_regular(parent / destination, parent) == raw, f"Historical materialization differs: {role}")
    save(parent / "pair.json", pair_document(
        pair_row(outputs["input_model"], historical.MEMBERS["input_model"]["sha256"], "pdb"),
        pair_row(outputs["output_model"], historical.MEMBERS["output_model"]["sha256"], "pdb"),
        [pair_row(outputs["input_data"], historical.MEMBERS["input_data"]["sha256"], "data",
                  "Archived iter1 input reflections"),
         pair_row(outputs["output_data"], historical.MEMBERS["output_data"]["sha256"], "data",
                  "Archived iter1 output reflections")],
        "historical-onesar-iter1-materialized-pair",
    ))
    descriptor["evidence_root"] = "."
    descriptor["source_archive"]["path"] = "archive.zip"
    descriptor["pair_manifest"] = pin(parent / "pair.json", parent)
    descriptor["pair_unavailable_reason"] = None
    save(parent / "descriptor.json", descriptor)
    report = historical.report_refinement_job(parent / "descriptor.json")
    job = report["job"]
    require(job["source_kind"] == "onesar_iter1_archive_v1"
            and job["state"] == "unknown_no_execution_receipt"
            and job["completed_execution"] is None and job["execution_provenance"] == "incomplete"
            and job["synthetic"] is False, "Historical import promoted execution or changed identity")
    verification = report["retained_evidence_verification"]
    require(verification["status"] == "archive_and_five_members_verified"
            and verification["artifacts_verified"] == 5
            and verification["independent_scientific_validation"] is False
            and verification["execution_attested"] is False, "Historical archive verification differs")
    require(report["assessment_verdict_status"] == "informational"
            and report["pass_criterion_bindings"] == [], "Historical report promoted a verdict")
    require(isinstance(report["pair_assessment"], dict) and report["pair_assessment"]
            and report["coverage"]["pair"] == "available", "Historical materialized pair is unavailable")
    save(parent / "preparation-sanity-report.json", report)
    require(identity(read_regular(archive_path, source)) == archive_pin, "Original archive changed during preparation")
    require(identity(read_regular(parent / "archive.zip", parent)) == archive_pin, "Archive copy changed during preparation")
    return pin(parent / "descriptor.json", parent.parent), archive_pin


def prepare(source_root, output_dir):
    source = source_root.resolve(strict=True)
    require(source == REPO_ROOT, "Preparation must use the explicit owning checkout")
    output = output_dir.absolute()
    require(not output.exists() and not output.is_symlink(), "Output destination already exists")
    require(output.parent.resolve(strict=True) == output.parent, "Output parent must be an existing physical directory")
    require(not output.is_relative_to(source), "Preparation output must be outside the source checkout")
    temporary_roots = {Path("/tmp").resolve(), Path("/private/tmp"), Path(tempfile.gettempdir()).resolve()}
    require(not any(output.is_relative_to(root) for root in temporary_roots), "Durable preparation output must not be temporary")
    output.mkdir()
    try:
        before = sources(source)
        save(output / "sources-before.json", before)
        sys.path.insert(0, str(source / "scripts"))
        with mock.patch("subprocess.Popen", side_effect=RuntimeError("External execution is forbidden in fixture preparation")) as launches:
            fixture = load_source_module("test_phenix_refinement_capture", source)
            capture = load_source_module("phenix_refinement_capture", source)
            reader = load_source_module("retained_refinement_capture_job", source)
            historical = load_source_module("retained_refinement_job", source)
            descriptor = json.loads(read_regular(source / DESCRIPTOR, source))
            complete = prepare_capture(output / "complete", fixture, capture, reader, incomplete=False)
            incomplete = prepare_capture(output / "incomplete", fixture, capture, reader, incomplete=True)
            history, archive_pin = prepare_history(output / "historical", source, historical, descriptor)
            require(launches.call_count == 0, "Fixture preparation attempted an external process")
        after = sources(source)
        save(output / "sources-after.json", after)
        require(after == before, "Preparation source bytes changed")
        receipt = {
            "schema_version": 1, "status": "prepared",
            "scope": "checkout-only fixture preparation; not installed acceptance",
            "source_root": str(source), "output_root": str(output),
            "sources_before": before, "sources_after": after,
            "source_hashes_unchanged": True, "historical_archive_before_after": archive_pin,
            "descriptors": {"historical": history, "complete": complete, "incomplete": incomplete},
            "owned_capture_origin": "owned_synthetic_fixture",
            "historical_execution_state": "unknown_no_execution_receipt",
            "native_execution_performed": False, "installed_acceptance_performed": False,
            "external_process_attempts": 0, "scientific_holds": capture.HOLDS,
        }
        save(output / "preparation.json", receipt)
        return receipt
    except Exception as exc:
        save(output / "failure.json", {"status": "preparation_failed", "type": type(exc).__name__,
                                      "reason": str(exc), "traceback": traceback.format_exc(),
                                      "installed_acceptance_performed": False})
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = prepare(args.source_root, args.output_dir)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"fixture preparation refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(receipt["descriptors"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
