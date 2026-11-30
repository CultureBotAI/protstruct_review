#!/usr/bin/env python3
"""Stage 4 byte-boundary tests and optional all-seven public bundle replay.

Required render mode admits no missing/skipped integration. Ordinary mode
defers only when Matplotlib itself is absent; broken installed imports fail.
"""
from __future__ import annotations

# Keep the builder first among product imports so Stage 3 can bind cold origins.
import build_phenix_stage4_bundle as bundle

from contextlib import nullcontext
import errno
import hashlib
import importlib
import importlib.util
import json
import os
import py_compile
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from phenix_stage3_contracts import canonical_json_bytes, canonical_json_sha256

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_ENV = "PROTSTRUCT_STAGE4_RENDER_REQUIRED"

_GENERATION_IMPORT_INPUTS = (
    "ref/research/phenix_step1_user_selections_2026-11-15.md",
    "ref/research/data/phenix_stage2_2026-11-16/dev_exclusions.json",
    "ref/research/data/negative_control_round2_enrolled.json",
    "ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json",
)


def _copy_generation_import_closure(destination: Path) -> None:
    """Copy only owned source/import inputs, without claiming bundle replay."""
    for directory in ("scripts", "protstruct_review"):
        for path in (ROOT / directory).rglob("*.py"):
            relative = path.relative_to(ROOT).as_posix()
            _put(destination, relative, bundle._read_regular(ROOT, relative))
    for relative in _GENERATION_IMPORT_INPUTS:
        _put(destination, relative, bundle._read_regular(ROOT, relative))


