#!/usr/bin/env python3
"""Hermetic observer-source and supplied-trace tests; never runs native Probe."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import onesar_probe_observer as observer


def node(node_id: int, *, flags: int = 3, parent: int = 0, name: bytes = b" CA ", x: str = "0x1p+0") -> str:
    """One owned synthetic node; bounded native-string hex preserves spaces."""
    return "\t".join([
        "N", str(node_id), str(parent), str(flags), "0", "5" if parent else "6", "0", "1", "1",
        b"A".hex(), b"    ".hex(), b"   1".hex(), b"ALA".hex(),
        name.hex(), b" ".hex(), b" ".hex(), x, "0x0p+0", "0x0p+0", "0x1p+0", "0x1.4p+4", str(int(parent > 0)),
    ])


def trace(*, generated: bool = False, count: bool = False) -> bytes:
    """A complete owned trace, including a selected atom with no contact row."""
    original = [node(1), node(2, flags=2, name=b" O  ")]
    extra = [node(3, flags=2, parent=2, name=b" H? "), node(4, flags=2, parent=2, name=b" H? ", x="0x1.8p+0")] if generated else []
    effective = original + extra
    rows = [observer.TRACE_HEADER, "B\toriginal", *original, "E\toriginal\t2"]
    if generated:
        rows += ["G\t3\t2", "G\t4\t2"]
    rows += ["B\teffective", *effective, f"E\teffective\t{len(effective)}"]
    if count:
        rows += ["B\tcount", *effective, f"E\tcount\t{len(effective)}", f"C\t1\t1\t{len(effective)}"]
    rows.append(f"Z\t2\t{len(extra)}\t{2 + len(effective) * (2 if count else 1)}\t{int(count)}")
    return ("\n".join(rows) + "\n").encode("ascii")


class ObserverTraceTests(unittest.TestCase):
    def test_complete_original_population_does_not_depend_on_contacts(self):
        result = observer.parse_observer_trace(trace())
        self.assertEqual([item["id"] for item in result["phases"]["original"]], [1, 2])
        self.assertEqual(result["phases"]["original"][0]["flags"], 3)
        self.assertFalse(result["installed_binary_internals_attested"])
        self.assertFalse(result["scientific_comparison_admitted"])

    def test_duplicate_phantom_labels_have_distinct_native_ids_and_parent(self):
        result = observer.parse_observer_trace(trace(generated=True))
        extras = [item for item in result["phases"]["effective"] if item["generated"]]
        self.assertEqual([item["id"] for item in extras], [3, 4])
        self.assertEqual([item["parent_id"] for item in extras], [2, 2])
        self.assertEqual(extras[0]["atomname_hex"], extras[1]["atomname_hex"])
        self.assertNotEqual(extras[0]["coordinates"], extras[1]["coordinates"])
        self.assertEqual(len(result["phases"]["original"]), 2)

    def test_count_uses_every_flagged_node_not_label_deduplication(self):
        raw = trace(generated=True, count=True).replace(b"C\t1\t1\t4", b"C\t2\t4\t4")
        result = observer.parse_observer_trace(raw)
        self.assertEqual(result["counts"], [{"flag": 2, "cardinality": 4, "visited": 4}])
        self.assertEqual(len(result["phases"]["count"]), 4)

    def test_missing_partial_or_followed_footer_refused(self):
        raw = trace()
        variants = [b"", raw.rsplit(b"Z\t", 1)[0], raw[:-1], raw + b"\n", raw.replace(b"Z\t2\t0\t4\t0", b"Z\t2\t0\t3\t0")]
        for variant in variants:
            with self.subTest(raw=variant), self.assertRaises(ValueError):
                observer.parse_observer_trace(variant)

    def test_missing_duplicate_or_unordered_phase_refused(self):
        raw = trace()
        variants = [raw.replace(b"B\teffective", b"B\toriginal"), raw.replace(b"E\toriginal\t2\n", b""), raw.replace(b"E\teffective\t2", b"E\teffective\t3")]
        for variant in variants:
            with self.subTest(raw=variant), self.assertRaises(ValueError):
                observer.parse_observer_trace(variant)

    def test_missing_generated_event_and_foreign_parent_refused(self):
        raw = trace(generated=True)
        variants = [raw.replace(b"G\t3\t2\n", b""), raw.replace(b"G\t3\t2", b"G\t3\t9"), raw.replace(b"G\t4\t2", b"G\t3\t2")]
        for variant in variants:
            with self.subTest(raw=variant), self.assertRaises(ValueError):
                observer.parse_observer_trace(variant)

    def test_omitted_or_duplicated_effective_node_refused(self):
        raw = trace(generated=True)
        phantom = node(4, flags=2, parent=2, name=b" H? ", x="0x1.8p+0").encode("ascii") + b"\n"
        variants = [raw.replace(phantom, b""), raw.replace(phantom, phantom + phantom)]
        for variant in variants:
            with self.subTest(raw=variant), self.assertRaises(ValueError):
                observer.parse_observer_trace(variant)

    def test_count_failure_missing_event_and_cardinality_refused(self):
        raw = trace(count=True)
        variants = [raw.replace(b"C\t1\t1\t2\n", b""), raw.replace(b"C\t1\t1\t2", b"C\t1\t2\t2"), raw.replace(b"C\t1\t1\t2", b"C\t1\t1\t1")]
        for variant in variants:
            with self.subTest(raw=variant), self.assertRaises(ValueError):
                observer.parse_observer_trace(variant)

    def test_non_ascii_nonfinite_and_malformed_identity_refused(self):
        raw = trace()
        variants = [raw + b"\xff", raw.replace(b"0x1p+0", b"nan"), raw.replace(b"414c41", b"414c4100"), raw.replace(b"N\t1\t0", b"N\t+1\t0")]
        for variant in variants:
            with self.subTest(raw=variant), self.assertRaises(ValueError):
                observer.parse_observer_trace(variant)

    def test_non_lf_record_separators_refused(self):
        raw = trace()
        for separator in (b"\x0b", b"\x0c", b"\x1c", b"\x1d", b"\x1e"):
            with self.subTest(separator=separator), self.assertRaises(ValueError):
                observer.parse_observer_trace(raw.replace(b"\n", separator, 1))


class ObserverSourceAndBuildTests(unittest.TestCase):
    def test_compiler_environment_receipt_matches_each_actual_invocation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            compiler = root / "owned-compiler"
            compiler.write_bytes(b"owned compiler fixture, never executed")
            output = root / "build"
            observed_environments = []

            def fake_run(argv, stdout, **kwargs):
                observed_environments.append(dict(kwargs["env"]))
                Path(stdout).write_bytes(b"owned compiler output\n")
                kwargs["stderr"].write(b"")
                if "-o" in argv:
                    Path(argv[argv.index("-o") + 1]).write_bytes(b"owned executable fixture")
                return subprocess.CompletedProcess(argv, 0)

            with patch.dict(os.environ, {"SDKROOT": "/owned/unselected-sdk", "CPATH": "/owned/unselected-include"}), patch.object(observer.toolchain, "run_to_file", side_effect=fake_run):
                record = observer.build_observer(observer.DEFAULT_SOURCE_DIR, output, compiler)
            self.assertTrue(record["success"], record)
            self.assertEqual(len(observed_environments), 2)
            for observed in observed_environments:
                self.assertEqual(record["compiler_environment"], observed)

    def test_exact_committed_source_patch_and_original_preservation(self):
        sources = observer._source_closure(observer.DEFAULT_SOURCE_DIR)
        original = sources["probe.c"]
        patched = observer.patch_probe_source(original)
        self.assertIn(b"ProtStruct output-only observation", patched)
        for call in (b"t05_observer_begin(allMainAtoms);", b't05_observer_phase("effective", allMainAtoms);', b"t05_observer_generated(newH, orig, usesMovingAtoms);", b"t05_observer_count(theAtoms, srcFlag, ns);", b"t05_observer_finish();"):
            self.assertEqual(patched.count(call), 1)
        self.assertEqual(observer._sha256(original), observer.PROBE_SOURCE_SHA256)
        self.assertEqual(observer._source_closure(observer.DEFAULT_SOURCE_DIR)["probe.c"], original)
        with self.assertRaises(ValueError):
            observer.patch_probe_source(original + b"\n")

    def test_full_source_closure_is_pinned_not_only_probe_c(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory).resolve() / "source"
            shutil.copytree(observer.DEFAULT_SOURCE_DIR, source)
            (source / "select.c").write_bytes(b"modified owned fixture")
            with self.assertRaisesRegex(ValueError, "select.c"):
                observer._source_closure(source)

    def test_manifest_and_source_symlink_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory).resolve() / "source"
            shutil.copytree(observer.DEFAULT_SOURCE_DIR, source)
            manifest = source / "SOURCE_SHA256SUMS"
            original = manifest.read_bytes()
            manifest.write_bytes(original + b"\n")
            with self.assertRaises(ValueError):
                observer._source_closure(source)
            manifest.write_bytes(original)
            link = Path(directory).resolve() / "source-link"
            link.symlink_to(source, target_is_directory=True)
            with self.assertRaises(ValueError):
                observer._source_closure(link)

    def test_owned_fake_compiler_receipts_and_fresh_destination(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            compiler = root / "owned-compiler"
            compiler.write_bytes(b"owned compiler fixture, never executed")
            output = root / "build"
            seen = []

            def fake_run(argv, stdout, **kwargs):
                seen.append(argv)
                Path(stdout).write_bytes(b"owned fake compiler output\n")
                kwargs["stderr"].write(b"owned fake compiler diagnostic\n")
                if "-o" in argv:
                    Path(argv[argv.index("-o") + 1]).write_bytes(b"owned fake executable, never executed")
                return subprocess.CompletedProcess(argv, 0)

            with patch.object(observer.toolchain, "run_to_file", side_effect=fake_run):
                record = observer.build_observer(observer.DEFAULT_SOURCE_DIR, output, compiler)
                with self.assertRaises(FileExistsError):
                    observer.build_observer(observer.DEFAULT_SOURCE_DIR, output, compiler)
            self.assertTrue(record["success"], record)
            self.assertEqual(len(seen), 2)
            self.assertEqual(seen[0], [str(compiler), "--version"])
            self.assertEqual(len([arg for arg in seen[1] if arg.endswith(".c")]), 12)
            self.assertEqual(record, json.loads((output / "build.json").read_text()))
            self.assertEqual(len(record["source_sha256"]), 28)
            self.assertFalse(record["installed_binary_internals_attested"])

    def test_compile_failure_retained_without_success_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            compiler = root / "owned-compiler"
            compiler.write_bytes(b"owned compiler fixture")
            output = root / "failed-build"

            def fake_run(argv, stdout, **kwargs):
                Path(stdout).write_bytes(b"retained stdout\n")
                kwargs["stderr"].write(b"retained compile failure\n")
                return subprocess.CompletedProcess(argv, 0 if "--version" in argv else 1)

            with patch.object(observer.toolchain, "run_to_file", side_effect=fake_run):
                record = observer.build_observer(observer.DEFAULT_SOURCE_DIR, output, compiler)
            self.assertFalse(record["success"])
            self.assertEqual(record["commands"][-1]["returncode"], 1)
            self.assertEqual((output / "compile.stderr").read_bytes(), b"retained compile failure\n")
            self.assertFalse(json.loads((output / "build.json").read_text())["success"])


if __name__ == "__main__":
    unittest.main()
