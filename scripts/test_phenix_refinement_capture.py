#!/usr/bin/env python3
"""Owned, hermetic contract checks for the bounded reporting capture.

The fixtures combine the committed, hash-pinned START inputs with explicitly
synthetic command/source receipts and unchanged synthetic outputs.  They do not
execute PHENIX, claim a real runtime, or advance scientific readiness.
"""

from __future__ import annotations

import contextlib
import copy
from decimal import Decimal
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock
import zipfile

import phenix_refinement_capture as capture
from entry_sandbox import EntrySandbox
import toolchain


REPO = Path(__file__).resolve().parents[1]
ARCHIVE = REPO / "data/coscientists/openscientist/cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip"
FIXED_COMPONENTS = "ALA ARG ASN ASP CYS GLN GLU GLY HIS ILE LEU PHE PRO SER SO4 THR TYR VAL".split()


def _write(path: Path, value: object) -> None:
    path.write_bytes(capture._json_bytes(value))


def _read(path: Path) -> dict:
    return json.loads(path.read_text())


def _identity(path: str, digest: str = "c" * 64, size: int = 10) -> dict:
    return {"path": path, "resolved_path": path, "sha256": digest, "bytes": size}


def _qualification(model_bytes: bytes, previous_bytes: bytes) -> dict:
    previous = json.loads(previous_bytes)
    line_number, line = next((index + 1, line) for index, line in enumerate(model_bytes.decode("ascii").splitlines()) if line.startswith("CRYST1"))
    raw_fields = [line[left:right] for left, right in ((6, 15), (15, 24), (24, 33), (33, 40), (40, 47), (47, 54))]
    atoms_by_residue: dict[str, set[str]] = {name: set() for name in FIXED_COMPONENTS}
    for record in model_bytes.decode("ascii").splitlines():
        if record.startswith(("ATOM  ", "HETATM")):
            atoms_by_residue[record[17:20].strip()].add(record[12:16].strip())
    chemistry = []
    for residue in FIXED_COMPONENTS:
        relative = capture.SITE_PACKAGES + f"chem_data/geostd/{residue[0].lower()}/data_{residue}.cif"
        names = sorted(atoms_by_residue[residue])
        chemistry.append({
            "residue_name": residue,
            "source": {
                "path": relative,
                "resolved_path": relative,
                "sha256": capture._sha(("Owned synthetic component " + residue).encode()),
                "bytes": 12,
            },
            "input_atom_names": names,
            "library_atom_names": names,
            "input_names_absent_from_component": [],
            "coverage": "raw_component_atom_names_only",
            "terminal_modifications_and_links_applied": None,
            "runtime_restraint_assignment": "unavailable_not_executed",
        })
    return {
        "schema_version": 1,
        "kind": "phenix_reporting_static_qualification",
        "subject": "1SAR",
        "stage": "archived_START",
        "before_after_identities_equal": True,
        "native_launch_allowed": False,
        "native_execution_performed": False,
        "measured_build": None,
        "archive": {"sha256": capture.ARCHIVE_SHA256, "bytes": capture.ARCHIVE_BYTES},
        "inputs": {
            role: {key: value[key] for key in ("member", "sha256", "bytes")}
            for role, value in capture.INPUTS.items()
        },
        "prior_qualification": {
            "sha256": capture.QUALIFICATION_SHA256,
            "work_flag_value": 0,
            "free_flag_value": 1,
            "complete_raw_maps_equal": True,
            "complete_fresh_projected_ledger_equal": True,
            "original_observation": previous["original_observation"],
        },
        "installed_source": {
            relative: {"sha256": digest, "bytes": 10} for relative, digest in capture.SOURCE_ANCHORS.items()
        },
        "model_data_context": {
            "status": "exact_fixed_input_context_match",
            "matched": True,
            "model_input": {key: capture.INPUTS["starting_model"][key] for key in ("member", "sha256", "bytes")},
            "data_input": {key: capture.INPUTS["original_data"][key] for key in ("member", "sha256", "bytes")},
            "prior_qualification": {"path": capture.PRIOR_QUALIFICATION, "sha256": capture.QUALIFICATION_SHA256, "bytes": len(previous_bytes)},
            "pdb_cryst1": {
                "line_number": line_number, "raw_line": line, "cell_fields_raw": raw_fields,
                "space_group_field_raw": line[55:66], "cell_decimal_values": [str(Decimal(value.strip())) for value in raw_fields],
            },
            "mtz_crystallographic_context": previous["original_observation"]["crystallographic_context"],
            "cell_comparison": "exact_Decimal_numeric_equality_no_tolerance",
            "cell_values_equal": [True] * 6,
            "symbol_correspondence": {"pdb": "P 21 21 21", "mtz": "P212121", "number": 19},
            "general_setting_or_operator_equivalence_evaluated": False,
        },
        "chemistry": chemistry,
    }


