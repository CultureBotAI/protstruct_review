"""Opt-in, directly owned Reduce/Probe transport for one diagnostic request.

The public entry point is the capture() context manager. It requires a parent
pin for the exact request. The caller supplies reviewed executable identities.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import shlex
import stat
import subprocess
import time

from entry_sandbox import EntrySandbox, _CLEANUP_REAP_TIMEOUT
from onesar_probe_observer import _plain_path
from onesar_t05_phenix_capture import CapturedResult, _ERROR_TEXT, stdin_bytes
import toolchain


class Refusal(ValueError):
    """The request or its diagnostic evidence is incomplete."""


def _require(condition, message):
    if not condition:
        raise Refusal(message)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _json(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("ascii")


def _write(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)


def _read(path):
    fd = os.open(_plain_path(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        return _snapshot(stream)


def _snapshot(stream):
    # An unresolved group may still have a writer. Read at most the initial
    # regular-file size plus one even when collecting partial failure evidence.
    fd = stream.fileno()
    before = os.fstat(fd)
    _require(stat.S_ISREG(before.st_mode), "regular file required")
    stream.seek(0)
    raw = stream.read(before.st_size + 1)
    _require(len(raw) == before.st_size and _file_stat(before) == _file_stat(os.fstat(fd)),
             "file changed while reading")
    return raw


def _check_path(path, *, check_symlinks):
    _require(isinstance(path, Path) and path.is_absolute(), "expected an absolute path")
    _require(".." not in path.parts and "\0" not in str(path), "invalid request path")
    if check_symlinks:
        _plain_path(path)


def _native_image(raw):
    # Linux ELF, Mach-O and universal Mach-O. Trust the reviewed image digest
    # for its behavior. A file signature alone cannot identify a tool.
    return raw[:4] in (
        b"\x7fELF", b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe",
        b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe",
        b"\xbe\xba\xfe\xca", b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca",
    )


@dataclass(frozen=True)
class FilePin:
    path: Path
    sha256: str

    def record(self, *, check_symlinks=True):
        _check_path(self.path, check_symlinks=check_symlinks)
        _require(re.fullmatch("[0-9a-f]{64}", self.sha256), "invalid SHA-256 pin")
        return {"path": str(self.path), "sha256": self.sha256}

    def read(self, *, executable=False):
        raw = _read(self.path)
        _require(raw and _sha(raw) == self.sha256, f"file identity mismatch for {self.path}")
        if executable:
            _require(os.access(self.path, os.X_OK) and _native_image(raw),
                     "a pinned directly invoked native image is required")
        return raw


@dataclass(frozen=True)
class Request:
    """One ordered route. PHENIX input pins the serialized trim stdin."""

    destination: Path
    route: str
    reduce: FilePin | None = None
    dictionary: FilePin | None = None
    input: FilePin | None = None
    probe: FilePin | None = None
    preparation_receipt: FilePin | None = None
    occupancy: int = 1
    do_flips: bool = False
    timeout: float = 200
    terminate_grace: float = 1

    def record(self, *, check_symlinks=True):
        _check_path(self.destination, check_symlinks=check_symlinks)
        _require(self.route in {"standalone", "phenix", "observer", "shared-h", "reduce-version", "probe-version"},
                 "unsupported native route")
        for value, maximum in ((self.timeout, 3600), (self.terminate_grace, 5)):
            _require(type(value) in (int, float) and math.isfinite(value) and 0 < value <= maximum,
                     "wait bound outside the supported range")
        _require(type(self.occupancy) is int and 0 <= self.occupancy <= 100, "invalid occupancy")
        _require(type(self.do_flips) is bool and (self.route == "phenix" or not self.do_flips),
                 "flip option applies only to PHENIX-style preparation")
        pins = {name: pin.record(check_symlinks=check_symlinks)
                for name in ("reduce", "dictionary", "input", "probe", "preparation_receipt")
                if (pin := getattr(self, name)) is not None}
        _require(("preparation_receipt" in pins) == (self.route == "shared-h"),
                 "a shared-H request requires its completed preparation receipt")
        calls = {}
        bindings = {}
        version_banner = None
        if self.route.endswith("-version"):
            name = self.route.removesuffix("-version")
            _require(set(pins) == {name}, "version request needs only the named native executable")
            calls[self.route] = [pins[name]["path"], "-version"]
            version = toolchain.REDUCE_VERSION if name == "reduce" else toolchain.PROBE_VERSION
            version_banner = f"{name}.{version}"
        elif self.route == "shared-h":
            _require(set(pins) == {"input", "probe", "preparation_receipt"},
                     "shared-H scoring requires the pinned build output, receipt and Probe")
        else:
            _require(set(pins) >= {"input", "dictionary", "reduce"}, "missing preparation pins")
            red, db = pins["reduce"]["path"], pins["dictionary"]["path"]
            if self.route == "phenix":
                prefix = [red, "-DB", db, "-ALLALT"]
                calls["trim"] = [*prefix, "-quiet", "-trim", "-"]
                build = ["-oh", "-his", "-flip", "-keep", "-allalt", "-limit120"]
                if not self.do_flips:
                    build.append("-pen9999")
                calls["build"] = [*prefix, *build, "-"]
                bindings.update(trim="exact pinned input on stdin",
                                build="trim stdout as vendor ASCII line-sequence stdin")
            else:
                calls["build"] = [red, "-quiet", "-build", "-DB", db, str(self.destination / "input.bin")]
                bindings["build"] = "exact pinned input as retained file operand, empty stdin"
        if self.probe and self.route != "probe-version":
            _require(self.route != "observer", "observer requests end at diagnosis")
            probe = pins["probe"]["path"]
            target = f"ogt{self.occupancy}"
            source = target + " not water"
            prefix = [probe, "-u", "-q", "-mc", "-het", "-once"]
            calls["primary"] = [*prefix, "-NOVDWOUT", source, target, "-"]
            calls["printable"] = [*prefix, source, target, "-"]
            calls["count"] = [probe, "-q", "-mc", "-het", "-dumpatominfo", source, "-"]
            bindings.update(dict.fromkeys(("primary", "printable", "count"), "exact build stdout on stdin"))
        return {
            "contract": "reduce-native-capture/1", "destination": str(self.destination),
            "route": self.route, "pins": pins, "timeout_seconds": self.timeout,
            "term_grace_seconds": self.terminate_grace, "cleanup_reap_seconds": _CLEANUP_REAP_TIMEOUT,
            "environment": {"LC_ALL": "C"},
            "observer_nonce": "fresh 32 random bytes as lowercase hex" if self.route == "observer" else None,
            "version_banner": version_banner,
            "calls": [{"role": role, "argv": argv, "input_binding": bindings.get(role, "empty stdin"),
                       "expected_native_status": 2 if role == "reduce-version" else 0}
                      for role, argv in calls.items()],
        }

    def sha256(self):
        return _sha(_json(self.record()))


def _dispatch_reduce(executable, dictionary, parameters, call):
    """Adapt the vendor's in-process expansion and discarded native return."""
    call([executable, "-DB", dictionary, "-ALLALT", *parameters])


