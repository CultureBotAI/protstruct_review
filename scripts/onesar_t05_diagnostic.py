#!/usr/bin/env python3
"""Collect or replay the separately authorized, single-subject T05 diagnostic.

Without --execute or --replay this prints the result-free plan and runs no tools.
Only the pinned archived 1SAR START and a subsequent fixed owned water control
are supported.  This is not a trajectory scheduler, refinement run or study
readiness gate.  Installed tools are unchanged; observer observations have their
own identity and require stock/observer byte equality for each native call.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import zipfile


REPO_ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = REPO_ROOT / "data/coscientists/openscientist/cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip"
ARCHIVE_SHA256 = "9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054"
START_MEMBER = "data/1sar.pdb"
START_SHA256 = "6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4"
UPSTREAM_COMMIT = "835c2c63dd14b8c30599900b07c2296925cc933c"
PROTOCOL_PATH = "ref/research/1sar_t05_native_capture_plan_2026-12-06.md"
PROBE_SOURCE = REPO_ROOT / "ref/research/data/probe_835c2c63_source"
SOURCE_MANIFEST_SHA256 = "75a20e48eefb2bc5334dab54f47ccdb5381504391f7c63a1ee41a93c039d105c"
TRACE_ENVIRONMENT = "PROTSTRUCT_PROBE_OBSERVER_TRACE"
# Pinned Probe probe.c declares inputfilename[256] and copies the file operand
# with strcpy.  Reserve the terminating NUL; this is a transport bound only.
PROBE_FILENAME_MAX_BYTES = 255
SCIENTIFIC_HOLDS = {
    "development_frozen": False,
    "held_out_enrolled": False,
    "frozen_result_free": False,
    "execution_authorized": False,
    "outcomes_included": False,
    "selected_identifier": None,
    "actual_outcomes": [],
    "pass_criterion_bindings": [],
    "refmac_followup": "held",
}
HELPER_PATHS = (
    "scripts/onesar_t05_diagnostic.py", "scripts/onesar_t05_native_population.py",
    "scripts/onesar_t05_population.py", "scripts/onesar_probe_observer.py",
    "scripts/adhoc/onesar_probe_observer_v1.c", "scripts/onesar_t05_phenix_capture.py",
    "scripts/toolchain.py", "scripts/standalone_reduce.py",
    "scripts/bench_t05_clashscore_h.py", "scripts/entry_sandbox.py",
    PROTOCOL_PATH,
)


class DiagnosticError(ValueError):
    """Incomplete evidence or an unsupported diagnostic operation."""


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("ascii")


def _write(path, raw):
    with Path(path).open("xb") as handle:
        handle.write(raw)


def _write_json(path, value):
    _write(path, _json_bytes(value))


def _identity(path):
    path = Path(path)
    resolved = path.resolve(strict=True)
    if not resolved.is_file():
        raise DiagnosticError("identity requires a regular file")
    raw = resolved.read_bytes()
    return {"path": str(path), "resolved_path": str(resolved), "sha256": _sha(raw), "bytes": len(raw)}


def _fresh_root(path):
    path = Path(path)
    if not path.is_absolute() or ".." in path.parts:
        raise DiagnosticError("output root must be an absolute canonical path")
    if any(item.is_symlink() for item in (path, *path.parents)):
        raise DiagnosticError("output root must not traverse a symlink")
    if path.exists() or not path.parent.is_dir():
        raise DiagnosticError("output root must be absent and its parent must exist")
    path.mkdir()
    return path


def _relative_file(root, path):
    path = Path(path)
    if not path.is_absolute():
        path = root / path
    try:
        relative = path.relative_to(root)
    except ValueError as exc:
        raise DiagnosticError("retained artifact escapes the evidence root") from exc
    if ".." in relative.parts or any(item.is_symlink() for item in (path, *path.parents) if item != root.parent):
        raise DiagnosticError("retained artifact must not traverse a symlink")
    if not path.is_file():
        raise DiagnosticError("retained artifact is missing")
    return relative.as_posix(), path


def _artifact(root, path):
    relative, path = _relative_file(root, path)
    raw = path.read_bytes()
    return {"path": relative, "sha256": _sha(raw), "bytes": len(raw)}


def _read_artifact(root, reference):
    if not isinstance(reference, dict) or set(reference) != {"path", "sha256", "bytes"}:
        raise DiagnosticError("invalid retained artifact reference")
    if Path(reference["path"]).is_absolute():
        raise DiagnosticError("retained references must be relative")
    _, path = _relative_file(root, reference["path"])
    raw = path.read_bytes()
    if len(raw) != reference["bytes"] or _sha(raw) != reference["sha256"]:
        raise DiagnosticError("retained artifact identity mismatch: " + reference["path"])
    return raw


def _source_receipts():
    return {relative: _identity(REPO_ROOT / relative) for relative in HELPER_PATHS}


def _source_postflight(before):
    if before != _source_receipts():
        raise DiagnosticError("collector/helper/protocol source changed during diagnostic")


def _extract_start(path):
    if _sha(ARCHIVE.read_bytes()) != ARCHIVE_SHA256:
        raise DiagnosticError("archived START archive hash mismatch")
    with zipfile.ZipFile(ARCHIVE) as archive:
        if archive.namelist().count(START_MEMBER) != 1:
            raise DiagnosticError("archived START member is missing or ambiguous")
        raw = archive.read(START_MEMBER)
    if _sha(raw) != START_SHA256:
        raise DiagnosticError("archived START member hash mismatch")
    _write(path, raw)
    return {"archive_sha256": ARCHIVE_SHA256, "member": START_MEMBER, "member_sha256": START_SHA256}


def plan():
    return {
        "schema_version": 1,
        "operation": "sequential_one_subject_t05_diagnostic",
        "subject": "archived_1sar_START",
        "archive": str(ARCHIVE.relative_to(REPO_ROOT)),
        "archive_sha256": ARCHIVE_SHA256,
        "member": START_MEMBER,
        "member_sha256": START_SHA256,
        "protocol": PROTOCOL_PATH,
        "native_execution_requires_explicit_execute": True,
        "stock_tools_unchanged": True,
        "observer_identity": "separate_instrumented_observer_not_installed_binary_attestation",
        "all_scientific_holds": dict(SCIENTIFIC_HOLDS),
    }


def _owned_job(root, name, argv, *, env, timeout=1200):
    from entry_sandbox import EntrySandbox

    job_root = root / "jobs"
    if (job_root / name).exists():
        raise DiagnosticError("owned job destination already exists")
    sandbox = EntrySandbox(job_root, name)
    try:
        result = sandbox.run_logged(argv, "combined.log", timeout=timeout, env=env)
    except BaseException as exc:
        _write_json(root / (name + "-process.json"), {
            "arguments": list(argv), "complete": False,
            "error_type": type(exc).__name__, "error": str(exc),
        })
        raise
    record = result.to_record()
    _write_json(root / (name + "-process.json"), record)
    _assert_owned_receipt(record)
    return record


def _assert_owned_receipt(record):
    pid = record.get("pid")
    cleanup = record.get("cleanup")
    if (type(pid) is not int or pid <= 0 or record.get("pgid") != pid
            or record.get("start_new_session") is not True
            or record.get("returncode") != 0 or record.get("timed_out") is not False
            or record.get("termination_signal") is not None
            or not isinstance(cleanup, dict) or cleanup.get("status") != "group_absent"
            or cleanup.get("pgid") != pid or cleanup.get("group_absent_verified") is not True):
        raise DiagnosticError("owning process group did not complete with verified absence")


def _worker_environment():
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["LC_ALL"] = "C"
    return env


def _launch_worker(root, role, request):
    request_path = root / (role + "-request.json")
    _write_json(request_path, request)
    return _owned_job(
        root, role,
        [sys.executable, str(Path(__file__).resolve()), "--execute", "--worker", role, "--request", str(request_path)],
        env=_worker_environment(),
    )


def _guard_probe_filename(argv):
    operand = os.fspath(argv[-1])
    if operand == "-":
        return
    length = len(os.fsencode(operand))
    if length > PROBE_FILENAME_MAX_BYTES:
        raise DiagnosticError(
            "Probe file operand is %d encoded bytes; supported maximum is %d"
            % (length, PROBE_FILENAME_MAX_BYTES)
        )


def _native_call(root, role, argv, prepared, *, input_bytes=None, observer=None):
    """One direct call inside an owning worker; no nested process group."""
    if __package__:
        from . import toolchain
    else:
        import toolchain

    call_root = root / role
    call_root.mkdir()
    stdout, stderr = call_root / "stdout", call_root / "stderr"
    source = Path(prepared).read_bytes()
    before = _identity(argv[0])
    env = _worker_environment()
    if observer is not None:
        env[TRACE_ENVIRONMENT] = str(call_root / "trace")
    record = {
        "argv": list(argv), "input": _identity(prepared), "executable": before,
        "stdin_sha256": _sha(input_bytes) if input_bytes is not None else None,
        "input_mode": "stdin" if input_bytes is not None else "argv_file",
        "process_group": "inherits_owning_worker_group",
        "observer_sidecar": str(call_root / "trace") if observer is not None else None,
        "complete": False,
    }
    if input_bytes is not None:
        _write(call_root / "stdin", input_bytes)
        record["stdin"] = _identity(call_root / "stdin")
    _write_json(call_root / "request.json", record)
    started = time.monotonic()
    try:
        _guard_probe_filename(argv)
        if input_bytes is not None and input_bytes != source:
            raise DiagnosticError("native stdin differs from its prepared input")
        with stderr.open("xb") as errors:
            result = toolchain.run_to_file(
                argv, stdout, stderr=errors, timeout=200, env=env,
                input_text=input_bytes.decode("ascii") if input_bytes is not None else None,
            )
        record["returncode"] = result.returncode
        if result.returncode != 0:
            raise DiagnosticError("native diagnostic call returned nonzero")
        if __package__:
            from .onesar_t05_phenix_capture import _ERROR_TEXT
        else:
            from onesar_t05_phenix_capture import _ERROR_TEXT

        if _ERROR_TEXT.search(stderr.read_bytes().decode("ascii")):
            raise DiagnosticError("native diagnostic stderr reports an error")
        if source != Path(prepared).read_bytes() or before != _identity(argv[0]):
            raise DiagnosticError("native input or executable changed")
        if observer is not None and not (call_root / "trace").is_file():
            raise DiagnosticError("observer did not retain its sidecar")
        record["complete"] = True
    except BaseException as exc:
        record["error_type"] = type(exc).__name__
        record["error"] = str(exc)
        raise
    finally:
        record["elapsed_seconds"] = time.monotonic() - started
        for label, path in (("stdout", stdout), ("stderr", stderr), ("trace", call_root / "trace")):
            if path.is_file():
                record[label] = _identity(path)
        _write_json(call_root / "result.json", record)
    return record


def _portable_call(root, record, prepared, trace=None):
    call = {
        "argv": record["argv"],
        "input_bytes": _artifact(root, prepared),
        "stdout": _artifact(root, record["stdout"]["path"]),
        "stderr": _artifact(root, record["stderr"]["path"]),
        "returncode": record.get("returncode", record.get("return_code")),
        "executable": {
            "path": record["executable"]["path"],
            "sha256": record["executable"]["sha256"],
            "bytes": record["executable"].get("bytes", record["executable"].get("size_bytes")),
        },
    }
    if trace is not None:
        call["trace"] = _artifact(root, trace)
    return call


def _hydrate_call(root, record):
    call = dict(record)
    for field in ("input_bytes", "stdout", "stderr"):
        call[field] = _read_artifact(root, record[field])
    if "trace" in record:
        call["trace"] = _read_artifact(root, record["trace"])
    return call


def _hydrate_material(root, material):
    value = dict(material)
    for name in ("original_pdb", "prepared_pdb"):
        value[name] = _read_artifact(root, value[name])
    for name in ("contact", "count"):
        if value[name] is not None:
            value[name] = {role: _hydrate_call(root, call) for role, call in value[name].items()}
    return value


def _build_record(root, material):
    if __package__:
        from .onesar_t05_native_population import build_native_population_record
    else:
        from onesar_t05_native_population import build_native_population_record

    return build_native_population_record(**_hydrate_material(root, material))


def _validate_observer_build_receipt(receipt, retained_root):
    """Check portable build evidence without reopening historical tool paths.

    Compiler and output-directory paths are recipe labels. Only the four logs
    beneath retained_root are opened; live source/tool/binary checks remain in
    verify_observer_build.
    """
    if (not isinstance(receipt, dict)
            or receipt.get("schema") != "protstruct_probe_observer_build_v1"
            or receipt.get("success") is not True
            or receipt.get("upstream_commit") != UPSTREAM_COMMIT
            or receipt.get("installed_binary_internals_attested") is not False
            or receipt.get("compiler_environment") != {"LC_ALL": "C"}):
        raise DiagnosticError("observer build receipt is unsupported or incomplete")
    sources = _pinned_probe_sources()
    if receipt.get("source_manifest_sha256") != SOURCE_MANIFEST_SHA256:
        raise DiagnosticError("Probe source closure manifest does not match")
    if receipt.get("source_sha256") != sources:
        raise DiagnosticError("observer build did not bind the whole source closure")
    compiler = receipt.get("compiler")
    output_directory = receipt.get("output_directory")
    executable = receipt.get("executable")
    if (not isinstance(compiler, dict)
            or not isinstance(compiler.get("resolved_path"), str)
            or not Path(compiler["resolved_path"]).is_absolute()
            or not isinstance(output_directory, str)
            or not Path(output_directory).is_absolute()
            or not isinstance(executable, dict)):
        raise DiagnosticError("observer build recipe paths are incomplete")
    recorded_root = Path(output_directory)
    binary = recorded_root / "probe-observer"
    if executable.get("path") != str(binary):
        raise DiagnosticError("observer build binary path differs from its recipe")
    stems = (
        "abin", "atomprops", "autobondrot", "dots", "geom3d", "hybrid_36_c",
        "parse", "readPDBrecs", "select", "stdconntable", "utility",
    )
    expected_commands = (
        [compiler["resolved_path"], "--version"],
        [compiler["resolved_path"], "-I", str(recorded_root / "upstream"), "-o", str(binary),
         str(recorded_root / "probe-observed.c"),
         *[str(recorded_root / "upstream" / (stem + ".c")) for stem in stems], "-lm"],
    )
    commands = receipt.get("commands")
    if not isinstance(commands, list) or len(commands) != 2:
        raise DiagnosticError("observer build command evidence is incomplete")
    for command, expected, label in zip(commands, expected_commands, ("compiler-version", "compile")):
        if (not isinstance(command, dict) or command.get("argv") != expected
                or type(command.get("returncode")) is not int or command["returncode"] != 0
                or command.get("label") != label):
            raise DiagnosticError("observer build command recipe differs")
        for stream in ("stdout", "stderr"):
            relative = label + "." + stream
            if command.get(stream + "_path") != relative:
                raise DiagnosticError("observer build log binding differs")
            try:
                raw = (Path(retained_root) / relative).read_bytes()
            except OSError as error:
                raise DiagnosticError("observer build log is unavailable") from error
            if _sha(raw) != command.get(stream + "_sha256"):
                raise DiagnosticError("observer build log binding differs")
    return sources


def verify_observer_build(build_path):
    """Bind the separate build to its actual closure, recipe, logs and binary."""
    import onesar_probe_observer as observer

    build_path = Path(build_path).resolve(strict=True)
    root = build_path.parent
    receipt = json.loads(build_path.read_text(encoding="ascii"))
    sources = _validate_observer_build_receipt(receipt, root)
    actual = {}
    for name, digest in sources.items():
        for path in (PROBE_SOURCE / name, root / "upstream" / name):
            identity = _identity(path)
            if identity["sha256"] != digest:
                raise DiagnosticError("observer build source differs from pinned closure")
            actual[str(path)] = identity
    include = REPO_ROOT / "scripts/adhoc/onesar_probe_observer_v1.c"
    include_digest = _identity(include)["sha256"]
    if (receipt.get("observer_include_sha256") != include_digest
            or _identity(root / "onesar_probe_observer_v1.c")["sha256"] != include_digest
            or receipt.get("build_helper_sha256") != _identity(Path(observer.__file__))["sha256"]):
        raise DiagnosticError("observer include or build helper source changed")
    patched = observer.patch_probe_source((PROBE_SOURCE / "probe.c").read_bytes())
    if (receipt.get("patched_probe_sha256") != _sha(patched)
            or (root / "probe-observed.c").read_bytes() != patched):
        raise DiagnosticError("observer patch does not reproduce")
    compiler = receipt.get("compiler", {})
    compiler_path = Path(compiler.get("resolved_path", ""))
    if (_identity(compiler_path)["sha256"] != compiler.get("sha256")
            or Path(compiler.get("requested_path", "")).resolve() != compiler_path):
        raise DiagnosticError("observer compiler identity does not reproduce")
    executable = receipt.get("executable", {})
    binary = root / "probe-observer"
    if (Path(executable.get("path", "")).resolve() != binary
            or _identity(binary)["sha256"] != executable.get("sha256")
            or Path(receipt.get("output_directory", "")).resolve() != root):
        raise DiagnosticError("observer binary/build directory identity mismatch")
    return {
        "receipt": receipt,
        "receipt_identity": _identity(build_path),
        "binary": _identity(binary),
        "compiler": _identity(compiler_path),
        "source_files": actual,
        "include": _identity(include),
        "patched_source": _identity(root / "probe-observed.c"),
    }


def _retain_build(root, verified):
    build_root = Path(verified["receipt_identity"]["path"]).parent
    destination = root / "observer-build"
    destination.mkdir()
    for name in ("build.json", "compiler-version.stdout", "compiler-version.stderr", "compile.stdout", "compile.stderr"):
        _write(destination / name, (build_root / name).read_bytes())
    _write_json(destination / "live-file-verification.json", verified)
    return destination / "build.json"


def _version_worker(request):
    if __package__:
        from . import refinement_cache
    else:
        import refinement_cache
    if __package__:
        from . import toolchain
    else:
        import toolchain

    root = Path(request["output_root"])
    root.mkdir()
    evidence = {}
    control = request.get("kind") == "control"
    if not control:
        evidence["phenix"] = toolchain.phenix_build_evidence()
        if (evidence["phenix"].get("parsed_build") != toolchain.PHENIX_VERSION
                or not refinement_cache._build_is_measured(evidence["phenix"])):
            _write_json(root / "versions.json", evidence)
            raise DiagnosticError("PHENIX measured build is not admitted")
    for name, executable, expected, statuses in (
        ("reduce", toolchain.REDUCE, "reduce.4.16.250520", (2,)),
        ("probe", toolchain.PROBE, "probe.2.26.021123", (0,)),
    ):
        if control and name != "probe":
            continue
        before = _identity(executable)
        argv = [str(Path(executable).resolve()), "-version"]
        result = toolchain.run_capture(argv, timeout=10)
        stdout = result.stdout.encode("utf-8")
        stderr = result.stderr.encode("utf-8")
        _write(root / (name + ".stdout"), stdout)
        _write(root / (name + ".stderr"), stderr)
        evidence[name] = {
            "argv": argv, "returncode": result.returncode,
            "executable": before, "stdout_sha256": _sha(stdout), "stderr_sha256": _sha(stderr),
            "version_operation_only": True,
        }
        if (result.returncode not in statuses or (result.stdout + result.stderr).strip() != expected
                or before != _identity(executable)):
            _write_json(root / "versions.json", evidence)
            raise DiagnosticError("selected native version identity did not match")
    _write_json(root / "versions.json", evidence)


def _source_identity(path):
    value = path if isinstance(path, dict) else _identity(path)
    return {"path": value["path"], "sha256": value["sha256"],
            "bytes": value.get("bytes", value.get("size_bytes"))}


def _pinned_probe_sources():
    if __package__:
        from importlib.resources import files

        raw = files("protstruct_review").joinpath("resources", "probe_SOURCE_SHA256SUMS").read_bytes()
    else:
        raw = (PROBE_SOURCE / "SOURCE_SHA256SUMS").read_bytes()
    if _sha(raw) != SOURCE_MANIFEST_SHA256:
        raise DiagnosticError("pinned Probe source manifest changed")
    result = {}
    for line in raw.decode("ascii").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_.]+)", line)
        if match is None or match[2] in result:
            raise DiagnosticError("invalid pinned Probe source manifest")
        result[match[2]] = match[1]
    if len(result) != 28:
        raise DiagnosticError("incomplete pinned Probe source closure")
    return result


def _identities(producer, preparation_argv, preparation_executable, dictionary, build_receipt, producer_source):
    return {
        "preparation_argv": preparation_argv,
        "artifacts": {
            "producer_source": _source_identity(producer_source),
            "probe_source_manifest": _source_identity(PROBE_SOURCE / "SOURCE_SHA256SUMS"),
            "preparation_executable": _source_identity(preparation_executable),
            "preparation_dictionary": _source_identity(dictionary),
            "observer_source": _source_identity(REPO_ROOT / "scripts/adhoc/onesar_probe_observer_v1.c"),
            "observer_build_receipt": _source_identity(build_receipt),
        },
    }


def _standalone_worker(request):
    import bench_t05_clashscore_h as benchmark
    import standalone_reduce
    if __package__:
        from . import toolchain
    else:
        import toolchain

    root = Path(request["output_root"])
    root.mkdir()
    model = Path(request["model"])
    if _identity(model)["sha256"] != request["model_sha256"]:
        raise DiagnosticError("worker input does not match its request")
    observer = request["observer"]
    if _identity(observer["path"]) != observer:
        raise DiagnosticError("observer identity changed before worker launch")
    captured = []
    original_run = toolchain.run_to_file
    original_benchmark_run = benchmark.run_to_file
    producer_before = _identity(Path(benchmark.__file__).resolve())
    preparation_helper_before = _identity(Path(standalone_reduce.__file__).resolve())

    def retained_run(arguments, output_path, **kwargs):
        argv = [os.fspath(value) for value in arguments]
        role = "reduce" if len(captured) == 0 else "stock-contact"
        if len(captured) >= 2:
            raise DiagnosticError("unexpected standalone producer invocation")
        expected_executable = toolchain.REDUCE if role == "reduce" else toolchain.PROBE
        if Path(argv[0]).resolve() != Path(expected_executable).resolve():
            raise DiagnosticError("unexpected standalone producer executable")
        if role == "reduce":
            expected = [str(Path(toolchain.REDUCE).resolve()), "-quiet", "-build", "-DB",
                        str(Path(toolchain.REDUCE_HET_DICT).resolve()), str(model.resolve())]
            if argv != expected:
                raise DiagnosticError("standalone Reduce argv differs from the retained policy")
        elif argv[1:-1] != ["-u", "-q", "-mc", "-het", "-once", "ogt33 not water", "ogt33"]:
            raise DiagnosticError("standalone Probe argv differs from the retained policy")
        if role == "stock-contact":
            _guard_probe_filename(argv)
        call_root = root / ("transport-" + role)
        call_root.mkdir()
        record = {
            "argv": argv, "input": _identity(argv[-1]),
            "executable": _identity(argv[0]), "complete": False,
            "producer_stdout_path": str(output_path),
        }
        if role == "reduce":
            record["dictionary"] = _identity(argv[4])
        captured.append(record)
        _write_json(call_root / "request.json", record)
        started = time.monotonic()
        try:
            result = original_run(arguments, output_path, **kwargs)
            record["returncode"] = result.returncode
            if result.returncode != 0:
                raise DiagnosticError("standalone producer returned nonzero, including refused status 1")
            record["input_after"] = _identity(argv[-1])
            record["executable_after"] = _identity(argv[0])
            if record["input_after"] != record["input"] or record["executable_after"] != record["executable"]:
                raise DiagnosticError("standalone input/executable changed during native execution")
            if role == "reduce":
                record["dictionary_after"] = _identity(argv[4])
                if record["dictionary_after"] != record["dictionary"]:
                    raise DiagnosticError("standalone dictionary changed during execution")
            record["complete"] = True
            return result
        except BaseException as exc:
            record["error_type"] = type(exc).__name__
            record["error"] = str(exc)
            raise
        finally:
            errors = kwargs.get("stderr")
            if hasattr(errors, "flush"):
                errors.flush()
            for label, path in (("stdout", Path(output_path)), ("stderr", Path(errors.name) if hasattr(errors, "name") else None)):
                if path is not None and path.is_file():
                    _write(call_root / label, path.read_bytes())
                    record[label] = _identity(call_root / label)
            record["elapsed_seconds"] = time.monotonic() - started
            _write_json(call_root / "result.json", record)

    toolchain.run_to_file = retained_run
    benchmark.run_to_file = retained_run
    try:
        cached_prepared = standalone_reduce.build_hydrogens(model, root, nuclear=False)
        cached_identity = _identity(cached_prepared)
        prepared = root / "prepared.pdb"
        prepared_bytes = Path(cached_prepared).read_bytes()
        if Path(captured[0]["stdout"]["path"]).read_bytes() != prepared_bytes:
            raise DiagnosticError("cached Reduce output differs from retained native stdout")
        _write(prepared, prepared_bytes)
        if prepared.read_bytes() != prepared_bytes or _identity(cached_prepared) != cached_identity:
            raise DiagnosticError("exact-byte prepared copy or cached Reduce output changed")
        evidence = {}
        score = benchmark.run_probe_clashscore(prepared, root, evidence=evidence)
    finally:
        toolchain.run_to_file = original_run
        benchmark.run_to_file = original_benchmark_run
    if len(captured) != 2 or score is None or not all(call["complete"] for call in captured):
        raise DiagnosticError("standalone preparation/contact capture is incomplete")
    if Path(captured[0]["stdout"]["path"]).read_bytes() != Path(prepared).read_bytes():
        raise DiagnosticError("standalone prepared bytes differ from actual Reduce stdout")
    producer_after = _identity(Path(benchmark.__file__).resolve())
    preparation_helper_after = _identity(Path(standalone_reduce.__file__).resolve())
    if producer_before != producer_after or preparation_helper_before != preparation_helper_after:
        raise DiagnosticError("standalone producer/preparation source changed")
    contact = captured[1]
    count = _native_call(
        root, "stock-count",
        [contact["argv"][0], "-q", "-mc", "-het", "-dumpatominfo", "ogt33 not water", contact["argv"][-1]],
        prepared,
    )
    calls = {}
    for role, stock in (("contact", contact), ("count", count)):
        observed = _native_call(
            root, "observer-" + role,
            [observer["path"], *stock["argv"][1:]], prepared, observer=observer,
        )
        if Path(stock["stdout"]["path"]).read_bytes() != Path(observed["stdout"]["path"]).read_bytes():
            raise DiagnosticError("stock/observer raw output differs: " + role)
        calls[role] = {"stock": stock, "observer": observed}
    _write_json(root / "worker-result.json", {
        "prepared": str(prepared), **calls,
        "cached_reduce_output": cached_identity,
        "preparation_argv": [captured[0]["argv"]],
        "preparation": captured[0],
        "preparation_executable": captured[0]["executable"],
        "dictionary": captured[0]["dictionary"],
        "producer_source": {"before": producer_before, "after": producer_after},
        "preparation_helper_source": {"before": preparation_helper_before, "after": preparation_helper_after},
        "legacy_probe_manifest": evidence["manifest"],
        "legacy_denominator_unchanged": True,
        "additional_count_is_diagnostic_only": True,
    })


def _observer_worker(request):
    root = Path(request["output_root"])
    root.mkdir()
    observer = request["observer"]
    if _identity(observer["path"]) != observer:
        raise DiagnosticError("observer identity changed before replaying captured calls")
    capture_root = Path(request["capture_root"])
    captured = json.loads((capture_root / "capture.json").read_text(encoding="ascii"))
    if captured.get("complete") is not True:
        raise DiagnosticError("PHENIX transport capture is incomplete")
    roles = [call["role"] for call in captured.get("calls", [])]
    if roles != ["trim", "build", "primary", "printable", "count"]:
        raise DiagnosticError("PHENIX actual call inventory is incomplete")
    prepared = capture_root / "prepared.pdb"
    pairs = {}
    for stock in captured["calls"][2:]:
        for name in ("stdin", "stdout", "stderr"):
            value = stock[name]
            raw = Path(value["path"]).read_bytes()
            if _sha(raw) != value["sha256"] or len(raw) != value["size_bytes"]:
                raise DiagnosticError("actual captured PHENIX artifact changed")
        payload = Path(stock["stdin"]["path"]).read_bytes()
        if payload != prepared.read_bytes() or stock["return_code"] != 0 or not stock["complete"]:
            raise DiagnosticError("actual PHENIX call is unavailable or uses another prepared input")
        observed = _native_call(
            root, "observer-" + stock["role"],
            [observer["path"], *stock["argv"][1:]], prepared,
            input_bytes=payload, observer=observer,
        )
        if Path(stock["stdout"]["path"]).read_bytes() != Path(observed["stdout"]["path"]).read_bytes():
            raise DiagnosticError("stock/observer PHENIX raw output differs: " + stock["role"])
        pairs[stock["role"]] = {"stock": stock, "observer": observed}
    _write_json(root / "worker-result.json", pairs)


def _material(root, original, prepared, producer, pairs, identities, *, synthetic=False):
    value = {
        "original_pdb": _artifact(root, original), "prepared_pdb": _artifact(root, prepared),
        "producer": producer, "synthetic": synthetic, "identities": identities,
    }
    for role, pair in pairs.items():
        value[role] = {
            "stock": _portable_call(root, pair["stock"], prepared),
            "observer": _portable_call(root, pair["observer"], prepared, pair["observer"]["trace"]["path"]),
        }
    return value


def _phenix_request(root, original):
    import onesar_t05_phenix_capture as capture
    if __package__:
        from . import toolchain
    else:
        import toolchain

    prefix = toolchain._phenix_configured_prefix(toolchain.PHENIX_BIN)
    expected = {
        relative: _identity(Path(prefix) / relative)["sha256"]
        for relative in (*capture.SOURCE_PATHS, *[
            capture.SITE_PACKAGES + "probe/" + name for name in capture.PROBE_CLOSURE_NAMES
        ])
    }
    for name, digest in _pinned_probe_sources().items():
        if expected[capture.SITE_PACKAGES + "probe/" + name] != digest:
            raise DiagnosticError("installed PHENIX Probe source closure differs from the pinned observer source")
    return {
        "schema_version": 1, "input_path": str(original), "input_sha256": _sha(original.read_bytes()),
        "phenix_prefix": str(prefix), "output_root": str(root / "phenix-stock"),
        "expected_sources": expected,
    }


def _execute_start(root, original, verified, retained_build):
    import onesar_t05_population as population
    if __package__:
        from . import toolchain
    else:
        import toolchain

    observer = verified["binary"]
    _launch_worker(root, "standalone", {
        "output_root": str(root / "standalone"), "model": str(original),
        "model_sha256": START_SHA256, "observer": observer,
    })
    standalone = json.loads((root / "standalone/worker-result.json").read_text(encoding="ascii"))
    legacy = _material(
        root, original, Path(standalone["prepared"]), population.LEGACY,
        {name: standalone[name] for name in ("contact", "count")},
        _identities(population.LEGACY, standalone["preparation_argv"], standalone["preparation_executable"],
                    standalone["dictionary"], retained_build, standalone["producer_source"]["before"]),
    )
    _build_record(root, legacy)
    request = _phenix_request(root, original)
    request_path = root / "phenix-stock-request.json"
    _write_json(request_path, request)
    _owned_job(
        root, "phenix-stock",
        [str(toolchain.phenix("phenix.python")), str(REPO_ROOT / "scripts/onesar_t05_phenix_capture.py"),
         "--request", str(request_path)], env=_worker_environment(),
    )
    _launch_worker(root, "phenix-observer", {
        "output_root": str(root / "phenix-observer"), "capture_root": str(root / "phenix-stock"),
        "observer": observer,
    })
    captured = json.loads((root / "phenix-stock/capture.json").read_text(encoding="ascii"))
    pairs = json.loads((root / "phenix-observer/worker-result.json").read_text(encoding="ascii"))
    identities = _identities(
        population.PHENIX, [call["argv"] for call in captured["calls"][:2]],
        captured["native_identities"]["reduce"], captured["native_identities"]["dictionary"],
        retained_build, captured["sources_before"]["lib/python3.9/site-packages/mmtbx/validation/clashscore.py"],
    )
    phenix = _material(
        root, original, root / "phenix-stock/prepared.pdb", population.PHENIX,
        {"contact": pairs["primary"], "count": pairs["count"]}, identities,
    )
    # Printable output is separately retained and byte-compared.  The primary
    # NOVDWOUT stream alone owns the population/numerator contract.
    _write_json(root / "phenix-printable-pair.json", {
        "stock": _portable_call(root, pairs["printable"]["stock"], root / "phenix-stock/prepared.pdb"),
        "observer": _portable_call(root, pairs["printable"]["observer"], root / "phenix-stock/prepared.pdb",
                                   pairs["printable"]["observer"]["trace"]["path"]),
    })
    return {"standalone": legacy, "phenix": phenix}


def _control_bytes():
    """Exactly three owned O atoms; no predicted H atoms are inserted."""
    rows = []
    for serial, (record, residue, chain, x, y, z) in enumerate((
        ("HETATM", "HOH", "W", 0.0, 0.0, 0.0),
        ("ATOM", "ALA", "A", 3.0, 0.0, 0.0),
        ("ATOM", "ALA", "B", 0.0, 3.0, 0.0),
    ), start=1):
        rows.append(
            f"{record:<6}{serial:5d}  O   {residue:>3} {chain}   1    "
            f"{x:8.3f}{y:8.3f}{z:8.3f}{1.0:6.2f}{20.0:6.2f}          O  \n"
        )
    return ("".join(rows) + "END\n").encode("ascii")


def _control_worker(request):
    if __package__:
        from . import toolchain
    else:
        import toolchain

    root = Path(request["output_root"])
    root.mkdir()
    model = Path(request["model"])
    if model.read_bytes() != _control_bytes() or _identity(model)["sha256"] != request["model_sha256"]:
        raise DiagnosticError("owned control input differs from its fixed specification")
    observer = request["observer"]
    if _identity(observer["path"]) != observer:
        raise DiagnosticError("observer identity changed before control")
    executable = str(Path(toolchain.PROBE).resolve())
    pairs = {}
    for role, tail in (
        ("contact", ["-u", "-q", "-mc", "-het", "-once", "ogt33 not water", "ogt33", str(model)]),
        ("count", ["-q", "-mc", "-het", "-dumpatominfo", "ogt33 not water", str(model)]),
    ):
        stock = _native_call(root, "stock-" + role, [executable, *tail], model)
        observed = _native_call(root, "observer-" + role, [observer["path"], *tail], model, observer=observer)
        if Path(stock["stdout"]["path"]).read_bytes() != Path(observed["stdout"]["path"]).read_bytes():
            raise DiagnosticError("stock/observer control output differs")
        pairs[role] = {"stock": stock, "observer": observed}
    _write_json(root / "worker-result.json", pairs)


def _execute_control(root, original, verified, retained_build):
    import onesar_t05_population as population

    _launch_worker(root, "control", {
        "output_root": str(root / "control"), "model": str(original),
        "model_sha256": _sha(original.read_bytes()), "observer": verified["binary"],
    })
    pairs = json.loads((root / "control/worker-result.json").read_text(encoding="ascii"))
    identities = {
        "preparation_mode": "owned_unprepared_control", "preparation_argv": [],
        "artifacts": {
            "producer_source": _source_identity(Path(__file__).resolve()),
            "probe_source_manifest": _source_identity(PROBE_SOURCE / "SOURCE_SHA256SUMS"),
            "observer_source": _source_identity(REPO_ROOT / "scripts/adhoc/onesar_probe_observer_v1.c"),
            "observer_build_receipt": _source_identity(retained_build),
        },
    }
    return {"owned_control": _material(
        root, original, original, population.LEGACY, pairs, identities, synthetic=True,
    )}


def _control_observation(root, material):
    if __package__:
        from .onesar_probe_observer import parse_observer_trace
    else:
        from onesar_probe_observer import parse_observer_trace

    value = _hydrate_material(root, material)
    population = _build_record(root, material)
    contact = parse_observer_trace(value["contact"]["observer"]["trace"])
    count = parse_observer_trace(value["count"]["observer"]["trace"])
    original = contact["phases"]["original"]
    effective = {node["id"]: node for node in contact["phases"]["effective"]}
    generated = [effective[row["id"]] for row in contact["generated"]]
    label_fields = (
        "model", "file_number", "residue_number", "chain_hex", "segid_hex", "hy36_residue_hex",
        "resname_hex", "atomname_hex", "icode_hex", "altloc_hex",
    )
    checks = {
        "three_original_oxygen_atoms": len(original) == 3,
        "two_selected_original_source_atoms": sum(bool(node["flags"] & 1) for node in original) == 2,
        "two_distinct_generated_nodes": len(generated) == 2 and len({node["id"] for node in generated}) == 2,
        "one_parent_water": len({node["parent_id"] for node in generated}) == 1,
        "target_only_generated_flags": all(node["flags"] == 2 for node in generated),
        "duplicate_native_labels_preserved": len({tuple(node[field] for field in label_fields) for node in generated}) == 1,
        "native_phantom_name": all(node["atomname_hex"] == "20483f20" for node in generated),
        "independent_native_count_is_two": len(count["counts"]) == 1 and count["counts"][0]["flag"] == 1 and count["counts"][0]["cardinality"] == 2,
        "observed_generated_target_hbond": any(
            row["type"] == "hb" and row["target_binding"]["kind"] == "generated_label_group"
            and bool(row["target_binding"]["observer_ids"])
            for row in population["raw_contact_rows"]
        ),
    }
    parent_ids = {node["parent_id"] for node in generated}
    checks["parent_observed_as_water"] = all(
        parent_id in effective and bytes.fromhex(effective[parent_id]["resname_hex"]).decode("ascii").strip() == "HOH"
        for parent_id in parent_ids
    )
    return {
        "checks": checks, "all_predictions_met": all(checks.values()),
        "original_nodes": len(original), "generated_node_ids": [node["id"] for node in generated],
        "parent_ids": sorted(parent_ids), "count_observations": count["counts"],
        "native_label_to_unique_node_mapping_inferred": False,
        "scientific_score_prediction": None,
    }


def execute(output_root, observer_build, *, start_receipt=None):
    """Run the authorized bounded diagnostic; never resume or overwrite a root."""
    if any(key.startswith("PROTSTRUCT_") for key in os.environ):
        raise DiagnosticError("native diagnostic requires default tool resolution without PROTSTRUCT overrides")
    parent_start = None
    if start_receipt is not None:
        parent_start = replay(start_receipt)
        if not parent_start["complete"] or parent_start.get("subject") != "archived_1sar_START":
            raise DiagnosticError("owned control requires a successfully replayed START diagnostic")
    verified = verify_observer_build(observer_build)
    if parent_start:
        if __package__:
            from . import toolchain
        else:
            import toolchain

        start_root = Path(start_receipt).resolve(strict=True)
        candidate_root = Path(output_root)
        if candidate_root == start_root or start_root in candidate_root.parents:
            raise DiagnosticError("owned control must not be written inside immutable START evidence")
        prior_versions = json.loads((start_root / "versions/versions.json").read_text(encoding="ascii"))
        if (_sha((start_root / "observer-build/build.json").read_bytes()) != verified["receipt_identity"]["sha256"]
                or _identity(toolchain.PROBE)["sha256"] != prior_versions["probe"]["executable"]["sha256"]):
            raise DiagnosticError("owned control must use the START observer build and stock Probe binary")
    before = _source_receipts()
    root = _fresh_root(output_root)
    manifest = {
        "schema_version": 1,
        "recorded_root": str(root),
        "subject": "owned_three_oxygen_water_control" if parent_start else "archived_1sar_START",
        "complete": False,
        "diagnostic_native_execution_requested": True,
        "scientific_holds": dict(SCIENTIFIC_HOLDS),
        "helpers_before": before,
        "source_identity_scope": "file_receipts_not_runtime_attestation",
        "parent_start_manifest": None,
        "parent_start_origin": _identity(Path(start_receipt) / "manifest.json") if parent_start else None,
    }
    try:
        retained_build = _retain_build(root, verified)
        if parent_start:
            manifest["parent_start_manifest"] = _retain_parent_start(root, Path(start_receipt).resolve(strict=True))
        original = root / "original.pdb"
        if parent_start:
            _write(original, _control_bytes())
            manifest["input_origin"] = {"owned_synthetic": True, "sha256": _sha(original.read_bytes())}
        else:
            manifest["input_origin"] = _extract_start(original)
        _launch_worker(root, "versions", {"output_root": str(root / "versions"), "kind": "control" if parent_start else "start"})
        versions = json.loads((root / "versions/versions.json").read_text(encoding="ascii"))
        from benchmark_environment import benchmark_environment

        _write_json(root / "software-environment.json", benchmark_environment(external_tools=versions))
        materials = (_execute_control(root, original, verified, retained_build) if parent_start
                     else _execute_start(root, original, verified, retained_build))
        populations = {name: _build_record(root, material) for name, material in materials.items()}
        if __package__:
            from .onesar_t05_native_population import compare_native_population_materials
        else:
            from onesar_t05_native_population import compare_native_population_materials

        comparison = (compare_native_population_materials(
            _hydrate_material(root, materials["standalone"]), _hydrate_material(root, materials["phenix"]),
        ) if not parent_start else None)
        _write_json(root / "materials.json", materials)
        _write_json(root / "populations.json", populations)
        _write_json(root / "comparison.json", comparison)
        if parent_start:
            control = _control_observation(root, materials["owned_control"])
            _write_json(root / "control-predictions.json", control)
            if not control["all_predictions_met"]:
                raise DiagnosticError("owned control did not satisfy its expected implementation checks")
        manifest["materials"] = _artifact(root, root / "materials.json")
        manifest["populations"] = _artifact(root, root / "populations.json")
        manifest["comparison"] = _artifact(root, root / "comparison.json")
        if any(value.get("status") != "instrumented_native_membership_consistent" for value in populations.values()):
            raise DiagnosticError("native population membership remains unavailable")
        _source_postflight(before)
        if verify_observer_build(observer_build) != verified:
            raise DiagnosticError("observer build identity changed during diagnostic")
        manifest["helpers_after"] = _source_receipts()
        manifest["complete"] = True
        manifest["artifacts"] = _inventory(root)
        verified_result = replay(root, _candidate_manifest=manifest)
    except BaseException as exc:
        manifest["complete"] = False
        manifest["failure"] = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        final_inventory = _inventory(root)
        if manifest["complete"] and final_inventory != manifest.get("artifacts"):
            manifest["complete"] = False
            manifest["failure"] = {"type": "DiagnosticError", "message": "artifacts changed after final replay"}
        manifest["artifacts"] = final_inventory
        _write_json(root / "manifest.json", manifest)
    if not manifest["complete"]:
        raise DiagnosticError(manifest["failure"]["message"])
    return verified_result


def _worker(role, request_path):
    # EntrySandbox creates the worker's own session.  Direct native children
    # inherit it; this check is an operational guard, not hostile-host proof.
    if os.getpid() != os.getpgrp() or os.getpid() != os.getsid(0):
        raise DiagnosticError("native worker must be launched by its owning session supervisor")
    request = json.loads(Path(request_path).read_text(encoding="ascii"))
    workers = {
        "versions": _version_worker, "standalone": _standalone_worker,
        "phenix-observer": _observer_worker, "control": _control_worker,
    }
    if role not in workers:
        raise DiagnosticError("unsupported worker role")
    workers[role](request)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--output-root")
    parser.add_argument("--observer-build")
    parser.add_argument("--replay")
    parser.add_argument("--owned-control-after-start")
    parser.add_argument("--worker", help=argparse.SUPPRESS)
    parser.add_argument("--request", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        if args.worker:
            if not args.execute or not args.request or args.replay or args.output_root or args.observer_build:
                raise DiagnosticError("worker requires only explicit execution and its request")
            _worker(args.worker, args.request)
            return 0
        if args.replay:
            if args.execute or args.output_root or args.observer_build or args.owned_control_after_start or args.request:
                raise DiagnosticError("offline replay cannot be combined with native execution")
            value = replay(args.replay)
        elif args.execute:
            if not args.output_root or not args.observer_build or args.request:
                raise DiagnosticError("execution requires a fresh output root and verified observer build")
            value = execute(args.output_root, args.observer_build, start_receipt=args.owned_control_after_start)
        else:
            if args.output_root or args.observer_build or args.owned_control_after_start or args.request:
                raise DiagnosticError("native arguments require explicit --execute")
            value = plan()
        print(json.dumps(value, sort_keys=True, indent=2, allow_nan=False))
    except (DiagnosticError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print("T05 diagnostic refused: " + str(exc), file=sys.stderr)
        return 2
    return 0


def _inventory(root):
    result = {}
    for path in sorted(root.rglob("*")):
        if path.name == "manifest.json" and path.parent == root:
            continue
        if path.is_symlink():
            raise DiagnosticError("evidence roots must not contain symlinks")
        if path.is_file():
            reference = _artifact(root, path)
            result[reference["path"]] = reference
    return result


def replay(root, *, _candidate_manifest=None):
    """Recompute from retained bytes; no licensed installation or native calls."""
    root = Path(root).resolve(strict=True)
    manifest = (_candidate_manifest if _candidate_manifest is not None else
                json.loads((root / "manifest.json").read_text(encoding="ascii")))
    if manifest.get("scientific_holds") != SCIENTIFIC_HOLDS:
        raise DiagnosticError("diagnostic manifest changed scientific holds")
    expected = manifest.get("artifacts")
    if not isinstance(expected, dict) or _inventory(root) != expected:
        raise DiagnosticError("retained artifact inventory changed")
    for reference in expected.values():
        _read_artifact(root, reference)
    if not manifest.get("complete"):
        return {
            "complete": False, "status": "retained_failed_diagnostic",
            "failure": manifest.get("failure"), "artifacts_verified": len(expected),
            "scientific_holds": dict(SCIENTIFIC_HOLDS),
        }
    materials = json.loads(_read_artifact(root, manifest["materials"]).decode("ascii"))
    subject = manifest.get("subject")
    if subject == "archived_1sar_START":
        if manifest.get("parent_start_manifest") is not None:
            raise DiagnosticError("START diagnostic cannot depend on another parent diagnostic")
        for role in ("versions", "standalone", "phenix-stock", "phenix-observer"):
            _assert_owned_receipt(json.loads((root / (role + "-process.json")).read_text(encoding="ascii")))
        if set(materials) != {"standalone", "phenix"}:
            raise DiagnosticError("START evidence must contain both producer populations")
        for value in materials.values():
            if value.get("synthetic") is not False or _sha(_read_artifact(root, value["original_pdb"])) != START_SHA256:
                raise DiagnosticError("START material is synthetic or bound to another input")
    elif subject == "owned_three_oxygen_water_control":
        _replay_control_parent(root, manifest)
        for role in ("versions", "control"):
            _assert_owned_receipt(json.loads((root / (role + "-process.json")).read_text(encoding="ascii")))
        if set(materials) != {"owned_control"}:
            raise DiagnosticError("owned control population is missing")
        value = materials["owned_control"]
        if value.get("synthetic") is not True or _read_artifact(root, value["original_pdb"]) != _control_bytes():
            raise DiagnosticError("owned control material differs from its specification")
    else:
        raise DiagnosticError("unsupported retained diagnostic subject")
    populations = {name: _build_record(root, material) for name, material in materials.items()}
    retained = json.loads(_read_artifact(root, manifest["populations"]).decode("ascii"))
    if populations != retained:
        raise DiagnosticError("retained population records do not reproduce")
    if any(value.get("status") != "instrumented_native_membership_consistent" for value in populations.values()):
        raise DiagnosticError("complete diagnostic has unavailable native membership")
    _replay_native_joins(root, manifest, materials)
    _replay_versions(root, manifest, materials)
    if __package__:
        from .onesar_t05_native_population import compare_native_population_materials
    else:
        from onesar_t05_native_population import compare_native_population_materials

    comparison = None
    if set(materials) == {"standalone", "phenix"}:
        comparison = compare_native_population_materials(
            _hydrate_material(root, materials["standalone"]),
            _hydrate_material(root, materials["phenix"]),
        )
    if comparison != json.loads(_read_artifact(root, manifest["comparison"]).decode("ascii")):
        raise DiagnosticError("retained diagnostic comparison does not reproduce")
    if subject == "archived_1sar_START":
        _replay_printable(root, materials["phenix"], manifest)
    else:
        control = _control_observation(root, materials["owned_control"])
        if (not control["all_predictions_met"]
                or control != json.loads((root / "control-predictions.json").read_text(encoding="ascii"))):
            raise DiagnosticError("owned control inventory predictions do not replay")
    return {
        "complete": True, "status": "retained_instrumented_diagnostic_replayed",
        "subject": manifest["subject"], "artifacts_verified": len(expected),
        "populations": populations, "comparison": comparison,
        "scientific_holds": dict(SCIENTIFIC_HOLDS),
    }


def _replay_printable(root, material, manifest=None):
    if __package__:
        from .onesar_probe_observer import parse_observer_trace
    else:
        from onesar_probe_observer import parse_observer_trace

    pair = json.loads((root / "phenix-printable-pair.json").read_text(encoding="ascii"))
    if manifest is None:
        manifest = json.loads((root / "manifest.json").read_text(encoding="ascii"))
    captured = json.loads((root / "phenix-stock/capture.json").read_text(encoding="ascii"))
    actual_stock = [call for call in captured["calls"] if call.get("role") == "printable"]
    if len(actual_stock) != 1 or captured.get("complete") is not True:
        raise DiagnosticError("actual printable stock capture is unavailable")
    actual_pair = json.loads((root / "phenix-observer/worker-result.json").read_text(encoding="ascii"))["printable"]
    recorded_root = Path(manifest["recorded_root"])
    _join_native_call(root, recorded_root, pair["stock"], actual_stock[0], material["prepared_pdb"])
    for role in ("stock", "observer"):
        _join_native_call(root, recorded_root, pair[role], actual_pair[role], material["prepared_pdb"])
    stock, observer = (_hydrate_call(root, pair[role]) for role in ("stock", "observer"))
    primary = _hydrate_material(root, material)["contact"]
    for role, call in (("stock", stock), ("observer", observer)):
        expected = [value for value in primary[role]["argv"] if value != "-NOVDWOUT"]
        if (call["argv"] != expected or call["executable"] != primary[role]["executable"]
                or call["returncode"] != 0 or call["input_bytes"] != primary[role]["input_bytes"]):
            raise DiagnosticError("printable call does not match its separately captured primary context")
    if stock["stdout"] != observer["stdout"]:
        raise DiagnosticError("printable stock/observer bytes differ")
    if parse_observer_trace(observer["trace"]) != parse_observer_trace(primary["observer"]["trace"]):
        raise DiagnosticError("printable observer populations differ from primary")


def _replay_transport_receipts(root, manifest, materials, build):
    """Join retained requests, launched argv, and original result JSON offline.

    Paths identify the recorded run; none are reopened outside its portable
    retained root. These joins do not attest an interpreter or installed image.
    """
    recorded_root = Path(manifest["recorded_root"])

    def record(relative):
        try:
            value = json.loads((root / relative).read_text(encoding="ascii"))
        except (OSError, ValueError) as error:
            raise DiagnosticError("retained transport receipt is unavailable: " + relative) from error
        if not isinstance(value, dict):
            raise DiagnosticError("retained transport receipt is not an object: " + relative)
        return value

    def expect(relative, expected):
        # JSON type identity matters: false is not an observed integer status0.
        if json.dumps(record(relative), sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise DiagnosticError("retained transport receipt contradicts its joined record: " + relative)

    live = record("observer-build/live-file-verification.json")
    build_raw = (root / "observer-build/build.json").read_bytes()
    receipt_identity = live.get("receipt_identity", {})
    binary = live.get("binary", {})
    if (json.dumps(live.get("receipt"), sort_keys=True) != json.dumps(build, sort_keys=True)
            or not isinstance(receipt_identity, dict)
            or receipt_identity.get("sha256") != _sha(build_raw)
            or receipt_identity.get("bytes") != len(build_raw)):
        raise DiagnosticError("retained observer verification does not bind the build receipt")
    if (not isinstance(binary, dict)
            or set(binary) != {"path", "resolved_path", "sha256", "bytes"}
            or binary.get("path") != build["executable"]["path"]
            or binary.get("sha256") != build["executable"]["sha256"]
            or type(binary.get("bytes")) is not int or binary["bytes"] <= 0
            or not isinstance(binary.get("resolved_path"), str) or not binary["resolved_path"]):
        raise DiagnosticError("retained observer binary identity differs from the build")

    def observer_identity(call):
        if json.dumps(call.get("executable"), sort_keys=True) != json.dumps(binary, sort_keys=True):
            raise DiagnosticError("actual observer call differs from its retained full binary identity")

    if set(materials) == {"standalone", "phenix"}:
        is_start = True
        material = materials["standalone"]
        worker_roles = ("versions", "standalone", "phenix-observer")
    elif set(materials) == {"owned_control"}:
        is_start = False
        material = materials["owned_control"]
        worker_roles = ("versions", "control")
    else:
        raise DiagnosticError("retained transport material roles differ")
    original = _read_artifact(root, material["original_pdb"])
    model_path = str(recorded_root / "original.pdb")
    environment = record("software-environment.json")
    try:
        python = environment["python"]["executable"]
        helper = manifest["helpers_before"]["scripts/onesar_t05_diagnostic.py"]["path"]
    except (KeyError, TypeError) as error:
        raise DiagnosticError("retained Python/helper launch identity is unavailable") from error
    if not isinstance(python, str) or not python or not isinstance(helper, str) or not helper:
        raise DiagnosticError("retained Python/helper launch identity is invalid")
    for role in worker_roles:
        expected_argv = [python, helper, "--execute", "--worker", role,
                         "--request", str(recorded_root / (role + "-request.json"))]
        if record(role + "-process.json").get("arguments") != expected_argv:
            raise DiagnosticError("retained worker launch contradicts its role/request: " + role)
    expect("versions-request.json", {
        "kind": "start" if is_start else "control",
        "output_root": str(recorded_root / "versions"),
    })
    worker = "standalone" if is_start else "control"
    expect(worker + "-request.json", {
        "model": model_path, "model_sha256": _sha(original),
        "observer": binary, "output_root": str(recorded_root / worker),
    })
    actual = record(worker + "/worker-result.json")
    observer_identity(actual["contact"]["observer"])
    observer_identity(actual["count"]["observer"])
    if is_start:
        expect("standalone/transport-reduce/result.json", actual["preparation"])
        expect("standalone/transport-stock-contact/result.json", actual["contact"]["stock"])
    else:
        expect("control/stock-contact/result.json", actual["contact"]["stock"])
    for relative, expected in (
        ("observer-contact", actual["contact"]["observer"]),
        ("stock-count", actual["count"]["stock"]),
        ("observer-count", actual["count"]["observer"]),
    ):
        expect(worker + "/" + relative + "/result.json", expected)
    if not is_start:
        return

    captured = record("phenix-stock/capture.json")
    observer = record("phenix-observer/worker-result.json")
    version = record("versions/versions.json")["phenix"]["version_probe"]
    prefix = version["configured_prefix"]
    expect("phenix-stock-request.json", {
        "schema_version": 1, "input_path": model_path, "input_sha256": _sha(original),
        "output_root": str(recorded_root / "phenix-stock"), "phenix_prefix": prefix,
        "expected_sources": {name: identity["sha256"]
                             for name, identity in captured["sources_before"].items()},
    })
    expect("phenix-observer-request.json", {
        "capture_root": str(recorded_root / "phenix-stock"),
        "observer": binary, "output_root": str(recorded_root / "phenix-observer"),
    })
    capture_helper = manifest["helpers_before"]["scripts/onesar_t05_phenix_capture.py"]["path"]
    expected_argv = [str(Path(prefix) / "phenix_bin" / "phenix.python"), capture_helper,
                     "--request", str(recorded_root / "phenix-stock-request.json")]
    if record("phenix-stock-process.json").get("arguments") != expected_argv:
        raise DiagnosticError("retained PHENIX launch contradicts its request/helper")
    roles = ("trim", "build", "primary", "printable", "count")
    if [call.get("role") for call in captured["calls"]] != list(roles):
        raise DiagnosticError("retained PHENIX original call roles differ")
    for index, call in enumerate(captured["calls"], 1):
        role = call["role"]
        expect("phenix-stock/%02d-%s/result.json" % (index, role), call)
        if role in {"primary", "printable", "count"}:
            observer_identity(observer[role]["observer"])
            if json.dumps(observer[role]["stock"], sort_keys=True) != json.dumps(call, sort_keys=True):
                raise DiagnosticError("PHENIX observer aggregate contradicts the stock original: " + role)
            expect("phenix-observer/observer-" + role + "/result.json",
                   observer[role]["observer"])


def _replay_native_joins(root, manifest, materials):
    """Join material calls to the retained transport, input and build receipts."""
    recorded_root = Path(manifest["recorded_root"])
    build_raw = (root / "observer-build/build.json").read_bytes()
    build = json.loads(build_raw.decode("ascii"))
    _validate_observer_build_receipt(build, root / "observer-build")
    _replay_transport_receipts(root, manifest, materials, build)

    for name, material in materials.items():
        if name == "standalone":
            actual = json.loads((root / "standalone/worker-result.json").read_text(encoding="ascii"))
            pairs = {role: actual[role] for role in ("contact", "count")}
            preparation = actual["preparation_argv"]
        elif name == "phenix":
            actual = json.loads((root / "phenix-observer/worker-result.json").read_text(encoding="ascii"))
            pairs = {"contact": actual["primary"], "count": actual["count"]}
            captured = json.loads((root / "phenix-stock/capture.json").read_text(encoding="ascii"))
            if (captured.get("complete") is not True or captured["sources_before"] != captured["sources_after"]
                    or captured["input"]["sha256"] != START_SHA256):
                raise DiagnosticError("retained PHENIX source/input postflight differs")
            preparation = [call["argv"] for call in captured["calls"][:2]]
            for material_role, native_role in (("contact", "primary"), ("count", "count")):
                native_calls = [call for call in captured["calls"] if call.get("role") == native_role]
                if len(native_calls) != 1:
                    raise DiagnosticError("authoritative PHENIX native role is missing or duplicated")
                _join_native_call(root, recorded_root, material[material_role]["stock"], native_calls[0], material["prepared_pdb"])
        else:
            pairs = json.loads((root / "control/worker-result.json").read_text(encoding="ascii"))
            preparation = []
        if material["identities"]["preparation_argv"] != preparation:
            raise DiagnosticError("material preparation argv differs from actual transport")
        if name == "standalone":
            _replay_standalone_preparation(root, recorded_root, manifest, material, actual)
        elif name == "phenix":
            _replay_phenix_preparation(root, recorded_root, material, captured, build)
        artifacts = material["identities"]["artifacts"]
        if (artifacts["observer_build_receipt"]["sha256"] != _sha(build_raw)
                or artifacts["observer_source"]["sha256"] != build["observer_include_sha256"]
                or artifacts["probe_source_manifest"]["sha256"] != build["source_manifest_sha256"]):
            raise DiagnosticError("material source/build identities differ from retained observer build")
        for role in ("contact", "count"):
            for producer in ("stock", "observer"):
                call = material[role][producer]
                _join_native_call(root, recorded_root, call, pairs[role][producer], material["prepared_pdb"])
                if producer == "observer" and call["executable"]["sha256"] != build["executable"]["sha256"]:
                    raise DiagnosticError("observer call executable differs from retained build")


def _native_bytes(root, recorded_root, identity):
    try:
        relative = Path(identity["path"]).relative_to(recorded_root).as_posix()
    except ValueError as exc:
        raise DiagnosticError("native evidence path escapes its recorded root") from exc
    return _read_artifact(root, {
        "path": relative, "sha256": identity["sha256"],
        "bytes": identity.get("bytes", identity.get("size_bytes")),
    })


def _replay_standalone_preparation(root, recorded_root, manifest, material, actual):
    preparation = actual["preparation"]
    if preparation.get("complete") is not True or preparation.get("returncode") != 0:
        raise DiagnosticError("standalone preparation was not successful")
    _require_no_native_error(_native_bytes(root, recorded_root, preparation["stderr"]))
    for field in ("input", "executable", "dictionary"):
        if preparation[field] != preparation[field + "_after"]:
            raise DiagnosticError("standalone preparation identity changed")
    original = _read_artifact(root, material["original_pdb"])
    prepared = _read_artifact(root, material["prepared_pdb"])
    original_path = str(recorded_root / "original.pdb")
    if any(preparation["input"][field] != original_path for field in ("path", "resolved_path")):
        raise DiagnosticError("standalone preparation original path differs from the recorded request")
    if (preparation["input"]["sha256"] != _sha(original)
            or preparation["input"]["bytes"] != len(original)
            or _native_bytes(root, recorded_root, preparation["stdout"]) != prepared):
        raise DiagnosticError("standalone preparation input/output derivation differs")
    if _native_bytes(root, recorded_root, actual["cached_reduce_output"]) != prepared:
        raise DiagnosticError("short prepared copy differs from retained cached Reduce output")
    expected_argv = [preparation["executable"]["path"], "-quiet", "-build", "-DB",
                     preparation["dictionary"]["path"], preparation["input"]["path"]]
    if preparation["argv"] != expected_argv or actual["preparation_argv"] != [expected_argv]:
        raise DiagnosticError("standalone preparation argv differs from captured identities")
    artifacts = material["identities"]["artifacts"]
    for role, identity in (("preparation_executable", preparation["executable"]),
                           ("preparation_dictionary", preparation["dictionary"])):
        if artifacts[role] != _source_identity(identity):
            raise DiagnosticError("material preparation identity differs from captured receipt")
    for field, helper in (("producer_source", "scripts/bench_t05_clashscore_h.py"),
                          ("preparation_helper_source", "scripts/standalone_reduce.py")):
        source = actual[field]
        if source["before"] != source["after"] or source["before"] != manifest["helpers_before"][helper]:
            raise DiagnosticError("captured standalone source identity differs")
    if artifacts["producer_source"] != _source_identity(actual["producer_source"]["before"]):
        raise DiagnosticError("material producer source differs from captured source")


def _replay_phenix_preparation(root, recorded_root, material, captured, build):
    if __package__:
        from .onesar_t05_phenix_capture import SITE_PACKAGES, stdin_bytes
    else:
        from onesar_t05_phenix_capture import SITE_PACKAGES, stdin_bytes

    calls = captured["calls"]
    if [call["role"] for call in calls] != ["trim", "build", "primary", "printable", "count"]:
        raise DiagnosticError("PHENIX actual call inventory differs")
    trim, hydrogen = calls[:2]
    if any(call.get("complete") is not True for call in calls) or any(
        call.get("return_code") != 0 for call in calls[1:]
    ):
        raise DiagnosticError("PHENIX preparation/contact call was unsuccessful")
    if any(
        type(call.get("caller_return_code", 0)) is not int
        or call.get("caller_return_code", 0) != 0
        or "completion_interpretation" in call for call in calls[1:]
    ):
        raise DiagnosticError("non-trim PHENIX caller completion differs from native success")
    original = _read_artifact(root, material["original_pdb"])
    if captured["input"]["sha256"] != _sha(original) or captured["input"]["size_bytes"] != len(original):
        raise DiagnosticError("PHENIX original input capture differs")
    original_path = str(recorded_root / "original.pdb")
    if any(captured["input"][field] != original_path for field in ("path", "resolved_path")):
        raise DiagnosticError("PHENIX original input path differs from the recorded request")
    # The source-pinned vendor serializes a detached hierarchy before trim;
    # those retained bytes are deliberately not equated to archive formatting.
    trim_input = _native_bytes(root, recorded_root, trim["stdin"])
    trim_output = _native_bytes(root, recorded_root, trim["stdout"])
    if __package__:
        from .onesar_t05_phenix_capture import CaptureError, interpret_trim_completion
    else:
        from onesar_t05_phenix_capture import CaptureError, interpret_trim_completion

    try:
        interpretation = interpret_trim_completion(
            role="trim", argv=trim["argv"], native_return_code=trim["return_code"],
            stdin=trim_input, stdout=trim_output,
            stderr=_native_bytes(root, recorded_root, trim["stderr"]),
            original_pdb=original, executable=trim["executable"],
            dictionary=trim["dictionary"], sources=captured["sources_before"],
        )
    except CaptureError as error:
        raise DiagnosticError("PHENIX trim completion interpretation failed") from error
    if interpretation != trim.get("completion_interpretation"):
        raise DiagnosticError("PHENIX trim completion receipt differs from retained bytes")
    if trim.get("caller_return_code", trim["return_code"]) != 0:
        raise DiagnosticError("PHENIX trim caller completion is unsuccessful")
    build_input = _native_bytes(root, recorded_root, hydrogen["stdin"])
    if build_input != stdin_bytes(trim_output.decode("ascii").splitlines()):
        raise DiagnosticError("PHENIX trim-to-build stdin transformation differs")
    build_output = _native_bytes(root, recorded_root, hydrogen["stdout"])
    expected_prepared = "\n".join(build_output.decode("ascii").splitlines()).encode("ascii")
    if _read_artifact(root, material["prepared_pdb"]) != expected_prepared:
        raise DiagnosticError("PHENIX build-to-Probe string transformation differs")
    identities = captured["native_identities"]
    for call in (trim, hydrogen):
        _require_no_native_error(_native_bytes(root, recorded_root, call["stderr"]))
        if call["executable"] != identities["reduce"] or call["dictionary"] != identities["dictionary"]:
            raise DiagnosticError("PHENIX preparation identity differs between captured calls")
    for call, options in (
        (trim, ["-quiet", "-trim", "-"]),
        (hydrogen, ["-oh", "-his", "-flip", "-keep", "-allalt", "-limit120", "-pen9999", "-"]),
    ):
        expected = [identities["reduce"]["path"], "-DB", identities["dictionary"]["path"], "-ALLALT", *options]
        if call["argv"] != expected:
            raise DiagnosticError("effective PHENIX Reduce argv differs from captured identities or supported policy")
    artifacts = material["identities"]["artifacts"]
    for role, identity in (("preparation_executable", identities["reduce"]),
                           ("preparation_dictionary", identities["dictionary"]),
                           ("producer_source", captured["sources_before"][SITE_PACKAGES + "mmtbx/validation/clashscore.py"])):
        if artifacts[role] != _source_identity(identity):
            raise DiagnosticError("material PHENIX identity differs from captured receipt")
    pinned = _pinned_probe_sources()
    if build.get("source_manifest_sha256") != SOURCE_MANIFEST_SHA256 or build.get("source_sha256") != pinned:
        raise DiagnosticError("retained observer build omits or changes the pinned source closure")
    for name, digest in pinned.items():
        source = captured["sources_before"][SITE_PACKAGES + "probe/" + name]
        if source["sha256"] != digest:
            raise DiagnosticError("captured PHENIX Probe source differs from observer build closure")


def _join_native_call(root, recorded_root, call, native, prepared):
    if call["argv"] != native["argv"] or call["returncode"] != native.get("returncode", native.get("return_code")):
        raise DiagnosticError("material invocation differs from actual retained transport")
    if call["executable"] != _source_identity(native["executable"]) or native.get("complete") is not True:
        raise DiagnosticError("material executable or transport completion differs")
    stdin_mode = call["argv"][-1] == "-"
    actual_input = native.get("stdin" if stdin_mode else "input")
    if not isinstance(actual_input, dict):
        raise DiagnosticError("actual native input receipt is missing")
    if not stdin_mode and actual_input["path"] != call["argv"][-1]:
        raise DiagnosticError("native file input path differs from its effective argv")
    if not stdin_mode and actual_input["path"] != str(recorded_root / prepared["path"]):
        raise DiagnosticError("native file input is not the retained prepared artifact")
    if native.get("input_mode", "stdin" if stdin_mode else "argv_file") != ("stdin" if stdin_mode else "argv_file"):
        raise DiagnosticError("native input mode differs from its effective argv")
    actual_bytes = _native_bytes(root, recorded_root, actual_input)
    prepared_bytes = _read_artifact(root, prepared)
    if actual_input["sha256"] != prepared["sha256"] or actual_bytes != prepared_bytes:
        raise DiagnosticError("material input differs from the actual native input")
    if stdin_mode and "stdin_sha256" in native and native["stdin_sha256"] != actual_input["sha256"]:
        raise DiagnosticError("native stdin digest differs from the opened input")
    for field in ("stdout", "stderr", "trace"):
        if field not in call:
            continue
        value = native[field]
        try:
            relative = Path(value["path"]).relative_to(recorded_root).as_posix()
        except ValueError as exc:
            raise DiagnosticError("native receipt artifact escaped its recorded root") from exc
        if call[field] != {"path": relative, "sha256": value["sha256"],
                           "bytes": value.get("bytes", value.get("size_bytes"))}:
            raise DiagnosticError("material raw artifact differs from actual native receipt")
        _read_artifact(root, call[field])
    _require_no_native_error(_native_bytes(root, recorded_root, native["stderr"]))


def _require_no_native_error(raw):
    if __package__:
        from .onesar_t05_phenix_capture import _ERROR_TEXT
    else:
        from onesar_t05_phenix_capture import _ERROR_TEXT

    if _ERROR_TEXT.search(raw.decode("ascii")):
        raise DiagnosticError("retained native stderr reports an error")


def _retain_parent_start(root, parent_root):
    parent_manifest = json.loads((parent_root / "manifest.json").read_text(encoding="ascii"))
    if parent_manifest.get("subject") != "archived_1sar_START" or not replay(parent_root)["complete"]:
        raise DiagnosticError("owned control requires complete START evidence")
    destination = root / "parent-start"
    destination.mkdir()
    for reference in parent_manifest["artifacts"].values():
        raw = _read_artifact(parent_root, reference)
        path = destination / reference["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        _write(path, raw)
    _write(destination / "manifest.json", (parent_root / "manifest.json").read_bytes())
    if not replay(destination)["complete"]:
        raise DiagnosticError("retained START prerequisite does not replay")
    return _artifact(root, destination / "manifest.json")


def _replay_control_parent(root, manifest):
    reference = manifest.get("parent_start_manifest")
    if not isinstance(reference, dict) or reference.get("path") != "parent-start/manifest.json":
        raise DiagnosticError("owned control lacks portable START prerequisite evidence")
    raw = _read_artifact(root, reference)
    parent_manifest = json.loads(raw.decode("ascii"))
    if parent_manifest.get("subject") != "archived_1sar_START" or parent_manifest.get("complete") is not True:
        raise DiagnosticError("control prerequisite is failed, unrelated or cyclic")
    parent_root = root / "parent-start"
    parent = replay(parent_root)
    if not parent["complete"] or parent["subject"] != "archived_1sar_START":
        raise DiagnosticError("control START prerequisite did not replay")
    if (root / "observer-build/build.json").read_bytes() != (parent_root / "observer-build/build.json").read_bytes():
        raise DiagnosticError("control observer build differs from START prerequisite")
    current_versions = json.loads((root / "versions/versions.json").read_text(encoding="ascii"))
    parent_versions = json.loads((parent_root / "versions/versions.json").read_text(encoding="ascii"))
    if current_versions["probe"]["executable"] != parent_versions["probe"]["executable"]:
        raise DiagnosticError("control stock Probe differs from START prerequisite")


def _replay_versions(root, manifest, materials):
    if __package__:
        from . import refinement_cache
    else:
        import refinement_cache
    if __package__:
        from . import toolchain
    else:
        import toolchain

    versions = json.loads((root / "versions/versions.json").read_text(encoding="ascii"))
    control = manifest["subject"] == "owned_three_oxygen_water_control"
    if set(versions) != ({"probe"} if control else {"phenix", "reduce", "probe"}):
        raise DiagnosticError("retained scoped version inventory is incomplete or unrelated")
    expected_versions = {"reduce": ("reduce.4.16.250520", 2), "probe": ("probe.2.26.021123", 0)}
    material = materials["owned_control" if control else "standalone"]
    for name in (("probe",) if control else ("reduce", "probe")):
        version = versions[name]
        executable = version["executable"]
        stdout = (root / "versions" / (name + ".stdout")).read_bytes()
        stderr = (root / "versions" / (name + ".stderr")).read_bytes()
        expected_banner, expected_status = expected_versions[name]
        if (version.get("returncode") != expected_status or version.get("version_operation_only") is not True
                or version.get("stdout_sha256") != _sha(stdout) or version.get("stderr_sha256") != _sha(stderr)
                or (stdout + stderr).decode("utf-8").strip() != expected_banner
                or version.get("argv") != [executable["resolved_path"], "-version"]
                or not isinstance(executable.get("path"), str) or not executable["path"]):
            raise DiagnosticError("retained native version output/status/identity differs")
        measured_pin = {"path": executable["resolved_path"], "sha256": executable["sha256"], "bytes": executable["bytes"]}
        if name == "reduce":
            if material["identities"]["artifacts"]["preparation_executable"] != measured_pin:
                raise DiagnosticError("Reduce version identity differs from actual preparation")
        else:
            for role in ("contact", "count"):
                if material[role]["stock"]["executable"] != measured_pin:
                    raise DiagnosticError("Probe version identity differs from actual native call")
    software = json.loads((root / "software-environment.json").read_text(encoding="ascii"))
    if software["external_tools"] != versions:
        raise DiagnosticError("software environment does not match retained scoped versions")
    if not control:
        evidence = versions["phenix"]
        if evidence.get("parsed_build") != toolchain.PHENIX_VERSION or not refinement_cache._build_is_measured(evidence):
            raise DiagnosticError("retained PHENIX build is not measured and consistent")
        capture = json.loads((root / "phenix-stock/capture.json").read_text(encoding="ascii"))
        request = json.loads((root / "phenix-stock-request.json").read_text(encoding="ascii"))
        probe = evidence["version_probe"]
        if probe["resolved_prefix"] != capture["phenix_prefix"] or probe["configured_prefix"] != request["phenix_prefix"]:
            raise DiagnosticError("measured PHENIX prefix differs from actual capture")
        for key, prefix in (("resolved_path", probe["resolved_prefix"]),
                            ("setup_resolved_path", probe["resolved_prefix"]),
                            ("configured_path", probe["configured_prefix"]),
                            ("setup_configured_path", probe["configured_prefix"])):
            path = Path(probe[key])
            if not path.is_absolute() or ".." in path.parts:
                raise DiagnosticError("retained PHENIX version path is not canonical")
            try:
                path.relative_to(Path(prefix))
            except ValueError as exc:
                raise DiagnosticError("retained PHENIX version path escapes capture prefix") from exc


if __name__ == "__main__":
    raise SystemExit(main())
