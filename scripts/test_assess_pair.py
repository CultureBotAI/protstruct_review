#!/usr/bin/env python3
"""Offline first-use and own-input assessment contract checks."""
from __future__ import annotations

import contextlib
import copy
import errno
import hashlib
import importlib.metadata
import io
import json
import math
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

import assess_pair as pair
from adhoc import assessment_first_use_2026_12_08 as example
import check_referential_integrity as integrity
import qds_emit


def exact_biotite_canary(output: Path, expected_version: str) -> dict:
    """Skip absent/mismatched optional versions; execution/import defects fail."""
    try:
        installed_version = importlib.metadata.version("biotite")
    except importlib.metadata.PackageNotFoundError:
        installed_version = None
    if installed_version != expected_version:
        raise unittest.SkipTest(
            f"exact first-use NMR replay requires optional biotite {expected_version} "
            f"(installed: {installed_version or 'absent'}); pair and source-owned QDS checks remain active"
        )
    return example.canary(output)


class PairAssessmentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for role in ("start", "final"):
            (self.root / f"{role}.pdb").write_text(example.synthetic_pdb(changed=role == "final"), encoding="ascii")
        self.manifest = example.fixture_manifest(self.root)

    def repin(self, role: str, text: str) -> None:
        path = self.root / f"{role}.pdb"
        path.write_text(text, encoding="ascii")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.manifest[role].update(sha256=digest, subject_ref=f"pdb:sha256:{digest}")

    def write_manifest(self) -> Path:
        path = self.root / "pair.json"
        path.write_text(json.dumps(self.manifest), encoding="utf-8")
        return path

    def test_changed_pair_has_exact_populations_and_informational_coverage(self) -> None:
        with patch("subprocess.run", side_effect=AssertionError("native transport forbidden")):
            report = pair.assess_manifest(self.write_manifest())
        self.assertEqual(report["assessment_verdict_status"], "informational")
        self.assertEqual(report["pass_criterion_bindings"], [])
        self.assertEqual(report["observations"]["start_inventory"]["total_non_hydrogen_atoms"], 5)
        self.assertEqual(report["observations"]["final_inventory"]["total_non_hydrogen_atoms"], 6)
        keys = report["selection_identity"]
        self.assertEqual(len(keys["matched_keys"]), 5)
        self.assertEqual(len(keys["matched_ca_keys"]), 4)
        self.assertEqual(keys["added_keys"], [["A", 11, "", "HOH", "O"]])
        self.assertEqual(keys["removed_keys"], [])
        changes = report["observations"]["change_relative_to_input"]
        self.assertEqual(changes["shared_all_heavy_atoms"]["unsuperposed_rmsd_angstrom"], 0.2236)
        self.assertEqual(changes["shared_ca_atoms"]["unsuperposed_rmsd_angstrom"], 0.25)
        self.assertGreater(changes["shared_ca_atoms"]["kabsch_superposed_ca_rmsd_angstrom"], 0)
        self.assertEqual(report["coverage"]["experimental_fit"], "unavailable_no_experimental_data")
        self.assertEqual(report["coverage"]["independent_cross_tool_agreement"], "unavailable_no_second_implementation")
        self.assertEqual(report["manifest_sha256"], hashlib.sha256(self.write_manifest().read_bytes()).hexdigest())

    def test_unchanged_pair(self) -> None:
        self.repin("final", (self.root / "start.pdb").read_text())
        report = pair.assess_pair(self.manifest, base_dir=self.root)
        changes = report["observations"]["change_relative_to_input"]
        self.assertEqual(changes["shared_all_heavy_atoms"]["max_shift_angstrom"], 0)
        self.assertEqual(changes["shared_ca_atoms"]["kabsch_superposed_ca_rmsd_angstrom"], 0)
        self.assertEqual(changes["inventory_deltas"]["added_total_atoms"], 0)
        self.assertEqual(changes["inventory_deltas"]["removed_total_atoms"], 0)

    def test_bytes_and_subject_are_separately_bound(self) -> None:
        with (self.root / "final.pdb").open("a") as handle:
            handle.write("REMARK changed bytes\n")
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            pair.assess_pair(self.manifest, base_dir=self.root)
        self.manifest["start"]["subject_ref"] = self.manifest["final"]["subject_ref"]
        with self.assertRaisesRegex(ValueError, "subject_ref"):
            pair.assess_pair(self.manifest, base_dir=self.root)

    def test_malformed_and_unsupported_inputs_refuse_after_correct_repin(self) -> None:
        text = (self.root / "start.pdb").read_text()
        atom = next(line for line in text.splitlines() if line.startswith("ATOM"))
        cases = {
            "mmcif": "data_example\n_atom_site.Cartn_x 0\n",
            "model": "MODEL        1\n" + text + "ENDMDL\n",
            "altloc": text.replace(atom, atom[:16] + "A" + atom[17:]),
            "short": "ATOM      1  CA  ALA A   1\n",
            "nonfinite": text.replace(atom, atom[:30] + "     nan" + atom[38:]),
            "missing_element": text.replace(atom, atom[:76] + "  " + atom[78:]),
            "duplicate": text + atom + "\n",
        }
        for label, candidate in cases.items():
            with self.subTest(label=label):
                self.repin("final", candidate)
                with self.assertRaises(ValueError):
                    pair.assess_pair(self.manifest, base_dir=self.root)

    def test_element_identity_change_refuses(self) -> None:
        text = (self.root / "final.pdb").read_text()
        atom = next(line for line in text.splitlines() if line.startswith("ATOM"))
        self.repin("final", text.replace(atom, atom[:76] + " N" + atom[78:]))
        with self.assertRaisesRegex(ValueError, "changes element"):
            pair.assess_pair(self.manifest, base_dir=self.root)

    def test_insufficient_alignment_and_disjoint_populations_are_explicit(self) -> None:
        text = (self.root / "start.pdb").read_text()
        atom = next(line for line in text.splitlines() if line.startswith("ATOM"))
        self.repin("final", atom + "\nEND\n")
        report = pair.assess_pair(self.manifest, base_dir=self.root)
        self.assertEqual(report["coverage"]["ca_superposition"], "unavailable_insufficient_noncollinear_ca")
        self.assertIsNone(report["observations"]["change_relative_to_input"]["shared_ca_atoms"]["kabsch_superposed_ca_rmsd_angstrom"])
        self.repin("final", atom[:21] + "B" + atom[22:] + "\nEND\n")
        report = pair.assess_pair(self.manifest, base_dir=self.root)
        self.assertEqual(report["selection_identity"]["matched_keys"], [])
        self.assertEqual(report["coverage"]["coordinate_displacement"], "unavailable_no_matching_atom_keys")

    def test_supplied_data_and_claims_never_become_measured_fit(self) -> None:
        path = self.root / "reported.txt"
        path.write_text("Claim only: R-free 0.2; no measurement is performed.\n")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        subject = self.manifest["final"]["subject_ref"]
        self.manifest["supplied_evidence"] = [{"path": path.name, "sha256": digest,
                                               "subject_ref": subject, "description": "Unaudited report text"}]
        self.manifest["reported_claims"] = [{"subject_ref": subject, "text": "R-free 0.2",
                                             "evidence_refs": [path.name]}]
        self.manifest["datasets"] = [{"path": path.name, "sha256": digest,
                                       "subject_ref": "data:sha256:" + digest,
                                       "description": "Deliberately not validated as an experimental data format"}]
        report = pair.assess_pair(self.manifest, base_dir=self.root)
        self.assertEqual(report["coverage"]["experimental_fit"], "unavailable_not_measured")
        self.assertEqual(report["supplied_context"]["status"], "unaudited_context_only")
        self.assertEqual(report["supplied_context"]["reported_claims"], self.manifest["reported_claims"])
        self.manifest["reported_claims"][0]["subject_ref"] = self.manifest["start"]["subject_ref"]
        with self.assertRaisesRegex(ValueError, "conflicting subject"):
            pair.assess_pair(self.manifest, base_dir=self.root)
        self.manifest["supplied_evidence"][0]["subject_ref"] = "unrelated"
        with self.assertRaisesRegex(ValueError, "supplied_evidence subject_ref"):
            pair.assess_pair(self.manifest, base_dir=self.root)

    def test_manifest_shape_and_strict_json(self) -> None:
        for raw in (b'{"schema_version":"1","schema_version":"1"}', b'{"x":NaN}', b'[]'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                pair.load_manifest_bytes(raw)
        self.manifest["pass_status"] = "pass"
        with self.assertRaisesRegex(ValueError, "expected fields"):
            pair.assess_pair(self.manifest, base_dir=self.root)

    def test_cli_preserves_sources_existing_outputs_and_failure_receipts(self) -> None:
        manifest = self.write_manifest()
        before = {p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}
        output = self.root / "report"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(pair.main([str(manifest), "--output-dir", str(output)]), 0)
            saved = (output / "assessment.json").read_bytes()
            self.assertEqual(pair.main([str(manifest), "--output-dir", str(output)]), 2)
            self.assertEqual((output / "assessment.json").read_bytes(), saved)
            self.assertEqual(pair.main([str(self.root / "missing.json"), "--output-dir", str(self.root / "failed")]), 2)
        self.assertEqual(json.loads((self.root / "failed/failure.json").read_text())["status"], "refused")
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()})


