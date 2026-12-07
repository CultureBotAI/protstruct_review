#!/usr/bin/env python3
"""Capture one CLI-equivalent PHENIX clashscore preparation without shell helpers.

This child is launched by the repository's owning process-group supervisor.  It
replaces only the two Python transport boundaries used by the pinned vendor
implementation; direct Reduce and Probe children inherit that supervisor's group.
The installed scientific implementations and their command arguments are not
changed.  Source receipts describe the inspected files, not runtime attestation.
Complete capture is diagnostic evidence only and never authorizes a study run.

The CLI accepts ``--request`` containing schema_version=1, input_path,
input_sha256, phenix_prefix, output_root and expected_sources (prefix-relative
source paths mapped to SHA-256).  The destination must not exist.  A successful
capture retains all five actual calls and the exact prepared PDB bytes; failures
retain every artifact already written and an incomplete capture.json.

This module is import-safe outside PHENIX and remains Python 3.9 compatible.
Vendor imports occur only in the explicitly invoked capture operation.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
from types import SimpleNamespace


SCHEMA_VERSION = 1
SITE_PACKAGES = "lib/python3.9/site-packages/"
SOURCE_PATHS = (
    SITE_PACKAGES + "mmtbx/validation/clashscore.py",
    SITE_PACKAGES + "mmtbx/programs/clashscore.py",
    SITE_PACKAGES + "mmtbx/utils/__init__.py",
    SITE_PACKAGES + "reduce/command_line/reduce.py",
    SITE_PACKAGES + "reduce/reduce_src/main.cpp",
)
PROBE_CLOSURE_NAMES = (
    "abin.c", "atomprops.c", "dots.c", "geom3d.c", "hybrid_36_c.c",
    "probe.c", "readPDBrecs.c", "select.c", "stdconntable.c", "utility.c",
    "autobondrot.c", "parse.c", "abin.h", "atomprops.h", "dots.h",
    "geom3d.h", "hybrid_36_c.h", "probe.h", "readPDBrecs.h", "select.h",
    "stdconntable.h", "utility.h", "autobondrot.h", "parse.h",
    "Makefile", "CMakeLists.txt", "LICENSE.txt", "README.probe.txt",
)
EXPECTED_ROLES = ("trim", "build", "primary", "printable", "count")
CLI_OPTIONS = {
    "fast": False,
    "condensed_probe": False,
    "keep_hydrogens": False,
    "nuclear": False,
    "do_flips": False,
    "time_limit": 120,
    "b_factor_cutoff": None,
    # mmtbx/programs/clashscore.py omits this optional constructor argument;
    # the CLI/default False still exposes manager.h_pdb_string for capture.
    "save_modified_hierarchy": False,
    "force_unique_chain_ids": False,
    "verbose": False,
}
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_ERROR_TEXT = re.compile(
    r"(?:\berror\b|\bfatal\b|cannot open|can't open|unable to open|"
    r"could not open|no such file|not found|unrecognized option|unknown option|"
    r"segmentation fault|dictionary[^\n]*(?:missing|failed|invalid))",
    re.IGNORECASE,
)


class CaptureError(ValueError):
    """The bounded transport or its retained evidence is incomplete."""


def _sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def _absolute_no_symlinks(path):
    candidate = Path(path)
    if not candidate.is_absolute():
        raise CaptureError("paths must be absolute")
    if any(part in (".", "..") for part in candidate.parts):
        raise CaptureError("paths must be canonical")
    for current in (candidate, *candidate.parents):
        if current.is_symlink():
            raise CaptureError("destination path contains a symlink")
    return candidate


def _within_prefix(path, prefix):
    resolved = Path(path).resolve(strict=True)
    try:
        resolved.relative_to(prefix)
    except ValueError as exc:
        raise CaptureError("resolved vendor file escapes configured prefix") from exc
    if not resolved.is_file():
        raise CaptureError("vendor identity is not a regular file")
    return resolved


def _file_identity(path, prefix=None):
    original = Path(path)
    resolved = _within_prefix(original, prefix) if prefix is not None else original.resolve(strict=True)
    if not resolved.is_file():
        raise CaptureError("identity is not a regular file")
    raw = resolved.read_bytes()
    return {
        "path": str(original),
        "resolved_path": str(resolved),
        "sha256": _sha256(raw),
        "size_bytes": len(raw),
    }


def _write_bytes(path, raw):
    with Path(path).open("xb") as stream:
        stream.write(raw)


def _write_json(path, value):
    _write_bytes(path, (json.dumps(value, sort_keys=True, indent=2) + "\n").encode("ascii"))


def stdin_bytes(value):
    """Match easy_run's string versus sequence stdin convention, without loss."""
    if isinstance(value, str):
        text = value
    elif isinstance(value, (list, tuple)) and all(isinstance(line, str) for line in value):
        text = "\n".join(value)
        if text:
            text += "\n"
    else:
        raise CaptureError("unsupported vendor stdin representation")
    try:
        return text.encode("ascii")
    except UnicodeEncodeError as exc:
        raise CaptureError("vendor PDB input must be ASCII") from exc


