#!/usr/bin/env python3
"""Offline identity joins, information boundaries and real retained-job imports."""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import assess_pair
from adhoc import retained_phenix_job_example_2026_12_08 as example
import retained_phenix_job as jobs


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def without_dates(value):
    if isinstance(value, dict):
        return {key: without_dates(item) for key, item in value.items() if key != "generated_at"}
    if isinstance(value, list):
        return [without_dates(item) for item in value]
    return value


def file_snapshot(root):
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in root.rglob("*") if path.is_file()}


@contextlib.contextmanager
def no_native():
    """A retained import may parse files, but cannot cross these execution entries."""
    with contextlib.ExitStack() as stack:
        for target in ("subprocess.run", "subprocess.Popen", "onesar_t05_diagnostic.execute",
                       "onesar_t05_phenix_capture.capture", "onesar_t05_phenix_capture._load_vendor"):
            stack.enter_context(patch(target, side_effect=AssertionError("native execution forbidden")))
        stack.enter_context(patch.dict(os.environ, {
            "PROTSTRUCT_PHENIX_BIN": "/absent-retained-job-test/phenix_bin",
            "PROTSTRUCT_PROBE": "/absent-retained-job-test/probe",
            "PROTSTRUCT_REDUCE": "/absent-retained-job-test/reduce",
        }))
        yield


class OwnedJobTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name).resolve()
        self.root = self.parent / "owned"
        self.descriptor_path = example._owned_fixture(self.root, failed=False)
        self.descriptor = read_json(self.descriptor_path)
        self.source = read_json(self.root / "source.json")
        self.pair = read_json(self.root / "pair.json")

    def save_descriptor(self):
        write_json(self.descriptor_path, self.descriptor)

    def save_source(self):
        write_json(self.root / "source.json", self.source)
        self.descriptor["source_manifest"] = example._reference(self.root, "source.json")
        self.save_descriptor()

    def save_pair(self):
        write_json(self.root / "pair.json", self.pair)
        self.descriptor["pair_manifest"] = example._reference(self.root, "pair.json")
        self.save_descriptor()

    def test_full_pair_is_preserved_and_claims_stay_context(self):
        before = file_snapshot(self.root)
        with no_native():
            report = jobs.report_retained_job(self.descriptor_path)
        self.assertEqual(file_snapshot(self.root), before)
        expected = assess_pair.assess_manifest(self.root / "pair.json")
        self.assertEqual(without_dates(report["pair_assessment"]), without_dates(expected))
        pair = report["pair_assessment"]
        self.assertEqual(pair["observations"]["start_inventory"]["total_non_hydrogen_atoms"], 5)
        self.assertEqual(pair["observations"]["final_inventory"]["total_non_hydrogen_atoms"], 6)
        self.assertEqual(len(pair["selection_identity"]["matched_ca_keys"]), 4)
        self.assertEqual(pair["selection_identity"]["added_keys"], [["A", 11, "", "HOH", "O"]])
        changes = pair["observations"]["change_relative_to_input"]
        self.assertEqual(changes["shared_all_heavy_atoms"]["unsuperposed_rmsd_angstrom"], 0.2236)
        self.assertEqual(changes["shared_ca_atoms"]["unsuperposed_rmsd_angstrom"], 0.25)
        self.assertGreater(changes["shared_ca_atoms"]["kabsch_superposed_ca_rmsd_angstrom"], 0)
        self.assertEqual(report["assessment_verdict_status"], "informational")
        self.assertEqual(report["pass_criterion_bindings"], [])
        self.assertEqual(report["job_reported_results"][0]["value"], 999)
        self.assertEqual(report["job_reported_results"][0]["status"], "fabricated_owned_fixture_claim")
        self.assertFalse(report["command"]["executed"])
        self.assertEqual(pair["supplied_context"]["status"], "unaudited_context_only")
        self.assertEqual(report["coverage"]["experimental_fit"], "unavailable_not_measured")
        self.assertEqual(report["coverage"]["independent_cross_tool_agreement"], "unavailable_no_second_implementation")

    def test_coherently_changed_fabricated_claim_cannot_change_coordinate_observations(self):
        before = jobs.report_retained_job(self.descriptor_path)
        claim = read_json(self.root / "reported.json")
        claim["value"] = -123
        write_json(self.root / "reported.json", claim)
        evidence = example._reference(self.root, "reported.json")
        self.source["reported_results"][0].update(value=-123, evidence=evidence)
        self.pair["supplied_evidence"][0]["sha256"] = evidence["sha256"]
        self.pair["reported_claims"][0]["text"] = "Fabricated score -123; not a measurement."
        self.save_source()
        self.save_pair()
        after = jobs.report_retained_job(self.descriptor_path)
        self.assertEqual(after["job_reported_results"][0]["value"], -123)
        self.assertEqual(after["pair_assessment"]["observations"], before["pair_assessment"]["observations"])
        self.assertEqual(after["pair_assessment"]["selection_identity"], before["pair_assessment"]["selection_identity"])

    def test_resealed_foreign_final_refuses_source_role_join(self):
        (self.root / "other.pdb").write_text(example._synthetic_pdb(False), encoding="ascii")
        self.source["output_models"][0] = example._model(self.root, "other.pdb", "final")
        self.source["command"]["recorded_argv"][2] = "other.pdb"
        self.source["reported_results"] = []
        self.save_source()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "pair final does not join"):
            jobs.report_retained_job(self.descriptor_path)

    def test_resealed_dataset_and_evidence_conflicts_refuse(self):
        original = copy.deepcopy(self.source)
        for collection in ("datasets", "reported_results"):
            with self.subTest(collection=collection):
                self.source = copy.deepcopy(original)
                (self.root / "different.txt").write_text("Different retained context.\n", encoding="utf-8")
                if collection == "datasets":
                    self.source["datasets"][0] = example._model(self.root, "different.txt", "input_data", "data")
                    self.source["command"]["recorded_argv"][3] = "different.txt"
                    expected = "pair datasets does not exactly join"
                else:
                    self.source["reported_results"][0]["evidence"] = example._reference(self.root, "different.txt")
                    expected = "pair evidence does not exactly join"
                self.save_source()
                with self.assertRaisesRegex(jobs.JobEvidenceError, expected):
                    jobs.report_retained_job(self.descriptor_path)

    def test_descriptor_job_and_subject_cannot_override_source(self):
        original = copy.deepcopy(self.descriptor)
        for key, value in (("job_ref", "fixture:another-job"), ("subject_ref", "pdb:sha256:" + "0" * 64)):
            with self.subTest(key=key):
                self.descriptor = {**original, key: value}
                self.save_descriptor()
                with self.assertRaisesRegex(jobs.JobEvidenceError, "descriptor .* differs"):
                    jobs.report_retained_job(self.descriptor_path)

    def test_argv_must_bind_exact_declared_model_and_data_paths(self):
        self.source["command"]["recorded_argv"][2] = "unrecorded-final.pdb"
        self.save_source()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "argv does not exactly join"):
            jobs.report_retained_job(self.descriptor_path)

    def test_requested_unsupported_pair_refuses_without_silent_unavailability(self):
        path = self.root / "final.pdb"
        path.write_text("MODEL        1\n" + path.read_text() + "ENDMDL\n", encoding="ascii")
        final = example._model(self.root, "final.pdb", "final")
        self.source["output_models"][0] = final
        self.source["reported_results"] = []
        self.pair["final"] = {key: final[key] for key in ("path", "sha256", "subject_ref")}
        self.pair.update(supplied_evidence=[], reported_claims=[])
        self.save_source()
        self.save_pair()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "requested pair refused"):
            jobs.report_retained_job(self.descriptor_path)
        self.descriptor.update(pair_manifest=None, pair_unavailable_reason="unsupported_pair_input")
        self.save_descriptor()
        report = jobs.report_retained_job(self.descriptor_path)
        self.assertIsNone(report["pair_assessment"])
        self.assertEqual(report["coverage"]["pair_unavailable_reason"], "unsupported_pair_input")

    def test_post_pair_identity_change_is_refused(self):
        actual = assess_pair.assess_manifest
        def inconsistent(path):
            report = actual(path)
            report["inputs"]["final"]["subject_ref"] = report["inputs"]["start"]["subject_ref"]
            return report
        with patch.object(assess_pair, "assess_manifest", side_effect=inconsistent):
            with self.assertRaisesRegex(jobs.JobEvidenceError, "pair report identity differs"):
                jobs.report_retained_job(self.descriptor_path)

    def test_missing_and_changed_declared_bytes_refuse(self):
        final = self.root / "final.pdb"
        original = final.read_bytes()
        final.write_bytes(original + b"REMARK changed\n")
        with self.assertRaisesRegex(jobs.JobEvidenceError, "artifact bytes differ"):
            jobs.report_retained_job(self.descriptor_path)
        final.unlink()
        with self.assertRaises(OSError):
            jobs.report_retained_job(self.descriptor_path)

    def test_descriptor_strict_json_shapes_and_unrecorded_fields(self):
        for raw in ('{"schema_version":"1","schema_version":"1"}', '{"x":NaN}',
                    '{"x":1e999}', '[]'):
            with self.subTest(raw=raw):
                self.descriptor_path.write_text(raw, encoding="utf-8")
                with self.assertRaises(jobs.JobEvidenceError):
                    jobs.report_retained_job(self.descriptor_path)
        original = copy.deepcopy(self.descriptor)
        for key, value in (("schema_version", 1), ("source_kind", "invented_upstream_schema"),
                           ("subject_ref", []), ("import_id", False), ("execute", True)):
            with self.subTest(key=key):
                self.descriptor = {**original, key: value}
                self.save_descriptor()
                with self.assertRaises(jobs.JobEvidenceError):
                    jobs.report_retained_job(self.descriptor_path)
        self.descriptor = copy.deepcopy(original)
        self.descriptor["source_manifest"]["bytes"] = True
        self.save_descriptor()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "nonnegative integer"):
            jobs.report_retained_job(self.descriptor_path)

    def test_owned_source_wrong_types_are_evidence_refusals(self):
        original = copy.deepcopy(self.source)
        for key, value in (("job_kind", []), ("state", {}), ("synthetic", 1),
                           ("input_models", None), ("unrecorded_metric", 1)):
            with self.subTest(key=key):
                self.source = {**original, key: value}
                self.save_source()
                with self.assertRaises(jobs.JobEvidenceError):
                    jobs.report_retained_job(self.descriptor_path)
        for field, value in (("value", True), ("subject_ref", [])):
            with self.subTest(field=field):
                self.source = copy.deepcopy(original)
                self.source["reported_results"][0][field] = value
                self.save_source()
                with self.assertRaises(jobs.JobEvidenceError):
                    jobs.report_retained_job(self.descriptor_path)

    def test_traversal_absolute_and_symlink_paths_refuse(self):
        original = copy.deepcopy(self.descriptor)
        for location in ("../source.json", str(self.root / "source.json"), "./source.json", "https://example/source.json"):
            with self.subTest(location=location):
                self.descriptor = copy.deepcopy(original)
                self.descriptor["source_manifest"]["path"] = location
                self.save_descriptor()
                with self.assertRaisesRegex(jobs.JobEvidenceError, "relative POSIX"):
                    jobs.report_retained_job(self.descriptor_path)
        (self.root / "linked-source.json").symlink_to(self.root / "source.json")
        self.descriptor = copy.deepcopy(original)
        self.descriptor["source_manifest"]["path"] = "linked-source.json"
        self.save_descriptor()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "symlink"):
            jobs.report_retained_job(self.descriptor_path)
        self.descriptor = copy.deepcopy(original)
        self.pair["final"]["path"] = "../owned/final.pdb"
        self.save_pair()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "relative POSIX"):
            jobs.report_retained_job(self.descriptor_path)

    def test_actual_stdout_cli_success_and_refusal_leave_sources_unchanged(self):
        before = file_snapshot(self.root)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PROTSTRUCT_PHENIX_BIN="/absent/phenix_bin")
        argv = [sys.executable, str(jobs.REPO_ROOT / "scripts/retained_phenix_job.py"), str(self.descriptor_path)]
        completed = subprocess.run(argv, capture_output=True, text=True, check=False, env=env, timeout=60)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stderr, "")
        self.assertEqual(without_dates(json.loads(completed.stdout)),
                         without_dates(jobs.report_retained_job(self.descriptor_path)))
        self.assertEqual(file_snapshot(self.root), before)
        self.descriptor["job_ref"] = "fixture:wrong-job"
        self.save_descriptor()
        before = file_snapshot(self.root)
        refused = subprocess.run(argv, capture_output=True, text=True, check=False, env=env, timeout=60)
        self.assertEqual(refused.returncode, 2)
        self.assertEqual(json.loads(refused.stdout)["status"], "refused")
        self.assertIn("descriptor job_ref differs", refused.stderr)
        self.assertEqual(file_snapshot(self.root), before)

    def test_programming_errors_are_not_converted_to_unavailable(self):
        with patch.object(jobs, "report_retained_job", side_effect=RuntimeError("implementation defect")):
            with self.assertRaisesRegex(RuntimeError, "implementation defect"):
                jobs.main([str(self.descriptor_path)])


class FailedAndRealJobTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()

    def test_owned_failure_is_valid_information_without_a_pair(self):
        path = example._owned_fixture(self.root / "failed", failed=True)
        with no_native():
            report = jobs.report_retained_job(path)
        self.assertEqual(report["job"]["state"], "failed")
        self.assertEqual(report["job"]["failure"]["type"], "OwnedFixtureFailure")
        self.assertIsNone(report["pair_assessment"])
        self.assertEqual(report["coverage"]["pair_unavailable_reason"], "failed_job_no_admitted_final")
        output, diagnostic = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(diagnostic):
            self.assertEqual(jobs.main([str(path)]), 0)
        self.assertEqual(json.loads(output.getvalue())["job"]["state"], "failed")
        descriptor = read_json(path)
        descriptor["pair_unavailable_reason"] = "validation_only"
        write_json(path, descriptor)
        with self.assertRaisesRegex(jobs.JobEvidenceError, "failure-scoped"):
            jobs.report_retained_job(path)

    def test_real_start_and_pre_phenix_failure_replay_without_native_execution(self):
        for complete in (True, False):
            with self.subTest(complete=complete):
                path = example._native_descriptor(self.root / ("complete" if complete else "not-started"),
                                                  complete=complete)
                descriptor = read_json(path)
                native = (path.parent / descriptor["evidence_root"]).resolve()
                before = file_snapshot(native)
                with no_native():
                    report = jobs.report_retained_job(path)
                self.assertEqual(file_snapshot(native), before)
                self.assertEqual(report["job"]["job_ref"], descriptor["job_ref"])
                self.assertEqual(report["models"][0]["subject_ref"], "pdb:sha256:" + jobs.START_SHA256)
                self.assertEqual(report["models"][0]["source_subject_ref"], jobs.START_ALIAS)
                self.assertEqual(report["tool"]["reported_version"], "2.0-5936")
                self.assertEqual(report["tool"]["reported_version_source"], "vendor_setup_environment")
                self.assertIsNone(report["job"]["upstream_job_id"])
                self.assertIsNone(report["pair_assessment"])
                self.assertNotIn("final", [row["role"] for row in report["models"]])
                self.assertEqual(report["scientific_holds"], read_json(native / "manifest.json")["scientific_holds"])
                self.assertEqual(report["pass_criterion_bindings"], [])
                verified = report["retained_evidence_verification"]
                self.assertFalse(verified["independent_scientific_validation"])
                self.assertEqual(verified["artifacts_verified"], 106 if complete else 32)
                if complete:
                    self.assertEqual(report["job"]["state"], "complete")
                    self.assertEqual(report["models"][1]["role"], "prepared_intermediate")
                    self.assertEqual(report["models"][1]["sha256"],
                                     "4202c445135d8b5e0e92c4412f5f56b8cfbcc4ac5011a6be73ce8d3abf1bf287")
                    process = read_json(native / "phenix-stock-process.json")
                    self.assertEqual(report["command"]["recorded_argv"], process["arguments"])
                    capture = read_json(native / "phenix-stock/capture.json")
                    calls = report["command"]["native_calls"]
                    self.assertEqual([row["role"] for row in calls], ["trim", "build", "primary", "printable", "count"])
                    self.assertEqual([{k: v for k, v in row.items() if k != "source"} for row in calls], capture["calls"])
                    self.assertEqual((calls[0]["return_code"], calls[0]["caller_return_code"]), (255, 0))
                    reported = {row["name"]: row["value"] for row in report["job_reported_results"]}
                    self.assertEqual(reported, {"clashscore": 32.59361997226075, "n_atoms": 2884, "n_clashes": 94})
                    self.assertTrue(all(row["status"] == "native_reported_not_independent_measurement"
                                        for row in report["job_reported_results"]))
                    self.assertEqual(report["coverage"]["pair_unavailable_reason"], "validation_only")
                else:
                    self.assertEqual(report["job"]["state"], "not_started")
                    self.assertEqual(report["job"]["parent_diagnostic_state"], "failed")
                    self.assertEqual(report["job"]["failure"], read_json(native / "manifest.json")["failure"])
                    self.assertEqual(report["job"]["failure_scope"], "parent_diagnostic_before_phenix_launch")
                    self.assertEqual(report["job_reported_results"], [])
                    self.assertIsNone(report["command"]["recorded_argv"])
                    self.assertEqual(report["command"]["unavailable_reason"], "phenix_not_started")

    def test_helper_returns_relative_paths_and_refuses_nonempty_destination(self):
        output = self.root / "examples"
        output.mkdir()
        with no_native():
            examples = example.build_example(output)
        self.assertEqual(set(examples), {"owned_success", "owned_failed", "native_start", "native_not_started"})
        for paths in examples.values():
            self.assertEqual(set(paths), {"descriptor", "report"})
            self.assertFalse(Path(paths["descriptor"]).is_absolute())
            with no_native():
                actual = jobs.report_retained_job(output / paths["descriptor"])
            self.assertEqual(without_dates(read_json(output / paths["report"])), without_dates(actual))
        before = file_snapshot(output)
        with self.assertRaisesRegex(jobs.JobEvidenceError, "fresh empty directory"):
            example.build_example(output)
        self.assertEqual(file_snapshot(output), before)


if __name__ == "__main__":
    unittest.main()