class FirstUseContractTests(unittest.TestCase):
    def test_optional_canary_version_boundary_preserves_failures(self) -> None:
        for installed in (None, "1.6.0"):
            with self.subTest(installed=installed), patch.object(
                importlib.metadata, "version", return_value=installed,
                side_effect=importlib.metadata.PackageNotFoundError("biotite") if installed is None else None,
            ), patch.object(example, "canary") as run:
                with self.assertRaisesRegex(unittest.SkipTest, f"installed: {installed or 'absent'}"):
                    exact_biotite_canary(Path("unused"), "1.7.1")
                run.assert_not_called()
        with patch.object(importlib.metadata, "version", return_value="1.7.1"), patch.object(
            example, "canary", return_value={"status": "verified"},
        ) as run:
            self.assertEqual(exact_biotite_canary(Path("unused"), "1.7.1"), {"status": "verified"})
            run.assert_called_once_with(Path("unused"))
        with patch.object(importlib.metadata, "version", return_value="1.7.1"), patch.object(
            example, "canary", side_effect=ImportError("broken installed Biotite"),
        ):
            with self.assertRaisesRegex(ImportError, "broken installed"):
                exact_biotite_canary(Path("unused"), "1.7.1")

    def test_timestamp_removal_preserves_the_pair_list_error_category(self) -> None:
        with self.assertRaises(TypeError):
            example.without_timestamp([])
        self.assertEqual(example._failure_cause(io.BytesIO(b"TypeError: private")), "TypeError")

    def test_nmr_replay_only_releases_fixed_categories(self) -> None:
        saved = example._read_nmr_observation()
        private = "synthetic-private-detail"
        example._check_nmr_replay(dict(saved, generated_at=private), saved)
        reason = example.ReplayRefusal
        result = saved["result"]
        identity_fields = {"input_path", "input_sha256", "subject_ref"}
        method_fields = {"method", "method_sha256"}
        counts = {"n_core", "n_models", "n_ca"}
        summaries = {"core_rmsf", "whole_chain_rmsf", "min_rmsf", "max_rmsf"}
        fields = identity_fields | method_fields | {"generated_at", "biotite_version", "result"}
        self.assertTrue(set(saved) == fields, "review NMR observation field coverage")
        self.assertTrue(set(result) == counts | summaries | {"rmsf_values"}, "review NMR result field coverage")
        cases = (
            (None, reason.NMR_STRUCTURE),
            ({**saved, private: private}, reason.NMR_STRUCTURE),
            *((dict(saved, **{key: private}), reason.NMR_IDENTITY) for key in sorted(identity_fields)),
            *((dict(saved, **{key: private}), reason.NMR_METHOD) for key in sorted(method_fields)),
            (dict(saved, biotite_version=private), reason.NMR_VERSION),
            (dict(saved, result=None), reason.NMR_RESULT),
            (dict(saved, result={**result, private: private}), reason.NMR_RESULT),
            *((dict(saved, result={**result, key: -1}), reason.NMR_COUNTS) for key in sorted(counts)),
            *((dict(saved, result={**result, key: -1}), reason.NMR_SUMMARY) for key in sorted(summaries)),
            (dict(saved, result=dict(result, rmsf_values=private)), reason.NMR_VECTOR),
            (dict(saved, result=dict(result, rmsf_values=[])), reason.NMR_VECTOR),
            # Each earlier category must win over the next one in the documented order.
            ({**saved, private: private, "input_path": private}, reason.NMR_STRUCTURE),
            (dict(saved, input_path=private, method=private), reason.NMR_IDENTITY),
            (dict(saved, method=private, biotite_version=private), reason.NMR_METHOD),
            (dict(saved, biotite_version=private, result=None), reason.NMR_VERSION),
            (dict(saved, result={**result, private: private, "n_core": -1}), reason.NMR_RESULT),
            (dict(saved, result=dict(result, n_core=-1, min_rmsf=-1)), reason.NMR_COUNTS),
            (dict(saved, result=dict(result, min_rmsf=-1, rmsf_values=[])), reason.NMR_SUMMARY),
        )
        for actual, expected in cases:
            with self.subTest(category=expected):
                with self.assertRaises(ValueError) as caught:
                    example._check_nmr_replay(actual, saved)
                self.assertTrue(str(caught.exception) == expected, "unexpected NMR refusal")
                line = f"first-use example refused: {expected}".encode()
                self.assertTrue(example._failure_cause(io.BytesIO(line)) == expected, "lost NMR category")
                self.assertEqual(example._failure_cause(io.BytesIO(line + b" private")), "first-use example refused")
        # Unknown fields on both sides still participate in equality.
        with self.assertRaises(ValueError) as caught:
            example._check_nmr_replay({**saved, private: 1}, {**saved, private: 2})
        self.assertTrue(str(caught.exception) == reason.NMR, "unexpected fallback refusal")

    def test_nmr_replay_keeps_boolean_and_numeric_values_distinct(self) -> None:
        reason = example.ReplayRefusal
        for key, number, invalid, category in (
            ("n_models", 1, True, reason.NMR_COUNTS),
            ("min_rmsf", 0.0, False, reason.NMR_SUMMARY),
            ("rmsf_values", [1.0], [True], reason.NMR_VALUES),
        ):
            with self.subTest(key=key):
                with self.assertRaises(ValueError) as caught:
                    example._check_nmr_replay({"result": {key: number}}, {"result": {key: invalid}})
                self.assertTrue(str(caught.exception) == category, "incorrect numeric mismatch category")
        example._check_nmr_replay({"result": {"min_rmsf": 0.0}}, {"result": {"min_rmsf": 0}})

    def test_equal_malformed_results_do_not_mask_unknown_nmr_differences(self) -> None:
        for shared in ({}, {"result": None}):
            with self.subTest(has_result="result" in shared):
                with self.assertRaises(ValueError) as caught:
                    example._check_nmr_replay(dict(shared, private=1), dict(shared, private=2))
                self.assertTrue(str(caught.exception) == example.ReplayRefusal.NMR, "misclassified unknown field")

    def _verify_nmr_refusal(self, actual: dict, expected: str) -> None:
        stderr = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "outputs"
            argv = ["first-use", "--verify", "--output-dir", str(output)]
            with patch.object(example, "nmr_observation", return_value=actual), patch.object(
                sys, "argv", argv,
            ), contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(example.main(), 2)
            self.assertFalse((output / "nmr-precision.json").exists())
        if expected != "ENOENT":
            self.assertTrue(stderr.getvalue() == f"first-use example refused: {expected}\n", "unexpected CLI diagnostic")
        cause = example._failure_cause(io.BytesIO(stderr.getvalue().encode()))
        self.assertTrue(cause == expected, "lost NMR mismatch category")

    def test_malformed_nmr_text_has_a_fixed_cli_refusal(self) -> None:
        actual = example._read_nmr_observation()
        with tempfile.TemporaryDirectory() as tmp:
            fixture = shutil.copytree(example.EXAMPLE, Path(tmp) / "example")
            constants = [json.dumps(dict(actual, generated_at=value)).encode()
                         for value in (math.nan, math.inf, -math.inf)]
            depth = max(10000, sys.getrecursionlimit() + 1)
            too_deep = b"[" * depth + b"]" * depth
            # A decoded list would also trigger the structure message.
            with self.assertRaises(RecursionError):
                json.loads(too_deep)
            for index, invalid in enumerate((b"{", b"\xff", b"[]", too_deep, *constants)):
                with self.subTest(case=index), patch.object(example, "EXAMPLE", fixture):
                    (fixture / "nmr-precision.json").write_bytes(invalid)
                    self._verify_nmr_refusal(actual, "NMR replay differs in observation structure")
            (fixture / "nmr-precision.json").rename(fixture / "missing.json")
            with patch.object(example, "EXAMPLE", fixture):
                self._verify_nmr_refusal(actual, "ENOENT")

    def test_deep_nmr_data_still_reports_the_differing_category(self) -> None:
        actual = example._read_nmr_observation()
        deep, other = 0, 1
        for _ in range(600):
            deep, other = [deep], [other]
        with tempfile.TemporaryDirectory() as tmp:
            fixture = shutil.copytree(example.EXAMPLE, Path(tmp) / "example")
            (fixture / "nmr-precision.json").write_text(json.dumps(dict(actual, result=deep)), encoding="utf-8")
            with patch.object(example, "EXAMPLE", fixture):
                self._verify_nmr_refusal(actual, "NMR replay differs in result structure")
        # Keep the decoded control within the codec limit. Compare deeper values in memory.
        for _ in range(sys.getrecursionlimit() + 1):
            deep, other = [deep], [other]
        example._check_nmr_replay(dict(actual, private=deep), dict(actual, private=deep))
        with self.assertRaises(ValueError) as caught:
            example._check_nmr_replay(dict(actual, private=deep), dict(actual, private=other))
        self.assertTrue(str(caught.exception) == example.ReplayRefusal.NMR, "lost deep unknown-field difference")

    def test_malformed_results_only_report_known_structure_changes(self) -> None:
        reason = example.ReplayRefusal
        for left, right, expected in (
            ([0], [1], reason.NMR),
            ("ab", "cd", reason.NMR),
            (0, 1.0, reason.NMR),
            (None, [], reason.NMR_RESULT),
            ({}, {"extra": None}, reason.NMR_RESULT),
        ):
            with self.subTest(category=expected):
                with self.assertRaises(ValueError) as caught:
                    example._check_nmr_replay({"result": left}, {"result": right})
                self.assertTrue(str(caught.exception) == expected, "incorrect malformed result category")

    def test_nonvector_nmr_changes_do_not_imply_a_length_change(self) -> None:
        for left, right, expected in (
            ("ab", "cd", example.ReplayRefusal.NMR),
            (0, 1.5, example.ReplayRefusal.NMR),
            (0, False, example.ReplayRefusal.NMR_VECTOR),
            ({}, [], example.ReplayRefusal.NMR_VECTOR),
        ):
            with self.subTest(category=expected):
                with self.assertRaises(ValueError) as caught:
                    example._check_nmr_replay({"result": {"rmsf_values": left}}, {"result": {"rmsf_values": right}})
                self.assertTrue(str(caught.exception) == expected, "incorrect nonvector mismatch category")

    def test_nmr_replay_rejects_one_step_in_a_raw_value_through_cli(self) -> None:
        actual = example._read_nmr_observation()
        values = actual["result"]["rmsf_values"]
        values[-1] = math.nextafter(values[-1], math.inf)
        expected = "NMR replay differs in rmsf_values entries"
        self._verify_nmr_refusal(actual, expected)
        print(f"Expected refusal in regression test: {expected}")

    def test_failure_cause_only_releases_known_messages_and_categories(self) -> None:
        refusal = b"NMR measurement does not reproduce from the retained input/method"
        prefix = b"first-use example refused: "
        cases = (
            (b"private\n" * 900 + prefix + refusal + b"\n", refusal.decode()),
            (prefix + refusal + b" private", "first-use example refused"),
            (b"T05 diagnostic refused: private", "T05 diagnostic refused"),
            (b"Traceback\nModuleNotFoundError: private", "ModuleNotFoundError"),
            (b"PermissionError: [Errno 13] private", "EACCES"),
            (b"private: [Errno 17] private", "unrecognized stderr"),
            (b"private\xff\x1b[31m", "unrecognized stderr"),
            (b"private" * 5000, "unrecognized stderr"),
            (b"", "empty stderr"),
        )
        for raw, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(example._failure_cause(io.BytesIO(raw)), expected)

    def test_failure_cause_bounds_reads_and_preserves_unavailable_stderr(self) -> None:
        stream = io.BytesIO(b"x" * 10000)
        with patch.object(stream, "read", wraps=stream.read) as read:
            self.assertEqual(example._failure_cause(stream), "unrecognized stderr")
            read.assert_called_once_with(4096)
        with patch.object(stream, "read", side_effect=OSError("private")):
            self.assertEqual(example._failure_cause(stream), "stderr unavailable")

    def test_biotite_structure_import_failure_has_a_safe_cause(self) -> None:
        with patch.dict(sys.modules, {"biotite.structure": None}), self.assertRaises(SystemExit) as caught:
            example.run_precision(example.NMR_INPUT)
        # SystemExit with a string prints that message to stderr and exits with status 1.
        self.assertIsInstance(caught.exception.code, str)
        diagnostic = caught.exception.code.encode("utf-8")
        self.assertEqual(example._failure_cause(io.BytesIO(diagnostic + b"\n")),
                         "Biotite dependency import failed")
        self.assertEqual(example._failure_cause(io.BytesIO(diagnostic + b" private")), "unrecognized stderr")

    def test_child_failure_survives_receipt_write_error(self) -> None:
        def fail_child(argv, *, stderr, **kwargs):
            stderr.write(b"ImportError: synthetic-private-detail\n")
            return subprocess.CompletedProcess(argv, 1)

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            example.subprocess, "run", side_effect=fail_child,
        ) as run, patch.object(
            example, "write_json", side_effect=OSError(errno.ENOSPC, "private write error"),
        ):
            with self.assertRaises(ValueError) as caught:
                example.canary(Path(tmp) / "outputs")
            run.assert_called_once()
            expected = ("canary retained-assessment failed (returncode=1, cause=ImportError). "
                        "Local stderr: retained-assessment.stderr.txt. Could not save canary-receipt.json (ENOSPC).")
            self.assertTrue(str(caught.exception) == expected, "lost child or receipt failure")

    def test_receipt_write_error_after_success_still_stops_the_canary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            example.subprocess, "run", return_value=subprocess.CompletedProcess([], 0),
        ) as run, patch.object(example, "write_json", side_effect=OSError(errno.ENOSPC, "no space")):
            with self.assertRaises(OSError) as caught:
                example.canary(Path(tmp) / "outputs")
            self.assertEqual(caught.exception.errno, errno.ENOSPC)
            run.assert_called_once()

    def _exercise_refusal(self, run, marker: str = "private-canary-path") -> str:
        # Exercise --verify without repeating the two unrelated replays.
        def refuse_existing_output(argv, **kwargs):
            if "--verify" not in argv:
                return subprocess.CompletedProcess(argv, 0)
            Path(argv[-1]).mkdir()
            return run(argv, **kwargs)

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / marker
            with patch.object(example.subprocess, "run", side_effect=refuse_existing_output):
                with self.assertRaises(ValueError) as caught:
                    example.canary(output)
            receipt = json.loads((output / "canary-receipt.json").read_text())
            self.assertEqual(receipt["status"], "failed")
            self.assertEqual(receipt["commands"][-1]["returncode"], 2)
            # Never give unittest raw stderr or unexpected messages to format on failure.
            with (output / "contract4.stderr.txt").open("rb") as stderr:
                size = stderr.seek(0, os.SEEK_END)
                stderr.seek(max(0, size - 4096))
                has_marker = marker.encode("utf-8") in stderr.read(4096)
            self.assertTrue(has_marker, "missing expected marker in local stderr")
            message = str(caught.exception)
            expected = "canary contract4 failed (returncode=2, cause=EEXIST). Local stderr: contract4.stderr.txt"
            self.assertTrue(receipt["reason"] == message, "receipt and exception differ")
            self.assertTrue(message == expected, "unexpected child failure summary")
            return message

    def test_refused_child_reports_safe_cause_in_suite_log(self) -> None:
        message = self._exercise_refusal(subprocess.run)
        print(f"Expected refusal in regression test: {message}")

    def test_refusal_survives_inherited_interpreter_diagnostics(self) -> None:
        for setting in ("PYTHONMALLOCSTATS", "PYTHONVERBOSE"):
            with self.subTest(setting=setting), patch.dict(os.environ, {setting: "1"}):
                self._exercise_refusal(subprocess.run)
                self.assertEqual(os.environ[setting], "1")

    def test_refusal_uses_utf8_under_ascii_parent(self) -> None:
        # Exercise the same punctuation as the T17 diagnostic through a real child stderr stream.
        marker = "private-canary-path—utf8"
        with patch.dict(os.environ, {"PYTHONIOENCODING": "ascii"}):
            self._exercise_refusal(subprocess.run, marker=marker)
            self.assertEqual(os.environ["PYTHONIOENCODING"], "ascii")

    def test_unexpected_stderr_stays_out_of_assertion_failures(self) -> None:
        marker = "synthetic-private-detail"

        def unexpected_error(argv, *, stderr, **kwargs):
            stderr.write(marker.encode() * 500)
            return subprocess.CompletedProcess(argv, 2)

        with self.assertRaises(AssertionError) as caught:
            self._exercise_refusal(unexpected_error)
        self.assertTrue(marker not in str(caught.exception), "assertion disclosed raw child stderr")
        self.assertTrue("missing expected marker" in str(caught.exception), "wrong assertion failed")

    def test_replay_core_requires_supported_linux_processors(self) -> None:
        supported = "processor : 0\nflags : avx avx2 fma bmi1 bmi2 sse4_2"
        with patch.object(example.sys, "platform", "linux"), patch.object(
            example.platform, "machine", return_value="x86_64",
        ), patch.object(Path, "read_text") as read:
            read.return_value = supported + "\n\n" + supported
            self.assertEqual(example._replay_core(), "Haswell")
            for problem in ("", "processor : 0", supported.replace("avx2", "avx2x"),
                            supported + "\n\n" + supported.replace("fma", "")):
                read.return_value = problem
                self.assertIsNone(example._replay_core())
            read.side_effect = OSError("unavailable")
            self.assertIsNone(example._replay_core())
            read.reset_mock()
            with patch.object(example.platform, "machine", return_value="aarch64"):
                self.assertIsNone(example._replay_core())
            with patch.object(example.sys, "platform", "darwin"):
                self.assertIsNone(example._replay_core())
            read.assert_not_called()

    def test_replay_diagnostic_respects_all_processor_guard(self) -> None:
        from adhoc import ubuntu_replay_2063 as probe

        for flags in (set(), {"avx2", "fma", "bmi2"}, set(example._HASWELL_FLAGS)):
            with self.subTest(flags=flags), patch.object(example, "_common_cpu_flags", return_value=flags):
                settings = dict(probe._conditions())
                self.assertEqual("haswell" in settings, example._replay_core() == "Haswell")
                if not flags:
                    self.assertEqual(settings, {"default": {}})

    def test_replay_core_is_private_to_contract4_process(self) -> None:
        for core in ("Haswell", None):
            with self.subTest(core=core), patch.dict(os.environ, OPENBLAS_CORETYPE="Nehalem"), patch.object(
                example, "_replay_core", return_value=core,
            ), patch.object(example.subprocess, "run") as run:
                run.side_effect = [subprocess.CompletedProcess([], status) for status in (0, 0, 2)]
                temp = tempfile.TemporaryDirectory()
                self.addCleanup(temp.cleanup)
                root = Path(temp.name) / "output"
                with self.assertRaisesRegex(ValueError, "canary contract4 failed"):
                    example.canary(root)
                self.assertEqual([c.kwargs["env"]["OPENBLAS_CORETYPE"] for c in run.call_args_list],
                                 ["Nehalem", "Nehalem", core or "Nehalem"])
                self.assertEqual(os.environ["OPENBLAS_CORETYPE"], "Nehalem")
                receipt = json.loads((root / "canary-receipt.json").read_text())
                self.assertEqual(receipt.get("replay_openblas_core_requested"), core)

    def test_documented_cli_canary_with_native_tools_unavailable(self) -> None:
        observation = example._read_nmr_observation()
        evidence_root = example.REPO_ROOT / ".temp"
        evidence_root.mkdir(exist_ok=True)
        # Retain command output on success and failure for normal CI/local review.
        directory = Path(tempfile.mkdtemp(prefix="first-use-canary-", dir=evidence_root))
        receipt = exact_biotite_canary(directory / "outputs", observation["biotite_version"])
        self.assertEqual(receipt["status"], "verified")
        self.assertEqual(receipt["t05_artifacts_verified"], 147)
        self.assertEqual(receipt["parent_start_artifacts_verified"], 106)
        self.assertEqual(receipt["wrong_context_status"], "refused")
        output = directory / "outputs"
        self.assertEqual(receipt["canonical_carrier_check"], {"status": "passed", "scope": ".", "violations": []})
        # Check the actual persisted CLI artifacts through the repository guard.
        self.assertEqual(integrity.check_repository_record_carriers(output), [])
        archived = sorted(path.relative_to(output).as_posix() for path in output.rglob("*.yaml.source"))
        self.assertEqual(archived, [f"contract4/{example.QDS_ID}.yaml.source",
                                    f"contract4/wrong-context/{example.EVAL_ID}.yaml.source"])
        replay = json.loads((output / "contract4/receipt.json").read_text())
        qds_archive = output / "contract4" / replay["replay_qds_archive"]
        self.assertEqual(qds_archive.read_bytes(), (example.EXAMPLE / f"{example.QDS_ID}.yaml").read_bytes())
        self.assertEqual(example.sha(qds_archive), replay["canonical_qds_sha256"])
        wrong_archive = output / "contract4" / replay["wrong_context_archive"]
        self.assertEqual(example.sha(wrong_archive), replay["wrong_context_archive_sha256"])

    def test_retained_current_contract_numeric_summary_and_wrong_context(self) -> None:
        source = example.EXAMPLE / f"{example.EVAL_ID}.yaml"
        document = yaml.safe_load(source.read_text(encoding="utf-8"))
        with patch("subprocess.run", side_effect=AssertionError("native transport forbidden")), patch.object(
            example, "nmr_observation", side_effect=AssertionError("source replay must not require optional Biotite"),
        ):
            sheet = qds_emit.emit_qds([source], qds_id=example.QDS_ID, structure_id="1d3z")
        saved = yaml.safe_load((example.EXAMPLE / f"{example.QDS_ID}.yaml").read_text())["quality_data_sheets"][0]
        self.assertEqual(sheet, saved)
        self.assertEqual(sheet["emitter_contract_version"], "4")
        scalar = sheet["nmr_validation_summary"]["nmr_ensemble_precision_rmsd"]
        self.assertEqual(scalar["pass_status"], "informational")
        self.assertEqual(scalar["source_measurement_ref"], document["evaluation_runs"][0]["measurements"][0]["id"])
        self.assertGreater(scalar["value_numeric"], 0)
        run = document["evaluation_runs"][0]
        measurement = run["measurements"][0]
        owner = run["nmr_ensemble_qualities"][0]
        observation = example._read_nmr_observation()
        self.assertEqual(measurement["scope_selector"], owner["id"])
        self.assertEqual(owner["subject_ref"], measurement["subject_ref"])
        self.assertEqual(owner["structure_ref"], "1d3z")
        self.assertEqual(owner["model_count"], observation["result"]["n_models"])
        self.assertEqual(owner["tool_ref"], measurement["oracle_tool_ref"])
        self.assertEqual(owner["ensemble_precision_rmsd"], measurement["oracle_measure"])
        emitted_owner = sheet["nmr_validation_summary"]["nmr_ensemble_qualities"][0]
        self.assertEqual(emitted_owner["source_row_ref"], owner["id"])
        self.assertEqual(emitted_owner["source_evaluation_run_ref"], run["id"])
        self.assertEqual(document["qds_replay_pins"], [example.replay_pin(document, sheet)])
        wrong = copy.deepcopy(document)
        wrong["qds_emission_contexts"][0]["subject_ref"] = "pdb:sha256:" + "0" * 64
        wrong.pop("qds_replay_pins")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / f"{source.name}.source"
            example.write_yaml(path, wrong)
            with self.assertRaisesRegex(qds_emit.QdsCompletenessError, "no active evidence remains for the requested subject"):
                qds_emit.emit_qds([path], qds_id=example.QDS_ID, structure_id="1d3z")
            missing_owner = copy.deepcopy(document)
            missing_owner["evaluation_runs"][0].pop("nmr_ensemble_qualities")
            example.write_yaml(path, missing_owner)
            with self.assertRaises(qds_emit.QdsCompletenessError):
                qds_emit.emit_qds([path], qds_id=example.QDS_ID, structure_id="1d3z")


if __name__ == "__main__":
    unittest.main()
