#!/usr/bin/env python3
"""Read-only DQ01 availability inventory for the retained 23 development exclusions.

Inspect only documented cache filenames and pinned repository/archive bytes.
No download, native program, numerical measurement, archive extraction or
scientific admission occurs. Write one fresh inventory directory; missing or
mismatched inputs are retained observations, not a successful-ready bundle.
"""
from __future__ import annotations

import argparse
from collections import Counter
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[2]
BASE_COMMIT = "638682d7ce0ffba622a2ebf2bf8f7639fa9d2178"
DEV_PATH = "ref/research/data/phenix_stage2_2026-11-16/dev_exclusions.json"
ENROLLED_PATH = "ref/research/data/negative_control_round2_enrolled.json"
SOURCE_PINS = {
    DEV_PATH: "ca80710ef938cfea4ffdc3af5a499d41aa61be70dc180f0b33589ffc3f0e9387",
    ENROLLED_PATH: "02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da",
    "scripts/bench_negative_control.py": "33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa",
    "scripts/screen_round1.py": "2174ee00f8abba906cd1b6308198514625d7bd7f3f2509a76745308e71cac046",
    "scripts/gold_mask.py": "958d65f9baf59a96a0e193bda4ede68a7b9dcb320faae2193e9dd87b29b6fbc6",
}
CACHE_SUFFIXES = {"model": ".pdb", "mtz": ".mtz", "cif": ".cif",
                  "validation_xml": "_validation.xml"}
READINESS = {
    "execution_ready_input_bundle": False,
    "development_frozen": False,
    "held_out_enrolled": False,
    "frozen_result_free": False,
    "execution_authorized": False,
    "outcomes_included": False,
    "selected_identifier": None,
    "actual_outcomes": [],
    "pass_criterion_bindings": [],
    "refmac_followup": "held",
}


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _parent_status(path: Path) -> str:
    """Observe the requested directory without following any symlink component."""
    for part in reversed((path, *path.parents)):
        try:
            info = part.lstat()
        except FileNotFoundError:
            return "missing"
        except OSError:
            return "unreadable"
        if stat.S_ISLNK(info.st_mode):
            return "symlink_not_followed"
        if not stat.S_ISDIR(info.st_mode):
            return "not_directory"
    return "directory"


def observe_file(path: Path, expected_sha256: str) -> tuple[dict, bytes | None]:
    """Hash one observed regular file; refuse symlinks and changed read snapshots."""
    observation = {"expected_sha256": expected_sha256, "observed_sha256": None,
                   "bytes": None, "status": "not_checked"}
    parent_status = _parent_status(path.parent)
    if parent_status != "directory":
        observation.update(status="missing" if parent_status == "missing" else "not_checked",
                           reason="parent_" + parent_status)
        return observation, None
    try:
        before = path.lstat()
        if stat.S_ISLNK(before.st_mode):
            return {**observation, "status": "symlink_not_followed"}, None
        if not stat.S_ISREG(before.st_mode):
            return {**observation, "status": "not_regular"}, None
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as handle:
            opened = os.fstat(handle.fileno())
            if not stat.S_ISREG(opened.st_mode):
                return {**observation, "status": "not_regular"}, None
            raw = handle.read()
            after = os.fstat(handle.fileno())
        final = path.lstat()
    except FileNotFoundError:
        return {**observation, "status": "missing"}, None
    except OSError as exc:
        return {**observation, "status": "unreadable", "error_type": type(exc).__name__}, None
    def identity(item):
        return item.st_dev, item.st_ino, item.st_size, item.st_mtime_ns, item.st_ctime_ns
    if not (identity(before) == identity(opened) == identity(after) == identity(final)):
        return {**observation, "status": "changed_during_read"}, None
    observed = digest(raw)
    return {**observation, "status": "byte_match" if observed == expected_sha256 else "hash_mismatch",
            "observed_sha256": observed, "bytes": len(raw)}, raw


def _source_bytes(root: Path, relative: str, expected: str) -> bytes:
    observation, raw = observe_file(root / relative, expected)
    if observation["status"] != "byte_match" or raw is None:
        raise ValueError(f"pinned source unavailable or changed: {relative}: {observation['status']}")
    return raw


def _cache_label(cache_root: Path, repo_root: Path) -> str:
    for prefix, token in ((repo_root, "REPO_ROOT"), (Path.home(), "HOME")):
        try:
            return token + "/" + cache_root.relative_to(prefix).as_posix()
        except ValueError:
            pass
    return "EXPLICIT_CACHE_ROOT"