def _validate_request(request):
    required = {
        "schema_version", "input_path", "input_sha256", "phenix_prefix",
        "output_root", "expected_sources",
    }
    if not isinstance(request, dict) or set(request) != required:
        raise CaptureError("request fields do not match the bounded capture schema")
    if request["schema_version"] != SCHEMA_VERSION:
        raise CaptureError("unsupported request schema")
    prefix = Path(request["phenix_prefix"]).resolve(strict=True)
    if not prefix.is_dir():
        raise CaptureError("configured PHENIX prefix is not a directory")
    identity = _file_identity(request["input_path"])
    if identity["sha256"] != request["input_sha256"]:
        raise CaptureError("original input SHA-256 mismatch")
    expected = request["expected_sources"]
    required_sources = set(SOURCE_PATHS) | {
        SITE_PACKAGES + "probe/" + name for name in PROBE_CLOSURE_NAMES
    }
    if not isinstance(expected, dict) or set(expected) != required_sources:
        raise CaptureError("expected source set must bind the complete supported source closure")
    sources = {}
    for relative, digest in sorted(expected.items()):
        if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
            raise CaptureError("invalid source digest")
        source = _file_identity(prefix / relative, prefix)
        if source["sha256"] != digest:
            raise CaptureError("installed source SHA-256 mismatch: " + relative)
        sources[relative] = source
    output = _absolute_no_symlinks(request["output_root"])
    if output.exists() or not output.parent.is_dir():
        raise CaptureError("capture destination must be absent with an existing parent")
    if output == prefix or prefix in output.parents:
        raise CaptureError("capture destination must not modify the vendor installation")
    return prefix, identity, sources, output


def _load_vendor(prefix):
    """Import only under phenix.python after source pins have been verified."""
    if not sys.dont_write_bytecode or os.environ.get("PYTHONDONTWRITEBYTECODE") != "1":
        raise CaptureError("vendor imports require PYTHONDONTWRITEBYTECODE=1")
    _within_prefix(sys.executable, prefix)
    clashscore = importlib.import_module("mmtbx.validation.clashscore")
    dispatcher = importlib.import_module("reduce.command_line.reduce")
    pdb = importlib.import_module("iotbx.pdb")
    libtbx = importlib.import_module("libtbx")
    for module, relative in (
        (clashscore, SOURCE_PATHS[0]), (dispatcher, SOURCE_PATHS[3]),
    ):
        if Path(module.__file__).resolve() != (prefix / relative).resolve():
            raise CaptureError("loaded vendor module does not match the configured installation")
    return SimpleNamespace(
        clashscore=clashscore,
        dispatcher=dispatcher,
        hierarchy=lambda path: pdb.input(file_name=str(path)).construct_hierarchy(),
        native_paths={
            "reduce": str(_within_prefix(libtbx.env.under_build("reduce/exe/reduce"), prefix)),
            "probe": str(_within_prefix(libtbx.env.under_build("probe/exe/probe"), prefix)),
            "dictionary": str(_within_prefix(
                libtbx.env.under_dist("reduce", "reduce_wwPDB_het_dict.txt"), prefix,
            )),
        },
    )