def _snapshot(qualification: dict, prefix: str = "/owned/synthetic/phenix") -> dict:
    sources = {
        relative: _identity(str(Path(prefix) / capture.SITE_PACKAGES / relative), digest)
        for relative, digest in capture.SOURCE_ANCHORS.items()
    }
    chemistry = {
        item["source"]["path"]: _identity(
            str(Path(prefix) / item["source"]["path"]), item["source"]["sha256"], item["source"]["bytes"]
        )
        for item in qualification["chemistry"]
    }
    version = _identity(prefix + "/phenix_bin/phenix.version", "b" * 64)
    version["resolved_path"] = prefix + "/bin/phenix.version"
    return {
        "prefix": prefix,
        "dispatcher": _identity(prefix + "/phenix_bin/phenix.refine"),
        "python": _identity(prefix + "/python.app/Contents/MacOS/python"),
        "version_setup": _identity(prefix + "/phenix_env.sh", "a" * 64),
        "version_dispatcher": version,
        "sources": sources,
        "capture_contract_sources": {
            relative: _identity(str(Path(prefix) / capture.SITE_PACKAGES / relative), digest)
            for relative, digest in capture.EXTRA_SOURCES.items()
        },
        "chemistry": chemistry,
        "helper": _identity("/owned/synthetic/scripts/phenix_refinement_capture.py"),
        "runtime_image_coverage": "not_assessed",
    }


def _build(snapshot: dict) -> dict:
    prefix = Path(snapshot["prefix"])
    banner = "Phenix: Python-based Hierarchical ENvironment for Integrated Xtallography\nVersion: 2.0\nRelease tag: 5936\n"
    setup = prefix / "phenix_env.sh"
    dispatcher = prefix / "bin/phenix.version"
    probe = {
        "probe_mode": "vendor_setup_environment",
        "configured_prefix": str(prefix),
        "resolved_prefix": str(prefix),
        "setup_configured_path": str(setup),
        "setup_resolved_path": str(setup),
        "setup_sha256": "a" * 64,
        "setup_argv": toolchain.phenix_setup_argv(setup),
        "setup_returncode": 0,
        "setup_stdout": "",
        "setup_stderr": "",
        "setup_version_fields": {"PHENIX_VERSION": "2.0-5936", "PHENIX_RELEASE_TAG": None},
        "setup_parsed_build": "2.0-5936",
        "configured_path": str(prefix / "phenix_bin/phenix.version"),
        "resolved_path": str(dispatcher),
        "sha256": "b" * 64,
        "argv": [str(dispatcher)],
        "returncode": 0,
        "stdout": banner,
        "stderr": "",
        "parsed_build": "2.0-5936",
        "ignored_inherited_version_variables": [],
        "ignored_inherited_shell_hooks": [],
    }
    return {
        "reported_version_source": "vendor_setup_environment",
        "reported_version": banner.strip(),
        "parsed_build": "2.0-5936",
        "version_probe": probe,
    }


def _eff(recorded_root: str, serial: int = 1) -> bytes:
    strategy = " ".join(["*individual_sites", *capture.STRATEGY_CHOICES[1:]])
    return f"""# Owned synthetic initial effective parameters.
data_manager {{
  model {{
    file = {recorded_root}/original.pdb
  }}
  miller_array {{
    file = {recorded_root}/original.mtz
    user_selected_labels = F-obs,SIGF-obs
    user_selected_labels = R-free-flags
    labels {{
      name = F-obs,SIGF-obs
    }}
    labels {{
      name = R-free-flags
    }}
    labels {{
      name = AN_UNSELECTED_ARRAY
    }}
  }}
  fmodel {{
    xray_data {{
      r_free_flags {{
        generate = False
        test_flag_value = 1
      }}
    }}
  }}
}}
refinement {{
  refine {{
    strategy = {strategy}
  }}
  main {{
    number_of_macro_cycles = 1
    ordered_solvent = False
    nqh_flips = False
  }}
  target_weights {{
    optimize_xyz_weight = False
    optimize_adp_weight = False
  }}
  output {{
    write_map_coefficients_only = False
  }}
}}
output {{
  prefix = reporting_pilot
  serial = {serial}
  serial_format = %03d
}}
""".encode()


def _continuation(recorded_root: str) -> bytes:
    """Owned parameter-file content; it is never the initial executed scope."""
    return _eff(recorded_root, 2).replace(
        b"# Owned synthetic initial effective parameters.\n",
        b"# Default parameters for subsequent refinement\n",
        1,
    ).replace(
        (recorded_root + "/original.pdb").encode(),
        (recorded_root + "/jobs/refine/work/reporting_pilot_001.pdb").encode(),
    )


