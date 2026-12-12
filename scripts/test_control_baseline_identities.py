#!/usr/bin/env python3
"""Hermetic identity/claim guards; synthetic cache fixtures are not native data."""

from __future__ import annotations

import copy
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/adhoc/check_control_baseline_identities_2026_12_12.py"
SPEC = importlib.util.spec_from_file_location("control_baseline_identities", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


class RetainedRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads((ROOT / checker.RECORD).read_text(encoding="utf-8"))

    def test_committed_record_without_external_cache(self):
        with patch.object(checker, "_file_identity", side_effect=AssertionError("external cache unexpectedly read")):
            result = checker.check_record(ROOT, self.record)
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["mode"], "retained_record_source_joins_only")
        self.assertEqual(result["record_entries_checked"], 12)
        self.assertEqual(result["cache_files_reobserved"], 0)
        self.assertFalse(result["cache_scope_complete"])
        self.assertIsNone(result["historical_match_count_in_reobserved_subset"])
        self.assertFalse(result["reflection_membership_independently_verified"])
        self.assertFalse(result["scientific_admission"])

    def test_ten_matches_and_two_unbridged_mismatches(self):
        entries = self.record["entries"]
        self.assertEqual(sum(item["historical_identity_match"] for item in entries), 10)
        different = [item for item in entries if not item["historical_identity_match"]]
        self.assertEqual([(item["case_id"], item["role"]) for item in different], [("7R2H", "mtz"), ("6Q01", "mtz")])
        for item in different:
            chain = item["later_chain"]
            self.assertEqual(chain["round6_post_strip_sha256"], chain["round8_pre_write_sha256"])
            self.assertEqual(item["observed"]["sha256"], chain["round8_post_write_sha256"])
            self.assertNotEqual(item["observed"]["sha256"], item["historical_reference"]["sha256"])
            self.assertIsNone(chain["round6_pre_strip_sha256"])
            self.assertFalse(chain["bridge_to_round4"])

    def test_subject_role_and_filename_substitutions(self):
        for field, value in (("case_id", "2VXN"), ("role", "cif"), ("filename", "../7r2h.pdb")):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.record)
                changed["entries"][0][field] = value
                with self.assertRaisesRegex(ValueError, "case/role identity"):
                    checker.check_record(ROOT, changed)

    def test_missing_or_duplicate_entry(self):
        missing = copy.deepcopy(self.record)
        missing["entries"].pop()
        with self.assertRaisesRegex(ValueError, "exactly twelve"):
            checker.check_record(ROOT, missing)
        duplicate = copy.deepcopy(self.record)
        duplicate["entries"][1] = duplicate["entries"][0]
        with self.assertRaisesRegex(ValueError, "case/role identity"):
            checker.check_record(ROOT, duplicate)

    def test_observed_hash_and_size(self):
        for field, value in (("sha256", "0" * 64), ("bytes", 1)):
            with self.subTest(field=field, value=value):
                changed = copy.deepcopy(self.record)
                changed["entries"][0]["observed"][field] = value
                with self.assertRaisesRegex(ValueError, "observed identity"):
                    checker.check_record(ROOT, changed)

    def test_historical_search_citation_artifacts(self):
        context = self.record["historical_search_context"]
        commit = "70b30e21f7904510ea9e3721671ce0ad69bc8a3f"
        matrix_path = "ref/research/data/retained_case_evaluator_qualification_2026-12-12.json"
        report_path = "ref/research/retained_case_evaluator_qualification_2026-12-12.md"
        prefix = f"https://github.com/CultureBotAI/protstruct_review/blob/{commit}/"
        for field, expected in (
            ("matrix_path", matrix_path),
            ("matrix_url", prefix + matrix_path),
            ("report_url", prefix + report_path),
        ):
            with self.subTest(field=field):
                self.assertEqual(context.get(field), expected)
        self.assertEqual(context["matrix_commit"], commit)
        self.assertEqual(context["matrix_blob"], "55ae0817aa46562c4ca23b55f12e9cb68ccdbbf3")
        self.assertEqual(context["matrix_sha256"], "1e8bb44f3e6315abbc8a5667cfb3771018c43ddd72f4270e9b615a91da8f64f6")

    def test_historical_search_context_substitution_refused(self):
        report_path = "ref/research/retained_case_evaluator_qualification_2026-12-12.md"
        report_url = "https://github.com/CultureBotAI/protstruct_review/blob/70b30e21f7904510ea9e3721671ce0ad69bc8a3f/" + report_path
        for field, value in (
            ("matrix_path", report_path),
            ("matrix_url", report_url),
            ("report_url", "https://example.invalid/unrelated-report.md"),
            ("matrix_sha256", "254c480ec72bc7fc979e5bc87520498385e9ec891f6ea6da6dfbd81f210b1a72"),
        ):
            changed = copy.deepcopy(self.record)
            changed["historical_search_context"][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "complete baseline record"):
                checker.check_record(ROOT, changed)

    def test_historical_match_boolean_is_not_integer_one(self):
        changed = copy.deepcopy(self.record)
        self.assertIs(changed["entries"][0]["historical_identity_match"], True)
        changed["entries"][0]["historical_identity_match"] = 1
        self.assertEqual(1, True)  # A plain Python equality guard would miss this.
        with self.assertRaisesRegex(ValueError, "per-file historical disposition"):
            checker.check_record(ROOT, changed)

    def test_historical_hash_or_role_label_cannot_be_promoted(self):
        for field, value in (("sha256", "0" * 64), ("identity_scope", "authenticated Round 4 execution-time digest")):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.record)
                changed["entries"][1]["historical_reference"][field] = value
                with self.assertRaisesRegex(ValueError, "historical role/hash binding"):
                    checker.check_record(ROOT, changed)

    def test_chain_substitution_and_false_bridge(self):
        for field, value in (("round8_pre_write_sha256", "0" * 64), ("round6_pre_strip_sha256", "1" * 64), ("bridge_to_round4", True)):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.record)
                changed["entries"][1]["later_chain"][field] = value
                with self.assertRaisesRegex(ValueError, "Round 6/8 chain and gap"):
                    checker.check_record(ROOT, changed)

    def test_expected_mismatch_cannot_be_relabelled_match(self):
        changed = copy.deepcopy(self.record)
        changed["entries"][1]["historical_identity_match"] = True
        with self.assertRaisesRegex(ValueError, "per-file historical disposition"):
            checker.check_record(ROOT, changed)
        changed["summary"]["exact_historical_matches"] = 11
        with self.assertRaisesRegex(ValueError, "match/mismatch summary"):
            checker.check_record(ROOT, changed)

    def test_source_reference_and_scientific_promotion(self):
        source = copy.deepcopy(self.record)
        source["sources"]["round2"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "source bindings"):
            checker.check_record(ROOT, source)
        for field in ("scientific_admission", "reflection_membership_independently_verified", "round4_mtz_bridge_established"):
            changed = copy.deepcopy(self.record)
            changed["limits"][field] = True
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "claim limits"):
                checker.check_record(ROOT, changed)

    def test_changed_source_bytes_refused(self):
        with tempfile.TemporaryDirectory(prefix="control-source-") as directory:
            root = Path(directory).resolve()
            first = checker.SOURCES["round2"]
            target = root / first["path"]
            target.parent.mkdir(parents=True)
            target.write_bytes((ROOT / first["path"]).read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "historical source digest mismatch: round2"):
                checker.check_record(root, self.record)

    def test_case_requires_supplied_cache(self):
        with self.assertRaisesRegex(ValueError, "--case requires --cache-dir"):
            checker.check_record(ROOT, self.record, case="2VXN")