def _file_stat(info):
    return {"device": info.st_dev, "inode": info.st_ino, "bytes": info.st_size,
            "mtime_ns": info.st_mtime_ns, "ctime_ns": info.st_ctime_ns}


def _descriptor_receipt(handle, path):
    observed = _file_stat(os.fstat(handle.fileno()))
    try:
        raw = _snapshot(handle)
        observed["sha256"] = _sha(raw)
        try:
            named = _file_stat(path.lstat())
        except FileNotFoundError:
            named = {}
        if any(observed[k] != named.get(k) for k in ("device", "inode")):
            recovered = path.with_name("descriptor-" + path.name)
            _write(recovered, raw)
            observed["recovered_stream"] = recovered.name
    except (OSError, ValueError) as error:
        observed["error"] = str(error)
    return observed


def _owned_wait(argv, cwd, env, directory, request, wait):
    """Regular-file streams keep child pipe lifetime out of the wait bound."""
    with (directory / "stdin.bin").open("rb") as source, \
            (directory / "stdout.bin").open("x+b") as stdout, \
            (directory / "stderr.bin").open("x+b") as stderr:
        started = time.monotonic()
        process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=source, stdout=stdout,
                                   stderr=stderr, shell=False, start_new_session=True)
        try:
            wait.update(pid=process.pid, pgid=process.pid, sid=process.pid,
                        started_monotonic=started, deadline_monotonic=started + request.timeout, timed_out=False)
            try:
                remaining = max(0.0, wait["deadline_monotonic"] - time.monotonic())
                wait["leader_returncode_before_cleanup"] = process.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                wait["timed_out"] = True
        finally:
            try:
                wait["cleanup"] = EntrySandbox._terminate_group(process, process.pid, request.terminate_grace)
            except BaseException as error:
                wait["cleanup"] = getattr(error, "cleanup_record", {"group_absent_verified": False})
                raise
            finally:
                wait.update(returncode=process.returncode, elapsed_seconds=time.monotonic() - started,
                            stdin_offset=source.tell())
                wait["stream_files"] = {name: _descriptor_receipt(handle, directory / name) for name, handle in
                                        (("stdin.bin", source), ("stdout.bin", stdout), ("stderr.bin", stderr))}
                if process.returncode is not None and process.returncode < 0:
                    wait["signal"] = -process.returncode
    return process.returncode


