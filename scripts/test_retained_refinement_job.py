#!/usr/bin/env python3
"""Hermetic historical import, same-request joins and incomplete-provenance tests."""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile

import assess_pair
import retained_refinement_job as jobs

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "data/examples/retained_refinement_job/onesar_iter1.json"


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def reference(path, name=None):
    raw = path.read_bytes()
    return {"path": name or path.name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def without_dates(value):
    if isinstance(value, dict):
        return {key: without_dates(item) for key, item in value.items() if key != "generated_at"}
    if isinstance(value, list):
        return [without_dates(item) for item in value]
    return value


def snapshot(root):
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in root.rglob("*") if path.is_file()}


@contextlib.contextmanager
def no_native():
    with contextlib.ExitStack() as stack:
        for target in ("subprocess.run", "subprocess.Popen", "os.system"):
            stack.enter_context(patch(target, side_effect=AssertionError("execution forbidden")))
        stack.enter_context(patch.dict(os.environ, {"PROTSTRUCT_PHENIX_BIN": "/absent-import-test"}))
        yield


class HistoricalImportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.path = self.root / "descriptor.json"
        self.descriptor = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.archive = self.root / "retained.zip"
        shutil.copyfile(ROOT / self.descriptor["source_archive"]["path"], self.archive)
        self.descriptor["evidence_root"] = "."
        self.descriptor["source_archive"]["path"] = "retained.zip"
        self.save()

    def save(self):
        write_json(self.path, self.descriptor)

    def add_pair(self):
        with zipfile.ZipFile(self.archive) as archive:
            for role, pin in jobs.MEMBERS.items():
                (self.root / f"{role}.bin").write_bytes(archive.read(pin["member"]))
        def row(role):
            pin = jobs.MEMBERS[role]
            return {"path": f"{role}.bin", "sha256": pin["sha256"],
                    "subject_ref": jobs._subject(role, pin), "description": role}
        self.pair = {"schema_version": "1", "assessment_id": "retained-iter1-artifact-comparison",
                     "selection": "all_supported_heavy_atoms", "start": row("input_model"),
                     "final": row("output_model"), "datasets": [row("input_data"), row("output_data")]}
        self.save_pair()

    def save_pair(self):
        pair_path = self.root / "pair.json"
        write_json(pair_path, self.pair)
        self.descriptor.update(pair_manifest=reference(pair_path), pair_unavailable_reason=None)
        self.save()

    def test_committed_example_replays_real_archive_without_native_calls(self):
        with no_native():
            report = jobs.report_refinement_job(EXAMPLE)
        self.assertEqual(report["retained_evidence_verification"]["artifacts_verified"], 5)
        artifacts = {row["role"]: row for row in report["artifacts"]}
        self.assertEqual(set(artifacts), set(jobs.MEMBERS))
        for role, pin in jobs.MEMBERS.items():
            self.assertEqual({key: artifacts[role][key] for key in pin}, pin)
            self.assertEqual(artifacts[role]["archive"]["sha256"], jobs.ARCHIVE_SHA256)
        self.assertEqual(report["requested"]["tool_use_id"], jobs.TOOL_USE_ID)
        self.assertEqual(report["requested"]["arguments"], jobs.REQUESTED_ARGUMENTS)
        self.assertEqual(report["requested"]["transcript_scope"],
                         {"records": 42, "assistant_records": 42, "matching_tool_result_records": 0})
        self.assertEqual(report["requested"]["source"]["field"], "/25/message/content/0/input")
        headers = {row["name"]: row for row in report["observed"]["producer_header_fields"]}
        self.assertEqual(headers["program"]["value"], "PHENIX (1.21.2_5419: ???)")
        self.assertEqual(headers["program"]["source"]["line"], 3)
        self.assertEqual(headers["r_work"]["value"], 0.1759)
        self.assertEqual(headers["r_free"]["value"], 0.2364)
        self.assertEqual(headers["r_work_and_free"]["value"], 0.1819)
        self.assertTrue(all(row["subject_ref"] == artifacts["output_model"]["subject_ref"]
                            for row in headers.values()))

    def test_outputs_do_not_complete_incomplete_execution_provenance(self):
        report = jobs.report_refinement_job(self.path)
        self.assertEqual(report["job"]["state"], "unknown_no_execution_receipt")
        self.assertEqual(report["job"]["execution_provenance"], "incomplete")
        self.assertIsNone(report["job"]["completed_execution"])
        self.assertIsNone(report["job"]["upstream_job_id"])
        self.assertFalse(report["retained_evidence_verification"]["execution_attested"])
        self.assertFalse(report["retained_evidence_verification"]["independent_scientific_validation"])
        self.assertEqual(report["observed"]["retained_output_roles"], ["output_model", "output_data"])
        self.assertTrue(all(value is None for value in report["observed"]["execution"].values()))
        self.assertEqual(len(report["unavailable_fields"]), len(report["observed"]["execution"]))
        self.assertEqual(report["assessment_verdict_status"], "informational")
        self.assertEqual(report["pass_criterion_bindings"], [])
        self.assertIsNone(report["dates"]["recorded_execution_at"])
        self.assertIsNone(report["pair_assessment"])

    def test_read_only_repeat_and_cli_share_report_core(self):
        before = snapshot(self.root)
        with no_native():
            first = jobs.report_refinement_job(self.path)
            second = jobs.report_refinement_job(self.path)
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                status = jobs.main([str(self.path)])
        self.assertEqual(status, 0)
        self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(without_dates(first), without_dates(second))
        self.assertEqual(without_dates(first), without_dates(json.loads(stdout.getvalue())))
        self.assertEqual(snapshot(self.root), before)

    def test_materialized_real_pair_matches_resource_api_without_completion_promotion(self):
        self.add_pair()
        before = snapshot(self.root)
        with no_native():
            report = jobs.report_refinement_job(self.path)
            direct = assess_pair.assess_manifest(self.root / "pair.json")
        self.assertEqual(without_dates(report["pair_assessment"]), without_dates(direct))
        self.assertEqual(report["job"]["state"], "unknown_no_execution_receipt")
        self.assertEqual(report["coverage"]["pair"], "available")
        self.assertEqual(report["coverage"]["experimental_fit"], "unavailable_not_measured")
        self.assertEqual(snapshot(self.root), before)

    def test_foreign_request_subject_archive_and_role_pins_refuse(self):
        original = copy.deepcopy(self.descriptor)
        mutations = [
            ("job_ref", jobs.JOB_REF.replace(jobs.TOOL_USE_ID, "foreign-call")),
            ("subject_ref", jobs._subject("output_model", jobs.MEMBERS["output_model"])),
            ("source_archive", {**original["source_archive"], "sha256": "0" * 64}),
            ("artifacts", {**jobs.MEMBERS, "output_model": jobs.MEMBERS["input_model"]}),
        ]
        for key, value in mutations:
            with self.subTest(key=key):
                self.descriptor = {**original, key: value}
                self.save()
                with self.assertRaises(jobs.JobEvidenceError):
                    jobs.report_refinement_job(self.path)

    def test_missing_or_extra_artifact_role_refuses(self):
        for remove in (True, False):
            with self.subTest(remove=remove):
                pins = copy.deepcopy(jobs.MEMBERS)
                if remove:
                    del pins["output_data"]
                else:
                    pins["other_round"] = pins["output_model"]
                self.descriptor["artifacts"] = pins
                self.save()
                with self.assertRaisesRegex(jobs.JobEvidenceError, "artifact roles"):
                    jobs.report_refinement_job(self.path)

    def test_changed_or_missing_archive_fails_without_valid_report(self):
        self.archive.write_bytes(self.archive.read_bytes() + b"mutation")
        with self.assertRaisesRegex(jobs.JobEvidenceError, "artifact bytes differ"):
            jobs.report_refinement_job(self.path)
        self.archive.unlink()
        with self.assertRaises(OSError):
            jobs.report_refinement_job(self.path)

    def test_pair_roles_and_dataset_context_cannot_be_swapped(self):
        self.add_pair()
        original = copy.deepcopy(self.pair)
        for mutation in ("models", "datasets", "missing_dataset"):
            with self.subTest(mutation=mutation):
                self.pair = copy.deepcopy(original)
                if mutation == "models":
                    self.pair["start"], self.pair["final"] = self.pair["final"], self.pair["start"]
                elif mutation == "datasets":
                    self.pair["datasets"].reverse()
                else:
                    self.pair["datasets"].pop()
                self.save_pair()
                with self.assertRaises(jobs.JobEvidenceError):
                    jobs.report_refinement_job(self.path)

    def test_resealed_foreign_pair_model_cannot_join_pinned_archive(self):
        self.add_pair()
        target = self.root / "output_model.bin"
        target.write_bytes((self.root / "input_model.bin").read_bytes())
        foreign = reference(target)
        self.pair["final"].update(sha256=foreign["sha256"], subject_ref="pdb:sha256:" + foreign["sha256"])
        self.save_pair()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "output_model does not join"):
            jobs.report_refinement_job(self.path)

    def test_changed_materialization_and_extra_claims_refuse(self):
        self.add_pair()
        target = self.root / "input_data.bin"
        original = target.read_bytes()
        target.write_bytes(original + b"mutation")
        with self.assertRaisesRegex(jobs.JobEvidenceError, "materialized pair input_data differs"):
            jobs.report_refinement_job(self.path)
        target.write_bytes(original)
        self.pair["reported_claims"] = [{"text": "job completed"}]
        self.save_pair()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "extra claims refused"):
            jobs.report_refinement_job(self.path)

    def test_missing_pair_reason_and_claimed_completion_refuse(self):
        self.descriptor["pair_unavailable_reason"] = "failed_job_no_admitted_final"
        self.save()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "unavailability reason"):
            jobs.report_refinement_job(self.path)
        self.descriptor["pair_unavailable_reason"] = "no_materialized_pair_manifest"
        self.descriptor["completed_execution"] = True
        self.save()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "refinement descriptor"):
            jobs.report_refinement_job(self.path)

    def test_local_path_traversal_and_symlinks_refuse(self):
        self.descriptor["source_archive"]["path"] = "../retained.zip"
        self.save()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "relative POSIX"):
            jobs.report_refinement_job(self.path)
        alias = self.root / "alias.zip"
        alias.symlink_to(self.archive)
        self.descriptor["source_archive"]["path"] = "alias.zip"
        self.save()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "symlink"):
            jobs.report_refinement_job(self.path)

    def test_pair_path_escape_and_symlink_refuse(self):
        self.add_pair()
        original = self.pair["start"]["path"]
        self.pair["start"]["path"] = "../input_model.bin"
        self.save_pair()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "relative POSIX"):
            jobs.report_refinement_job(self.path)
        (self.root / "alias.pdb").symlink_to(self.root / original)
        self.pair["start"]["path"] = "alias.pdb"
        self.save_pair()
        with self.assertRaisesRegex(jobs.JobEvidenceError, "symlink"):
            jobs.report_refinement_job(self.path)

    def test_strict_json_and_primitive_fields_refuse(self):
        original = self.path.read_bytes()
        for raw in (original.replace(b'"schema_version": "1"', b'"schema_version": "1", "schema_version": "1"'),
                    original.replace(b'"schema_version": "1"', b'"schema_version": NaN'),
                    original.replace(b'"bytes": 5491709', b'"bytes": true')):
            with self.subTest(raw=raw[:70]):
                self.path.write_bytes(raw)
                with self.assertRaises(jobs.JobEvidenceError):
                    jobs.report_refinement_job(self.path)

    def test_requested_pair_errors_are_not_silently_downgraded(self):
        self.add_pair()
        with patch("assess_pair.assess_manifest", side_effect=ValueError("unsupported pair")):
            with self.assertRaisesRegex(jobs.JobEvidenceError, "requested pair refused"):
                jobs.report_refinement_job(self.path)

    def test_mutated_source_during_pair_read_is_refused(self):
        self.add_pair()
        original = assess_pair.assess_manifest
        def changed(path):
            report = original(path)
            self.archive.write_bytes(self.archive.read_bytes() + b"changed during report")
            return report
        with patch("assess_pair.assess_manifest", side_effect=changed):
            with self.assertRaisesRegex(jobs.JobEvidenceError, "source changed"):
                jobs.report_refinement_job(self.path)

    def test_cli_refusal_keeps_json_stdout_and_nonzero_status(self):
        self.descriptor["job_ref"] = "foreign-job"
        self.save()
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = jobs.main([str(self.path)])
        self.assertEqual(status, 2)
        self.assertEqual(json.loads(stdout.getvalue())["status"], "refused")
        self.assertIn("retained refinement refused", stderr.getvalue())