def _transport(argv, stdout, stderr, *, input_text, timeout, env):
    # toolchain.run_to_file uses shell-free subprocess.run and never creates a
    # session.  The outer EntrySandbox supervisor owns cancellation and cleanup.
    import toolchain

    with Path(stderr).open("xb") as errors:
        return toolchain.run_to_file(
            argv, stdout, input_text=input_text, stderr=errors,
            timeout=timeout, env=env,
        )


TRIM_COMPLETION_START_SHA256 = (
    "6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4"
)
TRIM_COMPLETION_REDUCE_SHA256 = (
    "3944b4d0c8b9bdcbc3ccbe89bb00822c0b32137c2700c003f2833b0d76376200"
)
TRIM_COMPLETION_REDUCE_BYTES = 779824
TRIM_COMPLETION_MAIN_SHA256 = (
    "9dcd81951ebd1b2811c5e5a174a4a2e90677d30899524ee510f948dfc27b523b"
)
TRIM_COMPLETION_DISPATCHER_SHA256 = (
    "2dfc35322cb70d0991943268070b4cc690a4e654cfaad5c66e552ac73f2f1968"
)
TRIM_COMPLETION_REPORT = (
    b"USER  MOD reduce.4.16.250520 removed 0 hydrogens (0 hets)\n"
)


def interpret_trim_completion(
    *, role, argv, native_return_code, stdin, stdout, stderr, original_pdb,
    executable, dictionary, sources,
):
    """Derive caller completion for one pinned no-H/D Reduce trim result.

    This is a prospective, source-bound adapter interpretation of native status
    255, never an observed dispatcher exit status or a generic nonzero-success
    rule. The original dispatcher discards subprocess.call's return value;
    Reduce's pinned trim branch writes the complete unchanged atom inventory
    while leaving its local return value at -1. All raw bytes/status remain
    evidence. Offline replay must recompute this same receipt.
    """
    if native_return_code == 0:
        return None
    import onesar_t05_population as population

    main_path = SITE_PACKAGES + "reduce/reduce_src/main.cpp"
    dispatcher_path = SITE_PACKAGES + "reduce/command_line/reduce.py"
    expected_argv = [
        executable.get("path"), "-DB", dictionary.get("path"), "-ALLALT",
        "-quiet", "-trim", "-",
    ]
    supported = (
        role == "trim"
        and type(native_return_code) is int
        and native_return_code == 255
        and list(argv) == expected_argv
        and executable.get("sha256") == TRIM_COMPLETION_REDUCE_SHA256
        and executable.get("size_bytes") == TRIM_COMPLETION_REDUCE_BYTES
        and sources.get(main_path, {}).get("sha256") == TRIM_COMPLETION_MAIN_SHA256
        and sources.get(dispatcher_path, {}).get("sha256")
        == TRIM_COMPLETION_DISPATCHER_SHA256
        and hashlib.sha256(original_pdb).hexdigest() == TRIM_COMPLETION_START_SHA256
        and stderr == b""
        and stdout == TRIM_COMPLETION_REPORT + stdin
    )
    if not supported:
        raise CaptureError("unsupported nonzero Reduce completion")

    def inventory(raw):
        atoms = population._atoms(raw)
        if not atoms or any(atom["element"] in {"H", "D"} for atom in atoms):
            raise CaptureError("trim completion requires a nonempty no-H/D inventory")
        result = {}
        for atom in atoms:
            key = tuple(atom["key"])
            if key in result:
                raise CaptureError("trim completion requires unique atom keys")
            result[key] = (
                atom["record_type"], atom["element"], tuple(atom["xyz"]),
                atom["occupancy"], atom["b"],
            )
        return result

    try:
        original_inventory = inventory(original_pdb)
        if inventory(stdin) != original_inventory:
            raise CaptureError("serialized trim input changed the complete atom inventory")
    except (ValueError, KeyError, TypeError) as error:
        raise CaptureError("trim completion atom inventory is unavailable or invalid") from error
    return {
        "schema": "protstruct_reduce_trim_completion_v1",
        "evidence_source": "source_bound_adapter_interpretation",
        "native_return_code": 255,
        "caller_return_code": 0,
        "observed_dispatcher_exit_status": None,
        "argv": list(argv),
        "native_executable": dict(executable),
        "dictionary": dict(dictionary),
        "reduce_main_source": dict(sources[main_path]),
        "reduce_dispatcher_source": dict(sources[dispatcher_path]),
        "original_pdb_sha256": hashlib.sha256(original_pdb).hexdigest(),
        "stdin_sha256": hashlib.sha256(stdin).hexdigest(),
        "stdout_sha256": hashlib.sha256(stdout).hexdigest(),
        "stderr_sha256": hashlib.sha256(stderr).hexdigest(),
        "complete_atom_count": len(original_inventory),
        "no_hydrogen_or_deuterium": True,
        "stdout_relation": "exact_zero_hydrogen_report_plus_exact_serialized_input",
        "scientific_comparison_admitted": False,
    }


