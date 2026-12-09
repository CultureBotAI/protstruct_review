#!/usr/bin/env python3
"""Owned retained-capture reader fixtures; no installed producer is executed."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import phenix_refinement_capture as capture
import retained_refinement_capture_job as reader
from retained_phenix_job import JobEvidenceError
from test_phenix_refinement_capture import _fixture, _read, _reseal_inventory, _write


def _pin(path, relative):
    raw = path.read_bytes()
    return {"path": relative, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def _inventory(root):
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*")) if path.is_file()
    }


class RetainedRefinementCaptureJobTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="protstruct-capture-reader-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.capture_root = self.root / "capture"
        _fixture(self.capture_root)
        self.descriptor_path = self.root / "descriptor.json"
        self._descriptor()

    def _descriptor(self, *, pair=None, reason=None):
        source = _pin(self.capture_root / "manifest.json", "capture/manifest.json")
        start = _pin(self.capture_root / "original.pdb", "capture/original.pdb")
        if reason is None and pair is None:
            reason = reader.PAIR_ABSENCE_COMPLETE
        descriptor = {
            "schema_version": "1", "import_id": "owned-capture-reader",
            "source_kind": reader.SOURCE_KIND, "evidence_root": ".",
            "source_manifest": source,
            "job_ref": f"retained:sha256:{source['sha256']}#phenix-refine",
            "subject_ref": f"pdb:sha256:{start['sha256']}",
            "pair_manifest": pair, "pair_unavailable_reason": reason,
        }
        _write(self.descriptor_path, descriptor)
        return descriptor

    def _pair_manifest(self):
        report = capture.replay_capture(self.capture_root)
        sources = {
            "start": report["inputs"]["starting_model"],
            "final": report["outputs"]["roles"]["final_model"],
            "input_data": report["inputs"]["original_data"],
            "output_data": report["outputs"]["roles"]["combined_reflection_export"],
        }
        rows = {}
        for role, pin in sources.items():
            kind = "data" if role.endswith("data") else "pdb"
            rows[role] = {
                "path": "capture/" + pin["artifact"], "sha256": pin["sha256"],
                "subject_ref": f"{kind}:sha256:{pin['sha256']}",
            }
            if role.endswith("data"):
                rows[role]["description"] = (
                    "Original merged amplitudes and frozen flags" if role == "input_data"
                    else "Combined original observations and calculated map columns"
                )
        manifest = {
            "schema_version": "1", "assessment_id": "owned-capture-pair",
            "selection": "all_supported_heavy_atoms",
            "start": rows["start"], "final": rows["final"],
            "datasets": [rows["input_data"], rows["output_data"]],
            "supplied_evidence": [], "reported_claims": [],
        }
        path = self.root / "pair.json"
        _write(path, manifest)
        self._descriptor(pair=_pin(path, "pair.json"))
        return path, manifest

    def test_complete_capture_replays_real_core_without_writes(self):
        before = _inventory(self.root)
        expected = capture.replay_capture(self.capture_root)
        report = reader.report_capture_job(self.descriptor_path)
        self.assertEqual(report["capture_report"], expected)
        self.assertTrue(report["capture_report"]["complete"])
        self.assertEqual(report["capture_report"]["evidence_origin"], "owned_synthetic_fixture")
        self.assertEqual(report["capture_report"]["holds"], capture.HOLDS)
        self.assertEqual(report["assessment_verdict_status"], "informational")
        self.assertEqual(report["pass_criterion_bindings"], [])
        self.assertIsNone(report["pair_assessment"])
        self.assertEqual(report["coverage"]["pair_unavailable_reason"], reader.PAIR_ABSENCE_COMPLETE)
        self.assertEqual(before, _inventory(self.root))
        for name, pin in report["implementation_sources"].items():
            raw = Path(reader.__file__).with_name(name).read_bytes()
            self.assertEqual(pin, {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})

    def test_incomplete_capture_remains_a_valid_informational_report(self):
        native_path = self.capture_root / "jobs/refine/native-result.json"
        native = _read(native_path)
        native["native_returncode"] = 1
        _write(native_path, native)
        _reseal_inventory(self.capture_root, derive=True)
        self._descriptor(reason=reader.PAIR_ABSENCE_INCOMPLETE)
        expected = capture.replay_capture(self.capture_root)
        report = reader.report_capture_job(self.descriptor_path)
        self.assertEqual(report["capture_report"], expected)
        self.assertFalse(report["capture_report"]["complete"])
        self.assertEqual(report["capture_report"]["status"], "retained_incomplete_capture")
        self.assertEqual(report["capture_report"]["execution_evidence"]["native_returncode"], 1)
        self.assertIsNone(report["pair_assessment"])
        self.assertEqual(report["capture_report"]["holds"], capture.HOLDS)

    def test_exact_pair_uses_both_ordered_dataset_roles(self):
        pair_path, manifest = self._pair_manifest()
        before = _inventory(self.root)
        report = reader.report_capture_job(self.descriptor_path)
        pair = report["pair_assessment"]
        self.assertEqual(pair["manifest"], manifest)
        self.assertEqual(pair["manifest_sha256"], _pin(pair_path, "pair.json")["sha256"])
        self.assertEqual([row["sha256"] for row in pair["datasets"]],
                         [row["sha256"] for row in manifest["datasets"]])
        self.assertEqual(pair["inputs"]["start"]["sha256"], manifest["start"]["sha256"])
        self.assertEqual(pair["inputs"]["final"]["sha256"], manifest["final"]["sha256"])
        self.assertIsNone(report["capture_report"]["pair_assessment"])
        self.assertEqual(report["coverage"]["pair"], "available")
        self.assertEqual(before, _inventory(self.root))

    def test_relocated_bundle_replays_without_historical_path_access(self):
        self._pair_manifest()
        original = reader.report_capture_job(self.descriptor_path)
        destination = self.root / "relocated"
        destination.mkdir()
        shutil.copytree(self.capture_root, destination / "capture")
        shutil.copy2(self.descriptor_path, destination / "descriptor.json")
        shutil.copy2(self.root / "pair.json", destination / "pair.json")
        report = reader.report_capture_job(destination / "descriptor.json")
        self.assertEqual(report["capture_report"], original["capture_report"])
        self.assertEqual(report["pair_assessment"]["manifest"], original["pair_assessment"]["manifest"])
        self.assertEqual(report["job_ref"], original["job_ref"])

    def test_wrong_manifest_digest_is_refused_before_replay(self):
        descriptor = _read(self.descriptor_path)
        descriptor["source_manifest"]["sha256"] = "0" * 64
        _write(self.descriptor_path, descriptor)
        with mock.patch.object(reader.capture, "replay_capture", side_effect=AssertionError("not admitted")):
            with self.assertRaises(JobEvidenceError):
                reader.report_capture_job(self.descriptor_path)

    def test_changed_capture_artifact_is_not_digest_only_acceptance(self):
        path = self.capture_root / "original.pdb"
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(JobEvidenceError, "retained capture refused"):
            reader.report_capture_job(self.descriptor_path)

    def test_wrong_job_subject_and_kind_are_refused(self):
        original = _read(self.descriptor_path)
        cases = (
            ("job_ref", "retained:sha256:" + "0" * 64 + "#phenix-refine", "descriptor job_ref"),
            ("subject_ref", "pdb:sha256:" + "0" * 64, "descriptor subject"),
            ("source_kind", "unspecified_capture", "unsupported capture descriptor"),
        )
        for field, value, message in cases:
            with self.subTest(field=field):
                descriptor = copy.deepcopy(original)
                descriptor[field] = value
                _write(self.descriptor_path, descriptor)
                with self.assertRaisesRegex(JobEvidenceError, message):
                    reader.report_capture_job(self.descriptor_path)

    def test_wrong_pair_role_and_dataset_order_are_refused(self):
        pair_path, original = self._pair_manifest()
        cases = (
            ("start", "pair input_model"), ("final", "pair output_model"),
            ("datasets", "pair input_data"),
        )
        for field, message in cases:
            with self.subTest(field=field):
                manifest = copy.deepcopy(original)
                if field == "datasets":
                    manifest[field].reverse()
                else:
                    manifest[field]["subject_ref"] = "pdb:sha256:" + "0" * 64
                _write(pair_path, manifest)
                self._descriptor(pair=_pin(pair_path, "pair.json"))
                with self.assertRaisesRegex(JobEvidenceError, message):
                    reader.report_capture_job(self.descriptor_path)

    def test_materialized_pair_copy_must_match_captured_bytes(self):
        pair_path, manifest = self._pair_manifest()
        copy_path = self.root / "final-copy.pdb"
        final_path = self.root / manifest["final"]["path"]
        copy_path.write_bytes(final_path.read_bytes() + b"\n")
        manifest["final"]["path"] = copy_path.name
        _write(pair_path, manifest)
        self._descriptor(pair=_pin(pair_path, "pair.json"))
        with self.assertRaisesRegex(JobEvidenceError, "pair output_model path does not name captured role"):
            reader.report_capture_job(self.descriptor_path)

    def test_byte_equal_dataset_copy_cannot_replace_a_retained_role(self):
        pair_path, manifest = self._pair_manifest()
        copy_path = self.root / "equal-data-copy.mtz"
        original_path = self.root / manifest["datasets"][0]["path"]
        copy_path.write_bytes(original_path.read_bytes())
        manifest["datasets"][0]["path"] = copy_path.name
        _write(pair_path, manifest)
        self._descriptor(pair=_pin(pair_path, "pair.json"))
        with self.assertRaisesRegex(JobEvidenceError, "pair input_data path does not name captured role"):
            reader.report_capture_job(self.descriptor_path)

    def test_capture_claims_cannot_be_replaced_by_pair_claims(self):
        pair_path, manifest = self._pair_manifest()
        manifest["reported_claims"] = [{"claim": "improved"}]
        _write(pair_path, manifest)
        self._descriptor(pair=_pin(pair_path, "pair.json"))
        with self.assertRaisesRegex(JobEvidenceError, "pair context must come from retained source roles"):
            reader.report_capture_job(self.descriptor_path)

    def test_incomplete_capture_refuses_a_requested_pair(self):
        pair_path, _ = self._pair_manifest()
        native_path = self.capture_root / "jobs/refine/native-result.json"
        native = _read(native_path)
        native["native_returncode"] = 1
        _write(native_path, native)
        _reseal_inventory(self.capture_root, derive=True)
        self._descriptor(pair=_pin(pair_path, "pair.json"))
        self.assertFalse(capture.replay_capture(self.capture_root)["complete"])
        with self.assertRaisesRegex(JobEvidenceError, "incomplete capture has no admitted final pair"):
            reader.report_capture_job(self.descriptor_path)

    def test_pair_absence_reason_cannot_hide_completion_state(self):
        self._descriptor(reason=reader.PAIR_ABSENCE_INCOMPLETE)
        with self.assertRaisesRegex(JobEvidenceError, "pair absence reason differs"):
            reader.report_capture_job(self.descriptor_path)

    def test_descriptor_and_pair_manifest_must_stay_outside_capture(self):
        descriptor = _read(self.descriptor_path)
        descriptor["evidence_root"] = ".."
        nested_descriptor = self.capture_root / "descriptor.json"
        _write(nested_descriptor, descriptor)
        with mock.patch.object(reader.capture, "replay_capture", side_effect=AssertionError("not admitted")):
            with self.assertRaisesRegex(JobEvidenceError, "descriptor must be outside"):
                reader.report_capture_job(nested_descriptor)
        nested_descriptor.unlink()
        descriptor = _read(self.descriptor_path)
        descriptor["pair_manifest"] = {"path": "capture/pair.json", "sha256": "0" * 64, "bytes": 0}
        descriptor["pair_unavailable_reason"] = None
        _write(self.descriptor_path, descriptor)
        with mock.patch.object(reader.capture, "replay_capture", side_effect=AssertionError("not admitted")):
            with self.assertRaisesRegex(JobEvidenceError, "pair manifest must be outside"):
                reader.report_capture_job(self.descriptor_path)

    def test_complete_capture_inventory_must_stay_stable_after_replay(self):
        replay = capture.replay_capture
        original_descriptor = _read(self.descriptor_path)
        for mutation in ("changed", "added", "missing"):
            with self.subTest(mutation=mutation):
                case_root = self.root / ("inventory-" + mutation)
                case_root.mkdir()
                case_capture = case_root / "capture"
                _fixture(case_capture)
                descriptor_path = case_root / "descriptor.json"
                descriptor = copy.deepcopy(original_descriptor)
                descriptor["source_manifest"] = _pin(case_capture / "manifest.json", "capture/manifest.json")
                descriptor["job_ref"] = (
                    f"retained:sha256:{descriptor['source_manifest']['sha256']}#phenix-refine"
                )
                _write(descriptor_path, descriptor)

                def replay_then_mutate(root):
                    report = replay(root)
                    self.assertTrue(report["complete"])
                    self.assertEqual(report["evidence_origin"], "owned_synthetic_fixture")
                    native = _read(root / "jobs/refine/native-result.json")
                    stdout_path = root / native["stdout"]["artifact"]
                    self.assertTrue(stdout_path.is_file())
                    if mutation == "changed":
                        stdout_path.write_bytes(stdout_path.read_bytes() + b"\nchanged after replay\n")
                    elif mutation == "added":
                        (root / "unselected-after-replay.bin").write_bytes(b"added after replay\n")
                    else:
                        stdout_path.unlink()
                    return report

                with mock.patch.object(reader.capture, "replay_capture", side_effect=replay_then_mutate):
                    with self.assertRaisesRegex(
                        JobEvidenceError, "capture inventory changed during report assembly"
                    ):
                        reader.report_capture_job(descriptor_path)

    def test_descriptor_mutation_during_replay_is_refused(self):
        replay = capture.replay_capture

        def replay_then_change(root):
            report = replay(root)
            descriptor = _read(self.descriptor_path)
            descriptor["import_id"] = "changed-after-admission"
            _write(self.descriptor_path, descriptor)
            return report

        with mock.patch.object(reader.capture, "replay_capture", side_effect=replay_then_change):
            with self.assertRaisesRegex(JobEvidenceError, "admitted source changed"):
                reader.report_capture_job(self.descriptor_path)

    def test_duplicate_descriptor_keys_are_refused(self):
        descriptor = _read(self.descriptor_path)
        text = json.dumps(descriptor)
        text = text.replace('"schema_version": "1"', '"schema_version": "1", "schema_version": "1"', 1)
        self.descriptor_path.write_text(text, encoding="utf-8")
        with self.assertRaises(JobEvidenceError):
            reader.report_capture_job(self.descriptor_path)

    def test_symlink_source_manifest_is_refused(self):
        link = self.root / "manifest.json"
        link.symlink_to(self.capture_root / "manifest.json")
        descriptor = _read(self.descriptor_path)
        descriptor["source_manifest"]["path"] = "manifest.json"
        _write(self.descriptor_path, descriptor)
        with self.assertRaises(JobEvidenceError):
            reader.report_capture_job(self.descriptor_path)


if __name__ == "__main__":
    unittest.main()