def _fixture(root: Path) -> None:
    root.mkdir()
    with zipfile.ZipFile(ARCHIVE) as archive:
        for value in capture.INPUTS.values():
            (root / value["artifact"]).write_bytes(archive.read(value["member"]))
    previous_bytes = (REPO / capture.PRIOR_QUALIFICATION).read_bytes()
    (root / "original-input-qualification.json").write_bytes(previous_bytes)
    qualification = _qualification((root / "original.pdb").read_bytes(), previous_bytes)
    snapshot = _snapshot(qualification)
    _write(root / "qualification.json", qualification)
    _write(root / "identities-before.json", snapshot)
    _write(root / "identities-after.json", snapshot)
    _write(root / "build-evidence.json", _build(snapshot))
    recorded_root = "/owned/synthetic/capture"
    request = {
        "schema_version": 1,
        "source_kind": capture.SOURCE_KIND,
        "subject": "1SAR",
        "evidence_origin": "owned_synthetic_fixture",
        "recorded_root": recorded_root,
        "registration_commit": "1" * 40,
        "qualification": capture._artifact(root, "qualification.json"),
        "original_input_qualification": capture._artifact(root, "original-input-qualification.json"),
        "build_evidence": capture._artifact(root, "build-evidence.json"),
        "snapshot_before": capture._artifact(root, "identities-before.json"),
        "inputs": {role: capture._artifact(root, value["artifact"]) for role, value in capture.INPUTS.items()},
        "argv": capture._expected_argv(recorded_root, snapshot["dispatcher"]["path"]),
        "cwd": recorded_root + "/jobs/refine/work",
        "environment": {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C", "LANG": "C",
            "HOME": "/owned/synthetic", "PYTHONDONTWRITEBYTECODE": "1",
        },
        "timeout_seconds": 1800,
        "worker_python": _identity("/owned/synthetic/python"),
        "worker_argv": ["/owned/synthetic/python", snapshot["helper"]["path"], "--worker", recorded_root + "/request.json"],
        "holds": copy.deepcopy(capture.HOLDS),
    }
    _write(root / "request.json", request)
    work = root / "jobs/refine/work"
    work.mkdir(parents=True)
    (work / "reporting_pilot_001.pdb").write_bytes((root / "original.pdb").read_bytes())
    (work / "reporting_pilot_001.mtz").write_bytes((root / "original.mtz").read_bytes())
    (work / "reporting_pilot_001.eff").write_bytes(_eff(recorded_root))
    (work / "reporting_pilot_002.def").write_bytes(_continuation(recorded_root))
    (work / "unknown-observed-output.txt").write_text("An output with no promoted role.\n")
    (root / "jobs/refine/native-stdout.txt").write_text("Owned synthetic output.\n")
    (root / "jobs/refine/native-stderr.txt").write_bytes(b"")
    (root / "jobs/refine/worker.log").write_bytes(b"")
    native = {
        "schema_version": 1,
        "request": capture._artifact(root, "request.json"),
        "argv": request["argv"],
        "cwd": request["cwd"],
        "environment": request["environment"],
        "native_returncode": 0,
        "error": None,
        "stdout": capture._artifact(root, "jobs/refine/native-stdout.txt"),
        "stderr": capture._artifact(root, "jobs/refine/native-stderr.txt"),
        "inputs_after": request["inputs"],
        "snapshot_before": snapshot,
        "snapshot_after": snapshot,
        "output_inventory": capture._work_inventory(root),
        "start_new_session": False,
        "process_group_owner": "parent_EntrySandbox",
    }
    _write(root / "jobs/refine/native-result.json", native)
    _write(root / "process.json", {
        "arguments": request["worker_argv"],
        "returncode": 0,
        "pid": 12345,
        "pgid": 12345,
        "timed_out": False,
        "termination_signal": None,
        "start_new_session": True,
        "cleanup": {"status": "group_absent", "pgid": 12345, "group_absent_verified": True},
    })
    manifest = {
        "schema_version": 1,
        "source_kind": capture.SOURCE_KIND,
        "subject": "1SAR",
        "evidence_origin": "owned_synthetic_fixture",
        "recorded_root": recorded_root,
        "registration_commit": request["registration_commit"],
        "holds": copy.deepcopy(capture.HOLDS),
    }
    manifest["report"] = capture._derive_report(root, manifest)
    manifest["artifacts"] = capture._inventory(root)
    _write(root / "manifest.json", manifest)


def _reseal_inventory(root: Path, derive: bool = False) -> None:
    manifest = _read(root / "manifest.json")
    if derive:
        manifest["report"] = capture._derive_report(root, manifest)
    manifest["artifacts"] = capture._inventory(root)
    _write(root / "manifest.json", manifest)


def _sync_native(root: Path) -> None:
    request = _read(root / "request.json")
    native_path = root / "jobs/refine/native-result.json"
    native = _read(native_path)
    native["request"] = capture._artifact(root, "request.json")
    for key in ("argv", "cwd", "environment"):
        native[key] = request[key]
    native["inputs_after"] = request["inputs"]
    native["snapshot_before"] = _read(root / "identities-before.json")
    native["snapshot_after"] = _read(root / "identities-after.json")
    native["output_inventory"] = capture._work_inventory(root)
    for role in ("stdout", "stderr"):
        native[role] = capture._artifact(root, f"jobs/refine/native-{role}.txt")
    _write(native_path, native)
    process = _read(root / "process.json")
    process["arguments"] = request["worker_argv"]
    _write(root / "process.json", process)


class CaptureContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve() / "capture"
        _fixture(self.root)

    def test_complete_positive_is_informational_and_relocated(self) -> None:
        before = capture._inventory(self.root)
        with mock.patch.object(toolchain, "run_to_file", side_effect=AssertionError("No native execution")), mock.patch.object(
            toolchain, "phenix_build_evidence", side_effect=AssertionError("No version probe")
        ):
            report = capture.replay_capture(self.root)
            moved = self.root.parent / "relocated"
            shutil.copytree(self.root, moved)
            self.assertEqual(capture.replay_capture(moved), report)
        self.assertTrue(report["complete"])
        self.assertEqual(report["evidence_origin"], "owned_synthetic_fixture")
        self.assertEqual(report["scientific_status"], "informational_only")
        self.assertEqual(report["holds"], capture.HOLDS)
        self.assertIsNone(report["pair_assessment"])
        self.assertEqual(report["reflection_retention"]["status"], "assessed")
        self.assertEqual(report["reflection_retention"]["audit"]["audit_status"], "preserved")
        self.assertEqual(capture._inventory(self.root), before)

    def test_invalidated_reflection_replay_is_json_stable_and_tamper_evident(self) -> None:
        input_path = self.root / "original.mtz"
        output_path = self.root / "jobs/refine/work/reporting_pilot_001.mtz"
        input_before = input_path.read_bytes()
        output_before = output_path.read_bytes()
        self.assertEqual(output_before, input_before)
        _, headers = capture._mtz_headers(output_before)
        ncol = next(header.split() for header in headers if header.startswith("NCOL "))
        ncols, nrows = int(ncol[1]), int(ncol[2])
        columns = [
            header.split()[1] for header in headers if header.startswith("COLUMN ")
        ]
        self.assertEqual(len(columns), ncols)
        indices = {
            label: columns.index(label)
            for label in ("H", "K", "L", "F-obs", "SIGF-obs", "R-free-flags")
        }
        candidates = []
        for row_index in range(nrows):
            row = struct.unpack_from(
                "<" + "f" * ncols, output_before, 80 + row_index * ncols * 4
            )
            selected = [row[indices[label]] for label in indices]
            if not all(math.isfinite(value) for value in selected):
                continue
            if row[indices["SIGF-obs"]] <= 0 or row[indices["R-free-flags"]] not in (0, 1):
                continue
            hkl = tuple(int(row[indices[label]]) for label in ("H", "K", "L"))
            self.assertEqual(
                tuple(float(value) for value in hkl),
                tuple(row[indices[label]] for label in ("H", "K", "L")),
            )
            candidates.append((row[indices["F-obs"]] != 0, row_index, hkl))
        self.assertTrue(candidates, "owned MTZ must contain an eligible finite F row")
        _, row_index, hkl = min(candidates)
        changed = bytearray(output_before)
        struct.pack_into(
            "<f",
            changed,
            80 + (row_index * ncols + indices["F-obs"]) * 4,
            float("nan"),
        )
        output_path.write_bytes(changed)
        self.assertEqual(input_path.read_bytes(), input_before)
        _sync_native(self.root)
        _reseal_inventory(self.root, derive=True)
        inventory_before = {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in self.root.rglob("*")
            if path.is_file()
        }
        with (
            mock.patch.object(
                toolchain, "run_to_file", side_effect=AssertionError("No native execution")
            ),
            mock.patch.object(
                toolchain, "phenix_build_evidence", side_effect=AssertionError("No version probe")
            ),
        ):
            try:
                report = capture.replay_capture(self.root)
            except capture.CaptureError as exc:
                self.fail(f"owned invalidated-HKL replay unexpectedly refused: {exc}")
            self.assertTrue(report["complete"])
            self.assertEqual(report["holds"], capture.HOLDS)
            self.assertEqual(report["reflection_retention"]["status"], "assessed")
            audit = report["reflection_retention"]["audit"]
            self.assertEqual(audit["audit_status"], "not_preserved")
            self.assertEqual(audit["invalidated_input_hkls"], [list(hkl)])
            self.assertTrue(all(type(item) is list for item in audit["invalidated_input_hkls"]))
            relocated = self.root.parent / "invalidated-relocated"
            shutil.copytree(self.root, relocated)
            self.assertEqual(capture.replay_capture(relocated), report)
            self.assertEqual((relocated / "original.mtz").read_bytes(), input_before)
            positive_persisted = _read(relocated / "manifest.json")
            other_hkl = [hkl[0] + 1, hkl[1], hkl[2]]
            contradictions = [
                ("changed_hkl", {"invalidated_input_hkls": [other_hkl]}),
                ("removed_hkl", {"invalidated_input_hkls": []}),
                ("added_hkl", {"invalidated_input_hkls": [list(hkl), other_hkl]}),
                ("promoted_status", {"audit_status": "preserved"}),
            ]
            for name, changed_claim in contradictions:
                with self.subTest(persisted_claim=name):
                    persisted = copy.deepcopy(positive_persisted)
                    persisted["report"]["reflection_retention"]["audit"].update(changed_claim)
                    _write(relocated / "manifest.json", persisted)
                    with self.assertRaisesRegex(
                        capture.CaptureError,
                        "Persisted report contradicts the replayed evidence",
                    ):
                        capture.replay_capture(relocated)
        self.assertEqual(input_path.read_bytes(), input_before)
        self.assertEqual(
            {
                path.relative_to(self.root).as_posix(): path.read_bytes()
                for path in self.root.rglob("*")
                if path.is_file()
            },
            inventory_before,
        )

    def test_native_failure_and_missing_output_are_explicit(self) -> None:
        native_path = self.root / "jobs/refine/native-result.json"
        native = _read(native_path)
        native["native_returncode"] = 1
        _write(native_path, native)
        _reseal_inventory(self.root, derive=True)
        report = capture.replay_capture(self.root)
        self.assertFalse(report["complete"])
        self.assertEqual(report["execution_evidence"]["native_returncode"], 1)
        self.assertEqual(report["status"], "retained_incomplete_capture")
        (self.root / "jobs/refine/work/reporting_pilot_001.mtz").unlink()
        _sync_native(self.root)
        _reseal_inventory(self.root, derive=True)
        report = capture.replay_capture(self.root)
        self.assertFalse(report["complete"])
        self.assertEqual(report["reflection_retention"]["status"], "unavailable")
        self.assertIn("combined_reflection_export", report["outputs"]["missing"])

    def test_empty_and_wrong_output_role_content_do_not_complete(self) -> None:
        """Role names and refreshed hashes do not establish usable content."""
        roles = {
            "final_model": ("reporting_pilot_001.pdb", b"HEADER NOT A COORDINATE MODEL\nEND\n"),
            "combined_reflection_export": ("reporting_pilot_001.mtz", b"This is not an MTZ file.\n"),
            "continuation_parameters": ("reporting_pilot_002.def", b"This is a note, not continuation parameters.\n"),
        }
        for role, (filename, wrong_content) in roles.items():
            for label, payload in (("empty", b""), ("wrong_content", wrong_content)):
                with self.subTest(role=role, mutation=label):
                    root = self.root.parent / (role + "-" + label)
                    shutil.copytree(self.root, root)
                    path = root / "jobs/refine/work" / filename
                    path.write_bytes(payload)
                    _sync_native(root)
                    _reseal_inventory(root, derive=True)
                    frozen = capture._inventory(root)
                    report = capture.replay_capture(root)
                    self.assertFalse(report["complete"], f"{role} accepted {label} content")
                    self.assertEqual(report["outputs"]["status"], "invalid")
                    self.assertIn(role, report["outputs"]["invalid_roles"])
                    self.assertEqual(path.read_bytes(), payload)
                    self.assertEqual(capture._inventory(root), frozen)
                    self.assertEqual(report["holds"], capture.HOLDS)
                    self.assertEqual(report["scientific_status"], "informational_only")
                    if role != "combined_reflection_export":
                        self.assertEqual(report["reflection_retention"]["status"], "assessed")
                        self.assertEqual(report["reflection_retention"]["audit"]["audit_status"], "preserved")

    def test_complete_component_fixture_and_chemistry_refusals(self) -> None:
        baseline = _read(self.root / "qualification.json")
        self.assertEqual(len(baseline["chemistry"]), 18)
        self.assertEqual(sorted(item["residue_name"] for item in baseline["chemistry"]), FIXED_COMPONENTS)
        self.assertEqual(len({item["source"]["path"] for item in baseline["chemistry"]}), 18)
        self.assertTrue(capture.replay_capture(self.root)["complete"])
        cases = {
            "missing": "Static chemistry component coverage is not the complete fixed START set",
            "duplicate": "Static chemistry component coverage is not unique",
            "wrong_component": "Static chemistry component coverage is not the complete fixed START set",
            "wrong_source": "Static chemistry source path does not match component: ALA",
            "wrong_resolved_source": "Static chemistry resolved path does not match component: ALA",
        }
        for mutation, message in cases.items():
            with self.subTest(mutation=mutation):
                root = self.root.parent / ("chemistry-" + mutation)
                shutil.copytree(self.root, root)
                qualification = _read(root / "qualification.json")
                if mutation == "missing":
                    qualification["chemistry"].pop(0)
                elif mutation == "duplicate":
                    qualification["chemistry"].append(copy.deepcopy(qualification["chemistry"][0]))
                elif mutation == "wrong_component":
                    qualification["chemistry"][0]["residue_name"] = "XXX"
                elif mutation == "wrong_source":
                    qualification["chemistry"][0]["source"]["path"] = capture.SITE_PACKAGES + "chem_data/geostd/s/data_SO4.cif"
                    qualification["chemistry"][0]["source"]["resolved_path"] = qualification["chemistry"][0]["source"]["path"]
                else:
                    qualification["chemistry"][0]["source"]["resolved_path"] = capture.SITE_PACKAGES + "chem_data/geostd/s/data_SO4.cif"
                _write(root / "qualification.json", qualification)
                snapshot = _snapshot(qualification)
                _write(root / "identities-before.json", snapshot)
                _write(root / "identities-after.json", snapshot)
                request = _read(root / "request.json")
                request["qualification"] = capture._artifact(root, "qualification.json")
                request["snapshot_before"] = capture._artifact(root, "identities-before.json")
                _write(root / "request.json", request)
                _sync_native(root)
                _reseal_inventory(root)
                with self.assertRaisesRegex(capture.CaptureError, "^" + re.escape(message) + "$"):
                    # On the old product this derives and persists a coherent
                    # successful report, so no final-summary mismatch can make
                    # the missing admission guard appear to pass.
                    _reseal_inventory(root, derive=True)
                    capture.replay_capture(root)

    def test_output_form_does_not_promote_unavailable_column_retention(self) -> None:
        path = self.root / "jobs/refine/work/reporting_pilot_001.mtz"
        original = path.read_bytes()
        self.assertIn(b"COLUMN F-obs ", original)
        changed = original.replace(b"COLUMN F-obs ", b"COLUMN X-obs ", 1)
        self.assertEqual(len(changed), len(original))
        path.write_bytes(changed)
        _sync_native(self.root)
        _reseal_inventory(self.root, derive=True)
        report = capture.replay_capture(self.root)
        self.assertTrue(report["complete"])
        self.assertEqual(report["outputs"]["status"], "complete")
        self.assertEqual(report["outputs"]["role_content"]["combined_reflection_export"]["format"], "mtz")
        self.assertEqual(report["reflection_retention"]["status"], "unavailable")
        self.assertEqual(report["scientific_status"], "informational_only")
        self.assertEqual(report["holds"], capture.HOLDS)
        self.assertEqual(path.read_bytes(), changed)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX nonregular-file fixture")
    def test_fifo_manifest_is_refused_without_blocking(self) -> None:
        manifest = self.root / "manifest.json"
        manifest.unlink()
        os.mkfifo(manifest)
        command = [sys.executable, str(Path(capture.__file__).resolve()), "replay", str(self.root)]
        try:
            result = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=5,
                check=False,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            )
        except subprocess.TimeoutExpired:
            self.fail("Replay blocked on the FIFO manifest instead of issuing its regular-file refusal")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Artifact is not a regular file: manifest.json", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_timeout_without_native_result_is_retained(self) -> None:
        (self.root / "jobs/refine/native-result.json").unlink()
        process = _read(self.root / "process.json")
        process.update(returncode=-15, timed_out=True, termination_signal=15)
        _write(self.root / "process.json", process)
        _reseal_inventory(self.root, derive=True)
        report = capture.replay_capture(self.root)
        self.assertFalse(report["complete"])
        self.assertEqual(report["execution_evidence"]["native_error"], "missing_native_receipt")
        self.assertTrue(report["execution_evidence"]["worker"]["cleanup"]["group_absent_verified"])

    def test_missing_or_unverified_group_cleanup_refuses(self) -> None:
        process = _read(self.root / "process.json")
        process["cleanup"]["group_absent_verified"] = False
        _write(self.root / "process.json", process)
        _reseal_inventory(self.root)
        with self.assertRaisesRegex(capture.CaptureError, "group absence"):
            capture.replay_capture(self.root)

    def test_raw_change_missing_extra_and_symlink_refuse(self) -> None:
        for mutation in ("changed", "missing", "extra", "symlink"):
            with self.subTest(mutation=mutation):
                target = self.root.parent / mutation
                shutil.copytree(self.root, target)
                path = target / "jobs/refine/native-stdout.txt"
                if mutation == "changed":
                    path.write_text("Changed bytes\n")
                elif mutation == "missing":
                    path.unlink()
                elif mutation == "extra":
                    (target / "extra.txt").write_text("Unregistered\n")
                else:
                    path.unlink()
                    path.symlink_to(target / "original.pdb")
                with self.assertRaises(capture.CaptureError):
                    capture.replay_capture(target)

    def test_coherent_wrong_subject_and_native_argv_refuse(self) -> None:
        expected_messages = {
            "subject": "Unsupported capture request",
            "input": "Native argv differs from the supported input and request",
            "flag": "Native argv differs from the supported input and request",
            "strategy": "Native argv differs from the supported input and request",
            "executable": "Native argv differs from the supported input and request",
            "cwd": "Native working directory does not match the capture root",
            "environment": "Unsupported native environment",
        }
        for mutation in ("subject", "input", "flag", "strategy", "executable", "cwd", "environment"):
            with self.subTest(mutation=mutation):
                root = self.root.parent / mutation
                shutil.copytree(self.root, root)
                request = _read(root / "request.json")
                if mutation == "subject":
                    request["subject"] = "1NAR"
                elif mutation == "input":
                    request["argv"][1] = "/another/original.pdb"
                elif mutation == "flag":
                    request["argv"][-4] = "data_manager.fmodel.xray_data.r_free_flags.test_flag_value=0"
                elif mutation == "strategy":
                    request["argv"][3] = "refinement.refine.strategy=individual_adp"
                elif mutation == "executable":
                    request["argv"][0] = "/another/phenix.refine"
                elif mutation == "cwd":
                    request["cwd"] = "/another/work"
                else:
                    request["environment"]["PHENIX_VERSION"] = "2.0-5936"
                _write(root / "request.json", request)
                _sync_native(root)
                _reseal_inventory(root)
                self.assertIsNotNone(capture._native_record(root, request, _read(root / "identities-before.json")))
                self.assertTrue(capture._owned_process(_read(root / "process.json"), request["worker_argv"]))
                with self.assertRaisesRegex(capture.CaptureError, "^" + re.escape(expected_messages[mutation]) + "$"):
                    capture.replay_capture(root)

    def test_coherent_wrong_input_bytes_refuse(self) -> None:
        (self.root / "original.pdb").write_text("HEADER FOREIGN MODEL\n")
        request = _read(self.root / "request.json")
        request["inputs"]["starting_model"] = capture._artifact(self.root, "original.pdb")
        _write(self.root / "request.json", request)
        _sync_native(self.root)
        _reseal_inventory(self.root)
        with self.assertRaisesRegex(capture.CaptureError, "registered START"):
            capture.replay_capture(self.root)

    def test_coherent_wrong_source_or_version_refuse(self) -> None:
        expected_messages = {
            "source": "Named installed source mismatch: " + next(iter(capture.SOURCE_ANCHORS)),
            "source_missing": "Named installed source closure is incomplete",
            "naming": "Unsupported capture contract source: " + capture.NAMING_SOURCE,
            "version": "PHENIX build is not measured",
            "prefix": "Measured build belongs to another installation",
            "setup": "Measured version source identities do not match capture",
        }
        for mutation in ("source", "source_missing", "naming", "version", "prefix", "setup"):
            with self.subTest(mutation=mutation):
                root = self.root.parent / mutation
                shutil.copytree(self.root, root)
                snapshot = _read(root / "identities-before.json")
                build = _read(root / "build-evidence.json")
                if mutation == "source":
                    snapshot["sources"][next(iter(capture.SOURCE_ANCHORS))]["sha256"] = "e" * 64
                elif mutation == "source_missing":
                    snapshot["sources"].pop(next(iter(capture.SOURCE_ANCHORS)))
                elif mutation == "naming":
                    snapshot["capture_contract_sources"][capture.NAMING_SOURCE]["sha256"] = "e" * 64
                elif mutation == "version":
                    build["parsed_build"] = "2.0-9999"
                elif mutation == "prefix":
                    build = _build(_snapshot(_read(root / "qualification.json"), "/another/phenix"))
                else:
                    snapshot["version_setup"]["sha256"] = "e" * 64
                _write(root / "identities-before.json", snapshot)
                _write(root / "identities-after.json", snapshot)
                _write(root / "build-evidence.json", build)
                request = _read(root / "request.json")
                request["snapshot_before"] = capture._artifact(root, "identities-before.json")
                request["build_evidence"] = capture._artifact(root, "build-evidence.json")
                _write(root / "request.json", request)
                _sync_native(root)
                _reseal_inventory(root)
                self.assertIsNotNone(capture._native_record(root, request, snapshot))
                self.assertTrue(capture._owned_process(_read(root / "process.json"), request["worker_argv"]))
                with self.assertRaisesRegex(capture.CaptureError, "^" + re.escape(expected_messages[mutation]) + "$"):
                    capture.replay_capture(root)

    def test_named_refusal_cannot_pass_on_final_summary_mismatch(self) -> None:
        """An owned guard-omission control must fail the named assertion."""
        build = _read(self.root / "build-evidence.json")
        build["parsed_build"] = "2.0-9999"
        _write(self.root / "build-evidence.json", build)
        request = _read(self.root / "request.json")
        request["build_evidence"] = capture._artifact(self.root, "build-evidence.json")
        _write(self.root / "request.json", request)
        _sync_native(self.root)
        _reseal_inventory(self.root)
        self.assertIsNotNone(capture._native_record(self.root, request, _read(self.root / "identities-before.json")))

        def require_named_refusal() -> None:
            with self.assertRaisesRegex(capture.CaptureError, "^PHENIX build is not measured$"):
                capture.replay_capture(self.root)

        require_named_refusal()
        before = capture._inventory(self.root)
        with mock.patch.object(capture, "_validate_build", return_value=None):
            with self.assertRaisesRegex(capture.CaptureError, "^Persisted report contradicts the replayed evidence$"):
                capture.replay_capture(self.root)
            with self.assertRaises(AssertionError):
                require_named_refusal()
        self.assertEqual(capture._inventory(self.root), before)

    def test_contradictory_effective_fields_do_not_complete(self) -> None:
        eff = self.root / "jobs/refine/work/reporting_pilot_001.eff"
        original = eff.read_bytes()
        changes = {
            "macrocycles": (b"number_of_macro_cycles = 1", b"number_of_macro_cycles = 2"),
            "selection": (b"user_selected_labels = R-free-flags", b"user_selected_labels = WRONG"),
            "model": (b"/original.pdb", b"/another.pdb"),
            "maps_only": (b"write_map_coefficients_only = False", b"write_map_coefficients_only = True"),
        }
        for name, (old, new) in changes.items():
            with self.subTest(name=name):
                eff.write_bytes(original.replace(old, new))
                _sync_native(self.root)
                _reseal_inventory(self.root, derive=True)
                report = capture.replay_capture(self.root)
                self.assertFalse(report["complete"])
                self.assertEqual(report["outputs"]["status"], "contradictory")

    def test_native_role_copy_contradictions_refuse(self) -> None:
        native = _read(self.root / "jobs/refine/native-result.json")
        native["stdout"] = capture._artifact(self.root, "jobs/refine/native-stderr.txt")
        _write(self.root / "jobs/refine/native-result.json", native)
        _reseal_inventory(self.root)
        with self.assertRaisesRegex(capture.CaptureError, "stream role"):
            capture.replay_capture(self.root)

    def test_unknown_outputs_are_retained_but_not_promoted(self) -> None:
        report = capture.replay_capture(self.root)
        artifacts = _read(self.root / "manifest.json")["artifacts"]
        self.assertTrue(any(pin["artifact"].endswith("unknown-observed-output.txt") for pin in artifacts))
        self.assertEqual(set(report["outputs"]["roles"]), {
            "final_model", "combined_reflection_export", "initial_effective_parameters", "continuation_parameters"
        })
        self.assertEqual(report["outputs"]["continuation_role"], "subsequent_run_defaults_not_initial_executed_parameters")

    def test_holds_and_summary_cannot_be_promoted(self) -> None:
        manifest = _read(self.root / "manifest.json")
        manifest["holds"]["execution_authorized"] = True
        _write(self.root / "manifest.json", manifest)
        with self.assertRaisesRegex(capture.CaptureError, "holds"):
            capture.replay_capture(self.root)
        manifest["holds"] = copy.deepcopy(capture.HOLDS)
        manifest["report"]["scientific_status"] = "admitted"
        _write(self.root / "manifest.json", manifest)
        with self.assertRaisesRegex(capture.CaptureError, "Persisted report"):
            capture.replay_capture(self.root)

    def test_cli_replay_persists_equal_report_and_refuses_bad_inventory(self) -> None:
        output = self.root.parent / "report.json"
        with contextlib.redirect_stdout(io.StringIO()):
            status = capture.main(["replay", str(self.root), "--output", str(output)])
        self.assertEqual(status, 0)
        self.assertEqual(_read(output), capture.replay_capture(self.root))
        (self.root / "unexpected.txt").write_text("Unknown\n")
        refused = self.root.parent / "refused.json"
        with contextlib.redirect_stderr(io.StringIO()):
            status = capture.main(["replay", str(self.root), "--output", str(refused)])
        self.assertEqual(status, 2)
        self.assertFalse(refused.exists())

    def test_actual_parent_worker_path_with_owned_native_boundary(self) -> None:
        """Run request/worker/retention/replay together; replace only external execution."""
        root = self.root.parent / "execution-fixture"
        prefix = self.root.parent / "owned-fake-installation"
        prefix.mkdir()
        qualification_path = self.root / "qualification.json"
        qualification = _read(qualification_path)
        snapshot = _snapshot(qualification, str(prefix))
        snapshot["helper"] = capture._identity(Path(capture.__file__).resolve())
        calls = []

        def native_boundary(arguments, output_path, *, cwd, env, stderr, timeout):
            calls.append(list(arguments))
            self.assertIsNone(timeout)
            self.assertEqual(env["PYTHONDONTWRITEBYTECODE"], "1")
            self.assertEqual(arguments, capture._expected_argv(str(root), snapshot["dispatcher"]["path"]))
            Path(output_path).write_text("Owned native-boundary fixture, not a PHENIX run.\n")
            stderr.write("")
            work = Path(cwd)
            (work / "reporting_pilot_001.pdb").write_bytes(Path(arguments[1]).read_bytes())
            (work / "reporting_pilot_001.mtz").write_bytes(Path(arguments[2]).read_bytes())
            (work / "reporting_pilot_001.eff").write_bytes(_eff(str(root)))
            (work / "reporting_pilot_002.def").write_bytes(_continuation(str(root)))
            return SimpleNamespace(returncode=0)

        def owned_process(sandbox, arguments, log_name, *, timeout, env):
            self.assertEqual(timeout, 1800)
            self.assertEqual(env["PATH"], "/usr/bin:/bin:/usr/sbin:/sbin")
            (sandbox.path / log_name).write_text("Owned process fixture; no real child launched.\n")
            self.assertEqual(capture._worker(Path(arguments[-1])), 0)
            record = {
                "arguments": list(arguments), "returncode": 0, "pid": 12345, "pgid": 12345,
                "timed_out": False, "termination_signal": None, "start_new_session": True,
                "cleanup": {"status": "group_absent", "pgid": 12345, "group_absent_verified": True},
            }
            return SimpleNamespace(to_record=lambda: record)

        with mock.patch.object(capture, "_source_snapshot", return_value=snapshot), mock.patch.object(
            toolchain, "phenix_build_evidence", return_value=_build(snapshot)
        ), mock.patch.object(toolchain, "run_to_file", side_effect=native_boundary), mock.patch.object(
            EntrySandbox, "run_logged", new=owned_process
        ):
            report = capture.execute_capture(ARCHIVE, qualification_path, prefix, root, "2" * 40)
        self.assertEqual(len(calls), 1)
        self.assertTrue(report["complete"])
        self.assertEqual(report["holds"], capture.HOLDS)
        self.assertEqual(capture.replay_capture(root), report)
        self.assertEqual(report["reflection_retention"]["audit"]["audit_status"], "preserved")
        # This directory is an owned test fixture even though it exercises the
        # production request path.  It is temporary and never published as data.