def _decode_trace(raw, **bindings):
    from reduce_native_observer import decode_trace
    return decode_trace(raw, **bindings)


class _Capture:
    def __init__(self, request, plan, anchor, preparation):
        self.request = request
        self._plan = plan
        self.root = request.destination
        self.anchor = anchor
        self._files = {Path("request.json"): anchor}
        self._index = 0
        self._failure = None
        self._active = True
        self._outputs = {}
        self._preparation = preparation
        self._build_pin = None
        self._completion_pin = None

    def _retain(self, path, raw):
        _write(path, raw)
        self._files[path.relative_to(self.root)] = _sha(raw)

    def _artifact_inventory(self):
        expected = {str(path): digest for path, digest in self._files.items()}
        observed = {}
        missing = []
        errors = {}
        for name in expected:
            try:
                observed[name] = _sha(_read(self.root / name))
            except FileNotFoundError:
                missing.append(name)
            except Exception as error:
                # An inspection failure belongs to this path, even on an already refused attempt.
                errors[name] = f"{type(error).__name__}: {error}"
        return {"expected_artifacts_sha256": expected, "artifacts_sha256": observed,
                "missing_artifacts": missing, "artifact_inspection_errors": errors}

    def _verify(self):
        _require(self.request.record() == self._plan and _sha(_json(self._plan)) == self.anchor,
                 "in-memory plan differs from parent pin")
        for relative, digest in self._files.items():
            _require(_sha(_read(self.root / relative)) == digest, f"retained evidence changed at {relative}")
        for name in self._plan["pins"]:
            getattr(self.request, name).read(executable=name in ("reduce", "probe"))
        if self.request.route == "shared-h":
            _require(isinstance(self._preparation, _Capture), "missing successful preparation")
            source = self._preparation.shared_h_source()
            _require(source == (self.request.input, self.request.preparation_receipt),
                     "shared-H source differs from completed preparation")

    def shared_h_source(self) -> tuple[FilePin, FilePin]:
        """Return exact output and receipt pins after a completed stock preparation."""
        _require(self.request.route in ("standalone", "phenix") and self._completion_pin and self._build_pin,
                 "shared-H scoring requires a completed stock preparation")
        self._verify()
        self._completion_pin.read()
        return self._build_pin, self._completion_pin

    def standalone_build(self):
        """Run only the quiet standalone build against the retained file operand."""
        return self._call("standalone")

    def observe(self):
        """Run the pinned observer on the quiet file-operand build."""
        return self._call("observer")

    def version(self):
        """Retain a separate, role-specific version query and checked banner."""
        return self._call("version")

    def run_reduce_with_timeout(self, stdin_lines, parameters="", **options):
        """Replacement for the imported PHENIX Reduce callable."""
        return self._call("reduce", parameters, stdin_lines, options)

    def fully_buffered(self, command, stdin_lines=None, **options):
        """Replacement for the PHENIX Probe easy_run.fully_buffered callable."""
        return self._call("probe", command, stdin_lines, options)

    def _check_caller(self, boundary, role, argv, command, payload, options):
        if role.endswith("-version"):
            wanted = "version"
        elif role in ("primary", "printable", "count"):
            wanted = "probe"
        else:
            wanted = "reduce" if self.request.route == "phenix" else self.request.route
        _require(boundary == wanted, f"expected {wanted} at native role {role}")
        if boundary in ("reduce", "probe"):
            _require(isinstance(command, str), "expected a vendor argument string")
        if boundary == "reduce":
            defaults = {"file_name": None, "override_auto_timeout_with": None,
                        "join_stdout_stderr": False, "stdout_splitlines": True, "bufsize": -1}
            _require(all(k in defaults and type(v) is type(defaults[k]) and v == defaults[k]
                         for k, v in options.items()), "unsupported Reduce transport options")
            _require(shlex.split(command) == argv[4:], "caller Reduce arguments differ from request")
            bound = (_read(self.root / "input.bin") if role == "trim" else
                     stdin_bytes(self._outputs["trim"].decode("ascii").splitlines()))
            _require(payload == bound, "Reduce stdin differs from the bound preparation bytes")
        elif boundary == "probe":
            _require(not options and shlex.split(command) == argv, "unexpected Probe arguments or options")
            built = _read(self.root / "input.bin") if self.request.route == "shared-h" else self._outputs["build"]
            _require(payload == built, "Probe stdin differs from exact shared-H build output")

    def _diagnose(self, raw, nonce, result, stdout):
        pin = self.request.dictionary
        wait = result["wait"]
        decoded = _decode_trace(raw, nonce=nonce, returncode=wait["returncode"], dictionary_sha256=pin.sha256)
        _require(isinstance(decoded, dict), "missing decoded witness")
        info = pin.path.stat()
        observed = {"path_hex": os.fsencode(pin.path).hex(), "device": info.st_dev,
                    "inode": info.st_ino, "bytes": info.st_size}
        result["launcher_dictionary_stat"] = observed
        expected = {"pid": wait["pid"], "nonce": nonce, "returncode": wait["returncode"],
                    "input_sha256": self.request.input.sha256, "input_bytes": (self.root / "input.bin").stat().st_size,
                    "stdout_sha256": _sha(stdout), "stdout_bytes": len(stdout)}
        dictionary = {**observed, "sha256": pin.sha256}
        for actual, required in ((decoded, expected), (decoded.get("dictionary"), dictionary)):
            _require(isinstance(actual, dict) and all(type(actual.get(k)) is type(v) and actual[k] == v
                                                      for k, v in required.items()),
                     "decoded witness differs from owned child, dictionary or byte streams")
        _json(decoded)
        return decoded

    def _call(self, boundary, command=None, stdin=None, options=None):
        _require(self._active and self._failure is None, "capture is closed or already refused")
        # Single caller, one in-flight invocation. A failure permanently closes
        # the route even if external code catches the exception.
        if self._index >= len(self._plan["calls"]):
            self._failure = "extra native call"
            raise Refusal(self._failure)
        self._failure = "incomplete native invocation"
        expected = self._plan["calls"][self._index]
        role, argv = expected["role"], expected["argv"]
        route = self.request.route
        directory = self.root / f"{self._index + 1:02d}-{role}"
        directory.mkdir(mode=0o700)
        cwd = directory / "work"
        cwd.mkdir(mode=0o700)
        wait = {"returncode": None, "leader_returncode_before_cleanup": None, "cleanup": None}
        result = {"role": role, "request_sha256": self.anchor, "wait": wait, "proposed_argv": [],
                  "observed_dispatcher_exit_status": None, "streams": {}, "complete": False}
        trace = None
        started = False
        try:
            env = dict(self._plan["environment"])
            if route == "observer":
                env["PROTSTRUCT_REDUCE_NONCE"] = secrets.token_hex(32)
            payload = stdin_bytes(stdin) if stdin is not None else b""
            self._retain(directory / "stdin.bin", payload)
            launch = {"request_sha256": self.anchor, "role": role, "expected_argv": argv,
                      "boundary": boundary, "caller_command": command,
                      "caller_options": {k: v if type(v) in (str, int, bool, type(None)) else type(v).__name__
                                         for k, v in (options or {}).items()},
                      "stdin_sha256": _sha(payload), "stdin_representation": type(stdin).__name__,
                      "cwd": str(cwd), "environment": env}
            self._retain(directory / "request.json", _json(launch))
            result["call_request_sha256"] = self._files[(directory / "request.json").relative_to(self.root)]
            self._verify()
            self._check_caller(boundary, role, argv, command, payload, options)

            def native_call(effective):
                nonlocal started
                vector = isinstance(effective, list) and all(isinstance(arg, str) for arg in effective)
                result["proposed_argv"].append(list(effective) if vector else None)
                _require(len(result["proposed_argv"]) == 1 and vector and effective == argv,
                         "missing, duplicate or altered native argument vector")
                _require(not any(cwd.iterdir()), "native child requires an empty private cwd")
                started = True
                result["effective_argv"] = list(effective)
                return _owned_wait(effective, cwd, env, directory, self.request, wait)

            if boundary == "reduce":
                _dispatch_reduce(str(self.request.reduce.path), str(self.request.dictionary.path),
                                 shlex.split(command), native_call)
            else:
                native_call(list(argv))

            _require(len(result["proposed_argv"]) == 1 and started and type(wait["returncode"]) is int,
                     "exactly one native call and wait required")
            cleanup = wait["cleanup"]
            _require(isinstance(cleanup, dict) and cleanup.get("group_absent_verified") is True
                     and cleanup.get("status") == "group_absent"
                     and cleanup.get("pgid") == wait["pgid"] == wait["pid"] == wait["sid"],
                     "owned group absence unverified")
            _require(wait["timed_out"] is False, "native deadline expired")
            _require(cleanup.get("signal_attempts") == [], "descendants remained or signal history unavailable")
            code = wait["returncode"]
            _require(code >= 0 and wait["leader_returncode_before_cleanup"] == code,
                     "signal or missing native leader status")
            _require(wait["stdin_offset"] == len(payload), "native child did not consume the supplied stdin")
            stdout, stderr = self._streams(directory, result)
            for name, data in (("stdin.bin", payload), ("stdout.bin", stdout), ("stderr.bin", stderr)):
                opened = wait["stream_files"][name]
                named = _file_stat((directory / name).lstat())
                _require("error" not in opened and opened.get("sha256") == _sha(data)
                         and all(opened[key] == value for key, value in named.items()),
                         f"retained {name} differs from native descriptor")
            if route == "observer":
                trace = self._trace(cwd, result)
                _require(list(cwd.iterdir()) == [cwd / "reduce-events.tsv"], "unexpected observer work files")
                result["diagnosis"] = self._diagnose(trace, env["PROTSTRUCT_REDUCE_NONCE"], result, stdout)
            response = stdout
            if boundary == "version":
                banner, other = (stderr, stdout) if role == "reduce-version" else (stdout, stderr)
                _require(code == expected["expected_native_status"] and not other
                         and banner.splitlines() == [self._plan["version_banner"].encode("ascii")],
                         "version status or banner mismatch")
                response = banner
            else:
                _require(code == 0, f"native {role} returned {code}")
                _require(not _ERROR_TEXT.search(stderr.decode("ascii")), "native stderr reports an error")
                if role in ("build", "trim"):
                    _require(any(line.startswith((b"ATOM  ", b"HETATM")) for line in stdout.splitlines()),
                             "coordinate output unavailable")
                if role == "count":
                    _require(stdout.strip(), "missing native count")
            self._verify()
            if boundary in ("probe", "reduce"):
                response = CapturedResult(command, code, stdout, stderr)
            if role in ("trim", "build"):
                self._outputs[role] = stdout
            if role == "build":
                self._build_pin = FilePin(directory / "stdout.bin", _sha(stdout))
            result["complete"] = True
        except BaseException as error:
            self._failure = result["refusal"] = f"{type(error).__name__}: {error}"
            if started:
                self._streams(directory, result, partial=True)
                if route == "observer" and trace is None:
                    try:
                        self._trace(cwd, result)
                    except (OSError, ValueError) as trace_error:
                        result["trace_error"] = str(trace_error)
            raise
        finally:
            for opened in wait.get("stream_files", {}).values():
                if "recovered_stream" in opened:
                    relative = (directory / opened["recovered_stream"]).relative_to(self.root)
                    self._files[relative] = opened["sha256"]
            self._retain(directory / "result.json", _json(result))
        self._failure = None
        self._index += 1
        return result["diagnosis"] if route == "observer" else response

    def _streams(self, directory, result, *, partial=False):
        raw = []
        for name in ("stdout.bin", "stderr.bin"):
            path = directory / name
            relative = path.relative_to(self.root)
            opened = result["wait"].get("stream_files", {}).get(name, {})
            if "sha256" in opened:
                self._files[relative] = opened["sha256"]
            if partial and name in result["streams"]:
                continue
            try:
                data = _read(path)
            except (OSError, ValueError) as error:
                if not partial:
                    raise
                result["streams"][name] = {"error": str(error)}
                continue
            digest = _sha(data)
            result["streams"][name] = {"size_bytes": len(data), "sha256": digest}
            self._files.setdefault(relative, digest)
            raw.append(data)
        return raw

    def _trace(self, cwd, result):
        path = cwd / "reduce-events.tsv"
        raw = _read(path)
        digest = _sha(raw)
        self._files[path.relative_to(self.root)] = digest
        result["trace"] = {"path": str(path.relative_to(self.root)), "sha256": digest, "size_bytes": len(raw)}
        return raw