def inventory_controls(rows: list[dict], cache_root: Path) -> list[dict]:
    """Exact known filename probes include ignored files; no recursive search."""
    controls = []
    for row in rows:
        accession = row["pdb_id"]
        files = []
        for role, suffix in CACHE_SUFFIXES.items():
            filename = accession.lower() + suffix
            observed, _ = observe_file(cache_root / filename, row["input_hashes"][role])
            files.append({"role": role, "path": "CACHE_ROOT/" + filename, **observed,
                          "semantic_role": ("deposited_structural_mmcif_not_ligand_restraint_cif"
                                            if role == "cif" else role)})
        controls.append({
            "pdb_id": accession, "source_authority": "source_attested_expected_hashes",
            "source_pointer": row["source_pointer"], "files": files,
            "recorded_array_selection": row["array_selection"],
            "observed_array_selection": None, "free_value": None, "valid_flag_values": None,
            "reflection_semantics_status": "not_inspected_no_arrays_or_flags_inferred",
            "shared_ligand_restraints": "unavailable_no_retained_binding",
            "execution_ready_input_bundle": False,
        })
    return controls


def inventory_onesar(block: dict, repo_root: Path) -> dict:
    """Read pinned ZIP bytes in memory; preserve six distinct subject roles."""
    archive_spec = block["artifact_archive"]
    archive_path = archive_spec["archive_path"]
    archive, raw = observe_file(repo_root / archive_path, archive_spec["archive_sha256"])
    archive["path"] = archive_path
    member_bytes: dict[str, bytes] = {}
    archive_error = None
    if archive["status"] == "byte_match" and raw is not None:
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as handle:
                names = handle.namelist()
                if len(set(names)) != len(names):
                    raise ValueError("duplicate archive member names")
                for subject in block["retained_subjects"]:
                    if subject["carrier_kind"] == "archive_member":
                        member = subject["archive_member"]
                        if member in names:
                            member_bytes[member] = handle.read(member)
                if "data/1sar_round7.pdb" in names:
                    raise ValueError("unexpected Round 7 member in pinned archive")
        except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as exc:
            archive_error = str(exc)
            member_bytes.clear()
    subjects = []
    for subject in block["retained_subjects"]:
        expected = subject["sha256"]
        if subject["carrier_kind"] == "repository_file":
            observation, _ = observe_file(repo_root / subject["path"], expected)
            location = subject["path"]
        else:
            member = subject["archive_member"]
            location = archive_path + "#" + member
            if member in member_bytes:
                payload = member_bytes[member]
                actual = digest(payload)
                observation = {"status": "byte_match" if actual == expected else "hash_mismatch",
                               "expected_sha256": expected, "observed_sha256": actual,
                               "bytes": len(payload)}
            else:
                observation = {"status": "not_checked", "expected_sha256": expected,
                               "observed_sha256": None, "bytes": None,
                               "reason": "archive_not_admitted_or_member_unavailable"}
        subjects.append({"subject_id": subject["subject_id"], "role": subject["role"],
                         "subject_ref": subject["subject_ref"], "carrier_kind": subject["carrier_kind"],
                         "path": location, **observation, "execution_ready_input_bundle": False})
    return {"pdb_id": "1SAR", "archive": archive, "archive_read_error": archive_error,
            "subjects": subjects, "extracted_to_disk": False,
            "source_record_round7_status": block["round7_status"],
            "observed_round7_status": ("absent_from_verified_archive"
                                       if archive["status"] == "byte_match" and archive_error is None
                                       else "not_checked"),
            "reflection_semantics_status": "not_inspected_no_arrays_or_flags_inferred",
            "free_value": None, "valid_flag_values": None,
            "shared_ligand_restraints": "unavailable_no_retained_binding",
            "execution_ready_input_bundle": False}