class NarrowParserTests(unittest.TestCase):
    def test_vendor_choice_vocabulary_and_wrapping(self) -> None:
        wrapped = _eff("/owned/capture").replace(
            b"rigid_body individual_adp", b"rigid_body " + bytes([92]) + b"\n      individual_adp"
        )
        wrapped += b"unknown_assignment = one two " + bytes([92]) + b"\n  three four\n"
        result = capture._effective_contract(wrapped, "/owned/capture")
        self.assertEqual(result["expected_output_names"]["final_model"], "reporting_pilot_001.pdb")
        for changed in (
            wrapped.replace(b" individual_adp", b" *individual_adp"),
            wrapped.replace(b" group_adp", b""),
            wrapped.replace(b" group_anomalous den", b" group_anomalous den extra"),
            wrapped + b"unknown_assignment = truncated " + bytes([92]) + b"\n",
        ):
            with self.assertRaises(capture.CaptureError):
                capture._effective_contract(changed, "/owned/capture")

    def test_required_scope_duplicate_and_missing_refuse(self) -> None:
        valid = _eff("/owned/capture")
        self.assertEqual(capture._effective_contract(valid, "/owned/capture")["expected_output_names"]["final_model"], "reporting_pilot_001.pdb")
        for changed in (
            valid.replace(b"number_of_macro_cycles = 1", b"number_of_macro_cycles = 1\nnumber_of_macro_cycles = 1"),
            valid.replace(b"    nqh_flips = False\n", b""),
            valid + b"}\n",
            valid.replace(b"refinement {", b"refinement { main {"),
        ):
            with self.assertRaises(capture.CaptureError):
                capture.extract_effective_fields(changed)

    def test_selected_labels_are_distinct_from_all_label_metadata(self) -> None:
        fields = capture.extract_effective_fields(_eff("/owned/capture"))
        self.assertEqual(fields["data_manager.miller_array.user_selected_labels"], ["F-obs,SIGF-obs", "R-free-flags"])
        self.assertNotIn("data_manager.miller_array.labels.name", fields)

    def test_actual_serial_controls_role_names(self) -> None:
        result = capture._effective_contract(_eff("/owned/capture", 7), "/owned/capture")
        self.assertEqual(result["expected_output_names"]["final_model"], "reporting_pilot_007.pdb")
        self.assertEqual(result["expected_output_names"]["continuation_parameters"], "reporting_pilot_008.def")

    def test_duplicate_json_and_unsafe_paths_refuse(self) -> None:
        with self.assertRaises(capture.CaptureError):
            capture._json(b'{"subject":"1SAR","subject":"1NAR"}', "fixture")
        for path in ("../outside", "/absolute", "a/../b", "a//b", "a\\b", "."):
            with self.assertRaises(capture.CaptureError):
                capture._relative(path)


if __name__ == "__main__":
    unittest.main()