@contextmanager
def capture(request: Request, *, expected_request_sha256: str, preparation: _Capture | None = None):
    """Open a fresh attempt. A successful context exit verifies every call."""
    plan = request.record()
    encoded = _json(plan)
    _require(_sha(encoded) == expected_request_sha256, "parent request pin mismatch")
    root = request.destination
    root.mkdir(mode=0o700)
    session = _Capture(request, plan, expected_request_sha256, preparation)
    summary = {"request_sha256": expected_request_sha256, "complete": False, "scope": "transport only"}
    try:
        _write(root / "request.json", encoded)
        _require(preparation is None or request.route == "shared-h", "unexpected external preparation")
        if request.input is not None:
            session._retain(root / "input.bin", request.input.read())
        session._verify()
        yield session
        _require(session._failure is None, f"capture refused ({session._failure})")
        _require(session._index == len(plan["calls"]), "missing requested native calls")
        session._verify()
        summary.update(session._artifact_inventory())
        _require(summary["artifacts_sha256"] == summary["expected_artifacts_sha256"],
                 "final artifact inventory differs from expected pins")
        summary["complete"] = True
    except BaseException as error:
        summary["refusal"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        session._active = False
        if "artifacts_sha256" not in summary:
            summary.update(session._artifact_inventory())
        raw = _json(summary)
        _write(root / "result.json", raw)
        if summary["complete"]:
            session._completion_pin = FilePin(root / "result.json", _sha(raw))