class OwnedArchiveAdmissionTests(unittest.TestCase):
    """Small owned ZIPs exercise the actual bounded member reader without native data."""
    def archive(self, entries):
        buffer = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(buffer, "w") as archive:
                for name, raw in entries:
                    archive.writestr(name, raw)
        return buffer.getvalue()

    def pin(self, raw=b"owned bytes", member="owned.txt"):
        return {"owned": {"member": member, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}}

    def test_owned_bytes_and_missing_duplicate_corrupt_or_nonregular_members(self):
        raw = b"owned bytes"
        good = self.archive([("owned.txt", raw)])
        self.assertEqual(jobs._members(good, self.pin()), {"owned": raw})
        symlink = zipfile.ZipInfo("owned.txt")
        symlink.create_system = 3
        symlink.external_attr = (stat.S_IFLNK | 0o777) << 16
        for bad in (b"not a zip", self.archive([]), self.archive([("owned.txt", b"other bytes")]),
                    self.archive([("owned.txt", raw), ("owned.txt", raw)]), self.archive([(symlink, raw)])):
            with self.subTest(size=len(bad)):
                with self.assertRaises(jobs.JobEvidenceError):
                    jobs._members(bad, self.pin())

    def test_member_traversal_and_boolean_size_refuse(self):
        for pin in (self.pin(member="../owned.txt"), {"owned": {**self.pin()["owned"], "bytes": True}}):
            with self.subTest(pin=pin):
                with self.assertRaises(jobs.JobEvidenceError):
                    jobs._members(self.archive([("owned.txt", b"owned bytes")]), pin)

    def test_same_request_parser_rejects_foreign_inputs_parameters_and_results(self):
        messages = [{"type": "assistant", "message": {"content": [{"type": "text", "text": "owned fixture"}]}}
                    for _ in range(42)]
        call = {"type": "tool_use", "id": jobs.TOOL_USE_ID,
                "name": "mcp__openscientist-tools__run_phenix_tool",
                "input": {"tool_name": "phenix.refine", "input_files": ["1sar.pdb", "1sar.mtz"],
                          "arguments": copy.deepcopy(jobs.REQUESTED_ARGUMENTS), "description": "owned fixture"}}
        messages[25]["message"]["content"] = [call]
        raw = json.dumps(messages).encode("utf-8")
        admitted = jobs._request(raw, {"synthetic": True})
        self.assertEqual(admitted["status"], "requested_only_not_executed_argv_or_effective_phil")
        for mutation in ("input", "parameters", "duplicate_call", "result"):
            current = copy.deepcopy(messages)
            target = current[25]["message"]["content"][0]
            if mutation == "input":
                target["input"]["input_files"][0] = "1sar_final.pdb"
            elif mutation == "parameters":
                target["input"]["arguments"]["refinement.main.number_of_macro_cycles"] = "6"
            elif mutation == "duplicate_call":
                current[26]["message"]["content"] = [copy.deepcopy(target)]
            else:
                current[26]["message"]["content"] = [{"type": "tool_result", "tool_use_id": jobs.TOOL_USE_ID}]
            with self.subTest(mutation=mutation):
                with self.assertRaises(jobs.JobEvidenceError):
                    jobs._request(json.dumps(current).encode("utf-8"), {"synthetic": True})


if __name__ == "__main__":
    unittest.main()