class CapturedResult:
    """Only the easy_run attributes consumed by this pinned vendor route."""

    def __init__(self, command, return_code, stdout, stderr, *, caller_return_code=None):
        self.command = command
        self.native_return_code = return_code
        self.caller_return_code = (
            return_code if caller_return_code is None else caller_return_code
        )
        self.return_code = self.caller_return_code
        self.stdout_lines = stdout.decode("ascii").splitlines()
        self.stderr_lines = stderr.decode("ascii").splitlines()

    def format_errors_if_any(self):
        if self.return_code:
            return "\n".join(self.stderr_lines) or "native command returned nonzero"
        return None

    def raise_if_errors(self):
        if self.return_code:
            raise CaptureError(self.format_errors_if_any())
        return self


class CaptureTransport:
    """Record exactly two Reduce and three Probe calls from the vendor code."""

    def __init__(
        self, root, prefix, sources, dispatcher, transport, native_paths,
        *, original_pdb=None,
    ):
        self.root = root
        self.prefix = prefix
        self.sources = sources
        self.dispatcher = dispatcher
        self.transport = transport
        self.original_pdb = original_pdb
        self.calls = []
        self.expected_ogt = None
        self.prepared_bytes = None
        self.identities = {}
        if set(native_paths) != {"reduce", "probe", "dictionary"}:
            raise CaptureError("vendor native path mapping is incomplete")
        self.native_paths = {
            role: _within_prefix(path, prefix) for role, path in native_paths.items()
        }

    def _next_role(self):
        if len(self.calls) >= len(EXPECTED_ROLES):
            raise CaptureError("unexpected additional native invocation")
        return EXPECTED_ROLES[len(self.calls)]

    def _run(self, role, parent_request, argv, payload, timeout, dictionary=None):
        if role != self._next_role():
            raise CaptureError("native call order differs from the supported route")
        executable = _file_identity(argv[0], self.prefix)
        executable_key = "reduce" if role in ("trim", "build") else "probe"
        previous = self.identities.get(executable_key)
        if previous is not None and previous != executable:
            raise CaptureError("native executable identity changed between calls")
        self.identities[executable_key] = executable
        if dictionary is not None:
            dictionary_identity = _file_identity(dictionary, self.prefix)
            previous = self.identities.get("dictionary")
            if previous is not None and previous != dictionary_identity:
                raise CaptureError("Reduce dictionary identity changed between calls")
            self.identities["dictionary"] = dictionary_identity
        call_root = self.root / ("%02d-" % (len(self.calls) + 1) + role)
        call_root.mkdir()
        stdin_path = call_root / "stdin"
        stdout_path = call_root / "stdout"
        stderr_path = call_root / "stderr"
        _write_bytes(stdin_path, payload)
        call = {
            "role": role,
            "parent_request": parent_request,
            "argv": list(argv),
            "timeout_seconds": timeout,
            "stdin": _file_identity(stdin_path),
            "executable": executable,
            "dictionary": self.identities.get("dictionary") if dictionary is not None else None,
            "session_policy": "inherits_outer_owner_process_group",
            "complete": False,
        }
        self.calls.append(call)
        _write_json(call_root / "request.json", call)
        started = time.monotonic()
        try:
            result = self.transport(
                list(argv), stdout_path, stderr_path,
                input_text=payload.decode("ascii"), timeout=timeout,
                env=dict(os.environ),
            )
            call["return_code"] = result.returncode
            if not stdout_path.is_file() or not stderr_path.is_file():
                raise CaptureError("native transport omitted raw output files")
            stdout_raw, stderr_raw = stdout_path.read_bytes(), stderr_path.read_bytes()
            call["stdout"] = _file_identity(stdout_path)
            call["stderr"] = _file_identity(stderr_path)
            stdout_raw.decode("ascii")
            stderr_text = stderr_raw.decode("ascii")
            call["stderr_nonempty"] = bool(stderr_raw)
            caller_return_code = result.returncode
            if result.returncode != 0:
                if role != "trim" or result.returncode != 255:
                    raise CaptureError("native %s returned %s" % (role, result.returncode))
                interpretation = interpret_trim_completion(
                    role=role, argv=argv, native_return_code=result.returncode,
                    stdin=payload, stdout=stdout_raw, stderr=stderr_raw,
                    original_pdb=self.original_pdb,
                    executable=call["executable"],
                    dictionary=call.get("dictionary") or {}, sources=self.sources,
                )
                if interpretation is None:
                    raise CaptureError("native %s returned %s" % (role, result.returncode))
                call["completion_interpretation"] = interpretation
                caller_return_code = interpretation["caller_return_code"]
            call["caller_return_code"] = caller_return_code
            if _ERROR_TEXT.search(stderr_text):
                raise CaptureError("native stderr reports an error")
            if _file_identity(argv[0], self.prefix) != executable:
                raise CaptureError("native executable changed during invocation")
            if dictionary is not None and _file_identity(dictionary, self.prefix) != call["dictionary"]:
                raise CaptureError("Reduce dictionary changed during invocation")
            call["complete"] = True
            return CapturedResult(
                parent_request, result.returncode, stdout_raw, stderr_raw,
                caller_return_code=caller_return_code,
            )
        except BaseException as exc:
            call["error_type"] = type(exc).__name__
            call["error"] = str(exc)
            call["timed_out"] = isinstance(exc, subprocess.TimeoutExpired)
            for label, path in (("stdout", stdout_path), ("stderr", stderr_path)):
                if path.is_file():
                    call[label] = _file_identity(path)
            raise
        finally:
            call["elapsed_seconds"] = time.monotonic() - started
            _write_json(call_root / "result.json", call)

    def reduce(self, stdin_lines, parameters="", file_name=None,
               override_auto_timeout_with=None, join_stdout_stderr=False,
               stdout_splitlines=True, bufsize=-1):
        role = self._next_role()
        if role not in ("trim", "build"):
            raise CaptureError("unexpected Reduce call")
        if (file_name is not None or override_auto_timeout_with is not None
                or join_stdout_stderr or not stdout_splitlines or bufsize != -1):
            raise CaptureError("unsupported Reduce transport options")
        expected = (["-quiet", "-trim", "-"] if role == "trim" else
                    ["-oh", "-his", "-flip", "-keep", "-allalt", "-limit120", "-pen9999", "-"])
        if shlex.split(parameters) != expected:
            raise CaptureError("Reduce arguments differ from CLI-equivalent policy")
        payload = stdin_bytes(stdin_lines)
        if len(payload) > 30 * 1024 * 1024:
            raise CaptureError("bounded diagnostic input exceeds the 200-second transport route")
        captured = []

        def execute(argv, **kwargs):
            if captured or kwargs:
                raise CaptureError("unsupported Reduce dispatcher invocation")
            if not isinstance(argv, list) or len(argv) != len(expected) + 4:
                raise CaptureError("unexpected effective Reduce argument vector")
            if argv[1] != "-DB" or argv[3] != "-ALLALT" or argv[4:] != expected:
                raise CaptureError("Reduce dispatcher did not supply its documented DB/ALLALT prefix")
            if _within_prefix(argv[0], self.prefix) != self.native_paths["reduce"]:
                raise CaptureError("Reduce executable differs from configured vendor build")
            if _within_prefix(argv[2], self.prefix) != self.native_paths["dictionary"]:
                raise CaptureError("Reduce dictionary differs from configured vendor distribution")
            captured.append(self._run(
                role, "molprobity.reduce " + parameters, argv, payload, 200,
                dictionary=argv[2],
            ))
            return captured[0].native_return_code

        old_subprocess = self.dispatcher.subprocess
        self.dispatcher.subprocess = SimpleNamespace(call=execute)
        try:
            self.dispatcher.run(expected)
        finally:
            self.dispatcher.subprocess = old_subprocess
        if len(captured) != 1:
            raise CaptureError("Reduce dispatcher did not execute exactly once")
        return captured[0]

    def probe(self, command, stdin_lines=None, **kwargs):
        role = self._next_role()
        if role not in ("primary", "printable", "count") or kwargs:
            raise CaptureError("unexpected Probe transport call")
        argv = shlex.split(command)
        if self.expected_ogt is None or not argv:
            raise CaptureError("Probe occupancy context is unavailable")
        executable = _within_prefix(argv[0], self.prefix)
        if executable != self.native_paths["probe"]:
            raise CaptureError("Probe executable differs from configured vendor build")
        source, target = "ogt%d not water" % self.expected_ogt, "ogt%d" % self.expected_ogt
        if role == "count":
            expected = ["-q", "-mc", "-het", "-dumpatominfo", source, "-"]
        else:
            expected = ["-u", "-q", "-mc", "-het", "-once"]
            if role == "primary":
                expected.append("-NOVDWOUT")
            expected += [source, target, "-"]
        if argv[1:] != expected:
            raise CaptureError("Probe arguments differ from the supported vendor route")
        payload = stdin_bytes(stdin_lines)
        if self.prepared_bytes is None:
            self.prepared_bytes = payload
            _write_bytes(self.root / "prepared.pdb", payload)
        elif payload != self.prepared_bytes:
            raise CaptureError("Probe roles did not use identical prepared PDB bytes")
        return self._run(role, command, argv, payload, 200)


