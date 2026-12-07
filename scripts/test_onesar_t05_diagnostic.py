#!/usr/bin/env python3
"""Hermetic collector/receipt controls; no scientific binaries are executed."""

from __future__ import annotations

from contextlib import ExitStack, redirect_stdout
import copy
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

import onesar_probe_observer as observer
import onesar_t05_diagnostic as diagnostic
import onesar_t05_native_population as native
import onesar_t05_phenix_capture as phenix_capture
import onesar_t05_population as v1
import test_onesar_t05_native_population as native_fixtures
import test_onesar_t05_phenix_capture as phenix_fixtures
import toolchain


def write_json(path, value):
    path.write_bytes(diagnostic._json_bytes(value))


def process_receipt():
    return {
        "arguments": ["owned-worker"], "returncode": 0, "pid": 1234, "pgid": 1234,
        "timed_out": False, "termination_signal": None, "start_new_session": True,
        "cleanup": {"status": "group_absent", "pgid": 1234, "signal_attempts": [], "group_absent_verified": True},
    }


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()

    def test_default_plan_never_invokes_tools(self):
        with patch.object(diagnostic, "execute", side_effect=AssertionError("execution forbidden")), \
                patch.object(toolchain, "run_capture", side_effect=AssertionError("native probe forbidden")), \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(diagnostic.main([]), 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["member_sha256"], diagnostic.START_SHA256)
        self.assertTrue(result["native_execution_requires_explicit_execute"])
        self.assertEqual(result["all_scientific_holds"], diagnostic.SCIENTIFIC_HOLDS)

    def test_native_arguments_require_explicit_execute(self):
        with patch.object(diagnostic, "execute", side_effect=AssertionError("execution forbidden")):
            self.assertEqual(diagnostic.main(["--output-root", str(self.root / "output")]), 2)
            self.assertEqual(diagnostic.main(["--worker", "standalone", "--request", "ignored"]), 2)

    def test_fresh_root_refuses_existing_files_and_symlink_ancestors(self):
        marker = self.root / "preserved"
        marker.write_bytes(b"valuable")
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic._fresh_root(self.root)
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic._fresh_root(alias / "new")
        self.assertEqual(marker.read_bytes(), b"valuable")

    def test_artifact_refs_are_relative_hash_bound_and_do_not_follow_links(self):
        raw = self.root / "raw"
        raw.write_bytes(b"actual retained bytes")
        reference = diagnostic._artifact(self.root, raw)
        self.assertEqual(diagnostic._read_artifact(self.root, reference), raw.read_bytes())
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic._read_artifact(self.root, dict(reference, path=str(raw)))
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic._read_artifact(self.root, dict(reference, path="../escape"))
        linked = self.root / "linked"
        linked.symlink_to(raw)
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic._artifact(self.root, linked)
        raw.write_bytes(b"changed")
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic._read_artifact(self.root, reference)

    def test_failed_replay_is_honest_and_keeps_partial_artifacts(self):
        raw = self.root / "failed.stdout"
        raw.write_bytes(b"partial result\n")
        manifest = {
            "complete": False, "failure": {"type": "DiagnosticError", "message": "status 1"},
            "scientific_holds": dict(diagnostic.SCIENTIFIC_HOLDS), "artifacts": diagnostic._inventory(self.root),
        }
        write_json(self.root / "manifest.json", manifest)
        with patch.object(toolchain, "run_capture", side_effect=AssertionError("no replay execution")):
            result = diagnostic.replay(self.root)
        self.assertFalse(result["complete"])
        self.assertEqual(result["status"], "retained_failed_diagnostic")
        self.assertEqual(raw.read_bytes(), b"partial result\n")
        raw.write_bytes(b"modified")
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic.replay(self.root)

    def test_public_cli_replays_owned_failed_receipt_without_native_tools(self):
        raw = self.root / "retained-partial.stdout"
        raw.write_bytes(b"owned failed diagnostic\n")
        write_json(self.root / "manifest.json", {
            "complete": False, "failure": {"type": "DiagnosticError", "message": "owned failure"},
            "scientific_holds": dict(diagnostic.SCIENTIFIC_HOLDS),
            "artifacts": diagnostic._inventory(self.root),
        })
        result = subprocess.run(
            [sys.executable, str(Path(diagnostic.__file__).resolve()), "--replay", str(self.root)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "retained_failed_diagnostic")

    def test_ownership_receipt_requires_verified_group_absence(self):
        diagnostic._assert_owned_receipt(process_receipt())
        for field, value in (("returncode", 1), ("timed_out", True), ("start_new_session", False), ("pgid", 9999)):
            record = process_receipt()
            record[field] = value
            with self.subTest(field=field), self.assertRaises(diagnostic.DiagnosticError):
                diagnostic._assert_owned_receipt(record)
        record = process_receipt()
        record["cleanup"]["group_absent_verified"] = False
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic._assert_owned_receipt(record)

    def native_fixture(self):
        model = self.root / "prepared.pdb"
        model.write_bytes(b"owned prepared input\n")
        executable = self.root / "owned-probe"
        executable.write_bytes(b"not an executable fixture\n")
        return model, executable

    def test_native_call_retains_exact_argv_input_raw_and_trace(self):
        model, executable = self.native_fixture()
        calls = []

        def transport(argv, output, **kwargs):
            calls.append((argv, kwargs))
            Path(output).write_bytes(b"native raw\n")
            kwargs["stderr"].write(b"")
            Path(kwargs["env"][diagnostic.TRACE_ENVIRONMENT]).write_bytes(b"owned trace\n")
            return SimpleNamespace(returncode=0)

        with patch.object(toolchain, "run_to_file", side_effect=transport):
            result = diagnostic._native_call(
                self.root, "observer-contact", [str(executable), "literal;argument", "-"], model,
                input_bytes=model.read_bytes(), observer=diagnostic._identity(executable),
            )
        self.assertTrue(result["complete"])
        self.assertEqual(result["argv"], [str(executable), "literal;argument", "-"])
        self.assertEqual(Path(result["stdout"]["path"]).read_bytes(), b"native raw\n")
        self.assertEqual(Path(result["trace"]["path"]).read_bytes(), b"owned trace\n")
        self.assertEqual(calls[0][1]["input_text"], "owned prepared input\n")
        self.assertEqual(calls[0][1]["env"]["LC_ALL"], "C")
        self.assertNotIn("start_new_session", calls[0][1])
        self.assertNotIn("shell", calls[0][1])

    def test_status_one_and_timeout_preserve_native_partial_bytes(self):
        model, executable = self.native_fixture()

        def nonzero(argv, output, **kwargs):
            Path(output).write_bytes(b"partial stdout")
            kwargs["stderr"].write(b"partial stderr")
            return SimpleNamespace(returncode=1)

        with patch.object(toolchain, "run_to_file", side_effect=nonzero), self.assertRaises(diagnostic.DiagnosticError):
            diagnostic._native_call(self.root, "bad-status", [str(executable), str(model)], model)
        record = json.loads((self.root / "bad-status/result.json").read_text())
        self.assertEqual(record["returncode"], 1)
        self.assertFalse(record["complete"])
        self.assertEqual((self.root / "bad-status/stdout").read_bytes(), b"partial stdout")

        def timeout(argv, output, **kwargs):
            Path(output).write_bytes(b"timed-out bytes")
            raise subprocess.TimeoutExpired(argv, 200)

        with patch.object(toolchain, "run_to_file", side_effect=timeout), self.assertRaises(subprocess.TimeoutExpired):
            diagnostic._native_call(self.root, "timeout", [str(executable), str(model)], model)
        self.assertEqual((self.root / "timeout/stdout").read_bytes(), b"timed-out bytes")

    def test_observer_missing_trace_and_input_mutation_are_refused(self):
        model, executable = self.native_fixture()

        def no_trace(argv, output, **kwargs):
            Path(output).write_bytes(b"raw")
            return SimpleNamespace(returncode=0)

        with patch.object(toolchain, "run_to_file", side_effect=no_trace), self.assertRaisesRegex(diagnostic.DiagnosticError, "sidecar"):
            diagnostic._native_call(self.root, "missing-trace", [str(executable), str(model)], model, observer={})

        def changed(argv, output, **kwargs):
            Path(output).write_bytes(b"raw")
            model.write_bytes(b"changed")
            return SimpleNamespace(returncode=0)

        with patch.object(toolchain, "run_to_file", side_effect=changed), self.assertRaisesRegex(diagnostic.DiagnosticError, "input or executable"):
            diagnostic._native_call(self.root, "changed", [str(executable), str(model)], model)

    def test_zero_exit_native_error_is_not_accepted(self):
        model, executable = self.native_fixture()

        def error(argv, output, **kwargs):
            Path(output).write_bytes(b"raw")
            kwargs["stderr"].write(b"ERROR: invalid input\n")
            return SimpleNamespace(returncode=0)

        with patch.object(toolchain, "run_to_file", side_effect=error), self.assertRaisesRegex(diagnostic.DiagnosticError, "stderr"):
            diagnostic._native_call(self.root, "error", [str(executable), str(model)], model)

    def observer_build_fixture(self):
        root = self.root / "build"
        (root / "upstream").mkdir(parents=True)
        sources = {}
        for line in (diagnostic.PROBE_SOURCE / "SOURCE_SHA256SUMS").read_text().splitlines():
            digest, name = line.split("  ", 1)
            sources[name] = digest
            (root / "upstream" / name).write_bytes((diagnostic.PROBE_SOURCE / name).read_bytes())
        include = diagnostic.REPO_ROOT / "scripts/adhoc/onesar_probe_observer_v1.c"
        (root / include.name).write_bytes(include.read_bytes())
        patched = observer.patch_probe_source((diagnostic.PROBE_SOURCE / "probe.c").read_bytes())
        (root / "probe-observed.c").write_bytes(patched)
        (root / "probe-observer").write_bytes(b"owned non-executed binary fixture")
        compiler = Path(sys.executable).resolve()
        stems = ("abin", "atomprops", "autobondrot", "dots", "geom3d", "hybrid_36_c", "parse", "readPDBrecs", "select", "stdconntable", "utility")
        commands = []
        for label, argv in (
            ("compiler-version", [str(compiler), "--version"]),
            ("compile", [str(compiler), "-I", str(root / "upstream"), "-o", str(root / "probe-observer"), str(root / "probe-observed.c"),
                         *[str(root / "upstream" / (stem + ".c")) for stem in stems], "-lm"]),
        ):
            command = {"label": label, "argv": argv, "returncode": 0}
            for stream in ("stdout", "stderr"):
                relative = label + "." + stream
                raw = b"owned unexecuted fixture log\n"
                (root / relative).write_bytes(raw)
                command[stream + "_path"] = relative
                command[stream + "_sha256"] = diagnostic._sha(raw)
            commands.append(command)
        receipt = {
            "schema": "protstruct_probe_observer_build_v1", "success": True,
            "installed_binary_internals_attested": False, "compiler_environment": {"LC_ALL": "C"},
            "upstream_commit": diagnostic.UPSTREAM_COMMIT, "source_manifest_sha256": diagnostic.SOURCE_MANIFEST_SHA256,
            "source_sha256": sources, "observer_include_sha256": diagnostic._sha(include.read_bytes()),
            "build_helper_sha256": diagnostic._sha(Path(observer.__file__).read_bytes()),
            "patched_probe_sha256": diagnostic._sha(patched), "output_directory": str(root),
            "compiler": {"requested_path": str(compiler), "resolved_path": str(compiler), "sha256": diagnostic._identity(compiler)["sha256"]},
            "executable": {"path": str(root / "probe-observer"), "sha256": diagnostic._sha((root / "probe-observer").read_bytes())},
            "commands": commands,
        }
        write_json(root / "build.json", receipt)
        return root, receipt

    def test_observer_build_requires_actual_closure_recipe_logs_and_binary(self):
        root, receipt = self.observer_build_fixture()
        result = diagnostic.verify_observer_build(root / "build.json")
        self.assertEqual(result["binary"]["sha256"], receipt["executable"]["sha256"])
        (root / "probe-observer").write_bytes(b"changed binary")
        with self.assertRaisesRegex(diagnostic.DiagnosticError, "binary/build"):
            diagnostic.verify_observer_build(root / "build.json")

    def test_opaque_success_or_wrong_build_command_is_refused(self):
        root, receipt = self.observer_build_fixture()
        receipt["commands"][1]["argv"] = ["unrelated-command"]
        write_json(root / "build.json", receipt)
        with self.assertRaisesRegex(diagnostic.DiagnosticError, "recipe"):
            diagnostic.verify_observer_build(root / "build.json")

    def test_owned_control_is_fixed_unprepared_three_oxygen_input(self):
        rows = diagnostic._control_bytes().decode("ascii").splitlines()
        self.assertEqual(len(rows), 4)
        self.assertEqual([row[17:20] for row in rows[:3]], ["HOH", "ALA", "ALA"])
        self.assertEqual([row[21] for row in rows[:3]], ["W", "A", "B"])
        self.assertEqual([row[12:16].strip() for row in rows[:3]], ["O", "O", "O"])
        self.assertTrue(all(row[16] == " " and row[26] == " " for row in rows[:3]))

    def standalone_worker_fixture(self, *, mismatch=False, reduce_status=0):
        import bench_t05_clashscore_h as benchmark
        import standalone_reduce

        model = self.root / "original.pdb"
        model.write_bytes(b"owned original\n")
        paths = {}
        for name in ("reduce", "probe", "observer", "dictionary"):
            path = self.root / name
            path.write_bytes(("owned " + name).encode("ascii"))
            paths[name] = path
        request = {
            "output_root": str(self.root / "standalone"), "model": str(model),
            "model_sha256": diagnostic._sha(model.read_bytes()), "observer": diagnostic._identity(paths["observer"]),
        }
        invocations = []

        def transport(argv, output, **kwargs):
            invocations.append(list(argv))
            if argv[0] == str(paths["reduce"]):
                raw, status = b"owned prepared\n", reduce_status
            elif "-dumpatominfo" in argv:
                raw, status = b"atoms selected: 2\n", 0
            else:
                raw = b"different" if mismatch and argv[0] == str(paths["observer"]) else b"same raw contact\n"
                status = 0
            Path(output).write_bytes(raw)
            if argv[0] == str(paths["observer"]):
                Path(kwargs["env"][diagnostic.TRACE_ENVIRONMENT]).write_bytes(b"owned complete trace placeholder\n")
            return SimpleNamespace(returncode=status)

        def prepare(input_model, work, *, nuclear):
            self.assertFalse(nuclear)
            prepared = work / "reduced.pdb"
            with (work / "reduce-errors").open("xb") as errors:
                toolchain.run_to_file(
                    [str(paths["reduce"]), "-quiet", "-build", "-DB", str(paths["dictionary"]), str(input_model)],
                    prepared, stderr=errors,
                )
            return prepared

        def measure(prepared, work, evidence):
            with (work / "probe-errors").open("xb") as errors:
                toolchain.run_to_file(
                    [str(paths["probe"]), "-u", "-q", "-mc", "-het", "-once", "ogt33 not water", "ogt33", str(prepared)],
                    work / "raw-contact", stderr=errors,
                )
            write_json(work / "legacy-manifest.json", {"owned_fixture": True})
            evidence["manifest"] = str(work / "legacy-manifest.json")
            return 0.0

        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(toolchain, "REDUCE", paths["reduce"]))
        stack.enter_context(patch.object(toolchain, "PROBE", paths["probe"]))
        stack.enter_context(patch.object(toolchain, "REDUCE_HET_DICT", paths["dictionary"]))
        stack.enter_context(patch.object(toolchain, "run_to_file", side_effect=transport))
        stack.enter_context(patch.object(standalone_reduce, "build_hydrogens", side_effect=prepare))
        stack.enter_context(patch.object(benchmark, "run_probe_clashscore", side_effect=measure))
        return request, invocations, paths

    def test_standalone_worker_uses_each_actual_stock_call_once(self):
        request, invocations, paths = self.standalone_worker_fixture()
        diagnostic._standalone_worker(request)
        self.assertEqual([argv[0] for argv in invocations], [
            str(paths["reduce"]), str(paths["probe"]), str(paths["probe"]),
            str(paths["observer"]), str(paths["observer"]),
        ])
        result = json.loads((self.root / "standalone/worker-result.json").read_text())
        self.assertTrue(result["legacy_denominator_unchanged"])
        self.assertTrue(result["additional_count_is_diagnostic_only"])
        self.assertEqual(result["preparation_argv"], [invocations[0]])
        for role in ("contact", "count"):
            pair = result[role]
            self.assertEqual(pair["stock"]["argv"][1:], pair["observer"]["argv"][1:])
            self.assertEqual(Path(pair["stock"]["stdout"]["path"]).read_bytes(), Path(pair["observer"]["stdout"]["path"]).read_bytes())

    def test_real_standalone_helpers_capture_import_bound_probe_alias(self):
        import bench_t05_clashscore_h as benchmark

        material, _, _, _ = native_fixtures.fixture(phantom=True, low_occupancy=False)
        model = self.root / "original.pdb"
        model.write_bytes(material["original_pdb"])
        paths = {}
        for name in ("reduce", "probe", "observer", "dictionary"):
            paths[name] = self.root / name
            paths[name].write_bytes(("owned fake " + name).encode("ascii"))
        invoked = []

        def external_transport(argv, output, **kwargs):
            argv = [os.fspath(arg) for arg in argv]
            invoked.append(argv)
            if argv[0] == str(paths["reduce"]):
                raw = material["prepared_pdb"]
            else:
                role = "count" if "-dumpatominfo" in argv else "contact"
                raw = material[role]["stock"]["stdout"]
                if argv[0] == str(paths["observer"]):
                    Path(kwargs["env"][diagnostic.TRACE_ENVIRONMENT]).write_bytes(material[role]["observer"]["trace"])
            Path(output).write_bytes(raw)
            return SimpleNamespace(returncode=0)

        with patch.object(toolchain, "REDUCE", paths["reduce"]), \
                patch.object(toolchain, "REDUCE_HET_DICT", paths["dictionary"]), \
                patch.object(toolchain, "PROBE", paths["probe"]), \
                patch.object(benchmark, "PROBE", paths["probe"]), \
                patch.object(toolchain, "run_to_file", side_effect=external_transport), \
                patch.object(benchmark, "run_to_file", side_effect=external_transport):
            diagnostic._standalone_worker({
                "output_root": str(self.root / "standalone"), "model": str(model),
                "model_sha256": diagnostic._sha(model.read_bytes()), "observer": diagnostic._identity(paths["observer"]),
            })
        result = json.loads((self.root / "standalone/worker-result.json").read_text())
        self.assertEqual(len(invoked), 5)
        self.assertEqual(result["contact"]["stock"]["argv"][0], str(paths["probe"]))

    def test_standalone_stock_observer_disagreement_preserves_failure(self):
        request, invocations, _ = self.standalone_worker_fixture(mismatch=True)
        with self.assertRaisesRegex(diagnostic.DiagnosticError, "raw output differs"):
            diagnostic._standalone_worker(request)
        self.assertEqual(len(invocations), 4)
        self.assertTrue((self.root / "standalone/observer-contact/stdout").is_file())
        self.assertFalse((self.root / "standalone/worker-result.json").exists())

    def test_standalone_status_one_stops_before_probe_and_keeps_raw(self):
        request, invocations, _ = self.standalone_worker_fixture(reduce_status=1)
        with self.assertRaisesRegex(diagnostic.DiagnosticError, "status 1"):
            diagnostic._standalone_worker(request)
        self.assertEqual(len(invocations), 1)
        result = json.loads((self.root / "standalone/transport-reduce/result.json").read_text())
        self.assertEqual(result["returncode"], 1)
        self.assertTrue((self.root / "standalone/transport-reduce/stdout").is_file())

    def test_material_invocation_joins_actual_native_and_build_receipts(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        start = self.root / "material-native-joins"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        manifest = json.loads((start / "manifest.json").read_text())
        materials = json.loads((start / "materials.json").read_text())
        diagnostic._replay_native_joins(start, manifest, materials)
        for role in ("preparation_executable", "preparation_dictionary", "producer_source"):
            with self.subTest(role=role):
                changed = copy.deepcopy(materials)
                changed["standalone"]["identities"]["artifacts"][role]["sha256"] = "f" * 64
                diagnostic._replay_transport_receipts(
                    start, manifest, changed,
                    json.loads((start / "observer-build" / "build.json").read_text()),
                )
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic._replay_native_joins(start, manifest, changed)
        changed = copy.deepcopy(materials)
        argv = changed["standalone"]["contact"]["stock"]["argv"]
        changed["standalone"]["contact"]["stock"]["argv"] = [*argv[:-1], "different-input-path"]
        diagnostic._replay_transport_receipts(
            start, manifest, changed,
            json.loads((start / "observer-build" / "build.json").read_text()),
        )
        with self.assertRaisesRegex(diagnostic.DiagnosticError, "invocation differs"):
            diagnostic._replay_native_joins(start, manifest, changed)

    def control_replay_fixture(self):
        original = self.root / "original.pdb"
        original.write_bytes(diagnostic._control_bytes())
        for name in ("raw", "stderr", "trace"):
            (self.root / name).write_bytes(("owned " + name).encode("ascii"))
        call = {
            "argv": ["recorded-native-path", "-"], "input_bytes": diagnostic._artifact(self.root, original),
            "stdout": diagnostic._artifact(self.root, self.root / "raw"),
            "stderr": diagnostic._artifact(self.root, self.root / "stderr"),
            "returncode": 0, "executable": {"path": "recorded-native-path", "sha256": "a" * 64, "bytes": 123},
        }
        material = {
            "original_pdb": diagnostic._artifact(self.root, original),
            "prepared_pdb": diagnostic._artifact(self.root, original),
            "producer": "owned fixture", "synthetic": True,
            "identities": {"preparation_argv": [], "preparation_mode": "owned_unprepared_control", "artifacts": {}},
            "contact": {"stock": call, "observer": dict(call, trace=diagnostic._artifact(self.root, self.root / "trace"))},
            "count": {"stock": copy.deepcopy(call), "observer": dict(copy.deepcopy(call), trace=diagnostic._artifact(self.root, self.root / "trace"))},
        }
        build_root = self.root / "observer-build"
        build_root.mkdir()
        write_json(build_root / "build.json", {
            "observer_include_sha256": "b" * 64, "source_manifest_sha256": "c" * 64,
            "executable": {"sha256": "a" * 64},
        })
        material["identities"]["artifacts"] = {
            "observer_build_receipt": {"path": str(build_root / "build.json"), "sha256": diagnostic._sha((build_root / "build.json").read_bytes()), "bytes": (build_root / "build.json").stat().st_size},
            "observer_source": {"path": "recorded-source", "sha256": "b" * 64, "bytes": 123},
            "probe_source_manifest": {"path": "recorded-source-manifest", "sha256": "c" * 64, "bytes": 123},
        }
        pairs = {}
        for kind in ("contact", "count"):
            pairs[kind] = {}
            for role in ("stock", "observer"):
                portable_call = material[kind][role]
                native = {
                    "argv": portable_call["argv"], "returncode": 0, "complete": True,
                    "executable": portable_call["executable"], "input": diagnostic._identity(original),
                    "stdin": diagnostic._identity(original),
                }
                for field in ("stdout", "stderr", "trace"):
                    if field in portable_call:
                        native[field] = diagnostic._identity(self.root / portable_call[field]["path"])
                pairs[kind][role] = native
        (self.root / "control").mkdir()
        write_json(self.root / "control/worker-result.json", pairs)
        versions_root = self.root / "versions"
        versions_root.mkdir()
        (versions_root / "probe.stdout").write_bytes(b"probe.2.26.021123\n")
        (versions_root / "probe.stderr").write_bytes(b"")
        write_json(versions_root / "versions.json", {"probe": {
            "argv": [call["executable"]["path"], "-version"], "returncode": 0,
            "executable": dict(call["executable"], resolved_path=call["executable"]["path"]),
            "stdout_sha256": diagnostic._sha((versions_root / "probe.stdout").read_bytes()),
            "stderr_sha256": diagnostic._sha(b""), "version_operation_only": True,
        }})
        write_json(self.root / "software-environment.json", {
            "external_tools": json.loads((versions_root / "versions.json").read_text()),
        })

        def population(root, value):
            hydrated = diagnostic._hydrate_material(root, value)
            return {"status": "instrumented_native_membership_consistent", "raw_sha256": diagnostic._sha(hydrated["contact"]["stock"]["stdout"])}

        write_json(self.root / "materials.json", {"owned_control": material})
        write_json(self.root / "populations.json", {"owned_control": population(self.root, material)})
        write_json(self.root / "comparison.json", None)
        write_json(self.root / "control-predictions.json", {"all_predictions_met": True})
        for role in ("versions", "control"):
            write_json(self.root / (role + "-process.json"), process_receipt())
        manifest = {
            "schema_version": 1, "complete": True, "subject": "owned_three_oxygen_water_control",
            "recorded_root": str(self.root),
            "scientific_holds": dict(diagnostic.SCIENTIFIC_HOLDS),
            "materials": diagnostic._artifact(self.root, self.root / "materials.json"),
            "populations": diagnostic._artifact(self.root, self.root / "populations.json"),
            "comparison": diagnostic._artifact(self.root, self.root / "comparison.json"),
            "artifacts": diagnostic._inventory(self.root),
        }
        write_json(self.root / "manifest.json", manifest)
        return population, manifest

    def test_completed_replay_hydrates_retained_bytes_without_native_paths(self):
        population, _ = self.control_replay_fixture()
        with patch.object(diagnostic, "_build_record", side_effect=population), \
                patch.object(diagnostic, "_replay_native_joins"), \
                patch.object(diagnostic, "_replay_control_parent"), \
                patch.object(diagnostic, "_control_observation", return_value={"all_predictions_met": True}), \
                patch.object(toolchain, "run_capture", side_effect=AssertionError("native execution forbidden")):
            result = diagnostic.replay(self.root)
        self.assertTrue(result["complete"])
        self.assertEqual(result["populations"]["owned_control"]["raw_sha256"], diagnostic._sha(b"owned raw"))

    def test_resigned_manifest_cannot_hide_changed_population_output(self):
        population, manifest = self.control_replay_fixture()
        value = json.loads((self.root / "populations.json").read_text())
        value["owned_control"]["raw_sha256"] = "f" * 64
        write_json(self.root / "populations.json", value)
        manifest["populations"] = diagnostic._artifact(self.root, self.root / "populations.json")
        manifest["artifacts"] = diagnostic._inventory(self.root)
        write_json(self.root / "manifest.json", manifest)
        with patch.object(diagnostic, "_build_record", side_effect=population), \
                patch.object(diagnostic, "_replay_control_parent"), \
                self.assertRaisesRegex(diagnostic.DiagnosticError, "do not reproduce"):
            diagnostic.replay(self.root)

    def test_control_replay_requires_successful_parent_start_evidence(self):
        population, _ = self.control_replay_fixture()
        with patch.object(diagnostic, "_build_record", side_effect=population), \
                patch.object(diagnostic, "_replay_native_joins"), \
                patch.object(diagnostic, "_control_observation", return_value={"all_predictions_met": True}), \
                self.assertRaises(diagnostic.DiagnosticError):
            diagnostic.replay(self.root)

    @patch.object(diagnostic, "_replay_native_joins", new=lambda *args: None)
    def test_resigned_wrong_version_banner_cannot_replay_as_accepted(self):
        """Isolate the version contract; complete integration tests keep joins real."""
        population, manifest = self.control_replay_fixture()
        with patch.object(diagnostic, "_build_record", side_effect=population), \
                patch.object(diagnostic, "_control_observation", return_value={"all_predictions_met": True}), \
                patch.object(diagnostic, "_replay_control_parent", create=True):
            self.assertTrue(diagnostic.replay(self.root)["complete"])
            version_file = self.root / "versions/probe.stdout"
            version_file.write_bytes(b"probe.wrong-build\n")
            version_record = json.loads((self.root / "versions/versions.json").read_text())
            version_record["probe"]["stdout_sha256"] = diagnostic._sha(version_file.read_bytes())
            write_json(self.root / "versions/versions.json", version_record)
            write_json(self.root / "software-environment.json", {"external_tools": version_record})
            manifest["artifacts"] = diagnostic._inventory(self.root)
            write_json(self.root / "manifest.json", manifest)
            with self.assertRaises(diagnostic.DiagnosticError):
                diagnostic.replay(self.root)

    def test_failed_final_replay_cannot_leave_complete_manifest(self):
        build_root, _ = self.observer_build_fixture()
        output = self.root / "execution"

        def extract(path):
            path.write_bytes(b"owned bounded fixture\n")
            return {"owned_fixture": True}

        def launch(root, role, request):
            self.assertEqual(role, "versions")
            destination = Path(request["output_root"])
            destination.mkdir()
            write_json(destination / "versions.json", {"owned_external_transport_fixture": True})

        with patch.dict(os.environ, {}, clear=True), \
                patch.object(diagnostic, "_source_receipts", return_value={}), \
                patch.object(diagnostic, "_extract_start", side_effect=extract), \
                patch.object(diagnostic, "_launch_worker", side_effect=launch), \
                patch.object(diagnostic, "_execute_start", return_value={"standalone": {}, "phenix": {}}), \
                patch.object(diagnostic, "_hydrate_material", return_value={}), \
                patch.object(diagnostic, "_build_record", return_value={"status": "instrumented_native_membership_consistent"}), \
                patch("onesar_t05_native_population.compare_native_population_materials", return_value=None), \
                patch.object(diagnostic, "replay", side_effect=diagnostic.DiagnosticError("owned final replay failure")), \
                self.assertRaisesRegex(diagnostic.DiagnosticError, "owned final replay failure"):
            diagnostic.execute(output, build_root / "build.json")
        manifest = json.loads((output / "manifest.json").read_text())
        self.assertFalse(manifest["complete"])
        self.assertIn("owned final replay failure", manifest["failure"]["message"])

    def portable_core_material(self, material):
        material = copy.deepcopy(material)
        storage = self.root / "portable"
        storage.mkdir()
        for field in ("original_pdb", "prepared_pdb"):
            path = storage / field
            path.write_bytes(material[field])
            material[field] = diagnostic._artifact(self.root, path)
        for role in ("contact", "count"):
            for producer in ("stock", "observer"):
                call = material[role][producer]
                for field in ("input_bytes", "stdout", "stderr", "trace"):
                    if field in call:
                        path = storage / (role + "-" + producer + "-" + field)
                        path.write_bytes(call[field])
                        call[field] = diagnostic._artifact(self.root, path)
        return material

    def test_owned_control_requires_observed_generated_target_hbond(self):
        material, _, _, _ = native_fixtures.fixture(phantom=True, low_occupancy=False)
        material["contact"]["stock"]["stdout"] = b""
        material["contact"]["observer"]["stdout"] = b""
        portable = self.portable_core_material(material)
        general = diagnostic._build_record(self.root, portable)
        self.assertEqual(general["status"], "instrumented_native_membership_consistent")
        control = diagnostic._control_observation(self.root, portable)
        self.assertFalse(control["all_predictions_met"])

    def test_phenix_request_refuses_installed_probe_source_closure_drift(self):
        fake = phenix_fixtures.FakeCapture(self.root)
        probe_source = fake.prefix / "lib/python3.9/site-packages/probe"
        for line in (diagnostic.PROBE_SOURCE / "SOURCE_SHA256SUMS").read_text().splitlines():
            _, name = line.split("  ", 1)
            (probe_source / name).write_bytes((diagnostic.PROBE_SOURCE / name).read_bytes())
        with patch.object(toolchain, "PHENIX_BIN", fake.prefix / "phenix_bin"):
            request = diagnostic._phenix_request(self.root, fake.original)
            self.assertEqual(request["expected_sources"]["lib/python3.9/site-packages/probe/probe.c"], diagnostic._sha((diagnostic.PROBE_SOURCE / "probe.c").read_bytes()))
            with (probe_source / "probe.c").open("ab") as stream:
                stream.write(b"\n/* owned source drift */\n")
            with self.assertRaises(diagnostic.DiagnosticError):
                diagnostic._phenix_request(self.root, fake.original)

    def test_printable_pair_must_join_actual_stock_and_observer_receipts(self):
        material, _, _, _ = native_fixtures.fixture(producer=native_fixtures.v1.PHENIX, phantom=True, low_occupancy=False)
        portable = self.portable_core_material(material)
        actual_pair = {}
        claimed_pair = {}
        for role in ("stock", "observer"):
            primary = portable["contact"][role]
            actual_stdout = self.root / (role + "-actual-printable")
            claimed_stdout = self.root / (role + "-claimed-printable")
            actual_stdout.write_bytes(b"retained actual printable stream\n")
            claimed_stdout.write_bytes(b"same invented printable stream\n")
            call = copy.deepcopy(primary)
            call["argv"] = [item for item in call["argv"] if item != "-NOVDWOUT"]
            call["stdout"] = diagnostic._artifact(self.root, claimed_stdout)
            claimed_pair[role] = call
            executable = call["executable"]
            native = {
                "role": "printable", "argv": call["argv"], "complete": True,
                "returncode": 0, "return_code": 0, "executable": executable,
                "input": diagnostic._identity(self.root / call["input_bytes"]["path"]),
                "stdin": diagnostic._identity(self.root / call["input_bytes"]["path"]),
                "stdout": diagnostic._identity(actual_stdout),
                "stderr": diagnostic._identity(self.root / call["stderr"]["path"]),
            }
            if role == "observer":
                native["trace"] = diagnostic._identity(self.root / call["trace"]["path"])
            actual_pair[role] = native
        write_json(self.root / "phenix-printable-pair.json", claimed_pair)
        (self.root / "phenix-stock").mkdir()
        write_json(self.root / "phenix-stock/capture.json", {"complete": True, "calls": [actual_pair["stock"]]})
        (self.root / "phenix-observer").mkdir()
        write_json(self.root / "phenix-observer/worker-result.json", {"printable": actual_pair})
        write_json(self.root / "manifest.json", {"recorded_root": str(self.root)})
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic._replay_printable(self.root, portable)

    def test_owned_control_checks_generated_nodes_and_native_parent_without_unique_endpoint_claim(self):
        parent = {
            "id": 1, "parent_id": 0, "flags": 2, "model": 0, "file_number": 1,
            "residue_number": 1, "chain_hex": "57", "segid_hex": "20202020",
            "hy36_residue_hex": "20202031", "resname_hex": "484f48", "atomname_hex": "204f2020",
            "icode_hex": "20", "altloc_hex": "20",
        }
        first = dict(parent, id=4, parent_id=1, atomname_hex="20483f20")
        second = dict(first, id=5)
        contact = {
            "phases": {
                "original": [parent, dict(parent, id=2, flags=3), dict(parent, id=3, flags=3)],
                "effective": [parent, dict(parent, id=2, flags=3), dict(parent, id=3, flags=3), first, second],
            },
            "generated": [{"id": 4, "parent_id": 1}, {"id": 5, "parent_id": 1}],
        }
        counted = {"counts": [{"flag": 1, "cardinality": 2, "visited": 3}]}
        material = {"contact": {"observer": {"trace": b"contact"}}, "count": {"observer": {"trace": b"count"}}}
        with patch.object(diagnostic, "_hydrate_material", return_value=material), \
                patch.object(diagnostic, "_build_record", return_value={"raw_contact_rows": [{"type": "hb", "target_binding": {"kind": "generated_label_group", "observer_ids": [4, 5]}}]}), \
                patch.object(observer, "parse_observer_trace", side_effect=[contact, counted]):
            result = diagnostic._control_observation(self.root, {})
        self.assertTrue(result["all_predictions_met"])
        self.assertEqual(result["generated_node_ids"], [4, 5])
        self.assertFalse(result["native_label_to_unique_node_mapping_inferred"])
        second["flags"] = 3
        with patch.object(diagnostic, "_hydrate_material", return_value=material), \
                patch.object(diagnostic, "_build_record", return_value={"raw_contact_rows": [{"type": "hb", "target_binding": {"kind": "generated_label_group", "observer_ids": [4, 5]}}]}), \
                patch.object(observer, "parse_observer_trace", side_effect=[contact, counted]):
            result = diagnostic._control_observation(self.root, {})
        self.assertFalse(result["all_predictions_met"])

    def test_control_cannot_start_after_failed_receipt_or_with_tool_overrides(self):
        with patch.dict(os.environ, {"PROTSTRUCT_PROBE": "unexpected"}), \
                patch.object(diagnostic, "verify_observer_build", side_effect=AssertionError("must not build")):
            with self.assertRaisesRegex(diagnostic.DiagnosticError, "default tool resolution"):
                diagnostic.execute(self.root / "output", "unused")
        with patch.dict(os.environ, {}, clear=True), \
                patch.object(diagnostic, "replay", return_value={"complete": False}), \
                patch.object(diagnostic, "verify_observer_build", side_effect=AssertionError("must not build")):
            with self.assertRaisesRegex(diagnostic.DiagnosticError, "successfully replayed"):
                diagnostic.execute(self.root / "output", "unused", start_receipt="failed")

    def measured_phenix_fixture(self, prefix):
        banner = "Phenix: Python-based Hierarchical ENvironment for Integrated Xtallography\nVersion: 2.0\nRelease tag: 5936\n"
        setup = prefix / "phenix_env.sh"
        dispatcher = prefix / "bin/phenix.version"
        probe = {
            "probe_mode": "vendor_setup_environment", "configured_prefix": str(prefix), "resolved_prefix": str(prefix),
            "setup_configured_path": str(setup), "setup_resolved_path": str(setup), "setup_sha256": "a" * 64,
            "setup_argv": toolchain.phenix_setup_argv(setup), "setup_returncode": 0, "setup_stdout": "", "setup_stderr": "",
            "setup_version_fields": {"PHENIX_VERSION": "2.0-5936", "PHENIX_RELEASE_TAG": None},
            "setup_parsed_build": "2.0-5936", "configured_path": str(prefix / "phenix_bin/phenix.version"),
            "resolved_path": str(dispatcher), "sha256": "b" * 64, "argv": [str(dispatcher)],
            "returncode": 0, "stdout": banner, "stderr": "", "parsed_build": "2.0-5936",
            "ignored_inherited_version_variables": [], "ignored_inherited_shell_hooks": [],
        }
        return {"reported_version_source": "vendor_setup_environment", "reported_version": banner.strip(),
                "parsed_build": "2.0-5936", "version_probe": probe}

    def integrated_transport_fixture(self, *, source_bound_trim=False):
        """Replace external launches only; run actual helpers, emitters and validators."""
        import bench_t05_clashscore_h as benchmark
        import entry_sandbox

        build_root, _ = self.observer_build_fixture()
        observer_path = build_root / "probe-observer"
        original = diagnostic._control_bytes()
        archive = self.root / "owned-start.zip"
        with zipfile.ZipFile(archive, "w") as stream:
            stream.writestr(diagnostic.START_MEMBER, original)
        native_root = self.root / "standalone-tools"
        native_root.mkdir()
        paths = {}
        for name in ("reduce", "probe", "dictionary"):
            paths[name] = native_root / name
            paths[name].write_bytes(("owned external tool fixture " + name).encode("ascii"))
        vendor_root = self.root / "vendor-fixture"
        vendor_root.mkdir()
        vendor = phenix_fixtures.FakeCapture(vendor_root)
        vendor.original_hierarchy_pdb = original.decode("ascii")
        vendor.trimmed = original
        vendor.prepared = original
        vendor.reported_count = 2
        vendor.reported_n_clashes = 0
        vendor.reported_score = 0.0
        for line in (diagnostic.PROBE_SOURCE / "SOURCE_SHA256SUMS").read_text().splitlines():
            _, name = line.split("  ", 1)
            (vendor.prefix / (phenix_capture.SITE_PACKAGES + "probe/" + name)).write_bytes((diagnostic.PROBE_SOURCE / name).read_bytes())
        invocations = []
        version_invocations = []

        def observation(raw, count):
            lines = [line for line in raw.decode("ascii").splitlines() if line.startswith(("ATOM  ", "HETATM"))]
            originals = [native_fixtures.make_node(index, line, native.SET2 if line[17:20] == "HOH" else native.SET1 | native.SET2)
                         for index, line in enumerate(reversed(lines), 1)]
            if count:
                nodes = copy.deepcopy(originals)
                for node in nodes:
                    node["flags"] = native.SET1 if node["flags"] & native.SET1 else 0
                return b"atoms selected: 2\n", native_fixtures.trace_bytes(nodes, count=True)
            parent = next(node for node in originals if node["properties"] & native.WATER_PROP)
            generated = []
            for offset, coordinates in enumerate(((1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), 1):
                node = copy.deepcopy(parent)
                node.update(id=len(originals) + offset, parent_id=parent["id"], atom_type=native.ATOM_HOD,
                            atomname_hex=b" H? ".hex(), coordinates=list(coordinates), generated=True)
                generated.append(node)
            source = next(atom["probe_label"] for atom in v1._atoms(raw) if not atom["legacy_hoh"])
            contact = native_fixtures.raw_contact(source, native._native_label(generated[0]), "hb", "-0.1")
            return contact, native_fixtures.trace_bytes(originals, generated)

        def external_file(argv, output, **kwargs):
            argv = [os.fspath(value) for value in argv]
            invocations.append(argv)
            executable = argv[0]
            if executable in (str(paths["reduce"]), vendor.native_paths["reduce"]):
                raw = (kwargs["input_text"].encode("ascii") if argv[-1] == "-" else Path(argv[-1]).read_bytes())
                if "-trim" not in argv:
                    raw = original
                elif source_bound_trim and executable == vendor.native_paths["reduce"]:
                    raw = phenix_capture.TRIM_COMPLETION_REPORT + raw
                Path(output).write_bytes(raw)
            else:
                self.assertIn(executable, (str(paths["probe"]), vendor.native_paths["probe"], str(observer_path)))
                raw_input = kwargs.get("input_text")
                raw_input = raw_input.encode("ascii") if raw_input is not None else Path(argv[-1]).read_bytes()
                raw, trace = observation(raw_input, "-dumpatominfo" in argv)
                Path(output).write_bytes(raw)
                if executable == str(observer_path):
                    Path(kwargs["env"][diagnostic.TRACE_ENVIRONMENT]).write_bytes(trace)
            errors = kwargs.get("stderr")
            if errors is not None and not hasattr(errors, "write"):
                Path(errors).write_bytes(b"")
            return SimpleNamespace(returncode=(
                255 if source_bound_trim and executable == vendor.native_paths["reduce"]
                and "-trim" in argv else 0
            ))

        def external_phenix(argv, stdout, stderr, **kwargs):
            with Path(stderr).open("xb") as errors:
                return external_file(argv, stdout, stderr=errors, **kwargs)

        def external_version(argv, **kwargs):
            version_invocations.append(list(argv))
            self.assertEqual(argv[1:], ["-version"])
            if argv[0] == str(paths["reduce"]):
                return SimpleNamespace(returncode=2, stdout="", stderr="reduce.4.16.250520\n")
            self.assertEqual(argv[0], str(paths["probe"]))
            return SimpleNamespace(returncode=0, stdout="probe.2.26.021123\n", stderr="")

        def external_launch(sandbox, argv, log_name, **kwargs):
            (sandbox.path / log_name).write_bytes(b"owned external launch fixture; no native execution\n")
            request = json.loads(Path(argv[-1]).read_text())
            if "--worker" in argv:
                role = argv[argv.index("--worker") + 1]
                {"versions": diagnostic._version_worker, "standalone": diagnostic._standalone_worker,
                 "phenix-observer": diagnostic._observer_worker, "control": diagnostic._control_worker}[role](request)
            else:
                self.assertEqual(argv[1], str(diagnostic.REPO_ROOT / "scripts/onesar_t05_phenix_capture.py"))
                phenix_capture.capture(request, vendor_factory=vendor.factory, transport=external_phenix)
            record = process_receipt()
            record["arguments"] = list(argv)
            return SimpleNamespace(to_record=lambda: record)

        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.dict(os.environ, {}, clear=True))
        for name, value in (("ARCHIVE", archive), ("ARCHIVE_SHA256", diagnostic._sha(archive.read_bytes())),
                            ("START_SHA256", diagnostic._sha(original))):
            stack.enter_context(patch.object(diagnostic, name, value))
        stack.enter_context(patch.object(toolchain, "REDUCE", paths["reduce"]))
        stack.enter_context(patch.object(toolchain, "PROBE", paths["probe"]))
        stack.enter_context(patch.object(toolchain, "REDUCE_HET_DICT", paths["dictionary"]))
        stack.enter_context(patch.object(toolchain, "PHENIX_BIN", vendor.prefix / "phenix_bin"))
        stack.enter_context(patch.object(toolchain, "phenix", side_effect=lambda name: vendor.prefix / "phenix_bin" / name))
        stack.enter_context(patch.object(toolchain, "phenix_build_evidence", return_value=self.measured_phenix_fixture(vendor.prefix)))
        stack.enter_context(patch.object(toolchain, "run_capture", side_effect=external_version))
        stack.enter_context(patch.object(toolchain, "run_to_file", side_effect=external_file))
        stack.enter_context(patch.object(benchmark, "PROBE", paths["probe"]))
        stack.enter_context(patch.object(benchmark, "run_to_file", side_effect=external_file))
        stack.enter_context(patch.object(entry_sandbox.EntrySandbox, "run_logged", autospec=True, side_effect=external_launch))
        if source_bound_trim:
            stack.enter_context(patch.multiple(
                phenix_capture,
                **phenix_fixtures.SourceBoundTrimCompletionTests.owned_policy(vendor, original),
            ))
        return build_root / "build.json", invocations, version_invocations, vendor, paths

    def test_source_bound_trim_completion_capture_and_replay_keep_native_status(self):
        build, _, _, _, _ = self.integrated_transport_fixture(source_bound_trim=True)
        start = self.root / "source-bound-trim-start"
        result = diagnostic.execute(start, build)
        self.assertTrue(result["complete"])
        self.assertTrue(diagnostic.replay(start)["complete"])
        captured = json.loads((start / "phenix-stock" / "capture.json").read_text())
        trim = captured["calls"][0]
        self.assertEqual(trim["return_code"], 255)
        self.assertEqual(trim["caller_return_code"], 0)
        self.assertEqual(trim["completion_interpretation"]["complete_atom_count"], 3)
        self.assertIsNone(trim["completion_interpretation"]["observed_dispatcher_exit_status"])
        self.assertTrue(all(call["return_code"] == 0 for call in captured["calls"][1:]))
        control = self.root / "source-bound-trim-control"
        self.assertTrue(diagnostic.execute(control, build, start_receipt=start)["complete"])
        self.assertTrue(diagnostic.replay(control)["complete"])

    def test_source_bound_trim_replay_recomputes_interpretation_after_reseal(self):
        build, _, _, _, _ = self.integrated_transport_fixture(source_bound_trim=True)
        start = self.root / "source-bound-trim-mutated"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        capture_path = start / "phenix-stock" / "capture.json"
        captured = json.loads(capture_path.read_text())
        captured["calls"][0]["completion_interpretation"]["complete_atom_count"] += 1
        capture_path.write_text(json.dumps(captured, sort_keys=True, indent=2) + "\n")
        (start / "phenix-stock" / "01-trim" / "result.json").write_text(
            json.dumps(captured["calls"][0], sort_keys=True, indent=2) + "\n"
        )
        self.reseal_fixture(start)
        self.assert_fixture_transport_joins(start)
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic.replay(start)

    def test_nontrim_caller_status_and_interpretation_are_not_ignored(self):
        import shutil

        build, _, _, _, _ = self.integrated_transport_fixture()
        baseline = self.root / "nontrim-caller-baseline"
        self.assertTrue(diagnostic.execute(baseline, build)["complete"])
        mutations = [
            ("build", "caller_return_code", 1),
            ("primary", "caller_return_code", 1),
            ("printable", "caller_return_code", False),
            ("count", "caller_return_code", True),
            ("build", "caller_return_code", "0"),
            ("count", "caller_return_code", None),
            ("build", "completion_interpretation", {"caller_return_code": 0}),
            ("primary", "completion_interpretation", None),
        ]
        for index, (role, field, value) in enumerate(mutations):
            with self.subTest(role=role, field=field, value=value):
                candidate = self.root / ("nontrim-caller-mutated-%d" % index)
                shutil.copytree(baseline, candidate)
                self.assertTrue(diagnostic.replay(candidate)["complete"])
                capture_path = candidate / "phenix-stock" / "capture.json"
                captured = json.loads(capture_path.read_text())
                call = next(item for item in captured["calls"] if item["role"] == role)
                call[field] = value
                capture_path.write_text(json.dumps(captured, sort_keys=True, indent=2) + "\n")
                role_index = ["trim", "build", "primary", "printable", "count"].index(role) + 1
                result_path = candidate / "phenix-stock" / ("%02d-%s" % (role_index, role)) / "result.json"
                result_path.write_text(json.dumps(call, sort_keys=True, indent=2) + "\n")
                if role in {"primary", "printable", "count"}:
                    observer_path = candidate / "phenix-observer" / "worker-result.json"
                    observed = json.loads(observer_path.read_text())
                    observed[role]["stock"] = call
                    observer_path.write_text(json.dumps(observed, sort_keys=True, indent=2) + "\n")
                self.reseal_fixture(candidate)
                self.assert_fixture_transport_joins(candidate)
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(candidate)

    def test_retained_control_replays_offline_with_complete_parent_and_holds(self):
        control = diagnostic.REPO_ROOT / (
            "data/coscientists/openscientist/"
            "retained_1sar_t05_population_2026_12_06_phantom_control01"
        )
        start = diagnostic.REPO_ROOT / (
            "data/coscientists/openscientist/"
            "retained_1sar_t05_population_2026_12_06_attempt04"
        )
        refusal = AssertionError("retained replay must not launch a native tool")
        with patch.object(toolchain, "run_capture", side_effect=refusal), \
                patch.object(toolchain, "run_to_file", side_effect=refusal), \
                patch.object(toolchain, "phenix_build_evidence", side_effect=refusal):
            receipt = diagnostic.replay(control)
        self.assertTrue(receipt["complete"])
        self.assertEqual(receipt["artifacts_verified"], 147)
        self.assertEqual(receipt["scientific_holds"], diagnostic.SCIENTIFIC_HOLDS)
        self.assertEqual(receipt["scientific_holds"], {
            "actual_outcomes": [], "development_frozen": False,
            "execution_authorized": False, "frozen_result_free": False,
            "held_out_enrolled": False, "outcomes_included": False,
            "pass_criterion_bindings": [], "refmac_followup": "held",
            "selected_identifier": None,
        })
        for key in ("development_frozen", "execution_authorized", "frozen_result_free",
                    "held_out_enrolled", "outcomes_included"):
            self.assertIs(receipt["scientific_holds"][key], False)
        for key in ("actual_outcomes", "pass_criterion_bindings"):
            self.assertIs(type(receipt["scientific_holds"][key]), list)
            self.assertEqual(receipt["scientific_holds"][key], [])
        self.assertIsNone(receipt["scientific_holds"]["selected_identifier"])
        predictions = json.loads((control / "control-predictions.json").read_text())
        self.assertIs(predictions["all_predictions_met"], True)
        self.assertEqual(len(predictions["checks"]), 10)
        self.assertTrue(all(value is True for value in predictions["checks"].values()))
        self.assertEqual(predictions["generated_node_ids"], [4, 5])
        self.assertEqual(predictions["parent_ids"], [3])
        self.assertEqual(predictions["original_nodes"], 3)
        self.assertEqual(predictions["count_observations"], [
            {"cardinality": 2, "flag": 1, "visited": 3},
        ])
        self.assertIs(predictions["native_label_to_unique_node_mapping_inferred"], False)
        self.assertIsNone(predictions["scientific_score_prediction"])
        parent_bytes = (control / "parent-start" / "manifest.json").read_bytes()
        start_bytes = (start / "manifest.json").read_bytes()
        self.assertEqual(parent_bytes, start_bytes)
        self.assertEqual(diagnostic._sha(parent_bytes),
                         "ef54a865cc9671ca21c64189111a9b4e05ed2a4e6814c2210e40ea37c8251979")
        self.assertTrue(json.loads(parent_bytes)["complete"])

    def test_native_zero_nontrim_receipts_may_omit_caller_status(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        candidate = self.root / "nontrim-caller-absent"
        self.assertTrue(diagnostic.execute(candidate, build)["complete"])
        capture_path = candidate / "phenix-stock" / "capture.json"
        captured = json.loads(capture_path.read_text())
        observer_path = candidate / "phenix-observer" / "worker-result.json"
        observed = json.loads(observer_path.read_text())
        for index, call in enumerate(captured["calls"][1:], 2):
            call.pop("caller_return_code")
            result_path = candidate / "phenix-stock" / ("%02d-%s" % (index, call["role"])) / "result.json"
            original = json.loads(result_path.read_text())
            original.pop("caller_return_code")
            result_path.write_text(json.dumps(original, sort_keys=True, indent=2) + "\n")
            if call["role"] in {"primary", "printable", "count"}:
                observed[call["role"]]["stock"].pop("caller_return_code")
        observer_path.write_text(json.dumps(observed, sort_keys=True, indent=2) + "\n")
        capture_path.write_text(json.dumps(captured, sort_keys=True, indent=2) + "\n")
        self.reseal_fixture(candidate)
        self.assertTrue(diagnostic.replay(candidate)["complete"])

    def test_complete_synthetic_start_control_and_relocated_offline_replay(self):
        build, calls, versions, vendor, paths = self.integrated_transport_fixture()
        start = self.root / "start"
        control = self.root / "control"
        first = diagnostic.execute(start, build)
        self.assertTrue(first["complete"])
        self.assertEqual(len(calls), 13)
        self.assertEqual(sum(argv[0] == vendor.native_paths["probe"] for argv in calls), 3)
        second = diagnostic.execute(control, build, start_receipt=start)
        self.assertTrue(second["complete"])
        self.assertEqual(len(calls), 17)
        self.assertEqual(len(versions), 3)
        self.assertEqual(sum(argv[0] == str(paths["reduce"]) for argv in calls), 1)
        relocated = self.root / "relocated-control"
        control.rename(relocated)
        start.rename(self.root / "original-start-moved-away")
        vendor.prefix.rename(vendor.prefix.with_name("vendor-prefix-moved-away"))
        paths["probe"].rename(paths["probe"].with_name("probe-moved-away"))
        with patch.object(toolchain, "run_capture", side_effect=AssertionError("offline replay invoked native tool")), \
                patch.object(toolchain, "run_to_file", side_effect=AssertionError("offline replay invoked native tool")):
            replayed = diagnostic.replay(relocated)
        self.assertTrue(replayed["complete"])
        self.assertEqual(replayed["scientific_holds"], diagnostic.SCIENTIFIC_HOLDS)

    def synchronize_fixture_receipts(self, root):
        """Keep existing duplicate call records coherent in owned semantic cases."""
        def replace_existing(relative, value):
            path = root / relative
            self.assertTrue(path.is_file(), relative)
            write_json(path, value)

        live_path = root / "observer-build" / "live-file-verification.json"
        if live_path.is_file():
            live = json.loads(live_path.read_text())
            build_raw = (root / "observer-build" / "build.json").read_bytes()
            live["receipt"] = json.loads(build_raw)
            live["receipt_identity"].update(sha256=diagnostic._sha(build_raw), bytes=len(build_raw))
            write_json(live_path, live)

        for worker in ("standalone", "control"):
            path = root / worker / "worker-result.json"
            if not path.is_file():
                continue
            actual = json.loads(path.read_text())
            if worker == "standalone":
                replace_existing(worker + "/transport-reduce/result.json", actual["preparation"])
                replace_existing(worker + "/transport-stock-contact/result.json", actual["contact"]["stock"])
            else:
                replace_existing(worker + "/stock-contact/result.json", actual["contact"]["stock"])
            for relative, value in (("observer-contact", actual["contact"]["observer"]),
                                    ("stock-count", actual["count"]["stock"]),
                                    ("observer-count", actual["count"]["observer"])):
                replace_existing(worker + "/" + relative + "/result.json", value)
        capture_path = root / "phenix-stock" / "capture.json"
        if not capture_path.is_file():
            return
        captured = json.loads(capture_path.read_text())
        observer_path = root / "phenix-observer" / "worker-result.json"
        observed = json.loads(observer_path.read_text())
        for index, call in enumerate(captured["calls"], 1):
            role = call["role"]
            replace_existing("phenix-stock/%02d-%s/result.json" % (index, role), call)
            if role in {"primary", "printable", "count"}:
                observed[role]["stock"] = copy.deepcopy(call)
                replace_existing("phenix-observer/observer-" + role + "/result.json",
                                 observed[role]["observer"])
        write_json(observer_path, observed)
        request_path = root / "phenix-stock-request.json"
        request = json.loads(request_path.read_text())
        request["expected_sources"] = {
            name: identity["sha256"] for name, identity in captured["sources_before"].items()
        }
        write_json(request_path, request)

    def assert_fixture_transport_joins(self, root):
        manifest = json.loads((root / "manifest.json").read_text())
        materials = json.loads((root / manifest["materials"]["path"]).read_text())
        build = json.loads((root / "observer-build" / "build.json").read_text())
        diagnostic._replay_transport_receipts(root, manifest, materials, build)

    def reseal_fixture(self, root, *, rebuild_populations=False, synchronize_receipts=True):
        """Keep owned corruptions coherent so they reach the specific join."""
        if synchronize_receipts:
            self.synchronize_fixture_receipts(root)
        manifest = json.loads((root / "manifest.json").read_text())
        if rebuild_populations:
            materials = json.loads((root / "materials.json").read_text())
            write_json(root / "populations.json", {name: diagnostic._build_record(root, value) for name, value in materials.items()})
            comparison = (native.compare_native_population_materials(
                diagnostic._hydrate_material(root, materials["standalone"]),
                diagnostic._hydrate_material(root, materials["phenix"]),
            ) if set(materials) == {"standalone", "phenix"} else None)
            write_json(root / "comparison.json", comparison)
        for field in ("materials", "populations", "comparison", "parent_start_manifest"):
            if isinstance(manifest.get(field), dict) and (root / manifest[field]["path"]).is_file():
                manifest[field] = diagnostic._artifact(root, root / manifest[field]["path"])
        manifest["artifacts"] = diagnostic._inventory(root)
        write_json(root / "manifest.json", manifest)

    def test_replay_rejects_coherently_failed_or_changed_observer_build(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        baseline = self.root / "observer-build-admission-baseline"
        self.assertTrue(diagnostic.execute(baseline, build)["complete"])
        self.assertTrue(diagnostic.replay(baseline)["complete"])
        mutations = [
            ("failed-build", ("success",), False),
            ("schema", ("schema",), "unsupported-observer-build"),
            ("upstream", ("upstream_commit",), "0" * 40),
            ("environment", ("compiler_environment",), {"LC_ALL": "C", "CPATH": "/foreign"}),
            ("version-status", ("commands", 0, "returncode"), 1),
            ("compile-status", ("commands", 1, "returncode"), 1),
            ("recipe", ("commands", 1, "argv"), ["unrelated-compiler"]),
            ("label", ("commands", 1, "label"), "unrelated-build-step"),
            ("log-hash", ("commands", 1, "stdout_sha256"), "0" * 64),
            ("log-path", ("commands", 1, "stdout_path"), "unrelated.stdout"),
            ("log-bytes", None, b"changed retained compiler output\n"),
        ]
        for label, keys, value in mutations:
            with self.subTest(label=label):
                altered = self.root / ("observer-build-admission-" + label)
                shutil.copytree(baseline, altered)
                self.assertTrue(diagnostic.replay(altered)["complete"])
                build_path = altered / "observer-build/build.json"
                retained_build = json.loads(build_path.read_text())
                if keys is None:
                    (altered / "observer-build/compile.stdout").write_bytes(value)
                else:
                    target = retained_build
                    for key in keys[:-1]:
                        target = target[key]
                    target[keys[-1]] = value
                    write_json(build_path, retained_build)
                materials_path = altered / "materials.json"
                materials = json.loads(materials_path.read_text())
                for material in materials.values():
                    pin = material["identities"]["artifacts"]["observer_build_receipt"]
                    pin.update(sha256=diagnostic._sha(build_path.read_bytes()), bytes=build_path.stat().st_size)
                write_json(materials_path, materials)
                self.reseal_fixture(altered, rebuild_populations=True)
                self.assert_fixture_transport_joins(altered)
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(altered)

    def test_replay_joins_retained_full_observer_binary_identity(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        baseline = self.root / "observer-verification-baseline"
        self.assertTrue(diagnostic.execute(baseline, build)["complete"])
        live_relative = "observer-build/live-file-verification.json"
        original = json.loads((baseline / live_relative).read_text())
        mutations = [
            (("receipt", "success"), False),
            (("receipt_identity", "sha256"), "0" * 64),
            (("receipt_identity", "bytes"), original["receipt_identity"]["bytes"] + 1),
            (("binary", "path"), str(self.root / "different-observer")),
            (("binary", "sha256"), "0" * 64),
            (("binary", "bytes"), original["binary"]["bytes"] + 1),
            (("binary", "resolved_path"), str(self.root / "different-resolved-observer")),
        ]
        for index, (keys, value) in enumerate(mutations):
            with self.subTest(keys=keys):
                altered = self.root / ("observer-verification-mutated-%d" % index)
                shutil.copytree(baseline, altered)
                self.assertTrue(diagnostic.replay(altered)["complete"])
                live = json.loads((altered / live_relative).read_text())
                live[keys[0]][keys[1]] = value
                write_json(altered / live_relative, live)
                self.reseal_fixture(altered, synchronize_receipts=False)
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(altered)
        altered = self.root / "observer-verification-actual-call"
        shutil.copytree(baseline, altered)
        worker_path = altered / "standalone" / "worker-result.json"
        worker = json.loads(worker_path.read_text())
        worker["count"]["observer"]["executable"]["bytes"] += 1
        write_json(worker_path, worker)
        self.reseal_fixture(altered)
        with self.assertRaisesRegex(diagnostic.DiagnosticError, "actual observer call differs"):
            diagnostic.replay(altered)

    def test_original_input_identity_paths_join_the_validated_request(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        baseline = self.root / "original-input-join-baseline"
        self.assertTrue(diagnostic.execute(baseline, build)["complete"])
        for producer in ("standalone", "phenix"):
            for field in ("path", "resolved_path"):
                with self.subTest(producer=producer, field=field):
                    altered = self.root / ("original-input-%s-%s" % (producer, field))
                    shutil.copytree(baseline, altered)
                    self.assertTrue(diagnostic.replay(altered)["complete"])
                    different = str(baseline / "different-original.pdb")
                    if producer == "phenix":
                        path = altered / "phenix-stock" / "capture.json"
                        captured = json.loads(path.read_text())
                        captured["input"][field] = different
                        write_json(path, captured)
                    else:
                        path = altered / "standalone" / "worker-result.json"
                        worker = json.loads(path.read_text())
                        preparation = worker["preparation"]
                        preparation["input"][field] = different
                        preparation["input_after"][field] = different
                        if field == "path":
                            preparation["argv"][-1] = different
                            worker["preparation_argv"] = [copy.deepcopy(preparation["argv"])]
                            materials = json.loads((altered / "materials.json").read_text())
                            materials["standalone"]["identities"]["preparation_argv"] = copy.deepcopy(
                                worker["preparation_argv"]
                            )
                            write_json(altered / "materials.json", materials)
                        write_json(path, worker)
                    self.reseal_fixture(altered, rebuild_populations=producer == "standalone")
                    self.assert_fixture_transport_joins(altered)
                    with self.assertRaises(diagnostic.DiagnosticError):
                        diagnostic.replay(altered)

    def test_replay_joins_process_and_request_receipts_after_reseal(self):
        import shutil

        build, _, _, _, _ = self.integrated_transport_fixture()
        baseline = self.root / "receipt-request-baseline"
        self.assertTrue(diagnostic.execute(baseline, build)["complete"])
        self.assertTrue(diagnostic.replay(baseline)["complete"])
        wrong_observer = json.loads((baseline / "standalone-request.json").read_text())["observer"]
        wrong_observer["sha256"] = "0" * 64
        wrong_role_arguments = json.loads(
            (baseline / "phenix-observer-process.json").read_text()
        )["arguments"]
        mutations = [
            ("standalone-process.json", "arguments", ["/bin/true"]),
            ("standalone-process.json", "arguments", wrong_role_arguments),
            ("standalone-request.json", "model_sha256", "0" * 64),
            ("standalone-request.json", "output_root", str(baseline / "wrong-output")),
            ("standalone-request.json", "observer", wrong_observer),
            ("versions-request.json", "kind", "control"),
            ("phenix-observer-request.json", "capture_root", str(baseline / "standalone")),
            ("phenix-stock-request.json", "input_sha256", "0" * 64),
            ("phenix-stock-request.json", "input_path", str(baseline / "standalone" / "prepared.pdb")),
        ]
        for index, (relative, field, value) in enumerate(mutations):
            with self.subTest(relative=relative, field=field):
                candidate = self.root / ("receipt-request-mutated-%d" % index)
                shutil.copytree(baseline, candidate)
                self.assertTrue(diagnostic.replay(candidate)["complete"])
                path = candidate / relative
                record = json.loads(path.read_text())
                record[field] = value
                path.write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
                self.reseal_fixture(candidate, synchronize_receipts=False)
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(candidate)

    def test_replay_joins_original_native_result_receipts_after_reseal(self):
        import shutil

        build, _, _, _, _ = self.integrated_transport_fixture()
        baseline = self.root / "receipt-original-baseline"
        self.assertTrue(diagnostic.execute(baseline, build)["complete"])
        self.assertTrue(diagnostic.replay(baseline)["complete"])
        control = self.root / "receipt-original-control"
        self.assertTrue(diagnostic.execute(control, build, start_receipt=baseline)["complete"])
        mutations = [
            (baseline, "standalone/transport-reduce/result.json", "returncode"),
            (baseline, "standalone/transport-stock-contact/result.json", "returncode"),
            (baseline, "standalone/stock-count/result.json", "returncode"),
            (baseline, "standalone/observer-contact/result.json", "returncode"),
            (baseline, "phenix-stock/01-trim/result.json", "return_code"),
            (baseline, "phenix-stock/03-primary/result.json", "return_code"),
            (baseline, "phenix-observer/observer-primary/result.json", "returncode"),
            (control, "control/stock-count/result.json", "returncode"),
            (control, "control/observer-contact/result.json", "returncode"),
        ]
        for index, (source, relative, return_field) in enumerate(mutations):
            with self.subTest(relative=relative):
                candidate = self.root / ("receipt-original-mutated-%d" % index)
                shutil.copytree(source, candidate)
                self.assertTrue(diagnostic.replay(candidate)["complete"])
                path = candidate / relative
                record = json.loads(path.read_text())
                record[return_field] = 1
                record["complete"] = False
                path.write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
                self.reseal_fixture(candidate, synchronize_receipts=False)
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(candidate)

    def test_retained_phenix_primary_and_count_join_original_capture(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        start = self.root / "start"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        for role in ("primary", "count"):
            with self.subTest(role=role):
                altered = self.root / ("wrong-capture-" + role)
                shutil.copytree(start, altered)
                capture_path = altered / "phenix-stock/capture.json"
                record = json.loads(capture_path.read_text())
                next(call for call in record["calls"] if call["role"] == role)["argv"][-1] = "unrelated-input"
                write_json(capture_path, record)
                self.reseal_fixture(altered)
                self.assert_fixture_transport_joins(altered)
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(altered)

    def test_retained_native_stdin_reference_must_open_actual_bytes(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        start = self.root / "start"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        for producer in ("stock", "observer"):
            for role in ("primary", "printable", "count"):
                with self.subTest(producer=producer, role=role):
                    altered = self.root / ("bad-stdin-" + producer + "-" + role)
                    shutil.copytree(start, altered)
                    if producer == "stock":
                        path = altered / "phenix-stock/capture.json"
                        record = json.loads(path.read_text())
                        call = next(call for call in record["calls"] if call["role"] == role)
                    else:
                        path = altered / "phenix-observer/worker-result.json"
                        record = json.loads(path.read_text())
                        call = record[role]["observer"]
                    call["stdin"]["path"] = str(start / "missing-actual-stdin")
                    write_json(path, record)
                    self.reseal_fixture(altered)
                    self.assert_fixture_transport_joins(altered)
                    with self.assertRaises(diagnostic.DiagnosticError):
                        diagnostic.replay(altered)

    def test_phenix_preparation_vectors_join_effective_executable_and_dictionary(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        start = self.root / "start"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        capture_path = start / "phenix-stock/capture.json"
        record = json.loads(capture_path.read_text())
        materials = json.loads((start / "materials.json").read_text())
        record["calls"][0]["argv"][2] = "unrelated-dictionary"
        materials["phenix"]["identities"]["preparation_argv"][0][2] = "unrelated-dictionary"
        write_json(capture_path, record)
        write_json(start / "materials.json", materials)
        self.reseal_fixture(start, rebuild_populations=True)
        self.assert_fixture_transport_joins(start)
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic.replay(start)

    def test_retained_probe_source_closure_cannot_omit_changed_member(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        start = self.root / "start"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        build_path = start / "observer-build/build.json"
        retained_build = json.loads(build_path.read_text())
        del retained_build["source_sha256"]["probe.c"]
        write_json(build_path, retained_build)
        capture_path = start / "phenix-stock/capture.json"
        captured = json.loads(capture_path.read_text())
        for phase in ("sources_before", "sources_after"):
            captured[phase][phenix_capture.SITE_PACKAGES + "probe/probe.c"]["sha256"] = "f" * 64
        write_json(capture_path, captured)
        materials = json.loads((start / "materials.json").read_text())
        for value in materials.values():
            identity = value["identities"]["artifacts"]["observer_build_receipt"]
            identity["sha256"] = diagnostic._sha(build_path.read_bytes())
            identity["bytes"] = build_path.stat().st_size
        write_json(start / "materials.json", materials)
        self.reseal_fixture(start, rebuild_populations=True)
        self.assert_fixture_transport_joins(start)
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic.replay(start)

    def test_preparation_error_stream_refuses_even_when_receipts_are_resealed(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        start = self.root / "start"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        captured_path = start / "phenix-stock/capture.json"
        captured = json.loads(captured_path.read_text())
        error_identity = captured["calls"][0]["stderr"]
        error_path = Path(error_identity["path"])
        error_path.write_bytes(b"ERROR: native preparation failed\n")
        error_identity["sha256"] = diagnostic._sha(error_path.read_bytes())
        error_identity["size_bytes"] = error_path.stat().st_size
        write_json(captured_path, captured)
        self.reseal_fixture(start)
        self.assert_fixture_transport_joins(start)
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic.replay(start)

    def test_empty_or_wrong_manifest_build_closure_is_refused(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        start = self.root / "start"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        for field, value in (("source_sha256", {}), ("source_manifest_sha256", "f" * 64)):
            with self.subTest(field=field):
                altered = self.root / ("bad-" + field)
                shutil.copytree(start, altered)
                build_path = altered / "observer-build/build.json"
                record = json.loads(build_path.read_text())
                record[field] = value
                write_json(build_path, record)
                materials = json.loads((altered / "materials.json").read_text())
                for material in materials.values():
                    pin = material["identities"]["artifacts"]["observer_build_receipt"]
                    pin.update(sha256=diagnostic._sha(build_path.read_bytes()), bytes=build_path.stat().st_size)
                write_json(altered / "materials.json", materials)
                self.reseal_fixture(altered, rebuild_populations=True)
                self.assert_fixture_transport_joins(altered)
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(altered)

    def test_file_input_path_hash_and_size_are_joined(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        start = self.root / "start"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        for field in ("path", "sha256", "bytes"):
            with self.subTest(field=field):
                altered = self.root / ("bad-file-" + field)
                shutil.copytree(start, altered)
                worker_path = altered / "standalone/worker-result.json"
                worker = json.loads(worker_path.read_text())
                material_path = altered / "materials.json"
                materials = json.loads(material_path.read_text())
                if field == "path":
                    wrong_file = altered / "same-bytes-wrong-file.pdb"
                    wrong_file.write_bytes(diagnostic._read_artifact(altered, materials["standalone"]["prepared_pdb"]))
                    recorded_path = str(start / wrong_file.name)
                    for role in ("contact", "count"):
                        for producer in ("stock", "observer"):
                            worker[role][producer]["input"]["path"] = recorded_path
                            worker[role][producer]["argv"][-1] = recorded_path
                            materials["standalone"][role][producer]["argv"][-1] = recorded_path
                elif field == "sha256":
                    worker["contact"]["stock"]["input"][field] = "f" * 64
                else:
                    worker["contact"]["stock"]["input"][field] += 1
                write_json(worker_path, worker)
                write_json(material_path, materials)
                self.reseal_fixture(altered, rebuild_populations=True)
                self.assert_fixture_transport_joins(altered)
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(altered)

    def test_retained_stderr_checks_allow_benign_reduce_and_reject_errors(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        start = self.root / "start"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        for label, raw in (("benign", b"Reduce: retained informational summary\n"), ("error", b"ERROR: native preparation failed\n")):
            altered = self.root / ("standalone-stderr-" + label)
            shutil.copytree(start, altered)
            worker_path = altered / "standalone/worker-result.json"
            worker = json.loads(worker_path.read_text())
            identity = worker["preparation"]["stderr"]
            relative = Path(identity["path"]).relative_to(start)
            (altered / relative).write_bytes(raw)
            identity.update(sha256=diagnostic._sha(raw), bytes=len(raw))
            write_json(worker_path, worker)
            self.reseal_fixture(altered)
            if label == "benign":
                self.assertTrue(diagnostic.replay(altered)["complete"])
            else:
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(altered)

        altered = self.root / "printable-stderr-error"
        shutil.copytree(start, altered)
        capture_path = altered / "phenix-stock/capture.json"
        captured = json.loads(capture_path.read_text())
        call = next(call for call in captured["calls"] if call["role"] == "printable")
        identity = call["stderr"]
        relative = Path(identity["path"]).relative_to(start)
        raw = b"ERROR: native printable call failed\n"
        (altered / relative).write_bytes(raw)
        identity.update(sha256=diagnostic._sha(raw), size_bytes=len(raw))
        write_json(capture_path, captured)
        pair_path = altered / "phenix-printable-pair.json"
        pair = json.loads(pair_path.read_text())
        pair["stock"]["stderr"] = diagnostic._artifact(altered, altered / relative)
        write_json(pair_path, pair)
        worker_path = altered / "phenix-observer/worker-result.json"
        worker = json.loads(worker_path.read_text())
        worker["printable"]["stock"]["stderr"] = identity
        write_json(worker_path, worker)
        self.reseal_fixture(altered)
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic.replay(altered)

    def test_portable_control_requires_intact_successful_related_start(self):
        build, _, _, _, _ = self.integrated_transport_fixture()
        start, control = self.root / "start", self.root / "control"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        self.assertTrue(diagnostic.execute(control, build, start_receipt=start)["complete"])
        for mode in ("missing", "changed", "failed", "unrelated"):
            with self.subTest(mode=mode):
                altered = self.root / ("bad-parent-" + mode)
                shutil.copytree(control, altered)
                parent_manifest_path = altered / "parent-start/manifest.json"
                if mode == "missing":
                    parent_manifest_path.rename(parent_manifest_path.with_name("preserved-missing-manifest.json"))
                elif mode == "changed":
                    (altered / "parent-start/original.pdb").write_bytes(b"changed parent input\n")
                else:
                    parent = json.loads(parent_manifest_path.read_text())
                    if mode == "failed":
                        parent["complete"] = False
                    else:
                        parent["subject"] = "owned_three_oxygen_water_control"
                    write_json(parent_manifest_path, parent)
                self.reseal_fixture(altered)
                self.assert_fixture_transport_joins(altered)
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(altered)

    def test_version_status_hash_binary_and_phenix_prefix_are_bound(self):
        build, _, _, vendor, _ = self.integrated_transport_fixture()
        start = self.root / "start"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        for mode in ("status", "hash", "binary", "size", "prefix"):
            with self.subTest(mode=mode):
                altered = self.root / ("bad-version-" + mode)
                shutil.copytree(start, altered)
                path = altered / "versions/versions.json"
                versions = json.loads(path.read_text())
                if mode == "status":
                    versions["probe"]["returncode"] = 1
                elif mode == "hash":
                    versions["probe"]["stdout_sha256"] = "f" * 64
                elif mode == "binary":
                    versions["probe"]["executable"]["sha256"] = "f" * 64
                elif mode == "size":
                    versions["probe"]["executable"]["bytes"] += 1
                else:
                    versions["phenix"] = self.measured_phenix_fixture(vendor.prefix.with_name("different-prefix"))
                write_json(path, versions)
                environment = json.loads((altered / "software-environment.json").read_text())
                environment["external_tools"] = versions
                write_json(altered / "software-environment.json", environment)
                self.reseal_fixture(altered)
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(altered)

    def test_phenix_preparation_line_transforms_are_replayed_exactly(self):
        build, _, _, vendor, _ = self.integrated_transport_fixture()
        vendor.original_hierarchy_pdb = "REMARK owned hierarchy serialization\n" + vendor.original_hierarchy_pdb
        start = self.root / "start"
        self.assertTrue(diagnostic.execute(start, build)["complete"])
        captured = json.loads((start / "phenix-stock/capture.json").read_text())
        self.assertNotEqual(Path(captured["calls"][0]["stdin"]["path"]).read_bytes(), (start / "original.pdb").read_bytes())
        for role, field in (("build", "stdin"), ("build", "stdout")):
            with self.subTest(role=role, field=field):
                altered = self.root / ("bad-transform-" + field)
                shutil.copytree(start, altered)
                path = altered / "phenix-stock/capture.json"
                record = json.loads(path.read_text())
                call = next(call for call in record["calls"] if call["role"] == role)
                identity = call[field]
                relative = Path(identity["path"]).relative_to(start)
                raw = (altered / relative).read_bytes() + b"\n"
                (altered / relative).write_bytes(raw)
                identity.update(sha256=diagnostic._sha(raw), size_bytes=len(raw))
                write_json(path, record)
                self.reseal_fixture(altered)
                self.assert_fixture_transport_joins(altered)
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic.replay(altered)

    def encoded_input_path(self, length, *, unicode_name=False):
        directory = self.root / ("unicode-input" if unicode_name else "ascii-input")
        directory.mkdir(exist_ok=True)
        remaining = length - len(os.fsencode(str(directory))) - 1
        self.assertGreater(remaining, 5)
        if unicode_name:
            body = "\N{LATIN SMALL LETTER E WITH ACUTE}" * ((remaining - 4) // 2)
            body += "x" * ((remaining - 4) % 2)
        else:
            body = "x" * (remaining - 4)
        path = directory / (body + ".pdb")
        path.write_bytes(diagnostic._control_bytes())
        self.assertEqual(len(os.fsencode(str(path))), length)
        return path

    def test_probe_file_argument_256_bytes_is_refused_before_transport(self):
        model = self.encoded_input_path(256)
        executable = self.root / "owned-probe"
        executable.write_bytes(b"owned fake executable")
        calls = []

        def external(argv, output, **kwargs):
            calls.append(list(argv))
            Path(output).write_bytes(b"atoms selected: 2\n")
            if diagnostic.TRACE_ENVIRONMENT in kwargs["env"]:
                Path(kwargs["env"][diagnostic.TRACE_ENVIRONMENT]).write_bytes(b"owned trace")
            return SimpleNamespace(returncode=0)

        for role in ("stock-count", "observer-contact", "control-stock"):
            with self.subTest(role=role), patch.object(toolchain, "run_to_file", side_effect=external):
                with self.assertRaises(diagnostic.DiagnosticError):
                    diagnostic._native_call(
                        self.root, role, [str(executable), "-q", "-mc", "-het", "-dumpatominfo", "ogt33 not water", str(model)],
                        model, observer={} if role.startswith("observer") else None,
                    )
        self.assertEqual(calls, [])

    def test_probe_filename_limit_counts_encoded_bytes_not_unicode_characters(self):
        model = self.encoded_input_path(256, unicode_name=True)
        self.assertLess(len(str(model)), 256)
        executable = self.root / "owned-probe"
        executable.write_bytes(b"owned fake executable")
        calls = []

        def external(argv, output, **kwargs):
            calls.append(list(argv))
            Path(output).write_bytes(b"atoms selected: 2\n")
            return SimpleNamespace(returncode=0)

        with patch.object(toolchain, "run_to_file", side_effect=external), self.assertRaises(diagnostic.DiagnosticError):
            diagnostic._native_call(self.root, "unicode-count", [str(executable), "-dumpatominfo", "ogt33 not water", str(model)], model)
        self.assertEqual(calls, [])

    def test_probe_255_byte_file_argument_and_stdin_route_are_unchanged(self):
        short = self.encoded_input_path(255)
        long = self.encoded_input_path(256, unicode_name=True)
        executable = self.root / "owned-probe"
        executable.write_bytes(b"owned fake executable")
        calls = []

        def external(argv, output, **kwargs):
            calls.append((list(argv), kwargs.get("input_text")))
            Path(output).write_bytes(b"atoms selected: 2\n")
            return SimpleNamespace(returncode=0)

        with patch.object(toolchain, "run_to_file", side_effect=external):
            diagnostic._native_call(self.root, "maximum-file", [str(executable), "-dumpatominfo", "ogt33 not water", str(short)], short)
            diagnostic._native_call(self.root, "stdin-long-backing-file", [str(executable), "-dumpatominfo", "ogt33 not water", "-"],
                                    long, input_bytes=long.read_bytes())
        self.assertEqual(calls[0][0][-1], str(short))
        self.assertEqual(calls[1][0][-1], "-")
        self.assertEqual(calls[1][1].encode("ascii"), long.read_bytes())

    def test_real_standalone_helper_uses_short_exact_prepared_copy_before_probe(self):
        build, calls, _, _, paths = self.integrated_transport_fixture()
        original = self.root / ("owned_long_start_" + "x" * 100 + ".pdb")
        original.write_bytes(diagnostic._control_bytes())
        work = self.root / "short-prepared-work"
        diagnostic._standalone_worker({
            "output_root": str(work), "model": str(original), "model_sha256": diagnostic._sha(original.read_bytes()),
            "observer": diagnostic._identity(build.parent / "probe-observer"),
        })
        receipt = json.loads((work / "worker-result.json").read_text())
        prepared = work / "prepared.pdb"
        self.assertEqual(receipt["prepared"], str(prepared))
        self.assertLessEqual(len(os.fsencode(str(prepared))), 255)
        cached = receipt["cached_reduce_output"]
        self.assertGreater(len(os.fsencode(cached["path"])), 255)
        self.assertEqual(Path(cached["path"]).read_bytes(), prepared.read_bytes())
        self.assertEqual(cached["sha256"], diagnostic._sha(prepared.read_bytes()))
        for argv in calls:
            if argv[0] in (str(paths["probe"]), str(build.parent / "probe-observer")):
                self.assertEqual(argv[-1], str(prepared))

    def test_real_standalone_import_bound_helper_refuses_still_long_final_copy(self):
        build, calls, _, _, paths = self.integrated_transport_fixture()
        original = self.root / "owned-start.pdb"
        original.write_bytes(diagnostic._control_bytes())
        needed = 256 - len(os.fsencode(str(self.root))) - len(os.fsencode("/job/prepared.pdb")) - 1
        self.assertGreater(needed, 0)
        parent = self.root / ("x" * needed)
        parent.mkdir()
        work = parent / "job"
        self.assertGreaterEqual(len(os.fsencode(str(work / "prepared.pdb"))), 256)
        with self.assertRaises(diagnostic.DiagnosticError):
            diagnostic._standalone_worker({
                "output_root": str(work), "model": str(original), "model_sha256": diagnostic._sha(original.read_bytes()),
                "observer": diagnostic._identity(build.parent / "probe-observer"),
            })
        self.assertEqual([argv[0] for argv in calls], [str(paths["reduce"])])
        self.assertTrue((work / "transport-reduce/stdout").is_file())


if __name__ == "__main__":
    unittest.main()
