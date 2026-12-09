#!/usr/bin/env python3
"""Owned regression fixtures for installed-smoke admission and historical claims.

The write-order tests replace only the installed-run boundary. The historical
predicate is exercised directly and unpatched. No installed package, native
tool, scientific input acquisition, provider or MCP process is needed.
"""

from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unittest
from unittest import mock


HELPER_PATH = Path(__file__).resolve().parent / "adhoc/refinement_package_smoke_2026_12_08.py"
SPEC = importlib.util.spec_from_file_location("owned_refinement_package_smoke", HELPER_PATH)
assert SPEC is not None and SPEC.loader is not None
smoke = importlib.util.module_from_spec(SPEC)
_bytecode_setting = sys.dont_write_bytecode
try:
    SPEC.loader.exec_module(smoke)
finally:
    sys.dont_write_bytecode = _bytecode_setting


def _write(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def _tree(root: Path) -> dict:
    """Record every entry in these small owned trees, including empty folders."""
    result = {}
    for directory, names, files in os.walk(root, followlinks=False):
        for name in [*names, *files]:
            path = Path(directory) / name
            key = path.relative_to(root).as_posix()
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                result[key] = ("symlink", os.readlink(path))
            elif stat.S_ISDIR(mode):
                result[key] = ("directory", stat.S_IMODE(mode))
            else:
                result[key] = ("file", stat.S_IMODE(mode), path.read_bytes())
    return result


class OutputAdmissionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.checkout = self.root / "owned-checkout"
        self.evidence = self.root / "owned-evidence"
        self.descriptors = self.root / "portable-descriptors"
        for directory in (self.checkout, self.evidence, self.descriptors):
            directory.mkdir()
        (self.checkout / "tracked-source.py").write_bytes(b"# Owned source marker.\n")
        (self.evidence / "retained.bin").write_bytes(b"Owned immutable evidence marker.\n")
        (self.evidence / "empty-directory").mkdir()
        self.paths = {}
        for label in ("historical", "complete", "incomplete"):
            path = self.descriptors / (label + ".json")
            _write(path, {"evidence_root": "../owned-evidence", "fixture": label})
            self.paths[label] = path

    def arguments(self, destination: Path) -> list[str]:
        return [
            "--source-root", str(self.checkout),
            "--historical-job", str(self.paths["historical"]),
            "--complete-job", str(self.paths["complete"]),
            "--incomplete-job", str(self.paths["incomplete"]),
            "--output-dir", str(destination),
        ]

    def invoke(self, destination: Path) -> int:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                return smoke.main(self.arguments(destination))
            except SystemExit as exc:
                return int(exc.code)

    def assert_protected_destination(self, protected: Path) -> None:
        before = {
            "checkout": _tree(self.checkout),
            "evidence": _tree(self.evidence),
            "descriptors": _tree(self.descriptors),
        }
        destination = protected / "must-not-be-created"
        with mock.patch.object(
            smoke, "run", side_effect=smoke.SmokeFailure("owned later admission refusal")
        ) as installed_run:
            result = self.invoke(destination)
        self.assertNotEqual(result, 0)
        self.assertFalse(destination.exists(), "Refused destination mutated its protected tree")
        self.assertEqual(_tree(self.checkout), before["checkout"])
        self.assertEqual(_tree(self.evidence), before["evidence"])
        self.assertEqual(_tree(self.descriptors), before["descriptors"])
        installed_run.assert_not_called()

    def test_checkout_destination_is_refused_before_any_write(self) -> None:
        self.assert_protected_destination(self.checkout)

    def test_evidence_destination_is_refused_before_any_write(self) -> None:
        self.assert_protected_destination(self.evidence)

    def test_external_destination_reaches_normal_receipt(self) -> None:
        destination = self.root / "permitted-output"
        before_checkout = _tree(self.checkout)
        before_evidence = _tree(self.evidence)
        before_descriptors = _tree(self.descriptors)

        def owned_installed_run(args, output):
            self.assertEqual(output, destination)
            self.assertTrue(output.is_dir())
            self.assertEqual(Path(args.complete_job), self.paths["complete"])
            _write(output / "owned-run.json", {"kind": "owned_write_order_fixture"})
            return {"kind": "owned_write_order_fixture", "protocol_checks_complete": True}

        with mock.patch.object(smoke, "run", side_effect=owned_installed_run) as installed_run:
            result = self.invoke(destination)
        self.assertEqual(result, 0)
        installed_run.assert_called_once()
        receipt = json.loads((destination / "complete.json").read_text())
        self.assertIs(receipt["accepted"], True)
        self.assertEqual(receipt["kind"], "owned_write_order_fixture")
        self.assertTrue((destination / "owned-run.json").is_file())
        self.assertFalse((destination / "failure.json").exists())
        self.assertEqual(_tree(self.checkout), before_checkout)
        self.assertEqual(_tree(self.evidence), before_evidence)
        self.assertEqual(_tree(self.descriptors), before_descriptors)


def _historical_fixture() -> tuple[dict, dict]:
    archive = {
        "path": "archive.zip",
        "sha256": smoke.ARCHIVE_SHA256,
        "bytes": smoke.ARCHIVE_BYTES,
    }
    roles = {
        "data/1sar.pdb": "input_model",
        "data/1sar.mtz": "input_data",
        "data/1sar_refined.pdb": "output_model",
        "data/1sar_refined.mtz": "output_data",
        "provenance/iter1_transcript.json": "request_transcript",
    }
    artifacts = []
    for member, (digest, size) in smoke.HISTORICAL_MEMBERS.items():
        kind = "pdb" if member.endswith(".pdb") else "mtz" if member.endswith(".mtz") else "artifact"
        artifacts.append({
            "role": roles[member],
            "member": member,
            "sha256": digest,
            "bytes": size,
            "archive": copy.deepcopy(archive),
            "subject_ref": kind + ":sha256:" + digest,
            "source_subject_ref": "artifact:cdba2c07-daff-4f60-ae96-12452b3a5fbb#" + member,
        })
    output = next(item for item in artifacts if item["role"] == "output_model")
    field_values = [
        ("program", 3, "REMARK   3   PROGRAM     : PHENIX (1.21.2_5419: ???)", "PHENIX (1.21.2_5419: ???)", None),
        ("r_work", 24, "REMARK   3   R VALUE            (WORKING SET) : 0.1759", 0.1759, "fraction"),
        ("r_free", 25, "REMARK   3   FREE R VALUE                     : 0.2364", 0.2364, "fraction"),
        ("r_work_and_free", 23, "REMARK   3   R VALUE     (WORKING + TEST SET) : 0.1819", 0.1819, "fraction"),
    ]
    fields = [{
        "name": name,
        "value": value,
        "unit": unit,
        "status": "producer_reported_not_independent_measurement",
        "subject_ref": output["subject_ref"],
        "source": {"artifact": copy.deepcopy(output), "line": line, "text": text},
    } for name, line, text, value, unit in field_values]
    descriptor = {
        "schema_version": "1",
        "import_id": "owned_unattached_historical_fixture",
        "source_kind": "onesar_iter1_archive_v1",
        "evidence_root": "owned-history",
        "source_archive": copy.deepcopy(archive),
        "artifacts": copy.deepcopy(artifacts),
        "job_ref": "owned:historical:iter1",
        "subject_ref": artifacts[0]["subject_ref"],
        "pair_manifest": None,
        "pair_unavailable_reason": "owned_unattached_fixture",
    }
    report = {
        "assessment_verdict_status": "informational",
        "pass_criterion_bindings": [],
        "job": {
            "source_kind": "onesar_iter1_archive_v1",
            "synthetic": False,
            "state": "unknown_no_execution_receipt",
            "completed_execution": None,
            "program_requested": "phenix.refine",
            "execution_provenance": "incomplete",
        },
        "retained_evidence_verification": {
            "status": "archive_and_five_members_verified",
            "artifacts_verified": 5,
            "independent_scientific_validation": False,
            "execution_attested": False,
        },
        "artifacts": artifacts,
        "observed": {
            "reported_version": "1.21.2_5419",
            "version_status": "producer_header_not_executable_attestation",
            "execution": {key: None for key in (
                "actual_argv", "actual_cwd", "effective_phil", "exit_status", "stdout", "stderr",
                "executable_identity", "recorded_execution_at", "matching_tool_result",
            )},
            "producer_header_fields": fields,
        },
        "dates": {"recorded_execution_at": None},
        "requested": {"program": "phenix.refine"},
        "pair_assessment": None,
        "coverage": {"pair": "unavailable", "pair_unavailable_reason": "owned_unattached_fixture"},
    }
    return report, descriptor


class HistoricalHeaderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.package = Path(self.temporary.name).resolve()

    def test_genuine_unattached_header_claims_remain_producer_reported(self) -> None:
        report, descriptor = _historical_fixture()
        before = copy.deepcopy((report, descriptor))
        result = smoke.check_historical(report, descriptor, self.package)
        self.assertEqual(result["kind"], "historical_requested_job")
        self.assertIs(result["execution_attested"], False)
        self.assertEqual((report, descriptor), before)
        fields = report["observed"]["producer_header_fields"]
        self.assertEqual({item["name"] for item in fields}, {"program", "r_work", "r_free", "r_work_and_free"})
        self.assertTrue(all(item["status"] == "producer_reported_not_independent_measurement" for item in fields))

    def test_header_claim_mutations_have_specific_refusals(self) -> None:
        cases = {
            "missing_list": "Historical producer-header field set is incomplete",
            "missing_name": "Historical producer-header field set is incomplete",
            "duplicate_name": "Historical producer-header names are duplicated",
            "promoted_status": "Historical producer-header status was promoted: r_free",
            "wrong_subject": "Historical producer-header subject differs from retained output: r_free",
            "wrong_artifact": "Historical producer-header artifact differs from retained output: r_free",
            "wrong_value": "Historical producer-header value or unit differs: r_free",
            "wrong_unit": "Historical producer-header value or unit differs: r_free",
            "wrong_line": "Historical producer-header source locator differs: r_free",
            "wrong_text": "Historical producer-header source locator differs: r_free",
        }
        for mutation, expected in cases.items():
            with self.subTest(mutation=mutation):
                report, descriptor = _historical_fixture()
                fields = report["observed"]["producer_header_fields"]
                field = next(item for item in fields if item["name"] == "r_free")
                if mutation == "missing_list":
                    del report["observed"]["producer_header_fields"]
                elif mutation == "missing_name":
                    fields.remove(field)
                elif mutation == "duplicate_name":
                    fields.append(copy.deepcopy(field))
                elif mutation == "promoted_status":
                    field["status"] = "independently_verified"
                elif mutation == "wrong_subject":
                    field["subject_ref"] = descriptor["subject_ref"]
                elif mutation == "wrong_artifact":
                    field["source"]["artifact"] = copy.deepcopy(report["artifacts"][0])
                elif mutation == "wrong_value":
                    field["value"] = 0.2116
                elif mutation == "wrong_unit":
                    field["unit"] = "percent"
                elif mutation == "wrong_line":
                    field["source"]["line"] = 24
                else:
                    field["source"]["text"] = field["source"]["text"].replace("0.2364", "0.2116")
                before = copy.deepcopy((report, descriptor))
                with self.assertRaisesRegex(smoke.SmokeFailure, "^" + re.escape(expected) + "$"):
                    smoke.check_historical(report, descriptor, self.package)
                self.assertEqual((report, descriptor), before)


if __name__ == "__main__":
    unittest.main()
