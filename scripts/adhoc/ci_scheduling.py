#!/usr/bin/env python3
"""Bounded Stage 3 class scheduling and fail-closed execution receipts."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import signal
import stat
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[2]
MODULE = "test_phenix_stage3_bundle"
HELPER_CLASS = "TestPrimaryRefinerWithinTierIndexHelper"
GROUPS = {
    "A": ["TestStage3NeutralSourcePool", HELPER_CLASS,
          "TestPackagedDedupByteCarrierCodec"],
    "B": ["TestStage3SourceContractAssemblies"],
    "C": ["TestStage3HumanIntegrationAndBundlePackaging",
          "TestRetainedEvaluatorReplayAndDiskControls",
          "TestReadonlyCheckerInventoryAndSymlinkImmutability"],
    "D": ["TestStage3SourceCacheAndDependencyPins"],
}
# Hosted A has room to repeat one cold class setup. The local two-worker
# schedule keeps this class intact. Unlisted methods stay with their class.
HOSTED_METHOD_GROUPS = {
    f"{MODULE}.TestStage3SourceContractAssemblies.test_aggregate_structural_source_bindings": "A",
    f"{MODULE}.TestStage3SourceContractAssemblies.test_aggregate_retained_copy_type_and_headline_bindings": "A",
}
STAGE4_MODULES = {"plots": "test_phenix_stage4_plots", "bundle": "test_phenix_stage4_bundle"}
# Start the portability check early alongside the local bundle (discovery only on CI).
# Give the long render suites the next slots, then fill whichever slot becomes free.
OVERLAP_MODULES = (
    MODULE, "test_phenix_stage3_00_retained_portability",
    STAGE4_MODULES["bundle"], STAGE4_MODULES["plots"],
    "test_phenix_stage3_rsleep", "test_phenix_stage3_human_packets", "test_phenix_stage3_dedup",
)
STAGE4_RENDER_IDS = {
    "plots": [
        "test_phenix_stage4_plots.TestPhenixStage4PlotsSlice1.test_12_d5b1_d5b2_d5b3_d5b4_matplotlib_svg_renderers_and_artists",
        "test_phenix_stage4_plots.TestPhenixStage4PlotsSlice1.test_13_registry_lanes_series_identity_and_presentation_range",
        "test_phenix_stage4_plots.TestPhenixStage4PlotsSlice1.test_14_d5b3_s1_annotation_neighbor_layout",
    ],
    "bundle": ["test_phenix_stage4_bundle.Stage4BundleIntegrationTests.test_all_seven_public_write_verify_and_committed_replay"],
}
SOURCE_PATHS = (
    "scripts/validate.sh", "scripts/test_phenix_stage3_bundle.py",
    "scripts/test_phenix_stage4_plots.py", "scripts/test_phenix_stage4_bundle.py",
    "scripts/test_slides_2026_11_06.py",
)
_TERM_GRACE_SECONDS = 5.0
_GROUP_VERIFY_SECONDS = 1.0
_CUSTODY_ENV = "PROTSTRUCT_PRIVATE_CI_CUSTODY"


class _CustodyProof:
    """Explicit live-producer or completed-owner admission, never a boolean bypass."""

    def __init__(self, binding, *, final):
        self.binding = json.loads(json.dumps(binding))
        self.final = final


def _check_custody_binding(binding):
    keys = {"nonce", "owner_directory", "owner_identity", "owner_pid", "process_group"}
    if type(binding) is not dict or set(binding) != keys:
        raise ValueError("malformed process custody binding")
    nonce = binding["nonce"]
    if not isinstance(nonce, str) or str(uuid.UUID(nonce)) != nonce:
        raise ValueError("malformed process custody nonce")
    directory = Path(binding["owner_directory"])
    if not directory.is_absolute() or ".." in directory.parts:
        raise ValueError("malformed process custody owner directory")
    if type(binding["owner_identity"]) is not dict or not binding["owner_identity"]:
        raise ValueError("missing process custody owner identity")
    if (type(binding["owner_pid"]) is not int or binding["owner_pid"] <= 0
            or (os.name == "posix" and (type(binding["process_group"]) is not int
                                       or binding["process_group"] <= 0))
            or (os.name != "posix" and binding["process_group"] is not None)):
        raise ValueError("malformed process custody owner PID/group")


def _custody_bootstrap(binding):
    return {key: value for key, value in binding.items() if key != "process_group"}


def _live_custody():
    """Admit inherited custody only inside the freshly registered owner's group."""
    value = os.environ.get(_CUSTODY_ENV)
    if value is None:
        return None
    if os.name != "posix":
        raise ValueError("inherited process custody requires POSIX process groups")
    bootstrap = json.loads(value)
    keys = {"nonce", "owner_directory", "owner_identity", "owner_pid"}
    if type(bootstrap) is not dict or set(bootstrap) != keys:
        raise ValueError("malformed inherited process custody context")
    directory = Path(bootstrap["owner_directory"])
    if not directory.is_absolute() or ".." in directory.parts or directory.is_symlink():
        raise ValueError("invalid inherited process custody directory")
    path = directory / "process-started.json"
    # Popen may enter the child before the owner creates or finishes writing its
    # registration. One deadline covers both missing and partially published
    # JSON; completed records still undergo every semantic check below.
    deadline = time.monotonic() + _GROUP_VERIFY_SECONDS
    while True:
        if path.is_symlink():
            raise ValueError("missing regular process custody owner registration")
        if (directory / "process.json").exists() or (directory / "process.json").is_symlink():
            raise ValueError("process custody owner is already finalized")
        try:
            if not path.is_file():
                if path.exists():
                    raise ValueError("missing regular process custody owner registration")
                raise FileNotFoundError("process custody owner registration is not yet present")
            registered = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError) as error:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ValueError(
                    "process custody owner registration remained missing, incomplete, or malformed "
                    "until its publication deadline"
                ) from error
            time.sleep(min(0.01, remaining))
        else:
            break
    binding = registered.get("custody") if isinstance(registered, dict) else None
    _check_custody_binding(binding)
    if _digest(_custody_bootstrap(binding)) != _digest(bootstrap):
        raise ValueError("process custody owner registration differs from inherited context")
    if binding["process_group"] != os.getpgrp():
        raise ValueError("inherited process custody belongs to a different process group")
    command = registered.get("command")
    if not isinstance(command, list) or not command or any(not isinstance(item, str) for item in command):
        raise ValueError("malformed process custody owner command")
    _check_startup(registered, {
        "identity": binding["owner_identity"], "command": command,
        "pid": binding["process_group"], "process_group": binding["process_group"],
        "complete": False, "cleanup_scope": "owned_group", "custody": binding,
    })
    try:
        os.kill(binding["owner_pid"], 0)
    except (ProcessLookupError, PermissionError) as error:
        raise ValueError("process custody owner is not verifiably live") from error
    return _CustodyProof(binding, final=False)


def _check_custody_proof(proof):
    if type(proof) is not _CustodyProof or type(proof.final) is not bool:
        raise ValueError("inherited process evidence requires an explicit custody proof")
    _check_custody_binding(proof.binding)
    if not proof.final:
        current = _live_custody()
        if current is None or _digest(current.binding) != _digest(proof.binding):
            raise ValueError("live process custody changed during execution")


def _bind_custody_identity(identity, proof):
    if proof is not None:
        _check_custody_proof(proof)
        identity["custody_sha256"] = _digest(proof.binding)


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def _source_digest(source):
    return hashlib.sha256(source.read_bytes()).hexdigest()


def _source_pins():
    return {name: _source_digest(ROOT / name) for name in SOURCE_PATHS}


def _check_source_pins(metadata):
    if "source_pins" in metadata and metadata["source_pins"] != _source_pins():
        raise ValueError("pinned gate or suite source changed during execution")


def _write_new(path, value):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _check_startup(startup, expected):
    # Canonical JSON distinguishes false from 0 and rejects missing/extra keys.
    # Startup records have their own incomplete contract, separate from finals.
    if type(startup) is not dict or _digest(startup) != _digest(expected):
        raise ValueError("startup record differs from its exact incomplete shape")


def _expected_root_startup(report):
    identity = report["identity"]
    expected = {"identity": identity, "metadata": report["metadata"]}
    if "suite" in identity:
        if "coverage_mode" in identity:
            raise ValueError("contradictory thin-command startup identity")
        return expected
    expected.update(producer_output=report["producer_output"], success=False,
                    full_coverage=False, error=None)
    mode = identity.get("coverage_mode")
    if mode in {"full", "helper-canary", "group", "delegated"}:
        expected["partitions"] = {}
    elif mode in {"stage4-full", "absence-probe"}:
        if (type(identity.get("absence_probe")) is not bool
                or type(identity.get("render_required")) is not bool):
            raise ValueError("Stage 4 startup policy must use booleans")
        expected.update(absence_probe=identity["absence_probe"],
                        render_required=identity["render_required"],
                        method_inventory_complete=False, render_coverage="unverified")
    elif mode == "ci-remainder":
        expected.update(stage3_delegated=True, gate_completed=False)
    elif mode == "ci-aggregate":
        expected["selected_artifacts"] = {}
    else:
        raise ValueError("unknown root startup coverage mode")
    return expected


def _check_root_startup(directory, report):
    path = directory / "started.json"
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing regular root startup record")
    _check_startup(json.loads(path.read_text(encoding="utf-8")), _expected_root_startup(report))