def capture(request, *, vendor_factory=_load_vendor, transport=_transport):
    """Execute one source-pinned diagnostic capture; failures remain on disk."""
    prefix, original, sources, root = _validate_request(request)
    root.mkdir()
    _write_json(root / "request.json", request)
    receipt = {
        "schema_version": SCHEMA_VERSION,
        "evidence_source": "vendor_python_transport_capture",
        "identity_scope": "source_and_file_receipts_not_runtime_attestation",
        "complete": False,
        "input": original,
        "phenix_prefix": str(prefix),
        "sources_before": sources,
        "cli_options": dict(CLI_OPTIONS),
        "calls": [],
        "study_execution_authorized": False,
        "execution_authorized": False,
        "development_frozen": False,
        "held_out_enrolled": False,
        "frozen_result_free": False,
        "outcomes_included": False,
        "selected_identifier": None,
        "pass_criterion_bindings": [],
    }
    broker = None
    try:
        vendor = vendor_factory(prefix)
        hierarchy = vendor.hierarchy(original["resolved_path"])
        if len(hierarchy.models()) != 1:
            raise CaptureError("diagnostic capture supports exactly one PDB model")
        occupancies = [atom.occ for atom in hierarchy.atoms()]
        if not occupancies or any(not math.isfinite(value) or value < 0 for value in occupancies):
            raise CaptureError("original hierarchy has unsupported occupancies")
        maximum = max(occupancies)
        receipt["hierarchy_max_occupancy"] = maximum
        broker = CaptureTransport(
            root, prefix, sources, vendor.dispatcher, transport, vendor.native_paths,
            original_pdb=Path(original["resolved_path"]).read_bytes(),
        )
        broker.expected_ogt = int(min(10, maximum))
        receipt["probe_occupancy_selector_percent"] = broker.expected_ogt
        receipt["calls"] = broker.calls
        original_reduce = vendor.clashscore.run_reduce_with_timeout
        original_probe = vendor.clashscore.easy_run.fully_buffered
        vendor.clashscore.run_reduce_with_timeout = broker.reduce
        vendor.clashscore.easy_run.fully_buffered = broker.probe
        try:
            result = vendor.clashscore.clashscore(
                pdb_hierarchy=hierarchy, **CLI_OPTIONS,
            )
        finally:
            vendor.clashscore.run_reduce_with_timeout = original_reduce
            vendor.clashscore.easy_run.fully_buffered = original_probe
        if tuple(call["role"] for call in broker.calls) != EXPECTED_ROLES:
            raise CaptureError("vendor route did not produce all five required calls")
        if not all(call["complete"] for call in broker.calls):
            raise CaptureError("native call capture is incomplete")
        manager = result.probe_clashscore_manager
        if stdin_bytes(manager.h_pdb_string) != broker.prepared_bytes:
            raise CaptureError("prepared hierarchy string disagrees with actual Probe stdin")
        count_raw = Path(broker.calls[-1]["stdout"]["path"]).read_text(encoding="ascii")
        count_match = re.fullmatch(r"atoms selected: ([0-9]+)\s*", count_raw, flags=re.ASCII)
        if count_match is None:
            raise CaptureError("native count stream is absent or malformed")
        native_count = int(count_match.group(1))
        if native_count <= 0 or manager.n_atoms != native_count:
            raise CaptureError("vendor count denominator is unavailable or inconsistent")
        score = result.get_clashscore()
        if (not isinstance(manager.n_clashes, int) or isinstance(manager.n_clashes, bool)
                or manager.n_clashes < 0 or not isinstance(score, (int, float))
                or isinstance(score, bool) or not math.isfinite(score) or score < 0):
            raise CaptureError("vendor-reported numerator or score is unavailable")
        receipt["prepared_pdb"] = _file_identity(root / "prepared.pdb")
        receipt["native_reported"] = {
            "n_atoms": manager.n_atoms,
            "n_clashes": manager.n_clashes,
            "clashscore": score,
        }
        receipt["native_identities"] = broker.identities
        if any(_file_identity(value["path"], prefix) != value for value in broker.identities.values()):
            raise CaptureError("native executable or dictionary changed before capture completion")
        sources_after = {relative: _file_identity(prefix / relative, prefix) for relative in sources}
        receipt["sources_after"] = sources_after
        if sources_after != sources or _file_identity(original["path"]) != original:
            raise CaptureError("input or inspected source changed during capture")
        receipt["complete"] = True
        return receipt
    except BaseException as exc:
        receipt["error_type"] = type(exc).__name__
        receipt["error"] = str(exc)
        if broker is not None:
            receipt["native_identities"] = broker.identities
        raise
    finally:
        _write_json(root / "capture.json", receipt)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True)
    args = parser.parse_args(argv)
    try:
        request = json.loads(Path(args.request).read_text(encoding="ascii"))
        capture(request)
    except (CaptureError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print("PHENIX T05 capture refused: " + str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