def build_inventory(repo_root: Path, cache_root: Path) -> dict:
    """Bind source snapshots and report only bytes observed in the bounded scope."""
    repo_root = repo_root.absolute()
    cache_root = cache_root.expanduser().absolute()
    sources = {path: _source_bytes(repo_root, path, expected)
               for path, expected in SOURCE_PINS.items()}
    development = json.loads(sources[DEV_PATH])
    enrolled = json.loads(sources[ENROLLED_PATH])
    by_id = {row["pdb_id"]: row for row in enrolled["entries"]}
    controls = development["round2_negative_controls"]
    if (len(controls) != 22 or len(by_id) != 22
            or len(set(development["excluded_accessions"])) != 23
            or set(development["excluded_accessions"]) != set(by_id) | {"1SAR"}):
        raise ValueError("pinned development population is not the selected 22 plus 1 accessions")
    for row in controls:
        source = by_id[row["pdb_id"]]
        if row["input_hashes"] != source["input_hashes"] or row["array_selection"] != source["array_selection"]:
            raise ValueError("development row disagrees with retained enrollment source")
    observed_controls = inventory_controls(controls, cache_root)
    onesar = inventory_onesar(development["onesar_exclusion"], repo_root)
    status_counts = Counter(item["status"] for row in observed_controls for item in row["files"])
    result = {
        "schema": "development_input_availability_inventory_2026_12_08",
        "observed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source_base_commit": BASE_COMMIT,
        "helper": {"path": "scripts/adhoc/development_input_inventory_2026_12_08.py",
                   "sha256": digest(Path(__file__).read_bytes())},
        "sources": [{"path": path, "sha256": digest(raw), "bytes": len(raw)}
                    for path, raw in sources.items()],
        "cache_scope": {"location": _cache_label(cache_root, repo_root),
                        "root_status": _parent_status(cache_root),
                        "method": "exact_documented_filenames_only",
                        "ignore_rules_applied": False, "recursive_search_performed": False,
                        "other_locations": "not_searched",
                        "path_binding_note": "CACHE_ROOT is the explicitly supplied --cache-root; retain the local invocation when EXPLICIT_CACHE_ROOT is used."},
        "counts": {"excluded_accessions": 23, "control_accessions": 22,
                   "expected_control_files": 88, "control_file_statuses": dict(sorted(status_counts.items())),
                   "onesar_subjects": len(onesar["subjects"]),
                   "onesar_subject_statuses": dict(sorted(Counter(x["status"] for x in onesar["subjects"]).items()))},
        "excluded_accessions": development["excluded_accessions"],
        "controls": observed_controls, "onesar": onesar, "readiness": READINESS.copy(),
        "limitations": [
            "Missing means absent at the exact named cache location, not absent on this machine or another machine.",
            "Byte identity does not inspect reflection arrays, free-value encoding, model validity or software availability.",
            "A deposited structural CIF is not a shared ligand-restraint dictionary.",
            "The deposited 1SAR reference is distinct from START and retained refinement rounds.",
            "Availability does not qualify profiles, prove four-tier coverage, freeze a study or authorize execution.",
        ],
    }
    return result


def markdown(result: dict) -> str:
    rows = ["# Local development-input inventory — 2026-12-08", "",
            f"Observed: {result['observed_at']}. Source baseline: `{result['source_base_commit']}`.", "",
            "This is a read-only availability/hash inventory, not an execution-ready bundle or scientific measurement.", "",
            f"Cache scope: `{result['cache_scope']['location']}`; root `{result['cache_scope']['root_status']}`. "
            "Only exact documented filenames were inspected, including ignored files; other locations were not searched.", "",
            "| Control | Model | MTZ | Structural CIF | Validation XML |",
            "|---|---|---|---|---|"]
    for control in result["controls"]:
        states = {item["role"]: item["status"] for item in control["files"]}
        rows.append("| " + " | ".join([control["pdb_id"], *(states[key] for key in CACHE_SUFFIXES)]) + " |")
    rows.extend(["", "| 1SAR subject | Role | Status |", "|---|---|---|"])
    rows.extend(f"| {row['subject_id']} | {row['role']} | {row['status']} |" for row in result["onesar"]["subjects"])
    rows.extend(["", "Full expected/observed hashes, sizes, source pins and paths are in `inventory.json`. "
                 "The archive is read in memory; no member is extracted.", "", "## Remaining prerequisites", ""])
    rows.extend("- " + item for item in result["limitations"])
    rows.extend(["", "Observed column/free-value/domain bindings and shared ligand restraints remain unavailable. "
                 "All execution/development/enrollment/freeze/outcome fields remain false, provider selection null, "
                 "outcomes and criterion bindings empty, and REFMAC follow-up held.", ""])
    return "\n".join(rows)


def write_inventory(repo_root: Path, cache_root: Path, output: Path) -> dict:
    """Write only a fresh in-repository directory, retaining an explicit failure."""
    repo_root = repo_root.resolve()
    if ".." in output.parts:
        raise ValueError("output must not contain parent traversal")
    output = output.absolute()
    try:
        output.relative_to(repo_root)
    except ValueError as exc:
        raise ValueError("output must be inside the repository") from exc
    if _parent_status(output.parent) != "directory":
        raise ValueError("output parent must exist and contain no symlink components")
    if output.exists() or output.is_symlink():
        raise ValueError("output already exists")
    cache_root = cache_root.expanduser().absolute()
    if output == cache_root or cache_root in output.parents:
        raise ValueError("output must not be inside the inspected input cache")
    output.mkdir()
    try:
        result = build_inventory(repo_root, cache_root)
        (output / "inventory.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (output / "README.md").write_text(markdown(result), encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        (output / "failure.json").write_text(json.dumps({"status": "failed", "reason": str(exc)}, indent=2) + "\n", encoding="utf-8")
        raise
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-root", type=Path, default=Path.home() / "protstruct_bench_inputs")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = write_inventory(REPO_ROOT, args.cache_root, args.output_dir)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Inventory refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"output": str(args.output_dir), "counts": result["counts"],
                      "execution_ready_input_bundle": False}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
