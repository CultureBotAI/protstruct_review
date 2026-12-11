#!/usr/bin/env python3
"""Verify installed informational refinement readers with supplied portable jobs.

Run this committed helper with an explicit installed Python and -I, from
outside every supplied checkout root. Inputs are prepared separately; this
helper never creates a scientific fixture, runs refinement, builds a package,
or calls a provider. It exercises public Python, CLI, and optionally local SDK
stdio reporting. A local MCP exchange is not PHENIX agent-host compatibility.
"""

from __future__ import annotations

# This helper must suppress bytecode before importing installed modules.
# ruff: noqa: E402
import sys

sys.dont_write_bytecode = True

import argparse
import asyncio
import contextlib
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import traceback
from typing import Any


HOLDS = {
    "selected_identifier": None,
    "development_frozen": False,
    "held_out_enrolled": False,
    "frozen_result_free": False,
    "execution_authorized": False,
    "outcomes_included": False,
    "actual_outcomes": [],
    "pass_criterion_bindings": [],
    "refmac_followup": "held",
}
HISTORICAL_MEMBERS = {
    "data/1sar.pdb": ("6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4", 118588),
    "data/1sar.mtz": ("f36d5fe685a3e524e8809d17d19ce12073acdf339eba2cfd3b0347a818850ab2", 469312),
    "data/1sar_refined.pdb": ("4f70ed7a2e0de7aadff8af9784ba9c196871d0886b7b47ec8db289bab417bac8", 131997),
    "data/1sar_refined.mtz": ("5313a436d8a81b0a905acef0023c329a7cff3dbe1f460a85e1c6ce9f3aac4926", 470208),
    "provenance/iter1_transcript.json": ("ccd857f8d00fb44fc2a174b12eb1cf60680a3682c1375af28cf46741018e2df1", 22007),
}
ARCHIVE_SHA256 = "9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054"
ARCHIVE_BYTES = 5491709
HISTORICAL_HEADER_FIELDS = {
    "program": ("PHENIX (1.21.2_5419: ???)", None, 3, "REMARK   3   PROGRAM     : PHENIX (1.21.2_5419: ???)"),
    "r_work": (0.1759, "fraction", 24, "REMARK   3   R VALUE            (WORKING SET) : 0.1759"),
    "r_free": (0.2364, "fraction", 25, "REMARK   3   FREE R VALUE                     : 0.2364"),
    "r_work_and_free": (0.1819, "fraction", 23, "REMARK   3   R VALUE     (WORKING + TEST SET) : 0.1819"),
}
PAIR_SOURCES = {"assess_pair.py", "assess_refinement.py", "audit_1sar_retained_evidence.py"}
CAPTURE_SOURCES = {"retained_refinement_capture_job.py", "phenix_refinement_capture.py", "retained_phenix_job.py"}
HEX = re.compile(r"[0-9a-f]{64}\Z")


class SmokeFailure(RuntimeError):
    """A required installed acceptance check failed."""


def require(condition: Any, message: str) -> None:
    if not condition:
        raise SmokeFailure(message)


def stable(value: Any) -> Any:
    """Remove generated_at only; retain every other date and evidence field."""
    if isinstance(value, dict):
        return {key: stable(item) for key, item in value.items() if key != "generated_at"}
    if isinstance(value, list):
        return [stable(item) for item in value]
    return value


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def identity(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {"path": str(path), "sha256": sha(data), "bytes": len(data)}


def dump(path: Path, value: Any) -> None:
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, sort_keys=True, indent=2, allow_nan=False)
        handle.write("\n")


def read_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), f"Expected a JSON object: {path}")
    return value


