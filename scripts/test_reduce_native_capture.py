"""Hermetic native-child transport controls. All inputs and children are owned."""
from __future__ import annotations

from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import shlex
import signal
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import reduce_native_capture as native


FIXTURES = Path(__file__).resolve().parents[1] / ".temp"
INPUT = b"ATOM  owned fixture\r\nEND"
BUILT = b"ATOM  owned shared H\n"

# Like test_toolchain.py, create an executable Python test double in an owned
# directory. Only the native file-format check recognizes these exact fixture
# bytes. File pins, argv, Popen, file descriptors, waits and signals stay real.
CHILD = r'''
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import time

argv = sys.argv
payload = sys.stdin.buffer.read()
if "-version" in argv:
    sys.stdout.buffer.write(spec["version_stdout"])
    sys.stderr.buffer.write(spec["version_stderr"])
    sys.exit(spec["status"])
nonce = os.environ.get("PROTSTRUCT_REDUCE_NONCE")
seen = {"argv": argv, "pid": os.getpid(), "pgid": os.getpgrp(), "sid": os.getsid(0),
        "cwd": os.getcwd(), "initial_files": sorted(os.listdir()), "nonce": nonce,
        "stdin_sha256": hashlib.sha256(payload).hexdigest()}
if argv[-1] != "-":
    seen["operand_sha256"] = hashlib.sha256(Path(argv[-1]).read_bytes()).hexdigest()
if nonce and spec.get("trace", True):
    db = Path(argv[argv.index("-DB") + 1])
    info = db.stat()
    operand = Path(argv[-1]).read_bytes()
    witness = {"nonce": nonce, "pid": os.getpid(), "returncode": spec["status"],
               "input_sha256": hashlib.sha256(operand).hexdigest(), "input_bytes": len(operand),
               "stdout_sha256": hashlib.sha256(spec["output"]).hexdigest(), "stdout_bytes": len(spec["output"]),
               "dictionary": {"path_hex": os.fsencode(db).hex(), "sha256": hashlib.sha256(db.read_bytes()).hexdigest(),
                              "device": info.st_dev, "inode": info.st_ino, "bytes": info.st_size}}
    witness.update(spec.get("witness_changes", {}))
    with open("reduce-events.tsv", "xb") as trace:
        if "events" in spec:
            for i, event in enumerate(spec["events"], 1):
                fields = event.format_map(witness).replace(" ", "\t")
                trace.write(f"{nonce}\t{i}\t{fields}\n".encode())
        else:
            trace.write(json.dumps(witness).encode())
if spec.get("descendant"):
    reader, writer = os.pipe()
    child = os.fork()
    if child == 0:
        os.close(reader)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        os.write(writer, b"1")
        os.close(writer)
        time.sleep(15)
        os._exit(0)
    os.close(writer)
    assert os.read(reader, 1) == b"1"
    os.close(reader)
    seen["descendant"] = child
# The launcher scans stderr for diagnostics, including words that can occur in paths.
if spec.get("report_metadata", True):
    sys.stderr.buffer.write(json.dumps(seen).encode().hex().encode("ascii") + b"\n")
sys.stderr.buffer.write(spec.get("stderr", b""))
sys.stderr.buffer.flush()
if "-trim" in argv:
    output = spec.get("trim", payload)
elif "-dumpatominfo" in argv:
    output = b"atoms selected: 1\n"
elif "-once" in argv:
    output = spec.get("primary", b"owned primary contact\n") if "-NOVDWOUT" in argv else b"owned printable contact\n"
else:
    output = spec["output"]
sys.stdout.buffer.write(output)
sys.stdout.buffer.flush()
if spec.get("replace_stream"):
    path = Path.cwd().parent / spec["replace_stream"]
    path.rename(path.with_suffix(".original"))
    path.write_bytes(b"ATOM  foreign stream\n")
if spec.get("hang"):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    time.sleep(15)
if spec.get("signal"):
    os.kill(os.getpid(), signal.SIGTERM)
sys.exit(spec.get("trim_status", 0) if "-trim" in argv else spec["status"])
'''


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def read_child_metadata(path):
    with path.open("rb") as stream:
        return json.loads(bytes.fromhex(stream.readline().decode("ascii")))


class Fixture:
    def __init__(self, root):
        self.root = root
        self.images = set()
        self.dictionary = self.file("dictionary ; $(literal)", b"owned dictionary\n")
        self.input = self.file("input ; $(literal)", INPUT)
        self.reduce = self.program("Reduce")
        self.probe = self.program("Probe")

    def file(self, name, data):
        path = self.root / name
        path.write_bytes(data)
        return native.FilePin(path, digest(data))

    def program(self, name, **changes):
        spec = {"status": 0, "output": BUILT, **changes}
        # env -S also preserves an interpreter path containing whitespace.
        interpreter = shlex.quote(str(Path(sys.executable).resolve()))
        data = (f"#!/usr/bin/env -S {interpreter} -IB\nspec = " + repr(spec) + "\n" + CHILD).encode()
        pin = self.file(name + " ; $(touch NEVER)", data)
        pin.path.chmod(0o700)
        self.images.add(data)
        return pin

    def plan(self, route="standalone", **changes):
        return replace(native.Request(self.root / "attempt", route, reduce=self.reduce,
                                      dictionary=self.dictionary, input=self.input,
                                      timeout=4, terminate_grace=0.15), **changes)

    def fixtures_as_images(self):
        return patch.object(native, "_native_image", side_effect=self.images.__contains__)