def _log_fingerprint(path, *, original_file=None, snapshot=None):
    """Measure a completed regular log without following a symlink alias."""
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("output log must be a regular file")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                         | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(descriptor, "rb") as handle:
        before = os.fstat(handle.fileno())
        initial_path = path.lstat()
        if original_file is not None and (
            not stat.S_ISREG(original_file.st_mode)
            or (before.st_dev, before.st_ino) != (original_file.st_dev, original_file.st_ino)
        ):
            raise ValueError("output log identity differs from the original output handle")
        if (not stat.S_ISREG(before.st_mode) or not stat.S_ISREG(initial_path.st_mode)
                or (before.st_dev, before.st_ino) != (initial_path.st_dev, initial_path.st_ino)):
            raise ValueError("output log is not the expected regular file")
        digest = hashlib.sha256()
        size = 0
        # A nested direct child may exit before another inherited-group writer.
        # Read only the initial extent: an appending writer must fail the
        # stability check rather than keep this provisional measurement alive.
        remaining = before.st_size
        while remaining:
            chunk = handle.read(min(1024 * 1024, remaining))
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
            remaining -= len(chunk)
            if snapshot is not None:
                snapshot.write(chunk)
        after = os.fstat(handle.fileno())
    final_path = path.lstat()
    def snapshot(value):
        return (value.st_dev, value.st_ino, value.st_size,
                value.st_mtime_ns, value.st_ctime_ns)
    if (not stat.S_ISREG(final_path.st_mode) or size != before.st_size
            or any(snapshot(value) != snapshot(before) for value in (after, final_path))):
        raise ValueError("output log changed during integrity measurement")
    return {"output_log_sha256": digest.hexdigest(), "output_log_bytes": size,
            "output_log_error": None}


def _check_log_fingerprint(directory, process, *, snapshot=None):
    digest, size = process.get("output_log_sha256"), process.get("output_log_bytes")
    if (not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
            or type(size) is not int or size < 0
            or "output_log_error" not in process or process["output_log_error"] is not None):
        raise ValueError("missing or malformed output-log integrity evidence")
    observed = _log_fingerprint(directory / "output.log", snapshot=snapshot)
    if observed["output_log_sha256"] != digest or observed["output_log_bytes"] != size:
        raise ValueError("output log differs from its completed process receipt")


def _fresh_output(path):
    if path.is_symlink() or path.exists():
        raise FileExistsError("output destination already exists: " + str(path))
    resolved = path.resolve()
    resolved.mkdir(parents=True, exist_ok=False)
    return resolved


def _metadata(checkout_sha=None, pr_head_sha=None):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1")
    observed = subprocess.run(
        ["git", "-c", "core.fsmonitor=false", "-c", "protocol.allow=never",
         "rev-parse", "HEAD"], cwd=ROOT, env=env, check=True,
        text=True, capture_output=True,
    ).stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", observed):
        raise ValueError("git did not return a complete checkout SHA")
    if checkout_sha is not None and checkout_sha != observed:
        raise ValueError("requested checkout SHA differs from observed checkout")
    if pr_head_sha is not None and not re.fullmatch(
        r"[0-9a-f]{40}|[0-9a-f]{64}", pr_head_sha
    ):
        raise ValueError("PR head must be a complete SHA")
    distributions = {}
    for name in ("gemmi", "biotite", "numpy", "pydantic", "linkml-runtime", "matplotlib"):
        try:
            distributions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            distributions[name] = None
    return {
        "checkout_sha": observed, "reported_pr_head_sha": pr_head_sha,
        "python_executable": sys.executable, "python_version": sys.version,
        "platform": platform.platform(), "distributions": distributions,
        "helper_path": str(Path(__file__).resolve()),
        "helper_sha256": _source_digest(Path(__file__).resolve()),
        "repository_root": str(ROOT), "actual_os": platform.system(),
        "source_pins": _source_pins(),
        "reported_ci": {
            label: os.environ[name] for label, name in (
                ("workflow", "GITHUB_WORKFLOW"), ("run_id", "GITHUB_RUN_ID"),
                ("run_attempt", "GITHUB_RUN_ATTEMPT"), ("job", "GITHUB_JOB"),
                ("event", "GITHUB_EVENT_NAME"),
            ) if os.environ.get(name)
        },
    }


def _check_ci(metadata, job):
    ci = metadata.get("reported_ci", {})
    if not isinstance(ci, dict) or ci.get("job") != job:
        raise ValueError("unexpected reported CI producer job")
    if not isinstance(ci.get("workflow"), str) or not ci["workflow"]:
        raise ValueError("missing reported CI workflow")
    for key in ("run_id", "run_attempt"):
        if not isinstance(ci.get(key), str) or not re.fullmatch(r"[1-9][0-9]*", ci[key]):
            raise ValueError("missing or malformed reported CI " + key)
    if ci.get("event") not in {"pull_request", "push", "workflow_dispatch"}:
        raise ValueError("missing or unsupported reported CI event")


def _require_ci(metadata, job):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise ValueError("CI delegation requires GITHUB_ACTIONS=true")
    _check_ci(metadata, job)


def _matching_metadata(producer, current, job, *, allow_previous_attempt=False):
    _check_ci(producer, job)
    for key in ("checkout_sha", "reported_pr_head_sha", "helper_sha256", "actual_os", "source_pins"):
        if key not in producer or key not in current or producer[key] != current[key]:
            raise ValueError("producer metadata differs: " + key)
    for key in ("workflow", "run_id", "event"):
        if producer["reported_ci"][key] != current["reported_ci"][key]:
            raise ValueError("producer reported CI identity differs: " + key)
    producer_attempt = int(producer["reported_ci"]["run_attempt"])
    current_attempt = int(current["reported_ci"]["run_attempt"])
    if producer_attempt > current_attempt or (not allow_previous_attempt and producer_attempt != current_attempt):
        raise ValueError("producer reported CI attempt differs")
    root = Path(producer.get("repository_root", ""))
    if not root.is_absolute() or ".." in root.parts:
        raise ValueError("malformed producer repository root")
    if producer.get("helper_path") != str(root / "scripts/adhoc/ci_scheduling.py"):
        raise ValueError("producer helper path differs from repository root")
    if not Path(producer.get("python_executable", "")).is_absolute():
        raise ValueError("malformed producer interpreter path")


def _flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _flatten(item)
        else:
            yield item


def _validate_ids(ids, module):
    if not isinstance(ids, list) or not ids or any(
        not isinstance(item, str) or not item.startswith(module + ".")
        or len(item.split(".")) != 3 for item in ids
    ):
        raise ValueError("missing or noncanonical test IDs")
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate test IDs")


def _partition_digest(groups, canary_class, method_groups):
    return _digest({"groups": groups, "canary_class": canary_class, "method_groups": method_groups})


def _partitions(ids, module, groups, *, method_groups=None):
    _validate_ids(ids, module)
    classes = [name for names in groups.values() for name in names]
    if not groups or any(not names for names in groups.values()):
        raise ValueError("empty partition")
    if len(classes) != len(set(classes)):
        raise ValueError("duplicate class assignment")
    if set(classes) != {item.split(".")[1] for item in ids}:
        raise ValueError("class assignments omit discovered classes or contain unknown classes")
    overrides = method_groups or {}
    if set(overrides) - set(ids) or set(overrides.values()) - set(groups):
        raise ValueError("method assignment references an unknown test or group")
    owners = {name: label for label, names in groups.items() for name in names}
    assignments = {label: [] for label in groups}
    for item in ids:
        label = overrides.get(item, owners[item.split(".")[1]])
        assignments[label].append(item)
    if not all(assignments.values()):
        raise ValueError("method assignment left an empty group")
    return assignments


