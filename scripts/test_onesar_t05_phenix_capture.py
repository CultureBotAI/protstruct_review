#!/usr/bin/env python3
"""Owned, hermetic transport fixtures; no installed PHENIX or native tool runs."""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import onesar_t05_phenix_capture as capture
import toolchain


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class FakeCapture:
    def __init__(self, root):
        self.root = root
        self.prefix = root / "phenix"
        self.prefix.mkdir()
        self.sources = {}
        names = list(capture.SOURCE_PATHS) + [
            capture.SITE_PACKAGES + "probe/" + name for name in capture.PROBE_CLOSURE_NAMES
        ]
        for relative in names:
            path = self.prefix / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = ("owned synthetic source " + relative + "\n").encode("ascii")
            path.write_bytes(raw)
            self.sources[relative] = digest(raw)
        self.native_paths = {}
        for role, relative in (
            ("reduce", "build/reduce/exe/reduce"),
            ("probe", "build/probe/exe/probe"),
            ("dictionary", "modules/reduce/reduce_wwPDB_het_dict.txt"),
        ):
            path = self.prefix / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(("owned " + role + "\n").encode("ascii"))
            self.native_paths[role] = str(path)
        self.original = root / "original.pdb"
        self.original.write_bytes(b"ORIGINAL OWNED SYNTHETIC INPUT\n")
        self.request = {
            "schema_version": 1,
            "input_path": str(self.original),
            "input_sha256": digest(self.original.read_bytes()),
            "phenix_prefix": str(self.prefix),
            "output_root": str(root / "capture"),
            "expected_sources": dict(self.sources),
        }
        self.original_hierarchy_pdb = "ORIGINAL HIERARCHY\n"
        self.trimmed = b"TRIMMED LINE 1\nTRIMMED LINE 2\n"
        self.prepared = b"PREPARED LINE 1\nPREPARED LINE 2\n"
        self.occupancies = [1.0, 0.3]
        self.transport_calls = []
        self.dispatcher_calls = []
        self.vendor_options = None
        self.responses = {}
        self.before_result = None
        self.native_hook = None
        self.skip_count = False
        self.extra_probe = False
        self.prepared_mismatch = False
        self.reject_modified_hierarchy = False
        self.probe_payload_mismatch = False
        self.native_override = None
        self.reported_count = 2
        self.reported_n_clashes = 1
        self.reported_score = 500.0
        self.models = [object()]

        def forbidden(*args, **kwargs):
            raise AssertionError("legacy shell/detaching transport must not run")

        self.legacy_reduce = forbidden
        self.legacy_probe = forbidden
        self.dispatcher_subprocess = SimpleNamespace(call=forbidden)
        self.dispatcher = SimpleNamespace(subprocess=self.dispatcher_subprocess)

        def dispatch(args):
            self.dispatcher_calls.append(list(args))
            argv = [self.native_paths["reduce"], "-DB", self.native_paths["dictionary"], "-ALLALT"] + list(args)
            if self.native_override is not None:
                argv = self.native_override(argv)
            self.dispatcher.subprocess.call(argv)

        self.dispatcher.run = dispatch
        self.vendor = SimpleNamespace(
            run_reduce_with_timeout=forbidden,
            easy_run=SimpleNamespace(fully_buffered=forbidden),
        )

        def invoke(pdb_hierarchy, **options):
            self.vendor_options = options
            first = self.vendor.run_reduce_with_timeout(
                parameters=" -quiet -trim -", stdin_lines=self.original_hierarchy_pdb,
            )
            first.raise_if_errors()
            second = self.vendor.run_reduce_with_timeout(
                parameters="-oh -his -flip -keep -allalt -limit120 -pen9999 -",
                stdin_lines=first.stdout_lines,
            )
            prepared = "\n".join(second.stdout_lines)
            expected_ogt = int(min(10, max(atom.occ for atom in pdb_hierarchy.atoms())))
            executable = shlex.quote(self.native_paths["probe"])
            source = '"ogt%d not water"' % expected_ogt
            target = '"ogt%d"' % expected_ogt
            primary = "%s -u -q -mc -het -once -NOVDWOUT %s %s -" % (executable, source, target)
            printable = "%s -u -q -mc -het -once %s %s -" % (executable, source, target)
            count = "%s -q -mc -het -dumpatominfo %s -" % (executable, source)
            self.vendor.easy_run.fully_buffered(primary, stdin_lines=prepared)
            self.vendor.easy_run.fully_buffered(
                printable, stdin_lines=prepared + ("\nDIFFERENT" if self.probe_payload_mismatch else ""),
            )
            if not self.skip_count:
                counted = self.vendor.easy_run.fully_buffered(count, stdin_lines=prepared)
                if counted.format_errors_if_any():
                    raise AssertionError("fake native count error")
            if self.extra_probe:
                self.vendor.easy_run.fully_buffered(count, stdin_lines=prepared)
            if self.before_result:
                self.before_result()
            if self.reject_modified_hierarchy and options["save_modified_hierarchy"]:
                raise TypeError("input() got an unexpected keyword argument 'pdb_string'")
            manager = SimpleNamespace(
                h_pdb_string=prepared + ("\nDIFFERENT" if self.prepared_mismatch else ""),
                n_atoms=self.reported_count,
                n_clashes=self.reported_n_clashes,
            )
            return SimpleNamespace(
                probe_clashscore_manager=manager, get_clashscore=lambda: self.reported_score,
            )

        self.vendor.clashscore = invoke

    def factory(self, prefix):
        if prefix != self.prefix:
            raise AssertionError("wrong configured prefix")
        hierarchy = SimpleNamespace(
            models=lambda: self.models,
            atoms=lambda: [SimpleNamespace(occ=occ) for occ in self.occupancies],
        )
        return SimpleNamespace(
            clashscore=self.vendor, dispatcher=self.dispatcher,
            hierarchy=lambda path: hierarchy, native_paths=self.native_paths,
        )

    def transport(self, argv, stdout, stderr, *, input_text, timeout, env):
        if "-trim" in argv:
            role, default = "trim", self.trimmed
        elif argv[0] == self.native_paths["reduce"]:
            role, default = "build", self.prepared
        elif "-dumpatominfo" in argv:
            role, default = "count", b"atoms selected: 2\n"
        elif "-NOVDWOUT" in argv:
            role, default = "primary", b"OWNED PRIMARY RAW\n"
        else:
            role, default = "printable", b"OWNED PRINTABLE RAW\n"
        self.transport_calls.append((role, list(argv), input_text, timeout, env))
        if self.native_hook:
            self.native_hook(role, argv)
        outcome = self.responses.get(role, (0, default, b""))
        if isinstance(outcome, BaseException):
            Path(stdout).write_bytes(b"retained partial stdout\n")
            Path(stderr).write_bytes(b"retained partial stderr\n")
            raise outcome
        returncode, out, err = outcome
        Path(stdout).write_bytes(out)
        Path(stderr).write_bytes(err)
        return SimpleNamespace(returncode=returncode)

    def run(self):
        return capture.capture(self.request, vendor_factory=self.factory, transport=self.transport)

    def retained(self):
        return json.loads((Path(self.request["output_root"]) / "capture.json").read_text())


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.fake = FakeCapture(self.root)

    def assert_restored(self):
        self.assertIs(self.fake.vendor.run_reduce_with_timeout, self.fake.legacy_reduce)
        self.assertIs(self.fake.vendor.easy_run.fully_buffered, self.fake.legacy_probe)
        self.assertIs(self.fake.dispatcher.subprocess, self.fake.dispatcher_subprocess)

    def test_complete_actual_five_call_capture_and_cli_options(self):
        result = self.fake.run()
        self.assertTrue(result["complete"])
        self.assertEqual(tuple(call["role"] for call in result["calls"]), capture.EXPECTED_ROLES)
        self.assertEqual(self.fake.vendor_options, capture.CLI_OPTIONS)
        self.assertEqual(result["hierarchy_max_occupancy"], 1.0)
        self.assertEqual(result["probe_occupancy_selector_percent"], 1)
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["frozen_result_free"])
        self.assertIsNone(result["selected_identifier"])
        self.assertEqual(result["pass_criterion_bindings"], [])
        self.assertEqual(result["sources_before"], result["sources_after"])
        self.assert_restored()
        for call in result["calls"]:
            self.assertTrue(call["complete"])
            self.assertEqual(call["return_code"], 0)
            self.assertEqual(call["session_policy"], "inherits_outer_owner_process_group")
            for label in ("stdin", "stdout", "stderr"):
                self.assertEqual(digest(Path(call[label]["path"]).read_bytes()), call[label]["sha256"])
        self.assertNotEqual(result["calls"][2]["stdout"]["sha256"], result["calls"][3]["stdout"]["sha256"])

    def test_actual_dispatcher_prefix_and_stdin_shapes_are_retained(self):
        result = self.fake.run()
        trim, build, primary, printable, count = result["calls"]
        for call in (trim, build):
            self.assertEqual(call["argv"][:4], [
                self.fake.native_paths["reduce"], "-DB", self.fake.native_paths["dictionary"], "-ALLALT",
            ])
            self.assertTrue(call["parent_request"].startswith("molprobity.reduce "))
            self.assertEqual(call["timeout_seconds"], 200)
        self.assertEqual(Path(trim["stdin"]["path"]).read_bytes(), self.fake.original_hierarchy_pdb.encode("ascii"))
        self.assertEqual(Path(build["stdin"]["path"]).read_bytes(), self.fake.trimmed)
        expected_prepared = b"PREPARED LINE 1\nPREPARED LINE 2"
        for call in (primary, printable, count):
            self.assertEqual(Path(call["stdin"]["path"]).read_bytes(), expected_prepared)
        self.assertEqual(Path(result["prepared_pdb"]["path"]).read_bytes(), expected_prepared)
        self.assertIn("-NOVDWOUT", primary["argv"])
        self.assertNotIn("-NOVDWOUT", printable["argv"])
        self.assertIn("-dumpatominfo", count["argv"])

    def test_stdin_helper_preserves_string_and_sequence_distinction(self):
        self.assertEqual(capture.stdin_bytes("A\nB"), b"A\nB")
        self.assertEqual(capture.stdin_bytes(["A", "B"]), b"A\nB\n")
        self.assertEqual(capture.stdin_bytes([]), b"")
        self.assertEqual(capture.stdin_bytes([""]), b"")
        self.assertEqual(capture.stdin_bytes(("",)), b"")
        with self.assertRaises(capture.CaptureError):
            capture.stdin_bytes(b"A")
        with self.assertRaises(capture.CaptureError):
            capture.stdin_bytes("non-ASCII \N{GREEK SMALL LETTER ALPHA}")

    def test_status_one_is_refused_and_retains_raw_failure(self):
        self.fake.responses["trim"] = (1, b"partial trim\n", b"native status one\n")
        with self.assertRaisesRegex(capture.CaptureError, "returned 1"):
            self.fake.run()
        result = self.fake.retained()
        self.assertFalse(result["complete"])
        self.assertEqual(len(result["calls"]), 1)
        self.assertEqual(result["calls"][0]["return_code"], 1)
        self.assertEqual(Path(result["calls"][0]["stdout"]["path"]).read_bytes(), b"partial trim\n")
        self.assert_restored()

    def test_zero_exit_dictionary_error_is_refused(self):
        self.fake.responses["build"] = (0, self.fake.prepared, b"ERROR: cannot open dictionary\n")
        with self.assertRaisesRegex(capture.CaptureError, "stderr reports an error"):
            self.fake.run()
        self.assertEqual(len(self.fake.retained()["calls"]), 2)
        self.assert_restored()

    def test_timeout_keeps_partial_outputs_and_restores_both_seams(self):
        self.fake.responses["primary"] = subprocess.TimeoutExpired(["owned-probe"], 200)
        with self.assertRaises(subprocess.TimeoutExpired):
            self.fake.run()
        result = self.fake.retained()
        self.assertTrue(result["calls"][-1]["timed_out"])
        self.assertEqual(Path(result["calls"][-1]["stdout"]["path"]).read_bytes(), b"retained partial stdout\n")
        self.assert_restored()

    def test_missing_probe_call_cannot_be_complete(self):
        self.fake.skip_count = True
        with self.assertRaisesRegex(capture.CaptureError, "all five"):
            self.fake.run()
        self.assertEqual(len(self.fake.retained()["calls"]), 4)
        self.assert_restored()

    def test_extra_probe_call_is_refused(self):
        self.fake.extra_probe = True
        with self.assertRaisesRegex(capture.CaptureError, "additional"):
            self.fake.run()
        self.assertEqual(len(self.fake.retained()["calls"]), 5)
        self.assertFalse(self.fake.retained()["complete"])

    def test_probe_roles_must_share_exact_prepared_bytes(self):
        self.fake.probe_payload_mismatch = True
        with self.assertRaisesRegex(capture.CaptureError, "identical prepared"):
            self.fake.run()
        self.assertEqual(len(self.fake.retained()["calls"]), 3)

    def test_manager_prepared_string_must_equal_observed_stdin(self):
        self.fake.prepared_mismatch = True
        with self.assertRaisesRegex(capture.CaptureError, "hierarchy string"):
            self.fake.run()

    def test_original_input_mutation_is_refused(self):
        self.fake.before_result = lambda: self.fake.original.write_bytes(b"CHANGED\n")
        with self.assertRaisesRegex(capture.CaptureError, "input or inspected source changed"):
            self.fake.run()

    def test_source_mutation_is_refused(self):
        source = self.fake.prefix / capture.SOURCE_PATHS[0]
        self.fake.before_result = lambda: source.write_bytes(b"CHANGED\n")
        with self.assertRaisesRegex(capture.CaptureError, "input or inspected source changed"):
            self.fake.run()

    def test_binary_mutation_is_refused_with_raw_outputs_retained(self):
        def mutate(role, argv):
            if role == "primary":
                Path(argv[0]).write_bytes(b"changed binary\n")

        self.fake.native_hook = mutate
        with self.assertRaisesRegex(capture.CaptureError, "executable changed"):
            self.fake.run()
        self.assertIn("stdout", self.fake.retained()["calls"][-1])

    def test_dispatcher_cannot_substitute_another_dictionary(self):
        other = self.fake.prefix / "other-dictionary"
        other.write_bytes(b"other")

        def substitute(argv):
            argv[2] = str(other)
            return argv

        self.fake.native_override = substitute
        with self.assertRaisesRegex(capture.CaptureError, "dictionary differs"):
            self.fake.run()
        self.assertEqual(self.fake.transport_calls, [])

    def test_absent_or_malformed_count_is_refused(self):
        for raw in (b"", b"atoms selected: nope\n", b"atoms selected: 0\n", b"atoms selected: 2\nextra\n"):
            with self.subTest(raw=raw):
                distinct = self.root / ("countcase" + str(len(raw)))
                distinct.mkdir()
                fake = FakeCapture(distinct)
                fake.responses["count"] = (0, raw, b"")
                with self.assertRaises(capture.CaptureError):
                    fake.run()

    def test_native_count_disagreement_is_refused(self):
        self.fake.reported_count = 3
        with self.assertRaisesRegex(capture.CaptureError, "denominator"):
            self.fake.run()

    def test_preflight_source_and_input_pins_fail_before_execution(self):
        self.fake.request["input_sha256"] = "0" * 64
        with self.assertRaisesRegex(capture.CaptureError, "input SHA"):
            self.fake.run()
        self.assertFalse(Path(self.fake.request["output_root"]).exists())
        self.assertEqual(self.fake.transport_calls, [])
        self.fake.request["input_sha256"] = digest(self.fake.original.read_bytes())
        self.fake.request["expected_sources"][capture.SOURCE_PATHS[0]] = "0" * 64
        with self.assertRaisesRegex(capture.CaptureError, "source SHA"):
            self.fake.run()

    def test_source_symlink_escape_is_refused(self):
        source = self.fake.prefix / capture.SOURCE_PATHS[0]
        outside = self.root / "outside.py"
        outside.write_bytes(source.read_bytes())
        source.unlink()
        source.symlink_to(outside)
        with self.assertRaisesRegex(capture.CaptureError, "escapes configured prefix"):
            self.fake.run()

    def test_destination_symlink_or_reuse_is_refused(self):
        destination = Path(self.fake.request["output_root"])
        destination.mkdir()
        marker = destination / "preserve"
        marker.write_bytes(b"retained")
        with self.assertRaisesRegex(capture.CaptureError, "must be absent"):
            self.fake.run()
        self.assertEqual(marker.read_bytes(), b"retained")
        alias = self.root / "alias"
        alias.symlink_to(destination, target_is_directory=True)
        self.fake.request["output_root"] = str(alias / "new")
        with self.assertRaisesRegex(capture.CaptureError, "symlink"):
            self.fake.run()

    def test_multiple_models_or_nonfinite_occupancy_refused_before_native_calls(self):
        self.fake.models = [object(), object()]
        with self.assertRaisesRegex(capture.CaptureError, "exactly one"):
            self.fake.run()
        self.assertEqual(self.fake.transport_calls, [])

    def test_toolchain_stdin_addition_uses_direct_subprocess_and_inherited_group(self):
        output = self.root / "output"
        with patch.object(toolchain.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run:
            toolchain.run_to_file(["owned-executable", "literal;argument"], output, input_text="A\nB")
        args, kwargs = run.call_args
        self.assertEqual(args[0], ["owned-executable", "literal;argument"])
        self.assertEqual(kwargs["input"], "A\nB")
        self.assertNotIn("shell", kwargs)
        self.assertNotIn("start_new_session", kwargs)
        self.assertNotIn("preexec_fn", kwargs)

    def test_transport_routes_raw_files_without_legacy_shell_or_detachment(self):
        stdout, stderr = self.root / "stdout", self.root / "stderr"
        with patch.object(toolchain, "run_to_file", return_value=SimpleNamespace(returncode=0)) as run:
            capture._transport(
                ["owned-probe", "-"], stdout, stderr,
                input_text="EXACT\n", timeout=200, env={"ONLY": "owned"},
            )
        args, kwargs = run.call_args
        self.assertEqual(args, (["owned-probe", "-"], stdout))
        self.assertEqual(kwargs["input_text"], "EXACT\n")
        self.assertEqual(kwargs["timeout"], 200)
        self.assertEqual(kwargs["env"], {"ONLY": "owned"})
        self.assertNotIn("shell", kwargs)
        self.assertNotIn("start_new_session", kwargs)

    def test_wrapper_and_transport_parse_as_python39(self):
        for module in (capture, toolchain):
            source = Path(module.__file__).read_text(encoding="utf-8")
            ast.parse(source, filename=module.__file__, feature_version=(3, 9))


class SourceBoundTrimCompletionTests(unittest.TestCase):
    def test_cli_default_avoids_optional_modified_hierarchy(self):
        import onesar_t05_phenix_capture as capture

        with tempfile.TemporaryDirectory() as directory:
            fixture = FakeCapture(Path(directory).resolve())
            fixture.reject_modified_hierarchy = True
            result = fixture.run()
            self.assertTrue(result["complete"])
            self.assertIs(capture.CLI_OPTIONS["save_modified_hierarchy"], False)
            self.assertEqual(
                [call["role"] for call in result["calls"]],
                ["trim", "build", "primary", "printable", "count"],
            )
            self.assertTrue(all(call["complete"] for call in result["calls"]))
            prepared = (Path(fixture.request["output_root"]) / "prepared.pdb").read_bytes()
            self.assertEqual(
                prepared, "\n".join(fixture.prepared.decode("ascii").splitlines()).encode("ascii")
            )

    @staticmethod
    def owned_fixture(directory):
        from test_onesar_t05_native_population import atom_line

        fixture = FakeCapture(Path(directory).resolve())
        original = (
            atom_line(1, "A", 1, (0.0, 0.0, 0.0)) + "\n"
            + atom_line(2, "B", 1, (3.0, 0.0, 0.0)) + "\n"
        ).encode("ascii")
        fixture.original.write_bytes(original)
        fixture.request["input_sha256"] = hashlib.sha256(original).hexdigest()
        fixture.original_hierarchy_pdb = original.decode("ascii")
        return fixture, original

    @staticmethod
    def owned_policy(fixture, original):
        import onesar_t05_phenix_capture as capture

        reduce_raw = Path(fixture.native_paths["reduce"]).read_bytes()
        return {
            "TRIM_COMPLETION_START_SHA256": hashlib.sha256(original).hexdigest(),
            "TRIM_COMPLETION_REDUCE_SHA256": hashlib.sha256(reduce_raw).hexdigest(),
            "TRIM_COMPLETION_REDUCE_BYTES": len(reduce_raw),
            "TRIM_COMPLETION_MAIN_SHA256": fixture.sources[
                capture.SITE_PACKAGES + "reduce/reduce_src/main.cpp"
            ],
            "TRIM_COMPLETION_DISPATCHER_SHA256": fixture.sources[
                capture.SITE_PACKAGES + "reduce/command_line/reduce.py"
            ],
        }

    @staticmethod
    def arguments(fixture, original):
        import onesar_t05_phenix_capture as capture

        executable = capture._file_identity(Path(fixture.native_paths["reduce"]))
        dictionary = capture._file_identity(Path(fixture.native_paths["dictionary"]))
        return {
            "role": "trim", "native_return_code": 255,
            "argv": [executable["path"], "-DB", dictionary["path"], "-ALLALT",
                     "-quiet", "-trim", "-"],
            "stdin": original, "stdout": capture.TRIM_COMPLETION_REPORT + original,
            "stderr": b"", "original_pdb": original,
            "executable": executable, "dictionary": dictionary,
            "sources": {relative: capture._file_identity(fixture.prefix / relative)
                        for relative in capture.SOURCE_PATHS},
        }

    def test_zero_hydrogen_trim_native_status_is_retained_separately(self):
        """The prospective adapter completion never rewrites native status255."""
        from unittest import mock
        import onesar_t05_phenix_capture as capture

        with tempfile.TemporaryDirectory() as directory:
            fixture, original = self.owned_fixture(directory)
            fixture.responses["trim"] = (
                255,
                b"USER  MOD reduce.4.16.250520 removed 0 hydrogens (0 hets)\n"
                + original,
                b"",
            )
            with mock.patch.multiple(capture, **self.owned_policy(fixture, original)):
                result = fixture.run()
            self.assertTrue(result["complete"])
            self.assertEqual(result["calls"][0]["return_code"], 255)
            self.assertEqual(result["calls"][0]["caller_return_code"], 0)
            interpretation = result["calls"][0]["completion_interpretation"]
            self.assertEqual(interpretation["complete_atom_count"], 2)
            self.assertIsNone(interpretation["observed_dispatcher_exit_status"])
            self.assertIn(
                capture.SITE_PACKAGES + "reduce/reduce_src/main.cpp",
                result["sources_before"],
            )

    def test_source_bound_trim_predicate_rejects_unsupported_nonzero_facets(self):
        import copy
        from unittest import mock
        import onesar_t05_phenix_capture as capture

        with tempfile.TemporaryDirectory() as directory:
            fixture, original = self.owned_fixture(directory)
            arguments = self.arguments(fixture, original)
            with mock.patch.multiple(capture, **self.owned_policy(fixture, original)):
                self.assertEqual(
                    capture.interpret_trim_completion(**arguments)["caller_return_code"], 0
                )
                mutations = [
                    ("status1", {"native_return_code": 1}),
                    ("build", {"role": "build"}),
                    ("stderr", {"stderr": b"reduce warning\n"}),
                    ("report", {"stdout": arguments["stdout"] + b"\n"}),
                    ("truncated", {"stdout": arguments["stdout"][:-1]}),
                    ("original", {"original_pdb": original + b"REMARK changed\n"}),
                    ("argv", {"argv": arguments["argv"][:-2] + ["-build", "-"]}),
                ]
                for field, value in (("sha256", "0" * 64), ("size_bytes", 1)):
                    executable = dict(arguments["executable"], **{field: value})
                    mutations.append(("executable_" + field, {"executable": executable}))
                for relative in (
                    capture.SITE_PACKAGES + "reduce/reduce_src/main.cpp",
                    capture.SITE_PACKAGES + "reduce/command_line/reduce.py",
                ):
                    sources = copy.deepcopy(arguments["sources"])
                    sources[relative]["sha256"] = "0" * 64
                    mutations.append((relative, {"sources": sources}))
                for label, changes in mutations:
                    with self.subTest(label=label), self.assertRaises(capture.CaptureError):
                        capture.interpret_trim_completion(**dict(arguments, **changes))
                self.assertIsNone(capture.interpret_trim_completion(
                    **dict(arguments, native_return_code=0)
                ))

    def test_trim_completeness_uses_typed_inventory_and_refuses_hydrogens(self):
        from unittest import mock
        import onesar_t05_phenix_capture as capture

        with tempfile.TemporaryDirectory() as directory:
            fixture, original = self.owned_fixture(directory)
            arguments = self.arguments(fixture, original)
            with mock.patch.multiple(capture, **self.owned_policy(fixture, original)):
                formatted = b"REMARK serialized hierarchy\n" + original.replace(
                    b"ATOM      1", b"ATOM     91"
                )
                allowed = dict(arguments, stdin=formatted,
                               stdout=capture.TRIM_COMPLETION_REPORT + formatted)
                self.assertEqual(capture.interpret_trim_completion(**allowed)[
                    "complete_atom_count"], 2)
                lines = original.splitlines(keepends=True)
                variants = [b"", lines[0], lines[0] + lines[0],
                            original.replace(b"   3.000", b"   4.000", 1)]
                for index, changed in enumerate(variants):
                    with self.subTest(index=index), self.assertRaises(capture.CaptureError):
                        capture.interpret_trim_completion(**dict(
                            arguments, stdin=changed,
                            stdout=capture.TRIM_COMPLETION_REPORT + changed,
                        ))
            hydrogen = b"\n".join(
                line[:76] + b" H" + line[78:] for line in original.splitlines()
            ) + b"\n"
            with mock.patch.multiple(capture, **self.owned_policy(fixture, hydrogen)):
                with self.assertRaises(capture.CaptureError):
                    capture.interpret_trim_completion(**dict(
                        arguments, original_pdb=hydrogen, stdin=hydrogen,
                        stdout=capture.TRIM_COMPLETION_REPORT + hydrogen,
                    ))

    def test_retained_attempt02_bytes_satisfy_only_the_prospective_pure_rule(self):
        """A supplied future source pin does not amend the failed old capture."""
        import copy
        import onesar_t05_phenix_capture as capture

        root = Path(__file__).resolve().parents[1] / (
            "data/coscientists/openscientist/"
            "retained_1sar_t05_population_2026_12_06_attempt02"
        )
        capture_path = root / "phenix-stock" / "capture.json"
        manifest_path = root / "manifest.json"
        capture_before = capture_path.read_bytes()
        manifest_before = manifest_path.read_bytes()
        retained = json.loads(capture_before)
        trim = retained["calls"][0]
        sources = copy.deepcopy(retained["sources_before"])
        main_path = capture.SITE_PACKAGES + "reduce/reduce_src/main.cpp"
        self.assertNotIn(main_path, sources)
        sources[main_path] = {
            "sha256": capture.TRIM_COMPLETION_MAIN_SHA256,
            "scope": "prospective_test_pin_not_an_attempt02_source_observation",
        }
        call_root = root / "phenix-stock" / "01-trim"
        result = capture.interpret_trim_completion(
            role="trim", argv=trim["argv"], native_return_code=trim["return_code"],
            stdin=(call_root / "stdin").read_bytes(),
            stdout=(call_root / "stdout").read_bytes(),
            stderr=(call_root / "stderr").read_bytes(),
            original_pdb=(root / "original.pdb").read_bytes(),
            executable=trim["executable"], dictionary=trim["dictionary"], sources=sources,
        )
        self.assertEqual(result["complete_atom_count"], 1498)
        self.assertEqual(result["native_return_code"], 255)
        self.assertEqual(result["caller_return_code"], 0)
        self.assertFalse(retained["complete"])
        self.assertFalse(json.loads(manifest_before)["complete"])
        self.assertEqual(capture_path.read_bytes(), capture_before)
        self.assertEqual(manifest_path.read_bytes(), manifest_before)


if __name__ == "__main__":
    unittest.main()