def _generation_child(root: Path, body: str) -> subprocess.CompletedProcess[str]:
    """Fresh isolated interpreter; payload mocks below exercise only guards/I/O."""
    preamble = """
import pathlib, sys
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(root / "scripts"))
"""
    env = dict(os.environ)
    for name in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONPYCACHEPREFIX"):
        env.pop(name, None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["MPLBACKEND"] = "Agg"
    return subprocess.run(
        [sys.executable, "-I", "-B", "-c", preamble + body, str(root)],
        cwd=root, env=env, capture_output=True, text=True, timeout=120, check=False,
    )


_OWNED_WRITER_PREAMBLE = """
import build_phenix_stage4_bundle as b
from unittest import mock
owned_payloads = {b._MANIFEST_NAME: b'{}\\n', "owned.txt": b"owned\\n"}
with mock.patch.object(b, "build_stage4_bundle_payloads", return_value=owned_payloads) as call:
    b.write_stage4_bundle(root / "owned-output", repo_root=root)
    assert call.call_count == 1
assert (root / "owned-output" / "owned.txt").read_bytes() == b"owned\\n"
"""


class Stage4GenerationBoundaryTests(unittest.TestCase):
    """Owned source-generation and real writer I/O tests, not full bundle replay."""

    def test_import_edit_refusal_and_fresh_generation_use(self) -> None:
        modules = (
            ("build_phenix_stage4_bundle", "scripts/build_phenix_stage4_bundle.py"),
            ("phenix_stage2_runtime", "scripts/phenix_stage2_runtime.py"),
            ("phenix_stage4_manifest", "scripts/phenix_stage4_manifest.py"),
            ("phenix_stage4_stats", "scripts/phenix_stage4_stats.py"),
            ("phenix_stage4_plots", "scripts/phenix_stage4_plots.py"),
        )
        for module_id, relative in modules:
            with self.subTest(module=module_id), tempfile.TemporaryDirectory(
                dir=Path(tempfile.gettempdir()).resolve()
            ) as temporary:
                root = Path(temporary)
                _copy_generation_import_closure(root)
                source = root / relative
                source.write_bytes(
                    source.read_bytes()
                    + b'\n\ndef _owned_generation_token():\n    return "A"\n'
                )
                body = _OWNED_WRITER_PREAMBLE + f"""
module = sys.modules[{module_id!r}]
assert module._owned_generation_token() == "A"
source = root / {relative!r}
raw = source.read_bytes()
assert raw.count(b'return "A"') == 1
source.write_bytes(raw.replace(b'return "A"', b'return "B"'))
for entry in (b.write_stage4_bundle, b.verify_stage4_bundle):
    with mock.patch.object(b, "build_stage4_bundle_payloads") as call:
        try:
            entry(root / "owned-output", repo_root=root)
        except ValueError as error:
            assert {relative!r} in str(error), str(error)
        else:
            raise AssertionError("Changed generation was accepted")
        call.assert_not_called()
with mock.patch.object(b, "_capture_sources") as capture:
    try:
        b.build_stage4_bundle_payloads(root)
    except ValueError as error:
        assert {relative!r} in str(error), str(error)
    else:
        raise AssertionError("Changed generation reached a public build")
    capture.assert_not_called()
assert (root / "owned-output" / "owned.txt").read_bytes() == b"owned\\n"
print("OWNED_IMPORT_A_EDIT_B_REFUSED")
"""
                refusal = _generation_child(root, body)
                self.assertEqual(refusal.returncode, 0, refusal.stdout + refusal.stderr)
                self.assertIn("OWNED_IMPORT_A_EDIT_B_REFUSED", refusal.stdout)
                fresh = _generation_child(
                    root,
                    _OWNED_WRITER_PREAMBLE
                    + f"""
assert sys.modules[{module_id!r}]._owned_generation_token() == "B"
print("OWNED_FRESH_B_GUARD_AND_IO_OK")
""",
                )
                self.assertEqual(fresh.returncode, 0, fresh.stdout + fresh.stderr)
                self.assertIn("OWNED_FRESH_B_GUARD_AND_IO_OK", fresh.stdout)

    def test_partial_reload_origin_and_preloaded_module_refused(self) -> None:
        with tempfile.TemporaryDirectory(
            dir=Path(tempfile.gettempdir()).resolve()
        ) as temporary:
            root = Path(temporary)
            _copy_generation_import_closure(root)
            mutations = (
                'import importlib; importlib.reload(sys.modules["phenix_stage4_stats"])',
                'import importlib; importlib.reload(sys.modules["phenix_stage2_runtime"])',
                'sys.modules["phenix_stage4_plots"].__spec__.origin = str(root / "other.py")',
                'import types; sys.modules["phenix_stage4_manifest"] = types.ModuleType("foreign")',
            )
            for mutation in mutations:
                with self.subTest(mutation=mutation):
                    result = _generation_child(
                        root,
                        _OWNED_WRITER_PREAMBLE
                        + "\n" + mutation + """
for entry in (b.write_stage4_bundle, b.verify_stage4_bundle):
    with mock.patch.object(b, "build_stage4_bundle_payloads") as call:
        try:
            entry(root / "owned-output", repo_root=root)
        except ValueError as error:
            assert "generation or origin changed" in str(error), str(error)
        else:
            raise AssertionError("Changed module generation was accepted")
        call.assert_not_called()
print("OWNED_PARTIAL_GENERATION_REFUSED")
""",
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn("OWNED_PARTIAL_GENERATION_REFUSED", result.stdout)
            preloaded = _generation_child(root, """
import types
sys.modules["phenix_stage4_manifest"] = types.ModuleType("phenix_stage4_manifest")
try:
    import build_phenix_stage4_bundle
except ValueError as error:
    assert "preloaded Stage 4 module" in str(error), str(error)
else:
    raise AssertionError("Preloaded Stage 4 module was accepted")
print("OWNED_PRELOADED_MODULE_REFUSED")
""")
            self.assertEqual(preloaded.returncode, 0, preloaded.stdout + preloaded.stderr)
            self.assertIn("OWNED_PRELOADED_MODULE_REFUSED", preloaded.stdout)

    def test_runtime_normal_preload_source_restore_refused_and_fresh_import_bound(self) -> None:
        with tempfile.TemporaryDirectory(
            dir=Path(tempfile.gettempdir()).resolve()
        ) as temporary:
            root = Path(temporary)
            _copy_generation_import_closure(root)
            refused = _generation_child(root, """
source = root / "scripts/phenix_stage2_runtime.py"
current = source.read_bytes()
declaration = b"U08_FAILURE_STATUS_CODES: tuple[str, ...] = U08_STATUS_CODES[1:]"
assert current.count(declaration) == 1
older = current.replace(declaration, declaration.replace(b"[1:]", b"[2:]"))
try:
    source.write_bytes(older)
    import phenix_stage2_runtime as runtime
    assert runtime.U08_FAILURE_STATUS_CODES == runtime.U08_STATUS_CODES[2:]
finally:
    source.write_bytes(current)
assert source.read_bytes() == current
assert "build_phenix_stage3_bundle" not in sys.modules
try:
    import build_phenix_stage4_bundle
except ValueError as error:
    assert "preloaded Stage 4 module" in str(error), str(error)
    assert "phenix_stage2_runtime" in str(error), str(error)
else:
    raise AssertionError("Normally preloaded older runtime with restored source was accepted")
assert "build_phenix_stage3_bundle" not in sys.modules
assert not (root / "owned-output").exists()
print("OWNED_PRELOADED_RUNTIME_RESTORE_REFUSED")
""")
            self.assertEqual(refused.returncode, 0, refused.stdout + refused.stderr)
            self.assertIn("OWNED_PRELOADED_RUNTIME_RESTORE_REFUSED", refused.stdout)
            fresh = _generation_child(root, _OWNED_WRITER_PREAMBLE + """
import hashlib
runtime = sys.modules["phenix_stage2_runtime"]
assert runtime.U08_FAILURE_STATUS_CODES == runtime.U08_STATUS_CODES[1:]
assert "FAIL_PROCESS_CRASH_OR_NONZERO_EXIT" in runtime.U08_FAILURE_STATUS_CODES
assert b.stats.stats_contract()["failure_and_incommensurable_status_codes"] == list(
    runtime.U08_FAILURE_STATUS_CODES
)
relative = "scripts/phenix_stage2_runtime.py"
raw = (root / relative).read_bytes()
assert b._stage4_generation_receipt()["modules"][relative] == {
    "relpath": relative, "sha256": hashlib.sha256(raw).hexdigest(), "size_bytes": len(raw),
}
print("OWNED_FRESH_RUNTIME_SOURCE_BOUND")
""")
            self.assertEqual(fresh.returncode, 0, fresh.stdout + fresh.stderr)
            self.assertIn("OWNED_FRESH_RUNTIME_SOURCE_BOUND", fresh.stdout)

    def test_runtime_stale_timestamp_cache_is_bypassed(self) -> None:
        with tempfile.TemporaryDirectory(
            dir=Path(tempfile.gettempdir()).resolve()
        ) as temporary:
            root = Path(temporary)
            _copy_generation_import_closure(root)
            source = root / "scripts/phenix_stage2_runtime.py"
            current = source.read_bytes()
            declaration = b"U08_FAILURE_STATUS_CODES: tuple[str, ...] = U08_STATUS_CODES[1:]"
            self.assertEqual(current.count(declaration), 1)
            older = current.replace(declaration, declaration.replace(b"[1:]", b"[2:]"))
            self.assertEqual(len(older), len(current))
            source.write_bytes(older)
            observed = source.stat()
            cache = source.parent / "__pycache__" / (
                f"{source.stem}.{sys.implementation.cache_tag}.pyc"
            )
            cache.parent.mkdir()
            py_compile.compile(
                str(source), cfile=str(cache), doraise=True, optimize=0,
                invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP,
            )
            cached = cache.read_bytes()
            source.write_bytes(current)
            os.utime(source, ns=(observed.st_atime_ns, observed.st_mtime_ns))
            control = _generation_child(root, """
import phenix_stage2_runtime as runtime
assert runtime.U08_FAILURE_STATUS_CODES == runtime.U08_STATUS_CODES[2:]
print("OWNED_NORMAL_IMPORT_EXECUTED_STALE_RUNTIME_CACHE")
""")
            self.assertEqual(control.returncode, 0, control.stdout + control.stderr)
            self.assertIn("OWNED_NORMAL_IMPORT_EXECUTED_STALE_RUNTIME_CACHE", control.stdout)
            bound = _generation_child(root, _OWNED_WRITER_PREAMBLE + """
import hashlib
runtime = sys.modules["phenix_stage2_runtime"]
assert runtime.U08_FAILURE_STATUS_CODES == runtime.U08_STATUS_CODES[1:]
assert b.stats.stats_contract()["failure_and_incommensurable_status_codes"] == list(
    runtime.U08_FAILURE_STATUS_CODES
)
relative = "scripts/phenix_stage2_runtime.py"
raw = (root / relative).read_bytes()
loader = runtime.__loader__
assert loader.compiled_code_object == compile(
    raw, str(root / relative), "exec", flags=0, dont_inherit=True, optimize=sys.flags.optimize,
)
assert b._stage4_generation_receipt()["modules"][relative] == {
    "relpath": relative, "sha256": hashlib.sha256(raw).hexdigest(), "size_bytes": len(raw),
}
print("OWNED_STALE_RUNTIME_CACHE_BYPASSED")
""")
            self.assertEqual(bound.returncode, 0, bound.stdout + bound.stderr)
            self.assertIn("OWNED_STALE_RUNTIME_CACHE_BYPASSED", bound.stdout)
            self.assertEqual(cache.read_bytes(), cached)

    def test_stale_builder_timestamp_bytecode_refused(self) -> None:
        with tempfile.TemporaryDirectory(
            dir=Path(tempfile.gettempdir()).resolve()
        ) as temporary:
            root = Path(temporary)
            _copy_generation_import_closure(root)
            source = root / "scripts/build_phenix_stage4_bundle.py"
            raw_a = source.read_bytes() + (
                b'\n\ndef _owned_generation_token():\n    return "A"\n'
            )
            source.write_bytes(raw_a)
            observed = source.stat()
            cache = source.parent / "__pycache__" / (
                f"{source.stem}.{sys.implementation.cache_tag}.pyc"
            )
            cache.parent.mkdir()
            py_compile.compile(
                str(source), cfile=str(cache), doraise=True, optimize=0,
                invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP,
            )
            raw_b = raw_a.replace(b'return "A"', b'return "B"')
            self.assertEqual(len(raw_a), len(raw_b))
            source.write_bytes(raw_b)
            os.utime(source, ns=(observed.st_atime_ns, observed.st_mtime_ns))
            result = _generation_child(root, """
try:
    import build_phenix_stage4_bundle
except ValueError as error:
    assert "stale bytecode" in str(error), str(error)
else:
    raise AssertionError("Owned stale timestamp bytecode was accepted")
print("OWNED_STALE_BUILDER_REFUSED")
""")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("OWNED_STALE_BUILDER_REFUSED", result.stdout)

    def test_writer_rejects_shared_inode_before_any_output_write(self) -> None:
        """Mock only payload generation; invoke the actual public writer."""
        with tempfile.TemporaryDirectory(
            dir=Path(tempfile.gettempdir()).resolve()
        ) as temporary:
            root = Path(temporary)
            output = root / "output"
            output.mkdir()
            outside = root / "outside-sentinel.txt"
            outside.write_bytes(b"outside stays unchanged\n")
            untouched = output / "a-first.txt"
            untouched.write_bytes(b"inside stays unchanged\n")
            linked = output / "z-linked.txt"
            os.link(outside, linked)
            self.assertEqual(linked.stat().st_nlink, 2)
            payloads = {
                "a-first.txt": b"replacement would be wrong\n",
                "z-linked.txt": b"outside overwrite would be wrong\n",
                bundle._MANIFEST_NAME: b"{}\n",
            }
            with mock.patch.object(
                bundle, "build_stage4_bundle_payloads", return_value=payloads
            ) as payload_builder:
                with self.assertRaisesRegex(ValueError, "Hardlinked output entry"):
                    bundle.write_stage4_bundle(output, repo_root=ROOT)
                payload_builder.assert_called_once()
            self.assertEqual(outside.read_bytes(), b"outside stays unchanged\n")
            self.assertEqual(linked.read_bytes(), b"outside stays unchanged\n")
            self.assertEqual(untouched.read_bytes(), b"inside stays unchanged\n")
            self.assertFalse((output / bundle._MANIFEST_NAME).exists())
            linked.unlink()
            with mock.patch.object(
                bundle, "build_stage4_bundle_payloads", return_value=payloads
            ):
                bundle.write_stage4_bundle(output, repo_root=ROOT)
            self.assertEqual(outside.read_bytes(), b"outside stays unchanged\n")
            self.assertEqual(linked.read_bytes(), payloads["z-linked.txt"])
            self.assertEqual(linked.stat().st_nlink, 1)

    def test_writer_refuses_unreadable_directory_before_any_mutation(self) -> None:
        """Real denial normally; inject only that scandir error if privileges bypass it."""
        with tempfile.TemporaryDirectory(
            dir=Path(tempfile.gettempdir()).resolve()
        ) as temporary:
            root = Path(temporary)
            output = root / "output"
            restricted = output / "figures"
            restricted.mkdir(parents=True)
            outside = root / "outside-sentinel.txt"
            outside.write_bytes(b"outside stays unchanged\n")
            untouched = output / "a-first.txt"
            untouched.write_bytes(b"inside stays unchanged\n")
            linked = restricted / "owned.svg"
            os.link(outside, linked)
            self.assertEqual(linked.stat().st_nlink, 2)
            before = {path: path.read_bytes() for path in (outside, untouched, linked)}
            payloads = {
                "a-first.txt": b"replacement would be wrong\n",
                "figures/owned.svg": b"outside overwrite would be wrong\n",
                "later/new.txt": b"new directory must not be created\n",
                bundle._MANIFEST_NAME: b"{}\n",
            }
            original_mode = restricted.stat().st_mode & 0o7777
            real_scandir = os.scandir
            try:
                restricted.chmod(0o300)
                try:
                    with real_scandir(restricted) as entries:
                        list(entries)
                except PermissionError:
                    # Ordinary non-root path: payload generation alone is mocked.
                    enumeration_error = nullcontext()
                else:
                    # Root/capability-enabled environments can list mode 0300.
                    # Exercise the same failure using this owned directory only;
                    # the public writer and complete inventory logic remain real.
                    def deny_owned_directory(path):
                        if Path(path) == restricted:
                            raise PermissionError(
                                errno.EACCES, os.strerror(errno.EACCES), str(path),
                            )
                        return real_scandir(path)

                    enumeration_error = mock.patch.object(
                        bundle.os, "scandir", side_effect=deny_owned_directory,
                    )
                with enumeration_error, mock.patch.object(
                    bundle, "build_stage4_bundle_payloads", return_value=payloads,
                ) as payload_builder:
                    with self.assertRaises(PermissionError) as failure:
                        bundle.write_stage4_bundle(output, repo_root=ROOT)
                    self.assertEqual(failure.exception.filename, str(restricted))
                    payload_builder.assert_called_once()
            finally:
                restricted.chmod(original_mode)
            self.assertEqual(restricted.stat().st_mode & 0o7777, original_mode)
            for path, raw in before.items():
                self.assertEqual(path.read_bytes(), raw)
            self.assertEqual(linked.stat().st_nlink, 2)
            self.assertFalse((output / bundle._MANIFEST_NAME).exists())
            self.assertFalse((output / "later").exists())
            self.assertEqual(set(output.iterdir()), {untouched, restricted})
            self.assertEqual(set(restricted.iterdir()), {linked})


class Stage4NumericalRecipeTests(unittest.TestCase):
    def test_retained_join_recipe_uses_real_basis_only_api(self) -> None:
        """Exercise recipe/kernel compatibility, without upstream replay claims."""
        records, descriptors = {}, {}
        for key, relative in bundle._SOURCE_RECORD_PATHS.items():
            path = bundle.STAGE3_RELPATH + "/" + relative
            raw = bundle._read_regular(ROOT, path)
            record = bundle.parse_strict_json_bytes(raw, field_name=path)
            records[key] = record
            descriptors[key] = {
                "relpath": path,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "size_bytes": len(raw),
                "canonical_json_sha256": canonical_json_sha256(record),
            }
        join = bundle._build_join_receipt(records, descriptors)
        panel, _panel_sources = bundle._main_panel(join)
        ledger = bundle.stats.completion_ledger(panel)
        numerical = bundle._numerical_receipts(panel, ledger)
        basis = numerical["spline_basis"]
        self.assertEqual(basis["knots_angstrom"], [0.9, 1.5, 1.7, 2.8, 3.0, 3.5])
        self.assertEqual(basis["sample_size"], 1)
        self.assertEqual(basis["d_min_values"], [0.9])
        self.assertEqual(basis["basis_matrix"], [[1, 0, 0, 0, 0, 0]])
        self.assertIsNone(basis["synthetic_linear_projection"])
        self.assertIs(basis["live_spline_model_selected"], False)
        self.assertIs(basis["interpolates_study_outcomes"], False)


def _put(root: Path, relative: str, raw: bytes) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def _owned_upstream_tree(root: Path) -> tuple[dict, dict]:
    """Private verifier-I/O fixture, not a production verified source injection."""
    stage2 = {"manifest_sha256": "1" * 64, "source_pins": {}, "artifacts": []}
    stage3 = {
        "manifest_sha256": "2" * 64,
        "source_pins": {"stage2_dev_exclusions_manifest": {
            "relative_path": bundle.STAGE2_RELPATH + "/dev_exclusions.json",
            "sha256": "", "size_bytes": 0, "manifest_sha256": "3" * 64,
        }},
        "artifacts": [],
    }
    development = canonical_json_bytes({"manifest_sha256": "3" * 64}) + b"\n"
    dev_path = bundle.STAGE2_RELPATH + "/dev_exclusions.json"
    _put(root, dev_path, development)
    stage3["source_pins"]["stage2_dev_exclusions_manifest"].update({
        "sha256": hashlib.sha256(development).hexdigest(), "size_bytes": len(development),
    })
    stage2["artifacts"].append({
        "relative_path": "dev_exclusions.json", "bundle_relpath": dev_path,
        "sha256": hashlib.sha256(development).hexdigest(),
        "size_bytes": len(development), "artifact_kind": "dev_exclusions_manifest_json",
    })
    for index, (d_min, count) in enumerate(((0.89, 16), (0.9, 16), (1.1, 16), (1.5, 16), (2.8, 8))):
        name = f"owned_boundary_{index}.json"
        raw = canonical_json_bytes({"d_min": d_min, "cell_count": count}) + b"\n"
        full = bundle.STAGE2_RELPATH + "/" + name
        _put(root, full, raw)
        stage2["artifacts"].append({
            "relative_path": name, "bundle_relpath": full,
            "sha256": hashlib.sha256(raw).hexdigest(), "size_bytes": len(raw),
            "artifact_kind": "factorial_schedule_json",
        })
    for key in ("cohort", "pool"):
        path = bundle.STAGE3_RELPATH + "/" + key + ".json"
        raw = canonical_json_bytes({"dev_exclusions_manifest_sha256": "3" * 64}) + b"\n"
        _put(root, path, raw)
        stage3["artifacts"].append({
            "relative_path": key + ".json", "bundle_relpath": path,
            "sha256": hashlib.sha256(raw).hexdigest(), "size_bytes": len(raw),
            "artifact_kind": "owned_source",
        })
    _put(root, "ref/structural_criteria.yaml", b"pass_criterion_bindings: []\n")
    _put(root, bundle.STAGE2_RELPATH + "/bundle_manifest.json",
         canonical_json_bytes(stage2) + b"\n")
    _put(root, bundle.STAGE3_RELPATH + "/bundle_manifest.json",
         canonical_json_bytes(stage3) + b"\n")
    return stage2, stage3


class Stage4BundleBoundaryTests(unittest.TestCase):
    def test_exact_inventory_includes_empty_directories_and_nonregular_entries(self):
        expected = {"root.json": b"{}\n", "figures/owned.svg": b"<svg/>\n"}
        for mutation in ("missing", "extra_file", "extra_empty_directory", "changed_bytes",
                         "symlink_file", "symlink_directory", "fifo"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory(
                dir=Path(tempfile.gettempdir()).resolve()
            ) as directory:
                root = Path(directory)
                for relative, raw in expected.items():
                    _put(root, relative, raw)
                bundle._compare_payloads(root, expected)
                if mutation == "missing":
                    (root / "root.json").unlink()
                elif mutation == "extra_file":
                    (root / "extra.json").write_bytes(b"{}\n")
                elif mutation == "extra_empty_directory":
                    (root / "empty").mkdir()
                elif mutation == "changed_bytes":
                    (root / "root.json").write_bytes(b'{"resealed":true}\n')
                elif mutation == "symlink_file":
                    (root / "root.json").unlink()
                    (root / "root.json").symlink_to("figures/owned.svg")
                elif mutation == "symlink_directory":
                    (root / "alias").symlink_to("figures", target_is_directory=True)
                else:
                    os.mkfifo(root / "pipe")
                with self.assertRaises(ValueError):
                    bundle._compare_payloads(root, expected)

    def test_path_escape_and_nondirectory_components_are_rejected(self):
        with tempfile.TemporaryDirectory(dir=Path(tempfile.gettempdir()).resolve()) as directory:
            root = Path(directory)
            (root / "file").write_bytes(b"x")
            for relative in ("../escape", "/absolute", "file/../escape", "file/leaf"):
                with self.subTest(relative=relative), self.assertRaises(ValueError):
                    bundle._checked_path(root, relative, allow_missing=True)
            (root / "alias").symlink_to(root, target_is_directory=True)
            with self.assertRaises(ValueError):
                bundle._checked_path(root, "alias/leaf", allow_missing=True)

    def test_upstream_verifiers_once_and_file_internal_hashes_separate(self):
        with tempfile.TemporaryDirectory(dir=Path(tempfile.gettempdir()).resolve()) as directory:
            root = Path(directory)
            stage2, stage3 = _owned_upstream_tree(root)
            with (
                mock.patch.object(bundle.stage2, "verify_stage2_bundle", return_value=stage2) as verify2,
                mock.patch.object(bundle.stage3, "verify_stage3_bundle", return_value=stage3) as verify3,
                mock.patch.object(bundle, "_ADDITIONAL_SOURCE_PATHS", ("ref/structural_criteria.yaml",)),
                mock.patch.object(bundle, "_SOURCE_RECORD_PATHS", {"cohort": "cohort.json", "pool": "pool.json"}),
            ):
                snapshot = bundle._capture_sources(root)
            self.assertEqual(verify2.call_count, 1)
            self.assertEqual(verify3.call_count, 1)
            for stage_name, internal in (("stage2", "1" * 64), ("stage3", "2" * 64)):
                pin = snapshot["upstream_file_pins"][stage_name]
                self.assertEqual(pin["internal_manifest_sha256"], internal)
                self.assertEqual(pin["sha256"], hashlib.sha256((root / pin["relpath"]).read_bytes()).hexdigest())
                self.assertNotEqual(pin["sha256"], internal)
            self.assertEqual(len(snapshot["boundary_schedules"]), 5)
            bundle._recheck_snapshot(root, snapshot)
            source = root / "ref/structural_criteria.yaml"
            source.write_bytes(source.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "Pinned source changed"):
                bundle._recheck_snapshot(root, snapshot)

    def test_wrong_descriptor_join_fails_before_unrelated_missing_sources(self):
        with tempfile.TemporaryDirectory(dir=Path(tempfile.gettempdir()).resolve()) as directory:
            root = Path(directory)
            stage2, stage3 = _owned_upstream_tree(root)
            stage2["artifacts"][0]["bundle_relpath"] = bundle.STAGE2_RELPATH + "/different.json"
            _put(root, bundle.STAGE2_RELPATH + "/bundle_manifest.json",
                 canonical_json_bytes(stage2) + b"\n")
            with (
                mock.patch.object(bundle.stage2, "verify_stage2_bundle", return_value=stage2),
                mock.patch.object(bundle.stage3, "verify_stage3_bundle", return_value=stage3),
                self.assertRaisesRegex(ValueError, "relative_path and bundle_relpath disagree"),
            ):
                bundle._capture_sources(root)

    def test_self_consistent_mutation_is_not_trusted_expected_output(self):
        expected_record = {"value": 1, "frozen_result_free": False}
        expected_record["receipt_sha256"] = canonical_json_sha256(expected_record)
        expected = {"owned.json": canonical_json_bytes(expected_record) + b"\n"}
        with tempfile.TemporaryDirectory(dir=Path(tempfile.gettempdir()).resolve()) as directory:
            root = Path(directory)
            _put(root, "owned.json", expected["owned.json"])
            changed = {"value": 2, "frozen_result_free": False}
            changed["receipt_sha256"] = canonical_json_sha256(changed)
            _put(root, "owned.json", canonical_json_bytes(changed) + b"\n")
            with self.assertRaisesRegex(ValueError, "Bundle bytes differ"):
                bundle._compare_payloads(root, expected)


def _nested_source_dependency_pins(snapshot_record: dict) -> dict[str, str]:
    """Collect only typed nested carriers; archive members are never file paths."""
    def require_mapping(value: object, context: str) -> dict:
        if not isinstance(value, dict):
            raise AssertionError(
                f"Nested source closure requires a mapping for {context}."
            )
        return value

    def require_digest(value: object, context: str) -> str:
        if (
            not isinstance(value, str)
            or len(value) != 64
            or any(character not in "0123456789abcdef" for character in value)
        ):
            raise AssertionError(
                f"Nested source closure requires a SHA-256 for {context}."
            )
        return value

    known_pins: dict[str, str] = {}
    nested_pins: dict[str, str] = {}

    def register(
        relative: object, digest: object, context: str, *, nested: bool
    ) -> None:
        if not isinstance(relative, str) or not relative:
            raise AssertionError(
                f"Nested source closure requires a path for {context}."
            )
        checked_digest = require_digest(digest, context)
        if relative in known_pins and known_pins[relative] != checked_digest:
            raise AssertionError(
                f"Conflicting source digest declarations for {relative!r} ({context})."
            )
        known_pins[relative] = checked_digest
        if nested:
            nested_pins[relative] = checked_digest

    snapshot = require_mapping(snapshot_record, "snapshot_record")
    file_pins = require_mapping(snapshot.get("file_pins"), "file_pins")
    for relative, descriptor in file_pins.items():
        descriptor = require_mapping(descriptor, f"file_pins[{relative!r}]")
        register(
            relative,
            descriptor.get("sha256"),
            f"file_pins[{relative!r}]",
            nested=False,
        )
    development = require_mapping(
        snapshot.get("development_exclusion_manifest"),
        "development_exclusion_manifest",
    )
    onesar = require_mapping(development.get("onesar_exclusion"), "onesar_exclusion")
    archive = require_mapping(onesar.get("artifact_archive"), "artifact_archive")
    archive_path = archive.get("archive_path")
    register(
        archive_path,
        archive.get("archive_sha256"),
        "artifact_archive",
        nested=True,
    )
    subjects = onesar.get("retained_subjects")
    if not isinstance(subjects, list) or not subjects:
        raise AssertionError(
            "Nested source closure requires a nonempty retained_subjects list."
        )
    member_pins: dict[tuple[str, str], str] = {}
    for index, subject in enumerate(subjects):
        context = f"retained_subjects[{index}]"
        subject = require_mapping(subject, context)
        carrier_kind = subject.get("carrier_kind")
        if carrier_kind == "repository_file":
            register(
                subject.get("path"),
                subject.get("sha256"),
                context,
                nested=True,
            )
        elif carrier_kind == "archive_member":
            if subject.get("archive_path") != archive_path:
                raise AssertionError(
                    f"Nested source closure {context} references a different archive."
                )
            member = subject.get("archive_member")
            if not isinstance(member, str) or not member:
                raise AssertionError(
                    f"Nested source closure requires an archive member for {context}."
                )
            member_digest = require_digest(subject.get("sha256"), context)
            member_key = (archive_path, member)
            if member_key in member_pins and member_pins[member_key] != member_digest:
                raise AssertionError(
                    f"Conflicting source digest declarations for archive member "
                    f"{member!r} ({context})."
                )
            member_pins[member_key] = member_digest
        else:
            raise AssertionError(
                f"Nested source closure has an unsupported carrier_kind for {context}."
            )
    return nested_pins


def _copy_source_closure(destination: Path, snapshot_record: dict) -> None:
    """Copy owned bytes only; the child must cold-import this copied generation."""
    nested_dependencies = _nested_source_dependency_pins(snapshot_record)
    for relative, descriptor in snapshot_record["file_pins"].items():
        raw = bundle._read_regular(ROOT, relative)
        if hashlib.sha256(raw).hexdigest() != descriptor["sha256"]:
            raise AssertionError("Source changed before copied-source fixture.")
        _put(destination, relative, raw)
    for relative, expected_digest in nested_dependencies.items():
        if relative in snapshot_record["file_pins"]:
            continue
        raw = bundle._read_regular(ROOT, relative)
        if hashlib.sha256(raw).hexdigest() != expected_digest:
            raise AssertionError(f"Nested source digest mismatch for {relative!r}.")
        _put(destination, relative, raw)
    for source_dir in ("scripts", "protstruct_review"):
        for path in (ROOT / source_dir).rglob("*.py"):
            relative = path.relative_to(ROOT).as_posix()
            if not (destination / relative).exists():
                _put(destination, relative, bundle._read_regular(ROOT, relative))
    for path in (ROOT / "schemas").rglob("*"):
        if path.is_file():
            relative = path.relative_to(ROOT).as_posix()
            if not (destination / relative).exists():
                _put(destination, relative, bundle._read_regular(ROOT, relative))


class TestCopiedSourceNestedClosure(unittest.TestCase):
    def _owned_fixture(self, source: Path) -> dict:
        archive_path = "data/owned_archive.zip"
        reference_path = "data/owned_reference.pdb"
        archive_bytes = b"owned archive carrier; deliberately not a parsed ZIP"
        reference_bytes = b"owned repository reference"
        _put(source, archive_path, archive_bytes)
        _put(source, reference_path, reference_bytes)
        _put(source, "data/unrelated.bin", b"must not be copied")
        return {
            "file_pins": {},
            "development_exclusion_manifest": {
                "onesar_exclusion": {
                    "artifact_archive": {
                        "archive_path": archive_path,
                        "archive_sha256": hashlib.sha256(archive_bytes).hexdigest(),
                    },
                    "retained_subjects": [
                        {
                            "carrier_kind": "archive_member",
                            "archive_path": archive_path,
                            "archive_member": "inside_archive/not_a_repository_file.pdb",
                            "sha256": hashlib.sha256(b"owned member declaration").hexdigest(),
                        },
                        {
                            "carrier_kind": "repository_file",
                            "path": reference_path,
                            "sha256": hashlib.sha256(reference_bytes).hexdigest(),
                        },
                    ],
                }
            },
        }

    def test_owned_nested_carriers_copy_with_identical_pin_deduplication(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "source"
            destination = Path(temporary) / "copied"
            snapshot = self._owned_fixture(source)
            onesar = snapshot["development_exclusion_manifest"]["onesar_exclusion"]
            reference = onesar["retained_subjects"][1]
            snapshot["file_pins"][reference["path"]] = {"sha256": reference["sha256"]}
            onesar["retained_subjects"].append(dict(reference))
            with mock.patch.dict(globals(), {"ROOT": source}):
                _copy_source_closure(destination, snapshot)
            expected_files = {
                onesar["artifact_archive"]["archive_path"],
                reference["path"],
            }
            self.assertEqual(
                {
                    path.relative_to(destination).as_posix()
                    for path in destination.rglob("*")
                    if path.is_file()
                },
                expected_files,
            )
            for relative in expected_files:
                self.assertEqual(
                    (destination / relative).read_bytes(), (source / relative).read_bytes()
                )
            self.assertFalse((destination / "data/unrelated.bin").exists())
            self.assertFalse(
                (destination / "inside_archive/not_a_repository_file.pdb").exists()
            )

    def test_owned_nested_carrier_byte_digest_mismatches_refuse(self) -> None:
        for carrier_kind in ("archive", "repository_file"):
            with self.subTest(carrier_kind=carrier_kind):
                with tempfile.TemporaryDirectory() as temporary:
                    source = Path(temporary) / "source"
                    destination = Path(temporary) / "copied"
                    snapshot = self._owned_fixture(source)
                    onesar = snapshot["development_exclusion_manifest"]["onesar_exclusion"]
                    if carrier_kind == "archive":
                        descriptor = onesar["artifact_archive"]
                        digest_key = "archive_sha256"
                        relative = descriptor["archive_path"]
                    else:
                        descriptor = onesar["retained_subjects"][1]
                        digest_key = "sha256"
                        relative = descriptor["path"]
                    self.assertNotEqual(descriptor[digest_key], "0" * 64)
                    descriptor[digest_key] = "0" * 64
                    with mock.patch.dict(globals(), {"ROOT": source}):
                        with self.assertRaisesRegex(
                            AssertionError, "Nested source digest mismatch"
                        ) as failure:
                            _copy_source_closure(destination, snapshot)
                    self.assertIn(relative, str(failure.exception))
                    self.assertFalse((destination / relative).exists())

    def test_conflicting_nested_and_file_pin_declarations_refuse(self) -> None:
        for conflict_kind in ("repository_duplicate", "file_pin", "archive_overlap"):
            with self.subTest(conflict_kind=conflict_kind):
                with tempfile.TemporaryDirectory() as temporary:
                    source = Path(temporary) / "source"
                    destination = Path(temporary) / "copied"
                    snapshot = self._owned_fixture(source)
                    onesar = snapshot["development_exclusion_manifest"]["onesar_exclusion"]
                    reference = onesar["retained_subjects"][1]
                    if conflict_kind == "repository_duplicate":
                        duplicate = dict(reference)
                        duplicate["sha256"] = "0" * 64
                        onesar["retained_subjects"].append(duplicate)
                    elif conflict_kind == "file_pin":
                        snapshot["file_pins"][reference["path"]] = {"sha256": "0" * 64}
                    else:
                        onesar["retained_subjects"].append(
                            {
                                "carrier_kind": "repository_file",
                                "path": onesar["artifact_archive"]["archive_path"],
                                "sha256": "0" * 64,
                            }
                        )
                    with mock.patch.dict(globals(), {"ROOT": source}):
                        with self.assertRaisesRegex(
                            AssertionError, "Conflicting source digest declarations"
                        ):
                            _copy_source_closure(destination, snapshot)
                    self.assertFalse(destination.exists())

    def test_missing_or_malformed_nested_declarations_refuse(self) -> None:
        for malformed_kind in (
            "missing_development",
            "missing_archive",
            "invalid_archive_digest",
            "missing_subjects",
            "invalid_subjects",
            "unsupported_carrier",
            "missing_repository_path",
            "missing_member_archive",
        ):
            with self.subTest(malformed_kind=malformed_kind):
                with tempfile.TemporaryDirectory() as temporary:
                    source = Path(temporary) / "source"
                    destination = Path(temporary) / "copied"
                    snapshot = self._owned_fixture(source)
                    onesar = snapshot["development_exclusion_manifest"]["onesar_exclusion"]
                    if malformed_kind == "missing_development":
                        del snapshot["development_exclusion_manifest"]
                    elif malformed_kind == "missing_archive":
                        del onesar["artifact_archive"]
                    elif malformed_kind == "invalid_archive_digest":
                        onesar["artifact_archive"]["archive_sha256"] = "not_a_sha256"
                    elif malformed_kind == "missing_subjects":
                        del onesar["retained_subjects"]
                    elif malformed_kind == "invalid_subjects":
                        onesar["retained_subjects"] = {}
                    elif malformed_kind == "unsupported_carrier":
                        onesar["retained_subjects"][1]["carrier_kind"] = "unknown"
                    elif malformed_kind == "missing_repository_path":
                        del onesar["retained_subjects"][1]["path"]
                    else:
                        del onesar["retained_subjects"][0]["archive_path"]
                    with mock.patch.dict(globals(), {"ROOT": source}):
                        with self.assertRaisesRegex(
                            AssertionError, "Nested source closure"
                        ):
                            _copy_source_closure(destination, snapshot)
                    self.assertFalse(destination.exists())


def _child_verify(copy_root: Path, output: Path, cache: Path) -> subprocess.CompletedProcess[str]:
    code = (
        "import pathlib,sys;"
        "root=pathlib.Path(sys.argv[1]);"
        "sys.path.insert(0,str(root/'scripts'));"
        "import build_phenix_stage4_bundle as b;"
        "b.verify_stage4_bundle(pathlib.Path(sys.argv[2]),repo_root=root);"
        "print('OWNED_COPIED_SOURCE_REPLAY_OK')"
    )
    env = os.environ.copy()
    for key in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP"):
        env.pop(key, None)
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONOPTIMIZE="0",
               MPLBACKEND="Agg", MPLCONFIGDIR=str(cache))
    for tool in ("PHENIX_BIN", "CCP4_SETUP", "TMALIGN", "DSSP", "GEMMI", "PROBE",
                 "REDUCE", "REDUCE_HET_DICT"):
        env["PROTSTRUCT_" + tool] = str(copy_root / "native-tools-not-present" / tool)
    return subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, str(copy_root), str(output)],
        cwd=copy_root, env=env, capture_output=True, text=True, timeout=1800,
        check=False,
    )


class Stage4BundleIntegrationTests(unittest.TestCase):
    def test_all_seven_public_write_verify_and_committed_replay(self):
        mode = os.environ.get(REQUIRED_ENV)
        if mode not in (None, "1"):
            self.fail(f"{REQUIRED_ENV} must be absent or exactly 1.")
        if importlib.util.find_spec("matplotlib") is None:
            if mode == "1":
                self.fail("Required Stage 4 integration needs the installed slides extra.")
            self.skipTest("Full Stage 4 SVG integration deferred: optional Matplotlib is absent.")
        # A present-but-broken dependency must fail, never be mislabeled missing.
        importlib.import_module("matplotlib")
        with tempfile.TemporaryDirectory(
            prefix="stage4-owned-bundle-", dir=Path(tempfile.gettempdir()).resolve()
        ) as directory:
            temporary = Path(directory)
            output = temporary / "bundle"
            manifest = bundle.write_stage4_bundle(output, repo_root=ROOT)
            verified = bundle.verify_stage4_bundle(output, repo_root=ROOT)
            self.assertEqual(manifest, verified)
            self.assertEqual(manifest["retained_counts"]["targets"], 48)
            self.assertEqual(manifest["retained_counts"]["comparative_entries"], 324)
            self.assertEqual(manifest["retained_counts"]["pending_human_sessions"], 84)
            self.assertEqual(len(manifest["svg_family_ids"]), 7)
            self.assertFalse(manifest["frozen_result_free"])
            self.assertEqual(manifest["actual_trial_outcomes"], [])
            self.assertEqual(manifest["pass_criterion_bindings"], [])
            files, _ = bundle._disk_inventory(output)
            self.assertEqual(len(files), manifest["artifact_count"] + 1)
            committed = bundle.verify_stage4_bundle(
                ROOT / bundle.DEFAULT_BUNDLE_RELPATH, repo_root=ROOT,
            )
            self.assertEqual(committed, manifest)
            plot_records = json.loads((output / "plot_records.json").read_text())
            for family, record in plot_records["families"].items():
                receipt = record["output_receipt"]
                raw = (output / receipt["relative_path"]).read_bytes()
                self.assertEqual(receipt["family_id"], family)
                self.assertEqual(receipt["sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(receipt["size_bytes"], len(raw))
                self.assertEqual(receipt["input_receipt_sha256"], record["input"]["input_receipt_sha256"])
                self.assertEqual(receipt["draw_spec_sha256"], record["draw_spec"]["draw_spec_sha256"])
            snapshot = json.loads((output / "source_snapshot.json").read_text())
            generation = snapshot["executed_stage4_generation"]["modules"]
            self.assertEqual(set(generation), {
                "scripts/build_phenix_stage4_bundle.py",
                "scripts/phenix_stage2_runtime.py",
                "scripts/phenix_stage4_manifest.py",
                "scripts/phenix_stage4_stats.py",
                "scripts/phenix_stage4_plots.py",
            })
            for relative, descriptor in generation.items():
                self.assertEqual(descriptor, snapshot["file_pins"][relative])
                self.assertEqual(descriptor, manifest["source_file_pins"][relative])
                self.assertEqual(
                    descriptor["sha256"], hashlib.sha256((ROOT / relative).read_bytes()).hexdigest(),
                )
            contracts = json.loads((output / "contracts.json").read_text())
            runtime = sys.modules["phenix_stage2_runtime"]
            self.assertEqual(
                contracts["statistics"]["failure_and_incommensurable_status_codes"],
                list(runtime.U08_STATUS_CODES[1:]),
            )
            copied = temporary / "copied-source"
            copied.mkdir()
            _copy_source_closure(copied, snapshot)
            positive = _child_verify(copied, output, temporary / "positive-mpl-cache")
            self.assertEqual(positive.returncode, 0, positive.stdout + positive.stderr)
            self.assertIn("OWNED_COPIED_SOURCE_REPLAY_OK", positive.stdout)
            changed_relative = (
                bundle.STAGE3_RELPATH + "/private/intake/cohort_quota_receipt.json"
            )
            changed = copied / changed_relative
            changed.write_bytes(changed.read_bytes() + b"\n")
            negative = _child_verify(copied, output, temporary / "negative-mpl-cache")
            self.assertNotEqual(negative.returncode, 0)
            self.assertIn("cohort_quota_receipt.json", negative.stdout + negative.stderr)
            self.assertNotIn("cold-import", (negative.stdout + negative.stderr).lower())
            self.assertNotIn("canonical root", (negative.stdout + negative.stderr).lower())


if __name__ == "__main__":
    unittest.main()