class _RecordingResult(unittest.TextTestResult):
    """Record callbacks without replacing unittest's fixture or outcome handling."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started_ids = []
        self.terminals = []
        self.fixture_events = []
        self.active = {}

    def startTest(self, test):
        identifier = test.id()
        if identifier in self.started_ids:
            raise ValueError("duplicate method start: " + identifier)
        self.started_ids.append(identifier)
        self.active[identifier] = {"started": time.monotonic(), "events": []}
        super().startTest(test)

    def _event(self, test, kind, err=None, detail=None):
        event = {"kind": kind}
        if err is not None:
            event["traceback"] = "".join(traceback.format_exception(*err))
        if detail is not None:
            event["detail"] = detail
        owner = getattr(test, "test_case", test)
        active = self.active.get(owner.id())
        if active is None:
            self.fixture_events.append({"id": test.id(), **event})
        else:
            active["events"].append(event)

    def stopTest(self, test):
        active = self.active.pop(test.id())
        self.terminals.append({
            "id": test.id(), "events": active["events"],
            "lifecycle_seconds": time.monotonic() - active["started"],
        })
        super().stopTest(test)

    def addSuccess(self, test):
        self._event(test, "success")
        super().addSuccess(test)

    def addFailure(self, test, err):
        self._event(test, "failure", err)
        super().addFailure(test, err)

    def addError(self, test, err):
        self._event(test, "error", err)
        super().addError(test, err)

    def addSkip(self, test, reason):
        self._event(test, "skip", detail=reason)
        if getattr(type(test), "__unittest_skip__", False):
            self.fixture_events.append({"id": test.id(), "kind": "class_skip", "detail": reason})
        super().addSkip(test, reason)

    def addExpectedFailure(self, test, err):
        self._event(test, "expected_failure", err)
        super().addExpectedFailure(test, err)

    def addUnexpectedSuccess(self, test):
        self._event(test, "unexpected_success")
        super().addUnexpectedSuccess(test)

    def addSubTest(self, test, subtest, err):
        kind = "subtest_success" if err is None else (
            "subtest_failure" if issubclass(err[0], test.failureException)
            else "subtest_error"
        )
        self._event(test, kind, err, str(subtest))
        super().addSubTest(test, subtest, err)


def _matplotlib_absence():
    """Observe root-package absence without hiding installed or broken packages."""
    result = {"find_spec_none": importlib.util.find_spec("matplotlib") is None,
              "distribution_absent": False, "root_missing_name": None,
              "genuine_absence": False}
    try:
        importlib.metadata.distribution("matplotlib")
    except importlib.metadata.PackageNotFoundError:
        result["distribution_absent"] = True
    if result["find_spec_none"]:
        try:
            importlib.import_module("matplotlib")
        except ModuleNotFoundError as error:
            result["root_missing_name"] = error.name
    result["genuine_absence"] = (
        result["find_spec_none"] and result["distribution_absent"]
        and result["root_missing_name"] == "matplotlib"
    )
    return result


def _stage4_ids(ids, request):
    render_ids = request["render_ids"]
    _validate_ids(render_ids, request["identity"]["module"])
    if not set(render_ids) <= set(ids):
        raise ValueError("fixed Stage 4 render methods are absent from discovery")
    return [item for item in ids if item in render_ids] if request["absence_probe"] else ids


def _check_receipt(receipt, request):
    if not isinstance(receipt, dict) or receipt.get("identity") != request["identity"]:
        raise ValueError("missing or stale receipt identity")
    if receipt.get("complete") is not True or "error" not in receipt or receipt["error"] is not None:
        raise ValueError("child receipt is incomplete or reports an error")
    def check_seconds(value):
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError("missing or malformed timing")

    for key in ("import_seconds", "loader_seconds"):
        check_seconds(receipt.get(key))
    ids = receipt.get("discovered_ids")
    _validate_ids(ids, request["identity"]["module"])
    if request["phase"] == "discover":
        return
    stage4 = request["phase"] == "stage4"
    if stage4:
        expected = _stage4_ids(ids, request)
        required = request["render_required"]
        probe = request["absence_probe"]
        if type(required) is not bool or type(probe) is not bool or (required and probe):
            raise ValueError("invalid Stage 4 execution policy")
        if receipt.get("render_flag") != ("1" if required else None):
            raise ValueError("Stage 4 render environment differs from declared policy")
        absence = receipt.get("matplotlib_absence")
        if not isinstance(absence, dict):
            raise ValueError("missing child Matplotlib observation")
        genuine_absence = (
            absence.get("genuine_absence") is True
            and absence.get("find_spec_none") is True
            and absence.get("distribution_absent") is True
            and absence.get("root_missing_name") == "matplotlib"
        )
        if probe and not genuine_absence:
            raise ValueError("absence probe did not observe genuine Matplotlib absence")
        if required and genuine_absence:
            raise ValueError("required Stage 4 rendering cannot use an absent Matplotlib")
    else:
        if ids != request["all_ids"]:
            raise ValueError("discovery changed between interpreters")
        expected = request["expected_ids"]
    _validate_ids(expected, request["identity"]["module"])
    if receipt.get("started_ids") != expected:
        raise ValueError("started method coverage differs from assignment")
    terminals = receipt.get("terminals")
    if not isinstance(terminals, list) or [row.get("id") for row in terminals] != expected:
        raise ValueError("terminal method coverage differs from assignment")
    if receipt.get("fixture_events") != []:
        raise ValueError("class/module fixture failure or skip")
    for key in ("suite_seconds", "fixture_and_framework_residual_seconds"):
        check_seconds(receipt.get(key))
    allowed = {"success", "subtest_success"}
    if request.get("allow_method_skips", False) and not stage4:
        allowed.add("skip")
    for row in terminals:
        check_seconds(row.get("lifecycle_seconds"))
        events = row.get("events")
        if stage4 and isinstance(events, list) and any(
            isinstance(event, dict) and event.get("kind") == "skip" for event in events
        ):
            if (required or not genuine_absence or row["id"] not in request["render_ids"]
                    or len(events) != 1 or events[0].get("kind") != "skip"
                    or not isinstance(events[0].get("detail"), str) or not events[0]["detail"]):
                raise ValueError("unpermitted Stage 4 method skip")
            continue
        if stage4 and probe:
            raise ValueError("absence probe requires every selected render method to skip")
        if not isinstance(events, list) or not events or any(
            not isinstance(event, dict) or event.get("kind") not in allowed
            for event in events
        ):
            raise ValueError("nonpassing or missing method outcome")
        if not any(event["kind"] in {"success", "skip"} for event in events):
            raise ValueError("method has no final outcome callback")


def _child(request_path):
    request = json.loads(request_path.read_text(encoding="utf-8"))
    identity = request["identity"]
    directory = request_path.parent
    _write_new(directory / "started.json", {"identity": identity, "complete": False})
    receipt = {"identity": identity, "complete": False, "error": None}
    try:
        source = Path(identity["source"])
        if _source_digest(Path(__file__).resolve()) != identity["helper_sha256"]:
            raise ValueError("helper hash changed before child execution")
        source_bytes = source.read_bytes()
        if hashlib.sha256(source_bytes).hexdigest() != identity["source_sha256"]:
            raise ValueError("source hash changed before import")
        if sys.executable != identity["python_executable"] or platform.platform() != identity["platform"]:
            raise ValueError("child interpreter or platform differs")
        sys.path.insert(0, str(source.parent))
        started = time.monotonic()
        name = identity["module"]
        if name in sys.modules:
            raise ValueError("canonical test module was already imported")
        spec = importlib.util.spec_from_file_location(name, source)
        if spec is None or spec.loader is None:
            raise ValueError("cannot construct canonical test module metadata")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            # Execute precisely the bytes whose hash was checked, never a .pyc.
            exec(compile(source_bytes, str(source), "exec", dont_inherit=True), module.__dict__)
        except BaseException:
            sys.modules.pop(name, None)
            raise
        receipt["import_seconds"] = time.monotonic() - started
        if Path(module.__file__).resolve() != source.resolve():
            raise ValueError("canonical module resolved to a different source")
        started = time.monotonic()
        loader = unittest.TestLoader()
        discovered = list(_flatten(loader.loadTestsFromModule(module)))
        receipt["loader_seconds"] = time.monotonic() - started
        if loader.errors:
            raise ValueError("unittest loader errors: " + "\n".join(loader.errors))
        ids = [test.id() for test in discovered]
        _validate_ids(ids, identity["module"])
        receipt["discovered_ids"] = ids
        if request["phase"] in {"run", "stage4"}:
            if request["phase"] == "stage4":
                # The canonical source imports its products first. In particular,
                # the bundle builder remains the first product import in this child.
                receipt["render_flag"] = os.environ.get("PROTSTRUCT_STAGE4_RENDER_REQUIRED")
                receipt["matplotlib_absence"] = _matplotlib_absence()
                expected = _stage4_ids(ids, request)
                if receipt["render_flag"] != ("1" if request["render_required"] else None):
                    raise ValueError("Stage 4 render flag does not match request")
                if request["absence_probe"] and not receipt["matplotlib_absence"]["genuine_absence"]:
                    raise ValueError("Matplotlib is present or broken; absence probe cannot pass")
            else:
                if ids != request["all_ids"]:
                    raise ValueError("worker discovery differs from initial discovery")
                expected = request["expected_ids"]
            selected = [test for test in discovered if test.id() in expected]
            if [test.id() for test in selected] != expected:
                raise ValueError("worker selection differs from assignment")
            started = time.monotonic()
            result = unittest.TextTestRunner(
                verbosity=2, resultclass=_RecordingResult
            ).run(unittest.TestSuite(selected))
            elapsed = time.monotonic() - started
            receipt.update(
                started_ids=result.started_ids, terminals=result.terminals,
                fixture_events=result.fixture_events, suite_seconds=elapsed,
                fixture_and_framework_residual_seconds=max(
                    0.0, elapsed - sum(row["lifecycle_seconds"] for row in result.terminals)
                ),
            )
        if _source_digest(source) != identity["source_sha256"]:
            raise ValueError("source changed during child execution")
        if _source_digest(Path(__file__).resolve()) != identity["helper_sha256"]:
            raise ValueError("helper changed during child execution")
        receipt["complete"] = True
        _check_receipt(receipt, request)
    except BaseException:
        receipt["error"] = traceback.format_exc()
        print(receipt["error"], file=sys.stderr)
    _write_new(directory / "receipt.json", receipt)
    return 0 if receipt["complete"] and receipt["error"] is None else 1


def _group_exists(pgid):
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # Unqueryable is not evidence of absence.


def _stop_owned(process, *, term_grace):
    record = {"process_group": process.pid if os.name == "posix" else None,
              "status": "unresolved", "group_absent_verified": False,
              "leader_reaped": False, "signals": [], "error": None}
    try:
        if os.name != "posix":
            if process.poll() is None:
                process.terminate()
                if process.returncode is None:
                    record["signals"].append("terminate")
                    record["leader_running_at_signal"] = True
                try:
                    process.wait(timeout=term_grace)
                except subprocess.TimeoutExpired:
                    process.kill()
                    record["signals"].append("kill")
            process.wait(timeout=_GROUP_VERIFY_SECONDS)
            record.update(status="leader_reaped", leader_reaped=True)
            return record

        pgid = process.pid  # Popen created this fresh session and process group.

        def send(sig):
            running = process.poll() is None
            try:
                os.killpg(pgid, sig)
            except ProcessLookupError:
                return
            except PermissionError:
                if process.poll() is None or _group_exists(pgid):
                    raise
                return
            record["signals"].append(signal.Signals(sig).name)
            record.setdefault("leader_running_at_signal", running)

        process.poll()  # Reap the leader before probing a possibly zombie-only group.
        if _group_exists(pgid):
            send(signal.SIGTERM)
            deadline = time.monotonic() + term_grace
            while _group_exists(pgid) and time.monotonic() < deadline:
                process.poll()
                time.sleep(min(0.02, max(0.0, deadline - time.monotonic())))
            process.poll()
            if _group_exists(pgid):
                send(signal.SIGKILL)  # A surviving descendant may outlive its leader.
        process.wait(timeout=_GROUP_VERIFY_SECONDS)
        record["leader_reaped"] = True
        deadline = time.monotonic() + _GROUP_VERIFY_SECONDS
        while _group_exists(pgid) and time.monotonic() < deadline:
            time.sleep(min(0.02, max(0.0, deadline - time.monotonic())))
        if _group_exists(pgid):
            raise RuntimeError(
                "Owned group remains present or unqueryable after cleanup; "
                "running descendants and unreaped zombies are not distinguished"
            )
        record.update(status="group_absent", group_absent_verified=True)
        return record
    except BaseException as error:
        record["error"] = repr(error)
        error.cleanup_record = record
        raise


def _stop_inherited(process, binding, *, term_grace):
    """Reap only this direct child; its ancestor alone may signal the group."""
    record = {"process_group": binding["process_group"],
              "status": "unresolved", "group_absent_verified": False,
              "leader_reaped": False, "signals": [], "error": None}
    try:
        if process.poll() is None:
            process.terminate()
            if process.returncode is None:
                record["signals"].append("terminate")
                record["leader_running_at_signal"] = True
            try:
                process.wait(timeout=term_grace)
            except subprocess.TimeoutExpired:
                process.kill()
                record["signals"].append("kill")
        process.wait(timeout=_GROUP_VERIFY_SECONDS)
        record.update(status="direct_child_reaped", leader_reaped=True)
        return record
    except BaseException as error:
        record["error"] = repr(error)
        error.cleanup_record = record
        raise


def _run_commands(jobs, workers, *, environment=None, progress=False, suite_launchers=False):
    """Run commands under one custodian. Suite launchers fail fast and reap nested workers."""
    if workers not in (1, 2):
        raise ValueError("workers must be one or two")
    active = []
    pending = list(jobs)
    records = []
    pending_signal = None
    previous_handlers = {}
    inherited = _live_custody()
    cleanup_scope = "owned_group" if inherited is None else "inherited_group"
    if environment is not None and _CUSTODY_ENV in environment:
        raise ValueError("command overrides cannot replace private process custody")

    def request_termination(signum, frame):
        nonlocal pending_signal
        if pending_signal is None:
            pending_signal = signum

    def check_termination():
        if pending_signal is not None:
            raise InterruptedError("received " + signal.Signals(pending_signal).name)

    def finish(entry, *, interrupted=False):
        process, handle, started, directory, command, identity, custody = entry
        cleanup_error = None
        # A peer can finish while we record the first failure. Signals sent to
        # residual descendants alone must not reclassify a completed launcher.
        live = process.poll() is None
        term_grace = _TERM_GRACE_SECONDS
        if suite_launchers and live:
            # On any teardown a launcher can reap two Stage 3 workers in sequence. Allow
            # each its TERM and reap windows, plus time to record the result.
            term_grace = 2 * (_TERM_GRACE_SECONDS + _GROUP_VERIFY_SECONDS) + _GROUP_VERIFY_SECONDS
        try:
            cleanup = (_stop_owned(process, term_grace=term_grace) if inherited is None
                       else _stop_inherited(process, custody, term_grace=term_grace))
        except BaseException as error:
            cleanup = getattr(error, "cleanup_record", {"status": "unresolved", "error": repr(error)})
            cleanup_error = error
        log_evidence = {"output_log_sha256": None, "output_log_bytes": None,
                        "output_log_error": None}
        try:
            if cleanup_error is not None:
                raise ValueError("owned writer cleanup was not verified")
            # Keep the actual Popen output inode alive until the completed log
            # is measured. A renamed/replaced pathname is not that output.
            original_file = os.fstat(handle.fileno())
            log_evidence = _log_fingerprint(directory / "output.log", original_file=original_file)
        except BaseException as error:
            log_evidence["output_log_error"] = repr(error)
        finally:
            try:
                handle.close()
            except BaseException as error:
                previous = log_evidence["output_log_error"]
                log_evidence = {"output_log_sha256": None, "output_log_bytes": None,
                                "output_log_error": ((previous + "; ") if previous else "")
                                + "output handle close failed: " + repr(error)}
        record = {"identity": identity, "command": command,
                  "complete": (cleanup_error is None and log_evidence["output_log_error"] is None
                               and type(process.returncode) is int),
                  "returncode": process.returncode, "pid": process.pid,
                  "wall_seconds": time.monotonic() - started,
                  "cancellation_signal": pending_signal, "cleanup": cleanup,
                  "cleanup_scope": cleanup_scope, "custody": custody, **log_evidence}
        if (interrupted and live and cleanup.get("leader_running_at_signal")
                and process.returncode not in (None, 0)):
            record["stopped_after_failure"] = True
        _write_new(directory / "process.json", record)
        records.append(record)
        if progress:
            print(f"Finished {identity['suite']} in {record['wall_seconds']:.1f}s "
                  f"(exit {record['returncode']})", flush=True)
        if cleanup_error is not None:
            raise cleanup_error
        if log_evidence["output_log_error"] is not None:
            raise ValueError("could not retain output-log integrity: " + log_evidence["output_log_error"])

    abort_remaining = False
    try:
        # Handlers only record intent: Popen must return and enter active before
        # cancellation raises. They remain installed throughout group cleanup.
        for sig in (signal.SIGTERM, signal.SIGINT):
            previous_handlers[sig] = signal.getsignal(sig)
            signal.signal(sig, request_termination)
        while pending or active:
            check_termination()
            # Inspect all finished workers before filling a newly available slot.
            completed = [entry for entry in active if entry[0].poll() is not None]
            for entry in completed:
                active.remove(entry)
                finish(entry)
            if suite_launchers and any(entry[0].returncode != 0 for entry in completed):
                abort_remaining = True
                break
            while pending and len(active) < workers:
                check_termination()
                directory, command, identity = pending.pop(0)
                if progress:
                    print(f"Starting {identity['suite']}", flush=True)
                if inherited is not None:
                    _check_custody_proof(inherited)
                    if ("custody_sha256" in identity
                            and identity["custody_sha256"] != _digest(inherited.binding)):
                        raise ValueError("nested command identity is not bound to its process custodian")
                    custody = inherited.binding
                else:
                    if "custody_sha256" in identity:
                        raise ValueError("standalone command cannot retain inherited custody identity")
                    custody = {
                        "nonce": str(uuid.uuid4()), "owner_directory": str(directory.resolve()),
                        "owner_identity": identity, "owner_pid": os.getpid(),
                    }
                child_environment = dict(os.environ, **(environment or {}))
                if os.name == "posix":
                    child_environment[_CUSTODY_ENV] = json.dumps(_custody_bootstrap(custody))
                handle = (directory / "output.log").open("x", encoding="utf-8")
                started = time.monotonic()
                try:
                    process = subprocess.Popen(
                        command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT,
                        start_new_session=os.name == "posix" and inherited is None,
                        env=child_environment,
                    )
                except BaseException:
                    handle.close()
                    raise
                if inherited is None:
                    custody = {**custody, "process_group": process.pid if os.name == "posix" else None}
                active.append((process, handle, started, directory, command, identity, custody))
                _write_new(directory / "process-started.json", {
                    "identity": identity, "command": command, "pid": process.pid,
                    "process_group": custody["process_group"],
                    "complete": False, "cleanup_scope": cleanup_scope, "custody": custody,
                })
                check_termination()
            if active:
                time.sleep(0.05)
        check_termination()
    finally:
        cleanup_error = None
        try:
            for entry in active:
                try:
                    finish(entry, interrupted=abort_remaining)
                except BaseException as error:
                    cleanup_error = error
        finally:
            for sig, previous in previous_handlers.items():
                signal.signal(sig, previous)
        if cleanup_error is not None:
            raise cleanup_error
    check_termination()
    return records


def _job(directory, request):
    directory.mkdir()
    request_path = directory / "request.json"
    request["producer_directory"] = str(directory.resolve())
    _write_new(request_path, request)
    return (directory, [sys.executable, str(Path(__file__).resolve()), "_child", str(request_path)],
            request["identity"])


def _check_process(directory, identity, command, *, startup_metadata=None,
                   producer_directory=None, custody_proof=None):
    for name in ("started.json", "process-started.json", "process.json", "output.log"):
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("missing regular process evidence: " + str(path))
    startup = json.loads((directory / "started.json").read_text(encoding="utf-8"))
    expected_startup = ({"identity": identity, "complete": False} if startup_metadata is None
                        else {"identity": identity, "metadata": startup_metadata})
    _check_startup(startup, expected_startup)
    registered = json.loads((directory / "process-started.json").read_text(encoding="utf-8"))
    process = json.loads((directory / "process.json").read_text(encoding="utf-8"))
    if not isinstance(process, dict) or process.get("identity") != identity:
        raise ValueError("missing or stale process identity")
    custody = process.get("custody")
    _check_custody_binding(custody)
    scope = process.get("cleanup_scope")
    original = str(directory.resolve()) if producer_directory is None else str(producer_directory)
    if scope == "owned_group":
        if custody_proof is not None or "custody_sha256" in identity:
            raise ValueError("expected inherited process custody, not an independent group")
        if (custody["owner_directory"] != original
                or _digest(custody["owner_identity"]) != _digest(identity)
                or custody["process_group"] != (process.get("pid") if os.name == "posix" else None)):
            raise ValueError("owned process custody differs from its launch registration")
    elif scope == "inherited_group":
        _check_custody_proof(custody_proof)
        if (_digest(custody) != _digest(custody_proof.binding)
                or identity.get("custody_sha256") != _digest(custody)):
            raise ValueError("inherited process evidence names a different custodian")
    else:
        raise ValueError("missing or unknown process cleanup scope")
    _check_startup(registered, {
        "identity": identity, "command": command, "pid": process.get("pid"),
        "complete": False, "process_group": custody["process_group"],
        "cleanup_scope": scope, "custody": custody,
    })
    if process.get("complete") is not True or process.get("command") != command:
        raise ValueError("incomplete process observation or wrong command")
    wall = process.get("wall_seconds")
    if type(wall) not in (int, float) or not math.isfinite(wall) or wall < 0:
        raise ValueError("missing or malformed process wall time")
    if type(process.get("pid")) is not int or process["pid"] <= 0:
        raise ValueError("missing or malformed process PID")
    if "cancellation_signal" not in process or process["cancellation_signal"] is not None:
        raise ValueError("missing process cancellation status or cancelled process")
    cleanup = process.get("cleanup")
    if not isinstance(cleanup, dict) or cleanup.get("leader_reaped") is not True or cleanup.get("error", True) is not None:
        raise ValueError("incomplete process cleanup")
    if not isinstance(cleanup.get("signals"), list) or any(
        item not in {"SIGTERM", "SIGKILL", "terminate", "kill"}
        for item in cleanup["signals"]
    ):
        raise ValueError("missing or malformed cleanup signal observations")
    if scope == "inherited_group" and (
        cleanup.get("process_group") != custody["process_group"]
        or cleanup.get("status") != "direct_child_reaped"
        or cleanup.get("group_absent_verified") is not False
        or any(item not in {"terminate", "kill"} for item in cleanup["signals"])
    ):
        raise ValueError("inherited cleanup must report only direct-child reaping")
    if scope == "owned_group" and os.name == "posix" and (
        type(cleanup.get("process_group")) is not int
        or cleanup["process_group"] != process["pid"] or cleanup.get("status") != "group_absent"
        or cleanup.get("group_absent_verified") is not True
    ):
        raise ValueError("owned process group absence was not verified")
    if scope == "owned_group" and os.name != "posix" and (
        cleanup.get("process_group", True) is not None or cleanup.get("status") != "leader_reaped"
        or cleanup.get("group_absent_verified") is not False
    ):
        raise ValueError("incomplete direct-child cleanup observation")
    if type(process.get("returncode")) is not int or process["returncode"] != 0:
        raise ValueError("child process did not exit successfully: " + str(directory))
    _check_log_fingerprint(directory, process)
    return process


def _collect(directory, request, *, producer_metadata=None, producer_directory=None,
             custody_proof=None):
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("missing regular child evidence directory")
    directory = directory.resolve()
    original = str(directory) if producer_directory is None else str(producer_directory)
    if request.get("producer_directory") != original:
        raise ValueError("child request names a different producer directory")
    for name in ("request.json", "receipt.json"):
        if (directory / name).is_symlink() or not (directory / name).is_file():
            raise ValueError("missing regular child evidence: " + name)
    if json.loads((directory / "request.json").read_text(encoding="utf-8")) != request:
        raise ValueError("stored child request differs from expected request")
    interpreter = sys.executable if producer_metadata is None else producer_metadata["python_executable"]
    helper = str(Path(__file__).resolve()) if producer_metadata is None else producer_metadata["helper_path"]
    command = [interpreter, helper, "_child", str(Path(original) / "request.json")]
    _check_process(directory, request["identity"], command,
                   producer_directory=original, custody_proof=custody_proof)
    receipt = json.loads((directory / "receipt.json").read_text(encoding="utf-8"))
    _check_receipt(receipt, request)
    return receipt


def _schedule(source, module, groups, output, metadata, *, workers=2,
              canary_class=None, allow_method_skips=False, selected_group=None, delegate=False):
    """Private seam for owned synthetic controls; the public CLI fixes Stage 3."""
    if sum((canary_class is not None, selected_group is not None, bool(delegate))) > 1:
        raise ValueError("canary, group, and delegation modes are mutually exclusive")
    if selected_group is not None and selected_group not in groups:
        raise ValueError("unknown Stage 3 group")
    source = source.resolve()
    custody_proof = _live_custody()
    output = _fresh_output(output)
    started = time.monotonic()
    mode = ("helper-canary" if canary_class is not None else
            "group" if selected_group is not None else "delegated" if delegate else "full")
    overrides = HOSTED_METHOD_GROUPS if module == MODULE and mode in {"group", "delegated"} else {}
    identity = {
        "run_id": str(uuid.uuid4()), "source": str(source.resolve()), "module": module,
        "source_sha256": _source_digest(source),
        "partition_sha256": _partition_digest(groups, canary_class, overrides),
        "coverage_mode": mode, "checkout_sha": metadata["checkout_sha"],
        "method_skip_policy": "allow" if allow_method_skips else "reject",
        "reported_pr_head_sha": metadata["reported_pr_head_sha"],
        "python_executable": metadata["python_executable"], "platform": metadata["platform"],
        "helper_sha256": metadata["helper_sha256"],
        "selected_group": selected_group,
    }
    _bind_custody_identity(identity, custody_proof)
    report = {"identity": identity, "metadata": metadata, "success": False,
              "producer_output": str(output), "full_coverage": False,
              "partitions": {}, "error": None}
    _write_new(output / "started.json", report)
    try:
        discovery = {"phase": "discover", "identity": {**identity, "partition": "discovery"}}
        _run_commands([_job(output / "discovery", discovery)], 1)
        ids = _collect(output / "discovery", discovery,
                       custody_proof=custody_proof)["discovered_ids"]
        assignments = _partitions(ids, module, groups, method_groups=overrides)
        if canary_class is not None:
            selected = [item for item in ids if item.split(".")[1] == canary_class]
            if len(selected) != 3:
                raise ValueError("helper canary must contain exactly three discovered methods")
            assignments = {"helper-canary": selected}
        elif selected_group is not None:
            assignments = {selected_group: assignments[selected_group]}
        elif delegate:
            assignments = {}
        report["discovered_ids"] = ids
        report["assigned_ids"] = [item for values in assignments.values() for item in values]
        requests = {}
        jobs = []
        for label, expected in assignments.items():
            request = {
                "phase": "run", "identity": {**identity, "partition": label},
                "all_ids": ids, "expected_ids": expected,
                "allow_method_skips": allow_method_skips,
            }
            requests[label] = request
            jobs.append(_job(output / label, request))
        _run_commands(jobs, workers)
        errors = []
        for label, request in requests.items():
            try:
                report["partitions"][label] = _collect(
                    output / label, request, custody_proof=custody_proof,
                )
            except (OSError, ValueError, TypeError, AttributeError) as error:
                errors.append(str(error))
        if errors:
            raise ValueError("; ".join(errors))
        if _source_digest(source) != identity["source_sha256"]:
            raise ValueError("source changed during scheduling")
        if _source_digest(Path(__file__).resolve()) != identity["helper_sha256"]:
            raise ValueError("helper changed during scheduling")
        _check_source_pins(metadata)
        _check_root_startup(output, report)
        report["success"] = True
        report["full_coverage"] = mode == "full"
    except BaseException:
        report["error"] = traceback.format_exc()
    report["parent_makespan_seconds"] = time.monotonic() - started
    _write_new(output / "summary.json", report)
    return report


def _stage4(source, module, output, metadata, *, render_ids,
            absence_probe=False, render_required=False):
    """One cold source-loading child; private source seam serves owned controls."""
    source = source.resolve()
    custody_proof = _live_custody()
    output = _fresh_output(output)
    identity = {
        "run_id": str(uuid.uuid4()), "source": str(source), "module": module,
        "source_sha256": _source_digest(source), "helper_sha256": metadata["helper_sha256"],
        "checkout_sha": metadata["checkout_sha"],
        "reported_pr_head_sha": metadata["reported_pr_head_sha"],
        "python_executable": metadata["python_executable"], "platform": metadata["platform"],
        "coverage_mode": "absence-probe" if absence_probe else "stage4-full",
        "render_required": render_required, "absence_probe": absence_probe,
        "render_ids_sha256": _digest(render_ids),
        "method_skip_policy": "reject" if render_required else "fixed-render-genuine-absence",
    }
    _bind_custody_identity(identity, custody_proof)
    report = {"identity": identity, "metadata": metadata, "producer_output": str(output),
              "success": False, "full_coverage": False, "error": None,
              "absence_probe": absence_probe, "render_required": render_required,
              "method_inventory_complete": False, "render_coverage": "unverified"}
    _write_new(output / "started.json", report)
    started = time.monotonic()
    try:
        if absence_probe and render_required:
            raise ValueError("absence probe cannot require rendering")
        request = {
            "phase": "stage4", "identity": {**identity, "partition": "suite"},
            "render_ids": render_ids, "absence_probe": absence_probe,
            "render_required": render_required, "allow_method_skips": False,
        }
        _run_commands([_job(output / "suite", request)], 1)
        receipt = _collect(output / "suite", request, custody_proof=custody_proof)
        if _source_digest(source) != identity["source_sha256"]:
            raise ValueError("Stage 4 source changed during execution")
        if _source_digest(Path(__file__).resolve()) != identity["helper_sha256"]:
            raise ValueError("helper changed during Stage 4 execution")
        _check_source_pins(metadata)
        _check_root_startup(output, report)
        skipped = [row["id"] for row in receipt["terminals"]
                   if any(event["kind"] == "skip" for event in row["events"])]
        report.update(success=True, receipt=receipt, discovered_ids=receipt["discovered_ids"],
                      assigned_ids=receipt["started_ids"], skipped_ids=skipped,
                      method_inventory_complete=not absence_probe,
                      full_coverage=not absence_probe and not skipped,
                      render_coverage=("absence-observed" if absence_probe else
                                       "required-complete" if render_required else "optional"))
    except BaseException:
        report["error"] = traceback.format_exc()
    report["parent_makespan_seconds"] = time.monotonic() - started
    _write_new(output / "summary.json", report)
    return report


def _suite_environment(name, environment):
    # The solver protocol requires these limits at process startup (#2208).
    if name in {"test_fixed_population", "test_fixed_validation", "test_solver_stability"}:
        limits = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS")
        return {**(environment or {}), **dict.fromkeys(limits, "1")}
    return environment


def _suite(output, name, command, metadata, attempt_role, *, environment=None):
    environment = _suite_environment(name, environment)
    custody_proof = _live_custody()
    output = _fresh_output(output)
    identity = {"run_id": str(uuid.uuid4()), "suite": name, "attempt_role": attempt_role,
                "command_sha256": _digest(command), "helper_sha256": metadata["helper_sha256"],
                "environment_overrides": environment or {}}
    _bind_custody_identity(identity, custody_proof)
    _write_new(output / "started.json", {"identity": identity, "metadata": metadata})
    report = {"identity": identity, "metadata": metadata, "success": False,
              "producer_output": str(output), "coverage_verified": False, "error": None}
    try:
        report.update(_run_commands([(output, command, identity)], 1, environment=environment)[0])
        if _source_digest(Path(__file__).resolve()) != identity["helper_sha256"]:
            raise ValueError("helper changed during suite execution")
        _check_source_pins(metadata)
        _check_root_startup(output, report)
        if report.get("complete") is not True:
            raise ValueError("suite process measurement is incomplete")
        report["success"] = report["returncode"] == 0
    except BaseException:
        report["error"] = traceback.format_exc()
    if report.get("complete") is True:
        try:
            # Read once through the regular-file/integrity guard, then replay
            # only these verified bytes. Never reopen a rejected pathname.
            with tempfile.SpooledTemporaryFile(max_size=1024 * 1024, mode="w+b") as snapshot:
                _check_log_fingerprint(output, report, snapshot=snapshot)
                snapshot.seek(0)
                with io.TextIOWrapper(snapshot, encoding="utf-8", errors="replace") as decoded:
                    for chunk in iter(lambda: decoded.read(65536), ""):
                        sys.stdout.write(chunk)
        except BaseException:
            previous = report["error"]
            report["error"] = ((previous + "\n") if previous else "") + (
                "Output forwarding failed:\n" + traceback.format_exc()
            )
            report["success"] = False
    _write_new(output / "summary.json", report)
    return report


def _overlap(output, suites, metadata, *, delegate=False):
    """Run the same primary launchers in two slots. Each keeps its original output path."""
    if delegate:
        _require_ci(metadata, "remainder")
    expected = [str(ROOT / "scripts" / (name + ".py")) for name in OVERLAP_MODULES]
    if sorted(suites) != sorted(expected) or len(set(expected)) != len(expected):
        raise ValueError("parallel discovery must cover each designated suite exactly once")
    output = _fresh_output(output)
    started = time.monotonic()
    jobs = []
    stage4 = {module: key for key, module in STAGE4_MODULES.items()}
    for name, path in zip(OVERLAP_MODULES, expected):
        target = output.parent / ("primary-" + name)
        if not Path(path).is_file() or target.exists() or target.is_symlink():
            raise ValueError("missing suite or occupied receipt path: " + name)
        args = ["--output-dir", str(target), "--checkout-sha", metadata["checkout_sha"]]
        if metadata["reported_pr_head_sha"]:
            args.extend(["--pr-head-sha", metadata["reported_pr_head_sha"]])
        if name == MODULE:
            mode = "stage3"
            args.extend(["--delegate"] if delegate else ["--workers", "2"])
        elif name in stage4:
            mode = "stage4"
            args.extend(["--suite", stage4[name]])
        else:
            mode = "suite"
            args.extend(["--name", name, "--attempt-role", "primary", "--", sys.executable, path])
        directory = output / name
        directory.mkdir()
        identity = {"run_id": str(uuid.uuid4()), "suite": name, "mode": mode}
        command = [sys.executable, str(Path(__file__).resolve()), mode, *args]
        jobs.append((directory, command, identity))

    workers = 2
    records = _run_commands(jobs, workers, progress=True, suite_launchers=True)
    failures = []
    interrupted = []
    for record in records:
        name = record["identity"]["suite"]
        if record.get("stopped_after_failure"):
            interrupted.append(name)
            continue
        if not record["complete"] or record["returncode"] != 0:
            failures.append(name)
            print(f"Failed {name}. See {output / name / 'output.log'} and primary-{name}/", file=sys.stderr)
            continue
        target = output.parent / ("primary-" + name)
        report = _read_success(target)
        _expect_output(report, target)
        if report["metadata"] != metadata:
            raise ValueError("parallel suite metadata differs: " + name)
    launched = [row["identity"]["suite"] for row in records]
    if sorted(launched) != sorted(OVERLAP_MODULES[:len(records)]):
        raise ValueError("parallel execution lost or duplicated a suite")
    unstarted = list(OVERLAP_MODULES[len(records):])
    if (interrupted or unstarted) and not failures:
        raise ValueError("incomplete parallel execution without a failed suite")
    _check_source_pins(metadata)
    if _source_digest(Path(__file__).resolve()) != metadata["helper_sha256"]:
        raise ValueError("helper changed during parallel execution")
    timing = {"success": not failures, "failed": failures, "workers": workers,
              "interrupted": interrupted, "unstarted": unstarted,
              "wall_seconds": time.monotonic() - started,
              "suite_seconds": {row["identity"]["suite"]: row["wall_seconds"] for row in records}}
    _write_new(output / "timing.json", timing)
    return timing


def _read_success(directory):
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("missing regular artifact directory: " + str(directory))
    for name in ("summary.json", "started.json"):
        if (directory / name).is_symlink() or not (directory / name).is_file():
            raise ValueError("missing regular artifact record: " + str(directory / name))
    report = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    if (not isinstance(report, dict) or report.get("success") is not True
            or "error" not in report or report["error"] is not None):
        raise ValueError("artifact does not report successful completion: " + str(directory))
    original = Path(report.get("producer_output", ""))
    if not original.is_absolute() or ".." in original.parts:
        raise ValueError("invalid producer output directory")
    identity = report.get("identity")
    if not isinstance(identity, dict) or not isinstance(identity.get("run_id"), str):
        raise ValueError("missing artifact invocation identity")
    if str(uuid.UUID(identity["run_id"])) != identity["run_id"]:
        raise ValueError("invalid artifact invocation identity")
    _check_root_startup(directory, report)
    return report


def _source_identity(report, module):
    metadata, identity = report["metadata"], report["identity"]
    relative = "scripts/" + module + ".py"
    expected = {
        "source": str(Path(metadata["repository_root"]) / relative),
        "module": module, "source_sha256": metadata["source_pins"][relative],
        "helper_sha256": metadata["helper_sha256"], "checkout_sha": metadata["checkout_sha"],
        "reported_pr_head_sha": metadata["reported_pr_head_sha"],
        "python_executable": metadata["python_executable"], "platform": metadata["platform"],
    }
    for key, value in expected.items():
        if identity.get(key) != value:
            raise ValueError("source identity differs: " + key)


def _expect_output(report, output):
    if report["producer_output"] != str(output):
        raise ValueError("artifact producer output differs from its fixed sibling location")


def _verify_stage3(directory, current, *, group=None, delegated=False,
                   allow_previous_attempt=False, custody_proof=None):
    if custody_proof is not None and not delegated:
        raise ValueError("Stage 3 shards require independently owned group cleanup")
    if custody_proof is not None and (type(custody_proof) is not _CustodyProof or not custody_proof.final):
        raise ValueError("artifact verification requires completed owner custody")
    report = _read_success(directory)
    metadata, identity = report["metadata"], report["identity"]
    _matching_metadata(metadata, current, "remainder" if delegated else "stage3",
                       allow_previous_attempt=allow_previous_attempt)
    _source_identity(report, MODULE)
    mode = "delegated" if delegated else "group"
    if (identity.get("coverage_mode") != mode or identity.get("selected_group") != group
            or identity.get("method_skip_policy") != "reject"
            or identity.get("partition_sha256") != _partition_digest(GROUPS, None, HOSTED_METHOD_GROUPS)
            or report.get("full_coverage") is not False):
        raise ValueError("Stage 3 artifact is not the expected honest partial execution")
    original = Path(report["producer_output"])
    discovery = {"phase": "discover", "identity": {**identity, "partition": "discovery"},
                 "producer_directory": str(original / "discovery")}
    ids = _collect(directory / "discovery", discovery, producer_metadata=metadata,
                   producer_directory=original / "discovery",
                   custody_proof=custody_proof)["discovered_ids"]
    assignments = _partitions(ids, MODULE, GROUPS, method_groups=HOSTED_METHOD_GROUPS)
    expected = [] if delegated else assignments[group]
    if report.get("discovered_ids") != ids or report.get("assigned_ids") != expected:
        raise ValueError("Stage 3 summary inventory differs from child evidence")
    expected_labels = set() if delegated else {group}
    if not isinstance(report.get("partitions"), dict) or set(report["partitions"]) != expected_labels:
        raise ValueError("Stage 3 summary has missing or extra partitions")
    if not delegated:
        request = {
            "phase": "run", "identity": {**identity, "partition": group},
            "all_ids": ids, "expected_ids": expected, "allow_method_skips": False,
            "producer_directory": str(original / group),
        }
        receipt = _collect(directory / group, request, producer_metadata=metadata,
                           producer_directory=original / group)
        if report["partitions"][group] != receipt:
            raise ValueError("Stage 3 summary differs from collected method receipt")
    expected_files = {"started.json", "summary.json", "discovery"} | expected_labels
    if {path.name for path in directory.iterdir()} != expected_files:
        raise ValueError("unexpected Stage 3 artifact contents")
    return report


def _verify_stage4(directory, current, suite, *, absence_probe=False, custody_proof=None):
    if custody_proof is not None and absence_probe:
        raise ValueError("absence probes require independently owned group cleanup")
    if custody_proof is not None and (type(custody_proof) is not _CustodyProof or not custody_proof.final):
        raise ValueError("artifact verification requires completed owner custody")
    report = _read_success(directory)
    metadata, identity = report["metadata"], report["identity"]
    _matching_metadata(metadata, current, "remainder")
    _source_identity(report, STAGE4_MODULES[suite])
    required = not absence_probe
    if (identity.get("coverage_mode") != ("absence-probe" if absence_probe else "stage4-full")
            or identity.get("absence_probe") is not absence_probe
            or identity.get("render_required") is not required
            or identity.get("render_ids_sha256") != _digest(STAGE4_RENDER_IDS[suite])
            or identity.get("method_skip_policy") != ("reject" if required else "fixed-render-genuine-absence")):
        raise ValueError("Stage 4 execution policy differs")
    original = Path(report["producer_output"])
    request = {
        "phase": "stage4", "identity": {**identity, "partition": "suite"},
        "render_ids": STAGE4_RENDER_IDS[suite], "absence_probe": absence_probe,
        "render_required": required, "allow_method_skips": False,
        "producer_directory": str(original / "suite"),
    }
    receipt = _collect(directory / "suite", request, producer_metadata=metadata,
                       producer_directory=original / "suite", custody_proof=custody_proof)
    skipped = [row["id"] for row in receipt["terminals"]
               if any(event["kind"] == "skip" for event in row["events"])]
    checks = {
        "receipt": receipt, "discovered_ids": receipt["discovered_ids"],
        "assigned_ids": receipt["started_ids"], "skipped_ids": skipped,
        "absence_probe": absence_probe, "render_required": required,
        "method_inventory_complete": not absence_probe, "full_coverage": not absence_probe,
        "render_coverage": "absence-observed" if absence_probe else "required-complete",
    }
    for key, value in checks.items():
        if report.get(key) != value or (isinstance(value, bool) and report.get(key) is not value):
            raise ValueError("Stage 4 summary differs from child evidence: " + key)
    if {path.name for path in directory.iterdir()} != {"started.json", "summary.json", "suite"}:
        raise ValueError("unexpected Stage 4 artifact contents")
    return report


def _verify_thin(directory, current, name, command, original, *, environment=None):
    environment = _suite_environment(name, environment)
    report = _read_success(directory)
    _matching_metadata(report["metadata"], current, "remainder")
    _expect_output(report, original)
    identity = report["identity"]
    expected = {"suite": name, "attempt_role": "primary", "command_sha256": _digest(command),
                "helper_sha256": current["helper_sha256"], "environment_overrides": environment or {}}
    if any(identity.get(key) != value for key, value in expected.items()):
        raise ValueError("thin command receipt has the wrong command, role, or environment")
    if report.get("coverage_verified") is not False:
        raise ValueError("thin command receipt falsely claims method coverage")
    process = _check_process(directory, identity, command, startup_metadata=report["metadata"],
                             producer_directory=original)
    if any(report.get(key) != value for key, value in process.items()):
        raise ValueError("thin command summary differs from process evidence")
    return report


def _remainder_environment(root):
    return {"PROTSTRUCT_STAGE4_RENDER_REQUIRED": "1", "PROTSTRUCT_CI_TIMINGS_DIR": str(root / "gate"),
            "SLIDES_DIAGNOSTICS_DIR": str(root / "gate-slides-diagnostics")}


def _verified_gate_custody(directory, metadata, original):
    """Only the exact independently completed CI gate grants final custody."""
    if original.name != "gate-command" or original.parent.name != "remainder":
        raise ValueError("final process custody requires the fixed CI gate-command location")
    command = ["bash", str(Path(metadata["repository_root"]) / "scripts/validate.sh"),
               "--ci-stage3-delegate"]
    report = _verify_thin(
        directory, metadata, "ci-remainder", command, original,
        environment=_remainder_environment(original.parent.parent),
    )
    if (report["cleanup_scope"] != "owned_group"
            or report["cleanup"]["group_absent_verified"] is not True):
        raise ValueError("CI gate custodian did not independently verify group absence")
    return _CustodyProof(report["custody"], final=True)


def _verify_remainder(directory, current, *, allow_previous_attempt=False, require_oldslides=True):
    report = _read_success(directory / "remainder")
    metadata, identity = report["metadata"], report["identity"]
    _matching_metadata(metadata, current, "remainder", allow_previous_attempt=allow_previous_attempt)
    original = Path(report["producer_output"])
    if original.name != "remainder":
        raise ValueError("remainder receipt has the wrong producer directory")
    root = original.parent
    expected_identity = {"coverage_mode": "ci-remainder", "helper_sha256": metadata["helper_sha256"],
                         "gate_sha256": metadata["source_pins"]["scripts/validate.sh"]}
    if any(identity.get(key) != value for key, value in expected_identity.items()):
        raise ValueError("remainder identity differs")
    if (report.get("full_coverage") is not False or report.get("stage3_delegated") is not True
            or report.get("gate_completed") is not True):
        raise ValueError("remainder is incomplete or falsely claims full coverage")
    custody_proof = _verified_gate_custody(
        directory / "remainder/gate-command", metadata, original / "gate-command",
    )
    delegation = _verify_stage3(directory / "gate/primary-test_phenix_stage3_bundle", metadata,
                                delegated=True, custody_proof=custody_proof)
    _expect_output(delegation, root / "gate/primary-test_phenix_stage3_bundle")
    for suite in STAGE4_MODULES:
        probe = _verify_stage4(directory / ("probe-" + suite), metadata, suite, absence_probe=True)
        _expect_output(probe, root / ("probe-" + suite))
        full = _verify_stage4(directory / "gate" / ("primary-" + STAGE4_MODULES[suite]), metadata,
                             suite, custody_proof=custody_proof)
        _expect_output(full, root / "gate" / ("primary-" + STAGE4_MODULES[suite]))
        if probe["discovered_ids"] != full["discovered_ids"]:
            raise ValueError("optional and required Stage 4 discovery differ")
    if require_oldslides:
        slides_command = [str(Path(metadata["repository_root"]) / ".venv/bin/python"),
                          str(Path(metadata["repository_root"]) / "scripts/test_slides_2026_11_06.py")]
        _verify_thin(directory / "oldslides", metadata, "test_slides_2026_11_06", slides_command, root / "oldslides")
    return report, delegation["discovered_ids"]


def _remainder(output, metadata):
    output = _fresh_output(output)
    root = output.parent
    identity = {"run_id": str(uuid.uuid4()), "coverage_mode": "ci-remainder",
                "helper_sha256": metadata["helper_sha256"],
                "gate_sha256": metadata["source_pins"]["scripts/validate.sh"]}
    report = {"identity": identity, "metadata": metadata, "producer_output": str(output),
              "success": False, "error": None, "full_coverage": False,
              "stage3_delegated": True, "gate_completed": False}
    _write_new(output / "started.json", report)
    started = time.monotonic()
    try:
        if output.name != "remainder":
            raise ValueError("ci-remainder output must be the fixed ROOT/remainder sibling")
        for suite in STAGE4_MODULES:
            probe = _verify_stage4(root / ("probe-" + suite), metadata, suite, absence_probe=True)
            _expect_output(probe, root / ("probe-" + suite))
        command = ["bash", str(ROOT / "scripts/validate.sh"), "--ci-stage3-delegate"]
        result = _suite(output / "gate-command", "ci-remainder", command, metadata, "primary",
                        environment=_remainder_environment(root))
        if not result["success"]:
            raise ValueError("delegated gate command failed")
        custody_proof = _verified_gate_custody(output / "gate-command", metadata, output / "gate-command")
        delegation = _verify_stage3(root / "gate/primary-test_phenix_stage3_bundle", metadata,
                                    delegated=True, custody_proof=custody_proof)
        _expect_output(delegation, root / "gate/primary-test_phenix_stage3_bundle")
        for suite in STAGE4_MODULES:
            full = _verify_stage4(root / "gate" / ("primary-" + STAGE4_MODULES[suite]), metadata,
                                 suite, custody_proof=custody_proof)
            _expect_output(full, root / "gate" / ("primary-" + STAGE4_MODULES[suite]))
            probe = _verify_stage4(root / ("probe-" + suite), metadata, suite, absence_probe=True)
            if probe["discovered_ids"] != full["discovered_ids"]:
                raise ValueError("optional and required Stage 4 discovery differ")
        _check_source_pins(metadata)
        if _source_digest(Path(__file__).resolve()) != metadata["helper_sha256"]:
            raise ValueError("helper changed during remainder execution")
        _check_root_startup(output, report)
        report.update(success=True, gate_completed=True)
    except BaseException:
        report["error"] = traceback.format_exc()
    report["parent_makespan_seconds"] = time.monotonic() - started
    _write_new(output / "summary.json", report)
    return report


def _artifact_lanes(directory, metadata, platform_label):
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("missing regular downloaded-artifact root")
    ci = metadata["reported_ci"]
    pattern = re.compile(r"ci1851-" + re.escape(platform_label) + "-" + re.escape(ci["run_id"])
                         + r"-([1-9][0-9]*)-(stage3-[ABCD]|remainder)")
    lanes = {"stage3-" + group: {} for group in GROUPS}
    lanes["remainder"] = {}
    for path in directory.iterdir():
        match = pattern.fullmatch(path.name)
        if match is None or path.is_symlink() or not path.is_dir():
            raise ValueError("unexpected downloaded artifact: " + path.name)
        attempt, lane = int(match[1]), match[2]
        if attempt > int(ci["run_attempt"]) or attempt in lanes[lane]:
            raise ValueError("duplicate or future artifact attempt")
        lanes[lane][attempt] = path
    if any(not attempts for attempts in lanes.values()):
        raise ValueError("missing required Stage 3 or remainder artifact lane")
    # A newer failed/incomplete receipt is selected and fails; never fall back.
    return {lane: (max(attempts), attempts[max(attempts)]) for lane, attempts in lanes.items()}


def _aggregate(artifacts_root, output, metadata, platform_label):
    output = _fresh_output(output)
    identity = {"run_id": str(uuid.uuid4()), "coverage_mode": "ci-aggregate",
                "helper_sha256": metadata["helper_sha256"], "platform_label": platform_label}
    report = {"identity": identity, "metadata": metadata, "producer_output": str(output),
              "success": False, "full_coverage": False, "error": None, "selected_artifacts": {}}
    _write_new(output / "started.json", report)
    started = time.monotonic()
    try:
        dependency_results = {name: os.environ.get(name) for name in (
            "PROTSTRUCT_CI_REMAINDER_RESULT", "PROTSTRUCT_CI_STAGE3_RESULT")}
        report["reported_dependency_results"] = dependency_results
        if any(value != "success" for value in dependency_results.values()):
            raise ValueError("both current CI dependency jobs must report success")
        if metadata["actual_os"] != {"ubuntu-latest": "Linux", "macos-latest": "Darwin"}[platform_label]:
            raise ValueError("workflow platform label differs from actual OS")
        lanes = _artifact_lanes(artifacts_root, metadata, platform_label)
        discovery = _schedule(ROOT / "scripts" / (MODULE + ".py"), MODULE, GROUPS,
                              output / "discovery-check", metadata, delegate=True)
        if not discovery["success"]:
            raise ValueError("aggregate fresh Stage 3 discovery failed")
        ids = discovery["discovered_ids"]
        assignments = _partitions(ids, MODULE, GROUPS, method_groups=HOSTED_METHOD_GROUPS)
        seen = []
        invocation_ids = set()
        for group in GROUPS:
            attempt, path = lanes["stage3-" + group]
            shard = _verify_stage3(path, metadata, group=group, allow_previous_attempt=True)
            if int(shard["metadata"]["reported_ci"]["run_attempt"]) != attempt:
                raise ValueError("artifact name differs from producer attempt")
            if shard["discovered_ids"] != ids or shard["assigned_ids"] != assignments[group]:
                raise ValueError("shard discovery or assignment differs from aggregate")
            if shard["identity"]["run_id"] in invocation_ids:
                raise ValueError("duplicate shard invocation identity")
            invocation_ids.add(shard["identity"]["run_id"])
            seen.extend(shard["assigned_ids"])
            report["selected_artifacts"]["stage3-" + group] = {"name": path.name, "producer_attempt": attempt}
        if len(seen) != len(set(seen)) or set(seen) != set(ids):
            raise ValueError("Stage 3 shards do not form an exact disjoint complete discovery")
        attempt, path = lanes["remainder"]
        remainder, delegated_ids = _verify_remainder(path, metadata, allow_previous_attempt=True)
        if int(remainder["metadata"]["reported_ci"]["run_attempt"]) != attempt or delegated_ids != ids:
            raise ValueError("remainder attempt or delegated inventory differs")
        report["selected_artifacts"]["remainder"] = {"name": path.name, "producer_attempt": attempt}
        _check_source_pins(metadata)
        if _source_digest(Path(__file__).resolve()) != metadata["helper_sha256"]:
            raise ValueError("helper changed during aggregation")
        _check_root_startup(output, report)
        report.update(success=True, full_coverage=True, discovered_ids=ids, assigned_ids=seen)
    except BaseException:
        report["error"] = traceback.format_exc()
    report["parent_makespan_seconds"] = time.monotonic() - started
    _write_new(output / "summary.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="mode", required=True)
    child = subparsers.add_parser("_child", help=argparse.SUPPRESS)
    child.add_argument("request", type=Path)
    for mode in ("stage3", "stage4", "suite", "overlap", "ci-remainder", "ci-aggregate"):
        subparser = subparsers.add_parser(mode)
        subparser.add_argument("--output-dir", required=True, type=Path)
        subparser.add_argument("--checkout-sha")
        subparser.add_argument("--pr-head-sha", default=os.environ.get("PROTSTRUCT_CI_PR_HEAD_SHA") or None)
        if mode == "stage3":
            selection = subparser.add_mutually_exclusive_group()
            selection.add_argument("--canary", action="store_true")
            selection.add_argument("--group", choices=tuple(GROUPS))
            selection.add_argument("--delegate", action="store_true")
            subparser.add_argument("--workers", type=int, choices=(1, 2), default=2)
        elif mode == "stage4":
            subparser.add_argument("--suite", choices=tuple(STAGE4_MODULES), required=True)
            subparser.add_argument("--absence-probe", action="store_true")
        elif mode == "suite":
            subparser.add_argument("--name", required=True)
            subparser.add_argument("--attempt-role", choices=("primary", "diagnostic"), default="primary")
            subparser.add_argument("command", nargs=argparse.REMAINDER)
        elif mode == "overlap":
            subparser.add_argument("--delegate", action="store_true")
            subparser.add_argument("suites", nargs="+")
        elif mode == "ci-aggregate":
            subparser.add_argument("--artifacts-root", required=True, type=Path)
            subparser.add_argument("--platform-label", required=True, choices=("ubuntu-latest", "macos-latest"))
    args = parser.parse_args(argv)
    if args.mode == "_child":
        return _child(args.request)
    metadata = _metadata(args.checkout_sha, args.pr_head_sha)
    if args.mode == "overlap":
        timing = _overlap(args.output_dir, args.suites, metadata, delegate=args.delegate)
        print(json.dumps(timing))
        return 0 if timing["success"] else 1
    if args.mode == "stage3":
        if args.delegate:
            _require_ci(metadata, "remainder")
        report = _schedule(
            ROOT / "scripts" / (MODULE + ".py"), MODULE, GROUPS,
            args.output_dir, metadata, workers=args.workers,
            canary_class=HELPER_CLASS if args.canary else None,
            selected_group=args.group, delegate=args.delegate,
        )
    elif args.mode == "stage4":
        flag = os.environ.get("PROTSTRUCT_STAGE4_RENDER_REQUIRED")
        if flag not in (None, "1"):
            parser.error("Stage 4 render flag must be absent or exactly 1")
        if args.absence_probe and flag is not None:
            parser.error("Stage 4 absence probe requires an absent render flag")
        module = STAGE4_MODULES[args.suite]
        report = _stage4(ROOT / "scripts" / (module + ".py"), module, args.output_dir,
                         metadata, render_ids=STAGE4_RENDER_IDS[args.suite],
                         absence_probe=args.absence_probe, render_required=flag == "1")
    elif args.mode == "ci-remainder":
        _require_ci(metadata, "remainder")
        report = _remainder(args.output_dir, metadata)
    elif args.mode == "ci-aggregate":
        _require_ci(metadata, "validate")
        report = _aggregate(args.artifacts_root, args.output_dir, metadata, args.platform_label)
    else:
        command = args.command[1:] if args.command[:1] == ["--"] else args.command
        if not command:
            parser.error("suite requires an exact command after --")
        report = _suite(args.output_dir, args.name, command, metadata, args.attempt_role)
    print(json.dumps({"success": report["success"], "summary": str(args.output_dir / "summary.json")}))
    if args.mode == "suite" and report.get("error") is None and isinstance(report.get("returncode"), int):
        code = report["returncode"]
        return code if code >= 0 else 128 - code
    return 0 if report["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