def canary():
    FIXTURES.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="native-reduce-canary-reduce-error-", dir=FIXTURES))
    fixture = Fixture(root)
    plan = fixture.plan()
    with fixture.fixtures_as_images(), native.capture(plan, expected_request_sha256=plan.sha256()) as session:
        assert session.standalone_build() == BUILT
    print(root / "attempt")


TRIM = "-quiet -trim -"
BUILD = "-oh -his -flip -keep -allalt -limit120 -pen9999 -"


def probe_command(plan, role):
    prefix = [str(plan.probe.path), "-u", "-q", "-mc", "-het", "-once"]
    source, target = f"ogt{plan.occupancy} not water", f"ogt{plan.occupancy}"
    if role == "count":
        return shlex.join([str(plan.probe.path), "-q", "-mc", "-het", "-dumpatominfo", source, "-"])
    if role == "primary":
        prefix.append("-NOVDWOUT")
    return shlex.join([*prefix, source, target, "-"])


class CaptureTests(unittest.TestCase):
    def setUp(self):
        FIXTURES.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="native fixture ", dir=FIXTURES)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.f = Fixture(self.root)
        images = self.f.fixtures_as_images()
        images.start()
        self.addCleanup(images.stop)

    def open(self, plan):
        return native.capture(plan, expected_request_sha256=plan.sha256())

    def receipt(self, plan, call):
        return read_json(plan.destination / call / "result.json")

    def test_phenix_seams_preserve_order_argv_bytes_and_separate_streams(self):
        plan = self.f.plan("phenix", probe=self.f.probe, occupancy=7, destination=self.root / "reduce-error")
        with self.open(plan) as session:
            trimmed = session.run_reduce_with_timeout(INPUT.decode(), parameters=TRIM)
            built = session.run_reduce_with_timeout(trimmed.stdout_lines, parameters=BUILD)
            for role in ("primary", "printable", "count"):
                session.fully_buffered(probe_command(plan, role), stdin_lines=built.stdout_lines)
        summary = read_json(plan.destination / "result.json")
        self.assertTrue(summary["complete"])
        self.assertEqual(summary["expected_artifacts_sha256"], summary["artifacts_sha256"])
        self.assertEqual(summary["missing_artifacts"], [])
        self.assertEqual(summary["artifact_inspection_errors"], {})
        retained = {str(path.relative_to(plan.destination)) for path in plan.destination.rglob("*")
                    if path.is_file() and path != plan.destination / "result.json"}
        self.assertEqual(set(summary["artifacts_sha256"]), retained)
        for relative, pin in summary["artifacts_sha256"].items():
            self.assertEqual(digest((plan.destination / relative).read_bytes()), pin)
        calls = read_json(plan.destination / "request.json")["calls"]
        self.assertEqual([call["role"] for call in calls], ["trim", "build", "primary", "printable", "count"])
        self.assertEqual(calls[0]["argv"], [str(plan.reduce.path), "-DB", str(plan.dictionary.path),
                                            "-ALLALT", "-quiet", "-trim", "-"])
        self.assertEqual(calls[1]["argv"], calls[0]["argv"][:4] + BUILD.split())
        for i, (call, payload) in enumerate(zip(calls, (INPUT, b"ATOM  owned fixture\nEND\n",
                                                        BUILT, BUILT, BUILT), strict=True), 1):
            directory = plan.destination / f"{i:02d}-{call['role']}"
            seen = read_child_metadata(directory / "stderr.bin")
            receipt = read_json(directory / "result.json")
            self.assertTrue(receipt["complete"])
            self.assertEqual(seen["argv"], call["argv"])
            self.assertEqual(seen["cwd"], str(directory / "work"))
            self.assertEqual(receipt["effective_argv"], call["argv"])
            self.assertEqual(seen["stdin_sha256"], digest(payload))
            self.assertEqual((directory / "stdin.bin").read_bytes(), payload)
            wait = receipt["wait"]
            self.assertEqual((seen["pid"], seen["pgid"], seen["sid"]), (wait["pid"],) * 3)
            self.assertEqual(seen["initial_files"], [])
            self.assertEqual(wait["cleanup"]["signal_attempts"], [])
            self.assertTrue(wait["cleanup"]["group_absent_verified"])
            self.assertEqual(wait["returncode"], 0)
        self.assertEqual((plan.destination / "03-primary/stdout.bin").read_bytes(), b"owned primary contact\n")
        self.assertEqual((plan.destination / "04-printable/stdout.bin").read_bytes(), b"owned printable contact\n")
        self.assertFalse(list(self.root.rglob("NEVER")))

    def test_masked_native_failure_with_coordinates_permanently_blocks_scoring(self):
        plan = self.f.plan("phenix", reduce=self.f.program("bad build", status=2), probe=self.f.probe)
        statuses = []

        def mask(executable, dictionary, parms, call):
            statuses.append(call([executable, "-DB", dictionary, "-ALLALT", *parms]))
            return 0

        with patch.object(native, "_dispatch_reduce", mask), self.assertRaisesRegex(native.Refusal, "capture refused"):
            with self.open(plan) as session:
                trim = session.run_reduce_with_timeout(INPUT.decode(), parameters=TRIM)
                with self.assertRaisesRegex(native.Refusal, "native build returned 2"):
                    session.run_reduce_with_timeout(trim.stdout_lines, parameters=BUILD)
                with self.assertRaisesRegex(native.Refusal, "already refused"):
                    session.fully_buffered(probe_command(plan, "primary"), stdin_lines=BUILT.decode())
        self.assertEqual(statuses, [0, 2])
        receipt = self.receipt(plan, "02-build")
        self.assertEqual(receipt["wait"]["returncode"], 2)
        self.assertIsNone(receipt["observed_dispatcher_exit_status"])
        self.assertFalse(receipt["complete"])
        self.assertEqual((plan.destination / "02-build/stdout.bin").read_bytes(), BUILT)
        self.assertFalse((plan.destination / "03-primary").exists())

    def test_phenix_flip_flag_and_nonzero_trim_boundary(self):
        plan = self.f.plan("phenix", do_flips=True)
        with self.open(plan) as session:
            trim = session.run_reduce_with_timeout(INPUT.decode(), parameters=TRIM)
            session.run_reduce_with_timeout(trim.stdout_lines, parameters=BUILD.replace(" -pen9999", ""))
        self.assertNotIn("-pen9999", self.receipt(plan, "02-build")["effective_argv"])
        refused = replace(plan, reduce=self.f.program("trim status", trim_status=255), destination=self.root / "trim-255")
        with self.assertRaisesRegex(native.Refusal, "native trim returned 255"), self.open(refused) as session:
            session.run_reduce_with_timeout(INPUT.decode(), parameters=TRIM)
        self.assertFalse((refused.destination / "02-build").exists())

    def test_phenix_trim_requires_a_string_with_ordered_arguments(self):
        for label, parameters, message in (
            ("list", TRIM.split(), "expected a vendor argument string"),
            ("reordered", "-trim -quiet -", "caller Reduce arguments differ from request"),
        ):
            plan = self.f.plan("phenix", destination=self.root / label)
            with self.subTest(label=label), self.assertRaisesRegex(native.Refusal, message), self.open(plan) as session:
                session.run_reduce_with_timeout(INPUT.decode(), parameters=parameters)
            directory = plan.destination / "01-trim"
            self.assertEqual(read_json(directory / "request.json")["caller_command"], parameters)
            self.assertEqual((directory / "stdin.bin").read_bytes(), INPUT)
            receipt = self.receipt(plan, "01-trim")
            self.assertEqual(receipt["refusal"], f"Refusal: {message}")
            self.assertNotIn("pid", receipt["wait"])

    def test_dispatcher_cannot_omit_duplicate_reorder_or_add_arguments(self):
        for fault in ("omit-call", "twice", "omit-db", "changed", "reordered"):
            plan = self.f.plan("phenix", destination=self.root / fault)

            def dispatch(executable, dictionary, parms, call):
                argv = [executable, "-DB", dictionary, "-ALLALT", *parms]
                if fault == "omit-call":
                    return
                if fault == "omit-db":
                    del argv[1:3]
                if fault == "changed":
                    argv.append("-ALLALT")
                if fault == "reordered":
                    argv[1:4] = ["-ALLALT", "-DB", dictionary]
                call(argv)
                if fault == "twice":
                    call(argv)

            with self.subTest(fault=fault), patch.object(native, "_dispatch_reduce", dispatch), \
                    self.assertRaises(native.Refusal), self.open(plan) as session:
                session.run_reduce_with_timeout(INPUT.decode(), parameters=TRIM)
            receipt = self.receipt(plan, "01-trim")
            self.assertFalse(receipt["complete"])
            self.assertEqual(receipt["wait"]["returncode"], 0 if fault == "twice" else None)

    def test_exact_build_stdout_required_on_each_probe_call(self):
        for bad in ("primary", "printable", "count"):
            plan = self.f.plan(probe=self.f.probe, destination=self.root / bad)
            with self.subTest(role=bad), self.assertRaisesRegex(native.Refusal, "shared-H"), self.open(plan) as session:
                h = session.standalone_build().decode()
                for role in ("primary", "printable", "count"):
                    session.fully_buffered(probe_command(plan, role), stdin_lines=h.rstrip("\n") if bad == role else h)
            refused = next(plan.destination.glob(f"*-{bad}"))
            self.assertNotIn("pid", read_json(refused / "result.json")["wait"])
            self.assertFalse((refused / "stdout.bin").exists())

    def test_shared_h_probe_only_reuses_one_completed_preparation(self):
        with self.open(self.f.plan()) as preparation:
            raw = preparation.standalone_build()
            with self.assertRaisesRegex(native.Refusal, "completed stock preparation"):
                preparation.shared_h_source()
        h, receipt = preparation.shared_h_source()
        for i in range(2):
            plan = native.Request(self.root / f"counter-{i}", "shared-h", probe=self.f.program(f"counter {i}"),
                                  input=h, preparation_receipt=receipt)
            with native.capture(plan, expected_request_sha256=plan.sha256(), preparation=preparation) as session:
                for role in ("primary", "printable", "count"):
                    session.fully_buffered(probe_command(plan, role), stdin_lines=raw.decode())
            calls = read_json(plan.destination / "request.json")["calls"]
            self.assertEqual([call["role"] for call in calls], ["primary", "printable", "count"])
            for directory in plan.destination.glob("??-*"):
                self.assertEqual((directory / "stdin.bin").read_bytes(), raw)
        # An identical file copied from another preparation cannot inherit this receipt.
        other = replace(plan, input=self.f.file("other preparation", raw), destination=self.root / "crossed")
        with self.assertRaisesRegex(native.Refusal, "source differs"), \
                native.capture(other, expected_request_sha256=other.sha256(), preparation=preparation):
            self.fail()

    def test_shared_h_from_a_failed_preparation_cannot_reach_probe(self):
        plan = self.f.plan(reduce=self.f.program("stopped", status=1))
        with self.assertRaisesRegex(native.Refusal, "native build returned 1"):
            with self.open(plan) as preparation:
                preparation.standalone_build()
        h = native.FilePin(plan.destination / "01-build/stdout.bin", digest(BUILT))
        result = plan.destination / "result.json"
        request = native.Request(self.root / "counter", "shared-h", probe=self.f.probe, input=h,
                                 preparation_receipt=native.FilePin(result, digest(result.read_bytes())))
        with self.assertRaisesRegex(native.Refusal, "completed stock preparation"), \
                native.capture(request, expected_request_sha256=request.sha256(), preparation=preparation):
            self.fail()
        self.assertFalse((request.destination / "01-primary").exists())

    def test_role_swaps_missing_calls_and_atomic_fresh_destination(self):
        plan = self.f.plan(probe=self.f.probe)
        with self.assertRaisesRegex(native.Refusal, "unexpected Probe arguments"), self.open(plan) as session:
            session.standalone_build()
            session.fully_buffered(probe_command(plan, "printable"), stdin_lines=BUILT.decode())
        previous = (plan.destination / "result.json").read_bytes()
        with self.assertRaises(FileExistsError), self.open(plan):
            self.fail("reused evidence root")
        self.assertEqual((plan.destination / "result.json").read_bytes(), previous)
        plan = replace(plan, destination=self.root / "short-route")
        with self.assertRaisesRegex(native.Refusal, "missing requested"), self.open(plan) as session:
            session.standalone_build()
        with self.assertRaisesRegex(native.Refusal, "closed"):
            session.fully_buffered(probe_command(plan, "primary"), stdin_lines=BUILT.decode())

    def test_role_rejects_options_and_shell_punctuation_before_any_child(self):
        for i, (params, payload, kwargs) in enumerate((
            (TRIM + " ; touch NEVER", INPUT.decode(), {}),
            (TRIM, INPUT.decode() + " ", {}),
            (TRIM, INPUT.decode(), {"join_stdout_stderr": True}),
            (TRIM, INPUT.decode(), {"shell": "yes"}),
        )):
            plan = self.f.plan("phenix", destination=self.root / str(i))
            with self.subTest(i=i), self.assertRaises(native.Refusal), self.open(plan) as session:
                session.run_reduce_with_timeout(payload, parameters=params, **kwargs)
            self.assertFalse((plan.destination / "01-trim/stdout.bin").exists())
        self.assertFalse(list(self.root.rglob("NEVER")))

    def test_bound_identity_anchors_and_script_wrapper_refusal(self):
        plan = self.f.plan()
        for change in ({"do_flips": True, "route": "phenix"}, {"timeout": 27},
                       {"input": self.f.file("foreign", INPUT)}, {"probe": self.f.probe}):
            with self.subTest(change=change), self.assertRaisesRegex(native.Refusal, "parent request pin"), \
                    native.capture(replace(plan, **change), expected_request_sha256=plan.sha256()):
                self.fail()
        for name in ("reduce", "dictionary", "input"):
            pin = replace(getattr(plan, name), sha256="a" * 64)
            attempt = replace(plan, destination=self.root / f"wrong-{name}", **{name: pin})
            with self.subTest(name=name), self.assertRaisesRegex(native.Refusal, "identity mismatch"), self.open(attempt):
                self.fail()
            self.assertFalse(read_json(attempt.destination / "result.json")["complete"])
        wrapper = self.f.file("dispatcher", b"#!/bin/sh\nexit 0\n")
        wrapper.path.chmod(0o700)
        with patch.object(native, "_native_image", ORIGINAL_IMAGE_CHECK), \
                self.assertRaisesRegex(native.Refusal, "native image"), self.open(replace(plan, reduce=wrapper)):
            self.fail()

    def test_native_image_gate_with_an_owned_copy_of_true(self):
        # Exercise the unmodified image check and execution path on Linux and macOS.
        import shutil

        program = self.f.file("inert native image", Path(shutil.which("true", path=os.defpath)).read_bytes())
        program.path.chmod(0o700)
        plan = self.f.plan(reduce=program)
        with patch.object(native, "_native_image", ORIGINAL_IMAGE_CHECK), \
                self.assertRaisesRegex(native.Refusal, "coordinate output unavailable"), self.open(plan) as session:
            session.standalone_build()
        self.assertEqual(self.receipt(plan, "01-build")["wait"]["returncode"], 0)

    def test_scoring_rechecks_preparation_and_prior_stream_evidence(self):
        for i, target in enumerate(("01-build/stdout.bin", "01-build/result.json", "02-primary/stderr.bin",
                                    "02-primary/stdout.bin", "request.json", "dictionary")):
            plan = self.f.plan(probe=self.f.probe, destination=self.root / f"tamper-{i}")
            path = self.f.dictionary.path if target == "dictionary" else plan.destination / target
            with self.subTest(target=target), self.assertRaises(native.Refusal) as failure, self.open(plan) as session:
                session.standalone_build()
                session.fully_buffered(probe_command(plan, "primary"), stdin_lines=BUILT.decode())
                original = digest(path.read_bytes())
                path.write_bytes(b"swapped bytes")
                session.fully_buffered(probe_command(plan, "printable"), stdin_lines=BUILT.decode())
            self.assertFalse((plan.destination / "03-printable/stdout.bin").exists())
            summary = read_json(plan.destination / "result.json")
            self.assertEqual(summary["refusal"], f"Refusal: {failure.exception}")
            if target != "dictionary":
                self.assertEqual(summary["expected_artifacts_sha256"][target], original)
                self.assertEqual(summary["artifacts_sha256"][target], digest(b"swapped bytes"))

    def test_stream_replaced_before_first_hash_is_refused(self):
        plan = self.f.plan(reduce=self.f.program("swap", replace_stream="stdout.bin"))
        with self.assertRaisesRegex(native.Refusal, "native descriptor"), self.open(plan) as session:
            session.standalone_build()
        directory = plan.destination / "01-build"
        self.assertEqual((directory / "stdout.original").read_bytes(), BUILT)
        self.assertEqual((directory / "stdout.bin").read_bytes(), b"ATOM  foreign stream\n")
        receipt = read_json(directory / "result.json")
        observed = receipt["wait"]["stream_files"]["stdout.bin"]
        self.assertEqual(observed["inode"], (directory / "stdout.original").stat().st_ino)
        self.assertEqual((directory / observed["recovered_stream"]).read_bytes(), BUILT)
        summary = read_json(plan.destination / "result.json")
        self.assertEqual(summary["artifacts_sha256"]["01-build/descriptor-stdout.bin"], digest(BUILT))
        self.assertEqual(summary["expected_artifacts_sha256"]["01-build/stdout.bin"], digest(BUILT))
        self.assertEqual(summary["artifacts_sha256"]["01-build/stdout.bin"], digest(b"ATOM  foreign stream\n"))
        self.assertIn("native descriptor", summary["refusal"])

    def test_final_inventory_refuses_replacement_after_last_verification(self):
        plan = self.f.plan()
        relative = "01-build/stdout.bin"
        replacement = b"replacement after verification"
        with self.assertRaisesRegex(native.Refusal, "final artifact inventory"), self.open(plan) as session:
            session.standalone_build()
            verify = session._verify

            def verify_then_replace():
                verify()
                (plan.destination / relative).write_bytes(replacement)

            session._verify = verify_then_replace
        summary = read_json(plan.destination / "result.json")
        self.assertFalse(summary["complete"])
        self.assertEqual(summary["expected_artifacts_sha256"][relative], digest(BUILT))
        self.assertEqual(summary["artifacts_sha256"][relative], digest(replacement))
        with self.assertRaisesRegex(native.Refusal, "completed stock preparation"):
            session.shared_h_source()

    def test_inventory_inspection_errors_preserve_the_native_refusal(self):
        plan = self.f.plan(reduce=self.f.program("failed build", status=1))
        stdout, stderr = "01-build/stdout.bin", "01-build/stderr.bin"
        out, err = plan.destination / stdout, plan.destination / stderr
        with self.assertRaisesRegex(native.Refusal, "native build returned 1") as failure, self.open(plan) as session:
            try:
                session.standalone_build()
            finally:
                out.unlink()
                out.symlink_to(self.f.input.path)
                err.unlink()
                os.mkfifo(err)
        summary = read_json(plan.destination / "result.json")
        self.assertFalse(summary["complete"])
        self.assertEqual(summary["refusal"], f"Refusal: {failure.exception}")
        errors = summary["artifact_inspection_errors"]
        self.assertIn("symlink", errors[stdout])
        self.assertIn("regular file required", errors[stderr])
        self.assertEqual(summary["missing_artifacts"], [])
        self.assertEqual(set(summary["expected_artifacts_sha256"]) - set(summary["artifacts_sha256"]), {stdout, stderr})
        self.assertEqual(summary["artifacts_sha256"]["input.bin"], digest(INPUT))

    def test_registered_helpers_keep_their_existing_transports(self):
        import bench_dictionary_loaded_reduce as registered
        import onesar_t05_phenix_capture as configured

        original = (registered.standalone_reduce.build_hydrogens, registered.clash.run_probe_clashscore,
                    registered.toolchain.run_to_file, configured.CaptureTransport.reduce, configured.CaptureTransport.probe)
        plan = self.f.plan()
        with self.open(plan) as session:
            session.standalone_build()
            self.assertEqual(original, (registered.standalone_reduce.build_hydrogens, registered.clash.run_probe_clashscore,
                                        registered.toolchain.run_to_file, configured.CaptureTransport.reduce,
                                        configured.CaptureTransport.probe))

    def test_missing_streams_and_unsupported_bounds_refuse(self):
        for bounds in ({"timeout": None}, {"timeout": 0}, {"timeout": float("nan")},
                       {"terminate_grace": float("inf")}, {"terminate_grace": True}):
            with self.subTest(bounds=bounds), self.assertRaises(native.Refusal):
                self.f.plan(**bounds).record()
        with self.assertRaisesRegex(native.Refusal, "observer requests"), self.open(self.f.plan("observer", probe=self.f.probe)):
            self.fail()
        plan = self.f.plan(probe=self.f.probe)
        relative = "01-build/stderr.bin"
        stream = plan.destination / relative
        with self.assertRaises(FileNotFoundError) as failure, self.open(plan) as session:
            session.standalone_build()
            pin = digest(stream.read_bytes())
            stream.unlink()
            session.fully_buffered(probe_command(plan, "primary"), stdin_lines=BUILT.decode())
        self.assertFalse((plan.destination / "02-primary/stdout.bin").exists())
        summary = read_json(plan.destination / "result.json")
        self.assertFalse(summary["complete"])
        self.assertEqual(summary["refusal"], f"FileNotFoundError: {failure.exception}")
        self.assertNotIn(relative, summary["artifacts_sha256"])
        self.assertEqual(summary["expected_artifacts_sha256"][relative], pin)
        self.assertEqual(summary["missing_artifacts"], [relative])

    def test_standalone_nonzero_retains_undecodable_bytes_without_a_score(self):
        output, errors = b"ATOM  fixture\r\n\x00\xff", b"\xff\x00\r\n"
        plan = self.f.plan(reduce=self.f.program("binary bytes", status=1, output=output, stderr=errors),
                           probe=self.f.probe)
        with self.assertRaisesRegex(native.Refusal, "native build returned 1"), self.open(plan) as session:
            session.standalone_build()
        directory = plan.destination / "01-build"
        self.assertEqual((directory / "stdout.bin").read_bytes(), output)
        self.assertEqual((directory / "stderr.bin").read_bytes().partition(b"\n")[2], errors)
        self.assertFalse((plan.destination / "02-primary").exists())

    def test_zero_status_dictionary_diagnostic_and_nonzero_contact_output_refuse(self):
        diagnostic = b"ERROR CTab\n"
        plan = self.f.plan(reduce=self.f.program("bad db", stderr=diagnostic))
        with self.assertRaisesRegex(native.Refusal, "stderr"), self.open(plan) as session:
            session.standalone_build()
        self.assertEqual((plan.destination / "01-build/stderr.bin").read_bytes().partition(b"\n")[2], diagnostic)
        contacts = b":1->2:bo: A   1 ALA  CA  : A   1 ALA  H   :-0.5:-0.45:0:0:0:0:0:C:H:0:0:0:20:20\n"
        plan = self.f.plan(probe=self.f.program("bad probe", status=1, primary=contacts),
                           destination=self.root / "contacts")
        with self.assertRaisesRegex(native.Refusal, "native primary returned 1"), self.open(plan) as session:
            session.standalone_build()
            session.fully_buffered(probe_command(plan, "primary"), stdin_lines=BUILT.decode())
        self.assertEqual((plan.destination / "02-primary/stdout.bin").read_bytes(), contacts)
        self.assertFalse((plan.destination / "03-printable").exists())

    def test_distinct_version_wait_and_banner(self):
        for name, status, version in (("reduce", 2, native.toolchain.REDUCE_VERSION),
                                      ("probe", 0, native.toolchain.PROBE_VERSION)):
            banner = f"{name}.{version}\n".encode("ascii")
            stdout, stderr = (b"", banner) if name == "reduce" else (banner, b"")
            for label, code, out, err in (
                ("valid", status, stdout, stderr),
                ("wrong-status", 0 if name == "reduce" else 2, stdout, stderr),
                ("wrong-stream", status, stderr, stdout),
                ("split", status, banner[:4], banner[4:]),
                ("duplicate", status, banner, banner),
                ("incorrect", status, stdout.replace(b".", b"-"), stderr.replace(b".", b"-")),
                ("absent", status, b"", b""),
            ):
                with self.subTest(name=name, case=label):
                    tool = self.f.program(name, status=code, version_stdout=out, version_stderr=err)
                    plan = native.Request(self.root / f"{name}-{label}", name + "-version", **{name: tool})
                    if label == "valid":
                        with self.open(plan) as session:
                            self.assertEqual(session.version(), banner)
                    else:
                        with self.assertRaisesRegex(native.Refusal, "version"), self.open(plan) as session:
                            session.version()
                    directory = plan.destination / ("01-" + plan.route)
                    self.assertEqual((directory / "stdout.bin").read_bytes(), out)
                    self.assertEqual((directory / "stderr.bin").read_bytes(), err)
                    receipt = read_json(directory / "result.json")
                    self.assertEqual(receipt["wait"]["returncode"], code)
                    self.assertEqual(receipt["complete"], label == "valid")

    def test_lingering_group_after_zero_or_nonzero_exit(self):
        for code in (0, 1):
            plan = self.f.plan(reduce=self.f.program(f"linger {code}", descendant=True, status=code),
                               destination=self.root / f"linger-{code}")
            with self.subTest(code=code), self.assertRaisesRegex(native.Refusal, "descendants"), self.open(plan) as session:
                session.standalone_build()
            wait = self.receipt(plan, "01-build")["wait"]
            self.assertEqual(wait["leader_returncode_before_cleanup"], code)
            self.assertFalse(wait["timed_out"])
            self.assertEqual(wait["cleanup"]["signal_attempts"], ["SIGTERM", "SIGKILL"])
            self.assertTrue(wait["cleanup"]["group_absent_verified"])
            with self.assertRaises(ProcessLookupError):
                os.killpg(wait["pgid"], 0)

    def test_term_resistant_timeout_with_live_descendant_on_both_boundaries(self):
        for name in ("reduce", "probe"):
            hanging = self.f.program(name + " hang", hang=True, descendant=True)
            route = "phenix" if name == "reduce" else "standalone"
            plan = self.f.plan(route, timeout=0.65, destination=self.root / name, **{name: hanging})
            started = time.monotonic()
            with self.subTest(name=name), self.assertRaisesRegex(native.Refusal, "deadline"), self.open(plan) as session:
                if name == "reduce":
                    session.run_reduce_with_timeout(INPUT.decode(), parameters=TRIM)
                else:
                    session.standalone_build()
                    session.fully_buffered(probe_command(plan, "primary"), stdin_lines=BUILT.decode())
            self.assertLess(time.monotonic() - started, 6)
            directory = plan.destination / ("01-trim" if name == "reduce" else "02-primary")
            self.assertTrue((directory / "stdout.bin").read_bytes())
            self.assertGreater(read_child_metadata(directory / "stderr.bin")["descendant"], 0)
            wait = read_json(directory / "result.json")["wait"]
            self.assertTrue(wait["timed_out"])
            self.assertIsNone(wait["leader_returncode_before_cleanup"])
            self.assertEqual(wait["returncode"], -signal.SIGKILL)
            self.assertEqual(wait["cleanup"]["signal_attempts"], ["SIGTERM", "SIGKILL"])
            self.assertTrue(wait["cleanup"]["group_absent_verified"])
            with self.assertRaises(ProcessLookupError):
                os.killpg(wait["pgid"], 0)

    def test_signal_and_unverified_cleanup_refuse(self):
        plan = self.f.plan(reduce=self.f.program("signalled", signal=True))
        with self.assertRaisesRegex(native.Refusal, "signal"), self.open(plan) as session:
            session.standalone_build()
        self.assertEqual(self.receipt(plan, "01-build")["wait"]["signal"], signal.SIGTERM)
        plan = self.f.plan(destination=self.root / "uncertain")
        with patch.object(native.EntrySandbox, "_terminate_group", return_value={"group_absent_verified": False}), \
                self.assertRaisesRegex(native.Refusal, "absence unverified"), self.open(plan) as session:
            session.standalone_build()
        wait = self.receipt(plan, "01-build")["wait"]
        self.assertEqual(wait["returncode"], 0)
        self.assertFalse(wait["cleanup"]["group_absent_verified"])

    def test_observer_receipts_even_on_bad_trace_or_nonzero(self):
        nonces = set()
        for label, status, trace, decoded in (("ok", 0, True, True), ("nonzero", 1, True, True),
                                             ("bad-trace", 1, True, False), ("missing", 0, False, False)):
            plan = self.f.plan("observer", reduce=self.f.program(label, status=status, trace=trace),
                               destination=self.root / ("obs-" + label))

            def decoder(raw, *, nonce, returncode, dictionary_sha256):
                item = json.loads(raw)
                self.assertEqual((nonce, returncode, dictionary_sha256),
                                 (item["nonce"], status, plan.dictionary.sha256))
                if not decoded:
                    raise ValueError("ambiguous witness")
                return item

            with self.subTest(label=label), patch.object(native, "_decode_trace", decoder):
                if label == "ok":
                    with self.open(plan) as session:
                        self.assertEqual(session.observe()["returncode"], 0)
                else:
                    with self.assertRaises((ValueError, FileNotFoundError)), self.open(plan) as session:
                        session.observe()
            directory = plan.destination / "01-build"
            result, launch = self.receipt(plan, "01-build"), read_json(directory / "request.json")
            nonce = launch["environment"]["PROTSTRUCT_REDUCE_NONCE"]
            self.assertRegex(nonce, r"^[0-9a-f]{64}$")
            self.assertNotIn(nonce, nonces)
            nonces.add(nonce)
            seen = read_child_metadata(directory / "stderr.bin")
            self.assertEqual((seen["initial_files"], seen["nonce"]), ([], nonce))
            self.assertEqual((directory / "work").stat().st_mode & 0o077, 0)
            self.assertEqual(result["wait"]["returncode"], status)
            self.assertEqual(result["complete"], label == "ok")
            self.assertEqual("refusal" in result, label != "ok")
            self.assertEqual("diagnosis" in result, decoded)
            self.assertEqual("launcher_dictionary_stat" in result, decoded)
            if label == "bad-trace":
                self.assertEqual(result["refusal"], "ValueError: ambiguous witness")
            self.assertEqual(result["streams"]["stdout.bin"]["sha256"], digest(BUILT))
            if trace:
                raw = (directory / "work/reduce-events.tsv").read_bytes()
                self.assertEqual(result["trace"]["sha256"], digest(raw))
                self.assertEqual(json.loads(raw)["nonce"], nonce)

    def test_observer_rejects_foreign_pid_input_output_or_dictionary(self):
        for i, change in enumerate(({"pid": 0}, {"input_sha256": "a" * 64}, {"stdout_sha256": "b" * 64},
                                    {"dictionary": {}}, {"returncode": False})):
            plan = self.f.plan("observer", reduce=self.f.program("witness", witness_changes=change),
                               destination=self.root / str(i))
            with self.subTest(change=change), patch.object(native, "_decode_trace", lambda raw, **kw: json.loads(raw)), \
                    self.assertRaisesRegex(native.Refusal, "decoded witness"), self.open(plan) as session:
                session.observe()
            result = self.receipt(plan, "01-build")
            self.assertFalse(result["complete"])
            self.assertIn("trace", result)

    def test_wire_dictionary_comparison_replays_after_same_byte_rebind(self):
        import reduce_native_observer as observer

        events = [
            f"header reduce-native-v1 {observer.REVISION} {observer.observer_map_sha256()} {{pid}}",
            "route 1 explicit {dictionary[path_hex]}", "input {input_bytes} {input_sha256}", "models 1",
            "db_open {dictionary[path_hex]} {dictionary[device]} {dictionary[inode]} {dictionary[bytes]}",
            "db_index {dictionary[bytes]} {dictionary[sha256]} 1 1", "db_parse 484554 1 1",
            "lookup parsed 484554", "plan dictionary 484554 1", "gate 1 1 1 1", "eligible 1 1",
            "inventory 1 0", "group 0 1 01", "begin 0 1 01", "choice 0 01 high 0 0 0 0",
            "local 0 singles 0", "optimizer_return 0 0", "output 1 {stdout_bytes} {stdout_sha256}",
            "normal_return_site 0", "main_after_output 0",
        ]
        program = self.f.program("synthetic wire", events=events)
        db = self.f.dictionary.path
        for case in ("match", "mismatch"):
            plan = self.f.plan("observer", reduce=program, destination=self.root / case)
            child_stat = db.stat()
            if case == "mismatch":
                replacement = self.f.file("same dictionary bytes", db.read_bytes()).path
                launcher_stat = replacement.stat()
                self.assertNotEqual(child_stat.st_ino, launcher_stat.st_ino)

                def decode_then_rebind(raw, **bindings):
                    decoded = observer.decode_trace(raw, **bindings)
                    replacement.replace(db)
                    return decoded

                with patch.object(native, "_decode_trace", decode_then_rebind), \
                        self.assertRaisesRegex(native.Refusal, "decoded witness differs") as failure, \
                        self.open(plan) as session:
                    session.observe()
                refusal = f"Refusal: {failure.exception}"
                self.assertEqual(self.receipt(plan, "01-build")["refusal"], refusal)
                self.assertEqual(read_json(plan.destination / "result.json")["refusal"], refusal)
            else:
                launcher_stat = child_stat
                with self.open(plan) as session:
                    finding = session.observe()
                self.assertEqual(finding["finding"], "native_zero")
                self.assertEqual(finding, self.receipt(plan, "01-build")["diagnosis"])

            later = self.f.file("replacement after capture", db.read_bytes())
            later.path.replace(db)
            self.assertNotEqual(db.stat().st_ino, launcher_stat.st_ino)

            receipt = self.receipt(plan, "01-build")
            launch = read_json(plan.destination / "01-build/request.json")
            pin = read_json(plan.destination / "request.json")["pins"]["dictionary"]
            trace = (plan.destination / receipt["trace"]["path"]).read_bytes()
            self.assertEqual(digest(trace), receipt["trace"]["sha256"])
            witness = observer.decode_trace(trace, nonce=launch["environment"]["PROTSTRUCT_REDUCE_NONCE"],
                                            returncode=receipt["wait"]["returncode"], dictionary_sha256=pin["sha256"])
            self.assertEqual(witness["dictionary"]["inode"], child_stat.st_ino)
            self.assertEqual(witness["dictionary"]["sha256"], later.sha256)
            observed = receipt["launcher_dictionary_stat"]
            self.assertEqual(observed, {"path_hex": os.fsencode(db).hex(), "device": launcher_stat.st_dev,
                                        "inode": launcher_stat.st_ino, "bytes": launcher_stat.st_size})
            self.assertEqual(observed == {k: witness["dictionary"][k] for k in observed}, case == "match")
            self.assertEqual(receipt["complete"], case == "match")
            self.assertEqual("diagnosis" in receipt, case == "match")


ORIGINAL_IMAGE_CHECK = native._native_image


if __name__ == "__main__":
    if sys.argv[1:] == ["--canary"]:
        canary()
    else:
        unittest.main()