class SyntheticCacheTests(unittest.TestCase):
    """Owned text fixtures test byte admission only; no structural claim is made."""

    def _fixture(self, directory):
        entries = []
        for case in checker.CASES:
            for role, suffix in checker.ROLES.items():
                filename = case.lower() + suffix
                raw = f"synthetic identity fixture: {case}/{role}\n".encode()
                (directory / filename).write_bytes(raw)
                entries.append({"case_id": case, "role": role, "filename": filename,
                                "observed": {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}})
        return entries

    def _record_fixture(self, directory):
        """Only the expected historical fixture is replaced, never admission."""
        record = json.loads((ROOT / checker.RECORD).read_text(encoding="utf-8"))
        record["observation_scope"] = "owned synthetic byte fixture; not native or historical evidence"
        for entry, fixture in zip(record["entries"], self._fixture(directory), strict=True):
            entry["observed"] = fixture["observed"]
            entry["historical_reference"]["sha256"] = (
                fixture["observed"]["sha256"] if entry["historical_identity_match"] else
                hashlib.sha256(f"synthetic earlier input: {entry['filename']}".encode()).hexdigest()
            )
            if entry["later_chain"] is not None:
                chain = entry["later_chain"]
                prior = hashlib.sha256(f"synthetic post-strip input: {entry['filename']}".encode()).hexdigest()
                chain["round6_post_strip_sha256"] = prior
                chain["round8_pre_write_sha256"] = prior
                chain["round8_post_write_sha256"] = fixture["observed"]["sha256"]
        return record

    def test_complete_and_partial_owned_cache_through_check_record(self):
        with tempfile.TemporaryDirectory(prefix="control-cache-") as directory:
            root = Path(directory).resolve()
            record = self._record_fixture(root)
            with patch.object(checker, "_expected_record", return_value=record):
                complete = checker.check_record(ROOT, record, cache_dir=root)
                self.assertEqual(complete["status"], "verified")
                self.assertEqual(complete["mode"], "source_and_supplied_cache")
                self.assertEqual(complete["record_entries_checked"], 12)
                self.assertEqual(complete["cache_files_reobserved"], 12)
                self.assertIs(complete["cache_scope_complete"], True)
                self.assertIsNone(complete["partial_cache_case"])
                self.assertEqual(complete["historical_match_count_in_reobserved_subset"], 10)
                self.assertEqual(complete["historical_mismatch_count_in_reobserved_subset"], 2)
                for case, matches, mismatches in (("2VXN", 4, 0), ("7R2H", 3, 1)):
                    with self.subTest(case=case):
                        partial = checker.check_record(ROOT, record, cache_dir=root, case=case)
                        self.assertEqual(partial["mode"], "source_and_supplied_cache")
                        self.assertEqual(partial["record_entries_checked"], 12)
                        self.assertEqual(partial["cache_files_reobserved"], 4)
                        self.assertIs(partial["cache_scope_complete"], False)
                        self.assertEqual(partial["partial_cache_case"], case)
                        self.assertEqual(partial["historical_match_count_in_reobserved_subset"], matches)
                        self.assertEqual(partial["historical_mismatch_count_in_reobserved_subset"], mismatches)
                        expected = [
                            {"case_id": entry["case_id"], "role": entry["role"],
                             "filename": entry["filename"], **entry["observed"]}
                            for entry in record["entries"] if entry["case_id"] == case
                        ]
                        self.assertEqual(partial["observed_files"], expected)
                        self.assertIs(partial["scientific_admission"], False)
                        self.assertIs(partial["reflection_membership_independently_verified"], False)
                self.assertEqual(len(complete["observed_files"]), 12)
                self.assertIs(complete["scientific_admission"], False)
                self.assertIs(complete["native_execution_performed"], False)

    def test_collect_record_requires_every_owned_file_and_exact_bytes(self):
        with tempfile.TemporaryDirectory(prefix="control-collect-") as directory:
            root = Path(directory).resolve()
            record = self._record_fixture(root)
            last = root / record["entries"][-1]["filename"]
            original = last.read_bytes()
            with patch.object(checker, "_expected_record", return_value=record):
                self.assertEqual(checker.collect_record(ROOT, root), record)
                last.write_bytes(original + b"changed")
                with self.assertRaisesRegex(ValueError, "supplied cache identity: 2vxn_validation.xml"):
                    checker.collect_record(ROOT, root)
                last.unlink()
                with self.assertRaisesRegex(ValueError, "supplied cache file unavailable: 2vxn_validation.xml"):
                    checker.collect_record(ROOT, root)
                last.write_bytes(original)
                self.assertEqual(checker.collect_record(ROOT, root), record)

    def test_emit_refuses_case_even_with_complete_owned_cache(self):
        with tempfile.TemporaryDirectory(prefix="control-emit-") as directory:
            root = Path(directory).resolve()
            record = self._record_fixture(root)
            with patch.object(checker, "_expected_record", return_value=record):
                stdout, stderr = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    result = checker.main(["--emit-record", "--cache-dir", str(root)])
                self.assertEqual(result, 0, stderr.getvalue())
                self.assertEqual(stderr.getvalue(), "")
                self.assertEqual(json.loads(stdout.getvalue()), record)
                stdout, stderr = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    result = checker.main(["--emit-record", "--cache-dir", str(root), "--case", "2VXN"])
                self.assertEqual(result, 2, stderr.getvalue())
                self.assertEqual(stdout.getvalue(), "")
                self.assertEqual(json.loads(stderr.getvalue()), {
                    "status": "refused",
                    "error": "--emit-record requires --cache-dir and all twelve files; no --case",
                })

    def test_one_byte_size_is_not_boolean_true(self):
        with tempfile.TemporaryDirectory(prefix="control-one-byte-") as directory:
            root = Path(directory).resolve()
            raw = b"x"
            (root / "one.pdb").write_bytes(raw)
            entry = {"case_id": "synthetic", "role": "model", "filename": "one.pdb",
                     "observed": {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": 1}}
            self.assertEqual(checker.verify_cache(root, [entry])[0]["bytes"], 1)
            changed = copy.deepcopy(entry)
            changed["observed"]["bytes"] = True
            self.assertEqual(changed["observed"], entry["observed"])
            with self.assertRaisesRegex(ValueError, "supplied cache identity: one.pdb"):
                checker.verify_cache(root, [changed])

    def test_cache_missing_changed_and_wrong_path(self):
        with tempfile.TemporaryDirectory(prefix="control-cache-") as directory:
            root = Path(directory).resolve()
            entries = self._fixture(root)
            first = root / entries[0]["filename"]
            original = first.read_bytes()
            first.write_bytes(original + b"changed")
            with self.assertRaisesRegex(ValueError, "supplied cache identity"):
                checker.verify_cache(root, entries)
            first.unlink()
            with self.assertRaisesRegex(ValueError, "supplied cache file unavailable"):
                checker.verify_cache(root, entries)
            changed = copy.deepcopy(entries)
            changed[0]["filename"] = "../escape.pdb"
            with self.assertRaisesRegex(ValueError, "literal cache filename"):
                checker.verify_cache(root, changed)

    def test_nonregular_cache_file_refused(self):
        with tempfile.TemporaryDirectory(prefix="control-cache-") as directory:
            root = Path(directory).resolve()
            entries = self._fixture(root)
            first = root / entries[0]["filename"]
            first.unlink()
            first.mkdir()
            with self.assertRaisesRegex(ValueError, "regular file required"):
                checker.verify_cache(root, entries)

    def test_symlink_to_exact_valid_cache_bytes_refused(self):
        with tempfile.TemporaryDirectory(prefix="control-symlink-") as directory:
            root = Path(directory).resolve()
            entries = self._fixture(root)
            self.assertEqual(len(checker.verify_cache(root, entries)), 12)
            first = root / entries[0]["filename"]
            target = root / "owned-valid-target.pdb"
            first.rename(target)
            self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(), entries[0]["observed"]["sha256"])
            self.assertEqual(target.stat().st_size, entries[0]["observed"]["bytes"])
            first.symlink_to(target.name)
            with self.assertRaisesRegex(ValueError, "regular file required"):
                checker.verify_cache(root, entries)

    def test_duplicate_json_keys_and_nonfinite_values_refused(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            checker._json(b'{"role":"model","role":"mtz"}')
        with self.assertRaisesRegex(ValueError, "nonfinite JSON constant"):
            checker._json(b'{"size":NaN}')

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO is POSIX-only")
    def test_fifo_record_refused_without_hanging(self):
        with tempfile.TemporaryDirectory(prefix="control-fifo-") as directory:
            fifo = Path(directory).resolve() / "record.json"
            os.mkfifo(fifo)
            result = subprocess.run([sys.executable, str(SCRIPT), "--record", str(fifo)],
                                    capture_output=True, text=True, timeout=5, check=False)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("regular file required", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_emit_requires_complete_supplied_cache(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--emit-record"],
                                capture_output=True, text=True, timeout=5, check=False)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("all twelve files", result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
