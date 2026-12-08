#!/usr/bin/env python3
"""Task 8300, 2026-12-08: retain four bounded job-import examples once.

Owned arithmetic fixtures are fabricated, including their reported scores.
The two real descriptors read immutable T05 attempts 04 and 01 in this checkout.
Only the existing offline replay and coordinate pair assessment are called.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from retained_phenix_job import (  # noqa: E402
    COMPLETE_T05_MANIFEST, PRE_PHENIX_FAILURE_MANIFEST, START_SHA256,
    JobEvidenceError, _file_bytes, _no_symlinks, report_retained_job,
)


def _write(path: Path, raw: bytes) -> None:
    with path.open("xb") as handle:
        handle.write(raw)


def _write_json(path: Path, value: dict) -> None:
    _write(path, (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8"))


def _reference(root: Path, name: str) -> dict:
    raw = _file_bytes(root / name)
    return {"path": name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def _model(root: Path, name: str, role: str, kind: str = "pdb") -> dict:
    reference = _reference(root, name)
    return {**reference, "subject_ref": f"{kind}:sha256:{reference['sha256']}", "role": role}


def _synthetic_pdb(changed: bool) -> str:
    """Four noncollinear C-alpha atoms and oxygen-only waters; no real protein."""
    rows = [("ATOM", "CA", "ALA", 1, (0., 0., 0.), "C"),
            ("ATOM", "CA", "GLY", 2, (3., 0., 0.), "C"),
            ("ATOM", "CA", "SER", 3, (0., 3., 0.), "C"),
            ("ATOM", "CA", "VAL", 4, (0., 0., 3.5 if changed else 3.), "C"),
            ("HETATM", "O", "HOH", 10, (8., 0., 0.), "O")]
    if changed:
        rows.append(("HETATM", "O", "HOH", 11, (9., 0., 0.), "O"))
    lines = ["REMARK Owned retained-job arithmetic fixture; not a deposition or PHENIX output."]
    for serial, (record, atom, residue, number, xyz, element) in enumerate(rows, 1):
        x, y, z = xyz
        lines.append(f"{record:<6}{serial:5d} {atom:^4} {residue:>3} A{number:4d}    "
                     f"{x:8.3f}{y:8.3f}{z:8.3f}{1.:6.2f}{20.:6.2f}          {element:>2}  ")
    return "\n".join(lines) + "\nEND\n"


def _owned_fixture(root: Path, *, failed: bool) -> Path:
    """Write one known source format in a new directory; used by focused tests."""
    root.mkdir()
    _write(root / "start.pdb", _synthetic_pdb(False).encode("ascii"))
    start = _model(root, "start.pdb", "input")
    outputs, datasets, results, supplied, claims = [], [], [], [], []
    if not failed:
        _write(root / "final.pdb", _synthetic_pdb(True).encode("ascii"))
        final = _model(root, "final.pdb", "final")
        outputs.append(final)
        _write(root / "synthetic-data.txt", b"Owned opaque dataset context; not measured diffraction data.\n")
        datasets.append(_model(root, "synthetic-data.txt", "input_data", "data"))
        claim = {"synthetic": True, "name": "fabricated_score", "value": 999,
                 "unit": "arbitrary_fixture_units", "subject_ref": final["subject_ref"],
                 "meaning": "Fabricated context unrelated to coordinate change; PHENIX did not execute."}
        _write_json(root / "reported.json", claim)
        evidence = _reference(root, "reported.json")
        results.append({key: claim[key] for key in ("name", "value", "unit", "subject_ref")})
        results[0]["evidence"] = evidence
        supplied.append({"path": evidence["path"], "sha256": evidence["sha256"],
                         "subject_ref": final["subject_ref"], "description": claim["meaning"]})
        claims.append({"subject_ref": final["subject_ref"], "text": "Fabricated score 999; not a measurement.",
                       "evidence_refs": [evidence["path"]]})
        pair = {"schema_version": "1", "assessment_id": "owned-retained-job-pair",
                "selection": "all_supported_heavy_atoms",
                "start": {key: start[key] for key in ("path", "sha256", "subject_ref")},
                "final": {key: final[key] for key in ("path", "sha256", "subject_ref")},
                "datasets": [{**{key: row[key] for key in ("path", "sha256", "subject_ref")},
                              "description": "Owned opaque context, not an experimental measurement."}
                             for row in datasets], "supplied_evidence": supplied, "reported_claims": claims}
        _write_json(root / "pair.json", pair)
    source = {"schema_version": "1", "synthetic": True,
              "job_id": "owned-failed" if failed else "owned-success", "job_kind": "refinement",
              "program": "owned.synthetic_job", "state": "failed" if failed else "complete",
              "input_models": [start], "output_models": outputs, "datasets": datasets,
              "command": {"recorded_argv": ["owned_fixture_not_executed", start["path"]] +
                          [row["path"] for row in outputs + datasets], "executed": False},
              "tool": {"reported_version": "owned_fixture_v1", "identity_scope": "owned_synthetic_no_execution"},
              "reported_results": results,
              "failure": {"type": "OwnedFixtureFailure", "message": "Fabricated failed job; no final model admitted."}
                         if failed else None}
    _write_json(root / "source.json", source)
    descriptor = {"schema_version": "1", "import_id": source["job_id"],
                  "source_kind": "owned_synthetic_v1", "evidence_root": ".",
                  "source_manifest": _reference(root, "source.json"), "job_ref": "fixture:" + source["job_id"],
                  "subject_ref": start["subject_ref"],
                  "pair_manifest": None if failed else _reference(root, "pair.json"),
                  "pair_unavailable_reason": "failed_job_no_admitted_final" if failed else None}
    _write_json(root / "descriptor.json", descriptor)
    return root / "descriptor.json"


def _native_descriptor(root: Path, *, complete: bool) -> Path:
    root.mkdir()
    attempt = "04" if complete else "01"
    native = REPO_ROOT / ("data/coscientists/openscientist/"
                         "retained_1sar_t05_population_2026_12_06_attempt" + attempt)
    reference = _reference(native, "manifest.json")
    expected = COMPLETE_T05_MANIFEST if complete else PRE_PHENIX_FAILURE_MANIFEST
    if reference["sha256"] != expected:
        raise JobEvidenceError("retained native manifest differs from the approved source pin")
    descriptor = {"schema_version": "1", "import_id": "retained-start-attempt" + attempt,
                  "source_kind": "onesar_t05_capture_v1", "evidence_root": os.path.relpath(native, root),
                  "source_manifest": reference, "job_ref": "retained:sha256:" + expected + "#phenix-stock",
                  "subject_ref": "pdb:sha256:" + START_SHA256, "pair_manifest": None,
                  "pair_unavailable_reason": "validation_only" if complete else "failed_job_no_admitted_final"}
    _write_json(root / "descriptor.json", descriptor)
    return root / "descriptor.json"


def build_example(output: Path) -> dict:
    """Write once to a fresh, empty local directory and return output-relative paths.

    Return keys: owned_success, owned_failed, native_start, native_not_started.
    Each value is {"descriptor": relative_json_path, "report": relative_json_path}.
    A failed build retains partial evidence and failure.json; it cannot be rerun
    into the same destination. The caller chooses the actual execution-date path.
    """
    output = Path(output).absolute()
    _no_symlinks(output.parent)
    if output.exists():
        _no_symlinks(output)
        if not output.is_dir() or any(output.iterdir()):
            raise JobEvidenceError("example output must be a fresh empty directory")
    else:
        output.mkdir()
    output = output.resolve(strict=True)
    try:
        descriptors = {
            "owned_success": _owned_fixture(output / "owned-success", failed=False),
            "owned_failed": _owned_fixture(output / "owned-failed", failed=True),
            "native_start": _native_descriptor(output / "native-start", complete=True),
            "native_not_started": _native_descriptor(output / "native-not-started", complete=False),
        }
        examples = {}
        for key, descriptor in descriptors.items():
            report_path = descriptor.parent / "report.json"
            _write_json(report_path, report_retained_job(descriptor))
            examples[key] = {"descriptor": descriptor.relative_to(output).as_posix(),
                             "report": report_path.relative_to(output).as_posix()}
        _write_json(output / "index.json", {
            "schema_version": "1", "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "generator": "scripts/adhoc/retained_phenix_job_example_2026_12_08.py",
            "generator_sha256": hashlib.sha256(_file_bytes(Path(__file__).resolve())).hexdigest(),
            "examples": examples, "status": "informational_evidence_exchange_examples",
            "native_execution": False, "pass_criterion_bindings": [],
        })
        _write(output / "README.md", (
            "# Retained job import examples\n\n"
            "Owned success/failure jobs and score 999 are fabricated. Coordinate observations come "
            "from the actual pair API; the opaque dataset supplies context only. Native START "
            "attempt04 is retained PHENIX validation/preparation: its prepared PDB is an intermediate, "
            "with no refinement final or pair. Attempt01 stopped before PHENIX launch. Its parent "
            "diagnostic failed; PHENIX is not_started.\n\n"
            "Descriptors refer to immutable historical sources. Reports use the existing offline "
            "T05 replay; no native tool runs. Native-reported values remain job claims, not "
            "independent measurements. All scientific holds and unavailable coverage remain. "
            "index.json records the actual generation time, helper hash and relative output paths.\n"
        ).encode("utf-8"))
        return examples
    except Exception as exc:
        _write_json(output / "failure.json", {"status": "failed_example_build", "error_type": type(exc).__name__,
                                               "reason": str(exc), "partial_evidence_retained": True})
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = build_example(args.output_dir)
    except (JobEvidenceError, OSError) as exc:
        print("retained job example refused: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