def inside(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def snapshot(root: Path, *, package: bool = False, caches_only: bool = False) -> dict[str, Any]:
    """Hash retained files and literal links, without following directory links."""
    result: dict[str, Any] = {}
    for directory, names, files in os.walk(root, followlinks=False):
        for name in list(names):
            path = Path(directory) / name
            relative = path.relative_to(root)
            if path.is_symlink():
                names.remove(name)
                if not caches_only or "__pycache__" in relative.parts:
                    result[relative.as_posix()] = {"symlink": os.readlink(path)}
            elif package and not caches_only and name == "__pycache__":
                names.remove(name)
        for name in files:
            path = Path(directory) / name
            relative = path.relative_to(root)
            if caches_only and "__pycache__" not in relative.parts:
                continue
            if path.is_symlink():
                result[relative.as_posix()] = {"symlink": os.readlink(path)}
                continue
            require(stat.S_ISREG(path.stat().st_mode), f"Unexpected special file: {path}")
            pin = identity(path)
            result[relative.as_posix()] = {
                "sha256": pin["sha256"], "bytes": pin["bytes"],
                "mode": stat.S_IMODE(path.stat().st_mode),
            }
    return result


def _evidence_root(descriptor_path: Path) -> Path:
    descriptor = read_object(descriptor_path)
    value = descriptor.get("evidence_root")
    require(isinstance(value, str) and value, "Descriptor evidence_root must be a nonempty path")
    evidence = Path(value)
    if not evidence.is_absolute():
        evidence = descriptor_path.parent / evidence
    evidence = evidence.resolve(strict=True)
    require(evidence.is_dir(), "Descriptor evidence_root must be a directory")
    return evidence


def admit_output(args: argparse.Namespace) -> Path:
    """Classify the destination without creating a directory or receipt."""
    requested = args.output_dir.expanduser().absolute()
    require(not requested.exists() and not requested.is_symlink(), "--output-dir must be a new directory")
    output = requested.resolve()
    roots = [path.resolve(strict=True) for path in args.source_root]
    require(
        not any(
            inside(Path.cwd().resolve(), root) or inside(output, root) or inside(requested, root)
            for root in roots
        ),
        "Acceptance cwd/output must be outside source checkouts",
    )
    paths = [args.historical_job, args.complete_job, args.incomplete_job]
    if args.actual_job is not None:
        paths.append(args.actual_job)
    for candidate in paths:
        descriptor = candidate.resolve(strict=True)
        require(not any(inside(descriptor, root) for root in roots), "Supply external portable descriptors")
        evidence = _evidence_root(descriptor)
        require(not any(inside(evidence, root) or inside(root, evidence) for root in roots), "Evidence root overlaps a checkout")
        require(not inside(output, evidence), "Output directory is inside retained evidence")
    require(output.parent.is_dir(), "Output parent must already exist")
    return output


def input_state(descriptors: dict[str, Path], source_roots: list[Path], output: Path) -> dict[str, Any]:
    result = {}
    for label, path in descriptors.items():
        require(not any(inside(path, root) for root in source_roots), "Supply external portable descriptors")
        evidence = _evidence_root(path)
        require(not any(inside(evidence, root) or inside(root, evidence) for root in source_roots), "Evidence root overlaps a checkout")
        require(not inside(output, evidence), "Output directory is inside retained evidence")
        result[label] = {
            "descriptor": identity(path),
            "evidence_root": str(evidence),
            "files": snapshot(evidence),
        }
    return result


def check_source_digest(package: Path, filename: str, digest: str, size: int | None = None) -> dict[str, Any]:
    require(Path(filename).name == filename, "Source receipt contains a non-sibling name")
    require(isinstance(digest, str) and HEX.fullmatch(digest), "Source receipt lacks a SHA-256")
    pin = identity(package / "_internal" / filename)
    require(pin["sha256"] == digest, f"Installed source mismatch: {filename}")
    if size is not None:
        require(type(size) is int and size > 0 and pin["bytes"] == size, f"Installed source size mismatch: {filename}")
    return pin


def check_pair(report: dict[str, Any], descriptor: dict[str, Any], package: Path) -> dict[str, Any] | None:
    pair = report.get("pair_assessment")
    if descriptor.get("pair_manifest") is None:
        require(pair is None, "A pair assessment appeared without an attachment")
        return None
    require(isinstance(pair, dict) and pair, "Supplied pair attachment is unavailable")
    require(report["coverage"]["pair"] == "available", "Verified pair coverage is not available")
    require(pair.get("assessment_verdict_status") == "informational", "Pair verdict was promoted")
    require(pair.get("pass_criterion_bindings") == [], "Pair criteria were populated")
    for role in ("start", "final"):
        pin = pair["inputs"][role]
        require(isinstance(pin.get("path"), str) and pin["path"], "Pair input path is missing")
        require(HEX.fullmatch(pin.get("sha256", "")), "Pair input digest is missing")
        require(type(pin.get("size_bytes")) is int and pin["size_bytes"] > 0, "Pair input size is missing")
        require(isinstance(pin.get("subject_ref"), str) and pin["subject_ref"], "Pair input subject is missing")
    datasets = pair["datasets"]
    require(isinstance(datasets, list) and len(datasets) == 2, "Paired ordered MTZ population is missing")
    for item in datasets:
        require(HEX.fullmatch(item.get("sha256", "")), "Pair dataset digest is missing")
        require(type(item.get("size_bytes")) is int and item["size_bytes"] > 0, "Pair dataset size is missing")
    selection = pair["selection_identity"]
    changes = pair["observations"]["change_relative_to_input"]
    for key, population in (("matched_keys", "shared_all_heavy_atoms"), ("matched_ca_keys", "shared_ca_atoms")):
        keys = selection[key]
        require(isinstance(keys, list) and keys, f"Empty paired population: {key}")
        require(all(isinstance(atom, list) and len(atom) == 5 for atom in keys), f"Malformed paired keys: {key}")
        require(changes[population]["atom_count"] == len(keys), f"Paired population count mismatch: {key}")
    sources = pair["method"]["source_sha256"]
    require(set(sources) == PAIR_SOURCES, "Pair method source closure differs")
    for filename, digest in sources.items():
        check_source_digest(package, filename, digest)
    return pair


def check_historical(report: dict[str, Any], descriptor: dict[str, Any], package: Path) -> dict[str, Any]:
    job = report["job"]
    expected = {
        "source_kind": "onesar_iter1_archive_v1", "synthetic": False,
        "state": "unknown_no_execution_receipt", "completed_execution": None,
        "program_requested": "phenix.refine", "execution_provenance": "incomplete",
    }
    require(all(job.get(key) == value for key, value in expected.items()), "Historical execution scope was promoted or changed")
    verification = report["retained_evidence_verification"]
    require(verification["status"] == "archive_and_five_members_verified", "Historical archive verification is unavailable")
    require(verification["artifacts_verified"] == 5, "Historical member inventory is incomplete")
    require(verification["independent_scientific_validation"] is False, "Historical independent validation was invented")
    require(verification["execution_attested"] is False, "Historical execution attestation was invented")
    artifacts = report["artifacts"]
    require(len(artifacts) == 5 and len({item["member"] for item in artifacts}) == 5, "Historical member roles are duplicated")
    require({item["member"] for item in artifacts} == set(HISTORICAL_MEMBERS), "Wrong historical member set")
    for item in artifacts:
        require((item["sha256"], item["bytes"]) == HISTORICAL_MEMBERS[item["member"]], "Wrong historical member bytes")
        require(isinstance(item.get("role"), str) and item["role"], "Historical member role is absent")
        require(item["archive"]["sha256"] == ARCHIVE_SHA256 and item["archive"]["bytes"] == ARCHIVE_BYTES, "Wrong historical archive")
        require(item.get("subject_ref") and item.get("source_subject_ref"), "Historical subject binding is absent")
    observed = report["observed"]
    require(observed["reported_version"] == "1.21.2_5419", "Historical producer header identity changed")
    require(observed["version_status"] == "producer_header_not_executable_attestation", "Historical version was promoted")
    output = next(item for item in artifacts if item["member"] == "data/1sar_refined.pdb")
    output_subject = "pdb:sha256:" + HISTORICAL_MEMBERS["data/1sar_refined.pdb"][0]
    require(
        output["role"] == "output_model"
        and output["subject_ref"] == output_subject
        and output["source_subject_ref"] == "artifact:cdba2c07-daff-4f60-ae96-12452b3a5fbb#data/1sar_refined.pdb",
        "Historical output-model identity differs from the retained iter1 member",
    )
    fields = observed.get("producer_header_fields")
    require(isinstance(fields, list), "Historical producer-header field set is incomplete")
    names = [item.get("name") if isinstance(item, dict) else None for item in fields]
    require(all(isinstance(name, str) for name in names), "Historical producer-header field set is incomplete")
    require(len(names) == len(set(names)), "Historical producer-header names are duplicated")
    require(set(names) == set(HISTORICAL_HEADER_FIELDS), "Historical producer-header field set is incomplete")
    for field in fields:
        name = field["name"]
        value, unit, line, text = HISTORICAL_HEADER_FIELDS[name]
        require(field.get("status") == "producer_reported_not_independent_measurement", "Historical producer-header status was promoted: " + name)
        require(field.get("subject_ref") == output_subject, "Historical producer-header subject differs from retained output: " + name)
        source = field.get("source")
        require(isinstance(source, dict), "Historical producer-header source locator differs: " + name)
        require(source.get("artifact") == output, "Historical producer-header artifact differs from retained output: " + name)
        require(
            "value" in field and "unit" in field and field["value"] == value and field["unit"] == unit,
            "Historical producer-header value or unit differs: " + name,
        )
        require(type(source.get("line")) is int and source["line"] == line and source.get("text") == text, "Historical producer-header source locator differs: " + name)
    for key in (
        "actual_argv", "actual_cwd", "effective_phil", "exit_status", "stdout", "stderr",
        "executable_identity", "recorded_execution_at", "matching_tool_result",
    ):
        require(observed["execution"][key] is None, f"Missing historical execution field was invented: {key}")
    require(report["dates"]["recorded_execution_at"] is None, "Historical execution date was invented")
    require(isinstance(report.get("requested"), dict) and report["requested"], "Requested historical settings disappeared")
    pair = check_pair(report, descriptor, package)
    if pair is not None:
        by_member = {item["member"]: item for item in artifacts}
        require(pair["inputs"]["start"]["sha256"] == by_member["data/1sar.pdb"]["sha256"], "Historical pair start differs")
        require(pair["inputs"]["final"]["sha256"] == by_member["data/1sar_refined.pdb"]["sha256"], "Historical pair output differs")
        require([item["sha256"] for item in pair["datasets"]] == [
            by_member["data/1sar.mtz"]["sha256"], by_member["data/1sar_refined.mtz"]["sha256"]
        ], "Historical ordered MTZ identities differ")
    return {
        "kind": "historical_requested_job", "execution_attested": False,
        "top_level_implementation_sources": "not_emitted_by_this_historical_contract",
        "producer_header_fields": "four_expected_producer_reported_fields_bound_to_iter1_output",
    }


def check_capture(report: dict[str, Any], descriptor: dict[str, Any], package: Path, *, complete: bool, actual: bool = False) -> dict[str, Any]:
    require(report.get("source_kind") == "phenix_refine_capture_v1", "Wrong capture source kind")
    require(report.get("subject_ref") == descriptor["subject_ref"], "Capture report subject differs from its descriptor")
    require(report.get("job_ref") == descriptor["job_ref"], "Capture report job differs from its descriptor")
    require(HEX.fullmatch(report.get("descriptor_sha256", "")), "Descriptor identity is absent")
    require(type(report.get("descriptor_bytes")) is int and report["descriptor_bytes"] > 0, "Descriptor size is absent")
    manifest = report["source_manifest"]
    require(HEX.fullmatch(manifest.get("sha256", "")) and manifest.get("bytes", 0) > 0, "Capture manifest identity is absent")
    retained = report["capture_report"]
    require(retained["subject"] == "1SAR", "Capture subject changed")
    require(retained["complete"] is complete, "Capture completion state differs from the supplied case")
    expected_status = "operational_capture_complete" if complete else "retained_incomplete_capture"
    require(retained["status"] == expected_status, "Capture status contradicts completion")
    require(retained["scientific_status"] == "informational_only", "Capture scientific status was promoted")
    require(json.dumps(retained["holds"], sort_keys=True) == json.dumps(HOLDS, sort_keys=True), "Capture scientific holds changed")
    origin = retained["evidence_origin"]
    require(origin in {"owned_synthetic_fixture", "captured_native"}, "Capture evidence origin is absent")
    if not complete:
        require(origin == "owned_synthetic_fixture", "The incomplete acceptance case must remain an owned fixture")
        require(report["pair_assessment"] is None and report["coverage"]["pair"] == "unavailable", "Incomplete capture gained a pair assessment")
        require(report["coverage"]["pair_unavailable_reason"] == "capture_incomplete", "Incomplete coverage reason is absent")
    if actual:
        require(origin == "captured_native", "Actual-capture input is not retained native evidence")
    for role in ("starting_model", "original_data"):
        pin = retained["inputs"][role]
        require(HEX.fullmatch(pin["sha256"]) and pin["bytes"] > 0 and pin["artifact"], "Capture input identity is empty")
    pair = check_pair(report, descriptor, package)
    if complete:
        require(retained["outputs"]["status"] == "complete", "Complete capture lacks valid output roles")
        for role in ("final_model", "combined_reflection_export", "initial_effective_parameters", "continuation_parameters"):
            pin = retained["outputs"]["roles"][role]
            require(HEX.fullmatch(pin["sha256"]) and pin["bytes"] > 0 and pin["artifact"], f"Empty completed role: {role}")
    if pair is not None:
        require(pair["inputs"]["start"]["sha256"] == retained["inputs"]["starting_model"]["sha256"], "Capture pair start differs")
        require(pair["inputs"]["final"]["sha256"] == retained["outputs"]["roles"]["final_model"]["sha256"], "Capture pair output differs")
        require([item["sha256"] for item in pair["datasets"]] == [
            retained["inputs"]["original_data"]["sha256"], retained["outputs"]["roles"]["combined_reflection_export"]["sha256"]
        ], "Capture pair MTZ ordering differs")
    sources = report["implementation_sources"]
    require(set(sources) == CAPTURE_SOURCES | (PAIR_SOURCES if pair is not None else set()), "Capture reader source closure differs")
    for filename, pin in sources.items():
        check_source_digest(package, filename, pin["sha256"], pin["bytes"])
    return {"kind": "retained_refinement_capture", "complete": complete, "evidence_origin": origin, "runtime_attestation": False}


def api_call(root: Path, label: str, descriptor: Path, function: Any, error_type: type[Exception], expected_error: str | None = None) -> dict[str, Any] | None:
    directory = root / label
    directory.mkdir()
    stdout, stderr = io.StringIO(), io.StringIO()
    report = None
    error = None
    unexpected: Exception | None = None
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        try:
            report = function(descriptor)
        except error_type as exc:
            error = {"status": "refused", "error_type": type(exc).__name__, "reason": str(exc)}
        except Exception as exc:
            unexpected = exc
            error = {"status": "unexpected_error", "error_type": type(exc).__name__, "reason": str(exc)}
    (directory / "stdout.txt").write_text(stdout.getvalue(), encoding="utf-8")
    (directory / "stderr.txt").write_text(stderr.getvalue(), encoding="utf-8")
    dump(directory / "call.json", {
        "kind": "in_process_public_api", "callable": "protstruct_review.api.report_retained_job",
        "arguments": [str(descriptor)], "error": error,
        "subprocess_returncode": None, "stream_scope": "Python_stdout_stderr",
    })
    if unexpected is not None:
        raise unexpected
    if expected_error is None:
        require(error is None and isinstance(report, dict) and report, f"Public API failed for {label}: {error}")
        dump(directory / "accepted-report.json", report)
        return report
    require(error is not None and error["reason"] == expected_error, f"Wrong API refusal for {label}: {error}")
    require(report is None and not (directory / "accepted-report.json").exists(), "Refused API call produced an accepted report")
    return None


def command(root: Path, label: str, argv: list[str], environment: dict[str, str], cwd: Path) -> subprocess.CompletedProcess[bytes]:
    directory = root / label
    directory.mkdir()
    try:
        result = subprocess.run(argv, cwd=cwd, env=environment, input=b"", stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, check=False)
    except subprocess.TimeoutExpired as exc:
        (directory / "stdout.bin").write_bytes(exc.stdout or b"")
        (directory / "stderr.bin").write_bytes(exc.stderr or b"")
        dump(directory / "command.json", {"argv": argv, "cwd": str(cwd), "environment": environment, "returncode": None, "timed_out": True})
        raise SmokeFailure(f"Installed command timed out: {label}") from exc
    except OSError as exc:
        (directory / "stdout.bin").write_bytes(b"")
        (directory / "stderr.bin").write_bytes(b"")
        dump(directory / "command.json", {
            "argv": argv, "cwd": str(cwd), "environment": environment,
            "returncode": None, "timed_out": False, "launch_error": str(exc),
        })
        raise
    (directory / "stdout.bin").write_bytes(result.stdout)
    (directory / "stderr.bin").write_bytes(result.stderr)
    dump(directory / "command.json", {"argv": argv, "cwd": str(cwd), "environment": environment, "returncode": result.returncode, "timed_out": False})
    return result


async def sdk_exchange(root: Path, launcher: Path, descriptors: dict[str, Path], refused: dict[str, tuple[Path, str]], environment: dict[str, str], expected: dict[str, Any]) -> dict[str, Any]:
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters, get_default_environment

    arguments = []
    for label, descriptor in {**descriptors, **{key: value[0] for key, value in refused.items()}}.items():
        arguments.extend(["--job", label, str(descriptor)])
    env = {**get_default_environment(), **environment}
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    receipt: dict[str, Any] = {
        "launcher": identity(launcher), "argv": [str(launcher), *arguments], "cwd": str(root), "environment": env,
        "transport": "local_SDK_stdio", "raw_wire_transcript": "unavailable_from_this_SDK_interface",
        "server_exit_status": "unavailable_from_this_SDK_interface",
        "complete_server_stderr": "unavailable_from_this_SDK_interface",
        "provider_or_PHENIX_agent_host_claim": False,
        "object_serialization": "SDK_model_dump_json_not_raw_wire",
        "events": [],
    }
    parameters = StdioServerParameters(command=str(launcher), args=arguments, cwd=str(root), env=env)
    try:
        with (root / "sdk-helper-stdout.txt").open("x", encoding="utf-8") as stdout, (
            root / "sdk-helper-stderr.txt"
        ).open("x", encoding="utf-8") as stderr, contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            async with Client(parameters, read_timeout_seconds=30) as client:
                listing = await client.list_tools()
                receipt["events"].append({"request": "list_tools", "response": listing.model_dump(mode="json")})
                require([tool.name for tool in listing.tools] == ["retained_job_report"], "Unexpected installed MCP tool set")
                tool = listing.tools[0]
                require(tool.annotations.read_only_hint is True and tool.annotations.open_world_hint is False, "MCP tool is not declared read-only and closed-world")
                require(set(tool.input_schema["properties"]) == {"job_id"}, "MCP accepts more than configured job IDs")
                for label in descriptors:
                    arguments_dict = {"job_id": label}
                    result = await client.call_tool("retained_job_report", arguments_dict)
                    receipt["events"].append({"tool": "retained_job_report", "arguments": arguments_dict, "response": result.model_dump(mode="json")})
                    require(result.is_error is False, f"MCP refused valid job: {label}")
                    require(stable(result.structured_content) == stable(expected[label]), f"MCP report differs: {label}")
                for label in [*refused, "unknown_job"]:
                    arguments_dict = {"job_id": label}
                    result = await client.call_tool("retained_job_report", arguments_dict)
                    response = result.model_dump(mode="json")
                    receipt["events"].append({"tool": "retained_job_report", "arguments": arguments_dict, "response": response})
                    require(result.is_error is True, f"MCP accepted refused/unknown job: {label}")
                    if label in refused:
                        require(refused[label][1] in json.dumps(response, sort_keys=True), f"Wrong MCP refusal: {label}")
        receipt["context_completed"] = True
    finally:
        dump(root / "sdk-exchange.json", receipt)
    return receipt


def run(args: argparse.Namespace, output: Path) -> dict[str, Any]:
    roots = [path.resolve(strict=True) for path in args.source_root]
    require(sys.flags.isolated == 1, "Run the installed interpreter with -I")
    require("PYTHONPATH" not in os.environ, "Remove PYTHONPATH for installed acceptance")
    require(not any(inside(Path.cwd().resolve(), root) or inside(output, root) for root in roots), "Acceptance cwd/output must be outside source checkouts")
    require(sys.version_info[:2] in {(3, 11), (3, 12)}, "Use a supported Python 3.11 or 3.12 interpreter")
    for dependency in ("gemmi", "biotite"):
        require(importlib.util.find_spec(dependency) is None, f"Base acceptance unexpectedly has {dependency}")
    require((importlib.util.find_spec("mcp") is not None) is args.agent, "Optional SDK presence differs from acceptance mode")
    spec = importlib.util.find_spec("protstruct_review")
    require(spec is not None and spec.origin is not None, "Reporting package is not installed")
    package = Path(spec.origin).resolve().parent
    require(inside(package, Path(sys.prefix).resolve()) and "site-packages" in package.parts, "Package is not from the explicit installed environment")
    require(not any(inside(package, root) for root in roots), "Package import falls back to a checkout")
    package_before = snapshot(package, package=True)
    helper_before = identity(Path(__file__).resolve())
    descriptors = {label: path.resolve(strict=True) for label, path in {
        "historical": args.historical_job, "complete": args.complete_job, "incomplete": args.incomplete_job,
        **({"actual": args.actual_job} if args.actual_job is not None else {}),
    }.items()}
    inputs_before = input_state(descriptors, roots, output)
    dump(output / "inputs-before.json", inputs_before)
    dump(output / "installed-before.json", {"package": str(package), "files": package_before})
    environment = {
        "PATH": str(output / "native-unavailable"), "HOME": str(output / "empty-home"),
        "LC_ALL": "C", "LANG": "C", "PYTHONUTF8": "1",
        "PROTSTRUCT_PHENIX_BIN": str(output / "native-unavailable/phenix"),
        "PROTSTRUCT_CCP4_SETUP": str(output / "native-unavailable/ccp4.setup"),
        "PROTSTRUCT_PROBE": str(output / "native-unavailable/probe"),
        "PROTSTRUCT_REDUCE": str(output / "native-unavailable/reduce"),
    }
    (output / "native-unavailable").mkdir()
    (output / "empty-home").mkdir()
    os.environ.update(environment)
    os.environ.pop("PYTHONDONTWRITEBYTECODE", None)
    reports: dict[str, Any] = {}
    scopes = {}
    result: dict[str, Any] = {
        "helper": helper_before, "argv": list(sys.orig_argv), "python": identity(Path(sys.executable)),
        "python_version": sys.version, "isolated": sys.flags.isolated, "source_roots": [str(root) for root in roots],
        "agent_mode": args.agent, "native_environment": environment,
        "scientific_execution_performed": False, "provider_calls_performed": False,
        "runtime_image_attestation": False, "case_scope": scopes,
    }
    try:
        import protstruct_review
        from protstruct_review.api import JobEvidenceError, report_retained_job

        version = importlib.metadata.version("protstruct-review")
        require(version == protstruct_review.__version__, "Installed distribution and API versions differ")
        result["package_version"] = version
        cli = Path(sys.executable).parent / "protstruct-review"
        launcher = Path(sys.executable).parent / "protstruct-review-mcp"
        result["cli"] = identity(cli)
        result["mcp_launcher"] = identity(launcher)
        for label, descriptor_path in descriptors.items():
            report = api_call(output, label + "-api", descriptor_path, report_retained_job, JobEvidenceError)
            assert report is not None
            require(report.get("assessment_verdict_status") == "informational" and report.get("pass_criterion_bindings") == [], "Report promoted scientific criteria")
            descriptor = read_object(descriptor_path)
            if label == "historical":
                scopes[label] = check_historical(report, descriptor, package)
            else:
                descriptor_pin = identity(descriptor_path)
                require(
                    report["descriptor_sha256"] == descriptor_pin["sha256"]
                    and report["descriptor_bytes"] == descriptor_pin["bytes"],
                    "Capture descriptor receipt differs from the supplied bytes",
                )
                scopes[label] = check_capture(report, descriptor, package, complete=label != "incomplete", actual=label == "actual")
            reports[label] = report
            accepted = output / (label + "-cli-report.json")
            cli_result = command(output, label + "-cli", [str(cli), "job", str(descriptor_path), "--output-file", str(accepted)], environment, output)
            require(cli_result.returncode == 0 and accepted.is_file() and accepted.stat().st_size > 0, f"Installed CLI failed: {label}")
            require(stable(read_object(accepted)) == stable(report), f"CLI/API report mismatch: {label}")
        refusals: dict[str, tuple[Path, str]] = {}
        for label, source_label, field, value, reason in (
            ("capture_wrong_subject", "complete", "subject_ref", "pdb:sha256:" + "0" * 64, "descriptor subject differs from captured starting model"),
            ("historical_wrong_subject", "historical", "subject_ref", "pdb:sha256:" + "0" * 64, "descriptor subject differs from requested input model"),
            ("unsupported_source", "complete", "source_kind", "unsupported_capture_v1", "unsupported source_kind"),
        ):
            descriptor = read_object(descriptors[source_label])
            descriptor["evidence_root"] = inputs_before[source_label]["evidence_root"]
            descriptor[field] = value
            path = output / (label + ".json")
            dump(path, descriptor)
            refusals[label] = (path, reason)
            api_call(output, label + "-api", path, report_retained_job, JobEvidenceError, reason)
            refused_output = output / (label + "-must-not-exist.json")
            cli_result = command(output, label + "-cli", [str(cli), "job", str(path), "--output-file", str(refused_output)], environment, output)
            require(cli_result.returncode == 2 and not refused_output.exists(), f"CLI accepted refused descriptor: {label}")
            failure = json.loads(cli_result.stdout)
            require(failure.get("status") == "refused" and failure.get("reason") == reason, f"Wrong CLI refusal: {label}")
        cache_before = snapshot(package, caches_only=True)
        if args.agent:
            require(importlib.metadata.version("mcp") == "2.3.0", "Unexpected optional SDK version")
            result["sdk"] = asyncio.run(sdk_exchange(output, launcher, descriptors, refusals, environment, reports))
        else:
            arguments = [str(launcher)]
            for label, path in descriptors.items():
                arguments.extend(["--job", label, str(path)])
            missing = command(output, "sdk-missing", arguments, environment, output)
            require(missing.returncode == 2 and missing.stdout == b"" and b"MCP SDK missing" in missing.stderr, "Missing SDK did not refuse through the installed entry script")
            require("mcp" not in sys.modules, "Base helper imported the optional SDK")
            result["sdk"] = {"status": "missing_dependency_refusal_verified", "SDK_imported": False}
        require(snapshot(package, caches_only=True) == cache_before, "The MCP entry script changed installed package bytecode caches")
        origins = {}
        for name, module in list(sys.modules.items()):
            if name == "protstruct_review" or name.startswith("protstruct_review."):
                filename = getattr(module, "__file__", None)
                if filename is not None:
                    path = Path(filename).resolve()
                    require(inside(path, package) and not any(inside(path, root) for root in roots), f"Loaded checkout module: {name}")
                    origins[name] = identity(path)
        require("protstruct_review.api" in origins, "Public installed API was not exercised")
        result["loaded_module_origins"] = origins
        result["protocol_checks_complete"] = True
        return result
    finally:
        inputs_after = input_state(descriptors, roots, output)
        package_after = snapshot(package, package=True)
        dump(output / "inputs-after.json", inputs_after)
        dump(output / "installed-after.json", {"package": str(package), "files": package_after})
        result["preservation"] = {
            "inputs_equal": inputs_after == inputs_before,
            "installed_sources_resources_examples_docs_equal": package_after == package_before,
            "helper_equal": identity(Path(__file__).resolve()) == helper_before,
            "normal_CLI_bytecode_cache_excluded_from_immutable_resource_comparison": True,
        }
        dump(output / "partial-receipt.json", result)
        require(result["preservation"]["inputs_equal"], "Retained descriptors or evidence changed")
        require(result["preservation"]["installed_sources_resources_examples_docs_equal"], "Installed source/resources/examples/docs changed")
        require(result["preservation"]["helper_equal"], "Acceptance helper changed during execution")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, action="append", required=True)
    parser.add_argument("--historical-job", type=Path, required=True)
    parser.add_argument("--complete-job", type=Path, required=True)
    parser.add_argument("--incomplete-job", type=Path, required=True)
    parser.add_argument("--actual-job", type=Path)
    parser.add_argument("--agent", action="store_true")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        output = admit_output(args)
    except (SmokeFailure, OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    output.mkdir(parents=False)
    try:
        result = run(args, output)
        result["accepted"] = True
        result["completed_at"] = datetime.now(timezone.utc).isoformat()
        dump(output / "complete.json", result)
        print(str(output / "complete.json"))
        return 0
    except Exception as exc:
        dump(output / "failure.json", {
            "status": "failed", "error_type": type(exc).__name__, "reason": str(exc),
            "traceback": traceback.format_exc(), "helper": identity(Path(__file__).resolve()),
        })
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
